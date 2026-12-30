"""I risultati vecchi si accorciano per l'AI, ma quello che Jack ha letto resta letto.

In un lavoro lungo un risultato vecchio diventa di settecento lettere (richieste_leggere._alleggerisci): le AI gratuite reggono poco testo. Chi controlla «quest'orario l'ha letto davvero?» trovava solo il pezzo
rimasto, e dopo nove ricerche gli orari dei musei di Milano, letti all'inizio, risultavano mai letti (30/12/2026). Il testo corto si porta dietro quello intero: l'AI riceve il corto, i controlli guardano l'altro."""
from __future__ import annotations


class Accorciato(str):
    """Per tutti e' il testo corto. `intero` e' com'era prima."""
    intero = ""


def accorcia(testo: str, quanto: int, coda: str) -> str:
    corto = Accorciato(testo[:quanto] + coda)
    corto.intero = di(testo)
    return corto


def di(testo):
    """Il testo com'era prima di accorciarlo. Quello mai accorciato, e quello che non e' testo, tornano come sono."""
    intero = getattr(testo, "intero", "") or testo
    if isinstance(intero, str) and intero.startswith("NEGOZI, per consigliare"):   # sopra i risultati ci sono anche istruzioni per l'AI, coi numeri di quello che ha chiesto lui
        from . import negozi   # solo qui: si appoggia a mezzo programma
        return negozi.letto(intero)
    return intero
