"""I campi data dei siti nel browser dell'utente (app/date_web.py), con una pagina finta che si comporta come Chrome e come Firefox veri: le cifre arrivano un attimo dopo, vanno dov'e' il
cursore in quel momento, si attaccano a quelle appena battute, e all'ultima il cursore passa da solo al pezzo seguente. A giudicare e' quello che resta nella pagina.
Avvio: python tests/test_date_web.py"""
import datetime
import os
import sys
import tempfile
import time

os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(), SUPABASE_URL="", SUPABASE_KEY="")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import campi_data, date_web, elementi, mano, tastiera  # noqa: E402

errori, date_web.ATTESA = 0, 0.2
OGGI = datetime.date(2026, 12, 25)


def ok(nome, vero, che=""):
    global errori
    errori += not vero
    print(("OK   " if vero else "FAIL ") + nome + (f"  ->  {che}" if che != "" and not vero else ""))


class U:
    TreeScope_Descendants = 4
    UIA_SpinnerControlTypeId, UIA_ControlTypePropertyId, UIA_IsOffscreenPropertyId = 50016, 30003, 30022
    UIA_ValueValuePropertyId, UIA_RangeValueValuePropertyId, UIA_RangeValueMinimumPropertyId, UIA_RangeValueMaximumPropertyId = 30045, 30047, 30049, 30050


class R:
    def __init__(self, z):
        self.left, self.top, self.right, self.bottom = z


class Fila(list):
    Length = property(len)
    GetElement = list.__getitem__


# nome in italiano e in inglese, il piu' piccolo e il piu' grande, quante cifre prima di passare avanti
PEZZI = {"g": ("Giorno", "Day", 1, 31, 2), "m": ("Mese", "Month", 1, 12, 2), "a": ("Anno", "Year", 1, 275760, 6), "h": ("Ore", "Hours", 0, 23, 2), "n": ("Minuti", "Minutes", 0, 59, 2), "s": ("Secondi", "Seconds", 0, 59, 2),
         "p": ("AM/PM", "AM/PM", 1, 2, 1), "w": ("Settimana", "Week", 1, 53, 2), "": ("Persone", "Persone", 1, 9, 1)}


class Contatore:
    """Un pezzo del campo: giorno, mese, anno."""

    def __init__(self, pagina, campo, q, z, numero, minimo=None, massimo=None):
        self.pagina, self.campo, self.q, self.z, self.numero, self.n, self.battute = pagina, campo, q, z, numero, None, ""
        it, en, da, a, self.cifre = PEZZI[q]
        self.da, self.a = da if minimo is None else minimo, a if massimo is None else massimo
        self.CurrentName = self.CachedName = en if pagina.firefox and q else f"{it} {campo.nome}".strip() if q else it
        self.CurrentControlType = U.UIA_SpinnerControlTypeId
        self.CurrentBoundingRectangle = self.CachedBoundingRectangle = R(z)

    CurrentHasKeyboardFocus = CachedHasKeyboardFocus = property(lambda self: self.pagina.cursore is self)

    def SetFocus(self):
        if not self.pagina.chiusa:
            self.pagina.cursore, self.battute = self, ""

    def GetRuntimeId(self):
        return self.numero

    def GetCurrentPropertyValueEx(self, quale, _ignora):
        self.pagina.avanti()
        return self.vale(quale)

    def GetCachedPropertyValueEx(self, quale, _ignora):
        return self.vale(quale)

    def vale(self, quale):
        ff = self.pagina.firefox
        if quale == U.UIA_ValueValuePropertyId:
            if self.n is None:
                return "" if ff else "0"
            return ("AM", "PM")[self.n - 1] if self.q == "p" else f"{self.n:02d}"
        if quale == U.UIA_RangeValueValuePropertyId:
            return float("nan") if ff else float(self.n or 0)
        return float("nan") if ff else float(self.da if quale == U.UIA_RangeValueMinimumPropertyId else self.a)

    def tasto(self, t):
        if t == "canc":
            self.n, self.battute = None, ""
        elif self.q == "p":
            self.n = {"a": 1, "p": 2}.get(t.lower(), self.n)
        elif t.isdigit():
            self.battute += t
            self.n = min(int(self.battute), self.a)
            if len(self.battute) >= self.cifre:
                self.battute = ""
                sue = self.campo.contatori
                self.pagina.cursore = sue[min(sue.index(self) + 1, len(sue) - 1)]


