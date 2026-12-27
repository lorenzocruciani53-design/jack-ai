"""«Da 3 a 8 giocatori, dai 10 anni», e nella scheda stava scrivendo da 2 a 4, dagli 8 (AI vera, 27/12/2026).

I numeri di una scheda che nasce da un documento stanno nella riga che parla proprio di quella voce. Si correggono solo due cose che si leggono in un modo solo: il minimo e il massimo («da 3 a 8 giocatori»)
e l'eta' da cui si comincia («dai 10 anni», «10 anni in su»). Due forchette, due eta', o due righe diverse per la stessa voce: non si tocca niente. Solo regole, sul server."""
from __future__ import annotations

import re

from .durate import _N, _n
from .quale_riga import liscio

_FORCHETTA = re.compile(rf"\b(?:da|dai|from|von|de|entre) (?P<a>{_N}) (?:a|ai|to|bis|y|ate) (?P<b>{_N})\b(?: (?P<cosa>[a-z]{{2,20}}))?")
_ALTRO = re.compile(r"ann[io]|mes[ie]|or[ae]|minut[io]|min|euro|metri|cm|kg|anos|years?|jahren?|ans|centimetri|litri|gradi|settimane|giorni")   # «da 6 a 10 anni» non sono i giocatori
_ANNI = re.compile(rf"\b(?:dai|dagli|dalle|da|from|ab|des|desde) (?P<a>{_N}) (?:ann[io]|anos|years?|jahren?|ans)\b(?! a )|\b(?P<b>{_N}) (?:ann[io]|anos|years?|jahren?|ans) (?:in su|e oltre|y mas|and up|et plus)\b")
_MINIMO, _MASSIMO = re.compile(r"\bmin(?:im\w*)?\b"), re.compile(r"\b(?:mass?im\w*|max(?:im\w*)?)\b")
_ETA = re.compile(r"\b(?:eta|anni|age|alter|edad|idade)\b")


def _riga(titolo: str, documenti: dict) -> str:
    """La riga del documento che comincia con quel titolo; "" = nessuna, o piu' d'una diversa."""
    nome = liscio(titolo).strip(" .")
    if len(nome) < 4:
        return ""
    trovate = {liscio(r).strip() for t in list((documenti or {}).values())[:60] for r in str(t or "")[:40_000].splitlines() if len(r) < 1500 and re.match(rf"{re.escape(nome)}(?!\w)", liscio(r).lstrip(" -•*0123456789.)"))}
    return trovate.pop() if len(trovate) == 1 else ""


_SOLO_PER = re.compile(r"\b(?:solo|soltanto|solamente|esattamente|only|just|nur) (?:per|in|for|fur) (?P<n>\w{1,12})\b(?: (?P<cosa>[a-z]{2,20}))?")
_DA_RIEMPIRE = re.compile(r"\W*(?:contiene\W*)?[01]?\W*")


def riempi(elenco: dict, righe: list[dict], documenti: dict, detto: str = "") -> list[str]:
    """I campi che l'AI non ha nominato, e che nel modulo sono rimasti com'erano («1», «0»): «si gioca da 2 a 5», e nella scheda nuova da 1 a 1 (AI vera, 27/12/2026). elenco: il modulo che ha davanti, ancora vuoto."""
    if not documenti:
        return []
    suoi, fatte = [v[1] for v in (elenco or {}).values() if v[0] in ("campo di testo", "cursore") and v[1] and _DA_RIEMPIRE.fullmatch(str(v[2] or ""))], []
    minimi, massimi = [n for n in suoi if _MINIMO.search(liscio(n)) and not _ETA.search(liscio(n))], [n for n in suoi if _MASSIMO.search(liscio(n)) and not _ETA.search(liscio(n))]
    for r in righe:
        gia = {liscio(str(k)).strip(" .:") for k, v in r.items() if str(v if v is not None else "").strip()}
        chi = next((v for k, v in r.items() if str(k).lower() != "riga" and isinstance(v, str) and re.search(r"[^\W\d_]{3}", v)), "")
        riga = _riga(str(chi), documenti) if chi else ""
        mancano = [n for n in suoi if liscio(n).strip(" .:") not in gia and (_ETA.search(liscio(n)) or n in minimi or n in massimi)] if riga else []
        for n in mancano:
            prova = {"Titolo": chi, n: "0"}
            if correggi(prova, documenti):
                r[n] = prova[n]
        soli = {_n(m["n"]) for m in _SOLO_PER.finditer(riga) if not _ALTRO.fullmatch(m["cosa"] or "")} - {0, None}
        if len(soli) == 1 and len(minimi) == len(massimi) == 1 and minimi[0] in mancano and massimi[0] in mancano and not any(n in r for n in (minimi[0], massimi[0])) and not _FORCHETTA.search(riga):
            r[minimi[0]] = r[massimi[0]] = str(next(iter(soli)))
        fatte += [f"«{n[:40]}» = {r[n]} per «{str(chi)[:50]}»: lo dice il documento" for n in mancano if r.get(n)]
    return fatte


def correggi(campi: dict, documenti: dict, detto: str = "") -> list[str]:
    """Una scheda {campo: valore}. Torna che cosa ha cambiato. «detto» = la richiesta dell'utente: un numero che ha scritto lui non si tocca."""
    chi = next((v for k, v in campi.items() if str(k).lower() != "riga" and isinstance(v, str) and re.search(r"[^\W\d_]{3}", v)), "")
    if not documenti or not chi or not (riga := _riga(str(chi), documenti)):
        return []
    forchette = [m for m in _FORCHETTA.finditer(riga) if not _ALTRO.fullmatch(m["cosa"] or "")]
    eta = {_n(m["a"] or m["b"]) for m in _ANNI.finditer(riga)}
    fatte = []
    for k, v in campi.items():
        piatto, c_e = liscio(str(k))[:80], re.fullmatch(r"\s*(\d{1,4})\s*\+?\s*", str(v if v is not None else ""))
        if not c_e or re.search(rf"(?<!\d){c_e[1]}(?!\d)", detto or ""):
            continue
        basso, alto, giusto = _MINIMO.search(piatto), _MASSIMO.search(piatto), 0
        if _ETA.search(piatto):
            giusto = next(iter(eta)) if len(eta) == 1 and not alto else 0
        elif bool(basso) != bool(alto) and len(forchette) == 1 and any(p[:5] in riga for p in re.findall(r"[a-z]{5,}", piatto) if not _MINIMO.match(p) and not _MASSIMO.match(p)):
            giusto = _n(forchette[0]["a" if basso else "b"])
        if giusto and int(c_e[1]) != giusto:
            campi[k] = str(giusto)
            fatte.append(f"«{str(k)[:40]}» = {giusto} per «{str(chi)[:50]}» (c'era {c_e[1]}): lo dice il documento")
    return fatte
