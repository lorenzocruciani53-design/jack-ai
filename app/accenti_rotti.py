"""«giŕ scaduto», «al piů presto»: le lettere accentate che un'AI scrive storte (27/12/2026).

Con un'AI vera, in una lettera in Word: «giŕ» per «già», «piů» per «più». Succede quando scrive il testo dentro a un altro testo: la «à» diventa la lettera che ha lo stesso numero in un altro alfabeto
(«ŕ»), e cosi' «è» → «č», «ì» → «ě», «ò» → «ň», «ù» → «ů». Nel documento dell'utente restavano cosi'.
- pulito(): le rimette a posto in tutto quello che sta per finire nel documento. Solo se e' sicuro: quelle lettere esistono davvero in ceco, slovacco, croato; li' pero' ci sono anche «ř», «š», «ž», e la
            richiesta dell'utente le usa. Quindi: nessuna di quelle lettere nella richiesta, nessuna «ř/š/ž…» nel documento, e ognuna in fondo alla sua parola, dove in italiano sta l'accento.
Solo codice, sul server."""
from __future__ import annotations

import json
import re

_STORTE = str.maketrans("ŕčěňůŔČĚŇŮ", "àèìòùÀÈÌÒÙ")
_UNA = re.compile(r"[ŕčěňůŔČĚŇŮ]")
_IN_MEZZO = re.compile(r"[ŕčěňůŔČĚŇŮ](?=[^\W\d_])")
_ALTRA_LINGUA = re.compile(r"[řšžýťďľĺćđŘŠŽÝŤĎĽĹĆĐąęłńśźżőűėįųūāēīņļķģ]")


def _a_posto(dato, fondo: int = 0):
    if isinstance(dato, str):
        return dato.translate(_STORTE)
    if fondo > 6:
        return dato
    if isinstance(dato, list):
        return [_a_posto(x, fondo + 1) for x in dato]
    if isinstance(dato, dict):
        return {k: _a_posto(v, fondo + 1) for k, v in dato.items()}
    return dato


def pulito(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti con gli accenti a posto, "", ""): non dice niente e non ferma niente."""
    if not isinstance(a, dict):
        return a, "", ""
    try:
        tutto = json.dumps(a, ensure_ascii=False, default=str)[:400_000]
    except (TypeError, ValueError, RecursionError):
        return a, "", ""
    chiesto = str((stato or {}).get("richiesta_intera") or (stato or {}).get("user_message") or (stato or {}).get("chiesto") or "")[:20_000]
    if not _UNA.search(tutto) or _IN_MEZZO.search(tutto) or _ALTRA_LINGUA.search(tutto) or _UNA.search(chiesto) or _ALTRA_LINGUA.search(chiesto):
        return a, "", ""
    return _a_posto(a), "", ""
