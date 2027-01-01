"""La tassa al contrario, il totale sopra al titolo, le ferie di un giorno solo, la copia che spostava (1/1/2027). File veri in una casa finta, AI finta che rifa' gli sbagli di quella vera. Nomi inventati."""
import datetime

from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import lasciali_stare as L, tratto_di_giorni as T

D = datetime.date
# ---- 1. la tassa di soggiorno
OSPITI = [("Glicine", "Ugo Ferri", D(2026, 12, 1), D(2026, 12, 3), 2), ("Salvia", "Lea Conti", D(2026, 12, 4), D(2026, 12, 8), 2), ("Timo", "Marco Villa", D(2026, 12, 5), D(2026, 12, 13), 1), ("Glicine", "Anna Serra", D(2026, 12, 9), None, 2), ("Timo", "Ivo Leone", D(2026, 12, 20), D(2026, 12, 22), 3)]
GIUSTA = [6.0, 12.0, 7.5, None, 9.0]
F = "Documenti/ospiti dicembre.xlsx"


def ospiti(titolo=True):
    pulita()
    w = Workbook()
    if titolo:
        w.active.append(["Ospiti di dicembre"])
        w.active.append([])
    w.active.append(["Camera", "Ospite", "Arrivo", "Partenza", "Adulti"])
    for r in OSPITI:
        w.active.append(list(r))
    for riga in w.active.iter_rows(min_col=3, max_col=4):
        for c in riga:
            if isinstance(c.value, D):
                c.number_format = "dd/mm/yyyy"
    w.save(DOC / "ospiti dicembre.xlsx")


def conti():
    """Il foglio coi conti fatti dal programma di Jack: [[valore…]…]."""
    from app import foglio
    libro = foglio._Libro((DOC / "ospiti dicembre.xlsx").read_bytes())
    foglio._Conti(libro).riempi()
    f = libro.fogli[0]
    return {r: {c: f.valore(r, c) for c in f.celle[r]} for r in f.celle}


CHIEDE = "Devo versare al comune la tassa di soggiorno di dicembre: 1,50 euro a notte per ogni adulto, al massimo 5 notti. Nei documenti c'è ospiti dicembre: aggiungi una colonna con la tassa di ognuno e in fondo il totale, e dimmi quanto devo versare."
LEGGE = [("pc_foglio", {"file": F, "che": "guarda"})]
for riga1, titolo in ((4, True), (2, False)):
    g = f"G{riga1}:G{riga1 + 4}".replace("G", "F")
    for formula in (f"=MIN(C{riga1}-D{riga1},5)*E{riga1}*1.5", f"=SE(E{riga1}>0;MIN(C{riga1}-D{riga1};5)*E{riga1}*1.5;0)", "=MIN([@Arrivo]-[@Partenza],5)*[@Adulti]*1.5", f"=MIN(D{riga1}-C{riga1},5)*E{riga1}*1.5"):
        for quale in ("Tassa di soggiorno", "Totale"):
            ospiti(titolo)
            r, v = jack(CHIEDE, LEGGE, [("pc_foglio", {"file": F, "che": "colonna", "colonna": "Tassa di soggiorno", "nome_colonna": "Tassa di soggiorno", "valori": formula})],
                        [("pc_foglio", {"file": F, "che": "scrivi", "quale": quale, "colonna": "Tassa di soggiorno", "valore": f"=SOMMA({g})"})], "Ho aggiunto la colonna e il totale: devi versare 34,50 euro. Di Anna Serra nel foglio manca la partenza, e non è nel totale.")
            x = conti()
            tassa = [x.get(riga1 + i, {}).get(6) for i in range(5)]
            ver([t or None for t in tassa] == GIUSTA and x[riga1 - 1][6] == "Tassa di soggiorno", f"{'col titolo' if titolo else 'senza'}, {formula[:22]}, «{quale}»: la tassa di ognuno, e il titolo resta", (tassa, x.get(riga1 - 1)))
            sotto = x.get(riga1 + 5, {})
            ver(sotto.get(6) == 34.5 and "otale" in " ".join(str(c) for c in sotto.values()), "e il totale sta in una riga sua, in fondo", sotto)

# la riga del totale c'era gia', per un'altra colonna
ospiti()
w = load_workbook(DOC / "ospiti dicembre.xlsx")
for c, x in zip("ABCDEF", ("Totale", None, None, None, "=SUM(E4:E8)", None)):
    w.active[f"{c}9"] = x
