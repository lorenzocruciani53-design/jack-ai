"""Instrada le richieste di chat verso modelli gratuiti su OpenRouter.

OpenRouter dà accesso con una sola API key a molti modelli diversi (Llama,
Mistral, Qwen, DeepSeek, Gemini, ...). I modelli con suffisso ':free' non
costano nulla, ma hanno limiti di richieste al minuto/giorno: con 2 soli
utenti sono ampiamente sufficienti.
"""
from __future__ import annotations

import httpx

from . import config

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Alcuni modelli gratuiti noti su OpenRouter. L'elenco dei modelli ':free'
# disponibili cambia nel tempo: la lista aggiornata è su
# https://openrouter.ai/models?max_price=0
AVAILABLE_MODELS = [
    {"id": "meta-llama/llama-3.3-70b-instruct:free", "label": "Llama 3.3 70B (generico, consigliato)"},
    {"id": "deepseek/deepseek-chat-v3.1:free", "label": "DeepSeek V3 (ottimo su codice)"},
    {"id": "qwen/qwen-2.5-72b-instruct:free", "label": "Qwen 2.5 72B (multilingua)"},
    {"id": "mistralai/mistral-small-3.1-24b-instruct:free", "label": "Mistral Small (veloce)"},
]

SYSTEM_PROMPT = """Ti chiami Jack. Sei un assistente AI generico: rispondi a domande,
scrivi e spieghi codice, fai calcoli, riassumi testi, aiuti con la finanza e con la
creazione di siti web, e puoi ricevere risultati di una ricerca web se forniti nel
contesto. Rispondi in italiano a meno che l'utente scriva in un'altra lingua.
Sii diretto e pratico. Se ti viene chiesto di accedere a dispositivi, account o reti
senza il permesso del proprietario, o di aiutare ad attaccare sistemi altrui, rifiuta
e spiega perché; puoi invece aiutare con sicurezza informatica difensiva o didattica
su sistemi di cui l'utente ha il controllo."""


class AIRouterError(Exception):
    pass


async def chat_completion(messages: list[dict], model: str | None = None) -> str:
    if not config.OPENROUTER_API_KEY:
        raise AIRouterError(
            "OPENROUTER_API_KEY non impostata: registrati gratis su openrouter.ai, "
            "crea una API key e mettila nelle variabili d'ambiente."
        )
    chosen_model = model or config.DEFAULT_MODEL
    payload = {
        "model": chosen_model,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
    }
    headers = {
        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
        "HTTP-Referer": config.SITE_URL,
        "X-Title": config.SITE_NAME,
    }
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(OPENROUTER_URL, json=payload, headers=headers)
    if r.status_code >= 400:
        raise AIRouterError(f"Errore dal modello AI ({r.status_code}): {r.text[:300]}")
    data = r.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise AIRouterError(f"Risposta inattesa dal modello AI: {data}") from exc
