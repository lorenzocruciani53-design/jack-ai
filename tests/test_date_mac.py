"""I campi data e ora dei programmi del Mac (app/campi_data_mac.py), provati con un Mac finto (mac_finto.py). Quelli veri: scripts/pc_finti/cose_sportello.py.
    python tests/test_date_mac.py
"""
import datetime
import threading
import time

import mac_finto as M
from mac_finto import El, data, ver

from app import campi_data, campi_data_mac, elementi, mac, mano, pc_schermo

mano.WINDOWS = pc_schermo.WINDOWS = False
pc_schermo._GEO.update(t=time.time() + 10**9, v=[(0, 0, 1440, 900)])
_dormi, time.sleep = time.sleep, lambda s: _dormi(min(s, 0.005))
OGGI = datetime.date(2026, 12, 25)

avvisi = []     # quello che il programma sa delle sue date


def campo_data(zona, parti, quando, nome="", figli=(), minimo=None, sordo=False, **altro):
    def cambia(el, che, v):
        if che == "AXValue" and not sordo:
            v = minimo if minimo and v.secondi < minimo.secondi else v
            el.a["AXValue"] = v
            avvisi.append((nome, f"{datetime.datetime.fromtimestamp(v.secondi):%Y-%m-%d %H:%M}"))
    return El("AXDateTimeArea", zona, figli, cambia=cambia, AXValue=quando, AXDateTimeComponents=parti, **altro)


scritta = lambda t, x, y, w=138: El("AXStaticText", (x, y, w, 24), AXValue=t)
freccine = El("AXIncrementor", (361, 149, 19, 24), [El("AXButton", (361, 149, 19, 12), AXSubrole="AXIncrementArrow"), El("AXButton", (361, 161, 19, 12), AXSubrole="AXDecrementArrow")], AXValue=0.5)
ALLE = data(2026, 12, 24, 9, 5)
giorno = campo_data((229, 149, 149, 25), 0xE0, ALLE, "Giorno", [freccine])
ora = campo_data((229, 185, 92, 29), 0x0C, ALLE, "Ora")
insieme = campo_data((229, 229, 219, 25), 0xEC, ALLE, "Promemoria")
festa = campo_data((489, 131, 172, 162), 0xE0, ALLE, "Festa", AXHelp="Usa i tasti freccia per navigare nel selettore.")   # il calendario di macOS 26
consegna = campo_data((229, 270, 149, 25), 0xE0, ALLE, "Consegna", minimo=data(2026, 12, 20, 9, 5))
fermo = campo_data((229, 310, 149, 25), 0xE0, ALLE, "Chiusura", AXEnabled=False)
muto = campo_data((229, 350, 149, 25), 0xE0, ALLE, "Ritiro", sordo=True)
sito = El("AXDateField", (489, 350, 150, 25), [El("AXTextField", (489, 350, 40, 25), AXTitle="Giorno del sito", AXValue="24")], AXValue="2026-12-24")
w = El("AXWindow", (60, 60, 640, 548), [scritta("Nome", 81, 107), El("AXTextField", (229, 105, 222, 28), AXDescription="Nome", AXValue=""), scritta("Giorno", 81, 147), giorno, scritta("Ora", 81, 187),
                                        ora, scritta("Promemoria", 81, 227), insieme, scritta("Festa", 491, 107), festa, scritta("Consegna:", 81, 268), consegna, scritta("Chiusura", 81, 308), fermo,
                                        scritta("Ritiro", 81, 348), muto, sito, El("AXButton", (86, 500, 168, 24), AXTitle="Conferma")], AXTitle="Sportello")
app = M.programma(77, "Sportello", w)
M.STATO["davanti"] = 77
M.FINESTRE[:] = [M.finestra(23, 77, "Sportello", 60, 60, 640, 548)]

letti = {e["n"]: e for e in elementi._chiedi()["elementi"] if e["t"] != "Text"}
ver({n: (letti[n]["t"], letti[n]["v"], letti[n]["s"]) for n in ("Giorno", "Ora", "Promemoria", "Festa")} == {
    "Giorno": ("Edit", "24/12/2026", "una data"), "Ora": ("Edit", "09:05", "un orario"), "Promemoria": ("Edit", "24/12/2026 09:05", "data e ora"), "Festa": ("Edit", "24/12/2026", "una data")},
    "i campi data si trovano, col nome della scritta accanto e quello che c'e' dentro; il calendario col nome che gli sta sopra", letti)
