"""Connettori: Jack lavora con le app della persona, anche con piu' account dello stesso servizio.

Due famiglie:
- Integrati (Gmail, Google Drive, Google Calendar, Spotify, Outlook, OneDrive): OAuth 2 classico con
  le chiavi di Jack nelle variabili d'ambiente (vedi docs/connettori.md). Senza chiavi restano
  nell'elenco come «non ancora attivi».
- MCP (Notion, Dropbox, Canva, Todoist... e qualsiasi indirizzo MCP scritto a mano): Jack si
  registra da solo presso il servizio (registrazione dinamica OAuth) e usa gli strumenti che il
  servizio offre. Niente chiavi da configurare. Vedi mcp_client.py. Alcuni (Slack, GitHub, Asana,
  Box, HubSpot, Zoom...) non accettano registrazioni automatiche: usano la chiave di Jack per quel servizio
  («chiavi» nel catalogo, variabili <NOME>_CLIENT_ID e _CLIENT_SECRET). Quelli pubblici (Kiwi.com,
  trivago...) non chiedono nessun accesso e si collegano subito.
- Alexa non e' un'app che Jack usa ma il contrario: dagli Echo si parla con Jack (alexa.py). Sta nel
  catalogo per farsi trovare, ma si collega dall'app Alexa. WhatsApp (tipo «pc») lo usa Jack Code sul PC della persona.
- La maggior parte delle app sta in catalogo_app.py.

Sicurezza:
- I gettoni (access/refresh token) stanno cifrati (Fernet, chiave derivata da SECRET_KEY) nei dati
  di servizio dell'utente (`_connettori`), mai mandati al browser ne' esportati.
- Il ritorno da Google/Spotify/... vale solo se chi torna e' la stessa persona che ha avviato il
  collegamento: stessa sessione di Jack nel browser. Se il ritorno arriva in un browser senza
  sessione (l'app Android apre le pagine di accesso in Chrome), il collegamento resta in sospeso
  e si completa solo scrivendo nell'app di Jack (cioe' da dentro l'account giusto) il codice che
  la pagina mostra: chi manda a qualcun altro un link di collegamento non ottiene niente.
- Gli indirizzi MCP scritti a mano devono essere https e pubblici (niente rete interna).
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import secrets
import socket
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlparse

import httpx
from cryptography.fernet import Fernet, InvalidToken

from . import argini, catalogo_app, config, mcp_client, play_store, preferenze

MAX_COLLEGAMENTI = 40
DURATA_FLUSSO = 15 * 60       # secondi per finire l'accesso sulla pagina del servizio
DURATA_CODICE = 10 * 60       # secondi per scrivere in Jack il codice del ritorno senza sessione
MAX_TENTATIVI_CODICE = 5
DURATA_CACHE = 300            # secondi: l'elenco non si rilegge a ogni messaggio (le modifiche passano da qui)

GOOGLE_AUTORIZZA = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_REVOCA = "https://oauth2.googleapis.com/revoke"
SPOTIFY_AUTORIZZA = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN = "https://accounts.spotify.com/api/token"
MICROSOFT_AUTORIZZA = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
MICROSOFT_TOKEN = "https://login.microsoftonline.com/common/oauth2/v2.0/token"

_G = "https://www.googleapis.com/auth/"
_MS_BASE = ["offline_access", "openid", "email", "profile", "User.Read"]

# gruppo = cosa sa fare (gli strumenti in connettori_strumenti.py); sigla e colore = il bollino nell'elenco.
CATALOGO: dict[str, dict] = {
    "gmail": {"nome": "Gmail", "tipo": "google", "gruppi": ["posta"], "sigla": "M", "colore": "#EA4335",
              "descr": "Cerca, leggi e scrivi le tue mail",
                "sa": ["Cerca e legge le mail, anche gli allegati", "Scrive e risponde (prima ti chiede)", "Prepara bozze da rivedere"],
              "scope": [_G + "gmail.readonly", _G + "gmail.compose"]},
    "google_drive": {"nome": "Google Drive", "tipo": "google", "gruppi": ["file"], "sigla": "D", "colore": "#1FA463",
                     "descr": "Documenti, fogli e file: li legge e ne crea di nuovi",
                "sa": ["Cerca nei tuoi file", "Legge documenti, fogli, PDF e presentazioni",
                       "Crea documenti e fogli nuovi (prima ti chiede)"],
                     "scope": [_G + "drive.readonly", _G + "drive.file"]},
    "google_calendar": {"nome": "Google Calendar", "tipo": "google", "gruppi": ["calendario"], "sigla": "31",
                        "colore": "#4285F4", "descr": "I tuoi impegni: li guarda e ne aggiunge",
                "sa": ["Ti dice cosa hai in programma", "Aggiunge impegni (prima ti chiede)"],
                        "scope": [_G + "calendar.events"]},
    "spotify": {"nome": "Spotify", "tipo": "spotify", "gruppi": ["musica"], "sigla": "S", "colore": "#1DB954",
                "descr": "Cerca e fa partire la musica, crea playlist",
                "sa": ["Fa partire brani, album e playlist (serve Premium)", "Pausa, avanti, volume",
                       "Crea playlist su misura (prima ti chiede)"],
                "scope": ["user-read-email", "user-read-private", "user-read-playback-state", "user-modify-playback-state",
                          "user-read-currently-playing", "playlist-read-private", "playlist-modify-private",
                          "playlist-modify-public", "user-library-read", "user-top-read", "user-read-recently-played"]},
    "outlook": {"nome": "Outlook", "tipo": "microsoft", "gruppi": ["posta", "calendario", "contatti"], "sigla": "O",
                "colore": "#0F6CBD", "descr": "Posta, calendario e contatti di Microsoft (anche Hotmail e Live)",
                "sa": ["Cerca e legge le mail di tutte le caselle, anche gli allegati", "Scrive e risponde (prima ti chiede)",
                       "Guarda gli impegni e ne aggiunge", "Trova email e numeri dei contatti"],
                "scope": _MS_BASE + ["Mail.ReadWrite", "Mail.Send", "Calendars.ReadWrite", "Contacts.Read"]},
    "onedrive": {"nome": "OneDrive", "tipo": "microsoft", "gruppi": ["file"], "sigla": "1D", "colore": "#0364B8",
                 "descr": "I file di OneDrive, anche Word ed Excel",
                 "scope": _MS_BASE + ["Files.ReadWrite"]},
    # Servizi MCP: si collegano da soli, senza chiavi di Jack.
    "notion": {"nome": "Notion", "tipo": "mcp", "url": "https://mcp.notion.com/mcp", "sigla": "N", "colore": "#191919",
               "descr": "Pagine, note e database"},
    "todoist": {"nome": "Todoist", "tipo": "mcp", "url": "https://ai.todoist.net/mcp", "sigla": "T", "colore": "#E44332",
                "descr": "Le tue cose da fare"},
    "dropbox": {"nome": "Dropbox", "tipo": "mcp", "url": "https://mcp.dropbox.com/mcp", "chiavi": "DROPBOX", "sigla": "Db", "colore": "#0061FE",
                "parametri": {"token_access_type": "offline"},  # se no il collegamento dura 4 ore
                "descr": "File e cartelle di Dropbox"},
    "canva": {"nome": "Canva", "tipo": "mcp", "url": "https://api.canva.com/connect/v1/mcp", "chiavi": "CANVA", "sigla": "C", "colore": "#7D2AE8",
              "descr": "I tuoi progetti grafici"},
    "airtable": {"nome": "Airtable", "tipo": "mcp", "url": "https://mcp.airtable.com/mcp", "sigla": "A", "colore": "#18BFFF",
                 "descr": "Basi di dati e tabelle"},
    "clickup": {"nome": "ClickUp", "tipo": "mcp", "url": "https://mcp.clickup.com/mcp", "sigla": "Cu", "colore": "#7B68EE",
                "descr": "Attività, progetti e documenti"},
    "monday": {"nome": "monday.com", "tipo": "mcp", "url": "https://mcp.monday.com/mcp", "sigla": "m", "colore": "#FF3D57",
               "descr": "Bacheche e lavori del team"},
    "miro": {"nome": "Miro", "tipo": "mcp", "url": "https://mcp.miro.com/", "sigla": "Mi", "colore": "#FFD02F",
             "descr": "Lavagne e schemi"},
    "calendly": {"nome": "Calendly", "tipo": "mcp", "url": "https://mcp.calendly.com", "sigla": "Ca", "colore": "#006BFF",
                 "descr": "Appuntamenti e disponibilità"},
    "zapier": {"nome": "Zapier", "tipo": "mcp", "url": "https://mcp.zapier.com/api/mcp/mcp", "sigla": "Z", "colore": "#FF4F00",
               "descr": "Migliaia di altre app, con le azioni che scegli tu su Zapier"},
    "atlassian": {"nome": "Jira e Confluence", "tipo": "mcp", "url": "https://mcp.atlassian.com/v1/mcp", "sigla": "J",
                  "colore": "#0C66E4", "descr": "Ticket di Jira e pagine di Confluence"},
    "linear": {"nome": "Linear", "tipo": "mcp", "url": "https://mcp.linear.app/mcp", "sigla": "L", "colore": "#5E6AD2",
               "descr": "Segnalazioni e progetti"},
    "figma": {"nome": "Figma", "tipo": "mcp", "url": "https://mcp.figma.com/mcp", "chiavi": "FIGMA", "sigla": "F", "colore": "#A259FF",
              "descr": "I file di design"},
    "jotform": {"nome": "Jotform", "tipo": "mcp", "url": "https://mcp.jotform.com/", "sigla": "Jf", "colore": "#FF6100",
                "descr": "Moduli e risposte raccolte"},
    "wix": {"nome": "Wix", "tipo": "mcp", "url": "https://mcp.wix.com/mcp", "sigla": "W", "colore": "#116DFF",
            "descr": "Il tuo sito Wix"},
    "webflow": {"nome": "Webflow", "tipo": "mcp", "url": "https://mcp.webflow.com/mcp", "sigla": "Wf", "colore": "#146EF5",
                "descr": "Il tuo sito Webflow"},
    "huggingface": {"nome": "Hugging Face", "tipo": "mcp", "url": "https://huggingface.co/mcp", "sigla": "HF",
                    "colore": "#FF9D00", "descr": "Modelli, dataset e spazi di IA"},
    "netlify": {"nome": "Netlify", "tipo": "mcp", "url": "https://netlify-mcp.netlify.app/mcp", "sigla": "Nt",
                "colore": "#05BDBA", "descr": "Pubblicare e gestire siti"},
    "vercel": {"nome": "Vercel", "tipo": "mcp", "url": "https://mcp.vercel.com", "sigla": "V", "colore": "#111111",
               "descr": "Progetti e pubblicazioni"},
    "supabase": {"nome": "Supabase", "tipo": "mcp", "url": "https://mcp.supabase.com/mcp", "sigla": "Sb", "colore": "#3ECF8E",
                 "descr": "Database e progetti"},
    "sentry": {"nome": "Sentry", "tipo": "mcp", "url": "https://mcp.sentry.dev/mcp", "sigla": "Se", "colore": "#362D59",
               "descr": "Errori delle tue app"},
    "cloudflare": {"nome": "Cloudflare", "tipo": "mcp", "url": "https://bindings.mcp.cloudflare.com/mcp", "sigla": "Cf",
                   "colore": "#F38020", "descr": "Worker, database e archivi"},
    # Con le stesse chiavi di Google e Microsoft.
    "google_tasks": {"nome": "Google Attività", "tipo": "google", "gruppi": ["attivita"], "sigla": "✓", "colore": "#2684FC",
                     "descr": "Le tue liste di cose da fare", "scope": [_G + "tasks"],
                     "sa": ["Ti dice cosa hai da fare", "Aggiunge cose da fare, anche con la scadenza", "Le spunta quando sono fatte"]},
    "google_contacts": {"nome": "Google Contatti", "tipo": "google", "gruppi": ["contatti"], "sigla": "C", "colore": "#1A73E8",
                        "descr": "Email e numeri dei tuoi contatti",
                        "scope": [_G + "contacts.readonly", _G + "contacts.other.readonly"],
                        "sa": ["Trova l'email o il numero di una persona", "Così puoi dire «scrivi a Marco» senza l'indirizzo"]},
    "youtube": {"nome": "YouTube", "tipo": "google", "gruppi": ["video"], "sigla": "▶", "colore": "#FF0000",
                "descr": "Video, le tue playlist e i canali che segui", "scope": [_G + "youtube.readonly"],
                "sa": ["Cerca video", "Le tue playlist, i video che ti piacciono e le iscrizioni"]},
    "microsoft_todo": {"nome": "Microsoft To Do", "tipo": "microsoft", "gruppi": ["attivita"], "sigla": "✓",
                       "colore": "#2564CF", "descr": "Le tue liste di cose da fare", "scope": _MS_BASE + ["Tasks.ReadWrite"],
                       "sa": ["Ti dice cosa hai da fare", "Aggiunge cose da fare, anche con la scadenza", "Le spunta quando sono fatte"]},
    "onenote": {"nome": "OneNote", "tipo": "microsoft", "gruppi": ["note"], "sigla": "N", "colore": "#7719AA",
                "descr": "I tuoi blocchi appunti", "scope": _MS_BASE + ["Notes.ReadWrite"],
                "sa": ["Cerca e legge le pagine", "Scrive pagine nuove (prima ti chiede)"]},
    # MCP che vogliono la chiave di Jack per quel servizio (niente registrazione automatica).
    "slack": {"nome": "Slack", "tipo": "mcp", "url": "https://mcp.slack.com/mcp", "chiavi": "SLACK", "sigla": "S",
              "colore": "#4A154B", "descr": "Messaggi, canali e persone del tuo Slack"},
    "github": {"nome": "GitHub", "tipo": "mcp", "url": "https://api.githubcopilot.com/mcp/", "chiavi": "GITHUB", "sigla": "G",
               "colore": "#181717", "descr": "Repository, issue e pull request"},
    "asana": {"nome": "Asana", "tipo": "mcp", "url": "https://mcp.asana.com/v2/mcp", "chiavi": "ASANA", "sigla": "A",
              "colore": "#F06A6A", "descr": "Progetti e attività del team"},
    "box": {"nome": "Box", "tipo": "mcp", "url": "https://mcp.box.com", "chiavi": "BOX", "sigla": "B", "colore": "#0061D5",
            "descr": "File e cartelle di Box"},
    "hubspot": {"nome": "HubSpot", "tipo": "mcp", "url": "https://mcp.hubspot.com/", "chiavi": "HUBSPOT", "sigla": "H",
                "colore": "#FF7A59", "descr": "Contatti, aziende e trattative"},
    # MCP che si collegano da soli.
    "evernote": {"nome": "Evernote", "tipo": "mcp", "url": "https://mcp.evernote.com/mcp", "sigla": "E", "colore": "#00A82D",
                 "descr": "Note e taccuini"},
    "gamma": {"nome": "Gamma", "tipo": "mcp", "url": "https://mcp.gamma.app/mcp", "chiavi": "GAMMA", "sigla": "G", "colore": "#3B5BDB",
              "descr": "Presentazioni, documenti e pagine web in un attimo"},
    "granola": {"nome": "Granola", "tipo": "mcp", "url": "https://mcp.granola.ai/mcp", "sigla": "G", "colore": "#5B8C2A",
                "descr": "Gli appunti delle tue riunioni"},
    "fireflies": {"nome": "Fireflies", "tipo": "mcp", "url": "https://api.fireflies.ai/mcp", "sigla": "F", "colore": "#E3156D",
                  "descr": "Trascrizioni e riassunti delle riunioni"},
    "cal_com": {"nome": "Cal.com", "tipo": "mcp", "url": "https://mcp.cal.com/mcp", "sigla": "Ca", "colore": "#292929",
                "descr": "Appuntamenti e prenotazioni"},
    "coda": {"nome": "Coda", "tipo": "mcp", "url": "https://coda.io/apis/mcp", "sigla": "C", "colore": "#F46A54",
             "descr": "Documenti e tabelle di Coda"},
    "wordpress": {"nome": "WordPress.com", "tipo": "mcp", "url": "https://public-api.wordpress.com/wpcom/v2/mcp/v1",
                  "sigla": "W", "colore": "#21759B", "descr": "Il tuo sito o blog su WordPress.com"},
    "lucid": {"nome": "Lucid", "tipo": "mcp", "url": "https://mcp.lucid.app/mcp", "sigla": "L", "colore": "#282C33",
              "descr": "Diagrammi di Lucidchart e lavagne di Lucidspark"},
    "mermaid": {"nome": "Mermaid Chart", "tipo": "mcp", "url": "https://mcp.mermaidchart.com/mcp", "sigla": "M",
                "colore": "#FF3670", "descr": "Diagrammi e schemi scritti come testo"},
    "intercom": {"nome": "Intercom", "tipo": "mcp", "url": "https://mcp.intercom.com/mcp", "chiavi": "INTERCOM", "sigla": "I", "colore": "#1F8DED",
                 "descr": "Conversazioni con i clienti e assistenza"},
    "attio": {"nome": "Attio", "tipo": "mcp", "url": "https://mcp.attio.com/mcp", "sigla": "A", "colore": "#111111",
              "descr": "Il CRM: contatti, aziende e trattative"},
    "close": {"nome": "Close", "tipo": "mcp", "url": "https://mcp.close.com/mcp", "sigla": "C", "colore": "#2A5CAA",
              "descr": "Il CRM per vendere: contatti e trattative"},
    "klaviyo": {"nome": "Klaviyo", "tipo": "mcp", "url": "https://mcp.klaviyo.com/mcp", "sigla": "K", "colore": "#232426",
                "descr": "Email e SMS di marketing"},
    "posthog": {"nome": "PostHog", "tipo": "mcp", "url": "https://mcp.posthog.com/mcp", "sigla": "P", "colore": "#F54E00",
                "descr": "Statistiche e analisi del prodotto"},
    "amplitude": {"nome": "Amplitude", "tipo": "mcp", "url": "https://mcp.amplitude.com/mcp", "sigla": "A",
                  "colore": "#1E61F0", "descr": "Analisi del prodotto e di chi lo usa"},
    "mixpanel": {"nome": "Mixpanel", "tipo": "mcp", "url": "https://mcp.mixpanel.com/mcp", "sigla": "M", "colore": "#7856FF",
                 "descr": "Analisi del prodotto e di chi lo usa"},
    "neon": {"nome": "Neon", "tipo": "mcp", "url": "https://mcp.neon.tech/mcp", "sigla": "N", "colore": "#00E599",
             "descr": "Database Postgres"},
    "postman": {"nome": "Postman", "tipo": "mcp", "url": "https://mcp.postman.com/mcp", "sigla": "P", "colore": "#FF6C37",
                "descr": "API, collezioni e prove"},
    "sanity": {"nome": "Sanity", "tipo": "mcp", "url": "https://mcp.sanity.io", "sigla": "S", "colore": "#F03E2F",
               "descr": "I contenuti del tuo sito"},
    "apify": {"nome": "Apify", "tipo": "mcp", "url": "https://mcp.apify.com", "sigla": "Ap", "colore": "#246DFF",
              "descr": "Raccoglie dati dai siti con migliaia di strumenti pronti"},
    "context7": {"nome": "Context7", "tipo": "mcp", "url": "https://mcp.context7.com/mcp", "sigla": "C7", "colore": "#059669",
                 "descr": "Documentazione aggiornata di librerie e framework"},
    # Pubblici: nessun account, si collegano subito.
    "kiwi": {"nome": "Kiwi.com", "tipo": "mcp", "url": "https://mcp.kiwi.com", "sigla": "K", "colore": "#00A991",
             "descr": "Cerca voli: prezzi, orari e scali", "pubblico": True},
    "trivago": {"nome": "trivago", "tipo": "mcp", "url": "https://mcp.trivago.com/mcp", "sigla": "t", "colore": "#E32851",
                "descr": "Cerca hotel e confronta i prezzi", "pubblico": True},
    "excalidraw": {"nome": "Excalidraw", "tipo": "mcp", "url": "https://mcp.excalidraw.com/mcp", "sigla": "Ex",
                   "colore": "#6965DB", "descr": "Schemi e disegni a mano libera", "pubblico": True},
    "deepwiki": {"nome": "DeepWiki", "tipo": "mcp", "url": "https://mcp.deepwiki.com/mcp", "sigla": "DW", "colore": "#111111",
                 "descr": "Spiega i progetti open source di GitHub", "pubblico": True},
    "mslearn": {"nome": "Microsoft Learn", "tipo": "mcp", "url": "https://learn.microsoft.com/api/mcp", "sigla": "ML",
                "colore": "#0078D4", "descr": "La documentazione ufficiale di Microsoft", "pubblico": True},
    # Il contrario di un'app collegata: dagli Echo si parla con Jack (alexa.py).
    "alexa": {"nome": "Alexa", "tipo": "alexa", "sigla": "A", "colore": "#00CAFF",
              "descr": "Parla con Jack dai tuoi Echo: «Alexa, apri Jack»",
              "sa": ["Ti risponde a voce, come in chat", "Legge le tue app collegate: mail, impegni, cose da fare",
                     "Le conversazioni restano nella chat «Alexa» di Jack"]},
}
# Gruppi dell'elenco nelle Impostazioni, nell'ordine in cui si vedono: titolo, nome corto della linguetta, app.
CATEGORIE = [
    ("Posta, calendario e contatti", "Posta", [
        "gmail", "outlook", "google_calendar", "google_contacts", "calendly", "cal_com"]),
    ("Social e pubblicità", "Social", [
        "whatsapp", "metricool", "hootsuite", "publer", "blotato", "upload_post", "typefully", "tiktok", "manychat",
        "respondio", "windsor", "supermetrics", "linktree", "bitly", "whatsapp_business", "meta_ads", "x", "discord"]),
    ("File, note e firme", "File", [
        "google_drive", "onedrive", "dropbox", "box", "notion", "evernote", "onenote", "coda", "craft", "readwise",
        "mem", "tana", "slite", "nuclino", "guru", "gitbook", "ilovepdf", "pcloud", "egnyte", "pandadoc", "signnow",
        "docusign"]),
    ("Cose da fare e progetti", "Da fare", [
        "google_tasks", "microsoft_todo", "todoist", "asana", "clickup", "monday", "airtable", "atlassian", "linear",
        "trello", "ticktick", "basecamp", "hive", "sunsama", "akiflow", "toggl", "harvest", "shortcut"]),
    ("Musica, video e casa", "Musica", [
        "spotify", "youtube", "alexa", "suno", "sonos", "viberate", "elevenlabs", "heygen", "synthesia", "descript",
        "veed", "invideo", "runway", "opus", "tella"]),
    ("Viaggi e tempo libero", "Viaggi", [
        "kiwi", "trivago", "turkish", "navan", "ottotravel", "peek", "alltrails", "meetup", "luma", "withings",
        "peloton", "instacart"]),
    ("Grafica, foto e moduli", "Grafica", [
        "canva", "gamma", "figma", "miro", "lucid", "excalidraw", "mermaid", "jotform", "picsart", "unsplash",
        "whimsical", "eraser", "tldraw", "cloudinary", "typeform", "tally", "fillout"]),
    ("Squadra, riunioni e personale", "Squadra", [
        "slack", "granola", "fireflies", "zoom", "otter", "fathom", "tldv", "circleback", "krisp", "dialpad", "aircall",
        "factorial", "workable", "greenhouse", "dice_tech"]),
    ("Clienti e vendite", "Clienti", [
        "hubspot", "attio", "close", "intercom", "klaviyo", "pipedrive", "folk", "apollo", "hunter", "clay", "lemlist",
        "outreach", "gong", "gorgias", "crisp", "mailchimp", "mailerlite", "convertkit", "beehiiv", "substack",
        "customerio"]),
    ("Pagamenti, conti e negozi", "Soldi", [
        "stripe", "paypal", "mollie", "gocardless", "paddle", "recurly", "revenuecat", "wise", "qonto", "mercury",
        "brex", "ramp", "pleo", "holded", "pennylane", "carta", "shopify", "bigcommerce", "subbly", "gumroad",
        "morningstar", "coingecko", "cryptocom"]),
    ("Studio e ricerca", "Studiare", [
        "deepl", "udemy", "wolfram", "consensus", "scite", "semanticscholar", "exa", "tavily", "firecrawl",
        "brightdata", "simplescraper"]),
    ("Automazioni", "Automazioni", [
        "zapier", "apify", "make", "workato"]),
    ("Siti", "Siti", [
        "wordpress", "wix", "webflow", "sanity", "hostinger", "godaddy", "framer", "bubble", "bolt", "contentful",
        "elfsight", "similarweb", "ahrefs", "plausible", "fullstory"]),
    ("Sviluppo e dati", "Sviluppo", [
        "github", "vercel", "netlify", "supabase", "neon", "sentry", "cloudflare", "postman", "posthog", "amplitude",
        "mixpanel", "huggingface", "context7", "deepwiki", "mslearn", "gitlab", "railway", "digitalocean", "heroku",
        "expo", "bitrise", "buildkite", "mongodb", "planetscale", "prisma", "convex", "hex", "grafana", "datadog",
        "honeycomb", "launchdarkly", "statsig", "clerk", "workos", "stytch", "resend", "knock", "plaid", "mapbox",
        "jam", "magicpatterns", "socket", "semgrep", "ngrok", "globalping", "cloudflare_docs", "aws_docs", "astro"]),
]
CATALOGO.update(catalogo_app.ALTRE)
# Tolte dalla vista il 25/12/2026, come ha deciso Lorenzo: niente «Presto» per quello che non si accende gratis. Restano scritte qui sopra: il giorno
# che c'e' la loro chiave ricompaiono da sole. Vogliono una carta o un pagamento: Microsoft, X, Spotify. Un'approvazione: Figma, Slack, Intercom,
# DocuSign, Gamma, Discord (26/12). Un'azienda verificata: WhatsApp Business e la pubblicita' di Meta.
NASCOSTE = {"outlook", "onedrive", "onenote", "microsoft_todo", "x", "spotify", "figma", "slack", "intercom", "docusign", "gamma",
            "whatsapp_business", "meta_ads", "discord"}
PERSONALIZZATO = "mcp"  # un server MCP scritto a mano


# Le icone vere delle app (static/connettori/<id>.svg o .png). «Piene» = gia' a forma di icona d'app, col loro sfondo.
_CARTELLA_ICONE = Path(__file__).resolve().parent.parent / "static" / "connettori"
ICONE_PIENE = {"attio", "cal_com", "context7", "deepwiki", "kiwi", "granola", "zapier", "trivago", "jotform"} | catalogo_app.PIENE


def _carica_icone() -> dict[str, str]:
    icone = {}
    if _CARTELLA_ICONE.is_dir():
        for f in sorted(_CARTELLA_ICONE.iterdir()):
            if f.suffix in (".svg", ".png"):
                impronta = hashlib.sha1(f.read_bytes()).hexdigest()[:10]
                icone[f.stem] = f"/static/connettori/{f.name}?v={impronta}"
    return icone


ICONE = _carica_icone()


def icona(servizio: str) -> str:
    return ICONE.get(servizio, "")


def chiavi_servizio(servizio: str) -> tuple[str, str]:
    """La chiave di Jack per un MCP che non accetta registrazioni automatiche (Slack, GitHub...)."""
    nome = CATALOGO.get(servizio, {}).get("chiavi")
    if not nome:
        return "", ""
    return getattr(config, f"{nome}_CLIENT_ID", ""), getattr(config, f"{nome}_CLIENT_SECRET", "")


class ErroreConnettore(Exception):
    """Il messaggio si puo' mostrare cosi' com'e' (all'utente o a Jack)."""


# ------------------------------------------------------------------ chiavi e cifratura

def attivo(servizio: str) -> bool:
    """Il servizio si puo' collegare (gli integrati solo con le chiavi di Jack)."""
    voce = CATALOGO.get(servizio)
    if servizio == PERSONALIZZATO:
        return True
    if not voce:
        return False
    tipo = voce["tipo"]
    if tipo == "google":
        return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)
    if tipo == "spotify":
        return bool(config.SPOTIFY_CLIENT_ID and config.SPOTIFY_CLIENT_SECRET)
    if tipo == "microsoft":
        return bool(config.MICROSOFT_CLIENT_ID and config.MICROSOFT_CLIENT_SECRET)
    if tipo == "alexa":
        return bool(config.ALEXA_SKILL_ID and config.ALEXA_CLIENT_SECRET and config.ALEXA_PUBBLICA)
    if tipo == "pc":  # niente da collegare: Jack la usa sul PC della persona
        return True
    if voce.get("chiavi"):
        return all(chiavi_servizio(servizio))
    return tipo == "mcp"


