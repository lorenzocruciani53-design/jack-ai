"""I prodotti nei negozi: chi chiede «una bici usata sotto i 200 euro» riceve oggetti veri col prezzo e il loro link (chiesto da Lorenzo il 30/12/2026).

Da un server Vinted e le pagine per prodotto di Wallapop si leggono, e le loro regole (robots.txt) lo permettono. Amazon, eBay, Subito e idealo
non fanno entrare i programmi: non si aggirano, si da' la loro ricerca gia' pronta coi filtri. Con Jack Code li apre il computer dell'utente.
Si aggiunge ai risultati di ricerca_web (ai_router), cosi' valgono gia' le regole su cosa puo' uscire. Al negozio va solo il nome della cosa."""
from __future__ import annotations

import asyncio
import json
import math
import re
import time
from dataclasses import replace
from html import unescape
from statistics import median
from urllib.parse import urlparse

from . import cerca_bene, preferenze, ricerca_profonda, search, solo_la_cosa

ATTESA = 7
QUANTI = 6
_NOMI = re.compile(r"(?i)\b(?:amazon|ebay|vinted|wallapop|subito(?:\.it|\s+it)|su\s+subito|idealo)\b")
_NOMINATI = {"vinted": "vinted", "wallapop": "wallapop", "subito": "subito", "ebay": "ebay", "amazon": "amazon", "idealo": "idealo"}
_COMPRA = re.compile(r"(?i)\b(?:compr\w+|acquist\w+|cerc(?:a|o|ami|are)|trov(?:a|ami|are|arne)|consigli\w*|miglior[ei]?|regal[oi]|usat[oaie]|seconda\s+mano|quanto\s+cost\w+|prezz[oi]|offert[ae]|economic\w+)\b")
_USATO = re.compile(r"(?i)\b(?:usat[oaie]|seconda\s+mano|vinted|wallapop)\b")
# Vuole prendersi una cosa: lo dice. «Quanto costa», «prezzo», «usato» e «migliore» da soli si dicono anche di una riparazione o di una multa (30/12/2026).
_LA_VUOLE = re.compile(r"(?i)\b(?:compr(?:o|i|a|are|armi|arlo|arla|arne|iamo|erei|asse)\b|acquist(?:o|are|arne|arlo|arla|erei)\b|cerc(?:o|ami|hiamo)\b|sto\s+cercando|trov(?:ami|arne|ane|amene)\b|mi\s+trovi|consigli(?:ami|armi|a)?\b|sceg(?:liere|lierei)|scelg\w+|vorrei\s+(?:un|una|uno|dei|delle|degli)\b|"
                       r"(?:cosa|quale|quali|che\s+\w+)\s+(?:\w+\s+)?(?:mi\s+)?(?:prend(?:o|ere|iamo|eresti)|conviene)\b|(?:mi|ci|gli|le)\s+serv(?:e|ono|irebbe)\s+(?:un|una|uno|dei|delle|degli)\b(?!\s+(?:mano|aiuto|consiglio|informazione))|regalar\w*|budget|(?:sotto|entro|massimo|max|meno\s+di)\s+(?:i\s+|gli\s+|ai\s+|di\s+)?\d+\s*(?:€|euro))")
