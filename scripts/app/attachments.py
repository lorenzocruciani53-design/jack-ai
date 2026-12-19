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

import asyncio
import base64
import re
import subprocess
import tempfile
import time
from pathlib import Path

import httpx

from . import config

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB: i file che passano dal server (senza archivio R2)
TESTO_MASSIMO = 2_000_000  # caratteri salvati di un allegato (circa 700 pagine fitte)
PAGINE_MASSIME = 1000      # di un PDF, come Claude
SECONDI_LETTURA = 90       # oltre, si tiene quello che si e' letto
SEGMENTO_AUDIO = 600       # secondi: pezzi da 10 minuti (circa 2,4 MB a 32 kbit/s, sotto i 25 MB di Groq)

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"


class AttachmentError(Exception):
    pass


ESTENSIONI_TESTO = {
    ".csv", ".tsv", ".txt", ".md", ".json", ".xml", ".yml", ".yaml", ".ini", ".toml", ".log", ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".java", ".c", ".h", ".cpp", ".cs", ".go", ".rs", ".php", ".rb", ".sh", ".bat", ".ps1", ".sql",
}


def image_to_data_url(data: bytes, content_type: str) -> str:
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{content_type};base64,{b64}"


def _apri(sorgente):
    """I lettori accettano sia i byte (file piccoli, in memoria) sia il percorso di un file su disco
    (file grandi presi dall'archivio: non stanno in memoria)."""
    from io import BytesIO

    return BytesIO(sorgente) if isinstance(sorgente, (bytes, bytearray)) else sorgente


def testo_pdf(sorgente, max_chars: int = TESTO_MASSIMO) -> tuple[str, str]:
    """(testo, nota). Al massimo PAGINE_MASSIME pagine e SECONDI_LETTURA secondi."""
    from pypdf import PdfReader

    try:
        reader = PdfReader(_apri(sorgente))
        totale = len(reader.pages)
        pezzi, lunghezza, lette = [], 0, 0
        scadenza = time.monotonic() + SECONDI_LETTURA
        for pagina in reader.pages[:PAGINE_MASSIME]:
            testo_pagina = pagina.extract_text() or ""
            lette += 1
            pezzi.append(f"[Pagina {lette}]\n{testo_pagina}" if totale > 1 else testo_pagina)
            lunghezza += len(testo_pagina)
            if lunghezza >= max_chars or time.monotonic() > scadenza:
                break
    except Exception as exc:
        raise AttachmentError(f"non sono riuscito a leggere il PDF: {exc}") from exc
    testo = "\n".join(pezzi).strip()
    if not "".join(p.split("]", 1)[-1] for p in pezzi).strip():
        raise AttachmentError("il PDF non contiene testo estraibile (forse è una scansione/immagine)")
    nota = f"Lette le prime {lette} pagine su {totale}." if lette < totale else ""
    return testo[:max_chars], nota


def extract_pdf_text(data: bytes, max_chars: int = 12000) -> str:
    return testo_pdf(data, max_chars)[0]


def extract_docx_text(data, max_chars: int = 12000) -> str:
    from docx import Document
    try:
        doc = Document(_apri(data))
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


def extract_xlsx_text(data, max_chars: int = 12000) -> str:
    from openpyxl import load_workbook
    try:
        cartella = load_workbook(_apri(data), read_only=True, data_only=True)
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


def extract_pptx_text(data, max_chars: int = 12000) -> str:
    from pptx import Presentation
    try:
        pres = Presentation(_apri(data))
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


TIPI_DOCUMENTO = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
}


def e_documento(tipo: str) -> bool:
    return tipo in TIPI_DOCUMENTO or tipo.startswith("text/")


