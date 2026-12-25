"""Un Linux finto per le prove: i programmi, le loro finestre e i pulsanti che dicono a chi li legge (AT-SPI) sono oggetti di Python. Chi lo importa ha app/linux.py che crede di
essere su un Linux con X11. Niente mouse, tastiera, schermo o programmi veri. Non e' una prova: la usano test_*_linux.py."""
import os
import pathlib
import sys
import tempfile
import time
import zlib

DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_linux_"))
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1",
                  HOME=str(DATI), USERPROFILE=str(DATI), XDG_DATA_HOME=str(DATI / "suoi"), XDG_DATA_DIRS=str(DATI / "tutti"), LANG="it_IT.UTF-8", LANGUAGE="it", LC_ALL="", LC_TIME="",
                  XDG_CURRENT_DESKTOP="XFCE", XDG_SESSION_TYPE="x11", DISPLAY=":0")
os.environ.pop("WAYLAND_DISPLAY", None)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

ATTIVA, SPUNTATO, SI_SCRIVE, ACCESO, CURSORE, PIU_RIGHE, SCELTO, SENSIBILE, SI_VEDE, VISIBILE, PRENDE, MODALE = 1, 4, 7, 8, 12, 17, 23, 24, 25, 30, 11, 16
NIENTE = (":0", "/org/a11y/atspi/null")
ALBERO: dict = {}       # il nome di un oggetto -> l'oggetto
EVENTI: list = []       # tasti e mouse mossi da Jack
FATTI: list = []        # (oggetto, che cosa, con che cosa) chiesti al programma da dentro
APERTE: list = []       # le finestre del sistema, dalla piu' davanti (vedi finestra())
MUTI: set = set()       # i programmi (":1.9") che non rispondono piu' a nessuno
STATO = {"mouse": (500, 400), "a_chi": None, "fermo_da": 1e5}


class Ogg:
    """Un oggetto dell'accessibilita'. «zona» (x, y, larga, alta) sullo schermo; «su»: {nome dell'azione: funzione}; «valore»: [da, a, adesso]; «scritto»: chi riceve un testo
    messo da dentro (di suo lo prende e basta); «chiesto»: chi sa che gli stanno chiedendo il nome; «cursore»: chi sa che il cursore si e' spostato; «cambiato»: chi riceve il valore nuovo; «etichetta»: la scritta che gli
    da' il nome."""

    def __init__(self, ruolo, nome="", zona=(0, 0, 0, 0), figli=(), stati=(), testo=None, su=None, valore=None, scritto=None, cursore=None, cambiato=None, **altro):
        self.chi, self.ruolo, self.nome, self.zona, self.testo = (":1.9", f"/o/{len(ALBERO) + 1}"), ruolo, nome, zona, testo
        self.stati = ({ACCESO, SENSIBILE, SI_VEDE, VISIBILE} | {s for s in stati if s > 0}) - {-s for s in stati if s < 0}
        self.su, self.valore, self.scritto, self.cursore, self.cambiato, self.altro, self.padre = su or {}, valore, scritto, cursore, cambiato, altro, None
        self.figli: list = []
        self.metti(*figli)
        ALBERO[self.chi[1]] = self

    def metti(self, *figli):
        for f in figli:
            f.padre = self
            f.di(self.chi[0])
            self.figli.append(f)
        return self

    def di(self, chi):
        """Di quale programma e', lui e quello che ha dentro."""
        self.chi = (chi, self.chi[1])
        for f in self.figli:
            f.di(chi)

    def via(self):
        self.padre.figli.remove(self)

    def tutti(self):
        yield self
        for f in self.figli:
            yield from f.tutti()

    def __repr__(self):
        return f"<{self.ruolo} {self.nome}>"


def _proprieta(o, quale):
    if quale == "Name" and "chiesto" in o.altro:
        o.altro["chiesto"](o)
    if quale == "NSelectedChildren":
        return ("i", sum(SCELTO in f.stati for f in o.figli)) if _sceglie(o) else None
    da_a = o.valore or (None, None, None)
    return {"Name": ("s", o.nome), "ChildCount": ("i", len(o.figli)), "Description": ("s", o.altro.get("nota", "")), "ToolkitName": ("s", o.altro.get("fatto_con", "gtk")),
            "Version": ("s", o.altro.get("versione", "3.24")), "Parent": ("(so)", o.padre.chi if o.padre else NIENTE),
            "CharacterCount": ("i", len(o.testo)) if o.testo is not None else None, "MinimumValue": ("d", da_a[0]) if o.valore else None,
            "MaximumValue": ("d", da_a[1]) if o.valore else None, "CurrentValue": ("d", da_a[2]) if o.valore else None}.get(quale)


