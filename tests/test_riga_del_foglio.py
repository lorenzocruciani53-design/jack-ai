"""La riga di un foglio cambiata come testo, coi «(vuota)» (app/riga_del_foglio.py), e «scrivimelo nel foglio» che non vuole un file nuovo, 2/1/2027. Nomi inventati."""
import time

from casa_finta import DOC, fine, jack, pulita, ver

from app import documenti_suoi as D, riga_del_foglio as R

TESTO = ("[Foglio: Pezzi]\nVespa 125 - pezzi da comprare\nPezzo | Nota | Da chi | Prezzo con l'IVA\nCavo della frizione | (vuota) | (vuota) | (vuota)\nSella | nera, a due posti | (vuota) | (vuota)\nTotale | (vuota) | (vuota) | (vuota)\n\nCONTI GIA' FATTI da Jack\n- [Pezzi] righe: 3")
st = {"documenti_letti": {"Documenti/pezzi vespa.xlsx": TESTO}}
B = {"azione": "cambia_testo", "cartella": "Documenti", "file": "pezzi vespa.xlsx"}
r = R.compila(st, {**B, "cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sella | nera, a due posti | Ricambi Fonti | 78"})
ver(r == {"cartella": "Documenti", "file": "pezzi vespa.xlsx", "azione": "foglio", "che": "compila", "foglio": "Pezzi", "righe": [{"Pezzo": "Sella", "Da chi": "Ricambi Fonti", "Prezzo con l'IVA": "78"}]}, "la riga diventa «compila»", r)
r = R.compila(st, {**B, "file": ["pezzi vespa.xlsx"], "cerca": "Cavo della frizione | (vuota) | (vuota) | (vuota)\nTotale |  |  | ", "testo": "Cavo della frizione | | Garage Serra | 8.3\nTotale | | | 86.3"})
ver(r and r["righe"] == [{"Pezzo": "Cavo della frizione", "Da chi": "Garage Serra", "Prezzo con l'IVA": "8.3"}, {"Pezzo": "Totale", "Prezzo con l'IVA": "86.3"}], "due righe insieme, e le vuote restano vuote", r)
for nome, a in (("una casella piena che si svuota", {"cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sella | | Ricambi Fonti | 78"}), ("una riga che non c'è", {"cerca": "Marmitta | (vuota) | (vuota) | (vuota)", "testo": "Marmitta | | Serra | 54"}),
                ("un altro nome", {"cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sellino | nera, a due posti | Serra | 54"}), ("non è una riga", {"cerca": "nera", "testo": "rossa"}), ("colonne diverse", {"cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sella | 78"}),
                ("un Word", {"file": "pezzi.docx", "cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sella | nera, a due posti | Serra | 78"}), ("niente da cambiare", {"cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sella | nera, a due posti | (vuota) | "})):
    ver(R.compila(st, {**B, **a}) is None, f"non tocca: {nome}", R.compila(st, {**B, **a}))
ver(R.compila({}, {**B, "cerca": "a | b", "testo": "a | c"}) is None and R.compila(st, {"azione": "scrivi"}) is None, "non l'ha letto")

# ---- tutta la richiesta: «l'ho scritto in pezzi vespa, un Excel nei Documenti… Scrivimelo nel foglio»
Q = ("Sto rimettendo a posto la Vespa, e quello che mi serve l'ho scritto in pezzi vespa, un Excel nei Documenti. Cavo 8,30 da Garage Serra e sella 78 da Ricambi Fonti. Scrivimelo nel foglio, pezzo per pezzo.")


def foglio():
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pezzi"
    for r in (["Vespa 125 - pezzi da comprare"], ["Pezzo", "Nota", "Da chi", "Prezzo con l'IVA"], ["Cavo della frizione", None, None, None], ["Sella", "nera, a due posti", None, None]):
        ws.append(r)
    wb.save(DOC / "pezzi vespa.xlsx")


def righe():
    import openpyxl
    return [[c.value for c in r] for r in openpyxl.load_workbook(DOC / "pezzi vespa.xlsx").active.iter_rows(min_row=3)]


pulita()
DOC.mkdir(parents=True, exist_ok=True)
foglio()
LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": "pezzi vespa.xlsx"})]
r, volte = jack(Q, LEGGE, [("pc_file_cambia", {**B, "cerca": "Cavo della frizione | (vuota) | (vuota) | (vuota)", "testo": "Cavo della frizione | | Garage Serra | 8.3"}),
                                     ("pc_file_cambia", {**B, "cerca": "Sella | nera, a due posti | (vuota) | (vuota)", "testo": "Sella | nera, a due posti | Ricambi Fonti | 78"})], "Ho scritto nel foglio da chi comprare i due pezzi.")
ver(righe() == [["Cavo della frizione", None, "Garage Serra", 8.3], ["Sella", "nera, a due posti", "Ricambi Fonti", 78]], "il foglio suo è riempito", righe())
for q, si in ((Q, False), ("Ho una prenotazione nei Documenti. Mi serve un Excel con le spese.", True), ("Quali vanno bene è spiegato in istruzioni caf, un Word nei Documenti. Mi prepari un Excel con le spese?", True)):
    s = {"messages": [{"role": "user", "content": q}], "chiesto": q, "documenti_letti": {"Documenti/casa.docx": "Prenotazione"}}
    ver(bool(D.fermo(s, "cambia_testo", {"file": "Documenti/casa.docx", "cerca": "Prenotazione", "testo": "Programma"})) == si, f"{'non si tocca' if si else 'si può'}: {q[:60]}")
t0 = time.time()
for p in ("a | ", "|", "(vuota) | ", "\n", "x\n"):
    R.compila({"documenti_letti": {"a.xlsx": "[Foglio: A]\n" + p * 60_000}}, {"azione": "cambia_testo", "file": "a.xlsx", "cerca": p * 4000, "testo": p * 4000 + "b"})
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)
ver(R.compila({"documenti_letti": {"Documenti/quote.xlsx": "[Foglio: Quote]\nNome | Mese | Pagato\nRossi | gennaio | (vuota)\nRossi | febbraio | (vuota)"}}, {"azione": "cambia_testo", "file": "quote.xlsx", "cerca": "Rossi | febbraio | (vuota)", "testo": "Rossi | febbraio | 40"}) is None, "due righe Rossi: non si sa quale")

fine()
