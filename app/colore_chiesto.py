"""«Le righe sbagliate colorale di giallo»: se l'ha chiesto, alla fine devono essere colorate davvero (2/1/2027).

Provando Jack con un'AI vera: «sono evidenziate di giallo nel file», e nel file non era cambiato niente. A colorare e' pc_foglio con «che»: «colora» (colori_nel_foglio.py, sul PC). Qui si capisce
se l'utente un colore l'ha chiesto, e a fine lavoro, se in quel foglio non c'e', lo si dice a Jack una volta. Solo regole."""
from __future__ import annotations

import re

from . import estranei
from .quale_riga import liscio

DA_VERSIONE = 29
_COLORI = r"(?:giall[oaie]|arancion[ei]|ross[oaie]|rosa|viola|lilla|azzurr[oaie]|celest[ei]|blu|verd[ei]|grigi[oae]?|marron[ei]|yellow|red|green|blue|orange|purple|pink|gr[ae]y)(?: (?:chiar[oaie]|scur[oaie]))?"
_VERBO = (r"(?:evidenzi(?:a|are|amel[oaie]|amil[oaie]|arl[oaie]|armel[oaie]|ami|i|ando)?|color(?:a|are|amel[oaie]|amil[oaie]|al[oaie]|arl[oaie]|armel[oaie]|ami|i)|highlight|"
          r"(?:segn|marc|sottoline|dipin)\w{0,8}|(?:mett|fa|scriv|lasci)\w{0,8})")
_COL_COLORE = re.compile(rf"\b{_VERBO}\b(?P<che>[^.!?;\n]{{0,90}}?)\b(?:in|di|con il|col|con lo|con un|con)\s(?:(?:color[ei]|sfondo|fondo|evidenziatore)\s)?(?P<c>{_COLORI})\b")
_SOLO = re.compile(r"\b(?:evidenzi(?:a|ami|amel[oaie]|amil[oaie]|arl[oaie]|armel[oaie]|are)|color(?:al[oaie]|amel[oaie]|amil[oaie]|arl[oaie])|highlight)\b(?P<che>[^.!?;\n]{0,90})")
_NON = re.compile(r"\b(?:non|senza|don't|do not)\s(?:me\s|mi\s|le\s|li\s|lo\s|la\s)?\Z")
_LI = re.compile(r"\b(?:rig[ah]e?|casell[ae]|colonn[ae]|cell[ae]|foglio|excel|tabella|elenco|lista|rows?|cells?|columns?|sheet|quell[ei]|chi|nom[ei]|valor[ei]|numer[oi]|dat[aei]|le|li)\b")
_ALTRO = re.compile(r"\b(?:titolo|volantino|cartello|locandina|pulsant\w+|sito|pagina web|logo|disegn\w+|foto|immagin\w+|sfondo del|maglia|parete|word|pdf|lettera|testo della)\b")


def chiesto(t) -> dict | None:
    """{"colore": "giallo"} se vuole qualcosa colorato dentro a un foglio."""
    t = liscio(str(t or "")[:8000])
    for m in _COL_COLORE.finditer(t):
        dopo = re.split(r"[.!?;\n]", t[m.end():m.end() + 60])[0]   # «mi metti in verde le righe di chi ha pagato»
        if not _NON.search(t[max(0, m.start() - 20):m.start()]) and not _ALTRO.search(m["che"] + dopo) and (_LI.search(m["che"] + " " + dopo) or re.match(r"evidenzi|colora|highlight", m[0])):
            return {"colore": ("testo " if re.search(r"\bscritt[ae]\b|\btesto\b|\bcaratter[ei]\b", m["che"]) else "") + m["c"]}
    for m in _SOLO.finditer(t):
        if not _NON.search(t[max(0, m.start() - 20):m.start()]) and not _ALTRO.search(m["che"]):
            return {"colore": "giallo"}
    return None


def visto(stato: dict, doc: str) -> None:
    """Un foglio dell'utente, letto in questa richiesta."""
    if str(doc).lower().endswith((".xlsx", ".xlsm")) and len(stato.setdefault("fogli_da_colorare", [])) < 20 and doc not in stato["fogli_da_colorare"]:
        stato["fogli_da_colorare"].append(doc)


def fatto(stato: dict, a: dict) -> None:
    if a.get("che") == "colora":
        stato["colorato"] = True


def manca(stato: dict, risposta) -> str:
    """Detto a Jack, una volta: nel foglio il colore non c'e'."""
    visti = stato.get("fogli_da_colorare") or []
    if not visti or stato.get("colorato") or stato.get("colore_detto") or not isinstance(risposta, str) or not (c := chiesto(estranei.intera(stato))):
        return ""
    stato["colore_detto"] = True
    quale = visti[0] if len(visti) == 1 else "<il foglio>"
    return (f"L'utente ha chiesto delle righe (o delle caselle) colorate nel suo foglio, e nel file non e' ancora colorato niente. Si fa con pc_foglio, in una chiamata sola: {{\"file\": \"{quale}\", \"che\": \"colora\", \"colore\": \"{c['colore']}\", "
            "\"quale\": [\"<le parole di una riga>\", \"<le parole di un'altra>\"]}. Cambia solo il colore: quello che c'e' scritto resta com'e'. Colora proprio quelle che hai trovato, tutte, e poi rispondi. "
            "Se non ce n'e' nessuna da colorare, rispondi dicendolo.")
