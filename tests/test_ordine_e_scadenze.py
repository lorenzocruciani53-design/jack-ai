"""«In ordine di scadenza», e «quelli già scaduti o che scadono entro il 31 marzo»: li conta il codice (26/12/2026, da un lavoro con un'AI vera: foglio in disordine, fatto due volte, e una lettera che
chiedeva il corso sbagliato). I documenti sono veri, in una cartella finta; l'AI e' un copione."""
import datetime
import time

import casa_finta as c
from app import copie_inutili, entro_quando as Q, ordine_chiesto as O

ver, OGGI = c.ver, datetime.date(2026, 12, 26)
G = lambda g, m, a: datetime.date(a, m, g)  # noqa: E731
TESTA = ["Persona", "Corso", "Scadenza"]
CORPO = [["Marco Bruni", "primo soccorso", "12/02/2027"], ["Marco Bruni", "carrello elevatore", "20 maggio 2028"], ["Denis Galli", "lavori in quota", "6/11/2026"], ["Teresa Orsini", "antincendio", datetime.date(2027, 6, 14)]]


def fila(chiesto, righe):
    righe = [list(r) for r in righe]
    return O.in_fila(righe, O.voluti(chiesto)), righe


detto, r = fila("fammi un foglio Excel con persona, corso e scadenza, in ordine di scadenza dalla più vecchia alla più lontana", [TESTA, *CORPO])
ver(detto == "Scadenza" and [x[1] for x in r[1:]] == ["lavori in quota", "primo soccorso", "antincendio", "carrello elevatore"], "in ordine di scadenza", (detto, r))
for frase, primo in (("ordinate per scadenza, dalla più lontana", "carrello elevatore"), ("ordinali per persona", "lavori in quota"), ("in ordine alfabetico per corso", "antincendio"), ("in ordine alfabetico", "lavori in quota"), ("in ordine cronologico", "lavori in quota"),
                     ("in ordine di data", "lavori in quota"), ("dalla più vicina alla più lontana", "lavori in quota"), ("sorted by deadline", ""), ("sortiert nach Scadenza", "lavori in quota"), ("trié par corso", "antincendio"), ("ordenado por persona", "lavori in quota"),
                     ("mettili in ordine", ""), ("in ordine", ""), ("fammi un ordine per Conti", ""), ("un foglio con le scadenze", ""), ("ordina per telefono", ""), ("in ordine decrescente di scadenza", "carrello elevatore")):
    detto, r = fila(frase, [TESTA, *CORPO])
    ver((r[1][1] == primo and bool(detto)) if primo else (not detto and r[1:] == CORPO), f"«{frase}»", (detto, r[1]))
SPESE = [["N.", "Negozio", "Importo", "Data"], [1, "Libreria", "1.250,50 €", "03/11"], [2, "Forno", 18.4, "05/11"], [3, "Vivaio", "€ 132,75", "01/11"], ["", "Totale", "=SUM(C2:C4)", ""]]
detto, r = fila("dal più caro al più economico", SPESE)
ver([x[1] for x in r] == ["Negozio", "Libreria", "Vivaio", "Forno", "Totale"] and [x[0] for x in r[1:4]] == [1, 2, 3], "dal piu' caro: i numeri progressivi restano 1, 2, 3 e il totale in fondo", (detto, r))
ver(fila("in ordine di data", SPESE)[0] == "", "date senza l'anno: non si sa, non si tocca")
ver(fila("in ordine di importo", [*SPESE[:3], [3, "Vivaio", "=C2*2", "01/11"], *SPESE[4:]])[0] == "", "una formula in mezzo: non si tocca")
ver(fila("in ordine di importo", [*SPESE[:3], ["Dicembre", "", "", ""], SPESE[3]])[0] == "", "un titoletto in mezzo: non si tocca")
ver([x[1] for x in fila("in ordine di importo", [*SPESE[:3], [3, "Vivaio", "", ""], *SPESE[4:]])[1][1:4]] == ["Forno", "Libreria", "Vivaio"], "chi non ce l'ha va in fondo")
ver(fila("in ordine di importo", [*SPESE[:3], [3, "Vivaio", "da vedere", ""], *SPESE[4:]])[0] == "", "un numero che non si legge: non si tocca")
detto, r = fila("in ordine di orario", [["Chi", "Orario"], ["a", "sabato 16 gennaio 2027, ore 15:00"], ["b", "16/01/2027 9:30"], ["c", "2027-01-15 18:00"]])
ver([x[0] for x in r[1:]] == ["c", "b", "a"], "lo stesso giorno: conta l'ora", r)
arg = {"formato": "word", "sezioni": [{"titolo": "x", "tabella": [TESTA, *[list(x) for x in CORPO]]}, "testo sciolto"], "fogli": None}
ver("Scadenza" in O.nel_documento(arg, "la tabella in ordine di scadenza") and arg["sezioni"][0]["tabella"][1][1] == "lavori in quota", "anche una tabella dentro a un documento")
for storto in ({}, {"fogli": "x", "sezioni": 5}, {"fogli": [{"righe": None}, 3], "tabella": [[1, 2]]}, {"fogli": [{"righe": [["a"], ["b"], ["c"]]}]}):
    ver(O.nel_documento(storto, "in ordine di data") == "", f"dati storti: {storto}")

