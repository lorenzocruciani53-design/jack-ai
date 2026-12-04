"""Ricerca web gratuita (nessuna API key) tramite DuckDuckGo, usata come contesto
per le risposte quando l'utente attiva 'Ricerca web'."""
from __future__ import annotations

from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> str:
    try:
        results = list(DDGS().text(query, max_results=max_results))
    except Exception as exc:
        return f"(ricerca web non riuscita: {exc})"
    if not results:
        return "(nessun risultato trovato)"
    lines = []
    for r in results:
        lines.append(f"- {r.get('title')}: {r.get('body')} ({r.get('href')})")
    return "\n".join(lines)
