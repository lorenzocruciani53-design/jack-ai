"""Cambiare un foglio Excel nel suo XML, senza aprirlo e senza toccare il resto (app/foglio.py, app/conti_foglio.py, 25/12/2026).

    python tests/test_foglio.py

I file di partenza li fa openpyxl, o sono scritti a mano qui sotto, lettera per lettera, per le forme che openpyxl non sa fare (prefissi, righe senza numero, formule condivise). Quelli cambiati li rilegge openpyxl,
che di foglio.py non sa niente. Niente rete, niente chiavi, e nessun file sul disco."""
import datetime
import io
import pathlib
import re
import struct
import sys
import time
import warnings
import zipfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE)]
import openpyxl  # noqa: E402
import PIL.Image  # noqa: E402
from openpyxl.chart import BarChart, LineChart, Reference  # noqa: E402
from openpyxl.comments import Comment  # noqa: E402
from openpyxl.drawing.image import Image  # noqa: E402
from openpyxl.formatting.rule import CellIsRule, FormulaRule  # noqa: E402
from openpyxl.styles import Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.workbook.defined_name import DefinedName  # noqa: E402
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402
from openpyxl.worksheet.pagebreak import Break  # noqa: E402
from openpyxl.worksheet.table import Table, TableFormula  # noqa: E402

from app import cambia_parole  # noqa: E402
from app import conti_foglio as conti  # noqa: E402
from app import foglio as F  # noqa: E402

warnings.filterwarnings("ignore", message="Workbook contains no default style")
INIZIO = time.process_time()   # non l'orologio: insieme girano altre prove
esiti = []
G = datetime.date
OGGI = datetime.date.today()


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"))


def libro(fatto, *altro) -> bytes:
    W, b = openpyxl.Workbook(), io.BytesIO()
    fatto(W, *altro)
    W.save(b)
    return b.getvalue()


def fai(dati, che="aggiungi", nome="prova.xlsx", **a):
    """(il file nuovo, il resoconto, il file riletto con le formule, coi valori)."""
    n, r = F.fai(dati, nome, {"che": che, **a})
    return n, r, openpyxl.load_workbook(io.BytesIO(n)), openpyxl.load_workbook(io.BytesIO(n), data_only=True)


def no(dati, che="aggiungi", nome="prova.xlsx", **a) -> str:
    """La frase del rifiuto; "" = non ha rifiutato."""
    try:
        F.fai(dati, nome, {"che": che, **a})
    except F.Errore as exc:
        if "non ci sono riuscito" in str(exc):   # un errore di programma, non un rifiuto
            ver(False, f"{che} {str(a)[:80]}: doveva dire di no per un motivo", repr(exc.__cause__))
        return str(exc)
    return ""


def pezzi(dati) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(dati)) as z:
        return {n: z.read(n) for n in z.namelist()}


def cambiati(a, b) -> set[str]:
    """I nomi dei pezzi diversi, in piu' o in meno."""
    a, b = pezzi(a), pezzi(b)
    return {n.rpartition("/")[2] for n in a.keys() | b.keys() if a.get(n) != b.get(n)}


def riga(s, r, c1=1, c2=None):
    return [s.cell(r, c).value for c in range(c1, (c2 or s.max_column) + 1)]


def stile(k):
    return k.number_format, k.border.left.style, k.border.bottom.style, k.fill.fgColor.rgb, k.font.b, k.font.color.rgb if k.font.color else None, k.alignment.horizontal


def elementi(dati, pezzo) -> list[str]:
    """I figli della radice di un pezzo, in ordine."""
    from xml.etree import ElementTree
    return [e.tag.rpartition("}")[2] for e in ElementTree.fromstring(pezzi(dati)[pezzo])]


SCHEMA = """sheetPr dimension sheetViews sheetFormatPr cols sheetData sheetCalcPr sheetProtection protectedRanges scenarios autoFilter sortState dataConsolidate customSheetViews mergeCells phoneticPr conditionalFormatting dataValidations
hyperlinks printOptions pageMargins pageSetup headerFooter rowBreaks colBreaks customProperties cellWatches ignoredErrors smartTags drawing legacyDrawing legacyDrawingHF picture oleObjects controls webPublishItems tableParts extLst""".split()
SCHEMA_LIBRO = "fileVersion fileSharing workbookPr workbookProtection bookViews sheets functionGroups externalReferences definedNames calcPr oleSize customWorkbookViews pivotCaches webPublishing extLst".split()


def in_regola(dati) -> bool:
    """Gli elementi dei fogli e del libro sono nell'ordine dello schema: fuori posto, Excel dice che il file e' rovinato."""
    for n in pezzi(dati):
        schema = SCHEMA if n.startswith("xl/worksheets/sheet") else SCHEMA_LIBRO if n == "xl/workbook.xml" else None
        if schema and (posti := [schema.index(e) for e in elementi(dati, n)]) != sorted(posti):
            return False
    return True


# ================================================================== un foglio come ne fanno le persone

SOTTILE = Border(*[Side("thin")] * 4)
EURO = '#,##0.00 "€"'


def spese(W, vuote=0, totale=True, righe=(("Conad", 45.9), ("Lidl", 12), ("Verdolini", 118))):
    """Un titolo unito sopra, i nomi alla riga 3, bordi, date, euro, l'IVA che si calcola, i totali; e un altro foglio che lo guarda."""
    s = W.active
    s.title = "Spese"
    s["A1"], s["A1"].font = "Spese di dicembre", Font(b=True)
    s.merge_cells("A1:E1")
    for c, n in enumerate(("Data", "Negozio", "Importo", "IVA", "Pagato"), 1):
        s.cell(3, c, n).font = Font(b=True)
    for i, (n, v) in enumerate(righe):
        r = 4 + i
        for c, x in enumerate((G(2026, 12, 1 + i), n, v, f"=C{r}*0.22", "no"), 1):
            k = s.cell(r, c, x)
            k.border = SOTTILE
            k.number_format = {1: "dd/mm/yyyy", 3: EURO, 4: EURO}.get(c, "General")
        s.row_dimensions[r].height = 21
    n = 3 + len(righe)
    if totale:
        r = n + 1 + vuote
        s.cell(r, 1, "Totale").font = Font(b=True)
        s.cell(r, 3, f"=SUM(C4:C{n})").number_format = EURO
        s.cell(r, 4, f"=SUM(D4:D{n})").number_format = EURO
        q = W.create_sheet("Riepilogo")
        q["A1"], q["B1"], q["B2"], q["B3"] = "Totale spese", f"=Spese!C{r}", f"=SUM(Spese!C4:C{n})*2", '=COUNTIF(Spese!B:B,"Conad")'


SPESE = F.riempi_conti(libro(spese))

# ---- i conti di un file appena fatto
v = openpyxl.load_workbook(io.BytesIO(SPESE), data_only=True)
ver([round(v["Spese"][k].value, 6) for k in ("D4", "D6", "C7", "D7")] == [10.098, 25.96, 175.9, 38.698] and [k.value for k, in v["Riepilogo"]["B1:B3"]] == [175.9, 351.8, 1], "riempi_conti: le formule di openpyxl ricevono il loro risultato",
    [riga(s, r) for s in v for r in range(1, s.max_row + 1)])
ver(F.riempi_conti(SPESE) == SPESE and F.riempi_conti(b"ciao") == b"ciao" and F.riempi_conti(b"") == b"", "la seconda volta non cambia niente, e quello che non e' un foglio torna com'era")
ver([k.value for r in openpyxl.load_workbook(io.BytesIO(SPESE))["Spese"] for k in r] == [k.value for r in openpyxl.load_workbook(io.BytesIO(libro(spese)))["Spese"] for k in r], "le formule restano quelle")

# ---- come lo racconta
t = F.racconta(SPESE, "Spese.xlsx")
ver(all(x in t for x in ("Foglio «Spese»", "alla riga 3", "A «Data»", "C «Importo»", "3 righe di dati, dalla 4 alla 6", "Negozio: Verdolini", "si calcola da sola D (=C6*0.22)", "totali alla riga 7", "Foglio «Riepilogo»")) and len(t) <= 1500, "racconta: colonne con la lettera, righe, l'ultima, i totali", t)


def mesi(W, quanti):
    for i in range(quanti):
        s = W.create_sheet(f"Mese numero {i}")
        for r in (["Data", "Negozio", "Importo", "Categoria", "Note"], [G(2026, 1, 1), "Conad", 12.5, "casa", "una nota lunga " * 9], [G(2026, 1, 2), "Coop", 3, "casa", None]):
            s.append(r)
    W.remove(W.worksheets[0])


t = F.racconta(libro(mesi, 30), "a.xlsx")
ver(len(t) <= 1500 and "Mese numero 0»: nomi delle colonne" in t and "le stesse colonne di «Mese numero 0»" in t and "Mese numero 29" in t, "trenta fogli stanno in 1.500 lettere, e i nomi ci sono tutti", t)
ver("Importo: 3" in F.racconta(libro(mesi, 30), "a.xlsx", "mese numero 7") and "Mese numero 0" not in F.racconta(libro(mesi, 3), "a.xlsx", "Mese numero 2"), "un foglio solo, se lo si dice")

# ================================================================== aggiungere una riga prima dei totali

n, r, w, v = fai(SPESE, righe=[["25/12/2026", "Supermercato", "45,90", None, "sì"]])
s, t = w["Spese"], v["Spese"]
ver(r["foglio"] == "Spese" and r["righe"] == [7] and r["prima"] == [] and r["dopo"] == ["Data: 25/12/2026 | Negozio: Supermercato | Importo: 45,90 € | IVA: 10,10 € | Pagato: sì"], "la riga nuova va dopo l'ultima e prima dei totali", r)
ver(r["colonne"] == ["Data", "Negozio", "Importo", "IVA", "Pagato"] and r["da_rifare"] == 0, "il resoconto dice le colonne", r)
ver(riga(s, 7) == [datetime.datetime(2026, 12, 25), "Supermercato", 45.9, "=C7*0.22", "sì"] and round(t["D7"].value, 6) == 10.098, "una data vera, un numero vero, e l'IVA che si calcola da sola", riga(s, 7))
ver([stile(k) for k in s[7]] == [stile(k) for k in s[6]] and s.row_dimensions[7].height == 21, "bordi, formati e altezza della riga sopra")
ver(riga(s, 8)[:4] == ["Totale", None, "=SUM(C4:C7)", "=SUM(D4:D7)"] and t["C8"].value == 221.8 and s["A8"].font.b, "i totali scendono, e le somme comprendono la riga nuova", riga(s, 8))
ver([w["Riepilogo"][k].value for k in ("B1", "B2", "B3")] == ["=Spese!C8", "=SUM(Spese!C4:C7)*2", '=COUNTIF(Spese!B:B,"Conad")'] and [v["Riepilogo"][k].value for k in ("B1", "B2", "B3")] == [221.8, 443.6, 1], "le formule degli altri fogli la seguono")
ver(r["conti"][0] == ["C8", "175,90 €", "221,80 €"] and ["Riepilogo!B2", "351,8", "443,6"] in r["conti"] and not any(c[0] == "Riepilogo!B3" for c in r["conti"]), "conti: solo quelli cambiati, com'erano e come sono", r["conti"])
ver(cambiati(SPESE, n) == {"sheet1.xml", "sheet2.xml"}, "tutti gli altri pezzi del file sono uguali byte per byte", cambiati(SPESE, n))
righe_di = lambda d: re.findall(rb"<row\b.*?</row>", pezzi(d)["xl/worksheets/sheet1.xml"], re.S)  # noqa: E731
ver(righe_di(n)[:5] == righe_di(SPESE)[:5], "le righe non toccate restano lettera per lettera")
ver(str(s.merged_cells) == "A1:E1" and in_regola(n), "il titolo unito resta unito, e gli elementi sono nell'ordine dello schema", (s.merged_cells, elementi(n, "xl/worksheets/sheet1.xml")))
ver(b'fullCalcOnLoad="1"' in pezzi(n)["xl/workbook.xml"], "Excel rifa' i conti appena lo apre")
ver(zipfile.ZipFile(io.BytesIO(n)).testzip() is None and [i.filename for i in zipfile.ZipFile(io.BytesIO(n)).infolist()] == [i.filename for i in zipfile.ZipFile(io.BytesIO(SPESE)).infolist()], "lo zip e' sano, coi pezzi nello stesso ordine")

for nome, dette in (("un dizionario", [{"negozio": "Coop", "IMPORTO": "€ 20", "data": "25/12/2026"}]), ("i valori in fila, senza quello che si calcola", [["25/12/2026", "Coop", "20,00", ""]]), ("un testo col punto e virgola", "25/12/2026; Coop; 20"), ("un testo con le stanghette", ["| 25-12-26 | Coop | 20 euro |"]),
                    ("un testo coi tab", "2026-12-25\tCoop\t20"), ("una riga sola senza la sua lista", ["25 dicembre 2026", "Coop", 20]), ("coi nomi delle colonne in cima", [["Data", "Negozio", "Importo", "IVA", "Pagato"], ["25/12/2026", "Coop", 20, None, None]])):
    n, r, w, v = fai(SPESE, righe=dette)
    ver(r["righe"] == [7] and riga(w["Spese"], 7) == [datetime.datetime(2026, 12, 25), "Coop", 20, "=C7*0.22", None] and v["Spese"]["C8"].value == 195.9, f"la riga detta con {nome}", r)
n, r, w, v = fai(SPESE, righe=[["23/12/2026", "Coop", 1, None, "no"], ["24/12/2026", "Lidl", 2, None, "no"], ["25/12/2026", "Conad", 3, None, "no"]])
ver(r["righe"] == [7, 8, 9] and v["Spese"]["C10"].value == 181.9 and w["Spese"]["C10"].value == "=SUM(C4:C9)" and w["Spese"]["D9"].value == "=C9*0.22" and v["Riepilogo"]["B3"].value == 2, "tre righe insieme", r)
n, r, w, v = fai(SPESE, righe=[{"Negozio": "Coop", "Importo": 5}], quale="Lidl")
ver(r["righe"] == [6] and [w["Spese"].cell(q, 2).value for q in range(4, 9)] == ["Conad", "Lidl", "Coop", "Verdolini", None] and w["Spese"]["C8"].value == "=SUM(C4:C7)" and w["Spese"]["D7"].value == "=C7*0.22", "in mezzo, dopo quella detta", r)
n, r, w, v = fai(SPESE, righe=[{"Data": "oggi", "Negozio": "Coop", "Importo": 5}])
ver(w["Spese"]["A7"].value.date() == OGGI, "«oggi»")
n, r, w, v = fai(SPESE, righe=[["25/12/2026", "Coop", 100, 22, "no"]])
ver(w["Spese"]["D7"].value == "=C7*0.22", "l'IVA fatta a mente uguale a quella della formula: resta la formula", w["Spese"]["D7"].value)
n, r, w, v = fai(SPESE, righe=[["25/12/2026", "Coop", 100, 4, "no"]])
ver(w["Spese"]["D7"].value == 4 and v["Spese"]["D8"].value == 42.698, "un'IVA diversa: vale quella detta", w["Spese"]["D7"].value)
for a, parole in (({"righe": [["Coop", "25/12/2026", 5]]}, ("ordine", "Data, Negozio, Importo")), ({"righe": [["25/12/2026", "Coop", 5, 1, "no", "x"]]}, ("6", "Data")), ({"righe": [{"Pippo": 1}]}, ("Pippo", "Data", "Negozio")), ({"righe": []}, ("righe",)), ({}, ("righe",)), ({"righe": [["", None]]}, ("righe",)),
                  ({"righe": [["31/2/2026", "Coop", 5]]}, ("31/2/2026",)), ({"righe": [["25/12/2026", "Coop", "circa 20 euro"]]}, ("Importo", "45,90")), ({"righe": [["prova", "Coop", 5]], "quale": "Esselunga"}, ("Esselunga",)), ({"righe": [["Coop"]], "foglio": "Bilancio"}, ("Bilancio", "Spese", "Riepilogo"))):
    e = no(SPESE, **a)
    ver(e and all(p in e for p in parole), f"rifiuta {str(a)[:70]} e dice come rifarla", e)

# ================================================================== un foglio con dentro di tutto: colonna vuota a sinistra, colori alternati, grafici, immagini, commenti, convalide, colori automatici, nomi, stampa

def figura():
    b = io.BytesIO()
    PIL.Image.new("RGB", (40, 30), "red").save(b, "PNG")
    b.seek(0)
    return Image(b)


def vendite(W):
    s = W.active
    s.title = "Vendite 2026"
    s["B2"] = "Vendite"
    for c, n in enumerate(("Data", "Cliente", "Importo €", "IVA", "Stato"), 2):
        s.cell(4, c, n).font = Font(b=True)
    for i, (n, v) in enumerate((("Rossi", 100), ("Verdi", 250.5), ("Neri", 80), ("Bianchi", 1200))):
        for c, x in enumerate((G(2026, 3, 1 + i), n, v, f"=D{5 + i}*0.22", "pagato" if i % 2 else "da pagare"), 2):
            k = s.cell(5 + i, c, x)
            k.border, k.fill = SOTTILE, PatternFill("solid", fgColor="DDEEFF" if i % 2 else "FFFFFF")
            k.number_format = {2: "dd/mm/yy", 4: '"€" #,##0.00', 5: '"€" #,##0.00'}.get(c, "General")
    s["C9"], s["D9"], s["E9"], s["C10"], s["D10"] = "Totale", "=SUM(D5:D8)", "=SUBTOTAL(9,E5:E8)", "Media", "=D9/COUNT(D5:D8)"
    s.conditional_formatting.add("D5:D8", CellIsRule(operator="greaterThan", formula=["$D$9/2"], fill=PatternFill("solid", bgColor="FF0000")))
    s.conditional_formatting.add("B5:F8", FormulaRule(formula=['$F5="pagato"'], font=Font(color="00FF00")))
    for dv, z in ((DataValidation("list", formula1='"pagato,da pagare,annullato"', showErrorMessage=True), "F5:F8"), (DataValidation("decimal", operator="between", formula1="0", formula2="100000", showErrorMessage=True), "D5:D8")):
        dv.add(z)
        s.add_data_validation(dv)
    g = BarChart()
    g.add_data(Reference(s, min_col=4, min_row=4, max_row=8), titles_from_data=True)
    g.set_categories(Reference(s, min_col=3, min_row=5, max_row=8))
    s.add_chart(g, "H4")
    g = LineChart()
    g.add_data(Reference(s, min_col=5, min_row=4, max_row=8), titles_from_data=True)
    s.add_chart(g, "B13")
    s.add_image(figura(), "B30")
    s.add_image(figura(), "H1")
    s["D6"].comment, s["D9"].comment = Comment("sconto fatto a voce", "Anna"), Comment("controllato", "Anna")
    s["C5"].hyperlink, s["C10"].hyperlink = "https://example.com/rossi", "https://example.com/media"
    s.freeze_panes, s.auto_filter.ref, s.print_area, s.print_title_rows = "A5", "B4:F8", "A1:F10", "4:4"
    s["B12"] = "Note a pie' di pagina"
    s.merge_cells("B12:F12")
    s.row_breaks.append(Break(id=11))
    s.column_dimensions["C"].width, s.row_dimensions[9].height = 25, 30
    W.defined_names["Importi"] = DefinedName("Importi", attr_text="'Vendite 2026'!$D$5:$D$8")
    W.defined_names["TotaleVendite"] = DefinedName("TotaleVendite", attr_text="'Vendite 2026'!$D$9")
    q = W.create_sheet("Riepilogo")
    for i, x in enumerate(("='Vendite 2026'!D9", "=SUM(Importi)", "=TotaleVendite*2", "=SUMIF('Vendite 2026'!F5:F8,\"pagato\",'Vendite 2026'!D5:D8)", "=VLOOKUP(\"Neri\",'Vendite 2026'!C5:D8,2,FALSE)"), 1):
        q.cell(i, 2, x)
    q.conditional_formatting.add("B1", FormulaRule(formula=["B1>'Vendite 2026'!$D$9"], font=Font(color="00FF00")))
    q["D1"] = "su"
    q["D1"].hyperlink = openpyxl.worksheet.hyperlink.Hyperlink(ref="D1", location="'Vendite 2026'!D9", display="su")


VENDITE = F.riempi_conti(libro(vendite))
regole = lambda s: {str(q.sqref): [x.formula[0] for x in q.rules] for q in s.conditional_formatting}  # noqa: E731
convalide = lambda s: {str(q.sqref) for q in s.data_validations.dataValidation}  # noqa: E731
dei_grafici = lambda d: sorted({f.decode() for n, x in pezzi(d).items() if "/charts/" in n for f in re.findall(rb"<(?:\w+:)?f>([^<]+)<", x)})  # noqa: E731


def ancore(d) -> list[int]:
    return [int(x) for x in re.findall(rb"<(?:xdr:)?row>(\d+)<", next(x for n, x in pezzi(d).items() if n.endswith("drawing1.xml")))]


def note(d) -> tuple[list[str], list[int]]:
    """(dove dicono di stare i commenti, le righe dei loro disegni)."""
    p = pezzi(d)
    return re.findall(r'<comment ref="(\w+)"', p["xl/comments/comment1.xml"].decode()), [int(x) for x in re.findall(rb"Row>(\d+)<", p["xl/drawings/commentsDrawing1.vml"])]


