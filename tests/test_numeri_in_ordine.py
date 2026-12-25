"""«Mettendo davanti un numero, 1, 2, 3, in ordine di data»: la data delle prenotazioni sta scritta dentro, e l'AI le ha numerate a caso senza averle lette (app/numeri_in_ordine.py, 25/12/2026)."""
from casa_finta import CHIESTE, SC, fine, pulita, stato, usa, ver  # noqa: I001 - per prima: vuota le chiavi

import datetime
import os
import time

from app import documenti, numeri_in_ordine as N

VIAGGIO = "Nella cartella Viaggio sul desktop ci sono le prenotazioni. Rinominale mettendo davanti un numero, 1, 2, 3, in ordine di data, così le ho in fila"


def pdf(*righe):
    return documenti.crea("pdf", righe[0], [{"titolo": "", "testo": "\n".join(righe[1:])}])[1]


def word(*righe):
    return documenti.crea("word", righe[0], [{"titolo": "", "testo": "\n".join(righe[1:])}])[1]


PRENOTAZIONI = {
    "traghetto.pdf": pdf("Traghetto Livorno - Bastia", "Prenotato il 12/01/2027", "Partenza: 2 agosto 2027, ore 8:00", "Ritorno: 16 agosto 2027"),
    "casa.docx": word("Casa vacanze Verdolini", "Conferma del 3 marzo 2027", "Check-in: 5 agosto 2027", "Check-out: 9 agosto 2027", "Cancellazione gratuita fino al 1 luglio 2027"),
    "hotel.txt": "Hotel Bellavista\nSoggiorno dal 9 al 12 agosto 2027\nSaldo entro il 30/06/2027".encode(),
    "acquario.txt": "Biglietti acquario\nData: 03/08/2027\nPagato il 10/02/2027".encode()}
GIUSTI = {"1 traghetto.pdf", "2 acquario.txt", "3 casa.docx", "4 hotel.txt"}


def viaggio(che=None, dove="Viaggio"):
    pulita()
    d = SC / dove
    d.mkdir(parents=True)
    for i, (n, dati) in enumerate((che or PRENOTAZIONI).items()):
        (d / n).write_bytes(dati)
        os.utime(d / n, (time.time() - 9000 * (i + 1),) * 2)   # salvati in un ordine che non c'entra
    CHIESTE.clear()
    return d


def nomi(d):
    return {p.name for p in d.iterdir()}


# ---- numerate a caso, senza averle lette
for a in ({"file": list(PRENOTAZIONI), "nomi": ["1 traghetto.pdf", "2 casa.docx", "3 hotel.txt", "4 acquario.txt"]}, {"file": ["acquario.txt"], "nomi": ["1 acquario.txt"]}, {"file": ["*"], "nomi": ["{n}"]},
          {"file": [f"Desktop/Viaggio/{n}" for n in PRENOTAZIONI], "nomi": ["2 traghetto", "1 casa", "4 hotel", "3 acquario"]}):
    d = viaggio()
    r = usa(stato(VIAGGIO), azione="rinomina", **({} if "/" in a["file"][0] else {"cartella": "Desktop/Viaggio"}), **a)
    ver(nomi(d) == GIUSTI and "I numeri li ha messi l'app, nell'ordine delle date scritte dentro: «1 traghetto.pdf» 02/08/2027, «2 acquario.txt» 03/08/2027" in r, f"i numeri giusti: {a['nomi'][:2]}", (r, nomi(d)))
d = viaggio()
r = usa(stato(VIAGGIO), azione="rinomina", cartella="Desktop/Viaggio", file=list(PRENOTAZIONI), nomi=["1 traghetto.pdf", "3 casa.docx", "4 hotel.txt", "2 acquario.txt"])
ver(nomi(d) == GIUSTI and "li ha messi l'app" not in r, "giuste gia' da sola: passano com'erano", r)
d = viaggio()
r = usa(stato("Rinomina le prenotazioni in Desktop/Viaggio con il tipo e la città, con davanti 01, 02, 03 in ordine di data"), azione="rinomina", cartella="Desktop/Viaggio", file=list(PRENOTAZIONI), nomi=["02 - Traghetto Bastia", "01 - Casa Verdolini", "03 - Hotel Bellavista", "04 - Acquario Genova"])
ver(nomi(d) == {"01 - Traghetto Bastia.pdf", "02 - Acquario Genova.txt", "03 - Casa Verdolini.docx", "04 - Hotel Bellavista.txt"}, "i nomi sono i suoi, i numeri quelli giusti", (r, nomi(d)))
d = viaggio({**PRENOTAZIONI, "lista valigie.txt": "costumi, creme, caricabatterie".encode()})
r = usa(stato(VIAGGIO), azione="rinomina", cartella="Desktop/Viaggio", file=list(PRENOTAZIONI), nomi=["1 traghetto.pdf", "2 casa.docx", "3 hotel.txt", "4 acquario.txt"])
ver(nomi(d) == {*GIUSTI, "lista valigie.txt"} and "lasciati com'erano: «lista valigie.txt»" in r, "quello che non ha date, e non l'aveva nominato, resta com'e'", (r, nomi(d)))

