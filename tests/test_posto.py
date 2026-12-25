"""Lo schermo e' uno solo: ogni chat ritrova la sua finestra, e se non e' piu' com'era non tocca niente (22/12/2026).
Una scrivania finta: finestre, schede di un browser, l'utente che muove il mouse e clicca. Niente mouse vero e niente foto
vere: si provano le regole di app/posto.py, app/turno_schermo.py e app/pc_schermo.py passando da pc_strumenti.esegui, come
quando le richieste arrivano dal server."""
import os
import pathlib
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_posto_"), JACK_SENZA_CORNICE="1")
from PIL import Image  # noqa: E402

from app import cornice, dove_app, elementi, mac, mano, pc_chiudi, pc_guardia, pc_schermo, pc_strumenti as ps, posto, turno_schermo  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else repr(extra)[:700])
    ok &= bool(c)


mano.WINDOWS = posto.WINDOWS = pc_schermo.WINDOWS = True
classe_vera, nere = pc_chiudi._classe, {}   # le finestre qui sono finte: la loro classe non si chiede a Windows (e su Linux non c'e')
pc_chiudi._classe = lambda h: nere.get(h) or "WindowsForms10"
mac.SU_MAC = False
pc_guardia.puntato = lambda *_a, **_k: []   # sotto il cursore VERO di questo computer puo' esserci di tutto: anche il campo di una password (24/12/2026)
mano.RIPOSO, posto.RIPOSO_ALTROVE, posto.RIPOSO_JACK, posto.PRONTA, posto.SOPRA = 0.15, 0.3, 0.1, 0.2, 0.6
dormi = time.sleep


class _Svelto:  # le attese perche' una pagina finisca di caricare, qui, passano venti volte piu' in fretta
    time, monotonic, sleep = time.time, time.monotonic, staticmethod(lambda s: dormi(s / 20))


elementi.time = pc_schermo.time = _Svelto


# ------------------------------------------------------------------ la scrivania finta

def voce(t, n, x, y, v=None, c=False):
    return {"t": t, "n": n, "x": x, "y": y, "p": False, "v": v, "c": c}


def whatsapp(con="Mamma", scritto="", cursore=True, ora="10:20", altre=()):
    return ([voce("Button", b, 20, 40 + i * 30) for i, b in enumerate(("Chat", "Stato", "Canali", "Nuova chat"))]
            + [voce("Edit", "Cerca o avvia una nuova chat", 200, 60, "")]
            + [voce("DataItem", f"{n} {ora} ciao", 200, 120 + i * 60) for i, n in enumerate(("Mamma", "Babbo", "Verdolini", *altre))]
            + [voce("Text", f"{con} online", 700, 40), voce("Edit", f"Scrivi un messaggio per {con}", 700, 680, scritto, cursore),
               voce("Button", "Invia", 1240, 680)])


JACK = [voce("Button", b, 60, 60 + i * 40) for i, b in enumerate(("Nuova chat", "Impostazioni", "Manda", "Annulla", "Microfono"))] \
    + [voce("Edit", "Scrivi a Jack", 640, 690, "", True)]


class Scrivania:
    def __init__(self):
        self.fin = {}         # numero -> {"schede": [[titolo, elementi]], "scheda": 0, "exe", "zona", "colore", "di"}
        self.davanti = 0
        self.cursore = (500, 500)
        self.input = 0
        self.fatti = []       # quello che Jack ha fatto davvero: (cosa, finestra davanti, scheda, ...)
        self.vietata = set()  # finestre che Windows non lascia mettere davanti
        self.sopra = []       # finestre comparse sopra a quella davanti, senza prendere la tastiera: [numero, programma, zona, resta sopra]

    def apri(self, n, titolo, voci, exe="programma.exe", colore=40, zona=(0, 0, 1280, 720), di=0):
        self.fin[n] = {"schede": [[titolo, voci]], "scheda": 0, "exe": exe, "zona": zona, "colore": colore, "di": di}
        self.davanti = n

    def titolo(self, n):
        return self.fin[n]["schede"][self.fin[n]["scheda"]][0] if n in self.fin else ""

    def voci(self, n=None):
        f = self.fin[n or self.davanti]
        return f["schede"][f["scheda"]][1]

    def metti(self, n, voci):
        f = self.fin[n]
        f["schede"][f["scheda"]][1] = voci

    def utente(self, davanti=0, scheda=None, punto=None):
        """L'utente tocca il mouse: porta davanti una finestra, o una scheda, o muove solo il cursore."""
        time.sleep(0.04)  # dopo l'ultima cosa di Jack (mano.MARGINE)
        if davanti:
            self.davanti = davanti
        if scheda is not None:
            self.fin[self.davanti]["scheda"] = scheda
        self.cursore = punto or (self.cursore[0] + 30, self.cursore[1] + 30)
        self.input = adesso()

    def jack(self, cosa, *che):
        self.input = adesso()
        self.fatti.append((cosa, self.davanti, self.titolo(self.davanti), *che))


def adesso():
    return int(time.monotonic() * 1000) & 0xFFFFFFFF


S = Scrivania()


class Pg:
    KEY_NAMES = ["enter", "ctrl", "alt", "tab", "win", "s", "a", "d", "v", "down", "volumeup"]

    def click(self, x, y, **_k):
        S.jack("clic", x, y)

    def write(self, testo, interval=0):
        S.jack("scrive", testo)
        if (dopo := Pg.dopo) is not None:
            Pg.dopo = None
            dopo()

    def press(self, t):
        S.jack("tasto", t)

    def hotkey(self, *t):
        S.jack("tasti", "+".join(t))

    def scroll(self, q):
        S.jack("rotella", q, S.cursore)

    dopo = None


def _foto_finta():
    im = Image.new("RGB", (1280, 720), (10, 10, 10))
    f = S.fin.get(S.davanti)
    if f:
        x0, y0, x1, y1 = f["zona"]
        im.paste((f["colore"],) * 3, (x0, y0, x1, y1))
        for i in range(f["scheda"] + 1):  # ogni scheda ha un disegno suo
            im.paste((255 - f["colore"],) * 3, (x0 + 40 + i * 260, y0 + 40, x0 + 240 + i * 260, y0 + 500))
    return im


def metti_davanti(n):
    if n in S.vietata or n not in S.fin:
        return False
    S.davanti = n
    S.sopra = [f for f in S.sopra if f[3]]  # torna sopra a tutte, tranne a quelle che stanno sempre in primo piano
    S.input = adesso()
    mano.mio()
    return True


