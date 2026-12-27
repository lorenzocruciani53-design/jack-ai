"""«Denis Galli, carrello elevatore, scade il 06/11/2026»: quella data e' dell'altro suo corso, «lavori in quota» (27/12/2026).

Con un'AI vera: sette attestati letti bene, e nella lettera la persona giusta, la data giusta e il corso di un altro. Chi legge telefona per il corso sbagliato. Il documento da cui viene quella riga si
riconosce dalla data, se ce l'ha lui solo, e da un'altra sua cosa scritta li' accanto (la persona, la ditta). Da li' si sa anche che cosa ci andava.
- nel_testo(): la lettera coi valori rimessi a posto, prima di crearla. Tocca solo il valore di un altro documento, messo dove quel campo dice un'altra cosa.
In dubbio sta zitto: due date, due documenti possibili, il valore giusto gia' scritto li'. Solo codice, sul server."""
from __future__ import annotations

import datetime
import re

from . import elenco_nella_lettera, numeri_in_ordine
from .quale_riga import liscio

# «Corso: uso del carrello elevatore»
_CAMPO = re.compile(r"[ \t>*•-]{0,4}([^\W\d_][^:\n]{1,30}?)[ \t]{0,3}:[ \t]{0,4}(\S[^\n]{2,80})")
_VOCE = re.compile(r"[ \t]{0,3}(?:\d{1,2}[.)]|[-•*–])[ \t]{1,4}\S")
_NUMERATA = re.compile(r"[ \t]{0,3}\d{1,2}[.)][ \t]{1,4}\S")
_SOTTO = re.compile(r"[ \t]{1,12}\S|[ \t]{0,12}[-•*–][ \t]{1,4}\S")


def _carte(stato: dict, oggi: datetime.date) -> list[dict]:
    fuori = []
    for dove, testo in list((stato.get("documenti_letti") or {}).items())[:80]:
        campi, giorni = {}, set()
        for r in str(testo or "")[:20_000].splitlines()[:80]:
            sue = {g for _da, g, _f in numeri_in_ordine._date(r, oggi)}
            giorni |= sue
            if (m := _CAMPO.fullmatch(r.rstrip())) and not sue and re.search(r"[^\W\d_]{4}", m[2]):
                campi[liscio(m[1])] = "" if liscio(m[1]) in campi else m[2].strip(" \t.;,")
        if giorni and len(campi) >= 2:
            fuori.append({"dove": dove, "campi": {k: v for k, v in campi.items() if v}, "giorni": giorni})
    return fuori


def _parole(t) -> list[str]:
    return re.findall(r"[^\W_]+", liscio(t))


def _dov_e(valore: str, testo: str) -> re.Match | None:
    """Quelle parole, in fila, comunque siano spaziate."""
    pezzi = re.findall(r"[^\W_]+", valore)[:14]
    return re.search(r"(?<!\w)" + r"[^\w\n]{1,3}".join(map(re.escape, pezzi)) + r"(?!\w)", testo, re.I) if pezzi else None


def _blocchi(righe: list[str]) -> list[tuple[int, int]]:
    """Le voci dell'elenco: (prima riga, dopo l'ultima). Sotto a una voce numerata stanno anche le lineette."""
    fuori, i = [], 0
    while i < len(righe):
        if not _VOCE.match(righe[i]):
            i += 1
            continue
        fine, numerata = i + 1, bool(_NUMERATA.match(righe[i]))
        while fine < len(righe) and fine - i < 12 and _SOTTO.match(righe[fine]) and not _NUMERATA.match(righe[fine]) and (numerata or not _VOCE.match(righe[fine])):
            fine += 1
        fuori.append((i, fine))
        i = fine
    return fuori


def _a_posto(testo: str, carte: list[dict], oggi: datetime.date) -> str:
    righe = testo.split("\n")
    for da, a in _blocchi(righe):
        blocco = "\n".join(righe[da:a])
        giorni = {g for r in righe[da:a] for _x, g, _f in numeri_in_ordine._date(r, oggi)}
        if len(giorni) != 1:
            continue
        di = [c for c in carte if giorni <= c["giorni"]]
        if len(di) != 1:
            continue
        sua, parole = di[0], set(_parole(blocco))
        ci_sono = {k for k, v in sua["campi"].items() if set(_parole(v)) <= parole}
        if not any(len({liscio(c["campi"].get(k)) for c in carte if c["campi"].get(k)}) > 1 for k in ci_sono):   # la data da sola non basta: ci vuole un'altra cosa che lo distingue
            continue
        for k, giusto in sua["campi"].items():
            if k in ci_sono:
                continue
            d_altri = {liscio(v): v for c in carte if c is not sua and (v := c["campi"].get(k)) and liscio(v) != liscio(giusto) and not set(_parole(v)) <= {p for x in ci_sono for p in _parole(sua["campi"][x])}}
            trovati = [v for v in d_altri.values() if _dov_e(v, blocco)]
            if len(trovati) == 1 and (m := _dov_e(trovati[0], blocco)):
                blocco = blocco[:m.start()] + giusto + blocco[m.end():]
        righe[da:a] = blocco.split("\n")
    return "\n".join(righe)


def nel_testo(stato: dict, argomenti: dict, oggi: datetime.date | None = None) -> dict:
    """Gli argomenti della lettera, coi valori al loro posto."""
    if not isinstance(argomenti, dict) or len(stato.get("documenti_letti") or {}) < 2:
        return argomenti
    oggi = oggi or datetime.date.today()
    carte = _carte(stato, oggi)
    if len(carte) < 2:
        return argomenti
    nuovi = dict(argomenti)
    for testo, rimetti in list(elenco_nella_lettera._testi(nuovi)):
        if (giusto := _a_posto(testo, carte, oggi)) != testo and len(testo) < 60_000:
            rimetti(giusto)
    return nuovi
