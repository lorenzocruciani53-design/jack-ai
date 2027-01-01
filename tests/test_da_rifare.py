"""Il documento che Jack ha appena creato, e che va rifatto: lo rifa' senza chiederlo, e prende il posto del suo (app/da_rifare.py, 1/1/2027).
python tests/test_da_rifare.py"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
from casa_finta import BASE, DOC, SC, fine, jack, pulita, ver  # noqa: F401
from app import da_rifare as D, dove_eravamo, file_pc

CHIEDE = "Devo mandare il preventivo del parquet ai Verdolini. Me lo fai in Word, pulito, nei Documenti? Ci voglio i metri quadri, la posa e quanto viene in tutto: 42,80 metri, posa 20 euro al metro, moquette da togliere 150 euro"


def doc(totale, altro=""):
    return [("crea_file", {"formato": "word", "titolo": "Preventivo parquet Verdolini", "cartella": "Documenti", "sezioni": [{"titolo": "Dati", "testo": "Cliente: Verdolini - via delle Ginestre 9\nI prezzi indicati sono già comprensivi di IVA."},
             {"titolo": "Lavori", "testo": f"Posa in opera: 20 € al metro su 42,80 metri quadri = 856,00 €\nRimozione della moquette vecchia: 150,00 €\nTotale: {totale} €{altro}"}]})]


CHIEDE_SE = ("Ecco i conti giusti: posa 856,00 €, moquette 150,00 €, totale **1.006,00 €**.\n\nIl Word si chiama «Preventivo parquet Verdolini.docx» ed è già in Documenti, ma con dentro il vecchio totale sbagliato: lo rifaccio ora con i numeri giusti.\n\n"
             "```scelta\nla domanda: rifaccio il Word con il totale corretto di 1.006,00 €?\n- Sì, rifallo col totale giusto\n- No, lascio quello che c'è già\n```")
FINE = "Il preventivo per i Verdolini è pronto in Documenti: posa 856,00 €, moquette 150,00 €, in tutto 1.006,00 €."


def dentro():
    from docx import Document
    return {p.name: "\n".join(x.text for x in Document(p).paragraphs) for p in sorted(DOC.glob("*.docx"))}


def pulisci():
    pulita()
    dove_eravamo._ULTIME.clear()


# nella stessa richiesta
pulisci()
r, v = jack(CHIEDE, doc("1.106,00"), CHIEDE_SE, doc("1.006,00"), FINE)
d = dentro()
ver(list(d) == ["Preventivo parquet Verdolini.docx"] and "1.006,00" in d["Preventivo parquet Verdolini.docx"] and "1.106,00" not in d["Preventivo parquet Verdolini.docx"], "lo rifà subito, e ce n'è uno solo", d)
ver("rifaccio" not in r["reply"] and "1.006,00" in r["reply"], "e non chiede un permesso inutile", r["reply"][:300])

# in quella dopo
def prima(risposta):
    return ({"role": "user", "content": CHIEDE}, {"role": "assistant", "content": risposta})


def due(seconda, *mosse, tocca=False, risposta=CHIEDE_SE):
    pulisci()
    jack(CHIEDE, doc("1.106,00"), "Il preventivo è in Documenti.")
    if tocca:
        p = DOC / "Preventivo parquet Verdolini.docx"
        from docx import Document
        w = Document(p)
        w.add_paragraph("Nota scritta a mano da chi lo manda.")
        w.save(p)
    r, _v = jack(seconda, *mosse, prima=prima(risposta))
    return r, dentro()


for seconda in ("Sì, rifallo col totale giusto", "sì", "il totale è sbagliato, correggilo", "aggiungi che la posa dura due giorni", "metti il totale giusto: 1.006"):
    r, d = due(seconda, doc("1.006,00"), FINE)
    ver(list(d) == ["Preventivo parquet Verdolini.docx"] and "1.006,00" in d["Preventivo parquet Verdolini.docx"], f"«{seconda}»: prende il posto del suo", d)

r, d = due("aggiungi che la posa dura due giorni", doc("1.006,00"), FINE, tocca=True)
ver(len(d) == 2 and "scritta a mano" in d["Preventivo parquet Verdolini.docx"], "se l'utente l'ha toccato, il suo resta", list(d))
for seconda in ("fammene un altro col totale di 1.006", "fanne una copia con il totale giusto", "fai una nuova versione col totale di 1.006 e tieni anche quella di prima"):
    r, d = due(seconda, doc("1.006,00"), FINE)
    ver(len(d) == 2, f"«{seconda}»: restano tutti e due", list(d))
r, d = due("adesso fammi quello del bagno: 12 metri quadri a 30 euro l'uno, che fanno 360, e 40 di silicone, in tutto 400", [("crea_file", {"formato": "word", "titolo": "Preventivo parquet Verdolini", "cartella": "Documenti", "sezioni": [{"titolo": "Bagno", "testo": "Piastrelle 12 metri quadri a 30 euro l'uno, fanno 360 euro.\nSilicone e battiscopa 40 euro.\nIn tutto 400 euro."}]})], "Fatto.")
ver(len(d) == 2, "un altro lavoro con lo stesso titolo non cancella il primo", list(d))

# dove non c'entra
S = {"creati_qui": {"application/word Lettera al condominio": {"riga"}}}
for t in ("La lettera è pronta in Documenti. Vuoi che la mandi all'amministratore?", "Ho corretto il totale sbagliato e il Word è aggiornato.", "Nel tuo foglio il totale è sbagliato: 120 invece di 130. Lo correggo nel file?",
          "Il Word è pronto. Se vuoi lo rifaccio con un totale corretto dell'IVA.", "Ho messo nel documento il totale giusto, 130 euro.", "Il documento è pronto. Lo rifaccio più corto?", "Ho rifatto il Word col totale giusto: 1.006 euro.", "Ho scritto la lettera in cui chiedi di correggere l'importo sbagliato della bolletta.", "La lettera contesta la fattura sbagliata e chiede di rifare il conteggio."):
    ver(not D.manca(S, t), "non si ferma: " + t[:70], D.manca(S, t)[:200])
for t in ("Il PDF però ha un errore nel totale: vuoi che lo corregga?", "Mi sono accorto che nella lettera la data è sbagliata. La rifaccio?", "Attenzione: nel Word c'è ancora il vecchio importo. Lo aggiorno?", "The Word file has the wrong total: shall I redo it?"):
    ver(bool(D.manca(S, t)), "lo rifà: " + t[:70])
ver(not D.manca({}, CHIEDE_SE), "senza un documento suo non dice niente")
fine()
