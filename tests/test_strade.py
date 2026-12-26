"""Jack su un computer mai visto e quando la strada solita non va (app/foto.py, sistema.py, strato.py e i rimedi di pc_schermo.py): il
sistema si riconosce provandolo, la foto passa da una strada all'altra, il clic e il testo che non arrivano si rifanno in un altro modo, una
volta sola e mai coi pulsanti. Tutto finto: qui non si muove il mouse e non si batte niente.

    python tests/test_strade.py
"""
import json
import os
import pathlib
import sys
import tempfile
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
DATI = pathlib.Path(tempfile.mkdtemp())
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=str(DATI))

from PIL import Image, ImageDraw  # noqa: E402

from app import elementi, foto, mac as mac_vero, mano, pc_schermo as S, pc_testo, posto, riscontro, sistema, strato, tastiera  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


# ------------------------------------------------------------------ la foto
nera, piena = Image.new("RGB", (20, 10)), Image.new("RGB", (20, 10), "white")
chiamate = []


def strada(nome, esito):
    def fai(z):
        chiamate.append(nome)
        if isinstance(esito, Exception):
            raise esito
        return esito
    return nome, fai


def scatta(*modi):
    chiamate.clear()
    foto._modi = lambda: list(modi)
    return foto.prendi(0, 0, 20, 10)


foto._BUONA.update(modo="", nera_fino=0.0)
rotta, buona = strada("prima", OSError("non qui")), strada("seconda", piena)
ver(scatta(rotta, buona) is piena and chiamate == ["prima", "seconda"], "la strada solita non va: la foto si fa con la seconda", chiamate)
ver(scatta(rotta, buona) is piena and chiamate == ["seconda"], "e la volta dopo si parte da quella che va", chiamate)
ver(scatta(rotta, strada("seconda", nera), strada("terza", nera)) is nera and len(chiamate) == 3, "tutta nera: si provano anche le altre", chiamate)
ver(scatta(strada("seconda", nera), strada("terza", nera)) is nera and len(chiamate) == 1, "poi per mezzo minuto non si insiste", chiamate)
foto._BUONA.update(modo="", nera_fino=0.0)
try:
    scatta(rotta); ver(False, "nessuna strada: lo dice")
except foto.NonSiFotografa as exc:
    ver("non qui" in str(exc), "nessuna strada: lo dice", exc)
ver(foto.nera(nera) and not foto.nera(piena), "nera e non nera")

# ------------------------------------------------------------------ che computer e'
for nome, numero, corto, e_nuovo in (("Windows 11 Home", 22000, "Windows 11", False), ("Windows 12 Pro", 30100, "Windows 12", True),
                                     ("macOS 15.2 (Apple)", 15, "macOS 15.2", False), ("macOS 27.0 (Apple)", 27, "macOS 27.0", True),
                                     ("Linux Ubuntu 24.04.1 LTS, GNOME, wayland", 0, "Ubuntu 24.04", False), ("Linux Mint 22, x11", 0, "Linux Mint 22", False)):
    sistema._VISTO.clear(); sistema._VISTO.update(nome=nome, numero=numero, lingua="italiano")
    ver(sistema.breve() == corto and sistema.nuovo() is e_nuovo, f"{nome}: nell'app «{corto}»" + (", ed e' piu' nuovo di quelli provati" if e_nuovo else ""),
        (sistema.breve(), sistema.nuovo()))
prove = {"foto": True, "pulsanti": True, "scritte": False}
fatte = []


def finta(nome):
    def prova():
        fatte.append(nome)
        if prove[nome] is None:
            raise sistema._NonSiSa
        return prove[nome]
    return prova


sistema.PROVE = {n: finta(n) for n in prove}
sistema._VISTO.clear(); sistema._VISTO.update(nome="Windows 12 Pro", numero=30100, lingua="italiano")
ver(sistema.prova() == prove and fatte == ["foto", "pulsanti", "scritte"], "la prima volta prova tutto", (sistema.prova(), fatte))
fatte.clear(); sistema._VISTO.pop("va")
ver(sistema.prova() == prove and fatte == ["scritte"], "riacceso, riprova solo quello che non andava", fatte)
t = sistema.racconta("chat")
ver("Windows 12 Pro, in italiano" in t and "piu' nuovo" in t and "le scritte dentro le immagini non si leggono" in t and "la foto" not in t,
    "a chi decide i passi dice che computer e' e che cosa li' non va", t)
