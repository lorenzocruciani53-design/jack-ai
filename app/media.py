"""Archivio dei media generati da Jack (immagini e brevi video) E degli allegati che
l'utente carica in chat (foto, video, audio, documenti): stesso archivio per entrambi,
così anche un allegato caricato resta visibile/riproducibile riaprendo la conversazione,
invece di sparire dopo quella singola risposta (vedi main.py, _chat_core).

Accesso per id tramite l'endpoint /media/{nome}.

Come per il resto dell'app: se Supabase è configurato i media sono persistenti
(tabella 'media', salvati in base64), altrimenti restano in memoria e si perdono
al riavvio del server. I media NON vengono rimandati al modello AI nelle
conversazioni successive: nei messaggi salvati resta solo un link breve
(/media/{id}.ext), non l'immagine intera, per non sprecare contesto/token.
"""
from __future__ import annotations

import base64
import uuid
from datetime import datetime, timezone

from . import config, persistenza_locale

ESTENSIONE = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
    "video/mp4": "mp4",
    "video/webm": "webm",
    "video/quicktime": "mov",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/ogg": "ogg",
    "audio/mp4": "m4a",
    "audio/webm": "weba",
    "application/pdf": "pdf",
    "text/plain": "txt",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
}


class _BackendMemoria:
    def __init__(self):
        self._media: dict[str, dict] = {}

    def salva(self, username: str, content_type: str, dati: bytes) -> str:
        media_id = uuid.uuid4().hex
        self._media[media_id] = {
            "username": username,
            "content_type": content_type,
            "dati": dati,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        return media_id

    def ottieni(self, media_id: str) -> tuple[str, bytes] | None:
        m = self._media.get(media_id)
        if not m:
            return None
        return m["content_type"], m["dati"]


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva(self, username: str, content_type: str, dati: bytes) -> str:
        media_id = uuid.uuid4().hex
        self.client.table("media").insert(
            {
                "id": media_id,
                "username": username,
                "content_type": content_type,
                "dati_base64": base64.b64encode(dati).decode("ascii"),
            }
        ).execute()
        return media_id

    def ottieni(self, media_id: str) -> tuple[str, bytes] | None:
        resp = (
            self.client.table("media")
            .select("content_type, dati_base64")
            .eq("id", media_id)
            .limit(1)
            .execute()
        )
        righe = resp.data or []
        if not righe:
            return None
        return righe[0]["content_type"], base64.b64decode(righe[0]["dati_base64"])


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        # Solo "salva" modifica lo stato: evita di ricodificare tutti i media a ogni lettura.
        _backend = persistenza_locale.collega(
            "media", _BackendMemoria(), ["_media"], metodi_che_modificano=["salva"]
        )
    return _backend


def salva_media(username: str, content_type: str, dati: bytes) -> str:
    """Salva un media e ritorna il percorso con cui mostrarlo, es. /media/<id>.jpg."""
    media_id = _ottieni_backend().salva(username, content_type, dati)
    ext = ESTENSIONE.get(content_type, "bin")
    return f"/media/{media_id}.{ext}"


def ottieni_media(nome: str) -> tuple[str, bytes] | None:
    """Dato il nome del file servito (es. '<id>.jpg'), ritorna (content_type, bytes)."""
    media_id = nome.rsplit(".", 1)[0]
    return _ottieni_backend().ottieni(media_id)
