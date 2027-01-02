"""Le richieste di rete del programma in prova (pc_browser_leggi con «rete»), con un browser vero senza finestra e un sito finto su questo PC."""
import http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp()
from app import pc_browser  # noqa: E402

PAGINA = b"""<title>Prova</title><h1>Negozio</h1><button onclick="fetch('/api/ordini', {method: 'POST'})">Ordina</button><script>
fetch('/api/prezzi?token=abcdefghijklmnopqrstuvwx'); fetch('http://127.0.0.1:9/spento').catch(() => {});</script>"""


class Sito(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _dai(self, stato, corpo, tipo="application/json"):
        self.send_response(stato)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        self._dai(200, PAGINA, "text/html") if self.path == "/" else self._dai(200, b'{"prezzo": 3}') if "prezzi" in self.path else self._dai(404, b"{}")

    def do_POST(self):
        self._dai(500, b'{"errore": "manca la colonna quantita"}')


ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


eseguibile = "" if os.environ.get("JACK_SENZA_BROWSER") else pc_browser.trova_browser()   # sul PC di chi lavora non si apre niente, nemmeno nascosto
if not eseguibile:
    print("SALTATO: su questo computer non c'e' un browser")
    sys.exit(0)
sito = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
threading.Thread(target=sito.serve_forever, daemon=True).start()
profilo = pathlib.Path(tempfile.mkdtemp(prefix="jack_rete_"))
chrome = subprocess.Popen([eseguibile, "--headless=new", "--force-prefers-no-reduced-motion", f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--no-first-run", "--no-sandbox", "about:blank"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    fine = time.time() + 20
    while not (indirizzo := pc_browser._indirizzo_attivo(profilo)) and time.time() < fine:
        time.sleep(0.1)
    os.environ["JACK_BROWSER_WS"] = indirizzo
    r = pc_browser.esegui("apri", {"mano": 1, "url": f"http://127.0.0.1:{sito.server_port}/"})
    ver(r.get("ok") and "Negozio" in r["testo"] + pc_browser.esegui("leggi", {"mano": 1})["testo"], "la pagina si apre", r)
    time.sleep(0.5)
    t = pc_browser.esegui("leggi", {"mano": 1, "rete": True})["testo"]
    ver("GET" in t and "/api/prezzi?token=…" in t and "→ 200" in t, "le richieste riuscite, senza la chiave nell'indirizzo", t)
    ver("NON RIUSCITA" in t and "spento" in t, "quelle senza risposta", t)
    pc_browser.esegui("clicca", {"mano": 1, "nome": "Ordina"})
    time.sleep(0.5)
    t = pc_browser.esegui("leggi", {"mano": 1, "rete": True})["testo"]
    ver("POST" in t and "→ 500" in t and "manca la colonna quantita" in t, "un errore del server, con la sua spiegazione", t)
    print(t)
    pc_browser._STATO["cdp"].pagina(pc_browser._MANI[next(iter(pc_browser._MANI))]["sessione"])["ascolta"] = False
    ver("solo di un programma in prova" in pc_browser.esegui("leggi", {"mano": 1, "rete": True})["testo"], "di un sito vero non si vedono")
finally:
    chrome.kill()
    chrome.wait()
    sito.shutdown()
    shutil.rmtree(profilo, ignore_errors=True)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(not ok)
