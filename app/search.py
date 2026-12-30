"""Ricerca web gratuita (nessuna API key), usata come contesto per le risposte quando
l'utente attiva 'Ricerca web'.

La libreria ddgs sa leggere più motori senza chiave (Yahoo, DuckDuckGo, Startpage, Mojeek...).
Qui si chiede a ognuno per conto suo, tutti insieme, e vale il primo che risponde con pagine
che c'entrano: un motore bloccato o lento non fa aspettare e non fa fallire la ricerca (_in_gara).
"""
from __future__ import annotations

import contextvars
import re
import time
import unicodedata
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from urllib.parse import urlparse

import httpx
from ddgs import DDGS

from . import config

# Il timeout di 5 secondi usato di default dalla libreria è pensato per una rete rapida:
# con il server su Render (più lento a volte) un margine maggiore evita fallimenti
# spuri quando i motori sono solo un po' lenti a rispondere, non davvero irraggiungibili.
_TIMEOUT_SECONDI = 12
# Se i motori sono lenti per davvero non si fanno tre giri da dodici secondi: chi aspetta la risposta sta fermo mezzo minuto e oltre (30/12/2026).
_IN_TUTTO = 15

# Domini tenuti fuori dai risultati: non per forza inaffidabili in assoluto, ma scartati su
# richiesta esplicita dell'utente (10/12/2026) o perché il contenuto è scritto da chiunque
# (wiki collaborative) senza controllo editoriale, oppure noti per essere spesso spam/clickbait.
# Non blocca comunque leggi_pagina_web: se l'utente manda lui stesso un link a uno di questi
# siti, Jack lo legge comunque (la scelta è dell'utente in quel caso, non della ricerca).
DOMINI_ESCLUSI = {
    "wikipedia.org", "quora.com", "pinterest.com", "pinterest.it", "answers.com",
}

# Domini messi per primi quando compaiono tra i risultati (a parità di quello che la ricerca
# stessa considera pertinente): fonti istituzionali, scientifiche o giornalistiche consolidate,
# non un sito qualsiasi che tratta lo stesso argomento.
DOMINI_AUTOREVOLI = {
    "ansa.it", "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk", "corriere.it",
    "repubblica.it", "ilsole24ore.com", "gazzettaufficiale.it", "treccani.it",
    "who.int", "nih.gov", "cdc.gov", "nature.com", "sciencedirect.com",
}
_SUFFISSI_AUTOREVOLI = (".gov", ".gov.it", ".edu", ".int")


