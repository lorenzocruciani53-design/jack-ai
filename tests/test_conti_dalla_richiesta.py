"""«Me ne ridà 150 al mese, ad agosto niente, l'ultima volta quello che resta: fammi il foglio» (1/1/2027): dodici rate invece di tredici. Le righe le calcola un programma, e nel file ci vanno le sue."""
import datetime
import time

import casa_finta
from casa_finta import SC, fine, jack, pulita, ver
from app import conti_dalla_richiesta as C, programmino

D = datetime.date
PRESTITO = ("Ho prestato 1.900 euro a mio cugino per la macchina e me li ridà un po' per volta: 150 euro al mese, il 5 di ogni mese, si comincia il 5 febbraio 2027. Ad agosto però non mi dà niente, e l'ultima volta mi dà quello che resta. "
            "Mi fai un foglio Excel sul desktop con tutte le rate, una per riga, con la data, quanto mi dà e quanto gli resta ancora da darmi? E dimmi quando ha finito.")
PROG = """resta = 1900
anno, mese = 2027, 2
righe = []
while resta > 0:
    if mese != 8:
        rata = min(150, resta)
        resta -= rata
        righe.append({"Data": data(anno, mese, 5), "Rata": rata, "Resta": resta})
    mese += 1
    if mese > 12:
        mese, anno = 1, anno + 1
totali = {"rate": len(righe), "finisce": str(righe[-1]["Data"])}
note = ["ad agosto nessuna rata", "l'ultima e' quello che resta"]"""

# quando serve
for si in (PRESTITO, "fammi una tabella excel del mutuo: 80.000 euro al 3% in 10 anni, rata mensile, con interessi e capitale di ogni mese", "Metto via 50 euro al mese da gennaio, e a dicembre 200: mi fai un foglio con quanto ho ogni mese fino alla fine del 2028?",
           "Preparami un programma di corsa in excel: parto da 2 km e aumento di 500 metri ogni settimana fino a 10", "fammi il calendario delle pulizie delle scale del 2027: una settimana per uno, a turno Rossi, Bianchi e Verdi, si comincia il 4 gennaio",
           "I turni del sabato a rotazione tra Ugo, Ines e Fulvio da gennaio a giugno, in un foglio excel, per favore fammelo", "make me a spreadsheet: I borrowed 3000 and repay 250 each month, starting March 1, 2027",
           "Voglio finire un libro di 412 pagine leggendo 15 pagine al giorno e 30 il sabato. Comincio il 13 gennaio. Fammi un foglio con giorno, da pagina a pagina.", "Preparami in un foglio excel il programma di corsa: 3 km per volta, poi aumento di mezzo chilometro ogni settimana finché arrivo a 8 km",
           "Devo restituire 2.400 euro in rate mensili da 200, con un foglio che posso stampare. Me lo fai? Prima rata il 10 marzo"):
    ver(C.serve({}, si), f"serve: {si[:70]}")
for no in ("Aggiungi una rata da 150 euro al file prestito.xlsx ogni mese", "Quanto pago al mese per un prestito di 5000 euro?", "ricordami ogni mese di pagare la rata da 150 euro e mettilo nel calendario", "Fammi un elenco delle spese di gennaio: 12 euro pane, 30 euro benzina",
           "sposta le foto in una cartella per mese", "nel foglio spese.xlsx mettimi il totale di ogni mese", "scrivimi una lettera per chiedere la restituzione di 300 euro prestati a mio cugino", "fammi un excel con i compleanni", "Fammi una tabella con 5 colonne e 10 righe", "", None, 12,
           "Crea un foglio Excel per segnare le spese mensili di casa", "Fammi un pdf con la ricetta della torta per 8 persone", "Fammi un foglio con la dieta: 2000 calorie al giorno divise in 5 pasti", "scrivi una tabella con le medicine: una compressa al giorno di cardioaspirina e 2 di magnesio"):
    ver(not C.serve({}, no), f"non serve: {str(no)[:70]}")
