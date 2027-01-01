"""Una colonna nuova, e i valori scivolati di una riga (1/1/2027).

Provando Jack con un'AI vera: nel listino c'erano i titoli, «SCARPE», «BORSE E CINTURE», e i prezzi nuovi li ha scritti in fila saltando il primo titolo. 8,50 e' finito accanto a «SCARPE», 19 accanto ai tacchi, e cosi' fino in
fondo. Le righe che sono solo un titolo si vedono: se i valori scritti sono tanti quante le altre, ognuno va alla sua. Un titolo e' scritto tutto in maiuscolo, in mezzo a righe che non lo sono: «Ugo», che a gennaio non ha pagato, sta da solo
nella sua riga anche lui, e la quota di febbraio finiva a quello dopo (ricontrollo dell'1/1/2027). Solo regole, sta sul server."""
from __future__ import annotations

from . import conti_a_programma


def _vuoto(x) -> bool:
    return x is None or isinstance(x, str) and not x.strip()


def _maiuscolo(t: str) -> bool:
    lettere = [c for c in t if c.isalpha()]
    return len(lettere) > 2 and all(c.isupper() for c in lettere)


def _righe(testo: str, foglio) -> list[tuple[str, bool]] | None:
    """[(come si chiama, e' solo un titolo?)], senza le scritte in fondo. None = non si sa quale foglio, o titoli non ce ne sono."""
    tt = conti_a_programma.tabelle(testo)
    if isinstance(foglio, str) and foglio.strip():
        tt = {k: v for k, v in tt.items() if k.strip().lower() == foglio.strip().lower()} or tt
    fuori = []
    for righe in tt.values():
        com_e = [(str(next((v for v in r.values() if not _vuoto(v)), "")), sum(not _vuoto(v) for v in r.values()) < 2) for r in righe]
        while com_e and com_e[-1][1]:
            com_e.pop()
        dati = [n for n, t in com_e if not t]
        if any(t for _n, t in com_e) and len(dati) >= 3 and all(_maiuscolo(n) for n, t in com_e if t) and sum(map(_maiuscolo, dati)) * 4 < len(dati):
            fuori.append(com_e)
    return fuori[0] if len(fuori) == 1 else None


def serve(a: dict) -> bool:
    return isinstance(a, dict) and a.get("che") == "colonna" and isinstance(a.get("valori"), list) and len(a["valori"]) >= 3


def al_posto(a: dict, testo: str) -> tuple[dict, str]:
    """(gli argomenti coi valori ognuno alla sua riga, la nota per Jack). Se non si capisce, com'erano."""
    if not serve(a) or not isinstance(testo, str) or not testo.strip() or (com_e := _righe(testo, a.get("foglio"))) is None:
        return a, ""
    valori = a["valori"]
    fuori_posto = any(not _vuoto(v) and titolo for v, (_n, titolo) in zip(valori, com_e))
    veri = [v for v in valori if not _vuoto(v)]
    if not fuori_posto or len(veri) != sum(not t for _n, t in com_e):
        return a, ""
    fila = iter(veri)
    return {**a, "valori": ["" if titolo else next(fila) for _n, titolo in com_e]}, " I valori li ho messi io ognuno alla sua riga: quelle che sono solo un titolo («" + next(n for n, t in com_e if t)[:40] + "») restano vuote."
