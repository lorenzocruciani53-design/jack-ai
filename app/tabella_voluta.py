"""«Mi fai un foglio solo, in PDF, con una tabella?»: e nel PDF c'era un elenco di frasi lunghe (1/1/2027).

Provando Jack con un'AI vera: i numeri erano giusti, ma il confronto fra i tre preventivi era scritto in tre righe fitte, e una tabella da guardare non c'era. Se l'utente ha chiesto una tabella e nel Word o nel PDF che sta per
nascere non ce n'e' nessuna, si chiede una volta di rimandare la stessa cosa con la tabella. La stessa chiamata rifatta passa. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

_LA_VUOLE = re.compile(r"\b(?:con|in|come|a|e|fammi|fai|fa[rt]e|farmi|prepara\w*|crea\w*|voglio|vorrei|serve|metti\w*|make|with|in|as|create)\s+(?:dentro\s+|sotto\s+|me\s+)?(?:(?:un['’]?|una|a|la)\s+)?(?:bella\s+|piccola\s+|semplice\s+|simple\s+|small\s+)?(?:tabell(?:a|ina|e)|table)\b"
                       r"(?!\s+(?:che\s+(?:ti|c['’]|ho|sta|hai|trovi)|allegat|qui sotto|di prima|in excel|excel))", re.I)
_NON_LA_VUOLE = re.compile(r"\b(?:senza|non (?:voglio|mettere|fare|metterci|serve)|niente|no|without|no)\s+(?:(?:una|la|un['’]?|a)\s+)?(?:tabell\w+|table)\b", re.I)
_UNA_TABELLA = re.compile(r"^[ \t]{0,6}\|?[^|\n]{1,300}\|[^\n]{1,2000}\n[ \t]{0,6}\|?[ \t:|-]{3,400}$|^[^\t\n]{1,200}\t[^\n]{1,400}\n[^\t\n]{1,200}\t", re.M)
_VOCE = re.compile(r"^\s{0,8}(?:[-•*–]|\d{1,2}[.)])\s+\S", re.M)
_FORMATI = ("word", "docx", "doc", "pdf", "odt")


def _c_e(a: dict) -> bool:
    """Una tabella, scritta in uno dei modi che l'app capisce."""
    def dentro(x, fondo=0) -> bool:
        if fondo > 5:
            return False
        if isinstance(x, str):
            return bool(_UNA_TABELLA.search(x[:200_000]))
        if isinstance(x, dict):
            return any(k in ("tabella", "righe", "colonne", "table", "rows", "fogli") and v for k, v in x.items()) or any(dentro(v, fondo + 1) for v in list(x.values())[:40])
        return isinstance(x, list) and any(dentro(v, fondo + 1) for v in x[:400])
    return any(a.get(k) for k in ("tabella", "righe", "fogli", "modello")) or any(dentro(a.get(k)) for k in ("sezioni", "testo", "contenuto"))


def passa(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, "", il rifiuto): come gli altri passaggi prima di un documento."""
    from . import estranei   # solo qui: lo usano tutti
    formato = str(a.get("formato") or "").strip().lower().lstrip(".")
    if stato.get("tabella_voluta") or formato not in _FORMATI:
        return a, "", ""
    chiesto = str(estranei.intera(stato) or "")[:20_000]
    if not _LA_VUOLE.search(chiesto) or _NON_LA_VUOLE.search(chiesto) or _c_e(a):
        return a, "", ""
    testo = json.dumps(a.get("sezioni") or a.get("testo") or "", ensure_ascii=False, default=str)[:200_000].replace("\\n", "\n")
    if len(_VOCE.findall(testo)) < 2 and len(testo) < 120:   # un documento quasi vuoto: se ne occupano altri
        return a, "", ""
    stato["tabella_voluta"] = True
    return a, "", ("NON CREATO ANCORA: l'utente ha chiesto una tabella, e in questo documento non c'e'. Rimanda la stessa chiamata con la tabella al posto dell'elenco: in «sezioni» {\"titolo\": \"…\", \"tabella\": [[\"<di chi>\", \"<prima cosa chiesta>\", "
                   "\"<seconda>\"], [\"…\", \"…\", \"…\"]]}: la prima riga coi nomi delle colonne, una per ogni cosa che l'utente vuole vedere, poi una riga per ognuno, con parole corte e gli stessi numeri. Quello che in una casella "
                   "non ci sta (un conto, un'avvertenza) va in «testo», sotto alla tabella.")