def _cifrario() -> Fernet:
    seme = (config.SECRET_KEY or "jack-chiave-di-sviluppo") + "|connettori"
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(seme.encode()).digest()))


def _cifra(dati: dict) -> str:
    return _cifrario().encrypt(json.dumps(dati, separators=(",", ":")).encode()).decode()


def _decifra(testo: str) -> dict | None:
    try:
        return json.loads(_cifrario().decrypt(testo.encode()))
    except (InvalidToken, ValueError, TypeError):
        return None  # SECRET_KEY cambiata: il collegamento va rifatto


# ------------------------------------------------------------------ rete

TRASPORTO = None  # i test mettono qui un httpx.MockTransport
_CLIENTI: dict[int, httpx.AsyncClient] = {}


def _ip_non_pubblico(testo: str) -> bool:
    import ipaddress
    ip = ipaddress.ip_address(testo.split("%")[0])
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    return (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast
            or ip.is_unspecified or not getattr(ip, "is_global", True))  # "non globale": anche 100.64.0.0/10 (CGNAT)


def _indirizzo_pubblico(nome: str, porta: int) -> str:
    """L'indirizzo IP a cui collegarsi per questo nome, solo se tutti quelli che risponde sono pubblici."""
    try:
        trovati = [info[4][0] for info in socket.getaddrinfo(nome, porta, type=socket.SOCK_STREAM)]
    except socket.gaierror as exc:
        raise httpx.ConnectError(f"Indirizzo sconosciuto: {nome}") from exc
    if not trovati or any(_ip_non_pubblico(x) for x in trovati):
        raise httpx.ConnectError("Questo indirizzo porta a una rete privata: Jack non puo' usarlo.")
    return trovati[0]