# ------------------------------------------------------------ entro quando
for frase, scaduti, entro in (("i corsi già scaduti e quelli che scadono entro il 31 marzo 2027", True, G(31, 3, 2027)), ("quelli che scadono entro il 31 marzo", False, G(31, 3, 2027)), ("cosa scade entro fine gennaio?", False, G(31, 1, 2027)),
                              ("le bollette che scadono entro la fine dell'anno", False, G(31, 12, 2026)), ("quali polizze sono scadute?", True, None), ("scadono entro 30 giorni", False, G(25, 1, 2027)), ("scade entro tre mesi", False, G(26, 3, 2027)),
                              ("le cose in scadenza entro marzo", False, G(31, 3, 2027)), ("which certificates expire by March 31, 2027?", False, G(31, 3, 2027)), ("quelle che scadono entro fine mese", False, G(31, 12, 2026)), ("scadono entro il mese di febbraio", False, G(28, 2, 2027)), ("quelli scaduti o che scadono entro quest'anno", True, G(31, 12, 2026))):
    v = Q.limite(frase, OGGI)
    ver(bool(v) and v["scaduti"] == scaduti and v["entro"] == entro, f"limite: «{frase}»", v)
for frase in ("rispondetemi entro il 31 marzo", "mandami la lettera entro domani", "un foglio con persona, corso e scadenza", "fammi l'elenco dei documenti", "", None, "l'elenco di chi ha libri scaduti da più di 30 giorni", "scrivi una mail per sollecitare la fattura scaduta", "il codice era scaduto"):
    ver(Q.limite(frase, OGGI) is None, f"qui di scadenze entro un giorno non parla: «{frase}»", Q.limite(frase, OGGI))
for testo, quando in (("Data del corso: 14 giugno 2022\nValido fino al 14 giugno 2027", G(14, 6, 2027)), ("Scadenza\n31/01/2027", G(31, 1, 2027)), ("Emessa il 3/12/2026. Da pagare entro il 15/01/2027", G(15, 1, 2027)), ("Valid until March 3, 2028", G(3, 3, 2028)),
                      ("Prima rata, scadenza 1/2/2027\nSeconda rata, scadenza 1/3/2027", None), ("Nato il 3/4/1980", None), ("Scade tutto", None)):
    ver(Q.di(testo, OGGI) == quando, f"scadenza scritta: {testo[:40]!r}", Q.di(testo, OGGI))

