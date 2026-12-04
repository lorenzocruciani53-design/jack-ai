"""Gestione dei file allegati nella chat: immagini, documenti, audio, video.

Le immagini vengono passate direttamente a un modello AI con visione.
I documenti (PDF/testo) vengono letti ed estratti come testo.
L'audio viene trascritto con Groq Whisper (gratuito, serve una GROQ_API_KEY
separata da openrouter.ai: https://console.groq.com).
I video vengono "visti" davvero: estraiamo alcuni fotogrammi (come immagini,
tramite ffmpeg) più la traccia audio (trascritta con Groq come sopra), così il
modello con visione riceve sia le immagini che il testo parlato.
"""
from __future__ import annotations

import base64
import subprocess
import tempfile
from pathlib import Path

import httpx

from . import config

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

# Istanti del video (come frazione della durata totale) da cui estrarre un
# fotogramma: pochi punti ben distribuiti bastano a farsi un'idea del
# contenuto visivo senza appesantire troppo la richiesta al modello.
FRAME_FRAZIONI_TEMPO = (0.1, 0.4, 0.7, 0.92)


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


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _durata_video(percorso: str) -> float:
    import re

    try:
        r = subprocess.run([_ffmpeg_exe(), "-i", percorso], capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired as exc:
        raise AttachmentError("il video ha impiegato troppo tempo da analizzare.") from exc
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        raise AttachmentError("non riesco a leggere questo video (formato non riconosciuto).")
    ore, minuti, secondi = m.groups()
    return int(ore) * 3600 + int(minuti) * 60 + float(secondi)


async def analizza_video(data: bytes, filename: str) -> dict:
    """Estrae alcuni fotogrammi (come immagini) e trascrive l'audio (se presente,
    con Groq) da un video allegato, così Jack può analizzarne davvero il contenuto
    invece di sapere solo che è stato allegato. Ritorna
    {"frames": [data_url, ...], "trascrizione": str | None}."""
    with tempfile.TemporaryDirectory() as tmp:
        suffisso = Path(filename or "").suffix
        if not suffisso or len(suffisso) > 6:
            suffisso = ".mp4"
        ingresso = str(Path(tmp) / f"input{suffisso}")
        Path(ingresso).write_bytes(data)

        durata = _durata_video(ingresso)

        frames: list[str] = []
        for i, frazione in enumerate(FRAME_FRAZIONI_TEMPO):
            istante = max(0.0, min(durata * frazione, max(durata - 0.1, 0.0)))
            uscita = str(Path(tmp) / f"frame_{i}.jpg")
            try:
                subprocess.run(
                    [
                        _ffmpeg_exe(), "-ss", f"{istante:.2f}", "-i", ingresso,
                        "-frames:v", "1", "-vf", "scale=512:-2", "-q:v", "5", "-y", uscita,
                    ],
                    capture_output=True, timeout=20, check=True,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                continue
            if Path(uscita).exists():
                frames.append(image_to_data_url(Path(uscita).read_bytes(), "image/jpeg"))

        if not frames:
            raise AttachmentError("non sono riuscito a estrarre nessun fotogramma da questo video.")

        trascrizione = None
        audio_out = str(Path(tmp) / "audio.mp3")
        try:
            subprocess.run(
                [_ffmpeg_exe(), "-i", ingresso, "-vn", "-acodec", "libmp3lame", "-q:a", "5", "-y", audio_out],
                capture_output=True, timeout=30, check=True,
            )
            audio_bytes = Path(audio_out).read_bytes()
            if audio_bytes:
                trascrizione = await transcribe_audio(audio_bytes, "audio.mp3")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass  # il video non ha una traccia audio utilizzabile: va bene, si procede solo con i fotogrammi
        except AttachmentError:
            pass  # niente GROQ_API_KEY o trascrizione non riuscita: idem, si procede solo con i fotogrammi

        return {"frames": frames, "trascrizione": trascrizione}
