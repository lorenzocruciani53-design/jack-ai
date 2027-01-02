"""Un documento senza titolo non si chiama «Documento (4)» (app/senza_titolo.py): 2/1/2027. Nomi inventati."""
import time

from casa_finta import DOC, fine, jack, ver

from app import senza_titolo as S

s = lambda testo, sopra="", **k: {"formato": "word", "sezioni": [{"titolo": sopra, "testo": testo}], **k}  # noqa: E731
a = S.a_posto(s("ciao", "Documenti/parti/Elio.docx"))
ver(a["titolo"] == "Documenti/parti/Elio.docx" and a["sezioni"] == [{"titolo": "", "testo": "ciao"}], "il percorso diventa il nome", a)
for che, x in (("ha già il titolo", s("ciao", "Documenti/Elio.docx", titolo="Elio")), ("è un titolo vero", s("ciao", "Scena prima")), ("niente sezioni", {"formato": "word", "titolo": "x"}), ("storto", {"sezioni": "ciao"})):
    ver(S.a_posto(x) is x, f"non tocca: {che}")
for testo, titolo, atteso in (("Oratorio di Fontanella\nCOPIONE DI: Amina\n=====\n\nORSO: Nel secchio?", "", "Copione di Amina"), ("Gentile Ugo,\nciao.", "Invito alla cena", "Invito alla cena"), ("Ricetta della torta di mele\n\nFarina 300 g", "", "Ricetta della torta di mele"),
                              ("Mittente: Ugo Conti\nData: 3 gennaio\nOggetto: Disdetta della palestra\n\nSpett.le", "", "Disdetta della palestra"), ("Una frase lunga che finisce col punto, e quindi non è il titolo di niente.", "", ""), ("", "", ""), ("Fontanella, 3 gennaio 2027\nGentile Ada,", "", "")):
    ver(S.nome(s(testo, titolo)) == atteso, f"si chiama: {atteso or 'come prima'}", S.nome(s(testo, titolo)))
ver(S.nome({**s("Ricetta"), "titolo": "Torta"}) == "", "col titolo resta il suo")

(DOC / "parti").mkdir()
r, _v = jack("Fammi due fogli Word, uno per Elio e uno per Greta, nella cartella parti nei Documenti, con le loro battute", [("crea_file", s("RICCIO: Io ne ho solo nove", "Documenti/parti/Elio.docx"))], [("crea_file", s("Oratorio\nCOPIONE DI: Greta\n\nGALLINA: Anche la mia!"))], "Fatti: Elio e Greta.")
nomi = sorted(str(f.relative_to(DOC)).replace("\\", "/") for f in DOC.rglob("*.docx"))
ver(len(nomi) == 2 and nomi[0].endswith("Copione di Greta.docx") and nomi[1].endswith("Elio.docx"), "in Jack intero", nomi)
from docx import Document  # noqa: E402

dentro = "\n".join(p.text for p in Document(DOC / nomi[1]).paragraphs)
ver("Elio.docx" not in dentro and "Io ne ho solo nove" in dentro, "il percorso non finisce scritto nella pagina", dentro)
t0 = time.time()
for storto in (None, 3, [], {"sezioni": [None, 3]}, {"sezioni": [{"titolo": None, "testo": None}]}, {"sezioni": ["a: B\n" * 50000]}, {"sezioni": [{"testo": "x" * 400000, "titolo": "y" * 9000}]}):
    S.a_posto(storto), S.nome(storto)
ver(time.time() - t0 < 1, "svelto", round(time.time() - t0, 2))
fine()
