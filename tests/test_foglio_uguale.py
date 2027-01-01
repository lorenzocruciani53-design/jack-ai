"""«La pagina 2027 uguale a quella del 2026, con le caselle vuote» (app/foglio_uguale.py). Senza rete e senza Excel: si rilegge con openpyxl."""
import io
import re
import time
import zipfile

import openpyxl
from casa_finta import fine, ver
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table

from app import foglio, foglio_nuovo, nel_foglio
from app import foglio_uguale as U

MESI = "Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre".split()

for da, a in (("2026", "2027"), ("Gennaio", "Febbraio"), ("Dicembre 2026", "Gennaio 2027"), ("2026 dicembre", "2027 gennaio"), ("Settimana 09", "Settimana 10"), ("Ott-26", "Nov-26"), ("Dic-26", "Gen-27"), ("Conti 2026", "Conti 2027"), ("GENNAIO", "FEBBRAIO"), ("Spese", ""), ("Gennaio Febbraio", "")):
    ver(U.dopo(da) == a, f"dopo «{da}» viene «{a}»", U.dopo(da))


def file(w) -> bytes:
    b = io.BytesIO()
    w.save(b)
    return foglio.riempi_conti(b.getvalue())


def conti(di_piu=None) -> bytes:
    w = openpyxl.Workbook()
    w.remove(w.active)
    for anno in (2025, 2026):
        f = w.create_sheet(str(anno))
        for riga in ([f"Conti di casa {anno}"], ["In cassa a inizio anno", 1480 if anno == 2025 else "='2025'!M10"], ["Tetto al mese", 900], ["Voce", *MESI, "Totale"], ["USCITE"]):
            f.append(riga)
        for v in ("Affitto", "Spesa", "Scuola"):
            f.append([v, *[100 + i for i in range(12)]])
        f.append(["Totale uscite", *[f"=SUM({L(k)}6:{L(k)}8)" for k in range(2, 14)]])
        f.append(["In cassa a fine mese", "=B2-B9", *[f"={L(k - 1)}10-{L(k)}9" for k in range(3, 14)]])
        for y in range(6, 10):
            f.cell(y, 14).value = f"=SUM(B{y}:M{y})"
        f["A1"].font, f["A4"].fill, f.freeze_panes, f.print_title_rows = Font(bold=True, size=16), PatternFill("solid", fgColor="FFCFE2F3"), "B5", "1:4"
        f.column_dimensions["A"].width, f["B6"].number_format = 30, '#,##0.00 "€"'
        f.conditional_formatting.add("B9:M9", CellIsRule(operator="greaterThan", formula=[f"'{anno}'!$B$3"], font=Font(color="FFFF0000")))
        if di_piu:
            di_piu(f)
    w.active = 1
    return file(w)


def fai(dati, **a):
    try:
        return foglio_nuovo.fai(dati, "x.xlsx", {"che": "foglio", **a})
    except foglio.Errore as exc:
        return b"", str(exc)


def apri(dati, **k):
    return openpyxl.load_workbook(io.BytesIO(dati), **k)


PRIMA = conti()
n, r = fai(PRIMA, foglio="2027", uguale_a="2026")
w = apri(n)
g, s = w["2027"], w["2026"]
ver(w.sheetnames == ["2025", "2026", "2027"], "in fondo agli altri", w.sheetnames)
ver(g["A1"].value == "Conti di casa 2027" and g["A1"].font.b and g["A1"].font.sz == 16, "il titolo col suo vestito")
ver([c.value for c in g["A"]] == ["Conti di casa 2027", *[c.value for c in s["A"]][1:]], "le stesse voci")
ver(all(g.cell(y, x).value is None for y in (6, 7, 8) for x in range(2, 14)), "le caselle da riempire sono vuote")
ver(g["B6"].number_format == '#,##0.00 "€"' and g["A4"].fill.fgColor.rgb == "FFCFE2F3" and g.column_dimensions["A"].width == 30 and g.freeze_panes == "B5" and g.print_title_rows == "$1:$4", "formati, colori, larghezze, riquadri e stampa")
ver(g["B2"].value == "='2026'!M10", "in cassa: la fine della pagina da cui si copia", g["B2"].value)
ver(all(g.cell(y, x).value == s.cell(y, x).value for y in (9, 10) for x in range(2, 15) if (y, x) != (10, 14)) and g["N6"].value == "=SUM(B6:M6)", "le formule")
v = apri(n, data_only=True)
ver(v["2027"]["B2"].value == v["2026"]["M10"].value == v["2027"]["M10"].value, "i conti sono gia' fatti", (v["2027"]["B2"].value, v["2026"]["M10"].value))
ver([x.formula for z in g.conditional_formatting for x in z.rules] == [["'2027'!$B$3"]], "le regole dei colori guardano la pagina nuova", [x.formula for z in g.conditional_formatting for x in z.rules])
ver(r["rimasti"] == ["B3 «Tetto al mese»: 900"], "il tetto al mese resta, e si dice", r["rimasti"])
with zipfile.ZipFile(io.BytesIO(PRIMA)) as a, zipfile.ZipFile(io.BytesIO(n)) as b:
    ver(all(a.read(x) == b.read(x) for x in a.namelist() if "/worksheets/" in x), "le altre pagine sono le stesse, byte per byte")
