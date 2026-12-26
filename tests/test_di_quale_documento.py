"""«Quelli scaduti spostali… Con quelli ancora validi fammi un foglio… Poi scrivimi la lettera per la ditta che costa meno»: una condizione vale per il documento della sua frase (26/12/2026).
Con un'AI vera la lettera giusta è stata fermata: per l'app ci mancavano i preventivi scaduti, che l'utente voleva solo spostare."""
import time

import carte_finte as C
import casa_finta as c
from app import di_quale_documento as D, entro_quando as Q

ver, OGGI, G = c.ver, C.OGGI, C.G
PORTONCINO, ATTESTATI = C.lette(C.PREVENTIVI, "Portoncino"), C.lette(C.ATTESTATI, "Attestati")


def letti(chiesto, carte):
    s = {"documenti_letti": dict(carte)}
    return s, Q.segna(s, chiesto, list(carte.items()), OGGI)


# ---- il difetto: la lettera giusta non si ferma, e la nota non dice che i preventivi validi sono fuori
s, nota = letti(C.PORTONCINO, PORTONCINO)
ver("Gia' scaduti: «documento senza titolo.pdf» 15/10/2026, «offerta_ottobre.pdf» 30/11/2026." in nota, "la nota dice quali sono scaduti", nota)
ver("Ancora validi: " in nota and "«PREV_88.pdf» 28/02/2027" in nota.split("Ancora validi")[1] and "«allegato.pdf» 31/03/2027" in nota.split("Ancora validi")[1], "e quali valgono ancora", nota)
ver("fuori da quelli" not in nota and "Scadono" not in nota, "e non dice che quelli validi sono «fuori da quelli che ha detto l'utente»", nota)
for nome, lettera in (("con gli a capo scritti alla lettera", C.LETTERA_AMBRA), ("rifatta con un altro titolo", C.LETTERA_AMBRA_2)):
    ver(Q.nella_lettera(dict(s), C.PORTONCINO, lettera, OGGI) == "", f"la lettera che accetta il preventivo passa ({nome})", Q.nella_lettera(dict(s), C.PORTONCINO, lettera, OGGI))

# ---- quella sbagliata degli attestati si ferma ancora, e quella giusta passa
s, nota = letti(C.ATTESTATI_CHIESTO, ATTESTATI)
ver("Gia' scaduti: «corso.pdf» 06/11/2026." in nota and "entro il 31/03/2027: «scan0021.pdf» 12/02/2027, «doc-4471.pdf» 18/03/2027." in nota and "«attestato.pdf» 14/06/2027" in nota.split("Scadono dopo")[1], "attestati: chi scade e chi no", nota)
ver("fuori da quelli" not in nota, "nel foglio ci vanno tutti: la nota non dice che gli altri sono fuori", nota)
SBAGLIATA = C.lettera_acero("Denis Galli – Corso antincendio – Scadenza: 14 giugno 2027", "Marco Bruni – Corso primo soccorso – Scadenza: 12 febbraio 2027")
GIUSTA = C.lettera_acero("Denis Galli – corso lavori in quota – scadenza 06/11/2026", "Marco Bruni – corso primo soccorso – scadenza 12/02/2027", "Michela Bruni – corso primo soccorso – scadenza 18/03/2027")
no = Q.nella_lettera(dict(s), C.ATTESTATI_CHIESTO, SBAGLIATA, OGGI)
ver(no.startswith("NON CREATO ANCORA") and "«corso.pdf», 06/11/2026" in no and "«doc-4471.pdf», 18/03/2027" in no and "«attestato.pdf», 14/06/2027" in no, "la lettera degli attestati sbagliata si ferma ancora", no)
ver(Q.nella_lettera(dict(s), C.ATTESTATI_CHIESTO, GIUSTA, OGGI) == "", "e quella giusta passa")

