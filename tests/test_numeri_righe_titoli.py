"""Quattro lavori andati storti con un'AI vera l'1/1/2027: i vasetti rifatti a mente, i prezzi scivolati di una riga, l'albergo sparito dal curriculum, e il programma giusto guastato da chi lo rileggeva."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import openpyxl  # noqa: E402
from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: E402

from app import contro_i_conti as N, prova_riletta as P, ragionamento, spariscono as S, valori_sfalsati as V  # noqa: E402

fermate = lambda volte, che: [str(m["content"]) for v in volte for m in v if m.get("role") == "tool" and che in str(m.get("content"))]  # noqa: E731

# ---- i numeri contati dal programma
FATTI = {"righe": [{"chi": "Apicoltura Moro", "Prodotto": "Miele di acacia", "Quantità": 3, "Unità": "vasetti", "Prezzo": 8.5, "Totale": 25.5}, {"chi": "Azienda Moro", "Prodotto": "Mele Fuji", "Quantità": 8, "Prezzo": 1.8, "Totale": 14.4},
                   {"chi": "Azienda Moro", "Prodotto": "mele fuji", "Quantità": 4, "Prezzo": 1.8, "Totale": 7.2}], "totali": {"Apicoltura Moro": 35}, "note": ["Longo esclusi", "Apicoltura Moro sotto il minimo (35 < 40)"]}
file = lambda *righe: {"formato": "excel", "titolo": "Ordine", "fogli": [{"nome": "Ordine", "righe": [["Prodotto", "Quantità", "Unità", "Prezzo", "Totale"], *righe]}]}  # noqa: E731
stato = {"risultati_a_programma": FATTI}
no = N.fermo(stato, file(["Miele di acacia", 5, "vasetti", 8.5, 42.5]))
ver(no.startswith("NON CREATO ANCORA") and "3" in no and "sotto il minimo" in no and ragionamento.fallito("crea_file", no), "5 vasetti, e il programma ne ha contati 3", no)
ver(not N.fermo(stato, file(["Miele di acacia", 5, "vasetti", 8.5, 42.5])), "la stessa chiamata rifatta uguale passa")
for righe, che in (([["Miele di acacia", 3, "vasetti", 8.5, 25.5]], "giusti"), ([["Mele Fuji", 12, "kg", "1,80 €", "21,60 €"]], "due righe messe insieme"), ([["Pere", 9, "kg", 2, 18]], "una cosa che il programma non ha"), ([["TOTALE", "", "", "", 99]], "una riga di totale"), ([["Miele di acacia", "", "vasetti", "", ""]], "senza numeri")):
    ver(not N.diversi(FATTI, file(*righe)), che, N.diversi(FATTI, file(*righe)))
for a in ({}, {"righe": "x"}, {"fogli": [1, None, {"righe": [[None], [None, {}]]}]}, {"righe": [{"Prodotto": None}]}, {"tabella": [[], []]}, None):
    ver(N.fermo({"risultati_a_programma": FATTI}, a) == "" and N.fermo({}, a) == "", "argomenti strani", a)

# ---- i valori in fila coi titoli in mezzo
LISTINO = "«Documenti/listino.xlsx»\n[Foglio: Listino]\nCalzoleria Serra - listino prezzi\nLavoro | Giorni | Prezzo\nSCARPE | (vuota) | (vuota)\nTacchi | 1 | 8\nSuole | 2 | 18\nBORSE | (vuota) | (vuota)\nCerniera | 3 | 20\nManico | 3 | 17\nListino in vigore dal 1° marzo 2026 | (vuota) | (vuota)\n"
in_fila = lambda v, t=LISTINO: V.al_posto({"che": "colonna", "nome_colonna": "Nuovo", "valori": v}, t)  # noqa: E731
ver(in_fila(["8,5", "19", "", "23", "20", ""])[0]["valori"] == ["", "8,5", "19", "", "23", "20"], "scivolati di una riga: ognuno alla sua", in_fila(["8,5", "19", "", "23", "20", ""]))
ver(in_fila(["8,5", "19", "23", "20"])[0]["valori"] == ["", "8,5", "19", "", "23", "20"], "scritti senza i posti dei titoli")
for v, che in ((["", "8,5", "19", "", "23", "20"], "gia' giusti"), (["8,5", "19", "23"], "troppo pochi: decide il foglio"), (["a", "b", "c", "d", "e", "f"], "un valore anche ai titoli: l'ha voluto cosi'")):
    ver(in_fila(v)[0]["valori"] == v and not in_fila(v)[1], che, in_fila(v))
ver(in_fila(["1", "2", "3"], "«a.xlsx»\n[Foglio: A]\nNome | Ore\nAda | 1\nUgo | 2\nIvo | 3\n")[0]["valori"] == ["1", "2", "3"], "senza titoli in mezzo non si tocca niente")

# ---- le righe che spariscono
ALBERGO = "Gennaio 2024 - in corso\nCameriera ai piani, Hotel La Duna, Sabaudia\nPulizia e riordino di diciotto camere, gestione della biancheria."
MENSA = "Novembre 2026 - in corso\nAiuto cuoca, Mensa dell'ospedale di Ponte Rosso\nSupporto alla preparazione dei pasti."
CHIEDE = "mi aggiorni il curriculum? è nei documenti, curriculum Ivana. L'albergo l'ho lasciato a ottobre 2026 e da novembre lavoro alla mensa dell'ospedale di Ponte Rosso come aiuto cuoca. La baby sitter toglila pure, è roba vecchia."
BABY = "Settembre 2015 - giugno 2017\nBaby sitter, famiglia privata, Latina\nDue bambini di tre e sei anni, tutti i pomeriggi."
ver(len(S.quali({"cerca": ALBERGO, "testo": MENSA}, CHIEDE)) == 2, "il lavoro nuovo al posto dell'albergo", S.quali({"cerca": ALBERGO, "testo": MENSA}, CHIEDE))
for cerca, testo, chiede, che in ((ALBERGO, MENSA + "\n" + ALBERGO.replace("in corso", "ottobre 2026"), CHIEDE, "tutti e due"), (BABY, MENSA, CHIEDE, "la baby sitter l'ha detto lui"), (ALBERGO, MENSA, "nel curriculum sostituisci l'albergo con la mensa", "sostituisci"), (ALBERGO, MENSA, "riscrivimi meglio le esperienze", "riscrivi"),
                                  (ALBERGO, ALBERGO.replace("diciotto", "venti"), "le camere sono venti", "cambia una parola"), ("Ore 9", "Ore 10", "sposta alle 10", "una riga"), (ALBERGO, "", "aggiorna", "niente testo"), (ALBERGO, MENSA, "togli l'hotel la duna e metti la mensa", "l'hotel toglilo")):
    ver(not S.quali({"cerca": cerca, "testo": testo}, chiede), che, S.quali({"cerca": cerca, "testo": testo}, chiede))
ver(not S.fermo({}, {"cerca": ALBERGO, "testo": MENSA, "togli": True}, CHIEDE) and not S.fermo({}, None, CHIEDE) and not S.quali({"cerca": 3, "testo": None}, CHIEDE), "argomenti strani")
pulita()
(DOC / "curriculum Ivana.txt").write_text(f"Ivana Conti\n\nEsperienze\n{ALBERGO}\n{BABY}\n", encoding="utf-8")
cambia = lambda c, t: [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/curriculum Ivana.txt"], "cerca": c, "testo": t})]  # noqa: E731
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/curriculum Ivana.txt"]})]
GIUSTO = MENSA + "\n" + ALBERGO.replace("in corso", "ottobre 2026")
r, volte = jack(CHIEDE, LEGGE, cambia(ALBERGO, MENSA), cambia(ALBERGO, GIUSTO), [("pc_file_cambia", {"azione": "cambia_testo", "file": ["Documenti/curriculum Ivana.txt"], "cerca": BABY, "togli": True})], *["Ho aggiornato il curriculum: la mensa è in cima, l'albergo finisce a ottobre 2026 e la baby sitter non c'è più."] * 4)
t = (DOC / "curriculum Ivana.txt").read_text("utf-8")
ver(fermate(volte, "NON CAMBIATO ANCORA") and "Mensa dell'ospedale" in t and "Gennaio 2024 - ottobre 2026" in t and "Hotel La Duna" in t and "Baby" not in t, "tutto il giro: l'albergo resta, con la data", t)
pulita()
(DOC / "curriculum Ivana.txt").write_text(f"Ivana Conti\n\nEsperienze\n{ALBERGO}\n{BABY}\n", encoding="utf-8")
r, volte = jack(CHIEDE, LEGGE, cambia(ALBERGO, MENSA), cambia(ALBERGO, MENSA), *["Ho aggiornato il curriculum."] * 5)
ver("Hotel La Duna" not in (DOC / "curriculum Ivana.txt").read_text("utf-8"), "ripetuta uguale: passa", fermate(volte, "NON"))

# ---- il foglio vero, coi valori scivolati
pulita()
w = openpyxl.Workbook()
w.active.title = "Listino"
for riga in (["Calzoleria Serra - listino prezzi"], [], ["Lavoro", "Giorni", "Prezzo"], ["SCARPE"], ["Tacchi", 1, 8], ["Suole", 2, 18], ["BORSE"], ["Cerniera", 3, 20], ["Manico", 3, 17]):
    w.active.append(riga)
w.save(DOC / "listino.xlsx")
r, volte = jack("in listino.xlsx aggiungimi una colonna Febbraio coi prezzi aumentati di 3 euro", [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "guarda"})], [("pc_foglio", {"file": ["Documenti/listino.xlsx"], "che": "colonna", "nome_colonna": "Febbraio", "valori": [11, 21, "", 23, 20, ""]})],
                *["Ho aggiunto la colonna Febbraio coi prezzi di 3 euro in più."] * 4)
foglio = openpyxl.load_workbook(DOC / "listino.xlsx").active
ver({foglio.cell(r, 1).value: foglio.cell(r, 4).value for r in range(4, 10)} == {"SCARPE": None, "Tacchi": 11, "Suole": 21, "BORSE": None, "Cerniera": 23, "Manico": 20}, "nel file ognuno alla sua riga", [[c.value for c in x] for x in foglio.iter_rows()])

# ---- chi rilegge la prova non fa i conti a mente
USCITA = "Spesa per 30 persone\n\nlatte: 12000 ml\npane: 3600 g\n"
dice = lambda perche, uscita="latte: 12000 ml": json.dumps({"smentite": [{"chiede": "una riga sola per ogni ingrediente", "uscita": uscita, "perche": perche}]})  # noqa: E731
CH = "vorrei una riga sola per ogni ingrediente, col totale"
for perche, tiene in (("per 30 persone servono 200 ml × 30 = 6000 ml di latte, non 12000 ml", False), ("60 g x 30 = 1800 g, non 3600 g", False), ("il totale doveva essere 2,5 kg - 300 g = 2200 g", False), ("il latte compare due volte, una per ogni colazione, invece di una riga sola", True), ("manca lo zafferano, che nelle ricette c'è", True)):
    ver(bool(P.smentite(dice(perche), CH, USCITA)) == tiene, f"{'vale' if tiene else 'un conto a mente'}: {perche}")

# ---- i nomi delle colonne su due righe: la mattina e il pomeriggio
import datetime  # noqa: E402


def turni(unite=True, orari="Mattina (7-14)"):
    pulita()
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Turni"
    f.append(["Turni ambulanza - dal 4 al 17 gennaio 2027"])
    f.append([None, orari, None, "Pomeriggio (14-21)", None])
    f.append(["Giorno", "Alla guida", "Soccorritore", "Alla guida", "Soccorritore"])
    for g, riga in ((9, ("Dina Moro", "Nora Villa", "Marco Riva", "Marco Bassi")), (10, ("Ugo Tozzi", "Sara Greco", "Ivo Longo", "Elio Pace")), (11, ("Lea Conti", "Elio Pace", "Dina Moro", "Marco Bassi"))):
        f.append([datetime.date(2027, 1, g), *riga])
    if unite:
        f.merge_cells("B2:C2"), f.merge_cells("D2:E2"), f.merge_cells("A1:E1")
    w.save(DOC / "turni.xlsx")
    return [[c.value for c in r] for r in f.iter_rows(min_row=4)]


def adesso():
    return [[c.value for c in r] for r in openpyxl.load_workbook(DOC / "turni.xlsx").active.iter_rows(min_row=4)]


CAMBI = "in turni.xlsx riporta i cambi: sabato 9 pomeriggio al posto di Marco Bassi viene Sara Greco"
for unite in (True, False):
    erano = turni(unite)
    r, volte = jack(CAMBI, [("pc_foglio", {"file": ["Documenti/turni.xlsx"], "che": "guarda"})], [("pc_foglio", {"file": ["Documenti/turni.xlsx"], "che": "compila", "righe": [{"Giorno": "2027-01-09", "Soccorritore Pomeriggio": "Sara Greco"}]})],
                    *["Ho messo Sara Greco al posto di Marco Bassi sabato 9 gennaio, di pomeriggio."] * 4)
    sono = adesso()
    ver(sono[0][4] == "Sara Greco" and sono[0][1:4] == erano[0][1:4] and sono[1:] == [[datetime.datetime.combine(x[0], datetime.time()), *x[1:]] for x in erano[1:]], f"il pomeriggio e' il pomeriggio (caselle {'unite' if unite else 'sciolte'})", (sono, [str(m["content"])[:400] for m in volte[-1] if m.get("role") == "tool"]))
    ver(any("«Soccorritore Pomeriggio»" in str(m.get("content")) and "«Alla guida Mattina»" in str(m.get("content")) for m in volte[-1]), "e si chiama cosi' anche quando lo guarda")
fine()