ver(not g.sheet_view.tabSelected, "la pagina nuova non e' quella aperta: due scelte insieme si cambierebbero insieme", [f.sheet_view.tabSelected for f in w.worksheets])
t = nel_foglio.racconto("foglio", r, "Documenti/x.xlsx")
ver("Svuotate 36 caselle" in t and "«2025» adesso guardano «2026»: B2" in t and "Tetto al mese" in t and "None" not in t, "il racconto", t)
ver("Aggiunto" not in nel_foglio.racconto("foglio", r, "Documenti/x.xlsx", farei=True), "la prova non dice di averlo fatto")

n, r = fai(PRIMA, foglio="Prova", uguale_a="2026", resta="tutto")
ver(apri(n)["Prova"]["B6"].value == 100 and apri(n)["Prova"]["A1"].value == "Conti di casa 2026" and apri(n)["Prova"]["B2"].value == "='2025'!M10" and not r["svuotate"], "una copia intera resta uguale")
n, r = fai(PRIMA, foglio="2027", uguale_a="2026", vuote=["B3"])
ver(apri(n)["2027"]["B3"].value is None, "anche una casella detta a parte")
for a, dice in (({"foglio": "2026", "uguale_a": "2025"}, "c'e' gia'"), ({"foglio": "2027", "uguale_a": "2031"}, "Ci sono: «2025», «2026»"), ({"foglio": "2027", "uguale_a": "2026", "resta": "boh"}, "resta")):
    ver(dice in fai(PRIMA, **a)[1], f"si ferma: {dice}", fai(PRIMA, **a)[1])

# un registro: si ricomincia, e i nomi delle righe non ci sono
w = openpyxl.Workbook()
f = w.active
f.title = "Gennaio 2026"
import datetime  # noqa: E402

for riga in (["Spese di gennaio 2026"], [], ["Data", "Che cosa", "Importo", "Note"], [datetime.date(2026, 1, 4), "Pane", 3.5, "forno"], [datetime.date(2026, 1, 9), "Luce", 61, None], [datetime.date(2026, 1, 12), "Gas", 80, None], ["Totale", None, "=SUM(C4:C6)", None]):
    f.append(riga)
n, r = fai(file(w), foglio="Febbraio 2026", uguale_a="Gennaio 2026")
g = apri(n)["Febbraio 2026"]
ver(g["A1"].value == "Spese di febbraio 2026" and [c.value for c in g[3]] == ["Data", "Che cosa", "Importo", "Note"] and all(c.value is None for y in (4, 5, 6) for c in g[y]) and g["A7"].value == "Totale" and g["C7"].value == "=SUM(C4:C6)", "un registro ricomincia da vuoto", list(g.iter_rows(values_only=True)))

# i turni: solo nomi, resta la prima colonna
w = openpyxl.Workbook()
f = w.active
f.title = "Settimana 1"
for riga in (["Giorno", "Mattina", "Pomeriggio"], ["Lunedì", "Ines", "Ugo"], ["Martedì", "Ugo", "Fulvio"], ["Mercoledì", "Fulvio", "Ines"]):
    f.append(riga)
n, r = fai(file(w), foglio="Settimana 2", uguale_a="settimana 1")
g = apri(n)["Settimana 2"]
ver([c.value for c in g["A"]] == ["Giorno", "Lunedì", "Martedì", "Mercoledì"] and g["B2"].value is None and g["C4"].value is None and g["B1"].value == "Mattina", "i turni: restano i giorni", list(g.iter_rows(values_only=True)))


# grafici, commenti, tendine, collegamenti, e una tabella di Excel
def ricco(f):
    c = BarChart()
    c.add_data(Reference(f, min_col=2, max_col=13, min_row=9), from_rows=True)
    f.add_chart(c, "A20")
    f["A6"].comment = Comment("si paga il 5", "Ines")
    f["A7"].hyperlink = "https://example.com/spesa"
    d = DataValidation(type="whole", formula1="0", formula2=f"'{f.title}'!$B$3", operator="between")
    d.add("B6:M8")
    f.add_data_validation(d)