class _SoloIndirizziPubblici(httpx.AsyncHTTPTransport):
    """Sul server, ogni richiesta dei connettori (anche verso gli indirizzi che un server MCP scritto a mano indica
    per il gettone o la registrazione) va solo verso la rete pubblica: il nome si risolve qui, si controlla, e la
    connessione va proprio a quell'indirizzo. Cosi' nessuno usa Jack per arrivare alla rete interna del server, ne'
    con un nome che al controllo porta fuori e un attimo dopo dentro (DNS rebinding)."""

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        nome = request.url.host
        porta = request.url.port or (443 if request.url.scheme == "https" else 80)
        ip = await asyncio.to_thread(_indirizzo_pubblico, nome, porta)
        if ip != nome:
            request.extensions = {**request.extensions, "sni_hostname": nome}  # il certificato resta quello del nome
            request.url = request.url.copy_with(host=ip)  # l'intestazione Host resta il nome
        return await super().handle_async_request(request)


# Una risposta, una volta aperta: un server MCP lo sceglie chi lo collega, e una risposta preparata apposta puo' essere piccola
# da spedire e riempire la memoria. I file di Google e Microsoft ne chiedono di piu' (connettori_strumenti._chiama).
MASSIMO_RISPOSTA = 3_000_000
SECONDI_RISPOSTA = 180


