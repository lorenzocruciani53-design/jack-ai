"""I pulsanti fatti solo di un disegno (app/icone.py): ci si passa sopra col mouse, si legge il suggerimento, e da li' in poi hanno un nome. Schermo, mouse e suggerimenti sono finti."""
import os
import pathlib
import random
import sys
import tempfile
import time
from types import SimpleNamespace as N

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
for nome in list(os.environ):
    if "SUPABASE" in nome or nome.endswith(("_KEY", "_TOKEN")):
        os.environ[nome] = ""
os.environ.update(SECRET_KEY="prova", DATI_LOCALI="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from PIL import Image, ImageDraw  # noqa: E402

from app import a_vista, elementi, foto, icone, insieme, mano, menu, pc_guardia, pc_schermo as S, pc_testo, posto, riscontro  # noqa: E402

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else f"  -> {str(extra)[:900]}")
    ok &= bool(c)


def errore(che, *a, **k):
    try:
        return "", che(*a, **k)
    except Exception as exc:  # noqa: BLE001
        return str(exc), None


# ------------------------------------------------------------------ un programma finto: la barra fatta di icone, una tabella sotto
FINESTRA = (100, 50, 1000, 650)
NOMI = ["Nuovo cliente (Ins)", "Modifica cliente", "Elimina cliente\nToglie il cliente scelto", "Stampa scheda", "Esporta in Excel...", "Agenda", "Impostazioni", "Guida (F1)"]
POS, CLIC, MOSSE, MODO = [(0, 0)], [], [], ["finestrella"]


def disegno(d, i, x, y, l=20, colore=None):
    """Otto disegni diversi, come quelli di una barra vera."""
    c = colore or [(20, 90, 200), (40, 140, 60), (200, 40, 40), (90, 90, 90), (20, 130, 60), (200, 120, 10), (110, 60, 160), (0, 120, 160)][i % 8]
    if i % 8 == 0:
        d.rectangle((x + 8, y + 2, x + 12, y + 18), fill=c), d.rectangle((x + 2, y + 8, x + 18, y + 12), fill=c)
    elif i % 8 == 1:
        d.line((x + 3, y + 17, x + 17, y + 3), fill=c, width=4)
    elif i % 8 == 2:
        d.line((x + 3, y + 3, x + 17, y + 17), fill=c, width=3), d.line((x + 3, y + 17, x + 17, y + 3), fill=c, width=3)
    elif i % 8 == 3:
        d.rectangle((x + 2, y + 7, x + 18, y + 15), fill=c), d.rectangle((x + 5, y + 2, x + 15, y + 6), outline=c)
    elif i % 8 == 4:
        d.rectangle((x + 2, y + 2, x + 18, y + 18), outline=c, width=2), d.line((x + 2, y + 10, x + 18, y + 10), fill=c, width=2), d.line((x + 10, y + 2, x + 10, y + 18), fill=c, width=2)
    elif i % 8 == 5:
        d.rectangle((x + 2, y + 4, x + 18, y + 18), outline=c, width=2), d.rectangle((x + 2, y + 4, x + 18, y + 8), fill=c)
    elif i % 8 == 6:
        d.ellipse((x + 2, y + 2, x + 18, y + 18), outline=c, width=5)
    else:
        d.ellipse((x + 2, y + 2, x + 18, y + 18), fill=c), d.rectangle((x + 9, y + 5, x + 11, y + 14), fill=(255, 255, 255))


def posto_di(i, sposta=0):
    x = FINESTRA[0] + 14 + i * 34 + sposta
    return (x, FINESTRA[1] + 44, x + 28, FINESTRA[1] + 72)


SPOSTA, SENZA, SOPRA = [0], [], []


def schermo():
    img = Image.new("RGB", (1200, 760), (60, 90, 120))
    d = ImageDraw.Draw(img)
    d.rectangle(FINESTRA, fill=(240, 240, 240))
    d.rectangle((FINESTRA[0], FINESTRA[1], FINESTRA[2], FINESTRA[1] + 30), fill=(255, 255, 255))
    for i in range(8):
        z = posto_di(i, SPOSTA[0])
        if z[0] <= POS[0][0] <= z[2] and z[1] <= POS[0][1] <= z[3]:
            d.rectangle(z, fill=(205, 228, 247), outline=(120, 170, 220))
            if MODO[0] == "disegnato" and i not in SENZA:
                d.rectangle((POS[0][0] + 8, POS[0][1] + 22, POS[0][0] + 170, POS[0][1] + 42), fill=(255, 255, 225), outline=(0, 0, 0))
                SOPRA[:] = [i]
            if MODO[0] == "in fondo" and i not in SENZA:
                d.rectangle((FINESTRA[0] + 6, FINESTRA[3] - 20, FINESTRA[0] + 180, FINESTRA[3] - 8), fill=(30, 30, 30))
                SOPRA[:] = [i]
        disegno(d, i, z[0] + 4, z[1] + 4)
    return img


