"""Assistenza: controllo dell'account, domande scritte all'AI (finta) coi bottoni, segnalazioni anche per email."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="",
                             SUPPORTO_EMAIL="", SEGNALAZIONI_EMAIL="")  # Niente servizi e dati veri
import pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import ai_router, assistenza, config, email_sender, main, preferenze, segnalazioni, users

conti = {"ok": 0, "fail": 0}


def ver(cond, nome):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome)


c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
ver(c.get("/api/assistenza/controllo").status_code == 401, "controllo: serve l'accesso")
r = c.post("/registrati", data={"accetto": "1", "email": "bea@prova.it", "password": "segreta123"})
ver(r.status_code == 303, "registrazione")
nome = c.get("/api/whoami").json()["username"]

# --- Controllo dell'account
problemi = c.get("/api/assistenza/controllo").json()["problemi"]
ver(any(p["azione"] == "due-passaggi" and p["livello"] == "consiglio" for p in problemi), "consiglia la verifica in due passaggi")
ver(not any(p["livello"] == "urgente" for p in problemi), "account nuovo: niente di urgente")
q = assistenza._quadro(nome)
q["profilo"] = {**q["profilo"], "email": None}
q["pagamenti"] = {"abbonamento": {"piano": "plus", "insoluto": True, "insoluto_fino": "25/12/2026"}}
trovati = assistenza.controllo(nome, q)
ver(trovati[0]["azione"] == "pagamento-fallito" and trovati[0]["livello"] == "urgente", "pagamento non riuscito: per primo")
ver(any(p["azione"] == "cambia-email" and p["livello"] == "urgente" for p in trovati), "senza email: urgente")
stato = assistenza._stato_testo(nome, q, trovati)
ver("PAGAMENTO NON RIUSCITO" in stato and "Email collegata: no" in stato, "lo stato per l'AI dice cosa non va")

# --- Bottoni nella risposta dell'AI
testo, ids = assistenza.leggi_bottoni("Ti mando il link.\nBOTTONI: password-dimenticata, inventato, `due-passaggi`", {"password-dimenticata", "due-passaggi"})
ver(testo == "Ti mando il link." and ids == ["password-dimenticata", "due-passaggi"], "bottoni letti, quelli inventati scartati")
ver(assistenza.leggi_bottoni("Niente bottoni.", {"x"}) == ("Niente bottoni.", []), "risposta senza bottoni")
ver(assistenza._pulisci_risposta("<think>ragiono</think> Ciao") == "Ciao", "niente pensieri grezzi")

# --- Domanda scritta: modello finto, mai quello vero
visti = {}


async def finto(messaggi):
    visti["sistema"] = messaggi[0]["content"]
    visti["ultima"] = messaggi[-1]["content"]
    return "Puoi accenderla in **Privacy e sicurezza**.\nBOTTONI: due-passaggi"

ai_router.chiamata_di_servizio = finto
bottoni = [{"id": "due-passaggi", "domanda": "Verifica in due passaggi"}, {"id": "elimina", "domanda": "Eliminare l'account"}]
r = c.post("/api/assistenza/chiedi", json={"domanda": "come proteggo meglio l'account?", "storia": [{"chi": "tu", "testo": "ciao"}], "bottoni": bottoni}).json()
ver(r["risposta"].startswith("Puoi accenderla") and r["azioni"] == ["due-passaggi"], "risposta dell'AI coi suoi bottoni")
ver("Privacy e sicurezza" in visti["sistema"] and "Verifica in due passaggi: spenta" in visti["sistema"] and "- elimina:" in visti["sistema"],
    "l'AI conosce impostazioni, stato dell'account e bottoni")
ver(visti["ultima"] == "come proteggo meglio l'account?", "la domanda arriva per ultima")

# --- Nelle altre lingue (1/1/2027): la risposta nasce in italiano e arriva tradotta, coi pulsanti coi nomi che vede
giri = []
ITALIANA = "Vai in **Privacy e sicurezza** e tocca «Scarica i miei dati»: il file arriva entro 10 minuti.\nBOTTONI: due-passaggi"


def con_traduzioni(*traduzioni):
    giri.clear()

    async def ai(messaggi):
        giri.append(messaggi)
        return ITALIANA if len(giri) == 1 else traduzioni[len(giri) - 2]
    ai_router.chiamata_di_servizio = ai


def chiede(domanda, **prefs):
    vere = preferenze.ottieni
    preferenze.ottieni = lambda u: {**vere(u), **prefs}
    try:
        return c.post("/api/assistenza/chiedi", json={"domanda": domanda, "bottoni": bottoni}).json()
    finally:
        preferenze.ottieni = vere


INGLESE = "Go to **Privacy & Security** and tap «Download my data»: the file arrives within 10 minutes."
con_traduzioni(INGLESE)
r = chiede("How do I download my data?", lingua_app="en")
ver(r == {"risposta": INGLESE, "azioni": ["due-passaggi"]} and len(giri) == 2, "domanda in inglese: risposta in inglese, coi bottoni")
ver("in inglese" in giri[1][0]["content"] and "Privacy e sicurezza = Privacy & Security" in giri[1][0]["content"] and "Scarica i miei dati = Download my data" in giri[1][0]["content"],
    "il traduttore ha i nomi veri dei pulsanti")
con_traduzioni("Vai in Privacy e poi tocca il pulsante: il file arriva entro 10 minuti.", INGLESE)
ver(chiede("How do I download my data?", lingua_app="en")["risposta"] == INGLESE and len(giri) == 3, "traduzione rimasta in italiano: si rifà una volta")
con_traduzioni("The file arrives within 30 minutes, just go to your settings and download it.", INGLESE)
ver(chiede("How do I download my data?", lingua_app="en")["risposta"] == INGLESE, "un numero cambiato: si rifà")
con_traduzioni("Here is the translation following your instructions:\n\n" + INGLESE)
ver(chiede("How do I download my data?", lingua_app="en")["risposta"] == INGLESE, "via «Here is the translation»")
con_traduzioni("", "")
ver(chiede("How do I download my data?", lingua_app="en")["risposta"].startswith("Vai in"), "il traduttore non risponde: meglio in italiano che niente")
con_traduzioni(INGLESE)
chiede("How do I download my data?")
ver("La sua app è in italiano" in giri[1][0]["content"], "scrive in inglese con l'app in italiano: i pulsanti restano come li vede")
con_traduzioni("Wejdź w **Prywatność** i pobierz plik: przyjdzie w 10 minut.")
ver(chiede("Jak pobrać moje dane?", lingua_app="pl")["risposta"].startswith("Wejdź") and "in polacco" in giri[1][0]["content"], "polacco")
con_traduzioni()
ver(chiede("Come scarico i miei dati?", lingua_app="en")["risposta"].startswith("Vai in") and len(giri) == 1, "app in inglese, ma scrive in italiano: in italiano")
con_traduzioni()
ver(chiede("come scarico i dati")["risposta"] and giri[-1][-1]["content"] == "come scarico i dati", "in italiano resta tutto com'era")
ver(assistenza._in_che_lingua(nome, "Как изменить пароль?")[1] and assistenza._in_che_lingua(nome, "Jak zmienić hasło?")[1], "altri alfabeti e lettere di altre lingue, anche con l'app in italiano")
ITALIANA = "Usa il bottone **due-passaggi**."
con_traduzioni()
ver(chiede("come la accendo?")["risposta"] == "Usa il bottone **Verifica in due passaggi**.", "il nome del pulsante, mai il suo id")
for x in ("Puoi usare il bottone, oppure dirmi la nuova password se la ricordi.", "Scrivi qui la password nuova e ci penso io.", "Mandami il codice che ti è arrivato!"):
    ver(assistenza.senza_segreti("Ciao. " + x) == "Ciao.\n\n" + assistenza._NIENTE_SEGRETI, f"mai farsi dire i segreti: {x}")
for x in ("Non scrivermi mai la password.", "Scrivi la password attuale, poi quella nuova.", "Il codice arriva via email: se non arriva, scrivici."):
    ver(assistenza.senza_segreti(x) == x, f"resta com'è: {x}")
for x in ("password", "Perché l'app è lenta?", "disdetta", "non funziona", "ok email", "Max quanto costa"):
    ver(assistenza._in_che_lingua(nome, x) == ("it", ""), f"italiano: {x}")
ai_router.chiamata_di_servizio = finto
ver(c.post("/api/assistenza/chiedi", json={"domanda": ""}).status_code == 400, "domanda vuota rifiutata")


async def muto(messaggi):
    return ""

ai_router.chiamata_di_servizio = muto
ver(c.post("/api/assistenza/chiedi", json={"domanda": "boh"}).json() == {"risposta": "", "azioni": []}, "AI giu': la pagina usa le risposte pronte")
assistenza._uso[nome] = [__import__("time").time()] * assistenza.DOMANDE_AL_GIORNO
ver(c.post("/api/assistenza/chiedi", json={"domanda": "ancora"}).json().get("limite") is True, "limite di domande al giorno")

# --- Segnalazioni: salvate e mandate per email a chi gestisce Jack
mandate = []


async def manda(dest, oggetto, corpo, allegati=None):
    mandate.append((dest, oggetto, corpo))

email_sender.invia_email = manda
r = c.post("/api/segnalazioni", json={"tipo": "idea", "testo": "Vorrei la modalità guida <b>subito</b>"})
ver(r.status_code == 200 and not mandate, "senza email configurata: salvata, niente email")
config.SEGNALAZIONI_EMAIL = "jack@prova.it"
email_sender.servizio_configurato = lambda: "brevo"
with TestClient(main.app, follow_redirects=False, base_url="https://testserver", cookies=c.cookies) as c2:
    r = c2.post("/api/segnalazioni", json={"tipo": "problema", "testo": "Non mi arrivano le notifiche <script>",
                                          "conversazione": "Utente: Qualcosa non funziona\nAssistenza: Ho guardato il tuo account"})
    for _ in range(50):
        if mandate:
            break
        time.sleep(0.05)
ver(r.status_code == 200 and len(mandate) == 1 and mandate[0][0] == "jack@prova.it", "segnalazione arrivata per email")
dest, oggetto, corpo = mandate[0]
ver(oggetto.startswith(f"[Jack] Problema da {nome}") and "bea@prova.it" in corpo, "oggetto e email per rispondere")
ver("&lt;script&gt;" in corpo and "<script>" not in corpo, "testo dell'utente reso sicuro")
ver("Piano attuale" in corpo and "Conversazione con l'assistenza" in corpo, "con lo stato dell'account e la conversazione")
ver(c.post("/api/segnalazioni", json={"tipo": "idea", "testo": "ok"}).status_code == 400, "testo troppo corto")

# --- La pagina: categorie, Altro, Scrivici
js = (pathlib.Path(main.__file__).resolve().parent.parent / "static" / "impostazioni.js").read_text(encoding="utf-8")
ver("CATEGORIE_ASSISTENZA" in js and "/api/assistenza/chiedi" in js and "/api/assistenza/controllo" in js, "assistente guidato con l'AI")
ver('ui.gruppo("Scrivici"' in js and "domandeFrequenti(" in js, "Domande frequenti e Scrivici")
ids_js = set(__import__("re").findall(r'\{ id: "([a-z-]+)", domanda:', js))
for cat in __import__("re").findall(r"argomenti: \[([^\]]+)\]", js.split("CATEGORIE_ASSISTENZA = [")[1].split("];")[0]):
    for i in __import__("re").findall(r'"([a-z-]+)"', cat):
        if i not in ids_js:
            ver(False, f"categoria con argomento inesistente: {i}")
azioni = {p["azione"] for p in trovati} | {"promemoria", "crediti", "esci", "rimborso", "prova", "disdici", "codice"}
ver(azioni <= ids_js, "ogni problema del controllo porta a un argomento che esiste")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
