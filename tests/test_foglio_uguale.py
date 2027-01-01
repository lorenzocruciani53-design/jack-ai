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


# ---------------------------------------------------------------- dalla revisione dell'1/1/2027
def libro(*pagine, poi=None) -> bytes:
    """(nome, righe)…"""
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in pagine:
        f = w.create_sheet(nome)
        for riga in righe:
            f.append(riga)
    if poi:
        poi(w)
    return file(w)


def copia(dati, da, a, **k):
    """(la pagina nuova, che cosa se ne dice)."""
    n, r = fai(dati, foglio=a, uguale_a=da, **k)
    return (apri(n)[r["foglio"]], nel_foglio.racconto("foglio", r, "x.xlsx")) if n else (None, r)


def valori(g):
    return [list(x) for x in g.iter_rows(values_only=True)]


# gli anni a cavallo, le settimane e i trimestri con l'anno accanto
for da, a in (("2026-2027", "2027-2028"), ("2026-27", "2027-28"), ("Stagione 2025/26", "Stagione 2026/27"), ("1999-2000", "2000-2001"), ("Settimana 3 2026", "Settimana 4 2026"), ("2026 settimana 09", "2026 settimana 10"), ("Settimana 52 2026", ""), ("Trimestre 4 2026", "Trimestre 1 2027"),
              ("Trimestre 2 2026", "Trimestre 3 2026"), ("2° semestre 2026", "1° semestre 2027"), ("2026-03", "2026-04"), ("12-2026", "01-2027"), ("01 Gennaio", "02 Febbraio"), ("Marzo 2026-2027", "Aprile 2026-2027"), ("Dicembre 2026", "Gennaio 2027"), ("Conti 2026", "Conti 2027"), ("Foglio3", "Foglio4"), ("Classe 3 2026-2027", "Classe 3 2027-2028"), ("Reparto 3 2026", ""), ("Spazio 9" * 40, ""), ("Turni 5-11 gennaio", "")):
    ver(U.dopo(da) == a, f"dopo «{da}» viene «{a}»", U.dopo(da))
QUOTE = libro(("2025-2026", [["Quote 2025-2026"], ["In cassa", 50], ["Voce", "Importo"], ["Quote", 100], ["Campo", 20], ["Resta", "=B2+B4-B5"]]), ("2026-2027", [["Quote 2026-2027"], ["In cassa", "='2025-2026'!B6"], ["Voce", "Importo"], ["Quote", 100], ["Campo", 20], ["Resta", "=B2+B4-B5"]]))
g, t = copia(QUOTE, "2026-2027", "2027-2028")
ver(g["A1"].value == "Quote 2027-2028" and g["B2"].value == "='2026-2027'!B6", "l'associazione: due anni insieme, e la cassa dalla pagina di prima", valori(g))
g, t = copia(libro(("2025-26", [["Stagione 2025/26"], ["Voce", "Importo"], ["Luce", 3], ["Gas", 4]])), "2025-26", "2026-27")
ver(g["A1"].value == "Stagione 2026/27", "«2025/26» in cima", g["A1"].value)

# le parole che cambiano, e quelle che non c'entrano
for era, parole, nuovo in (("Turni Mar 2026", {"mar": "apr"}, "Turni Apr 2026"), ("Mar", {"mar": "apr"}, "Mar"), ("mar 19", {"mar": "apr"}, "mar 19"), ("Mar-26", {"mar": "apr"}, "Apr-26"), ("Turni di marzo", {"marzo": "aprile"}, "Turni di aprile"), ("Mutuo 2020-2026", {"2026": "2027"}, "Mutuo 2020-2026"), ("Ricambio 2026/B", {"2026": "2027"}, "Ricambio 2026/B"),
                           ("31 gennaio 2026", {"2026": "2027"}, "31 gennaio 2027"), ("SPESE MARZO", {"marzo": "aprile"}, "SPESE APRILE"), ("Conti 2026 - casa", {"2026": "2027"}, "Conti 2027 - casa"), ("Piano 2026-2027-2028", {"2026": "2027"}, "Piano 2026-2027-2028"), ("Stanza 2026 m²", {"2026": "2027"}, "Stanza 2027 m²")):
    ver(U._detto_con(era, parole) == nuovo, f"«{era}» → «{nuovo}»", U._detto_con(era, parole))
