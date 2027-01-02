"""Falle trovate nella revisione completa del 19/12/2026: account eliminato ancora aperto sugli altri dispositivi e nome
ridato a uno nuovo (con la prova Plus di nuovo), link del cambio email che faceva entrare, account confermati senza
email sul server, amministratore per un'email non confermata, Team che continuava a pagare. Niente servizi veri."""
import os, sys, pathlib
os.environ.update(JACK_APERTO="1", OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="",
                  NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  BREVO_API_KEY="", RESEND_API_KEY="", STRIPE_SECRET_KEY="", JACK_PERSONALE="", AMMINISTRATORI="",
                  RENDER_EXTERNAL_URL="")
os.environ.setdefault("SECRET_KEY", "t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from app import auth, config, dispositivi, main, piani, team, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

def entra(email, password="password123"):
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": email, "password": password})
    return c

# ---------------------------------------------------------------- account eliminato
users.registra("mario", "mario@example.com", "password123", confermata=True)
telefono, pc = entra("mario@example.com"), entra("mario@example.com")
chk("dentro da due dispositivi", telefono.get("/api/whoami").status_code == 200 and pc.get("/api/whoami").status_code == 200)
r = pc.post("/api/elimina-account", json={"conferma": "ELIMINA", "password": "password123"})
chk("account eliminato", r.status_code == 200, r.text[:200])
chk("il telefono non e' piu' dentro", telefono.get("/api/whoami").status_code == 401)
chk("la sessione del nome eliminato non vale", auth.read_session(telefono.cookies.get(auth.COOKIE_NAME) or "") is None)
chk("il nome non torna libero", users.nome_da_email("mario@yahoo.it") != "mario", users.nome_da_email("mario@yahoo.it"))
users.registra(users.nome_da_email("mario@yahoo.it"), "mario@yahoo.it", "password123", confermata=True)
chk("chi si iscrive dopo non eredita le sessioni del vecchio", telefono.get("/api/whoami").status_code == 401)
chk("un nome mai eliminato resta libero", not dispositivi.nome_eliminato("luigi"))

# ---------------------------------------------------------------- link del cambio email
users.registra("lucia", "lucia@example.com", "password123", confermata=True)
token = users.nuova_conferma("lucia", "lucia.nuova@examle.com")  # scritta male: la riceve uno sconosciuto
sconosciuto = TestClient(main.app, follow_redirects=False)
r = sconosciuto.get(f"/conferma/{token}")
chk("aperto da chi non e' dentro, il link del cambio prima chiede", r.status_code == 200 and "Vuoi usare questa email per Jack?" in r.text
    and (users.ottieni_utente("lucia") or {}).get("email") == "lucia@example.com", r.status_code)
r = sconosciuto.post(f"/conferma/{token}/scelta", data={"scelta": "si"})
chk("il link del cambio non fa entrare", r.status_code == 303 and "email-cambiata" in r.headers.get("location", "")
    and sconosciuto.get("/api/whoami").status_code == 401, (r.status_code, r.headers.get("location")))
chk("l'email nuova risulta confermata", (users.ottieni_utente("lucia") or {}).get("email") == "lucia.nuova@examle.com")

# ---------------------------------------------------------------- servizio email spento sul server
config.SERVER_PUBBLICO = True
try:
    r = TestClient(main.app, follow_redirects=False).post("/registrati", data={
        "email": "nuovo@example.com", "password": "password123", "eta": "1", "accetto": "1", "termini": "1"})
    chk("sul server senza email non nasce un account confermato", r.status_code == 503 and not users.trova_da_email("nuovo@example.com"),
        (r.status_code, r.text[:200]))
finally:
    config.SERVER_PUBBLICO = False

# ---------------------------------------------------------------- amministratore per email
os.environ["AMMINISTRATORI"] = "capo@example.com"
users.registra("finto", "capo@example.com", "password123", confermata=False)
chk("un'email da amministratore non confermata non da' poteri", not piani.amministratore("finto"))
users.segna_email_confermata("finto")
chk("confermata si'", piani.amministratore("finto"))
os.environ["AMMINISTRATORI"] = ""

# ---------------------------------------------------------------- account solo Google: sessione vecchia
import time as _t
users.registra("gugo", "gugo@example.com", None, confermata=True)
vecchia = TestClient(main.app, follow_redirects=False)
vecchia.cookies.set(auth.COOKIE_NAME, auth.create_session_token("gugo", "x1", _t.time() - 3600))
r = vecchia.post("/api/memoria/cancella-tutto", json={})
chk("con una sessione vecchia senza password non si cancella la memoria", r.status_code == 401, (r.status_code, r.text[:120]))
r = vecchia.post("/api/due-passaggi/inizia", json={})
chk("...ne' si accendono i due passaggi", r.status_code == 401, (r.status_code, r.text[:120]))
fresca = TestClient(main.app, follow_redirects=False)
fresca.cookies.set(auth.COOKIE_NAME, auth.create_session_token("gugo", "x2"))
chk("appena entrato con Google si'", fresca.post("/api/memoria/cancella-tutto", json={}).status_code == 200)

# ---------------------------------------------------------------- Team dell'account eliminato
users.registra("titolare", "titolare@example.com", "password123", confermata=True)
t = team.crea("titolare", "Officina Rossi", "azienda", "ricambi")
tid = t["id"]
chk("Team creato", team.leggi(tid) is not None)
r = entra("titolare@example.com").post("/api/elimina-account", json={"conferma": "ELIMINA", "password": "password123"})
chk("account del titolare eliminato", r.status_code == 200, r.text[:200])
team._cache.pop(tid, None)
chk("il Team dell'ultima persona si chiude con i suoi dati", team.leggi(tid) is None and tid not in team.tutti_gli_id())

# ---------------------------------------------------------------- password dimenticata a raffica
from app import rotte_accesso
rotte_accesso._INVII_RESET.clear()
anon = TestClient(main.app, follow_redirects=False)
codici = [anon.post("/api/password-dimenticata", json={"email": f"x{i}@example.com"}).status_code for i in range(12)]
chk("password dimenticata: al massimo 10 richieste all'ora da una rete", codici[:10] == [200] * 10 and codici[10:] == [429, 429], codici)

# ---------------------------------------------------------------- connettori verso la rete interna
import asyncio, httpx
from app import connettori
async def _prova_rete():
    cli = httpx.AsyncClient(transport=connettori._SoloIndirizziPubblici(), timeout=5)
    bloccati = 0
    for u in ["http://127.0.0.1:9/", "http://169.254.169.254/latest/meta-data", "http://10.0.0.1/", "http://[::1]/"]:
        try:
            await cli.get(u)
        except httpx.ConnectError:
            bloccati += 1
    return bloccati
chk("sul server i connettori non arrivano alla rete interna", asyncio.run(_prova_rete()) == 4)

# ---------------------------------------------------------------- richieste enormi, logout da altri siti
async def _prova_limite(lunghezza, pezzi):
    inviati = []
    async def app_finta(scope, receive, send):
        while True:
            m = await receive()
            if not m.get("more_body"):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})
    coda = [{"type": "http.request", "body": p, "more_body": i < len(pezzi) - 1} for i, p in enumerate(pezzi)]
    async def receive():
        return coda.pop(0)
    async def send(m):
        inviati.append(m)
    intest = [(b"content-length", str(lunghezza).encode())] if lunghezza else []
    await main._LimiteCorpo(app_finta)({"type": "http", "headers": intest}, receive, send)
    return inviati[0]["status"]