n, r = fai(conti(ricco), foglio="2027", uguale_a="2026")
g = apri(n)["2027"]
ver(r["senza"] == ["i grafici e le immagini", "i commenti"] and not g._charts and g["A6"].comment is None, "grafici e commenti non si copiano, e si dice", r["senza"])
ver(g.data_validations.dataValidation[0].formula2 == "'2027'!$B$3", "le tendine guardano la pagina nuova")
ver(len(apri(n)["2026"]._charts) == 1 and apri(n)["2026"]["A6"].comment is not None, "nella pagina di prima ci sono ancora")
w = openpyxl.Workbook()
f = w.active
f.title = "2026"
for riga in (["Cliente", "Ore", "Prezzo", "Totale"], ["Verdolini", 3, 20, "=Lavori[[#This Row],[Ore]]*Lavori[[#This Row],[Prezzo]]"], ["Salici", 5, 22, "=Lavori[[#This Row],[Ore]]*Lavori[[#This Row],[Prezzo]]"]):
    f.append(riga)
f["F1"] = "=SUM(Lavori[Totale])"
f.add_table(Table(displayName="Lavori", ref="A1:D3"))
n, r = fai(file(w), foglio="2027", uguale_a="2026")
w = apri(n)
g = w["2027"]
ver(list(g.tables) == ["Lavori_2027"] and list(w["2026"].tables) == ["Lavori"] and g.tables["Lavori_2027"].id != w["2026"].tables["Lavori"].id, "la tabella di Excel ha il suo nome", list(g.tables))
ver(g["F1"].value == "=SUM(Lavori_2027[Totale])" and "Lavori_2027[[#This Row],[Ore]]" in g["D2"].value and w["2026"]["F1"].value == "=SUM(Lavori[Totale])", "e le formule guardano la sua", (g["F1"].value, g["D2"].value))
ver(g["A2"].value == "Verdolini" and g["B2"].value is None, "coi clienti, senza le ore")

# come la scrive Excel: una formula condivisa, che nelle altre caselle e' solo un numero, la stampante, e il numero unico della pagina
def da_excel(x: str) -> str:
    x = re.sub(r'<c r="B9"([^>]*)><f>[^<]*</f>', r'<c r="B9"\1><f t="shared" ref="B9:M9" si="0">SUM(B6:B8)</f>', x)
    for k in "CDEFGHIJKLM":
        x = re.sub(rf'<c r="{k}9"([^>]*)><f>[^<]*</f>', rf'<c r="{k}9"\1><f t="shared" si="0"/>', x)
    x = x.replace("<worksheet ", '<worksheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" xmlns:x14ac="http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac" '
                  'xmlns:xr="http://schemas.microsoft.com/office/spreadsheetml/2014/revision" mc:Ignorable="x14ac xr" xr:uid="{00000000-0001-0000-0100-000000000000}" ', 1)
    return re.sub(r"(<pageMargins[^>]*/>)", r'\1<pageSetup paperSize="9" orientation="landscape" r:id="rId1"/>', re.sub(r'<row r="(\d+)"', r'<row r="\1" spans="1:14" x14ac:dyDescent="0.25"', x))


b = io.BytesIO()
with zipfile.ZipFile(io.BytesIO(PRIMA)) as da, zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as a:
    for z in da.infolist():
        a.writestr(z, da_excel(da.read(z).decode()).encode() if z.filename == "xl/worksheets/sheet2.xml" else da.read(z))
    a.writestr("xl/worksheets/_rels/sheet2.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/printerSettings" '
               'Target="../printerSettings/printerSettings1.bin"/></Relationships>')
    a.writestr("xl/printerSettings/printerSettings1.bin", b"abc")
n, r = fai(b.getvalue(), foglio="2027", uguale_a="2026")
x = zipfile.ZipFile(io.BytesIO(n)).read("xl/worksheets/sheet3.xml").decode()
ver([c.value for c in apri(n)["2027"][9]][1:4] == ["=SUM(B6:B8)", "=SUM(C6:C8)", "=SUM(D6:D8)"] and apri(n, data_only=True)["2027"]["M10"].value == v["2026"]["M10"].value, "le formule condivise restano, e si contano")
ver("r:id" not in x and "xr:uid" not in x and 'orientation="landscape"' in x, "via la stampante e il numero unico, resta come si stampa")

inizio = time.process_time()
w = openpyxl.Workbook()
f = w.active
f.title = "2026"
f.append(["Voce", *MESI])
for k in range(1500):
    f.append([f"Voce {k}", *range(12)])
n, r = fai(file(w), foglio="2027", uguale_a="2026")
ver(r["svuotate"] == 18000 and time.process_time() - inizio < 12, "anche un foglio lungo", round(time.process_time() - inizio, 1))
fine()
