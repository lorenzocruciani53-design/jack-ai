"""Le schede del Browser di Jack Code dalla parte della finestra: la classe vera Schede (desktop/schede_browser.py) con un motore, una
finestra e un Windows finti. Nessuna finestra e nessun browser: gira ovunque. La pagina e' in test_pannello_schede_pagina.py."""
import json
import pathlib
import sys
import threading
import time
import types

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE), str(RADICE / "desktop")]
ok = True


def ver(si, cosa, extra=""):
    global ok
    print(("OK   " if si else "FAIL ") + cosa, "" if si else f"[{extra}]")
    ok &= bool(si)


# ---------------------------------------------------------------- il motore e la finestra finti

class Evento(list):
    def __iadd__(self, f):
        self.append(f)
        return self

    def __call__(self, *a):
        for f in list(self):
            f(*a)


class Rettangolo(tuple):
    def __new__(cls, *misure):
        return super().__new__(cls, misure)


class Subito:
    """Un'attivita' di .NET gia' finita."""

    def __init__(self, r=None):
        self.Result, self.IsFaulted, self.IsCanceled = r, False, False

    def ContinueWith(self, f):
        f(self)


class Motore:
    """CoreWebView2: quello che serve a Schede."""

    def __init__(self):
        self.Settings, self.Source, self.DocumentTitle, self.FaviconUri = types.SimpleNamespace(), "about:blank", "", ""
        self.CanGoBack = self.CanGoForward = False
        self.andato = []
        self.nome = f"T{id(self)}"
        for e in ("NewWindowRequested", "WindowCloseRequested", "DocumentTitleChanged", "SourceChanged", "HistoryChanged", "FaviconChanged",
                  "NavigationStarting", "ContentLoading", "NavigationCompleted", "ProcessFailed"):
            setattr(self, e, Evento())

    def Navigate(self, u):
        self.andato.append(u)
        self.NavigationStarting(self, types.SimpleNamespace(Uri=u, Cancel=False))

    def arriva(self, u):
        """La pagina risponde: prima di qui il sito e' ancora quello vecchio."""
        self.Source = u
        self.SourceChanged(self, None)
        self.NavigationCompleted(self, types.SimpleNamespace(IsSuccess=True, WebErrorStatus=""))

    def Reload(self):
        self.andato.append("RICARICA")

    def CallDevToolsProtocolMethodAsync(self, *_):
        return Subito(json.dumps({"targetInfo": {"targetId": self.nome}}))


class Vista:
    """WebView2, il controllo: «acceso» = il motore parte appena glielo si chiede."""
    acceso, n = True, 100

    def __init__(self):
        Vista.n += 1
        self.mano, self.CoreWebView2, self.Bounds, self.Visible, self.ZoomFactor = Vista.n, None, Rettangolo(0, 0, 0, 0), True, 1.0
        self.Handle = types.SimpleNamespace(ToInt64=lambda m=self.mano: m)
        self.DeviceDpi = 96   # dice sempre cosi', in un programma come Jack.exe
        self.CoreWebView2InitializationCompleted, self.KeyDown = Evento(), Evento()

    Left, Width = property(lambda self: self.Bounds[0]), property(lambda self: self.Bounds[2])

    def EnsureCoreWebView2Async(self, _):
        if Vista.acceso:
            self.accendi()

    def accendi(self, bene=True):
        self.CoreWebView2 = Motore() if bene else None
        self.CoreWebView2InitializationCompleted(self, types.SimpleNamespace(IsSuccess=bene))

    def PointToScreen(self, _):
        return types.SimpleNamespace(X=200 + self.Bounds[0], Y=100 + self.Bounds[1])

    def BringToFront(self):
        pass

    Focus = Dispose = BringToFront


class Generica:
    """Action[…], Task[…]: qui basta la funzione."""

    def __class_getitem__(cls, _):
        return cls

    def __new__(cls, f):
        return f


def modulo(nome, **cose):
    m = types.ModuleType(nome)
    m.__dict__.update(cose)
    sys.modules[nome] = m


modulo("System", Action=Generica, String=str)
modulo("System.Drawing", Rectangle=Rettangolo, Point=lambda x, y: (x, y))
modulo("System.Threading")
modulo("System.Threading.Tasks", Task=Generica)
for nome in ("Microsoft", "Microsoft.Web", "Microsoft.Web.WebView2"):
    modulo(nome)