grande = 101 * 1024 * 1024
chk("una richiesta oltre 100 MB si rifiuta subito", asyncio.run(_prova_limite(grande, [b"x"])) == 413)
chk("...anche senza lunghezza dichiarata", asyncio.run(_prova_limite(0, [b"x" * (51 * 1024 * 1024)] * 2)) == 413)
chk("le richieste normali passano", asyncio.run(_prova_limite(10, [b"x" * 10])) == 200)
users.registra("vera2", "vera2@example.com", "password123", confermata=True)
v = entra("vera2@example.com")
r = v.get("/logout", headers={"sec-fetch-site": "cross-site"})
chk("un altro sito non fa uscire", r.headers.get("location") == "/chat" and v.get("/api/whoami").status_code == 200)
for cosa in ("image", "iframe", "script", "empty", "audio"):
    r = v.get("/logout", headers={"sec-fetch-site": "same-origin", "sec-fetch-dest": cosa})
    chk(f"nemmeno una pagina di Jack con un «{cosa}» che punta li'", r.headers.get("location") == "/chat" and v.get("/api/whoami").status_code == 200)
r = v.get("/logout", headers={"sec-fetch-site": "same-origin", "sec-fetch-dest": "document"})
chk("da Jack si esce", r.headers.get("location") == "/")

# ---------------------------------------------------------------- PC collegati
from app import collegamento_pc, pc_strumenti, permessi_code
# Il PC rifa' il controllo da se': si finge che un comando innocuo sia vietato e si guarda che non parta.
vero_rischio = permessi_code.rischio_comando
permessi_code.rischio_comando = lambda testo: "vietato" if "segnaposto-vietato" in testo else vero_rischio(testo)
try:
    pc_strumenti.comando(pathlib.Path("."), "echo segnaposto-vietato")
    chk("sul PC i comandi vietati non partono anche se il server li manda", False)
except pc_strumenti.ErrorePC as exc:
    chk("sul PC i comandi vietati non partono anche se il server li manda", "Bloccato sul PC" in str(exc), str(exc))
finally:
    permessi_code.rischio_comando = vero_rischio
users.registra("pcuser", "pcuser@example.com", None, confermata=True)
codice = collegamento_pc.nuovo_codice("pcuser")
chk("il codice del PC vale", collegamento_pc.utente_da_codice(codice) == "pcuser")
asyncio.run(collegamento_pc.revoca_tutti("pcuser"))
chk("dopo «Esci da tutti» il codice del PC non vale piu' (anche senza password)", collegamento_pc.utente_da_codice(codice) is None)
chk("un codice nuovo si'", collegamento_pc.utente_da_codice(collegamento_pc.nuovo_codice("pcuser")) == "pcuser")

# ---------------------------------------------------------------- i nomi eliminati restano anche dopo un riavvio
from app import dispositivi
dispositivi.segna_eliminato("riavvio-prova")
dispositivi._eliminati[0] = 0.0
dispositivi._eliminati[1] = set()  # come un server appena ripartito
chk("i nomi eliminati si rileggono dal database dopo un riavvio", dispositivi.nome_eliminato("riavvio-prova"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
