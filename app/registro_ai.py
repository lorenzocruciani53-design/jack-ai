"""Registro dei servizi di AI: chi risponde, chi fallisce, in quanto tempo e con quanti token.

Resta in memoria (riparte a ogni avvio): serve a capire costi e qualita' guardando la gestione, e ogni errore che fa
passare alla riserva finisce anche nei log (prima le riserve fallivano in silenzio). I nomi dei modelli si vedono solo
nella gestione e nei log, mai agli utenti.
"""
from __future__ import annotations

import collections
import contextvars
import sys
import threading
import time

_LOCK = threading.Lock()
_CONTI: dict[tuple[str, str], dict] = {}
_ULTIMI: collections.deque = collections.deque(maxlen=100)

# Quante AI chiama un messaggio, per tipo di domanda (26/12/2026). Solo numeri: ne' il testo ne' chi l'ha scritto.
_TIPI: dict[str, dict] = {}
_MESSAGGIO: contextvars.ContextVar = contextvars.ContextVar("jack_messaggio_misurato", default=None)
_NUMERI = ("chiamate", "chiamate_dopo", "errori", "forte", "entrati", "dalla_memoria", "usciti")


def apri(tipo: str) -> dict:
    """Comincia a contare le chiamate di questo messaggio (e di quello che parte da lui: titolo, rilettura, riassunto)."""
    m = {"tipo": tipo, "chiuso": False, **dict.fromkeys(_NUMERI, 0)}
    _MESSAGGIO.set(m)
    return m


def tipo(nome: str) -> None:
    """Che domanda era, appena si capisce. Fuori da una chat non fa niente."""
    if (m := _MESSAGGIO.get()) is not None and nome:
        m["tipo"] = nome


def chiudi(m: dict) -> None:
    """La risposta e' arrivata: quello che si chiama da qui in poi (titolo, rilettura) si conta a parte."""
    with _LOCK:
        if m["chiuso"]:
            return
        m["chiuso"] = True
        t = _TIPI.setdefault(m["tipo"], {"messaggi": 0, "senza_ai": 0, **dict.fromkeys(_NUMERI, 0)})
        t["messaggi"] += 1
        t["senza_ai"] += not m["chiamate"]
        for k in _NUMERI:
            t[k] += m[k]


def _conta_nel_messaggio(modello: str, andata: bool, entrati: int, dalla_memoria: int, usciti: int) -> None:
    """Dentro _LOCK."""
    m = _MESSAGGIO.get()
    if m is None:
        return
    t = _TIPI[m["tipo"]] if m["chiuso"] and m["tipo"] in _TIPI else m
    if not andata:
        t["errori"] += 1
        return
    t["chiamate_dopo" if m["chiuso"] else "chiamate"] += 1
    t["forte"] += "opus" in modello or "fable" in modello
    t["entrati"] += entrati
    t["dalla_memoria"] += dalla_memoria
    t["usciti"] += usciti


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
        _conta_nel_messaggio(modello, errore is None, entrati, int(uso.get("dalla_memoria") or 0), usciti)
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
        tipi = sorted(({"tipo": k, **v} for k, v in _TIPI.items()), key=lambda t: -t["messaggi"])
    righe.sort(key=lambda r: -(r["risposte"] + r["errori"]))
    return {"servizi": righe, "ultime": ultimi[::-1], "messaggi": tipi}


def azzera() -> None:
    with _LOCK:
        _CONTI.clear()
        _ULTIMI.clear()
        _TIPI.clear()
