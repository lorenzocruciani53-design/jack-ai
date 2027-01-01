"""«Mettimelo in un foglio nuovo li' dentro che si chiama Conti» (1/1/2027): una linguetta nuova in un Excel che c'e' gia'. Il file scritto si rilegge con openpyxl, e gli altri pezzi devono restare uguali.

    python tests/test_foglio_nuovo.py"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import casa_finta as C
from casa_finta import DOC, jack, leggi, pulita, usa, ver

import openpyxl
from openpyxl.styles import Font, PatternFill

from app import conti_a_programma, foglio, foglio_nuovo, nel_foglio, pronti_fogli, scritto_e_detto
from app.ragionamento import fallito


def un_file(vestito=True) -> bytes:
    wb = openpyxl.Workbook()
    w = wb.active
    w.title = "Spese"
    for c, t in enumerate(("Giorno", "Che cosa", "Chi", "Quanto"), 1):
        k = w.cell(1, c, t)
        if vestito:
            k.font, k.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E78")
    for r, riga in enumerate((("4/12", "Voli", "Ines", 480), ("4/12", "Taxi", "Ugo", 46.5), ("5/12", "Cena", "Fulvio", 110.4), ("6/12", "Museo", "Ines", 20)), 2):
        for c, v in enumerate(riga, 1):
            w.cell(r, c, v)
        if vestito:
            w.cell(r, 4).number_format = '#,##0.00 "€"'
    wb.create_sheet("Cambio")["A1"] = "1 sterlina = 1,2 euro"
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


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


def fai(dati: bytes, nome: str, righe=None, file="x.xlsx"):
    try:
        return foglio_nuovo.fai(dati, file, {"foglio": nome, **({"righe": righe} if righe is not None else {})})
    except foglio.Errore as exc:
        return None, str(exc)


def letto(dati: bytes, nome: str, conti=True) -> list[list]:
    return [[c.value for c in r] for r in openpyxl.load_workbook(io.BytesIO(dati), data_only=conti)[nome].iter_rows()]


D = un_file()
CONTI = [{"Nome": "Ines", "Ha pagato": "=SOMMA.SE(Spese!C2:C5;A2;Spese!D2:D5)", "Gli toccava": 218.97, "Mi deve": "=[Gli toccava]-[Ha pagato]"},
         {"Nome": "Ugo", "Ha pagato": "=SOMMA.SE(Spese!C2:C5;A3;Spese!D2:D5)", "Gli toccava": 218.97, "Mi deve": "=Gli toccava-Ha pagato"},
         {"Nome": "Totale", "Ha pagato": "=SOMMA(B2:B3)", "Gli toccava": "=SOMMA(C2:C3)"}]

# ------------------------------------------------------------------ il file
d, r = fai(D, "Conti", CONTI)
ver(d is not None, "il foglio nuovo si fa", r)
wb = openpyxl.load_workbook(io.BytesIO(d))
ver(wb.sheetnames == ["Spese", "Cambio", "Conti"], "ed e' in fondo agli altri", wb.sheetnames)
ver(letto(d, "Conti", False) == [["Nome", "Ha pagato", "Gli toccava", "Mi deve"], ["Ines", "=SUMIF(Spese!C2:C5,A2,Spese!D2:D5)", 218.97, "=C2-B2"], ["Ugo", "=SUMIF(Spese!C2:C5,A3,Spese!D2:D5)", 218.97, "=C3-B3"],
                                 ["Totale", "=SUM(B2:B3)", "=SUM(C2:C3)", None]], "le formule, anche verso gli altri fogli e coi nomi delle colonne", letto(d, "Conti", False))
ver(letto(d, "Conti") == [["Nome", "Ha pagato", "Gli toccava", "Mi deve"], ["Ines", 500, 218.97, -281.03], ["Ugo", 46.5, 218.97, 172.47], ["Totale", 546.5, 437.94, None]], "coi risultati gia' scritti", letto(d, "Conti"))
s, sp = wb["Conti"], wb["Spese"]
ver(all(s.cell(1, c).font.b and s.cell(1, c).fill.fgColor.rgb == sp["A1"].fill.fgColor.rgb for c in range(1, 5)), "i nomi sono vestiti come quelli dell'altra tabella")
ver(s["B2"].number_format == sp["D2"].number_format and s["A4"].font.b and not s["A2"].font.b, "i soldi come gli altri soldi, il totale in grassetto", (s["B2"].number_format, s["A4"].font.b))
ver(all(s.column_dimensions[c].width >= len(str(s[c + "1"].value)) for c in "ABCD"), "le colonne sono larghe quanto serve", {c: s.column_dimensions[c].width for c in "ABCD"})
ver(letto(d, "Spese", False) == letto(D, "Spese", False) and letto(d, "Cambio") == letto(D, "Cambio"), "gli altri fogli dicono le stesse cose")
prima, dopo = zipfile.ZipFile(io.BytesIO(D)), zipfile.ZipFile(io.BytesIO(d))
cambiati = {n for n in prima.namelist() if prima.read(n) != dopo.read(n)}
ver(cambiati <= {"[Content_Types].xml", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml"} and set(dopo.namelist()) - set(prima.namelist()) == {"xl/worksheets/sheet3.xml"}, "e sono uguali byte per byte", cambiati)
d2, r2 = fai(d, "Saldo", [["Chi", "Quanto"], ["Ugo", "=Conti!D3"]])
ver(d2 is not None and letto(d2, "Saldo") == [["Chi", "Quanto"], ["Ugo", 172.47]] and openpyxl.load_workbook(io.BytesIO(d2)).sheetnames[-1] == "Saldo", "un altro ancora, che guarda quello appena fatto", r2)

d, r = fai(un_file(False), "Conti", [["Nome", "Quanto"], ["Ines", "1.045,00 €"], ["Ugo", "87,40 €"]])
s = openpyxl.load_workbook(io.BytesIO(d))["Conti"]
ver([[c.value for c in x] for x in s.iter_rows()] == [["Nome", "Quanto"], ["Ines", 1045], ["Ugo", 87.4]] and s["A1"].font.b and "€" in s["B2"].number_format and "0.00" in s["B2"].number_format, "valori in fila, i nomi in grassetto, gli euro coi centesimi", s["B2"].number_format)
d, r = fai(D, "Voti", [["Le pagelle"], ["Nome", "Voto"], ["Ines", 7.5], ["Ugo", 8]])
ver(letto(d, "Voti") == [["Le pagelle", None], ["Nome", "Voto"], ["Ines", 7.5], ["Ugo", 8]] and r["nomi"] == ["Nome", "Voto"], "col titolo sopra", r)
d, r = fai(D, "Febbraio")
ver(d is not None and letto(d, "Febbraio") in ([], [[None]]) and r["nuovo"], "vuoto, se non ha detto che cosa metterci", r)
d, r = fai(D, "Nomi & <altri>", [{"Nome": "Bar «Da Ugo» & figli", "Nota": "a < b"}])
ver(d is not None and letto(d, "Nomi & <altri>")[1] == ["Bar «Da Ugo» & figli", "a < b"], "le lettere che in un XML vogliono riguardo", r)

# ------------------------------------------------------------------ i nomi
for detto, atteso in (("Spese 1/2", "Spese 1-2"), ("[Conti]", "(Conti)"), ("'Conti'", "Conti"), ("  Conti   di casa ", "Conti di casa"), ("Perché?", "Perché"), ("Cronologia", "Cronologia 1"), ("History", "History 1"), ("a" * 40, "a" * 31), ("", ""), ("?*", "")):
    ver(foglio_nuovo.il_nome(detto) == atteso, f"il nome «{detto[:20]}»", foglio_nuovo.il_nome(detto))
ver(len(foglio_nuovo.il_nome("😀" * 30).encode("utf-16-le")) // 2 <= 31, "31 lettere come le conta Excel")
d, r = fai(D, "Spese 1/2", [["a", "b"], [1, 2]])
ver(d is not None and r["foglio"] == "Spese 1-2" and r["chiamato"] == "Spese 1/2", "il nome aggiustato si dice", r)
for nome, righe, perche in (("spese", [["a", "b"], [1, 2]], "c'e' gia'"), ("", [["a"]], "manca «foglio»"), ("X", [["a", "b"], [1, "=Pippo!A1"]], "Pippo")):
    d, r = fai(D, nome, righe)
    ver(d is None and perche in r, f"non si fa, e si dice perche': {perche}", r)
ver('"aggiungi"' in fai(D, "SPESE", [["a", "b"]])[1], "se c'e' gia' si dice che cosa usare")

# ------------------------------------------------------------------ i file che non si toccano, e quelli strani
W = "xl/workbook.xml"
chiuso = rifatto(D, {W: lambda x: re.sub(r"<workbookProtection[^>]*/>", "", x).replace("<bookViews>", '<workbookProtection lockStructure="1"/><bookViews>')})
d, r = fai(chiuso, "Conti", CONTI)
ver(d is None and "protetta" in r, "la struttura protetta", r)
macro = rifatto(D, {"xl/_rels/workbook.xml.rels": lambda x: x.replace("</Relationships>", '<Relationship Id="rId99" Type="http://schemas.microsoft.com/office/2006/relationships/vbaProject" Target="vbaProject.bin"/></Relationships>'), "xl/vbaProject.bin": b"x"})
d, r = fai(macro, "Conti", CONTI, "x.xlsm")
ver(d is None and "macro" in r, "le macro", r)
d, r = fai(D, "Conti", CONTI, "x.ods")
ver(d is None and ".xlsx" in r, "un file di un altro tipo", r)
d, r = fai(b"non e' un file Excel", "Conti", CONTI)
ver(d is None, "un file rotto", r)


def col_prefisso(x: str) -> str:
    x = re.sub(r"<(/?)([A-Za-z]\w*)(?=[\s/>])", r"<\1x:\2", x)
    return x.replace('xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"', 'xmlns:x="http://schemas.openxmlformats.org/spreadsheetml/2006/main"')


strano = rifatto(D, {W: col_prefisso})
d, r = fai(strano, "Conti", CONTI)
ver(d is None and "non" in r or d is not None and letto(d, "Conti") == [["Nome", "Ha pagato", "Gli toccava", "Mi deve"], ["Ines", 500, 218.97, -281.03], ["Ugo", 46.5, 218.97, 172.47], ["Totale", 546.5, 437.94, None]], "coi prefissi davanti ai nomi: giusto, o non si tocca", r)
ver(d is not None, "coi prefissi si fa", r)
fitto = rifatto(D, {"xl/_rels/workbook.xml.rels": lambda x: x.replace('"/xl/worksheets/', '"worksheets/')})
d, r = fai(fitto, "Conti", CONTI)
ver(d is not None and letto(d, "Conti")[1][1] == 500, "con gli indirizzi scritti in un altro modo", r)

# ------------------------------------------------------------------ sul computer: quello che si racconta, e «annulla»
pulita()
f = DOC / "viaggio.xlsx"
f.write_bytes(D)
CHIESTO = "In Documenti c'è viaggio.xlsx: fammi i conti di chi ha pagato. Mettimelo in un foglio nuovo lì dentro che si chiama Conti, con quanto ha pagato ognuno, quanto gli toccava e quanto mi deve."
s = C.stato(CHIESTO)
e = usa(s, "pc_foglio", file="Documenti/viaggio.xlsx", che="foglio", foglio="Conti", righe=CONTI)
ver("NON SCRITTO" in e and f.read_bytes() == D, "dei conti su un foglio mai letto: prima lo legge", e)
e = usa(s, "pc_foglio", file="Documenti/viaggio.xlsx", che="foglio", foglio="Conti", righe=CONTI)
ver(not fallito("pc_foglio", e) and "foglio nuovo «Conti»" in e and "Ugo" in e and "172,47" in e and "annulla" in e, "si racconta che e' nuovo, con le righe rilette", e)
ver(openpyxl.load_workbook(f).sheetnames == ["Spese", "Cambio", "Conti"], "e c'e' davvero")
ver(not C.DOMANDE, "l'ha chiesto lui: non si richiede", C.DOMANDE)
e = usa(s, "pc_file_cambia", azione="annulla")
ver(f.read_bytes() == D, "«annulla» lo rimette com'era, byte per byte", e)
usa(s, "pc_foglio", file="Documenti/viaggio.xlsx", che="foglio", foglio="Conti", righe=CONTI)
e = usa(s, "pc_foglio", file="Documenti/viaggio.xlsx", che="foglio", foglio="Conti", righe=CONTI)
ver(fallito("pc_foglio", e) and "c'e' gia'" in e, "rifarlo uguale non ne fa due", e)

# ------------------------------------------------------------------ le altre parole, e chi aggiunge a un foglio che non c'e'
for a, atteso in (({"che": "nuovo_foglio", "foglio": "Conti"}, "foglio"), ({"che": "crea foglio", "foglio": "Conti"}, "foglio"), ({"che": "add_sheet", "foglio": "Conti"}, "foglio"), ({"che": "aggiungi_linguetta", "foglio": "Conti"}, "foglio"),
                  ({"che": "aggiungi", "foglio": "Conti"}, "aggiungi"), ({"che": "aggiungi_riga"}, "aggiungi"), ({"che": "nuova_colonna"}, "colonna"), ({"che": "foglio"}, "guarda"), ({"che": "foglio", "righe": [{"a": 1}]}, "aggiungi")):
    ver(pronti_fogli.che_cosa(a) == atteso, f"{a} → {atteso}", pronti_fogli.che_cosa(a))
ver(pronti_fogli.per_il_pc({"che": "foglio", "nome_foglio": "Conti", "file": "x.xlsx"}).get("foglio") == "Conti", "il nome con un'altra chiave")
NON_C_E = "Errore: PC1: il foglio «Conti» non c'e'. I fogli sono: Spese, Cambio. Non ho cambiato niente."
A = {"azione": "foglio", "che": "aggiungi", "foglio": "Conti", "file": "Documenti/viaggio.xlsx", "righe": [{"Nome": "Ugo"}]}
ver((pronti_fogli.foglio_nuovo(A, NON_C_E, CHIESTO) or {}).get("che") == "foglio", "la chiamata si raddrizza")
for t in ("Aggiungi al foglio viaggio.xlsx una nuova linguetta Conti con i totali", "In viaggio.xlsx crea un foglio chiamato Conti coi totali", "Add a new sheet called Conti inside viaggio.xlsx"):
    ver(pronti_fogli.foglio_nuovo(A, NON_C_E, t) is not None, f"anche detta cosi': {t[:50]}")
for t, perche in (("Aggiungi Ugo al foglio Conti di viaggio.xlsx", "non ne ha chiesto uno nuovo"), ("Mettimi i conti di viaggio.xlsx in un file nuovo, con un foglio nuovo per i conti", "vuole un file nuovo"),
                  ("In viaggio.xlsx mettimelo in un foglio nuovo che si chiama Saldo", "il nome e' un altro")):
    ver(pronti_fogli.foglio_nuovo(A, NON_C_E, t) is None, f"qui no: {perche}")
ver(pronti_fogli.foglio_nuovo(A, "PC1: Aggiunte 1 riga", CHIESTO) is None and pronti_fogli.foglio_nuovo({**A, "che": "togli"}, NON_C_E, CHIESTO) is None, "ne' se e' andata bene, ne' per togliere")

for t, nome in ((CHIESTO, "Conti"), ("crea un foglio chiamato «Saldo finale» in viaggio.xlsx", "Saldo finale"), ("mettili in una nuova linguetta che si chiama Conti di Casa, coi totali", "Conti di Casa"), ("add a new sheet called Totals in it", "Totals"),
                ("in un foglio nuovo lì dentro", ""), ("Io mi chiamo Ugo. Fammi un foglio nuovo", "")):
    ver(pronti_fogli.come_si_chiama(t) == nome, f"il nome che ha detto lui: {nome or 'nessuno'}", pronti_fogli.come_si_chiama(t))
FATTI = {"righe": [{"chi": "ines", "pagato": 500, "quota": 218.96666, "deve": -281.0333}, {"chi": "ugo", "pagato": 46.5, "quota": 218.96666, "deve": 172.46666}], "totali": {}, "note": [], "persi": []}
TT = {"Spese": [{"Che cosa": "Voli", "Chi ha pagato": "Ines", "Quanto": 480}, {"Che cosa": "Taxi", "Chi ha pagato": "Ugo", "Quanto": 46.5}]}
gia = [json.loads(x) for x in conti_a_programma.pronte(FATTI, TT, "Documenti/viaggio.xlsx", CHIESTO)]
ver(gia and gia[0]["che"] == "foglio" and gia[0]["foglio"] == "Conti" and gia[0]["righe"][1] == {"Nome": "Ugo", "Pagato": 46.5, "Quota": 218.97, "Deve": 172.47}, "coi conti gia' fatti, la chiamata e' pronta", gia)
ver(conti_a_programma.pronte(FATTI, TT, "Documenti/viaggio.xlsx", "In viaggio.xlsx metti in un foglio nuovo quanto deve ognuno") == [], "senza il nome non se lo inventa, e non tocca l'altro foglio")

# ------------------------------------------------------------------ i numeri detti nella risposta
in_fila = {"che": "foglio", "foglio": "Conti", "righe": [["Nome", "Mi deve"], ["Ines", 12.5], ["Ugo", 172.47]]}
ver(scritto_e_detto.alla_cieca(in_fila), "i numeri fatti a mente si guardano anche qui")
ver(scritto_e_detto._sue_righe(in_fila) == [{"Nome": "Ines", "Mi deve": 12.5}, {"Nome": "Ugo", "Mi deve": 172.47}], "anche coi valori in fila", scritto_e_detto._sue_righe(in_fila))

s = C.stato(CHIESTO)
scritto_e_detto.segna(s, "foglio", {"che": "foglio", "foglio": "Conti", "righe": CONTI}, {"quanti": 3, "testo": "Aggiunto il foglio nuovo «Conti». 2 righe:\n- riga 2: Nome: Ines | Ha pagato: 500,00 € | Gli toccava: 218,97 | Mi deve: -281,03\n- riga 3: Nome: Ugo | Ha pagato: 46,50 € | Gli toccava: 218,97 | Mi deve: 172,47"})
tabella = "| Nome | Mi deve |\n|---|---|\n| Ugo | {} |"
ver(scritto_e_detto.diversi(s, tabella.format("127,47 €")) and not scritto_e_detto.diversi(s, tabella.format("172,47 €")), "e il risultato di una formula, detto sbagliato, si vede", s.get("numeri_scritti"))

# la risposta vera del computer, non una ricopiata qui: cambiando quelle parole, la chiamata non si raddrizzerebbe piu'
pulita()
f.write_bytes(D)
s = C.stato(CHIESTO)
leggi(s, azione="leggi", file="Documenti/viaggio.xlsx")
e = usa(s, "pc_foglio", file="Documenti/viaggio.xlsx", che="aggiungi", foglio="Conti", righe=CONTI[:2])
ver("foglio nuovo «Conti»" in e or (pronti_fogli.foglio_nuovo({**A, "righe": CONTI[:2]}, e, CHIESTO) or {}).get("che") == "foglio", "l'errore vero si riconosce", e)
pulita()
f.write_bytes(D)
e = nel_foglio.fai({"che": "foglio", "foglio": "Conti", "file": ["Documenti/viaggio.xlsx"], "righe": CONTI, "prova": True})["testo"]
ver(f.read_bytes() == D and e.startswith("Aggiungere un foglio nuovo in Documenti/viaggio.xlsx") and "«Conti»" in e and "172,47" in e, "l'anteprima dice che cosa si farebbe, e non tocca niente", e)

# ------------------------------------------------------------------ una richiesta intera
pulita()
f.write_bytes(D)
r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/viaggio.xlsx"})], [("pc_foglio", {"file": "Documenti/viaggio.xlsx", "che": "foglio", "foglio": "Conti", "righe": CONTI[:2]})],
                "Ho aggiunto a viaggio.xlsx il foglio Conti: Ines ha pagato 500,00 € e Ugo 46,50 €. Ugo ti deve 172,47 €.")
ver("Conti" in openpyxl.load_workbook(f).sheetnames and letto(f.read_bytes(), "Spese", False) == letto(D, "Spese", False), "dalla richiesta al foglio nuovo", r["reply"])
ver("172,47" in r["reply"], "e lo dice", r["reply"])
C.fine()
