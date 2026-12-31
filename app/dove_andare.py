"""Dove si mangia e che mostre ci sono: voti, prezzi e orari veri, da due siti che si lasciano leggere (31/12/2026).

«Un ristorante a Bari» dava nome, via e telefono e basta, da pagine che il sito chiede a tutti di non aprire in automatico (PagineGialle, robots.txt: /ricerca/). «Che mostre ci sono a Milano, con orari e prezzi» finiva in «guarda sul sito del museo».
sluurpy.it: di ogni paese i posti per tipo di cucina, e nella scheda voto, quante recensioni, quanto si spende, via, telefono e orari. arte.it: le mostre di una citta' con le date, e nella scheda gli orari e il biglietto.
(restaurantguru.it mette un controllo contro i programmi, e PagineGialle dice di no nel robots.txt: non si leggono.) Nell'indirizzo va la citta', il tipo di posto e niente altro; una pagina che parla di un altro paese si butta. Sta sul server; lo chiama pagine_dirette.trova."""
from __future__ import annotations

import asyncio
import datetime
import html
import json
import re

from . import cerca_bene, giorno_giusto, siti_lenti, webpage

ATTESA, SCHEDE, RIGHE = 6, 16, 8   # secondi in tutto; di quante mostre si apre la scheda; quanti ristoranti, e quante mostre, si dicono
RISTORANTI, MOSTRE = "https://www.sluurpy.it/", "https://www.arte.it/calendario-arte/"
_I = re.IGNORECASE


async def scarica(url: str, massimo: int = 1_500_000) -> str:
    """La pagina com'e' scritta. "" = non c'e', o porta su un altro sito."""
    casa = "/".join(url.split("/")[:3]) + "/"
    async with webpage._cliente(ATTESA) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"})
        return webpage._decodifica(r.content, r.headers.get("content-type", ""))[:massimo] if r.status_code == 200 and str(r.url).startswith(casa) else ""


async def insieme(url: list[str], leggi, quanti: int = 6, secondi: float = ATTESA) -> list:
    """leggi(pagina) di ognuna, poche per volta; di quella che non arriva in tempo, o non si capisce, None."""
    fila = asyncio.Semaphore(quanti)

    async def una(u: str):
        async with fila:
            pagina = await scarica(u)
        return await asyncio.to_thread(leggi, pagina) if pagina else None
    compiti = [asyncio.create_task(una(u)) for u in url]
    if compiti:
        _pronti, restano = await asyncio.wait(compiti, timeout=secondi)
        for c in restano:
            c.cancel()
    return [c.result() if c.done() and not c.cancelled() and not c.exception() else None for c in compiti]


def _testo(x) -> str:
    """Senza segni di pagina, e senza «|», che qui divide le caselle. «n├é┬░» e' un «n°» rovinato dal sito: da li' in poi non si legge."""
    return " ".join(re.split(r"[ÃÂ├┬]", html.unescape(re.sub(r"<[^>]{0,800}>", " ", str(x or ""))))[0].replace("|", "/").split())


def _dati(pagina: str) -> list[dict]:
    fuori = []
    for m in re.finditer(r"<script[^>]{0,200}application/ld\+json[^>]{0,200}>", pagina):
        fine = pagina.find("</script>", m.end())
        if fine < 0 or len(fuori) > 60:   # senza la fine non ce l'ha nemmeno il prossimo: cercarla ogni volta fermava il server 25 secondi
            break
        try:
            x = json.loads(pagina[m.end():fine], strict=False)
        except (ValueError, RecursionError):
            continue
        fuori += [d for d in (x if isinstance(x, list) else [x]) if isinstance(d, dict)]
    return fuori


# ---- i ristoranti
# che cosa vuole -> la pagina di quel paese. Una pagina che li' non c'e' da' lo stesso un elenco, ma e' quello di tutti: queste sono provate una per una (31/12/2026)
CUCINE = {"ristorante": "ristoranti", "ristorante sushi": "sushi", "ristorante cinese": "cinesi", "ristorante indiano": "indiani", "ristorante messicano": "messicani", "ristorante greco": "greci", "ristorante thailandese": "thailandesi", "ristorante vegano": "vegano",
          "ristorante vegetariano": "vegetariani", "kebab": "kebab", "hamburgeria": "hamburgerie", "paninoteca": "paninoteche", "pizzeria": "pizzerie", "braceria": "braceria", "ristorante di pesce": "pesce", "ristorante di carne": "carne", "agriturismo": "agriturismi",
          "gelateria": "gelaterie", "pasticceria": "pasticcerie", "rosticceria": "rosticcerie", "friggitoria": "friggitorie", "enoteca": "enoteche", "pub": "pub", "trattoria": "trattorie", "osteria": "osterie"}
