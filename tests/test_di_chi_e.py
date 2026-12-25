"""Il telefono o la data di uno, detti accanto al nome di un altro: nella risposta e nel file (25/12/2026)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import di_chi_e as D, fine_lavoro as F, tappe as T  # noqa: E402

esiti = []


def ver(c, n, extra=""):
    esiti.append(bool(c))
    print("OK  " if c else "FAIL", n, "" if c else str(extra)[:700])


CARTE = {"Desktop/Curriculum/Ferri Sonia.docx": "Sonia Ferri\nRecapito: 333 5550147\n\nLavoro cercato: addetta al banco\nEsperienza: sei anni al banco di una pasticceria\nReferenze: Pasticceria del Lago, 333 5550192\n\nLibera dal 18 gennaio 2027",
         "Desktop/Curriculum/Caruso Ines.docx": "CV - INES CARUSO\ncell. 333 5550162\n\nMi propongo per: banco\n\nDa quando: 25 gennaio 2027",
         "Desktop/Curriculum/Molinari Teresa.pdf": "CURRICULUM VITAE\nMolinari Teresa, 38 anni\nCellulare: 333 5550121\nMi propongo per: vendita al banco\nAlimentari Conti (per informazioni 333 5550190)\nDisponibile dal 1 febbraio 2027",
         "Desktop/Curriculum/Pozzi Walter.pdf": "Pozzi Walter\ntel 333 5550134\nfornaio\nPosso cominciare il 7 gennaio 2027"}
CHIESTO = "Rinominali con cognome e nome. Poi un foglio Excel. Scrivi la lettera per il colloquio: martedì 12 gennaio alle 15, qui al forno, via dei Tigli 9."


def stato(**altro):
    return {"documenti_letti": dict(CARTE), "chiesto": CHIESTO, "user_message": CHIESTO, "sul_pc": True, **altro}


for detto, dentro in (("La lettera è rivolta a Sonia Ferri (la candidata che può cominciare prima, il 07/01/2027) e contiene data e luogo.", ("«07/01/2027»", "«Ferri Sonia.docx»", "«18 gennaio 2027»", "«Pozzi Walter.pdf»")),
                      ("- **Ferri Sonia**\n  - telefono: 333 5550162\n  - dal 18 gennaio 2027", ("«333 5550162»", "«333 5550147»", "«Caruso Ines.docx»")),
                      ("| Nome | Telefono |\n|---|---|\n| Ines Caruso | 333 5550147 |", ("«333 5550147»", "«333 5550162»")), ("Ines Caruso: 333.555.0121", ("«333.555.0121»", "«Molinari Teresa.pdf»"))):
    r = D.nella_risposta(stato(), detto, CHIESTO)
    ver(r and all(x in r for x in dentro), f"si vede: {detto[:60]!r}", r)
for detto in ("La lettera è per Sonia Ferri, libera dal 18 gennaio: il colloquio è martedì 12 gennaio alle 15.", "Sonia Ferri può cominciare il 18/01/2027, Walter Pozzi già il 7 gennaio.", "Il primo di tutti comincia il 7 gennaio.",
              "| Sonia Ferri | 333 5550147 | 18/01/2027 |\n| Ines Caruso | 333 5550162 | 25/01/2027 |", "Ferri comincia il 18 gennaio 2027, telefono 3335550147, referenze 333 5550192.", "Sonia Ferri, tel. +39 333 5550147", "Fatto: ho creato «Candidati.xlsx» con 4 righe.",
              "Ferri Sonia.docx, 2 pagine, 25/12/2026 14:06", ""):
    ver(D.nella_risposta(stato(), detto, CHIESTO) == "", f"questo va bene: {detto[:70]!r}", D.nella_risposta(stato(), detto, CHIESTO))
ver(D.nella_risposta(stato(), "Sonia Ferri viene il 7 gennaio", CHIESTO + " Sonia Ferri la vedo il 7 gennaio.") == "", "se la data l'ha detta l'utente, vale la sua")
ver(D.nella_risposta({"documenti_letti": {}}, "Sonia Ferri il 7 gennaio", "") == D.nella_risposta({}, "x", "") == "", "senza documenti letti non dice niente")
ver(D.nella_risposta({"documenti_letti": {"Desktop/tutti.xlsx": "Nome | Tel\nSonia Ferri | 333 5550147", "Desktop/altri.csv": "Ines Caruso,333 5550162"}}, "Sonia Ferri: 333 5550162", "") == "", "un foglio parla di tutti: non e' di nessuno")

buono = {"fogli": [{"nome": "x", "righe": [["Nome", "Telefono", "Da quando"], ["Sonia Ferri", "333 5550147", "18/01/2027"], ["Ines Caruso", "333 5550162", "25/01/2027"]]}]}
ver(D.nel_file(stato(), buono, CHIESTO) == "", "un foglio giusto si scrive")
storto = {"fogli": [{"nome": "x", "righe": [["Nome", "Telefono", "Da quando"], ["Sonia Ferri", "333 5550147", "18/01/2027"], ["Ines Caruso", "333 5550121", "25/01/2027"]]}]}
s = stato()
r = D.nel_file(s, storto, CHIESTO)
ver(r.startswith("NON SCRITTO") and "«333 5550121»" in r and "«333 5550162»" in r, "il telefono di uno sulla riga di un altro: non si scrive, e si dice qual e'", r)
ver(D.nel_file(s, storto, CHIESTO) == "", "una volta sola: se insiste, puo' aver ragione lei")
ver(D.nel_file(stato(), {"righe": [{"Nome": "Teresa Molinari", "Telefono": "333 5550121"}, {"Nome": "Walter Pozzi", "Telefono": "333 5550121"}]}, CHIESTO).startswith("NON SCRITTO"), "anche con le righe scritte colonna per colonna")
ver(D.nel_file(stato(), {"sezioni": [{"titolo": "Lettera", "testo": "Gentile Sonia Ferri,\nla aspettiamo martedì 12 gennaio 2027 alle 15."}]}, CHIESTO) == "", "la lettera col giorno del colloquio va bene")
ver("Hai scambiato i dati" in F.manca(stato(), "Fatto. La lettera è per Sonia Ferri, che può cominciare il 7 gennaio 2027."), "prima di rispondere glielo si dice", F.manca(stato(), "Fatto. La lettera è per Sonia Ferri, che può cominciare il 7 gennaio 2027."))

# ---- fratelli, e due con lo stesso nome (25/12/2026): prima lo scambio non si vedeva, perche' il cognome stava in due documenti
FERRI = {"Schede/sonia.docx": "SCHEDA PERSONALE\nSonia Ferri\nTelefono 333 5550147\nDisponibile dal 07/01/2027",
         "Schede/luca.docx": "SCHEDA PERSONALE\nLuca Ferri\nTelefono 333 5550162\nDisponibile dal 18/01/2027",
         "Schede/ugo.docx": "SCHEDA PERSONALE\nUgo Marini\nTelefono 333 5550199\nDisponibile dal 01/02/2027"}
SONIE = {"a.docx": "Sonia Ferri\nTelefono 333 5550147\nDisponibile dal 07/01/2027", "b.docx": "Sonia Caruso\nTelefono 333 5550162\nDisponibile dal 18/01/2027",
         "c.docx": "Ugo Marini\nTelefono 333 5550199\nDisponibile dal 01/02/2027"}
FATTURE = {"rossi.pdf": "FATTURA 118\nVerdolini Marmi Srl\nCliente: Rossi Edilizia Srl\nImponibile 1.000,00 euro\nIVA 220,00 euro\nTotale 1.220,00 euro\nScadenza 31/01/2027",
           "bianchi.pdf": "FATTURA 119\nVerdolini Marmi Srl\nCliente: Bianchi Marmisti Srl\nImponibile 500,00 euro\nIVA 110,00 euro\nTotale 610,00 euro\nScadenza 28/02/2027"}
dice = lambda carte, detto: D.nella_risposta({"documenti_letti": dict(carte)}, detto, "Dimmi chi comincia prima e quanto devono i clienti")  # noqa: E731
for carte, detto in ((FERRI, "Sonia Ferri: telefono 333 5550162."), (FERRI, "Sonia Ferri è disponibile dal 18/01/2027."), (FERRI, "| Luca Ferri | 333 5550147 | 18/01/2027 |"), (FERRI,
        "- **Luca Ferri**\n  - telefono: 333 5550199"), (FERRI, "Sonia: 333 5550162"),
                     (SONIE, "Sonia Ferri: telefono 333 5550162"), (SONIE, "Caruso comincia il 7 gennaio 2027"), (CARTE, "Teresa Molinari, 333 5550162"), (FATTURE,
                             "Rossi Edilizia deve pagare entro il 28/02/2027"), (FATTURE, "Bianchi Marmisti: totale 1.220,00 euro"),
                     (FATTURE, "| Rossi Edilizia | 1.000,00 | 220,00 | 1.220,00 | 28/02/2027 |")):
    ver(dice(carte, detto), f"lo scambio si vede: {detto[:70]!r}")
# un paragone, un conto, o un nome che non dice chi: la frase e' giusta, e «correggi» gliela farebbe rovinare
for carte, detto in ((FERRI, "Sonia Ferri è la prima, il 7 gennaio: undici giorni prima del 18 gennaio."), (FERRI, "Sonia Ferri può cominciare prima del 18 gennaio."), (FERRI,
        "Rispetto a chi comincia il 18 gennaio, Sonia Ferri è libera prima."),
                     (FERRI, "Sonia Ferri comincia il 7 gennaio, gli altri il 18 gennaio e il 1 febbraio."), (FERRI, "Sonia Ferri can start before 18 January 2027."), (FERRI, "Ferri: 333 5550162"),
                             (FERRI, "I due Ferri cominciano il 7 e il 18 gennaio."),
                     (FERRI, "Sonia Ferri 333 5550147, Luca Ferri 333 5550162"), (CARTE, "Nei quattro curriculum il primo telefono è 333 5550147."), (FATTURE,
                             "Rossi Edilizia: totale 1.220,00 euro, metà subito 610,00 euro."), (FATTURE, "Con un acconto del 50% Rossi Edilizia paga 610,00 euro."),
                     (FATTURE, "| Rossi Edilizia | 1.220,00 | 610,00 |"), (FATTURE, "- Rossi Edilizia: 1.220,00 euro\n  - acconto: 610,00 euro\n  - saldo: 610,00 euro"), (FATTURE,
                             "Rossi Edilizia costa di più: 1.220,00 euro contro 610,00 di chi segue."),
                     (FATTURE, "Rossi Edilizia: 28 giorni dopo la scadenza si arriva al 28/02/2027."), (FATTURE, "Verdolini Marmi aspetta 1.220,00 euro e 610,00 euro.")):
    ver(dice(carte, detto) == "", f"questa e' giusta: {detto[:70]!r}", dice(carte, detto))

# ---- alla fine di ogni tappa ricomincia da capo a raccontare: restano solo le cose nuove
FAI = ("Rinomina i sei curriculum della cartella Curriculum, sul desktop, con cognome e nome.", "Poi fammi un foglio Excel con nome, telefono, che lavoro vuole fare e da quando può cominciare.",
       "E fra quelli che si propongono per il banco prendi chi può cominciare prima di tutti e scrivi in Word la lettera per il colloquio: martedì 12 gennaio alle 15.", "Metti tutto in quella cartella.")
UNO = "Ecco i sei curriculum rinominati:\n\n- Ferri Sonia.docx\n- Caruso Ines.docx\n- Molinari Teresa.pdf\n\nOgnuno ora porta cognome e nome, tratti dai contenuti."
DUE = "Foglio Excel creato. È già salvato sul computer: «Candidati forno.xlsx» in Desktop/Curriculum, controllato."
E1 = "Operazione completata. Ho:\n\n1. **Rinominato i file** nella cartella Desktop/Curriculum usando cognome e nome tratti dai contenuti:\n   - Ferri Sonia.docx\n   - Caruso Ines.docx\n   - Molinari Teresa.pdf\n\n"
TRE = E1 + "2. **Creato il file Word** \"Lettera colloquio.docx\" nella cartella Desktop/Curriculum, con l'invito di martedì 12 gennaio 2027.\n\nLa lettera è rivolta a Sonia Ferri e contiene data, orario e motivazione."
QUATTRO = E1 + ("2. **Creato un foglio Excel** \"Candidati forno.xlsx\" in Desktop/Curriculum con: nome, telefono, lavoro richiesto e data inizio. Primo della lista: Caruso Ines, 25/01/2027.\n\n"
                "3. **Creato la lettera** \"Lettera colloquio.docx\", indirizzata a chi può cominciare prima (Caruso Ines, dal 25/01/2027).\n\nTutto è nella cartella Desktop/Curriculum sul PC1.")
s = {"tappe": {"tutte": [{"fai": f, "stato": T.APERTA, "riga": ""} for f in FAI], "ora": 0}, "chiesto": ""}
for r, fatti in ((UNO, []), (DUE, []), (TRE, [("crea_file", "Lettera colloquio", "«Lettera colloquio.docx» in Desktop/Curriculum")]), (QUATTRO, [])):
    s["fatti_pc"] = fatti
    T.chiudi(s, r)
righe = [x["riga"] for x in s["tappe"]["tutte"]]
ver(righe[0] == UNO and righe[1] == DUE, "le prime due restano come sono", righe[:2])
ver(righe[2].startswith("Creato il file Word \"Lettera colloquio.docx\"") and "Sonia Ferri" in righe[2] and "Rinominato" not in righe[2] and "Operazione completata" not in righe[2], "la terza racconta solo la lettera", righe[2])
ver(righe[3] == "Tutto è nella cartella Desktop/Curriculum sul PC1.", "l'ultima non ripete le altre, e non dice il nome sbagliato", righe[3])
q = {"tappe": {"tutte": [{"fai": FAI[1], "stato": T.FATTA, "riga": DUE}, {"fai": "Dimmi quanti sono in quel foglio.", "stato": T.APERTA, "riga": ""}], "ora": 1}, "chiesto": ""}
detto = "Nel foglio «Candidati forno.xlsx» ci sono sei persone.\n\nTre di loro cercano un posto al banco."
ver(T.di_questa(q, detto) == detto, "una domanda su quel foglio ha la sua risposta intera", T.di_questa(q, detto))
ver(T.di_questa({"tappe": {"tutte": [], "ora": 0}}, detto) == T.di_questa({}, detto) == detto, "senza tappe non tocca niente")

t0 = time.time()
for x in ("Sonia Ferri " * 5000, "1" * 60000, "1/1/" * 15000, "A" * 60000, "Aa Bb " * 10000, "3 3 " * 15000):
    D.di_un_altro({"documenti_letti": {**CARTE, "x.txt": x[:6000]}}, x, x)
s["tappe"]["ora"] = 3
for x in ("a " * 20000, "1. x\n" * 8000, "- b\n\n" * 8000, ".docx " * 5000, "a. " * 13000, "9" * 40000, "1/" * 20000):
    T.di_questa(s, x)
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")

print(f"\n{sum(esiti)}/{len(esiti)}", "TUTTO OK" if all(esiti) else "QUALCOSA NON VA")
sys.exit(0 if all(esiti) else 1)
