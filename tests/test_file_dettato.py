"""Il file con dentro proprio le parole scritte dall'utente (app/file_dettato.py, 1/1/2027). Senza AI. Nomi di fantasia."""
import io
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from openpyxl import load_workbook  # noqa: E402
from pypdf import PdfReader  # noqa: E402

from app import attachments, da_stampare as D  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


def fai(t):
    c = D.chiesto(t)
    if not c or c["tipo"] != "dettato":
        return "", b"", ""
    (nome, _tipo, dati), = D.fatto(c)[0]
    return nome, dati, D.fatto(c)[1]


nome, dati, detto = fai("Fammi un file Word con scritto: Cara Ada, ci vediamo domani alle 9. Porta l'ombrello!\nLeo")
letto = attachments.extract_docx_text(dati)
chk("Word: parole uguali", nome.endswith(".docx") and "Cara Ada, ci vediamo domani alle 9. Porta l'ombrello!" in letto and "Leo" in letto, letto)
nome, dati, detto = fai("metti in PDF questo testo: Il condominio è chiuso per lavori dal 3 al 5 maggio.")
letto = " ".join(PdfReader(io.BytesIO(dati)).pages[0].extract_text().split())
chk("PDF: parole uguali", "Il condominio è chiuso per lavori dal 3 al 5 maggio." in letto, letto)
nome, dati, detto = fai("crea un file di testo con scritto: riga uno\nriga due, perché sì")
chk("testo: con gli accenti e gli a capo di Windows", nome.endswith(".txt") and dati.decode("utf-8-sig") == "riga uno\r\nriga due, perché sì\r\n", dati)
nome, dati, detto = fai("crea un file di testo con la lista: pane, latte, uova")
chk("testo: la lista", dati.decode("utf-8-sig") == "- pane\r\n- latte\r\n- uova\r\n", dati)
foglio = load_workbook(io.BytesIO(fai("fammi un Excel con: Ada 20,50 euro, Leo 1.300 euro")[1])).active
righe = [[x.value for x in r] for r in foglio.iter_rows()]
chk("Excel: i numeri sono numeri", righe[:3] == [["Nome", "Importo (€)"], ["Ada", 20.5], ["Leo", 1300]], righe)
foglio = load_workbook(io.BytesIO(fai("crea un file Excel con le colonne nome, cognome e telefono")[1])).active
chk("Excel vuoto con le colonne", [x.value for x in foglio[1]][:3] == ["Nome", "Cognome", "Telefono"], [x.value for x in foglio[1]])
foglio = load_workbook(io.BytesIO(fai("metti in Excel questa lista: pane; latte; uova")[1] or fai("crea un file Excel con la lista: pane, latte, uova")[1])).active
chk("Excel: la lista", [r[0].value for r in foglio.iter_rows()][:4] == ["Voce", "pane", "latte", "uova"], [r[0].value for r in foglio.iter_rows()])
nome, dati, detto = fai("crea un file csv con: nome,età\nAda,20\nLeo,30")
chk("CSV da una tabella", nome.endswith(".csv") and dati.decode("utf-8-sig") == "nome;età\r\nAda;20\r\nLeo;30\r\n", dati)
lungo = "Prima frase del verbale. " * 200
chk("un testo lungo", lungo.strip() in " ".join(attachments.extract_docx_text(fai("metti in Word questo testo: " + lungo)[1]).split()), "")
for t in ("fammi un Word con scritto: una lettera di disdetta", "fammi un Word con: introduzione, tre capitoli e conclusione", "metti in PDF questo testo e correggilo: ieri o mangiato", "fammi un PDF elegante con scritto: Chiuso", "fammi un Word con una ricerca su Roma: storia e monumenti", "crea un file di testo sul desktop con scritto: ciao",
          "fammi un Excel con le spese: affitto 600 e i totali", "fammi un Excel con formule: Ada 20, Leo 30", "fammi un PDF con: ricetta della carbonara", "traduci e metti in Word questo testo: hello", "fammi un Excel con i giorni della settimana", "fammi un Excel con le colonne giusto per le spese di casa", "come si fa un file di testo: serve un programma?",
          "fammi un Excel con: 10 idee per cena, 5 per pranzo", "scrivi in Word: qual è la capitale della Francia?"):
    c = D.chiesto(t)
    chk(f"all'AI: {t[:70]}", not c or c["tipo"] != "dettato", c)
t0 = time.perf_counter()
for brutto in ("fammi un excel con: " + "a 1, " * 2300, "metti in pdf questo testo: " + " " * 11000 + "a", "crea un file di testo con la lista: " + ", " * 5000, "fammi un excel con " + "a, " * 120, "fammi un word con " + "con " * 2500):
    D.chiesto(brutto)
chk("testi enormi: veloce", time.perf_counter() - t0 < 1, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