def pila():
    ordine = [S.davanti, *(n for n in S.fin if n != S.davanti)]
    return [(n, pid, *zona) for n, pid, zona, _ in S.sopra] + [(n, 100 + n, *S.fin[n]["zona"]) for n in ordine if n in S.fin]


def mostra_scheda(n, titolo, quale):
    uguali = [i for i, (t, _) in enumerate(S.fin[n]["schede"]) if pc_chiudi._stesso(t, titolo)]
    if quale >= len(uguali):
        return False
    S.fin[n]["scheda"] = uguali[quale]
    return True


def cursore_in(tipo, nome):
    trovati = [e for e in S.voci() if e["t"] == tipo and e["n"] == nome]
    if len(trovati) != 1:
        return False
    for e in S.voci():
        e["c"] = e is trovati[0]
    return True


mano._adesso, mano._ultimo_input, mano._tasti_del_mouse_giu = adesso, lambda: S.input, lambda: False
mano._cursore, mano._sposta = lambda: S.cursore, lambda x, y: setattr(S, "cursore", (x, y))
mano._finestra = lambda: (S.davanti, *(S.fin[S.davanti]["zona"] if S.davanti in S.fin else (0, 0, 0, 0)), False)
mano._miniatura = lambda: b"\0" * 100
posto._davanti = lambda: S.davanti
posto._titolo = lambda n: S.titolo(n)
posto._zona = lambda n: S.fin[n]["zona"] if n in S.fin else None
posto._esiste = lambda n: n in S.fin
posto._sua_domanda = lambda davanti, n: next((k for k, f in S.fin.items() if f["di"] == n), 0)
posto.bloccata_da = lambda n: posto._sua_domanda(0, n)   # quella vera chiede a Windows, e su Linux Windows non c'e'
posto._programma = lambda n: S.fin[n]["exe"] if n in S.fin else ""
posto._mostra_scheda = mostra_scheda
posto._scatta = lambda geo: posto._piccola(_foto_finta())
posto._pila = pila
posto._sotto = lambda x, y: posto._in_pila(pila(), x, y)[0]
posto._processo = lambda n: next((pid for h, pid, *_ in pila() if h == n), 0)
elementi._interroga = lambda *a, **k: {"finestra": S.titolo(S.davanti), "elementi": [dict(e, n=e["n"]) for e in S.voci()],
                                       "hwnd": S.davanti, "tick": adesso()}
elementi.cursore_in = cursore_in
pc_schermo._pg = Pg
pc_schermo._metti_davanti = metti_davanti
pc_schermo._cattura = lambda *_: (_foto_finta(), (0, 0, 1280, 720))
pc_schermo._geometria = lambda: (0, 0, 1280, 720)
pc_schermo._cursore = lambda: S.cursore
pc_schermo._su_uno_schermo = lambda x, y: 0 <= x < 1280 and 0 <= y < 720  # (la domanda vera a Windows su GitHub non c'e')
pc_schermo.finestre_aperte = lambda: [("» " if n == S.davanti else "") + S.titolo(n) for n in S.fin]
dove_app.prepara = lambda: None  # (non legge i browser veri)


class _Finestra:
    visible = True

    def __init__(self, n):
        self._hWnd, self.title = n, S.titolo(n)


sys.modules["pygetwindow"] = type(sys)("pygetwindow")
sys.modules["pygetwindow"].getAllWindows = lambda: [_Finestra(n) for n in S.fin]


def chiedi(chat, azione, titolo="", **a):
    if chat:
        a.update(chat=chat, titolo=titolo or {"a": "Scrivi a Mamma", "b": "Disegna un gatto"}.get(chat, ""))
    return ps.esegui("schermo_" + azione, a)


def A(azione, **a):
    return chiedi("a", azione, **a)


def B(azione, **a):
    return chiedi("b", azione, **a)


def da_capo(*chat):
    """Ognuno ricomincia: nessuno ha lo schermo e nessuno ha visto niente."""
    global S
    for c in ("a", "b", ""):
        chiedi(c, "fine")
    turno_schermo._scrivi(turno_schermo._vuoto())
    nuova = Scrivania()
    S.__dict__.update(nuova.__dict__)
    Pg.dopo = None
    cornice._FERMATE.clear()
    try:
        cornice._FERMA.unlink()
    except OSError:
        pass
    S.apri(3, "Paint", [voce("Button", b, 30 + i * 30, 40) for i, b in enumerate(("Matita", "Gomma", "Riempi", "Testo", "Lente"))], "mspaint.exe", 230)
    S.apri(2, "Jack - Google Chrome", list(JACK), "chrome.exe", 120)
    S.apri(1, "(2) WhatsApp - Google Chrome", whatsapp(), "chrome.exe", 40)
    for c in chat:
        chiedi(c, "nuova")


def prova(nome):
    print("--", nome)


# ------------------------------------------------------------------ premere «Manda» non fa perdere la finestra
prova("l'utente approva nella finestra di Jack")
da_capo("a")
r = A("elementi")
ver(r["ok"] and "Scrivi un messaggio per Mamma" in r["testo"], "la chat legge WhatsApp", r)
S.utente(davanti=2)  # l'utente ha premuto «Manda» nella finestra di Jack
r = A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
ver(r["ok"] and S.fatti == [("clic", 1, "(2) WhatsApp - Google Chrome", 700, 680)], "il clic va su WhatsApp, tornato davanti da solo", (r, S.fatti))
S.utente(davanti=2)
r = A("scrivi_testo", testo="ciao")
ver(r["ok"] and S.fatti[-1] == ("scrive", 1, "(2) WhatsApp - Google Chrome", "ciao"), "e anche i tasti", (r, S.fatti))

prova("Jack e WhatsApp sono due schede della stessa finestra")
da_capo()
del S.fin[2]
S.fin[1]["schede"].append(["Jack - Google Chrome", list(JACK)])
S.davanti = 1
A("nuova")
r = A("elementi")
S.utente(scheda=1)
r = A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
ver(r["ok"] and S.fatti == [("clic", 1, "(2) WhatsApp - Google Chrome", 700, 680)], "torna sulla sua scheda e clicca li'", (r, S.fatti))
S.fin[1]["schede"].insert(0, ["WhatsApp - Google Chrome", whatsapp("Babbo")])  # un'altra scheda di WhatsApp, con un'altra chat aperta
S.utente(scheda=2)
r = A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
ver(r["ok"] and S.fatti[-1][2:] == ("(2) WhatsApp - Google Chrome", 700, 680), "fra due schede uguali prende quella giusta", (r, S.fatti))

