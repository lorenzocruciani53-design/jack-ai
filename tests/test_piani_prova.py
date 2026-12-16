"""Piani: amministratori (AMMINISTRATORI), prova gratuita di Plus una volta sola, Jack Code e utilizzo giorno per giorno."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="")
os.environ["AMMINISTRATORI"] = "Capo@Prova.it, vice"
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app import main, users, piani, preferenze, storage

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

users.registra("capo", "capo@prova.it", "segreta123", confermata=True)
users.registra("vice", "vice@prova.it", "segreta123", confermata=True)
users.registra("carla", "carla@prova.it", "segreta123", confermata=True)
users.registra("dino", "dino@prova.it", "segreta123", confermata=True)

chk("admin per email (maiuscole indifferenti)", piani.amministratore("capo") and piani.piano_di("capo") == "max")
chk("admin per nome utente", piani.amministratore("vice") and piani.piano_di("vice") == "max")
chk("non admin", not piani.amministratore("carla") and piani.piano_di("carla") == "gratis")
chk("admin ha Jack Code", piani.ammette("capo", "jack_code"))
# Gli sviluppatori hanno tutto anche senza la variabile AMMINISTRATORI.
users.registra("lorenzo.cruciani", "l@prova.it", "segreta123", confermata=True)
users.registra("gianluca.neroni", "g@prova.it", "segreta123", confermata=True)
for sviluppatore in ("lorenzo.cruciani", "Gianluca.Neroni"):
    chk(f"sviluppatore {sviluppatore}: Max e Jack Code", piani.amministratore(sviluppatore) and piani.piano_di(sviluppatore) == "max" and piani.ammette(sviluppatore, "jack_code"))
_salvata = os.environ.pop("AMMINISTRATORI")
chk("sviluppatori anche senza AMMINISTRATORI", piani.piano_di("gianluca.neroni") == "max" and piani.piano_di("carla") == "gratis")
os.environ["AMMINISTRATORI"] = _salvata
chk("gratis non ha Jack Code", not piani.ammette("carla", "jack_code"))

capo, carla, dino = TestClient(main.app), TestClient(main.app), TestClient(main.app)
for c, u in ((capo, "capo"), (carla, "carla"), (dino, "dino")):
    chk(f"login {u}", c.post("/login", data={"username": u, "password": "segreta123"}).status_code == 200)
w = capo.get("/api/whoami").json()
chk("whoami admin", w["amministratore"] and w["piano"] == "max" and w["jack_code"], w)
w = carla.get("/api/whoami").json()
chk("whoami gratis", not w["amministratore"] and w["piano"] == "gratis" and not w["jack_code"] and w["prova"] is None and w["giorni_prova"] == 7, w)
chk("progetto di codice rifiutato senza piano", carla.post("/api/projects", json={"name": "x", "tipo": "codice"}).status_code == 402)

r = carla.post("/api/prova", json={})
chk("prova avviata", r.status_code == 200 and r.json()["piano"] == "plus", r.text)
w = carla.get("/api/whoami").json()
chk("in prova: plus e Jack Code", w["piano"] == "plus" and w["jack_code"] and w["prova"]["piano"] == "plus", w)
fino = datetime.fromisoformat(w["prova"]["fino"])
chk("dura 7 giorni", timedelta(days=6, hours=23) < fino - datetime.now(timezone.utc) <= timedelta(days=7))
chk("progetto di codice in prova", carla.post("/api/projects", json={"name": "x", "tipo": "codice"}).status_code == 200)
r = carla.post("/api/prova", json={})
chk("prova una volta sola", r.status_code == 400 and "già" in r.json()["error"], r.text)
chk("admin non fa la prova", capo.post("/api/prova", json={}).status_code == 400)

# Prova scaduta: si torna a Gratis, e non si rifa'.
preferenze.aggiorna_interni("carla", lambda d: d["_prova"].__setitem__("fino", (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()))
chk("prova finita -> gratis", piani.piano_di("carla") == "gratis" and not piani.ammette("carla", "jack_code"))
chk("prova finita: niente seconda prova", carla.post("/api/prova", json={}).status_code == 400)
chk("senza login", TestClient(main.app).post("/api/prova", json={}).status_code == 401)

# Utilizzo: messaggi e titoli delle chat per giorno, senza le chat bloccate.
conv = dino.post("/api/conversations", json={}).json()["id"]
storage.rinomina_conversazione("dino", conv, "Ricetta del pane")
storage.salva_messaggio(conv, "user", "ciao")
storage.salva_messaggio(conv, "assistant", "ciao!")
storage.salva_messaggio(conv, "user", "e poi?")
segreta = dino.post("/api/conversations", json={}).json()["id"]
storage.rinomina_conversazione("dino", segreta, "Regalo segreto")
storage.salva_messaggio(segreta, "user", "shh")
storage.aggiorna_conversazione("dino", segreta, {"locked": True})
u = dino.get("/api/mio-utilizzo").json()["uso"]
oggi = u["giorni"][-1]
chk("30 giorni", len(u["giorni"]) == 30)
chk("titolo della chat", "Ricetta del pane" in oggi["chat"], oggi)
chk("chat bloccata senza titolo", "Regalo segreto" not in oggi["chat"] and oggi["messaggi"] == 3, oggi)  # 2 nella chat del pane + 1 in quella bloccata
chk("carla non vede le chat di dino", "Ricetta del pane" not in str(carla.get("/api/mio-utilizzo").json()))

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
