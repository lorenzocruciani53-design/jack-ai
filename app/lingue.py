"""Le frasi che il server manda all'utente (notifiche, messaggi di Jack fatti senza AI) nella lingua della sua app.

Usa gli stessi dizionari dell'app (static/lingue/<codice>.js, fatti da scripts/traduci_lingue.py). Le frasi si
scrivono in italiano con tr(lingua, "Tra {} giorni è il compleanno di {}", 3, "Anna"): estrai_frasi.py le trova da
sole (cerca «tr(») e le manda a tradurre. Se una frase non e' ancora tradotta resta in italiano.
"""
from __future__ import annotations

import functools
import json
import re
from pathlib import Path

from . import preferenze

_CARTELLA = Path(__file__).resolve().parent.parent / "static" / "lingue"


@functools.lru_cache(maxsize=64)
def _dizionario(codice: str) -> dict[str, str]:
    f = _CARTELLA / f"{codice}.js"
    if not re.fullmatch(r"[a-z]{2,3}", codice or "") or not f.is_file():
        return {}
    t = f.read_text(encoding="utf-8")
    try:
        return json.loads(t[t.index("{"): t.rindex("}") + 1])
    except ValueError:
        return {}


def di(username: str) -> str:
    """La lingua dell'app dell'utente ('it' se non si sa)."""
    codice = preferenze.ottieni(username).get("lingua_app") or "it"
    return codice if codice in preferenze.LINGUE else "it"


def sullo_schermo(lingua: str) -> str:
    """La lingua della cornice sul PC, che disegna le lettere latine, greche e cirilliche: per le altre, l'inglese."""
    prova = tr(lingua, "Jack ha bisogno di te")
    return "en" if any(ord(c) > 0x52F and not 0x1E00 <= ord(c) < 0x2000 for c in prova if c.isalpha()) else lingua


def tr(lingua: str, frase: str, *valori) -> str:
    """La frase nella lingua indicata, con i {} riempiti dai valori (in ordine)."""
    tradotta = _dizionario(lingua).get(frase) if lingua and lingua != "it" else None
    if tradotta:
        return re.sub(r"\{(\d+)\}", lambda m: str(valori[int(m.group(1))]) if int(m.group(1)) < len(valori) else "",
                      tradotta)
    pezzi = iter(valori)
    return re.sub(r"\{\}", lambda _: str(next(pezzi, "")), frase)


def per_la_cornice(lingua: str | None, frasi) -> dict[str, str]:
    """Le frasi che la cornice riempie da se' sul PC, tradotte: {italiano: tradotta}, vuoto in italiano. I «{}» restano da riempire, nell'ordine
    della frase italiana: dove una lingua li mette in un altro ordine si usa l'inglese."""
    lingua = sullo_schermo(lingua or "it")

    def tradotta(frase: str) -> str:
        for prova in (lingua, "en"):
            t = _dizionario(prova).get(frase) or ""
            if t and re.findall(r"\{(\d+)\}", t) == [str(n) for n in range(frase.count("{}"))]:
                return re.sub(r"\{\d+\}", "{}", t)
        return frase

    return {} if lingua == "it" else {f: tradotta(f) for f in frasi}