for proposti in (["Prenotazione 1", "Prenotazione 2", "Prenotazione 3", "Prenotazione 4"], ["Prenotazione {n}"]):
    d = viaggio()
    r = usa(stato("Rinomina le prenotazioni in Desktop/Viaggio in Prenotazione 1, 2, 3 e così via, numerate in ordine di data"), azione="rinomina", cartella="Desktop/Viaggio", file=list(PRENOTAZIONI) if len(proposti) > 1 else ["*"], nomi=proposti)
    ver(nomi(d) == {"Prenotazione 1.pdf", "Prenotazione 2.txt", "Prenotazione 3.docx", "Prenotazione 4.txt"} and b"acquario" in (d / "Prenotazione 2.txt").read_bytes(), f"col numero in fondo, l'ordine e' quello delle date dentro: {proposti[:1]}", (r, nomi(d)))

# ---- di uno la data non si capisce
d = viaggio({**PRENOTAZIONI, "ristorante.jpg": b"\xff\xd8\xff"})
s = stato(VIAGGIO)
tutti = [*PRENOTAZIONI, "ristorante.jpg"]
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", file=tutti, nomi=["1 traghetto.pdf", "2 casa.docx", "3 hotel.txt", "4 acquario.txt", "5 ristorante.jpg"])
ver(r.startswith("NON RINOMINATO") and "«ristorante.jpg»: non si legge da qui" in r and "«traghetto.pdf» 02/08/2027, «acquario.txt» 03/08/2027, «casa.docx» 05/08/2027" in r and "Nei tuoi numeri e' sbagliato" in r and nomi(d) == set(tutti), "una foto: si dice, coi giorni degli altri", r)
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", file=tutti, nomi=["1 traghetto.pdf", "3 casa.docx", "2 hotel.txt", "4 acquario.txt", "5 ristorante.jpg"])
ver(r.startswith("NON RINOMINATO") and nomi(d) == set(tutti), "ci riprova sbagliando l'ordine di quelli chiari: no", r)
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", file=tutti, nomi=["1 traghetto.pdf", "4 casa.docx", "5 hotel.txt", "2 acquario.txt", "3 ristorante.jpg"])
ver(nomi(d) == {"1 traghetto.pdf", "2 acquario.txt", "3 ristorante.jpg", "4 casa.docx", "5 hotel.txt"}, "ha guardato la foto e ha deciso: passa", (r, nomi(d)))
d = viaggio({**PRENOTAZIONI, "IMG_2034.jpg": b"\xff\xd8\xff"})
s = stato(VIAGGIO)
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", file=list(PRENOTAZIONI), nomi=["1 traghetto.pdf", "3 casa.docx", "4 hotel.txt", "2 acquario.txt"])
ver(r.startswith("NON RINOMINATO") and "«IMG_2034.jpg»: non si legge da qui" in r, "la prenotazione fotografata, che l'AI si era dimenticata", r)
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", file=list(PRENOTAZIONI), nomi=["1 traghetto.pdf", "3 casa.docx", "4 hotel.txt", "2 acquario.txt"])
ver(nomi(d) == {*GIUSTI, "IMG_2034.jpg"}, "era la foto di una spiaggia: rifatta, passa", r)
d = viaggio({**PRENOTAZIONI, "IMG_2034.jpg": b"\xff\xd8\xff"})
s = stato(VIAGGIO)
s["fatti_pc"] = [("pc_apri", '{"cosa": "Desktop/Viaggio/IMG_2034.jpg"}', "PC1: Aperto."), ("pc_leggi_schermo", "{}", "PC1: Parcheggio, 6 agosto 2027")]
TUTTI5 = {"file": [*PRENOTAZIONI, "IMG_2034.jpg"]}
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", **TUTTI5, nomi=["1 traghetto.pdf", "3 casa.docx", "5 hotel.txt", "2 acquario.txt", "4 parcheggio.jpg"])
ver("4 parcheggio.jpg" in nomi(d) and "5 hotel.txt" in nomi(d), "la foto l'aveva gia' aperta e guardata: non lo si ferma", (r, nomi(d)))
s = stato(VIAGGIO)
s["fatti_pc"] = [("pc_apri", '{"cosa": "Desktop/Viaggio/IMG_2034.jpg"}', "PC1: Aperto.")]
d = viaggio({**PRENOTAZIONI, "IMG_2034.jpg": b"\xff\xd8\xff"})
r = usa(s, azione="rinomina", cartella="Desktop/Viaggio", **TUTTI5, nomi=["2 traghetto.pdf", "1 casa.docx", "5 hotel.txt", "3 acquario.txt", "4 parcheggio.jpg"])
ver(r.startswith("NON RINOMINATO") and "Nei tuoi numeri e' sbagliato" in r and "IMG_2034.jpg" in nomi(d), "ma se sono in disordine gli altri si'", r)
d = viaggio({f"{i} {n}": dati for i, (n, dati) in enumerate(PRENOTAZIONI.items(), 1)})
r = usa(stato(VIAGGIO), azione="rinomina", cartella="Desktop/Viaggio", file=["*"], nomi=["{n}"])
ver(nomi(d) == GIUSTI, "numerate male da prima: i numeri vecchi vanno via", (r, nomi(d)))
due = "Escursioni\n4 agosto 2027 o in alternativa 11 agosto 2027".encode()
d = viaggio({**PRENOTAZIONI, "gita.txt": due})
r = usa(stato(VIAGGIO), azione="rinomina", cartella="Desktop/Viaggio", file=[*PRENOTAZIONI, "gita.txt"], nomi=[f"{i} {n}" for i, n in enumerate([*PRENOTAZIONI, "gita.txt"], 1)])
ver(r.startswith("NON RINOMINATO") and "«gita.txt»: ce n'e' piu' d'una, 04/08/2027, 11/08/2027" in r, "due date e non si sa quale: decide l'AI", r)

