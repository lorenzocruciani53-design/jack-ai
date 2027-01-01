"""«2026-11-16 0908.m4a» e' lunedi' 16 novembre 2026, ore 9:08 (1/1/2027).

Le lezioni registrate col telefono, da dividere per materia con l'orario della settimana: che giorno era il 16 novembre l'AI lo tirava a indovinare, e diceva tre risposte diverse in tre volte. Il giorno lo dice il calendario.
Solo regole, non si appoggia a nessuno. Sta sul server."""
from __future__ import annotations

import datetime
import re

from .quale_riga import liscio

GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
_ORA = r"(?:[ _T-]{0,3}(?:at |alle |ore |h)?[ _-]?([01]\d|2[0-3])[.:_h-]?([0-5]\d)(?:[.:_-]?[0-5]\d(?:\d{3})?)?(?!\d))?"
_ALL_INGLESE = re.compile(r"(?<!\d)((?:19|20)\d\d)([-_.]?)(0[1-9]|1[0-2])\2(0[1-9]|[12]\d|3[01])(?:(?!\d)|(?=[_T -]))" + _ORA)
_ALL_ITALIANA = re.compile(r"(?<!\d)(0?[1-9]|[12]\d|3[01])([-_./])(0?[1-9]|1[0-2])\2((?:19|20)\d\d)(?!\d)" + _ORA)
_A_PAROLE = re.compile(r"(?<!\d)(0?[1-9]|[12]\d|3[01])[ _-](" + "|".join(MESI) + r")[ _-]((?:19|20)\d\d)(?!\d)" + _ORA, re.I)
_SETTIMANA = re.compile(r"\b(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabat[oi]|domenic(?:a|he)|lun|mar|mer|gio|ven|sab|dom|feriali?|festiv[oi]|weekend|week-end|fine settimana|giorn\w della settimana|orari\w?|turn[oi]|monday|tuesday|wednesday|thursday|friday|saturday|sunday|timetable|weekday\w*)\b")


def quando(nome) -> str:
    """«lunedì 16 novembre 2026, ore 9:08». "" = nel nome non c'e' una data intera, o ce ne sono due."""
    t = re.sub(r"\.[A-Za-z0-9]{1,5}$", "", str(nome or "")[:300])
    for come, ordine in ((_ALL_INGLESE, (1, 3, 4)), (_ALL_ITALIANA, (4, 3, 1)), (_A_PAROLE, (3, 2, 1))):
        trovate = list(come.finditer(t))
        if not trovate:
            continue
        if len(trovate) > 1:
            return ""
        m = trovate[0]
        a, me, g = (m[i] for i in ordine)
        try:
            d = datetime.date(int(a), int(me) if me.isdigit() else MESI.index(me.lower()) + 1, int(g))
        except ValueError:
            return ""
        ora, minuti = m.groups()[-2:]
        return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}" + (f", ore {int(ora)}:{minuti}" if ora else "")
    return ""


PENSA = 1200


def pensa(domanda) -> int:
    """Un giorno e un'ora da cercare in un orario: pensandoci l'AI ne azzecca 19 su 19, senza 17 (1/1/2027)."""
    return PENSA if len(re.findall(rf"\b(?:{'|'.join(GIORNI)}) \d{{1,2}} (?:{'|'.join(MESI)}) \d{{4}}", str(domanda or "")[:60_000])) >= 2 else 0


def serve(*testi) -> bool:
    """Si parla di giorni della settimana, di un orario, di turni: nella richiesta, o dentro a uno dei file."""
    return any(_SETTIMANA.search(liscio(str(t or "")[:6000])) for t in testi)
