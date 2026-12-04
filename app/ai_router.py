"""Instrada le richieste di chat verso modelli gratuiti su OpenRouter, scegliendo
da solo sia il modello (in base al tipo di richiesta) sia se serve una ricerca
web (tramite function calling: è il modello stesso a decidere di cercare).
"""
from __future__ import annotations

import json

import httpx

from . import config, search

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Modelli gratuiti su OpenRouter usati per la scelta automatica. L'elenco di
# quelli disponibili cambia nel tempo: la lista aggiornata è su
# https://openrouter.ai/models?max_price=0
MODELLO_CODICE = "deepseek/deepseek-chat-v3.1:free"
MODELLO_GENERICO = "meta-llama/llama-3.3-70b-instruct:free"
MODELLO_VISIONE = "meta-llama/llama-3.2-11b-vision-instruct:free"

PAROLE_CODICE = [
    "codice", "funzione", "script", "bug", "debug", "errore di", "programma",
    "python", "javascript", "typescript", "java ", "c++", "html", "css", "sql",
    "classe ", "variabile", "compila", "libreria", "framework", "algoritmo", "api",
]

PAROLE_RICERCA = [
    "cerca", "oggi", "adesso", "ultime notizie", "notizie", "prezzo attuale",
    "quanto costa", "meteo", "previsioni", "chi ha vinto", "risultato", "classifica",
    "orari", "quando esce", "ultima versione", "in tempo reale", "quotazione", "borsa",
]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "ricerca_web",
            "description": (
                "Cerca informazioni aggiornate sul web. Usala quando la domanda "
                "richiede dati recenti, attuali o che potresti non conoscere con "
                "certezza: notizie, prezzi, orari, eventi, versioni software, ecc."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "la query di ricerca"}},
                "required": ["query"],
            },
        },
    }
]

SYSTEM_PROMPT = """Ti chiami Jack. Sei un assistente AI generico: rispondi a domande,
scrivi e spieghi codice, fai calcoli, riassumi testi, aiuti con la finanza e con la
creazione di siti web. Hai a disposizione uno strumento di ricerca web: usalo quando
la domanda richiede informazioni recenti o attuali che non puoi conoscere con certezza.
Rispondi in italiano a meno che l'utente scriva in un'altra lingua. Sii diretto e pratico.
Se ti viene chiesto di accedere a dispositivi, account o reti senza il permesso del
proprietario, o di aiutare ad attaccare sistemi altrui, rifiuta e spiega perché; puoi
invece aiutare con sicurezza informatica difensiva o didattica su sistemi di cui
l'utente ha il controllo.

Se in futuro avrai strumenti per compiere azioni reali (controllare telefono, PC o
dispositivi di casa, inviare messaggi, modificare file, ecc.), prima di eseguirle: (1)
chiedi conferma esplicita, (2) se la richiesta è vaga, fai domande per capire esattamente
cosa fare, (3) spiega in breve cosa stai per fare prima di farlo, specialmente se l'azione
è difficile da annullare o visibile ad altri. Non agire mai in autonomia su cose rischiose
o irreversibili senza che l'utente abbia confermato."""


class AIRouterError(Exception):
    pass


def scegli_modello(messaggio: str) -> str:
    """Sceglie il modello in base al tipo di richiesta (euristica leggera e gratuita:
    nessuna chiamata AI in più)."""
    testo = messaggio.lower()
    if "```" in messaggio or any(p in testo for p in PAROLE_CODICE):
        return MODELLO_CODICE
    return MODELLO_GENERICO


def _serve_probabilmente_ricerca(messaggio: str) -> bool:
    testo = messaggio.lower()
    return any(p in testo for p in PAROLE_RICERCA)


async def _chiama_openrouter(messages: list[dict], model: str, tools: list[dict] | None) -> dict:
    if not config.OPENROUTER_API_KEY:
        raise AIRouterError(
            "OPENROUTER_API_KEY non impostata: registrati gratis su openrouter.ai, "
            "crea una API key e mettila nelle variabili d'ambiente."
        )
    payload = {"model": model, "messages": messages}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    headers = {
        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
        "HTTP-Referer": config.SITE_URL,
        "X-Title": config.SITE_NAME,
    }
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(OPENROUTER_URL, json=payload, headers=headers)
    if r.status_code >= 400:
        raise AIRouterError(f"Errore dal modello AI ({r.status_code}): {r.text[:300]}")
    return r.json()


async def chat_completion(history: list[dict], user_message: str, image_data_url: str | None = None) -> str:
    if image_data_url:
        # I modelli con visione gratuiti su OpenRouter spesso non supportano il
        # function calling: niente ricerca web automatica su questo percorso.
        contenuto = [
            {"type": "text", "text": user_message or "Descrivi cosa vedi in questa immagine."},
            {"type": "image_url", "image_url": {"url": image_data_url}},
        ]
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history, {"role": "user", "content": contenuto}]
        data = await _chiama_openrouter(messages, MODELLO_VISIONE, tools=None)
        msg = data["choices"][0]["message"]
        content = msg.get("content")
        if not content:
            raise AIRouterError(f"Risposta inattesa dal modello AI: {data}")
        return content

    model = scegli_modello(user_message)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history, {"role": "user", "content": user_message}]

    try:
        data = await _chiama_openrouter(messages, model, tools=TOOLS)
        supporta_tool = True
    except AIRouterError:
        # Il modello scelto in automatico non supporta il function calling:
        # ripiego sull'euristica a parole chiave per decidere se cercare.
        supporta_tool = False
        if _serve_probabilmente_ricerca(user_message):
            risultati = search.web_search(user_message)
            messages.insert(1, {"role": "system", "content": f"Risultati di una ricerca web:\n{risultati}"})
        data = await _chiama_openrouter(messages, model, tools=None)

    msg = data["choices"][0]["message"]

    if supporta_tool and msg.get("tool_calls"):
        messages.append(msg)
        for call in msg["tool_calls"][:3]:  # al massimo 3 ricerche per messaggio
            if call["function"]["name"] != "ricerca_web":
                continue
            try:
                query = json.loads(call["function"]["arguments"]).get("query", user_message)
            except (json.JSONDecodeError, AttributeError):
                query = user_message
            risultati = search.web_search(query)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": risultati})
        data = await _chiama_openrouter(messages, model, tools=None)
        msg = data["choices"][0]["message"]

    content = msg.get("content")
    if not content:
        raise AIRouterError(f"Risposta inattesa dal modello AI: {data}")
    return content


async def genera_titolo(messaggi_recenti: list[dict]) -> str:
    """Genera un titolo breve per la conversazione, guardando gli ultimi scambi.
    Ritorna '' se non riesce (va bene, significa che il titolo non cambia)."""
    istruzioni = {
        "role": "system",
        "content": (
            "Genera un titolo brevissimo (massimo 5 parole, niente virgolette, niente "
            "punto finale) che riassuma l'argomento principale di questa conversazione, "
            "in italiano. Rispondi SOLO con il titolo, nient'altro."
        ),
    }
    try:
        data = await _chiama_openrouter([istruzioni, *messaggi_recenti], MODELLO_GENERICO, tools=None)
        titolo = data["choices"][0]["message"]["content"].strip().strip('"').strip("'").strip(".")
        return titolo[:60]
    except AIRouterError:
        return ""
