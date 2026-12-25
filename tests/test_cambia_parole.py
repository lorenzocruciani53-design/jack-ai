"""Cambiare una parola, un importo o una frase dentro a un documento che c'e' gia', senza toccare il resto (app/cambia_parole.py, 24/12/2026).

    python tests/test_cambia_parole.py
"""
import io
import os
import pathlib
import sys
import time
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")
from app import cambia_parole as C  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


def no(dati, nome, cerca, nuovo):
    try:
        C.cambia(dati, nome, cerca, nuovo)
    except C.Errore as exc:
        return str(exc)
    return ""


# ---- file di testo, byte per byte
L = "Viterbo, 3 dicembre 2026\r\n\r\nGentile signora Verdolini,\r\nle confermo che il canone di gennaio sarà di 480 euro, da versare entro il giorno 5.\r\nIl deposito è di 1.480 euro, l'acconto di 48 euro.\r\nPiero Serra\r\n"
d, n, r = C.cambia(L.encode(), "lettera affitto.txt", "480 euro", "510 euro")
ver(d == L.replace("di 480 euro", "di 510 euro").encode() and n == 1 and "510 euro" in r[0][1], "solo quelle parole: «1.480 euro» e «48 euro» restano", (d, r))
d, n, r = C.cambia(L.encode(), "x.txt", "«PIERO  SERRA»", "Anna Riva")
ver(b"Anna Riva" in d and n == 1, "spazi, virgolette e maiuscole diverse", (n, r))
d, n, r = C.cambia("PIERO SERRA firma. Piero Serra saluta.".encode(), "x.txt", "piero serra", "Anna Riva")
ver(d == b"ANNA RIVA firma. Anna Riva saluta.", "in maiuscolo resta in maiuscolo", d)
d, n, r = C.cambia("Totale: € 480,00 (IVA esclusa)\nSconto 480%".encode(), "x.txt", "480 euro", "510 euro")
ver(d.decode() == "Totale: € 510,00 (IVA esclusa)\nSconto 480%", "l'importo scritto in un altro modo", d.decode())
d, n, r = C.cambia("Totale: € 980,00".encode(), "x.txt", "980 euro", "1250 euro")
ver(d.decode() == "Totale: € 1.250,00", "le migliaia", d.decode())
for cerca, nuovo, dentro, voluto in (("480 euro", "510", "canone 480 euro", "canone 510 euro"), ("1.200", "1.350 euro", "totale 1.200 euro", "totale 1.350 euro"), ("€ 12", "15 euro", "costa € 12", "costa 15 euro")):
    d = C.cambia(dentro.encode(), "x.txt", cerca, nuovo)[0].decode()
    ver(d == voluto, f"«{cerca}» in «{nuovo}»: l'euro non sparisce e non si raddoppia", d)
d, n, r = C.cambia("La perizia è già costata".encode("cp1252"), "x.txt", "gia", "quasi")
ver(d == "La perizia è quasi costata".encode("cp1252"), "senza accento la trova, e l'alfabeto del file resta quello", d)
d, n, r = C.cambia(b"uno due tre", "x.txt", "due", "")
ver(d == b"uno tre", "tolta: niente spazi doppi", d)
ver("NON C'E'" in (e := no(L.encode(), "x.txt", "490 euro", "1")) and "480" in e, "non c'e': dice le righe che somigliano", e)
ver(bool(no(L.encode(), "x.txt", "80 euro", "1")), "«80 euro» non e' quello di «480 euro»")
ver("PDF" in no(b"%PDF-1.4", "x.pdf", "a", "b") and "vecchio" in no(b"\xd0\xcf", "x.doc", "a", "b") and no(b"a", "x.exe", "a", "b"), "i PDF e i formati vecchi no, e dice perche'")

# ---- Word, Excel, PowerPoint, LibreOffice
import docx  # noqa: E402
import openpyxl  # noqa: E402
import pptx  # noqa: E402

D = docx.Document()
p = D.add_paragraph("Il canone è di ")
for pezzo in ("4", "80 eu"):
    p.add_run(pezzo).bold = True