# ---- importo, alfabeto, dal piu' recente, in inglese
SPESE = {"luce.txt": b"Bolletta luce\nTotale da pagare: 1.045,50 euro\nIva 22,00 euro", "gas.txt": b"Bolletta gas\nTotale 88,00 euro", "acqua.txt": b"Acquedotto\nImporto: 120,30 euro", "zucchero.txt": b"Totale 9,90 euro"}
for chiesto, giusti in (("Metti davanti ai nomi dei file in Desktop/Spese un numero, in ordine di importo", {"1 zucchero.txt", "2 gas.txt", "3 acqua.txt", "4 luce.txt"}),
                        ("Numera i file in Desktop/Spese dalla più cara alla più economica", {"4 zucchero.txt", "3 gas.txt", "2 acqua.txt", "1 luce.txt"}),
                        ("Numera i file in Desktop/Spese in ordine alfabetico, col numero davanti", {"1 acqua.txt", "2 gas.txt", "3 luce.txt", "4 zucchero.txt"})):
    d = viaggio(SPESE, "Spese")
    r = usa(stato(chiesto), azione="rinomina", cartella="Desktop/Spese", file=list(SPESE), nomi=[f"{i} {n}" for i, n in enumerate(SPESE, 1)])
    ver(nomi(d) == giusti, f"«{chiesto[-60:]}»", (r, nomi(d)))
EN = {"ferry.txt": b"Ferry ticket\nBooked on 3 January 2027\nDeparture: August 2, 2027", "flat.txt": b"Holiday flat\nCheck-in: 5 Aug 2027\nCheck-out: 9 Aug 2027", "museum.txt": b"Museum\nDate: 2027-08-03"}
for chiesto, giusti in (("Rename the bookings in Desktop/Trip putting a number in front, 1, 2, 3, in date order", {"1 ferry.txt", "2 museum.txt", "3 flat.txt"}), ("Number the files in Desktop/Trip by date, newest first", {"3 ferry.txt", "2 museum.txt", "1 flat.txt"})):
    d = viaggio(EN, "Trip")
    r = usa(stato(chiesto), azione="rinomina", cartella="Desktop/Trip", file=list(EN), nomi=[f"{i} {n}" for i, n in enumerate(EN, 1)])
    ver(nomi(d) == giusti, f"«{chiesto[-60:]}»", (r, nomi(d)))

