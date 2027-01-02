"""«I posti vanno a chi ha scritto prima» (app/chi_prima_arriva.py): 2/1/2027. Nomi inventati."""
import re
import time

from casa_finta import fine, ver

from app import chi_prima_arriva as C


def m(chi, data, testo, oggetto="corso"):
    return f"«Download/{chi}.eml»\nMAIL SALVATA\nDa: {chi} <{chi.lower().replace(' ', '.')}@posta.test>\nA: Elvira Casadio <elvira@posta.test>\nData: {data}\nOggetto: {oggetto}\n\n{testo}\n\n{chi}\n\nNon ha allegati."


LETTI = {"1.eml": m("Lidia Fonti", "27/12/2026, 08:12", "Vorrei venire il 23."), "2.eml": m("Marco Serafini", "27/12/2026, 19:40", "Veniamo in due."), "3.eml": m("Greta Olmi", "28/12/2026, 07:55", "Mi tieni un posto?"),
         "4.eml": m("Ivo Ravelli", "28/12/2026, 12:30", "Mi iscrivo."), "5.eml": m("Bea Lanzi", "29/12/2026, 18:00", "Ci sono, se non posso venire avviso."), "6.eml": m("Greta Olmi", "30/12/2026, 09:00", "Purtroppo non posso più venire, scusami."),
         "7.eml": m("Ada Neri", "30/12/2026, 10:00", "Siamo in due."), "8.eml": m("Ugo Bini", "30/12/2026, 08:00", "Un posto per me.")}
