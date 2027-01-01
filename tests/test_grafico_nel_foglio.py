"""«Mi fai lì dentro un grafico a colonne dei consumi?» (1/1/2027): un grafico dentro a un Excel che c'e' gia'. Il file scritto si rilegge con openpyxl, gli elementi devono stare nell'ordine dello schema di Excel
(che altrimenti dice che il file e' rovinato), e gli altri pezzi devono restare uguali byte per byte.

    python tests/test_grafico_nel_foglio.py"""
import calendar
import datetime
import io
import re
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import casa_finta as C
from casa_finta import DOC, pulita, usa, ver

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.chartspace import ChartSpace
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image
from openpyxl.formatting.rule import DataBarRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.table import Table
from PIL import Image as Foto

from app import foglio, grafico_nel_foglio as G, nel_foglio, pronti_fogli, strumenti_ai

# ------------------------------------------------------------------ l'ordine che vuole Excel (ECMA-376, parte 1: dml-chart.xsd, sml.xsd)
_ASSE = "axId scaling delete axPos majorGridlines minorGridlines title numFmt majorTickMark minorTickMark tickLblPos spPr txPr crossAx crosses crossesAt"
ORDINE = {k: v.split() for k, v in {
    "chartSpace": "date1904 lang roundedCorners AlternateContent style clrMapOvr pivotSource protection chart spPr txPr externalData printSettings userShapes extLst",
    "chart": "title autoTitleDeleted pivotFmts view3D floor sideWall backWall plotArea legend plotVisOnly dispBlanksAs extLst", "title": "tx layout overlay spPr txPr",
    "plotArea": "layout barChart lineChart pieChart catAx valAx dTable spPr", "barChart": "barDir grouping varyColors ser dLbls gapWidth overlap serLines axId", "lineChart": "grouping varyColors ser dLbls dropLines hiLowLines upDownBars marker smooth axId",
    "pieChart": "varyColors ser dLbls firstSliceAng", "ser/barChart": "idx order tx spPr invertIfNegative pictureOptions dPt dLbls trendline errBars cat val shape", "ser/lineChart": "idx order tx spPr marker dPt dLbls trendline errBars cat val smooth",
    "ser/pieChart": "idx order tx spPr explosion dPt dLbls cat val", "dPt": "idx invertIfNegative marker bubble3D explosion spPr",
    "dLbls": "dLbl delete numFmt spPr txPr dLblPos showLegendKey showVal showCatName showSerName showPercent showBubbleSize separator showLeaderLines leaderLines", "catAx": f"{_ASSE} auto lblAlgn lblOffset tickLblSkip tickMarkSkip noMultiLvlLbl",
    "valAx": f"{_ASSE} crossBetween majorUnit minorUnit dispUnits", "scaling": "logBase orientation max min", "legend": "legendPos legendEntry layout overlay spPr txPr", "marker/ser": "symbol size spPr", "strRef": "f strCache", "numRef": "f numCache",
    "strCache": "ptCount pt", "numCache": "formatCode ptCount pt", "txPr": "bodyPr lstStyle p", "rich": "bodyPr lstStyle p", "ln": "noFill solidFill prstDash round headEnd tailEnd", "spPr": "xfrm prstGeom noFill solidFill ln",
    "worksheet": "sheetPr dimension sheetViews sheetFormatPr cols sheetData sheetCalcPr sheetProtection protectedRanges scenarios autoFilter sortState dataConsolidate customSheetViews mergeCells phoneticPr conditionalFormatting dataValidations "
                 "hyperlinks printOptions pageMargins pageSetup headerFooter rowBreaks colBreaks customProperties cellWatches ignoredErrors smartTags drawing legacyDrawing legacyDrawingHF picture oleObjects controls webPublishItems tableParts extLst",
    "twoCellAnchor": "from to sp grpSp graphicFrame cxnSp pic contentPart clientData", "from": "col colOff row rowOff", "to": "col colOff row rowOff", "graphicFrame": "nvGraphicFramePr xfrm graphic"}.items()}


