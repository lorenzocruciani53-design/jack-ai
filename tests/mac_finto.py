"""Un Mac finto per le prove: i programmi, le loro finestre e i pulsanti che dicono a chi li legge (l'accessibilita') sono oggetti di Python. Chi lo importa ha Quartz,
ApplicationServices e Foundation finti e app/mac.py che crede di essere su un Mac. Niente mouse, tastiera, schermo o programmi veri. Non e' una prova: la usano test_*_mac.py."""
import datetime
import os
import pathlib
import sys
import tempfile
import types
import zlib

DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_mac_"))
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

EVENTI: list = []       # tasti e mouse mossi da Jack
FATTI: list = []        # (elemento, che cosa) chiesti al programma da dentro
STATO = {"cursore": (500.0, 400.0), "davanti": None, "lingua": "dd/MM", "a_chi": None}
FINESTRE: list = []     # quelle del sistema, dalla piu' davanti (vedi finestra())
NEL_DOCK: list = []     # quelle ridotte a icona: il loro elemento ha AXMinimized


class El:
    """Un elemento dell'accessibilita'. «su» = che cosa succede a ogni azione ({"AXPress": funzione}); una funzione puo' ritornare un codice d'errore."""

    def __init__(self, ruolo="", zona=None, figli=(), su=None, cambia=None, **attributi):
        self.a = {"AXRole": ruolo, "AXChildren": list(figli), "AXEnabled": True, **attributi}
        if zona:
            x, y, w, h = zona
            self.a.update(AXPosition=("punto", x, y), AXSize=("misura", w, h))
        self.su, self.cambia, self.pid = su or {}, cambia, 0
        for f in figli:
            f.a.setdefault("AXParent", self)

    def zona(self):
        p, m = self.a.get("AXPosition"), self.a.get("AXSize")
        return (p[1], p[2], m[1], m[2]) if p and m else None

    def __repr__(self):
        return f"<{self.a['AXRole']} {self.a.get('AXTitle') or self.a.get('AXDescription') or ''}>"


class Data:
    """NSDate."""
    def __init__(self, secondi):
        self.secondi = secondi

    def timeIntervalSince1970(self):  # noqa: N802
        return self.secondi


def data(*pezzi):
    return Data(datetime.datetime(*pezzi).timestamp())


def tendina(nome, zona, voci, scelta, quando=lambda v: None, aperta=lambda: None):
    """Un menu a tendina: premuto apre il suo menu, e scelta una voce lo richiude."""
    def apre(el):
        aperta()
        def sceglie(v):
            el.a.update(AXValue=v.a["AXTitle"], AXChildren=[])
            quando(v.a["AXTitle"])
        el.a["AXChildren"] = [El("AXMenu", zona, [El("AXMenuItem", zona, su={"AXPress": sceglie}, AXTitle=v) for v in voci], su={"AXCancel": lambda _m: el.a.update(AXChildren=[])})]
    return El("AXPopUpButton", zona, su={"AXPress": apre}, AXTitle=nome, AXValue=scelta)


def col_mouse(fa, *a, **k):
    """Un clic fatto proprio col mouse, come nei programmi che da dentro non si lasciano premere."""
    from app import senza_mouse_mac
    da_premere, senza_mouse_mac.da_premere = senza_mouse_mac.da_premere, lambda _e: None
    try:
        return fa(*a, **k)
    finally:
        senza_mouse_mac.da_premere = da_premere


PROGRAMMI: dict = {}    # pid -> l'elemento del programma


def programma(pid, nome, *finestre):
    """Un programma aperto, con le sue finestre (elementi AXWindow): la prima e' quella col cursore."""
    app = El("AXApplication", AXTitle=nome, AXWindows=list(finestre), AXFocusedWindow=finestre[0] if finestre else None, AXMainWindow=finestre[0] if finestre else None)
    app.a["AXChildren"] = list(finestre)
    app.pid = pid
    for w in finestre:
        w.a.setdefault("AXParent", app)
    PROGRAMMI[pid] = app
    return app


