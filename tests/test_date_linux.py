"""I campi data e ora dei programmi di Linux (app/campi_data_linux.py), provati con un Linux finto (linux_finto.py). Quelli veri: scripts/pc_finti/cose_sportello.py.
    python tests/test_date_linux.py
"""
import calendar
import datetime
import re
import time

import linux_finto as L
from linux_finto import ATTIVA, CURSORE, PRENDE, SCELTO, SI_SCRIVE, Ogg, ver
from PIL import Image, ImageDraw

from app import campi_data, campi_data_linux as D, elementi, foto, linux, linux_voci as V, pc_schermo

pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1920, 1080)])
OGGI = datetime.date(2026, 12, 25)
IT = [["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"],
      ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
      ["dom", "lun", "mar", "mer", "gio", "ven", "sab"], ["domenica", "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato"]]
EN = [["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
      ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
      ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]]
D._nomi = lambda: IT + EN
avvisi = []     # le date che il programma ha ricevuto


# ------------------------------------------------------------------ un campo data di Qt, come si comporta quello vero
class DiQt:
    """«formato»: i pezzi di Qt (dd, d, MM, MMM, yy, yyyy, hh, mm, ap). Una scritta che non va resta li' da vedere, ma la data e' quella di prima finche' il cursore non si sposta."""

    def __init__(self, nome, formato, quando, zona, minimo=None, massimo=None, a_pezzi=False, sordo=False, stati=()):
        self.nome, self.formato, self.data, self.minimo, self.massimo, self.a_pezzi, self.sordo = nome, formato, quando, minimo, massimo, a_pezzi, sordo
        self.o = Ogg(52, "", zona, stati=[SI_SCRIVE, PRENDE, *stati], testo=self.detta(), valore=[0.0, 0.0, 0.0], scritto=self.scrivi, cursore=lambda _dove: setattr(self.o, "testo", self.detta()))

    def _uno(self, m):
        d, p = self.data, m[0]
        return {"dddd": IT[3][d.isoweekday() % 7], "ddd": IT[2][d.isoweekday() % 7], "dd": f"{d.day:02d}", "d": str(d.day), "MMMM": IT[1][d.month - 1], "MMM": IT[0][d.month - 1],
                "MM": f"{d.month:02d}", "M": str(d.month), "yyyy": f"{d.year:04d}", "yy": f"{d.year % 100:02d}", "mm": f"{d.minute:02d}", "ap": "am" if d.hour < 12 else "pm",
                "hh": f"{(d.hour % 12 or 12) if 'ap' in self.formato else d.hour:02d}"}[p]

    _PEZZI = r"d{1,4}|M{1,4}|y{2,4}|hh|mm|ap"

    def detta(self):
        return re.sub(self._PEZZI, self._uno, self.formato)

    def scrivi(self, testo):
        self.o.testo = testo
        chi, schema = re.findall(self._PEZZI, self.formato), re.sub(self._PEZZI, lambda m: r"([^\W\d]+)" if m[0] in ("dddd", "ddd", "MMMM", "MMM", "ap") else r"(\d{1,4})", re.escape(self.formato).replace(r"\ ", " "))
        m = re.fullmatch(schema, testo)
        if not m or self.sordo:
            return
        v = dict(zip(chi, m.groups()))
        anno = int(v["yyyy"]) if "yyyy" in v else 2000 + int(v["yy"]) if "yy" in v else self.data.year
        mese = int(v.get("MM") or v.get("M") or 0) or next((n[quale].index(v[p]) + 1 for quale, p in enumerate(("MMM", "MMMM")) for n in (IT,) if p in v and v[p] in n[quale]), 0) or (
            0 if {"MMM", "MMMM"} & v.keys() else self.data.month)
        giorno, ora, minuto = int(v.get("dd") or v.get("d") or self.data.day), int(v.get("hh") or self.data.hour), int(v.get("mm") or self.data.minute)
        if "ap" in v:
            ora = ora % 12 + (12 if v["ap"] == "pm" else 0)
        if not 1 <= mese <= 12 or not 1 <= giorno <= 31 or ora > 23 or minuto > 59:
            return
        if self.a_pezzi and (anno, mese) != (self.data.year, self.data.month):   # Qt 5: la prima volta il giorno resta quello di prima
            self.a_pezzi, giorno = False, self.data.day
        nuova = datetime.datetime(anno, mese, min(giorno, calendar.monthrange(anno, mese)[1]), ora, minuto)
        nuova = max(nuova, self.minimo or nuova)
        if "dddd" in v and v["dddd"] != IT[3][nuova.isoweekday() % 7] or "ddd" in v and v["ddd"] != IT[2][nuova.isoweekday() % 7]:
            return
        if self.massimo and nuova > self.massimo:
            return
        if nuova != self.data:
            avvisi.append((self.nome, f"{nuova:%Y-%m-%d %H:%M}"))
        self.data, self.o.testo = nuova, testo if nuova.day == giorno else self.detta()


