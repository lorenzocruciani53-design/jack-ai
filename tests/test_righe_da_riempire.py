"""La tabella vuota di un modello (1/1/2027): il preventivo aveva nome, totale e sconto giusti, e in mezzo la tabella delle voci era rimasta bianca."""
import io

import casa_finta
from casa_finta import DOC, RIGA, fine, jack, leggi, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx
import openpyxl

from app import da_modello as M, programmino as P, righe_da_riempire as R

VUOTO = "_" * 20
CHIEDE = ("Faccio la sarta e devo fare un preventivo alla signora Delia Verdolini per le tende del salotto. Il modello è modello preventivo, i prezzi sono in listino tende, tutti e due nei Documenti. Sono due finestre con due teli l'una, e per ogni telo ci vogliono "
          "due metri e ottanta di lino grezzo. Ci vanno l'orlo a mano e il montaggio. È il numero 12. La data la metto io a penna.")


def modello(vuote=6, numerate=False, titoli=("Descrizione", "Quantità", "Prezzo", "Importo"), dopo=()):
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Sartoria Il Ditale"
    d.add_paragraph("Preventivo n. ________")
    d.add_paragraph(f"Data: {VUOTO}")
    d.add_paragraph(f"Cliente: {VUOTO}")
    t = d.add_table(rows=1, cols=len(titoli))
    t.style = "Table Grid"
    for c, x in zip(t.rows[0].cells, titoli):
        c.paragraphs[0].add_run(x).bold = True
    for i in range(vuote):
        r = t.add_row()
        r.cells[-1].paragraphs[0].alignment = 2
        if numerate:
            r.cells[0].text = str(i + 1)
    for r in dopo:
        for c, x in zip(t.add_row().cells, r):
            c.text = x
    d.add_paragraph(f"Da pagare: {VUOTO} euro")
    f = io.BytesIO()
    d.save(f)
    return f.getvalue()


def righe(dati):
    return [[c.text for c in r.cells] for r in docx.Document(io.BytesIO(dati)).tables[0].rows]


m = M.leggi(modello(), "Documenti/modello preventivo.docx")
ver([(t["nome"], t["colonne"], t["vuote"]) for t in m["righe"]] == [("righe", ["Descrizione", "Quantità", "Prezzo", "Importo"], 6)], "la tabella vuota si vede", m["righe"])
ver(not M.leggi(modello(1), "x.docx")["righe"] and not R.trova(b"no", "word") and not R.trova(b"", ""), "una riga bianca sola, o un file rotto: niente")
POSTI = M.nomi_dei_posti(m)
VALORI = dict(zip(POSTI, ["12", None, "Delia Verdolini", "354,80"]))
VOCI = [["Lino grezzo", "11,2", "24,00", "268,80"], ["Orlo a mano", "4", "9,00", "36,00"], ["Montaggio", "2", "25,00", "50,00"]]
fatto = M.riempi(m, VALORI, righe={"righe": VOCI})
ver(righe(fatto)[1:] == VOCI + [[""] * 4] * 3 and righe(fatto)[0][0] == "Descrizione", "le voci vanno nelle righe bianche, le altre restano", righe(fatto))
d = docx.Document(io.BytesIO(fatto))
ver(d.tables[0].rows[1].cells[3].paragraphs[0].alignment == 2 and d.tables[0].style.name == "Table Grid" and d.sections[0].header.paragraphs[0].text == "Sartoria Il Ditale" and [p.text for p in d.paragraphs][0] == "Preventivo n. 12"
    and not d.tables[0].rows[1].cells[0].paragraphs[0].runs[0].bold, "l'aspetto è quello del modello", [p.text for p in d.paragraphs])
tante = [[f"voce {i}", "1", "2,00", "2,00"] for i in range(9)]
ver(righe(M.riempi(m, VALORI, righe={"righe": tante}))[1:] == tante, "se le righe non bastano se ne aggiungono")
n = M.leggi(modello(3, True, ("N.", "Cosa", "Ore"), dopo=[["", "Totale", ""]]), "x.docx")
ver(n["righe"][0]["vuote"] == 3 and righe(M.riempi(n, {}, righe={"righe": [["", "potatura", "3"], ["", "siepe", "2"], ["", "prato", "1"], ["", "foglie", "1"]]}))[1:] == [["1", "potatura", "3"], ["2", "siepe", "2"], ["3", "prato", "1"], ["4", "foglie", "1"], ["", "Totale", ""]],
    "le righe numerate tengono il numero, e il totale resta in fondo", righe(M.riempi(n, {}, righe={"righe": [["", "potatura", "3"]]})))
leggero = M.riempi(m, VALORI, leggero=True, righe={"righe": VOCI})
ver(len(leggero) < len(fatto), "anche quando si mandano solo le parole")