CHIEDE = "Ho cinque posti per il corso. Le mail sono nei Download. I posti vanno a chi ha scritto prima, e chi porta qualcuno ne occupa due. Un foglio per chi viene e uno per chi resta in lista d'attesa."
TESTA = ["Nome", "Telefono", "Posti occupati", "Data iscrizione"]
Q = {"Lidia Fonti": ("27/12/2026", 1), "Marco Serafini": ("27/12/2026", 2), "Greta Olmi": ("28/12/2026", 1), "Ivo Ravelli": ("28/12/2026", 1), "Bea Lanzi": ("29/12/2026", 1), "Ada Neri": ("30/12/2026", 2), "Ugo Bini": ("30/12/2026", 1)}
riga = lambda n, testo=False: [n, "333 5550000", f"{Q[n][1]} (io e un altro)" if testo else Q[n][1], Q[n][0]]  # noqa: E731
foglio = lambda vengono, attesa, **k: {"formato": "excel", "titolo": "Corso", "fogli": [{"nome": "Chi viene", "righe": [TESTA, *[riga(n, **k) for n in vengono]]}, {"nome": "Lista d'attesa", "righe": [TESTA, *[riga(n, **k) for n in attesa]]}]}  # noqa: E731
st = lambda l=LETTI: {"documenti_letti": dict(l)}  # noqa: E731
GIUSTO = foglio(["Lidia Fonti", "Marco Serafini", "Ivo Ravelli", "Bea Lanzi"], ["Ugo Bini", "Ada Neri"])
ver(C.fermo(st(), GIUSTO, CHIEDE) == "", "quello giusto passa", C.fermo(st(), GIUSTO, CHIEDE))
s = st()
no = C.fermo(s, foglio(["Lidia Fonti", "Marco Serafini", "Greta Olmi", "Ivo Ravelli", "Ada Neri"], ["Bea Lanzi", "Ugo Bini"], testo=True), CHIEDE)
ver("Ha disdetto, e non va in nessuno dei due fogli: Greta Olmi" in no and "ci sono 6 posti, e sono 5" in no and "Bea Lanzi ha scritto prima di Ada Neri" in no, "chi ha disdetto, i posti, chi ha scritto prima", no)
ver("vengono Lidia Fonti (27/12, 08:12, 1: fanno 1); Marco Serafini (27/12, 19:40, 2: fanno 3); Ivo Ravelli (28/12, 12:30, 1: fanno 4); Bea Lanzi (29/12, 18:00, 1: fanno 5). In lista d'attesa: Ugo Bini (30/12, 08:00, 1); Ada Neri" in no, "la fila contata", no)
SBAGLIATO = foglio(["Lidia Fonti", "Marco Serafini", "Greta Olmi", "Ivo Ravelli", "Ada Neri"], ["Bea Lanzi", "Ugo Bini"])
s = st()
ver(C.fermo(s, SBAGLIATO, CHIEDE) and C.fermo(s, SBAGLIATO, CHIEDE) == "", "la stessa chiamata ripetuta passa")
CORTO = foglio(["Lidia Fonti", "Marco Serafini", "Ivo Ravelli"], ["Bea Lanzi", "Ugo Bini", "Ada Neri"])
x_ = C.fermo(s, CORTO, CHIEDE)
ver("i posti presi sono 4 su 5, e per Bea Lanzi c'e' posto" in x_, "rifatto, e ne manca ancora uno", x_)
ver(C.fermo(s, foglio(["Greta Olmi"], ["Ugo Bini"]), CHIEDE) == "", "due volte al massimo")
DOPPIA = foglio(["Lidia Fonti", "Marco Serafini", "Ivo Ravelli", "Bea Lanzi"], ["Ugo Bini", "Ada Neri"])
DOPPIA["fogli"][0]["righe"].insert(4, ["Ivo Ravelli (seconda mail)", "", 1, "28/12/2026"])
x_ = C.fermo(st(), DOPPIA, CHIEDE)
ver("una persona sola: Ivo Ravelli." in x_ and "Bea Lanzi (29/12, 18:00, 1: fanno 5)" in x_ and "seconda mail" not in x_, "la stessa persona due volte", x_)
ver("Ugo Bini" not in C.fermo(st(), GIUSTO, CHIEDE) and "Greta Olmi" in C.fermo(st(), foglio(["Lidia Fonti", "Marco Serafini", "Ivo Ravelli", "Bea Lanzi"], ["Greta Olmi", "Ugo Bini"]), CHIEDE), "chi ha disdetto non aspetta nemmeno")
ver("Ugo Bini" in C.fermo(st(), foglio(["Lidia Fonti", "Marco Serafini", "Ivo Ravelli"], ["Bea Lanzi", "Ugo Bini"]), CHIEDE), "un posto libero, e uno che aspetta")
# ---- quando tace
ver(C.fermo(st(), foglio(["Greta Olmi", "Ada Neri"], ["Lidia Fonti"]), CHIEDE.replace("I posti vanno a chi ha scritto prima", "Scegli tu")) == "", "se l'ordine non l'ha detto")
ver(C.fermo(st(), foglio(["Ada Neri"], ["Lidia Fonti"]), CHIEDE.replace("Ho cinque posti per il corso", "Il corso è a gennaio")) == "", "se i posti non li ha detti")
ver(C.fermo(st(), {"formato": "excel", "fogli": [foglio(["Ada Neri"], [])["fogli"][0]]}, CHIEDE) == "", "un foglio solo")
ver(C.fermo(st({}), foglio(["Lidia Fonti", "Marco Serafini"], []), CHIEDE) == "", "senza mail, con le date del foglio giuste")
x_ = C.fermo(st({}), foglio(["Lidia Fonti", "Marco Serafini", "Ada Neri"], ["Bea Lanzi"]), CHIEDE)
ver("Bea Lanzi ha scritto prima di Ada Neri" in x_, "senza mail bastano le date scritte", x_)
ver(C.fermo(st({}), foglio(["Lidia Fonti", "Marco Serafini", "Ada Neri"], ["Ugo Bini"]), CHIEDE) == "", "stesso giorno, senza l'ora: non si sa")
UNO = foglio(["Lidia Fonti", "Marco Serafini", "Ivo Ravelli"], ["Ada Neri"])
ver(C.fermo(st(), UNO, CHIEDE) == "", "resta un posto, e la prima che aspetta ne vuole due")
for t, si in (("Devo rinunciare al corso.", True), ("Annullate pure la mia iscrizione", True), ("Non riesco a venire", True), ("Se non posso venire vi avviso", False), ("Non posso venire il 20, ma per il 23 mi iscrivo", False), ("Libero il mio posto", True),
              ("Ci vediamo sabato", False), ("Non ci sono problemi col parcheggio?", False)):
    ver(bool(C.disdette(C.mail({"a": m("Ada Neri", "30/12/2026, 10:00", t)}))) is si, f"{'disdice' if si else 'non disdice'}: {t}")