p.add_run("ro al mese.")
D.add_paragraph("Firmato: Mario & Figli <srl>")
t = D.add_table(1, 2)
t.cell(0, 0).text, t.cell(0, 1).text = "Canone", "480 euro"
D.sections[0].header.paragraphs[0].text = "Contratto da 480 euro"
f = io.BytesIO()
D.save(f)
f = f.getvalue()
d, n, r = C.cambia(f, "contratto.docx", "480 euro", "510 euro")
N = docx.Document(io.BytesIO(d))
ver(n == 3 and N.paragraphs[0].text == "Il canone è di 510 euro al mese." and N.tables[0].cell(0, 1).text == "510 euro" and N.sections[0].header.paragraphs[0].text == "Contratto da 510 euro",
    "Word: spezzato in piu' pezzi, nelle tabelle e in testa alla pagina", (n, N.paragraphs[0].text))
ver(N.paragraphs[0].runs[1].bold and N.paragraphs[0].runs[1].text == "510 euro" and N.paragraphs[0].runs[3].text == " al mese.", "col suo carattere", [(x.text, x.bold) for x in N.paragraphs[0].runs])
z1, z2 = zipfile.ZipFile(io.BytesIO(f)), zipfile.ZipFile(io.BytesIO(d))
ver(z1.namelist() == z2.namelist() and all(z1.read(x) == z2.read(x) for x in z1.namelist() if x not in ("word/document.xml", "word/header1.xml")), "il resto del documento e' uguale, byte per byte")
d, n, r = C.cambia(f, "contratto.docx", "Mario & Figli <srl>", "Anna & C. <sas>\nvia dei Tigli 9")
ver(docx.Document(io.BytesIO(d)).paragraphs[1].text == "Firmato: Anna & C. <sas>\nvia dei Tigli 9", "segni strani e a capo")
W = openpyxl.Workbook()
s = W.active
for riga in (["Voce", "Euro"], ["Affitto", 480], ["Luce", 61.5]):
    s.append(riga)
f = io.BytesIO()
W.save(f)
d, n, r = C.cambia(f.getvalue(), "spese.xlsx", "480", "510")
s2 = openpyxl.load_workbook(io.BytesIO(d)).active
ver(s2["B2"].value == 510 and s2["B3"].value == 61.5 and n == 1, "Excel: il numero in una casella resta un numero", (s2["B2"].value, r))
ver(openpyxl.load_workbook(io.BytesIO(C.cambia(f.getvalue(), "spese.xlsx", "Affitto", "Affitto casa")[0])).active["A2"].value == "Affitto casa", "Excel: una parola")
s["B4"] = "=SUM(B2:B3)"
f = io.BytesIO()
W.save(f)
ver("B2" in (e := no(f.getvalue(), "spese.xlsx", "480", "510")) and "conti" in e, "Excel coi conti: non li lascia vecchi, dice la casella da cambiare", e)
D = pptx.Presentation()
D.slides.add_slide(D.slide_layouts[0]).shapes.title.text = "Prezzi 2026"
f = io.BytesIO()
D.save(f)
ver(pptx.Presentation(io.BytesIO(C.cambia(f.getvalue(), "prezzi.pptx", "2026", "2027")[0])).slides[0].shapes.title.text == "Prezzi 2027", "PowerPoint")
o = io.BytesIO()
with zipfile.ZipFile(o, "w") as z:
    z.writestr("mimetype", "application/vnd.oasis.opendocument.text", zipfile.ZIP_STORED)
    z.writestr("content.xml", '<?xml version="1.0"?><office:document-content><office:body><text:p text:style-name="P1">Il canone è di <text:span>480</text:span> euro.</text:p><text:p/><text:h>Saluti</text:h></office:body></office:document-content>')
z = zipfile.ZipFile(io.BytesIO(C.cambia(o.getvalue(), "lettera.odt", "480 euro", "510 euro")[0]))
ver("Il canone è di <text:span>510 euro</text:span>." in z.read("content.xml").decode() and z.infolist()[0].compress_type == 0, "LibreOffice", z.read("content.xml").decode())

