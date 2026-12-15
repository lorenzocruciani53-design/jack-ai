"""Voce di Jack: trascrizione di quello che dici e lettura delle risposte ad alta voce.

- Parlare: voci neurali gratuite (le stesse della lettura ad alta voce di Edge, libreria
  edge-tts, nessuna chiave). Mp3, una frase alla volta per partire subito.
- Ascoltare: Whisper gratuito su Groq (GROQ_API_KEY) o, in alternativa, su Cloudflare
  Workers AI (CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN).
"""
from __future__ import annotations

import base64
import re

import httpx

from . import attachments, config

# Voci tra cui scegliere: le italiane + alcune "multilingue" che parlano bene anche italiano.
VOCI = [
    {"id": "it-IT-IsabellaNeural", "nome": "Miele", "descr": "Femminile, calda e avvolgente"},
    {"id": "it-IT-ElsaNeural", "nome": "Brezza", "descr": "Femminile, leggera e tranquilla"},
    {"id": "en-US-AvaMultilingualNeural", "nome": "Velluto", "descr": "Femminile, morbida (leggero accento)"},
    {"id": "en-US-EmmaMultilingualNeural", "nome": "Scintilla", "descr": "Femminile, allegra (leggero accento)"},
    {"id": "pt-BR-ThalitaMultilingualNeural", "nome": "Cometa", "descr": "Femminile, vivace (leggero accento)"},
    {"id": "it-IT-DiegoNeural", "nome": "Bussola", "descr": "Maschile, chiara e decisa"},
    {"id": "it-IT-GiuseppeMultilingualNeural", "nome": "Vulcano", "descr": "Maschile, piena di energia"},
    {"id": "en-US-AndrewMultilingualNeural", "nome": "Marea", "descr": "Maschile, rilassata (leggero accento)"},
    {"id": "en-US-BrianMultilingualNeural", "nome": "Falò", "descr": "Maschile, amichevole (leggero accento)"},
    {"id": "en-AU-WilliamMultilingualNeural", "nome": "Tuono", "descr": "Maschile, profonda (leggero accento)"},
]
VOCI_VALIDE = {v["id"] for v in VOCI}
VOCE_PREDEFINITA = "it-IT-IsabellaNeural"
VELOCITA = {"lenta": "-12%", "normale": "+0%", "veloce": "+15%"}


class VoceError(Exception):
    pass


def testo_parlabile(testo: str) -> str:
    """Toglie dal testo quello che non ha senso leggere: codice, link, markdown, media."""
    t = re.sub(r"```.*?```", " (ti ho scritto del codice in chat) ", testo or "", flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[*_#>`|~]+", " ", t)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)
    return re.sub(r"\s+", " ", t).strip()[:4000]


async def parla(testo: str, voce: str = VOCE_PREDEFINITA, velocita: str = "normale") -> bytes:
    import edge_tts

    pulito = testo_parlabile(testo)
    if not pulito:
        raise VoceError("Niente da leggere.")
    if voce not in VOCI_VALIDE:
        voce = VOCE_PREDEFINITA
    dati = bytearray()
    try:
        async for pezzo in edge_tts.Communicate(pulito, voce, rate=VELOCITA.get(velocita, "+0%")).stream():
            if pezzo["type"] == "audio":
                dati.extend(pezzo["data"])
    except Exception as exc:  # rete o servizio non raggiungibile
        raise VoceError("La voce non è disponibile in questo momento: riprova tra poco.") from exc
    if not dati:
        raise VoceError("La voce non ha prodotto audio: riprova.")
    return bytes(dati)


async def trascrivi(dati: bytes, nome_file: str = "voce.webm", lingua: str = "it") -> str:
    if config.GROQ_API_KEY:
        try:
            return await attachments.transcribe_audio(dati, nome_file, lingua)
        except attachments.AttachmentError:
            if not (config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN):
                raise
    if config.CLOUDFLARE_ACCOUNT_ID and config.CLOUDFLARE_API_TOKEN:
        url = (f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}"
               "/ai/run/@cf/openai/whisper-large-v3-turbo")
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(url, json={"audio": base64.b64encode(dati).decode(), "language": lingua},
                                  headers={"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"})
        if r.status_code >= 400:
            raise VoceError(f"Trascrizione non riuscita ({r.status_code}).")
        return ((r.json().get("result") or {}).get("text") or "").strip()
    raise VoceError(
        "Per capire la tua voce serve una chiave gratuita di Groq (console.groq.com) "
        "nelle impostazioni del server, come GROQ_API_KEY."
    )