# «entro» di un'altra cosa, il mese e l'anno prossimi, e i limiti che non si sanno leggere (27/12/2026)
for frase, scaduti, entro in (("chiedo di rifare entro marzo i corsi già scaduti", True, None), ("rifare al più presto, comunque entro febbraio, i corsi che sono scaduti", True, None), ("le fatture scadute le devo pagare entro il 10 gennaio, fammi l'elenco", True, None),
                              ("i due corsi scaduti vanno rifatti entro marzo", True, None), ("chiedo di rifare i corsi già scaduti: per ognuno scrivi chi è, che corso è e quando scade", True, None), ("quali corsi sono scaduti e quando scadono gli altri?", True, None),
                              ("butta i preventivi scaduti e dimmi quando scade la polizza", True, None), ("le polizze che entro marzo scadono", False, G(31, 3, 2027)), ("entro il 31 marzo 2027 scadono tre polizze: dimmi quali", False, G(31, 3, 2027)), ("le polizze scadute o entro marzo", True, G(31, 3, 2027)),
                              ("le polizze che scadono tutte entro marzo", False, G(31, 3, 2027)), ("le polizze con scadenza prevista entro la fine dell'anno", False, G(31, 12, 2026)), ("le polizze in scadenza (entro marzo)", False, G(31, 3, 2027)), ("which invoices are due by March 31, 2027?", False, G(31, 3, 2027)),
                              ("die bis März ablaufen", False, G(31, 3, 2027)), ("quelle che scadono entro il mese prossimo", False, G(31, 1, 2027)), ("quelle che scadono entro il prossimo mese", False, G(31, 1, 2027)), ("che scadono entro la fine del mese prossimo", False, G(31, 1, 2027)),
                              ("scadute o in scadenza entro il mese prossimo", True, G(31, 1, 2027)), ("che scadono entro l'anno prossimo", False, G(31, 12, 2027)), ("che scadono entro il prossimo anno", False, G(31, 12, 2027)), ("che scadono entro la fine dell'anno prossimo", False, G(31, 12, 2027)),
                              ("that expire within the next month", False, G(26, 1, 2027)), ("that expire by next year", False, G(31, 12, 2027)), ("che scadono entro questo mese", False, G(31, 12, 2026)), ("che scadono entro questo mese o il prossimo", False, G(31, 1, 2027)),
                              ("che scadono entro fine mese, la prossima volta vediamo", False, G(31, 12, 2026)), ("che scadono entro l'anno", False, G(31, 12, 2026)), ("che scadono entro il prossimo marzo", False, G(31, 3, 2027)), ("che scadono entro i prossimi due mesi", False, G(26, 2, 2027)),
                              ("che scadono entro il mese che viene", False, G(31, 1, 2027)), ("che scadono entro l'anno che viene", False, G(31, 12, 2027)), ("che scadono entro quest'anno o il prossimo", False, G(31, 12, 2027)), ("che scadono entro quest'anno", False, G(31, 12, 2026)),
                              ("che scadono entro questo mese e la prossima settimana vediamo", False, G(31, 12, 2026)), ("che scadono entro 15 giorni", False, G(10, 1, 2027)), ("che scadono entro due mesi", False, G(26, 2, 2027)), ("that expire within this year", False, G(31, 12, 2026)),
                              ("i corsi che scadono entro marzo e quelli già scaduti", True, G(31, 3, 2027)), ("dimmi quando scade la polizza e butta i preventivi scaduti", True, None), ("guarda quando scadono e dimmi quali sono già scaduti", True, None),
                              ("il corso di Rossi scade a marzo, ma tu scrivimi solo quelli già scaduti", True, None), ("la polizza scade a marzo: intanto butta i preventivi scaduti", True, None)):
    v = Q.limite(frase, OGGI)
    ver(bool(v) and v["scaduti"] == scaduti and v["entro"] == entro and not v["validi"], f"limite: «{frase}»", v)
for oggi, mese, anno in ((G(15, 6, 2026), G(31, 7, 2026), G(31, 12, 2027)), (G(31, 1, 2027), G(28, 2, 2027), G(31, 12, 2028)), (G(30, 11, 2026), G(31, 12, 2026), G(31, 12, 2027))):
    detti = [(Q.limite(f"che scadono entro {quando}", oggi) or {}).get("entro") for quando in ("il mese prossimo", "l'anno prossimo")]
    ver(detti == [mese, anno], f"il mese e l'anno prossimi, detti il {oggi:%d/%m/%Y}", detti)