APRONO = 16   # quante schede si guardano, per dire le migliori
_GIORNI_LI = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")
_POCO = re.compile(r"\b(?:economic\w{1,4}|spend\w{2,4} poco|poc[oh]i? sold\w|pochi euro|a buon mercato|low cost|cheap)\b", _I)
_MOLTO = re.compile(r"\b(?:elegant\w|di lusso|raffinat\w|stellat\w|gourmet|di classe)\b", _I)


def _posti(pagina: str, citta: str) -> list[str]:
    """Gli indirizzi delle schede. [] = parla di un altro paese, o li' non ne ha."""
    titolo, chi = re.search(r"<title[^>]{0,80}>([^<]{1,300})<", pagina), cerca_bene._trattini(citta)
    if not titolo or not re.search(rf"(?:^|-){re.escape(chi)}(?:-|$)", cerca_bene._trattini(_testo(titolo[1]))) or re.search(r"\b0 Locali", titolo[1]):
        return []
    return [f"{RISTORANTI}{u}" for u in dict.fromkeys(re.findall(rf"/({re.escape(chi)}/ristorante/\d{{1,9}}/[a-z0-9-]{{1,120}})", pagina[pagina.find("</head>"):]))]


def _numero(x) -> float:
    try:
        return float(str(x).replace(",", "."))
    except ValueError:
        return 0.0


def _ore(scritte) -> dict[int, str]:
    """{0: "12:30-15 e 19:30-24"}; "" = c'e' scritto chiuso."""
    fuori = {}
    for r in scritte if isinstance(scritte, list) else []:
        g, _, quando = str(r).partition(" ")
        if g in _GIORNI_LI:
            quando = re.sub(r"(?<=[-–])00(?::00)?(?![:\d])", "24", quando)
            quando = re.sub(r"(?<![\d:])00(?=(?::\d\d)?\s?[-–]\s?1[2-7])", "12", quando)   # «00:00–15:00» in un ristorante e' mezzogiorno, scritto male
            fuori[_GIORNI_LI.index(g)] = "" if "chius" in quando.lower() else " e ".join(x.strip().replace("–", "-") for x in re.split(r"[,|]", quando) if re.search(r"\d", x))[:60]
    return fuori


def _scheda(pagina: str) -> dict | None:
    for x in _dati(pagina):
        if x.get("@type") == "Restaurant" and x.get("name"):
            voto, dove = x.get("aggregateRating") or {}, x.get("address") or {}
            costa = " ".join(str(x.get("priceRange") or "").replace("·", " ").split())
            cucina = x.get("servesCuisine")
            return {"nome": _testo(x["name"])[:80], "voto": _numero(voto.get("ratingValue")), "voti": int(_numero(voto.get("ratingCount"))), "costa": costa if re.fullmatch(r"[€\d\s–-]{1,14}", costa) else "",
                    "cucina": _testo(", ".join(map(str, cucina)) if isinstance(cucina, list) else cucina)[:40], "via": _testo(dove.get("streetAddress"))[:80], "tel": _tel(x.get("telephone")), "orari": _ore(x.get("openingHours"))}
    return None


def _tel(x) -> str:
    """«393287762408», «+39 (0)832 493085», «0039 02 314492»: come si fa da qui, a gruppi. Tutto attaccato, l'AI ne perdeva due cifre (31/12/2026)."""
    n = re.sub(r"\D", "", re.sub(r"^\s*(?:\+|00)39\s*(?:\(0\))?", lambda m: "0" if "(0)" in m[0] else "", _testo(x)))
    n = n[2:] if len(n) in (11, 12) and n.startswith(("393", "390")) else n
    if n.startswith("3") and len(n) in (9, 10):
        return f"{n[:3]} {n[3:6]} {n[6:]}"
    prefisso = 2 if n.startswith(("02", "06")) else 3 if re.match(r"0(?:10|11|15|19|30|31|35|39|40|41|45|49|50|51|55|59|70|71|75|79|80|81|85|89|90|91|95|99)", n) else 4
    return f"{n[:prefisso]} {n[prefisso:]}" if n.startswith("0") and 8 <= len(n) <= 11 else ""


def _spende(p: dict) -> float:
    """Piu' o meno quanti euro a testa, per metterli in fila."""
    n = [float(x) for x in re.findall(r"\d+", p["costa"])]
    return sum(n) / len(n) if n else {1: 12, 2: 25, 3: 45, 4: 80}.get(len(p["costa"].split("-")[0].strip()), 30)


