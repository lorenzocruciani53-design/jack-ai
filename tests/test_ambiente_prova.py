"""Il «Jack di prova» (JACK_AMBIENTE=prova, app/ambiente_prova.py): non tocca dati, soldi o persone vere.
Non parte sul database vero, con Stripe dei soldi veri o con l'archivio vero; email e notifiche solo a EMAIL_PROVA;
robots.txt chiuso, striscia in ogni pagina, nessun «tocco» che lo tenga sveglio."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", SUPABASE_URL_VERO="",
                  STRIPE_SECRET_KEY="", R2_BUCKET="", JACK_TRASLOCO="", JACK_AMBIENTE="prova",
                  EMAIL_PROVA="Prova@Esempio.it")
import asyncio
import base64
import contextlib
import io
import json
import subprocess
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import yaml
from fastapi.testclient import TestClient
from app import ambiente_prova, config, email_sender, main, notifiche_app, pagamenti, preferenze, push, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# --- controlli all'avvio (senza avviare niente)
P = ambiente_prova.problemi_avvio
VERO = "https://abcdefgh.supabase.co"
chk("Jack vero: nessun controllo", P({"STRIPE_SECRET_KEY": "sk_live_x", "SUPABASE_URL": VERO}) == [])
chk("prova + Stripe dei soldi veri: non parte", P({"JACK_AMBIENTE": "prova", "STRIPE_SECRET_KEY": "sk_live_x"}))
chk("prova + chiave ristretta vera: non parte", P({"JACK_AMBIENTE": "prova", "STRIPE_SECRET_KEY": "rk_live_x"}))
chk("prova + Stripe di prova: parte", P({"JACK_AMBIENTE": "Prova", "STRIPE_SECRET_KEY": "sk_test_x"}) == [])
chk("prova senza database: parte", P({"JACK_AMBIENTE": "prova"}) == [])
chk("prova + database senza SUPABASE_URL_VERO: non parte",
    any("SUPABASE_URL_VERO" in p for p in P({"JACK_AMBIENTE": "prova", "SUPABASE_URL": "https://altro.supabase.co"})))
for scritto in (VERO, VERO + "/", VERO.upper(), "abcdefgh.supabase.co", " " + VERO + "/rest/v1 "):
    chk(f"prova sul database vero ({scritto.strip()}): non parte",
        P({"JACK_AMBIENTE": "prova", "SUPABASE_URL": scritto, "SUPABASE_URL_VERO": VERO}))
chk("prova su un altro database: parte",
    P({"JACK_AMBIENTE": "prova", "SUPABASE_URL": "https://zyxw.supabase.co", "SUPABASE_URL_VERO": VERO}) == [])
def _chiave(ref):
    corpo = base64.urlsafe_b64encode(json.dumps({"ref": ref, "role": "service_role"}).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJIUzI1NiJ9.{corpo}.firma"
chk("prova con la chiave del database vero: non parte",
    P({"JACK_AMBIENTE": "prova", "SUPABASE_URL": "https://zyxw.supabase.co", "SUPABASE_URL_VERO": VERO,
       "SUPABASE_KEY": _chiave("abcdefgh")}))
chk("prova con la chiave sua: parte",
    P({"JACK_AMBIENTE": "prova", "SUPABASE_URL": "https://zyxw.supabase.co", "SUPABASE_URL_VERO": VERO,
       "SUPABASE_KEY": _chiave("zyxw")}) == [])
chk("prova con l'archivio vero: non parte", P({"JACK_AMBIENTE": "prova", "R2_BUCKET": "jack-allegati"}))
chk("prova con il trasloco: non parte", P({"JACK_AMBIENTE": "prova", "JACK_TRASLOCO": "https://x"}))
chk("archivio del Jack di prova a parte", config.R2_BUCKET == "jack-prova-allegati", config.R2_BUCKET)

# Il server vero e proprio: config.py si rifiuta di caricarsi.
def _carica_config(**env):
    tutto = {**os.environ, "PYTHONIOENCODING": "utf-8", **env}
    return subprocess.run([sys.executable, "-c", "import app.config"], cwd=RADICE, env=tutto,
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
r = _carica_config(SUPABASE_URL=VERO + "/", SUPABASE_URL_VERO=VERO, SUPABASE_KEY="x")
chk("il server di prova sul database vero non parte", r.returncode != 0 and "non parto" in r.stderr, r.stderr[-300:])
r = _carica_config(STRIPE_SECRET_KEY="sk_live_abc")
chk("il server di prova con Stripe vero non parte", r.returncode != 0 and "sk_test_" in r.stderr, r.stderr[-300:])
r = _carica_config(SUPABASE_URL="https://zyxw.supabase.co", SUPABASE_URL_VERO=VERO, SUPABASE_KEY="x")
chk("il server di prova sul suo database parte", r.returncode == 0, r.stderr[-300:])
r = _carica_config(JACK_AMBIENTE="", SUPABASE_URL=VERO, SUPABASE_KEY="x", STRIPE_SECRET_KEY="sk_live_abc")
chk("il Jack vero parte come prima", r.returncode == 0, r.stderr[-300:])

# --- pagine: striscia, titolo, robots.txt
c = TestClient(main.app)
r = c.get("/robots.txt")
chk("robots.txt chiude tutto", r.status_code == 200 and r.text == "User-agent: *\nDisallow: /\n", r.text)
r = c.get("/scopri")
chk("pagina con la striscia «Jack di prova»", r.status_code == 200 and r.text.count('id="jack-prova"') == 1
    and "Jack di prova" in r.text, r.status_code)
chk("striscia subito dopo <body>", r.text.index('id="jack-prova"') > r.text.lower().index("<body"))
chk("titolo «Prova ·»", "<title>Prova · " in r.text)
chk("pagina pubblica: comunque noindex, nofollow", r.headers.get("x-robots-tag") == "noindex, nofollow",
    r.headers.get("x-robots-tag"))
chk("lunghezza giusta dopo la striscia", r.headers.get("content-encoding") == "gzip"
    or int(r.headers.get("content-length", -1)) == len(r.content), dict(r.headers))
r = c.get("/scopri", headers={"Accept-Encoding": "identity"})
chk("anche senza compressione", r.text.count('id="jack-prova"') == 1
    and int(r.headers["content-length"]) == len(r.content))
r = c.get("/scarica")
chk("anche le altre pagine", r.status_code == 200 and 'id="jack-prova"' in r.text)
r = c.get("/static/stile-base.css")
chk("niente striscia nei css", r.status_code == 200 and "jack-prova" not in r.text)
r = c.get("/salute")
chk("le risposte JSON restano uguali", r.json().get("ok") is True and r.headers.get("x-robots-tag") == "noindex, nofollow")
chk("una pagina gia' con la striscia non la raddoppia",
    ambiente_prova.con_striscia(ambiente_prova.con_striscia(b"<html><body>x</body></html>")).count(b"jack-prova") == 1)

# --- email: solo a EMAIL_PROVA, le altre nei log con i link
mandate = []
async def _brevo_finto(dest, oggetto, corpo, allegati=None):
    mandate.append(dest)
email_sender._brevo = _brevo_finto
os.environ.update(BREVO_API_KEY="finta", EMAIL_MITTENTE="jack@esempio.it")
log = io.StringIO()
with contextlib.redirect_stderr(log):
    asyncio.run(email_sender.invia_email("mario.rossi@gmail.com", "Conferma la tua email",
                                         '<a href="https://prova.test/conferma/abc">Conferma</a>'))
chk("email a una persona vera: non parte", mandate == [], mandate)
chk("nei log oggetto e link (per confermare gli account finti)",
    "Conferma la tua email" in log.getvalue() and "https://prova.test/conferma/abc" in log.getvalue()
    and "mario.rossi" not in log.getvalue(), log.getvalue())
asyncio.run(email_sender.invia_email("prova@esempio.IT", "Ciao", "<p>x</p>"))
chk("email a EMAIL_PROVA: parte", mandate == ["prova@esempio.IT"], mandate)
os.environ["EMAIL_PROVA"] = ""
asyncio.run(email_sender.invia_email("prova@esempio.it", "Ciao", "<p>x</p>"))
chk("senza EMAIL_PROVA non parte nessuna email", len(mandate) == 1, mandate)
os.environ["EMAIL_PROVA"] = "Prova@Esempio.it"

# --- notifiche: solo all'account con l'email EMAIL_PROVA (buongiorno, promemoria, «Jack ti chiama»...)
cercate = []
push.disponibile = lambda: True
notifiche_app.disponibile = lambda: False
push.sottoscrizioni_di = lambda u, **k: cercate.append(u) or []
EMAIL_DI = {"mario": "mario.rossi@gmail.com", "lorenzo": "prova@esempio.it"}
users.ottieni_utente = lambda u: {"username": u, "email": EMAIL_DI.get(u)}
with contextlib.redirect_stdout(io.StringIO()):
    push.manda("mario", "☀️ Buongiorno", "Oggi piove", "/chat")
chk("notifica a una persona vera: non parte", cercate == [], cercate)
push.manda("lorenzo", "☀️ Buongiorno", "Oggi piove", "/chat")
chk("notifica all'account di EMAIL_PROVA: parte", cercate == ["lorenzo"], cercate)

# --- pagamenti: solo Stripe di prova
os.environ["STRIPE_SECRET_KEY"] = "sk_live_abc"
chk("con la chiave vera i pagamenti restano spenti", not pagamenti.attivi())
try:
    asyncio.run(pagamenti._stripe("GET", "/customers"))
    chk("Stripe vero rifiutato", False, "nessun errore")
except pagamenti.PagamentoError as exc:
    chk("Stripe vero rifiutato", "prova" in str(exc), str(exc))
os.environ["STRIPE_SECRET_KEY"] = "sk_test_abc"
chk("con la chiave di prova i pagamenti sono accesi", pagamenti.attivi())
chk("e la carta finta la puo' usare chiunque", not pagamenti._solo_prove_per("mario"))
os.environ["STRIPE_SECRET_KEY"] = ""

# --- nessun «tocco» che lo tenga sveglio
os.environ["RENDER_EXTERNAL_URL"] = "https://jack-prova.onrender.com"
async def _tocco():
    await asyncio.wait_for(main._ciclo_resta_acceso(), timeout=2)
try:
    asyncio.run(_tocco())
    chk("il server di prova non si tiene sveglio", True)
except asyncio.TimeoutError:
    chk("il server di prova non si tiene sveglio", False, "il ciclo gira")
sveglia = (RADICE / ".github" / "workflows" / "sveglia.yml").read_text(encoding="utf-8")
chk("il tocco da GitHub non tocca il Jack di prova", "prova" not in sveglia)

# --- il segno nel database: il Jack di prova non parte su un database segnato «vero»
scritti = []
salvati = {"vero": {"_tipo": "vero"}, "vuoto": {}}
quale = ["vero"]
preferenze.interni = lambda u: dict(salvati[quale[0]]) if u == ambiente_prova.RIGA_SEGNO else {}
def _aggiorna(u, f):
    d = {}; f(d); scritti.append((u, d))
preferenze.aggiorna_interni = _aggiorna
config.SUPABASE_URL, config.SUPABASE_KEY = "https://zyxw.supabase.co", "x"
try:
    ambiente_prova.segno_nel_database()
    chk("database segnato «vero»: il Jack di prova si ferma", False, "partito")
except RuntimeError as exc:
    chk("database segnato «vero»: il Jack di prova si ferma", "Jack vero" in str(exc))
quale[0] = "vuoto"
ambiente_prova.segno_nel_database()
chk("database nuovo: il Jack di prova lo segna «prova»", scritti == [("_ambiente", {"_tipo": "prova"})], scritti)
os.environ["JACK_AMBIENTE"] = ""
scritti.clear()
ambiente_prova.segno_nel_database()
chk("il Jack vero su Render lo segna «vero»", scritti == [("_ambiente", {"_tipo": "vero"})], scritti)
os.environ.pop("RENDER_EXTERNAL_URL")
scritti.clear()
ambiente_prova.segno_nel_database()
chk("il Jack sul PC non segna niente", scritti == [], scritti)
chk("sul Jack vero email e notifiche partono", ambiente_prova.email_permessa("mario.rossi@gmail.com")
    and ambiente_prova.notifica_permessa("mario") and ambiente_prova.chiave_stripe_permessa("sk_live_abc"))
config.SUPABASE_URL, config.SUPABASE_KEY = "", ""
os.environ["JACK_AMBIENTE"] = "prova"

# --- il Jack vero: niente striscia e robots.txt di sempre (un processo a parte, senza JACK_AMBIENTE)
codice = ("from fastapi.testclient import TestClient\nfrom app import main\nc = TestClient(main.app)\n"
          "r = c.get('/robots.txt').text\np = c.get('/scopri')\n"
          "print('VERO-OK' if 'Disallow: /api/' in r and 'Sitemap:' in r and 'jack-prova' not in p.text "
          "and p.headers.get('x-robots-tag') is None else 'VERO-NO')\n")
r = subprocess.run([sys.executable, "-c", codice], cwd=RADICE, env={**os.environ, "JACK_AMBIENTE": "",
                   "PYTHONIOENCODING": "utf-8"}, capture_output=True, text=True, encoding="utf-8", timeout=120)
chk("Jack vero: niente striscia, robots.txt di sempre", "VERO-OK" in r.stdout, (r.stdout + r.stderr)[-400:])

# --- Render e database
# Il servizio di prova NON sta in render.yaml: se il Jack vero e' collegato a un Blueprint con l'aggiornamento
# automatico, Render lo creerebbe da solo al primo push. Lo crea Lorenzo a mano, seguendo la guida.
servizi = {s["name"]: s for s in yaml.safe_load((RADICE / "render.yaml").read_text(encoding="utf-8"))["services"]}
chk("Render: nessun servizio di prova creato in automatico", "jack-prova" not in servizi)
chk("Render: il Jack vero non e' toccato", "JACK_AMBIENTE" not in {v["key"] for v in servizi["jack-ai"]["envVars"]})
guida = (RADICE / "docs" / "jack_di_prova.md").read_text(encoding="utf-8")
chk("la guida dice come crearlo a mano (Free, Frankfurt, ramo prova)",
    all(x in guida for x in ("Web Service", "Frankfurt", "`prova`", "Free", "JACK_AMBIENTE")))
schema = (RADICE / "schema.sql").read_text(encoding="utf-8").lower()
from app import backup
mancano = [t for t, *_ in backup.TABELLE_COPIA if f"create table if not exists {t} " not in schema]
chk("schema.sql crea tutte le tabelle", not mancano, mancano)
chk("schema.sql dice che serve al database di prova", "jack di prova" in schema[:400])
chk("c'e' la guida", (RADICE / "docs" / "jack_di_prova.md").is_file())

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
