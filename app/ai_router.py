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

# Strumenti di gestione account: visibili SOLO se chi scrive è uno dei 2 sviluppatori
# (vedi chat_completion, parametro e_sviluppatore). "elenca_utenti" è di sola lettura
# ed esegue subito; gli altri sono azioni sensibili: non si eseguono subito, il
# chiamante (main.py) le mette "in sospeso" finché lo sviluppatore non riconferma la
# sua password tramite l'apposito modulo (mai scritta in chat).
AZIONI_SENSIBILI = {
    "crea_account_utente",
    "blocca_account_utente",
    "sblocca_account_utente",
    "elimina_account_utente",
    "imposta_limite_utente",
}

TOOLS_ADMIN = [
    {
        "type": "function",
        "function": {
            "name": "elenca_utenti",
            "description": "Elenca tutti gli account creati (non gli sviluppatori), con il loro stato attuale.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_account_utente",
            "description": (
                "Crea un nuovo account per un'altra persona. Genera un link di invito: "
                "chi lo apre entra subito loggato e può scegliere la sua password."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string", "description": "nome utente per il nuovo account, senza spazi"},
                    "limite_messaggi_giorno": {
                        "type": "integer",
                        "description": "quanti messaggi al giorno può scrivere. Metti 0 per nessun limite. Se non specificato usa 40 (limite standard).",
                    },
                },
                "required": ["username"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "blocca_account_utente",
            "description": "Blocca l'accesso di un account, a tempo o per sempre.",
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "durata_ore": {
                        "type": "integer",
                        "description": "per quante ore bloccarlo. Metti 0 o lascia vuoto per un blocco permanente.",
                    },
                },
                "required": ["username"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sblocca_account_utente",
            "description": "Rimuove il blocco da un account.",
            "parameters": {
                "type": "object",
                "properties": {"username": {"type": "string"}},
                "required": ["username"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_account_utente",
            "description": "Elimina definitivamente un account.",
            "parameters": {
                "type": "object",
                "properties": {"username": {"type": "string"}},
                "required": ["username"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "imposta_limite_utente",
            "description": "Cambia il limite di messaggi al giorno di un account già esistente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string"},
                    "limite_messaggi_giorno": {
                        "type": "integer",
                        "description": "nuovo limite. Metti 0 per nessun limite (illimitato).",
                    },
                },
                "required": ["username", "limite_messaggi_giorno"],
            },
        },
    },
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

SYSTEM_PROMPT_SVILUPPATORE = """
Chi ti scrive ora è uno dei 2 sviluppatori: ha pieno controllo sugli account che create
per altre persone (creare, bloccare a tempo o per sempre, sbloccare, eliminare, cambiare
il limite di messaggi al giorno). Per queste azioni hai degli strumenti dedicati. Se la
richiesta è vaga (es. manca lo username, o non è chiaro quanto bloccare), fai prima le
domande necessarie in chat. Quando hai tutte le informazioni, richiama lo strumento:
l'esecuzione verrà comunque sottoposta a una riconferma della password dello sviluppatore
tramite un modulo dedicato, quindi non chiedere tu stesso la password in chat. Dopo aver
richiamato lo strumento, se non hai già scritto nulla, scrivi una breve riga che riassume
cosa stai per fare (es. "Creo l'account 'mario' con limite 40 messaggi/giorno, confermalo
con la tua password.")."""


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


async def chat_completion(
    history: list[dict],
    user_message: str,
    image_data_url: str | None = None,
    e_sviluppatore: bool = False,
) -> dict:
    """Ritorna {"reply": str, "azione_in_sospeso": {"tool": str, "argomenti": dict} | None}.
    azione_in_sospeso è impostata solo se chi scrive è sviluppatore e Jack ha deciso di
    richiamare uno strumento di gestione account: l'azione NON viene eseguita qui, va
    confermata con la password (vedi app/main.py, /api/conferma-azione)."""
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
        return {"reply": content, "azione_in_sospeso": None}

    model = scegli_modello(user_message)
    prompt_sistema = SYSTEM_PROMPT + (SYSTEM_PROMPT_SVILUPPATORE if e_sviluppatore else "")
    tools = TOOLS + TOOLS_ADMIN if e_sviluppatore else TOOLS
    messages = [{"role": "system", "content": prompt_sistema}, *history, {"role": "user", "content": user_message}]

    try:
        data = await _chiama_openrouter(messages, model, tools=tools)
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
    azione_in_sospeso = None

    if supporta_tool and msg.get("tool_calls"):
        messages.append(msg)
        for call in msg["tool_calls"]:
            nome = call["function"]["name"]
            try:
                argomenti = json.loads(call["function"]["arguments"])
            except (json.JSONDecodeError, TypeError):
                argomenti = {}

            if nome == "ricerca_web":
                risultati = search.web_search(argomenti.get("query", user_message))
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": risultati})
            elif nome == "elenca_utenti" and e_sviluppatore:
                risultato = _elenca_utenti_per_jack()
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": risultato})
            elif nome in AZIONI_SENSIBILI and e_sviluppatore and azione_in_sospeso is None:
                # Non eseguita: resta in sospeso finché lo sviluppatore non conferma
                # la password tramite il modulo dedicato (vedi api_chat in main.py).
                azione_in_sospeso = {"tool": nome, "argomenti": argomenti}
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": "Azione non ancora eseguita: in attesa che lo sviluppatore confermi la password nel modulo dedicato.",
                    }
                )
            else:
                messages.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": "Strumento non disponibile."}
                )
        data = await _chiama_openrouter(messages, model, tools=None)
        msg = data["choices"][0]["message"]

    content = msg.get("content")
    if not content:
        if azione_in_sospeso:
            content = "Confermalo con la tua password per procedere."
        else:
            raise AIRouterError(f"Risposta inattesa dal modello AI: {data}")
    return {"reply": content, "azione_in_sospeso": azione_in_sospeso}


