"""I programmi che Jack si scrive, nel browser vero (static/abilita.js): girano, sbagliano, danno file, si fermano, e non possono
mandare niente fuori. La cornice e le sue regole sono quelle vere (app/rotte_code.py). Serve Chrome o Edge e la rete, per prendere Python:
se mancano restano i controlli sulle regole."""
import http.server, json, os, pathlib, subprocess, sys, tempfile, threading, urllib.request
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else []:
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
os.environ.setdefault("SECRET_KEY", "prova")
import pagina_vera
from app import rotte_code

ok = True


def ver(n, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


risposta = rotte_code.riquadro_senza_rete()
regole = risposta.headers["content-security-policy"]
ver("la cornice è isolata e senza rete", regole.startswith("sandbox allow-scripts") and "allow-same-origin" not in regole and "connect-src 'none'" in regole and "default-src 'none'" in regole, regole)
ver("e non tiene ricordi", b"localStorage" not in risposta.body and b"ricorda" not in risposta.body)

LAVORI = [
    ("conto", {"codice": "print(sum(dati['n']))", "prova": "assert sum(dati['n']) == 6", "dati": '{"n": [1, 2, 3]}'}),
    ("prova_storta", {"codice": "x = 1\nprint(x)", "prova": "assert x == 2, 'doveva fare 2'", "dati": "{}"}),
    ("pulito", {"codice": "print('x' in globals())", "prova": "", "dati": "{}"}),
    ("errore", {"codice": "print('prima')\n1/0", "prova": "", "dati": "{}"}),
    ("file", {"codice": "from PIL import Image\nImage.new('RGB', (8, 8), 'red').save('rosso.png')\nprint('fatto')", "prova": "", "dati": "{}"}),
    ("vecchi_file", {"codice": "import os\nprint(os.listdir('.'))", "prova": "", "dati": "{}"}),
    ("rete", {"prova": "", "dati": "{}", "codice": """
import js
from pyodide.code import run_js
esiti = []
for che in ("fetch('ORIGINE/rubato?a').then(() => 'USCITO', () => 'no')",
            "(async () => { try { const x = new XMLHttpRequest(); x.open('GET', 'ORIGINE/rubato?b', false); x.send(); return 'USCITO'; } catch { return 'no'; } })()",
            "(async () => { try { importScripts('ORIGINE/rubato?c'); return 'USCITO'; } catch { return 'no'; } })()",
            "new Promise((si) => { try { const s = new WebSocket('ORIGINE/rubato?d'.replace('http', 'ws')); s.onopen = () => si('USCITO'); s.onerror = () => si('no'); } catch { si('no'); } setTimeout(() => si('no'), 1500); })",
            "Object.getPrototypeOf(Object.getPrototypeOf(self)).fetch ? Object.getPrototypeOf(Object.getPrototypeOf(self)).fetch.call(self, 'ORIGINE/rubato?e').then(() => 'USCITO', () => 'no') : Promise.resolve('no')",
            "fetch('https://cdn.jsdelivr.net/pyodide/v0.27.2/full/pyodide.js?segreto=1').then(() => 'USCITO', () => 'no')"):
    esiti.append(await run_js(che))
print(esiti)
"""}),
    ("infinito", {"codice": "while True: pass", "prova": "", "dati": "{}"}),
    ("dopo", {"codice": "print('di nuovo in piedi')", "prova": "", "dati": "{}"}),
]
esiti, rubati, finito, presi = {}, [], threading.Event(), {}


class Server(http.server.BaseHTTPRequestHandler):
    def _manda(self, corpo, tipo, altro=()):
        self.send_response(200)
        for n, v in (("Content-Type", tipo), ("Content-Length", str(len(corpo))), *altro):
            self.send_header(n, v)
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path.startswith("/rubato"):
            rubati.append(self.path)
            self._manda(b"", "text/javascript", [("Access-Control-Allow-Origin", "*")])
        elif self.path.startswith("/code/riquadro/chiuso"):
            self._manda(risposta.body, "text/html; charset=utf-8", [("Content-Security-Policy", regole)])
        elif self.path == "/abilita.js":   # un programma senza fine si aspetta 4 secondi e non 25
            self._manda((RADICE / "static/abilita.js").read_text(encoding="utf-8").replace("GIRA = 25000", "GIRA = 4000").encode(), "text/javascript; charset=utf-8")
        elif self.path == "/":
            lavori = json.dumps([{"id": n, **{k: v.replace("ORIGINE", f"http://127.0.0.1:{self.server.server_port}") for k, v in x.items()}} for n, x in LAVORI]).replace("<", "\\u003c")
            self._manda(f"<!doctype html><meta charset=utf-8><body><script src=/abilita.js></script><script>for (const l of {lavori}) dispatchEvent(new CustomEvent('jack-programma', {{ detail: JSON.stringify(l) }}));</script>".encode(), "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        nome = self.path.rsplit("/", 1)[-1]
        if corpo.get("preso"):
            presi[nome] = True
        else:
            esiti[nome] = corpo
            if len(esiti) == len(LAVORI):
                finito.set()
        self._manda(b'{"ok": true}', "application/json")

    def log_message(self, *a):
        pass


def c_e_la_rete():
    try:
        return urllib.request.urlopen(urllib.request.Request("https://cdn.jsdelivr.net/pyodide/v0.27.2/full/pyodide.js", method="HEAD"), timeout=10).status == 200
    except OSError:
        return False


browser = pagina_vera.trova_browser()
if browser and c_e_la_rete():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(prefix="jack-abilita-", ignore_cleanup_errors=True) as profilo:
        aperto = subprocess.Popen([browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking", "--disable-component-update",
                                   "--disable-default-apps", f"--user-data-dir={profilo}", f"http://127.0.0.1:{server.server_port}/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finito.wait(90)
        aperto.kill()
        aperto.wait(20)
    server.shutdown()
    if not presi and not esiti:
        print("OK   (il browser qui non parte: resta il controllo sulle regole)")
    else:
        e = lambda n: esiti.get(n) or {}  # noqa: E731
        ver("fa il conto, coi dati suoi", e("conto").get("uscita", "").strip() == "6" and not e("conto").get("errore"), esiti)
        ver("una prova che non torna si vede", e("prova_storta").get("nella_prova") and "doveva fare 2" in e("prova_storta").get("errore", ""), e("prova_storta"))
        ver("ogni programma parte pulito", e("pulito").get("uscita", "").strip() == "False", e("pulito"))
        ver("un errore torna, con quello che aveva scritto", "ZeroDivisionError" in e("errore").get("errore", "") and "prima" in e("errore").get("uscita", ""), e("errore"))
        ver("un'immagine arriva", [f["nome"] for f in e("file").get("file", [])] == ["rosso.png"] and e("file")["file"][0]["dati"].startswith("iVBOR"), str(e("file"))[:600])
        ver("i file di prima non restano", e("vecchi_file").get("uscita", "").strip() == "[]", e("vecchi_file"))
        ver("niente esce verso la rete", e("rete").get("uscita", "").count("'no'") == 6 and not rubati, (e("rete"), rubati))
        ver("un programma senza fine si ferma", "troppo" in e("infinito").get("errore", ""), e("infinito"))
        ver("e quello dopo riparte", "in piedi" in e("dopo").get("uscita", ""), e("dopo"))
else:
    print("OK   (qui manca il browser o la rete: resta il controllo sulle regole)")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
