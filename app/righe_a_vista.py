"""Una tabella riconosciuta solo guardandola (25/12/2026).

Una rubrica che si disegna da sola: le scritte arrivavano sciolte, la riga scelta (azzurra) come tre pulsanti, e il pezzo di elenco che le stava sopra come un campo «che contiene Nome Alba
Serra Anna Verdi». Per cambiare un numero di telefono l'AI ha provato a scriverlo nel titolo della colonna. Qui le scritte che stanno in fila e in colonna tornano a essere righe, come nelle
finestre che le sanno dire (tabelle.py): «Anna Verdolini | 333 5550101 | Viterbo (scelta)», coi nomi delle colonne detti una volta sola.

Non e' una tabella un modulo (ogni scritta ha accanto il suo campo) ne' un tastierino (ogni scritta e' un pulsante): quelli restano com'erano."""
from __future__ import annotations

import re
from statistics import median

_RIGHE_MINIME = 3
_CIFRE = re.compile(r"\d")


def _file(scritte: list[tuple], u: float) -> list[dict]:
    """Le scritte alla stessa altezza, dall'alto in basso; dentro una fila da sinistra a destra."""
    fuori: list[dict] = []
    for i in sorted(range(len(scritte)), key=lambda i: scritte[i][2] + scritte[i][4] / 2):
        c = scritte[i][2] + scritte[i][4] / 2
        if fuori and abs(c - fuori[-1]["c"]) <= 0.45 * u:
            fuori[-1]["quali"].append(i)
        else:
            fuori.append({"c": c, "quali": [i]})
    for f in fuori:
        f["quali"].sort(key=lambda i: scritte[i][1])
    return fuori


def _regolari(file: list[dict], u: float) -> list[tuple[int, int]]:
    """I tratti di file alla stessa distanza l'una dall'altra (una riga non letta in mezzo si perdona): [(prima, ultima)]."""
    fuori, i = [], 0
    while i < len(file) - 1:
        passo, j = file[i + 1]["c"] - file[i]["c"], i + 1
        while passo <= 3.4 * u and j + 1 < len(file):
            salto = file[j + 1]["c"] - file[j]["c"]
            if min(abs(salto - passo), abs(salto - 2 * passo)) > max(2.5, 0.14 * passo):
                break
            j += 1
        if passo <= 3.4 * u and j - i + 1 >= _RIGHE_MINIME:
            fuori.append((i, j))
            i = j
        else:
            i += 1
    return fuori


def _colonne(scritte: list[tuple], file: list[list[int]]) -> list[tuple[float, float]]:
    """Dove stanno le colonne: le scritte una sopra l'altra si toccano di lato, fra una colonna e l'altra resta un vuoto."""
    fuori: list[list[float]] = []
    for x0, x1 in sorted((scritte[i][1], scritte[i][1] + scritte[i][3]) for f in file for i in f):
        if fuori and x0 <= fuori[-1][1]:
            fuori[-1][1] = max(fuori[-1][1], x1)
        else:
            fuori.append([x0, x1])
    return [(a, b) for a, b in fuori]


def _in_riga(scritte: list[tuple], quali: list[int], u: float) -> bool:
    """Cominciano, finiscono o hanno il mezzo nello stesso punto: una colonna vera, non scritte capitate una sotto l'altra."""
    for punto in (lambda s: s[1], lambda s: s[1] + s[3], lambda s: s[1] + s[3] / 2):
        v = [punto(scritte[i]) for i in quali]
        m = median(v)
        if sum(abs(x - m) <= max(4, 0.4 * u) for x in v) >= 0.7 * len(v):
            return True
    return False


def _di_griglia(z: tuple, tutti: list[tuple], u: float) -> bool:
    """Un riquadro che ne tocca un altro, sopra o sotto: e' la casella di una griglia. I campi di un modulo stanno staccati."""
    m = max(3, 0.2 * u)
    return any(q is not z and min(z[2], q[2]) - max(z[0], q[0]) > 0.6 * (z[2] - z[0]) and (abs(q[1] - z[3]) <= m or abs(z[1] - q[3]) <= m) for q in tutti)


