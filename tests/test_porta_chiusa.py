"""Finche' Jack non e' aperto a tutti (app/porta.py) su un Jack online entra solo chi lo gestisce: niente account nuovi, niente accesso con la
password, con Google, coi link delle email, da un PC collegato o da Alexa, e chi era gia' dentro esce. Nessuno perde i suoi dati, e con
JACK_APERTO=1 rientrano tutti. Niente servizi veri."""
import asyncio, os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SITE_URL="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="", R2_ACCESS_KEY_ID="",
                  AMMINISTRATORI="capo@prova.it", PIANI_ASSEGNATI="bea:max", SUPPORTO_EMAIL="", JACK_APERTO="", POSTI_LIMITATI="0",
                  GOOGLE_CLIENT_ID="x", GOOGLE_CLIENT_SECRET="x")
from fastapi.testclient import TestClient
from app import accesso_esterno, alexa, auth, collegamento_pc, config, email_sender, main, piani, porta, posti, preferenze, sito_chiuso, users

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


def cliente():
    return TestClient(main.app, base_url="https://testserver", headers={"Origin": "https://testserver"}, follow_redirects=False)


def entra(nome, parola="segreta123"):
    c = cliente()
    return c, c.post("/login", data={"username": nome, "password": parola})


SVILUPPATORE = sorted(piani.SVILUPPATORI)[0]
for nome, email in ((SVILUPPATORE, "uno@prova.it"), ("capo", "capo@prova.it"), ("bea", "bea@prova.it")):
    users.registra(nome, email, "segreta123", confermata=True)
users.registra("furbo", "", "segreta123", confermata=False)
NOSTRI, ALTRI = (SVILUPPATORE, "capo"), ("bea",)

# --- sul PC di qualcuno non cambia niente
ver(not porta.chiusa() and entra("bea")[1].headers.get("location") == "/chat", "su un Jack che non e' online entra chiunque, come prima")
prima_bea, _ = entra("bea")
prima_capo, _ = entra("capo")
ver(prima_bea.get("/chat").status_code == 200, "bea e' dentro")

# --- online e chiuso
config.SERVER_PUBBLICO = True
ver(porta.chiusa(), "online e non aperto: la porta e' chiusa")
ver(prima_bea.get("/chat").headers.get("location") == "/" and prima_bea.get("/api/conversations").status_code == 401,
    "chi era gia' dentro esce, pagine e dati", (prima_bea.get("/chat").status_code, prima_bea.get("/api/conversations").status_code))
ver(prima_capo.get("/chat").status_code == 200, "chi gestisce Jack resta dentro")
for nome in NOSTRI:
    c, r = entra(nome)
    ver(r.status_code == 303 and r.headers["location"] == "/chat" and c.get("/chat").status_code == 200, f"{nome}: entra come sempre", r.status_code)
for nome in ALTRI:  # bea ha anche un piano Max: non conta
    c, r = entra(nome)
    ver(r.status_code == 403 and sito_chiuso.NON_ANCORA in r.text and auth.COOKIE_NAME not in c.cookies, f"{nome}: con la password giusta trova «non ancora»", r.status_code)
ver(entra("bea", "sbagliata")[1].status_code == 401 and entra("capo", "sbagliata")[1].status_code == 401, "la password sbagliata resta sbagliata per tutti")

r = cliente().get("/")
t = r.text
ver(r.status_code == 200 and sito_chiuso.NON_ANCORA in t and 'action="/login"' in t, "la pagina d'ingresso lo dice, e chi puo' accede da li'")
ver(not re.search(r'action="/registrati"|<a href="/scarica"|Crea account|È gratis|Si comincia gratis|Bentornato|<!--/?APERTO', t) and 'role="tablist" data-per="" hidden' in t,
    "e non invita a iscriversi", re.findall(r'action="/registrati"|<a href="/scarica"|Crea account|È gratis|Si comincia gratis|Bentornato|<!--/?APERTO', t))
ver('data-modo="accedi"' in cliente().get("/?modo=registrati").text and 'data-modo="chiuso"' in cliente().get("/?errore=non-ancora").text, "«Registrati» non si apre neanche dall'indirizzo")
prima = users.conta()
r = cliente().post("/registrati", data={"email": "nuovo@prova.it", "password": "segreta123", "accetto": "1"})
ver(r.status_code == 403 and users.conta() == prima and not users.trova_da_email("nuovo@prova.it"), "nessun account nuovo con l'email", r.status_code)


def con_google(sub, email):
    try:
        return accesso_esterno.account_per("google", sub, email)
    except accesso_esterno.AccessoErrore as exc:
        return exc.codice


