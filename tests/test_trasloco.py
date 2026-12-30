"""Trasloco del server (app/trasloco.py): dal server vecchio le pagine passano al nuovo, l'app Android vecchia e le
chiamate dei programmi restano, e l'indirizzo di arrivo non porta mai su un altro sito.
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

# Un nome nuovo per lo stesso server (il dominio di Jack accanto all'indirizzo di Render).
def con_host(percorso, host, **k):
    r = richiesta(percorso, **k)
    r.scope["headers"].append((b"host", host.encode()))
    return Request(r.scope)


vero_sito = trasloco.config.SITE_URL
trasloco.config.SITE_URL = trasloco.NUOVO
ver(trasloco.da_spostare(con_host("/chat", "vecchio.onrender.com")), "stesso server: dal nome vecchio la pagina passa al nuovo")
ver(not trasloco.da_spostare(con_host("/chat", "jack-nuovo.onrender.com")), "stesso server: chi e' gia' sul nome nuovo resta (niente giri senza fine)")
ver(not trasloco.da_inoltrare(con_host("/api/chat", "vecchio.onrender.com")) and trasloco.stesso_server(), "stesso server: le chiamate non si passano a nessuno")
trasloco.config.SITE_URL = vero_sito
ver(trasloco.da_inoltrare(con_host("/api/chat", "vecchio.onrender.com")) and not trasloco.stesso_server(), "due server: le chiamate del vecchio vanno al nuovo, come prima")

r = trasloco.rinvio(richiesta("/chat", query="c=abc"))
ver(r.headers["location"] == "https://jack-nuovo.onrender.com/chat?c=abc", "senza accesso: stessa pagina sul nuovo",
    r.headers["location"])
r = trasloco.rinvio(richiesta("/chat", cookie="TOKENVERO", query="c=abc"))
ver(r.headers["location"] == "https://jack-nuovo.onrender.com/chat?c=abc", "con accesso: idem, l'accesso non viaggia nell'indirizzo",
    r.headers["location"])
for cattivo in ("//sito-cattivo.it", "https://sito-cattivo.it", "/\\sito-cattivo.it", "chat"):
    ver(trasloco.percorso_sicuro(cattivo) == "/chat", f"«{cattivo}» non porta fuori da Jack")
ver(trasloco.percorso_sicuro("/chat?c=1") == "/chat?c=1", "un percorso di Jack resta quello")

main = (pathlib.Path(__file__).resolve().parent.parent / "app" / "main.py").read_text(encoding="utf-8")
ver("if trasloco.attivo() and not trasloco.stesso_server():" in main and main.index("if trasloco.attivo() and not trasloco.stesso_server():") < main.index("_ciclo_promemoria())"),
    "sul server vecchio i lavori a orario non partono (li fa il nuovo)")
ver('@app.get("/trasloco"' in main, "il server nuovo accoglie chi arriva dal vecchio (test_porte_chiuse: senza farlo entrare)")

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
# Le chiamate /api/ dell'app Android vecchia le fa il server nuovo (li' c'e' il PC collegato per Jack Code).
import httpx  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi import Request as Req  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

visto = {}


def nuovo_server(req: httpx.Request) -> httpx.Response:
    visto.update(url=str(req.url), cookie=req.headers.get("cookie"), corpo=req.content, host=req.headers.get("host"))
    return httpx.Response(200, headers=[("content-type", "text/event-stream"), ("set-cookie", "a=1"),
                                        ("set-cookie", "b=2")], stream=Flusso())


class Flusso(httpx.AsyncByteStream):  # come una risposta in diretta (SSE) del server vero
    async def __aiter__(self):
        yield b"event: fine\n"
        yield b"data: {}\n\n"


trasloco._client["c"] = httpx.AsyncClient(transport=httpx.MockTransport(nuovo_server))
prova = FastAPI()


@prova.middleware("http")
async def _m(request: Req, call_next):
    if trasloco.da_inoltrare(request):
        return await trasloco.inoltra(request)
    return await call_next(request)


@prova.get("/code")
def _pagina():
    return {"qui": True}


tc = TestClient(prova)
r = tc.post("/api/code/pc?x=1", content=b'{"a":1}', headers={"cookie": "jack_session=TOK", "user-agent": android})
ver(visto.get("url") == "https://jack-nuovo.onrender.com/api/code/pc?x=1" and visto.get("cookie") == "jack_session=TOK"
    and visto.get("corpo") == b'{"a":1}' and visto.get("host") == "jack-nuovo.onrender.com",
    "la chiamata arriva al server nuovo con accesso e contenuto", str(visto))
ver(r.status_code == 200 and r.text == "event: fine\ndata: {}\n\n"
    and r.headers.get_list("set-cookie") == ["a=1", "b=2"], "e la risposta torna intera", r.text)
ver(tc.get("/code").json() == {"qui": True}, "le pagine dell'app Android vecchia restano qui")
trasloco.NUOVO = ""
ver(not trasloco.da_inoltrare(richiesta("/api/code/pc")), "senza JACK_TRASLOCO non si inoltra niente")
trasloco.NUOVO = "https://jack-nuovo.onrender.com"
main_py = (pathlib.Path(__file__).resolve().parent.parent / "app" / "main.py").read_text(encoding="utf-8")
ver("trasloco.da_inoltrare(request)" in main_py, "il server vecchio inoltra davvero le chiamate")

radice = pathlib.Path(__file__).resolve().parent.parent
for f in ("desktop/jack_windows.py", "mobile/capacitor.config.json", "app/rotte_code.py", ".github/workflows/sveglia.yml"):
    testo = (radice / f).read_text(encoding="utf-8")
    ver("jack-ai-eu.onrender.com" in testo and "jack-ai-koka" not in testo, f"{f} usa il server di Francoforte")

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