def decodifica_testo(dati: bytes) -> str:
    """Il testo di un file, qualunque codifica abbia: UTF-16 col BOM (Excel «Testo Unicode»), UTF-8 (anche
    tagliato a meta' di un carattere, se e' solo l'inizio del file) e Windows-1252 (Blocco note e CSV di
    Excel vecchi: accenti ed euro)."""
    if dati.startswith((b"\xff\xfe", b"\xfe\xff")):
        return dati.decode("utf-16", errors="replace")
    if dati.startswith(b"\xef\xbb\xbf"):
        dati = dati[3:]
    try:
        return dati.decode("utf-8")
    except UnicodeDecodeError as exc:
        if exc.start >= len(dati) - 3 and exc.reason == "unexpected end of data":
            return dati[:exc.start].decode("utf-8", errors="replace")
        return dati.decode("cp1252", errors="replace")


def estrai_testo(sorgente, tipo: str) -> tuple[str, str]:
    """(testo, nota) di un documento: i byte, o il percorso del file su disco. Fino a TESTO_MASSIMO
    caratteri. AttachmentError se non si riesce a leggere."""
    if tipo == "application/pdf":
        return testo_pdf(sorgente)
    lettori = {"docx": extract_docx_text, "xlsx": extract_xlsx_text, "pptx": extract_pptx_text}
    if TIPI_DOCUMENTO.get(tipo) in lettori:
        return lettori[TIPI_DOCUMENTO[tipo]](sorgente, TESTO_MASSIMO), ""
    if tipo.startswith("text/"):
        if isinstance(sorgente, (bytes, bytearray)):
            dati = bytes(sorgente)
        else:
            with open(sorgente, "rb") as f:
                dati = f.read(TESTO_MASSIMO * 2)
        testo = decodifica_testo(dati)
        nota = f"Letti i primi {TESTO_MASSIMO:,} caratteri.".replace(",", ".") if len(testo) > TESTO_MASSIMO else ""
        return testo[:TESTO_MASSIMO], nota
    raise AttachmentError("tipo di file non riconosciuto")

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
    client = _client_trascrizione()
    testo, riconosciuta = await _trascrivi_groq(client, data, filename, lingua)
    if lingua == "auto" and riconosciuta in _CUGINE_ITALIANO and len(testo.split()) <= 6:
        testo, _ = await _trascrivi_groq(client, data, filename, "it")
    return "" if _solo_inventata(testo) else testo


# Una sola connessione per le trascrizioni, riusata frase dopo frase: aprirne una nuova ogni
# volta costava la stretta di mano col server a ogni frase detta. Legata al ciclo che la usa.
_CLIENT_TRASCRIZIONE: tuple[asyncio.AbstractEventLoop, httpx.AsyncClient] | None = None


def _client_trascrizione() -> httpx.AsyncClient:
    global _CLIENT_TRASCRIZIONE
    ciclo = asyncio.get_running_loop()
    attuale = _CLIENT_TRASCRIZIONE
    if attuale is None or attuale[0] is not ciclo or attuale[1].is_closed:
        attuale = (ciclo, httpx.AsyncClient(timeout=120))
        _CLIENT_TRASCRIZIONE = attuale
    return attuale[1]


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _durata_video(percorso: str) -> float:
    """Durata in secondi di un video o di un audio (file su disco o indirizzo)."""
    try:
        r = subprocess.run([_ffmpeg_exe(), "-hide_banner", "-i", percorso], capture_output=True, text=True,
                           encoding="utf-8", errors="ignore", timeout=60)
    except subprocess.TimeoutExpired as exc:
        raise AttachmentError("il video ha impiegato troppo tempo da analizzare.") from exc
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr or "")
    if not m:
        raise AttachmentError("non riesco a leggere questo video (formato non riconosciuto).")
    ore, minuti, secondi = m.groups()
    return int(ore) * 3600 + int(minuti) * 60 + float(secondi)


def durata(sorgente: str) -> float:
    return _durata_video(sorgente)


def tempo_leggibile(secondi: float) -> str:
    secondi = int(secondi)
    if secondi >= 3600:
        return f"{secondi // 3600}:{secondi % 3600 // 60:02d}:{secondi % 60:02d}"
    return f"{secondi // 60}:{secondi % 60:02d}"


