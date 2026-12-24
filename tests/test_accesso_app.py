"""Accesso con Google dall'app Android (finisce in Chrome e torna nell'app con un codice che vale solo con il segreto
dell'app) e «Collega Apple» dalle Impostazioni (Apple torna con un POST da un altro sito, senza il cookie
dell'accesso). Niente servizi veri."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="x", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="")
import base64, hashlib, pathlib, sys, warnings
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from app import accesso_esterno, config, rotte_accesso, users

from app import main
ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


def stato_da(r):
    return parse_qs(urlparse(r.headers["location"]).query)["state"][0]


config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-prova", "segreto"
identita = {"sub": "g-app-1", "email": "app.persona@gmail.com"}


async def finta_identita(request, fornitore, codice):
    return identita["sub"], identita["email"]
accesso_esterno.identita = finta_identita

segreto = "s" * 43
impronta = base64.urlsafe_b64encode(hashlib.sha256(segreto.encode()).digest()).decode().rstrip("=")
app = TestClient(main.app, follow_redirects=False, base_url="https://testserver")      # la WebView dell'app
chrome = TestClient(main.app, follow_redirects=False, base_url="https://testserver")   # Chrome sul telefono

stato = stato_da(app.get("/auth/google", params={"app": impronta}))
r = chrome.get("/auth/google/callback", params={"code": "x", "state": stato})  # in Chrome: niente cookie dello stato
ver(r.status_code == 200 and "intent://entra?entra=" in r.text and "jack_session" not in r.headers.get("set-cookie", ""),
    "in Chrome: pagina «Apri Jack», nessun accesso in Chrome", (r.status_code, r.headers.get("location")))
codice = r.text.split("entra=", 1)[1].split("#", 1)[0]
ver(app.get("/auth/app-entra", params={"c": codice, "v": "sbagliato" * 5}).headers["location"] == "/?errore=non-riuscito",
    "il codice senza il segreto dell'app non vale (e si consuma)")
stato = stato_da(app.get("/auth/google", params={"app": impronta}))
codice = chrome.get("/auth/google/callback", params={"code": "x", "state": stato}).text.split("entra=", 1)[1].split("#", 1)[0]
r = app.get("/auth/app-entra", params={"c": codice, "v": segreto})
ver(r.headers["location"] == "/chat" and "jack_session" in r.headers.get("set-cookie", ""), "nell'app: si entra", r.headers)
ver(app.get("/auth/app-entra", params={"c": codice, "v": segreto}).headers["location"] == "/?errore=non-riuscito", "una volta sola")
ver("app=" not in stato_da(app.get("/auth/google", params={"app": "corto"})) and
    accesso_esterno.app_dello_stato(stato_da(app.get("/auth/google", params={"app": "corto"}))) == "",
    "impronta strana: accesso normale")
web = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
r = web.get("/auth/google/callback", params={"code": "x", "state": stato_da(web.get("/auth/google"))})
ver(r.headers["location"] == "/chat", "dal sito: come prima")
ver(chrome.get("/auth/google/callback", params={"code": "x", "state": stato_da(web.get("/auth/google"))}).headers["location"]
    == "/?errore=non-riuscito", "dal sito senza il cookie dello stato: rifiutato come prima")

# --- Collega Apple dalle Impostazioni
k = ec.generate_private_key(ec.SECP256R1())
config.APPLE_PRIVATE_KEY = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
config.APPLE_CLIENT_ID, config.APPLE_TEAM_ID, config.APPLE_KEY_ID = "it.jack.web", "TEAM1", "KEY1"
users.registra("lina", "lina@esempio.it", "password-123", confermata=True)
lina = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
lina.post("/login", data={"username": "lina@esempio.it", "password": "password-123"})
def collega_apple():
    return lina.get(lina.post("/api/collega-accesso", json={"fornitore": "apple", "password": "password-123"}).json()["vai"])


r = collega_apple()
stato = stato_da(r)
# Il POST di Apple arriva da un altro sito: il cookie dello stato (SameSite=None) si', quello dell'accesso no.
apple = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
apple.cookies.set(accesso_esterno.COOKIE_STATO, lina.cookies.get(accesso_esterno.COOKIE_STATO))
identita.update(sub="apple-lina", email="")
r = apple.post("/auth/apple/callback", data={"code": "x", "state": stato})
ver(r.headers["location"].startswith("/auth/apple/collega-fine?t="), "Apple: si passa da una pagina di Jack", r.headers.get("location"))
fine = r.headers["location"]
ver(apple.get(fine).headers["location"] == "/?errore=non-riuscito", "senza l'accesso di lina non si collega niente")
r = collega_apple(); stato = stato_da(r)
apple.cookies.set(accesso_esterno.COOKIE_STATO, lina.cookies.get(accesso_esterno.COOKIE_STATO))
fine = apple.post("/auth/apple/callback", data={"code": "x", "state": stato}).headers["location"]
r = lina.get(fine)
gia = users.trova_da_accesso("apple", "apple-lina")
ver(r.headers["location"] == "/chat?account=apple-collegato" and gia and gia["username"] == "lina",
    "con l'accesso di lina: Apple collegato al suo account (non un account nuovo)", r.headers.get("location"))
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
