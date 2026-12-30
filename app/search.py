"""Ricerca web gratuita (nessuna API key), usata come contesto per le risposte quando
l'utente attiva 'Ricerca web'.

La libreria ddgs (nonostante il nome storico) è un vero metamotore gratuito: con
backend="auto" (il default, qui lasciato così apposta) interroga in parallelo più motori
senza chiave (DuckDuckGo, Bing, Brave, Mojeek, Startpage, Yahoo, Wikipedia...) e ne
combina/ordina i risultati da solo - quindi un singolo motore bloccato o lento non fa
fallire la ricerca, a differenza di quanto si potrebbe pensare dal nome del pacchetto.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx
from ddgs import DDGS

from . import config

# Il timeout di 5 secondi usato di default dalla libreria è pensato per una rete rapida:
# con il server su Render (più lento a volte) un margine maggiore evita fallimenti
# spuri quando i motori sono solo un po' lenti a rispondere, non davvero irraggiungibili.
_TIMEOUT_SECONDI = 12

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
_MOTORI = "yahoo,duckduckgo,startpage,mojeek"


def _si_aprono(trovati) -> list[dict]:
    return [r for r in trovati if str(r.get("href") or "").startswith(("http://", "https://"))]


def web_search(query: str, max_results: int = 5) -> str:
    query = _corta(query)
    timelimit = "w" if _PAROLE_RECENTI.search(query or "") else None
    # Con la chiave di Brave (servizio ufficiale, con licenza d'uso) si parte da li'; ddgs (che legge i motori senza
    # un accordo con loro) resta per quando Brave non risponde o la quota del mese e' finita.
    grezzi = _brave(query, max_results * 2, recenti=bool(timelimit))
    if grezzi:
        return _formatta(grezzi, max_results)
    guasto = False
    # I motori gratuiti ogni tanto falliscono: un secondo giro senza limiti di data, e un terzo solo da quello che un secondo dopo risponde (vedi _motori_subito).
    for motori, limite in ((_MOTORI, timelimit), (_MOTORI, None), ("yahoo", None)):
        try:
            # Si chiedono più risultati di quelli finali (fino al doppio) perché una parte
            # verrà scartata dal filtro sui domini esclusi: altrimenti su alcune query si
            # rischia di restare con pochi risultati utili dopo il filtro.
            grezzi, guasto = _si_aprono(DDGS(timeout=_TIMEOUT_SECONDI).text(query, max_results=max_results * 2, timelimit=limite, backend=motori)), False
        except Exception as exc:  # noqa: BLE001
            grezzi, guasto = [], True
            print(f"[ricerca] motori gratuiti non riusciti: {type(exc).__name__}", flush=True)
        if grezzi:
            break
    if not grezzi and guasto:
        # Non «nessun risultato»: Jack diceva «non risultano scioperi domani» senza aver potuto cercare (21/12/2026).
        return "Errore: la ricerca sul web adesso non funziona (i motori non rispondono). Non e' «nessun risultato»."
    if not grezzi:
        return "(nessun risultato trovato: riprova con parole diverse o piu' generiche, anche in inglese)"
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


# Per chi sta aspettando la risposta (ricerca_profonda.subito): un giro solo e attese corte. Senza le due enciclopedie, che
# la libreria interroga per prime e che poi si scartano comunque (DOMINI_ESCLUSI).
_MOTORI_SUBITO = _MOTORI
_ATTESA_SUBITO = 5


def _motori_subito(query: str, max_results: int, limite: str | None) -> list[dict]:
    """Una volta su quattro il motore risponde «niente» anche se le pagine ci sono, e un secondo dopo le da': glielo si richiede
    (22/12/2026, provato con le stesse domande)."""
    for motori in (_MOTORI_SUBITO, "yahoo") if limite else (_MOTORI_SUBITO, "yahoo", "yahoo"):
        try:
            trovati = list(DDGS(timeout=_ATTESA_SUBITO).text(query, max_results=max_results, backend=motori, region="it-it", timelimit=limite))
        except Exception:  # noqa: BLE001 - nessun motore risponde: chi chiama va avanti senza
            continue
        if trovati:
            return trovati
    return []


def risultati_subito(query: str, max_results: int = 10, recenti: bool = False) -> list[dict]:
    """Gli stessi campi di risultati_per_browser, in un paio di secondi. recenti: prima le pagine dell'ultima settimana."""
    query = _corta(query)
    buoni: dict[str, dict] = {}
    for limite in ("w", None) if recenti else (None,):
        for r in _brave(query, max_results, recenti=bool(limite)) or _motori_subito(query, max_results, limite):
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
    for motore in (_MOTORI, "yahoo", _MOTORI) if len(buoni) < min(4, max_results) else ():  # ogni tanto uno fallisce o da' solo annunci: si passa a un altro
        try:
            grezzi = list(DDGS(timeout=_TIMEOUT_SECONDI).text(query, max_results=max_results, backend=motore, region="it-it"))
        except Exception:
            grezzi = []
        for r in grezzi:
            url = r.get("href") or ""
            if url.startswith(("http://", "https://")) and not _PUBBLICITA.search(url):
                buoni.setdefault(url, {"titolo": _titolo(r.get("title") or "") or url, "url": url, "testo": r.get("body") or ""})
        if len(buoni) >= min(4, max_results):
            break
    return list(buoni.values())[:max_results]
