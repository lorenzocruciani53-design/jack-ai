from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.environ.get("SECRET_KEY", "")

ADMIN1_USERNAME = os.environ.get("ADMIN1_USERNAME", "")
ADMIN1_PASSWORD_HASH = os.environ.get("ADMIN1_PASSWORD_HASH", "")
ADMIN2_USERNAME = os.environ.get("ADMIN2_USERNAME", "")
ADMIN2_PASSWORD_HASH = os.environ.get("ADMIN2_PASSWORD_HASH", "")


def _hash_da_password(password: str) -> str:
    import bcrypt

    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


# Comodo per pubblicare Jack senza poter generare un hash (per esempio dal telefono):
# ADMINn_PASSWORD e' una password PROVVISORIA in chiaro, che Jack trasforma in hash da solo.
# Al primo accesso viene comunque chiesto di sceglierne una nuova. Se c'e' gia' l'hash vince quello.
if not ADMIN1_PASSWORD_HASH and os.environ.get("ADMIN1_PASSWORD"):
    ADMIN1_PASSWORD_HASH = _hash_da_password(os.environ["ADMIN1_PASSWORD"])
if not ADMIN2_PASSWORD_HASH and os.environ.get("ADMIN2_PASSWORD"):
    ADMIN2_PASSWORD_HASH = _hash_da_password(os.environ["ADMIN2_PASSWORD"])


def e_proprietario(username: str) -> bool:
    """Vero solo per il primo account sviluppatore (ADMIN1, il proprietario del progetto).
    Usato per limitare le capacita' piu' delicate (es. Jack che modifica il proprio
    codice) al solo proprietario: un secondo account sviluppatore (ADMIN2) resta
    sviluppatore a tutti gli effetti ma NON puo' attivarle, nemmeno sapendo come fare."""
    return bool(ADMIN1_USERNAME) and username == ADMIN1_USERNAME

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
# Facoltativa e A PAGAMENTO: il «cervello forte» (Claude) per domande difficili, lavori in sottofondo e
# Jack Code (vedi provider_claude.py). Senza, Jack usa solo i modelli gratuiti. Tetto: CLAUDE_TETTO_MESE.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
# Altri servizi AI gratuiti (senza carta di credito), usati come riserva quando OpenRouter
# esaurisce il limite giornaliero gratuito, e per il "consiglio di modelli" (vedi ai_router.py).
# Tutti e 3 opzionali: quelli non impostati vengono semplicemente saltati.
NVIDIA_NIM_API_KEY = os.environ.get("NVIDIA_NIM_API_KEY", "")  # build.nvidia.com, gratis
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")  # aistudio.google.com, gratis
CLOUDFLARE_ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")  # dashboard.cloudflare.com, gratis
CLOUDFLARE_API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
# Su Render l'indirizzo pubblico arriva da solo in RENDER_EXTERNAL_URL.
SITE_URL = os.environ.get("SITE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "https://jack-ai.local"
SITE_NAME = os.environ.get("SITE_NAME", "Jack")

# Uso sul proprio PC senza Supabase: salva account, chat e memoria in file locali
# (cartella dati_locali/) invece di perderli a ogni chiusura. Lo imposta lo script
# scripts/configura.py. Ignorato se Supabase è configurato.
DATI_LOCALI = os.environ.get("DATI_LOCALI", "").strip().lower() in ("1", "true", "si", "sì", "yes")
DATI_LOCALI_DIR = os.environ.get("DATI_LOCALI_DIR", "dati_locali")
# Jack online (quello del telefono): l'app sul PC ci collega il computer da sola quando entri.
# Quando il server sara' il mini PC di casa basta cambiare questo indirizzo.
SERVER_ONLINE = (os.environ.get("JACK_SERVER_ONLINE") or "https://jack-ai-koka.onrender.com").rstrip("/")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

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

# Notifiche push per i promemoria (standard Web Push/VAPID): coppia di chiavi
# autofirmata generata da Jack stesso, non legata a nessun account esterno. Senza
# queste due, i promemoria si salvano comunque ma non arriva nessuna notifica.
VAPID_PRIVATE_KEY_PEM = os.environ.get("VAPID_PRIVATE_KEY_PEM", "").replace("\\n", "\n")
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
VAPID_CONTACT_EMAIL = os.environ.get("VAPID_CONTACT_EMAIL", "")
