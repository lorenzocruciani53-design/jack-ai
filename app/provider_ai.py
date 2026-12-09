"""Più servizi AI gratuiti oltre a OpenRouter (Groq, NVIDIA NIM, Google Gemini, Cloudflare
Workers AI), usati in 2 modi:
1) come RISERVA automatica quando OpenRouter esaurisce il limite giornaliero gratuito
   (vedi ai_router._chiama_con_riserve) - cosi' Jack continua a rispondere invece di
   fermarsi, usando la quota gratuita di un altro servizio;
2) per il "consiglio di modelli" (vedi ai_router.consiglio_di_modelli): su una domanda
   complessa, più modelli di servizi diversi rispondono alla stessa domanda in parallelo,
   e uno forte sintetizza il meglio di tutti in una risposta finale.

Tutti e 4 sono compatibili con il formato "OpenAI" delle chiamate (stesso schema richiesta/
risposta di OpenRouter), quindi li chiamiamo tutti con lo stesso codice, cambiando solo
indirizzo/chiave/intestazioni. Nessuno di questi richiede una carta di credito; sono tutti
opzionali - quelli senza una chiave impostata vengono saltati in automatico.

I modelli disponibili su ciascun servizio cambiano nel tempo (compaiono/spariscono), quindi
NON li scriviamo fissi nel codice: li chiediamo al servizio stesso (endpoint /models) e li
teniamo in cache per un'ora, cosi' restano sempre aggiornati da soli."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

import httpx

from . import config

DURATA_CACHE_MODELLI = 3600  # secondi


@dataclass
class Provider:
    id: str
    nome: str
    base_url: str  # senza /chat/completions o /models finali
    chiave: Callable[[], str]
    intestazioni_extra: Callable[[], dict] = field(default_factory=lambda: (lambda: {}))
    # Filtro sui modelli elencati da /models: alcuni servizi elencano anche modelli di
    # trascrizione/embedding/immagini che non sanno fare una chat normale.
    accetta_modello: Callable[[str], bool] = field(default_factory=lambda: (lambda m: True))


def _parole_da_escludere(m: str) -> bool:
    m = m.lower()
    return any(p in m for p in ("whisper", "embed", "rerank", "tts", "guard", "moderation", "image", "vision-only"))


PROVIDERS: list[Provider] = [
    Provider(
        id="openrouter", nome="OpenRouter",
        base_url="https://openrouter.ai/api/v1",
        chiave=lambda: config.OPENROUTER_API_KEY,
        intestazioni_extra=lambda: {"HTTP-Referer": config.SITE_URL, "X-Title": config.SITE_NAME},
        accetta_modello=lambda m: m.endswith(":free") and not _parole_da_escludere(m),
    ),
    Provider(
        id="groq", nome="Groq",
        base_url="https://api.groq.com/openai/v1",
        chiave=lambda: config.GROQ_API_KEY,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
    Provider(
        id="nvidia_nim", nome="NVIDIA NIM",
        base_url="https://integrate.api.nvidia.com/v1",
        chiave=lambda: config.NVIDIA_NIM_API_KEY,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
    Provider(
        id="gemini", nome="Google Gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        chiave=lambda: config.GOOGLE_API_KEY,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
    Provider(
        id="cloudflare", nome="Cloudflare Workers AI",
        base_url=(
            f"https://api.cloudflare.com/client/v4/accounts/{config.CLOUDFLARE_ACCOUNT_ID}/ai/v1"
        ),
        chiave=lambda: config.CLOUDFLARE_API_TOKEN,
        accetta_modello=lambda m: not _parole_da_escludere(m),
    ),
]


def provider_configurati() -> list[Provider]:
    return [p for p in PROVIDERS if p.chiave()]


_cache_modelli: dict[str, tuple[float, list[str]]] = {}


async def modelli_disponibili(provider: Provider) -> list[str]:
    """Elenco di modelli di CHAT (non trascrizione/embedding/ecc.) che il provider offre
    ora, chiesto davvero al servizio (non una lista scritta a mano) e tenuto in cache."""
    if not provider.chiave():
        return []
    attuale = _cache_modelli.get(provider.id)
    if attuale and time.monotonic() - attuale[0] < DURATA_CACHE_MODELLI:
        return attuale[1]
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(f"{provider.base_url}/models", headers=headers)
        if r.status_code >= 400:
            return attuale[1] if attuale else []
        dati = r.json()
        nomi = [m["id"] for m in dati.get("data", []) if isinstance(m, dict) and m.get("id")]
    except (httpx.RequestError, ValueError, KeyError, TypeError):
        return attuale[1] if attuale else []
    nomi = [n for n in nomi if provider.accetta_modello(n)]
    _cache_modelli[provider.id] = (time.monotonic(), nomi)
    return nomi


async def chiama(provider: Provider, messages: list[dict], model: str, tools: list[dict] | None,
                  timeout: int = 120) -> dict:
    """Chiamata diretta a un provider (formato OpenAI). Solleva httpx.HTTPStatusError o
    httpx.RequestError in caso di problema: chi chiama decide come reagire (qui restiamo
    generici, senza i messaggi italiani di errore pensati per OpenRouter in ai_router.py)."""
    payload: dict = {"model": model, "messages": messages}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.post(f"{provider.base_url}/chat/completions", json=payload, headers=headers)
    r.raise_for_status()
    return r.json()


def testo_risposta(risultato: dict) -> str:
    try:
        return risultato["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError):
        return ""
