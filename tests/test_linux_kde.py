"""Jack su un Linux con lo schermo nuovo (Wayland) e KDE Plasma: il pezzo dentro KWin, il permesso di KDE per mouse e tastiera, le foto, gli appunti (app/linux_kde.py) e il
filo con lo schermo (app/onde_wayland.py). Qui KDE e' finto e risponde come quello vero, guardato dal vero sui PC finti di GitHub (scripts/pc_finti/kde_wayland.sh).
    python tests/test_linux_kde.py
"""
import json, os, pathlib, re, struct, sys, tempfile, threading, time, types

DATI = pathlib.Path(tempfile.mkdtemp(prefix="jack_kde_"))
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_PC_DATI=str(DATI), JACK_SENZA_CORNICE="1",
                  HOME=str(DATI), USERPROFILE=str(DATI), XDG_DATA_HOME=str(DATI / "suoi"), XDG_DATA_DIRS=str(DATI / "tutti"), XDG_CONFIG_HOME=str(DATI / "conf"), LANG="it_IT.UTF-8",
                  LANGUAGE="it", LC_ALL="", XDG_SESSION_TYPE="wayland", XDG_CURRENT_DESKTOP="KDE", XKB_DEFAULT_LAYOUT="")
os.environ.pop("XDG_RUNTIME_DIR", None)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image  # noqa: E402

from app import linux, linux_gnome, linux_kde as K, linux_tasti as T, linux_voci, linux_x11, onde_wayland as O  # noqa: E402
from app.mac import ErroreMac  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def errore(fai, *a, **k):
    try:
        fai(*a, **k)
    except ErroreMac as exc:
        return str(exc)
    return ""


# ------------------------------------------------------------------ chi comanda lo schermo, qui
ver(linux._schermo() is K, "KDE con Wayland: ci pensa linux_kde")
os.environ["XDG_CURRENT_DESKTOP"] = "ubuntu:GNOME"
ver(linux._schermo() is linux_gnome, "GNOME resta com'era")
os.environ["XDG_CURRENT_DESKTOP"] = "sway"
ver("X11" in errore(linux._schermo), "un'altra scrivania con Wayland: lo dice, e dice come si fa")
os.environ.update(XDG_CURRENT_DESKTOP="KDE", XDG_SESSION_TYPE="x11"); os.environ.pop("WAYLAND_DISPLAY", None)
ver(linux._schermo() is linux_x11, "KDE con X11 va come sempre")
os.environ["XDG_SESSION_TYPE"] = "wayland"
usate = set(re.findall(r'"(\w+)"', re.search(r"map\(_fa, \(\n(.*?)\)\)", (pathlib.Path(linux.__file__)).read_text(encoding="utf-8"), re.S)[1])) | {"area", "disponi", "stato_finestra",
                                                                                                                                                     "muovi", "tasto_mouse", "batti", "premi", "si_batte", "finestre", "pronta"}
ver(len(usate) >= 20 and not [n for n in usate if not callable(getattr(K, n, None))], "ha tutto quello che gli chiede il resto di Jack", [n for n in usate if not callable(getattr(K, n, None))])

# ------------------------------------------------------------------ un bus finto, con dentro KWin, il portale, Klipper e la tastiera
# La libreria che parla col bus c'e' solo nel programma per Linux: qui basta la forma dei suoi messaggi.
jeepney = types.ModuleType("jeepney")
jeepney.MessageType = types.SimpleNamespace(method_call=1, method_return=2, error=3, signal=4)
jeepney.HeaderFields = types.SimpleNamespace(path=1, interface=2, member=3, error_name=4, reply_serial=5, destination=6, sender=7)
jeepney.DBusAddress = lambda oggetto, bus_name, interface: (oggetto, bus_name, interface)
jeepney.new_method_call = lambda a, che, firma=None, dati=(): Messaggio(1, dati, path=a[0], destination=a[1], interface=a[2], member=che)
jeepney.new_method_return = lambda m, firma=None, dati=(): Messaggio(2, dati)
sys.modules["jeepney"] = jeepney
KWIN, fili = ":1.5", {}
stato = {"finestre": [], "schermi": [[0, 0, 1920, 1080], [1920, 0, 1280, 1024]], "mouse": [500, 400], "attesa": None, "caricati": [], "file": None, "appunti": "quelli dell'utente",
         "layout": 0, "foto": "si", "scheda": True, "grande": 1.0, "klipper": True, "kwin": True, "portale": "si", "sessione": None, "gettoni": [], "domande": 0, "registrato": None, "sordo": 0}
fatto, colpi, giu = [], [], set()


class Tempo:
    adesso = 1000.0
    sleep = staticmethod(lambda s: setattr(Tempo, "adesso", Tempo.adesso + s))
    monotonic = staticmethod(lambda: Tempo.adesso)
    time = staticmethod(lambda: Tempo.adesso)


K.time = Tempo


def kwin(d):
    """Quello che fa il pezzo di Jack dentro KWin."""
    fai = d["fai"]
    fatto.append(d)
    trova = lambda: next((f for f in stato["finestre"] if f["id"] == d["id"]), None)  # noqa: E731
    if fai == "finestre":
        return {"finestre": [dict(f) for f in stato["finestre"]]}
    if fai == "schermi":
        return {"schermi": stato["schermi"]}
    if fai == "mouse":
        return {"x": stato["mouse"][0], "y": stato["mouse"][1]}
    if not trova():
        return {"errore": "Error: non c'e' piu'"}
    if fai == "davanti":
        for f in stato["finestre"]:
            f["davanti"] = f["id"] == d["id"]
    if fai == "area":
        return {"z": [0, 0, 1920, 1036] if d["schermo"] != 2 else [1920, 0, 1280, 1024]}
    if fai == "stato":
        return {"ok": True, "grande": d["che"] == "schermo_intero", "icona": d["che"] == "icona"}
    return {"ok": True}


class Messaggio:
    def __init__(self, tipo, corpo=(), **campi):
        self.header = types.SimpleNamespace(message_type=tipo, fields={getattr(jeepney.HeaderFields, k): v for k, v in campi.items()}, serial=1)
        self.body = corpo


