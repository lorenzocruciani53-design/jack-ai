"""«Mi aggiungi lì dentro un foglio con quanto devo dare a ognuno, e il totale in fondo?» (1/1/2027): una riga per vestito invece che per persona, e «Gina Bossi» due volte perché una era tutta minuscola."""
import datetime
import json

import casa_finta
from casa_finta import DOC, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import conti_a_programma as C, pronti_fogli, somme, stesso_nome as S

CHIEDE = ("La gente mi porta i vestiti usati, io li vendo e poi dividiamo. In mercatino.xlsx, nei Documenti, c'è scritto chi me li ha portati, il prezzo e il giorno che li ho venduti. A chi me li porta do il 60 per cento del prezzo. "
          "Mi aggiungi lì dentro un foglio con quanto devo dare a ognuno per dicembre, e il totale in fondo?")
D = datetime.datetime
CAPI = [("Cappotto", "Gina Bossi", 45, D(2026, 12, 3)), ("Borsa", "Tullia Nardi", 28, D(2026, 11, 28)), ("Sciarpa", "Gina Bossi", 10, D(2026, 12, 5)), ("Gonna", "Tullia Nardi", 10, D(2026, 12, 5)), ("Impermeabile", "gina bossi", 35, D(2026, 12, 12)), ("Jeans", "Amos Ricci", 20, D(2026, 12, 20))]
PROG = """
quanto = {}
for r in fogli["Capi"]:
    g = data(r["Venduto il"])
    if g and g.year == 2026 and g.month == 12:
        quanto[r["Portato da"]] = quanto.get(r["Portato da"], 0) + numero(r["Prezzo"]) * 0.6
righe = [{"chi": k, "Da dare": round(v, 2)} for k, v in quanto.items()]
totali = {"Totale da dare": round(sum(quanto.values()), 2)}
note = ["solo dicembre"]
"""

ver(S.scelte(["Gina Bossi", "Gina Bossi", "gina bossi", "GINA  BOSSI", "Amos Ricci"]) == {"gina bossi": "Gina Bossi", "GINA  BOSSI": "Gina Bossi"}, "un nome scritto in tre modi", S.scelte(["Gina Bossi", "gina bossi"]))
ver(S.scelte(["a1", "A1", "Rossi M.", "Rossi Mario", "sì", "Sì", "10 m", "10 M"]) == {}, "i codici e i nomi a metà restano com'erano")
ver(S.scelte(["NICOLÒ VERDI", "Nicolò Verdi", "Nicolo Verdi"])["NICOLÒ VERDI"].startswith("Nicol") and S.scelte([]) == {} and S.scelte([None, 3]) == {}, "accenti, vuoti")
ver(pronti_fogli.vuole_un_foglio(CHIEDE, "Documenti/mercatino.xlsx"), "«mi aggiungi lì dentro un foglio» è un foglio nuovo")
for t, vuole in (("C'è già un foglio con le spese: aggiungi lì dentro la riga del pane", False), ("aggiungi in fondo un foglio con i totali dentro a spese.xlsx", True), ("aggiungi la riga del pane in spese.xlsx", False)):
    ver(pronti_fogli.vuole_un_foglio(t, "spese.xlsx") == vuole, t)

pulita()
w = openpyxl.Workbook()
w.active.title = "Capi"
w.active.append(["Capo", "Portato da", "Prezzo", "Venduto il"])
for r in CAPI:
    w.active.append(list(r))
w.save(DOC / "mercatino.xlsx")
INTERO = (DOC / "mercatino.xlsx").read_bytes()


def scrive(messaggi, *a, **k):
    return PROG if any("Scrivi il programmino che calcola" in str(x["content"]) for x in messaggi) else None


RIGA[0] = scrive
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/mercatino.xlsx"]})]
VOCI = [{"Capo": n, "Portato da": c, "Prezzo": p, "Da dare": round(p * 0.6, 2)} for n, c, p, g in CAPI if g.month == 12]
MALE = [("pc_foglio", {"file": ["Documenti/mercatino.xlsx"], "che": "foglio", "foglio": "Da dare a dicembre", "righe": VOCI})]
BENE = [("pc_foglio", {"file": ["Documenti/mercatino.xlsx"], "che": "foglio", "foglio": "Conti di dicembre", "righe": [{"Portato da": "Gina Bossi", "Da dare": 54}, {"Portato da": "Tullia Nardi", "Da dare": 6}, {"Portato da": "Amos Ricci", "Da dare": 12}, {"Portato da": "Totale", "Da dare": 72}]})]
FATTO = "Ho aggiunto il foglio «Conti di dicembre» in mercatino.xlsx: Gina Bossi 54 €, Tullia Nardi 6 €, Amos Ricci 12 €, in tutto 72 €."
r, volte = jack(CHIEDE, LEGGE, MALE, BENE, FATTO, FATTO)
strumenti = [str(m["content"]) for v in volte for m in v if m.get("role") == "tool"]
letto = next((t for t in strumenti if "CONTI GIA' FATTI da Jack con un programma" in t), "")
ver("Gina Bossi: Da dare 54" in letto and "gina bossi:" not in letto and "scritta in due modi" in letto, "nei conti è una persona sola", letto[-1200:])
ver("gina bossi =" not in letto, "anche nelle somme per nome", letto[:1500])
pronta = next((x for x in letto.split("\n") if x.startswith("- pc_foglio con ")), "")
ver(pronta and json.loads(pronta[16:])["righe"] == BENE[0][1]["righe"] and json.loads(pronta[16:])["foglio"] == "Conti di dicembre", "la chiamata è già pronta, col totale", pronta)
ver(any("una riga sola per ognuno" in t and "gina bossi" in t.lower() for t in strumenti), "una riga per vestito: si ferma")
fogli = openpyxl.load_workbook(DOC / "mercatino.xlsx")
ver(fogli.sheetnames == ["Capi", "Conti di dicembre"] and [[c.value for c in r] for r in fogli["Conti di dicembre"].iter_rows()] == [["Portato da", "Da dare"], ["Gina Bossi", 54], ["Tullia Nardi", 6], ["Amos Ricci", 12], ["Totale", 72]], "il foglio sul computer",
    (fogli.sheetnames, [[c.value for c in r] for r in fogli[fogli.sheetnames[-1]].iter_rows()]))
ver(fogli["Capi"]["B6"].value == "gina bossi", "nel file il nome resta scritto com'era")
(DOC / "mercatino.xlsx").write_bytes(INTERO)
r, volte = jack(CHIEDE, LEGGE, MALE, MALE, FATTO, FATTO)
ver(len(openpyxl.load_workbook(DOC / "mercatino.xlsx").sheetnames) == 2, "se insiste, passa")
ver(C._nome_suo("i conti di dicembre e gennaio", {"Capi": []}) == "Conti" and C._nome_suo("dicembre", {"Conti di dicembre": []}) == "Conti di dicembre 2", "come si chiama il foglio nuovo")
fine()