for frase in ("i corsi già scaduti e quelli che scadono entro il 31/03", "i corsi scaduti o che scadono entro 100 gg", "i corsi già scaduti e quelli che scadono prima di aprile", "i corsi già scaduti e quelli che scadono nei prossimi tre mesi",
              "the courses that have expired or expire before the end of March", "i corsi già scaduti e quelli in scadenza a breve", "dimmi quali sono scaduti e quali scadono a gennaio", "i corsi scaduti entro la fine di gennaio", "le fatture scadute entro il 30 giugno mettile in Vecchie",
              "scaduti o che scadono entro la prossima settimana", "that expire before next month", "quali corsi scadono entro il 15?", "che scadono entro il mese dopo la consegna", "che scadono entro sette giorni", "che scadono entro i prossimi sette giorni",
              "che scadono entro otto settimane", "che scadono entro nove mesi", "che scadono entro la fine del prossimo mese", "that expire by the end of next month", "i corsi che scadono prima di aprile e quelli già scaduti", "i corsi che scadono nei prossimi tre mesi e quelli già scaduti",
              "i corsi in scadenza a breve e quelli già scaduti", "i corsi che scadono a gennaio o che sono già scaduti", "i corsi che stanno per scadere e quelli scaduti", "i corsi che scadono quest'anno, oltre a quelli già scaduti"):
    ver(Q.limite(frase, OGGI) is None, f"un limite che non si sa leggere: non sono «solo gli scaduti», si tace: «{frase}»", Q.limite(frase, OGGI))
ver(Q.limite("con quelli ancora validi fammi un foglio, e segna quelli che scadono entro 15 gg", OGGI) == {"scaduti": False, "entro": None, "validi": True}
    and Q.limite("un foglio con tutti, anche quelli scaduti o in scadenza", OGGI) == {"scaduti": True, "entro": None, "validi": True}, "con «validi» o «tutti» il dubbio non toglie niente: restano com'erano")
# «Scadenza», e la data nella riga sotto: e' quella sotto alla sua colonna. E «Consegna entro il…» non e' la scadenza del preventivo (27/12/2026)
for testo, quando in (("IDRO NORD SRL\nFattura n. 12\nData fattura   Scadenza\n20/12/2026   20/01/2027\nTotale fattura: 366,00 euro", G(20, 1, 2027)), ("N. fattura   Data   Scadenza   Importo\n12   20/12/2026   20/01/2027   366,00", G(20, 1, 2027)),
                      ("Scadenza   Importo\n20/01/2027   366,00", G(20, 1, 2027)), ("Data fattura\tScadenza\n20/12/2026\t20/01/2027", G(20, 1, 2027)), ("| Data fattura | Scadenza |\n| 20/12/2026 | 20/01/2027 |", G(20, 1, 2027)),
                      ("Data fattura: 20/12/2026   Scadenza:\n20/01/2027", G(20, 1, 2027)), ("Scadenza della polizza:\n31/12/2026", G(31, 12, 2026)), ("Il presente attestato è valido fino\nal 14 giugno 2027", G(14, 6, 2027)), ("Scadenza\n12/02/2027\nRilasciato il\n12/02/2024", G(12, 2, 2027)),
                      ("Data fattura Scadenza\n20/12/2026 20/01/2027", None), ("Scadenza: 30 gg data fattura\nData fattura: 20/12/2026", None), ("Scadenza: 30 gg. Data fattura:\n20/12/2026", None), ("Offerta valida fino al termine dei lavori\nData: 03/11/2026", None),
                      ("Data fattura\nScadenza\n20/12/2026\n20/01/2027", None), ("Scadenza\ndal 01/01/2026 al 31/12/2026", None), ("INFISSI VERDALBA\nPreventivo n. 118\nOfferta valida 60 giorni\nConsegna entro il 20/12/2026", None),
                      ("Il montaggio sarà eseguito entro il 31 marzo 2027", None), ("Tempi di consegna: entro il 20/12/2026", None), ("Consegna prevista entro il 20/12/2026\nOfferta valida fino al 31/01/2027", G(31, 1, 2027)),
                      ("Consegna entro il 20/12/2026, offerta valida fino al 31/01/2027", G(31, 1, 2027)), ("Offerta valida fino al 31/01/2027, consegna entro il 20/12/2026", G(31, 1, 2027)), ("Documenti da consegnare entro il 31/01/2027", G(31, 1, 2027)),
                      ("Corso lavori in quota: rinnovo entro il 06/11/2026", G(6, 11, 2026)), ("Installazione compresa. Pagamento entro il 15/01/2027", G(15, 1, 2027)), ("Pagamento entro il 15/01/2027 dalla consegna", G(15, 1, 2027)),
                      ("Scadenza polizza\n31/12/2026", G(31, 12, 2026)), ("Scade il\n31/12/2026", G(31, 12, 2026)), ("Scadenza polizza   Premio\n31/12/2026   300,00", G(31, 12, 2026)), ("Data fattura   Scadenza pagamento\n20/12/2026   20/01/2027", G(20, 1, 2027)),
                      ("Scadenza (gg/mm/aaaa)\n20/01/2027", G(20, 1, 2027)), ("Il contratto scade improrogabilmente\nil 31 dicembre 2026", G(31, 12, 2026)), ("Expiry date\n31/12/2026", G(31, 12, 2026)), ("Scadenza a trenta giorni\n20/12/2026", None),
                      ("Scadenza data fattura\n20/12/2026", None), ("Scadenza non prevista\n20/12/2026", None), ("Scadenza pagamento\nvedi la fattura del 20/12/2026", None), ("Scadenza polizza\n31/12/2026\n01/01/2026", None)):
    ver(Q.di(testo, OGGI) == quando, f"scadenza scritta: {testo[:60]!r}", Q.di(testo, OGGI))