def _sceglie(o) -> str:
    """Come si scelgono le voci di un elenco: «una» alla volta; «tante» (quella nuova si aggiunge); «sempre»: tante, e non si lascia svuotare."""
    return o.altro.get("sceglie", "una" if o.ruolo in (11, 31, 55, 65, 66) else "")


def _azione(o, quale):
    nomi = list(o.su)
    if not 0 <= quale < len(nomi):
        return (False,)
    FATTI.append((o, nomi[quale], None))
    esito = o.su[nomi[quale]]()
    return None if esito == "muto" else (True,)


def _chiesto(o, interfaccia, cosa, arg):
    if cosa == "Get":
        v = _proprieta(o, arg[1])
        return (v,) if v else None
    if cosa == "Set":
        FATTI.append((o, arg[1], arg[2][1]))
        if not o.valore:
            return None
        o.valore[2] = min(max(arg[2][1], o.valore[0]), o.valore[1])
        if o.cambiato:
            o.cambiato(o.valore[2])
        return ()
    if cosa == "GetRole":
        return (o.ruolo,)
    if cosa == "GetState":
        n = sum(1 << s for s in o.stati)
        return ([n & 0xFFFFFFFF, n >> 32],)
    if cosa == "GetChildren":
        return ([f.chi for f in o.figli],)
    if cosa == "GetChildAtIndex":
        return (o.figli[arg[0]].chi,) if arg[0] < len(o.figli) else None
    if cosa == "GetIndexInParent":
        return (o.padre.figli.index(o),) if o.padre else (-1,)
    if cosa == "GetExtents":
        return (o.zona,)
    if cosa == "GetText":
        return (o.testo[arg[0]:arg[1]],) if o.testo is not None else None
    if cosa == "SetTextContents":
        FATTI.append((o, "testo", arg[0]))
        if o.testo is None or SI_SCRIVE not in o.stati:
            return (False,)
        if o.scritto:
            o.scritto(arg[0])
        else:
            o.testo = arg[0]
        return (True,)
    if cosa == "SetCaretOffset":
        if o.testo is None:
            return None
        if o.cursore:
            o.cursore(arg[0])
        return (True,)
    if cosa == "GrabFocus":
        FATTI.append((o, "cursore", None))
        il_cursore_a(o)
        return (True,)
    if cosa == "SelectChild":
        if not 0 <= arg[0] < len(o.figli):
            return (False,)
        FATTI.append((o, "scelto", arg[0]))
        for i, f in enumerate(o.figli):
            if i == arg[0]:
                f.stati.add(SCELTO)
            elif _sceglie(o) not in ("tante", "sempre"):
                f.stati.discard(SCELTO)
        if "scelto" in o.altro:
            o.altro["scelto"](o.figli[arg[0]])
        return (True,)
    if cosa == "ClearSelection":
        for f in o.figli if _sceglie(o) != "sempre" else ():
            f.stati.discard(SCELTO)
        return (_sceglie(o) != "sempre",)
    if cosa == "IsChildSelected":
        return (SCELTO in o.figli[arg[0]].stati,)
    if cosa == "GetApplication":
        while o.ruolo != 75 and o.padre:
            o = o.padre
        return (o.chi,)
    if cosa == "GetSelectedChild":
        scelti = [f.chi for f in o.figli if SCELTO in f.stati]
        return (scelti[arg[0]] if arg[0] < len(scelti) else NIENTE,)
    if cosa == "GetRelationSet":
        return ([(2, [o.altro["etichetta"].chi])] if o.altro.get("etichetta") else [],)
    if cosa == "GetAttributes":
        return (o.altro.get("attributi", {}),)
    if cosa == "GetInterfaces":
        return (["org.a11y.atspi.Accessible"] + ["org.a11y.atspi.Value"] * bool(o.valore) + ["org.a11y.atspi.Selection"] * bool(_sceglie(o)),)
    if cosa == "GetActions":
        return ([(n, "", "") for n in o.su],)
    if cosa == "DoAction":
        return _azione(o, arg[0])
    return None


def il_cursore_a(o):
    for x in ALBERO.values():
        x.stati.discard(CURSORE)
    o.stati.add(CURSORE)


def risponde(domande, _secondi=1.5, una_volta=False):
    fuori = []
    for programma, oggetto, interfaccia, cosa, _firma, arg in domande:
        o = ALBERO.get(oggetto)
        if programma in MUTI:
            fuori.append(None)
        elif interfaccia.endswith("DBus") and cosa == "GetConnectionUnixProcessID":
            fuori.append((int(arg[0].split(".")[1]) if arg[0] != ":1.9" else 77,))
        else:
            fuori.append(_chiesto(o, interfaccia, cosa, arg) if o is not None else None)
    return fuori


