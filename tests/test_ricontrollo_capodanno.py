"""Undici errori trovati da chi ha ricontrollato il codice nuovo senza averlo scritto (1/1/2027): quasi tutti regole che scrivevano, o fermavano, per troppo poco."""
import datetime

import openpyxl

from casa_finta import DOC, fine, jack, pulita, ver
from app import cambia_discorso, compleanni, contro_i_conti, regole_dei_file, solo_il_conto, spariscono, vuoto_ma_c_era
from app.quale_riga import liscio


def foglio(nome, *righe):
    w = openpyxl.Workbook()
    w.active.title = "Elenco"
    for r in righe:
        w.active.append(list(r))
    w.save(DOC / nome)


def righe(nome):
    return [[c.value for c in x] for x in openpyxl.load_workbook(DOC / nome).active.iter_rows()]


LEGGI = lambda f: [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/" + f]})]  # noqa: E731
COLONNA = lambda f, nome, v: [("pc_foglio", {"file": ["Documenti/" + f], "che": "colonna", "nome_colonna": nome, "valori": v})]  # noqa: E731

# 1. Ugo a gennaio non ha pagato: la sua riga ha solo il nome, e non e' un titolo
pulita()
foglio("quote.xlsx", ["Nome", "Gennaio"], ["Ada Rossi", 20], ["Ugo Conti", None], ["Ivo Longo", 20], ["Pia Neri", 20])
jack("in quote.xlsx aggiungi la colonna Febbraio: hanno pagato 20 euro Ada, Ugo e Pia, Ivo no", LEGGI("quote.xlsx"), COLONNA("quote.xlsx", "Febbraio", [20, 20, "", 20]), *["Ho aggiunto Febbraio: 20 euro ad Ada, Ugo e Pia, Ivo vuoto."] * 4)
ver([r[2] for r in righe("quote.xlsx")[1:]] == [20, 20, None, 20], "la quota di Ugo resta a Ugo", righe("quote.xlsx"))
pulita()
foglio("turni.xlsx", ["Giorno", "Mattina"], ["lunedì", "Ada"], ["martedì", None], ["mercoledì", "Ugo"], ["giovedì", "Pia"], ["venerdì", "Ivo"])
jack("in turni.xlsx aggiungi la colonna Pomeriggio: lunedì Pia, martedì Ada, giovedì Ugo, venerdì Lea. mercoledì siamo chiusi", LEGGI("turni.xlsx"), COLONNA("turni.xlsx", "Pomeriggio", ["Pia", "Ada", "", "Ugo", "Lea"]), *["Fatto: ho aggiunto i pomeriggi."] * 4)
ver([r[2] for r in righe("turni.xlsx")[1:]] == ["Pia", "Ada", None, "Ugo", "Lea"], "il mercoledi' chiuso resta chiuso", righe("turni.xlsx"))
pulita()
foglio("listino.xlsx", ["Lavoro", "Prezzo"], ["SCARPE", None], ["Suole", 20], ["Tacchi", 8], ["BORSE", None], ["Manico", 15], ["Cerniera", 12])
jack("in listino.xlsx aggiungi la colonna Urgente: suole 25, tacchi 10, manico 19, cerniera 16", LEGGI("listino.xlsx"), COLONNA("listino.xlsx", "Urgente", [25, 10, 19, 16]), *["Fatto: la colonna Urgente è pronta."] * 4)
ver([r[2] for r in righe("listino.xlsx")[1:]] == [None, 25, 10, None, 19, 16], "coi titoli in maiuscolo invece si rimettono a posto", righe("listino.xlsx"))

# 2. il listino che non va toccato
L = lambda t: liscio(t).replace("’", "'")  # noqa: E731
for t in ("aumentami i prezzi del 5 per cento, ma senza toccare quelli di adesso", "aumentami i prezzi del 5 per cento, i prezzi vecchi lasciali come sono", "fai finta di aumentare i prezzi del 5%: quanto viene?", "alza i prezzi del 5% e i vecchi lasciali lì com'erano",
          "aumenta i prezzi del 5% però quelli di prima non cambiarli", "dimmi quanto verrebbe ogni articolo. Aumenta tutto del 5 per cento.", "se aumento tutto del 5 per cento quanto viene? arrotonda ai 50 centesimi", "aumenta i prezzi del 5 per cento e scrivimeli qui",
          "aumenta tutto del 5% e salvalo con un altro nome", "aumentami tutto del 5 per cento, i prezzi attuali non vanno persi", "aumenta i prezzi del 5% e mettili in una colonna nuova", "aumenta i prezzi del 5 per cento, ma solo per vedere", "aumenta tutto del 5 per cento. Quelli di adesso però tienili",
          "aumenta i prezzi del 10% in una tabella qui", "aumentami tutto del 5 per cento e tienimi anche i prezzi vecchi", "non mi cambiare il listino. Aumenta i prezzi del 5 per cento"):
    ver(solo_il_conto.a_parte(L(t)), f"il file non si tocca: {t}")
for t in ("aumentami tutto del 5 per cento", "aumenta i prezzi del 5% arrotondando ai 50 centesimi e dimmi quali superano i 20 euro", "alza tutto del 3 per cento. Quanto costa adesso la suola?", "nella colonna prezzo aumenta tutto del 5 per cento", "i prezzi della colonna C vanno aumentati del 5 per cento",
          "aumentami tutto del 5 per cento arrotondando ai 50 centesimi. Le offerte nell'altro foglio sono già collegate, dimmi solo quanto vengono"):
    ver(not solo_il_conto.a_parte(L(t)), f"questo va nel file: {t}")

# 3. «Mattina» e «Pomeriggio» messe a occhio in mezzo alle loro colonne
def turni(sopra, unite=()):
    w = openpyxl.Workbook()
    f = w.active
    f.append(["Turni ambulanza - gennaio 2027"])
    f.append(sopra)
    f.append(["Giorno", "Alla guida", "Soccorritore", "Alla guida", "Soccorritore", "Note"][:len(sopra)])
    for g, r in ((9, ("Dina Moro", "Nora Villa", "Marco Riva", "Marco Bassi")), (10, ("Ugo Tozzi", "Sara Greco", "Ivo Longo", "Elio Pace")), (11, ("Lea Conti", "Elio Pace", "Dina Moro", "Marco Bassi"))):
        f.append([datetime.date(2027, 1, g), *r])
    for u in unite:
        f.merge_cells(u)
    w.save(DOC / "turni.xlsx")


pulita()
turni([None, None, "Mattina", None, "Pomeriggio"])
jack("in turni.xlsx sabato 9 alla guida di mattina viene Sara Greco", [("pc_foglio", {"file": ["Documenti/turni.xlsx"], "che": "compila", "righe": [{"Giorno": "2027-01-09", "Alla guida Mattina": "Sara Greco"}]})], *["Fatto."] * 4)
ver(righe("turni.xlsx")[3][1:] == ["Dina Moro", "Nora Villa", "Marco Riva", "Marco Bassi"], "non si sa quale sia la mattina: non cancella chi guida al pomeriggio", righe("turni.xlsx")[3])
pulita()
turni([None, "Mattina", None, "Pomeriggio", None, None])
r, volte = jack("in turni.xlsx sabato 9 nelle note scrivi che manca il mezzo", [("pc_foglio", {"file": ["Documenti/turni.xlsx"], "che": "compila", "righe": [{"Giorno": "2027-01-09", "Note": "manca il mezzo"}]})], *["Fatto: l'ho scritto nelle note."] * 4)
ver(righe("turni.xlsx")[3][5] == "manca il mezzo" and not any("Note Pomeriggio" in str(m.get("content")) for m in volte[-1]), "«Note» e' di tutta la giornata, non del pomeriggio", righe("turni.xlsx")[3])

# 4. le caselle vuote: le riempie solo se e' sicuro
A = "Nome | Telefono\nAda Rossi | 333 5550401\nUgo Conti | 333 5550402\nIvo Longo | 333 5550403"
B = "Nome | Mail\nAda Rossi | ada@posta.test\nUgo Conti | ugo@posta.test\nIvo Longo | ivo@posta.test"


def riempie(chiesto, testi, tabella):
    stato = {"documenti_letti": dict(enumerate(testi)), "chiesto": chiesto, "messaggio": chiesto, "richiesta": chiesto, "richiesta_intera": chiesto}
    a, _nota, _no = vuoto_ma_c_era.pulito(stato, {"formato": "excel", "righe": [list(r) for r in tabella]})
    return a["righe"]


VUOTE = [["Nome", "Telefono", "Mail"], ["Ada Rossi", "", "ada@posta.test"], ["Ugo Conti", "333 5550402", "ugo@posta.test"], ["Ivo Longo", "333 5550403", "ivo@posta.test"]]
UNISCI = "unisci i due elenchi del coro in un foglio solo, ognuno una volta sola, col telefono e la mail"
ver(riempie(UNISCI, (A, B), VUOTE)[1][1] == "333 5550401", "uniti i due elenchi, il telefono dimenticato si rimette")
for no in ("Ada Rossi non vuole che si veda il suo numero", "il numero di Ada non ce lo mettere", "il telefono di Ada non va messo", "tutti tranne il telefono di Ada", "Ada preferisce non darlo", "quello di Ada non farlo vedere", "il telefono di Ada non ci deve essere",
           "il numero di Ada è sbagliato, non copiarlo", "Ada ha cambiato numero, quello che c'è non vale più", "di Ada metti solo il nome", "a parte il numero di Ada, che è riservato", "Ada Rossi. Il suo numero è segreto"):
    ver(riempie(f"{UNISCI}. {no}", (A, B), VUOTE)[1][1] == "", f"non lo scrive: {no}")
for spazio in ("fammi un foglio firme coi nomi e lo spazio per il telefono e la firma", "un foglio coi nomi e le caselle per il telefono e la mail", "un excel coi nomi e il posto per il telefono", "un foglio coi nomi, il telefono se lo scrivono loro"):
    ver(riempie(spazio, (A, B), VUOTE)[1][1] == "", f"si riempie a penna: {spazio}")
GENITORI = "Nome | Madre | Telefono | Padre | Telefono\nLeo Conti | Ida | 333 5550411 | Ugo | 333 5550412\nAda Bo | Pia | 333 5550413 | Ivo | 333 5550414"
ver(riempie("unisci i due elenchi, col telefono", (GENITORI, B), [["Nome", "Padre", "Telefono"], ["Leo Conti", "Ugo", ""], ["Ada Bo", "Ivo", ""]])[1][2] == "", "due colonne «Telefono»: di chi e' non si sa")
DI_BERGAMO, DI_GAETA = "Nome | Città | Telefono\nUgo Conti | Bergamo | \nIda Pace | Bergamo | 035 555044", "Nome | Città | Telefono\nUgo Conti | Gaeta | 333 5550402\nLea Mori | Gaeta | 333 5550409"
ver(riempie("fammi un excel solo con quelli di Bergamo, col telefono", (DI_BERGAMO, DI_GAETA), [["Nome", "Città", "Telefono"], ["Ugo Conti", "Bergamo", ""], ["Ida Pace", "Bergamo", "035 555044"]])[1][2] == "", "Ugo Conti di Gaeta e' un altro")
LUOGO = "Nome | Luogo di nascita | Data di nascita | Telefono\nAda Rossi | Gaeta | 3/2/1950 | 333 5550401\nUgo Conti | Formia | 4/5/1961 | 333 5550402"
ver(riempie("fammi un excel coi nomi e il telefono", (LUOGO,), [["Nome", "Telefono"], ["Ada Rossi", ""], ["Ugo Conti", ""]])[1][1] == "333 5550401", "col luogo e la data di nascita funziona lo stesso")
import time  # noqa: E402
t0 = time.perf_counter()
vuoto_ma_c_era._vuoto(" " * 200_000 + "x")
ver(time.perf_counter() - t0 < 0.1, "una casella piena di spazi non tiene fermo il server")

# 5. il programma ha contato, e il documento dice un'altra cosa giusta
FATTI = {"righe": [{"chi": "Ada Rossi", "Media": 7.3333, "Ore": 38, "Quota": 12.6, "Percentuale": 0.2543}, {"chi": "Ugo Conti", "Media": 6.6667, "Ore": 20, "Quota": 9.4, "Percentuale": 0.5}, {"chi": "Ivo Longo", "Media": 8, "Ore": 15, "Quota": 7, "Percentuale": 0.1}], "totali": {}, "note": []}
for come, testa, dati in (("una cifra", "Media", (7.3, 6.7, 8)), ("voto intero", "Media", (7, 7, 8)), ("all'euro", "Quota", ("13 €", "9 €", "7 €")), ("percentuale", "Percentuale", ("25,43%", "50%", "10%")), ("un mese solo", "Ore", (30, 12, 5)), ("progressivo", "N.", (1, 2, 3))):
    ver(not contro_i_conti.diversi(FATTI, {"righe": [["Nome", testa], *([n, x] for n, x in zip(("Ada Rossi", "Ugo Conti", "Ivo Longo"), dati))]}), f"non si ferma: {come}")
ver(contro_i_conti.diversi(FATTI, {"righe": [["Nome", "Ore"], ["Ada Rossi", 52], ["Ugo Conti", 20]]}), "52 ore dove il programma ne ha contate 38: si ferma")

# 6. «cambia il menù di lunedì» si fa, e basta
MENU = {"cerca": "LUNEDÌ\nPasta col pollo\nInsalata verde\nMela", "testo": "LUNEDÌ\nLasagne alla bolognese\nFrittata di zucchine\nBudino al cioccolato"}
for t in ("cambia il menù di lunedì: lasagne, frittata di zucchine e budino", "il menù di lunedì diventa lasagne, frittata e budino", "aggiorna il menù: lunedì lasagne, frittata, budino", "correggi il menù di lunedì: lasagne, frittata, budino", "compila il menù di lunedì con lasagne, frittata e budino"):
    ver(not spariscono.quali(MENU, t), f"non si ferma: {t}")

# 7. una cortesia non e' una domanda
for j in ("Aggiunto il sale alla lista. Se ti serve altro, dimmi pure.", "Ho messo il sale. Fammi sapere se va bene.", "Fatto, il sale c'è. Dimmi se vuoi altro.", "Fatto. Se vuoi cambiare qualcosa, fammelo sapere!"):
    ver(cambia_discorso.racconta("ho mal di testa da stamattina", j), f"e' un discorso nuovo dopo: {j}")
for j in ("Dimmi come lo chiamo.", "Per finire mi serve il nome della via. Dimmi qual è.", "Scrivimi il codice fiscale di Ada."):
    ver(not cambia_discorso.racconta("il nome giusto è via dei Tigli", j), f"questa aspettava una risposta: {j}")

# 8. i compleanni: il periodo e l'eta'
SOCI = "Nome | Nascita\nAda Rossi | 3/2/1950\nInes Verdolini | 5/2/1967\nUgo Berti | 20/2/1999\nIvo Longo | 15/3/1967\nPia Neri | 2/1/1980"
OGGI = datetime.date(2027, 1, 1)


def nati(chiesto, adesso=""):
    return compleanni.nota({"chiesto": adesso or chiesto}, chiesto, {"soci": SOCI}, OGGI)


ver("Ada Rossi" in (n := nati("chi compie gli anni a febbraio?", "sì, mi servono per domani")) and "Pia Neri" not in n, "«mi servono per domani» non vuol dire chi li compie domani", n[:200])
ver("Ada Rossi" in (n := nati("chi compie gli anni a febbraio?", "soci gennaio.xlsx")) and "Pia Neri" not in n, "gennaio sta nel nome del file", n[:200])
ver("Ada Rossi" in (n := nati("chi compie gli anni a febbraio in soci gennaio.xlsx?")) and "Pia Neri" not in n, "anche nella prima domanda", n[:200])
ver("Ivo Longo" in (n := nati("chi compie gli anni a febbraio?", "e a marzo?")) and "Ada Rossi" not in n, "«e a marzo?» invece cambia il mese", n[:200])
ver("Ada Rossi" in (n := nati("chi compie 60 anni o più a febbraio?")) and "Sono tutti" not in n, "60 o piu': anche chi ne fa 77, e sceglie Jack", n[:300])
ver("Ines Verdolini" in (n := nati("chi compie 60 anni a febbraio?")) and "Ada Rossi" not in n, "60 giusti: solo lei", n[:300])

# 9 e 10. lo zip del concorso
BANDO = "Regolamento. Le foto si chiamano COGNOME_NOME_N.jpg, lato lungo massimo 2000 pixel. Lo zip contiene anche un file chiamato titoli.txt coi titoli."
REGOLE = regole_dei_file._regole({"documenti_letti": {"Documenti/bando.txt": BANDO}, "chiesto": "fammi lo zip come dice il regolamento", "messaggio": "fammi lo zip come dice il regolamento"})
FILE = ["Desktop/a.jpg", "Desktop/b.jpg", "Desktop/titoli.txt"]
ver(bool(REGOLE) and REGOLE["lato"] == 2000 and "titoli.txt" in REGOLE["ci_vuole"], "il regolamento si legge", REGOLE)
if REGOLE:
    for come, a in (("il modello coi numeri", {"file": FILE, "nomi": ["ROSSI_ADA_{n}.jpg"]}), ("la casella vuota", {"file": FILE, "nomi": ["ROSSI_ADA_1.jpg", "ROSSI_ADA_2.jpg", ""]}), ("una cartella intera", {"file": ["Desktop/consegna"]})):
        ver(not regole_dei_file._non_va({**a, "in": "Desktop/x.zip"}, REGOLE), f"titoli.txt c'e': {come}", regole_dei_file._non_va({**a, "in": "Desktop/x.zip"}, REGOLE))
    ver(any("titoli.txt" in x for x in regole_dei_file._non_va({"file": FILE[:2], "nomi": ["ROSSI_ADA_1.jpg", "ROSSI_ADA_2.jpg"], "in": "Desktop/x.zip"}, REGOLE)), "se non c'e' lo dice")
for t in ("Le foto devono avere il lato lungo di almeno 2000 pixel.", "Lato lungo non inferiore a 3000 pixel.", "Il lato lungo non deve essere inferiore a 3000 pixel.", "Lato lungo minimo 2500 pixel."):
    r = regole_dei_file._regole({"documenti_letti": {"Documenti/bando.txt": t + " Nome: COGNOME_NOME_N.jpg"}, "chiesto": "fammi lo zip come dice il regolamento", "messaggio": "fammi lo zip come dice il regolamento"})
    ver(not r or not r["lato"], f"un minimo non e' un massimo: {t}", r)
fine()
