"""Jack si adatta alla finestra che ha davanti (23/12/2026): scritte su sfondi colorati, campi senza nome, menu che non dicono le voci, finestre con
poche cose dentro, domande «vuoi salvare?» aperte sopra o dietro, programmi che non rispondono, browser che non partono.
Tutto finto: qui non si muove il mouse, non si batte niente e non si apre niente.

    python tests/test_adatta_pc.py
"""
import asyncio
import collections
import contextlib
import itertools
import os
import pathlib
import sys
import tempfile
import time
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for riga in (ROOT / ".env").read_text(encoding="utf-8").splitlines() if (ROOT / ".env").exists() else ():
    if "=" in riga and not riga.lstrip().startswith("#"):
        os.environ[riga.split("=", 1)[0].strip()] = ""
DATI = pathlib.Path(tempfile.mkdtemp())
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=str(DATI))

from PIL import Image, ImageDraw  # noqa: E402

from app import (cornice, dove_app, elementi, foto, linux, linux_voci as V, linux_x11, mac as mac_vero, mano, menu, pc_chiudi as C, pc_pagina, pc_schermo as S,  # noqa: E402
                 pc_testo, pc_veloce, posto, ragionamento, ricordo, riscontro, sistema, turno_schermo)

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


@contextlib.contextmanager
def finto(dove, **cose):
    """Per il tempo di una prova, «dove» ha queste funzioni."""
    era = {k: getattr(dove, k) for k in cose if hasattr(dove, k)}
    for k, v in cose.items():
        setattr(dove, k, v)
    try:
        yield
    finally:
        for k in cose:
            setattr(dove, k, era[k]) if k in era else delattr(dove, k)


# Un secondo di Jack qui dura un attimo: l'orologio va avanti solo quando qualcuno aspetta.
class Orologio:
    def __init__(self):
        self.ora = 1000.0

    def time(self):
        self.ora += 0.001
        return self.ora

    monotonic = time

    def sleep(self, s):
        self.ora += max(0.0, s)

    def __getattr__(self, nome):
        return getattr(time, nome)


