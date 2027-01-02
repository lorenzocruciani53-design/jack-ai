from __future__ import annotations

import os
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()

# Il «Jack di prova» (docs/jack_di_prova.md): un secondo Jack con un database suo, dove provare le modifiche prima di
# pubblicarle, senza toccare dati, soldi o persone vere. Si accende con JACK_AMBIENTE=prova; le regole sono in
# app/ambiente_prova.py. Se qualcosa punta al Jack vero (database, Stripe dei soldi veri, archivio) non parte proprio.
from . import ambiente_prova  # noqa: E402

PROVA = ambiente_prova.attivo()
if ambiente_prova.problemi_avvio():
    raise RuntimeError("Jack di prova, non parto: " + " ".join(ambiente_prova.problemi_avvio()))
# Sul Jack di prova le email partono solo verso questo indirizzo (le altre finiscono nei log, con i link) e le notifiche
# solo all'account con questa email.
EMAIL_PROVA = os.environ.get("EMAIL_PROVA", "").strip()

SECRET_KEY = os.environ.get("SECRET_KEY", "")

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
# Facoltativa: la ricerca web ufficiale di Brave (2000 ricerche gratis al mese), usata solo quando i motori gratuiti
# senza chiave non rispondono (bloccano spesso gli indirizzi dei server).
BRAVE_API_KEY = os.environ.get("BRAVE_API_KEY", "")
# Facoltativa e A PAGAMENTO: il «cervello forte» (Claude) per domande difficili, lavori in sottofondo e
# lavori lunghi (vedi provider_claude.py). Senza, Jack usa solo i modelli gratuiti. Tetto: CLAUDE_TETTO_MESE.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
# Altri servizi AI gratuiti (senza carta di credito), usati come riserva quando OpenRouter
# esaurisce il limite giornaliero gratuito, e per il secondo parere (vedi ai_router.py).
# Tutti e 3 opzionali: quelli non impostati vengono semplicemente saltati.
# console.mistral.ai, piano gratuito «Experiment» (21/12/2026): circa 1 richiesta al secondo, la quota piu' larga tra le
# riserve. In cambio Mistral puo' usare le richieste per addestrarsi: le chat con dati riservati non ci vanno.
MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
NVIDIA_NIM_API_KEY = os.environ.get("NVIDIA_NIM_API_KEY", "")  # build.nvidia.com, gratis
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")  # aistudio.google.com, gratis
# La chiave Google ha la fatturazione accesa? Le condizioni dell'API Gemini (versione del 25/9/2025) permettono alle
# app con utenti nell'UE, in Svizzera e nel Regno Unito solo i servizi a pagamento. Senza questa conferma Google non
# fa da riserva per le risposte; voci e suoni lo usano ancora, ma il controllo all'avvio lo segnala.
GOOGLE_A_PAGAMENTO = os.environ.get("GOOGLE_A_PAGAMENTO", "").strip().lower() in ("1", "si", "sì", "true", "yes")
CLOUDFLARE_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")  # dashboard.cloudflare.com, gratis
CLOUDFLARE_API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
# Su Render l'indirizzo pubblico arriva da solo in RENDER_EXTERNAL_URL; SITE_URL (il dominio proprio) vince sempre.
# L'indirizzo d'esempio jack-ai.local (da .env.example) non vale: romperebbe Stripe, i link delle email e gli accessi.
_SITO_SCRITTO = "" if "jack-ai.local" in os.environ.get("SITE_URL", "") else os.environ.get("SITE_URL", "").strip().rstrip("/")
SITE_URL = _SITO_SCRITTO or os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/") or "https://jack-ai.local"
# L'indirizzo pulito che sta nei profili social (31/12): un sito gratuito di Render, dal ramo «vetrina», che mostra le sole pagine pubbliche
# di questo server e il loro /static/. Con un dominio proprio (SITE_URL) non serve piu' e si spegne da solo.
VETRINA = os.environ.get("VETRINA", "https://jackspace.onrender.com" if SITE_URL == "https://jack-ai-eu.onrender.com" else "").strip().rstrip("/")
# Il sito che sta nei profili social (dal 31/12): una copia ferma delle pagine pubbliche su Firebase Hosting, gratis e senza il nome del
# fornitore nell'indirizzo. Si rifa' con scripts/sito/copia_social.py dopo ogni modifica alle pagine del sito.
SITO_SOCIAL = os.environ.get("SITO_SOCIAL", "https://jackspace-app.web.app" if SITE_URL == "https://jack-ai-eu.onrender.com" else "").strip().rstrip("/")
SITE_NAME = os.environ.get("SITE_NAME", "Jack")
# Le app pubblicate dagli utenti (/app/<id>) su un dominio a parte (es. https://jackapp.it): se una di loro venisse
# segnalata come truffa, Google bloccherebbe quel dominio e non quello di Jack. Vuoto = stesso indirizzo di Jack.
INDIRIZZO_APP = os.environ.get("INDIRIZZO_APP_PUBBLICATE", "").strip().rstrip("/") or SITE_URL
HOST_APP = (urlparse(INDIRIZZO_APP).hostname or "") if INDIRIZZO_APP != SITE_URL else ""