n, r, w, v = fai(VENDITE, righe=[["12/03/2026", "Verdolini", "300", None, "Pagato"]])
s, q, vs, vq = w["Vendite 2026"], w["Riepilogo"], v["Vendite 2026"], v["Riepilogo"]
ver(r["righe"] == [9] and riga(s, 9, 2, 6) == [datetime.datetime(2026, 3, 12), "Verdolini", 300, "=D9*0.22", "pagato"], "aggiungi: con una colonna vuota a sinistra, e «Pagato» scritto come le altre voci dell'elenco", riga(s, 9))
ver([stile(k) for k in s[9][1:6]] == [stile(k) for k in s[7][1:6]] != [stile(k) for k in s[8][1:6]] and s.row_dimensions[10].height == 30 and s.row_dimensions[9].height is None, "righe a colori alternati: quello di due righe sopra; l'altezza del totale va col totale")
ver(riga(s, 10, 3, 5) == ["Totale", "=SUM(D5:D9)", "=SUBTOTAL(9,E5:E9)"] and s["D11"].value == "=D10/COUNT(D5:D9)" and vs["D11"].value == 386.1, "somma, subtotale e media comprendono la riga nuova")
ver(regole(s) == {"D5:D9": ["$D$10/2"], "B5:F9": ['$F5="pagato"']} and regole(q) == {"B1": ["B1>'Vendite 2026'!$D$10"]}, "le formattazioni condizionali si allungano, e le loro formule seguono (anche da un altro foglio)", regole(s))
ver(convalide(s) == {"F5:F9", "D5:D9"} and s.auto_filter.ref == "B4:F9", "convalide e filtro si allungano", convalide(s))
ver(dei_grafici(n) == ["'Vendite 2026'!$C$5:$C$9", "'Vendite 2026'!$D$5:$D$9", "'Vendite 2026'!$E$5:$E$9", "'Vendite 2026'!D4", "'Vendite 2026'!E4"], "i grafici prendono la riga nuova", dei_grafici(n))
ver({k: x.attr_text for k, x in w.defined_names.items()} == {"Importi": "'Vendite 2026'!$D$5:$D$9", "TotaleVendite": "'Vendite 2026'!$D$10"} and s.print_area == "'Vendite 2026'!$A$1:$F$11" and s.print_title_rows == "$4:$4", "nomi e area di stampa", (s.print_area, s.print_title_rows))
ver([a - b for a, b in zip(ancore(n), ancore(VENDITE))] == [int(x >= 8) for x in ancore(VENDITE)] and 1 in [a - b for a, b in zip(ancore(n), ancore(VENDITE))], "le immagini e i grafici piu' in basso scendono, quelli in alto no", (ancore(VENDITE), ancore(n)))
ver(note(VENDITE) == (["D6", "D9"], [5, 8]) and note(n) == (["D6", "D10"], [5, 9]), "i commenti seguono la loro casella, col loro disegno", note(n))
ver({c.coordinate: c.hyperlink.target for x in s for c in x if c.hyperlink} == {"C5": "https://example.com/rossi", "C11": "https://example.com/media"} and q["D1"].hyperlink.location == "'Vendite 2026'!D10", "i collegamenti pure, anche quelli che portano a una casella", q["D1"].hyperlink.location)
ver(str(s.merged_cells) == "B13:F13" and [b.id for b in s.row_breaks.brk] == [12] and s.freeze_panes == "A5" and s.column_dimensions["C"].width == 25, "unioni, interruzioni di pagina, riquadri bloccati, larghezze", (s.merged_cells, s.freeze_panes))
ver([q.cell(i, 2).value for i in range(1, 6)] == ["='Vendite 2026'!D10", "=SUM(Importi)", "=TotaleVendite*2", "=SUMIF('Vendite 2026'!F5:F9,\"pagato\",'Vendite 2026'!D5:D9)", "=VLOOKUP(\"Neri\",'Vendite 2026'!C5:D9,2,FALSE)"]
    and [vq.cell(i, 2).value for i in range(1, 6)] == [1930.5, 1930.5, 3861, 1750.5, 80], "SOMMA.SE, CERCA.VERT e i nomi, col risultato giusto", [vq.cell(i, 2).value for i in range(1, 6)])
ver(cambiati(VENDITE, n) == {"sheet1.xml", "sheet2.xml", "drawing1.xml", "comment1.xml", "commentsDrawing1.vml", "chart1.xml", "chart2.xml", "workbook.xml"} and in_regola(n), "immagini, stili, tema e tutto il resto: uguali byte per byte", cambiati(VENDITE, n))
e = no(VENDITE, righe=[["12/03/2026", "Verdolini", "300", None, "boh"]])
ver("boh" in e and "da pagare" in e and "annullato" in e, "una voce che l'elenco a discesa non ammette", e)
ver("100000" in no(VENDITE, righe=[["12/03/2026", "Verdolini", "300000", None, "pagato"]]), "un numero fuori dai limiti della convalida")

# ---- togliere una riga dallo stesso foglio
n, r, w, v = fai(VENDITE, "togli", quale="Verdi")
s, q, vs, vq = w["Vendite 2026"], w["Riepilogo"], v["Vendite 2026"], v["Riepilogo"]
ver(r["righe"] == [6] and "Cliente: Verdi" in r["prima"][0] and r["dopo"] == [] and [s.cell(i, 3).value for i in range(5, 10)] == ["Rossi", "Neri", "Bianchi", "Totale", "Media"], "togli: via quella, e le altre salgono", r)
ver(riga(s, 8, 4, 5) == ["=SUM(D5:D7)", "=SUBTOTAL(9,E5:E7)"] and vs["D8"].value == 1380 and [vq.cell(i, 2).value for i in range(1, 6)] == [1380, 1380, 2760, 1200, 80] and s["E6"].value == "=D6*0.22", "le somme si accorciano")
ver(regole(s) == {"D5:D7": ["$D$8/2"], "B5:F7": ['$F5="pagato"']} and convalide(s) == {"F5:F7", "D5:D7"} and s.auto_filter.ref == "B4:F7" and s.print_area == "'Vendite 2026'!$A$1:$F$9" and "'Vendite 2026'!$D$5:$D$7" in dei_grafici(n), "e con loro colori, convalide, filtro, stampa, grafici")
ver(note(n) == (["D8"], [7]) and str(s.merged_cells) == "B11:F11" and [b.id for b in s.row_breaks.brk] == [10] and in_regola(n), "il commento della riga tolta va via, l'altro sale", note(n))

# ---- l'ordine
n, r, w, v = fai(VENDITE, "ordina", colonna="importo")
s = w["Vendite 2026"]
ver([s.cell(i, 3).value for i in range(5, 11)] == ["Neri", "Rossi", "Verdi", "Bianchi", "Totale", "Media"] and [s.cell(i, 5).value for i in range(5, 9)] == [f"=D{i}*0.22" for i in range(5, 9)] and v["Vendite 2026"]["E8"].value == 264, "ordina: le righe intere, coi loro conti; i nomi e i totali fermi")
ver([k.fill.fgColor.rgb for k in s["C"][4:8]] == [k.fill.fgColor.rgb for k in openpyxl.load_workbook(io.BytesIO(VENDITE))["Vendite 2026"]["C"][4:8]], "le righe una chiara e una scura restano una chiara e una scura")
ver(note(n) == (["D7", "D9"], [6, 8]) and s["C6"].hyperlink.target == "https://example.com/rossi" and not s["C5"].hyperlink and r["conti"] == [] and v["Riepilogo"]["B4"].value == 1450.5, "commenti e collegamenti vanno con la loro riga; i totali non cambiano", (note(n), r["conti"]))
ver(cambiati(VENDITE, n) == {"sheet1.xml", "comment1.xml", "commentsDrawing1.vml"}, "il resto e' uguale byte per byte", cambiati(VENDITE, n))

# ---- una colonna nuova
n, r, w, v = fai(VENDITE, "colonna", nome_colonna="Lordo", valore="=[Importo]+[IVA]")
s, vs = w["Vendite 2026"], v["Vendite 2026"]
ver([s.cell(i, 7).value for i in range(4, 12)] == ["Lordo", *(f"=D{i}+E{i}" for i in range(5, 9)), "=SUBTOTAL(9,G5:G8)", None, None] and vs["G6"].value == 305.61 and vs["G9"].value == 1989.21, "colonna: il conto coi nomi delle colonne, riga per riga, e il suo totale", [s.cell(i, 7).value for i in range(4, 12)])
ver(all(stile(s.cell(i, 7))[1:] == stile(s.cell(i, 6))[1:] and s.cell(i, 7).number_format == '"€" #,##0.00' for i in range(5, 9)) and s["G4"].font.b and s.auto_filter.ref == "B4:G8" and s.print_area == "'Vendite 2026'!$A$1:$G$10", "coi bordi della colonna accanto, il formato degli euro, e dentro al filtro e alla stampa", (s.auto_filter.ref, s.print_area))
ver(cambiati(VENDITE, n) == {"sheet1.xml", "styles.xml", "workbook.xml"} and in_regola(n) and all(stile(a) == stile(b) and a.value == b.value for x in openpyxl.load_workbook(io.BytesIO(VENDITE))["Vendite 2026"] for a in x if (b := s[a.coordinate])), "le altre caselle sono come prima, valore e aspetto")

# ================================================================== le tabelle di Excel (Inserisci, Tabella)

def ordini(W, totali=True):
    s = W.active
    s.title = "Ordini"
    s.append(["Data", "Cliente", "Importo", "IVA"])
    for i, (n, v) in enumerate((("Rossi", 100), ("Verdi", 250.5), ("Neri", 80))):
        s.append([G(2026, 3, 1 + i), n, v, "=Ordini[[#This Row],[Importo]]*0.22"])
        s.cell(2 + i, 1).number_format = "dd/mm/yyyy"
    if totali:
        s.append(["Totale", None, "=SUBTOTAL(109,Ordini[Importo])", "=SUBTOTAL(109,Ordini[IVA])"])
    t = Table(displayName="Ordini", ref="A1:D5" if totali else "A1:D4")
    t._initialise_columns()
    for c, n in zip(t.tableColumns, ("Data", "Cliente", "Importo", "IVA")):
        c.name = n
    t.tableColumns[3].calculatedColumnFormula = TableFormula(attr_text="Ordini[[#This Row],[Importo]]*0.22")
    if totali:
        t.totalsRowCount, t.tableColumns[0].totalsRowLabel, t.autoFilter.ref = 1, "Totale", "A1:D4"
        t.tableColumns[2].totalsRowFunction = t.tableColumns[3].totalsRowFunction = "sum"
    s.add_table(t)
    q = W.create_sheet("Conti")
    q["A1"], q["A2"], q["A3"] = "=SUM(Ordini[Importo])", "=Ordini[[#Totals],[IVA]]" if totali else "=COUNTA(Ordini[Cliente])", "=SUM(Ordini!C2:C4)"


ORDINI, SENZA_TOTALI = F.riempi_conti(libro(ordini)), F.riempi_conti(libro(ordini, False))
oggetto = lambda d: pezzi(d)["xl/tables/table1.xml"].decode()  # noqa: E731
conti_fuori = lambda x: [k.value for k, in x["Conti"]["A1:A3"]]  # noqa: E731

n, r, w, v = fai(ORDINI, righe=[["4/3/2026", "Verdolini", "1.000,50"], {"Cliente": "Anna", "Importo": 10}])
t = w["Ordini"].tables["Ordini"]
ver(t.ref == "A1:D7" and t.autoFilter.ref == "A1:D6" and riga(w["Ordini"], 5) == [datetime.datetime(2026, 3, 4), "Verdolini", 1000.5, "=Ordini[[#This Row],[Importo]]*0.22"] and riga(w["Ordini"], 7)[2] == "=SUBTOTAL(109,Ordini[Importo])",
    "tabella di Excel: le righe entrano prima del totale, e la sua zona e il suo filtro si allungano", (t.ref, t.autoFilter.ref, riga(w["Ordini"], 5)))
ver(conti_fuori(v) == [1441, 317.02, 1441] and v["Ordini"]["C7"].value == 1441, "chi la guarda per nome («Ordini[Importo]», «[#Totals]») ha il conto nuovo", conti_fuori(v))
n, r, w, v = fai(SENZA_TOTALI, righe=[["4/3/2026", "Verdolini", "1.000,50"]])
ver(w["Ordini"].tables["Ordini"].ref == "A1:D5" and conti_fuori(v) == [1431, 4, 1431] and cambiati(SENZA_TOTALI, n) == {"sheet1.xml", "sheet2.xml", "table1.xml"}, "senza la riga dei totali si allunga e basta", conti_fuori(v))
n, r, w, v = fai(ORDINI, "togli", quale="Verdi")
ver(w["Ordini"].tables["Ordini"].ref == "A1:D4" and conti_fuori(v) == [180, 39.6, 180] and conti_fuori(w)[2] == "=SUM(Ordini!C2:C3)", "togliendo una riga si accorcia", conti_fuori(v))
ver("Ordini" in no(SENZA_TOTALI, "togli", quale="i", tutte=True) or no(SENZA_TOTALI, "togli", quale=["Rossi", "Verdi", "Neri"]), "una tabella non resta mai senza righe")
n, r, w, v = fai(ORDINI, "colonna", nome_colonna="Lordo #1", valore="=[Importo]+[IVA]")
x = oggetto(n)
ver('ref="A1:E5"' in x and '<autoFilter ref="A1:E4"/>' in x and 'count="5"' in x and '<tableColumn id="5" name="Lordo #1" totalsRowFunction="sum"><calculatedColumnFormula>Ordini[[#This Row],[Importo]]+Ordini[[#This Row],[IVA]]</calculatedColumnFormula></tableColumn></tableColumns>' in x,
    "la colonna nuova e' anche nella tabella, col suo conto e il suo totale", x)
ver(w["Ordini"]["E2"].value == "=Ordini[[#This Row],[Importo]]+Ordini[[#This Row],[IVA]]" and w["Ordini"]["E5"].value == "=SUBTOTAL(109,Ordini[Lordo '#1])" and v["Ordini"]["E5"].value == 525.21 and v["Ordini"]["E3"].value == 305.61, "e i conti usano i nomi, come li scrive Excel", w["Ordini"]["E5"].value)
n, r, w, v = fai(ORDINI, "ordina", colonna="Importo", al_contrario=True)
ver([w["Ordini"].cell(i, 2).value for i in range(1, 6)] == ["Cliente", "Verdi", "Rossi", "Neri", None] and v["Ordini"]["D2"].value == 55.11 and w["Ordini"].tables["Ordini"].ref == "A1:D5" and cambiati(ORDINI, n) == {"sheet1.xml"}, "in ordine dal piu' grande", [w["Ordini"].cell(i, 2).value for i in range(1, 6)])
n, r, w, v = fai(ORDINI, "scrivi", casella="C1", valore="Prezzo netto")
ver('name="Prezzo netto"' in oggetto(n) and "Ordini[[#This Row],[Prezzo netto]]*0.22" in oggetto(n) and conti_fuori(w)[0] == "=SUM(Ordini[Prezzo netto])" and w["Ordini"]["D2"].value == "=Ordini[[#This Row],[Prezzo netto]]*0.22" and conti_fuori(v) == [430.5, 94.71, 430.5],
    "cambiare il nome di una colonna: cambia anche nella tabella e in tutti i conti che la chiamano", conti_fuori(w))
ver("c'e' gia' una colonna" in no(ORDINI, "scrivi", casella="C1", valore="cliente") and "vuoto" in no(ORDINI, "scrivi", casella="C1", valore=""), "due colonne con lo stesso nome, o senza nome, no")

# ================================================================== scritti a mano: le forme che si trovano nei file veri

STILI = """<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.00\\ &quot;€&quot;"/></numFmts><fonts count="2"><font><sz val="11"/></font><font><b/><sz val="11"/></font></fonts>
<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/><xf numFmtId="14" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>
<dxfs count="1"><dxf><numFmt numFmtId="164" formatCode="yyyy"/></dxf></dxfs></styleSheet>"""
UFFICIO, PACCO = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", "http://schemas.openxmlformats.org/package/2006"
CASA = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
TIPI = {"sheets/": "worksheet+xml", "sharedStrings": "sharedStrings+xml", "styles": "styles+xml", "calcChain": "calcChain+xml", "pivotTables/": "pivotTable+xml", "pivotCacheDefinition": "pivotCacheDefinition+xml", "tables/": "table+xml"}


def a_mano(foglio, testi=None, stili=STILI, nel_libro="", prima_dei_fogli="", altri=(), legami=(), nomi=("Foglio1",), codifica="utf-8", altri_fogli=()) -> bytes:
    """Un .xlsx scritto a mano: «foglio» e' l'XML del primo foglio; «altri»: {nome del pezzo: testo}; «legami»: quelli del primo foglio, [(id, tipo, bersaglio)]."""
    altri, b = dict(altri), io.BytesIO()
    fogli = {f"xl/worksheets/sheet{i}.xml": x for i, x in enumerate((foglio, *altri_fogli), 1)}
    if testi is not None:
        altri["xl/sharedStrings.xml"] = testi
    if stili:
        altri["xl/styles.xml"] = stili
    del_libro = [(f"rId{i}", "worksheet", f"worksheets/sheet{i}.xml") for i in range(1, len(fogli) + 1)] + [(f"rId{50 + i}", n.rpartition("/")[2][:-4].rstrip("0123456789"), n[3:]) for i, n in enumerate(altri) if n.count("/") == 1 or "pivotCache" in n]
    legame = lambda q: f'<Relationships xmlns="{PACCO}/relationships">' + "".join(f'<Relationship Id="{i}" Type="{UFFICIO}/{t}" Target="{d}"/>' for i, t, d in q) + "</Relationships>"  # noqa: E731
    tipi = "".join(f'<Override PartName="/{n}" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.{t}"/>' for n in (*fogli, *altri) for k, t in TIPI.items() if k in n)
    tutto = {"[Content_Types].xml": f'<Types xmlns="{PACCO}/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             f'<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>{tipi}</Types>', "_rels/.rels": legame([("rId1", "officeDocument", "xl/workbook.xml")]),
             "xl/workbook.xml": f'<workbook xmlns="{CASA}" xmlns:r="{UFFICIO}">{prima_dei_fogli}<sheets>' + "".join(f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(nomi, 1)) + f"</sheets>{nel_libro}</workbook>",
             "xl/_rels/workbook.xml.rels": legame(del_libro), **fogli, **({"xl/worksheets/_rels/sheet1.xml.rels": legame(legami)} if legami else {}), **altri}
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n, x in tutto.items():
            z.writestr(n, x.encode(codifica) if n in fogli else x if isinstance(x, bytes) else x.encode())
    return b.getvalue()


