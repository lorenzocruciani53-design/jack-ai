"""«Aggiungimi una colonna con entro quando va fatta la prossima revisione» (1/1/2027, con un'AI vera).

Jack ha chiamato due volte pc_foglio con «valori» vuoto: due colonne col titolo e niente sotto, e la risposta «ho aggiunto la scadenza, calcolata dall'ultima revisione». Una colonna nuova si fa coi valori:
- tieni():  le colonne gia' calcolate dal programma, da usare se l'AI manda la chiamata senza;
- guarda(): la chiamata senza valori: ci mette quelli, o si ferma una volta. Se l'utente la vuole vuota (le firme, le crocette), passa.
Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import conti_a_programma
from .quale_riga import liscio

_LA_VUOLE_VUOTA = re.compile(r"\bcolonn[ae]\b[^.;!?\n]{0,60}\b(?:vuot[ae]|in bianco|da (?:riempire|compilare|segnare|firmare|spuntare)|a mano|a penna|firm\w+|crocett\w+|spunt\w+|per (?:scriver\w*|segnar\w*|le note|gli appunti|metterci))\b|\b(?:vuot[ae]|bianc[ah]e?)\b[^.;!?\n]{0,20}\bcolonn[ae]\b|\b(?:empty|blank) columns?\b|\bcolumns?\b[^.;!?\n]{0,40}\b(?:empty|blank|to fill)\b|\b(?:la|le|li|lo) (?:riempio|compilo|scrivo|metto|firmano|riempiono) (?:io|loro|poi|dopo|a mano)\b")


# «Aggiungi una colonna Note», e basta: nasce vuota. Con dentro qualcosa: «una colonna con…», «scrivici…», una regola, un conto.
_CON_QUALCOSA = re.compile(r"\bcolonn[ae]\b[^.;!?\n]{0,40}\b(?:con|dove|in cui|che (?:dic\w+|mostr\w+|segn\w+|indic\w+)|per vedere|per sapere)\b|\b(?:scrivi|scrivici|scrivimi|mettici|mettimi|segnaci|calcola\w*|riempi\w*|compila\w*)\b[^.;!?\n]{0,80}\bcolonn[ae]\b|\bcolonn[ae]\b[^.!?\n]{0,80}\b(?:scriv(?:i|ici|imi)|mett(?:i|ici|imi)|segna\w*|calcola\w*)\b|\bcolumns? (?:with|showing|that)\b")


def _piena(v) -> bool:
    return any(map(_piena, v)) if isinstance(v, (list, tuple)) else v is not None and str(v).strip(" ;,|\n\t") != ""


def _corto(a: dict) -> str:
    f = a.get("file")
    return re.split(r"[\\/]", str((f or [""])[0] if isinstance(f, list) else f or ""))[-1].lower()


def _parole(x) -> set[str]:
    return {p[:5] for p in re.findall(r"[a-z]{3,}", liscio(str(x or "")))} - {"per", "del", "della", "delle", "dei", "con", "entro"}


def tieni(stato: dict, chiamate: list[str]) -> list[tuple[str, dict]]:
    """Le colonne gia' calcolate: [("pc_foglio", gli argomenti)]."""
    stato["colonne_pronte"] = [x for c in chiamate if (x := json.loads(c)).get("che") == "colonna"]
    return [("pc_foglio", x) for x in stato["colonne_pronte"]]


_LA_SCRIVE_LUI = re.compile(r"\b(?:scriv|mett|segn|compil|riemp|firm)(?:o|iamo|ono|ano) (?:io|noi|loro|lui|lei)\b|\b(?:ci|la|le|lo|li) (?:scriv|mett|segn|compil|riemp|firm)(?:o|iamo|ono|ano)\b|\b(?:vuot[ae]|in bianco|a mano|a penna)\b|\b(?:i|we) (?:will |'ll )?(?:fill|write)\b")


def _la_scrive_lui(nome: str, piano: str) -> bool:
    """Di questa colonna, l'utente ha detto che la riempie lui."""
    for p in _parole(nome):
        for m in re.finditer(rf"\b{re.escape(p)}", piano):
            dopo = re.split(r"[.;!?\n]|, e\b|\be (?:un'altra|una|la)\b", piano[m.start():m.start() + 120])[0]
            if _LA_SCRIVE_LUI.search(dopo):
                return True
    return False


def guarda(stato: dict, a: dict, chiesto) -> tuple[dict, str, str]:
    """(gli argomenti, che cosa dire sotto, il rifiuto)."""
    if not isinstance(a, dict) or a.get("che") != "colonna":
        return a, "", ""
    nome, piano = " ".join(str(a.get("nome_colonna") or "").split())[:60], liscio(str(chiesto or "")[:6000])
    if _piena(a.get("valori")) or _piena(a.get("valore")):   # quella calcolata l'ha gia' scritta lei: non va a finire in un'altra
        stato.setdefault("colonne_messe", []).extend(x["nome_colonna"] for x in stato.get("colonne_pronte") or [] if _parole(x["nome_colonna"]) & _parole(nome))
        return a, "", ""
    if _la_scrive_lui(nome, piano):   # «e un'altra colonna Meccanico dove ci scrivo io»: ci finivano le scadenze (1/1/2027)
        return a, "", ""
    pronte = [x for x in stato.get("colonne_pronte") or [] if _corto(x) in (_corto(a), _corto(a) + ".xlsx") and x["nome_colonna"] not in stato.get("colonne_messe", ())]
    vicine = [x for x in pronte if liscio(x["nome_colonna"]).strip() == liscio(str(a.get("nome_colonna") or "")).strip()] or [x for x in pronte if _parole(x["nome_colonna"]) & _parole(a.get("nome_colonna"))]
    chieste = max(len(re.findall(r"\bcolonn[ae]\b|\bcolumns?\b", piano)), 2 if re.search(r"\b(?:due|tre|quattro|two|three|another) (?:nuove |altre |new )?(?:colonn|column)|\bun'altra\b", piano) else 1)
    una_sola = len(stato.get("colonne_pronte") or []) >= chieste   # calcolate tutte quelle chieste: questa e' quella che manca, anche con un altro nome
    if x := vicine[0] if len(vicine) == 1 else pronte[0] if len(pronte) == 1 and una_sola else None:
        stato.setdefault("colonne_messe", []).append(x["nome_colonna"])
        return {**{k: v for k, v in a.items() if k != "valore"}, "foglio": x["foglio"], "valori": x["valori"]}, "\n(Dall'app: «valori» era vuoto, e ci ho messo quelli calcolati dal programma, riga per riga.)", ""
    if _LA_VUOLE_VUOTA.search(piano) or not (_CON_QUALCOSA.search(piano) or conti_a_programma.a_regola(chiesto) and conti_a_programma.da_scrivere(chiesto)) or nome in stato.setdefault("colonne_vuote", []):
        return a, "", ""
    stato["colonne_vuote"].append(nome)
    return a, "", (f"NON AGGIUNTO: la colonna «{nome}» uscirebbe col titolo e basta, perche' in «valori» non c'e' niente. Rimanda la chiamata con «valori»: una lista con un valore per ogni riga della tabella, nell'ordine delle righe (\"\" per quelle da lasciare in bianco), "
                   "oppure una formula. Se invece deve restare vuota, ripeti questa stessa chiamata.")
