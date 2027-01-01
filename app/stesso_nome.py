"""«Gina Bossi» e «gina bossi» sono la stessa persona (1/1/2027).

Provando Jack con un'AI vera: in un elenco di vestiti venduti un nome era scritto una volta tutto minuscolo. Nei conti per persona ne uscivano due, con due somme da pagare; e Jack lo diceva anche, «se vuoi li unisco».
Solo maiuscole, spazi e accenti: «Rossi M.» e «Rossi Mario» restano due, e un codice («a1», «A1») non si tocca."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

_NOME = re.compile(r"[^\W\d_][^\W\d_'’.]*(?:[\s'’.-]+[^\W\d_][^\W\d_'’.]*){0,5}\.?")


def _nuda(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", " ".join(t.replace("’", "'").split()).casefold()) if not unicodedata.combining(c))


def scelte(valori) -> dict[str, str]:
    """{come e' scritto: come lo si scrive}, solo per quelli scritti in piu' modi. Vince il piu' usato; a pari, quello con le maiuscole."""
    conta = Counter(v for v in valori if isinstance(v, str) and 3 < len(v.strip()) <= 60)
    if len(conta) < 2 or len(conta) > 5000:
        return {}
    gruppi: dict[str, list[str]] = {}
    for v in conta:
        if _NOME.fullmatch(v.strip()):
            gruppi.setdefault(_nuda(v), []).append(v)
    fuori = {}
    for modi in gruppi.values():
        if len(modi) > 1:
            buono = max(modi, key=lambda v: (sum(p[:1].isupper() for p in v.split()) == len(v.split()) and not v.isupper(), conta[v], v == " ".join(v.split()), v))
            fuori.update({v: buono for v in modi if v != buono})
    return fuori


def in_colonna(celle: list) -> list:
    """Le caselle di una colonna, con un modo solo di scrivere lo stesso nome."""
    come = scelte(celle)
    return [come.get(c, c) if isinstance(c, str) else c for c in celle] if come else celle


def nelle_tabelle(tt: dict[str, list[dict]]) -> list[str]:
    """Le righe cambiano li' dove sono, prima che un programma le conti. -> le frasi da dire."""
    frasi = []
    for righe in tt.values():
        for colonna in righe[0] if righe else ():
            celle = [r.get(colonna) for r in righe]
            come = scelte(celle)
            if not come or len(set(c for c in celle if c is not None)) >= len(celle) and len(come) > 3:   # una colonna di descrizioni
                continue
            for r in righe:
                if isinstance(v := r.get(colonna), str) and v in come:
                    r[colonna] = come[v]
            frasi += [f"«{da}» e «{a}» sono la stessa voce scritta in due modi, contate insieme" for da, a in list(come.items())[:3]]
    return list(dict.fromkeys(frasi))[:4]