def _dominio(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _escluso(url: str) -> bool:
    host = _dominio(url)
    return any(host == d or host.endswith("." + d) for d in DOMINI_ESCLUSI)


def _autorevole(url: str) -> bool:
    host = _dominio(url)
    return any(host == d or host.endswith("." + d) for d in DOMINI_AUTOREVOLI) or host.endswith(_SUFFISSI_AUTOREVOLI)


# Parole che segnalano una richiesta sull'attualità molto recente: in quel caso si chiede
# alla ricerca di preferire risultati freschi (ultima settimana) invece che di qualsiasi
# epoca, così "cosa è successo oggi su.." non pesca per sbaglio un articolo di anni fa.
_PAROLE_RECENTI = re.compile(
    # «ora» vuol dire adesso, ma non in «a che ora apre», «mezz'ora», «ogni ora», «1 ora»: li' chiedere solo pagine
    # dell'ultima settimana nascondeva quella giusta (22/12/2026).
    r"\b(oggi|adesso|(?<!\bche )(?<!\bogni )(?<!['’])(?<!\d )(?<!\buna )ora(?! legale| solare| di punta)|ultime notizie|ultima notizia|ultimo aggiornamento|"
    r"appena successo|in queste ore|stamattina|stasera|breaking news)\b",
    re.I,
)


def _brave(query: str, quanti: int, recenti: bool = False) -> list[dict]:
    """La riserva ufficiale (solo con BRAVE_API_KEY): stessi campi dei risultati di ddgs."""
    if not config.BRAVE_API_KEY:
        return []
    try:
        r = httpx.get("https://api.search.brave.com/res/v1/web/search", timeout=_TIMEOUT_SECONDI,
                      params={"q": query[:400], "count": min(20, quanti), **({"freshness": "pw"} if recenti else {})},
                      headers={"X-Subscription-Token": config.BRAVE_API_KEY, "Accept": "application/json"})
        r.raise_for_status()
        voci = ((r.json() or {}).get("web") or {}).get("results") or []
    except Exception as exc:  # noqa: BLE001 - anche la riserva puo' mancare: resta nei log
        print(f"[ricerca] riserva non riuscita: {type(exc).__name__}", flush=True)
        return []
    return [{"title": v.get("title") or "", "href": v.get("url") or "", "body": re.sub(r"<[^>]+>", "", v.get("description") or "")}
            for v in voci if v.get("url")]


def _corta(query) -> str:
    """Ai motori va una ricerca, mai una pagina intera di testo."""
    return " ".join(str(query or "")[:2000].split())[:400]


# Brave, nella sua pagina pubblica, adesso al posto degli indirizzi mette un codice («/go/v1/…»): dieci risultati e nessuno che si possa aprire, e riempivano l'elenco al posto di quelli buoni (28/12/2026). Il
# suo servizio ufficiale, con la chiave, l'indirizzo lo da'.
_MOTORI = ("yahoo", "duckduckgo", "startpage", "mojeek")


# Da certi computer i motori, invece di rispondere di no, danno risultati a caso: per «materasso matrimoniale offerta» arrivavano righelli per cucire e siti per adulti (30/12/2026, prove dal vero).
# Un risultato che non ha nemmeno una delle parole cercate non e' un risultato. Queste non contano: stanno dappertutto.
_DAPPERTUTTO = frozenset(
    "miglior migliore migliori meglio prezzo prezzi costo costa costi quanto quanti quanta quante quale quali dove come quando cosa offerta offerte sconto sconti economico economici economica economiche online sito siti ufficiale ufficiali "
    "recensione recensioni opinioni confronto confronta classifica guida elenco lista nuovo nuova nuovi nuove oggi domani stasera adesso questo questa questi queste sono della dello delle degli dell nella nelle negli dalla dalle dagli sulla sulle "
    "sugli alla alle agli allo senza sotto sopra meno fino oltre circa entro massimo minimo euro italia italiano italiani italiana gratis vicino vicina vicini telefono numero indirizzo contatti orari orario informazioni info acquisto acquistare "
    "comprare vendita trova trovare cerca cercare vorrei fare avere best price prices cost cheap near with from what where when which about review reviews buy online".split())
_PER_ADULTI = re.compile(r"porn|xhamster|xvideos|xnxx|bokep|redtube|youporn|hentai|onlyfans|camgirl|escort", re.I)


def _piatta(testo) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(testo or "").lower()) if not unicodedata.combining(c))


# «Amazon» sta nell'indirizzo di qualunque cosa venda Amazon.
_SITI_GRANDI = frozenset("amazon ebay google facebook instagram youtube tiktok whatsapp subito booking wikipedia reddit".split())
_CORTE = frozenset("che con per una uno gli dei del nel sul dal piu non tra fra due tre sei the and for you are how who his her via che mia mio tua tuo sua suo poi gia cui ogni solo dai fai sia era".split())


# Le pagine lo scrivono in un altro modo: «ps5» → «PlayStation 5», «Rome weather» → «Meteo Roma». Senza, i risultati giusti si buttavano tutti (30/12/2026).
_ALTRI_NOMI = {"ps5": "playstation", "ps4": "playstation", "rome": "roma", "milan": "milano", "florence": "firenze", "venice": "venezia", "naples": "napoli", "turin": "torino", "genoa": "genova", "weather": "meteo", "wetter": "meteo", "clima": "meteo"}


