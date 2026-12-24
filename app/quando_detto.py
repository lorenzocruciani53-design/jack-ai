"""«A che ora è il corso di yoga del giovedì?»: un orario o una data che Jack non ha mai letto non si dice (24/12/2026).

Provando Jack con un'AI vera: nel programma di una palestra aveva guardato solo la scheda «Iscritti», gli orari stavano in «Corsi», e ha risposto «alle 18:30, con Miriam». Era tutto inventato:
alle 19:15, con Marta. Gli orari e i giorni letti si tengono a mente; se quello che sta per dire non c'e', si rimanda a guardare (fine_lavoro.py). Solo regole, niente AI."""
from __future__ import annotations

import datetime
import re

from . import date_campo

_I = re.IGNORECASE
_VUOLE_ORA = re.compile(r"\bche or(?:a|e|ario|ari)\b|\borari[oi]?\b|\bwhat time\b|\b(?:opening|business) hours\b|\btimetable\b|\bschedule\b|\bwie ?viel uhr\b|\buhrzeit\b|\b[öo]ffnungszeit\w{0,3}|\bquelle heure\b|\bhoraires?\b|"
                        r"\bqu[eé] horas?\b|\bhor[aá]rios?\b", _I)
_VUOLE_DATA = re.compile(r"\bquando\b|\bche giorno\b|\bche data\b|\bscad(?:e|ono|enz[ae]|rà|ut[oa])\b|\bdata d[ie]\w{0,4}\b|\bwhen\b|\bwhat (?:day|date)\b|\bexpir\w{0,6}|\bdeadline\b|\bdue date\b|\bwann\b|\bablauf\w{0,6}|"
                         r"\bdatum\b|\bquand\b|\bquelle date\b|\b[ée]ch[ée]ance\b|\bcu[aá]ndo\b|\bqu[eé] (?:d[ií]a|fecha)\b|\bvence\w{0,4}|\bvencimiento\b|\bque dia\b|\bvalidade\b", _I)
_NON_ORA = r"(?![\d%]|[.,:/]\d|\s?(?:€|euro\b|eur\b|\$|£|kg\b|gb\b|mb\b|km\b|cm\b|mm\b))"
_ORA = re.compile(rf"(?<![\d.,:/€$£])(?<![€$£] )([01]?\d|2[0-4])\s?[:.h]\s?([0-5]\d){_NON_ORA}(?:\s?([ap])\.?m\b)?", _I)
_ORA_TONDA = re.compile(rf"(?<![\w.,:/])(?:ore|alle|dalle|at|um|ab|las|às|à)\s([01]?\d|2[0-4]){_NON_ORA}(?!\s?(?:persone|people|posti|anni|giorni|mesi))|(?<![\d.,:/])(\d|1[0-2])\s?[ap]\.?m\b|(?<![\d.,:/])([01]?\d|2[0-4])\s?uhr\b", _I)
_FORSE_ORA = re.compile(r"(?<![\d.,:/])([01]?\d|2[0-4])(?=\s?(?:[-–—/]|alle\b|to\b|bis\b|h\b))|(?<=[-–—/])\s?([01]?\d|2[0-4])(?![\d:.,])")   # «9-13 / 15-19», come lo scrivono i negozi


DATA_DETTA = re.compile(r"\b\d{1,2}(?:°|º|st|nd|rd|th|er|\.)?\s+(?:di |de |of )?[^\W\d_]{3,12}(?:\s+(?:di |de |del )?\d{4})?\b|\b\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})\b|\b\d{4}-\d{2}-\d{2}\b")


def giorni_di(testo) -> set[tuple[int, int]]:
    """I giorni (mese, giorno) che quel testo puo' dire, scritto in un modo o nell'altro."""
    return {(m, g) for _anno, m, g in date_campo._giorni(str(testo or "")[:60], datetime.date.today()) if 1 <= m <= 12 and 1 <= g <= 31}


def vuole(chiesto) -> str:
    """"ora", "data", "ora data" o "": che cosa vuole sapere."""
    testo = str(chiesto or "")[:4000]
    return " ".join(x for x, c_e in (("ora", _VUOLE_ORA.search(testo)), ("data", _VUOLE_DATA.search(testo))) if c_e)


