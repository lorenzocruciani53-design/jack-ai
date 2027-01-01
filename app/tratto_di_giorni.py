"""«Mettimi in ferie Bruno dal diciannove al ventidue», e l'AI segnava solo il diciannove (1/1/2027).

In un foglio coi giorni in cima un tratto sono tante caselle. Un'AI vera ne ha scritta una, e poi ha detto «è in ferie dal 19 al 22». Se il giorno che sta scrivendo e' il primo di un tratto che ha detto
l'utente, o che dice lei nella spiegazione, le altre caselle le mette l'app: il sabato e la domenica solo se in quel foglio si segnano, e mai sopra a un segno che c'e' gia'.
Solo regole. Sta sul server."""
from __future__ import annotations

import contextlib
import re

from . import argini, presenze, valori_mancanti
from .mai_detto import _in_cifre
from .quale_riga import liscio

_TRATTO = re.compile(r"\b(?:dall?\s?['’]\s{0,2}|(?:dal|da|from|vom|du|del|de)\s{1,3})(?:the\s)?(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)?\s{0,3}(\d{1,2})(?!\d|[/.:,]\d)[^.;\n\d]{0,25}?"
                     r"\b(?:all?\s?['’]\s{0,2}|(?:al|a|to|until|bis|zum|au|el|ao)\s{1,3})(?:the\s)?(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)?\s{0,3}(\d{1,2})(?!\d|[/.:,]\d|\s?(?:euro|€|%|ore\b))")
_SEGNO = re.compile(r"[^\W\d_]{1,3}|[^\W\d_]{4,12}")


def tratti(testo) -> list[tuple[int, int]]:
    """[(19, 22)]: i tratti di giorni detti, a cifre o a parole."""
    return [(da, a) for m in _TRATTO.finditer(liscio(_in_cifre(str(testo or "")[:4000]))) if 1 <= (da := int(m[1])) < (a := int(m[2])) <= 31]


def _fine_del(giorno: int, spiegazione, chiesto) -> int:
    """Fin dove va il tratto che comincia quel giorno. 0 = non ce n'e' uno solo."""
    for testo in (chiesto, spiegazione):
        if len(fino := {a for da, a in tratti(testo) if da == giorno}) == 1:
            return fino.pop()
    return 0


def _settimana(f, t) -> list[int]:
    posti = sorted(t.giorni)
    iniziali = [""] * len(posti)
    for r in range(max(1, t.testa - 1), t.prima):   # «v | s | d | l», sopra o sotto ai numeri
        voci = [" ".join(f.si_legge(r, c).split()) for c in posti]
        if r != t.testa and sum(bool(re.fullmatch(r"[^\W\d_]{1,9}\.?", v)) for v in voci) * 10 >= len(posti) * 8:
            iniziali = voci
    prima = liscio(" \n ".join([f.nome, *(f.si_legge(r, c) for r in sorted(f.celle) if r < t.testa for c in f.celle[r])][:60]))
    return presenze._di_che_giorno([t.giorni[c] for c in posti], iniziali, prima)


def _le_altre(dati: bytes, a: dict, spiegazione, chiesto) -> tuple[dict, list[str], list[str]]:
    """({colonna: segno} di tutto il tratto, i giorni saltati perche' c'era gia' un segno, i sabati e le domeniche saltati)."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    if not t.giorni:
        return {}, [], []
    posti = sorted(t.giorni)
    di = {}
    for c in posti:
        di.setdefault(t.giorni[c][0], []).append(c)
    righe = [r for r in t.dati if any(c not in t.giorni and liscio(f.si_legge(r, c)) == liscio(str(a["quale"])) for c in t.nomi)]
    primo = re.fullmatch(r"\D{0,14}?(\d{1,2})(?:\s?[/ ].{0,14})?", str(a["colonna"]).strip())
    if len(righe) != 1 or not primo or not (fine := _fine_del(int(primo[1]), spiegazione, chiesto)) or any(len(di.get(g, ())) != 1 for g in range(int(primo[1]), fine + 1)):
        return {}, [], []
    settimana = dict(zip(posti, _settimana(f, t)))
    festa = any(f.si_legge(r, c).strip() for r in t.dati for c in posti if settimana[c] in (5, 6))
    fuori, gia, riposo = {}, [], []
    for g in range(int(primo[1]), fine + 1):
        c = di[g][0]
        if g != int(primo[1]) and settimana[c] in (5, 6) and not festa:
            riposo.append(str(g))
        elif g != int(primo[1]) and (era := f.si_legge(righe[0], c).strip()) and liscio(era) != liscio(str(a["valore"])):
            gia.append(f"{g} (c'è «{era}»)")
        else:
            fuori[str(t.nomi[c])] = a["valore"]
    nome = next(c for c in t.nomi if c not in t.giorni and liscio(f.si_legge(righe[0], c)) == liscio(str(a["quale"])))
    return {str(t.nomi[nome]) or "A": f.si_legge(righe[0], nome), **fuori}, gia, riposo


async def tutti(a: dict, spiegazione, chiesto, chiedi) -> tuple[dict, str]:
    """(la chiamata con tutti i giorni del tratto, quello che si dice all'AI). La stessa e "" = non e' il caso."""
    if a.get("che") != "scrivi" or a.get("casella") or a.get("tutte") or not isinstance(a.get("quale"), str) or not a["quale"].strip() or not re.search(r"\d", str(a.get("colonna") or "")) or not _SEGNO.fullmatch(str(a.get("valore") or "").strip()) or not (tratti(chiesto) or tratti(spiegazione)):
        return a, ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    riga: dict = {}
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            riga, gia, riposo = await argini.in_corsia("documenti", _le_altre, dati, a, spiegazione, chiesto)
    if len(riga) < 3:
        return a, ""
    giorni = list(riga)[1:]
    return ({**{k: v for k, v in a.items() if k not in ("quale", "colonna", "valore")}, "che": "compila", "righe": [riga]},
            f"\n(È un tratto di giorni: li ho segnati io tutti insieme, {', '.join(giorni)}." + (f" Non ho toccato {', '.join(gia)}: dillo all'utente." if gia else "") + (f" Sabato e domenica ({', '.join(riposo)}) no: in questo foglio non si segnano." if riposo else "") + ")")