ver(C.disdette(C.mail({"a": m("Ada Neri", "30/12/2026, 10:00", "Non posso più venire"), "b": m("Ada Neri", "31/12/2026, 10:00", "Ho risolto, ci sono!")})) == [], "ha cambiato idea")
ver(C.disdette(C.mail({"a": m("Ada Neri", "30/12/2026, 10:00", "Va bene, a sabato!\n\nIl giorno 29/12/2026 Elvira ha scritto:\n> chi non può venire: non posso più venire")})) == [], "le parole di un'altra mail, sotto")
VUOTA = foglio(["Lidia Fonti", "Marco Serafini", "Greta Olmi", "Ivo Ravelli", "Ugo Bini"], [])
VUOTA["fogli"][1]["righe"] = []
x_ = C.fermo(st(), VUOTA, CHIEDE)
ver("Ha disdetto, e non va in nessuno dei due fogli: Greta Olmi" in x_ and "non sono in nessuno dei due fogli: Bea Lanzi (29/12, 18:00); Ada Neri (30/12, 10:00)" in x_, "la lista d'attesa lasciata vuota, e chi ha scritto e non c'è da nessuna parte", x_)
VUOTA["fogli"][1]["righe"] = [TESTA]
ver(C.fermo(st(), VUOTA, CHIEDE) != "", "la lista d'attesa coi soli nomi delle colonne")# ---- chi ha riletto, 2/1/2027: nonno e nipote con lo stesso nome, da due indirizzi
def _m(chi, data, testo, ind):
    return m(chi, data, testo).replace(re.search(r"<[^>]*>", m(chi, data, testo))[0], f"<{ind}@posta.test>")
DUE_ = {"1": _m("Mario Bruni", "27/12/2026, 08:00", "Mi iscrivo, un posto.", "mario.bruni"), "2": _m("Mario Bruni", "27/12/2026, 09:00", "Sono il nipote di Mario, mi iscrivo anch'io, un posto.", "mario.bruni98"),
        "3": _m("Ada Neri", "28/12/2026, 08:00", "Un posto.", "ada"), "4": _m("Ugo Bini", "28/12/2026, 09:00", "Un posto.", "ugo"), "5": _m("Lia Conti", "29/12/2026, 09:00", "Un posto.", "lia")}
T_ = ["Nome", "Posti occupati", "Data iscrizione"]
def _due(vengono, aspettano):
    return {"formato": "excel", "titolo": "Corso", "fogli": [{"nome": "Chi viene", "righe": [T_, *vengono]}, {"nome": "Lista d'attesa", "righe": [T_, *aspettano]}]}
Q_ = "Ho quattro posti per il corso. I posti vanno a chi ha scritto prima. Un foglio per chi viene e uno per chi resta in lista d'attesa."
GIUSTO_ = _due([["Mario Bruni", 1, "27/12/2026"], ["Mario Bruni (nipote)", 1, "27/12/2026"], ["Ada Neri", 1, "28/12/2026"], ["Ugo Bini", 1, "28/12/2026"]], [["Lia Conti", 1, "29/12/2026"]])
ver(C.fermo({"documenti_letti": DUE_}, GIUSTO_, Q_) == "", "due Mario Bruni da due indirizzi sono due persone", C.fermo({"documenti_letti": DUE_}, GIUSTO_, Q_))
UNO_ = {**DUE_, "2": DUE_["2"].replace("mario.bruni98", "mario.bruni")}
ver("una persona sola" in C.fermo({"documenti_letti": UNO_}, GIUSTO_, Q_), "dallo stesso indirizzo e' la stessa")
VIA_ = {**DUE_, "6": _m("Mario Bruni", "30/12/2026, 09:00", "Scusate, non posso piu' venire.", "mario.bruni98")}
ver(C.fermo({"documenti_letti": VIA_}, GIUSTO_, Q_) == "", "uno dei due ha disdetto, e non si sa quale: zitto")

t0 = time.time()
C.fermo({"documenti_letti": {str(i): m(f"Nome{'abcdefghij'[i % 10]} Uno", "30/12/2026, 10:00", "non posso " * 5000) for i in range(100)}}, foglio(["Lidia Fonti"], ["Ada Neri"]), CHIEDE + "ho 5 posti " * 500)
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)
fine()