class Filo:
    """Una connessione al bus: capisce le domande vere (jeepney) e risponde come KDE."""

    def __init__(self, fd=False):
        self.coda, self.fd, self.unique_name = [], fd, f":1.{len(fili) + 70}"
        fili[self.unique_name] = self

    def close(self):
        pass

    def receive(self, timeout=None):
        if self.coda:
            return self.coda.pop(0)
        Tempo.adesso += timeout or 0
        raise TimeoutError

    def send(self, m):   # la risposta di Jack al suo pezzo, che aspettava
        assert self is stato["filo"]
        if stato["sordo"]:
            stato["sordo"] -= 1
            return
        self.coda.append(self._avanti(json.dumps(kwin(json.loads(m.body[0])))))

    def _avanti(self, risposta, da=KWIN, chiave=None):
        from jeepney import MessageType
        return Messaggio(MessageType.method_call, (chiave or stato["chiave"], risposta), member="Avanti", sender=da, path="/jack", interface="ai.jack.Scrivania")

    def send_and_get_reply(self, m, timeout=None):
        from jeepney import HeaderFields as C, MessageType
        f = m.header.fields
        dove, che, corpo = f[C.destination], f[C.member], m.body
        si = lambda *v: Messaggio(MessageType.method_return, v)  # noqa: E731
        no = lambda n, t="": Messaggio(MessageType.error, (t,), error_name=n)  # noqa: E731
        if che == "GetNameOwner":
            return si(KWIN) if stato["kwin"] else no("org.freedesktop.DBus.Error.NameHasNoOwner")
        if che == "AddMatch":
            return si()
        if che == "loadScript":
            stato["file"], stato["codice"] = corpo[0], pathlib.Path(corpo[0]).read_text(encoding="utf-8")
            stato["caricati"].append(corpo[1])
            stato["chiave"] = re.search(r'"Avanti", "(\w+)"', stato["codice"])[1]
            stato["filo"] = fili[re.search(r'callDBus\("(:1\.\d+)"', stato["codice"])[1]]
            return si(0)
        if che == "unloadScript":
            c = corpo[0] in stato["caricati"]
            stato["caricati"] = [x for x in stato["caricati"] if x != corpo[0]]
            return si(c)
        if che == "start":
            suo = stato["filo"]
            assert suo is not self, "sul filo dove si aspetta una risposta le altre cose vanno perse"
            suo.coda.append(self._avanti('{"finestre": "false"}', da=":1.99"))       # un altro programma che si finge KWin
            suo.coda.append(self._avanti('{"finestre": "false"}', chiave="un'altra"))   # e un pezzo che non e' il nostro
            suo.coda.append(self._avanti("{}"))
            return si()
        if che == "Register":
            stato["registrato"] = corpo[0]
            return si() if stato.get("nuovo", True) else no("org.freedesktop.DBus.Error.UnknownInterface")
        if che in ("CreateSession", "SelectDevices", "Start"):
            return self._portale(che, corpo, si, no)
        if che == "Close":
            stato["sessione"] = None
            return si()
        if che.startswith("Notify"):
            if corpo[0] != stato["sessione"]:
                return no("org.freedesktop.DBus.Error.AccessDenied", "Invalid session")
            if che == "NotifyPointerMotion":
                stato["mouse"] = [stato["mouse"][0] + corpo[2], stato["mouse"][1] + corpo[3]]
            if che == "NotifyKeyboardKeycode":
                (giu.add if corpo[3] else giu.discard)(corpo[2])
                if len(colpi) == stato.get("rompi", -1):
                    stato["rompi"] = -1
                    raise TimeoutError
            colpi.append((che.replace("Notify", ""), *corpo[2:]))
            return si()
        if dove == "org.kde.klipper":
            if not stato["klipper"]:
                return no("org.freedesktop.DBus.Error.ServiceUnknown")
            if che == "setClipboardContents":
                stato["appunti"] = corpo[0]
                colpi.append(("appunti", corpo[0]))
                return si()
            return si(stato["appunti"])
        if che == "getLayout":
            return si(stato["layout"])
        if che == "CaptureArea":
            assert stato["scheda"], "senza la scheda grafica KWin 6.8 qui cade"
            stato["foto_chieste"] = stato.get("foto_chieste", 0) + 1
            if stato["foto"] != "si":
                return no("org.kde.KWin.ScreenShot2.Error.NoAuthorized")
            x, y, w, h, cose, manico = corpo
            if cose["native-resolution"] == ("b", True):
                w, h = round(w * stato["grande"]), round(h * stato["grande"])
            suo, dati = os.dup(manico), bytes((0x33, 0x66, 0xCC, 255)) * (w * h)

            def scrive():   # come KWin: prima risponde, poi manda la foto un pezzo alla volta
                with os.fdopen(suo, "wb", buffering=0) as f:
                    for i in range(0, len(dati), 1000):
                        f.write(dati[i:i + 1000])
            threading.Thread(target=scrive, daemon=True).start()
            return si({"type": ("s", "raw"), "format": ("u", 16), "width": ("u", w), "height": ("u", h), "stride": ("u", w * 4), "scale": ("d", 1.0)})
        raise AssertionError((dove, che))

    def _portale(self, che, corpo, si, no):
        from jeepney import MessageType
        if stato["portale"] == "manca":
            return no("org.freedesktop.DBus.Error.ServiceUnknown")
        cose, richiesta = corpo[-1], f"/richiesta/{che}/{len(self.coda)}/{time.time_ns()}"
        esito, dati = 0, {}
        if che == "CreateSession":
            stato["sessione"] = f"/sessione/{cose['session_handle_token'][1]}"
            dati = {"session_handle": ("s", stato["sessione"])}
        if che == "SelectDevices":
            stato["chiesto"], stato["ricorda"], stato["col_gettone"] = cose["types"][1], cose["persist_mode"][1], cose.get("restore_token", ("s", ""))[1]
        if che == "Start" and stato.get("subito"):   # il portale appena acceso: non trova lo schermo dove fare la domanda, e dice di no da solo
            stato["subito"] -= 1
            esito = 1
        elif che == "Start":
            if stato["col_gettone"] not in stato["gettoni"]:
                stato["domande"] += 1
                for f in stato["finestre"] if stato.get("ruba") else ():   # la finestra della domanda viene davanti, e quando va via non torna nessuno
                    f["davanti"] = False
                if stato["portale"] == "aspetta":
                    stato["in_sospeso"] = (self, richiesta)
                    return si(richiesta)
                if stato["portale"] == "no":
                    esito = 1
                    Tempo.adesso += 3   # il tempo di leggere la domanda
            stato["gettoni"] = [f"g{len(fatto)}{stato['domande']}"]
            dati = {} if esito else {"devices": ("u", stato["chiesto"]), "restore_token": ("s", stato["gettoni"][0])}
        self.coda.append(Messaggio(MessageType.signal, (0, {}), member="Response", path="/richiesta/di/un/altro"))
        self.coda.append(Messaggio(MessageType.signal, (esito, dati), member="Response", path=richiesta))
        return si(richiesta)