def http() -> httpx.AsyncClient:
    """Un client per ciclo di eventi: le connessioni restano aperte fra una chiamata e l'altra."""
    comune = {"timeout": 20, "event_hooks": argini.agganci(MASSIMO_RISPOSTA, SECONDI_RISPOSTA),
              "headers": {"User-Agent": "Jack/1.0", **argini.INTESTAZIONI}}
    if TRASPORTO is not None:
        return httpx.AsyncClient(transport=TRASPORTO, **comune)
    ciclo = id(asyncio.get_running_loop())
    cliente = _CLIENTI.get(ciclo)
    if cliente is None or cliente.is_closed:
        if len(_CLIENTI) > 8:
            _CLIENTI.clear()
        # Sul PC personale un server MCP sulla propria rete (o sul PC stesso) e' lecito; sul server no.
        trasporto = _SoloIndirizziPubblici() if config.SERVER_PUBBLICO else None
        cliente = _CLIENTI[ciclo] = httpx.AsyncClient(follow_redirects=False, transport=trasporto, **comune)
    return cliente


def url_pubblico(url: str) -> str:
    """Un indirizzo MCP scritto a mano: https, con un nome, e che porti fuori dalla rete interna."""
    import ipaddress

    url = (url or "").strip()
    pezzi = urlparse(url)
    if pezzi.scheme != "https" or not pezzi.hostname or len(url) > 500:
        raise ErroreConnettore("Serve un indirizzo che inizi con https://")
    try:
        indirizzi = socket.getaddrinfo(pezzi.hostname, pezzi.port or 443)
    except socket.gaierror:
        raise ErroreConnettore("Non trovo questo indirizzo: controlla che sia scritto giusto.")
    for info in indirizzi:
        if _ip_non_pubblico(info[4][0]):
            raise ErroreConnettore("Questo indirizzo porta a una rete privata: Jack non può usarlo.")
    return url