# ---- quello che non c'entra
FOTO = {f"IMG_{i}.jpg": b"x" * i for i in range(1, 5)}
d = viaggio(FOTO, "Mare")
r = usa(stato("Rinomina le foto in Desktop/Mare con Mare e un numero, in ordine di data"), azione="rinomina", cartella="Desktop/Mare", file=list(FOTO), nomi=["Mare 1", "Mare 2", "Mare 3", "Mare 4"])
ver(nomi(d) == {f"Mare {i}.jpg" for i in range(1, 5)} and (d / "Mare 1.jpg").stat().st_size == 4 and not any(c.get("azione") == "leggi" for c in CHIESTE), "le foto le mette in fila il PC, con la loro data, come prima", (r, nomi(d)))
d = viaggio()
r = usa(stato("Rinomina casa.docx in casa mare.docx, è in Desktop/Viaggio"), azione="rinomina", cartella="Desktop/Viaggio", file=["casa.docx"], nomi=["casa mare.docx"])
ver("casa mare.docx" in nomi(d) and "traghetto.pdf" in nomi(d), "un nome solo, senza numeri: passa", r)
d = viaggio({"a.txt": b"uno", "b.txt": b"due", "c.txt": b"tre"}, "Appunti")
r = usa(stato("Numera i file in Desktop/Appunti in ordine di data, dal più vecchio, col numero davanti"), azione="rinomina", cartella="Desktop/Appunti", file=["a.txt", "b.txt", "c.txt"], nomi=["1 a.txt", "2 b.txt", "3 c.txt"])
ver("Rinominati" in r and len(nomi(d)) == 3, "dentro non c'e' nessuna data: si fa come prima", (r, nomi(d)))

# ---- quale data conta
OGGI = datetime.date(2026, 12, 25)
for testo, giusta in (("Volo AZ 123\nPrenotato il 10/12/2026\nPartenza 28 dicembre, ore 9:40\nRitorno 4 gennaio", (2026, 12, 28)), ("Capodanno in baita\ndal 30 dicembre al 2 gennaio", (2026, 12, 30)), ("Ski pass\nvalido 3 gennaio", (2027, 1, 3)),
                      ("Fattura n. 12\nData: 04/11/2026\nScadenza 04/12/2026", (2026, 11, 4)), ("Verbale della riunione del 7 marzo 2026\nLa prossima riunione sara' il 9 aprile 2026", None), ("Soggiorno 3-5 agosto 2027", (2027, 8, 3)),
                      ("Data: 12/01/2027\nOggetto: la vostra prenotazione\nCheck-in 5 agosto 2027, check-out 9 agosto 2027", (2027, 8, 5)), ("Concerto\n14 luglio 2027\nBiglietto acquistato il 2 marzo 2027", (2027, 7, 14)),
                      ("Emessa il 04/11/2026", (2026, 11, 4)), ("niente", None), ("Ricevuta\n12.50 euro, tavolo 7, ore 20.30", None)):
    quale = N.data_di(testo, OGGI)[0]
    ver(quale == (datetime.date(*giusta) if giusta else None), f"la data di «{testo[:40]!r}»", N.data_di(testo, OGGI))
d = viaggio()
s = stato(VIAGGIO)
CHIESTE.clear()
r = usa(s, azione="rinomina", cartella="Desktop", file=["Viaggio"], nomi=["Viaggio Sardegna"])
ver((SC / "Viaggio Sardegna").is_dir() and not any(c.get("azione") == "leggi" for c in CHIESTE), "rinomina un'altra cosa: non si leggono le prenotazioni per niente", (r, CHIESTE))
for detto, per in (("Le prenotazioni nella cartella Viaggio: numerale in ordine di data", "data"), ("Vorrei che i biglietti si chiamassero 1, 2, 3 secondo la data del viaggio", "data"), ("Dai un numero a ogni ricevuta, in ordine di importo", "importo"),
                   ("Rename the invoices with a number in front, cheapest first", "importo"), ("Numera i documenti in ordine alfabetico", "nome"), ("Numera le righe del foglio in ordine di data", None), ("Rinomina i file con la data davanti", None), ("Mettimi in fila le prenotazioni per data", None),
                   ("Numera i capitoli in ordine di data", None)):
    ver((N.vuole(detto) or {}).get("per") == per, f"{per or 'nessun numero da dare ai file'}: «{detto}»", N.vuole(detto))
for storto in (None, 5, "numero in ordine di data " * 250, "1 " * 5000, "3 agosto " * 2000):
    t = time.time()
    N.vuole(storto), N.data_di(storto), N.importo_di(storto), N.serve({"file": None}, storto), N.sistema({}, {"file": None, "nomi": None}, {"per": "data", "giu": False}, [], storto)
    ver(time.time() - t < 1.5, f"dati storti: {str(storto)[:24]!r}", time.time() - t)
fine()
