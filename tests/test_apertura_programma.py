"""Il programma sul computer (24/12/2026, Lorenzo: niente scritte d'attesa coi puntini, niente stile di sistema). Aprendo c'e' il
logo, nel tema scelto, e da li' continua la pagina; senza rete Jack entra lo stesso; la domanda prima di collegare il computer ha lo
stile dell'app. Qui niente finestre vere: si leggono i file e si provano le decisioni con una finestra finta."""
import ast, json, os, pathlib, re, sys, tempfile, threading, time, types

RADICE = pathlib.Path(__file__).resolve().parent.parent
_dati = pathlib.Path(tempfile.mkdtemp(prefix="jack_programma_"))
os.environ.update(LOCALAPPDATA=str(_dati), JACK_PC_DATI=str(_dati / "Jack"), JACK_INDIRIZZO="https://jack.prova", HOME=str(_dati))
sys.path[:0] = [str(RADICE), str(RADICE / "desktop")]
import sigla  # noqa: E402
import jack_windows as jw  # noqa: E402

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# ---- le scritte
BRUTTA = re.compile(r"(?i:sto aprendo|si sta avviando|svegliando|non e' riuscito|[a-zàèéìòù]{3}[^<>\n]*(?:…|\.\.\.)\s*(?:$|<))|(?:^|>)\s*(?:Errore\b|Caricamento\b)")

