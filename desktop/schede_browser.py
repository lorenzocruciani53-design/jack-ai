"""Il browser dentro la finestra di Jack (25/12/2026): schede vere, sopra il pannello di Jack Code. Solo Windows (WebView2).

La pagina di Jack (static/pannello-browser.js) disegna schede, frecce e indirizzo, e dice al programma DOVE sta il riquadro vuoto:
qui ci si mette sopra il motore di Edge. Non e' una pagina dentro un'altra: Google, GitHub e tutti i siti si aprono, e la pagina
di Jack non puo' leggere dentro di loro, ne' loro dentro Jack.

Sicurezza:
- un motore a parte, con un profilo suo (niente di Jack ne' del Chrome dell'utente) e una porta di controllo sua, solo su
  127.0.0.1: chi la usa vede le schede del pannello e mai la pagina di Jack;
- qui dentro non c'e' il ponte (window.pywebview): un sito non puo' chiedere niente al programma;
- solo http e https: ne' file del PC, ne' pagine interne del motore;
- i certificati sbagliati li ferma il motore; microfono, camera e posizione li chiede lui all'utente.

Tutto quello che tocca le schede gira nel filo della finestra (_fa); la pagina e le mani di Jack chiamano da altri fili.
"""
from __future__ import annotations

import base64
import contextlib
import ctypes
import functools
import itertools
import json
import os
import re
import threading
import time
from ctypes import wintypes as W
from urllib.parse import quote_plus

FUORI = -20000          # una scheda che non si vede ma lavora sta qui: nascosta davvero, il motore smetterebbe di disegnarla
LAVORO = 120            # secondi: per tanto una scheda usata da Jack resta sveglia anche se non si vede
MASSIMO = 20            # schede in una sessione, e motori svegli in tutto
VICINO = 300            # secondi: chi non tocca il PC da piu' tempo di cosi' probabilmente non e' li'
LARGA, MINIMA = 1200, 800   # la finestra di Jack quando ci deve stare anche il browser, e il meno che serve (sotto i 760 la pagina il pannello non ce l'ha)
_CORNICE = 0x08080088   # lo stile delle finestre di app/cornice.py (a strati, sempre sopra, senza fuoco): stanno sopra a tutto apposta
_SITO = re.compile(r"(?i)^https?://[^\s]+$")
_CERCA = "https://www.google.com/search?q="
_CASA = re.compile(r"(?i)^(localhost|127\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|\[::1\])(:\d+)?(/|\?|$)")


def indirizzo(scritto) -> str:
    """Quello che si scrive nella barra: un indirizzo, o parole da cercare."""
    t = str(scritto or "").strip()[:4000]
    if not t or t == "about:blank":
        return "about:blank"
    if _SITO.match(t):
        return t
    if _CASA.match(t):
        return "http://" + t
    if " " not in t and re.match(r"(?i)^[a-z0-9.-]+\.[a-z]{2,}(:\d+)?([/?#]|$)", t):
        return "https://" + t
    return _CERCA + quote_plus(t)


class _Fuoco(ctypes.Structure):   # GUITHREADINFO: in quale riquadro finiscono i tasti
    _fields_ = [("cbSize", W.DWORD), ("flags", W.DWORD), *((x, W.HWND) for x in ("attiva", "fuoco", "mouse", "menu", "sposta", "cursore")), ("dove", W.RECT)]


@functools.lru_cache(maxsize=1)
def _windows():
    """Le domande a Windows che servono qui, in una copia nostra: dire i tipi su quella di tutti (ctypes.windll) li cambierebbe anche a pywebview."""
    u, mano = ctypes.WinDLL("user32"), ctypes.c_void_p
    for nome, torna, vuole in (("GetWindowRect", W.BOOL, (mano, mano)), ("WindowFromPoint", mano, (W.POINT,)), ("GetAncestor", mano, (mano, W.UINT)),
                               ("GetWindowLongW", ctypes.c_long, (mano, ctypes.c_int)), ("GetForegroundWindow", mano, ()), ("IsChild", W.BOOL, (mano, mano)),
                               ("GetWindowThreadProcessId", W.DWORD, (mano, mano)), ("GetGUIThreadInfo", W.BOOL, (W.DWORD, mano)),
                               ("SetThreadDpiAwarenessContext", mano, (mano,))):
        if f := getattr(u, nome, None):   # l'ultima manca nei Windows di prima del 2016
            f.restype, f.argtypes = torna, vuole
    return u


@contextlib.contextmanager
def _pixel_veri():
    """Qui dentro Windows da' le misure vere di ogni schermo. All'uscita si torna com'era, sempre: nel filo della finestra ci conta WinForms."""
    cambia = getattr(_windows(), "SetThreadDpiAwarenessContext", None)
    prima = cambia(-4) or cambia(-3) if cambia else None
    try:
        yield
    finally:
        if prima:
            cambia(prima)


def _in_uso() -> bool:
    """L'utente sta usando questa finestra di Jack? Possono essere piu' d'una, e ognuna e' un programma a parte."""
    u, chi = _windows(), W.DWORD()
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(chi))
    return chi.value == os.getpid()


