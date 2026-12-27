"""La stessa lettera rifatta con un altro titolo, o completata con lo strumento sbagliato, resta un file solo. E un foglio con una parentesi fuori posto si legge lo stesso (27/12/2026)."""
import casa_finta as H  # noqa: F401, I001 - per prima: vuota le chiavi
from casa_finta import fine, ver

from app import copie_inutili as C, tabelle_scritte as T

WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
CHI = "Scrivi una lettera in Word alla signora Marta Verdolini con le case che le vanno bene, almeno due camere e non più di 700 euro al mese."
INIZIO = "le scriviamo per proporle alcune soluzioni di affitto che rispettano i suoi requisiti: almeno due camere e spese totali non superiori a 700 euro al mese."
CASE = "1. Via dei Tigli 3 - 2 camere - 640 € al mese\n2. Via del Porto 9 - 3 camere - 685 € al mese"
LETTI = {"documenti_letti": {"case.xlsx": "Via dei Tigli 3 | 2 | 640\nVia del Porto 9 | 3 | 685"}}


def crea(stato, titolo, testo, chiesto=CHI):
    a = {"formato": "word", "titolo": titolo, "sezioni": [{"titolo": "Cara signora Marta Verdolini,", "testo": testo}]}
    q = C.quale(stato, WORD, a, True, chiesto)
    return a["titolo"], C.rifatto(stato, q, a, True, chiesto)


s = {**LETTI}
crea(s, "Candidatura affitto signora Marta Verdolini", INIZIO)
ver(crea(s, "lettera_MartaVerdolini.docx", f"{INIZIO}\n{CASE}") == ("Candidatura affitto signora Marta Verdolini", True), "completata con un altro titolo: e' quella", list(s["creati_qui"]))
ver(crea(s, "Casa - lettera per signora Marta Verdolini", f"In risposta alla sua ricerca, ecco le case scelte per lei.\n{CASE}")[1], "riscritta con altre parole, stessa persona e stesse cifre: e' quella", list(s["creati_qui"]))
DUE = "Scrivimi la disdetta della palestra alla signora Verdolini e poi la richiesta di rimborso, abbonamento 4417 da 320 euro."
s = {"documenti_letti": {"x": "4417 320"}}
crea(s, "Disdetta palestra", "con la presente do disdetta dell'abbonamento numero 4417, pagato 320 euro.", DUE)
ver(crea(s, "Richiesta rimborso palestra", "con la presente chiedo il rimborso dell'abbonamento numero 4417, pagato 320 euro.", DUE)[0] == "Richiesta rimborso palestra", "due cose che ha detto l'utente: due lettere")

s = {**LETTI}
crea(s, "Case per Marta", INIZIO)
TUTTO = f"Cara signora Marta Verdolini,\n\n{INIZIO}\n\n{CASE}\n\nCordiali saluti,\nTullia Leoni"
no = "Errore: Di' il nome del file da scrivere, es. «Desktop/spesa.txt»."
a = C.da_completare(s, "pc_file_cambia", {"azione": "scrivi", "testo": TUTTO}, no)
ver(a and a["titolo"] == "Case per Marta" and "Via del Porto 9" in a["sezioni"][0]["testo"], "il testo intero senza dire quale file: e' il Word di prima", a)
ver(C.da_completare(s, "pc_file_cambia", {"azione": "scrivi", "testo": TUTTO, "file": "Desktop/a.txt"}, no) is None, "ha detto un file: e' quello")
ver(C.da_completare(s, "pc_file_cambia", {"azione": "scrivi", "testo": TUTTO.replace("Marta Verdolini", "Anna Verdolini").replace("Marta", "Anna").replace("Verdolini,", "Tosi,")}, no) is None, "per un'altra persona: non e' quella")
ver(C.da_completare(s, "pc_file_cambia", {"azione": "scrivi", "testo": "Lista della spesa: " + "pane, latte, uova, farina, " * 12}, no) is None, "un'altra cosa: niente")
ver(C.da_completare({}, "pc_file_cambia", {"azione": "scrivi", "testo": TUTTO}, no) is None, "nessun Word creato: niente")

STORTO = '[{"nome": "Foglio1", "righe": [["Negozio", "Importo"]], ["Casa Rossa", "213,15"], ["Emporio Blu", "177,60"]]}]'
f = T.fogli(STORTO)
ver(f and f[0]["nome"] == "Foglio1" and f[0]["righe"] == [["Negozio", "Importo"], ["Casa Rossa", "213,15"], ["Emporio Blu", "177,60"]], "le righe chiuse dopo la prima: si leggono tutte", f)
ver(T.fogli('[{"nome": "A", "righe": [["x"], [1]]}, {"nome": "B", "righe": [["y"], [2]]}]') == [{"nome": "A", "righe": [["x"], [1]]}, {"nome": "B", "righe": [["y"], [2]]}], "quelli giusti restano come sono")
fine()