ver(sistema.racconta("chat") == "" and sistema.racconta("altra") != "", "una volta per richiesta")
sistema.prepara("chat")
ver(sistema.racconta("chat") != "", "alla richiesta dopo di nuovo")
fatte.clear(); sistema._VISTO.clear(); sistema._VISTO.update(nome="Windows 13", numero=40000, lingua="")
prove["pulsanti"] = None
ver(sistema.prova() == {"foto": True, "scritte": False} and len(fatte) == 3, "il sistema e' cambiato: rifa' tutte le prove; quello che non si sa non lo inventa", (sistema.prova(), fatte))
ver("pulsanti" not in json.loads((DATI / "questo_computer.json").read_text("utf-8"))["va"], "e nel file resta solo «va» o «non va»")

# ------------------------------------------------------------------ Mac o Linux, una porta sola
linux = types.ModuleType("app.linux"); linux.posizione, linux.altrove = lambda: (3, 4), lambda: True
import app  # noqa: E402

sys.modules["app.linux"] = app.linux = linux
strato.SU_LINUX = True
ver(strato.mac.posizione() == (3, 4) and strato.mac.altrove() and not strato.mac.SU_MAC, "su Linux le mani sono quelle di Linux, e non e' un Mac")
strato.SU_LINUX = False
ver(strato.mac.altrove() is mac_vero.SU_MAC, "altrimenti quelle del Mac")
del sys.modules["app.linux"], app.linux

# ------------------------------------------------------------------ parole precise dentro un'immagine
P = lambda testo, x, y=10, w=None, h=20: (testo, x, y, w or len(testo) * 10, h)
pc_testo._parole = lambda _img: [[P("File", 0), P("Modifica", 60), P("Vista", 160)], [P("Carica", 100, 100), P("partita", 170, 100)],
                                 [P("Per", 0, 200), P("uscire", 40, 200), P("premi", 110, 200), P("Esci", 170, 200)], [P("Esci", 300, 300)]]
una = Image.new("RGB", (400, 200), "white")
ver([d[0] for d in pc_testo.dove(una, "carica partita")] == ["Carica partita"], "due parole insieme, senza badare alle maiuscole", pc_testo.dove(una, "carica partita"))
d = pc_testo.dove(una, "Modifica")
ver(len(d) == 1 and d[0][0] == "Modifica" and 25 <= d[0][1] <= 35, "una parola in mezzo a una riga ha il suo posto, non quello della riga", d)
d = pc_testo.dove(una, "Esci")
ver(len(d) == 1 and d[0][2] > 140, "se da qualche parte sta da sola vale quella, non la stessa parola in una frase", d)
ver(pc_testo.dove(una, "Classifica") == [], "quello che non c'e' non c'e'")
ver((pc_testo.dove(una, "partita")[0][0], pc_testo.dove(una, "partita")[0][5], pc_testo.dove(una, "Modifica")[0][5]) == ("partita", "Carica partita", "Modifica"),
    "di una parola si sa anche la frase intera; quella accanto, staccata, non c'entra", [pc_testo.dove(una, x) for x in ("partita", "Modifica")])

# ------------------------------------------------------------------ il campo accanto alla sua scritta, dove il programma e' solo un'immagine
def modulo(fondo, dentro, bordo, k=1, sopra=False, scritto=False, tondo=0):
    """Tre campi disegnati, con la scritta a sinistra o sopra: l'immagine, e per ognuno (la scritta com'e' in «dove», l'interno del suo campo)."""
    img, fuori = Image.new("RGB", (520 * k, 240 * k), fondo), []
    d = ImageDraw.Draw(img)
    for i in range(3):
        y = (30 + i * (62 if sopra else 40)) * k
        r = (20 * k, y + 20 * k, 360 * k, y + 48 * k) if sopra else (170 * k, y, 470 * k, y + 26 * k)
        d.rounded_rectangle(r, tondo * k, fill=dentro, outline=bordo, width=k)
        for q in range(7 if scritto else 0):  # lettere finte: righe in piedi
            d.rectangle((r[0] + (6 + 9 * q) * k, r[1] + 8 * k, r[0] + (8 + 9 * q) * k, r[1] + 18 * k), fill="#888888")
        a = (20 * k, y + (2 if sopra else 7) * k)
        d.rectangle((*a, a[0] + 40 * k, a[1] + 10 * k), fill="#888888")
        fuori.append((("Nome", *a, 40 * k, 10 * k, "Nome"), (r[0] + k, r[1] + k, r[2] - k, r[3] - k)))
    return img, fuori


