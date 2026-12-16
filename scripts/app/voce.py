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

# Voci tra cui scegliere, con nomi che dicono come suonano. Le gratuite di Microsoft in
# italiano vero sono due (Elsa e Giuseppe ormai escono uguali a Isabella e Diego, Andrew
# spesso non risponde): le altre sono "multilingue", con un leggero accento in italiano
# ma brave nelle altre lingue.
VOCI = [
    {"id": "it-IT-IsabellaNeural", "nome": "Italiana femminile", "descr": "Calda e naturale. La più adatta all'italiano.", "genere": "f"},
    {"id": "it-IT-DiegoNeural", "nome": "Italiana maschile", "descr": "Chiara e cordiale.", "genere": "m"},
    {"id": "en-US-AvaMultilingualNeural", "nome": "Internazionale femminile", "descr": "Espressiva, perfetta anche in inglese. In italiano ha un leggero accento.", "genere": "f"},
    {"id": "en-US-EmmaMultilingualNeural", "nome": "Internazionale allegra", "descr": "Femminile e solare. In italiano ha un leggero accento.", "genere": "f"},
    {"id": "en-US-BrianMultilingualNeural", "nome": "Internazionale maschile", "descr": "Rilassata e amichevole. In italiano ha un leggero accento.", "genere": "m"},
    {"id": "en-AU-WilliamMultilingualNeural", "nome": "Internazionale profonda", "descr": "Maschile e calma. In italiano ha un leggero accento.", "genere": "m"},
]
VOCI_VALIDE = {v["id"] for v in VOCI}
VOCE_PREDEFINITA = "it-IT-IsabellaNeural"
# Voci tolte: chi le aveva scelte sente la piu' simile.
VOCI_SOSTITUITE = {
    "it-IT-ElsaNeural": "it-IT-IsabellaNeural",
    "it-IT-GiuseppeMultilingualNeural": "it-IT-DiegoNeural",
    "en-US-AndrewMultilingualNeural": "en-US-BrianMultilingualNeural",
    "pt-BR-ThalitaMultilingualNeural": "en-US-EmmaMultilingualNeural",
}
# Se la risposta non e' in italiano, una voce italiana la leggerebbe male: si passa a una
# multilingue dello stesso genere.
_MULTILINGUE = {"f": "en-US-AvaMultilingualNeural", "m": "en-US-BrianMultilingualNeural"}
# Ritmo naturale, come una persona che parla con calma: niente piu' scelta della velocita'.
RITMO = "+0%"


def voce_valida(voce: str | None) -> str:
    voce = VOCI_SOSTITUITE.get(voce or "", voce or "")
    return voce if voce in VOCI_VALIDE else VOCE_PREDEFINITA


_PAROLE = {
    "it": {"il", "che", "di", "non", "sono", "per", "una", "della", "anche", "questo", "come", "però", "ciao", "grazie"},
    "en": {"the", "and", "you", "is", "are", "to", "of", "it", "that", "with", "this", "what", "have", "for", "your"},
    "es": {"el", "los", "las", "que", "es", "por", "pero", "muy", "también", "está", "gracias", "hola", "una", "del"},
    "fr": {"le", "les", "est", "et", "vous", "pour", "pas", "avec", "dans", "une", "des", "merci", "bonjour", "je"},
    "de": {"der", "die", "das", "und", "ist", "nicht", "sie", "ich", "mit", "ein", "eine", "auch", "danke", "hallo"},
    "pt": {"os", "não", "você", "está", "obrigado", "olá", "muito", "também", "uma", "para", "com", "isso"},
}


def lingua_del_testo(testo: str) -> str:
    """Indovina la lingua di una frase contando le parole piu' comuni (basta per scegliere la voce)."""
    parole = re.findall(r"[a-zà-öø-ÿ]+", testo.lower())
    if len(parole) < 3:
        return "it"
    punti = {l: sum(p in insieme for p in parole) for l, insieme in _PAROLE.items()}
    migliore = max(punti, key=punti.get)
    return migliore if punti[migliore] > punti["it"] and punti[migliore] >= 2 else "it"


def voce_per(testo: str, voce: str) -> str:
    voce = voce_valida(voce)
    if voce.startswith("it-IT-") and lingua_del_testo(testo) != "it":
        genere = next((v["genere"] for v in VOCI if v["id"] == voce), "f")
        return _MULTILINGUE[genere]
    return voce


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
    """velocita' e' ignorata (resta per chi la manda ancora): il ritmo e' sempre quello naturale."""
    import edge_tts

    pulito = testo_parlabile(testo)
    if not pulito:
        raise VoceError("Niente da leggere.")
    voce = voce_per(pulito, voce)
    dati = bytearray()
    try:
        async for pezzo in edge_tts.Communicate(pulito, voce, rate=RITMO).stream():
            if pezzo["type"] == "audio":
                dati.extend(pezzo["data"])
    except Exception as exc:  # rete o servizio non raggiungibile
        raise VoceError("La voce non è disponibile in questo momento: riprova tra poco.") from exc
    if not dati:
        raise VoceError("La voce non ha prodotto audio: riprova.")
    return bytes(dati)


async def trascrivi(dati: bytes, nome_file: str = "voce.webm", lingua: str = "auto") -> str:
    """lingua "auto": la capisce da sola (con l'italiano favorito sulle frasi corte)."""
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
            corpo = {"audio": base64.b64encode(dati).decode()}
            if lingua != "auto":
                corpo["language"] = lingua
            r = await client.post(url, json=corpo,
                                  headers={"Authorization": f"Bearer {config.CLOUDFLARE_API_TOKEN}"})
        if r.status_code >= 400:
            raise VoceError(f"Trascrizione non riuscita ({r.status_code}).")
        return ((r.json().get("result") or {}).get("text") or "").strip()
    raise VoceError(
        "Per capire la tua voce serve una chiave gratuita di Groq (console.groq.com) "
        "nelle impostazioni del server, come GROQ_API_KEY."
    )