def finestra(numero, pid, titolo, x, y, w, h, piano=0):
    return {"kCGWindowLayer": piano, "kCGWindowOwnerName": PROGRAMMI[pid].a["AXTitle"], "kCGWindowName": titolo, "kCGWindowNumber": numero, "kCGWindowOwnerPID": pid,
            "kCGWindowBounds": {"X": x, "Y": y, "Width": w, "Height": h}}


Q = types.ModuleType("Quartz")
for _n in ("MouseMoved", "LeftMouseDown", "LeftMouseUp", "RightMouseDown", "RightMouseUp", "OtherMouseDown", "OtherMouseUp", "LeftMouseDragged", "RightMouseDragged", "OtherMouseDragged"):
    setattr(Q, f"kCGEvent{_n}", f"kCGEvent{_n}")
Q.kCGMouseEventClickState, Q.kCGHIDEventTap, Q.kCGScrollEventUnitLine = "clic", "tap", "righe"
Q.kCGEventFlagMaskCommand, Q.kCGEventFlagMaskControl, Q.kCGEventFlagMaskAlternate, Q.kCGEventFlagMaskShift, Q.kCGEventFlagMaskSecondaryFn = 1, 2, 4, 8, 16
Q.kCGWindowListOptionOnScreenOnly, Q.kCGWindowListExcludeDesktopElements, Q.kCGNullWindowID = 1, 16, 0
Q.CGEventCreate = lambda _s: {}
Q.CGEventGetLocation = lambda _e: types.SimpleNamespace(x=STATO["cursore"][0], y=STATO["cursore"][1])
Q.CGEventCreateMouseEvent = lambda _s, tipo, punto, bottone: {"tipo": tipo, "punto": tuple(punto), "bottone": bottone}
Q.CGEventSetIntegerValueField = lambda e, campo, v: e.__setitem__(campo, v)
Q.CGEventCreateKeyboardEvent = lambda _s, codice, giu: {"tipo": "tasto", "codice": codice, "giu": giu}
Q.CGEventSetFlags = lambda e, b: e.__setitem__("bandiere", b)
Q.CGEventKeyboardSetUnicodeString = lambda e, n, testo: e.__setitem__("carattere", testo)
Q.CGEventCreateScrollWheelEvent = lambda _s, unita, n, quanto: {"tipo": "rotella", "quanto": quanto}
Q.CGWindowListCopyWindowInfo = lambda quali, _w: list(FINESTRE) + ([] if quali & 1 else list(NEL_DOCK))
Q.CGPreflightScreenCaptureAccess = lambda: True
Q.CGRequestScreenCaptureAccess = lambda: True


def _posta(_tap, e):
    EVENTI.append(e)
    if str(e.get("tipo", "")).endswith(("Moved", "Dragged")):
        STATO["cursore"] = e["punto"]
    if STATO["a_chi"]:
        STATO["a_chi"](e)


Q.CGEventPost = _posta

AS = types.ModuleType("ApplicationServices")
AS.kAXValueCGPointType, AS.kAXValueCGSizeType = "punto", "misura"
AS.AXIsProcessTrusted = lambda: True
AS.AXIsProcessTrustedWithOptions = lambda _o: True
SISTEMA = El("AXSystemWide")
AS.AXUIElementCreateSystemWide = lambda: SISTEMA
AS.AXUIElementCreateApplication = lambda pid: PROGRAMMI.get(pid) or El()
AS.AXUIElementSetMessagingTimeout = lambda _el, _s: 0


def _pid(el, _n):
    while el is not None:
        if el.pid:
            return 0, el.pid
        el = el.a.get("AXParent")
    return -25202, 0


def _leggi(el, nome, _n):
    if el is SISTEMA and nome == "AXFocusedApplication":
        return (0, PROGRAMMI[STATO["davanti"]]) if STATO["davanti"] else (-25212, None)
    v = el.a.get(nome)
    v = v() if callable(v) else v
    return (0, v) if v is not None else (-25212 if nome in el.a else -25205, None)


def _metti(el, nome, v):
    FATTI.append((el, nome, v))
    if nome == "AXFrontmost" and v and el.pid:
        STATO["davanti"] = el.pid
    if el.cambia:
        return el.cambia(el, nome, v) or 0
    el.a[nome] = v
    return 0


