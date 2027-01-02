"""I programmi Python avviati con «Avvia» (static/code.js, workerIsolato) girano in una cornice isolata: le richieste che fanno al sito di
Jack partono senza l'accesso di chi li avvia. Provato in un browser vero contro un piccolo server qui dentro; niente rete, niente Jack.
Serve Chrome o Edge: se non c'e' restano i controlli sul codice."""
import hashlib, http.server, json, pathlib, re, subprocess, sys, tempfile, threading
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / "tests"))
import pagina_vera

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


codice = (RADICE / "static" / "code.js").read_text(encoding="utf-8").replace("\r\n", "\n")
funzione = re.search(r"  function workerIsolato\(.*?\n  \}\n", codice, re.S).group(0)
gira = re.search(r"  const RIQUADRO = .*?\n  function faiGirare\(.*?\n  \}\n", codice, re.S).group(0)
# La pagina vuota in cui gira (app/rotte_code.py, con dentro la memoria di app/pubblicate.py), presa dai file: qui Jack non parte. Il numero
# nell'indirizzo cambia insieme a lei, se no chi l'ha gia' nel browser resterebbe a quella vecchia.
preso = lambda nome, dove: re.search(rf'^{nome} = r?\"\"\"(.*?)\"\"\"', (RADICE / "app" / dove).read_text(encoding="utf-8"), re.S | re.M).group(1)  # noqa: E731
riquadro = preso("_RIQUADRO", "rotte_code.py").replace("MEMORIA", preso("_MEMORIA", "pubblicate.py").replace("MASSIMO", "500000"))
IMPRONTE = {"1": "ffa1f27072a7", "2": "68c8c9e1b73f"}
ver(IMPRONTE.get(re.search(r'"/code/riquadro\?v=(\d+)"', gira)[1]) == hashlib.sha256(riquadro.encode()).hexdigest()[:12],
    "pagina dei programmi cambiata: cambia anche il numero «?v=» in static/code.js, e scrivi qui l'impronta nuova", hashlib.sha256(riquadro.encode()).hexdigest()[:12])
ver(codice.count("new Worker(") == 1 and "new Worker(" in funzione and 'setAttribute("sandbox", "allow-scripts")' in funzione,
    "nella pagina di Jack nessun programma parte fuori dalla cornice isolata")

SCENARI = r"""
const programma = `onmessage = async (e) => {
  const esito = {}; // </script> scritto in un programma non deve rompere niente
  for (const [nome, come] of [["legge", {}], ["coi_cookie", { credentials: "include" }], ["scrive", { method: "POST", credentials: "include", body: "{}" }]]) {
    try { esito[nome] = await (await fetch("ORIGINE/api/segreto?chi=" + e.data.chi, come)).text(); } catch { esito[nome] = "negato"; }
  }
  postMessage({ t: "out", d: esito });
};`.replace("ORIGINE", location.origin);
const risposta = (w, dato) => new Promise((si) => { w.onmessage = (e) => si(e.data.d); w.onerror = () => si("rotto"); if (dato) w.postMessage(dato); setTimeout(() => si("muto"), 9000); });
(async () => {
  const esiti = {};
  esiti.diretto = await risposta(new Worker(URL.createObjectURL(new Blob([programma]))), { chi: "diretto" });
  const w = workerIsolato(programma);
  esiti.isolato = await risposta(w, { chi: "isolato" }); // mandato prima che la cornice sia pronta
  esiti.ancora = await risposta(w, { chi: "isolato" });
  esiti.rotto = await risposta(workerIsolato("questo non e' un programma ("));
  const vera = faiGirare;
  faiGirare = (cornice, html, nonArriva) => vera(cornice, html.replace("try {", "try { Worker = null;"), nonArriva);
  esiti.negato = await risposta(workerIsolato(programma)); // un browser che nella cornice non lascia partire programmi
  faiGirare = (cornice, html, nonArriva) => { vera(cornice, html, nonArriva); cornice.src = "/niente"; };
  esiti.senza_rete = await risposta(workerIsolato(programma)); // la pagina non arriva: al suo posto quella d'errore del browser
  faiGirare = vera;
  // La pagina va a prendere per lui solo i pezzi di Python, e senza l'accesso.
  const portati = `const arrivati = {}, vuole = ["/pezzi/a.js", "/api/segreto?chi=porta", "/pezzi/../api/segreto?chi=porta", "/pezzi/manca.js"];
    onmessage = (e) => { if (!("pezzo" in e.data)) return vuole.forEach((d, n) => postMessage({ t: "porta", n, d: "ORIGINE" + d }));
      arrivati[e.data.pezzo] = e.data.dati && new TextDecoder().decode(e.data.dati); if (Object.keys(arrivati).length === 4) postMessage({ t: "out", d: arrivati }); };`;
  esiti.portati = await risposta(workerIsolato(portati.replace("ORIGINE", location.origin), location.origin + "/pezzi/"), { via: 1 });
  esiti.senza_pezzi = await risposta(workerIsolato(portati.replace("ORIGINE", location.origin)), { via: 1 });
  const infinito = workerIsolato("postMessage({ t: 'out', d: 'gira' }); for (;;) {}");
  esiti.infinito = await risposta(infinito);
  const prima = document.querySelectorAll("iframe").length;
  infinito.terminate();
  esiti.fermato = [prima, document.querySelectorAll("iframe").length];
  await fetch("/esito", { method: "POST", body: JSON.stringify(esiti) });
})().catch((e) => fetch("/esito", { method: "POST", body: JSON.stringify({ errore: String(e && e.stack || e) }) }));
"""
PAGINA = f"<!doctype html><meta charset='utf-8'><title>prova</title><body><script>\n{gira}\n{funzione}\n{SCENARI.replace('</script', '<\\/script')}\n</script></body>"
arrivate, esito, finito = [], {}, threading.Event()