class Scatola:
    CurrentIsEnabled = True

    def __init__(self, pagina, nome, pezzi, y, limiti):
        self.nome, self.CurrentName, self.z = nome, nome, (100, y, 400, y + 24)
        self.CurrentBoundingRectangle = R(self.z)
        self.contatori = [Contatore(pagina, self, q, (110 + 40 * i, y + 2, 140 + 40 * i, y + 22), (7, y, i), *limiti.get(q, ())) for i, q in enumerate(pezzi)]

    def dice(self):
        return "/".join("-" if c.n is None else str(c.n) for c in self.contatori)

    def metti(self, *numeri):
        for c, n in zip(self.contatori, numeri):
            c.n = n
        return self


class Pagina:
    """La finestra di un browser. «lento»: ogni tasto arriva solo dopo che la pagina e' stata guardata tante volte."""

    def __init__(self, *campi, firefox=False, lento=2):
        self.firefox, self.lento, self.coda, self.guardata, self.cursore, self.chiusa, self.davanti = firefox, lento, [], 0, None, False, 77
        self.campi = [Scatola(self, nome, pezzi, 100 + 40 * i, limiti) for i, (nome, pezzi, limiti) in enumerate(campi)]
        self.ControlViewWalker = self

    def avanti(self):
        self.guardata += 1
        if self.coda and self.guardata % self.lento == 0:
            t = self.coda.pop(0)
            if self.cursore:
                self.cursore.tasto(t)

    def tutti(self):
        return Fila(c for s in self.campi for c in s.contatori)

    # quello che chiede date_web
    def GetParentElement(self, c):
        return c.campo

    def ElementFromHandle(self, _finestra):
        return self

    def FindAll(self, _quanto, _come):
        return self.tutti()

    def CreateAndCondition(self, *_a):
        return None

    CreatePropertyCondition = CreateAndCondition

    def GetFocusedElement(self):
        return self.cursore

    def GetForegroundWindow(self):
        return self.davanti


def apri(*campi, **come):
    p = Pagina(*campi, **come)
    elementi._uia = lambda: (U, p, p)
    tastiera.batti = lambda testo, *_a, **_k: p.coda.extend(testo)
    tastiera._manda = lambda tasti: p.coda.append("canc")
    mano.mio, mano.toccato = (lambda *_a, **_k: None), (lambda *_a, **_k: False)
    return p


def scrive(p, quale, testo):
    """-> che cosa risponde (o perche' no) e che cosa resta nella pagina."""
    s = p.campi[quale]
    e = {"n": s.nome, "data": {"web": 77, "numeri": [c.numero for c in s.contatori]}}
    try:
        detto = date_web.scrivi(e, testo, OGGI)
    except ValueError as exc:
        detto = f"NO {exc}"
    for _ in range(40):
        p.avanti()
    return detto, s.dice()


inizio = time.time()
# ---- capire che cos'e' ogni pezzo
for nomi, voluti in (("Giorno Data di arrivo|Mese Data di arrivo|Anno Data di arrivo", "gma"), ("Day|Month|Year|Hours|Minutes|AM/PM", "gmahnp"), ("Tag Ankunft|Monat Ankunft|Jahr Ankunft", "gma"),
                     ("día|mes|año", "gma"), ("Settimana|Anno", "wa"), ("Hours|Minutes|Seconds|Milliseconds", "hnsk"), ("Orario Sveglia|Minuti Sveglia", "hn"), ("Persone", "")):
    trovati = "".join(date_web._pezzi([{"n": n, "da": None, "a": None} for n in nomi.split("|")]))
    ok(f"«{nomi[:50]}»: {voluti or 'non e una data'}", trovati == voluti, trovati)
for limiti, voluti in ((((1, 31), (1, 12), (1, 275760)), "gma"), (((0, 23), (0, 59)), "hn"), (((1, 12), (0, 59), (1, 2)), "hnp"), (((0, 23), (0, 59), (0, 59), (0, 999)), "hnsk"), (((1, 12), (1, 9999)), "ma"),
                       (((1, 53), (1, 9999)), "wa"), (((1, 12), (1, 31), (1, 9999), (1, 12), (0, 59)), "mgahn")):
    trovati = "".join(date_web._pezzi([{"n": "日", "da": float(a), "a": float(b)} for a, b in limiti]))
    ok(f"in una lingua che non si conosce, dai limiti: {voluti}", trovati == voluti, trovati)