# ------------------------------------------------------------------ se non e' piu' com'era, non si tocca niente
prova("l'utente ha aperto un'altra conversazione")
da_capo("a")
A("elementi")
S.utente()
S.metti(1, whatsapp("Babbo"))
r = A("scrivi_testo", testo="ti amo mamma")
ver(not r["ok"] and not S.fatti and r["errore"].startswith("Non ho toccato niente") and r.get("cambiato"), "niente scritto a Babbo", (r, S.fatti))
ver("l'utente ha usato il PC" in r["errore"] and "Scrivi un messaggio per" in r["errore"] and "Babbo online" in r["errore"],
    "dice il perche' e cosa c'e' adesso", r["errore"])
r = A("clicca_elemento", nome="Scrivi un messaggio per Babbo")
ver(r["ok"] and len(S.fatti) == 1, "con l'elenco nuovo va avanti", r)

prova("l'utente ha scritto qualcosa nel campo")
da_capo("a")
A("elementi")
S.utente()
S.metti(1, whatsapp(scritto="compra il pa"))
r = A("scrivi_testo", testo="ciao", invio=True)
ver(not r["ok"] and not S.fatti, "non si mescola a quello che stava scrivendo lui", (r, S.fatti))

prova("cambiano solo l'ora e i contatori")
da_capo("a")
A("elementi")
S.utente()
S.metti(1, whatsapp(ora="10:21"))
S.fin[1]["schede"][0][0] = "(4) WhatsApp - Google Chrome"
r = A("scrivi_testo", testo="ciao")
ver(r["ok"] and len(S.fatti) == 1, "un messaggio nuovo da un altro non ferma il lavoro", r)

prova("la finestra non c'e' piu'")
da_capo("a")
A("elementi")
S.utente(davanti=2)
del S.fin[1]
r = A("clicca_elemento", nome="Invia")
ver(not r["ok"] and not S.fatti and "non c'e' piu'" in r["errore"] and "finestra di Jack" in r["errore"] and "Paint" in r["errore"],
    "lo dice, avverte che davanti c'e' Jack ed elenca le finestre", r)

prova("su quella finestra si e' aperta una domanda")
da_capo("a")
A("elementi")
S.utente(davanti=2)
S.fin[7] = {"schede": [["Salvare le modifiche?", [voce("Button", b, 500 + i * 60, 400) for i, b in enumerate(("Salva", "Non salvare", "Annulla", "Aiuto"))]]],
            "scheda": 0, "exe": "chrome.exe", "zona": (400, 300, 800, 450), "colore": 200, "di": 1}
r = A("clicca_elemento", nome="Invia")
ver(not r["ok"] and not S.fatti and S.davanti == 7 and "Non salvare" in r["errore"], "la mette davanti e la fa vedere", r)
r = A("clicca_elemento", nome="Annulla")
ver(r["ok"] and S.fatti[0][1] == 7, "e adesso ci puo' cliccare", (r, S.fatti))

prova("una finestra comparsa da sola")
da_capo("a")
A("elementi")
S.davanti = 3  # nessuno ha toccato niente
r = A("scrivi_testo", testo="ciao")
ver(not r["ok"] and not S.fatti and "da sola" in r["errore"] and "Matita" in r["errore"], "non ci scrive dentro", r)
da_capo("a")
A("elementi")
Pg.dopo = lambda: setattr(S, "davanti", 3)
r = A("scrivi_testo", testo="un messaggio abbastanza lungo")
ver(r["ok"] and r["testo"].startswith("PAUSA") and len(S.fatti) == 1, "se compare mentre scrive si ferma li'", (r, S.fatti))
da_capo("a")
S.fin[1]["exe"], S.fin[3]["exe"] = "startmenuexperiencehost.exe", "searchhost.exe"
A("elementi")
Pg.dopo = lambda: setattr(S, "davanti", 3)
r = A("scrivi_testo", testo="calcolatrice")
ver(r["ok"] and "PAUSA" not in r["testo"], "il menu Start che passa alla ricerca non e' un'altra finestra", r)

prova("il cursore non e' piu' nel campo")
da_capo("a")
A("elementi")
S.utente(davanti=2)
S.metti(1, whatsapp(cursore=False))
r = A("scrivi_testo", testo="ciao")
ver(r["ok"] and [e["n"] for e in S.voci(1) if e["c"]] == ["Scrivi un messaggio per Mamma"], "lo rimette dov'era e scrive", r)
S.utente(davanti=2)
S.metti(1, [e for e in whatsapp(cursore=False)])
elementi.cursore_in = lambda *a: False
prima = len(S.fatti)
r = A("scrivi_testo", testo="ciao")
elementi.cursore_in = cursore_in
ver(not r["ok"] and len(S.fatti) == prima, "se non ci riesce non scrive alla cieca", r)

prova("l'utente muove solo il mouse")
da_capo("a")
A("elementi")
S.utente()
t = time.time()
r = A("clicca_elemento", nome="Invia")
ver(r["ok"] and time.time() - t >= 0.1 and S.fatti[-1][3:] == (1240, 680), "aspetta che lo lasci e riprende", r)
t = time.time()
r = A("clicca_elemento", nome="Invia")
ver(r["ok"], "e subito dopo non aspetta piu' niente", r)

prova("lo afferra a meta' strada")
da_capo("a")
A("elementi")
vero, volte = mano._sposta, []


def afferrato(x, y):
    vero(x, y)
    volte.append(1)
    if len(volte) == 5:
        S.cursore = (x + 200, y)
        S.input = adesso()
        S.metti(1, whatsapp("Babbo"))


mano._sposta = afferrato
r = A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
mano._sposta = vero
ver(not r["ok"] and not S.fatti and "Non ho toccato niente" in r["errore"], "ricontrolla prima di cliccare", (r, S.fatti))

