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

from ddgs import DDGS

# Il timeout di 5 secondi usato di default dalla libreria è pensato per una rete rapida:
# con il server su Render (più lento a volte) un margine maggiore evita fallimenti
# spuri quando i motori sono solo un po' lenti a rispondere, non davvero irraggiungibili.
_TIMEOUT_SECONDI = 12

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
        results = list(
            DDGS(timeout=_TIMEOUT_SECONDI).text(query, max_results=max_results, timelimit=timelimit)
        )
    except Exception as exc:
        return f"(ricerca web non riuscita: {exc})"
    if not results:
        return "(nessun risultato trovato)"
    lines = []
    for r in results:
        lines.append(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})")
    return "\n".join(lines)