ok("il nome del campo non inganna: «Data maggiore» non e' il mese, «Anniversario» non e' l'anno", [date_web._che_pezzo(n, None, None) for n in ("Maggiore", "Anniversario", "Giornoscelto")] == ["", "", ""])
for finto, specie in (("gma", "date"), ("mga", "date"), ("hn", "time"), ("hnp", "time"), ("gmahn", "datetime-local"), ("ma", "month"), ("wa", "week"), ("g", ""), ("gg", ""), ("gm", "")):
    ok(f"i pezzi «{finto}» fanno {specie or 'niente'}", date_web._specie(list(finto)) == specie, date_web._specie(list(finto)))

# ---- leggere
p = apri(("Data di arrivo", "gma", {}), ("Ora", "hn", {}), ("Inizio", "mgahnp", {}))
arrivo, ora, avvio = p.campi
ora.metti(0, 5)
avvio.metti(1, 15, 2027, 12, 30, 1)
letti = [(1, c) for c in arrivo.contatori] + [(2, c) for c in ora.contatori + avvio.contatori]
prima = [{"n": "Nome", "t": "Edit", "z": (100, 60, 400, 84)}, {"n": "Prenota", "t": "Button", "z": (100, 400, 200, 424)}, {"n": "Annulla", "t": "Button", "z": (220, 400, 300, 424)}]
el = date_web.al_loro_posto(U, p, 77, prima, letti)
ok("i campi stanno al loro posto fra gli altri", [e["n"] for e in el] == ["Nome", "Data di arrivo", "Prenota", "Ora", "Inizio", "Annulla"], [e["n"] for e in el])
ok("vuoto non contiene niente, e si sa che e' una data", el[1]["v"] == "" and el[1]["s"] == "una data" and el[1]["t"] == "Edit", el[1])
ok("mezzanotte e cinque non e' vuoto", el[3]["v"] == "00:05" and el[3]["s"] == "un orario", el[3])
ok("il mese prima del giorno, le dodici di notte: si legge sempre giorno/mese/anno e ventiquattr'ore", el[4]["v"] == "15/01/2027 00:30" and el[4]["s"] == "data e ora", el[4])
ok("l'elenco di prima non cambia", len(prima) == 3)
p = apri(("Data di arrivo", "gma", {}), firefox=True)
z = p.campi[0].z
el = date_web.al_loro_posto(U, p, 77, [{"n": "Data di arrivo", "t": "Button", "z": z}, {"n": "gg", "t": "Text", "z": (112, 104, 130, 118)}, {"n": "Fuori", "t": "Text", "z": (10, 104, 60, 118)}],
                            [(2, c) for c in p.campi[0].contatori])
ok("Firefox: le scritte «gg» dentro il campo e il finto pulsante spariscono, il resto no", [(e["n"], e["t"]) for e in el] == [("Data di arrivo", "Edit"), ("Fuori", "Text")], el)
p = apri(("Persone", ("",), {}))
p.campi[0].metti(2)
el = date_web.al_loro_posto(U, p, 77, [], [(0, p.campi[0].contatori[0])])
ok("un contatore da solo resta un campo dove si scrive un numero", el[0]["t"] == "Edit" and el[0]["v"] == "02" and "data" not in el[0] and el[0]["tipo_vero"] == "Spinner", el)

# ---- scrivere
for firefox in (False, True):
    chi = "Firefox" if firefox else "Chrome"
    p = apri(("Arrivo", "gma", {}), ("Arrival", "mga", {}), ("Ora", "hn", {}), ("Time", "hnp", {"h": (1, 12)}), ("Riunione", "gmahn", {}), firefox=firefox)
    for quale, testo, voluto, detto in ((0, "15/01/2027", "15/1/2027", "15/01/2027"), (1, "15 gennaio 2027", "1/15/2027", "15/01/2027"), (0, "2027-12-31", "31/12/2027", "31/12/2027"),
                                        (0, "28 febbraio 2027", "28/2/2027", "28/02/2027"), (1, "15/02", "2/15/2027", "15/02/2027"), (2, "20:30", "20/30", "20:30"), (2, "00:05", "0/5", "00:05"),
                                        (3, "20:30", "8/30/2", "20:30"), (3, "00:05", "12/5/1", "00:05"), (3, "12:40", "12/40/2", "12:40"),
                                        (4, "15 gennaio 2027 alle 10:30", "15/1/2027/10/30", "15/01/2027 10:30"), (4, "20/03/2027", "20/3/2027/10/30", "20/03/2027 10:30"), (4, "alle 18", "20/3/2027/18/0", "20/03/2027 18:00")):
        r, dice = scrive(p, quale, testo)
        ok(f"{chi}: «{testo}» in «{p.campi[quale].nome}» ({''.join(c.q for c in p.campi[quale].contatori)})", dice == voluto and detto in r and r.startswith("Messo"), (r, dice))
