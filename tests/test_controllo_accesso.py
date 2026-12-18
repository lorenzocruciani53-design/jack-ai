"""Falle trovate nel controllo generale (accesso e PIN): email coi caratteri jolly, chat di un progetto bloccato
condivisa senza PIN, codici dei due passaggi provati senza limite, email a raffica, password messa da un altro
su un account non ancora confermato. Niente servizi veri."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import re
from fastapi.testclient import TestClient
from app import due_passaggi, email_sender, main, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# ---------------------------------------------------------------- email coi caratteri jolly (Supabase)
class _Query:
    """Imita ILIKE di Postgres: «_» un carattere, «%» tanti, «\\» toglie il significato speciale."""
    def __init__(s, righe): s.righe, s.modello, s.n = righe, None, 1
    def select(s, *_): return s
    def ilike(s, _col, modello): s.modello = modello; return s
    def limit(s, n): s.n = n; return s
    def execute(s):
        pezzi, i = [], 0
        while i < len(s.modello):
            c = s.modello[i]
            if c == "\\" and i + 1 < len(s.modello): pezzi.append(re.escape(s.modello[i + 1])); i += 2; continue
            pezzi.append(".*" if c == "%" else "." if c == "_" else re.escape(c)); i += 1
        trovate = [r for r in s.righe if re.fullmatch("".join(pezzi), r["email"], re.I)]
        return type("R", (), {"data": trovate[:s.n]})()
class _Client:
    def __init__(s, righe): s.righe = righe
    def table(s, _): return _Query(s.righe)
b = users._BackendSupabase.__new__(users._BackendSupabase)
b.client = _Client([{"username": "mario.rossi", "email": "mario.rossi@libero.it"}, {"username": "mario_rossi", "email": "Mario_Rossi@libero.it"}])
chk("«_» non vale piu' qualsiasi carattere", b.trova_da_email("mario_rossi@libero.it")["username"] == "mario_rossi")
chk("il punto trova il suo", b.trova_da_email("mario.rossi@libero.it")["username"] == "mario.rossi")
chk("maiuscole e minuscole uguali", b.trova_da_email("MARIO.ROSSI@libero.it")["username"] == "mario.rossi")
b.client = _Client([{"username": "mario.rossi", "email": "mario.rossi@libero.it"}])
chk("l'email di un altro con «_» non trova nessuno", b.trova_da_email("mario_rossi@libero.it") is None)
chk("ne' con «%»", b.trova_da_email("%@libero.it") is None and b.trova_da_email("mario%") is None)

# ---------------------------------------------------------------- chat in un progetto bloccato
U = "anna.prova"
users.registra(U, "anna@example.com", "password123", confermata=True)
c = TestClient(main.app, follow_redirects=False)
c.post("/login", data={"username": "anna@example.com", "password": "password123"})
pr = storage.crea_progetto(U, "Segreti", "")
conv = storage.crea_conversazione(U, pr["id"])
storage.salva_messaggio(conv["id"], "user", "IL MIO SEGRETO")
libera = storage.crea_conversazione(U)
storage.salva_messaggio(libera["id"], "user", "ciao")
gia = c.post(f"/api/conversations/{conv['id']}/condividi").json()["token"]   # condivisa prima del blocco
storage.aggiorna_progetto(U, pr["id"], {"locked": True})
chk("la chat risulta protetta", storage.conversazione_bloccata(U, conv["id"]))
chk("non si condivide una chat di un progetto bloccato", c.post(f"/api/conversations/{conv['id']}/condividi").status_code == 400)
chk("il link fatto prima del blocco non mostra piu' niente", TestClient(main.app).get(f"/api/condivisi/{gia}").status_code == 404)
r = c.post(f"/api/conversations/{libera['id']}/condividi")
chk("una chat normale si condivide come prima", r.status_code == 200 and TestClient(main.app).get(f"/api/condivisi/{r.json()['token']}").status_code == 200)

# ---------------------------------------------------------------- due passaggi: codici senza limite
due_passaggi.verifica = lambda u, cod: cod == "123456"
esiti = [c.post("/api/due-passaggi/spegni", json={"password": "password123", "codice": "000000"}).status_code for _ in range(7)]
chk("dopo 5 codici sbagliati si va in pausa", esiti[:5] == [400] * 5 and esiti[5:] == [429, 429], esiti)
chk("in pausa nemmeno il codice giusto passa", c.post("/api/due-passaggi/spegni", json={"password": "password123", "codice": "123456"}).status_code == 429)

# ---------------------------------------------------------------- email a raffica e password altrui
mandate = []
async def finta(email, link): mandate.append((email, link))
email_sender.invia_email_reset = finta
email_sender.servizio_configurato = lambda: True
anon = TestClient(main.app, follow_redirects=False)
for _ in range(10):
    anon.post("/api/password-dimenticata", json={"email": "Anna@example.com"})
chk("password dimenticata: un'email al minuto, non dieci", len(mandate) == 1, len(mandate))

users.registra("pippo", "pippo@example.com", "la-password-di-pippo", confermata=False)
mandate.clear(); conferme = []
async def finta_conferma(*a, **k): conferme.append(a)
main._manda_conferma = finta_conferma
for _ in range(6):
    r = anon.post("/registrati", data={"email": "pippo@example.com", "password": "password-del-ladro", "accetto": "1"})
chk("registrarsi con l'email di un altro non gli cambia la password", users.verifica_password("pippo", "la-password-di-pippo") and not users.verifica_password("pippo", "password-del-ladro"))
chk("parte un solo link, a quell'email", len(mandate) == 1 and mandate[0][0] == "pippo@example.com" and "/reset-password/" in mandate[0][1] and not conferme, (mandate, conferme))
chk("la pagina risponde come sempre", r.status_code == 200 and "Controlla la tua email" in r.text, r.status_code)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