TT = {"Stoffe": [{"Stoffa": "Cotone", "Prezzo al metro": 14}, {"Stoffa": "Lino grezzo", "Prezzo al metro": 24}], "Lavori": [{"Lavoro": "Orlo a mano", "Prezzo": 9, "Come si conta": "a telo"}, {"Lavoro": "Montaggio", "Prezzo": 25, "Come si conta": "a finestra"}, {"Lavoro": "Fodera", "Prezzo": 8, "Come si conta": "a telo"}]}
PROG = f"""
prezzi = {{r["Stoffa"].lower(): r["Prezzo al metro"] for r in fogli["Stoffe"]}}
lavori = {{r["Lavoro"].lower(): r["Prezzo"] for r in fogli["Lavori"]}}
voci = [("Lino grezzo", 4 * 2.8, prezzi["lino grezzo"]), ("Orlo a mano", 4, lavori["orlo a mano"]), ("Montaggio", 2, lavori["montaggio"])]
righe = [{{"Descrizione": n, "Quantità": q, "Prezzo": p, "Importo": round(q * p, 2)}} for n, q, p in voci]
documenti = [{{"file": "Preventivo Delia Verdolini", {POSTI[0]!r}: "12", {POSTI[1]!r}: None, {POSTI[2]!r}: "Delia Verdolini", {POSTI[3]!r}: soldi(sum(r["Importo"] for r in righe)), "righe": righe}}]
esclusi = []
cartella = ""
dubbi = []
note = []
"""
c = M.fai(PROG, TT, m, CHIEDE)
ver(c["documenti"][0]["righe"] == {"righe": VOCI} and not c["esclusi"], "il programma dà le voci, e un listino non lascia «esclusi»", c)
M.controlla(m, c)
for che, prog in (("non le dice", PROG.replace(', "righe": righe', "")), ("una colonna che non c'è", PROG.replace('"Quantità": q', '"Pezzi": q')), ("non è un elenco", PROG.replace('"righe": righe', '"righe": "tre voci"'))):
    try:
        M.fai(prog, TT, m, CHIEDE)
        ver(False, f"{che}: glielo si dice")
    except P.Fermo as e:
        ver("righe" in str(e), f"{che}: glielo si dice", e)
testo = M.domanda(CHIEDE, m, TT, {})[1]["content"]
ver("tabella da riempire, 'righe'" in testo and "'Descrizione': …" in testo and "Quantità" in testo, "chi scrive il programma sa della tabella")
ver("tabella da riempire" not in M.domanda(CHIEDE, {**m, "righe": []}, TT, {})[1]["content"], "senza tabella vuota la domanda è quella di prima")

LETTI = {"Documenti/modello preventivo.docx": "Preventivo n. ________\nCliente: ________\nVoce | Ore | Costo\n\n\n\nTotale: ________", "Documenti/listino.xlsx": "Voce | Prezzo\nSiepe | 20\nPrato | 15"}
for t, vuole in (("Compila il modello preventivo per Delia Verdolini coi prezzi del listino: siepe 3 ore e prato 2", True), ("quanto costa la siepe nel listino?", False), ("Compila il modello preventivo per Delia Verdolini", True)):
    ver(bool(M.serve({}, t, LETTI)) == vuole, f"uno solo, con la tabella da riempire: {t}")
ver(not M.serve({}, "Compila il modello per Rita Bassi", {**LETTI, "Documenti/modello preventivo.docx": "Nome: ________\nData: ________"}), "uno solo, e niente tabella: come prima")

# tutta la richiesta
pulita()
(DOC / "modello preventivo.docx").write_bytes(modello())
w = openpyxl.Workbook()
w.active.title = "Stoffe"
for r in (["Stoffa", "Prezzo al metro"], ["Cotone", 14], ["Lino grezzo", 24]):
    w.active.append(r)
f = w.create_sheet("Lavori")
for r in (["Lavoro", "Prezzo", "Come si conta"], ["Orlo a mano", 9, "a telo"], ["Montaggio", 25, "a finestra"], ["Fodera", 8, "a telo"]):
    f.append(r)
w.save(DOC / "listino tende.xlsx")


def scrive(messaggi, *a, **k):
    return PROG if any("IL MODELLO «" in str(x["content"]) for x in messaggi) else None


RIGA[0] = scrive
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/listino tende.xlsx", "Documenti/modello preventivo.docx"]})], "Il preventivo è pronto nei Documenti, da pagare 354,80 euro.", "Il preventivo è pronto nei Documenti, da pagare 354,80 euro.")
nati = [p for p in DOC.glob("*.docx") if p.name != "modello preventivo.docx"]
ver(len(nati) == 1 and righe(nati[0].read_bytes())[1:4] == VOCI, "il documento sul computer ha le voci", ([p.name for p in nati], nati and righe(nati[0].read_bytes())))
ver((DOC / "modello preventivo.docx").read_bytes() == (DOC / "modello preventivo.docx").read_bytes() and not any(any(x) for x in righe((DOC / "modello preventivo.docx").read_bytes())[1:]), "il modello resta vuoto")
fine()