def primo(d) -> str:
    """L'XML del primo foglio."""
    x = pezzi(d)["xl/worksheets/sheet1.xml"]
    return x.decode("utf-16" if x[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")


testi = lambda *tt, p="": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<{p}sst xmlns{":" + p[:-1] if p else ""}="{CASA}" count="{len(tt)}" uniqueCount="{len(tt)}">' + "".join(f"<{p}si><{p}t>{t}</{p}t></{p}si>" for t in tt) + f"</{p}sst>"  # noqa: E731

# ---- con un prefisso davanti a tutto, i testi in un pezzo loro, e la catena dei conti
CON_PREFISSO = a_mano(f"""<?xml version="1.0" encoding="utf-8"?><x:worksheet xmlns:x="{CASA}"><x:dimension ref="A1:C4"/><x:sheetData><x:row r="1" spans="1:3"><x:c r="A1" s="1" t="s"><x:v>0</x:v></x:c><x:c r="B1" s="1" t="s"><x:v>1</x:v></x:c><x:c r="C1" s="1" t="s"><x:v>2</x:v></x:c></x:row>
<x:row r="2"><x:c r="A2" t="s"><x:v>3</x:v></x:c><x:c r="B2" s="3"><x:v>10</x:v></x:c><x:c r="C2" s="3"><x:f>B2*2</x:f><x:v>20</x:v></x:c></x:row><x:row r="3"><x:c r="A3" t="s"><x:v>4</x:v></x:c><x:c r="B3" s="3"><x:v>5.5</x:v></x:c><x:c r="C3" s="3"><x:f>B3*2</x:f><x:v>11</x:v></x:c></x:row>
<x:row r="4"><x:c r="A4" t="s"><x:v>5</x:v></x:c><x:c r="B4" s="3"><x:f>SUM(B2:B3)</x:f><x:v>15.5</x:v></x:c><x:c r="C4" s="3"/></x:row></x:sheetData></x:worksheet>""",
                      testi("Voce", "Prezzo", "Doppio", "pane", "latte", "Totale"), altri={"xl/calcChain.xml": f'<calcChain xmlns="{CASA}"><c r="B4" i="1"/><c r="C2"/><c r="C3"/></calcChain>'})
n, r, w, v = fai(CON_PREFISSO, righe=[["uova", "3,20"], ["pane", 1]])
s, p = w["Foglio1"], pezzi(n)
ver(riga(s, 4) == ["uova", 3.2, "=B4*2"] and riga(s, 5) == ["pane", 1, "=B5*2"] and riga(s, 6)[:2] == ["Totale", "=SUM(B2:B5)"] and v["Foglio1"]["B6"].value == 19.7 and "<x:row" in primo(n) and "<row" not in primo(n), "prefissi: <x:row> resta <x:row>", primo(n)[-900:])
ver("xl/calcChain.xml" not in p and b"calcChain" not in p["[Content_Types].xml"] + p["xl/_rels/workbook.xml.rels"] and "calcChain.xml" in pezzi(CON_PREFISSO)["xl/_rels/workbook.xml.rels"].decode(), "la catena dei conti va via, con le sue righe nei tipi e nei legami")
ver(p["xl/sharedStrings.xml"].decode().count("<si>") == 7 and 'count="8" uniqueCount="7"' in p["xl/sharedStrings.xml"].decode() and p["xl/sharedStrings.xml"].decode().endswith("<si><t>uova</t></si></sst>") and p["xl/sharedStrings.xml"].startswith(b"<?xml"), "i testi nuovi in fondo al loro elenco, e quelli che c'erano gia' si riusano", p["xl/sharedStrings.xml"].decode()[-300:])
ver('<x:row r="2"><x:c r="A2" t="s"><x:v>3</x:v></x:c><x:c r="B2" s="3"><x:v>10</x:v></x:c><x:c r="C2" s="3"><x:f>B2*2</x:f><x:v>20</x:v></x:c></x:row>' in primo(n) and '<x:dimension ref="A1:C6"/>' in primo(n), "le righe di prima sono uguali lettera per lettera, e la zona scritta in cima e' quella giusta")
ver(re.search(rb'</sheets><calcPr fullCalcOnLoad="1"/></workbook>', p["xl/workbook.xml"]) is not None and in_regola(n), "«rifai i conti» va nel punto giusto del libro", p["xl/workbook.xml"][-200:])

# ---- righe e caselle senza il loro numero, apici singoli, <row/> vuote, caselle con solo lo stile
SENZA_NUMERI = a_mano(f"""<worksheet xmlns='{CASA}'><sheetData><row><c t='inlineStr'><is><t>Voce</t></is></c><c t='inlineStr'><is><t>Prezzo</t></is></c></row><row><c t='inlineStr'><is><t>pane</t></is></c><c s='3'><v>10</v></c></row>
<row><c t='inlineStr'><is><t>latte</t></is></c><c s='3'><v>5.5</v></c></row><row/><row><c t='inlineStr'><is><t>Totale</t></is></c><c s='3'><f>SUM(B2:B3)</f><v>15.5</v></c><c s='1'/></row></sheetData></worksheet>""")
n, r, w, v = fai(SENZA_NUMERI, righe=[["uova", 1]])
s = w["Foglio1"]
ver(r["righe"] == [4] and [riga(s, i, 1, 2) for i in range(1, 7)] == [["Voce", "Prezzo"], ["pane", 10], ["latte", 5.5], ["uova", 1], [None, None], ["Totale", "=SUM(B2:B4)"]] and v["Foglio1"]["B6"].value == 16.5 and s["C6"].font.b, "righe e caselle senza il loro numero: ognuna resta al suo posto", (r, [riga(s, i) for i in range(1, 7)]))
n, r, w, v = fai(SENZA_NUMERI, "togli", quale="pane")
ver([riga(w["Foglio1"], i, 1, 2) for i in range(1, 5)] == [["Voce", "Prezzo"], ["latte", 5.5], [None, None], ["Totale", "=SUM(B2:B2)"]], "e anche togliendone una", [riga(w["Foglio1"], i, 1, 2) for i in range(1, 5)])

# ---- formule condivise e matrici
CONDIVISE = a_mano(f"""<worksheet xmlns="{CASA}"><sheetData><row r="1"><c r="A1" t="str"><v>Voce</v></c><c r="B1" t="str"><v>Prezzo</v></c><c r="C1" t="str"><v>Doppio</v></c><c r="D1" t="str"><v>Fin qui</v></c></row>""" + "".join(
    f'<row r="{i}"><c r="A{i}" t="str"><v>voce {i}</v></c><c r="B{i}"><v>{i}</v></c><c r="C{i}"><f t="shared" ' + ('ref="C2:C5" si="0">B2*2</f>' if i == 2 else 'si="0"/>') + f'<v>{i * 2}</v></c><c r="D{i}"><f t="shared" ' + ('ref="D2:D5" si="1">SUM(B$2:B2)</f>' if i == 2 else 'si="1"/>')
    + f"<v>{sum(range(2, i + 1))}</v></c></row>" for i in range(2, 6)) + "</sheetData></worksheet>")
n, r, w, v = fai(CONDIVISE, righe=[["voce 6", 6]])
ver(riga(w["Foglio1"], 6) == ["voce 6", 6, "=B6*2", "=SUM(B$2:B6)"] and riga(v["Foglio1"], 6) == ["voce 6", 6, 12, 20] and primo(n).count('t="shared"') == 8, "formule condivise: la riga nuova prende la sua, scritta per intero, e le altre restano com'erano", riga(w["Foglio1"], 6))
n, r, w, v = fai(CONDIVISE, "togli", quale="voce 3")
ver([w["Foglio1"].cell(i, 3).value for i in range(2, 5)] == ["=B2*2", "=B3*2", "=B4*2"] and [w["Foglio1"].cell(i, 4).value for i in range(2, 5)] == ["=SUM(B$2:B2)", "=SUM(B$2:B3)", "=SUM(B$2:B4)"] and [v["Foglio1"].cell(i, 4).value for i in range(2, 5)] == [2, 6, 11] and "shared" not in primo(n),
    "se le righe si muovono, ognuna riprende la sua formula", [riga(w["Foglio1"], i) for i in range(2, 5)])
MATRICE = lambda ref: a_mano(f"""<worksheet xmlns="{CASA}"><sheetData><row r="1"><c r="A1" t="str"><v>Voce</v></c><c r="B1" t="str"><v>Prezzo</v></c></row><row r="2"><c r="A2" t="str"><v>pane</v></c><c r="B2"><v>1</v></c></row><row r="3"><c r="A3" t="str"><v>latte</v></c><c r="B3"><v>2</v></c></row>
<row r="4"><c r="A4" t="str"><v>Totale</v></c><c r="B4"><f>SUM(B2:B3)</f><v>3</v></c></row><row r="7"><c r="A7"><f t="array" ref="{ref}">B2:B3*2</f><v>2</v></c></row><row r="8"><c r="A8"><v>4</v></c></row></sheetData></worksheet>""")  # noqa: E731
n, r, w, v = fai(MATRICE("A7:A8"), righe=[["uova", 3]])
ver('<f t="array" ref="A8:A9">B2:B4*2</f>' in primo(n) and '<c r="A9"' in primo(n) and r["da_rifare"] == 1, "una matrice piu' in basso si sposta intera, e il suo risultato lo rifa' Excel", primo(n)[-420:])
ver("piu' caselle insieme" in no(MATRICE("A7:A8"), "scrivi", casella="A8", valore=5) and "piu' caselle insieme" in no(MATRICE("B2:B5"), righe=[["uova", 3]]), "scriverci dentro o spezzarla no", no(MATRICE("B2:B5"), righe=[["uova", 3]]))

# ---- colori e convalide di Excel 2010 (nelle estensioni), utf-16, l'inizio del file col suo segno
ESTESO = lambda codifica="utf-8": a_mano(("" if codifica == "utf-8" else f'<?xml version="1.0" encoding="{codifica[:6].strip("-").upper()}"?>') + f"""<worksheet xmlns="{CASA}" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><sheetData><row r="1"><c r="A1" t="str"><v>Voce</v></c><c r="B1" t="str"><v>Prezzo</v></c></row><row r="2"><c r="A2" t="str"><v>però</v></c><c r="B2"><v>1</v></c></row>
<row r="3"><c r="A3" t="str"><v>latte</v></c><c r="B3"><v>2</v></c></row><row r="4"><c r="A4" t="str"><v>Totale</v></c><c r="B4"><f>SUM(B2:B3)</f><v>3</v></c></row></sheetData><pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/><extLst><ext uri="{{78C0D931-6437-407d-A8EE-F0AAD7539E65}}" xmlns:x14="http://schemas.microsoft.com/office/spreadsheetml/2009/9/main">
<x14:conditionalFormattings><x14:conditionalFormatting xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main"><x14:cfRule type="expression" priority="1" id="{{1}}"><xm:f>$B2&gt;$B$4/2</xm:f></x14:cfRule><xm:sqref>A2:B3</xm:sqref></x14:conditionalFormatting></x14:conditionalFormattings></ext></extLst></worksheet>""", codifica=codifica)
n, r, w, v = fai(ESTESO(), righe=[["uova", 3]])
ver("<xm:sqref>A2:B4</xm:sqref>" in primo(n) and "<xm:f>$B2&gt;$B$5/2</xm:f>" in primo(n), "i colori automatici delle estensioni si allungano come gli altri", primo(n)[-500:])
for codifica in ("utf-16", "utf-8-sig"):
    n, r, w, v = fai(ESTESO(codifica), righe=[["perché no", 3]])
    ver(pezzi(n)["xl/worksheets/sheet1.xml"][:2] == pezzi(ESTESO(codifica))["xl/worksheets/sheet1.xml"][:2] and [w["Foglio1"].cell(i, 1).value for i in (2, 4)] == ["però", "perché no"], f"{codifica}: resta scritto cosi'", pezzi(n)["xl/worksheets/sheet1.xml"][:60])

# ---- una pivot: se e' piu' in basso nello stesso foglio non si tocca niente; se e' altrove, la sua origine si allunga
ELENCO = f"""<worksheet xmlns="{CASA}"><sheetData><row r="1"><c r="A1" t="str"><v>Voce</v></c><c r="B1" t="str"><v>Prezzo</v></c></row><row r="2"><c r="A2" t="str"><v>pane</v></c><c r="B2"><v>1</v></c></row><row r="3"><c r="A3" t="str"><v>latte</v></c><c r="B3"><v>2</v></c></row>
<row r="8"><c r="A8" t="str"><v>Etichette di riga</v></c><c r="B8" t="str"><v>Somma di Prezzo</v></c></row><row r="9"><c r="A9" t="str"><v>pane</v></c><c r="B9"><v>1</v></c></row></sheetData></worksheet>"""
PIVOT = {"xl/pivotCache/pivotCacheDefinition1.xml": f'<pivotCacheDefinition xmlns="{CASA}"><cacheSource type="worksheet"><worksheetSource ref="A1:B3" sheet="Foglio1"/></cacheSource></pivotCacheDefinition>',
         "xl/pivotTables/pivotTable1.xml": f'<pivotTableDefinition xmlns="{CASA}" name="P" cacheId="1"><location ref="A8:B10" firstHeaderRow="1" firstDataRow="1" firstDataCol="1"/></pivotTableDefinition>'}
n, r = F.fai(a_mano(re.sub(r'<row r="8">.*</row>', "", ELENCO), altri=PIVOT), "a.xlsx", {"che": "aggiungi", "righe": [["uova", 3]]})
ver(b'ref="A1:B4"' in pezzi(n)["xl/pivotCache/pivotCacheDefinition1.xml"] and "xl/pivotTables/pivotTable1.xml" in pezzi(n), "l'origine di una pivot comprende la riga nuova", pezzi(n)["xl/pivotCache/pivotCacheDefinition1.xml"])
CON_PIVOT = a_mano(ELENCO, altri=PIVOT, legami=[("rId1", "pivotTable", "../pivotTables/pivotTable1.xml")])
ver("pivot" in no(CON_PIVOT, righe=[{"Voce": "uova", "Prezzo": 3}]) and "pivot" in no(CON_PIVOT, "scrivi", casella="B9", valore=4) and not no(CON_PIVOT, "scrivi", casella="B2", valore=4), "una pivot piu' in basso nello stesso foglio non si sposta e non si cambia a mano; le altre caselle si'", (no(CON_PIVOT, righe=[{"Voce": "uova", "Prezzo": 3}]), no(CON_PIVOT, "scrivi", casella="B9", valore=4)))

# ================================================================== i valori

def rubrica(W):
    """Una colonna per ogni tipo di cosa."""
    s = W.active
    s.append(["Nome", "Telefono", "CAP", "Nato il", "Entra", "Ore", "Sconto", "Importo", "Attivo", "Scaduto", "Vuota"])
    for i in range(3):
        s.append([f"Nome {i}", f"071234567{i}", "00123", datetime.datetime(1980 + i, 5, 3), datetime.time(8 + i, 30), 7.5, 0.1, 1234.5, "sì" if i else "no", bool(i), None])
        for c, f in ((4, "dd/mm/yyyy"), (5, "h:mm"), (7, "0%"), (8, "#,##0.00")):
            s.cell(2 + i, c).number_format = f


RUBRICA = libro(rubrica)
D, ORA = datetime.datetime, datetime.time
for colonna, v, voluto, formato in (("Nome", "Anna", "Anna", None), ("Nome", "12", "12", None), ("Telefono", "0712345678", "0712345678", None), ("Telefono", "+39 333 1234567", "+39 333 1234567", None), ("Telefono", 3331234567, "3331234567", None), ("CAP", "00185", "00185", None),
                                    ("CAP", "01100", "01100", None), ("Nato il", "25/12/1990", D(1990, 12, 25), "dd/mm/yyyy"), ("Nato il", "25-12-90", D(1990, 12, 25), "dd/mm/yyyy"), ("Nato il", "1990-12-25", D(1990, 12, 25), "dd/mm/yyyy"), ("Nato il", "25 dicembre 1990", D(1990, 12, 25), "dd/mm/yyyy"),
                                    ("Nato il", G(1990, 12, 25), D(1990, 12, 25), "dd/mm/yyyy"), ("Entra", "18:30", ORA(18, 30), "h:mm"), ("Entra", "ore 9", ORA(9), "h:mm"), ("Ore", "7,25", 7.25, None), ("Sconto", "22%", 0.22, "0%"), ("Sconto", "22", 0.22, "0%"), ("Sconto", 0.22, 0.22, "0%"),
                                    ("Importo", "45,90", 45.9, "#,##0.00"), ("Importo", "€ 45,90", 45.9, "#,##0.00"), ("Importo", "45,90 €", 45.9, "#,##0.00"), ("Importo", "1.235,50", 1235.5, "#,##0.00"), ("Importo", "1.234", 1234, "#,##0.00"), ("Importo", "0,125", 0.125, "#,##0.00"), ("Importo", "0.125", 0.125, "#,##0.00"),
                                    ("Importo", -12, -12, "#,##0.00"), ("Importo", 1234.567, 1234.567, "#,##0.00"), ("Attivo", True, "sì", None), ("Scaduto", "no", False, None), ("Vuota", "25/12/2026", D(2026, 12, 25), "dd/mm/yyyy"), ("Vuota", "€ 12,50", 12.5, '#,##0.00\\ "€"'), ("Vuota", "22%", 0.22, "0%"),
                                    ("Vuota", "12", 12, "General"), ("Vuota", "18:30", ORA(18, 30), "h:mm"), ("Vuota", "00123", "00123", "General"), ("Vuota", "0712345678", "0712345678", "General"), ("Vuota", "3331234567", "3331234567", "General"), ("Vuota", "RSSMRA80A01H501U", "RSSMRA80A01H501U", "General"),
                                    ("Vuota", "IT60X0542811101000000123456", "IT60X0542811101000000123456", "General"), ("Vuota", "1/2", "1/2", "General"), ("Vuota", "3-4 pezzi", "3-4 pezzi", "General"), ("Vuota", "'12", "12", "General")):
    n, r = F.fai(RUBRICA, "a.xlsx", {"che": "scrivi", "quale": "Nome 2" if (colonna, v) in (("Attivo", True), ("CAP", "00123")) else "Nome 1", "colonna": colonna, "valore": v}) if (colonna, v) != ("Attivo", True) else F.fai(RUBRICA, "a.xlsx", {"che": "scrivi", "quale": "Nome 0", "colonna": colonna, "valore": v})
    k = openpyxl.load_workbook(io.BytesIO(n)).worksheets[0].cell(r["righe"][0], ["Nome", "Telefono", "CAP", "Nato il", "Entra", "Ore", "Sconto", "Importo", "Attivo", "Scaduto", "Vuota"].index(colonna) + 1)
    ver(k.value == voluto and type(k.value) is type(voluto) and (not formato or k.number_format == formato), f"«{v}» nella colonna «{colonna}»", (k.value, k.number_format))
ver("Nato il" in no(RUBRICA, "scrivi", quale="Nome 1", colonna="Nato il", valore="45,90") and "30/2/2026" in no(RUBRICA, "scrivi", quale="Nome 1", colonna="Nato il", valore="30/2/2026"), "un numero fra le date, una data che non esiste: no", (no(RUBRICA, "scrivi", quale="Nome 1", colonna="Nato il", valore="45,90"), no(RUBRICA, "scrivi", quale="Nome 1", colonna="Nato il", valore="30/2/2026")))

# ---- date dal 1904, testi con le lettere strane, spazi ai bordi, a capo
DAL_1904 = a_mano(f"""<worksheet xmlns="{CASA}"><sheetData><row r="1"><c r="A1" t="str"><v>Data</v></c><c r="B1" t="str"><v>Voce</v></c></row><row r="2"><c r="A2" s="2"><v>43000</v></c><c r="B2" t="str"><v>a</v></c></row><row r="3"><c r="A3" s="2"><v>43001</v></c><c r="B3" t="str"><v>b</v></c></row></sheetData></worksheet>""",
                  prima_dei_fogli='<workbookPr date1904="1"/>')
n, r, w, v = fai(DAL_1904, righe=[["25/12/2026", "c"]])
ver(w["Foglio1"]["A4"].value == D(2026, 12, 25) and w["Foglio1"]["A2"].value == D(2021, 9, 23) and "<v>44919</v>" in primo(n) and r["dopo"] == ["Data: 25/12/2026 | Voce: c"], "le date contate dal 1904 (i Mac di una volta)", (w["Foglio1"]["A4"].value, primo(n)[-300:], r["dopo"]))
for t in ("  spazi  ", "a & b < c > \"d\"", "riga uno\nriga due", "\u20ac \U0001f600 \u4e2d\u6587", "suono\x07 e nulla\x00"):
    voluto = t.replace("\x07", "").replace("\x00", "")
    visti = [openpyxl.load_workbook(io.BytesIO(F.fai(d, "a.xlsx", {"che": "scrivi", "casella": k, "valore": t})[0])).worksheets[0][k].value for d, k in ((RUBRICA, "A3"), (CON_PREFISSO, "A2"))]
    ver(all(x == voluto for x in visti), f"il testo {t!r}, nella casella o nel pezzo dei testi", visti)
ver("32" in no(RUBRICA, "scrivi", casella="A3", valore="a" * 40000), "un testo che in una casella non ci sta", no(RUBRICA, "scrivi", casella="A3", valore="a" * 40000))

# ================================================================== scrivere in una casella

n, r, w, v = fai(SPESE, "scrivi", quale="lidl", colonna="pagata", valore="sì")
ver(w["Spese"]["E5"].value == "sì" and r["righe"] == [5] and "Pagato: no" in r["prima"][0] and "Pagato: sì" in r["dopo"][0] and r["conti"] == [] and cambiati(SPESE, n) == {"sheet1.xml"}, "la colonna detta un po' diversa («pagata»): cambia solo quella casella", (r, cambiati(SPESE, n)))
n, r, w, v = fai(SPESE, "scrivi", quale="Lidl", colonna="importo", valore="20,00 euro")
ver(w["Spese"]["C5"].value == 20 and v["Spese"]["C7"].value == 183.9 and v["Spese"]["D5"].value == 4.4 and [c[0] for c in r["conti"]] == ["C7", "D7", "Riepilogo!B1", "Riepilogo!B2", "D5"], "cambiato un importo, si rifanno i conti che lo guardano: prima i totali", r["conti"])
n, r, w, v = fai(SPESE, "scrivi", casella="B4", valore="")
ver(w["Spese"]["B4"].value is None and stile(w["Spese"]["B4"]) == stile(w["Spese"]["B5"]) and v["Riepilogo"]["B3"].value == 0, "svuotare: resta il suo aspetto", v["Riepilogo"]["B3"].value)
n, r, w, v = fai(SPESE, "scrivi", quale=["Conad", "Lidl"], colonna="Pagato", valore="sì")
ver(r["righe"] == [4, 5] and [w["Spese"][f"E{i}"].value for i in (4, 5, 6)] == ["sì", "sì", "no"], "due righe insieme", r)
n, r, w, v = fai(SPESE, "scrivi", quale="no", colonna="Pagato", valore="sì", tutte=True)
ver(r["righe"] == [4, 5, 6], "«tutte»", r)
n, r, w, v = fai(SPESE, "scrivi", quale="riga 5", colonna="D", valore="=C5*0,10")
ver(w["Spese"]["D5"].value == "=C5*0.10" and v["Spese"]["D5"].value == 1.2 and stile(w["Spese"]["D5"]) == stile(w["Spese"]["D4"]), "una formula al posto di un'altra, scritta all'italiana, con la lettera della colonna", w["Spese"]["D5"].value)
n, r, w, v = fai(SPESE, "scrivi", casella="Riepilogo!B4", foglio="Riepilogo", valore="=SOMMA.SE(Spese!B4:B6;\"Conad\";Spese!C4:C6)")
ver(w["Riepilogo"]["B4"].value == '=SUMIF(Spese!B4:B6,"Conad",Spese!C4:C6)' and v["Riepilogo"]["B4"].value == 45.9 and r["foglio"] == "Riepilogo", "una formula italiana diventa quella che va nel file", w["Riepilogo"]["B4"].value)
for a, parole in (({"quale": "Lidl", "colonna": "IVA", "valore": 5}, ("formula", "=C5*0.22", "C5")), ({"quale": "no", "colonna": "Importo", "valore": 5}, ("3 righe", "riga 4", "riga 6", "tutte")), ({"quale": "Verdini", "colonna": "Importo", "valore": 5}, ("Verdini", "Verdolini")), ({"quale": "Lidl", "colonna": "Quantità", "valore": 5}, ("Quantità", "«Importo»")),
                  ({"quale": "Lidl", "colonna": "Importo", "valore": "=PIPPO(2)"}, ("PIPPO",)), ({"quale": "Lidl", "colonna": "Importo", "valore": "=SOMMA(C4:C6"}, ("C4:C6",)), ({"quale": "Lidl", "colonna": "Importo", "valore": "=Bilancio!A1"}, ("Bilancio", "Spese")), ({"quale": "Lidl", "colonna": "Importo", "valore": "=SOMMA(C4:C7)"}, ("C",)),
                  ({"quale": "Lidl", "colonna": "Importo"}, ("valore",)), ({"casella": "ZZZ9", "valore": 1}, ("ZZZ9", "B7")), ({"casella": "XFE9", "valore": 1}, ("XFE9",)), ({"casella": "C7", "valore": 5}, ("formula", "SUM(C4:C6)"))):
    e = no(SPESE, "scrivi", **a)
    ver(e and all(p in e for p in parole), f"scrivi {str(a)[:80]}: no, e dice perche'", e)
try:
    F.fai(SPESE, "a.xlsx", {"che": "scrivi", "quale": "Lidl", "colonna": "Pagato", "valore": "no"})
    ver(False, "c'era gia' scritto quello")
except F.GiaCosi as exc:
    ver(isinstance(exc, F.Errore) and isinstance(exc, cambia_parole.GiaCosi) and "«no»" in str(exc), "c'era gia' scritto quello: GiaCosi, che e' anche quello di cambia_parole", exc)


def _ditte(wb):
    for q in (["Ditta", "Prezzo finito", "Scadenza"], ["Pontelungo", 1551, "31/03/2027"], ["Acquachiara", 1620, "31/03/2027"]):
        wb.active.append(q)
con_testata = fai(libro(_ditte), righe=[["ditta", "prezzo_finito", "scadenza"], ["Tre Querce", 1859, "15/03/2027"]])[3].worksheets[0]
ver([x[0].value for x in con_testata.iter_rows(min_row=2)] == ["Pontelungo", "Acquachiara", "Tre Querce"], "la testata rimandata insieme alle righe non diventa una riga", [x[0].value for x in con_testata.iter_rows()])
ver("aggiungi" in no(libro(rubrica), "scrivi", casella="A5", valore="Nome 3"), "sotto all'ultima riga: e' una riga nuova, si aggiunge", no(libro(rubrica), "scrivi", casella="A5", valore="Nome 3"))


def contatti(W):
    s = W.active
    for r in (["Nome", "Email"], ["Verdolini", "verdolini@example.com"], ["Bianchi", "bianchi@example.com"], ["Neri", "scrivigli"]):
        s.append(r)
    s["B2"].hyperlink, s["B3"].hyperlink, s["B4"].hyperlink = "mailto:verdolini@example.com", "mailto:bianchi@example.com", "mailto:neri@example.com"
    s["B2"].value, s["B3"].value, s["B4"].value = "verdolini@example.com", "bianchi@example.com", "scrivigli"


collegati = lambda w: {c.coordinate: c.hyperlink.target for x in w.worksheets[0] for c in x if c.hyperlink}  # noqa: E731
ver(collegati(fai(libro(contatti), "scrivi", quale="Verdolini", colonna="Email", valore="anna@example.org")[2]) == {"B2": "mailto:anna@example.org", "B3": "mailto:bianchi@example.com", "B4": "mailto:neri@example.com"}
    and collegati(fai(libro(contatti), "scrivi", quale=["Bianchi", "Neri"], colonna="Email", valore="da chiedere")[2]) == {"B2": "mailto:verdolini@example.com", "B4": "mailto:neri@example.com"},
    "un'email su cui si clicca: cambiata la scritta, il clic non porta piu' a quella vecchia", [collegati(fai(libro(contatti), "scrivi", quale=q, colonna="Email", valore=e)[2]) for q, e in (("Verdolini", "anna@example.org"), (["Bianchi", "Neri"], "da chiedere"))])

# ================================================================== togliere, una colonna nuova, l'ordine

n, r, w, v = fai(SPESE, "togli", quale="Conad")
ver([w["Spese"].cell(i, 2).value for i in range(4, 7)] == ["Lidl", "Verdolini", None] and w["Spese"]["C6"].value == "=SUM(C4:C5)" and [k.value for k, in v["Riepilogo"]["B1:B3"]] == [130, 260, 0], "togli la prima riga dei dati", (r, [k.value for k, in v["Riepilogo"]["B1:B3"]]))
n, r, w, v = fai(SPESE, "togli", quale=[4, "Verdolini"])
ver(r["righe"] == [4, 6] and w["Spese"]["B4"].value == "Lidl" and v["Spese"]["C5"].value == 12 and len(r["prima"]) == 2, "due righe lontane fra loro", r)
for a, parole in (({"quale": "Totale", "foglio": "Spese"}, ("riga 7",)), ({"quale": "Negozio"}, ("riga 3",)), ({"quale": "no"}, ("3 righe",)), ({"quale": "riga 7", "foglio": "Spese"}, ("Riepilogo",)), ({}, ("quale",))):
    e = no(SPESE, "togli", **a)
    ver(e and all(p in e for p in parole), f"togli {a}: no", e)


def a_catena(W):
    s = W.active
    for r in (["Voce", "Entrata", "Saldo"], ["a", 10, "=B2"], ["b", 5, "=C2+B3"], ["c", 7, "=C3+B4"]):
        s.append(r)


CATENA = F.riempi_conti(libro(a_catena))
for come, formule, saldi in (({"che": "togli", "quale": "b"}, ["=B2", "=C2+B3"], [10, 17]), ({"che": "togli", "quale": "c"}, ["=B2", "=C2+B3"], [10, 15]), ({"che": "togli", "quale": "a"}, ["=B2", "=C2+B3"], [5, 12]), ({"che": "togli", "quale": ["a", "b"]}, ["=B2"], [7]),
                             ({"che": "ordina", "colonna": "Entrata"}, ["=B2", "=C2+B3", "=C3+B4"], [5, 12, 22])):   # fino al 31/12 non si poteva: «lo romperebbe». Adesso il saldo resta del posto, e si rifa' (1/1/2027)
    _n, r, w, v = fai(CATENA, come["che"], **{k: x for k, x in come.items() if k != "che"})
    s, q = w.active, v.active
    ver([s.cell(i, 3).value for i in range(2, 2 + len(formule))] == formule and [q.cell(i, 3).value for i in range(2, 2 + len(saldi))] == saldi and s.cell(2 + len(formule), 3).value is None, f"un saldo che guarda la riga di sopra, {come}", ([[x.value for x in y] for y in s.iter_rows()], [[x.value for x in y] for y in q.iter_rows()]))


def cassa(W):
    s = W.active
    s.title = "Cassa"
    for r in (["Data", "Voce", "Entrate", "Uscite", "Saldo"], ["1/10", "inizio", None, None, 100], ["3/10", "a", 10, None, "=E2+C3-D3"], ["5/10", "b", None, 5, "=E3+C4-D4"], ["7/10", "c", 7, None, "=E4+C5-D5"], [], [None, "Totale", "=SUM(C2:C5)", "=SUM(D2:D5)"], [None, "In cassa", None, None, "=E5"], [None, "Saldo al 31/12/2026", None, None, "=E5"]):
        s.append(r)


CASSA = F.riempi_conti(libro(cassa))
for quale, saldi, tot in (("b", [100, 110, 117], [17, 0]), ("c", [100, 110, 105], [10, 5]), (["a", "c"], [100, 95], [0, 5])):
    _n, r, w, v = fai(CASSA, "togli", quale=quale)
    q = [[x.value for x in y] for y in v["Cassa"].iter_rows(min_row=2)]
    ver([x[4] for x in q[:len(saldi)]] == saldi and next(x for x in q if x[1] == "In cassa")[4] == saldi[-1] and next(x for x in q if x[1] == "Totale")[2:4] == tot, f"cassa, via {quale}: saldo, totali e «in cassa» tornano", q)
ver("E3" in no(CASSA, "togli", quale="inizio"), "la riga da cui parte il saldo non si toglie", no(CASSA, "togli", quale="inizio"))
_n, r, w, v = fai(CASSA, "aggiungi", righe=[["9/10", "d", 3, None]])
q = {x[1].value: x[4].value for x in v["Cassa"].iter_rows(min_row=2)}
ver(q["In cassa"] == 115 and q["Saldo al 31/12/2026"] == 112 and q["d"] == 115, "una riga in piu': «in cassa» e' il saldo nuovo, quello di una data resta il suo", q)
n, r, w, v = fai(CATENA, righe=[["d", 1]])
ver(w.worksheets[0]["C5"].value == "=C4+B5" and v.worksheets[0]["C5"].value == 23, "aggiungere invece lo continua")

n, r, w, v = fai(SPESE, "colonna", nome_colonna="Note", valori=["a mano", "", "da rivedere"])
ver([w["Spese"].cell(i, 6).value for i in range(3, 8)] == ["Note", "a mano", None, "da rivedere", None] and w["Spese"]["F5"].border.left.style == "thin" and r["righe"] == [4, 5, 6], "colonna coi valori in fila", [w["Spese"].cell(i, 6).value for i in range(3, 8)])
n, r, w, v = fai(SPESE, "colonna", nome_colonna="Sconto", valore="1,50 €")
ver([w["Spese"].cell(i, 6).value for i in range(3, 8)] == ["Sconto", 1.5, 1.5, 1.5, "=SUM(F4:F6)"] and v["Spese"]["F7"].value == 4.5 and "€" in w["Spese"]["F4"].number_format, "un importo uguale per tutte, col suo totale", ([w["Spese"].cell(i, 6).value for i in range(3, 8)], w["Spese"]["F4"].number_format))
for a, parole in (({"valore": 1}, ("nome_colonna",)), ({"nome_colonna": "importo", "valore": 1}, ("c'e' gia'",)), ({"nome_colonna": "X", "valori": [1]}, ("3", "1")), ({"nome_colonna": "X", "valore": "=[Prezzo]*2"}, ("Prezzo", "Importo"))):
    e = no(SPESE, "colonna", **a)
    ver(e and all(p in e for p in parole), f"colonna {a}: no", e)


def misti(W):
    s = W.active
    s.append(["Cosa", "Quanto"])
    for x in (("file 10", 3), ("File 2", None), ("èlite", D(2026, 1, 5)), ("zeta", "testo"), (None, -1), ("alfa", 3)):
        s.append(x)


n, r, w, v = fai(libro(misti), "ordina", colonna="Cosa")
ver([k.value for k, in w.worksheets[0]["A2:A7"]] == ["alfa", "èlite", "File 2", "file 10", "zeta", None], "ordine naturale: «2» prima di «10», accenti e maiuscole non contano, le vuote in fondo", [k.value for k, in w.worksheets[0]["A2:A7"]])
n, r, w, v = fai(libro(misti), "ordina", colonna="Quanto")
ver([k.value for k, in w.worksheets[0]["B2:B7"]] == [-1, 3, 3, D(2026, 1, 5), "testo", None] and [k.value for k, in w.worksheets[0]["A3:A4"]] == ["file 10", "alfa"] and w.worksheets[0]["B5"].number_format == "yyyy-mm-dd h:mm:ss", "numeri, date, testi; a pari merito resta l'ordine di prima; ognuna col suo formato", [k.value for k, in w.worksheets[0]["B2:B7"]])
n, r, w, v = fai(libro(misti), "ordina", colonna="Quanto", al_contrario=True)
ver([k.value for k, in w.worksheets[0]["B2:B7"]][:5] == ["testo", D(2026, 1, 5), 3, 3, -1] and w.worksheets[0]["B7"].value is None, "al contrario, ma le vuote sempre in fondo", [k.value for k, in w.worksheets[0]["B2:B7"]])
try:
    F.fai(n, "a.xlsx", {"che": "ordina", "colonna": "Quanto", "al_contrario": True})
    ver(False, "era gia' in ordine")
except F.GiaCosi as exc:
    ver("ordine" in str(exc), "era gia' in ordine", exc)


def rovinabile(W, che):
    """Un foglio dove cambiare l'ordine attaccherebbe qualcosa alla riga sbagliata."""
    misti(W)
    s = W.active
    if che == "unite":
        s.merge_cells("A3:A4")
    elif che == "colore di una riga sola":
        s.conditional_formatting.add("A3:B3", CellIsRule(operator="greaterThan", formula=["1"], font=Font(b=True)))
    elif che == "convalida di una riga sola":
        dv = DataValidation("list", formula1='"a,b"')
        dv.add("A3")
        s.add_data_validation(dv)
    elif che == "riga nascosta":
        s.row_dimensions[4].hidden = True
    elif che == "immagine":
        s.add_image(figura(), "B4")
    elif che == "nota accanto":
        s["C4"] = None
        s["D4"] = "da richiamare"
    elif che == "formula di fuori":
        s["D10"] = "=B3*2"


for che in ("unite", "colore di una riga sola", "convalida di una riga sola", "riga nascosta", "immagine", "nota accanto", "formula di fuori"):
    e = no(libro(rovinabile, che), "ordina", colonna="Cosa")
    ver(e, f"ordina: {che}, no", e)

# ---- mettere in ordine senza rovinare i conti (1/1/2027, il settimo ricontrollo)

def registro(W, primo="=1000+C2-D2", giorni=(1, 5, 9, 12, 20), poi=None, righe=None):
    """Una cassa di gennaio, col saldo riga per riga, i totali alla 8 e alla 9."""
    s = W.active
    s.title = "Cassa"
    s.append(["Data", "Voce", "Entrate", "Uscite", "Saldo"])
    for i, (g, (v, e, u)) in enumerate(zip(giorni, righe or (("Riporto", None, None), ("Quote", 100, None), ("Luce", None, 30), ("Lotteria", 50, None), ("Gas", None, 45))), 2):
        s.append([G(2027, 1, g), v, e, u, primo if i == 2 else f"=E{i - 1}+C{i}-D{i}"])
        s.cell(i, 1).number_format = "dd/mm/yyyy"
    for r in ([], [None, "Totale", "=SUM(C2:C6)", "=SUM(D2:D6)"], [None, "In cassa", None, None, "=E6"]):
        s.append(r)
    W.create_sheet("Prima")["B1"] = 1250
    if poi:
        poi(W, s)


def scheda(W, nome, righe):
    f = W.create_sheet(nome)
    for r in righe:
        f.append(r)


def reg(**a) -> bytes:
    return F.riempi_conti(libro(lambda W: registro(W, **a)))


def valori(dati, foglio="Cassa"):
    return [[c.value for c in r] for r in openpyxl.load_workbook(io.BytesIO(dati), data_only=True)[foglio].iter_rows()]


for inizio in ("=1000+250", "=Prima!B1", "=ROUND(1250,0)", "=1250+C2"):   # «=1000+250» non conta il movimento della sua riga: e' come un saldo scritto a mano
    in_piu = F.fai(reg(primo=inizio), "a.xlsx", {"che": "aggiungi", "righe": [["31/12/2026", "Tombola", None, 200]]})[0]
    e = no(in_piu, "ordina", colonna="Data")
    ver("«Saldo»" in e and "riga 2" in e and valori(in_piu)[9][4] == valori(in_piu)[6][4] == 1125, f"il primo saldo e' «{inizio}»: quella riga resta la prima, e i 200 euro si contano", (e, valori(in_piu)))
    ver("«Saldo»" in no(in_piu, "ordina", colonna="Data", al_contrario=True), f"nemmeno dal piu' nuovo («{inizio}»)")
    ver("E3" in no(reg(primo=inizio), "togli", quale="Riporto"), f"e non si toglie: sotto, le 100 euro delle quote non le conterebbe nessuno («{inizio}»)", no(reg(primo=inizio), "togli", quale="Riporto"))
in_piu = F.fai(reg(primo="=1000+250"), "a.xlsx", {"che": "aggiungi", "righe": [["6/1/2027", "Tombola", None, 200]]})[0]
t = valori(F.fai(in_piu, "a.xlsx", {"che": "ordina", "colonna": "Data"})[0])
ver([q[1] for q in t[1:7]] == ["Riporto", "Quote", "Tombola", "Luce", "Lotteria", "Gas"] and [q[4] for q in t[1:7]] == [1250, 1350, 1150, 1120, 1170, 1125] and t[9][4] == 1125, "se la prima resta la prima, le altre si ordinano", t)
in_piu = F.fai(reg(), "a.xlsx", {"che": "aggiungi", "righe": [["31/12/2026", "Tombola", None, 200]]})[0]
t = valori(F.fai(in_piu, "a.xlsx", {"che": "ordina", "colonna": "Data"})[0])
ver([q[4] for q in t[1:7]] == [800, 800, 900, 870, 920, 875] and t[9][4] == 875, "«=1000+C2-D2» invece conta anche la sua riga: la spesa puo' andare li'", t)

MISTI = (1, 20, 5, 12, 9)   # da mettere in ordine
for chi, guarda in (("Novembre", "=Cassa!E4"), ("Saldo a meta' mese", "=Cassa!E4+Prima!B1"), ("Il quarto", "=INDEX(Cassa!E2:E6,4)"), ("Alla cieca", '=INDIRECT("Cassa!E4")'), ("Tre piu' giu'", "=OFFSET(Cassa!E1,3,0)"), ("Le prime tre", "=MIN(Cassa!E2:E4)")):
    e = no(reg(giorni=MISTI, poi=lambda W, s: scheda(W, "Mesi", [[chi, guarda]])), "ordina", colonna="Data")
    ver("Mesi!B1" in e, f"un altro foglio guarda una riga precisa del saldo ({guarda}): non si ordina, e si dice chi", e)
e = no(reg(giorni=MISTI, poi=lambda W, s: (s.append([None, "Saldo a fine ottobre", None, None, "=E5"]))), "ordina", colonna="Data")
ver("E10" in e and "«Saldo a fine ottobre»" in e, "nemmeno se lo guarda una casella sotto alla tabella", e)
e = no(reg(giorni=MISTI, poi=lambda W, s: W.defined_names.add(DefinedName("SaldoNovembre", attr_text="Cassa!$E$4"))), "ordina", colonna="Data")
ver("SaldoNovembre" in e, "ne' un nome dato a quella casella", e)


def in_un_grafico(W, s):
    g = LineChart()
    g.add_data(Reference(s, min_col=5, min_row=2, max_row=4))
    s.add_chart(g, "H2")


e = no(reg(giorni=MISTI, poi=in_un_grafico), "ordina", colonna="Data")
ver("grafico" in e, "ne' un grafico delle prime tre righe", e)
buono = reg(giorni=(1, 5, 20, 9, 12), poi=lambda W, s: scheda(W, "Mesi", (["Dopo le quote", "=Cassa!E3"], ["Adesso", "=Cassa!E6"], ["Il piu' basso", "=MIN(Cassa!E2:E6)"], ["Coperto", '=IF(B3<1060,"no","si")'], ["Da sopra", "=Cassa!E2+Cassa!C8-Cassa!D8"])))
t = valori(F.fai(buono, "a.xlsx", {"che": "ordina", "colonna": "Data"})[0], "Mesi")
ver([q[1] for q in t] == [1100, 1075, 1000, "no", 1075], "chi guarda l'ultimo saldo, tutta la colonna, o una riga che resta dov'era non da' fastidio", t)

# «=SE(E6<0;…)» teneva scritto il risultato che aveva prima di spostarsi
ROSSO = reg(primo="=C2-D2", giorni=(1, 20, 5, 9, 12), righe=(("Apre", 40, None), ("Gas", None, 90), ("Quote", 100, None), ("Luce", None, 30), ("Lotteria", 50, None)),
            poi=lambda W, s: [s.cell(i, c).__setattr__("value", v.format(r=i) if i > 1 else n) for i in range(1, 7) for c, v, n in ((6, '=IF(E{r}<0,"IN ROSSO","ok")', "Avviso"), (7, '=IF(F{r}="ok",0,1)', "Quante"), (8, "=ROW()-1", "Riga"), (9, '=H{r}&"/2027"', "Sigla"), (10, "=C{r}*2", "Doppio"))])
ver([q[5] for q in valori(ROSSO)[1:6]] == ["ok", "IN ROSSO", "ok", "ok", "ok"], "com'era", valori(ROSSO))
t = valori(F.fai(ROSSO, "a.xlsx", {"che": "ordina", "colonna": "Data"})[0])
ver([q[4:10] for q in t[1:6]] == [[40, "ok", 0, None, None, 80], [140, "ok", 0, None, None, 200], [110, "ok", 0, None, None, 0], [160, "ok", 0, None, None, 100], [70, "ok", 0, None, None, 0]], "dopo aver ordinato, chi guarda il saldo della sua riga ha il risultato nuovo, e chi guarda lui pure; quelli che non sappiamo fare restano vuoti, e li fa Excel", t)

# L'ultimo saldo, guardato da un altro foglio
CHI_GUARDA = (["Mese", "Saldo a fine mese"], ["Dicembre", "=Cassa!E4"], ["Gennaio", "=Cassa!E6"], ["Adesso", "=Cassa!E6"], ["Saldo al 31/01/2027", "=Cassa!E6"], ["Saldo al 20/01/2027", "=Cassa!E6"], ["Riporto 2027", "=Cassa!E6*2"], ["A fine mese", "=Cassa!E6"])
ALTRO = reg(poi=lambda W, s: (scheda(W, "Mesi", CHI_GUARDA), [s.cell(2, c).__setattr__("value", v) for c, v in ((8, "Adesso"), (9, "=E6"))]))
for quando, guardano in ((["25/1/2027"], [4, 7, 7, 7, 6, 7, 6]), (["2/2/2027"], [4, 6, 7, 6, 6, 7, 6]), (["25/1/2027", "2/2/2027"], [4, 7, 8, 7, 6, 8, 6]), (["10/1/2027"], [4, 7, 7, 7, 7, 7, 6]), (["boh"], [4, 6, 7, 6, 6, 6, 6])):
    _n, r, w, v = fai(ALTRO, "aggiungi", righe=[[g, "Carta", None, 5] for g in quando])
    f, q = [int(re.search(r"E(\d+)", k.value)[1]) for k, in w["Mesi"]["B2:B8"]], v["Mesi"]
    ver(f == guardano and q["B4"].value == 1075 - 5 * len(quando) == v["Cassa"]["I2"].value and q["B2"].value == 1070, f"una spesa del {' e del '.join(quando)}: ogni saldo arriva fin dove dice il suo nome", (f, [k.value for k, in q["B2:B8"]], v["Cassa"]["I2"].value))
SERIE = reg(poi=lambda W, s: scheda(W, "Serie", (["uno", "=Cassa!E4"], ["due", "=Cassa!E6"])))
ver(fai(SERIE, "aggiungi", righe=[["25/1/2027", "Carta", None, 5]])[2]["Serie"]["B2"].value == "=Cassa!E6", "una fila di saldi senza il nome del mese non si tocca")

# «Mettila dopo la luce»: i soldi di una riga in mezzo li conta quella sotto
for inizio, saldi in (("=1000+C2-D2", 1000), ("=1000+250", 1250)):
    for quale, dove in (("Luce", 3), ("Riporto", 1), ("Gas", 5)):
        _n, r, w, v = fai(reg(primo=inizio), "aggiungi", quale=quale, righe=[["10/1/2027", "Pane", None, 20], ["10/1/2027", "Latte", 5, None]])
        t, giusti = [[c.value for c in q] for q in v["Cassa"].iter_rows(min_row=2)], [saldi]
        for q in t[1:7]:
            giusti.append(giusti[-1] + (q[2] or 0) - (q[3] or 0))
        ver([q[1] for q in t[dove:dove + 2]] == ["Pane", "Latte"] and [q[4] for q in t[:7]] == giusti and t[9][4] == giusti[-1] == saldi + 60, f"due righe dopo «{quale}», col primo saldo «{inizio}»: si contano", (t, giusti))
DI_MESE = reg(giorni=(1, 5, 9, 12, 20), poi=lambda W, s: (scheda(W, "Mesi", (["Saldo al 10/1/2027", "=Cassa!E4"], ["Dopo la luce", "=Cassa!E4"], ["In cassa", "=Cassa!E6"])), s.__setitem__("A4", G(2027, 1, 9))))
_n, r, w, v = fai(DI_MESE, "aggiungi", foglio="Cassa", quale="Luce", righe=[["10/1/2027", "Pane", None, 20]])
ver([k.value for k, in w["Mesi"]["B1:B3"]] == ["=Cassa!E5", "=Cassa!E4", "=Cassa!E7"] and [k.value for k, in v["Mesi"]["B1:B3"]] == [1050, 1070, 1055], "e il saldo a quella data la conta", [[k.value for k, in q["Mesi"]["B1:B3"]] for q in (w, v)])

# Le righe che stanno li' per il posto che hanno
IN_FILA = [["Data", "Cosa", "Importo"], *([G(2026, 12, g), f"cosa {g}", g] for g in (3, 9, 18, 27, 20))]
con_date = lambda *rr: foglio_con([IN_FILA[0], *rr])  # noqa: E731


def foglio_con(righe, poi=None):
    def fatto(W):
        for r in righe:
            W.active.append(r)
        for k, in W.active["A2:A20"]:
            k.number_format = "dd/mm/yyyy"
        if poi:
            poi(W.active)
    return libro(fatto)


DEL_3, DEL_9, DEL_18, DEL_27, DEL_20 = IN_FILA[1:]
for nome, dati, parola in (("una riga senza data", con_date(DEL_3, [None, "anche questa", 1], DEL_9, DEL_18, DEL_27, DEL_20), "anche questa"), ("il nome del mese", con_date([None, "DICEMBRE", None], DEL_3, DEL_9, DEL_18, DEL_27, DEL_20), "DICEMBRE"),
                           ("l'anno", con_date(DEL_3, DEL_9, ["ANNO 2027"], DEL_18, DEL_27, DEL_20), "ANNO 2027"), ("un titolo scritto in grande", con_date(DEL_3, DEL_9, [None, "SPESE DELLA FESTA"], DEL_18, DEL_27, DEL_20), "SPESE DELLA FESTA"), ("una riga vuota fra un mese e l'altro", con_date(DEL_3, DEL_9, DEL_18, [], DEL_27, [G(2026, 12, 29), "x", 1], [G(2026, 12, 5), "y", 2]), "riga 5")):
    e = no(dati, "ordina", colonna="Data")
    ver(parola in e and len(e) > 60, f"{nome}: l'elenco non si scombina, e si dice perche'", e)
ver("GENNAIO" in no(con_date(["GENNAIO"], DEL_18, DEL_3, ["FEBBRAIO"], DEL_27, DEL_9), "ordina", colonna="Importo"), "i titoli contano qualunque sia la colonna")
t = valori(F.fai(foglio_con([["Mese", "Spesa", "Note"], ["Marzo", 5, "x"], ["Gennaio", 7, "y"], ["Febbraio"]]), "a.xlsx", {"che": "ordina", "colonna": "Mese"})[0], "Sheet")
ver([q[0] for q in t[1:4]] == ["Gennaio", "Febbraio", "Marzo"], "un mese senza la sua spesa non e' un titolo", t)
t = valori(F.fai(foglio_con([["Scadenza", "Cosa", "Nota"], [G(2026, 12, 3), "a", 1], [None, "b", 2], [G(2026, 12, 9), "c", 3], [G(2026, 12, 18), "d", 4], [G(2026, 12, 5), "e", 5]]), "a.xlsx", {"che": "ordina", "colonna": "Scadenza"})[0], "Sheet")
ver([q[1] for q in t[1:6]] == ["a", "e", "c", "d", "b"], "chi non ha una scadenza invece va in fondo, come sempre", t)
t = valori(F.fai(con_date(DEL_27, [None, "senza", 1], DEL_3, DEL_18, DEL_9), "a.xlsx", {"che": "ordina", "colonna": "Data"})[0], "Sheet")
ver([q[1] for q in t[1:6]] == ["cosa 3", "cosa 9", "cosa 18", "cosa 27", "senza"], "e in un elenco che non era in ordine pure", t)

# ================================================================== «2 euro in piu'», «il 10% in meno», «tranne quelle senza glutine»

def foglio_di(*righe, dove=(1, 1), poi=None):
    """Un foglio con quelle righe, a partire da quella casella."""
    def fatto(W):
        s = W.active
        for i, q in enumerate(righe):
            for j, v in enumerate(q):
                if v is not None:
                    s.cell(dove[0] + i, dove[1] + j).value = v
        if poi:
            poi(s)
    return libro(fatto)


def vesti(s, zona, **k):
    for q in s[zona]:
        for c in q:
            for nome, x in k.items():
                setattr(c, nome, x)


def torte(W, formato='#,##0.00 "€"'):
    s = W.active
    s.title = "Listino"
    s.append(["Torta", "Pezzatura", "Prezzo", "Con IVA", "Note", "Telefono"])
    for i, (n, p, v, x) in enumerate((("Sacher", "intera", 22, None), ("Sacher", "fetta", 3.5, None), ("Torta di carote (Senza Glutine)", "intera", 25.5, None), ("Millefoglie", "intera", 24, "su ordinazione"),
                                      ("Crostata", "intera", 18.9, "senza glutine, da freezer"), ("Crostata", "fetta", 2.8, None), ("Tiramisù", "intera", None, None), ("Cassata", "intera", "da chiedere", None))):
        s.append([n, p, v, f"=C{i + 2}*1.1" if type(v) in (int, float) else None, x, f"071234567{i}"])
        s.cell(i + 2, 3).number_format = formato
    s.append(["Totale", None, "=SUM(C2:C9)"])


TORTE = F.riempi_conti(libro(torte))
INTERE = {"quale": "intera", "tutte": True, "colonna": "Prezzo"}
prezzi = lambda w: [w["Listino"].cell(i, 3).value for i in range(2, 10)]  # noqa: E731
n, r, w, v = fai(TORTE, "scrivi", **INTERE, valore="+2", tranne=["senza glutine", "tiramisu", "Cassata"])
ver(prezzi(w) == [24, 3.5, 25.5, 26, 18.9, 2.8, None, "da chiedere"] and r["righe"] == [2, 5] and r["cambi"] == [[2, "22,00 €", "24,00 €"], [5, "24,00 €", "26,00 €"]] and v["Listino"]["C10"].value == 100.7 and r["conti"][0] == ["C10", "96,7", "100,7"], "le intere costano 2 euro in piu', tranne quelle senza glutine", (prezzi(w), r))
ver(r["lasciate"]["quante"] == 4 and r["lasciate"]["righe"] == [4, 6, 8, 9] and "Senza Glutine" in r["lasciate"]["quali"][0] and r["lasciate"]["non_trovate"] == [], "e dice quali ha lasciato com'erano", r["lasciate"])
ver(all(stile(w["Listino"].cell(i, 3)) == stile(openpyxl.load_workbook(io.BytesIO(TORTE))["Listino"].cell(i, 3)) for i in range(2, 11)) and cambiati(TORTE, n) == {"sheet1.xml"}, "l'aspetto resta, il resto del file non si tocca")
for detto, voluto in (("-1,50", 22.5), ("+2 €", 26), ("+2,00 euro", 26), ("€ +2", 26), ("+€ 2", 26), ("+10%", 26.4), ("-15%", 20.4), ("+3,33%", 24.8), ("x2", 48), ("*2", 48), ("× 1,5", 36), ("/3", 8), ("+ 0,5", 24.5), ("+1.000", 1024), ("−4", 20), ("+0,125", 24.125), (-5, -5), (30, 30), ("30", 30), ("30 €", 30)):
    n, r, w, v = fai(TORTE, "scrivi", quale="Millefoglie", colonna="Prezzo", valore=detto)
    ver(prezzi(w)[3] == voluto and ("cambi" in r) == (isinstance(detto, str) and detto not in ("30", "30 €")), f"24 euro, «{detto}»: {voluto}", (prezzi(w)[3], r.get("cambi")))
n, r, w, v = fai(TORTE, "scrivi", casella="C3", valore="+10%")
ver(prezzi(w)[1] == 3.85 and r["cambi"] == [[3, "3,50 €", "3,85 €"]] and "lasciate" not in r, "anche dicendo la casella", r)
for a, parole in (({**INTERE, "valore": "+2"}, ("C8 e' vuota", "in C9 c'e' un testo: «da chiedere»", "riga 9", "Non ho toccato niente", 'tranne=["riga 8", "riga 9"]')), ({"quale": "Millefoglie", "colonna": "Con IVA", "valore": "+2"}, ("in D5 c'e' un conto: =C5*1.1", "C5")), ({"quale": "Totale", "colonna": "Prezzo", "valore": "+10%"}, ("in C10 c'e' un conto: =SUM(C2:C9)",)),
                  ({"casella": "C8", "valore": "-5"}, ("C8 e' vuota", "passalo come numero")), ({"quale": "Millefoglie", "colonna": "Prezzo", "valore": "/0"}, ("zero",))):
    e = no(TORTE, "scrivi", **a)
    ver(e and all(p in e for p in parole), f"scrivi {str(a)[:90]}: no, e dice dove e che cosa c'e'", e)
for v0, voluto in (("+393331234567", "+393331234567"), ("+39 333 1234567", "+39 333 1234567"), ("+39", "+39")):
    n, r, w, v = fai(TORTE, "scrivi", quale="Millefoglie", colonna="Telefono", valore=v0)
    ver(w["Listino"]["F5"].value == voluto and "cambi" not in r, f"«{v0}» fra i telefoni resta un testo", w["Listino"]["F5"].value)


def altri_numeri(W):
    s = W.active
    s.append(["Cosa", "Pezzi", "Costo", "Sconto", "Giorno", "Misura"])
    s.append(["a", 15, 10, 0.1, datetime.datetime(2026, 1, 5), 1.2345])
    s.append(["b", 7, 9.99, 0.22, datetime.datetime(2026, 1, 6), 2.5])
    for i in (2, 3):
        for c, f in ((2, "0"), (3, "#,##0"), (4, "0%"), (5, "dd/mm/yyyy"), (6, "0.0")):
            s.cell(i, c).number_format = f


ALTRI = libro(altri_numeri)
for a, voluto, detto in ((("B", "+10%"), [17, 8], "pezzi interi: restano interi"), (("Costo", "+10%"), [11, 10.99], "denaro senza centesimi in vista: si arrotonda ai centesimi, non agli euro"), (("Misura", "+10%"), [1.358, 2.8], "mai meno decimali di quelli che c'erano"), (("Sconto", "+1"), [0.11, 0.23], "uno sconto del 10% piu' 1 e' l'11%")):
    n, r, w, v = fai(ALTRI, "scrivi", quale=["a", "b"], colonna=a[0], valore=a[1])
    ver([k.value for k, in w.worksheets[0][f"{r['conti'] and 'Z' or {'B': 'B', 'Costo': 'C', 'Misura': 'F', 'Sconto': 'D'}[a[0]]}2:{ {'B': 'B', 'Costo': 'C', 'Misura': 'F', 'Sconto': 'D'}[a[0]]}3"]] == voluto, detto, (r["cambi"], r["dopo"]))
ver(fai(ALTRI, "scrivi", quale="b", colonna="Costo", valore="+10%")[1]["cambi"] == [[3, "9,99", "10,99"]], "i numeri raccontati sono quelli veri, non quelli arrotondati dalla casella («10»)", fai(ALTRI, "scrivi", quale="b", colonna="Costo", valore="+10%")[1]["cambi"])
ver("data" in no(ALTRI, "scrivi", quale="a", colonna="Giorno", valore="+2") and "due cose" in no(ALTRI, "scrivi", quale="a", colonna="Sconto", valore="+10%") and "soldi" in no(ALTRI, "scrivi", quale="a", colonna="Sconto", valore="+2 €"), "una data, il dieci per cento di una percentuale, euro su una percentuale: no",
    (no(ALTRI, "scrivi", quale="a", colonna="Giorno", valore="+2"), no(ALTRI, "scrivi", quale="a", colonna="Sconto", valore="+10%")))

n, r, w, v = fai(TORTE, "scrivi", tutte=True, tranne="SENZA GLUTINE; tiramisù; cassate", colonna="Prezzo", valore="+10%")
ver(prezzi(w) == [24.2, 3.85, 25.5, 26.4, 18.9, 3.08, None, "da chiedere"] and r["righe"] == [2, 3, 5, 7], "tutte le righe meno quelle; anche dette in una frase sola", (prezzi(w), r["lasciate"]))
n, r, w, v = fai(TORTE, "scrivi", quale="intera", tranne=["Sacher", "crostate", "carote", "riga 8", "cassata"], colonna="Prezzo", valore=30)
ver(prezzi(w)[3] == 30 and r["righe"] == [5] and r["lasciate"]["quante"] == 5, "al plurale, coi numeri delle righe, e con un valore da scrivere", r)
n, r, w, v = fai(TORTE, "scrivi", quale="fetta", tutte=True, tranne=["vegane", "crostata"], colonna="Prezzo", valore="+1")
ver(r["righe"] == [3] and r["lasciate"]["non_trovate"] == ["vegane"], "una parola che non c'e' da nessuna parte si dice", r["lasciate"])
n, r, w, v = fai(TORTE, "togli", quale="intera", tutte=True, tranne="senza glutine")
ver([w["Listino"].cell(i, 1).value for i in range(2, 7)] == ["Sacher", "Torta di carote (Senza Glutine)", "Crostata", "Crostata", "Totale"] and v["Listino"]["C6"].value == 50.7 and r["righe"] == [2, 5, 8, 9] and r["lasciate"]["righe"] == [4, 6], "«tranne» anche per togliere", r)
for a, parole in (({"tutte": True, "tranne": ["fetta", "intere"], "valore": "+1"}, ("non resta nessuna riga",)), ({"tutte": True, "tranne": "vegane", "valore": "+1"}, ("nessuna riga dice «vegane»", "tranne=")), ({"tranne": "crostata", "valore": "+1"}, ("tutte=true",)), ({"quale": "intera", "tranne": "sacher", "valore": "+1"}, ("in 5 righe", "tutte=true")),
                  ({"tutte": True, "tranne": "Note", "valore": "+1"}, ("nome della colonna E",)), ({"tutte": True, "tranne": "x " * 400, "valore": "+1"}, ("troppo lungo",)), ({"tutte": True, "tranne": "x" * 5000, "valore": "+1"}, ("troppo lungo",))):
    e = no(TORTE, "scrivi", colonna="Prezzo", **a)
    ver(e and all(p in e for p in parole), f"{str(a)[:80]}: no", e)


def a_parti(W):
    s = W.active
    for r in (["Dolce", "Prezzo"], ["Sacher", 20], ["Torte senza glutine", None], ["Caprese", 18], ["Tenerina", 17], ["Biscotti", None], ["Baci", 9]):
        s.append(r)


e = no(libro(a_parti), "scrivi", tutte=True, tranne="senza glutine", colonna="Prezzo", valore="+2")
ver("titolo" in e and all(f"riga {i}" in e for i in (3, 4, 5)) and "riga 7" not in e, "se «senza glutine» e' il titolo di un pezzo di listino, le torte li' sotto non lo dicono: si chiede", e)
ver(fai(libro(a_parti), "scrivi", tutte=True, tranne=["riga 3", "riga 4", "riga 5", "riga 6"], colonna="Prezzo", valore="+2")[1]["righe"] == [2, 7], "e coi numeri delle righe si fa")
A_PARTI = foglio_di(["Dolce", "Tipo", "Prezzo"], ["Sacher", "intera", 20], ["Senza glutine", "Tipo", "Prezzo"], ["Caprese", "intera", 18], ["Altre", "Tipo", "Prezzo"], ["Baci senza glutine", "intera", 9], ["Cassata", "intera", 30])
e = no(A_PARTI, "scrivi", quale="intera", tutte=True, tranne="senza glutine", colonna="Prezzo", valore="+2")
ver("riga 3" in e and "riga 4" in e and "riga 6" not in e, "anche se il titolo ripete i nomi delle colonne, e «quale» non lo comprende", e)


SI_O_NO = foglio_di(["Torta", "Senza glutine", "Lattosio", "Prezzo", "Note"], ["Sacher", "no", "x", 20, None], ["Caprese", "Sì", "x", 18, None], ["Tenerina", "SI", "-", 17, None], ["Mimosa", None, "x", 25, "anche senza glutine"])
n, r, w, v = fai(SI_O_NO, "scrivi", tutte=True, tranne="senza glutine", colonna="Prezzo", valore="+2")
ver(r["righe"] == [2] and r["lasciate"]["righe"] == [3, 4, 5], "una colonna «Senza glutine» coi si' e i no: lo dice anche lei", (r["righe"], r["lasciate"]))
ver(fai(SI_O_NO, "scrivi", tutte=True, tranne="senza lattosio", colonna="Prezzo", valore="+2")[1]["lasciate"]["righe"] == [4], "«senza lattosio», e la colonna e' «Lattosio»: quelle col no")
e = no(foglio_di(["Torta", "Senza glutine", "Prezzo"], ["Sacher", "no", 20], ["Caprese", "si", 18], ["Mimosa", "su richiesta", 25]), "scrivi", tutte=True, tranne="senza glutine", colonna="Prezzo", valore="+2")
ver("su richiesta" in e and "riga 4" in e, "se non dice ne' si' ne' no, si chiede", e)
ver("tranne" in no(TORTE, "ordina", colonna="Prezzo", tranne="crostata") and "casella" in no(TORTE, "scrivi", casella="C3", valore=1, tranne="crostata"), "«tranne» dove non vale non si ignora", (no(TORTE, "ordina", colonna="Prezzo", tranne="crostata"), no(TORTE, "scrivi", casella="C3", valore=1, tranne="crostata")))


PEZZATURE = foglio_di(["Torta", "Pezzatura", "Prezzo", "Fattura"], ["Sacher", "intera", 20, 10], ["Caprese", "intera, 26 cm", 18.5, 11], ["Tenerina", "fetta", 10, 12], ["Mimosa", "Intera", 10.5, 13], ["Intera nocciola", "fetta", 3, 14])
ver(fai(PEZZATURE, "scrivi", quale="intera", tutte=True, colonna="Prezzo", valore="+1")[1]["righe"] == [2, 3, 5], "«tutte» le intere: anche «intera, 26 cm», ma solo in quella colonna")
ver("in 3 righe" in no(PEZZATURE, "scrivi", quale="intera", colonna="Prezzo", valore="+1"), "e senza «tutte» sono le stesse che elenca", no(PEZZATURE, "scrivi", quale="intera", colonna="Prezzo", valore="+1"))
ver(fai(PEZZATURE, "scrivi", tutte=True, tranne="10", colonna="Prezzo", valore="+1")[1]["lasciate"]["righe"] == [2, 4], "«tranne» un numero: quello, non «10,50»", fai(PEZZATURE, "scrivi", tutte=True, tranne="10", colonna="Prezzo", valore="+1")[1]["lasciate"])


PAGATI = foglio_di(["Nome", "Stato", "Euro", "Quando"], ["Verdolini", "pagato", 10, G(2026, 12, 1)], ["Bianchi", "non pagato", 20, G(2026, 11, 30)], ["Neri *", "Pagato", 30, G(2026, 12, 9)], ["Anna", "non ancora pagato", 40, G(2025, 12, 9)], poi=lambda s: vesti(s, "D2:D5", number_format="dd/mm/yyyy"))
ver(fai(PAGATI, "togli", quale="pagato", tutte=True)[1]["righe"] == [2, 4], "«pagato» non e' «non pagato»", fai(PAGATI, "togli", quale="pagato", tutte=True)[1]["righe"])
ver(fai(PAGATI, "togli", quale="non pagato")[1]["righe"] == [3] and "contrario" in no(foglio_di(["Nome", "Stato"], ["Anna", "non pagato"], ["Neri", "da vedere"]), "togli", quale="pagato"), "e se c'e' solo «non pagato» lo dice")
e = no(PAGATI, "scrivi", tutte=True, tranne="pagato", colonna="Euro", valore="+1")
ver("righe 2, 4" in e and "non pagato" in e and "righe 3, 5" in e, "«tranne pagato», e c'e' anche «non pagato»: si chiede", e)
ver(fai(PAGATI, "scrivi", tutte=True, tranne="dicembre", colonna="Euro", valore="+1")[1]["righe"] == [3] and fai(PAGATI, "scrivi", tutte=True, tranne="di dicembre 2026", colonna="Euro", valore="+1")[1]["righe"] == [3, 5], "«tranne quelle di dicembre»: guarda le date")
ver(fai(PAGATI, "scrivi", tutte=True, tranne="*", colonna="Euro", valore="+1")[1]["lasciate"]["righe"] == [4] and "«★»" in no(PAGATI, "scrivi", tutte=True, tranne="★", colonna="Euro", valore="+1"), "un segno accanto al nome; e se non c'e' da nessuna parte si dice", no(PAGATI, "scrivi", tutte=True, tranne="★", colonna="Euro", valore="+1"))
ver(fai(TORTE, "scrivi", tutte=True, tranne=["quelle senza glutine", "riga 8", "riga 9"], colonna="Prezzo", valore="+1")[1]["righe"] == [2, 3, 5, 7], "«quelle senza glutine»")


def tante(W):
    s = W.active
    s.append(["Codice", "Nome", "Tipo", "Prezzo", "Email"])
    for i in range(5000):
        s.append([f"A{i:05}", f"Dolce numero {i}" + " senza glutine" * (i % 5 == 0), "intera" if i % 2 else "fetta", 10 + i % 7, f"d{i}@example.com"])
    s["D5003"] = "=SUM(D2:D5001)"
    dv = DataValidation("decimal", operator="between", formula1="0", formula2="100", showErrorMessage=True)
    dv.add("D2:D5001")
    s.add_data_validation(dv)


TANTE = libro(tante)
t0 = time.process_time()
n, r = F.fai(TANTE, "a.xlsx", {"che": "scrivi", "tutte": True, "tranne": ["senza glutine", "numero 7"], "colonna": "Prezzo", "valore": "+2"})
ci_mette = time.process_time() - t0
s = openpyxl.load_workbook(io.BytesIO(n)).worksheets[0]
ver(len(r["righe"]) == 3999 and len(r["cambi"]) == 40 and r["lasciate"]["quante"] == 1001 and len(r["lasciate"]["quali"]) == 8 and all(s.cell(i + 2, 4).value == 10 + i % 7 + 2 * (i % 5 != 0 and i != 7) for i in range(5000)), "cinquemila righe, una per una", (len(r["righe"]), r["lasciate"]["quante"]))
ver(ci_mette < 6, "e in fretta", f"{ci_mette:.2f} s")


def lunghi(W):
    s = W.active
    s.append(["Nome", "Descrizione", "Prezzo"])
    for i in range(60):
        s.append([f"n{i}", ("a " * 16000 if i % 3 else "senza " * 5000)[:32000] + ("senza glutine" if i == 5 else ""), 5])


t0 = time.process_time()
n, r = F.fai(libro(lunghi), "a.xlsx", {"che": "scrivi", "tutte": True, "tranne": ["senza glutine", "a " * 19 + "b", "senza " * 30], "colonna": "Prezzo", "valore": "+2"})
ver(r["lasciate"]["righe"] == sorted({7, *(i + 2 for i in range(0, 60, 3))}) and time.process_time() - t0 < 12, "testi lunghissimi", (r["lasciate"]["righe"], time.process_time() - t0))
for brutto in ("+" * 900, "+1" + " " * 900, "+" + "1" * 900, "+1" + ".1" * 400, "x" * 900, "+1,,,,,,,,,,,,", "+ €€€", "€" * 900, "+1 euro euro"):
    t0 = time.process_time()
    n, r = F.fai(TORTE, "a.xlsx", {"che": "scrivi", "casella": "E5", "valore": brutto})
    ver("cambi" not in r and time.process_time() - t0 < 2, f"«{brutto[:12]}…» e' un testo", (r["dopo"], time.process_time() - t0))

# ================================================================== tante caselle in una volta: «compila»

BIMBI = foglio_di(["Bambino", "Nato il", "Genitore", "Telefono", "Allergie", "CAP"], ["Amato Leo", G(2020, 3, 1), "Amato Carla"], ["Bini Sara", G(2020, 5, 2), "Rossi Anna", "333 1112223"], ["Conti Ugo", G(2019, 8, 9), "Conti Ada", None, "uova"], ["Rossi Pia", G(2020, 1, 1), "Bini Luca"],
                  ["Rossi Teo", G(2020, 1, 7), "Rossi Ivo"], poi=lambda s: vesti(s, "B2:B6", number_format="dd/mm/yyyy"))
n, r, w, _v = fai(BIMBI, "compila", righe=[{"quale": "Amato Leo", "Telefono": "333 5550311", "Allergie": "nessuna"}, {"quale": "Bini", "Allergie": "latte"}])
s = w.worksheets[0]
ver([riga(s, i, 4, 5) for i in (2, 3, 4)] == [["333 5550311", "nessuna"], ["333 1112223", "latte"], [None, "uova"]], "tre caselle in una chiamata, ognuna al suo posto", [riga(s, i, 4, 5) for i in (2, 3, 4)])
ver(r["righe"] == [2, 3] and r["quante"] == 3 and r["compilate"] == [[2, "Telefono", "", "333 5550311"], [2, "Allergie", "", "nessuna"], [3, "Allergie", "", "latte"]] and r["gia_scritte"] == r["non_trovate"] == r["ambigue"] == [], "il resoconto dice quali", r)
ver(r["restano_vuote"] == [[4, "Conti Ugo", ["Telefono"]], [5, "Rossi Pia", ["Telefono", "Allergie"]], [6, "Rossi Teo", ["Telefono", "Allergie"]]], "e che cosa resta vuoto, col nome", r["restano_vuote"])
ver(r["prima"][1].endswith("Telefono: 333 1112223") and r["dopo"][1].endswith("Telefono: 333 1112223 | Allergie: latte") and in_regola(n) and cambiati(BIMBI, n) <= {"sheet1.xml", "sharedStrings.xml"}, "prima, dopo, e il resto del file com'era", (r["prima"], r["dopo"], cambiati(BIMBI, n)))
n, r, w, _v = fai(BIMBI, "Compila", righe=[{"Telefono": "0712345678", "quale": "Amato Leo", "CAP": "00123", "Allergie": ""}, {"quale": "Rinaldi Bea", "Allergie": "latte"}, {"quale": "Rossi", "Allergie": "latte"}, {"quale": "Conti Ugo", "Allergie": None, "Telefono": "3335550311"}])
s = w.worksheets[0]
ver(riga(s, 2, 4, 6) == ["0712345678", None, "00123"] and riga(s, 4, 4, 5) == ["3335550311", "uova"] and r["quante"] == 3, "telefoni e CAP restano testi, «» e None non svuotano niente", (riga(s, 2, 4, 6), riga(s, 4, 4, 5)))
ver(r["non_trovate"] == ["Rinaldi Bea"] and r["ambigue"] == [["Rossi", [5, 6]]] and s["E5"].value is None, "chi non c'e', o c'e' due volte, non ferma gli altri", (r["non_trovate"], r["ambigue"]))
n, r, w, _v = fai(BIMBI, "compila", solo_vuote=True, righe=[{"quale": "Bini Sara", "Telefono": "333 9990000", "Allergie": "latte"}, {"quale": "Conti Ugo", "Allergie": "pesce"}])
s = w.worksheets[0]
ver(riga(s, 3, 4, 5) == ["333 1112223", "latte"] and s["E4"].value == "uova" and r["gia_scritte"] == [[3, "Telefono", "333 1112223", "333 9990000"], [4, "Allergie", "uova", "pesce"]] and r["quante"] == 1, "«solo_vuote»: quello che c'era non si tocca, e si dice", r["gia_scritte"])
n, r, w, _v = fai(BIMBI, "compila", righe=[{"quale": "Bini Sara", "Telefono": "333 9990000"}, {"quale": "Conti Ugo", "Allergie": "uova"}])
ver(w.worksheets[0]["D3"].value == "333 9990000" and r["compilate"] == [[3, "Telefono", "333 1112223", "333 9990000"]] and r["gia_scritte"] == [[4, "Allergie", "uova", "uova"]], "senza, il valore nuovo prende il posto del vecchio", (r["compilate"], r["gia_scritte"]))
e = no(BIMBI, "compila", righe=[{"quale": "Amato Leo", "Telefono": "333", "Scarpe": "33"}])
ver("«Scarpe» non c'e'" in e and "«Allergie»" in e, "una colonna che non c'e' ferma tutto, e si dicono quelle che ci sono", e)
n, r, w, _v = fai(BIMBI, "compila", righe=[{"quale": "Amato Leo", "Allergie": "x"}, {"quale": "Conti Ugo", "Allergie": "y"}, {"quale": "Rossi Anna", "Allergie": "z"}])
ver(r["non_trovate"] == ["Rossi Anna (c'e' solo in «Genitore», riga 3)"] and r["quante"] == 2 and w.worksheets[0]["E3"].value is None, "i nomi si cercano tutti nella stessa colonna: chi sta solo in un'altra si dice dov'e'", r["non_trovate"])
ver(fai(BIMBI, "compila", righe=[{"quale": "Bini", "Allergie": "x"}, {"quale": "Amato Leo", "Allergie": "y"}])[1]["righe"] == [2, 3] and "piu' righe (3, 5)" in no(BIMBI, "compila", righe=[{"quale": "Bini", "Allergie": "x"}]), "«Bini» da solo e' una bambina o un genitore: si chiede", no(BIMBI, "compila", righe=[{"quale": "Bini", "Allergie": "x"}]))
n, r, w, _v = fai(BIMBI, "compila", righe=[{"quale": ["Amato Leo", "riga 4"], "Telefono": "333 1"}, {"quale": "Bini Sara 02/05/2020", "Allergie": "latte"}])
ver([w.worksheets[0].cell(i, 4).value for i in (2, 4)] == ["333 1"] * 2 and w.worksheets[0]["E3"].value == "latte", "un elenco di righe, il numero della riga, il nome con la data", r["compilate"])
ver(fai(BIMBI, "compila", righe={"Bambino": "leo amato", "Nato il": "2 marzo 2020"})[2].worksheets[0]["B2"].value == datetime.datetime(2020, 3, 2), "una riga sola, il nome girato, e una data vera")

MERCE = foglio_di(["Codice", "Merce", "Ordinati", "Arrivati", "Mancano", "Prezzo"], ["A101", "Farina", 10, None, "=C2-D2", 1.5], ["A102", "Zucchero", 20, None, "=C3-D3", 2], ["A103", "Uova", 5, 2, "=C4-D4", 3], ["A101-B", "Farina 00", 7, None, "=C5-D5", 4], [118, "Sale", 3, None, "=C6-D6", 5],
                  ["Totale", None, "=SUM(C2:C6)", "=SUM(D2:D6)", "=SUM(E2:E6)"], poi=lambda s: vesti(s, "F2:F6", number_format='#,##0.00 "€"'))
n, r, w, v = fai(MERCE, "compila", righe=[{"Codice": "a101", "Arrivati": 12}, {"Codice": "A102", "Arrivati": "20", "Prezzo": "2,50 €"}, {"Codice": "A103", "Arrivati": 5, "Mancano": 7}, {"Codice": "A999", "Arrivati": 1}, {"Codice": "118", "Arrivati": 3}])
s, sv = w.worksheets[0], v.worksheets[0]
ver([s.cell(i, 4).value for i in range(2, 7)] == [12, 20, 5, None, 3] and s["F3"].value == 2.5 and s["F3"].number_format == '#,##0.00 "€"', "ogni codice la sua riga («A101» non e' «A101-B»), numeri veri e col loro aspetto", [s.cell(i, 4).value for i in range(2, 7)])
ver(s["E4"].value == "=C4-D4" and r["gia_scritte"] == [[4, "Mancano", "0 (si calcola da sola: =C4-D4)", "7"]], "una formula non si copre: si dice qual e' e quanto fa adesso", r["gia_scritte"])
ver([sv.cell(7, c).value for c in (3, 4, 5)] == [45, 40, 5] and ["D7", "2", "40"] in r["conti"] and r["non_trovate"] == ["A999"] and r["restano_vuote"] == [[5, "A101-B", ["Arrivati"]]], "i totali rifatti, e che cosa manca ancora", (r["conti"], r["restano_vuote"]))
n, r, w, _v = fai(MERCE, "compila", righe=[{"quale": "A102", "Arrivati": 2}, {"quale": "6", "Arrivati": 9}, {"quale": 4, "Arrivati": 9}])
ver(r["righe"] == [3] and r["non_trovate"] == ["6", "4 (c'e' solo in «Prezzo», riga 5)"] and [w.worksheets[0].cell(i, 4).value for i in (4, 5, 6)] == [2, None, None], "fra dei codici, un numero che non c'e' non e' il numero della riga", (r["righe"], r["non_trovate"]))
ver(fai(MERCE, "compila", righe=[{"quale": "riga 3", "Arrivati": 8}, {"quale": "riga 7", "Arrivati": 8}])[1]["non_trovate"] == ["riga 7"] and fai(BIMBI, "compila", righe=[{"quale": 3, "Telefono": 3335550311}])[2].worksheets[0]["D3"].value == "3335550311", "le righe per numero, mai quella dei totali; un telefono dato come numero resta un testo", fai(BIMBI, "compila", righe=[{"quale": 3, "Telefono": 3335550311}])[2].worksheets[0]["D3"].value)
for righe, dice in (([{"Codice": "A999", "Arrivati": 1}], "non trovo «A999»"), ([{"Codice": "A103", "Arrivati": 2}], "era gia' scritta riga 4, «Arrivati»: 2"), ([{"Codice": "A103", "Mancano": 2}], "si calcola da sola"), ([{"Codice": "A103", "Arrivati": ""}], "nessun valore")):
    try:
        F.fai(MERCE, "a.xlsx", {"che": "compila", "righe": righe})
        ver(False, "non cambia niente", righe)
    except F.GiaCosi as exc:
        ver(dice in str(exc) and isinstance(exc, cambia_parole.GiaCosi), f"niente da cambiare: {dice}", exc)
for righe, dice in (([], "manca che cosa scrivere"), ([{"Codice": "A101"}], "manca che cosa scrivere"), (["A101"], "manca che cosa scrivere"), ("A101; 12", "manca che cosa scrivere"), ({"A101": {"Arrivati": 12}, "A102": {"Arrivati": 1}}, "«A101» non c'e'"),
                    ([{"Codice": "A101", "Arrivati": 1}, {"quale": "riga 2", "Arrivati": 2}], "due valori diversi: «1» e «2»"), ([{"Codice": "A103", "Arrivati": "+2"}], "puo' voler dire due cose"), ([{"Codice": "x" * 2000, "Arrivati": 1}], "troppo lungo"), ([{"Codice": "A101", "Arrivati": [1, 2]}], "")):
    e = no(MERCE, "compila", righe=righe)
    ver(e and dice in e and not e.startswith("non ho cambiato niente"), f"«compila» dice di no: {dice or 'un elenco al posto di un valore'}", e)
ver("«solo_vuote» va con" in no(MERCE, "scrivi", quale="A101", colonna="Arrivati", valore=1, solo_vuote=True), "«solo_vuote» con altro non passa in silenzio")


def con_elenco(W):
    s = W.active
    s.append(["Nome", "Stato", "Voto"])
    for x in ("Anna", "Bea", "Ciro"):
        s.append([x])
    for tipo, zona, k in (("list", "B2:B9", {"formula1": '"pagato,da pagare"'}), ("whole", "C2:C9", {"operator": "between", "formula1": "1", "formula2": "10"})):
        dv = DataValidation(tipo, showErrorMessage=True, **k)
        dv.add(zona)
        s.add_data_validation(dv)


ELENCO = libro(con_elenco)
e = no(ELENCO, "compila", righe=[{"quale": "Anna", "Stato": "saldato"}, {"quale": "Bea", "Voto": 11}, {"quale": "Ciro", "Voto": 8}])
ver("B2" in e and "C3" in e and "non ho scritto niente" in e, "valori che il foglio non ammette: si dicono tutti insieme, e non si scrive niente", e)
ver(fai(ELENCO, "compila", righe=[{"quale": "Anna", "Stato": "Pagato", "Voto": "7"}])[1]["compilate"] == [[2, "Stato", "", "pagato"], [2, "Voto", "", "7"]], "e quelli ammessi si scrivono come li vuole l'elenco", fai(ELENCO, "compila", righe=[{"quale": "Anna", "Stato": "Pagato", "Voto": "7"}])[1]["compilate"])


def due_fogli(W):
    W.active.title = "Presenze"
    W.active.append(["Bambino", "Lunedi", "Martedi"])
    s = W.create_sheet("Anagrafe")
    s.append(["Cognome", "Nome", "Telefono"])
    for x in (("Amato", "Leo"), ("Bini", "Sara"), ("Rossi", "Pia"), ("Rossi", "Teo")):
        W.active.append([" ".join(x)])
        s.append(x)


n, r, w, _v = fai(libro(due_fogli), "compila", righe=[{"quale": "Amato Leo", "Telefono": "333 1"}, {"quale": "Teo Rossi", "Telefono": "333 2"}, {"quale": "Bini", "Telefono": "333 3"}, {"quale": "Rossi", "Telefono": "333 4"}])
ver(r["foglio"] == "Anagrafe" and [k.value for k in w["Anagrafe"]["C"]] == ["Telefono", "333 1", "333 3", None, "333 2"] and r["ambigue"] == [["Rossi", [4, 5]]] and r["restano_vuote"] == [[4, "Rossi Pia", ["Telefono"]]], "il foglio giusto, e il nome diviso in due colonne", r)
TANTI = [{"Codice": f"A{i:05}", "Prezzo": i % 90 + 0.5, "Email": f"n{i}@example.com"} for i in range(0, 5000, 5)]
t0 = time.process_time()
n, r = F.fai(TANTE, "a.xlsx", {"che": "compila", "righe": TANTI})
n2, r2 = F.fai(TANTE, "a.xlsx", {"che": "compila", "righe": [{"quale": f"dolce numero {i}", "Prezzo": 50} for i in range(0, 5000, 5)]})
ci_mette, s, s2 = time.process_time() - t0, *(openpyxl.load_workbook(io.BytesIO(x)).worksheets[0] for x in (n, n2))
ver(r["quante"] == 2000 and len(r["compilate"]) == 60 and all(s.cell(i + 2, 4).value == (10 + i % 7 if i % 5 else i % 90 + 0.5) for i in range(5000)) and r2["quante"] == 1000 and all(s2.cell(i + 2, 4).value == (10 + i % 7 if i % 5 else 50) for i in range(5000)), "mille righe su cinquemila, per codice e per nome", (r["quante"], r2["quante"], r2["ambigue"][:3]))
ver(ci_mette < 8, "e in fretta", f"{ci_mette:.2f} s")
for brutto in ("(" * 900, "a " * 450, "1/1/" * 200, "+39" * 300, "'" * 900, "[" * 900, "riga " + "7" * 900):
    t0 = time.process_time()
    e = no(TORTE, "compila", righe=[{"quale": brutto, "Note": "x"}])
    ver("non trovo" in e and time.process_time() - t0 < 2, f"«{brutto[:9]}…» non c'e', e lo dice subito", (e[:200], time.process_time() - t0))

# ================================================================== una formula sola per tutta la colonna, coi nomi scritti senza parentesi quadre

BANCO = foglio_di(["Merce", "Quantità", "Prezzo", "Prezzo di costo", "Somma"], ["Farina", 2, 1.5, 1, 0], ["Uova", 12, 0.5, 0.25, 0], ["Latte", 6, 1.2, 1, 0], poi=lambda s: vesti(s, "C2:D4", number_format='#,##0.00 "€"'))
for come, formula, fa in (({"valori": "=Prezzo*1,1"}, "=C2*1.1", [1.65, 0.55, 1.32]), ({"valori": "=[Quantità]*[Prezzo]"}, "=B2*C2", [3, 6, 7.2]), ({"valori": ["=quantita * PREZZO"]}, "=B2 * C2", [3, 6, 7.2]), ({"valore": "=Prezzo-Prezzo di costo"}, "=C2-D2", [0.5, 0.25, 0.2]),
                          ({"valori": '=SE(Quantità>5;"Prezzo alto";Prezzo)'}, '=IF(B2>5,"Prezzo alto",C2)', [1.5, "Prezzo alto", "Prezzo alto"]), ({"valori": "=SOMMA(B2:C2)+Somma"}, "=SUM(B2:C2)+E2", [3.5, 12.5, 7.2]), ({"valori": "=Prezzi*2"}, "=C2*2", [3, 1, 2.4])):
    n, r, w, v = fai(BANCO, "colonna", nome_colonna="Nuova", **come)
    s, sv = w.worksheets[0], v.worksheets[0]
    ver(s["F2"].value == formula and all(a == b if type(b) is str else abs(a - b) < 1e-9 for a, b in zip([sv.cell(i, 6).value for i in (2, 3, 4)], fa)) and r["da_rifare"] == 0 and "Nuova: " in r["dopo"][0], f"{come}: {formula}, coi risultati gia' scritti", (s["F2"].value, [sv.cell(i, 6).value for i in (2, 3, 4)], r["dopo"][:1]))
ver(fai(BANCO, "colonna", nome_colonna="Nuova", valori="=Prezzo*1,1")[2].worksheets[0]["F3"].number_format == '#,##0.00 "€"', "col formato del prezzo")
ver(fai(BANCO, "scrivi", quale="Uova", colonna="Somma", valore="=Quantità*Prezzo")[3].worksheets[0]["E3"].value == 6 and fai(BANCO, "aggiungi", righe=[["Sale", 2, 1, 1, "=Quantità*Prezzo"]])[3].worksheets[0]["E5"].value == 2, "anche scrivendo una casella o una riga; e la prima formula di un foglio ha il suo risultato")
e = no(BANCO, "colonna", nome_colonna="Nuova", valori="=Peso*2")
ver("«Peso»" in e and "Prezzo di costo" in e, "un nome che non c'e': si dicono quelli che ci sono", e)
ver("una lista con un valore per ogni riga" in no(BANCO, "colonna", nome_colonna="Nuova", valori="ciao"), "una parola sola in «valori» non e' una formula")


def con_un_nome(W):
    s = W.active
    for x in (["Merce", "Prezzo", "Iva"], ["Farina", 10, 1], ["Uova", 20, 2]):
        s.append(x)
    s["H1"] = 0.5
    W.defined_names["Iva"] = DefinedName("Iva", attr_text=f"'{s.title}'!$H$1")


ver(fai(libro(con_un_nome), "colonna", nome_colonna="Nuova", valori="=Prezzo*Iva")[3].worksheets[0]["D3"].value == 10, "se il libro ha gia' quel nome, vale il suo", fai(libro(con_un_nome), "colonna", nome_colonna="Nuova", valori="=Prezzo*Iva")[2].worksheets[0]["D3"].value)
n, r, w, v = fai(ORDINI, "colonna", nome_colonna="Doppio", valori="=Importo*2")
ver(w["Ordini"]["E3"].value == "=Ordini[[#This Row],[Importo]]*2" and [v["Ordini"].cell(i, 5).value for i in range(2, 6)] == [200, 501, 160, 861] and "Ordini[[#This Row],[Importo]]*2</calculatedColumnFormula>" in oggetto(n) and in_regola(n), "in una tabella di Excel il nome resta un nome, come lo scrive lui", w["Ordini"]["E3"].value)
n, r, w, v = fai(ORDINI, "compila", righe=[{"Cliente": "Verdi", "Importo": 300, "IVA": 1}, {"Cliente": "Neri", "Data": "5/3/26"}])
ver(conti_fuori(v) == [480, 105.6, 480] and w["Ordini"]["A4"].value == datetime.datetime(2026, 3, 5) and r["gia_scritte"] == [[3, "IVA", "66 (si calcola da sola: =Ordini[[#This Row],[Importo]]*0.22)", "1"]] and cambiati(ORDINI, n) <= {"sheet1.xml", "sheet2.xml"}, "«compila» dentro a una tabella di Excel", (conti_fuori(v), r["gia_scritte"]))

# Dove la funzione vuole una colonna, il nome e' tutta la colonna: se no la quota sul totale farebbe 1 dappertutto.
QUOTE = F.riempi_conti(foglio_di(["Voce", "Importo", "Gen", "Feb"], ["Affitto", 600, 1, 2], ["Luce", 100, 3, 4], ["Cibo", 300, 5, 6], ["Luce", 1000, 7, 8], ["Totale", "=SUM(B2:B5)"], poi=lambda s: vesti(s, "B2:B6", number_format='#,##0.00 "€"')))
for formula, prima_riga, fa, come in (("=Importo/SOMMA(Importo)", "=B2/SUM(B$2:B$5)", [0.3, 0.05, 0.15, 0.5], "0.0%"), ("=[Importo]/SOMMA([Importo])", "=B2/SUM(B$2:B$5)", [0.3, 0.05, 0.15, 0.5], "0.0%"), ("=CONTA.SE(Voce;Voce)", "=COUNTIF(A$2:A$5,A2)", [1, 2, 1, 2], "General"),
                                      ("=SOMMA.SE(Voce;Voce;Importo)", "=SUMIF(A$2:A$5,A2,B$2:B$5)", [600, 1100, 300, 1100], '#,##0.00 "€"'), ('=SE(Importo=MAX(Importo);"tanto";"poco")', '=IF(B2=MAX(B$2:B$5),"tanto","poco")', ["poco", "poco", "poco", "tanto"], None),
                                      ("=ARROTONDA(Importo/SOMMA(Importo)*100;1)", "=ROUND(B2/SUM(B$2:B$5)*100,1)", [30, 5, 15, 50], "0.0"), ("=Importo-MEDIA(Importo)", "=B2-AVERAGE(B$2:B$5)", [100, -400, -200, 500], '#,##0.00 "€"')):
    n, r, w, v = fai(QUOTE, "colonna", nome_colonna="Q", valori=formula)
    s, sv = w.worksheets[0], v.worksheets[0]
    ver(s["E2"].value == prima_riga and [sv.cell(i, 5).value for i in range(2, 6)] == fa and come in (None, s["E3"].number_format) and s["E6"].value is None, f"{formula}: {prima_riga}, e niente somma in fondo", (s["E2"].value, [sv.cell(i, 5).value for i in range(2, 7)], s["E3"].number_format, s["E6"].value))
for formula, prima_riga in (("=SOMMA(Gen;Feb)", "=SUM(C2,D2)"), ("=MAX(Gen;Feb)", "=MAX(C2,D2)"), ("=SOMMA([@Gen];[@Feb])", "=SUM(C2,D2)"), ("=Gen+Feb", "=C2+D2"), ("=SOMMA(Gen:Feb)", "=SUM(C2:D2)"), ("=MEDIA([Gen]:[Feb])", "=AVERAGE(C2:D2)"), ("=SOMMA(C2:D2)", "=SUM(C2:D2)")):
    n, r, w, v = fai(QUOTE, "colonna", nome_colonna="Q", valori=formula)
    ver(w.worksheets[0]["E2"].value == prima_riga and v.worksheets[0]["E3"].value in (7, 4, 3.5), f"{formula}: piu' colonne insieme, e' la riga", (w.worksheets[0]["E2"].value, v.worksheets[0]["E3"].value))
e = no(QUOTE, "colonna", nome_colonna="Q", valori="=SOMMA(Importo*2)")
ver("[@Importo]" in e and "tutta la colonna" in e, "se non si capisce se e' la riga o la colonna, si chiede", e)
n = fai(QUOTE, "colonna", nome_colonna="Quota", valori="=Importo/SOMMA(Importo)")[0]
_n, r, w, v = fai(n, righe=[["Acqua", 500, 1, 1]])
ver([k.value for k in w.worksheets[0]["E"]][1:6] == [f"=B{i}/SUM(B$2:B$6)" for i in range(2, 7)] and v.worksheets[0]["E6"].value == 0.2 and r["dopo"][0].endswith("Quota: 20,0%"), "una riga in piu': la quota di tutti si rifa' su tutte le righe", [k.value for k in w.worksheets[0]["E"]])
_n, r, w, v = fai(n, "ordina", colonna="Importo")
ver([k.value for k in v.worksheets[0]["E"]][1:5] == [0.05, 0.15, 0.3, 0.5], "e si possono mettere in ordine", [k.value for k in v.worksheets[0]["E"]])
ver(fai(QUOTE, "scrivi", casella="C6", valore="=SOMMA(Gen)")[2].worksheets[0]["C6"].value == "=SUM(C2:C5)", "nella riga dei totali: la somma della colonna")
n, r, w, v = fai(ORDINI, "colonna", nome_colonna="Quota", valori="=Importo/SOMMA(Importo)")
ver(w["Ordini"]["E2"].value == "=Ordini[[#This Row],[Importo]]/SUM(Ordini[Importo])" and abs(sum(v["Ordini"].cell(i, 5).value for i in (2, 3, 4)) - 1) < 1e-9 and in_regola(n), "in una tabella di Excel", w["Ordini"]["E2"].value)
for brutta in ("=" + "[Importo]+" * 700 + "1", "=" + "SOMMA(" * 60 + "[Importo]" + ")" * 60, "=" + "Importo " * 900, "=" + "[" * 3000, "=" + '"' * 3001, "=" + "SOMMA(" * 1200, "=" + "a.b" * 2000, "='" + "x" * 5000):
    t0 = time.process_time()
    try:
        F.fai(QUOTE, "a.xlsx", {"che": "colonna", "nome_colonna": "Q", "valori": brutta})
        come = "fatta"
    except F.Errore as exc:
        come = str(exc)
    ver(time.process_time() - t0 < 2.5 and "non ci sono riuscito" not in come, f"una formula cattiva: «{brutta[:12]}…»", (come[:200], time.process_time() - t0))

# ================================================================== il nome di una colonna: un po' diverso si', un altro no

for detto, nome in (("Costo", "Costruttore"), ("Sconto", "Scontrino"), ("Carico", "Scarico"), ("Attivo", "Inattivo"), ("Turno 2", "Turno 1"), ("Gruppo B", "Gruppo A"), ("Quantità arrivata", "Quantità"), ("Data scadenza", "Data"), ("Numero cliente", "Cliente"), ("Indirizzo cliente", "Cliente"), ("Casa", "Caso")):
    ver(f"«{detto}» non c'e'" in no(foglio_di(["Nome", nome], ["Anna", "a"], ["Bea", "b"]), "scrivi", quale="Bea", colonna=detto, valore="z"), f"«{detto}» non e' «{nome}»")
for detto, nome in (("importo €", "Importo"), ("Importo", "Importo (€)"), ("pagata", "Pagato"), ("quantita", "Quantità"), ("Q.tà", "Quantità"), ("data pagam", "Data pagamento"), ("Tel", "Telefono"), ("telefno", "Telefono"), ("colonna Stato", "Stato"), ("allergia", "Allergie"), ("Numero di telefono", "Telefono"), ("Codicefiscale", "Codice fiscale"), ("Indirizzo email", "E-mail"), ("Nota", "Note")):
    ver(fai(foglio_di(["Nome", nome], ["Anna", "a"], ["Bea", "b"]), "scrivi", quale="Bea", colonna=detto, valore="z")[1]["righe"] == [3], f"«{detto}» e' «{nome}»")


# ================================================================== le forme dei fogli della gente

BORDI = SOTTILE
colonna = lambda s, c, r1, r2: [s.cell(i, c).value for i in range(r1, r2 + 1)]  # noqa: E731

d = foglio_di(["Voce", "Prezzo"], ["pane", 2], ["latte", 3], [], ["Totale", "=SUM(B2:B3)"], ["Media", "=AVERAGE(B2:B3)"])
n, r, w, v = fai(d, righe=[["uova", 4]])
s = w.worksheets[0]
ver(colonna(s, 1, 1, 7) == ["Voce", "pane", "latte", "uova", None, "Totale", "Media"] and s["B6"].value == "=SUM(B2:B4)" and s["B7"].value == "=AVERAGE(B2:B4)" and v.worksheets[0]["B7"].value == 3, "una riga vuota fra i dati e i totali: resta, e le somme si allungano", (colonna(s, 1, 1, 7), s["B6"].value))

d = foglio_di(["Data", "Voce", "Importo"], [G(2026, 1, 2), "pane", 2], [G(2026, 1, 3), "latte", 3], ["Totale", None, "=SUM(C4:C6)"], dove=(3, 3), poi=lambda s: (s.merge_cells("C1:E1"), setattr(s["C1"], "value", "Le spese di casa"), setattr(s["E6"], "value", "=SUM(E4:E5)")))
n, r, w, v = fai(d, righe=[["4/1/2026", "uova", "1,50"]])
s = w.worksheets[0]
ver(r["righe"] == [6] and s["E6"].value == 1.5 and s["E7"].value == "=SUM(E4:E6)" and [str(z) for z in s.merged_cells.ranges] == ["C1:E1"] and s["C6"].value == D(2026, 1, 4), "un titolo unito sopra e due colonne vuote a sinistra", (r, s["E7"].value))

d = foglio_di(["Uscite", None, None, "Entrate"], ["Voce", "Importo", None, "Chi", "Quanto"], ["pane", 2, None, "Verdolini", 50], ["latte", 3, None, "Bianchi", 20], [None, None, None, "Neri", 10], ["Totale", "=SUM(B3:B5)", None, "Totale", "=SUM(E3:E5)"])
n, r, w, v = fai(d, righe=[{"Voce": "uova", "Importo": 4}])
s = w.worksheets[0]
ver([s["A5"].value, s["B5"].value, s["D5"].value, s["E5"].value] == ["uova", 4, "Neri", 10] and s["B6"].value == "=SUM(B3:B5)" and v.worksheets[0]["B6"].value == 9 and v.worksheets[0]["E6"].value == 80, "due tabelle accanto: quella accanto non si muove", [s["A5"].value, s["D5"].value, s["B6"].value])
ver("2 tabelle" in no(d, righe=[["uova", 4]]) and "Quanto" in no(d, righe=[["uova", 4]]), "e se non si capisce quale, si chiede", no(d, righe=[["uova", 4]]))

d = foglio_di(["Casa"], ["Voce", "Euro"], ["luce", 50], ["gas", 40], ["Totale", "=SUM(B3:B4)"], [], ["Auto"], ["Voce", "Euro"], ["benzina", 70], ["bollo", 200], ["Totale", "=SUM(B9:B10)"], ["In tutto", "=B5+B11"])
n, r, w, v = fai(d, righe=[["acqua", 30]], foglio="Casa")
s = w.worksheets[0]
ver(s["A5"].value == "acqua" and s["B6"].value == "=SUM(B3:B5)" and s["B12"].value == "=SUM(B10:B11)" and s["B13"].value == "=B6+B12" and v.worksheets[0]["B13"].value == 390, "una tabella sotto l'altra: quella detta col suo titolo; le altre scendono coi loro conti", (s["B13"].value, v.worksheets[0]["B13"].value))

d = foglio_di(["Data", "Voce", "Euro"], [G(2026, 1, 2), "pane", 2], [G(2026, 1, 3), "latte", 3], [], [], [], ["Totale", None, "=SUM(C2:C6)"], poi=lambda s: vesti(s, "A2:C6", border=BORDI))
n, r, w, v = fai(d, righe=[["4/1/2026", "uova", 1], ["5/1/2026", "miele", 7]])
s = w.worksheets[0]
ver(r["righe"] == [4, 5] and colonna(s, 2, 2, 7) == ["pane", "latte", "uova", "miele", None, None] and s["C7"].value == "=SUM(C2:C6)" and s["B4"].border.left.style == "thin" and v.worksheets[0]["C7"].value == 13, "le righe gia' preparate coi bordi si riempiono, senza allungare il foglio", (r["righe"], s["C7"].value))
n, r, w, v = fai(d, righe=[[f"{i}/1/2026", f"v{i}", 1] for i in range(4, 9)])
s = w.worksheets[0]
ver(r["righe"] == [4, 5, 6, 7, 8] and s["C9"].value == "=SUM(C2:C8)" and v.worksheets[0]["C9"].value == 10, "finite quelle, se ne fanno altre", (r["righe"], s["C9"].value))

d = foglio_di(["N.", "Nome", "Quota"], [1, "Verdolini", 10], [2, "Bianchi", 10], [3, "Neri", 10])
n, r, w, v = fai(d, righe=[{"Nome": "Anna", "Quota": 12}])
ver(riga(w.worksheets[0], 5) == [4, "Anna", 12], "la colonna dei numeri in fila va avanti da sola", riga(w.worksheets[0], 5))
GRIGIO = PatternFill("solid", fgColor="FFDDDDDD")
d = foglio_di(["Voce", "Euro"], ["a", 1], ["b", 2], ["c", 3], ["d", 4], poi=lambda s: (vesti(s, "A3:B3", fill=GRIGIO), vesti(s, "A5:B5", fill=GRIGIO)))
n, r, w, v = fai(d, righe=[["e", 5], ["f", 6]])
ver([w.worksheets[0].cell(i, 1).fill.fgColor.rgb[-6:] for i in range(2, 8)] == ["000000", "DDDDDD"] * 3, "righe a colori alternati", [w.worksheets[0].cell(i, 1).fill.fgColor.rgb for i in range(2, 8)])
n, r, w, v = fai(foglio_di(["Nome", "Telefono"]), righe=[["Verdolini", "3331234567"], "Bianchi; 0712345678"])
ver([riga(w.worksheets[0], i) for i in (2, 3)] == [["Verdolini", "3331234567"], ["Bianchi", "0712345678"]], "una tabella coi soli nomi delle colonne", [riga(w.worksheets[0], i) for i in (2, 3)])
VUOTO = foglio_di()
ver(isinstance(F.racconta(VUOTO, "a.xlsx"), str) and no(VUOTO, righe=[{"Nome": "x"}]) is not None and no(VUOTO, "togli", quale="x") and no(VUOTO, "ordina", colonna="A") and "trovo una tabella" in no(VUOTO, "scrivi", quale="x", colonna="A", valore=1), "un foglio vuoto non fa cadere niente", no(VUOTO, "togli", quale="x"))

# ---- le condizioni strane dell'XML: commenti, CDATA, due modi di dire la stessa cosa, latin-1
STRANO = a_mano(f"""<?xml version="1.0" encoding="ISO-8859-1"?>
<!-- fatto da un gestionale --><worksheet xmlns="{CASA}" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:x14ac="http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac" mc:Ignorable="x14ac"><sheetFormatPr defaultRowHeight="15" x14ac:dyDescent="0.25"/><sheetData>
<row r="1" x14ac:dyDescent="0.25"><c r="A1" t="inlineStr"><is><t><![CDATA[Citt\xe0 & <co>]]></t></is></c><c r="B1" t="inlineStr"><is><r><t>Pre</t></r><r><rPr><b/></rPr><t>zzo</t></r></is></c></row><!-- <row r="2"/> --><row r="2" x14ac:dyDescent="0.25"><c r="A2" t="inlineStr"><is><t>Forl\xec</t></is></c><c r="B2"><v>1.5E1</v></c></row>
<row r="3" x14ac:dyDescent="0.25"><c r="A3" t="inlineStr"><is><t>Cant\xf9</t></is></c><c r="B3"><v>2</v></c></row></sheetData><mc:AlternateContent><mc:Choice Requires="x14"><controls/></mc:Choice></mc:AlternateContent></worksheet>""", codifica="latin-1")
n, r, w, v = fai(STRANO, righe=[["L'Aquila € 北京", 3]])
s = w["Foglio1"]
ver(riga(s, 1) == ["Città & <co>", "Prezzo"] and riga(s, 2) == ["Forlì", 15] and riga(s, 4) == ["L'Aquila € 北京", 3] and b"mc:AlternateContent" in pezzi(n)["xl/worksheets/sheet1.xml"], "commenti, CDATA, testi a pezzi, accenti di un'altra epoca", ([riga(s, i) for i in range(1, 5)]))
for prima, dopo in ((f'<worksheet xmlns="{CASA}"><sheetData/></worksheet>', None), (f'<worksheet xmlns="{CASA}"><sheetData></sheetData></worksheet>', None)):
    n, r = F.fai(a_mano(prima), "a.xlsx", {"che": "scrivi", "casella": "B2", "valore": "ciao"})
    ver(openpyxl.load_workbook(io.BytesIO(n)).worksheets[0]["B2"].value == "ciao", "scrivere in un foglio senza niente", primo(n))

# ================================================================== i file che non si toccano

def protetto(W):
    misti(W)
    W.active.protection.sheet = True


def nascosto(W):
    misti(W)
    q = W.create_sheet("Segreti")
    q.append(["Chiave", "Valore"])
    q.append(["a", 1])
    q.sheet_state = "hidden"


ver("protetto" in no(libro(protetto), righe=[["x", 1]]), "un foglio protetto", no(libro(protetto), righe=[["x", 1]]))
ver(no(libro(nascosto), "scrivi", quale="a", colonna="Chiave", valore="b") and fai(libro(nascosto), "scrivi", foglio="Segreti", quale="a", colonna="Valore", valore=2)[2]["Segreti"]["B2"].value == 2, "un foglio nascosto si cambia solo se nominato", no(libro(nascosto), "scrivi", quale="a", colonna="Chiave", valore="b"))


def con_pezzo(dati, nome, contenuto, tipi=b""):
    b = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(dati)) as z, zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as q:
        for k in z.namelist():
            q.writestr(k, z.read(k).replace(b"</Types>", tipi + b"</Types>") if k == "[Content_Types].xml" else contenuto if k == nome else z.read(k))
        if nome not in z.namelist():
            q.writestr(nome, contenuto)
    return b.getvalue()


ver("firma" in no(con_pezzo(SPESE, "_xmlsignatures/sig1.xml", b"<Signature/>"), righe=[["x"]]), "un file con la firma digitale", no(con_pezzo(SPESE, "_xmlsignatures/sig1.xml", b"<Signature/>"), righe=[["x"]]))
ver("password" in no(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600 + "EncryptedPackage".encode("utf-16-le") + b"\0" * 600, righe=[["x"]]), "un file chiuso con la password")
for che, dati in (("non e' uno zip", b"ciao"), ("vuoto", b""), ("tagliato a meta'", SPESE[:len(SPESE) // 2]), ("con una pagina che non si legge", con_pezzo(SPESE, "xl/worksheets/sheet1.xml", b"<worksheet><sheetData><row r='1'>")), ("senza il libro", con_pezzo(SPESE, "xl/workbook.xml", b""))):
    ver(no(dati, righe=[["x"]]), f"rovinato: {che}", no(dati, righe=[["x"]]))
e = no(con_pezzo(SPESE, "xl/worksheets/sheet1.xml", pezzi(SPESE)["xl/worksheets/sheet1.xml"].replace(b"<sheetData>", b" " * 64_000_000 + b"<sheetData>")), righe=[["x"]])
ver("grande" in e, "aperto peserebbe troppo (o e' una trappola)", e)
CON_FILMATO = con_pezzo(SPESE, "xl/media/filmato.bin", b"\0" * 64_000_000)
ver(not no(CON_FILMATO, "scrivi", quale="Lidl", colonna="Pagato", valore="sì") and len(F.fai(CON_FILMATO, "a.xlsx", {"che": "scrivi", "quale": "Lidl", "colonna": "Pagato", "valore": "sì"})[0]) < 200_000, "un filmato pesante dentro al file si ricopia com'e', senza aprirlo")
ver(no(SPESE, righe=[["x"]], nome="spese.xls") and no(SPESE, righe=[["x"]], nome="spese.csv") and no(SPESE, "cancella tutto"), "un tipo di file o una richiesta che non conosco", (no(SPESE, righe=[["x"]], nome="spese.xls"), no(SPESE, "cancella tutto")))
ver(F.riempi_conti(b"ciao") == b"ciao" and F.riempi_conti(SPESE[:900]) == SPESE[:900], "riempi_conti: se non si legge, torna com'era")

# ---- prima di darlo si rilegge: se una casella non fosse quella giusta, niente file
for nome, guasto in (("_casella_scritta", lambda vero: lambda *a, **k: vero(*a, **k).replace("<v>7</v>", "<v>8</v>")), ("_casella_scritta", lambda vero: lambda *a, **k: vero(*a, **k).replace('r="B', 'r="C'))):
    vero = getattr(F, nome)
    setattr(F, nome, guasto(vero))
    try:
        e = no(foglio_di(["Voce", "Prezzo"], ["pane", 2], ["latte", 3]), righe=[["uova", 7]])
    finally:
        setattr(F, nome, vero)
    ver("non tornava" in e, "se rileggendo il file nuovo qualcosa non torna, non lo da'", e)

# ================================================================== i conti da soli

for italiana, inglese in (("=SOMMA(B2:B10;5)", "SUM(B2:B10,5)"), ('=SE(A1>0,5;"a;b, 1,5";MEDIA(B1:B3))', 'IF(A1>0.5,"a;b, 1,5",AVERAGE(B1:B3))'), ("=CONTA.SE(A:A;\">1,5\")", 'COUNTIF(A:A,">1,5")'), ("=CERCA.VERT(A1;Foglio2!A:B;2;FALSO)", "VLOOKUP(A1,Foglio2!A:B,2,FALSE)"), ("=SUMME(A1:A3)", "SUM(A1:A3)"), ("=SOMME(A1:A3)", "SUM(A1:A3)"), ("=SUMA(A1:A3)", "SUM(A1:A3)"), ("=SUM(A1,2)", "SUM(A1,2)")):
    ver(conti.in_inglese(italiana) == inglese, f"in_inglese {italiana}", conti.in_inglese(italiana))
CASELLE = {(1, 1): 10, (1, 2): 20.5, (1, 3): "Rossi", (1, 4): None, (1, 5): True, (2, 1): "a", (2, 2): "b", (2, 3): "a", (2, 4): "c", (3, 1): 1, (3, 2): 2, (3, 3): 3, (3, 4): 4}
valore_di = lambda foglio, c, r: CASELLE.get((c, r)) if foglio in ("f", "foglio due") else conti.Sbaglio("#REF!")  # noqa: E731
for formula, voluto in (("-2^2", 4), ("2+3*4", 14), ("(2+3)*4", 20), ("50%*A1", 5), ("0.1+0.2", 0.3), ("1/3", 0.333333333333333), ("A1&\"x\"", "10x"), ("A1=10", True), ("\"a\"=\"A\"", True), ("SUM(A1:A5)", 30.5), ("SUBTOTAL(9,A1:A3)", 30.5), ("SUBTOTAL(103,A1:A5)", 4), ("AVERAGE(A1:A5)", 15.25), ("COUNT(A1:A5)", 2), ("COUNTA(A1:A5)", 4), ("COUNTBLANK(A1:A5)", 1),
                        ("ROUND(2.5,0)", 3), ("ROUND(-2.5,0)", -3), ("ROUNDUP(2.1,0)", 3), ("ROUNDDOWN(2.9,0)", 2), ("INT(-1.5)", -2), ("MOD(-3,2)", 1), ("IF(A1>5,\"si\",\"no\")", "si"), ("IFERROR(1/0,\"?\")", "?"), ("AND(TRUE,A1>5)", True), ("SUMIF(B1:B4,\"a\",C1:C4)", 4), ("SUMIFS(C1:C4,B1:B4,\"a\",C1:C4,\">1\")", 3), ("COUNTIF(B1:B4,\"<>a\")", 2),
                        ("AVERAGEIF(B1:B4,\"a\",C1:C4)", 2), ("SUMPRODUCT(C1:C4,C1:C4)", 30), ("VLOOKUP(\"b\",B1:C4,2,FALSE)", 2), ("INDEX(C1:C4,MATCH(\"c\",B1:B4,0))", 4), ("CONCATENATE(\"a\",1)", "a1"), ("LEFT(A3,2)&RIGHT(A3,1)&LEN(A3)", "Roi5"), ("TRIM(\"  a  b \")", "a b"), ("YEAR(DATE(2026,12,25))", 2026), ("'Foglio Due'!A1*2", 20), ("SUM(A:A)", 30.5), ("MAX(A1:A5)-MIN(A1:A5)", 10.5)):
    x = conti.calcola(formula, valore_di, "F")
    ver(x == voluto and (type(x) is bool) == (type(voluto) is bool), f"calcola {formula}", x)
for formula, sbaglio in (("1/0", "#DIV/0!"), ("SUM(A1,1/0)", "#DIV/0!"), ("VLOOKUP(\"z\",B1:C4,2,FALSE)", "#N/A"), ("A3*2", "#VALUE!"), ("Altro!A1", "#REF!")):
    x = conti.calcola(formula, valore_di, "F")
    ver(isinstance(x, conti.Sbaglio) and x == sbaglio, f"calcola {formula}: l'errore di Excel", x)
for formula in ("TODAY()", "NOW()", "RAND()", "OFFSET(A1,1,1)", "INDIRECT(\"A1\")", "PIPPO(1)", "XLOOKUP(1,A1:A3,B1:B3)", "[1]Foglio!A1", "1+", "SUM(A1:A3"):
    try:
        ver(False, f"calcola {formula}: non lo so", conti.calcola(formula, valore_di, "F"))
    except (conti.NonSo, conti.Malscritta) as exc:
        ver(True, f"calcola {formula}: non lo so")


def giro(W):
    s = W.active
    s["A1"], s["B1"], s["A2"], s["A3"] = "=B1+1", "=A1+1", "=1+1", "=TODAY()"


v = openpyxl.load_workbook(io.BytesIO(F.riempi_conti(libro(giro))), data_only=True).worksheets[0]
ver([v[k].value for k in ("A1", "B1", "A2", "A3")] == [None, None, 2, None], "un conto che gira su se stesso, e la data di oggi: nessun risultato inventato", [v[k].value for k in ("A1", "B1", "A2", "A3")])

# ================================================================== righe che ci sono gia': un'AI che doveva riempire «Arrivati» le aggiungeva in fondo da capo (25/12/2026)

ORDINE = foglio_di(("Codice", "Articolo", "Ordinati", "Arrivati"), ("A101", "Caffè in grani", 12, None), ("A115", "Zucchero", 8, None), ("B204", "Acqua naturale", 20, None))
x = no(ORDINE, righe=[{"Codice": "A101", "Articolo": "Caffè in grani", "Arrivati": 12}, {"Codice": "b204", "Arrivati": 18}])
ver("queste righe ci sono gia' nel foglio: A101 (riga 2), b204 (riga 4)." in x and "«che»: «compila» e le stesse «righe»" in x and "anche_doppie" in x, "stesso codice: e' la riga che c'e' gia', e si dice come riempirla", x)
x = no(ORDINE, righe=[{"Codice": "A101", "Arrivati": 12}, {"Codice": "C044", "Articolo": "Cannucce", "Ordinati": 6}])
ver("1 delle 2 righe da aggiungere ci sono gia'" in x and "Le altre 1 sono nuove" in x, "una c'e' e una no: non si aggiunge niente, e si dice quale", x)
_n, r, _w, v = fai(ORDINE, righe=[{"Codice": "C044", "Articolo": "Cannucce", "Ordinati": 6}])
ver(v.active["A5"].value == "C044", "un articolo nuovo entra", r)
_n, r, _w, v = fai(ORDINE, righe=[{"Codice": "A101", "Arrivati": 12}], anche_doppie=True)
ver(v.active["A5"].value == "A101", "e se la vuole davvero due volte, si'", r)
CASSA = foglio_di(("Data", "Che cosa", "Importo"), (datetime.date(2026, 12, 1), "Pane", 3.5), (datetime.date(2026, 12, 2), "Latte", 1.8), (datetime.date(2026, 12, 3), "Pane", 3.5))
x = no(CASSA, righe=[["2/12/2026", "latte", "1,80 €"]])
ver("questa riga c'e' gia' nel foglio" in x and "(riga 3)" in x and "compila" not in x, "una spesa gia' segnata, uguale in tutto: non si segna due volte", x)
for riga, perche in ((["3/12/2026", "Latte", 1.8], "un altro giorno"), (["2/12/2026", "Latte", 2.1], "un altro prezzo"), ({"Data": "2/12/2026", "Che cosa": "Uova", "Importo": 4}, "un'altra cosa")):
    ver(not no(CASSA, righe=[riga]), f"{perche}: e' una riga nuova", no(CASSA, righe=[riga]))
CARICHI = foglio_di(("Data", "Codice", "Pezzi"), (datetime.date(2026, 12, 1), "A101", 6), (datetime.date(2026, 12, 2), "A115", 8), (datetime.date(2026, 12, 3), "B204", 10))
ver(not no(CARICHI, righe=[{"Data": "5/12/2026", "Codice": "A101", "Pezzi": 6}]), "lo stesso codice arrivato un altro giorno e' un altro carico", no(CARICHI, righe=[{"Data": "5/12/2026", "Codice": "A101", "Pezzi": 6}]))
ver("questa riga c'e' gia'" in no(CARICHI, righe=[{"Data": "1/12/2026", "Codice": "A101", "Pezzi": 6}]), "ma lo stesso giorno, con gli stessi pezzi, no")
MOVIMENTI = foglio_di(("Codice", "Pezzi"), ("A101", 6), ("A101", 4), ("B204", 10))
ver(not no(MOVIMENTI, righe=[{"Codice": "A101", "Pezzi": 5}]), "dove i codici si ripetono non e' una riga per codice")
SOCI = foglio_di(("Nome", "E-mail", "Quota"), ("Ada Verdolini", "ada@example.com", 30), ("Bice Mori", "bice@example.com", 30))
ver("(riga 2)" in no(SOCI, righe=[["Ada V.", "ADA@example.com", 35]]) and not no(SOCI, righe=[["Carlo Neri", "carlo@example.com", 30]]), "la stessa e-mail e' la stessa persona")
PRONTO = foglio_di(("N.", "Nome", "Ore"), (1, "Ada", 3), (2, "Bice", 4), (3, None, None), (4, None, None))
ver(not no(PRONTO, righe=[{"N.": 3, "Nome": "Carlo", "Ore": 5}]), "una riga pronta, col solo numero, si riempie", no(PRONTO, righe=[{"N.": 3, "Nome": "Carlo", "Ore": 5}]))
ver("c'e' gia'" in no(foglio_di(("Spesa",), ("Pane",), ("Latte",)), righe=[["pane"]]), "in un elenco di una colonna sola")
t0 = time.process_time()
x = no(foglio_di(("Codice", "Nome", "Pezzi"), *((f"A{i}", f"Articolo {i % 900}", i % 50) for i in range(6000))), righe=[{"Codice": f"A{i}", "Pezzi": 5} for i in range(5000, 5300)])
ver("queste righe ci sono gia'" in x and len(x) < 1500 and time.process_time() - t0 < 6, "trecento righe contro seimila: svelto, e la frase resta corta", (len(x), time.process_time() - t0))

# ================================================================== «quale» come lo riscrive un'AI: il numero con le parole, il nome della colonna, la riga copiata dall'elenco (25/12/2026)

TENNIS = foglio_di(("Giorno", "Ora", "Campo", "Giocatore", "Telefono"), ("venerdì 8 gennaio", "18:00", 1, "Paolo Neri", "333 5550401"), ("sabato 9 gennaio", "9:00", 1, "Giulia Orsini", "333 5550402"), ("sabato 9 gennaio", "10:00", 2, "Marco Testa", "333 5550403"),
                   ("sabato 9 gennaio", "17:00", 2, "Marco Grassi", "333 5550406"), ("lunedì 11 gennaio", "19:00", 1, "Marco Grassi", "333 5550406"))
for quale in ("Marco Grassi riga 5", "riga 5 Marco Grassi", "riga 5: Marco Grassi", "Marco Grassi (riga 5)", "Marco Grassi, sabato, alla riga 5", "Giocatore: Marco Grassi | Ora: 17:00", "Giorno: sabato 9 gennaio, Giocatore: Marco Grassi", "sabato 9 gennaio | 17:00 | Campo: 2 | Giocatore: Marco Grassi | Telefono: 333 5550406",
              "- riga 5: Giorno: sabato 9 gennaio | Ora: 17:00 | Campo: 2 | Giocatore: Marco Grassi | Telefono: 333 5550406", "sabato 9 gennaio 17:00 Marco Grassi", "Marco Grassi sabato 9 gennaio", "Ora: 17:00", "ora = 17:00", "sabato 9 gennaio | 17:00 | 2 | Marco Grassi | 333 5550406", "row 5, Marco Grassi",
              "riga n. 5 | Marco Grassi", "Marco Grassi 17:00", ["Giocatore: Marco Grassi | Giorno: sabato 9 gennaio"]):
    try:
        _n, r, w, _v = fai(TENNIS, "togli", quale=quale)
        ver(r["righe"] == [5] and w.active.max_row == 5, f"«{quale}» e' la riga 5", r["righe"])
    except F.Errore as exc:
        ver(False, f"«{quale}» e' la riga 5", exc)
_n, r, _w, _v = fai(TENNIS, "togli", quale="Giocatore: Marco Grassi", tutte=True)
ver(r["righe"] == [5, 6], "«Giocatore: Marco Grassi», tutte: le sue due", r["righe"])
x = no(TENNIS, "togli", quale="Giocatore: Marco Grassi")
ver("in 2 righe" in x and "riga 5" in x and "riga 6" in x, "senza «tutte» si dice quali sono", x)
x = no(TENNIS, "togli", quale="Marco Grassi riga 4")
ver("la riga 4 non dice «Marco Grassi»" in x and "Marco Testa" in x and "nelle righe 5, 6" in x, "il numero e il nome non vanno d'accordo: si dice, e non si tocca niente", x)
x = no(TENNIS, "togli", quale="riga 4, Paolo Neri")
ver("alla riga 2" in x and "«riga 2»" in x, "con la riga giusta, se e' una", x)
x = no(TENNIS, "togli", quale="Giocatore: Bice Mori")
ver("nessuna riga dice" in x, "chi non c'e' non c'e'", x)
x = no(TENNIS, "togli", quale="Ora: 5:00 | Giocatore: Marco Grassi")
ver("nessuna riga dice" in x, "un'altra ora non e' la sua", x)
_n, r, w, _v = fai(TENNIS, "scrivi", quale="Giocatore: Marco Grassi | Ora: 19:00", colonna="Campo", valore=2)
ver(w.active["C6"].value == 2 and w.active["C5"].value == 2 and r["righe"] == [6], "vale anche per scrivere", r)
_n, r, w, _v = fai(TENNIS, "compila", righe=[{"quale": "Marco Grassi riga 6", "Campo": 2}, {"quale": "Giocatore: Paolo Neri | Ora: 18:00", "Campo": 2}])
ver(w.active["C6"].value == 2 and w.active["C2"].value == 2, "e per riempire", r)
VERE = foglio_di(("Quando", "Ora", "Chi", "Quota"), (datetime.date(2027, 1, 8), datetime.time(18, 0), "Paolo Neri", 12.5), (datetime.date(2027, 1, 9), datetime.time(17, 0), "Marco Grassi", 22), (datetime.date(2027, 1, 11), datetime.time(17, 30), "Marco Grassi", 22),
                 poi=lambda s: [setattr(s[f"{c}{r}"], "number_format", q) for r in (2, 3, 4) for c, q in (("A", "DD/MM/YYYY"), ("B", "HH:MM"), ("D", '#,##0.00\\ "€"'))])
for quale in ("Marco Grassi 17:00", "Ora: 17:00", "Quando: 09/01/2027 | Ora: 17:00 | Chi: Marco Grassi | Quota: 22,00 €", "09/01/2027 | Marco Grassi", "Chi: Marco Grassi, Quando: 9 gennaio 2027"):
    ver(not (x := no(VERE, "togli", quale=quale)) and fai(VERE, "togli", quale=quale)[1]["righe"] == [3], f"con date e ore vere: «{quale}»", x)
STRANI = foglio_di(("Cosa", "Note"), ("Maglia riga 3", "blu"), ("Gonna", "a righe"), ("Sciarpa", "riga 2: finita"), ("Nota: 3", "x: y"))
ver(fai(STRANI, "togli", quale="Maglia riga 3")[1]["righe"] == [2] and fai(STRANI, "togli", quale="Nota: 3")[1]["righe"] == [5], "se il foglio dice proprio quelle parole, valgono come parole")

# ---- il «Totale» sotto ai dati, lasciato vuoto dall'utente: «compila» lo riempie, non ci aggiunge una riga doppia (2/1/2027)
SPESA = (("Cosa", "Da chi", "Prezzo"), ("Cavo", None, None), ("Filtro", None, None), (None, None, None), ("Spedizioni", None, None), ("Totale", None, None))
n, r, w, _v = fai(foglio_di(*SPESA), "compila", righe=[{"Cosa": "Cavo", "Da chi": "Ricambi Nove", "Prezzo": 9.5}, {"Cosa": "Filtro", "Da chi": "Ricambi Nove", "Prezzo": 4}, {"Cosa": "Spedizioni", "Prezzo": 6}, {"Cosa": "Totale", "Prezzo": 19.5}])
ver([w.active[f"C{k}"].value for k in (2, 3, 5, 6)] == [9.5, 4, 6, 19.5] and w.active["A7"].value is None and r["non_trovate"] == [], "il totale va nella riga «Totale» che c'era gia'", r)
CON_CONTO = foglio_di(*SPESA[:5], ("Totale", None, "=SUM(C2:C5)"))
try:
    n, r, w, _v = fai(CON_CONTO, "compila", righe=[{"Cosa": "Cavo", "Prezzo": 9.5}, {"Cosa": "Totale", "Prezzo": 1}])
    ver(str(w.active["C6"].value).startswith("=SUM"), "una formula li' sotto non si tocca", (w.active["C6"].value, r))
except F.Errore as e_:
    ver(True, "una formula li' sotto non si tocca", str(e_))
n, r, w, _v = fai(foglio_di(*SPESA[:5], ("Totale", None, 99)), "compila", righe=[{"Cosa": "Cavo", "Prezzo": 9.5}, {"Cosa": "Totale", "Prezzo": 1}])
ver(w.active["C6"].value == 99 and w.active["C2"].value == 9.5, "e nemmeno un totale scritto a mano", r)

# ================================================================== un foglio grande

GRANDE = a_mano("".join([f'<worksheet xmlns="{CASA}"><sheetData><row r="1">', "".join(f'<c r="{conti.lettera(c)}1" t="s"><v>{c - 1}</v></c>' for c in range(1, 16)), "</row>",
                         *(f'<row r="{i}"><c r="A{i}" s="2"><v>{45000 + i % 700}</v></c><c r="B{i}" t="s"><v>{15 + i % 50}</v></c>' + "".join(f'<c r="{q}{i}" s="3"><v>{(i * k) % 997}</v></c>' for k, q in enumerate("CDEFGHIJKLMN", 1)) + f'<c r="O{i}" t="s"><v>{15 + i % 7}</v></c></row>' for i in range(2, 20002)),
                         '<row r="20002"><c r="A20002" t="str"><v>Totale</v></c>', "".join(f'<c r="{q}20002" s="3"><f>SUM({q}2:{q}20001)</f><v>{sum(i * k % 997 for i in range(2, 20002))}</v></c>' for k, q in enumerate("CDE", 1)), "</row></sheetData></worksheet>"]), testi("Data", "Chi", *(f"Col {i}" for i in range(12)), "Nota", *(f"nome {i}" for i in range(50))))
quanto_ci_mette = {}
for a in ({"che": "aggiungi", "righe": [{"Data": "25/12/2026", "Chi": "Verdolini", "Col 0": "45,90"}]}, {"che": "scrivi", "quale": "riga 19000", "colonna": "Col 1", "valore": "+2"}):
    t0 = time.process_time()
    n, r = F.fai(GRANDE, "grande.xlsx", a)
    quanto_ci_mette[a["che"]] = round(time.process_time() - t0, 2)
    ver([k[0] for k in r["conti"]] == [["C20003"], ["D20002"]][a["che"] == "scrivi"] and r["da_rifare"] == 0, f"ventimila righe e quindici colonne: {a['che']}", (r["conti"], r["da_rifare"]))
ver(max(quanto_ci_mette.values()) < 8, "in pochi secondi", quanto_ci_mette)
ver(all(F._DI_SOTTO.match(x) for x in ("totale", "totale spese", "subtotale", "sub totale", "somma", "saldo", "iva", "da pagare", "resto", "in tutto", "media")) and not any(F._DI_SOTTO.match(x) for x in ("benzina", "restauro mobili", "tv", "mediatore", "ivan", "sommelier")), "sotto ai dati si riempiono i totali, e non un promemoria qualunque")

ver(time.process_time() - INIZIO < 40, "tutta la prova in meno di quaranta secondi di processore", f"{time.process_time() - INIZIO:.1f} s")
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