g, t = copia(libro(("Mar 2026", [["Turni Mar 2026"], [], ["Chi", "Lun", "Mar", "Mer", "Gio"], ["Ines", 8, 8, 4, 8], ["Fulvio", 8, 0, 8, 8]])), "Mar 2026", "Apr 2026")
ver([c.value for c in g[3]] == ["Chi", "Lun", "Mar", "Mer", "Gio"] and g["A1"].value == "Turni Apr 2026", "«Lun | Mar | Mer»: martedi' resta martedi'", valori(g))
g, t = copia(libro(("Febbraio", [["Spese di febbraio"], ["Voce", "Gennaio", "Febbraio", "Differenza"], ["Luce", 1, 2, "=C3-B3"], ["Gas", 3, 4, "=C4-B4"]])), "Febbraio", "Marzo")
ver(g["A1"].value == "Spese di marzo" and [c.value for c in g[2]][1:3] == ["Gennaio", "Febbraio"] and "Scritte rimaste" not in t, "i mesi in fila restano tutti", valori(g))
g, t = copia(libro(("2026", [["Voce", "Anno 2025", "Anno 2026", "Differenza"], ["Luce", 1, 2, "=C2-B2"], ["Gas", 3, 4, "=C3-B3"]])), "2026", "2027")
ver([c.value for c in g[1]] == ["Voce", "Anno 2026", "Anno 2027", "Differenza"] and "in queste colonne: Anno 2026, Anno 2027" in t, "due anni a confronto vanno avanti insieme", t)
g, t = copia(libro(("2026", [["Conti 2026"], [], ["Voce", "Importo"], ["Saldo 2024", 5], ["Saldo 2025", 6], ["Saldo 2026", 7]])), "2026", "2027")
ver([c.value for c in g["A"]] == ["Conti 2027", None, "Voce", "Saldo 2024", "Saldo 2025", "Saldo 2026"], "una storia, un anno sotto l'altro, resta com'e'", valori(g))

# le voci: i giorni da 1 a 31, i nomi dei turni, gli orari scritti come testo
MESE = [["Ore di gennaio"], ["Giorno", "Ore", "Straordinari"], *[[k, 8, k % 3] for k in range(1, 32)], ["Totale", "=SUM(B3:B33)", "=SUM(C3:C33)"]]
g, t = copia(libro(("Gennaio", MESE)), "Gennaio", "Febbraio")
ver([g.cell(y, 1).value for y in range(3, 34)] == list(range(1, 32)) and all(g.cell(y, x).value is None for y in range(3, 34) for x in (2, 3)) and g["B34"].value == "=SUM(B3:B33)", "i giorni da 1 a 31 restano, le ore no", valori(g)[:4])
g, t = copia(libro(("Gennaio", [["Giorno", "Entrata", "Uscita", "Ore"], *[[k, "8:00", "17:00", 8] for k in range(1, 32)]])), "Gennaio", "Febbraio")
ver(g["A5"].value == 4 and all(g.cell(5, x).value is None for x in (2, 3, 4)), "«8:00» e «17:00» scritti come testo si svuotano", valori(g)[:3])
g, t = copia(libro(("Settimana 1", [["Giorno", "Mattina", "Pomeriggio", "Ore"], ["Lunedì", "Ines", "Ugo", 8], ["Martedì", "Ugo", "Fulvio", 8], ["Mercoledì", "Fulvio", "Ines", 7]])), "Settimana 1", "Settimana 2")
ver([c.value for c in g["A"]] == ["Giorno", "Lunedì", "Martedì", "Mercoledì"] and all(g.cell(y, x).value is None for y in (2, 3, 4) for x in (2, 3, 4)), "i turni con le ore: via anche i nomi", valori(g))
g, t = copia(libro(("2026", [["N.", "Voce", "Importo"], [1, "Luce", 30], [2, "Gas", 40], [3, "Acqua", 50]])), "2026", "2027")
ver(valori(g)[1:] == [[1, "Luce", None], [2, "Gas", None], [3, "Acqua", None]] and "Sono rimaste scritte le colonne N., Voce" in t, "«N. | Voce | Importo»: restano le prime due, e si dice", (valori(g), t))
g, t = copia(libro(("2026", [["Voce", "Scadenza", "Importo"], ["Bollo", "ogni anno", 10], ["Mutuo", "ogni mese", 20], ["Luce", "ogni due mesi", 20]])), "2026", "2027")
ver(g["B3"].value == "ogni mese" and g["C3"].value is None and "Sono rimaste scritte le colonne Voce, Scadenza" in t, "«Voce | Scadenza | Importo»: la scadenza resta, e si dice", t)
g, t = copia(libro(("2026", [["Articolo", "Codice", "Quanti"], ["Viti", 410, 3], ["Dadi", 377, 4], ["Chiodi", 902, 5]])), "2026", "2027")
ver(g["A2"].value == "Viti" and g["C2"].value is None and "rimaste scritte" not in t, "con una voce sola non si aggiunge niente", t)