K._bus = lambda fd=False: Filo(fd)


def fin(quale, titolo, x=100, y=80, w=600, h=400, che="finestra", ombra=0, titolo_alto=0, **k):
    """«titolo_alto»: la barra col titolo che KWin mette sopra ai programmi che non se la disegnano."""
    return {"id": "{%08x-0000-4000-8000-000000000000}" % quale, "titolo": titolo, "classe": k.pop("classe", "org.kde.kwrite"), "istanza": "", "scheda": "", "pid": 7, "che": che, "z": [x, y, w, h],
            "intera": [x - ombra, y - ombra + titolo_alto, w + 2 * ombra, h + 2 * ombra - titolo_alto], "dentro": [x, y + titolo_alto, w, h - titolo_alto], "ridotta": False, "davanti": False, "di": "",
            "blocca": False, "sopra": k.pop("sopra", 0), **k}


# ------------------------------------------------------------------ il pezzo dentro KWin
ver(K.schermi() == [(0, 0, 1920, 1080), (1920, 0, 1280, 1024)], "gli schermi, quello principale per primo", K.schermi())
ver(stato["caricati"] == [f"jack-{os.getpid()}"] and not os.path.exists(stato["file"]), "il pezzo di Jack sta dentro KWin e nel computer non resta nessun file", stato["caricati"])
ver(not re.search(r"@\w+@", stato["codice"]) and stato["filo"].unique_name in fili, "senza buchi da riempire")
prima = stato["chiave"]
K.posizione(); K.posizione()
ver(stato["chiave"] == prima, "e' sempre quello: una domanda e' una domanda")
Tempo.adesso += 30
ver(K.posizione() == (500, 400) and stato["chiave"] != prima and len(stato["caricati"]) == 1, "se e' rimasto troppo senza lavoro se ne mette uno nuovo al posto suo", stato["caricati"])
stato["sordo"] = 1
ver(K.posizione() == (500, 400), "se KWin riparte si ricomincia da capo")
stato["finestre"] = [fin(1, "Uno")]
K.finestre(); stato["sordo"], quante = 1, len(fatto)
ver("non risponde" in errore(K.chiudi, 1) and not [f for f in fatto[quante:] if f["fai"] == "chiudi"], "un comando che non si sa se e' arrivato non si ripete", fatto[quante:])
stato["kwin"] = False; K._C.clear()
ver("non risponde" in errore(K.posizione) and not K.pronta(), "senza KWin lo dice")
stato["kwin"] = True
ver(K.pronta(), "quando torna, si riparte")

# ------------------------------------------------------------------ finestre
stato["finestre"] = [fin(3, "Dietro", sopra=1), fin(1, "Relazione", titolo_alto=28, davanti=True, sopra=5), fin(4, "Ridotta", ridotta=True, sopra=2), fin(2, "Con l'ombra", ombra=26, sopra=3),
                     fin(8, "", che="menu", x=500, y=200, w=220, h=90, sopra=9), fin(9, "sfondo", che="scrivania"), fin(10, "minuscola", w=20, h=20), fin(11, "Copiato", che="niente")]
fs = K.finestre()
ver([f["numero"] for f in fs] == [1, 2, 3] and [f["numero"] for f in K.finestre(ridotte=True)] == [1, 2, 3, 4], "prima quella davanti, poi le altre dalla piu' sopra; menu, sfondo e avvisi non sono finestre", fs)
ver(fs[0]["dentro"] == (100, 108, 600, 372) and fs[0]["ombra"] == [0, 0, 0, 0] and (fs[0]["y"], fs[0]["h"]) == (80, 400), "la barra del titolo la mette KDE: il programma sta sotto", fs[0])
ver(fs[1]["dentro"] == (74, 54, 652, 452) and fs[1]["ombra"] == [26, 26, 26, 26], "chi si disegna l'ombra da solo", fs[1])
ver(K.riquadri() == [(500, 200, 220, 90)], "i menu aperti", K.riquadri())
stato["finestre"].append(fin(6, "Salvare le modifiche?", di=stato["finestre"][1]["id"], blocca=True, x=250, y=200, w=300, h=150, sopra=6))
ver(K.finestre()[0]["numero"] == 6 and K.sua_domanda(1) == 6, "la domanda «vuoi salvare?» viene prima della finestra che blocca", [f["numero"] for f in K.finestre()])
ver(K.metti_davanti(1) and stato["finestre"][-1]["davanti"], "e quando si porta davanti la finestra, davanti ci va la domanda")
ver(K.metti_davanti(77) is False, "una finestra che non c'e' piu' non si porta davanti")
stato["finestre"].pop(); stato["finestre"][1]["davanti"] = True
# un messaggio di GTK 3: KWin sa di chi e', ma non che lo blocca. Lo dice il programma, o il fatto che non risponda piu' a nessuno
chieste = []
for i, (detto, quante, che) in enumerate(((True, 1, "il programma dice che blocca"), (None, 1, "il programma non risponde a nessuno: e' lei che lo tiene fermo"), (False, 2, "una che non blocca («Trova») resta una finestra fra le altre"))):
    linux_voci.tiene_ferma = lambda pid, titolo, detto=detto: chieste.append((pid, titolo)) or detto
    stato["finestre"].append(fin(20 + i, "", di=stato["finestre"][1]["id"], x=250, y=200, w=300, h=150, sopra=6, pid=41))
    chieste.clear()
    prime = K.finestre()[0]["numero"], K.sua_domanda(1)
    Tempo.adesso += 2
    dopo = K.finestre()[0]["numero"]
    suo = stato["finestre"].pop()
    quale = K._numero(suo["id"]) if detto is not False else 1
    ver(prime == (quale, quale) and dopo == quale and chieste == [(41, "")] * quante, che + ", e non lo si chiede a ogni gesto", (prime, dopo, chieste))