# ---- grandi, rotti, ostili
t0 = time.time()
n = C.cambia(("Il canone è di 480 euro, da versare entro il 5.\n" * 60000).encode(), "x.txt", "480 EURO", "510 euro")[1]
ver(n == 60000 and time.time() - t0 < 8, "60.000 righe in pochi secondi", time.time() - t0)
ver(all(no(rotto, nome, "a", "b") for rotto, nome in ((b"PK\x03\x04rotto", "x.docx"), (b"", "x.docx"), (b"niente", "x.xlsx"), (b"\x00\x01\x02" * 50, "x.pptx"))), "un file rovinato: lo dice, e non si tocca")
lenti = []
for brutto in ("<w:t " * 40000, "<w:p " * 40000, "(((" * 20000, "9" * 60000, "1.111" * 20000, "480 " * 40000, "€ " * 40000, "'" * 40000):
    t0 = time.time()
    no(brutto.encode(), "x.txt", "480 euro", "510 euro")
    if time.time() - t0 > 2.5:
        lenti.append((brutto[:10], time.time() - t0))
ver(not lenti, "i testi ostili non lo fermano", lenti)
# ---- quello che ha trovato chi ha riletto il codice (25/12/2026): numeri dentro ad altri numeri, tabelle, pagine, parole comuni
def foglio(*righe):
    w = openpyxl.Workbook()
    for r in righe:
        w.active.append(r)
    f = io.BytesIO()
    w.save(f)
    return f.getvalue()


for da, a, voluto in ((393331234567, "393339876543", 393339876543), (1234567890, "3339876543", 3339876543), (123456789.12, "123456789,55", 123456789.55)):
    d = C.cambia(foglio(["Nome", "Numero"], ["Anna", da]), "rubrica.xlsx", str(da).replace(".", ","), a)[0]
    ver(openpyxl.load_workbook(io.BytesIO(d)).active["B2"].value == voluto, f"in Excel un numero lungo resta intero: {a}", openpyxl.load_workbook(io.BytesIO(d)).active["B2"].value)
for prima, cerca, nuovo, voluto in (
        ("Fattura n. 480/2026 del 5/12/2026, importo 480", "480", "510", "Fattura n. 480/2026 del 5/12/2026, importo 510"),
        ("Tel. 333 480 1234, canone 480", "480", "510", "Tel. 333 480 1234, canone 510"),
        ("Il 5/12/2026 alle 5, via Roma 5", "5", "6", "Il 5/12/2026 alle 6, via Roma 6"),
        ("Canone: 480\nMese: gennaio", "480", "510 euro", "Canone: 510\nMese: gennaio"),
        ("€ 1.200,00", "1200 euro", "1350,5 euro", "€ 1.350,50"), ("480.50", "480,50", "510", "510.00"), ("12.000", "12000", "13500", "13.500"),
        ("perche\u0301 no", "perché", "poiché", "poiché no"), ("Un mazzo di fiori rossi", "Rossi", "Bianchi", "Un mazzo di fiori bianchi")):
    try:
        d = C.cambia(prima.encode(), "x.txt", cerca, nuovo)[0].decode()
    except C.Errore as exc:
        d = str(exc)
    ver(d == voluto, f"«{cerca}» → «{nuovo}» in «{prima[:40]}»", d)
d = C.cambia(b"Affitto 480", "x.txt", "Affitto", "Affitto casa")[0]
try:
    ver(False, "la seconda volta non lo cambia ancora", C.cambia(d, "x.txt", "Affitto", "Affitto casa"))
except C.GiaCosi:
    ver(d == b"Affitto casa 480", "ripetuto due volte resta «Affitto casa», e dice che e' gia' cosi'")
e = no("Un mazzo di fiori rossi".encode(), "b.txt", "Rossi", "Bianchi")
try:
    C.cambia("Un mazzo di fiori rossi".encode(), "b.txt", "Rossi", "Bianchi", tanti=True)
    ver(False, "in tanti file insieme «fiori rossi» non e' il signor Rossi")
except C.Errore as exc:
    ver("NON C'E'" in str(exc) and not e, "in tanti file insieme «fiori rossi» non e' il signor Rossi; in un file solo, detto da lui, si'", exc)
