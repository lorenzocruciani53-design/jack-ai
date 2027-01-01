"""«Quante crocette ci sono di ogni colore?» contate dal programma (app/quante_caselle.py), e «B» e «b» nella legenda sono due righe diverse (app/foglio.py). 2/1/2027."""
import io
import shutil
import time

import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver

from app import quante_caselle as Q
from app import somme

CHIEDE = "Lo schema è schema barca, un Excel nei Documenti: ogni casella è una crocetta e la lettera dice il colore. Nella pagina Legenda mi riempi la colonna Crocette, con quante ce ne sono di ogni colore?"
COLORI = [("B", "blu notte", 311), ("b", "azzurro", 3325), ("M", "marrone", 433), ("R", "rosso", 321)]


def barca(accanto=False, solo_schema=False):
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Schema"
    for y in range(3, 23):
        for x in range(3, 23):
            f.cell(y, x, "R" if y < 8 and x < 9 else "M" if y < 12 else "b" if (x + y) % 5 == 0 else "B")
    vere = {s: sum(c.value == s for r in f.iter_rows() for c in r) for s, _n, _f in COLORI}
    if solo_schema:
        pass
    elif accanto:
        for i, (s, n, filo) in enumerate(COLORI):
            f.cell(3 + i, 25, s), f.cell(3 + i, 26, n)
    else:
        g = w.create_sheet("Legenda")
        g.append(["Segno", "Colore", "Numero del filo", "Crocette"])
        for s, n, filo in COLORI:
            g.append([s, n, filo, None])
    b = io.BytesIO()
    w.save(b)
    return b.getvalue(), vere


dati, vere = barca()
nota = somme.nota("", dati, "schema barca.xlsx", CHIEDE)
ver(all(f"«{s}» {n} = {vere[s]}" in nota for s, n, _f in COLORI) and "due cose diverse" in nota and sum(vere.values()) == 400 and "In tutto 400" in nota, "contate una per una, col nome del colore", nota)
ver("quante righe" not in nota.split("caselle contate")[1].split("\n")[0], "senza conti sulle righe dello schema", nota)
dati2, _v = barca(accanto=True)
nota2 = somme.nota("", dati2, "barca.xlsx", CHIEDE)
ver(all(f"«{s}» {n} = {vere[s]}" in nota2 for s, n, _f in COLORI), "la legenda accanto allo schema non si conta", nota2)
dati3, _v = barca(solo_schema=True)
ver(f"«B» = {vere['B']}" in somme.nota("", dati3, "barca.xlsx", "quante crocette ci sono per ogni lettera?"), "anche senza legenda, se parla di crocette")
ver("caselle contate" not in somme.nota("", dati3, "barca.xlsx", "quanto ho speso in tutto?"), "se non parla di caselle e non c'è una legenda, niente")
ver("caselle contate" not in somme.nota("", dati, "schema barca.xlsx", "fammi un riepilogo"), "se non chiede quante, niente")
spese = [["Data", "Voce", "Euro"]] + [[f"0{i % 9 + 1}/01/2026", "pane", "3,50"] for i in range(60)]
ver(Q.schema(spese) is None and not Q.conti([("Spese", spese)], "quante caselle sono piene?"), "un elenco di spese non è uno schema")
numeri = [[str(x * y) for x in range(1, 20)] for y in range(1, 20)]
ver(Q.schema(numeri) is None, "una tabella di numeri nemmeno")
diversi = [[f"{chr(65 + x)}{chr(65 + y)}" for x in range(20)] for y in range(20)]
ver(Q.schema(diversi) is None, "tante sigle tutte diverse nemmeno")

# ---- «B» e «b»: due righe della legenda
pulita()
DOC.mkdir(parents=True, exist_ok=True)
for come, righe in (("con la colonna", [{"Segno": s, "Crocette": n} for s, n in vere.items()]), ("con «quale»", [{"quale": s, "Crocette": n} for s, n in vere.items()])):
    (DOC / "schema barca.xlsx").write_bytes(dati)
    r, volte = jack(CHIEDE, [("pc_foglio", {"file": "Documenti/schema barca.xlsx", "che": "guarda", "foglio": "Legenda"}), ("pc_foglio", {"file": "Documenti/schema barca.xlsx", "che": "compila", "foglio": "Legenda", "righe": righe})], "Ho riempito la colonna Crocette.")
    f = openpyxl.load_workbook(DOC / "schema barca.xlsx")["Legenda"]
    ver({f.cell(i, 1).value: f.cell(i, 4).value for i in range(2, 6)} == vere, f"ognuna sulla sua riga, {come}", [[c.value for c in x] for x in f.iter_rows()])
w = openpyxl.Workbook()
w.active.append(["Nome", "Telefono"])
for n in ("Rossi Anna", "ROSSI ANNA", "Bini Leo"):
    w.active.append([n, None])
w.save(DOC / "soci.xlsx")
r, volte = jack("nel foglio soci nei documenti metti il telefono di Rossi Anna: 333 5550111", [("pc_foglio", {"file": "Documenti/soci.xlsx", "che": "compila", "righe": [{"Nome": "Rossi Anna", "Telefono": "333 5550111"}]})], "Non so quale delle due righe è.")
f = openpyxl.load_workbook(DOC / "soci.xlsx").active
ver(not f.cell(3, 2).value and not f.cell(2, 2).value, "un nome scritto due volte resta da scegliere", [[c.value for c in x] for x in f.iter_rows()])
t0 = time.thread_time()
Q.conti([("Schema", [["B", "b", "M", "blu notte"] * 100 for _ in range(900)])] * 3, CHIEDE)
ver(time.thread_time() - t0 < 6, "uno schema enorme", time.thread_time() - t0)
fine()
