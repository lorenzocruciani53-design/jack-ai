"""Gestione dei file allegati nella chat: immagini, documenti, audio.

Le immagini vengono passate direttamente a un modello AI con visione.
I documenti (PDF/testo) vengono letti ed estratti come testo.
L'audio viene trascritto con Groq Whisper (gratuito, serve una GROQ_API_KEY
separata da openrouter.ai: https://console.groq.com).
"""
from __future__ import annotations

import base64

import httpx

from . import config

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


class AttachmentError(Exception):
    pass


def image_to_data_url(data: bytes, content_type: str) -> str:
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{content_type};base64,{b64}"


def extract_pdf_text(data: bytes, max_chars: int = 12000) -> str:
    from pypdf import PdfReader
    from io import BytesIO

    try:
        reader = PdfReader(BytesIO(data))
        testo = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere il PDF: {exc}") from exc
    testo = testo.strip()
    if not testo:
        raise AttachmentError("il PDF non contiene testo estraibile (forse è una scansione/immagine)")
    return testo[:max_chars]


async def transcribe_audio(data: bytes, filename: str) -> str:
    if not config.GROQ_API_KEY:
        raise AttachmentError(
            "GROQ_API_KEY non impostata: registrati gratis su console.groq.com per "
            "trascrivere i messaggi vocali, poi metti la chiave nelle variabili d'ambiente."
        )
    files = {"file": (filename or "audio.ogg", data)}
    payload = {"model": "whisper-large-v3-turbo", "response_format": "text"}
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}"}
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(GROQ_TRANSCRIPTION_URL, data=payload, files=files, headers=headers)
    if r.status_code >= 400:
        raise AttachmentError(f"trascrizione audio non riuscita ({r.status_code}): {r.text[:300]}")
    return r.text.strip()