# Email a cui scrivono gli utenti dalla sezione Assistenza (vuota = la sezione lo dice).
SUPPORTO_EMAIL = os.environ.get("SUPPORTO_EMAIL", "")
# Dove arrivano idee e problemi mandati da Impostazioni › Assistenza › «Scrivici» (vuota = SUPPORTO_EMAIL).
SEGNALAZIONI_EMAIL = os.environ.get("SEGNALAZIONI_EMAIL", "") or SUPPORTO_EMAIL
# Chi gestisce Jack: nome e cognome mostrati in informativa privacy e termini (/privacy, /termini).
TITOLARE_NOME = os.environ.get("TITOLARE_NOME", "")
# L'informativa privacy deve dire chi tratta i dati, con nome e cognome (art. 13 GDPR), e le note legali chi offre il servizio (art. 7 D.Lgs. 70/2003). Solo sul Jack vero, anche quando avra' un dominio suo.
_IL_JACK_VERO = "https://jack-ai-eu.onrender.com" in (SITE_URL, os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/"))
TITOLARE_PRIVACY = TITOLARE_NOME or ("Lorenzo Cruciani" if _IL_JACK_VERO else "")
# Chi vende gli abbonamenti (Codice del consumo art. 49 e D.Lgs. 70/2003 art. 7): indirizzo, partita IVA e,
# se ci sono, PEC e numero REA. Mostrati in /vendita. Senza indirizzo e partita IVA i pagamenti veri (chiave
# sk_live_) restano spenti: vendere senza dire chi vende non e' permesso.
TITOLARE_INDIRIZZO = os.environ.get("TITOLARE_INDIRIZZO", "")
TITOLARE_PIVA = os.environ.get("TITOLARE_PIVA", "")
TITOLARE_PEC = os.environ.get("TITOLARE_PEC", "")
TITOLARE_REA = os.environ.get("TITOLARE_REA", "")

# Archivio dei file su Cloudflare R2 (app/archivio.py): allegati grandi (video fino a 2 GB, documenti fino a
# 500 MB) e media creati da Jack. Dashboard Cloudflare -> R2 -> «Gestisci token API» -> token con permesso
# «Admin Read & Write»: copia Access Key ID e Secret Access Key. L'account e' CLOUDFLARE_ACCOUNT_ID (o
# R2_ACCOUNT_ID); il bucket lo crea Jack da solo, con CORS e la pulizia dei video del piano Gratis.
# Senza queste chiavi i file passano dal server come prima (massimo 20 MB) e finiscono nel database.
R2_ACCESS_KEY_ID = os.environ.get("R2_ACCESS_KEY_ID", "")
R2_SECRET_ACCESS_KEY = os.environ.get("R2_SECRET_ACCESS_KEY", "")
R2_ACCOUNT_ID = os.environ.get("R2_ACCOUNT_ID", "") or CLOUDFLARE_ACCOUNT_ID
# Il Jack di prova ha un archivio suo: la copia notturna del database butta le copie vecchie dell'archivio in cui scrive.
R2_BUCKET = os.environ.get("R2_BUCKET", "").strip() or (ambiente_prova.BUCKET_PROVA if PROVA else ambiente_prova.BUCKET_VERO)
# Facoltativo: per un bucket nella giurisdizione UE l'indirizzo e' <account>.eu.r2.cloudflarestorage.com.
R2_ENDPOINT = os.environ.get("R2_ENDPOINT", "")

# Accesso con Google (console.cloud.google.com -> Credenziali -> ID client OAuth, "Applicazione web").
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
# Connettori (Impostazioni > Connettori, vedi docs/connettori.md). Gmail, Drive e Calendar usano le chiavi
# di Google qui sopra; Spotify (developer.spotify.com) e Microsoft per Outlook e OneDrive (portal.azure.com,
# «Registrazioni app») hanno le loro. Senza chiavi quei connettori restano «non ancora attivi».
SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID", "")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET", "")
MICROSOFT_CLIENT_ID = os.environ.get("MICROSOFT_CLIENT_ID", "")
MICROSOFT_CLIENT_SECRET = os.environ.get("MICROSOFT_CLIENT_SECRET", "")
# Connettori che non accettano registrazioni automatiche: la chiave di Jack per ognuno (docs/connettori.md).
SLACK_CLIENT_ID = os.environ.get("SLACK_CLIENT_ID", "")
SLACK_CLIENT_SECRET = os.environ.get("SLACK_CLIENT_SECRET", "")
GITHUB_CLIENT_ID = os.environ.get("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.environ.get("GITHUB_CLIENT_SECRET", "")
ASANA_CLIENT_ID = os.environ.get("ASANA_CLIENT_ID", "")
ASANA_CLIENT_SECRET = os.environ.get("ASANA_CLIENT_SECRET", "")
BOX_CLIENT_ID = os.environ.get("BOX_CLIENT_ID", "")
BOX_CLIENT_SECRET = os.environ.get("BOX_CLIENT_SECRET", "")
HUBSPOT_CLIENT_ID = os.environ.get("HUBSPOT_CLIENT_ID", "")
HUBSPOT_CLIENT_SECRET = os.environ.get("HUBSPOT_CLIENT_SECRET", "")
CANVA_CLIENT_ID = os.environ.get("CANVA_CLIENT_ID", "")
CANVA_CLIENT_SECRET = os.environ.get("CANVA_CLIENT_SECRET", "")
DROPBOX_CLIENT_ID = os.environ.get("DROPBOX_CLIENT_ID", "")
DROPBOX_CLIENT_SECRET = os.environ.get("DROPBOX_CLIENT_SECRET", "")
FIGMA_CLIENT_ID = os.environ.get("FIGMA_CLIENT_ID", "")
FIGMA_CLIENT_SECRET = os.environ.get("FIGMA_CLIENT_SECRET", "")
GAMMA_CLIENT_ID = os.environ.get("GAMMA_CLIENT_ID", "")
GAMMA_CLIENT_SECRET = os.environ.get("GAMMA_CLIENT_SECRET", "")
INTERCOM_CLIENT_ID = os.environ.get("INTERCOM_CLIENT_ID", "")
INTERCOM_CLIENT_SECRET = os.environ.get("INTERCOM_CLIENT_SECRET", "")
META_CLIENT_ID = os.environ.get("META_CLIENT_ID", "")
META_CLIENT_SECRET = os.environ.get("META_CLIENT_SECRET", "")
X_CLIENT_ID = os.environ.get("X_CLIENT_ID", "")
X_CLIENT_SECRET = os.environ.get("X_CLIENT_SECRET", "")
DISCORD_CLIENT_ID = os.environ.get("DISCORD_CLIENT_ID", "")
DISCORD_CLIENT_SECRET = os.environ.get("DISCORD_CLIENT_SECRET", "")
ZOOM_CLIENT_ID = os.environ.get("ZOOM_CLIENT_ID", "")
ZOOM_CLIENT_SECRET = os.environ.get("ZOOM_CLIENT_SECRET", "")
DOCUSIGN_CLIENT_ID = os.environ.get("DOCUSIGN_CLIENT_ID", "")
DOCUSIGN_CLIENT_SECRET = os.environ.get("DOCUSIGN_CLIENT_SECRET", "")
# Skill di Alexa (docs/alexa.md): l'id della skill (controlla che le richieste vengano da lei) e la coppia
# client id / segreto che si scrive nel collegamento account della skill. Il client id ha un valore fisso.
ALEXA_SKILL_ID = os.environ.get("ALEXA_SKILL_ID", "")
ALEXA_CLIENT_ID = os.environ.get("ALEXA_CLIENT_ID", "jack-alexa")
ALEXA_CLIENT_SECRET = os.environ.get("ALEXA_CLIENT_SECRET", "")
# Finché Amazon non approva la skill la trova solo chi è invitato alla prova: agli altri Jack dice «Presto». «1» dopo l'approvazione.
ALEXA_PUBBLICA = os.environ.get("ALEXA_PUBBLICA", "").strip().lower() in ("1", "si", "sì", "true", "on")
# Accesso con Apple (developer.apple.com, serve l'Apple Developer Program): Services ID,
# Team ID, Key ID e il testo della chiave .p8 (gli a capo si possono scrivere come \n).
APPLE_CLIENT_ID = os.environ.get("APPLE_CLIENT_ID", "")
APPLE_TEAM_ID = os.environ.get("APPLE_TEAM_ID", "")
APPLE_KEY_ID = os.environ.get("APPLE_KEY_ID", "")
APPLE_PRIVATE_KEY = os.environ.get("APPLE_PRIVATE_KEY", "").replace("\\n", "\n")

# Uso sul proprio PC senza Supabase: salva account, chat e memoria in file locali
# (cartella dati_locali/) invece di perderli a ogni chiusura. Lo imposta lo script
# scripts/configura.py. Ignorato se Supabase è configurato.
DATI_LOCALI = os.environ.get("DATI_LOCALI", "").strip().lower() in ("1", "true", "si", "sì", "yes")
DATI_LOCALI_DIR = os.environ.get("DATI_LOCALI_DIR", "dati_locali")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
# Quanti GB al mese possono uscire da Jack, contando anche il database e le AI. Con un altro piano di Render si scrive li' il numero nuovo.
TRAFFICO_MESE_GB = max(1.0, float(os.environ.get("TRAFFICO_MESE_GB", "").replace(",", ".") or 5))
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
# Jack aperto a chiunque (Render, o un mini PC usato come server): c'e' il database vero e non e' il Jack personale.
# Qui le scorciatoie del PC personale (account confermati senza email, ...) non valgono mai.
if os.environ.get("RENDER_EXTERNAL_URL") and os.environ.get("JACK_PERSONALE") == "1":
    # Sul server JACK_PERSONALE renderebbe tutti amministratori e farebbe girare i comandi del PC sul server.
    print("[avvio] JACK_PERSONALE ignorata: vale solo sul proprio PC, mai su Render", flush=True)
    os.environ.pop("JACK_PERSONALE", None)
SERVER_PUBBLICO = (bool(SUPABASE_URL or os.environ.get("RENDER_EXTERNAL_URL"))
                   and os.environ.get("JACK_PERSONALE") != "1")
if SERVER_PUBBLICO and not SECRET_KEY:
    # Senza SECRET_KEY alcune firme userebbero chiavi scritte nel codice (pubblico su GitHub): meglio non partire.
    raise RuntimeError("SECRET_KEY non impostata: su Render aggiungila in Environment (una stringa casuale lunga).")
if not SERVER_PUBBLICO and (SUPABASE_URL or os.environ.get("R2_SECRET_ACCESS_KEY") or os.environ.get("CLOUDFLARE_API_TOKEN")):
    # Le protezioni contro gli indirizzi interni (SSRF) sui link letti e sui connettori si accendono solo quando
    # SERVER_PUBBLICO e' vero. Se una macchina gira in modalita' personale (JACK_PERSONALE) ma ha le chiavi del cloud
    # (database, R2) sono spente: e' un rischio, quindi lo si grida all'avvio invece di lasciarlo passare in silenzio.
    print("[avvio] ATTENZIONE: modalita' personale con chiavi del cloud presenti. Le difese contro gli indirizzi "
          "interni (SSRF) sono attive solo sul server pubblico: qui sono spente.", flush=True)

RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.environ.get("RESEND_FROM_EMAIL", "Jack <onboarding@resend.dev>")

DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
HISTORY_LIMIT = int(os.environ.get("HISTORY_LIMIT", "30"))

# Generazione immagini: Pollinations è gratuito e non richiede chiave.
# Si può puntare a un altro servizio compatibile cambiando la base URL.
POLLINATIONS_IMAGE_URL = os.environ.get("POLLINATIONS_IMAGE_URL", "https://image.pollinations.ai/prompt/")
# Con una chiave gratuita (enter.pollinations.ai) si usa l'API completa: immagini più
# grandi, modelli migliori, nessun logo e nessun limite "una ogni 45 secondi".
# Senza chiave Jack usa comunque il servizio anonimo (immagini 768px con piccolo logo).
POLLINATIONS_API_KEY = os.environ.get("POLLINATIONS_API_KEY", "")
POLLINATIONS_GEN_URL = os.environ.get("POLLINATIONS_GEN_URL", "https://gen.pollinations.ai/image/")
# Le foto top, A PAGAMENTO (foto_top.py): ognuna accende la sua parte, e senza nessuna delle due le foto restano gratuite.
BFL_API_KEY = os.environ.get("BFL_API_KEY", "")        # dashboard.bfl.ai: FLUX 3.1, le foto di tutti i giorni
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")  # platform.openai.com: GPT Image, il massimo e le modifiche alle foto
# Modello per le immagini con chiave; vuoto = predefinito del servizio.
POLLINATIONS_MODEL = os.environ.get("POLLINATIONS_MODEL", "")
# Video animato da immagini: quante inquadrature usare. 1 (predefinito) = una sola
# immagine animata con movimento di camera: il soggetto resta identico. Con più
# inquadrature l'AI genera ogni volta un soggetto diverso (es. un'altra auto) e il
# montaggio sembra "trasformarsi": usare solo se la scena è astratta/paesaggistica.
VIDEO_NUM_FRAME = int(os.environ.get("VIDEO_NUM_FRAME", "1"))
# Video VERO (movimento reale) con un modello generativo: solo con POLLINATIONS_API_KEY
# e credito a pagamento sul proprio account Pollinations (nessun modello video è
# gratuito). Esempio di modello economico: "alibaba/wan-2.2-fast". Vuoto = disattivato.
POLLINATIONS_VIDEO_MODEL = os.environ.get("POLLINATIONS_VIDEO_MODEL", "")
POLLINATIONS_VIDEO_URL = os.environ.get("POLLINATIONS_VIDEO_URL", "https://gen.pollinations.ai/video/")
VIDEO_DURATA_SECONDI = int(os.environ.get("VIDEO_DURATA_SECONDI", "5"))

# Notifiche push per i promemoria (standard Web Push/VAPID): una chiave autofirmata,
# non legata a nessun account esterno. Quella pubblica si ricava da questa (app/push.py).
# Senza, i promemoria si salvano comunque ma non arriva nessuna notifica.
VAPID_PRIVATE_KEY_PEM = os.environ.get("VAPID_PRIVATE_KEY_PEM", "")
# Notifiche all'app Android anche ad app chiusa, e «Jack ti chiama» come una chiamata vera (app/notifiche_app.py):
# il JSON dell'account di servizio del progetto Firebase di Jack, incollato intero.
FIREBASE_SERVICE_ACCOUNT = os.environ.get("FIREBASE_SERVICE_ACCOUNT", "")
VAPID_CONTACT_EMAIL = os.environ.get("VAPID_CONTACT_EMAIL", "")