p = apri(("Mese", "ma", {}), ("Settimana", "wa", {}))
ok("un mese", scrive(p, 0, "marzo 2027")[1] == "3/2027", p.campi[0].dice())
ok("una settimana, e la settimana di un giorno", scrive(p, 1, "settimana 3 del 2027")[1] == "3/2027" and scrive(p, 1, "2027-W05")[1] == "5/2027" and scrive(p, 1, "20/01/2027")[1] == "3/2027", p.campi[1].dice())
p = apri(("Arrivo", "gma", {}), lento=9)
ok("anche se la pagina e' lenta le cifre non finiscono nel pezzo accanto", scrive(p, 0, "03/11/1978")[1] == "3/11/1978", p.campi[0].dice())
p.cursore = p.campi[0].contatori[2]
ok("il cursore era gia' sull'anno: il nuovo non si attacca al vecchio («19782027»)", scrive(p, 0, "03/11/2027")[1] == "3/11/2027", p.campi[0].dice())

# ---- quando non si puo'
p = apri(("Partenza", "gma", {"a": (2026, 2027)}), ("Riunione", "gmahn", {}))
p.campi[0].metti(15, 2, 2027)
r, dice = scrive(p, 0, "15/02/2031")
ok("un anno che il campo non accetta: non si scrive, e si dice quali", dice == "15/2/2027" and "dal 2026 al 2027" in r and "Non ho scritto niente" in r, (r, dice))
r, dice = scrive(p, 0, "quando vuoi tu")
ok("non e' una data", dice == "15/2/2027" and r.startswith("NO") and "25/12/2026" in r, (r, dice))
r, dice = scrive(p, 1, "20/03/2027")
ok("manca l'ora: la si chiede, non si mette mezza data", dice == "-/-/-/-/-" and "manca l’ora" in r, (r, dice))
for testo in ("dal 15 al 20 gennaio", "dal 15/01/2027 al 20/01/2027", "15/01/2027 - 20/01/2027", "15 o 16 gennaio", "15-16 gennaio 2027", "il 15 e 16 gennaio", "from 15 to 20 January"):
    r, dice = scrive(p, 0, testo)
    ok(f"«{testo}» sono due giorni: non se ne sceglie uno a caso", dice == "15/2/2027" and "un giorno solo" in r and "Non ho scritto niente" in r, (r, dice))
p.campi[1].metti(20, 3, 2027, 10, 30)
for testo in ("29/02/2027 11:00", "29 febbraio 2027 alle 11:00", "31/04/2027 alle 11", "20/04/2027 25:00", "20/04/2027 14:60"):
    r, dice = scrive(p, 1, testo)
    ok(f"«{testo}» non esiste: non resta di nascosto il giorno o l'orario di prima", dice == "20/3/2027/10/30" and "non si capisce" in r and "Non ho scritto niente" in r, (r, dice))
