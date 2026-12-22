"""Jack ascolta i suoni, non solo le parole: il rumore di un motore o di un elettrodomestico, un animale,
uno strumento. Whisper trascrive solo il parlato; qui l'audio va a Gemini, che lo sente davvero, e ne
torna una descrizione da tecnico (con le cause probabili, se si chiede cosa non va). Quella descrizione
entra nella risposta di Jack come le trascrizioni: decide lui come usarla.

Gratis (quota gratuita di Gemini) e solo quando serve: audio senza parole, oppure una domanda sui suoni."""
from __future__ import annotations

import asyncio
import base64
import logging
import re
import subprocess
import tempfile
from pathlib import Path

import httpx

from . import config

log = logging.getLogger(__name__)

MODELLO = "gemini-flash-latest"
URL = "https://generativelanguage.googleapis.com/v1beta/models/{modello}:generateContent"
SECONDI = 30          # ascolta al massimo mezzo minuto: per un rumore basta e avanza
PESO_MASSIMO = 2_500_000
TRASPORTO: httpx.AsyncBaseTransport | None = None  # le prove ci mettono un server finto

# Domande in cui conta il suono (non le parole): rumori, guasti, animali, musica.
_SUONO = re.compile(
    r"rumor|suon|verso\b|versi\b|cigol|fischi|sibil|ronz|ticchett|tic.?tac|scricchiol|battit|batte\b|vibra|"
    r"motore|marmitt|frizion|cinghia|cuscinett|freni|freno\b|lavatric|lavastovigl|frigo|caldaia|compressor|ventol|"
    r"cosa si sente|che si sente|senti\b|ascolta|che uccello|che animale|che strumento|accordat|stonat|"
    r"che canzone|che nota|tosse|russ|guast|rott[oa]\b|cosa ha\b|cos'ha\b",
    re.I,
)


def attivo() -> bool:
    return bool(config.GOOGLE_API_KEY)


def serve_ascoltare(domanda: str, trascrizione: str | None = None, secondi: float = 0) -> bool:
    """Vale la pena ascoltare i suoni? Se la domanda parla di suoni o, per un audio (trascrizione data), se
    dentro quasi non si parla: nessuna parola, o poche per tanto audio (il rumore di una lavatrice con un «grazie»
    inventato sopra). Un vocale breve con parole («Ok grazie, a dopo») no: prima partiva un ascolto in piu' per ogni
    vocale corto. Per i video conta solo la domanda."""
    if not attivo():
        return False
    if _SUONO.search(domanda or ""):
        return True
    if trascrizione is None:
        return False
    parole = len(trascrizione.split())
    if not parole:
        return True
    if secondi >= 5:
        return parole / secondi < 0.5
    return parole < 3


def _in_mp3(sorgente: bytes | str, cartella: str) -> bytes:
    """Solo l'audio, mono, i primi SECONDI secondi: piccolo e in un formato che Gemini legge."""
    from .attachments import _ffmpeg_exe

    ingresso = sorgente
    if isinstance(sorgente, (bytes, bytearray)):
        ingresso = str(Path(cartella) / "ingresso")
        Path(ingresso).write_bytes(bytes(sorgente))
    uscita = str(Path(cartella) / "suono.mp3")
    subprocess.run(
        [_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-i", ingresso, "-vn", "-ac", "1", "-ar", "22050",
         "-t", str(SECONDI), "-b:a", "64k", "-y", uscita],
        capture_output=True, timeout=60, check=True,
    )
    return Path(uscita).read_bytes()


def _istruzioni(domanda: str) -> str:
    return (
        "Ascolta questo audio come un tecnico esperto. Descrivi in italiano SOLO i suoni (non trascrivere le parole): "
        "che tipo di suono è, se è regolare o a colpi, se è acuto o grave, se cambia (per esempio con i giri del motore "
        "o con la velocità), quando compare e quanto è forte rispetto al resto. "
        "Se la domanda riguarda un guasto: elenca da 2 a 4 cause probabili, dalla più probabile, ognuna con quanto sei "
        "sicuro (alta, media, bassa) e come verificarla. Se l'audio non basta per capirlo, dillo e spiega cosa registrare. "
        "Se si tratta di un animale, uno strumento o una canzone, di' cosa ti sembra e quanto sei sicuro. "
        "Sii concreto e breve (massimo 12 righe), niente premesse.\n\n"
        f"Domanda dell'utente: {domanda.strip()[:600] or '(nessuna: descrivi cosa si sente)'}"
    )


async def descrivi(sorgente: bytes | str, domanda: str = "") -> str:
    """Cosa si sente nell'audio (o nell'audio di un video). Stringa vuota se non si riesce."""
    if not attivo():
        return ""
    try:
        with tempfile.TemporaryDirectory() as cartella:
            audio = await asyncio.to_thread(_in_mp3, sorgente, cartella)
    except (subprocess.SubprocessError, OSError) as exc:
        log.info("Suoni: audio non convertito: %s", exc)
        return ""
    if not audio or len(audio) > PESO_MASSIMO:
        return ""
    corpo = {
        "contents": [{"parts": [
            {"text": _istruzioni(domanda)},
            {"inline_data": {"mime_type": "audio/mp3", "data": base64.b64encode(audio).decode()}},
        ]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 700},
    }
    try:
        async with httpx.AsyncClient(timeout=45, transport=TRASPORTO) as client:
            r = await client.post(URL.format(modello=MODELLO), json=corpo,
                                  headers={"x-goog-api-key": config.GOOGLE_API_KEY})
        if r.status_code != 200:
            log.warning("Suoni: Gemini ha risposto %s", r.status_code)
            return ""
        parti = (r.json().get("candidates") or [{}])[0].get("content", {}).get("parts") or []
        testo = "".join(p.get("text", "") for p in parti).strip()
    except (httpx.HTTPError, ValueError, IndexError, AttributeError) as exc:
        log.warning("Suoni: ascolto non riuscito: %s", exc)
        return ""
    return testo[:2500]


def per_jack(nome: str, descrizione: str) -> str:
    """Il blocco che Jack legge insieme al messaggio."""
    return (f"(Hai ASCOLTATO i suoni di «{nome}» (non solo le parole). Ecco cosa si sente:\n{descrizione}\n"
            "Rispondi usando questo ascolto. Se è una diagnosi, presentala come probabile, non certa; se c'entra la "
            "sicurezza (freni, sterzo, gas, elettricità) consiglia di farla controllare prima di usare la cosa.)")
