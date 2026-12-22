"""Piu' chat in finestre sovrapposte (static/finestre.js, 22/12/2026): la pagina leggera che sta dentro una finestra ha
la chat vera ma non gli script che riguardano tutta l'app, quella normale resta com'e', e le due parti si capiscono.
Niente AI: si apre la pagina dal server di prova e si leggono i file."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="")
import pathlib, re, sys, warnings
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import main

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

leggi = lambda p: (RADICE / p).read_text(encoding="utf-8")
script = lambda h: set(re.findall(r'<script src="/static/([\w-]+)\.js', h))

c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
chk("senza accesso la finestra non si apre", c.get("/chat?finestra=1").status_code in (302, 303, 307))
c.post("/registrati", data={"accetto": "1", "email": "finestre@prova.it", "password": "segreta123"})
intera, finestra = c.get("/chat"), c.get("/chat?finestra=1&c=abc")
chk("tutte e due le pagine si aprono", intera.status_code == finestra.status_code == 200)
s1, s2 = script(intera.text), script(finestra.text)
# Cosi' un promemoria, una chiamata o una novita' non compaiono una volta per ogni finestra aperta.
FUORI = {"apertura", "app-nuova", "configurazione", "impostazioni", "puntini-voce", "voce", "quotidiano", "novita",
         "lavori", "editor", "code", "jackcode"}
chk("la pagina normale ha tutto", FUORI <= s1 and "finestre" in s1, FUORI - s1)
chk("nella finestra solo la chat", s1 - s2 == FUORI, (s1 - s2) ^ FUORI)
chk("nella finestra c'e' la chat vera", {"chat-base", "chat-messaggi", "chat-invio", "chat-avvio", "diretta", "interattivi", "finestre"} <= s2)
chk("la finestra si riconosce", '<html class="finestra"' in finestra.text and 'class="finestra"' not in intera.text)
chk("si puo' mostrare dentro la nostra pagina, e solo li'", finestra.headers.get("X-Frame-Options") == "SAMEORIGIN"
    and "frame-ancestors 'self'" in finestra.headers.get("Content-Security-Policy", ""))

fin, avvio, menu, sw = leggi("static/finestre.js"), leggi("static/chat-avvio.js"), leggi("static/chat-menu.js"), leggi("static/sw.js")
for nome in re.findall(r"madre\.(\w+)\(", fin):
    chk(f"la pagina principale sa rispondere a «{nome}»", re.search(rf"^\s+{nome}(?::|\()", fin, re.M))
chk("un indirizzo per chat non riempie la cache del telefono", '!url.searchParams.has("finestra")' in sw)
chk("i promemoria li mostra solo la pagina principale", re.search(r'async function controllaPromemoria\(\) \{\s+if \(document\.documentElement\.classList\.contains\("finestra"\)\) return;', avvio))
# «La multi scheda si apre solo sul PC» (22/12/2026): su telefoni e tablet niente pulsante, voce di menu o linguette.
chk("solo sul computer", 'document.documentElement.classList.contains("computer") && !document.body.classList.contains("app-code")) fuori()' in fin
    and "JackFinestre" not in avvio and "TELEFONO" not in fin and '!dove.contains("computer")' in leggi("static/chat-base.js"))
chk("la voce di menu e il Ctrl+clic ci sono solo se ci sono le finestre", menu.count("window.JackFinestre") == 4 and "if (window.JackFinestre &&" in menu)
chk("affiancate: la pagina sotto si stringe e si legge anche lei", "area.style.marginRight" in fin and 'x >= z.x + z.l - 28 ? "dx"' in fin)
chk("le chat col PIN restano nell'area protetta", re.search(r"window\.JackFinestre && !conv\.protetta && !conv\.locked", menu)
    and "c.locked || c.protetta || c.nascosta" in fin)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
