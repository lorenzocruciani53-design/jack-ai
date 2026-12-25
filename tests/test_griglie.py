"""Le tabelle enormi dei programmi Qt (app/griglie.py), con una tabella finta che risponde come quella vera: tutte le caselle, anche quelle che non si vedono, una alla volta. Si contano le
domande: leggere le righe in vista non deve costare di piu' se la tabella ne ha ventimila. Avvio: python tests/test_griglie.py"""
import os
import sys
import tempfile
import time

os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(), SUPABASE_URL="", SUPABASE_KEY="")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import elementi, elenchi_grandi, griglie, tabelle  # noqa: E402

errori = 0


def ok(nome, vero, che=""):
    global errori
    errori += not vero
    print(("OK   " if vero else "FAIL ") + nome + (f"  ->  {che}" if che != "" and not vero else ""))


class U:
    """I numeri di Windows: qui basta che siano diversi."""
    TreeScope_Children = 2


for i, nome in enumerate(("Table", "DataGrid", "Tree", "List", "ListItem", "DataItem", "TreeItem", "Header", "HeaderItem", "MenuBar", "Menu", "MenuItem", "Button", "SplitButton", "Edit", "Document", "Text",
                          "CheckBox", "RadioButton", "ComboBox", "ScrollBar", "TitleBar", "StatusBar", "Image", "Hyperlink", "Slider", "Spinner", "ProgressBar", "ToolTip", "Thumb", "Separator", "Group", "Window")):
    setattr(U, f"UIA_{nome}ControlTypeId", 50000 + i)
for i, nome in enumerate(("Grid", "GridItem", "Table", "SelectionItem")):
    setattr(U, f"UIA_{nome}PatternId", 10000 + i)
    setattr(U, f"IUIAutomation{nome}Pattern", nome)
for i, nome in enumerate(("Name", "ControlType", "BoundingRectangle", "HasKeyboardFocus", "SelectionItemIsSelected", "ToggleToggleState", "ExpandCollapseExpandCollapseState")):
    setattr(U, f"UIA_{nome}PropertyId", 30000 + i)


class R:
    def __init__(self, z):
        self.left, self.top, self.right, self.bottom = z


class Fila(list):
    Length = property(len)
    GetElement = list.__getitem__


class Cosa:
    """Un pezzo della finestra."""

    def __init__(self, tipo, z, figli=(), numero=(1,), modi=None, nome=""):
        self.CachedControlType = getattr(U, f"UIA_{tipo}ControlTypeId")
        self.CachedBoundingRectangle = self.CurrentBoundingRectangle = R(z)
        self.CachedName = self.CurrentName = nome
        self.figli, self.numero, self.modi = Fila(figli), numero, modi or {}

    def FindAllBuildCache(self, _quanto, _come, _cache):
        if self.CachedControlType == U.UIA_TableControlTypeId:
            raise AssertionError("nella tabella non si entra")
        return self.figli

    def GetRuntimeId(self):
        return self.numero

    def BuildUpdatedCache(self, _cache):
        return self

    def GetCurrentPattern(self, quale):
        p = next((p for n, p in self.modi.items() if getattr(U, f"UIA_{n}PatternId") == quale), None)
        return type("P", (), {"QueryInterface": lambda _s, _i: p})() if p else None