def el(t, n, x=100, y=100, w=80, h=20, **k):
    return {"t": t, "n": n, "x": x, "y": y, "z": (x - w // 2, y - h // 2, x + w // 2, y + h // 2), "p": False, "v": "", "c": False, "s": "", **k}


# ------------------------------------------------------------------ le scritte su uno sfondo colorato
img = Image.new("RGB", (300, 80), "#f0f0f0")
d = ImageDraw.Draw(img)
d.rounded_rectangle((20, 15, 280, 65), 8, fill="#3584e4")
d.text((60, 32), "Carica partita", fill="#ffffff")
g = pc_testo.su_bianco(img)
lettere, pulsante = min(g.crop((58, 30, 200, 48)).tobytes()), g.getpixel((240, 40))
ver(pulsante > 235 and g.getpixel((5, 5)) > 235 and lettere < 150, "bianco su un pulsante blu diventa scuro su bianco", (pulsante, g.getpixel((5, 5)), lettere))
bordo = [g.getpixel((x, 40)) for x in range(14, 27)]
ver(min(bordo) > 225, "e del pulsante non resta il contorno, che si leggerebbe come una lettera", bordo)
nero = Image.new("RGB", (200, 40), "white")
ImageDraw.Draw(nero).text((20, 12), "Salva con nome", fill="black")
ver(min(pc_testo.su_bianco(nero).tobytes()) < 60 and pc_testo.su_bianco(nero).getpixel((3, 3)) > 250, "nero su bianco resta com'e'")
grana = Image.effect_noise((160, 90), 120)
stessa = sum(abs(a - max(1, b)) > 2 for a, b in zip(pc_testo.su_bianco(grana).tobytes(), grana.tobytes()))
ver(stessa < 0.02 * 160 * 90, "su una foto, dove di piatto non c'e' niente, non tocca niente", stessa)

# ------------------------------------------------------------------ i menu letti dall'immagine
for letto, voluto in (("{ e Automatic", "Automatic"), ("@ Automatic", "Automatic"), ("Salva Ctrl+S", "Salva"), ("Aiuto F1", "Aiuto"), ("Fixed", "Fixed"),
                      ("Apri recenti", "Apri recenti"), ("Keyboard Shortcuts Ctrl+?", "Keyboard Shortcuts")):
    ver(linux._voce_pulita(letto) == voluto, f"«{letto}» e' la voce «{voluto}»", linux._voce_pulita(letto))
voci = linux._voci_scritte([("(e)", 45, 122, 10, 10), ("Automatic", 65, 122, 60, 10), ("O", 45, 218, 9, 10), ("Engineering", 65, 218, 70, 11), ("Help", 65, 326, 30, 10),
                            ("F1", 228, 328, 12, 9), ("|", 10, 300, 2, 9)], 858, 329, 285)
ver([(v["n"], v["y"]) for v in voci] == [("Automatic", 456), ("Engineering", 552), ("Help", 660)], "il pallino della scelta e la scorciatoia non rubano il posto alla voce", voci)
mute = [el("MenuItem", "", 1000, 456, su=True), el("MenuItem", "", 1000, 552, su=True)]
with finto(linux, riquadri=lambda: [(858, 329, 285, 418)]), finto(foto, prendi=lambda *_a: Image.new("RGB", (285, 418))), \
        finto(pc_testo, righe=lambda _i: [("Automatic", 65, 122, 60, 10), ("Engineering", 65, 218, 70, 11), ("Help", 65, 326, 30, 10)]):
    linux._MUTI.clear()
    insieme = linux._con_i_riquadri([dict(e) for e in mute] + [el("Button", "Annulla", 800, 700)])
ver([(e["n"], e["y"]) for e in insieme] == [("Help", 660), ("Automatic", 456), ("Engineering", 552), ("Annulla", 700)],
    "un menu che si dice solo in parte: i nomi e le voci che mancano vengono dall'immagine", insieme)
storte = [el("MenuItem", n, 1138, y, 224, 32, su=True) for n, y in (("Nuova finestra", 373), ("Automatico", 450), ("Aiuto", 655), ("Informazioni", 687))]
with finto(linux, riquadri=lambda: [(858, 329, 285, 418)]):
    dritte = linux._con_i_riquadri([dict(e) for e in storte])
ver(all(abs(e["x"] - 1000) <= 1 for e in dritte) and all(abs(e["y"] - v) <= 4 for e, v in zip(dritte, (384, 461, 666, 698))) and dritte[0]["detto"] == (1138, 373),
    "voci dichiarate fuori dal loro menu: si rimettono dove si vedono", [(e["n"], e["x"], e["y"]) for e in dritte])
with finto(linux, riquadri=lambda: [(1000, 340, 285, 418)]):
    ver([(e["x"], e["y"]) for e in linux._con_i_riquadri([dict(e) for e in storte])] == [(e["x"], e["y"]) for e in storte], "quelle gia' al loro posto non si toccano")
with finto(V, _LETTI={("MenuItem", "Aiuto", 1138, 655): ("prog", "/x")}, _chiedi=lambda *_a: [([0, 0],)]):
    ver(V._chi(dritte[2]) == ("prog", "/x"), "e senza mouse si premono lo stesso")
grande, consiglio, tendina = (858, 329, 285, 418), (953, 354, 94, 31), (100, 100, 200, 60)
ver(linux_x11._sopra(consiglio, grande) and not linux_x11._sopra(tendina, grande) and not linux_x11._sopra((900, 400, 200, 300), grande),
    "la spiegazione che compare sotto il mouse non e' un menu, un sottomenu si'")

# ------------------------------------------------------------------ «Avanti»: quale?
browser = [el("Button", "Avanti", 60, 50), el("Edit", "Barra degli indirizzi e di ricerca", 500, 50, 600, 30), el("Button", "Avanti", 400, 500)]
letto = {"elementi": browser}
ver([e["y"] for e in elementi._per_nome(letto, "Avanti", None, False)] == [500], "in un browser «Avanti» e' quello della pagina", elementi._per_nome(letto, "Avanti", None, False))
ver([e["y"] for e in elementi._per_nome({"elementi": browser[:2]}, "Avanti", None, False)] == [50], "se nella pagina non c'e', e' quello del browser")
due = {"elementi": [el("Button", "Salva", 100, 100, s="spento"), el("Button", "Salva", 300, 100)]}
ver([e["x"] for e in elementi._per_nome(due, "Salva", None, False)] == [300], "fra due uguali vince l'unico acceso")
ver(len(elementi._per_nome({"elementi": [el("Button", "Salva", 100, 100), el("Button", "Salva", 300, 100)]}, "Salva", None, False)) == 2, "due accesi: non si sceglie a caso")
try:
    elementi._acceso(el("Button", "Avanti", s="spento"), {"elementi": [el("Edit", "Telefono")]}); ver(False, "un pulsante spento non si clicca")
except elementi.Spento as exc:
    ver("spento" in str(exc) and "«Telefono»" in str(exc), "un pulsante spento non si clicca, e dice quale campo e' vuoto", exc)
# Una scheda tutta grigia, e una tabella con la colonna «Nome» che si preme (26/12/2026)
grigia = [el("Edit", "Nome", s="spento"), el("Edit", "Telefono", s="spento"), el("ComboBox", "Biglietti", s="spento"), el("Button", "Modifica"), {**el("Button", "Nome"), "testa": True}, el("Button", "Telefono")]
for chi in grigia[:3]:
    try:
        elementi._acceso(chi, {"elementi": grigia}); ver(False, f"«{chi['n']}» grigio non si scrive")
    except elementi.Spento as exc:
        ver("un altro acceso" not in str(exc) and "sono vuoti" not in str(exc) and f"«{chi['n']}» adesso e' spento" in str(exc), f"«{chi['n']}» grigio: ne' la colonna ne' un pulsante con quel nome, ne' campi vuoti che sono grigi anche loro", exc)
try:
    elementi._acceso(el("Button", "Size", s="spento"), {"elementi": [{**el("Slider", "Size"), "v": "5"}]}); ver(False, "«Size» spento")
except elementi.Spento as exc:
    ver("Ce n'e' un altro acceso: cursore" in str(exc), "il cursore vero accanto al pulsante spento si propone ancora", exc)

# ------------------------------------------------------------------ i campi senza nome
modulo = elementi._etichette([el("Text", "Nome:", 100, 100, 60), el("Edit", "", 250, 100, 200), el("Text", "Telefono", 180, 140, 60), el("Edit", "", 250, 165, 200),
                              el("CheckBox", "", 40, 220, 16, 16), el("Text", "Accetto le condizioni", 130, 220, 150), el("Edit", "", 800, 600, 200)])
ver([e["n"] for e in modulo if e["t"] != "Text"] == ["Nome", "Telefono", "Accetto le condizioni", ""], "un campo senza nome prende la scritta accanto o sopra, una casella quella a destra",
    [e["n"] for e in modulo])
ver(modulo[1]["vero"] == "" and "vero" not in modulo[0], "e si ricorda come lo chiama il programma")
# la scheda dell'arnia: le scritte messe tutte prima dei campi, e il programma chiama «Note» il campo della data (31/12/2026)
scheda = elementi._etichette([el("Text", "Data visita", 90, 100, 80), el("Edit", "Note", 250, 100, 180), el("Text", "Telaini di covata", 90, 146, 120), el("Edit", "", 230, 146, 80), el("Text", "Note", 90, 238, 60), el("Edit", "Note", 260, 238, 200)])
ver([e["n"] for e in scheda if e["t"] == "Edit"] == ["Data visita", "Telaini di covata", "Note"] and scheda[1]["vero"] == "Note" and "vero" not in scheda[5], "il campo chiamato con la scritta di un altro prende la sua", scheda)
unita = elementi._etichette([x for i, u in enumerate(("ore", "minuti", "secondi")) for x in (el("Edit", u, 35 + 95 * i, 20, 50), el("Text", u, 77 + 95 * i, 20, 26))])
ver(not any("vero" in e for e in unita) and [e["n"] for e in unita if e["t"] == "Edit"] == ["ore", "minuti", "secondi"], "«[ ] ore [ ] minuti»: la scritta a destra e' la sua, e i nomi non si spostano di un posto", unita)
due = elementi._etichette([el("Text", "Indirizzo", 90, 100, 80), el("Edit", "Città", 250, 100, 180), el("Text", "Città", 600, 400, 60)])
ver(due[1]["n"] == "Città", "se quella scritta non e' di un altro campo il nome resta quello del programma", due)
giusta = elementi._etichette([el("Text", "Nome", 90, 100, 80), el("Edit", "Nome", 250, 100, 180), el("Text", "Cognome", 90, 146, 80), el("Edit", "Cognome", 250, 146, 180)])
ver(not any("vero" in e for e in giusta), "chi ha gia' il nome giusto non si tocca", giusta)
fila = elementi._etichette([el("Text", "Nome:", 100, 100, 60), el("Edit", "Via", 200, 100, 80), el("Edit", "", 300, 100, 80)])
ver(fila[2]["n"] == "", "con un altro campo in mezzo la scritta non e' la sua", fila)

# ------------------------------------------------------------------ una finestra con poche cose dentro
P = lambda n, d_=None: ("fin", "T", Image.new("L", (400, 300), n) if d_ is None else d_, (0, 0, 400, 300))
disegno = Image.new("L", (400, 300), 40)
ImageDraw.Draw(disegno).rectangle((80, 80, 300, 200), fill=200)
FERMA = P(0, disegno)


def leggi(serie, foto_, pronto=3.0, hwnd=77, dimentica=True, subito=False):
    """Quanto ci mette _leggi_dati con questa serie di letture (l'ultima resta), e che cosa ne dice."""
    if dimentica:
        elementi._SOLITE.clear()
    o, lette, scatti = Orologio(), itertools.count(), itertools.count()
    prendi = lambda cose, n: cose[min(n, len(cose) - 1)]
    with finto(elementi, time=o, _interroga=lambda **_k: {"hwnd": hwnd, "elementi": [dict(e) for e in prendi(serie, next(lette))]}, _all_antica=lambda _h: []), \
            finto(riscontro, scatto=lambda: prendi(foto_, next(scatti)), basta_cosi=lambda *_a: False):
        inizio = o.ora
        dati = elementi._leggi_dati(pronto, subito)
        return round(o.ora - inizio, 1), dati, next(lette)


tante = [[el("Button", f"P{i}") for i in range(8)]]
una = [[el("Button", "Gioca")]]
t, dati, _n = leggi(una, [FERMA])
ver(t <= 2.2 and dati["caricando"] is False, "una finestra con una cosa sola: appena resta ferma si va avanti, senza aspettare tutto il tempo", (t, dati))
prima = t
t, dati, _n = leggi(una, [FERMA], dimentica=False)
ver(t <= 0.4 and t < prima and dati["caricando"] is False, "e la volta dopo si sa gia' com'e' fatta", (t, dati))
t, dati, _n = leggi(una, [P(255)])
ver(t >= 3.0, "tutta di un colore: il contenuto deve ancora arrivare, si aspetta", (t, dati))
t, dati, _n = leggi([[], [], [el("Button", "Gioca")], *tante], [P(255), P(255), FERMA])
ver(len(dati["elementi"]) == 8 and t < 3.5, "se intanto si riempie, si legge quella piena", (t, len(dati["elementi"])))
barra = [[*tante[0], el("ProgressBar", "Disco C")]]
t, dati, _n = leggi(barra, [FERMA])
ver(t <= 2.2 and dati["caricando"] is False, "una barra che non si muove (lo spazio di un disco) non e' un caricamento", (t, dati["caricando"]))
carica = [[el("Text", "Caricamento…"), el("ProgressBar", "")]]
t, dati, _n = leggi(carica, [FERMA])
ver(t >= 3.0 and dati["caricando"] is True, "se dice «Caricamento…» si aspetta, e lo si sa", (t, dati["caricando"]))
t, dati, _n = leggi(tante, [FERMA])
ver(t <= 0.4 and 77 not in elementi._SOLITE, "una finestra normale non aspetta niente", t)
mosse = [P(0, Image.effect_noise((400, 300), 60 + i)) for i in range(12)]
t, dati, _n = leggi(una, mosse)
ver(t >= 2.9, "se dentro si muove qualcosa non e' ferma", t)
with finto(elementi, _all_antica=lambda _h: [el("Button", "Vecchio 1"), el("Button", "Vecchio 2")], mac=types.SimpleNamespace(altrove=lambda: False)):
    ver(len(elementi._al_modo_vecchio({"hwnd": 5, "elementi": [el("Button", "x")]})["elementi"]) == 2, "un programma vecchio che dice poco si chiede anche al modo vecchio")
    ver(len(elementi._al_modo_vecchio({"hwnd": 5, "elementi": [el("Button", "x")] * 3})["elementi"]) == 3, "uno che dice abbastanza no")
if elementi.os.name == "nt":   # il modo vecchio c'e' solo su Windows
    def _appesa(_h, **_k):
        time.sleep(5)
        return [el("Button", "Vecchio 1"), el("Button", "Vecchio 2")]
    with finto(elementi, _all_antica=_appesa, mac=types.SimpleNamespace(altrove=lambda: False)):
        inizio = time.time()
        rimasti = elementi._al_modo_vecchio({"hwnd": 5, "elementi": [el("Button", "x")]})["elementi"]
        ver(time.time() - inizio < 3.5 and len(rimasti) == 1, "se il modo vecchio non risponde (una finestra che si sta riempiendo) si va avanti con quello che si sa", (time.time() - inizio, rimasti))

# ------------------------------------------------------------------ prima e dopo
campo = Image.new("L", (400, 300), 250)
riga = campo.copy()
ImageDraw.Draw(riga).rectangle((120, 100, 123, 125), fill=10)
ver(riscontro._stessa_foto(P(0, campo), P(0, riga)) is True, "il cursore del Mac nuovo (largo 4 punti) che lampeggia non e' un cambiamento")
largo = campo.copy()
ImageDraw.Draw(largo).rectangle((120, 100, 135, 125), fill=10)
ver(riscontro._stessa_foto(P(0, campo), P(0, largo)) is False and riscontro.cambiata(P(0, campo), P(0, largo)), "un quadretto che compare si'")
ver(not riscontro.cambiata(None, P(0, campo)) and not riscontro.vuota(None), "senza foto non si dice niente")
ver(riscontro.vuota(P(255)) and not riscontro.vuota(P(0, disegno)) and riscontro.vuota(P(0, Image.new("L", (400, 300), 30))), "tutta di un colore e' vuota, con un disegno no")
tondo = campo.copy()
ImageDraw.Draw(tondo).rectangle((200, 60, 340, 220), fill=90)
ImageDraw.Draw(tondo).rectangle((10, 280, 16, 290), fill=90)
dove = riscontro._dove_e_cambiata(P(0, campo), P(0, tondo))
ver(dove and abs(dove[0] - 200) <= 8 and abs(dove[1] - 60) <= 8 and abs(dove[2] - 340) <= 9 and abs(dove[3] - 220) <= 9, "si vede dove si e' aperto un menu, senza badare all'orologio", dove)

# ------------------------------------------------------------------ Linux: la domanda e' una finestra a parte
G = lambda n, titolo, di=0, blocca=False, pid=7, **k: {"numero": n, "titolo": titolo, "app": "Mousepad", "pid": pid, "di": di, "blocca": blocca, "ridotta": False, **k}
quattro = [G(1, "uno.txt"), G(2, "Salva?", di=1, blocca=True), G(3, "Sostituisci?", di=2, blocca=True), G(4, "Trova", di=1)]
ver([linux_x11._con_la_domanda(n, quattro) for n in (1, 2, 3, 4)] == [3, 3, 3, 4], "davanti a una finestra c'e' la sua domanda (anche una domanda sulla domanda), «Trova» no",
    [linux_x11._con_la_domanda(n, quattro) for n in (1, 2, 3, 4)])
giro = [G(1, "a", di=2, blocca=True), G(2, "b", di=1, blocca=True)]
ver(linux_x11._con_la_domanda(1, giro) in (1, 2), "due finestre che dicono l'una dell'altra non fanno girare a vuoto")

chieste, cliccati, davanti = [], [], []
SU_LINUX = types.SimpleNamespace(SU_MAC=False, altrove=lambda: True, ErroreMac=mac_vero.ErroreMac, APP_ITALIANE={}, chiudi=lambda n: chieste.append(("X", n)))


@contextlib.contextmanager
def un_linux(tutte, dentro):
    """«dentro»: che cosa si legge in ogni finestra; un clic su «Don't Save» la chiude con la sua domanda."""
    chieste.clear(); cliccati.clear(); davanti.clear()
    m = SU_LINUX
    m.finestre = lambda ridotte=False: [f for f in tutte if ridotte or not f["ridotta"]]
    m.sua_domanda = lambda n: linux_x11._con_la_domanda(n, tutte)

    def premi(x, _y):
        cliccati.append(x)
        for f in list(tutte):
            if any(e["x"] == x and e["n"] == "Don't Save" for e in dentro.get(f["numero"], ())):
                tutte.remove(f)
                tutte[:] = [w for w in tutte if w["numero"] != f["di"]]

    interroga = lambda finestra=None, **_k: {"elementi": [dict(e) for e in dentro.get(finestra or tutte[0]["numero"], [])]}
    o = Orologio()
    with finto(C, mac=m, time=o), finto(elementi, _interroga=interroga), \
            finto(dove_app, mac=m, davanti=lambda n: davanti.append(n), clicca=premi, finestre=lambda ridotte=False: [
                {"hwnd": f["numero"], "titolo": f["titolo"], "exe": f["app"]} for f in tutte if ridotte or not f["ridotta"]]):
        yield


DOMANDA = [el("Text", "Do you want to save the changes before closing?"), el("Button", "Cancel", 700), el("Button", "Don't Save", 800), el("Button", "Save", 900)]
tutte = [G(1, "*Untitled 1"), G(2, "Save Changes", di=1, blocca=True)]
with un_linux(tutte, {1: [el("Edit", "")], 2: DOMANDA}):
    ver([f["hwnd"] for f in C._finestre()] == [1], "da chiudere c'e' la finestra, non la sua domanda", C._finestre())
    ver(C._domanda(1) == (DOMANDA[0]["n"], ["Cancel", "Don't Save", "Save"]), "la domanda si legge anche se davanti risulta la finestra grande", C._domanda(1))
    r = C._chiudi_uno({"tipo": "finestra", "hwnd": 1, "nome": "*Untitled 1", "dove": ""}, True, 3.0)
    ver(r is None and cliccati == [800] and not chieste, "«senza salvare» con la domanda gia' aperta: risponde «Don't Save», non la richiude", (r, cliccati, chieste))
tutte = [G(1, "*Untitled 1"), G(2, "Save Changes", di=1, blocca=True)]
with un_linux(tutte, {1: [el("Edit", "")], 2: DOMANDA}):
    r = C._chiudi_uno({"tipo": "finestra", "hwnd": 1, "nome": "*Untitled 1", "dove": ""}, False, 3.0)
    ver(r and r["scelte"] == ["Cancel", "Don't Save", "Save"] and not cliccati, "senza il permesso dell'utente la domanda resta li'", (r, cliccati))
tutte = [G(2, "Save Changes", di=1, blocca=True), G(1, "*uno.txt"), G(5, "due.txt")]
with un_linux(tutte, {1: [el("Edit", "")], 2: DOMANDA, 5: [el("Edit", "")]}):
    ver(C._domanda(5) == ("", []), "la domanda di un altro documento dello stesso programma non e' la sua", C._domanda(5))
    come, quali = C.trova("questa finestra")
    ver(come == "ok" and [q["hwnd"] for q in quali] == [2], "«chiudi questa finestra» e' quella che si vede davanti, anche se e' una domanda", (come, quali))
tutte = [G(9, "Altro programma", pid=1), G(1, "*uno.txt"), G(2, "Save Changes", di=1, blocca=True)]
with un_linux(tutte, {1: [el("Edit", "")], 2: DOMANDA, 9: [el("Button", "Don't Save", 111), el("Button", "Save", 112)]}):
    ver(C._premi_risposta(1) and cliccati == [800] and davanti == [1], "se davanti c'e' un altro programma prima porta davanti il suo, e non risponde all'altro",
        (cliccati, davanti))
tutte = [G(1, "Foto")]
with un_linux(tutte, {1: [el("Button", "Delete", 300), el("Text", "Una foto")]}):
    ver(not C._premi_risposta(1) and not cliccati, "un «Elimina» da solo non e' la risposta a niente", cliccati)

# In un'altra lingua: la stessa domanda, la stessa risposta.
TEDESCA = [el("Text", "Änderungen an «Unbenannt» sichern?"), el("Button", "Abbrechen", 700), el("Button", "Nicht speichern", 800), el("Button", "Speichern", 900)]
tutte = [G(2, "Änderungen speichern", di=1, blocca=True), G(1, "*Unbenannt")]
with un_linux(tutte, {1: [el("Edit", "")], 2: TEDESCA}):
    ver(C._domanda(1)[1] == ["Abbrechen", "Nicht speichern", "Speichern"] and C._premi_risposta(1) and cliccati == [800], "«vuoi salvare?» in tedesco: la legge, e risponde solo quella giusta", (C._domanda(1), cliccati))

# Windows: i tre pulsanti si riconoscono dal nome interno, in una lingua che Jack non ha mai visto.
class Tasto:
    def __init__(self, nome, interno):
        self.CurrentName, self.CurrentAutomationId = nome, interno

    def GetCurrentPattern(self, _quale):
        return types.SimpleNamespace(QueryInterface=lambda _q: types.SimpleNamespace(Invoke=lambda: premuti_w.append(self.CurrentName)))


def windows_con(*tasti):
    trovati = types.SimpleNamespace(Length=len(tasti), GetElement=lambda i: tasti[i])
    auto = types.SimpleNamespace(CreatePropertyCondition=lambda *_a: None, ElementFromHandle=lambda _h: types.SimpleNamespace(FindAll=lambda *_a: trovati))
    C.elementi._uia = lambda: (types.SimpleNamespace(TreeScope_Descendants=4, UIA_ControlTypePropertyId=1, UIA_ButtonControlTypeId=2, UIA_InvokePatternId=3, IUIAutomationInvokePattern=None), auto, None)
    C.elementi._interroga = lambda **_k: {"elementi": [el("Button", t.CurrentName) for t in tasti]}


premuti_w, veri_w = [], (C.elementi._uia, C.elementi._interroga, C.mac.altrove)
C.mac.altrove = lambda: False
try:
    for interni in (("PrimaryButton", "SecondaryButton", "CloseButton"), ("6", "7", "2"), ("CommandButton_6", "CommandButton_7", "CommandButton_2")):
        windows_con(*(Tasto(n, i) for n, i in zip(("Hifoṭ", "Ur ḥrez", "Sefsex"), interni)), Tasto("Mdel", "Close"))
        premuti_w.clear()
        ver(C._domanda(1)[1] == ["Hifoṭ", "Ur ḥrez", "Sefsex"] and C._premi_risposta(1) and premuti_w == ["Ur ḥrez"], f"Windows in una lingua mai vista: «non salvare» dal nome interno ({interni[1]})", (C._domanda(1), premuti_w))
    windows_con(Tasto("Ih", "6"), Tasto("Ala", "7")); premuti_w.clear()
    ver(C._domanda(1) == ("", []) and not C._premi_risposta(1) and not premuti_w, "con due pulsanti soli non indovina", (C._domanda(1), premuti_w))
finally:
    C.elementi._uia, C.elementi._interroga, C.mac.altrove = veri_w

# ------------------------------------------------------------------ Linux: le voci che aprono una finestra
premuti = []
with finto(V, _agisci=lambda chi: premuti.append(chi) or True):
    fatte = [V.premi_menu({"via": ["File", n], "tasti": k, "chi": n}) for n, k in (("Save As...", "ctrl+maiusc+s"), ("Salva con nome…", ""), ("Quit", "ctrl+q"), ("Beenden", "ctrl+q"),
                                                                                   ("Undo", "ctrl+z"), ("Automatic", ""))]
ver(fatte == [False, False, False, False, True, True] and premuti == ["Undo", "Automatic"], "le voci che aprono una finestra si scelgono coi tasti o col mouse, le altre senza", (fatte, premuti))


class Pg:
    KEY_NAMES = ["ctrl", "shift", "alt", "s", "esc", "f4"]

    def __init__(self):
        self.fatti = []

    def __getattr__(self, nome):
        return lambda *a, **_k: self.fatti.append((nome, *a))


def dal_menu(voce, esito, col_mouse=lambda a: "Cliccato."):
    pg, cliccate = Pg(), []

    def clicca(a):
        cliccate.append(a["nome"])
        return col_mouse(a)
    with finto(S, _pg=lambda: pg, _dopo=lambda _s: "", _si_lascia_usare=lambda *_a: None, clicca_elemento=clicca), finto(posto, pronto=lambda **_k: None, _davanti=lambda: 1), \
            finto(menu, trova=lambda _v: voce, premi=lambda _v: esito), finto(riscontro, prima=lambda: None, posa=lambda *_a: None), \
            finto(mano, mio=lambda: None, prima_di_agire=lambda **_k: None), finto(elementi, in_fila=lambda _s: None), finto(cornice, fermato=lambda: False):
        a = {}
        try:
            r = S._dal_menu(a, ["File", "Save As"])
        except S.ErroreSchermo as exc:
            r = f"ERRORE {exc}"
    return r, pg.fatti, cliccate, a


voce = {"via": ["File", "Save As..."], "tasti": "ctrl+maiusc+s", "s": ""}
r, fatti, cliccate, a = dal_menu(voce, True)
ver(r.startswith("Scelto «File > Save As...»") and not fatti and not cliccate, "una voce che si lascia scegliere: niente mouse e niente tasti", (r, fatti, cliccate))
r, fatti, cliccate, a = dal_menu(voce, False)
ver(fatti == [("hotkey", "ctrl", "shift", "s")] and not cliccate and a["_elemento"] == {"via": voce["via"]}, "se no coi suoi tasti", (r, fatti, cliccate, a))
r, fatti, cliccate, a = dal_menu({**voce, "tasti": ""}, False)
ver(not fatti and cliccate == ["File", "Save As..."], "e se non ne ha, aprendo il menu col mouse", (r, fatti, cliccate))
r, fatti, cliccate, a = dal_menu({**voce, "tasti": "ctrl+plus"}, False)
ver(not fatti and cliccate == ["File", "Save As..."], "un tasto che non si conosce non si prova", (r, fatti, cliccate))


def manca(a):
    if a["nome"] != "File":
        raise S.ErroreSchermo("non c'e'")
    return "Cliccato."


r, fatti, cliccate, a = dal_menu(None, False, manca)
ver(r.startswith("ERRORE Nel menu «File» no") and fatti == [("press", "esc")], "se la voce non c'e' richiude il menu che aveva aperto", (r, fatti))
ver(menu.premi.__doc__ and mac_vero.altrove() is False, "su Windows resta la strada di Windows")

# ------------------------------------------------------------------ Linux: i programmi che non rispondono
finta = types.ModuleType("jeepney")
finta.HeaderFields = types.SimpleNamespace(reply_serial="r")
finta.MessageType = types.SimpleNamespace(method_return="ok", error="no")
finta.DBusAddress = lambda oggetto, bus_name, interface: bus_name
finta.new_method_call = lambda dove, cosa, _firma, _argomenti: types.SimpleNamespace(serialise=lambda serie: f"{dove}|{cosa}|{serie};".encode())
sys.modules["jeepney"] = finta


class Bus:
    """Un bus finto: i programmi in «zitti» non rispondono mai, gli altri subito (o dopo «lento» secondi)."""

    def __init__(self, orologio, zitti=(), lento=0.0):
        self.o, self.zitti, self.lento, self.outgoing_serial, self.coda, self.sock = orologio, set(zitti), lento, itertools.count(1), [], self

    def sendall(self, b):
        for m in b.decode().split(";")[:-1]:
            chi, _cosa, serie = m.split("|")
            if chi not in self.zitti:
                self.coda.append((chi, int(serie)))

    def receive(self, timeout):
        if not self.coda or timeout < self.lento:
            self.o.ora += timeout
            raise TimeoutError
        self.o.ora += self.lento
        chi, serie = self.coda.pop(0)
        return types.SimpleNamespace(header=types.SimpleNamespace(fields={"r": serie}, message_type="ok"), body=(chi,))


def chiedi(bus, programmi, secondi=1.5):
    inizio = bus.o.ora
    return V._manda(bus, [(p, "/o", "i", "c", "", ()) for p in programmi], secondi), round(bus.o.ora - inizio, 2)


o = Orologio()
with finto(V, time=o):
    V._ZITTI.clear()
    bus = Bus(o, zitti={"bloccato"})
    ver(chiedi(bus, ["a", "b", "a"]) == ([("a",), ("b",), ("a",)], 0.0) or chiedi(bus, ["a"])[1] < 0.05, "chi risponde non fa aspettare")
    r, t = chiedi(bus, ["a", "bloccato", "b"])
    ver(r == [("a",), None, ("b",)] and 1.4 <= t <= 1.6 and "bloccato" in V._ZITTI, "un programma bloccato si aspetta la prima volta", (r, t))
    r, t = chiedi(bus, ["a", "bloccato", "b"])
    ver(r == [("a",), None, ("b",)] and t <= 0.3, "e poi non fa piu' perdere tempo", (r, t))
    bus.zitti.clear()
    r, t = chiedi(bus, ["bloccato"])
    ver(r == [("bloccato",)] and "bloccato" not in V._ZITTI, "quando si riprende si torna ad ascoltarlo", (r, t))
    bus.zitti = {"bloccato"}
    chiedi(bus, ["bloccato"]); o.ora += 9
    ver(chiedi(bus, ["bloccato"])[1] >= 1.4, "ogni tanto gli si ridanno tutti i secondi")
    V._ZITTI.clear()
    chiedi(bus, ["bloccato"], 0.4)
    ver("bloccato" not in V._ZITTI, "una domanda corta non basta per dire che e' bloccato")
    lento = Bus(o, lento=0.7)
    r, t = chiedi(lento, ["pesante", "pesante"])
    ver(r == [("pesante",), ("pesante",)] and "pesante" not in V._ZITTI, "un programma lento che pero' risponde non e' zitto", (r, t))

# ------------------------------------------------------------------ un sito in un browser che non parte
apparse, portate = [], []


def aspetta(finestre, quale="firefox", prima="Blocco note", secondi=4.0):
    """«finestre»: [(dal secondo, le finestre in ordine)]."""
    o, inizio = Orologio(), None
    inizio = o.ora
    portate.clear()

    def adesso():
        f = [q for da, q in finestre if o.ora - inizio >= da][-1]
        return sorted(f, key=lambda x: x["hwnd"] not in portate)
    m = types.SimpleNamespace(altrove=lambda: True, SU_MAC=False)
    with finto(dove_app, time=o, mac=m, finestre=adesso, _browser_di=lambda f: f.get("b", ""), davanti=portate.append), finto(cornice, fermato=lambda: False):
        r = dove_app.aspetta_browser(quale, prima, secondi)
    return r, round(o.ora - inizio, 1), list(portate)


note, fire = {"hwnd": 1, "titolo": "Blocco note"}, {"hwnd": 2, "titolo": "Example", "b": "firefox"}
r = aspetta([(0, [note]), (1.0, [fire, note])])
ver(r[0] and r[1] < 1.6 and not r[2], "il browser compare: si va avanti subito", r)
r = aspetta([(0, [note]), (1.0, [note, fire])])
ver(r[0] and r[2] == [2] and r[1] < 4, "si e' aperto dietro: lo porta davanti", r)
r = aspetta([(0, [note])])
ver(r[0] is False and 3.9 <= r[1] <= 4.6, "non parte: dopo un po' si smette, e lo si sa", r)
r = aspetta([(0, [fire]), (1.0, [{**fire, "titolo": "Pagina nuova"}])], prima="Example")
ver(r[0] and 0.9 <= r[1] < 1.6, "era gia' aperto: si aspetta la pagina nuova", r)
r = aspetta([(0, [fire])], prima="Example")
ver(r[0] and r[1] < 4, "la pagina nuova si chiama come quella di prima: non si aspetta per sempre", r)
with finto(dove_app, aspetta_browser=lambda *_a: False, browser_predefinito=lambda: "firefox"):
    t = S._aspetta_il_sito("https://example.com", "", "Blocco note")
ver(t.startswith("NON APERTO") and "Firefox" in t and ragionamento.fallito("pc_apri", t), "il browser non si vede: Jack non puo' dire «aperto»", t)
with finto(dove_app, aspetta_browser=lambda *_a: True):
    ver(S._aspetta_il_sito("https://example.com", "firefox", "x") == "", "se si vede, niente da aggiungere")
ver(not ragionamento.fallito("pc_apri", "Aperto https://example.com in Firefox."), "un'apertura riuscita resta riuscita")
ver([S.quale_browser(x) for x in ("Firefox", "microsoft edge", "Chromium", "brave browser", "Google Chrome", "vivaldi", "", "boh")]
    == ["firefox", "edge", "chrome", "brave", "chrome", "vivaldi", "", ""], "i browser si riconoscono da come li chiama l'utente")

# ------------------------------------------------------------------ le tendine disegnate, il mouse, gli schermi
menu_aperto = [el("ComboBox", "Pagamento", 200, 100), el("ListItem", "Contanti", 200, 130), el("ListItem", "Bonifico", 200, 150), el("ListItem", "Carta", 200, 170)]
pg = Pg()
with finto(elementi, _interroga=lambda **_k: {"elementi": menu_aperto}), finto(riscontro, com_era=lambda: {"elementi": menu_aperto[:1]}), finto(mano, mio=lambda: None):
    r = S._dalla_tendina(pg, menu_aperto[0], "Bonifico")
    ver(r == "Scelto «Bonifico» in «Pagamento»" and pg.fatti == [("click", 200, 150)], "una tendina aperta: clicca la voce giusta", (r, pg.fatti))
    pg = Pg()
    try:
        S._dalla_tendina(pg, menu_aperto[0], "Assegno"); ver(False, "la voce non c'e': lo dice")
    except elementi.Errore as exc:
        ver(pg.fatti == [("press", "esc")] and "Contanti" in str(exc), "la voce non c'e': la richiude e dice quali ci sono", (pg.fatti, exc))
with finto(elementi, _interroga=lambda **_k: {"elementi": [*menu_aperto, el("Edit", "", 200, 100)]}), finto(riscontro, com_era=lambda: {"elementi": menu_aperto[:1]}):
    ver(S._dalla_tendina(Pg(), menu_aperto[0], "Altro") == "", "dove si puo' anche scrivere, si scrive")

viaggi = []
with finto(S, _pg=lambda: Pg(), _punto_jack=lambda x, y: (x, y), _dopo=lambda _s: "", _porta=lambda dove, durata, punto=None: viaggi.append(durata(*dove(None))) or dove(None)), \
        finto(riscontro, riquadro=lambda: (100, 100, 300, 400), prima=lambda: None, posa=lambda *_a: None), finto(mano, mio=lambda: None):
    S.clicca({"x": 200, "y": 200}); S.clicca({"x": 800, "y": 200})
ver(viaggi == [S.DRITTO, 0.5], "su un menu appena aperto il mouse va dritto: passando piano sopra quello accanto aprirebbe un altro menu", viaggi)

pezzi = [{"left": 1920, "top": 0, "width": 1920, "height": 1080}, {"left": 0, "top": 0, "width": 1920, "height": 1080}, {"left": 0, "top": 0, "width": 1920, "height": 1080}]
with finto(S, SU_LINUX=True, mac=types.SimpleNamespace(SU_MAC=False)):
    ver(S._ordina(pezzi) == [(1920, 0, 1920, 1080), (0, 0, 1920, 1080)], "su Linux il principale e' quello che dice il sistema, e uno schermo detto due volte conta una volta", S._ordina(pezzi))
with finto(S, SU_LINUX=False):
    ver(S._ordina(pezzi) == [(0, 0, 1920, 1080), (1920, 0, 1920, 1080)], "altrove e' quello che parte da zero")

# ------------------------------------------------------------------ aspettare senza tenere il mouse
prestiti, foto_chieste = [], []
o = Orologio()
with finto(S, time=o, _c_e_scritto=lambda _v, con_foto: foto_chieste.append((con_foto, len(prestiti))) or ("elenco" if o.ora > 1006 else ""), _jack=lambda *_a: {"testo": "ecco"}), \
        finto(turno_schermo, presta=lambda: prestiti.append(o.ora)), finto(cornice, passo=lambda _t: 1, esito=lambda *_a: None, fermato=lambda: False):
    r = S._attendi({"testo": "Fatto!", "secondi": 60})
ver("si vede" in r["testo"] and len(prestiti) == 1 and prestiti[0] < 1000.5, "mentre aspetta una scritta lo schermo lo usano le altre chat, da subito", (r, prestiti))
ver(all(n for con, n in foto_chieste if con), "e l'immagine si legge solo dopo averlo prestato", foto_chieste[:4])
o = Orologio()   # «aspetta che sparisca Installazione in corso», e il programma intanto non risponde: non e' sparita, non si sa (24/12/2026)
with finto(S, time=o, _c_e_scritto=lambda _v, _c: None if o.ora < 1008 else "elenco" if o.ora < 1015 else "", _jack=lambda *_a: {"testo": "ecco"}), \
        finto(turno_schermo, presta=lambda: None), finto(cornice, passo=lambda _t: 1, esito=lambda *_a: None, fermato=lambda: False):
    r = S._attendi({"testo": "Installazione in corso", "secondi": 60, "sparisce": True})
ver("non c'e' piu'" in r["testo"] and o.ora >= 1015, "un programma che non risponde non vuol dire che la scritta e' sparita", (r, o.ora))


def sordo(**_k):
    raise elementi.Impegnato("non risponde")


with finto(elementi, _interroga=sordo), finto(posto, mio=lambda: None, _davanti=lambda: 5), finto(riscontro, _scritte=lambda _v: False):
    ver(S._c_e_scritto("Finito", False) is None, "e chi guarda lo dice: non si sa")

# ------------------------------------------------------------------ che cosa si ricorda, e di chi
ver(ricordo._OSPITE.match("ApplicationFrameHost.exe") and ricordo._OSPITE.match("python3.12") and ricordo._OSPITE.match("soffice.bin") and not ricordo._OSPITE.match("excel.exe"),
    "i programmi che girano sotto un nome di altri si riconoscono dal titolo")
buia = Image.new("RGB", (40, 30))
with finto(foto, schermi=lambda: [{"left": 0, "top": 0, "width": 40, "height": 30}], prendi=lambda *_a: buia):
    with finto(S, finestra_davanti=lambda: ""):
        try:
            sistema._prova_foto(); ver(False, "scrivania nera e niente di aperto: non si sa")
        except sistema._NonSiSa:
            ver(True, "scrivania nera e niente di aperto: non si sa")
    with finto(S, finestra_davanti=lambda: "Blocco note"):
        ver(sistema._prova_foto() is False, "nera con una finestra davanti: le foto qui non vanno")

# ------------------------------------------------------------------ «apri Firefox» a comando diretto: niente bugie
def veloce(risposta):
    async def schermo(*_a):
        return risposta
    return asyncio.run(pc_veloce.fai({}, {"fa": "apri", "cosa": "firefox"}, "PC1", schermo, schermo, lambda *_a: None))


t = veloce("NON APERTO (per ora): ho chiesto a Firefox di aprire firefox, ma la sua finestra non si vede.\n\nAdesso, finestra «Blocco note»")
ver(t and t.startswith("Ho avviato") and "non vedo ancora" in t, "partito ma non si vede: non dice «ho aperto», e non lo apre due volte", t)
t = veloce("Aperto Firefox.\n\nAdesso, finestra «Pagina iniziale — Mozilla Firefox»")
ver(t == "Ho aperto Firefox su PC1.", "si vede: «ho aperto»", t)


# ---- «Esporta elenco...»: i puntini aprono una finestra, e su un PC lento arriva dopo: non se ne aprono due (25/12/2026)
VECCHIO = {"elementi": [{"t": "Button", "n": "Salva"}, {"t": "MenuItem", "n": "Esporta elenco..."}]}
PROGRAMMI_FINTI = {10: ("gestionale.exe", "", "Fatture"), 11: ("gestionale.exe", "#32770", "Salva con nome"), 12: ("wsl.exe", "", "finestra nera"), 20: ("chrome.exe", "", "Notizie")}


def in_arrivo(e, davanti=10, adesso=10, ora=VECCHIO, windows=True):
    S._IN_ARRIVO.clear()
    with finto(S, WINDOWS=windows), finto(S.mac, altrove=lambda: not windows), finto(posto, _davanti=lambda: adesso), finto(S.pc_guardia, finestra=lambda h: PROGRAMMI_FINTI.get(h, ("", "", ""))), \
            finto(riscontro, ultimo_letto=lambda: ora):
        return S._non_ancora(e, davanti, VECCHIO), dict(S._IN_ARRIVO)


detto, segnata = in_arrivo({"t": "MenuItem", "n": "Esporta elenco..."})
ver("non si vede ancora" in detto and "prima di sceglierla di nuovo" in detto and segnata, "la finestra promessa dai puntini non c'e' ancora: lo dice", (detto, segnata))
for nome_, chiamata in (("se e' gia' comparsa no", dict(e={"t": "MenuItem", "n": "Esporta elenco..."}, adesso=11)), ("senza puntini no", dict(e={"t": "MenuItem", "n": "Salva"})), ("su Mac no: si apre dentro", dict(e={"t": "MenuItem", "n": "Stampa…"}, windows=False)),
                        ("se si e' aperta dentro alla stessa finestra no", dict(e={"t": "MenuItem", "n": "Trova..."}, ora={"elementi": [*VECCHIO["elementi"], {"t": "Edit", "n": "Cerca"}, {"t": "Button", "n": "Avanti"}]})),
                        ("«Continua a leggere...» in una pagina no", dict(e={"t": "Button", "n": "Continua a leggere..."}, davanti=20, adesso=20)), ("una riga che finisce coi puntini no", dict(e={"t": "ListItem", "n": "Verbale della riun..."}))):
    ver(in_arrivo(**chiamata) == ("", {}), nome_, in_arrivo(**chiamata))
ver(in_arrivo({"t": "Button", "n": "Sfoglia…"})[1], "vale anche per il pulsante «Sfoglia…» di un programma")


def la_risceglie(nome, arriva, dopo_quanti=2, vecchia=0.0):
    S._IN_ARRIVO.clear()
    S._IN_ARRIVO[S.insieme.chat_adesso() or ""] = {"nome": S._piatto("Esporta elenco..."), "hwnd": 10, "quando": S.time.time() - vecchia}
    giri, orologio = [], [1000.0]
    ferma = types.SimpleNamespace(time=lambda: orologio[0], sleep=lambda s: orologio.__setitem__(0, orologio[0] + s))
    S._IN_ARRIVO[S.insieme.chat_adesso() or ""]["quando"] = 1000.0 - vecchia
    with finto(S, time=ferma, _dopo=lambda _p: "\n\nAdesso, finestra «Salva con nome»"), finto(posto, _davanti=lambda: giri.append(1) or (arriva if len(giri) > dopo_quanti else 10)), \
            finto(S.pc_guardia, finestra=lambda h: PROGRAMMI_FINTI.get(h, ("", "", ""))):
        return S._era_in_arrivo(nome), orologio[0] - 1000.0


detto, quanto = la_risceglie("Esporta elenco...", 11)
ver("non l'ho scelto un'altra volta" in detto and "Salva con nome" in detto and quanto < 1, "la sceglie di nuovo, e intanto la finestra arriva: basta quella", (detto, quanto))
ver(la_risceglie("Esporta elenco...", 12) == ("", la_risceglie("Esporta elenco...", 12)[1]) and la_risceglie("Esporta elenco...", 12)[1] < 7, "una finestra di un altro programma non e' la sua, e dopo sei secondi la risceglie", la_risceglie("Esporta elenco...", 12))
ver(la_risceglie("Nuovo cliente...", 11) == ("", 0.0) and la_risceglie("Esporta elenco...", 11, vecchia=60) == ("", 0.0), "un'altra voce, o un minuto dopo: nessuna attesa")
S._IN_ARRIVO.clear()

# ---- scrivere con una tendina aperta sopra: il primo clic la chiude e basta
def scrive_in(campo, prima, sente, dice=True):
    """I clic fatti, e quanto ha aspettato: «sente» = dopo quale clic il cursore arriva davvero (0 = mai)."""
    clic, attese = [], []

    def aspetta(quanto=0.7):
        attese.append(quanto)
        return bool(sente) and len(clic) >= sente - 1
    with finto(elementi, aspetta_cursore=aspetta, altro_campo=lambda *_a: ""), finto(posto, _davanti=lambda: 77), finto(mano, mio=lambda: None), \
            finto(riscontro, com_era=lambda: {"elementi": prima}):
        S._cursore_giusto(types.SimpleNamespace(click=lambda x, y: clic.append((x, y))), campo, 200, 40)
    return clic, attese


S._NON_DICE.clear()
nome, voce = el("Edit", "Nome", 200, 40, 160, 24), el("MenuItem", "Milano", 200, 90, su=True)
clic, attese = scrive_in(nome, [nome, voce], 2)
ver(clic == [(207, 40)] and attese[0] < 0.3, "tendina aperta sopra: riclicca subito, un po' piu' in la'", (clic, attese))
clic, attese = scrive_in(nome, [nome, voce], 1)
ver(not clic, "se il clic e' arrivato non riclicca", clic)
clic, attese = scrive_in(nome, [nome], 1)
ver(not clic and attese == [0.7], "senza niente sopra: aspetta come prima, e un clic basta", (clic, attese))
clic, attese = scrive_in(el("ComboBox", "Citta'", 200, 40, 160, 24), [nome], 0)
ver(not clic, "una tendina non si riclicca: si richiuderebbe", clic)
# Un'aggiunta in un campo gia' pieno va in fondo, non dov'e' caduto il clic (25/12/2026)
frase = "Cliente dal 2019, preferisce essere chiamato la mattina presto"
ver(S._in_mezzo_al_testo({"t": "Edit", "v": frase, "z": (170, 50, 470, 76)}), "il clic nel centro cade dentro alla frase: il cursore va portato in fondo")
ver(not S._in_mezzo_al_testo({"t": "Edit", "v": "1", "z": (170, 50, 470, 76)}), "un numero corto in un campo largo: il cursore ci va gia' (e chi sceglie tutto da solo non viene disturbato)")
ver(S._in_mezzo_al_testo({"t": "Edit", "v": "Cliente dal 2019", "z": (170, 50, 470, 176)}), "un riquadro di tante righe: sempre in fondo")
ver(not S._in_mezzo_al_testo({"t": "Edit", "v": "  /  /    ", "z": (170, 50, 200, 76)}) and not S._in_mezzo_al_testo({"t": "Edit", "v": "", "z": (170, 50, 470, 176)}), "vuoto, o con la sola maschera di una data: resta dov'e'")
ver(not S._in_mezzo_al_testo({"t": "ComboBox", "v": frase, "z": (170, 50, 470, 76)}) and not S._in_mezzo_al_testo({"t": "Edit", "v": frase}), "in una tendina no: «Fine» sceglierebbe l'ultima voce")
for sul_mac, incima, voluti in ((False, False, ["end", "ctrl+end"]), (True, False, ["ctrl+down"]), (False, True, ["ctrl+home"]), (True, True, ["ctrl+up"])):
    premuti = []
    with finto(S.mac, SU_MAC=sul_mac), finto(mano, mio=lambda: None):
        S._in_fondo(types.SimpleNamespace(hotkey=lambda *t: premuti.append("+".join(t)), press=premuti.append), incima)
    ver(premuti == voluti, f"i tasti per andare {'in cima, sopra la firma,' if incima else 'in fondo'} {'sul Mac' if sul_mac else 'su Windows e Linux'}", premuti)


def si_aggiunge(testo, c_e, tipo="Edit", alto=26, nome_="Note", seguito=False, detto=..., posta=True):
    """-> (che cosa si batte davvero, i tasti premuti prima). «detto»: quello che il programma dice di avere scritto (None = non lo dice)."""
    premuti = []
    with finto(S.mac, SU_MAC=False), finto(mano, mio=lambda: None), finto(elementi, testo_col_cursore=lambda *_a: c_e if detto is ... else detto):
        return S._si_aggiunge(types.SimpleNamespace(hotkey=lambda *t: premuti.append("+".join(t)), press=premuti.append),
                              {"t": tipo, "n": nome_, "v": " ".join(c_e.split()), "z": (170, 50, 470, 50 + alto)}, testo, seguito, posta), premuti


for nome_, dati, voluto in (
        ("in un elenco va sulla sua riga", ("uova", "pane\nlatte", "Document", 400), ("\nuova", ["end", "ctrl+end"])),
        ("se l'ultima riga e' gia' finita non ne lascia una vuota", ("uova", "pane\nlatte\n", "Document", 400), ("uova", ["end", "ctrl+end"])),
        ("in una riga sola ci vuole uno spazio", ("Maria", "Anna"), (" Maria", ["end", "ctrl+end"])),
        ("sopra la firma di una mail", ("Ciao Marta", "\n\n-- \nPiero", "Document", 400), ("Ciao Marta", ["ctrl+home"])),
        ("sopra la firma, staccato se la riga vuota non c'e'", ("Ciao Marta", "-- \nPiero", "Document", 400), ("Ciao Marta\n\n", ["ctrl+home"])),
        ("in un messaggio cominciato non va a capo", ("arrivo", "ciao", "Edit", 60, "Scrivi un messaggio"), (" arrivo", ["end", "ctrl+end"])),
        ("un numero in piu' in un campo largo non tocca niente", ("5", "1"), ("5", [])),
        ("il resto di una scritta interrotta va attaccato", ("namaria", "An", "Edit", 26, "Nome", True), ("namaria", []))):
    ver(si_aggiunge(*dati) == voluto, nome_, si_aggiunge(*dati))
for v, c_e, testo, si in (("preferisce il piano alto", "preferisce il piano alto", "preferisce il piano alto; culla", True), ("pane latte", "pane\nlatte", "pane\nlatte\nuova", True), ("a" * 285, None, "a" * 285 + " fine", False),
                          ("a" * 285, "a" * 285 + " il resto della lettera", "a" * 285 + " fine", False), ("pane", None, "pane e latte", True), ("pane", None, "uova", False)):
    with finto(elementi, testo_col_cursore=lambda *_a, c_e=c_e: c_e):
        ver(S._tutto_intero({"t": "Edit", "v": v}, testo) is si, f"«{v[:24]}» → «{testo[-24:]}»: {'il valore nuovo, tutto intero' if si else 'si aggiunge: di quello che non si vede non si butta niente'}")
# una scritta fermata a meta' e' di quella chat, in quella finestra, e il resto e' il suo resto: la riga di un'altra chat ci finiva attaccata (25/12/2026)
S._INTERROTTO.clear()
S._INTERROTTO["chat A"] = (77, "ni sera alle otto")
for chat, finestra, testo, si in (("chat A", 77, "ni sera alle otto", True), ("chat A", 77, " ni sera alle otto", True), ("chat A", 77, "uova", False), ("chat A", 78, "ni sera alle otto", False), ("chat B", 77, "ni sera alle otto", False)):
    with finto(S.insieme, chat_adesso=lambda chat=chat: chat):
        ver(S._a_meta(finestra, testo) is si, f"{chat}, finestra {finestra}, «{testo}»: {'e il resto' if si else 'e una riga nuova'}")
S._INTERROTTO.clear()
with finto(S.mac, SU_MAC=False), finto(mano, mio=lambda: None), finto(elementi, testo_col_cursore=lambda *_a: "Gentile signore,\nle scrivo"):
    premuti = []
    r = S._si_aggiunge(types.SimpleNamespace(hotkey=lambda *t: premuti.append("+".join(t)), press=premuti.append), {"t": "Document", "n": "Editor", "v": "Gentile signore, le scrivo", "z": (0, 0, 900, 600)}, "Reclamo", cima=True)
ver(r == "Reclamo\n" and premuti == ["ctrl+home"], "un titolo va in cima, sulla sua riga", (r, premuti))
ver(si_aggiunge("uova", "\npane\nlatte", "Document", 400, posta=False) == ("\nuova", ["end", "ctrl+end"]), "un elenco che comincia con una riga vuota non e' una mail con la firma: si va in fondo")
ver(si_aggiunge("uova", "due litri di latte parzialmente scremato, pane di segale e altre cose", "Document", 400, detto=None)[0] == "\nuova", "senza sapere dove finisce la riga non si decide che la frase va avanti")
ver(si_aggiunge("uova", "pane latte", "Document", 400, detto=None) == ("\nuova", ["end", "ctrl+end"]), "se il programma non dice come finisce il testo vale quello che si legge nell'elenco")
for nome_, visti, quanto, volte in (("il testo battuto si aspetta finche' non e' arrivato tutto", ["", "Ada V", "Ada Verdo", "Ada Verdolini"], (0.0, 0.4), 4), ("se c'e' gia' tutto non si aspetta", ["Ada  verdolini"], (0.0, 0.1), 1),
                                    ("se il programma non lo dice non si aspetta", [None], (0.0, 0.1), 1), ("un campo che resta com'era si aspetta poco", ["altro"], (0.25, 0.6), None), ("uno che resta vuoto ancora meno", [""], (0.1, 0.35), None)):
    letti, resto, inizio = [], list(visti), time.monotonic()
    with finto(elementi, testo_col_cursore=lambda *_a: letti.append(resto[0]) or (resto.pop(0) if len(resto) > 1 else resto[0])):
        S._arrivato("Ada Verdolini")
    ci = time.monotonic() - inizio
    ver(quanto[0] <= ci <= quanto[1] and volte in (None, len(letti)), nome_, (round(ci, 2), len(letti)))
ver(S._pieno({"t": "Edit", "v": "ciao"}) and not S._pieno({"t": "Edit", "v": "  /  /  "}) and not S._pieno({"t": "ComboBox", "v": "ciao"}) and not S._pieno({"t": "Edit", "v": "ciao", "data": 1}), "vale solo per i campi di testo che hanno gia' qualcosa")
with finto(S.pc_guardia, finestra=lambda _q: ("windowsterminal.exe", "CASCADIA_HOSTING_WINDOW_CLASS", "PowerShell"), puntato=lambda *_a: [{"t": "Document", "n": "PowerShell", "p": False, "v": "PS C:\\> dir"}]):
    ver(S.pc_guardia.in_un_terminale(1), "in un terminale non si aggiunge nessun «a capo»: farebbe partire il comando")
with finto(S.pc_guardia, finestra=lambda _q: ("notepad.exe", "Notepad", "spesa - Blocco note"), puntato=lambda *_a: [{"t": "Document", "n": "Editor di testo", "p": False, "v": "pane"}]):
    ver(not S.pc_guardia.in_un_terminale(1), "il Blocco note non e' un terminale")
ver(77 not in S._NON_DICE, "e non decide per tutta la finestra", S._NON_DICE)
scrive_in(nome, [nome], 0)
clic, attese = scrive_in(nome, [nome], 0)
ver(not clic and sum(attese) <= 0.1, "una finestra che non dice dov'e' il cursore: la seconda volta non lo aspetta piu'", (clic, attese))
scrive_in(nome, [nome], 1)
ver(77 not in S._NON_DICE, "e se poi lo dice si torna a crederle", S._NON_DICE)


# ------------------------------------------------------------------ i nomi nelle pagine: via le scorciatoie, non le parole che ci somigliano
corti = {"Salva con nome… Ctrl+Maiusc+S": "salva con nome", "Esci Alt+F4": "esci", "Chiudi ⇧⌘W": "chiudi", "Ingrandisci Ctrl++": "ingrandisci", "Aiuto F1": "aiuto",
         "Email *": "email", "Nome (obbligatorio) *:": "nome", "Aggiorna Windows": "aggiorna windows", "Soluzione alternativa": "soluzione alternativa",
         "Tasto Win 11": "tasto win 11", "...": "..."}
ver({t: pc_pagina.corto(t) for t in corti} == corti, "«Salva con nome… Ctrl+S» e' «salva con nome», ma «Aggiorna Windows» resta intero",
    {t: pc_pagina.corto(t) for t in corti if pc_pagina.corto(t) != corti[t]})


# ------------------------------------------------------------------ aspettare una scritta mentre lavora un'altra chat
def cerca_scritta(c_e_in, altra=True, davanti=9):
    lette = []

    def interroga(finestra=0, **_k):
        lette.append(finestra)
        return {"elementi": [el("Text", c_e_in.get(finestra, "altro"))]}
    foto_lette = []
    with finto(posto, mio=lambda: types.SimpleNamespace(finestra=5), _davanti=lambda: davanti), finto(S.insieme, chat_adesso=lambda: "a"), \
            finto(S.turno_schermo, un_altro=lambda: {"chat": "b"} if altra else None), finto(elementi, _interroga=interroga), \
            finto(riscontro, _scritte=lambda t: foto_lette.append(t) or []):
        return S._c_e_scritto("Finito", True), lette, foto_lette


esito, lette, foto_lette = cerca_scritta({0: "Finito"})
ver(esito == "" and 0 not in lette and not foto_lette, "davanti c'e' il lavoro di un'altra chat: guarda solo la sua finestra", (esito, lette, foto_lette))
esito, lette, foto_lette = cerca_scritta({5: "Finito"})
ver(esito == "elenco", "e li' la scritta la trova", (esito, lette))
esito, lette, foto_lette = cerca_scritta({0: "Finito"}, altra=False)
ver(esito == "elenco" and lette == [5, 0], "se lavora da sola guarda anche la domanda che le si e' aperta davanti", (esito, lette))
esito, lette, foto_lette = cerca_scritta({}, altra=False)
ver(foto_lette == ["Finito"], "e se i pulsanti non lo dicono legge l'immagine", foto_lette)


# ------------------------------------------------------------------ un riquadro disegnato (il menu del tasto destro di certi programmi)
def compare(pezzo, scritte, destro=False):
    letti = []
    with finto(riscontro, _dove_e_cambiata=lambda *_a: pezzo, _leggi_pezzo=lambda p: letti.append(p) or scritte, _COMPARSO=collections.OrderedDict()), \
            finto(S, _geometria=lambda: (0, 0, 1920, 1080)):
        return riscontro.comparse((1, 1, None, (0, 0, 1000, 800)), (1, 1, None, (0, 0, 1000, 800)), {"elementi": [el("Button", "Apri")]}, destro), letti


nuove, letti = compare((400, 300, 600, 500), ["Apri", "Copia indirizzo", "Salva immagine", "|"])
ver(nuove == ["Copia indirizzo", "Salva immagine"], "si apre un menu disegnato: dice solo le scritte nuove", nuove)
ver(compare((400, 300, 600, 500), ["Copia"])[0] == [] and compare((400, 300, 600, 500), ["Copia"], destro=True)[0] == ["Copia"],
    "una scritta sola non basta, a meno che non si sia premuto il tasto destro")
ver(compare((0, 0, 1000, 790), ["Uno", "Due", "Tre"])[0] == [], "se cambia quasi tutta la finestra non e' un menu")
ver(compare((800, 600, 1000, 800), ["Uno", "Due"])[1] == [(800, 600, 1320, 1080)], "un menu che esce dal bordo della finestra si legge tutto", compare((800, 600, 1000, 800), ["Uno", "Due"])[1])


# ------------------------------------------------------------------ Mac: finestre e menu che non si trovano per la via solita
class AX:
    """Un pezzo di finestra del Mac: solo gli attributi che servono."""
    def __init__(self, **k):
        self.k = k


sotto = {}
AS = types.SimpleNamespace(AXUIElementCreateApplication=lambda pid: sotto["app"], AXUIElementCreateSystemWide=lambda: "tutto",
                           AXUIElementCopyElementAtPosition=lambda _s, x, y, _n: (0, sotto["punti"].get((x, y))) if (x, y) in sotto["punti"] else (-1, None))
with finto(mac_vero, finestre=lambda: [{"numero": 3, "x": 50, "y": 60, "pid": 7, "app": "TextEdit"}], _attributo=lambda _a, e, n: e.k.get(n),
           _coppia=lambda _a, v, _t: v, _testo=lambda v: str(v or ""), posizione=lambda: (100, 100)):
    giusta, altra = AX(AXPosition=(51, 61)), AX(AXPosition=(300, 300))
    sotto["app"] = AX(AXWindows=[altra, giusta], AXFocusedWindow=altra)
    ver(mac_vero._quella_finestra(AS, 3)[3] is giusta, "Mac: la finestra si riconosce da dove sta")
    sotto["app"] = AX(AXWindows=[], AXFocusedWindow=altra)
    ver(mac_vero._quella_finestra(AS, 3)[2:] == ("TextEdit", altra), "se e' il foglio «vuoi salvare?» attaccato alla sua, legge quella")
    sotto["app"] = AX(AXWindows=[])
    try:
        mac_vero._quella_finestra(AS, 3)
        ver(False, "se il programma non dice niente, lo dice")
    except mac_vero.ErroreMac:
        ver(True, "se il programma non dice niente, lo dice")
    m = AX(AXRole="AXMenu")
    sotto["punti"] = {(108.0, 91.0): AX(AXRole="AXStaticText", AXParent=AX(AXRole="AXMenuItem", AXParent=m))}
    ver(mac_vero._menu_sotto_il_mouse(AS) == [m], "Mac: il menu del tasto destro lo trova accanto al mouse")
    sotto["punti"] = {(108.0, 109.0): AX(AXRole="AXButton", AXParent=m)}
    ver(mac_vero._menu_sotto_il_mouse(AS) == [], "e un pulsante li' sotto non e' un menu")


# ------------------------------------------------------------------ Linux: gli schermi li dice il sistema
from app import strato  # noqa: E402

with finto(strato, SU_LINUX=True, mac=types.SimpleNamespace(SU_MAC=False, altrove=lambda: True, schermi=lambda: [(0, 0, 1920, 1080), (1920, 0, 1280, 1024)])):
    ver([tuple(s.values()) for s in foto.schermi()] == [(0, 0, 1920, 1080), (1920, 0, 1280, 1024)], "Linux: due monitor sono due schermi", foto.schermi())


# ------------------------------------------------------------------ il browser che la persona usa davvero
class Registro:
    HKEY_CURRENT_USER = 1

    def __init__(self, progid):
        self.progid = progid

    def OpenKey(self, *_a):  # noqa: N802
        if self.progid is None:
            raise OSError
        return contextlib.nullcontext()

    def QueryValueEx(self, *_a):  # noqa: N802
        return self.progid, 1


def predefinito(progid):
    era = sys.modules.get("winreg")
    sys.modules["winreg"] = Registro(progid)
    try:
        with finto(dove_app, os=types.SimpleNamespace(name="nt"), mac=types.SimpleNamespace(altrove=lambda: False)):
            return dove_app.browser_predefinito()
    finally:
        sys.modules.pop("winreg") if era is None else sys.modules.update(winreg=era)


trovati = [predefinito(p) for p in ("ChromeHTML", "MSEdgeHTM", "FirefoxURL-308046B0AF4A39CB", "BraveHTML", "MaxthonHTML", None)]
ver(trovati == ["chrome", "edge", "firefox", "brave", "altro", ""], "riconosce il browser scelto in Windows, anche Firefox e Brave", trovati)


def apre_gmail(browser="", predef="firefox", installati=("firefox", "chrome")):
    aperti = []
    with finto(dove_app, cerca_aperto=lambda *_a, **_k: [], browser_predefinito=lambda: predef, ricordo=lambda _c: {}, ricorda=lambda *_a, **_k: None,
               _profilo_per=lambda *_a: ("", "", []), _apri_sito=lambda _s, b, _p: aperti.append(b), _aspetta=lambda *_a: None, leggi=lambda *_a: {"elementi": []},
               chiede_accesso=lambda _d: "", _fine=lambda r, _d: " ".join(r), _prova_app=lambda _s: ("manca", None, "")), \
            finto(dove_app.ps, _eseguibile_browser=lambda b: f"/{b}" if b in installati else ""), finto(cornice, passo=lambda _t: 1, esito=lambda *_a: None):
        racconto = dove_app.vai("gmail", browser)
    return aperti, racconto


ver(apre_gmail()[0] == ["firefox"], "chi usa Firefox si ritrova Gmail in Firefox, non in Chrome", apre_gmail())
ver(apre_gmail("firefox", predef="chrome")[0] == ["firefox"], "«aprilo in Firefox» apre Firefox", apre_gmail("firefox", predef="chrome"))
ver(apre_gmail("firefox", predef="chrome", installati=("chrome",))[0] == ["chrome"], "se Firefox non c'e' usa quello che c'e'", apre_gmail("firefox", predef="chrome", installati=("chrome",)))
ver(apre_gmail(predef="altro")[0] == [""], "un browser che Jack non conosce: lo apre il sistema, nel suo", apre_gmail(predef="altro"))

# --- lo stop d'emergenza e' la freccia in un angolo: ce la porta l'utente, mai Jack
SPOSTATE = []
with finto(mano, _angoli=lambda: [(0, 0), (1919, 0), (0, 1079), (1919, 1079)], _cursore=lambda: tuple(SPOSTATE[-1]) if SPOSTATE else (0, 0), _sposta=lambda x, y: SPOSTATE.append((x, y)), _sente=lambda: False):
    ver([mano.mai_in_angolo(*p) for p in ((0, 0), (1919, 1079), (1, 1078), (0, 500), (640, 360))] == [(4, 4), (1915, 1075), (4, 1075), (0, 500), (640, 360)],
        "un punto nell'angolo diventa quello accanto, gli altri restano", [mano.mai_in_angolo(*p) for p in ((0, 0), (1919, 1079), (1, 1078), (0, 500), (640, 360))])
    mano.nuova_richiesta()   # la freccia era gia' li' quando l'utente ha chiesto
    mano.lascia_l_angolo()
    ver(SPOSTATE == [(4, 4)], "la freccia parcheggiata nell'angolo non ferma Jack: al primo gesto si sposta", SPOSTATE)
    SPOSTATE.append((0, 0))  # e adesso ce la porta l'utente
    mano.lascia_l_angolo()
    ver(SPOSTATE[-1] == (0, 0), "quella che ci arriva dopo e' lo stop vero, e resta")
    mano._PARCHEGGIATA.clear()
with finto(S, _FOTO_DI={}, _geometria=lambda: (0, 0, 1280, 720), _scala=lambda _l: 1.0, _su_uno_schermo=lambda *_p: True), finto(mano, _angoli=lambda: [(0, 0), (1279, 0), (0, 719), (1279, 719)]):
    ver(S._punto_jack(0, 0) == (4, 4) and S._punto_jack(100, 0) == (100, 0) and S._punto_jack(1279, 719) == (1275, 715), "nemmeno trascinando «da 0, 0»")

# --- un menu che si chiude fra due gesti si riapre da solo, una volta
from app import pc_guardia, tastiera  # noqa: E402
def el(n, t="Button", x=10, y=10, s=""):  # noqa: E302
    return {"n": n, "t": t, "x": x, "y": y, "z": (0, 0, 1, 1), "v": "", "p": False, "c": False, "s": s}


CHIUSO, APERTO = [el("File", "MenuItem"), el("Vista", "MenuItem", 90)], [el("File", "MenuItem"), el("Vista", "MenuItem", 90), el("Stampa", "MenuItem", 10, 60), el("Salva", "MenuItem", 10, 40)]
SCENA = {"aperto": False, "clic": []}


def porta_su(a, scrivere=False):
    voci = APERTO if SCENA["aperto"] else CHIUSO
    e = next((x for x in voci if x["n"] == a.get("nome")), None)
    if not e:
        raise S.ErroreSchermo("Numero e nome non corrispondono") from elementi.Errore("x")
    a["_elemento"] = e
    return e, e["x"], e["y"]


def letto():
    return {"elementi": APERTO if SCENA["aperto"] else CHIUSO, "hwnd": 7, "finestra": "Paint"}


class Dito:
    def click(self, x, y, **_k):
        voci = APERTO if SCENA["aperto"] else CHIUSO
        e = next(v for v in voci if (v["x"], v["y"]) == (x, y))
        SCENA["clic"].append(e["n"])
        SCENA["aperto"] = e["n"] == "File"


with (finto(S, _pg=lambda: Dito(), _porta_su=porta_su, _dopo=lambda _s: ""), finto(posto, _davanti=lambda: 7), finto(pc_guardia, premi=lambda *_a: None, clicca=lambda *_a: None),
      finto(riscontro, ultimo_letto=letto, prima=lambda: None, posa=lambda *_a: None), finto(mano, mio=lambda *_a, **_k: None)):
    S._APERTI.clear()
    S.clicca_elemento({"nome": "File"})
    SCENA["aperto"] = False    # il menu si chiude da solo
    detto = S.clicca_elemento(a := {"nome": "Stampa"})
    ver(SCENA["clic"] == ["File", "File", "Stampa"] and "Cliccato «Stampa»" in detto and a["_elemento"]["n"] == "Stampa", "«File» si era richiuso: lo riapre e clicca «Stampa»", (SCENA["clic"], detto))
    # solo il numero, e la voce era di un menu a tendina: la si sceglie li' dentro, senza riaprirlo col mouse (24/12/2026: «Città», e «Sabaudia» non si riusciva a prendere)
    scritti = []
    S._APERTI["x" if S.insieme.chat_adesso() else ""] = {"da": "Città", "tendina": True, "voci": {"Sabaudia", "Roma"}, "hwnd": 7, "quando": time.time()}
    with finto(S, scrivi_testo=lambda a: scritti.append((a.get("nome"), a.get("testo"), a.get("numero"))) or "Scelto."), finto(elementi, nome_del_numero=lambda n: {13: "Sabaudia"}.get(n, "")):
        SCENA.update(aperto=False, clic=[])
        detto = S.clicca_elemento({"numero": 13, "nome": ""})
    ver(scritti == [("Città", "Sabaudia", None)] and detto == "Scelto." and SCENA["clic"] == [], "«clicca il 13», ma la tendina si era richiusa: sceglie Sabaudia in Città", (scritti, detto, SCENA["clic"]))
    S._APERTI.clear()
    # la tendina non si e' mai aperta (o il clic si e' perso), ma l'elenco dice le sue scelte: «clicca Sabaudia» vuol dire sceglierla (25/12/2026)
    PAESE = {"t": "ComboBox", "n": "Paese", "x": 5, "y": 5, "o": ["Latina", "Sabaudia", "Terracina"]}
    scritti.clear()
    with finto(S, scrivi_testo=lambda a: scritti.append((a.get("nome"), a.get("testo"))) or "Scelto."):
        with finto(riscontro, ultimo_letto=lambda: {"hwnd": 7, "elementi": [*CHIUSO, PAESE]}):
            detto = S.clicca_elemento({"nome": "sabaudia"})
        ver(scritti == [("Paese", "sabaudia")] and detto == "Scelto." and SCENA["clic"] == [], "«clicca Sabaudia», e la tendina «Paese» e' chiusa: la sceglie li'", (scritti, detto, SCENA["clic"]))
        with finto(riscontro, ultimo_letto=lambda: {"hwnd": 7, "elementi": [*CHIUSO, PAESE, {**PAESE, "n": "Paese di nascita", "y": 60}]}):
            try:
                S.clicca_elemento({"nome": "Sabaudia"})
                ver(False, "due tendine con la stessa scelta")
            except S.ErroreSchermo:
                ver(len(scritti) == 1, "due tendine con la stessa scelta: non ne indovina una", scritti)
    SCENA.update(aperto=False, clic=[])
    try:
        S.clicca_elemento({"nome": "Esporta"})
        ver(False, "una voce che in quel menu non c'era")
    except S.ErroreSchermo:
        ver(SCENA["clic"] == [], "per una voce che in quel menu non c'era non si apre niente", SCENA["clic"])
    e = el("Newsletter", "CheckBox", 5, 5, "spuntata")
    with finto(S, _porta_su=lambda a, scrivere=False: (e, 5, 5)):
        detto = S.clicca_elemento({"nome": "Newsletter", "acceso": True})
        ver("era gia' cosi'" in detto and SCENA["clic"] == [], "«spunta la newsletter» che e' gia' spuntata: non si tocca", detto)

# il menu «Noleggi» si e' richiuso, e la voce chiesta e' «Registra un rientro» senza i puntini: si riapre lo stesso (25/12/2026)
aperti, chi = [], S.insieme.chat_adesso() or ""
with finto(S, clicca_elemento=lambda a: aperti.append(a["nome"])), finto(S.posto, _davanti=lambda: 7):
    for voluto, vera in (("Registra un rientro", "Registra un rientro..."), ("registra un rientro…", "Registra un rientro..."), ("Nuovo noleggio...", "Nuovo noleggio..."), ("noleggio", "Nuovo noleggio..."), ("noleggiare", ""), ("Esci", "")):
        S._APERTI[chi] = {"da": "Noleggi", "tendina": False, "voci": {"Noleggi di oggi...", "Nuovo noleggio...", "Registra un rientro..."}, "hwnd": 7, "quando": time.time()}
        a = {"nome": voluto}
        aperti.clear()
        ver(S._riapri(a) is bool(vera) and (not vera or a["nome"] == vera and aperti == ["Noleggi"]) and (bool(vera) or aperti == []), f"menu richiuso, «{voluto}»: {'si riapre da «Noleggi»' if vera else 'non si apre niente a caso'}", (a, aperti))
S._APERTI.clear()

# «6» nel menu «Interno» e' «6 - Testa Bruno», una sola; «Testa» sono due e lo si dice (25/12/2026)
VOCI = [{"n": n} for n in ("2 - Bassi Carla", "6 - Testa Bruno", "16 - Testa Maria")]
ver(elementi.la_voce({"n": "Interno"}, VOCI, "6")["n"] == "6 - Testa Bruno" and elementi.la_voce({"n": "Interno"}, VOCI, "interno 16")["n"] == "16 - Testa Maria", "una tendina si sceglie anche con la parola corta")
for no in ("Testa", "9"):
    try:
        ver(False, f"«{no}» nel menu", elementi.la_voce({"n": "Interno"}, VOCI, no))
    except elementi.Errore as e:
        ver("Si sceglie tra" in str(e) and "Testa Bruno" in str(e), f"«{no}»: non indovina, e dice le scelte", e)

print(f"\n{sum(esiti)} su {len(esiti)}")
sys.exit(0 if all(esiti) else 1)