FATTURE = {f"Documenti/Fatture/{n}": f"{ditta}\nFattura n. {k}\nData fattura   Scadenza\n{fatta}   {scade}\nTotale fattura: {t} euro" for n, ditta, k, fatta, scade, t in (
    ("a.pdf", "IDRO NORD SRL", 12, "20/12/2026", "20/01/2027", "366,00"), ("b.pdf", "CARTOLERIA BLU", 7, "09/10/2026", "09/11/2026", "48,80"), ("c.pdf", "ELETTRA IMPIANTI", 101, "15/12/2026", "15/01/2027", "1.220,00"))}
nota = Q.segna({}, "Nella cartella Fatture ci sono le fatture dei fornitori del condominio. Dimmi quali sono già scadute e spostale nella cartella Da pagare subito", list(FATTURE.items()), OGGI)
ver("Gia' scaduti: «b.pdf» 09/11/2026. Ancora validi: «c.pdf» 15/01/2027, «a.pdf» 20/01/2027." in nota, "le fatture con la tabellina in cima: di scaduta ce n'e' una, le altre due scadono a gennaio", nota)
POLIZZE = {f"Documenti/Polizze/{n}": f"AGENZIA VERDOLINI\nPolizza: {che}\nIntestatario: {chi}\nScadenza: {scade}" for n, che, chi, scade in (("a.pdf", "incendio", "Rosa Valli", "15/01/2027"), ("b.pdf", "infortuni", "Bruno Testa", "29/12/2026"), ("c.pdf", "vita", "Ada Riva", "31/03/2027"))}
nota = Q.segna({}, "Nella cartella Polizze ci sono le polizze di casa. Dimmi quali scadono entro il mese prossimo", list(POLIZZE.items()), OGGI)
ver("Scadono entro il 31/01/2027: «b.pdf» 29/12/2026, «a.pdf» 15/01/2027. Scadono dopo: «c.pdf» 31/03/2027." in nota, "«entro il mese prossimo»: la polizza del 15 gennaio e' fra quelle che scadono, non fra quelle «dopo»", nota)

