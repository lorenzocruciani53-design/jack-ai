"""Registro dei servizi di AI: chi risponde, chi fallisce, in quanto tempo e con quanti token.

Resta in memoria (riparte a ogni avvio): serve a capire costi e qualita' guardando la gestione, e ogni errore che fa
passare alla riserva finisce anche nei log (prima le riserve fallivano in silenzio). I nomi dei modelli si vedono solo
nella gestione e nei log, mai agli utenti.
"""
from __future__ import annotations

import collections
import sys
import threading
import time

_LOCK = threading.Lock()
_CONTI: dict[tuple[str, str], dict] = {}
_ULTIMI: collections.deque = collections.deque(maxlen=100)


def segna(servizio: str, modello: str, inizio: float, errore: object = None, uso: dict | None = None) -> None:
    """inizio = time.monotonic() prima della chiamata; errore = l'eccezione (o il testo) se e' andata male."""
    secondi = max(0.0, time.monotonic() - inizio)
    uso = uso if isinstance(uso, dict) else {}
    entrati, usciti = int(uso.get("prompt_tokens") or uso.get("input_tokens") or 0), int(
        uso.get("completion_tokens") or uso.get("output_tokens") or 0)
    motivo = "" if errore is None else (str(errore) or type(errore).__name__)[:200]
    with _LOCK:
        c = _CONTI.setdefault((servizio, modello), {
            "servizio": servizio, "modello": modello, "risposte": 0, "errori": 0, "secondi": 0.0,
            "token_entrati": 0, "token_dalla_memoria": 0, "token_usciti": 0, "ultimo_errore": "", "ultimo_errore_alle": 0.0})
        if errore is None:
            c["risposte"] += 1
            c["secondi"] += secondi
            c["token_entrati"] += entrati
            c["token_dalla_memoria"] += int(uso.get("dalla_memoria") or 0)   # tra quelli entrati, riletti quasi gratis
            c["token_usciti"] += usciti
        else:
            c["errori"] += 1
            c["ultimo_errore"], c["ultimo_errore_alle"] = motivo, time.time()
        _ULTIMI.append({"alle": time.time(), "servizio": servizio, "modello": modello, "secondi": round(secondi, 2),
                        "ok": errore is None, "errore": motivo})
    if errore is not None:
        print(f"[ai] {servizio} · {modello}: non ha risposto dopo {secondi:.1f}s ({motivo}); provo la riserva",
              file=sys.stderr)


def riepilogo() -> dict:
    """Per la gestione: un riga per servizio e modello (i piu' usati prima) e le ultime chiamate."""
    with _LOCK:
        righe = [{**c, "secondi_medi": round(c["secondi"] / c["risposte"], 2) if c["risposte"] else None,
                  "secondi": round(c["secondi"], 1)} for c in _CONTI.values()]
        ultimi = list(_ULTIMI)[-30:]
    righe.sort(key=lambda r: -(r["risposte"] + r["errori"]))
    return {"servizi": righe, "ultime": ultimi[::-1]}


def azzera() -> None:
    with _LOCK:
        _CONTI.clear()
        _ULTIMI.clear()