def prendi(x, y, w, h):
    return schermo().crop((x, y, x + w, y + h))


def finestrelle():
    fisse = {77: ("Orologio", 1100, 700, 1180, 740)}
    if MODO[0] != "finestrella":
        return fisse
    for i in range(8):
        z = posto_di(i, SPOSTA[0])
        if z[0] <= POS[0][0] <= z[2] and z[1] <= POS[0][1] <= z[3] and i not in SENZA:
            return {**fisse, 500: ("tooltips_class32", POS[0][0] + 6, POS[0][1] + 20, POS[0][0] + 146, POS[0][1] + 40)}
    return fisse


def dice(h, _classe, _zona):
    return next((NOMI[i] for i in range(8) if posto_di(i, SPOSTA[0])[0] <= POS[0][0] <= posto_di(i, SPOSTA[0])[2]), "") if h == 500 else "12:40"


def vai(x, y, _durata):
    POS[0] = (x, y)
    MOSSE.append((x, y))
    return True


foto.prendi, icone._finestrelle, icone._dice, mano.vai = prendi, finestrelle, dice, vai
LEGGE = icone._scritto
icone._scritto, icone._detto_li = (lambda img: NOMI[SOPRA[0]] if SOPRA else ""), (lambda x, y: "")
mano.toccato, mano.mio, mano._cursore = (lambda: False), (lambda *a, **k: None), (lambda: POS[0])


def da_capo():
    """Un programma mai visto: niente icone gia' guardate, mouse lontano."""
    icone._NOTE.clear(), icone._MUTI.clear(), CLIC.clear(), MOSSE.clear(), SOPRA.clear()
    POS[0] = (0, 0)
    riscontro.visto(finestra())


elementi._fermato = lambda: False
posto._zona, posto._davanti = (lambda h: FINESTRA), (lambda: 100)
icone.PRIMA_VOLTA, icone.DOPO = 0.9, 0.6


def voce(nome, tipo, z, **altro):
    return {"n": nome, "t": tipo, "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": "", "c": False, "s": "", **altro}


DICE = [True]


def finestra(dietro=False):
    voci = [voce("Cerca", "Edit", (700, 90, 900, 112)), voce("Rossi Anna", "DataItem", (110, 200, 900, 220)), voce("", "Button", (980, 52, 998, 70), cornice="chiudi")]
    if DICE[0]:
        voci += [voce("", "Button", posto_di(i, SPOSTA[0])) for i in range(8)]
    return icone.nomina({"finestra": "Clienti", "hwnd": 100, "elementi": voci, "tick": 0, "app": "gestione.exe"}, dietro)


elementi._interroga = lambda **k: finestra()
menu._voci_windows = lambda *a: []
menu.voci = lambda *a, **k: []
a_vista.aggiungi = lambda dati: dati
pc_testo.righe = lambda img, ingrandisci=2.0: []

# ------------------------------------------------------------------ quali sono, e i loro nomi
dati = finestra()
ver(len(icone.senza_nome(dati)) == 8, "le otto icone si', la x della finestra no", len(icone.senza_nome(dati)))
for testo, atteso in (("Salva (Ctrl+S)\nSalva il documento", ("Salva", "Ctrl+S, Salva il documento")), ("Elimina cliente", ("Elimina cliente", "")), ("Esporta in Excel...", ("Esporta in Excel", "")),
                      ("", ("", "")), (None, ("", "")), ("12", ("", "")), ("Nuovo [Ins]:", ("Nuovo", "Ins"))):
    ver(icone.pulito(testo) == atteso, f"nome pulito di {str(testo)[:30]!r}", icone.pulito(testo))
for nome, voluto, si in (("Salva", "salva", True), ("Nuovo cliente", "cliente", True), ("Save", "Salva", True), ("Nuovo cliente", "Nuovo fornitore", False), ("", "Salva", False), ("Salva", "", False), ("Stampa scheda", "Stampa", True),
                         ("Risalvataggio", "salva", False)):
    ver(icone.e_quella(nome, voluto) is si, f"«{nome}» per chi cerca «{voluto}»: {'si' if si else 'no'}")
forme = [icone.impronta(schermo().crop(posto_di(i))) for i in range(8)]
ver(all(icone._uguali(a, b) == (i == j) for i, a in enumerate(forme) for j, b in enumerate(forme)), "otto disegni diversi si distinguono", [(i, j) for i, a in enumerate(forme) for j, b in enumerate(forme) if icone._uguali(a, b) != (i == j)])

# ------------------------------------------------------------------ l'elenco lo dice, e il clic per nome ci arriva
testo, _ = elementi.leggi()
ver("Ci sono 8 pulsanti fatti solo di un disegno" in testo and "pc_clicca_elemento" in testo, "nell'elenco c'e' scritto che ci sono icone senza nome", testo)
ver("solo di un disegno" not in elementi.leggi()[0], "una volta per richiesta")
icone.da_capo(insieme.chat_adesso() or "")
ver("solo di un disegno" in elementi.leggi()[0], "a una richiesta nuova si ridice")

