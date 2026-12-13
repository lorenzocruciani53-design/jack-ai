"""Copia di sicurezza del database, una al giorno, sul PC di casa.

Si fa solo dove il disco resta (il Jack aperto sul computer, non quello online) e quando il
database e' configurato. Il file contiene chat e account: sta in dati_locali, che non va su GitHub.
I file caricati (tabella "media") restano fuori: sono grandi e farebbero copie enormi.
"""
from __future__ import annotations

import gzip
import json
import os
from datetime import date
from pathlib import Path

from . import config

TABELLE = ("users", "conversations", "messages", "projects", "memorie_utente",
           "preferenze_utente", "promemoria", "condivisioni", "push_sottoscrizioni")
DA_TENERE = 14
_PAGINA = 1000


def cartella() -> Path:
    return Path(config.DATI_LOCALI_DIR) / "copie"


def serve() -> bool:
    return bool(config.SUPABASE_URL and config.SUPABASE_KEY) and not os.environ.get("RENDER")


def _leggi(client, tabella: str) -> list[dict]:
    righe: list[dict] = []
    while True:
        pezzo = client.table(tabella).select("*").range(len(righe), len(righe) + _PAGINA - 1).execute().data or []
        righe += pezzo
        if len(pezzo) < _PAGINA:
            return righe


def fai(client=None) -> Path | None:
    """La copia di oggi, se non c'e' gia'. Ritorna il file scritto."""
    destinazione = cartella() / f"jack-{date.today().isoformat()}.json.gz"
    if destinazione.exists() or (client is None and not serve()):
        return None
    if client is None:
        from supabase import create_client
        client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
    dati, mancanti = {}, []
    for tabella in TABELLE:
        try:
            dati[tabella] = _leggi(client, tabella)
        except Exception:  # una tabella che non c'e' non fa saltare le altre
            mancanti.append(tabella)
    if not dati.get("users") and not dati.get("conversations"):
        return None  # database irraggiungibile: meglio nessuna copia che una vuota
    destinazione.parent.mkdir(parents=True, exist_ok=True)
    provvisorio = destinazione.with_suffix(".tmp")
    with gzip.open(provvisorio, "wt", encoding="utf-8") as f:
        json.dump({"tabelle": dati, "mancanti": mancanti}, f, ensure_ascii=False, default=str)
    os.replace(provvisorio, destinazione)
    for vecchia in sorted(cartella().glob("jack-*.json.gz"))[:-DA_TENERE]:
        vecchia.unlink(missing_ok=True)
    return destinazione
