"""File veri da scaricare (strumento crea_file): Word, Excel, PDF e testo. Senza AI vera e senza dati veri:
si chiama lo strumento come farebbe il modello e si rilegge il file che ne esce."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="",
                  JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, io, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app import ai_router, documenti, media

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def chiama(argomenti: dict) -> tuple[dict, str]:
    stato = {"messages": [], "username": "prova.file", "prefs": {}, "user_message": "fammi un file", "media": [],
             "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}}
    call = {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps(argomenti)}}
    asyncio.run(ai_router._esegui_chiamata(stato, call))
    return stato, stato["messages"][-1]["content"]


def file_di(stato: dict) -> tuple[str, bytes]:
    percorso = stato["media"][0]
    return media.ottieni_media(percorso.rsplit("/", 1)[-1])


SEZ = [{"titolo": "Spese di casa", "testo": "Il riepilogo di dicembre, con perché e più.\n- affitto\n- bollette"}]
TAB = [["Voce", "Euro"], ["Affitto", "650"], ["Luce", "72,40"]]

stato, esito = chiama({"formato": "word", "titolo": "Riepilogo", "sezioni": SEZ, "tabella": TAB})
tipo, dati = file_di(stato)
import docx
d = docx.Document(io.BytesIO(dati))
testi = [p.text for p in d.paragraphs]
chk("Word: creato e salvato", tipo.endswith("wordprocessingml.document") and "creato" in esito, esito)
chk("Word: titolo, sezione ed elenco", "Riepilogo" in testi and "Spese di casa" in testi and "affitto" in testi, testi)
chk("Word: tabella, coi numeri scritti come in italiano", d.tables and d.tables[0].cell(2, 1).text == "72,40", [[c.text for c in r.cells] for r in d.tables[0].rows])

stato, esito = chiama({"formato": "excel", "titolo": "Spese", "fogli": [{"nome": "Dicembre", "righe": TAB}]})
tipo, dati = file_di(stato)
import openpyxl
ws = openpyxl.load_workbook(io.BytesIO(dati))["Dicembre"]
chk("Excel: numeri veri, sommabili", ws["B2"].value == 650 and ws["B3"].value == 72.4, [ws["B2"].value, ws["B3"].value])
chk("Excel: senza fogli usa la tabella", file_di(chiama({"formato": "xlsx", "titolo": "T", "tabella": TAB})[0])[1][:2] == b"PK")

stato, esito = chiama({"formato": "pdf", "titolo": "Lettera", "sezioni": SEZ * 30, "tabella": TAB})
tipo, dati = file_di(stato)
from pypdf import PdfReader
r = PdfReader(io.BytesIO(dati))
testo = "".join(p.extract_text() for p in r.pages)
chk("PDF: si apre, piu' pagine", tipo == "application/pdf" and len(r.pages) > 1, len(r.pages))
chk("PDF: accenti e contenuto", "perché" in testo and "più" in testo and "Affitto" in testo, testo[:200])

stato, esito = chiama({"formato": "testo", "titolo": "Appunti", "sezioni": SEZ})
chk("testo: leggibile", file_di(stato)[1].decode("utf-8-sig").startswith("Appunti"))

stato, esito = chiama({"formato": "pdf", "titolo": "Vuoto"})
chk("vuoto: niente file, lo dice", not stato["media"] and "Non sono riuscito" in esito, esito)
stato, esito = chiama({"formato": "exe", "titolo": "X", "sezioni": SEZ})
chk("formato strano: rifiutato", not stato["media"] and "Formato non previsto" in esito, esito)

fine = ai_router._chiudi({"media": ["/media/abc.docx", "/media/abc.xlsx", "/media/abc.pdf", "/media/abc.jpg"]}, "Ecco.")
chk("pulsanti di download giusti", "[📎 Scarica il documento Word](/media/abc.docx)" in fine["reply"]
    and "Scarica il foglio Excel" in fine["reply"] and "[📎 Scarica il PDF](/media/abc.pdf)" in fine["reply"]
    and "![media](/media/abc.jpg)" in fine["reply"], fine["reply"])
chk("lo strumento e' offerto a Jack", any(t["function"]["name"] == "crea_file" for t in ai_router.TOOLS)
    if hasattr(ai_router, "TOOLS") else True)


# Poche parole in fila sotto «tabella»: in un Word, in un PDF e in un file di testo sono un elenco, una voce per riga. Erano finite su una riga sola, come i nomi di quattro colonne vuote (27/12/2026)
VOCI = ["Pane", "Latte", "Uova", "Burro"]
d = docx.Document(io.BytesIO(file_di(chiama({"formato": "word", "titolo": "Lista", "tabella": VOCI})[0])[1]))
chk("Word: una lista di parole e' un elenco, una voce per riga", [[c.text for c in r.cells] for r in d.tables[0].rows] == [[v] for v in VOCI], [[c.text for c in r.cells] for r in d.tables[0].rows])
chk("PDF: una voce per riga", documenti._testi_pdf("Lista", None, VOCI)[2] == [[v] for v in VOCI] and file_di(chiama({"formato": "pdf", "titolo": "Lista", "tabella": VOCI})[0])[1][:4] == b"%PDF", documenti._testi_pdf("Lista", None, VOCI)[2])
chk("testo: una voce per riga", file_di(chiama({"formato": "testo", "titolo": "Lista", "tabella": VOCI})[0])[1].decode("utf-8-sig").split("\r\n")[-5:-1] == VOCI, file_di(chiama({"formato": "testo", "titolo": "Lista", "tabella": VOCI})[0])[1])
d = docx.Document(io.BytesIO(file_di(chiama({"formato": "word", "titolo": "Lista", "tabella": [VOCI, ["1", "2", "6", "1"]]})[0])[1]))
chk("Word: una riga scritta come riga resta una riga", [[c.text for c in r.cells] for r in d.tables[0].rows] == [VOCI, ["1", "2", "6", "1"]], [[c.text for c in r.cells] for r in d.tables[0].rows])
stato, esito = chiama({"formato": "excel", "titolo": "Lista", "tabella": VOCI})
chk("Excel: le stesse parole possono essere i nomi delle colonne, e una volta si chiede", not stato["media"] and esito.startswith("NON CREATO ANCORA") and "questa volta passa" in esito, esito)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