ver((letti["Festa"]["x"], letti["Festa"]["y"]) == (523, 143), "un clic sul calendario va sulla testata, non su un giorno a caso", letti["Festa"])
ver(letti["Chiusura"]["s"] == "una data, spento", "uno spento si vede che e' spento", letti["Chiusura"])
ver("Giorno del sito" in letti and not letti["Giorno del sito"].get("data") and "" not in letti, "le date dei siti restano quelle di prima, e le freccine non fanno righe senza nome", list(letti))
senza_nome = campi_data.col_loro_nome([{"n": "", "t": "Edit", "z": (400, 100, 600, 300), "data": 1}, {"n": "Ora", "t": "Text", "z": (100, 190, 200, 210)}])
ver(senza_nome[0]["n"] == "calendario", "un calendario senza niente sopra non si prende il nome di un altro campo", senza_nome)
di_fianco = campi_data.col_loro_nome([{"n": "", "t": "Edit", "z": (400, 100, 600, 300), "data": 1}, {"n": "Ora", "t": "Text", "z": (300, 190, 390, 210)}, {"n": "Inizio:", "t": "Text", "z": (300, 104, 390, 124)}])
ver(di_fianco[0]["n"] == "Inizio", "o prende la scritta accanto alla sua prima riga", di_fianco)

# ---- scrivere
metti = lambda nome, testo: campi_data_mac.riempi(campi_data_mac.Campo(letti[nome]["data"]), testo, nome, OGGI)
adesso = lambda el: f"{datetime.datetime.fromtimestamp(el.a['AXValue'].secondi):%Y-%m-%d %H:%M}"
for nome, el, testo, voluto, detto in (("Giorno", giorno, "12/01/2027", "2027-01-12 09:05", "12/01/2027"), ("Giorno", giorno, "3 novembre 2026", "2026-11-03 09:05", "03/11/2026"),
                                       ("Giorno", giorno, "31 gennaio 2027", "2027-01-31 09:05", "31/01/2027"), ("Ora", ora, "14:30", "2026-12-24 14:30", "14:30"),
                                       ("Promemoria", insieme, "14:30", "2026-12-24 14:30", "24/12/2026 14:30"), ("Promemoria", insieme, "12 gennaio 2027", "2027-01-12 14:30", "12/01/2027 14:30"),
                                       ("Promemoria", insieme, "domani alle 8", "2026-12-26 08:00", "26/12/2026 08:00"), ("Festa", festa, "6 gennaio 2027", "2027-01-06 09:05", "06/01/2027"),
                                       ("Consegna", consegna, "7 gennaio 2027", "2027-01-07 09:05", "07/01/2027")):
    avvisi.clear()
    r = metti(nome, testo)
    ver(adesso(el) == voluto and avvisi == [(nome, voluto)] and r == f"Messo «{detto}» in «{nome}»", f"«{testo}» in «{nome}»: cambia solo quello che si e' chiesto, e il programma lo sa", (adesso(el), avvisi, r))
r = metti("Giorno", "15 marzo")
ver(adesso(giorno) == "2027-03-15 09:05" and "l'anno non era detto" in r, "senza anno: il piu' vicino, e lo dice", (adesso(giorno), r))


def rifiuta(nome, testo):
    try:
        return "SCRITTO: " + metti(nome, testo)
    except ValueError as exc:
        return str(exc)


r = rifiuta("Consegna", "1 dicembre 2026")
ver("non ha preso 01/12/2026: si e' fermato a «20/12/2026», e adesso c'e' di nuovo «07/01/2027»" in r and adesso(consegna) == "2027-01-07 09:05", "un giorno che il programma non accetta: lo dice e rimette quello di prima", r)
r = rifiuta("Ritiro", "1 marzo 2027")
ver("non ha preso 01/03/2027" in r and adesso(muto) == "2026-12-24 09:05", "un campo che non ascolta: non si dice fatto", r)
ver("spento" in rifiuta("Chiusura", "1 marzo 2027") and "vuole un orario come 14:30" in rifiuta("Ora", "12 gennaio") and "vuole una data come" in rifiuta("Giorno", "boh"),
    "spento, o scritto male: si dice perche'", (rifiuta("Ora", "12 gennaio"), rifiuta("Giorno", "boh")))

