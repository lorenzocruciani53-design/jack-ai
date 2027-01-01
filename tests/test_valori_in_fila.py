"""I valori di una colonna scritti in una riga sola (1/1/2027): «3;3,5;3;4» diventa una lista, una formula resta una formula."""
import time

from casa_finta import BASE, DOC, fine, jack, pulita, ver  # noqa: I001, F401 - per prima: vuota le chiavi

import openpyxl

from app import valori_in_fila as V

DIECI = ["3", "3,5", "3", "4", "3", "0", "2,75", "3", "4", "3"]
for t in ("3;3,5;3;4;3;0;2,75;3;4;3", "3\n3,5\n3\n4\n3\n0\n2,75\n3\n4\n3", '=["3", "3,5", "3", "4", "3", "0", "2,75", "3", "4", "3"]', "3, 3,5, 3, 4, 3, 0, 2,75, 3, 4, 3", "3 | 3,5 | 3 | 4 | 3 | 0 | 2,75 | 3 | 4 | 3", '["3","3,5","3","4","3","0","2,75","3","4","3"]'):
    ver(V.in_lista({"che": "colonna", "valori": t})["valori"] == DIECI, f"una fila: {t[:30]!r}", V.in_lista({"che": "colonna", "valori": t})["valori"])
ver(V.in_lista({"che": "colonna", "valori": ["3;4;5"]})["valori"] == ["3", "4", "5"], "una lista con dentro una riga sola")
ver(V.in_lista({"che": "colonna", "valori": "[3, 3.5, 4]"})["valori"] == [3, 3.5, 4], "numeri veri")
for t in ("=C4*2", "=SE(A4;B4;C4)", "=SOMMA(B4, C4)", "3", "", None, 3, ["3", "4"], {"4": "3"}, '{"4": "3", "5": "4"}'):
    ver(V.in_lista({"che": "colonna", "valori": t})["valori"] == t, f"resta com'è: {t!r}", V.in_lista({"che": "colonna", "valori": t}))
ver(V.in_lista({"che": "colonna", "valori": '"3",\n"3,5",\n"4"'})["valori"] == ["3", "3,5", "4"], "una per riga, con la virgola in fondo")
ver(V.in_lista({"che": "colonna", "valori": "3;;4"})["valori"] == ["3", "", "4"] and V.in_lista({"che": "colonna", "valori": "1.234,50; 950,00"})["valori"] == ["1.234,50", "950,00"], "una vuota in mezzo resta al suo posto")
for t in (" " * 199_000 + "x", "[" + "]" + " " * 199_000 + "x", "[" * 199_000, "," * 199_000, "[" + ", " * 99_000 + "]", "=" * 199_000):
    prima = time.perf_counter()
    V.in_lista({"che": "colonna", "valori": t})
    ver(time.perf_counter() - prima < 0.5, f"un testo enorme non ferma niente: {t[:5]!r}", time.perf_counter() - prima)
ver(V.in_lista({"che": "scrivi", "valori": "3;4"})["valori"] == "3;4", "solo per la colonna nuova")

pulita()
DOC.mkdir(parents=True, exist_ok=True)
lib = openpyxl.Workbook()
f = lib.active
f.append(["Giorno", "Entrata", "Uscita"])
for g, e, u in (("lunedì", "09:00", "12:00"), ("martedì", "09:00", "12:30"), ("venerdì", "10:00", "13:00")):
    f.append([g, e, u])
lib.save(DOC / "ore Ines.xlsx")
r, _v = jack("In ore Ines.xlsx nei Documenti aggiungi una colonna Ore con le ore di ogni giorno.", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["ore Ines.xlsx"]})], [("pc_foglio", {"file": "Documenti/ore Ines.xlsx", "che": "colonna", "nome_colonna": "Ore", "valori": "3;3,5;3"})],
             "Ho aggiunto la colonna Ore: 3, 3,5 e 3.")
f = openpyxl.load_workbook(DOC / "ore Ines.xlsx").active
ver([c.value for c in f["D"]][:4] == ["Ore", 3, 3.5, 3], "nel foglio vero ci sono tre numeri", [c.value for c in f["D"]])
fine()
