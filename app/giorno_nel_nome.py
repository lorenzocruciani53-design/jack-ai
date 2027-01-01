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


# ---- l'orario della settimana: «lunedì, 9-11 Botanica». Che lezione era lo dice lui, non l'AI
_G = {"lun": 0, "mar": 1, "mer": 2, "gio": 3, "ven": 4, "sab": 5, "dom": 6, "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_UN_GIORNO = re.compile(r"\b(lun(?:edi)?|mar(?:tedi)?|mer(?:coledi)?|gio(?:vedi)?|ven(?:erdi)?|sab(?:ato)?|dom(?:enica)?|mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)\b\.?")
_DALLE_ALLE = re.compile(r"(?<![\d.:])(?:dalle |ore |from )?([01]?\d|2[0-3])(?:[:.,]([0-5]\d))?\s{0,2}(?:-|–|—|/|alle|a|to)\s{0,2}([01]?\d|2[0-3])(?:[:.,]([0-5]\d))?(?!\d|[.:]\d)")
_IN_PIU = re.compile(r"\([^()]{0,60}\)|(?:,|-|–|\s)\s{0,3}\b(?:aula|sala|stanza|lab\.|piano|prof\w*\.?|docente|room|con (?:il|la) prof\w*)\b.*$", re.I)
_PER_LEZIONE = re.compile(r"\b(?:per|ogni|ciascuna|di ogni|secondo la|in base alla) (?:\w+ )?(?:materi[ae]|lezion[ei]|cors[oi]|esam[ei]|disciplin[ae]|insegnament[oi]|attivit[ae]|subject|course|class)\b|\b(?:la|le|sua|loro|propria) (?:sua |loro )?materi[ae]\b")
_ALTRO_CRITERIO = re.compile(r"\b(?:per|ogni) (?:mes[ei]|settiman[ae]|giorn[oi]|ann[oi]|dat[ae]|semestr[ei]|professor\w*|docent[ei])\b")


def _minuti(ore, minuti) -> int:
    return int(ore) * 60 + int(minuti or 0)


def _cosa(t: str) -> str:
    return " ".join(_IN_PIU.sub("", t).strip(" \t:;,.-–—|*•·").split())


def orario(testo) -> list[tuple[int, int, int, str]]:
    """[(giorno della settimana, dalle, alle, che cosa)], in minuti. [] = non e' un orario, o non si legge tutto: «9-11 Botanica» sotto al giorno, «Lunedì 9-11 Botanica; 11-13 Chimica», o una tabella coi giorni in cima."""
    fuori, giorno, colonne = [], None, {}
    for riga in str(testo or "")[:8000].split("\n")[:200]:
        piana = liscio(riga)
        if len(piana) != len(riga):   # una lettera che si allunga: gli indici non tornerebbero
            return []
        if "|" in riga:
            celle = riga.split("|")
            giorni = {k: _G[m[1][:3]] for k, x in enumerate(celle) if (m := re.fullmatch(_UN_GIORNO, liscio(x).strip()))}
            if len(giorni) >= 2:
                colonne = giorni
                continue
            if colonne:
                ore = _DALLE_ALLE.search(celle[0])
                if not ore:
                    if any(x.strip() for x in celle):
                        return []
                    continue
                fuori += [(g, _minuti(ore[1], ore[2]), _minuti(ore[3], ore[4]), _cosa(celle[k])) for k, g in colonne.items() if k < len(celle) and len(_cosa(celle[k])) > 1]
                continue
        segni = sorted([(m.start(), m.end(), "g", m) for m in _UN_GIORNO.finditer(piana)] + [(m.start(), m.end(), "o", m) for m in _DALLE_ALLE.finditer(piana)], key=lambda x: x[0])
        ore = [s for s in segni if s[2] == "o"]
        if not ore:
            if segni and not re.sub(r"[\W\d_]", "", _UN_GIORNO.sub("", piana)):
                giorno = _G[segni[0][3][1][:3]]
            continue
        prima = riga[:segni[0][0]].strip(" \t:;,.-–—*•·")
        for k, (da, a, che, m) in enumerate(segni):
            if che == "g":
                giorno = _G[m[1][:3]]
                continue
            dopo = riga[a:segni[k + 1][0] if k + 1 < len(segni) else None]
            cosa = _cosa(prima if re.search(r"[A-Za-zÀ-ÿ]{3}", prima) else dopo)   # «Botanica: lunedì 9-11, giovedì 14-16», o «9-11 Botanica»
            if giorno is None or len(cosa) < 2 or len(cosa) > 40:
                return []
            fuori.append((giorno, _minuti(m[1], m[2]), _minuti(m[3], m[4]), cosa))
    fuori.sort()
    if len(fuori) < 3 or any(da >= a for _g, da, a, _c in fuori) or any(x[0] == y[0] and y[1] < x[2] for x, y in zip(fuori, fuori[1:])):
        return []   # due lezioni insieme: non si sa quale
    return fuori


_DATA = re.compile(rf"({'|'.join(GIORNI)}) \d+ \w+ \d+(?:, ore (\d+):(\d\d))?")


def dall_orario(chiesto, file: list[str], testi: dict | None) -> dict[str, str]:
    """{file: materia}, solo dove l'orario lo dice senza dubbi. {} = l'orario non c'e', non si legge, o non e' di quei file."""
    piano = liscio(str(chiesto or "")[:6000])
    if not _PER_LEZIONE.search(piano) or _ALTRO_CRITERIO.search(piano):
        return {}
    letti = [o for t in (testi or {}).values() if (o := orario(t))]
    quali = {f: m for f in file if (m := _DATA.fullmatch(quando(f)))}
    if len(letti) != 1 or len(quali) < 2:
        return {}
    fuori = {}
    for f, m in quali.items():
        del_giorno = [x for x in letti[0] if x[0] == GIORNI.index(m[1])]
        if not m[2]:   # solo il giorno: vale se quel giorno c'e' una materia sola
            if len({liscio(x[3]) for x in del_giorno}) == 1:
                fuori[f] = del_giorno[0][3]
            continue
        ora = _minuti(m[2], m[3])
        adesso = [x for x in del_giorno if x[1] - 15 <= ora < x[2]]   # cominciata un po' prima: e allora puo' essere ancora l'altra, e non si sa
        if len(adesso) == 1:
            fuori[f] = adesso[0][3]
    return fuori if len(fuori) * 2 >= len(quali) else {}