modulo("Microsoft.Web.WebView2.WinForms", CoreWebView2CreationProperties=types.SimpleNamespace, WebView2=Vista)

import schede_browser as sb  # noqa: E402


class Schermo:
    """user32: la finestra di Jack (1) e' ingrandita «quanto» volte rispetto a quello che Windows racconta a Jack.exe."""

    def __init__(self, vista=lambda: None, quanto=1.0):
        self.vista, self.quanto, self.sopra, self.veri, self.stili = vista, quanto, lambda x, y: 1, [None], {}
        self.davanti, self.fuoco = 1, 0   # la finestra in primo piano, e il riquadro dove finiscono i tasti

    def SetThreadDpiAwarenessContext(self, quale):
        self.veri.append(quale)
        return self.veri[-2] or 77

    def GetWindowRect(self, _, r):
        q, b = self.quanto if self.veri[-1] == -4 else 1, self.vista().Bounds
        r._obj.left, r._obj.top, r._obj.right, r._obj.bottom = (round(q * z) for z in (200 + b[0], 100 + b[1], 200 + b[0] + b[2], 100 + b[1] + b[3]))
        return 1

    def WindowFromPoint(self, p):
        return self.sopra(p.x, p.y)

    def GetAncestor(self, h, _):
        return h

    def GetWindowLongW(self, h, _):
        return self.stili.get(h, 0)

    def GetForegroundWindow(self):
        return self.davanti

    def GetWindowThreadProcessId(self, *_):
        return 5

    def GetGUIThreadInfo(self, _, f):
        f._obj.fuoco = self.fuoco
        return 1

    def IsChild(self, padre, figlio):
        return figlio == padre * 10   # il motore disegna in una finestra dentro la sua


def finestra():
    pagina = Vista()
    pagina.accendi()
    nativa = types.SimpleNamespace(BeginInvoke=lambda f: f(), webview=pagina, WindowState="Normal", Handle=types.SimpleNamespace(ToInt64=lambda: 1),
                                   Controls=types.SimpleNamespace(Add=lambda v: None, Remove=lambda v: None))
    return types.SimpleNamespace(native=nativa, events=types.SimpleNamespace(closed=threading.Event()))


def nuove(chat="c"):
    """(schede, notizie mandate alla pagina), con una sessione aperta e il riquadro al suo posto."""
    detto: list = []
    s = sb.Schede(finestra(), "x", detto.append)
    s.pagina_nuova()
    if chat:
        s.comando({"fai": "sessione", "chat": chat, "mostra": True})
        s.comando(POSTO)
    return s, detto


def apri(s, url):
    x = s.schede[s.comando({"fai": "nuova", "url": url})["n"]]
    if m := x["v"].CoreWebView2:
        m.arriva(sb.indirizzo(url))
    return x


def chiede(s, x, url="https://altro.it/", **cose):
    """Il sito della scheda x vuole aprirne un'altra (un link, window.open). Ritorna la sua richiesta."""
    r = types.SimpleNamespace(**{"Uri": url, "Handled": False, "IsUserInitiated": True, "NewWindow": None,
                                 "GetDeferral": lambda: types.SimpleNamespace(Complete=lambda: None), **cose})
    x["v"].CoreWebView2.NewWindowRequested(None, r)
    return r


def mani(s, fai, x, **c):
    return s.rispondi({"fai": fai, "bersaglio": x["bersaglio"], **c})


POSTO = {"fai": "posto", "x": 400, "y": 80, "w": 480, "h": 400, "dpr": 1.25}

