"""«Se l'atto non c'e' lasciala vuota», e nella casella c'era «non scritto nell'atto» (2/1/2027).

Provando Jack con un'AI vera, in un foglio di famiglia: quindici caselle con una frase al posto di niente. Quella casella poi non si ordina, non si conta, e chi la vede la crede una risposta.
- pulisci(a, chiesto):  le stesse righe senza quelle frasi. Solo se l'utente ha detto di lasciare vuoto, e solo per frasi che vogliono dire «non c'e'».
Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_VUOTO = re.compile(r"\b(?:lasci\w{1,8}|(?:dev\w{1,4}|che) (?:restar?e?|restino|rimang\w{1,4}|rimaner?e?|resti)|metti|tieni\w{0,3})\b[^.!?\n]{0,40}\b(?:vuot[oaie]|in bianco)\b|\bleave\b[^.!?\n]{0,40}\b(?:blank|empty)\b")
_NIENTE = re.compile(r"(?:dat[oi] )?(?:non (?:c'?e'?|ce n'?e'?|scritt[oaie]|indicat[oaie]|dett[oaie]|specificat[oaie]|disponibil[ei]|present[ei]|trovat[oaie]|not[oaie]|si sa|lo dice|riportat[oaie]|pervenut[oaie]|risulta)|mancant[ei]|manca|sconosciut[oaie]|ignot[oaie]|nessun[oa]?(?: dato| atto)?|"
                     r"vuot[oaie]|(?:da )?lasciat[oaie] vuot[oaie]|n\.? ?d\.?|n/d|n/a|\?{1,3}|-{1,3}|—|–|/)(?: (?:nell'?|nel|nella|negli|in|sull'?|dall'?|dal|dagli)\s?[a-z' ]{1,30})?\.?")


def _e_niente(v) -> bool:
    return isinstance(v, str) and len(v) < 60 and bool(_NIENTE.fullmatch(liscio(" ".join(v.split())).replace("’", "'").strip(" ()[]«»\"")))


_SEGNI = {"-": "trattin", "--": "trattin", "---": "trattin", "–": "trattin", "—": "trattin", "?": "punto interrogativo", "??": "punto interrogativo", "/": "barr"}


def _da_svuotare(chiesto: str, colonne: list[str]):
    """Quali caselle: «dove manca il telefono scrivi n.d., e lascia vuota la colonna Note» vuota solo le note, e «n.d.» l'ha chiesto l'utente (2/1/2027: la riga non si scriveva mai)."""
    vuote = [p for p in re.split(r"[.!?;,\n]\s|\s(?:e|ed|ma|poi)\s(?=(?:dove|quando|se|nel|nell[ao]|nei|negli|nelle|chi|per|mett|scriv|segn|lasci|il resto)\w{0,4}\b)", chiesto) if _VUOTO.search(p)]
    dette = {k for k in colonne for p in vuote if len(s := liscio(k).strip()) > 2 and re.search(rf"\b{re.escape(s[:-1] if len(s) > 4 else s)}", p)}

    def via(k: str, v) -> bool:
        if not _e_niente(v) or dette and k not in dette:
            return False
        scritto = liscio(" ".join(v.split())).strip(" ()[]«»\"")
        return k in dette or "vuot" in scritto or not re.search(rf"\b(?:scriv|mett|segn|indic|riport)\w{{0,8}}\b[^.!?\n]{{0,40}}?(?:{re.escape(scritto)}(?![a-z])" + (f"|{_SEGNI[scritto]}" if scritto in _SEGNI else "") + ")", chiesto)
    return via


def pulisci(a: dict, chiesto) -> dict:
    righe, chiesto = a.get("righe"), liscio(str(chiesto or "")[:6000])
    if a.get("che") not in ("compila", "aggiungi", "scrivi") or not _VUOTO.search(chiesto):
        return a
    if a["che"] == "scrivi":
        return {**a, "valore": ""} if _e_niente(a.get("valore")) and _da_svuotare(chiesto, [str(a.get("colonna") or "")])(str(a.get("colonna") or ""), a["valore"]) else a
    if not isinstance(righe, list) or not any(isinstance(r, dict) and any(map(_e_niente, r.values())) for r in righe[:3000]):
        return a
    via = _da_svuotare(chiesto, list(dict.fromkeys(str(k) for r in righe[:3000] if isinstance(r, dict) for k in r))[:200])
    nuove = [{k: v for i, (k, v) in enumerate(r.items()) if i == 0 or not via(str(k), v)} if isinstance(r, dict) else r for r in righe]
    return {**a, "righe": [r for r in nuove if not isinstance(r, dict) or len(r) > 1 or a["che"] == "aggiungi"]}