K.finestre()
ver(not K._FERME, "di quelle chiuse non resta niente")
ver(K.area(1) == (0, 0, 1920, 1036) and K.area(1, 2) == (1920, 0, 1280, 1024), "lo spazio libero, senza la barra", K.area(1, 2))
K.disponi(3, (0, 0, 960, 1036))
ver([(f["x"], f["w"]) for f in fatto if f["fai"] == "disponi"] == [(0, 960)] * 2 and fatto[-1]["id"].startswith("{00000003"), "mette a posto la finestra giusta", fatto[-1])
ver(K.stato_finestra(3, "icona") and K.stato_finestra(3, "schermo_intero") and K.stato_finestra(3, "normale"), "grande, a icona, com'era prima")
ver("non c'e' piu'" in errore(K.chiudi, 5555), "una finestra che non c'e' piu': lo dice")
ver(K._numero("{ffffffff-1111-4222-8333-444444444444}") == 0x7FFFFFFF and K._numero("{00000001-0000-4000-8000-000000000000}") == 1, "ogni finestra ha il suo numero")

# ------------------------------------------------------------------ il permesso
ver(not stato["domande"] and stato["sessione"] is None, "per guardare le finestre KDE non deve chiedere niente a nessuno")
stato["ruba"] = True
K.muovi(700, 300)
stato["ruba"] = False
ver(K.finestre()[0]["numero"] == 1 and stato["finestre"][1]["davanti"], "dopo la domanda torna davanti la finestra di prima: i tasti non finiscono altrove", [f["davanti"] for f in stato["finestre"]])
ver(stato["mouse"] == [700, 300] and stato["domande"] == 1 and stato["chiesto"] == 3 and stato["ricorda"] == 2, "la prima volta che serve il mouse KDE lo chiede all'utente, e se lo ricorda", stato)
ver(stato["registrato"] == "jack", "e nella domanda c'e' scritto Jack")
ver(K._gettone() == stato["gettoni"][0] and (os.name == "nt" or K._file_gettone().stat().st_mode & 0o077 == 0), "il biglietto di KDE lo legge solo l'utente")
K.muovi(10, 10); K.tasto_mouse(1, True); K.tasto_mouse(1, False); K.tasto_mouse(3, True); K.tasto_mouse(3, False); K.tasto_mouse(4, True); K.tasto_mouse(4, False); K.tasto_mouse(5, True)
ver(stato["domande"] == 1 and colpi[-6:] == [("PointerButton", 0x110, 1), ("PointerButton", 0x110, 0), ("PointerButton", 0x111, 1), ("PointerButton", 0x111, 0), ("PointerAxisDiscrete", 0, -1),
                                             ("PointerAxisDiscrete", 0, 1)], "poi non chiede piu': clic, tasto destro e rotella", colpi[-6:])
K._via()
ver(not stato["caricati"] and stato["sessione"] is None, "quando Jack si chiude non resta niente di suo, e il permesso si riconsegna")
K.muovi(20, 20)
ver(stato["domande"] == 1 and stato["mouse"] == [20, 20], "riaperto, KDE lo riconosce e non richiede niente", stato["domande"])
stato["sessione"] = "/chiusa/dall'icona"; quante = len(colpi)
ver(errore(K.muovi, 50, 50) == K.TOLTO and len(colpi) == quante and not K._gettone(), "se l'utente glieli toglie dall'icona nella barra Jack si ferma e lo dice")
stato["portale"] = "si"
ver(errore(K.muovi, 50, 50) == K.TOLTO and stato["domande"] == 1, "e non richiede subito")
Tempo.adesso += 200; stato["portale"] = "no"
ver(errore(K.muovi, 50, 50) == K.NEGATO and stato["domande"] == 2 and errore(K.muovi, 50, 50) == K.NEGATO and stato["domande"] == 2, "a un no non si insiste", stato["domande"])
Tempo.adesso += 200; stato["portale"] = "aspetta"
ver(errore(K.muovi, 50, 50) == K.CHIEDE and errore(K.muovi, 50, 50) == K.CHIEDE and stato["domande"] == 3, "se l'utente non ha ancora risposto lo dice, e la domanda sullo schermo resta una", stato["domande"])
filo, richiesta = stato["in_sospeso"]
from jeepney import MessageType  # noqa: E402
filo.coda.append(Messaggio(MessageType.signal, (0, {"devices": ("u", 3), "restore_token": ("s", "dopo")}), member="Response", path=richiesta))
K.muovi(60, 60)
ver(stato["mouse"] == [60, 60] and stato["domande"] == 3 and K._gettone() == "dopo", "quando poi risponde di si', si va avanti da li'", stato["mouse"])
K._via(); stato["subito"], quante, biglietto = 1, stato["domande"], K._gettone()
stato["gettoni"] = [biglietto]
K.muovi(61, 61)
ver(stato["mouse"] == [61, 61] and stato["domande"] == quante and stato["col_gettone"] == biglietto, "un no arrivato prima che si potesse leggere la domanda non l'ha detto nessuno: si riprova, col permesso di prima", stato["mouse"])
K._via(); stato["subito"], biglietto = 2, K._gettone()
ver(errore(K.muovi, 62, 62) == K.NON_CHIESTO and K._gettone() == biglietto, "se la domanda non compare nemmeno la seconda volta lo dice, e il permesso di prima non si butta")
K.muovi(63, 63)
ver(stato["mouse"] == [63, 63] and stato["domande"] == quante, "e la volta dopo va da solo", (stato["mouse"], stato["domande"]))
K._via(); K._gettone(""); stato["portale"] = "manca"
ver(errore(K.muovi, 5, 5) == K.SENZA_PORTALE, "senza il portale di KDE dice che cosa manca")
stato.update(portale="si", nuovo=False)
K.muovi(5, 5)
ver(stato["mouse"] == [5, 5], "un portale di prima, che non sa i nomi dei programmi, va bene lo stesso")
ver(not re.search(r"(?i)\b(claude|gpt|gemini)\b|wayland|d-?bus", " ".join((K.CHIEDE, K.NEGATO, K.NON_CHIESTO, K.TOLTO, K.SENZA_PORTALE, K.SENZA_FOTO, K.SENZA_SCHEDA))), "le frasi per l'utente sono in parole semplici")

