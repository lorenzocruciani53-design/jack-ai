"""Leggendo una tabella le caselle vuote restano al loro posto: «Amato Leo | (vuota) | (vuota) | sì» (25/12/2026).

    python tests/test_caselle_vuote.py"""
import io
import os
import sys

os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import docx  # noqa: E402
import openpyxl  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.util import Cm  # noqa: E402

from app import attachments, ufficio  # noqa: E402

errori = 0


def prova(nome, ok, extra=""):
    global errori
    errori += 0 if ok else 1
    print(("  OK   " if ok else "  FAIL ") + nome + ("" if ok else f"   {str(extra)[:600]}"))


GITA = (["Alunno", "Telefono", "Allergie", "Quota"], ["Amato Leo", None, None, "sì"], ["Bini Carlotta", "333 5550301", None, "sì"], ["Donati Emma", None, "noci", None], ["Forti Alice", None, None, None])
VOLUTE = "Alunno | Telefono | Allergie | Quota\nAmato Leo | (vuota) | (vuota) | sì\nBini Carlotta | 333 5550301 | (vuota) | sì\nDonati Emma | (vuota) | noci | (vuota)"


def excel(*fogli):
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli:
        s = w.create_sheet(nome)
        for r in righe:
            s.append(r)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


t = attachments.parole_del_file(excel(("3B", (["Gita alla fattoria"], *GITA, [None, None, "Totale", 45]))), "gita.xlsx")[0]
prova("Excel", VOLUTE in t and "Forti Alice | (vuota) | (vuota) | (vuota)" in t and t.startswith("[Foglio: 3B]\nGita alla fattoria\n"), t)
prova("la riga del totale si capisce", "(vuota) | (vuota) | Totale | 45" in t, t)
t = attachments.parole_del_file(excel(("Modulo", (["Nome:", "Marta"], [], ["Somma", None, None, None, 12]))), "modulo.xlsx")[0]
prova("un modulo non e' una tabella", "Nome: | Marta\nSomma | 12" in t, t)
t = attachments.parole_del_file(excel(("Largo", ([f"col{i}" for i in range(60)], ["a", *([None] * 58), "b"]))), "largo.xlsx")[0]
prova("un foglio larghissimo resta corto", t.endswith("\na | b"), t[-80:])
t = attachments.parole_del_file(excel(("Uno", (["Voce", "Importo"], ["luce", 45.5], ["gas", 30]))), "uno.xlsx")[0]
prova("senza buchi e' come prima", t == "[Foglio: Uno]\nVoce | Importo\nluce | 45.5\ngas | 30", t)
d = docx.Document()
tab = d.add_table(len(GITA), 4)
for i, r in enumerate(GITA):
    for j, v in enumerate(r):
        tab.cell(i, j).text = v or ""
d.add_table(1, 5).cell(0, 2).text = "LOGO"
b = io.BytesIO()
d.save(b)
t = attachments.parole_del_file(b.getvalue(), "gita.docx")[0]
prova("Word", VOLUTE in t and "Forti Alice" in t, t)
prova("una tabella fatta per impaginare no", "\nLOGO" in t and "| LOGO" not in t, t)
p = Presentation()
s = p.slides.add_slide(p.slide_layouts[5])
s.shapes.title.text = "La gita"
tab = s.shapes.add_table(len(GITA), 4, Cm(1), Cm(4), Cm(20), Cm(6)).table
for i, r in enumerate(GITA):
    for j, v in enumerate(r):
        tab.cell(i, j).text = v or ""
b = io.BytesIO()
p.save(b)
t = attachments.parole_del_file(b.getvalue(), "gita.pptx")[0]
prova("PowerPoint", VOLUTE in t and "La gita" in t, t)
prova("i titoli delle colonne: parole corte, diverse, senza due punti", ufficio._e_una_testata(["A", "B"]) and not ufficio._e_una_testata(["A", "a"]) and not ufficio._e_una_testata(["A"]) and not ufficio._e_una_testata(["A", 3]))
print(f"\n{errori} errori" if errori else "\nTUTTO OK")
sys.exit(1 if errori else 0)
