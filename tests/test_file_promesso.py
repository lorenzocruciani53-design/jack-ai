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
                      ("Lettera in Word ai clienti con i documenti da portare", "word"), ("Verbale di assemblea in Word: 31 presenti", "word"), ("Riassumi questo PDF", ""), ("Come si fa un PDF?", ""), ("Scrivimi la formula di Excel per sommare", ""), ("Fammi un riassunto del PDF", ""), ("Scrivi una lettera al sindaco", ""),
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
ver(testo.strip().startswith("Spett.le"), "in cima c'e' il destinatario, non «Lettera»", testo[:80])
r = F.dal_testo("Lettera in Word ai clienti con i documenti", "Creo il file Word con la lettera.\n\nScrivi la lettera in Word?\n\n## Oggetto: documenti per la dichiarazione\n\nGentile Cliente,\n\n" + "porti la Certificazione Unica e le spese mediche. " * 10 + "\n\nCordiali saluti")
testo = "\n".join(p.text for p in docx.Document(io.BytesIO(r[1])).paragraphs) if r else ""
ver(testo.strip().startswith("Oggetto") and "Creo il file" not in testo and "Scrivi la lettera" not in testo, "quello che dice prima del titolo resta fuori", testo[:200])

CONTRATTO = "Ho scritto il contratto.\n\n- Importo: 18.500 €\n- Inizio: 1 marzo\n\nQui sotto trovi il testo completo.\n\nCONTRATTO D'APPALTO PER IL RIFACIMENTO DEL TETTO\n\nTra Rossi e Verdolini.\n\n" + "Le parti convengono quanto segue, per ogni lavoro. " * 12
r = F.dal_testo("Scrivimi in Word un contratto d'appalto", CONTRATTO)
testo = "\n".join(p.text for p in docx.Document(io.BytesIO(r[1])).paragraphs) if r else ""
ver(testo.strip().startswith("CONTRATTO D'APPALTO") and "Qui sotto" not in testo, "il contratto comincia dal contratto", testo[:200])

TAB = "Ecco il computo:\n\n| Voce | Quantità | Prezzo | Totale |\n|---|---|---|---|\n| Massetto | 120 | 28,00 | 3.360,00 |\n| Piastrelle | 80 | 45,00 | 3.600,00 |\n| **Totale** | | | **6.960,00** |\n\nVuoi l'IVA?"
r = F.dal_testo("Fai un Excel con il computo", TAB)
celle = [c for riga in openpyxl.load_workbook(io.BytesIO(r[1])).active.iter_rows(values_only=True) for c in riga] if r else []
ver(3360 in celle and 6960 in celle and "Totale" in celle, "la tabella diventa un Excel, coi numeri veri", celle)
r = F.dal_testo("Fammi in PDF il listino", TAB.replace("Ecco il computo:", "Ecco il listino:"))
ver(r and "Massetto" in pdf(r[1]) and "|" not in pdf(r[1]), "una tabella sola va anche nel PDF", r and pdf(r[1]))

