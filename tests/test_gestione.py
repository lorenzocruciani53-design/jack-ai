"""Gestione: solo per chi gestisce Jack; utenti, azioni d'aiuto col registro, segnalazioni lette, stato del server."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="",
                             SUPPORTO_EMAIL="", AMMINISTRATORI="capo@prova.it")  # Niente servizi e dati veri
import pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import due_passaggi, email_sender, main, segnalazioni, users

conti = {"ok": 0, "fail": 0}


def ver(cond, nome):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome)


def cliente(email):
    c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    ver(c.post("/registrati", data={"accetto": "1", "email": email, "password": "segreta123"}).status_code == 303, f"registrazione {email}")
    return c, c.get("/api/whoami").json()["username"]


capo, nome_capo = cliente("capo@prova.it")
mario, nome_mario = cliente("mario.rossi@prova.it")
ver(capo.get("/api/whoami").json()["amministratore"] and not mario.get("/api/whoami").json()["amministratore"], "chi gestisce e chi no")
due_passaggi.conferma(nome_capo, due_passaggi._codice(due_passaggi.inizia(nome_capo)[0], int(time.time() // 30)))  # senza, la Gestione non si apre

# --- Solo chi gestisce
for url in ("/api/gestione/panoramica", "/api/gestione/utenti", f"/api/gestione/utenti/{nome_capo}", "/api/gestione/segnalazioni"):
    ver(mario.get(url).status_code == 403, f"utente normale respinto: {url}")
ver(mario.post(f"/api/gestione/utenti/{nome_capo}/azione", json={"azione": "sospendi"}).status_code == 403, "utente normale non sospende nessuno")

# --- Panoramica e stato del server
p = capo.get("/api/gestione/panoramica").json()
ver(p["numeri"]["utenti"] == 2 and p["numeri"]["nuovi_7_giorni"] == 2, "numeri degli account")
servizi = {s["nome"]: s for s in p["servizi"]}
ver(not servizi["Invio email"]["acceso"] and "BREVO_API_KEY" in servizi["Invio email"]["chiavi"], "invio email spento, con le chiavi da mettere")
ver(all("valore" not in s and "sk_" not in s["chiavi"] for s in p["servizi"]), "nessuna chiave mostrata, solo i nomi")

# --- Cerca e scheda
ver([u["username"] for u in capo.get("/api/gestione/utenti", params={"q": "mario"}).json()["utenti"]] == [nome_mario], "cerca per email")
ver(len(capo.get("/api/gestione/utenti").json()["utenti"]) == 2, "senza testo: i piu' recenti")
s = capo.get(f"/api/gestione/utenti/{nome_mario}").json()
ver(s["email"] == "mario.rossi@prova.it" and s["accesso"] == ["password"] and not s["sospeso"], "scheda dell'utente")
ver(not any(k in str(s) for k in ("password_hash", "pin_hash", "reset_token")), "la scheda non mostra segreti")
ver(capo.get("/api/gestione/utenti/nessuno").status_code == 404, "utente inesistente")

# --- Azioni
r = capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "link-password"})
ver(r.status_code == 400 and "email" in r.json()["error"].lower(), "link: senza invio email lo dice")
mandate = []


async def manda(dest, link):
    mandate.append((dest, link))

email_sender.invia_email_reset = manda
email_sender.servizio_configurato = lambda: "brevo"
r = capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "link-password"})
ver(r.status_code == 200 and mandate and mandate[0][0] == "mario.rossi@prova.it" and "/reset-password/" in mandate[0][1], "link per la password mandato")
ver(mario.get("/api/whoami").status_code == 200, "mario ancora dentro")
r = capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "sospendi"})
ver(r.status_code == 200 and "sospeso" in r.json()["esito"], "account sospeso")
ver(mario.get("/api/whoami").status_code == 401, "sospeso: scollegato subito")
nuovo = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
r = nuovo.post("/accedi", data={"email": "mario.rossi@prova.it", "password": "segreta123"})
ver(nuovo.get("/api/whoami").status_code == 401, "sospeso: non rientra")
ver(capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "riattiva"}).status_code == 200
    and not users.e_bloccato(users.ottieni_utente(nome_mario)), "riattivato")
ver(capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "togli-due-passaggi"}).status_code == 400, "due passaggi gia' spenti: lo dice")
ver(capo.post(f"/api/gestione/utenti/{nome_capo}/azione", json={"azione": "sospendi"}).status_code == 400, "non si sospende da solo")
ver(capo.post(f"/api/gestione/utenti/{nome_capo}/azione", json={"azione": "togli-due-passaggi"}).status_code == 400 and due_passaggi.attivo(nome_capo),
    "la sua verifica non se la toglie da qui: dalle impostazioni, con la password e un codice")
ver(capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "elimina"}).status_code == 400, "azione sconosciuta")
registro = capo.get(f"/api/gestione/utenti/{nome_mario}").json()["registro"]
ver([v["azione"] for v in registro][:3] == ["Account riattivato", "Account sospeso", "Mandato il link per una nuova password"]
    and all(v["chi"] == nome_capo for v in registro), "registro: chi, cosa, quando")

# --- Segnalazioni
segnalazioni.invia(nome_mario, "idea", "Vorrei la modalità guida")
segnalazioni.invia(nome_mario, "problema", "Le notifiche non arrivano")
elenco = capo.get("/api/gestione/segnalazioni").json()["segnalazioni"]
ver(len(elenco) == 2 and not any(s["letta"] for s in elenco), "segnalazioni da leggere")
ver([s["tipo"] for s in capo.get("/api/gestione/segnalazioni", params={"tipo": "idea"}).json()["segnalazioni"]] == ["idea"], "filtro per tipo")
capo.post(f"/api/gestione/segnalazioni/{elenco[0]['id']}", json={"letta": True})
ver([s["letta"] for s in capo.get("/api/gestione/segnalazioni").json()["segnalazioni"]] == [True, False], "segnata letta")
ver(len(capo.get(f"/api/gestione/utenti/{nome_mario}").json()["segnalazioni"]) == 2, "le segnalazioni nella scheda dell'utente")

js = (pathlib.Path(main.__file__).resolve().parent.parent / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver('id: "gestione"' in js and "soloGestori" in js and "aggiornaVociGestori" in js, "voce Gestione solo per chi gestisce")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