# ------------------------------------------------------------------ coordinate prese da una foto
prova("i clic a coordinate")
da_capo("a")
r = A("guarda")
ver(r["ok"] and "nota" not in r and r["larghezza"] == 1280, "la foto", {k: v for k, v in r.items() if k != "immagine"})
S.utente(davanti=2)
r = A("clicca", x=700, y=680)
ver(r["ok"] and S.fatti == [("clic", 1, "(2) WhatsApp - Google Chrome", 700, 680)], "WhatsApp torna davanti ed e' uguale: clicca", (r, S.fatti))
A("guarda")
S.utente(davanti=2)
S.fin[1]["zona"] = (100, 50, 1200, 700)
r = A("clicca", x=700, y=680)
ver(not r["ok"] and len(S.fatti) == 1 and "spostata" in r["errore"], "l'hanno spostata: non clicca", r)
A("guarda")
S.utente()
S.fin[1]["schede"][0][1] = S.fin[1]["schede"][0][1][:3]
S.fin[1]["scheda"] = 0
S.fin[1]["colore"] = 200
r = A("clicca", x=700, y=300)
ver(not r["ok"] and len(S.fatti) == 1 and "altro" in r["errore"], "la foto non e' piu' quella: non clicca", r)

prova("una finestra che non si lascia leggere (un gioco)")
da_capo("a")
S.apri(9, "Scacchi", [], "gioco.exe", 90)
r = A("guarda")
S.utente(davanti=2)
r = A("clicca", x=300, y=300)
ver(r["ok"] and S.fatti[-1][1] == 9, "torna davanti e, se la foto e' la stessa, clicca", (r, S.fatti))
S.utente()
S.fin[9]["colore"] = 250
r = A("premi_tasti", tasti="down")
ver(not r["ok"] and len(S.fatti) == 1, "se il gioco e' andato avanti lo dice", r)

# ------------------------------------------------------------------ una finestra sopra al punto da cliccare
prova("qualcosa e' comparso proprio li' sopra")
da_capo("a")
A("elementi")
S.sopra = [[50, 7, (600, 300, 1100, 700), False]]  # una finestra del browser di Jack, senza la tastiera
r = A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
ver(r["ok"] and not S.sopra and S.fatti[-1][3:] == (700, 680), "porta sopra la sua e clicca", (r, S.sopra))
S.sopra = [[51, 8, (1000, 500, 1280, 720), True]]  # un avviso di Windows in basso a destra
threading.Timer(0.3, lambda: S.sopra.clear()).start()
r = A("clicca_elemento", nome="Invia")
ver(r["ok"] and S.fatti[-1][3:] == (1240, 680), "aspetta che l'avviso se ne vada", r)
S.sopra = [[51, 8, (1000, 500, 1280, 720), True]]
prima = len(S.fatti)
r = A("clicca_elemento", nome="Invia")
ver(not r["ok"] and len(S.fatti) == prima and "un avviso di Windows" in r["errore"], "se resta li' non ci clicca sopra", r)
r = A("clicca_elemento", nome="Stato")
ver(r["ok"], "altrove si'", r)
S.sopra = [[52, 101, (600, 500, 800, 700), True]]  # un menu dello stesso programma
r = A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
ver(r["ok"], "un menu della stessa finestra non da' fastidio", r)
S.sopra = [[53, 9, (0, 0, 1280, 720), True]]  # c'era gia' nella foto, sopra a tutto
A("guarda")
r = A("clicca", x=300, y=300)
ver(r["ok"], "una finestra trasparente sempre sopra a tutto non blocca i clic dalla foto", r)
S.sopra.insert(0, [54, 10, (200, 200, 400, 400), True])
prima = len(S.fatti)
r = A("clicca", x=300, y=300)
ver(not r["ok"] and len(S.fatti) == prima, "una comparsa dopo la foto si'", r)
S.cursore, S.sopra = (300, 300), [[54, 10, (200, 200, 400, 400), True]]
r = A("scorri", direzione="giu")
ver(r["ok"] and S.fatti[-1][-1] == (640, 360), "la rotella: il cursore esce da sopra l'altra finestra", (r, S.fatti[-1]))

prova("una mano del browser di Jack apre una finestra mentre si lavora")
da_capo("a")
A("guarda")
turno_schermo.comparsa()  # (come fa pc_browser)
S.sopra = [[50, 7, (600, 300, 1100, 700), False]]
r = A("clicca", x=700, y=680)
ver(r["ok"] and not S.sopra and S.fatti[-1][3:] == (700, 680), "la sua finestra torna sopra prima del clic", (r, S.sopra))

# ------------------------------------------------------------------ due chat
prova("due chat sullo stesso schermo")
da_capo("a", "b")
A("elementi")
r = B("finestre", porta_davanti="Paint", attesa_turno=0.3)
ver(not r["ok"] and S.davanti == 1 and r["occupato"]["nome"] == "la chat «Scrivi a Mamma»" and "Scrivi a Mamma" in r["errore"]
    and "occupati da un altro lavoro" in r["errore"], "finche' una lavora l'altra non le toglie la finestra, e sa chi c'e'", r)
r = B("guarda")
ver(r["ok"] and "non il tuo" in r["nota"] and posto._POSTI.get("b") is None, "guardare si puo', sapendo di chi e' quello che si vede", r.get("nota"))
fili = []
esiti = {}


def lancia(nome, fai):
    f = threading.Thread(target=lambda: esiti.__setitem__(nome, fai()))
    f.start()
    fili.append(f)


lancia("b", lambda: B("finestre", porta_davanti="Paint"))
dormi(0.3)
ver(S.davanti == 1, "chi aspetta non tocca niente")
A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
A("fine")
fili[0].join(5)
ver(esiti["b"]["ok"] and S.davanti == 3, "finita la risposta della prima, tocca alla seconda", esiti)
r = B("clicca_elemento", numero=1, nome="Matita")
ver(r["ok"] and S.fatti[-1][2:] == ("Paint", 30, 40), "i numeri sono quelli del suo elenco", (r, S.fatti))
ver([e["n"] for e in elementi._ultimi_di["a"]][:1] != ["Matita"] and [e["n"] for e in elementi._ultimi_di["b"]][:1] == ["Matita"],
    "l'elenco di una non cancella quello dell'altra")
B("fine")
A("nuova")
A("elementi")  # la nuova richiesta parte da quello che c'e' davanti: Paint
ver(posto._POSTI["a"].finestra == 3, "una richiesta nuova parte da quello che l'utente ha davanti", posto._POSTI["a"].titolo)

