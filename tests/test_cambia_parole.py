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
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
