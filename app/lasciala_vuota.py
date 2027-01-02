"""«Se l'atto non c'e' lasciala vuota», e nella casella c'era «non scritto nell'atto» (2/1/2027).

Provando Jack con un'AI vera, in un foglio di famiglia: quindici caselle con una frase al posto di niente. Quella casella poi non si ordina, non si conta, e chi la vede la crede una risposta.
- pulisci(a, chiesto):  le stesse righe senza quelle frasi. Solo se l'utente ha detto di lasciare vuoto, e solo per frasi che vogliono dire «non c'e'».
Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_VUOTO = re.compile(r"\b(?:lasci\w{1,8}|restan?o?|rimang\w{1,4}|rest[ai]|metti|tieni\w{0,3})\b[^.!?\n]{0,40}\b(?:vuot[oaie]|in bianco)\b|\bleave\b[^.!?\n]{0,40}\b(?:blank|empty)\b")
_NIENTE = re.compile(r"(?:dat[oi] )?(?:non (?:c'?e'?|ce n'?e'?|scritt[oaie]|indicat[oaie]|dett[oaie]|specificat[oaie]|disponibil[ei]|present[ei]|trovat[oaie]|not[oaie]|si sa|lo dice|riportat[oaie]|pervenut[oaie]|risulta)|mancant[ei]|manca|sconosciut[oaie]|ignot[oaie]|nessun[oa]?(?: dato| atto)?|"
                     r"vuot[oaie]|(?:da )?lasciat[oaie] vuot[oaie]|n\.? ?d\.?|n/d|n/a|\?{1,3}|-{1,3}|—|–|/)(?: (?:nell'?|nel|nella|negli|in|sull'?|dall'?|dal|dagli)\s?[a-z' ]{1,30})?\.?")


def _e_niente(v) -> bool:
    return isinstance(v, str) and len(v) < 60 and bool(_NIENTE.fullmatch(liscio(" ".join(v.split())).replace("’", "'").strip(" ()[]«»\"")))


def pulisci(a: dict, chiesto) -> dict:
    righe = a.get("righe")
    if a.get("che") not in ("compila", "aggiungi", "scrivi") or not _VUOTO.search(liscio(str(chiesto or "")[:6000])):
        return a
    if a["che"] == "scrivi":
        return {**a, "valore": ""} if _e_niente(a.get("valore")) else a
    if not isinstance(righe, list) or not any(isinstance(r, dict) and any(map(_e_niente, r.values())) for r in righe[:3000]):
        return a
    nuove = [{k: v for i, (k, v) in enumerate(r.items()) if i == 0 or not _e_niente(v)} if isinstance(r, dict) else r for r in righe]
    return {**a, "righe": [r for r in nuove if not isinstance(r, dict) or len(r) > 1 or a["che"] == "aggiungi"]}