ALLE = datetime.datetime(2026, 12, 24, 9, 5)
riga = lambda n: 160 + n * 30
campi = {n: DiQt(n, formato, ALLE, (260, riga(i), 180, 24), **k) for i, (n, formato, k) in enumerate((
    ("Giorno", "dd/MM/yyyy", {}), ("Ora", "hh:mm", {}), ("Promemoria", "dd/MM/yyyy hh:mm", {}), ("Nascita", "dd/MM/yy", {}), ("Arrivo", "MM/dd/yyyy", {}), ("Visita", "ddd d MMM yyyy", {}),
    ("Consegna", "dd/MM/yyyy", {"minimo": datetime.datetime(2026, 12, 20, 9, 5)}), ("Ritiro", "dd/MM/yyyy", {"sordo": True}), ("Sveglia", "hh:mm ap", {}),
    ("Partenza", "dd/MM/yyyy", {"a_pezzi": True}), ("Chiusura", "dd/MM/yyyy", {"stati": [-L.ACCESO, -L.SENSIBILE]})))}
scritte = [Ogg(29, n, (110, riga(i), 100, 24)) for i, n in enumerate(campi)]


# ------------------------------------------------------------------ i numeri di GTK, e un campo di testo
def numero(zona, da, a, adesso, testo):
    o = Ogg(52, "", zona, stati=[SI_SCRIVE, PRENDE], testo=testo, valore=[da, a, adesso])
    o.cambiato = lambda v: setattr(o, "testo", f"{v:02.0f}")
    o.scritto = lambda t: setattr(o, "testo", t)   # le lettere si vedono, il numero resta quello
    return o


ore, minuti, prezzo = numero((560, 160, 60, 24), 0, 23, 9, "09"), numero((560, 190, 60, 24), 0, 59, 5, "05"), numero((560, 220, 90, 24), 0, 1e12, 12, "12 euro")
nome = Ogg(79, "Nome", (560, 250, 160, 24), testo="", stati=[SI_SCRIVE, PRENDE, CURSORE])
w = Ogg(23, "Sportello", (100, 100, 700, 700), stati=[ATTIVA], figli=[*(x for s, c in zip(scritte, campi.values()) for x in (s, c.o)), Ogg(29, "Ore", (490, 160, 60, 24)), ore,
                                                                     Ogg(29, "Minuti", (490, 190, 60, 24)), minuti, Ogg(29, "Prezzo", (490, 220, 60, 24)), prezzo, nome])
L.programma("sportello", w)
L.APERTE[:] = [L.finestra(5, w)]


def leggi():
    return {e["n"]: e for e in elementi._chiedi()["elementi"] if e["t"] != "Text"}


