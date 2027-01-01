"""Cercava un documento per una parola precisa, e ha aperto quello accanto (app/l_altro_documento.py)."""
import pathlib, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from docx import Document  # noqa: E402
from app import file_pc  # noqa: E402
from casa_finta import DOC, DOWN, fine, jack, ver  # noqa: E402


def word(p, *righe):
    d = Document()
    for r in righe:
        d.add_paragraph(r)
    d.save(p)


word(DOC / "curriculum Ines.docx", "Ines Verdolini", "Attestato HACCP, valido fino al 10 novembre 2026")
word(DOWN / "attestato_17.docx", "Igiene degli alimenti - HACCP", "Si attesta che Ines Verdolini ha superato la prova.", "Rilasciato il 12 novembre 2026, vale tre anni.")
word(DOWN / "attestato_98.docx", "Sicurezza sul lavoro, 4 ore", "Si attesta che Ines Verdolini ha frequentato il corso.", "Rilasciato il 30 ottobre 2026, vale cinque anni.")
DOMANDA = "nel curriculum di Ines Verdolini ho rifatto l'haccp, l'attestato è nei download: correggi fino a quando vale"
CERCA = ("pc_file_leggi", {"azione": "cerca", "cartella": "Download", "cerca": "haccp"})
leggi = lambda n: ("pc_file_leggi", {"azione": "leggi", "file": f"Download/{n}"})  # noqa: E731
CAMBIA = ("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/curriculum Ines.docx", "cerca": "valido fino al 10 novembre 2026", "testo": "valido fino al 30 ottobre 2031"})
GIUSTA = ("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/curriculum Ines.docx", "cerca": "valido fino al 30 ottobre 2031", "testo": "valido fino al 12 novembre 2029"})


def tutto(volte) -> str:
    return "\n".join(str(m.get("content")) for v in volte for m in v)


r, volte = jack(DOMANDA, [CERCA], [leggi("attestato_98.docx")], [CAMBIA], "Ho messo fino al 30 ottobre 2031.", [leggi("attestato_17.docx")], [GIUSTA], "Vale fino al 12 novembre 2029.")
t = tutto(volte)
ver("«haccp» non c'e' scritto da nessuna parte" in t and "attestato_17.docx" in t.split("non c'e' scritto da nessuna parte")[1][:300], "sotto a quello sbagliato dice qual e' il giusto", t[-1500:])
ver("non l'hai mai aperto" in t and "2029" in str(r["reply"]), "e se ha scritto lo stesso, glielo fa ricontrollare", r["reply"])
word(DOC / "curriculum Ines.docx", "Ines Verdolini", "Attestato HACCP, valido fino al 10 novembre 2026")
r, volte = jack(DOMANDA, [CERCA], [leggi("attestato_17.docx")], [("pc_file_cambia", {**GIUSTA[1], "cerca": "valido fino al 10 novembre 2026"})], "Fatto: vale fino al 12 novembre 2029.")
ver("da nessuna parte. C'e' scritto in" not in tutto(volte) and "mai aperto" not in tutto(volte), "aperto quello giusto, non dice niente")
word(DOC / "curriculum Ines.docx", "Ines Verdolini", "Attestato HACCP, valido fino al 10 novembre 2026")
r, volte = jack(DOMANDA, [CERCA], [leggi("attestato_98.docx")], [leggi("attestato_17.docx")], [("pc_file_cambia", {**GIUSTA[1], "cerca": "valido fino al 10 novembre 2026"})], "Fatto: vale fino al 12 novembre 2029.")
ver("mai aperto" not in tutto(volte), "li ha letti tutti e due: la risposta passa")
ver(all(map(file_pc._e_una_sigla, ("haccp", "ISEE", "730", "f24", "imu"))) and not any(map(file_pc._e_una_sigla, ("contratto affitto", "assicurazione", "bolletta"))), "che cosa e' una parola precisa")
fine()
