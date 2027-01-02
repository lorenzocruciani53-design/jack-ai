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
ver("".join(x.text for x in N.paragraphs[0].runs if x.bold) == "510 eu", "ogni lettera col suo carattere, com'era", [(x.text, x.bold) for x in N.paragraphs[0].runs])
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
ver("Il canone è di <text:span>510</text:span> euro." in z.read("content.xml").decode() and z.infolist()[0].compress_type == 0, "LibreOffice", z.read("content.xml").decode())

# ---- una riga di tabella scritta come si legge, e il grassetto che resta (26/12/2026: «Quello del 18 febbraio comincia alle 20.30»; ha cambiato tutte e cinque le serate)
def programma():
    D = docx.Document()
    t = D.add_table(1, 3)
    for c, x in zip(t.rows[0].cells, ("Giovedì", "Film", "Ora")):
        c.text = x
    for riga in (("4 febbraio", "Il faro spento", "21.00"), ("18 febbraio", "Due biglietti per Siena", "21.00"), ("25 febbraio", "Un cane di nome Lunedì", "20.45"), ("4 marzo", "Sei fratelli e un forno", "21.00")):
        r = t.add_row()
        for i, x in enumerate(riga):
            r.cells[i].paragraphs[0].add_run(x).italic = i == 1
    p = D.add_paragraph("Il biglietto costa ")
    p.add_run("4 euro").bold = True
    p.add_run(". La tessera 20 euro.")
    f = io.BytesIO()
    D.save(f)
    return f.getvalue()


def ore(dati):
    return [[c.text for c in r.cells] for r in docx.Document(io.BytesIO(dati)).tables[0].rows]


P = programma()
VOLUTE = [["Giovedì", "Film", "Ora"], ["4 febbraio", "Il faro spento", "21.00"], ["18 febbraio", "Due biglietti per Siena", "20.30"], ["25 febbraio", "Un cane di nome Lunedì", "20.45"], ["4 marzo", "Sei fratelli e un forno", "21.00"]]
for cerca, nuovo in (("18 febbraio | Due biglietti per Siena | 21.00", "18 febbraio | Due biglietti per Siena | 20.30"), ("| 18 febbraio | Due biglietti per Siena | 21.00 |", "| 18 febbraio | Due biglietti per Siena | 20.30 |"),
                     ("Due biglietti per Siena | 21.00", "Due biglietti per Siena | 20.30"), ("Due biglietti per Siena", "Due biglietti per Siena | 20.30"), ("18 febbraio | due biglietti per siena | 21.00", "18 febbraio | Due biglietti per Siena | 20.30"),
                     ("18 febbraio | Due biglietti per Siena | 21.00", "20.30"), ("18 febbraio | Due biglietti per Siena | 21.00", "18 febbraio |  Due biglietti per Siena  | 20.30")):
    try:
        d, n, r = C.cambia(P, "cineforum.docx", cerca, nuovo)
        ver(ore(d) == VOLUTE and n == 1 and r[0][1].endswith("| 20.30") and docx.Document(io.BytesIO(d)).tables[0].rows[2].cells[1].paragraphs[0].runs[0].italic, f"una riga di tabella: «{cerca}» → «{nuovo}»", (ore(d), n, r))
    except C.Errore as exc:
        ver(False, f"una riga di tabella: «{cerca}» → «{nuovo}»", exc)
d, n, r = C.cambia(P, "cineforum.docx", "4 febbraio | Il faro spento | 21.00\n4 marzo | Sei fratelli e un forno | 21.00", "4 febbraio | Il faro spento | 20.30\n4 marzo | Sei fratelli e un forno | 20.30")
ver([x[2] for x in ore(d)] == ["Ora", "20.30", "21.00", "20.45", "20.30"] and n == 2, "due righe insieme, anche non vicine", ore(d))
gia = C.cambia(P, "cineforum.docx", "18 febbraio | Due biglietti per Siena | 21.00", "18 febbraio | Due biglietti per Siena | 20.30")[0]
for cerca, nuovo in (("18 febbraio | Due biglietti per Siena | 21.00", "18 febbraio | Due biglietti per Siena | 20.30"), ("Due biglietti per Siena", "Due biglietti per Siena | 20.30")):
    try:
        C.cambia(gia, "cineforum.docx", cerca, nuovo)
        ver(False, "già così: non scrive « | » dentro a una casella")
    except C.GiaCosi:
        ver(True, "già così: non scrive « | » dentro a una casella")