controlla_url = url_pubblico  # i test lo sostituiscono per usare server finti


# ------------------------------------------------------------------ collegamenti salvati

_cache: dict[str, tuple[float, list]] = {}
_serratura = threading.Lock()
_serrature_rinnovo: dict[str, asyncio.Lock] = {}


def _salvati(username: str) -> list[dict]:
    scade, elenco = _cache.get(username, (0, None))
    if elenco is None or time.monotonic() > scade:
        elenco = list(preferenze.interni(username).get("_connettori") or [])
        _cache[username] = (time.monotonic() + DURATA_CACHE, elenco)
    return elenco


def _modifica(username: str, funzione) -> None:
    """Cambia l'elenco salvato (funzione(elenco) lo modifica sul posto)."""
    def aggiorna(dati: dict) -> None:
        elenco = list(dati.get("_connettori") or [])
        funzione(elenco)
        dati["_connettori"] = elenco
        _cache[username] = (time.monotonic() + DURATA_CACHE, elenco)

    with _serratura:
        preferenze.aggiorna_interni(username, aggiorna)


def _nome_servizio(voce: dict) -> str:
    if voce.get("servizio") == PERSONALIZZATO:
        return voce.get("titolo") or urlparse(voce.get("url", "")).hostname or "Connettore"
    return CATALOGO.get(voce.get("servizio"), {}).get("nome", voce.get("servizio", ""))


def vista(voce: dict) -> dict:
    """Quello che il browser puo' vedere di un collegamento (niente gettoni)."""
    info = CATALOGO.get(voce["servizio"], {})
    return {
        "id": voce["id"], "servizio": voce["servizio"], "nome_servizio": _nome_servizio(voce),
        "account": voce.get("account", ""), "nome": voce.get("nome", ""), "dal": voce.get("dal", ""),
        "rotto": bool(voce.get("rotto")), "sigla": info.get("sigla") or _nome_servizio(voce)[:1].upper(),
        "colore": info.get("colore") or "#6b7280", "url": voce.get("url", "") if voce["servizio"] == PERSONALIZZATO else "",
        "icona": icona(voce["servizio"]), "piena": voce["servizio"] in ICONE_PIENE,
    }


def elenco(username: str) -> list[dict]:
    return [vista(v) for v in _salvati(username)] if username else []


DAL_PLUS = "Le app collegate sono comprese dal piano Plus in su."
_compresi: dict[str, tuple[float, bool]] = {}


def compresi(username: str) -> bool:
    """Le app collegate ci sono da Plus in su, e per chi e' in un Team (deciso da Lorenzo il 31/12/2026). Si ricorda per poco: chi prende Plus le ritrova subito, coi
    collegamenti che aveva gia'."""
    if not username:
        return False
    scade, si = _compresi.get(username, (0.0, False))
    if time.monotonic() > scade:
        from . import piani   # solo qui
        si = piani.ammette(username, "connettori")
        if len(_compresi) > 5000:
            _compresi.clear()
        _compresi[username] = (time.monotonic() + (60 if si else 10), si)
    return si


def collegati(username: str) -> list[dict]:
    """I collegamenti che Jack puo' usare, con tutto quello che serve agli strumenti (senza gettoni in chiaro). Con Gratis nessuno: quelli di prima restano salvati, si vedono
    e si scollegano (elenco)."""
    return list(salvati) if username and (salvati := _salvati(username)) and compresi(username) else []


def _scheda(s: str) -> dict:
    info = CATALOGO[s]
    tipo = info["tipo"]
    return {"id": s, "nome": info["nome"], "descr": info["descr"].replace("'", "’"), "sigla": info["sigla"],
            "colore": info["colore"], "attivo": attivo(s), "mcp": tipo == "mcp", "tipo": tipo,
            "pubblico": bool(info.get("pubblico")), "icona": icona(s), "piena": s in ICONE_PIENE,
            "sa": [x.replace("'", "’") for x in info.get("sa", [])],
            "fornitore": {"google": "Google", "microsoft": "Microsoft", "spotify": "Spotify"}.get(tipo, info["nome"])}


def in_vista(servizio: str) -> bool:
    """L'app si fa vedere nell'elenco, nei consigli e nei conti?"""
    return servizio in CATALOGO and (servizio not in NASCOSTE or attivo(servizio))


def catalogo() -> list[dict]:
    return [{"titolo": titolo.replace("'", "’"), "breve": breve, "servizi": [_scheda(s) for s in ids if in_vista(s)]}
            for titolo, breve, ids in CATEGORIE]


def rinomina(username: str, cid: str, nome: str) -> bool:
    nome = " ".join((nome or "").split())[:30]
    trovato = []

    def cambia(elenco_: list) -> None:
        for v in elenco_:
            if v["id"] == cid:
                v["nome"] = nome
                trovato.append(v)

    _modifica(username, cambia)
    return bool(trovato)


async def scollega(username: str, cid: str) -> bool:
    tolti = []

    def togli(elenco_: list) -> None:
        for v in list(elenco_):
            if v["id"] == cid:
                elenco_.remove(v)
                tolti.append(v)

    await asyncio.to_thread(_modifica, username, togli)
    restano = [x.get("account") for x in _salvati(username) if CATALOGO.get(x["servizio"], {}).get("tipo") == "google"] if tolti else []
    for v in tolti:  # Google: si ritira anche il permesso, cosi' sparisce da «App collegate» dell'account
        # Il permesso che si ritira e' di Jack per tutto l'account: tolto il Calendario smetteva di andare anche Gmail.
        if any(not a or not v.get("account") or a == v["account"] for a in restano):
            continue
        segreto = _decifra(v.get("segreto", "")) or {}
        if CATALOGO.get(v["servizio"], {}).get("tipo") == "google" and (segreto.get("refresh") or segreto.get("access")):
            try:
                await http().post(GOOGLE_REVOCA, data={"token": segreto.get("refresh") or segreto.get("access")})
            except httpx.HTTPError:
                pass
    mcp_client.dimentica(cid)
    return bool(tolti)


def _salva_collegamento(username: str, nuova: dict) -> dict:
    """Stesso servizio e stesso account = si aggiornano i gettoni; altrimenti un account in piu'."""
    risultato = {}

    def aggiungi(elenco_: list) -> None:
        rifare = nuova.pop("sostituisci", "")
        for v in elenco_:
            if rifare and v["id"] == rifare and v["servizio"] == nuova["servizio"]:
                v.update(segreto=nuova["segreto"], rotto=False, strumenti=nuova.get("strumenti", v.get("strumenti")),
                         account=nuova["account"] or v.get("account", ""))
                risultato.update(v)
                return
        for v in elenco_:
            stesso_url = v.get("url", "") == nuova.get("url", "")
            if v["servizio"] == nuova["servizio"] and stesso_url and nuova["account"] and v.get("account") == nuova["account"]:
                v.update(segreto=nuova["segreto"], rotto=False, strumenti=nuova.get("strumenti", v.get("strumenti")),
                         titolo=nuova.get("titolo") or v.get("titolo"))
                risultato.update(v)
                return
        if len(elenco_) >= MAX_COLLEGAMENTI:
            raise ErroreConnettore(f"Hai già {MAX_COLLEGAMENTI} collegamenti: togline uno prima di aggiungerne altri.")
        if not nuova["account"]:  # servizi che non dicono chi sei: «Account 2», «Account 3»...
            stessi = sum(1 for v in elenco_ if v["servizio"] == nuova["servizio"])
            nuova["account"] = f"Account {stessi + 1}" if stessi else ""
        elenco_.append(nuova)
        risultato.update(nuova)

    _modifica(username, aggiungi)
    return risultato


# ------------------------------------------------------------------ inizio del collegamento

_FLUSSI: dict[str, dict] = {}       # stato OAuth -> chi, cosa, verifier PKCE...
_DA_CONFERMARE: dict[str, dict] = {}  # codice a 6 cifre -> collegamento pronto, in attesa dell'app


def _pulisci() -> None:
    adesso = time.time()
    for diz in (_FLUSSI, _DA_CONFERMARE):
        for k in [k for k, v in diz.items() if v["scade"] < adesso]:
            diz.pop(k, None)
    # Anche i contatori per utente: dopo dieci minuti non servono piu', e senza pulizia crescerebbero per sempre.
    for nome in [u for u, prove in _TENTATIVI_UTENTE.items() if not prove or adesso - prove[-1] > 600]:
        _TENTATIVI_UTENTE.pop(nome, None)
    for nome in [u for u, esito in _ESITI.items() if adesso - esito.get("quando", 0) > 600]:
        _ESITI.pop(nome, None)


