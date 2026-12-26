"""Gli attrezzi di chi gestisce Jack (app/gestione.py): utenti, azioni d'aiuto col registro, segnalazioni lette, stato del server.
Dal 26/12/2026 si usano solo dal codice: nell'app e sul server la pagina Gestione non c'e' piu', per nessuno."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="",
                             SUPPORTO_EMAIL="", AMMINISTRATORI="capo@prova.it")  # Niente servizi e dati veri
import asyncio, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import due_passaggi, email_sender, gestione, main, segnalazioni, users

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
due_passaggi.conferma(nome_capo, due_passaggi._codice(due_passaggi.inizia(nome_capo)[0], int(time.time() // 30)))

# --- La pagina non c'e' piu': nemmeno per chi gestisce Jack
for url in ("panoramica", "servizi-ai", "controlli", "utenti", f"utenti/{nome_mario}", "segnalazioni"):
    ver(capo.get(f"/api/gestione/{url}").status_code == 404 and mario.get(f"/api/gestione/{url}").status_code == 404, f"l'indirizzo non c'e' piu': {url}")
ver(capo.post(f"/api/gestione/utenti/{nome_mario}/azione", json={"azione": "sospendi"}).status_code in (404, 405)
    and not users.e_bloccato(users.ottieni_utente(nome_mario)), "e nessuna azione si fa dal sito")
statici = pathlib.Path(main.__file__).resolve().parent.parent / "static"
ver(not any(x in (statici / n).read_text(encoding="utf-8") for n in ("impostazioni.js", "novita.js", "stile-impostazioni.css") for x in ("sezioneGestione", '"gestione"', "/api/gestione", "gest-")),
    "niente Gestione nelle Impostazioni e nel giro delle novita'")


def agisci(username, azione):
    """(True, com'e' andata) o (False, perche' no)."""
    try:
        return True, asyncio.run(gestione.agisci(nome_capo, username, azione, "https://testserver"))
    except ValueError as exc:
        return False, str(exc)


# --- Panoramica e stato del server
p = {"numeri": gestione.numeri(), "servizi": gestione.servizi()}
ver(p["numeri"]["utenti"] == 2 and p["numeri"]["nuovi_7_giorni"] == 2, "numeri degli account")
servizi = {s["nome"]: s for s in p["servizi"]}
ver(not servizi["Invio email"]["acceso"] and "BREVO_API_KEY" in servizi["Invio email"]["chiavi"], "invio email spento, con le chiavi da mettere")
ver(all("valore" not in s and "sk_" not in s["chiavi"] for s in p["servizi"]), "nessuna chiave mostrata, solo i nomi")

# --- Cerca e scheda
ver([u["username"] for u in gestione.cerca("mario")] == [nome_mario], "cerca per email")
ver(len(gestione.cerca("")) == 2, "senza testo: i piu' recenti")
s = gestione.scheda(nome_mario)
ver(s["email"] == "mario.rossi@prova.it" and s["accesso"] == ["password"] and not s["sospeso"], "scheda dell'utente")
ver(not any(k in str(s) for k in ("password_hash", "pin_hash", "reset_token")), "la scheda non mostra segreti")
ver(gestione.scheda("nessuno") is None, "utente inesistente")

# --- Azioni
r = agisci(nome_mario, "link-password")
ver(r[0] is False and "email" in r[1].lower(), "link: senza invio email lo dice")
mandate = []


async def manda(dest, link):
    mandate.append((dest, link))

email_sender.invia_email_reset = manda
email_sender.servizio_configurato = lambda: "brevo"
r = agisci(nome_mario, "link-password")
ver(r[0] and mandate and mandate[0][0] == "mario.rossi@prova.it" and "/reset-password/" in mandate[0][1], "link per la password mandato")
ver(mario.get("/api/whoami").status_code == 200, "mario ancora dentro")
r = agisci(nome_mario, "sospendi")
ver(r[0] and "sospeso" in r[1], "account sospeso")
ver(mario.get("/api/whoami").status_code == 401, "sospeso: scollegato subito")
nuovo = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
r = nuovo.post("/accedi", data={"email": "mario.rossi@prova.it", "password": "segreta123"})
ver(nuovo.get("/api/whoami").status_code == 401, "sospeso: non rientra")
ver(agisci(nome_mario, "riattiva")[0]
    and not users.e_bloccato(users.ottieni_utente(nome_mario)), "riattivato")
ver(agisci(nome_mario, "togli-due-passaggi")[0] is False, "due passaggi gia' spenti: lo dice")
ver(agisci(nome_capo, "sospendi")[0] is False, "non si sospende da solo")
ver(agisci(nome_capo, "togli-due-passaggi")[0] is False and due_passaggi.attivo(nome_capo),
    "la sua verifica non se la toglie da qui: dalle impostazioni, con la password e un codice")
ver(agisci(nome_mario, "elimina")[0] is False, "azione sconosciuta")
registro = gestione.scheda(nome_mario)["registro"]
ver([v["azione"] for v in registro][:3] == ["Account riattivato", "Account sospeso", "Mandato il link per una nuova password"]
    and all(v["chi"] == nome_capo for v in registro), "registro: chi, cosa, quando")

# --- Segnalazioni
segnalazioni.invia(nome_mario, "idea", "Vorrei la modalità guida")
segnalazioni.invia(nome_mario, "problema", "Le notifiche non arrivano")
elenco = gestione.segnalazioni_con_lette(nome_capo)
ver(len(elenco) == 2 and not any(s["letta"] for s in elenco), "segnalazioni da leggere")
ver([s["tipo"] for s in gestione.segnalazioni_con_lette(nome_capo, "idea")] == ["idea"], "filtro per tipo")
gestione.segna_letta(nome_capo, elenco[0]['id'], True)
ver([s["letta"] for s in gestione.segnalazioni_con_lette(nome_capo)] == [True, False], "segnata letta")
ver(len(gestione.scheda(nome_mario)["segnalazioni"]) == 2, "le segnalazioni nella scheda dell'utente")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
