"""«I titoli lasciali in corsivo», e nella tesina c'era scritto «*Vita in salina*», con gli asterischi (1/1/2027).

Provando Jack con un'AI vera: un'AI mette il corsivo fra due asterischi, che in una chat si vede bene e dentro a un Word no: restano li', due segni in piu' per ogni libro, e le parole cosi' scritte non erano piu'
quelle di prima, quindi si perdeva anche il corsivo vero. Il grassetto («**cosi'**») si toglie gia' altrove. Qui, prima di scrivere in un documento:
- pulito():  via i due segni attorno alle parole, in quello che si scrive e in quello che si cerca. Le parole restano, e dove c'erano gia' il PC rimette il loro aspetto;
- resta tutto com'e' se quei segni ci sono nel documento o nella richiesta, e in un file di testo (li' sono il modo di scriverlo).
Un corsivo nuovo da qui non si mette: si dice all'AI, cosi' non racconta di averlo fatto. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import estranei, originale_resta
from .quale_riga import liscio

TIPI = (".docx", ".docm", ".odt", ".doc", ".rtf", ".pdf")
# «3 * 4 * 5», «Prezzo* 30 €, *IVA inclusa», «(*) dato stimato (*)», «c***o», «____»: quelli non sono un corsivo
_CORSIVO = re.compile(r"(?<![\w*\\])\*(?=[\w«\"“'‘¿¡])([^*\n]{1,400})(?<=[\w».!?…\"”'’%)])\*(?![\w*])")
_SOTTO = re.compile(r"(?<![\w_\\/])_(?=[^\W_]|[«\"“])([^_\n]{1,400})(?<=[^\s_(«“])_(?![\w_])")
_LO_VUOLE = re.compile(r"\b(?:corsiv\w|italic\w?|italique|kursiv)\b")
_C_E_GIA = re.compile(r"\b(?:lasci|tien|ten|manten|conserv|rest|riman)\w*\b[^.;\n]{0,60}\b(?:corsiv\w|italic\w?)\b|\b(?:corsiv\w|italic\w?)\b[^.;\n]{0,40}\b(?:rest|lasci|tien|com'er|com'e\b|come (?:sono|stanno|era|erano))\w*")


def _senza(t: str, sue: str) -> str:
    """Via i due segni, se nelle parole del documento e dell'utente («sue») quel segno non c'e'."""
    if "*" not in sue:
        t = _CORSIVO.sub(r"\1", t)
    return t if "_" in sue else _SOTTO.sub(r"\1", t)


def _quale(a: dict) -> str:
    f = a.get("file") if isinstance(a.get("file"), list) else [a.get("file")]
    return originale_resta.solo(f[0]) if f and isinstance(f[0], str) else ""


def _un_documento(a: dict) -> bool:
    if a.get("azione"):
        return a["azione"] in ("scrivi", "cambia_testo") and "dati" not in a and _quale(a).lower().endswith(TIPI)
    return str(a.get("tipo") or a.get("formato") or "").strip().lower() in ("word", "pdf", "docx", "doc", "odt")


def pulito(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza quei segni, che cosa dire all'AI, ""): non ferma niente."""
    if not isinstance(a, dict) or not _un_documento(a):
        return a, "", ""
    chiesto = estranei.intera(stato)[:20_000]
    suoi = [str(t or "") for d, t in (stato.get("documenti_letti") or {}).items() if liscio(originale_resta.solo(d)) == liscio(_quale(a))] if a.get("azione") else []
    sue = "".join({c for t in (chiesto, *suoi) for c in "*_" if c in re.sub(r"_{2,}", "", t)})   # «Firma ______» non conta

    def dentro(x):
        if isinstance(x, str):
            return _senza(x, sue)
        if isinstance(x, list):
            return [dentro(y) for y in x]
        return {k: dentro(v) for k, v in x.items()} if isinstance(x, dict) else x
    nuovo = {**a, **{k: dentro(a[k]) for k in ("testo", "cerca", "titolo", "sezioni", "tabella") if k in a}}
    if nuovo == a:
        return a, "", ""
    piano = liscio(chiesto)
    return nuovo, (" (Gli asterischi attorno alle parole li ho tolti: nel documento si sarebbero letti. Un corsivo nuovo da qui non si mette: dillo all'utente, in una frase.)" if _LO_VUOLE.search(piano) and not _C_E_GIA.search(piano) else ""), ""
