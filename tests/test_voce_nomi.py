"""Voce: nomi che dicono come suonano, voci tolte sostituite, voce multilingue per le risposte
non in italiano, niente piu' scelta della velocita', microfono in lingua automatica."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import main, users, voce, preferenze

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

nomi = [v["nome"] for v in voce.VOCI]
chk("niente nomi di fantasia", not {"Miele", "Velluto", "Cometa", "Brezza", "Vulcano"} & set(nomi), nomi)
chk("solo voci italiane", nomi == ["Italiana femminile", "Italiana maschile"], nomi)
chk("voci con accento tolte", voce.voce_valida("en-US-AvaMultilingualNeural") == "it-IT-IsabellaNeural" and voce.voce_valida("en-AU-WilliamMultilingualNeural") == "it-IT-DiegoNeural")
chk("ogni voce ha il genere", all(v["genere"] in ("f", "m") for v in voce.VOCI))
chk("voci tolte sostituite", voce.voce_valida("it-IT-ElsaNeural") == "it-IT-IsabellaNeural" and voce.voce_valida("it-IT-GiuseppeMultilingualNeural") == "it-IT-DiegoNeural")
chk("voce sconosciuta -> predefinita", voce.voce_valida("finta") == voce.VOCE_PREDEFINITA and voce.voce_valida(None) == voce.VOCE_PREDEFINITA)

chk("lingua: italiano", voce.lingua_del_testo("Ciao, oggi non sono sicuro che sia una buona idea per te") == "it")
chk("lingua: inglese", voce.lingua_del_testo("The weather is nice today and you should go for a walk with your dog") == "en")
chk("lingua: spagnolo", voce.lingua_del_testo("Hola, el tiempo es muy bueno pero los niños están en casa") == "es")
chk("frase corta = italiano", voce.lingua_del_testo("Ok") == "it")
chk("risposta inglese: voce internazionale femminile", voce.voce_per("The answer is that you are right and this is it", "it-IT-IsabellaNeural") == "en-US-AvaMultilingualNeural")
chk("risposta inglese: voce internazionale maschile", voce.voce_per("The answer is that you are right and this is it", "it-IT-DiegoNeural") == "en-US-BrianMultilingualNeural")
chk("risposta italiana: resta la voce scelta", voce.voce_per("Certo, ti spiego come funziona", "it-IT-DiegoNeural") == "it-IT-DiegoNeural")
chk("voce con accento scelta prima: ora italiana, in inglese passa all internazionale", voce.voce_per("The answer is yes and this is it", "en-US-EmmaMultilingualNeural") == "en-US-AvaMultilingualNeural")

users.registra("fabio", "fabio@prova.it", "segreta123", confermata=True)
c = TestClient(main.app)
chk("login", c.post("/login", data={"username": "fabio", "password": "segreta123"}).status_code == 200)
r = c.patch("/api/preferenze", json={"voce": "it-IT-ElsaNeural"})
chk("salvare una voce tolta da' la sostituta", r.status_code == 200 and r.json()["preferenze"]["voce"] == "it-IT-IsabellaNeural", r.text)
preferenze._ottieni_backend().scrivi("fabio", {**preferenze._ottieni_backend().leggi("fabio"), "voce": "it-IT-GiuseppeMultilingualNeural"})
chk("voce vecchia gia' salvata mostrata come quella che si sente", c.get("/api/preferenze").json()["preferenze"]["voce"] == "it-IT-DiegoNeural")
chk("elenco voci", [v["id"] for v in c.get("/api/voce/voci").json()["voci"]] == [v["id"] for v in voce.VOCI])

# Microfono: senza chiave di trascrizione risponde con un errore chiaro, anche in lingua automatica.
r = c.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"0" * 100, "audio/webm")})
chk("trascrivi: lingua automatica di base", r.status_code == 503 and "GROQ" in r.json()["error"], r.text)
r = c.post("/api/voce/trascrivi", data={"richiamo": "1"}, files={"audio": ("voce.webm", b"0" * (400 * 1024), "audio/webm")})
chk("«Ehi Jack»: frase troppo lunga rifiutata", r.status_code == 400)
main._RICHIAMI["fabio"] = (__import__("datetime").datetime.now(__import__("datetime").timezone.utc).date().isoformat(), main.MAX_RICHIAMI_GIORNO)
r = c.post("/api/voce/trascrivi", data={"richiamo": "1"}, files={"audio": ("voce.webm", b"0" * 100, "audio/webm")})
chk("«Ehi Jack»: tetto giornaliero", r.status_code == 429, r.text)

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