letti = leggi()
ver({n: (letti[n]["t"], letti[n]["v"], letti[n]["s"]) for n in ("Giorno", "Ora", "Promemoria", "Nascita", "Visita")} == {
    "Giorno": ("Edit", "24/12/2026", "una data"), "Ora": ("Edit", "09:05", "un orario"), "Promemoria": ("Edit", "24/12/2026 09:05", "data e ora"), "Nascita": ("Edit", "24/12/26", "una data"),
    "Visita": ("Edit", "gio 24 dic 2026", "una data")}, "i campi data di Qt si trovano, col nome della scritta accanto e quello che c'e' dentro", {n: (e["t"], e["v"], e["s"]) for n, e in letti.items()})
ver((letti["Ore"]["s"], letti["Ore"]["v"], letti["Minuti"]["s"]) == ("da 0 a 23", "09", "da 0 a 59"), "i numeri con le freccine dicono fin dove vanno", (letti["Ore"], letti["Minuti"]))
ver(not letti["Prezzo"].get("data") and not letti["Nome"].get("data"), "un numero che ne fa vedere un altro, e un campo di testo, restano come prima", (letti["Prezzo"], letti["Nome"]))
ver("spento" in letti["Chiusura"]["s"].split(", "), "uno spento si vede che e' spento", letti["Chiusura"])

# ------------------------------------------------------------------ scriverci
metti = lambda n, testo: D._riscrivi(letti[n]["data"]["chi"], testo, n, OGGI)
adesso = lambda n: f"{campi[n].data:%Y-%m-%d %H:%M}"
for n, testo, voluto, detto in (("Giorno", "12/01/2027", "2027-01-12 09:05", "12/01/2027"), ("Giorno", "3 novembre 2026", "2026-11-03 09:05", "03/11/2026"), ("Giorno", "31 gennaio 2027", "2027-01-31 09:05", "31/01/2027"),
                                ("Ora", "14:30", "2026-12-24 14:30", "14:30"), ("Promemoria", "alle 18:45", "2026-12-24 18:45", "24/12/2026 18:45"), ("Promemoria", "31/01/2027", "2027-01-31 18:45", "31/01/2027 18:45"),
                                ("Promemoria", "domani alle 8", "2026-12-26 08:00", "26/12/2026 08:00"), ("Arrivo", "12 gennaio 2027", "2027-01-12 09:05", "01/12/2027"), ("Visita", "12 gennaio 2027", "2027-01-12 09:05", "mar 12 gen 2027"),
                                ("Visita", "3 settembre 2027", "2027-09-03 09:05", "ven 3 set 2027"), ("Sveglia", "15:20", "2026-12-24 15:20", "03:20 pm"), ("Sveglia", "7:10", "2026-12-24 07:10", "07:10 am"),
                                ("Consegna", "7 gennaio 2027", "2027-01-07 09:05", "07/01/2027"), ("Partenza", "9 marzo 2027", "2027-03-09 09:05", "09/03/2027")):
    if n not in ("Promemoria", "Visita"):
        campi[n].data = ALLE; campi[n].o.testo = campi[n].detta()
    avvisi.clear()
    r = metti(n, testo)
    ver(adesso(n) == voluto and r == f"Messo «{detto}» in «{n}»" and avvisi[-1:] == [(n, voluto)] and (len(avvisi) == 1 or n == "Partenza"), f"«{testo}» in «{n}»: solo quello che si e' chiesto, e il programma lo sa", (adesso(n), avvisi, r))

# «05/06/2026» e «24/12/26»: quale numero e' il giorno lo dice il campo
for n, formato, voluto in (("Giorno", "dd/MM/yyyy", "07/08/2027"), ("Arrivo", "MM/dd/yyyy", "08/07/2027"), ("Nascita", "dd/MM/yy", "07/08/27")):
    campi[n].data = datetime.datetime(2026, 6, 5, 9, 5); campi[n].o.testo = campi[n].detta()
    r = metti(n, "7 agosto 2027")
    ver(adesso(n) == "2027-08-07 09:05" and voluto in r, f"{n}: davanti a «{campi[n].detta()}» non si scambiano giorno e mese", (adesso(n), r))