def trova(scritte: list[tuple], riquadri: list[dict], pulsanti: dict[int, tuple], colorata) -> list[dict]:
    """scritte = (testo, x, y, larga, alta); riquadri = {"z", "nomi": [(distanza, quale)], "dentro": [quale]}; pulsanti = {quale: riquadro}; colorata(quale) = dietro c'e' un colore vero.
    -> [{"righe": [[quale scritta c'e' in ogni colonna, -1 = nessuna]], "testata": lo stesso, o None, "scelta": quale riga e' quella scelta, o -1}]"""
    if len(scritte) < 2 * _RIGHE_MINIME:
        return []
    u = max(9.0, median(s[4] for s in scritte))
    file, fuori = _file(scritte, u), []
    scatole = [r["z"] for r in riquadri]
    for prima, ultima in _regolari(file, u):
        # la testata puo' stare a un'altra distanza; una fila che non c'entra (un titolo) non ha scritte nelle stesse colonne
        for da in ((prima - 1, prima) if prima and file[prima]["c"] - file[prima - 1]["c"] <= 3.4 * u else (prima,)):
            righe = [f["quali"] for f in file[da:ultima + 1]]
            colonne = _colonne(scritte, righe)
            in_colonna = [[i for f in righe for i in f if a - 1 <= scritte[i][1] + scritte[i][3] / 2 <= b + 1] for a, b in colonne]
            vere = [k for k, quali in enumerate(in_colonna) if len(quali) >= max(2, 0.5 * len(righe)) and _in_riga(scritte, quali, u)]
            piene = sum(1 for f in righe if sum(any(i in in_colonna[k] for i in f) for k in vere) >= 2)
            if len(vere) >= 2 and piene >= max(_RIGHE_MINIME, 0.6 * len(righe)) and (da == ultima or sum(any(i in in_colonna[k] for i in righe[0]) for k in vere) >= min(2, len(vere))):
                break
        else:
            continue
        mie = {i for f in righe for i in f}
        # un modulo: ogni scritta ha il suo campo. Un tastierino, o una colonna di pulsanti «Apri»: i pulsanti stanno in tante file diverse.
        col_campo = {i for r in riquadri if not _di_griglia(r["z"], scatole, u) for i in ([min(r["nomi"])[1]] if r["nomi"] else r["dentro"] if len(r["dentro"]) == 1 else []) if i in mie}
        if sum(1 for f in righe if col_campo & set(f)) >= max(2, 0.4 * len(righe)):
            continue
        premute = [n for n, f in enumerate(righe) if any(i in pulsanti and not _di_griglia(pulsanti[i], list(pulsanti.values()) + scatole, u) for i in f)]
        di_pulsanti = [quali for quali in in_colonna if len(premute) > max(2, 0.4 * len(righe)) and sum(i in pulsanti for i in quali) >= 0.6 * len(quali)]
        dei_pulsanti = {i for quali in di_pulsanti for i in quali if i in pulsanti}
        if len(dei_pulsanti) >= 0.5 * len(mie):
            continue
        posti = lambda f: [next((i for i in f if i in quali and i not in dei_pulsanti), -1) for quali in in_colonna]  # noqa: E731
        tabella = [p for p in map(posti, righe) if any(i >= 0 for i in p)]
        testo = lambda i: scritte[i][0] if i >= 0 else ""  # noqa: E731
        coi_numeri = [k for k in range(len(in_colonna)) if sum(bool(_CIFRE.search(testo(r[k]))) for r in tabella[1:]) >= 0.6 * max(1, len(tabella) - 1)]
        in_testa = len(tabella) > _RIGHE_MINIME and not any(_CIFRE.search(testo(i)) for i in tabella[0]) and sum(i >= 0 for i in tabella[0]) >= 2 and any(tabella[0][k] >= 0 for k in coi_numeri)
        corpo = tabella[1:] if in_testa else tabella
        azzurre = [n for n, r in enumerate(corpo) if all(colorata(i) for i in r if i >= 0)]
        fuori.append({"righe": corpo, "testata": tabella[0] if in_testa else None, "scelta": azzurre[0] if len(azzurre) == 1 and len(corpo) >= _RIGHE_MINIME else -1,
                      "sue": mie - dei_pulsanti})
    return fuori