def in_tema(query, trovati: list[dict]) -> list[dict]:
    """Via i risultati a caso. Se parla di quello che si cerca almeno uno su tre, il motore funziona e restano tutti; se no restano solo quelli che ne parlano, anche nessuno. Se le parole sono tutte generiche non si sa dire."""
    piatta = _piatta(query)
    if not _PER_ADULTI.search(piatta):
        trovati = [r for r in trovati if not _PER_ADULTI.search(_dominio(str(r.get("href") or r.get("url") or "")))]
    parole = {p for p in re.findall(r"[^\W_]{3,}", piatta) if p not in _DAPPERTUTTO and p not in _CORTE and not p.isdigit()}
    sue, siti = parole - _SITI_GRANDI, parole & _SITI_GRANDI
    sue |= {_ALTRI_NOMI[p] for p in sue if p in _ALTRI_NOMI}
    if not parole or re.search(r"[^\x00-\u024f\u2000-\u20bf]", piatta):   # in russo, in arabo, in cinese le parole si scrivono in tanti modi
        return trovati
    cercate = re.compile("|".join(rf"\b{re.escape(p)}\b" if len(p) == 3 else re.escape(p[:max(4, len(p) - 3)][:7]) for p in sorted(sue | (siti if len(sue) < 2 else set()))) or r"(?!)")
    buoni = [r for r in trovati if cercate.search(_piatta(f"{r.get('title') or r.get('titolo') or ''} {r.get('body') or r.get('testo') or ''} {r.get('href') or r.get('url') or ''}"))]
    return trovati if len(buoni) * 3 >= len(trovati) else buoni


def _si_aprono(trovati) -> list[dict]:
    return [r for r in trovati if str(r.get("href") or "").startswith(("http://", "https://"))]


def _scolla(trovati: list[dict]) -> list[dict]:
    """Yahoo a volte mette nel primo risultato anche i titoli e i testi di quelli dopo, uno attaccato all'altro («Ultimo Tickets - TicketOneUltimo Roma 2027 biglietti…»): resta il suo (30/12/2026)."""
    puliti = [dict(r) for r in trovati]
    for campo in ("title", "body"):
        tutti = [str(r.get(campo) or "") for r in trovati]
        for i, suo in enumerate(tutti):
            tagli = [n for j, altro in enumerate(tutti) if j != i and 12 <= len(altro) < len(suo) and (n := suo.find(altro[:40])) > 0]
            if len(set(tagli)) > 1 or tagli and suo[tagli[0] - 1].isalnum():
                puliti[i][campo] = suo[:min(tagli)].strip()
    return puliti


# ---- chi risponde per primo. Chiesti in un colpo solo, la libreria ne aspetta due alla volta e in ordine sparso: con uno muto (DuckDuckGo, da qui e dai computer di prova) una ricerca stava ferma 12 secondi, a volte 27,
# e una su otto finiva con «i motori non rispondono» mentre un altro le pagine le dava in tre (30/12/2026).
_VOLTE = {"yahoo": 6}   # una volta su quattro dice «niente» anche se le pagine ci sono, e un secondo dopo le da' (22/12/2026); a volte lo dice tre volte di fila
_PAUSA = 0.35   # prima di richiederglielo; ogni volta un po' di piu'
_DI_RISERVA = {"mojeek"}   # ha un archivio suo, piu' povero: vale se gli altri non hanno niente
_RIPOSO = 600.0   # chi non risponde in tempo non si interroga per dieci minuti: aspettarlo non serve, e ogni richiesta appesa occupa memoria
_a_riposo: dict[str, float] = {}
# Non «nessun risultato»: Jack diceva «non risultano scioperi domani» senza aver potuto cercare (21/12/2026). Lo stesso quando danno solo pagine a caso (30/12/2026).
NON_RISPONDONO = "Errore: la ricerca sul web adesso non funziona (i motori non rispondono, o danno pagine che non c'entrano). Non e' «nessun risultato»."


