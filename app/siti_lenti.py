"""I siti che apre l'app (i cinema, la guida tv, i treni, gli alberghi, le case), quando non rispondono in tempo.

Tre volte di fila, e per cinque minuti quel sito non si aspetta: c'è la ricerca di sempre, e la risposta non deve arrivare ogni volta cinque secondi dopo (31/12/2026).
si_aspetta(url): vero = si può provare. in_tempo(url, lavoro, secondi): come asyncio.wait_for, e si segna com'è andata.
Non dipende da nient'altro dell'app."""
from __future__ import annotations

import asyncio
import re
import time

VOLTE, FERMO = 3, 300
_ANDATE_MALE: dict[str, tuple[int, float]] = {}


def _casa(url: str) -> str:
    return re.sub(r"^https?://(?:www\.)?|[/?#].*$", "", str(url or "").strip().lower())


def si_aspetta(url: str) -> bool:
    volte, quando = _ANDATE_MALE.get(_casa(url), (0, 0.0))
    return volte < VOLTE or time.monotonic() - quando > FERMO


async def in_tempo(url: str, lavoro, secondi: float):
    try:
        fatto = await asyncio.wait_for(lavoro, secondi)
    except TimeoutError:
        _ANDATE_MALE[_casa(url)] = (_ANDATE_MALE.get(_casa(url), (0, 0.0))[0] + 1, time.monotonic())
        raise
    _ANDATE_MALE.pop(_casa(url), None)   # una risposta, e si ricomincia da capo
    return fatto