def _pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    sfida = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, sfida


async def inizia(username: str, servizio: str, ritorno: str, url_mcp: str = "", sostituisci: str = "") -> str:
    """L'indirizzo della pagina del servizio dove la persona dice «Consenti». sostituisci = id di un
    collegamento da rifare (es. scaduto): i gettoni nuovi vanno su quello invece di aggiungerne uno.
    Un server MCP pubblico (senza accesso) si collega subito: ritorna "" e il collegamento c'e' gia'."""
    _pulisci()
    if CATALOGO.get(servizio, {}).get("tipo") == "alexa":
        raise ErroreConnettore("Alexa si collega dall'app Alexa: cerca la skill «Jack» e premi «Abilita».")
    if CATALOGO.get(servizio, {}).get("tipo") == "pc":
        raise ErroreConnettore("Non serve collegarla: chiedi a Jack Code, sul PC dove la usi.")
    if len(_FLUSSI) > 5000:
        raise ErroreConnettore("Troppi collegamenti in corso: riprova tra qualche minuto.")
    if not attivo(servizio):
        raise ErroreConnettore("Questo collegamento non è ancora attivo su Jack.")
    if sum(1 for f in _FLUSSI.values() if f["u"] == username) > 10:
        raise ErroreConnettore("Hai troppi collegamenti a metà: finiscine uno o riprova tra 15 minuti.")
    stato = secrets.token_urlsafe(24)
    verifier, sfida = _pkce()
    flusso = {"u": username, "servizio": servizio, "verifier": verifier, "ritorno": ritorno,
              "scade": time.time() + DURATA_FLUSSO, "sostituisci": sostituisci[:40], "negozio": play_store.qui()}
    voce = CATALOGO.get(servizio, {"tipo": "mcp"})
    tipo = voce["tipo"]
    if tipo == "google":
        url = GOOGLE_AUTORIZZA + "?" + urlencode({
            "client_id": config.GOOGLE_CLIENT_ID, "redirect_uri": ritorno, "response_type": "code",
            "scope": " ".join(["openid", "email", *voce["scope"]]), "access_type": "offline",
            "prompt": "consent select_account", "state": stato,
            "code_challenge": sfida, "code_challenge_method": "S256"})
    elif tipo == "spotify":
        url = SPOTIFY_AUTORIZZA + "?" + urlencode({
            "client_id": config.SPOTIFY_CLIENT_ID, "redirect_uri": ritorno, "response_type": "code",
            "scope": " ".join(voce["scope"]), "state": stato, "show_dialog": "true",
            "code_challenge": sfida, "code_challenge_method": "S256"})
    elif tipo == "microsoft":
        url = MICROSOFT_AUTORIZZA + "?" + urlencode({
            "client_id": config.MICROSOFT_CLIENT_ID, "redirect_uri": ritorno, "response_type": "code",
            "response_mode": "query", "scope": " ".join(voce["scope"]), "state": stato, "prompt": "select_account",
            "code_challenge": sfida, "code_challenge_method": "S256"})
    else:
        indirizzo = voce.get("url") or await asyncio.to_thread(controlla_url, url_mcp)
        try:
            meta = await mcp_client.scopri(indirizzo, controlla=None if voce.get("url") else controlla_url,
                                           registrazione=not voce.get("chiavi"))
            if voce.get("chiavi"):  # niente registrazione automatica: la chiave di Jack per questo servizio
                cid, segreto_cliente = chiavi_servizio(servizio)
                metodi = meta.get("metodi_auth") or []  # Zoom accetta la chiave solo nell'intestazione
                solo_basic = "client_secret_basic" in metodi and "client_secret_post" not in metodi
                cliente = {"client_id": cid, "client_secret": segreto_cliente,
                           "auth_method": "client_secret_basic" if solo_basic else "client_secret_post"}
            else:
                cliente = await mcp_client.registra(meta, ritorno)
        except mcp_client.SenzaAccesso:
            await _collega_pubblico(username, servizio, indirizzo)
            return ""
        except mcp_client.ErroreMCP as exc:
            raise ErroreConnettore(str(exc)) from exc
        parametri = {"client_id": cliente["client_id"], "redirect_uri": ritorno, "response_type": "code",
                     "state": stato, "code_challenge": sfida, "code_challenge_method": "S256",
                     "resource": meta["resource"]}
        if voce.get("senza_risorsa"):
            del parametri["resource"]
            meta = {**meta, "resource": ""}
        if meta.get("scope"):
            parametri["scope"] = meta["scope"]
        parametri.update(voce.get("parametri") or {})
        url = meta["authorization_endpoint"] + ("&" if "?" in meta["authorization_endpoint"] else "?") + urlencode(parametri)
        flusso["mcp"] = {"url": indirizzo, **meta, **cliente}
    _FLUSSI[stato] = flusso
    return url


async def _collega_pubblico(username: str, servizio: str, indirizzo: str) -> None:
    nuova = {"id": "c" + secrets.token_hex(5), "servizio": servizio, "account": "", "nome": "",
             "dal": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rotto": False,
             "url": indirizzo if servizio == PERSONALIZZATO else "", "segreto": _cifra({"access": "", "refresh": "",
                                                                                       "scade": 4e9, "mcp": {"url": indirizzo}})}
    try:
        info = await mcp_client.presentati(indirizzo, "", nuova["id"])
    except mcp_client.ErroreMCP as exc:
        raise ErroreConnettore(str(exc)) from exc
    nuova["strumenti"] = info["strumenti"][:60]
    nuova["titolo"] = info.get("nome") or urlparse(indirizzo).hostname
    for v in _salvati(username):
        if v["servizio"] == servizio and v.get("url", "") == nuova["url"]:
            return  # gia' collegato
    await asyncio.to_thread(_salva_collegamento, username, nuova)


# ------------------------------------------------------------------ ritorno dal servizio

async def _gettoni(flusso: dict, codice: str) -> dict:
    """Scambia il codice con i gettoni. Ritorna {"access", "refresh", "scade", ...}."""
    tipo = CATALOGO.get(flusso["servizio"], {"tipo": "mcp"})["tipo"]
    dati = {"grant_type": "authorization_code", "code": codice, "redirect_uri": flusso["ritorno"],
            "code_verifier": flusso["verifier"]}
    auth = None
    if tipo == "google":
        url = GOOGLE_TOKEN
        dati.update(client_id=config.GOOGLE_CLIENT_ID, client_secret=config.GOOGLE_CLIENT_SECRET)
    elif tipo == "spotify":
        url, auth = SPOTIFY_TOKEN, (config.SPOTIFY_CLIENT_ID, config.SPOTIFY_CLIENT_SECRET)
    elif tipo == "microsoft":
        url = MICROSOFT_TOKEN
        dati.update(client_id=config.MICROSOFT_CLIENT_ID, client_secret=config.MICROSOFT_CLIENT_SECRET,
                    scope=" ".join(CATALOGO[flusso["servizio"]]["scope"]))
    else:
        m = flusso["mcp"]
        url = m["token_endpoint"]
        dati.update(client_id=m["client_id"], **({"resource": m["resource"]} if m["resource"] else {}))
        auth = mcp_client.autenticazione_cliente(m, dati)
    try:
        r = await http().post(url, data=dati, auth=auth, headers={"Accept": "application/json"},
                              extensions={"massimo": mcp_client.MASSIMO_SCHEDA})
    except httpx.HTTPError as exc:
        raise ErroreConnettore("Il servizio non risponde: riprova tra poco.") from exc
    if r.status_code >= 400:
        raise ErroreConnettore("Il servizio non ha confermato il collegamento: riprova.")
    try:
        g = mcp_client.apri(r.content)
    except ValueError:
        raise ErroreConnettore("Il servizio ha risposto in modo strano: riprova.")
    if not isinstance(g, dict):
        raise ErroreConnettore("Il servizio ha risposto in modo strano: riprova.")
    if not mcp_client.breve(g.get("access_token"), mcp_client.MASSIMO_GETTONE):
        raise ErroreConnettore("Il servizio non ha dato l'accesso: riprova.")
    return {"access": g["access_token"], "refresh": mcp_client.breve(g.get("refresh_token"), mcp_client.MASSIMO_GETTONE),
            "scade": time.time() + _durata_gettone(g), "grezzo": g}


