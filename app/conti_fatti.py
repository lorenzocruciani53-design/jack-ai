"""Un numero calcolato dal programma non lo cambia chi ricontrolla la risposta (1/1/2027).

Provando Jack con un'AI vera: «17 adulti e 7 bambini, 24 in tutto» era giusto, l'aveva contato il programma con dentro anche la famiglia di chi scriveva. Il revisore, che e' un'altra AI, ce l'ha aggiunta una seconda volta:
«28 persone», e al ristorante arrivava il numero sbagliato. Una correzione che toglie un numero dei CONTI GIA' FATTI e ne mette uno che non sta ne' nei dati ne' nella richiesta si butta, e resta la risposta di prima.
Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import per_intero

_NUMERO = re.compile(r"(?<![\w.,:/-])\d{1,3}(?:\.\d{3})+(?:,\d{1,4})?(?![\w:/]|[.,]\d)|(?<![\w.,:/-])\d{1,9}(?:[.,]\d{1,4})?(?![\w:/]|[.,]\d|-\d)")
_BLOCCO = re.compile(r"CONTI GIA' FATTI da Jack[^\n]*\n((?:[ \t]{0,8}(?:-|Totali:)[^\n]*(?:\n|$))+)")


def _numeri(t) -> set[float]:
    fuori = set()
    for m in _NUMERO.finditer(str(t or "")[:200_000]):
        n = m[0]
        n = n.replace(".", "").replace(",", ".") if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", n) else n.replace(",", ".")
        fuori.add(round(float(n), 4))
    return fuori


def _testi(stato: dict) -> list[str]:
    calcolate = [t[:200_000] for t in stato.get("letti_pc") or () if isinstance(t, str) and t.startswith("CONTI GIA' FATTI da Jack con un programma")]   # le rate, i turni: non arrivano da uno strumento
    return calcolate + [t[:200_000] for m in stato.get("messages") or () if isinstance(m, dict) and m.get("role") == "tool" and isinstance(t := per_intero.di(m.get("content")), str)][-12:]


def coperta(stato: dict, bozza, domanda="") -> bool:
    """«Corretta: la benzina è 45 €. Il totale viene 76,40 €.»: corta, il conto l'ha fatto il programma e gli altri numeri li ha letti o detti lui. Farla rileggere a un'altra AI e' solo attesa."""
    if not isinstance(bozza, str) or not 0 < len(bozza) <= 350:
        return False
    testi = _testi(stato)
    fatti = {n for t in testi for b in _BLOCCO.findall(t) for n in _numeri(b)}
    suoi = _numeri(bozza)
    return bool(suoi & fatti) and suoi <= fatti | _numeri(domanda) | {n for t in testi for n in _numeri(t)}


def rovina(stato: dict, bozza, corretta, domanda="") -> bool:
    """La correzione butta un conto fatto dal programma e ci mette un numero che nessuno ha visto."""
    testi = _testi(stato)
    fatti = {n for t in testi for b in _BLOCCO.findall(t) for n in _numeri(b)}
    if not fatti:
        return False
    prima, dopo = _numeri(bozza), _numeri(corretta)
    if not (prima - dopo) & fatti:
        return False
    visti = prima | _numeri(domanda) | {n for t in testi for n in _numeri(t)}
    return bool(dopo - visti)
