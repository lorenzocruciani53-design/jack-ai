"""La lavagna: Jack cambia solo il pezzo scelto (o tutto); risposta pulita; crediti; pagina collegata. AI finta."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             SECRET_KEY="k", OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="")
import pathlib, sys, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import ai_router, crediti, lavagna, main

conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


ricevuti, risposte = [], []


async def finta(messaggi):
    ricevuti.append(messaggi)
    return risposte.pop(0) if risposte else ""

ai_router.chiamata_di_servizio = finta

# --- i messaggi per l'AI
m = lavagna.messaggi("Caro Mario, ciao. A presto.", 12, 17, "piu' formale", False, "")
ver("<<<DA_CAMBIARE>>>ciao.<<<FINE>>>" in m[1]["content"] and "SOLO il pezzo" in m[0]["content"], "il pezzo scelto e' segnato")
m = lavagna.messaggi("def f():\n    return 1", 0, 0, "aggiungi un commento", True, "python")
ver("<<<" not in m[1]["content"] and "tutto il testo" in m[0]["content"] and "python" in m[0]["content"] and "indentazione" in m[0]["content"],
    "senza scelta: tutto, e nel codice si tiene l'indentazione")
ver(lavagna._pulisci("<think>mah</think>```python\nx = 1\n```") == "x = 1", "pulizia: niente ragionamento ne' ```")
ver(lavagna._pulisci("Gentile Mario,") == "Gentile Mario,", "il testo semplice resta")

# --- la richiesta dalla pagina
c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
ver(c.post("/api/lavagna/modifica", json={"testo": "x", "richiesta": "y"}).status_code == 401, "serve l'accesso")
c.post("/registrati", data={"accetto": "1", "email": "lav@prova.it", "password": "segreta123"})
ver(c.post("/api/lavagna/modifica", json={"testo": "abc", "richiesta": " "}).status_code == 400, "senza richiesta: errore")
risposte.append("Gentile Mario,")
r = c.post("/api/lavagna/modifica", json={"testo": "Caro Mario, ciao.", "richiesta": "piu' formale", "inizio": 0, "fine": 11})
ver(r.status_code == 200 and r.json()["testo"] == "Gentile Mario,", "risponde col pezzo nuovo", r.text)
ver("<<<DA_CAMBIARE>>>Caro Mario,<<<FINE>>>" in ricevuti[-1][1]["content"], "all'AI arriva il pezzo giusto")
r = c.post("/api/lavagna/modifica", json={"testo": "abc", "richiesta": "cambia"})
ver(r.status_code == 503, "AI muta: lo dice")
r = c.post("/api/lavagna/modifica", json={"testo": "a" * (lavagna.MAX_TESTO + 1), "richiesta": "cambia"})
ver(r.status_code == 400 and "seleziona" in r.json()["error"], "testo troppo lungo: chiede di selezionare")

vero = crediti.prenota_messaggio


def finiti(*a, **k):
    raise crediti.Esauriti("Crediti finiti: tornano tra 2 ore.")

crediti.prenota_messaggio = finiti
r = c.post("/api/lavagna/modifica", json={"testo": "abc", "richiesta": "cambia"})
ver(r.status_code == 429 and "tornano" in r.json()["error"], "crediti finiti: lo dice")
crediti.prenota_messaggio = vero

radice = pathlib.Path(main.__file__).resolve().parent.parent / "static"
html, md, lav = ((radice / f).read_text(encoding="utf-8") for f in ("chat.html", "markdown.js", "lavagna.js"))
chat = "".join((radice / f).read_text(encoding="utf-8") for f in ("chat-base.js", "chat-menu.js", "chat-messaggi.js", "chat-invio.js", "chat-avvio.js"))
ver('src="/static/lavagna.js"' in html, "chat.html carica la lavagna")
ver("window.apriLavagna" in md and "Apri nella lavagna" in chat and "window.apriLavagna = apri" in lav, "codice lungo e risposte lunghe si aprono nella lavagna")

print(f"\n{conti['ok']} ok, {conti['fail']} fail")
sys.exit(1 if conti["fail"] else 0)