prova("la prima sta pensando, la seconda passa, la prima riprende")
da_capo("a", "b")
A("elementi")
TIENE, turno_schermo.TIENE = turno_schermo.TIENE, 0.05
A("clicca_elemento", nome="Scrivi un messaggio per Mamma")
dormi(0.1)
r = B("finestre", porta_davanti="Paint")
ver(r["ok"] and S.davanti == 3, "ferma da un po': l'altra puo' passare", r)
dormi(0.1)
r = A("scrivi_testo", testo="ciao")
ver(r["ok"] and S.fatti[-1] == ("scrive", 1, "(2) WhatsApp - Google Chrome", "ciao"), "e la prima ritrova la sua finestra", (r, S.fatti))
dormi(0.1)
r = B("clicca_elemento", nome="Gomma")
ver(r["ok"] and S.fatti[-1][2:] == ("Paint", 60, 40), "e la seconda la sua", (r, S.fatti))
dormi(0.1)
r = A("elementi")
ver(r["ok"] and "Scrivi un messaggio per Mamma" in r["testo"] and S.davanti == 1, "anche per leggere", r)
dormi(0.1)
B("clicca_elemento", nome="Gomma")
dormi(0.1)
r = A("guarda")
ver(r["ok"] and S.davanti == 1 and "nota" not in r, "e per la foto", r.get("nota"))
dormi(0.1)
B("clicca_elemento", nome="Gomma")
S.metti(1, whatsapp("Babbo"))
dormi(0.1)
r = A("scrivi_testo", testo="ciao")
ver(not r["ok"] and "ha lavorato la chat «Disegna un gatto»" in r["errore"], "se non e' piu' com'era dice quale chat e' passata", r)
turno_schermo.TIENE = TIENE

prova("leggere quando davanti c'e' la finestra dell'utente")
da_capo("a")
A("elementi")
S.utente(davanti=3)
r = A("elementi")
ver(r["ok"] and "Matita" in r["testo"] and "era «(2) WhatsApp" in r["testo"] and S.davanti == 3, "legge quella che ha davanti lui, dicendolo", r)
r = A("elementi")
ver(r["ok"] and "era «" not in r["testo"], "e da li' in poi e' quella", r)
# una finestra che si apre da sola proprio in quel momento (24/12/2026: quella di WSL, e il gestionale sembrava sparito)
da_capo("a")
A("elementi")
vero = posto.per_leggere
posto.per_leggere = lambda: (vero(), S.apri(8, "C:\\Windows\\system32\\wsl.exe", [voce("Button", "Nuova scheda", 40, 10)]))[0]
r = A("elementi")
posto.per_leggere = vero
ver(r["ok"] and "Nuova scheda" in r["testo"] and "era «(2) WhatsApp" in r["testo"] and "ancora aperta" in r["testo"], "comparsa mentre leggeva: dice qual era quella giusta e che c'e' ancora", r)
S.fin.pop(8, None)
S.davanti = 1

# ------------------------------------------------------------------ una finestra che si apre e se ne va, una domanda, un pulsante spento (24/12/2026, con un'AI vera)
WSL = "C:\\Windows\\system32\\wsl.exe"


def passa_wsl():
    """Il clic e' appena partito, e intanto si apre da sola la finestra di un aggiornamento."""
    S.apri(8, WSL, [voce("Button", b, 40 + i * 40, 10) for i, b in enumerate(("Nuova scheda", "Chiudi", "Riduci", "Menu"))], "wsl.exe", 5)


prova("una finestra di passaggio in mezzo a una fila di gesti")
da_capo("a")
A("elementi")
clic = Pg.click
Pg.click = lambda self, x, y, **k: (clic(self, x, y, **k), passa_wsl())
r = A("clicca_elemento", nome="Cerca o avvia una nuova chat", serie="f1")
Pg.click = clic
ver(r["ok"] and S.davanti == 8, "si e' aperta sopra", r)
S.fin.pop(8)
S.davanti = 1
r = A("clicca_elemento", nome="Invia", serie="f1")
ver(r["ok"] and S.fatti[-1][:3] == ("clic", 1, "(2) WhatsApp - Google Chrome"), "se n'e' andata da sola: la fila continua dov'era", (r, S.fatti))
da_capo("a")
A("elementi")
passa_wsl()
A("elementi")
S.fin.pop(8)
S.davanti = 1
fatti = len(S.fatti)
r = A("premi_tasti", tasti="ctrl+a")
ver(not r["ok"] and "Non ho toccato niente" in r["errore"] and len(S.fatti) == fatti, "i tasti senza un nome invece no: il cursore puo' essere altrove", r)
da_capo("a")
A("elementi")
passa_wsl()
A("elementi")
S.davanti = 1
r = A("clicca_elemento", nome="Invia")
ver(not r["ok"] and "Non ho toccato niente" in r["errore"], "e se quella finestra c'e' ancora, decide Jack", r)

prova("quello che cerca sta nella finestra di prima")
da_capo("a")
S.davanti = 3
r = A("elementi")
r = A("clicca_elemento", nome="Matita")
S.apri(9, "Stampa", [voce("Text", "Quale stampante?", 40, 30), voce("Button", "Stampa", 40, 90), voce("Button", "Annulla", 140, 90), voce("Edit", "Pagine", 40, 60, "")], "mspaint.exe", 200, di=3)
A("elementi")
r = A("clicca_elemento", nome="Gomma")
ver(not r["ok"] and "Gomma" in r["errore"], "in «Stampa» la gomma non c'e'", r)
da_capo("a")
S.davanti = 3
A("elementi")
S.apri(9, "Stampa", [voce("Text", "Quale stampante?", 40, 30), voce("Button", "Stampa", 40, 90), voce("Button", "Annulla", 140, 90), voce("Edit", "Pagine", 40, 60, "")], "mspaint.exe", 200, di=3)
posto._POSTI["a"].finestra = 9   # l'ha aperta un suo tasto, e non l'ha ancora letta
r = A("clicca_elemento", nome="Gomma")
ver(not r["ok"] and "davanti adesso c'e' «Stampa», non piu' «Paint»" in r["errore"] and "«esc»" in r["errore"] and "pulsante: Annulla" in r["errore"], "dice quale c'e' davanti, come togliersela, e che cosa c'e' dentro", r)

prova("la domanda non e' un pulsante")
da_capo("a")
DOMANDA = "fatture dicembre.csv esiste già.\nSostituirlo?"
S.apri(9, "Conferma salvataggio", [voce("Text", DOMANDA, 200, 200), voce("Button", "Sì", 200, 300), voce("Button", "No", 300, 300, c=True)], "gestionale.exe", 90)
A("elementi")
fatti = len(S.fatti)
r = A("clicca_elemento", numero=1, nome=DOMANDA)
ver(not r["ok"] and "e' la domanda" in r["errore"] and "«Sì» o «No»" in r["errore"] and len(S.fatti) == fatti, "si risponde con «Sì» o «No»", r)
r = A("clicca_elemento", nome="Sì")
ver(r["ok"] and S.fatti[-1][0] == "clic", "e «Sì» si preme", (r, S.fatti[-1:]))
da_capo("a")
S.apri(9, "Avviso", [voce("Text", "Leggi tutti i dettagli dell'offerta", 200, 200), voce("Button", "OK", 200, 300), voce("Edit", "Nome", 200, 250, "")], "programma.exe", 90)
A("elementi")
r = A("clicca_elemento", nome="Leggi tutti i dettagli dell'offerta")
ver(r["ok"], "una scritta in una finestra con altro dentro si clicca come prima", r)

