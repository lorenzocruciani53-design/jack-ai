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


def tr(lingua: str, frase: str, *valori) -> str:
    """La frase nella lingua indicata, con i {} riempiti dai valori (in ordine)."""
    tradotta = _dizionario(lingua).get(frase) if lingua and lingua != "it" else None
    if tradotta:
        return re.sub(r"\{(\d+)\}", lambda m: str(valori[int(m.group(1))]) if int(m.group(1)) < len(valori) else "",
                      tradotta)
    pezzi = iter(valori)
    return re.sub(r"\{\}", lambda _: str(next(pezzi, "")), frase)