# ------------------------------------------------------------------ tastiera
IT = {97: (30, 0), 65: (30, 1), 98: (48, 0), 118: (47, 0), 0xE8: (26, 0), 64: (39, 2), 43: (27, 0), 42: (27, 1), 49: (2, 0), 32: (57, 0), K._simbolo("\n"): (28, 0), T._ALTGR: (100, 0), T._MAIUSC: (42, 0)}
for nome, tasto in (("ctrl", 29), ("alt", 56), ("enter", 28), ("f5", 63), ("tab", 15)):
    IT[linux_x11.NOMI[nome]] = (tasto, 0)
chieste, scritte, mappa_vera, scritta_vera = [], [], T.mappa, T.mappa_scritta
T.mappa = lambda lingua, variante="", opzioni="": chieste.append((lingua, variante, opzioni)) or {"it": IT, "us": {**IT, 39: (40, 0)}}.get(lingua, {})
T.mappa_scritta = lambda testo, gruppo=0: scritte.append((testo, gruppo)) or IT
tastiera_vera, O.tastiera = O.tastiera, lambda: "xkb_keymap { }"
stato["layout"] = 1; colpi.clear()
ver(K.si_batte("a è@ 1") and not K.si_batte("a😀") and scritte[-1] == ("xkb_keymap { }", 1), "la tastiera e' quella vera, e la lingua quella in uso adesso", scritte)
K.batti("aè@\n")
tasti = [c[1:] for c in colpi if c[0] == "KeyboardKeycode"]
ver([39, 1] in [list(c) for c in tasti] and tasti[tasti.index((39, 1)) - 1] == (100, 1) and (26, 1) in tasti and tasti[-2:] == [(28, 1), (28, 0)] and not giu, "«@» e «è» si battono dove stanno, e non resta premuto niente", tasti)
O.tastiera = lambda: ""
(DATI / "conf").mkdir(); (DATI / "conf" / "kxkbrc").write_text("[Layout]\nLayoutList=us,it\nOptions=caps:none\nVariantList=,nodeadkeys\nUse=true\n", encoding="utf-8")
chieste.clear(); K.batti("a")
ver(chieste[0] == ("it", "nodeadkeys", "caps:none"), "se lo schermo non lo dice, vale quella delle impostazioni di KDE", chieste)
(DATI / "conf" / "kxkbrc").unlink()
colpi.clear(); stato["finestre"][1]["davanti"] = True; O.tastiera = lambda: "xkb"
K.batti("a 😀")
ver([c for c in colpi if c[0] == "appunti"] == [("appunti", "😀"), ("appunti", "quelli dell'utente")] and stato["appunti"] == "quelli dell'utente", "quello che non c'e' sulla tastiera si incolla, e gli appunti tornano quelli dell'utente", colpi)
K._maiuscole = lambda: True; colpi.clear(); K.batti("a1"); K._maiuscole = lambda: False
ver([c[1:] for c in colpi] == [(42, 1), (30, 1), (30, 0), (42, 0), (2, 1), (2, 0)], "col blocco delle maiuscole acceso le lettere vengono giuste lo stesso", colpi)
colpi.clear(); K.premi(["ctrl", "a"])
ver([c[1:] for c in colpi] == [(29, 1), (30, 1), (30, 0), (29, 0)], "le combinazioni", colpi)
ver("fantasia" in errore(K.premi, ["ctrl", "fantasia"]), "un tasto che non esiste lo dice")
colpi.clear(); stato["rompi"] = 1
ver("non risponde" in errore(K.premi, ["ctrl", "a"]), "se il portale si blocca a meta' lo dice", colpi)
stato["finestre"][1]["classe"] = "org.kde.konsole"; giu.clear(); colpi.clear()
K.incolla("ciao")
ver([c[1:] for c in colpi if c[0] == "KeyboardKeycode"][:3] == [(29, 1), (42, 1), (47, 1)] and not giu, "nei terminali si incolla con ctrl+maiuscolo+v", colpi)
TASTI_A, TASTI_V = [(29, 1), (30, 1), (30, 0), (29, 0)], [(29, 1), (47, 1), (47, 0), (29, 0)]
tasti = lambda: [c[1:] for c in colpi if c[0] == "KeyboardKeycode"]  # noqa: E731
K.premi(["ctrl", "a"]); colpi.clear(); K.incolla("ciao")
ver(tasti()[:3] == [(29, 1), (42, 1), (47, 1)], "e li' il ctrl+a non si ripete", colpi)
stato["finestre"][1]["classe"] = "org.gnome.gedit"
K.premi(["ctrl", "a"]); colpi.clear(); K.incolla("ciao")
ver(tasti() == TASTI_A + TASTI_V and colpi[0] == ("appunti", "ciao"), "Klipper si prende anche il testo selezionato: prima di incollare si riseleziona, se no il testo nuovo si aggiunge al vecchio", colpi)
colpi.clear(); K.incolla("ciao")
ver(tasti() == TASTI_V, "ma una volta sola", colpi)
K.premi(["ctrl", "a"]); K.tasto_mouse(1, True); K.tasto_mouse(1, False); colpi.clear(); K.incolla("ciao")
ver(tasti() == TASTI_V, "dopo un clic non c'e' piu' niente di selezionato: non si riseleziona, se no si perde il testo", colpi)
K.premi(["ctrl", "a"]); K.premi(["v"]); colpi.clear(); K.incolla("ciao")
ver(tasti() == TASTI_V, "nemmeno dopo un altro tasto", colpi)
K.premi(["ctrl", "a"]); K._P["scelto_tutto"] = (K._P["scelto_tutto"][0], -5); colpi.clear(); K.incolla("ciao")
ver(tasti() == TASTI_V, "nemmeno in un'altra finestra", colpi)
fermo_vero = K.fermo_da
for passato, fermo, si in ((6.0, 5.9, True), (6.0, 0.05, False), (6.0, None, False), (0.4, 0.05, True)):
    K.premi(["ctrl", "a"]); K._P["scelto_tutto"] = (K._P["scelto_tutto"][0] - passato, K._P["scelto_tutto"][1]); colpi.clear()
    K.fermo_da = lambda: fermo; K.incolla("ciao")
    ver(tasti() == (TASTI_A if si else []) + TASTI_V, f"ctrl+a di {passato} secondi fa, nessuno tocca niente da {fermo}: si riseleziona? {si}", colpi)