DOCUMENTI = {"attestato.pdf": ("Galli Denis", "antincendio", "14 giugno 2027"), "scan0021.pdf": ("Bruni Marco", "primo soccorso", "12 febbraio 2027"), "doc-4471.pdf": ("Bruni Michela", "primo soccorso", "18 marzo 2027"), "corso.pdf": ("Galli Denis", "lavori in quota", "6 novembre 2026")}
LETTI = [(f"Documenti/Attestati/{n}", f"Partecipante: {p}\nCorso: {k}\nValido fino al {s}") for n, (p, k, s) in DOCUMENTI.items()]
CHIESTO = ("Nei Documenti c'è la cartella Attestati, coi corsi dei miei operai. Fammi sempre lì un foglio Excel con persona, corso e scadenza, in ordine di scadenza dalla più vecchia alla più lontana, e una cartella per ogni persona, e una lettera in Word al "
           "centro dove chiedo di rifare i corsi già scaduti e quelli che scadono entro il 31 marzo 2027.")
s = {}
nota = Q.segna(s, CHIESTO, LETTI, OGGI)
ver("Gia' scaduti: «corso.pdf» 06/11/2026." in nota and "entro il 31/03/2027: «scan0021.pdf» 12/02/2027, «doc-4471.pdf» 18/03/2027." in nota and "«attestato.pdf» 14/06/2027" in nota.split("Scadono dopo")[1], "letti i documenti, chi scade e chi no", nota)
ver(Q.segna({}, "leggimi gli attestati", LETTI, OGGI) == "" and Q.segna({}, CHIESTO, LETTI[:1], OGGI) == "" and Q.segna({}, CHIESTO, [("a", "ciao"), ("b", "ciao")], OGGI) == "", "se non l'ha chiesto, o non ci sono, niente")
LETTERA = lambda *date: {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "Oggetto", "testo": "Vi chiedo di rifare:\n" + "\n".join(f"- corso con scadenza {d}" for d in date)}]}  # noqa: E731
no = Q.nella_lettera(s, CHIESTO, LETTERA("14 giugno 2027", "12 febbraio 2027"), OGGI)
ver(no.startswith("NON CREATO ANCORA") and "«corso.pdf», 06/11/2026" in no and "«doc-4471.pdf», 18/03/2027" in no and "Non ci va quello di «attestato.pdf», 14/06/2027" in no, "nella lettera ne manca, e uno e' di troppo", no)
ver(Q.nella_lettera(s, CHIESTO, LETTERA("14 giugno 2027"), OGGI) == "" and [n for n, _c in s["righe_senza_posto"]["Lettera"]] == ["corso.pdf", "scan0021.pdf", "doc-4471.pdf"] and [n for n, _c in s["righe_di_troppo"]["Lettera"]] == ["attestato.pdf"],
    "una volta sola: se la rimanda sbagliata nasce, ma in fondo si dice chi manca e chi e' di troppo", (s.get("righe_senza_posto"), s.get("righe_di_troppo")))
ver(Q.nella_lettera(s, CHIESTO, LETTERA("6 novembre 2026", "12/02/2027", "18 marzo 2027"), OGGI) == "" and not s["righe_senza_posto"] and not s["righe_di_troppo"], "rifatta giusta: non c'e' piu' niente da dire")
for che, a in (("giusta", LETTERA("6 novembre 2026", "12/02/2027", "18 marzo 2027")), ("senza date", LETTERA()), ("con altre date", LETTERA("3 gennaio 2030")), ("e' il foglio con tutti", {**LETTERA("14 giugno 2027"), "formato": "excel"})):
    ver(Q.nella_lettera({"scadenze_lette": dict(s["scadenze_lette"])}, CHIESTO, a, OGGI) == "", f"lettera {che}: va bene")

# ------------------------------------------------------------ lo stesso foglio rifatto
st = {}
A = lambda *righe: {"formato": "excel", "titolo": "Attestati", "fogli": [{"nome": "x", "righe": [TESTA, *righe]}]}  # noqa: E731
ver(not copie_inutili.rifatto(st, "x Attestati", A(*CORPO[:3])) and copie_inutili.rifatto(st, "x Attestati", A(*CORPO)), "con una riga in piu': e' quello di prima, corretto")
ver(not copie_inutili.rifatto(st, "x Attestati", A(["Anna", "a", "1/1/2030"], ["Bice", "b", "2/2/2030"])), "tutto un altro contenuto: e' un altro foglio")

