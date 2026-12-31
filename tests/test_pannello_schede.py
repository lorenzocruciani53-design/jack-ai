"""Le schede del Browser di Jack Code dalla parte della finestra: la classe vera Schede (desktop/schede_browser.py) con un motore, una
finestra e un Windows finti. Nessuna finestra e nessun browser: gira ovunque. La pagina e' in test_pannello_schede_pagina.py."""
import base64
import io
import itertools
import json
import os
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


coda: list = []   # quello che il motore vero dice un attimo dopo, quando il filo della finestra torna libero


def gira(f):
    f()
    while coda:
        coda.pop(0)()


class Motore:
    """CoreWebView2: quello che serve a Schede."""
    nomi, pulite = itertools.count(1), []

    def __init__(self):
        self.Settings, self.Source, self.DocumentTitle, self.FaviconUri = types.SimpleNamespace(), "about:blank", "", ""
        self.CanGoBack = self.CanGoForward = False
        self.andato, self.finite, self.detti, self.disegni = [], 0, [], []
        self.IsSuspended = self.IsDocumentPlayingAudio = self.ContainsFullScreenElement = False
        self.resta = False   # l'utente risponde «Annulla» a «Vuoi uscire dal sito?»
        self.nome = f"T{next(Motore.nomi)}"
        self.Profile = types.SimpleNamespace(ClearBrowsingDataAsync=lambda: Motore.pulite.append(self.andato[-1]) or Subito())
        for e in ("NewWindowRequested", "WindowCloseRequested", "DocumentTitleChanged", "SourceChanged", "HistoryChanged", "FaviconChanged",
                  "NavigationStarting", "ContentLoading", "NavigationCompleted", "ProcessFailed", "DownloadStarting", "ContainsFullScreenElementChanged"):
            setattr(self, e, Evento())

    def Navigate(self, u):
        if "%" in u.split("?")[0]:
            raise ValueError("Valore non compreso nell'intervallo previsto.")
        if self.resta or "#" in u and u.split("#")[0] == self.Source.split("#")[0]:   # o un altro punto della stessa pagina: non parte niente
            if not self.resta and u != self.Source:
                self.Source = u
                coda.append(lambda: self.SourceChanged(self, None))
            return
        if len(self.andato) > self.finite:   # quella di prima non e' ancora arrivata: il motore la ferma, e poi parte la nuova
            coda.append(lambda: self.finita(False))
        self.andato.append(u)
        coda.append(lambda: self.NavigationStarting(self, types.SimpleNamespace(Uri=u, Cancel=False)))
        if u == "about:blank":
            coda.append(lambda: self.arriva(u))

    def finita(self, bene=True):
        self.finite = len(self.andato)
        self.NavigationCompleted(self, types.SimpleNamespace(IsSuccess=bene, WebErrorStatus="Unknown" if bene else "ConnectionAborted"))

    def arriva(self, u):
        """La pagina risponde: prima di qui il sito e' ancora quello vecchio."""
        self.Source = u
        self.SourceChanged(self, None)
        self.finita()

    def TrySuspendAsync(self):
        if self.vista.Visible:
            raise ValueError("La scheda si vede")
        self.IsSuspended = True

    def Resume(self):
        self.IsSuspended = False

    def Reload(self):
        self.andato.append("RICARICA")
        coda.append(lambda: self.NavigationStarting(self, types.SimpleNamespace(Uri=self.Source, Cancel=False)))

    def GetFaviconAsync(self, _):
        """L'icona del sito, o quella uguale per tutti se non ce l'ha. Arriva quando la si legge: «disegni» sono le richieste in corso."""
        self.disegni.append(attesa := types.SimpleNamespace(uri=self.FaviconUri))
        attesa.ContinueWith = lambda f: setattr(attesa, "arriva", lambda b: f(types.SimpleNamespace(Result=types.SimpleNamespace(CopyTo=lambda x: x.write(b)))))
        return attesa

    def intero(self, si):
        """Un video chiede tutto lo schermo, o lo lascia (Esc)."""
        self.ContainsFullScreenElement = si
        gira(lambda: self.ContainsFullScreenElementChanged(self, None))

    def ExecuteScriptAsync(self, cosa):
        assert cosa == "document.exitFullscreen()"
        coda.append(lambda: self.intero(False))

    def sito_con(self, icona):
        self.FaviconUri = icona
        self.FaviconChanged(self, None)

    def CallDevToolsProtocolMethodAsync(self, nome, cosa):
        self.detti.append((nome, json.loads(cosa)))
        return Subito(json.dumps({"targetInfo": {"targetId": self.nome}}))


class Vista:
    """WebView2, il controllo. «acceso»: il motore parte appena glielo si chiede (None = ci mette un attimo, False = non parte)."""
    acceso, n, fuoco = True, 100, None   # «fuoco»: quella che ha la tastiera

    def __init__(self):
        Vista.n += 1
        self.CoreWebView2 = None
        self.mano, self.Bounds, self.Visible, self.ZoomFactor = Vista.n, Rettangolo(0, 0, 0, 0), True, 1.0
        self.Handle = types.SimpleNamespace(ToInt64=lambda m=self.mano: m)
        self.DeviceDpi = 96   # dice sempre cosi', in un programma come Jack.exe
        self.CoreWebView2InitializationCompleted, self.KeyDown = Evento(), Evento()

    @property
    def Visible(self):
        return self._visibile

    @Visible.setter
    def Visible(self, si):
        self._visibile = si
        if si and self.CoreWebView2:   # quella che si vede e' sveglia
            self.CoreWebView2.IsSuspended = False

    Left, Width = property(lambda self: self.Bounds[0]), property(lambda self: self.Bounds[2])

    def EnsureCoreWebView2Async(self, _):
        if Vista.acceso is not None:
            self.accendi(Vista.acceso)

    def accendi(self, bene=True):
        self.CoreWebView2 = Motore() if bene else None
        if bene:
            self.CoreWebView2.vista = self
        self.CoreWebView2InitializationCompleted(self, types.SimpleNamespace(IsSuccess=bene))

    def cade(self, pezzo):
        """Un pezzo del motore si chiude. Se e' tutto, il controllo resta senza motore per sempre, come quello vero."""
        m = self.CoreWebView2
        if pezzo == "BrowserProcessExited":
            self.CoreWebView2 = None
        m.ProcessFailed(m, types.SimpleNamespace(ProcessFailedKind=pezzo))

    def PointToScreen(self, _):
        return types.SimpleNamespace(X=200 + self.Bounds[0], Y=100 + self.Bounds[1])

    def BringToFront(self):
        pass

    def Dispose(self):
        self.CoreWebView2 = None

    def Focus(self):
        if self.Visible:
            Vista.fuoco = self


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
modulo("System.Windows")
modulo("System.Windows.Forms", FormBorderStyle=types.SimpleNamespace(**{"None": "None"}), FormWindowState=types.SimpleNamespace(Normal="Normal", Maximized="Maximized"),
       Screen=types.SimpleNamespace(FromControl=lambda _: types.SimpleNamespace(Bounds=Rettangolo(0, 0, 1920, 1080))))