r = F.foglio_vuoto("Fammi un Excel con i trattamenti: colonne data, campo, prodotto, dose, operatore, tempo di carenza")
righe = list(openpyxl.load_workbook(io.BytesIO(r[1])).active.iter_rows(values_only=True)) if r else []
ver(righe and righe[0] == ("Data", "Campo", "Prodotto", "Dose", "Operatore", "Tempo di carenza"), "un Excel da riempire ha le colonne chieste", righe[:1])
ver(F.foglio_vuoto("Fammi un Excel con le spese") is None and F.foglio_vuoto("Che colonne metto: data, campo?") is None, "senza colonne dette, niente foglio vuoto")
CORTA = "```testo\nOggetto: Proposta d'acquisto via Larga 3\n\nBuongiorno,\n\npropongo 185.000 euro per l'appartamento di via Larga 3, con caparra confirmatoria di 10.000 euro.\n\nResto in attesa di un gentile riscontro.\n\nCordiali saluti,\nPiero\n```"
ver((r := F.dal_testo("Scrivi in Word una proposta d'acquisto", CORTA)) and "185.000" in "".join(p.text for p in docx.Document(io.BytesIO(r[1])).paragraphs), "anche una lettera corta diventa un file")
CODICE = 'Ecco il tuo PDF, pronto da stampare.\n\n```crea_file\n{"formato": "pdf", "titolo": "Guida di benvenuto", "sezioni": [{"titolo": "Orari", "texto": "Arrivo dalle 14, partenza entro le 10."}]}\n```\n\nBuon lavoro!'
r = F.dal_testo("Guida di benvenuto per gli ospiti in PDF", CODICE)
ver(r and "Arrivo dalle 14" in pdf(r[1]) and "Guida di benvenuto" in pdf(r[1]) and "crea_file" not in r[3] and "Buon lavoro" in r[3], "la chiamata scritta come codice diventa il file, e il codice sparisce", r and (pdf(r[1]), r[3]))
r = F.dal_testo("Fammi in PDF un manuale di pulizia", "Non ho i turni: la scheda è vuota, quindi non metto le persone.\n\nEcco il testo completo del manuale, pronto per essere copiato:\n\nManuale di pulizia della cucina\n\nOgni giorno:\n\n" + "- Pulire i piani di lavoro con prodotti adatti e sciacquare bene\n" * 9)
ver(r and "Non ho i turni" not in pdf(r[1]) and "Ecco il testo" not in pdf(r[1]) and "Manuale di pulizia" in pdf(r[1]) and "Ogni giorno" in pdf(r[1]), "quello che Jack dice prima non finisce nel PDF", r and pdf(r[1])[:200])
from app import documenti  # noqa: E402
x = "\n".join(p.text for p in docx.Document(io.BytesIO(documenti.crea("word", "Contratto", '[{"titolo": "Oggetto", "testo": "Tra Rossi e Verdolini.\\n\\n1. Prezzo: 7.200 €"}]')[1])).paragraphs)
ver("Prezzo: 7.200 €" in x and "{" not in x and "\\n" not in x and "titolo" not in x, "le parti spedite come testo si aprono: niente codici nel contratto", x)
b = documenti.crea("excel", "Conti", fogli='[{"nome": "Foglio 1", "righe": [["Voce", "Euro"], ["Filtri", 12.5]]}]')[1]
ver(openpyxl.load_workbook(io.BytesIO(b)).active["B2"].value == 12.5, "anche i fogli di Excel")
ver("[nome]" in "\n".join(p.text for p in docx.Document(io.BytesIO(documenti.crea("word", "x", "[nome] e [cognome]")[1])).paragraphs), "le parentesi quadre da riempire restano")
ver(F.ne_parla_e_basta("Contratto di assistenza in PDF per Olmi", "Non posso creare il contratto in PDF perché manca il CAP del cliente."), "manca il CAP: il contratto si scrive lo stesso, col posto da riempire")
PARLA = "Non ti scrivo io la lettera, ma ti preparo il documento Word.\n\n## Cosa fare\n\n1. Conferma che vuoi che generi il file Word.\n2. Scarica il file.\n\n" + "La scadenza è vicina, manda tutto per tempo. " * 15
ver(F.ne_parla_e_basta("Lettera in Word ai clienti", PARLA) and not F.ne_parla_e_basta("Lettera in Word ai clienti", LETTERA) and not F.ne_parla_e_basta("Che lettera serve?", PARLA), "riconosce chi racconta il documento e non lo scrive")
FINTO = "Ho preparato il manuale di pulizia in PDF. Puoi scaricarlo qui sotto.\n\nSe mi dici i nomi lo aggiorno."
ver(F.ne_parla_e_basta("Fammi in PDF un manuale di pulizia", FINTO) and F.dal_testo("Fammi in PDF un manuale di pulizia", FINTO) is None, "«scaricalo qui sotto» senza file: si riscrive")
ver(F.ne_parla_e_basta("Offerta in PDF per gli uffici di Olmi", "L'offerta è di 420 euro al mese più IVA.") and not F.bugia("L'offerta è di 420 euro."), "due righe al posto del documento: si riscrive")
ver(not F.ne_parla_e_basta("Fammi un contratto in Word", "Per chi è il contratto, e di quanto?"), "se chiede un dato che manca si aspetta")
ver("|" in F.riscrivi("Fammi un Excel con le spese") and "|" not in F.riscrivi("Fammi una guida in PDF"), "per l'Excel chiede una tabella")
for chiesto, risposta, cosa in (("Lettera in Word ai clienti", PARLA, "e non ne fa un file"),
                                ("Fammi un contratto in Word", "Per chi è il contratto, e di quanto?", "una domanda non diventa un file"),
                                ("Fammi un Excel con le spese", GUIDA, "senza tabella niente Excel"),
                                ("Fammi una guida in PDF", "Non posso creare il PDF: riprova più tardi.", "un rifiuto non diventa un file"),
                                ("Scrivi una lettera", LETTERA, "chi non chiede un file non lo riceve"),
                                ("Fammi una guida in PDF", "这是" * 400, "un alfabeto che il PDF non ha: resta il testo")):
    ver(F.dal_testo(chiesto, risposta) is None, cosa)

print(conti)
sys.exit(1 if conti["fail"] else 0)
