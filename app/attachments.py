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


ESTENSIONI_TESTO = {
    ".csv", ".tsv", ".txt", ".md", ".json", ".xml", ".yml", ".yaml", ".ini", ".toml", ".log", ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".java", ".c", ".h", ".cpp", ".cs", ".go", ".rs", ".php", ".rb", ".sh", ".bat", ".ps1", ".sql",
}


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


def extract_docx_text(data: bytes, max_chars: int = 12000) -> str:
    from docx import Document
    from io import BytesIO

    try:
        doc = Document(BytesIO(data))
        pezzi = [p.text for p in doc.paragraphs]
        # Le tabelle (molto comuni nei documenti Word) non erano lette per niente:
        # un documento con il contenuto principale dentro una tabella risultava vuoto.
        for tabella in doc.tables:
            for riga in tabella.rows:
                celle = [c.text.strip() for c in riga.cells if c.text.strip()]
                if celle:
                    pezzi.append(" | ".join(celle))
        testo = "\n".join(pezzi)
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere il documento Word: {exc}") from exc
    testo = testo.strip()
    if not testo:
        raise AttachmentError("il documento Word non contiene testo estraibile")
    return testo[:max_chars]


def extract_xlsx_text(data: bytes, max_chars: int = 12000) -> str:
    from openpyxl import load_workbook
    from io import BytesIO

    try:
        cartella = load_workbook(BytesIO(data), read_only=True, data_only=True)
        righe = []
        for foglio in cartella.worksheets:
            righe.append(f"[Foglio: {foglio.title}]")
            for riga in foglio.iter_rows(values_only=True):
                celle = [str(v) for v in riga if v is not None]
                if celle:
                    righe.append(" | ".join(celle))
        testo = "\n".join(righe)
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere il foglio Excel: {exc}") from exc
    testo = testo.strip()
    if not testo:
        raise AttachmentError("il file Excel non contiene dati leggibili")
    return testo[:max_chars]


def extract_pptx_text(data: bytes, max_chars: int = 12000) -> str:
    from pptx import Presentation
    from io import BytesIO

    try:
        pres = Presentation(BytesIO(data))
        diapositive = []
        for i, slide in enumerate(pres.slides, start=1):
            testi = [shape.text for shape in slide.shapes if getattr(shape, "has_text_frame", False) and shape.text.strip()]
            # Le note del relatore spesso contengono dettagli non scritti sulla diapositiva
            # stessa (es. cosa dire a voce): prima non venivano lette per niente.
            if slide.has_notes_slide:
                note = (slide.notes_slide.notes_text_frame.text or "").strip()
                if note:
                    testi.append(f"[Note del relatore: {note}]")
            if testi:
                diapositive.append(f"[Diapositiva {i}]\n" + "\n".join(testi))
        testo = "\n\n".join(diapositive)
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere la presentazione PowerPoint: {exc}") from exc
    testo = testo.strip()
    if not testo:
        raise AttachmentError("la presentazione PowerPoint non contiene testo estraibile")
    return testo[:max_chars]


# Il primo e' il piu' preciso; il secondo prende il suo posto se e' al limite delle richieste.
_MODELLI_VOCE = ("whisper-large-v3", "whisper-large-v3-turbo")
# Parole che aiutano a scriverle giuste ("Apri WhatsApp" diventava "Apri un sacco").
_SUGGERIMENTO_VOCE = (
    "Conversazione in italiano con l'assistente Jack: WhatsApp, Chrome, Canva, PowerPoint, computer, promemoria."
)
# Frasi che il modello si inventa quando nell'audio non parla nessuno.
_FRASI_INVENTATE = ("grazie a tutti", "grazie per la visione", "grazie per aver guardato", "sottotitoli")


def _solo_inventata(testo: str) -> bool:
    pulito = testo.lower().strip(" .!?…")
    return len(pulito) < 80 and pulito.startswith(_FRASI_INVENTATE)


# Lingue che Whisper confonde con l'italiano quando la frase e' corta.
_CUGINE_ITALIANO = {"spanish", "portuguese", "catalan", "galician", "latin", "es", "pt", "ca", "gl", "la"}


async def _trascrivi_groq(client: httpx.AsyncClient, data: bytes, filename: str, lingua: str) -> tuple[str, str]:
    """(testo, lingua riconosciuta). lingua "auto" = la sceglie il modello."""
    files = {"file": (filename or "audio.ogg", data)}
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}"}
    for modello in _MODELLI_VOCE:
        payload = {"model": modello, "response_format": "verbose_json", "temperature": "0", "prompt": _SUGGERIMENTO_VOCE}
        if lingua != "auto":
            payload["language"] = lingua
            if lingua != "it":
                payload.pop("prompt")
        r = await client.post(GROQ_TRANSCRIPTION_URL, data=payload, files=files, headers=headers)
        if r.status_code != 429:
            break
    if r.status_code >= 400:
        raise AttachmentError(f"trascrizione audio non riuscita ({r.status_code}): {r.text[:300]}")
    try:
        d = r.json()
    except ValueError:
        return r.text.strip(), lingua
    return str(d.get("text") or "").strip(), str(d.get("language") or lingua).lower()


async def transcribe_audio(data: bytes, filename: str, lingua: str = "auto") -> str:
    """lingua "auto": il modello capisce da solo la lingua in cui parli. Sulle frasi corte
    capiva spagnolo al posto dell'italiano: in quel caso si riprova dicendogli «italiano»."""
    if not config.GROQ_API_KEY:
        raise AttachmentError(
            "GROQ_API_KEY non impostata: registrati gratis su console.groq.com per "
            "trascrivere i messaggi vocali, poi metti la chiave nelle variabili d'ambiente."
        )
    async with httpx.AsyncClient(timeout=120) as client:
        testo, riconosciuta = await _trascrivi_groq(client, data, filename, lingua)
        if lingua == "auto" and riconosciuta in _CUGINE_ITALIANO and len(testo.split()) <= 6:
            testo, _ = await _trascrivi_groq(client, data, filename, "it")
    return "" if _solo_inventata(testo) else testo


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
