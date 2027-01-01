"""Una riga mai detta dall'utente dentro a un curriculum: la risposta lo dice (app/scritto_da_me.py)."""
import json, pathlib, sys
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from docx import Document  # noqa: E402
from app import note_tradotte, scritto_da_me as S  # noqa: E402
from casa_finta import DOC, fine, jack, ver  # noqa: E402


def word(p, *righe):
    d = Document()
    for r in righe:
        d.add_paragraph(r)
    d.save(p)


VOCE = ["Gennaio 2024 - in corso", "Commessa, Ferramenta Ponte, Cori", "Cassa e ordini dei clienti."]
NUOVA = "Preparazione dei primi piatti e riordino della dispensa."


def mosse(nome, riga=NUOVA):
    return [[("pc_file_leggi", {"azione": "leggi", "file": f"Documenti/{nome}"})], [("pc_file_cambia", {"azione": "cambia_testo", "file": f"Documenti/{nome}", "cerca": VOCE[0], "testo": f"Novembre 2026 - in corso\nAiuto cuoca, mensa di Ponte Rosso\n{riga}\n\nGennaio 2024 - ottobre 2026"})]]


CHIEDE = "nel curriculum di Ines metti per primo che da novembre 2026 lavoro alla mensa di Ponte Rosso come aiuto cuoca, scritto come gli altri, e la ferramenta l'ho lasciata a ottobre"
word(DOC / "curriculum Ines.docx", "Ines Verdolini", *VOCE)
r, _v = jack(CHIEDE, *mosse("curriculum Ines.docx"), "Ho messo il lavoro nuovo per primo, e la ferramenta finisce a ottobre 2026.")
ver("non me l'avevi detto, l'ho scritto io" in r["reply"] and NUOVA.rstrip(".") in r["reply"], "la riga inventata si dice", r["reply"])
word(DOC / "curriculum Ines due.docx", "Ines Verdolini", *VOCE)
r, _v = jack(CHIEDE.replace("di Ines", "Ines due"), *mosse("curriculum Ines due.docx"), f"Ho messo il lavoro nuovo per primo. La riga «{NUOVA}» l'ho scritta io: controlla se va bene.")
ver("non me l'avevi detto" not in r["reply"], "se lo dice lei, non si ripete", r["reply"])
word(DOC / "curriculum Ines tre.docx", "Ines Verdolini", *VOCE)
r, _v = jack(CHIEDE.replace("di Ines", "Ines tre") + ". preparo i primi piatti e riordino la dispensa", *mosse("curriculum Ines tre.docx"), "Fatto: il lavoro nuovo è per primo.")
ver("non me l'avevi detto" not in r["reply"], "se l'ha detto l'utente, niente", r["reply"])
word(DOC / "volantino.docx", "Festa di paese", *VOCE)
r, _v = jack("nel volantino aggiungi una riga che inviti la gente alla festa", [("pc_file_cambia", {"azione": "aggiungi", "file": "Documenti/volantino.docx", "testo": "Vi aspettiamo numerosi con musica, dolci e giochi per bambini."})], "Aggiunta.")
ver("non me l'avevi detto" not in r["reply"], "in un volantino le parole le mette Jack", r["reply"])
tagliata = json.dumps({"azione": "cambia_testo", "file": "curriculum.docx", "cerca": VOCE[0], "testo": NUOVA}, ensure_ascii=False)[:-10]   # nei fatti restano 400 caratteri
ver(S.righe({"fatti_pc": [("pc_file_cambia", tagliata, "PC1: Cambiato")]}) == [NUOVA[:-8]], "una chiamata tagliata si legge lo stesso", S.righe({"fatti_pc": [("pc_file_cambia", tagliata, "PC1: Cambiato")]}))
ver(S.righe({"fatti_pc": [("pc_file_cambia", "{rotto", "PC1: Cambiato"), ("pc_file_cambia", None, None)]}) == [], "fatti scritti male: niente")
ver(note_tradotte.FRASI and "You hadn't told me this" in str(note_tradotte.FRASI), "la nota c'e' nelle altre lingue")
fine()