ver(con_google("g1", "nuovo@prova.it") == "non-ancora" and users.conta() == prima, "ne' con Google")
ver(con_google("g2", "bea@prova.it") == "non-ancora" and not users.trova_da_accesso("google", "g2"), "con Google non entra chi ha gia' un account, e niente si collega")
ver(con_google("g3", "capo@prova.it") == ("capo", False) and con_google("g3", "") == ("capo", False), "chi gestisce entra anche con Google")

# --- chi si dice amministratore con un'email non sua, non confermata, non entra
ver(not porta.puo_entrare("furbo") and not porta.puo_entrare("") and not porta.puo_entrare("mai-visto"), "un nome senza email confermata, vuoto o mai visto non passa")
ver(not piani.amministratore("x", {"username": "x", "email": "capo@prova.it", "email_confermata": False}), "e l'email di chi gestisce vale solo confermata")

# --- il link della password non fa entrare
gettone = users.genera_reset("bea")
c = cliente()
r = c.post(f"/reset-password/{gettone}", data={"password": "nuovissima1"})
ver(r.status_code == 403 and auth.COOKIE_NAME not in c.cookies, "il link della password non fa entrare", r.status_code)
gettone = users.genera_reset("bea")
c = cliente()
c.post("/api/reset-password", json={"token": gettone, "password": "segreta123"})
ver(c.get("/chat").headers.get("location") == "/" and c.get("/api/conversations").status_code == 401, "ne' dall'app")

# --- un cookie firmato bene non basta
c = cliente()
c.cookies.set(auth.COOKIE_NAME, auth.create_session_token("bea"))
ver(c.get("/chat").headers.get("location") == "/" and c.get("/code").headers.get("location") == "/" and c.get("/team").status_code in (302, 303, 307, 401, 403), "un accesso firmato non apre ne' Chat, ne' Code, ne' Team")

# --- i PC e Alexa
def filo(utente):
    vero, collegamento_pc.riconosci = collegamento_pc.riconosci, lambda codice, pc_id="": (utente, "suo")
    try:
        with cliente().websocket_connect("/ws/pc") as ws:
            ws.send_json({"codice": "c", "pc_id": "a" * 32, "sistema": "Windows", "versione": "1"})
            return ws.receive_json()
    finally:
        collegamento_pc.riconosci = vero


d = filo("bea")
ver(d == {"ok": False, "errore": sito_chiuso.NON_ANCORA}, "il PC di un altro non si collega, e riprovera' da solo", d)
ver(filo(SVILUPPATORE).get("ok") is True, "il PC di chi gestisce si'")
vero, alexa._stato_salvato = alexa._stato_salvato, lambda u: {"collegata": True, "gen": 1}
firma = alexa._firma("jack-alexa-accesso")
ver(alexa.chi_e(firma.dumps({"u": "bea", "g": 1})) == "" and alexa.chi_e(firma.dumps({"u": "capo", "g": 1})) == "capo", "e neanche l'Alexa di un altro")
alexa._stato_salvato = vero

# --- la lista d'attesa non chiama nessuno
os.environ["POSTI_LIMITATI"] = "1"
posti.metti_in_lista("aspetta@prova.it")
posti.liberi, liberi = (lambda: 5), posti.liberi
partite = []
async def finta(*a, **k): partite.append(a)
email_sender.invia_avviso, configurato, email_sender.servizio_configurato = finta, email_sender.servizio_configurato, lambda: True
ver(asyncio.run(posti.chiama()) == 0 and not partite and posti.quanti_aspettano() == 1, "«C'è un posto per te» non parte, e chi aspetta resta in lista", partite)

# --- database fermo
porta._RICORDO.clear()
def rotto(u): raise RuntimeError("fermo")
vero, users.ottieni_utente = users.ottieni_utente, rotto
ver(porta.puo_entrare(SVILUPPATORE) and porta.in_memoria(SVILUPPATORE) and not porta.in_memoria("bea"), "col database fermo chi gestisce Jack entra lo stesso")
try:
    porta.puo_entrare("bea"); ver(False, "database fermo: chi non si conosce non passa")
except RuntimeError:
    ver(True, "database fermo: chi non si conosce non passa")
users.ottieni_utente = vero
ver(not porta.puo_entrare("bea") and porta.in_memoria("bea"), "poi si ricorda la risposta")

# --- aperto a tutti
os.environ["JACK_APERTO"] = "1"
ver(not porta.chiusa() and entra("bea")[1].headers.get("location") == "/chat", "aperto, bea rientra con la sua password")
t = cliente().get("/").text
ver('action="/registrati"' in t and "Bentornato" in t and sito_chiuso.NON_ANCORA not in t and "<!--CHIUSO" not in t, "e la pagina d'ingresso torna com'era")
ver(asyncio.run(posti.chiama()) == 1, "e la lista riparte", partite)
sys.exit(0 if ok else 1)
