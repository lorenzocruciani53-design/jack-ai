"""Falle trovate nel controllo del «cervello»: argomenti strani o link rotti che facevano cadere tutta la risposta,
articoli WordPress non letti, testi di servizio in chat, modifiche diverse scambiate per uguali. Niente AI vera."""
import os, sys, asyncio, pathlib, threading, socket, json
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", JACK_PERSONALE="", GOOGLE_API_KEY="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router, ragionamento, webpage

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# Modifiche diverse con un «nuovo» lungo: prima avevano la stessa firma.
lungo = "x" * 700
a = ragionamento._firma("modifica_file", {"nuovo": lungo, "percorso": "a.py", "vecchio": "uno"})
b = ragionamento._firma("modifica_file", {"nuovo": lungo, "percorso": "b.py", "vecchio": "due"})
chk("modifiche diverse hanno firme diverse", a != b)
chk("la stessa modifica ha la stessa firma", a == ragionamento._firma("modifica_file", {"vecchio": "uno", "percorso": "a.py", "nuovo": lungo}))

# Link rotti: diventano «non riesco a leggere», non un errore che fa cadere la risposta.
for url in ("http://[abc", "http://127.0.0.1:1/", "ftp://x"):
    try:
        asyncio.run(webpage.leggi_pagina(url)); chk(f"link {url}: errore chiaro", False)
    except webpage.LetturaLinkError:
        chk(f"link {url}: errore chiaro", True)
    except Exception as exc:  # noqa: BLE001
        chk(f"link {url}: errore chiaro", False, type(exc).__name__)

# Uno strumento che esplode: la risposta continua con un messaggio d'errore per Jack.
async def esplode(stato, call):
    raise ValueError("argomento strano")
vero = ai_router._esegui_chiamata
ai_router._esegui_chiamata = esplode
async def finto_modello(messages, model, tools):
    return {"choices": [{"message": {"role": "assistant", "content": "Va bene, ho capito."}}]}
vero_m = ai_router._chiama_con_riserve
ai_router._chiama_con_riserve = finto_modello
stato = {"messages": [{"role": "user", "content": "ciao"}], "coda": [{"id": "c1", "function": {"name": "ricerca_web", "arguments": json.dumps({"query": 2027})}}],
         "giri": 0, "max_giri": 1, "model": "finto", "tools": [], "username": "x"}
try:
    asyncio.run(ai_router._prosegui(stato))
except ValueError as exc:
    chk("strumento caduto: la risposta non cade", False, f"{type(exc).__name__}: {exc}")
except Exception:  # noqa: BLE001 - il resto del giro vuole uno stato completo: qui conta solo lo strumento
    pass
finally:
    ai_router._esegui_chiamata = vero
tool = [m for m in stato["messages"] if m.get("role") == "tool"]
chk("strumento caduto: la risposta non cade, Jack riceve l'errore", tool and "Errore" in tool[0]["content"], stato["messages"][-2:])

# Le chiamate di servizio non mandano testo in chat.
visti = []
segno = ai_router._EVENTI.set(lambda tipo, dato: visti.append((tipo, dato)))
async def parla(messages, model, tools):
    cb = ai_router._EVENTI.get()
    if cb:
        cb("testo", "In primo piano WhatsApp")
    return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
ai_router._chiama_con_riserve = parla
asyncio.run(ai_router._chiama_muta([{"role": "user", "content": "x"}], "finto"))
ai_router._EVENTI.reset(segno)
ai_router._chiama_con_riserve = vero_m
chk("descrizione dello schermo e controlli: niente testo in chat", not visti, visti)
chk("dopo la chiamata di servizio la chat torna a ricevere", ai_router._EVENTI.get() is None)

# WordPress: oEmbed «rich» non basta, si legge l'articolo.
class Gestore:
    pass
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/oembed"):
            corpo = json.dumps({"type": "rich", "title": "La manovra", "author_name": "Mario Rossi"}).encode()
            tipo = "application/json"
        else:
            corpo = (f'<html><head><link rel="alternate" type="application/json+oembed" href="http://127.0.0.1:{porta}/oembed?x=1">'
                     '</head><body><article>' + "Testo dell'articolo sulla manovra. " * 50 + "</article></body></html>").encode()
            tipo = "text/html"
        self.send_response(200); self.send_header("Content-Type", tipo); self.send_header("Content-Length", str(len(corpo))); self.end_headers(); self.wfile.write(corpo)
s = HTTPServer(("127.0.0.1", 0), H); porta = s.server_address[1]
threading.Thread(target=s.serve_forever, daemon=True).start()
vero_host = webpage._host_consentito
webpage._host_consentito = lambda u: None  # il server di prova e' sul PC: di solito i link interni sono vietati
try:
    testo = asyncio.run(webpage.leggi_pagina(f"http://127.0.0.1:{porta}/articolo"))
    chk("articolo WordPress: si legge il testo, non solo titolo e autore", "Testo dell'articolo" in testo, testo[:120])
finally:
    webpage._host_consentito = vero_host
    s.shutdown()

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
