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


# Una pagina lo scrive come vuole: «0832/123456», «0805551234», «+39 (0)832 12 34 56». Lo stesso numero, detto con uno spazio, non è inventato (30/12/2026).
_SCRITTO_COMUNQUE = re.compile(r"\d(?:[ .()/\u00a0\u2011\u2013-]{0,3}\d){5,}")


def _cifre(testo: str) -> set[str]:
    return {re.sub(r"\D", "", m[0]) for m in _TELEFONO.finditer(testo or "")}


def _del_paese(cifre: str) -> str:
    """«390832123456» e «00390832123456»: 0832123456."""
    return re.sub(r"\A(?:00)?39(?=[03]\d{5,}\Z)", "", cifre)


def _scritte(testo: str) -> str:
    """Tutti i numeri lunghi di quello che Jack ha davanti, in qualunque modo siano scritti: solo le cifre, uno per riga."""
    return "\n".join(re.sub(r"\D", "", m[0]) for m in _SCRITTO_COMUNQUE.finditer(testo or ""))


@functools.lru_cache(maxsize=1)
def _del_manuale() -> frozenset[str]:
    return frozenset(_cifre("\n".join(f"{v.get('sapere', '')} {v.get('mai', '')}" for _, v in manuale._carica().voci)))


@functools.lru_cache(maxsize=1)
def _brevi() -> frozenset[str]:
    """803 164, 800 558 822: i numeri verdi e corti scritti nelle schede."""
    try:
        return frozenset(re.sub(r"\D", "", m[0]) for _, v in manuale._carica().voci for m in re.finditer(r"(?<![\d.,])(?:80[03]|892|199)[ .]\d{3}(?:[ .]\d{3})?(?![\d€]|[.,]\d| ?euro)", f"{v.get('sapere', '')} {v.get('mai', '')}"))
    except Exception:  # noqa: BLE001 - senza manuale non si corregge niente
        return frozenset()


def _noti() -> set[str]:
    from . import vicinanza
    try:
        return set(_del_manuale()) | _cifre(vicinanza._IN_ITALIA if isinstance(vicinanza._IN_ITALIA, str) else str(vicinanza._IN_ITALIA)) | {"0223272327"}
    except Exception:  # noqa: BLE001 - senza manuale non si sa quali sono veri: non si toglie niente
        return set()


_ETICHETTE = re.compile(r"</?(?:font|span|div|p|center|small|big|u)(?: [^<>\n]{0,120})?>", re.I)
_DEL_MANUALE = re.compile(r"(?i) ?\((?:(?:sono |[èe] |come )?(?:le |la |i |il )?(?:\w+ ){0,3})?(?:dal|del|nel|col|secondo il) manuale\b(?! d(?:ell?['’a]|i |'))[^()\n]{0,60}\)")


_IL_MANUALE = ((re.compile(r"(?i)\b(?:il|nel|dal) manuale (?:è chiaro|dice|parla chiaro|lo dice)[^:.\n«]{0,20}: ?"), ""), (re.compile(r"(?i)\((?:dal |il |nel )?manuale: "), "("), (re.compile(r"(?i)\bè (?:scritt[ao] )?nel manuale:"), "è questa:"))
# «Esatto.», poi «No, non è uguale»: chi legge di corsa si ferma alla prima riga (30/12/2026).
_SI_E_NO = re.compile(r"(?i)\A\s*(?:esatto|sì|certo|giusto|corretto|vero)[.!]\s+(?=\W{0,3}no\b[,. ])")
_118_POLIZIA = re.compile(r"(?i)(?:\b(?:il |al )?numero verde )?\b118\b(?= ?\(?(?:della |la )?(?:polizia|carabinieri|questura))")


def _numero_storpiato(pezzo: str, chiesto: str) -> str:
    """«083 164» per l'803 164 dell'INPS: le stesse cifre di un numero vero, due scambiate di posto. Si rimette quello vero."""
    veri = _brevi()
    def giusto(m: re.Match) -> str:
        n = re.sub(r"\D", "", m[0])
        if n in veri or n in re.sub(r"\D", "", chiesto or ""):
            return m[0]
        simili = [v for v in veri if len(v) == len(n) and sorted(v) == sorted(n) and sum(a != b for a, b in zip(v, n)) == 2]
        return f"{simili[0][:3]} {simili[0][3:]}" if len(simili) == 1 else m[0]
    return re.sub(r"(?<![\w.,/€-])\d{3} ?\d{3}(?: ?\d{3})?(?![\w/]|[.,]\d| ?(?:€|euro|km|kg|persone|abitanti))", giusto, pezzo)


def _senza_citazioni(pezzo: str, prove: str) -> str:
    def via(m: re.Match) -> str:
        numeri = re.findall(r"\d+", m[0])
        return m[0] if numeri and all(re.search(rf"(?<!\d){n}(?!\d)", prove) for n in numeri) else ""
    return _PARENTESI.sub(via, pezzo)


def _senza_telefoni(pezzo: str, buoni: set[str], scritte: str = "") -> str:
    def inventato(t: str) -> bool:
        return any(n not in buoni and not any(b and n.endswith(b) for b in buoni) and _del_paese(n) not in scritte for n in _cifre(t))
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
    if not isinstance(risposta, str) or not risposta.strip() or not (re.search(r"[(<]|\d{3} ?\d{3}|\b118\b|(?i:manuale)", risposta) or _SI_E_NO.match(risposta)):
        return risposta
    risposta = _SI_E_NO.sub("", risposta, count=1)
    noti = _noti()
    buoni = noti | _cifre(prove) | _cifre(chiesto)
    scritte = _scritte(prove) + "\n" + _scritte(chiesto)
    pezzi = _BLOCCO.split(risposta)
    for i, pezzo in enumerate(pezzi):
        if i % 2:
            continue
        if not _CHIEDE_LA_LEGGE.search(chiesto or ""):
            pezzo = _senza_citazioni(pezzo, prove or "")
        if "<" in pezzo and "html" not in (chiesto or "").lower():
            pezzo = _ETICHETTE.sub("", pezzo)
        if not re.search(r"(?i)manual|istruzion|libretto", chiesto or ""):
            pezzo = _DEL_MANUALE.sub("", pezzo)
            for cerca, invece in _IL_MANUALE:
                pezzo = cerca.sub(invece, pezzo)
        pezzo = _118_POLIZIA.sub("112", pezzo)
        if noti:
            pezzo = _numero_storpiato(pezzo, chiesto)
            pezzo = _senza_telefoni(pezzo, buoni, scritte)
        pezzi[i] = pezzo
    nuova = "".join(pezzi)
    return nuova if len(re.findall(r"\w+", nuova)) >= 3 else risposta