ver(not C.serve({"conti_dalla_richiesta": None}, PRESTITO), "una volta sola")

# il programma, e i controlli
fatti = C.fai(PROG)
ver(len(fatti["righe"]) == 13 and fatti["righe"][-1] == {"Data": D(2028, 3, 5), "Rata": 100, "Resta": 0} and D(2027, 8, 5) not in [r["Data"] for r in fatti["righe"]], "tredici rate, l'ultima di 100, agosto saltato", fatti["righe"][-1])
for male, parola in ((PROG.replace("min(150, resta)", "150"), "sotto zero"), (PROG.replace("resta > 0", "len(righe) < 15"), "gia' zero"), ("righe = [{'Data': data(2027, 2, 5), 'Rata': 1}]", "le righe sono 1"), ("righe = [{'a': 1, 'b': 2}, {'a': 1}]", "stesse colonne"),
                     ("righe = [{'Data': data(2027, 2, 5), 'Rata': 1}, {'Data': data(2027, 1, 5), 'Rata': 1}]", "tornano indietro")):
    try:
        C.fai(male)
        ver(False, f"si ferma: {parola}")
    except programmino.Fermo as e:
        ver(parola in str(e), f"si ferma: {parola}", str(e))
ver(C.codice("NIENTE") == "" and C.codice("totali = {'a': 1}") == "", "niente righe, niente conto")
mutuo = C.fai("c = 80000\nr = []\nq = 772.49\nfor m in range(120):\n    i = c * 0.03 / 12\n    k = min(q - i, c)\n    if m == 119:\n        k = c\n    c -= k\n    r.append({'Mese': m + 1, 'Interessi': i, 'Capitale': k, 'Resta': c})\nrighe = r\ntotali = {}\nnote = []")
ver(mutuo["righe"][0] == {"Mese": 1, "Interessi": 200, "Capitale": 572.49, "Resta": 79427.51} and mutuo["righe"][-1]["Resta"] == 0, "i centesimi, non nove cifre dopo la virgola", mutuo["righe"][0])
n = C.nota(fatti)
ver("05/03/2028 | 100 | 0" in n and '"righe": "PRONTE"' in n and "ad agosto nessuna rata" in n, "la nota", n[:200])

# al posto di PRONTE le righe vere
TAB = [["Data", "Rata", "Resta"], ["05/02/2027", 150, 1750]]
for a in ({"fogli": [{"nome": "Rate", "righe": "PRONTE"}]}, {"fogli": '[{"nome": "Rate", "righe": "PRONTE"}]'}, {"fogli": [{"nome": "Rate", "righe": ["PRONTE"]}]}, {"righe": "PRONTE"}, {"righe": "«PRONTE»"}, {"tabella": "PRONTE"}, {"tabella": [["PRONTE"]]}, {"fogli": "PRONTE"}, {"sezioni": [{"titolo": "Rate", "tabella": "PRONTE"}]}):
    m = C.metti({"conti_dalla_richiesta": fatti}, a)
    righe = m.get("righe") or m.get("tabella") or (m["fogli"][0]["righe"] if "fogli" in m else m["sezioni"][0]["tabella"])
    ver(righe[:2] == TAB and len(righe) == 14, f"messe: {a}", righe)
ver(C.metti({}, {"righe": "PRONTE"}) == {"righe": "PRONTE"} and C.metti({"conti_dalla_richiesta": fatti}, {"righe": [["a"], [1]], "testo": "Le torte sono PRONTE"}) == {"righe": [["a"], [1]], "testo": "Le torte sono PRONTE"}, "le righe scritte dall'AI restano le sue")