# ---------------------------------------------------------------- dov'e' la pagina sullo schermo, per la freccia
s, d = nuove()
x = apri(s, "https://verdolini.it/")
sb._windows = lambda u=Schermo(lambda: x["v"]): u
u = sb._windows()
p = mani(s, "lavora", x)
ver(p["ok"] and (p["x"], p["y"]) == (700, 200) and abs(p["dpr"] - 1.25) < 1e-9, "schermo al 125%: la scala e' quella vera, non quella di DeviceDpi", p)
x["v"].ZoomFactor = 1.5
ver(abs(mani(s, "lavora", x)["dpr"] - 1.875) < 1e-9, "con la pagina ingrandita anche", mani(s, "lavora", x))
x["v"].ZoomFactor = 1.0
s.comando({**POSTO, "dpr": 1.5})
ver(abs(mani(s, "lavora", x)["dpr"] - 1.5) < 1e-9, "e al 150%", mani(s, "lavora", x))
s.finestra.native.webview.ZoomFactor = 1.2
s.comando({**POSTO, "dpr": 1.5})
ver(abs(mani(s, "lavora", x)["dpr"] - 1.25) < 1e-9, "lo zoom della pagina di Jack non e' quello del sito", mani(s, "lavora", x))
s.finestra.native.webview.ZoomFactor = 1.0
s.comando(POSTO)
u.quanto = 1.5   # un secondo schermo, ingrandito in un altro modo: Windows a Jack.exe racconta misure aggiustate
p = mani(s, "lavora", x)
ver((p["x"], p["y"], p["w"]) == (1050, 300, 900) and abs(p["dpr"] - 1.875) < 1e-9, "due schermi diversi: punti e scala veri", p)
ver(u.veri[-1] == 77 and u.veri.count(-4) == u.veri.count(77), "e il filo della finestra torna sempre com'era", u.veri)
u.quanto = 1.0
u.sopra = lambda x, y: 9
p = mani(s, "lavora", x)
ver(p == {"ok": True}, "un'altra finestra sta davanti: niente posto, niente freccia", p)
u.stili[9] = 0x08080088
u.sopra = lambda x, y: 9 if y < 500 else 1
ver(mani(s, "lavora", x).get("dpr"), "la scheda della cornice di Jack non conta come una finestra davanti")
u.sopra = lambda x, y: 1

# «dove»: solo la domanda, ogni secondo, senza tenere sveglia la scheda e senza ridisegnare la striscia
x["jack"] = 5.0
d.clear()
p = mani(s, "dove", x)
ver(p.get("dpr") and p["x"] == 700 and x["jack"] == 5.0 and not d, "«dove» non segna che Jack ci lavora e non manda notizie", [p, x["jack"], d])
altra = apri(s, "https://altro.it/")
ver(mani(s, "dove", x) == {} and mani(s, "dove", altra).get("dpr"), "e risponde solo per la scheda davanti")
s.finestra.native.WindowState = "Minimized"
ver(mani(s, "dove", altra) == {}, "niente con la finestra ridotta a icona")
s.finestra.native.WindowState = "Normal"

# ---------------------------------------------------------------- l'utente sta scrivendo proprio li'?
u.fuoco = altra["v"].mano * 10
ver(mani(s, "scrive", altra) == {"si": True}, "l'utente scrive nella pagina davanti")
ver(mani(s, "scrive", x) == {"si": False}, "non in quella dietro")
u.davanti = 9
ver(mani(s, "scrive", altra) == {"si": False}, "e non se intanto e' in un altro programma")
u.davanti, u.fuoco = 1, s.finestra.native.webview.mano * 10
ver(mani(s, "scrive", altra) == {"si": False}, "ne' se sta scrivendo in chat")

# ---------------------------------------------------------------- la scheda nata dal clic di Jack, non quella che aveva aperto l'utente
s, d = nuove()
x = apri(s, "https://verdolini.it/risultati")
chiede(s, x)
dal = time.time() + 0.001
time.sleep(0.02)
ver(mani(s, "figlia", x, dal=dal) == {} and mani(s, "figlia", x) == {}, "una scheda aperta prima del gesto e' dell'utente: non si da', e si scorda")
chiede(s, x)
nata = s.schede[s.scelta["c"]]
ver(mani(s, "figlia", x, dal=dal) == {"bersaglio": nata["bersaglio"]}, "quella nata dal gesto si'")
ver(mani(s, "figlia", x, dal=dal) == {}, "una volta sola")
chiede(s, x)
ver(mani(s, "figlia", x).get("bersaglio"), "e senza dire da quando, come prima")

# ---------------------------------------------------------------- la pagina di Jack comincia ad andare altrove, e poi resta
s, d = nuove()
x = apri(s, "https://verdolini.it/")
di_jack = s.finestra.native.webview.CoreWebView2
di_jack.Navigate("mailto:info@verdolini.it")
ver(x["v"].Left == 500 and s.comando({"fai": "ricarica", "n": x["n"]})["ok"], "«Apri nella posta»: il sito resta al suo posto e si usa ancora", x["v"].Bounds)
di_jack.ContentLoading(None, None)
ver(x["v"].Left < 0 and not s.chat, "una pagina nuova davvero: le schede aspettano che dica dove metterle", x["v"].Bounds)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