d = C.cambia("Il sig. ROSSI, e Rossi".encode(), "a.txt", "Rossi", "Bianchi", tanti=True)[0]
ver(d.decode() == "Il sig. ROSSI, e Bianchi" and any("ROSSI" in str(x) for x in C.rimaste(d, "a.txt", "Rossi", "Bianchi")), "«ROSSI», scritto in un altro modo: resta, e lo dice", d)
import csv  # noqa: E402
import json  # noqa: E402
import xml.dom.minidom  # noqa: E402
d = C.cambia(b"voce,euro,mese\nAffitto,480,gennaio\n", "spese.csv", "480", "510,50")[0]
ver([len(r) for r in csv.reader(io.StringIO(d.decode()))] == [3, 3] and b"510.5" in d, "una tabella con le virgole: «510,50» non aggiunge una colonna", d)
d = C.cambia(b"id,importo,qta\n1,480,3\n", "ordini.csv", "480", "510")[0]
ver(d == b"id,importo,qta\n1,510,3\n", "due caselle vicine non sono un numero solo", d)
d = C.cambia("voce;euro\nAffitto;480,00\n".encode(), "spese.csv", "480 euro", "510,50 euro")[0]
ver(d.decode() == "voce;euro\nAffitto;510,50\n", "col punto e virgola la virgola resta quella dei decimali", d)
d = C.cambia(b"<a><nome>Rossi srl</nome></a>", "fattura.xml", "Rossi srl", "Rossi & Figli srl")[0]
ver(xml.dom.minidom.parseString(d).documentElement.firstChild.firstChild.data == "Rossi & Figli srl", "in una fattura XML la «&» si scrive come si deve", d)
ver(C.cambia(b"<a><nome>Rossi &amp; Figli</nome></a>", "fattura.xml", "Rossi & Figli", "Bianchi")[0] == b"<a><nome>Bianchi</nome></a>", "e quella che c'e' gia' si trova")
d = C.cambia(b'{"nome": "Rossi"}', "x.json", "Rossi", 'Rossi "il vecchio"')[0]
ver(json.loads(d)["nome"] == 'Rossi "il vecchio"', "in un JSON le virgolette non lo rompono", d)
e = no("Telefono: 333 5550101\nEmail: anna@verdolini.test".encode(), "curriculum.txt", "Telefono", "333 5550142")
ver("SOLO IL NOME" in e and "333 5550101" in e, "«cambia il numero di telefono»: si cambia il numero, non la parola «Telefono»", e)
ver(C.cambia("Telefono: 333 5550101".encode(), "curriculum.txt", "333 5550101", "333 5550142")[0] == b"Telefono: 333 5550142", "e col numero vecchio va")
ver(any("480,00" in str(x) for x in C.rimaste("Canone 480 euro. Totale € 480,00".encode(), "x.txt", "480 euro", "510 euro") or [""]) or
    b"510,00" in C.cambia("Canone 480 euro. Totale € 480,00".encode(), "x.txt", "480 euro", "510 euro")[0], "lo stesso importo scritto in un altro modo: o si cambia o si dice")
b = bytearray(foglio(["Canone", "480 euro"] * 60))
z = zipfile.ZipFile(io.BytesIO(bytes(b)))
i = z.getinfo("xl/worksheets/sheet1.xml")
b[i.header_offset + 30 + len(i.filename) + 40:i.header_offset + 30 + len(i.filename) + 48] = b"\x00" * 8
e = no(bytes(b), "rotto.xlsx", "480 euro", "510 euro")
ver("rovinat" in e or "non si legge" in e, "un documento rovinato a meta' lo dice, senza rompersi", e)
t0 = time.time()
grande = ("voce;euro;mese\n" + "Affitto casa;480,00;gennaio\n" * 40000).encode()
d, n, r = C.cambia(grande, "spese.csv", "480 euro", "510 euro")
C.rimaste(d, "spese.csv", "480 euro", "510 euro")
ver(n == 40000 and time.time() - t0 < 8, "40.000 righe di una tabella in pochi secondi", (n, time.time() - t0))
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
