"""«1 ora e 45 più 2 ore e 30», «45 minuti per 6», «3,75 ore in ore e minuti»: i conti col tempo, in sessantesimi (1/1/2027).

All'AI arrivava «45 + 2 = 47». E le date che si chiedono spesso: le stagioni, l'ora legale, il giorno dell'anno, i fine settimana di un mese, l'eta' in un anno."""
from __future__ import annotations

import calendar
import math
import re
from datetime import date, datetime, timedelta, timezone

from .conti_detti import cifre, scritto
from .tempo import GIORNI, MESI

_D = r"(?:\d{1,4}(?:[.,]\d{1,2})? ?or[ae](?:(?: e|,)? (?:\d{1,2}(?: ?(?:min|minuti|minuto))?|mezza|mezzo|un quarto|tre quarti|3 quarti))?|\d{1,4} ?(?:minuti|minuto|min)\b|mezz'?ora|\d{1,2}h ?\d{2}|un quarto d'ora|tre quarti d'ora|3 quarti d'ora)"
_OP = r"(?: ?[+−–-] ?| più | piu | e poi | meno )"
_CONTO = re.compile(rf"(?:quant[oe] (?:fa|fanno|sono)|somma(?:mi|re)?|calcola|totale di)? ?({_D}(?:{_OP}{_D}){{1,8}})(?: quant[oe] (?:fa|fanno|sono))?")
_VOLTE = re.compile(rf"(?:quant[oe] (?:fa|fanno|sono|è) )?(?:({_D}) (?:per|x|\*) (\d{{1,3}})(?: volte)?|(\d{{1,3}}) volte ({_D}))(?: quant[oe] (?:fa|fanno|sono|ore sono))?")
_DIVISO = re.compile(rf"(?:quant[oe] (?:fa|fanno|sono) )?({_D}) diviso (?:per |in )?(\d{{1,3}})")
_DUE = re.compile(rf"{_D}(?:{_OP}){_D}")


def _minuti(x: str) -> float:
    x = x.strip()
    if "quarti d'ora" in x:
        return 45
    if x == "un quarto d'ora":
        return 15
    if re.fullmatch(r"mezz'?ora", x):
        return 30
    if m := re.fullmatch(r"(\d{1,2})h ?(\d{2})", x):
        return int(m[1]) * 60 + int(m[2])
    if m := re.fullmatch(r"(\d+(?:[.,]\d+)?) ?or[ae](?:(?: e|,)? (.+))?", x):
        r = (m[2] or "").split(" min")[0]
        return float(m[1].replace(",", ".")) * 60 + (0 if not r else 30 if r.startswith("mezz") else 15 if r == "un quarto" else 45 if "quarti" in r else int(re.match(r"\d+", r)[0]))
    return float(re.match(r"\d+", x)[0])


def detta(minuti: float) -> str:
    """«4 ore e 15 minuti»; sotto il minuto, i secondi."""
    s = round(minuti * 60)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    pezzi = [f"{scritto(n)} {uno if n == 1 else tanti}" for n, uno, tanti in ((h, "ora", "ore"), (m, "minuto", "minuti"), (s, "secondo", "secondi")) if n]
    return " e ".join([", ".join(pezzi[:-1]), pezzi[-1]] if len(pezzi) > 1 else pezzi) or "0 minuti"


def _conto(p: str) -> str:
    if m := _CONTO.fullmatch(p):
        pezzi = re.findall(rf"({_OP})?({_D})", m[1])
        tot = sum(_minuti(d) * (-1 if op.strip() in ("-", "−", "–", "meno") else 1) for op, d in pezzi)
        return f"**{detta(tot)}**." if tot >= 0 else f"Viene sotto zero: mancano **{detta(-tot)}**."
    if m := _VOLTE.fullmatch(p):
        d, n = (m[1], int(m[2])) if m[1] else (m[4], int(m[3]))
        return f"**{detta(_minuti(d) * n)}**: {n} volte {detta(_minuti(d))}." if n > 1 else ""
    if (m := _DIVISO.fullmatch(p)) and int(m[2]) > 1:
        return f"**{detta(_minuti(m[1]) / int(m[2]))}** ciascuna parte."
    return ""


