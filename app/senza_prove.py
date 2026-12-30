"""Articoli di legge e numeri di telefono che un'AI scrive a memoria (30/12/2026).

Nell'esame la risposta era giusta e la rovinava un'aggiunta: «art. 542» invece del 537, un numero verde contro la depressione che non esiste, l'indirizzo e il telefono di un consolato
inventati. Chi legge non ha modo di accorgersene. Qui si guarda se la citazione o il numero stanno in qualcosa che Jack ha davvero davanti (il manuale, le pagine lette, quello che ha
scritto l'utente): se no si tolgono. Solo dove si puo' togliere senza rompere la frase; nei testi pronti da copiare e nel codice non si tocca niente."""
from __future__ import annotations

import functools
import re

from . import manuale

_BLOCCO = re.compile(r"(```.*?(?:```|\Z))", re.S)
_CITA = r"(?:artt?\.?|articol[oi]|comma|co\.|d\.? ?l\.?(?: ?gs\.?)?|d\.? ?p\.? ?r\.?|legge|l\.|decreto|reg(?:olamento|\.)?|cass(?:azione|\.)?|trib(?:unale|\.)?|sent(?:enza|\.)?|ordinanza)"
_PARENTESI = re.compile(rf"(?i) ?\((?:(?:ai sensi (?:del|dell['’]|della) ?|es\. |ex |vedi |v\. )?){_CITA}[^()\n]{{0,110}}\)")
_CHIEDE_LA_LEGGE = re.compile(r"(?i)\b(?:articol[oi]|art\.|comma|norma\w*|che legge|quale legge|la legge|codice civile|codice penale|riferiment\w+ normativ\w+|sentenz\w+|ricorso|diffid\w+)\b")
_TELEFONO = re.compile(r"(?<![\w/.,=-])(?:\+\d{2,3}[ .-]?\d(?:[ .-]?\d){6,11}|(?:800|803|840|848|199|892|899)(?:[ .-]?\d){3,6}|0\d{1,3}[ .-]\d(?:[ .-]?\d){4,8})(?![\w/-])")
_COL_TELEFONO = re.compile(r" ?\((?:[^()\n]{0,60}?)(?:\+\d{2}|\b800|\b0\d)[^()\n]{0,80}\)")
_FRASE = re.compile(r"(?<=[.!?…])\s+(?=[^\s])")


def _cifre(testo: str) -> set[str]:
    return {re.sub(r"\D", "", m[0]) for m in _TELEFONO.finditer(testo or "")}


@functools.lru_cache(maxsize=1)
def _del_manuale() -> frozenset[str]:
    return frozenset(_cifre("\n".join(f"{v.get('sapere', '')} {v.get('mai', '')}" for _, v in manuale._carica().voci)))


def _noti() -> set[str]:
    from . import vicinanza
    try:
        return set(_del_manuale()) | _cifre(vicinanza._IN_ITALIA if isinstance(vicinanza._IN_ITALIA, str) else str(vicinanza._IN_ITALIA)) | {"0223272327"}
    except Exception:  # noqa: BLE001 - senza manuale non si sa quali sono veri: non si toglie niente
        return set()


def _senza_citazioni(pezzo: str, prove: str) -> str:
    def via(m: re.Match) -> str:
        numeri = re.findall(r"\d+", m[0])
        return m[0] if numeri and all(re.search(rf"(?<!\d){n}(?!\d)", prove) for n in numeri) else ""
    return _PARENTESI.sub(via, pezzo)


def _senza_telefoni(pezzo: str, buoni: set[str]) -> str:
    def inventato(t: str) -> bool:
        return any(re.sub(r"\D", "", m[0]) not in buoni and not any(b and re.sub(r"\D", "", m[0]).endswith(b) for b in buoni) for m in _TELEFONO.finditer(t))
    pezzo = _COL_TELEFONO.sub(lambda m: "" if inventato(m[0]) else m[0], pezzo)
    if not inventato(pezzo):
        return pezzo
    righe = []
    for riga in pezzo.split("\n"):
        if not inventato(riga):
            righe.append(riga)
            continue
        tenute = [f for f in _FRASE.split(riga) if not inventato(f)]
        if tenute and not re.fullmatch(r"\W*\d*\W*", " ".join(tenute)):
            righe.append(" ".join(tenute))
    return "\n".join(righe)


def pulita(risposta: str, prove: str, chiesto: str = "") -> str:
    """La risposta senza le citazioni e i telefoni che non stanno da nessuna parte. prove: tutto quello che l'AI aveva davanti. Se non resterebbe niente, com'era."""
    if not isinstance(risposta, str) or not risposta.strip() or "(" not in risposta and not _TELEFONO.search(risposta):
        return risposta
    noti = _noti()
    buoni = noti | _cifre(prove) | _cifre(chiesto)
    pezzi = _BLOCCO.split(risposta)
    for i, pezzo in enumerate(pezzi):
        if i % 2:
            continue
        if not _CHIEDE_LA_LEGGE.search(chiesto or ""):
            pezzo = _senza_citazioni(pezzo, prove or "")
        if noti:
            pezzo = _senza_telefoni(pezzo, buoni)
        pezzi[i] = pezzo
    nuova = "".join(pezzi)
    return nuova if len(re.findall(r"\w+", nuova)) >= 3 else risposta
