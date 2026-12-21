"""Trasloco del server (app/trasloco.py): dal server vecchio le pagine passano al nuovo gia' dentro, l'app Android
vecchia e le chiamate dei programmi restano, il biglietto vale una volta sola e non porta mai su un altro sito.
Si lancia con: python tests/esegui_tutti.py test_trasloco"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.setdefault("SECRET_KEY", "chiave-di-prova-trasloco")

from starlette.requests import Request  # noqa: E402

from app import trasloco  # noqa: E402

ok = True


def ver(cond, nome, extra=""):
    global ok
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)
    ok &= bool(cond)


def richiesta(percorso, metodo="GET", accept="text/html", ua="Mozilla/5.0 (Windows NT 10.0) Chrome/120", cookie="",
              query=""):
    intestazioni = [(b"accept", accept.encode()), (b"user-agent", ua.encode())]
    if cookie:
        intestazioni.append((b"cookie", f"jack_session={cookie}".encode()))
    return Request({"type": "http", "method": metodo, "path": percorso, "query_string": query.encode(),
                    "headers": intestazioni, "scheme": "https", "server": ("vecchio.onrender.com", 443)})


trasloco.NUOVO = ""
ver(not trasloco.da_spostare(richiesta("/chat")), "senza JACK_TRASLOCO non si sposta niente")

trasloco.NUOVO = "https://jack-nuovo.onrender.com"
ver(trasloco.da_spostare(richiesta("/chat")), "la chat aperta dal browser passa al server nuovo")
ver(trasloco.da_spostare(richiesta("/")), "anche la pagina d'accesso")
for p in ("/api/chat", "/api/conversations", "/ws/pc", "/auth/google/callback", "/alexa", "/scarica/windows/file",
          "/static/stile.css", "/salute", "/trasloco"):
    ver(not trasloco.da_spostare(richiesta(p)), f"{p} resta sul server vecchio")
ver(not trasloco.da_spostare(richiesta("/chat", metodo="POST")), "un invio (POST) resta")
ver(not trasloco.da_spostare(richiesta("/chat", accept="application/json")), "una chiamata che non chiede una pagina resta")
android = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/AP1A; wv) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"
ver(not trasloco.da_spostare(richiesta("/chat", ua=android)), "l'app Android vecchia resta (aprirebbe il browser)")
chrome_android = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"
ver(trasloco.da_spostare(richiesta("/chat", ua=chrome_android)), "Chrome sul telefono invece si sposta")

r = trasloco.rinvio(richiesta("/chat", query="c=abc"))
ver(r.headers["location"] == "https://jack-nuovo.onrender.com/chat?c=abc", "senza accesso: stessa pagina sul nuovo",
    r.headers["location"])
r = trasloco.rinvio(richiesta("/chat", cookie="TOKENVERO", query="c=abc"))
dove = r.headers["location"]
ver(dove.startswith("https://jack-nuovo.onrender.com/trasloco?t=") and "vai=%2Fchat%3Fc%3Dabc" in dove,
    "con accesso: passa dal biglietto, poi torna sulla stessa chat", dove)
from urllib.parse import parse_qs, urlparse  # noqa: E402
biglietto = parse_qs(urlparse(dove).query)["t"][0]
ver("TOKENVERO" not in dove, "il cookie non viaggia in chiaro nell'indirizzo")
ver(trasloco.leggi_biglietto(biglietto) == "TOKENVERO", "il server nuovo legge l'accesso dal biglietto")
ver(trasloco.leggi_biglietto(biglietto) is None, "lo stesso biglietto non vale una seconda volta")
ver(trasloco.leggi_biglietto(biglietto[:-3] + "abc") is None, "un biglietto cambiato non vale")
for cattivo in ("//sito-cattivo.it", "https://sito-cattivo.it", "/\\sito-cattivo.it", "chat"):
    ver(trasloco.percorso_sicuro(cattivo) == "/chat", f"«{cattivo}» non porta fuori da Jack")
ver(trasloco.percorso_sicuro("/chat?c=1") == "/chat?c=1", "un percorso di Jack resta quello")

main = (pathlib.Path(__file__).resolve().parent.parent / "app" / "main.py").read_text(encoding="utf-8")
ver("if trasloco.attivo():" in main and main.index("if trasloco.attivo():") < main.index("_ciclo_promemoria())"),
    "sul server vecchio i lavori a orario non partono (li fa il nuovo)")
ver('@app.get("/trasloco"' in main and "auth.read_session(sessione)" in main,
    "il server nuovo controlla l'accesso prima di usarlo")

# Il PC collegato al server vecchio passa da solo al nuovo (Jack.exe aggiornato), con lo stesso codice.
import tempfile  # noqa: E402
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jack_trasloco_pc_")
from app import agente_pc  # noqa: E402
agente_pc.salva_config("https://jack-ai-koka.onrender.com", "jackpc.codice-di-prova")
cfg = agente_pc.leggi_config()
ver(cfg and cfg["server"] == "https://jack-ai-eu.onrender.com" and cfg["codice"] == "jackpc.codice-di-prova",
    "il PC collegato al server vecchio si sposta sul nuovo con lo stesso codice", str(cfg)[:80])
agente_pc._LETTA.update(chiave=None, dati=None)
ver(agente_pc.leggi_config()["server"] == "https://jack-ai-eu.onrender.com", "e resta spostato anche riletto dal file")
# Il sottofondo partito col server vecchio (prima dell'aggiornamento) si collega lo stesso, non resta «spento».
import threading  # noqa: E402
avviati = []
vero_avvia, vero_ferma = agente_pc.avvia_in_thread, agente_pc.ferma_thread
agente_pc.avvia_in_thread = lambda server, codice: avviati.append((server, codice))
agente_pc.ferma_thread = lambda: None
fermo = threading.Event()
threading.Timer(0.5, fermo.set).start()
agente_pc.servizio("https://jack-ai-koka.onrender.com", fermo)
agente_pc.avvia_in_thread, agente_pc.ferma_thread = vero_avvia, vero_ferma
ver(avviati == [("https://jack-ai-eu.onrender.com", "jackpc.codice-di-prova")],
    "il sottofondo partito col server vecchio si collega al nuovo", str(avviati))
radice = pathlib.Path(__file__).resolve().parent.parent
for f in ("desktop/jack_windows.py", "mobile/capacitor.config.json", "app/rotte_code.py", ".github/workflows/sveglia.yml"):
    testo = (radice / f).read_text(encoding="utf-8")
    ver("jack-ai-eu.onrender.com" in testo and "jack-ai-koka" not in testo, f"{f} usa il server di Francoforte")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
