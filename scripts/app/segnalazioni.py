"""Segnalazioni dall'app (Impostazioni > Assistenza > «Segnala un problema»).

Restano nella tabella `segnalazioni` (Supabase) o in memoria in uso locale, e finiscono
anche nel log del server: cosi' non si perdono nemmeno se la tabella non c'e' ancora.
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone

from . import config, persistenza_locale

MAX_TESTO = 2000
TIPI = ("problema", "idea", "altro")


class _BackendMemoria:
    def __init__(self):
        self._segnalazioni: list[dict] = []

    def salva(self, riga: dict) -> None:
        self._segnalazioni.append(riga)

    def conta_recenti(self, username: str, dal: str) -> int:
        return sum(1 for s in self._segnalazioni if s["username"] == username and s["creata_at"] >= dal)


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva(self, riga: dict) -> None:
        self.client.table("segnalazioni").insert(riga).execute()

    def conta_recenti(self, username: str, dal: str) -> int:
        resp = self.client.table("segnalazioni").select("id").eq("username", username).gte("creata_at", dal).execute()
        return len(resp.data or [])


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("segnalazioni", _BackendMemoria(), ["_segnalazioni"])
    return _backend


def invia(username: str, tipo: str, testo: str, dove: str = "") -> None:
    """Salva la segnalazione. Solleva ValueError con un messaggio per l'utente se non va bene."""
    testo = (testo or "").strip()
    if tipo not in TIPI:
        tipo = "altro"
    if len(testo) < 5:
        raise ValueError("Scrivi qualche parola in più, così capiamo cosa succede.")
    if len(testo) > MAX_TESTO:
        raise ValueError(f"Al massimo {MAX_TESTO} caratteri.")
    adesso = datetime.now(timezone.utc)
    oggi = adesso.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    riga = {"id": str(uuid.uuid4()), "username": username, "tipo": tipo, "testo": testo,
            "dove": (dove or "")[:200], "creata_at": adesso.isoformat()}
    print(f"[segnalazione] {username} ({tipo}): {testo[:500]}", file=sys.stderr)
    backend = _ottieni_backend()
    try:
        if backend.conta_recenti(username, oggi) >= 10:
            raise ValueError("Hai già mandato molte segnalazioni oggi: riprova domani.")
        backend.salva(riga)
    except ValueError:
        raise
    except Exception as exc:  # tabella mancante o database giu': resta nel log qui sopra
        print(f"[segnalazione] non salvata nel database: {exc!r}", file=sys.stderr)
