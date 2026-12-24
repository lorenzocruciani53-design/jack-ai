"""Copia settimanale dei propri dati per email (app/backup.py): si accende solo con un'email confermata e il
servizio email attivo, la prima copia parte subito, poi una a settimana; dentro c'e' lo zip coi propri dati e
mai le chat protette dal PIN; «Scarica i miei dati» da' lo stesso contenuto. Email finte: niente parte davvero."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="",
                  JACK_SFONDO="", AMMINISTRATORI="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, io, json, pathlib, sys, time, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from fastapi.testclient import TestClient
from app import backup, email_limiti, email_sender, main, preferenze, registro, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

mandate = []
async def finta(dest, oggetto, corpo, allegati=None):
    mandate.append((dest, oggetto, allegati))
email_sender.invia_email = finta

users.registra("elena.prova", "elena@example.com", "password123", confermata=True)
users.registra("fabio.prova", "fabio@example.com", "password123", confermata=False)
c = TestClient(main.app)
c.post("/login", data={"username": "elena.prova", "password": "password123"})
chk("senza servizio email l'interruttore non c'e'", c.get("/api/preferenze").json()["backup_disponibile"] is False)
r = c.patch("/api/preferenze", json={"backup_settimanale": True})
chk("e non si accende", r.status_code == 400 and "email" in r.json()["error"], r.json())

os.environ["BREVO_API_KEY"], os.environ["EMAIL_MITTENTE"] = "finta", "jack@example.com"
chk("con il servizio email c'e'", c.get("/api/preferenze").json()["backup_disponibile"] is True)
conv = storage.crea_conversazione("elena.prova", None)["id"]
storage.salva_messaggio(conv, "user", "la mia ricetta segreta")
segreta = storage.crea_conversazione("elena.prova", None)["id"]
storage.salva_messaggio(segreta, "user", "PIN-segreto-123")
storage.aggiorna_conversazione("elena.prova", segreta, {"locked": True})
registro.aggiungi("elena.prova", [{"categoria": "spese", "descrizione": "pane", "valore": 2}])

with TestClient(main.app) as c2:  # con l'avvio dell'app: il ciclo gira davvero (ma aspetta 5 minuti)
    c2.post("/login", data={"username": "elena.prova", "password": "password123"})
    r = c2.patch("/api/preferenze", json={"backup_settimanale": True})
    chk("si accende", r.status_code == 200 and r.json()["preferenze"]["backup_settimanale"] is True, r.json())
    for _ in range(50):
        if mandate and preferenze.interni("elena.prova").get("_backup_inviato"): break   # partita e segnata: spegnendo in mezzo, la seconda partiva subito
        time.sleep(0.1)
chk("la prima copia parte subito, all'email dell'account", len(mandate) == 1 and mandate[0][0] == "elena@example.com", mandate)
nome, dati = mandate[0][2][0]
contenuto = zipfile.ZipFile(io.BytesIO(dati)).read(zipfile.ZipFile(io.BytesIO(dati)).namelist()[0]).decode()
j = json.loads(contenuto)
chk("zip con i propri dati (chat e registro)", nome.endswith(".zip") and "ricetta segreta" in contenuto
    and j["registro"][0]["descrizione"] == "pane", nome)
protette = storage.conv_bloccate("elena.prova")
chk("le chat protette dal PIN non partono", segreta in protette and "PIN-segreto-123" not in contenuto
    and j["conversazioni_protette_escluse"] == 1, j["conversazioni_protette_escluse"])
chk("una settimana dopo, non prima", asyncio.run(backup.giro()) == 0 and len(mandate) == 1)
preferenze.aggiorna_interni("elena.prova", lambda d: d.update(_backup_inviato=int(time.time()) - 8 * 24 * 3600))
chk("dopo una settimana ne parte un'altra", asyncio.run(backup.giro()) == 1 and len(mandate) == 2)
chk("solo chi l'ha accesa", preferenze.utenti_con("backup_settimanale") == ["elena.prova"])

# Finite le email del giorno: non si leggono i dati di nessuno per niente, e quando tornano partono tutte.
users.registra("gina.prova", "gina@example.com", "password123", confermata=True)
preferenze.imposta("gina.prova", {"backup_settimanale": True})
preferenze.aggiorna_interni("elena.prova", lambda d: d.update(_backup_inviato=int(time.time()) - 8 * 24 * 3600))
n, letti, guardati, vero_zip, vero_tocca = 0, [], [], backup.zip_di, backup._tocca
backup.zip_di = lambda user: letti.append(user) or vero_zip(user)
backup._tocca = lambda user: guardati.append(user) or vero_tocca(user)
while email_limiti.c_e("comodo", f"altro{n}@example.com"):
    with email_limiti.posto("comodo", f"altro{n}@example.com"):
        n += 1
chk("finite per tutti: nessuna copia, nessun dato letto, e ci si ferma alla prima", asyncio.run(backup.giro()) == 0 and not letti
    and len(guardati) == 1 and len(mandate) == 2, (n, letti, guardati, len(mandate)))
email_limiti.azzera()
chk("quando tornano partono tutte e due", asyncio.run(backup.giro()) == 2 and sorted(letti) == ["elena.prova", "gina.prova"]
    and sorted(m[0] for m in mandate[2:]) == ["elena@example.com", "gina@example.com"], (letti, mandate))
preferenze.imposta("gina.prova", {"backup_settimanale": False})
backup.zip_di, backup._tocca = vero_zip, vero_tocca

c3 = TestClient(main.app)
c3.post("/login", data={"username": "fabio.prova", "password": "password123"})
chk("senza email confermata non si accende", c3.patch("/api/preferenze", json={"backup_settimanale": True}).status_code in (400, 401, 403))
esportati = c.get("/api/esporta").json()
chk("«Scarica i miei dati» funziona come prima (con registro)", esportati["account"]["utente"] == "elena.prova"
    and esportati["registro"][0]["descrizione"] == "pane" and esportati["conversazioni"])
c.patch("/api/preferenze", json={"backup_settimanale": False})
chk("spento: non parte piu'", preferenze.utenti_con("backup_settimanale") == [])
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
