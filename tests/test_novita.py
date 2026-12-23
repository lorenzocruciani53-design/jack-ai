"""Novità: chi torna dopo una settimana e mezza (o entra la prima volta) non si trova un giro lunghissimo.
Il server dice se l'utente e' stato via a lungo; la pagina (static/novita.js) decide quante mostrarne."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="1", PIANI_ASSEGNATI="", AMMINISTRATORI="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import time

from dal_pc import cliente  # il Jack personale risponde solo al suo computer
from app import main, preferenze, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

users.registra("marta.novita", "m@prova.it", "segreta123", confermata=True)
with cliente(main.app) as c:
    chk("login", c.post("/login", data={"username": "marta.novita", "password": "segreta123"}).status_code == 200)
    prima = c.get("/api/novita").json()
    chk("account nuovo: niente giro lungo", prima == {"viste": [], "assente": True}, prima)
    dopo = c.get("/api/novita").json()
    chk("subito dopo: non e' assente", dopo["assente"] is False, dopo)
    c.post("/api/novita", json={"viste": ["a", "b"]})
    chk("le viste restano", c.get("/api/novita").json()["viste"] == ["a", "b"])
    preferenze.aggiorna_interni("marta.novita", lambda d: d.__setitem__("_ultima_visita", time.time() - 9 * 24 * 3600))
    chk("via 9 giorni: novita' normali", c.get("/api/novita").json()["assente"] is False)
    preferenze.aggiorna_interni("marta.novita", lambda d: d.__setitem__("_ultima_visita", time.time() - 11 * 24 * 3600))
    chk("via una settimana e mezza: assente", c.get("/api/novita").json()["assente"] is True)
    chk("e la visita si aggiorna", c.get("/api/novita").json()["assente"] is False)
    preferenze.aggiorna_interni("marta.novita", lambda d: d.pop("_ultima_visita", None))
    chk("chi usava gia' Jack (prima di oggi) non e' trattato da nuovo", c.get("/api/novita").json()["assente"] is False)

js = (RADICE / "static" / "novita.js").read_text(encoding="utf-8")
chk("la pagina usa «assente» e il massimo di 5", "d.assente" in js and "MASSIMO = 5" in js)

# Le novita' che la gente vede (le piu' recenti) sono brevi e utili: niente muri di testo (21/12).
import re as _re
recenti = _re.findall(r'\{ id: "([^"]+)".*?testo: "((?:[^"\\]|\\.)*)"', js, _re.S)[:12]
lunghe = [i for i, t in recenti if len(t) > 230]
chk("le 12 novita' piu' recenti hanno al massimo ~2 frasi", not lunghe, lunghe)
chk("c'e' il tasto «Prova» che scrive la frase d'esempio", "novita-prova" in js and "p.prova" in js)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