for formato in ("MM/dd/yy", "yy/MM/dd"):
    campi["Nascita"].formato = formato
    campi["Nascita"].data = datetime.datetime(2011, 10, 9, 9, 5); campi["Nascita"].o.testo = campi["Nascita"].detta()
    r = metti("Nascita", "3 aprile 2012")
    ver(adesso("Nascita") == "2012-04-03 09:05", f"una data di soli numeri corti ({formato}): si capisce dal campo quale e' l'anno", (adesso("Nascita"), r))
campi["Nascita"].formato = "dd/MM/yy"
campi["Nascita"].data = datetime.datetime(2026, 12, 24, 9, 5); campi["Nascita"].o.testo = campi["Nascita"].detta()
r = metti("Nascita", "3 aprile 1987")
ver("dell'anno si vedono solo le ultime due cifre" in r, "un anno che le due cifre non bastano a dire: lo dice", r)


def rifiuta(n, testo):
    try:
        return "SCRITTO: " + metti(n, testo)
    except ValueError as exc:
        return str(exc)


r = rifiuta("Consegna", "1 dicembre 2026")
ver("non ha preso 01/12/2026" in r and "adesso c'e' di nuovo «07/01/2027»" in r and adesso("Consegna") == "2027-01-07 09:05", "un giorno che il programma non accetta: lo dice e rimette quello di prima", (r, adesso("Consegna")))
r = rifiuta("Ritiro", "1 marzo 2027")
ver("non ha preso 01/03/2027" in r and campi["Ritiro"].o.testo == "24/12/2026", "una scritta che resta li' ma che il programma non ha preso non passa per fatta", (r, campi["Ritiro"].o.testo))
ver("vuole un orario come 14:30" in rifiuta("Ora", "12 gennaio") and "vuole una data come" in rifiuta("Giorno", "boh"), "scritto male: si dice perche'")
campi["Ritiro"].data = datetime.datetime(2026, 6, 5, 9, 5); campi["Ritiro"].o.testo = campi["Ritiro"].detta()
r = rifiuta("Ritiro", "3 aprile 2027")
ver("non si capisce quale numero e' il giorno" in r and campi["Ritiro"].o.testo == "05/06/2026", "se nemmeno il campo lo dice non si indovina, e non si cambia niente", r)
try:
    r = D.scrivi(letti["Chiusura"], "1 marzo 2027")
except ValueError as exc:
    r = str(exc)
ver("spento" in r, "un campo spento: lo dice", r)

# i numeri
r = D.scrivi(letti["Ore"], "14")
ver(ore.valore[2] == 14 and ore.testo == "14" and r == "Messo «14» in «Ore»", "un numero con le freccine arriva al programma, non solo le lettere", (ore.valore, r))
for testo, voluto in (("24", "un numero da 0 a 23"), ("mezzanotte", "un numero da 0 a 23")):
    try:
        r = D.scrivi(letti["Ore"], testo)
    except ValueError as exc:
        r = str(exc)
    ver(voluto in r and ore.valore[2] == 14, f"«{testo}» nelle ore: non si puo', e dice fin dove va", r)