ver("riga intera" in (e := no(P, "cineforum.docx", "21.00", "20.30 | sala grande")) or "righe" in e, "« | » dentro a una casella: no, e dice come si fa", e)
ver("18 febbraio | Due biglietti per Siena | 21.00" in (e := no(P, "cineforum.docx", "18 febbraio | Due biglietti per Sienna | 21.00", "18 febbraio | Due biglietti per Siena | 20.30")).split("\n")[1], "sbagliata di una lettera: la riga vera, intera", e)
D = docx.Document(io.BytesIO(C.cambia(P, "cineforum.docx", "Il biglietto costa 4 euro.", "Il biglietto costa 5 euro.")[0]))
ver(D.paragraphs[0].text == "Il biglietto costa 5 euro. La tessera 20 euro." and [(x.text, bool(x.bold)) for x in D.paragraphs[0].runs] == [("Il biglietto costa ", False), ("5 euro", True), (". La tessera 20 euro.", False)],
    "la frase intera riscritta: il prezzo resta in grassetto", [(x.text, x.bold) for x in D.paragraphs[0].runs])
D = docx.Document(io.BytesIO(C.cambia(P, "cineforum.docx", "Il biglietto costa 4 euro", "Il biglietto ridotto costa solo 4 euro e 50")[0]))
ver(D.paragraphs[0].text == "Il biglietto ridotto costa solo 4 euro e 50. La tessera 20 euro.", "parole in più nella frase", D.paragraphs[0].text)
D = docx.Document(io.BytesIO(C.cambia(P, "cineforum.docx", "La tessera 20 euro", "Chi viene sempre paga meno")[0]))
ver(D.paragraphs[0].text == "Il biglietto costa 4 euro. Chi viene sempre paga meno.", "una frase tutta diversa", D.paragraphs[0].text)
rnd = __import__("random").Random(7)
parole = "il la costa 4 5 euro 20.30 21.00 biglietto, (sala) grande e poi «ora» 18/02 a".split(" ")
rotte = []
for _ in range(4000):
    v = " ".join(rnd.choice(parole) for _ in range(rnd.randint(1, 12)))
    w = v.split(" ")
    for _k in range(rnd.randint(1, 4)):
        if (che := rnd.random()) < 0.4 and w:
            w[rnd.randrange(len(w))] = rnd.choice(parole)
        elif che < 0.7:
            w.insert(rnd.randint(0, len(w)), rnd.choice(parole))
        elif len(w) > 1:
            del w[rnd.randrange(len(w))]
    n, t = " ".join(w), v
    for a, b, x in sorted(C.solo_il_diverso(v, n), reverse=True):
        t = t[:a] + x + t[b:]
    if t != n:
        rotte.append((v, n, t))
ver(not rotte, "4.000 frasi cambiate a caso: il risultato è sempre quello chiesto", rotte[:2])
T = "Giorno;Film;Ora\r\n18 febbraio;Due biglietti per Siena;21.00\r\n4 marzo;Sei fratelli;21.00\r\n".encode()
ver(C.cambia(T, "cineforum.csv", "18 febbraio | Due biglietti per Siena | 21.00", "18 febbraio | Due biglietti per Siena | 20.30")[0] == T.replace(b"Siena;21.00", b"Siena;20.30"), "una riga di un CSV, scritta come si legge")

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
b = bytearray(z.fp.getvalue())
b[b.index(b"PK\x01\x02") + 6] = 200   # l'indice dice una versione che non esiste (2/1/2027: si fermava tutto)
e = no(bytes(b), "rotto.xlsx", "480 euro", "510 euro")
ver("rovinat" in e, "anche quando e' rovinato l'indice", e)
t0 = time.time()
grande = ("voce;euro;mese\n" + "Affitto casa;480,00;gennaio\n" * 40000).encode()
d, n, r = C.cambia(grande, "spese.csv", "480 euro", "510 euro")
C.rimaste(d, "spese.csv", "480 euro", "510 euro")
ver(n == 40000 and time.time() - t0 < 8, "40.000 righe di una tabella in pochi secondi", (n, time.time() - t0))
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