def fuori_posto(x: bytes) -> list[str]:
    """Gli elementi che Excel non si aspetterebbe li', o in quell'ordine."""
    no = []

    def guarda(e, sopra=""):
        nome = e.tag.rpartition("}")[2]
        figli = [f.tag.rpartition("}")[2] for f in e]
        if voluto := ORDINE.get(f"{nome}/{sopra}") or ORDINE.get(nome):
            posti = [voluto.index(f) if f in voluto else -1 for f in figli]
            if -1 in posti or posti != sorted(posti):
                no.append(f"{nome}: {figli}")
        for f in e:
            guarda(f, nome)
    guarda(ET.fromstring(x))
    return no


def salvato(wb) -> bytes:
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def tabella(righe, titolo="Dati", da=1) -> bytes:
    wb = openpyxl.Workbook()
    wb.active.title = titolo
    for r, riga in enumerate(righe, da):
        for c, v in enumerate(riga, 1):
            if v is not None:
                wb.active.cell(r, c, v)
    return salvato(wb)


def rifatto(dati: bytes, cambia: dict) -> bytes:
    """Lo stesso zip, con qualche pezzo cambiato: {nome: funzione sul testo, o il contenuto di un pezzo in piu'}."""
    b, visti = io.BytesIO(), set()
    with zipfile.ZipFile(io.BytesIO(dati)) as da, zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as a:
        for v in da.infolist():
            x = da.read(v)
            if v.filename in cambia:
                visti.add(v.filename)
                x = cambia[v.filename](x.decode()).encode()
            a.writestr(v, x)
        for n in cambia.keys() - visti:
            a.writestr(n, cambia[n])
    return b.getvalue()


def pezzi(dati: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(dati)) as z:
        return {n: z.read(n) for n in z.namelist()}


def fai(dati: bytes, file="x.xlsx", **a):
    """(il file nuovo, com'e' andata); (None, l'errore)."""
    try:
        d, r = G.fai(dati, file, a)
        return d, G.racconto(r, "Documenti/x.xlsx")
    except foglio.Errore as exc:
        return None, str(exc)


def grafici(dati: bytes, nome: str) -> list:
    return openpyxl.load_workbook(io.BytesIO(dati))[nome]._charts


def in_ordine(prima: bytes, dopo: bytes | None, come: str, toccati=()) -> None:
    """I pezzi di prima uguali (tranne i legami, i tipi, e quelli detti), quelli nuovi nell'ordine dello schema, e i valori dei grafici accettati da chi conosce lo schema."""
    if not dopo:
        return ver(False, f"{come}: il grafico c'e'")
    p, d = pezzi(prima), pezzi(dopo)
    cambiati = {n for n in p if p[n] != d.get(n)}
    ver(cambiati <= {"[Content_Types].xml", *toccati}, f"{come}: il resto del file e' uguale byte per byte", cambiati)
    no = [x for n in d if re.search(r"(?:charts/chart|drawings/drawing|worksheets/sheet)\d+\.xml$", n) and (n not in p or p[n] != d[n]) for x in fuori_posto(d[n])]
    ver(not no, f"{come}: gli elementi sono nell'ordine dello schema", no)
    for n in d.keys() - p.keys():
        if "/charts/chart" in n:
            ChartSpace.from_tree(ET.fromstring(d[n]))   # un valore che lo schema non conosce qui da' errore


def cache(dati: bytes, che: str, n=1) -> list[str]:
    """I valori scritti dentro al grafico: quelli che si vedono in un'anteprima."""
    x = pezzi(dati)[f"xl/charts/chart{n}.xml"].decode()
    return [v for m in re.findall(rf"<c:{che}>(.*?)</c:{che}>", x, re.S)[:1] for v in re.findall(r"<c:pt [^>]*><c:v>([^<]*)</c:v>", m)]


