"""I difetti trovati coi lavori della serie F (1/1/2027), rifatti in piccolo con una richiesta intera: risposte finte dell'AI, file veri in una cartella finta."""
import pathlib, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import openpyxl  # noqa: E402
from docx import Document  # noqa: E402
from casa_finta import DOC, fine, jack, ver  # noqa: E402


def excel(p, *fogli):
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli:
        f = w.create_sheet(nome)
        for r in righe:
            f.append(r)
    w.save(p)


# ---- «mettilo in un foglio nuovo li' dentro»: l'AI manda «aggiungi» su un foglio che non c'e'
excel(DOC / "gita.xlsx", ("Spese", [["Chi", "Quanto"], ["Ines", 120], ["Ugo", 30]]))
RIGHE = [{"Nome": "Ines", "Deve": -45}, {"Nome": "Ugo", "Deve": 45}]
r, volte = jack("In Documenti c'è gita.xlsx con le spese: metti in un foglio nuovo lì dentro che si chiama Conti quanto deve ognuno",
                [("pc_foglio", {"che": "aggiungi", "file": "Documenti/gita.xlsx", "foglio": "Conti", "righe": RIGHE})], [("pc_foglio", {"che": "aggiungi", "file": "Documenti/gita.xlsx", "foglio": "Conti", "righe": RIGHE})], "Ho fatto il foglio Conti.")
w = openpyxl.load_workbook(DOC / "gita.xlsx")
ver(w.sheetnames == ["Spese", "Conti"], "il foglio nuovo c'e', e quello di prima anche", w.sheetnames)
ver("Conti" in w.sheetnames and [[c.value for c in x] for x in w["Conti"].iter_rows()] == [["Nome", "Deve"], ["Ines", -45], ["Ugo", 45]], "coi dati giusti", "Conti" in w.sheetnames and [[c.value for c in x] for x in w["Conti"].iter_rows()])
tutto = "\n".join(str(m.get("content")) for v in volte for m in v)
ver('"che": "foglio", "foglio": "Conti"' in tutto and '"che": "aggiungi", "righe": [{"Chi": "…"' not in tutto, "la chiamata pronta e' quella del foglio nuovo, non una riga in fondo alle spese", tutto[-1500:])
ver([[c.value for c in x] for x in w["Spese"].iter_rows()] == [["Chi", "Quanto"], ["Ines", 120], ["Ugo", 30]], "e le spese sono com'erano")

# ---- «nel curriculum di Ines»: un documento suo, senza dire dove sta, e i controlli ci sono lo stesso
d = Document()
for t in ("Ines Verdolini", "Telefono 333 5550101"):
    d.add_paragraph(t)
d.save(DOC / "curriculum Ines.docx")
r, volte = jack("nel curriculum di Ines cambia il telefono in 333 5550102", "Certo! Ecco come fare: apri il file con Word e cambia il numero.",
                [("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/curriculum Ines.docx", "cerca": "333 5550101", "testo": "333 5550102"})], "Fatto: adesso il telefono è 333 5550102.")
ver("333 5550102" in "\n".join(p.text for p in Document(DOC / "curriculum Ines.docx").paragraphs), "non finisce con «Ecco come fare»", r["reply"])
fine()
