"""Informativa privacy e termini: pagine pubbliche complete e consenso obbligatorio alla registrazione."""
import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="")  # Niente database vero nelle prove
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import config, main, preferenze, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

c = TestClient(main.app)
config.TITOLARE_NOME, config.SUPPORTO_EMAIL = "Mario Rossi", "aiuto@example.com"
os.environ.update(TITOLARE_NOME="Mario Rossi", SUPPORTO_EMAIL="aiuto@example.com")  # le pagine leggono da qui
for pagina, parola in (("privacy", "Garante"), ("termini", "Codice del Consumo")):
    r = c.get(f"/{pagina}")
    chk(f"/{pagina} pubblica", r.status_code == 200 and parola in r.text)
    chk(f"/{pagina} senza segnaposto", "{{" not in r.text and "Mario Rossi" in r.text and "aiuto@example.com" in r.text)
config.SUPPORTO_EMAIL = ""
r = c.get("/privacy")
chk("senza email niente link vuoto", "mailto:" not in r.text and "Assistenza" in r.text)
chk("link nella pagina d'accesso", 'href="/privacy"' in c.get("/").text and 'name="accetto"' in c.get("/").text)
r = c.post("/registrati", data={"email": "nuovo@example.com", "password": "password-123"}, follow_redirects=False)
chk("senza consenso non si registra", r.status_code == 400 and users.trova_da_email("nuovo@example.com") is None)
r = c.post("/registrati", data={"email": "nuovo@example.com", "password": "password-123", "accetto": "1"}, follow_redirects=False)
u = users.trova_da_email("nuovo@example.com")
chk("con consenso si registra", r.status_code == 303 and u is not None, r.status_code)
chk("consenso registrato con la versione", (preferenze.interni(u["username"]).get("_termini_accettati") or {}).get("versione") == main.VERSIONE_LEGALE)
sys.exit(0 if ok else 1)