def fatti(testo) -> list[str] | None:
    """Per l'AI (conti_detti.fatti): il conto col tempo che c'e' nella frase; [] se c'e' e non si e' capito tutto (meglio niente che «45 + 2»); None se non ce n'e'."""
    p = " ".join(testo.lower().replace("’", "'").split())
    if len(p) > 400 or not _DUE.search(p):
        return None
    trovati = [m[0].strip() for m in re.finditer(rf"{_D}(?:{_OP}{_D}){{1,8}}", p)]
    fuori = [f"{x} = {_conto(x).strip('*.').replace('**', '')}" for x in trovati if _conto(x).startswith("**")]
    return fuori if len(fuori) == len(trovati) else []


def _stagione(anno: int, quale: int) -> date:
    """Il giorno in cui comincia, in Italia (equinozi e solstizi medi, formula di Meeus con la correzione principale: pochi minuti)."""
    y = (anno - 2000) / 1000
    j = ((2451623.80984, 365242.37404, .05169), (2451716.56767, 365241.62603, .00325), (2451810.21715, 365242.01767, -.11575), (2451900.05952, 365242.74049, -.06223))[quale]
    jde = j[0] + j[1] * y + j[2] * y * y
    t = (jde - 2451545) / 36525
    termini = ((485, 324.96, 1934.136), (203, 337.23, 32964.467), (199, 342.08, 20.186), (182, 27.85, 445267.112), (156, 73.14, 45036.886), (136, 171.52, 22518.443), (77, 222.54, 65928.934), (74, 296.72, 3034.906), (70, 243.58, 9037.513), (58, 119.81, 33718.147), (52, 297.17, 150.678), (50, 21.02, 2281.226))
    w = math.radians(35999.373 * t - 2.47)
    jde += .00001 * sum(a * math.cos(math.radians(b + c * t)) for a, b, c in termini) / (1 + .0334 * math.cos(w) + .0007 * math.cos(2 * w))
    quando = datetime(2000, 1, 1, 12, tzinfo=timezone.utc) + timedelta(days=jde - 2451545) - timedelta(seconds=70)
    return (quando + timedelta(hours=2 if quale in (1, 2) else 1)).date()


_STAGIONI = {"primavera": 0, "estate": 1, "autunno": 2, "inverno": 3}


def _scrivi(d: date) -> str:
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}"