# ---- dalla porta di Jack: niente tasti battuti nel campo
M.EVENTI.clear()
r = pc_schermo.scrivi_testo({"nome": "Giorno", "testo": "12/01/2027"})
ver(adesso(giorno) == "2027-01-12 09:05" and "Messo «12/01/2027» in «Giorno»" in r, "pc_scrivi_testo riempie il campo data", r)
ver(not [e for e in M.EVENTI if e["tipo"] == "tasto" or "Down" in e["tipo"]], "senza cliccarci e senza battere un tasto", M.EVENTI)
app.a["AXFocusedUIElement"] = insieme
ver(campi_data.sotto_il_cursore() is insieme, "il campo data col cursore si riconosce")
r = pc_schermo.scrivi_testo({"testo": "1 febbraio 2027 alle 10:15"})
ver(adesso(insieme) == "2027-02-01 10:15" and "Messo «01/02/2027 10:15»" in r, "e se ci si scrive senza dire il campo la data ci arriva lo stesso", (adesso(insieme), r))
app.a["AXFocusedUIElement"] = w.a["AXChildren"][1]
ver(campi_data.sotto_il_cursore() is None, "un campo di testo non e' una data")
try:
    pc_schermo.scrivi_testo({"nome": "Consegna", "testo": "1 dicembre 2026"}); r = "SCRITTO"
except pc_schermo.ErroreSchermo as exc:
    r = str(exc)
ver("non ha preso 01/12/2026" in r, "il no del programma arriva a Jack com'e'", r)



# ---- i siti, in Safari: com'erano fatti quelli letti su un Mac vero il 25/12/2026
class DelSito:
    """Un <input type=date|time|datetime-local>: un pezzo per il giorno, uno per il mese... La data la dice; se gliela si cambia da dentro dice di si' e non fa niente. Conta solo quello che
    si batte su ogni pezzo, col cursore li'."""
    LARGHI = {"mese": 17, "giorno": 17, "anno": 31, "ore": 17, "minuti": 17, "mezza": 20}

    def __init__(self, nome, y, parti, nomi, pieno=None):
        self.nome, self.battuto, self.sordo, self.lento, self.si_ferma, self.in_viaggio = nome, {}, False, 0, 0, []
        self.vale = dict(pieno or dict.fromkeys(nomi, 0))
        self.pezzi, x = {}, 356
        for chi, detto in nomi.items():
            self.pezzi[chi] = El("AXIncrementor", (x, y + 4, self.LARGHI[chi], 16), cambia=self.cursore, AXTitle=detto, AXValue=lambda chi=chi: float(self.vale[chi]),
                                 AXValueDescription=lambda chi=chi: ("AM", "PM")[self.vale[chi]] if chi == "mezza" else str(self.vale[chi]))
            x += self.LARGHI[chi] + 3
        dentro = El("AXGroup", (354, y + 2, 140, 20), [El("AXGroup", (354, y + 2, 140, 20), list(self.pezzi.values()))])
        self.el = El("AXDateTimeArea", (352, y, 145, 24), [dentro], cambia=lambda *_a: 0, AXTitle=nome, AXDOMIdentifier="", AXDateTimeComponents=parti, AXValue=self.data)

    def pieno(self):
        return all(self.vale[k] for k in ("giorno", "mese", "anno") if k in self.vale)

    def quando(self):
        v, ora = self.vale, self.vale.get("ore", 0)
        if "mezza" in v:
            ora = ora % 12 + 12 * v["mezza"]
        return datetime.datetime(v.get("anno", 1970), v.get("mese", 1), v.get("giorno", 1), ora, v.get("minuti", 0), tzinfo=datetime.timezone.utc)

    def data(self):
        try:
            return M.Data(self.quando().timestamp()) if self.pieno() else M.Data(datetime.datetime(2026, 12, 25, tzinfo=datetime.timezone.utc).timestamp())
        except ValueError:   # 31 febbraio
            return None

    def cursore(self, el, che, v):
        while self.si_ferma and self.in_viaggio:   # la pagina ferma risponde solo dopo aver finito con i tasti
            time.sleep(0.01)
        if che == "AXFocused" and v:   # e il browser passa davanti a tutti (visto su un Mac vero)
            M.STATO["davanti"] = 88
            M.FINESTRE.sort(key=lambda w: w["kCGWindowOwnerPID"] != 88)
            web.a["AXFocusedUIElement"] = el
            self.battuto.clear()

    def tasto(self, e):
        if e.get("tipo") != "tasto" or not e["giu"] or M.STATO["davanti"] != 88 or self.sordo:
            return
        aspetta = self.lento or (self.si_ferma if e["codice"] == mac.CODICI["up"] else 0)
        if aspetta:   # le cifre arrivano alla pagina dopo un po', e vanno dove sta il cursore allora
            self.in_viaggio.append(e)
            threading.Timer(aspetta, lambda: (self.arriva(self.in_viaggio[0]), self.in_viaggio.pop(0))).start()
        else:
            self.arriva(e)

    def arriva(self, e):
        chi = next((k for k, x in self.pezzi.items() if x is web.a.get("AXFocusedUIElement")), None)
        if chi == "mezza" and e["codice"] == mac.CODICI["up"]:
            self.vale[chi] = 1 - self.vale[chi]
        elif chi and str(e.get("carattere") or "").isdigit():
            self.battuto[chi] = self.battuto.get(chi, "") + e["carattere"]
            self.vale[chi] = int(self.battuto[chi])
        else:
            return
        if self.pieno() and self.data():
            avvisi.append((self.nome, f"{self.quando():%Y-%m-%d %H:%M}"))