modulo("System.Threading")
modulo("System.Threading.Tasks", Task=Generica)
modulo("System.IO", Stream=None, MemoryStream=type("MemoryStream", (io.BytesIO,), {"Length": property(lambda f: len(f.getvalue())), "ToArray": io.BytesIO.getvalue}))
for nome in ("Microsoft", "Microsoft.Web", "Microsoft.Web.WebView2"):
    modulo(nome)
modulo("Microsoft.Web.WebView2.WinForms", CoreWebView2CreationProperties=types.SimpleNamespace, WebView2=Vista)
modulo("Microsoft.Web.WebView2.Core", CoreWebView2FaviconImageFormat=types.SimpleNamespace(Png=0))

import schede_browser as sb  # noqa: E402

fra, rimandate = sb.Schede._fra, []   # «fra un attimo» qui lo decide la prova
sb.Schede._fra = lambda self, secondi, cosa: rimandate.append(cosa)


def passa_un_attimo():
    while rimandate:
        gira(rimandate.pop(0))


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


class Casa(types.SimpleNamespace):
    """La finestra di Jack."""
    ClientRectangle = property(lambda self: Rettangolo(0, 0, *self.Bounds[2:]))


def finestra():
    pagina = Vista()
    pagina.accendi()
    nativa = Casa(BeginInvoke=gira, webview=pagina, WindowState="Normal", Handle=types.SimpleNamespace(ToInt64=lambda: 1), FormBorderStyle="Sizable",
                  Bounds=Rettangolo(60, 40, 1200, 820), RestoreBounds=Rettangolo(1, 1, 1, 1),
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
gira(lambda: di_jack.Navigate("mailto:info@verdolini.it"))
ver(x["v"].Left == 500 and s.comando({"fai": "ricarica", "n": x["n"]})["ok"], "«Apri nella posta»: il sito resta al suo posto e si usa ancora", x["v"].Bounds)
di_jack.ContentLoading(None, None)
ver(x["v"].Left < 0 and not s.chat, "una pagina nuova davvero: le schede aspettano che dica dove metterle", x["v"].Bounds)

# ---------------------------------------------------------------- l'indirizzo scritto si vede subito, e la pagina iniziale non lampeggia


def barra(d, da=0):
    """(indirizzo, carica) di ogni notizia, come li vede la pagina."""
    return [(z["url"], z["carica"]) for z in d[da:] if z["che"] == "scheda"]


s, d = nuove()
n = s.comando({"fai": "nuova", "url": ""})["n"]
x = s.schede[n]
x["v"].CoreWebView2.arriva("about:blank")
ver(d and all(z == ("", False) for z in barra(d)), "«+»: la schermata iniziale resta ferma", barra(d))
da = len(d)
s.comando({"fai": "vai", "n": n, "url": "verdolini.it"})
ver(barra(d, da)[-1] == ("https://verdolini.it", True), "l'indirizzo scritto si vede mentre il sito arriva", barra(d, da))
da = len(d)
s.comando({"fai": "vai", "n": n, "url": "altro.it"})
ver(barra(d, da)[-1] == ("https://altro.it", True), "anche se quello di prima non era ancora arrivato", barra(d, da))
x["v"].CoreWebView2.arriva("https://altro.it/")
ver(barra(d)[-1] == ("https://altro.it/", False), "arrivata, vale il suo", barra(d)[-1])
s.comando({"fai": "vai", "n": n, "url": "https://verdolini.it/listino.zip"})
x["v"].CoreWebView2.finita(False)
ver(barra(d)[-1] == ("https://altro.it/", False), "un file da scaricare: nella barra torna la pagina dove si e'", barra(d)[-1])
s.comando({"fai": "vai", "n": n, "url": "http://%"})
ver(x["v"].CoreWebView2.andato[-1] == "https://www.google.com/search?q=http%3A%2F%2F%25", "un indirizzo scritto male si cerca", x["v"].CoreWebView2.andato)
passa_un_attimo()
ver(barra(d)[-1] == ("https://www.google.com/search?q=http%3A%2F%2F%25", True), "se il sito ci mette tanto resta scritto dove si va", barra(d)[-1])
x["v"].CoreWebView2.arriva("https://altro.it/")
for giro in ("un altro punto della stessa pagina", "e di nuovo lo stesso"):
    da = len(d)
    s.comando({"fai": "vai", "n": n, "url": "https://altro.it/#prezzi"})
    passa_un_attimo()
    ver(barra(d)[-1] == ("https://altro.it/#prezzi", False) and not any(c for _, c in barra(d, da)), giro + ": non parte niente, e la rotellina non gira", barra(d, da))
x["v"].CoreWebView2.resta = True
s.comando({"fai": "vai", "n": n, "url": "verdolini.it"})
ver(barra(d)[-1] == ("https://verdolini.it", False), "il sito chiede «Vuoi uscire?»: non sta ancora caricando niente", barra(d)[-1])
passa_un_attimo()
ver(barra(d)[-1] == ("https://altro.it/#prezzi", False) and not x["va"], "«Annulla»: la barra torna a dire dove si e'", barra(d)[-1])
nuova = s.schede[s.comando({"fai": "nuova", "url": ""})["n"]]
nuova["v"].CoreWebView2.resta = True
s.comando({"fai": "vai", "n": nuova["n"], "url": "verdolini.it"})
passa_un_attimo()
ver(barra(d)[-1][0] == "https://verdolini.it", "una scheda vuota su un PC lento: l'indirizzo scritto resta, anche se il motore non e' ancora partito", barra(d)[-1])

chiusa, guai = finestra(), []   # Jack si chiude mentre qualcosa aspetta il suo attimo
chiusa.native.BeginInvoke = lambda f: 1 / 0
threading.excepthook = guai.append
fra(sb.Schede(chiusa, "x", print), 0.01, lambda: None)
time.sleep(0.2)
threading.excepthook = threading.__excepthook__
ver(not guai, "e se intanto Jack si e' chiuso non succede niente", guai)

Vista.acceso = None   # la prima scheda dopo l'avvio: il motore ci mette un attimo
s, d = nuove()
n = s.comando({"fai": "nuova", "url": ""})["n"]
x = s.schede[n]
ver(s.comando({"fai": "vai", "n": n, "url": "verdolini.it"})["ok"] and barra(d)[-1] == ("https://verdolini.it", True), "scritto prima che il motore sia pronto", barra(d))
gira(x["v"].accendi)
ver(x["v"].CoreWebView2.andato == ["https://verdolini.it"] and barra(d)[-1] == ("https://verdolini.it", True), "ci va appena e' pronto", x["v"].CoreWebView2.andato)
Vista.acceso = True

# ---------------------------------------------------------------- le finestre dei siti: un documento preparato da loro (la bolletta, l'estratto conto)
s, d = nuove()
x = apri(s, "https://verdolini.it/bollette")
r = chiede(s, x, "blob:https://verdolini.it/1234")
nata = s.schede[s.scelta["c"]]
ver(nata is not x and r.NewWindow is nata["v"].CoreWebView2 and barra(d)[-1][0] == "blob:https://verdolini.it/1234", "il PDF che il sito prepara si apre in una scheda", barra(d)[-1])
for brutto in ("file:///C:/segreto.txt", "data:text/html,ciao", "edge://settings", "javascript:1"):
    r = chiede(s, x, brutto)
    ver(r.Handled and r.NewWindow is None and len(s.schede) == 2, f"{brutto.split(':')[0]}: resta fuori", len(s.schede))
chiede(s, x, "about:blank")   # window.open("") e poi ci scrive dentro: l'indirizzo resta quello, ma il documento c'e'
nata = s.schede[s.scelta["c"]]
nata["v"].CoreWebView2.DocumentTitle = "Ricevuta"
nata["v"].CoreWebView2.DocumentTitleChanged(None, None)
ver(d[-1]["url"] == "about:blank" and d[-1]["titolo"] == "Ricevuta" and s.rispondi({"fai": "davanti", "chat": "c"}) == {"bersaglio": nata["bersaglio"]},
    "una finestra vuota riempita dal sito non e' una scheda vuota: si vede, e la trova anche Jack", d[-1])

# ---------------------------------------------------------------- il motore cade, o non parte
s, d = nuove()
a, b = apri(s, "https://verdolini.it/uno"), apri(s, "https://verdolini.it/due")
vecchi = a["bersaglio"], b["bersaglio"]
da = len(d)
for x in (a, b):
    x["v"].cade("GpuProcessExited")
ver(not d[da:], "la scheda video che si riprende da sola: non si dice niente", d[da:])
b["v"].cade("RenderProcessExited")
ver(d[-1]["guasto"] == "La pagina si è bloccata" and not d[-1]["carica"], "si blocca una pagina: si dice", d[-1])
s.comando({"fai": "ricarica", "n": b["n"]})
ver(b["v"].CoreWebView2.andato[-1] == "RICARICA" and not d[-1]["guasto"], "e ricaricarla basta", d[-1])
motori = a["v"], b["v"]
for x in (a, b):
    x["v"].cade("BrowserProcessExited")
ver(d[-1]["guasto"] == "La pagina si è bloccata" and mani(s, "posto", b) == {} and not s.rispondi({"fai": "lavora", "bersaglio": vecchi[1]}),
    "cade tutto il motore: si dice, e Jack non resta attaccato alla pagina di prima", d[-1])
ver(s.comando({"fai": "ricarica", "n": b["n"]})["ok"] and b["v"] is not motori[1] and b["v"].CoreWebView2.andato == ["https://verdolini.it/due"] and not d[-1]["guasto"]
    and s.scelta["c"] == b["n"] and b["v"].Left == 500, "«Ricarica» le da' un motore nuovo: stesso posto, stesso indirizzo", [b["v"].CoreWebView2 and b["v"].CoreWebView2.andato, d[-1]])
ver(b["bersaglio"] not in ("", *vecchi), "e un nome nuovo per Jack", b["bersaglio"])
ver(a["v"] is motori[0], "le altre aspettano di essere guardate")
s.comando({"fai": "scegli", "n": a["n"]})
ver(a["v"] is not motori[0] and a["v"].CoreWebView2.andato == ["https://verdolini.it/uno"], "scelta, riparte da sola")
a["v"].cade("BrowserProcessExited")
s.comando({"fai": "vai", "n": a["n"], "url": "altro.it"})
ver(a["v"].CoreWebView2 and a["v"].CoreWebView2.andato == ["https://altro.it"], "e scrivendo un indirizzo riparte da quello", a["v"].CoreWebView2 and a["v"].CoreWebView2.andato)
a["v"].cade("BrowserProcessExited")
p = s.rispondi({"fai": "davanti", "chat": "c"})
ver(p.get("bersaglio") and p["bersaglio"] == a["bersaglio"], "«guarda questa pagina»: riparte anche per Jack", p)
for x in (a, b):
    x["v"].cade("BrowserProcessExited")
ver(s.comando({"fai": "svuota"})["ok"] and Motore.pulite == ["about:blank"] and not s.schede, "«Esci da tutti i siti» funziona anche dopo, senza passare dai siti", Motore.pulite)

Vista.acceso = False
s, d = nuove()
x = s.schede[s.comando({"fai": "nuova", "url": "verdolini.it"})["n"]]
primo = x["v"]
ver(not any(z["guasto"] for z in d), "il motore non parte: si riprova prima di dirlo", d)
passa_un_attimo()
ver(d[-1]["guasto"] == "Il browser non è partito" and not d[-1]["carica"] and x["v"] is not primo, "non parte nemmeno dopo: si dice, e la rotellina si ferma", d[-1])
Vista.acceso = True
s.comando({"fai": "ricarica", "n": x["n"]})
ver(x["v"].CoreWebView2 and x["v"].CoreWebView2.andato == ["https://verdolini.it"] and not d[-1]["guasto"], "«Ricarica» riprova, con l'indirizzo che si era scritto", d[-1])

# ---------------------------------------------------------------- le finestre che un sito apre da solo, e la strada del ritorno
s, d = nuove()
x = apri(s, "https://verdolini.it/")
da = len(d)
r = chiede(s, x, "https://pubblicita.it/", IsUserInitiated=False)
ver(r.Handled and r.NewWindow is None and len(s.schede) == 1 and d[-1]["fermata"] == "https://pubblicita.it/", "senza un clic non si apre: lo si dice alla pagina", d[da:])
da = len(d)
chiede(s, x, "https://pubblicita.it/2", IsUserInitiated=False)
ver(not d[da:], "una volta per pagina")
s.comando({"fai": "aprila", "n": x["n"]})
ver(x["v"].CoreWebView2.detti[-1] == ("Runtime.evaluate", {"expression": 'window.open("https://pubblicita.it/")', "userGesture": True}) and not d[-1]["fermata"],
    "«Aprila» la fa riaprire al sito, col permesso", x["v"].CoreWebView2.detti[-1])
chiede(s, x, "", IsUserInitiated=False)
ver(d[-1]["fermata"] == "about:blank", "una finestra vuota: si dice lo stesso")
s.comando({"fai": "vai", "n": x["n"], "url": "https://verdolini.it/altro"})
ver(not d[-1]["fermata"], "e cambiando pagina il messaggio se ne va")
mani(s, "lavora", x)
chiede(s, x, "https://verdolini.it/fattura", IsUserInitiated=False)
ver(len(s.schede) == 2, "dove lavora Jack si apre: un suo clic per script non conta come un gesto")

s, d = nuove()
uno, due = apri(s, "https://verdolini.it/"), apri(s, "https://altro.it/")
s.comando({"fai": "scegli", "n": uno["n"]})
chiede(s, uno, "https://accesso.it/")
tre = s.scelta["c"]
s.schede[tre]["v"].CoreWebView2.WindowCloseRequested(None, None)
ver(tre not in s.schede and s.scelta["c"] == uno["n"], "chiusa la finestrella di un accesso si torna alla pagina da cui si era partiti", s.scelta)
chiede(s, uno, "https://accesso.it/")
tre = s.scelta["c"]
s.comando({"fai": "scegli", "n": due["n"]})
s.comando({"fai": "chiudi", "n": tre})
ver(s.scelta["c"] == due["n"], "se intanto l'utente e' andato altrove, resta li'")

# ---------------------------------------------------------------- l'utente segue una guida: davanti ci passa solo quello che apre lui
s, d = nuove()
x = apri(s, "https://verdolini.it/profilo")
mani(s, "mostra", x, guida=True)
mani(s, "lavora", x)
chiede(s, x, "https://pubblicita.it/", IsUserInitiated=False)
ver(len(s.schede) == 1 and d[-1]["fermata"], "una finestra che si apre da sola no, anche se Jack tiene sveglia la pagina")
altra = s.rispondi({"fai": "nuova", "chat": "c"})["bersaglio"]
ver(altra and s.scelta["c"] == x["n"], "un'altra mano di Jack lavora dietro", s.scelta)
ver(not s.rispondi({"fai": "mostra", "bersaglio": altra})["ok"] and s.scelta["c"] == x["n"], "e non si porta davanti")
chiede(s, x, "https://verdolini.it/accesso")
nata = s.schede[s.scelta["c"]]
ver(nata["url"] == "https://verdolini.it/accesso" and mani(s, "figlia", x) == {"bersaglio": nata["bersaglio"]}, "quello che apre lui si', e la guida lo segue")
mani(s, "lavora", nata)
s.comando({"fai": "chiudi", "n": nata["n"]})
chiede(s, x, "https://pubblicita.it/", IsUserInitiated=False)
ver(s.scelta["c"] == x["n"], "chiusa, si torna alla pagina della guida, che continua")
s.rispondi({"fai": "fine_guida", "chat": "c"})
ver(s.rispondi({"fai": "mostra", "bersaglio": altra})["ok"] and s.schede[s.scelta["c"]]["bersaglio"] == altra, "finita la guida, Jack si vede di nuovo dove lavora")
mani(s, "mostra", x, guida=True)
# «Copia» in una scheda, «Incolla» in un'altra: se la tastiera era nella prima, con la guida passa alla seconda. A chi scrive in chat resta
due, u.davanti = next(q for q in s.schede.values() if q["bersaglio"] == altra), 1
prese = []
for tiene, guida, dietro in ((x["v"], True, False), (x["v"], True, True), (x["v"], False, False), (s.finestra.native.webview, True, False)):
    s.rispondi({"fai": "fine_guida", "chat": "c"})
    mani(s, "mostra", due if dietro else x)
    tiene.Focus()
    u.fuoco = tiene.mano * 10
    mani(s, "mostra", due, guida=guida)
    prese.append((Vista.fuoco is due["v"], s.scelta["c"] == due["n"]))
ver(prese == [(True, True), (True, True), (False, True), (False, True)], "la tastiera segue la guida da una scheda all'altra, ma non si toglie a chi scrive in chat", prese)
s.rispondi({"fai": "fine_guida", "chat": "c"})
mani(s, "mostra", x, guida=True)
s.comando({"fai": "chiudi", "n": x["n"]})
dopo = s.rispondi({"fai": "nuova", "chat": "c"})["bersaglio"]
ver(s.schede[s.scelta["c"]]["bersaglio"] == dopo, "chiusa la sua pagina, la guida e' finita")

# ---------------------------------------------------------------- mentre Jack pensa l'utente apre un'altra sessione, o la Chat
def si_ospita(s, chat, **c):
    return s.rispondi({"fai": "ospita", "chat": chat, **c})["si"]


def altrove(s, d, chat="b"):
    """L'utente va in un'altra sessione; ritorna da dove cominciano le notizie."""
    s.comando({"fai": "sessione", "chat": chat, "mostra": True})
    return len(d)


s, d = nuove("a")
ver(si_ospita(s, "a") and not si_ospita(s, "mai vista"), "la sessione aperta si', una mai vista qui no")
dice = lambda chat="a": {k: v for k, v in s.rispondi({"fai": "ospita", "chat": chat}).items() if v}
ver(dice() == {"si": True, "aperta": True} and not dice("mai vista"), "la stessa sessione in due finestre di Jack: si sa qual e' aperta", dice())
u.GetWindowThreadProcessId = lambda h, chi=None: chi and setattr(chi._obj, "value", os.getpid()) or 5
ver(dice() == {"si": True, "aperta": True, "in_uso": True}, "quale sta usando l'utente", dice())
apri(s, "https://verdolini.it/")
ver(dice() == {"si": True, "aperta": True, "in_uso": True, "pagina": True}, "e in quale c'e' una pagina", dice())
s.comando({"fai": "nuova", "url": ""})
ver("pagina" not in dice(), "una scheda ancora vuota non lo e'", dice())
del u.GetWindowThreadProcessId
# la finestra di Jack e' stretta (meta' schermo): chat e pagina insieme non ci stanno, e Jack lavorava in una finestra a parte che sembra il Chrome dell'utente (28/12/2026)
casa, finte = s.finestra.native, sys.modules["System.Windows.Forms"].Screen
prima_screen, finte.FromControl = finte.FromControl, lambda _: types.SimpleNamespace(WorkingArea=types.SimpleNamespace(Left=0, Top=0, Width=1536, Height=816))


def stretta(larga, sinistra, risponde=True, **altro):
    """La finestra larga cosi': la pagina dice che il pannello non ci sta, e quando la finestra cambia lo ridice."""
    s.comando({"fai": "sessione", "chat": "a", "mostra": False, "stretta": True})
    mosse = []

    def sposta(x, y, w, h):
        mosse.append((x, y, w, h))
        casa.Left, casa.Top, casa.Width, casa.Height = x, y, w, h
        if risponde:
            s.comando({"fai": "sessione", "chat": "a", "mostra": w > 760, "stretta": w <= 760})
    casa.Left, casa.Top, casa.Width, casa.Height, casa.SetBounds = sinistra, 10, larga, 700, sposta
    return si_ospita(s, "a", **altro), mosse


ver(s.scala == 1.25 and stretta(700, 0) == (True, [(0, 10, 1500, 700)]), "stretta: si allarga quanto serve su quello schermo, e Jack lavora li' dentro", stretta(700, 0))
s.scala = 1.0
ver(stretta(700, 100) == (True, [(100, 10, 1200, 700)]), "stretta: si allarga, e Jack lavora li' dentro", stretta(700, 100))
ver(stretta(700, 836) == (True, [(336, 10, 1200, 700)]), "e resta dentro allo schermo", stretta(700, 836))
ver(stretta(700, 100, fermo=1e6, telefono=True)[1] == [(100, 10, 1200, 700)], "anche chiesto dal telefono")
ver(stretta(700, 100, risponde=False) == (False, [(100, 10, 1200, 700)]) and not s.stretta, "se la pagina non risponde si fa come prima, e non si riprova a ogni passo")
casa.WindowState = "Minimized"
ver(stretta(700, 100) == (False, []), "ridotta a icona non si tira su")
casa.WindowState = "Normal"
finte.FromControl = lambda _: types.SimpleNamespace(WorkingArea=types.SimpleNamespace(Left=0, Top=0, Width=760, Height=600))
ver(stretta(700, 0) == (False, []), "su uno schermo piccolo non serve")
finte.FromControl = prima_screen
s.comando({"fai": "sessione", "chat": "a", "mostra": False})
ver(not si_ospita(s, "a"), "in un riquadro accanto a un'altra chat resta com'era")
s, d = nuove("a")
da = altrove(s, d)
ver(si_ospita(s, "a", fermo=30.0), "Jack ci lavora anche se intanto l'utente guarda un'altra sessione")
ver(not si_ospita(s, "a", fermo=3600.0) and si_ospita(s, "b", fermo=3600.0), "da un'ora nessuno tocca il PC, l'utente sara' altrove: solo quella aperta")
TELEFONO = {"fermo": 1e6, "telefono": True}
ver(si_ospita(s, "b", **TELEFONO) and not si_ospita(s, "a", **TELEFONO), "chiesto dal telefono, dove si guarda lo schermo: solo quella aperta, che si vede")
s.finestra.native.WindowState = "Minimized"
ver(not si_ospita(s, "b", **TELEFONO) and si_ospita(s, "b", fermo=3600.0), "ma non con la finestra di Jack ridotta a icona")
s.finestra.native.WindowState = "Normal"
u.stili.clear()
u.sopra = lambda x, y: 9
ver(not si_ospita(s, "b", **TELEFONO), "e nemmeno se davanti c'e' un altro programma")
u.sopra = lambda x, y: 1
sua = s.rispondi({"fai": "nuova", "chat": "a"})["bersaglio"]
x = next(iter(s.schede.values()))
ver(sua and sua == x["bersaglio"] and s.scelta == {"a": x["n"]} and x["v"].Left == sb.FUORI and x["v"].Visible, "la scheda nasce fuori vista, e sveglia", s.scelta)
ver(not [e for e in d[da:] if e["che"] == "apri"], "e il pannello non si apre sull'altra sessione", d[da:])
s.pagina_nuova()
s.finestra.native.webview.CoreWebView2.ContentLoading(None, None)
ver(si_ospita(s, "a") and mani(s, "lavora", x)["ok"], "nemmeno la Chat la ferma")
s.comando({"fai": "accanto", "chat": ["a", "altra"]})
ver(not si_ospita(s, "a") and not s.rispondi({"fai": "nuova", "chat": "a"}), "in un riquadro accanto il Browser non c'e': un sito nuovo si apre a parte, dove si vede")
s.comando({"fai": "sessione", "chat": "a", "mostra": True})
ver(si_ospita(s, "a"), "tornata nella pagina grande si', anche se il riquadro si sta ancora chiudendo")
s.comando({"fai": "sessione", "chat": "b", "mostra": True})
s.comando({"fai": "accanto", "chat": []})
ver(si_ospita(s, "a"), "chiuso il riquadro si torna a lavorarci mentre l'utente guarda altro")
s.comando({"fai": "accanto", "chat": ["a"]})
s.finestra.native.webview.CoreWebView2.ContentLoading(None, None)
ver(si_ospita(s, "a"), "e una pagina nuova di Jack comincia senza riquadri: li ridice lei")
da = altrove(s, d, "a")
s.comando(POSTO)
ver([e["che"] for e in d[da - 2:da]].count("apri") == 1 and x["v"].Left == 500, "tornando nella sessione si trova il pannello aperto dove lavora Jack", d[da - 3:])
altrove(s, d)
da = altrove(s, d, "a")
ver(d[da - 1]["che"] == "scheda", "una volta sola: se poi l'utente lo chiude resta chiuso", d[da - 1])
altrove(s, d)
mani(s, "mostra", x)
s.comando({"fai": "sessione", "chat": "a", "mostra": False})
ver(d[-1]["che"] == "scheda", "nella finestra stretta il pannello non c'e'", d[-1])
altrove(s, d, "a")
ver(d[-1] == {"che": "apri", "chat": "a"}, "si apre appena c'e' posto", d[-1])
altrove(s, d)
mani(s, "mostra", x)
mani(s, "chiudi", x)
da = altrove(s, d, "a")
ver(not [e for e in d[-2:] if e["che"] == "apri"], "se intanto Jack ha finito e chiuso, non si apre niente", d[-2:])
s.comando({"fai": "sessione", "chat": "nuova", "mostra": True})
s.comando({"fai": "sessione", "chat": "b", "mostra": True})
ver(not si_ospita(s, "nuova"), "la bozza non e' una sessione")

# ---------------------------------------------------------------- le sessioni cancellate
s, d = nuove("a")
apri(s, "https://verdolini.it/"), apri(s, "https://altro.it/")
altrove(s, d)
resta = apri(s, "https://terzo.it/")
ver(s.comando({"fai": "aperte"}) == {"ok": True, "chat": ["a", "b"]}, "la pagina sa quali sessioni hanno pagine", s.comando({"fai": "aperte"}))
s.comando({"fai": "dimentica", "chat": ["a", "mai vista"]})
ver(list(s.schede) == [resta["n"]] and s.scelta == {"b": resta["n"]} and not si_ospita(s, "a"), "le loro pagine si chiudono, le altre restano", s.scelta)
due = apri(s, "https://quarto.it/")
s.comando({"fai": "scegli", "n": resta["n"]})
s.comando(POSTO)
da = len(d)
s.comando({"fai": "dimentica", "chat": ["b"], "a": "tenuta"})   # «Applica e tieni la sessione»: una temporanea che resta ha un nome nuovo
ver([x["chat"] for x in s.schede.values()] == ["tenuta"] * 2 and s.scelta == {"tenuta": resta["n"]}, "una sessione che resta con un altro nome si tiene le sue pagine, e quella davanti", s.scelta)
ver(resta["v"].Left == 500 and d[da:] == [], "senza farle sparire mentre la pagina la riapre", [resta["v"].Left, d[da:]])
s.comando({"fai": "sessione", "chat": "tenuta", "mostra": True})
ver([(e["n"], e["chat"], e["davanti"]) for e in d[da:]] == [(resta["n"], "tenuta", True), (due["n"], "tenuta", False)], "riaperta, ci sono tutte", d[da:])
altrove(s, d)
s.comando({"fai": "dimentica", "chat": ["tenuta"], "a": "di nuovo"})
ver(s.chat == "b" and s.scelta == {"di nuovo": resta["n"]}, "se intanto si guarda un'altra sessione, si continua a guardare quella", [s.chat, s.scelta])

# ---------------------------------------------------------------- tante schede, in tante sessioni
def vecchia(*xx, di=1000):
    """Passa il tempo: nessuno le guarda e le usa da un po'."""
    for x in xx:
        x["usata"] -= di
        x["jack"] -= di if x["jack"] else 0


def dorme(x):
    return bool(x["v"].CoreWebView2 and x["v"].CoreWebView2.IsSuspended)


s, d = nuove("s0")
for k in range(10):
    altrove(s, d, f"s{k}")
    apri(s, f"https://uno{k}.it/"), apri(s, f"https://due{k}.it/")
altrove(s, d, "decima")
ver(s.comando({"fai": "nuova", "url": "https://verdolini.it/"}).get("ok"), "venti schede nelle altre sessioni: in questa se ne aprono ancora")
qui = s.schede[s.scelta["decima"]]
s.comando(POSTO)
s._alleggerisci()
ver(not any(map(dorme, s.schede.values())), "quelle appena lasciate restano sveglie")
vecchia(*s.schede.values())
suona, scarica, di_jack, uno0 = (s.schede[s.scelta[k]] for k in ("s1", "s2", "s3", "s0"))
suona["v"].CoreWebView2.IsDocumentPlayingAudio = True
scarica["v"].CoreWebView2.DownloadStarting(None, types.SimpleNamespace(DownloadOperation=types.SimpleNamespace(State="InProgress")))
mani(s, "lavora", di_jack)
s._alleggerisci()
ver(not any(map(dorme, (qui, suona, scarica, di_jack))) and sum(map(dorme, s.schede.values())) == 17,
    "da un po': dormono, tranne quella davanti, chi suona, chi scarica e quella dove lavora Jack", [x["url"] for x in s.schede.values() if dorme(x)])
scarica["scarica"][0].State = "Completed"
s._alleggerisci()
ver(dorme(scarica) and not scarica["scarica"], "finito di scaricare dorme anche quella")
mani(s, "lavora", uno0)
ver(not dorme(uno0), "Jack ci lavora: si sveglia")
altra = next(x for x in s.schede.values() if x["chat"] == "s0" and x is not uno0)
mani(s, "mostra", altra)
ver(not dorme(altra), "e se la mette davanti")
altrove(s, d, "s4")
prima, davanti = (x for x in s.schede.values() if x["chat"] == "s4")
ver(not dorme(davanti) and dorme(prima), "tornando in una sessione la scheda davanti e' sveglia", [dorme(prima), dorme(davanti)])
s.comando({"fai": "ricarica", "n": prima["n"]})
ver(not dorme(prima) and prima["v"].CoreWebView2.andato[-1] == "RICARICA", "e un'altra quando la si aggiorna")
s.schede[s.scelta["s5"]]["v"].CoreWebView2.IsSuspended = True
ver(s.rispondi({"fai": "davanti", "chat": "s5"})["bersaglio"] and not dorme(s.schede[s.scelta["s5"]]), "o quando Jack chiede che cosa c'e' davanti")

# oltre il doppio: l'ultima strada
altrove(s, d, "decima")
for k in range(10, 20):
    altrove(s, d, f"s{k}")
    apri(s, f"https://uno{k}.it/"), apri(s, f"https://due{k}.it/")
vecchia(*s.schede.values())
prima, davanti = (x for x in s.schede.values() if x["chat"] == "s6")
documento = s.schede[s.scelta["s7"]]
documento["url"] = "blob:https://due7.it/1"
vecchia(documento, di=9000), vecchia(davanti, di=8000)
s._alleggerisci()
ver([x["n"] for x in s.schede.values() if x["spenta"]] == [davanti["n"]] and davanti["v"].CoreWebView2 is None, "41 motori: si spegne quella che non si guarda da piu' tempo",
    [x["url"] for x in s.schede.values() if x["spenta"]])
ver(dorme(documento), "un documento che esiste solo li' non si ritroverebbe: dorme e basta")
da = altrove(s, d, "s6")
s.comando(POSTO)
ver(davanti["v"].CoreWebView2.andato == ["https://due6.it/"] and not davanti["spenta"] and not davanti["guasto"], "tornandoci riparte dallo stesso indirizzo", davanti["v"].CoreWebView2)

# un file si stava scaricando quando il motore e' caduto: lui dice per sempre che sta arrivando
s, d = nuove("s0")
persa = apri(s, "https://file.it/")
persa["v"].CoreWebView2.DownloadStarting(None, types.SimpleNamespace(DownloadOperation=types.SimpleNamespace(State="InProgress")))
persa["v"].cade("BrowserProcessExited")
s.comando({"fai": "ricarica", "n": persa["n"]})
for k in range(sb.MASSIMO):
    altrove(s, d, f"s{k % 4}")
    apri(s, f"https://uno{k}.it/")
altrove(s, d, "ultima")
vecchia(*s.schede.values())
s._alleggerisci()
ver(all(map(dorme, s.schede.values())), "un file perso col motore non tiene sveglia la sua scheda per sempre", [x["url"] for x in s.schede.values() if not dorme(x)])

# in una sessione sola
s, d = nuove()
for k in range(sb.MASSIMO):
    apri(s, f"https://uno{k}.it/")
try:
    detta = s.comando({"fai": "nuova"})
except ValueError as exc:
    detta = str(exc)
ver(detta == "Ci sono già 20 schede aperte: chiudine qualcuna.", "venti schede nella stessa sessione: si dice", detta)
r = chiede(s, s.schede[s.scelta["c"]], "https://altro.it/")
ver(r.Handled and d[-1] == {"che": "avviso", "chat": "c", "testo": detta}, "anche quando la voleva aprire un link", d[-1])
sua = next(iter(s.schede.values()))
sua.update(sua=True, jack=time.time() - 1000)
ver(s.comando({"fai": "nuova"}).get("ok") and sua["n"] not in s.schede and len(s.schede) == 20, "se ce n'e' una di Jack che non serve piu', fa posto lei")

# ---------------------------------------------------------------- l'icona del sito
s, d = nuove()
x = apri(s, "https://verdolini.it/")
m = x["v"].CoreWebView2
m.sito_con("https://verdolini.it/i.ico")
m.disegni[-1].arriva(b"PNG")
buona = "data:image/png;base64," + base64.b64encode(b"PNG").decode()
ver(d[-1]["icona"] == buona, "arriva gia' in immagine: da fuori la pagina di Jack non ne carica", d[-1]["icona"])
s.comando({"fai": "sessione", "chat": "c", "mostra": True})
ver(d[-1]["icona"] == buona, "e torna quando la pagina di Jack si ricarica", d[-1])
m.sito_con("")
ver(d[-1]["icona"] == "" and len(m.disegni) == 1, "un sito che non ne ha non prende quella generica del motore", d[-1]["icona"])
m.sito_con("https://verdolini.it/i.ico")
m.sito_con("")
m.disegni[-1].arriva(b"PNG")
ver(d[-1]["icona"] == "", "e nemmeno quella del sito di prima, se arriva tardi", d[-1]["icona"])
m.sito_con("https://verdolini.it/enorme.png")
m.disegni[-1].arriva(b"x" * 40_000)
ver(d[-1]["icona"] == "", "una enorme non viaggia a ogni notizia", len(d[-1]["icona"]))

# ---------------------------------------------------------------- un video a schermo intero
schermo = Schermo()
sb._windows = lambda: schermo
NORMALE, TUTTO = ("Normal", "Sizable", (60, 40, 1200, 820)), ("Normal", "None", (0, 0, 1920, 1080))


def com_e(s):
    return s.finestra.native.WindowState, s.finestra.native.FormBorderStyle, s.finestra.native.Bounds


s, d = nuove()
altra, x = apri(s, "https://altro.it/"), apri(s, "https://video.it/")
nel_posto = x["v"].Bounds
x["v"].CoreWebView2.intero(True)
ver(com_e(s) == TUTTO and x["v"].Bounds == (0, 0, 1920, 1080), "riempie lo schermo, non solo il riquadro del pannello", (com_e(s), x["v"].Bounds))
s.comando({**POSTO, "w": 900, "coperto": True})   # la finestra si e' allargata, e la pagina di Jack lo dice subito
ver(x["v"].Bounds == (0, 0, 1920, 1080), "e ci resta finche' dura", x["v"].Bounds)
s.comando(POSTO)
x["v"].CoreWebView2.intero(False)
ver(com_e(s) == NORMALE and x["v"].Bounds == nel_posto, "con Esc torna tutto com'era", (com_e(s), x["v"].Bounds))
s.finestra.native.WindowState, s.finestra.native.Bounds, s.finestra.native.RestoreBounds = "Maximized", Rettangolo(-8, -8, 1936, 1048), Rettangolo(60, 40, 1200, 820)
x["v"].CoreWebView2.intero(True)
prima = com_e(s)
x["v"].CoreWebView2.intero(False)
ver(prima == TUTTO and com_e(s) == ("Maximized", *NORMALE[1:]), "se era ingrandita torna ingrandita, e sa ancora quanto era grande prima", (prima, com_e(s)))
s.finestra.native.WindowState = "Normal"
altra["v"].CoreWebView2.intero(True)
ver(com_e(s) == NORMALE, "una scheda nascosta, dove clicca Jack, non si prende lo schermo", com_e(s))
schermo.davanti = 99
x["v"].CoreWebView2.intero(True)
ver(com_e(s) == NORMALE, "e nemmeno se l'utente sta usando un altro programma", com_e(s))
schermo.davanti = 1
for detto, via in (("si passa a un'altra scheda", lambda: s.comando({"fai": "scegli", "n": altra["n"]})), ("si passa a un'altra sessione", lambda: s.comando({"fai": "sessione", "chat": "z", "mostra": True})),
                   ("Jack cambia pagina", lambda: s.finestra.native.webview.CoreWebView2.ContentLoading(None, None)), ("la pagina si blocca", lambda: x["v"].cade("RenderProcessExited")),
                   ("si chiude la scheda", lambda: s.comando({"fai": "chiudi", "n": x["n"]}))):
    s.comando({"fai": "sessione", "chat": "c", "mostra": True})
    s.comando(POSTO)
    x = apri(s, "https://video.it/")
    x["v"].CoreWebView2.intero(True)
    prima = com_e(s)
    via()
    ver(prima == TUTTO and com_e(s) == NORMALE and not s.intero, f"{detto}: Jack non resta a schermo intero vuoto", (prima, com_e(s)))

# ---------------------------------------------------------------- la tastiera
def tasti(s):
    """Chi ha la tastiera: una scheda (il suo numero) o la pagina di Jack."""
    return next((n for n, x in s.schede.items() if x["v"] is Vista.fuoco), "jack" if Vista.fuoco is s.finestra.native.webview else None)


def premi(s, tasto, maiusc=False):
    """Ctrl e un tasto, col cursore nella pagina che ha la tastiera."""
    t = types.SimpleNamespace(KeyCode=tasto, Control=True, Alt=False, Shift=maiusc, Handled=False)
    Vista.fuoco.KeyDown(Vista.fuoco, t)
    return t.Handled


s, d = nuove()
x = apri(s, "https://verdolini.it/")
s.finestra.native.webview.Focus()   # l'utente scrive in chat
s.comando({"fai": "vai", "n": x["n"], "url": "https://verdolini.it/due", "quieta": True})
ver(tasti(s) == "jack", "l'anteprima che si aggiorna non ruba la tastiera a chi scrive in chat", tasti(s))
s.comando({"fai": "vai", "n": x["n"], "url": "https://verdolini.it/tre"})
ver(tasti(s) == x["n"], "un indirizzo scritto dall'utente si': adesso legge la pagina", tasti(s))

# Finita la risposta Jack chiude quelle rimaste vuote (pc_browser.via_le_vuote): davanti viene la pagina di cui parla, e l'ultima scheda resta
s, d = nuove()
una, due, tre = (apri(s, f"https://uno{k}.it/") for k in range(3))
fatte = [mani(s, "chiudi", tre, poi=una["bersaglio"], se_altre=True), s.scelta["c"] == una["n"], mani(s, "chiudi", due, poi="mai-vista", se_altre=True), s.scelta["c"] == una["n"],
         mani(s, "chiudi", una, se_altre=True), list(s.schede) == [una["n"]]]
ver(fatte == [{"ok": True}, True, {"ok": True}, True, {"ok": False}, True], "chiude quella vuota, davanti viene quella che dice Jack, e l'ultima non si chiude", fatte)
altra = apri(s, "https://quattro.it/")
s.comando({"fai": "scegli", "n": una["n"]})
mani(s, "chiudi", altra, poi="mai-vista", se_altre=True)
ver(s.scelta["c"] == una["n"], "se l'utente ne guarda un'altra resta davanti quella", s.scelta)

s, d = nuove()
tre = [apri(s, f"https://uno{k}.it/")["n"] for k in range(3)]
s.finestra.native.webview.Focus()
s.comando({"fai": "scegli", "n": tre[0]})
mani(s, "chiudi", apri(s, "https://di-jack.it/"))
ver(tasti(s) == "jack", "le schede che cambiano o si chiudono da sole non rubano la tastiera a chi scrive", tasti(s))
s.comando({"fai": "scegli", "n": tre[2], "tasti": True})
ver(tasti(s) == tre[2], "un clic dell'utente su una scheda si'", tasti(s))
girate = [(premi(s, "Tab", m), tasti(s), d[-1]["n"], d[-1]["davanti"]) for m in (False, False, True, True)]
ver(girate == [(True, n, n, True) for n in (tre[0], tre[1], tre[0], tre[2])], "Ctrl+Tab passa alla prossima, con Maiusc alla precedente, e la striscia lo sa", girate)
premi(s, "W")
ver(tasti(s) == s.scelta["c"] == tre[1], "Ctrl+W: la tastiera passa alla pagina che resta davanti", (tasti(s), s.scelta))
premi(s, "W")
premi(s, "W")
ver(not s.schede and tasti(s) == "jack" and d[-1] == {"che": "tasto", "tasto": "l", "chat": "c"}, "cosi' se ne chiudono quante se ne vuole; finite, si scrive l'indirizzo", (s.schede, tasti(s), d[-1]))
x = apri(s, "https://verdolini.it/")
s.comando({"fai": "nuova"})
s.comando({"fai": "posto", "w": 0, "h": 0})   # davanti c'e' la schermata iniziale: le schede sono via
s.comando({"fai": "scegli", "n": x["n"], "tasti": True})
ver(tasti(s) == x["n"], "la prende anche prima che la pagina di Jack dica dove metterla", tasti(s))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