st = {}
# rifatto con le ore del corso dentro: di righe uguali non ce n'e' piu' nessuna, ed e' sempre quello (26/12/2026)
CORSI = [["Denis Galli", "lavori in quota", "06/11/2026"], ["Marco Bruni", "primo soccorso", "12/02/2027"], ["Teresa Orsini", "uso del carrello", "20/05/2028"]]
s2 = {}
ver(not copie_inutili.rifatto(s2, "x Scadenze", A(*CORSI)) and copie_inutili.rifatto(s2, "x Scadenze", A(*[[p, c.capitalize() + " (8 ore)", d] for p, c, d in CORSI])), "le stesse righe scritte un po' diverse: e' quello di prima")
# «Lettera richiesta rifacimento corsi», e un attimo dopo «Richiesta rifacimento corsi scaduti»: di lettere ne aveva chiesta una
LA_LETTERA = lambda titolo, testo: {"titolo": titolo, "sezioni": [{"titolo": "", "testo": testo}]}  # noqa: E731
LA_PRIMA = "Spett.le Centro Verdolini,\nchiedo di rifare questi corsi:\nDenis Galli, lavori in quota, scaduto il 06/11/2026\nMarco Bruni, primo soccorso, scade il 12/02/2027\nNadia Ferri, Falegnameria Ferri"
LA_SECONDA = "Spett.le Centro Verdolini,\ncon la presente chiedo di poter rifare i corsi qui sotto.\n1. Denis Galli: lavori in quota (06/11/2026)\n2. Marco Bruni: primo soccorso (12/02/2027)\n3. Teresa Orsini: antincendio (18/03/2027)\nNadia Ferri\nFalegnameria Ferri"
s3 = {}
copie_inutili.rifatto(s3, "w Lettera richiesta rifacimento corsi", LA_LETTERA("Lettera richiesta rifacimento corsi", LA_PRIMA))
nuova = LA_LETTERA("Richiesta rifacimento corsi scaduti", LA_SECONDA)
ver(copie_inutili.quale(s3, "w", dict(nuova), True) == "w Lettera richiesta rifacimento corsi", "la stessa lettera, col titolo cambiato", copie_inutili.quale(s3, "w", dict(nuova), True))
ver(copie_inutili.quale(s3, "w", dict(nuova), False).endswith(nuova["titolo"]) and copie_inutili.quale(s3, "x", dict(nuova), True).endswith(nuova["titolo"]), "ne voleva due, o e' un foglio: restano tutti e due")
ver(copie_inutili.quale(s3, "w", LA_LETTERA("Volantino della festa", LA_SECONDA), True) == "w Volantino della festa" and copie_inutili.quale(s3, "w", LA_LETTERA("Richiesta rifacimento corsi", "Cari soci, la gita di domenica parte alle otto dal piazzale della stazione"), True) == "w Richiesta rifacimento corsi", "un altro titolo, o tutt'altro testo: e' un altro documento")
ver(not copie_inutili.rifatto(st, "x Attestati", A(*CORPO[:3]), False) and not copie_inutili.rifatto(st, "x Attestati", A(*CORPO), False), "se ne voleva due, il secondo non porta via il primo")
from app import nella_cartella as N  # noqa: E402
UNO, DUE = True, False
for frase, est, voluto in ((CHIESTO, ".xlsx", UNO), (CHIESTO, ".docx", UNO), ("Fammi un foglio Excel con le spese", ".xlsx", UNO), ("Preparami una tabella Excel con i soci e una lettera in Word per il comune", ".xlsx", UNO),
                           ("Preparami una tabella Excel con i soci e una lettera in Word per il comune", ".docx", UNO), ("Dentro Attestati fammi una cartella per ogni persona. Poi fammi un foglio Excel con i corsi e una lettera in Word", ".xlsx", UNO),
                           ("Fammi due fogli Excel della spesa, uno per tre e uno per quattro", ".xlsx", DUE), ("Fammi un foglio Excel per ogni cliente", ".xlsx", DUE), ("Per ogni cliente fammi un foglio Excel", ".xlsx", DUE), ("Per ogni cliente, dentro Clienti, fammi un foglio Excel e una lettera", ".docx", DUE), ("Fammi un foglio Excel per gennaio, uno per febbraio e una lettera in Word", ".xlsx", DUE),
                           ("Fammi una lettera per Mario e una per Anna", ".docx", DUE), ("Fammi un foglio Excel per gennaio e uno per febbraio", ".xlsx", DUE), ("Fammi un preventivo in Excel con lo sconto e un altro senza", ".xlsx", DUE),
                           ("Fammi i fogli Excel dei turni e una lettera", ".xlsx", DUE), ("Fammi un foglio Excel in due copie e una lettera", ".xlsx", DUE), ("Fammi un foglio Excel dei turni e una tabella delle ferie", ".xlsx", DUE),
                           ("Scrivi le lettere ai soci e fammi un foglio", ".docx", DUE), ("Fammi un pdf per Mario e uno per Anna", ".pdf", DUE), ("Make a spreadsheet with the costs and another one with the sales", ".xlsx", DUE)):
    ver(N.uno_di_questi(frase, est) is voluto, f"{'uno solo' if voluto else 'più di uno'} ({est}): «{frase[:80]}»")