class Server(http.server.BaseHTTPRequestHandler):
    def _manda(self, testo, tipo="text/plain", **altro):
        self.send_response(200)
        for nome, valore in {"Content-Type": f"{tipo}; charset=utf-8", "Content-Length": str(len(testo.encode())), **altro}.items():
            self.send_header(nome, valore)
        self.end_headers()
        self.wfile.write(testo.encode())

    def do_GET(self):
        if self.path.startswith("/api/segreto"):
            arrivate.append((self.path.split("chi=")[-1], self.command, "jack_session" in (self.headers.get("Cookie") or "")))
            self._manda("i dati dell'utente")
        elif self.path.startswith("/pezzi/"):
            arrivate.append(("pezzo", self.path, "jack_session" in (self.headers.get("Cookie") or "")))
            self._manda("ecco") if self.path == "/pezzi/a.js" else self.send_error(404)
        elif self.path.startswith("/code/riquadro"):
            self._manda(riquadro, "text/html", **{"Content-Security-Policy": "sandbox allow-scripts"})
        elif self.path == "/niente":
            self.send_error(503)
        else:
            self._manda(PAGINA, "text/html", **{"Set-Cookie": "jack_session=segreto; HttpOnly; SameSite=Lax; Path=/"})

    def do_POST(self):
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if self.path == "/esito":
            esito.update(json.loads(corpo))
            self._manda("ok")
            finito.set()
        else:
            self.do_GET()

    def log_message(self, *a):
        pass


browser = pagina_vera.trova_browser()
if browser:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(prefix="jack-isolato-", ignore_cleanup_errors=True) as profilo:
        aperto = subprocess.Popen([browser, "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync", "--disable-background-networking",
                                   "--disable-component-update", "--disable-default-apps", f"--user-data-dir={profilo}", f"http://127.0.0.1:{server.server_port}/"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        arrivato = finito.wait(60)
        aperto.kill()
        aperto.wait(20)
    server.shutdown()
    if not arrivato and not arrivate:
        print("OK   (il browser qui non parte: resta il controllo sul codice)")
    else:
        con = {(chi, metodo) for chi, metodo, cookie in arrivate if cookie}
        ver(("diretto", "GET") in con and ("diretto", "POST") in con, "(fuori dalla cornice l'accesso partirebbe: la prova guarda la cosa giusta)", arrivate)
        ver(not [x for x in con if x[0] == "isolato"], "dalla cornice nessuna richiesta porta l'accesso, nemmeno chiedendolo", arrivate)
        ver(esito.get("isolato") == {"legge": "negato", "coi_cookie": "negato", "scrive": "negato"}, "e le risposte di Jack non si leggono", esito)
        ver(esito.get("ancora") == esito.get("isolato"), "la stessa cornice serve per l'avvio dopo", esito)
        ver(esito.get("portati") == {"0": "ecco", "1": None, "2": None, "3": None} and esito.get("senza_pezzi") == {"0": None, "1": None, "2": None, "3": None}
            and not [x for x in arrivate if x[0] == "porta"] and [x for x in arrivate if x[0] == "pezzo"] and not [x for x in arrivate if x[0] == "pezzo" and x[2]],
            "la pagina porta solo i pezzi di Python, e senza l'accesso", (esito, arrivate))
        ver(esito.get("rotto") == "rotto" and esito.get("negato") == "rotto" and esito.get("senza_rete") == "rotto",
            "se il programma non si carica, il browser non lo lascia partire o manca la rete, lo si sa", esito)
        ver(esito.get("infinito") == "gira" and esito["fermato"][1] == esito["fermato"][0] - 1, "un programma senza fine si ferma e la cornice sparisce", esito)
else:
    print("OK   (nessun browser qui: resta il controllo sul codice)")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