# Di quella cosa parla, ma non la compra: un servizio, una regola, un lavoro, una notizia.
_NON_LA_COMPRA = re.compile(r"(?i)(?<!per\s)\b(?:ripar(?:o|are|arla|arlo|azion\w+)|aggiust\w+|sostituzione|smalt\w+|rottam\w+|assicura(?:re|zione|rla|rlo)|noleggi\w+|spedir\w*|spedit\w+|traslo\w+|manutenzion\w+|tagliand\w+|revision\w+|licenzi\w+|truff\w+|affidabil\w+|bonus|incentiv\w+|detrazion\w+|"
                            r"mult[ae]|normativ\w+|regolament\w+|legge|leggi|obbligator\w+|patentin\w+|targa|recesso|brevett\w+|fondator\w+|inventat\w+|azienda|bilanci\w*|fatturato|scioper\w+|commess\w+|assunzion\w+|assum\w+|stipendi\w*|eserciz\w+|allenament\w+|itinerar\w+|percors\w+|pist[ae]\s+ciclabil\w+)\b"
                            r"|(?<!per\s)\b(?:lavar\w+|pulir\w+|pulizia)\b|\b(?:notizi\w+|rubat\w+|denunci\w+|poesi\w+|un\s+meccanico|riparator\w+)\b|\b(?:il|del|al|di|un)\s+trasporto\b|\bregole\b|\bofferte\s+(?:di\s+)?lavoro\b|\blavoro\s+(?:da|come|in|a)\b|(?<!con\s)(?<!in\s)\bgaranzia\b(?!\s+(?:di|inclusa|compresa))|\bprezzo\s+medio\b|\b(?:storia|significato)\s+(?:di|del|dell|della)\b|\bmodo\s+(?:di|per)\b|\bposizione\b"
                            # «quanto costa ricaricare un monopattino?»: un lavoro. «Trovami una canzone che parla di scarpe», «il manuale della lavatrice»: cerca un'altra cosa.
                            r"|\bquanto\s+cost\w+\s+(?:far(?:e|mi|si)?\s+)?(?!(?:compr|acquist|prend|aver)\w*)\w{2,}(?:are|ere|ire|rre)\b|\btagli[ae]\s+giust\w+|\b(?:quale|che)\s+taglia\b|\bconsigli(?:o)?\s+(?:per|su\s+come)\s+\w+(?:are|ere|ire)\b"
                            r"|\b(?:cerc\w+|trov\w+|consigli\w+|sceg\w+|scelg\w+|serv\w+|vorrei|mostra\w*)\s+(?:(?:un|uno|una|il|lo|la|i|gli|le|dei|delle|degli|qualche|l'|un'|alcun[ie])\s*)?(?:\w+\s+)?(?:canzon\w+|video\w*|manual[ei]|libretto|istruzion\w+|grupp[oi]|ide[ae]|nom[ei]|fras[ei]|foto|immagin\w+|disegn\w+|tutorial|spiegazion\w+|articol[oi]\s+(?:di|su)|officin\w+|negozi[oi]?|test|ricett\w+|libr[oi]|raccont\w+|storia|storie|schem[ai]|numero\s+di\s+(?:serie|telefono)|assistenza|parchegg\w+|post[oi]|scus[ae])\b|\bmiglior[ei]?\s+post[oi]\b|\blavorare\s+(?:in|per|da)\b(?!\s+casa)")
_CE_L_HA = re.compile(r"(?i)\b(?:(?:ho|abbiamo|ha|hanno)\s+(?:\w+\s+)?(?:compra|acquista|pres|ordina|regala)\w*|mi\s+(?:è|e')\s+arrivat\w+|non\s+(?:si\s+|mi\s+)?(?:accend\w+|funziona\w*|part[eo]\w*|caric\w+|va|scalda|scarica|legge|collega|apre|chiude)\b|si\s+(?:è|e')\s+(?:rott|blocca|guasta|macchia|scarica|stacca)\w*|perd(?:e|ono)\s+acqua|fa\s+rumore)"
                      r"|^\W*(?:come|perch[eé]|chi|quando|si\s+pu[oò]|posso|cosa\s+(?:succede|significa))\b(?!\s+(?:\w+\s+){0,2}(?:sceg|scelg|compr|risparmi))|\bcome\s+(?:si\s+|la\s+|lo\s+|posso\s+|faccio\s+a\s+|devo\s+)?(?!regalo|dono)(?:pul|lav|mont|install|colleg|configur|resett|us[aio]|ripar|togli|rimuov|sblocc|aggiorn|smont|conserv)\w*|\bche\s+(?:faccio|devo\s+fare)\b|\bcosa\s+(?:faccio|fare)\b")