# un foglio diverso si ferma una volta sola
SUE = C._tabella(fatti)
st = lambda: {"conti_dalla_richiesta": fatti}  # noqa: E731
ver(C.fermo(st(), {"righe": SUE}) == "" and C.fermo(st(), {"fogli": [{"nome": "a", "righe": SUE}]}) == "", "le sue passano")
ver(C.fermo(st(), {"righe": [[*r, "note"] for r in SUE]}) == "" and C.fermo(st(), {"righe": [[r[0], r[1]] for r in SUE]}) == "", "con una colonna in piu', o una in meno")
ver(C.fermo(st(), {"righe": [[r[0], f"{r[1]},00 €" if isinstance(r[1], int) else r[1], r[2]] for r in SUE]}) == "", "«150,00 €»")
s = st()
sbagliata = [*SUE[:-2], ["05/02/2028", 250, 0]]
ver("05/03/2028 manca" in C.fermo(s, {"righe": sbagliata}) and C.fermo(s, {"righe": sbagliata}) == "", "una rata in meno: si ferma una volta", C.fermo(st(), {"righe": sbagliata}))
ver("il programma ha 100, 0" in C.fermo(st(), {"righe": [*SUE[:-1], ["05/03/2028", 150, 0]]}), "l'ultima sbagliata")
ver("non c'e' nel conto" in C.fermo(st(), {"righe": [*SUE, ["05/04/2028", 150, 0]]}), "una rata di troppo")
ver(C.fermo(st(), {"righe": [["Spesa", "Euro"], ["Pane", 3]]}) == "" and C.fermo({}, {"righe": sbagliata}) == "" and C.fermo(st(), {"righe": "x"}) == "", "un'altra tabella non c'entra")


def una(programma, *mosse, testo=PRESTITO):
    pulita()
    viste = []
    casa_finta.RIGA[0] = lambda messaggi, *a, **k: (viste.append(messaggi), programma if "programmin" in str(messaggi[0].get("content")) else "")[1]
    r, volte = jack(testo, *mosse, *["Fatto: il foglio è sul desktop, finisce il 5 marzo 2028."] * 4)
    casa_finta.RIGA[0] = None
    return r, volte, viste


def celle():
    import openpyxl
    f = next(SC.glob("*.xlsx"), None)
    return [[c for c in r] for r in openpyxl.load_workbook(f).active.iter_rows(values_only=True)] if f else []