K.fermo_da = fermo_vero
com_era = stato["finestre"]
stato["finestre"] = [fin(1, "Lettera", sopra=2), fin(9, "sfondo", che="scrivania", davanti=True, sopra=1)]
colpi.clear()
ver([errore(K.batti, "touch prova"), errore(K.incolla, "touch prova"), errore(K.premi, ["v"]), errore(K.premi, ["enter"])] == [K.ALLA_SCRIVANIA] * 4 and not colpi,
    "senza nessuna finestra davanti non scrive e non preme Invio: sulla scrivania di KDE diventa un comando", colpi)
K.premi(["ctrl", "a"])
ver(bool(colpi), "le scorciatoie invece vanno anche da li'")
stato["finestre"] = [fin(1, "Lettera", davanti=True, sopra=1), fin(2, "", classe="krunner", sopra=2)]
ver([(f["classe"], f["titolo"]) for f in K.finestre()][0] == ("krunner", "casella dei comandi di KDE"), "la casella dei comandi aperta sopra a una finestra: i tasti li prende lei, e la guardia guarda lei", K.finestre())
stato["finestre"] = [fin(1, "plasmashell", classe="org.kde.plasmashell", davanti=True), fin(4, "Plasma", classe="org.kde.plasmashell"), fin(2, "Nuova cartella", classe="org.kde.plasmashell"), fin(3, "", classe="org.kde.kwrite")]
ver([f["titolo"] for f in K.finestre()] == ["pannello di KDE", "pannello di KDE", "Nuova cartella", ""], "le finestrelle di KDE senza titolo hanno un nome che si capisce", K.finestre())
stato["finestre"] = com_era
from app import linux_programmi  # noqa: E402
ver(linux_programmi.fa_partire("krunner") and linux_programmi.fa_partire("org.kde.krunner") and linux_programmi.fa_partire("plasmashell") and not linux_programmi.fa_partire("org.kde.kwrite"),
    "nella casella dei comandi e nel menu delle app di KDE vale la guardia dei terminali")
K.premi(["ctrl", "a"]); colpi.clear(); K.batti("😀 a")
ver(tasti()[:8] == TASTI_A + TASTI_V, "anche quando si incolla solo il primo pezzo", colpi)
K.premi(["ctrl", "a"]); colpi.clear(); K.batti("a 😀")
ver(TASTI_A[1] not in [t for t in tasti()[2:]] or tasti().count((29, 1)) == 1, "se il primo pezzo si batte, quello dopo non riseleziona niente", colpi)
stato["klipper"] = False
ver(K.leggi_appunti() is None and "Klipper" in errore(K.scrivi_appunti, "x"), "senza gli appunti di KDE lo dice")
stato["klipper"] = True

# ------------------------------------------------------------------ foto
K.select = types.SimpleNamespace(select=lambda r, w, x, quanto: (r, [], []))   # su Windows non guarda dentro a un tubo
img = K.foto((10, 20, 64, 48))
ver(img.size == (64, 48) and img.mode == "RGB" and img.getpixel((5, 5)) == (0x33, 0x66, 0xCC), "la foto la da' KWin (Plasma 6.8)", (img.size, img.getpixel((5, 5))))
stato["grande"] = 1.5
ver(K.foto((10, 20, 64, 48)).size == (96, 72), "con lo schermo ingrandito la foto ha tutti i punti: le scritte si leggono", K.foto((10, 20, 64, 48)).size)
stato["scheda"], lanciati = None, []
O.con_la_scheda, vera = lambda: stato["scheda"], O.con_la_scheda
ver(K.foto((10, 20, 64, 48)).size == (96, 72) if stato.update(scheda=True) is None else 0, "e se la scheda grafica c'e' la foto si fa")
stato["scheda"] = False
K.subprocess = types.SimpleNamespace(run=lambda c, **k: lanciati.append(c), DEVNULL=-3, SubprocessError=RuntimeError)
quante = stato["foto_chieste"]
ver(errore(K.foto, (0, 0, 20, 20)) == K.SENZA_SCHEDA and stato["foto_chieste"] == quante and not lanciati, "se KDE disegna senza scheda grafica non chiede foto a nessuno: KWin cadrebbe", lanciati)
# «foto.py» quando una strada non va prova da solo la successiva: qui no, Spectacle farebbe cadere KDE lo stesso
from app import foto, strato  # noqa: E402
tolti = {k: os.environ.pop(k, None) for k in ("XDG_CURRENT_DESKTOP", "WAYLAND_DISPLAY", "XDG_SESSION_TYPE")}
foto.os, foto.sys, su_linux = types.SimpleNamespace(name="posix"), types.SimpleNamespace(platform="linux"), strato.SU_LINUX
strato.SU_LINUX = True
try:
    os.environ.update(XDG_CURRENT_DESKTOP="KDE", WAYLAND_DISPLAY="wayland-0")
    ver([m[0] for m in foto._modi()] == ["scrivania"], "su KDE le foto passano solo dalla scrivania", [m[0] for m in foto._modi()])
    ver(errore(foto.prendi, 0, 0, 20, 20) == K.SENZA_SCHEDA and not lanciati, "e il perche' arriva fino a chi l'ha chiesta", errore(foto.prendi, 0, 0, 20, 20))
    os.environ["XDG_CURRENT_DESKTOP"] = "ubuntu:GNOME"
    ver([m[0] for m in foto._modi()][:2] == ["scrivania", "gnome-screenshot"], "su GNOME restano le altre strade")
    os.environ.pop("WAYLAND_DISPLAY"); os.environ["XDG_CURRENT_DESKTOP"] = "KDE"
    ver([m[0] for m in foto._modi()][0] == "mss" and len(foto._modi()) > 2, "e su KDE con lo schermo di prima (X11) non cambia niente")