w.save(DOC / "ospiti dicembre.xlsx")
jack(CHIEDE, LEGGE, [("pc_foglio", {"file": F, "che": "colonna", "nome_colonna": "Tassa", "valori": "=MIN(C4-D4,5)*E4*1.5"})], [("pc_foglio", {"file": F, "che": "scrivi", "quale": "Tassa", "colonna": "Tassa", "valore": "=SOMMA(F4:F8)"})],
     "Devi versare 34,50 euro. Di Anna Serra nel foglio manca la partenza, e non è nel totale.")
x = conti()
ver(x[3][6] == "Tassa" and x[9].get(6) == 34.5 and x[9][1] == "Totale" and 10 not in x, "il totale va nella riga dei totali che c'era già", (x[3], x[9], x.get(10)))
# un conto sopra al titolo non si scrive mai
ospiti()
r, v = jack("In ospiti dicembre nei documenti metti nella colonna Adulti il doppio di quello che c'è", LEGGE, [("pc_foglio", {"file": F, "che": "scrivi", "quale": "Adulti", "colonna": "Adulti", "valore": "=E4*2"})], "Non ci sono riuscito.")
ver(load_workbook(DOC / "ospiti dicembre.xlsx").active["E3"].value == "Adulti" and "titolo della colonna «Adulti»" in "\n".join(str(m["content"]) for x in v for m in x), "e il titolo resta dov'è")

# dove la differenza va lasciata com'e'
ospiti()
w = load_workbook(DOC / "ospiti dicembre.xlsx")
w.active["D5"] = D(2026, 12, 2)   # una riga al contrario: allora non e' detto
w.save(DOC / "ospiti dicembre.xlsx")
r, v = jack("aggiungi una colonna con le notti in ospiti dicembre nei documenti", LEGGE, [("pc_foglio", {"file": F, "che": "colonna", "nome_colonna": "Notti", "valori": "=C4-D4"})], "Fatto.")
ver(load_workbook(DOC / "ospiti dicembre.xlsx").active["F4"].value.replace(" ", "") in ("=C4-D4",), "se in una riga è al contrario non si tocca", load_workbook(DOC / "ospiti dicembre.xlsx").active["F4"].value)
ospiti()
jack("aggiungi in ospiti dicembre una colonna con i giorni di anticipo", LEGGE, [("pc_foglio", {"file": F, "che": "colonna", "nome_colonna": "Giorni di anticipo", "valori": "=C4-D4"})], "Fatto.")
ver("C4-D4" in str(load_workbook(DOC / "ospiti dicembre.xlsx").active["F4"].value), "«anticipo» può venire meno di zero", load_workbook(DOC / "ospiti dicembre.xlsx").active["F4"].value)

# ---- 2. le ferie
FERIE = "apri il foglio ferie gennaio nei documenti e mettimi in ferie bruno quello del magazzino dal diciotto al ventidue anzi no dal diciannove al ventidue che il diciotto facciamo l'inventario"
for detto, aspetta in ((FERIE, [(18, 22), (19, 22)]), ("Bruno in ferie dal 19 al 22 gennaio", [(19, 22)]), ("ferie da lunedì 4 a venerdì 8", [(4, 8)]), ("dal 19/1 al 22/1", []), ("dalle 9 alle 12", []), ("passa dal 10 al 22%", []), ("porta il prezzo da 10 a 22 euro", []), ("dal 22 al 19", []),
                       ("holiday from the 19th to the 22nd", [(19, 22)]), ("in ferie dall'11 al 15", [(11, 15)]), ("dall’8 all’11", [(8, 11)]), ("Ferien vom 19. bis 22. Januar", [(19, 22)])):
    ver(T.tratti(detto) == aspetta, f"il tratto: {detto[:50]}", T.tratti(detto))
GENTE = [("Anna Greco", "Ufficio", {19: "M", 20: "M"}), ("Bruno Costa", "Ufficio", {7: "F", 8: "F"}), ("Bruno Sala", "Magazzino", {4: "F", 5: "F", 13: "P"}), ("Carla Fonti", "Magazzino", {20: "F", 21: "F", 22: "F"}), ("Elio Riva", "Magazzino", {7: "F", 8: "F"})]
G = "Documenti/ferie gennaio.xlsx"