# ------------------------------------------------------------------ il mouse e i tasti

def _sotto(x, y):
    """L'oggetto piu' interno di quel punto, nella finestra davanti."""
    chi = APERTE[0].get("sua") if APERTE else None
    while chi is not None:
        dentro = [f for f in chi.figli if SI_VEDE in f.stati and f.zona[0] <= x < f.zona[0] + f.zona[2] and f.zona[1] <= y < f.zona[1] + f.zona[3]]
        if not dentro:
            return chi
        chi = dentro[-1]
    return None


def _muovi(x, y):
    STATO["mouse"] = (x, y)
    EVENTI.append(("muovi", x, y))


def _tasto_mouse(quale, giu):
    EVENTI.append(("mouse", quale, giu, STATO["mouse"]))
    if quale == 1 and not giu and (o := _sotto(*STATO["mouse"])) is not None:
        while o is not None and "cliccato" not in o.altro:
            o = o.padre
        if o is not None:
            o.altro["cliccato"](*STATO["mouse"])


def _premi(tasti):
    EVENTI.append(("tasti", *tasti))
    if STATO["a_chi"]:
        STATO["a_chi"](tasti)
    return list(tasti)


def _foto(x, y, w, h):
    """Lo schermo finto: ogni oggetto e' un riquadro, e il suo grigio cambia con quello che c'e' scritto. Quello vero di chi lancia le prove non c'entra."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (max(1, w), max(1, h)), "#dddddd")
    d = ImageDraw.Draw(img)
    for f in reversed(APERTE):   # quella davanti per ultima: sopra alle altre
        for o in f["sua"].tutti() if f.get("sua") else ():
            a, b, c, e = o.zona
            if c > 0 and e > 0 and SI_VEDE in o.stati:
                detto = f"{o.nome} {o.testo} {o.valore} {sorted(o.stati - {CURSORE})}"
                d.rectangle((a - x, b - y, a + c - x, b + e - y), fill=(30 + zlib.crc32(detto.encode()) % 190,) * 3, outline="black")
    return img


from app import foto, linux, linux_voci as V, linux_x11, mano, posto, strato  # noqa: E402

foto.prendi = _foto
strato.SU_LINUX = True
mano.WINDOWS = posto.WINDOWS = False
CHIEDI_VERO = V._chiedi
V._chiedi, V._collega = risponde, lambda: None
V._V.update(c=None, pid={}, finestre={})
linux_x11.finestre = lambda ridotte=False: [f for f in APERTE if ridotte or not (f["ridotta"] or f.get("altrove"))]
linux_x11.posizione, linux_x11.fermo_da, linux_x11.mouse_premuto = lambda: STATO["mouse"], lambda: STATO["fermo_da"], lambda: False
linux_x11.metti_davanti = lambda numero: APERTE.sort(key=lambda f: f["numero"] != numero) or True
linux_x11.schermi, linux_x11.riquadri = lambda: [(0, 0, 1920, 1080)], lambda: []
linux_x11.muovi, linux_x11.tasto_mouse, linux_x11.premi = _muovi, _tasto_mouse, _premi
linux_x11.batti = lambda testo, _ogni=0.0: EVENTI.append(("batti", testo))
linux.Mano.PAUSE = 0
_radice = Ogg(14, "")
ALBERO["/org/a11y/atspi/accessible/root"] = _radice
_dormi = time.sleep
time.sleep = lambda s: _dormi(min(s, 0.004))


def programma(nome, *finestre, processo=0, **k):
    """Un programma aperto, con le sue finestre. «processo»: il suo numero (di solito 77)."""
    p = Ogg(75, nome, figli=finestre, **k)
    _radice.metti(p)
    if processo:
        p.di(f":1.{processo}")
    return p


def finestra(numero, sua, titolo=None, app="Sportello", processo=77, **altro):
    """Quella che il sistema sa di una finestra: «sua» e' l'oggetto dell'accessibilita'."""
    x, y, w, h = sua.zona
    return {"numero": numero, "app": app, "titolo": sua.nome if titolo is None else titolo, "pid": processo, "classe": app.lower(), "x": x, "y": y, "w": w, "h": h, "dentro": (x, y, w, h),
            "ombra": [0, 0, 0, 0], "sua": sua, "di": 0, "blocca": False, "ridotta": False, **altro}


esiti: list = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"), flush=True)


def fine():
    print(f"\n{sum(esiti)} su {len(esiti)}")
    sys.exit(0 if all(esiti) else 1)