# ------------------------------------------------------------------ la richiesta vera: le letture della luce
LETTURE = (10000, 10900, 11750, 12600, 13400, 14300, 15400, 16700, 18041, 19100, 20000, 20850, 21800)


def la_luce() -> bytes:
    """I titoli alla riga 3, sotto a un titolo in caselle unite; la prima lettura senza consumo; i consumi sono formule che nessuno ha ancora calcolato; in fondo il totale."""
    wb = openpyxl.Workbook()
    w = wb.active
    w.title = "Contatore"
    w["A1"] = "Letture della luce, Bar Aurora"
    w.merge_cells("A1:C1")
    for c, t in enumerate(("Mese", "Lettura", "Consumo (kWh)"), 1):
        w.cell(3, c, t)
    for i, quanto in enumerate(LETTURE):
        anno, mese = (2025, 12) if not i else (2026, i)
        w.cell(4 + i, 1, datetime.datetime(anno, mese, calendar.monthrange(anno, mese)[1])).number_format = "dd/mm/yyyy"
        w.cell(4 + i, 2, quanto)
        if i:
            w.cell(4 + i, 3, f"=B{4 + i}-B{3 + i}")
    w["A17"], w["C17"] = "Totale", "=SUM(C5:C16)"
    wb.create_sheet("Note")["A1"] = "contatore nuovo"
    return salvato(wb)


L = la_luce()
S1 = "xl/worksheets/sheet1.xml"
d, t = fai(L, tipo="colonne", nomi="Mese", valori="consumo")
ver(d and "Aggiunto un grafico a colonne in Documenti/x.xlsx, foglio «Contatore», accanto alla tabella" in t and "«Consumo (kWh)» per ognuno dei 12 mesi (da gen 26 a dic 26). Il più alto: ago 26, 1341." in t, "si racconta com'e' chiesto", t)
ver("riga 4 (31/12/2025)" in t, "la prima lettura, che non ha un consumo, resta fuori, e si dice", t)
in_ordine(L, d, "colonne", [S1])
g = grafici(d, "Contatore")
ver(len(g) == 1 and isinstance(g[0], BarChart) and g[0].barDir == "col" and g[0].series[0].val.numRef.f == "'Contatore'!$C$5:$C$16" and g[0].series[0].cat.numRef.f == "'Contatore'!$A$5:$A$16", "a colonne, con i riferimenti giusti e senza il totale")
ver(cache(d, "val") == [str(b - a) for a, b in zip(LETTURE, LETTURE[1:])], "i valori delle formule mai calcolate ci sono gia'", cache(d, "val"))
ver((g[0].anchor._from.col, g[0].anchor._from.row) == (4, 2) and g[0].legend is None, "due colonne dopo la tabella, dalla riga dei titoli, senza legenda")
x = pezzi(d)["xl/charts/chart1.xml"].decode()
ver('<c:numFmt formatCode="mmm yy" sourceLinked="0"/>' in x and "<c:formatCode>mmm yy</c:formatCode>" in x and "2026-01-31" not in t, "sotto c'e' il mese, non la data e l'ora")
ver("<c:dLbls>" in x and "Consumo (kWh)</a:t>" in x and '<c:auto val="0"/>' in x, "coi valori sulle colonne, il titolo e un asse di categorie")
ver(re.search(r"<drawing [^>]*/></worksheet>\Z", pezzi(d)[S1].decode()), "la riga nel foglio")

d2, t = fai(L, tipo="linee", valori="consumo", titolo="Consumi & «spese» <2026>")
g = grafici(d2, "Contatore")
ver(type(g[0]).__name__ == "LineChart" and "a linee" in t and "&amp; «spese» &lt;2026&gt;" in pezzi(d2)["xl/charts/chart1.xml"].decode(), "a linee, con un titolo pieno di segni", t)
in_ordine(L, d2, "linee", [S1])
d2, t = fai(L, che="istogramma", valori="C4:C16")
ver(d2 and "a colonne" in t, "«istogramma», e la colonna detta con le caselle", t)
d2, t = fai(L, tipo="colonne")
ver(d2 is None and "«Lettura» e «Consumo (kWh)»" in t.replace(", ", " e "), "due colonne di numeri, e non ha detto quale: si chiede", t)