male = []
for nome, colori in (("chiaro", ("#F0F0F0", "#FFFFFF", "#7A7A7A")), ("scuro", ("#202020", "#2D2D2D", "#5A5A5A")), ("senza bordo", ("#FFFFFF", "#EEF0F3", "#EEF0F3"))):
    for k in (1, 2):
        for sopra in (False, True):
            for scritto in (False, True):
                img, campi = modulo(*colori, k, sopra, scritto, 5)
                male += [(nome, k, sopra, scritto, r, giusto) for scritta, giusto in campi for r in [pc_testo.casella(img, scritta)]
                         if not r or max(abs(a - b) for a, b in zip(r, giusto)) > 3]
ver(not male, "il campo accanto (o sotto) alla sua scritta: chiaro, scuro, senza bordo, vuoto o gia' scritto, anche su schermi fitti", male[:4])
img = Image.new("RGB", (460, 260), "#F0F0F0"); d = ImageDraw.Draw(img)
d.rectangle((120, 30, 230, 56), fill="#E1E1E1", outline="#ADADAD"); d.rectangle((155, 38, 195, 48), fill="#333333")   # «Allegato» [ Sfoglia ]
d.rectangle((40, 100, 420, 136), fill="#2F6FED"); d.rectangle((205, 112, 255, 123), fill="#FFFFFF")                     # un pulsante largo
ver([pc_testo.casella(img, s) for s in (("Allegato", 20, 38, 52, 10), ("Accedi", 205, 112, 50, 11), ("Un titolo", 20, 200, 90, 12))] == [None] * 3,
    "un pulsante accanto, un pulsante largo e una scritta da sola non sono campi", [pc_testo.casella(img, s) for s in (("Allegato", 20, 38, 52, 10), ("Accedi", 205, 112, 50, 11), ("Un titolo", 20, 200, 90, 12))])


# ------------------------------------------------------------------ un programma finto, che si puo' rendere sordo
class Programma:
    def __init__(self, *cose):
        self.cose, self.sordo, self.ricevuto, self.colpi = [dict(c) for c in cose], set(), [], []

    def el(self, nome):
        return next(e for e in self.cose if e["n"] == nome)

    def dati(self, *_a, **_k):
        return {"finestra": "Prova", "hwnd": 7, "elementi": [dict(e) for e in self.cose]}

    def foto(self):
        img = Image.new("L", (640, 400), 255)
        ImageDraw.Draw(img).text((5, 5), json.dumps(self.cose), fill=0)
        for i, e in enumerate(self.cose):
            ImageDraw.Draw(img).rectangle((10, 40 + i * 12, 10 + hash((e["n"], e["v"], e["s"])) % 600, 48 + i * 12), fill=0)
        return 7, "Prova", img

    def cursore(self, nome):
        for e in self.cose:
            e["c"] = e["n"] == nome

    def premi(self, e):
        self.ricevuto.append(e["n"])
        if e["t"] == "CheckBox":
            e["s"] = "non spuntata" if e["s"] == "spuntata" else "spuntata"
        elif e["t"] == "RadioButton":
            for x in self.cose:
                if x["t"] == "RadioButton":
                    x["s"] = "scelta" if x is e else "non scelta"
        elif e["t"] in ("Edit", "ComboBox"):
            self.cursore(e["n"])

    def click(self, x, y, clicks=1, interval=0, button="left"):
        self.colpi.append((x, y))
        if self.menu():  # il primo clic fuori chiude solo il menu
            self.cose = [e for e in self.cose if not e.get("su")]
            return
        if "mouse" not in self.sordo:
            self.premi(min(self.cose, key=lambda e: abs(e["x"] - x) + abs(e["y"] - y)))

    def menu(self):
        return any(e.get("su") for e in self.cose)

    def batti(self, _pg, testo):
        if "tasti" not in self.sordo:
            self.scrivi(testo)

    def scrivi(self, testo):
        e = next((e for e in self.cose if e["c"]), None)
        if e:
            e["v"] += testo

    def hotkey(self, *tasti, **_k):
        if "a" in tasti and "tasti" not in self.sordo:
            next(e for e in self.cose if e["c"])["v"] = ""

    def press(self, *_a, **_k):
        pass


