"""I conti si fanno sul documento intero (app/dentro_i_documenti.interi, 2/1/2027): tre capitoli lunghi risultavano tutti di 5.979 battute, perche' dei testi letti se ne tiene solo l'inizio."""
import re

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx
import openpyxl

from app import dentro_i_documenti as D

pulita()
(DOC / "libro").mkdir(parents=True, exist_ok=True)
VERE = {}
for n, k in (("capitolo 1", 150), ("capitolo 2", 210), ("capitolo 3", 40)):
    d = docx.Document()
    for x in (righe := [f"Il mulino numero {i} girava piano, {n}, sotto la pioggia di marzo." for i in range(k)]):
        d.add_paragraph(x)
    d.save(DOC / "libro" / f"{n}.docx")
    VERE[n] = sum(map(len, righe))
CHIEDE = "Nei Documenti, nella cartella libro, ci sono tre capitoli. Quante battute ha ognuno, spazi compresi?"
for come, mosse in (("uno alla volta", [[("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/libro", "file": f"{n}.docx"})] for n in VERE]), ("tutti insieme", [[("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/libro"})]])):
    _r, volte = jack(CHIEDE, *mosse, "Ecco.")
    t = str(volte)
    conti = {m[1]: int(m[2].replace(".", "")) for m in re.finditer(r"- «(capitolo \d)\.docx»: ([\d.]+) (?:caratteri|battute)", t[max(0, t.find("BATTUTE")):])}
    ver(conti == VERE, f"capitoli lunghi, letti {come}: il conto è quello vero", (conti, VERE))

LUNGO = "\n".join(f"Riga numero {i} di un documento molto lungo." for i in range(2000))
s = {"documenti_letti": {"Documenti/a.docx": LUNGO[:6000], "Documenti/b.docx": "corto"}, "letti_interi": {"Documenti/a.docx": LUNGO}}
ver(D.interi(s) == {"Documenti/a.docx": LUNGO, "Documenti/b.docx": "corto"}, "intero dove c'è, e se no quello che c'è")
ver(D.interi({}) == {} and D.interi({"documenti_letti": {"a": "x"}}) == {"a": "x"}, "senza i testi interi")
fine()