# ------------------------------------------------------------------ torta, barre, due serie
SPESE = tabella([("Voce", "Importo"), ("Affitto", 600), ("Luce", 90.5), ("Gas & acqua", 110), ("Telefono", 25), ("Totale", "=SUM(B2:B5)")], "Spese")
d, t = fai(SPESE, tipo="ciambella")
ver(d and "a torta" in t and "per 4 voci: Affitto, Luce, Gas & acqua, Telefono" in t and "La fetta più grande: Affitto, 600 (73%)" in t, "a torta, con una colonna sola di numeri", t)
in_ordine(SPESE, d, "torta", [S1])
g = grafici(d, "Spese")[0]
ver(type(g).__name__ == "PieChart" and g.series[0].cat.strRef.f == "'Spese'!$A$2:$A$5" and g.series[0].dLbls.showPercent and g.series[0].dLbls.showCatName and cache(d, "cat") == ["Affitto", "Luce", "Gas &amp; acqua", "Telefono"], "le fette coi nomi e le percentuali", cache(d, "cat"))
d, t = fai(SPESE, tipo="barre", nomi="voce", valori="importo")
ver(d and grafici(d, "Spese")[0].barDir == "bar" and grafici(d, "Spese")[0].x_axis.scaling.orientation == "maxMin", "a barre, con la prima voce in alto", t)
in_ordine(SPESE, d, "barre", [S1])

CASSA = tabella([("Mese", "Entrate", "Uscite"), ("Gennaio", 1200, 800), ("Febbraio", 1500, 950), ("Marzo", 1100, 1300), ("Aprile", None, None)], "Cassa dell'anno")
for come in ("Entrate, Uscite", ["Entrate", "Uscite"], "entrate e uscite", "B, C"):
    d, t = fai(CASSA, valori=come)
    ver(d and [s.val.numRef.f for s in grafici(d, "Cassa dell'anno")[0].series] == ["'Cassa dell''anno'!$B$2:$B$5", "'Cassa dell''anno'!$C$2:$C$5"], f"due serie, dette cosi': {come}", t)
in_ordine(CASSA, d, "due serie", [S1])
ver("Il più alto di «Entrate»: Febbraio, 1500. Il più alto di «Uscite»: Marzo, 1300." in t and "Ancora senza valore: Aprile" in t and grafici(d, "Cassa dell'anno")[0].legend is not None, "un foglio con spazi e apostrofo, la legenda, e il mese che manca", t)
d, t = fai(CASSA, valori="Entrate, Uscite", tipo="torta")
ver(d is None and "una colonna sola" in t, "una torta di due colonne no", t)
d, t = fai(tabella([("Chi", "Saldo"), ("Ines", 50), ("Ugo", -20)]), tipo="torta")
ver(d is None and "sotto zero" in t, "ne' coi numeri sotto zero", t)
RIPETUTE = tabella([("Voce", "Importo"), ("Spesa", 40), ("Bar", 5), ("Spesa", 60)])
d, t = fai(RIPETUTE, tipo="torta")
ver(d is None and "«Spesa» 2 volte" in t, "ne' coi nomi ripetuti", t)
d, t = fai(RIPETUTE)
ver(d and "ATTENZIONE" in t and "«Spesa» 2 volte" in t, "a colonne si fa, ma si dice", t)

