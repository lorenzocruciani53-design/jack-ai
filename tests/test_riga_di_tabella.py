"""Togliere una riga intera da una tabella di un Word o di una presentazione (1/1/2027): «15:00 | Tombola | Piazza» diceva sempre che non c'era."""
import io
import zipfile

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx

from app import cambia_parole as C

SABATO = [("Ora", "Che cosa", "Dove"), ("15:00", "Apertura degli stand", "Piazza della Fontana"), ("19:00", "Cena", "Tendone")]
DOMENICA = [("Ora", "Che cosa", "Dove"), ("9:00", "Santa messa", "Chiesa"), ("15:00", "Tombola", "Piazza della Fontana"), ("16:30", "Concerto", "Piazza")]


def festa(*tabelle) -> bytes:
    d = docx.Document()
    for titolo, righe in zip(("Sabato 16", "Domenica 17"), tabelle):
        d.add_paragraph(titolo)
        t = d.add_table(rows=0, cols=3)
        for r in righe:
            for c, x in zip(t.add_row().cells, r):
                c.text = x
    d.add_paragraph("Vi aspettiamo con la Tombola grande.")
    fuori = io.BytesIO()
    d.save(fuori)
    return fuori.getvalue()


def righe(dati) -> list[tuple]:
    return [tuple(c.text for c in r.cells) for t in docx.Document(io.BytesIO(dati)).tables for r in t.rows]


def errore(cerca, dati=None) -> str:
    try:
        C.senza_la_riga(dati or FESTA, "festa.docx", cerca)
    except C.Errore as e:
        return str(e)
    return ""


FESTA = festa(SABATO, DOMENICA)
via = lambda *quali: [r for r in (*SABATO, *DOMENICA) if r[1] not in quali]  # noqa: E731
for cerca in ("15:00 | Tombola | Piazza della Fontana", "| 15:00 | Tombola | Piazza della Fontana |", "15:00 | tombola | piazza della fontana"):
    x = C.senza_la_riga(FESTA, "festa.docx", cerca)
    ver(x and righe(x[0]) == via("Tombola") and x[1] == "15:00 | Tombola | Piazza della Fontana", f"se ne va tutta la riga: {cerca}", x and righe(x[0]))
ver("Tombola grande" in "\n".join(p.text for p in docx.Document(io.BytesIO(C.senza_la_riga(FESTA, "festa.docx", "15:00 | Tombola | Piazza della Fontana")[0])).paragraphs), "il resto resta")
ver(righe(C.senza_la_riga(FESTA, "festa.docx", "15:00 | Tombola | Piazza della Fontana\n16:30 | Concerto | Piazza")[0]) == via("Tombola", "Concerto"), "anche due righe insieme")
ver(C.senza_la_riga(FESTA, "festa.docx", "15:00 | Gara | Piazza") is None and C.senza_la_riga(FESTA, "festa.docx", "Santa") is None and C.senza_la_riga(FESTA, "nota.txt", "a | b") is None, "se non è una riga di tabella ci pensa la strada di prima")
ver("2 righe uguali" in errore("Ora | Che cosa | Dove"), "due uguali: non tira a indovinare", errore("Ora | Che cosa | Dove"))
ver("«15:00 | Tombola | Piazza della Fontana»" in errore("Tombola"), "una casella sola: dice qual è la riga", errore("Tombola"))
ver("unica riga" in errore("a | b | c", festa([("a", "b", "c")])), "una tabella non resta senza righe", errore("a | b | c", festa([("a", "b", "c")])))
d = docx.Document(io.BytesIO(FESTA))
t = d.tables[1]
t.cell(1, 2).merge(t.cell(2, 2))
b = io.BytesIO()
d.save(b)
ver("unite" in errore("16:30 | Concerto | Piazza", b.getvalue()) or righe(C.senza_la_riga(b.getvalue(), "festa.docx", "16:30 | Concerto | Piazza")[0])[-1][1] == "Tombola", "le caselle unite non si rompono")
n, quante, dette = C.cambia(FESTA, "festa.docx", "15:00 | Tombola | Piazza della Fontana", "15:00 |  | Piazza della Fontana")
ver(quante == 1 and ("15:00", "", "Piazza della Fontana") in righe(n), "una casella si può anche svuotare", righe(n))
try:
    C.cambia(FESTA, "festa.docx", "15:00 | Tombola | Piazza della Fontana\n16:30 | Concerto | Piazza", "16:30 | Concerto | Piazza")
    no = ""