# le tabelle di Excel: cambia il nome della tabella, e solo quello
def con_tabella(nome, zona, dove="2026"):
    return lambda w: w[dove].add_table(Table(displayName=nome, ref=zona))


g, t = copia(libro(("2026", [["Voce", "Spese"], ["Luce", 30], ["Gas", 40], [], ["Totale", "=SUM(Spese[Spese])"]]), poi=con_tabella("Spese", "A1:B3")), "2026", "2027")
ver(g["B5"].value == "=SUM(Spese_2027[Spese])", "tabella «Spese» con la colonna «Spese»", g["B5"].value)
g, t = copia(libro(("Spese 2025", [["Voce", "Importo"], ["Luce", 30], ["Gas", 40], ["Resta", 9]]), ("Spese 2026", [["Voce", "Importo", None, "Riporto 2025", "='Spese 2025'!B4"], ["Luce", 30], ["Gas", 40], [], ["Totale", "=E1+SUM(Spese[Importo])", "=ROWS(Spese)"]]), poi=con_tabella("Spese", "A1:B3", "Spese 2026")), "Spese 2026", "Spese 2027")
ver((g["E1"].value, g["B5"].value, g["C5"].value) == ("='Spese 2026'!B4", "=E1+SUM(Spese_2027[Importo])", "=ROWS(Spese_2027)"), "tabella «Spese» nella pagina «Spese 2026»", (g["E1"].value, g["B5"].value, g["C5"].value))
ver("c'e' ancora scritto: D1 («Riporto 2025»)" in t and "«Spese 2025» adesso guardano «Spese 2026»: E1" in t, "«Riporto 2025», accanto a una formula che adesso guarda il 2026, si dice", t)
g, t = copia(libro(("2026", [["Voce", "Dove", "Importo"], ["Luce", "Casa", 30], ["Gas", "Negozio", 40], [], ["Casa", '=SUMIFS(Casa[Importo],Casa[Dove],"Casa")']]), poi=con_tabella("Casa", "A1:C3")), "2026", "2027")
ver(g["B5"].value == '=SUMIFS(Casa_2027[Importo],Casa_2027[Dove],"Casa")', "fra virgolette «Casa» resta «Casa»", g["B5"].value)
g, t = copia(libro(("2026", [["Voce", "Importo"], ["Luce", 30], ["Gas", 40], [], ["Totale", "=SUM(Conti2026[Importo])"]]), poi=con_tabella("Conti_2026", "A1:B3")), "2026", "2027")
ver(g is None or "Conti2026" in str(g["B5"].value), "una formula gia' rotta non ferma la copia")
g, t = copia(libro(("2026", [["Voce", "Importo"], ["Luce", 30], ["Gas", 40], [], ["Totale", "=SUM(Conti_2026[Importo])"]]), poi=con_tabella("Conti_2026", "A1:B3")), "2026", "2027")
ver(list(g.tables) == ["Conti_2027"] and g["B5"].value == "=SUM(Conti_2027[Importo])", "«Conti_2026» diventa «Conti_2027»", list(g.tables))
# e se una formula nuova guardasse qualcosa che non c'e', non si scrive niente
vera = U._Copia._tradotta
U._Copia._tradotta = lambda s, t: (vera(s, t)[0].replace("[Importo]", "[Importi]"), False, [], [])
ver("la colonna «importi»" in copia(libro(("2026", [["Voce", "Importo"], ["Luce", 30], ["Gas", 40], [], ["Totale", "=SUM(Spese[Importo])"]]), poi=con_tabella("Spese", "A1:B3")), "2026", "2027")[1], "una colonna che non c'e' ferma tutto")
U._Copia._tradotta = lambda s, t: (vera(s, t)[0].replace("'2026'", "'2062'"), False, [], [])
ver("la pagina «2062»" in copia(PRIMA, "2026", "2027")[1], "e anche una pagina che non c'e'", copia(PRIMA, "2026", "2027")[1])
U._Copia._tradotta = vera


