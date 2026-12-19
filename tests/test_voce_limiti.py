"""Voce: un limite per persona su frasi dette (/api/voce/parla, /api/interprete/parla) e ascoltate
(/api/voce/trascrivi). Largo per parlare normalmente, ma chi chiede a raffica riceve un 429 gentile
e gli altri non ne risentono. Niente servizi veri: voce e trascrizione sono finte."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import interprete, main, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

chiamate = {"parla": 0, "trascrivi": 0}
async def finta_parla(testo, voce="", velocita="normale"):
    chiamate["parla"] += 1
    return b"ID3finto"
async def finta_trascrivi(dati, nome="voce.webm", lingua="auto"):
    chiamate["trascrivi"] += 1
    return "ciao Jack"
async def finta_interprete(testo, lingua):
    chiamate["parla"] += 1
    return b"ID3finto"
main.voce.parla = finta_parla
main.voce.trascrivi = finta_trascrivi
interprete.parla = finta_interprete
main._VOCE_USO.clear()

def entra(nome, email, password):
    users.registra(nome, email, password, confermata=True)
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": email, "password": password})
    return c

lia = entra("lia.voce", "lia.voce@example.com", "password-lia-1")
teo = entra("teo.voce", "teo.voce@example.com", "password-teo-1")

anon = TestClient(main.app, follow_redirects=False)
chk("senza accesso niente voce", anon.post("/api/voce/parla", json={"testo": "ciao"}).status_code == 401)

MAX = main.VOCE_MAX_AL_MINUTO
chk("il limite basta per una conversazione normale", MAX >= 30, MAX)
r = lia.post("/api/voce/parla", json={"testo": "Ciao, come stai?", "voce": "it-IT-ElsaNeural"})
chk("una frase si dice", r.status_code == 200 and r.content == b"ID3finto", (r.status_code, r.text[:200]))
for _ in range(MAX - 2):
    lia.post("/api/voce/parla", json={"testo": "Ancora una frase.", "voce": "it-IT-ElsaNeural"})
r = lia.post("/api/interprete/parla", json={"testo": "Hello", "lingua": "en"})
chk("fino al limite tutto bene (anche l'interprete conta)", r.status_code == 200, (r.status_code, r.text[:200]))
prima = chiamate["parla"]
r = lia.post("/api/voce/parla", json={"testo": "Una di troppo.", "voce": "it-IT-ElsaNeural"})
chk("oltre il limite: 429", r.status_code == 429, r.status_code)
chk("con un messaggio semplice in italiano", "aspetta" in (r.json().get("error") or "").lower(), r.text)
chk("e il servizio vero non viene chiamato", chiamate["parla"] == prima)
chk("anche l'interprete si ferma", lia.post("/api/interprete/parla", json={"testo": "Hi", "lingua": "en"}).status_code == 429)

r = lia.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 200, "audio/webm")}, data={"lingua": "auto"})
chk("l'ascolto ha il suo conto, separato", r.status_code == 200 and r.json().get("testo") == "ciao Jack", (r.status_code, r.text[:200]))
for _ in range(MAX - 1):
    lia.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 200, "audio/webm")}, data={"lingua": "auto"})
prima = chiamate["trascrivi"]
r = lia.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 200, "audio/webm")}, data={"lingua": "auto"})
chk("troppi ascolti in un minuto: 429", r.status_code == 429 and chiamate["trascrivi"] == prima, r.status_code)

r = teo.post("/api/voce/parla", json={"testo": "Io invece parlo.", "voce": "it-IT-ElsaNeural"})
chk("un'altra persona non ne risente", r.status_code == 200, r.status_code)

# Passato il minuto si riparte.
for chiave in list(main._VOCE_USO):
    main._VOCE_USO[chiave] = [t - 61 for t in main._VOCE_USO[chiave]]
chk("dopo un minuto si riparla", lia.post("/api/voce/parla", json={"testo": "Eccomi.", "voce": "it-IT-ElsaNeural"}).status_code == 200)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