def _sul_calendario(t: str, oggi: date) -> str:
    mesi = "|".join(MESI)
    if m := re.fullmatch(r"(?i)(?:quando|che giorno|in che giorno) (?:inizia|comincia|arriva|entra|è) (?:la |l')?(?:inizio (?:della |dell'))?(primavera|estate|autunno|inverno)(?: (?:nel |del )?(\d{4})| quest'anno)?|quanto manca (?:alla |all')(primavera|estate|autunno|inverno)", t):
        k = _STAGIONI[(m[1] or m[3]).lower()]
        if m[2] and not 1950 <= int(m[2]) <= 2100:
            return ""
        d = _stagione(int(m[2]) if m[2] else oggi.year, k)
        if not m[2] and d < oggi:
            d = _stagione(oggi.year + 1, k)
        n = (d - oggi).days
        return f"**{_scrivi(d).capitalize()}**" + (f", fra {n} giorni." if n > 1 else ", domani." if n == 1 else ", oggi." if n == 0 else ".")
    if re.fullmatch(r"(?i)quant[oi](?: giorni)? manca(?:no)? (?:all'ora legale|all'ora solare|al cambio (?:dell'|d')ora)", t):
        from .date_piccole import _cambio_ora
        prossime = [(d, e) for a in (oggi.year, oggi.year + 1) for d, e in zip(_cambio_ora(a), (True, False)) if d >= oggi and (e if "legale" in t.lower() else not e if "solare" in t.lower() else True)]
        d, e = prossime[0]
        return f"Mancano **{(d - oggi).days} giorni**: nella notte fra sabato e {_scrivi(d)} " + ("le lancette vanno un'ora avanti." if e else "le lancette tornano un'ora indietro.") if d > oggi else ""
    if re.fullmatch(r"(?i)(?:che (?:numero di )?giorno dell'anno (?:è|siamo)(?: oggi)?|a che giorno dell'anno siamo|oggi che giorno dell'anno è|quanti giorni (?:sono passati|mancano) (?:dall'inizio|alla fine) dell'anno)", t):
        n, tutti = oggi.timetuple().tm_yday, 365 + calendar.isleap(oggi.year)
        return f"Oggi è il giorno **{n}** del {oggi.year}: alla fine dell'anno ne mancano {tutti - n}."
    if m := re.fullmatch(rf"(?i)quanti (?:weekend|week-end|fine settimana) (?:ci sono |ha )?(?:a |ad |in |nel mese di )?({mesi})(?: (?:del )?(\d{{4}}))?", t):
        mese = MESI.index(m[1].lower()) + 1
        anno = int(m[2]) if m[2] else oggi.year + (mese < oggi.month)
        ultimo = calendar.monthrange(anno, mese)[1]
        interi = [g for g in range(1, ultimo) if date(anno, mese, g).weekday() == 5]
        mezzi = (["domenica 1 chiude quello cominciato il mese prima"] if date(anno, mese, 1).weekday() == 6 else []) + ([f"sabato {ultimo} ne comincia uno che finisce il mese dopo"] if date(anno, mese, ultimo).weekday() == 5 else [])
        return f"**{len(interi)}** interi: " + ", ".join(f"{g}-{g + 1}" for g in interi) + f" {MESI[mese - 1]} {anno}." + (f" In più, {' e '.join(mezzi)}." if mezzi else "")
    if m := re.fullmatch(r"(?i)quanti anni (?:avrò|faccio|compirò|compio|avrà|avrebbe|ha) nel (\d{4}),? (?:se )?(?:sono|è|chi è|se è) (?:nat[oa] (?:nel|il \d{1,2} [a-z]+)|del) (\d{4})", t):
        n = int(m[1]) - int(m[2])
        return f"**{n}**, dal giorno del compleanno in poi; prima {n - 1}." if 1 <= n <= 125 else ""
    return ""


def risposta(testo, oggi: date) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 160:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    if detto := _sul_calendario(t, oggi):
        return detto
    p = re.sub(r"\bun'ora\b|\buna ora\b", "1 ora", cifre(t))
    p = re.sub(r"\b(?:mezza|mezz') ora\b", "mezz'ora", p)
    if not re.search(r"\bor[ae]\b|\bmin|ora\b|\d h|\dh", p):
        return ""
    if m := re.fullmatch(r"(?:converti |trasforma |quant[oei] (?:ore e minuti )?(?:sono|è|fa|fanno) )?(\d{1,4}[.,]\d{1,2}) or[ae](?: in (?:ore e )?minuti)?(?: quant[oe] (?:ore e minuti )?(?:sono|fanno))?", p):
        tot = float(m[1].replace(",", ".")) * 60
        return f"**{detta(tot)}**." + (f" In minuti: {scritto(round(tot, 1))}." if "in minuti" in p else "")
    if m := re.fullmatch(r"(?:converti |quant[oei] (?:ore(?: e minuti)?|tempo) (?:sono|è|fanno) )(\d{2,6}) minuti(?: in ore(?: e minuti)?)?", p):
        return f"**{detta(int(m[1]))}**." if int(m[1]) >= 60 else ""
    return _conto(p)