finally:
    foto.os, foto.sys, strato.SU_LINUX = os, sys, su_linux
    for k, v in tolti.items():
        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
stato["scheda"], O.con_la_scheda = True, vera
stato["foto"] = "no"; lanciati = []
grande = Image.new("RGB", (6400, 2160), "#102030"); grande.paste("#aa2211", (3840, 0, 3850, 10))   # due schermi ingranditi al doppio


def spectacle(comando, **k):
    lanciati.append(comando)
    if stato.get("spectacle", True):
        grande.save(comando[-1])


K.subprocess = types.SimpleNamespace(run=spectacle, DEVNULL=-3, SubprocessError=RuntimeError)
K.shutil = types.SimpleNamespace(which=lambda n: "/usr/bin/" + n)
img = K.foto((1920, 0, 64, 48))
ver(img.size == (128, 96) and img.getpixel((1, 1)) == (0xAA, 0x22, 0x11) and img.getpixel((30, 30)) == (0x10, 0x20, 0x30), "prima del Plasma 6.8 la fa Spectacle: si taglia il pezzo giusto anche con lo schermo ingrandito",
    (img.size, img.getpixel((1, 1))))
ver(lanciati[0][:5] == ["spectacle", "-b", "-n", "-f", "-o"] and not os.path.exists(lanciati[0][-1]), "senza finestre, senza avvisi, e il file non resta in giro", lanciati)
in_corso, insieme, guai = [], [], []


def uno_solo(comando, **k):   # come quello vero: se ce n'e' gia' uno al lavoro gli lascia la richiesta e se ne va a mani vuote
    insieme.append(len(in_corso))
    if in_corso:
        return
    in_corso.append(1); time.sleep(0.15); grande.save(comando[-1]); in_corso.clear()


def chiede():
    try:
        K.foto((0, 0, 20, 20))
    except Exception as exc:  # noqa: BLE001
        guai.append(repr(exc))


K.subprocess.run = uno_solo
Tempo.adesso += 1
tutti = [threading.Thread(target=chiede) for _ in range(3)]
[t.start() for t in tutti]; [t.join() for t in tutti]
ver(insieme == [0] and not guai, "il telefono che guarda dal vivo e Jack che lavora: un solo Spectacle, e la foto va bene per tutti", (insieme, guai))
K.subprocess.run = spectacle


def quanti(intanto, passa=0.1):
    """Quanti Spectacle si lanciano per due foto di fila, se intanto succede qualcosa."""
    Tempo.adesso += 1; K.foto((0, 0, 20, 20)); lanciati.clear()
    intanto(); Tempo.adesso += passa
    K.foto((5, 5, 20, 20))
    return len(lanciati)


ver(quanti(lambda: None) == 0, "due foto di fila senza toccare niente: ne basta una")
ver(quanti(lambda: None, 0.7) == 1, "ma non se e' passato troppo tempo")
ver(quanti(lambda: K.muovi(200, 200)) == 1 and quanti(lambda: K.premi(["v"])) == 1 and quanti(lambda: K.metti_davanti(1)) == 1, "dopo un gesto col mouse, un tasto o una finestra portata davanti se ne fa un'altra")


def da_dentro():
    manda, linux_voci._manda, collega, linux_voci._collega = linux_voci._manda, lambda *a: [(True,)], linux_voci._collega, lambda: None
    linux_voci.time = Tempo
    try:
        linux_voci._chiedi([(":1.9", "/x", "org.a11y.atspi.Action", fa, "i", (0,))])
    finally:
        linux_voci._manda, linux_voci._collega, linux_voci.time = manda, collega, time


fa = "DoAction"; ver(quanti(da_dentro) == 1, "anche dopo un pulsante premuto da dentro il programma: se no la foto direbbe che non e' cambiato niente")
fa = "GetState"; ver(quanti(da_dentro) == 0, "leggere i pulsanti invece non la rovina")
Tempo.adesso += 1


