import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import importlib.util, os, sys, types, tempfile
from pathlib import Path
spec = importlib.util.spec_from_file_location("app_jack", str(RADICE / "scripts/app_jack.py"))
aj = importlib.util.module_from_spec(spec); spec.loader.exec_module(aj)
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
tmp = Path(tempfile.mkdtemp()); aj.DATI = tmp
aj.porta_aperta = lambda: True        # il server "c'è già"
aggiornato = []; aj.aggiorna_se_serve = lambda: aggiornato.append(1)
avvisi = []; aj.messaggio = lambda t: avvisi.append(t)
lanciati = []
class FinteProc:
    def __init__(self, args, **k): lanciati.append(args)
    def wait(self): return 0
aj.subprocess.Popen = FinteProc

def finto_webview(start_errore=None):
    w = types.ModuleType("webview"); w.settings = {}; w.calls = []
    w.create_window = lambda *a, **k: w.calls.append(("create", a, k))
    def start(**k):
        w.calls.append(("start", k))
        if start_errore: raise start_errore
    w.start = start
    return w

# A) pywebview disponibile -> finestra nativa, niente Edge
w = finto_webview(); sys.modules["webview"] = w; os.environ.pop("JACK_FINESTRA", None)
aj.trova_browser = lambda: "/bin/edge"
r = aj.main()
c = [x for x in w.calls if x[0] == "create"][0]
ok(r == 0 and c[1][1] == "http://127.0.0.1:8000/chat" and c[1][0] == "Jack", "finestra nativa su /chat con titolo Jack")
s = [x for x in w.calls if x[0] == "start"][0][1]
ok(s["private_mode"] is False and Path(s["storage_path"]).is_dir(), "profilo persistente (resti collegato)")
ok(not lanciati, "nessun browser lanciato")
ok(w.settings.get("OPEN_EXTERNAL_LINKS_IN_BROWSER") and w.settings.get("ALLOW_DOWNLOADS"), "link esterni nel browser e download consentiti")
ok(aj.IN_WINDOWS or "gui" not in s, "gui edgechromium solo su Windows")
aj.IN_WINDOWS = True; w.calls.clear(); aj.main(); ok([x for x in w.calls if x[0] == "start"][0][1].get("gui") == "edgechromium", "su Windows forza WebView2 (mai il vecchio motore IE)"); aj.IN_WINDOWS = False

# B) pywebview non installato -> Edge/Chrome in modalità app
sys.modules["webview"] = None; lanciati.clear()
r = aj.main()
ok(r == 0 and lanciati and any(a.startswith("--app=http://127.0.0.1:8000/chat") for a in lanciati[0]), "senza pywebview: ripiego su finestra 'app' del browser")

# C) WebView2 assente (start fallisce) -> ripiego + log
w = finto_webview(RuntimeError("WebView2 mancante")); sys.modules["webview"] = w; lanciati.clear()
r = aj.main()
ok(r == 0 and lanciati, "start fallito: ripiego su Edge")
ok("WebView2 mancante" in (tmp / "jack.log").read_text(), "motivo scritto nel log")

# D) forzare il browser
w = finto_webview(); sys.modules["webview"] = w; os.environ["JACK_FINESTRA"] = "browser"; lanciati.clear(); r = aj.main()
ok(lanciati and not w.calls, "JACK_FINESTRA=browser: salta la finestra nativa"); os.environ.pop("JACK_FINESTRA")

# E) niente di niente
sys.modules["webview"] = None; aj.trova_browser = lambda: None; lanciati.clear(); avvisi.clear()
r = aj.main(); ok(r == 1 and avvisi and "Edge" in avvisi[0], "nessuna finestra possibile: messaggio chiaro")

# F) server non attivo -> viene avviato, aggiornato prima, spento alla chiusura
aj.porta_aperta = lambda: False; aggiornato.clear()
class Srv:
    terminated = False
    def poll(self): return None if not self.terminated else 0
    def terminate(self): self.terminated = True
    def wait(self, timeout=None): return 0
srv = Srv(); aj.avvia_server = lambda: srv
w = finto_webview(); sys.modules["webview"] = w; r = aj.main()
ok(aggiornato and srv.terminated and r == 0, "controlla gli aggiornamenti, avvia il server e lo spegne alla chiusura della finestra")
aj.avvia_server = lambda: None; ok(aj.main() == 1, "server che non parte: esce con errore")
print("TUTTI I TEST APP JACK OK")
