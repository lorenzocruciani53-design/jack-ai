"""Il file chiesto e scritto solo nella chat lo crea il programma (app/file_promesso.py); quello che non e' un documento resta testo."""
import io
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
import docx
import openpyxl
import pypdf

from app import file_promesso as F

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


def pdf(b):
    return " ".join(" ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(b)).pages).split())


for frase, atteso in (("Preparami in PDF una guida per il cliente sulla caldaia", "pdf"), ("Scrivimi in Word un contratto d'appalto", "word"), ("Fammi un Excel con le spese", "excel"),
                      ("fai il regolamento in pdf", "pdf"), ("Mi serve una lettera di diffida, in formato Word", "word"),
                      ("Riassumi questo PDF", ""), ("Come si fa un PDF?", ""), ("Scrivimi la formula di Excel per sommare", ""), ("Fammi un riassunto del PDF", ""), ("Scrivi una lettera al sindaco", ""),
                      ("Traduci il file word in inglese", ""), ("Apri Word e scrivi una lettera", ""), ("Fammelo in Word e in PDF", ""), (None, "")):
    ver(F.formato_chiesto(frase) == atteso, f"{frase!r} -> {atteso or 'niente'}", F.formato_chiesto(frase))

GUIDA = ("Ecco la guida per il cliente.\n\n**Uso e manutenzione della caldaia**\n\n## Ogni giorno\n\n- Tieni la pressione tra **1 e 1,5 bar**.\n- Non coprire i termosifoni.\n\n## Ogni anno\n\n"
         + "Chiama il tecnico per il controllo, perché la caldaia sia sicura. " * 6 + "\n\nVuoi che aggiunga il numero di telefono?")
r = F.dal_testo("Preparami in PDF una guida per il cliente sulla caldaia", GUIDA)
x = pdf(r[1]) if r else ""
ver(r and "Uso e manutenzione della caldaia" in x and "1 e 1,5 bar" in x and "Ogni anno" in x, "la guida diventa un PDF", x)
ver("Ecco la guida" not in x and "Vuoi che" not in x and "**" not in x and "#" not in x, "senza convenevoli, asterischi e cancelletti", x)
ver(r and r[3] == GUIDA, "la risposta resta com'era")

r = F.dal_testo("Preparami in PDF una guida sulla caldaia", "Non posso creare file PDF da qui. " + GUIDA)
ver(r and "Non posso" not in r[3] and "Non posso" not in pdf(r[1]), "via la scusa: il file c'e'", r and r[3][:80])

LETTERA = "Certo, ecco la lettera.\n\n```\nSpett.le Verdolini Srl\n\nOggetto: sollecito di 2.300 €\n\n" + "Vi invitiamo a pagare quanto dovuto entro quindici giorni. " * 9 + "\n\nDistinti saluti\nRossi\n```\n\nCopiala dove vuoi."
r = F.dal_testo("Scrivimi in Word una lettera di sollecito", LETTERA)
testo = "\n".join(p.text for p in docx.Document(io.BytesIO(r[1])).paragraphs) if r else ""
ver("Verdolini" in testo and "Distinti saluti" in testo and "Copiala" not in testo and "```" not in testo, "la lettera nel riquadro diventa un Word", testo[:300])

TAB = "Ecco il computo:\n\n| Voce | Quantità | Prezzo | Totale |\n|---|---|---|---|\n| Massetto | 120 | 28,00 | 3.360,00 |\n| Piastrelle | 80 | 45,00 | 3.600,00 |\n| **Totale** | | | **6.960,00** |\n\nVuoi l'IVA?"
r = F.dal_testo("Fai un Excel con il computo", TAB)
celle = [c for riga in openpyxl.load_workbook(io.BytesIO(r[1])).active.iter_rows(values_only=True) for c in riga] if r else []
ver(3360 in celle and 6960 in celle and "Totale" in celle, "la tabella diventa un Excel, coi numeri veri", celle)
r = F.dal_testo("Fammi in PDF il listino", TAB.replace("Ecco il computo:", "Ecco il listino:"))
ver(r and "Massetto" in pdf(r[1]) and "|" not in pdf(r[1]), "una tabella sola va anche nel PDF", r and pdf(r[1]))

for chiesto, risposta, cosa in (("Fammi un contratto in Word", "Per chi è il contratto, e di quanto?", "una domanda non diventa un file"),
                                ("Fammi un Excel con le spese", GUIDA, "senza tabella niente Excel"),
                                ("Fammi una guida in PDF", "Non posso creare il PDF: riprova più tardi.", "un rifiuto non diventa un file"),
                                ("Scrivi una lettera", LETTERA, "chi non chiede un file non lo riceve"),
                                ("Fammi una guida in PDF", "这是" * 400, "un alfabeto che il PDF non ha: resta il testo")):
    ver(F.dal_testo(chiesto, risposta) is None, cosa)

print(conti)
sys.exit(1 if conti["fail"] else 0)