def scritte(file: pathlib.Path):
    """I testi di un file Python, senza le spiegazioni in cima a moduli e funzioni."""
    albero = ast.parse(file.read_text(encoding="utf-8"))
    spiegazioni = {id(n.body[0].value) for n in ast.walk(albero) if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                   and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    return [n.value for n in ast.walk(albero) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in spiegazioni]

chk("le scritte di prima si riconoscono", all(map(BRUTTA.search, ("Sto aprendo Jack…", "<small>Si sta avviando</small>", "Mi collego a Jack…", "Jack online non risponde: riprovo…"))))
file = [RADICE / "desktop" / "jack_windows.py", RADICE / "desktop" / "sigla.py", RADICE / "scripts" / "scripts" / "app_jack.py", RADICE / "app" / "agente_pc.py"]
trovate = [f"{f.name}: {t[:90]!r}" for f in file for t in scritte(f) if BRUTTA.search(t)]
chk("nel programma nessuna scritta d'attesa, coi puntini o «Errore»", not trovate, trovate[:6])
CHIARO, SCURO = {**sigla.CHIARO, "scuro": False}, {**sigla.SCURO, "scuro": True}
def leggibile(pagina): return " ".join(re.sub(r"<title>.*?</title>|<style>.*?</style>|<script>.*?</script>|<[^>]+>", " ", pagina, flags=re.S).split())
chk("aprendo c'e' solo il logo, nessuna parola", leggibile(sigla.apertura(CHIARO)) == "" and "<svg" in sigla.apertura(SCURO), leggibile(sigla.apertura(CHIARO)))
chk("se non parte lo dice, coi dettagli ripuliti", leggibile(sigla.non_aperto(CHIARO, "No module <b>x</b>")) == "Jack non si è aperto Chiudilo e riaprilo. Dettagli No module &lt;b&gt;x&lt;/b&gt;", leggibile(sigla.non_aperto(CHIARO, "No module <b>x</b>")))
chk("senza rete: lo dice e prova da sola", all(x in sigla.senza_rete("https://jack.prova") for x in ("Connessione assente", "https://jack.prova/salute", 'entra("https://jack.prova/chat#aperta")')) and "function entra(u)" in sigla.apertura(CHIARO))

# ---- lo stesso disegno e gli stessi colori della pagina che viene dopo: se cambiano la', cambiano anche qui
base = (RADICE / "static" / "stile-base.css").read_text(encoding="utf-8")
qui, la = [m.start() for m in re.finditer(r"(?m)^\s*--bg:", base)][:2]  # prima il chiaro, poi lo scuro
chiaro, scuro = base[qui:la], base[la:]
nella_pagina = {"fondo": "--bg-lato", "scheda": "--bg-card", "tenue": "--bg-tenue", "testo": "--testo", "muto": "--muto", "bordo": "--bordo"}
diversi = [(nome, var) for tema, css in ((sigla.CHIARO, chiaro), (sigla.SCURO, scuro)) for nome, var in nella_pagina.items()
           if (re.search(rf"{var}:\s*(#[0-9a-fA-F]{{6}})", css) or [None, ""])[1].lower() != tema[nome]]
chk("i colori sono quelli dell'app", not diversi, diversi)
pagina, stile = (RADICE / "static" / "chat.html").read_text(encoding="utf-8"), (RADICE / "static" / "stile-chat.css").read_text(encoding="utf-8")
segno = re.search(r'<svg class="apertura-logo".*?</svg>', pagina, re.S)[0]
def forma(svg): return re.search(r'viewBox="([^"]+)"', svg)[1], sorted(re.findall(r'<ellipse rx="([\d.]+)" ry="([\d.]+)" transform="rotate\((-?\d+)\)"', svg)), sorted(re.findall(r'<circle[^>]* r="([\d.]+)"', svg)), re.search(r'rx="(32[\d.]*)"', svg)[1]
chk("il logo e' lo stesso della pagina", forma(segno) == forma(sigla.LOGO), (forma(segno), forma(sigla.LOGO)))
chk("...grande uguale", re.search(r"\.apertura-logo \{ width: (\d+)px; height: (\d+)px", stile).groups() == re.search(r"\.logo\{flex:none;width:(\d+)px;height:(\d+)px", sigla.apertura(CHIARO)).groups())
sigla_js = (RADICE / "static" / "apertura.js").read_text(encoding="utf-8")
chk("...e la pagina che arriva dopo non lo rifa' entrare", f"/^{sigla.DA_QUI}(?:=(" in sigla_js and "#apertura.segue" in stile)
def orbita(css, nome): return re.sub(r"0(?=\.)|\s", "", re.search(rf"\.{nome}\s*\{{\s*animation:\s*[\w-]*{nome}([^;}}]+)", css)[1]), re.sub(r"\s|;", "", re.search(rf"@keyframes [\w-]*{nome}\s*\{{\s*to\s*\{{([^}}]+)", css)[1])
chk("...e il pianeta continua lo stesso giro da dov'era", all(orbita(stile, n) == orbita(sigla.apertura(CHIARO), n) for n in ("giro", "contro")) and re.search(r'<g transform="translate\(50 50\) rotate.*?</g></g></g></g></g>', segno, re.S)[0] == re.search(r'<g transform="translate\(50 50\) rotate.*?</g></g></g></g></g>', sigla.LOGO, re.S)[0],
    [(orbita(stile, n), orbita(sigla.apertura(CHIARO), n)) for n in ("giro", "contro")])

# ---- il tema: quello che arriva dalla pagina non e' fidato, si tengono due si'/no e un colore
c = _dati / "tema"; c.mkdir()
sigla._sistema_scuro = lambda: True
chk("la prima volta: come il computer", sigla.colori(c)["scuro"] is True and sigla.vista(c) == "")
sigla.ricorda(c, {"scuro": False, "auto": False, "accento": "#0F766E", "altro": "x" * 9999}, "https://jack.prova")
chk("scelto il chiaro, si riapre chiaro col suo colore", sigla.colori(c)["fondo"] == sigla.CHIARO["fondo"] and sigla.colori(c)["accento"] == "#0F766E" and sigla.vista(c) == "https://jack.prova", sigla.colori(c))
chk("si tiene solo quello che serve", set(json.loads((c / "aspetto.json").read_text())) == {"da", "scuro", "auto", "accento"})
sigla.ricorda(c, {"scuro": False, "auto": True, "accento": "#2563eb"}, "https://jack.prova")
chk("automatico: decide il computer", sigla.colori(c)["scuro"] is True and sigla.colori(c)["accento"] == sigla.SCURO["accento"])
sigla._sistema_scuro = lambda: None
chk("...e se non lo dice, l'ultimo visto", sigla.colori(c)["scuro"] is False)
sigla.ricorda(c, {"scuro": "si", "accento": "#fff}</style><script>alert(1)</script>"}, "https://jack.prova")
chk("un colore che non e' un colore non entra", sigla.colori(c)["accento"] == sigla.CHIARO["accento"] and "script" not in (c / "aspetto.json").read_text())
for storto in ("", "[]", "{", '{"scuro": 1, "accento": 7, "da": null}', '"x"'):
    (c / "aspetto.json").write_text(storto); chk(f"file rovinato ({storto or 'vuoto'}): si apre lo stesso", sigla.colori(c)["fondo"] == sigla.CHIARO["fondo"], sigla.colori(c))
for strano in (None, 3, "x", []):
    sigla.ricorda(c, strano, "https://jack.prova")
chk("una pagina che manda sciocchezze non rompe niente", sigla.colori(c)["fondo"] == sigla.CHIARO["fondo"])


# ---- una finestra finta: si segna che cosa le chiedono
class Evento(threading.Event):
    def __init__(self): super().__init__(); self.chi = []
    def __iadd__(self, f): self.chi.append(f); return self
    def __isub__(self, f): self.chi.remove(f); return self
    def scatta(self): self.set(); [f() for f in list(self.chi)]
class Finestra:
    x = y = 100; width, height = 1200, 820
    def __init__(self): self.events = types.SimpleNamespace(loaded=Evento(), shown=Evento(), closed=Evento(), before_show=Evento()); self.fatto = []; self.events.loaded.set(); self.events.shown.set()
    def load_url(self, u): self.fatto.append(("va", u))
    def run_js(self, s): self.fatto.append(("va", re.search(r'entra.*\("(https://[^"]+)"\)$', s)[1]))
    def evaluate_js(self, s): self.fatto.append(("dice", "Connessione assente" in s))
    def destroy(self): self.fatto.append(("chiusa", True))
def bussa(risponde, senza_rete): return types.SimpleNamespace(risposto=types.SimpleNamespace(wait=lambda s: time.sleep(min(s, 0.02)) or risponde), manca_rete=senza_rete)

for nome, risponde, senza_rete, gia, atteso in (
        ("Jack risponde: si entra", True, False, False, ("va", "https://jack.prova/chat#aperta")),
        ("senza rete, gia' usato qui: si entra lo stesso", False, True, True, ("va", "https://jack.prova/chat#aperta")),
        ("senza rete, la prima volta: lo dice", False, True, False, ("dice", True)),
        ("Jack ci mette tanto, la prima volta: si aspetta col logo, poi lo dice", False, False, False, ("dice", True))):
    f, jw.gia_aperto = Finestra(), lambda gia=gia: gia; t = time.monotonic(); jw.apri_jack(f, bussa(risponde, senza_rete), subito=0.1, poi=0.5); s = time.monotonic() - t
    chk(nome, f.fatto == [atteso] and (s < 0.4 if risponde or senza_rete or gia else s >= 0.5), (f.fatto, round(s, 2)))


# ---- la domanda prima di collegare il computer
class Os:  # le finestre di Jack per la domanda ci sono solo su Windows: qui si prova la decisione, ovunque girino le prove
    name = "nt"
    def __getattr__(self, n): return getattr(os, n)
jw.os, vero_os, vero_linux, jw.LINUX = Os(), jw.os, jw.LINUX, False
sigla.arrotonda = lambda f: None
aperte = []
def crea(titolo, js_api=None, html="", **k):
    f = Finestra(); f.ponte, f.html, f.opzioni = js_api, html, k; aperte.append(f)
    if FA: threading.Timer(0.05, lambda: FA(f)).start()
    return f
sys.modules["webview"] = types.SimpleNamespace(renderer="edgechromium", create_window=crea)
madre = jw._FINESTRA["f"] = Finestra(); jw.ATTESA_CONFERMA = 0.4
native = []; jw._chiedi_windows = lambda testo: native.append(testo) or False
for nome, FA, vale in (("si'", lambda f: f.ponte.rispondi(True), True), ("no", lambda f: f.ponte.rispondi(False), False), ("chiusa", lambda f: f.events.closed.scatta(), False),
                       ("nessuna risposta", None, False), ("chiusa la finestra di Jack", lambda f: madre.events.closed.scatta(), False), ("un si' che non e' un si'", lambda f: f.ponte.rispondi("true"), False),
                       ("prima no, poi si'", lambda f: (f.ponte.rispondi(False), f.ponte.rispondi(True)), False)):
    r = jw.chiedi_sul_pc("mario.verdolini"); chk(f"domanda, {nome}: {'collega' if vale else 'non collega'}", r is vale and ("chiusa", True) in aperte[-1].fatto and not native, (r, native))
chk("non resta appesa a niente", madre.events.closed.chi == [])
FA = lambda f: f.ponte.rispondi(False)
jw.chiedi_sul_pc('<img src=x onerror="window.pywebview.api.rispondi(true)">')
chk("il nome di un account non diventa codice della pagina", "<img" not in aperte[-1].html and "&lt;img" in aperte[-1].html)
chk("la domanda sta davanti e non e' una pagina di Jack", aperte[-1].opzioni.get("on_top") and "url" not in aperte[-1].opzioni and "__" not in re.sub(r"<script>.*?</script>", "", aperte[-1].html, flags=re.S))
sys.modules["webview"].renderer = "mshtml"; n = len(aperte)
chk("senza il motore giusto la fa il computer, e senza si' non si collega", jw.chiedi_sul_pc("mario.verdolini") is False and len(aperte) == n and len(native) == 1 and "mario.verdolini" in native[0], native)
jw.LINUX = True; jw._chiedi_jack = lambda nome: None; jw._chiedi_linux = lambda testo: native.append(testo) or False; jw.os = types.SimpleNamespace(name="posix")
chk("su Linux, dove la finestrella legge i segni come una pagina, dal nome si tolgono", jw.chiedi_sul_pc('<b>luca</b> & "co"') is False and "«bluca/b  \"co\"»" in native[-1] and not set("<>&") & set(native[-1]), native[-1])
jw.os, jw.LINUX = vero_os, vero_linux

# ---- la barra: Windows riempie la finestra ancora vuota col colore del bordo, che all'inizio e' quello dello sfondo
import ctypes  # noqa: E402
presi, vere = {}, getattr(ctypes, "windll", None)
ctypes.windll = types.SimpleNamespace(dwmapi=types.SimpleNamespace(DwmSetWindowAttribute=lambda h, a, v, n: presi.update({a: v._obj.value})))
sigla.os, f, coppie = Os(), Finestra(), []; f.native = types.SimpleNamespace(Handle=types.SimpleNamespace(ToInt64=lambda: 7))
for comparsa in (False, True):
    f.events.shown.is_set = lambda si=comparsa: si; presi.clear(); sigla.barra(f, SCURO); coppie.append((presi.get(35), presi.get(34)))
chk("il bordo prende il suo colore solo quando la finestra e' comparsa (prima ci sarebbe un lampo)", coppie[0][0] == coppie[0][1] == coppie[1][0] == 0x110B09 and coppie[1][1] == 0x372721, coppie)
sigla.os = os
if vere is None: del ctypes.windll
else: ctypes.windll = vere

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