_NON_USATO_COSI = re.compile(r"(?i)\b(?:pi[uù]|meno|molto|poco|è|e'|sono|viene|vengono|era|erano|stat[oaie]|ho|ha|hai|hanno|abbiamo|quant[oaie]|come)\s+usat[oaie]\b")
_DA_ALTRE_PARTI = re.compile(r"(?i)\b(?:hotel|albergh?\w*|b&b|vol[oi]\b|tren[oi]\b|bigliett\w+|appartament\w+|cas[ae]\s+(?:in|a)\b|affitt\w+|ristorant\w+|pizzeri\w+|medic\w+|farmac\w+|azion[ei]\b|bitcoin|"
                             r"assicurazion\w+|mutu\w+|abbonament\w+|benzin\w+|ricett\w+|film\b|vacanz\w+|avvocat\w+|dentist\w+|idraulic\w+|corso\b|corsi\b)")
_COMUNI = re.compile(r"(?i)\b(?:aspirapolver\w+|lavatric\w+|lavastovigli\w+|asciugatric\w+|frigorifer\w+|condizionator\w+|ventilator[ei]|televisor\w+|smart\s?tv|smartphone|iphone|cellular[ei]|tablet|ipad|notebook|"
                     r"portatil[ei]|macbook|smartwatch|monitor|stampant[ei]|bici\w*|monopattin\w+|cuffie|auricolar\w+|passeggin\w+|seggiolin\w+|divan[oi]|materass\w+|scrivani[ae]|playstation|ps[45]|xbox|nintendo|trapan[oi]|tosaerba|tostapane|frullator[ei]|"
                     r"ferro\s+da\s+stiro|forn[oi]\s+a\s+microonde|microonde|soundbar|giradischi|chitarr[ae]|drone|fotocamer\w+|occhial[ei]\s+da\s+sole|tv\s+(?:da\s+)?\d\d)\b")
_VESTITI = re.compile(r"(?i)\b(?:scarp\w+|sneaker\w*|stival\w+|sandal\w+|magli\w+|felp\w+|giacc\w+|giubbott\w+|cappott\w+|pantalon\w+|jeans|gonn\w+|vestit\w+|abit[oi]|camici\w+|bors[ae]|zain\w+|cintur\w+|nike|adidas|"
                      r"zara|gucci|levi'?s|jordan)\b")
_ACCESSORI = re.compile(r"(?i)\b(?:scatol\w+|cover|custodi\w+|pellicol\w+|ricamb\w+|per\s+pezzi|non\s+funzion\w+|rott[oa]|stringhe|lacci|solo\s+box|vuot[oa])\b")
_ROTTO = re.compile(r"(?i)\b(?:problem\w+|guast\w+|difett\w+|rott[oaie]|bloccat[oaie]|non\s+(?:funzion\w+|si\s+accend\w+)|per\s+(?:pezzi|ricambi))\b")
_SANO = re.compile(r"(?i)\b(?:senza|nessun\w*|zero|alcun)\s+(?:problem\w+|difett\w+|guast\w+)")
_INUTILI = frozenset("un una uno il lo la i gli le di da in su per con del della dei delle paio mi che buon buona nuovo nuova usato usata".split())
_VINTED = re.compile(r'href="(?:https://www\.vinted\.it)?(/items/\d{5,15}[\w%-]{0,300})(?![\w%-])[^"<>]{0,600}"[^<>]{0,1500}>(?:<span[^<>]{0,600}>[,\s]{0,20}</span>){0,6}<span[^<>]{0,600}>([^<]{8,400})</span>')
_ARTICOLO = re.compile(r"^(?P<nome>.{0,300}?)(?:, brand: (?P<marca>.{0,60}?))?(?:, condizioni: (?P<stato>.{0,60}?))?(?:, taglia: (?P<taglia>.{0,60}?))?, (?P<prezzo>\d[\d.]*[.,]\d\d) €(?:, (?P<tutto>\d[\d.]*[.,]\d\d) €)?$")
_WALLAPOP = re.compile(r"https://it\.wallapop\.com/[a-z0-9-]+/[a-z0-9-]+/?")
_TENUTI: dict[str, tuple[float, list[dict]]] = {}


def _soldi(testo: str) -> float:
    testo = testo.replace(",", ".")
    intero, _, centesimi = testo.rpartition(".")
    return float(intero.replace(".", "") + "." + centesimi)