prova("i punti fuori dal foglio")
da_capo("a")
import app.disegno as disegno  # noqa: E402
S.apri(9, "Senza titolo - Paint", [voce("Button", b, 230 + i * 30, 90) for i, b in enumerate(("Matita", "Gomma", "Riempi", "Testo", "Lente"))], "mspaint.exe", 230, zona=(200, 80, 1100, 700))
vero_foglio, disegno.foglio = disegno.foglio, lambda h, z: (257, 191, 1021, 613)
r = A("elementi")
ver("Il foglio va da 257, 191" in r["testo"], "dice dov'e' il foglio", r)
giu = []
Pg.mouseDown, Pg.moveTo, Pg.mouseUp = (lambda self, x, y, **k: giu.append((x, y))), (lambda self, x, y, **k: None), (lambda self, **k: None)
r = A("trascina", punti=[[100, 100], [250, 100], [250, 200], [100, 200], [100, 100]])
ver(not r["ok"] and "NON DISEGNATO" in r["errore"] and "[[357,291],[507,291],[507,391],[357,391],[357,291]]" in r["errore"] and not giu, "dal desktop non si disegna: dice dov'e' il foglio, coi punti gia' spostati", (r, giu))
r = A("trascina", punti=[[357, 291], [507, 291], [507, 391]])
ver(r["ok"] and giu == [(357, 291)], "dentro si'", (r, giu))
r = A("trascina", punti=[[230, 300], [230, 250]])
ver(r["ok"] and len(giu) == 2, "e anche il cursore di lato, che sta fuori dal foglio", (r, giu))
r = A("trascina", punti=[[50, 300], [50, 250]])
ver(not r["ok"] and len(giu) == 2, "ma non due punti sul desktop", (r, giu))
disegno.foglio = vero_foglio

prova("spento, ma ce n'e' un altro acceso con lo stesso nome")
da_capo("a")
S.apri(9, "Senza titolo - Disegno", [voce("Button", "Matita", 30, 40), voce("Button", "Gomma", 60, 40), {**voce("Button", "Dimensione", 90, 40), "s": "spento"}, voce("Button", "Lente", 120, 40),
                                     voce("Slider", "Dimensione", 30, 300, "2")], "disegno.exe", 90)
A("elementi")
r = A("scrivi_testo", numero=1, testo="30", sostituisci=True)
ver(not r["ok"] and "e' pulsante, non un campo" in r["errore"] and "«Dimensione»" in r["errore"] and not S.fatti, "in un pulsante non si scrive: non lo preme, e dice quali campi ci sono", (r, S.fatti))
r = A("clicca_elemento", numero=3, nome="Dimensione")
ver(not r["ok"] and "Ce n'e' un altro acceso: cursore, numero 5, adesso «2»" in r["errore"] and "pc_scrivi_testo" in r["errore"], "dice qual e' quello giusto e come si cambia", r)

# ------------------------------------------------------------------ Stop, Ferma, tempi
prova("fermare una chat non ferma le altre")
da_capo("a", "b")
A("elementi")
A("ferma")
r = A("clicca_elemento", nome="Invia")
ver(not r["ok"] and r.get("fermato"), "quella fermata non tocca piu' niente", r)
r = B("finestre", porta_davanti="Paint")
ver(r["ok"], "l'altra lavora, e subito", r)
r = chiedi("", "ferma")
r = B("clicca_elemento", nome="Gomma")
ver(not r["ok"] and r.get("fermato"), "«Ferma» sul PC le ferma tutte", r)
B("nuova")
B("elementi")
r = B("clicca_elemento", nome="Gomma")
ver(r["ok"], "e una richiesta nuova riparte", r)


class _Orologio:  # quello di Windows va a scatti di 15 millesimi: qui sta fermo finche' non lo si sposta
    segna = time.time()
    time, sleep = staticmethod(lambda: _Orologio.segna), staticmethod(dormi)


cornice.time = _Orologio
chiedi("", "ferma")
B("nuova")
B("elementi")
r = B("clicca_elemento", nome="Gomma")
ver(r["ok"], "riparte anche se e' arrivata nello stesso scatto dell'orologio", r)
_Orologio.segna += 0.016
chiedi("", "ferma")
r = B("clicca_elemento", nome="Gomma")
ver(not r["ok"] and r.get("fermato"), "e un «Ferma» allo scatto dopo la ferma", r)
cornice.time = time
B("nuova")
r = A("clicca_elemento", nome="Invia")
ver(r.get("fermato"), "ma non fa ripartire quella che l'utente aveva fermato", r)

prova("il server non aspetta piu': il PC non agisce in ritardo")
da_capo("a", "b")
A("elementi")
t = time.time()
r = B("finestre", porta_davanti="Paint", entro=0.3)
ver(not r["ok"] and time.time() - t < 1 and S.davanti == 1, "il turno arrivato tardi non si usa", (r, time.time() - t))
S.utente(davanti=2)
mano.RIPOSO, posto.RIPOSO_JACK = 5, 5
t = time.time()
r = A("clicca_elemento", nome="Invia", entro=0.3)
ver(not r["ok"] and "sta usando il PC" in r["errore"] and time.time() - t < 1 and not S.fatti, "nemmeno se e' l'utente a non lasciare il mouse", (r, time.time() - t))
mano.RIPOSO, posto.RIPOSO_JACK = 0.15, 0.1

# ------------------------------------------------------------------ scrivere senza aver guardato
prova("scrivere con la finestra di Jack davanti")
da_capo("a")
S.davanti = 2
r = A("scrivi_testo", testo="ciao mamma")
ver(not r["ok"] and not S.fatti and "finestra di Jack" in r["errore"], "non scrive nella casella dove scrive l'utente", (r, S.fatti))
r = A("premi_tasti", tasti="win+d")
ver(r["ok"], "i tasti di tutto il PC si'", r)
r = A("elementi")
ver(r["ok"] and "ATTENZIONE" in r["testo"] and "Paint" in r["testo"], "e leggendo lo avverte", r)
da_capo("a")
r = A("scrivi_testo", testo="ciao")
ver(r["ok"], "con un altro programma davanti, come prima", r)