# ------------------------------------------------------------ tutta la richiesta
c.pulita()
(c.DOC / "Attestati").mkdir(parents=True)
for (dove, testo) in LETTI:
    (c.DOC / "Attestati" / dove.split("/")[-1].replace(".pdf", ".txt")).write_text(testo, encoding="utf-8")
righe = [[p, k, s_] for p, k, s_ in DOCUMENTI.values()]
foglio = lambda n: ("crea_file", {"formato": "excel", "titolo": "Attestati operai", "fogli": [{"nome": "Attestati", "righe": [TESTA, *righe[:n]]}]})  # noqa: E731
r, volte = c.jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/Attestati", "file": "attestato.txt, scan0021.txt, doc-4471.txt, corso.txt"})], [foglio(3)],
                  [("crea_file", {**LETTERA("14 giugno 2027", "12 febbraio 2027"), "titolo": "Lettera corsi"})], [("crea_file", {**LETTERA("6 novembre 2026", "12 febbraio 2027", "18 marzo 2027"), "titolo": "Lettera corsi"})], [foglio(4)], "Fatto: il foglio e la lettera sono in Documenti/Attestati.")
esiti = [m["content"] for m in volte[-1] if m["role"] == "tool"]
ver(any("SCADENZE, contate dal computer" in x for x in esiti), "chi scade entro quel giorno lo dice il computer", [x[-500:] for x in esiti[:2]])
ver(any(x.startswith("NON CREATO ANCORA") for x in esiti), "la lettera sbagliata non nasce", [x[:200] for x in esiti])
fogli = sorted(p.name for p in c.BASE.rglob("*.xlsx"))
ver(len(fogli) == 1 and "(2)" not in fogli[0], "il foglio rifatto prende il posto del primo", fogli)
if fogli:
    import openpyxl
    v = [[x for x in riga] for riga in openpyxl.load_workbook(next(c.BASE.rglob("*.xlsx"))).active.iter_rows(values_only=True)]
    corsi = [x[1] for x in v if x and x[1] in {k for _p, k, _s in DOCUMENTI.values()}]
    ver(corsi == ["lavori in quota", "primo soccorso", "primo soccorso", "antincendio"], "ed e' in ordine di scadenza", v)
ver(r["reply"].count("/media/") == 2, "sotto alla risposta ci sono due pulsanti: un foglio e una lettera", r["reply"])

for storto in ("in ordine di " * 400, "scade entro il " * 400, "dal più " * 700, "valido fino al 3 " * 300, "x" * 6000, "scadono entro la fine " * 250):
    t = time.process_time()
    O.voluti(storto), Q.limite(storto, OGGI), Q.di(storto, OGGI)
    ver(time.process_time() - t < 1.0, f"testi storti: {storto[:20]!r}", time.process_time() - t)
c.fine()