def _euro(n: float) -> str:
    return f"{n:.2f}".replace(".", ",").removesuffix(",00") + " €"


def vuole(testo, chiesto="") -> cerca_bene.Voluto | None:
    """Che cosa vuole comprare, o None se non cerca un prodotto. chiesto: le sue parole, quando «testo» e' la ricerca scritta dall'AI: da li' solo
    il prezzo e se lo vuole usato, il resto non esce."""
    t, sue = " ".join(str(testo or "").split())[:400], " ".join(str(chiesto or "").split())[:400]
    tutto = f"{t} {sue}".strip()
    # «Una borsa per mia zia», «la mia lavatrice non va, quale mi consigli?»: si cerca lo stesso, ma al negozio va solo la parola «borsa», mai la zia.
    di_casa = [m[0] for m in cerca_bene._NON_E_UNA_RICERCA.finditer(tutto)]
    if di_casa and not (_LA_VUOLE.search(sue or t) and (_COMUNI.search(t) or _VESTITI.search(t)) and all(re.match(r"(?i)\W*(?:mi[oae]i?|nostr\w)\b", m) for m in di_casa)):
        return None
    if not t or _DA_ALTRE_PARTI.search(tutto) or not (cerca_bene.e_una_ricerca(tutto) or _COMPRA.search(tutto) or _LA_VUOLE.search(tutto)):
        return None
    la_vuole = _LA_VUOLE.search(sue or t)   # quello che vuole lo dicono le parole sue, non quelle scelte dall'AI per cercare
    if _NON_LA_COMPRA.search(tutto) or _CE_L_HA.search(sue or t) and not la_vuole:
        return None
    marca = re.sub(r"(?i)\bair\s+max\b", "airmax", t)   # «air max 42 sotto i 50»: «max 42» non e' un prezzo
    v = cerca_bene.capisci(marca)
    cosa = re.sub(r"(?i)\bairmax\b", "air max", v.cosa)
    cosa = _NOMI.sub(" ", re.sub(r"(?i)\b(?:su|da)\s+(?=(?:amazon|ebay|vinted|wallapop|subito|idealo)\b)|\bmi\s+compro\b|\bmiglior[ei]?\b|\bquale\b", " ", cosa))
    cosa = " ".join(cosa.split())[:80].strip(" ,.?")
    if di_casa:
        cosa, v = "", replace(v, dove="")
    if (di_casa or len(cosa.split()) > 6) and la_vuole and (nome := _COMUNI.search(t) or _VESTITI.search(t)):   # «la mia lavatrice non funziona più, quale mi consigli?»: al negozio va la cosa, non la storia
        cosa = nome[0]
    cosa = solo_la_cosa.per_chi_vende(cosa).strip(" ,.?")
    if len(cosa) < 3 or len(cosa.split()) > 9 or cerca_bene.si_fa_fare(cosa) or cerca_bene._NON_SI_COMPRA.search(cosa):   # «un tecnico per la lavatrice», «riparare il frigorifero», «un negozio di scarpe a Bari»: non lo vende Amazon
        return None
    if not v.massimo and (soldi := re.search(r"(?i)\bbudget\s+(?:di\s+|massimo\s+)?(\d{1,5})\b", tutto)):
        v = replace(v, massimo=int(soldi[1]))
    if sue and not (v.massimo or v.minimo):
        suo = cerca_bene.capisci(re.sub(r"(?i)\bair\s+max\b", "airmax", sue))
        v = replace(v, minimo=suo.minimo, massimo=suo.massimo)
    un_oggetto = v.massimo or cerca_bene._COSE.search(t) or _COMUNI.search(t) or _VESTITI.search(t)
    usato = _USATO.search(_NON_USATO_COSI.sub(" ", tutto))
    if not (un_oggetto and (usato or _NOMI.search(tutto) or _COMPRA.search(tutto) or la_vuole) or la_vuole and (usato or _NOMI.search(tutto)) or re.search(r"(?i)\bsu\s+(?:amazon|ebay|vinted|wallapop|subito|idealo)\b", tutto) or usato and _COMPRA.search(_USATO.sub(" ", tutto))):
        return None
    return replace(v, cosa=cosa, usato=bool(usato))