prova("la rotella col cursore su un'altra finestra")
da_capo("a")
S.fin[1]["zona"] = (0, 0, 600, 700)
A("elementi")
S.cursore = (1000, 300)
r = A("scorri", direzione="giu")
ver(r["ok"] and S.fatti[-1][-1] == (300, 350), "scorre la finestra della chat, non quella sotto il cursore", (r, S.fatti))

# ------------------------------------------------------------------ quello che il server chiede prima di mandare
prova("quale finestra tocchera' il prossimo gesto")
da_capo("a")
A("elementi")
S.utente(davanti=2)
r = A("finestra")
ver(r["ok"] and r["titolo"] == "(2) WhatsApp - Google Chrome" and r["id"] == 1, "la sua, non quella di Jack che l'utente ha davanti", r)
r = A("finestra", id=1, era="(2) WhatsApp - Google Chrome")
ver(r["aperta"] is True, "e' ancora aperta", r)
S.fin[7] = {"schede": [["Salva con nome", []]], "scheda": 0, "exe": "chrome.exe", "zona": (0, 0, 10, 10), "colore": 1, "di": 1}
S.davanti = 7
r = A("finestra", id=1, era="(2) WhatsApp - Google Chrome")
ver(r["aperta"] is True, "anche se davanti c'e' la sua finestrella per salvare", r)
del S.fin[1]
r = A("finestra", id=1, era="(2) WhatsApp - Google Chrome")
ver(r["aperta"] is False, "chiusa davvero", r)
r = chiedi("", "finestra")
ver(r["ok"] and r["titolo"] == "Salva con nome", "chi non dice la chat ha quella davanti, come prima", r)

# ------------------------------------------------------------------ chi non dice la chat (un Jack online di prima)
prova("senza sapere la chat, come prima")
da_capo("")
r = chiedi("", "elementi")
S.utente(davanti=2)
r = chiedi("", "clicca_elemento", numero=1)
ver(not r["ok"] and "sullo schermo" not in r["errore"] or r.get("cambiato"), "se l'utente e' intervenuto torna a guardare", r)
chiedi("", "elementi")
r = chiedi("", "clicca_elemento", nome="Impostazioni")
ver(r["ok"], "e poi clicca", r)

# ------------------------------------------------------------------ un altro Jack acceso sullo stesso PC
prova("un altro programma di Jack sullo stesso PC")
da_capo("a")
A("elementi")
altro = turno_schermo.Lucchetto()
ver(altro.prendi(), "(l'altro Jack prende lo schermo)")
t = time.time()
r = A("clicca_elemento", nome="Invia", attesa_turno=0.3)
ver(not r["ok"] and not S.fatti and 0.25 < time.time() - t < 1.5, "un gesto alla volta anche fra due programmi", (r, time.time() - t))
S.davanti, S.input = 3, adesso() + 30
dormi(0.06)
turno_schermo._scrivi({**turno_schermo._vuoto(), "n": 50, "ultimo": ["x9", "Riordina le foto"], "mio": S.input, "posto": [10, 10]})
altro.lascia()
t = time.time()
r = A("clicca_elemento", nome="Invia")
ver(r["ok"] and S.fatti[-1][1] == 1, "il suo tocco non e' dell'utente, e la finestra si ritrova", (r, S.fatti))
turno_schermo._scrivi({**turno_schermo._vuoto(), "chat": "x9", "nome": "Riordina le foto", "cosa": "Clicco", "adesso": True, "fino": time.time() + 50})
r = A("clicca_elemento", nome="Invia", attesa_turno=0.3)
ver(r["ok"], "un Jack morto a meta' di un gesto non blocca lo schermo", r)

# --- una finestra nera (una manutenzione di Windows) si apre da sola mentre Jack clicca: non e' il suo programma, e non glielo ruba (24/12/2026)
turno_schermo._scrivi(turno_schermo._vuoto())
da_capo("a")
PALESTRA = [{**voce("TabItem", "Iscritti", 60, 40), "si": True}, voce("TabItem", "Corsi", 160, 40), voce("TabItem", "Cassa", 260, 40), voce("Edit", "Cognome", 200, 90, ""), voce("Button", "Filtra", 400, 90)]
S.apri(7, "FitLago - Gestione palestra", PALESTRA, "fitlago.exe")
r = A("elementi")
ver("Corsi" in (r.get("testo") or ""), "(legge il programma della palestra)", r)


def si_apre_da_sola(titolo="C:\\Windows\\system32\\wsl.exe", classe="CASCADIA_HOSTING_WINDOW_CLASS", numero=8):
    nere[numero] = classe
    S.apri(numero, titolo, [voce("TabItem", titolo, 60, 20), voce("Button", "Close Tab", 100, 20)], "terminale.exe")


vera_da_sola = posto._da_sola
DEL_PROGRAMMA = set()   # le finestre nere aperte dal programma in cui Jack lavora, o da Jack: chi ha aperto chi lo dice Windows (posto._da_sola)
posto._da_sola = lambda davanti, p: davanti not in DEL_PROGRAMMA
clic_vero = Pg.click
Pg.click = lambda self, x, y, **k: si_apre_da_sola()   # il clic si perde: davanti adesso c'e' lei
r = A("clicca_elemento", nome="Corsi")
Pg.click = clic_vero
ver(r["ok"] and S.davanti == 7 and ("lasciata dietro" in r["testo"] or "fatto senza" in r["testo"]) and "Close Tab" not in r["testo"], "la finestra nera resta dietro, e si legge il suo programma", (S.davanti, r))
si_apre_da_sola(numero=9)
r = A("clicca_elemento", nome="Filtra")
ver(r["ok"] and S.fatti[-1][1] == 7, "se si apre fra un gesto e l'altro, il clic va lo stesso nel suo programma", (S.fatti[-1:], r))
S.apri(10, "Conferma", [voce("Text", "Vuoi salvare?", 300, 200), voce("Button", "Sì", 300, 260)], "fitlago.exe")
r = A("elementi")
ver("Vuoi salvare?" in (r.get("testo") or "") and S.davanti == 10, "una finestra che non e' nera resta davanti: puo' essere una domanda del programma", r)

