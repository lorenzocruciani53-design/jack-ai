"""Il service worker sta alla radice (/sw.js, scope «/»): copre /chat, cosi' Android installa Jack come app vera
(con le sue notifiche), serviceWorker.ready arriva e la pagina si apre senza rete. Prova del server e del codice;
la prova nel browser vero (Chrome senza finestra) e' stata fatta a mano: registrazione su «/», pagina controllata,
iscrizioni ai promemoria spostate dal vecchio /static/ solo quando si puo' (mai perse)."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="")
os.environ.setdefault("SECRET_KEY", "t")
import pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from fastapi.testclient import TestClient
from app import main, web_comune

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

c = TestClient(main.app)
r = c.get("/sw.js")
chk("/sw.js risponde senza login", r.status_code == 200, r.status_code)
chk("e' javascript", r.headers["content-type"].startswith("text/javascript"), r.headers["content-type"])
chk("si ricontrolla sempre (no-cache)", r.headers.get("cache-control") == "no-cache")
chk("puo' coprire tutto il sito", r.headers.get("service-worker-allowed") == "/")
chk("e' lo stesso file di static/sw.js", r.content == (RADICE / "static" / "sw.js").read_bytes())
chk("manifest e icone pubblici (li scarica Google per l'app Android)",
    c.get("/manifest.webmanifest").status_code == 200 and c.get("/static/icons/jack-192.png").status_code == 200)

chat = "".join((RADICE / "static" / f).read_text(encoding="utf-8") for f in ("chat-base.js", "chat-menu.js", "chat-messaggi.js", "chat-invio.js", "chat-avvio.js"))
chk("chat.js registra /sw.js su «/»", 'register("/sw.js", { scope: "/" })' in chat)
chk("non registra piu' /static/sw.js", 'register("/static/sw.js")' not in chat)
blocco = chat[chat.index("const vecchie"):chat.index("await vecchia.unregister()")]
chk("il vecchio con un'iscrizione si toglie solo dopo averla spostata",
    "if (sub)" in blocco and blocco.count("continue") >= 3 and blocco.index("sottoscrivi") < blocco.index("annulla"))

sw = (RADICE / "static" / "sw.js").read_text(encoding="utf-8")
chk("in cache solo le pagine dell'app, mai download o video", 'PAGINE_APP = new Set(["/", "/chat", "/code"])' in sw
    and "PAGINE_APP.has(url.pathname)" in sw)
senza = [x for x in re.findall(r'<(?:img|link|script)[^>]*?(?:src|href)="(/static/[^"]+)"', web_comune.versiona_asset((RADICE / "static" / "chat.html").read_text(encoding="utf-8"))) if "?v=" not in x]
chk("ogni file della pagina resta nel dispositivo, logo compreso (senza rete diventava un'immagine rotta)", not senza, senza)
imp = (RADICE / "static" / "impostazioni.js").read_text(encoding="utf-8")
chk("le Impostazioni non aspettano per sempre", "await navigator.serviceWorker.ready" not in imp
    and imp.count("await swPronto()") == 3 and "Promise.race([navigator.serviceWorker.ready" in imp)
print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