def da_vinted(html: str) -> list[dict]:
    fuori = {}
    for strada, scritta in _VINTED.findall(html):
        if m := _ARTICOLO.match(unescape(scritta).replace("\xa0", " ").strip()):
            fuori.setdefault(strada, {"nome": m["nome"], "prezzo": _soldi(m["tutto"] or m["prezzo"]), "negozio": "Vinted", "url": "https://www.vinted.it" + strada,
                                      "note": ", ".join(x for x in (m["marca"], m["stato"], m["taglia"] and f"taglia {m['taglia']}", "protezione acquisti compresa, spedizione esclusa" if m["tutto"] else "") if x)})
    return list(fuori.values())


def dentro_lo_script(html: str, nome: str) -> str:
    """Quello che sta fra <script id="nome"…> e </script>, o vuoto. Senza espressioni regolari: su una pagina lunga e strana ci mettevano secondi."""
    qui = html.find(f'id="{nome}"')
    apre = html.find(">", qui, qui + 2000) if qui >= 0 else -1
    chiude = html.find("</script>", apre) if apre >= 0 else -1
    return html[apre + 1:chiude] if chiude > 0 else ""


def da_wallapop(html: str) -> list[dict]:
    try:
        voci = json.loads(dentro_lo_script(html, "__NEXT_DATA__"))["props"]["pageProps"]["seoLandingData"]["items"]
    except (TypeError, KeyError, ValueError, RecursionError):
        return []
    if not isinstance(voci, list):   # pagina senza annunci, o cambiata: si legge come le altre
        return []
    return [{"nome": str(v["title"]), "prezzo": float(v["price"]), "negozio": "Wallapop", "url": f"https://it.wallapop.com/item/{v['slugId']}",
             "note": " ".join(str(v.get("description") or "").split())[:140]}
            for v in voci if isinstance(v, dict) and isinstance(v.get("price"), (int, float)) and math.isfinite(v["price"]) and v.get("title") and re.fullmatch(r"[\w-]+", str(v.get("slugId") or ""))
            and v.get("currency") == "EUR" and not v.get("sold") and not v.get("reserved")]


async def _pagina(url: str) -> str:
    from . import webpage
    async with webpage._cliente(ATTESA, webpage.MAX_PAGINA_BYTES) as client:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)", "Accept-Language": "it"})
    return r.text if r.status_code == 200 else ""


async def _su_vinted(v) -> list[dict]:
    return await asyncio.to_thread(da_vinted, await _pagina(cerca_bene._vinted(v, "vinted.it")))


async def _su_wallapop(v) -> list[dict]:
    """La sua ricerca non vuole programmi; le pagine «iPhone 13 usati» si', e le trova il motore di ricerca."""
    trovate = await asyncio.to_thread(search.risultati_subito, f"{v.cosa} usati wallapop italia", 8)
    pagina = next((r["url"] for r in trovate if _WALLAPOP.fullmatch(r["url"]) and "/item/" not in r["url"]), "")
    return await asyncio.to_thread(da_wallapop, await _pagina(pagina)) if pagina else []


def adatti(voci: list[dict], v) -> list[dict]:
    """Quelli che sono davvero la cosa chiesta e stanno nel prezzo, i piu' vicini alle sue parole per primi."""
    parole = [p for p in re.findall(r"[\w']+", v.cosa.lower()) if p not in _INUTILI]
    fuori = []
    for x in voci:
        nome = f"{x['nome']} {x['note']}".lower()
        punti = sum(bool(re.search(rf"\b{re.escape(p[:-1] if len(p) > 4 and p.isalpha() else p)}", nome)) for p in parole)
        numeri = [p for p in parole if any(c.isdigit() for c in p)]
        if (punti * 3 < len(parole) * 2 or any(not re.search(rf"\b{re.escape(n)}\b", nome) for n in numeri) or v.massimo and x["prezzo"] > v.massimo
                or v.minimo and x["prezzo"] < v.minimo or _ACCESSORI.search(x["nome"]) and not _ACCESSORI.search(v.cosa)):
            continue
        if _ROTTO.search(_SANO.sub(" ", nome)) and not _ROTTO.search(v.cosa) or re.search(rf"\b(?:per|for|para|pour)\s+(?:\w+\s+)?{re.escape(parole[0])}", x["nome"].lower()):
            continue   # rotto, o una cosa «per» quella
        fuori.append((-punti, x["prezzo"] if v.meno_caro else 0, len(fuori), x))
    if len(fuori) >= 5:   # un telecomando a 55 euro fra le console a 500: costa troppo poco per essere la cosa chiesta
        meta = median(y[3]["prezzo"] for y in fuori)
        fuori = [y for y in fuori if y[3]["prezzo"] >= meta * (0.15 if _VESTITI.search(v.cosa) else 0.3)]
    return [x for *_, x in sorted(fuori, key=lambda y: y[:3])]