ok("un pezzo solo, che esiste, cambia solo quello", scrive(p, 1, "alle 14 e 30")[1] == "20/3/2027/14/30" and scrive(p, 1, "5 aprile 2027")[1] == "5/4/2027/14/30" and scrive(p, 1, "domani")[1] == "26/12/2026/14/30", p.campi[1].dice())
q = apri(("Da oggi in poi", "gma", {"a": (2026, 275760)}), ("Settimana", "wa", {}), ("Sveglia", "hns", {}), ("Arrival", "mga", {}))
r, dice = scrive(q, 0, "15/02/2020")
ok("un anno prima del piu' piccolo", dice == "-/-/-" and "dal 2026 in poi" in r and "Non ho scritto niente" in r, (r, dice))
r, dice = scrive(q, 1, "settimana 53 del 2027")
ok("il 2027 ha 52 settimane: la 53 per la pagina sarebbe un campo vuoto", dice == "-/-" and "52 settimane" in r, (r, dice))
ok("il 2026 ne ha 53", scrive(q, 1, "settimana 53 del 2026")[1] == "53/2026", q.campi[1].dice())
q.campi[2].metti(10, 30)
r, dice = scrive(q, 2, "10:30")
ok("coi secondi vuoti per la pagina e' vuoto tutto: si mettono anche quelli", dice == "10/30/0" and r.startswith("Messo"), (r, dice))
r, dice = scrive(q, 3, "01/02/2027")
ok("un campo all'americana: si dice anche il mese in lettere, «01/02» si legge in due modi", dice == "2/1/2027" and "1 febbraio 2027" in r, (r, dice))
ok("se non ci si puo' sbagliare non lo si ripete", "cioe'" not in scrive(q, 3, "15/02/2027")[0] and "cioe'" not in scrive(q, 3, "03/03/2027")[0])
p = apri(("Partenza", "gma", {"a": (2026, 2027)}))
p.campi[0].metti(15, 2, 2027)
p.campi[0].contatori[1].tasto = lambda t: None   # il mese non si lascia cambiare
r, dice = scrive(p, 0, "20/03/2027")
ok("non e' entrata: lo si dice e il campo torna com'era", dice == "15/2/2027" and "non ha preso 20/03/2027" in r and "rimesso com'era" in r, (r, dice))
p = apri(("Partenza", "gma", {}))
p.campi[0].contatori[1].tasto = lambda t: None
ok("era vuoto: torna vuoto", scrive(p, 0, "20/03/2027")[1] == "-/-/-", p.campi[0].dice())
p.campi[0].CurrentIsEnabled = False
ok("spento", "spento" in scrive(p, 0, "20/03/2027")[0])
p = apri(("Partenza", "gma", {}))
p.davanti = 5
r, dice = scrive(p, 0, "20/03/2027")
ok("la finestra non e' davanti: i tasti andrebbero in un'altra", dice == "-/-/-" and not p.coda and "davanti" in r, (r, dice))
p.davanti, mano.toccato = 77, lambda *_a, **_k: True
r, dice = scrive(p, 0, "20/03/2027")
ok("l'utente ha preso la tastiera: ci si ferma", dice == "-/-/-" and "mi sono fermato" in r, (r, dice))
p = apri(("Partenza", "gma", {}))
p.chiusa = True
r, dice = scrive(p, 0, "20/03/2027")
ok("il cursore non ci entra: niente cifre a vuoto", dice == "-/-/-" and not p.coda and "Il cursore non entra" in r, (r, dice))
p = apri(("Partenza", "gma", {}))
p.campi[0].contatori[0].numero = (9, 9)
try:
    date_web.scrivi({"n": "Partenza", "data": {"web": 77, "numeri": [(7, 100, 0), (7, 100, 1), (7, 100, 2)]}}, "20/03/2027", OGGI)
    ok("la pagina e' cambiata", False, "ha scritto")
except ValueError as exc:
    ok("la pagina e' cambiata", "non c'e' piu'" in str(exc), exc)

# ---- la pagina cambia proprio mentre la si legge
class Sparita(Exception):
    hresult = -2147220991


volte = []


def lettura(quante, errore=Sparita):
    volte.append(1)
    if len(volte) <= quante:
        raise errore()
    return "letta"


ok("una cosa sparita mentre si leggeva: si rilegge", elementi._se_cambia(lambda: lettura(2)) == "letta" and len(volte) == 3, len(volte))
for quante, errore, tentativi in ((9, Sparita, 3), (9, OSError, 1)):
    volte.clear()
    try:
        elementi._se_cambia(lambda: lettura(quante, errore))
        ok("se non smette lo si dice", False)
    except errore:
        ok(f"{errore.__name__}: {tentativi} tentativi e poi lo si dice", len(volte) == tentativi, len(volte))

# ---- agganci
p = apri(("Arrivo", "gma", {}), ("Ritorno", "gma", {}))
p.cursore = p.campi[1].contatori[1]
sotto = date_web.sotto_il_cursore(77)
ok("il campo che ha il cursore, per chi scrive senza dire dove", sotto == {"web": 77, "numeri": [c.numero for c in p.campi[1].contatori]}, sotto)
chiamate = []
date_web.scrivi = lambda e, testo, *_a: chiamate.append((e["n"], testo)) or "Messo"
ok("campi_data manda qui solo i campi delle pagine", campi_data.scrivi({"n": "Arrivo", "data": {"web": 77, "numeri": []}}, "15/01/2027") == "Messo" and chiamate == [("Arrivo", "15/01/2027")], chiamate)
ok(f"veloce ({time.time() - inizio:.1f} s)", time.time() - inizio < 20)
print("TUTTO OK" if not errori else f"{errori} ERRORI")
sys.exit(1 if errori else 0)
