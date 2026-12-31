"""«Quanto costa spedire un pacco a Milano?», e sotto alla risposta giusta c'era scritto «Per la precisione: non ho scritto a Milano. Se vuoi ci provo: dimmelo.» (31/12/2026)

Jack guarda a chi doveva scrivere e se l'ha fatto davvero. Un pacco però non è un messaggio, e «a Milano» è un posto, non una persona. Lo stesso per «dove girano film a Matera?».
I messaggi veri («manda la foto a Marco») si controllano come prima. Tutto finto: niente rete, niente AI.

    python tests/test_un_pacco_a_milano.py
"""
import sys
import time

from richiesta_intera import esci, in_chat, oggi_e, ver   # prima di app: spegne il database

from app import quale_fatto as Q

oggi_e(2026, 12, 30, 12)

print("== che cosa e' un messaggio e che cosa no")
for frase in ("quanto costa spedire un pacco a Milano?", "come si manda una raccomandata a Londra?", "devo mandare un pacco a Bari, quanto costa?", "spedire vino a Berlino prezzi", "mando mia figlia a Londra a studiare, che serve?",
              "quanto costa mandare due valigie a Torino?", "spedire una bici a Roma quanto costa", "come faccio a inviare un vaglia a Napoli?", "che gente gira a Lecce la sera?", "dove girano film a Matera?", "che c'è in giro a Lecce stasera?", "manda un pacco a Ines", "manda Fulvio a Milano"):
    ver(not Q._chiesti(frase), f"nessuno a cui scrivere: «{frase}»", Q._chiesti(frase))
for frase, a_chi in (("manda un messaggio a Milano", {"Milano"}), ("manda la foto a Marco e a Ines", {"Marco", "Ines"}), ("spedisci la fattura a Verdolini", {"Verdolini"}), ("manda a Sofia il file", {"Sofia"}), ("invia il preventivo a Lecce Sport", {"Lecce Sport"}),
                     ("gira la mail a Fulvio", {"Fulvio"}), ("gira a Fulvio la mail", {"Fulvio"}), ("manda a Marco foto e video", {"Marco"}), ("scrivi a Ines che spedisco il pacco a Milano", {"Ines"}), ("manda un messaggio a Fulvio: il pacco va a Bari", {"Fulvio"}),
                     ("manda gli auguri a Paola", {"Paola"}), ("spedisci i documenti a Roma", {"Roma"}), ("chiedi a Nando se viene e di' a Tina che ho prenotato", {"Nando", "Tina"}), ("inoltra la richiesta a Bari", {"Bari"})):
    ver(set(Q._chiesti(frase)) == a_chi, f"a chi scrive: «{frase}»", Q._chiesti(frase))

print("== la chat intera: la risposta resta com'e'")
for frase, risposta in (("quanto costa spedire un pacco a Milano?", "Con le Poste un pacco fino a 3 kg per l'Italia costa da 9,90 € e arriva in due o tre giorni lavorativi."),
                        ("come si manda una raccomandata a Londra?", "Si va all'ufficio postale con la busta già chiusa: la raccomandata internazionale parte da 8,95 € e si segue online col codice."),
                        ("devo mandare un pacco a Bari, quanto costa?", "Un pacco fino a 3 kg per Bari costa da 9,90 € con le Poste; con un corriere si parte da 7 €."),
                        ("dove girano film a Matera?", "A Matera hanno girato soprattutto nei Sassi: piazza San Pietro Caveoso, via Muro e Porta Postierla."),
                        ("che c'è in giro a Lecce stasera?", "Stasera in piazza Sant'Oronzo c'è il concerto dei Verdolini, alle 21.")):
    r, _volte = in_chat((), frase, risposta, trovato=f"- {risposta} (https://verdolini.test/a)", poi=risposta)
    ver(r["reply"].strip() == risposta, f"«{frase}»", r["reply"][-300:])
r, _volte = in_chat((), "scrivi a Ines che arrivo tardi", "Ho scritto a Ines che arrivi tardi.", poi="Ho scritto a Ines che arrivi tardi.")
ver("Ho scritto a Ines" not in r["reply"], "un messaggio mai partito resta detto com'e'", r["reply"][-300:])

t0 = time.time()
for x in ("spedire " * 1500, "a Milano " * 1500, "manda un " * 1500, "gira a " * 2000, "mandare pacco a Milano e " * 600, "invio l' " * 1500, "spedisci dell'" * 1200):
    Q._chiesti(x)
ver(time.time() - t0 < 4, "svelto con testi enormi", f"{time.time() - t0:.2f} s")

esci()
