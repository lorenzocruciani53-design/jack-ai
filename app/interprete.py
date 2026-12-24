"""Interprete a tavola: due persone, due lingue, il telefono in mezzo. Chi parla tocca il suo lato, Jack
traduce e lo dice ad alta voce nella lingua dell'altro, con una voce madrelingua.

La traduzione usa i servizi gratuiti più capienti (prima Cloudflare, poi Groq e Gemini) e NON consuma i
messaggi del piano: le frasi sono corte e tante. Per non svuotare le quote c'è un tetto al giorno per account."""
from __future__ import annotations

import re
import time

import httpx

from . import provider_ai, quote_ai

# codice: (nome in italiano, nome nella sua lingua, voce di Edge madrelingua, lingua per il riconoscimento)
LINGUE: dict[str, tuple[str, str, str, str]] = {
    "it": ("Italiano", "Italiano", "it-IT-IsabellaNeural", "it-IT"),
    "en": ("Inglese", "English", "en-US-AvaNeural", "en-US"),
    "es": ("Spagnolo", "Español", "es-ES-ElviraNeural", "es-ES"),
    "fr": ("Francese", "Français", "fr-FR-DeniseNeural", "fr-FR"),
    "de": ("Tedesco", "Deutsch", "de-DE-KatjaNeural", "de-DE"),
    "pt": ("Portoghese", "Português", "pt-PT-RaquelNeural", "pt-PT"),
    "ro": ("Rumeno", "Română", "ro-RO-AlinaNeural", "ro-RO"),
    "sq": ("Albanese", "Shqip", "sq-AL-AnilaNeural", "sq-AL"),
    "pl": ("Polacco", "Polski", "pl-PL-ZofiaNeural", "pl-PL"),
    "uk": ("Ucraino", "Українська", "uk-UA-PolinaNeural", "uk-UA"),
    "ru": ("Russo", "Русский", "ru-RU-SvetlanaNeural", "ru-RU"),
    "nl": ("Olandese", "Nederlands", "nl-NL-ColetteNeural", "nl-NL"),
    "tr": ("Turco", "Türkçe", "tr-TR-EmelNeural", "tr-TR"),
    "ar": ("Arabo", "العربية", "ar-EG-SalmaNeural", "ar-EG"),
    "zh": ("Cinese", "中文", "zh-CN-XiaoxiaoNeural", "zh-CN"),
    "ja": ("Giapponese", "日本語", "ja-JP-NanamiNeural", "ja-JP"),
    "hi": ("Hindi", "हिन्दी", "hi-IN-SwaraNeural", "hi-IN"),
    "bn": ("Bengalese", "বাংলা", "bn-BD-NabanitaNeural", "bn-BD"),
}
MASSIMO_TESTO = 600
TETTO_GIORNO = 400
# Dal più capiente (Cloudflare: migliaia al giorno) al meno: le prove non devono svuotare le quote vere.
ORDINE = [("cloudflare", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"), ("groq", "openai/gpt-oss-120b"),
          ("gemini", "models/gemini-flash-latest")]

_usati: dict[str, tuple[str, int]] = {}  # utente -> (giorno, frasi tradotte)


class ErroreInterprete(Exception):
    pass


def elenco() -> list[dict]:
    return [{"id": c, "nome": v[0], "nativo": v[1], "riconosci": v[3]} for c, v in LINGUE.items()]


def conta(utente: str) -> bool:
    """Una frase in più per oggi; False se il tetto del giorno è raggiunto."""
    oggi = time.strftime("%Y-%m-%d")
    giorno, n = _usati.get(utente, (oggi, 0))
    if giorno != oggi:
        n = 0
    if n >= TETTO_GIORNO:
        return False
    _usati[utente] = (oggi, n + 1)
    return True


def _istruzioni(da: str, a: str) -> str:
    return (f"Sei un interprete professionista a un tavolo. Traduci il messaggio dell'utente da {LINGUE[da][0]} "
            f"a {LINGUE[a][0]} ({LINGUE[a][1]}), in modo naturale e parlato, come lo direbbe una persona del posto. "
            "Mantieni il tono (cortese, scherzoso, urgente) e i nomi propri. Non rispondere alla frase, non "
            "aggiungere spiegazioni o virgolette: scrivi SOLO la traduzione.")


def _pulisci(testo: str) -> str:
    t = re.sub(r"<think>.*?</think>", "", testo or "", flags=re.S).strip()
    t = re.sub(r"^(traduzione|translation)\s*:\s*", "", t, flags=re.I)
    return t.strip().strip('"«»“”').strip()


async def traduci(testo: str, da: str, a: str) -> str:
    testo = (testo or "").strip()[:MASSIMO_TESTO]
    if da not in LINGUE or a not in LINGUE:
        raise ErroreInterprete("Lingua non disponibile.")
    if not testo:
        raise ErroreInterprete("Non ho sentito niente da tradurre.")
    if da == a:
        return testo
    messaggi = [{"role": "system", "content": _istruzioni(da, a)}, {"role": "user", "content": testo}]
    configurati = {p.id: p for p in provider_ai.provider_configurati()}
    for pid, modello in ORDINE:
        provider = configurati.get(pid)
        if not provider or not quote_ai.disponibile(pid, modello):
            continue
        try:
            risultato = await provider_ai.chiama(provider, messaggi, modello, None, timeout=20,
                                                 extra={"max_tokens": 400, "temperature": 0.2})
        except (httpx.HTTPError, ValueError):
            continue
        tradotto = _pulisci(provider_ai.testo_risposta(risultato))
        if tradotto:
            return tradotto[:MASSIMO_TESTO * 3]
    raise ErroreInterprete("La traduzione non è disponibile in questo momento: riprova tra poco.")


async def parla(testo: str, lingua: str) -> bytes:
    """La traduzione detta da una voce madrelingua (Edge, gratis)."""
    import edge_tts

    if lingua not in LINGUE or not (testo or "").strip():
        raise ErroreInterprete("Niente da dire.")
    dati = bytearray()
    try:
        async for pezzo in edge_tts.Communicate(testo.strip()[:MASSIMO_TESTO * 3], LINGUE[lingua][2]).stream():
            if pezzo["type"] == "audio":
                dati.extend(pezzo["data"])
    except Exception as exc:  # rete o servizio della voce non raggiungibili
        raise ErroreInterprete("La voce non è disponibile in questo momento.") from exc
    if not dati:
        raise ErroreInterprete("La voce non ha prodotto audio.")
    return bytes(dati)