# ------------------------------------------------------------------ dentro a un file pieno di cose
def pieno() -> bytes:
    wb = openpyxl.Workbook()
    w = wb.active
    w.title = "Vendite"
    for riga in (("Prodotto", "Pezzi"), ("Pane", 30), ("Latte", 12), ("Uova", 18)):
        w.append(riga)
    w["A2"].comment = Comment("fresco", "Ines")
    w.add_table(Table(displayName="Vendite1", ref="A1:B4"))
    w.conditional_formatting.add("B2:B4", DataBarRule("min", 0, "max", 100, "638EC6"))
    dv = DataValidation("whole", operator="greaterThan", formula1="0")
    dv.add("B2:B4")
    w.add_data_validation(dv)
    w["A4"].hyperlink = "https://esempio.test/"
    w.oddHeader.center.text, w.page_setup.orientation = "Bar Aurora", "landscape"
    w.row_breaks.append(Break(id=40))
    return salvato(wb)


P = pieno()
d, t = fai(P)
in_ordine(P, d, "con commenti, tabella, interruzioni di pagina", [S1, "xl/worksheets/_rels/sheet1.xml.rels"])
ver(d and "<drawing " in pezzi(d)[S1].decode().partition("<legacyDrawing")[0] and grafici(d, "Vendite")[0].series[0].val.numRef.f == "'Vendite'!$B$2:$B$4", "prima dei commenti e della tabella", t)
ESTESO = rifatto(P, {S1: lambda x: x.replace("</worksheet>", '<extLst><ext uri="{78C0D931-6437-407d-A8EE-F0AAD7539E65}" xmlns:x14="http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"><x14:conditionalFormattings/></ext></extLst></worksheet>')})
d, t = fai(ESTESO)
in_ordine(ESTESO, d, "con delle estensioni in fondo", [S1, "xl/worksheets/_rels/sheet1.xml.rels"])


def con_immagine() -> bytes:
    wb = openpyxl.load_workbook(io.BytesIO(SPESE))
    b = io.BytesIO()
    Foto.new("RGB", (200, 120), "navy").save(b, "PNG")
    wb["Spese"].add_image(Image(b), "D2")
    return salvato(wb)


def rettangolo(c) -> tuple[int, int, int, int]:
    a = c.anchor
    return a._from.col, a._from.row, a.to.col, a.to.row


IMG = con_immagine()
d, t = fai(IMG)
in_ordine(IMG, d, "con un'immagine", ["xl/drawings/drawing1.xml", "xl/drawings/_rels/drawing1.xml.rels"])
w = openpyxl.load_workbook(io.BytesIO(d))["Spese"]
ver(len(w._images) == 1 and len(w._charts) == 1 and rettangolo(w._charts[0])[1] > 8, "l'immagine resta, e il grafico va sotto senza coprirla", t)


def con_grafico() -> bytes:
    wb = openpyxl.load_workbook(io.BytesIO(SPESE))
    c = BarChart()
    c.add_data(Reference(wb["Spese"], min_col=2, min_row=1, max_row=5), titles_from_data=True)
    wb["Spese"].add_chart(c, "D1")
    return salvato(wb)


CON = con_grafico()
d, t = fai(CON, tipo="torta")
in_ordine(CON, d, "con un grafico che c'era gia'", ["xl/drawings/drawing1.xml", "xl/drawings/_rels/drawing1.xml.rels"])
ver(d and len(grafici(d, "Spese")) == 2 and pezzi(d)["xl/charts/chart1.xml"] == pezzi(CON)["xl/charts/chart1.xml"] and "xl/charts/chart2.xml" in pezzi(d), "quello di prima e' identico, e ce n'e' uno in piu'", t)

d1, t = fai(CASSA, valori="Entrate")
d2, t = fai(d1, valori="Uscite", tipo="linee")
d3, t = fai(d2, valori="Entrate, Uscite")
zone = [rettangolo(c) for c in grafici(d3, "Cassa dell'anno")]
ver(len(zone) == 3 and all(a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1] for i, a in enumerate(zone) for b in zone[i + 1:]), "tre di seguito, e nessuno copre un altro", zone)
ids = re.findall(r'cNvPr id="(\d+)"', pezzi(d3)["xl/drawings/drawing1.xml"].decode())
ver(len(ids) == len(set(ids)) == 3, "ognuno col suo numero", ids)
d, t = fai(d1, valori="Entrate")
ver(d is None and "c'e' gia'" in t, "rifarlo uguale non ne fa due", t)