def _riga(p: dict, giorno: datetime.date) -> str:
    nome = ("il " if giorno.weekday() != 6 else "la ") + giorno_giusto.GIORNI[giorno.weekday()]
    apre = "" if not p["orari"] else f"{nome} {p['orari'][giorno.weekday()]}" if p["orari"].get(giorno.weekday()) else f"{nome} di solito chiuso"
    voto = f"voto {p['voto']:g} su 5".replace(".", ",") + (f" ({p['voti']} recensioni)" if p["voti"] else "") if p["voto"] else ""
    return " | ".join(x for x in (p["nome"], voto, f"spesa: {p['costa']}" if p["costa"] else "", p["cucina"], p["via"], p["tel"], apre) if x)


async def ristoranti(citta: str, che: str, domanda: str, giorno: datetime.date) -> dict | None:
    """che: una delle CUCINE, anche «pizzeria senza glutine». None = li' non ce n'e': si va avanti con la ricerca di sempre."""
    pagina = "senza-glutine" if che.endswith("senza glutine") else CUCINE.get(che)
    if not pagina or not siti_lenti.si_aspetta(RISTORANTI):
        return None
    url = f"{RISTORANTI}{cerca_bene._trattini(citta)}/{pagina}"
    trovati = (await siti_lenti.in_tempo(url, insieme([url], lambda p: _posti(p, citta)), ATTESA + 1))[0] or []
    posti = [p for p in await insieme(trovati[:APRONO], _scheda, 8, ATTESA - 1) if p and (p["voto"] or p["via"])]
    if not posti:
        return None
    quanto_vale = lambda p: (p["voto"] * p["voti"] + 3.9 * 150) / (p["voti"] + 150)   # noqa: E731 - 5 su 5 con tre recensioni non batte 4,5 con quattromila
    chiuso = lambda p: bool(p["orari"]) and not p["orari"].get(giorno.weekday())   # noqa: E731
    posti.sort(key=lambda p: (chiuso(p), _spende(p) if _POCO.search(domanda) else -_spende(p) if _MOLTO.search(domanda) else 0, -quanto_vale(p)))
    return {"titolo": f"{che[0].upper()}{che[1:]} a {citta}: voti, spesa e orari", "url": url, "anche": True,
            "testo": "da Sluurpy. La spesa è a testa: in euro, o da € (poco) a €€€€ (caro). Gli orari sono quelli di ogni settimana: nei giorni di festa possono cambiare, meglio telefonare. Se qualcosa manca, lì non c'è",
            "elenco": "\n    ".join(_riga(p, giorno) for p in posti[:RIGHE])}


# ---- le mostre
_LE_MOSTRE = re.compile(r"\b(?:mostre|esposizion[ei]|exhibitions?)\b|\bmostra\s(?:d['’]\s?arte|(?:di|su)\s(?:pittura|fotografi\w|arte|quadri|scultur\w)|a|ad|in)\s|\b(?:una|la|qualche|che|quale)\smostra\b", _I)
_NON_QUELLE = re.compile(r"\b(?:cinema|film|canin\w|felin\w|can[ei]|gatt[oi]|scambio|mercato|fier[ae]|allestir\w|organizz\w+|curator\w|(?:mia|mie|nostr\w)\smostr\w|scriv\w+|testo|comunicato)\b", _I)
_IN_GRANDE = re.compile(r"muse[oi]|palazz|castell|pinacotec|fondazione|triennale|moderna|gallerie d['’]italia|\bgam\b|\bpac\b|mudec|maxxi|macro|scuderie|hangar|reggia|mart\b|mambo|accademia|ducale|chiostro|villa|fabbrica|uffizi|osservatorio", _I)
_UNA_MOSTRA = re.compile(r'<a href="(/calendario-arte/[^"]{3,300})" class="link_mostre_list">(.{20,4000}?)</a>', re.S)
_PEZZO = lambda che: re.compile(rf'class="{che}"[^>]{{0,80}}>(.{{1,900}}?)</(?:span|h2)>', re.S)   # noqa: E731
_DATA, _LUOGO, _TITOLO = _PEZZO("data"), re.compile(r'class="occhiello"[^>]{0,80}>(.{1,900}?)<span class="title"', re.S), re.compile(r"<h2>(.{1,500}?)</h2>", re.S)
_DAL_AL = re.compile(r"Dal (\d{1,2}) (\w{3,10}) (\d{4}) al (\d{1,2}) (\w{3,10}) (\d{4})", _I)


def vuole_mostre(domanda: str) -> bool:
    return isinstance(domanda, str) and 8 < len(domanda) <= 300 and bool(_LE_MOSTRE.search(domanda + " ")) and not _NON_QUELLE.search(domanda)


