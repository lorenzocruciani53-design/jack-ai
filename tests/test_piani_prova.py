"""Piani: amministratori (AMMINISTRATORI), prova di Plus che parte da sola una volta sola, Jack Code e utilizzo giorno per giorno."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="")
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
chk("non admin: la prova di Plus parte da sola", not piani.amministratore("carla") and piani.piano_di("carla") == "plus")
chk("admin ha Jack Code", piani.ammette("capo", "jack_code"))
# Gli sviluppatori hanno tutto anche senza la variabile AMMINISTRATORI.
users.registra("lorenzo.cruciani", "l@prova.it", "segreta123", confermata=True)
users.registra("gianluca.neroni", "g@prova.it", "segreta123", confermata=True)
for sviluppatore in ("lorenzo.cruciani", "Gianluca.Neroni"):
    chk(f"sviluppatore {sviluppatore}: Max e Jack Code", piani.amministratore(sviluppatore) and piani.piano_di(sviluppatore) == "max" and piani.ammette(sviluppatore, "jack_code"))
_salvata = os.environ.pop("AMMINISTRATORI")
chk("sviluppatori anche senza AMMINISTRATORI", piani.piano_di("gianluca.neroni") == "max" and piani.piano_di("carla") == "plus")
os.environ["AMMINISTRATORI"] = _salvata
chk("admin e sviluppatori: nessuna prova salvata", not piani.prova("capo") and not piani.prova("lorenzo.cruciani"))
chk("nome inesistente: gratis e nessuna prova", piani.piano_di("fantasma") == "gratis" and not piani.prova("fantasma"))

capo, carla, dino = TestClient(main.app), TestClient(main.app), TestClient(main.app)
for c, u in ((capo, "capo"), (carla, "carla"), (dino, "dino")):
    chk(f"login {u}", c.post("/login", data={"username": u, "password": "segreta123"}).status_code == 200)
w = capo.get("/api/whoami").json()
chk("whoami admin", w["amministratore"] and w["piano"] == "max" and w["jack_code"], w)
w = dino.get("/api/whoami").json()
chk("whoami account nuovo: gia' in prova Plus con Jack Code", not w["amministratore"] and w["piano"] == "plus" and w["jack_code"]
    and w["prova"]["piano"] == "plus" and w["giorni_prova"] == 7, w)
fino = datetime.fromisoformat(w["prova"]["fino"])
chk("dura 7 giorni", timedelta(days=6, hours=23) < fino - datetime.now(timezone.utc) <= timedelta(days=7))
chk("non riparte a ogni richiesta", dino.get("/api/whoami").json()["prova"] == w["prova"])
chk("progetto di codice in prova", carla.post("/api/projects", json={"name": "x", "tipo": "codice"}).status_code == 200)
r = carla.post("/api/prova", json={})
chk("prova una volta sola", r.status_code == 400 and "già" in r.json()["error"], r.text)
chk("admin non fa la prova", capo.post("/api/prova", json={}).status_code == 400)

# Prova scaduta: si torna a Gratis, e non si rifa', ne' da sola ne' a mano.
preferenze.aggiorna_interni("carla", lambda d: d["_prova"].__setitem__("fino", (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()))
chk("prova finita -> gratis", piani.piano_di("carla") == "gratis" and not piani.ammette("carla", "jack_code"))
w = carla.get("/api/whoami").json()
chk("whoami a prova finita: gratis, prova ricordata", w["piano"] == "gratis" and not w["jack_code"] and w["prova"], w)
chk("gratis non ha Jack Code", carla.post("/api/projects", json={"name": "y", "tipo": "codice"}).status_code == 402)
chk("prova finita: niente seconda prova", carla.post("/api/prova", json={}).status_code == 400)
chk("prova finita: non riparte da sola", piani.piano_di("carla") == "gratis")
chk("senza login", TestClient(main.app).post("/api/prova", json={}).status_code == 401)

# Tante richieste insieme sullo stesso account nuovo: una prova sola.
import threading
users.registra("elio", "elio@prova.it", "segreta123", confermata=True)
esiti = []
fili = [threading.Thread(target=lambda: esiti.append(piani.piano_di("elio"))) for _ in range(8)]
[f.start() for f in fili]; [f.join() for f in fili]
iniziata = piani.prova("elio")["iniziata"]
chk("in parallelo: tutti plus, una prova sola", esiti == ["plus"] * 8 and piani.prova("elio")["iniziata"] == iniziata)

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