MACRO = rifatto(SPESE, {"[Content_Types].xml": lambda x: x.replace("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml", "application/vnd.ms-excel.sheet.macroEnabled.main+xml").replace("</Types>", '<Default Extension="bin" ContentType="application/vnd.ms-office.vbaProject"/></Types>'),
                        "xl/_rels/workbook.xml.rels": lambda x: x.replace("</Relationships>", '<Relationship Id="rId99" Type="http://schemas.microsoft.com/office/2006/relationships/vbaProject" Target="vbaProject.bin"/></Relationships>'), "xl/vbaProject.bin": bytes(range(256)) * 20})
d, t = fai(MACRO, "x.xlsm")
in_ordine(MACRO, d, "con le macro", [S1])
ver(d and pezzi(d)["xl/vbaProject.bin"] == bytes(range(256)) * 20, "le macro sono quelle di prima", t)

# ------------------------------------------------------------------ dove va, e quante righe
d, t = fai(SPESE, cella="H20")
ver(d and rettangolo(grafici(d, "Spese")[0])[:2] == (7, 19), "dove l'ha detto lui", t)
d, t = fai(SPESE, cella="A3")
ver(d and "In A3 avrebbe coperto qualcosa" in t and rettangolo(grafici(d, "Spese")[0])[0] == 3, "non sopra ai dati", t)
LATO = tabella([("Voce", "Importo", None, None, None, "Appunti"), ("Pane", 3, None, None, None, "da rivedere"), ("Latte", 2)])
d, t = fai(LATO)
ver(d and rettangolo(grafici(d, "Dati")[0])[0] >= 7, "non sopra agli appunti li' accanto", rettangolo(grafici(d, "Dati")[0]))
inizio = datetime.datetime(2020, 1, 1)
LUNGA = tabella([("Giorno", "Incasso"), *((inizio + datetime.timedelta(i), 100 + i % 37) for i in range(2000))], "Incassi")
da = time.perf_counter()
d, t = fai(LUNGA)
dura = time.perf_counter() - da
ver(d and type(grafici(d, "Incassi")[0]).__name__ == "LineChart" and grafici(d, "Incassi")[0].series[0].val.numRef.f == "'Incassi'!$B$2:$B$2001" and "<c:dLbls>" not in pezzi(d)["xl/charts/chart1.xml"].decode(), "2.000 giorni: da solo sceglie le linee, senza un numero su ogni punto", t)
ver(dura < 8, f"2.000 righe in {dura:.1f} secondi", dura)
PEZZI = tabella([("Voce", "Importo"), ("Pane", 3), ("Latte", 2), ("Totale", "=SUM(B2:B3)"), ("Viti", 7), ("Colla", 9), ("Totale", "=SUM(B5:B6)")])
d, t = fai(PEZZI)
ver(d and cache(d, "val") == ["3", "2", "7", "9"], "i totali in mezzo restano fuori", (t, d and grafici(d, "Dati")[0].series[0].val.numRef.f))