S._pg = lambda failsafe=True: N(click=lambda x, y, **k: CLIC.append((x, y)), press=lambda *a: None)
S._dopo, S._si_lascia_usare, S._scritta = (lambda p: ""), (lambda h: None), (lambda *a, **k: None)
posto.pronto, posto.scoperto, posto._sotto = (lambda *a, **k: None), (lambda *a, **k: None), (lambda x, y: 100)
S._su_uno_schermo = lambda x, y: True
S._coperto_da_una_tendina = lambda e, x, y: False
pc_guardia.clicca = pc_guardia.premi = lambda *a, **k: None
riscontro.prima, riscontro.posa = (lambda *a, **k: None), (lambda *a, **k: None)
centro = lambda i: ((posto_di(i, SPOSTA[0])[0] + posto_di(i, SPOSTA[0])[2]) // 2, (posto_di(i, SPOSTA[0])[1] + posto_di(i, SPOSTA[0])[3]) // 2)  # noqa: E731
riscontro.visto(finestra())
t0 = time.time()
no, si = errore(S.clicca_elemento, {"nome": "Stampa scheda"})
ver(not no and CLIC == [centro(3)] and len(MOSSE) <= 6, "«Stampa scheda» non era in elenco: ci passa sopra, la trova e la clicca, senza guardare le altre", (no, CLIC, MOSSE))
print(f"     {time.time() - t0:.1f} secondi")
CLIC.clear(), MOSSE.clear()
no, si = errore(S.clicca_elemento, {"nome": "Stampa scheda"})
ver(not no and CLIC == [centro(3)] and len(MOSSE) == 1, "la seconda volta ci va dritto", (no, CLIC, MOSSE))
CLIC.clear(), MOSSE.clear()
no, si = errore(S.clicca_elemento, {"nome": "Nuovo fornitore"})
ver(not CLIC and all(f"«{icone.pulito(n)[0]}»" in no for n in NOMI) and "se no «Nuovo fornitore» qui non c'e'" in no, "quello che non c'e' non si clicca: dice che cosa ha letto su tutte", (no, CLIC))
n = len(MOSSE)
MOSSE.clear()
no, si = errore(S.clicca_elemento, {"nome": "Nuovo fornitore"})
ver(not MOSSE and "Nuovo cliente" in no and 4 <= n <= 8, "e richiesto un'altra volta non rifa' il giro", (n, MOSSE))
testo, _ = elementi.leggi()
ver("pulsante: Nuovo cliente [= Ins]" in testo and "pulsante: Elimina cliente [= Toglie il cliente scelto]" in testo and "solo di un disegno" not in testo, "da adesso sono in elenco col loro nome", testo)
ver("pulsante: Guida" in elementi.leggi("guida")[0], "e si trovano anche cercandole")

# ------------------------------------------------------------------ la barra si sposta, la finestra sta dietro, un'altra icona uguale
SPOSTA[0] = 90
ver({e["n"] for e in finestra()["elementi"]} >= {"Nuovo cliente", "Agenda", "Guida"}, "spostate piu' in la' si riconoscono dal disegno", [e["n"] for e in finestra()["elementi"]])
SPOSTA[0] = 0
ver({e["n"] for e in finestra(dietro=True)["elementi"]} >= {"Nuovo cliente", "Agenda"}, "con la finestra dietro, dal posto")
prima = FINESTRA
FINESTRA = (100, 50, 1100, 700)
ver("Agenda" not in {e["n"] for e in finestra(dietro=True)["elementi"]} and "Agenda" in {e["n"] for e in finestra()["elementi"]}, "dietro e di un'altra misura: non si indovina; davanti si'")
FINESTRA = prima

# ------------------------------------------------------------------ gli altri due modi di dirlo, e i programmi che non dicono niente
for modo, nome in (("disegnato", "il suggerimento disegnato dentro alla finestra"), ("in fondo", "la spiegazione nella riga in fondo")):
    MODO[0] = modo
    da_capo()
    no, si = errore(S.clicca_elemento, {"nome": "Modifica cliente"})
    ver(not no and CLIC == [centro(1)], nome, (no, CLIC, MOSSE))
MODO[0] = "finestrella"
da_capo()
SENZA[:] = range(8)
t0 = time.time()
no, si = errore(S.clicca_elemento, {"nome": "Agenda"})
ver(not CLIC and len([m for m in MOSSE if m[1] == centro(0)[1]]) == icone.MUTE and "Ho passato il mouse" not in no and time.time() - t0 < 6, "un programma senza suggerimenti: dopo quattro smette", (no, MOSSE))
MOSSE.clear()
errore(S.clicca_elemento, {"nome": "Agenda"})
ver(not MOSSE, "e per un po' non ci riprova", MOSSE)
SENZA[:] = (1, 2, 5)
da_capo()
no, si = errore(S.clicca_elemento, {"nome": "Impostazioni"})
ver(not no and CLIC == [centro(6)], "qualcuna muta in mezzo alle altre: va avanti", (no, MOSSE))
SENZA.clear()

# --- le icone che il programma disegna da solo: non le dice, si vedono
DICE[0] = False
da_capo()
viste = icone.disegnate(schermo().crop(FINESTRA))
ver(len(viste) == 8 and all(any(abs(v[0] + FINESTRA[0] - posto_di(i)[0] - 4) <= 6 for v in viste) for i in range(8)), "le otto icone si trovano nell'immagine", viste)
no, si = errore(S.clicca_elemento, {"nome": "Esporta in Excel"})
ver(not no and len(CLIC) == 1 and max(abs(a - b) for a, b in zip(CLIC[0], centro(4))) <= 4, "e si cliccano per nome", (no, CLIC, MOSSE))
ver("pulsante: Esporta in Excel" in elementi.leggi()[0], "da adesso sono in elenco anche loro", elementi.leggi()[0])
DICE[0] = True

# ------------------------------------------------------------------ quello che si e' visto coi programmi veri (25/12/2026)
# il mouse resta fermo su un'icona: il suo suggerimento scritto nella riga in fondo sembrava una cosa da cliccare, e Jack ci cliccava sopra senza effetto
MODO[0] = "in fondo"
VERA = finestra


def con_la_riga():
    nomina, icone.nomina = icone.nomina, lambda d, dietro=False: d   # come le dice il programma: i nomi si mettono dopo
    d = VERA()
    icone.nomina = nomina
    su = next((i for i in range(8) if posto_di(i)[0] <= POS[0][0] <= posto_di(i)[2] and posto_di(i)[1] <= POS[0][1] <= posto_di(i)[3]), None)
    return {**d, "elementi": [*d["elementi"], voce(icone.pulito(NOMI[su])[0] if su is not None else "Pronto", "Text", (108, 632, 300, 646))]} if su not in SENZA else d


elementi._interroga = lambda **k: icone.nomina(con_la_riga())
for dice in (True, False):
    DICE[0] = dice
    da_capo()
    POS[0] = centro(5)   # per caso, e' proprio quella che cerca
    riscontro.visto(con_la_riga())
    no, si = errore(S.clicca_elemento, {"nome": "Agenda"})
    ver(not no and len(CLIC) == 1 and max(abs(a - b) for a, b in zip(CLIC[0], centro(5))) <= 4, f"«Agenda» si legge nella riga in fondo perche' il mouse e' li': si clicca l'icona, non la riga ({'le icone le dice' if dice else 'disegnate'})", (no, CLIC, MOSSE))
    POS[0] = centro(5)
    quali = [(e["t"], e["n"]) for e in elementi._interroga()["elementi"] if e["n"] == "Agenda"]
    ver(quali == [("Button", "Agenda")], "e col mouse li' sopra in elenco ce n'e' una sola", quali)
elementi._interroga = lambda **k: finestra()
MODO[0], DICE[0] = "finestrella", True

# due programmi diversi fatti con Python: i nomi del primo non finiscono sulle icone del secondo
da_capo()
primo = {"finestra": "Cassa del bar", "hwnd": 100, "app": "pythonw", "tick": 0}
icone.scopri("", {**primo, "elementi": [voce("", "Button", posto_di(i)) for i in range(8)]})
POS[0] = centro(3)
nomi_di = lambda d: [e["n"] for e in icone.nomina({**d, "elementi": [voce("", "Button", posto_di(i)) for i in range(8)]})["elementi"]]  # noqa: E731
ver(nomi_di(primo)[3] == "Stampa scheda" and set(nomi_di({**primo, "finestra": "Magazzino"})) == {""}, "due programmi in Python: ognuno coi suoi nomi", (nomi_di(primo), nomi_di({**primo, "finestra": "Magazzino"})))
ver(icone._chi({"app": "gestione.exe", "finestra": "Fattura 12"}) == icone._chi({"app": "gestione.exe", "finestra": "Clienti"}), "un programma col suo nome e' sempre lui, qualunque cosa dica il titolo")
ver(icone._chi({"app": "chrome", "finestra": "Posta (3) - Gmail - Google Chrome"}) == "chrome|gmail", "un sito e' un programma a parte", icone._chi({"app": "chrome", "finestra": "Posta (3) - Gmail - Google Chrome"}))
# la barra cambia disegni (un'altra pagina dello stesso programma): il mouse sopra non basta per dire che e' quella di prima
vero_disegno, POS[0] = disegno, centro(2)
disegno = lambda d, i, x, y, l=20, colore=None: d.polygon([(x + 10, y + 1), (x + 19, y + 10 + i % 3), (x + 1 + i, y + 19)], outline=(30, 60, 90))  # noqa: E731
ver(set(nomi_di(primo)) == {""}, "stesso posto, mouse sopra, un altro disegno: non e' quella", nomi_di(primo))
disegno = vero_disegno

# un nome letto che nell'elenco non torna: un giro solo, e poi si dice
da_capo()
giri = []
scopri, icone.scopri = icone.scopri, lambda *a, **k: (giri.append(1), (True, ["Agenda"]))[1]
no, si = errore(S.clicca_elemento, {"nome": "Agenda"})
ver(no and len(giri) == 1 and not CLIC, "trovata e poi sparita: non ci riprova all'infinito", (no[:200], len(giri)))
icone.scopri = scopri

# i nomi messi dalla fabbrica non sono nomi
for codice, atteso in (("QApplication.MainWindow.QToolBar.QToolButton", ""), ("toolStripButton3", ""), ("TSpeedButton", ""), ("pictureBox2", ""), ("btnSalvaTutto", "Salva Tutto"), ("SaveButton", "Save"), ("Quit", "Quit"), ("menuButton", "menu"), ("menuButton3", ""),
                       *((c, "") for c in ("simpleButton3", "barButtonItem7", "metroButton2", "guna2Button4", "kryptonButton1", "materialButton2", "radButton5", "ultraButton1", "gunaImageButton1", "bunifuButton2", "xamButton1", "roundedButton2", "navBarItem4", "ribbonButton2", "UserControl3",
                                           "toolbarButton_5", "mat-button-7", "IDC_BUTTON5", "PART_Button", "buttonEx1", "ucToolbar1")),
                       ("tsbElimina", "Elimina"), ("tsb_Stampa", "Stampa"), ("sbtnSave", "Save"), ("lnkAiuto", "Aiuto"), ("ctl00_btnSalva", "Salva"), ("ID_FILE_SAVE", "FILE SAVE"), ("PART_CloseButton", "Close"), ("Btn_New", "New"), ("eliminaButton2", "elimina"), ("btnStampaElenco", "Stampa Elenco"),
                       ("Buttonhole", "Buttonhole"), ("Iconografia", "Iconografia"), ("toolbox_apri", "toolbox apri"), ("Cmdr", "Cmdr"), ("picnic", "picnic")):
    ver(elementi._nome_nascosto("", codice) == atteso, f"«{codice}»: {atteso or 'senza nome'}", elementi._nome_nascosto("", codice))

# disegni sottili, tutti dello stesso colore: si distinguono, e col mouse sopra (o in negativo) sono ancora loro
def sottile(k, fondo=(240, 240, 240), penna=(40, 60, 90)):
    q = Image.new("RGB", (32, 32), fondo)
    w = ImageDraw.Draw(q)
    [lambda: [w.line((7, y, 25, y), fill=penna) for y in (9, 14, 19, 24)], lambda: [w.line((x, y, 32 - x, y), fill=penna) for x, y in ((7, 9), (11, 14), (7, 19), (11, 24))], lambda: w.rectangle((8, 7, 24, 25), outline=penna),
     lambda: (w.rectangle((8, 7, 24, 25), outline=penna), w.line((12, 12, 20, 12), fill=penna)), lambda: w.ellipse((8, 8, 24, 24), outline=penna), lambda: (w.line((16, 7, 16, 25), fill=penna), w.line((10, 19, 16, 25), fill=penna), w.line((22, 19, 16, 25), fill=penna)),
     lambda: (w.line((16, 7, 16, 25), fill=penna), w.line((10, 13, 16, 7), fill=penna), w.line((22, 13, 16, 7), fill=penna))][k]()
    return icone.impronta(q)


sottili = [sottile(k) for k in range(7)]
ver(all(icone._uguali(a, b) == (i == j) for i, a in enumerate(sottili) for j, b in enumerate(sottili)), "sette disegni fatti di righe sottili si distinguono", [(i, j) for i, a in enumerate(sottili) for j, b in enumerate(sottili) if icone._uguali(a, b) != (i == j)])
ver(all(icone._somiglia(sottili[k], sottile(k, *c)) for k in range(7) for c in (((205, 228, 247),), ((0, 120, 215), (255, 255, 255)), ((60, 60, 60), (240, 240, 240)), ((240, 240, 240), (170, 170, 170)))), "accesi, in negativo o grigi hanno la stessa forma")
ver(icone.impronta(Image.new("RGB", (32, 32), (240, 240, 240))) == () and not icone._uguali((), ()), "dove non c'e' disegnato niente non c'e' un'icona")

# --- foto, testo, righe di una tabella: non sono icone
random.seed(4)
img = Image.new("RGB", (900, 600), (255, 255, 255))
d = ImageDraw.Draw(img)
for _ in range(400):
    x, y = random.randrange(100, 800), random.randrange(60, 560)
    d.ellipse((x, y, x + 60, y + 60), fill=tuple(random.randrange(256) for _ in range(3)))
ver(len(icone.disegnate(img)) <= 3, "una foto non e' una barra di icone", icone.disegnate(img))
ver(icone.disegnate(Image.new("RGB", (900, 600), (240, 240, 240))) == [], "una finestra vuota")
img = Image.new("RGB", (900, 600), (255, 255, 255))
d = ImageDraw.Draw(img)
disegno(d, 0, 20, 20), disegno(d, 1, 700, 300)
ver(icone.disegnate(img) == [], "due disegni sparsi", icone.disegnate(img))
img = Image.new("RGB", (1920, 1080), (245, 245, 245))
d = ImageDraw.Draw(img)
for i in range(30):
    disegno(d, i, 12 + i * 32, 40), disegno(d, i, 14, 100 + i * 32)
t0 = time.process_time()
viste = icone.disegnate(img)
ver(len(viste) == icone.MASSIMO and time.process_time() - t0 < 1.5, "uno schermo intero pieno di icone: veloce", (len(viste), time.process_time() - t0))
viste = icone.disegnate(img, coperte=[(0, 30, 1920, 70)])
ver(viste and all(v[1] >= 90 for v in viste), "quelle che hanno gia' un nome non si contano", viste[:4])

# --- i programmi in Java: una cornice attorno a ogni pulsante, attaccate una all'altra, e un rettangolo dentro a quello scelto
img = Image.new("RGB", (760, 460), (238, 238, 238))
d = ImageDraw.Draw(img)
d.rectangle((0, 0, 759, 30), fill=(255, 255, 255)), d.line((0, 82, 759, 82), fill=(120, 130, 150))
for i in range(6):
    d.rectangle((2 + i * 44, 33, 45 + i * 44, 77), outline=(122, 138, 153)), d.rectangle((3 + i * 44, 34, 46 + i * 44, 78), outline=(255, 255, 255))
    disegno(d, i, 14 + i * 44, 45)
d.rectangle((8, 39, 40, 71), outline=(170, 180, 200))
viste = icone.disegnate(img)
ver(len(viste) == 6 and all(any(q[0] <= 24 + i * 44 <= q[2] and q[1] <= 55 <= q[3] for q in viste) for i in range(6)), "le icone dentro a una cornice si trovano una per una", viste)

note = [viste[0], viste[1], viste[2], viste[3]]
rimaste = icone.disegnate(img, coperte=note)
ver(len(rimaste) == 2 and not any(q in note for q in rimaste), "di sei, quattro hanno gia' un nome: le altre due si guardano lo stesso", rimaste)

# --- la riga in fondo cambia solo in parte: si legge tutta la scritta, non le lettere cambiate
prima, dopo = (Image.new("RGB", (760, 460), (240, 240, 240)) for _ in range(2))
ImageDraw.Draw(prima).rectangle((6, 440, 46, 450), fill=(20, 20, 20))
d = ImageDraw.Draw(dopo)
for x in range(6, 106, 10):
    d.rectangle((x, 440, x + 6, 450), fill=(20, 20, 20))
lette = []
icone._scritto, tieni = (lambda img: lette.append(img.size) or "Salva tutto"), icone._scritto
ver(icone._cambiato(prima, dopo, (100, 32, 130, 58), (0, 0, 760, 460)) == "Salva tutto" and lette and lette[0][0] >= 100, "la scritta in fondo si legge dall'inizio", lette)
icone._detto_li = lambda x, y: "Apri scheda"
ver(icone._cambiato(prima, dopo, (100, 32, 130, 58), (0, 0, 760, 460)) == "Apri scheda" and len(lette) == 1, "se la dice il programma non si guarda l'immagine", lette)
icone._scritto, icone._detto_li = tieni, lambda x, y: ""
fatte = []
pc_testo.righe, tieni = (lambda img, quanto=2.0: fatte.append((img.size, quanto)) or ([("Salva tutto", 0, 0, 60, 12)] if quanto == 2.0 else [])), pc_testo.righe
ver(LEGGE(Image.new("RGB", (70, 14), (240, 240, 240))) == "Salva tutto" and [q for _s, q in fatte] == [3.0, 2.0] and fatte[0][0] == (94, 38), "una scritta che non si legge si riprova a un'altra grandezza, con un po' di vuoto intorno", fatte)
colori = []
pc_testo.righe = lambda img, quanto=2.0: colori.append(img.getpixel((2, 2))) or [({3.0: "ect•na", 2.0: "tam n b c", 4.0: "Cestina"}[quanto], 0, 0, 60, 12)]
scritta = Image.new("RGB", (62, 18), (255, 255, 225))
ImageDraw.Draw(scritta).rectangle((0, 0, 61, 17), outline=(0, 0, 0))
ver(LEGGE(scritta) == "Cestina" and set(colori) == {(255, 255, 225)}, "se quello che si legge non e' una parola si riprova; il vuoto intorno e' del colore del fondo, non della cornice", (LEGGE(scritta), colori))
ver(not any(map(icone._illeggibile, ("Salva tutto", "Vai a…", "Taglia (Ctrl+X)", "R&D", "Zoom 100%", "Дальше", "C# e F#", "A capo e giustifica", "Nuovo «modello»", "保存"))), "le scritte vere passano tutte")
pc_testo.righe = tieni

# --- una lettera persa dal lettore non e' un altro pulsante; una finale diversa si'
ver(icone._quasi("Salva tuto", "salva tutto") and icone._quasi("Anulla", "Annulla") and icone._quasi("Stampa  elennco", "stampa elenco"), "«Salva tuto» e' «Salva tutto»")
ver(not any(icone._quasi(a, b) for a, b in (("Cliente", "Clienti"), ("Order", "Orders"), ("Carico", "Scarico"), ("Salva", "Salva"), ("Nuovo", "Nuova"), ("Apri", "Aprile"), ("Salva tutto", "Salva"), ("", "Salva"), ("Conto 1", "Conto 12"))),
    "«Cliente» e «Clienti», «Carico» e «Scarico» restano due cose")

# --- una rimasta muta fra le altre si riguarda una volta sola
da_capo()
SENZA[:] = [3]
icone.scopri("", finestra())
ver("Stampa scheda" not in icone.nomi(icone._chi(finestra())) and len(icone.nomi(icone._chi(finestra()))) >= 6, "una non ha detto niente", icone.nomi(icone._chi(finestra())))
SENZA.clear(), MOSSE.clear()
trovata, letti = icone.scopri("Stampa scheda", finestra())
ver(trovata and "Stampa scheda" in letti, "quando serve la si riguarda", letti)
da_capo()
SENZA[:] = [3]
icone.scopri("", finestra()), icone.scopri("Stampa scheda", finestra())
MOSSE.clear()
icone.scopri("Stampa scheda", finestra())
ver(not any(posto_di(3)[0] <= x <= posto_di(3)[2] and posto_di(3)[1] <= y <= posto_di(3)[3] for x, y in MOSSE), "ma non all'infinito", MOSSE)
SENZA.clear()

# --- il suggerimento con lo stesso titolo della finestra non e' una finestra
from app import dove_app  # noqa: E402
if os.name == "nt":
    import ctypes
    vero = ctypes.windll
    COME = {1: (9, True, 760, 460), 2: (9, False, 90, 20), 3: (8, True, 500, 400), 4: (7, False, 300, 200), 5: (9, True, 600, 400), 6: (3, False, 900, 700), 7: (3, False, 120, 30)}
    quale = lambda h: COME[int(getattr(h, "value", h))]  # noqa: E731

    class User:
        def GetWindowThreadProcessId(self, h, di):
            di._obj.value = quale(h)[0]

        def GetWindowRect(self, h, r):
            r._obj.left, r._obj.top, r._obj.right, r._obj.bottom = 10, 10, 10 + quale(h)[2], 10 + quale(h)[3]

        def GetWindowLongW(self, h, _che):
            return 0x10C00000 if quale(h)[1] else 0x10000000
    ctypes.windll = N(user32=User())
    try:
        ver(dove_app.doppie([(2, "Clienti"), (1, "Clienti"), (3, "Note"), (4, "Clienti")]) == {2}, "il suggerimento si salta, la finestra vera e quella di un altro programma no", dove_app.doppie([(2, "Clienti"), (1, "Clienti"), (3, "Note"), (4, "Clienti")]))
        ver(dove_app.doppie([(1, "Clienti"), (5, "Clienti")]) == set(), "due finestre vere con lo stesso titolo restano due")
        ver(dove_app.doppie([(6, "Cassa"), (7, "Cassa")]) == {7}, "anche se il programma non ha la cornice di Windows")
    finally:
        ctypes.windll = vero
    ver(dove_app.doppie([(1, "Uno"), (2, "Due")]) == set(), "titoli tutti diversi: non si chiede niente a Windows")

# --- «Elimina» non e' «Elimina tutto» (25/12/2026): il giro si ferma solo sul nome giusto, e un nome piu' lungo che fa un'altra cosa non si preme
from app import pc_pagina  # noqa: E402
_nomi, _tempi = list(NOMI), (icone.PRIMA_VOLTA, icone.DOPO)
icone.PRIMA_VOLTA, icone.DOPO = 0.3, 0.25


def premuta():
    return [next((NOMI[i].split("\n")[0] for i in range(8) if posto_di(i)[0] <= x <= posto_di(i)[2]), (x, y)) for x, y in CLIC]


for voluto, prime, dette, in_fila in (("Elimina", ["Elimina tutto", "Elimina"], True, False), ("Elimina", ["Elimina tutto", "Elimina"], True, True), ("Invia", ["Invia a tutti", "Invia"], False, False),
                                      ("Invia", ["Invia a tutti", "Invia"], False, True), ("Stampa", ["Anteprima di stampa", "Stampa"], True, True)):
    NOMI[:], DICE[0] = (prime + ["Agenda", "Impostazioni", "Guida", "Esci", "Filtro", "Colori"])[:8], dette
    icone._NOTE.clear(), icone._MUTI.clear(), da_capo(), elementi._FILE.clear()
    if in_fila:
        elementi.in_fila("s9")
    no, si = errore(S.clicca_elemento, {"nome": voluto, **({"serie": "s9"} if in_fila else {})})
    ver(premuta() == [voluto], f"«{voluto}» con {prime} ({'dette' if dette else 'disegnate'}{', in fila' if in_fila else ''})", (premuta(), str(no or si)[:200]))
for voluto, prime in (("Elimina", ["Elimina tutto", "Esporta"]), ("Salva", ["Non salvare", "Salva con nome..."])):
    for in_fila in (False, True):
        NOMI[:], DICE[0] = (prime + ["Agenda", "Impostazioni", "Guida", "Esci", "Filtro", "Colori"])[:8], True
        icone._NOTE.clear(), icone._MUTI.clear(), da_capo(), elementi._FILE.clear()
        if in_fila:
            elementi.in_fila("s9")
        no, si = errore(S.clicca_elemento, {"nome": voluto, **({"serie": "s9"} if in_fila else {})})
        ver(no and not CLIC and prime[0] in str(no), f"«{voluto}» che non c'e': niente «{prime[0]}»{' in fila' if in_fila else ''}, lo dice", (premuta(), str(no or si)[-300:]))
NOMI[:], DICE[0] = _nomi, True
icone.PRIMA_VOLTA, icone.DOPO = _tempi
icone._NOTE.clear(), icone._MUTI.clear(), da_capo(), elementi._FILE.clear()

ALTRE = [("Elimina tutto", "Elimina", "Button"), ("Elimina account", "Elimina", "pulsante"), ("Non salvare", "salva", "Button"), ("Anteprima di stampa", "Stampa", "MenuItem"), ("Annulla invio", "Invio", "Button"), ("Salva con nome…", "Salva", "voce di menu"),
         ("Salva tutto", "Salva", "Button"), ("Invia a tutti", "Invia", "pulsante"), ("Delete all", "Delete", "Button"), ("Don't save", "Save", "Button"), ("Save as...", "Save", "MenuItem"), ("Alle löschen", "Löschen", "Button"), ("Nicht speichern", "Speichern", "Button"),
         ("Tout supprimer", "Supprimer", "Button"), ("No guardar", "Guardar", "Button"), ("Disdici prenotazione", "prenotazione", "pulsante"), ("Elimina tutto", "Elimina", "link"), ("Disattiva avvisi", "avvisi", "Button"), ("Cancella iscrizione", "iscrizione", "link")]
LEI = [("Elimina", "elimina", "Button"), ("Salva e chiudi", "Salva", "Button"), ("Nuovo cliente (Ins)", "Nuovo cliente", "Button"), ("Nuovo cliente", "cliente", "Button"), ("Invia richiesta", "Invia", "pulsante"), ("Cerca o avvia una nuova chat", "Cerca", "Edit"),
       ("Verdolini Marta ci vediamo tutti alle 5", "Verdolini", "DataItem"), ("Tutte le offerte", "offerte", "link"), ("Apri menu", "menu", "pulsante"), ("Salva (Ctrl+S)", "Salva", "Button"), ("Elimina tutto", "Elimina tutto", "Button"), ("Elimina tutto…", "elimina tutto", "Button"),
       ("Avanti >", "Avanti", "Button"), ("Vai alla pagina 2", "pagina 2", "link"), ("Tutti", "Tutti", "ListItem"), ("Aggiungi riga", "Aggiungi", "Button")]
for nome, voluto, tipo in ALTRE:
    ver(pc_pagina.un_altra_azione(nome, voluto, tipo) and not pc_pagina.con_nome([{"n": nome, "t": tipo}], voluto), f"«{voluto}» non preme «{nome}» ({tipo})")
for nome, voluto, tipo in LEI:
    ver(not pc_pagina.un_altra_azione(nome, voluto, tipo) and pc_pagina.con_nome([{"n": nome, "t": tipo}], voluto), f"«{voluto}» trova «{nome}» ({tipo})")
for nome, voluto in (("Elimina tutto", "elimina tutto"), ("Anteprima di stampa", "anteprima di stampa")):
    ver(len(pc_pagina.con_nome([{"n": nome, "t": "Button"}, {"n": nome.split()[0], "t": "Button"}], voluto)) == 1, f"«{nome}» detto per intero si preme")

# --- l'utente prende il mouse: ci si ferma, e nessun clic
da_capo()
mano.vai = lambda x, y, d: False
trovata, letti = icone.scopri("Agenda", finestra())
ver(not trovata and not letti and not CLIC, "se il mouse lo prende l'utente il giro finisce li'")
mano.vai = vai
riscontro.visto(None)
ver(icone.scopri("Agenda", {}) == (False, []) and icone.nomina({"finestra": "", "elementi": []})["elementi"] == [], "senza niente davanti non succede niente")
print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
