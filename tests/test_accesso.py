"""Accesso e registrazione: email e password con conferma via link, Google, Apple, codice a sei
cifre, password dimenticata, cambio email."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="x", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="")  # Niente servizi e dati veri
import asyncio, pathlib, re, sys, time as _t, warnings
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
import jwt
from fastapi.testclient import TestClient
from app import accesso_esterno, config, due_passaggi, email_sender, main, users

assert not config.DATI_LOCALI
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
conti = {"ok": 0, "fail": 0}


def ver(cond, nome):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome)


def stato_da(risposta):
    return parse_qs(urlparse(risposta.headers["location"]).query)["state"][0]


# --- Pagina
r = c.get("/"); ver(r.status_code == 200 and 'data-modo="accedi"' in r.text, "pagina accesso")
ver("Continua con Google" not in r.text, "Google non configurato: niente pulsante che porta a un errore")
ver("Continua con Apple" not in r.text and "APPLE" not in r.text, "senza chiavi Apple il pulsante non c'e'")
ver('data-modo="registrati"' in c.get("/?modo=registrati").text, "scheda registrati")
ver('data-modo="accedi"' in c.get("/?modo=inviata").text, "i modi interni non si aprono da indirizzo")
ver("non è ancora attivo" in c.get("/?errore=non-attivo-google").text, "messaggio fisso")
ver("<b>x" not in c.get("/?errore=<b>x").text, "niente testo libero nell'errore")

# --- Registrazione senza servizio email (Jack sul PC): si entra subito
r = c.post("/registrati", data={"accetto": "1", "email": "Mario.Rossi@Gmail.com", "password": "corta"})
ver(r.status_code == 400 and "almeno 8" in r.text and 'value="mario.rossi@gmail.com"' in r.text, "password corta")
ver(c.post("/registrati", data={"accetto": "1", "email": "nonemail", "password": "lunga12345"}).status_code == 400, "email non valida")
r = c.post("/registrati", data={"accetto": "1", "email": "Mario.Rossi@Gmail.com", "password": "segreta123"})
ver(r.status_code == 303 and r.headers["location"] == "/chat", "senza servizio email si entra subito")
u = users.trova_da_email("mario.rossi@gmail.com"); ver(u and u["username"] == "mario.rossi" and users.email_confermata(u), "account confermato")
c.cookies.clear()
r = c.post("/registrati", data={"accetto": "1", "email": "mario.rossi@gmail.com", "password": "altra12345"}); ver(r.status_code == 409, "email gia usata")
ver(c.post("/login", data={"username": "MARIO.ROSSI@gmail.com", "password": "segreta123"}).status_code == 303, "login con email"); c.cookies.clear()
ver(c.post("/login", data={"username": "mario.rossi", "password": "segreta123"}).status_code == 303, "login con nome vecchio"); c.cookies.clear()
r = c.post("/login", data={"username": "mario.rossi@gmail.com", "password": "sbagliata1"})
ver(r.status_code == 401 and "Email o password sbagliate" in r.text, "password sbagliata")
ver(users.nome_da_email("mario.rossi@altro.it") == "mario.rossi2", "nome libero successivo")

# --- Registrazione con servizio email: serve il link
inviate = []


async def finta_conferma(dest, link, cambio=False):
    inviate.append((dest, link, cambio))


async def finto_reset(dest, link):
    inviate.append((dest, link, "reset"))

email_sender.servizio_configurato = lambda: "brevo"
email_sender.invia_email_conferma = finta_conferma
email_sender.invia_email_reset = finto_reset
codici, avvisi = [], []


async def finto_codice(dest, cosa, codice, minuti):
    codici.append((dest, cosa, codice))


async def finto_avviso(dest, oggetto, *resto, **altro):
    avvisi.append((dest, oggetto))
    if "/reset-password/" in altro.get("link", ""):  # a chi non ha mai confermato: lo stesso link, con parole sue
        inviate.append((dest, altro["link"], "reset"))

email_sender.invia_codice = finto_codice
email_sender.invia_avviso = finto_avviso
r = c.post("/registrati", data={"accetto": "1", "email": "anna@esempio.it", "password": "anna-12345"})
ver(r.status_code == 200 and 'data-modo="inviata"' in r.text and "anna@esempio.it" in r.text and "jack_session" not in r.headers.get("set-cookie", ""),
    "registrazione: controlla la tua email")
ver(len(inviate) == 1 and inviate[0][0] == "anna@esempio.it" and "/conferma/" in inviate[0][1], "link mandato")
ver(not users.email_confermata(users.trova_da_email("anna@esempio.it")), "account in attesa")
r = c.post("/login", data={"username": "anna@esempio.it", "password": "anna-12345"})
ver(r.status_code == 403 and 'data-modo="confermare"' in r.text, "senza conferma non si entra")
r = c.post("/login", data={"username": "anna@esempio.it", "password": "sbagliata1"})
ver(r.status_code == 401, "password sbagliata non svela lo stato")
_ = c.post("/conferma/rimanda", data={"email": "anna@esempio.it"})
ver(len(inviate) == 1, "non rimanda prima di un minuto")
main._ULTIMO_INVIO.clear()
r = c.post("/conferma/rimanda", data={"email": "anna@esempio.it"})
ver(r.status_code == 200 and len(inviate) == 2, "rimanda il link")
r = c.post("/conferma/rimanda", data={"email": "nessuno@esempio.it"})
ver(r.status_code == 200 and len(inviate) == 2 and "aspetta la conferma" in r.text, "stessa risposta per chi non esiste")
vecchio = inviate[0][1].rsplit("/", 1)[1]
ver(c.get(f"/conferma/{vecchio}").headers["location"] == "/?errore=link-scaduto", "il link vecchio non vale piu'")
token = inviate[1][1].rsplit("/", 1)[1]
r = c.get(f"/conferma/{token}"); ver(r.status_code == 303 and r.headers["location"] == "/chat", "il link conferma ed entra")
ver(c.get(f"/conferma/{token}").headers["location"] == "/?errore=link-scaduto", "il link vale una volta")
c.cookies.clear()
ver(c.post("/login", data={"username": "anna@esempio.it", "password": "anna-12345"}).status_code == 303, "dopo la conferma si entra")
c.cookies.clear()
# Registrazione rimasta a meta' con la stessa email: parte un link per scegliere la password, e quella
# vecchia non la cambia chi scrive l'email di un altro nel modulo
c.post("/registrati", data={"accetto": "1", "email": "bruno@esempio.it", "password": "bruno-12345"})
main._ULTIMO_INVIO.clear()
r = c.post("/registrati", data={"accetto": "1", "email": "bruno@esempio.it", "password": "nuova-12345"})
ver(r.status_code == 200 and 'data-modo="inviata-password"' in r.text and users.verifica_password(users.trova_da_email("bruno@esempio.it")["username"], "bruno-12345")
    and not users.verifica_password(users.trova_da_email("bruno@esempio.it")["username"], "nuova-12345"),
    "registrazione a meta': la password non la cambia il modulo")

# --- Password dimenticata
ver('data-modo="dimenticata"' in c.get("/password-dimenticata").text, "pagina password dimenticata")
r = c.post("/password-dimenticata", data={"email": "mario.rossi@gmail.com"})
ver(r.status_code == 200 and "ti abbiamo mandato un link" in r.text and inviate[-1][2] == "reset", "link di reset")
tok = inviate[-1][1].rsplit("/", 1)[1]
ver('data-modo="nuova-password"' in c.get(f"/reset-password/{tok}").text, "pagina nuova password")
ver(c.post(f"/reset-password/{tok}", data={"password": "corta"}).status_code == 400, "nuova password corta")
r = c.post(f"/reset-password/{tok}", data={"password": "nuovissima1"}); ver(r.status_code == 303 and r.headers["location"] == "/chat", "nuova password ed entra")
ver(c.post(f"/reset-password/{tok}", data={"password": "nuovissima2"}).status_code == 404, "link reset una volta sola")
c.cookies.clear()
n = len(inviate); c.post("/password-dimenticata", data={"email": "nessuno@esempio.it"}); ver(len(inviate) == n, "nessun link per email sconosciute")
# Il reset conferma anche l'email (il link e' arrivato li')
main._ULTIMO_INVIO.clear()
c.post("/password-dimenticata", data={"email": "bruno@esempio.it"})
c.post(f"/reset-password/{inviate[-1][1].rsplit('/', 1)[1]}", data={"password": "bruno-nuova1"})
ver(users.email_confermata(users.trova_da_email("bruno@esempio.it")), "il reset conferma l'email")
c.cookies.clear()

# --- Cambio email dalle impostazioni: cambia solo col link
c.post("/login", data={"username": "anna@esempio.it", "password": "anna-12345"})
main._ULTIMO_INVIO.clear()
r = c.post("/api/mia-email", json={"email": "mario.rossi@gmail.com"}); ver(r.status_code == 409, "email di un altro rifiutata")
r = c.post("/api/mia-email", json={"email": "anna.nuova@esempio.it"})
ver(r.status_code == 202 and r.json()["serve_codice"] and codici[-1][0] == "anna@esempio.it", "cambio email: prima il codice alla email di adesso")
ver(len(inviate) == 0 or inviate[-1][0] != "anna.nuova@esempio.it", "senza codice nessun link al nuovo indirizzo")
r = c.post("/api/mia-email", json={"email": "anna.nuova@esempio.it", "codice": "000000" if codici[-1][2] != "000000" else "111111"})
ver(r.status_code == 400 and "sbagliato" in r.json()["error"], "codice sbagliato rifiutato")
r = c.post("/api/mia-email", json={"email": "anna.nuova@esempio.it", "codice": codici[-1][2]})
ver(r.status_code == 200 and r.json()["in_attesa"] and inviate[-1][2] is True, "cambio email: link al nuovo indirizzo")
ver(users.trova_da_email("anna@esempio.it") is not None, "l'email resta quella vecchia fino al link")
c.get(f"/conferma/{inviate[-1][1].rsplit('/', 1)[1]}")
ver(users.trova_da_email("anna.nuova@esempio.it") is not None and users.trova_da_email("anna@esempio.it") is None, "dopo il link l'email cambia")
c.cookies.clear()

# --- Google
r = c.get("/auth/google"); ver(r.headers["location"] == "/?errore=non-attivo-google", "google non configurato")
ver(c.get("/auth/pippo").status_code == 404, "fornitore sconosciuto")
config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-prova", "segreto"
ver("Continua con Google" in c.get("/").text, "Google configurato: il pulsante c'è")
r = c.get("/auth/google"); loc = r.headers["location"]
ver(loc.startswith("https://accounts.google.com/") and "redirect_uri=https%3A%2F%2Ftestserver%2Fauth%2Fgoogle%2Fcallback" in loc
    and "SameSite=none" in r.headers["set-cookie"], "google reindirizza")
vera_identita = accesso_esterno.identita
identita = {"sub": "sub-123", "email": "nuova.persona@gmail.com"}


async def finta_identita(request, fornitore, codice):
    return identita["sub"], identita["email"]
accesso_esterno.identita = finta_identita
r = c.get("/auth/google/callback", params={"code": "x", "state": "falso"}); ver(r.headers["location"] == "/?errore=non-riuscito", "stato falso rifiutato")
r = c.get("/auth/google/callback", params={"code": "x", "state": stato_da(c.get("/auth/google"))})
ver(r.headers["location"] == "/chat", "google crea account ed entra")
u = users.trova_da_accesso("google", "sub-123"); ver(u and u["email"] == "nuova.persona@gmail.com" and not u.get("password_hash") and users.email_confermata(u), "account google")
c.cookies.clear()
# Email di un account confermato: si collega a quello
identita.update(sub="sub-mario", email="mario.rossi@gmail.com")
r = c.get("/auth/google/callback", params={"code": "x", "state": stato_da(c.get("/auth/google"))})
m = users.trova_da_accesso("google", "sub-mario")
ver(r.headers["location"] == "/chat" and m and m["username"] == "mario.rossi" and users.verifica_password("mario.rossi", "nuovissima1"),
    "google si collega all'account confermato, password intatta")
c.cookies.clear()
# Email di un account mai confermato: si collega e la password (scelta da chissa' chi) sparisce
c.post("/registrati", data={"accetto": "1", "email": "carla@esempio.it", "password": "intruso-123"})
identita.update(sub="sub-carla", email="carla@esempio.it")
r = c.get("/auth/google/callback", params={"code": "x", "state": stato_da(c.get("/auth/google"))})
cu = users.trova_da_email("carla@esempio.it")
ver(r.headers["location"] == "/chat" and not cu.get("password_hash") and users.email_confermata(cu), "account mai confermato: password tolta")
c.cookies.clear()
# Due passaggi anche con Google
identita.update(sub="sub-123", email="nuova.persona@gmail.com")
nome = u["username"]
attivo_vero, verifica_vera = due_passaggi.attivo, due_passaggi.verifica
due_passaggi.attivo = lambda n: n == nome or attivo_vero(n)
due_passaggi.verifica = lambda n, cod, consuma=True: cod == "123456" if n == nome else verifica_vera(n, cod, consuma)
r = c.get("/auth/google/callback", params={"code": "x", "state": stato_da(c.get("/auth/google"))})
ver(r.headers["location"] == "/?modo=codice" and "jack_session" not in r.headers.get("set-cookie", ""), "google chiede il codice")
ver('data-modo="codice"' in c.get("/?modo=codice").text, "pagina codice")
ver(c.post("/login/codice", data={"codice": "000000"}).status_code == 401, "codice sbagliato")
r = c.post("/login/codice", data={"codice": "123456"}); ver(r.headers["location"] == "/chat", "codice giusto entra")
c.cookies.clear()

# --- Apple
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
k = ec.generate_private_key(ec.SECP256R1())
config.APPLE_PRIVATE_KEY = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
config.APPLE_CLIENT_ID, config.APPLE_TEAM_ID, config.APPLE_KEY_ID = "it.jack.web", "TEAM1", "KEY1"
s = accesso_esterno._segreto_apple()
d = jwt.decode(s, k.public_key(), algorithms=["ES256"], audience="https://appleid.apple.com")
ver(jwt.get_unverified_header(s)["kid"] == "KEY1" and d["iss"] == "TEAM1" and d["sub"] == "it.jack.web", "segreto apple firmato")
ver("Continua con Apple" in c.get("/").text, "con le chiavi Apple il pulsante compare")
r = c.get("/auth/apple"); ver("response_mode=form_post" in r.headers["location"], "apple reindirizza")
identita.update(sub="apple-1", email="")
r = c.post("/auth/apple/callback", data={"code": "x", "state": stato_da(r)}); ver(r.headers["location"] == "/chat", "apple senza email crea account")
c.cookies.clear()

# --- Controllo vero del token (risposta finta del server di Google)
accesso_esterno.identita = vera_identita


class _Risposta:
    def __init__(self, tok): self.tok = tok
    def raise_for_status(self): pass
    def json(self): return {"id_token": self.tok}


class _Client:
    tok = ""
    def __init__(self, *a, **k): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): pass
    async def post(self, *a, **k): return _Risposta(_Client.tok)


def token(aud, iss="https://accounts.google.com", verificata=True):
    return jwt.encode({"sub": "g1", "aud": aud, "iss": iss, "email": "a@b.it", "email_verified": verificata,
                       "exp": int(_t.time()) + 60}, "x" * 32, algorithm="HS256")
accesso_esterno.httpx.AsyncClient = _Client
from starlette.requests import Request
req = Request({"type": "http", "scheme": "https", "server": ("x", 443), "path": "/", "headers": [], "query_string": b""})


def prova(tok):
    _Client.tok = tok
    try:
        return asyncio.run(accesso_esterno.identita(req, "google", "c"))
    except accesso_esterno.AccessoErrore:
        return None
ver(prova(token("id-prova")) == ("g1", "a@b.it"), "token google valido")
ver(prova(token("altro")) is None, "destinatario sbagliato rifiutato")
ver(prova(token("id-prova", iss="https://falso.example")) is None, "emittente sbagliato rifiutato")
ver(prova(token("id-prova", verificata=False)) == ("g1", ""), "email non verificata ignorata")

print(conti["ok"], "ok,", conti["fail"], "fail")
sys.exit(1 if conti["fail"] else 0)