def c(n, t="Edit", s="", y=0, v="", **k):
    return {"n": n, "t": t, "x": 100, "y": y, "p": False, "v": v, "c": False, "s": s, **({"l": True} if t == "Edit" else {}), **k}


def programma(*cose):
    p = Programma(*cose)
    elementi._interroga = riscontro_dati = p.dati
    riscontro._scatta, S._pg, tastiera.scrivi = p.foto, lambda failsafe=True: p, p.batti
    S._incolla = lambda _pg, testo: None if "appunti" in p.sordo else p.scrivi(testo)

    def senza(e):
        if "accesso" in p.sordo:
            return False
        p.premi(p.el(e["n"])); return True

    def metti(e, testo):
        p.el(e["n"])["v"] = testo; return True
    elementi.senza_clic, elementi.metti = senza, metti
    elementi.campo_col_cursore = lambda: next(({"t": e["t"], "n": e["n"], "zona": (e["x"] - 40, e["y"] - 5, e["x"] + 40, e["y"] + 5)} for e in p.cose if e["c"]), None)
    elementi.dai_il_cursore = lambda e: p.cursore(e["n"]) or True
    riscontro.visto(p.dati())
    return p


S.WINDOWS = mano.WINDOWS = posto.WINDOWS = False
tastiera.vera = lambda _pg: True
tastiera.riquadro = lambda _pg: (None, "")
tastiera.rimetti = lambda *_a: None
posto.pronto = lambda *_a, **_k: None
posto._davanti = lambda: 7
posto.altra_finestra = lambda *_a: False
S._porta = lambda dove, _d=0.0, punto=None: dove(elementi._interroga())
S._si_lascia_usare = S._tutto_scelto = lambda *_a: None
S.ricordo.segna = S.ricordo.non_c_e = lambda *_a, **_k: None
S.ricordo.racconta = S.sistema.racconta = lambda *_a: ""
riscontro.ATTESA_ATTESO = 0.1
riscontro.posa = lambda *_a: None
elementi.imposta = lambda *_a: None
elementi.aspetta_cursore = lambda *_a: True
S.time = types.SimpleNamespace(time=S.time.time, sleep=lambda *_a: None, monotonic=S.time.monotonic)


def fai(azione, **a):
    r = S._jack_col_turno(azione, a, azione)
    return r["testo"], r.get("riscontro") or {}


cose = (c("Nome", y=0), c("Email", y=30), c("Accetto", "CheckBox", "non spuntata", 60), c("Privato", "RadioButton", "scelta", 90), c("Azienda", "RadioButton", "non scelta", 120),
        c("Salva", "Button", y=150))