INGLESE = {"mese": "month", "giorno": "day", "anno": "year", "ore": "hour", "minuti": "minutes", "mezza": ""}
solo = lambda *chi: {k: INGLESE[k] for k in chi}
arrivo = DelSito("Arrivo", 143, 224, solo("mese", "giorno", "anno"), {"mese": 12, "giorno": 24, "anno": 2026})
alle = DelSito("Alle", 182, 14, solo("ore", "minuti", "mezza"), {"ore": 9, "minuti": 5, "mezza": 1})
quando = DelSito("Quando", 221, 238, solo("mese", "giorno", "anno", "ore", "minuti", "mezza"), {"mese": 12, "giorno": 24, "anno": 2026, "ore": 9, "minuti": 5, "mezza": 0})
vuota = DelSito("Partenza", 260, 224, {"giorno": "giorno", "mese": "mese", "anno": "anno"})
vuoto = DelSito("Ritorno", 300, 238, {"giorno": "päivä", "mese": "kuukausi", "anno": "vuosi", "ore": "tunti", "minuti": "minuutti"})
SITO = (arrivo, alle, quando, vuota, vuoto)
pagina = El("AXWindow", (300, 60, 700, 500), [El("AXWebArea", (300, 100, 700, 460), [s.el for s in SITO])], AXTitle="Modulo")
web = M.programma(88, "Safari", pagina)
M.STATO["davanti"] = 88
M.FINESTRE[:] = [M.finestra(40, 88, "Modulo", 300, 60, 700, 500), M.finestra(23, 77, "Sportello", 60, 60, 640, 548)]
miei = []
_mio, mano.mio = mano.mio, lambda *a, **k: (miei.append(len(M.EVENTI)), _mio(*a, **k))[1]


def tasti(e):
    for s in SITO:
        s.tasto(e)


M.STATO["a_chi"] = tasti
letti = {e["n"]: e for e in elementi._chiedi()["elementi"] if e["t"] != "Text"}
ver({n: (e["v"], e["s"]) for n, e in letti.items()} == {"Arrivo": ("24/12/2026", "una data"), "Alle": ("21:05", "un orario"), "Quando": ("24/12/2026 09:05", "data e ora"),
                                                        "Partenza": ("", "una data"), "Ritorno": ("", "data e ora")}, "le date di un sito si leggono senza spostarle di fuso, e una vuota e' vuota", letti)


def nel_sito(sito, testo):
    M.EVENTI.clear(); avvisi.clear(); miei.clear()
    try:
        r = campi_data_mac.riempi(campi_data_mac._campo(sito.el), testo, sito.nome, OGGI)
    except ValueError as exc:
        r = f"NO: {exc}"
    battuti = [i + 1 for i, e in enumerate(M.EVENTI) if e["tipo"] == "tasto" and not e["giu"]]
    return r, avvisi[-1][1] if avvisi else "", len(battuti), all(i in miei for i in battuti)


for sito, testo, voluto, quanti, detto in ((arrivo, "12 gennaio 2027", "2027-01-12 00:00", 8, "12/01/2027"), (arrivo, "15/01/2027", "2027-01-15 00:00", 2, "15/01/2027"), (alle, "14:30", "1970-01-01 14:30", 4, "14:30"),
                                           (alle, "8:30", "1970-01-01 08:30", 3, "08:30"), (quando, "18:45", "2026-12-24 18:45", 5, "24/12/2026 18:45"), (quando, "3 marzo 2027", "2027-03-03 18:45", 8, "03/03/2027 18:45"),
                                           (vuota, "7 marzo 2027", "2027-03-07 00:00", 8, "07/03/2027"), (vuoto, "8 aprile 2027 alle 0:15", "2027-04-08 00:15", 12, "08/04/2027 00:15")):
    r, sa, n, segnati = nel_sito(sito, testo)
    ver(r == f"Messo «{detto}» in «{sito.nome}»" and sa == voluto and n == quanti, f"sito: «{testo}» in «{sito.nome}», battendo solo i pezzi che cambiano, e la pagina lo sa", (r, sa, n))
    ver(segnati, "  ogni tasto e' segnato come di Jack")