def ferie(gente=GENTE):
    pulita()
    w = Workbook()
    w.active.title = "Gennaio 2027"
    w.active.append(["Ferie e assenze - gennaio 2027"])
    w.active.append(["Nome", "Reparto", *range(1, 32), "Giorni di ferie"])
    w.active.append([None, None, *("lmmgvsd"[D(2027, 1, g).weekday()] for g in range(1, 32))])
    for i, (n, rep, segni) in enumerate(gente):
        w.active.append([n, rep, *(segni.get(g) for g in range(1, 32)), f'=COUNTIF(C{i + 4}:AG{i + 4},"F")'])
    w.save(DOC / "ferie gennaio.xlsx")


def segni(riga=6):
    f = load_workbook(DOC / "ferie gennaio.xlsx").active
    return {g: f.cell(riga, g + 2).value for g in range(1, 32) if f.cell(riga, g + 2).value}


uno = lambda giorno="19", perche="metto Bruno Sala in ferie": [("pc_foglio", {"file": G, "che": "scrivi", "quale": "Bruno Sala", "colonna": giorno, "valore": "F", "spiegazione": perche})]  # noqa: E731
VEDE = [("pc_file_leggi", {"azione": "leggi", "file": G})]
ferie()
r, v = jack(FERIE, VEDE, uno(), "Bruno Sala è in ferie dal 19 al 22.")
ver(segni() == {4: "F", 5: "F", 13: "P", 19: "F", 20: "F", 21: "F", 22: "F"}, "ne scrive uno, e ci sono tutti e quattro", segni())
ver("li ho segnati io tutti insieme, 19, 20, 21, 22" in "\n".join(str(m["content"]) for x in v for m in x), "e all'AI si dice")
ver(all(load_workbook(DOC / "ferie gennaio.xlsx").active.cell(r_, 21).value in (None, "M", "s", "m") for r_ in (3, 4, 5, 7, 8)), "gli altri non si toccano")
ferie()
jack("Metti Bruno Sala in ferie dal 14 al 20, in ferie gennaio nei documenti", VEDE, uno("14"), "Fatto.")
ver(sorted(set(segni()) - {4, 5, 13}) == [14, 15, 18, 19, 20], "sabato 16 e domenica 17 no: lì non si segnano", segni())
ferie([*GENTE, ("Gina Pace", "Consegne", {9: "F", 10: "F"})])
jack("Metti Bruno Sala in ferie dal 14 al 20, in ferie gennaio nei documenti", VEDE, uno("14"), "Fatto.")
ver(sorted(set(segni()) - {4, 5, 13}) == [14, 15, 16, 17, 18, 19, 20], "ma se in quel foglio si segnano, sì", segni())
ferie()
r, v = jack("Metti Bruno Sala in ferie dall'11 al 15, in ferie gennaio nei documenti", VEDE, uno("11"), "Fatto.")
ver(segni()[13] == "P" and {11, 12, 14, 15} <= set(segni()) and "Non ho toccato 13" in "\n".join(str(m["content"]) for x in v for m in x), "sopra a un permesso che c'era già non scrive, e lo dice", segni())
ferie()
jack("Metti Bruno Sala in ferie il 19, in ferie gennaio nei documenti", VEDE, uno(), "Fatto.")
ver(19 in segni() and 20 not in segni(), "un giorno solo resta uno solo", segni())
ferie()
jack("Metti Bruno Sala in ferie il 19; Carla è via dal 20 al 22 e c'è già scritto. Il foglio è ferie gennaio nei documenti", VEDE, uno(), "Fatto.")
ver(19 in segni() and 20 not in segni(), "il tratto di un'altra persona non c'entra", segni())
ferie()
jack(FERIE, VEDE, uno("19"), uno("20"), uno("21"), uno("22"), "Fatto.")
ver({19, 20, 21, 22} <= set(segni()), "chi li scrive uno per uno arriva allo stesso punto", segni())

# ---- 3. copia, non sposta
LAVORO = ("Ho copiato sul desktop la chiavetta, la cartella si chiama Chiavetta. Guarda che cosa c'è lì dentro che nella cartella Lavoro dei Documenti non ho, e copiamelo al suo posto. "
          "I file che ci sono già lasciali stare: se ce n'è qualcuno che è diverso non me lo sovrascrivere, dimmi solo quali sono.")