# i nomi dati alle caselle
def coi_nomi(w):
    from openpyxl.workbook.defined_name import DefinedName
    w.defined_names["Tetto"] = DefinedName("Tetto", attr_text="'2026'!$B$2")
    w.defined_names["Doppio"] = DefinedName("Doppio", attr_text="Tetto*2")
    w.defined_names["Iva"] = DefinedName("Iva", attr_text="Dati!$B$1")
    w["2026"].defined_names["Aliquota"] = DefinedName("Aliquota", attr_text="'2026'!$B$1")


n, r = fai(libro(("Dati", [["Iva", 0.22]]), ("2026", [["Aliquota", 0.1], ["Tetto", 900], ["Voce", "Importo", "Tasse", "Resta", "Iva"], ["Luce", 10, "=B4*Aliquota", "=Tetto-B4", "=B4*Iva+Doppio"], ["Gas", 20, "=B5*Aliquota", "=Tetto-B5", "=B5*Iva+Doppio"]]), poi=coi_nomi), foglio="2027", uguale_a="2026")
w = apri(n)
ver({k: v.attr_text for k, v in w["2027"].defined_names.items()} == {"Aliquota": "'2027'!$B$1", "Tetto": "'2027'!$B$2", "Doppio": "Tetto*2"}, "la pagina nuova ha i suoi nomi", {k: v.attr_text for k, v in w["2027"].defined_names.items()})
ver({k: v.attr_text for k, v in w.defined_names.items()} == {"Tetto": "'2026'!$B$2", "Doppio": "Tetto*2", "Iva": "Dati!$B$1"} and w["2026"].defined_names["Aliquota"].attr_text == "'2026'!$B$1", "quelli di prima restano, e quelli di altre pagine non si toccano")
v = apri(n, data_only=True)["2027"]
ver(v["C4"].value == 0 and v["D4"].value == 900, "e i conti tornano", (v["C4"].value, v["D4"].value))

# una pagina gia' vuota si copia lo stesso: aprile da marzo, fatto un attimo fa. E «il mese prima», nelle formule, va avanti
n, r = fai(libro(("Gennaio", [["Spese di gennaio"], ["Da prima", 50], ["Voce", "Importo"], ["Luce", 3], ["Gas", 4], ["Resta", "=B2-B4-B5"]]), ("Febbraio", [["Spese di febbraio"], ["Da prima", "=Gennaio!B6"], ["Voce", "Importo"], ["Luce", 3], ["Gas", 4], ["Resta", "=B2-B4-B5"]])), foglio="Marzo", uguale_a="Febbraio")
g, t = copia(n, "Marzo", "Aprile")
ver(g is not None and [g[x].value for x in ("A1", "B2", "A4", "B4", "B6")] == ["Spese di aprile", "=Marzo!B6", "Luce", None, "=B2-B4-B5"] and "Svuotate" not in t, "aprile da marzo, che e' gia' vuoto", g and valori(g))
ver("niente che so riconoscere" in copia(libro(("Gennaio", [["Modulo delle ore"], [], ["Firma del responsabile"]])), "Gennaio", "Febbraio")[1], "un foglio senza niente da svuotare si ferma, e dice che fare")