def _elenco_mostre(pagina: str, citta: str) -> list[dict]:
    fuori = []
    for va, dentro in _UNA_MOSTRA.findall(pagina):
        quando, luogo, titolo = _DATA.search(dentro), _LUOGO.search(dentro), _TITOLO.search(dentro)
        m = _DAL_AL.search(_testo(quando[1])) if quando else None
        paese, _, dove = _testo(luogo[1]).partition("/") if luogo else ("", "", "")
        if not m or not titolo or cerca_bene._trattini(paese.strip()) != cerca_bene._trattini(citta):
            continue
        try:
            da, a = (datetime.date(int(m[i + 2]), giorno_giusto.MESI.index(m[i + 1].lower()) + 1, int(m[i])) for i in (1, 4))
        except ValueError:
            continue
        fuori.append({"url": "https://www.arte.it" + html.unescape(va), "titolo": _testo(titolo[1])[:120], "dove": dove.strip()[:90], "da": da, "a": a})
    return fuori


def _scheda_mostra(pagina: str) -> dict:
    def dopo(che: str, quanto: int) -> str:
        _, _, poi = pagina.partition(f'<span class="lato">{che}:</span>')   # la prima e basta: provarle tutte, in una pagina rotta, erano tre secondi
        dentro, fine, _ = poi[:3010].partition("</p>")
        t = _testo(dentro) if fine else ""
        return t if len(t) <= quanto else t[:quanto].rpartition(" ")[0] + "…"
    return {"orari": dopo("Orari", 260), "costa": dopo("Costo del biglietto", 200), "via": dopo("Indirizzo", 80)}


async def mostre(citta: str, domanda: str, giorni: list[datetime.date]) -> dict | None:
    """Le mostre aperte in quei giorni. None = la citta' li' non c'e', o non ce n'e' nessuna."""
    if not siti_lenti.si_aspetta(MOSTRE):
        return None
    url = MOSTRE + cerca_bene._trattini(citta)
    tutte = await siti_lenti.in_tempo(url, insieme([url], lambda p: _elenco_mostre(p, citta)), ATTESA + 1)
    tutte = list({m["url"]: m for m in tutte[0] or [] if any(m["da"] <= g <= m["a"] for g in giorni)}.values())
    if not tutte:
        return None
    sue = {p for p in re.findall(r"[^\W\d_]{4,}", cerca_bene._trattini(domanda).replace("-", " "))} - {"mostre", "mostra", "sono", "questo", "weekend", "orari", "prezzi", "dimmi", *cerca_bene._trattini(citta).split("-")}
    chiama = lambda m: len(sue & set(cerca_bene._trattini(f"{m['titolo']} {m['dove']}").split("-")))   # noqa: E731
    tutte.sort(key=lambda m: (-chiama(m), not _IN_GRANDE.search(m["dove"]), m["a"]))   # quella che ha nominato lui, poi i musei, e prima quelle che finiscono prima
    scelte = tutte[:SCHEDE]
    schede = await insieme([m["url"] for m in scelte], _scheda_mostra, SCHEDE, ATTESA)
    completa = lambda ms: sum(bool((ms[1] or {}).get(x)) for x in ("orari", "costa"))   # noqa: E731 - con meta' delle caselle vuote l'AI andava a cercarle una per una: 45 secondi (31/12/2026)
    scelte, schede = zip(*sorted(zip(scelte, schede), key=lambda ms: (-chiama(ms[0]), -completa(ms)))[:RIGHE])
    data = lambda g: f"{g.day} {giorno_giusto.MESI[g.month - 1]} {g.year}"   # noqa: E731
    righe = [" | ".join(x for x in (m["titolo"], ", ".join(y for y in (m["dove"], (s or {}).get("via")) if y), f"fino al {data(m['a'])}", f"orari: {(s or {}).get('orari') or 'non scritti lì'}", f"biglietto: {(s or {}).get('costa') or 'non scritto lì'}") if x) for m, s in zip(scelte, schede)]
    return {"titolo": f"Mostre a {citta} aperte {'il ' + data(giorni[0]) if len(giorni) == 1 else 'fra il ' + data(giorni[0]) + ' e il ' + data(giorni[-1])}", "url": url, "anche": True,
            "testo": "da Arte.it: per rispondere basta questo elenco. Dove l'orario o il biglietto non è scritto, dì che lì non c'è: mai metterlo a memoria. Nei giorni di festa gli orari possono cambiare",
            "elenco": "\n    ".join(righe) + (f"\n    (in tutto sono {len(tutte)})" if len(tutte) > len(scelte) else "")}
