"""Più servizi AI gratuiti oltre a OpenRouter (Groq, NVIDIA NIM, Google Gemini, Cloudflare
Workers AI), usati in 2 modi:
1) come RISERVA automatica quando OpenRouter esaurisce il limite giornaliero gratuito
   (vedi ai_router._chiama_con_riserve) - cosi' Jack continua a rispondere invece di
   fermarsi, usando la quota gratuita di un altro servizio;
2) per un secondo parere sulle domande difficili (vedi ai_router._soluzione_indipendente e
   _secondo_parere): un modello di un'altra famiglia risolve per conto suo o rilegge la bozza.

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
    return any(p in m for p in (
        "whisper", "embed", "rerank", "tts", "guard", "moderation", "image", "vision-only",
        "safety", "-pii", "detector", "translate", "calibration", "clip", "starcoder",
        "orpheus",  # modello vocale (audio), non chat testuale
        "cosmos-reason",  # endpoint diverso da quello universale di chat, da' 404 su /v1/chat/completions
        "lyria",  # modello Google di generazione musicale, non chat testuale
        "allam",  # testato il 9/12/2026 su Groq: risponde sempre 400 Bad Request su chat normale
    ))


# Capacita' possibili di un modello, dedotte dal nome (euristica gratuita: nessuna chiamata
# in più, nessun test reale). Serve per scegliere il modello giusto per il tipo di richiesta
# (es. un modello "codice" per una domanda di programmazione) tra quelli che un provider offre
# in un dato momento, invece di prenderne uno qualsiasi. Un modello può avere più capacità.
CAPACITA_VISIONE = "visione"
CAPACITA_CODICE = "codice"
CAPACITA_RAGIONAMENTO = "ragionamento"  # modelli grandi/da ragionamento: meglio per sintesi e domande difficili
CAPACITA_VELOCE = "veloce"  # modelli piccoli: risposta rapida, adatti a chat semplice
CAPACITA_GENERICO = "generico"  # nessuna specializzazione individuata: va bene per conversazione normale

_INDIZI_CAPACITA = {
    CAPACITA_VISIONE: (
        "vl", "vision", "-v-", "multimodal", "omni",
        # modelli che vedono le immagini anche se il nome non lo dice
        "llama-4", "scout", "maverick", "gemma-3", "gemma3", "pixtral", "llava", "gemini-",
        "gpt-4o", "mistral-small-3.1", "mistral-small-3.2", "kimi-vl", "phi-4-multimodal",
    ),
    CAPACITA_CODICE: ("coder", "-code", "code-", "codestral", "devstral"),
    CAPACITA_RAGIONAMENTO: (
        "think", "reasoner", "reasoning", "r1", "qwq", "o1", "o3", "ultra", "large", "max",
        "70b", "72b", "90b", "405b", "235b", "120b", "instruct-2",
    ),
    CAPACITA_VELOCE: (
        "mini", "small", "nano", "lite", "flash", "fast", "1b", "2b", "3b", "4b", "7b", "8b", "9b",
    ),
}


def capacita_modello(nome: str) -> set[str]:
    """Tagga un modello con le capacità plausibili dedotte dal nome. Un modello di
    ragionamento molto grande può anche essere lento: qui "veloce" e "ragionamento" sono
    etichette su assi diversi (specializzazione vs dimensione), non si escludono a vicenda."""
    m = nome.lower()
    tag = {c for c, indizi in _INDIZI_CAPACITA.items() if any(i in m for i in indizi)}
    if not tag:
        tag.add(CAPACITA_GENERICO)
    return tag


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


async def _elenco_grezzo(provider: Provider) -> list[str]:
    """Chiede al servizio l'elenco modelli. Cloudflare Workers AI non ha un endpoint
    /models in stile OpenAI: usa un endpoint suo (ai/models/search) con una forma diversa,
    e segnala nelle "properties" quali modelli richiedono il piano Workers a pagamento
    (quelli li scartiamo, qui vogliamo solo quelli davvero gratuiti)."""
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    if provider.id == "cloudflare":
        url = f"{provider.base_url.rsplit('/ai/', 1)[0]}/ai/models/search"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url, headers=headers, params={"task": "Text Generation", "per_page": 50})
        if r.status_code >= 400:
            return []
        dati = r.json()
        nomi = []
        for m in dati.get("result", []):
            if not isinstance(m, dict) or not m.get("name"):
                continue
            proprieta = {p.get("property_id"): p.get("value") for p in m.get("properties", []) if isinstance(p, dict)}
            if str(proprieta.get("require_workers_paid", "")).lower() == "true":
                continue  # richiede il piano a pagamento: non è gratis, saltalo
            nomi.append(m["name"])
        return nomi
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{provider.base_url}/models", headers=headers)
    if r.status_code >= 400:
        return []
    dati = r.json()
    return [m["id"] for m in dati.get("data", []) if isinstance(m, dict) and m.get("id")]


async def modelli_disponibili(provider: Provider) -> list[str]:
    """Elenco di modelli di CHAT (non trascrizione/embedding/ecc.) che il provider offre
    ora, chiesto davvero al servizio (non una lista scritta a mano) e tenuto in cache."""
    if not provider.chiave():
        return []
    attuale = _cache_modelli.get(provider.id)
    if attuale and time.monotonic() - attuale[0] < DURATA_CACHE_MODELLI:
        return attuale[1]
    try:
        nomi = await _elenco_grezzo(provider)
    except (httpx.RequestError, ValueError, KeyError, TypeError):
        return attuale[1] if attuale else []
    nomi = [n for n in nomi if provider.accetta_modello(n)]
    if provider.id == "nvidia_nim":
        # Su NVIDIA NIM i modelli di publisher terzi (Z.ai, Mistral, Moonshot, ecc.) sono
        # verificati nel catalogo ma nei test sono risultati inaffidabili sull'endpoint
        # universale di chat (404, 503, o cosi' lenti/sovraccarichi da andare in timeout:
        # sono spesso modelli enormi, es. 320B-1T parametri). Solo i modelli pubblicati da
        # NVIDIA stessa (nvidia/...) sono risultati rapidi e affidabili nei test: usiamo
        # solo quelli, anche se significa rinunciare a varietà su questo provider.
        nomi = [n for n in nomi if n.startswith("nvidia/")]
    _cache_modelli[provider.id] = (time.monotonic(), nomi)
    return nomi


# I campi in piu' che un modello aggiunge alla sua risposta (annotations, reasoning...) fanno
# rifiutare il messaggio quando lo si rimanda, e dopo uno strumento si finiva sui servizi lenti.
_CAMPI_MESSAGGIO = ("role", "content", "tool_calls", "tool_call_id", "name")


def _pulito(messaggio: dict) -> dict:
    return {k: v for k, v in messaggio.items() if k in _CAMPI_MESSAGGIO}


pulito = _pulito  # anche per chi chiama i servizi da se' (il gemello NVIDIA in ai_router)


async def chiama(provider: Provider, messages: list[dict], model: str, tools: list[dict] | None,
                  timeout: int = 120, extra: dict | None = None) -> dict:
    """Chiamata diretta a un provider (formato OpenAI). Solleva httpx.HTTPStatusError o
    httpx.RequestError in caso di problema: chi chiama decide come reagire (qui restiamo
    generici, senza i messaggi italiani di errore pensati per OpenRouter in ai_router.py)."""
    payload: dict = {"model": model, "messages": [_pulito(m) for m in messages]}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    if extra:
        payload.update(extra)  # es. reasoning_effort per i modelli che pensano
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