def _chiedi(motore: str, query: str, quanti: int, limite: str | None, attesa: float, volta: int = 0) -> list[dict]:
    if volta:
        time.sleep(_PAUSA * volta)
    return _scolla(_si_aprono(DDGS(timeout=attesa).text(query, max_results=quanti, timelimit=limite, backend=motore, region="it-it") or []))


def _in_gara(query: str, quanti: int, limite: str | None = None, attesa: float = _TIMEOUT_SECONDI, entro: float = _IN_TUTTO, bastano: int = 3) -> list[dict]:
    """Tutti i motori insieme, ognuno per conto suo: i risultati che c'entrano del primo che ne ha «bastano»; se ne hanno meno, quelli di tutti. [] se nessuno risponde."""
    ora = time.monotonic
    fine, guasti = ora() + entro, []
    chi = [m for m in _MOTORI if _a_riposo.get(m, 0.0) <= ora()] or list(_MOTORI)
    gruppo = ThreadPoolExecutor(max_workers=len(chi), thread_name_prefix="motore")

    def parte(motore: str, volta: int = 0):   # ognuno porta con se' quello che la richiesta sa: chi cerca, e il web finto di una prova
        return gruppo.submit(contextvars.copy_context().run, _chiedi, motore, query, quanti, limite, attesa, volta)
    corse, volte, tenuti = {parte(m): m for m in chi}, dict.fromkeys(chi, 1), {}
    try:
        while corse and (resta := fine - ora()) > 0:
            for f in sorted(wait(corse, timeout=resta, return_when=FIRST_COMPLETED)[0], key=lambda f: _MOTORI.index(corse[f])):
                motore = corse.pop(f)
                try:
                    buoni, muto = in_tema(query, f.result()), False
                except Exception as exc:  # noqa: BLE001 - «No results found.» o un guasto: per chi cerca e' lo stesso
                    buoni, muto = [], "timeout" in type(exc).__name__.lower() or "timed out" in str(exc).lower()
                    guasti.append(f"{motore} {type(exc).__name__}")
                if buoni:
                    tenuti[motore] = buoni
                    fine = min(fine, ora() + 2)   # se sono pochi si aspettano gli altri, ma non molto
                elif muto and motore != _MOTORI[0]:
                    _a_riposo[motore] = ora() + _RIPOSO
                elif not muto and volte[motore] < _VOLTE.get(motore, 1):
                    volte[motore] += 1
                    corse[parte(motore, volte[motore] - 1)] = motore
            if any(len(r) >= bastano for m, r in tenuti.items() if m not in _DI_RISERVA) or tenuti and not set(corse.values()) - _DI_RISERVA:
                break
    finally:
        gruppo.shutdown(wait=False, cancel_futures=True)
    if not tenuti:
        print(f"[ricerca] nessun motore: {', '.join(guasti)[:200] or 'solo pagine a caso, o troppo lenti'}", flush=True)
    in_fila = [m for m in _MOTORI if m in tenuti]
    primo = next((m for m in in_fila if len(tenuti[m]) >= bastano), None)
    insieme: dict[str, dict] = {}
    for motore in [primo] if primo else in_fila:
        for r in tenuti[motore]:
            insieme.setdefault(r["href"], r)
    return list(insieme.values())


def web_search(query: str, max_results: int = 5) -> str:
    query = _corta(query)
    timelimit = "w" if _PAROLE_RECENTI.search(query or "") else None
    # Con la chiave di Brave (servizio ufficiale, con licenza d'uso) si parte da li'; ddgs (che legge i motori senza
    # un accordo con loro) resta per quando Brave non risponde o la quota del mese e' finita.
    grezzi = _brave(query, max_results * 2, recenti=bool(timelimit))
    if grezzi:
        return _formatta(grezzi, max_results)
    # Prima le pagine dell'ultima settimana, se ha detto «oggi»; poi tutte. Se ne chiedono il doppio: una parte la scarta il filtro sui domini esclusi.
    da = time.monotonic()
    if timelimit:
        grezzi = _in_gara(query, max_results * 2, timelimit, entro=_IN_TUTTO / 2)
    if not grezzi and not (grezzi := _in_gara(query, max_results * 2, entro=max(5.0, _IN_TUTTO - (time.monotonic() - da)))):
        return NON_RISPONDONO
    return _formatta(grezzi, max_results)