for detto, si in ((LAVORO, True), ("copiami le foto nella cartella Mare", True), ("fai una copia e mettila sul desktop", True), ("metti tutte le foto del desktop nella cartella Natale e poi fammi una copia di sicurezza del foglio spese", False), ("metti la copia della carta d'identità nella cartella Documenti personali", False),
                  ("raggruppa le ricevute in una cartella e fai due copie del foglio", False), ("copia le foto sulla chiavetta e poi levale dal desktop", False), ("copia le foto in Mare e falle sparire dal desktop", False), ("le foto nuove copiale nella cartella Mare", True), ("copia le foto nella cartella Mare", True), ("copy these files to the folder Work", True), ("sposta le foto nella cartella Mare", False), ("copia le foto in Mare e poi cancella quelle vecchie", False),
                  ("metti in ordine i download", False), ("mettile nella cartella Mare", False), ("la fotocopia del documento va in Archivio", False)):
    ver((L.copia({"azione": "sposta", "file": ["x"]}, detto)[0]["azione"] == "copia") == si, f"{'copia' if si else 'come ha detto lei'}: {detto[:45]}")
ver(L.copia({"azione": "rinomina"}, LAVORO)[0]["azione"] == "rinomina", "un rinomina resta un rinomina")
for detto, azione, a, si in ((LAVORO, "scrivi", {"file": ["Documenti/Lavoro/listino 2027.csv"], "in_fondo": True}, True), (LAVORO, "cambia_testo", {"file": ["Documenti/Lavoro/listino 2027.csv"]}, True), (LAVORO, "foglio", {"file": "listino.xlsx", "che": "scrivi"}, True),
                             (LAVORO, "foglio", {"file": "listino.xlsx", "che": "guarda"}, False), (LAVORO, "scrivi", {"file": ["Desktop/elenco dei diversi.txt"]}, False), (LAVORO, "copia", {"file": ["a.txt"]}, False),
                             ("Aggiorna clienti.xlsx, gli altri file che ci sono già lasciali stare", "foglio", {"file": "Documenti/clienti.xlsx", "che": "scrivi"}, False), ("Aggiungi Rossi in fondo alla lista", "scrivi", {"file": ["lista.txt"], "in_fondo": True}, False),
                             ("Cambia il prezzo, le altre righe lasciale stare", "cambia_testo", {"file": ["listino.txt"]}, False), ("Metti il totale nel foglio, quelli che ci sono già non li toccare", "foglio", {"file": "spese.xlsx", "che": "scrivi"}, False),
                             ("aggiungi Dora Riva agli iscritti del corso, senza sovrascrivere quelli che ci sono", "foglio", {"file": "iscrizioni yoga.xlsx", "che": "aggiungi"}, False), ("nel foglio delle quote segna che Conti ha pagato, e quelli già segnati non toccarli", "foglio", {"file": "quote 2027.xlsx", "che": "scrivi"}, False),
                             ("copiami le foto nuove, i file che ci sono già lasciali stare", "foglio", {"file": "listino 2027.csv", "che": "aggiungi"}, True)):
    ver(bool(L.fermo({}, azione, a, detto)) == si, f"{'fermo' if si else 'passa'}: {azione} {a['file']}, {detto[:30]}", L.fermo({}, azione, a, detto))
s = {}
L.fermo(s, "scrivi", {"file": ["listino.csv"], "in_fondo": True}, LAVORO)
ver(not L.fermo(s, "scrivi", {"file": ["listino.csv"], "in_fondo": True}, LAVORO), "se insiste passa: può averlo chiesto con altre parole")
pulita()
for dove, nome, testo in ((SC / "Chiavetta", "listino.csv", "voce;euro\nstanza;370\n"), (SC / "Chiavetta", "nuovo.txt", "ciao"), (DOC / "Lavoro", "listino.csv", "voce;euro\nstanza;370\n")):
    dove.mkdir(parents=True, exist_ok=True)
    (dove / nome).write_text(testo, encoding="utf-8")
r, v = jack(LAVORO, [("pc_file_leggi", {"azione": "confronta", "cartella": "Desktop/Chiavetta", "con": "Documenti/Lavoro"})], [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/Lavoro/listino.csv"], "in_fondo": True, "testo": "luci;60"})],
            [("pc_file_cambia", {"azione": "sposta", "file": ["nuovo.txt"], "cartella": "Desktop/Chiavetta", "in": "Documenti/Lavoro"})], "Ho copiato nuovo.txt in Lavoro. Quelli che c'erano già non li ho toccati, e non ce n'è di diversi.")
ver((SC / "Chiavetta" / "nuovo.txt").exists() and (DOC / "Lavoro" / "nuovo.txt").exists(), "copiato: nella chiavetta c'è ancora")
ver((DOC / "Lavoro" / "listino.csv").read_text(encoding="utf-8") == "voce;euro\nstanza;370\n", "e nel listino niente righe inventate", (DOC / "Lavoro" / "listino.csv").read_text(encoding="utf-8"))
fine()