except C.Errore as e:
    no = str(e)
ver("una per volta" in no, "più righe insieme: dice come si fa", no)
try:
    import pptx
    p = pptx.Presentation()
    s = p.slides.add_slide(p.slide_layouts[6])
    t = s.shapes.add_table(4, 3, 0, 0, 5000000, 2000000).table
    for i, r in enumerate(DOMENICA):
        for j, x in enumerate(r):
            t.cell(i, j).text = x
    b = io.BytesIO()
    p.save(b)
    x = C.senza_la_riga(b.getvalue(), "festa.pptx", "15:00 | Tombola | Piazza della Fontana")
    t = next(f for f in pptx.Presentation(io.BytesIO(x[0])).slides[0].shapes if f.has_table).table
    ver([r.cells[1].text for r in t.rows] == ["Che cosa", "Santa messa", "Concerto"], "anche in una presentazione")
except ImportError:
    pass

# Le righe di una tabella dentro a un'altra, e quelle coperte da una casella unita di sopra
d = docx.Document()
t = d.add_table(rows=3, cols=2)
for i, r in enumerate((("Uno", "Due"), ("Tre", "Quattro"), ("Cinque", "Sei"))):
    t.cell(i, 0).text, t.cell(i, 1).text = r
n = t.cell(1, 1).add_table(rows=2, cols=2)
for i, r in enumerate((("x1", "x2"), ("y1", "y2"))):
    n.cell(i, 0).text, n.cell(i, 1).text = r
b = io.BytesIO()
d.save(b)
x = righe(C.senza_la_riga(b.getvalue(), "a.docx", "Tre | Quattro\nx1 | x2")[0])
ver(x == [("Uno", "Due"), ("Cinque", "Sei")], "la riga e quella dentro di lei, insieme: le righe dopo restano", x)


def odt(corpo) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("content.xml", '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text>'
                   f'<table:table table:name="T"><table:table-column table:number-columns-repeated="3"/>{corpo}</table:table></office:text></office:body></office:document-content>', zipfile.ZIP_DEFLATED)
        z.writestr("META-INF/manifest.xml", "<manifest/>")
    return b.getvalue()


casella = lambda t, a="": f"<table:table-cell{a}><text:p>{t}</text:p></table:table-cell>"  # noqa: E731
fila = lambda *k: "<table:table-row>" + "".join(k) + "</table:table-row>"  # noqa: E731
COPERTA = "<table:covered-table-cell/>"
su = odt(fila(casella("Sabato", ' table:number-rows-spanned="2"'), casella("Cena"), casella("Tendone")) + fila(COPERTA, casella("Ballo"), casella("Piazza")) + fila(casella("Domenica"), casella("Messa"), casella("Chiesa")))
try:
    C.senza_la_riga(su, "festa.odt", "Ballo | Piazza")
    no = ""
except C.Errore as e:
    no = str(e)
ver("unite" in no, "LibreOffice: la riga coperta da una casella di sopra non si toglie, la tabella si romperebbe", no)
x = C.senza_la_riga(odt(fila(casella("A"), casella("B"), casella("C")) + fila(casella("Titolo", ' table:number-columns-spanned="2"'), COPERTA, casella("Piazza"))), "festa.odt", "Titolo | Piazza")
x = zipfile.ZipFile(io.BytesIO(x[0])).read("content.xml").decode() if x else ""
ver("Titolo" not in x and "<text:p>A</text:p>" in x, "LibreOffice: una casella larga, unita di lato, si toglie con la sua riga", x[-300:])

pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "festa.docx").write_bytes(FESTA)
TOGLI = lambda c: [("pc_file_cambia", {"azione": "cambia_testo", "cartella": "Documenti", "file": ["festa.docx"], "cerca": c, "testo": "", "togli": True})]  # noqa: E731
r, volte = jack("Nel programma festa.docx, nei Documenti, togli la tombola della domenica.", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["festa.docx"]})], TOGLI("15:00 | Tombola | Piazza della Fontana"), "Ho tolto la tombola della domenica dal programma.")
ver(righe((DOC / "festa.docx").read_bytes()) == via("Tombola"), "con Jack: la riga non c'è più, e non resta vuota", righe((DOC / "festa.docx").read_bytes()))
fine()
