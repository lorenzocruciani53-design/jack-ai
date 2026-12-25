"""Jack usa il Mac (app/mac.py): clic, doppio clic, scorrere, scrivere con gli accenti, cmd+c, aprire app,
elencare e mettere davanti le finestre, leggere i pulsanti veri, permessi mancanti detti in chiaro.
Gira su Windows facendo finta di essere un Mac: Quartz, l'accessibilita' e i programmi del Mac (open, osascript,
pbcopy) sono finti. Niente mouse, tastiera, schermo o app veri."""
import os, sys, time, types, pathlib, shutil, tempfile
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="")
DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_mac_"))
os.environ.update(JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import mac, mano, pc_schermo, elementi, dove_app

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# ------------------------------------------------------------------ un Mac finto

EVENTI = []          # tutto quello che Jack "fa" con mouse e tastiera
COMANDI = []         # i programmi del Mac chiamati (open, osascript, pbcopy...)
STATO = {"cursore": (500.0, 400.0), "appunti": "di prima", "schermo_ok": True, "fidato": True,
         "finestre": [
             {"kCGWindowLayer": 0, "kCGWindowOwnerName": "WhatsApp", "kCGWindowName": "Chat", "kCGWindowNumber": 11,
              "kCGWindowOwnerPID": 123, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 1000, "Height": 800}},
             {"kCGWindowLayer": 25, "kCGWindowOwnerName": "SystemUIServer", "kCGWindowName": "", "kCGWindowNumber": 2,
              "kCGWindowOwnerPID": 50, "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 1440, "Height": 24}},
             {"kCGWindowLayer": 0, "kCGWindowOwnerName": "Google Chrome", "kCGWindowName": "Meteo - Roma",
              "kCGWindowNumber": 22, "kCGWindowOwnerPID": 456, "kCGWindowBounds": {"X": 50, "Y": 50, "Width": 1200, "Height": 700}},
         ]}

Q = types.ModuleType("Quartz")
for i, nome in enumerate(["kCGEventMouseMoved", "kCGEventLeftMouseDown", "kCGEventLeftMouseUp", "kCGEventRightMouseDown",
                          "kCGEventRightMouseUp", "kCGEventOtherMouseDown", "kCGEventOtherMouseUp",
                          "kCGEventLeftMouseDragged", "kCGEventRightMouseDragged", "kCGEventOtherMouseDragged"]):
    setattr(Q, nome, nome)
Q.kCGMouseEventClickState, Q.kCGHIDEventTap, Q.kCGScrollEventUnitLine = "clic", "tap", "righe"
Q.kCGEventFlagMaskCommand, Q.kCGEventFlagMaskControl, Q.kCGEventFlagMaskAlternate = 1, 2, 4
Q.kCGEventFlagMaskShift, Q.kCGEventFlagMaskSecondaryFn = 8, 16
Q.kCGWindowListOptionOnScreenOnly, Q.kCGWindowListExcludeDesktopElements, Q.kCGNullWindowID = 1, 16, 0
Q.CGEventCreate = lambda _s: {}
Q.CGEventGetLocation = lambda _e: types.SimpleNamespace(x=STATO["cursore"][0], y=STATO["cursore"][1])
Q.CGEventCreateMouseEvent = lambda _s, tipo, punto, bottone: {"tipo": tipo, "punto": tuple(punto), "bottone": bottone}
Q.CGEventSetIntegerValueField = lambda e, campo, v: e.__setitem__(campo, v)
Q.CGEventCreateKeyboardEvent = lambda _s, codice, giu: {"tipo": "tasto", "codice": codice, "giu": giu}
Q.CGEventSetFlags = lambda e, b: e.__setitem__("bandiere", b)
Q.CGEventKeyboardSetUnicodeString = lambda e, n, testo: e.__setitem__("carattere", testo)
Q.CGEventCreateScrollWheelEvent = lambda _s, unita, n, quanto: {"tipo": "rotella", "quanto": quanto}
Q.CGWindowListCopyWindowInfo = lambda quali, _w: list(STATO["finestre"]) + ([] if quali & 1 else list(STATO.get("non in vista", [])))
Q.CGPreflightScreenCaptureAccess = lambda: STATO["schermo_ok"]
Q.CGRequestScreenCaptureAccess = lambda: False


def _posta(_tap, e):
    EVENTI.append(e)
    if str(e.get("tipo", "")).endswith(("Moved", "Dragged")):
        STATO["cursore"] = e["punto"]
Q.CGEventPost = _posta


class El:
    """Un elemento dell'accessibilita' finto."""
    def __init__(self, **attributi):
        self.a = attributi


def _el(ruolo, x, y, w=80, h=24, **altri):
    return El(AXRole=ruolo, AXPosition=("punto", x, y), AXSize=("misura", w, h), **altri)


RIGA = _el("AXRow", 10, 200, 300, 60, AXChildren=[El(AXRole="AXStaticText", AXValue="Babbo"),
                                                   El(AXRole="AXStaticText", AXValue="ci vediamo domani")])
FINESTRA = El(AXRole="AXWindow", AXTitle="Chat", AXPosition=("punto", 0, 0), AXSize=("misura", 1000, 800), AXChildren=[
    _el("AXTextField", 20, 60, 300, 30, AXSubrole="AXSearchField", AXPlaceholderValue="Cerca o avvia una nuova chat",
        AXValue="", AXFocused=True),
    _el("AXButton", 900, 740, AXTitle="Invia"),
    _el("AXButton", 10, 10, AXDescription="Nuova chat"),
    _el("AXTable", 0, 150, 320, 600, AXVisibleRows=[RIGA]),
    _el("AXTextField", 400, 740, 400, 30, AXSubrole="AXSecureTextField", AXTitle="Password", AXValue="segreta"),
    _el("AXStaticText", 400, 5000, AXValue="messaggio scorso via"),
    _el("AXStaticText", 400, 300, 200, 20, AXValue="Oggi"),
])
APP = El(AXTitle="WhatsApp", AXFocusedWindow=FINESTRA)
SISTEMA = El(AXFocusedApplication=APP)

AS = types.ModuleType("ApplicationServices")
AS.kAXValueCGPointType, AS.kAXValueCGSizeType = "punto", "misura"
AS.AXIsProcessTrusted = lambda: STATO["fidato"]
AS.AXIsProcessTrustedWithOptions = lambda _o: STATO["fidato"]
AS.AXUIElementCreateSystemWide = lambda: SISTEMA
APP_DI, PREMUTI = {}, []
AS.AXUIElementCreateApplication = lambda pid: APP_DI.get(pid, APP)
AS.AXUIElementGetPid = lambda el, _n: (0, 123)
AS.AXUIElementSetAttributeValue = lambda el, nome, v: 0


def _copia(el, nome, _n):
    if not STATO["fidato"]:
        return -25211, None
    return (0, el.a[nome]) if nome in el.a else (-25205, None)
AS.AXUIElementCopyAttributeValue = _copia


def _valore(v, tipo, _n):
    if isinstance(v, tuple) and v[0] == tipo == "punto":
        return True, types.SimpleNamespace(x=v[1], y=v[2])
    if isinstance(v, tuple) and v[0] == tipo == "misura":
        return True, types.SimpleNamespace(width=v[1], height=v[2])
    return False, None
AS.AXValueGetValue = _valore
sys.modules["Quartz"], sys.modules["ApplicationServices"] = Q, AS

APP_INSTALLATE = {"Safari", "Calculator", "WhatsApp", "Notes"}


def _comando(argomenti, ingresso=None, secondi=15):
    COMANDI.append((list(argomenti), ingresso))
    if argomenti[0] == "pbpaste":
        return 0, STATO["appunti"], ""
    if argomenti[0] == "pbcopy":
        STATO["appunti"] = ingresso
        return 0, "", ""
    if argomenti[:2] == ["open", "-a"]:
        return (0, "", "") if argomenti[2] in APP_INSTALLATE else (1, "", f"Unable to find application named '{argomenti[2]}'")
    return 0, "", ""


mac._comando = _comando
mac.SU_MAC = True
mano.WINDOWS = False          # niente orologio e cursore di Windows
pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1440, 900)])  # uno schermo da 1440 punti (Jack vede 1280)
_dormi = time.sleep
time.sleep = lambda s: None   # le attese tra un passo e l'altro non servono qui


