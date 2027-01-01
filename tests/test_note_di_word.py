"""Le note a pie' di pagina e i commenti di un documento Word: stanno in un altro pezzo del file, e Jack non li leggeva (1/1/2027)."""
import io
import pathlib
import re
import sys
import zipfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import docx  # noqa: E402

from app import attachments, ufficio  # noqa: E402

esiti = []
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}", flush=True)


def con_le_note(note="", fine="", commenti="", corpo=None):
    """Un documento di python-docx con dentro i pezzi delle note, come li scrive Word."""
    d = docx.Document()
    for r in ("Preventivo per il tetto", "Totale 4.800 euro", "Inizio lavori a marzo"):
        d.add_paragraph(r)
    b = io.BytesIO()
    d.save(b)
    fuori = io.BytesIO()
    with zipfile.ZipFile(b) as prima, zipfile.ZipFile(fuori, "w", zipfile.ZIP_DEFLATED) as dopo:
        for n in prima.namelist():
            x = prima.read(n)
            if n == "word/document.xml":
                t = x.decode("utf-8")
                t = t.replace("Totale 4.800 euro</w:t></w:r>", 'Totale 4.800 euro</w:t></w:r><w:r><w:footnoteReference w:id="2"/></w:r>' + ('<w:r><w:commentReference w:id="0"/></w:r>' if commenti else ""))
                t = t.replace("Inizio lavori a marzo</w:t></w:r>", 'Inizio lavori a marzo</w:t></w:r><w:r><w:footnoteReference w:id="1"/></w:r>' + ('<w:r><w:endnoteReference w:id="1"/></w:r>' if fine else ""))
                x = (corpo(t) if corpo else t).encode("utf-8")
            dopo.writestr(n, x)
        for n, x in (("footnotes", note), ("endnotes", fine), ("comments", commenti)):
            if x:
                dopo.writestr(f"word/{n}.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:{n} {W}>{x}</w:{n}>')
    return fuori.getvalue()


def nota(n, testo, tipo="", che="footnote", chi=""):
    return f'<w:{che} w:id="{n}"{f" w:type={chr(34)}{tipo}{chr(34)}" if tipo else ""}{f" w:author={chr(34)}{chi}{chr(34)}" if chi else ""}><w:p><w:r><w:t>{testo}</w:t></w:r></w:p></w:{che}>'


DIVIDE = nota(-1, "", "separator") + nota(0, "", "continuationSeparator")
testo = attachments.parole_del_file(con_le_note(DIVIDE + nota(1, "Se non piove.") + nota(2, "IVA esclusa, al 10 per cento.")), "preventivo.docx")[0]
ver("(Nota a piè di pagina 1, dopo «Totale 4.800 euro»: IVA esclusa, al 10 per cento.)" in testo, "la nota si legge, e si sa a che cosa e' attaccata", testo)
ver(testo.index("IVA esclusa") < testo.index("Se non piove") and "(Nota a piè di pagina 2, dopo «Inizio lavori a marzo»" in testo, "nell'ordine in cui stanno nella pagina", testo)
ver("Totale 4.800 euro\n" in testo, "nel testo non ci sono segni in piu'", testo)
testo = attachments.parole_del_file(con_le_note(DIVIDE + nota(2, "IVA esclusa."), nota(1, "Salvo permesso del Comune.", che="endnote"), nota(0, "Chiedere lo sconto!", che="comment", chi="Ines Verdolini")), "preventivo.docx")[0]
ver("(Nota in fondo 1, dopo «Inizio lavori a marzo»: Salvo permesso del Comune.)" in testo and "(Commento di Ines Verdolini, dopo «Totale 4.800 euro»: Chiedere lo sconto!)" in testo, "anche quelle in fondo, e i commenti con chi li ha scritti", testo)
testo = attachments.parole_del_file(con_le_note(DIVIDE + nota(2, "IVA esclusa.") + nota(9, "Nota tolta l'anno scorso.")), "preventivo.docx")[0]
ver("tolta l'anno scorso" not in testo and "IVA esclusa" in testo, "una nota senza piu' il suo richiamo non si vede nella pagina, e non si legge", testo)
ver(attachments.parole_del_file(con_le_note(), "preventivo.docx")[0].strip().endswith("Inizio lavori a marzo"), "richiami senza il pezzo delle note: il testo e basta")
ver("Inizio lavori a marzo" in attachments.parole_del_file(con_le_note("<w:footnote w:id='2'><w:p>"), "preventivo.docx")[0], "un pezzo delle note rotto non ferma la lettura")
enorme = attachments.parole_del_file(con_le_note(DIVIDE + "".join(nota(n, "parola " * 400) for n in range(1, 400))), "preventivo.docx")[0]
ver(len(enorme) < 60_000, "tante note lunghe: non riempiono tutto", len(enorme))
ver(not re.search(r"Nota|Commento", ufficio.testo_word(io.BytesIO(con_le_note(corpo=lambda t: re.sub(r"<w:r><w:footnoteReference[^>]*/></w:r>", "", t))), 100_000)[0]), "senza note niente")
print(f"\n{sum(esiti)}/{len(esiti)} prove passate")
sys.exit(0 if all(esiti) else 1)