p = programma(*cose)
t, g = fai("clicca_elemento", nome="Accetto")
ver(p.el("Accetto")["s"] == "spuntata" and p.ricevuto == ["Accetto"] and "non arrivava" not in t, "il clic arriva: una volta sola, niente rimedi", (t, p.ricevuto))
p = programma(*cose); p.sordo = {"mouse"}
t, g = fai("clicca_elemento", nome="Accetto")
ver(p.el("Accetto")["s"] == "spuntata" and "il mouse qui non arrivava" in t and "adesso e' spuntata" in t and g["effetto"] == "cambiato", "il mouse non arriva: la spunta senza, e ricontrolla", t)
t, g = fai("clicca_elemento", nome="Azienda")
ver(p.el("Azienda")["s"] == "scelta" and p.el("Privato")["s"] == "non scelta", "e cosi' una scelta fra due", t)
t, g = fai("clicca_elemento", nome="Salva")
ver(g["a_vuoto"] and p.ricevuto == ["Accetto", "Azienda"], "un pulsante che non risponde non lo si preme in un altro modo: potrebbe farlo due volte", (t, p.ricevuto))
p.sordo.add("accesso")
t, g = fai("clicca_elemento", nome="Accetto")
ver(p.el("Accetto")["s"] == "spuntata" and g["a_vuoto"], "se non c'e' verso lo dice", t)
# un messaggio di Windows: il clic si perde, e la finestra non si lascia rileggere (un PC lento, 26/12/2026). Si preme da dentro lo stesso, una volta
veri = S.finestra_file.nel_messaggio, S.finestra_file.premi_nel_messaggio, riscontro.ultimo_letto
for riletta, e_un_messaggio, si_preme, che in (({"hwnd": 7, "elementi": []}, True, True, "riletta dalla sua immagine: si preme da dentro"), (None, True, True, "non riletta: si preme da dentro"),
                                               ({"hwnd": 7, "elementi": []}, False, False, "una finestra qualunque: non si ripreme"), ({"hwnd": 8, "elementi": []}, True, False, "davanti c'e' un'altra finestra: non si ripreme")):
    premuti = []
    S.finestra_file.nel_messaggio, S.finestra_file.premi_nel_messaggio = lambda _h, n: int(e_un_messaggio and n == "Yes"), lambda h, n: premuti.append((h, n)) or True
    riscontro.ultimo_letto = lambda: riletta
    try:
        t = S._rimedia("clicca_elemento", {"nome": "Yes", "_elemento": c("Yes", "Button")}, {"effetto": "niente"}, {"hwnd": 7, "elementi": [c("Yes", "Button")]})
    finally:
        S.finestra_file.nel_messaggio, S.finestra_file.premi_nel_messaggio, riscontro.ultimo_letto = veri
    ver(premuti == [(7, "Yes")] * si_preme and ("fatto senza" in t) is si_preme, f"il clic su un messaggio si perde, e la finestra e' {che}" if si_preme else f"il clic si perde: {che}", (premuti, t))


class Chiede(Programma):
    def premi(self, e):  # la casella chiede conferma prima di spuntarsi
        self.ricevuto.append(e["n"]); self.cose.append(c("Conferma", "Button", y=400))


p = programma(*cose); p.__class__ = Chiede
t, g = fai("clicca_elemento", nome="Accetto")
ver(p.ricevuto == ["Accetto"] and "comparsi «Conferma»" in t, "il programma risponde con una domanda: non si riclicca", (t, p.ricevuto))
p = programma(*cose, c("Roma", "ListItem", y=200, su=True))
t, g = fai("clicca_elemento", nome="Accetto")
ver(p.el("Accetto")["s"] == "spuntata" and not p.menu(), "una tendina aperta si mangia il primo clic: la casella si spunta lo stesso", t)

# --- scrivere
p = programma(*cose)
t, g = fai("scrivi_testo", nome="Email", testo="uno@esempio.it")
ver(p.el("Email")["v"] == "uno@esempio.it" and len(p.colpi) == 1 and "passando" not in t, "il testo arriva: niente rimedi", t)
p = programma(*cose); p.sordo = {"tasti"}
t, g = fai("scrivi_testo", nome="Email", testo="uno@esempio.it")
ver(p.el("Email")["v"] == "uno@esempio.it" and "gli appunti" in t, "i tasti non arrivano: passa dagli appunti", t)
p = programma(*cose); p.sordo = {"tasti", "appunti"}
t, g = fai("scrivi_testo", nome="Email", testo="uno@esempio.it")
ver(p.el("Email")["v"] == "uno@esempio.it" and "il campo stesso" in t, "nemmeno quelli: scrive dritto nel campo", t)
p = programma(*cose); p.sordo = {"tasti"}
t, g = fai("scrivi_testo", nome="Email", testo="uno@esempio.it", invio=True)
ver(p.el("Email")["v"] == "", "con l'Invio non si riscrive: potrebbe mandarlo due volte", t)
muto = [dict(x) for x in cose]; muto[1].pop("l")
p = programma(*muto); p.sordo = {"tasti"}
t, g = fai("scrivi_testo", nome="Email", testo="ciao")
ver(p.el("Email")["v"] == "" and "passando" not in t, "un campo che non dice che cosa contiene non si riscrive alla cieca", t)