# ------------------------------------------------------------------ dalla porta di Jack: niente mouse, niente tasti
letti = leggi()
L.EVENTI.clear()
r = pc_schermo.scrivi_testo({"nome": "Giorno", "testo": "12/01/2027"})
ver(adesso("Giorno") == "2027-01-12 09:05" and "Messo «12/01/2027» in «Giorno»" in r and not [e for e in L.EVENTI if e[0] != "muovi"], "pc_scrivi_testo riempie il campo data senza cliccarci e senza battere un tasto", (L.EVENTI, r))
L.il_cursore_a(campi["Promemoria"].o); V._V["cursore"] = None
r = pc_schermo.scrivi_testo({"testo": "1 febbraio 2027 alle 10:15"})
ver(adesso("Promemoria") == "2027-02-01 10:15" and "Messo «01/02/2027 10:15»" in r, "senza dire il campo, la data arriva in quello col cursore", (adesso("Promemoria"), r))
L.il_cursore_a(ore); V._V["cursore"] = None
ver(campi_data.sotto_il_cursore() is None, "un numero col cursore si scrive coi tasti, come sempre: chi lo dice puo' voler aggiungere una cifra", campi_data.sotto_il_cursore())
L.il_cursore_a(nome); V._V["cursore"] = None
ver(campi_data.sotto_il_cursore() is None, "un campo di testo non e' una data")


