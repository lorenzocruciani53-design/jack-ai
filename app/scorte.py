"""Quanto dura una cosa che si consuma: pastiglie, crocchette, pannolini, legna (1/1/2027).

Il ciclo «passa un giorno, togli quello che si usa» l'AI lo riscriveva ogni volta nel suo programmino, e lo sbagliava in tre modi diversi: l'ultima compressa contata due volte, zero scatole da prendere, il giorno prima al posto di
quello dopo. Qui è scritto una volta sola, e i programmini lo chiamano (programmino.py).
- giorni(): le date che contano fra due giorni (tutti, uno sì e uno no, solo la domenica, tranne qualcuna);
- settimana(): in che settimana cade un giorno, scritta coi suoi giorni;
- scorta(): con quello che c'è, fino a quando basta, da quando manca, quanto manca e quante confezioni servono."""
from __future__ import annotations

import datetime
import math

GIORNI = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
MASSIMO = 3700


class Sbagliato(ValueError):
    """Quello che ha chiesto il programmino non sta in piedi: torna a chi l'ha scritto."""


MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")


def settimana(giorno) -> str:
    """«da lunedì 7 a domenica 13 dicembre 2026»: per raggruppare le spese settimana per settimana."""
    if not isinstance(giorno, datetime.date):
        raise Sbagliato("settimana(giorno) vuole una data")
    da = giorno - datetime.timedelta(days=giorno.weekday())
    a = da + datetime.timedelta(days=6)
    return f"da lunedì {da.day}{f' {MESI[da.month - 1]}' if da.month != a.month else ''}{f' {da.year}' if da.year != a.year else ''} a domenica {a.day} {MESI[a.month - 1]} {a.year}"


def _quali(x, che: str) -> tuple[set, set]:
    """(i giorni della settimana, le date) di «["domenica"]», «[6]», «[data(2027, 1, 6)]»."""
    settimana, date = set(), set()
    for v in [x] if isinstance(x, (str, int, datetime.date)) else list(x or ()):
        if isinstance(v, datetime.date):
            date.add(v)
        elif isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 6:
            settimana.add(v)
        else:
            piano = str(v).strip().lower().replace("ì", "i").replace("i'", "i")
            n = next((i for i, g in enumerate(GIORNI) if len(piano) >= 3 and (piano == g or g.startswith(piano) or piano == g[:-1] + "he")), None)
            if n is None:
                raise Sbagliato(f"in «{che}» ci vanno giorni della settimana («domenica») o date, non «{str(v)[:40]}»")
            settimana.add(n)
    return settimana, date


def giorni(dal, al, ogni=1, solo=None, tranne=()) -> list:
    """Le date da «dal» ad «al», compresi tutti e due. ogni=2: uno si' e uno no, cominciando da «dal»."""
    if not isinstance(dal, datetime.date) or not isinstance(al, datetime.date):
        raise Sbagliato("giorni(dal, al) vuole due date: data(anno, mese, giorno)")
    if not isinstance(ogni, int) or isinstance(ogni, bool) or ogni < 1:
        raise Sbagliato("«ogni» e' un numero di giorni: 1 tutti, 2 uno si' e uno no")
    if al < dal or (al - dal).days > MASSIMO:
        raise Sbagliato("la prima data viene dopo la seconda" if al < dal else "sono troppi giorni")
    si, date_si = _quali(solo, "solo") if solo is not None else (set(range(7)), set())
    no, date_no = _quali(tranne, "tranne")
    return [g for n in range(0, (al - dal).days + 1, ogni) if ((g := dal + datetime.timedelta(days=n)).weekday() in si or g in date_si) and g.weekday() not in no and g not in date_no]


def _numero(x, che: str) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0:
        raise Sbagliato(f"«{che}» dev'essere un numero, non {str(x)[:40]!r}")
    return x


def _pulito(x: float):
    x = round(x, 4)
    return int(x) if x == int(x) else x


def scorta(ci_sono, al_giorno, quando, confezione=None) -> dict:
    """ci_sono: quanto ce n'e'. al_giorno: quanto se ne usa in ognuno di quei giorni (un numero, o uno per giorno). quando: la lista di giorni(…). confezione: quanto ce n'e' in una; senza, «da prendere» e' quello che manca.

    ci_sono None (un flacone, «un po'»): non si puo' contare, e torna tutto None."""
    if ci_sono is None or al_giorno is None or quando is None:   # «solo se non dorme»: non ha nemmeno i giorni
        return {"servono": None, "ci sono": ci_sono, "bastano": None, "mancano": None, "avanzano": None, "basta fino a tutto il giorno": None, "manca dal giorno": None, "da prendere": None}
    giorni_ = list(quando or ())
    if not giorni_ or not all(isinstance(g, datetime.date) for g in giorni_):
        raise Sbagliato("in «quando» ci va la lista dei giorni in cui si usa: giorni(dal, al)")
    if sorted(set(giorni_)) != giorni_:
        raise Sbagliato("i giorni in «quando» vanno in ordine, una volta sola")
    dosi = [_numero(x, "al_giorno") for x in al_giorno] if isinstance(al_giorno, (list, tuple)) else [_numero(al_giorno, "al_giorno")] * len(giorni_)
    if len(dosi) != len(giorni_):
        raise Sbagliato(f"in «al_giorno» ci sono {len(dosi)} quantita' per {len(giorni_)} giorni")
    resta, primo = _numero(ci_sono, "ci_sono"), None
    for g, serve in zip(giorni_, dosi):
        if serve > resta + 1e-9:
            primo = g
            break
        resta -= serve
    servono = sum(dosi)
    mancano = max(0, servono - ci_sono)
    return {"servono": _pulito(servono), "ci sono": _pulito(ci_sono), "bastano": primo is None, "mancano": _pulito(mancano), "avanzano": _pulito(max(0, ci_sono - servono)),
            "basta fino a tutto il giorno": primo - datetime.timedelta(days=1) if primo else giorni_[-1], "manca dal giorno": primo,
            "da prendere": _pulito(mancano) if confezione is None else math.ceil(round(mancano / _pezzo(confezione), 6))}


def _pezzo(confezione) -> float:
    if not _numero(confezione, "confezione"):
        raise Sbagliato("una confezione non puo' essere di zero pezzi")
    return confezione
