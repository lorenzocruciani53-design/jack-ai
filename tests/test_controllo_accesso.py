"""Falle trovate nel controllo generale (accesso e PIN): email coi caratteri jolly, chat di un progetto bloccato
condivisa senza PIN, codici dei due passaggi provati senza limite, email a raffica, password messa da un altro
su un account non ancora confermato. Niente servizi veri."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import re
from fastapi.testclient import TestClient
from app import due_passaggi, email_sender, main, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# ---------------------------------------------------------------- email coi caratteri jolly (Supabase)
class _Query:
    """Imita ILIKE di Postgres: «_» un carattere, «%» tanti, «\\» toglie il significato speciale."""
    def __init__(s, righe): s.righe, s.modello, s.n = righe, None, 1
    def select(s, *_): return s
    def ilike(s, _col, modello): s.modello = modello; return s
    def limit(s, n): s.n = n; return s
    def execute(s):
        pezzi, i = [], 0
        while i < len(s.modello):
            c = s.modello[i]
            if c == "\\" and i + 1 < len(s.modello): pezzi.append(re.escape(s.modello[i + 1])); i += 2; continue
            pezzi.append(".*" if c == "%" else "." if c == "_" else re.escape(c)); i += 1
        trovate = [r for r in s.righe if re.fullmatch("".join(pezzi), r["email"], re.I)]
        return type("R", (), {"data": trovate[:s.n]})()
class _Client:
    def __init__(s, righe): s.righe = righe
    def table(s, _): return _Query(s.righe)
b = users._BackendSupabase.__new__(users._BackendSupabase)
b.client = _Client([{"username": "mario.rossi", "email": "mario.rossi@libero.it"}, {"username": "mario_rossi", "email": "Mario_Rossi@libero.it"}])
chk("«_» non vale piu' qualsiasi carattere", b.trova_da_email("mario_rossi@libero.it")["username"] == "mario_rossi")
chk("il punto trova il suo", b.trova_da_email("mario.rossi@libero.it")["username"] == "mario.rossi")
chk("maiuscole e minuscole uguali", b.trova_da_email("MARIO.ROSSI@libero.it")["username"] == "mario.rossi")
b.client = _Client([{"username": "mario.rossi", "email": "mario.rossi@libero.it"}])
chk("l'email di un altro con «_» non trova nessuno", b.trova_da_email("mario_rossi@libero.it") is None)
chk("ne' con «%»", b.trova_da_email("%@libero.it") is None and b.trova_da_email("mario%") is None)

# ---------------------------------------------------------------- chat in un progetto bloccato
U = "anna.prova"
users.registra(U, "anna@example.com", "password123", confermata=True)
c = TestClient(main.app, follow_redirects=False)
c.post("/login", data={"username": "anna@example.com", "password": "password123"})
pr = storage.crea_progetto(U, "Segreti", "")
conv = storage.crea_conversazione(U, pr["id"])
storage.salva_messaggio(conv["id"], "user", "IL MIO SEGRETO")
libera = storage.crea_conversazione(U)
storage.salva_messaggio(libera["id"], "user", "ciao")
gia = c.post(f"/api/conversations/{conv['id']}/condividi").json()["token"]   # condivisa prima del blocco
storage.aggiorna_progetto(U, pr["id"], {"locked": True})
chk("la chat risulta protetta", storage.conversazione_bloccata(U, conv["id"]))
chk("non si condivide una chat di un progetto bloccato", c.post(f"/api/conversations/{conv['id']}/condividi").status_code == 400)
chk("il link fatto prima del blocco non mostra piu' niente", TestClient(main.app).get(f"/api/condivisi/{gia}").status_code == 404)
r = c.post(f"/api/conversations/{libera['id']}/condividi")
chk("una chat normale si condivide come prima", r.status_code == 200 and TestClient(main.app).get(f"/api/condivisi/{r.json()['token']}").status_code == 200)

# ---------------------------------------------------------------- due passaggi: codici senza limite
_verifica_vera = due_passaggi.verifica
due_passaggi.verifica = lambda u, cod: cod == "123456"
esiti = [c.post("/api/due-passaggi/spegni", json={"password": "password123", "codice": "000000"}).status_code for _ in range(7)]
chk("dopo 5 codici sbagliati si va in pausa", esiti[:5] == [400] * 5 and esiti[5:] == [429, 429], esiti)
chk("in pausa nemmeno il codice giusto passa", c.post("/api/due-passaggi/spegni", json={"password": "password123", "codice": "123456"}).status_code == 429)

# ---------------------------------------------------------------- email a raffica e password altrui
mandate = []
async def finta(email, link): mandate.append((email, link))
email_sender.invia_email_reset = finta
email_sender.servizio_configurato = lambda: True
anon = TestClient(main.app, follow_redirects=False)
for _ in range(10):
    anon.post("/api/password-dimenticata", json={"email": "Anna@example.com"})
chk("password dimenticata: un'email al minuto, non dieci", len(mandate) == 1, len(mandate))

users.registra("pippo", "pippo@example.com", "la-password-di-pippo", confermata=False)
mandate.clear(); conferme = []
async def finto_avviso(email, *_, link="", **__): mandate.append((email, link))
email_sender.invia_avviso = finto_avviso   # a chi non ha mai confermato l'email: lo stesso link, con parole sue
async def finta_conferma(*a, **k): conferme.append(a)
from app import rotte_accesso
rotte_accesso._manda_conferma = finta_conferma
for _ in range(5):  # anche i tentativi con un'email gia' iscritta contano nel limite di 5 all'ora
    r = anon.post("/registrati", data={"email": "pippo@example.com", "password": "password-del-ladro", "accetto": "1"})
chk("registrarsi con l'email di un altro non gli cambia la password", users.verifica_password("pippo", "la-password-di-pippo") and not users.verifica_password("pippo", "password-del-ladro"))
chk("parte un solo link, a quell'email", len(mandate) == 1 and mandate[0][0] == "pippo@example.com" and "/reset-password/" in mandate[0][1] and not conferme, (mandate, conferme))
chk("la pagina risponde come sempre", r.status_code == 200 and "Controlla la tua email" in r.text, r.status_code)

# ---------------------------------------------------------------- sessioni che restavano aperte
import asyncio, time
from app import auth, collegamento_pc, conferme as _conf, dispositivi, push, segnalazioni, condivisioni
_conf.serve = lambda u: False  # niente codice via email in queste prove
due_passaggi.verifica = _verifica_vera
email_sender.servizio_configurato = lambda: False
V = "vera.prova"
users.registra(V, "vera@example.com", "password-vera-1", confermata=True)
ladro = auth.create_session_token(V, "sid-del-ladro")   # entrato senza comparire nell'elenco
mio = TestClient(main.app, follow_redirects=False)
mio.post("/login", data={"username": "vera@example.com", "password": "password-vera-1"})
time.sleep(2.1)  # chiude le sessioni firmate fino al secondo prima
class _Ws:
    chiuso = None
    async def close(self, code=1000): _Ws.chiuso = code
    async def send_text(self, t): pass
pc = collegamento_pc.registra(V, "pc-vera", "PC1", "Windows", _Ws())
r = mio.post("/api/cambia-password", json={"attuale": "password-vera-1", "nuova": "password-vera-2"})
chk("cambio password riuscito", r.status_code == 200, (r.status_code, r.text[:200]))
chk("chi era entrato di nascosto ora e' fuori", auth.read_session(ladro) is None)
chk("chi ha cambiato la password resta dentro", mio.get("/api/me").status_code != 401 and mio.get("/api/conversations").status_code == 200)
chk("i PC collegati vengono staccati", _Ws.chiuso == 4001 and "pc-vera" not in collegamento_pc._AGENTI.get(V, {}))
ladro2 = auth.create_session_token(V, "sid-ladro-2")
time.sleep(2.1)
r = mio.post("/api/esci-ovunque", json={})
chk("«esci da tutti» butta fuori anche chi non e' nell'elenco", r.status_code == 200 and auth.read_session(ladro2) is None)
chk("...e chi l'ha premuto resta dentro", mio.get("/api/conversations").status_code == 200)

# password con spazi: si cambia com'e' scritta, e poi si entra
r = mio.post("/api/cambia-password", json={"attuale": "password-vera-2", "nuova": " con spazio "})
chk("password con spazi: poi si entra davvero", r.status_code == 200 and users.verifica_password(V, " con spazio "))

# account sospeso: il link per la password non lo fa rientrare
S = "sosp.prova"
users.registra(S, "sosp@example.com", "password-sosp", confermata=True)
users.imposta_stato(S, "bloccato")
tok = users.genera_reset(S)
r = TestClient(main.app, follow_redirects=False).post(f"/reset-password/{tok}", data={"password": "nuova-sosp-123"})
chk("sospeso: il reset non lo fa entrare", r.status_code == 303 and "sospeso" in r.headers.get("location", "") and auth.COOKIE_NAME not in r.cookies)
chk("...e la password non cambia", users.verifica_password(S, "password-sosp"))

# account eliminato e rinato con lo stesso nome: il vecchio cookie non apre quello nuovo
E = "riuso.prova"
users.registra(E, "riuso@example.com", "password-riuso", confermata=True)
vecchio = auth.create_session_token(E, "telefono-vecchio")
c3 = TestClient(main.app, follow_redirects=False)
c3.post("/login", data={"username": "riuso@example.com", "password": "password-riuso"})
segnalazioni.invia(E, "problema", "una segnalazione di prova")
cv = storage.crea_conversazione(E)
storage.salva_messaggio(cv["id"], "user", "ciao")
tok_cond = c3.post(f"/api/conversations/{cv['id']}/condividi").json()["token"]
time.sleep(2.1)
r = c3.post("/api/elimina-account", json={"password": "password-riuso", "conferma": "ELIMINA"})
chk("account eliminato", r.status_code == 200, (r.status_code, r.text[:200]))
chk("via anche le segnalazioni", not segnalazioni.elenco(username=E))
chk("via anche i link condivisi", condivisioni.voce_di(tok_cond) is None and TestClient(main.app).get(f"/api/condivisi/{tok_cond}").status_code == 404)
chk("dopo l'eliminazione compare la conferma", "Account eliminato" in TestClient(main.app).get("/?ok=account-eliminato").text)
rotte_accesso._REGISTRAZIONI.clear()  # un'altra persona, un'altra rete
anon2 = TestClient(main.app, follow_redirects=False)
r = anon2.post("/registrati", data={"email": "riuso.prova@altro.it", "password": "password-nuova-1", "accetto": "1"})
nuovo = users.trova_da_email("riuso.prova@altro.it")
chk("l'altra persona riceve un nome nuovo: quello eliminato non torna libero", nuovo and nuovo["username"] != E, nuovo)
chk("il vecchio cookie non apre il nuovo account", auth.read_session(vecchio) is None)
chk("chi si e' appena registrato e' dentro", anon2.get("/api/conversations").status_code == 200)

# piccoli errori
c4 = TestClient(main.app, follow_redirects=False)
c4.post("/login", data={"username": "vera@example.com", "password": " con spazio "})
r = c4.post("/api/due-passaggi/conferma", json={"codice": "é²12345"})
chk("codice con caratteri strani: nessun errore 500", r.status_code < 500, r.status_code)
r = TestClient(main.app).post("/api/reset-password", json={"token": {"x": 1}, "password": "abcdefgh1"})
chk("reset con dati sbagliati: nessun errore 500", r.status_code < 500, r.status_code)
c4.cookies.set(auth.PIN_COOKIE, auth.crea_token_pin(V))
r = c4.get("/logout")
chk("uscendo si richiude anche il PIN", auth.PIN_COOKIE in r.headers.get("set-cookie", "") and 'jack_pin=""' in r.headers.get("set-cookie", "") or "jack_pin=;" in r.headers.get("set-cookie", ""), r.headers.get("set-cookie"))
c5 = TestClient(main.app, follow_redirects=False)
c5.post("/login", data={"username": "vera@example.com", "password": " con spazio "})
falso = {"endpoint": "http://127.0.0.1:8000/admin", "keys": {"p256dh": "x", "auth": "y"}}
chk("notifiche: un indirizzo qualsiasi viene rifiutato", c5.post("/api/push/sottoscrivi", json=falso).status_code == 400)
vero = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc", "keys": {"p256dh": "x", "auth": "y"}}
chk("notifiche: quello vero di Chrome si accetta", c5.post("/api/push/sottoscrivi", json=vero).status_code == 200)
push.sottoscrivi("anna.prova", "https://fcm.googleapis.com/fcm/send/di-anna", "x", "y")
c5.post("/api/push/annulla", json={"endpoint": "https://fcm.googleapis.com/fcm/send/di-anna"})
chk("non si spengono le notifiche di un altro", any(s["endpoint"].endswith("di-anna") for s in push.sottoscrizioni_di("anna.prova")))
# la domanda in corso di una chat bloccata
pr2 = storage.crea_progetto(V, "Chiuso", "")
cb = storage.crea_conversazione(V, pr2["id"])
storage.aggiorna_progetto(V, pr2["id"], {"locked": True})
main._IN_CORSO.setdefault(V, {})[cb["id"]] = object()
main._TESTI_IN_CORSO[(V, cb["id"])] = "DOMANDA SEGRETA"
r = c5.get("/api/chat/in-corso", params={"conv": cb["id"]}).json()
chk("chat bloccata: la domanda in corso non si legge senza PIN", r.get("in_corso") and "SEGRETA" not in r.get("testo", ""), r)
main._IN_CORSO[V].pop(cb["id"], None)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