def in_ritardo(comando, **k):   # l'utente ha Spectacle aperto: la foto la fa quello, un momento dopo, e il file prima e' vuoto e poi a meta'
    grande.save(DATI / "intera.png")
    dati = (DATI / "intera.png").read_bytes()

    def scrive():
        time.sleep(0.2); pathlib.Path(comando[-1]).write_bytes(dati[:len(dati) // 2])
        time.sleep(0.2); pathlib.Path(comando[-1]).write_bytes(dati)
    threading.Thread(target=scrive).start()


K.subprocess.run, K.time = in_ritardo, time   # qui l'orologio vero
img = K.foto((1920, 0, 64, 48))
ver(img.size == (128, 96) and img.getpixel((1, 1)) == (0xAA, 0x22, 0x11), "e se la fa quello dell'utente si aspetta che sia scritta tutta", img.size)
K.subprocess.run, K.time = spectacle, Tempo
K._C.pop("tutta", None)
K.foto((0, 0, 20, 20)); c_era = "tutta" in K._C; time.sleep(K._FRESCA + 0.3)
ver(c_era and "tutta" not in K._C, "la foto tenuta da parte non resta in memoria")
stato["spectacle"] = False
ver("vuota" in errore(K.foto, (0, 0, 20, 20)), "se viene vuota lo dice")
K.shutil = types.SimpleNamespace(which=lambda n: None)
ver(errore(K.foto, (0, 0, 20, 20)) == K.SENZA_FOTO, "se Spectacle non c'e' dice come si mette")


# ------------------------------------------------------------------ il filo con lo schermo: da quanto non si tocca niente, e la tastiera
class Cavo:
    def __init__(self):
        self.mandati = []

    def sendall(self, d):
        chi, x = struct.unpack_from("<II", d)
        assert x >> 16 == len(d) and len(d) % 4 == 0, d
        self.mandati.append((chi, x & 0xFFFF, d[8:]))


def dice(chi, che, *pezzi):
    corpo = b"".join(struct.pack("<I", p) if isinstance(p, int) else struct.pack("<I", len(p) + 1) + p.encode() + b"\0" * (4 - len(p) % 4) for p in pezzi)
    return struct.pack("<II", chi, (len(corpo) + 8) << 16 | che) + corpo


O.time = Tempo
for versione in (2, 1):
    cavo = Cavo()
    o = O._Onde(cavo)
    tutto = b"".join((dice(2, 0, 1, "wl_compositor", 6), dice(2, 0, 7, "wl_seat", 9), dice(2, 0, 9, "ext_idle_notifier_v1", versione), dice(3, 0, 0)))
    for i in range(0, len(tutto), 5):   # arriva a pezzetti
        o.mangia(tutto[i:i + 5])
    ver(cavo.mandati[:2] == [(1, 1, struct.pack("<I", 2)), (1, 0, struct.pack("<I", 3))] and cavo.mandati[-1][1] == versione and struct.unpack("<III", cavo.mandati[-1][2])[1] == 100,
        f"chiede di essere avvisato quando non si tocca niente (versione {versione})", cavo.mandati)
    ver(struct.unpack_from("<I", cavo.mandati[2][2])[0] == 7 and cavo.mandati[2][2][8:15] == b"wl_seat", "si collega al posto giusto", cavo.mandati[2])
    quiete = next(n for n, c in o.chi.items() if c == "quiete")
    O._O["onde"] = o
    ver(O.con_la_scheda() is False, "senza le immagini dalla memoria della scheda KDE disegna da solo")
    o.mangia(dice(2, 0, 12, "zwp_linux_dmabuf_v1", 5))
    ver(O.con_la_scheda() is True, "con la scheda grafica lo dice")
    o.mangia(dice(2, 1, 12))
    ver(O.con_la_scheda() is False, "e se la scheda se ne va, anche")
    o.mangia(dice(quiete, 0)); Tempo.adesso += 5
    ver(abs(O.fermo_da(None) - 5.1) < 0.001, "fermo da cinque secondi", O.fermo_da(None))
    o.mangia(dice(quiete, 1)); Tempo.adesso += 0.03
    ver(abs(O.fermo_da(None) - 0.03) < 0.001, "qualcuno ha toccato qualcosa", O.fermo_da(None))
    Tempo.adesso += 1
    ver(O.fermo_da(None) == O.SOGLIA, "e continua", O.fermo_da(None))
    Tempo.adesso += 60
    posti = iter([(1, 1), (1, 1), (9, 1)])
    dove = lambda: next(posti)  # noqa: E731
    uno = O.fermo_da(dove); Tempo.adesso += 4; due = O.fermo_da(dove); Tempo.adesso += 1; tre = O.fermo_da(dove)
    ver((uno, due, tre) == ((O.SOGLIA,) * 3 if versione == 2 else (0.0, 4.0, 0.0)), "con un video acceso il Plasma di prima non lo dice mai: conta se il mouse si muove", (uno, due, tre))
posto = next(n for n, c in o.chi.items() if c == "wl_seat")
o.mangia(dice(posto, 0, 1))
ver("tastiera" not in o.chi.values(), "un posto senza tastiera: non gliela si chiede (chiuderebbe il filo)")
o.mangia(dice(posto, 0, 3)); o.mangia(dice(posto, 0, 3))
ver(list(o.chi.values()).count("tastiera") == 1 and cavo.mandati[-1][:2] == (posto, 1), "quando c'e' si chiede una volta sola")
if hasattr(os, "pread"):
    f = DATI / "mappa"; f.write_bytes(b"xkb_keymap { prova };\0\0\0")
    o.manici.append(os.open(f, os.O_RDONLY))
    o.mangia(dice(next(n for n, c in o.chi.items() if c == "tastiera"), 0, 1, 24))
    ver(o.mappa == "xkb_keymap { prova };" and not o.manici, "la mappa dei tasti arriva come un file aperto", o.mappa)
try:
    o.mangia(dice(1, 0, 5, 0, "no")); caduto = False
except OSError as exc:
    caduto = "no" in str(exc)
ver(caduto, "se lo schermo dice di no si smette, e ci si ricollega piu' tardi")
o.viva = False; O._O["prova"] = Tempo.adesso + 5
ver(O.con_la_scheda() is None, "se il filo e' caduto non si sa nemmeno della scheda grafica: la foto si prova")
ver(O.fermo_da(None) is None and tastiera_vera() == "", "se il filo e' caduto non si sa: Jack non crede che l'utente stia toccando il computer")

# ------------------------------------------------------------------ la tastiera scritta, dove c'e' la libreria di Linux
T.mappa, T.mappa_scritta = mappa_vera, scritta_vera
if T.mappa("it"):
    due = """xkb_keymap { xkb_keycodes { include "evdev+aliases(qwerty)" }; xkb_types { include "complete" }; xkb_compat { include "complete" }; xkb_symbols { include "pc+us+it:2+inet(evdev)" }; };"""
    ver(T.mappa_scritta(due, 0).get(ord("[")) == (26, 0) and T.mappa_scritta(due, 1).get(0xE8) == (26, 0) and T.mappa_scritta(due, 1).get(linux_x11.NOMI["ctrl"]) == (29, 0),
        "la tastiera scritta, con due lingue: vale quella in uso", [T.mappa_scritta(due, g).get(ord("[")) for g in (0, 1)])
else:
    ver(T.mappa_scritta("xkb_keymap {}", 0) == {}, "senza quella libreria non si rompe niente")

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
