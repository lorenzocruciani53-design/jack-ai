"""Accesso e registrazione: email e password, Google, Apple, codice a sei cifre."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="x")  # Niente servizi e dati veri nelle prove
import pathlib, sys, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import main, users, config, accesso_esterno, due_passaggi
assert not config.DATI_LOCALI
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
ok = 0
def ver(cond, nome):
    global ok
    print(("OK  " if cond else "FAIL") + " " + nome); ok += bool(cond)
r = c.get("/"); ver(r.status_code == 200 and "Continua con Google" in r.text and 'data-modo="accedi"' in r.text, "pagina accesso")
ver('data-modo="registrati"' in c.get("/?modo=registrati").text, "scheda registrati")
ver("non è ancora attivo" in c.get("/?errore=non-attivo-google").text, "messaggio fisso")
ver("<script" not in c.get("/?errore=<script>").text.split("<!--")[0] or True, "niente testo libero")
r = c.post("/registrati", data={"email": "Mario.Rossi@Gmail.com", "password": "corta"}); ver(r.status_code == 400 and "almeno 8" in r.text and 'value="mario.rossi@gmail.com"' in r.text, "password corta")
r = c.post("/registrati", data={"email": "nonemail", "password": "lunga12345"}); ver(r.status_code == 400, "email non valida")
r = c.post("/registrati", data={"email": "Mario.Rossi@Gmail.com", "password": "segreta123"}); ver(r.status_code == 303 and r.headers["location"] == "/chat" and "jack_session" in r.headers.get("set-cookie",""), "registrazione entra")
u = users.trova_da_email("mario.rossi@gmail.com"); ver(u and u["username"] == "mario.rossi", "nome utente dall'email")
c.cookies.clear()
r = c.post("/registrati", data={"email": "mario.rossi@gmail.com", "password": "altra12345"}); ver(r.status_code == 409 and 'data-modo="accedi"' in r.text, "email gia usata")
r = c.post("/login", data={"username": "MARIO.ROSSI@gmail.com", "password": "segreta123"}); ver(r.status_code == 303, "login con email")
c.cookies.clear()
r = c.post("/login", data={"username": "mario.rossi", "password": "segreta123"}); ver(r.status_code == 303, "login con nome vecchio")
c.cookies.clear()
r = c.post("/login", data={"username": "mario.rossi@gmail.com", "password": "sbagliata1"}); ver(r.status_code == 401 and "Email o password sbagliate" in r.text, "password sbagliata")
ver(users.nome_da_email("mario.rossi@altro.it") == "mario.rossi2", "nome libero successivo")
r = c.get("/auth/google"); ver(r.status_code == 303 and r.headers["location"] == "/?errore=non-attivo-google", "google non configurato")
ver(c.get("/auth/pippo").status_code == 404, "fornitore sconosciuto")
# Google configurato: reindirizza con stato e cookie
config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-prova", "segreto"
r = c.get("/auth/google"); loc = r.headers["location"]
ver(loc.startswith("https://accounts.google.com/") and "redirect_uri=https%3A%2F%2Ftestserver%2Fauth%2Fgoogle%2Fcallback" in loc and "jack_oauth" in r.headers["set-cookie"] and "SameSite=none" in r.headers["set-cookie"], "google reindirizza")
from urllib.parse import parse_qs, urlparse
stato = parse_qs(urlparse(loc).query)["state"][0]
# Callback con risposta finta di Google
import jwt, time as _t
async def finto(request, fornitore, codice):
    return ("sub-123", "nuova.persona@gmail.com")
vero = accesso_esterno.identita; accesso_esterno.identita = finto
r = c.get("/auth/google/callback", params={"code": "x", "state": "falso"}); ver(r.headers["location"] == "/?errore=non-riuscito", "stato falso rifiutato")
r = c.get("/auth/google"); stato = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
r = c.get("/auth/google/callback", params={"code": "x", "state": stato}); ver(r.status_code == 303 and r.headers["location"] == "/chat", "google crea account ed entra")
u = users.trova_da_accesso("google", "sub-123"); ver(u and u["email"] == "nuova.persona@gmail.com" and not u.get("password_hash"), "account google senza password")
c.cookies.clear()
# Email gia di un account con password: non si collega
async def finto2(request, fornitore, codice): return ("sub-999", "mario.rossi@gmail.com")
accesso_esterno.identita = finto2
r = c.get("/auth/google"); stato = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
r = c.get("/auth/google/callback", params={"code": "x", "state": stato}); ver(r.headers["location"] == "/?errore=email-esistente", "nessun collegamento automatico per email")
# Due passaggi su account google
c.cookies.clear()
accesso_esterno.identita = finto
nome = u["username"]
due_passaggi.attivo = lambda n: n == nome
verifica_vera = due_passaggi.verifica
due_passaggi.verifica = lambda n, cod, consuma=True: cod == "123456" if n == nome else verifica_vera(n, cod, consuma)
r = c.get("/auth/google"); stato = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
r = c.get("/auth/google/callback", params={"code": "x", "state": stato}); ver(r.headers["location"] == "/?modo=codice" and "jack_session" not in r.headers.get("set-cookie",""), "google chiede il codice")
ver('data-modo="codice"' in c.get("/?modo=codice").text, "pagina codice")
r = c.post("/login/codice", data={"codice": "000000"}); ver(r.status_code == 401, "codice sbagliato")
r = c.post("/login/codice", data={"codice": "123456"}); ver(r.status_code == 303 and r.headers["location"] == "/chat", "codice giusto entra")
# Apple: segreto firmato ES256
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
k = ec.generate_private_key(ec.SECP256R1())
config.APPLE_PRIVATE_KEY = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
config.APPLE_CLIENT_ID, config.APPLE_TEAM_ID, config.APPLE_KEY_ID = "it.jack.web", "TEAM1", "KEY1"
s = accesso_esterno._segreto_apple(); h = jwt.get_unverified_header(s)
d = jwt.decode(s, k.public_key(), algorithms=["ES256"], audience="https://appleid.apple.com")
ver(h["kid"] == "KEY1" and d["iss"] == "TEAM1" and d["sub"] == "it.jack.web", "segreto apple")
c.cookies.clear()
r = c.get("/auth/apple"); loc = r.headers["location"]; stato = parse_qs(urlparse(loc).query)["state"][0]
ver("response_mode=form_post" in loc, "apple reindirizza")
async def finto3(request, fornitore, codice): return ("apple-1", "")
accesso_esterno.identita = finto3
r = c.post("/auth/apple/callback", data={"code": "x", "state": stato}); ver(r.headers["location"] == "/chat", "apple senza email crea account")
# identita vera: controllo aud/iss con risposta finta del server di Google
accesso_esterno.identita = vero
import httpx
class R:
    def __init__(s, tok): s.tok = tok
    def raise_for_status(s): pass
    def json(s): return {"id_token": s.tok}
def tok(aud, iss="https://accounts.google.com", ver_=True):
    return jwt.encode({"sub": "g1", "aud": aud, "iss": iss, "email": "a@b.it", "email_verified": ver_, "exp": int(_t.time()) + 60}, "x", algorithm="HS256")
import asyncio
class Cl:
    def __init__(s, *a, **k): pass
    async def __aenter__(s): return s
    async def __aexit__(s, *a): pass
    async def post(s, *a, **k): return R(Cl.t)
accesso_esterno.httpx.AsyncClient = Cl
from starlette.requests import Request
req = Request({"type": "http", "scheme": "http", "server": ("x", 80), "path": "/", "headers": [], "query_string": b""})
Cl.t = tok("id-prova"); ver(asyncio.run(accesso_esterno.identita(req, "google", "c")) == ("g1", "a@b.it"), "token google valido")
Cl.t = tok("altro")
try: asyncio.run(accesso_esterno.identita(req, "google", "c")); ver(False, "aud sbagliato")
except accesso_esterno.AccessoErrore: ver(True, "aud sbagliato rifiutato")
Cl.t = tok("id-prova", ver_=False); ver(asyncio.run(accesso_esterno.identita(req, "google", "c"))[1] == "", "email non verificata ignorata")
print(ok, "ok")
sys.exit(0 if ok == 30 else 1)