def _durata_gettone(g: dict) -> float:
    """Tra quanti secondi scade il gettone: un'ora se il servizio non lo dice, o lo dice in modo strano. Se non dice nemmeno come
    rinnovarlo (GitHub) vale finche' il servizio non lo rifiuta: dopo un'ora Jack diceva «scaduto» e andava ricollegato."""
    if not g.get("expires_in") and not g.get("refresh_token"):
        return 4e9
    try:
        return float(g.get("expires_in") or 3600)
    except (TypeError, ValueError):
        return 3600.0


def _permesso_dato(servizio: str, gettoni: dict) -> None:
    """Nella pagina di Google ogni permesso ha la sua casella: se restano tutte vuote l'accesso arriva lo stesso, ma non apre niente."""
    info, dati = CATALOGO.get(servizio, {}), (gettoni.get("grezzo") or {}).get("scope")
    if info.get("tipo") == "google" and isinstance(dati, str) and dati and not set(dati.split()) & set(info["scope"]):
        raise ErroreConnettore(f"Non hai dato a Jack il permesso per {info['nome']}: riprova e metti la spunta sulle caselle nella pagina di Google.")


async def _chi_sei(servizio: str, gettoni: dict) -> str:
    """L'account collegato, per distinguerlo dagli altri: email o nome."""
    tipo = CATALOGO.get(servizio, {"tipo": "mcp"})["tipo"]
    intestazioni = {"Authorization": f"Bearer {gettoni['access']}"}
    try:
        if tipo == "google":
            r = await http().get("https://openidconnect.googleapis.com/v1/userinfo", headers=intestazioni)
            return r.json().get("email", "") if r.status_code == 200 else ""
        if tipo == "spotify":
            r = await http().get("https://api.spotify.com/v1/me", headers=intestazioni)
            j = r.json() if r.status_code == 200 else {}
            return j.get("email") or j.get("display_name") or ""
        if tipo == "microsoft":
            r = await http().get("https://graph.microsoft.com/v1.0/me", headers=intestazioni)
            j = r.json() if r.status_code == 200 else {}
            return j.get("mail") or j.get("userPrincipalName") or ""
    except (httpx.HTTPError, ValueError):
        return ""
    g = gettoni.get("grezzo") or {}  # MCP: alcuni servizi dicono chi sei nella risposta coi gettoni
    for chiave in ("email", "workspace_name", "team_name", "account_name", "user_name", "name"):
        if isinstance(g.get(chiave), str) and g[chiave].strip():
            return g[chiave].strip()[:80]
    for chiave in ("user", "account", "team", "owner"):
        if isinstance(g.get(chiave), dict):
            for sotto in ("email", "name", "display_name"):
                if isinstance(g[chiave].get(sotto), str) and g[chiave][sotto].strip():
                    return g[chiave][sotto].strip()[:80]
    return ""


async def completa(sessione: str, stato: str, codice: str, errore: str) -> dict:
    """Il servizio ha rimandato qui la persona. sessione = l'utente di Jack in questo browser ("" se nessuno).
    Ritorna {"esito": "fatto"|"codice"|"errore", ...}."""
    _pulisci()
    flusso = _FLUSSI.pop(stato or "", None)
    if not flusso:
        return {"esito": "errore", "messaggio": "Il collegamento è scaduto o era già stato usato: riprova da Jack."}
    nome = CATALOGO.get(flusso["servizio"], {}).get("nome") or "Il servizio"
    if errore or not codice:
        return {"esito": "errore", "servizio": flusso["servizio"], "messaggio": "Collegamento annullato: non è cambiato niente."}
    if sessione and sessione != flusso["u"]:
        return {"esito": "errore", "messaggio": "Questo collegamento era stato avviato da un altro account di Jack: "
                                                 "non è stato fatto niente."}
    try:
        gettoni = await _gettoni(flusso, codice)
        _permesso_dato(flusso["servizio"], gettoni)
        account = await _chi_sei(flusso["servizio"], gettoni)
    except ErroreConnettore as exc:
        return {"esito": "errore", "servizio": flusso["servizio"], "messaggio": str(exc)}
    segreto = {"access": gettoni["access"], "refresh": gettoni["refresh"], "scade": gettoni["scade"]}
    nuova = {"id": "c" + secrets.token_hex(5), "servizio": flusso["servizio"], "account": account, "nome": "",
             "dal": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rotto": False,
             "sostituisci": flusso.get("sostituisci", "")}
    if "mcp" in flusso:
        m = flusso["mcp"]
        segreto["mcp"] = {k: m.get(k) for k in ("url", "token_endpoint", "client_id", "client_secret",
                                                 "auth_method", "resource") if m.get(k)}
        if CATALOGO.get(flusso["servizio"], {}).get("chiavi"):
            segreto["mcp"].pop("client_secret", None)  # la chiave di Jack resta solo nella configurazione
        nuova["url"] = m["url"] if flusso["servizio"] == PERSONALIZZATO else ""
        try:  # nome del servizio e strumenti che offre, per dirlo a Jack senza chiederli ogni volta
            info = await mcp_client.presentati(m["url"], gettoni["access"], nuova["id"])
            nuova["strumenti"] = info["strumenti"][:60]
            if flusso["servizio"] == PERSONALIZZATO:
                nuova["titolo"] = info.get("nome") or urlparse(m["url"]).hostname
        except mcp_client.ErroreMCP:
            nuova["strumenti"] = []
    nuova["segreto"] = _cifra(segreto)
    if sessione:
        try:
            salvato = await asyncio.to_thread(_salva_collegamento, flusso["u"], nuova)
        except ErroreConnettore as exc:  # troppi collegamenti: si dice, e non una pagina rotta
            return {"esito": "errore", "servizio": flusso["servizio"], "messaggio": str(exc)}
        except Exception as exc:  # noqa: BLE001 - il database non risponde
            print(f"[connettori] collegamento non salvato: {exc!r}", file=sys.stderr)
            return {"esito": "errore", "servizio": flusso["servizio"], "messaggio": "Non sono riuscito a salvare il collegamento: riprova tra poco."}
        return {"esito": "fatto", "servizio": flusso["servizio"], "nome": _nome_servizio(salvato),
                "account": salvato.get("account", "")}
    # Nessuna sessione in questo browser (l'app Android apre l'accesso in Chrome): si finisce dentro Jack.
    for vecchio in [k for k, v in _DA_CONFERMARE.items() if v["u"] == flusso["u"]][:-4]:   # cinque a testa: chi riprova usa l'ultimo
        del _DA_CONFERMARE[vecchio]
    while True:
        numero = f"{secrets.randbelow(10 ** 6):06d}"
        if numero not in _DA_CONFERMARE:
            break
    _DA_CONFERMARE[numero] = {"u": flusso["u"], "voce": nuova, "scade": time.time() + DURATA_CODICE, "tentativi": 0}
    return {"esito": "codice", "codice": numero, "servizio": flusso["servizio"], "nome": nome, "account": account,
            "negozio": flusso.get("negozio", False)}


_ESITI: dict[str, dict] = {}  # com'e' andato l'ultimo collegamento, da dire alla prossima apertura


def segna_esito(username: str, esito: dict) -> None:
    if username:
        _ESITI[username] = {**esito, "quando": time.time()}


def prendi_esito(username: str) -> dict | None:
    esito = _ESITI.pop(username, None)
    return esito if esito and time.time() - esito["quando"] < 600 else None


def in_attesa(username: str) -> bool:
    """C'e' un collegamento finito in un altro browser che aspetta il codice."""
    _pulisci()
    return any(v["u"] == username for v in _DA_CONFERMARE.values())


_TENTATIVI_UTENTE: dict[str, list[float]] = {}


async def conferma_codice(username: str, codice: str) -> dict:
    """Il codice mostrato alla fine del collegamento, scritto dentro Jack: vale solo per chi l'aveva avviato."""
    _pulisci()
    adesso = time.time()
    prove = [t for t in _TENTATIVI_UTENTE.get(username, []) if adesso - t < 600]
    if len(prove) >= 10:
        raise ErroreConnettore("Troppi codici sbagliati: aspetta qualche minuto.")
    codice = "".join(c for c in str(codice or "") if c.isdigit())
    attesa = _DA_CONFERMARE.get(codice)
    if not attesa or attesa["u"] != username:
        _TENTATIVI_UTENTE[username] = [*prove, adesso]
        if attesa:
            attesa["tentativi"] += 1
            if attesa["tentativi"] >= MAX_TENTATIVI_CODICE:
                _DA_CONFERMARE.pop(codice, None)
        raise ErroreConnettore("Codice sbagliato o scaduto.")
    _DA_CONFERMARE.pop(codice, None)
    salvato = await asyncio.to_thread(_salva_collegamento, username, attesa["voce"])
    return {"servizio": salvato["servizio"], "nome": _nome_servizio(salvato), "account": salvato.get("account", "")}