class Schede:
    def __init__(self, finestra, cartella, dillo) -> None:
        self.finestra, self.cartella, self.dillo = finestra, cartella, dillo   # dillo(dict): una notizia alla pagina di Jack
        self.schede: dict[int, dict] = {}
        self.numeri = itertools.count(1)
        self.chat = ""                        # la sessione aperta adesso nella pagina
        self.mostra = False                   # la pagina puo' far vedere il pannello di quella sessione (non sotto un menu: proprio aprirlo)
        self.stretta = False                  # non puo' solo perche' la finestra di Jack e' stretta
        self.scelta: dict[str, int] = {}      # per ogni sessione, la scheda davanti
        self.posto: tuple | None = None       # dove sta il riquadro (pixel veri); None = nascosto
        self.coperto = False                  # un menu di Jack ci sta sopra: si vede la foto al posto della scheda
        self.scala = 1.0                      # quanto e' ingrandito lo schermo
        self.viste: set[str] = set()          # le sessioni gia' viste in questa finestra: Jack ci lavora anche mentre l'utente guarda altro
        self.accanto: set[str] = set()        # le sessioni aperte adesso in un riquadro accanto, dove il Browser non c'e'
        self.guide: dict[str, float] = {}     # le sessioni dove l'utente segue una guida di Jack («clicca qui»), e da quando non se ne sa piu' niente
        self.intero = 0                       # la scheda che adesso ha tutto lo schermo (un video)
        self.prima: tuple = ()                # e com'era la finestra di Jack
        threading.Thread(target=self._riposa, daemon=True, name="jack-schede").start()

    # ---- il filo della finestra
    def _fa(self, cosa, attesa: float = 15):
        from System import Action
        esito: dict = {}
        fatto = threading.Event()

        def giro() -> None:
            try:
                esito["r"] = cosa()
            except Exception as exc:  # noqa: BLE001
                esito["e"] = exc
            finally:
                fatto.set()
        self.finestra.native.BeginInvoke(Action(giro))
        if not fatto.wait(attesa):
            raise TimeoutError("La finestra di Jack non risponde.")
        if "e" in esito:
            raise esito["e"]
        return esito.get("r")

    def _dopo(self, cosa) -> None:
        """Appena finito l'evento in corso: una scheda non si butta via mentre sta parlando lei. Un errore qui non lo prenderebbe nessuno, e
        Windows aprirebbe la sua finestra «Eccezione non gestita»."""
        from System import Action

        def giro() -> None:
            with contextlib.suppress(Exception):
                cosa()
        self.finestra.native.BeginInvoke(Action(giro))

    def _fra(self, secondi: float, cosa) -> None:
        """Fra un attimo, nello stesso filo. Se intanto Jack si chiude non succede niente, e non aspetta questo."""
        def giro() -> None:
            with contextlib.suppress(Exception):
                self._dopo(cosa)
        t = threading.Timer(secondi, giro)
        t.daemon = True
        t.start()

    def pagina_nuova(self) -> None:
        """Jack cambia pagina (Chat, accesso, ricarica): le schede spariscono finche' quella nuova non dice dove metterle. Quando arriva davvero:
        «Apri nella posta» e un file da scaricare cominciano come una pagina nuova, e poi si resta qui."""
        def via(_, __) -> None:
            self.posto, self.chat, self.mostra, self.accanto = None, "", False, set()
            self._disponi()
        m = getattr(self.finestra.native.webview, "CoreWebView2", None)
        if m:
            m.ContentLoading += via

    # ---- una scheda
    def _nuova(self, chat: str, url: str = "", ospite=None, davanti: bool = True, jack: bool = False, madre: int = 0) -> dict:
        """Nel filo della finestra. «ospite»: la richiesta di un sito che apre una scheda sua (target=_blank, accessi); «madre» e' la sua."""
        sue = [x for x in self.schede.values() if x["chat"] == chat]
        if len(sue) >= MASSIMO:   # fa posto la piu' vecchia aperta da Jack, che l'utente non ha mai guardato da vicino
            vecchia = next((x for x in sue if x["sua"] and x["n"] != self.scelta.get(chat) and time.time() - x["jack"] > LAVORO), None)
            if not vecchia:
                raise ValueError(f"Ci sono già {MASSIMO} schede aperte: chiudine qualcuna.")
            self._chiudi(vecchia["n"])
        s = {"n": next(self.numeri), "v": None, "chat": chat, "titolo": "", "url": url, "icona": "", "carica": url not in ("", "about:blank"),
             "pronta": threading.Event(), "bersaglio": "", "sua": jack, "jack": time.time() if jack else 0.0, "guasto": "", "spenta": False, "va": "",
             "madre": madre, "fermata": "", "usata": time.time(), "scarica": []}
        self.schede[s["n"]] = s
        self._accendi(s, ospite)
        if davanti or chat not in self.scelta:
            self.scelta[chat] = s["n"]
        self._disponi()
        self._stato(s)
        return s

    def _accendi(self, s: dict, ospite=None, ancora: bool = True) -> None:
        """Il motore di una scheda, quando nasce o al posto di uno caduto: numero, sessione e indirizzo restano i suoi. «ancora»: se non parte si
        riprova fra un attimo, che quello di prima puo' non aver finito di chiudersi."""
        from Microsoft.Web.WebView2.WinForms import CoreWebView2CreationProperties, WebView2
        if s["v"] is not None:
            self.finestra.native.Controls.Remove(s["v"])
            s["v"].Dispose()
        v, p = WebView2(), CoreWebView2CreationProperties()
        p.UserDataFolder = str(self.cartella)
        p.AdditionalBrowserArguments = ("--remote-debugging-port=0 --remote-debugging-address=127.0.0.1 "
                                        "--disable-features=Translate,ElasticOverscroll")
        v.CreationProperties = p
        s.update(v=v, bersaglio="", guasto="", spenta=False, scarica=[])
        s["pronta"].clear()
        rinvio = ospite.GetDeferral() if ospite is not None else None

        def finisci() -> None:   # la pagina che ha chiesto la scheda non resta ad aspettarla
            nonlocal rinvio
            if rinvio is not None:
                r, rinvio = rinvio, None
                r.Complete()

        s["finisci"] = finisci

        def riprova() -> None:
            if s["n"] in self.schede and s["v"] is v:
                self._accendi(s, ancora=False)
                self._disponi()

        def pronta(_, e) -> None:
            if s["n"] not in self.schede:
                finisci()
                return
            if not e.IsSuccess:
                if ancora and rinvio is None:
                    self._fra(1, riprova)
                    return
                finisci()
                s["spenta"] = True
                s["pronta"].set()
                self._segna(s, carica=False, guasto="Il browser non è partito")
                return
            m = v.CoreWebView2
            m.Settings.AreHostObjectsAllowed = False
            m.Settings.IsWebMessageEnabled = False
            m.Settings.IsStatusBarEnabled = False
            m.NewWindowRequested += lambda _, r: self._altra(s, r)
            m.WindowCloseRequested += lambda _, __: self._dopo(lambda: self._chiudi(s["n"]))
            m.DocumentTitleChanged += lambda _, __: self._segna(s, titolo=str(m.DocumentTitle or ""))
            m.SourceChanged += lambda _, __: self._segna(s, url=str(m.Source or ""))
            m.HistoryChanged += lambda _, __: self._stato(s)
            m.FaviconChanged += lambda _, __: self._icona(s)
            m.NavigationStarting += lambda _, r: self._parte(s, r)
            # l'indirizzo vero: un file da scaricare o una pagina fermata non cambiano dove si e'
            m.NavigationCompleted += lambda _, __: self._segna(s, carica=False, url=str(m.Source or ""))
            m.ProcessFailed += lambda _, r: self._caduta(s, str(r.ProcessFailedKind))
            m.DownloadStarting += lambda _, r: s["scarica"].append(r.DownloadOperation)
            m.ContainsFullScreenElementChanged += lambda _, __: self._dopo(lambda: self._video(s))
            if rinvio is not None:
                ospite.NewWindow = m
                ospite.Handled = True
                finisci()
            else:
                self._vai(s, s["va"] or s["url"] or "about:blank")
            self._bersaglio(s)
        v.CoreWebView2InitializationCompleted += pronta
        v.KeyDown += lambda _, t: self._tasto(s, t)
        v.Bounds = self._fuori()
        self.finestra.native.Controls.Add(v)
        v.EnsureCoreWebView2Async(None)

    def _caduta(self, s: dict, pezzo: str) -> None:
        """Si e' chiuso un pezzo del motore. Tutto (la memoria finita, il driver video): cadono insieme tutte le schede, e ognuna riparte quando la
        si guarda o la si ricarica. Solo la pagina: basta ricaricarla. Gli altri pezzi si rimettono in piedi da soli, senza dire niente."""
        if pezzo == "BrowserProcessExited":
            s.update(spenta=True, bersaglio="")   # con quello di prima Jack si attaccherebbe a una pagina che non c'e' piu'
            s["pronta"].clear()
        elif pezzo != "RenderProcessExited":
            return
        self._segna(s, carica=False, guasto="La pagina si è bloccata")
        if self.intero:
            self._disponi()

    def _viva(self, s: dict) -> None:
        """La scheda serve adesso: se dormiva si sveglia, e se il suo motore non c'e' piu' ne ha uno nuovo, che torna allo stesso indirizzo."""
        s["usata"] = time.time()
        if s["spenta"]:
            self._accendi(s)
            self._disponi()
            self._segna(s, carica=not self._bianca(s))
        elif (m := s["v"].CoreWebView2) and m.IsSuspended:
            m.Resume()

    def _bersaglio(self, s: dict) -> None:
        """Il nome della scheda per il motore: con quello la trovano le mani di Jack."""
        from System import Action, String
        from System.Threading.Tasks import Task

        def arrivato(t) -> None:
            try:
                s["bersaglio"] = json.loads(str(t.Result))["targetInfo"]["targetId"]
            except Exception:  # noqa: BLE001 - quella scheda Jack non la usera'
                pass
            s["pronta"].set()
        s["v"].CoreWebView2.CallDevToolsProtocolMethodAsync("Target.getTargetInfo", "{}").ContinueWith(Action[Task[String]](arrivato))

    def _altra(self, s: dict, r) -> None:
        """Un sito vuole una scheda sua: si apre accanto. Una finestrella di accesso (Google, GitHub) resta legata alla sua pagina, e cosi' un
        documento preparato da lei (blob:, le bollette e gli estratti conto): fuori di li' non esiste. Senza un clic (la pubblicita') non si apre:
        si dice, e decide l'utente. Dove lavora Jack si', che un clic fatto da lui per script non conta come un gesto."""
        u = str(r.Uri or "")
        if not (u in ("", "about:blank") or _SITO.match(u) or u.startswith("blob:")):
            r.Handled = True
            return
        if not r.IsUserInitiated and (self._guida(s["chat"]) or time.time() - s["jack"] >= LAVORO):
            r.Handled = True
            if not s["fermata"]:   # una volta per pagina
                self._segna(s, fermata=u or "about:blank")
            return
        try:
            s["figlia"] = self._nuova(s["chat"], u, ospite=r, jack=time.time() - s["jack"] < LAVORO, madre=s["n"]), time.time()
        except ValueError as exc:
            r.Handled = True
            self.dillo({"che": "avviso", "chat": s["chat"], "testo": str(exc)})

    def _parte(self, s: dict, r) -> None:
        u = str(r.Uri or "")
        if not (_SITO.match(u) or u.startswith(("about:", "data:", "blob:"))):
            r.Cancel = True
            return
        if s["va"] and u != "about:blank":   # la pagina di prima, fermata, ha appena rimesso il suo indirizzo
            s["url"], s["va"] = u, ""
        self._segna(s, carica=u != "about:blank", guasto="", fermata="")

    def _guida(self, chat: str) -> bool:
        """L'utente sta seguendo una guida in quella sessione: finche' dura, davanti ci passa solo quello che apre lui."""
        return time.time() - self.guide.get(chat, 0) < LAVORO

    def _vai(self, s: dict, url: str) -> None:
        """Va a quell'indirizzo, e lo si vede subito: il sito puo' metterci secondi, e fino ad allora il motore dice ancora quello di prima. Che sta
        caricando lo dice _parte: per un altro «#» della stessa pagina, o se l'utente risponde «Annulla» a «Vuoi uscire dal sito?», non parte niente."""
        def partita() -> None:
            if s["va"] == url and str(m.Source) != "about:blank":   # no: nella barra torna la pagina dove si e'
                s["va"] = ""
                self._segna(s, url=str(m.Source))
        if m := s["v"].CoreWebView2:
            try:
                m.Navigate(url)
            except Exception:  # noqa: BLE001 - scritto male (http://%): il motore non lo vuole, e si cerca come le altre parole
                url = _CERCA + quote_plus(url)
                m.Navigate(url)
            self._fra(1.5, partita)
        else:   # si sta ancora accendendo: ci va appena e' pronto
            s["carica"] = url != "about:blank"
        s["va"] = url
        self._segna(s, url=url, guasto="")

    def _segna(self, s: dict, **cosa) -> None:
        s.update(cosa)
        self._stato(s)

    @staticmethod
    def _bianca(s: dict) -> bool:
        """Non c'e' ancora niente da vedere. Una aperta da un sito si': resta about:blank anche quando il documento ce lo scrive lui."""
        return s["url"] in ("", "about:blank") and not s["madre"]

    def _icona(self, s: dict) -> None:
        """L'icona del sito, gia' in immagine: da fuori le pagine di Jack non ne caricano (app/regole_pagine.py)."""
        from Microsoft.Web.WebView2.Core import CoreWebView2FaviconImageFormat
        from System import Action
        from System.IO import MemoryStream, Stream
        from System.Threading.Tasks import Task
        m = s["v"].CoreWebView2
        s["disegno"] = u = str(m.FaviconUri or "")
        if not u:   # il motore ne darebbe una sua, uguale per tutti
            self._segna(s, icona="")
            return

        def arrivata(t) -> None:   # in un altro filo
            dati = MemoryStream()
            try:
                t.Result.CopyTo(dati)
            except Exception:  # noqa: BLE001 - il sito non ne ha
                pass
            testo = base64.b64encode(bytes(dati.ToArray())).decode() if dati.Length < 30_000 else ""
            self._dopo(lambda: s["disegno"] == u and self._segna(s, icona=testo and "data:image/png;base64," + testo))
        m.GetFaviconAsync(CoreWebView2FaviconImageFormat.Png).ContinueWith(Action[Task[Stream]](arrivata))

    def _stato(self, s: dict) -> None:
        if s["n"] not in self.schede:
            return
        m = s["v"].CoreWebView2
        self.dillo({"che": "scheda", "n": s["n"], "chat": s["chat"], "titolo": s["titolo"][:200], "url": "" if self._bianca(s) else s["url"][:2000],
                    "icona": s["icona"], "carica": s["carica"], "guasto": s["guasto"], "fermata": s["fermata"],
                    "indietro": bool(m and m.CanGoBack), "avanti": bool(m and m.CanGoForward),
                    "davanti": self.scelta.get(s["chat"]) == s["n"], "jack": bool(s["jack"]) and time.time() - s["jack"] < LAVORO})

    def _chiudi(self, n: int, poi: int = 0) -> None:
        """«poi»: quella che viene davanti, se davanti c'era questa."""
        s = self.schede.pop(n, None)
        if not s:
            return
        s["pronta"].set()
        s["finisci"]()
        self.finestra.native.Controls.Remove(s["v"])
        s["v"].Dispose()
        sue = [k for k, x in self.schede.items() if x["chat"] == s["chat"]]
        if self.scelta.get(s["chat"]) == n:
            if s["madre"] in sue:   # dalla finestrella di un accesso si torna alla pagina che l'ha aperta
                self.scelta[s["chat"]] = s["madre"]
            else:
                self.guide.pop(s["chat"], None)   # chiusa la sua pagina, la guida e' finita
                if sue:
                    self.scelta[s["chat"]] = poi if poi in sue else next((k for k in reversed(sue) if k < n), sue[0])
                else:
                    self.scelta.pop(s["chat"], None)
        self.dillo({"che": "chiusa", "n": n, "chat": s["chat"], "davanti": self.scelta.get(s["chat"], 0)})
        self._disponi()

    # ---- dove stanno
    def _fuori(self):
        from System.Drawing import Rectangle
        _, _, w, h = self.posto or (0, 0, 1100, 760)
        return Rectangle(FUORI, 0, max(w, 320), max(h, 240))

    def _disponi(self) -> None:
        from System.Drawing import Rectangle
        qui = self.scelta.get(self.chat)
        if self.intero and (self.intero != qui or self.schede[qui]["guasto"]):   # chiusa, caduta, un'altra scheda, un'altra sessione
            self._intero(0)
        if not self.intero and (self.coperto or not self.posto):
            qui = None
        for n, s in list(self.schede.items()):
            v = s["v"]
            if n == qui:
                if s["spenta"] and not s["guasto"]:   # spenta per far posto: riparte appena la si rivede
                    self._viva(s)
                    return
                s["usata"] = time.time()
                dove = self.finestra.native.ClientRectangle if self.intero else Rectangle(*self.posto)
                if v.Bounds != dove:
                    v.Bounds = dove
                if not v.Visible:
                    v.Visible = True
                v.BringToFront()
            else:
                if v.Left > FUORI // 2:
                    v.Bounds = self._fuori()
                # coperta da un menu torna fra un attimo; usata da Jack deve continuare a disegnare
                sveglia = not s["pronta"].is_set() or time.time() - s["jack"] < LAVORO or (n == self.scelta.get(self.chat) and self.posto)
                if v.Visible != bool(sveglia):
                    v.Visible = bool(sveglia)

    def _video(self, s: dict) -> None:
        """Un video a schermo intero riempirebbe solo il riquadro: si allarga tutta la finestra di Jack. Ma soltanto per la pagina che l'utente
        ha davanti: una di Jack, nascosta o dietro a un altro programma, non gli prende lo schermo."""
        si = s["v"].CoreWebView2.ContainsFullScreenElement
        if si and not self.intero and s["v"].Left >= 0 and _windows().GetForegroundWindow() == self.finestra.native.Handle.ToInt64():
            self._intero(s["n"])
        elif not si and self.intero == s["n"]:
            self._intero(0)
        self._disponi()

    def _intero(self, n: int) -> None:
        """La finestra di Jack prende tutto lo schermo per quella scheda; con 0 torna com'era."""
        from System.Windows.Forms import FormBorderStyle, FormWindowState, Screen
        casa, s, self.intero = self.finestra.native, self.schede.get(self.intero), n
        if n:
            schermo, stato = Screen.FromControl(casa).Bounds, casa.WindowState
            self.prima = stato, casa.FormBorderStyle, casa.RestoreBounds if str(stato) == "Maximized" else casa.Bounds
            casa.WindowState = FormWindowState.Normal   # ingrandita lascerebbe in vista la barra di Windows
            casa.FormBorderStyle, casa.Bounds = getattr(FormBorderStyle, "None"), schermo
            return
        stato, casa.FormBorderStyle, casa.Bounds = self.prima
        if str(casa.WindowState) != "Minimized":   # il video e' finito mentre l'utente faceva altro: non gli si apre davanti
            casa.WindowState = stato
        if s and (m := s["v"].CoreWebView2) and m.ContainsFullScreenElement:   # se n'e' andato l'utente, non lei: tornandoci si ritrova la pagina
            m.ExecuteScriptAsync("document.exitFullscreen()")

    def _davanti(self, s: dict) -> None:
        self.scelta[s["chat"]] = s["n"]
        self._viva(s)
        self._disponi()
        self._stato(s)

    def _apri(self, s: dict) -> None:
        """Il pannello si apre da solo sulla scheda dove lavora Jack: adesso, o quando l'utente torna in quella sessione."""
        s["apri"] = s["chat"] != self.chat or not self.mostra
        if not s["apri"]:
            self.dillo({"che": "apri", "chat": s["chat"]})

    def _dove(self, s: dict) -> dict:
        """Dove si vede la pagina, per la freccia di Jack. {} = non e' la scheda davanti, o non si vede: li' la freccia indicherebbe un'altra cosa."""
        v = s["v"]
        if v.Left < 0 or not v.Visible or not v.Width or not (r := self._in_vista(v)):
            return {}
        w = r.right - r.left
        return {"x": r.left, "y": r.top, "w": w, "h": r.bottom - r.top, "dpr": w / v.Width * self.scala * v.ZoomFactor}

    def _in_vista(self, cosa) -> W.RECT | None:
        """Dove sta sullo schermo, nei pixel veri: quelli della cornice. None = la finestra e' ridotta a icona, o nel mezzo ce n'e' un'altra."""
        casa, u, r = self.finestra.native, _windows(), W.RECT()
        if str(casa.WindowState) == "Minimized":
            return None
        with _pixel_veri():
            u.GetWindowRect(cosa.Handle.ToInt64(), ctypes.byref(r))
            w, h = r.right - r.left, r.bottom - r.top
            for a, b in ((0.5, 0.5), (0.2, 0.8), (0.8, 0.8)):   # dove c'e' la scheda della cornice si guarda un po' piu' in la'
                sopra = u.GetAncestor(u.WindowFromPoint(W.POINT(int(r.left + w * a), int(r.top + h * b))), 2)
                if sopra == casa.Handle.ToInt64():
                    break
                if not sopra or u.GetWindowLongW(sopra, -20) & _CORNICE != _CORNICE:
                    return None
        return r

    def _scrive(self, s: dict) -> bool:
        """L'utente ha la tastiera proprio in quella pagina? Non basta che Jack sia davanti: di solito scrive in chat, e li' Jack va avanti."""
        v = s["v"]
        return bool(v.Left >= 0 and v.Visible and self._ha_i_tasti(s))

    def _ha_i_tasti(self, s: dict) -> bool:
        """La tastiera e' ancora li' dentro, anche se davanti adesso c'e' un'altra scheda."""
        u, f, casa = _windows(), _Fuoco(ctypes.sizeof(_Fuoco)), self.finestra.native.Handle.ToInt64()
        return bool(u.GetForegroundWindow() == casa and u.GetGUIThreadInfo(u.GetWindowThreadProcessId(casa, None), ctypes.byref(f)) and u.IsChild(s["v"].Handle.ToInt64(), f.fuoco))

    def _mostra(self, s: dict, guida: bool) -> None:
        """La porta davanti. In una guida la tastiera la segue, se era in un'altra pagina di quella sessione: copiata una chiave di la', qui basta Ctrl+V. A chi sta scrivendo in chat non si toglie."""
        segue = guida and any(self._ha_i_tasti(x) for x in list(self.schede.values()) if x is not s and x["chat"] == s["chat"])
        self._davanti(s)
        if segue:
            s["v"].Visible = True
            s["v"].Focus()

    def _lavora(self, s: dict) -> dict:
        """Jack la sta usando: resta sveglia, e si dice dov'e'."""
        self._viva(s)
        s["jack"] = time.time()
        if self._guida(s["chat"]):
            self.guide[s["chat"]] = s["jack"]
        self._disponi()
        self._stato(s)
        return {"ok": True, **self._dove(s)}

    def _ferma(self, s: dict) -> bool:
        """Non la guarda e non la usa nessuno da un po', non suona e non sta scaricando niente."""
        m, s["scarica"] = s["v"].CoreWebView2, [x for x in s["scarica"] if str(x.State) == "InProgress"]
        return bool(m and not s["v"].Visible and time.time() - max(s["usata"], s["jack"]) > LAVORO and not s["scarica"] and not m.IsDocumentPlayingAudio)

    def _alleggerisci(self) -> None:
        """Le schede che non servono piu' non disegnano: niente processore per pagine che nessuno guarda. E se in tutto sono piu' di MASSIMO quelle
        delle altre sessioni dormono: meno memoria, e si svegliano come le si era lasciate. Oltre il doppio si spengono quelle viste da piu' tempo:
        resta l'indirizzo, ma quello scritto a meta' si perde, ed e' l'ultima strada."""
        self._disponi()
        accese = [s for s in self.schede.values() if not s["spenta"]]
        if len(accese) <= MASSIMO:
            return
        troppe = len(accese) - 2 * MASSIMO
        for s in sorted((s for s in accese if s["chat"] != self.chat and self._ferma(s)), key=lambda s: s["usata"]):
            if troppe > 0 and _SITO.match(s["url"]):
                troppe -= 1
                self._spegni(s)
            elif not s["v"].CoreWebView2.IsSuspended:
                with contextlib.suppress(Exception):   # il motore puo' dire di no: resta sveglia
                    s["v"].CoreWebView2.TrySuspendAsync()

    def _spegni(self, s: dict) -> None:
        from Microsoft.Web.WebView2.WinForms import WebView2
        self.finestra.native.Controls.Remove(s["v"])
        s["v"].Dispose()
        s.update(v=WebView2(), spenta=True, bersaglio="", carica=False)
        s["pronta"].clear()

    def _riposa(self) -> None:
        while True:
            time.sleep(20)
            if self.schede:
                try:
                    self._fa(self._alleggerisci)
                except Exception:  # noqa: BLE001 - finestra occupata: al prossimo giro. Chiusa: basta
                    if self.finestra.events.closed.is_set():
                        return

    def _tasto(self, s: dict, t) -> None:
        """I tasti del browser, anche col cursore dentro la pagina. Gli altri sono del sito."""
        tasto = str(t.KeyCode)
        if not t.Control or t.Alt or tasto not in ("T", "W", "L", "Tab"):
            return
        t.Handled = True
        if tasto == "W":
            self._dopo(lambda: self._su(s, "chiudi", {"tasti": True}))
        elif tasto == "Tab":
            sue = [x for x in self.schede.values() if x["chat"] == s["chat"]]
            altra = sue[(sue.index(s) + (-1 if t.Shift else 1)) % len(sue)]
            self._dopo(lambda: self._su(altra, "scegli", {"tasti": True}))
        else:
            self._barra(s["chat"], tasto.lower())

    def _barra(self, chat: str, tasto: str = "l") -> None:
        """La tastiera va all'indirizzo, nella pagina di Jack: con «t» in una scheda nuova."""
        self.finestra.native.webview.Focus()
        self.dillo({"che": "tasto", "tasto": tasto, "chat": chat})

    def _tastiera(self, chat: str) -> None:
        """I tasti vanno alla pagina davanti, o all'indirizzo se li' non c'e' niente. Solo dopo un gesto dell'utente sulle schede (una scelta,
        Ctrl+W, Ctrl+Tab): da sola li toglierebbe a chi sta scrivendo in chat."""
        s = self.schede.get(self.scelta.get(chat, 0))
        if not s or self._bianca(s) or s["guasto"]:
            self._barra(chat)
            return
        s["v"].Visible = True   # nascosta non li prenderebbe, e la pagina di Jack puo' non aver ancora detto dove metterla
        s["v"].Focus()

    # ---- quello che chiede la pagina di Jack
    def comando(self, c: dict) -> dict:
        fai, n = str(c.get("fai") or ""), int(c.get("n") or 0)
        if fai == "sessione":
            return self._fa(lambda: self._sessione(str(c.get("chat") or "")[:200], str(c.get("da") or "")[:200], bool(c.get("mostra")), bool(c.get("stretta"))))
        if fai == "posto":
            return self._fa(lambda: self._posto(c))
        if fai == "nuova":
            if not self.chat:
                return {"ok": False}
            return {"ok": True, "n": self._fa(lambda: self._nuova(self.chat, indirizzo(c.get("url")))["n"])}
        if fai == "foto":
            return {"ok": True, "foto": self._foto(n)}
        if fai == "svuota":
            return {"ok": self._svuota()}
        if fai == "accanto":
            self.accanto = {str(x) for x in c.get("chat") or []}
            return {"ok": True}
        if fai == "aperte":   # le sessioni che hanno pagine: di una cancellata altrove la pagina di Jack se ne accorge dopo
            return self._fa(lambda: {"ok": True, "chat": sorted({s["chat"] for s in self.schede.values()})})
        if fai == "dimentica":
            return self._fa(lambda: self._dimentica([str(x) for x in c.get("chat") or []], str(c.get("a") or "")[:200]))
        s = self.schede.get(n)
        if not s or s["chat"] != self.chat:
            return {"ok": False}
        return self._fa(lambda: self._su(s, fai, c))

    def _su(self, s: dict, fai: str, c: dict) -> dict:
        m = s["v"].CoreWebView2
        if fai == "chiudi":
            self._chiudi(s["n"])
        elif fai == "scegli":
            s["sua"] = False
            self._davanti(s)
        elif fai == "vai":
            self._vai(s, indirizzo(c.get("url")))
            self._viva(s)
            if not c.get("quieta"):   # l'anteprima che si apre mentre l'utente scrive in chat: la tastiera resta li'
                s["v"].Focus()
        elif fai == "ricarica" and s["spenta"]:
            self._viva(s)
        elif not m:
            return {"ok": False}
        elif fai == "indietro":
            m.GoBack()
        elif fai == "avanti":
            m.GoForward()
        elif fai == "ricarica":
            self._viva(s)
            m.Reload()
        elif fai == "ferma":
            m.Stop()
        elif fai == "aprila" and s["fermata"]:   # la riapre il sito stesso, col permesso dell'utente: cosi' un accesso sa ancora a chi rispondere
            m.CallDevToolsProtocolMethodAsync("Runtime.evaluate", json.dumps({"expression": f"window.open({json.dumps(s['fermata'])})", "userGesture": True}))
            self._segna(s, fermata="")
        else:
            return {"ok": False}
        if c.get("tasti"):
            self._tastiera(s["chat"])
        return {"ok": True}

    def _svuota(self) -> bool:
        """Esce da tutti i siti: chiude le schede di ogni sessione e cancella accessi, cookie e memoria di questo browser. True solo a cosa fatta."""
        from System import Action
        from System.Threading.Tasks import Task
        fatto, esito = threading.Event(), {}

        def chiudi() -> dict:   # prima le pagine: una ancora aperta riscriverebbe il suo accesso. Ne resta una vuota, che fa la pulizia
            vecchie = sorted(self.schede, key=lambda n: self.schede[n]["v"].CoreWebView2 is None)   # una col motore caduto non pulisce niente
            for n in vecchie[1:]:
                self._chiudi(n)
            s = self.schede[vecchie[0]] if vecchie else self._nuova(self.chat)
            self._vai(s, "about:blank")
            self._viva(s)
            return s

        def pulisci(s: dict) -> None:
            def finito(t) -> None:
                esito["ok"] = not (t.IsFaulted or t.IsCanceled)
                fatto.set()
            s["v"].CoreWebView2.Profile.ClearBrowsingDataAsync().ContinueWith(Action[Task](finito))
        try:
            s = self._fa(chiudi)
            s["pronta"].wait(10)
            for _ in range(20):   # la pagina di prima se n'e' andata davvero
                if self._fa(lambda: str(s["v"].CoreWebView2.Source)) == "about:blank":
                    break
                time.sleep(0.1)
            self._fa(lambda: pulisci(s))
            fatto.wait(30)
            self._fa(lambda: self._chiudi(s["n"]))
        except Exception:  # noqa: BLE001 - la finestra si chiude, il motore non parte: non e' uscito, e si dice
            return False
        return bool(esito.get("ok"))

    def _passa(self, da: str, a: str) -> None:
        """Le schede di una sessione passano a un'altra, che si trova davanti la stessa."""
        if da and a and da != a and da in self.scelta:
            for s in self.schede.values():
                if s["chat"] == da:
                    s["chat"] = a
            self.scelta[a] = self.scelta.pop(da)

    def _sessione(self, chat: str, da: str = "", mostra: bool = False, stretta: bool = False) -> dict:
        """La sessione aperta nella pagina. «da»: le schede aperte prima che avesse un nome passano a lei."""
        self._passa(da, chat)
        self.chat, self.mostra, self.stretta = chat, mostra, stretta and not mostra
        if mostra and chat != "nuova":
            self.viste.add(chat)
        self._disponi()
        sue = [s for s in self.schede.values() if s["chat"] == chat]
        for s in sue:
            self._stato(s)
        if mostra and [s for s in sue if s.pop("apri", False)]:   # ci ha lavorato Jack mentre l'utente era altrove
            self.dillo({"che": "apri", "chat": chat})
        return {"ok": True, "davanti": self.scelta.get(chat, 0)}

    def _dimentica(self, chat: list[str], a: str = "") -> dict:
        """Sessioni cancellate: le loro pagine non le riaprirebbe piu' nessuno, con dentro gli accessi dell'utente. «a»: la sessione che se le tiene (una
        temporanea che resta ha un nome nuovo): la pagina di Jack la apre fra un attimo, e intanto si vede com'era."""
        self.viste.difference_update(chat)
        for x in chat if a else ():
            self._passa(x, a)
            self.chat = a if self.chat == x else self.chat
        for n in [n for n, s in self.schede.items() if s["chat"] in chat]:
            self._chiudi(n)
        return {"ok": True}

    def _posto(self, c: dict) -> dict:
        """Il riquadro nella pagina, in pixel suoi; «dpr» li fa diventare quelli dello schermo."""
        dpr = min(max(float(c.get("dpr") or 1), 0.25), 8)
        if c.get("dpr"):   # vale anche per le schede (DeviceDpi qui dice sempre 96): conta le «Dimensioni testo» di Windows, non lo zoom di Jack
            self.scala = dpr / (self.finestra.native.webview.ZoomFactor or 1)
        x, y, w, h = (round(float(c.get(k) or 0) * dpr) for k in ("x", "y", "w", "h"))
        self.posto = (x, y, w, h) if w >= 60 and h >= 60 else None
        self.coperto = bool(c.get("coperto"))
        self._disponi()
        return {"ok": True}

    def _foto(self, n: int) -> str:
        """La scheda com'e' adesso, per quando ci passa sopra un menu di Jack."""
        from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat
        from System.IO import MemoryStream
        from System import Action
        from System.Threading.Tasks import Task
        s, fatto, flusso = self.schede.get(n), threading.Event(), MemoryStream()
        if not s:
            return ""

        def scatta() -> None:
            s["v"].CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Jpeg, flusso).ContinueWith(
                Action[Task](lambda t: fatto.set()))
        try:
            self._fa(scatta)
            if not fatto.wait(2):
                return ""
            return "data:image/jpeg;base64," + base64.b64encode(bytes(flusso.ToArray())).decode() if flusso.Length else ""
        except Exception:  # noqa: BLE001
            return ""

    # ---- quello che chiedono le mani di Jack (app/pannello.py)
    def _piu_larga(self) -> bool:
        from System.Windows.Forms import Screen
        casa = self.finestra.native
        area, larga = Screen.FromControl(casa).WorkingArea, round(LARGA * self.scala)
        larga = min(larga, area.Width)
        if str(casa.WindowState) != "Normal" or larga <= casa.Width or larga < MINIMA * self.scala:   # ridotta a icona non si tira su; di uno schermo piccolo di piu' non si puo'
            return False
        casa.SetBounds(max(area.Left, min(casa.Left, area.Left + area.Width - larga)), casa.Top, larga, casa.Height)
        return True

    def _allarga(self) -> None:
        """In una finestra stretta chat e pagina insieme non ci stanno, e Jack lavorava in una finestra a parte, che sembra il Chrome dell'utente. Si allarga quella di Jack, restando dentro allo schermo: poi e' la
        pagina a dire che il pannello ci sta. Chi lo chiede aspetta due secondi (app/pannello.py)."""
        self.stretta = False   # una volta: se non basta non si riprova a ogni passo
        if self._fa(self._piu_larga, 1):
            fine = time.monotonic() + 1.2
            while not self.mostra and time.monotonic() < fine:
                time.sleep(0.03)

    def _ospita(self, chat: str) -> bool:
        """La sessione aperta, o una gia' vista qui: intanto l'utente e' andato a guardare altro, e tornando trova tutto al suo posto. Se invece adesso
        ce l'ha in un riquadro accanto no: la sta guardando, e la scheda non la vedrebbe."""
        return bool(chat) and (self.mostra if chat == self.chat else chat in self.viste and chat not in self.accanto)

    def rispondi(self, c: dict) -> dict:
        fai, chat = c.get("fai"), str(c.get("chat") or "")
        if fai == "ospita":
            aperta = chat == self.chat
            if aperta and self.stretta and chat != "nuova":
                self._allarga()
            si = self._ospita(chat) and (aperta or float(c.get("fermo") or 0) < VICINO)
            if si and c.get("telefono"):   # guarda lo schermo del PC da li': non basta che la sessione sia aperta, Jack dev'essere in vista
                si = bool(self._fa(lambda: self._in_vista(self.finestra.native)))
            s = self.schede.get(self.scelta.get(chat, 0))   # il resto serve con due finestre di Jack: vedi pannello.chiedi
            return {"si": si, "aperta": si and aperta, "pagina": bool(si and s and not self._bianca(s)), "in_uso": si and _in_uso()}
        if fai == "nuova" and self._ospita(chat):
            s = self._fa(lambda: self._nuova(chat, davanti=not self._guida(chat), jack=True))
            s["pronta"].wait(10)
            self._apri(s)
            return {"bersaglio": s["bersaglio"]}
        if fai == "fine_guida":
            return {"ok": bool(self.guide.pop(chat, None))}
        if fai == "davanti":
            s = self.schede.get(self.scelta.get(chat, 0))
            if not s or self._bianca(s):
                return {}
            self._fa(lambda: self._viva(s))
            s["pronta"].wait(10)
            return {"bersaglio": s["bersaglio"]}
        s = next((x for x in list(self.schede.values()) if x["bersaglio"] and x["bersaglio"] == c.get("bersaglio")), None)
        if s and fai == "chiudi":
            tutte = list(self.schede.values())
            if c.get("se_altre") and not any(x is not s and x["chat"] == s["chat"] for x in tutte):
                return {"ok": False}
            poi = next((x["n"] for x in tutte if c.get("poi") and x["bersaglio"] == c["poi"]), 0)
            self._fa(lambda: self._chiudi(s["n"], poi))
            return {"ok": True}
        if s and fai == "mostra":   # l'utente la deve vedere: la guida gli indica dove cliccare, o adesso tocca a lui
            if c.get("guida"):
                self.guide[s["chat"]] = time.time()
            elif self._guida(s["chat"]) and self.scelta.get(s["chat"]) != s["n"]:
                return {"ok": False}
            self._fa(lambda: self._mostra(s, bool(c.get("guida"))))
            self._apri(s)
            return {"ok": True}
        if s and fai == "figlia":   # il clic di Jack ha aperto una scheda? Si dice una volta sola. Una nata prima di «dal» l'ha aperta l'utente: e' sua
            nata, quando = s.pop("figlia", None) or (None, 0.0)
            if not nata or quando < float(c.get("dal") or 0):
                return {}
            nata["pronta"].wait(8)
            if nata["n"] not in self.schede:
                return {}
            self._fa(lambda: self._viva(nata))
            return {"bersaglio": nata["bersaglio"]}
        if s and fai == "lavora":
            return self._fa(lambda: self._lavora(s))
        if s and fai == "dove":   # la sola domanda: non tiene sveglia la scheda e non ridisegna la striscia
            return self._fa(lambda: self._dove(s), 1)
        if s and fai == "scrive":
            return {"si": self._fa(lambda: self._scrive(s), 1)}
        return {}