def davanti_a_tutte(pid, titolo):
    """La finestra passa davanti alle altre: i tasti vanno dove andavano."""
    sue = [w for w in FINESTRE if (w["kCGWindowOwnerPID"], w["kCGWindowName"]) == (pid, titolo)][:1]
    FINESTRE[:] = sue + [w for w in FINESTRE if w not in sue]


def _fai(el, che):
    FATTI.append((el, che, None))
    if che == "AXRaise" and el.a["AXRole"] == "AXWindow":
        davanti_a_tutte(_pid(el, None)[1], el.a.get("AXTitle", ""))
        return 0
    if che not in el.su:
        return -25206
    return el.su[che](el) or 0


def _sotto(dove, x, y, _n):
    """L'elemento piu' interno in quel punto, dalla finestra piu' davanti."""
    app = PROGRAMMI.get(STATO["davanti"]) if dove is SISTEMA else dove

    def dentro(el):
        z = el.zona()
        if z and not (z[0] <= x < z[0] + z[2] and z[1] <= y < z[1] + z[3]):
            return None
        for f in reversed(el.a.get("AXChildren") or []):
            if (d := dentro(f)) is not None:
                return d
        return el if z else None
    el = dentro(app) if app else None
    return (0, el) if el is not None else (-25212, None)


def _valore(v, tipo, _n):
    if isinstance(v, tuple) and v[0] == tipo == "punto":
        return True, types.SimpleNamespace(x=v[1], y=v[2])
    if isinstance(v, tuple) and v[0] == tipo == "misura":
        return True, types.SimpleNamespace(width=v[1], height=v[2])
    return False, None


AS.AXUIElementGetPid, AS.AXUIElementCopyAttributeValue, AS.AXUIElementSetAttributeValue = _pid, _leggi, _metti
AS.AXUIElementPerformAction, AS.AXUIElementCopyElementAtPosition, AS.AXValueGetValue = _fai, _sotto, _valore
AS.AXUIElementCopyActionNames = lambda el, _n: (0, list(el.su))
AS.AXUIElementIsAttributeSettable = lambda el, nome, _n: (0, el.a["AXRole"] in ("AXTextField", "AXTextArea", "AXComboBox", "AXSlider") and not el.a.get("fisso"))

F = types.ModuleType("Foundation")
F.NSDate = types.SimpleNamespace(dateWithTimeIntervalSince1970_=Data)
F.NSLocale = types.SimpleNamespace(currentLocale=lambda: None)
F.NSDateFormatter = types.SimpleNamespace(dateFormatFromTemplate_options_locale_=lambda _t, _o, _l: STATO["lingua"])
sys.modules.update(Quartz=Q, ApplicationServices=AS, Foundation=F)

from app import foto, mac  # noqa: E402


def _foto(x, y, w, h):
    """Lo schermo finto: ogni elemento e' un riquadro, e il suo grigio cambia con quello che c'e' scritto. Quello vero di chi lancia le prove non c'entra."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (max(1, w), max(1, h)), "#dddddd")
    d = ImageDraw.Draw(img)

    def disegna(el):
        if z := el.zona():
            detto = " ".join(str(v) for k in ("AXTitle", "AXValue", "AXDescription", "AXEnabled", "AXSelected") if not callable(v := el.a.get(k)))
            d.rectangle((z[0] - x, z[1] - y, z[0] + z[2] - x, z[1] + z[3] - y), fill=(30 + zlib.crc32(detto.encode()) % 190,) * 3, outline="black")
        for f in el.a.get("AXChildren") or []:
            disegna(f)
    for pid in sorted(PROGRAMMI, key=lambda p: p == STATO["davanti"]):   # quello davanti per ultimo: sopra agli altri
        disegna(PROGRAMMI[pid])
    return img


foto.prendi = _foto
mac.SU_MAC = True
mac._comando = lambda *a, **k: (0, "", "")
esiti: list = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


def fine():
    print(f"{sum(esiti)} su {len(esiti)}")
    sys.exit(0 if all(esiti) else 1)