class Tabella:
    """Una QTableView: righe alte 30, intestazione di 24, sedici righe in vista. Conta quante caselle le si chiedono."""
    X, Y, LARGA, ALTA, TESTA = 100, 200, 100, 30, 24

    def __init__(self, righe, colonne=("Numero", "Cliente", "Stato"), scritto=None, nascoste=(), numero=(42, 7), vista=(100, 200, 500, 690)):
        self.CurrentRowCount, self.CurrentColumnCount, self.nomi, self.nascoste, self.numero, self.vista = righe, len(colonne), colonne, set(nascoste), numero, vista
        self.scritto = scritto or (lambda i, c: (f"2026/{i + 1:05d}", "Verdolini Mario" if i == righe * 3 // 4 else ("Rossetti Srl", "Bar Centrale", "Hotel Miramonti")[i % 3] + f" {i % 40}", "Pagata" if i % 2 else "")[c])
        self.cima, self.scelte, self.chieste, self.sorda, self.righe_per_colpo = 0, set(), 0, False, 3
        self.elemento = Cosa("Table", vista, numero=numero, modi={"Grid": self, "Table": self}, nome="Fatture")

    def alto(self, i):
        return self.vista[1] + self.TESTA + (sum(k not in self.nascoste for k in range(self.cima, i)) if self.nascoste and i >= self.cima else i - self.cima) * self.ALTA

    def GetCurrentColumnHeaders(self):
        return Fila(Cosa("Header", (self.vista[0] + c * self.LARGA, self.vista[1], self.vista[0] + (c + 1) * self.LARGA, self.vista[1] + self.TESTA), nome=n) for c, n in enumerate(self.nomi))

    def GetItem(self, i, c):
        self.chieste += 1
        if not 0 <= i < self.CurrentRowCount:
            return None
        z = (0, 0, 0, 0) if i in self.nascoste else (self.vista[0] + c * self.LARGA, self.alto(i), self.vista[0] + (c + 1) * self.LARGA, self.alto(i) + self.ALTA)
        x = Cosa("DataItem", z, modi={} if Scelta.manca else {"SelectionItem": Scelta(self, i)}, nome=self.scritto(i, c))
        x.CachedHasKeyboardFocus = False
        x.CurrentHasKeyboardFocus = i in self.scelte
        x.GetCachedPropertyValueEx = lambda p, _si: i in self.scelte if p == U.UIA_SelectionItemIsSelectedPropertyId else object()
        return x

    def rotella(self, _h, quale, w, _x, _y):
        if quale == 0x020A and not self.sorda:
            giri = ((w >> 16) + 0x8000 & 0xFFFF) - 0x8000
            pagina = (self.vista[3] - self.vista[1] - self.TESTA) // self.ALTA
            self.cima = max(0, min(self.CurrentRowCount - pagina, self.cima + max(-pagina, min(pagina, -giri // 120 * self.righe_per_colpo))))
        if quale == 0x0201:
            self.scelte = {self.cliccata}

    def nel_punto(self, _e, x, y):
        if not (self.vista[0] <= x < self.vista[2] and self.vista[1] + self.TESTA <= y < self.vista[3]):
            return None
        n, i = (y - self.vista[1] - self.TESTA) // self.ALTA, self.cima
        while i < self.CurrentRowCount:
            if i not in self.nascoste:
                if not n:
                    return i
                n -= 1
            i += 1
        return None


class Scelta:
    muta = manca = False

    def __init__(self, t, i):
        self.t, self.i = t, i

    def Select(self):
        if Scelta.muta:
            raise OSError("non ne e' capace")
        self.t.scelte = {self.i}

    CurrentIsSelected = property(lambda s: s.i in s.t.scelte)


class Auto:
    RawViewCondition = None

    def __init__(self, radice):
        self.radice = radice

    def ElementFromHandle(self, _h):
        return self.radice

    def CreateCacheRequest(self):
        return type("C", (), {"AddProperty": lambda *_a: None})()


def apri(*tabelle_):
    """La finestra finta: un riquadro dentro l'altro, con una barra, un campo e le tabelle."""
    dentro = Cosa("Group", (90, 90, 900, 800), [Cosa("Edit", (100, 100, 300, 120), numero=(1, 5)), *(t.elemento for t in tabelle_)], numero=(1, 3))
    radice = Cosa("Window", (80, 60, 950, 850), [Cosa("MenuBar", (80, 60, 950, 80), numero=(1, 2)), dentro], numero=(1, 1))
    elementi._uia = lambda: (U, Auto(radice), None)
    griglie.di_qt, griglie._barra = lambda _h: True, lambda _h: 17
    elenchi_grandi._posto = lambda _h: (80, 60, 950, 850)
    griglie._in_quel_punto = lambda e, x, y: next(t for t in tabelle_ if t.numero == e["chi"]).nel_punto(e, x, y)
    griglie._messaggio = tabelle_[0].rotella if tabelle_ else None
    griglie._nella_finestra = lambda _h, x, y: (x, y)
    griglie._RICORDATE.clear()
    return griglie.trova(77)


# ---- trovarla e leggere quello che si vede
t = Tabella(20000)
e, = apri(t)
ok("si trova la tabella senza entrarci, con quante righe ha", (e["quante"], e["tipo"], e["chi"]) == (20000, "tabella", (42, 7)) and t.chieste == 0, e)
ok("e la strada per arrivarci", e["strada"] == ((1, 3),), e["strada"])
righe = elenchi_grandi.righe(e)
intere = [v for v in righe if "cella" not in v]
ok("le righe in vista, sedici", [v["quale"] for v in intere] == list(range(16)), [v["quale"] for v in intere])
ok("con le caselle in fila e i nomi delle colonne", intere[1]["riga"] == "2026/00002 | Bar Centrale 1 | Pagata" and intere[1]["colonne"] == "Numero | Cliente | Stato", intere[1])
ok("quella vuota in fondo non si scrive", intere[0]["riga"] == "2026/00001 | Rossetti Srl 0", intere[0]["riga"])
ok("dice quali sono e quante ce ne sono in tutto", intere[0]["di"] == (1, 16, 20000), intere[0].get("di"))
ok("il clic cade dentro la prima casella", (intere[2]["x"], intere[2]["y"]) == (150, 200 + 24 + 75), (intere[2]["x"], intere[2]["y"]))
ok("le caselle si cliccano una per una", [(v["n"], v["x"]) for v in righe if v.get("cella") == intere[1]["id"]] == [("2026/00002", 150), ("Bar Centrale 1", 250), ("Pagata", 350)])
ok("quanto costa non dipende da quante righe ha", t.chieste < 60, t.chieste)
t.cima, t.scelte = 700, {702}
righe = [v for v in griglie.righe(apri(t)[0]) if "cella" not in v]
ok("scorsa: comincia da quella in vista", righe[0]["quale"] == 700 and righe[0]["n"] == "2026/00701", righe[0])
ok("quella scelta si vede", [v["quale"] for v in righe if v["s"] == "scelta"] == [702])
sopra, griglie._in_quel_punto = griglie._in_quel_punto, lambda *_a: None
e, = [griglie.trova(77)[0]]
t.chieste = 0
righe = [v for v in griglie.righe(e) if "cella" not in v]
ok("con un'altra finestra davanti si trovano lo stesso, a meta' per volta", righe[0]["quale"] == 700 and t.chieste < 90, (righe[0]["quale"], t.chieste))
ok("dodici righe, tutte in vista: si leggono come sempre", apri(Tabella(12)) == [])
poche = Tabella(21)
ok("ventuno, ma se ne vedono sedici: le altre si devono sapere", [v["di"] for v in elenchi_grandi.righe(apri(poche)[0]) if v.get("di")] == [(1, 16, 21)])
ok("in un programma che non e' Qt non si chiede niente", (setattr(griglie, "di_qt", lambda _h: False), griglie.trova(77))[1] == [])

# ---- righe tolte dal filtro, due tabelle, colonne spostate
t = Tabella(3000, nascoste=[i for i in range(3000) if i % 500 != 7])
righe = [v for v in griglie.righe(apri(t)[0]) if "cella" not in v]
ok("le righe nascoste da un filtro si saltano", [v["quale"] for v in righe] == [7, 507, 1007, 1507, 2007, 2507], [v["quale"] for v in righe])
prima, seconda = Tabella(100, numero=(42, 1), vista=(100, 100, 500, 290)), Tabella(100, numero=(42, 2), vista=(100, 300, 500, 490))
due = [v for e in apri(prima, seconda) for v in griglie.righe(e) if "cella" not in v]
ok("due tabelle nella stessa finestra non si confondono", len({v["id"] for v in due}) == len(due) == 12 and {v["chi"] for v in due} == {(42, 1), (42, 2)}, len(due))
larga = Tabella(100, colonne=tuple(f"C{i}" for i in range(10)), scritto=lambda i, c: f"{i}-{c}")
e, = apri(larga)
righe = griglie.righe(e)
ok("piu' larga della finestra: le caselle fuori di lato si leggono, ma non si cliccano", righe[0]["riga"].count(" | ") == 9 and max(v["x"] for v in righe) < 500 - 17, righe[0]["riga"])
ok("e la riga sotto la barra di scorrimento non conta", max(v["y"] for v in righe) < 690 - 17, max(v["y"] for v in righe))

sola = Tabella(100, colonne=("Categorie",), scritto=lambda i, c: f"Categoria {i}")
righe = griglie.righe(apri(sola)[0])
ok("una colonna sola: una riga lo stesso, senza caselle", righe[0]["riga"] == "Categoria 0" and "cella" not in righe[1] and len(righe) == 16, righe[0])

# ---- cercare
t = Tabella(20000)
e, = apri(t)
griglie._colonne(e)
t.chieste = 0
ok("un numero in ordine: a colpo sicuro", griglie.cerca(e, "2026/19876")[0] == [("2026/19876 | Rossetti Srl 35 | Pagata", 19875)] and t.chieste < 120, (griglie.cerca(e, "2026/19876"), t.chieste))
ok("anche detto a meta': «19876»", [i for _t, i in griglie.cerca(e, "19876")[0]] == [19875], griglie.cerca(e, "19876"))
trovate, tutto = griglie.cerca(e, "verdolini")
ok("un nome fra quelle che non si vedono; le altre colonne non si sono guardate, e si sa", trovate == [("2026/15001 | Verdolini Mario", 15000)] and not tutto, (trovate, tutto))
ok("il numero intero in una colonna in ordine: ce n'e' una sola", griglie.cerca(e, "2026/19876")[1] and not griglie.cerca(e, "19876")[1])
ok("le parole possono stare in caselle diverse", [i for _t, i in griglie.cerca(e, "verdolini 2026/15001")[0]] == [15000])
ok("e devono esserci tutte", griglie.cerca(e, "verdolini 2026/15002")[0] == [])
ok("se bastano ci si ferma, e lo si dice", (lambda r: len(r[0]) == 3 and r[1] is False)(griglie.cerca(e, "rossetti", 3)))
ok("quello che non c'e', guardando tutto", griglie.cerca(e, "zanzibar", secondi=30) == ([], True))
vera = t.scritto
t.scritto = lambda i, c: (time.sleep(0.0005), vera(i, c))[1]
inizio = time.time()
ok("se il tempo finisce non si dice che non c'e'", griglie.cerca(e, "zanzibar", secondi=0.4) == ([], False) and time.time() - inizio < 2, time.time() - inizio)
t.scritto = vera
elenchi_grandi.trova = lambda _h: [e]
tabelle._in_disparte = lambda lavoro, _secondi: lavoro()
ok("tabelle.nascoste lo ripete com'e'", tabelle.nascoste(77, "verdolini") == (["2026/15001 | Verdolini Mario"], False, False), tabelle.nascoste(77, "verdolini"))

# una colonna quasi in ordine (le date delle fatture, messe in fila per numero): quelle uguali non stanno tutte vicine
giorni = lambda i: f"{2020 + i // 336}/{i // 28 % 12 + 1:02d}/{i % 28 + 1:02d}"  # noqa: E731
quasi = Tabella(3000, colonne=("Data", "Cliente"), scritto=lambda i, c: (giorni({1502: 1500, 1500: 1501, 1501: 1502}.get(i, 1500 if i == 1504 else i)), f"Cliente {i}")[c])
e2, = apri(quasi)
trovate, tutto = griglie.cerca(e2, giorni(1500))
ok("una colonna quasi in ordine: si trovano anche le uguali che non stanno accanto", sorted(i for _t, i in trovate) == [1502, 1504], (trovate, tutto))
for passo in (2, 3, 4, 10):      # la seconda fattura di quel giorno sta poche righe piu' in la' (a 40 righe non la trova ancora)
    mossa = Tabella(3000, colonne=("Data", "Cliente"), scritto=lambda i, c: (giorni(1500 if i == 1500 + passo else i), f"Cliente {i}")[c])
    e2, = apri(mossa)
    trovate, tutto = griglie.cerca(e2, giorni(1500))
    ok(f"la seconda uguale sta {passo} righe piu' in la': si dicono tutte e due", sorted(i for _t, i in trovate) == [1500, 1500 + passo], (trovate, tutto))
fila = Tabella(3000, colonne=("Data", "Cliente"), scritto=lambda i, c: (giorni(i // 3), f"Cliente {i}")[c])
e2, = apri(fila)
fila.chieste = 0
trovate, tutto = griglie.cerca(e2, giorni(500))
ok("in ordine davvero: tutte e tre, e a colpo sicuro", [i for _t, i in trovate] == [1500, 1501, 1502] and tutto and fila.chieste < 200, (trovate, tutto, fila.chieste))
# quelle nascoste da un filtro ci sono, ma chi guarda la tabella non le vede
filtrata = Tabella(400, nascoste={300}, scritto=lambda i, c: (f"n{i}", "Verdolini Mario" if i in (100, 300) else "Bar Centrale", "")[c])
e2, = apri(filtrata)
ok("una riga nascosta da un filtro: lo si dice", [t.endswith("(nascosta, forse da un filtro)") for t, _i in griglie.cerca(e2, "verdolini")[0]] == [False, True], griglie.cerca(e2, "verdolini"))
ok("e fra le due si va a quella che si vede", griglie.porta(e2, "Verdolini Mario") and filtrata.cima <= 100 < filtrata.cima + 15 and griglie.porta(e2, "n300") is False, filtrata.cima)
# due righe tutte uguali: quale delle due non lo si sceglie a caso
doppia = Tabella(400, colonne=("Cliente", "Importo"), scritto=lambda i, c: (("Verdolini Mario", "100,00") if i in (50, 350) else (f"Cliente {i}", f"{i},00"))[c])
e2, = apri(doppia)
ok("due righe uguali: si dicono tutte e due", [i for _t, i in griglie.cerca(e2, "verdolini")[0]] == [50, 350], griglie.cerca(e2, "verdolini"))
ok("e non si va a una delle due a caso", griglie.porta(e2, "Verdolini Mario | 100,00") is False and griglie.porta(e2, "Verdolini Mario") is False and doppia.cima == 0, doppia.cima)
ok("a quella accanto, che e' una sola, si va", griglie.porta(e2, "Cliente 351") and doppia.cima > 300, doppia.cima)
e, = apri(t)
griglie._colonne(e)

# ---- andarci e sceglierla
griglie.cerca(e, "verdolini")
t.chieste = 0
ok("ci si va senza cercarla un'altra volta", griglie.porta(e, "2026/15001") and t.cima <= 15000 < t.cima + 15 and t.chieste < 200, (t.cima, t.chieste))
ok("e si torna su", griglie.porta(e, "2026/00005") and t.cima == 0, t.cima)
ok("l'ultima si vede tutta", griglie._scorri(e, 19999) and t.cima == 20000 - 15, t.cima)
t.sorda, t.cima = True, 0
ok("se la rotella non la sente lo si dice", griglie._scorri(e, 9000) is False)
t.sorda = False
voce = next(v for v in griglie.righe(apri(t)[0]) if v.get("quale") == 4 and "cella" not in v)
ok("sceglie quella riga", elenchi_grandi.scegli(voce) and t.scelte == {4}, t.scelte)
nuove = t.scritto
t.scritto = lambda i, c: "nuova" if i < 3 else nuove(i - 3, c)
ok("tre righe nuove in cima: la segue", elenchi_grandi.scegli(voce) and t.scelte == {7}, t.scelte)
t.scritto, t.CurrentRowCount = lambda i, c: "altro", 60
try:
    elenchi_grandi.scegli(voce)
    ok("se non c'e' piu' non ne sceglie un'altra", False)
except elenchi_grandi.Cambiato:
    ok("se non c'e' piu' non ne sceglie un'altra", True)
Scelta.muta, t = True, Tabella(3000)
voce = next(v for v in griglie.righe(apri(t)[0]) if v.get("quale") == 4 and "cella" not in v)
t.cliccata = 4
ok("se non sa scegliere: un clic come messaggio", elenchi_grandi.scegli(voce) and t.scelte == {4}, t.scelte)
Scelta.manca, t.scelte = True, set()
ok("Qt 5, che della scelta non dice niente: lo stesso, e si guarda dov'e' il cursore", elenchi_grandi.scegli(voce) and t.scelte == {4}, t.scelte)
# mentre la si scorre arriva una riga nuova in cima: a quel posto adesso c'e' un'altra
Scelta.manca, mobile = False, Tabella(3000)
voce = next(v for v in griglie.righe(apri(mobile)[0]) if v.get("quale") == 4 and "cella" not in v)
for quando in ("scorrendo", "cliccando", "scegliendo"):
    vecchie, arrivata = Tabella(3000).scritto, []
    mobile.scritto = lambda i, c: vecchie(i - len(arrivata), c) if i >= len(arrivata) else "nuova"
    mobile.scelte, mobile.cliccata, Scelta.muta, Scelta.manca = set(), 4, quando != "scegliendo", quando != "scegliendo"
    vero_scorri, vera_scelta, vera_rotella = griglie._scorri, Scelta.Select, griglie._messaggio
    if quando == "scorrendo":
        griglie._scorri = lambda *a: (arrivata.append(1), vero_scorri(*a))[1]
    elif quando == "cliccando":
        griglie._messaggio = lambda h, quale, *a: (arrivata.append(1) if quale == 0x0201 else None, vera_rotella(h, quale, *a))[1]
    else:
        Scelta.Select = lambda s: (arrivata.append(1), vera_scelta(s))[1]
    try:
        ok(f"arriva una riga nuova {quando}: non si dice scelta quella di prima", False, elenchi_grandi.scegli(voce))
    except elenchi_grandi.Cambiato:
        ok(f"arriva una riga nuova {quando}: non si dice scelta quella di prima", True)
    griglie._scorri, Scelta.Select, griglie._messaggio = vero_scorri, vera_scelta, vera_rotella
Scelta.muta, Scelta.manca = True, True
apri(t)
t.cliccata, t.scelte = 9, set()
voce = next(v for v in griglie.righe(apri(t)[0]) if v.get("quale") == 4 and "cella" not in v)
ok("se il clic non arriva li' non si dice che e' scelta", elenchi_grandi.scegli(voce) is False, t.scelte)
Scelta.manca = False


# ---- gli elenchi a una colonna, che dicono solo le voci in vista
class Lista:
    """Una QListView: sedici voci alte 30. La rotella la muove di tre voci a tacca, e mai piu' di una pagina."""

    def __init__(self, quante, cima=0, verdolini=-1, nome=""):
        self.nome, self.quante, self.cima, self.verdolini, self.elemento = nome, quante, cima, verdolini, Cosa("List", (100, 200, 500, 680), numero=(43, 1))

    def voce(self, i):
        if not 0 <= i < self.quante or not self.cima <= i <= self.cima + 16:
            return None
        v = Cosa("ListItem", (100, 200 + 30 * (i - self.cima), 500, 230 + 30 * (i - self.cima)), numero=(43, 1, i), nome="Verdolini Mario" if i == self.verdolini else self.nome or f"{i + 1:05d} Rossetti Srl")
        v.quale = i
        return v

    def rotella(self, _h, _quale, w, _x, _y):
        giri = ((w >> 16) + 0x8000 & 0xFFFF) - 0x8000
        self.cima = max(0, min(max(0, self.quante - 16), self.cima + max(-16, min(16, -giri // 120 * 3))))


class AutoLista(Auto):
    RawViewWalker = property(lambda s: s)

    def __init__(self, radice, lista):
        self.radice, self.lista = radice, lista

    def ElementFromPointBuildCache(self, p, _cache):
        return self.lista.voce(self.lista.cima + (p[1] - 200) // 30)

    def GetNextSiblingElementBuildCache(self, v, _cache):
        return self.lista.voce(v.quale + 1)


def sfoglia(lista, voluta="verdolini", **come):
    apri(lista)
    radice = Cosa("Window", (80, 60, 950, 850), [lista.elemento], numero=(1, 1))
    elementi._uia = lambda: (U, AutoLista(radice, lista), None)
    griglie._scoperto = lambda _h, x, y: (x, y)
    return griglie.sfoglia(77, lambda t: voluta in t.lower(), **come)


giu = Lista(600, verdolini=431)
ok("piu' giu': si scorre fin li'", sfoglia(giu) == (True, True) and giu.cima <= 431 < giu.cima + 16, giu.cima)
uguali = Lista(600, verdolini=431, nome="Rossetti Srl")
ok("anche se le altre si chiamano tutte uguali", sfoglia(uguali) == (True, True), uguali.cima)
su = Lista(600, cima=300, verdolini=5)
ok("piu' su di dov'era", sfoglia(su) == (True, True) and su.cima <= 5 < su.cima + 16, su.cima)
manca = Lista(600, cima=300)
ok("se non c'e' si torna dov'era", sfoglia(manca) == (False, True) and 298 <= manca.cima <= 300, manca.cima)
corta = Lista(9)
ok("tutta in vista: non c'e' altro da guardare", sfoglia(corta) == (False, True) and corta.cima == 0)
lunga = Lista(200000, verdolini=199000)
ok("se il tempo finisce lo si dice, e si torna dov'era", sfoglia(lunga, secondi=0.3) == (False, False) and lunga.cima == 0, lunga.cima)
elenchi_grandi.trova = lambda _h: []
giu.cima = 0
apri(giu)
elementi._uia = lambda: (U, AutoLista(Cosa("Window", (80, 60, 950, 850), [giu.elemento], numero=(1, 1)), giu), None)
ok("tabelle.nascoste: adesso si vede, la finestra va riletta", tabelle.nascoste(77, "verdolini") == ([], True, True) and giu.cima > 400, giu.cima)
giu.cima = 0
ok("chi vuole solo guardare non la fa scorrere", tabelle.nascoste(77, "verdolini", scorri=False) == ([], False, True) and giu.cima == 0)
ok("chiamata per nome, ci si va", tabelle.porta_in_vista(77, "Verdolini Mario") and giu.cima > 400, giu.cima)
ok("un elenco Qt a una colonna si riconosce", griglie.a_meta({"hwnd": 77, "elementi": [{"t": "ListItem"}] * 16}) and not griglie.a_meta({"hwnd": 77, "elementi": [{"t": "ListItem"}] * 3}))

print("\nTUTTO OK" if not errori else f"\n{errori} ERRORI")
sys.exit(1 if errori else 0)