def _quanti_fotogrammi(secondi: float) -> int:
    """Uno ogni 20 secondi circa: da 4 (video brevi) a 16 (video lunghi)."""
    return max(4, min(16, round(secondi / 20)))


def _fotogramma(sorgente: str, istante: float, uscita: str) -> bytes | None:
    try:
        subprocess.run(
            [_ffmpeg_exe(), "-hide_banner", "-ss", f"{istante:.2f}", "-i", sorgente,
             "-frames:v", "1", "-vf", "scale=512:-2", "-q:v", "5", "-y", uscita],
            capture_output=True, timeout=45, check=True,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    percorso = Path(uscita)
    return percorso.read_bytes() if percorso.exists() and percorso.stat().st_size else None


def _fogli_fotogrammi(fotogrammi: list[tuple[bytes, float]]) -> list[str]:
    """Fino a 4 fotogrammi passano uno per uno; di piu' si uniscono in fogli da 6 (3 per 2), ognuno col
    minuto in alto a sinistra: i modelli gratuiti accettano poche immagini per volta."""
    if len(fotogrammi) <= 4:
        return [image_to_data_url(b, "image/jpeg") for b, _ in fotogrammi]
    import io

    from PIL import Image, ImageDraw, ImageFont

    colonne, righe_max, cella = 3, 2, 512
    fogli = []
    carattere = ImageFont.load_default(size=30)
    for inizio in range(0, len(fotogrammi), colonne * righe_max):
        gruppo = fotogrammi[inizio:inizio + colonne * righe_max]
        immagini = []
        for dati, _ in gruppo:
            try:
                img = Image.open(io.BytesIO(dati)).convert("RGB")
                img.thumbnail((cella, cella))
                immagini.append(img)
            except Exception:  # noqa: BLE001
                immagini.append(Image.new("RGB", (cella, cella * 9 // 16), (30, 30, 30)))
        alto = max(i.height for i in immagini)
        righe = (len(gruppo) + colonne - 1) // colonne
        foglio = Image.new("RGB", (colonne * cella, righe * alto), (20, 20, 20))
        penna = ImageDraw.Draw(foglio)
        for i, (img, (_, istante)) in enumerate(zip(immagini, gruppo)):
            x, y = (i % colonne) * cella, (i // colonne) * alto
            foglio.paste(img, (x + (cella - img.width) // 2, y + (alto - img.height) // 2))
            etichetta = tempo_leggibile(istante)
            penna.rectangle([x + 6, y + 6, x + 18 + 18 * len(etichetta), y + 46], fill=(0, 0, 0))
            penna.text((x + 12, y + 8), etichetta, fill="white", font=carattere)
        uscita = io.BytesIO()
        foglio.save(uscita, "JPEG", quality=80)
        fogli.append(image_to_data_url(uscita.getvalue(), "image/jpeg"))
    return fogli


async def trascrivi_lungo(sorgente: str, secondi_massimi: int, cartella: str) -> tuple[str | None, str]:
    """Trascrive un audio, o l'audio di un video, anche di un'ora: ffmpeg lo riduce a pezzi da 10 minuti
    (voce, mono, leggeri) e Groq li trascrive uno dopo l'altro. Ritorna (testo o None, nota per Jack).
    Se il servizio e' al limite o ci vuole troppo, tiene quello che ha gia' trascritto e lo dice."""
    if not config.GROQ_API_KEY:
        return None, ""
    uscite = str(Path(cartella) / "pezzo%03d.mp3")
    tagliato = False
    try:
        await asyncio.to_thread(
            subprocess.run,
            [_ffmpeg_exe(), "-hide_banner", "-i", sorgente, "-t", str(int(secondi_massimi)), "-vn", "-ac", "1",
             "-ar", "16000", "-b:a", "32k", "-f", "segment", "-segment_time", str(SEGMENTO_AUDIO),
             "-reset_timestamps", "1", "-y", uscite],
            capture_output=True, timeout=60 + secondi_massimi / 6,
        )
    except subprocess.TimeoutExpired:
        tagliato = True  # il server e' lento: si usano i pezzi gia' pronti
    pezzi = [p for p in sorted(Path(cartella).glob("pezzo*.mp3")) if p.stat().st_size > 2000]
    if tagliato and pezzi:
        pezzi = pezzi[:-1]  # l'ultimo e' a meta'
    if not pezzi:
        return None, ""
    testi: list[str] = []
    nota = ""
    async with httpx.AsyncClient(timeout=180) as client:
        for i, pezzo in enumerate(pezzi):
            try:
                testo, _ = await _trascrivi_groq(client, pezzo.read_bytes(), pezzo.name, "auto")
            except (AttachmentError, httpx.HTTPError):
                nota = (f"Dell'audio ho trascritto solo i primi {i * SEGMENTO_AUDIO // 60} minuti: il servizio di "
                        "trascrizione adesso è al limite. Dillo all'utente: tra un po' può rimandarlo.")
                break
            if testo and not _solo_inventata(testo):
                testi.append(f"[{tempo_leggibile(i * SEGMENTO_AUDIO)}] {testo}" if len(pezzi) > 1 else testo)
    if tagliato and not nota:
        nota = (f"Dell'audio ho trascritto i primi {len(pezzi) * SEGMENTO_AUDIO // 60} minuti: il resto richiedeva "
                "troppo tempo al server.")
    return ("\n\n".join(testi) or None), nota


async def analizza_video(data, filename: str, secondi_massimi: int | None = None) -> dict:
    """Estrae fotogrammi (immagini, piu' numerosi se il video e' lungo) e trascrive l'audio (con Groq) di
    un video allegato, cosi' Jack ne vede davvero il contenuto. `data`: i byte del video oppure il
    percorso di un file o un indirizzo (i video grandi dell'archivio). Con `secondi_massimi` guarda solo
    l'inizio (il limite del piano). Ritorna {"frames", "trascrizione", "durata", "nota"}.
    Il lavoro pesante gira fuori dal giro principale: intanto il server risponde agli altri."""
    with tempfile.TemporaryDirectory() as tmp:
        if isinstance(data, (bytes, bytearray)):
            suffisso = Path(filename or "").suffix
            if not suffisso or len(suffisso) > 6:
                suffisso = ".mp4"
            sorgente = str(Path(tmp) / f"input{suffisso}")
            Path(sorgente).write_bytes(data)
        else:
            sorgente = str(data)

        totale = await asyncio.to_thread(_durata_video, sorgente)
        guardati = min(totale, secondi_massimi) if secondi_massimi else totale
        n = _quanti_fotogrammi(guardati)
        fotogrammi: list[tuple[bytes, float]] = []
        for i in range(n):
            istante = max(0.0, min(guardati * (i + 0.5) / n, max(totale - 0.1, 0.0)))
            dati = await asyncio.to_thread(_fotogramma, sorgente, istante, str(Path(tmp) / f"frame_{i}.jpg"))
            if dati:
                fotogrammi.append((dati, istante))
        if not fotogrammi:
            raise AttachmentError("non sono riuscito a estrarre nessun fotogramma da questo video.")
        frames = await asyncio.to_thread(_fogli_fotogrammi, fotogrammi)

        try:
            trascrizione, nota = await trascrivi_lungo(sorgente, int(guardati) + 1, tmp)
        except Exception:  # noqa: BLE001 - senza audio va bene lo stesso: si guardano i fotogrammi
            trascrizione, nota = None, ""
        if secondi_massimi and totale > secondi_massimi + 2:
            nota = (f"Il video dura {tempo_leggibile(totale)}: con il piano dell'utente guardi solo i primi "
                    f"{secondi_massimi // 60} minuti. Dillo. " + nota).strip()
        if len(fotogrammi) > 4:
            nota = (f"I fotogrammi ({len(fotogrammi)}) sono uniti in fogli, ognuno col minuto in alto a sinistra. "
                    + nota).strip()
        return {"frames": frames, "trascrizione": trascrizione, "durata": totale, "nota": nota}