p = programma(*cose, c("Città", "ComboBox", y=180), c("Roma", "ListItem", y=200, su=True)); p.cursore("Città"); riscontro.visto(p.dati())
t, g = fai("scrivi_testo", nome="Nome", testo="Rossana")
ver(p.el("Nome")["v"] == "Rossana" and p.el("Città")["v"] == "" and len(p.colpi) == 2, "tendina lasciata aperta: riclicca, e il testo va nel campo giusto", (t, p.cose))
p = programma(*cose); p.cursore("Email"); p.sordo = {"mouse"}; riscontro.visto(p.dati())
t, g = fai("scrivi_testo", nome="Nome", testo="Rossana")
ver(p.el("Nome")["v"] == "Rossana" and p.el("Email")["v"] == "", "il cursore resta altrove anche al secondo clic: lo si chiede al programma", (t, p.cose))
elementi.dai_il_cursore = lambda e: False
p.cursore("Email"); riscontro.visto(p.dati())
try:
    fai("scrivi_testo", nome="Nome", testo="Verdi"); ver(False, "se non c'e' verso non scrive")
except S.ErroreSchermo as exc:
    ver("cursore sta ancora in «Email»" in str(exc) and "Verdi" not in json.dumps(p.cose), "se non c'e' verso non scrive niente, e dice dov'e' il cursore", exc)

# --- un programma che si disegna da solo: si leggono le scritte
p = programma(c("Close", "Button", y=0))
S._cattura = lambda *_a: (Image.new("RGB", (400, 300), "white"), (0, 0, 400, 300))
S._zona_davanti = lambda: (50, 50, 350, 250)
pc_testo.dove = lambda _img, cerca: ([("Carica partita", 100, 40, 120, 20, "Carica partita")] if cerca == "Carica partita" else
                                     [("Opzioni", 0, 0, 9, 9, "Opzioni")] * 2 if cerca == "Opzioni" else [])
t, g = fai("clicca_elemento", nome="Carica partita")
ver(p.colpi == [(210, 100)] and "letto nell'immagine" in t, "un pulsante solo disegnato: lo trova leggendolo, nel punto giusto dello schermo", (p.colpi, t))
frasi = {"Paga ora": "Paga ora", "ora": "Paga ora", "richiesta": "Invia richiesta"}
for nome, perche in (("Opzioni", "in due posti"), ("Classifica", "che non c'e'"), ("Paga ora", "che paga"), ("ora", "che fa parte di «Paga ora»"),
                     ("richiesta", "che fa parte di «Invia richiesta»")):
    n = len(p.colpi)
    pc_testo.dove = (lambda _i, cerca: [(cerca, 0, 0, 80, 20, frasi[cerca])]) if nome in frasi else pc_testo.dove
    try:
        fai("clicca_elemento", nome=nome); ver(False, f"una scritta {perche}: non la clicca")
    except S.ErroreSchermo as exc:
        ver(len(p.colpi) == n, f"una scritta {perche}: non la clicca", exc)


class Disegnato(Programma):
    """Un programma che e' solo un'immagine, coi suoi campi disegnati: prende il cursore chi viene cliccato (se «sordo» al mouse, nessuno)."""
    CAMPI = {"Nome": 30, "Password": 80, "Codice": 130}

    def __init__(self):
        super().__init__()
        self.dentro, self.preso, self.lampeggia = dict.fromkeys(self.CAMPI, ""), None, True

    def tela(self):
        img = Image.new("RGB", (400, 300), "#F0F0F0"); d = ImageDraw.Draw(img)
        for nome, y in self.CAMPI.items():
            d.rectangle((20, y + 8, 60, y + 18), fill="#444444"); d.rectangle((120, y, 360, y + 26), fill="white", outline="#777777")
            for q in range(len(self.dentro[nome])):
                d.rectangle((126 + 9 * q, y + 8, 131 + 9 * q, y + 18), fill="black")
            if nome == self.preso:
                q = 126 + 9 * len(self.dentro[nome]); d.rectangle((q, y + 5, q, y + 21), fill="black")
        return img

    def click(self, x, y, clicks=1, interval=0, button="left"):
        self.colpi.append((x, y))
        if "mouse" not in self.sordo:
            self.preso = next((n for n, q in self.CAMPI.items() if 120 <= x <= 360 and q <= y <= q + 26), None)

    def scrivi(self, testo):
        self.dentro[self.preso] += testo

    def hotkey(self, *tasti, **_k):
        self.dentro[self.preso] = ""


