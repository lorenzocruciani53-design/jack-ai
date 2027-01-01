"""«valori»: "3;3,5;3;4" dove ci va una lista (1/1/2027).

Provando Jack con un'AI vera: le ore di ogni giorno le aveva contate giuste, e quattro volte di fila le ha scritte in una riga sola («3;3,5;3», una per riga, «=["3", "3,5"]»). Il foglio le rifiutava ogni volta, e alla fine
ne ha fatto uno nuovo accanto a quello dell'utente. Quale valore va in quale riga si capisce lo stesso: qui diventa una lista. Quanti sono, e se bastano, lo controlla il foglio come prima. Una formula («=C4*2», «=SE(A1;B1;C1)») resta com'e'.
Solo regole, sta sul server."""
from __future__ import annotations

import json
import re


def _spezza(t: str) -> list | None:
    """Una riga sola che ne contiene tante."""
    dentro = t.strip().removeprefix("=").strip().removesuffix(";").strip()
    if dentro[:1] + dentro[-1:] in ("[]", "{}"):   # a pezzi, senza un'espressione sola: su duecentomila spazi non finiva piu' (1/1/2027)
        try:
            v = json.loads(dentro)
            if isinstance(v, list):
                return v
        except (ValueError, RecursionError):
            pass
        nudo = dentro[1:-1]
        if dentro[0] == "{" and ":" in nudo:   # {"4": "3"}: la riga e il valore, non una fila
            return None
        return [p.strip().strip("\"'«»") for p in re.split(r";" if ";" in nudo else r",\s*(?=[\"'])|,\s+|,(?!\d)", nudo)] if nudo.strip() else None
    if t.lstrip().startswith("="):
        return None
    t = t.strip().strip("\n")
    for segno in ("\n", ";", "|", "\t"):
        if segno in t:
            pezzi = [p.strip() for p in (t.strip(segno + " ") if segno == "|" else t.rstrip(segno + " ")).split(segno)]
            if segno == "\n" and len(pezzi) > 2 and all(p[-1:] in (",", ";") for p in pezzi[:-1]):   # «"3",» una per riga
                pezzi = [p.rstrip(",;") for p in pezzi]
            return [p.strip("\"'«»") for p in pezzi]
    return [p.strip().strip("\"'«»") for p in re.split(r",\s+", t)] if re.search(r",\s+\S", t) else None


def in_lista(a: dict) -> dict:
    """Gli argomenti di pc_foglio con «valori» messi in fila."""
    v = a.get("valori") if isinstance(a, dict) else None
    if isinstance(v, (list, tuple)) and len(v) == 1 and isinstance(v[0], str):
        v = v[0]
    if a.get("che") != "colonna" or not isinstance(v, str) or len(v) > 200_000:
        return a
    fila = _spezza(v)
    return {**a, "valori": fila} if fila and len(fila) > 1 and all(x is None or isinstance(x, (str, int, float)) for x in fila) else a