# ---- la condizione della lettera, detta in tanti modi: la lettera sbagliata si ferma
for frase in (
        "Scrivi una lettera al centro per rifare quelli scaduti",
        "Guarda i corsi scaduti nella cartella Attestati. Poi scrivi al centro chiedendo di rifarli.",
        "Cerca gli attestati che scadono entro il 31 marzo 2027 e prepara una mail al centro con l'elenco",
        "Mi serve una lettera per il centro: elenca i corsi già scaduti e quelli in scadenza entro marzo 2027",
        "Scrivi al centro Verdolini. Chiedi di rifare i corsi scaduti e quelli che scadono entro fine marzo 2027.",
        "Fammi un foglio Excel con tutti gli attestati, e scrivimi una mail per il centro con i corsi già scaduti",
        "Look at the certificates and write a letter to the training centre asking to renew the ones that have expired or expire by March 31, 2027",
        "Sposta gli attestati nelle cartelle delle persone e scrivi al centro per rinnovare quelli che scadono entro il 31 marzo 2027",
        "Quali corsi sono scaduti? Prepara la lettera per farli rifare",
        "Dei corsi già scaduti fammi una lettera per il centro",
        "Per i corsi scaduti, preparami una raccomandata al centro",
        "Metti gli attestati in una cartella per persona; poi una lettera in PDF al centro coi corsi scaduti",
        "Preparami un foglio Excel con i corsi che scadono entro marzo 2027 e una lettera al centro per rifarli",
        "I patentini scaduti spostali in Vecchi. Poi scrivi al centro per far rifare quelli che scadono entro il 31 marzo 2027",
        "Which certificates have expired? Write an email to the centre asking to redo them"):
    s, _nota = letti(frase, ATTESTATI)
    no = Q.nella_lettera(s, frase, SBAGLIATA, OGGI)
    ver(no.startswith("NON CREATO ANCORA"), f"si ferma: «{frase[:110]}»", (no, D.pezzi(frase), Q.del_documento(frase, "lettera", OGGI)))
    s, _nota = letti(frase, ATTESTATI)
    ver(not Q.nella_lettera(s, frase, C.lettera_acero("Teresa Orsini, che da noi fa i turni di notte"), OGGI), "e una lettera senza scadenze passa")

# ---- «scaduti» parla di un'altra cosa: la lettera passa
for frase in (
        "Butta le offerte scadute e scrivi al tecnico che la porta la voglio entro marzo",
        "Sposta i preventivi scaduti in Archivio e scrivi a Pontelungo che accetto il suo",
        "Metti da parte le offerte scadute, e una mail alla ditta per ordinare la porta, valida fino al 30 giugno",
        "Cancella i preventivi scaduti. Poi scrivi una lettera alla ditta per accettare quello da 1.551 euro.",
        "Quelle scadute mettile in una cartella a parte; alla ditta che costa meno scrivi che accetto l'offerta.",
        "Quelle scadute mettile in una cartella a parte, alla ditta che costa meno scrivi che accetto l'offerta",
        "Archivia i preventivi scaduti, poi fammi la mail per il fornitore più economico dicendogli che va bene",
        "Dei preventivi ancora validi scegli il più basso e scrivi una lettera alla ditta per accettarlo",
        "Move the expired quotes to an Old folder and write a letter to the cheapest company accepting their offer",
        "Delete the expired ones and email the winner that we accept",
        "Fammi un foglio con quelli non scaduti e una lettera alla ditta che costa meno",
        "Togli dalla cartella i preventivi scaduti e scrivi a Pontelungo che voglio la porta di castagno",
        "Con le offerte scadute fammi un elenco in Excel, e scrivi a Pontelungo che accetto la sua",
        "Scrivi una lettera a ogni ditta col preventivo scaduto o non scaduto per dire com'è andata",
        "Scrivi la lettera alla ditta col preventivo che non è ancora scaduto e costa meno",
        "Dimmi quali preventivi sono scaduti. Fammi una lettera per Pontelungo, che accetto il suo"):
    for lettera in (C.LETTERA_AMBRA, C.LETTERA_AMBRA_2):
        s, _nota = letti(frase, PORTONCINO)
        no = Q.nella_lettera(s, frase, lettera, OGGI)
        ver(no == "", f"passa: «{frase[:110]}»", (no, D.pezzi(frase), Q.del_documento(frase, "lettera", OGGI)))

