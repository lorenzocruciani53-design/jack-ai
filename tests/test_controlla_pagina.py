"""La pagina di un programma in prova guardata da sola, larga come un computer e come un telefono (pc_browser_leggi con «controlla»): browser vero senza
finestra, sito finto su questo PC. Una pagina fatta bene non deve dire niente; una rotta deve dire che cosa."""
import http.server, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["JACK_PC_DATI"] = tempfile.mkdtemp()
from app import pc_browser  # noqa: E402

BUONA = """<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1"><title>Bene</title>
<style>body{margin:0;font:16px sans-serif}nav{display:flex;flex-wrap:wrap;gap:8px;padding:12px;background:#123;color:#fff}nav a{color:#fff}.giro{overflow-x:auto}.giro div{width:1500px;height:40px;background:#eee}
.foto{height:120px;background:linear-gradient(#000,#444);color:#fff}button{height:44px}main{padding:16px;max-width:900px}.punti{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;width:90px}</style>
<nav><a href="#a">Home</a><a href="#b">Prodotti</a><a href="#c">Contatti</a></nav><div class="foto">Scritta sulla foto</div><main><h1>Ferramenta Verdolini</h1><p>Viti e bulloni.</p>
<div class="giro"><div>tabella larga che scorre da sola</div></div><p class="punti">un testo lungo che finisce coi puntini</p><label>Nome <input></label><button>Ordina</button></main>"""
ROTTA = """<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1"><title>Male</title>
<style>body{margin:0;font:16px sans-serif;background:#fff}.largo{width:900px;height:30px;background:#ddd}.velo{position:absolute;top:0;left:0;width:300px;height:60px}.sbiadita{color:#f2f2f2}.mini{height:14px;font-size:9px;padding:0}</style>
<button id="ordina">Ordina</button><div class="velo"></div><div class="largo">Listino</div><img src="/manca.png" alt="logo"><p class="sbiadita">Consegna gratis</p><button class="mini">Info</button>
<script>fetch('/api/ordini'); setTimeout(() => { nonEsiste(); }, 50)</script>"""
SENZA = "<title>Vecchia</title><h1>Senza misura</h1><p>testo</p>"


class Sito(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        corpo = {"/": BUONA, "/rotta": ROTTA, "/vecchia": SENZA}.get(self.path)
        self.send_response(200 if corpo else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((corpo or "").encode())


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
profilo = pathlib.Path(tempfile.mkdtemp(prefix="jack_guarda_"))
chrome = subprocess.Popen([eseguibile, "--headless=new", "--force-prefers-no-reduced-motion", f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--no-first-run", "--no-sandbox", "about:blank"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    fine = time.time() + 20
    while not (indirizzo := pc_browser._indirizzo_attivo(profilo)) and time.time() < fine:
        time.sleep(0.1)
    os.environ["JACK_BROWSER_WS"] = indirizzo
    casa = f"http://127.0.0.1:{sito.server_port}/"
    guarda = lambda **k: pc_browser.esegui("leggi", {"mano": 1, "controlla": True, **k})  # noqa: E731
    pc_browser.esegui("apri", {"mano": 1, "url": casa})
    m = pc_browser._MANI[next(iter(pc_browser._MANI))]
    larga = pc_browser._js(m, "innerWidth")
    t = time.time()
    r = guarda(ricarica=True)
    ver(r.get("ok") and r["controllo"] == 0, "una pagina fatta bene: niente da dire", r)
    ver(time.time() - t < 6, "in pochi secondi", time.time() - t)
    ver(pc_browser._js(m, "innerWidth") == larga, "e poi torna larga com'era", larga, pc_browser._js(m, "innerWidth"))
    pc_browser.esegui("apri", {"mano": 1, "url": casa + "rotta"})
    r = guarda(ricarica=True)
    t = r["testo"]
    print(t)
    for che, segno in {"esce di lato sul telefono": "sul telefono: la pagina esce di lato", "chi e' troppo largo": "<div.largo>", "la foto che manca": "/manca.png", "il pulsante coperto": "coperti da un altro elemento: <button#ordina>",
                       "la scritta invisibile": "«Consegna gratis»", "il pulsante minuscolo": "<button.mini>", "la richiesta andata male": "/api/ordini", "l'errore nel codice": "nonEsiste"}.items():
        ver(segno in t, "la pagina rotta: " + che)
    ver(r["controllo"] >= 7 and "su computer: la pagina esce" not in t, "sul computer ci sta", r["controllo"])
    pc_browser.esegui("apri", {"mano": 1, "url": casa + "vecchia", "misura": "telefono"})
    ver("viewport" in guarda()["testo"], "senza viewport lo dice")
    pc_browser._STATO["cdp"].pagina(m["sessione"])["ascolta"] = False
    ver(guarda()["controllo"] is None, "un sito vero non si controlla")
finally:
    chrome.kill()
    chrome.wait()
    sito.shutdown()
    shutil.rmtree(profilo, ignore_errors=True)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(not ok)
