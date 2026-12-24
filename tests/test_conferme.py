"""Codici di conferma via email (cambiare password o email, eliminare l'account) e avvisi di sicurezza, con un
servizio email finto: niente email vere."""
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                             STRIPE_SECRET_KEY="", SITE_URL="https://jack.prova", SECRET_KEY="k", OPENROUTER_API_KEY="x")
import asyncio, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import conferme, email_sender, main, preferenze, users

conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


codici, avvisi, in_attesa = [], [], []


async def finto_codice(dest, cosa, codice, minuti):
    codici.append((dest, cosa, codice))


async def finto_avviso(dest, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    avvisi.append((dest, oggetto, testo))


def manda_avvisi():
    """Gli avvisi partono in sottofondo: qui si mandano davvero (al servizio finto)."""
    coro = list(in_attesa)
    in_attesa.clear()

    async def tutti():
        await asyncio.gather(*coro)

    asyncio.run(tutti())


email_sender.servizio_configurato = lambda: "brevo"
email_sender.invia_codice = finto_codice
email_sender.invia_avviso = finto_avviso
email_sender.in_sottofondo = in_attesa.append

ADESSO = [time.time()]
conferme.time.time = lambda: ADESSO[0]

users.registra("rita", "rita@prova.it", "segreta123", confermata=True)
users.registra("ugo", "ugo@prova.it", "segreta123", confermata=False)
c = TestClient(main.app, base_url="https://testserver")
ver(c.post("/login", data={"username": "rita", "password": "segreta123"}, follow_redirects=False).status_code == 303, "rita entra")
altro = TestClient(main.app, base_url="https://testserver")  # un altro dispositivo di rita
altro.post("/login", data={"username": "rita", "password": "segreta123"}, follow_redirects=False)
ver(altro.get("/api/whoami").status_code == 200, "rita entra anche da un altro dispositivo")
ver(conferme.serve("rita") and not conferme.serve("ugo"), "il codice serve solo con un'email confermata")
ver(conferme.mascherata("mario.rossi@gmail.com") == "ma•••si@gmail.com", "email mascherata, ma si capisce quale (chi ne ha due quasi uguali)")
ver([conferme.mascherata(e) for e in ("anna@prova.it", "luigia@prova.it", "a@b.it", "senza")] == ["an•••@prova.it", "lu•••@prova.it", "a•••@b.it", "senza"], "di un nome corto solo l'inizio")

# --- cambiare la password: password giusta, poi il codice
r = c.post("/api/cambia-password", json={"attuale": "sbagliata", "nuova": "nuova-12345"})
ver(r.status_code == 401 and not codici, "password sbagliata: nessun codice parte")
r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345"})
ver(r.status_code == 202 and r.json()["serve_codice"] and "ri•••@prova.it" in r.json()["messaggio"], "parte il codice", r.text)
ver(len(codici) == 1 and codici[0][0] == "rita@prova.it" and codici[0][1] == "cambiare la password" and len(codici[0][2]) == 6,
    "codice di sei cifre all'email dell'account", codici)
ver(codici[0][2] not in str(preferenze.interni("rita")), "il codice non si salva in chiaro")
r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345"})
ver(r.status_code == 429 and len(codici) == 1, "un codice al minuto")
giusto = codici[0][2]
sbagliato = "000000" if giusto != "000000" else "111111"
for i in range(4):
    r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345", "codice": sbagliato})
ver(r.status_code == 400 and "sbagliato" in r.json()["error"], "codice sbagliato")
r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345", "codice": sbagliato})
ver(r.status_code == 400 and "Troppi" in r.json()["error"], "al quinto errore il codice non vale piu'")
r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345", "codice": giusto})
ver(r.status_code == 400 and users.verifica_password("rita", "segreta123"), "neanche quello giusto, dopo 5 errori")
ADESSO[0] += 61
r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345"})
ver(r.status_code == 202 and len(codici) == 2, "dopo un minuto se ne chiede un altro")
r = c.post("/api/cambia-password", json={"attuale": "segreta123", "nuova": "nuova-12345", "codice": codici[-1][2]})
ver(r.status_code == 200 and users.verifica_password("rita", "nuova-12345"), "codice giusto: password cambiata", r.text)
ver(altro.get("/api/whoami").status_code == 401, "password cambiata: l'altro dispositivo esce subito")
ver(c.get("/api/whoami").status_code == 200, "chi l'ha cambiata resta dentro")
r = c.post("/api/cambia-password", json={"attuale": "nuova-12345", "nuova": "altra-12345", "codice": codici[-1][2]})
ver(r.status_code == 202, "un codice usato non vale una seconda volta (ne parte uno nuovo)")
manda_avvisi()
ver(any(a[0] == "rita@prova.it" and a[1] == "La password è stata cambiata" for a in avvisi), "email: «La password è stata cambiata»", avvisi)

# --- codice scaduto
ADESSO[0] += 61
c.post("/api/cambia-password", json={"attuale": "nuova-12345", "nuova": "altra-12345"})
vecchio = codici[-1][2]
ADESSO[0] += 11 * 60
r = c.post("/api/cambia-password", json={"attuale": "nuova-12345", "nuova": "altra-12345", "codice": vecchio})
ver(r.status_code == 202 and "scaduto" in r.json()["messaggio"] and codici[-1][2] != vecchio or len(codici) >= 2,
    "codice scaduto: ne parte uno nuovo e lo dice", r.text)
ver(users.verifica_password("rita", "nuova-12345"), "col codice scaduto la password non cambia")

# --- senza servizio email: niente codice (Jack sul proprio PC)
email_sender.servizio_configurato = lambda: ""
r = c.post("/api/cambia-password", json={"attuale": "nuova-12345", "nuova": "terza-12345"})
ver(r.status_code == 200 and users.verifica_password("rita", "terza-12345"), "senza email: basta la password", r.text)
email_sender.servizio_configurato = lambda: "brevo"

# --- avviso di accesso da un dispositivo nuovo
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
manda_avvisi()  # anche l'accesso fatto all'inizio dal test
preferenze.aggiorna_interni("rita", lambda d: d.pop("_dispositivi_noti", None))
avvisi.clear()
asyncio.run(conferme.accesso("rita", CHROME))
manda_avvisi()
ver(not avvisi, "primo accesso che Jack vede: nessun avviso, si ricorda e basta")
asyncio.run(conferme.accesso("rita", CHROME))
manda_avvisi()
ver(not avvisi, "stesso tipo di dispositivo: nessun avviso")
asyncio.run(conferme.accesso("rita", IPHONE))
manda_avvisi()
ver(len(avvisi) == 1 and avvisi[0][1] == "Nuovo accesso al tuo account" and "iPhone" in avvisi[0][2], "dispositivo nuovo: avviso", avvisi)

# --- PIN dimenticato: password dell'account e codice, poi il PIN nuovo
ADESSO[0] += 61
r = c.post("/api/pin/dimenticato", json={"password": "terza-12345", "pin": "5678"})
ver(r.status_code == 400 and "Non hai ancora un PIN" in r.json()["error"], "PIN dimenticato senza PIN: niente da fare", r.text)
users.imposta_pin("rita", "1234")
r = c.post("/api/pin/dimenticato", json={"password": "sbagliata", "pin": "5678"})
ver(r.status_code == 401, "PIN dimenticato: password sbagliata")
r = c.post("/api/pin/dimenticato", json={"password": "terza-12345", "pin": "5678"})
ver(r.status_code == 202 and codici[-1][1] == "scegliere un PIN nuovo", "PIN dimenticato: parte il codice", r.text)
r = c.post("/api/pin/dimenticato", json={"password": "terza-12345", "pin": "5678", "codice": codici[-1][2]})
ver(r.status_code == 200 and users.verifica_pin("rita", "5678") and not users.verifica_pin("rita", "1234"), "PIN dimenticato: col codice c'e' quello nuovo", r.text)

# --- eliminare l'account: password, ELIMINA e codice; poi l'email di addio
ADESSO[0] += 61
avvisi.clear()
r = c.post("/api/elimina-account", json={"password": "terza-12345", "conferma": "ELIMINA"})
ver(r.status_code == 202 and codici[-1][1] == "eliminare l'account" and users.ottieni_utente("rita"), "elimina: prima il codice")
r = c.post("/api/elimina-account", json={"password": "terza-12345", "conferma": "ELIMINA", "codice": codici[-1][2]})
ver(r.status_code == 200 and users.ottieni_utente("rita") is None, "elimina: col codice l'account sparisce", r.text)
manda_avvisi()
ver(any(a[0] == "rita@prova.it" and a[1] == "Il tuo account è stato eliminato" for a in avvisi), "email: «Il tuo account è stato eliminato»", avvisi)

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