# «A ogni cliente con la rata scaduta»: ogni lettera è di uno solo, e ha solo la sua data
RATE = {f"Documenti/Rate/{n}.pdf": f"PALESTRA VERDOLINI\nCliente: {chi}\nRata: 45,00 euro\nScadenza: {q}" for n, chi, q in (("a", "Rosa Valli", "10/11/2026"), ("b", "Ugo Berti", "20/11/2026"), ("c", "Ada Conti", "05/12/2026"))}
frase = "Scrivi una lettera a ognuno dei clienti con le rate scadute, col suo nome e la data"
s, _nota = letti(frase, RATE)
no = Q.nella_lettera(s, frase, {"formato": "word", "titolo": "Rosa", "sezioni": [{"titolo": "", "testo": "Gentile Rosa Valli,\nla rata di 45,00 euro è scaduta il 10/11/2026.\nPalestra Verdolini"}]}, OGGI)
ver(no == "", "una lettera per ognuno: quella di Rosa ha solo la sua", no)
no = Q.nella_lettera(s, "Scrivi una lettera al consulente con le rate scadute", {"formato": "word", "titolo": "x", "sezioni": [{"titolo": "", "testo": "Gentile consulente,\nle rate scadute sono:\nRosa Valli, 10/11/2026\nUgo Berti, 20/11/2026"}]}, OGGI)
ver("«c.pdf», 05/12/2026" in no, "una lettera sola con tutte: manca quella di Ada", no)

# ---- di quale documento parla ogni pezzo
for frase, voluti in (
        (C.PORTONCINO, ["", "", "sposta", "foglio", "lettera", ""]),
        (C.ATTESTATI_CHIESTO, ["", "", "altro", "sposta", "foglio", "lettera", "lettera"]),
        ("Con quelli ancora validi, fammi un foglio Excel", ["foglio"]),
        ("Fammi un foglio Excel: per ognuno scrivi nome e scadenza", ["foglio"]),
        ("Fammi un foglio con le fatture e scrivi accanto a ognuna quando scade", ["foglio"]),
        ("Nel foglio metti tutti, nella lettera solo quelli scaduti", ["foglio", "lettera"]),
        ("Prepara una tabella dei corsi e una mail per il centro", ["foglio", "lettera"]),
        ("Make a spreadsheet of the quotes and write an email to the cheapest one", ["foglio", "lettera"])):
    ver([g for g, _t in D.pezzi(frase)] == voluti, f"pezzi: «{frase[:70]}»", D.pezzi(frase))
ver(D.pezzi("") == [] and D.pezzi(None) == [] and D.di("", "lettera") == ("", []), "senza parole, niente")

for storto in ("scaduti e una lettera, " * 300, "fammi " * 1200, "e poi " * 1200, "spostali, e scrivi: " * 350, "," * 6000, "a e b " * 1000, "non ancora scaduti " * 350, "x" * 6000, "una lettera " * 600, "entro la fine di " * 400):
    t = time.process_time()
    D.pezzi(storto), Q.del_documento(storto, "lettera", OGGI), Q.del_documento(storto, "foglio", OGGI)
    Q.nella_lettera({"scadenze_lette": {"a": OGGI, "b": G(1, 1, 2027)}, "documenti_letti": {"a": storto, "b": storto}}, storto, {"formato": "word", "sezioni": [{"testo": storto * 4}]}, OGGI)
    ver(time.process_time() - t < 1.5, f"testi storti: {storto[:20]!r}", time.process_time() - t)
c.fine()