async def _tenuto(nome: str, fai, v) -> list[dict]:
    chiave, ora = f"{nome}|{v.cosa.lower()}|{v.minimo}|{v.massimo}|{v.meno_caro}", time.time()
    if (visto := _TENUTI.get(chiave)) and ora - visto[0] < 600:
        return visto[1]
    try:
        voci = await asyncio.wait_for(fai(v), ATTESA)
    except Exception as exc:  # noqa: BLE001 - un negozio che non risponde non ferma gli altri
        print(f"[negozi] {nome}: {type(exc).__name__}", flush=True)
        return []
    while len(_TENUTI) >= 200:
        _TENUTI.pop(next(iter(_TENUTI)))
    _TENUTI[chiave] = (ora, voci)
    return voci


async def cerca(testo, consentiti: list[str] | None = None, chiesto="") -> str:
    """Da aggiungere ai risultati della ricerca, o vuoto."""
    v = vuole(testo, chiesto)
    if not v:
        return ""
    nominati = {n for n in _NOMINATI if any(n == m[0].lower().split(".")[0].split()[-1] or n == "subito" and "subito" in m[0].lower() for m in _NOMI.finditer(f"{testo} {chiesto}"))}
    si_puo = lambda dominio: preferenze.dominio_consentito(dominio, consentiti or [])
    leggibili = {n: fai for n, fai, dominio in (("vinted", _su_vinted, "vinted.it"), ("wallapop", _su_wallapop, "it.wallapop.com"))
                 if si_puo(dominio) and (n in nominati or not nominati and (n == "vinted" if _VESTITI.search(v.cosa) else n == "wallapop" and v.usato))}
    # «Cuffie su Amazon»: Amazon non si legge e la ricerca trova solo le sue pagine; i modelli buoni stanno nelle guide all'acquisto.
    guide = await ricerca_profonda.subito(f"migliori {v.cosa}" + (f" sotto {v.massimo} euro" if v.massimo else "") + " guida all'acquisto", consentiti) if nominati and not v.usato and not leggibili else ""
    letti = await asyncio.gather(*(_tenuto(n, fai, v) for n, fai in leggibili.items()))
    voci = [x for sue in letti for x in adatti(sue, v)[:QUANTI if len(leggibili) == 1 else QUANTI // 2 + 1]]
    pronte = [(nome, fai(v, dominio)) for n, nome, fai, dominio in (("subito", "Subito", cerca_bene._subito, "subito.it"), ("ebay", "eBay", cerca_bene._ebay, "ebay.it"),
              ("vinted", "Vinted", cerca_bene._vinted, "vinted.it"), ("amazon", "Amazon", cerca_bene._amazon, "amazon.it"), ("idealo", "idealo", cerca_bene._IDEALO, "idealo.it"))
              if si_puo(dominio) and (n in nominati or not nominati and (n in ("subito", "ebay") or n == "vinted" and n in leggibili if v.usato else n in ("amazon", "idealo", "ebay")))]
    if not (voci or pronte):
        return ""
    righe = ["NEGOZI, per consigliare che cosa comprare:"]
    if voci:
        righe += ["Annunci letti adesso (prezzi veri di questo momento):"]
        righe += [f"- {' '.join(x['nome'].split())[:90]}: {_euro(x['prezzo'])} su {x['negozio']}. {x['note']} ({x['url']})" for x in voci]
        if v.dove:
            righe.append(f"  Questi annunci NON sono solo di {v.dove}: dillo. Quelli di {v.dove} li fa vedere la ricerca pronta di Subito.")
        elif any(x["negozio"] == "Wallapop" for x in voci):
            righe.append("  Il venditore può essere anche all'estero: prima di comprare si guardano la spedizione e dove si trova.")
    if pronte:
        righe += ["Ricerche già pronte coi suoi filtri, che NON hai letto:"] + [f"  {nome} {url}" for nome, url in pronte if urlparse(url).scheme == "https"]
    if voci:
        righe.append("Consiglia due o tre cose, con prezzo e link di ognuna e perché proprio quelle; poi i link delle ricerche pronte. Prezzi, modelli e annunci solo da qui o "
                     "dalle pagine lette, mai a memoria. Per l'usato da un privato: pagare dentro il sito, e un prezzo troppo basso è un cattivo segno.")
    else:
        tetto = f" Non hai visto quali stanno sotto i {v.massimo} €: di' «prezzo da controllare», mai che ci stanno, se la pagina letta non ne scrive il prezzo." if v.massimo else ""
        righe.append("Prezzi e annunci di questi negozi NON li hai visti: dillo in una riga. Consiglia due o tre modelli presi solo dalle pagine lette qui sotto, ognuno col motivo, "
                     f"il link della pagina che ne parla e il prezzo se c'è scritto.{tetto} Di' anche che cosa guardare per scegliere, poi dai i link delle ricerche pronte.")
    if guide:
        righe.append("\nGUIDE ALL'ACQUISTO:\n" + guide[:4000])
    return "\n".join(righe)


def del_web(testo: str) -> str:
    """Com'e' andata la ricerca, per chi deve giudicarla: con degli annunci letti il testo intero, se no solo quello che ha trovato il web («Errore: i motori non rispondono», ""). I link gia' pronti ci sono sempre, e non vogliono dire che si e' trovato qualcosa."""
    if not testo.startswith("NEGOZI, per consigliare") or "\nAnnunci letti adesso" in testo or "\nGUIDE ALL'ACQUISTO:\n" in testo:
        return testo
    return testo.partition("\n\nDAL WEB:\n")[2]


def letto(testo: str) -> str:
    """Di quello che si aggiunge alla ricerca, solo quello che sta scritto li': gli annunci, le guide, le pagine del web. Le istruzioni per l'AI («non hai visto quali stanno sotto i 300 €») non sono prezzi trovati."""
    mio, _, web = testo.partition("\n\nDAL WEB:\n")
    mio, _, guide = mio.partition("\nGUIDE ALL'ACQUISTO:\n")
    return "\n".join([*(r for r in mio.split("\n") if r.startswith("- ") or " https://" in r), *(x for x in (guide, web) if x)])


async def unisci(ricerca, testo, consentiti: list[str] | None = None, chiesto="") -> str:
    """I risultati della ricerca (da aspettare) coi negozi sopra, cercati insieme. Un guaio nei negozi non toglie la ricerca."""
    testo_web, negozi = await asyncio.gather(ricerca, cerca(testo, consentiti, chiesto), return_exceptions=True)
    if isinstance(testo_web, BaseException):
        raise testo_web
    if isinstance(negozi, BaseException):
        print(f"[negozi] {type(negozi).__name__}", flush=True)
        negozi = ""
    return "\n\nDAL WEB:\n".join(x for x in (negozi, testo_web) if x)


def della_pagina(url: str, html: str) -> str:
    """Un link a una ricerca di Vinted o a una pagina di Wallapop: i suoi oggetti, uno per riga. Vuoto: si legge come le altre."""
    host = (urlparse(url).hostname or "").lower()
    voci = da_vinted(html) if host in ("www.vinted.it", "vinted.it") else da_wallapop(html) if host == "it.wallapop.com" else []
    return "\n".join(f"- {' '.join(x['nome'].split())[:90]}: {_euro(x['prezzo'])}. {x['note']} ({x['url']})" for x in voci[:40])
