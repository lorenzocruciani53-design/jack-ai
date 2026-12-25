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