# quello che parla ancora di prima si dice, e non si cambia
g, t = copia(libro(("Movimenti", [["Voce", "Importo", "Anno"], ["Luce", 30, 2026], ["Gas", 40, 2026]]), ("2026", [["Voce", "Previsto", "Speso"], ["Luce", 50, "=SUMIFS(Movimenti!B:B,Movimenti!A:A,A2,Movimenti!C:C,2026)"], ["Gas", 60, "=SUMIFS(Movimenti!B:B,Movimenti!A:A,A3,Movimenti!C:C,2026)"], [], ["Tutto", "=INDIRECT(\"'2026'!B2\")", "=B2*12"]])), "2026", "2027")
ver(g["C2"].value.endswith(",2026)") and "hanno scritto dentro 2026" in t and "C2 (=SUMIFS(" in t and "B5 (=INDIRECT(" in t and "C5 (" not in t, "l'anno dentro alle formule", t)
g, t = copia(libro(("Gennaio", [["Voce", "Importo"], ["Luce", 1], ["Gas", 2], ["Resta", 7]]), ("Febbraio", [["Da prima", "=Gennaio!B4"], ["Voce", "Importo"], ["Luce", 1], ["Gas", 2]])), "Febbraio", "Aprile")
ver(g["B1"].value == "=Gennaio!B4" and "guardano ancora le stesse altre pagine di prima: B1 («Gennaio»)" in t, "aprile fatto da febbraio guarda ancora gennaio", t)
g, t = copia(libro(("Listino", [["Viti", 2]]), ("2026", [["Voce", "Importo"], ["Viti", "=Listino!B1"], ["Dadi", 3], ["Chiodi", 4]])), "2026", "2027")
ver(g["B2"].value == "=Listino!B1" and "guardano" not in t, "il listino e' giusto che resti quello", t)
g, t = copia(libro(("2025", [["Voce", "Importo"], ["Luce", 3], ["Gas", 4]]), ("2026", [["Voce", "Importo"], ["Luce", 3], ["Gas", 4]])), "2026", "2027")
ver("guardano" not in t and ": ." not in t, "se nessuna formula guardava la pagina di prima non si dice niente", t)
g, t = copia(libro(("2026", [["Voce", 2025, 2026], ["Luce", 3, 4], ["Gas", 4, 5]])), "2026", "2027")
ver([c.value for c in g[1]] == ["Voce", 2025, 2026] and "sono ancora quelli di prima: B1 (2025), C1 (2026)" in t, "gli anni scritti come numeri in cima alle colonne", t)


def stampa(w):
    f = w["2026"]
    f.oddHeader.center.text, f.oddFooter.right.text, f.row_dimensions[3].hidden, f.column_dimensions["D"].hidden = "Conti di casa 2026", "Pagina &P", True, True


CASA = [["Voce", "Importo", "Note", "Codice"], ["Luce", 3, None, 7], ["Gas", 4, None, 8]]
g, t = copia(libro(("2026", CASA), poi=stampa), "2026", "2027")
ver("c'e' ancora scritto: «Conti di casa 2026»" in t and "Pagina" not in t and g.oddHeader.center.text == "Conti di casa 2026", "l'intestazione di stampa", t)
ver("come in quella di prima: la riga 3 e la colonna D" in t, "righe e colonne nascoste", t)
b = io.BytesIO()
with zipfile.ZipFile(io.BytesIO(libro(("2026", CASA)))) as da, zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as a:
    for z in da.infolist():
        a.writestr(z, da.read(z))
    a.writestr("xl/worksheets/_rels/sheet1.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/pivotTable" Target="../pivotTables/pivotTable1.xml"/></Relationships>')
    a.writestr("xl/pivotTables/pivotTable1.xml", '<?xml version="1.0"?><pivotTableDefinition xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" name="P" cacheId="1"><location ref="A1:B3" firstHeaderRow="1" firstDataRow="1" firstDataCol="1"/></pivotTableDefinition>')
ver("Non copiati: la tabella pivot" in nel_foglio.racconto("foglio", fai(b.getvalue(), foglio="2027", uguale_a="2026")[1], "x.xlsx"), "la tabella pivot non si copia, e si dice")
t = copia(libro(("2026", CASA)), "2026", "2027")[1]
ver(not any(p in t for p in ("ancora", "Nascosto", "Non copiati", "guardano", "rimaste")), "un foglio semplice: niente avvisi", t)
g, t = copia(PRIMA, "2026", "2027", resta="tutto")
ver(g["A1"].value == "Conti di casa 2026" and g["B6"].value == 100 and "Scritte rimaste com'erano: A1 («Conti di casa 2026»)" in t and g["B2"].value == "='2026'!M10", "una copia per il 2027: i numeri restano, e si dice che cosa parla del 2026", t)

fine()