def _formatta(grezzi: list[dict], max_results: int) -> str:
    grezzi = [r for r in grezzi if not _PUBBLICITA.search(r.get("href") or "")]   # gli annunci a pagamento non sono risposte
    risultati = [r for r in grezzi if not _escluso(r.get("href") or "")]
    if not risultati:
        risultati = grezzi  # meglio risultati "sfavoriti" che nessun risultato
    # Stabile: a parità di autorevolezza resta l'ordine di pertinenza dato dal motore.
    risultati.sort(key=lambda r: not _autorevole(r.get("href") or ""))
    risultati = risultati[:max_results]
    if not risultati:
        return "(nessun risultato trovato: riprova con parole diverse o piu' generiche, anche in inglese)"
    lines = []
    for r in risultati:
        lines.append(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})")
    return "\n".join(lines)


_ATTESA_SUBITO = 5   # per chi sta aspettando la risposta (ricerca_profonda.subito): attese corte


def risultati_subito(query: str, max_results: int = 10, recenti: bool = False) -> list[dict]:
    """Gli stessi campi di risultati_per_browser, in un paio di secondi. recenti: prima le pagine dell'ultima settimana."""
    query = _corta(query)
    buoni: dict[str, dict] = {}
    fine = time.monotonic() + _ATTESA_SUBITO + 1
    for limite in ("w", None) if recenti else (None,):
        for r in _brave(query, max_results, recenti=bool(limite)) or _in_gara(query, max_results, limite, _ATTESA_SUBITO, 3 if limite else max(1.0, fine - time.monotonic())):
            url = r.get("href") or ""
            if url.startswith(("http://", "https://")) and not _PUBBLICITA.search(url):
                buoni.setdefault(url, {"titolo": r.get("title") or url, "url": url, "testo": r.get("body") or ""})
        if len(buoni) >= 3:
            break
    return list(buoni.values())[:max_results]


# Gli annunci che i motori mettono in cima, riconoscibili dal loro indirizzo di rimbalzo.
_PUBBLICITA = re.compile(r"bing\.com/(aclick|aclk)|duckduckgo\.com/y\.js|googleadservices\.com|/aclk\?", re.I)


def _titolo(testo: str) -> str:
    """Il motore a volte attacca i titoli di piu' pagine dello stesso sito («…costi e incentiviCOP e EER…»): resta il primo."""
    taglio = re.search(r"^.{20,}?(?:(?<![A-Za-zÀ-ÿ])[a-zà-ÿ]{4,}|\d{4}|[?!)])(?=[A-ZÀ-Ý])", testo) if len(testo) > 60 else None
    return (taglio[0] if taglio else testo).strip()


def risultati_per_browser(query: str, max_results: int = 15) -> list[dict]:
    """Risultati grezzi (titolo, link, anteprima) per la pagina di ricerca del browser di
    Jack Code: qui niente filtri sui domini, l'utente sceglie da sé dove andare."""
    query = _corta(query)
    buoni: dict[str, dict] = {}
    for r in _brave(query, max_results):  # prima il servizio ufficiale, se c'e' la chiave (vedi web_search)
        if not _PUBBLICITA.search(r["href"]):
            buoni.setdefault(r["href"], {"titolo": r["title"] or r["href"], "url": r["href"], "testo": r["body"]})
    if len(buoni) < min(4, max_results):
        for r in _in_gara(query, max_results, bastano=min(4, max_results)):
            url = r.get("href") or ""
            if not _PUBBLICITA.search(url):
                buoni.setdefault(url, {"titolo": _titolo(r.get("title") or "") or url, "url": url, "testo": r.get("body") or ""})
    return list(buoni.values())[:max_results]