# ------------------------------------------------------------------ i calendari
class Calendario:
    """«come»: gtk4 (i giorni sono scritte, i pulsanti cambiano la data) o qt (i giorni sono caselle, i pulsanti sfogliano e basta)."""

    def __init__(self, come, quando, x, y, minimo=None):
        self.come, self.data, self.pagina, self.x, self.y, self.minimo, self.giu = come, quando, quando.replace(day=1), x, y, minimo, {}
        self.in_arrivo = 0
        self.testa, self.griglia = Ogg(39, "", (x, y, 280, 30)), Ogg(39 if come == "gtk4" else 55, "", (x, y + 30, 280, 170))
        self.o = Ogg(39, "", (x, y, 280, 200), figli=[self.testa, self.griglia], cliccato=self.clic)
        self.disegna()

    def disegna(self):
        for f in [*self.testa.figli, *self.griglia.figli]:
            f.via()
        x, y, nomi = self.x, self.y, EN if self.come == "gtk4" else IT
        premi = lambda mesi: {"Click" if self.come == "gtk4" else "Press": lambda: self.premuto(mesi)}
        p = lambda dove, mesi: Ogg(43, "", (x + dove, y, 26, 26), su=premi(mesi), stati=[PRENDE])
        mese, anno = nomi[1][self.pagina.month - 1], str(self.pagina.year)
        if self.come == "gtk4":
            self.testa.metti(p(0, -1), Ogg(39, "", (x + 30, y, 60, 26), figli=[Ogg(39, "", (x + 30, y, 60, 26), figli=[Ogg(29, mese, (x + 30, y, 60, 26), chiesto=self.arriva)])]), p(95, 1), p(140, -12), Ogg(29, anno, (x + 170, y, 50, 26)), p(225, 12))
        else:
            self.testa.metti(p(0, -1), p(250, 1), Ogg(43, mese, (x + 60, y, 80, 26), stati=[PRENDE]), Ogg(43, anno, (x + 150, y, 60, 26), stati=[PRENDE]), Ogg(52, "", (x + 150, y, 60, 26), stati=[-L.SI_VEDE], testo=anno))
        self.griglia.metti(*(Ogg(29, nomi[2][(i + 1) % 7], (x + 40 + i * 34, y + 32, 34, 20)) for i in range(7)))
        primo = self.pagina - datetime.timedelta(self.pagina.weekday())
        for i in range(42):
            g = primo + datetime.timedelta(i)
            r, c = divmod(i, 7)
            if self.come == "qt" and not c:
                self.griglia.metti(Ogg(56, str(g.isocalendar()[1]), (x, y + 55 + r * 24, 34, 24)))
            scelto = [SCELTO] if self.come == "qt" and g == self.data else []
            self.griglia.metti(Ogg(29 if self.come == "gtk4" else 56, str(g.day), (x + 40 + c * 34, y + 55 + r * 24, 34, 24), stati=scelto))

    def premuto(self, mesi):
        """In GTK 4 un pulsante premuto da dentro resta giu' un attimo, e le altre pressioni che arrivano intanto si perdono."""
        if self.come == "gtk4" and time.perf_counter() < self.giu.get(mesi, 0):
            return
        self.giu[mesi] = time.perf_counter() + 0.003
        if self.come == "gtk4":
            self.in_arrivo += mesi
        else:
            self.sfoglia(mesi)

    def arriva(self, etichetta):
        """Cambia mentre lo si sta leggendo: i giorni erano gia' stati letti, ed erano quelli del mese prima."""
        if self.in_arrivo:
            mesi, self.in_arrivo = self.in_arrivo, 0
            self.sfoglia(mesi)
            etichetta.nome = EN[1][self.pagina.month - 1]

    def sfoglia(self, mesi):
        n = self.pagina.year * 12 + self.pagina.month - 1 + mesi
        nuova = datetime.date(n // 12, n % 12 + 1, 1)
        if self.minimo and nuova < self.minimo.replace(day=1):
            return
        self.pagina = nuova
        if self.come == "gtk4":
            self.data = nuova.replace(day=min(self.data.day, calendar.monthrange(nuova.year, nuova.month)[1]))
        self.disegna()

    def clic(self, x, y):
        c, r = (x - self.x - 40) // 34, (y - self.y - 55) // 24
        if 0 <= c < 7 and 0 <= r < 6:
            g = self.pagina - datetime.timedelta(self.pagina.weekday()) + datetime.timedelta(r * 7 + c)
            if not self.minimo or g >= self.minimo:
                self.data = g
                if (g.year, g.month) != (self.pagina.year, self.pagina.month):
                    self.pagina = g.replace(day=1)
            self.disegna()


OTTO, VENTI = datetime.date(2026, 12, 8), datetime.date(2026, 12, 20)
quattro, qt = Calendario("gtk4", datetime.date(2026, 12, 24), 850, 160), Calendario("qt", datetime.date(2026, 12, 24), 1200, 160, minimo=VENTI)
w2 = Ogg(23, "Calendari", (100, 100, 1500, 700), stati=[ATTIVA], figli=[Ogg(29, "Festa", (850, 130, 80, 24)), quattro.o, Ogg(29, "Consegna", (1200, 130, 80, 24)), qt.o, Ogg(43, "Conferma", (120, 600, 90, 24), stati=[PRENDE]),
                                                                       Ogg(29, "7", (120, 640, 20, 20))])
L.programma("calendari", w2)
L.APERTE[:] = [L.finestra(6, w2, app="Calendari")]


def fotografia(x, y, w, h):
    """Quello che si vedrebbe: il giorno scelto di GTK 4 ha lo sfondo blu, oggi ha solo una riga sotto."""
    img = Image.new("RGB", (w, h), "#fafafa")
    d = ImageDraw.Draw(img)
    primo = quattro.pagina - datetime.timedelta(quattro.pagina.weekday())
    for i in range(42):
        g, (r, c) = primo + datetime.timedelta(i), divmod(i, 7)
        a, b = quattro.x + 40 + c * 34 - x, quattro.y + 55 + r * 24 - y
        if g == quattro.data:
            d.rounded_rectangle((a, b, a + 33, b + 23), 4, "#3584e4")
        d.text((a + 10, b + 5), str(g.day), "#ffffff" if g == quattro.data else "#303030")
        if g == OTTO:
            d.line((a + 8, b + 20, a + 26, b + 20), "#3584e4")
    return img


foto.prendi = fotografia
letti = leggi()
ver({n: (e["t"], e["v"], e["s"]) for n, e in letti.items()} == {"Festa": ("Edit", "24/12/2026", "una data, calendario"), "Consegna": ("Edit", "24/12/2026", "una data, calendario"), "Conferma": ("Button", "", "")},
    "un calendario e' una riga sola, con la sua data e col nome che gli sta sopra: non cinquanta numeri", {n: (e["t"], e["v"], e["s"]) for n, e in letti.items()})
ver([e["n"] for e in elementi._chiedi()["elementi"] if e["t"] == "Text"] == ["Festa", "Consegna", "7"], "le altre scritte ci sono ancora, anche un numero da solo", elementi._chiedi()["elementi"])
ver((letti["Festa"]["x"], letti["Festa"]["y"]) == (906, 172), "un clic sul calendario va sulla testata, non su un giorno a caso", letti["Festa"])
for n, cal, testo, voluto in (("Festa", quattro, "15 agosto 2027", "2027-08-15"), ("Festa", quattro, "31/01/2026", "2026-01-31"), ("Festa", quattro, "31 marzo 2025", "2025-03-31"), ("Festa", quattro, "1 giugno 2025", "2025-06-01"), ("Festa", quattro, "3 gennaio 2026", "2026-01-03"), ("Consegna", qt, "6 gennaio 2027", "2027-01-06"),
                              ("Consegna", qt, "28/02/2028", "2028-02-28"), ("Consegna", qt, "31 dicembre 2026", "2026-12-31")):
    L.EVENTI.clear()
    r = pc_schermo.scrivi_testo({"nome": n, "testo": testo})
    g = datetime.date.fromisoformat(voluto)
    ver(str(cal.data) == voluto and f"Messo «{g:%d/%m/%Y}» in «{n}»" in r, f"«{testo}» nel calendario {cal.come}", (cal.data, r, L.EVENTI[-6:]))
    ver(sum(e[0] == "mouse" and e[2] for e in L.EVENTI) <= 1, "  con un clic solo, sul giorno", L.EVENTI)
prima = qt.data
try:
    r = "SCRITTO " + pc_schermo.scrivi_testo({"nome": "Consegna", "testo": "1 dicembre 2026"})
except pc_schermo.ErroreSchermo as exc:
    r = str(exc)
ver("non ha preso 01/12/2026" in r and qt.data == prima, "un giorno che non si puo' scegliere: lo dice, e resta quello di prima", (r, qt.data))
letto = V.interroga(L.finestra(6, w2, app="Calendari"))
dietro = next(e for e in letto["elementi"] if (e.get("data") or {}).get("che") == "gtk4")
L.APERTE[:] = [L.finestra(5, w), L.finestra(6, w2, app="Calendari")]
L.EVENTI.clear()
try:
    r = "SCRITTO " + D.scrivi({**dietro, "n": "Festa"}, "4 maggio 2027")
except ValueError as exc:
    r = str(exc)
ver("serve la finestra davanti" in r and not L.EVENTI and quattro.data == datetime.date(2026, 1, 3), "da dietro un calendario non si tocca, e dice che cosa fare", (r, L.EVENTI))


# ------------------------------------------------------------------ quello di GTK 3, che non dice niente a nessuno
class DiGtk3:
    """Un disegno e basta: si sfoglia coi tasti, si clicca per posizione. La settimana comincia di domenica."""

    def __init__(self, quando, x, y):
        self.data, self.x, self.y = quando, x, y
        self.o = Ogg(5, "", (x, y, 232, 164), stati=[PRENDE], cliccato=self.clic)

    def caselle(self):
        primo = self.data.replace(day=1)
        primo -= datetime.timedelta(primo.isoweekday() % 7)
        return [(primo + datetime.timedelta(i), 4 + (i % 7) * 32, 50 + (i // 7) * 18) for i in range(42)]

    def tasti(self, tasti):
        if CURSORE not in self.o.stati or tasti[0] != "ctrl":
            return
        n = self.data.year * 12 + self.data.month - 1 + {"right": 1, "left": -1, "down": 12, "up": -12}[tasti[1]]
        self.data = self.data.replace(year=n // 12, month=n % 12 + 1, day=min(self.data.day, calendar.monthrange(n // 12, n % 12 + 1)[1]))

    def clic(self, x, y):
        self.data = next((g for g, a, b in self.caselle() if a <= x - self.x < a + 32 and b <= y - self.y < b + 18), self.data)

    def foto(self, x, y, w, h):
        img = Image.new("RGB", (w, h), "white")
        d = ImageDraw.Draw(img)
        d.text((60, 6), f"{IT[1][self.data.month - 1]} {self.data.year}", "black")
        for g, a, b in self.caselle():
            if g == self.data:
                d.rectangle((a, b, a + 31, b + 17), "#3584e4")
            d.text((a + 8, b + 3), str(g.day), "white" if g == self.data else "black")
        return img

    def parole(self, _grigi, _largo, _alto):
        """Quello che ne legge un lettore di scritte vero: quasi tutto giusto, uno sbagliato, qualcuno saltato."""
        giorni = [("51" if g.day == 5 else str(g.day), a + 8, b + 4, 14, 10) for g, a, b in self.caselle() if g.day not in (11, 17) and g.month == self.data.month]
        return [[(IT[1][self.data.month - 1], 60, 6, 50, 11), (str(self.data.year), 116, 6, 26, 11)], [("dom", 8, 32, 20, 10), ("lun", 40, 32, 20, 10)], giorni]


tre = DiGtk3(datetime.date(2026, 12, 24), 300, 200)
w3 = Ogg(23, "Agenda", (100, 100, 700, 500), stati=[ATTIVA], figli=[Ogg(29, "Festa:", (300, 170, 80, 24)), tre.o])
L.programma("agenda", w3)
L.APERTE[:] = [L.finestra(7, w3, app="Agenda")]
L.STATO["a_chi"], foto.prendi, linux.parole = tre.tasti, tre.foto, tre.parole
e = leggi()["Festa"]
ver((e["t"], e["v"], e["s"]) == ("Edit", "24/12/2026", "una data, calendario"), "il calendario di GTK 3 si legge dall'immagine: mese, anno e giorno scelto", e)
ver(all(abs(x - 300 - a - 16) <= 2 and abs(y - 200 - b - 9) <= 2 for (x, y), (g, a, b) in zip(e["data"]["giorni"], [c for c in tre.caselle() if c[0].month == 12])), "si sa dove sta ogni giorno, anche quelli che il lettore ha sbagliato", e["data"]["giorni"])
for testo, voluto in (("15 agosto 2027", "2027-08-15"), ("31/01/2027", "2027-01-31"), ("29 febbraio 2028", "2028-02-29"), ("31 marzo 2026", "2026-03-31"), ("5 marzo 2026", "2026-03-05")):
    r = pc_schermo.scrivi_testo({"nome": "Festa", "testo": testo})
    ver(str(tre.data) == voluto and "Messo «" in r, f"«{testo}» nel calendario di GTK 3", (tre.data, r))
linux.parole = lambda *_a: []
D._GUARDATI.clear()
e = leggi()["Festa"]
ver((e["v"], e["s"]) == ("", "una data, calendario"), "se non si legge non si inventa una data", e)
try:
    r = "SCRITTO " + pc_schermo.scrivi_testo({"nome": "Festa", "testo": "1 marzo 2027"})
except pc_schermo.ErroreSchermo as exc:
    r = str(exc)
ver("non si lascia leggere" in r and str(tre.data) == "2026-03-05", "e non si clicca a caso", r)

# ------------------------------------------------------------------ dove si scrive prima il mese
import os  # noqa: E402
os.environ["LC_TIME"] = "en_US.UTF-8"
ver(campi_data._prima_il_mese() and campi_data.come_nel_campo("11/03/2026", "4 dicembre 2026") == "12/04/2026", "un campo di testo si riempie nell'ordine di questo computer", campi_data.come_nel_campo("11/03/2026", "4 dicembre 2026"))
os.environ["LC_TIME"] = "it_IT.UTF-8"
ver(not campi_data._prima_il_mese(), "e in Italia prima il giorno")
L.fine()