# ------------------------------------------------------------------ valori che mancano, nascosti, sbagliati; e come si leggono
FUTURI = tabella([("Mese", "Lettura", "Consumo"), *((datetime.datetime(2026, i, 1), 1000 + 100 * i if i < 8 else None, f'=IF(OR(B{i + 1}="",B{i}="Lettura"),"",B{i + 1}-B{i})') for i in range(1, 13))])
d, t = fai(FUTURI, valori="Consumo")
ver(d and "per ognuno degli 11 mesi (da feb 26 a dic 26)" in t and "Ancora senza valore: ago 26" in t and '<c:numFmt formatCode="0;-0;;"' in pezzi(d)["xl/charts/chart1.xml"].decode(), "i mesi che devono venire hanno il loro posto, senza uno «0» scritto sopra", t)
d, t = fai(FUTURI, valori="Consumo", tipo="linee")
ver(d and grafici(d, "Dati")[0].series[0].val.numRef.f == "'Dati'!$C$3:$C$8" and "Rimasti fuori, in fondo" in t, "una linea si ferma all'ultimo valore, invece di scendere a zero", t)
d, t = fai(tabella([("Voce", "Importo"), ("Pane", "=1/0"), ("Latte", 3), ("Uova", "#N/A"), ("Olio", 6)]))
ver(d and cache(d, "val") == ["3", "6"] and "Non sono numeri" in t, "un errore in mezzo ai numeri non ferma niente, e si dice", t)
d, t = fai(tabella([("Ora", "Gradi"), *((datetime.datetime(2026, 1, 1, h), h) for h in range(8, 20))]), valori="Gradi")
ver(d and "per ognuno dei 12 orari (da 8:00 a 19:00)" in t, "gli orari di un giorno solo", t)
wb = openpyxl.load_workbook(io.BytesIO(SPESE))
wb["Spese"].row_dimensions[3].hidden = True
d, t = fai(salvato(wb))
ver(d and cache(d, "cat") == ["Affitto", "Gas &amp; acqua", "Telefono"] and "righe nascoste (1)" in t, "una riga nascosta: come Excel, non si vede, e si dice", t)
wb["Spese"].row_dimensions[3].hidden, wb["Spese"].column_dimensions["B"].hidden = False, True
d, t = fai(salvato(wb))
ver(d and len(cache(d, "val")) == 4 and '<c:plotVisOnly val="0"/>' in pezzi(d)["xl/charts/chart1.xml"].decode(), "nascosta la colonna dei numeri: il grafico non resta vuoto", t)
d, t = fai(tabella([("Chi", "Peso"), ("Ines", 61), ("Ugo", 60), ("Lea", 59.5)]))
ver(d and '<c:min val="0"/>' in pezzi(d)["xl/charts/chart1.xml"].decode(), "valori vicini: le colonne partono da zero", t)
SOLO = rifatto(SPESE, {"xl/drawings/drawing1.xml": '<wsDr xmlns="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"/>',
                       "xl/worksheets/_rels/sheet1.xml.rels": f'<Relationships xmlns="{G._PACCO}"><Relationship Id="rId1" Type="{G._R}/drawing" Target="../drawings/drawing1.xml"/></Relationships>',
                       "[Content_Types].xml": lambda x: x.replace("</Types>", f'<Override PartName="/xl/drawings/drawing1.xml" ContentType="{G._TIPO_DISEGNO}"/></Types>'),
                       S1: lambda x: x.replace("</worksheet>", f'<drawing xmlns:r="{G._R}" r:id="rId1"/></worksheet>')})
d, t = fai(SOLO)
ver(d and len(grafici(d, "Spese")) == 1, "un disegno vuoto, senza legami e con un altro prefisso", t)

# ------------------------------------------------------------------ quello che non si puo' fare
for dati, a, parole, come in (
        (L, {"valori": "Gasolio"}, ("Gasolio", "Consumo (kWh)", "Lettura"), "una colonna che non c'e': si dicono quelle che ci sono"), (L, {"valori": "Mese"}, ("Mese", "date"), "una colonna di date non e' di numeri"),
        (tabella([("Nome", "Citta'"), ("Ines", "Pisa"), ("Ugo", "Lecco")]), {}, ("numeri",), "niente numeri"), (tabella([("Nome", "Spesa"), ("Ines", "12,50"), ("Ugo", "8,00")]), {"valori": "Spesa"}, ("testo",), "numeri scritti come testo"),
        (tabella([]), {}, ("vuoto",), "un foglio vuoto"), (L, {"valori": "consumo", "tipo": "radar"}, ("radar", "colonne, barre, linee, torta"), "un tipo che non sa fare"), (L, {"valori": "consumo", "foglio": "Gas"}, ("Gas", "Contatore"), "un foglio che non c'e'"),
        (b"non e' un file Excel", {}, (), "un file rotto"), (rifatto(SPESE, {S1: lambda x: x.replace("</sheetData>", '</sheetData><sheetProtection sheet="1"/>')}), {}, ("protett",), "un foglio protetto")):
    d, t = fai(dati, **a)
    ver(d is None and all(p in t for p in parole), come, t)