async def esegui_azione_admin(tool: str, argomenti: dict, creato_da: str) -> str:
    """Esegue davvero un'azione di gestione account, DOPO che lo sviluppatore ha
    riconfermato la sua password. Ritorna il testo da mostrare in chat come risposta
    di Jack."""
    from . import users as users_mod

    username = (argomenti.get("username") or "").strip()
    if not username and tool != "elenca_utenti":
        return "Manca lo username: dimmi per quale account, poi riprova."

    if tool == "crea_account_utente":
        if users_mod.ottieni_utente(username):
            return f"Esiste già un account con username '{username}'."
        limite = argomenti.get("limite_messaggi_giorno", users_mod.LIMITE_MESSAGGI_DEFAULT)
        limite = None if not limite else int(limite)
        users_mod.crea_utente(username, creato_da, limite)
        token = users_mod.genera_invito(username)
        link = f"{config.SITE_URL}/invito/{token}"
        limite_testo = "nessun limite" if limite is None else f"{limite} messaggi al giorno"
        return (
            f"Fatto! Account '{username}' creato ({limite_testo}). Manda questo link alla "
            f"persona: {link}\nCliccandolo entra già loggata e può scegliere la sua password "
            f"(valido {users_mod.INVITO_VALIDO_GIORNI} giorni, un solo utilizzo)."
        )

    utente = users_mod.ottieni_utente(username)
    if not utente:
        return f"Non trovo nessun account con username '{username}'."
    if users_mod.e_sviluppatore(utente):
        return "Non puoi bloccare, eliminare o limitare un account sviluppatore."

    if tool == "blocca_account_utente":
        durata_ore = argomenti.get("durata_ore") or 0
        fino = None
        if durata_ore:
            from datetime import datetime, timedelta, timezone

            fino = datetime.now(timezone.utc) + timedelta(hours=int(durata_ore))
        users_mod.blocca_utente(username, fino)
        if fino:
            return f"Account '{username}' bloccato per {durata_ore} ore (fino alle {fino.strftime('%d/%m %H:%M')} UTC)."
        return f"Account '{username}' bloccato fino a nuovo sblocco."

    if tool == "sblocca_account_utente":
        users_mod.sblocca_utente(username)
        return f"Account '{username}' sbloccato."

    if tool == "elimina_account_utente":
        users_mod.elimina_utente(username)
        return f"Account '{username}' eliminato definitivamente."

    if tool == "imposta_limite_utente":
        limite = argomenti.get("limite_messaggi_giorno")
        limite = None if not limite else int(limite)
        users_mod.imposta_limite(username, limite)
        limite_testo = "nessun limite" if limite is None else f"{limite} messaggi al giorno"
        return f"Limite di '{username}' aggiornato: {limite_testo}."

    return "Azione non riconosciuta."


def _elenca_utenti_per_jack() -> str:
    from . import users as users_mod

    elenco = users_mod.elenca_utenti()
    if not elenco:
        return "Nessun account creato finora."
    righe = []
    for u in elenco:
        stato = u["stato"]
        if stato == "bloccato" and u.get("bloccato_fino"):
            stato += f" fino al {str(u['bloccato_fino']).replace('T', ' ')[:16]}"
        limite = u.get("limite_messaggi_giorno")
        limite_testo = "illimitato" if not limite else f"{limite}/giorno"
        righe.append(f"- {u['username']}: {stato}, limite messaggi {limite_testo}")
    return "\n".join(righe)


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