CREA = lambda righe: [("crea_file", {"formato": "excel", "titolo": "Rate prestito", "fogli": [{"nome": "Rate", "righe": righe}]})]  # noqa: E731
r, volte, viste = una(PROG, CREA("PRONTE"))
ver(any("RIGHE GIA' CALCOLATE" in str(m.get("content")) for m in volte[0]), "le righe ci sono gia' alla prima domanda")
righe = [x for x in celle() if x and isinstance(x[0], (datetime.datetime, str)) and "20" in str(x[0])]
ver(len(righe) == 13 and righe[-1][1:3] == [100, 0], "nel foglio tredici rate, l'ultima di 100", righe[-2:])
ver("controlla prima di usar" not in r["reply"].lower() and "5 marzo 2028" in r["reply"], "nessun avviso sui numeri giusti", r["reply"][:300])
VERA = "Il prestito di 1.900 euro si chiude il **5 marzo 2028** con l'ultima rata di 100 euro. Agosto 2027 è saltato, come avevi detto."
r, volte, _v = una(PROG, CREA("PRONTE"), VERA, "Non ho trovato né l'importo dell'ultima rata né la data di fine.")
ver(VERA in r["reply"] and "non l'ho trovato" not in r["reply"] and len(volte) == 2, "la risposta giusta di un'AI vera arriva com'e', senza spinte e senza avvisi (1/1/2027)", (len(volte), r["reply"][:400]))
r, volte, _v = una(PROG, CREA(sbagliata), CREA("PRONTE"))
righe = [x for x in celle() if x and "20" in str(x[0])]
ver(len(righe) == 13 and len(list(SC.glob("*.xlsx"))) == 1, "l'AI ne scrive dodici: si ferma, e poi mette quelle giuste", len(righe))
r, volte, _v = una("NIENTE", CREA(sbagliata))
ver(len([x for x in celle() if x and "20" in str(x[0])]) == 12, "senza programma decide l'AI, come prima")
r, volte, viste = una(PROG, CREA([["Spesa"], ["Pane"]]), testo="Fammi un foglio Excel sul desktop con la lista della spesa: pane, latte, uova.")
ver(not any("programmin" in str(v[0].get("content")) for v in viste), "per la lista della spesa nessun programma")
# la data dell'ultima riga la dice il programma
RATE = {"righe": [{"Data": datetime.date(2027 + (m + 1) // 12, (m + 1) % 12 + 1, 5), "Rata": 150} for m in range(13)]}   # dal 5 febbraio 2027 al 5 febbraio 2028
S1 = lambda **k: {"conti_dalla_richiesta": RATE, "righe_pronte_usate": True, "chiesto": "150 euro al mese, si comincia il 5 febbraio 2027", **k}  # noqa: E731
for era, dopo in (("13 pagamenti, ultimo il 5 agosto 2028.", "13 pagamenti, ultimo il 5 febbraio 2028."), ("Ha finito di pagare il 05/08/2028, di sabato", "Ha finito di pagare il 05/02/2028, di sabato"), ("Finisce ad agosto 2028.", "Finisce a febbraio 2028."),
                  ("L'ultima rata è quella di aprile 2028.", "L'ultima rata è quella di febbraio 2028."), ("The last one is 5 agosto 2028", "The last one is 5 febbraio 2028")):
    ver(C.la_fine(S1(), era) == dopo, f"la fine: {era}", C.la_fine(S1(), era))
for resta in ("Con 100 euro al mese invece l'ultima rata sarebbe il 5 agosto 2028.", "Se saltasse un mese, l'ultima rata slitterebbe al 5 marzo 2029.", "Con 200 euro al mese l'ultima rata è il 5 novembre 2026.", "Se aumenti la rata, l'ultima è il 5 agosto 2026.", "L'ultima rata è il 5 febbraio 2028.", "Finisce a febbraio 2028.", "L'ultima volta che ti ha pagato prima dell'estate è il 5 luglio 2027.", "Ho finito il foglio. Il 5 agosto 2029 ne riparliamo.", "Il 5 agosto 2028 è il suo compleanno.", "Ultima cosa: ricordati il 5 agosto.", "", "Fatto."):
    ver(C.la_fine(S1(), resta) == resta, f"non si tocca: {resta}", C.la_fine(S1(), resta))
ver(C.la_fine(S1(righe_pronte_usate=False), "ultimo il 5 agosto 2028") == "ultimo il 5 agosto 2028" and C.la_fine({}, "ultimo il 5 agosto 2028") == "ultimo il 5 agosto 2028", "se le righe le ha scritte l'AI, la data e' la sua")
ver("si finisce il 5 febbraio 2028" in C.nota({**RATE, "totali": {}, "note": []}), "all'AI si dice quando finisce")
r, volte, _v = una(PROG, CREA("PRONTE"), "Il foglio è sul desktop: tredici pagamenti, l'ultimo il 5 agosto 2028.")
ver("5 marzo 2028" in r["reply"] and "agosto 2028" not in r["reply"], "per intero: nella risposta la data giusta", r["reply"][:300])
for lungo in ("150 euro al mese " * 230, "rate " * 800, "excel fammi " + "aumenta " * 480, "a" * 4000, "1 " * 2000):
    t0 = time.perf_counter()
    C.serve({}, lungo), C.la_fine(S1(), lungo + " ultimo " * 400)
    ver(time.perf_counter() - t0 < 0.3, f"veloce: {lungo[:20]!r}", round(time.perf_counter() - t0, 2))
fine()
