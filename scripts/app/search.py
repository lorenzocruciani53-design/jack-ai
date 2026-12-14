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

from ddgs import DDGS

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
    r"\b(oggi|adesso|ora|ultime notizie|ultima notizia|ultimo aggiornamento|"
    r"appena successo|in queste ore|stamattina|stasera|breaking news)\b",
    re.I,
)


def web_search(query: str, max_results: int = 5) -> str:
    timelimit = "w" if _PAROLE_RECENTI.search(query or "") else None
    try:
        # Si chiedono più risultati di quelli finali (fino al doppio) perché una parte
        # verrà scartata dal filtro sui domini esclusi: altrimenti su alcune query si
        # rischia di restare con pochi risultati utili dopo il filtro.
        grezzi = list(
            DDGS(timeout=_TIMEOUT_SECONDI).text(query, max_results=max_results * 2, timelimit=timelimit)
        )
    except Exception:
        grezzi = []
    if not grezzi:  # i motori gratuiti ogni tanto falliscono: un secondo giro, senza limiti di data
        try:
            grezzi = list(DDGS(timeout=_TIMEOUT_SECONDI).text(query, max_results=max_results * 2))
        except Exception as exc:
            return f"(ricerca web non riuscita: {exc})"
    if not grezzi:
        return "(nessun risultato trovato: riprova con parole diverse o piu' generiche, anche in inglese)"
    risultati = [r for r in grezzi if not _escluso(r.get("href") or "")]
    if not risultati:
        risultati = grezzi  # meglio risultati "sfavoriti" che nessun risultato
    # Stabile: a parità di autorevolezza resta l'ordine di pertinenza dato dal motore.
    risultati.sort(key=lambda r: not _autorevole(r.get("href") or ""))
    risultati = risultati[:max_results]
    lines = []
    for r in risultati:
        lines.append(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})")
    return "\n".join(lines)


# Gli annunci che i motori mettono in cima, riconoscibili dal loro indirizzo di rimbalzo.
_PUBBLICITA = re.compile(r"bing\.com/(aclick|aclk)|duckduckgo\.com/y\.js|googleadservices\.com|/aclk\?", re.I)


def risultati_per_browser(query: str, max_results: int = 15) -> list[dict]:
    """Risultati grezzi (titolo, link, anteprima) per la pagina di ricerca del browser di
    Jack Code: qui niente filtri sui domini, l'utente sceglie da sé dove andare."""
    buoni: dict[str, dict] = {}
    for motore in ("auto", "yahoo", "auto"):  # ogni tanto uno fallisce o da' solo annunci: si passa a un altro
        try:
            grezzi = list(DDGS(timeout=_TIMEOUT_SECONDI).text(query, max_results=max_results, backend=motore, region="it-it"))
        except Exception:
            grezzi = []
        for r in grezzi:
            url = r.get("href") or ""
            if url.startswith(("http://", "https://")) and not _PUBBLICITA.search(url):
                buoni.setdefault(url, {"titolo": r.get("title") or url, "url": url, "testo": r.get("body") or ""})
        if len(buoni) >= min(4, max_results):
            break
    return list(buoni.values())[:max_results]


def pagina_risultati(query: str, risultati: list[dict]) -> str:
    """La pagina dei risultati di Jack: si adatta a qualunque larghezza, segue il tema chiaro o
    scuro, senza pubblicita' e senza «sei un robot?»."""
    from html import escape
    from urllib.parse import quote_plus, urlparse

    def voce(r: dict) -> str:
        sito = (urlparse(r["url"]).hostname or "").removeprefix("www.")
        return (f'<li><a class="t" href="{escape(r["url"])}"><small><b>{escape(sito[:1].upper())}</b>{escape(sito)}</small>'
                f'{escape(r["titolo"])}</a><p>{escape(r["testo"])}</p></li>')

    voci = "".join(map(voce, risultati)) or "<li><p>I motori di ricerca non hanno risposto: premi Invio per riprovare.</p></li>"
    return (
        "<!DOCTYPE html><html lang=it><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'><meta name=color-scheme content='light dark'>"
        f"<title>{escape(query)} – Cerca</title><style>"
        ":root{--bg:#fff;--card:#f6f7fb;--testo:#1b1d28;--muto:#5b6072;--link:#3b4cca;--bordo:#e6e8f0}"
        "@media(prefers-color-scheme:dark){:root{--bg:#0d0f1c;--card:#171a2b;--testo:#eceefa;--muto:#a3a8c3;--link:#9aa8ff;--bordo:#262a42}}"
        "*{box-sizing:border-box}body{margin:0;padding:14px;background:var(--bg);color:var(--testo);"
        "font:15px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}main{max-width:680px;margin:0 auto}"
        "form{margin:0 0 14px}input{width:100%;padding:12px 18px;border-radius:999px;border:1px solid var(--bordo);"
        "background:var(--card);color:var(--testo);font:inherit;outline:none}input:focus{border-color:var(--link)}"
        "ol{list-style:none;margin:0;padding:0}li{background:var(--card);border:1px solid var(--bordo);border-radius:14px;"
        "padding:12px 14px;margin:0 0 10px}a.t{display:block;color:var(--link);font-size:16px;font-weight:600;text-decoration:none}"
        "small{display:flex;align-items:center;gap:8px;color:var(--muto);font-weight:400;font-size:12.5px;margin:0 0 4px}"
        "small b{width:20px;height:20px;border-radius:50%;background:var(--bordo);color:var(--testo);display:grid;place-items:center;font-size:11px}"
        "p{margin:4px 0 0;color:var(--muto)}footer{text-align:center;padding:6px 0 18px;font-size:13px}footer a{color:var(--muto)}"
        "</style></head><body><main>"
        f"<form action='/cerca'><input name=q value=\"{escape(query)}\" aria-label='Cerca' autocomplete=off></form>"
        f"<ol>{voci}</ol><footer><a href='https://www.google.com/search?q={quote_plus(query)}'>Prova su Google "
        "(può chiederti «Non sono un robot»)</a></footer></main></body></html>"
    )