def ore(testo, anche_forse: bool = False) -> dict[tuple[int, int], str]:
    """Gli orari di quel testo, {(ora su dodici, minuti): com'e' scritto}. Le 19:15 e le 7:15 di sera sono la stessa cosa. «anche_forse»: pure i numeri nudi di «9-13», per quello che si legge."""
    testo, fuori = str(testo or ""), {}
    for m in _ORA.finditer(testo):
        fuori.setdefault((int(m[1]) % 12, int(m[2])), " ".join(m[0].split()))
    for m in _ORA_TONDA.finditer(testo):
        fuori.setdefault((int(m[1] or m[2] or m[3]) % 12, 0), " ".join(m[0].split()))
    if anche_forse:
        for m in _FORSE_ORA.finditer(testo):
            fuori.setdefault((int(m[1] or m[2]) % 12, 0), m[0])
    return fuori


def giorni(testo) -> dict[tuple[int, int], str]:
    """I giorni di quel testo, {(mese, giorno): com'e' scritto}."""
    fuori, visti = {}, set()
    for m in DATA_DETTA.finditer(str(testo or "")):
        if m[0] in visti:
            continue
        visti.add(m[0])
        if len(visti) > 1500:   # l'estratto conto di dieci anni: basta e avanza
            break
        for g in giorni_di(m[0]):
            fuori.setdefault(g, " ".join(m[0].split()))
    return fuori


def segna(stato: dict, chiesto, testo) -> None:
    """Un testo appena letto: gli orari e i giorni che ci sono dentro."""
    cosa = vuole(chiesto)
    if not cosa:
        return
    letti = stato.setdefault("quando_letti", {"ora": set(), "data": set()})
    testo = str(testo or "")[:200_000]
    if "ora" in cosa:
        letti["ora"].update(ore(testo, True))
    if "data" in cosa:
        letti["data"].update(giorni(testo))


def _in_testa(risposta, trova) -> dict:
    """Quelli della prima riga che ne dice uno: e' quella che l'utente legge come risposta. Con un'AI vera era «18:15 e Marta Serra», e sotto la riga giusta del programma, con 19:15: bastava
    quella perche' la risposta sembrasse letta (24/12/2026)."""
    return next((detti for riga in str(risposta or "").splitlines() if (detti := trova(riga))), {})


def mai_letto(stato: dict, chiesto, risposta) -> str:
    """L'orario o il giorno che sta per dire, se in quello che ha letto non c'e' e non l'ha detto nemmeno l'utente. "" = c'era (o non ne dice)."""
    cosa, letti = vuole(chiesto), stato.get("quando_letti") or {"ora": set(), "data": set()}
    prima = "\n".join(str(testo)[:20_000] for _chi, testo in stato.get("detti_prima") or [])   # detto nei messaggi di prima
    if "ora" in cosa and (detti := _in_testa(risposta, ore)) and not set(detti) & (letti["ora"] | set(ore(chiesto, True)) | set(ore(prima, True))):
        return next(iter(detti.values()))
    if "data" in cosa and (detti := _in_testa(risposta, giorni)):
        oggi = datetime.date.today()
        vicini = {(d.month, d.day) for d in (oggi + datetime.timedelta(days=n) for n in (-1, 0, 1))}   # «oggi, 24 dicembre»
        if not set(detti) & (letti["data"] | set(giorni(chiesto)) | set(giorni(prima)) | vicini):
            return next(iter(detti.values()))
    return ""


def ne_dice_altri(stato: dict, chiesto, risposta) -> bool:
    """Oltre a quello della prima riga ne dice anche uno che ha letto davvero: puo' averci fatto i conti sopra."""
    cosa, letti = vuole(chiesto), stato.get("quando_letti") or {"ora": set(), "data": set()}
    return "ora" in cosa and bool(set(ore(risposta)) & letti["ora"]) or "data" in cosa and bool(set(giorni(risposta)) & letti["data"])
