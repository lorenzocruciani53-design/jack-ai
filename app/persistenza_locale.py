"""Salvataggio su file per chi usa Jack sul proprio PC senza Supabase.

Senza un database, account, chat e memoria vivono solo in memoria e sparirebbero a ogni
chiusura del programma. Con DATI_LOCALI=1 (impostato dallo script di configurazione)
lo stato dei backend "in memoria" viene salvato in una cartella (dati_locali/) dopo ogni
operazione e ricaricato all'avvio.
"""
from __future__ import annotations

import base64
import json
import os
import threading
from datetime import datetime
from pathlib import Path

from . import config

_lock = threading.Lock()


def _codifica(o):
    if isinstance(o, (bytes, bytearray)):
        return {"__b64__": base64.b64encode(bytes(o)).decode("ascii")}
    if isinstance(o, datetime):
        return o.isoformat()
    if isinstance(o, (set, tuple)):
        return list(o)
    raise TypeError(f"non serializzabile: {type(o)}")


def _decodifica(d: dict):
    if set(d) == {"__b64__"}:
        return base64.b64decode(d["__b64__"])
    return d


def _carica(file: Path) -> dict:
    try:
        return json.loads(file.read_text(encoding="utf-8"), object_hook=_decodifica)
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        # File rovinato (es. computer spento durante il salvataggio): meglio ripartire
        # da zero che non avviare, ma teniamo una copia per non perdere nulla.
        try:
            file.replace(file.with_suffix(".rovinato.json"))
        except OSError:
            pass
        return {}


def collega(nome: str, backend, attributi: list[str], metodi_che_modificano: list[str] | None = None):
    """Se DATI_LOCALI è attivo, ricarica gli `attributi` del backend dal file e li
    risalva dopo ogni metodo pubblico (o solo dopo `metodi_che_modificano`, se indicato).
    Altrimenti ritorna il backend invariato."""
    if not config.DATI_LOCALI:
        return backend

    cartella = Path(config.DATI_LOCALI_DIR)
    cartella.mkdir(parents=True, exist_ok=True)
    file = cartella / f"{nome}.json"

    for chiave, valore in _carica(file).items():
        if chiave in attributi:
            setattr(backend, chiave, valore)

    ultimo = {"testo": None}

    def salva() -> None:
        stato = {a: getattr(backend, a) for a in attributi}
        testo = json.dumps(stato, default=_codifica, ensure_ascii=False)
        with _lock:
            if testo == ultimo["testo"]:
                return
            tmp = file.with_suffix(".tmp")
            tmp.write_text(testo, encoding="utf-8")
            os.replace(tmp, file)  # sostituzione atomica: mai un file a metà
            ultimo["testo"] = testo

    def avvolgi(metodo):
        def interno(*args, **kwargs):
            risultato = metodo(*args, **kwargs)
            salva()
            return risultato

        interno.__name__ = getattr(metodo, "__name__", "metodo")
        return interno

    nomi = metodi_che_modificano
    if nomi is None:
        nomi = [n for n in dir(backend) if not n.startswith("_") and callable(getattr(backend, n))]
    for n in nomi:
        setattr(backend, n, avvolgi(getattr(backend, n)))
    return backend