def tasti_premuti():
    return [(e["codice"], e.get("bandiere"), e.get("carattere")) for e in EVENTI if e.get("tipo") == "tasto" and e["giu"]]


try:
    # ------------------------------------------------------------ mouse
    r = pc_schermo.esegui("schermo_clicca", {"x": 100, "y": 100})
    chk("clic sul Mac: niente AttributeError", r.get("ok"), r)
    giu = [e for e in EVENTI if e.get("tipo") == "kCGEventLeftMouseDown"]
    chk("clic nel punto giusto (coordinate di Jack x 1440/1280)", giu and giu[-1]["punto"] == (112.0, 112.0), giu)
    chk("il cursore si e' visto muovere fin li'", STATO["cursore"] == (112.0, 112.0), STATO["cursore"])
    chk("dopo il clic arriva l'elenco aggiornato della finestra", "Cerca o avvia una nuova chat" in r.get("testo", ""), r)

    EVENTI.clear()
    r = pc_schermo.esegui("schermo_clicca", {"x": 200, "y": 300, "doppio": True})
    giu = [e for e in EVENTI if e.get("tipo") == "kCGEventLeftMouseDown"]
    chk("doppio clic: due pressioni, la seconda segnata come 2", r.get("ok") and [e["clic"] for e in giu] == [1, 2], giu)

    EVENTI.clear()
    r = pc_schermo.esegui("schermo_clicca", {"x": 200, "y": 300, "tasto": "destro"})
    chk("clic destro", r.get("ok") and any(e.get("tipo") == "kCGEventRightMouseDown" for e in EVENTI), EVENTI[-3:])

    EVENTI.clear()
    r = pc_schermo.esegui("schermo_scorri", {"direzione": "giu", "quantita": 2})
    rotella = [e["quanto"] for e in EVENTI if e.get("tipo") == "rotella"]
    chk("scorrere giu' di 2 = 6 righe del Mac (non 240)", r.get("ok") and rotella == [-6], rotella)

    EVENTI.clear()
    mac.Mano().dragTo(300, 300, duration=0.1)
    chk("trascinare: giu', movimenti col tasto premuto, su",
        [e["tipo"] for e in EVENTI if "Mouse" in str(e.get("tipo"))][1] == "kCGEventLeftMouseDown"
        and any(e.get("tipo") == "kCGEventLeftMouseDragged" for e in EVENTI) and EVENTI[-1]["tipo"] == "kCGEventLeftMouseUp")

    # Sul Mac finto di GitHub (22/12) il trascinamento non trascinava: movimenti senza il tasto premuto, e rilascio al punto di partenza.
    EVENTI.clear()
    r = pc_schermo.esegui("schermo_trascina", {"punti": [[100, 100], [200, 150], [300, 100]]})
    tipi = [e["tipo"] for e in EVENTI if "Mouse" in str(e.get("tipo"))]
    dal_giu = tipi[tipi.index("kCGEventLeftMouseDown"):] if "kCGEventLeftMouseDown" in tipi else []
    su = [e["punto"] for e in EVENTI if e.get("tipo") == "kCGEventLeftMouseUp"]
    chk("pc_trascina: tasto giu', solo movimenti «trascina», su nell'ultimo punto", r.get("ok") and len(dal_giu) >= 4
        and set(dal_giu[1:-1]) == {"kCGEventLeftMouseDragged"} and su == [(338.0, 112.0)], (r, dal_giu, su))

    Q.CGGetDisplaysWithPoint = lambda p, _n, _a, _b: (0, (1,), 1) if 0 <= p[0] < 1440 and 0 <= p[1] < 900 else (0, (), 0)
    pc_schermo._FOTO_DI[""] = (1440, 0, 1440, 900)  # la foto era di un secondo monitor, che adesso non c'e' piu'
    EVENTI.clear()
    r = pc_schermo.esegui("schermo_clicca", {"x": 100, "y": 100})
    chk("monitor staccato dopo la foto: non clicca", not r.get("ok") and "non c'è più" in r.get("errore", "") and not EVENTI, r)
    pc_schermo._FOTO_DI.clear()

    STATO["cursore"] = (0.0, 0.0)
    r = pc_schermo.esegui("schermo_clicca", {"x": 100, "y": 100})
    chk("mouse nell'angolo in alto a sinistra = stop d'emergenza anche sul Mac", r.get("fermato"), r)
    from app import cornice
    cornice._FERMA.unlink(missing_ok=True)
    STATO["cursore"] = (500.0, 400.0)

    # ------------------------------------------------------------ tastiera
    EVENTI.clear(); COMANDI.clear()
    r = pc_schermo.esegui("schermo_scrivi_testo", {"testo": "perché è così"})
    scritti = "".join(c for _, _, c in tasti_premuti() if c)
    chk("«perché» si batte coi caratteri del Mac", r.get("ok") and scritti == "perché è così", (r, scritti))
    chk("niente powershell ne' appunti per gli accenti", not COMANDI, COMANDI)

    EVENTI.clear(); COMANDI.clear()
    r = pc_schermo.esegui("schermo_scrivi_testo", {"testo": "riga uno\nriga due"})
    chk("piu' righe: si incolla con pbcopy", r.get("ok") and ["pbcopy"] in [a for a, _ in COMANDI], COMANDI)
    chk("... con cmd+v (non ctrl+v)", (9, 1, None) in tasti_premuti(), tasti_premuti())
    chk("... e poi tornano gli appunti di prima", STATO["appunti"] == "di prima", STATO["appunti"])

    EVENTI.clear()
    r = pc_schermo.esegui("schermo_premi_tasti", {"tasti": "cmd+c"})
    chk("cmd+c resta cmd+c (non win+c, non solo c)", r.get("ok") and (8, 1, None) in tasti_premuti()
        and (55, 1, None) in tasti_premuti(), (r, tasti_premuti()))
    chk("... e lo dice", "Premuto cmd+c" in r.get("testo", ""), r)

    EVENTI.clear()
    r = pc_schermo.esegui("schermo_premi_tasti", {"tasti": "ctrl+v"})
    chk("ctrl+v pensato per Windows diventa cmd+v", (9, 1, None) in tasti_premuti() and "Premuto cmd+v" in r.get("testo", ""), r)

    chk("ctrl+tab resta ctrl+tab (cambia scheda anche sul Mac)", mac.combinazione(["ctrl", "tab"]) == ["ctrl", "tab"])
    chk("alt+tab -> cmd+tab", mac.combinazione(["alt", "tab"]) == ["command", "tab"])
    chk("alt+f4 -> cmd+w", mac.combinazione(["alt", "f4"]) == ["command", "w"])
    chk("tasto Windows / win+r -> Spotlight", mac.combinazione(["win"]) == mac.combinazione(["win", "r"]) == ["command", "space"])
    chk("ctrl+shift+esc -> forza chiusura", mac.combinazione(["ctrl", "shift", "esc"]) == ["command", "option", "escape"])
    chk("invio e canc", mac.combinazione(["invio"]) == ["return"] and mac.combinazione(["delete"]) == ["forwarddelete"])
    chk("cmd+ctrl+f: il ctrl voluto resta", mac.combinazione(["cmd", "ctrl", "f"]) == ["command", "ctrl", "f"])

    EVENTI.clear()
    r = pc_schermo.esegui("schermo_premi_tasti", {"tasti": "invio"})
    chk("invio = return del Mac", r.get("ok") and (36, 0, None) in tasti_premuti(), tasti_premuti())

    # ------------------------------------------------------------ finestre
    r = pc_schermo.esegui("schermo_finestre", {})
    chk("elenco delle finestre sul Mac", r.get("ok") and "» Chat — WhatsApp" in r["testo"] and "Meteo - Roma — Google Chrome" in r["testo"], r)
    chk("niente barra dei menu nell'elenco", "SystemUIServer" not in r.get("testo", ""), r)
    chk("titolo della finestra davanti per la conferma prima di mandare",
        pc_schermo.esegui("schermo_finestra", {}).get("titolo") == "Chat — WhatsApp")

    COMANDI.clear()
    STATO["finestre"].insert(0, STATO["finestre"].pop(2))  # osascript la porta davanti
    metti, AS.AXUIElementSetAttributeValue = AS.AXUIElementSetAttributeValue, lambda *_: -25205  # l'accessibilita' non ci riesce
    r = pc_schermo.esegui("schermo_finestre", {"porta_davanti": "chrome"})
    script = next((a[2] for a, _ in COMANDI if a[0] == "osascript"), "")
    chk("mettere davanti una finestra: osascript sul processo giusto", "unix id is 456" in script and "AXRaise" in script, script)
    AS.AXUIElementSetAttributeValue = metti
    chk("... e dice che e' davanti", r.get("ok") and "Ora e' davanti «Meteo - Roma — Google Chrome»" in r["testo"], r)
    STATO["finestre"].sort(key=lambda w: w["kCGWindowOwnerPID"] != 123)

    # Due programmi con lo stesso nome (due Chrome, due copie della stessa app): davanti ci va proprio quella finestra.
    DUE = [El(AXRole="AXWindow", AXTitle=t, AXPosition=("punto", 50, 50), AXSize=("misura", 1200, 700)) for t in ("Altra", "Meteo - Roma")]
    fatti, prima_app = [], AS.AXUIElementCreateApplication

    def alza(el, azione):
        fatti.append((el.a.get("AXTitle"), azione)); STATO["finestre"].sort(key=lambda w: w["kCGWindowOwnerPID"] != 456); return 0
    AS.AXUIElementCreateApplication = lambda pid: El(AXTitle="Google Chrome", AXWindows=DUE) if pid == 456 else APP
    AS.AXUIElementPerformAction = alza
    COMANDI.clear()
    r = pc_schermo.esegui("schermo_finestre", {"porta_davanti": "chrome"})
    chk("con l'accessibilita': alza la finestra col titolo giusto, senza passare dal nome del programma",
        "Ora e' davanti «Meteo" in r.get("testo", "") and fatti == [("Meteo - Roma", "AXRaise")] and not COMANDI, (r, fatti, COMANDI))
    AS.AXUIElementCreateApplication = prima_app
    del AS.AXUIElementPerformAction
    STATO["finestre"].sort(key=lambda w: w["kCGWindowOwnerPID"] != 123)

    # ------------------------------------------------------------ pulsanti veri (accessibilita')
    r = pc_schermo.esegui("schermo_elementi", {})
    t = r.get("testo", "")
    chk("pc_elementi sul Mac", r.get("ok") and "Finestra «Chat — WhatsApp»" in t, r)
    chk("campo di ricerca col cursore", "campo di testo: Cerca o avvia una nuova chat [cursore qui]" in t, t)
    chk("pulsanti per titolo e per descrizione", "pulsante: Invia" in t and "pulsante: Nuova chat" in t, t)
    chk("riga di un elenco col suo testo", "voce di elenco: Babbo ci vediamo domani" in t, t)
    chk("password: segnata e mai letta", "[password]" in t and "segreta" not in t, t)
    chk("quello scorso via non c'e'", "scorso via" not in t, t)
    numero = next(l.split(".")[0] for l in t.splitlines() if "pulsante: Invia" in l)
    EVENTI.clear()
    r = pc_schermo.esegui("schermo_clicca_elemento", {"numero": int(numero), "nome": "Invia"})
    giu = [e for e in EVENTI if e.get("tipo") == "kCGEventLeftMouseDown"]
    chk("pc_clicca_elemento clicca al centro del pulsante", r.get("ok") and giu and giu[-1]["punto"] == (940.0, 752.0), (r, giu))

    # ------------------------------------------------------------ i file nel Finder: prima di aprirli Jack guarda quali sono davvero
    from app import pc_guardia as G
    icona = lambda nome, dove, **k: El(AXRole="AXImage", AXFilename=nome, AXURL=f"file://{dove}", **k)
    fattura, elenco = icona("Fattura", "/Users/io/Downloads/Fattura.app/"), icona("elenco.txt", "/Users/io/Downloads/elenco%20nuovo.txt")
    safari = icona("Safari", "/Applications/Safari.app/")
    barra = El(AXRole="AXOutline", AXDescription="sidebar", AXSelectedRows=[El(AXRole="AXRow", AXChildren=[El(AXRole="AXCell", AXChildren=[El(AXRole="AXStaticText", AXValue="Download")])])])
    vista = El(AXRole="AXList", AXDescription="icon view", AXChildren=[El(AXRole="AXList", AXChildren=[fattura, elenco, safari])], AXSelectedChildren=[fattura, elenco, safari])
    cartella = El(AXRole="AXWindow", AXTitle="Download", AXChildren=[El(AXRole="AXSplitGroup", AXChildren=[El(AXRole="AXScrollArea", AXChildren=[barra]), El(AXRole="AXScrollArea", AXChildren=[vista])])])
    prima, SISTEMA.a["AXFocusedApplication"] = APP, El(AXTitle="Finder", AXFocusedWindow=cartella, AXFocusedUIElement=vista)
    prima_app, AS.AXUIElementCreateApplication = AS.AXUIElementCreateApplication, lambda pid: SISTEMA.a["AXFocusedApplication"]
    chk("a icone: i nomi veri dei file scelti, e un'app gia' installata non conta", mac.scelti_nel_finder() == ["Fattura.app", "elenco nuovo.txt", "Safari"], mac.scelti_nel_finder())
    righe = [El(AXRole="AXRow", AXSelected=True, AXChildren=[El(AXRole="AXCell", AXChildren=[El(AXRole="AXTextField", AXValue="conti.command")])]), El(AXRole="AXRow", AXChildren=[El(AXRole="AXTextField", AXValue="foto.jpg")])]
    vista.a = {"AXRole": "AXOutline", "AXChildren": righe}
    chk("a elenco: la riga scelta, anche quando lo dice solo lei", mac.scelti_nel_finder() == ["conti.command"], mac.scelti_nel_finder())
    AS.AXUIElementCopyElementAtPosition = lambda _s, x, y, _n: (0, fattura if x < 100 else elenco)
    chk("sotto il mouse: «Fattura» e' Fattura.app", mac.puntato(50, 50)[0]["n"] == "Fattura.app" and mac.puntato(500, 50)[0]["n"] == "elenco nuovo.txt", mac.puntato(50, 50))

    def ferma(f, *a, **k):
        try:
            return f(*a, **k) or ""
        except G.Permesso as e:
            return f"{e.cosa} {e.dove}"
    vera, G.finestra = G.finestra, lambda q: ("Finder", "", "Download")
    G._ULTIMO.clear()
    chk("doppio clic sul nome che si legge: chiede, e dice quale app e'", ferma(G.premi, 1, {"t": "", "n": "Fattura", "x": 50, "y": 50}, {}, True) == "programma Fattura.app"
        and ferma(G.premi, 1, {"t": "", "n": "elenco", "x": 500, "y": 50}, {}, True) == "", ferma(G.premi, 1, {"t": "", "n": "Fattura", "x": 50, "y": 50}, {}, True))
    G._ULTIMO.clear()
    chk("cmd+a e cmd+freccia giu': se fra i file scelti c'e' un programma chiede", ferma(G.tasti, 1, ["command", "a"], {}) == "" and ferma(G.tasti, 1, ["command", "down"], {}) == "programma conti.command")
    vista.a = {"AXRole": "AXList"}
    chk("e se non si leggono chiede lo stesso", ferma(G.tasti, 1, ["command", "down"], {}).startswith("programma i file scelti"), ferma(G.tasti, 1, ["command", "down"], {}))
    G._ULTIMO.clear()
    chk("senza aver scelto niente non chiede", ferma(G.tasti, 1, ["command", "down"], {}) == "")
    G.finestra, AS.AXUIElementCreateApplication, SISTEMA.a["AXFocusedApplication"] = vera, prima_app, prima
    del AS.AXUIElementCopyElementAtPosition
    G._ULTIMO.clear()

    vere, STATO["finestre"] = STATO["finestre"], [{"kCGWindowLayer": 0, "kCGWindowOwnerName": "ターミナル", "kCGWindowName": "zsh", "kCGWindowNumber": 9, "kCGWindowOwnerPID": 901,
                                                   "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 800, "Height": 600}},
                                                  {"kCGWindowLayer": 0, "kCGWindowOwnerName": "访达", "kCGWindowName": "x", "kCGWindowNumber": 10, "kCGWindowOwnerPID": 902,
                                                   "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 800, "Height": 600}}]
    vero_nome, mac.nome_vero = mac.nome_vero, {902: "Finder"}.get
    chk("il Terminale e il Finder si riconoscono anche in un'altra lingua", G.gesti_delicati.e_un_terminale(G.finestra(9)[0]) and G.finestra(10)[0] == "Finder", (G.finestra(9), G.finestra(10)))
    mac.nome_vero, STATO["finestre"] = vero_nome, vere
    chk("il nome vero di un'app: senza un Mac non si sa, e resta quello che si vede", sys.platform == "darwin" or mac.nome_vero(123) == "")

    # A colonne ogni file e' un gruppo dentro un elenco, e sotto il mouse c'e' solo la scritta: il file vero lo dice il gruppo.
    colonna = El(AXRole="AXList")
    gruppo = El(AXRole="AXGroup", AXParent=colonna, AXChildren=[icona("Fattura", "/Users/io/Downloads/Fattura.app/")])
    scritta = El(AXRole="AXTextField", AXValue="Fattura", AXParent=gruppo)
    AS.AXUIElementCopyElementAtPosition, prima_app = lambda _s, x, y, _n: (0, scritta), AS.AXUIElementCreateApplication
    AS.AXUIElementCreateApplication = lambda pid: El(AXTitle="Finder")
    vera, G.finestra = G.finestra, lambda q: ("Finder", "", "Download")
    G._ULTIMO.clear(); G._CLIC[:] = [0, 0, 0.0]
    chk("a colonne: «Fattura» e' Fattura.app", ferma(G.premi, 1, {"t": "", "n": "Fattura", "x": 50, "y": 50}, {}, True) == "programma Fattura.app", mac.puntato(50, 50))
    G.finestra, AS.AXUIElementCreateApplication = vera, prima_app
    del AS.AXUIElementCopyElementAtPosition
    G._ULTIMO.clear()

    # ------------------------------------------------------------ aprire
    COMANDI.clear()
    r = pc_schermo.esegui("schermo_apri", {"cosa": "Safari"})
    chk("pc_apri un'app: open -a", r.get("ok") and ["open", "-a", "Safari"] in [a for a, _ in COMANDI], (r, COMANDI))
    COMANDI.clear()
    r = pc_schermo.esegui("schermo_apri", {"cosa": "calcolatrice"})
    chk("pc_apri col nome italiano: Calcolatrice -> Calculator",
        r.get("ok") and ["open", "-a", "Calculator"] in [a for a, _ in COMANDI] and "Calculator" in r["testo"], (r, COMANDI))
    COMANDI.clear()
    r = pc_schermo.esegui("schermo_apri", {"cosa": "repubblica.it"})
    chk("pc_apri un sito: open https://...", r.get("ok") and ["open", "https://repubblica.it"] in [a for a, _ in COMANDI], COMANDI)
    r = pc_schermo.esegui("schermo_apri", {"cosa": "ProgrammaCheNonCe"})
    chk("app che non c'e': errore chiaro", not r.get("ok") and "Non trovo l'app" in r.get("errore", ""), r)
    COMANDI.clear()
    r = pc_schermo.esegui("schermo_apri", {"cosa": "whatsapp"})
    chk("pc_apri «whatsapp» gia' aperto: lo usa (dove_app sul Mac)", r.get("ok") and "gia' aperto" in r.get("testo", ""), r)
    chk("i servizi riconoscono Chrome del Mac", dove_app._browser_di({"exe": "google chrome", "titolo": "x"}) == "chrome")
    chk("un .command chiede il permesso", pc_schermo.delicato({"cosa": "installa.command"}))

    # ------------------------------------------------------------ chiudere (sul Mac di prova «chiudi TextEdit» diceva «non era aperto»)
    from app import pc_chiudi
    finte = STATO["finestre"]
    STATO["finestre"] = [{"kCGWindowLayer": 0, "kCGWindowOwnerName": app, "kCGWindowName": titolo, "kCGWindowNumber": n, "kCGWindowOwnerPID": n,
                          "kCGWindowBounds": {"X": 0, "Y": 0, "Width": 800, "Height": 600}}
                         for n, (app, titolo) in enumerate((("TextEdit", "Senza titolo"), ("Preview", "foto.png"), ("Mail", "Paint di casa")), 31)]
    for detto, numero in (("TextEdit", 31), ("blocco note", 31), ("anteprima", 32)):
        come, quali = pc_chiudi.trova(detto)
        chk(f"chiudi «{detto}»: la trova dal nome del programma", come == "ok" and [q["hwnd"] for q in quali] == [numero], (come, quali))
    chk("un programma che non c'e' resta «non aperto»", pc_chiudi.trova("spotify")[0] == "niente", pc_chiudi.trova("spotify"))
    andata = {"tipo": "finestra", "hwnd": 77, "id": "", "nome": "Senza titolo 2", "dove": ""}
    chk("una finestra sparita con la domanda di prima e' chiusa", pc_chiudi._chiudi_uno(andata, True, 1.0) is None)
    tastiera, pc_chiudi._con_la_tastiera = pc_chiudi._con_la_tastiera, lambda _b: False
    resta = pc_chiudi._chiudi_uno({**andata, "hwnd": 31, "nome": "Senza titolo"}, True, 1.0)
    chk("una che c'e' ancora e non viene davanti resta «aperta»", bool(resta) and "davanti" in resta["perche"], resta)
    pc_chiudi._con_la_tastiera = tastiera
    # ridotte nel Dock e programmi nascosti: aperte, ma l'elenco di quelle in vista non le ha («chiudi Word» rispondeva «non era aperto»)
    def fuori_vista(n, pid, app, titolo, w=900, h=700):
        return {"kCGWindowLayer": 0, "kCGWindowOwnerName": app, "kCGWindowName": titolo, "kCGWindowNumber": n, "kCGWindowOwnerPID": pid, "kCGWindowBounds": {"X": 40, "Y": 50, "Width": w, "Height": h}}
    STATO["non in vista"] = [fuori_vista(61, 501, "Microsoft Word", "Relazione.docx"), fuori_vista(62, 501, "Microsoft Word", "", 500, 300), fuori_vista(63, 502, "loginwindow", "Login"),
                             fuori_vista(64, 503, "Slack", "Generale")]
    rosso = El(nome="rosso di Relazione")
    AS.AXUIElementPerformAction = lambda el, cosa: PREMUTI.append((el.a.get("nome"), cosa)) or 0
    APP_DI.update({501: El(AXWindows=[_el("AXWindow", 40, 50, 900, 700, AXTitle="Relazione.docx", AXMinimized=True, AXCloseButton=rosso),
                                      _el("AXWindow", 0, 0, 800, 600, AXTitle="Altro.docx", AXMinimized=False, AXCloseButton=El(nome="un altro"))]),
                   502: El(), 503: El(AXHidden=True, AXWindows=[_el("AXWindow", 40, 50, 900, 700, AXTitle="Generale")])})
    chk("le finestre ridotte non sono fra quelle in vista", {61, 62, 63, 64}.isdisjoint(f["numero"] for f in mac.finestre()), mac.finestre())
    ridotte = [(f["numero"], f["titolo"]) for f in mac.finestre(ridotte=True) if f.get("ridotta")]
    chk("chieste, arrivano: quella nel Dock e quella del programma nascosto, non i riquadri che non si vedono mai", ridotte == [(61, "Relazione.docx"), (64, "Generale")], ridotte)
    come, quali = pc_chiudi.trova("word")
    chk("«chiudi Word» lo trova anche nel Dock", come == "ok" and [q["hwnd"] for q in quali] == [61], (come, quali))
    chk("il pulsante rosso e' il suo, anche nel Dock", mac.chiudi(61) and PREMUTI[-1] == ("rosso di Relazione", "AXPress"), PREMUTI)
    chk("ridotta non vuol dire chiusa", pc_chiudi._c_e_ancora(quali[0]) is True)
    nomi = pc_schermo.finestre({})
    chk("nell'elenco c'e' scritto che e' ridotta", "Relazione.docx" in nomi and "(ridotta a icona)" in nomi, nomi)
    STATO["non in vista"] = []
    del AS.AXUIElementPerformAction
    chk("sparita anche da li' e' chiusa", pc_chiudi._c_e_ancora(quali[0]) is False)
    vere, mac.finestre = mac.finestre, lambda ridotte=False: (_ for _ in ()).throw(mac.ErroreMac("non leggo"))
    chk("se le finestre non si leggono non si dice «chiusa»", pc_chiudi._c_e_ancora(andata) is True)
    mac.finestre = vere
    STATO["finestre"] = finte
    chiede = {"finestra": "Senza titolo", "elementi": [{"n": n, "t": t, "x": x, "y": 9, "p": False, "v": "", "c": False} for n, t, x in (
        ("Vuoi conservare questo nuovo documento «Senza titolo»?", "Text", 1), ("Elimina", "Button", 10), ("Annulla", "Button", 20), ("Salva…", "Button", 30))]}
    vera, clic = (elementi._interroga, dove_app.clicca), []
    elementi._interroga, dove_app.clicca = lambda *_a, **_k: chiede, lambda x, y: clic.append(x)
    chk("la domanda del Mac si legge", pc_chiudi._domanda(31) == (chiede["elementi"][0]["n"], ["Elimina", "Annulla", "Salva…"]), pc_chiudi._domanda(31))
    chk("«senza salvare»: preme «Elimina»", pc_chiudi._premi_risposta(31) and clic == [10], clic)
    for lingua, (via, annulla, salva) in {"tedesco": ("Nicht sichern", "Abbrechen", "Sichern …"), "olandese": ("Verwijder", "Annuleer", "Bewaar…"), "giapponese": ("削除", "キャンセル", "保存…"), "cinese": ("不存储", "取消", "存储…")}.items():
        clic.clear()
        tre = [{**e, "n": n} for e, n in zip(chiede["elementi"][1:], (via, annulla, salva))]
        elementi._interroga = lambda *_a, _tre=tre, **_k: {**chiede, "elementi": chiede["elementi"][:1] + _tre}
        chk(f"la domanda di un Mac in {lingua}: la legge e risponde", pc_chiudi._domanda(31)[1] == [via, annulla, salva] and pc_chiudi._premi_risposta(31) and clic == [10], (pc_chiudi._domanda(31), clic))
    elementi._interroga = lambda *_a, **_k: chiede
    chiede["elementi"] = chiede["elementi"][1:2]
    chk("un «Elimina» da solo non si preme", not pc_chiudi._premi_risposta(31) and clic == [10], clic)
    elementi._interroga, dove_app.clicca = vera
    fermo, mac._comando = mac._comando, lambda *_a, **_k: (1, "", "Command 'open' timed out after 20 seconds")
    r = pc_schermo.esegui("schermo_apri", {"cosa": "repubblica.it"})
    chk("il Mac chiede una conferma: Jack lo dice, senza scritte in inglese", not r.get("ok") and "conferma" in r.get("errore", "") and "timed" not in r["errore"], r)
    mac._comando = fermo

    # ------------------------------------------------------------ schermo (Retina) e permessi
    from PIL import Image
    vero_cattura = pc_schermo._cattura
    pc_schermo._cattura = lambda *_: (Image.new("RGB", (2880, 1800)), (0, 0, 1440, 900))
    r = pc_schermo.esegui("schermo_guarda", {})
    chk("Retina: Jack vede 1280 di larghezza (come le sue coordinate)", r.get("ok") and r.get("larghezza") == 1280
        and r.get("altezza") == 800, {k: v for k, v in r.items() if k != "immagine"})
    pc_schermo._cattura = vero_cattura
    STATO["schermo_ok"] = False
    r = pc_schermo.esegui("schermo_guarda", {})
    chk("senza «Registrazione schermo»: lo dice", not r.get("ok") and "Registrazione schermo" in r.get("errore", ""), r)
    STATO["schermo_ok"] = True

    STATO["fidato"] = False
    mac._fidato.update(si=False, chiesto=False)
    r = pc_schermo.esegui("schermo_clicca", {"x": 10, "y": 10})
    chk("senza «Accessibilita'»: niente AttributeError, dice quale permesso dare",
        not r.get("ok") and "Accessibilita'" in r.get("errore", "") and "Privacy e sicurezza" in r.get("errore", ""), r)
    r = pc_schermo.esegui("schermo_elementi", {})
    chk("... anche per pc_elementi", not r.get("ok") and "Accessibilita'" in r.get("errore", ""), r)
    STATO["fidato"] = True

    chk("lo stato dice che lo schermo si usa anche sul Mac",
        pc_schermo.esegui("schermo_stato", {}).get("disponibile") is pc_schermo.disponibile())
finally:
    time.sleep = _dormi
    mac.SU_MAC = sys.platform == "darwin"
    shutil.rmtree(DATI, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
