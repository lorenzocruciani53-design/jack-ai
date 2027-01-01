"""Tolta una riga dal preventivo, il «Totale» scritto a mano sotto resta quello di prima: Jack se ne accorge (1/1/2027)."""
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx
import openpyxl

from app import totale_rimasto as T

FILE = "Documenti/preventivo nozze.docx"
RIGHE = [("Voce", "Quantità", "Importo"), ("Noleggio sala", "1", "600,00 €"), ("Servizio audio", "1", "280,00 €"), ("Fiori", "12", "240,00 €"), ("Luci", "1", "360,00 €"), ("Totale", "", "1.480,00 €")]


def testo(righe, sotto="Grazie."):
    return "Preventivo\n" + "\n".join(" | ".join(r) for r in righe) + f"\n{sotto}"


def dopo(prima, adesso, a=None, esito=None, azione="cambia_testo"):
    s = {"documenti_letti": {FILE: prima}}
    a = a or {"file": [FILE], "cerca": "x", "testo": "y"}
    return (T.nota(s, a, adesso) if T.serve(s, azione, a, {"quanti": 1} if esito is None else esito) else "non serve"), s


senza = [r for r in RIGHE if r[0] != "Servizio audio"]
n, s = dopo(testo(RIGHE), testo(senza))
ver("1200" in n.replace(".", "") and "1480" in n.replace(".", ""), "tolta una riga: il totale giusto e' 1.200", n)
ver("1200" in T.manca(s, "Ho tolto il servizio audio.").replace(".", "") and not T.manca(s, "Ho tolto il servizio audio."), "se risponde senza cambiarlo si dice, una volta sola")
n, s = dopo(testo(RIGHE), testo([*senza[:-1], ("Totale", "", "1.200,00 €")]))
ver(n == "" and not T.manca(s, "Fatto."), "cambiato anche il totale: niente da dire", n)
n, s = dopo(testo(RIGHE), testo([RIGHE[0], ("Noleggio sala", "1", "650,00 €"), *RIGHE[2:]]))
ver("1530" in n.replace(".", ""), "cambiato un importo: il totale non torna piu'", n)
n, s = dopo(testo(RIGHE), testo([*RIGHE[:-1], ("Torta", "1", "200,00 €"), RIGHE[-1]]))
ver("1680" in n.replace(".", ""), "aggiunta una riga: lo stesso", n)
n, s = dopo("Chi | Quanto\nInes | 120\nUgo | 30\nZoe | 50\nTotale | 200", "Chi | Quanto\nInes | 120\nUgo | 30\nTotale | 200")
ver("150" in n, "anche una tabella di due colonne", n)
# dove non si deve dire niente
for nome, prima, adesso in [("il totale non tornava gia' prima", testo([*RIGHE[:-1], ("Totale", "", "1.500,00 €")]), testo([*senza[:-1], ("Totale", "", "1.500,00 €")])),
                            ("non c'e' nessun totale", testo(RIGHE[:-1]), testo(senza[:-1])), ("cambiata solo una parola", testo(RIGHE), testo(RIGHE).replace("Fiori", "Fiori freschi")),
                            ("c'e' uno sconto in mezzo", testo([*RIGHE[:-1], ("Sconto", "", "80,00 €"), ("Totale", "", "1.400,00 €")]), testo([*senza[:-1], ("Sconto", "", "80,00 €"), ("Totale", "", "1.400,00 €")]))]:
    n, s = dopo(prima, adesso)
    ver(n in ("", "non serve") and not T.manca(s, "Fatto."), f"zitto: {nome}", n)
ver(dopo(testo(RIGHE), testo(senza), esito={"quanti": 0})[0] == "non serve", "non ha cambiato niente: non si rilegge")
ver(dopo(testo(RIGHE), testo(senza), azione="rinomina")[0] == "non serve", "un nome cambiato non c'entra")
for brutti in ({}, None, {"file": None}, {"file": [1]}, {"file": ["a", "b"]}):
    ver(not T.serve({"documenti_letti": {FILE: testo(RIGHE)}}, "cambia_testo", brutti or {}, {"quanti": 1}), f"non cade: {brutti}")
ver(T.nota({}, {}, None) == "" and T.manca({}, None) == "", "niente di niente")
t0 = time.perf_counter()
T.nota({}, {"file": FILE}, "Totale | " + "a | " * 60_000)
T.nota({}, {"file": FILE}, "Totale " + " " * 200_000 + "|")
ver(time.perf_counter() - t0 < 1, "svelta anche con testi enormi", time.perf_counter() - t0)


def preventivo():
    d = docx.Document()
    d.add_paragraph("Preventivo per il matrimonio")
    t = d.add_table(rows=0, cols=3)
    for r in RIGHE:
        for c, v in zip(t.add_row().cells, r):
            c.text = v
    d.add_paragraph("Validità trenta giorni.")
    d.save(DOC / "preventivo nozze.docx")


pulita()
preventivo()
LEGGE, TOGLIE = ("pc_file_leggi", {"azione": "leggi", "file": FILE}), ("pc_file_cambia", {"azione": "cambia_testo", "file": [FILE], "cerca": "Servizio audio", "togli": True})
TOTALE = ("pc_file_cambia", {"azione": "cambia_testo", "file": [FILE], "cerca": "1.480,00 €", "testo": "1.200,00 €"})
r, volte = jack("Nel preventivo nozze in Documenti togli il servizio audio, non lo vogliono più", [LEGGE], [TOGLIE], "Ho tolto il servizio audio.", [TOTALE], "Ho tolto il servizio audio e il totale adesso è 1.200,00 €.")
tutto = "\n".join(str(m.get("content")) for v in volte for m in v)
righe = [[c.text for c in x.cells] for x in docx.Document(DOC / "preventivo nozze.docx").tables[0].rows]
ver("il totale scritto li' sotto non torna piu'" in tutto, "un giro intero: glielo dice appena tolta la riga", tutto[-900:])
ver(righe == [list(x) for x in senza[:-1]] + [["Totale", "", "1.200,00 €"]], "e il file finisce giusto", righe)

pulita()
w = openpyxl.Workbook()
for x in [("Chi", "Quanto", "Note"), ("Ines", 120, "benzina"), ("Ugo", 30, "pane"), ("Zoe", 50, "museo"), ("Totale", 200, None)]:
    w.active.append(x)
w.save(DOC / "gita.xlsx")
GITA = "Documenti/gita.xlsx"
r, volte = jack("In gita.xlsx in Documenti togli la riga di Zoe", [("pc_file_leggi", {"azione": "leggi", "file": GITA})], [("pc_foglio", {"che": "togli", "file": GITA, "quale": "Zoe"})], "Ho tolto Zoe.",
                [("pc_foglio", {"che": "scrivi", "file": GITA, "quale": "Totale", "colonna": "Quanto", "valore": 150})], "Ho tolto Zoe, e il totale adesso è 150.")
v = [[c.value for c in x] for x in openpyxl.load_workbook(DOC / "gita.xlsx").active]
ver(v[-1][:2] == ["Totale", 150] and len(v) == 4, "anche in un Excel col totale scritto a mano", v)
fine()
