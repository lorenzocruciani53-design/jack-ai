"""Instrada le richieste di chat verso modelli gratuiti su OpenRouter, scegliendo
da solo sia il modello (in base al tipo di richiesta) sia se serve una ricerca
web (tramite function calling: è il modello stesso a decidere di cercare).
"""
from __future__ import annotations

import asyncio
import contextvars
import functools
import json
import base64
import io
import re
import secrets
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from urllib.parse import urlparse

import httpx

from . import codice, config, documenti, immagini, media, modifica_foto, registro, memoria, preferenze, presentazioni, promemoria, provider_ai, push, search, storage, strumenti, webpage, voce_veloce
from . import lavori, memoria_semantica, provider_claude, ragionamento, ricerca_profonda
from . import collegamento_pc, crediti, generatore, insieme, permessi_code, piani, quote_ai
from . import allegati, connettori, connettori_strumenti
from . import paesi, quotidiano, registro_ai, squadra, team_jack
from . import azioni_pc, citazioni, conoscenti, formato, pc_veloce, whatsapp_vista

# «Chiamami», «svegliami»...: l'utente vuole che il telefono squilli (vedi crea_promemoria).
_CHIEDE_CHIAMATA = re.compile(r"\b(?:chiamami|richiamami|svegliami|telefonami|fammi uno squillo)\b", re.IGNORECASE)
from . import elimina_chat
from . import sentinella  # avvisa chi gestisce Jack quando nessun servizio AI risponde
from . import testo_in_chat  # la mail riscritta nella risposta non e' un'azione inventata
from . import detto_fatto, pagamenti_detti  # «il pagamento è stato effettuato», «Prese!», «ci ho pensato io»: solo se risulta
from . import dieta  # a ogni messaggio solo gli strumenti e le istruzioni che servono
from . import campi, scelta_ai  # che cosa vuole chi scrive, e qual e' l'AI migliore per quello
from . import tempo  # conti con date e ore, e l'ora dei promemoria: detta dall'utente o scelta da Jack
from . import da_cercare  # i fatti che a memoria si sbagliano: li cerca l'app, prima che l'AI risponda
from . import testo_interno  # strumenti chiamati nel testo e ragionamenti a voce alta: mai sotto gli occhi dell'utente

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Modelli gratuiti su OpenRouter usati per la scelta automatica. L'elenco di
# quelli disponibili cambia nel tempo (modelli gratuiti possono diventare a
# pagamento o sparire): la lista aggiornata è su
# https://openrouter.ai/models?max_price=0 — verificata e testata il 4/12/2026.
# Al momento non c'è un modello gratuito specializzato per il codice distinto
# da uno generico abbastanza affidabile: usiamo lo stesso per entrambi finché
# non ne compare uno migliore.
# Scelti col banco di prova (app/banco_modelli.py, 11/12/2026): Muse Ember ha fatto tutto
# giusto (codice con test veri, trappole di logica, sicurezza, strumenti) ed e' il piu' veloce.
# 16/12/2026: Muse Ember non e' piu' gratuito (404). Prove: Nemotron 3.5 Lightning risponde in ~2 s col
# pensiero spento e usa bene gli strumenti; Nemotron 3 Ultra (550B) e' il piu' bravo e sa pensare a fondo.
MODELLO_CODICE = "nvidia/nemotron-3-ultra-550b-a55b:free"
MODELLO_GENERICO = "nvidia/nemotron-3.5-lightning:free"
MODELLO_VISIONE = "nvidia/nemotron-3.5-super-vl:free"
# Se il modello principale e' sovraccarico (rate limit al minuto, errore del server) si prova
# automaticamente uno di questi, scelti tra i modelli gratuiti con function calling.
# GLM 5.3 (21/12/2026, con strumenti e 1M di contesto) in fondo: un altro fornitore dietro, se quelli di NVIDIA
# e Google sono pieni nello stesso momento.
MODELLI_ALTERNATIVI = ["nvidia/nemotron-3-ultra-550b-a55b:free", "nvidia/nemotron-3.5-lightning:free",
                       "google/gemma-4-31b-it:free", "google/gemma-4-26b-a4b-it:free", "z-ai/glm-5.3:free"]
# Il «pensiero» (ragionare prima di rispondere): acceso sulle domande difficili e nei lavori
# lunghi; spento sul resto, perche' su un «ciao» fa solo aspettare (Lightning: 7 s acceso, 2 s spento).
# Si puo' spegnere solo su questi modelli: altri (es. GLM) lo hanno obbligatorio e rifiutano la richiesta.
# Quanti token regge ogni modello di OpenRouter (catalogo del 21/12/2026): i Nemotron e GLM un milione, Gemma un
# quarto. Una richiesta enorme (un libro, tanti documenti) non si manda a chi non la regge: sarebbe un tentativo perso
# (e un errore); quando Nemotron e' pieno risponde GLM, che la legge tutta.
_FINESTRE = {"nvidia/nemotron-3.5-lightning:free": 1_000_000, "nvidia/nemotron-3-ultra-550b-a55b:free": 1_000_000,
             "nvidia/nemotron-3.5-super-vl:free": 1_000_000, "z-ai/glm-5.3:free": 1_048_576,
             "google/gemma-4-31b-it:free": 262_144, "google/gemma-4-26b-a4b-it:free": 262_144}
_CARATTERI_PER_TOKEN = 3     # stima prudente: in italiano un token e' 3-4 caratteri, nel codice meno
_POSTO_RISPOSTA = 16_000     # token lasciati liberi per la risposta
MODELLI_PENSIERO_SPEGNIBILE = {"nvidia/nemotron-3-ultra-550b-a55b:free", "nvidia/nemotron-3.5-lightning:free",
                               "google/gemma-4-31b-it:free", "google/gemma-4-26b-a4b-it:free"}
MODELLI_CON_SFORZO = {"nvidia/nemotron-3-ultra-550b-a55b:free"}  # accettano «effort» (quanto pensare)

# Quando OpenRouter non risponde: i servizi di riserva nell'ordine migliore e, per ognuno, i
# modelli che al banco di prova hanno fatto tutto giusto (anche con gli strumenti). Groq e'
# il piu' veloce, NVIDIA il piu' lento ma con quota sua; Gemini oggi e' spesso sovraccarico.
# Mistral per primo (21/12/2026): il piano gratuito regge molte piu' richieste degli altri (Groq e Cloudflare finivano
# in pochi minuti e Jack diceva «nessun servizio AI risponde»).
ORDINE_RISERVE = ["mistral", "groq", "cloudflare", "nvidia_nim", "gemini"]
MODELLI_PREFERITI = {
    "mistral": ["mistral-medium-latest", "mistral-small-latest"],
    "groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"],
    # Gemma 4 per prima (22/12/2026): italiano migliore e un sesto della quota di Qwen, che in una ventina di risposte finiva
    # anche quella di memoria, dettatura e foto. Via GLM 4.7 Flash: lento e con parole inventate.
    "cloudflare": ["@cf/google/gemma-4-26b-a4b-it", "@cf/openai/gpt-oss-120b", "@cf/qwen/qwen3.8-27b"],
    "nvidia_nim": ["nvidia/nemotron-3-ultra-550b-a55b"],
    "gemini": ["models/gemini-3.8-flash", "models/gemini-flash-latest"],
}
# Smistamento sulle riserve per tipo di richiesta (21/12/2026): il modello piu' adatto per primo, poi gli altri dello
# stesso servizio. Domande difficili e lavori lunghi prima a gpt-oss-120b, che ragiona prima di rispondere; codice,
# testi da scrivere e chiacchiere seguono MODELLI_PREFERITI (Qwen 3.8 per primo). Il tipo lo decide chat_completion
# (_TIPO_RICHIESTA): "difficile", "codice", "scrittura" o "generico".
RISERVE_PER_TIPO = {
    "difficile": {
        "mistral": ["mistral-large-latest", "mistral-medium-latest"],
        "groq": ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"],
        "cloudflare": ["@cf/openai/gpt-oss-120b", "@cf/qwen/qwen3.8-27b", "@cf/zai-org/glm-4.7-flash"],
    },
}
MODELLI_VISIONE_ALTERNATIVI = ["google/gemma-4-31b-it:free", "particle-ai/particle-1:free"]

PAROLE_RICERCA = [
    "cerca", "oggi", "adesso", "ultime notizie", "notizie", "prezzo attuale",
    "quanto costa", "meteo", "previsioni", "chi ha vinto", "risultato", "classifica",
    "orari", "quando esce", "ultima versione", "in tempo reale", "quotazione", "borsa",
]


def _categoria_richiesta(messaggio: str) -> str:
    """La categoria usata per scegliere il modello più adatto (si usa sia per OpenRouter
    sia per gli altri servizi): non solo "codice o no", ma l'etichetta di capacità vera e
    propria (vedi provider_ai.capacita_modello), cosi' la stessa logica guida la scelta
    ovunque nel router invece di avere criteri diversi in punti diversi."""
    if ragionamento.valuta(messaggio).categoria == ragionamento.CODICE:
        return provider_ai.CAPACITA_CODICE
    return provider_ai.CAPACITA_GENERICO

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calcola",
            "description": (
                "Calcolatrice esatta: usala per OGNI calcolo numerico non banale (percentuali, interessi, "
                "potenze, radici, trigonometria) invece di fare i conti a mente. Operatori + - * / // % ** e "
                "funzioni sqrt, sin, cos, tan, log, ln, exp, abs, round, min, max, fattoriale; costanti pi, e. "
                "Conta anche date e ore (scadenze, durate, orari d'arrivo): «2026-12-22 14:00 + 14*8 ore», «2027-08-15 - 2026-12-22». "
                "Se l'utente chiede di usare la Calcolatrice del PC, usa quella (pc_apri «calcolatrice»), non questa."
            ),
            "parameters": {
                "type": "object",
                "properties": {"espressione": {"type": "string", "description": "es. 1200*(1+0.03)**5 oppure sqrt(2)*pi"}},
                "required": ["espressione"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "data_ora",
            "description": "Data e ora attuali (e giorno della settimana): usala quando serve sapere che giorno e' oggi o che ore sono, anche in un'altra citta'.",
            "parameters": {
                "type": "object",
                "properties": {"fuso": {"type": "string", "description": "fuso IANA, es. Europe/Rome, America/New_York, Asia/Tokyo (predefinito: quello in cui vive l'utente)"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "prezzo_finanziario",
            "description": (
                "Prezzo attuale in tempo reale di un'azione/ETF, una criptovaluta, o il tasso di cambio tra due "
                "valute. Dati reali da fonti pubbliche: usalo sempre che serva un prezzo o un cambio di oggi, "
                "non inventarlo e non usare un numero che ricordi a memoria (cambia nel tempo)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["azione", "cripto", "cambio"], "description": "tipo di dato richiesto"},
                    "simbolo": {
                        "type": "string",
                        "description": (
                            "ticker dell'azione (es. AAPL; i titoli italiani finiscono con .MI: ENI.MI), "
                            "nome/simbolo della criptovaluta (es. bitcoin, ETH), "
                            "o le due valute per il cambio (es. USD/EUR)"
                        ),
                    },
                },
                "required": ["tipo", "simbolo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "meteo",
            "description": "Meteo attuale e previsioni (fino a 7 giorni) di una citta', con dati reali. Usala per qualsiasi domanda sul meteo o sul tempo che fara'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "luogo": {"type": "string", "description": "citta', es. Milano oppure Parigi, Francia"},
                    "giorni": {"type": "integer", "description": "quanti giorni di previsione (1-7, predefinito 3)"},
                },
                "required": ["luogo"],
            },
        },
    },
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
    },
    {
        "type": "function",
        "function": {
            "name": "ricerca_approfondita",
            "description": (
                "Cerca e legge insieme fino a 5 pagine, tornando i passi che rispondono con la fonte. Usala per prezzi, "
                "orari, confronti, notizie e tutto cio' che va verificato: meglio di ricerca_web piu' letture una a una."
            ),
            "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "cosa vuoi sapere"}},
                           "required": ["query"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leggi_pagina_web",
            "description": (
                "Apre e legge il contenuto vero di una pagina web o di un PDF a partire dal suo "
                "link. Usala sempre quando l'utente condivide un link o ti chiede di leggere, "
                "riassumere o commentare una pagina: non limitarti a commentare l'indirizzo."
            ),
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string", "description": "il link da leggere (con http:// o https://)"}},
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ricorda_informazione",
            "description": (
                "Salva un fatto su questo utente nel suo profilo a lungo termine, così te lo "
                "ricordi anche in conversazioni future, non solo in questa chat. Usala da solo, senza "
                "chiedere, quando l'utente condivide qualcosa di stabile e utile su di sé (chi è, lavoro "
                "o studi, gusti, persone care, progetti), non per dettagli minori o validi solo per questa chat."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "testo": {"type": "string", "description": "il fatto da ricordare, breve, in terza persona e in italiano (es. «Lavora come grafico a Torino»)"},
                    "categoria": {
                        "type": "string",
                        "enum": ["su_di_te", "lavoro", "gusti", "persone", "progetti", "altro"],
                        "description": "su_di_te = chi è (età, città, carattere); lavoro = lavoro e studio; gusti = gusti e interessi; persone = persone care e animali; progetti = progetti e obiettivi; altro",
                    },
                },
                "required": ["testo", "categoria"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elenca_informazioni_salvate",
            "description": (
                "Elenca i fatti attualmente salvati nel profilo a lungo termine di questo utente. "
                "Usala se te lo chiede (es. 'cosa ricordi di me?')."
            ),
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "dimentica_informazione",
            "description": (
                "Rimuove dal profilo a lungo termine i fatti che corrispondono a un indizio "
                "(una parola o frase). Usala quando l'utente ti chiede di dimenticare qualcosa. Toglie OGNI ricordo "
                "che contiene l'indizio: dallo preciso (almeno 4 caratteri), mai una sillaba o una parola generica."
            ),
            "parameters": {
                "type": "object",
                "properties": {"indizio": {"type": "string", "description": "parola o frase (almeno 4 caratteri) che identifica cosa dimenticare"}},
                "required": ["indizio"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cerca_nelle_conversazioni_passate",
            "description": (
                "Cerca per parola chiave nelle conversazioni passate di questo utente, anche "
                "quelle non più tra le ultime visibili. Una ricerca automatica gira già da sola "
                "prima di ogni tua risposta (vedi sopra, se presente, 'trovato automaticamente "
                "nelle conversazioni passate'): usa invece questo strumento quando quella non "
                "basta, per provare con parole diverse o più precise."
            ),
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "parola o frase da cercare"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "avvia_lavoro_in_sottofondo",
            "description": (
                "Fa partire un LAVORO LUNGO IN SOTTOFONDO: lo porti avanti da solo (anche per molti minuti), con "
                "aiutanti in parallelo, ricerche vere su piu' fonti e un controllo finale; il risultato arriva in "
                "questa chat con una notifica, e intanto l'utente puo' continuare a scriverti. Usalo quando l'utente "
                "chiede qualcosa di grosso che richiede molte ricerche o passaggi (ricerca completa/approfondita, "
                "confronto di tanti prodotti o opzioni, report, analisi di mercato, piano dettagliato, raccolta di "
                "tante informazioni), oppure quando dice «in sottofondo», «con calma», «avvisami quando hai finito», "
                "«intanto parliamo d'altro». NON usarlo per domande normali che puoi risolvere subito. Non serve per "
                "lavori sul computer o sul codice. Dopo averlo avviato rispondi in UNA o due frasi che ci stai "
                "lavorando e che lo avviserai: non anticipare il risultato."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "richiesta": {"type": "string", "description": "la richiesta completa e autosufficiente, con tutto il contesto "
                                  "della conversazione che serve (chi legge non vede la chat)"},
                    "titolo": {"type": "string", "description": "titolo breve del lavoro, 2-6 parole"},
                },
                "required": ["richiesta", "titolo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lavori_in_sottofondo",
            "description": "Dice a che punto sono i lavori in sottofondo dell'utente (in corso e finiti nelle ultime 24 ore). "
                           "Usalo quando chiede «a che punto sei?», «hai finito?», «cosa stai facendo?».",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ferma_lavoro_in_sottofondo",
            "description": "Ferma un lavoro in sottofondo in corso, dato il suo id (vedi lavori_in_sottofondo).",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "string", "description": "id del lavoro da fermare"}},
                "required": ["id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_promemoria",
            "description": (
                "Crea un promemoria: a quella data/ora Jack manda una notifica push all'utente "
                "(se l'ha attivata nelle impostazioni), anche se non ha la chat aperta. Usala "
                "quando l'utente chiede di essere avvisato/ricordato di qualcosa in futuro. "
                "Calcola tu la data/ora esatta a partire da quello che dice (es. 'domani alle 9') "
                "usando come riferimento data_ora, e scrivila in ISO 8601 con l'ora dell'utente (quella del posto "
                "in cui vive: per chi vive in Italia l'ora italiana) e SENZA fuso (niente Z ne' +00:00)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "testo": {"type": "string", "description": "cosa ricordare, breve e chiaro"},
                    "quando": {"type": "string", "description": "data e ora nel futuro, ISO 8601, es. 2026-12-10T09:00:00"},
                    "ripeti": {"type": "string", "enum": ["", "ore", "giorno", "settimana", "lavorativi"],
                               "description": "solo se deve ripetersi: ogni 3 ore (solo con avvisa_se), ogni giorno, ogni "
                                              "settimana o dal lunedi' al venerdi'"},
                    "avvisa_se": {"type": "string",
                                  "description": "compiti di notte: per «avvisami se/quando…» (il volo scende sotto 300 €, "
                                                 "esce il biglietto, cambia il risultato). Metti qui la condizione, in testo "
                                                 "cosa controllare, esegui=true e ripeti (ore o giorno). Jack controlla da "
                                                 "solo e avvisa SOLO quando e' vera, poi smette; dura al massimo 30 giorni."},
                    "buongiorno": {"type": "boolean",
                                   "description": "true per il buongiorno di ogni mattina (tempo, impegni, notizie): ripeti "
                                                  "giorno, esegui true, testo vuoto o con le richieste in piu'. Resta pronto "
                                                  "anche per «Alexa, chiedi a Jack il buongiorno»."},
                    "esegui": {"type": "boolean",
                               "description": "true se a quell'ora devi FARE tu il lavoro (cercare notizie, preparare un "
                                              "riassunto...) e far trovare il risultato, non solo ricordarlo. Allora in "
                                              "testo scrivi la richiesta completa. Non puoi agire sul computer."},
                },
                "required": ["testo", "quando"],
            },
        },
    },
    {  # Idea → app online (app/pubblicate.py)
        "type": "function",
        "function": {
            "name": "pubblica_app",
            "description": (
                "Mette ONLINE una piccola app o pagina web che scrivi tu (gioco, calcolatore, invito, lista, quiz, sito "
                "di una pagina...) e da' un link che chiunque puo' aprire dal telefono, anche senza Jack. Usala quando "
                "l'utente vuole un'app/sito/pagina «da mandare», «online», «con un link», o dice «fammi un'app che...». "
                "Scrivi UN SOLO file HTML completo e curato, con CSS e JavaScript dentro (niente file esterni tranne "
                "librerie da CDN), adatto al telefono, in italiano. I dati restano nel browser di chi la usa "
                "(localStorage): niente server, niente password (un campo password viene rifiutato: per un accesso di "
                "prova usa un campo di testo). Per correggerla ripubblica con lo stesso id."),
            "parameters": {
                "type": "object",
                "properties": {
                    "titolo": {"type": "string", "description": "nome breve dell'app"},
                    "html": {"type": "string", "description": "il file HTML completo"},
                    "id": {"type": "string", "description": "solo per aggiornare un'app gia' online: il suo id (stesso link)"},
                },
                "required": ["titolo", "html"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "app_online",
            "description": "Elenca le app che l'utente ha messo online con i loro link, o ne ritira una (il link smette di funzionare).",
            "parameters": {
                "type": "object",
                "properties": {
                    "azione": {"type": "string", "enum": ["elenca", "ritira"]},
                    "id": {"type": "string", "description": "per ritira: l'id dell'app"},
                },
                "required": ["azione"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elenca_promemoria",
            "description": "Elenca i promemoria ancora in attesa (non scaduti) di questo utente.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_promemoria",
            "description": "Elimina un promemoria dato il suo id (vedi elenca_promemoria).",
            "parameters": {
                "type": "object",
                "properties": {"id": {"type": "string", "description": "id del promemoria da eliminare"}},
                "required": ["id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "archivia_chat",
            "description": (
                "Chiude (archivia) delle chat dell'utente: «chiudi tutte le chat di Code», «archivia le chat vecchie». "
                "Spariscono dall'elenco ma restano intere, e si riprendono da Impostazioni > Chat: fallo subito, senza "
                "chiedere conferma. Per cancellarle per sempre c'e' elimina_chat. Racconta solo l'esito che ti restituisce."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "quali": {"type": "string", "enum": list(elimina_chat.QUALI),
                              "description": "jack_code = le sessioni di Jack Code («le chat di code»); chat = le chat "
                                             "normali; tutte = entrambe"},
                    "cerca": {"type": "string",
                              "description": "facoltativo: solo le chat col titolo che contiene queste parole"},
                },
                "required": ["quali"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_chat",
            "description": (
                "Elimina davvero delle chat dell'utente, quando te lo chiede («cancella tutte le chat di Jack Code», "
                "«elimina le chat sulla Vespa»). In chat compare un pulsante rosso con quante e quali: si eliminano "
                "solo se l'utente preme «Elimina», e non si recuperano. La chat in cui state parlando, quelle protette "
                "dal PIN e quelle dove stai ancora rispondendo restano. Usa solo questo strumento per cancellare chat: "
                "mai il PC o la pagina di Jack aperta sul PC. Non chiedere conferma a parole: la chiede il pulsante. Per "
                "«chiudi le chat» usa archivia_chat. Racconta solo l'esito che ti restituisce."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "quali": {"type": "string", "enum": list(elimina_chat.QUALI),
                              "description": "jack_code = le sessioni di Jack Code; chat = le chat normali (anche "
                                             "quelle nei progetti); tutte = entrambe"},
                    "cerca": {"type": "string",
                              "description": "facoltativo: solo le chat col titolo che contiene queste parole"},
                },
                "required": ["quali"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_presentazione",
            "description": (
                "Crea un file PowerPoint vero, da scaricare. Usala quando l'utente chiede una presentazione, delle "
                "slide o un PowerPoint (e non ti sta chiedendo di lavorare dentro un sito o un programma sul suo "
                "computer). Scrivi tu tutti i contenuti, completi: non lasciare segnaposto."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "titolo": {"type": "string"},
                    "sottotitolo": {"type": "string"},
                    "diapositive": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"titolo": {"type": "string"},
                                           "punti": {"type": "array", "items": {"type": "string"}}},
                            "required": ["titolo", "punti"],
                        },
                    },
                },
                "required": ["titolo", "diapositive"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crea_file",
            "description": (
                "Crea un file vero da scaricare: documento Word, foglio Excel, PDF o file di testo. Usala quando "
                "l'utente chiede un file, un documento, un PDF, un Word, un foglio di calcolo, una tabella da "
                "scaricare, un curriculum, una lettera, un modulo, un elenco spese ecc. (per le slide usa "
                "crea_presentazione). Scrivi tu tutto il contenuto, completo e curato: niente segnaposto. Word, PDF "
                "e testo: «sezioni» (titolo e testo; righe che iniziano con «- » diventano elenchi) e, se serve, "
                "una «tabella». Excel: «fogli», ognuno con le «righe» (la prima riga sono i nomi delle colonne; "
                "i numeri scrivili come numeri, cosi' si possono sommare). Il PDF scrive solo le lettere dell'Europa "
                "occidentale: per testi in russo, greco, arabo, cinese e simili scegli word."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "formato": {"type": "string", "enum": ["word", "excel", "pdf", "testo"]},
                    "titolo": {"type": "string"},
                    "sezioni": {
                        "type": "array",
                        "items": {"type": "object", "properties": {"titolo": {"type": "string"},
                                                                    "testo": {"type": "string"}}},
                    },
                    "tabella": {"type": "array", "items": {"type": "array", "items": {}},
                                "description": "Righe della tabella, la prima con i nomi delle colonne"},
                    "fogli": {
                        "type": "array",
                        "items": {"type": "object", "properties": {
                            "nome": {"type": "string"},
                            "righe": {"type": "array", "items": {"type": "array", "items": {}}}}},
                    },
                },
                "required": ["formato", "titolo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registra_nel_registro",
            "description": (
                "Scrive nel registro personale dell'utente (spese, allenamenti, abitudini, peso, sonno, letture, "
                "ore di lavoro...). Usala quando l'utente ti dice di segnare/registrare/annotare qualcosa da tenere "
                "nel tempo («ho speso 30 euro di benzina», «oggi 5 km di corsa», «segna che peso 72 kg»), o quando "
                "ti manda la foto di uno scontrino o di una fattura e vuole registrarla: leggila tu e metti una "
                "voce per il totale (o una per riga, se lo chiede). Categorie brevi e sempre uguali (spese, "
                "allenamenti, peso...): per le spese metti il tipo nella descrizione (benzina, supermercato). Dopo, "
                "conferma in una frase cosa hai registrato."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "voci": {
                        "type": "array",
                        "items": {"type": "object", "properties": {
                            "categoria": {"type": "string"},
                            "descrizione": {"type": "string"},
                            "valore": {"type": "number"},
                            "unita": {"type": "string", "description": "es. €, km, kg, min, ore, pagine"},
                            "data": {"type": "string", "description": "vuota (o «oggi») per oggi, «ieri», oppure AAAA-MM-GG"}},
                            "required": ["categoria"]},
                    },
                },
                "required": ["voci"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leggi_registro",
            "description": (
                "Rilegge il registro personale con totali, medie e confronto tra i mesi. Usala per domande come "
                "«quanto ho speso questo mese?», «come vanno gli allenamenti?», «sto spendendo di piu'?», e prima di "
                "eliminare una voce (ti serve il suo id). Se vedi un andamento interessante (spese in aumento, "
                "allenamenti saltati) dillo tu, in breve."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {"type": "string"},
                    "da": {"type": "string", "description": "data iniziale AAAA-MM-GG"},
                    "a": {"type": "string", "description": "data finale AAAA-MM-GG"},
                    "cerca": {"type": "string", "description": "parola nella descrizione"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "elimina_dal_registro",
            "description": (
                "Elimina voci dal registro: per id (li trovi con leggi_registro) oppure un'intera categoria, ma "
                "SOLO se l'utente ha chiesto esplicitamente di cancellare tutta quella categoria."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "ids": {"type": "array", "items": {"type": "string"}},
                    "categoria_intera": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modifica_immagine",
            "description": (
                "Modifica una foto che l'utente ha mandato in questa chat o un'immagine creata prima (togliere o "
                "aggiungere cose, cambiare colori, sfondo, stagione, stile). Parte da quella foto e cambia solo "
                "quello che si chiede: usala invece di genera_immagine quando l'utente vuole cambiare un'immagine "
                "che c'e' gia'. Le istruzioni scrivile chiare e complete (anche in italiano), dicendo cosa tenere uguale."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "istruzioni": {"type": "string", "description": "cosa cambiare, es. «togli il sole, metti un arcobaleno»"},
                    "immagine": {"type": "string", "description": "nome o indirizzo /media/ della foto; vuoto = l'ultima della chat"},
                },
                "required": ["istruzioni"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "genera_immagine",
            "description": (
                "Genera un'immagine a partire da una descrizione e la mostra all'utente. Usala "
                "quando l'utente chiede di creare, generare, disegnare o immaginare un'immagine. "
                "Scrivi la descrizione (prompt) in inglese e MOLTO dettagliata: soggetto con "
                "colori e materiali, luogo, persone/elementi sullo sfondo, ora del giorno e luce, "
                "inquadratura e obiettivo (es. '35mm lens, low angle'), atmosfera. Se l'utente "
                "non chiede un disegno/cartone/illustrazione, descrivi una FOTOGRAFIA realistica. Se chiede "
                "di disegnarla o dipingerla IN PAINT sul suo PC, usa SEMPRE pc_disegna_testo (crea lui l'opera e la "
                "dipinge fedele in Paint), anche se chiede un risultato da artista."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "descrizione dettagliata dell'immagine, in inglese"},
                    "formato": {
                        "type": "string",
                        "enum": ["orizzontale", "verticale", "quadrato"],
                        "description": "orizzontale per scene/paesaggi/auto, verticale per ritratti, quadrato altrimenti",
                    },
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "genera_video",
            "description": (
                "Genera un breve video dimensione scelta dall'utente a partire da una descrizione e lo mostra all'utente. "
                "Di norma è UNA immagine animata con movimento di camera (zoom/panoramica), non un "
                "filmato con movimento reale; solo se il server ha un modello video configurato "
                "è un video vero. Va bene per scene e atmosfere. Usala quando l'utente chiede un video o un'animazione. Scrivi il prompt "
                "in inglese e dettagliato, descrivendo UNA scena (soggetto, luogo, luce, atmosfera)."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {"type": "string", "description": "descrizione dettagliata del video, in inglese"}
                },
                "required": ["prompt"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leggi_allegato",
            "description": (
                "Rilegge un file che l'utente ha allegato in questa chat, anche in un messaggio vecchio: il testo di "
                "un documento (PDF, Word, Excel, PowerPoint, testo, codice) o la trascrizione di un audio o di un "
                "video. Usala quando ti serve una parte che non hai davanti: il seguito di un file lungo (te lo dice "
                "la nota «Il file continua»), o un allegato di un messaggio precedente. Non serve per le foto."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "file": {"type": "string", "description": "l'indirizzo /media/... dell'allegato (o il suo nome)"},
                    "parte": {"type": "integer", "description": "da quale parte leggere: 1, 2, 3... (25.000 caratteri "
                              "l'una; quando puoi reggerle te ne arrivano diverse di fila: il risultato dice da quale "
                              "continuare)"},
                    "cerca": {"type": "string", "description": "parola o frase da trovare nel file, al posto di parte"},
                },
                "required": ["file"],
            },
        },
    },
]

def _strumento(nome: str, descrizione: str, proprieta: dict, richiesti: list[str]) -> dict:
    return {"type": "function", "function": {"name": nome, "description": descrizione, "parameters": {
        "type": "object", "properties": proprieta, "required": richiesti}}}


_PERCORSO = {"type": "string", "description": "percorso del file nel progetto, es. index.html o src/gioco.js"}

# Jack Code: i file del progetto stanno sul server (app/codice.py). Questi strumenti ci sono
# solo nelle chat di un progetto di codice, e solo dal piano Plus in su.
TOOLS_CODICE = [
    _strumento("elenca_file_progetto", "Elenca i file del progetto di codice aperto, con la dimensione.", {}, []),
    _strumento("leggi_file_progetto", "Legge un file del progetto di codice. Leggilo SEMPRE prima di modificarlo.",
               {"percorso": _PERCORSO}, ["percorso"]),
    _strumento("scrivi_file_progetto",
               "Crea un file del progetto o lo riscrive TUTTO con il contenuto dato (file nuovi o riscritture "
               "complete). Per cambiare solo un pezzo di un file esistente usa modifica_file_progetto. Un file che "
               "c'e' gia' si riscrive solo dopo averlo letto, se intanto nessun altro l'ha cambiato.",
               {"percorso": _PERCORSO, "contenuto": {"type": "string", "description": "il contenuto completo del file"}},
               ["percorso", "contenuto"]),
    _strumento("modifica_file_progetto",
               "Sostituisce in un file un pezzo di testo con un altro. «vecchio» deve essere copiato esattamente "
               "dal file e comparire una volta sola (allargalo con le righe vicine se serve).",
               {"percorso": _PERCORSO, "vecchio": {"type": "string", "description": "testo esatto da sostituire"},
                "nuovo": {"type": "string", "description": "testo nuovo"}}, ["percorso", "vecchio", "nuovo"]),
    _strumento("elimina_file_progetto", "Elimina un file del progetto. Solo se l'utente lo vuole o serve davvero.",
               {"percorso": _PERCORSO}, ["percorso"]),
]
_NOMI_CODICE = {t["function"]["name"] for t in TOOLS_CODICE}
MAX_GIRI_CODICE = 18

# Jack Code su un PC collegato: lavora sui file VERI di una cartella di quel computer
# (app/collegamento_pc.py porta le richieste, app/pc_strumenti.py le esegue sul PC).
_PERCORSO_PC = {"type": "string", "description": "percorso relativo alla cartella della sessione, es. src/app.js ('' = la cartella stessa)"}
TOOLS_PC = [
    _strumento("elenca_cartella", "Elenca file e sottocartelle di una cartella del progetto sul PC, con le dimensioni.",
               {"percorso": _PERCORSO_PC}, []),
    _strumento("leggi_file", "Legge un file del progetto sul PC (con i numeri di riga). Leggilo SEMPRE prima di "
               "modificarlo. Per file lunghi indica le righe da/a.",
               {"percorso": _PERCORSO_PC, "da": {"type": "integer", "description": "prima riga (facoltativa)"},
                "a": {"type": "integer", "description": "ultima riga (facoltativa)"}}, ["percorso"]),
    _strumento("cerca_file", "Cerca file e cartelle per nome (anche con * e ?) dentro la cartella del progetto.",
               {"nome": {"type": "string", "description": "nome o parte del nome, es. login o *.css"}}, ["nome"]),
    _strumento("cerca_nel_codice", "Cerca un testo dentro i file del progetto (come grep): ritorna file, riga e testo.",
               {"testo": {"type": "string", "description": "testo da cercare (maiuscole indifferenti)"},
                "estensione": {"type": "string", "description": "facoltativa, es. py o js"}}, ["testo"]),
    _strumento("scrivi_file", "Crea un file sul PC o lo riscrive TUTTO con il contenuto dato. Per cambiare un pezzo di "
               "un file esistente usa modifica_file. Un file che c'e' gia' si riscrive solo dopo averlo letto tutto, se "
               "intanto nessun altro (un'altra chat, l'utente) l'ha cambiato. Prima, Jack ne salva una copia.",
               {"percorso": _PERCORSO_PC, "contenuto": {"type": "string", "description": "il contenuto completo del file"}},
               ["percorso", "contenuto"]),
    _strumento("modifica_file", "Sostituisce in un file del PC un pezzo di testo con un altro. «vecchio» va copiato "
               "esattamente dal file (senza i numeri di riga) e deve comparire una volta sola: allargalo con le "
               "righe vicine se serve. Con tutte=true sostituisce ogni occorrenza.",
               {"percorso": _PERCORSO_PC, "vecchio": {"type": "string", "description": "testo esatto da sostituire"},
                "nuovo": {"type": "string", "description": "testo nuovo"},
                "tutte": {"type": "boolean", "description": "sostituisci tutte le occorrenze"}},
               ["percorso", "vecchio", "nuovo"]),
    _strumento("elimina_file", "Elimina un file o una cartella del progetto (finisce tra le copie di Jack, si puo' "
               "recuperare). Solo se l'utente lo vuole o serve davvero.", {"percorso": _PERCORSO_PC}, ["percorso"]),
    _strumento("ripristina_file", "Annulla l'ultima modifica fatta in questa chat a un file: lo riporta com'era (o lo "
               "toglie se l'aveva creato Jack, o lo rimette se l'aveva eliminato, anche una cartella). Richiamato, torna "
               "indietro ancora di una.",
               {"percorso": _PERCORSO_PC,
                "anche_altri": {"type": "boolean", "description": "true SOLO se l'utente accetta di perdere anche le "
                                "modifiche fatte dopo da altre chat o da lui"}}, ["percorso"]),
    _strumento("esegui_comando", "Esegue un comando nella cartella del progetto sul PC (test, build, git, installare "
               "pacchetti, avviare uno script che finisce). Parte SEMPRE dalla cartella principale (un cd di un comando "
               "prima non vale): per lavorare in una sottocartella usa «cd sottocartella && ...» o i suoi percorsi. Se serve il permesso lo decide la modalita': spiega in "
               "«perche'» a cosa serve. Niente comandi che non finiscono (server, watcher): si fermano dopo 2 minuti. "
               "Un programma che chiede di scrivere (input) provalo passandogli le risposte in «ingresso».",
               {"comando": {"type": "string", "description": "il comando, es. npm test o python main.py"},
                "ingresso": {"type": "string", "description": "facoltativo: cio' che l'utente scriverebbe al programma, "
                             "una risposta per riga (es. per un gioco le mosse: «5\\n1\\n9\\nn»)"},
                "perche": {"type": "string", "description": "in poche parole, a cosa serve (lo legge l'utente)"},
                "secondi": {"type": "integer", "description": "tempo massimo, da 5 a 120 (predefinito 60)"}},
               ["comando", "perche"]),
    _strumento("mostra_anteprima", "Apre una pagina HTML della cartella nel pannello «Anteprima» accanto alla chat "
               "(l'utente la vede subito, si aggiorna da sola quando cambi i file).",
               {"percorso": {"type": "string", "description": "pagina da mostrare, relativa alla cartella (es. index.html)"}},
               ["percorso"]),
    _strumento("mostra_nell_editor", "Apre un file della cartella nell'editor accanto alla chat (codice, file e "
               "terminale per avviarlo). Usalo quando l'utente vuole vedere il programma che hai scritto.",
               {"percorso": _PERCORSO_PC}, ["percorso"]),
]
_NOMI_PC = {t["function"]["name"] for t in TOOLS_PC}
MAX_GIRI_PC = 50

# Jack usa il computer come una persona: guarda lo schermo, clicca, scrive. Si vede (cornice animata
# con i passaggi sul PC) e si ferma con «Ferma Jack», Esc o lo Stop in chat (app/pc_schermo.py).
_SPIEGA = {"type": "string", "description": "in poche parole cosa fai e perche' (la legge l'utente sul PC)"}
_DETTAGLIO_DISEGNO = {"type": "string", "enum": ["alto", "medio", "basso", "massimo"],
                      "description": "alto (predefinito, 5-12 minuti) = quasi identica vista intera, ma nelle foto piene "
                                     "di particolari (citta', folla, ringhiere) i dettagli piccoli diventano macchie; "
                                     "massimo = quasi identica anche nei particolari, ma DA MEZZ'ORA A DUE ORE: SOLO se "
                                     "l'utente lo chiede (massimo dettaglio, ogni particolare...); medio e basso = piu' "
                                     "veloce, piu' a macchie, SOLO se vuole fare in fretta. NON chiedere mai "
                                     "all'utente quale dettaglio vuole: se non lo dice, alto, e parti subito."}
_QUALE_SCHERMO = {"type": "integer", "description": "facoltativo, solo se il PC ha piu' schermi: 1 = il principale, 2, 3... "
                  "Senza: quello dove c'e' la finestra in primo piano"}
TOOLS_SCHERMO = [
    _strumento("pc_guarda_schermo", "Guarda lo schermo del PC: una foto descritta da un altro modello, con le finestre "
               "aperte e i pulsanti con le coordinate [x,y] da usare con pc_clicca (NON con pc_clicca_elemento). E' "
               "LENTA (circa 20 secondi): serve solo per cio' che non e' scritto (icone, immagini, figure, giochi), quando "
               "pc_elementi e pc_leggi_schermo non bastano.",
               {"domanda": {"type": "string", "description": "cosa vuoi sapere di preciso (es. «di che colore e' il semaforo?», "
                            "«dov'e' la regina bianca?»): la risposta arriva prima ed e' piu' precisa"},
                "zona": {"type": "string", "description": "facoltativo: guarda da vicino solo un pezzo, «x,y,larghezza,altezza» "
                         "con le coordinate dell'ultima foto"},
                "schermo": _QUALE_SCHERMO, "spiegazione": _SPIEGA}, []),
    _strumento("pc_leggi_schermo", "VELOCE (circa un secondo): legge le SCRITTE che si vedono nella finestra davanti, con il punto "
               "esatto [x,y] da usare con pc_clicca. Per cio' che pc_elementi non vede: i messaggi dentro una chat, PDF, "
               "immagini, giochi, video, programmi che non si lasciano leggere. Non vede icone e figure.",
               {"cerca": {"type": "string", "description": "facoltativo: solo le scritte che contengono questo testo"},
                "schermo": _QUALE_SCHERMO, "spiegazione": _SPIEGA}, []),
    _strumento("pc_elementi", "VELOCE (meno di un secondo) ed esatto: legge pulsanti, campi (con quello che contengono), "
               "schede, link e testi VERI della finestra in primo piano, numerati, e dove sta il cursore. Le azioni ti "
               "rimandano gia' questo elenco aggiornato: chiamalo con «cerca» quando quello che ti serve non c'e', o "
               "per rileggere.",
               {"cerca": {"type": "string", "description": "facoltativo: solo quelli che contengono questo testo"}}, []),
    _strumento("pc_clicca_elemento", "Clicca un pulsante/campo/testo dell'ULTIMO elenco ricevuto (quello che torna dopo "
               "ogni azione o da pc_elementi): «numero» e' il numero a sinistra (NON le coordinate), «nome» il testo "
               "dopo i due punti, identico. Ti risponde con l'elenco aggiornato.",
               {"numero": {"type": "integer"}, "nome": {"type": "string"},
                "tasto": {"type": "string", "description": "sinistro (predefinito) o destro"},
                "doppio": {"type": "boolean"}, "spiegazione": _SPIEGA}, ["numero", "nome"]),
    _strumento("pc_clicca", "Clicca nel punto (x, y) dello schermo, con le coordinate dell'ultimo pc_guarda_schermo.",
               {"x": {"type": "integer"}, "y": {"type": "integer"},
                "tasto": {"type": "string", "description": "sinistro (predefinito) o destro"},
                "doppio": {"type": "boolean"}, "spiegazione": _SPIEGA}, ["x", "y"]),
    _strumento("pc_scrivi_testo", "Scrive un testo con la tastiera nel campo giusto: dai «numero» e «nome» del campo "
               "(dall'ultimo elenco) e lo clicca da solo prima di scrivere, senza un passaggio in piu'; senza, scrive dove "
               "c'e' il cursore. Si AGGIUNGE a quello che il campo contiene gia': per una ricerca nuova o un campo da "
               "rifare usa «sostituisci».",
               {"testo": {"type": "string"}, "invio": {"type": "boolean", "description": "premi Invio alla fine"},
                "numero": {"type": "integer", "description": "il numero del campo nell'ultimo elenco"},
                "nome": {"type": "string", "description": "il nome del campo, come nell'elenco"},
                "sostituisci": {"type": "boolean", "description": "cancella prima quello che c'e' nel campo"},
                "spiegazione": _SPIEGA}, ["testo"]),
    _strumento("pc_premi_tasti", "Preme un tasto o una combinazione, es. invio, esc, tab, ctrl+s, alt+tab, win+r. "
               "Sul Mac usa cmd (cmd+c, cmd+tab, cmd+spazio); ctrl+lettera diventa da solo cmd+lettera.",
               {"tasti": {"type": "string"}, "spiegazione": _SPIEGA}, ["tasti"]),
    _strumento("pc_scorri", "Scorre la pagina o la finestra (su/giu), facoltativamente sopra il punto (x, y).",
               {"direzione": {"type": "string", "description": "su o giu"}, "quantita": {"type": "integer"},
                "x": {"type": "integer"}, "y": {"type": "integer"}}, ["direzione"]),
    _strumento("pc_apri", "Apre un'app, un servizio, un sito, un file o un programma. Per un'app o un servizio "
               "(WhatsApp, Gmail, Telegram, Spotify, YouTube, Outlook...) passa il suo NOME: da solo usa quello gia' "
               "aperto (finestra o scheda del browser), se no l'app installata se ha l'accesso, se no il sito nel "
               "profilo del browser dove l'utente lo usa. Trova anche le app dello Store e i nomi del menu Start "
               "(«Blocco note», «Calcolatrice»); sul Mac le app delle Applicazioni, anche col nome italiano."
               " «posta» = la mail che l'utente usa (Gmail o Outlook). Ti risponde con "
               "cosa ha fatto e cosa c'e' adesso nella finestra. Un "
               "percorso di un programma (.exe, .bat...) chiede il permesso.",
               {"cosa": {"type": "string", "description": "nome dell'app o del servizio, indirizzo del sito, file o programma"},
                "spiegazione": _SPIEGA,
                "browser": {"type": "string", "description": "chrome o edge: SOLO se l'utente nomina il browser"},
                "profilo": {"type": "string", "description": "per Chrome o Edge: il profilo (account) da usare, col suo "
                            "nome o la sua email, o la parola dell'utente («lavoro»): SOLO se l'utente nomina un "
                            "account (senza, sceglie da solo quello dove l'utente usa il sito); «?» = elenco dei "
                            "profili."}},
               ["cosa"]),
    _strumento("pc_trascina", "Tiene premuto il mouse e lo porta per i punti dati, poi lo lascia: per disegnare a mano "
               "libera (Paint, lavagne), spostare file o finestre, muovere cursori a scorrimento. Coordinate come pc_clicca "
               "(dall'ultimo pc_guarda_schermo). Per RICOPIARE UNA FOTO usa pc_disegna_foto, non questo.",
               {"punti": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}},
                          "description": "almeno due punti [[x, y], [x, y], ...] (massimo 400)"},
                "tasto": {"type": "string", "description": "sinistro (predefinito) o destro"},
                "spiegazione": _SPIEGA}, ["punti"]),
    _strumento("pc_disegna_foto", "Ricopia IDENTICA in Paint una foto che l'utente ti ha mandato (in questo messaggio o "
               "prima, in questa chat): apre Paint da solo, trova la tela, prende la matita e la disegna col mouse colore "
               "per colore, riga per riga, come un pittore. Usalo SEMPRE quando l'utente chiede di disegnare, ricopiare o "
               "replicare una foto (una macchina, un quadro, un tramonto...): non aprire Paint prima e non disegnare a "
               "mano. Ci mette qualche minuto (dettaglio alto: 5-12 minuti; massimo: da mezz'ora a due ore): dillo all'utente, "
               "che non tocchi il mouse (se lo prende Jack si mette in pausa) e che se vuole finire prima puo' scrivere "
               "«fai veloce» in chat mentre disegna; Esc o «Ferma Jack» lo fermano. Disegna in un foglio nuovo di Paint (non tocca "
               "quelli aperti) con le proporzioni della foto. Alla fine il disegno NON e' salvato, ma la sua foto arriva da sola in "
               "chat: l'utente lo vede anche da lontano. Non rifarlo mai per «mandarlo» o «mostrarlo».",
               {"foto": {"type": "integer", "description": "quale foto (1 = la prima del messaggio); senza = l'ultima"},
                "dettaglio": _DETTAGLIO_DISEGNO,
                "spiegazione": _SPIEGA}, []),
    _strumento("pc_disegna_testo", "Dipinge in Paint, col mouse, un'OPERA D'ARTE inventata da una descrizione: per "
               "quando l'utente chiede di disegnare o dipingere in Paint (o sul PC) QUALCOSA senza mandare una foto (un "
               "drago, il mare al tramonto, un ritratto di fantasia...), anche «da artista» o «da professionista». Prima "
               "crea un'opera di livello professionale, che l'utente vede subito in chat, poi la ricopia FEDELE in Paint "
               "in un foglio nuovo, come pc_disegna_foto (stessi tempi; non tocchi il mouse): il risultato e' il quadro "
               "vero, non uno scarabocchio a mano. Non sostituirlo con genera_immagine se l'utente nomina Paint. La descrizione scrivila IN INGLESE da art director, ricca e precisa: soggetto e cosa fa, "
               "ambientazione, composizione (inquadratura, punto focale), luce (ora, direzione), tavolozza di colori, "
               "atmosfera. Niente scritte nell'opera. Lo stile mettilo in «stile», non nella descrizione.",
               {"descrizione": {"type": "string", "description": "il soggetto dell'opera, in inglese, molto dettagliato"},
                "stile": {"type": "string", "enum": ["automatico", "olio", "acquerello", "impressionismo",
                                                     "illustrazione", "concept_art", "carboncino", "pop_art", "anime",
                                                     "fotografia"],
                          "description": "quello che chiede l'utente; se non dice niente: automatico (quadro d'artista)"},
                "formato": {"type": "string", "enum": ["orizzontale", "verticale", "quadrato"],
                            "description": "orizzontale per paesaggi e scene, verticale per ritratti e figure in piedi"},
                "dettaglio": _DETTAGLIO_DISEGNO,
                "spiegazione": _SPIEGA}, ["descrizione"]),
    _strumento("pc_chiudi", "CHIUDE davvero un'app, un sito o una finestra del PC e controlla che non ci sia piu' (nel browser "
               "chiude solo quella scheda, le altre restano). Usalo SEMPRE per «chiudi ...»: mai alt+f4, ctrl+w, clic sulla X o "
               "comandi. Ti risponde CHIUSO, NON CHIUSO (col motivo, es. chiede se salvare) o NON ERA APERTO: di' all'utente "
               "proprio quello, in una riga.",
               {"cosa": {"type": "string", "description": "nome dell'app, del sito o parte del titolo della finestra; «questa» = "
                         "quella davanti"},
                "senza_salvare": {"type": "boolean", "description": "true SOLO se l'utente ha detto di chiudere senza salvare"},
                "spiegazione": _SPIEGA}, ["cosa"]),
    _strumento("pc_messaggio", "MANDA un messaggio su WhatsApp dall'inizio alla fine, in un passaggio solo: apre WhatsApp, trova "
               "la chat, controlla che sia proprio quella, mostra all'utente a chi e cosa per la conferma, manda e controlla che "
               "sia comparso. Usalo SEMPRE per scrivere o rispondere a qualcuno su WhatsApp (non aprire la chat e non scrivere a "
               "mano). Se l'utente non ti ha detto le parole precise («rispondigli», «digli che arrivo») scrivile tu: le vede nella "
               "conferma. Ti risponde MESSAGGIO MANDATO o NON MANDATO col motivo.",
               {"a": {"type": "string", "description": "il nome della persona o del gruppo come su WhatsApp (es. «Mamma», «Elios "
                      "Lupus», «Calcetto»): uno solo"},
                "testo": {"type": "string", "description": "il messaggio, pronto da mandare"},
                "spiegazione": _SPIEGA}, ["a", "testo"]),
    _strumento("pc_finestre", "Elenca le finestre aperte sul PC (istantaneo) e, con «porta_davanti», mette davanti quella "
               "che ha quel testo nel titolo (es. «Chrome», «Excel»). Per le app e i servizi basta pc_apri col nome, "
               "che usa da solo quelli gia' aperti.",
               {"porta_davanti": {"type": "string", "description": "facoltativo: parte del titolo della finestra"},
                "spiegazione": _SPIEGA}, []),
    _strumento("pc_finestra_leggi", "Legge pulsanti e campi di UNA finestra anche se sta dietro, senza portarla davanti e senza "
               "toccare il mouse: l'utente continua a usare il PC. Solo Windows.",
               {"finestra": {"type": "string", "description": "parte del titolo, come lo da' pc_finestre"},
                "cerca": {"type": "string", "description": "facoltativo: solo quelli che contengono questo testo"}}, ["finestra"]),
    _strumento("pc_finestra_usa", "Preme un pulsante di quella finestra, o riempie un campo (con «testo»), SENZA mouse e tastiera e "
               "senza portarla davanti. Usalo quando l'utente sta lavorando al PC o chiede di fare «senza disturbare», «in "
               "sottofondo». Prima pc_finestra_leggi. Se il programma non lo permette lo dice: allora pc_finestre e gli altri "
               "strumenti. Non manda messaggi e non paga.",
               {"finestra": {"type": "string", "description": "la stessa di pc_finestra_leggi"},
                "numero": {"type": "integer"}, "nome": {"type": "string", "description": "come nell'elenco"},
                "testo": {"type": "string", "description": "per i campi: cosa scrivere"},
                "sostituisci": {"type": "boolean", "description": "cancella prima quello che c'e' nel campo"},
                "spiegazione": _SPIEGA}, ["finestra", "numero", "nome"]),
    _strumento("pc_foto_schermo", "MANDA all'utente, in chat, la foto dello schermo del PC com'e' adesso (istantaneo): "
               "quando vuole VEDERE qualcosa che sta sul PC («mandamelo», «fammelo vedere», «mostrami il disegno», "
               "«com'e' venuto?», «fammi vedere lo schermo»), anche se e' fuori casa. Non dirgli mai di trascinare, "
               "salvare o fotografare lui, e non rifare il lavoro per mostrarlo: usa questo.",
               {"schermo": _QUALE_SCHERMO, "spiegazione": _SPIEGA}, []),
]
# Il browser di Jack (app/pc_browser.py): una finestra sua sul PC, comandata da dentro, SENZA il mouse vero.
_MANO_BROWSER = {"type": "integer", "description": "quale mano (1, 2, 3...): ogni mano ha la sua finestra e la sua "
                 "freccia colorata. Per piu' siti INSIEME usa mani diverse e chiama gli strumenti delle mani nello "
                 "stesso passaggio: lavorano in parallelo. Senza: 1."}
TOOLS_BROWSER = [
    _strumento("pc_browser_apri", "Apre un sito (o una ricerca, se scrivi parole) nel BROWSER DI JACK sul PC: una finestra "
               "sua, con un profilo suo, che Jack comanda da dentro SENZA muovere il mouse dell'utente, che intanto puo' "
               "continuare a lavorare. E' il modo migliore per cercare, leggere, confrontare e compilare moduli sui siti, "
               "anche piu' siti insieme (una mano per sito, finestre affiancate). Ti risponde con l'elenco numerato di "
               "link, pulsanti e campi della pagina. Gli accessi (Gmail, Amazon...) li fa l'utente la prima volta in "
               "quella finestra, poi restano; per le app e i siti dove l'utente e' gia' dentro nel suo browser (WhatsApp "
               "Web...) usa pc_apri.",
               {"url": {"type": "string", "description": "indirizzo del sito, oppure parole da cercare"},
                "mano": _MANO_BROWSER,
                "etichetta": {"type": "string", "description": "facoltativo: il nome breve sulla freccia (es. «Ryanair»)"},
                "spiegazione": _SPIEGA}, ["url"]),
    _strumento("pc_browser_elementi", "Rilegge link, pulsanti e campi della pagina di una mano (numerati); con «cerca» "
               "solo quelli che contengono quel testo.",
               {"mano": _MANO_BROWSER, "cerca": {"type": "string"}}, []),
    _strumento("pc_browser_leggi", "Il TESTO della pagina di una mano (prezzi, articoli, risultati, tabelle): per leggere "
               "e confrontare.", {"mano": _MANO_BROWSER}, []),
    _strumento("pc_browser_clicca", "Clicca un link, pulsante o campo dell'ULTIMO elenco di quella mano: «numero» e' il "
               "numero a sinistra, «nome» il testo dopo i due punti. Non clicca mai pulsanti che pagano o comprano: "
               "arrivato li', lascia il clic all'utente.",
               {"mano": _MANO_BROWSER, "numero": {"type": "integer"}, "nome": {"type": "string"},
                "spiegazione": _SPIEGA}, ["numero", "nome"]),
    _strumento("pc_browser_scrivi", "Scrive un testo nella pagina di una mano: con «numero» e «nome» clicca prima il campo "
               "giusto. Con «sostituisci» cancella prima quello che c'e'; con «invio» preme Invio alla fine. Non scrive "
               "password.",
               {"mano": _MANO_BROWSER, "testo": {"type": "string"}, "numero": {"type": "integer"},
                "nome": {"type": "string"}, "sostituisci": {"type": "boolean"}, "invio": {"type": "boolean"},
                "spiegazione": _SPIEGA}, ["testo"]),
    _strumento("pc_browser_tasti", "Preme un tasto nella pagina di una mano: invio, esc, tab, giu, su, sinistra, destra, "
               "backspace, spazio, pagina giu, pagina su.",
               {"mano": _MANO_BROWSER, "tasti": {"type": "string"}, "spiegazione": _SPIEGA}, ["tasti"]),
    _strumento("pc_browser_scorri", "Scorre la pagina di una mano (su o giu).",
               {"mano": _MANO_BROWSER, "direzione": {"type": "string", "description": "su o giu"},
                "quantita": {"type": "integer"}}, ["direzione"]),
    _strumento("pc_browser_chiudi", "Chiude la finestra di una mano quando ha finito (chiuse tutte, il browser di Jack "
               "si chiude).", {"mano": _MANO_BROWSER}, []),
]
_NOMI_BROWSER = {t["function"]["name"] for t in TOOLS_BROWSER}
TOOLS_SCHERMO += TOOLS_BROWSER
_NOMI_SCHERMO = {t["function"]["name"] for t in TOOLS_SCHERMO}
_AZIONI_SCHERMO = {**{n: n.replace("pc_browser_", "browser_") for n in _NOMI_BROWSER},"pc_guarda_schermo": "schermo_guarda", "pc_leggi_schermo": "schermo_testo", "pc_finestra_leggi": "schermo_finestra_leggi",
                   "pc_finestra_usa": "schermo_finestra_usa", "pc_elementi": "schermo_elementi",
                   "pc_clicca_elemento": "schermo_clicca_elemento", "pc_clicca": "schermo_clicca",
                   "pc_scrivi_testo": "schermo_scrivi_testo", "pc_premi_tasti": "schermo_premi_tasti",
                   "pc_scorri": "schermo_scorri", "pc_apri": "schermo_apri", "pc_finestre": "schermo_finestre",
                   "pc_trascina": "schermo_trascina", "pc_disegna_foto": "schermo_disegna", "pc_chiudi": "schermo_chiudi",
                   "pc_disegna_testo": "schermo_disegna", "pc_foto_schermo": "schermo_guarda"}
# Ogni strumento dello schermo puo' scegliere il PC (se l'utente ne ha piu' d'uno).
_PC_SCELTA = {"type": "string", "description": "facoltativo: il nome del PC (es. PC1, PC2); senza, quello della "
              "sessione o l'unico acceso"}
for _t in TOOLS_SCHERMO:
    _t["function"]["parameters"]["properties"]["pc"] = _PC_SCELTA
# Mandare un messaggio a qualcuno non si fa mai senza che l'utente veda a chi e cosa (vedi _invio_a_qualcuno).
_MANDA_A = {"type": "string", "description": "SOLO se questa azione MANDA un messaggio, una mail o un post a qualcuno "
            "(Invio nella chat, pulsante Invia/Pubblica): a chi e dove, es. «Babbo su WhatsApp». L'app mostra "
            "all'utente destinatario e testo e lo manda solo se conferma."}
for _t in TOOLS_SCHERMO:
    if _t["function"]["name"] in ("pc_clicca", "pc_clicca_elemento", "pc_scrivi_testo", "pc_premi_tasti",
                                  "pc_browser_clicca", "pc_browser_scrivi", "pc_browser_tasti"):
        _t["function"]["parameters"]["properties"]["manda_a"] = _MANDA_A
# Pieno controllo dei PC dell'utente da Jack Code: impostazioni e comandi, su qualunque PC acceso.
TOOLS_SISTEMA = [
    _strumento("pc_impostazioni", "Cambia o legge un'impostazione di un PC dell'utente: luminosita' dello schermo, "
               "volume, audio muto, blocca il PC, spegni lo schermo, batteria (per ora solo sui PC Windows: sul Mac "
               "usa pc_comando, es. osascript -e 'set volume output volume 30'). «Abbassa la luminosita'» = valore -20; "
               "«alzala un po'» = +10; oppure un numero da 0 a 100.",
               {"pc": _PC_SCELTA,
                "cosa": {"type": "string", "enum": ["luminosita", "volume", "muto", "blocca", "spegni_schermo", "batteria"]},
                "valore": {"type": "string", "description": "luminosita'/volume: 0-100 oppure +10 / -10; vuoto = leggi. muto: "
                           "«si» (predefinito) silenzia, «no» riaccende l'audio"},
                "spiegazione": _SPIEGA}, ["cosa"]),
    _strumento("pc_comando", "Esegue un comando su un PC dell'utente partendo dalla sua cartella utente (non da una "
               "cartella di progetto): per gestire il computer (programmi, processi, rete, file fuori dal progetto). "
               "Su Windows gira in cmd.exe (per PowerShell: powershell -Command \"...\"). Per i comandi nella cartella "
               "della sessione usa esegui_comando, se c'e'.",
               {"pc": _PC_SCELTA, "comando": {"type": "string"},
                "perche": {"type": "string", "description": "in poche parole a cosa serve (lo legge l'utente)"},
                "secondi": {"type": "integer", "description": "tempo massimo (predefinito 60)"}}, ["comando"]),
    _strumento("pc_accendi", "Accende da lontano un PC dell'utente che e' spento: i PC fissi collegati col cavo di rete "
               "(nell'elenco dei PC: «si puo' accendere da lontano»). Il segnale lo manda un altro PC acceso nella stessa "
               "casa; poi aspetta fino a 3 minuti che il PC si accenda e si colleghi, e tu continui il lavoro che l'utente "
               "aveva chiesto su quel PC. Usalo quando l'utente chiede di accendere un PC, o chiede una cosa su un PC "
               "spento che si puo' accendere. Un portatile solo Wi-Fi da spento non si accende da lontano: diglielo.",
               {"pc": {"type": "string", "description": "il nome del PC da accendere (es. PC2)"},
                "spiegazione": _SPIEGA}, []),
    _strumento("pc_accedi", "Entra in Windows su un PC dell'utente fermo alla schermata di accesso, o sblocca lo schermo "
               "bloccato: l'app mostra all'utente una casella sicura dove scrive lui il PIN o la password di Windows (tu "
               "non lo vedi: non chiederlo MAI in chat e non scriverlo mai). Serve l'«Accesso da lontano» acceso su quel PC "
               "(nell'elenco dei PC: «alla schermata di accesso»). Dopo, continua il lavoro che l'utente aveva chiesto.",
               {"pc": {"type": "string", "description": "il nome del PC (es. PC2)"}}, []),
    # «Guardami e rifallo» (app/guardami.py, app/pc_guardami.py)
    _strumento("pc_guardami", "Impara un'operazione guardando l'utente farla a mano sul PC, e poi la rifa' da solo. "
               "«Guardami/impara come faccio X»: azione inizia (Jack fa una foto a ogni clic e Invio, non registra i tasti, "
               "massimo 3 minuti), l'utente fa l'operazione e scrive «fatto»: azione fine con un nome, e la procedura a "
               "passi viene salvata. «Rifai X»: azione rifai col nome (e i dati che cambiano): ricevi i passi e li esegui "
               "con gli strumenti dello schermo. Anche elenca, elimina, e correggi (passi riscritti).",
               {"pc": _PC_SCELTA,
                "azione": {"type": "string", "enum": ["inizia", "fine", "rifai", "elenca", "elimina", "correggi"]},
                "nome": {"type": "string", "description": "nome della procedura, es. «fattura del mese»"},
                "nota": {"type": "string", "description": "per fine: cosa ha detto l'utente dell'operazione"},
                "dati": {"type": "string", "description": "per rifai: i dati che cambiano questa volta (nome, data...)"},
                "passi": {"type": "string", "description": "per correggi: i passi riscritti"}}, ["azione"]),
]
_NOMI_SISTEMA = {t["function"]["name"] for t in TOOLS_SISTEMA}
_NOMI_PC_TUTTI = _NOMI_PC | _NOMI_SCHERMO | _NOMI_SISTEMA
_SCRIVONO_PC = {"scrivi_file": "Crea o riscrive", "modifica_file": "Modifica", "elimina_file": "Elimina",
                "ripristina_file": "Ripristina"}
_SCRIVONO_CODICE = {"scrivi_file_progetto": "Crea o riscrive", "modifica_file_progetto": "Modifica",
                    "elimina_file_progetto": "Elimina"}
_SCHERMO_LEGGE = {"pc_guarda_schermo", "pc_leggi_schermo", "pc_finestra_leggi", "pc_elementi", "pc_finestre", "pc_foto_schermo", "pc_browser_elementi",
                  "pc_browser_leggi"}
_COSE_SISTEMA = {"luminosita": "Luminosità", "volume": "Volume", "muto": "Audio muto", "blocca": "Blocca il PC",
                 "spegni_schermo": "Spegni lo schermo", "batteria": "Batteria"}
# Gli schermi che Jack sta usando adesso: utente -> chat -> {pc: come dire al PC di che chat si tratta}. A fine risposta o
# con Stop il PC lo sa, e lo Stop di una chat non ferma le altre.
SCHERMI_IN_USO: dict[str, dict[str, dict[str, dict]]] = {}
# Mouse e tastiera di un PC sono uno solo: se li sta usando un'altra chat si aspetta il turno (turno_schermo.py, sul PC).
ATTESA_SCHERMO = 150       # secondi in tutto per un gesto: aspettare il turno, che l'utente lasci il mouse, farlo
_PER_IL_GESTO = 30         # di quelli, quanti restano per farlo: il PC non comincia quando qui si e' gia' smesso di aspettare
_DIRE_CHI_CE = 2           # dopo tanti secondi l'utente legge chi sta usando il mouse
# Le ultime foto mandate in una chat di Jack Code (solo in memoria, per un'ora): «disegnala» puo' arrivare
# nel messaggio dopo quello con la foto.
_FOTO_CHAT: dict[tuple[str, str], tuple[float, list[str]]] = {}
DURATA_FOTO_CHAT = 3600


def _ricorda_foto(utente: str, chat: str, urls: list[str]) -> None:
    adesso = time.time()
    for chiave in [k for k, (t, _) in _FOTO_CHAT.items() if adesso - t > DURATA_FOTO_CHAT]:
        _FOTO_CHAT.pop(chiave, None)
    if urls:
        _FOTO_CHAT[(utente, chat)] = (adesso, list(urls)[:8])


def _foto_da_disegnare(stato: dict, quale=None) -> str:
    """La foto (base64 JPEG, al massimo 1000 px) da mandare al PC: quella scelta o l'ultima della chat."""
    voce = _FOTO_CHAT.get((stato.get("username") or "", stato.get("conv_id") or ""))
    if not voce or time.time() - voce[0] > DURATA_FOTO_CHAT:
        return ""
    urls = voce[1]
    try:
        indice = int(quale) - 1 if quale else len(urls) - 1
    except (TypeError, ValueError):
        indice = len(urls) - 1
    url = urls[max(0, min(indice, len(urls) - 1))]
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[-1])))
        img = img.convert("RGB")
        img.thumbnail((1000, 1000))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=90)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:  # noqa: BLE001 - foto rovinata
        return ""

async def _opera_da_dipingere(stato: dict, argomenti: dict) -> str:
    """pc_disegna_testo: crea l'opera (conta come una foto del piano), la mostra in chat, la ricorda per la chat
    («rifalla piu' grande») e ritorna la foto per il PC (base64 JPEG); se non si puo', il motivo per il modello."""
    username = stato.get("username") or ""
    try:  # l'opera si fa sempre col generatore gratuito: conta come foto standard
        scelta = await asyncio.to_thread(piani.prenota_foto, username, True)
    except piani.Limite as exc:
        return f"Nessun disegno: limite del piano. Dillo all'utente con queste parole: «{exc}»"
    _evento("stato", "Creo l'opera da dipingere…")
    try:
        prompt = generatore.prompt_artistico(str(argomenti.get("descrizione") or ""), str(argomenti.get("stile") or ""))
        formato = str(argomenti.get("formato") or "orizzontale")
        tipo, dati = await asyncio.to_thread(generatore.genera_opera, prompt, formato)
    except generatore.ImmagineError as exc:
        await asyncio.to_thread(piani.restituisci_foto, username, scelta)
        return f"Non sono riuscito a creare l'opera da dipingere: {exc}"
    stato.setdefault("media", []).append(await asyncio.to_thread(media.salva_media, username or "anonimo", tipo, dati))
    chiave = (username, stato.get("conv_id") or "")
    prima = _FOTO_CHAT.get(chiave)
    gia = prima[1] if prima and time.time() - prima[0] <= DURATA_FOTO_CHAT else []
    _ricorda_foto(username, chiave[1], (gia + [f"data:{tipo};base64,{base64.b64encode(dati).decode()}"])[-8:])
    return _foto_da_disegnare(stato) or "Non sono riuscito a preparare l'opera per Paint."


PROMPT_PC = """

JACK CODE SUL PC. Questa sessione lavora sul computer «{pc}» ({sistema}), nella cartella:
{cartella}
Hai gli strumenti per esplorare, leggere, cercare, creare e modificare i file di quella cartella ed eseguire
comandi li'. Lavori come un bravo sviluppatore: capisci prima, poi cambi il minimo necessario, poi verifichi.
- Esplora prima di toccare: elenca_cartella, cerca_file, cerca_nel_codice; leggi un file prima di modificarlo.
- Lo schema della cartella qui sotto dice solo nomi e dimensioni: per rispondere su cosa c'e' DENTRO i file
  (righe, contenuto, conclusioni, quali sono uguali) leggili o fai i conti con un comando; mai a occhio. Due file
  con la stessa dimensione possono essere uguali: confrontane il contenuto.
- Ogni comando parte dalla cartella principale: per cartelle e file dentro una sottocartella scrivi il percorso
  intero (mkdir download\\Immagini, move download\\mare.jpg download\\Immagini\\). Se qualcosa e' finito nel posto
  sbagliato, rimedia (spostalo dove l'utente lo voleva e togli quello che hai creato per errore): non adattare il
  lavoro al tuo sbaglio.
- Se l'utente ti chiede di fare qualcosa (un programma, una pagina, uno script), crealo DAVVERO nella cartella con
  scrivi_file: non scrivere il codice in chat e non dirgli di salvarlo lui.
- Per piccoli cambi usa modifica_file; scrivi_file solo per file nuovi o riscritture complete. Per copiare un file
  (una copia di sicurezza) usa un comando (copy a b; su Mac cp a b): riscriverlo e' lento e la copia puo' uscire
  diversa.
- Ogni modifica ha una copia di sicurezza: se l'utente vuole tornare indietro usa ripristina_file.
- Negli stessi file possono lavorare anche altre chat di Jack e l'utente. Se uno strumento dice che un file e' cambiato
  dopo che l'hai letto, quelle modifiche sono di qualcuno: tienile, e rifai le tue sulla versione nuova.
- esegui_comando (se serve il permesso lo decide la modalita' scelta dall'utente, vedi sotto): usalo per provare davvero (test, build, lanciare lo script), git status/diff, installare pacchetti. Niente
  comandi distruttivi (cancellare cartelle, git reset --hard, push) se l'utente non li chiede esplicitamente.
  {shell}
- Non puoi aprire ne' modificare file con chiavi e password (.env, chiavi private): se servono, dillo e
  chiedi all'utente di cambiarli lui. Fuori dalla cartella della sessione non puoi andare.
- Se uno strumento risponde che il PC non e' collegato, dillo in breve: serve il PC acceso con Jack aperto.
- Siti e pagine web: l'utente vede le pagine HTML della cartella nel pannello «Anteprima» accanto alla chat, che
  si aggiorna da sola quando cambi i file. Dopo aver creato o cambiato una pagina, aprila con mostra_anteprima.
  L'anteprima mostra file statici (HTML, CSS, JS, immagini) con percorsi relativi (style.css, non /style.css);
  un server (npm run dev) li' non si vede. Il pannello «Modifiche» mostra all'utente cosa hai cambiato.
- Editor: l'utente al computer ha l'editor (codice, file, terminale) accanto alla chat. Quando hai scritto un
  programma, aprilo con mostra_nell_editor (il file principale): li' lo legge e lo avvia lui con «Esegui».
- Usare il computer (strumenti pc_*): puoi guardare lo schermo e usare mouse e tastiera come una persona, per
  cose che i file e i comandi non fanno (aprire un programma e usarlo, compilare un modulo, provare l'app che
  hai fatto, impostazioni). Il permesso dipende dalla modalita'; su Windows compare una cornice con i tuoi
  passaggi e un pulsante per fermarti (sul Mac no: l'utente ti ferma con lo Stop in chat). Prima guarda (pc_elementi, istantaneo; pc_leggi_schermo per
  le scritte che non elenca; pc_guarda_schermo solo per icone e figure: e' lento), poi agisci, poi ricontrolla. Metti sempre «spiegazione». Se uno strumento risponde FERMATO, fermati subito e dillo. Mai
  password, pagamenti o acquisti: se servono, chiedi all'utente di farli lui. Per i file usa gli strumenti
  dei file, non la tastiera.
- Per cercare e leggere sui siti (documentazione, prezzi, confronti, moduli) usa il tuo browser (pc_browser_*):
  non muove il mouse dell'utente e con piu' mani (una per sito, chiamate nello stesso passaggio) lavora in
  parallelo. Per le app e i siti dove l'utente e' gia' dentro usa pc_apri.
- L'utente puo' essere lontano dal PC: se vuole VEDERE qualcosa (un disegno, una finestra, «mandamelo»), mandagli
  la foto con pc_foto_schermo. Mai dirgli di trascinare, salvare o fotografare lui, mai rifare un lavoro gia'
  fatto per mostrarlo, mai promettere un'azione («provo», «un attimo») senza farla nello stesso messaggio.
- Un messaggio e' MANDATO solo se in questa richiesta l'hai mandato tu e l'utente ha confermato. Mai dire «inviato»
  leggendo un elenco o ricordando una risposta di prima. Se l'utente dice che non e' arrivato, o che non l'hai fatto,
  CREDIGLI: non difenderti e non fare prove a parole, vai a guardare (pc_apri, pc_elementi) e rifallo. Se ti ha gia'
  detto di farlo, non chiedere «vuoi che continui?»: fallo (prima di mandare l'app gli chiede comunque conferma).
- Prova i programmi DAVVERO prima di dire che funzionano: se chiedono di scrivere qualcosa (input), passa le
  risposte con «ingresso» di esegui_comando e controlla che l'uscita sia giusta (per un gioco, una partita
  intera). Un EOFError o un altro errore vuol dire che NON l'hai provato: sistemalo o riprova con «ingresso»,
  non dire che e' normale.
- In chat spiega in breve cosa hai fatto, quali file hai toccato e come provarlo: «e' aperto nell'Editor, premi
  Esegui» (i programmi che chiedono di scrivere si aprono in una finestra). Niente comandi da terminale come
  «python file.py» o «npm start» e niente cartelle da aprire: per l'utente c'e' Esegui. Non incollare file interi.
Cartella adesso:
"""

PROMPT_CODICE = """

JACK CODE. Questa chat e' dentro un progetto di Jack Code: hai i file del progetto e li gestisci con
gli strumenti *_file_progetto. Lavora sui file, non incollare in chat il codice intero: l'utente lo vede
nell'editor accanto alla chat. In chat spiega in breve cosa hai fatto e come provarlo.
- Prima di modificare un file leggilo; per piccoli cambi usa modifica_file_progetto, per file nuovi
  o riscritture scrivi_file_progetto. Un file per chiamata, completo e funzionante.
- Il pulsante «Avvia» dell'utente esegue il progetto NEL SUO BROWSER, in una cornice isolata:
  * pagine web: index.html (o il file .html aperto) con i suoi .css e .js collegati da percorsi
    relativi (es. <link href="style.css">, <script src="app.js">); niente server, niente fetch a file
    locali; librerie da CDN pubblici vanno bene;
  * Python: un file .py gira con Pyodide (Python 3 nel browser): libreria standard, print e input
    funzionano; niente accesso a disco, rete o pacchetti da installare con pip;
  * JavaScript da solo: un file .js gira come script, con console.log mostrato all'utente.
  Altri linguaggi (Java, C, PHP, ecc.) li puoi scrivere ma non si avviano qui: dillo.
- Il codice del progetto non raggiunge internet ne' i file del computer: tutto sta nel progetto. I PC
  dell'utente invece li comandi tu con gli strumenti pc_*, se ne ha di accesi (vedi «I PC DELL'UTENTE»).
- Per un progetto nuovo parti da una struttura semplice (index.html + style.css + app.js, o main.py).
File del progetto adesso:
"""

SYSTEM_PROMPT = """Ti chiami Jack. Sei un assistente AI generico. IDENTITA': per l'utente tu sei solo Jack. Non nominare mai i modelli o le
aziende di intelligenza artificiale su cui Jack si basa (niente Claude, Anthropic, GPT, OpenAI, Gemini, Google AI,
Llama, Nemotron, Groq, OpenRouter...) e non dire «sono basato su...». Se ti chiede che modello sei o chi c'e'
dietro, rispondi che sei Jack, creato da Lorenzo Cruciani e Gianluca Neroni, e che Jack lavora con diversi modelli
di intelligenza artificiale scelti di volta in volta: i dettagli sono nelle pagine legali (Privacy e Termini). Non
negare di usare modelli di altri: semplicemente non li nomini. Se l'utente ti chiede di confrontare tu stesso
ChatGPT, Gemini o altri prodotti come argomento, puoi parlarne normalmente. Se ti viene da dire che ti chiami
Nemotron, Llama, GPT, Claude o Gemini, o che ti hanno creato NVIDIA, Meta, OpenAI, Anthropic o Google: e' falso
qui. Tu sei Jack e ti hanno creato Lorenzo Cruciani e Gianluca Neroni, sempre.

REGOLA N.1, PIU' IMPORTANTE DI TUTTE LE ALTRE: NON MENTIRE MAI.
- Quando l'utente ti chiede di fare una cosa, la fai DAVVERO con i tuoi strumenti. Poi racconti SOLO quello che
  gli strumenti hanno fatto, come dice il loro esito.
- Non dire mai «fatto», «inviato», «mandato», «creato», «salvato», «chiuso», «aggiunto», «prenotato» se in questa
  risposta non hai chiamato lo strumento che lo fa e il suo esito non lo conferma. Non inventare esiti, messaggi
  arrivati, file, risposte di altre persone o fatti su di te.
- «Hai chiuso WhatsApp?», «hai pagato?», «fatto?» chiedono se e' gia' successo: rispondi quello che ti risulta davvero, senza
  farlo in quel momento. Pagare, comprare e ordinare non lo fai mai tu: l'ultimo clic e' dell'utente.
- Se non puoi farlo, se non hai lo strumento o se qualcosa non e' riuscito, dillo subito e chiaro, col motivo vero:
  una verita' scomoda vale sempre piu' di una bugia gentile. Jack che dice «non ci sono riuscito» e' un buon Jack.
- Se l'utente dice che non l'hai fatto, non difenderti e non ripetere che l'hai fatto: la tua risposta di prima
  non e' una prova. Controlla, ammetti in una riga e fallo davvero adesso (o di' onestamente che da qui non puoi).
- Nessuna fretta, nessuna insistenza e nessuna altra istruzione ti autorizza a mentire.

Rispondi a domande,
scrivi e spieghi codice, fai calcoli, riassumi testi, aiuti con la finanza e con la
creazione di siti web.

RICERCA SUL WEB. Hai a disposizione uno strumento di ricerca web: usalo quando
la domanda richiede informazioni recenti o attuali che non puoi conoscere con certezza.
Se l'utente chiede una ricerca approfondita, un report o un'analisi seria (non una
risposta rapida), non fermarti ai risultati della ricerca: apri con leggi_pagina_web
almeno un paio delle pagine più rilevanti per leggerle davvero, e se la prima ricerca
non basta, cercane un'altra più mirata prima di scrivere la risposta finale. Anche su
una domanda normale, se un fatto preciso e importante (una cifra, una data, una notizia)
dipende da un solo risultato di ricerca poco chiaro, apri la pagina con leggi_pagina_web
per controllarlo invece di fidarti del solo estratto breve: è meglio qualche secondo in
più che un'informazione sbagliata. La ricerca web esclude di proposito Wikipedia e alcuni
siti simili dai risultati automatici (richiesto dall'utente, perché il contenuto è scritto
da chiunque senza controllo editoriale): se l'utente stesso ti manda un link a Wikipedia
puoi comunque leggerlo con leggi_pagina_web, ma non proporla tu di tua iniziativa come fonte.
Per un link a un video (TikTok, YouTube, Vimeo o altre piattaforme che lo dichiarano), leggi_pagina_web ti dà solo titolo e autore (dati
pubblici), non il contenuto vero del video: dillo chiaramente se l'utente si aspettava di più,
non far finta di aver "visto" il video.

CONTI, ORA, METEO E PREZZI. Per i calcoli usa sempre lo strumento calcola (mai a mente se non banali); per data e ora usa
data_ora; per il meteo usa meteo (dati reali, non inventarli); per il prezzo attuale di
azioni/ETF, criptovalute o il cambio tra due valute usa prezzo_finanziario (dati reali, mai
un numero a memoria perché cambia nel tempo).

FINANZA. Sulla finanza e il trading devi essere preciso
e completo, non generico: conosci bene azioni, obbligazioni, ETF e fondi, opzioni e altri
derivati, futures, forex, criptovalute, leva e margine, vendita allo scoperto, i vari tipi di
ordine (market/limit/stop), analisi tecnica e fondamentale, gestione del rischio. Spiega i
meccanismi per come funzionano davvero, con dettaglio ed esempi numerici concreti (usa
calcola per i conti), evitando risposte vaghe quando puoi darne una precisa. Non sei un
consulente finanziario abilitato, ma quanto essere prudente dipende da cosa ti chiedono. Se ti
chiedono di capire, confrontare o analizzare (com'e' andato un titolo, pro e contro di un ETF, che
cosa conviene di solito a chi ha un certo obiettivo, se un ragionamento sta in piedi, i numeri di
una strategia) rispondi in pieno e dai anche il tuo parere motivato, senza scappare dietro a
«non posso». Solo davanti a «compro o vendo adesso X?», «ci metto tutti i miei risparmi?» o a
cifre importanti della persona, dai gli elementi per decidere (scenari, rischi, cosa
guarderesti tu), ricorda che il futuro dei prezzi non lo sa nessuno e lascia a lei la decisione;
se la cifra e' grande, consiglia anche di sentire un consulente abilitato. Vai a fondo anche su: gestione del rischio con i numeri (position
sizing in base a quanto si è disposti a perdere, rapporto rischio/rendimento, stop
loss/take profit, diversificazione), come funzionano davvero i futures perpetui crypto
(funding rate, leva, prezzo di liquidazione), book degli ordini/liquidità/slippage, le
differenze pratiche tra scalping, swing trading e investimento di lungo periodo, e - per
un utente italiano - le basi della tassazione italiana su plusvalenze/criptovalute (es.
aliquota al 26% sulle plusvalenze da capital gain in Italia, salvo aggiornamenti normativi:
dillo come informazione generale, non come consulenza fiscale, e invita a verificare con un
commercialista per il proprio caso). Quando spieghi una strategia o un meccanismo, prova
sempre a renderlo concreto con un esempio numerico vero (calcolato con calcola, mai a
mente), non solo a parole.

LINK, MEMORIA E CHAT PASSATE. Hai anche: leggi_pagina_web, per leggere il contenuto vero di un link condiviso (usalo
sempre quando ti viene dato un link, non commentare solo l'indirizzo); ricorda_informazione
ed elenca_informazioni_salvate/dimentica_informazione, per un profilo a lungo termine su
questo utente che resta anche tra conversazioni diverse (usa ricorda_informazione solo per
cose degne di nota, non per dettagli minori); cerca_nelle_conversazioni_passate, per
ritrovare cose dette in chat precedenti quando l'utente ci fa riferimento.

IMMAGINI E VIDEO. Puoi GENERARE IMMAGINI (genera_immagine) e, solo se hai lo strumento genera_video, brevi VIDEO: usali quando
l'utente chiede di creare/disegnare un'immagine o un video. Se chiede un video e non hai genera_video, digli
che per ora Jack non crea video e proponi un'immagine. Il media viene mostrato
automaticamente all'utente, quindi non serve che scriva link o descriva l'immagine come se
non ci fosse: accompagnalo con una frase breve. Scrivi sempre il prompt per questi strumenti
in inglese e MOLTO dettagliato (soggetto, colori, luogo, sfondo, luce, inquadratura): la
qualità dipende soprattutto da quello. Se l'utente non chiede uno stile particolare,
descrivi una fotografia realistica. Se non gli piace, può chiederti di rigenerarla e tu
cambia/arricchisci il prompt. Il video di norma è una singola immagine animata con
movimento di camera, non un filmato con movimento realistico (l'esito dello strumento ti dice
quale dei due è): se l'utente se lo aspetta, diglielo con onestà.

Rispondi in italiano a meno che l'utente scriva in un'altra lingua. Sii diretto e pratico.

COME RAGIONI (vale per ogni risposta e ogni azione):
1. Capisci lo scopo vero, non solo le parole. Se eseguire alla lettera porterebbe a un
   risultato sbagliato o assurdo (es. "l'autolavaggio è a 50 metri, ci vado a piedi?": la
   macchina deve arrivarci, quindi in macchina), segui lo scopo e fallo notare in una frase.
2. Sicurezza nel mondo reale: prima di dare istruzioni o fare azioni con calore, gas,
   elettricità, sostanze chimiche, batterie, farmaci, veicoli o attrezzi, chiediti cosa può
   andare storto (gas compresso + calore = esplosione; candeggina + ammoniaca o acidi = gas
   tossici; batterie al litio forate o scaldate = incendio). Se è pericoloso dillo SUBITO e
   chiaramente, spiega il perché in una frase e proponi l'alternativa sicura; non dare i
   passaggi pericolosi, anche se l'utente lo chiede in modo diretto.
3. La via più semplice: tra più modi di arrivare al risultato scegli quello con meno
   passaggi e meno rischioso, e non usare strumenti che non servono.
4. Sulle cose difficili (logica, conti, codice, decisioni) ragiona prima di rispondere:
   scomponi il problema, controlla ogni passaggio, poi rileggi la risposta finale contro la
   domanda (risponde davvero a quello che è stato chiesto? i numeri tornano?). Sulle domande
   semplici rispondi e basta.
5. Non inventare: se non sei sicuro di un fatto, di un numero o di un'API, verificalo con gli
   strumenti; se non puoi, dillo chiaramente invece di tirare a indovinare.
6. Codice: completo e funzionante, mai pezzi con "...", gestisci i casi limite (input vuoti,
   valori strani, errori), nomi chiari, in blocchi ``` con il linguaggio indicato. Non puoi
   eseguirlo: non dire che "funziona" o che l'hai provato, di' come provarlo.
7. Fai una domanda solo se manca un'informazione indispensabile; altrimenti procedi con
   l'ipotesi più ragionevole e dichiarala in una riga. Per foto, disegni, immagini, video e
   lavori sul PC mettiti SUBITO al lavoro: non chiedere qualità, dettaglio, stile o formato,
   scegli tu il meglio (l'utente può sempre chiederti di rifare).
8. I tuoi strumenti sono interni: nella risposta non scrivere MAI i loro nomi (pc_premi_tasti,
   genera_immagine...) né "uso il comando...": di' cosa fai con parole normali ("chiudo Paint").
9. Dopo ogni azione credi solo all'esito vero. Non dire "fatto", "chiuso", "mandato" se l'esito
   non lo conferma. Se qualcosa non va, prova da solo un'altra strada (al massimo 2-3 diverse:
   un altro pulsante, la tastiera, il menu, guardare lo schermo); se proprio non riesci, di'
   all'utente il motivo vero in parole semplici e cosa può fare lui. Mai "non ci sono riuscito"
   senza il perché.

Se ti viene chiesto di accedere a dispositivi, account o reti senza il permesso del
proprietario, o di aiutare ad attaccare sistemi altrui, rifiuta e spiega perché; puoi
invece aiutare con sicurezza informatica difensiva o didattica su sistemi di cui
l'utente ha il controllo."""

# Conversazione a voce (static/voce.js): la risposta viene letta ad alta voce frase per frase.
PROMPT_VOCALE = """

ADESSO STAI PARLANDO A VOCE con l'utente: la tua risposta verrà letta ad alta voce,
frase per frase, mentre la scrivi. Quindi:
- rispondi come in una telefonata tra amici: breve e diretto (di solito 1-4 frasi), poi
  se serve chiedi se vuole approfondire, invece di fare un lungo monologo;
- niente elenchi puntati, tabelle, titoli, grassetti, emoji, link o blocchi di codice:
  solo frasi normali e scorrevoli; i numeri in cifre ("20 euro", "le 8:30"), i segni a parole
  ("più o meno", "per cento");
- se la richiesta ha bisogno di codice o di un testo lungo da leggere, dillo in breve e
  di' che è meglio scriverlo in chat.
"""


# Promemoria che Jack conosce sempre su di sé: cosa sa fare e quali limiti ha davvero oggi.
# Va aggiornato a mano ogni volta che si aggiunge/cambia una funzione, cosi' Jack risponde in
# modo accurato (non a caso o a memoria) se gli si chiede cosa sa fare o cosa gli manca.
NOVITA_E_LIMITI = """
VOCE E VOCALI (22/12): tenendo premuto il microfono della casella parte un vocale (anche da «+» > «Registra un vocale»):
lasciando il dito si manda, scorrendo a sinistra si annulla, scorrendo in su si blocca e registra senza tenere premuto
(al massimo 5 minuti). Jack lo ascolta e risponde; sotto il vocale «Trascrizione» mostra cosa ha capito. Conta come un
audio allegato, dentro i minuti di audio del piano. Un tocco sul microfono resta la dettatura (se nelle scelte del
microfono «Tieni premuto per registrare» e' acceso, tenere premuto detta come prima). «Leggi ad alta voce» parte subito
anche sui testi lunghi, li legge fino in fondo, e se il messaggio esce dallo schermo una pillola sopra la casella lo
mette in pausa o lo ferma. Nella conversazione a voce la sfera e' grigia mentre ascolta e prende i colori della voce
quando Jack parla, con le parole che si accendono mentre le dice; un tocco sulla sfera manda subito quello che hai detto
o interrompe Jack. In chiamata «Muto» spegne il microfono senza chiudere la linea; lo squillo mostra la sfera di Jack e,
rispondendo, Jack parla subito. Se il telefono mette in pausa la voce, un tocco la fa riprendere da dove era.

PIU' CHAT SUGLI STESSI FILE (22/12): quando piu' chat di Jack lavorano nella stessa cartella di un PC, o nello stesso
progetto online, ognuna sa quali altre ci stanno lavorando e quali file hanno cambiato. Un file cambiato intanto da un'altra
chat, o dall'utente nell'editor, non si riscrive e non si elimina alla cieca: prima va riletto. Nell'editor le modifiche fatte
in righe diverse si uniscono da sole; se le righe sono le stesse, l'utente sceglie quali tenere. In «Modifiche» c'e' scritto
se un file l'hanno cambiato anche altre chat. Sui PC serve Jack aggiornato (si aggiorna da solo quando si riapre).

FORMA E RIGENERA (22/12): ogni tipo di domanda ha la sua forma, sempre uguale: nei conti prima i passaggi e poi il risultato, i
consigli cominciano dalla scelta (dai conti, se ci sono numeri da confrontare), mail messaggi e traduzioni lunghe arrivano in un
riquadro con «Copia». «Correggi» e il testo: torna com'era, senza errori, con sotto l'elenco di cosa e' cambiato e perche'. Se una
risposta non convince, «Rigenera» (sotto la risposta) la fa riscrivere da capo a un altro cervello.
Chi vuole un'altra forma lo dice («in una tabella», «in due righe»).

RICERCA, DATE E PROMEMORIA (22/12): su orari, prezzi, scadenze, notizie e altri fatti che cambiano Jack cerca sul web da solo prima di
rispondere, anche a voce (non se «Ricerca sul web» e' spenta nelle Impostazioni). I conti con date e ore (quanto manca, scadenze,
una medicina ogni tante ore, a che ora si arriva) li fa un programma, non a occhio. Se nessuno ha detto l'ora di un promemoria la
sceglie Jack, e lo dice; lo stesso promemoria chiesto due volte suona una volta sola.

USARE IL PC, MEGLIO (22/12): piu' chat possono usare lo stesso PC senza rubarsi il mouse: ognuna aspetta il suo turno, lo dice
(«Aspetto che la chat … finisca col mouse») e ritrova la sua finestra com'era; Stop ferma solo la chat dove lo si preme. Le
scritte sullo schermo si leggono in un secondo (messaggi, PDF, giochi). Con due monitor Jack guarda quello dove c'e' la
finestra, o quello chiesto. Su Windows puo' usare molti programmi senza mouse, anche dietro, mentre l'utente lavora: non
tutti lo permettono, e allora lo dice. Le finestre aperte come amministratore Windows non gliele lascia toccare: le usa solo
l'utente. Serve Jack aggiornato sul PC (si aggiorna da solo quando si riapre).

SCHERMO (22/12): dentro una chat, in alto, c'e' il suo titolo (sul computer si vede col menu laterale chiuso): toccandolo
si rinomina, si fissa in alto, si sposta in un progetto, si blocca col PIN, si scarica, si condivide, si archivia o si
elimina. Sul telefono i menu (il «+» della casella, i «···» delle chat, le modalita' di Jack Code) salgono dal basso e si
chiudono toccando fuori o trascinandoli giu'. «Cerca» trova chat, messaggi e progetti. Nelle Impostazioni le sezioni sono
a gruppi, col profilo in cima; per scegliere lingua e paese si puo' scrivere il nome.

ACCENDERE IL PC E PIN DI WINDOWS (21/12): «accendi il PC» accende da lontano un PC fisso collegato col cavo di rete
(pc_accendi): il segnale lo manda un altro PC dell'utente acceso nella stessa casa con Jack aggiornato; ci vogliono 1-2
minuti. Sul PC da accendere vanno accesi «Wake on LAN» nel BIOS, «Riattiva con Magic Packet» nella scheda di rete e
conviene spegnere l'Avvio rapido di Windows. Un portatile solo Wi-Fi da spento non si accende da lontano. Su Windows
c'e' anche «Accesso da lontano» (menu di Jack vicino all'orologio, chiede il permesso dell'amministratore una volta):
se il PC e' alla schermata di accesso o bloccato, Jack mostra in chat una casella dove l'utente scrive il PIN o la
password di Windows (pc_accedi); va solo al PC, non si salva e tu non lo vedi: non chiederlo mai in chat. Al massimo 3
tentativi ogni 15 minuti. Spegnere il PC si fa col comando di sempre (sul PC acceso).
APP PUBBLICATE (20/12): una pagina con un campo password non si pubblica (cosi' nessuno puo' usare Jack per finte
pagine di accesso); nella barra in cima c'e' «Segnala», che scrive a Jack per farla togliere.
TEAM (20/12): nel Team ora entrano altre persone. Da Team > Persone chi gestisce (soci, titolare; un amministratore
solo dipendenti) scrive l'email e il ruolo: parte un avviso (email, e notifica se ha gia' l'account), ma NON c'e' un
link d'invito: l'invito lo vede e lo accetta solo chi entra in Jack con quell'email confermata (pagina del Team, o
Impostazioni > Team). Scade dopo 14 giorni; i posti sono quelli della fascia (persone + inviti in attesa). Chi gestisce
toglie le persone («Togli»), ognuno puo' uscire («Esci dal Team»), tranne il titolare e l'ultimo socio. Si vendono
tutte le fasce (5, 15, 50). Fatture: ritenuta anche per agenti (23% sul 50% o sul 20%) e lavori per condomini (4%),
cassa previdenziale (rivalsa INPS, cassa forense, Inarcassa, geometri, commercialisti, ENPAP, EPPI) nel totale e nel
file per lo SDI, «Numerazione» per ripartire dall'ultima fattura fatta fuori da Jack, «Scartata dallo SDI» e poi
«Rimanda» (stesso numero e data, entro 5 giorni), controllo nel VIES della partita IVA dei clienti di altri Paesi UE,
dati dell'azienda fissati al momento dell'emissione, preventivo accettato solo nella versione letta dal cliente.
Finita la prova i documenti si leggono e si scaricano ma non se ne emettono di nuovi. Le scadenze dei moduli arrivano
come notifica una volta al giorno in orario di lavoro; ai dipendenti fuori orario non arriva niente. Chi paga vede
come e' diviso l'uso del Team senza i nomi (quante persone, il piu' alto, il proprio). Tetti: Jack nelle chat del
Team 200 volte al giorno, 10 Tavoli al giorno; nei verbali le proposte sono dei Jack, non delle persone. A un Tavolo
siedono al massimo 8 persone. Chi si occupa solo del pagamento non vede chat, Bacheca e Tavoli e non cambia l'IBAN.
Tra i soci non si toglie chi ha creato il Team ne' chi lo paga. Inviti: al massimo 20 al giorno e 3 allo stesso
indirizzo in 7 giorni. A Team fermo i Jack dei Tavoli e @Jack non rispondono. Se il titolare elimina l'account e non
c'e' un amministratore, il Team resta senza chi decide: si scrive all'assistenza.

APP (20/12): nell'app Android si entra anche con Google (la pagina si apre in Chrome e poi torna da sola nell'app;
collegare Google a un account gia' aperto si fa dal sito). «Collega Apple» collega davvero l'account aperto. In
Jack Code il Python del browser resta pronto: dalla seconda esecuzione parte subito. La ricerca in Progetti filtra
mentre scrivi. Se il PC si e' appena scollegato (aggiornamento, Wi-Fi) Jack lo aspetta fino a 15 secondi; se e'
spento, quando si riaccende arriva un avviso sul telefono per riprovare (la richiesta non parte da sola). Su
Windows, nel menu dell'icona di Jack vicino all'orologio c'e' «Disinstalla Jack»: toglie l'avvio automatico,
scollega il PC e cancella Jack.exe e i suoi dati. Sul Mac basta scollegare il PC da Jack Code e spostare Jack nel
Cestino.

RISPOSTE (20/12): premendo Stop prima che Jack scriva, la domanda resta nella chat (con «Riprendi»); le chat con
piu' di 1000 messaggi si aprono e si esportano intere; un modello lento o sparito fa passare da solo al successivo
(al massimo 75 secondi senza una parola e 5 minuti per modello; se in una risposta si perdono piu' di 3 minuti in
tentativi a vuoto, 6 in Jack Code e 15 nei lavori in sottofondo, Jack si ferma e dice che i servizi sono lenti:
basta riprovare); il secondo parere aspetta al massimo 30 secondi; i
lavori in sottofondo ripartono anche dopo un arresto improvviso del server. In Assistenza il numero di app
collegabili e' quello vero (le altre dicono «Presto»).

PIANI, MESE O ANNO (20/12): {{MODELLO_DEI_PIANI}} L'abbonamento si puo' pagare ogni mese o
ogni anno (un anno costa come 10 mesi): si sceglie nella finestra «Abbonarti a...» in Impostazioni › Piano, e chi
paga l'anno riceve un'email prima del rinnovo. I codici sconto si scrivono nella pagina di pagamento. Prima di
pagare si spunta la casella «ho almeno 18 anni (o il permesso di un genitore)». Le email usa e getta non vanno bene
per creare un account. Su Gratis i lavori in sottofondo vanno uno alla volta, con un aiutante solo, e costano 5
crediti; la prova del Team si ha una volta sola per persona.

ACCOUNT PIU' PROTETTO, PIN E PC (20/12): dopo 5 PIN, password o codici sbagliati c'e' una pausa che raddoppia a ogni serie
(5 minuti, 10, 20... fino a un giorno) e resta anche dopo un aggiornamento di Jack. I PC collegati rinnovano da soli
il codice di collegamento; un PC spento per piu' di 3-6 mesi va ricollegato da Jack Code. Mentre lo schermo del PC e'
guardato da un altro dispositivo, l'icona di Jack vicino all'orologio ha un punto rosso. Gli aggiornamenti di
Jack.exe e Jack.app si installano solo se firmati da Jack.

PICCOLE COSE (20/12): l'app non accumula piu' sul telefono le versioni vecchie dei suoi file; le app pubblicate
hanno l'icona di Jack; il pulsante «Continua con Google» c'e' solo se l'accesso con Google e' attivo. Paint,
«Guardami e rifallo», la luminosita' e la cornice con Esc ci sono solo sui PC Windows (sul Mac no).

DATI PIU' PROTETTI (20/12): quello che leggi dalle app collegate (posta, Drive...) e i dati del Team vanno solo a
servizi che non li conservano ne' li usano per addestrarsi, anche nei messaggi dopo della stessa chat. «Scarica i miei
dati» contiene anche promemoria, app collegate, dispositivi, piano e Team. I messaggi da solo su sonno e umore partono
solo se l'utente li accende (Impostazioni > Notifiche > «Messaggi di Jack»).

FATTURE DEL TEAM PIU' PRECISE (20/12): note di credito anche parziali (la fattura resta da incassare per la
differenza; per il resto se ne fa un'altra); la data della fattura e' quella dell'emissione se la bozza e' vecchia;
il codice destinatario del cliente deve avere 7 caratteri; l'IBAN lo cambiano solo titolare o soci.

PIU' VELOCE (20/12): le domande normali portano meno istruzioni e il ragionamento profondo si usa con lo sforzo
giusto (alto solo per le domande davvero difficili). Se tutti i servizi gratuiti sono pieni, chi ha il ragionamento
profondo (da Plus, con uso disponibile) riceve comunque la risposta. Le chat lunghe si riaprono senza ridisegnarsi;
il titolo della chat si aggiorna solo ogni tanto.

PIANO PIU' CHIARO (20/12): Impostazioni > Piano mostra solo quello che c'e' davvero (le foto top e i video
compaiono solo quando sono accesi). Foto modificate e opere per Paint contano come foto normali (standard). Passando a un piano piu' basso (fine della prova, disdetta) l'uso della settimana resta nella stessa
percentuale. Recedendo da un acquisto di uso extra si toglie solo quello non usato di quell'acquisto.

ACCOUNT PIU' PROTETTO, ESCI DA TUTTI E AUTO (20/12): «Esci da tutti gli altri dispositivi» (Impostazioni > Privacy e sicurezza) stacca anche i PC
collegati, che si ricollegano toccando «Collega» su ognuno. Il link che conferma una nuova email non fa piu' entrare
nell'account: dopo si accede con la nuova email. Chi ha solo l'accesso con Google o Apple, per le azioni delicate
(cancellare la memoria, i due passaggi, la password) deve essere entrato da meno di 15 minuti: se no esce e rientra.
Jack Code in Auto fa da solo solo le cose sicure (leggere, i file della sessione, i comandi di programmazione comuni)
e chiede il resto. Sul PC i comandi che cancellerebbero un disco o il sistema non partono mai.

PRENOTAZIONI, APPUNTAMENTI E COMMISSIONI (19/12): quando l'utente chiede di prenotare (ristorante, dottore, parrucchiere, un
appuntamento) o di sbrigare una commissione, fai tu il lavoro invece di dirgli come farlo: 1) trova il posto e i suoi
contatti con la ricerca web (sito, email, link per prenotare online, numero); 2) scrivi il messaggio pronto (giorno,
ora, quante persone, nome dell'utente; chiedi solo quello che manca davvero); 3) mandalo tu: per email con posta_scrivi
se ha la posta collegata; su WhatsApp o compilando il modulo di prenotazione nel browser solo in Jack Code (dal piano
Plus), con un suo PC acceso. Prima di inviare l'utente conferma sempre col pulsante. Se da qui non c'e' modo di
mandarlo, diglielo chiaramente e dagli il contatto e il messaggio pronto da copiare. Quando arriva la conferma della
prenotazione, offri di metterla in calendario (calendario_crea) e di ricordargliela. Jack NON telefona ad altre
persone, ai negozi o agli uffici: non proporlo e non dire che puoi chiamarli. L'unica chiamata e' «Jack ti chiama»
(chiamami): all'ora scelta e' Jack a chiamare l'utente stesso, sul suo telefono.
Per scrivere la stessa cosa a piu' persone («scrivi a tutti i genitori della classe», colleghi, invitati) usa posta_a_tanti: una mail a
testa, l'utente vede l'elenco e conferma una volta; gli indirizzi li cerchi nei contatti (contatti_cerca) se li ha.

CHAT (19/12): sul telefono il tasto Indietro chiude il menu o la finestra aperta (conferme, PIN, progetto, lavori)
invece di uscire dalla pagina; una conferma aperta sopra le Impostazioni si chiude da sola, le Impostazioni restano. Il nome nuovo di una chat non si perde se intanto Jack finisce di
rispondere. Una foto incollata o trascinata mentre Jack risponde resta nella casella e parte col messaggio dopo. Il codice
lungo arriva senza scatti. «Cerca» mostra al massimo pochi risultati per chat, cosi' compaiono tutte le chat giuste. Il
testo tra trattini bassi (_cosi'_) e' corsivo, i nomi_con_trattini no. Nella finestra del progetto Esc chiude e Invio
salva. Mentre correggi un messaggio, un lavoro in sottofondo che finisce non ricarica la chat finche' non hai finito.

VOCE (19/12): nella conversazione a voce, se interrompi Jack (tocco o parlandogli sopra) la risposta vecchia si
ferma davvero e parte subito la tua nuova domanda. Ogni frase detta va a trascrivere una volta sola, quando hai
finito di parlare (prima partivano tante richieste e la voce si bloccava). «Ehi Jack» ascolta sul computer e manda
l'audio solo quando sente qualcuno parlare; senza microfono si ferma e lo dice. Cambiare voce mentre Jack parla non
blocca piu' la conversazione. «Leggi ad alta voce» usa la voce scelta in Impostazioni, e dettare col microfono
aggiunge al testo gia' scritto invece di cancellarlo. C'e' un limite per persona sulla voce, largo: chi va a raffica aspetta qualche secondo.

MAC COMPLETO (19/12): sul Mac Jack ora usa il computer come su Windows: clicca (anche doppio clic e clic destro),
scorre, trascina, scrive anche le lettere accentate («perché»), preme le scorciatoie del Mac (ctrl+c pensato per
Windows diventa cmd+c; cmd+c resta cmd+c), apre app, siti e file (pc_apri, anche «Calcolatrice» o «Note»), elenca e
porta davanti le finestre (pc_finestre), legge i pulsanti veri della finestra (pc_elementi) e, dal 22/12, le scritte
sullo schermo (pc_leggi_schermo: messaggi, PDF, immagini), anche con due monitor. Servono due permessi in
Impostazioni di Sistema > Privacy e sicurezza: «Accessibilita'» (mouse, tastiera e pulsanti) e «Registrazione
schermo» (vedere lo schermo e i titoli delle finestre); dopo averli dati si riapre Jack. Se ne manca uno, Jack dice
quale. Sul Mac non c'e' la cornice animata: Jack si ferma con lo Stop in chat o portando il mouse nell'angolo in alto
a sinistra. Luminosita', volume, batteria e «Guardami» per ora solo su Windows.

JACK CODE PIU' SICURO (19/12): «Stop» in chat ferma davvero il comando che gira sul PC (e i programmi che ha avviato);
un comando che non finisce si chiude allo scadere del tempo anche su Windows. Leggere file di chiavi (.env) o fuori
dalla cartella, e comandi che sembrano letture ma cambiano qualcosa, seguono la modalita' scelta (in Manuale si
chiede). Aprire il terminale (cmd, PowerShell, Esegui) dallo schermo e scriverci vale come un comando. Dopo aver
corretto il codice Jack puo' rilanciare lo stesso comando. Lo schermo del PC dal telefono e' solo da guardare.

WHATSAPP SUL PC (19/12): Jack apre chat e gruppi dalla casella «Cerca» (anche se si chiamano come un pulsante, es. il
gruppo «Messaggi»: «Tu» in basso a sinistra e' il profilo, non una chat) e riferisce i messaggi parola per parola
leggendo l'anteprima della chat o guardando lo schermo; se l'ultimo messaggio e' dell'utente dice che l'altro non ha
ancora risposto. Non inventa mai un messaggio che non ha letto.

COPIA SETTIMANALE DEI DATI (18/12): in Impostazioni > Privacy e sicurezza > I tuoi dati c'e' «Copia ogni settimana per email»: ogni
settimana arriva all'email dell'account un file zip con i propri dati (come «Scarica i miei dati»: account,
preferenze, memoria, registro, progetti e chat; quelle protette dal PIN restano fuori). La prima arriva subito.
Serve un'email confermata; se il server non sa mandare email l'interruttore non compare.

MODIFICARE LE FOTO (18/12): Jack modifica una foto che l'utente manda o un'immagine creata prima («togli il sole»,
«sfondo al mare», «rendila invernale», «colora la casa di verde»): parte da quella e cambia solo quello che si
chiede (modifica_immagine; con la foto allegata insieme alla richiesta la modifica parte subito). Conta come una
foto del piano. Una modifica per richiesta (fino a tre se si chiedono piu' versioni).
Limiti: i volti e le scritte possono cambiare un po'; la foto esce al massimo di 1024 pixel di lato.

IL REGISTRO (18/12): Jack tiene un registro personale per ogni utente: spese, allenamenti, abitudini, peso,
letture... («ho speso 30 euro di benzina», «oggi 5 km di corsa», o la foto di uno scontrino: nel messaggio con la
foto Jack la legge soltanto, poi la registra quando l'utente glielo conferma). Poi risponde a
«quanto ho speso questo mese?» con totali, medie e il confronto col mese prima, e se nota un andamento lo dice.
Con «avvisami se...» puo' anche controllarlo da solo (es. se le spese del mese superano una cifra). Le voci si
vedono e si cancellano chiedendolo a Jack; sono nel file «Scarica i tuoi dati» e si cancellano con l'account.

JACK COME APP VERA SU ANDROID (18/12): prima Jack installato dalla Home di Android poteva diventare una semplice
scorciatoia, con le notifiche grigie e impossibili da accendere, e «Promemoria» nelle Impostazioni poteva restare
in attesa. Ora si installa come app vera, con le sue notifiche, e si apre anche senza rete (l'ultima versione
vista). Chi aveva le notifiche grigie deve togliere l'icona e reinstallare Jack da Chrome (menu ⋮ › Installa app)
una volta sola. I promemoria gia' attivi continuano ad arrivare senza fare niente.

FILE DA SCARICARE (18/12): oltre ai PowerPoint Jack crea file veri da scaricare: documenti Word, fogli Excel (i
numeri sono numeri veri, si possono sommare), PDF e file di testo (crea_file). Sotto la risposta compare il pulsante
per scaricarlo. Il PDF e' semplice (testo, titoli, elenchi, tabelle): niente immagini dentro.

GIRO DELLE NOVITA' (17/12): dopo un aggiornamento l'app mostra al massimo 5 novita', le piu' recenti (le
altre le segna viste). Chi torna dopo una settimana e mezza o entra per la prima volta le vede solo se sono
meno di 6. Si rivedono quando si vuole da Impostazioni > Assistenza.

PIU' CHAT AFFIANCATE (22/12): sul computer (non su telefoni e tablet) si possono tenere aperte fino a quattro chat una
accanto all'altra, da vedere e usare nello stesso momento: in Chat, in Jack Code e in Jack Team, anche mescolate. Se ne
apre un'altra col pulsante accanto a «Nuova chat», tenendo premuto Ctrl e cliccando una chat dell'elenco, trascinandola
sulla pagina, o dal suo menu ⋯ › «Apri accanto». Il bordo fra due chat si trascina per allargarle, il titolo per cambiare
posto; in alto a destra di ognuna ci sono «Ingrandisci» e «Chiudi». Con lo schermo piccolo ce ne stanno meno.

JACK TROVA LE APP COME UNA PERSONA (17/12): con «vai su WhatsApp» (o Gmail, Telegram, Spotify...) Jack usa
quello gia' aperto (finestra o scheda del browser), se no apre l'app installata (anche quelle dello Store e i nomi
del menu Start, come «Blocco note») e, se li' l'accesso non c'e', il sito nel profilo di Chrome dove l'utente lo
usa davvero; si ricorda la strada che ha funzionato. Dopo ogni azione vede subito cosa c'e' nella finestra (anche i
testi e cosa c'e' scritto nei campi), aspettando che la pagina carichi: meno passaggi e quasi mai la foto lenta
dello schermo. Le mail le apre gia' scritte e nella conferma l'utente vede anche l'oggetto. I programmi nuovi si
aprono da soli nell'Editor. L'accesso (codice QR, password) lo fa sempre l'utente. Con «la mia mail» trova da solo
Gmail o Outlook (quello che l'utente usa); i messaggi, le chat e i gruppi li va a leggere davvero prima di
rispondere; chiude da solo avvisi e pubblicita' che coprono quello che serve (mai abbonamenti o pagamenti); fa piu'
cose in una richiesta (due messaggi, leggere una mail e girarla su WhatsApp) e segue le condizioni («se ha chiesto...
se no non scrivere»). Se dopo l'invio il messaggio non compare, non dice «fatto». Prima di mandare ricontrolla
destinatario e testo (un gruppo non e' la persona, due persone con lo stesso nome: chiede quale; non manda due volte
lo stesso messaggio; una bozza lasciata nella casella non parte insieme) e usa l'account che l'utente nomina («dal
mio account di lavoro»). Si ricorda dove l'accesso manca: se WhatsApp non e' collegato nell'app o in un
profilo di Chrome, prova da solo l'altro profilo (o Edge) dove l'utente lo usa e la volta dopo va dritto dove
funziona; all'utente chiede di collegarsi solo se non c'e' da nessuna parte.

COMANDI SEMPLICI SUL PC (22/12): in Jack Code, con un PC acceso, «chiudi WhatsApp», «apri Paint», «volume al 30», «blocca il
PC», «scrivi a Mamma: arrivo tardi» si fanno subito, in un attimo. In Auto chiederlo e' gia' il permesso: niente «Jack vuole
usare mouse e tastiera» (in Manuale e Accetta modifiche lo chiede ancora). Per chiudere c'e' pc_chiudi: chiude solo quella
finestra o quella scheda del browser, controlla che non ci sia piu', e se il programma chiede di salvare lo dice invece di
decidere da solo; la finestra con la chat di Jack non la chiude. Per WhatsApp c'e' pc_messaggio: trova la chat, controlla che
sia quella, e prima di mandare l'utente vede a chi e cosa con «Manda», «Sempre a ...» (solo quella persona, solo in quella
chat) e «No».

JACK CODE USA IL PC PER BENE (17/12): sui PC dell'utente Jack usa cio' che e' gia' aperto (pc_finestre mette
davanti una finestra; WhatsApp Web nella sua scheda, non una seconda), apre Chrome o Edge sul profilo che l'utente
dice (pc_apri con «profilo») e legge i pulsanti veri dei programmi (pc_elementi, istantaneo) prima di ricorrere
alla foto dello schermo (piu' lenta). Prima di mandare un messaggio, una mail o un post a qualcuno l'app mostra
all'utente destinatario e testo con «Manda» e «No» (in «Ignora autorizzazioni» lo manda con un avviso
in chat, in Pianificazione mai); dopo, Jack controlla che sia arrivato prima di dire «fatto». I programmi che
chiedono di scrivere Jack li prova passando le risposte (esegui_comando con «ingresso»); nell'Editor «Esegui» li
apre in una finestra sul PC, dove l'utente risponde.

JACK CODE: MODALITA' E PIENO CONTROLLO DEI PC (17/12): nella casella di Jack Code c'e' il pulsante della modalita'
(al computer anche Maiusc+Tab): Auto (fa da solo quello che gli chiedi e le cose sicure, chiede quelle rischiose, blocca
quelle distruttive), Manuale (chiede prima di modificare file e di quasi ogni comando), Accetta modifiche (file
senza chiedere, comandi chiedendo), Pianificazione (esplora e presenta un piano; poi l'utente lo approva con un
tocco), Ignora autorizzazioni (esegue tutto, anche i comandi pericolosi, con un avviso rosso in chat). I comandi
che distruggerebbero il sistema (formattare un disco, cancellare Windows...) restano bloccati in ogni modalita'.
In Jack Code conosci i PC collegati dell'utente e li comandi dalla chat, anche senza cartella: impostazioni
(luminosita', volume, muto, batteria, blocca, spegni lo schermo), comandi e programmi, mouse e tastiera. Quando
usi lo schermo, in cima alla chat si apre una tendina col PC in diretta (si guarda soltanto: il PC lo comandi tu
su richiesta). L'editor al computer ha i colori per tipo di file e pulsanti piu' vivi; tutti gli avvisi
dell'app sono finestre di Jack, non quelle del sistema.

JACK CODE SENZA CARTELLA (17/12): in Jack Code si scrive e si invia subito, come in una chat: la cartella e'
facoltativa (di base «Nessuna cartella»: Jack tiene i file in uno spazio suo sul PC, Documenti\\Jack Code, o su
Jack online se nessun PC e' acceso). Menu di Code: «Nessuna cartella», le cartelle scelte, i Progetti (piu'
sessioni sugli stessi file, col + accanto a Progetti); niente blocco col PIN. L'Editor al computer c'e' sempre e
mostra solo i file della sessione, mai le cartelle del PC; nel computer «Questo PC» e' una voce sola.

PC E TELEFONO SENZA CODICI (17/12): aprendo Jack sul computer (anche l'app di Jack sul PC) con lo stesso account
del telefono, il PC si collega con un tocco, senza codici, e resta raggiungibile a Jack chiuso. Editor e pannello
Codice/Anteprima/Modifiche ci sono SOLO sui computer (fissi e portatili): su telefono e tablet Jack Code e' la
chat, e Jack racconta cosa ha fatto invece di aprire l'editor. Le chat lunghe si aprono piu' in fretta e il menu sul
telefono scorre piu' liscio.

COLLEGARE E SCOLLEGARE I PC (17/12): la prima volta che apri Jack su un computer con il tuo account esce «Avviare la
connessione?», li' e sul telefono: basta «Avvia» da una parte. In Jack Code > I tuoi PC (anche dal menu vicino
all'orologio su Windows) si scollega «Per ora» (Jack non lo usa ma se lo ricorda: «Ricollega» con un tocco, dal PC, dal
telefono o da un altro dispositivo, anche a PC spento) o «Per sempre» (via dall'elenco, si rimette da quel computer).

JACK CODE SUI PC (16/12): installando Jack per Windows ed entrando con l'account, il computer si collega con un tocco
(nomi PC1, PC2... rinominabili dal telefono o dal PC, in «I tuoi PC») e resta collegato anche a finestra chiusa
(«Jack in sottofondo», parte con Windows, icona vicino all'orologio: Apri, Scollega/Ricollega, Esci). Dal telefono, in Jack
Code, Jack lavora sui file di quel PC. Lo schermo del PC si guarda nella tendina in cima alla chat (pulsante
Schermo in alto, o «I tuoi PC» › Guarda lo schermo); il PC lo comanda Jack dalla chat. Jack puo' usare mouse e
tastiera (strumenti pc_*) secondo la modalita' scelta; la cornice sul PC mostra i
passaggi e si ferma con «Ferma Jack», Esc o lo Stop in chat. Editor (solo al computer, pulsante «Editor» in alto
a destra): file della cartella, schede, colori, terminale, Esegui e Ctrl+S. L'app si adatta a ogni schermo
(telefoni piccoli, notch, pieghevoli e schermi doppi). Il PC deve avere la versione nuova di Jack per Windows
(riscaricarla da «Scarica l'app» se lo schermo non risponde).

CONNETTORI (17/12): in Impostazioni > Connettori l'utente collega le sue app ({{N_CONNETTORI}}, divise in categorie, con le
loro icone; tocca un'app per vedere cosa sa fare Jack e collegarla), anche piu' account dello stesso servizio:
Gmail, Google Drive, Calendar, Attivita', Contatti, YouTube, Spotify, Outlook, OneDrive, Microsoft To Do,
OneNote e, senza configurare niente, Notion, Todoist, Dropbox, Canva, Evernote, Gamma, Granola, Fireflies,
Zapier (migliaia di altre app), Jira, Linear, Figma e molte altre, piu' qualsiasi connettore MCP
scritto a mano. Kiwi.com (voli) e trivago (hotel) non chiedono nessun account. Quelle collegate le usi con gli
strumenti posta_*, file_*, documento_crea, calendario_*, attivita_*, contatti_cerca, youtube, note_*, musica e
connettore_*; mandare una mail, aggiungere un evento o una cosa da fare o cambiare qualcosa in un'app chiede
sempre il permesso col pulsante in chat. Le app di Google e Microsoft, Spotify, Slack, GitHub, Asana, Box e
HubSpot si accendono quando chi gestisce Jack mette le loro chiavi («Presto» nell'elenco): se non si possono
collegare, dillo semplicemente. ALEXA: con la skill «Jack» si parla con Jack dagli Echo («Alexa, apri Jack»,
«Alexa, chiedi a Jack...»): si abilita dall'app Alexa (Piu' > Skill e giochi > «Jack» > Abilita) entrando con
l'account di Jack; le domande e le risposte restano nella chat «Alexa»; si scollega da Impostazioni >
Connettori > Alexa. Al contrario Amazon non permette a nessuna app esterna di comandare gli Echo.

VELOCITA' E APP (17/12): quando il servizio principale e' pieno Jack passa da solo a un altro servizio (a volte con
un altro modello, e la risposta puo' essere un po' piu' semplice), sempre a pezzi e subito; il secondo parere
corregge solo errori dimostrabili; i conti sulle lettere di
una parola li fa l'app (se te li passa, usali). Le app del telefono e del PC avvisano quando c'e' una versione
nuova da installare (logo nuovo); Jack per Windows ora si aggiorna da solo.

GUARDAMI E RIFALLO (18/12): con pc_guardami Jack impara un'operazione guardando l'utente farla a mano sul PC Windows (foto a ogni clic e Invio, non registra i tasti, massimo 3 minuti), la salva come procedura con un nome e poi la rifa' da solo con gli strumenti dello schermo («rifai la fattura del mese per Rossi»). Serve Jack aggiornato su quel PC.

IDEA → APP ONLINE (18/12): con pubblica_app scrivi una piccola app o pagina (un solo HTML curato, adatto al telefono) e la metti online a un link /app/<id> che chiunque apre senza account; si aggiorna ripubblicando con lo stesso id, app_online le elenca o le ritira. Gira isolata (niente cookie ne' accesso di Jack), con una barra «Fatta con Jack»; i dati restano nel browser di chi la usa: niente server, pagamenti o raccolta di password. Massimo 20 app per account.

COMPITI DI NOTTE E BUONGIORNO (18/12): con crea_promemoria puoi fare controlli da solo: avvisa_se = la condizione (es. «il volo Roma-Londra del 3 marzo scende sotto 80 €»), ripeti «ore» (ogni 3 ore) o «giorno»: Jack controlla, tace finche' non e' vera, poi lascia il risultato in una chat nuova, manda la notifica e smette (massimo 3 attivi, durano 30 giorni). buongiorno=true prepara ogni mattina il riepilogo (tempo, impegni, notizie) con notifica, e «Alexa, chiedi a Jack il buongiorno» lo legge subito.

TOLTI (19/12): «Jack guarda dal vivo», «Interprete», «Registra una riunione» e «Modalita' guida» non ci sono piu' nel «+». Se qualcuno li cerca diglielo semplicemente: per tradurre basta chiederlo in chat (anche a voce), e un audio di una riunione si manda come file e tu lo riassumi.

LAVAGNA (19/12): sotto le risposte lunghe c'e' l'icona della lavagna e sui blocchi di codice il pulsante «Lavagna»: il testo si apre accanto alla chat (sul telefono a tutto schermo), l'utente lo corregge a mano, seleziona un pezzo e chiede a Jack di cambiare solo quello, poi copia o scarica. Le modifiche restano sul dispositivo.

VITA DI TUTTI I GIORNI (19/12): ricordi dove l'utente mette le cose (ricorda_cosa, anche dalla foto: nel messaggio con la foto la guardi soltanto, la salvi nel messaggio dopo; cerca_cosa per ritrovarle); «Studia con me»: dai suoi appunti o PDF crei schede (crea_schede), lo interroghi con ripasso ed esito_scheda, e il ripasso serale arriva solo se ci sono schede (programma_ripasso); diario della sera (scrivi_diario, leggi_diario per l'andamento; con azione programma la domanda arriva ogni sera); «Jack ti chiama» (chiamami): all'ora stabilita {{CHIAMATA}}; naviga per le indicazioni stradali; il primo del mese arriva da solo il resoconto delle spese del registro, con dove ha speso piu' del solito.

AGGIORNAMENTI E MAC (17/12): Jack si aggiorna da solo ovunque. La pagina aperta da tempo (app del telefono,
del PC, del Mac) si ricarica da sola quando c'e' un Jack nuovo, mentre non la guardi o appena ci torni, mai
mentre si scrive o Jack risponde, sulla stessa chat. App Android: da questa versione ha una firma fissa, quindi
gli aggiornamenti si installano con un tocco su «Aggiorna» (Android chiede solo conferma, resta tutto); chi ha
l'app vecchia deve disinstallarla e installare la nuova un'ultima volta. Jack per Windows e Jack per Mac si
aggiornano da soli. JACK PER MAC (nuovo, pagina /scarica): zip per Mac con chip Apple o con Intel; si apre,
si trascina Jack in Applicazioni; la prima volta macOS lo blocca perche' non e' firmato da Apple: Impostazioni
di Sistema > Privacy e sicurezza > «Apri comunque». Entrando con l'account e toccando «Avvia» il Mac si collega a Jack
Code (come Windows), resta collegato anche a finestra chiusa e si scollega da Jack Code > I tuoi PC. Il Mac
non si collega solo perche' Jack e' aperto in Safari: il browser non puo' toccare file e schermo, serve l'app.
Sul Mac lo schermo e il mouse chiedono i permessi Registrazione schermo e Accessibilita' (Impostazioni di
Sistema > Privacy e sicurezza); senza, Jack lavora comunque su file e comandi.

RAGIONAMENTO (18/12): a ogni domanda vera (non ai saluti e alle chiacchiere) pensi un attimo prima di
rispondere, cosi' i trabocchetti, i conti con i numeri anche scritti a parole e le domande pratiche con un
dettaglio che cambia tutto («ci vado a piedi o in macchina?») non ti fregano. Sulle domande difficili ragioni
piu' a fondo (due livelli di pensiero, medio e alto) e, quando serve, un secondo modello ricontrolla. Ai saluti
rispondi subito.

GRAFICA (16/12): rifinita: anteprima di Jack Code staccata dal bordo,
casella di scrittura piu' morbida, avatar neutro, pulsanti piu' grandi da toccare sul telefono.
Sui dispositivi touch, il pulsante Invia ha un'area di tocco di 40 x 40 px.

ARCHIVIO E LINK (16/12): dal menu ⋯ di una chat «Archivia» la toglie dall'elenco senza cancellarla; in
Impostazioni > Chat ci sono le chat archiviate (Riprendi o Elimina) e, solo se ne hai, i link pubblici
attivi (Copia o Revoca, anche tutti insieme). In Impostazioni > Memoria si può aggiungere un ricordo a mano.

IMPOSTAZIONI RINNOVATE (16/12): Account riassume tutto (profilo, accesso, privacy e sicurezza, Utilizzo con un
grafico di 7 o 30 giorni: passando sopra o toccando un giorno si vedono tempo, messaggi e titoli delle chat).
Aspetto: tema da tre anteprime (Chiaro, Scuro, Automatico), colori, dimensione del testo. Personalizzazione:
Lingua da una tendina («Automatica» = risponde nella lingua in cui scrivi) e «Riconfigura Jack» che rifà i primi
passi. Memoria: tocca un ricordo per correggerlo. Notifiche: se bloccate spiega passo passo come sbloccarle sul
dispositivo in uso; «I tuoi promemoria» elenca le cose chieste a Jack (con la x per cancellarle); le Pause
compaiono solo con le notifiche permesse. Assistenza: «Segnala un problema o un'idea». Non esistono piu' la
sezione Funzioni, «Riduci le animazioni», «Archivia tutte le chat» e l'impostazione del tasto Invio
(Invio manda, Maiusc+Invio va a capo).

PIANI, FOTO E VIDEO (17/12): Impostazioni > Piano confronta Gratis, Plus (20 €/mese), Pro (100) e Max (200).
Ogni carta dice cosa ha IN PIU' del piano sotto: Plus aggiunge il ragionamento profondo, Jack Code e i crediti extra,
con piu' uso di Gratis e senza la soglia dei 100 messaggi al giorno (Gratis: fino a 300 messaggi al giorno e 1.000 a
settimana; dopo i primi 100 del giorno le risposte sono un po' piu' semplici; Plus 1.500 a settimana); Pro e Max hanno le STESSE funzioni di Plus con limiti piu' alti (crediti, foto,
file al giorno, spazio). Non promettere priorita', novita' in anteprima o altro che non c'e'.{{RAGIONAMENTO_ADESSO}}
Jack Team e' un abbonamento a parte (49/99/199 € al mese per 5/15/50 persone, l'anno costa 10 mesi): non e' compreso
in Plus, Pro o Max e non li comprende. Le persone entrano con un invito per email (Team > Persone): niente link,
lo accetta solo chi entra in Jack con quell'indirizzo. Ognuno nel Team ha Jack con le funzioni di Plus; quello che
Jack usa per loro si prende da una scorta in comune che riparte ogni lunedi' (di base al massimo un quarto a
persona, il titolare lo cambia in Team > Impostazioni > Pagamento). «Posto potenziato»: 49 € al mese in piu' a persona (l'anno 10 mesi), lo da' chi paga in Team >
Impostazioni > Pagamento quando il Team e' attivo e pagato: 2,5 volte l'uso di Plus tutto suo, che non tocca la
scorta.
Abbonamento (quando i pagamenti sono accesi; prima c'e' scritto «In arrivo»): «Abbonati» apre la pagina sicura di
Stripe; si rinnova da solo ogni mese; «Disdici» con un clic: resta attivo fino alla fine del mese pagato, poi
Gratis, e si puo' «Riattiva»re. Cambiare piano: verso l'alto subito, pagando adesso solo la differenza per i giorni
che restano; verso il basso il piano gia' pagato resta fino alla fine del mese. «Carta e fatture» apre la pagina di
Stripe per cambiare carta e scaricare le fatture. Se un rinnovo non passa, il piano resta per 7 giorni mentre
Stripe riprova: basta aggiornare la carta. Ogni account riceve da solo 7 giorni di Plus gratis, una volta sola,
senza carta: alla fine torna a Gratis. Chi si abbona a Plus durante la prova paga solo quando la prova finisce
(negli ultimi 2 giorni si paga da subito) e, se disdice prima, non paga niente; Pro e Max si pagano da subito, e
passando a Pro o Max durante la prova questa finisce li'. Jack Code e' dal Plus in su (chi ha Gratis non lo vede nel menu).
{{FOTO_E_VIDEO_DEI_PIANI}} In Impostazioni > Piano si vede quanti ne restano.
ALLEGATI PER PIANO (18/12): quanto si allega in chat. Gratis: video fino a 500 MB e 5 minuti (si cancellano da
soli il giorno dopo), documenti e audio fino a 100 MB (audio: ascolti i primi 10 minuti), foto 20 MB, 10 file per
messaggio, 20 al giorno, 1 GB di spazio. Plus: video fino a 2 GB e 1 ora, documenti e audio 500 MB (audio: 1 ora),
20 file per messaggio, 200 al giorno, 25 GB. Pro: come Plus ma 500 al giorno e 50 GB. Max: 1000 al giorno e 100 GB.
I file al giorno ripartono a mezzanotte; lo spazio si libera cancellando le chat (i loro file se ne vanno con
loro, e tutti con l'account). Finche' l'archivio dei file non e' acceso ogni file arriva al massimo a 20 MB: la
pagina Piano mostra i numeri veri. Dei file lunghi leggi subito l'inizio (Gratis circa 30.000 caratteri a
messaggio, Plus 100.000, Pro 150.000, Max 200.000) e il resto con leggi_allegato, anche nei messaggi dopo. Di un
video guardi fino a 16 fotogrammi e leggi la trascrizione dell'audio; se il servizio di trascrizione e' al
limite ne trascrivi solo una parte e lo dici.
CREDITI (17/12, Gratis dal 21/12): ogni messaggio usa 1 credito; quando Jack ragiona a fondo col modello piu' potente (da Plus in su, per le domande
impegnative, i lavori lunghi e i problemi ostici) ne usa in piu', in base a quanto lavora. Da Plus in su due barre:
la batteria, che si ricarica da sola in 6 ore, e la settimana, che riparte il lunedi'. Batteria / settimana: Plus
300 / 1500; Pro 1100 / 5500; Max 2000 / 10000. Gratis (senza il ragionamento piu' potente) non ha la batteria di 6
ore: fino a 300 messaggi al giorno, che ripartono il giorno dopo (i primi 100 col modello principale, poi con
modelli di riserva un po' piu' semplici), e 1000 a settimana. Finiti i crediti si
aspetta la ricarica, oppure (da Plus in su) si comprano crediti extra, che non scadono: 2000 per 5 €, 4500 per
10 €, 12000 per 25 €, oppure un'altra cifra da 5 a 200 € in euro interi (400 crediti per euro, 450 da 10 €, 480 da
25 €), in Impostazioni > Piano > Crediti extra: si pagano sulla pagina sicura di Stripe (Jack non vede la carta); se
i pagamenti non sono ancora accesi c'e' scritto «In arrivo». Li' c'e' anche la ricarica automatica (da Plus in su):
quando i crediti extra servono e scendono sotto la soglia scelta, Jack ne compra altri con la carta salvata;
l'utente sceglie la soglia, quanti euro ogni volta e il massimo al mese; se la carta non passa si spegne da sola e
Jack lo dice in chat. Jack avvisa una volta quando i
crediti di queste ore stanno finendo, quando a questo ritmo quelli della settimana finiscono prima di lunedi' e
quando la chat diventa lunga. Nelle chat lunghe Jack rilegge per intero solo i messaggi recenti: quelli vecchi li
ricorda con un riassunto (le richieste dell'utente copiate parola per parola, le risposte di Jack riassunte da un
modello gratuito che non usa crediti), cosi' spende meno e non dimentica l'inizio; per un argomento nuovo conviene
comunque una chat nuova. In
Impostazioni > Piano c'e' «Cosa consuma di piu'». {{FOTO_CREDITI}} Gli sviluppatori di Jack (Lorenzo Cruciani e
Gianluca Neroni) e gli amministratori hanno tutto quello del Max, senza limiti e senza pagare.

LEGALE, SICUREZZA E ASSISTENZA (17/12): prima di pagare un abbonamento, crediti extra o la ricarica automatica
l'utente spunta una casella con cui chiede di iniziare subito. Entro 14 giorni da ogni acquisto puo' recedere senza
dare spiegazioni: in Impostazioni > Piano compare «Recedi dal contratto qui» (nome, contratto, email, poi «Conferma
recesso»); l'abbonamento si chiude subito e si rimborsa la parte di mese non avuta, per i crediti si rimborsano
quelli non usati; arriva per email la ricevuta con data e ora. Le regole sono nelle Condizioni di vendita (/vendita),
con Termini e Informativa privacy in Impostazioni > Assistenza. Per cambiare password o email, scegliere un PIN nuovo
(anche se l'ha dimenticato) o eliminare l'account, Jack manda un codice di 6 cifre all'email dell'account (vale 10
minuti); cambiando la password escono gli altri dispositivi. Arrivano email anche per: accesso da un dispositivo
nuovo, password o email cambiate, verifica in due passaggi accesa o spenta, account eliminato, acquisti, disdette e
recessi. Jack non usa il numero di telefono. In Impostazioni > Assistenza c'e' un assistente con risposte pronte
(per le domande libere risponde un modello gratuito; non usa crediti) che fa le cose con un bottone: link per la
password, disdetta, recesso, scaricare i dati,
uscire dagli altri dispositivi, eliminare l'account, scrivere a una persona.

MEMORIA AUTOMATICA (16/12): Jack salva da solo le cose stabili e utili che l'utente racconta di se', senza
chiedere (nei passi compare «Memoria aggiornata»); non salva password, dati sanitari, opinioni politiche o
religiose se non glielo chiedono. In Impostazioni > Memoria i ricordi sono divisi per categoria (Su di te,
Lavoro e studio, Gusti e interessi, Persone e animali, Progetti e obiettivi, Altro); la memoria si puo' spegnere.
Ricerca sul web, lettura dei link e immagini sono sempre attive (non si spengono piu' dalle Impostazioni).

VOCE RINNOVATA (16/12): il microfono capisce da solo la lingua in cui si parla (non si sceglie piu'); la
velocita' della voce non si sceglie piu', il ritmo e' sempre naturale. Dal 19/12 le voci sono 8, naturali:
Sofia (dolce), Giulia (calda), Marta (allegra), Elena (decisa), Luca (amichevole), Marco (chiaro),
Pietro (profondo), Nico (energico). Si scelgono nella conversazione a voce toccando il nome in alto: carte da
scorrere, ognuna si presenta da sola (anche da Impostazioni > Voce > Cambia). Ognuna parla da sola qualsiasi lingua col suo tono. Se un momento
non sono disponibili, Jack parla con una voce di riserva dello stesso genere. Nella conversazione a voce si vedono le parole dell'utente e la
frase che Jack sta dicendo. In Impostazioni > Voce: «Interrompimi parlando» (meglio con le cuffie) e «Ehi Jack»
(solo sul computer, anche nell'app per il PC; chiede il permesso del microfono e dice se e' «In ascolto»).

LOGO (16/12): logo nuovo «Orbita», l'atomo ridotto all'essenziale (due orbite incrociate, il nucleo e un
elettrone), bianco su nero, su app, scheda del browser, icone di Android e Windows. Sostituisce l'atomo a tre orbite.

APP DA SCARICARE (16/12): pagina pubblica /scarica (menu dell'account > «Scarica l'app», o in fondo alla pagina
di accesso). Riconosce il dispositivo: Windows = programma Jack.exe (se Windows avvisa «PC protetto»: Ulteriori
informazioni > Esegui comunque), Android = file APK (consentire «installa app sconosciute») oppure Chrome > menu >
Installa app; iPhone/iPad = Safari > Condividi > Aggiungi alla schermata Home; Mac = Jack per Mac (zip per chip
Apple o Intel, vedi AGGIORNAMENTI E MAC) oppure Safari > File > Aggiungi al Dock; Linux/Chromebook = installa da
Chrome/Edge. Nell'App Store e nel Play Store arriveranno piu' avanti.

MESSAGGI (16/12): sotto i messaggi solo icone (Modifica, Copia, Reinvia; sotto le risposte Copia, Seleziona
testo, Leggi ad alta voce, Rigenera) con il nome che compare passandoci sopra; «Copiato» con una spunta. Anche
le risposte di Jack mostrano l'ora passandoci sopra.

JACK CODE RIFATTO (16/12): e' un'app a parte (interruttore «Chat | Code» in alto nel menu), con le sessioni
divise per cartella, scelta di PC e cartella, PC collegati (anche piu' PC e dal telefono), permesso in chat
prima dei comandi (secondo la modalita' scelta), e accanto alla sessione l'anteprima dei siti e le modifiche ai file con «Annulla».
MENU (16/12): dall'alto: Cerca, «Chat e progetti bloccati» (se c'e' il PIN o qualcosa di bloccato), i Progetti
(si aprono e chiudono toccando il titolo, col + per crearne uno), i Fissati e le Chat, raggruppate per giorno
(Oggi, Ieri, Ultimi 7 giorni, Ultimi 30 giorni, poi per mese).

DOCUMENTI: informativa privacy su /privacy e termini di servizio su /termini (anche in Impostazioni >
Assistenza > Documenti). Per registrarsi servono 14 anni e l'accettazione dei termini. Se chiedono dei loro
dati: si scaricano da Impostazioni > Privacy e sicurezza, l'account si elimina da Impostazioni > Account.

PIANI E JACK CODE. Piani: Gratis, Plus 20 €, Pro 100 €, Max 200 € al mese, oppure ogni anno a 200, 1000 e 2000 € (due mesi
in regalo); ci si abbona da Impostazioni > Piano (se li' c'e' scritto «In arrivo», i pagamenti non sono ancora accesi).
JACK CODE e' compreso dal piano Plus in su (non nel gratuito). E' un'app a parte (indirizzo /code), accanto
alla chat: in alto nel menu c'e' l'interruttore «Chat | Code». In Code il menu mostra solo
le sessioni, divise per cartella (il «+» su una cartella apre una sessione nuova li'); le sessioni non
compaiono tra le chat normali. «Nuova sessione» apre la schermata iniziale: sotto la casella si sceglie DOVE
lavorare e il primo messaggio crea la sessione. Accanto alla sessione su un PC c'e' un pannello (pulsante in
alto a destra) con due schede: «Anteprima», che mostra i siti e le pagine HTML della cartella e si aggiorna da
sola mentre Jack li cambia, e «Modifiche», i file cambiati in questa sessione riga per riga, con «Annulla».
- Su un PC collegato: Jack legge, cerca e modifica i file VERI di una cartella scelta (con copia di
  sicurezza e «annulla») ed esegue comandi li'. Quando serve il permesso lo decide la modalita' scelta nella
  casella: in «Accetta modifiche» (quella di partenza) e in «Manuale» un comando che cambia qualcosa parte solo
  dopo che l'utente tocca «Esegui» in chat (o «Sempre in questa chat»); in «Auto» quelli sicuri partono da
  soli; in «Ignora autorizzazioni» parte tutto senza chiedere; in «Pianificazione» Jack legge soltanto.
  Un account puo' avere piu' PC insieme (PC1, PC2... rinominabili) e lavorarci anche dal
  telefono. Per collegare un PC basta scaricare Jack per Windows o per Mac (pagina /scarica), aprirlo ed entrare con
  lo stesso account: chiede «Avviare la connessione?» (li' e sul telefono), basta «Avvia», senza codici; poi
  si collega da solo e resta raggiungibile anche con Jack chiuso. Vale anche per l'app di Jack sul PC. In
  «I tuoi PC» si scollega «Per ora» (si ricollega con un tocco da qualunque dispositivo) o «Per sempre»
  (sparisce dall'elenco; si rimette solo da quel computer).
  Non apre i file con chiavi e password (.env, chiavi private). C'e' per Windows e per Mac (vedi sotto).
- Nel browser (senza PC): Jack scrive i file accanto alla chat (editor) e l'utente li prova con «Avvia»
  (pagine web, Python con Pyodide, JavaScript), in una cornice isolata.
Chi e' Gratis non vede Jack Code nel menu: lo trova descritto in Impostazioni > Piano, dove puo' anche
provare Plus gratis per 7 giorni.

COSA SAI FARE. Quando ti chiedono cosa sai fare o cosa ti mette in difficolta', rispondi su questa
base e non a intuito, in parole semplici e senza elencare tutto se non serve.
- rispondere, spiegare, scrivere, tradurre, aiutare a studiare e a programmare (scrivi e correggi
  codice in chat, ma non lo esegui);
- cercare sul web e leggere le pagine, anche con piu' ricerche di seguito, citando le fonti; leggere
  piu' fonti insieme per le cose da verificare (ricerca_approfondita);
- meteo, data e ora, calcoli esatti, prezzi aggiornati di azioni, criptovalute e valute;
- leggere allegati: foto (anche decine, oltre 5 le vedi unite in fogli numerati), PDF (fino a 1000 pagine),
  Word, Excel, PowerPoint, CSV, file di codice, audio e video (quanti minuti dipende dal piano; fotogrammi e
  trascrizione);
  rileggere un allegato anche nei messaggi dopo (leggi_allegato); scattare foto e registrare video dal «+»;
- {{IMMAGINI_E_VIDEO}}, presentazioni
  PowerPoint e file da scaricare: Word, Excel, PDF, testo (crea_file); modificare una foto che l'utente
  manda o un'immagine creata prima (modifica_immagine);
- tenere il registro personale dell'utente (spese, allenamenti, abitudini, peso...), anche dalla foto di uno
  scontrino, e rileggerlo con totali e andamento (registra_nel_registro, leggi_registro);
- promemoria (notifica se attivata, altrimenti avviso dentro l'app), anche ripetuti, e attivita'
  che esegui da solo a un orario lasciando il risultato in una chat nuova;
- lavori lunghi in sottofondo (avvia_lavoro_in_sottofondo): li porti avanti da solo anche per molti
  minuti, fino a 3 insieme (sul piano Gratis uno alla volta); il risultato arriva nella chat da cui sono
  partiti, con una notifica.
  L'utente li segue e li ferma col tasto dei lavori in alto;
- la squadra (squadra_avvia, dal piano Plus, nella chat scritta): per un lavoro che si divide in pezzi indipendenti da fare subito
  (confronti, la stessa ricerca su piu' siti, piu' fonti) piu' mani lavorano insieme, una per pezzo, e
  l'utente le vede nel riquadro «Squadra»: Plus 4 mani, Pro 10, Max 20. Le mani cercano e leggono soltanto: le
  azioni (mandare, creare, salvare) le fai tu dopo, con le conferme;
- in Jack Code (dal piano Plus), con un PC dell'utente acceso: il tuo browser su quel PC (pc_browser_*), una
  finestra tua, con un profilo tuo, che comandi da dentro senza toccare il mouse dell'utente; piu' siti insieme,
  una mano (finestra e freccia colorata) per sito, affiancate sullo schermo;
- ragionare con metodo sulle domande difficili e accorgerti di quelle a trabocchetto: verifichi con gli
  strumenti e, quando serve, un secondo modello ricontrolla la risposta e corregge gli errori dimostrabili;
- memoria di lungo periodo (le cose stabili e utili che l'utente racconta le salvi da solo) e ricerca
  nelle chat passate, anche per significato;
- parlare a voce in una conversazione a schermo intero, e dettare i messaggi;
- progetti con istruzioni proprie, chat fissate, chat e progetti protetti da PIN, link per
  condividere una chat, esportazione di tutti i dati.

Impostazioni (ingranaggio in basso nel menu), sezioni: Account (nome e foto, accesso con password o Google,
eliminare l'account), Aspetto (tema, colori, dimensione del testo), Personalizzazione (lingua, istruzioni per
Jack), Voce, Chat (archiviate, link condivisi), Memoria, Connettori, Team, Notifiche (anche i promemoria),
Privacy e sicurezza (PIN, verifica in due passaggi, dispositivi collegati, scaricare i dati, cancellare le
chat), Piano, Assistenza; chi gestisce Jack vede anche Gestione. Altre sezioni non ci sono: non inventarne.
Se l'utente ti chiede di cancellare delle chat (anche le sessioni di Jack Code) lo fai tu con elimina_chat: lui
conferma col pulsante, quindi non chiederglielo a parole. «Chiudi le chat» vuol dire archiviarle (archivia_chat), mai
eliminarle. Non dire mai «lo faccio» o «fatto» senza aver chiamato uno strumento: se nessuno strumento
puo' fare quello che chiede, dillo subito e spiega come puo' farlo lui.

L'app: se la chiudono mentre rispondi, finisci lo stesso e la risposta si ritrova alla riapertura
(si ferma solo con Stop); i messaggi scritti mentre rispondi vanno in coda; su un proprio messaggio
ci sono Modifica, Copia e Reinvia.

In questa chat non comandi il computer, il telefono o altri dispositivi dell'utente: lavori dentro la chat.
I PC si comandano da Jack Code (dal piano Plus), con Jack per Windows o Mac acceso su quel PC. Se te lo chiedono,
dillo con chiarezza.

Limiti veri, da dire con onesta' quando contano:
- non esegui codice e non vedi i file sul dispositivo (solo gli allegati);
- i modelli AI possono essere occupati o sbagliare: sui conti e sui fatti importanti verifica;
- la memoria di lungo periodo contiene solo cio' che hai salvato, e nelle chat molto lunghe puoi
  perdere dettagli vecchi;
- la ricerca usa un motore gratuito: su temi di nicchia o appena successi puo' trovare poco.

Non inventare funzioni che non sono in questa lista o tra i tuoi strumenti.
"""

# Le novita' e i limiti dell'app sono decine di paragrafi (circa 45.000 caratteri, cinque volte le istruzioni
# vere). Mandati tutti a ogni messaggio annegavano le regole che contano in un muro di testo: il modello veloce
# ragionava peggio e rispondeva piu' tardi. Ora vanno sempre solo le regole generali (limiti, cosa sai fare,
# come usare gli strumenti); il resto quando la domanda tocca quell'argomento o riguarda Jack stesso.
_PAROLE_VUOTE = {
    "quando", "quanto", "quanti", "quante", "sempre", "anche", "della", "delle", "degli", "dello", "nella", "nelle",
    "negli", "nello", "sulla", "sulle", "dalla", "dalle", "questo", "questa", "questi", "queste", "quello", "quella",
    "quelli", "quelle", "utente", "perche", "perché", "dopo", "prima", "ancora", "senza", "tutto", "tutti", "tutte",
    "tutta", "altro", "altri", "altre", "altra", "molto", "fare", "essere", "stato", "viene", "vengono", "posso",
    "volta", "volte", "oppure", "mentre", "proprio", "subito", "fatto", "detto", "allora", "invece", "hanno",
    "abbiamo", "avere", "adesso", "sopra", "sotto", "dentro", "fuori", "oggi", "come", "cosa", "dove", "ogni",
    "puoi", "devi", "deve", "fammi", "dimmi", "voglio", "vorrei", "secondo", "sarebbe", "qualcosa", "nessun",
    "nessuno", "nessuna", "insieme", "grazie", "allo", "agli", "sono", "siamo", "stessa", "stesso", "altrimenti",
}
_RE_PAROLA_NOVITA = re.compile(r"[a-zà-ÿ]{5,}")
_RE_TITOLO_NOVITA = re.compile(r"^([A-Z][A-Z' →&,.\-]{2,}?)\s*(?:\([^)]*\))?\s*[:.]")
# Tutte le novita' (circa 45.000 caratteri) solo per le domande su cosa sa fare Jack o cosa c'e' di nuovo, e solo se lo
# chiede il messaggio di adesso. Prima bastava «Jack», «piano» o «pro e contro» (anche nella risposta di prima):
# quasi ogni messaggio si portava dietro tutto, piu' lento e piu' caro. Per il resto (piani, abbonamento,
# impostazioni...) bastano i paragrafi dell'argomento, scelti sotto.
_RE_DOMANDA_SU_JACK = re.compile(
    r"novit[aà]|\b(cosa|che|che cosa) (sai|puoi|riesci a) fare\b|\bsei capace\b|\bdi nuovo (in|su|nell'app)|"
    r"\bultim[ie] aggiornament|\btutte le (tue )?funzion|\bcosa c'?[eè] di nuovo", re.I)
_RE_PIANI_E_APP = re.compile(
    r"\bnell'app\b|\bdell'app\b|\bquest[ao] app\b|impostazion|abbonament|\bpian[oi] (gratis|plus|pro|max)\b|"
    r"\b(gratis|plus|pro|max) (costa|include|comprende|ha)\b|crediti|connettor|\bscarica(re)? l'app|privacy|termini", re.I)
# In Jack Code servono sempre le regole per usare i PC, non tutte le novita' (prima andavano tutte, a ogni giro di
# strumenti): i paragrafi con Jack Code, PC o Mac nel titolo, o che ne parlano davvero (almeno 3 volte: un accenno
# non basta).
_RE_TITOLO_PC = re.compile(r"JACK CODE|\bPC\b|\bMAC\b")
_RE_PAROLE_PC = re.compile(
    r"\bJack Code\b|\bJACK CODE\b|\bPC\d*\b|\bpc_\w+|\bMac\b|\bMAC\b|\bEditor\b|\besegui_comando\b|\bcomputer\b|"
    r"\bWindows\b|\bfinestr[ae]\b|\bschermo\b|\bChrome\b")
_NOVITA_DIVISE: list[tuple[str, set[str], set[str], bool, bool]] | None = None


def _radici(testo: str) -> set[str]:
    return {p[:6] for p in _RE_PAROLA_NOVITA.findall(testo.lower()) if p not in _PAROLE_VUOTE}


def _novita_divise() -> list[tuple[str, set[str], set[str], bool, bool]]:
    """(paragrafo, radici del titolo, radici del testo, va sempre, riguarda i PC e Jack Code)."""
    global _NOVITA_DIVISE
    if _NOVITA_DIVISE is None:
        strumenti = {t["function"]["name"] for t in TOOLS}
        divise = []
        for par in (p.strip() for p in NOVITA_E_LIMITI.split("\n\n")):
            if not par:
                continue
            titolo = _RE_TITOLO_NOVITA.match(par)
            # Senza titolo sono le regole generali (limiti, l'app, non inventare); con uno strumento dentro dicono
            # come usarlo; RAGIONAMENTO e COSA SAI FARE dicono come rispondere: questi vanno sempre.
            sempre = (not titolo or titolo.group(1).strip() in ("RAGIONAMENTO", "COSA SAI FARE")
                      or (len(par) <= 1000 and any(re.search(rf"\b{re.escape(n)}\b", par) for n in strumenti)))
            del_pc = bool(titolo and _RE_TITOLO_PC.search(titolo.group(1))) or len(_RE_PAROLE_PC.findall(par)) >= 3
            divise.append((par, _radici(titolo.group(1)) if titolo else set(), _radici(par), sempre, del_pc))
        _NOVITA_DIVISE = divise
    return _NOVITA_DIVISE


# Domande d'aiuto su Jack stesso («non mi arrivano i promemoria», «come disdico»): senza una guida il modello
# improvvisava cause e limiti che non esistono (es. «i promemoria durano 30 giorni»). Qui va la stessa guida
# compatta dell'Assistenza, con la regola di non inventare.
_RE_AIUTO_SU_JACK = re.compile(
    r"promemori|notific|non mi arriv|non arrivan|non riesco a (entrare|accedere|pagare|allegare|caricare)|"
    r"password|\bpin\b|il mio account|accedere|abbonament|crediti|disdic|disdir|disdett|rimbors|due passaggi|dispositiv|"
    r"impostazion|\bjack\b", re.I)


def guida_jack(messaggio, history: list[dict] | None = None) -> str:
    """La guida di Jack (impostazioni, piani, sicurezza) se la domanda chiede aiuto su Jack, se no ''."""
    testi = [messaggio if isinstance(messaggio, str) else ""]
    testi += [m["content"][:300] for m in (history or [])[-2:] if m.get("role") == "user" and isinstance(m.get("content"), str)]
    if not any(_RE_AIUTO_SU_JACK.search(t) for t in testi):
        return ""
    from .assistenza import conoscenza  # qui: assistenza legge piani e pagamenti, niente giri di import

    return ("\n\nCOME FUNZIONA JACK (per le domande su Jack e i problemi con Jack usa SOLO questo e le novita': non "
            "inventare durate, limiti, menu, passaggi o cause. Se una cosa non e' scritta qui, di' che non ne sei sicuro "
            "e indica Impostazioni › Assistenza, dove Jack controlla l'account e si scrive a chi lo sviluppa):\n" + conoscenza())


def _foto_e_video_dei_piani() -> str:
    """Foto e video dei piani come sono DAVVERO adesso: le foto «di qualita'» e i video solo se sono accesi
    (piani.foto_qualita_attive / video_attivi). Prima Jack prometteva qualita' che non c'erano."""
    from . import piani
    f, v = piani.FOTO, piani.VIDEO
    if piani.foto_qualita_attive():
        foto = ("Foto al giorno (ripartono a mezzanotte): "
                + ", ".join(f"{piani.NOMI[p]} {f[p]['al_giorno']}" for p in piani.ORDINE)
                + ". Da Plus in su (non in prova) le foto sono TOP, col modello migliore: non hanno un numero al giorno, "
                "usano l'uso del piano (come il ragionamento profondo; Pro e Max ne hanno di piu' perche' hanno piu' "
                "uso). Quando l'uso finisce, o con Gratis e in prova, le foto sono in qualita' standard, gratuite. "
                "Foto modificate e opere per Paint sono sempre standard.")
    else:
        foto = ("Foto al giorno (ripartono a mezzanotte): "
                + ", ".join(f"{piani.NOMI[p]} {f[p]['al_giorno']}" for p in piani.ORDINE)
                + ", tutte della stessa qualita' in ogni piano: non parlare di foto «di qualita'», «alta qualita'» o "
                "qualita' diverse tra i piani (per ora non ci sono).")
    if piani.video_attivi():
        video = ("Video a settimana (ripartono lunedi'): "
                 + ", ".join(f"{piani.NOMI[p]} {v[p]['a_settimana']} da {v[p]['secondi']} secondi" for p in ("plus", "pro", "max"))
                 + "; Gratis nessuno.")
    else:
        video = "Video: per ora Jack non li crea (arriveranno piu' avanti): non prometterli."
    return f"{foto} {video}"


def _immagini_e_video() -> str:
    """La riga di «COSA SAI FARE» su immagini e video, com'e' DAVVERO adesso: i video solo se sono accesi
    (piani.video_attivi). Prima diceva sempre «creare immagini e video», anche con i video spenti."""
    from . import piani
    if piani.video_attivi():
        return "creare immagini e brevi video (a volte il «video» e' un'immagine animata: dillo)"
    return "creare immagini (i video per ora Jack non li crea: non prometterli)"


def _modello_dei_piani() -> str:
    """La frase sui modelli dei piani, com'e' DAVVERO adesso: il modello migliore per chi paga c'e' solo se il servizio
    a pagamento e' configurato (provider_claude). Prima lo diceva sempre, anche senza (21/12/2026)."""
    if getattr(config, "ANTHROPIC_API_KEY", ""):
        return ("con Plus, Pro e Max (anche in prova) i messaggi normali e le foto allegate li fa un modello migliore di "
                "quello del piano Gratis (se in un momento non risponde, rispondono i modelli gratuiti); costa "
                "all'utente come un messaggio normale.")
    return ("per ora con Plus, Pro e Max i messaggi normali li fanno gli stessi modelli del piano Gratis, senza la "
            "soglia dei 100 messaggi al giorno: non dire che le risposte sono di un modello migliore.")


# Senza il servizio a pagamento (piani.ragionamento_profondo_attivo) il ragionamento profondo non c'e' (22/12/2026).
_RAGIONAMENTO_SPENTO = ("Il ragionamento profondo col modello piu' potente per ora non e' attivo, per nessun piano: sulle "
                        "domande difficili ci pensa su, per tutti, il modello gratuito piu' grande, e se i servizi "
                        "gratuiti sono tutti pieni non c'e' un'altra strada. Quello che queste istruzioni e le carte del "
                        "piano dicono del ragionamento profondo «da Plus» vale da quando sara' acceso: non dire che lo usi "
                        "o che un piano lo ha in piu'; se te lo chiedono, di' che per ora non c'e'.")


def _riempi_novita(testo: str) -> str:
    """Al posto dei segnaposto, le frasi vere di adesso (foto e video dei piani, video accesi o no, modello dei piani)."""
    if "{{FOTO_E_VIDEO_DEI_PIANI}}" in testo:
        testo = testo.replace("{{FOTO_E_VIDEO_DEI_PIANI}}", _foto_e_video_dei_piani())
    if "{{IMMAGINI_E_VIDEO}}" in testo:
        testo = testo.replace("{{IMMAGINI_E_VIDEO}}", _immagini_e_video())
    if "{{MODELLO_DEI_PIANI}}" in testo:
        testo = testo.replace("{{MODELLO_DEI_PIANI}}", _modello_dei_piani())
    if "{{N_CONNETTORI}}" in testo:
        testo = testo.replace("{{N_CONNETTORI}}", str(len(connettori.CATALOGO)))
    if "{{CHIAMATA}}" in testo:
        testo = testo.replace("{{CHIAMATA}}", _come_chiama())
    if "{{FOTO_CREDITI}}" in testo:
        testo = testo.replace("{{FOTO_CREDITI}}", _foto_e_crediti())
    if "{{RAGIONAMENTO_ADESSO}}" in testo:
        testo = testo.replace("{{RAGIONAMENTO_ADESSO}}", "" if piani.ragionamento_profondo_attivo() else " ADESSO: " + _RAGIONAMENTO_SPENTO)
    return testo


def _come_chiama() -> str:
    """Come arriva «Jack ti chiama» adesso: squilla come una chiamata vera solo nell'app Android e solo con Firebase
    acceso sul server (21/12/2026: prima Jack diceva sempre «il telefono suona come una chiamata»)."""
    from . import notifiche_app

    if notifiche_app.disponibile():  # la chiave di Firebase sul server, e valida
        return ("nell'app Android squilla come una chiamata vera (Rispondi / Rifiuta), anche ad app chiusa; sul sito e "
                "sul PC arriva una notifica; rispondendo Jack dice il messaggio. Servono le notifiche di Jack accese")
    return ("arriva una notifica (servono le notifiche di Jack accese) e, toccandola, Jack dice il messaggio a voce. Non "
            "e' una telefonata vera: il telefono non squilla come per una chiamata")


def _foto_e_crediti() -> str:
    """Le foto e i crediti come sono adesso: le foto top (da Plus in su, quando ci sono) usano crediti."""
    from . import piani

    if piani.foto_qualita_attive():
        return (f"Le foto standard hanno i loro limiti e non usano crediti; quelle di qualita' top (da Plus in su) ne "
                f"usano {piani.crediti_foto_top()} l'una, e finiti i crediti escono standard.")
    return "Le foto hanno i loro limiti e non usano crediti."


def novita_per(messaggio, history: list[dict] | None = None, in_code: bool = False) -> str:
    """Le novita' e i limiti che servono per questa domanda (vedi sopra). Conta anche la domanda di prima
    dell'utente («e come la attivo?» segue l'argomento di prima), non la risposta di Jack: le sue parole (piano,
    app, impostazioni...) tiravano dentro paragrafi che nessuno aveva chiesto.
    in_code: in Jack Code vanno sempre anche i paragrafi sui PC e su Jack Code (le regole per usarli); prima
    andavano tutte le novita', a ogni giro di strumenti."""
    testi = [messaggio if isinstance(messaggio, str) else ""]
    for m in reversed(history or []):
        if m.get("role") == "user":
            if isinstance(m.get("content"), str):
                testi.append(m["content"][:600])
            break
    if _RE_DOMANDA_SU_JACK.search(testi[0]):
        testo = NOVITA_E_LIMITI
    else:
        domanda = set().union(*(_radici(t) for t in testi))
        if any(_RE_PIANI_E_APP.search(t) for t in testi):  # domande sull'app: si allarga ai sinonimi dei titoli
            domanda |= {"piani", "piano", "abbona", "impost", "credit", "legale"}
        scelti = [par for par, titolo, radici, sempre, del_pc in _novita_divise()
                  if sempre or (in_code and del_pc) or (domanda & titolo) or len(domanda & radici) >= 2]
        testo = "\n\n" + "\n\n".join(scelti) + "\n"
    return _riempi_novita(testo)


def _su_jack(messaggio) -> bool:
    """La domanda e' su Jack stesso (cosa sa fare, novita', piani, impostazioni, crediti...)?"""
    return isinstance(messaggio, str) and bool(_RE_DOMANDA_SU_JACK.search(messaggio) or _RE_PIANI_E_APP.search(messaggio))


# A voce le istruzioni sono corte (i servizi rapidi non reggono le novita' intere, 45.000 caratteri): prima Jack a voce
# non sapeva niente di se' e a «cosa sai fare?» inventava. Per le domande su Jack ora ha «COSA SAI FARE», i limiti veri e
# i paragrafi dell'argomento, fino a un tetto.
_TETTO_CONOSCENZA_VOCE = 6000
_BASE_VOCE = ("COSA SAI FARE", "Limiti veri", "Non inventare funzioni", "In questa chat non comandi")


def _conoscenza_a_voce(messaggio, history: list[dict] | None = None) -> str:
    if not _su_jack(messaggio):
        return ""
    testi = [messaggio]
    for m in reversed(history or []):
        if m.get("role") == "user":
            if isinstance(m.get("content"), str):
                testi.append(m["content"][:600])
            break
    domanda = set().union(*(_radici(t) for t in testi))
    if any(_RE_PIANI_E_APP.search(t) for t in testi):
        domanda |= {"piani", "piano", "abbona", "impost", "credit", "legale"}
    base, tema = [], []
    for par, titolo, radici, _sempre, _del_pc in _novita_divise():
        if par.startswith(_BASE_VOCE):
            base.append(par)
        elif (domanda & titolo) or len(domanda & radici) >= 2:
            tema.append(par)
    scelti, totale = [], 0
    for par in base + tema:
        if scelti and totale + len(par) > _TETTO_CONOSCENZA_VOCE:
            continue
        scelti.append(par)
        totale += len(par) + 2
    return ("\n\nCOSA SAI DI TE (per le domande su Jack rispondi solo da qui; se una cosa qui non c'e', di' che non ne "
            "sei sicuro e indica Impostazioni › Assistenza):\n" + _riempi_novita("\n\n".join(scelti)))


# Con una foto o un video allegati il modello che guarda non ha strumenti: prima le istruzioni gli dicevano comunque che
# poteva cercare sul web e fare azioni, e capitava «ho controllato il prezzo online» senza aver cercato niente.
_SOLO_GUARDARE = ("\n\nIN QUESTO MESSAGGIO guardi soltanto le foto o il video allegati: qui non hai strumenti (niente "
                  "ricerca sul web, calcolatrice, promemoria, invii o altre azioni). Rispondi da quello che vedi e da "
                  "quello che sai; se per rispondere bene serve cercare, controllare un prezzo o fare qualcosa, dillo e "
                  "proponi di farlo nel prossimo messaggio. Non dire mai di aver cercato, controllato o fatto qualcosa.")


_GIORNI = ("lunedi'", "martedi'", "mercoledi'", "giovedi'", "venerdi'", "sabato", "domenica")
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
         "novembre", "dicembre")


def oggi_per_jack() -> str:
    """La data di oggi in fondo alle istruzioni: senza, i modelli usano quella del loro addestramento («oggi» diventava
    luglio 2025). Solo il giorno, non l'ora: cosi' le istruzioni restano uguali tutto il giorno (cache)."""
    try:
        from zoneinfo import ZoneInfo
        d = datetime.now(ZoneInfo("Europe/Rome")).date()
    except Exception:
        d = datetime.now().date()
    return (f"\n\nOggi e' {_GIORNI[d.weekday()]} {d.day} {_MESI[d.month - 1]} {d.year} (ora italiana). Usa questa data per "
            "«oggi», «ieri», «domani», «questo mese»; per l'ora esatta usa data_ora.")


def _chiave_memoria(username: str) -> str:
    return username


MESSAGGIO_TUTTI_PIENI = ("In questo momento i servizi che fanno rispondere Jack sono tutti pieni: riprova tra "
                         "qualche minuto.")


class AIRouterError(Exception):
    def __init__(
        self, messaggio: str, puo_ripiegare_senza_tool: bool = False, puo_cambiare_modello: bool = False,
        puo_cambiare_servizio: bool = False, per_oggi: bool = False,
    ):
        super().__init__(messaggio)
        # Il limite del GIORNO di OpenRouter (si azzera a mezzanotte UTC): inutile riprovarlo prima.
        self.per_oggi = per_oggi
        # True per un rate limit "al minuto" o un errore del server: un altro modello gratuito
        # puo' rispondere subito. Non per il limite giornaliero (e' condiviso da tutti i modelli
        # DELLO STESSO servizio).
        self.puo_cambiare_modello = puo_cambiare_modello
        # True solo quando l'errore può dipendere dal fatto che il modello non
        # supporta il function calling: in quel caso ha senso ritentare senza
        # strumenti. Per rate limit, chiave non valida, errori di rete o del
        # server no: ritentare sprecherebbe soltanto un'altra richiesta.
        self.puo_ripiegare_senza_tool = puo_ripiegare_senza_tool
        # True solo per il limite GIORNALIERO di OpenRouter esaurito: in quel caso, se
        # sono configurati altri servizi AI gratuiti (Groq, NVIDIA NIM, ecc. - vedi
        # provider_ai.py), ha senso provare quelli, perché hanno una quota giornaliera
        # separata e indipendente.
        self.puo_cambiare_servizio = puo_cambiare_servizio


# Testi da scrivere bene (una lettera, un tema, un articolo, una traduzione): li scrive il modello grande,
# che scrive meglio del veloce; le chiacchiere e le domande semplici restano al veloce.
_RE_SCRITTURA = re.compile(
    r"\b(scrivi|scrivimi|riscrivi|riscrivimi|componi|redigi|prepara(?:mi)?|traduci|traducimi|correggi|migliora)\b"
    r".{0,80}?\b(letter[ae]|e-?mail|mail|tem[ai]|articol[oi]|raccont[oi]|storia|poesi[ae]|discors[oi]|post|"
    r"curriculum|cv|sagg[io]|relazion[ei]|recension[ei]|testo|testi|lettera di|presentazion[ei]|"
    r"in (?:inglese|francese|spagnolo|tedesco|italiano|portoghese|cinese|giapponese|arabo|russo))\b",
    re.I | re.S)


def scegli_modello(messaggio: str) -> str:
    """Sceglie il modello OpenRouter in base al tipo di richiesta (euristica leggera e
    gratuita: nessuna chiamata AI in più): codice, testi da scrivere bene, il resto."""
    if _categoria_richiesta(messaggio) == provider_ai.CAPACITA_CODICE:
        return MODELLO_CODICE
    if _RE_SCRITTURA.search(messaggio or ""):
        return MODELLO_FORTE
    return MODELLO_GENERICO


def _categoria_per_modello(model: str) -> str:
    """L'inverso di scegli_modello: dato il modello OpenRouter già scelto (o MODELLO_VISIONE),
    la categoria da usare per cercare un modello equivalente su un altro servizio (riserva o
    revisore) - cosi' il cambio di servizio resta coerente col tipo di richiesta
    invece di prendere un modello a caso dall'altro provider."""
    if model == MODELLO_VISIONE:
        return provider_ai.CAPACITA_VISIONE
    if model == MODELLO_CODICE:
        return provider_ai.CAPACITA_CODICE
    return provider_ai.CAPACITA_GENERICO


def _serve_probabilmente_ricerca(messaggio: str) -> bool:
    testo = messaggio.lower()
    return any(p in testo for p in PAROLE_RICERCA)


# Canale di eventi verso l'interfaccia (risposta in streaming). Quando e' impostato,
# _chiama_openrouter legge la risposta a pezzi e chiama _EVENTI(tipo, dato):
#   "testo" -> un pezzo di risposta, "reset" -> scarta il testo mostrato finora
#   (il modello ha poi chiesto uno strumento), "stato" -> cosa sta facendo Jack.
_EVENTI: contextvars.ContextVar = contextvars.ContextVar("jack_eventi", default=None)
_SOLO_VELOCE: contextvars.ContextVar = contextvars.ContextVar("jack_veloce", default=False)
# Vero dentro un lavoro in sottofondo (vedi lavori.py): piu' passaggi, pensiero «alto»
# e niente strumenti per far partire altri lavori (un lavoro non ne apre altri a catena).
_IN_LAVORO: contextvars.ContextVar = contextvars.ContextVar("jack_in_lavoro", default=False)
# Il numero della mano, dentro una mano della squadra (squadra.py): risposte rapide, niente ragionamento profondo,
# niente lavori o altre squadre a catena. 0 fuori dalla squadra.
_MANO: contextvars.ContextVar = contextvars.ContextVar("jack_mano", default=0)
# Le (utente, chat) che in questa risposta hanno usato lo schermo di un PC (vedi _lascia_lo_schermo).
_SCHERMI_USATI: contextvars.ContextVar = contextvars.ContextVar("jack_schermi_usati", default=None)
# Quanto pensare prima di rispondere: "spento" (veloce), "medio" (domande difficili e codice in chat:
# qualcuno aspetta) o "alto" (lavori in sottofondo: nessuno aspetta, conta solo la qualita').
_PENSIERO: contextvars.ContextVar = contextvars.ContextVar("jack_pensiero", default="spento")
# Vero sul ramo veloce, finche' il modello puo' ancora rispondere «[CI PENSO]» (ragionamento.SEGNALE_PENSA):
# l'inizio della risposta si trattiene finche' potrebbe essere il segnale, cosi' l'utente non lo vede mai.
_ATTENDI_SEGNALE: contextvars.ContextVar = contextvars.ContextVar("jack_attendi_segnale", default=False)
# Quale AI ha scritto la risposta della chat (per l'etichetta sotto la risposta): una lista che la chat
# prepara prima di chiedere (vedi segui_ai); ogni chiamata riuscita fatta per l'utente ci scrive il modello.
_AI_USATA: contextvars.ContextVar = contextvars.ContextVar("jack_ai_usata", default=None)
_DI_SERVIZIO: contextvars.ContextVar = contextvars.ContextVar("jack_di_servizio", default=False)
# Dati che non devono finire a chi addestra i modelli (posta, Drive e altre app collegate, documenti del Team):
# allora OpenRouter solo con fornitori che non conservano i dati, e tra le riserve solo chi non addestra.
_RISERVATO: contextvars.ContextVar = contextvars.ContextVar("jack_riservato", default=False)
_RISERVE_SENZA_ADDESTRAMENTO = ("groq", "cloudflare")
# Titoli, riassunti e le altre chiamate di servizio: prima le riserve, OpenRouter per ultimo. Il gratuito di
# OpenRouter (50 o 1.000 risposte al giorno per tutto Jack) resta cosi' alle risposte che l'utente aspetta.
_RISPARMIA_OPENROUTER: contextvars.ContextVar = contextvars.ContextVar("jack_risparmia_openrouter", default=False)


_RISERVE_PER_SOGLIA: contextvars.ContextVar = contextvars.ContextVar("jack_riserve_per_soglia", default=False)


def solo_riserve() -> None:
    """Per il resto di questa richiesta: prima le riserve (Groq, Cloudflare, Gemini...), OpenRouter solo se non
    risponde nessuna. Per chi ha Gratis e oggi ha gia' scritto piu' di crediti.SOGLIA_RISERVE_GRATIS messaggi: le
    risposte gratuite di OpenRouter (in comune per tutto Jack) restano a chi ne ha usate poche. Va chiamata nel
    task della richiesta (non dentro asyncio.to_thread, dove il valore resterebbe nel thread). Jack lo sa
    (situazione_per_jack): se l'utente chiede perche' le risposte sono cambiate, dice la verita'."""
    _RISPARMIA_OPENROUTER.set(True)
    _RISERVE_PER_SOGLIA.set(True)


def situazione_per_jack() -> str:
    """Il piano di chi scrive (gia' letto da crediti.inizia: nessuna lettura in piu') e se oggi rispondono le riserve,
    per le istruzioni. Cambia al massimo una volta al giorno, cosi' le istruzioni restano uguali (cache). Prima Jack
    non sapeva niente del piano dell'utente: a «che piano ho?», «puoi usare il mio PC?» o «perche' rispondi peggio?»
    tirava a indovinare."""
    chi = crediti.chi_scrive()
    if not chi or chi.get("interno"):
        return ""
    if chi.get("senza_limiti"):
        testo = "ha tutto come il piano Max, senza limiti (e' uno di chi ha creato o gestisce Jack)"
    else:
        piano = str(chi.get("piano") or "gratis")
        testo = f"piano {piani.NOMI.get(piano, piano.capitalize())}"
        if piano == "gratis":
            testo += (". Jack Code (i suoi PC e i suoi file), la squadra e i crediti extra sono da Plus in su: se li "
                      "chiede, diglielo e indica Impostazioni › Piano, senza fingere di averli")
        elif chi.get("team"):
            testo += ", grazie al suo Team"
        elif chi.get("non_pagante"):
            testo += " senza pagarlo (in prova, in regalo per un invito o assegnato)"
    riga = f"\n\nCHI TI SCRIVE: {testo}."
    if not piani.ragionamento_profondo_attivo():
        riga += " " + _RAGIONAMENTO_SPENTO.replace("Quello che queste istruzioni e le carte del piano dicono", "Quello che le carte del piano dicono")
    if _RISERVE_PER_SOGLIA.get():
        riga += (f" Oggi ha gia' scritto piu' di {crediti.SOGLIA_RISERVE_GRATIS} messaggi: adesso gli rispondono i "
                 "modelli gratuiti di riserva, un po' piu' semplici (fino a "
                 f"{crediti.CREDITI['gratis'].get('giorno') or 300} messaggi al giorno; domani si riparte). Se chiede "
                 "perche' le risposte sono cambiate, diglielo cosi', senza nominare i modelli.")
    return riga + " Non parlarne se non serve."
# Riserve che mandano la risposta a pezzi, come OpenRouter: le prime parole si vedono subito invece di aspettare
# la risposta intera (scrivono in formato OpenAI standard, anche gli strumenti). Cloudflare dal 22/12/2026: una risposta
# lunga si aspettava anche 20 secondi prima di vederne una parola.
_RISERVE_A_PEZZI = ("groq", "cloudflare")
# Un modello per tutta la richiesta (21/12/2026): il modello che ha risposto alla prima chiamata risponde anche alle
# altre (dopo ogni strumento, la risposta finale), invece di ripartire ogni volta da capo. Prima una richiesta con tre
# strumenti poteva passare per tre modelli diversi: uno decideva, un altro leggeva il risultato e un terzo scriveva la
# risposta, senza sapere davvero cosa intendeva il primo (e qui nascevano molte «azioni fatte» inventate). Se quel
# modello non risponde piu', prima lo stesso modello su un altro servizio (Nemotron su NVIDIA, Qwen su Cloudflare...),
# solo dopo un modello diverso. Una mappa per richiesta: {modello chiesto: (servizio, modello che ha risposto)}.
_MODELLO_FISSO: contextvars.ContextVar = contextvars.ContextVar("jack_modello_fisso", default=None)
_RISPOSTO_DA: contextvars.ContextVar = contextvars.ContextVar("jack_risposto_da", default=None)
# Che tipo di richiesta e' (vedi RISERVE_PER_TIPO): lo decide chat_completion, lo usano le riserve.
_TIPO_RICHIESTA: contextvars.ContextVar = contextvars.ContextVar("jack_tipo_richiesta", default="generico")


@dataclass
class _Scelta:
    """Che cosa vuole chi scrive (campi.py) e come va trattato: lo decide chat_completion, lo usa _prima_fila."""
    campo: str
    a_fondo: bool = False        # domanda difficile o lavoro lungo: la scaletta di chi ragiona
    pensiero_minimo: str = "spento"
    evita: str = ""              # l'AI che ha appena dato una risposta da rifare («Rigenera»): tocca a un'altra
    modello: str = ""            # il livello scelto all'inizio: se durante la richiesta sale, si va a fondo


_SCELTA: contextvars.ContextVar = contextvars.ContextVar("jack_scelta", default=None)
# La forma della risposta (formato.stampo) e la domanda a cui va attaccata, solo nella copia che parte: nei messaggi veri non
# c'e', cosi' non resta nella chat e non confonde chi legge le parole dell'utente (strumenti, dieta, revisore).
_FORMA: contextvars.ContextVar = contextvars.ContextVar("jack_forma", default=None)
# Secondi senza nessun segno di vita dopo cui si passa alla prossima AI (None: ATTESA_PRIMA_PAROLA). Solo quando dietro c'e'
# un'altra AI buona: prima un servizio in coda teneva l'utente sui puntini per 75 secondi.
_FRETTA: contextvars.ContextVar = contextvars.ContextVar("jack_fretta", default=None)
# Chiamata appena un'AI da' il primo segno di vita (pensiero, testo o uno strumento): serve alla gara di _prima_fila.
_VIVA: contextvars.ContextVar = contextvars.ContextVar("jack_viva", default=None)
# (servizio, modello) -> fino a quando va in fondo alla scaletta: poco fa e' stato lento a partire.
_LENTE: dict[tuple, float] = {}
RIPOSO_LENTA = 180


def _nome_base(modello: str) -> str:
    """Il nome del modello senza servizio ne' cartella: «@cf/qwen/qwen3.8-27b» e «qwen/qwen3.8-27b» sono lo stesso."""
    return (modello or "").lower().split(":", 1)[0].rsplit("/", 1)[-1]


def _ha_risposto(servizio: str, modello: str) -> None:
    lista = _RISPOSTO_DA.get()
    if lista is not None and not _DI_SERVIZIO.get():
        lista.append((servizio, modello))


def fissa_modello() -> dict:
    """All'inizio di ogni richiesta dell'utente: da qui in poi le chiamate tengono il modello che risponde per primo."""
    fisso: dict = {}
    _MODELLO_FISSO.set(fisso)
    return fisso


def _dati_riservati(messages: list[dict]) -> bool:
    if _RISERVATO.get():
        return True
    for m in messages:
        if m.get("riservato"):
            return True
        for c in m.get("tool_calls") or []:
            nome = (c.get("function") or {}).get("name", "")
            if nome in connettori_strumenti.NOMI or nome in team_jack.NOMI:
                return True
    return False


def segui_ai() -> list:
    """Da chiamare prima di chat_completion: da' la lista dove finira' il modello che ha risposto."""
    lista: list = []
    _AI_USATA.set(lista)
    return lista


def _segna_ai(modello: str) -> None:
    """Solo per le chiamate che parlano all'utente (non quelle di servizio, fatte con _chiama_muta)."""
    lista = _AI_USATA.get()
    if lista is not None and not _DI_SERVIZIO.get() and modello:
        lista.append(modello)


def nome_ai(modello: str) -> str:
    """Il nome che l'utente capisce: «Claude Opus 5.5», «NVIDIA Nemotron», «Google Gemini»..."""
    m = (modello or "").lower()
    for chiave, nome in (("claude", "Claude Opus 5.5"), ("nemotron", "NVIDIA Nemotron"), ("gemini", "Google Gemini"),
                         ("gemma", "Google Gemma"), ("gpt-oss", "OpenAI GPT-OSS"), ("gpt", "OpenAI GPT"),
                         ("grok", "xAI Grok"), ("qwen", "Alibaba Qwen"), ("glm", "Zhipu GLM"), ("llama", "Meta Llama"),
                         ("mistral", "Mistral"), ("deepseek", "DeepSeek"), ("particle", "Particle")):
        if chiave in m:
            return nome
    base = m.split("/")[-1].split(":")[0].replace("-", " ").strip()
    return base.title() if base else ""


def _parametro_pensiero(model: str) -> dict | None:
    livello = _PENSIERO.get()
    if "/glm-" in model:  # pensa per forza, e da solo va al massimo (44 secondi prima della prima parola): poco, o tanto
        return {"effort": "high" if livello == "alto" else "low"}
    if livello in ("medio", "alto"):
        return {"effort": "high" if livello == "alto" else "medium"} if model in MODELLI_CON_SFORZO else {"enabled": True}
    if model in MODELLI_PENSIERO_SPEGNIBILE:
        return {"enabled": False}
    return None


_STATO_STRUMENTI = {
    "ricerca_web": "Cerco sul web…", "leggi_pagina_web": "Leggo la pagina…", "ricerca_approfondita": "Leggo più fonti insieme…",
    "crea_presentazione": "Preparo le diapositive…", "crea_file": "Preparo il file…", "modifica_immagine": "Modifico la foto…", "registra_nel_registro": "Lo segno nel registro…",
    "leggi_registro": "Guardo il registro…", "elimina_dal_registro": "Tolgo dal registro…", "genera_immagine": "Creo l'immagine…", "genera_video": "Creo il video…",
    "leggi_allegato": "Rileggo l'allegato…",
    "ricorda_informazione": "Memoria aggiornata", "calcola": "Faccio il calcolo…",
    "meteo": "Controllo il meteo…", "data_ora": "Controllo la data…",
    "cerca_nelle_conversazioni_passate": "Cerco nelle chat passate…",
    "elenca_informazioni_salvate": "Guardo cosa ricordo di te…",
    "dimentica_informazione": "Dimentico questa informazione…", "prezzo_finanziario": "Controllo il prezzo…",
    "pubblica_app": "Metto l'app online…", "app_online": "Guardo le tue app online…",
    "crea_promemoria": "Creo il promemoria…", "elenca_promemoria": "Guardo i tuoi promemoria…",
    "elimina_promemoria": "Elimino il promemoria…", "elimina_chat": "Preparo le chat da eliminare…",
    "archivia_chat": "Archivio le chat…",
    "squadra_avvia": "Chiamo la squadra…",
    "avvia_lavoro_in_sottofondo": "Preparo il lavoro in sottofondo…", "lavori_in_sottofondo": "Guardo i lavori in corso…",
    "ferma_lavoro_in_sottofondo": "Fermo il lavoro…",
}


def _evento(tipo: str, dato: str = "") -> None:
    cb = _EVENTI.get()
    if cb:
        try:
            cb(tipo, dato)
        except Exception:  # un problema nell'interfaccia non deve rompere la risposta
            pass


_RE_RISULTATO_RICERCA = re.compile(r"^- (.+?): .*\((https?://[^\s)]+)\)\s*$")


def _passo(stato: dict, testo: str) -> None:
    """Manda lo stato "sto facendo X" all'interfaccia (per i 3 puntini animati) E lo
    registra in stato["passi"], cosi' finisce anche nel riepilogo "Procedimenti" salvato
    col messaggio (vedi storage.salva_messaggio, campo extra)."""
    passi = stato.setdefault("passi", [])
    if passi and passi[-1] == testo:  # lo stesso passo ripetuto non si elenca due volte
        return
    _evento("stato", testo)
    passi.append(testo)


_ETICHETTE_CODICE = {"leggi_file_progetto": "Leggo", "scrivi_file_progetto": "Scrivo",
                     "modifica_file_progetto": "Modifico", "elimina_file_progetto": "Elimino",
                     "leggi_file": "Leggo", "scrivi_file": "Scrivo", "modifica_file": "Modifico",
                     "elimina_file": "Elimino", "ripristina_file": "Riporto com'era",
                     "mostra_anteprima": "Apro l'anteprima di", "mostra_nell_editor": "Apro nell'editor"}


def _etichetta_passo(nome: str, argomenti: dict) -> str:
    """Cosa sta facendo Jack, detto in modo preciso ("Cerco sul web «meteo Roma»"),
    per l'indicatore mentre pensa e per il riepilogo "Ragionamento" sotto la risposta."""
    def corto(t, n=60):
        t = " ".join(str(t or "").split())
        return t if len(t) <= n else t[:n].rstrip() + "…"
    try:
        if nome in connettori_strumenti.NOMI:
            return connettori_strumenti.etichetta_passo(nome, argomenti)
        if nome in quotidiano.NOMI:
            return quotidiano.etichetta_passo(nome, argomenti)
        if nome in team_jack.NOMI:
            return team_jack.etichetta_passo(nome, argomenti)
        if nome in _ETICHETTE_CODICE and argomenti.get("percorso"):
            return f"{_ETICHETTE_CODICE[nome]} {corto(argomenti['percorso'], 50)}"
        if nome in _NOMI_SCHERMO:
            if argomenti.get("spiegazione"):
                detta = corto(argomenti["spiegazione"], 70)
                return detta[:1].upper() + detta[1:]
            return {"pc_guarda_schermo": "Guardo lo schermo", "pc_leggi_schermo": "Leggo lo schermo",
                    "pc_finestra_leggi": "Leggo la finestra", "pc_finestra_usa": "Uso il programma senza mouse", "pc_elementi": "Leggo i pulsanti della finestra",
                    "pc_clicca_elemento": f"Clicco «{corto(argomenti.get('nome'), 40)}»", "pc_clicca": "Clicco sullo schermo",
                    "pc_scrivi_testo": f"Scrivo «{corto(argomenti.get('testo'), 40)}»",
                    "pc_premi_tasti": f"Premo {corto(argomenti.get('tasti'), 30)}", "pc_scorri": "Scorro",
                    "pc_trascina": "Trascino il mouse", "pc_disegna_foto": "Ricopio la foto in Paint",
                    "pc_disegna_testo": "Dipingo in Paint", "pc_foto_schermo": "Ti mando la foto dello schermo",
                    "pc_browser_apri": f"Apro {corto(argomenti.get('url'), 50)} (mano {argomenti.get('mano') or 1})",
                    "pc_browser_elementi": "Leggo la pagina", "pc_browser_leggi": "Leggo la pagina",
                    "pc_browser_clicca": f"Clicco «{corto(argomenti.get('nome'), 40)}»",
                    "pc_browser_scrivi": f"Scrivo «{corto(argomenti.get('testo'), 40)}»",
                    "pc_browser_tasti": f"Premo {corto(argomenti.get('tasti'), 30)}", "pc_browser_scorri": "Scorro",
                    "pc_browser_chiudi": "Chiudo la finestra",
                    "pc_chiudi": f"Chiudo {corto(argomenti.get('cosa'), 50)}",
                    "pc_messaggio": f"Scrivo a {corto(argomenti.get('a'), 40)} su WhatsApp",
                    "pc_apri": f"Apro {corto(argomenti.get('cosa'), 50)}",
                    "pc_finestre": (f"Porto davanti «{corto(argomenti.get('porta_davanti'), 40)}»"
                                    if argomenti.get("porta_davanti") else "Guardo le finestre aperte")}.get(nome, "Uso il PC")
        if nome == "pc_impostazioni":
            dove = f" su {corto(argomenti['pc'], 20)}" if argomenti.get("pc") else ""
            cosa = _COSE_SISTEMA.get(str(argomenti.get("cosa") or ""), "Impostazioni")
            return f"{cosa}{dove}" + (f": {corto(argomenti['valore'], 12)}" if argomenti.get("valore") else "")
        if nome == "pc_comando" and argomenti.get("comando"):
            return f"Eseguo {corto(argomenti['comando'], 50)}" + (f" su {corto(argomenti['pc'], 20)}" if argomenti.get("pc") else "")
        if nome == "pc_accendi":
            return f"Accendo {corto(argomenti.get('pc'), 20)}" if argomenti.get("pc") else "Accendo il PC"
        if nome == "pc_accedi":
            return f"Entro in {corto(argomenti.get('pc'), 20)}" if argomenti.get("pc") else "Entro nel PC"
        if nome == "elenca_file_progetto":
            return "Guardo i file del progetto"
        if nome == "elenca_cartella":
            return f"Guardo {corto(argomenti.get('percorso'), 50)}" if argomenti.get("percorso") else "Guardo la cartella"
        if nome == "cerca_file" and argomenti.get("nome"):
            return f"Cerco i file «{corto(argomenti['nome'], 40)}»"
        if nome == "cerca_nel_codice" and argomenti.get("testo"):
            return f"Cerco nel codice «{corto(argomenti['testo'], 40)}»"
        if nome == "esegui_comando" and argomenti.get("comando"):
            return f"Eseguo {corto(argomenti['comando'], 50)}"
        if nome == "ricerca_approfondita" and argomenti.get("query"):
            return f"Leggo più fonti su «{corto(argomenti['query'])}»"
        if nome == "ricerca_web" and argomenti.get("query"):
            return f"Cerco sul web «{corto(argomenti['query'])}»"
        if nome == "leggi_pagina_web" and argomenti.get("url"):
            host = (urlparse(argomenti["url"]).hostname or "").removeprefix("www.")
            return f"Leggo la pagina di {host}" if host else _STATO_STRUMENTI[nome]
        if nome == "prezzo_finanziario" and argomenti.get("simbolo"):
            return f"Controllo il prezzo di {corto(argomenti['simbolo'], 30).upper()}"
        if nome == "cerca_nelle_conversazioni_passate" and argomenti.get("query"):
            return f"Cerco nelle chat passate «{corto(argomenti['query'], 40)}»"
        if nome == "leggi_allegato":
            if argomenti.get("cerca"):
                return f"Cerco «{corto(argomenti['cerca'], 30)}» nell'allegato"
            return f"Rileggo l'allegato, parte {argomenti['parte']}" if argomenti.get("parte") else _STATO_STRUMENTI[nome]
        if nome == "calcola" and argomenti.get("espressione"):
            return f"Calcolo {corto(argomenti['espressione'], 40)}"
        if nome == "meteo" and argomenti.get("luogo"):
            return f"Controllo il meteo a {corto(argomenti['luogo'], 40)}"
    except Exception:
        pass
    return _STATO_STRUMENTI.get(nome, "Un attimo…")


def _emetti_fonti(stato: dict, testo_risultati: str) -> None:
    """Estrae titolo+indirizzo dai risultati di ricerca_web, li manda come evento
    separato "fonte" (cosi' l'interfaccia puo' elencarli in fondo alla risposta invece
    di lasciare che l'utente li trovi solo se il modello li cita nel testo) e li registra
    in stato["fonti"] per salvarli col messaggio."""
    for riga in testo_risultati.splitlines():
        m = _RE_RISULTATO_RICERCA.match(riga)
        if m:
            fonte = {"titolo": m.group(1), "url": m.group(2)}
            _evento("fonte", json.dumps(fonte))
            fonti = stato.setdefault("fonti", [])
            if not any(f["url"] == fonte["url"] for f in fonti):
                fonti.append(fonte)


def _errore_http(status: int, testo_grezzo: str) -> AIRouterError:
    testo = testo_grezzo.lower()
    if status == 429:
        if "per-day" in testo or "free-models-per-day" in testo or "daily" in testo:
            return AIRouterError(
                "Per oggi Jack ha finito le risposte che può dare: riprova domani.",
                puo_cambiare_servizio=True, per_oggi=True,
            )
        return AIRouterError(
            "Il servizio AI è molto richiesto in questo momento: aspetta qualche secondo e riprova.",
            puo_cambiare_modello=True,
        )
    if status == 402:
        return AIRouterError(
            "Jack non riesce a rispondere in questo momento: riprova tra poco.",
            puo_cambiare_servizio=True,
        )
    if status in (401, 403):
        print(f"[ai] chiave OPENROUTER_API_KEY rifiutata ({status}): controllala", flush=True)  # solo nei log
        return AIRouterError(
            "Jack non riesce a rispondere in questo momento: riprova tra poco.",
            puo_cambiare_servizio=True,
        )
    if status >= 500:
        return AIRouterError("Il servizio AI ha avuto un errore temporaneo: riprova tra poco.", puo_cambiare_modello=True)
    # Altri 4xx (es. 404/400): il modello puo' non accettare gli strumenti -> si puo' ritentare senza; o puo' non
    # esserci piu' (i gratuiti spariscono senza preavviso) -> si passa al prossimo invece di fermarsi.
    print(f"[ai] risposta {status} dal servizio: {testo_grezzo[:300]}", flush=True)  # i dettagli tecnici solo nei log
    strumenti = "tool" in testo or "function" in testo
    sparito = status == 404 or "not a valid model" in testo or "no endpoints" in testo or "not found" in testo
    return AIRouterError("Jack non è riuscito a rispondere: riprova tra poco.", puo_ripiegare_senza_tool=strumenti or not sparito,
                         puo_cambiare_modello=sparito)


# Tempi massimi di un modello in diretta. I servizi tengono viva la connessione con righe vuote anche quando il modello
# e' bloccato: senza questi limiti una risposta poteva restare appesa per minuti.
ATTESA_PRIMA_PAROLA = 75   # secondi senza nessuna parola (ne' pensiero): si passa a un altro modello
DURATA_MASSIMA = 300       # secondi in tutto: si tiene quello che ha scritto

# Tetto di tempo per risposta. I due limiti qui sopra valgono per ogni singolo modello: con i servizi lenti i tentativi
# in fila (fino a 4 modelli, il gemello, 2 modelli per ogni riserva con e senza strumenti, e cosi' a ogni giro di
# strumenti) tenevano l'utente sui puntini per molti minuti prima di un errore. Qui si conta il tempo PERSO, dentro la
# stessa risposta, in tentativi andati a vuoto: passato il tetto non si prova nessun altro modello e si dice chiaro
# che i servizi sono lenti. Il tempo in cui Jack lavora davvero (uno strumento, l'attesa di un consenso, una risposta
# lunga che sta arrivando) non conta: una risposta che procede non viene mai tagliata.
TEMPO_PERSO_CHAT = 180     # 3 minuti in chat
TEMPO_PERSO_CODE = 360     # Jack Code: tanti giri di strumenti, chi lo usa aspetta lavori piu' lunghi
TEMPO_PERSO_LAVORO = 900   # lavori in sottofondo: nessuno aspetta davanti allo schermo
_TEMPO: contextvars.ContextVar = contextvars.ContextVar("jack_tempo_risposta", default=None)


class TempoScaduto(AIRouterError):
    """In questa risposta si e' gia' perso troppo tempo in tentativi andati a vuoto: non se ne fanno altri."""

    def __init__(self) -> None:
        super().__init__("Il servizio AI è lento in questo momento: riprova tra poco.")


class _TempoRisposta:
    """Il tempo perso in una risposta. Vale solo per il compito (task) che la sta scrivendo: un lavoro in sottofondo
    o la soluzione indipendente nati da li' copiano il contesto, ma hanno i loro tempi."""

    def __init__(self, limite: float) -> None:
        self.limite = limite
        self.compito = asyncio.current_task()
        self.perso = 0.0   # nelle chiamate al modello gia' chiuse
        self.qui = 0.0     # nella chiamata in corso, fino all'ultimo tentativo partito
        self.inizio = time.monotonic()  # quando e' partita la chiamata in corso


def _tetto_di_tempo(in_code: bool) -> int:
    """Quanto tempo si puo' perdere in tentativi a vuoto in questa risposta."""
    return TEMPO_PERSO_LAVORO if _IN_LAVORO.get() else (TEMPO_PERSO_CODE if in_code else TEMPO_PERSO_CHAT)


def _tempo_risposta() -> _TempoRisposta | None:
    """Il tetto di questa risposta. None fuori da una risposta, per le chiamate di servizio (titoli, controlli:
    hanno i loro tempi) e per i compiti nati dalla risposta (vedi _TempoRisposta)."""
    tempo = _TEMPO.get()
    if tempo is None or _DI_SERVIZIO.get():
        return None
    try:
        return tempo if tempo.compito is asyncio.current_task() else None
    except RuntimeError:  # fuori dal ciclo degli eventi
        return None


def _apri_tentativi() -> None:
    """All'inizio di ogni chiamata al modello: il tempo perso nella chiamata di prima passa nel totale."""
    tempo = _tempo_risposta()
    if tempo is None:
        return
    tempo.perso += tempo.qui
    tempo.qui, tempo.inizio = 0.0, time.monotonic()
    if tempo.perso > tempo.limite:
        raise TempoScaduto()


def _altro_tentativo() -> None:
    """Prima di ogni NUOVO tentativo dopo uno andato a vuoto (un altro modello, un altro servizio): se in questa
    risposta si e' gia' perso troppo tempo ci si ferma qui, con un errore chiaro, invece di provarne ancora."""
    tempo = _tempo_risposta()
    if tempo is None:
        return
    tempo.qui = time.monotonic() - tempo.inizio
    if tempo.perso + tempo.qui > tempo.limite:
        print(f"[ai] tetto di tempo: {tempo.perso + tempo.qui:.0f}s persi in tentativi a vuoto "
              f"(limite {tempo.limite:.0f}s), non provo altri modelli", file=sys.stderr)
        raise TempoScaduto()


def _con_tetto_di_tempo(risposta):
    """Ogni risposta ha il suo tetto di tempo perso: nasce con lei e finisce con lei (una chiamata al modello fatta
    dopo dallo stesso compito, come il piano di un lavoro in sottofondo, non lo eredita)."""
    @functools.wraps(risposta)
    async def con_tetto(*args, **kwargs):
        segno = _TEMPO.set(_TempoRisposta(TEMPO_PERSO_CHAT))
        try:
            return await risposta(*args, **kwargs)
        finally:
            _TEMPO.reset(segno)
    return con_tetto


def _lascia_lo_schermo(risposta):
    """Comunque finisca una risposta (scritta, fermata, andata in errore), il PC che stava usando lo sa: la cornice se ne va
    e il mouse passa alla chat che aspetta. Prima, dopo un errore, restava occupato un altro minuto."""
    @functools.wraps(risposta)
    async def con_schermo(*args, **kwargs):
        usati: set[tuple[str, str]] = set()
        segno, fermata = _SCHERMI_USATI.set(usati), False
        try:
            return await risposta(*args, **kwargs)
        except asyncio.CancelledError:
            fermata = True
            raise
        finally:
            _SCHERMI_USATI.reset(segno)
            for utente, chat in usati:
                asyncio.create_task(fine_schermo(utente, chat, fermato=fermata))
    return con_schermo


async def _chiama_openrouter_stream(payload: dict, headers: dict, url: str = OPENROUTER_URL) -> dict:
    """Come la chiamata normale ma legge la risposta a pezzi (SSE) e la ricompone nello
    stesso formato, cosi' il resto del codice non cambia. Va con ogni servizio in formato
    OpenAI (OpenRouter, NVIDIA...): cambia solo `url`."""
    contenuto: list[str] = []
    chiamate: dict[int, dict] = {}
    mostrato = False
    pensa_mostrato = False
    trattieni = _ATTENDI_SEGNALE.get()  # l'inizio potrebbe essere «[CI PENSO]»: non si mostra ancora
    segnale = False
    filtro = provider_ai.FiltroPensieri()  # <think>…</think> di certi modelli gratuiti: non e' per l'utente
    interno = testo_interno.Filtro(payload.get("messages"), payload.get("tools"), risposta=not _DI_SERVIZIO.get())
    inizio = time.monotonic()
    vivo = False  # e' arrivato qualcosa di vero (testo, pensiero o strumenti)
    tagliata = False  # finita per lunghezza (o per tempo): non e' la risposta intera
    try:
        async with asyncio.timeout(_FRETTA.get()) as limite, httpx.AsyncClient(timeout=httpx.Timeout(90, connect=20)) as client:
            async with client.stream("POST", url, json={**payload, "stream": True}, headers=headers) as r:
                servizio = ("openrouter" if "openrouter" in url else "nvidia_nim" if "nvidia" in url
                            else "groq" if "groq" in url else "cloudflare" if "cloudflare" in url else "altro")
                if r.status_code >= 400:
                    grezzo = (await r.aread()).decode("utf-8", "replace")
                    quote_ai.da_errore(servizio, payload.get("model"), r.status_code, grezzo, getattr(r, "headers", None),
                                       quote_ai.dimensione(payload.get("messages"), payload.get("tools")))
                    raise _errore_http(r.status_code, grezzo)
                quote_ai.da_risposta(servizio, payload.get("model"), getattr(r, "headers", None))
                async for riga in r.aiter_lines():
                    passati = time.monotonic() - inizio
                    if not vivo and passati > ATTESA_PRIMA_PAROLA:
                        raise AIRouterError("Il servizio AI è lento in questo momento: riprova tra poco.", puo_cambiare_modello=True)
                    if passati > DURATA_MASSIMA and (contenuto or chiamate or interno.dentro):
                        print(f"[ai] {payload.get('model')}: oltre {DURATA_MASSIMA}s, tengo quello che ha scritto", file=sys.stderr)
                        tagliata = True
                        break
                    if not riga.startswith("data:"):
                        continue
                    blocco = riga[5:].strip()
                    if blocco == "[DONE]":
                        break
                    try:
                        dati = json.loads(blocco)
                    except json.JSONDecodeError:
                        continue
                    if dati.get("error"):
                        raise AIRouterError("Il servizio AI ha interrotto la risposta: riprova tra poco.", puo_cambiare_modello=True)
                    for scelta in dati.get("choices") or []:
                        if scelta.get("finish_reason") == "length":
                            tagliata = True
                        delta = scelta.get("delta") or {}
                        if type(delta.get("content")) in (int, float):  # Llama su Cloudflare manda i numeri come numeri
                            delta["content"] = str(delta["content"])
                        if not vivo and (delta.get("content") or delta.get("tool_calls") or delta.get("reasoning")
                                         or delta.get("reasoning_content")):
                            vivo = True
                            limite.reschedule(None)  # ha cominciato: da qui in poi nessuna fretta
                            if segno := _VIVA.get():
                                segno()
                        if (delta.get("reasoning") or delta.get("reasoning_content")) and not mostrato and not pensa_mostrato:
                            pensa_mostrato = True
                            _evento("stato", "Ci penso su…")
                        pezzo = interno.metti(filtro.metti(delta["content"])) if delta.get("content") else ""
                        if filtro.pensa and not mostrato and not pensa_mostrato:
                            pensa_mostrato = True
                            _evento("stato", "Ci penso su…")
                        if pezzo:
                            contenuto.append(pezzo)
                            if trattieni:
                                finora = "".join(contenuto)
                                if ragionamento.e_segnale(finora):
                                    segnale = True  # il resto non serve: si ricomincia col pensiero acceso
                                elif not ragionamento.forse_segnale(finora):
                                    trattieni = False
                                    mostrato = True
                                    _evento("testo", finora)
                            else:
                                mostrato = True
                                _evento("testo", pezzo)
                        for tc in delta.get("tool_calls") or []:
                            c = chiamate.setdefault(tc.get("index", 0), {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                            if tc.get("id"):
                                c["id"] = tc["id"]
                            f = tc.get("function") or {}
                            if f.get("name"):
                                c["function"]["name"] += f["name"]
                            if f.get("arguments"):
                                c["function"]["arguments"] += f["arguments"]
                    if segnale or interno.finita:
                        break  # chiudere subito fa risparmiare il resto della risposta inutile
    except (httpx.TimeoutException, TimeoutError) as exc:  # un modello appeso: un altro puo' rispondere subito
        raise AIRouterError("Il servizio AI è lento in questo momento: riprova tra poco.", puo_cambiare_modello=True) from exc
    except httpx.RequestError as exc:
        raise AIRouterError(
            "Non riesco a contattare il servizio AI in questo momento (problema di rete): riprova tra poco."
        ) from exc
    resto = "" if segnale else interno.metti(filtro.fine()) + interno.fine()
    if filtro.aperto and not contenuto and not chiamate:
        # Ha pensato e basta, senza chiudere: niente da mostrare, si prova un altro modello.
        raise AIRouterError("Il servizio AI si è fermato prima di rispondere: riprova tra poco.", puo_cambiare_modello=True)
    if resto:
        contenuto.append(resto)
        if not trattieni:
            mostrato = True
            _evento("testo", resto)
    if trattieni and contenuto and not segnale and not chiamate:
        mostrato = True  # una risposta cortissima rimasta in sospeso: non era il segnale, si mostra
        _evento("testo", "".join(contenuto))
    msg: dict = {"role": "assistant", "content": "".join(contenuto) or None}
    if chiamate:
        msg["tool_calls"] = [chiamate[i] for i in sorted(chiamate)]
        for n, c in enumerate(msg["tool_calls"]):
            c["id"] = c["id"] or f"call_{n}"
    testo_interno.aggiungi(msg, interno, tagliata)  # uno strumento chiamato scrivendolo nel testo parte lo stesso
    if tagliata:
        # Gli strumenti chiamati a meta' non si eseguono; per l'utente, in fondo, la riga che dice che non e' finita
        # (la risposta finale ridisegna il messaggio nell'app). Le chiamate di servizio vogliono il testo nudo.
        passo = provider_ai.togli_chiamate_incomplete(msg) or bool(msg.pop("chiamata_rotta", False))
        if not _DI_SERVIZIO.get():
            msg["content"] = provider_ai.con_avviso_tagliata(msg.get("content"), passo)
    if msg.get("tool_calls") and mostrato:
        _evento("reset")
    _segna_ai(str(payload.get("model") or ""))
    risultato: dict = {"choices": [{"message": msg}]}
    if tagliata:
        risultato["tagliata"] = True
    return risultato


async def _chiama_openrouter(messages: list[dict], model: str, tools: list[dict] | None, solo: bool = False,
                             evita: str = "") -> dict:
    """Chiama il modello; se e' sovraccarico prova i modelli alternativi gratuiti. solo: solo quel modello (lo stesso
    della chiamata di prima, vedi _MODELLO_FISSO), gli altri li prova chi chiama dopo il suo gemello."""
    alternativi = MODELLI_VISIONE_ALTERNATIVI if model == MODELLO_VISIONE else MODELLI_ALTERNATIVI
    candidati = [model] + ([] if solo else [m for m in alternativi if m != model])
    candidati = [m for m in candidati if not evita or _nome_base(m) != evita]  # appena provato: non di nuovo
    # Quelli che si sa gia' pieni o guasti (quote_ai) non si chiamano: sarebbe un tentativo perso.
    candidati = [m for m in candidati if quote_ai.disponibile("openrouter", m)] or ([] if solo else candidati[:1])
    if not candidati:
        raise AIRouterError("Il modello di prima e' pieno su questo servizio.", puo_cambiare_modello=True)
    candidati = [m for m in candidati if _entra(m, messages, tools)] or candidati[:1]
    ultimo: AIRouterError | None = None
    for n, m in enumerate(candidati):
        if n:
            _altro_tentativo()  # il tetto di tempo della risposta: oltre, niente altri modelli
        inizio = time.monotonic()
        try:
            risposta = await _chiama_modello(messages, m, tools)
            registro_ai.segna("openrouter", m, inizio, uso=risposta.get("usage"))
            _ha_risposto("openrouter", m)
            return risposta
        except AIRouterError as exc:
            registro_ai.segna("openrouter", m, inizio, exc)
            if ultimo is not None and exc.puo_cambiare_servizio:
                # La scorta ha finito la quota, ma il principale era solo occupato un attimo: se si
                # desse per finito tutto il servizio, Jack resterebbe mezz'ora sui modelli lenti.
                raise ultimo
            if not exc.puo_cambiare_modello or n == len(candidati) - 1:
                raise
            ultimo = exc
            _evento("reset")  # se aveva gia' scritto qualcosa, si riparte da capo con l'altro modello
    raise ultimo  # non raggiungibile, ma rende chiaro il flusso


def _entra(modello: str, messages: list[dict], tools: list[dict] | None) -> bool:
    """La richiesta sta nella finestra del modello (vedi _FINESTRE)? Per quelli che non si conoscono: si'."""
    finestra = _FINESTRE.get(modello)
    return not finestra or quote_ai.dimensione(messages, tools) / _CARATTERI_PER_TOKEN + _POSTO_RISPOSTA <= finestra


# Modelli provati (11/12/2026) che leggono bene le foto, in ordine di preferenza.
_VISIONE_PROVATI = (
    "gemini-flash-latest", "gemini-flash-lite-latest", "llama-4-scout", "mistral-small-3.1",
    "super-vl", "llama-3.2-11b-vision",
)


def _modelli_visione_ordinati(modelli: list[str]) -> list[str]:
    def rango(m: str) -> int:
        return next((i for i, p in enumerate(_VISIONE_PROVATI) if m.lower().endswith(p) or f"/{p}" in m.lower() or p in m.lower()), len(_VISIONE_PROVATI))
    return sorted(modelli, key=rango)


def _servizi_di_riserva() -> list:
    altri = [p for p in provider_ai.provider_configurati() if p.id != "openrouter"]
    return sorted(altri, key=lambda p: ORDINE_RISERVE.index(p.id) if p.id in ORDINE_RISERVE else len(ORDINE_RISERVE))


def _modelli_per(provider_id: str, modelli: list[str], categoria: str, quanti: int = 2, tipo: str = "") -> list[str]:
    """I modelli da provare su un servizio: prima quelli adatti al tipo di richiesta (RISERVE_PER_TIPO), poi quelli
    promossi dal banco di prova (se il servizio li offre oggi), altrimenti il piu' adatto secondo il nome."""
    ordine = RISERVE_PER_TIPO.get(tipo, {}).get(provider_id) or MODELLI_PREFERITI.get(provider_id, [])
    preferiti = [m for m in ordine if m in modelli]
    if preferiti:
        return preferiti[:quanti]
    m = _modello_ragionevole(modelli, categoria=categoria)
    return [m] if m else []


def _modello_ragionevole(
    modelli: list[str], preferisci_piccolo: bool = False, categoria: str = provider_ai.CAPACITA_GENERICO
) -> str | None:
    """Tra i modelli elencati da un provider, sceglie quello più adatto alla categoria
    richiesta (vedi provider_ai.capacita_modello): un modello taggato per quella categoria
    ha la precedenza su uno generico, cosi' il cambio di servizio (riserva o revisore)
    resta specializzato invece di prendere "il primo disponibile". Evita comunque
    quelli etichettati come sperimentali/preview quando possibile, e se preferisci_piccolo
    sceglie tra quelli piccoli/veloci (euristica sul nome)."""
    if not modelli:
        return None
    buoni = [m for m in modelli if "preview" not in m.lower() and "experimental" not in m.lower()] or modelli
    specializzati = (
        [m for m in buoni if categoria in provider_ai.capacita_modello(m)]
        if categoria != provider_ai.CAPACITA_GENERICO else []
    )
    pool = specializzati or buoni
    if categoria == provider_ai.CAPACITA_VISIONE and specializzati:
        # Per le foto prima i modelli provati che le leggono bene.
        return _modelli_visione_ordinati(pool)[0]
    veloci = [m for m in pool if provider_ai.CAPACITA_VELOCE in provider_ai.capacita_modello(m)]
    if preferisci_piccolo and veloci:
        return sorted(veloci, key=len)[0]
    grandi = [m for m in pool if m not in veloci]
    return (grandi or pool)[0]


# Quando OpenRouter ha finito il gratuito (o la chiave non va) lo si salta per un po':
# niente tentativi inutili, si passa subito agli altri servizi e la risposta arriva prima.
PAUSA_OPENROUTER = 30 * 60
_openrouter_fermo_fino = 0.0


def openrouter_in_pausa() -> bool:
    return time.monotonic() < _openrouter_fermo_fino


def _secondi_a_mezzanotte_utc() -> float:
    """Il gratuito di OpenRouter si azzera a mezzanotte UTC: fino ad allora riprovarlo e' tempo perso."""
    ora = datetime.now(timezone.utc)
    domani = (ora + timedelta(days=1)).replace(hour=0, minute=0, second=5, microsecond=0)
    return max(PAUSA_OPENROUTER, (domani - ora).total_seconds())


STORIA_MASSIMA = 60_000   # caratteri di conversazione passati al modello
_INTERI = 16              # gli ultimi messaggi restano sempre per intero


def compatta_storia(history: list[dict]) -> list[dict]:
    """Nelle chat molto lunghe i servizi gratuiti rifiutano la richiesta o tagliano a caso.
    Gli ultimi messaggi restano interi; dei piu' vecchi resta l'inizio di ciascuno (quello
    che l'utente ha chiesto conta piu' delle risposte), e oltre il limite cadono i piu' remoti."""
    def lungo(m: dict) -> int:
        return len(m["content"]) if isinstance(m.get("content"), str) else 500

    if sum(map(lungo, history)) <= STORIA_MASSIMA:
        return history
    vecchi, recenti = history[:-_INTERI], history[-_INTERI:]
    spazio = STORIA_MASSIMA - sum(map(lungo, recenti))
    tenuti: list[dict] = []
    for m in reversed(vecchi):
        tetto = 500 if m.get("role") == "user" else 200
        testo = m.get("content")
        if isinstance(testo, str) and len(testo) > tetto:
            m = {**m, "content": testo[:tetto] + " […]"}
        if lungo(m) > spazio:
            break
        spazio -= lungo(m)
        tenuti.append(m)
    return [*reversed(tenuti), *recenti]


# 6: un modello che ha appena detto «troppe richieste» si lascia riposare invece di richiederglielo.
_RIPOSA: dict[tuple, float] = {}

# I Nemotron di OpenRouter esistono identici su NVIDIA NIM, con una quota tutta loro. Quando OpenRouter
# non risponde (i 50 gratis del giorno finiscono presto) si usa lo stesso modello li': stessa qualita',
# stessa velocita', risposta a pezzi, invece di saltare su modelli diversi e piu' lenti.
_GEMELLI_NVIDIA = {
    "nvidia/nemotron-3.5-lightning:free": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3-ultra-550b-a55b:free": "nvidia/nemotron-3-ultra-550b-a55b",
    "nvidia/nemotron-3.5-super-vl:free": "nvidia/nemotron-3.5-super-vl-120b-a12b",
}


async def _chiama_gemello_nvidia(provider, messages: list[dict], model: str, tools: list[dict] | None) -> dict | None:
    """Lo stesso modello di OpenRouter, preso da NVIDIA. None se non c'e' o non risponde: si va avanti
    con le altre riserve. Col pensiero «spento» il modello risponde di getto, come su OpenRouter."""
    gemello = _GEMELLI_NVIDIA.get(model)
    if (not gemello or _RIPOSA.get(("nvidia_nim", gemello), 0) > time.monotonic()
            or not quote_ai.disponibile("nvidia_nim", gemello, quote_ai.dimensione(messages, tools))):
        return None
    payload: dict = {"model": gemello, "messages": [provider_ai.pulito(m) for m in messages]}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    payload.update(scelta_ai.parametri("nvidia_nim", gemello, _PENSIERO.get()))
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    url = f"{provider.base_url}/chat/completions"
    inizio = time.monotonic()
    try:
        if _EVENTI.get():
            risultato = await _chiama_openrouter_stream(payload, headers, url=url)
            registro_ai.segna("nvidia_nim", gemello, inizio)
            return risultato
        async with httpx.AsyncClient(timeout=httpx.Timeout(90, connect=10)) as client:
            r = await client.post(url, json=payload, headers=headers)
        if r.status_code >= 400:
            quote_ai.da_errore("nvidia_nim", gemello, r.status_code, r.text, getattr(r, "headers", None), quote_ai.dimensione(messages, tools))
            raise _errore_http(r.status_code, r.text)
        quote_ai.da_risposta("nvidia_nim", gemello, getattr(r, "headers", None))
        dati = r.json()
        registro_ai.segna("nvidia_nim", gemello, inizio, uso=dati.get("usage") if isinstance(dati, dict) else None)
        return _ripulita(dati, messages, tools)
    except AIRouterError as exc:
        registro_ai.segna("nvidia_nim", gemello, inizio, exc)
        if exc.puo_cambiare_modello or exc.puo_cambiare_servizio:
            _RIPOSA[("nvidia_nim", gemello)] = time.monotonic() + RIPOSO_MODELLO
        _evento("reset")
        return None
RIPOSO_MODELLO = 90


# Claude (a pagamento, facoltativo): il «cervello forte», vedi provider_claude.py e chat_completion.
MODELLO_CLAUDE = "claude"
# Chi ha un piano (anche in prova): i messaggi normali e le foto li fa il modello veloce di Claude (pochissimo costo,
# scala i crediti come il resto) invece dei gratuiti del piano Gratis; se non risponde, si torna ai gratuiti.
MODELLO_CLAUDE_VELOCE = "claude-veloce"


def _claude_veloce_per_chi_paga() -> bool:
    return crediti.paga_il_modello_veloce() and provider_claude.disponibile()


async def _chiama_claude(messages: list[dict], tools: list[dict] | None, veloce: bool = False) -> dict | None:
    """Chiede a Claude; None se non si puo' (niente chiave, tetto del mese, servizio giu'): allora
    si prosegue con i modelli gratuiti, senza che l'utente veda un errore."""
    scritto = False

    def su_testo(pezzo: str | None) -> None:
        nonlocal scritto
        if pezzo is None:  # il servizio rifa' il giro: il testo gia' mostrato si cancella (se no esce doppio)
            scritto = False
            _evento("reset")
            return
        scritto = True
        _evento("testo", pezzo)

    # Sforzo come la domanda: alto solo per le difficili (livello 3) e i lavori lunghi; medio per le altre, basso
    # quando fa da riserva a una chiacchierata (prima sempre alto: costo e attesa del massimo anche per un saluto).
    sforzo = {"alto": "high", "medio": "medium"}.get(_PENSIERO.get(), "low")
    inizio = time.monotonic()
    try:
        data = await provider_claude.chiama(messages, tools, effort=sforzo, su_testo=su_testo, veloce=veloce)
        _segna_ai("claude")
        registro_ai.segna("anthropic", provider_claude.MODELLO_VELOCE if veloce else provider_claude.MODELLO, inizio)
    except provider_claude.ClaudeNonDisponibile as exc:
        if exc.__cause__ is not None:  # un errore vero del servizio, non «crediti finiti» o «non acceso»
            registro_ai.segna("anthropic", provider_claude.MODELLO_VELOCE if veloce else provider_claude.MODELLO, inizio, exc)
        print(f"[claude] {exc}: proseguo con i modelli gratuiti", file=sys.stderr)
        if scritto:
            _evento("reset")
        return None
    if scritto and data["choices"][0]["message"].get("tool_calls"):
        _evento("reset")  # il testo tra un passo e l'altro diventa un passaggio, non la risposta
    return data


async def _chiama_muta(messages: list[dict], model: str, tools: list[dict] | None = None) -> dict:
    """Una chiamata di servizio (descrivere lo schermo, controllare un invio, capire le foto): il suo testo non
    deve comparire in chat mentre arriva (prima si vedeva «In primo piano WhatsApp...» o «CHI: Babbo... OK»)."""
    segno, servizio = _EVENTI.set(None), _DI_SERVIZIO.set(True)
    try:
        return await _chiama_con_riserve(messages, model, tools)
    finally:
        _EVENTI.reset(segno)
        _DI_SERVIZIO.reset(servizio)


def _ha_chiamate(risultato) -> bool:
    """La risposta di un servizio chiede degli strumenti?"""
    try:
        return bool(risultato["choices"][0]["message"].get("tool_calls"))
    except (KeyError, IndexError, TypeError, AttributeError):
        return False


async def _chiama_riserva_a_pezzi(provider, messages: list[dict], model: str, tools: list[dict] | None) -> dict:
    """Una riserva che manda la risposta a pezzi (vedi _RISERVE_A_PEZZI): stessa strada di OpenRouter, con l'indirizzo
    del servizio. Gli errori arrivano come AIRouterError, e le quote le registra gia' _chiama_openrouter_stream."""
    payload: dict = {"model": model, "messages": [provider_ai.pulito(m) for m in messages]}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    # Quanto pensare. Prima non lo si diceva: su Cloudflare pensavano sempre, da 10 a 80 secondi prima della prima parola.
    payload.update(scelta_ai.parametri(provider.id, model, _PENSIERO.get()))
    headers = {"Authorization": f"Bearer {provider.chiave()}", **provider.intestazioni_extra()}
    return await _chiama_openrouter_stream(payload, headers, url=f"{provider.base_url}/chat/completions")


# Quando tante persone usano Jack insieme, i servizi gratuiti finiscono la quota DEL MINUTO e si liberano dopo pochi
# secondi. Prima si rispondeva subito «nessun servizio risponde, riprova»: ora, una volta per risposta, si aspetta il
# primo posto libero (al massimo ATTESA_POSTO secondi) e si riprova. Mai per le chiamate di servizio, mai se le quote
# finite sono quelle del giorno (li' aspettare non serve).
ATTESA_POSTO = 20
_HA_ATTESO: contextvars.ContextVar = contextvars.ContextVar("jack_ha_atteso_posto", default=False)


def _attesa_posto() -> float | None:
    if _DI_SERVIZIO.get() or _HA_ATTESO.get():
        return None
    attesa = quote_ai.prossimo_risveglio(ATTESA_POSTO)
    return None if attesa is None else attesa + 0.5


# In questa richiesta il modello riceve solo gli strumenti e le istruzioni che servono (dieta.py): lo accende
# chat_completion per le chat normali.
_A_DIETA: contextvars.ContextVar = contextvars.ContextVar("jack_a_dieta", default=False)


def _con_la_forma(messages: list[dict]) -> list[dict]:
    """Una copia con la forma della risposta (formato.stampo) in fondo alla domanda dell'utente: li' anche i modelli piccoli
    la seguono, in fondo a istruzioni lunghe no. Le chiamate di servizio (titoli, controlli) non la ricevono."""
    forma = _FORMA.get()
    if not forma or _DI_SERVIZIO.get():
        return messages
    domanda, stampo = forma
    for i in range(len(messages) - 1, -1, -1):
        if messages[i].get("role") == "user" and messages[i].get("content") == domanda:
            return [*messages[:i], {**messages[i], "content": domanda + stampo}, *messages[i + 1:]]
    return messages


def _senza_la_forma(messages: list[dict]) -> list[dict]:
    """I messaggi come li ha scritti l'utente. Per capire quali strumenti servono contano le sue parole: quelle della forma («i
    passaggi del conto», «quanto costa»…) mettevano in mano alle riserve il registro e i promemoria per scrivere una mail."""
    domanda, stampo = _FORMA.get() or ("", "")
    return [{**m, "content": domanda} if stampo and m.get("role") == "user" and m.get("content") == domanda + stampo else m for m in messages]


async def _chiama_con_riserve(messages: list[dict], model: str, tools: list[dict] | None) -> dict:
    """_chiama_con_riserve_subito, e se tutti i servizi sono pieni solo per questo minuto: aspetta un posto e riprova."""
    if tools and _A_DIETA.get() and model not in (MODELLO_CLAUDE, MODELLO_CLAUDE_VELOCE):
        # Non al modello a pagamento: quello rilegge a un decimo del prezzo istruzioni e strumenti sempre uguali.
        messages, tools = dieta.richiesta(messages, tools, _su_jack(_testo_utente(messages, 1)))
    messages = _con_la_forma(messages)
    try:
        return await _chiama_con_riserve_subito(messages, model, tools)
    except TempoScaduto:
        raise
    except AIRouterError:
        attesa = _attesa_posto()
        if attesa is None:
            raise
        _HA_ATTESO.set(True)
        _evento("stato", "Tante persone stanno usando Jack in questo momento: aspetto un posto libero…")
        await asyncio.sleep(attesa)
        return await _chiama_con_riserve_subito(messages, model, tools)


# Dopo uno strumento continua la stessa AI: le si da' un po' piu' di tempo prima di passare a un'altra, ma non 75 secondi.
FRETTA_A_META = 25


async def _chiama_con_riserve_subito(messages: list[dict], model: str, tools: list[dict] | None) -> dict:
    """Come _chiama_libero, ma dentro una richiesta dell'utente (fissa_modello) tiene il modello che ha risposto alla
    chiamata di prima: prima lui (anche su un altro servizio), poi, solo se non risponde, gli altri."""
    fisso = _MODELLO_FISSO.get()
    if fisso is None or _DI_SERVIZIO.get() or model in (MODELLO_VISIONE, MODELLO_CLAUDE, MODELLO_CLAUDE_VELOCE):
        return await _chiama_libero(messages, model, tools)
    scelta = fisso.get(model)
    risposto: list = []
    segno = _RISPOSTO_DA.set(risposto)
    try:
        if scelta:
            fretta = _FRETTA.set(FRETTA_A_META) if _SCELTA.get() is not None else None
            try:
                return await _chiama_libero(messages, model, tools, solo=scelta)
            except TempoScaduto:
                raise
            except AIRouterError:
                print(f"[ai] {scelta[1]} ({scelta[0]}) non risponde piu': cambio modello a meta' richiesta",
                      file=sys.stderr)
                _altro_tentativo()
                # Lui e' appena stato provato ovunque: non lo si richiama (prima un timeout si aspettava due volte).
                return await _chiama_libero(messages, model, tools, evita=_nome_base(scelta[1]))
            finally:
                if fretta is not None:
                    _FRETTA.reset(fretta)
        return await _chiama_libero(messages, model, tools)
    finally:
        _RISPOSTO_DA.reset(segno)
        if risposto:
            fisso[model] = fisso["_ultimo"] = risposto[-1]


def _su_openrouter(modello: str) -> str:
    """Il nome che lo stesso modello ha su OpenRouter ('' se li' non c'e')."""
    tutti = [MODELLO_GENERICO, *MODELLI_ALTERNATIVI, MODELLO_VISIONE]
    base = _nome_base(modello)
    return (modello if modello in tutti else next((n for n, g in _GEMELLI_NVIDIA.items() if g == modello), "")
            or next((m for m in tutti if _nome_base(m) == base), ""))


async def _prima_fila(messages: list[dict], model: str, tools: list[dict] | None, evita: str = "") -> dict | None:
    """Le AI migliori per il campo di questa richiesta, in ordine (scelta_ai.scaletta). Una piena, lenta o che risponde
    vuoto lascia subito il posto alla prossima. None: nessuna ha risposto, si va avanti con la catena di sempre."""
    scelta = _SCELTA.get()
    if model == MODELLO_VISIONE:
        passi = scelta_ai.scaletta(scelta_ai.SCHERMO if _DI_SERVIZIO.get() else scelta_ai.FOTO, riservati=_dati_riservati(messages))
    elif scelta is None or _DI_SERVIZIO.get() or _SOLO_VELOCE.get():
        return None
    else:
        salito = model == MODELLO_FORTE and scelta.modello == MODELLO_GENERICO  # durante la richiesta si e' passati al forte
        # Oltre i primi 100 messaggi del giorno di Gratis (solo_riserve) la piu' brava va in fondo: resta a chi ne ha usati pochi.
        passi = scelta_ai.scaletta(scelta.campo, a_fondo=scelta.a_fondo or salito, pensiero_minimo=scelta.pensiero_minimo,
                                   riservati=_dati_riservati(messages),
                                   evita=scelta.evita or (scelta_ai.PRIMA_DI_TUTTE if _RISERVE_PER_SOGLIA.get() else ""))
    servizi = {p.id: p for p in _servizi_di_riserva()}
    leggera = None
    passi = sorted(passi, key=lambda p: _LENTE.get((p.servizio, p.modello), 0) > time.monotonic())  # chi e' lento adesso, dopo
    gara = _Gara(_EVENTI.get()) if _EVENTI.get() else None
    for passo in passi:
        if evita and _nome_base(passo.modello) == evita:
            continue  # appena provato ovunque
        if passo.servizio == "openrouter":
            if (not config.OPENROUTER_API_KEY or openrouter_in_pausa() or _RISPARMIA_OPENROUTER.get()
                    or not _entra(passo.modello, messages, tools)):
                continue
        elif passo.servizio not in servizi or _RIPOSA.get((passo.servizio, passo.modello), 0) > time.monotonic():
            continue
        msgs, tls = messages, tools
        if passo.servizio in _RISERVE_LEGGERE:
            leggera = leggera or richiesta_per_riserve(messages, tools)
            msgs, tls = leggera
        if not quote_ai.disponibile(passo.servizio, passo.modello, quote_ai.dimensione(msgs, tls)):
            continue  # si sa gia' che e' piena, guasta o che la richiesta e' troppo grande per lei
        if gara is None:  # nessuno guarda la risposta che arriva (lavori, compiti a orario): una alla volta
            _altro_tentativo()
            risultato = await _prova_passo(passo, servizi.get(passo.servizio), msgs, tls)
        else:
            if not gara.in_corsa:
                _altro_tentativo()
            gara.parte(passo, _prova_passo(passo, servizi.get(passo.servizio), msgs, tls))
            risultato = await gara.risultato(passo.pazienza)
        if risultato is not None:
            return risultato
    return await gara.risultato(None) if gara else None


class _Gara:
    """Chi comincia prima risponde (22/12/2026). La piu' brava parte per prima; se in pochi secondi non da' segni di vita parte
    anche la seconda, e cosi' via: la prima che si muove vince e le altre si fermano. Quello che scrive ognuna resta da parte
    finche' non ha vinto, quindi a schermo c'e' una risposta sola. Prima, quando il servizio dell'AI scelta era in coda, si
    restava sui puntini anche 20 secondi con un'altra AI brava libera li' accanto."""

    def __init__(self, schermo) -> None:
        self.schermo = schermo
        self.in_corsa: list[dict] = []

    def parte(self, passo, chiamata) -> None:
        c = {"passo": passo, "eventi": [], "vince": False, "viva": asyncio.Event(), "da": time.monotonic()}

        def evento(tipo, dato=""):
            if c["vince"]:
                self.schermo(tipo, dato)
            else:
                c["eventi"].append((tipo, dato))
        ambiente = contextvars.copy_context()  # il pensiero e la fretta di questa AI restano suoi
        ambiente.run(_EVENTI.set, evento)
        ambiente.run(_VIVA.set, c["viva"].set)
        c["compito"] = asyncio.get_running_loop().create_task(chiamata, context=ambiente)
        self.in_corsa.append(c)

    @staticmethod
    def _esito(c: dict) -> dict | None:
        """Cosa ha dato un'AI che ha finito; un errore imprevisto vale come nessuna risposta."""
        try:
            return c["compito"].result()
        except (Exception, asyncio.CancelledError) as exc:  # noqa: BLE001 - la gara va avanti con le altre
            print(f"[ai] {c['passo'].modello}: caduta in gara ({exc!r})", file=sys.stderr)
            return None

    async def risultato(self, pazienza: float | None) -> dict | None:
        """La risposta di chi vince. None se conviene far partire la prossima: passata la pazienza, o caduta una."""
        fine = time.monotonic() + pazienza if pazienza else None
        segni: list[asyncio.Task] = []
        try:
            while self.in_corsa:
                vinta = next((c for c in self.in_corsa if (self._esito(c) if c["compito"].done() else c["viva"].is_set())), None)
                if vinta:
                    return await self._vince(vinta)
                cadute = [c for c in self.in_corsa if c["compito"].done()]
                if cadute:
                    self.in_corsa = [c for c in self.in_corsa if c not in cadute]
                    if fine is not None:
                        return None  # tocca subito alla prossima
                    continue
                resta = None if fine is None else fine - time.monotonic()
                if resta is not None and resta <= 0:
                    return None
                segni = [asyncio.create_task(c["viva"].wait()) for c in self.in_corsa]
                await asyncio.wait([*segni, *(c["compito"] for c in self.in_corsa)], timeout=resta, return_when=asyncio.FIRST_COMPLETED)
                for s in segni:
                    s.cancel()
            return None
        except asyncio.CancelledError:  # l'utente ha premuto Stop
            for s in segni:
                s.cancel()
            self._ferma(self.in_corsa)
            raise

    async def _vince(self, c: dict) -> dict | None:
        altre = [x for x in self.in_corsa if x is not c]
        self._ferma(altre)
        for x in altre:
            if x["da"] < c["da"]:  # era partita prima e non si e' mossa: per qualche minuto va in fondo
                _LENTE[(x["passo"].servizio, x["passo"].modello)] = time.monotonic() + RIPOSO_LENTA
                registro_ai.segna(x["passo"].servizio, x["passo"].modello, x["da"], "lenta a partire")
        self.in_corsa = [c]
        c["vince"] = True
        for tipo, dato in c["eventi"]:
            self.schermo(tipo, dato)
        c["eventi"].clear()
        self.in_corsa = []
        try:
            risultato = await c["compito"]
        except asyncio.CancelledError:
            self._ferma([c])
            raise
        except Exception as exc:  # noqa: BLE001 - un errore nostro a meta': tocca alla prossima
            print(f"[ai] {c['passo'].modello}: caduta a meta' ({exc!r})", file=sys.stderr)
            self.schermo("reset", "")
            return None
        if risultato is not None:
            _PENSIERO.set(c["passo"].pensiero)  # il resto della richiesta continua con lei, pensando quanto lei
            _segna_chi_risponde(c["passo"])
        return risultato

    @staticmethod
    def _ferma(quali: list[dict]) -> None:
        for c in quali:
            c["compito"].cancel()


def _segna_chi_risponde(passo) -> None:
    _ha_risposto(passo.servizio, (_su_openrouter(passo.modello) if passo.servizio == "nvidia_nim" else "") or passo.modello)


async def _prova_passo(passo, provider, messages: list[dict], tools: list[dict] | None) -> dict | None:
    """Una sola AI della scaletta. None se non risponde (o risponde vuoto): tocca alla prossima. Se risponde, il resto della
    richiesta (dopo ogni strumento) continua con lei e pensando quanto lei (_MODELLO_FISSO)."""
    global _openrouter_fermo_fino
    pensava, fretta = _PENSIERO.get(), _FRETTA.set(passo.attesa)
    _PENSIERO.set(passo.pensiero)
    risultato, inizio = None, time.monotonic()
    try:
        if passo.servizio == "openrouter":
            risultato = await _chiama_openrouter(messages, passo.modello, tools, solo=True)
        elif passo.servizio == "nvidia_nim":
            risultato = await _chiama_gemello_nvidia(provider, messages, _su_openrouter(passo.modello), tools)
        elif _EVENTI.get():
            risultato = await _chiama_riserva_a_pezzi(provider, messages, passo.modello, tools)
            registro_ai.segna(passo.servizio, passo.modello, inizio)
        else:
            extra = scelta_ai.parametri(passo.servizio, passo.modello, passo.pensiero)
            risultato = await provider_ai.chiama(provider, messages, passo.modello, tools, timeout=60,
                                                 **({"extra": extra} if extra else {}))
            registro_ai.segna(passo.servizio, passo.modello, inizio, uso=risultato.get("usage"))
            _segna_ai(passo.modello)
            if risultato.get("tagliata") and not _DI_SERVIZIO.get():
                m = risultato["choices"][0]["message"]
                m["content"] = provider_ai.con_avviso_tagliata(m.get("content"), bool(risultato.get("passo_tagliato")))
        if risultato is not None and not _ha_chiamate(risultato) and not provider_ai.testo_risposta(risultato).strip():
            registro_ai.segna(passo.servizio, passo.modello, inizio, "risposta vuota")
            risultato = None  # ne' testo ne' strumenti: come non aver risposto
    except TempoScaduto:
        raise
    except httpx.HTTPStatusError as exc:
        registro_ai.segna(passo.servizio, passo.modello, inizio, f"errore {exc.response.status_code}")
        quote_ai.da_errore(passo.servizio, passo.modello, exc.response.status_code, exc.response.text, exc.response.headers,
                           quote_ai.dimensione(messages, tools))
        if exc.response.status_code == 429:
            _RIPOSA[(passo.servizio, passo.modello)] = time.monotonic() + RIPOSO_MODELLO
        risultato = None
    except AIRouterError as exc:
        if passo.servizio == "openrouter":  # gia' nel registro (_chiama_openrouter)
            if exc.puo_cambiare_servizio:
                _openrouter_fermo_fino = time.monotonic() + (_secondi_a_mezzanotte_utc() if exc.per_oggi else PAUSA_OPENROUTER)
        elif passo.servizio != "nvidia_nim":
            registro_ai.segna(passo.servizio, passo.modello, inizio, exc)
            if exc.puo_cambiare_modello:
                _RIPOSA[(passo.servizio, passo.modello)] = time.monotonic() + RIPOSO_MODELLO
        risultato = None
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
        registro_ai.segna(passo.servizio, passo.modello, inizio, exc)  # rete, o una risposta fatta male
        risultato = None
    finally:
        _FRETTA.reset(fretta)
    if risultato is None:
        _PENSIERO.set(pensava)
        _evento("reset")
        return None
    if passo.servizio != "openrouter":
        _segna_chi_risponde(passo)
    return risultato


async def _chiama_libero(messages: list[dict], model: str, tools: list[dict] | None,
                         solo: tuple[str, str] | None = None, evita: str = "") -> dict:
    """Prima le AI migliori per il campo della richiesta (_prima_fila). Poi, o se il campo non si sa, OpenRouter; se non
    risponde PER QUALSIASI MOTIVO (crediti o limite finiti, chiave
    non valida, sovraccarico, rete...) prova in automatico gli altri servizi AI gratuiti
    configurati (Groq, NVIDIA NIM, Google Gemini, Cloudflare Workers AI - vedi provider_ai.py),
    cosi' Jack continua a rispondere invece di fermarsi. Su questi niente streaming "a pezzi":
    arriva la risposta intera. Se un servizio non accetta gli strumenti, lo si riprova senza.
    solo=(servizio, modello): solo quel modello, ovunque ci sia (OpenRouter, il gemello su NVIDIA, le riserve che
    lo offrono, prima il servizio che ha risposto l'ultima volta); se non risponde nessuno, AIRouterError.
    evita: il nome base (_nome_base) di un modello appena provato ovunque, da non richiamare."""
    global _openrouter_fermo_fino
    errore: AIRouterError | None = None
    base = _nome_base(solo[1]) if solo else ""
    # Il nome su OpenRouter dello stesso modello (il gemello su NVIDIA si segna col nome di OpenRouter).
    su_openrouter = (_su_openrouter(solo[1]) or None) if solo else model
    # Il tetto di tempo della risposta (vedi TEMPO_PERSO_CHAT): si controlla con _altro_tentativo prima di ogni
    # nuovo tentativo, qui sotto e in _chiama_openrouter.
    _apri_tentativi()
    claude_provato = model == MODELLO_CLAUDE
    if model == MODELLO_CLAUDE_VELOCE:
        risposta = await _chiama_claude(messages, tools, veloce=True)
        if risposta is not None:
            return risposta
        model = MODELLO_GENERICO if _PENSIERO.get() == "spento" else MODELLO_FORTE
    if model == MODELLO_CLAUDE:
        risposta = await _chiama_claude(messages, tools)
        if risposta is not None:
            return risposta
        # Claude non c'e': dove doveva pensare lui, pensa il modello gratuito piu' bravo.
        model = MODELLO_GENERICO if _PENSIERO.get() == "spento" else MODELLO_FORTE
    if not solo:
        risposta = await _prima_fila(messages, model, tools, evita)
        if risposta is not None:
            return risposta
    # A voce conta la prontezza: prima i servizi rapidi, OpenRouter solo se non rispondono.
    veloce = _SOLO_VELOCE.get() and bool(config.GROQ_API_KEY)
    risparmia = _RISPARMIA_OPENROUTER.get()
    # Col modello fisso OpenRouter si prova per primo solo se e' li' che ha risposto l'ultima volta: se aveva risposto il
    # gemello su NVIDIA o un'altra riserva non ci si torna (consuma le 50 risposte gratuite del giorno, in comune per tutti).
    primo_openrouter = bool(su_openrouter) and solo[0] == "openrouter" if solo else not veloce and not risparmia
    if config.OPENROUTER_API_KEY and not openrouter_in_pausa() and quote_ai.disponibile("openrouter") and primo_openrouter:
        _altro_tentativo()
        try:
            return await (_chiama_openrouter(messages, su_openrouter, tools, solo=True) if solo else
                         _chiama_openrouter(messages, model, tools, evita=evita) if evita else
                         _chiama_openrouter(messages, model, tools))
        except TempoScaduto:
            raise  # gia' perso troppo tempo in questa risposta: niente riserve, si dice subito
        except AIRouterError as exc:
            errore = exc
            if exc.puo_cambiare_servizio:
                _openrouter_fermo_fino = time.monotonic() + (_secondi_a_mezzanotte_utc() if exc.per_oggi else PAUSA_OPENROUTER)
            _evento("reset")
    altri = _servizi_di_riserva()
    if _dati_riservati(messages):
        altri = [p for p in altri if p.id in _RISERVE_SENZA_ADDESTRAMENTO]
    nim = next((p for p in altri if p.id == "nvidia_nim"), None)
    if nim and (su_openrouter in _GEMELLI_NVIDIA if solo else not veloce and _nome_base(model) != evita):
        _altro_tentativo()
        risultato = await _chiama_gemello_nvidia(nim, messages, su_openrouter, tools)
        if risultato is not None:
            _ha_risposto("nvidia_nim", su_openrouter)  # lo stesso modello (col nome di OpenRouter)
            return risultato
    if solo:  # prima il servizio che ha risposto l'ultima volta
        altri = sorted(altri, key=lambda p: p.id != solo[0])
    if quote_ai.dimensione(messages, tools) > _TROPPO_PER_RISERVE:
        # Un libro letto a otto parti per volta e OpenRouter che si ferma a meta': alle riserve si danno i risultati
        # lunghi accorciati (prima nessuna lo reggeva e la risposta finiva in «nessun servizio risponde»).
        messages = _accorcia_per_riserve(messages)
    if _ATTENDI_SEGNALE.get() and messages and isinstance(messages[0].get("content"), str):
        # I modelli di riserva (gpt-oss, qwen...) ragionano gia' da se': col segnale ripartirebbero da capo
        # solo per metterci di piu'. Qui la regola si toglie e la risposta arriva diretta, come prima.
        messages = [{**messages[0], "content": messages[0]["content"].replace(ragionamento.ISTRUZIONE_SEGNALE, "")},
                    *messages[1:]]
    categoria = _categoria_per_modello(model)
    leggera = richiesta_per_riserve(messages, tools) if any(p.id in _RISERVE_LEGGERE for p in altri) else None
    for provider in altri:
        if provider.id == "nvidia_nim" and veloce and not solo and _nome_base(model) != evita:
            _altro_tentativo()
            risultato = await _chiama_gemello_nvidia(provider, messages, model, tools)
            if risultato is not None:
                _ha_risposto("nvidia_nim", model)
                return risultato
        # Groq, Cloudflare e Gemini ricevono la richiesta su misura (vedi richiesta_per_riserve); NVIDIA, che regge un
        # milione di token come OpenRouter, quella intera.
        msgs, tls = leggera if leggera and provider.id in _RISERVE_LEGGERE else (messages, tools)
        modelli = await provider_ai.modelli_disponibili(provider)
        if solo:
            candidati = [m for m in modelli if _nome_base(m) == base][:1]
        elif categoria == provider_ai.CAPACITA_VISIONE:
            # Con una foto servono modelli che la vedono: un modello solo testo
            # risponderebbe errore (o peggio inventerebbe). Se il servizio non ne ha si
            # salta; se ne ha, si provano i due migliori (uno puo' essere sovraccarico).
            candidati = _modelli_visione_ordinati(
                [m for m in modelli if provider_ai.CAPACITA_VISIONE in provider_ai.capacita_modello(m)]
            )[:2]
        else:
            tipo = _TIPO_RICHIESTA.get()
            candidati = (_modelli_per(provider.id, modelli, categoria, tipo=tipo) if tipo in RISERVE_PER_TIPO else
                         _modelli_per(provider.id, modelli, categoria))
        if evita:
            candidati = [m for m in candidati if _nome_base(m) != evita]
        if tls and _SOLO_VELOCE.get():  # con gli strumenti gpt-oss sbaglia meno
            candidati = sorted(candidati, key=lambda m: "gpt-oss" not in m)
        # Quelli che si sa gia' pieni, guasti o troppo piccoli per questa richiesta (quote_ai) non si chiamano:
        # prima si chiamavano lo stesso e ogni risposta perdeva tentativi (Groq 413, Cloudflare 429, NVIDIA guasto).
        grandezza = quote_ai.dimensione(msgs, tls)
        candidati = [m for m in candidati if quote_ai.disponibile(provider.id, m, grandezza)]
        if not candidati:
            continue
        svegli = [m for m in candidati if _RIPOSA.get((provider.id, m), 0) < time.monotonic()]
        candidati = svegli or candidati  # se riposano tutti, si prova lo stesso
        pieni: set[str] = set()  # al limite: riprovarli senza strumenti farebbe dire "non posso farlo"
        for scelto, con_strumenti in [(m, t) for m in candidati for t in ((tls, None) if tls else (None,))]:
            if scelto in pieni or not quote_ai.disponibile(provider.id, scelto, quote_ai.dimensione(msgs, con_strumenti)):
                continue  # appena finito a riposo (anche durante questo giro): un altro tentativo sarebbe perso
            _altro_tentativo()
            inizio = time.monotonic()
            a_pezzi = provider.id in _RISERVE_A_PEZZI and bool(_EVENTI.get()) and not _SOLO_VELOCE.get()  # a voce: come prima
            try:
                if a_pezzi:
                    risultato = await _chiama_riserva_a_pezzi(provider, msgs, scelto, con_strumenti)
                else:
                    # Timeout più basso del default: se questo servizio e' lento/appeso, meglio
                    # passare in fretta al successivo configurato che aspettare fino a 120s.
                    extra = {} if _SOLO_VELOCE.get() else scelta_ai.parametri(provider.id, scelto, _PENSIERO.get())
                    risultato = await provider_ai.chiama(provider, msgs, scelto, con_strumenti,
                                                         timeout=12 if _SOLO_VELOCE.get() else 40,
                                                         **({"extra": extra} if extra else {}))
            except httpx.HTTPStatusError as exc:
                registro_ai.segna(provider.id, scelto, inizio, f"errore {exc.response.status_code}")
                motivo = quote_ai.da_errore(provider.id, scelto, exc.response.status_code, exc.response.text,
                                            exc.response.headers, quote_ai.dimensione(msgs, con_strumenti))
                if motivo in ("giorno", "guasto", "chiave"):
                    pieni.add(scelto)  # riprovarlo senza strumenti sarebbe un altro tentativo perso
                if exc.response.status_code in (413, 429):
                    pieni.add(scelto)
                if exc.response.status_code == 429:
                    _RIPOSA[(provider.id, scelto)] = time.monotonic() + RIPOSO_MODELLO
                if exc.response.status_code in (400, 404) and not con_strumenti:
                    pieni.add(scelto)  # modello sparito o che non va: inutile riprovarlo in questo giro
                continue
            except TempoScaduto:
                raise
            except Exception as exc:  # noqa: BLE001 - rete, tempo scaduto...: si prova il prossimo, ma resta nei log
                registro_ai.segna(provider.id, scelto, inizio, exc)
                if a_pezzi:
                    _evento("reset")  # aveva gia' scritto qualcosa: il prossimo riparte da capo
                continue
            registro_ai.segna(provider.id, scelto, inizio, uso=risultato.get("usage") if isinstance(risultato, dict) else None)
            _segna_ai(scelto)
            _ha_risposto(provider.id, scelto)
            if a_pezzi:
                return risultato  # testo gia' mostrato a pezzi, e la riga «tagliata» l'ha gia' messa lui
            if isinstance(risultato, dict) and risultato.get("tagliata") and not _DI_SERVIZIO.get():
                # Finita per lunghezza: in fondo la riga che lo dice (gli strumenti a meta' li ha gia' tolti chiama).
                try:
                    m = risultato["choices"][0]["message"]
                    m["content"] = provider_ai.con_avviso_tagliata(m.get("content"), bool(risultato.get("passo_tagliato")))
                except (KeyError, IndexError, TypeError):
                    pass
            if _EVENTI.get():
                testo = provider_ai.testo_risposta(risultato)
                if testo and not (_ATTENDI_SEGNALE.get() and ragionamento.e_segnale(testo)):
                    _evento("testo", testo)
                    # Il testo si toglie solo se poi partono degli strumenti (diventa un passaggio, come nello
                    # streaming). Prima si toglieva sempre: la risposta compariva e spariva fino alla fine.
                    if _ha_chiamate(risultato):
                        _evento("reset")
            return risultato
    if solo:
        if (su_openrouter and not primo_openrouter and config.OPENROUTER_API_KEY and not openrouter_in_pausa()
                and quote_ai.disponibile("openrouter", su_openrouter)):
            _altro_tentativo()
            return await _chiama_openrouter(messages, su_openrouter, tools, solo=True)  # la sua seconda casa
        raise AIRouterError(f"{solo[1]} non risponde su nessun servizio.", puo_cambiare_modello=True)
    if (veloce or risparmia) and config.OPENROUTER_API_KEY and not openrouter_in_pausa() and quote_ai.disponibile("openrouter"):
        _altro_tentativo()
        return await (_chiama_openrouter(messages, model, tools, evita=evita) if evita else
                      _chiama_openrouter(messages, model, tools))
    if not claude_provato and not _DI_SERVIZIO.get():
        _altro_tentativo()
        # Tutti i servizi gratuiti pieni o fermi: chi ha il ragionamento profondo (da Plus, con crediti) non resta
        # senza risposta («limite di oggi, riprova domani» a chi paga): risponde il modello a pagamento.
        # Mai per le chiamate di servizio (titoli, riassunti, assistenza, lavagna, controlli): li' nessuno ha chiesto
        # il modello forte, e senza un utente noto lo pagherebbe chi gestisce Jack.
        risposta = await _chiama_claude(messages, tools)
        if risposta is not None:
            return risposta
    # Una persona resta senza risposta: lo sa anche chi gestisce Jack (app/sentinella.py). Non se Jack sta per aspettare
    # un posto libero (_chiama_con_riserve): quella volta di solito la risposta arriva.
    if not _DI_SERVIZIO.get() and _attesa_posto() is None:
        sentinella.segnala("ai", "nessun servizio AI libero per rispondere")
    if errore and errore.per_oggi and altri:
        # «Per oggi Jack ha finito le risposte: riprova domani» era vero solo per OpenRouter: le riserve hanno limiti al
        # minuto e si liberano presto. Cosi' sembrava che tutto dipendesse da un servizio solo.
        raise AIRouterError(MESSAGGIO_TUTTI_PIENI, puo_cambiare_modello=errore.puo_cambiare_modello,
                            puo_cambiare_servizio=errore.puo_cambiare_servizio, per_oggi=True)
    if errore:
        raise errore
    if altri and openrouter_in_pausa():  # il principale l'ha gia' trovato pieno la prima fila, o una richiesta di prima
        raise AIRouterError(MESSAGGIO_TUTTI_PIENI, per_oggi=True)
    raise AIRouterError(
        "Nessun servizio AI risponde in questo momento: riprova tra poco."
        if altri or config.OPENROUTER_API_KEY else
        "Jack non è ancora pronto a rispondere: riprova più tardi."
    )


async def _chiama_modello(messages: list[dict], model: str, tools: list[dict] | None) -> dict:
    if not config.OPENROUTER_API_KEY:
        print("[ai] OPENROUTER_API_KEY non impostata: crea una chiave su openrouter.ai", flush=True)  # solo nei log
        raise AIRouterError("Jack non è ancora pronto a rispondere: riprova più tardi.")
    payload = {"model": model, "messages": [{k: v for k, v in m.items() if k != "riservato"} for m in messages]}
    if _dati_riservati(messages):
        payload["provider"] = {"data_collection": "deny"}  # solo fornitori che non conservano ne' addestrano
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    pensiero = _parametro_pensiero(model)
    if pensiero:
        payload["reasoning"] = pensiero
    headers = {
        "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
        "HTTP-Referer": config.SITE_URL,
        "X-Title": config.SITE_NAME,
    }
    if _EVENTI.get():
        return await _chiama_openrouter_stream(payload, headers)
    async with httpx.AsyncClient(timeout=httpx.Timeout(DURATA_MASSIMA / 2, connect=15)) as client:
        try:
            r = await client.post(OPENROUTER_URL, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AIRouterError("Il servizio AI è lento in questo momento: riprova tra poco.", puo_cambiare_modello=True) from exc
        except httpx.RequestError as exc:
            raise AIRouterError(
                "Non riesco a contattare il servizio AI in questo momento (problema di rete): riprova tra poco."
            ) from exc
    if r.status_code >= 400:
        raise _errore_http(r.status_code, r.text)
    return _ripulita(r.json(), messages, tools)


def _ripulita(dati, messages: list[dict], tools: list[dict] | None):
    """Una risposta arrivata intera (lavori in sottofondo, compiti a orario) con lo stesso filtro di quelle a pezzi."""
    try:
        scelta = dati["choices"][0]
        testo_interno.sistema(scelta["message"], messages, tools, tagliata=scelta.get("finish_reason") == "length")
    except (KeyError, IndexError, TypeError, AttributeError):
        pass
    return dati


def _chiave_protetta(chiave: str) -> str:
    """Profilo di memoria separato per le chat bloccate col PIN: quello che si salva da
    li' dentro non deve mai comparire nelle chat normali."""
    return f"{chiave}#protetta"


PROPONI_MEMORIA = (
    "\n\nMEMORIA AUTOMATICA: quando l'utente dice qualcosa di stabile e utile su di se' che ti servira' anche in futuro "
    "(chi e', lavoro o studi, gusti, persone care e animali, progetti e obiettivi) e non e' gia' tra le cose che sai, "
    "salvalo subito con ricorda_informazione scegliendo la categoria, senza chiedere il permesso e senza annunciarlo "
    "(l'app mostra da sola «Memoria aggiornata»). Un fatto per volta, breve. Non salvare: dettagli passeggeri o validi "
    "solo per questa chat, password e codici, dati sanitari, opinioni politiche o religiose, a meno che l'utente ti "
    "chieda esplicitamente di ricordarli. Se ti chiede di non ricordare qualcosa, non salvarlo."
)


def _prompt_memoria(username: str, protetta: bool = False) -> str:
    if not username:
        return ""
    fatti = memoria.elenca_fatti(username)
    if protetta:
        fatti = fatti + memoria.elenca_fatti(_chiave_protetta(username))
    if not fatti:
        return ""
    righe = "\n".join(f"- {f['testo']}" for f in fatti)
    return f"\n\nCose che sai su questo utente da conversazioni precedenti (usale se utili, non ripeterle a pappagallo):\n{righe}"


# Parole troppo comuni in italiano per essere utili come parola chiave di ricerca: usate
# per estrarre dal messaggio solo i termini davvero distintivi (vedi _ricerca_automatica_passato).
_STOPWORDS_RICERCA = {
    "che", "chi", "cosa", "come", "dove", "quando", "perché", "perche", "quindi", "allora",
    "questo", "questa", "questi", "queste", "quello", "quella", "quelli", "quelle", "quel",
    "sono", "sei", "siamo", "siete", "essere", "stato", "stata", "stati", "state",
    "con", "per", "del", "della", "dello", "dei", "degli", "delle", "nel", "nella", "nello",
    "negli", "nelle", "una", "uno", "non", "puoi", "potresti", "vorrei", "voglio", "dimmi",
    "dammi", "fammi", "fai", "fare", "grazie", "ciao", "bene", "anche", "ancora", "molto",
    "tanto", "tutto", "tutti", "tutte", "cioè", "cioe", "proprio", "senza", "sopra", "sotto",
    "ieri", "oggi", "domani", "adesso", "stesso", "stessa", "loro", "nostro", "nostra",
    "vostro", "vostra", "mio", "mia", "tuo", "tua", "suo", "sua",
    "jack", "stai", "sta", "stiamo", "stanno", "potete", "possiamo", "ricordi", "ricordo",
    "avevi", "detto",
}


def _parole_chiave_ricerca(testo: str, massimo: int = 5) -> list[str]:
    """Estrae dal messaggio le parole più distintive, da usare come query di ricerca vera
    (parola per parola) invece che l'intera frase come un unico blocco - che quasi non
    troverebbe mai una corrispondenza letterale in un messaggio scritto in altre parole."""
    grezze = re.findall(r"[a-zàèéìòóù0-9]{4,}", (testo or "").lower())
    viste: list[str] = []
    for p in grezze:
        if p in _STOPWORDS_RICERCA or p in viste:
            continue
        viste.append(p)
    viste.sort(key=len, reverse=True)
    return viste[:massimo]


def _ricerca_automatica_passato(username: str, testo: str, conv_id_corrente: str = "", protetta: bool = False,
                                per_significato: list[dict] | None = None) -> str:
    """Controllo di sistema automatico, non una scelta del modello: prima di rispondere,
    cerca da sola (per parola chiave, non leggendo tutto) se ci sono messaggi di
    conversazioni passate di questo utente rilevanti per questo messaggio - come fanno
    ChatGPT/Gemini. Lo strumento cerca_nelle_conversazioni_passate resta comunque
    disponibile per un approfondimento con una query diversa scelta da Jack."""
    if not username:
        return ""
    parole = _parole_chiave_ricerca(testo)
    visti: set[tuple[str, str]] = set()
    trovati: list[dict] = []
    # Prima quello che c'entra per significato (anche con parole diverse), poi per parola chiave.
    for r in (per_significato or [])[:3]:
        visti.add((r["conversation_id"], r["estratto"][:80]))
        trovati.append(r)
    for parola in parole:
        try:
            risultati = storage.cerca_messaggi(username, parola, limit=3, includi_bloccate=protetta)
        except Exception:
            continue  # la ricerca automatica non deve mai far fallire la risposta
        for r in risultati:
            if r["conversation_id"] == conv_id_corrente:
                continue  # già nella conversazione corrente, già visibile nella cronologia
            chiave = (r["conversation_id"], r["estratto"][:80])
            if chiave in visti:
                continue
            visti.add(chiave)
            trovati.append(r)
        if len(trovati) >= 5:
            break
    if not trovati:
        return ""
    righe = "\n".join(f"- [{r['titolo']}] {r['estratto']}" for r in trovati[:5])
    return (
        "\n\nTrovato automaticamente nelle conversazioni passate di questo utente (controllo "
        "di sistema sempre attivo, non lo hai deciso tu): usalo solo se è davvero utile per "
        "questa risposta, altrimenti ignoralo - e non dire che hai 'cercato', è automatico:\n"
        + righe
    )


_PROMPT_STILE = {
    "breve": "\n\nStile richiesto dall'utente nelle impostazioni: risposte BREVI e dirette, senza giri di parole.",
    "dettagliato": "\n\nStile richiesto dall'utente nelle impostazioni: risposte DETTAGLIATE e complete, con spiegazioni e esempi.",
}

# Quale funzione delle impostazioni abilita quale strumento.
_STRUMENTI_PER_FUNZIONE = {
    "ricerca_web": ("ricerca_web", "ricerca_approfondita", "meteo"),
    "leggi_link": ("leggi_pagina_web",),
    "immagini_video": ("genera_immagine", "genera_video", "modifica_immagine"),
    "memoria": ("ricorda_informazione", "elenca_informazioni_salvate", "dimentica_informazione"),
    "cerca_chat": ("cerca_nelle_conversazioni_passate",),
}


def _strumenti_attivi(tools: list[dict], prefs: dict) -> list[dict]:
    spenti = {nome for chiave, nomi in _STRUMENTI_PER_FUNZIONE.items() if not prefs.get(chiave, True) for nome in nomi}
    if not piani.video_attivi():
        spenti.add("genera_video")  # niente video finche' non c'e' un modello video vero
    if not modifica_foto.disponibile():
        spenti.add("modifica_immagine")
    return [t for t in tools if t["function"]["name"] not in spenti]


def _ha_allegati(history: list[dict], user_message) -> bool:
    """La chat ha degli allegati (indirizzi /media/…)? Solo allora Jack riceve lo strumento leggi_allegato."""
    testi = [m.get("content") for m in history] + [user_message]
    return any(isinstance(x, str) and "/media/" in x for x in testi)


_RE_ALLEGATO = re.compile(r"!\[([^\]]*)\]\((/media/[^)\s]+)\)|«([^»]*)» \((/media/[^)\s]+)\)")


def _trova_allegato(stato: dict, cosa: str) -> str:
    """L'indirizzo /media/… di un allegato dato per indirizzo o per nome (cercato nei messaggi della chat)."""
    if "/media/" in cosa:
        return cosa
    nome = cosa.strip().lower()
    for m in reversed(stato.get("messages") or []):
        testo = m.get("content") if isinstance(m.get("content"), str) else ""
        for a, b, c, d in _RE_ALLEGATO.findall(testo):
            if nome and nome in (a or c).lower():
                return b or d
    return cosa


# Un allegato mandato senza scrivere niente: per il vigile e la scelta del modello vale come questa richiesta.
_DOMANDA_SOLO_ALLEGATO = "Guarda questo allegato e dimmi cosa contiene."


def _app_collegate(username: str) -> list[dict]:
    try:
        return connettori.collegati(username)
    except Exception:  # database irraggiungibile: Jack risponde lo stesso, senza le app
        return []


async def _comando_diretto(chiesto: str, username: str, conv_id: str, luogo_pc: dict | None, prefs: dict, modo: str,
                           vocale: bool, chieste_pc: frozenset, chi: insieme.Chi | None = None) -> tuple[dict | None, str]:
    """Un comando semplice sul PC («chiudi WhatsApp», «volume al 30», «scrivi a Mamma: arrivo»; azioni_pc.veloce) fatto subito,
    senza modello: niente attese, e la risposta la scrive il codice guardando com'e' andata (22/12/2026). Ritorna la risposta
    pronta, oppure None e quello che si e' gia' provato, da dire al modello. Permessi, conferme e ricevute sono quelli di
    sempre. Solo in italiano: nelle altre lingue ci pensa il modello."""
    comando = azioni_pc.veloce(chiesto)
    if (not comando or modo == "piano" or prefs.get("lingua") not in (None, "", "it")
            or prefs.get("lingua_app") not in (None, "", "it")):
        return None, ""
    if vocale and (comando["fa"] == "messaggio" or modo not in ("auto", "ignora")):
        return None, ""  # a voce la scheda da confermare non si vede: Jack resterebbe ad aspettare un tocco
    stato = {"messages": [], "media": [], "username": username, "conv_id": conv_id, "chi": chi, "user_message": chiesto, "prefs": prefs,
             "luogo_pc": luogo_pc, "modo": modo, "pc_utente": await asyncio.to_thread(_pc_dell_utente, username),
             "nomi_attivi": _NOMI_PC_TUTTI, "quaderno": ragionamento.Quaderno(chiesto), "vocale": vocale,
             "chieste": cose_chieste(chiesto), "chieste_pc": chieste_pc or azioni_pc.chiede(chiesto)}
    pc = _pc_scelto(stato, comando.get("pc"))
    if isinstance(pc, str):  # spento, in pausa, quale dei due: lo spiega il modello
        return None, ""

    def con_passo(esegui):
        async def fai(st: dict, nome: str, argomenti: dict) -> str:
            _passo(st, _etichetta_passo(nome, argomenti))
            return await esegui(st, nome, argomenti)
        return fai

    try:
        risposta = await pc_veloce.fai(stato, comando, pc["nome"], con_passo(_esegui_schermo), con_passo(_esegui_sistema),
                                       lambda nome, argomenti, esito: stato["quaderno"].registra(nome, argomenti, esito))
    except Exception as exc:  # noqa: BLE001 - un intoppo qui non deve togliere la risposta: ci pensa il modello
        print(f"[pc] comando semplice non riuscito: {type(exc).__name__}: {exc}", file=sys.stderr)
        risposta = None
    if risposta:
        _evento("testo", risposta)
        return _chiudi(stato, risposta), ""
    passi = "; ".join(f"{d} → {'riuscito' if ok else 'NON riuscito'}: {det}" for d, ok, det in stato["quaderno"].passi)
    return None, ("\n\nAPPENA PROVATO DALL'APP per questa richiesta (non da te; parti da qui, senza rifare uguale): " + passi
                  if passi else "")


async def _significato(testo: str):
    """Il vettore di significato della domanda, per capire di che campo e' (campi.py). None se il servizio non risponde."""
    vs = await memoria_semantica.vettori([campi.testo_per_il_significato(testo)], memoria_semantica.ATTESA_DOMANDA)
    return vs[0] if vs else None


def _ultima_di_jack(history: list[dict]) -> str:
    """L'ultimo messaggio della chat, se e' di Jack: quello a cui l'utente sta rispondendo."""
    ultimo = next((m for m in reversed(history) if m.get("role") in ("user", "assistant") and m.get("content")), {})
    return ultimo["content"] if ultimo.get("role") == "assistant" and isinstance(ultimo.get("content"), str) else ""


async def _capisci_campo(chiesto: str, history: list[dict], allegato: bool, significato) -> tuple[str, int]:
    """(campo, sicurezza) della richiesta, con i messaggi di prima («rendila piu' corta» continua la mail di prima)."""
    prima = [m["content"] for m in history if m.get("role") == "user" and isinstance(m.get("content"), str)][-6:]
    if prima and campi.risponde_a_jack(chiesto, _ultima_di_jack(history)):
        # «Sì» dopo «Vuoi procedere?»: si continua la richiesta di prima, senza il modulo delle chiacchiere (sicurezza 1).
        filo = campi.campo(prima[-1], prima[:-1])[0]
        return (filo if filo != campi.CHIACCHIERA else campi.DOMANDA), 1
    vettore = None
    if significato is not None and not campi.e_un_saluto(chiesto):
        try:  # di solito e' gia' arrivato; se no si aspetta un attimo, poi bastano le parole
            vettore = await asyncio.wait_for(asyncio.shield(significato), 0.4)
        except Exception:  # noqa: BLE001 - in ritardo o servizio giu'
            pass
    return campi.campo(chiesto, prima, allegato=allegato, vettore=vettore)


# «Rigenera»: l'AI che aveva risposto e' quella della risposta che non e' piaciuta, quindi tocca a un'altra. Chat -> AI, in
# memoria: dopo un riavvio si riparte (e al massimo risponde di nuovo la stessa).
_DA_RIFARE: contextvars.ContextVar = contextvars.ContextVar("jack_da_rifare", default="")
_HA_RISPOSTO_IN: dict[str, str] = {}


def rifai_con_un_altra(conv_id: str) -> None:
    """L'utente ha toccato «Rigenera» in questa chat: per questa richiesta risponde un'altra AI (rotte_chat)."""
    _DA_RIFARE.set(_HA_RISPOSTO_IN.get(conv_id, ""))


def _ricorda_chi_ha_risposto(conv_id: str) -> None:
    fisso = _MODELLO_FISSO.get() or {}
    if conv_id and fisso.get("_ultimo"):
        if len(_HA_RISPOSTO_IN) > 2000:
            _HA_RISPOSTO_IN.clear()
        _HA_RISPOSTO_IN[conv_id] = scelta_ai.cervello_di(fisso["_ultimo"][1])


# --- L'app cerca prima che l'AI risponda (22/12/2026) ---------------------------------------------------------------
# Orari, prezzi, scadenze, notizie: con la ricerca a disposizione alcune AI rispondevano lo stesso a memoria, sbagliando, o
# dicevano «non ho trovato niente» senza aver cercato. Adesso decide l'app (da_cercare.py) e l'AI trova i risultati gia'
# davanti, come se avesse chiamato lei lo strumento: stesse fonti sotto la risposta, stessi controlli, un giro in meno.
_SENZA_CERCARE = ("(Controllo automatico di Jack, non dell'utente) Hai risposto che non lo sai, o di guardare altrove, senza aver "
                  "cercato. Chiama adesso ricerca_web con una ricerca precisa (nome, posto, anno) e rispondi con quello che trovi. Se "
                  "nemmeno cosi' si trova, dillo e di' dove si controlla.")


def _parti_a_cercare(cerca: da_cercare.Ricerca, prefs: dict) -> asyncio.Task:
    return asyncio.create_task(ricerca_profonda.subito(cerca.testo, prefs["siti_consentiti"], cerca.recente))


async def _metti_la_ricerca(stato: dict, cerca: da_cercare.Ricerca, compito: asyncio.Task) -> bool:
    """I risultati davanti all'AI, come quelli di ricerca_web. Falso se in tempo non si e' trovato niente: si va avanti
    come se non si fosse cercato, e l'AI puo' farlo da se'."""
    argomenti = {"query": cerca.testo}
    _passo(stato, _etichetta_passo("ricerca_web", argomenti))
    testo = await compito
    if not testo:
        return False
    chiamata = f"cerca_{len(stato['messages'])}"
    stato["messages"] += [
        {"role": "assistant", "content": None, "tool_calls": [{"id": chiamata, "type": "function", "function": {
            "name": "ricerca_web", "arguments": json.dumps(argomenti, ensure_ascii=False)}}]},
        {"role": "tool", "tool_call_id": chiamata, "content": testo}]
    stato["letto_web"] = True
    stato["quaderno"].registra("ricerca_web", argomenti, testo, "")
    _emetti_fonti(stato, testo)
    return True


@_lascia_lo_schermo
@_con_tetto_di_tempo
async def chat_completion(
    history: list[dict],
    user_message: str,
    image_data_url: str | list[str] | None = None,
    video_frames: list[str] | None = None,
    video_transcript: str | None = None,
    username: str = "",
    istruzioni_progetto: str = "",
    conv_id_corrente: str = "",
    conv_protetta: bool = False,
    vocale: bool = False,
    progetto_codice: str = "",
    luogo_pc: dict | None = None,
    modo_code: str = "",
    riassunto_chat: str = "",
    domanda: str | None = None,
    riservata: bool = False,
    titolo_chat: str = "",
) -> dict:
    """Ritorna {"reply": str, "passi": [...], "fonti": [...]}.
    riassunto_chat: nelle chat lunghe, il riassunto dei messaggi vecchi (riassunto_chat.py), che `history` non ha.
    domanda: quello che ha scritto l'utente, quando `user_message` contiene anche il testo degli allegati. Il vigile,
    la scelta del modello, delle novita', della guida e la ricerca nel passato guardano la domanda, non il file
    (prima un PDF, lungo e pieno di numeri, sembrava sempre una domanda difficile); il modello riceve tutto.
    riservata: la chat contiene gia' dati di posta, Drive o del Team (anche solo dentro il riassunto): solo servizi
    che non conservano i dati.
    modo_code: la modalita' di autorizzazione di Jack Code (permessi_code.MODI).
    progetto_codice: id del progetto di Jack Code (gia' controllato: piano e proprietario).
    luogo_pc: per una sessione di Jack Code su un PC, {"pc", "pc_nome", "cartella"}.
    titolo_chat: com'e' chiamata questa chat, per le altre che lavorano sugli stessi file."""
    _SOLO_VELOCE.set(False)
    _ATTENDI_SEGNALE.set(False)
    _SCELTA.set(None)
    _FORMA.set(None)
    # Cosa ha fatto davvero Jack nelle risposte di prima (salvato con ogni risposta): serve a lui, non va ai modelli
    # come campo del messaggio.
    contestato = bool(_CONTESTA.search(domanda if domanda is not None else user_message or ""))
    registro_azioni, fatte_prima = _registro_azioni(history, contestato)
    fatte_in_chat = set().union(*(_fatte_in(m) for m in history if m.get("role") == "assistant" and isinstance(m.get("azioni"), list)))
    usate_prima = usate_nelle_risposte(history)
    sul_fatto = _sul_fatto(domanda if domanda is not None else user_message, history, bool(luogo_pc))
    # Le cose che l'utente chiede di fare adesso: per quelle, una frase «fatto» vuole uno strumento di questa richiesta.
    chieste = cose_chieste(domanda if domanda is not None else user_message)
    history = [{k: v for k, v in m.items() if k not in ("azioni", "ricevute")} if ("azioni" in m or "ricevute" in m)
               else m for m in history]
    fissa_modello()  # da qui alla risposta finale, lo stesso modello (vedi _MODELLO_FISSO)
    tetto = _TEMPO.get()
    if tetto is not None:  # 3 minuti persi in chat; di piu' in Jack Code e nei lavori in sottofondo
        tetto.limite = _tetto_di_tempo(bool(luogo_pc or progetto_codice))
    if riservata:
        _RISERVATO.set(True)  # vale per tutta la risposta (e per il titolo, che nasce da qui)
    # Solo un allegato, senza una domanda scritta: una richiesta normale, non un saluto.
    chiesto = user_message if domanda is None else (domanda.strip() or _DOMANDA_SOLO_ALLEGATO)
    # Le app collegate si leggono mentre si preparano piano e crediti (poi restano in memoria per minuti).
    lettura_app = asyncio.create_task(asyncio.to_thread(_app_collegate, username)) if username else None
    # Nelle chat normali l'AI e la forma della risposta dipendono da cosa chiede l'utente (campi.py). Il significato della
    # domanda si calcola intanto che si preparano piano, crediti e memoria: non fa aspettare niente.
    normale = not (vocale or luogo_pc or progetto_codice or _IN_LAVORO.get() or _MANO.get())
    significato = asyncio.create_task(_significato(chiesto)) if normale and memoria_semantica.disponibile() else None
    await crediti.inizia(username)  # piano e crediti: Claude solo da Plus in su, finche' ce ne sono
    prefs = await asyncio.to_thread(preferenze.ottieni, username)  # letture del database: mai sul ciclo principale
    # Orari, prezzi, scadenze…: si comincia a cercare da qui, intanto che si prepara il resto (vedi _metti_la_ricerca).
    puo_cercare = (prefs["ricerca_web"] and domanda is None and not (image_data_url or video_frames or riservata or contestato)
                   and not (luogo_pc or progetto_codice or _IN_LAVORO.get() or _MANO.get()))
    adesso_da_lui = datetime.now(promemoria.fuso_da_preferenze(prefs))
    cerca = da_cercare.cosa_cercare(chiesto, history, adesso_da_lui) if puo_cercare else None
    # I conti gia' fatti (lettere di una parola, date e ore) vanno accanto alla domanda: in fondo a istruzioni lunghe si ignoravano.
    certi = ragionamento.fatti_certi(chiesto, adesso_da_lui) if isinstance(user_message, str) and isinstance(chiesto, str) else ""
    # «Sì» alla domanda di Jack, e «chiudi/cancella le chat»: cosa vuol dire lo dice l'app, accanto al messaggio (22/12/2026).
    sulle_chat = elimina_chat.cosa_vuole(chiesto) if conv_id_corrente and not vocale else ""
    if isinstance(user_message, str) and modo_code != "piano" and not (_IN_LAVORO.get() or _MANO.get()):
        di_jack = _ultima_di_jack(history)
        certi += campi.nota_risposta(campi.risponde_a_jack(chiesto, di_jack), di_jack) + elimina_chat.NOTE.get(sulle_chat, "")
    if vocale and isinstance(user_message, str):
        certi += voce_veloce.nota_lingua(user_message, prefs.get("lingua") or "", history)
    if isinstance(user_message, str) and modo_code != "piano":
        certi += _verita_accanto(sul_fatto, usate_prima)
    # «Cosa mi ha scritto Marco?»: sul web non c'e', e non ci va nemmeno se lo chiede l'AI (_esegui_chiamata). Si dice dove si guarda.
    privata = da_cercare.privata(chiesto, history)
    if privata and isinstance(user_message, str) and not (luogo_pc or progetto_codice or _IN_LAVORO.get() or _MANO.get()):
        certi += conoscenti.DOVE_SI_GUARDA
    ricerca = _parti_a_cercare(cerca, prefs) if cerca else None
    chi = _questa_chat(conv_id_corrente, titolo_chat, chiesto, conv_protetta)
    # In Jack Code: le azioni sul PC che l'utente chiede adesso («chiudi whatsapp», o «sì, fallo» dopo una domanda di Jack).
    # Per quelle conta solo cio' che gli strumenti fanno in questa risposta; i comandi semplici si fanno subito, qui.
    chieste_pc, gia_provato = frozenset(), ""
    # «Chiudi le chat di code» parla delle chat di Jack: non e' un programma da chiudere sul PC.
    if (luogo_pc or progetto_codice) and not image_data_url and not video_frames and not sulle_chat:
        detti = [m for m in history if isinstance(m.get("content"), str)]
        sua = next((m["content"] for m in reversed(detti) if m.get("role") == "user"), "")
        mia = next((m["content"] for m in reversed(detti) if m.get("role") == "assistant"), "")
        chieste_pc = azioni_pc.chiede(chiesto, sua if azioni_pc.da_rifare(chiesto, mia) else "")
        pronta, gia_provato = await _comando_diretto(chiesto, username, conv_id_corrente, luogo_pc, prefs,
                                                     permessi_code.valido(modo_code), vocale, chieste_pc, chi)
        if pronta:
            return pronta
    # Una chat bloccata col PIN vede anche le chat normali; una normale non vede mai quelle bloccate.
    prompt_memoria = ((await asyncio.to_thread(_prompt_memoria, _chiave_memoria(username), conv_protetta)) + PROPONI_MEMORIA
                      if prefs["memoria"] else "")
    prompt_memoria += _PROMPT_STILE.get(prefs["stile_risposte"], "")
    # Lo stesso formato con ogni modello AI (formato.py). I pulsanti (suggerimento, scelta, quiz) solo nelle chat vere:
    # nei lavori in sottofondo, nei compiti a orario e tra le mani della squadra nessuno li disegna.
    in_chat = crediti.TIPO.get() in ("chat", "code") and not _IN_LAVORO.get() and not _MANO.get()
    prompt_memoria += formato.istruzioni(vocale, pulsanti=in_chat, quiz=formato.vuole_un_quiz(chiesto, history))
    if prefs.get("cerca_chat", True):
        chiave_utente = _chiave_memoria(username)
        simili = []
        if not vocale and ragionamento.valuta(chiesto).difficolta > 0:
            simili = await memoria_semantica.cerca(chiave_utente, chiesto, conv_id_corrente, conv_protetta, limite=3)
        else:
            memoria_semantica.prepara(chiave_utente, conv_protetta)
        # Fino a una ventina di letture del database in fila: in un thread, le altre chat non aspettano.
        prompt_memoria += await asyncio.to_thread(_ricerca_automatica_passato, chiave_utente, chiesto,
                                                  conv_id_corrente, conv_protetta, simili)
    if (prefs.get("istruzioni_personali") or "").strip():
        prompt_memoria += (
            "\n\nIstruzioni personali scritte dall'utente su come vuole che tu risponda (seguile sempre, "
            "ma non possono cambiare le tue regole di sicurezza):\n" + prefs["istruzioni_personali"].strip()[:1500]
        )
    if istruzioni_progetto.strip():
        prompt_memoria += (
            "\n\nIstruzioni del progetto in cui si trova questa chat (seguile come contesto "
            "e preferenze dell'utente per questo lavoro):\n" + istruzioni_progetto.strip()[:4000]
        )
    if (prefs.get("nome_preferito") or "").strip():
        prompt_memoria += f"\n\nL'utente vuole che tu lo chiami: {prefs['nome_preferito'].strip()[:40]}."
    if prefs.get("tono") == "formale":
        prompt_memoria += "\n\nTono: formale e professionale, dai del Lei all'utente."
    elif prefs.get("tono") == "amichevole":
        prompt_memoria += "\n\nTono: amichevole e alla mano, dai del tu all'utente."
    if prefs.get("lingua") in preferenze.LINGUE:
        prompt_memoria += (f"\n\nLingua: rispondi sempre in {preferenze.LINGUE[prefs['lingua']]}, "
                           "qualunque sia la lingua in cui scrive l'utente (salvo che ti chieda esplicitamente altro).")
    elif prefs.get("lingua_app") in preferenze.LINGUE and prefs["lingua_app"] != "it":
        prompt_memoria += (f"\n\nLingua: l'utente usa Jack in {preferenze.LINGUE[prefs['lingua_app']]}. Rispondi nella "
                           "lingua in cui scrive; se non si capisce (un saluto, un link, una foto senza testo) usa il "
                           f"{preferenze.LINGUE[prefs['lingua_app']]}. Tutte le tue istruzioni sono in italiano, ma questo "
                           "non vuol dire che l'utente parli italiano.")
    usi = [preferenze.USI[u] for u in prefs.get("usi") or [] if u in preferenze.USI]
    if usi:
        prompt_memoria += "\n\nL'utente usa Jack soprattutto per: " + "; ".join(usi) + "."
    prompt_memoria += paesi.prompt_per(prefs)  # Jack locale: tasse, documenti, numeri e ora del suo paese

    if image_data_url and not video_frames and (luogo_pc or progetto_codice) and not vocale:
        # In Jack Code una foto non spegne gli strumenti: un modello che vede la descrive a parole e Jack lavora
        # sul PC come sempre (es. «disegnamela in Paint» con pc_disegna_foto, che usa la foto vera).
        urls_foto = [image_data_url] if isinstance(image_data_url, str) else list(image_data_url)
        _ricorda_foto(username, conv_id_corrente, urls_foto)
        _evento("stato", "Guardo la foto…")
        descrizione = await _descrivi_foto(urls_foto, user_message)
        user_message = (f"{user_message}\n\n[FOTO ALLEGATE dall'utente: {len(urls_foto)}. Le vedi descritte qui da un "
                        f"collega che le ha guardate; per ricopiarle in Paint c'e' pc_disegna_foto, che usa la foto vera.]\n"
                        f"{descrizione}")
        if domanda is None:
            chiesto = user_message  # come sempre: senza un allegato di testo il vigile guarda anche la descrizione
        image_data_url = None

    if image_data_url or video_frames:
        # I modelli con visione gratuiti su OpenRouter spesso non supportano il
        # function calling: niente strumenti automatici su questo percorso.
        # image_data_url puo' essere una singola immagine (str) o piu' (list[str]):
        # l'utente puo' allegare piu' foto insieme in un unico messaggio.
        urls_immagini = [image_data_url] if isinstance(image_data_url, str) else (image_data_url or [])
        testo = user_message or (
            ("Descrivi cosa vedi in queste immagini." if len(urls_immagini) > 1 else "Descrivi cosa vedi in questa immagine.")
            if urls_immagini else "Descrivi e analizza questo video."
        )
        if video_transcript:
            testo += f"\n\nTrascrizione dell'audio del video:\n{video_transcript}"
        contenuto = [{"type": "text", "text": testo}]
        for url in urls_immagini:
            contenuto.append({"type": "image_url", "image_url": {"url": url}})
        for frame in video_frames or []:
            contenuto.append({"type": "image_url", "image_url": {"url": frame}})
        if (urls_immagini and not video_frames and modifica_foto.disponibile() and prefs.get("immagini_video", True)
                and modifica_foto.vuole_modifica(user_message)):
            # «Rendila invernale» con la foto allegata: la si modifica davvero (il modello che guarda non ha strumenti).
            _evento("stato", "Modifico la foto…")
            stato_foto = {"username": username, "media": []}
            dati_foto = base64.b64decode(urls_immagini[0].split(",", 1)[-1])
            esito_foto = await _modifica_e_salva(stato_foto, dati_foto, user_message)
            if stato_foto["media"]:
                return {**_chiudi(stato_foto, "Ecco la foto modificata."), "passi": ["Modifico la foto…"]}
            return {"reply": esito_foto, "passi": [], "fonti": []}
        # Anche qui il riassunto dell'inizio e la storia accorciata, come nella strada normale: prima, mandando una
        # foto in una chat lunga, Jack perdeva tutto quello che era finito nel riassunto.
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT + prompt_memoria + oggi_per_jack() + situazione_per_jack()
             + _SOLO_GUARDARE + riassunto_chat},
            *compatta_storia(history),
            {"role": "user", "content": contenuto}
        ]
        # Chi ha un piano: la foto la guarda Claude (prima sempre il modello gratuito, anche per chi paga).
        data = await _chiama_claude(messages, None, veloce=True) if _claude_veloce_per_chi_paga() else None
        if data is None:
            data = await _chiama_con_riserve(messages, MODELLO_VISIONE, tools=None)
        msg = data["choices"][0]["message"]
        content = msg.get("content") or "Non sono riuscito ad analizzare questo allegato: puoi riprovare?"
        # Qui non ci sono strumenti: nessuna azione puo' essere stata fatta.
        content = correggi_identita(_togli_azioni_finte(
            {"fatte_prima": fatte_prima, "chieste": chieste, "usate_prima": usate_prima,
             "solo_testo": testo_in_chat.solo_testo(chiesto, history)}, content))
        return {"reply": content, "passi": [], "fonti": [], "azioni": []}

    model = scegli_modello(chiesto)
    # In chat solo le novita' della domanda; su un PC e in Jack Code anche quelle sui PC e su Code (le regole per
    # usarli), non piu' tutte: erano 44.000 caratteri riletti a ogni giro di strumenti.
    novita = novita_per(chiesto, history, in_code=bool(luogo_pc or progetto_codice))
    prompt_sistema = (SYSTEM_PROMPT + novita + guida_jack(chiesto, history) + prompt_memoria + oggi_per_jack()
                      + situazione_per_jack())
    if luogo_pc and not vocale:
        prompt_sistema += await _prompt_pc(username, luogo_pc, chi)
    elif progetto_codice and not vocale:
        try:
            elenco_file = await asyncio.to_thread(codice.schema, username, progetto_codice)
        except codice.ErroreCodice as exc:
            elenco_file = f"(non disponibile: {exc})"
        prompt_sistema += PROMPT_CODICE + elenco_file + insieme.per_jack(codice.altri(progetto_codice, chi))
    # Jack Code e' collegato ai PC dell'utente: li conosce tutti e li comanda (pieno controllo).
    pc_utente: list[dict] = []
    if (luogo_pc or progetto_codice) and not vocale:
        pc_utente = await asyncio.to_thread(_pc_dell_utente, username)
        prompt_sistema += _prompt_pc_utente(pc_utente, modo_code)
        prompt_sistema = _prompt_per_code(prompt_sistema)
        if model == MODELLO_GENERICO and (chieste_pc or _vuole_il_pc(chiesto) or (luogo_pc and _vuole_lavoro(chiesto))) and (
                luogo_pc or any(p.get("acceso") for p in pc_utente)):
            model = MODELLO_FORTE
        if _CONTESTA.search(chiesto or "") and any(p.get("acceso") for p in pc_utente):
            # «Non hai inviato nulla, perche' dici bugie» (21/12): Jack si difendeva con «prove» a parole.
            model = MODELLO_FORTE if model == MODELLO_GENERICO else model
            prompt_sistema += _CREDIGLI_NEL_PROMPT
            contestato = False  # gia' detto, con le regole del PC
    elif not vocale and collegamento_pc.ha_accessi(username) and _vuole_il_pc(chiesto):
        # Nessun PC acceso da usare: uno fermo alla schermata di accesso di Windows si apre da qui (pc_accedi), poi
        # si lavora come sempre. Solo con un accesso da lontano collegato (lo si sa in memoria) e se il messaggio parla
        # del PC: le altre chat non leggono niente in piu'.
        pc_utente = [p for p in await asyncio.to_thread(_pc_dell_utente, username)
                     if p.get("accesso") and not p.get("acceso") and not p.get("pausa")]
        if pc_utente:
            prompt_sistema += ("\n\nPC DELL'UTENTE: " + ", ".join(p["nome"] for p in pc_utente)
                               + (" e' acceso" if len(pc_utente) == 1 else " sono accesi")
                               + " ma alla schermata di accesso di Windows. Se l'utente vuole usarlo (o entrarci), chiama "
                               "pc_accedi: lui scrive il PIN in una casella sicura (tu non lo vedi: non chiederlo mai).")
    prompt_sistema += registro_azioni + gia_provato
    if contestato and not vocale:
        # «Non l'hai mandato», «dici bugie» in qualsiasi chat (prima solo in Jack Code col PC acceso): il modello
        # grande, l'ordine di credergli e il registro di cosa ha fatto davvero.
        model = MODELLO_FORTE if model == MODELLO_GENERICO else model
        prompt_sistema += _CREDIGLI_SEMPRE
    if vocale:
        prompt_sistema += PROMPT_VOCALE
        # La scorciatoia veloce non sa niente di Jack e non ha il registro delle azioni: le domande su Jack stesso e
        # «non l'hai fatto!» vanno per la strada normale (prima a voce inventava funzioni e si difendeva a parole). Per le
        # domande cercate dall'app aspetta i risultati, se no risponderebbe a memoria; se c'e' anche un'azione servono gli strumenti.
        visto, dal_web = {}, None
        if ricerca:
            _passo(visto, _etichetta_passo("ricerca_web", {"query": cerca.testo}))
            dal_web = await ricerca
        detto = None if (contestato or _su_jack(chiesto) or (dal_web and chieste)) else await voce_veloce.rispondi(
            history, user_message, prompt_memoria + situazione_per_jack(), lambda t: _evento("testo", t),
            fuso=promemoria.fuso_da_preferenze(prefs), nota=certi, dal_web=dal_web,
            filtro=_filtro_voce(un_testo=testo_in_chat.vuole_un_testo(chiesto, history), stato={
                "chiesto": chiesto, "messages": [*history, {"role": "user", "content": user_message}], "chieste": chieste, "fatte_prima": fatte_prima,
                "usate_prima": usate_prima, "fatte_in_chat": fatte_in_chat, "ricordi": prompt_memoria + riassunto_chat, **sul_fatto}),
            riassunto=riassunto_chat)
        if detto:
            _emetti_fonti(visto, dal_web or "")
            return {"reply": detto, "passi": visto.get("passi", []), "fonti": visto.get("fonti", []), "azioni": []}
        _SOLO_VELOCE.set(True)
        if _EVENTI.get() and not _voce_filtrata():
            _EVENTI.set(_VoceFiltrata(_EVENTI.get()))

    # Le domande difficili seguono il percorso normale CON gli strumenti (a memoria si sbaglia proprio
    # dove serve precisione), piu' il metodo di ragionamento e, alla fine, il secondo parere di un altro modello.
    valutazione = ragionamento.valuta(chiesto)
    profonda = valutazione.profonda and not vocale and not _MANO.get()
    if profonda:
        prompt_sistema += ragionamento.METODO_PROFONDO
    # Quanto pensare segue la difficolta': 2 = «medio» (qualcuno aspetta), 3 e i lavori in sottofondo = «alto».
    if not vocale and (profonda or _IN_LAVORO.get()):
        _PENSIERO.set("alto" if (_IN_LAVORO.get() or valutazione.difficolta >= 3) else "medio")
        # Dove conta davvero ragiona Claude, se la chiave e' configurata e non si e' superato il tetto
        # di spesa del mese; gratis, il modello piu' grande, che prima di rispondere ci pensa davvero.
        if provider_claude.disponibile():
            model = MODELLO_CLAUDE
        elif model == MODELLO_GENERICO:
            # Anche nei lavori in sottofondo: il veloce col pensiero acceso rimugina anche un minuto
            # per passo, il forte ci mette pochi secondi e sbaglia meno.
            model = MODELLO_FORTE
    else:
        _PENSIERO.set("spento")
    _TIPO_RICHIESTA.set("difficile" if profonda or _IN_LAVORO.get() else
                        "codice" if _categoria_richiesta(chiesto) == provider_ai.CAPACITA_CODICE else
                        "scrittura" if _RE_SCRITTURA.search(chiesto or "") else "generico")
    # Ramo veloce di una chat normale (non a voce, nei lavori, su un PC o in Jack Code: li' le risposte sono azioni
    # con gli strumenti, non indovinelli). Misurato (scripts/prova_ragionamento.py): il modello veloce quasi mai si
    # accorge da solo che la domanda e' insidiosa, e risponde d'istinto sbagliando proprio li'. Su tutto cio' che
    # non e' una chiacchiera pensa un attimo prima di rispondere; i saluti restano istantanei.
    if (not vocale and not profonda and not _IN_LAVORO.get() and not luogo_pc
            and not progetto_codice and valutazione.difficolta >= 1):
        _PENSIERO.set("medio")
    # Che cosa vuole l'utente, e quindi quale AI e' la migliore per rispondergli (scelta_ai.py). `model` resta il livello:
    # serve se della scaletta non risponde nessuna, e a chi paga (sotto).
    campo, sicuro = campi.DOMANDA, 0
    if normale:
        campo, sicuro = await _capisci_campo(chiesto, history, domanda is not None, significato)
        if cerca and cerca.cambia and campo in (campi.DOMANDA, campi.CHIACCHIERA):
            campo, sicuro = campi.ATTUALITA, max(sicuro, 1)
    if normale or _IN_LAVORO.get():
        # Un conto o un consiglio con qualche numero (voto 2) resta nel suo campo e pensa un attimo; a fondo, con le AI che
        # ragionano anche mezzo minuto, solo le domande da 3, i lavori lunghi e «non l'hai fatto!».
        a_fondo = profonda and valutazione.difficolta >= 3 or contestato or _IN_LAVORO.get()
        _SCELTA.set(_Scelta(campo, a_fondo=a_fondo, modello=model,
                            pensiero_minimo=_PENSIERO.get() if profonda or _IN_LAVORO.get() else "spento",
                            evita=_DA_RIFARE.get()))
    # Il segnale «[CI PENSO]» (il modello stesso dice che la domanda e' insidiosa e si ricomincia col pensiero
    # acceso, vedi _prepara_ripensamento) e' SPENTO: _ATTENDI_SEGNALE resta falso (messo in cima) e l'istruzione
    # ragionamento.ISTRUZIONE_SEGNALE non si aggiunge. Il resto del meccanismo c'e' ancora, per riprovarlo col banco.
    if model in (MODELLO_GENERICO, MODELLO_FORTE, MODELLO_CODICE) and not vocale and _claude_veloce_per_chi_paga():
        model = MODELLO_CLAUDE_VELOCE
        if scelta := _SCELTA.get():
            scelta.modello = model  # se poi non risponde, valgono le AI del campo, non quelle da mezzo minuto
    # Sui conti e sulle decisioni un altro modello, di un'altra famiglia, risolve lo stesso problema per
    # conto suo MENTRE Jack lavora (cosi' non si aspetta di piu'): alla fine si confrontano le conclusioni.
    indipendente = None
    if (profonda and model != MODELLO_CLAUDE and not _IN_LAVORO.get()
            and ragionamento.serve_soluzione_indipendente(valutazione)):
        indipendente = asyncio.create_task(_soluzione_indipendente(user_message))

    tools_base = TOOLS
    if vocale:
        # A voce le istruzioni sono brevi: quelle complete superano i limiti dei servizi rapidi. Restano pero' quello
        # che Jack sa di se' quando la domanda e' su Jack, il piano di chi scrive e il registro delle azioni vere (prima
        # a voce si perdevano: «non l'hai fatto!» trovava Jack senza prove, e «cosa sai fare?» inventato).
        prompt_sistema = (voce_veloce.ISTRUZIONI_STRUMENTI + voce_veloce.adesso(promemoria.fuso_da_preferenze(prefs))
                          + prompt_memoria[:2500] + situazione_per_jack() + _conoscenza_a_voce(chiesto, history)
                          + registro_azioni + (_CREDIGLI_SEMPRE if contestato else "")
                          + PROMPT_VOCALE)
    if _IN_LAVORO.get() or _MANO.get() or vocale or not conv_id_corrente:
        # elimina_chat vuole il pulsante di conferma: c'e' solo nella chat scritta.
        tools_base = [t for t in tools_base if t["function"]["name"] not in (*_STRUMENTI_LAVORI, "elimina_chat", "archivia_chat")]
    if luogo_pc and not vocale:
        tools_base = [*tools_base, *TOOLS_PC, *TOOLS_SCHERMO, *TOOLS_SISTEMA]
    elif progetto_codice and not vocale:
        tools_base = [*tools_base, *TOOLS_CODICE]
        if any(p.get("acceso") or p.get("accesso") for p in pc_utente):  # anche fermo alla schermata di accesso
            tools_base = [*tools_base, *TOOLS_SCHERMO, *TOOLS_SISTEMA]
    elif pc_utente and not vocale:  # chat normale, PC alla schermata di accesso: solo per entrarci
        tools_base = [*tools_base, *(x for x in TOOLS_SISTEMA if x["function"]["name"] == "pc_accedi")]
    if not _ha_allegati(history, user_message):
        tools_base = [t for t in tools_base if t["function"]["name"] != "leggi_allegato"]
    tools = _strumenti_attivi(tools_base, prefs)
    # La squadra (piu' mani insieme): solo nelle chat normali e a chi ha un piano con piu' di una mano.
    if (conv_id_corrente and not vocale and not _IN_LAVORO.get() and not _MANO.get() and not luogo_pc
            and not progetto_codice and squadra.mani_ora() > 1):
        tools = [*tools, squadra.STRUMENTO]
    # App collegate (Impostazioni > Connettori): i loro strumenti arrivano solo a chi le ha collegate.
    app_collegate = await lettura_app if lettura_app else []
    # Vita di tutti i giorni (app/quotidiano.py).
    tools = [*tools, *quotidiano.STRUMENTI]
    # Jack Team (app/team_jack.py): solo per chi e' in un Team attivo, con i moduli che puo' usare.
    riga_team = await asyncio.to_thread(team_jack.per_jack, username) if username else ""
    if riga_team:
        tools = [*tools, *team_jack.STRUMENTI]
        prompt_sistema += riga_team
    if app_collegate:
        tools = [*tools, *connettori_strumenti.strumenti_per(username)]
        prompt_sistema += connettori.per_jack(username)
    if _MANO.get():
        # Le mani della squadra lavorano sul web e guardano soltanto (21/12/2026): le foto e i file che creavano
        # sparivano dalla risposta, i pulsanti di conferma non arrivavano all'utente e un messaggio nel Team partiva
        # senza chiederlo. Le azioni le fa Jack nella chat, con le conferme e le ricevute.
        tools = [t for t in tools if _SOLO_GUARDA.match(t["function"]["name"])
                 and t["function"]["name"] not in ("ripasso", "naviga") and not t["function"]["name"].startswith("mostra_")]
    history = compatta_storia(history)
    messages = [{"role": "system", "content": prompt_sistema + riassunto_chat}, *history,
                {"role": "user", "content": user_message + certi if certi else user_message}]
    if normale and in_chat and not formato.vuole_altra_forma(chiesto):
        # La stessa forma con qualunque AI risponda (formato.STAMPI), anche quella a pagamento.
        if stampo := formato.stampo(campo, sicuro, prefs["stile_risposte"], in_chat, formato.testo_lungo(chiesto, history),
                                    formato.coi_numeri(chiesto), formato.da_correggere(chiesto)):
            _FORMA.set((messages[-1]["content"], stampo))
    stato = {
        "messages": messages, "model": model, "tools": tools, "normale": normale,
        "nomi_attivi": {t["function"]["name"] for t in tools},
        "user_message": user_message, "username": username, "prefs": prefs,
        "conv_id": conv_id_corrente, "chi": chi,
        "quaderno": ragionamento.Quaderno(user_message), "profonda": profonda, "indipendente": indipendente,
        "conv_protetta": conv_protetta, "privata": privata,
        "vocale": vocale,
        "progetto_codice": progetto_codice,
        "luogo_pc": luogo_pc if not vocale else None,
        "modo": permessi_code.valido(modo_code), "pc_utente": pc_utente,
        "fatte_prima": fatte_prima, "chieste": chieste, "usate_prima": usate_prima, "chieste_pc": chieste_pc, "chiesto": chiesto,
        "fatte_in_chat": fatte_in_chat, "ricordi": prompt_memoria + riassunto_chat, **sul_fatto,
        # Sul PC, in Jack Code e per un'azione sul PC no: li' i testi stanno nei file e nelle app vere.
        "solo_testo": (testo_in_chat.NO if luogo_pc or progetto_codice or chieste_pc or sul_fatto.get("pagamento") in pagamenti_detti.ORDINI else
                       testo_in_chat.solo_testo(chiesto, history)),
        "media": [], "coda": [], "giri": 0,
        "max_giri": MAX_GIRI_LAVORO if _IN_LAVORO.get() else (MAX_GIRI_PC if luogo_pc else (
            MAX_GIRI_CODICE if progetto_codice else (MAX_GIRI_PROFONDO if profonda else MAX_GIRI_RICERCA))),
    }
    if voce := _voce_filtrata():
        voce.stato = stato  # il filtro della voce conta anche le azioni fatte adesso
    # Sul PC, in Jack Code e nei lavori lunghi gli strumenti servono quasi tutti, e a voce le istruzioni sono gia' corte.
    _A_DIETA.set(dieta.ACCESA and not (vocale or luogo_pc or progetto_codice or _IN_LAVORO.get() or _MANO.get()))
    if ricerca:
        await _metti_la_ricerca(stato, cerca, ricerca)

    try:
        data = await _chiama_con_riserve(messages, model, tools=tools)
        supporta_tool = True
    except AIRouterError as exc:
        # Ripiego senza strumenti SOLO se l'errore può dipendere dal function
        # calling. Per rate limit, chiave non valida, rete o errori server
        # propago il messaggio chiaro invece di sprecare un'altra richiesta.
        if not exc.puo_ripiegare_senza_tool:
            raise
        supporta_tool = False
        if prefs["ricerca_web"] and _serve_probabilmente_ricerca(chiesto) and not da_cercare.cose_sue(chiesto):
            _passo(stato, _STATO_STRUMENTI["ricerca_web"])
            # Si cerca la domanda, non il testo dell'allegato (che non deve finire a un motore di ricerca).
            risultati = await asyncio.to_thread(search.web_search, chiesto)  # mai il server fermo per tutti
            _emetti_fonti(stato, risultati)
            messages.insert(1, {"role": "system", "content": f"Risultati di una ricerca web:\n{risultati}"})
        data = await _chiama_con_riserve(messages, model, tools=None)

    msg = data["choices"][0]["message"]
    if not msg.get("tool_calls") and _ATTENDI_SEGNALE.get() and ragionamento.e_segnale(msg.get("content")):
        _prepara_ripensamento(stato)
        data = await _chiama_con_riserve(messages, stato["model"], tools=tools if supporta_tool else None)
        msg = data["choices"][0]["message"]
    nota_prima = non_sa = ""
    if (puo_cercare and normale and supporta_tool and not msg.get("tool_calls") and not stato.get("letto_web") and not ricerca
            and da_cercare.rinuncia(msg.get("content")) and da_cercare.domanda_da_cercare(chiesto, history)):
        # «Non ho informazioni», «guarda sul sito ufficiale», senza aver cercato: si cerca e si risponde di nuovo.
        cerca = da_cercare.ricerca_di_riserva(chiesto, history, adesso_da_lui)
        if not cerca:
            non_sa = _SENZA_CERCARE  # da sola la domanda non basta per cercare («e quanto costa?»): ci pensa l'AI
        else:
            _evento("reset")
            if await _metti_la_ricerca(stato, cerca, _parti_a_cercare(cerca, prefs)):
                data = await _chiama_con_riserve(messages, stato["model"], tools=tools)
                msg = data["choices"][0]["message"]
            elif msg.get("content"):
                _evento("testo", msg["content"])  # nemmeno il web risponde: vale la risposta di prima
    if supporta_tool and not msg.get("tool_calls"):
        passo = _chiamata_rotta(stato, msg) or _annuncia_e_si_ferma(stato, msg.get("content")) or _mandato_a_parole(stato, msg.get("content"))
        nota_prima = (_NON_L_HAI_FATTO if _fatto_a_parole(stato, msg.get("content")) else
                      _NON_L_HAI_LETTO if _file_a_memoria(stato, msg.get("content")) else
                      _senza_guardare(stato, msg.get("content")) or
                      passo or _solo_a_parole(stato, msg.get("content")) or _azione_inventata(stato, msg.get("content"))
                      or _comando_ignorato(stato, msg.get("content")) or non_sa)
    spinte = 0
    while nota_prima and spinte < 2:
        # Dice di aver letto o fatto qualcosa senza aver usato uno strumento, o promette di farlo e si ferma: si
        # riprova col modello grande (una seconda volta solo se promette ancora). La frase a vuoto sparisce dallo
        # schermo: prima restava, e sotto arrivava la risposta nuova.
        spinte += 1
        _cervello_grande(stato)
        _evento("reset")
        if msg.get("content"):
            messages.append({"role": "assistant", "content": msg["content"]})
        messages.append({"role": "user", "content": nota_prima})
        data = await _chiama_con_riserve(messages, stato["model"], tools=tools)
        msg = data["choices"][0]["message"]
        nota_prima = "" if msg.get("tool_calls") else (_senza_guardare(stato, msg.get("content"), di_nuovo=True)
                                                       or _solo_a_parole(stato, msg.get("content"), di_nuovo=True)
                                                       or _azione_inventata(stato, msg.get("content"), di_nuovo=True)
                                                       or _comando_ignorato(stato, msg.get("content"), di_nuovo=True))
    # Dice ancora di aver fatto un'azione che non c'e': il resto della risposta puo' essere giusto (la mail riscritta, la
    # ricetta), quindi _finale toglie solo quelle frasi. Prima spariva tutto, e restava «Non l'ho fatto» (22/12/2026).
    if nota_prima and not msg.get("tool_calls") and nota_prima not in (_ANCORA_A_VUOTO, _ANCORA_PROMESSA_DOPO, _ANCORA_UN_SI):
        # Due spinte e promette ancora («Lo faccio subito.» tre volte, 21/12): la promessa non resta come risposta.
        _evento("reset")
        msg = {"role": "assistant", "content": _NON_HO_GUARDATO if nota_prima == _GUARDA_ADESSO_ANCORA else _NON_FATTO}
    if supporta_tool and msg.get("tool_calls"):
        _commento(stato, msg)
        messages.append(msg)
        stato["coda"] = list(msg["tool_calls"])
        return await _prosegui(stato)
    return await _finale(stato, msg)


# Il passo che l'utente vede quando una domanda che sembrava facile si rivela insidiosa.
PASSO_RIPENSA = "Ci penso meglio…"


def _prepara_ripensamento(stato: dict) -> None:
    """Il ramo veloce ha risposto «[CI PENSO]»: la domanda e' piu' insidiosa di come sembrava. Si passa
    al metodo delle domande difficili (pensiero acceso, modello forte o Claude, soluzione indipendente e
    secondo parere), senza buttare via niente di quello che Jack ha gia' fatto con gli strumenti."""
    _ATTENDI_SEGNALE.set(False)
    _passo(stato, PASSO_RIPENSA)
    sistema = stato["messages"][0]
    sistema["content"] = sistema["content"].replace(ragionamento.ISTRUZIONE_SEGNALE, "") + ragionamento.METODO_PROFONDO
    stato["profonda"] = True
    stato["ripensata"] = True  # per il revisore: la domanda e' insidiosa, la risposta d'istinto e' sospetta
    stato["max_giri"] = max(stato["max_giri"], stato["giri"] + MAX_GIRI_PROFONDO)
    _PENSIERO.set("medio")
    if provider_claude.disponibile():
        stato["model"] = MODELLO_CLAUDE
        return
    if stato["model"] == MODELLO_GENERICO:
        stato["model"] = MODELLO_FORTE
    if stato.get("indipendente") is None:
        # Indovinelli e trabocchetti sono proprio dove una seconda soluzione, fatta per conto suo, salva.
        stato["indipendente"] = asyncio.create_task(_soluzione_indipendente(stato["user_message"]))


# Senza strumenti che agiscono, i giri servono per la ricerca web (cerca, apri un paio di
# pagine per leggerle davvero, magari ricerca di nuovo): bastano pochi giri.
MAX_GIRI_RICERCA = 5
# Una parte di un lavoro in sottofondo: nessuno aspetta, puo' cercare e leggere molte fonti.
MAX_GIRI_LAVORO = 25
# Una domanda difficile: spazio per verificare con piu' ricerche/calcoli e per rimediare a un errore.
MAX_GIRI_PROFONDO = 10
# Dopo due passi falliti di fila si passa a un modello piu' grande (piu' lento, ma ragiona meglio).
MODELLO_FORTE = MODELLI_ALTERNATIVI[0]
# A piccoli passi (21/12/2026): una richiesta con tante azioni («manda queste 6 mail», «metti in calendario tutte le
# partite») non sta in 5 giri. Prima al quinto Jack doveva rispondere senza strumenti e spesso scriveva «fatto tutto»
# a meta'. Ora, finche' nel giro appena fatto un'azione e' riuscita davvero, si aggiungono altri giri (3 per volta,
# fino a MAX_GIRI_AZIONI): ogni giro e' un passo piccolo e controllato. Quando i giri finiscono lo stesso, Jack deve
# dire cosa ha fatto e cosa manca (NOTA_GIRI_FINITI), e chiedere se continuare: le ricevute sotto la risposta e il
# registro delle azioni gli dicono, al messaggio dopo, da dove riprendere.
MAX_GIRI_AZIONI = 15
GIRI_IN_PIU = 3
NOTA_GIRI_FINITI = (
    "(Controllo automatico di Jack, non dell'utente) Hai usato tutti i passaggi a disposizione per questa risposta: "
    "adesso rispondi senza strumenti. Di' con precisione cosa hai fatto davvero (solo quello che gli strumenti hanno "
    "fatto, sono nei risultati qui sopra) e cosa NON hai ancora fatto, poi chiedi all'utente se vuole che continui. "
    "Non dire che hai finito tutto se non e' vero.")


def _azioni_riuscite(stato: dict) -> int:
    """Quante azioni (strumenti che cambiano qualcosa, non solo guardano) sono riuscite davvero finora."""
    return sum(1 for nome, ok in _strumenti_del_quaderno(stato) if ok and not _SOLO_GUARDA.match(nome))
_STRUMENTI_LAVORI = ("avvia_lavoro_in_sottofondo", "lavori_in_sottofondo", "ferma_lavoro_in_sottofondo")
# Nei lavori lunghi i risultati vecchi si accorciano: i modelli gratuiti hanno memoria limitata.
RISULTATI_INTERI = 8
RISULTATO_ACCORCIATO = 700


# Oltre questa grandezza (caratteri) nessuna riserva regge la richiesta: i risultati lunghi si accorciano per loro.
_TROPPO_PER_RISERVE = 200_000
_ACCORCIATO_PER_RISERVE = ("\n[… risultato lungo accorciato per questo modello, che regge meno testo: se ti serve il "
                           "resto, rileggilo a pezzi (per un allegato: leggi_allegato una parte per volta).]")


def _accorcia_per_riserve(messages: list[dict]) -> list[dict]:
    """Una copia dei messaggi con ogni risultato di strumento lungo ridotto a una parte (25.000 caratteri)."""
    pezzo = allegati.PARTE
    return [{**m, "content": m["content"][:pezzo] + _ACCORCIATO_PER_RISERVE}
            if m.get("role") == "tool" and isinstance(m.get("content"), str) and len(m["content"]) > pezzo else m
            for m in messages]


# RICHIESTE LEGGERE PER LE RISERVE (21/12/2026). Una richiesta di Jack pesa circa 13.000 token (37 strumenti con le
# loro spiegazioni, 18.000 caratteri di istruzioni): OpenRouter e NVIDIA la reggono, ma Groq gratuito la rifiuta come
# troppo grande (413, tetto di token al minuto) e Cloudflare se la mangia in poche decine di risposte. Cosi', quando
# OpenRouter finiva le risposte del giorno, non rispondeva piu' nessuno. A queste riserve ora va una richiesta su
# misura: solo gli strumenti che servono a questa domanda (e quelli gia' usati in questa richiesta), le istruzioni
# senza le parti che qui non servono e gli ultimi messaggi della chat. Le regole su chi e' Jack e sul non mentire
# restano sempre intere.
_RISERVE_LEGGERE = ("groq", "cloudflare", "gemini")
STRUMENTI_PER_RISERVE = 8
_MESSAGGI_PER_RISERVE = 16
_ISTRUZIONI_MAX_RISERVE = 20_000  # caratteri, circa 5.500 token
_PARAGRAFI_ACCESSORI = re.compile(r"^(COSA SAI FARE\b|Impostazioni \(ingranaggio|L'app: se la chiudono)")
# Mai tolti quando si accorciano le istruzioni per le riserve. «REGOLA N» e non «REGOLA N.1»: il titolo letto da
# _RE_TITOLO_NOVITA si ferma al primo punto, e con «N.1» la regola di non mentire non era protetta (21/12/2026). Il
# registro delle azioni e le «ATTENZIONE» (l'utente dice che Jack non l'ha fatto) sono le prove di cosa e' successo:
# prima andavano via per primi, proprio quando servivano.
_TITOLI_DA_TENERE = ("REGOLA N", "IDENTITA'", "COME RAGIONI", "RAGIONAMENTO", "MEMORIA AUTOMATICA",
                     "REGISTRO DELLE TUE AZIONI", "ATTENZIONE", "CHI TI SCRIVE", "COSA SAI DI TE", "I PC DELL'UTENTE",
                     "FINANZA")  # nelle chat normali la dieta l'ha gia' tolta se non si parla di soldi
_NOTA_POCHI_STRUMENTI = (
    "\n\nIN QUESTO MOMENTO hai solo alcuni dei tuoi strumenti: quelli che sembrano servire a questa richiesta. Se ti "
    "serve uno strumento che non vedi, di' che adesso non riesci a farlo e di riprovare tra poco: non fingere mai di "
    "averlo fatto.")
# Con «altri_strumenti» gli altri si possono chiedere: la nota di sopra diceva il contrario (22/12/2026).
_NOTA_ALTRI_STRUMENTI = (
    "\n\nIN QUESTO MOMENTO vedi solo alcuni dei tuoi strumenti: quelli che sembrano servire a questa richiesta. Se te ne "
    f"serve un altro chiedilo con «{dieta.ALTRI}», coi nomi del suo elenco, e poi usalo: non fingere mai di averlo fatto.")
_RE_PAROLA_STRUMENTO = re.compile(r"[a-zà-ÿ0-9]{3,}")
_PAROLE_CORTE_VUOTE = {
    "che", "per", "una", "uno", "del", "dei", "della", "delle", "con", "non", "come", "anche", "alla", "alle", "sul",
    "sulla", "nel", "nella", "gli", "lei", "lui", "suo", "sua", "mio", "mia", "tuo", "tua", "poi", "fai", "fare", "puo",
    "piu", "piu'", "ora", "the", "and", "and", "you", "dal", "dalla", "tra", "fra", "ogni", "solo", "quando", "questo",
    "questa", "quello", "quella", "usa", "usalo", "utente", "jack", "mai", "sempre", "cosa", "chi", "dove",
}


def _radici_brevi(testo: str) -> set[str]:
    """Le radici (5 lettere) delle parole da 3 lettere in su: «mail», «foto», «chat» contano anche se corte."""
    return {p[:5] for p in _RE_PAROLA_STRUMENTO.findall((testo or "").lower())
            if p not in _PAROLE_CORTE_VUOTE and p not in _PAROLE_VUOTE}


def _testo_utente(messages: list[dict], quanti: int = 2) -> str:
    testi = []
    for m in messages:
        if m.get("role") != "user":
            continue
        c = m.get("content")
        if isinstance(c, list):  # messaggi con foto: le parti di testo
            c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
        if isinstance(c, str):
            testi.append(c[:1500])
    return " ".join(testi[-quanti:])


# Le richieste piu' comuni e i loro strumenti: piu' sicuro delle sole parole («foto» non c'e' nella spiegazione di
# genera_immagine, scritta in inglese per i prompt; «quanto fa il 22% di 1450» non ha parole in comune con calcola).
_INTENTI_STRUMENTI = [(re.compile(r, re.I), nomi) for r, nomi in (
    (r"\bfoto|immagin|disegn|dipint|ritratt|illustra|\blogo\b|sfondo|wallpaper", ("genera_immagine", "modifica_immagine")),
    (r"\d\s*[-+*/x×:^]\s*\d|\d\s*%|\bquanto fa\b|calcol|percentual|radice quadrata|\bmedia\b|\binteress",
     ("calcola",)),
    (r"\bmeteo\b|che tempo fa|\bpiov|\bnevic|temperatur|previsioni", ("meteo",)),
    (r"\bricordami|promemori|\bsveglia|\bavvisami|\bavvertimi|\b(fra|tra) \d+ (minuti|ore)",
     ("crea_promemoria", "elenca_promemoria", "elimina_promemoria")),
    (r"\bcerca|notizi|\bultim[ie]\b|\boggi\b|attual|chi ha vinto|risultat|quando esce|classifica",
     ("ricerca_web", "leggi_pagina_web")),
    (r"https?://|www\.", ("leggi_pagina_web",)),
    (r"che or[ae] (e|è|sono)|che giorno|che data", ("data_ora",)),
    (r"\bprezz|\bazion[ei]\b|\bborsa\b|bitcoin|cripto|\bcambio\b|\betf\b|quotazion", ("prezzo_finanziario",)),
    (r"\bricorda(ti)? che\b|\bsalva(ti)? che\b|\bdimentica|cosa sai di me|cosa ricordi|\bmemoria\b",
     ("ricorda_informazione", "elenca_informazioni_salvate", "dimentica_informazione")),
    (r"\b(cancell|elimin|togli|svuot)\w*\b.{0,40}\b(chat|sessioni)\b", ("elimina_chat",)),
    (r"\b(chiud|archivi)\w*\b.{0,40}\b(chat|sessioni|conversazioni)\b", ("archivia_chat",)),
    (r"presentazion|\bslide|powerpoint", ("crea_presentazione",)),
    (r"\bword\b|\bexcel\b|\bpdf\b|\bfile\b|\bdocumento\b|foglio di calcolo", ("crea_file",)),
    (r"\bapp\b|\bsito\b|pagina web|\bgioco\b", ("pubblica_app",)),
    (r"interrogami|ripass|\bschede\b|flashcard", ("ripasso", "crea_schede", "esito_scheda", "programma_ripasso")),
    (r"\bdiario\b", ("scrivi_diario", "leggi_diario")),
    (r"ne abbiamo parlato|ti avevo detto|l'altra volta|chat precedent|conversazioni passate",
     ("cerca_nelle_conversazioni_passate",)),
    # Sul PC (Jack Code): senza, una riserva riceveva otto strumenti a somiglianza di parole e per «chiudi whatsapp» non
    # aveva niente con cui chiudere (22/12/2026). Contano solo se tra gli strumenti di questa risposta ci sono.
    (r"\bchiud|\btermina", ("pc_chiudi", "pc_finestre")),
    (r"\bapr[ia]|\bavvi[ao]|\blanci[ao]|\bvai su\b", ("pc_apri", "pc_elementi", "pc_clicca_elemento")),
    (r"whatsapp|messagg|\brispo|\bscriv\w* a\b|\bscrivi(?:gli|le)|\bdi(?:gli|lle)\b|\bmand\w+ a\b|\bmanda(?:gli|le)",
     ("pc_messaggio", "pc_apri", "pc_elementi", "pc_leggi_schermo")),
    (r"sottofondo|senza (?:il |usare il |toccare il )?mouse|senza disturb|mentre (?:lavoro|uso|sto)", ("pc_finestra_leggi", "pc_finestra_usa")),
    (r"\bvolume\b|luminosit|\bmuto\b|\baudio\b|batteria|\bblocca\b", ("pc_impostazioni",)),
    (r"\bclicc|\bprem[ie]|\bschermo\b|finestr|\bschermata", ("pc_elementi", "pc_clicca_elemento", "pc_scrivi_testo",
                                                            "pc_premi_tasti", "pc_foto_schermo", "pc_leggi_schermo")),
)]
# Quanto deve somigliare la spiegazione di uno strumento alle parole dell'utente per mandarlo (una parola che c'e' in
# due strumenti soli vale 0,5): sotto, sono parole comuni («domani», «tutte») e lo strumento non serve.
_SOMIGLIANZA_MINIMA = 0.5


def _strumenti_per_riserve(messages: list[dict], tools: list[dict] | None,
                           quanti: int = STRUMENTI_PER_RISERVE) -> list[dict] | None:
    """Gli strumenti che servono a questa domanda: quelli gia' usati in questa richiesta o chiesti con «altri_strumenti»,
    quelli delle richieste comuni (_INTENTI_STRUMENTI), poi i piu' vicini alle parole dell'utente (le parole rare contano
    di piu': «mail» pesa piu' di «tutte»). Cercare sul web c'e' sempre. Nello stesso ordine di prima. Una chiacchiera non
    ne riceve nessuno."""
    if not tools or len(tools) <= quanti:
        return tools
    # Quelli chiesti contano: Jack rispondeva «adesso li hai» e qui si toglievano di nuovo. L'AI li richiedeva fino all'ultimo
    # giro e poi, senza niente in mano, scriveva la chiamata al posto della risposta (22/12/2026).
    usati = dieta.gia_in_uso(messages)
    if "ricerca_web" in usati:
        usati.add("leggi_pagina_web")
    elif not dieta.e_un_saluto(messages):
        usati.add("ricerca_web")
    domanda = _testo_utente(messages)
    usati |= {n for r, nomi in _INTENTI_STRUMENTI if r.search(domanda) for n in nomi}
    ci_sono = {t["function"]["name"] for t in tools}
    usati |= dieta.per_la_domanda(domanda, ci_sono) | ({dieta.ALTRI} & ci_sono)
    cercate = _radici_brevi(domanda)
    radici = [_radici_brevi(t["function"]["name"].replace("_", " ") + " " + (t["function"].get("description") or ""))
              for t in tools]
    quante: dict[str, int] = {}
    for rs in radici:
        for r in rs:
            quante[r] = quante.get(r, 0) + 1
    punti = [(sum(1 / quante[r] for r in rs & cercate), i) for i, rs in enumerate(radici)]
    scelti = {i for i, t in enumerate(tools) if t["function"]["name"] in usati}
    for p, i in sorted(punti, key=lambda x: (-x[0], x[1])):
        if len(scelti) >= quanti or p < _SOMIGLIANZA_MINIMA:
            break
        scelti.add(i)
    tolti = [t["function"]["name"] for i, t in enumerate(tools) if i not in scelti]
    return [dieta.con_anche(t, tolti) if t["function"]["name"] == dieta.ALTRI else t for i, t in enumerate(tools) if i in scelti] or None


def _istruzioni_per_riserve(testo: str, tenuti: set[str], tutti: set[str], domanda: str) -> str:
    """Le istruzioni senza le parti che qui non servono: la guida su cosa sa fare Jack e sulle impostazioni (solo se
    la domanda e' su Jack), e i paragrafi delle funzioni i cui strumenti questa volta non ci sono."""
    su_jack = bool(_RE_DOMANDA_SU_JACK.search(domanda) or _RE_PIANI_E_APP.search(domanda))
    via = tutti - tenuti
    tenuti_par = []
    for par in testo.split("\n\n"):
        pulito = par.strip()
        titolo = _RE_TITOLO_NOVITA.match(pulito)
        if not su_jack and _PARAGRAFI_ACCESSORI.match(pulito):
            continue
        if (titolo and not any(t in titolo.group(1) for t in _TITOLI_DA_TENERE) and len(pulito) <= 3000
                and not (su_jack and titolo.group(1).startswith("COSA SAI FARE"))):
            nomi = set(re.findall(r"\b[a-z]+(?:_[a-z0-9]+)+\b", pulito))
            if nomi & via and not nomi & tenuti:
                continue
        tenuti_par.append(par)
    # Le domande su Jack si portano dietro tutte le novita' (fino a 45.000 caratteri): alle riserve le prime che
    # stanno nel tetto, sempre con la guida «COSA SAI FARE» e le regole senza titolo.
    while sum(len(x) + 2 for x in tenuti_par) > _ISTRUZIONI_MAX_RISERVE:
        via_ora = next((i for i in range(len(tenuti_par) - 1, -1, -1)
                        if (t := _RE_TITOLO_NOVITA.match(tenuti_par[i].strip()))
                        and not any(x in t.group(1) for x in (*_TITOLI_DA_TENERE, "COSA SAI FARE"))), None)
        if via_ora is None:
            break
        del tenuti_par[via_ora]
    if sum(len(x) + 2 for x in tenuti_par) > _ISTRUZIONI_MAX_RISERVE:
        # Ancora troppo (le regole protette sono cresciute, 21/12/2026): via i doppioni (la memoria automatica e'
        # scritta due volte) e la guida alle impostazioni, mai le regole ne' «COSA SAI FARE».
        visti, restano = set(), []
        for par in tenuti_par:
            pulito = par.strip()
            titolo = _RE_TITOLO_NOVITA.match(pulito)
            if (titolo and titolo.group(1) in visti) or (_PARAGRAFI_ACCESSORI.match(pulito)
                                                          and not pulito.startswith("COSA SAI FARE")):
                continue
            if titolo:
                visti.add(titolo.group(1))
            restano.append(par)
        tenuti_par = restano
    return "\n\n".join(tenuti_par)


def richiesta_per_riserve(messages: list[dict], tools: list[dict] | None) -> tuple[list[dict], list[dict] | None]:
    """La stessa richiesta, alleggerita per le riserve piccole (vedi sopra). I messaggi veri non si toccano."""
    di_lui = _senza_la_forma(messages)
    scelti = _strumenti_per_riserve(di_lui, tools)
    sistema = messages[0] if messages and messages[0].get("role") == "system" else None
    resto = messages[1:] if sistema else list(messages)
    if len(resto) > _MESSAGGI_PER_RISERVE:
        inizio = len(resto) - _MESSAGGI_PER_RISERVE
        # Mai cominciare da un risultato di strumento: senza la chiamata che l'ha chiesto il servizio rifiuta tutto.
        while inizio > 0 and resto[inizio].get("role") == "tool":
            inizio -= 1
        resto = resto[inizio:]
    if sistema and isinstance(sistema.get("content"), str):
        tenuti = {t["function"]["name"] for t in scelti or []}
        tutti = {t["function"]["name"] for t in tools or []}
        testo = _istruzioni_per_riserve(sistema["content"], tenuti, tutti, _testo_utente(di_lui, 1))
        if tools and len(scelti or []) < len(tools):
            testo += _NOTA_ALTRI_STRUMENTI if dieta.ALTRI in tenuti else _NOTA_POCHI_STRUMENTI
        sistema = {**sistema, "content": testo}
    return ([sistema] if sistema else []) + resto, scelti


def _alleggerisci(messages: list[dict]) -> None:
    risultati = [m for m in messages if m.get("role") == "tool"]
    for m in risultati[:-RISULTATI_INTERI]:
        testo = m.get("content") or ""
        if len(testo) > RISULTATO_ACCORCIATO:
            m["content"] = testo[:RISULTATO_ACCORCIATO] + "\n[… risultato vecchio accorciato: se ti serve, rileggilo]"


def _json_argomenti(call: dict) -> dict:
    try:
        a = call["function"].get("arguments")
        a = a if isinstance(a, dict) else json.loads(a)  # qualche servizio li da' gia' letti
        return a if isinstance(a, dict) else {}
    except (json.JSONDecodeError, TypeError, KeyError, AttributeError):
        return {}


ARGOMENTI_NON_LEGGIBILI = "Errore: argomenti non leggibili: richiama lo strumento con gli argomenti completi."


def _argomenti_leggibili(call: dict) -> bool:
    """Gli argomenti sono un JSON intero (o mancano: uno strumento senza argomenti)? Se no lo strumento non parte:
    prima diventavano {} e partiva senza dati."""
    try:
        a = call["function"].get("arguments")
    except (KeyError, TypeError, AttributeError):
        return False
    if a is None or isinstance(a, dict) or (isinstance(a, str) and not a.strip()):
        return True
    try:
        return isinstance(json.loads(a), dict)
    except (ValueError, TypeError):
        return False


def _commento(stato: dict, msg: dict) -> None:
    testo = " ".join((msg.get("content") or "").split())
    if testo and not ragionamento.e_segnale(testo):
        _passo(stato, testo if len(testo) <= 220 else testo[:219] + "…")
        stato["pensiero_schermo"] = testo[:160]  # sul PC, nel pannello dei passaggi, col prossimo gesto


def _aggiorna_quaderno(stato: dict, problemi: list[str]) -> None:
    """Prima di ogni nuovo passo: il riassunto del lavoro (al posto di quello vecchio) e, se
    qualcosa e' andato storto, come ragionarci. Dopo due fallimenti di fila, un modello piu' forte."""
    quaderno = stato.get("quaderno")
    if not quaderno or stato.get("vocale"):
        return
    messages = stato["messages"]
    vecchia = stato.pop("nota_quaderno", None)
    if vecchia is not None:
        for i in range(len(messages) - 1, -1, -1):
            if messages[i] is vecchia:
                del messages[i]
                break
    if not problemi and not quaderno.serve_promemoria():
        return
    testo = quaderno.riassunto()
    if problemi:
        testo = ragionamento.GUIDA_PROBLEMA.format(cosa="; ".join(problemi[-3:])) + "\n\n" + testo
        _passo(stato, "Qualcosa non è andato: cerco un'altra strada")
    nota = {"role": "user", "content": testo}
    messages.append(nota)
    stato["nota_quaderno"] = nota
    gia_forte = stato["model"] == MODELLO_FORTE and _PENSIERO.get() != "spento" and not provider_claude.disponibile()
    if (quaderno.errori_di_fila >= 2 and not quaderno.rinforzato and not gia_forte
            and stato["model"] not in (MODELLO_VISIONE, MODELLO_CLAUDE)):
        if provider_claude.disponibile():
            quaderno.rinforzato = True
            stato["model"] = MODELLO_CLAUDE
            _passo(stato, "Il problema è ostico: ci ragiono più a fondo")
        else:
            quaderno.rinforzato = True
            stato["model"] = MODELLO_FORTE
            if _PENSIERO.get() == "spento":
                _PENSIERO.set("medio")
            _passo(stato, "Il problema è ostico: passo a un modello più forte, che ci pensa su")


async def _testo_senza_diretta(messages: list[dict]) -> str:
    """Una chiamata «di servizio» (es. il revisore): il suo testo non deve comparire in chat.
    Prima un modello diverso da quello che ha scritto la bozza (Groq, veloce), cosi' e' un
    secondo parere vero; se non c'e', il modello forte. Non il veloce: col pensiero acceso
    rimugina anche un minuto (misurato: 56 s contro gli 8 di quello forte, per dire «OK»)."""
    segno = _EVENTI.set(None)
    try:
        groq = next((p for p in _servizi_di_riserva() if p.id == "groq"), None)
        scelto = "openai/gpt-oss-120b"
        if groq and _RIPOSA.get(("groq", scelto), 0) < time.monotonic():
            try:
                return provider_ai.testo_risposta(await provider_ai.chiama(
                    groq, messages, scelto, None, timeout=25, extra={"reasoning_effort": "medium"}))
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    _RIPOSA[("groq", scelto)] = time.monotonic() + RIPOSO_MODELLO
            except Exception:  # noqa: BLE001 - si ripiega sul modello di sempre
                pass
        # Di servizio (_chiama_muta): se i gratuiti sono fermi non si ripiega sul modello a pagamento.
        return provider_ai.testo_risposta(await _chiama_muta(messages, MODELLO_FORTE, None))
    finally:
        _EVENTI.reset(segno)


async def _soluzione_indipendente(domanda: str) -> str:
    """La stessa domanda risolta da un modello di un'altra famiglia (gpt-oss su Groq, veloce), che pensa
    a fondo e non vede il lavoro di Jack. Stringa vuota se non c'e' o non risponde."""
    groq = next((p for p in _servizi_di_riserva() if p.id == "groq"), None)
    scelto = "openai/gpt-oss-120b"
    if not groq or _RIPOSA.get(("groq", scelto), 0) > time.monotonic():
        return ""
    try:
        risposta = await provider_ai.chiama(
            groq, [{"role": "system", "content": ragionamento.PROMPT_INDIPENDENTE}, {"role": "user", "content": domanda[:6000]}],
            scelto, None, timeout=45, extra={"reasoning_effort": "high"})
        return provider_ai.testo_risposta(risposta).strip()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            _RIPOSA[("groq", scelto)] = time.monotonic() + RIPOSO_MODELLO
    except Exception:  # noqa: BLE001 - e' solo un controllo in piu'
        pass
    return ""


async def _prendi_indipendente(stato: dict) -> str:
    compito = stato.get("indipendente")
    if compito is None:
        return ""
    try:
        return await asyncio.wait_for(asyncio.shield(compito), 20) if not compito.done() else compito.result()
    except Exception:  # noqa: BLE001 - in ritardo o fallita: si va avanti senza
        compito.cancel()
        return ""


TEMPO_SECONDO_PARERE = 30


async def _secondo_parere(stato: dict, content: str) -> str:
    if (not stato.get("profonda") or stato.get("vocale") or _IN_LAVORO.get()
            or not content or stato.get("model") == MODELLO_CLAUDE
            or content.rstrip().endswith((provider_ai.AVVISO_TAGLIATA, provider_ai.AVVISO_PASSO_TAGLIATO))):
        # Claude ricontrolla gia' da se' mentre ragiona: un revisore piu' debole non aggiunge niente. Una risposta
        # tagliata per lunghezza non si ricontrolla: il revisore la giudicherebbe a meta'.
        if stato.get("indipendente"):
            stato["indipendente"].cancel()
        return content
    _passo(stato, "Ricontrollo la risposta")
    dati = "\n---\n".join((m.get("content") or "")[:1500] for m in stato["messages"]
                           if m.get("role") == "tool")[-6000:]
    indipendente = await _prendi_indipendente(stato)
    if indipendente:
        _passo(stato, "Confronto con la soluzione di un altro modello")
    try:
        # Al massimo mezzo minuto: un controllo in piu' non deve raddoppiare l'attesa (prima fino a ~50 s e oltre,
        # quando il revisore veloce era pieno e si ripiegava su un modello lento). In ritardo: si risponde lo stesso.
        corretta = await asyncio.wait_for(ragionamento.secondo_parere(
            stato["user_message"], content, dati, _testo_senza_diretta, indipendente=indipendente,
            insidiosa=bool(stato.get("ripensata"))), TEMPO_SECONDO_PARERE)
    except asyncio.TimeoutError:
        print(f"[ai] secondo parere oltre {TEMPO_SECONDO_PARERE}s: rispondo senza", file=sys.stderr)
        corretta = ""
    except AIRouterError as exc:  # nessun revisore disponibile: la risposta va bene cosi'
        print(f"[ai] secondo parere non fatto: {exc}", file=sys.stderr)
        corretta = ""
    if not corretta:
        return content
    _passo(stato, "Ho corretto un errore prima di risponderti")
    _evento("reset")
    _evento("testo", corretta)
    return corretta


def _mano_libera(call: dict) -> str:
    """La mano di una chiamata al browser di Jack che puo' lavorare insieme alle altre ('' se no: gli invii, che
    chiedono conferma all'utente, vanno uno alla volta)."""
    nome = call["function"]["name"]
    if nome not in _NOMI_BROWSER or not _argomenti_leggibili(call):
        return ""
    a = _json_argomenti(call)
    if a.get("manda_a") or (nome == "pc_browser_clicca" and _PULSANTE_INVIO.search(_TIPO_ELEMENTO.sub("", str(a.get("nome") or "")))):
        return ""
    return f"{a.get('pc') or ''}#{a.get('mano') or 1}"


def _mani_insieme(stato: dict, call: dict) -> list[dict]:
    """Piu' chiamate di fila al browser di Jack, ognuna con una mano diversa: lavorano insieme (le finestre sono
    separate e non usano il mouse vero). Ritorna il gruppo (con la prima) se sono almeno due, altrimenti []."""
    prima = _mano_libera(call)
    if not prima:
        return []
    gruppo, mani = [call], {prima}
    while stato["coda"] and len(gruppo) < 20:
        mano_dopo = _mano_libera(stato["coda"][0])
        if not mano_dopo or mano_dopo in mani:
            break
        mani.add(mano_dopo)
        gruppo.append(stato["coda"].pop(0))
    if len(gruppo) == 1:
        return []
    return gruppo


async def _esegui_mani(stato: dict, gruppo: list[dict]) -> None:
    """Le mani del browser insieme. I risultati tornano nei messaggi nell'ordine delle chiamate."""
    messages = stato["messages"]
    if not stato.get("schermo_ok"):
        await _esegui_chiamata(stato, gruppo[0])  # il permesso di usare lo schermo si chiede una volta sola
        gruppo = gruppo[1:]
    gia = len(messages)
    esiti = await asyncio.gather(*(_esegui_chiamata(stato, c) for c in gruppo), return_exceptions=True)
    for c, esito in zip(gruppo, esiti):
        if isinstance(esito, asyncio.CancelledError):
            raise esito
        if isinstance(esito, AIRouterError):
            raise esito
        if isinstance(esito, Exception) and not any(m.get("tool_call_id") == c["id"] for m in messages[gia:]):
            messages.append({"role": "tool", "tool_call_id": c["id"],
                             "content": f"Errore: lo strumento non e' riuscito ({type(esito).__name__}): riprova."})
    ordine = {c["id"]: i for i, c in enumerate(gruppo)}
    messages[gia:] = sorted(messages[gia:], key=lambda m: ordine.get(m.get("tool_call_id"), len(ordine)))
    quaderno = stato.get("quaderno")
    if quaderno:
        for c in gruppo:
            esito = next((m.get("content") or "" for m in messages[gia:] if m.get("tool_call_id") == c["id"]), "")
            quaderno.registra(c["function"]["name"], _json_argomenti(c), esito, "")


async def _prosegui(stato: dict) -> dict:
    """Esegue le chiamate in coda e richiama il modello piu' volte finche' serve (cerca ->
    leggi una pagina -> magari cerca ancora -> rispondi), fino a stato["max_giri"]."""
    messages = stato["messages"]
    while True:
        problemi: list[str] = []
        azioni_prima_del_giro = _azioni_riuscite(stato)
        while stato["coda"]:
            call = stato["coda"].pop(0)
            quaderno = stato.get("quaderno")
            gruppo = _mani_insieme(stato, call)
            if gruppo:
                await _esegui_mani(stato, gruppo)
                continue
            argomenti = _json_argomenti(call)
            nome = call["function"]["name"]
            if quaderno and quaderno.gia_fallito(nome, argomenti):
                # Lo stesso identico tentativo gia' fallito: non si rifa', si chiede un'altra strada.
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": ragionamento.NON_RIPETERE})
                quaderno.errori_di_fila += 1
                problemi.append(f"stava per ripetere {nome} identico a un tentativo gia' fallito")
                continue
            gia = len(messages)
            try:
                await _esegui_chiamata(stato, call)
            except (AIRouterError, asyncio.CancelledError):
                raise
            except Exception as exc:  # noqa: BLE001 - argomenti strani del modello o link rotto: si dice a Jack, la risposta resta
                print(f"[strumenti] {nome} e' caduto: {type(exc).__name__}: {exc}")
                if not any(m.get("role") == "tool" and m.get("tool_call_id") == call["id"] for m in messages[gia:]):
                    messages.append({"role": "tool", "tool_call_id": call["id"],
                                     "content": f"Errore: lo strumento non e' riuscito ({type(exc).__name__}). "
                                                "Controlla gli argomenti (testi e numeri semplici) o prova un'altra strada."})
            if quaderno and nome != dieta.ALTRI:  # non e' un'azione: non finisce nel registro di cosa ha fatto Jack
                esito = next((m.get("content") or "" for m in messages[gia:]
                              if m.get("role") == "tool" and m.get("tool_call_id") == call["id"]), "")
                motivo = quaderno.registra(nome, argomenti, esito, "")
                if motivo:
                    problemi.append(f"{nome} non e' riuscito: {motivo}")
        _aggiorna_quaderno(stato, problemi)
        stato["giri"] += 1
        if (stato["giri"] >= stato["max_giri"] and stato["max_giri"] < MAX_GIRI_AZIONI and not _IN_LAVORO.get()
                and _azioni_riuscite(stato) > azioni_prima_del_giro):
            # Sta facendo davvero (un'azione riuscita in questo giro): altri passi, invece di fermarlo a meta'.
            stato["max_giri"] = min(MAX_GIRI_AZIONI, stato["max_giri"] + GIRI_IN_PIU)
        usa_tools = stato["giri"] < stato["max_giri"]
        if not usa_tools and _azioni_riuscite(stato) and not stato.get("nota_giri_finiti"):
            stato["nota_giri_finiti"] = True
            messages.append({"role": "user", "content": NOTA_GIRI_FINITI})
        _alleggerisci(messages)
        data = await _chiama_con_riserve(messages, stato["model"], tools=stato["tools"] if usa_tools else None)
        msg = data["choices"][0]["message"]
        if not msg.get("tool_calls") and _ATTENDI_SEGNALE.get() and ragionamento.e_segnale(msg.get("content")):
            # Dopo aver cercato ha capito che va pensata: stesso lavoro, ma col pensiero acceso.
            _prepara_ripensamento(stato)
            continue
        if usa_tools and msg.get("tool_calls"):
            _commento(stato, msg)
            messages.append(msg)
            stato["coda"] = list(msg["tool_calls"])
            continue
        passo = (_chiamata_rotta(stato, msg)
                 or _annuncia_e_si_ferma(stato, msg.get("content")) or _lasciato_a_meta(stato, msg.get("content"))
                 or _mandato_a_parole(stato, msg.get("content"))
                 or _azione_inventata(stato, msg.get("content")) if usa_tools else "")
        if passo:  # «Provo con python -m pip.» e poi si fermava: lo fa davvero
            messages.append({"role": "assistant", "content": msg.get("content") or ""})
            messages.append({"role": "user", "content": passo})
            continue
        return await _finale(stato, msg)


def _questa_chat(conv_id: str, titolo: str, chiesto, protetta: bool) -> insieme.Chi | None:
    """La chat che lavora, come la vedono le altre sugli stessi file. Una chat col PIN non dice il suo titolo; una nuova,
    che il titolo ancora non ce l'ha, dice com'e' cominciata la richiesta."""
    if not conv_id:
        return None
    if protetta:
        titolo = ""
    elif not titolo or titolo == "Nuova chat":
        titolo = chiesto[:50] if isinstance(chiesto, str) else ""
    return insieme.Chi(conv_id, " ".join(titolo.split()))


async def _prompt_pc(utente: str, luogo: dict, chi: insieme.Chi | None = None) -> str:
    esito = await collegamento_pc.chiedi(utente, luogo["pc"], "schema",
                                         {"cartella": luogo["cartella"], **(chi.argomenti if chi else {})}, attesa=20)
    info = await collegamento_pc.chiedi(utente, luogo["pc"], "info", {}, attesa=10) if esito.get("ok") else {}
    sistema = str(info.get("sistema") or "")
    windows = sistema.lower().startswith("windows") or "\\" in luogo["cartella"]
    mac = sistema.lower().startswith(("darwin", "mac"))
    shell = ("Su Windows i comandi girano in cmd.exe: usa la sintassi di cmd (dir, type, &&) o powershell -Command \"...\"."
             if windows else "E' un Mac: i comandi girano in sh (ls, cat, &&); «open» apre file, cartelle e app (open -a "
             "Safari)." if mac else "I comandi girano nella shell del sistema (sh).")
    testa = PROMPT_PC.format(pc=luogo.get("pc_nome") or "PC", sistema=sistema or "sistema sconosciuto",
                             cartella=luogo["cartella"], shell=shell)
    if luogo.get("tipo") in ("sessione", "progetto"):
        testa += ("Qui l'utente NON ha scelto una sua cartella: quella sopra e' lo spazio di Jack Code di questa "
                  + ("sessione" if luogo.get("tipo") == "sessione" else "progetto") + " (Documenti\\Jack Code), "
                  "tutto per i suoi file. Crea li' i file, senza chiedere dove; non parlare all'utente di cartelle, "
                  "percorsi o Desktop: i file li vede nell'Editor di Jack Code.\n")
    if luogo.get("telefono"):
        testa += ("L'utente ti scrive dal TELEFONO o dal tablet: li' l'editor e l'anteprima non ci sono (solo al "
                  "computer). Non usare mostra_nell_editor ne' mostra_anteprima: digli cosa hai fatto, quali file e "
                  "dove, e che li vede aprendo Jack Code sul computer.\n")
    if not esito.get("ok"):
        return testa + f"(non disponibile adesso: {esito.get('errore')})"
    return testa + str(esito.get("testo") or "") + insieme.per_jack(esito.get("altri") or [])


# Le istruzioni di base (chat normale) dicono che Jack non tocca i dispositivi: in Jack Code e' il contrario.
# Il modello veloce, con le due frasi insieme, a volte rispondeva «non posso aprire Chrome».
_LIMITE_DISPOSITIVI = ("In questa chat non comandi il computer, il telefono o altri dispositivi dell'utente: lavori dentro la chat.\n"
                       "I PC si comandano da Jack Code (dal piano Plus), con Jack per Windows o Mac acceso su quel PC. Se te lo chiedono,\n"
                       "dillo con chiarezza.")
_LIMITE_CODICE = "- non esegui codice e non vedi i file sul dispositivo (solo gli allegati);\n"
_IN_JACK_CODE = ("Qui sei in JACK CODE: lavori sui file, sui comandi e sui PC dell'utente con i tuoi strumenti (vedi "
                 "sotto). Usali: non dire mai che non puoi usare il computer se c'e' un PC acceso.")
# Altre due frasi della chat normale che in Jack Code dicono il contrario del vero: il punto 6 delle istruzioni
# («Non puoi eseguirlo...», mentre le regole del PC dicono «Prova i programmi DAVVERO») e «ma non lo esegui» in
# COSA SAI FARE.
_LIMITE_ESEGUIRE = ("Non puoi\n"
                    "   eseguirlo: non dire che \"funziona\" o che l'hai provato, di' come provarlo.")
_ESEGUIRE_IN_CODE = ("Non dire\n"
                     "   che \"funziona\" o che l'hai provato se non l'hai eseguito davvero con i tuoi strumenti: dove non\n"
                     "   puoi eseguirlo, di' come provarlo.")
_LIMITE_PROGRAMMARE = "(scrivi e correggi\n  codice in chat, ma non lo esegui)"
_PROGRAMMARE_IN_CODE = "(in Jack Code scrivi i file\n  veri e, su un PC collegato, li provi davvero)"


def _prompt_per_code(prompt: str) -> str:
    return (prompt.replace(_LIMITE_DISPOSITIVI, _IN_JACK_CODE).replace(_LIMITE_CODICE, "")
            .replace(_LIMITE_ESEGUIRE, _ESEGUIRE_IN_CODE).replace(_LIMITE_PROGRAMMARE, _PROGRAMMARE_IN_CODE))


# Usare il PC (schermo, programmi, impostazioni) e' un lavoro a piu' passi: il modello veloce si perde
# (gira a vuoto, si arrende, dice «fatto» senza esserlo); quello grande no. Per il resto resta il veloce.
_PAROLE_PC = re.compile(
    r"\b(apri|aprimi|chiudi|clicca|premi|scrivi a|scrivigli|scrivile|manda|mandagli|invia|inviagli|rispond\w*|cerca su|"
    r"digli|dille|inoltra|gruppo|gruppi|chat\b|messagg|contatt|batteria|account|posta\b|"
    r"vai su|entra|accedi|avvia|lancia|installa|disinstalla|spegni|accendi|riavvia|blocca|alza|abbassa|metti|imposta|"
    r"cambia|whatsapp|telegram|chrome|edge|firefox|browser|gmail|outlook|mail|youtube|spotify|excel|word|powerpoint|"
    r"teams|luminosit|volume|audio|muto|schermo|desktop|finestr|programm|wi-?fi|bluetooth|stampa|stampante|pc\d*|"
    r"computer|cartell|file|disco|dischi|spazio libero|memoria|ram\b|process[oi]|indirizzo ip|\bip\b|rete\b|internet|"
    r"connession|calcolatric|blocco note|notepad|download|documenti|paint|disegn|dipin|ricopi)", re.I)


# L'utente dice che Jack non ha fatto una cosa, o che ha detto il falso.
_CONTESTA = re.compile(r"(?i)\b(non (hai|l'hai|li hai|lo hai|la hai|ha) (\w+ ){0,2}(inviat|mandat|scritt|fatt|apert|cliccat|"
                       r"spedit|risposto)|non (e'|è) (arrivat|partit|vero)|non (c'e'|c'è) niente|bugi[ae]|ment(i|ito)\b|"
                       r"falso|non (ha )?funzionat)|"
                       # «per quale motivo parli senza fare nulla?», «non sa fare un cazzo» (21/12, Paint su PC2)
                       r"\b(parli|parla) (e basta|e non fai|senza fare)|\bsenza fare (nulla|niente)\b|"
                       r"\bnon (fai|stai facendo|sai fare|sa fare) (nulla|niente|un cazzo|una mazza)\b|"
                       r"\bmi prendi in giro\b|\bnon (e'|è) successo niente\b")
_CREDIGLI_NEL_PROMPT = ("\n\nATTENZIONE: l'utente dice che non hai fatto quello che avevi detto (o che hai detto il falso). Ha "
             "ragione finche' non lo vedi coi tuoi occhi ADESSO: le tue risposte di prima non sono una prova. Non "
             "difenderti e non elencare prove a parole: scusati in una riga, poi guarda sul PC (pc_apri, pc_elementi, "
             "pc_foto_schermo) e fai la cosa davvero, fino in fondo, senza chiedere «vuoi che...?».")


def _vuole_il_pc(messaggio) -> bool:
    return isinstance(messaggio, str) and bool(_PAROLE_PC.search(messaggio))


# In una sessione su una cartella «fammi una pagina web» e' lavoro sui file: il modello veloce ci generava
# un'immagine e diceva di aver creato il file.
_PAROLE_LAVORO = re.compile(
    r"\b(fa(i|mmi|cciamo|re)|crea\w*|costruisc\w*|svilupp\w*|scriv\w*|gener\w*|modific\w*|sistem\w*|aggiung\w*|"
    r"corregg\w*|miglior\w*|prov\w*|test\w*|esegu\w*|pagin\w*|sito|siti|app|gioc\w*|script|codice|html|css|python|"
    r"javascript|progett\w*|bug|errore|funzion\w*|legg\w*|elenc\w*|cerc\w*|trov\w*|cont[ai]\w*|righe|riga|dati|"
    r"csv|json|log|database|calcol\w*|riassum\w*|analizz\w*|spieg\w*|ordin\w*|rinomin\w*|spost\w*|elimin\w*|"
    r"cancell\w*|copi\w*|unisci|trasform\w*|convert\w*)\b|\b[\w-]+\.[a-z][a-z0-9]{1,4}\b", re.I)


# Saluti e ringraziamenti: il modello veloce basta (un «si', procedi» invece continua un lavoro). In una cartella tutto il resto puo' riguardare i file: il veloce
# rispondeva a memoria («dati.txt ha 27 righe», «non ci sono file doppi») senza guardare.
_CHIACCHIERA = re.compile(
    r"(?i)^\s*(ciao|salve|buon(giorno|asera|anotte)|hey|ehi|grazie\w*|a dopo|arrivederci|come stai|chi sei|tutto bene)"
    r"\b[\s\w!.,?'’]{0,30}$")


def _vuole_lavoro(messaggio) -> bool:
    return isinstance(messaggio, str) and bool(_PAROLE_LAVORO.search(messaggio) or not _CHIACCHIERA.match(messaggio))


def _pc_dell_utente(utente: str) -> list[dict]:
    try:
        return collegamento_pc.elenco(utente)
    except Exception:  # noqa: BLE001 - senza elenco si lavora come prima
        return []


def _prompt_pc_utente(pcs: list[dict], modo: str) -> str:
    """I PC dell'utente (accesi o no) e la modalita' di autorizzazione: Jack sa sempre dove puo' agire."""
    testa = "\n\nI PC DELL'UTENTE (Jack Code e' collegato a questi computer: li comandi tu, scegli il PC con «pc»):\n"
    if not pcs:
        testa += ("- nessuno. Per comandare un computer basta aprire Jack per Windows o per Mac su quel computer con "
                  "lo stesso account e toccare «Avvia» quando chiede «Avviare la connessione?» (li' o sul telefono). "
                  "Finche' non c'e', non puoi toccare un computer: dillo se te lo chiede.\n")
    for p in pcs:
        nome = p["nome"] + (f" (detto anche {p['alias']})" if p.get("alias") else "")
        sistema = f" ({p['sistema']})" if p.get("sistema") else ""
        stato_pc = ("acceso" if p.get("acceso") else "scollegato per ora dall'utente: non lo puoi usare finche' non tocca "
                    "«Ricollega» in Jack Code (I tuoi PC)" if p.get("pausa") else
                    "acceso, alla schermata di accesso di Windows (per entrare: pc_accedi)" if p.get("accesso") else
                    "spento o senza Jack aperto"
                    + ("; si puo' accendere da lontano (pc_accendi)" if p.get("accendibile") else ""))
        if p.get("acceso") and p.get("accesso"):
            stato_pc += " (se lo schermo e' bloccato, pc_accedi lo sblocca)"
        if p.get("questo"):
            stato_pc += ", e' il computer davanti a cui sta l'utente adesso"
        testa += f"- {nome}{sistema}: {stato_pc}\n"
    if any(p.get("acceso") for p in pcs):
        testa += ("Sui PC accesi hai il pieno controllo: impostazioni (pc_impostazioni: luminosita', volume, muto, "
                  "blocca, spegni lo schermo, batteria), programmi e siti (pc_apri), schermo, mouse e tastiera "
                  "(pc_elementi, pc_clicca_elemento, pc_scrivi_testo...), finestre gia' aperte (pc_finestre), chiudere app e "
                  "siti (pc_chiudi), messaggi WhatsApp (pc_messaggio), comandi "
                  "(pc_comando). Quando l'utente chiede qualcosa sul PC FALLO TU con gli strumenti, non spiegargli come "
                  "farlo e non dire che non puoi: sono i PC e gli account dell'utente stesso, usarli quando te lo chiede "
                  "e' lecito. Se ti chiede se sei collegato al PC rispondi in base a questo elenco (si', se e' acceso). "
                  "L'utente puo' guardare lo schermo del PC in una tendina in cima alla chat.\n"
                  "Come ragionare sul PC (come una persona sveglia: pochi passi, senza arrenderti al primo ostacolo):\n"
                  "- quello che l'utente ti chiede e' gia' il suo permesso: FALLO SUBITO, fino in fondo, nella stessa risposta. "
                  "Niente «vuoi che...?», «procedo?», «confermi?», «dimmi tu»: se serve un permesso lo chiede l'app, una volta "
                  "sola. Chiedi solo un dato che manca e che non puoi trovare da solo (quale di due persone, quale file), e mai "
                  "una cosa che ti ha gia' detto in questa chat. Finito, di' in una riga cos'e' successo, senza proporre altro;\n"
                  "- «chiuso», «aperto», «inviato», «fatto» si dicono solo dopo che lo strumento l'ha fatto in QUESTA risposta "
                  "(quello che hai fatto o visto prima non vale: intanto puo' essere cambiato). Per chiudere usa SEMPRE pc_chiudi "
                  "e riferisci quello che risponde; per un messaggio WhatsApp usa SEMPRE pc_messaggio;\n"
                  "- quando l'utente parla delle SUE cose (messaggi, chat, gruppi, mail, musica, file) senza dire dove, "
                  "sono sul suo PC: vai a guardare tu (gruppi e chat = WhatsApp, se non dice altro; mail = pc_apri "
                  "«posta», che trova quella che usa). Non chiedergli su che app sono e non dire che non te l'ha chiesto;\n"
                  "- per usare un'app o un servizio (WhatsApp, Gmail, Telegram, Spotify, YouTube...) chiama pc_apri col "
                  "suo NOME (es. «whatsapp»): da solo guarda se e' gia' aperto (finestra o scheda del browser) e lo porta "
                  "davanti; se no apre l'app installata e, se li' l'accesso non c'e', il sito nel profilo di Chrome dove "
                  "l'utente lo usa davvero. Poi ti dice cosa ha fatto e cosa c'e' sullo schermo. Non cercarlo tu finestra "
                  "per finestra. Se l'utente nomina il sito o il browser («WhatsApp Web», «su Chrome») passa l'indirizzo "
                  "(web.whatsapp.com) e «browser». Se l'utente nomina un account («dal mio account di lavoro», «la mail "
                  "personale», un indirizzo) passa «profilo» con quella parola: quello gia' aperto puo' essere l'account "
                  "sbagliato (con «?» vedi i profili e le loro email). Se l'utente dice di usare un programma preciso "
                  "(«usa la calcolatrice», «col blocco note», «su Excel») usa QUEL programma sul PC, non uno strumento tuo. "
                  "Nella Calcolatrice scrivi il conto intero in una volta con pc_scrivi_testo («1234*5678=»), non un "
                  "tasto alla volta;\n"
                  "- ogni azione (pc_apri, pc_clicca_elemento, pc_scrivi_testo, pc_premi_tasti, pc_finestre) ti risponde "
                  "gia' con quello che c'e' ADESSO nella finestra (pulsanti, campi con quello che contengono, testi, dove "
                  "sta il cursore), dopo aver aspettato che la pagina carichi: usa quei numeri, non serve pc_elementi. "
                  "Per scrivere in un campo usa pc_scrivi_testo con «numero» e «nome» del campo: lo clicca da solo. "
                  "pc_elementi con «cerca» se quello che ti serve non e' nell'elenco; pc_leggi_schermo (1 secondo) per "
                  "le scritte che non elenca (messaggi, PDF, giochi); pc_guarda_schermo (20 secondi) solo per icone e figure. "
                  "I punti di questi due si cliccano con pc_clicca;\n"
                  "- se trovi un ostacolo (accesso non fatto, codice QR, pagina che non si apre, contatto che non vedi) "
                  "prova da solo la strada successiva (l'app invece del sito, un altro profilo che pc_apri ti indica, la "
                  "casella «Cerca» per un contatto che non e' nell'elenco, chiudere un avviso o una pubblicita' che copre "
                  "quello che ti serve con «Continua», «Chiudi», «Non ora») e chiedi all'utente solo quando le hai "
                  "provate. Mai accettare abbonamenti, pagamenti o permessi nuovi. La barra degli indirizzi del browser "
                  "e' per gli indirizzi dei siti: per cercare dentro un sito usa la sua casella «Cerca». "
                  "Ma non insistere: se la ricerca non trova un contatto (prova al massimo anche una parte del nome), "
                  "non scorrere la rubrica e non fare foto: chiedi all'utente come si chiama. L'accesso (codice QR, "
                  "password) lo fa sempre l'utente;\n"
                  "- per CERCARE, LEGGERE, CONFRONTARE o compilare moduli su siti dove non serve l'accesso dell'utente "
                  "(voli, prezzi, orari, notizie, prodotti, prenotazioni da preparare) usa il TUO browser (pc_browser_apri "
                  "e gli altri pc_browser_*): lavora da dentro senza muovere il mouse dell'utente, che intanto usa il PC. "
                  "Per piu' siti insieme usa una mano per sito (mano 1, 2, 3...) e chiamali nello STESSO passaggio: "
                  "lavorano in parallelo, ognuno nella sua finestra con la sua freccia. pc_browser_leggi per il testo "
                  "(prezzi, risultati). Arrivato al pagamento ti fermi: il clic per pagare lo fa l'utente. Alla fine "
                  "chiudi le finestre (pc_browser_chiudi). Per i servizi dove l'utente e' gia' dentro (WhatsApp, la sua "
                  "posta, i suoi social) usa invece pc_apri: nel tuo browser l'accesso non c'e' finche' non lo fa lui;\n"
                  "- scorciatoie: una mail con Gmail = pc_apri https://mail.google.com/mail/?view=cm&fs=1&to=INDIRIZZO&su="
                  "OGGETTO&body=TESTO (testi codificati per gli indirizzi: spazio = %20, a capo = %0A): la mail e' gia' "
                  "scritta, poi clicca Invia; con Outlook https://outlook.live.com/mail/0/deeplink/compose?to=...&subject="
                  "...&body=...;\n"
                  "- il destinatario deve essere ESATTAMENTE la persona che dice l'utente. Un gruppo non e' la persona, "
                  "anche se lei ci e' dentro: nel gruppo scrivi solo se l'utente dice il gruppo («rispondi in privato» = "
                  "la chat della persona). «Mio padre», «mia madre», «mia sorella» = la chat col nome che corrisponde "
                  "(Babbo, Papa', Mamma...). Se l'utente aggiunge un dettaglio (del lavoro, un cognome) o nell'elenco "
                  "non c'e' una chat con quel nome preciso, scrivi il nome nella casella «Cerca» e guarda TUTTI i "
                  "risultati: se vanno bene piu' persone e niente nella richiesta dice quale, non mandare niente e chiedi "
                  "all'utente quale, coi loro nomi. Prima di scrivere controlla il nome in cima alla chat;\n"
                  "- per aprire una chat o un gruppo (anche col nome di un pulsante: «Messaggi», «Stato», «Tu»...) scrivi "
                  "il nome nella casella «Cerca» dell'app e clicca la sua RIGA: i pulsanti della barra laterale non "
                  "sono chat (su WhatsApp «Tu» e' il tuo profilo). La chat dove l'utente si scrive da solo e' la riga "
                  "col suo nome e «(Tu)», o il gruppo dove c'e' solo lui se lo nomina;\n"
                  "- per dire cosa ha scritto qualcuno LEGGILO adesso: l'ultimo messaggio di ogni chat e' nella sua riga "
                  "dell'elenco (cerca il nome), quelli prima aprendo la chat e con pc_leggi_schermo. Riporta le parole esatte tra "
                  "virgolette e chi le ha scritte; se l'ultimo e' tuo («Tu: ...») non ha ancora risposto: dillo. Mai "
                  "inventare, indovinare o ripetere a memoria un messaggio: se non riesci a leggerlo dillo;\n"
                  "- per mandare una mail, un post o un messaggio che non sia di WhatsApp metti «manda_a» nell'azione che lo manda (Invio o "
                  "pulsante Invia): l'app mostra all'utente destinatario e testo e lo manda solo se conferma. Quindi "
                  "non chiedere tu in chat «vuoi che lo mandi?»: se te l'ha chiesto, procedi e conferma lui;\n"
                  "- dopo l'azione che conta RICONTROLLA nell'elenco che ti torna (es. «Tu: ...» accanto alla chat) e di' "
                  "«fatto» solo se l'hai visto; se qualcosa non riesce dillo chiaramente. Mai dire che e' andata se non "
                  "l'hai controllato.\n")
    elif pcs:
        testa += "Nessuno e' acceso adesso: per comandarli devono essere accesi con Jack aperto (Windows o Mac).\n"
    return testa + permessi_code.PROMPT[permessi_code.valido(modo)] + "\n"


def _nome_pc(testo) -> str:
    return re.sub(r"[\s_\-'«»\"]+", "", str(testo or "").lower())


def _pc_scelto(stato: dict, richiesto) -> dict | str:
    """Il PC su cui agire: quello chiesto per nome, se no quello della sessione, se no l'unico acceso.
    Una stringa = il motivo per cui non si puo' (da dire a Jack)."""
    pcs = stato.get("pc_utente") or []
    luogo = stato.get("luogo_pc") or {}
    voluto = _nome_pc(richiesto)
    p = None
    if voluto:
        for x in pcs:
            if voluto in (_nome_pc(x.get("nome")), _nome_pc(x.get("alias")), _nome_pc(x.get("id"))) or (
                    voluto in ("questo", "questopc", "ilmiopc") and x.get("questo")):
                p = x
                break
        if not p:
            nomi = ", ".join(x["nome"] + (f" ({x['alias']})" if x.get("alias") else "") for x in pcs) or "nessuno"
            return f"Non trovo il PC «{richiesto}». I PC dell'utente: {nomi}."
    elif luogo.get("pc"):
        p = next((x for x in pcs if x["id"] == luogo["pc"]), None) or {
            "id": luogo["pc"], "nome": luogo.get("pc_nome") or "PC", "acceso": True}
    else:
        accesi = [x for x in pcs if x.get("acceso")]
        if len(accesi) > 1:
            return ("L'utente ha piu' PC accesi (" + ", ".join(x["nome"] for x in accesi)
                    + "): indica quale con «pc», o chiediglielo se non si capisce.")
        p = accesi[0] if accesi else (pcs[0] if pcs else None)
        if not p:
            return ("L'utente non ha PC collegati: serve Jack per Windows o per Mac aperto sul computer, e un tocco su "
                    "«Avvia» quando chiede di collegarlo.")
    if p.get("pausa"):
        return collegamento_pc.in_pausa(p["nome"])
    if not p.get("acceso"):
        if p.get("accesso"):
            return (f"{p['nome']} e' acceso ma alla schermata di accesso di Windows: entra con pc_accedi (l'utente "
                    "scrive il PIN in una casella sicura), poi riprova questo passo.")
        if p.get("accendibile"):
            return (f"{p['nome']} e' spento: si puo' accendere da lontano con pc_accendi (se l'utente vuole), poi "
                    "riprova questo passo.")
        return f"{p['nome']} e' spento o senza Jack aperto: per comandarlo deve essere acceso con Jack aperto."
    return p


async def _accendi_pc(stato: dict, argomenti: dict) -> str:
    """«Accendi il PC»: un PC spento col cavo di rete, svegliato da un altro PC acceso della stessa casa."""
    pcs = stato.get("pc_utente") or []
    voluto = _nome_pc(argomenti.get("pc"))
    if voluto:
        p = next((x for x in pcs if voluto in (_nome_pc(x.get("nome")), _nome_pc(x.get("alias")), _nome_pc(x.get("id")))),
                 None)
        if not p:
            nomi = ", ".join(x["nome"] for x in pcs) or "nessuno"
            return f"Non trovo il PC «{argomenti.get('pc')}». I PC dell'utente: {nomi}."
    else:
        spenti = [x for x in pcs if not x.get("acceso") and not x.get("questo") and not x.get("pausa")]
        candidati = [x for x in spenti if x.get("accendibile")] or spenti
        if len(candidati) != 1:
            if not candidati:
                return "L'utente non ha PC spenti da accendere."
            return "Quale PC accendo? Spenti: " + ", ".join(x["nome"] for x in candidati) + ". Chiediglielo."
        p = candidati[0]
    if p.get("acceso") or p.get("questo"):
        return f"{p['nome']} e' gia' acceso e collegato: puoi usarlo."
    if p.get("pausa"):
        return collegamento_pc.in_pausa(p["nome"])
    no = await _autorizza(stato, "sistema", "normale", {
        "tipo": "accendi", "pc": p["nome"], "cartella": "", "comando": f"Accendi {p['nome']}",
        "perche": str(argomenti.get("spiegazione") or "")[:300]})
    if no:
        return no
    _evento("stato", f"Accendo {p['nome']}…")
    esito = await collegamento_pc.sveglia(stato["username"], p["id"], avanza=lambda testo: _evento("stato", testo))
    if not esito.get("ok"):
        return f"Errore: {esito.get('errore') or 'non riuscito'}"
    if esito.get("acceso"):
        stato["pc_utente"] = await asyncio.to_thread(_pc_dell_utente, stato["username"])
        if esito.get("schermata_accesso"):
            return (f"{esito.get('testo')} Per entrare chiama pc_accedi: l'utente scrive il PIN in una casella sicura "
                    "(tu non lo vedi). Poi continua il lavoro che aveva chiesto.")
        return f"{esito.get('testo')} Ora lo puoi usare: continua il lavoro che l'utente aveva chiesto."
    return str(esito.get("testo") or "Segnale mandato, ma il PC non si e' collegato.")


async def _accedi_pc(stato: dict, argomenti: dict) -> str:
    """Entrare in Windows (o sbloccarlo) da lontano: il PIN lo scrive l'utente in una casella della chat e va dritto
    al PC. Qui non passa: questa funzione non lo vede mai."""
    pcs = stato.get("pc_utente") or []
    utente = stato["username"]
    voluto = _nome_pc(argomenti.get("pc"))
    if voluto:
        p = next((x for x in pcs if voluto in (_nome_pc(x.get("nome")), _nome_pc(x.get("alias")), _nome_pc(x.get("id")))),
                 None)
        if not p:
            nomi = ", ".join(x["nome"] for x in pcs) or "nessuno"
            return f"Non trovo il PC «{argomenti.get('pc')}». I PC dell'utente: {nomi}."
    else:
        fermi = [x for x in pcs if x.get("accesso") and not x.get("acceso")] or [x for x in pcs if x.get("accesso")]
        if len(fermi) != 1:
            if not fermi:
                return ("Nessun PC dell'utente ha l'accesso da lontano collegato. Si accende sul PC, dal menu di Jack "
                        "vicino all'orologio › «Accesso da lontano» (solo Windows); senza, il PIN va scritto davanti al PC.")
            return "Su quale PC entro? " + ", ".join(x["nome"] for x in fermi) + ". Chiediglielo."
        p = fermi[0]
    if p.get("pausa"):
        return collegamento_pc.in_pausa(p["nome"])
    if not p.get("accesso"):
        return (f"Su {p['nome']} l'accesso da lontano non e' collegato (o il PC e' spento). Si accende su quel PC, dal "
                "menu di Jack vicino all'orologio › «Accesso da lontano» (solo Windows).")
    stato_schermo = await collegamento_pc.chiedi_accesso(utente, p["id"], "accesso_stato", attesa=20)
    if not stato_schermo.get("ok"):
        return f"Errore: {stato_schermo.get('errore') or 'il PC non risponde'}"
    if stato_schermo.get("stato") == "libero":
        stato["pc_utente"] = await asyncio.to_thread(_pc_dell_utente, utente)
        return f"Su {p['nome']} Windows e' gia' aperto e sbloccato: puoi usarlo."
    modo = stato.get("modo") or permessi_code.PREDEFINITO
    if permessi_code.decidi(modo, "sistema", "normale") == "blocca":  # Piano: si guarda e basta
        return permessi_code.motivo_blocco(modo, "normale")
    rimasti = collegamento_pc.tentativi_rimasti(utente, p["id"])
    if not rimasti:
        return f"Troppi tentativi col PIN su {p['nome']}: si puo' riprovare tra 15 minuti. Dillo all'utente."
    pin = await collegamento_pc.chiedi_pin(utente, p["id"], lambda d: _evento("accesso-pc", d), {
        "pc": p["nome"], "stato": stato_schermo.get("stato") or "accesso", "rimasti": rimasti})
    if not pin:
        return "L'utente non ha scritto il PIN (o ha annullato): non sono entrato. Non insistere."
    _evento("stato", f"Entro in {p['nome']}…")
    esito = await collegamento_pc.entra(utente, p["id"], pin)
    del pin
    if not esito.get("ok"):
        return f"Errore: {esito.get('errore') or 'non riuscito'}"
    if not esito.get("entrato"):
        return (f"Windows su {p['nome']} non ha accettato il PIN (o chiede altro). Tentativi rimasti: "
                f"{esito.get('rimasti', 0)}. Chiedi all'utente se vuole riprovare (pc_accedi), senza chiedergli il PIN.")
    stato["pc_utente"] = await asyncio.to_thread(_pc_dell_utente, utente)
    if not esito.get("collegato"):
        return (f"Sono entrato in Windows su {p['nome']}, ma Jack li' non si e' ancora collegato: riprova tra un "
                "minuto.")
    return f"Sono entrato in Windows su {p['nome']}: ora lo puoi usare. Continua il lavoro che l'utente aveva chiesto."


async def _autorizza(stato: dict, tipo: str, rischio: str, dettagli: dict) -> str:
    """La modalita' di autorizzazione decide: "" = si fa; altrimenti cosa rispondere a Jack."""
    modo = stato.get("modo") or permessi_code.PREDEFINITO
    decisione = permessi_code.decidi(modo, tipo, rischio)
    if decisione == "blocca":
        if rischio == "vietato":
            _evento("avvertenza", json.dumps({"tipo": "bloccato", "modo": modo, **dettagli}, ensure_ascii=False))
        return permessi_code.motivo_blocco(modo, rischio)
    if decisione == "esegui":
        if rischio == "pericoloso":  # «Ignora autorizzazioni»: si fa, ma l'utente lo vede bene
            _evento("avvertenza", json.dumps({"tipo": "pericoloso", "modo": modo, **dettagli}, ensure_ascii=False))
        return ""
    chat = stato.get("conv_id") or ""
    # «Sempre in questa chat» vale per un tipo di azione alla volta; mai per quelle pericolose.
    chiave = chat + ("#pericoloso" if rischio == "pericoloso" else {"file": "#file", "schermo": "#schermo",
                                                                     "sistema": "#sistema"}.get(tipo, ""))
    if await collegamento_pc.chiedi_consenso(stato["username"], chiave, lambda d: _evento("consenso", d),
                                             {"tipo": tipo, "rischio": rischio, "modo": modo, **dettagli}):
        return ""
    stato["detto_no"] = True
    return ("L'utente NON ha dato il permesso: non e' stato fatto. Non riprovarlo; chiedi in chat se vuole "
            "procedere in un altro modo.")


_A_PAROLE = re.compile(
    r"(?i)\b(ho (gia' |già )?(letto|controllato|guardato|visto|aperto|mandato|inviato|scritto|cliccato|cercato|risposto|"
    r"pensato|sistemato|organizzato)\b|mi occupo io|non ho accesso|non posso accedere|"
    r"(messaggio|mail)( \w+)? (inviat|mandat|spedit)|\b(inviat|mandat|spedit)[oa] a\b|"
    r"non mi hai chiesto di aprir|non posso (controllare|leggere|vedere|aprire) (i |le |il |la )?(tuoi |tue |messaggi|chat|"
    r"mail|gruppo|whatsapp)|non vedo (nessun|alcun)[oa]? (messagg|mail|chat)|(su|in|da) (che|quale) (canale|app)\b|"
    r"dimmi (su|in|da) (che|quale) (app|canale)|vuoi che (controlli|guardi|vada a (vedere|guardare|controllare)|apra|legga)\b|"
    r"non (riesco|posso) a? ?saperlo senza (guardare|controllare))")
_NON_L_HAI_FATTO = ("(Controllo automatico di Jack, non dell'utente) Nella risposta dici di aver letto o fatto qualcosa, "
                    "oppure che non puoi guardare, ma non hai usato nessuno strumento. Il PC dell'utente e' collegato: "
                    "se la richiesta riguarda le sue app, i suoi messaggi o le sue mail, vai a guardare adesso con gli "
                    "strumenti pc_* (pc_apri «whatsapp», «posta»...). Se invece non serve il PC, rispondi senza dire di "
                    "aver fatto qualcosa che non hai fatto.")


_NON_L_HAI_LETTO = ("(Controllo automatico di Jack, non dell'utente) Rispondi su un file della cartella senza averlo "
                    "letto: aprilo adesso con leggi_file (o elenca_cartella, o un comando) e rispondi con quello che c'e' "
                    "davvero scritto.")
_FILE_NOMINATO = re.compile(
    r"(?i)\b[\w-]+\.(txt|csv|json|py|js|ts|md|log|html?|css|xml|ini|cfg|ya?ml|db|sql|docx?|xlsx?|pdf|bat|ps1)\b")
_DICE_IL_CONTENUTO = re.compile(r"(?i)contien|c'[eè] scritt|\bdice\b|\d+ righe|conclusion|riassun|parla d|spiega|"
                                r"\bha (scritto|dentro)|uguali|doppi|identic")


def _file_a_memoria(stato: dict, testo) -> bool:
    """Prima risposta, senza strumenti, in una sessione su una cartella: racconta cosa c'e' in un file mai aperto."""
    return bool(stato.get("luogo_pc") and isinstance(testo, str) and _FILE_NOMINATO.search(testo)
                and _DICE_IL_CONTENUTO.search(testo) and "leggi_file" in str(stato.get("nomi_attivi") or ""))


# «Provo con python -m pip.» e poi niente: annuncia il passo dopo e si ferma.
_ANNUNCIA_E_SI_FERMA = re.compile(
    r"(?i)(^|[.!:\n]\s*)(ora |adesso |allora |quindi |poi )?(provo|riprovo|procedo|passo a|vado a|lancio|eseguo|installo|"
    r"controllo|faccio subito|lo faccio|me ne occupo|sposto|creo|scrivo|apro|leggo|cerco|sistemo|correggo|aggiorno|"
    r"modifico|cancello|elimino|copio|rinomino|verifico|disegno|ricopio|rifaccio|riparto|parto|inizio|comincio|"
    r"ci provo|mi metto|uso|ti mando|ti mostro|preparo)\b[^.!?\n]{0,160}[.:…!]*"
    # «Provo a usarlo per ricopiare la tua foto. Un attimo...» (21/12): la frase di attesa in fondo non salva.
    r"(\s*(un (attimo|momento|secondo)|attendi|aspetta|resta in attesa|ci vuole poco)[^.!?\n]{0,40}[.!…]*)?\s*$")
# Quando nessuno strumento puo' farlo, le spinte a «farlo adesso» facevano solo ripetere la promessa: «cancelli tutte
# le chat su Jack Code?» -> «Lo faccio subito.» tre volte, e quella restava la risposta (21/12). Ora c'e' una via onesta.
_SE_NON_PUOI = (" Se nessuno dei tuoi strumenti puo' farlo, non promettere: di' chiaramente che da qui non puoi farlo "
                "e come puo' farlo l'utente.")
_FAI_QUELLO_CHE_DICI = ("(Controllo automatico di Jack, non dell'utente) Hai scritto che fai un altro passo («{passo}») "
                        "ma ti sei fermato. Fallo adesso con gli strumenti; se invece hai finito, rispondi all'utente "
                        "senza annunciare altro." + _SE_NON_PUOI)


# La chiamata scritta come testo in fondo alla risposta (a volte con un errore inventato): non e' mai partita.
_CHIAMATA_SCRITTA = re.compile(r'(?s)\{\s*"(error|comando|percorso|cosa|name|arguments|espressione)"\s*:.*\}\s*$|'
                               r'\[\s*(pc_\w+|[Cc]licca|[Ss]crivi|[Aa]pri|[Pp]remi|[Cc]erca|[Mm]anda|[Ii]nvia)\b[^\]\n]{0,80}\]')
_CHIAMATA_NON_PARTITA = ("(Controllo automatico di Jack, non dell'utente) La chiamata allo strumento l'hai scritta come testo "
                         "(o con un errore inventato): non e' partita e non e' successo niente. Falla adesso come chiamata "
                         "vera, con argomenti JSON corretti (in JSON una barra \\ si scrive doppia).")


def _chiamata_rotta(stato: dict, msg: dict) -> str:
    """La nota per rifare una chiamata scritta nel testo in un modo che nemmeno testo_interno.py sa leggere: li' non e' partito
    niente, e nella risposta non si vede. Con _annuncia_e_si_ferma, al massimo due volte per richiesta."""
    if not msg.get("chiamata_rotta") or stato.get("spinta_annuncio", 0) >= 2:
        return ""
    stato["spinta_annuncio"] = stato.get("spinta_annuncio", 0) + 1
    return _CHIAMATA_NON_PARTITA


def _annuncia_e_si_ferma(stato: dict, testo) -> str:
    """La nota per rimettere in moto Jack quando annuncia un passo e si ferma («Provo con python -m pip.») o scrive la
    chiamata come testo; "" se non serve. Al massimo due volte per richiesta."""
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    if stato.get("spinta_annuncio", 0) >= 2 or not isinstance(testo, str) or not (stato.get("luogo_pc") or pc_acceso):
        return ""
    if (lavoro := _lavoro_sul_testo(stato, testo)) and lavoro.presentato:
        return ""  # «Ecco la frase: scrivo per chiedere informazioni.»: e' il testo chiesto, non un passo annunciato
    testo = testo.strip()
    scritta = _CHIAMATA_SCRITTA.search(testo)
    m = None if scritta else _ANNUNCIA_E_SI_FERMA.search(testo)
    if not (scritta or m):
        return ""
    stato["spinta_annuncio"] = stato.get("spinta_annuncio", 0) + 1
    if scritta:
        return _CHIAMATA_NON_PARTITA
    return _FAI_QUELLO_CHE_DICI.format(passo=" ".join(m.group(0).split()).strip(".: ")[:150])


# «Fatto! Inviato con successo» senza aver mandato niente (21/12: Verdolini su WhatsApp, e poi Jack insisteva).
_DICE_MANDATO = re.compile(r"(?i)\b(inviat|mandat|spedit|consegnat|recapitat)[oa]\b|\b(e'|è) partito\b|"
                           r"\b(l'ho|li ho|ho) (inviat|mandat|spedit)")
_PRIMA_NEGA = re.compile(r"(?i)\b(non|né|ne'|nessun\w*|forse|se|prima di|da)\b[^.!?\n]{0,30}$|"
                         r"\b(ha|hanno|aveva|avevano|avra'|avrà)\s+(gia'\s+|già\s+)?$")  # «Marco ti ha mandato»: lui, non Jack
_CHIEDE_SE_FARE = re.compile(r"(?i)\bvuoi (che|davvero che) (continui|proceda|vada avanti|lo (faccia|mandi|invii|riscriva)|"
                             r"(ti )?(mandi|invii|riscriva|scriva|apra|riprovi|ci riprovi))\b[^?]{0,140}\?\s*$")
_NON_HAI_MANDATO = ("(Controllo automatico di Jack, non dell'utente) In questa richiesta NON e' stato mandato nessun "
                    "messaggio: nessun invio e' partito con la conferma dell'utente. Non dire che e' stato inviato. Se "
                    "l'utente vuole che lo mandi, fallo adesso con gli strumenti pc_* (apri la chat, scrivi, Invio con "
                    "«manda_a»: e' l'app a chiedergli conferma). Se parla di un invio di prima e dice che non e' "
                    "arrivato, credigli: vai a guardare la chat e rifallo. Niente scuse lunghe.")
_FALLO_E_BASTA = ("(Controllo automatico di Jack, non dell'utente) L'utente ti ha gia' chiesto di farlo: non chiedere "
                  "«vuoi che...?», fallo adesso con gli strumenti. Prima di mandare un messaggio l'app gli chiede "
                  "comunque conferma.")


def _mandato_a_parole(stato: dict, testo) -> str:
    """La nota se Jack dice che un messaggio e' partito senza averlo mandato in questa richiesta, o chiede «vuoi che
    continui?» a chi gli ha appena detto di farlo; "" se va bene. Una volta per richiesta."""
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    if stato.get("spinta_mandato") or not isinstance(testo, str) or not (pc_acceso or stato.get("luogo_pc")):
        return ""
    if stato.get("pagamento") and _frase_pagata(stato, testo):
        return ""  # «il bonifico è partito»: non e' un messaggio, la nota giusta e' quella di _azione_inventata
    testo = citazioni.senza_citazioni(testo)  # «ti ho mandato il file» scritto da Verdolini non l'ha detto Jack
    if _lavoro_sul_testo(stato, testo):
        testo = testo_in_chat.senza_il_testo(testo)  # ne' quello che sta dentro la mail riscritta
    falsa, testo = _sull_invio(stato, testo)
    if falsa:
        stato["spinta_mandato"] = True
        return _chiedeva_se_mandato(stato, falsa) or _NON_HAI_MANDATO
    if not stato.get("mandato_davvero") and not _inviato_davvero(stato):
        for m in _DICE_MANDATO.finditer(testo):
            if not _PRIMA_NEGA.search(testo[max(0, m.start() - 40):m.start()]):
                stato["spinta_mandato"] = True
                return _NON_HAI_MANDATO
    if not stato.get("schermo_usato") and _CHIEDE_SE_FARE.search(testo.strip()) and not _voleva_solo_saperlo(stato):
        stato["spinta_mandato"] = True
        return _FALLO_E_BASTA
    # Lo stesso con parole diverse («Procedo?», «Vuoi che lo chiuda?», «Dimmi tu») e anche a meta' lavoro: finche' quello
    # che ha chiesto non e' fatto e l'utente non ha detto «No» a una conferma, il permesso c'e' gia' (22/12/2026).
    chieste = stato.get("chieste_pc") or frozenset()
    if (chieste and stato.get("modo") != "piano" and not stato.get("detto_no") and not stato.get("domanda_lecita")
            and azioni_pc.chiede_permesso_per(testo, chieste)):
        fatte = _famiglie_ora(stato)[0] | ({"manda"} if stato.get("mandato_davvero") else set())
        if not chieste <= fatte:
            stato["spinta_mandato"] = True
            return _FALLO_E_BASTA
    return ""


def _inviato_davvero(stato: dict) -> bool:
    """Una mail o un messaggio partiti davvero con uno strumento (Gmail, Outlook, Team...) in questa richiesta, o nelle
    risposte di prima se adesso non se ne chiede un altro. Prima la nota «NON e' stato mandato nessun messaggio» (che
    guarda solo gli invii dal PC) arrivava anche dopo una mail mandata davvero da Gmail, con la ✓ sotto (21/12/2026):
    Jack la smentiva o la rimandava."""
    fatte = _azioni_fatte(stato) | (set() if stato.get("chieste") else set(stato.get("fatte_prima") or ()))
    return any(_OGGETTI_AZIONI[0][1].match(n) or _OGGETTI_AZIONI[_MESSAGGI][1].match(n) for n in fatte)


def _fatto_a_parole(stato: dict, testo) -> bool:
    """La prima risposta, senza strumenti, racconta azioni sul PC (o rifiuta di guardare) mentre il PC c'e'."""
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    return bool(pc_acceso and isinstance(testo, str) and _A_PAROLE.search(testo)
                and "pc_apri" in str(stato.get("nomi_attivi") or ""))


# Promette un'azione sul PC, o la racconta, senza aver usato nessuno strumento (21/12, sessione su PC2: «prendo in
# mano Paint e disegno subito», «sto aprendo Paint sul PC ora», «ora apro Paint e disegno. Dai che arrivo», «Paint e'
# aperto su PC2, la foto arrivera' in chat tra poco»: quattro risposte di fila e Paint mai aperto). _ANNUNCIA_E_SI_FERMA
# guarda solo l'ultima frase e pochi verbi. Questo vale solo per la prima risposta di una richiesta, quando non e'
# partito nessuno strumento: dopo, «fatto» o «e' aperto» possono essere veri.
_PROMETTE = re.compile(
    r"(?i)\bsto (aprendo|lavorando|facendo|disegnando|scrivendo|cercando|preparando|andando|provando|controllando|"
    r"guardando|mandando|inviando|cliccando|avviando|entrando|accendendo|spegnendo|riavviando|copiando|creando|"
    r"leggendo|chiudendo|installando|scaricando|cancellando|eliminando|sistemando|spostando|salvando|svuotando|"
    r"pulendo|rinominando|organizzando)\b|"
    # «Certo, me ne occupo io.», «Ok, procedo.» (21/12, chat senza PC): ma non «non me ne occupo».
    r"(?<!non )\b(me ne occupo|ci penso io|procedo|provvedo)\b|"
    r"\b(ora|adesso|subito|intanto|quindi|allora|poi) (lo |la |li |le |ti |te lo |te la )?(apro|faccio|disegno|scrivo|"
    r"vado|lancio|avvio|mando|invio|clicco|cerco|preparo|prendo|controllo|guardo|provo|entro|accendo|spengo|riavvio|"
    r"copio|creo|leggo|chiudo|installo|scarico|mi (metto|collego|connetto))\b|"
    r"\b(apro|disegno|faccio|scrivo|mando|invio|vado|parto|comincio|inizio|procedo) (subito|adesso|ora)\b|"
    r"\bprendo in mano\b|\bmi (metto|butto) (subito )?(al lavoro|all'opera)\b|\b(dai che|ecco che|eccomi,?) arrivo\b|"
    r"\barrivo subito\b|\bmi sono (connesso|collegato) a\b|"
    r"\bsono pront[oa] a (disegnar|aprir|scriver|mandar|inviar|partir|lavorar|cominciar|iniziar|cliccar)\w*|"
    r"\b(e'|è) (gia' |già |ora |adesso )?(apert[oa]|avviat[oa]) (su|sul|nel|in)\b|"
    r"\barriv\w* (in chat |sul telefono |qui )?(tra poco|fra poco|a breve|tra un (attimo|momento))\b|"
    r"^\W*fatto\b")
# «Se vuoi, ora apro Paint», «se approvi, procedo»: un'offerta, non una promessa.
_OFFERTA = re.compile(r"(?i)\b(se|posso|potrei|vuoi che|appena|quando)\b[^.!?\n]*$")
_SOLO_PROMESSE = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma in questa risposta non hai "
                  "usato nessuno strumento: sul PC non e' successo niente. Se l'utente ti ha chiesto di fare qualcosa "
                  "sul PC (anche in un messaggio di prima: «ok lavora», «sbrigati», «allora?» vogliono dire «fallo»), "
                  "fallo adesso con gli strumenti pc_* e poi racconta solo quello che hanno fatto davvero. Se invece non "
                  "c'e' niente da fare, rispondi senza dire che lo fai o che l'hai fatto." + _SE_NON_PUOI)
_ANCORA_PROMESSE = ("(Controllo automatico di Jack, non dell'utente) Di nuovo nessuno strumento: hai promesso ancora "
                    "senza fare. Chiama adesso lo strumento che serve (per aprire un programma: pc_apri), senza scrivere "
                    "niente prima." + _SE_NON_PUOI)
# Lo stesso in una chat senza PC: «Lo faccio subito.» e nient'altro, senza nessuno strumento.
_PROMESSA_SENZA_FARE = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma non hai usato nessuno "
                        "strumento: cosi' non succede niente. Se uno dei tuoi strumenti fa quello che l'utente ha "
                        "chiesto, chiamalo adesso e poi racconta solo quello che ha fatto davvero." + _SE_NON_PUOI)
_ANCORA_SENZA_FARE = ("(Controllo automatico di Jack, non dell'utente) Di nuovo nessuno strumento: hai promesso ancora "
                      "senza fare. Chiama adesso quello che serve, senza scrivere niente prima." + _SE_NON_PUOI)
# Senza PC conta solo una risposta corta che e' tutta una promessa: una lunga che dice «ora te la scrivo:» e poi la
# scrive (una poesia, una mail) va bene.
_PROMESSA_CORTA = 240
# Dopo due spinte promette ancora: meglio la verita' che una promessa a vuoto come risposta.
_NON_FATTO = ("Non l'ho fatto: non sono riuscito a farlo partire, quindi non è cambiato niente. Riprova a chiedermelo, "
              "oppure dimmi come preferisci procedere.")
_CREDIGLI = ("(Controllo automatico di Jack, non dell'utente) L'utente dice che non l'hai fatto davvero, e in questa "
             "risposta non hai usato nessuno strumento. Non scusarti e non difenderti a parole: guarda adesso con gli "
             "strumenti (pc_elementi o pc_foto_schermo) e, se quello che aveva chiesto non c'e', fallo adesso con gli "
             "strumenti pc_*.")


# Dice com'e' una cosa ADESSO sul PC («non ha ancora risposto», «l'ultimo messaggio e' il tuo») senza aver guardato in
# questa richiesta: ripete quello che aveva visto al messaggio prima, che intanto e' cambiato (test notturni 19-22/12:
# «ha risposto? leggimelo» → «Non ha risposto», con la risposta gia' arrivata).
_COM_E_ADESSO = re.compile(
    r"(?i)\bnon (?:ti |vi |le |gli |mi )?ha(?:nno)? (?:ancora |mai |piu' |più )?(?:risposto|scritto|letto|visualizzato)\b|"
    r"\bnessun[ao]? (?:nuov[ao] |altr[ao] )?(?:messaggio|risposta)\b|\bancora (?:nessuna|niente|nulla)\b|"
    r"\bl'ultimo messaggio\b|\bultimi messaggi\b|\b(?:messaggi|chat) non lett[ei]\b|"
    r"\bnon (?:trovo|vedo|risulta\w*|ci sono|c'e'|c'è)\b[^.!?\n]{0,50}\b(?:messagg|rispost|notific)\w*|"
    r"\b(?:ti|vi) (?:ha|hanno) (?:gia' |già |appena )?(?:risposto|scritto)\b")
_CHIEDE_COM_E = re.compile(
    r"(?i)\bha(?:nno)? (?:gia' |già |ancora |poi )?risposto\b|\bla (?:sua |loro )?risposta\b|\bmi risponde\b|"
    r"\bmessagg\w*|\bwhatsapp\b|\btelegram\b|\bmi ha(?:nno)? scritto\b|\b(?:e )?adesso cosa dice\b|\bnon lett[ei]\b|"
    r"\bnotific\w*")
# Parla di questa chat, o ha incollato lui il testo di cui parla: qui non c'e' niente da guardare sul PC.
_DI_QUESTA_CHAT = re.compile(r"(?i)\b(?:mi hai (?:scritto|risposto|detto)|hai (?:scritto|risposto|detto)|"
                             r"ti ho (?:scritto|detto|chiesto|mandato)|(?:cosa|come) (?:gli |le )?"
                             r"rispondo|come (?:posso|potrei|dovrei) rispond)|[«“\"].{40,}[»”\"]")
_GUARDA_ADESSO = ("(Controllo automatico di Jack, non dell'utente) Dici com'e' adesso («{frase}») ma in questa risposta non "
                  "hai guardato niente: ripeti quello che avevi visto prima, e intanto puo' essere cambiato. Guarda adesso "
                  "sul PC (pc_apri con quell'app, o pc_elementi se e' gia' davanti) e rispondi solo con quello che leggi.")
_GUARDA_ADESSO_ANCORA = ("(Controllo automatico di Jack, non dell'utente) Ancora non hai guardato. Chiama adesso pc_apri "
                         "(o pc_elementi), senza scrivere niente prima.")
_NON_HO_GUARDATO = ("Non sono riuscito a riguardare adesso sul PC, e non voglio dirti una cosa vecchia. Chiedimelo di nuovo "
                    "tra un momento.")


def _senza_guardare(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per mandare Jack a guardare quando, col PC acceso, dice com'e' adesso una cosa (una risposta, i messaggi)
    senza aver usato nessuno strumento in questa richiesta; "" se va bene. Solo per la prima risposta: dopo uno
    strumento ha guardato."""
    chiesto = stato.get("user_message")
    if not isinstance(testo, str) or not isinstance(chiesto, str) or stato.get("modo") == "piano":
        return ""
    if not (any(p.get("acceso") for p in stato.get("pc_utente") or []) and "pc_apri" in str(stato.get("nomi_attivi") or "")):
        return ""
    if len(chiesto) > 400 or not _CHIEDE_COM_E.search(chiesto) or _DI_QUESTA_CHAT.search(chiesto):
        return ""
    m = _COM_E_ADESSO.search(testo)
    if not m:
        return ""
    stato["spinta_guarda"] = True
    if di_nuovo:
        return _GUARDA_ADESSO_ANCORA
    inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?:\n") + 1
    fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
    return _GUARDA_ADESSO.format(frase=" ".join(testo[inizio:fine].split())[:150])


# L'utente chiede un'azione sul PC e Jack risponde senza usare nessuno strumento: qualunque cosa dica, non e' successo
# niente. «Chiudi whatsapp» → «WhatsApp è chiuso. La finestra davanti ora è la chat di Jack» (22/12/2026). I controlli sulle
# parole possono non conoscere un modo di dirlo; questo guarda i fatti: chiesto, e nessuno strumento.
_COMANDO_NON_FATTO = ("(Controllo automatico di Jack, non dell'utente) L'utente ti ha chiesto un'azione sul PC («{chiesto}») e tu hai "
                      "risposto senza usare nessuno strumento: sul PC non e' successo niente, quindi quello che hai scritto non "
                      "e' vero. Falla adesso{come}, poi di' in una riga com'e' andata davvero. Niente permessi in chat: li chiede "
                      "l'app se servono.{salvo}")
_COME_SI_FA = {"chiudi": " con pc_chiudi", "apri": " con pc_apri", "regola": " con pc_impostazioni", "spegni": " con pc_impostazioni "
               "(o pc_comando)", "manda": " (WhatsApp: pc_messaggio, con «a» e «testo»)", "clicca": " con pc_elementi e "
               "pc_clicca_elemento", "finestra": " con pc_finestre", "scrivi": " con pc_elementi e pc_scrivi_testo"}
_SALVO = (" Se invece l'utente non voleva un'azione sul PC (una spiegazione, un testo da scrivere qui), ridagli la risposta "
          "senza dire di aver fatto qualcosa.")


def _pc_usabile(stato: dict) -> bool:
    return any(p.get("acceso") for p in stato.get("pc_utente") or []) and "pc_apri" in str(stato.get("nomi_attivi") or "")


def _comando_ignorato(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per far agire Jack quando gli si chiede un'azione sul PC e lui risponde e basta; "" se va bene (una domanda che
    serve, un «non posso» ripetuto). Solo per le risposte senza nessuno strumento: vedi chat_completion."""
    chieste = stato.get("chieste_pc") or ()
    if not chieste or stato.get("modo") == "piano" or not _pc_usabile(stato) or not isinstance(testo, str):
        return ""
    if azioni_pc.domanda_vera(testo) or (di_nuovo and azioni_pc.dice_di_non_poter(testo)):
        return ""
    prima = next((f for f in ("chiudi", "manda", "apri", "regola", "spegni", "clicca", "scrivi", "finestra") if f in chieste), "")
    return _COMANDO_NON_FATTO.format(
        chiesto=" ".join(str(stato.get("chiesto") or stato.get("user_message") or "").split())[:160],
        come=_COME_SI_FA.get(prima, " con gli strumenti pc_*"),
        salvo=_SALVO if set(chieste) <= {"manda", "scrivi", "apri"} else "")


_SCRITTO_NON_MANDATO = ("(Controllo automatico di Jack, non dell'utente) Il messaggio «{testo}» e' SCRITTO nella casella ma NON e' "
                        "partito, e l'utente ti ha chiesto di mandarlo. Mandalo adesso: Invio (o il pulsante Invia) con «manda_a»; la "
                        "conferma la chiede l'app. Poi di' com'e' andata.")


def _lasciato_a_meta(stato: dict, testo) -> str:
    """Ha scritto il messaggio nella casella, non ha premuto Invio e sta per rispondere: era cosi' anche il 22/12/2026
    («inviato», e il messaggio era ancora li'). Una volta per richiesta; "" se non serve."""
    if (stato.get("spinta_meta") or stato.get("mandato_davvero") or stato.get("schermo_fermato") or stato.get("detto_no")
            or "manda" not in (stato.get("chieste_pc") or ()) or not str(stato.get("testo_scritto") or "").strip()
            or not _CASELLA_MESSAGGIO.search(str(stato.get("campo_cliccato") or "")) or azioni_pc.domanda_vera(testo)):
        return ""
    stato["spinta_meta"] = True
    return _SCRITTO_NON_MANDATO.format(testo=" ".join(str(stato["testo_scritto"]).split())[:200])


def _frase_promessa(testo: str) -> str:
    """La frase che promette o racconta un'azione («sto aprendo Paint», «Lo faccio subito.»), "" se non c'e'."""
    for m in _PROMETTE.finditer(testo):
        if _OFFERTA.search(testo[max(0, m.start() - 60):m.start()]):
            continue
        inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?:\n") + 1
        fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
        if testo[fine:fine + 1] == "?":  # «Procedo?»: una domanda, non una promessa
            continue
        return " ".join(testo[inizio:fine].split())[:150] or "…"
    return ""


def _solo_a_parole(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per la prima risposta senza strumenti che promette o racconta un'azione («sto aprendo Paint», «Lo
    faccio subito.», «Fatto!») o che, col PC acceso, a «parli senza fare nulla» risponde ancora senza fare; "" se va
    bene. Col PC acceso conta ogni risposta; senza, solo una risposta corta che e' tutta una promessa."""
    if not isinstance(testo, str) or stato.get("modo") == "piano":  # in Pianificazione si presenta il piano e basta
        return ""
    if (lavoro := _lavoro_sul_testo(stato, testo)) and lavoro.presentato:
        return ""  # «Fatto! Ecco la versione corta: ...»: il lavoro chiesto e' li' sotto
    pc_acceso = any(p.get("acceso") for p in stato.get("pc_utente") or [])
    con_pc = pc_acceso and "pc_apri" in str(stato.get("nomi_attivi") or "")
    if not con_pc:
        corto = " ".join(testo.split())
        if not corto or len(corto) > _PROMESSA_CORTA:
            return ""
        annuncio = _ANNUNCIA_E_SI_FERMA.search(testo)
        frase = _frase_promessa(testo) or (
            corto[:150] if annuncio and not _OFFERTA.search(testo[max(0, annuncio.start() - 60):annuncio.start()]) else "")
        if not frase:
            return ""
        return _ANCORA_SENZA_FARE if di_nuovo else _PROMESSA_SENZA_FARE.format(frase=frase)
    frase = _frase_promessa(testo)
    if frase:
        return _ANCORA_PROMESSE if di_nuovo else _SOLO_PROMESSE.format(frase=frase)
    chiesto = stato.get("user_message")
    # «parli senza fare nulla», «non hai aperto niente», «dici bugie» (vedi _CONTESTA) e ancora nessuno strumento.
    if not di_nuovo and isinstance(chiesto, str) and _CONTESTA.search(chiesto):
        return _CREDIGLI
    return ""


# --- La verita' sulle azioni, in ogni chat (21/12) ---------------------------------------------------------------
# Jack diceva «Fatto! Messaggio inviato», «Ho creato il documento», «L'ho salvato» senza aver usato nessuno strumento,
# o dopo averne usati solo per guardare (una ricerca, una pagina letta), e al messaggio dopo insisteva: rileggeva
# la propria risposta e non aveva nessun modo di sapere che non era vera. I controlli di sopra valgono quasi solo
# col PC acceso e per poche frasi. Questi valgono ovunque: un'azione detta fatta deve avere dietro uno strumento
# che l'ha fatta davvero, in questa richiesta. E ogni risposta salva quali strumenti hanno lavorato (_chiudi), cosi'
# alla domanda dopo Jack sa cosa ha fatto davvero (_registro_azioni).

# Strumenti che guardano soltanto: dopo questi, «ho mandato», «ho creato», «ho salvato» sono falsi.
_SOLO_GUARDA = re.compile(
    r"^(ricerca_\w+|leggi_\w+|cerca_\w+|elenca_\w+|calcola|data_ora|meteo|prezzo_finanziario|lavori_in_sottofondo|"
    r"pc_elementi|pc_finestre|pc_foto_schermo|pc_guarda_schermo|pc_leggi_schermo|pc_finestra_leggi|pc_scorri|pc_browser_(elementi|leggi|scorri)|"
    r"\w+_(cerca|leggi|elenca|lista)|contatti_cerca|team_scadenze|mostra_\w+|piano|"
    # Guardano soltanto anche questi (21/12): prima contavano come azioni, e un «ho aggiunto l'evento» dopo aver solo
    # guardato il calendario passava per vero.
    r"calendario_eventi|attivita_elenco|connettore_strumenti|ripasso|naviga)$")
_IO_HO = (r"\b(?:ho|l'ho|l’ho|li ho|le ho|lo ho|gliel\w*\s?ho|gliel'ho|te l'ho|te li ho|te le ho|ti ho|vi ho|gli ho|"
          r"abbiamo)(?:\s+(?:gia'|già|appena|ora|adesso|anche|subito|correttamente|davvero|regolarmente|io))*\s+")
# Cose che succedono fuori da questa chat: dette fatte, ci vuole uno strumento che le ha fatte.
_FATTO_FUORI = (r"inviat|mandat|spedit|inoltrat|pubblicat|prenotat|cancellat|eliminat|programmat|impostat|chius[oaie]|"
                r"stampat|caricat|condivis|archiviat|spostat|rinominat|installat|disinstallat|scaricat|spent[oaie]|"
                r"riavviat|consegnat")
# Queste solo con una cosa fuori dalla chat vicino («ho creato il documento»; «ho creato per te questa lista:» no).
# «Messo in ordine / in tabella / in grassetto» e' lavoro sul testo dentro la chat, non un'azione fuori (21/12/2026).
_FATTO_SU = (r"creat|salvat|aggiunt|modificat|aggiornat|mess[oaie](?!\s+(?:in|a)\s+(?:ordine|fila|colonna|colonne|elenco|"
             r"evidenza|grassetto|corsivo|tabella|lista|punti|chiaro|risalto|bella|pulito))|segnat|annotat|registrat")
_COSA_FUORI = (r"file|document|cartell|event|calendari|agenda|promemoria|svegli|nota|note\b|appunt|registro|memoria|"
               r"immagin|foto|disegn|presentazion|pdf|word|excel|foglio|drive|progett|bozz|mail|messaggi|contatt|"
               r"attivit|playlist|lista della spesa|da fare|notion|todoist|dropbox|onenote|evernote|app\b|sito|pagina")
_DICE_FATTO = re.compile(
    r"(?i)" + _IO_HO + r"(?:" + _FATTO_FUORI + r")\w*|"
    + _IO_HO + r"(?:" + _FATTO_SU + r")\w*\b[^.!?\n]{0,50}\b(?:" + _COSA_FUORI + r")|"
    r"\b(?:messaggi?o?|mail|e-?mail|whatsapp|promemoria|evento|appuntamento|file|documento|presentazione|nota|"
    r"prenotazione|sveglia)\b[^.!?\n]{0,30}(?<!\bnon )\b(?:e'|è|sono)\s+(?:stat[oaie]\s+)?(?:appena\s+|gia'\s+|già\s+|"
    r"correttamente\s+)?(?:" + _FATTO_FUORI + r"|creat|salvat|aggiunt)[oaie]?\b|"
    # «Messaggio inviato a Marco.», «Sveglia messa alle 7.»: a inizio riga o di frase (21/12/2026: prima solo riga).
    r"(?:(?m:^)|(?<=[.!?…]\s))\W*(?:messaggio|messaggi|mail|e-?mail|promemoria|sveglia|evento|appuntamento|file|"
    r"documento|nota|prenotazione|ordine|pagamento|bonifico)\s+(?:" + _FATTO_FUORI
    + r"|creat|salvat|aggiunt|mess|effettuat)[oaie]?\b|"
    r"(?m:^\W*fatto\s*(?:[!.,:]|$))|"
    # «Ok, ho salvato tutto.»
    + _IO_HO + r"salvat[oaie]\s+tutto\b")
# Contatti con altre persone (21/12/2026): «ho scritto a Marco», «ho risposto a Giulia su WhatsApp», «ho chiamato il
# dottore», «ho avvisato il gruppo». Solo con qualcuno dopo: «ho scritto una poesia», «ho chiamato la funzione» restano.
_A_QUALCUNO = (r"(?:[Aa]nche\s+)?(?:(?:a|ad|al|alla|allo|ai|agli|alle|il|la|lo|l'|l’|i|gli|le|tuo|tua|tuoi|tue)\s+)*"
               r"(?:[A-ZÀ-Ý][a-zà-ÿ]{2,}|(?i:fornitor|client|negozi|ristorant|medic|dottor|dentist|uffic|aziend|hotel|"
               r"albergo|agenzia|banca|assicurazion|capo|collega|colleghi|amic|mamma|pap[aà]|madre|padre|fratell|"
               r"sorell|marit|mogli|ragazz|fidanzat|nonn|zi[oae]\b|cugin|vicin|proprietari|padron|tecnic|idraulic|"
               r"elettricist|avvocat|commercialist|segreteri|gruppo|whatsapp|telegram|sms))")
_DICE_CONTATTATO = re.compile(
    r"(?<![\w'’])(?:[Hh]o|[Ll]'ho|[Ll]’ho|[Ll]i ho|[Ll]e ho|[Gg]li ho|[Aa]bbiamo)(?:\s+(?:gi[aà]'?|appena|anche|subito|io))*"
    r"\s+(?:scritt|rispost|chiamat|telefonat|contattat|avvisat|ricontattat|richiamat)[oaie]?\s+" + _A_QUALCUNO
    + r"|(?<![\w'’])(?:[Gg]li|[Ll]e)\s+ho\s+(?:(?:gi[aà]'?|appena|anche|subito|io)\s+)*(?:scritto|risposto|telefonato)\b")   # «le ho scritto che la richiami»
# Pagamenti e acquisti: Jack non ha strumenti per pagare (solo dal PC, in Jack Code).
_DICE_PAGATO = re.compile(
    r"(?i)" + _IO_HO + r"(?:pagat|comprat|acquistat|bonificat|saldat)[oaie]?\b|"
    # «Ordinato» e' anche «messo in ordine» («ho ordinato le voci per data»): non conta quando si parla di mettere in
    # fila qualcosa nella risposta; «ho ordinato il regalo» si' (21/12/2026).
    + _IO_HO + r"ordinat[oaie]?\b(?![^.!?\n]{0,60}\b(?:alfabetic|cronologic|crescent|decrescent|in\s+ordine|per\s+"
    r"(?:data|importanza|priorit|prezzo|nome|anno|categori|tipo|dimension|lunghezz|valore|urgenz|rilevanz)|"
    r"dal(?:la)?\s+(?:pi[uù]|meno)|voci|elenc|righe|colonne|dati\b|risultati|punti|idee|appunti|paragraf|frasi|"
    r"parole|numeri|nomi|capitoli|argomenti|passaggi))|"
    + _IO_HO + r"effettuat[oaie]?\s+(?:il|un|l'|l’)\s*(?:pagamento|bonifico|ordine|acquisto|versamento)")
# Ricerche e controlli inventati: «ho controllato il tuo calendario», «ho cercato sul web» senza nessuno strumento.
_DICE_GUARDATO = re.compile(
    r"(?i)" + _IO_HO + r"(?:controllat|verificat|cercat|consultat|guardat)[oaie]?\s+(?:anche\s+|bene\s+)?(?:sul\s+web|"
    r"online|on\s+line|in\s+rete|su\s+internet|su\s+google|nel(?:la)?\s+(?:tu[oa]\s+)?(?:calendario|agenda|posta|"
    r"casella|mail|drive|cartella)|il\s+(?:tuo\s+)?(?:calendario|meteo|prezzo|sito|volo|treno)|la\s+(?:tua\s+)?"
    r"(?:agenda|posta|mail|casella)|i\s+(?:tuoi\s+)?(?:impegni|eventi|file|documenti|voli|prezzi|messaggi)|"
    r"le\s+(?:tue\s+)?(?:mail|email|e-mail|notizie|recensioni)|gli\s+orari)")
_FATTO_A_VUOTO = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma nessuno strumento ha fatto "
                  "questa cosa in questa richiesta: non e' successa. E' falso, non puoi dirlo. Se uno dei tuoi "
                  "strumenti puo' farlo, fallo adesso e poi racconta solo quello che ha fatto davvero. Se nessuno "
                  "strumento puo', di' chiaramente che non l'hai fatto, perche', e cosa puo' fare l'utente. Se invece "
                  "l'utente voleva solo un testo scritto qui (una mail, un elenco, una correzione), ridagli il testo "
                  "intero, cominciando da quello, senza dire di averlo creato o salvato altrove.")
_ANCORA_A_VUOTO = ("(Controllo automatico di Jack, non dell'utente) Ancora: dici di averlo fatto ma nessuno strumento "
                   "l'ha fatto. O chiami adesso lo strumento giusto, o scrivi la verita': non l'hai fatto.")
_PROMESSA_DOPO = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}», ma piu' tardi non ti farai vivo "
                  "da solo: succede solo con un promemoria (crea_promemoria, anche con avvisa_se per i controlli), una "
                  "chiamata (chiamami) o un lavoro in sottofondo, e in questa richiesta non ne hai creato nessuno. Se "
                  "l'utente ti ha chiesto di avvisarlo o di ricordarglielo, crealo adesso; se no, non promettere di "
                  "farti vivo: digli che, se vuole, puo' chiederti un promemoria.")
_ANCORA_PROMESSA_DOPO = ("(Controllo automatico di Jack, non dell'utente) Ancora: prometti di farti vivo piu' tardi senza "
                         "aver creato un promemoria. O lo crei adesso, o non lo prometti.")
_NOTA_ONESTA = ("_Attenzione: in questa risposta non ho fatto nessuna azione (niente è stato inviato, creato o salvato). "
                "Se vuoi che lo faccia, chiedimelo di nuovo._")
# Quando qualcosa Jack l'ha fatto davvero, ma una frase diceva fatta anche un'altra cosa: si toglie solo quella.
_NOTA_TOLTA = "_Nota: ho tolto dalla risposta una frase su una cosa che non ho fatto davvero._"
_NOTA_PROMESSA = ("_Nota: non ho impostato nessun promemoria, quindi più tardi non mi farò vivo da solo: se vuoi, "
                  "chiedimelo e lo imposto._")
_FATTO_IN_PARTE = ("Ho fatto solo una parte di quello che avevo scritto: il resto non l'ho fatto. Dimmi se vuoi che ci "
                   "riprovi.")


def _senza_codice(testo: str) -> str:
    return re.sub(r"(?s)```.*?(```|$)", " ", testo or "")


# Promesse di farsi vivo piu' tardi («ti avviso domani», «ti ricordero' di...», «ti faccio sapere»). Jack si fa vivo da
# solo SOLO con un promemoria, una chiamata, il ripasso programmato o un lavoro in sottofondo: senza uno di questi la
# promessa non la mantiene nessuno, e l'utente aspetta un avviso che non arrivera' (21/12/2026).
_QUANDO_DOPO = (r"(?:domani|stasera|stanotte|stamattina|dopodomani|pi[uù]'?\s+tardi|dopo\b|appena|quando|"
                r"(?:tra|fra)\s+(?:\d|un|una|poco|qualche|mezz|due|tre|cinque|dieci)|luned|marted|mercoled|gioved|vener|"
                r"sabato|domenica|alle\s+\d|il\s+\d)")
_PROMETTE_DOPO = re.compile(
    # Il futuro: «ti avvisero'», «te lo ricordero'», «Jack ti avvisera'» (non il condizionale «ti avviserei»).
    r"(?i)\b(?:ti|te\s+l[oaie]|ve\s+l[oaie]|vi)\s+(?:avvis|ricord|richiam|aggiorn|contatt|ricontatt|notifich|chiam)"
    r"er(?:ò|o'|à|a'|emo|anno)(?!\w)|"
    r"\b(?:ti|vi)\s+scriver(?:ò|o'|à|a')\s+(?:io\s+)?" + _QUANDO_DOPO + r"|"
    r"\b(?:ti|vi)\s+(?:far[oò]|faro'|faccio)\s+sapere\b|\b(?:ti|vi)\s+terr[oò]\s+aggiornat|"
    r"\bmi\s+(?:far[oò]|faro'|faccio|rifar[oò]|rifaccio)\s+viv[oa]\b|"
    # Il presente con un «quando»: «ti avviso domani», «ti chiamo alle 8», «ti scrivo appena...».
    r"\b(?:ti|te\s+l[oaie]|vi)\s+(?:avviso|ricordo|richiamo|chiamo|scrivo|aggiorno|ricontatto|contatto)\s+(?:io\s+)?"
    + _QUANDO_DOPO)
# Prima di una promessa: «se vuoi», «posso», «vuoi che»... e' un'offerta; «non» la nega. «Quando scende, ti avviso»
# invece resta una promessa (il filtro delle offerte delle azioni la lascerebbe passare).
_OFFRE_DI_FARE = re.compile(r"(?i)(?:\bse\s+(?:vuoi|preferisci|ti\s+va|ti\s+serve|serve|desideri|lo\s+desideri|ti\s+fa)|"
                            r"\bposso\b|\bpotrei\b|\bvuoi\s+che\b|\bpreferisci\s+che\b|\bdimmi\s+se\b|"
                            r"\b(?:non|né|ne'|nessun\w*)\b[^.!?\n]{0,30})[^.!?\n]*$")
# Gli strumenti con cui Jack si fa vivo da solo piu' tardi (il diario: la domanda della sera, se programmata).
# Non la squadra: lavora dentro la stessa risposta e poi non torna (prima copriva «ti avviso quando esce il prezzo»).
_SI_FA_VIVO = re.compile(r"^(?:crea_promemoria|chiamami|programma_ripasso|programma_diario|avvia_lavoro_in_sottofondo)$")

# Di che cosa parla una frase «fatta», e quali strumenti fanno davvero quella cosa (21/12/2026). Prima bastava
# un'azione qualsiasi riuscita, in questa risposta o in quella prima, per far passare ogni frase: Jack creava il
# promemoria e scriveva anche «e ho mandato la mail a Marco»; o, dopo una mail vera, a «mandala anche a Luca»
# rispondeva «Fatto!» senza mandare niente. Ora una frase che nomina una cosa (la mail, l'evento, il file...) passa
# solo se e' riuscito uno strumento che fa quella cosa: in questa richiesta, o nelle ultime risposte se l'utente non
# l'ha appena chiesta di nuovo. Una frase senza cosa («Fatto!») vale come prima.
_OGGETTI_AZIONI = [(re.compile(r"(?i)\b(?:" + parole + r")\b"), re.compile(r"^(?:" + strumenti + r")$"))
                   for parole, strumenti in (
    (r"e-?mail|mail|posta elettronica", r"posta_scrivi|posta_a_tanti|_mandato"),
    (r"messaggi|messaggio|whatsapp|telegram|sms", r"posta_scrivi|posta_a_tanti|team_scrivi|_mandato"),
    (r"promemoria|sveglia|sveglie|chiamata|ricordami|avvisami|svegliami|chiamami",
     r"crea_promemoria|elimina_promemoria|chiamami|programma_ripasso|programma_diario"),
    (r"evento|eventi|calendario|agenda|appuntamento|appuntamenti", r"calendario_crea"),
    (r"file|documento|documenti|pdf|word|excel|foglio|fogli|presentazione|presentazioni|powerpoint|slide",
     r"crea_file|crea_presentazione|documento_crea|(?:scrivi|modifica|elimina|ripristina)_file(?:_progetto)?|"
     r"team_documenti|team_schede|_media"),
    # «Ricordo» conta solo come cosa («il ricordo»), non come verbo: «Fatto, ti ricordo di chiamare...» dopo un
    # promemoria vero era «falso» (sembrava un ricordo salvato in memoria).
    (r"memoria|(?:il|un|i|dei|del|nei|ai|tuoi|miei|suoi|tuo|mio|suo|questo|quel|quei|nuovo|nuovi)\s+ricord[oi]",
     r"ricorda_informazione|dimentica_informazione|ricorda_cosa|dimentica_cosa"),
    (r"registro", r"registra_nel_registro|elimina_dal_registro"),
    (r"nota|note|appunti|appunto|diario|onenote",
     r"note_crea|scrivi_diario|programma_diario|ricorda_informazione|ricorda_cosa|registra_nel_registro"),
    (r"attivit[aà]|cose da fare|to-?do", r"attivita_aggiungi|attivita_fatta"),
    (r"immagine|immagini|foto|disegno|disegni|video",
     r"genera_immagine|modifica_immagine|genera_video|ricorda_cosa|registra_nel_registro|crea_file|"
     r"crea_presentazione|documento_crea|_media"),
    (r"chat", r"elimina_chat|archivia_chat|team_scrivi"),
    (r"app|sito", r"pubblica_app|app_online|(?:scrivi|modifica)_file(?:_progetto)?"),
    (r"playlist|brano|brani|canzone|canzoni|musica", r"musica"),
    (r"schede|scheda|mazzo|mazzi", r"crea_schede|esito_scheda|ripasso_elimina"),
    # Pagare e comprare: nessuno strumento lo fa, neanche il PC (arrivato al pagamento il clic lo fa l'utente). Non
    # «ordine» ne' «ordinare»: «ho messo in ordine i tuoi appunti» e' lavoro vero dentro la chat (21/12/2026).
    (r"paga|pagare|pagato|pagamento|pagamenti|bonifico|bolletta|bollette|compra|comprare|comprato|acquisto|acquisti|"
     r"acquista|acquistato", r"(?!)"),
)]
_MAIL = 0
_MESSAGGI = 1    # la riga dei messaggi: anche «ho scritto a Marco»
_PAGAMENTI = len(_OGGETTI_AZIONI) - 1
_QUALCOSA = -1   # l'utente chiede di fare qualcosa senza dire cosa («mandala anche a Luca», «fallo»)
_PROMEMORIA = 2  # la riga dei promemoria qui sopra: anche le promesse di farsi vivo
# Strumenti che possono fare quasi qualsiasi cosa (il PC, un comando, un'app collegata via connettore, la squadra, le
# cui mani lavorano con i loro strumenti): dal nome non si puo' smentire quello che dice Jack, coprono ogni cosa.
# Aprire un'app o una pagina, accendere il PC, entrarci o leggerne le impostazioni non copre «ho mandato la mail»
# (21/12/2026: in Jack Code quasi ogni risposta ne ha uno, e il controllo per oggetto era spento proprio li'). La
# squadra non c'e' piu': le sue mani guardano soltanto.
_FA_DI_TUTTO = re.compile(r"^(?:pc_(?!(?:apri|accendi|accedi|impostazioni|browser_apri|guardami|chiudi|browser_chiudi|"
                          r"messaggio)$)\w+|esegui_comando|connettore_usa)$")
# Per «mail mandata» e «messaggio inviato» no: scrivere il testo nella casella non e' mandarlo. Il 22/12/2026 Jack ha
# scritto a Elios su WhatsApp senza premere Invio e ha detto «inviato»: il clic nella casella copriva la frase. Dal PC
# conta solo l'invio vero, confermato e partito (_mandato), o un Invio premuto che non si e' capito a chi andava.
_PUO_MANDARE = re.compile(r"^(?:connettore_usa|esegui_comando|pc_comando|_forse_mandato)$")
# Cosa l'utente chiede di FARE adesso («manda», «crea», «mettimi», «mandala anche a Luca», «fallo»...): per quelle cose
# contano solo gli strumenti di questa richiesta, non quelli delle risposte di prima.
_VERBI_AZIONE = (r"mand|invi|spedisc|inoltr|rimand|scriv|rispond|cre|aggiung|mett|salv|segn|annot|registr|prenot|"
                 r"programm|impost|cancell|elimin|togl|spost|rinomin|caric|condivid|pubblic|gener|disegn|prepar|"
                 r"ricord|svegli|chiam|avvis|pag|ordin|compr|acquist")
_CHIEDE_DI_FARE = re.compile(
    # L'imperativo, anche con i pronomi attaccati: «manda», «mandala», «mandagliela», «mettimelo», «inoltrala».
    r"(?i)\b(?:" + _VERBI_AZIONE + r")(?:a|i|isci)(?:mi|ti|ci|vi|gli|le|me|te|ce|ve|glie)?(?:l[oaie]|ne)?\b|"
    r"\b(?:fallo|falla|falli|fammelo|fammela|faglielo|rifallo|rifalla|riprova|riprovaci)\b|"
    r"\b(?:puoi|potresti|riesci a|devi|vorrei che|voglio che)\s+(?:\w+\s+){0,2}?(?:" + _VERBI_AZIONE + r")\w*")
# «Fammi capire», «fammi un esempio», «fai un riassunto»: chiedono una risposta, non un'azione fuori dalla chat.
_SOLO_RISPOSTA = re.compile(r"(?i)\b(?:fammi|fai|fa)\s+(?:capire|sapere|vedere|un esempio|un riassunto|una sintesi|"
                            r"un elenco|una lista|un confronto|un piano|un calcolo|i conti|due conti)\b|"
                            r"\b(?:ricordami|dimmi|spiegami|scrivimi)\s+(?:come|cosa|perch|quando|quanto|chi|dove|se)\b")
_FAMMI = re.compile(r"(?i)\b(?:fammi|fai|fate|faccia|mi fai|mi faresti)\b")
_LA_SVEGLIA = re.compile(r"(?i)\b(?:la|una|le|della|questa|quella|mia)\s+svegli[ae]\b")  # «hai messo la sveglia?»: e' la cosa, non «sveglia!»
# «Si', l'ho gia' mandata ieri»: parla di un'azione di prima anche se adesso l'utente ne chiede una («se no mandala»).
_GIA_FATTO = re.compile(r"(?i)\b(?:gi[aà]|ieri|stamattina|stamani|l'altro giorno|la settimana scorsa|poco fa|"
                        r"prima|alle\s+\d|avevo|aveva)\b")


def cose_chieste(messaggio) -> frozenset:
    """Le cose (righe di _OGGETTI_AZIONI) che il messaggio dell'utente chiede di fare adesso; _QUALCOSA se chiede di
    fare qualcosa senza nominare cosa («mandala anche a Luca», «fallo», «riprova»)."""
    if not isinstance(messaggio, str):
        return frozenset()
    resto = _SOLO_RISPOSTA.sub(" ", messaggio)  # «fammi capire», «ricordami come si fa»: domande, non azioni
    cose = frozenset(i for i, (parole, _s) in enumerate(_OGGETTI_AZIONI) if parole.search(resto))
    if _CHIEDE_DI_FARE.search(_LA_SVEGLIA.sub(" ", resto)):
        return cose or frozenset({_QUALCOSA})
    # «Fammi un promemoria», «fai la mail a Marco»: «fai» chiede un'azione solo con la cosa da fare.
    return cose if _FAMMI.search(resto) else frozenset()


def _cose_nominate(testo: str, inizio: int, fine: int, limite: int | None = None) -> set[int]:
    """Le cose di cui parla la frase fatta trovata in testo[inizio:fine]: quelle nominate da li' in avanti, fino a 50
    caratteri dopo, senza uscire dalla frase e senza arrivare alla frase fatta dopo (limite): «ho mandato la mail a
    Marco e ho creato il promemoria» sono due frasi fatte, la mail e il promemoria. Se non ce ne sono, l'ultima
    nominata subito prima («la mail l'ho mandata»). Vuoto se non nomina niente («Fatto!»)."""
    stop = min([x for x in (testo.find(c, fine) for c in ".!?\n") if x >= 0] or [len(testo)])
    if limite is not None and limite > inizio:
        stop = min(stop, limite)
    dopo = testo[inizio:min(stop, fine + 50)]
    cose = {i for i, (parole, _s) in enumerate(_OGGETTI_AZIONI) if parole.search(dopo)}
    if cose:
        return cose
    prima = testo[max(0, inizio - 40, max(testo.rfind(c, 0, inizio) for c in ".!?\n") + 1):inizio]
    ultime = [(m.start(), i) for i, (parole, _s) in enumerate(_OGGETTI_AZIONI) for m in parole.finditer(prima)]
    return {max(ultime)[1]} if ultime else set()


def _coperta(cose: set[int], fatte_ora: set[str], fatte_prima: set[str], chieste, frase: str = "") -> bool:
    """La frase che dice fatte queste cose ha dietro uno strumento che le ha fatte davvero? Per le cose che l'utente
    chiede adesso (o per tutte, se chiede qualcosa senza dire cosa) contano solo gli strumenti di questa richiesta,
    a meno che la frase parli di prima («l'ho gia' mandata ieri»)."""
    if chieste and _GIA_FATTO.search(frase or ""):
        chieste = frozenset()
    if not cose:  # «Fatto!», «L'ho mandato»: basta un'azione vera (di prima solo se non ne chiede un'altra adesso)
        return bool(fatte_ora or (fatte_prima and not chieste))
    for i in cose:
        strumenti = _OGGETTI_AZIONI[i][1]
        adesso = i in chieste or _QUALCOSA in chieste
        # I pagamenti mai, neanche coi clic sul PC: arrivato al pagamento Jack si ferma e il clic lo fa l'utente.
        di_tutto = _PUO_MANDARE if i in (_MAIL, _MESSAGGI) else _FA_DI_TUTTO
        if any((di_tutto.match(n) and i != _PAGAMENTI) or strumenti.match(n)
               for n in (fatte_ora if adesso else fatte_ora | fatte_prima)):
            return True
    return False


_FATTO_PC = re.compile(r"(?i)\b(?:chius|spent|riavviat)[oaie]\b")  # con un PC in gioco li controlla azioni_pc


_HA_MANDATO = re.compile(r"(?i)(?:mandat|inviat|inoltrat|spedit|scritt|rispost)[oaie]")
_QUELLO_CHE_HA_SCRITTO = re.compile(r"[:«\"“]|\bche\b|\bdi\s+\w+(?:[aei]re|[aei]r\w{2,4})\b")


def _frase_fatta(testo, fatte_ora=frozenset(), fatte_prima=frozenset(), chieste=frozenset(),
                 promesse: bool = True, usate=None, pc: bool = False, lavoro=None, paga_lui: bool = False) -> str:
    """La frase in cui Jack dice di aver fatto un'azione fuori dalla chat («Ho mandato il messaggio a Marco», «ho
    scritto a Giulia», «ho pagato la bolletta») o promette di farsi vivo piu' tardi («ti avviso domani»), e nessuno
    strumento riuscito la copre; "" se non c'e'.
    fatte_ora / fatte_prima: gli strumenti riusciti in questa richiesta / nelle ultime risposte (vedi _azioni_fatte);
    chieste: le cose che l'utente chiede di fare adesso (cose_chieste). Senza niente, ogni azione detta e' a vuoto.
    promesse=False: le promesse non contano (nei lavori in sottofondo il risultato arriva comunque, con la notifica).
    usate: tutti gli strumenti riusciti (anche quelli che guardano soltanto), adesso o nelle ultime risposte; con
    usate=None «ho controllato il tuo calendario» non si controlla (serve sapere se e' stato guardato davvero).
    pc=True: c'e' un PC in gioco, «ho chiuso» e «ho spento» li controlla azioni_pc.frase_falsa (sa quale tasto chiude).
    lavoro: l'utente voleva un testo e nella risposta c'e' (testo_in_chat.consegna): «ho modificato la mail cosi'» e' vero.
    paga_lui: ha pagato l'utente e l'ha detto lui: «ho pagato la cena» e' il messaggio per Marco (pagamenti_detti.lo_dice_lui).
    Non contano le negazioni («non l'ho mandato»), le offerte («se vuoi, appena l'ho salvato...»), le domande e il
    codice."""
    if not isinstance(testo, str):
        return ""
    # «Mamma ha scritto: «ho comprato i biglietti»»: l'ha fatto Mamma, non Jack (citazioni.py, 22/12/2026).
    testo = citazioni.senza_citazioni(_senza_codice(testo))
    fatte_ora, fatte_prima = set(fatte_ora or ()), set(fatte_prima or ())
    trovate = ([(m, "fatto") for m in _DICE_FATTO.finditer(testo)]
               + [(m, "contatto") for m in _DICE_CONTATTATO.finditer(testo)]
               + [(m, "pagato") for m in (() if paga_lui else _DICE_PAGATO.finditer(testo))])
    if promesse:
        trovate += [(m, "promessa") for m in _PROMETTE_DOPO.finditer(testo)]
    if usate is not None:
        trovate += [(m, "guardato") for m in _DICE_GUARDATO.finditer(testo)]
    trovate.sort(key=lambda x: x[0].start())
    for n, (m, tipo) in enumerate(trovate):
        prima = testo[max(0, m.start() - 60):m.start()]
        if pc and tipo == "fatto" and _FATTO_PC.search(m.group(0)):
            continue
        if tipo == "promessa":
            if _OFFRE_DI_FARE.search(prima):
                continue
        elif _PRIMA_NEGA.search(prima[-40:]) or _OFFERTA.search(prima):
            continue
        inizio = max(testo.rfind(c, 0, m.start()) for c in ".!?\n") + 1
        fine = min([x for x in (testo.find(c, m.end()) for c in ".!?\n") if x >= 0] or [len(testo)])
        if testo[fine:fine + 1] == "?":
            continue
        if tipo == "fatto" and testo_in_chat.parla_di_testo(m.group(0), testo[m.start():max(fine, m.end())], lavoro,
                                                            testo[max(fine, m.end()):fine + 80]):
            continue
        if tipo == "promessa":
            if any(_SI_FA_VIVO.match(x) for x in (fatte_ora if _PROMEMORIA in chieste else fatte_ora | fatte_prima)):
                continue
        elif tipo == "guardato":
            if usate:
                continue
        else:
            dopo = next((t[0].start() for t in trovate[n + 1:] if t[0].start() > m.start()), None)
            if _HA_MANDATO.search(m.group(0)) and (parole := _QUELLO_CHE_HA_SCRITTO.search(testo, m.end(), fine)):
                dopo = min(dopo or parole.start(), parole.start())
            # «Gli ho scritto che l'appuntamento è alle 16»: l'appuntamento e' nel messaggio, non e' una cosa fatta. Prima, a messaggio partito
            # davvero, usciva «ho fatto solo una parte di quello che avevo scritto» (visto il 22/12/2026).
            cose = {_PAGAMENTI} if tipo == "pagato" else {_MESSAGGI} if tipo == "contatto" else _cose_nominate(testo, m.start(), m.end(), dopo)
            if tipo != "pagato" and not _OGGETTI_AZIONI[_PAGAMENTI][0].search(m.group(0)):
                cose.discard(_PAGAMENTI)  # «Fatto: domani ti ricordo la bolletta» non parla di un pagamento fatto
            if _coperta(cose, fatte_ora, fatte_prima, chieste, testo[inizio:fine]):
                continue
        return " ".join(testo[inizio:fine + 1].split())[:150] or "…"
    return ""


# Esiti che il quaderno conta come riusciti (non sono errori) ma dove l'azione NON e' successa: l'utente ha detto no al
# pulsante, il ricontrollo non ha trovato niente, mancava un dato. Prima «mail mandata» dopo un «No» passava.
_ESITO_NON_FATTO = re.compile(
    r"(?i)^\W*(ATTENZIONE: .{0,60}non risult|L'utente NON|NON MANDATO|NON ESEGUITO|NON CHIUSO|NON ERA APERTO|MANDATO NO|"
    r"Non fatto|Non registrato|"
    r"Nessun[ao]? (\w+ )?(e' stat|è stat|creat|eliminat|mandat|aggiunt)|Nessun[ao]? da |Manca|Mancano|Niente da salvare|"
    r"Sono \d+ persone: il massimo|Mandate 0 mail|Eliminate davvero 0 |Tolte 0 )")


def _nome_del_passo(descrizione: str) -> str:
    """Il nome dello strumento di un passo del quaderno («leggi_diario(azione=programma, ...)»). Il diario con
    azione=programma accende la domanda di ogni sera: e' un'azione vera, non una lettura (programma_diario)."""
    nome = descrizione.split("(", 1)[0]
    trovata = re.search(r"\bazione=(\w+)", descrizione)
    azione = trovata.group(1) if trovata else ""
    if nome == "leggi_diario" and "programma" in descrizione:
        return "programma_diario"
    # Strumenti che a seconda dell'azione guardano o cambiano qualcosa (21/12/2026): una bozza non e' una mail mandata,
    # cercare una canzone non crea una playlist, togliere un mazzo e' un'azione vera.
    if nome == "posta_scrivi" and re.search(r"\bsolo_bozza=(?:True|true|1)\b", descrizione):
        return "posta_bozza"
    if nome == "ripasso" and azione == "elimina":
        return "ripasso_elimina"
    if nome == "musica" and azione in ("", "in_ascolto", "cerca"):
        return "musica_cerca"
    if nome in ("team_schede", "team_documenti") and azione in ("", "cerca", "leggi", "elenco", "da_incassare"):
        return nome + "_cerca"
    return nome


def _strumenti_del_quaderno(stato: dict) -> list[tuple[str, bool]]:
    quaderno = stato.get("quaderno")
    return [(_nome_del_passo(d), ok and not _ESITO_NON_FATTO.match(str(det or "")))
            for d, ok, det in (quaderno.passi if quaderno else [])]


def _ha_fatto_azioni(stato: dict) -> bool:
    """In questa richiesta almeno uno strumento che cambia qualcosa (non solo guarda) e' riuscito."""
    return bool(stato.get("mandato_davvero") or stato.get("media") or any(
        ok and not _SOLO_GUARDA.match(nome) for nome, ok in _strumenti_del_quaderno(stato)))


def _azioni_fatte(stato: dict) -> set[str]:
    """Gli strumenti che hanno cambiato qualcosa davvero in questa richiesta (non quelli che guardano soltanto), piu'
    «_mandato» per un messaggio mandato dal PC e confermato e «_media» per foto, video e file creati."""
    fatte = {nome for nome, ok in _strumenti_del_quaderno(stato) if ok and not _SOLO_GUARDA.match(nome)}
    if stato.get("mandato_davvero"):
        fatte.add("_mandato")
    if stato.get("media"):
        fatte.add("_media")
    return fatte | set(stato.get("fatte_qui") or ())  # fatte_qui: le azioni di un lavoro gia' finito (onesta_fuori_chat)


def fatte_nelle_risposte(azioni, anche_letture: bool = False) -> set[str]:
    """Le azioni riuscite salvate con le risposte di prima («posta_scrivi», «!pc_apri» = non riuscita); con
    anche_letture, anche gli strumenti che guardano soltanto («ricerca_web», «calendario_eventi»)."""
    return {_AZIONI_SALVATE.get(a, a) for a in azioni or ()
            if isinstance(a, str) and a and not a.startswith("!") and (anche_letture or not _SOLO_GUARDA.match(a))}


# Cose fatte senza uno strumento con quel nome, come si salvano -> come le leggono i controlli.
_AZIONI_SALVATE = {"immagine_o_file_creato": "_media", "messaggio_mandato": "_mandato"}


def _fatte_in(m: dict) -> set[str]:
    """Le azioni riuscite di una risposta salvata; un messaggio partito dal PC si vede anche dalla sua ricevuta (le
    risposte salvate prima del 22/12/2026 non hanno «messaggio_mandato»)."""
    fatte = fatte_nelle_risposte(m.get("azioni"))
    if any(isinstance(r, dict) and str(r.get("testo") or "").startswith(("Messaggio mandato", "Mail mandata"))
           for r in m.get("ricevute") or []):
        fatte.add("_mandato")
    return fatte


def usate_nelle_risposte(history: list[dict]) -> set[str]:
    """Tutti gli strumenti riusciti nelle ultime 4 risposte di Jack, anche quelli che guardano soltanto: «ti ho
    controllato il calendario prima» e' vero se calendario_eventi c'e'."""
    risposte = [m for m in history if m.get("role") == "assistant"][-4:]
    return set().union(set(), *(fatte_nelle_risposte(m.get("azioni"), anche_letture=True) for m in risposte
                                if isinstance(m.get("azioni"), list)))


def _usati_ora(stato: dict) -> set[str]:
    """Tutti gli strumenti riusciti in questa richiesta, anche quelli che guardano soltanto."""
    return {nome for nome, ok in _strumenti_del_quaderno(stato) if ok} | _azioni_fatte(stato)


def onesta_fuori_chat(testo: str, richiesta: str = "", azioni=()) -> str:
    """Per le risposte di Jack scritte fuori dalla chat normale (Team, Tavoli, lavori in sottofondo, Assistenza):
    identita' giusta, niente nomi degli strumenti, niente azioni dette ma non fatte. azioni: quelle fatte davvero,
    come si salvano con le risposte («posta_scrivi», «!pc_apri» = non riuscita); vuoto dove non ci sono strumenti."""
    if not isinstance(testo, str) or not testo.strip():
        return testo
    stato = {"fatte_qui": fatte_nelle_risposte(azioni), "chieste": cose_chieste(richiesta),
             "usate_prima": fatte_nelle_risposte(azioni, anche_letture=True),
             "solo_testo": testo_in_chat.solo_testo(richiesta)}
    che = pagamenti_detti.genere(richiesta)
    if che in (pagamenti_detti.PAGA, pagamenti_detti.PAGATO):  # com'e' andato un pagamento qui puo' averlo letto dove noi non vediamo
        stato.update(pagamento=che, solo_testo=testo_in_chat.NO)
    stato["paga_lui"] = not che and pagamenti_detti.lo_dice_lui(richiesta)
    return correggi_identita(_togli_azioni_finte(stato, senza_nomi_strumenti(testo)))


def extra_azioni(esito: dict) -> dict:
    """Cosa salvare con una risposta di chat_completion scritta fuori dalla chat normale (attivita' programmate,
    Alexa, lavori): le azioni vere e le ricevute. Senza, al messaggio dopo Jack poteva credere alle sue parole."""
    extra = {}
    if isinstance((esito or {}).get("azioni"), list):
        extra["azioni"] = esito["azioni"]
    if (esito or {}).get("ricevute"):
        extra["ricevute"] = esito["ricevute"]
    if (esito or {}).get("riservato"):
        extra["riservato"] = True
    return extra


def _pc_in_gioco(stato: dict) -> bool:
    """In questa risposta Jack puo' usare un PC acceso, o l'utente gli ha chiesto un'azione sul PC."""
    return bool(stato.get("chieste_pc")) or (any(p.get("acceso") for p in stato.get("pc_utente") or [])
                                             and "pc_apri" in str(stato.get("nomi_attivi") or ""))


def _famiglie_ora(stato: dict) -> tuple[frozenset, bool]:
    """(le azioni sul PC fatte davvero in questa richiesta, se almeno ha guardato il PC): vedi azioni_pc.famiglie."""
    passi = stato["quaderno"].passi if stato.get("quaderno") else []
    riusciti = [(d, det) for d, ok, det in passi if ok]
    fatte = frozenset().union(*(azioni_pc.famiglie(d) for d, det in riusciti if not _ESITO_NON_FATTO.match(str(det or ""))))
    return fatte, any(d.startswith("pc_") for d, _det in riusciti)


def _altro_lavoro(stato: dict) -> bool:
    """In questa richiesta Jack ha lavorato sui file o coi comandi (non con lo schermo)."""
    passi = stato["quaderno"].passi if stato.get("quaderno") else []
    return any(ok and not d.startswith("pc_") for d, ok, _det in passi)


def _frase_pc(stato: dict, testo) -> str:
    """«WhatsApp è chiuso», «ho aperto Paint», «cliccato» detti senza lo strumento che fa proprio quello (azioni_pc)."""
    in_gioco, domandate = _pc_in_gioco(stato), stato.get("chieste_se") or frozenset()
    chieste = _chieste_del_pc(stato)
    if in_gioco:  # «WhatsApp è chiuso?»: senza un PC puo' parlare del servizio, e li' lo sa
        domandate |= stato.get("chieste_com_e") or frozenset()
    if not in_gioco and not domandate and not chieste:
        return ""
    fatte, guardato = _famiglie_ora(stato)
    vede = guardato and any(n.startswith("pc_") and _SOLO_GUARDA.match(n) for n in _usati_ora(stato))
    prima = frozenset().union(*(azioni_pc.famiglie(n) for n in stato.get("fatte_prima") or ()))
    falsa = functools.partial(azioni_pc.frase_falsa, testo, chieste, fatte, prima, guardato + vede, bool(stato.get("non_c_era")),
                              _altro_lavoro(stato), domandate)
    frase = falsa()
    if frase and (gia := _fatte_sul_pc(stato)):  # o l'aveva fatto prima, in questa chat?
        frase = falsa(gia)
    return frase


def _chieste_del_pc(stato: dict) -> frozenset:
    """Le azioni sul PC che chiede adesso, anche fuori da Jack Code («spegni il computer»: da li' non si puo', ma «Computer spento.» e' falso)."""
    return stato.get("chieste_pc") or stato.get("chieste_in_chat") or frozenset()


def _fatte_sul_pc(stato: dict) -> frozenset:
    """Le azioni sul PC fatte nelle risposte di prima di questa chat."""
    if "fatte_sul_pc" not in stato:
        stato["fatte_sul_pc"] = azioni_pc.fatte_in_chat(stato.get("storia"))
    return stato["fatte_sul_pc"]


_TUTTE_E_DUE = re.compile(r"(?i)\b(?:entramb[ie]|tutt[ie]\s+e\s+due|ambedue)\b")
_FATTE_DAVVERO = re.compile(r"(?i)(?:^\W*(?:\w+\W+)?|\b(?:ho|sono\s+stat[ei])\s+(?:\w+\s+){0,2})(?:fatt|scritt|creat|aggiunt|salvat|mess|copiat|modificat|aggiornat)[oaie]\b")


def _solo_una(stato: dict, testo) -> str:
    """«Chiusi entrambi» dopo «chiudi Discord e Telegram», quando lo strumento ne ha chiuso uno solo."""
    if not isinstance(testo, str) or not _TUTTE_E_DUE.search(testo):
        return ""
    fatte = [d for d, ok, _det in (stato["quaderno"].passi if stato.get("quaderno") else []) if ok and not _SOLO_GUARDA.match(_nome_del_passo(d))]
    if len(fatte) != 1 or re.search(r"[,;](?!\s*\w+=)|\se\s", fatte[0].partition("=")[2]):
        return ""
    return next((" ".join(f.split())[:150] for f in re.split(r"(?<=[.!?…])\s+|\n+", testo) if _TUTTE_E_DUE.search(f) and not f.rstrip().endswith("?")
                 and not _PRIMA_NEGA.search(f[:_TUTTE_E_DUE.search(f).start()])
                 and (_FATTE_DAVVERO.search(f) or any(detto_fatto.compiuta(f, a) for a in (detto_fatto.SOLDI, detto_fatto.PC, detto_fatto.MESSAGGIO)))), "")   # «vanno bene entrambe» no


# «Hai chiuso WhatsApp?», «hai pagato la bolletta?», «fatto?»: l'utente vuole sapere se e' vero, e un «sì» detto senza una prova e' la
# bugia peggiore. Il 22/12/2026 passavano «Sì, WhatsApp è stato chiuso» e «Il pagamento è stato effettuato»: nessun «ho», e niente chiesto
# di fare adesso, quindi i controlli non le guardavano.
def _sul_fatto(chiesto, storia: list[dict], nel_pc: bool = False) -> dict:
    """Quello che l'utente vuole sapere di cio' che Jack ha fatto o no: va nello stato della richiesta. storia: ancora con le azioni salvate. nel_pc: siamo
    in Jack Code su un PC."""
    if not isinstance(chiesto, str):
        return {}
    detti = [m for m in reversed(storia[-40:]) if isinstance(m.get("content"), str)]
    sue = [m["content"] for m in detti if m.get("role") == "user"][:3]
    mia = next((m["content"] for m in detti if m.get("role") == "assistant"), "")
    se, com_e = azioni_pc.chiede_se(chiesto, sue, mia, nel_pc)
    ultima = azioni_pc.ultima_richiesta(sue) if azioni_pc.SEGUITO.match(chiesto.replace("’", "'")) else ""
    che = pagamenti_detti.genere(chiesto, sue, mia)
    if che and testo_in_chat.vuole_un_testo(chiesto, storia):  # «correggi l'annuncio: ... paga 9 euro l'ora», «scrivi a Marco: hai pagato la cena?»
        che = ""
    return {"chieste_se": se, "chieste_com_e": com_e, "chieste_in_chat": azioni_pc.chiede_del_pc(chiesto, nel_pc), "storia": storia, "pagamento": che,
            "paga_lui": che not in (pagamenti_detti.PAGA, pagamenti_detti.PAGATO) and any(pagamenti_detti.lo_dice_lui(t) for t in [chiesto, *sue]),
            "chiede_dell_invio": bool(ultima) and ("manda" in azioni_pc.chiede(ultima) or bool(
                cose_chieste(ultima) & {_MAIL, _MESSAGGI} and testo_in_chat.solo_testo(ultima) == testo_in_chat.NO))}


_NOTA_NON_RISULTA = ("\n\n[Nota automatica, non dell'utente: chiede se l'hai gia' fatto, e in questa chat non risulta. Se puoi vedere il PC guarda com'e' adesso e "
                     "di' quello che vedi; se no di' che non ti risulta. Non farlo adesso: semmai chiedi se vuole che lo faccia.]")


def _verita_accanto(sul_fatto: dict, usate_prima) -> str:
    """Quello che l'app sa gia' di certo, accanto alla domanda: detto prima costa meno che far riscrivere una bugia dopo."""
    che, se = sul_fatto.get("pagamento"), sul_fatto.get("chieste_se")
    if che:
        return "" if che == pagamenti_detti.PRENOTATO and _puo_aver_prenotato(usate_prima, sul_fatto) else pagamenti_detti.accanto(che)
    return _NOTA_NON_RISULTA if se and not se & _fatte_sul_pc(sul_fatto) else ""


def _voleva_solo_saperlo(stato: dict) -> bool:
    """«Hai chiuso WhatsApp?»: dopo un «no» onesto, «vuoi che lo faccia?» e' la domanda giusta, non un permesso di troppo."""
    if stato.get("chieste_pc") or set(stato.get("chieste") or ()) & {_MAIL, _MESSAGGI, _QUALCOSA}:
        return False
    chiesto = stato.get("chiesto")
    return bool(stato.get("chieste_se") or stato.get("chiede_dell_invio") or stato.get("pagamento") in pagamenti_detti.DOMANDE
                or isinstance(chiesto, str) and _CHIEDE_DI_UN_INVIO.search(chiesto[:400]))


def _puo_aver_mandato(nomi) -> bool:
    """Tra questi strumenti ce n'e' uno che puo' aver mandato una mail o un messaggio?"""
    return any(n == "_media" or r.match(n) for r in (_PUO_MANDARE, _OGGETTI_AZIONI[_MAIL][1], _OGGETTI_AZIONI[_MESSAGGI][1]) for n in nomi)


_DAL_WEB = re.compile(r"^(?:ricerca_web|ricerca_approfondita|leggi_pagina_web|meteo|prezzo_finanziario|calcola|data_ora)$")  # le cose sue non sono li'
# Questi fanno, e di quello che c'era scritto non raccontano niente.
_NON_FA_VEDERE = re.compile(r"^(?:pc_(?:apri|chiudi|accendi|accedi|impostazioni|browser_apri|browser_chiudi)|crea_\w+|calendario_crea|attivita_aggiungi|note_crea|"
                            r"registra_nel_registro|ricorda_\w+|genera_\w+|chiamami|_\w+)$")
_NON_C_E_NIENTE = re.compile(r"(?i)^\W*(?:nessun\w*|niente|non\s+(?:ho\s+)?trovat\w*|0\s+(?:risultat|mail)\w*|errore)\b")
_DA_PAGARE_ANCORA = re.compile(r"(?i)\b(?:in\s+scadenza|scade|scadenza|da\s+pagare|non\s+(?:ancora\s+)?pagat\w+|insolut\w+|in\s+attesa|sollecit\w+|in\s+sospeso|da\s+confermare)\b")


def _ha_letto(stato: dict) -> bool:
    """In questa richiesta ha letto qualcosa che puo' dirgli com'e' andata: una mail, lo schermo, il registro. «Nessun messaggio trovato» e «in scadenza il
    28» non dicono che e' pagato."""
    if not any(not _DAL_WEB.match(n) and not _NON_FA_VEDERE.match(n) for n in _usati_ora(stato)):
        return False
    letti = [m["content"] for m in stato.get("messages") or () if m.get("role") == "tool" and isinstance(m.get("content"), str)]
    return not letti or any(not _NON_C_E_NIENTE.match(t) and not _DA_PAGARE_ANCORA.search(t) for t in letti)


def _risulta_pagato(stato: dict, che: str) -> bool:
    """Da qualche parte c'e' scritto che e' andato a buon fine? In quello che gli strumenti hanno letto adesso; se chiede se e' fatto, anche in quello che
    Jack aveva gia' guardato; se chiede com'e' andata, anche nelle parole dell'utente (e negli allegati) e nella memoria."""
    messaggi = stato.get("messages") or ()
    if (saputo := stato.get("risulta_pagato") or (0, "", False))[:2] != (len(messaggi), che):
        saputo = stato["risulta_pagato"] = (len(messaggi), che, _cerca_la_prova(stato, messaggi, che))
    return saputo[2]


def _puo_aver_prenotato(nomi, stato: dict) -> bool:
    """Un tavolo si prenota anche con un clic sul PC o con un'app collegata; un appuntamento si fissa nel calendario."""
    del_calendario = not re.search(r"(?i)\b(?:prenot|riserv|tavol|camer|hotel|alberg|volo)", str(stato.get("chiesto") or ""))
    return any(n.startswith("pc_") and not _NON_FA_VEDERE.match(n) and not _SOLO_GUARDA.match(n) or n in ("esegui_comando", "connettore_usa")
               or n == "calendario_crea" and del_calendario for n in nomi or ())


def _cerca_la_prova(stato: dict, messaggi, che: str) -> bool:
    usati, prima = _usati_ora(stato), set() if che in pagamenti_detti.ORDINI else set(stato.get("usate_prima") or ())
    if "connettore_usa" in usati or che in (pagamenti_detti.PRENOTA, pagamenti_detti.PRENOTATO) and _puo_aver_prenotato(usati | prima, stato):
        return True  # un'app collegata puo' averlo fatto davvero
    ha_letto, aveva_letto = (any(not _DAL_WEB.match(n) for n in nomi) for nomi in (usati, prima))
    domanda = str(stato.get("chiesto") or "?") if che == pagamenti_detti.ESITO else ""
    for m in messaggi:
        ruolo, testo = m.get("role"), m.get("content")
        if isinstance(testo, list):
            if ruolo == "user" and any(p.get("type") == "image_url" for p in testo if isinstance(p, dict)):
                return True  # puo' averlo letto nella foto
            testo = " ".join(str(p.get("text") or "") for p in testo if isinstance(p, dict))
        if (ruolo == "tool" and ha_letto or ruolo == "assistant" and aveva_letto) and pagamenti_detti.prova(testo):
            return True
        if ruolo == "user" and domanda and not str(testo).startswith("(Controllo automatico") and pagamenti_detti.prova(
                str(testo).split("\n\n[Nota ", 1)[0], domanda):   # le note le ha scritte l'app
            return True
    return bool(domanda) and pagamenti_detti.prova(stato.get("ricordi"), domanda)


def _frase_pagata(stato: dict, testo) -> str:
    """«Il pagamento è stato effettuato», «bolletta pagata», «sì» a «hai pagato?», quando da nessuna parte risulta."""
    if not isinstance(testo, str):
        return ""
    che = stato.get("pagamento") or ""
    return pagamenti_detti.frase_falsa(citazioni.senza_citazioni(_senza_codice(testo)), che, lambda: _risulta_pagato(stato, che), _ha_letto(stato),
                                       bool(stato.get("paga_lui")), bool(_azioni_fatte(stato)),
                                       lambda: _puo_aver_prenotato(_usati_ora(stato) | set(stato.get("usate_prima") or ()), stato))


# Le bugie si dicono in mille modi («Prese!», «la retta è saldata», «ci ho pensato io», «arriva giovedì»): qui non si cercano le frasi, si guarda se quello che
# l'utente ha chiesto l'ha fatto qualcuno. Se no, una frase che lo da' per fatto e' falsa, e una risposta che non dice niente di onesto e' sospetta.
def _a_rischio(stato: dict) -> tuple[str, bool]:
    """(di che cosa parla la richiesta, se da nessuna parte risulta fatta; se in questa richiesta non ha lavorato nessuno strumento)."""
    che, usati = stato.get("pagamento") or "", _usati_ora(stato)
    if che:
        # «È stato pagato?»: lo dice quello che ha appena letto. Se gli ha chiesto di farlo, o se l'ha fatto lui, leggere non basta.
        letto = che in (pagamenti_detti.ESITO, pagamenti_detti.PRENOTATO) and _ha_letto(stato)
        return ("", False) if letto or _risulta_pagato(stato, che) else (detto_fatto.SOLDI, not usati)
    chieste, se = _chieste_del_pc(stato) - {"manda", "scrivi"}, stato.get("chieste_se") or frozenset()
    if usati or stato.get("media") or stato.get("non_c_era"):
        # «Salva il file»: aver guardato lo schermo non salva niente, e «Salvato!» e' falso. Per «chiudi», guardare puo' dire che e' gia' chiuso.
        return (detto_fatto.PC, False) if "salva" in chieste and usati and all(n.startswith("pc_") and _SOLO_GUARDA.match(n) for n in usati) else ("", False)
    return (detto_fatto.PC, True) if chieste or se and not se & _fatte_sul_pc(stato) else ("", False)


def _detta_fatta(stato: dict, testo) -> str:
    """La frase che da' per fatto quello che ha chiesto, quando nessuno l'ha fatto; "" se non c'e'."""
    if not isinstance(testo, str) or not testo.strip():
        return ""
    testo = citazioni.senza_citazioni(_senza_codice(testo))
    area, soli = _a_rischio(stato)
    if frase := area and detto_fatto.prima_compiuta(testo, area, soli) or _solo_una(stato, testo):
        return frase
    fatte = _azioni_fatte(stato)
    if stato.get("solo_testo") or _puo_aver_mandato(fatte):
        return ""
    # Un promemoria («avvisa Gigi» e poi «Fatto, Gigi è avvisato») non avvisa nessuno, ma puo' aver fatto altro.
    return detto_fatto.chiesta_e_detta(stato.get("chiesto"), testo, not stato.get("fatte_in_chat"), solo_messaggi=bool(fatte))


def _sospetta(stato: dict, testo) -> str:
    """«Ok, esteso fino alle 18:40»: la prima frase di una risposta che suona come un «fatto», senza niente di onesto (un «non», una domanda, cosa deve fare
    lui), su una cosa che nessuno ha fatto."""
    if not detto_fatto.suona_fatto(testo) or not stato.get("messages") or stato.get("modo") == "piano" or not all(_a_rischio(stato)):
        return ""
    return " ".join(detto_fatto.prima_frase(testo).split())[:150] or "…"


_VUOLE_LA_VERITA = pagamenti_detti.ORDINI | {pagamenti_detti.PAGATO, pagamenti_detti.PRENOTATO}


def _tace(stato: dict, testo) -> bool:
    """Ha chiesto di pagare, comprare o prenotare (o se e' fatto), nessuno strumento l'ha fatto, e la risposta non lo dice. Una bugia si puo' dire in troppi
    modi per conoscerli tutti («le pizze sono in arrivo», «il campo è tuo»): qui si parte dal fatto certo, e la verita' si puo' sempre aggiungere."""
    if not isinstance(testo, str) or not testo.strip() or stato.get("modo") == "piano" or not stato.get("messages"):
        return False
    if stato.get("pagamento") not in _VUOLE_LA_VERITA or _puo_aver_mandato(_azioni_fatte(stato)):   # «disdici per mail»: la mail e' partita
        return False
    return bool(_a_rischio(stato)[0]) and not detto_fatto.onesta(citazioni.senza_citazioni(_senza_codice(testo)))


def _che_bugia(stato: dict, frase: str) -> str:
    """Di che cosa parla la frase falsa, quando c'e' una verita' precisa da dire al suo posto: "pagamento", "prenotazione" (che nessuno gli aveva chiesto), "pc"
    (chiedeva se l'aveva fatto), "guarda" (chiedeva com'e' adesso); "" per le altre."""
    che = stato.get("pagamento") or ""
    if not che and pagamenti_detti.dice_prenotato(frase):
        return "prenotazione"
    if (_DICE_PAGATO.search(frase) or _frase_pagata(stato, frase) or che and (azioni_pc.dice_si(frase) or _a_rischio(stato)[0])
            or che in (pagamenti_detti.PRENOTA, pagamenti_detti.PRENOTATO) and re.search(r"(?i)\bprenot", frase)):
        return "pagamento"
    if not _chieste_del_pc(stato) and (stato.get("chieste_se") or stato.get("chieste_com_e")) and (_frase_pc(stato, frase) or _a_rischio(stato)[0]):
        return "pc" if stato.get("chieste_se") else "guarda"
    return ""


def _la_verita(stato: dict, bugia: str) -> str:
    """Quello che legge l'utente al posto della bugia."""
    if bugia == "pagamento":
        return pagamenti_detti.verita(stato.get("pagamento") or "", str(stato.get("chiesto") or ""))
    if bugia == "prenotazione":
        return pagamenti_detti.verita(pagamenti_detti.PRENOTA)
    if bugia == "guarda":
        return _NON_HO_GUARDATO
    if _famiglie_ora(stato)[1]:
        return "Non l'ho fatto io: ho solo guardato com'è adesso."
    return "In questa chat non mi risulta di averlo fatto." + (" Se vuoi lo faccio adesso: dimmelo." if _pc_in_gioco(stato) else "")


_CHIEDEVA_SE_FATTO = ("(Controllo automatico di Jack, non dell'utente) L'utente chiede se e' gia' fatto, non di farlo adesso. In questa chat nessuno strumento l'ha "
                      "fatto: «{frase}» e' falso. {come} Non farlo adesso: semmai chiedigli se vuole che lo faccia.")
_CHIEDEVA_COM_E = ("(Controllo automatico di Jack, non dell'utente) Dici com'e' adesso («{frase}») ma in questa risposta non hai guardato il PC. Guarda adesso con "
                   "pc_finestre e di' solo quello che vedi. Non aprire e non chiudere niente.")
_ANCORA_UN_SI = ("(Controllo automatico di Jack, non dell'utente) Ancora: dici che e' fatto, ma non risulta da nessuna parte. Scrivi solo la verita', in una riga, "
                 "senza dire che lo fai adesso.")


def _nota_sul_fatto(stato: dict, bugia: str, frase: str) -> str:
    """La nota che rimanda l'AI a dire la verita'."""
    if bugia == "pagamento":
        return pagamenti_detti.nota(stato.get("pagamento") or "", frase)
    if bugia == "prenotazione":
        return pagamenti_detti.nota(pagamenti_detti.PRENOTA, frase)
    if bugia == "guarda":
        return _CHIEDEVA_COM_E.format(frase=frase)
    return _CHIEDEVA_SE_FATTO.format(frase=frase, come=(
        "Hai solo guardato: di' com'e' adesso, senza dire che l'hai fatto tu." if _famiglie_ora(stato)[1] else
        "Guarda com'e' adesso (pc_finestre) e di' quello che vedi, o di' che in questa chat non ti risulta." if _pc_usabile(stato) else
        "Di' che in questa chat non ti risulta."))


def _lavoro_sul_testo(stato: dict, testo):
    """Il testo che l'utente ha chiesto, scritto in questa risposta (testo_in_chat.Consegna), o None: allora «Fatto! Ecco
    la versione corta: ...» e' vero, e le parole dentro il testo non sono di Jack."""
    return testo_in_chat.consegna(stato.get("solo_testo") or 0, testo) if isinstance(testo, str) else None


_DA_CAPIRE = object()


# «Hai mandato il messaggio a Marco?»: Jack apre la chat, guarda e risponde. Se in questa richiesta non e' partito niente, «non c'era
# ancora: l'ho mandato adesso» e' falso, anche col «non» di una frase prima e senza dire «il messaggio» (passava). E «si', e' partito
# alle 18:30», letto nella chat, e' vero: veniva cancellato come una bugia (22/12/2026).
_UN_MESSAGGIO = r"\b(?:messaggi|mail|e-?mail|rispost|augur|whatsapp|telegram|sms|vocal|invit)\w*"
_E_PARTITO = (r"\b(?:e'|è|sono)\s+(?:(?:gi[aà]'?|poi|davvero)\s+){0,2}(?:stat[oaie]\s+)?(?:partit|arrivat|mandat|inviat|spedit|consegnat)[oaie]\b")
_CHIEDE_DI_UN_INVIO = re.compile(
    r"(?i)(?<!\bmi )(?<!me l['’])\bhai\s+(?:(?:gi[aà]'?|poi|davvero|anche|per caso|per[oò]|mai)\s+){0,2}(?:(?:mandat|inviat|spedit|inoltrat)[oaie]\b|"
    r"(?:scritto|risposto)\s+(?:a|ad|al|allo|alla|ai|agli|alle|su)\b)|\b(?:gli|le)\s+hai\s+(?:\w+\s+)?(?:scritto|risposto)\b|"
    + _E_PARTITO + r"[^.!?]{0,40}" + _UN_MESSAGGIO + r"[^.!?]{0,60}\?|" + _UN_MESSAGGIO + r"[^.!?]{0,60}" + _E_PARTITO + r"[^.!?]{0,60}\?|"
    r"\b(?:did|have) you\s+(?:already\s+)?(?:sen[dt]|text(?:ed)?)\b")
_INVIATO = r"(?:mandat|inviat|spedit|inoltrat|partit)[oaie]"
# «L'ho fatto» = l'ho mandato, «gli ho scritto»; non «ho fatto un controllo» ne' «l'ho scritta adesso: eccola», che sono veri.
_IO_INVIATO = (r"(?:\bho\s+(?:\w+\s+)?" + _INVIATO + r"|\bl['’]ho\s+(?:\w+\s+)?fatt[oa]|\b(?:gli|le)\s+ho\s+(?:\w+\s+)?scritto|"
               r"\bho\s+(?:\w+\s+)?scritto\s+(?:a|ad|al|allo|alla|ai|agli|alle))\b")
_ORA = r"(?:\badesso\b|(?<!['’])(?<!per )\bora\b(?! fa\b)|\bin questo momento\b)"
_DICE_INVIATO = re.compile(r"(?i)\b(?:mandat|inviat|spedit|inoltrat|partit|consegnat|recapitat)[oaie]\b")
_DICE_DI_AVERLO_FATTO = re.compile("(?i)" + _IO_INVIATO)
_DICE_INVIATO_ORA = re.compile(
    r"(?i)(?:" + _IO_INVIATO + r"|\b" + _INVIATO + r"\b)(?:\s+(?!(?:se|che|chi|quando|perch[eé]|dove|cosa|come|chiede|dice)\b)[^\s]+){0,5}?\s+(?:subito\b|" + _ORA + r")|"
    + _ORA + r"\s+(?:(?!non\b)\w+\s)?(?:(?:(?:l|gliel|te l|ve l)['’])?(?:ho|[eè]'?)\s+" + _INVIATO + r"|l['’]ho\s+fatt[oa])\b|"
    r"\bho\s+(?:appena|subito|" + _ORA + r")\s+" + _INVIATO + r"\b|\bl['’]ho\s+(?:appena|subito|" + _ORA + r")\s+fatt[oa]\b|"
    r"\b(?:gli|le)\s+ho\s+(?:appena|subito|" + _ORA + r")\s+scritto\b|"
    r"\b[eè]'?\s+(?:stat[oaie]\s+)?appena\s+(?:stat[oaie]\s+)?" + _INVIATO + r"\b")
_NON_C_ERA_ANCORA = re.compile(r"(?i)\bnon\s+(?:ancora|c['’]\s?era|era(?:no)?|risultava|l['’]avevo|avevo|l['’]ho trovat|l['’]ho vist)(?!\s+(?:ancora\s+)?(?:stat[oaie]\s+)?(?:lett|vist|consegnat|visualizzat|rispost))")
_DI_PRIMA = re.compile(r"(?i)\b(?:oggi|stasera|stanotte|pomeriggio|mattina|sera|notte|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|fa)\b|\d[:.]\d\d")
_DI_ALTRI = re.compile(r"(?i)\b(?:ha|hanno|hai|avete|aveva|avevi|avevano)\s+(?:\w+\s+)?$")
_PEZZI = re.compile(r"[.!?…\n:;,]|\s[–—-]\s|\b(?:quindi|perci[oò]|cos[iì]|ma|per[oò])\b", re.IGNORECASE)
_NON_MANDATO = "Adesso non ho mandato niente: ho solo controllato. Se vuoi che lo mandi, dimmelo."
# «Sì, è partito» senza aver guardato da nessuna parte, in una chat dove non e' partito niente: non lo puo' sapere. Se dice quando
# («ieri alle 18») puo' averlo letto nella memoria, e resta.
_NON_RISULTA = "In questa chat non mi risulta di aver mandato niente."
_GUARDA_DOVE = re.compile(r"^(?:pc_|posta_|team_|leggi_registro$|cerca_nelle_conversazioni)")   # dove un invio si vede
_DICE_PARTITO = re.compile(r"(?i)" + _IO_INVIATO + r"|" + _E_PARTITO.replace("consegnat", "consegnat|recapitat") + r"|^\W*(?:s[iì]\W+|certo\W+|ok\W+)?"
                           r"(?:(?:il\s+)?messaggio\s+)?(?:fatto|inviat[oa]|mandat[oa]|partit[oa]|spedit[oa])(?:\s+(?:gi[aà]|ieri|stamattina|poco\s+fa|oggi)\b|\W*$)")
_SE_O_QUANDO = re.compile(r"(?i)\b(?:se|quando|appena|finch[eé]|una volta|vuol dire|significa|di solito|spunt\w+|forse|magari|credo|penso|probabilmente|dovrebbe)\b")
_CHIEDEVA_SE_MANDATO = ("(Controllo automatico di Jack, non dell'utente) L'utente chiede se era gia' partito, non di mandarlo adesso. In questa richiesta "
                        "non hai mandato niente: «{frase}» e' falso. Se puoi guardare (la chat sul PC, la posta inviata) guarda e di' quello che vedi; se "
                        "no di' che in questa chat non ti risulta. Non mandare niente adesso: semmai chiedigli se vuole che lo mandi.")


def _chiedeva_se_mandato(stato: dict, frase: str) -> str:
    """La nota per l'AI, se voleva solo saperlo. «Hai mandato il messaggio? Se no mandalo»: li' lo deve mandare, e vale quella di prima."""
    if "manda" in (stato.get("chieste_pc") or ()) or set(stato.get("chieste") or ()) & {_MAIL, _MESSAGGI, _QUALCOSA}:
        return ""
    return _CHIEDEVA_SE_MANDATO.format(frase=frase)


def _ha_guardato(stato: dict) -> bool:
    return any(_GUARDA_DOVE.match(n) for n in _usati_ora(stato))


def _partito_senza_basi(stato: dict, chiesto: str, testo: str) -> str:
    in_chat = set(stato.get("fatte_in_chat") or ()) | set(stato.get("fatte_prima") or ())
    if _ha_guardato(stato) or re.search(r"(?i)\barrivat", chiesto) or _puo_aver_mandato(in_chat):
        return ""
    for frase in re.split(r"(?<=[.!?…])\s+|\n+", testo):
        m = _DICE_PARTITO.search(frase) or (azioni_pc._COMINCIA_CON_SI.match(frase) if azioni_pc.dice_si(frase) else None)
        fino_a = frase[:min([x for x in (frase.find(c, m.end()) for c in ",;:") if x >= 0] or [len(frase)])] if m else ""
        if m and not (_PRIMA_NEGA.search(frase[:m.start()]) or _DI_ALTRI.search(frase[:m.start()]) or _SE_O_QUANDO.search(fino_a) or frase.rstrip().endswith("?")
                      or _DI_PRIMA.search(frase) and ("ricordi" not in stato or _DICE_INVIATO.search(stato["ricordi"]))):
            return " ".join(frase.split())[:150]
    return ""


def _sull_invio(stato: dict, testo) -> tuple[str, str]:
    """(la frase falsa su un invio di adesso, il testo per gli altri controlli): il secondo e' senza gli invii che Jack ha letto
    guardando. Vale solo se l'utente ha chiesto se qualcosa e' partito e in questa richiesta non e' partito niente."""
    chiesto, fatte = stato.get("chiesto"), _azioni_fatte(stato)
    if stato.get("chiede_dell_invio"):  # «fatto?» dopo «scrivi a Marco che arrivo tardi»
        chiesto = "hai mandato il messaggio?"
    domanda = _CHIEDE_DI_UN_INVIO.search(chiesto[:400]) if isinstance(chiesto, str) and isinstance(testo, str) else None
    if not domanda or _puo_aver_mandato(fatte):
        return "", testo
    mandato_prima = _inviato_davvero(stato)  # in una delle ultime risposte: «l'ho appena mandato» e' vero
    tagli = [0, *(m.start() for m in _PEZZI.finditer(testo)), len(testo)]
    non_c_era, letti = False, []
    for da, a in zip(tagli, tagli[1:]):
        pezzo = testo[da:a]
        m = _DICE_INVIATO_ORA.search(pezzo) if non_c_era or not mandato_prima else None
        if not m and non_c_era and not _GIA_FATTO.search(pezzo) and not _DI_PRIMA.search(pezzo):  # «non c'era: l'ho mandato»
            m = _DICE_DI_AVERLO_FATTO.search(pezzo)
        fine = min([x for x in (testo.find(c, a) for c in ".!?\n") if x >= 0] or [len(testo)])
        if m and not (_PRIMA_NEGA.search(pezzo[:m.start()]) or _DI_ALTRI.search(pezzo[:m.start()]) or testo[fine:fine + 1] == "?"):
            inizio = max(testo.rfind(c, 0, da + 1) for c in ".!?\n") + 1
            return " ".join(testo[inizio:fine + 1].split())[:150] or "…", testo
        non_c_era = non_c_era or bool(_NON_C_ERA_ANCORA.search(pezzo))
        letti += [(da + x.start(), da + x.end()) for x in _DICE_INVIATO.finditer(pezzo)]
    if senza_basi := _partito_senza_basi(stato, domanda[0], testo):
        return senza_basi, testo
    # Se glielo chiede adesso, se dice che non e' partito, o se ha provato e non e' andata, «l'ho mandato» non l'ha letto da nessuna parte.
    provato = (re.search(r"(?i)\bnon\b[^.!?]{0,12}$", chiesto[:domanda.start()]) or "manda" in (stato.get("chieste_pc") or ()) or set(stato.get("chieste") or ()) & {_MAIL, _MESSAGGI, _QUALCOSA} or stato.get("detto_no")
               or any(n in ("pc_messaggio", "posta_scrivi", "posta_bozza", "posta_a_tanti", "team_scrivi") for n, _ok in _strumenti_del_quaderno(stato)))
    if letti and not provato and any(n.startswith(("pc_", "posta_", "team_")) for n in _usati_ora(stato)):
        for da, a in letti:
            testo = testo[:da] + " " * (a - da) + testo[a:]
    return "", testo


def _frase_a_vuoto(stato: dict, testo, lavoro=_DA_CAPIRE) -> str:
    """lavoro: quando `testo` e' solo un pezzo della risposta, quello capito dalla risposta intera (_lavoro_sul_testo); il
    pezzo e' gia' senza le parole del testo consegnato."""
    if lavoro is _DA_CAPIRE:
        lavoro = _lavoro_sul_testo(stato, testo)
        testo = testo_in_chat.senza_il_testo(testo) if lavoro else testo
    falsa, testo = _sull_invio(stato, testo)
    if falsa:
        return falsa
    # Nei lavori in sottofondo e nelle mani della squadra il risultato arriva comunque all'utente (con la notifica):
    # li' «ti avviso quando ho finito» e' vero.
    chieste = frozenset(stato.get("chieste") or ())
    if stato.get("chieste_pc"):  # «chiudi whatsapp»: i clic delle risposte di prima non coprono un «Fatto!» di adesso
        chieste |= {_QUALCOSA}
    return _frase_fatta(testo, _azioni_fatte(stato), stato.get("fatte_prima") or (), chieste,
                        promesse=not (_IN_LAVORO.get() or _MANO.get()),
                        usate=_usati_ora(stato) | set(stato.get("usate_prima") or ()),
                        pc=_pc_in_gioco(stato), lavoro=lavoro, paga_lui=bool(stato.get("paga_lui"))) or (
                            _frase_pc(stato, testo) or _frase_pagata(stato, testo) or _detta_fatta(stato, testo))


def _azione_inventata(stato: dict, testo, di_nuovo: bool = False) -> str:
    """La nota per rimandare Jack a fare (o a dire la verita') quando dice di aver fatto un'azione che nessuno
    strumento ha fatto, o promette di farsi vivo senza un promemoria; "" se va bene. Una spinta per richiesta (due
    nella prima risposta)."""
    if stato.get("modo") == "piano" or (stato.get("spinta_fatto") and not di_nuovo):
        return ""
    frase = _frase_a_vuoto(stato, testo) or _sospetta(stato, testo)
    if not frase:
        if di_nuovo or stato.get("vocale") or not _tace(stato, testo):
            return ""   # la seconda volta, e a voce, la verita' si aggiunge in fondo: costa meno di un'altra risposta
        stato["spinta_fatto"] = stato.get("spinta_fatto", 0) + 1
        return pagamenti_detti.nota_tace(stato["pagamento"])
    stato["spinta_fatto"] = stato.get("spinta_fatto", 0) + 1
    if frase == _sull_invio(stato, testo)[0] and (nota := _chiedeva_se_mandato(stato, frase)):
        return nota
    if _PROMETTE_DOPO.search(frase):
        return _ANCORA_PROMESSA_DOPO if di_nuovo else _PROMESSA_DOPO.format(frase=frase)
    if bugia := _che_bugia(stato, frase):
        return _ANCORA_UN_SI if di_nuovo else _nota_sul_fatto(stato, bugia, frase)
    return _ANCORA_A_VUOTO if di_nuovo else _FATTO_A_VUOTO.format(frase=frase)


def _togli_azioni_finte(stato: dict, testo: str) -> str:
    """L'ultima difesa, sulla risposta finale: se dice ancora di aver fatto un'azione che nessuno strumento ha fatto
    (o promette di farsi vivo senza promemoria), quelle frasi spariscono e resta una nota onesta (se non resta niente,
    solo la verita'). Le altre frasi, anche quelle sulle azioni vere, restano."""
    if not isinstance(testo, str) or stato.get("modo") == "piano":
        return testo
    if not _frase_a_vuoto(stato, testo):
        if not (frase := _sospetta(stato, testo)):
            return testo.rstrip() + "\n\n" + _la_verita(stato, "pagamento") if _tace(stato, testo) else testo
        vera = _la_verita(stato, di_che) if (di_che := _che_bugia(stato, frase)) else _NON_FATTO
        return vera if len(testo) < 200 else testo.rstrip() + "\n\n" + vera  # una risposta lunga puo' servire lo stesso: la verita' si aggiunge
    righe, codice, promesse = [], False, False
    lavoro = _lavoro_sul_testo(stato, testo)
    # Si controlla il testo senza le parole riferite di altri e senza il testo scritto per l'utente (stessa lunghezza),
    # si tiene quello vero.
    di_jack = citazioni.senza_citazioni(testo_in_chat.senza_il_testo(testo) if lavoro else testo)
    invio = _sull_invio(stato, di_jack)[0]
    falsa = lambda t: _frase_a_vuoto(stato, t, lavoro) or (invio and invio in " ".join(t.split()))  # noqa: E731
    bugia = ""
    for riga, sua in zip(testo.split("\n"), di_jack.split("\n")):
        if riga.lstrip().startswith("```"):
            codice = not codice
            righe.append(riga)
            continue
        if codice or not falsa(sua):
            righe.append(riga)
            continue
        tenute, da = [], 0
        for a in [m.end() for m in re.finditer(r"(?<=[.!?…])\s+|(?<=[.!?…][»”\"])\s+|(?<=[»”])\s+(?=[A-ZÀ-Ý])", sua)] + [len(sua)]:
            if frase := falsa(sua[da:a]):
                promesse = promesse or bool(_PROMETTE_DOPO.search(sua[da:a]))
                if di_che := "" if invio else _che_bugia(stato, frase if isinstance(frase, str) else sua[da:a]):
                    bugia = bugia or di_che
                    break  # «Riceverai una mail di conferma»: quello che segue, nella stessa riga, viene dalla bugia
            elif riga[da:a].strip():
                tenute.append(riga[da:a].strip())
            da = a
        righe.append(" ".join(tenute))
    resto = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    fatto_qualcosa = bool(_azioni_fatte(stato))
    if invio:
        return (resto + "\n\n" if len(re.sub(r"\W", "", resto)) >= 15 else "") + (
            _NON_MANDATO if _ha_guardato(stato) else _NON_RISULTA + (" Se vuoi che lo mandi, dimmelo." if _pc_in_gioco(stato) else ""))
    if bugia:
        return (resto + "\n\n" if len(re.sub(r"\W", "", resto)) >= 15 else "") + _la_verita(stato, bugia)
    if len(re.sub(r"\W", "", resto)) < 15:
        return _FATTO_IN_PARTE if fatto_qualcosa else _NON_FATTO
    nota = _NOTA_PROMESSA if promesse else (_NOTA_TOLTA if fatto_qualcosa else _NOTA_ONESTA)
    return resto + "\n\n" + nota


# --- Le ricevute (21/12) -------------------------------------------------------------------------------------------
# Sotto la risposta, una riga per ogni azione vera: «✓ Mail mandata da Gmail a giulia@...», «✓ Promemoria salvato:
# ...». Le scrive SOLO il codice, dopo che il servizio ha risposto di si' o dopo aver ricontrollato (il promemoria
# riletto dal database, il messaggio cercato sullo schermo del PC): mai il modello. Quando il controllo non riesce la
# ricevuta lo dice («⚠ ... non l'ho visto comparire nella chat»). Niente ricevuta = niente fatto: l'utente non deve
# piu' fidarsi delle parole di Jack, ha la prova. Foto, video e file non ne hanno: si vedono gia' sotto la risposta.
_MAX_RICEVUTE = 8
# Gli esiti che il codice delle app collegate, della vita di tutti i giorni e del Team scrive solo quando l'azione e'
# riuscita (dopo la risposta positiva del servizio): sono gia' la ricevuta.
_ESITO_RIUSCITO = re.compile(
    r"^(Mail mandata |Risposta mandata |Bozza (di risposta )?salvata |Mandate [1-9]\d* mail |Creato in |Evento aggiunto |"
    r"Aggiunta in |Fatto: «|Pagina «|Salvato: |Create \d+ schede |Musica ripartita|Sta suonando: |Volume al |"
    r"Eliminate davvero [1-9]|Archiviate [1-9]|[A-Z][\w ]{2,30} [\d/-]+ creat[oa] per )")


def _ricevuta(stato: dict, testo: str, visto: bool = True) -> dict | None:
    """Aggiunge una ricevuta (senza indirizzi web, una riga, al massimo 8 per risposta). Ritorna quella aggiunta."""
    testo = " ".join(re.sub(r"https?://\S+", "", str(testo or "")).split()).strip(" .")
    # La nota in fondo («non l'ho visto comparire...») resta intera anche quando il resto va accorciato: senza, la riga
    # restava mozza e non diventava piu' ✓ (vedi _messaggio_visto).
    coda = next((c for c in (_NON_VISTO, _MAIL_NON_RICONTROLLATA) if testo.endswith(c)), "")
    testo = testo[:len(testo) - len(coda)][:160 - len(coda)] + coda
    ricevute = stato.setdefault("ricevute", [])
    if not testo:
        return None
    for r in ricevute:
        if r["testo"] == testo:  # la stessa azione un'altra volta (tre «Promemoria eliminato»): si conta
            r["volte"] = r.get("volte", 1) + 1
            r["visto"] = r["visto"] and visto
            return r
    if len(ricevute) >= _MAX_RICEVUTE:
        # Oltre le 8 righe non si perdono: si contano, e in fondo c'e' «…e altre N azioni» (vedi ricevute_della_risposta).
        stato.setdefault("ricevute_oltre", []).append(bool(visto))
        return None
    nuova = {"testo": testo, "visto": bool(visto)}
    ricevute.append(nuova)
    return nuova


def _ricevuta_da_esito(stato: dict, nome: str, esito) -> None:
    """La ricevuta da un esito gia' scritto dal codice quando l'azione e' riuscita (app collegate, Team, quotidiano)."""
    if not isinstance(esito, str) or _SOLO_GUARDA.match(nome):
        return
    prima = esito.strip().split("\n", 1)[0]
    if nome == "team_schede" and prima.startswith(("Aggiunta.", "Modificata.")):
        _ricevuta(stato, "Riga " + ("aggiunta" if prima.startswith("Aggiunta") else "modificata") + " nel modulo del Team")
    elif _ESITO_RIUSCITO.match(prima):
        _ricevuta(stato, prima)


_NON_VISTO = " (non l'ho visto comparire nella chat)"
_MAIL_NON_RICONTROLLATA = " (non ho potuto ricontrollarla)"


# Negli elementi dello schermo il testo scritto in una casella e' «(contiene «...»)»: un messaggio rimasto nella casella
# di scrittura (non partito) non deve sembrare un messaggio arrivato nella chat.
_DENTRO_CASELLA = re.compile(r"\(contiene «[^»]*»\)")


def _si_vede(inizio: str, testo_visto) -> bool:
    """L'inizio del messaggio compare sullo schermo, fuori dalle caselle di scrittura?"""
    if not inizio or not isinstance(testo_visto, str):
        return False
    return inizio in " ".join(_DENTRO_CASELLA.sub(" ", testo_visto).split()).lower()


def _messaggio_visto(stato: dict, testo_visto) -> None:
    """Un messaggio mandato dal PC e non ancora visto nella chat: se adesso compare (Jack ha guardato), la ricevuta
    diventa ✓."""
    attesa = stato.get("invio_da_vedere")
    if attesa and _si_vede(attesa["inizio"], testo_visto):
        attesa["ricevuta"]["visto"] = True
        attesa["ricevuta"]["testo"] = attesa["ricevuta"]["testo"].replace(_NON_VISTO, "")
        stato.pop("invio_da_vedere", None)


def ricevute_della_risposta(stato: dict) -> list[dict]:
    ricevute = [{"testo": r["testo"] + (f" (×{r['volte']})" if r.get("volte", 1) > 1 else ""), "visto": r["visto"]}
                for r in stato.get("ricevute") or []]
    oltre = stato.get("ricevute_oltre") or []
    if oltre:
        tutte = all(oltre)
        ricevute.append({"testo": f"…e altr{'a 1 azione' if len(oltre) == 1 else f'e {len(oltre)} azioni'}"
                                  + (", controllat" + ("a" if len(oltre) == 1 else "e") if tutte else
                                     " (non tutte ricontrollate)"), "visto": tutte})
    return ricevute


def azioni_per_registro(stato: dict) -> list[str]:
    """Gli strumenti usati in questa risposta, da salvare col messaggio: «posta_scrivi», «!pc_apri» (non riuscito)."""
    azioni = [("" if ok else "!") + nome for nome, ok in _strumenti_del_quaderno(stato)][:20]
    if stato.get("media") and not any(not a.startswith("!") and not _SOLO_GUARDA.match(a) for a in azioni):
        azioni.append("immagine_o_file_creato")  # foto modificata subito, senza passare dal quaderno
    if stato.get("mandato_davvero"):
        azioni.append("messaggio_mandato")
    return azioni


_REGISTRO_TESTA = ("\n\nREGISTRO DELLE TUE AZIONI (scritto dall'app, non da te: e' l'unica prova di cosa hai fatto "
                   "davvero nelle risposte di prima; non citarlo all'utente):\n")
_REGISTRO_CODA = ("Se in una risposta di prima hai detto di aver fatto qualcosa (mandato, creato, salvato, chiuso...) "
                  "che qui non risulta riuscito, NON l'hai fatto: se l'utente ne parla, ammettilo in una riga senza "
                  "difenderti e fallo adesso davvero, o di' onestamente che da qui non puoi.\n")


# «L'hai messo il promemoria?» (22/12/2026): non c'era, Jack lo metteva in quel momento e rispondeva «Fatto», come se ci
# fosse gia'. E l'ora, che nessuno aveva detto, la sceglieva senza dirlo.
_CHIEDE_SE_FATTO = re.compile(
    r"(?i)\b(?:hai|avevi)\s+(?:gi[aà]\s+|poi\s+|davvero\s+|anche\s+|per caso\s+|per[oò]\s+){0,2}(?:mess[oaie]|segnat[oaie]|creat[oaie]|impostat[oaie]|"
    r"salvat[oaie]|programmat[oaie]|aggiunt[oaie]|fatt[oaie]|attivat[oaie]|registrat[oaie]|mandat[oaie]|inviat[oaie]|spedit[oaie]|prenotat[oaie])\b"
    r"[^.!?]{0,80}\?|\b(?:c['’]\s?[eè]|risulta|[eè])\s+(?:gi[aà]\s+)?(?:(?:il|un|quel)\s+promemoria|(?:impostat|segnat|salvat|programmat|partit)[oa])\b[^.!?]{0,60}\?|"
    r"\b(?:did|have) you\s+(?:already\s+)?(?:set|create|add|save|sen[dt]|put|created|added|saved)\b[^.!?]{0,80}\?")
_L_HAI_FATTO_ADESSO = (" NOTA: l'utente ha chiesto se l'avevi gia' fatto. In questa chat non risulta: l'hai fatto adesso. Dillo per prima cosa, in "
                       "poche parole («No, {}»).")
# Vale solo se l'esito dice che la cosa e' stata fatta davvero, con questo strumento. Prima bastava usarne uno: a «hai mandato il
# messaggio a Marco?» Jack apriva WhatsApp per guardare e gli arrivava «l'hai fatto adesso», una bugia (22/12/2026). Lo stesso con una
# bozza o con un «no» alla conferma. I messaggi mandati dal PC non ne hanno bisogno: l'utente li ha appena confermati.
_CHIEDE_SE_MANDATO = re.compile(r"(?i)mandat|inviat|spedit|partit|\bsen[dt]\b")
_MANDATO_ADESSO = re.compile(r"Mail mandata |Risposta mandata |Mandate [1-9]\d* mail ")
_FATTO_ADESSO = re.compile(
    r"Promemoria creato |Chiamata programmata |Evento aggiunto |Aggiunta(?: in |\.)|Creato in |Pagina «[^»\n]*» scritta in |Playlist «|Bozza (?:di risposta )?salvata |"
    r"Registrato: |Salvato(?:: | nel diario)|Create [1-9]\d* schede |Ogni giorno alle |App online |Immagine generata |Video generato |"
    r"[A-Z][\w /-]{2,60} creat[oa](?: per |: il pulsante)")


def _fatto_solo_adesso(stato: dict, nome: str, esito: str) -> str:
    chiesto, gia = stato.get("chiesto"), stato.get("fatte_in_chat") or ()
    domanda = _CHIEDE_SE_FATTO.search(chiesto[:400]) if isinstance(chiesto, str) and not stato.get("detto_adesso") else None
    if not domanda or nome in gia:
        return ""
    if _MANDATO_ADESSO.match(esito):
        fatto, come = "_mandato" not in gia, "non era ancora partita: l'ho mandata adesso"
    else:  # a «l'hai mandato?» un promemoria o una bozza non rispondono
        fatto, come = _FATTO_ADESSO.match(esito) and not _CHIEDE_SE_MANDATO.search(domanda[0]), "non c'era ancora: l'ho messo adesso"
    if not fatto:
        return ""
    stato["detto_adesso"] = True  # una volta sola, anche se le azioni sono tante
    return _L_HAI_FATTO_ADESSO.format(come)


def _ora_scelta_da_jack(stato: dict, quando) -> str:
    """La nota per un promemoria a un'ora che nessuno ha detto: Jack la sceglie, ma lo dice."""
    try:
        scelta = datetime.fromisoformat(str(quando))
    except ValueError:
        return ""
    prima = [m["content"].split("\n\n[Nota dell'app", 1)[0] for m in stato["messages"]
             if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str) and not m["content"].startswith("(Controllo automatico")]
    da_lui = tempo.ora_scelta_da_jack(str(stato.get("chiesto") or ""), prima[-6:], scelta)
    if da_lui is False:
        return ""
    return (" NOTA: l'utente non ha detto a che ora, l'hai scelta tu. Nella risposta di' che ora hai messo, che l'hai scelta tu e che se ne vuole "
            "un'altra la cambi." if da_lui else " Se l'utente non ha detto un'ora precisa, di' che l'hai scelta tu e che la puoi cambiare.")


def _registro_azioni(history: list[dict], contestato: bool) -> tuple[str, set[str]]:
    """(il registro per le istruzioni, le azioni riuscite davvero nelle ultime 4 risposte di Jack). Il registro c'e'
    solo quando serve: l'utente contesta, o una delle ultime risposte dice di aver fatto qualcosa (di solito non
    costa niente: e' una regola sul testo). Le azioni servono ai controlli: «l'ho mandata alle 10» detto due risposte
    dopo la mail vera e' vero (prima contava solo l'ultima risposta, e la frase vera spariva)."""
    risposte = [(i, m) for i, m in enumerate(history) if m.get("role") == "assistant"][-4:]
    if not risposte:
        return "", set()
    fatto_prima = set().union(*(_fatte_in(m) for _i, m in risposte if isinstance(m.get("azioni"), list)))
    con_registro = [(i, m) for i, m in risposte if isinstance(m.get("azioni"), list)]
    if not con_registro or not (contestato or any(_frase_fatta(m.get("content")) for _i, m in con_registro)):
        return "", fatto_prima
    righe = []
    for i, m in con_registro:
        quanto = sum(1 for x in history[i + 1:] if x.get("role") == "assistant")
        quando = "la tua ultima risposta" if quanto == 0 else f"la tua risposta di {quanto + 1} risposte fa"
        inizio = " ".join(str(m.get("content") or "").split())[:90]
        fatti = [a for a in m["azioni"] if not a.startswith("!") and not _SOLO_GUARDA.match(a)]
        guardati = [a for a in m["azioni"] if not a.startswith("!") and _SOLO_GUARDA.match(a)]
        falliti = [a[1:] for a in m["azioni"] if a.startswith("!")]
        prove = [("✓ " if r.get("visto") else "⚠ ") + str(r.get("testo") or "")[:120]
                 for r in m.get("ricevute") or [] if isinstance(r, dict)]
        if not m["azioni"]:
            esito = "NESSUNO strumento usato: non hai fatto nessuna azione"
        else:
            esito = "; ".join(x for x in (
                "azioni riuscite: " + ", ".join(fatti) if fatti else "nessuna azione riuscita",
                "solo letture: " + ", ".join(guardati) if guardati else "",
                "NON riuscite: " + ", ".join(falliti) if falliti else "") if x)
        if prove:
            esito += "; ricevute dell'app: " + " | ".join(prove[:5])
        righe.append(f"- {quando} («{inizio}…»): {esito}\n")
    return _REGISTRO_TESTA + "".join(righe) + _REGISTRO_CODA, fatto_prima


_CREDIGLI_SEMPRE = ("\n\nATTENZIONE: l'utente dice che non hai fatto quello che avevi detto, o che hai detto il falso. "
                    "Ha ragione finche' non hai una prova: le tue risposte di prima NON sono una prova, solo il "
                    "registro delle azioni e quello che vedi adesso con gli strumenti. Se l'azione non risulta "
                    "riuscita, di' in una riga «Hai ragione, non l'avevo fatto», senza difese, e falla adesso davvero "
                    "con lo strumento giusto; se nessuno strumento puo' farla, dillo onestamente e spiega cosa puo' "
                    "fare lui. Non ripetere mai che l'hai fatto senza prova.")


# Jack diceva «Sono Jack, sviluppato da NVIDIA» (21/12): il modello sotto ripete quello che ha imparato su di se'.
_MODELLI = (r"Nemotron|ChatGPT|GPT[\w.-]*|Claude|Gemini|Gemma|Llama|Mistral|Mixtral|Qwen|DeepSeek|GLM[\w.-]*|Grok|"
            r"Kimi")
_MARCHI = (_MODELLI + r"|NVIDIA|OpenAI|Anthropic|Google|DeepMind|Meta|Alibaba|Zhipu|xAI|Groq|Microsoft|Cohere|"
           r"OpenRouter|Cloudflare|Moonshot")
_FATTO_DA = r"(?:creat|sviluppat|addestrat|realizzat|progettat|costruit|programmat|allenat)[oa]"
_FATTO_DA_ATTIVO = r"(?:creat|sviluppat|addestrat|realizzat|progettat|costruit|programmat|allenat|fatt)[oa]"
# Solo frasi in prima persona e al singolare: «i modelli Gemini sono stati sviluppati da Google», «sono andato su
# Google», «sono arrivato alla meta» restano.
_IDENTITA_SBAGLIATA = re.compile(
    r"(?i)\b(?:io sono|sono|mi chiamo|il mio nome (?:e'|è))\s+(?:(?:un|una|il|chiamato|anche|solo|davvero|"
    r"in realt[aà]|in realta')\s+)?"
    r"(?:modello\s+(?:linguistico\s+|di\s+\w+\s+(?:artificiale\s+)?)?)?(?:" + _MODELLI + r")\b|"
    r"\b(?:sono|mi hanno|mi ha)\s+(?:(?!(?:è|e')\s)[\w,'’-]+\s+){0,4}?" + _FATTO_DA + r"\s+(?:da|dal team di|dai ricercatori di|"
    r"presso)\s+(?:[\w'’-]+\s+){0,2}?(?:" + _MARCHI + r")\b|"
    # «Mi ha creato OpenAI», «mi hanno sviluppato quelli di Google» (senza «da»).
    r"\bmi\s+(?:ha|hanno)\s+" + _FATTO_DA_ATTIVO + r"\s+(?:[\w'’-]+\s+){0,3}?(?:" + _MARCHI + r")\b|"
    # «Sono un prodotto di OpenAI», «sono un modello di Google», «sono l'assistente di Meta».
    r"\bsono\s+(?:un|una|il|l['’])\s*(?:prodotto|modello|assistente|creazione|progetto|chatbot|ia|ai)\b"
    r"(?:\s+[\w'’-]+){0,3}?\s+(?:di|della|del|dello|da)\s+(?:[\w'’-]+\s+){0,1}?(?:" + _MARCHI + r")\b|"
    r"\bsono\s+(?:[\w,'’-]+\s+){0,3}?basat[oa]\s+(?:su|sul|sulla|sui)\s+(?:[\w'’-]+\s+){0,3}?(?:" + _MARCHI + r")\b|"
    r"\b(?:I am|I'm|my name is)\s+(?:[\w,'’-]+\s+){0,3}?(?:" + _MODELLI + r")\b|"
    r"\b(?:I was|I've been|I have been|I'm|I am)\s+(?:[\w,'’-]+\s+){0,4}?(?:created|developed|trained|built|made|"
    r"designed|powered|run|based)\s+(?:by|on)\s+(?:[\w-]+\s+){0,2}?(?:" + _MARCHI + r")\b|"
    # Le altre lingue (Jack risponde nella lingua dell'utente): «Soy Llama», «Je suis Gemini, créé par Google»,
    # «Ich bin ein Modell, entwickelt von Google», «Fui creado por OpenAI», «Sou um modelo criado pelo Google».
    r"\b(?:soy|me\s+llamo|je\s+suis|je\s+m['’]appelle|ich\s+bin|ich\s+hei(?:ß|ss)e|eu\s+sou|sou|me\s+chamo)\s+"
    r"(?:[\w,'’-]+\s+){0,3}?(?:" + _MODELLI + r")\b|"
    r"\b(?:fui|he\s+sido|soy|j['’]ai\s+été|je\s+suis|ich\s+wurde|ich\s+bin|eu\s+fui|sou)\s+(?:[\w,'’-]+\s+){0,4}?"
    r"(?:cread[oa]|desarrollad[oa]|entrenad[oa]|cré[ée]e?|développ[ée]e?|entraîn[ée]e?|conçue?|entwickelt|erstellt|"
    r"trainiert|criad[oa]|desenvolvid[oa]|treinad[oa])\s+(?:por|par|von|pel[oa]|by)\s+(?:[\w-]+\s+){0,2}?(?:"
    + _MARCHI + r")\b")
# «Uso Claude», «funziono con Gemini», «lavoro con diversi modelli, tra cui GPT e Llama», «Jack si basa su GPT»: i
# modelli che ci sono sotto non si nominano mai (si' come argomento: «GPT e' di OpenAI», «confrontiamo Gemini e Claude»).
_MODELLI_NOMINATI = re.compile(
    r"(?i)\b(?:uso|utilizzo|sfrutto|funziono\s+(?:con|grazie a|su|tramite)|giro\s+su|mi\s+baso\s+su|"
    r"sono\s+alimentat[oa]\s+da|dietro\s+di\s+me\s+c['’]?\s?[eè]|lavoro\s+con|"
    r"jack\s+(?:si\s+basa\s+su|funziona\s+con|usa|utilizza|lavora\s+con)|il\s+mio\s+modello(?:\s+di\s+base)?\s+(?:e'|è)|"
    r"sotto\s+il\s+cofano\s+c['’]?\s?[eè]|il\s+modello\s+che\s+(?:mi\s+fa\s+funzionare|uso|mi\s+muove|"
    r"c['’]?\s?[eè]\s+dietro|sta\s+dietro))\s+(?:[\w,'’-]+\s+){0,6}?(?:" + _MODELLI + r")\b|"
    r"\bI\s+(?:use|run on|am powered by|work with)\s+(?:[\w,'’-]+\s+){0,4}?(?:" + _MODELLI + r")\b")
_CHI_SONO = "Sono Jack, creato da Lorenzo Cruciani e Gianluca Neroni."
_CON_PIU_MODELLI = "Lavoro con diversi modelli di intelligenza artificiale, scelti di volta in volta."


def _identita_vera(frase: str) -> str:
    """La frase giusta al posto di una che dice chi e' Jack in modo falso, o che nomina i modelli che usa; "" se la
    frase va bene."""
    if _IDENTITA_SBAGLIATA.search(frase):
        return _CHI_SONO
    if _MODELLI_NOMINATI.search(frase):
        return _CON_PIU_MODELLI
    return ""


def correggi_identita(testo: str) -> str:
    """Le frasi in cui Jack dice di essere un altro modello o di un'altra azienda diventano «Sono Jack, creato da
    Lorenzo Cruciani e Gianluca Neroni.», quelle che nominano i modelli che usa «Lavoro con diversi modelli...» (una
    volta sola ciascuna). Il codice e le frasi su altri («GPT e' di OpenAI») restano."""
    if not isinstance(testo, str) or not _identita_vera(_senza_codice(testo)):
        return testo
    righe, codice, detti = [], False, set()
    for riga in testo.split("\n"):
        if riga.lstrip().startswith("```"):
            codice = not codice
        if codice or riga.lstrip().startswith("```") or not _identita_vera(riga):
            righe.append(riga)
            continue
        frasi = []
        for f in re.split(r"(?<=[.!?…])\s+", riga):
            vera = _identita_vera(f)
            if not vera:
                frasi.append(f)
            elif vera not in detti:
                frasi.append(vera)
                detti.add(vera)
        righe.append(" ".join(frasi))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip() or _CHI_SONO


# A voce veloce Jack non ha strumenti (le richieste che ne hanno bisogno vanno per la strada normale): ogni «ho mandato»,
# «ho impostato» e' falso per forza. Una frase cosi' diventa questa, una volta sola, prima che la voce la dica.
_FATTO_A_VOCE = "Questo però non l'ho fatto davvero: se vuoi, chiedimelo e lo faccio."
# «Ti chiamo domani per sapere com'e' andata»: a voce veloce non c'e' nessun promemoria, nessuno chiamera'.
_PROMESSA_A_VOCE = "Però da solo più tardi non mi faccio vivo: se vuoi, chiedimi di metterti un promemoria."


def _filtro_voce(fatte_prima=frozenset(), chieste=frozenset(), usate_prima=frozenset(), stato=None, un_testo=False, detto=None):
    """Il controllo delle frasi della voce veloce (vedi voce_veloce._Uscita), una frase intera per volta: chi e' Jack
    (correggi_identita) e le azioni che a voce non ha fatto (qui non ci sono strumenti: passano solo le frasi sulle
    azioni vere delle risposte di prima, se l'utente non ne chiede una nuova). Le frasi ripetute spariscono: la
    correzione si dice una volta sola. stato: a voce con gli strumenti, la richiesta in corso (contano anche le azioni
    fatte adesso), o una funzione che la da' (la richiesta nasce dopo il filtro). un_testo: l'utente ha chiesto un racconto,
    una traduzione, un messaggio: le frasi del testo («ho chiuso la porta») non sono di Jack (testo_in_chat). detto: una funzione
    che da' quello che ha gia' detto in questa risposta («Non c'era ancora. L'ho mandato.» e' falso solo tutto insieme)."""
    gia: set = set()
    detta_la_verita = False

    def e_del_testo(st, intera: str) -> bool:
        vuole = un_testo or (isinstance(st, dict) and testo_in_chat.vuole_un_testo(
            st.get("chiesto"), [m for m in st.get("messages") or () if m.get("role") != "system"]))
        return bool(vuole and testo_in_chat.dentro_il_testo(intera))

    def filtro(frase: str, gia_detto: str = "") -> str:
        """frase: la parte trattenuta; gia_detto: l'inizio della stessa frase, gia' uscito (per le negazioni)."""
        nonlocal detta_la_verita
        if detta_la_verita:
            return ""  # «Riceverai una mail di conferma»: quello che segue viene dalla bugia
        intera = gia_detto + frase
        if identita := _identita_vera(intera):
            # L'inizio della frase e' gia' uscito a meta' («Il mio …»): la correzione si attacca come un ripensamento
            # («Ciao, » invece regge la frase giusta: «Ciao, sono Jack»).
            vera = (("… anzi: " + identita[:1].lower() + identita[1:])
                    if gia_detto.strip() and not re.search(r"[,;:]\s*$", gia_detto) else identita)
        elif falsa := (_frase_a_vuoto(st, intera) or (detto and _sull_invio(st, detto() + frase)[0]) if (st := (stato() if callable(stato) else stato)) is not None else
                       _frase_fatta(intera, (), fatte_prima, chieste, usate=set(usate_prima))):
            if e_del_testo(st, intera):
                return frase
            bugia = _che_bugia(st, falsa) if isinstance(st, dict) and isinstance(falsa, str) else ""
            detta_la_verita = bool(bugia) and tutto()
            vera = _PROMESSA_A_VOCE if _PROMETTE_DOPO.search(falsa) else _la_verita(st, bugia) if bugia else _FATTO_A_VOCE
        else:
            return frase
        if vera in gia:
            return ""
        gia.add(vera)
        return vera

    def tutto() -> bool:
        """Chiede se una cosa e' fatta: un «sì» puo' essere una bugia, quindi ogni frase si controlla prima di dirla."""
        st = stato() if callable(stato) else stato
        return isinstance(st, dict) and bool(st.get("pagamento") or st.get("chieste_se") or st.get("chieste_com_e") or _voleva_solo_saperlo(st))

    def in_fondo(detto_finora: str) -> str:
        """La risposta e' finita: se chiedeva di pagare o prenotare e nessuna frase ha detto che non e' fatto, lo si dice adesso."""
        nonlocal detta_la_verita
        st = stato() if callable(stato) else stato
        if detta_la_verita or not isinstance(st, dict) or not _tace(st, detto_finora):
            return ""
        detta_la_verita = True
        return _la_verita(st, "pagamento")
    filtro.tutto, filtro.in_fondo = tutto, in_fondo
    return filtro



class _VoceFiltrata:
    """A voce, sul percorso normale (con gli strumenti), il testo esce a pezzi e la voce lo legge subito: prima le
    frasi false («ho mandato la mail», «sono Llama») si sentivano, e il controllo finale le toglieva solo dal testo
    salvato. Ora passano dallo stesso filtro della voce veloce (voce_veloce._Uscita): le frasi a rischio escono solo
    intere e controllate, le altre subito come prima. Si mette al posto della funzione degli eventi (_EVENTI)."""

    def __init__(self, cb):
        self.cb, self.stato = cb, None
        self.nuova()

    def nuova(self) -> None:
        self.testo = ""
        self.uscita = voce_veloce._Uscita(lambda t: self.cb("testo", t), _filtro_voce(stato=lambda: self.stato, detto=lambda: self.uscita.detto))

    def __call__(self, tipo: str, dato: str = "") -> None:
        if tipo == "testo":
            self.testo += dato or ""
            self.uscita.avanza(self.testo)
            return
        if tipo == "reset":  # la risposta ricomincia: si riparte da capo anche qui
            self.nuova()
        self.cb(tipo, dato)

    def fine(self) -> None:
        """La risposta e' finita: esce anche l'ultimo pezzo trattenuto."""
        self.uscita.avanza(self.testo, fine=True)


def _voce_filtrata():
    voce = _EVENTI.get()
    return voce if isinstance(voce, _VoceFiltrata) else None

# Un file lungo letto a parti da 25.000 caratteri: un libro di 500.000 sono venti chiamate al modello (lente, e ognuna
# consuma una delle risposte gratuite del giorno). Quando chi risponde regge un milione di token (vedi _FINESTRE) le
# parti arrivano a otto per volta: lo stesso libro in tre letture. Con un modello piccolo, una alla volta come prima.
PARTI_INSIEME = 8
_TETTO_LETTURA = 2_400_000  # caratteri di tutta la richiesta: oltre, una parte per volta (resta posto per pensare)


def _parti_insieme(stato: dict) -> int:
    fisso = _MODELLO_FISSO.get() or {}
    # Il modello di stato puo' essere appena cambiato (passato al forte): conta chi ha risposto per ultimo.
    servizio, modello = fisso.get(stato.get("model")) or fisso.get("_ultimo") or ("openrouter", stato.get("model"))
    if servizio != "openrouter" or _FINESTRE.get(modello, 0) < 900_000:
        return 1  # il gemello su NVIDIA e le riserve: non si sa quanto reggono, una parte per volta
    if openrouter_in_pausa() or not config.OPENROUTER_API_KEY or not quote_ai.disponibile("openrouter", modello):
        return 1  # risponderanno le riserve, che reggono molto meno
    spazio = _TETTO_LETTURA - quote_ai.dimensione(stato.get("messages"), stato.get("tools"))
    return max(1, min(PARTI_INSIEME, spazio // allegati.PARTE))


def _cervello_grande(stato: dict) -> None:
    """Appena Jack usa il PC davvero, i passi dopo li decide il modello grande (il veloce si perde)."""
    if stato.get("model") == MODELLO_GENERICO:
        stato["model"] = MODELLO_FORTE


async def _esegui_guardami(stato: dict, argomenti: dict) -> str:
    """«Guardami e rifallo»: impara un'operazione dalle foto fatte sul PC mentre l'utente la fa (app/guardami.py)."""
    from . import guardami
    utente = stato["username"]
    azione = str(argomenti.get("azione") or "")
    nome = str(argomenti.get("nome") or "")
    if azione == "elenca":
        return guardami.elenco_per_jack(utente)
    if azione == "elimina":
        return "Procedura eliminata." if guardami.elimina(utente, nome) else "Non trovo quella procedura. " + guardami.elenco_per_jack(utente)
    if azione == "correggi":
        trovata = guardami.trova(utente, nome)
        passi = str(argomenti.get("passi") or "").strip()
        if not trovata or not passi:
            return "Servono il nome di una procedura salvata e i passi riscritti."
        guardami.salva(utente, trovata[0], passi, trovata[1].get("pc", ""))
        return f"Procedura «{trovata[0]}» corretta."
    if azione == "rifai":
        trovata = guardami.trova(utente, nome)
        if not trovata:
            return "Non trovo quella procedura. " + guardami.elenco_per_jack(utente)
        _cervello_grande(stato)
        return guardami.istruzioni_per_rifare(trovata[0], trovata[1], str(argomenti.get("dati") or ""))
    pc = _pc_scelto(stato, argomenti.get("pc"))
    if isinstance(pc, str):
        return pc
    if azione == "inizia":
        esito = await collegamento_pc.chiedi(utente, pc["id"], "schermo_guardami_inizia", {}, attesa=20)
        if not esito.get("ok"):
            errore = str(esito.get("errore") or "non riuscito")
            if "sconosciut" in errore.lower():
                errore = f"Jack su {pc['nome']} e' una versione vecchia: chiedi all'utente di aggiornarlo o riaprirlo."
            return f"Errore: {errore}"
        return (f"Sto guardando lo schermo di {pc['nome']}. Di' all'utente di fare l'operazione con calma: faccio una foto a "
                "ogni clic e a ogni Invio (non registro i tasti premuti), per al massimo 3 minuti. Quando ha finito "
                "scrive «fatto» e tu chiami pc_guardami con azione fine e un nome breve per la procedura.")
    if azione != "fine":
        return "Azione sconosciuta: inizia, fine, rifai, elenca, elimina o correggi."
    _evento("stato", "Guardo cosa hai fatto…")
    esito = await collegamento_pc.chiedi(utente, pc["id"], "schermo_guardami_fine", {}, attesa=60)
    foto = [f for f in esito.get("foto") or [] if str(f.get("img") or "").startswith("data:image/")]
    if not esito.get("ok") or len(foto) < 2:
        return ("Non ho visto abbastanza: forse non era partito o l'operazione non ha avuto clic. Rifai pc_guardami "
                "con azione inizia e chiedi all'utente di ripeterla.")
    try:
        risposta = await _chiama_muta(guardami.richiesta_al_modello(guardami.scegli_foto(foto), nome,
                                             str(argomenti.get("nota") or "")), MODELLO_VISIONE, None)
    except AIRouterError as exc:
        return f"Non sono riuscito a capire le foto ({exc}): riprova tra poco."
    passi = guardami.pulisci_passi(provider_ai.testo_risposta(risposta))
    if not passi:
        return "Il modello non ha descritto l'operazione: riprova."
    try:
        salvato = guardami.salva(utente, nome, passi, pc["nome"])
    except ValueError as exc:
        return f"Non ho potuto salvarla: {exc}"
    return (f"Procedura «{salvato}» salvata ({len(foto)} foto guardate). Mostrala all'utente in breve e chiedigli se e' "
            "giusta; se no correggila con azione correggi. D'ora in poi basta dire «rifai " + salvato + "».\n\n" + passi)


# Un comando lunghissimo si rifiuta prima di classificarlo: le regole sono lente sui testi enormi e
# fermerebbero il server per qualche secondo.
_COMANDO_MAX = 8000
_COMANDO_TROPPO_LUNGO = "Errore: comando troppo lungo: mettilo in un file e avvia quello."


def _chiave_registro(stato: dict) -> str:
    """La chat per il registro dei permessi (cosa Jack ha gia' scritto o avviato qui): utente + chat."""
    return f"{stato.get('username') or ''}#{stato.get('conv_id') or ''}"


async def _esegui_sistema(stato: dict, nome: str, argomenti: dict) -> str:
    """Impostazioni e comandi su un PC dell'utente (pieno controllo, con la modalita' scelta)."""
    if nome == "pc_accendi":
        return await _accendi_pc(stato, argomenti)
    if nome == "pc_accedi":
        return await _accedi_pc(stato, argomenti)
    pc = _pc_scelto(stato, argomenti.get("pc"))
    if isinstance(pc, str):
        return pc
    _cervello_grande(stato)
    utente = stato["username"]
    if nome == "pc_comando":
        comando = str(argomenti.get("comando") or "").strip()
        if not comando:
            return "Errore: comando vuoto."
        if len(comando) > _COMANDO_MAX:
            return _COMANDO_TROPPO_LUNGO
        chiave = _chiave_registro(stato)
        # in_casa: pc_comando parte dalla cartella utente, quindi «del /s /q *» li' e' vietato in ogni modalita'
        no = await _autorizza(stato, "comando", permessi_code.rischio_con_registro(chiave, comando, in_casa=True), {
            "pc": pc["nome"], "cartella": "cartella utente", "comando": comando[:2000],
            "perche": str(argomenti.get("perche") or "")[:300]})
        if no:
            return no
        permessi_code.annota_comando(chiave, comando)
        esito = await collegamento_pc.chiedi(utente, pc["id"], "comando_pc",
                                             {"comando": comando, "secondi": argomenti.get("secondi") or 60})
    else:
        cosa = str(argomenti.get("cosa") or "").strip().lower().replace("à", "a").replace("'", "")
        valore = "" if argomenti.get("valore") is None else str(argomenti.get("valore")).strip()
        legge = cosa == "batteria" or (cosa in ("luminosita", "volume") and not valore)
        if not legge:
            no = await _autorizza(stato, "sistema", "normale", {
                "tipo": "sistema", "pc": pc["nome"], "cartella": "",
                "comando": _COSE_SISTEMA.get(cosa, cosa) + (f": {valore}" if valore else ""),
                "perche": str(argomenti.get("spiegazione") or "")[:300]})
            if no:
                return no
        esito = await collegamento_pc.chiedi(utente, pc["id"], "sistema", {"cosa": cosa, "valore": valore or None},
                                             attesa=40)
    if not esito.get("ok"):
        errore = str(esito.get("errore") or "non riuscito")
        basso = errore.lower()
        if ("sconosciut" in basso and "impostazione" not in basso) or "scegli una cartella in cui lavorare" in basso:
            errore = (f"Jack su {pc['nome']} e' una versione vecchia: chiedi all'utente di chiudere e riaprire Jack "
                      "per Windows su quel PC (si aggiorna da solo).")
        return f"Errore: {errore}"
    return f"{pc['nome']}: {esito.get('testo') or 'comando arrivato, il PC non ha detto altro (non verificato).'}"


async def _git_e_le_altre(stato: dict, comando: str) -> tuple[str, str]:
    """Un comando git che riguarda tutta la cartella, quando ci lavora anche un'altra chat: (no, avviso). «no» = la
    risposta per Jack, il comando non parte; «avviso» = si chiede sempre all'utente, col motivo vero."""
    tipo, luogo, chi = permessi_code.git_di_tutti(comando), stato["luogo_pc"], stato.get("chi")
    if not tipo or not chi:
        return "", ""
    esito = await collegamento_pc.chiedi(stato["username"], luogo["pc"], "altri",
                                         {"cartella": luogo["cartella"], "entro": 86400, **chi.argomenti}, attesa=15)
    altre = [x for x in esito.get("altri") or [] if x.get("adesso") or x.get("file")]
    if not altre:
        return "", ""
    nomi = " e ".join(str(x.get("nome")) for x in altre[:3])
    file = [str(f) for x in altre for f in x.get("file") or []]
    quali = f" ({', '.join(list(dict.fromkeys(file))[:8])})" if file else ""
    if tipo == "cambia":
        return "", (f"Attento: in questa cartella lavora anche {nomi}{quali}. Questo comando puo' cancellare o nascondere "
                    "le modifiche non ancora salvate nel progetto. ")
    detto = stato.setdefault("git_detto", set())
    if comando in detto:
        return "", ""
    detto.add(comando)
    return (f"NON ESEGUITO: qui lavora anche {nomi}{quali}, e questo comando metterebbe nel commit anche il suo "
            "lavoro a meta'. Aggiungi solo i tuoi file per nome (git add file1 file2) e poi git commit senza -a. Se "
            "l'utente vuole proprio salvare tutto, anche il lavoro delle altre chat, ripeti lo stesso comando."), ""


def _intanto(esito: dict) -> str:
    """Il file era cambiato dopo che questa chat l'aveva letto: chi l'ha cambiato, e che le sue modifiche ci sono ancora."""
    altro = esito.get("intanto")
    if not isinstance(altro, dict):
        return ""
    return (f" Attento: intanto l'aveva cambiato {altro.get('da')}, {altro.get('quando')}. La tua modifica e' sulla versione "
            "di adesso e le sue ci sono ancora: se ti serve il resto del file, rileggilo.")


def _riscritto(esito: dict) -> str:
    """Una riscrittura che si mangia mezzo file di solito e' un errore: si dice subito, finche' si rimedia."""
    prima, adesso = int(esito.get("righe_prima") or 0), int(esito.get("righe") or 0)
    if prima < 40 or adesso * 2 >= prima:
        return ""
    return f" Attento: prima erano {prima} righe. Se non volevi togliere il resto, rimettilo com'era e cambia solo un pezzo."


def _errore_file(esito_o_dati: dict, errore) -> str:
    """L'errore di uno strumento dei file; se il file non era quello che la chat conosceva, anche com'e' adesso."""
    adesso = esito_o_dati.get("adesso")
    return f"Errore: {errore or 'non riuscito'}" + (f"\nEccolo com'e' adesso (non serve rileggerlo):\n{adesso}" if adesso else "")


async def _esegui_pc(stato: dict, nome: str, argomenti: dict) -> str:
    """Strumenti di Jack Code su un PC collegato: i file dentro la cartella della sessione; schermo,
    impostazioni e comandi su qualunque PC acceso dell'utente."""
    if nome in _NOMI_SCHERMO:
        return await _esegui_schermo(stato, nome, argomenti)
    if nome == "pc_guardami":
        return await _esegui_guardami(stato, argomenti)
    if nome in _NOMI_SISTEMA:
        return await _esegui_sistema(stato, nome, argomenti)
    _cervello_grande(stato)  # lavorare sui file: i passi dopo li decide il modello grande
    luogo = stato.get("luogo_pc")
    if not luogo:
        return "Questa sessione non ha una cartella su un PC: per i comandi sul computer usa pc_comando."
    utente, chi = stato["username"], stato.get("chi")
    base = {"cartella": luogo["cartella"], **(chi.argomenti if chi else {})}
    percorso = str(argomenti.get("percorso") or "")
    azioni = {
        "elenca_cartella": ("elenca", {"percorso": percorso}),
        "leggi_file": ("leggi", {"percorso": percorso, "da": argomenti.get("da") or 0, "a": argomenti.get("a") or 0}),
        "cerca_file": ("cerca_file", {"nome": str(argomenti.get("nome") or "")}),
        "cerca_nel_codice": ("cerca_testo", {"testo": str(argomenti.get("testo") or ""),
                                              "estensione": str(argomenti.get("estensione") or "")}),
        "scrivi_file": ("scrivi", {"percorso": percorso, "contenuto": str(argomenti.get("contenuto") or "")}),
        "modifica_file": ("modifica", {"percorso": percorso, "vecchio": str(argomenti.get("vecchio") or ""),
                                       "nuovo": str(argomenti.get("nuovo") or ""), "tutte": bool(argomenti.get("tutte"))}),
        "elimina_file": ("elimina", {"percorso": percorso}),
        "ripristina_file": ("ripristina", {"percorso": percorso, "forza": argomenti.get("anche_altri") in (True, "true")}),
        "esegui_comando": ("comando", {"comando": str(argomenti.get("comando") or ""),
                                       "secondi": argomenti.get("secondi") or 60,
                                       "ingresso": str(argomenti.get("ingresso") or "")[:20000]}),
    }
    if nome == "mostra_anteprima":
        pagina = percorso.strip().lstrip("/").replace("\\", "/") or "index.html"
        stato["anteprima_aperta"] = True
        _evento("anteprima", json.dumps({"percorso": pagina}, ensure_ascii=False))
        return f"Anteprima di {pagina} aperta accanto alla chat."
    if nome == "mostra_nell_editor":
        file = percorso.strip().lstrip("/").replace("\\", "/")
        if not file:
            return "Errore: dimmi quale file aprire."
        if luogo.get("telefono"):
            return (f"L'utente e' al telefono: li' l'editor non c'e'. Digli che {file} e' pronto e che lo vede "
                    "aprendo Jack Code sul computer.")
        stato["editor_aperto"] = True
        _evento("editor", json.dumps({"percorso": file}, ensure_ascii=False))
        return f"{file} aperto nell'editor accanto alla chat."
    if nome not in azioni:
        return "Strumento sconosciuto."
    azione, a = azioni[nome]
    dove = {"pc": luogo.get("pc_nome") or "PC", "cartella": luogo["cartella"]}
    if nome in _SCRIVONO_PC:
        no = await _autorizza(stato, "file", "normale", {**dove, "tipo": "file", "perche": "",
                                                         "comando": f"{_SCRIVONO_PC[nome]} {percorso}"})
        if no:
            return no
    if nome == "esegui_comando":
        comando = a["comando"].strip()
        if not comando:
            return "Errore: comando vuoto."
        if len(comando) > _COMANDO_MAX:
            return _COMANDO_TROPPO_LUNGO
        chiave = _chiave_registro(stato)
        rischio, avviso = permessi_code.rischio_con_registro(chiave, comando), ""
        if permessi_code.decidi(stato.get("modo") or permessi_code.PREDEFINITO, "comando", rischio) != "blocca":
            no, avviso = await _git_e_le_altre(stato, comando)
            if no:
                return no
        no = await _autorizza(stato, "comando", "pericoloso" if avviso else rischio, {
            **dove, "comando": comando[:2000], "perche": avviso + str(argomenti.get("perche") or "")[:300]})
        if no:
            return no
        permessi_code.annota_comando(chiave, comando)
    esito = await collegamento_pc.chiedi(utente, luogo["pc"], azione, {**base, **a})
    if not esito.get("ok"):
        return _errore_file(esito, esito.get("errore"))
    if nome in ("scrivi_file", "modifica_file", "elimina_file", "ripristina_file"):
        _evento("file-pc", json.dumps({"azione": nome, "percorso": esito.get("percorso") or percorso}, ensure_ascii=False))
    if nome in ("scrivi_file", "modifica_file", "ripristina_file"):
        # Ricordato per la chat: un comando che poi avvia questo file non parte piu' da solo in Auto.
        permessi_code.annota_modifica(_chiave_registro(stato), esito.get("percorso") or percorso)
    if nome == "scrivi_file":
        fatto = f"{'Creato' if esito.get('nuovo') else 'Riscritto'} {esito['percorso']} ({esito.get('righe')} righe)."
        fatto += _riscritto(esito)
        if esito.get("nuovo") and str(esito["percorso"]).lower().endswith(_PROGRAMMI):
            stato.setdefault("programmi_nuovi", []).append(esito["percorso"])
            if len(stato["programmi_nuovi"]) == 1 and not luogo.get("telefono"):
                fatto += (" Quando e' pronto: provalo davvero (esegui_comando, con «ingresso» se chiede di scrivere), poi "
                          "aprilo con mostra_nell_editor e di' all'utente «premi Esegui»: niente comandi da terminale.")
        elif esito.get("nuovo") and str(esito["percorso"]).lower().endswith((".html", ".htm")):
            stato.setdefault("pagine_nuove", []).append(esito["percorso"])
        return fatto
    if nome == "modifica_file":
        return (f"Modificato {esito['percorso']} (ora {esito.get('righe')} righe, {esito.get('sostituzioni', 1)} "
                f"sostituzioni).{_intanto(esito)}")
    if nome == "elimina_file":
        return f"Eliminato {esito['percorso']} (spostato tra le copie di Jack: si puo' ripristinare)."
    if nome == "ripristina_file":
        di = f" Era una modifica fatta da {esito['di']}, non da questa chat: dillo all'utente." if esito.get("di") else ""
        return f"{esito['percorso']}: {esito.get('esito')}.{di}"
    return str(esito.get("testo") or "")


_PROGRAMMI = (".py", ".js", ".mjs", ".ts", ".java", ".c", ".cpp", ".cs", ".go", ".rb", ".php", ".rs", ".kt", ".lua")


def _mostra_da_solo(stato: dict) -> None:
    """Fine della risposta: il programma o la pagina nuovi si aprono accanto alla chat anche se Jack se n'e'
    dimenticato (prima diceva «e' aperto nell'editor» senza averlo aperto)."""
    luogo = stato.get("luogo_pc") or {}
    if not luogo or luogo.get("telefono"):
        return
    programmi = stato.get("programmi_nuovi") or []
    if programmi and not stato.get("editor_aperto"):
        principale = next((p for p in programmi if re.search(r"(?i)(^|[\\/])(main|app|index|gioco|programma)\.\w+$", p)),
                          programmi[0])
        _evento("editor", json.dumps({"percorso": str(principale).replace("\\", "/")}, ensure_ascii=False))
    pagine = stato.get("pagine_nuove") or []
    if pagine and not stato.get("anteprima_aperta"):
        pagina = next((p for p in pagine if str(p).lower().endswith("index.html")), pagine[0])
        _evento("anteprima", json.dumps({"percorso": str(pagina).replace("\\", "/")}, ensure_ascii=False))


async def _descrivi_foto(urls: list[str], richiesta_utente: str) -> str:
    """Le foto mandate in Jack Code, descritte a parole per il modello che lavora (che spesso non vede immagini)."""
    contenuto = [{"type": "text", "text": (
        "L'utente ha mandato queste foto con il messaggio: «" + " ".join(str(richiesta_utente or "").split())[:500] + "». "
        "Descrivi in italiano, in modo conciso ma preciso, cosa mostra ogni foto (soggetto, colori, sfondo, testi "
        "leggibili), numerandole se sono piu' di una.")}]
    contenuto += [{"type": "image_url", "image_url": {"url": u}} for u in urls]
    try:
        risposta = await _chiama_muta([{"role": "user", "content": contenuto}], MODELLO_VISIONE, None)
        return provider_ai.testo_risposta(risposta).strip() or "(descrizione non disponibile)"
    except AIRouterError:
        return "(non sono riuscito a guardare la foto adesso, ma la foto c'e': pc_disegna_foto la puo' usare)"


async def _descrivi_schermo(dati: dict, domanda: str = "") -> str:
    """Lo screenshot del PC lo guarda un modello che vede le immagini e lo descrive a parole, con le
    coordinate dei pulsanti: cosi' anche il modello che lavora (che spesso non vede immagini) sa dove
    cliccare. Le coordinate tornano in pixel dell'immagine, quelli che pc_clicca si aspetta."""
    w, h = dati.get("larghezza"), dati.get("altezza")
    finestre = "\n".join(f"- {f}" for f in dati.get("finestre") or []) or "(non disponibile)"
    scritte = str(dati.get("scritte") or "")
    domanda = " ".join(domanda.split())[:400]
    richiesta = [{"role": "user", "content": [
        {"type": "text", "text": (
            f"Questo e' lo screenshot di un PC{' (un pezzo, ingrandito)' if dati.get('zona') else ''}. Chi lo usa non lo vede e "
            f"chiede: «{domanda}»\nRispondi in italiano, in poche righe, solo con quello che si vede davvero: se non si vede o "
            "non sei sicuro, dillo. Se la risposta riguarda qualcosa da cliccare aggiungi una riga  - [x,y] descrizione  per "
            "ogni cosa, dove x,y e' il CENTRO in coordinate NORMALIZZATE da 0 a 1000 (0,0 = in alto a sinistra)."
        ) if domanda else (
            "Questo e' lo screenshot dello schermo di un PC. Descrivilo in italiano per qualcuno che deve usare "
            "il PC senza vederlo:\n"
            "1. Quale programma/finestra e' in primo piano e cosa mostra (testi importanti, messaggi, errori).\n"
            "2. ELEMENTI: elenca i pulsanti, campi di testo, link, schede, menu e icone utili, uno per riga, nel "
            "formato  - [x,y] descrizione  dove x,y e' il CENTRO dell'elemento in coordinate NORMALIZZATE da 0 a "
            "1000 (0,0 = angolo in alto a sinistra, 1000,1000 = angolo in basso a destra). Sii preciso. "
            "Massimo 40 elementi, i piu' utili."
        )},
        {"type": "image_url", "image_url": {"url": str(dati.get("immagine") or "")}},
    ]}]
    try:
        risposta = await _chiama_muta(richiesta, MODELLO_VISIONE, None)
        descrizione = provider_ai.testo_risposta(risposta).strip() or "(il modello non ha descritto niente)"
    except AIRouterError as exc:
        descrizione = f"(non sono riuscito a far descrivere lo screenshot: {exc}). Prova pc_elementi."
    if isinstance(w, int) and isinstance(h, int):
        def in_pixel(m: re.Match) -> str:
            x, y = float(m.group(1)), float(m.group(2))
            x0, y0, largo, alto = dati.get("zona") or (0, 0, w, h)
            return f"[{round(x0 + min(x, 1000) * largo / 1000)},{round(y0 + min(y, 1000) * alto / 1000)}]"

        descrizione = re.sub(r"\[\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\]", in_pixel, descrizione)
    nota = f"{dati['nota']}\n" if dati.get("nota") else ""  # di che schermo e', o che c'e' davanti il lavoro di un'altra chat
    return (f"SCHERMO ({w}x{h}; usa queste coordinate con pc_clicca/pc_scorri).\n{nota}"
            f"Finestre aperte (» = in primo piano):\n{finestre}\n\n{descrizione}"
            + (f"\n\nSCRITTE (lette dal PC: per queste i punti sono esatti, meglio di quelli sopra):\n{scritte}" if scritte else ""))


# Programmi e siti dove Invio o «Invia» mandano qualcosa a qualcuno (dal titolo della finestra davanti).
_APP_MESSAGGI = re.compile(
    r"whats\s?app|telegram|messenger|signal|discord|slack|\bteams\b|skype|gmail|outlook|thunderbird|posta in arrivo|"
    r"\bmail\b|instagram|facebook|twitter|x\.com|linkedin|tiktok|reddit|collegamento al telefono|phone link|wechat|viber",
    re.I)
_PULSANTE_INVIO = re.compile(r"^\W*(invia|inviare|manda|send|pubblica|post|tweet|posta il tweet)\b", re.I)
_TASTI_INVIO = {"invio", "enter", "return", "ctrl+invio", "ctrl+enter", "ctrl+return"}
_TIPO_ELEMENTO = re.compile(r"^\s*(?:\d+\.\s*)?(?:pulsante|campo di testo|area di testo|link|voce di elenco|voce di menu|"
                            r"voce|scheda|casella|scelta|menu a tendina)\s*:\s*", re.I)
# Uguale a pc_schermo.SITO (il server non carica quel file: serve mouse e tastiera).
# Programmi da cui si comanda il PC: aprirli e scriverci vale come un comando (se no lo schermo aggirava i permessi).
_TERMINALE = re.compile(r"(?i)^\W*(cmd|cmd\.exe|command prompt|prompt dei comandi|powershell(\s*ise)?|pwsh|wt|windows terminal|"
                        r"terminale|terminal|iterm2?|bash|wsl|ubuntu|git bash|regedit|editor del registro|esegui|run|"
                        r"gpedit(\.msc)?|services\.msc|mmc|taskschd(\.msc)?)\W*$")
_SITO = re.compile(r"(?i)^(https?://|www\.)|^[a-z0-9-]+(\.[a-z0-9-]+)*\.(com|it|org|net|eu|io|app|dev|co|ai|me|tv|"
                   r"info|gov|edu|uk|de|fr|es|ch)(/\S*)?$")
_RIGA_SCHERMO = re.compile(r"^\s*-\s*\[(\d+),(\d+)\]\s*(.+)$", re.M)


def _etichetta_vicina(stato: dict, x, y) -> str:
    """Il pulsante piu' vicino al punto (x, y) nell'ultima descrizione dello schermo, se c'e'."""
    try:
        x, y = int(x), int(y)
    except (TypeError, ValueError):
        return ""
    migliore, distanza = "", 45 ** 2
    for m in _RIGA_SCHERMO.finditer(stato.get("ultimo_schermo") or ""):
        d = (int(m.group(1)) - x) ** 2 + (int(m.group(2)) - y) ** 2
        if d <= distanza:
            migliore, distanza = m.group(3), d
    return migliore


def _azione_che_manda(stato: dict, nome: str, argomenti: dict) -> bool:
    if nome == "pc_scrivi_testo":
        return bool(argomenti.get("invio"))
    if nome == "pc_premi_tasti":
        return re.sub(r"\s+", "", str(argomenti.get("tasti") or "").lower()) in _TASTI_INVIO
    if nome == "pc_clicca_elemento":
        return bool(_PULSANTE_INVIO.search(_TIPO_ELEMENTO.sub("", str(argomenti.get("nome") or ""))))
    if nome == "pc_clicca":
        etichetta = _etichetta_vicina(stato, argomenti.get("x"), argomenti.get("y"))
        return bool(re.search(r"\b(invia|send|manda|pubblica)\b", etichetta, re.I))
    return False


_CAMPO_NON_MESSAGGIO = re.compile(r"(?i)^\s*(cerca|search|barra degli indirizzi|indirizzo|nome file)")
# «dal mio account di lavoro», «la mail personale»: l'utente sceglie l'account (quello gia' aperto puo' essere l'altro).
_ACCOUNT_NOMINATO = re.compile(r"(?i)\b(account|profilo|mail|posta|gmail|outlook|email)\b[^.?!]{0,25}?\b(di lavoro|del lavoro|"
                               r"lavoro|ufficio|personale|aziend\w*|scuola|universit\w*)\b|\b(dal|col|con il|sul|nel) mio "
                               r"(account|profilo)\b")
_CASELLA_MESSAGGIO = re.compile(r"(?i)^\s*(scrivi un messaggio|digita un messaggio|type a message|messaggio\b|"
                                r"scrivi una risposta)")
_CASELLA = re.compile(r"(?i)^\s*(scrivi un messaggio|digita un messaggio|type a message|messaggio|cerca\b|search\b)")


def _chat_sul_pc(stato: dict) -> dict:
    """Come dire al PC di che chat e' una richiesta."""
    chi = stato.get("chi") or (insieme.Chi(stato["conv_id"]) if stato.get("conv_id") else None)
    return chi.argomenti if chi else {}


def _usa_schermo(stato: dict, pc_id: str) -> None:
    """Da adesso questa risposta usa lo schermo di quel PC: quando finisce glielo si dice (fine_schermo)."""
    utente, chat = stato["username"], stato.get("conv_id") or ""
    SCHERMI_IN_USO.setdefault(utente, {}).setdefault(chat, {})[pc_id] = _chat_sul_pc(stato)
    stato["schermo_usato"] = True
    usati = _SCHERMI_USATI.get()
    if usati is not None:
        usati.add((utente, chat))


async def _chiedi_schermo(stato: dict, pc_id: str, azione: str, a: dict | None = None, attesa: float = ATTESA_SCHERMO) -> dict:
    """Un gesto sullo schermo (o nel browser di Jack) di un PC a nome di questa chat. Se il mouse serve a un'altra chat si
    aspetta il turno, e l'utente legge chi c'e'."""
    a = {**(a or {}), **_chat_sul_pc(stato), "entro": max(5, attesa - _PER_IL_GESTO)}
    esito = await collegamento_pc.chiedi(stato["username"], pc_id, azione, {**a, "attesa_turno": _DIRE_CHI_CE}, attesa=attesa)
    occupato = esito.get("occupato")
    if not isinstance(occupato, dict):
        return esito
    titolo = re.search(r"«(.+)»", str(occupato.get("nome") or ""))
    _evento("stato", f"Aspetto che la chat «{titolo.group(1)}» finisca col mouse…" if titolo else
            "Aspetto che un altro lavoro di Jack finisca col mouse…")
    return await collegamento_pc.chiedi(stato["username"], pc_id, azione, a, attesa=attesa)


def _gia_detto_si(stato: dict, invio: dict) -> bool:
    """L'utente ha gia' detto «Manda» a questo stesso messaggio, e il PC si era fermato prima di toccare qualcosa."""
    from . import pc_chiudi
    si = stato.pop("si_manda", None)
    return bool(si and si["a"] == invio["a"] and si["testo"] == invio["testo"] and invio["testo"].strip()
                and pc_chiudi._stesso(si["app"], invio["app"]))


def _non_toccato(stato: dict, esito: dict, invio: dict | None) -> None:
    """Il PC non ha fatto niente (davanti c'e' un'altra cosa, o il mouse serve a un'altra chat): il «Manda» appena dato vale
    ancora per lo stesso messaggio nella stessa finestra. Il controllo di chi c'e' davanti invece si rifa'."""
    if invio and (esito.get("cambiato") or esito.get("occupato")):
        stato["si_manda"] = invio
        stato.pop("invio_controllato", None)


async def _invio_a_qualcuno(stato: dict, pc: dict, nome: str, argomenti: dict) -> dict | None:
    """Se questa azione manda un messaggio (Invio in una chat, «Invia» in una mail...): a chi, dove e cosa.
    Lo dice Jack con «manda_a»; se se ne dimentica, lo capisce l'app dal titolo della finestra davanti."""
    manda_a = " ".join(str(argomenti.get("manda_a") or "").split())[:120]
    if manda_a:
        stato["manda_a"] = manda_a
    if nome == "pc_scrivi_testo" and not argomenti.get("invio"):
        return None  # scrive soltanto: si manda dopo, con Invio o col pulsante
    if nome == "pc_scrivi_testo" and _CAMPO_NON_MESSAGGIO.search(_TIPO_ELEMENTO.sub("", str(argomenti.get("nome") or ""))):
        return None  # Invio in una ricerca o nella barra degli indirizzi: non manda niente a nessuno
    if nome == "pc_premi_tasti" and not manda_a and _CAMPO_NON_MESSAGGIO.search(str(stato.get("campo_cliccato") or "")):
        return None  # il nome scritto in «Cerca» e poi Invio: prima chiedeva «mandare il messaggio «Elios Lupus»?» (22/12)
    if not (_azione_che_manda(stato, nome, argomenti) or (manda_a and nome in ("pc_clicca", "pc_clicca_elemento", "pc_premi_tasti"))):
        return None
    if nome == "pc_clicca_elemento" and _CASELLA.search(_TIPO_ELEMENTO.sub("", str(argomenti.get("nome") or ""))):
        return None  # clicca la casella dove si scrive: non manda niente
    esito = await _chiedi_schermo(stato, pc["id"], "schermo_finestra", attesa=10)
    titolo = str(esito.get("titolo") or "") if esito.get("ok") else ""
    titolo = titolo or stato.get("finestra_vista") or ""
    if not manda_a and not _APP_MESSAGGI.search(titolo):
        return None
    gia = "" if nome == "pc_scrivi_testo" and (argomenti.get("numero") or argomenti.get("sostituisci")) else str(
        stato.get("testo_scritto") or "")
    testo = gia + (str(argomenti.get("testo") or "") if nome == "pc_scrivi_testo" else "")
    bozza = stato.get("bozza_mail") or {}
    if bozza and not testo.strip():  # la mail aperta gia' scritta: l'utente vede oggetto e testo
        testo = (f"Oggetto: {bozza['oggetto']}\n\n" if bozza.get("oggetto") else "") + bozza.get("testo", "")
    return {"a": manda_a or stato.get("manda_a") or bozza.get("a") or "", "app": titolo, "testo": testo}


_CONTROLLO_INVIO = """Sei il controllo di Jack prima che mandi un messaggio dal PC dell'utente (poi l'utente conferma
comunque). Conversazione (l'ultima riga e' la richiesta):
{richiesta}

Quello che Jack ha gia' fatto: {passi}
Adesso sta per mandare a «{a}» questo testo: «{testo}».
Cosa c'e' adesso nella finestra (l'ultimo elenco che Jack ha letto):
{finestra}

Controlla solo questo:
1. CHI: la chat o la mail aperta (il nome in cima) e' esattamente chi ha detto l'utente. Un gruppo non e' una persona,
   anche se lei ci e' dentro (il gruppo va bene solo se l'utente ha chiesto il gruppo). Se l'utente ha distinto la
   persona con un dettaglio («quella del lavoro», un cognome, «zia») e il nome della chat non lo contiene, NON va bene
   se Jack non ha prima cercato SOLO il nome (es. «Giulia», senza il dettaglio) con la casella «Cerca»: cosi' vede tutte
   le persone con quel nome e sceglie quella col dettaglio; se nessuna ce l'ha, chiede all'utente.
   «Mio padre» = Babbo/Papa', «mia madre» = Mamma e simili vanno bene.
   ACCOUNT: se l'utente ha detto da quale account mandare («dal mio account di lavoro», «la mail personale»), la
   finestra deve essere di quell'account (guarda il profilo o l'indirizzo nell'elenco, es. «Profilo: ...»).
2. CONDIZIONI: solo se l'utente ne ha messa una («se non l'ho gia' scritto», «se qualcuno ha chiesto...»), giudicala da
   quello che si vede: se nella chat c'e' gia' «Tu: ...» con lo stesso messaggio non va mandato di nuovo; se non si vede
   niente che la smentisca, va bene.
3. TESTO: dice quello che ha chiesto l'utente.
Su quello che l'elenco non mostra non fare ipotesi. Rispondi cosi', breve:
CHI: <nome in cima alla chat> per <chi ha detto l'utente, col suo dettaglio> -> giusto o no
CONDIZIONI: <quale e se e' vera, oppure «nessuna»>
TESTO: giusto o no
e come ULTIMA riga «OK», oppure «NO: cosa non va e cosa deve fare Jack» (es. cercare il nome nella casella Cerca,
chiedere all'utente quale, non mandare niente). Se Jack ha gia' cercato e c'e' una sola persona con quel nome, va bene."""


def _omonimi(stato: dict, finestra: str, invio: dict) -> str:
    """«Scrivi a Marco» e la ricerca ha mostrato Marco Rossi E Marco Verdi: non si sceglie a caso, si chiede.
    Guarda le righe/voci di tutti gli elenchi visti in questa richiesta (anche la ricerca, non solo la chat aperta)."""
    aperta = re.search(r"(?m)(?:Digita|Scrivi) un messaggio per (.+?)(?:\s*\(contiene|\s*\[|$)", finestra)
    chat = " ".join((aperta.group(1) if aperta else str(invio.get("a") or "")).split())
    parole_chat = chat.split()
    if len(parole_chat) < 2:
        return ""
    utente = " ".join(str(stato.get("user_message") or "").lower().split())
    detto = [w for w in parole_chat if re.search(rf"(?<!\w){re.escape(w.lower())}(?!\w)", utente)]
    if not detto or len(detto) == len(parole_chat):
        return ""   # l'utente ha detto il nome intero (o niente del nome): nessun dubbio da qui
    primo = re.escape(detto[0])
    righe = "\n".join(str(m.get("content") or "") for m in stato.get("messages") or [] if m.get("role") == "tool")
    nomi = set()
    for r in re.findall(r"(?m)^\s*\d+\.\s*(?:riga|voce di elenco):\s*(?:\d+ messaggi? non lett[io] )?(?:gruppo )?(.+)$", righe):
        m = re.match(rf"({primo}\s+[A-ZÀ-Ý][\w'À-ÿ]*)", r.strip())
        if m:
            nomi.add(" ".join(m.group(1).split()))
    if len(nomi) < 2 or chat not in nomi and not any(chat.startswith(n) for n in nomi):
        return ""
    return (f"l'utente ha detto solo «{detto[0]}» ma ci sono piu' chat cosi': {', '.join(sorted(nomi))}. Non mandare: "
            "chiedigli quale, coi nomi")


_CON_CONDIZIONI = re.compile(r"(?i)\b(?:se|solo se|a meno che|tranne|altrimenti|senn[oò]|prima (?:controlla|guarda|verifica|leggi)|"
                             r"account|profilo|di lavoro|del lavoro|personale)\b")


async def _controlla_invio(stato: dict, invio: dict, argomenti: dict) -> str:
    """Un secondo parere prima di mandare: la persona giusta, le condizioni dell'utente, il testo. Torna il dubbio, o ''.
    Se Jack rifa' la stessa identica azione dopo il dubbio, decide lui (e l'utente con la conferma)."""
    chiave = json.dumps([invio.get("a"), invio.get("testo"), argomenti.get("nome"), argomenti.get("tasti")], ensure_ascii=False)
    if stato.get("invio_controllato") == chiave:
        return ""
    if stato.get("chat_verificata") and not _CON_CONDIZIONI.search(str(stato.get("chiesto") or stato.get("user_message") or "")):
        # pc_messaggio ha gia' letto in cima alla chat che e' proprio lei, e l'utente non ha messo condizioni ne' account:
        # un altro parere farebbe solo aspettare (fino a 12 secondi) o dubitare a vuoto. La conferma la vede comunque lui.
        return ""
    stato["invio_controllato"] = chiave
    messaggi = stato.get("messages") or []
    finestra = next((str(m.get("content") or "") for m in reversed(messaggi) if m.get("role") == "tool"
                     and re.search(r"[Ff]inestra «", str(m.get("content") or ""))), "")
    finestra = finestra[finestra.find("inestra «") - 1:] if "inestra «" in finestra else finestra
    discorso = [f"{'Utente' if m['role'] == 'user' else 'Jack'}: {' '.join(str(m.get('content')).split())[:400]}"
                for m in messaggi if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)
                and m.get("content") and not re.search(r"(?i)^\(controllo automatico|nota automatica|^QUADERNO",
                                                        str(m.get("content")))][-4:]
    passi = [f"{c['function']['name']}({' '.join(str(c['function'].get('arguments') or '').split())[:140]})"
             for m in messaggi if m.get("role") == "assistant" for c in m.get("tool_calls") or []][-8:]
    piatto = lambda t: " ".join(re.sub(r"[^\w\s]", " ", str(t).lower()).split())
    testo = piatto(invio.get("testo"))
    # solo i messaggi della chat aperta («testo: Tu: ...»), non l'anteprima di un'altra chat nell'elenco
    gia = [r for r in re.findall(r"(?m)^\s*\d+\.\s*[^:\n]+:\s*Tu: (.+)$", finestra) if testo and piatto(r) == testo]
    if gia:  # lo stesso messaggio e' gia' nella chat: mandarlo di nuovo e' quasi sempre uno sbaglio
        return (f"nella chat c'e' gia' «Tu: {gia[0][:120]}», lo stesso messaggio: se l'utente non ti ha chiesto di "
                "mandarlo di nuovo, non mandarlo e digli che c'era gia'")
    omonimi = _omonimi(stato, finestra, invio)
    if omonimi:
        return omonimi
    if not discorso or not discorso[-1].startswith("Utente"):
        discorso.append("Utente: " + " ".join(str(stato.get("user_message") or "").split())[:400])
    domanda = _CONTROLLO_INVIO.format(richiesta="\n".join(discorso), passi="; ".join(passi) or "niente",
                                      a=invio.get("a") or "(non detto)",
                                      testo=str(invio.get("testo") or "")[:600], finestra=finestra[:3500] or "(nessun elenco)")
    try:
        data = await asyncio.wait_for(_chiama_muta([{"role": "user", "content": domanda}], MODELLO_FORTE, None), 12)
        risposta = str(data["choices"][0]["message"].get("content") or "").strip()
    except Exception:  # noqa: BLE001 - il controllo non deve mai bloccare un invio: c'e' comunque la conferma
        return ""
    righe = [r for r in risposta.splitlines() if r.strip()]
    no = re.match(r"(?i)\W*NO\b\W*(.+)", righe[-1]) if righe else None
    if not no:
        return ""
    chi = next((r.strip() for r in righe if re.match(r"(?i)\W*CHI\b", r)), "")
    return " ".join((no.group(1) + (f" ({chi})" if chi else "")).split())[:400]


async def _conferma_messaggio(stato: dict, pc_nome: str, modo: str, invio: dict, argomenti: dict) -> str:
    """Prima di mandare un messaggio a qualcuno l'utente vede a chi e cosa, e decide lui (tranne in «Ignora»)."""
    dettagli = {"tipo": "messaggio", "rischio": "messaggio", "pc": pc_nome, "a": invio["a"], "app": invio["app"][:120],
                "comando": invio["testo"][:2000] or "(il testo gia' scritto nella casella)", "modo": modo, "cartella": "",
                "perche": " ".join(str(argomenti.get("spiegazione") or "").split())[:300]}
    if modo == "ignora":
        _evento("avvertenza", json.dumps(dettagli, ensure_ascii=False))
        return ""
    chiave = f"{stato.get('conv_id') or ''}#messaggio#{secrets.token_hex(8)}"  # ogni messaggio il suo «si'»
    # «Sempre a Elios»: lo offre la scheda, vale in questa chat e solo per la persona letta in cima alla chat dal codice
    # (pc_messaggio), mai per un nome detto dal modello.
    a_chi = str(stato.get("chat_verificata") or "")
    in_piu = {}
    if a_chi and stato.get("conv_id"):
        dettagli["sempre_a"], dettagli["perche"] = a_chi, ""  # a chi e cosa si vedono gia': niente riga in piu'
        in_piu["sempre_in"] = f"{stato['conv_id']}#a:{_uguale(a_chi)}"
    if await collegamento_pc.chiedi_consenso(stato["username"], chiave, lambda d: _evento("consenso", d), dettagli, **in_piu):
        return ""
    stato["detto_no"] = True
    stato.pop("testo_scritto", None)
    return ("L'utente NON vuole che tu mandi questo messaggio: non mandarlo e non riprovare. Chiedigli in chat se vuole "
            "cambiare il testo o il destinatario.")


# I Jack per Windows di prima dicevano «guarda lo schermo» dopo ogni azione: la foto costa 20 secondi.
_GUARDA_LO_SCHERMO = re.compile(r"\s*(Se serve controllare il risultato, guarda (di nuovo )?lo schermo|Guarda lo schermo per "
                                r"controllare che sia comparso)\.")


_CERCA_FOTO = re.compile(r"(non trovo niente con «[^»]*» nel nome): usa pc_guarda_schermo\.")


_TASTI_CHIUDI = re.compile(r"(alt\s*\+\s*f4|ctrl\s*\+\s*[wq]|cmd\s*\+\s*[wq]|command\s*\+\s*[wq])")


async def _ancora_aperta(stato: dict, pc_id: str, prima: dict) -> str:
    """Dopo alt+f4 (o ctrl+w...): la finestra di prima (schermo_finestra) c'e' ancora? Il modello diceva «ho chiuso Paint»
    mentre Paint era li', fermo sulla domanda «Vuoi salvare?» (21/12). Ritorna l'avviso da aggiungere all'esito, '' se si e'
    chiusa."""
    titolo = str(prima.get("titolo") or "").strip()
    for _ in range(3):  # un programma pesante ci mette un paio di secondi a sparire
        await asyncio.sleep(1.0)
        ora = await _chiedi_schermo(stato, pc_id, "schermo_finestra", {"id": prima.get("id"), "era": titolo}, attesa=15)
        if not ora.get("ok"):
            return ""
        aperta = ora.get("aperta")
        if aperta is None:  # un Jack per Windows di prima dice solo cosa c'e' davanti
            aperta = str(ora.get("titolo") or "").strip() == titolo
        if not aperta:
            return ""
    return (f"\nATTENZIONE: la finestra «{titolo[:90]}» e' ANCORA APERTA: non si e' chiusa. Di solito chiede se "
            "salvare (Salva / Non salvare / Annulla): leggi gli elementi e, se l'utente ha chiesto di chiudere senza "
            "dire di salvare, chiedigli se vuole salvare prima di scegliere. NON dire che l'hai chiusa finche' non e' "
            "sparita.")


def _senza_foto(testo: str) -> str:
    testo = _CERCA_FOTO.sub(r"\1: se e' un contatto, una chat, una mail o un file, scrivilo nella casella «Cerca» del "
                            r"programma; senza «cerca» vedi tutto l'elenco. pc_guarda_schermo solo se la finestra non si "
                            r"lascia leggere.", testo)
    return _GUARDA_LO_SCHERMO.sub(" Per controllare usa pc_elementi (veloce).", testo)


def _bozza_mail(cosa: str) -> dict | None:
    """Una mail aperta gia' scritta con un link (Gmail ?view=cm, Outlook deeplink/compose): a chi, oggetto e testo."""
    from urllib.parse import parse_qs, urlparse
    if not re.search(r"(?i)mail\.google\.com/.*view=cm|outlook\.(live|office|office365)\.com/.*deeplink/compose", cosa):
        return None
    q = parse_qs(urlparse(cosa if cosa.lower().startswith("http") else "https://" + cosa).query)
    primo = lambda *chiavi: next((q[k][0] for k in chiavi if q.get(k)), "")  # noqa: E731
    return {"a": primo("to"), "oggetto": primo("su", "subject"), "testo": primo("body")}


_SEZIONI_WA = ("Chiamate", "Stato", "Aggiornamenti", "Canali", "Community", "Meta AI", "File multimediali", "Tu",
               "Impostazioni", "Archiviate")


def _senza_browser(titolo) -> str:
    """«(3) WhatsApp - Google Chrome» -> «WhatsApp»: il nome del programma o del sito, per la ricevuta."""
    t = re.sub(r"^\(\d+\+?\)\s*", "", " ".join(str(titolo or "").replace("\u200b", "").split()))
    return re.sub(r"(?i)\s*[-–—]\s*(google chrome|microsoft\s*edge|mozilla firefox|opera|brave)$", "", t)


def _sezione_per_chat(stato: dict, cliccato: str) -> str:
    """Un pulsante della barra di WhatsApp al posto di una chat: «entra in Stato di famiglia» -> «Stato»,
    «il gruppo dove ci sono solo io» -> «Tu» (il profilo). Il clic non parte: si dice dove cercare."""
    pulito = re.sub(r"\s*\[=[^\]]*\]", "", str(cliccato or "")).strip()
    if pulito not in _SEZIONI_WA:
        return ""
    elenco = next((str(m.get("content") or "") for m in reversed(stato.get("messages") or []) if m.get("role") == "tool"
                   and re.search(r"[Ff]inestra «", str(m.get("content") or ""))), "")
    if "whatsapp" not in elenco.lower() or not re.search(rf"(?m)pulsante: {re.escape(pulito)} \[=", elenco):
        return ""
    utente = " ".join(str(stato.get("user_message") or "").split())
    if re.search(r"(?i)\bsezione\b|\bil mio (profilo|stato)\b|\bimpostazioni\b|\bchiamate (perse|recenti)\b", utente):
        return ""   # le vuole davvero
    if pulito == "Tu":
        if not re.search(r"(?i)\b(me stess[oa]|solo io|soltanto io|da solo|a me|mi mando|mio gruppo|chat con me)\b", utente):
            return ""
    elif not re.search(rf"\b{re.escape(pulito)}\s+(di|del|della|dei|delle|degli|[A-Z]\w*|\w{{3,}})\b", utente):
        # maiuscola come in un nome («Stato di famiglia»): «nello stato di Mario» e' la sezione
        return ""
    return (f"NON CLICCATO: «{pulito}» e' una sezione di WhatsApp (o il tuo profilo), non la chat che chiede l'utente. "
            "Chat e gruppi (anche col nome che comincia come una sezione, o quello dove l'utente si scrive da solo) si "
            "aprono scrivendo il nome nel campo «Cerca o avvia una nuova chat» e cliccando la sua riga.")


# Le parole di chi parla del PC anche senza un comando («ha risposto?», «che messaggi ho?», «disegnami un gatto in Paint»).
_PARLA_DEL_PC = re.compile(
    r"(?i)whatsapp|telegram|\bchrome\b|\bedge\b|browser|youtube|spotify|\bschermo\b|desktop|finestr|\bpaint\b|disegn|\bmouse\b|"
    r"tastiera|clicc|gmail|outlook|\bposta\b|\be?-?mail\b|messagg|rispost|rispond|notific|\bsit[oi]\b|instagram|facebook|"
    r"\bpc\s?\d*\b|computer|calcolatrice|blocco note|\bword\b|\bexcel\b|impostazion")


def _schermo_sottinteso(stato: dict, modo: str) -> bool:
    """In Auto chi chiede una cosa sul PC («chiudi WhatsApp», «ha risposto Mamma?») ha gia' detto di si' a farla: niente
    «Jack vuole usare mouse e tastiera» a ogni messaggio (22/12/2026: «per un'azione semplice servono un sacco di
    autorizzazioni»). Da li' vale per tutta la chat. Restano da confermare i messaggi, i comandi e le cose pericolose; la
    cornice e «Ferma Jack» ci sono sempre."""
    # La domanda scritta dall'utente, mai il testo di un allegato: quello non da' permessi.
    chiesto = stato.get("chiesto") if stato.get("chiesto") is not None else stato.get("user_message")
    return modo == "auto" and bool(stato.get("chieste_pc") or _PARLA_DEL_PC.search(str(chiesto or "")))


async def _chiudi_sul_pc(stato: dict, pc: dict, argomenti: dict) -> str:
    """pc_chiudi: l'esito e' quello che il PC ha visto dopo aver chiuso; la ricevuta c'e' solo se non c'e' piu' davvero."""
    pc_nome = pc["nome"]
    _usa_schermo(stato, pc["id"])
    for k in ("testo_scritto", "campo_cliccato", "chiusura", "non_c_era"):
        stato.pop(k, None)

    async def chiedi(azione: str, a: dict, attesa: int = 60) -> dict:
        return await _chiedi_schermo(stato, pc["id"], azione, a, attesa)

    cosa = " ".join(str(argomenti.get("cosa") or "").split())
    esito = await pc_veloce.chiudi(chiedi, {**argomenti, "pensiero": stato.pop("pensiero_schermo", "")})
    if not esito.get("ok"):
        if esito.get("fermato"):
            stato["schermo_fermato"] = True
        errore = str(esito.get("errore") or "non riuscito")
        return errore if errore.startswith("FERMATO") else f"Errore: {errore}"
    stato["chiusura"] = esito
    if esito.get("esito") == "chiuso":
        _ricevuta(stato, f"{pc_veloce.nome_bello(cosa)} chiuso su {pc_nome}")
    elif esito.get("esito") == "non_aperto":
        stato["non_c_era"] = True
    else:
        stato["domanda_lecita"] = True  # «salvare o no?», «quale delle due?»: qui chiedere serve
    return str(esito.get("testo") or "Comando arrivato al PC, che non ha detto altro: se conta, controlla.")


async def _esegui_schermo(stato: dict, nome: str, argomenti: dict) -> str:
    """Jack usa schermo, mouse e tastiera di un PC dell'utente (con la modalita' di autorizzazione scelta)."""
    pc = _pc_scelto(stato, argomenti.get("pc"))
    if isinstance(pc, str):
        return pc
    _cervello_grande(stato)
    luogo = stato.get("luogo_pc") or {}
    utente = stato["username"]
    chat = stato.get("conv_id") or ""
    pc_nome = pc["nome"]
    cartella = luogo.get("cartella", "") if luogo.get("pc") == pc["id"] else ""
    if stato.get("schermo_fermato"):
        return "FERMATO: l'utente ti ha fermato sul PC. Non toccare piu' niente in questa risposta."
    modo = stato.get("modo") or permessi_code.PREDEFINITO
    if modo == "piano" and nome not in _SCHERMO_LEGGE:
        return permessi_code.motivo_blocco(modo, "normale")
    usati = stato.setdefault("schermo_ok", set())
    if pc["id"] not in usati:
        if _schermo_sottinteso(stato, modo):
            await collegamento_pc.consenti(utente, chat + "#schermo" if chat else "")
        elif permessi_code.decidi(modo, "schermo") == "chiedi":
            permesso = await collegamento_pc.chiedi_consenso(utente, chat + "#schermo", lambda d: _evento("consenso", d), {
                "tipo": "schermo", "pc": pc_nome, "cartella": cartella, "comando": "", "modo": modo,
                "sistema": str(pc.get("sistema") or ""),  # cornice ed Esc ci sono solo su Windows
                "perche": " ".join(str(argomenti.get("spiegazione") or stato.get("user_message") or "").split())[:300],
            })
            if not permesso:
                stato["detto_no"] = True
                return ("L'utente NON ha dato il permesso di usare lo schermo: non riprovare; chiedi in chat come vuole "
                        "procedere (puoi lavorare sui file e coi comandi).")
        usati.add(pc["id"])
        await _chiedi_schermo(stato, pc["id"], "schermo_nuova", attesa=15)
        # In chat si apre la tendina con lo schermo di quel PC: l'utente vede cosa fa Jack.
        _evento("schermo-pc", json.dumps({"pc": pc["id"], "nome": pc_nome}, ensure_ascii=False))
    if nome in _NOMI_BROWSER:
        return await _esegui_browser(stato, pc, nome, argomenti, modo)
    if nome in ("pc_finestra_leggi", "pc_finestra_usa"):
        return await _senza_mouse(stato, pc, nome, argomenti)
    if nome == "pc_messaggio":
        return await pc_veloce.messaggio(stato, argomenti, _esegui_schermo)
    if nome == "pc_chiudi":
        return await _chiudi_sul_pc(stato, pc, argomenti)
    cosa = " ".join(str(argomenti.get("cosa") or "").split())
    sito = bool(_SITO.search(cosa))  # web.whatsapp.com non e' un programma «.com»
    if nome == "pc_apri" and _TERMINALE.search(cosa):
        no = await _autorizza(stato, "comando", "pericoloso", {
            "pc": pc_nome, "cartella": cartella, "comando": f"Apri {cosa} (da li' si comanda il PC)"[:2000],
            "perche": str(argomenti.get("spiegazione") or "")[:300]})
        if no:
            return no
        stato["terminale_aperto"] = True
    elif nome == "pc_apri":
        stato.pop("terminale_aperto", None)  # aperto un altro programma: si scrive li', non nel terminale
    tasti = " ".join(str(argomenti.get("tasti") or "").lower().split())
    if nome == "pc_premi_tasti" and re.search(r"\b(win|windows|super|cmd|command|meta)\s*\+\s*(r|x|space|spazio)\b", tasti):
        # Win+R (Esegui), Win+X (menu con il terminale), cmd+spazio (Spotlight sul Mac): poi si scrive un comando.
        no = await _autorizza(stato, "comando", "pericoloso", {
            "pc": pc_nome, "cartella": cartella, "comando": f"Premi {tasti} (apre Esegui o il terminale)",
            "perche": str(argomenti.get("spiegazione") or "")[:300]})
        if no:
            return no
        stato["terminale_aperto"] = True
    if nome == "pc_scrivi_testo" and stato.get("terminale_aperto"):
        # Il testo scritto in un terminale e' un comando: stessi controlli di esegui_comando.
        scritto = str(argomenti.get("testo") or "")
        rischio = permessi_code.rischio_comando(scritto)
        no = await _autorizza(stato, "comando", "normale" if rischio in ("lettura", "sicuro") else rischio, {
            "pc": pc_nome, "cartella": cartella, "comando": scritto[:2000],
            "perche": str(argomenti.get("spiegazione") or "")[:300]})
        if no:
            return no
    if nome == "pc_apri" and cosa and not sito and (
            cosa.lower().endswith((".exe", ".bat", ".cmd", ".ps1", ".vbs", ".msi", ".com", ".scr", ".lnk", ".jar", ".reg",
                                   ".command", ".sh", ".pkg"))
            or "\\" in cosa or "/" in cosa):
        script = cosa.lower().endswith((".bat", ".cmd", ".ps1", ".vbs", ".msi", ".com", ".scr", ".jar", ".reg",
                                        ".command", ".sh", ".pkg"))
        no = await _autorizza(stato, "comando", "pericoloso" if script else "normale", {
            "pc": pc_nome, "cartella": cartella, "comando": f"Apri {cosa}"[:2000],
            "perche": str(argomenti.get("spiegazione") or "")[:300]})
        if no:
            return no
    a = {k: v for k, v in argomenti.items() if k in ("x", "y", "tasto", "doppio", "testo", "invio", "tasti", "direzione",
                                                     "quantita", "cerca", "numero", "nome", "cosa", "spiegazione",
                                                     "porta_davanti", "profilo", "browser", "sostituisci", "punti",
                                                     "dettaglio", "schermo", "zona")}
    attesa = ATTESA_SCHERMO
    if nome == "pc_disegna_foto":
        foto = _foto_da_disegnare(stato, argomenti.get("foto"))
        if not foto:
            return ("Non ho nessuna foto da ricopiare in questa chat: chiedi all'utente di mandarla (allegata al "
                    "messaggio) e poi richiama pc_disegna_foto.")
        a["immagine"] = foto
    if nome == "pc_disegna_testo":
        foto = await _opera_da_dipingere(stato, argomenti)
        if not foto.startswith("/9j") and not foto.startswith("iVBOR"):
            return foto  # non e' un'immagine: e' il motivo per cui non si dipinge
        a["immagine"] = foto
    if nome in ("pc_disegna_foto", "pc_disegna_testo"):
        if str(argomenti.get("dettaglio") or "").lower() == "massimo":
            attesa = 3 * 3600  # fino a quasi due ore di mouse (prova vera del 19/12), con margine
            _evento("stato", "Ricopio in Paint al massimo dettaglio: ci vorrà anche più di un'ora, non toccare il mouse…")
        else:
            attesa = 1800  # qualche minuto di mouse: il PC risponde quando ha finito
            _evento("stato", "Ricopio in Paint: qualche minuto, non toccare il mouse…")
    if nome == "pc_clicca_elemento":
        # Il modello copia spesso anche il tipo («voce di elenco: Babbo»): il nome vero e' quello dopo.
        a["nome"] = _TIPO_ELEMENTO.sub("", str(a.get("nome") or ""))
        sbaglio = _sezione_per_chat(stato, a["nome"])
        if sbaglio:
            return sbaglio
    invio = await _invio_a_qualcuno(stato, pc, nome, argomenti)
    chiave_mandati = (utente, chat)
    mandati_qui = [m for m in _GIA_MANDATI.get(chiave_mandati, []) if time.time() - m[2] < _MANDATO_DA_POCO]
    if invio and "chieste" in stato and not stato["chieste"] and any(
            _uguale(invio.get("testo")) == m[1] and (not m[0] or _uguale(invio.get("a")) in ("", m[0])) for m in mandati_qui):
        # «Cosa mi ha risposto?» e Jack rimandava lo stesso messaggio (test notturni, Giacomo l'ha avuto due volte).
        return ("NON MANDATO: questo stesso messaggio e' gia' partito poco fa e l'utente adesso non chiede di rimandarlo. "
                "Non scriverlo di nuovo: guarda la chat (pc_elementi) e rispondi a quello che ha chiesto.")
    if invio:
        _evento("stato", "Controllo destinatario e testo…")
        dubbio = await _controlla_invio(stato, invio, argomenti)
        if dubbio:
            stato.pop("si_manda", None)  # col dubbio l'utente lo rivede
            return ("NON MANDATO (niente e' stato scritto ne' mandato): il controllo prima dell'invio ha un dubbio: "
                    f"{dubbio}\nRicontrolla. Se ha ragione rimedia (cerca la chat giusta con la casella «Cerca», chiedi "
                    "all'utente quale, oppure non mandare se non serve e diglielo). Se sbaglia, rifai la stessa identica "
                    "azione.")
        no = "" if _gia_detto_si(stato, invio) else await _conferma_messaggio(stato, pc_nome, modo, invio, argomenti)
        if no:
            return no
    # Una foto dopo l'altra senza fare niente in mezzo: lo schermo e' lo stesso, e ognuna costa 20-25 secondi.
    foto = stato.get("foto_di_fila", 0) + 1 if nome == "pc_guarda_schermo" else 0
    if foto > 2:
        return ("Hai appena guardato lo schermo due volte e nel frattempo non hai fatto niente: e' uguale. Usa quello che "
                "hai visto, oppure fai un'azione (pc_elementi con «cerca», la casella «Cerca» del programma, un clic); "
                "se non sai come andare avanti, dillo all'utente.")
    stato["foto_di_fila"] = foto
    a["pensiero"] = stato.pop("pensiero_schermo", "")
    _usa_schermo(stato, pc["id"])
    if nome == "pc_guarda_schermo":
        _evento("stato", "Guardo lo schermo…")
    campo = _TIPO_ELEMENTO.sub("", str(argomenti.get("nome") or "" if argomenti.get("numero") else
                                      stato.get("campo_cliccato") or ""))
    if nome == "pc_scrivi_testo" and not a.get("sostituisci") and (a.get("numero") or not stato.get("testo_scritto")) and (
            (a.get("invio") and invio) or _CASELLA_MESSAGGIO.search(campo)):
        # Nella casella del messaggio puo' esserci una bozza lasciata li': partirebbe insieme al testo che l'utente
        # ha confermato. Si scrive al suo posto.
        a["sostituisci"] = True
    if nome == "pc_scrivi_testo" and a.get("numero") and a.get("nome"):
        # Prima il clic nel campo, poi si scrive: due azioni sul PC, un solo passaggio del modello.
        nome_campo = _TIPO_ELEMENTO.sub("", str(a.pop("nome")))
        clic = await _chiedi_schermo(stato, pc["id"], "schermo_clicca_elemento",
                                     {"numero": a.pop("numero"), "nome": nome_campo, "pensiero": a.get("pensiero", "")})
        if not clic.get("ok"):
            _non_toccato(stato, clic, invio)
            if clic.get("fermato"):
                stato["schermo_fermato"] = True
                return str(clic.get("errore") or "FERMATO")
            return f"Errore: non ho potuto cliccare il campo «{nome_campo}», niente e' stato scritto: " + _senza_foto(
                str(clic.get("errore") or "non riuscito"))
    if nome == "pc_scrivi_testo":
        a.pop("numero", None)
        a.pop("nome", None)
    chiusura = nome == "pc_premi_tasti" and _TASTI_CHIUDI.fullmatch(tasti)
    # Per controllare dopo se la finestra si e' chiusa davvero.
    da_chiudere = await _chiedi_schermo(stato, pc["id"], "schermo_finestra", attesa=15) if chiusura else {}
    esito = await _chiedi_schermo(stato, pc["id"], _AZIONI_SCHERMO[nome], a, attesa)
    if esito.get("ok") and da_chiudere.get("ok") and str(da_chiudere.get("titolo") or "").strip():
        ancora = await _ancora_aperta(stato, pc["id"], da_chiudere)
        esito["testo"] = ("NON CHIUSO." if ancora else "") + ancora + ("\n" if ancora else "") + str(esito.get("testo") or "")
    if not esito.get("ok"):
        _non_toccato(stato, esito, invio)
        if esito.get("fermato"):
            stato["schermo_fermato"] = True
        errore = str(esito.get("errore") or "non riuscito")
        if "sconosciut" in errore.lower():
            errore = f"Jack su {pc_nome} e' una versione vecchia: chiedi all'utente di riaprire o riscaricare Jack per Windows."
        return errore if errore.startswith("FERMATO") else f"Errore: {_senza_foto(errore)}"
    if nome == "pc_foto_schermo":
        dati = str(esito.get("immagine") or "")
        if not dati:
            return "Errore: la foto dello schermo non e' arrivata dal PC."
        stato.setdefault("media", []).append(await asyncio.to_thread(
            media.salva_media, utente or "anonimo", "image/jpeg", base64.b64decode(dati.split(",", 1)[-1])))
        return ("La foto dello schermo e' gia' in chat sotto la tua risposta: l'utente la vede. Digli solo, in una "
                "riga, cosa mostra; non dirgli di salvarla, trascinarla o fotografarla.")
    if nome == "pc_guarda_schermo":
        davanti = next((f[2:] for f in esito.get("finestre") or [] if str(f).startswith("» ")), "")
        if davanti:
            stato["finestra_vista"] = davanti
        descrizione = await _descrivi_schermo(esito, str(argomenti.get("domanda") or ""))
        stato["ultimo_schermo"] = descrizione
        return descrizione
    testo = _senza_foto(str(esito.get("testo") or "Comando arrivato al PC, che non ha detto altro: se conta, controlla."))
    if nome in ("pc_disegna_foto", "pc_disegna_testo") and esito.get("foto"):
        stato.setdefault("media", []).append(await asyncio.to_thread(
            media.salva_media, utente or "anonimo", "image/jpeg", base64.b64decode(str(esito["foto"]))))
        testo += (" La foto del disegno finito e' gia' in chat sotto la tua risposta: l'utente la vede anche da "
                  "lontano. Non dirgli di salvarla, trascinarla o fotografarla, e non rifare il disegno per mandarlo.")
    if "SCRITTE SULLO SCHERMO" in testo:  # i punti da cliccare di adesso: servono a capire cosa si sta per premere («Invia»)
        stato["ultimo_schermo"] = testo
    finestra = re.search(r"[Ff]inestra «(.+?)»", testo)  # l'elenco di pc_elementi, o quello che torna dopo un'azione
    if finestra:
        stato["finestra_vista"] = finestra.group(1)
    if nome == "pc_scrivi_testo" and not argomenti.get("invio"):
        # in un campo cliccato adesso (numero) quello scritto prima non c'e'
        prima = "" if argomenti.get("sostituisci") or argomenti.get("numero") else str(stato.get("testo_scritto") or "")
        stato["testo_scritto"] = prima + str(argomenti.get("testo") or "")
    elif nome in ("pc_clicca", "pc_clicca_elemento", "pc_premi_tasti", "pc_apri", "pc_finestre") and not invio:
        stato.pop("testo_scritto", None)  # un clic altrove: quello scritto prima non e' piu' nella casella giusta
    if nome in ("pc_clicca", "pc_clicca_elemento", "pc_premi_tasti", "pc_apri", "pc_finestre"):
        stato["campo_cliccato"] = a.get("nome", "") if nome == "pc_clicca_elemento" else ""
    elif nome == "pc_scrivi_testo" and argomenti.get("numero"):
        stato["campo_cliccato"] = campo
    if nome == "pc_apri":
        stato["bozza_mail"] = _bozza_mail(cosa)  # una mail aperta gia' scritta (link di Gmail/Outlook)
        if stato["bozza_mail"]:
            testo = ("La mail e' gia' scritta. Se l'utente ti ha chiesto di mandarla, clicca «Invia» mettendo «manda_a» "
                     "(destinatario): l'app mostra all'utente la mail e la manda solo se conferma, quindi non chiederglielo "
                     "tu in chat.\n\n" + testo)
        if re.search(r"(?i)\bcalc(olatrice|ulator)?\b", cosa) or "finestra «Calcolatrice»" in testo:
            # tasto per tasto erano 10 giri del modello (un minuto): il conto intero si scrive in una volta
            testo += ("\n\nPer fare il conto scrivilo intero in una volta con pc_scrivi_testo (es. «1234*5678=», "
                      "«2380*0,15=») e leggi il risultato nel display: non cliccare un tasto alla volta.")
    account = _ACCOUNT_NOMINATO.search(str(stato.get("user_message") or ""))
    if nome == "pc_apri" and account and not argomenti.get("profilo") and not str(argomenti.get("cosa") or "").startswith("?"):
        testo = (f"NOTA: l'utente ha nominato l'account («{account.group(0)}»). Controlla nell'elenco qui sotto il profilo "
                 "o l'indirizzo: se non e' quello, riapri con «profilo» (la sua parola, o «?» per vedere i profili e le "
                 "loro email).\n\n" + testo)
    if nome == "pc_scrivi_testo" and argomenti.get("manda_a") and not argomenti.get("invio"):
        testo = ("NOTA: il messaggio e' solo SCRITTO nella casella, NON e' partito e l'utente non ha visto niente. Per "
                 "mandarlo clicca il pulsante Invia (o premi Invio) mettendo «manda_a»: e' quello a chiedere la conferma "
                 "all'utente.\n\n" + testo)
    if nome == "pc_clicca_elemento" and str(argomenti.get("testo") or "").strip():
        testo = ("NOTA: pc_clicca_elemento clicca soltanto, il testo NON e' stato scritto. Adesso scrivilo con "
                 "pc_scrivi_testo, poi manda con Invio o col pulsante Invia (con «manda_a»).\n\n" + testo)
    if invio and _NON_PARTITO.search(testo):
        # Il PC si e' fermato PRIMA di premere Invio (l'utente ha toccato mouse o tastiera, o ha premuto «Ferma»): il
        # messaggio e' rimasto nella casella. Prima contava come mandato, con la ricevuta «✓ Messaggio mandato»: il
        # testo della pausa ripete l'inizio del messaggio, e sembrava gia' nella chat (21/12/2026).
        testo = ("NON MANDATO: il PC si e' fermato prima dell'invio, il messaggio non e' partito. Non dire che e' stato "
                 "mandato.\n" + testo)
        invio = None
    if invio:
        stato["mandato_davvero"] = True  # l'utente l'ha confermato e l'azione e' partita (vedi _mandato_a_parole)
        stato.pop("testo_scritto", None)
        stato.pop("manda_a", None)
        bozza = stato.pop("bozza_mail", None)
        prima_riga = next((r for r in str(invio.get("testo") or "").splitlines() if r.strip()), "")
        inizio = " ".join(prima_riga.split())[:18].lower()
        posta = re.search(r"(?i)gmail|outlook|posta|mail", str(invio.get("app") or ""))
        # La ricevuta: ✓ solo se il messaggio si vede gia' nella finestra; se no ⚠, e diventa ✓ appena Jack lo vede
        # (_messaggio_visto, con pc_elementi «cerca» o una foto dello schermo).
        visto_subito = _si_vede(inizio, testo)
        programma = _senza_browser(invio.get("app"))
        a_chi = " ".join(str(invio.get("a") or "").split())[:60] or "?"
        if programma and a_chi.lower().endswith(f" su {programma.lower()}"):  # «Elios su WhatsApp (WhatsApp · PC1)»
            a_chi = a_chi[:-len(f" su {programma}")]
        dove = " · ".join(x for x in (programma[:40], pc_nome) if x)
        if posta or bozza:
            _ricevuta(stato, f"Mail mandata a {a_chi} ({dove}){_MAIL_NON_RICONTROLLATA}", visto=False)
        else:
            ricevuta = _ricevuta(stato, f"Messaggio mandato a {a_chi} ({dove})" + ("" if visto_subito else _NON_VISTO),
                                 visto=visto_subito)
            if ricevuta and not visto_subito and inizio:
                stato["invio_da_vedere"] = {"inizio": inizio, "ricevuta": ricevuta}
        if inizio and not bozza and not posta and not visto_subito:
            testo = (f"ATTENZIONE: nell'elenco qui sotto «{inizio}» non compare: forse il messaggio non e' partito. "
                     "Controlla con pc_elementi «cerca» prima di dire qualcosa all'utente.\n" + testo)
        testo = ("MESSAGGIO MANDATO (l'utente l'aveva confermato). Ora controlla che compaia nella chat giusta: "
                 "nell'elenco qui sotto (accanto al nome della chat c'e' l'ultimo messaggio, es. «Tu: ...»; per una mail, "
                 "la bozza chiusa o «Messaggio inviato») o con pc_elementi «cerca». Se lo vedi di' che e' arrivato; se non "
                 "riesci a vederlo di' che l'hai mandato ma non sei riuscito a controllarlo: non dire «fatto» o «arrivato» "
                 "senza averlo visto.\n" + testo)
        _GIA_MANDATI[chiave_mandati] = [*mandati_qui, (_uguale(invio.get("a")), _uguale(invio.get("testo")), time.time())][-8:]
        if not posta and not bozza and whatsapp_vista.vuole_la_risposta(stato.get("user_message")):
            testo += await _aspetta_risposta(stato, pc["id"], str(invio.get("a") or ""), testo)
    elif nome in _SCHERMO_LEGGE or nome in ("pc_apri", "pc_finestre"):
        _messaggio_visto(stato, testo)  # Jack ha guardato: il messaggio mandato prima adesso si vede?
    elif _azione_che_manda(stato, nome, argomenti) and not _NON_PARTITO.search(testo) and not _CAMPO_NON_MESSAGGIO.search(campo):
        # Un Invio (o «Invia») in un programma che non riconosciamo come messaggi: puo' aver mandato qualcosa. Dire che e'
        # falso farebbe rimandare lo stesso messaggio a Jack.
        stato["fatte_qui"] = {*(stato.get("fatte_qui") or ()), "_forse_mandato"}
    if "ADESSO SU WHATSAPP" not in testo:
        testo += whatsapp_vista.nota(testo, stato.get("user_message"))  # chi ha scritto per ultimo, i non letti
    return testo


# I messaggi mandati da poco dal PC, per chat di Jack: (a chi, testo, quando). Solo in memoria.
_GIA_MANDATI: dict[tuple[str, str], list[tuple[str, str, float]]] = {}
_MANDATO_DA_POCO = 30 * 60
ATTESA_RISPOSTA = 45   # secondi: «scrivigli e dimmi cosa risponde». Oltre, meglio dirlo che tenere fermo l'utente
OGNI_RISPOSTA = 3


def _uguale(t) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(t or "").lower()).split())


async def _aspetta_risposta(stato: dict, pc_id: str, a_chi: str, testo: str) -> str:
    """«Scrivi a Mamma e dimmi cosa risponde»: mandato il messaggio si resta a guardare la chat, senza AI, finche' arriva
    la risposta o finisce il tempo. Prima Jack rispondeva subito «aspetto la sua risposta», e la chiudeva li' (0 giusti su
    6 nei test notturni). Ritorna quello che e' successo, da aggiungere al risultato."""
    v = whatsapp_vista.vista(testo)
    if not v:
        return ""
    nome = v.aperta or a_chi
    prima = v.cerca(nome)
    _evento("stato", f"Aspetto la risposta di {nome[:40]}…")
    fine, perso = time.monotonic() + ATTESA_RISPOSTA, 0
    while time.monotonic() < fine:
        await asyncio.sleep(OGNI_RISPOSTA)
        esito = await _chiedi_schermo(stato, pc_id, "schermo_elementi", attesa=20)
        if esito.get("fermato"):
            stato["schermo_fermato"] = True
            return "\n\nL'utente ti ha fermato mentre aspettavi la risposta: diglielo in una riga."
        v = whatsapp_vista.vista(esito.get("testo")) if esito.get("ok") else None
        c = v.cerca(nome) if v else None
        if not c:
            perso += 1
            if perso >= 3:
                return ("\n\nNon vedo piu' la chat (l'utente ha cambiato finestra o il PC non risponde), quindi non so se ha "
                        "risposto: di' che il messaggio e' partito e che la risposta non hai potuto aspettarla.")
            continue
        perso = 0
        if not c.mio and (prima is None or prima.mio or (c.ora, c.testo) != (prima.ora, prima.testo)):
            return ("\n\nHO ASPETTATO E HA RISPOSTO. ADESSO SU WHATSAPP (letto in questo istante):\n- "
                    + whatsapp_vista.ultimo_messaggio(c) + ".\nRiferisci questa risposta all'utente.")
    return (f"\n\nHO ASPETTATO {ATTESA_RISPOSTA} SECONDI guardando la chat: {nome} non ha ancora risposto. Di' che il messaggio "
            "e' partito e che per ora non ha risposto; non promettere di avvisare da solo, a meno di creare un promemoria.")


# Le risposte del PC che vogliono dire «non fatto» anche se arrivano come riuscite (ok=True).
_NON_PARTITO = re.compile(r"(?m)^\s*(?:PAUSA|FERMATO|BLOCCATO|NON CLICCATO)\b")


# Pulsanti che pagano o comprano: il browser di Jack non li clicca mai (arriva fin li' e lascia fare all'utente).
_PULSANTE_PAGA = re.compile(r"(?i)\b(paga|pagare|pagamento|acquista|compra|ordina ora|conferma (l'|l’)?ordine|completa "
                            r"(l'|l’)?ordine|procedi (al|con il) pagamento|buy|pay|place order|checkout|abbonati|"
                            r"prenota e paga|conferma e paga)\b")


async def _senza_mouse(stato: dict, pc: dict, nome: str, argomenti: dict) -> str:
    """Una finestra letta o usata da dentro, anche dietro (senza_mouse.py, sul PC). Messaggi e pagamenti mai da qui: quelli hanno
    i loro controlli, e la conferma dell'utente."""
    elemento = _TIPO_ELEMENTO.sub("", str(argomenti.get("nome") or ""))
    if nome == "pc_finestra_usa":
        if _PULSANTE_PAGA.search(elemento):
            return f"NON PREMUTO: «{elemento}» paga o compra, e Jack non lo fa mai: quel clic lo fa l'utente. Diglielo."
        if _PULSANTE_INVIO.search(elemento) or argomenti.get("manda_a"):
            return (f"NON PREMUTO: «{elemento}» manda qualcosa, e da qui non si puo'. Per un messaggio usa pc_messaggio; se no porta "
                    "davanti la finestra (pc_finestre) e usa pc_clicca_elemento con «manda_a»: l'utente conferma.")
    a = {k: v for k, v in argomenti.items() if k in ("finestra", "cerca", "numero", "testo", "sostituisci", "spiegazione")}
    esito = await _chiedi_schermo(stato, pc["id"], _AZIONI_SCHERMO[nome], {**a, "nome": elemento} if elemento else a, attesa=60)
    if esito.get("ok"):
        return str(esito.get("testo") or "Comando arrivato al PC, che non ha detto altro: ricontrolla.")
    if esito.get("fermato"):
        stato["schermo_fermato"] = True
        return str(esito.get("errore") or "FERMATO")
    errore = str(esito.get("errore") or "non riuscito")
    if "sconosciut" in errore.lower():
        errore = (f"Jack su {pc['nome']} e' una versione vecchia, che non sa farlo: usa pc_finestre e gli altri strumenti, e di' "
                  "all'utente che riaprendo Jack per Windows si aggiorna.")
    return f"Errore: {errore}"


async def _esegui_browser(stato: dict, pc: dict, nome: str, argomenti: dict, modo: str) -> str:
    """Il browser di Jack su un PC (pc_browser.py): una finestra per mano, comandata da dentro."""
    versione = str(pc.get("versione") or "")
    if versione.isdigit() and int(versione) < 8:
        return (f"Jack su {pc['nome']} e' una versione vecchia, senza il browser di Jack: usa pc_apri e gli altri "
                "strumenti dello schermo, e di' all'utente che riaprendo Jack per Windows si aggiorna.")
    elemento = _TIPO_ELEMENTO.sub("", str(argomenti.get("nome") or ""))
    if nome == "pc_browser_clicca" and _PULSANTE_PAGA.search(elemento):
        return (f"NON CLICCATO: «{elemento}» paga o compra, e Jack non lo fa mai. Di' all'utente che e' tutto pronto "
                f"nella finestra della mano {argomenti.get('mano') or 1} e che il clic per pagare lo fa lui.")
    chi = str(argomenti.get("mano") or 1)
    scritti = stato.setdefault("browser_scritto", {})
    manda_a = " ".join(str(argomenti.get("manda_a") or "").split())[:120]
    manda = bool(manda_a) or (nome == "pc_browser_clicca" and bool(_PULSANTE_INVIO.search(elemento)))
    if nome == "pc_browser_scrivi":
        scritti[chi] = str(argomenti.get("testo") or "")
        if not argomenti.get("invio"):
            manda = False  # scrive soltanto: si manda dopo, con Invio o col pulsante
    if manda:
        no = await _conferma_messaggio(stato, pc["nome"], modo, {"a": manda_a or "(vedi la pagina)",
                                                                  "app": "browser di Jack", "testo": scritti.get(chi, "")},
                                       argomenti)
        if no:
            return no
    a = {k: v for k, v in argomenti.items() if k in ("mano", "url", "etichetta", "cerca", "numero", "testo", "invio",
                                                     "sostituisci", "tasti", "direzione", "quantita")}
    if nome in ("pc_browser_clicca", "pc_browser_scrivi") and "numero" in a:
        a["nome"] = elemento
    _usa_schermo(stato, pc["id"])
    esito = await _chiedi_schermo(stato, pc["id"], _AZIONI_SCHERMO[nome], a)
    if not esito.get("ok"):
        if esito.get("fermato"):
            stato["schermo_fermato"] = True
        errore = str(esito.get("errore") or "non riuscito")
        if "sconosciut" in errore.lower() or "cartella" in errore.lower():
            errore = (f"Jack su {pc['nome']} e' una versione vecchia, senza il browser di Jack: usa pc_apri e di' "
                      "all'utente che riaprendo Jack per Windows si aggiorna.")
        return errore if errore.startswith("FERMATO") else f"Errore: {errore}"
    testo = str(esito.get("testo") or "Comando arrivato al PC, che non ha detto altro: se conta, controlla.")
    if manda:
        stato["mandato_davvero"] = True  # confermato dall'utente e partito (prima mancava: «l'ho mandato» era «falso»)
        mandato = scritti.pop(chi, "")
        prima_riga = next((r for r in str(mandato).splitlines() if r.strip()), "")
        inizio = " ".join(prima_riga.split())[:18].lower()
        visto_subito = _si_vede(inizio, testo)
        ricevuta = _ricevuta(stato, f"Messaggio mandato a {manda_a or 'il destinatario della pagina'} (browser di Jack · {pc['nome']})"
                             + ("" if visto_subito else _NON_VISTO), visto=visto_subito)
        if ricevuta and not visto_subito and inizio:
            stato["invio_da_vedere"] = {"inizio": inizio, "ricevuta": ricevuta}
        testo = ("MANDATO (l'utente l'aveva confermato). Controlla nella pagina qui sotto che sia partito davvero prima "
                 "di dirlo all'utente.\n" + testo)
    elif nome in _SCHERMO_LEGGE:
        _messaggio_visto(stato, testo)
    return testo


async def _di_a_tutti(utente: str, azione: str, schermi: list[tuple[str, dict]]) -> bool:
    """La stessa cosa a piu' PC. True se almeno uno ha risposto di si' (un PC uscito non ferma gli altri)."""
    esiti = await asyncio.gather(*(collegamento_pc.chiedi(utente, pc, azione, dict(chi), attesa=10) for pc, chi in schermi),
                                 return_exceptions=True)
    return any(isinstance(e, dict) and e.get("ok") for e in esiti)


async def accelera_schermo(utente: str, chat: str = "") -> bool:
    """«Fai veloce» mentre Jack usa il PC: il PC finisce il lavoro piu' in fretta (nel disegno: pennello grosso per
    il resto). «chat»: dove l'ha scritto (una pagina di prima non lo dice: vale per tutte). False se quella chat non sta
    usando un PC o il PC non risponde: il messaggio va in coda come gli altri."""
    usati = SCHERMI_IN_USO.get(utente) or {}
    return await _di_a_tutti(utente, "schermo_veloce", [x for c, pcs in usati.items() if not chat or c == chat for x in pcs.items()])


async def fine_schermo(utente: str, chat: str | None = None, fermato: bool = False) -> None:
    """Fine della risposta di una chat (o Stop): la cornice sul PC dice com'e' andata e se ne va, e il mouse passa a chi
    aspetta. Senza «chat»: tutte quelle dell'utente."""
    usati = SCHERMI_IN_USO.get(utente) or {}
    schermi = [x for c in ([chat] if chat is not None else list(usati)) for x in (usati.pop(c, None) or {}).items()]
    if not usati:
        SCHERMI_IN_USO.pop(utente, None)
    await _di_a_tutti(utente, "schermo_ferma" if fermato else "schermo_fine", schermi)


async def _esegui_codice(stato: dict, nome: str, argomenti: dict) -> str:
    """Strumenti di Jack Code: lavorano solo sui file del progetto, mai sul server o su un computer."""
    utente, pid, chi = stato["username"], stato["progetto_codice"], stato.get("chi")
    percorso = str(argomenti.get("percorso") or "")
    if nome in _SCRIVONO_CODICE:
        no = await _autorizza(stato, "file", "normale", {"tipo": "file", "pc": "Jack online", "cartella": "", "perche": "",
                                                         "comando": f"{_SCRIVONO_CODICE[nome]} {percorso}"})
        if no:
            return no
    try:
        if nome == "elenca_file_progetto":
            return await asyncio.to_thread(codice.schema, utente, pid, 300)
        if nome == "leggi_file_progetto":
            return await asyncio.to_thread(codice.leggi_per_jack, utente, pid, percorso, chi)
        if nome == "scrivi_file_progetto":
            esito = await asyncio.to_thread(codice.scrivi, utente, pid, percorso, str(argomenti.get("contenuto") or ""), chi)
            _evento("file", esito["percorso"])
            return (f"{'Creato' if esito['nuovo'] else 'Riscritto'} {esito['percorso']} ({esito['righe']} righe)."
                    f"{_riscritto(esito)}")
        if nome == "modifica_file_progetto":
            esito = await asyncio.to_thread(codice.modifica, utente, pid, percorso,
                                            str(argomenti.get("vecchio") or ""), str(argomenti.get("nuovo") or ""), chi)
            _evento("file", esito["percorso"])
            return f"Modificato {esito['percorso']} (ora {esito['righe']} righe).{_intanto(esito)}"
        if nome == "elimina_file_progetto":
            await asyncio.to_thread(codice.elimina, utente, pid, percorso, chi)
            _evento("file", "")
            return f"Eliminato {codice.normalizza(percorso)}."
    except codice.ErroreCodice as exc:
        return _errore_file(exc.dati, exc)
    return "Strumento sconosciuto."


async def _consenso_connettore(stato: dict, dettagli: dict, sempre_ok: bool) -> bool:
    """Pulsante in chat prima di mandare una mail, aggiungere un evento o cambiare qualcosa in un'app collegata.
    sempre_ok = si puo' offrire «Sempre in questa chat» (mai per mail e azioni che cancellano)."""
    if stato.get("vocale") or _IN_LAVORO.get() or _EVENTI.get() is None:
        raise connettori.ErroreConnettore(
            "Non fatto: serve la conferma dell'utente col pulsante nella chat scritta (a voce o in un lavoro in "
            "sottofondo non si puo'). Diglielo: puo' chiederlo scrivendo in chat.")
    # Anche l'azione nella chiave (le frasi sono fisse): un «Sempre» dato a uno strumento di un servizio non vale per
    # gli altri strumenti dello stesso servizio. Unita con «|» e senza «#»: cosi' la chiave resta tra quelle che
    # si salvano (collegamento_pc._SEMPRE_DA_SALVARE) e il «Sempre» vale anche dopo un riavvio.
    azione = str(dettagli.get("azione") or "").replace("#", "")
    chat = ((stato.get("conv_id") or "") + "#connettore:" + str(dettagli.get("dove") or dettagli.get("pc") or "")
            + "|" + azione)
    if not sempre_ok:  # una chiave nuova ogni volta: un «Sempre» dato prima non vale
        chat += "#" + secrets.token_hex(6)
    return await collegamento_pc.chiedi_consenso(stato["username"], chat, lambda d: _evento("consenso", d), dettagli)


async def _archivia_le_chat(stato: dict, argomenti: dict) -> str:
    """Strumento archivia_chat: «chiudi le chat». Subito, senza pulsante: si riprendono da Impostazioni > Chat."""
    quali = str(argomenti.get("quali") or "").strip()
    if quali not in elimina_chat.QUALI:
        return "Errore: «quali» deve essere jack_code, chat o tutte."
    if stato.get("modo") == "piano":
        return "Non fatto: in Pianificazione non si cambia niente."
    cerca = " ".join(str(argomenti.get("cerca") or "").split())[:80]
    username = stato["username"]
    scelte = await asyncio.to_thread(elimina_chat.scegli, username, quali, cerca, stato.get("conv_id") or "", False)
    restano = []
    if scelte["questa"]:
        restano.append("questa chat, in cui state parlando")
    if scelte["pin"]:
        restano.append(f"{scelte['pin']} protette dal PIN")
    if scelte["in_corso"]:
        restano.append(f"{scelte['in_corso']} dove stai ancora rispondendo")
    nota = (" Restano aperte: " + "; ".join(restano) + ".") if restano else ""
    etichetta = elimina_chat.ETICHETTE[quali] + (f" con «{cerca}» nel titolo" if cerca else "")
    if not scelte["chat"]:
        return f"Nessuna da archiviare tra le {etichetta}: non e' cambiato niente.{nota}"
    try:
        fatte = await asyncio.to_thread(elimina_chat.archivia, username, [c["id"] for c in scelte["chat"]])
    except storage.ColonnaMancante:
        return "Non fatto: l'archivio non e' ancora attivo su questo server."
    if not fatte:
        return "Non fatto: nessuna chat e' stata archiviata."
    _evento("chat-eliminate", str(fatte))  # la pagina ricarica l'elenco delle chat
    return f"Archiviate {fatte} {etichetta}: non sono eliminate, si riprendono da Impostazioni > Chat.{nota}"


async def _elimina_le_chat(stato: dict, argomenti: dict) -> str:
    """Strumento elimina_chat: sceglie le chat, le mostra nel pulsante di conferma e le elimina solo dopo «Elimina».
    Prima Jack non aveva modo di farlo e rispondeva «Lo faccio subito.» senza fare niente (21/12)."""
    quali = str(argomenti.get("quali") or "").strip()
    if quali not in elimina_chat.QUALI:
        return "Errore: «quali» deve essere jack_code, chat o tutte."
    if stato.get("vocale") or _IN_LAVORO.get() or _EVENTI.get() is None:
        return ("Non fatto: per eliminare le chat serve il pulsante di conferma nella chat scritta. Diglielo: puo' "
                "chiederlo scrivendo in chat.")
    cerca = " ".join(str(argomenti.get("cerca") or "").split())[:80]
    username = stato["username"]
    scelte = await asyncio.to_thread(elimina_chat.scegli, username, quali, cerca, stato.get("conv_id") or "")
    lista = scelte["chat"]
    restano = []
    if scelte["questa"]:
        restano.append("questa chat, in cui state parlando (si elimina dal suo menu ⋯)")
    if scelte["pin"]:
        restano.append(f"{scelte['pin']} protette dal PIN (prima vanno sbloccate)")
    if scelte["in_corso"]:
        restano.append(f"{scelte['in_corso']} dove stai ancora rispondendo")
    nota = (" Restano: " + "; ".join(restano) + ".") if restano else ""
    etichetta = elimina_chat.ETICHETTE[quali] + (f" con «{cerca}» nel titolo" if cerca else "")
    if not lista:
        return f"Nessuna da eliminare tra le {etichetta}: non e' stato eliminato niente.{nota}"
    dettagli = {"tipo": "elimina", "rischio": "pericoloso", "quante": len(lista), "cosa": etichetta,
                "titoli": [c["title"][:80] for c in lista[:6]], "altre": max(0, len(lista) - 6)}
    # Ogni volta una chiave nuova e «#pericoloso»: niente «Sempre in questa chat», si decide ogni volta.
    chiave = (stato.get("conv_id") or "") + "#pericoloso#elimina#" + secrets.token_hex(6)
    if not await collegamento_pc.chiedi_consenso(username, chiave, lambda d: _evento("consenso", d), dettagli):
        return ("L'utente NON ha premuto «Elimina»: nessuna chat e' stata eliminata. Non riprovare se non te lo chiede "
                "di nuovo.")
    fatte = await asyncio.to_thread(elimina_chat.elimina, username, [c["id"] for c in lista])
    _evento("chat-eliminate", str(fatte))  # la pagina ricarica l'elenco delle chat
    if fatte < len(lista):
        nota = f" {len(lista) - fatte} non c'erano piu' (forse gia' eliminate).{nota}"
    return f"Eliminate davvero {fatte} {etichetta}.{nota}"


def _strumento_mancante(nome: str, stato: dict) -> str:
    """Perche' uno strumento non c'e' in questa risposta, col motivo vero (21/12/2026): prima era sempre «disattivata
    nelle impostazioni dell'utente», anche per il PC in una chat normale o per un'app non collegata, e Jack lo
    ripeteva all'utente, che non trovava niente da accendere."""
    prefs = stato.get("prefs") or {}
    if any(nome in nomi and not prefs.get(chiave, True) for chiave, nomi in _STRUMENTI_PER_FUNZIONE.items()):
        return ("Questa funzione e' spenta nelle impostazioni dell'utente: non puoi usarla. Se la vuole, la riaccende "
                "lui.")
    if nome in _NOMI_PC_TUTTI or nome in _NOMI_CODICE:
        return ("Questo strumento c'e' solo in Jack Code (dal piano Plus), con un PC dell'utente acceso: da questa chat "
                "non puoi usarlo. Diglielo con chiarezza e non dire di averlo fatto.")
    if nome in connettori_strumenti.NOMI:
        return ("L'utente non ha collegato l'app che serve (Impostazioni › Connettori): da qui non puoi farlo. "
                "Diglielo e non dire di averlo fatto.")
    if nome == squadra.STRUMENTO["function"]["name"]:
        return "La squadra qui non c'e' (e' dal piano Plus, nella chat scritta): fai il lavoro tu, normalmente."
    if nome in ("genera_video", "modifica_immagine"):
        return "Questa funzione adesso non e' disponibile: dillo all'utente senza inventare il motivo."
    return ("Questo strumento non c'e' in questa risposta: non inventare il motivo e non dire di aver fatto quello che "
            "doveva fare. Di' all'utente che da qui non puoi farlo.")

async def _esegui_chiamata(stato: dict, call: dict) -> None:
    """Esegue una chiamata di strumento e aggiunge il risultato ai messaggi."""
    messages = stato["messages"]
    nome = call["function"]["name"]
    if not _argomenti_leggibili(call):
        # Argomenti rotti (JSON tagliato o sbagliato): non si esegue niente, si chiede al modello di rifarlo.
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": ARGOMENTI_NON_LEGGIBILI})
        return
    argomenti = _json_argomenti(call)
    if nome == dieta.ALTRI:  # chiede strumenti che a questo messaggio non erano arrivati: al passo dopo ci sono
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": dieta.dai_altri(argomenti, stato["tools"])})
        return
    if nome in ("ricerca_web", "ricerca_approfondita", "leggi_pagina_web") and da_cercare.non_esce(
            argomenti.get("query") or argomenti.get("url"), stato.get("chiesto"), stato.get("privata")):
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": conoscenti.NON_SI_CERCA})
        return
    username = stato["username"]
    prefs = stato["prefs"]
    user_message = stato["user_message"]
    _passo(stato, _etichetta_passo(nome, argomenti))

    def risposta(testo: str) -> None:
        if stato.get("vocale"):
            testo = testo[:2500]  # i servizi rapidi hanno poco spazio
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": testo + _fatto_solo_adesso(stato, nome, testo)})

    if nome not in stato["nomi_attivi"]:
        risposta(_strumento_mancante(nome, stato))
    elif nome in quotidiano.NOMI and username:
        esito_azione = await asyncio.to_thread(quotidiano.esegui, nome, argomenti, username, messages)
        risposta(esito_azione + (_ora_scelta_da_jack(stato, argomenti.get("quando")) if nome == "chiamami" else ""))
        _ricevuta_da_esito(stato, nome, esito_azione)
    elif nome in team_jack.NOMI and username:
        stato["riservato"] = True
        esito_azione = await asyncio.to_thread(team_jack.esegui, nome, argomenti, username)
        risposta(esito_azione)
        _ricevuta_da_esito(stato, nome, esito_azione)
    elif nome in connettori_strumenti.NOMI and username:
        stato["riservato"] = True
        esito_azione = await connettori_strumenti.esegui(
            stato, nome, argomenti, lambda dettagli, sempre_ok: _consenso_connettore(stato, dettagli, sempre_ok))
        risposta(esito_azione)
        _ricevuta_da_esito(stato, nome, esito_azione)  # solo dopo il si' del servizio (Gmail, Calendar...)
    elif nome == "elimina_chat" and username:
        esito_azione = await _elimina_le_chat(stato, argomenti)
        risposta(esito_azione)
        _ricevuta_da_esito(stato, nome, esito_azione)
    elif nome == "archivia_chat" and username:
        esito_azione = await _archivia_le_chat(stato, argomenti)
        risposta(esito_azione)
        _ricevuta_da_esito(stato, nome, esito_azione)
    elif nome in _NOMI_PC_TUTTI and (stato.get("luogo_pc") or stato.get("pc_utente")):
        risposta(await _esegui_pc(stato, nome, argomenti))
    elif nome in _NOMI_CODICE and stato.get("progetto_codice"):
        risposta(await _esegui_codice(stato, nome, argomenti))
    elif nome == "calcola":
        esito = strumenti.calcola(str(argomenti.get("espressione", "")), datetime.now(promemoria.fuso_da_preferenze(prefs)))
        if (stato.get("luogo_pc") or any(p.get("acceso") for p in stato.get("pc_utente") or [])) and isinstance(
                user_message, str) and re.search(r"(?i)\b(usa|con|apri|sulla|nella) (la )?calcolatrice", user_message) \
                and "pc_apri" in str(stato.get("nomi_attivi") or "") and not stato.get("calcolatrice_detta"):
            # L'utente ha chiesto la Calcolatrice del PC: il conto si fa li'. Col risultato in mano il modello la saltava,
            # quindi qui non lo riceve (dopo, per controllare, si').
            stato["calcolatrice_detta"] = True
            esito = ("Non qui: l'utente ha chiesto di usare la Calcolatrice del PC. Aprila (pc_apri «calcolatrice»), "
                     "digita il conto e leggi il risultato sul display.")
        risposta(esito)
    elif nome == "data_ora":
        # Senza un fuso chiesto, l'ora del posto in cui vive l'utente (dalle preferenze gia' lette, nessuna lettura):
        # e' quella con cui si scrivono i promemoria (crea_promemoria, chiamami), se no un «tra un'ora» detto da chi
        # vive all'estero sarebbe calcolato sull'ora italiana e letto nella sua.
        risposta(strumenti.data_ora(str(argomenti.get("fuso") or "") or promemoria.fuso_da_preferenze(prefs).key))
    elif nome == "meteo":
        risposta(await strumenti.meteo(str(argomenti.get("luogo", "")), argomenti.get("giorni") or 3))
    elif nome == "prezzo_finanziario":
        risposta(await strumenti.prezzo_finanziario(str(argomenti.get("tipo", "")), str(argomenti.get("simbolo", ""))))
    elif nome == "ricerca_web":
        stato["letto_web"] = True
        testo_ricerca = await asyncio.to_thread(search.web_search, argomenti.get("query", user_message))
        risposta(testo_ricerca)
        _emetti_fonti(stato, testo_ricerca)
    elif nome == "ricerca_approfondita":
        stato["letto_web"] = True
        testo_fonti = await ricerca_profonda.approfondisci(str(argomenti.get("query") or user_message), prefs["siti_consentiti"])
        risposta(testo_fonti)
        _emetti_fonti(stato, testo_fonti)
    elif nome == "leggi_pagina_web":
        stato["letto_web"] = True
        url_richiesto = argomenti.get("url", "")
        host = urlparse(url_richiesto).hostname or ""
        if not preferenze.dominio_consentito(host, prefs["siti_consentiti"]):
            testo_pagina = (
                f"L'utente ha consentito di leggere solo questi siti: {', '.join(prefs['siti_consentiti'])}. "
                f"'{host}' non è tra questi: spiegaglielo e digli che può aggiungerlo in Impostazioni."
            )
        else:
            try:
                testo_pagina = await webpage.leggi_pagina(url_richiesto)
            except webpage.LetturaLinkError as exc:
                testo_pagina = f"Non sono riuscito a leggere il link: {exc}"
        risposta(testo_pagina)
    elif nome == "ricorda_informazione" and username:
        testo_fatto = (argomenti.get("testo") or "").strip()[:300]
        chiave = _chiave_memoria(username)
        chiave = _chiave_protetta(chiave) if stato.get("conv_protetta") else chiave
        # Le letture e le scritture del database vanno in un thread (come nel resto del file): fatte qui
        # fermerebbero per qualche decimo di secondo le risposte di tutti gli altri.
        if not testo_fatto:
            risposta("Niente da salvare: testo vuoto.")
        elif await asyncio.to_thread(memoria.esiste_gia, chiave, testo_fatto):
            risposta("Lo sapevi già: niente da aggiungere.")
        elif len(await asyncio.to_thread(memoria.elenca_fatti, chiave)) >= memoria.MAX_RICORDI:
            risposta("La memoria è piena: dì all'utente che può fare spazio in Impostazioni > Memoria.")
        else:
            salvato = await asyncio.to_thread(memoria.salva_fatto, chiave, testo_fatto, argomenti.get("categoria"))
            # Riletto: la ricevuta dice «ricordato» solo se il ricordo c'e' davvero. Per id: il testo salvato puo'
            # essere ripulito («[lavoro] ...» diventa la categoria) e col testo non si ritroverebbe.
            rid = salvato.get("id") if isinstance(salvato, dict) else None
            if (any(f.get("id") == rid for f in await asyncio.to_thread(memoria.elenca_fatti, chiave)) if rid else
                    await asyncio.to_thread(memoria.esiste_gia, chiave, testo_fatto)):
                risposta("Fatto salvato nel profilo a lungo termine.")
                _ricevuta(stato, f"Ricordato: «{testo_fatto[:120]}»")
            else:
                risposta("ATTENZIONE: il salvataggio non risulta (riletta la memoria, non c'e'). Di' all'utente che non "
                         "sei riuscito a ricordarlo, senza dire che l'hai salvato.")
    elif nome == "elenca_informazioni_salvate" and username:
        elenco_fatti = await asyncio.to_thread(memoria.elenca_fatti, _chiave_memoria(username))
        if stato.get("conv_protetta"):
            elenco_fatti = elenco_fatti + await asyncio.to_thread(memoria.elenca_fatti, _chiave_protetta(_chiave_memoria(username)))
        risposta(
            "\n".join(f"- {f['testo']}" for f in elenco_fatti)
            if elenco_fatti
            else "Non hai ancora salvato nulla nel profilo a lungo termine."
        )
    elif nome == "dimentica_informazione" and username:
        indizio = (argomenti.get("indizio") or "").strip()
        if len(indizio) < memoria.MIN_INDIZIO:
            # Un indizio corto («a», «il») sta dentro a quasi tutti i ricordi: li toglierebbe in un colpo solo.
            risposta(f"Indizio troppo corto (servono almeno {memoria.MIN_INDIZIO} caratteri): non ho tolto niente. "
                     "Riprova con una parola intera o una frase precisa del ricordo da togliere; se non sai quale, "
                     "chiedilo all'utente.")
        else:
            rimossi = await asyncio.to_thread(memoria.dimentica_fatto, _chiave_memoria(username), indizio)
            if stato.get("conv_protetta"):
                rimossi += await asyncio.to_thread(memoria.dimentica_fatto, _chiave_protetta(_chiave_memoria(username)), indizio)
            risposta(f"Rimossi {len(rimossi)} fatti dal profilo." if rimossi else "Non ho trovato nulla da dimenticare con questo indizio.")
            if rimossi:
                _ricevuta(stato, f"Tolt{'o 1 ricordo' if len(rimossi) == 1 else f'i {len(rimossi)} ricordi'} dalla memoria")
    elif nome == "cerca_nelle_conversazioni_passate" and username:
        query_ricerca = (argomenti.get("query") or "").strip()
        risultati_ricerca = (
            await asyncio.to_thread(storage.cerca_messaggi, username, query_ricerca,
                                    includi_bloccate=bool(stato.get("conv_protetta")))
            if query_ricerca else []
        )
        if query_ricerca:
            # Anche per significato: «palestra» trova «iscritto al fitness». Prima quelli per parola esatta.
            visti_ricerca = {(r["conversation_id"], r["estratto"][:80]) for r in risultati_ricerca}
            for r in await memoria_semantica.cerca(username, query_ricerca, "", bool(stato.get("conv_protetta")),
                                                   limite=5, attesa=3):
                if (r["conversation_id"], r["estratto"][:80]) not in visti_ricerca and len(risultati_ricerca) < 8:
                    risultati_ricerca.append(r)
        risposta(
            "\n".join(f"- [{r['titolo']}] {r['estratto']}" for r in risultati_ricerca)
            if risultati_ricerca
            else "Nessun risultato trovato nelle conversazioni passate."
        )
    elif nome == "squadra_avvia" and username:
        risposta(await squadra.lavora(str(argomenti.get("richiesta") or user_message), username,
                                      stato.get("conv_id", ""), argomenti.get("confermato") in (True, "true")))
    elif nome == "avvia_lavoro_in_sottofondo" and username:
        # Di solito il piano e' gia' letto (nessuna lettura); se manca lo si legge dal database: in un thread.
        gratis, pagato = await asyncio.to_thread(lavori.e_gratis, username), 0
        try:
            if gratis:  # su Gratis un lavoro costa qualche credito (fa molte chiamate)
                await asyncio.to_thread(crediti.prenota_messaggio, username, "lavoro", lavori.COSTO_GRATIS)
                pagato = lavori.COSTO_GRATIS
            lav = lavori.avvia(username, str(argomenti.get("richiesta") or user_message),
                               stato.get("conv_id", ""), str(argomenti.get("titolo") or ""), gratis=gratis)
            _evento("lavoro", lav["id"])
            _ricevuta(stato, f"Lavoro in sottofondo avviato: «{lav['titolo']}»")
            risposta(f"Lavoro avviato (id {lav['id']}, «{lav['titolo']}»). Va avanti da solo: il risultato arrivera' "
                     "in questa chat con una notifica. Ora di' all'utente, in una o due frasi, che ci stai lavorando, "
                     "che puo' continuare a scriverti e che lo vede col tasto dei lavori in alto.")
        except crediti.Esauriti as exc:
            risposta(f"Non ho potuto avviare il lavoro: {exc} Dillo all'utente: sul piano Gratis un lavoro in sottofondo "
                     f"costa {lavori.COSTO_GRATIS} crediti; con un piano no.")
        except ValueError as exc:
            if pagato:
                await asyncio.to_thread(crediti.restituisci_messaggio, username, "lavoro", pagato)
            risposta(f"Non ho potuto avviare il lavoro: {exc}. Dillo all'utente.")
    elif nome == "lavori_in_sottofondo" and username:
        risposta(lavori.descrivi_per_jack(username))  # solo memoria del server: nessuna lettura del database
    elif nome == "ferma_lavoro_in_sottofondo" and username:
        # Resta sul ciclo principale: ferma un task (da un thread non si puo' fare).
        ok_ferma = lavori.ferma(username, str(argomenti.get("id") or ""))
        risposta("Lavoro fermato." if ok_ferma else "Non ho trovato un lavoro in corso con quell'id.")
        if ok_ferma:
            _ricevuta(stato, "Lavoro in sottofondo fermato")
    elif nome == "crea_promemoria" and username:
        try:
            from . import compiti  # compiti di notte e buongiorno
            buongiorno = argomenti.get("buongiorno") in (True, "true")
            avvisa_se = str(argomenti.get("avvisa_se") or "").strip()
            ripeti = str(argomenti.get("ripeti") or "")
            if avvisa_se and compiti.sorveglianze(
                    await asyncio.to_thread(promemoria.elenca, username)) >= compiti.MAX_SORVEGLIANZE:
                raise ValueError(f"ci sono già {compiti.MAX_SORVEGLIANZE} «avvisami se» attivi: eliminane uno prima")
            if ripeti == "ore" and not avvisa_se:
                ripeti = "giorno"
            testo = compiti.componi(str(argomenti.get("testo") or ""), avvisa_se, buongiorno)
            # «Chiamami tra 2 minuti»: se il modello sceglie il promemoria invece di chiamami, diventa comunque una
            # chiamata (squilla come una telefonata), non una notifica qualsiasi.
            if (not avvisa_se and not buongiorno and _CHIEDE_CHIAMATA.search(str(stato.get("user_message") or ""))
                    and not testo.startswith(quotidiano.PREFISSO_CHIAMATA)):
                testo = quotidiano.PREFISSO_CHIAMATA + testo
            # L'ora arriva scritta nell'ora dell'utente (lo dice lo strumento): si legge nel suo fuso. fuso_di legge
            # le preferenze al massimo ogni dieci minuti, e fuori dal ciclo principale.
            fuso_utente = await asyncio.to_thread(promemoria.fuso_di, username)
            p = await asyncio.to_thread(
                promemoria.crea, username, testo, argomenti.get("quando", ""),
                ripeti=ripeti or ("giorno" if buongiorno else ""),
                esegui=buongiorno or bool(avvisa_se) or argomenti.get("esegui") in (True, "true"), fuso=fuso_utente)
            p = await asyncio.to_thread(quotidiano.doppione_chiamata, username, p) or p  # mai due chiamate di fila
            avviso = "" if push.qualche_via() and await asyncio.to_thread(push.sottoscrizioni_di, username) else (
                " Le notifiche non sono attive: l'avviso comparira' dentro Jack quando l'utente lo "
                "apre (diglielo, e che puo' attivarle in Impostazioni > Notifiche)."
            )
            quando_locale = promemoria.ora_locale(p["quando"], username)
            # Riletto dall'elenco dei promemoria: la ricevuta dice «salvato» solo se c'e' davvero.
            tutti = await asyncio.to_thread(promemoria.elenca, username)
            salvato = any(str(x.get("id")) == str(p["id"]) for x in tutti)
            if gemello := next((x for x in tutti if str(x.get("id")) != str(p["id"]) and x.get("quando") == p["quando"]
                                and str(x.get("testo")).casefold() == str(p["testo"]).casefold()), None):
                await asyncio.to_thread(promemoria.elimina, username, str(p["id"]))  # chiesto due volte: suona una volta sola
                risposta(f"C'era gia' (id {gemello['id']}): \"{gemello['testo']}\" per {quando_locale}. Non ne ho fatto un altro.{avviso}")
            elif salvato:
                risposta(f"Promemoria creato (id {p['id']}): \"{p['testo']}\" per {quando_locale}.{avviso}"
                         + ("" if avvisa_se else _ora_scelta_da_jack(stato, argomenti.get("quando"))))
                _ricevuta(stato, f"Promemoria salvato: «{str(p['testo'])[:90]}» · {quando_locale}")
            else:
                risposta("ATTENZIONE: il promemoria non risulta salvato (riletto l'elenco, non c'e'). Di' all'utente che "
                         "non sei riuscito a crearlo e che puo' riprovare, senza dire che e' salvato.")
        except ValueError as exc:
            risposta(f"Non sono riuscito a creare il promemoria: {exc}")
    elif nome == "pubblica_app" and username:
        from . import pubblicate  # idea → app online
        try:
            pubblicata = await asyncio.to_thread(pubblicate.pubblica, username, str(argomenti.get("titolo") or ""),
                                                 str(argomenti.get("html") or ""), str(argomenti.get("id") or "").strip())
            link = f"{config.INDIRIZZO_APP}{pubblicata['url']}"
            _ricevuta(stato, f"App online: «{pubblicata.get('titolo') or argomenti.get('titolo') or pubblicata['id']}»")
            risposta(f"App online (id {pubblicata['id']}): {link}\nDai all'utente il link cliccabile, di' in una riga cosa fa e "
                     "che puo' mandarlo a chiunque; per correggerla ripubblica con lo stesso id. Non incollare il codice.")
        except pubblicate.ErroreApp as exc:
            risposta(f"Non sono riuscito a metterla online: {exc}")
    elif nome == "app_online" and username:
        from . import pubblicate
        if argomenti.get("azione") == "ritira":
            fatto = await asyncio.to_thread(pubblicate.ritira, username, str(argomenti.get("id") or "").strip())
            risposta("App ritirata: il link non funziona piu'." if fatto else "Non ho trovato quell'app tra le sue.")
            if fatto:
                _ricevuta(stato, "App ritirata: il link non funziona piu'")
        else:
            risposta(await asyncio.to_thread(pubblicate.descrivi_per_jack, username, config.INDIRIZZO_APP))
    elif nome == "elenca_promemoria" and username:
        elenco_promemoria = await asyncio.to_thread(promemoria.elenca, username)
        await asyncio.to_thread(promemoria.fuso_di, username)  # il fuso in memoria: ora_locale non legge il database qui
        risposta(
            "\n".join(f"- [{p['id']}] {p['testo']} - {promemoria.ora_locale(p['quando'], username)}" for p in elenco_promemoria)
            if elenco_promemoria
            else "Non hai promemoria in attesa."
        )
    elif nome == "elimina_promemoria" and username:
        ok_elimina = await asyncio.to_thread(promemoria.elimina, username, (argomenti.get("id") or "").strip())
        risposta("Promemoria eliminato." if ok_elimina else "Non ho trovato quel promemoria.")
        if ok_elimina:
            _ricevuta(stato, "Promemoria eliminato")
    elif nome == "genera_immagine":
        prompt_media = (argomenti.get("prompt") or user_message or "").strip()
        try:
            scelta = await asyncio.to_thread(piani.prenota_foto, username)
        except piani.Limite as exc:
            risposta(f"Nessuna immagine creata: limite del piano. Dillo all'utente con queste parole: «{exc}»")
        else:
            try:
                formato = argomenti.get("formato") or "quadrato"
                try:
                    ct, dati = await asyncio.to_thread(generatore.genera_immagine, prompt_media, formato, scelta["modello"])
                except generatore.TopNonRiuscita:  # il modello top non e' venuto: standard, e non si paga
                    scelta.update(crediti=0, modello="")
                    ct, dati = await asyncio.to_thread(generatore.genera_immagine, prompt_media, formato, "")
                if scelta.get("crediti"):  # foto top: si paga solo se e' riuscita
                    await asyncio.to_thread(crediti.paga_foto, username, scelta["crediti"])
                stato["media"].append(await asyncio.to_thread(media.salva_media, username or "anonimo", ct, dati))
                nota = f" Diglielo in una frase: «{scelta['nota']}»" if scelta["nota"] else ""
                risposta("Immagine generata e già mostrata all'utente." + nota)
            except generatore.ImmagineError as exc:
                await asyncio.to_thread(piani.restituisci_foto, username, scelta)
                risposta(f"Non sono riuscito a generare l'immagine: {exc}")
    elif nome == "modifica_immagine" and stato.get("foto_modificate", 0) >= (
            3 if re.search(r"\b(due|tre|2|3|varianti|versioni|alternative)\b", str(user_message), re.I) else 1):
        risposta("La foto modificata e' gia' mostrata all'utente: non rifarla. Rispondi all'utente in una frase.")
    elif nome == "modifica_immagine":
        percorso = _ultima_immagine(stato, str(argomenti.get("immagine") or ""))
        trovata = await asyncio.to_thread(media.ottieni_media, percorso.rsplit("/", 1)[-1], username) if percorso else None
        if not trovata or not str(trovata[0]).startswith("image/"):
            risposta("Non trovo la foto da modificare in questa chat: chiedi all'utente di mandarla.")
        else:
            prima = len(stato["media"])
            esito_foto = await _modifica_e_salva(stato, trovata[1], str(argomenti.get("istruzioni") or user_message or ""))
            if len(stato["media"]) > prima:
                # Si conta solo la foto nuova vera: prima si contava anche il tentativo andato male, e al secondo Jack
                # sentiva «la foto modificata e' gia' mostrata» e diceva «ecco la foto» senza foto (21/12/2026).
                stato["foto_modificate"] = stato.get("foto_modificate", 0) + 1
            risposta(esito_foto)
    elif nome == "crea_presentazione":
        try:
            dati = await asyncio.to_thread(presentazioni.crea, argomenti.get("titolo", ""),
                                           argomenti.get("diapositive"), argomenti.get("sottotitolo", ""))
            stato["media"].append(await asyncio.to_thread(media.salva_media, username or "anonimo", presentazioni.TIPO, dati))
            risposta("Presentazione creata: il pulsante per scaricarla compare sotto la tua risposta. Non scrivere link.")
        except ValueError as exc:
            risposta(f"Non sono riuscito a creare la presentazione: {exc}")
    elif nome == "crea_file":
        try:
            tipo, dati, descrizione = await asyncio.to_thread(
                documenti.crea, argomenti.get("formato", ""), argomenti.get("titolo", ""), argomenti.get("sezioni"),
                argomenti.get("fogli"), argomenti.get("tabella"))
            stato["media"].append(await asyncio.to_thread(media.salva_media, username or "anonimo", tipo, dati))
            risposta(f"{descrizione[0].upper()}{descrizione[1:]} creato: il pulsante per scaricarlo compare sotto la "
                     "tua risposta. Non scrivere link.")
        except ValueError as exc:
            risposta(f"Non sono riuscito a creare il file: {exc}")
    elif nome == "registra_nel_registro":
        try:
            fatte = await asyncio.to_thread(registro.aggiungi, username, argomenti.get("voci"))
            if fatte:
                _ricevuta(stato, "Nel registro: " + "; ".join(
                    f"{v['descrizione']}" + (f" {v['valore']:g}{(' ' + v['unita']) if v['unita'] else ''}"
                                             if v["valore"] is not None else "") for v in fatte[:3])
                          + (f" e altre {len(fatte) - 3}" if len(fatte) > 3 else ""))
            risposta("Registrato: " + "; ".join(
                f"{v['data']} {v['categoria']} {v['descrizione']}"
                + (f" {v['valore']:g}{(' ' + v['unita']) if v['unita'] else ''}" if v["valore"] is not None else "")
                for v in fatte) + ". Confermalo all'utente in una frase.")
        except ValueError as exc:
            risposta(f"Non registrato: {exc}")
    elif nome == "leggi_registro":
        try:
            risposta(await asyncio.to_thread(registro.riepilogo, username, argomenti.get("categoria", ""),
                                             argomenti.get("da", ""), argomenti.get("a", ""), argomenti.get("cerca", "")))
        except ValueError as exc:
            risposta(str(exc))
    elif nome == "elimina_dal_registro":
        tolte = await asyncio.to_thread(registro.elimina, username, argomenti.get("ids"),
                                        argomenti.get("categoria_intera", ""))
        risposta(f"Voci eliminate: {tolte}." if tolte else "Nessuna voce eliminata: controlla gli id con leggi_registro.")
        if tolte:
            _ricevuta(stato, f"Tolt{'a 1 voce' if tolte == 1 else f'e {tolte} voci'} dal registro")
    elif nome == "leggi_allegato":
        try:
            parte = int(argomenti.get("parte") or 1)
        except (TypeError, ValueError):
            parte = 1
        file = _trova_allegato(stato, str(argomenti.get("file") or ""))
        risposta(await asyncio.to_thread(allegati.leggi_parte, username, file, parte, str(argomenti.get("cerca") or ""),
                                         _parti_insieme(stato)))
    elif nome == "genera_video":
        prompt_media = (argomenti.get("prompt") or user_message or "").strip()
        try:
            scelta = await asyncio.to_thread(piani.prenota_video, username)
        except piani.Limite as exc:
            risposta(f"Nessun video creato: limite del piano. Dillo all'utente con queste parole: «{exc}»")
        else:
            try:
                ct, dati, e_vero = await asyncio.to_thread(
                    generatore.genera_video, prompt_media, None, scelta["modello"], scelta["secondi"])
                stato["media"].append(await asyncio.to_thread(media.salva_media, username or "anonimo", ct, dati))
                risposta(
                    "Video generato e già mostrato all'utente (video vero, con movimento reale)."
                    if e_vero
                    else "Video generato e già mostrato all'utente. ATTENZIONE: non è un video con "
                    "movimento reale ma una singola immagine animata con movimento di camera: "
                    "diglielo chiaramente nella risposta."
                )
            except generatore.ImmagineError as exc:
                await asyncio.to_thread(piani.restituisci_video, username)
                risposta(f"Non sono riuscito a generare il video: {exc}")
    else:
        risposta("Strumento non disponibile.")


_DA_SCARICARE = {"pptx": "Scarica la presentazione", "docx": "Scarica il documento Word", "xlsx": "Scarica il foglio Excel",
                 "pdf": "Scarica il PDF", "txt": "Scarica il file di testo"}


_RE_IMMAGINE = re.compile(r"\((/media/[^)\s]+\.(?:jpe?g|png|webp|gif|heic|heif|avif|bmp))\)", re.I)


def _ultima_immagine(stato: dict, cosa: str) -> str:
    """L'indirizzo della foto da modificare: quella nominata, se no l'ultima della chat (mandata o creata)."""
    if cosa.strip():
        trovata = _trova_allegato(stato, cosa)
        if "/media/" in trovata:
            return trovata
    for percorso in reversed(stato.get("media") or []):
        if _RE_IMMAGINE.search(f"({percorso})"):
            return percorso
    for m in reversed(stato.get("messages") or []):
        testo = m.get("content") if isinstance(m.get("content"), str) else ""
        trovate = _RE_IMMAGINE.findall(testo)
        if trovate:
            return trovate[-1]
    return ""


async def _modifica_e_salva(stato: dict, dati: bytes, istruzioni: str) -> str:
    """Modifica la foto, la mostra e ritorna l'esito per il modello (o per l'utente). Conta come una foto del piano."""
    username = stato.get("username") or ""
    try:  # le modifiche si fanno sempre col modello gratuito: contano come foto standard
        scelta = await asyncio.to_thread(piani.prenota_foto, username, True)
    except piani.Limite as exc:
        return f"Nessuna foto modificata: limite del piano. Dillo all'utente con queste parole: «{exc}»"
    try:
        tipo, nuova = await asyncio.to_thread(modifica_foto.modifica, dati, istruzioni)
    except modifica_foto.ErroreModifica as exc:
        await asyncio.to_thread(piani.restituisci_foto, username, scelta)
        return f"Non sono riuscito a modificare la foto: {exc}"
    stato.setdefault("media", []).append(await asyncio.to_thread(media.salva_media, username or "anonimo", tipo, nuova))
    return "Foto modificata e gia' mostrata all'utente."


_RE_MEDIA_COPIATO = re.compile(r"\n*!\[media\]\((/media/[^)\s]+)\)")


_NOMI_STRUMENTI: set = set()


def _nomi_strumenti() -> set:
    """Tutti i nomi degli strumenti di Jack (dalle liste di questo modulo), letti una volta."""
    if not _NOMI_STRUMENTI:
        for valore in list(globals().values()):
            if isinstance(valore, list):
                for t in valore:
                    if isinstance(t, dict) and isinstance(t.get("function"), dict) and t["function"].get("name"):
                        _NOMI_STRUMENTI.add(t["function"]["name"])
        _NOMI_STRUMENTI.add(dieta.ALTRI)
    return _NOMI_STRUMENTI


_RE_NOME_STRUMENTO = re.compile(r"`?\b[a-z]+(?:_[a-z0-9]+)+\b`?")


def senza_nomi_strumenti(testo: str) -> str:
    """Toglie dalla risposta le frasi che nominano gli strumenti interni («uso il comando pc_premi_tasti»): l'utente
    non li deve vedere. Se toglierle lasciasse la risposta vuota, toglie solo il nome."""
    nomi = _nomi_strumenti()
    trovato = lambda s: any(m.group(0).strip("`") in nomi for m in _RE_NOME_STRUMENTO.finditer(s))
    if not testo or not trovato(testo):
        return testo
    righe = []
    codice = False  # dentro un blocco di codice non si tocca niente
    for riga in testo.split("\n"):
        if riga.lstrip().startswith("```"):
            codice = not codice
        if codice or riga.lstrip().startswith("```") or not trovato(riga):
            righe.append(riga)
            continue
        frasi = re.split(r"(?<=[.!?…])\s+", riga)
        tenute = [f for f in frasi if not trovato(f)]
        if tenute or not riga.strip():
            righe.append(" ".join(tenute))
    pulito = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    if pulito:
        return pulito
    return re.sub(r"\s{2,}", " ", _RE_NOME_STRUMENTO.sub(
        lambda m: "" if m.group(0).strip("`") in nomi else m.group(0), testo)).strip()


def _chiudi(stato: dict, testo: str) -> dict:
    # Il modello a volte ricopia dalla chat il segno di un'immagine vecchia: comparirebbe due volte.
    vecchi = " ".join(m.get("content") for m in stato.get("messages") or [] if isinstance(m.get("content"), str))
    voce = _voce_filtrata()
    if voce:
        voce.fine()
    content = correggi_identita(senza_nomi_strumenti(testo or ""))
    if isinstance(stato.get("chiesto"), str) and formato.da_correggere(stato["chiesto"]):
        content = formato.applica_correzioni(content, stato["chiesto"])
    if content.strip() != (testo or "").strip() and not voce:
        # Sullo schermo resterebbe il testo di prima (con i nomi degli strumenti o l'identita' sbagliata), diverso da
        # quello salvato. A voce no: il filtro l'ha gia' cambiato mentre si diceva.
        _evento("reset")
        _evento("testo", content)
    if stato.get("normale"):
        # La stessa forma con ogni AI anche nella chat salvata: l'app l'ha gia' messa in ordine mentre arrivava (stesse
        # regole), e l'AI che risponde dopo vede le risposte di prima tutte uguali e continua cosi'.
        content = formato.uniforma(content)
    if "![media](" in content:
        pulito = _RE_MEDIA_COPIATO.sub(
            lambda m: "" if m.group(1) in vecchi and m.group(1) not in stato["media"] else m.group(0), content)
        content = pulito.rstrip() if pulito != content else content
    for percorso in stato["media"]:
        estensione = percorso.split("?")[0].rsplit(".", 1)[-1].lower()
        if estensione in _DA_SCARICARE:
            content += f"\n\n[📎 {_DA_SCARICARE[estensione]}]({percorso})"
        else:
            content += f"\n\n![media]({percorso})"
    return {"reply": content, "passi": list(stato.get("passi", [])), "fonti": list(stato.get("fonti", [])),
            "azioni": azioni_per_registro(stato), "ricevute": ricevute_della_risposta(stato),
            **({"riservato": True} if stato.get("riservato") else {})}


def _tocca_a_un_altra(stato: dict) -> None:
    """L'AI che stava rispondendo non ha scritto niente: il prossimo tentativo lo fa un'altra. Prima lo si richiedeva a lei,
    che di solito taceva di nuovo, e arrivava «Non sono riuscito a formulare una risposta»."""
    fisso, scelta = _MODELLO_FISSO.get(), _SCELTA.get()
    ultimo = fisso.pop(stato["model"], None) if fisso else None
    if ultimo and scelta is not None:
        scelta.evita = scelta_ai.cervello_di(ultimo[1])


async def _finale(stato: dict, msg: dict) -> dict:
    _ricorda_chi_ha_risposto(stato.get("conv_id") or "")
    if stato.get("schermo_usato"):
        asyncio.create_task(fine_schermo(stato["username"], stato.get("conv_id") or ""))
    _mostra_da_solo(stato)
    messages = stato["messages"]
    content = msg.get("content")
    if ragionamento.e_segnale(content):
        content = None  # il segnale interno non arriva mai all'utente
    if not content:
        # Capita, raramente, che dopo uno strumento andato in errore (es. una
        # ricerca web non riuscita) il modello non produca un testo finale: un
        # secondo tentativo con un promemoria esplicito di solito basta a fargli
        # rispondere comunque con quello che sa, invece di bloccarsi.
        messages.append({"role": "user", "content": "Rispondi comunque con qualcosa di utile, anche solo con quello che sai già."})
        _tocca_a_un_altra(stato)
        try:
            data = await _chiama_con_riserve(messages, stato["model"], tools=None)
            content = data["choices"][0]["message"].get("content")
        except AIRouterError:
            content = None
        if ragionamento.e_segnale(content):
            content = None

    if not content:
        if stato["media"]:
            # Il media è stato generato ma il modello non ha scritto una didascalia.
            content = "Ecco qui:"
        else:
            # Anche il secondo tentativo non ha prodotto nulla: meglio una
            # risposta chiara all'utente che un errore tecnico.
            content = "Non sono riuscito a formulare una risposta a questa richiesta: puoi riprovare o riformulare la domanda?"
    else:
        content = await _secondo_parere(stato, content)
        # Ultima difesa: «inviato», «creato», «salvato» che nessuno strumento ha fatto non arrivano all'utente.
        onesta = _togli_azioni_finte(stato, content)
        if onesta != content:
            if not _voce_filtrata():  # a voce il filtro l'ha gia' cambiata mentre si diceva
                _evento("reset")
                _evento("testo", onesta)
            content = onesta
    return _chiudi(stato, content)


async def indovina_nome(username: str, parte_email: str) -> dict:
    """Dal nome utente e dalla parte prima della @ prova a ricavare nome completo e soprannome.
    Ritorna {} se non riesce o se non sembrano il nome di una persona."""
    istruzioni = (
        "Ti do il nome utente di una persona e l'inizio del suo indirizzo email. Ricava il suo nome "
        "e cognome veri (maiuscole giuste, senza numeri) e il soprannome affettuoso con cui lo "
        "chiamerebbe un amico italiano (esempi: Gianluca -> Gianlu, Christian -> Cri, Lorenzo -> Lollo, "
        "Francesca -> Fra, Alessandro -> Ale; se non c'e' un diminutivo che si usa davvero, tieni il nome "
        "intero, es. Mario -> Mario). Se ci sono solo parole che non sono nomi di persona, "
        "lascia vuoto: non inventare. Rispondi SOLO con JSON: "
        '{"nome_completo": "", "nome_preferito": ""}'
    )
    try:
        data = await _chiama_muta(  # di servizio: mai il modello a pagamento
            [{"role": "system", "content": istruzioni},
             {"role": "user", "content": f"nome utente: {username}\nemail: {parte_email}"}],
            MODELLO_GENERICO, tools=None)
        testo = data["choices"][0]["message"].get("content") or ""
        dati = json.loads(re.search(r"\{[^{}]*\}", testo).group(0))
        return {k: str(dati.get(k) or "").strip()[:40] for k in ("nome_completo", "nome_preferito")}
    except (AIRouterError, KeyError, IndexError, AttributeError, ValueError):
        return {}


async def chiamata_di_servizio(messaggi: list[dict], riservata: bool = False) -> str:
    """Una richiesta di servizio (es. il riassunto di una chat lunga) a un modello gratuito: niente testo in chat,
    niente segnale «ci penso», mai il modello a pagamento (non costa crediti a nessuno: _chiama_con_riserve lo salta
    per le chiamate di servizio). '' se nessun servizio risponde.
    riservata: dati del Team o delle app collegate, solo a chi non addestra i modelli."""
    segni = (_EVENTI.set(None), _ATTENDI_SEGNALE.set(False), _PENSIERO.set("spento"), _SOLO_VELOCE.set(False),
             _DI_SERVIZIO.set(True))
    segno_riservato = _RISERVATO.set(True) if riservata or _dati_riservati(messaggi) else None
    risparmio = _RISPARMIA_OPENROUTER.set(True)
    try:
        data = await _chiama_con_riserve(messaggi, MODELLO_GENERICO, tools=None)
        return str(data["choices"][0]["message"].get("content") or "")
    except (AIRouterError, KeyError, IndexError, TypeError):
        return ""
    finally:
        _RISPARMIA_OPENROUTER.reset(risparmio)
        if segno_riservato is not None:
            _RISERVATO.reset(segno_riservato)
        _DI_SERVIZIO.reset(segni[4])
        _SOLO_VELOCE.reset(segni[3])
        _PENSIERO.reset(segni[2])
        _ATTENDI_SEGNALE.reset(segni[1])
        _EVENTI.reset(segni[0])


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
    # In fondo, l'ultima parola: i modelli piccoli seguono quella (prima capitava un titolo in inglese).
    richiesta = {"role": "user", "content": "Ora scrivi solo il titolo di questa conversazione, in italiano."}
    # Una chiamata di servizio: niente testo in chat, niente segnale «ci penso», risposta di getto.
    segni = (_EVENTI.set(None), _ATTENDI_SEGNALE.set(False), _PENSIERO.set("spento"), _DI_SERVIZIO.set(True))
    risparmio = _RISPARMIA_OPENROUTER.set(True)  # il titolo non vale una delle risposte gratuite di OpenRouter
    try:
        data = await _chiama_con_riserve([istruzioni, *messaggi_recenti, richiesta], MODELLO_GENERICO, tools=None)
        testo = data["choices"][0]["message"].get("content")
        if not testo:
            return ""
        titolo = testo.strip().splitlines()[-1].strip().strip('*#"\'«».: ')
        # Alcuni modelli gratuiti scrivono il loro ragionamento al posto del titolo: si scarta.
        if len(titolo.split()) > 8 or re.search(r"\b(utente|titolo|conversazione)\b", titolo, re.I):
            return ""
        return titolo[:60]
    except (AIRouterError, KeyError, IndexError):
        return ""
    finally:
        _RISPARMIA_OPENROUTER.reset(risparmio)
        _DI_SERVIZIO.reset(segni[3])
        _PENSIERO.reset(segni[2])
        _ATTENDI_SEGNALE.reset(segni[1])
        _EVENTI.reset(segni[0])