for file in ("x.ods", "x.xls", "x.csv"):
    ver(fai(SPESE, file)[0] is None and ".xlsx" in fai(SPESE, file)[1], f"{file}: si dice di salvarlo come .xlsx")
ver(all(map(G.lo_vuole, ("grafico", "chart", "istogramma", "diagramma", "aggiungi_grafico", "grafico a torta"))) and not any(map(G.lo_vuole, ("togli_grafico", "foglio", "guarda", "aggiungi", ""))), "le altre parole per dirlo")

# ------------------------------------------------------------------ dopo: le righe nuove, e «annulla»
pulita()
f = DOC / "luce bar.xlsx"
f.write_bytes(L)
CHIESTO = "In Documenti c'è luce bar.xlsx: mi fai lì dentro un grafico a colonne dei consumi?"
A = {"che": "grafico", "file": ["Documenti/luce bar.xlsx"], "tipo": "colonne", "nomi": "Mese", "valori": "consumo"}
e = nel_foglio.fai({**A, "prova": True})["testo"]
ver(f.read_bytes() == L and e.startswith("Aggiungere un grafico in Documenti/luce bar.xlsx") and "Consumo (kWh)" in e, "l'anteprima dice che cosa si farebbe, e non tocca niente", e)
e = nel_foglio.fai(dict(A))["testo"]
ver("Aggiunto un grafico a colonne in Documenti/luce bar.xlsx, foglio «Contatore»" in e and "Il più alto: ago 26, 1341." in e and "rimasto com'era" in e and "annulla" in e, "sul computer", e)
ver(len(grafici(f.read_bytes(), "Contatore")) == 1, "e c'e' davvero")
fatto = f.read_bytes()
e = C.F.AZIONI["annulla"]({"azione": "annulla"})["testo"]
ver(f.read_bytes() == L, "«annulla» lo rimette com'era, byte per byte", e)
f.write_bytes(fatto)
e = nel_foglio.fai({"che": "aggiungi", "file": ["Documenti/luce bar.xlsx"], "righe": [{"Mese": "31/01/2027", "Lettura": 22900}]})["testo"]
g = grafici(f.read_bytes(), "Contatore")
ver("$C$17" in g[0].series[0].val.numRef.f and "$A$17" in g[0].series[0].cat.numRef.f, "una riga nuova in fondo ai dati entra nel grafico", (e, g[0].series[0].val.numRef.f))

# ------------------------------------------------------------------ la strada dall'AI al computer
strumento = next(x["function"] for x in strumenti_ai.TOOLS_SISTEMA if x["function"]["name"] == "pc_foglio")
ver("grafico" in strumento["parameters"]["properties"]["che"]["enum"] and {"tipo", "nomi", "valori", "titolo"} <= strumento["parameters"]["properties"].keys() <= {*nel_foglio.SUOI, "pc", "file", "spiegazione"}, "l'AI sa che si puo' fare, e il computer riceve quello che dice")
if "grafico" in pronti_fogli.CHE:   # pronti_fogli.py e ai_router.py li cambia chi ha chiesto il lavoro: finche' non passa di li', dal server non parte
    f.write_bytes(L)
    e = usa(C.stato(CHIESTO), "pc_foglio", file="Documenti/luce bar.xlsx", che="istogramma", valori="consumo", titolo="Consumi")
    ver("Aggiunto un grafico a colonne" in e and len(grafici(f.read_bytes(), "Contatore")) == 1, "dal server al computer", e)
else:
    print("--   la strada dal server non e' provata: pronti_fogli.CHE non conosce ancora «grafico»")
C.fine()