def disegnato():
    p = programma(); p.__class__ = Disegnato; p.__init__()
    S._cattura = lambda *_a: (p.tela(), (0, 0, 400, 300))
    S._zona_davanti = lambda: None
    S.foto.prendi = lambda x, y, w, h: p.tela().crop((x, y, x + w, y + h))
    pc_testo.dove = lambda _i, cerca: [(cerca, 20, p.CAMPI[cerca] + 8, 40, 10, cerca)] if cerca in p.CAMPI else []
    return p


prendi = S.foto.prendi
p = disegnato()
t, g = fai("scrivi_testo", nome="Nome", testo="Rossana")
ver(p.dentro == {"Nome": "Rossana", "Password": "", "Codice": ""} and len(p.colpi) == 1, "un campo che si vede e basta: lo riempie dicendo la scritta accanto", (t, p.dentro))
t, g = fai("scrivi_testo", nome="Nome", testo="Verdi", sostituisci=True, serie="x")
ver(p.dentro["Nome"] == "Verdi", "e lo riscrive, anche quando il cursore c'era gia'", (t, p.dentro))
for nome, sordo, atteso in (("Password", set(), "non scrive password"), ("Codice", {"mouse"}, "il cursore non è comparso"), ("Citta'", set(), "accanto a quella scritta")):
    p = disegnato(); p.sordo = sordo
    try:
        fai("scrivi_testo", nome=nome, testo="segreto"); ver(False, f"«{nome}»: non scrive")
    except S.ErroreSchermo as exc:
        ver(atteso in str(exc) and not any(p.dentro.values()), f"«{nome}»: non scrive niente, e dice perche'", (exc, p.dentro))
# La scritta sta dentro il riquadro: un campo vuoto si', «Paga ora» o «Senden» no.
for scritta, atteso in (("Cerca un cliente", True), ("Paga ora", False), ("Jetzt kaufen", False), ("Senden", False)):
    p = disegnato()
    pc_testo.dove = lambda _i, cerca: [(cerca, 126, 38, 60, 10, cerca)]
    try:
        fai("scrivi_testo", nome=scritta, testo="Rossana"); fatto = p.dentro["Nome"] == "Rossana"
    except S.ErroreSchermo:
        fatto = bool(p.colpi) or None
    ver(fatto is (True if atteso else None), f"«{scritta}» dentro il riquadro: " + ("e' un campo, lo riempie" if atteso else "e' un pulsante, non lo tocca"), (fatto, p.dentro, p.colpi))
S.foto.prendi = prendi
S._cattura = lambda *_a: (Image.new("RGB", (400, 300)), (0, 0, 400, 300))
ver("tutta nera" in S.NON_SI_FOTOGRAFA and S._protetta(*S._cattura()), "una finestra protetta (tutta nera) si riconosce")

# --- i segni della vecchia maniera
ver([elementi._stato_antico(t, s) for t, s in (("CheckBox", 0x10), ("CheckBox", 0), ("CheckBox", 0x20), ("RadioButton", 0x10), ("RadioButton", 0), ("MenuItem", 0x1),
                                               ("TabItem", 0x2), ("ListItem", 0x2), ("Button", 0x1), ("Text", 0x1))]
    == ["spuntata", "non spuntata", "a meta'", "scelta", "non scelta", "spento", "aperta", "scelta", "spento", ""], "caselle, scelte e voci spente con le parole di sempre")

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
