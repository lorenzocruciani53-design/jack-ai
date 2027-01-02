"""Il foglio della benzina: l'anno giusto nelle righe nuove, e le caselle vuote che si dimenticava (anno_delle_righe.py, con_un_programma.resta). Nomi inventati."""
import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver

from app import anno_delle_righe as A, con_un_programma as C

FOGLIO = "[Foglio: Benzina]\nData | Km | Litri | Euro\n2026-10-03 00:00:00 | 41200 | 20 | 35,10\n2026-10-29 00:00:00 | 41650 | 18 | 31,90\n2026-11-28 00:00:00 | 42010 | 19 | 33,40"
st = lambda altri="5/12 litri 20 euro 35", foglio=FOGLIO: {"documenti_letti": {"Documenti/benzina.xlsx": foglio, "Documenti/foglietti.txt": altri}}  # noqa: E731
agg = lambda *date, **k: {"che": "aggiungi", "file": "Documenti/benzina.xlsx", "righe": [{"Data": d, "Km": 42500, "Litri": 20, "Euro": 35} for d in date], **k}  # noqa: E731
CH = "segna nel foglio della benzina i rifornimenti dei foglietti"

s = st()
d = A.fermo(s, agg("2025-12-05", "19/12/2025"), CH)
ver("2026-12-05" in d and "19/12/2026" in d and "28/11/2026" in d, "un anno indietro: le righe giuste pronte", d)
ver(A.fermo(s, agg("2025-12-05"), CH) == "", "si ferma una volta sola")
ver("«05/12/26»" in d or "05/12/26" in A.fermo(st(), agg("05/12/25"), CH), "anche con l'anno corto")
for nome, stato, a, c in (
        ("l'anno giusto", st(), agg("2026-12-05"), CH), ("l'anno dopo", st(), agg("2027-01-02"), CH), ("l'anno lo dice lui", st(), agg("2025-12-05"), CH + " del 2025"), ("l'anno sta nei documenti", st("5/12/2025 litri 20"), agg("2025-12-05"), CH),
        ("una riga di poco prima", st(), agg("2026-11-20"), CH), ("due anni prima", st(), agg("2024-12-05"), CH), ("una giusta e una no", st(), agg("2026-12-05", "2025-12-19"), CH), ("date in disordine nel foglio", st(foglio=FOGLIO + "\n2026-01-01 | 1 | 1 | 1"), agg("2025-12-05"), CH),
        ("non e' una data", st(), agg("venerdi"), CH), ("senza foglio letto", {}, agg("2025-12-05"), CH), ("scrivi", st(), {"che": "scrivi", "file": "x"}, CH), ("righe strane", st(), {"che": "aggiungi", "file": "Documenti/benzina.xlsx", "righe": ["a", None]}, CH), ("niente", st(), {}, None)):
    ver(A.fermo(stato, a, c) == "", f"zitto: {nome}", A.fermo(stato, a, c))

# in Jack intero: il foglio vero
pulita()
w = openpyxl.Workbook()
w.active.title = "Benzina"
for r in (("Data", "Km", "Litri"), ("03/10/2026", 41200, 20), ("29/10/2026", 41650, 18), ("28/11/2026", 42010, 19)):
    w.active.append(r)
w.save(DOC / "benzina.xlsx")
(DOC / "foglietti.txt").write_text("5/12 km 42500 litri 21", "utf-8")
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/benzina.xlsx"}), ("pc_file_leggi", {"azione": "leggi", "file": "Documenti/foglietti.txt"})]
righe = lambda d: [("pc_foglio", {"file": "Documenti/benzina.xlsx", "che": "aggiungi", "righe": [{"Data": d, "Km": 42500, "Litri": 21}]})]  # noqa: E731
r, v = jack("Segna in benzina.xlsx, nei Documenti, il rifornimento che sta in foglietti.txt", LEGGI, righe("05/12/2025"), righe("05/12/2026"), "Fatto: ho aggiunto il rifornimento del 5 dicembre.")
ultima = [str(c.value) for c in list(openpyxl.load_workbook(DOC / "benzina.xlsx").active.rows)[-1]]
ver("2026" in ultima[0] and "2025" not in str([[c.value for c in x] for x in openpyxl.load_workbook(DOC / "benzina.xlsx").active.rows]), "nel foglio c'è solo l'anno giusto", ultima)


# la seconda chiamata
def programma(**k):
    return {"programma": {"risultati": {"t": [1]}, "pezzi": {"t.nuove": [{"Data": "x"}], "t.riempite": [{"Data": "a"}, {"Data": "b"}]},
                          "in_coppia": {"t": {"nuove": '{"file": "Documenti/benzina.xlsx", "che": "aggiungi", "righe": "{{t.nuove}}"}', "riempite": '{"file": "Documenti/benzina.xlsx", "che": "compila", "righe": "{{t.riempite}}"}'}}, **k}}
NUOVE, RIEMPITE = ({"file": "Documenti/benzina.xlsx", "che": "aggiungi", "righe": "{{t.nuove}}"}, {"file": "Documenti/benzina.xlsx", "che": "compila", "righe": "{{t.riempite}}"})
s = programma()
ver(C.resta(s, "Fatto.") == "", "non ha scritto niente: non è un pezzo")
C.metti(s, "pc_foglio", NUOVE)
d = C.resta(s, "Ho aggiunto le righe e riempito le caselle.")
ver('"che": "compila"' in d and "2 di quelle" in d and "{{t.riempite}}" in d, "mancano le caselle da riempire", d)
ver(C.resta(s, "Fatto.") == "", "lo dice una volta")
s = programma()
C.metti(s, "pc_foglio", RIEMPITE)
ver('"che": "aggiungi"' in C.resta(s, "Fatto."), "e al contrario")
for seconda in (RIEMPITE, {"file": "benzina.xlsx", "che": "scrivi", "quale": "5/11", "colonna": "Litri", "valore": 17}, {"file": "Documenti/benzina.xlsx", "che": "compila", "righe": [{"Data": "a"}]}):
    s = programma()
    C.metti(s, "pc_foglio", NUOVE)
    C.metti(s, "pc_foglio", seconda)
    ver(C.resta(s, "Fatto.") == "", f"le ha fatte tutte e due: {seconda['che']}")
s = programma()
C.metti(s, "pc_foglio", NUOVE)
C.metti(s, "pc_foglio", {"file": "Documenti/altro.xlsx", "che": "compila", "righe": []})
ver(C.resta(s, "Fatto.") != "", "un altro file non conta")
ver(C.resta({}, "x") == "" and C.resta({"programma": {}}, None) == "", "senza niente, zitto")
fine()