S.davanti = 7
A("elementi")
si_apre_da_sola(numero=11)
r = A("elementi")
ver("Corsi" in (r.get("testo") or "") and "Close Tab" not in r["testo"] and S.davanti == 7, "nemmeno quando legge: la finestra nera resta dietro", (S.davanti, r))
S.davanti = 11
S.utente()
r = A("elementi")
ver("Close Tab" in (r.get("testo") or ""), "se l'ha messa davanti l'utente si legge quella", r)

# --- «Filtra» apre un .bat che fa una domanda: resta davanti e si legge. Prima finiva dietro, e «il clic non ha fatto niente» lo faceva premere due volte (24/12/2026)
S.davanti, S.input = 7, 0
da_capo("a")
S.apri(7, "FitLago - Gestione palestra", PALESTRA, "fitlago.exe")
A("elementi")


def apre_un_bat(self, x, y, **k):
    clic_vero(self, x, y, **k)
    DEL_PROGRAMMA.add(12)
    nere[12] = "ConsoleWindowClass"
    S.apri(12, "Backup", [voce("Text", "Sovrascrivere la copia di ieri? (S/N)", 100, 100), voce("Button", "Chiudi", 1200, 10)], "cmd.exe")


Pg.click = apre_un_bat
r = A("clicca_elemento", nome="Filtra")
Pg.click = clic_vero
ver(r["ok"] and S.davanti == 12 and "(S/N)" in r["testo"] and "dietro" not in r["testo"] and "SENZA EFFETTO" not in r["testo"], "la finestra nera aperta dal programma e' il risultato del clic", (S.davanti, r))
padri = {50: (4, "gestionale.exe"), 60: (50, "cmd.exe"), 4: (1, "explorer.exe"), 70: (80, "wsl.exe"), 80: (2, "svchost.exe"), 90: (81, "windowsterminal.exe"), 81: (2, "svchost.exe"), 91: (60, "conhost.exe"), 92: (70, "conhost.exe"),
         99: (98, "cmd.exe")}
nati = {**dict.fromkeys(padri, 100.0), 91: 200.0, 92: 200.0}
cercato = lambda pid, nascosti=(): _vera_da_sola(pid, nascosti)  # noqa: E731


def _vera_da_sola(pid, nascosti):
    p = posto.Posto(7, "Gestionale")
    p.quando = 199.0
    da = {n: getattr(posto, n) for n in ("_processo", "_albero", "_nato")}
    posto._processo, posto._albero, posto._nato = (lambda h: 50 if h == 7 else pid), (lambda: {k: v for k, v in padri.items() if k not in nascosti}), (lambda n: nati.get(n, 0.0))
    try:
        return vera_da_sola(8, p)
    finally:
        for n, v in da.items():
            setattr(posto, n, v)


ver(cercato(70), "chi ha aperto chi: da un servizio di Windows, e' venuta da sola")
ver(not cercato(60) and not cercato(99), "dal programma in cui si lavora, o non si sa da chi: no")
ver(cercato(90, {91}) and not cercato(90, {92}) and not cercato(90) and not cercato(90, {91, 92}), "nel Terminale di Windows: conta chi ha fatto nascere la finestra")
foto_ = []
_un_attimo = posto._albero
padri_veri, padri_dopo = dict(padri), {k: v for k, v in padri.items() if k != 91}   # il comando del programma (91) e' durato un attimo, la finestra nera di Windows (92) c'e' ancora


class Passa(dict):
    def items(self):
        foto_.append(1)
        return (padri_veri if len(foto_) == 1 else padri_dopo).items()


padri = Passa(padri_veri)
ver(cercato(90) and len(foto_) == 2, "un altro programma lancia un comando in quel momento: si riguarda un attimo dopo, e conta la finestra che e' ancora li'", foto_)
padri = padri_veri

# --- «apri il prompt dei comandi»: l'ha chiesta l'utente, resta davanti
da_capo("a")
S.apri(7, "FitLago - Gestione palestra", PALESTRA, "fitlago.exe")
A("elementi")
import app.dove_app as _dove  # noqa: E402
tenuti = {(m, n): getattr(m, n, None) for m, n in ((pc_schermo, "finestra_davanti"), (pc_schermo, "_finestre_di_adesso"), (pc_schermo.os, "startfile"), (_dove, "trova_app"), (_dove, "gia_aperta"), (_dove, "vai"))}
pc_schermo.finestra_davanti, pc_schermo._finestre_di_adesso = (lambda: S.titolo(S.davanti)), (lambda: {n: S.titolo(n) for n in S.fin})
_dove.trova_app, _dove.gia_aperta, _dove.vai = (lambda *_a, **_k: None), (lambda *_a, **_k: None), (lambda *_a, **_k: None)
pc_schermo.os.startfile = lambda _p: si_apre_da_sola("Prompt dei comandi", "ConsoleWindowClass", 13)
r = A("apri", cosa="cmd", comando_ok=True)
ver(r["ok"] and S.davanti == 13 and "dietro" not in r["testo"], "e non si dice che si e' aperta da sola", (S.davanti, r))
for (m, n), v in tenuti.items():
    delattr(m, n) if v is None else setattr(m, n, v)
S.apri(10, "Conferma", [voce("Text", "Vuoi salvare?", 300, 200)], "fitlago.exe")

# --- «apri Corsi»: non e' un programma, e' una scheda della finestra che ha davanti
del S.fin[10]
S.davanti, S.input = 7, 0
A("elementi")
from app import dove_app  # noqa: E402
veri = {(m, n): getattr(m, n, None) for m, n in ((pc_schermo, "finestra_davanti"), (pc_schermo.os, "startfile"), (dove_app, "trova_app"), (dove_app, "gia_aperta"), (dove_app, "vai"))}


def non_c_e(cosa, *_a):
    raise FileNotFoundError(2, "non trovato", cosa)


pc_schermo.finestra_davanti, pc_schermo.os.startfile = (lambda: "FitLago - Gestione palestra"), non_c_e   # «Corsi» come programma non c'e' su nessun computer
dove_app.trova_app, dove_app.gia_aperta, dove_app.vai = (lambda *_a, **_k: None), (lambda *_a, **_k: None), (lambda *_a, **_k: None)
r = A("apri", cosa="Corsi")
ver(r["ok"] and S.fatti[-1][0] == "clic" and abs(S.fatti[-1][3] - 160) <= 25, "«apri Corsi» clicca la scheda Corsi", (S.fatti[-1:], r))
for (m, n), v in veri.items():
    delattr(m, n) if v is None else setattr(m, n, v)
pc_chiudi._classe = classe_vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