quando.lento = 0.08
r, sa, n, _s = nel_sito(quando, "9 maggio 2028 alle 7:40")
quando.lento = 0
ver(r == "Messo «09/05/2028 07:40» in «Quando»" and quando.vale == {"mese": 5, "giorno": 9, "anno": 2028, "ore": 7, "minuti": 40, "mezza": 0} and n == 13,
    "sito: se la pagina e' lenta aspetta che ogni pezzo sia arrivato, e la freccia di mattina e pomeriggio la preme una volta", (r, quando.vale, n))
_aspetta, campi_data_mac._aspetta = campi_data_mac._aspetta, lambda vero, secondi: _aspetta(vero, min(secondi, 0.1))
quando.si_ferma = 0.3
r, sa, n, _s = nel_sito(quando, "alle 19:40")
quando.si_ferma = 0
campi_data_mac._aspetta = _aspetta
ver(r == "Messo «09/05/2028 19:40» in «Quando»" and n == 1, "sito: se la freccia si fa aspettare non la preme due volte (tornerebbe com'era)", (r, quando.vale, n))
vuoto.vale = dict.fromkeys(vuoto.vale, 0)
r, sa, n, _s = nel_sito(vuoto, "8 aprile 2027")
ver("vuole giorno e ora insieme" in r and not n, "sito: un campo vuoto che vuole giorno e ora non si riempie a meta'", (r, n))
arrivo.sordo = True
r, sa, n, _s = nel_sito(arrivo, "1 febbraio 2027")
ver(r.startswith("NO: «Arrivo» non ha preso 01/02/2027"), "sito: se il campo non prende i tasti non si dice fatto", r)
arrivo.sordo = False
M.STATO["davanti"] = 77   # la sua finestra e' davanti, ma il programma attivo e' un altro: i tasti andrebbero a quello
r, sa, n, _s = nel_sito(arrivo, "1 febbraio 2027")
ver(r == "Messo «01/02/2027» in «Arrivo»" and M.STATO["davanti"] == 88, "sito: prima dei tasti il browser si rende attivo", (r, M.STATO["davanti"]))
M.STATO["davanti"] = 77
M.FINESTRE.reverse()
app.a["AXFocusedUIElement"] = w.a["AXChildren"][1]
r, sa, n, _s = nel_sito(arrivo, "9 febbraio 2027")
ver("porta davanti la finestra del browser" in r and not n and M.STATO["davanti"] == 77, "sito: se davanti c'e' un altro programma non batte niente, e non glielo toglie", (r, n))
M.STATO["davanti"] = 88
M.FINESTRE.reverse()
M.FINESTRE.insert(0, M.finestra(41, 88, "Un'altra pagina", 200, 60, 700, 500))
M.EVENTI.clear()
try:
    r = campi_data.scrivi({"n": "Arrivo", "data": arrivo.el, "nella": 40}, "10 febbraio 2027")
except ValueError as exc:
    r = f"NO: {exc}"
ver("porta davanti la finestra del browser" in r and not M.EVENTI, "sito: nemmeno se davanti c'e' un'altra finestra dello stesso browser", r)
del M.FINESTRE[0]
r = campi_data.scrivi({"n": "Arrivo", "data": arrivo.el, "nella": 40}, "10 febbraio 2027")
ver("Messo «10/02/2027»" in r, "sito: portata davanti la sua, si scrive", r)
web.a["AXFocusedUIElement"] = quando.pezzi["giorno"]
ver(campi_data.sotto_il_cursore() is quando.el, "sito: il cursore su un pezzo e' il cursore nel campo")
M.STATO.update(davanti=77, a_chi=None)
mano.mio = _mio

M.STATO["lingua"] = "M/d"
ver(campi_data._prima_il_mese() and campi_data.come_si_legge(datetime.datetime(2026, 11, 3, 9, 5), "data e ora") == "2026-11-03 09:05", "dove si scrive prima il mese la data si legge senza dubbi")
ver(campi_data.come_nel_campo("11/03/2026", "4 dicembre 2026") == "12/04/2026", "e un campo di testo si riempie nell'ordine di quel Mac", campi_data.come_nel_campo("11/03/2026", "4 dicembre 2026"))
M.fine()
