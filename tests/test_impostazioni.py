"""Impostazioni rifatte: tono e usi, elimina account, esci da tutti, Google collegato,
configurazione del primo accesso."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="x", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="",
                             SUPPORTO_EMAIL="")  # Niente servizi e dati veri
import pathlib, sys, warnings
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import accesso_esterno, config, main, preferenze, storage, users, ai_router

assert not config.DATI_LOCALI
conti = {"ok": 0, "fail": 0}


def ver(cond, nome):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome)


def cliente():
    return TestClient(main.app, follow_redirects=False, base_url="https://testserver")


# --- Nuovo account: parte la configurazione guidata
c = cliente()
r = c.post("/registrati", data={"accetto": "1", "email": "anna@prova.it", "password": "segreta123"})
ver(r.status_code == 303, "registrazione")
w = c.get("/api/whoami").json()
# Ogni account nuovo parte con 7 giorni di Plus (la prova parte da sola).
ver(w["da_configurare"] is True and w["piano"] == "plus" and w["ha_password"] and not w["google"], "whoami del nuovo account")
c.patch("/api/preferenze", json={"nome_preferito": "Anna", "usi": ["studio"]})
fatta = c.post("/api/configurazione/fatta").json()
ver(fatta["ok"] and not c.get("/api/whoami").json()["da_configurare"], "configurazione segnata fatta")
conv = storage.ottieni_conversazione("anna", fatta["conversazione"])
msg = storage.tutti_messaggi(fatta["conversazione"])
ver(conv and conv["title"] == "Benvenuto in Jack" and len(msg) == 1 and msg[0]["role"] == "assistant", "Jack scrive il primo messaggio")
ver("Ciao Anna" in msg[0]["content"] and "**Studio**" in msg[0]["content"] and "Lavoro" not in msg[0]["content"], "messaggio col nome e gli usi")
ver(c.post("/api/configurazione/fatta").json()["conversazione"] is None, "il benvenuto non si ripete")

# --- Tono e usi
r = c.patch("/api/preferenze", json={"tono": "formale", "usi": ["studio", "lavoro", "studio"]})
ver(r.status_code == 200 and r.json()["preferenze"]["usi"] == ["studio", "lavoro"], "usi salvati senza doppioni")
ver(c.patch("/api/preferenze", json={"tono": "strano"}).status_code == 400, "tono non valido")
ver(c.patch("/api/preferenze", json={"usi": ["cucina"]}).status_code == 400, "uso non valido")
ver(preferenze.ottieni("nessuno")["usi"] == [] and preferenze.ottieni("nessuno")["tono"] == "", "predefiniti")

# --- Esci da tutti gli altri dispositivi
altro = cliente()
altro.post("/login", data={"username": "anna@prova.it", "password": "segreta123"})
c.post("/api/presenza", json={"secondi": 0}); altro.post("/api/presenza", json={"secondi": 0})
ver(len(c.get("/api/dispositivi").json()["dispositivi"]) == 2, "due dispositivi")
ver(c.post("/api/esci-ovunque").json()["scollegati"] == 1, "uno scollegato")
ver(altro.get("/api/whoami").status_code == 401 and c.get("/api/whoami").status_code == 200, "l'altro e' fuori, questo resta")

# --- Elimina account
conv = storage.crea_conversazione("anna")
ver(c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "no"}).status_code == 400, "serve la parola ELIMINA")
ver(c.post("/api/elimina-account", json={"password": "sbagliata", "conferma": "ELIMINA"}).status_code == 401, "password sbagliata")
r = c.post("/api/elimina-account", json={"password": "segreta123", "conferma": "elimina"})
ver(r.status_code == 200, "account eliminato")
ver(users.ottieni_utente("anna") is None, "utente sparito")
ver(storage.elenca_conversazioni("anna") == [], "chat sparite")
ver(preferenze.ottieni("anna")["tono"] == "" and not preferenze.interni("anna"), "preferenze sparite")
ver(c.get("/api/whoami").status_code == 401, "non si e' piu' dentro")
ver(c.post("/login", data={"username": "anna@prova.it", "password": "segreta123"}).status_code == 401, "non si rientra")

# --- Google: collegare e scollegare dalle impostazioni
config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-prova", "segreto"
identita = {"sub": "g-1", "email": "luca@gmail.com"}


async def finta_identita(request, fornitore, codice):
    return identita["sub"], identita["email"]
accesso_esterno.identita = finta_identita
stato = lambda r: parse_qs(urlparse(r.headers["location"]).query)["state"][0]


def collega(chi, password="segreta123"):
    """«Collega» in Impostazioni: la password, poi la pagina di Google."""
    return chi.get(chi.post("/api/collega-accesso", json={"fornitore": "google", "password": password}).json()["vai"])


c = cliente()
c.post("/registrati", data={"accetto": "1", "email": "luca@prova.it", "password": "segreta123"})
r = c.get("/auth/google/callback", params={"code": "x", "state": stato(collega(c))})
ver(r.headers["location"] == "/chat?account=google-collegato", "Google collegato dalle impostazioni")
ver(c.get("/api/whoami").json()["google"] and users.trova_da_accesso("google", "g-1")["username"] == "luca", "collegato all'account giusto")
ver(users.ottieni_utente("luca")["email"] == "luca@prova.it", "l'email dell'account non cambia")

# un altro account non puo' prendersi lo stesso Google
d = cliente()
d.post("/registrati", data={"accetto": "1", "email": "eva@prova.it", "password": "segreta123"})
r = d.get("/auth/google/callback", params={"code": "x", "state": stato(collega(d))})
ver(r.headers["location"] == "/chat?account=gia-collegato", "Google gia' usato da un altro")

# lo stato di "collega" non vale per un altro utente
st = stato(collega(c))
d.cookies.set(accesso_esterno.COOKIE_STATO, c.cookies.get(accesso_esterno.COOKIE_STATO))
r = d.get("/auth/google/callback", params={"code": "x", "state": st})
ver(r.headers["location"] == "/chat?account=non-riuscito", "collegamento rubato rifiutato")

ver(c.post("/api/scollega-google").json()["ok"] and not c.get("/api/whoami").json()["google"], "Google scollegato")

# account nato con Google: niente password, non si scollega
g = cliente()
identita.update(sub="g-2", email="nuovo@gmail.com")
r = g.get("/auth/google/callback", params={"code": "x", "state": stato(g.get("/auth/google"))})
nome = users.trova_da_accesso("google", "g-2")["username"]
w = g.get("/api/whoami").json()
ver(not w["ha_password"] and w["google"] and w["da_configurare"], "account Google: senza password, da configurare")
ver(g.post("/api/scollega-google").status_code == 400, "senza password Google non si scollega")
ver(g.post("/api/elimina-account", json={"conferma": "ELIMINA"}).status_code == 200 and users.ottieni_utente(nome) is None,
    "account Google eliminato senza password")

# --- Assistenza
config.SUPPORTO_EMAIL = "aiuto@jack.it"
ver(c.get("/api/whoami").json()["supporto_email"] == "aiuto@jack.it", "email dell'assistenza")

# --- Il prompt tiene conto di tono e usi
preferenze.imposta("luca", {"tono": "amichevole", "usi": ["programmazione"]})
p = preferenze.ottieni("luca")
ver(p["tono"] == "amichevole" and p["usi"] == ["programmazione"], "preferenze per il prompt")
src = pathlib.Path(ai_router.__file__).read_text(encoding="utf-8")
ver("dai del tu" in src and "preferenze.USI[u]" in src, "tono e usi entrano nelle istruzioni")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