# ------------------------------------------------------------------ gettoni validi per gli strumenti

def segreto_di(voce: dict) -> dict:
    segreto = _decifra(voce.get("segreto", ""))
    if segreto is None:
        raise ErroreConnettore(f"{_nome_servizio(voce)} ({voce.get('account') or 'account'}) va ricollegato "
                               "in Impostazioni > Connettori.")
    return segreto


async def _segna_rotto(username: str, cid: str) -> None:
    def segna(elenco_: list) -> None:
        for v in elenco_:
            if v["id"] == cid:
                v["rotto"] = True

    await asyncio.to_thread(_modifica, username, segna)


async def gettone(username: str, voce: dict, forza: bool = False) -> str:
    """Un access token valido, rinnovato se sta per scadere (o se forza: il servizio l'ha rifiutato)."""
    segreto = segreto_di(voce)
    if not forza and segreto.get("scade", 0) > time.time() + 60:
        return segreto["access"]
    serratura = _serrature_rinnovo.setdefault(voce["id"], asyncio.Lock())
    async with serratura:
        # Un'altra richiesta potrebbe averlo appena rinnovato.
        attuale = next((v for v in _salvati(username) if v["id"] == voce["id"]), voce)
        segreto = segreto_di(attuale)
        if not forza and segreto.get("scade", 0) > time.time() + 60:
            return segreto["access"]
        if forza and segreto.get("access") != segreto_di(voce).get("access"):
            return segreto["access"]
        if not segreto.get("refresh"):
            if segreto.get("scade", 0) > time.time() and not forza:
                return segreto["access"]
            await _segna_rotto(username, voce["id"])
            raise ErroreConnettore(f"L'accesso a {_nome_servizio(voce)} ({voce.get('account') or 'account'}) è scaduto: "
                                   "va ricollegato in Impostazioni > Connettori.")
        tipo = CATALOGO.get(voce["servizio"], {"tipo": "mcp"})["tipo"]
        dati = {"grant_type": "refresh_token", "refresh_token": segreto["refresh"]}
        auth = None
        if tipo == "google":
            url = GOOGLE_TOKEN
            dati.update(client_id=config.GOOGLE_CLIENT_ID, client_secret=config.GOOGLE_CLIENT_SECRET)
        elif tipo == "spotify":
            url, auth = SPOTIFY_TOKEN, (config.SPOTIFY_CLIENT_ID, config.SPOTIFY_CLIENT_SECRET)
        elif tipo == "microsoft":
            url = MICROSOFT_TOKEN
            dati.update(client_id=config.MICROSOFT_CLIENT_ID, client_secret=config.MICROSOFT_CLIENT_SECRET,
                        scope=" ".join(CATALOGO[voce["servizio"]]["scope"]))
        else:
            m = segreto.get("mcp") or {}
            # Chi si era collegato quando il servizio registrava ancora Jack da solo (Canva, Dropbox...) tiene il suo cliente.
            if CATALOGO.get(voce["servizio"], {}).get("chiavi") and not m.get("client_secret") and m.get("auth_method") != "none":
                cid, segreto_cliente = chiavi_servizio(voce["servizio"])
                m = {**m, "client_id": cid, "client_secret": segreto_cliente,
                     "auth_method": m.get("auth_method") or "client_secret_post"}
            url = m.get("token_endpoint", "")
            dati.update(client_id=m.get("client_id", ""), **({"resource": m["resource"]} if m.get("resource") else {}))
            auth = mcp_client.autenticazione_cliente(m, dati)
        try:
            r = await http().post(url, data=dati, auth=auth, headers={"Accept": "application/json"},
                                  extensions={"massimo": mcp_client.MASSIMO_SCHEDA})
        except httpx.HTTPError as exc:
            raise ErroreConnettore(f"{_nome_servizio(voce)} non risponde: riprova tra poco.") from exc
        if r.status_code in (400, 401):
            await _segna_rotto(username, voce["id"])
            raise ErroreConnettore(f"{_nome_servizio(voce)} ({voce.get('account') or 'account'}) non dà più l'accesso "
                                   "(permesso tolto o password cambiata): va ricollegato in Impostazioni > Connettori.")
        if r.status_code >= 400:
            raise ErroreConnettore(f"{_nome_servizio(voce)} non risponde bene: riprova tra poco.")
        try:  # una risposta strana (pagina d'errore, niente gettone) non deve far cadere la richiesta
            g = mcp_client.apri(r.content)
        except ValueError:
            g = None
        if not isinstance(g, dict) or not mcp_client.breve(g.get("access_token"), mcp_client.MASSIMO_GETTONE):
            raise ErroreConnettore(f"{_nome_servizio(voce)} non risponde bene: riprova tra poco.")
        segreto.update(access=g["access_token"], scade=time.time() + _durata_gettone(g))
        if mcp_client.breve(g.get("refresh_token"), mcp_client.MASSIMO_GETTONE):
            segreto["refresh"] = g["refresh_token"]
        cifrato = _cifra(segreto)

        def salva(elenco_: list) -> None:
            for v in elenco_:
                if v["id"] == voce["id"]:
                    v["segreto"] = cifrato
                    v["rotto"] = False

        await asyncio.to_thread(_modifica, username, salva)
        voce["segreto"] = cifrato
        return segreto["access"]


def trova(username: str, gruppo: str = "", servizio: str = "", account: str = "") -> list[dict]:
    """I collegamenti adatti: per gruppo (posta, file...) o servizio, e se detto per account
    (email, nome dato dall'utente o id; basta un pezzo)."""
    voci = [v for v in collegati(username)
            if (not gruppo or gruppo in CATALOGO.get(v["servizio"], {}).get("gruppi", []))
            and (not servizio or v["servizio"] == servizio)]
    cerca = (account or "").strip().lower()
    if not cerca:
        return voci
    esatti = [v for v in voci if cerca in (v["id"].lower(), (v.get("account") or "").lower(), (v.get("nome") or "").lower())]
    if esatti:
        return esatti
    return [v for v in voci if cerca in " ".join([v.get("account") or "", v.get("nome") or "", _nome_servizio(v),
                                                  v.get("titolo") or ""]).lower()]


def etichetta(voce: dict) -> str:
    """«Gmail · mario@gmail.com (Lavoro)»: come Jack e l'utente riconoscono un account."""
    pezzi = [_nome_servizio(voce)]
    if voce.get("account"):
        pezzi.append(voce["account"])
    testo = " · ".join(pezzi)
    return testo + (f" ({voce['nome']})" if voce.get("nome") else "")


def per_jack(username: str) -> str:
    """Una riga per le istruzioni di Jack: quali app ha collegato l'utente."""
    voci = collegati(username)
    if not voci:
        return ""
    righe = []
    for v in voci:
        riga = f"- {etichetta(v)} [account: {v.get('nome') or v.get('account') or v['id']}]"
        if v.get("rotto"):
            riga += " - DA RICOLLEGARE (diglielo se serve)"
        elif CATALOGO.get(v["servizio"], {"tipo": "mcp"})["tipo"] == "mcp":
            nomi = ", ".join((v.get("strumenti") or [])[:25])
            riga += f" - connettore «{v['id']}»" + (f", strumenti: {nomi}" if nomi else "")
        righe.append(riga)
    return ("\n\nAPP COLLEGATE DALL'UTENTE (Impostazioni > Connettori): puoi usarle con gli strumenti posta_*, file_*, "
            "calendario_*, attivita_*, contatti_cerca, youtube, note_*, musica, connettore_*. Con piu' account dello "
            "stesso tipo, se l'utente non dice quale e conta (mandare, creare), chiediglielo; per cercare e leggere "
            "guarda in tutti. Se deve scrivere a qualcuno di cui non sai l'indirizzo, cercalo prima nei contatti. "
            "Per voli e hotel usa i connettori di viaggio se ci sono. Non inventare mai contenuti di mail, file, "
            "eventi o cose da fare: leggili con gli strumenti.\n" + "\n".join(righe))
