"""Chi viene, nei moduli dei siti (26/12/2026): «siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni», e sul treno gli adulti cominciano dai 13 anni. L'AI ha scritto 3 adulti e 2 ragazzi, poi 4 e 1: cinque posti
per quattro persone. Qui: come la gente dice chi viene, come i siti scrivono le fasce d'eta', e il conto. Ogni dubbio = non si tocca niente.

    PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -X utf8 tests/test_chi_viene.py"""
import os
import sys
import time

for k in ("SUPABASE_URL", "SUPABASE_KEY"):
    os.environ.setdefault(k, "")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import chi_viene  # noqa: E402

giuste = sbagliate = 0


def ver(cosa, vero, extra=""):
    global giuste, sbagliate
    if vero:
        giuste += 1
    else:
        sbagliate += 1
        print("FAIL", cosa, extra)


def quanti(frase):
    """(adulti, [eta' dei minori: None = non detta], quelli di cui non si sa se sono adulti), o None."""
    p = chi_viene.persone(frase)
    return None if p is None else (sum(x.minore is False for x in p), [x.eta for x in p if x.minore], sum(x.minore is None for x in p))


# ------------------------------------------------------------------ come la gente dice chi viene
SI = [
    # la frase vera
    ("mi prenoti il treno storico di pasquetta? il sito è trenostorico-verdolini.test. quello della matina, saliamo a Borgo Nuovo. siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni. il nome è Dario Lupi, 333 5550142. "
     "le novità non mandarmele, per carità", (2, [9, 13], 0)),
    # la fila, con le eta' dette in tanti modi
    ("Prenota il museo per me, mio marito e le bambine di 5 e 11 anni", (2, [5, 11], 0)),
    ("treno per me e i miei tre figli di 10, 14 e 17 anni", (1, [10, 14, 17], 0)),
    ("per noi due e il piccolo di 2 anni, da venerdì a domenica", (2, [2], 0)),
    ("per noi due e il piccolo di 8 mesi", (2, [0], 0)),
    ("siamo io, il mio compagno e nostra figlia di un anno e mezzo", (2, [1], 0)),
    ("siamo io, mia moglie e i gemelli di 4 anni", (2, [4, 4], 0)),
    ("siamo in cinque: io, mio marito, mia suocera e due bimbi, uno di 6 e l'altro di 9 anni", (3, [6, 9], 0)),
    ("io e mia moglie partiamo coi due ragazzi (9 e 13)", (2, [9, 13], 0)),
    ("siamo io, mia moglie, Marco di 9 anni e Giulia di 13", (2, [9, 13], 0)),
    ("Siamo io, mio marito e due bambini: Tobia, 6 anni, e Zoe, 9 anni.", (2, [6, 9], 0)),
    ("vengono con me mia moglie e i due bambini di 6 e 9 anni", (2, [6, 9], 0)),
    ("viaggio con mia moglie e mio figlio di 12 anni", (2, [12], 0)),
    ("siamo io, mia moglie e i due ragazzi. I ragazzi hanno 9 e 13 anni.", (2, [9, 13], 0)),
    ("siamo io mia moglie e due bambini, il grande ha 11 anni e la piccola 7", (2, [11, 7], 0)),
    ("siamo una coppia con due bambini di 6 e 9 anni", (2, [6, 9], 0)),
    ("per me, mia sorella e suo figlio di 5 anni", (2, [5], 0)),
    ("siamo io e mio figlio di 20 anni", (2, [], 0)),
    ("per me e mia madre, che ha 78 anni", (2, [], 0)),
    ("Per me, i miei e mia sorella", (4, [], 0)),
    ("siamo io, i nonni e il bambino di 3 anni", (3, [3], 0)),
    ("prenota la cena per me, i miei suoceri e mio cognato", (4, [], 0)),
    # solo i numeri
    ("2 adulti e 2 bambini di 6 e 9 anni", (2, [6, 9], 0)),
    ("due adulti e un bimbo di 6 anni", (2, [6], 0)),
    ("4 persone: 2 adulti e 2 bambini", (2, [None, None], 0)),
    ("adulti 2, bambini 2 (6 e 9 anni)", (2, [6, 9], 0)),
    ("2 adulti + 1 bambino (5 anni)", (2, [5], 0)),
    ("tre adulti e un neonato", (3, [0], 0)),
    ("siamo due coppie", (4, [], 0)),
    ("siamo quattro amici", (4, [], 0)),
    ("siamo io e tre colleghi", (4, [], 0)),
    # il totale e basta
    ("siamo in quattro", (0, [], 4)),
    ("un tavolo per noi quattro", (0, [], 4)),
    ("Mi prenoti un tavolo per 6 sabato sera?", (0, [], 6)),
    ("un tavolo per 4 persone domenica 24 gennaio", (0, [], 4)),
    ("prenota la sala, saremo in dodici", (0, [], 12)),
    ("Partiamo in aereo in due e torniamo lunedì", (0, [], 2)),
    ("siamo una famiglia di quattro persone", (0, [], 4)),
    ("siamo in sei, un tavolo per il compleanno di mia madre", (0, [], 6)),
    ("vengo solo io", (1, [], 0)),
    ("un biglietto solo per me", (1, [], 0)),
    ("viaggio da sola", (1, [], 0)),
    ("siamo in quattro, di cui due bambini di 6 e 9 anni", (2, [6, 9], 0)),
    ("siamo in cinque compresi i bambini, che hanno 6 e 9 anni", (3, [6, 9], 0)),
    ("siamo in quattro: io, mia moglie e i bambini", (2, [None, None], 0)),
    ("siamo in quattro, i bambini hanno 6 e 9 anni", (2, [6, 9], 0)),
    # chi parla non viene
    ("per mia moglie e i due ragazzi di 9 e 13 anni, io non vengo", (1, [9, 13], 0)),
    ("Prendi il treno per mio marito e la bimba di 4 anni: io resto a casa.", (1, [4], 0)),
    # animali e nomi non contano due volte
    ("siamo io, mia moglie e il cane", (2, [], 0)),
    ("siamo io, mia moglie Marta e i due bambini, Luca e Anna, di 6 e 9 anni", (2, [6, 9], 0)),
    ("siamo io e mia moglie. mia moglie è celiaca", (2, [], 0)),
    ("io e Tobia", (1, [], 1)),
    ("siamo in due, io e la mia ragazza", (2, [], 0)),
    ("prenota per due persone, me e Francesca", (1, [], 1)),
    ("Mi serve una camera per me e mio marito per tre notti", (2, [], 0)),
    ("ci siamo noi due e i nostri bimbi di 3 e 5 anni", (2, [3, 5], 0)),
    ("sarebbe per due adulti e una bambina di 7 anni", (2, [7], 0)),
    ("viaggiamo in 3 (io, mio marito e nostro figlio di 15 anni)", (2, [15], 0)),
    ("siamo due adulti, un ragazzo di 15 anni e una bambina di 8", (2, [15, 8], 0)),
    ("2 adulti, 1 bambino di 10 anni e uno di 3 anni", (2, [10, 3], 0)),
    ("2 adulti e 3 bambini (2, 5 e 8 anni)", (2, [2, 5, 8], 0)),
    ("un adulto e due bimbe gemelle di 5 anni", (1, [5, 5], 0)),
    ("2 adulti 2 bambini di 6 e 9 anni", (2, [6, 9], 0)),
    ("siamo io, mia moglie Marta, nostro figlio Andrea di 9 anni e la nonna", (3, [9], 0)),
    ("siamo io, mio figlio di 9 anni Andrea e mia figlia di 13 Giulia", (1, [9, 13], 0)),
    ("Siamo Marta, Luca ed io", (1, [], 2)),
    ("siamo in quattro, tutti adulti", (4, [], 0)),
    ("siamo io, mia moglie e i due bambini, Luca e Anna", (2, [None, None], 0)),
    ("Prenotami due posti per la visita guidata di Villa Verdolini, a nome Rita Bassi", (0, [], 2)),
    ("siamo io e mia moglie, tutti e due sopra i 65", (0, [], 2)),
    ("io e mia moglie siamo vegetariani, un tavolo per 2", (2, [], 0)),
    ("un tavolo per otto stasera alle 21", (0, [], 8)),
    # in inglese
    ("book the steam train for me, my wife and our two kids, 9 and 13", (2, [9, 13], 0)),
    ("My husband and I would like to come with our 6-year-old", (2, [6], 0)),
    ("a table for four, please", (0, [], 4)),
    ("there are five of us", (0, [], 5)),
    ("for the four of us", (0, [], 4)),
    ("2 adults and 2 children (ages 6 and 9)", (2, [6, 9], 0)),
    ("two adults and a 7 year old", (2, [7], 0)),
    ("for my wife and our two boys, 9 and 13 years old. I'm not coming", (1, [9, 13], 0)),
    ("it's just me", (1, [], 0)),
    ("party of 6 on Saturday", (0, [], 6)),
    ("we are my parents, me and the twins, who are 4", (3, [4, 4], 0)),
    ("siamo in 4, ci servono due camere", (0, [], 4)), ("siamo una famiglia di 4 persone, prenota un tavolo", (0, [], 4)), ("2 camere, 4 adulti e 2 bambini", (4, [None, None], 0)), ("iscrivici alla gita, siamo in quattro", (0, [], 4)),
    ("prenotami un tavolo per 4 da Verdolini sabato sera alle 8", (0, [], 4)), ("un tavolo per due da Tobia", (0, [], 2)), ("prenota un tavolo sabato alle 20 per 5, a nome Lupi", (0, [], 5)), ("un tavolo alle 20:30 per quattro", (0, [], 4)), ("a table at 8 for 4", (0, [], 4)), ("siamo in 4 da Milano", (0, [], 4)), ("cambia la prenotazione: adesso siamo in 6 e non in 4", (0, [], 6)), ("porta la prenotazione a 6 persone", (0, [], 6)),
    ("prenota per 4 e aggiungi una nota: serve un seggiolone", (0, [], 4)), ("siamo io e mia moglie, aggiungi anche un seggiolone", (2, [], 0)), ("sposta a domenica la prenotazione per 4 persone", (0, [], 4)),
]
for frase, voluto in SI:
    ver(f"chi viene: «{frase[-90:]}»", quanti(frase) == voluto, f"{quanti(frase)} invece di {voluto}")

# quanti in tutto, qualunque altra cosa dica dopo
for frase, voluto in (
    ("prenota un tavolo per 4 al ristorante dell'Hotel Verdolini", 4), ("prenota una camera per 2 con colazione e parcheggio", 2), ("un tavolo per 6 per il compleanno di mia moglie", 6), ("prenota il traghetto per 4 persone e un'auto", 4), ("prendi i biglietti del treno per noi due", 2),
    ("prenota il museo per noi quattro, quello vicino alla stazione dei treni", 4), ("Prenota un tavolo per 4. Il ristorante è trattoria-verdolini.test", 4), ("compra 2 biglietti del treno per Latina per me e Marta", 2), ("prenota il campo da tennis per 2", 2), ("prenota la visita al castello e alla cantina per 4", 4),
    ("prenota un tour delle grotte per 4", 4), ("prenota la mostra al museo Verdolini per me e mia moglie", 2), ("prenota la cena di sabato, un tavolo per 4 fuori", 4), ("una camera doppia per 2 persone all'hotel Verdolini, ristorante escluso", 2), ("prenota il treno per Latina e il ritorno per 4 persone", 4),
    ("siamo in quattro: prenota il treno per sabato e un tavolo da Verdolini", 4), ("siamo io e mia moglie, prenota il traghetto e l'albergo", 2), ("buy 3 tickets for the museum for me, my wife and our son", 3), ("prenota un tavolo per 4 al Teatro, la trattoria vicino a casa", 4), ("prenota la gita in barca per 5", 5),
    ("prenota un tavolo per 4 da Verdolini e aggiungilo al calendario", 4), ("prenota un tavolo per 4 e manda la conferma a Marta su WhatsApp", 4), ("siamo in quattro, prenota una camera", 4), ("prendi il treno delle 9 per 2 persone e segna l'ora nel foglio", 2),
    ("un tavolo per 4 no aspetta siamo in 5", 5), ("siamo in 4, per le 20 anzi le 21", 4), ("siamo in quattro sabato anzi domenica", 4), ("sono in tre e la camera diciamo la quattro no la quattro l'ho promessa", 3), ("un tavolo per 4 sabato 9, anzi domenica 10", 4), ("siamo in 4 e prendi il tavolo 5", 4),
    ("siamo in 4, il tavolo numero 7", 4), ("un tavolo per 4, a nome Lupi, anzi Verdolini", 4), ("siamo in 4, telefono 333 5550142 anzi 333 5550143", 4), ("un tavolo per 4 e 2 seggioloni", 4), ("siamo in 4, due menù bambini", 4), ("siamo in 4 e prendiamo 2 pizze margherita e 2 marinara", 4),
    ("siamo in quattro, due vegetariani", 4), ("siamo in 4 e abbiamo 2 cani", 4), ("siamo in 4, due notti", 4), ("siamo in 4, arriviamo in 2 macchine", 4), ("un tavolo per 4, uno è celiaco", 4), ("siamo in quattro ma due arrivano dopo", 4),
    ("siamo in quattro, due mangiano senza glutine", 4), ("siamo in quattro e un cane", 4), ("in tutto siamo 7", 7), ("siamo sempre in 4", 4), ("siamo in quattro soci, prenota un tavolo per 6", 6), ("siamo in 4, il quarto arriva dopo", 4),
    ("siamo in quattro, Marta compresa", 4), ("siamo in quattro di cui due bambini", 4), ("4 persone, 2 adulti e 2 bambini di 4 e 6 anni", 4), ("prenota per 4 per due sere", 4), ("prenota per 4 persone per 2 notti", 4), ("un tavolo per 4 per un'ora", 4),
    ("siamo in 4 ma vorremmo stare fuori", 4), ("siamo in quattro, ma non troppo tardi", 4), ("siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni. il nome è Dario Lupi, 333 5550142. le novità non mandarmele, per carità", 4), ("siamo in quattro, mia moglie è celiaca", 4), ("siamo in quattro. A mia moglie piace stare vicino alla finestra", 4), ("un tavolo per 4, ma niente corrente d'aria", 4),
    ("siamo io e mia moglie, però vorremmo due letti separati", 2), ("siamo in quattro ma in fretta", 4), ("siamo io, mia moglie e il bambino di 6 anni. Il bambino vuole il finestrino", 3), ("siamo in due, è il compleanno di mia moglie", 2), ("siamo in quattro, paga mio marito", 4)):
    ver(f"in tutto {voluto}: «{frase[-90:]}»", len(chi_viene.persone(frase) or ()) == voluto, f"{quanti(frase)} invece di {voluto}")

# ------------------------------------------------------------------ e quando deve tacere
NO = [
    # due cose da prenotare: «un tavolo per 4» non dice quanti vanno al museo
    "Prenota un tavolo per 4 da Verdolini sabato alle 20 e compra 2 biglietti per la mostra di domenica", "Prenota un tavolo per 4 da Verdolini e poi prendi due biglietti del cinema per me e mia moglie", "Prenota il museo per me e mia moglie, e un tavolo per quattro da Verdolini", "prenota un tavolo per noi quattro sabato e una camera per due domenica", "prendi 2 biglietti per la mostra e prenota un tavolo per 4",
    "prenota la visita per 2 persone e il pranzo per 5", "prenota un tavolo per 4 e scrivi a Marta che siamo in 5", "prenota il treno per me e il traghetto per tutti e quattro", "prenota per me e mia moglie il treno e per i ragazzi il corso di sci", "prenota un tavolo per 4 persone. Poi manda un messaggio a Tobia: noi siamo in due",
    "prenota un tavolo per 4, poi scrivi nel foglio che alla riunione eravamo in 12", "prenota la palestra per me e il campo da tennis per 4", "un tavolo per 4 sabato e per 2 domenica", "un tavolo per 4 sabato e uno per 2 domenica", "compra 3 biglietti per il treno e 4 per il museo",
    "prenotami il museo (siamo io, mia moglie e i due ragazzi di 9 e 13 anni) e il ristorante (in due)", "prenota la visita al museo per noi quattro e per mia suocera un taxi", "prenota la visita per me e i ragazzi di 9 e 13 anni, e dal dentista solo per me", "Prenota una visita dall'oculista per mia madre", "Prenota un tavolo per 4. Quando hai finito prenota anche il taxi per 2 persone.",
    "prenota il volo e l'hotel per 2 persone", "un tavolo per 4 e il taxi per tornare", "prenota il cinema per me e Marta e un tavolo", "prenota la camera per due e il ristorante", "compra 3 biglietti del cinema e prenota un tavolo per 5",
    "siamo in 4: prendi 3 biglietti perché la piccola non paga", "prenota il treno per me, mia moglie e i ragazzi di 9 e 13 anni, e l'albergo solo per me e mia moglie", "book a table for 4 and a taxi for 2", "book the train for me and a hotel room for four", "prenota la visita per me e i ragazzi di 9 e 13 anni, e dal dentista solo per me",
    # parlando ci si corregge, qualcuno si aggiunge o ha gia' il biglietto, o si racconta di un'altra volta: il primo numero non vale piu'
    "siamo in 4 anzi 5", "siamo in 4, anzi no, 5", "siamo in quattro, anzi cinque con mia suocera", "un tavolo per 4, no scusa, per 5", "un tavolo per quattro no aspetta cinque", "siamo io e mia moglie, anzi viene anche mio figlio",
    "per 2, anzi 3 persone", "siamo in 4. scusa, 5", "siamo in 4 no 5", "prenota un tavolo per quattro persone anzi facciamo cinque", "prenota per 4 persone, o meglio 5", "siamo in quattro, volevo dire cinque",
    "siamo io mia moglie e i due ragazzi anzi no uno solo perché il grande non viene", "siamo io, mia moglie e i ragazzi di 9 e 13 anni, no scusa 8 e 13", "siamo in due anzi in tre c'è anche Marta", "for four, actually five", "a table for 4, sorry, 5", "a table for four, no wait, five",
    "siamo in quattro, cinque con mia suocera", "siamo in 4 più mia suocera", "siamo in quattro e poi si aggiunge Marta", "siamo in quattro, poi arrivano altri due", "siamo in quattro, gli altri due arrivano dopo", "siamo in quattro più i bambini",
    "siamo in quattro, i bambini non li ho contati", "per 4 persone e un bambino", "per 4 persone e un neonato", "siamo in 4 compresa mia suocera", "siamo in quattro con i bambini", "siamo in quattro, loro sono in tre",
    "noi siamo in quattro e loro in tre", "siamo in quattro e i miei in due", "siamo io e mia moglie, in tutto 4 coi bambini", "siamo in 4 oggi e in 6 domani", "ieri eravamo in 4, oggi siamo in 6", "siamo quattro gatti",
    "siamo in due a lavorare, prenota per 5", "siamo in tre in ufficio, prenota un tavolo per me", "siamo in quattro, ma il tavolo per 3", "siamo in quattro e viene anche Marta", "siamo in quattro e Marta forse", "siamo in quattro se viene Marta",
    "siamo in quattro se non piove", "un tavolo per 4, se non c'è per 3", "un tavolo per quattro o in alternativa due da due", "un tavolo per me e Marta, poi forse ci raggiunge Tobia", "un tavolo per due e mezzo", "siamo in 4 e mezzo",
    "saremo in quattro o giù di lì", "siamo in quattro abbondanti", "prenota per lo stesso numero dell'altra volta", "siamo gli stessi dell'altra volta, 4", "come l'altra volta che eravamo in 4", "l'ultima volta eravamo in 4, prenota uguale",
    "di solito siamo in 4 ma stavolta manca Marta", "di solito siamo in 4", "normalmente siamo in 4, stavolta 3", "l'anno scorso siamo andati in 4", "ci siamo stati in 4 l'anno scorso, prenota di nuovo", "siamo io, mia moglie e i due ragazzi di 9 e 13 anni, però il piccolo quel giorno ha la partita",
    "siamo io, mia moglie e i due ragazzi di 9 e 13 anni, ma il grande ci raggiunge là", "siamo io, mia moglie e i due ragazzi, uno però resta a casa", "siamo in quattro, mia suocera però ha già il biglietto", "siamo io, mia moglie e i due ragazzi di 9 e 13 anni, il grande ha già l'abbonamento", "siamo io, mia moglie e i due ragazzi, anzi tre", "siamo io, mia moglie, i due ragazzi e mia suocera. No, mia suocera no",
    "siamo io, mia moglie e i due ragazzi di 9 e 13 anni, poi vediamo se viene mia suocera", "siamo io, mia moglie e i due ragazzi, uno resta coi nonni", "siamo in quattro ma Marta ha già prenotato", "siamo in quattro ma uno ha il biglietto gratis", "we are four but my wife already has a ticket", "siamo io, mia moglie e i due ragazzi, il piccolo invece sta con la nonna",
    "siamo in 4, il mio però lo compro io",
    # due tavoli da quattro sono otto posti; e quanti sono in casa non e' chi va al corso
    "prenota due tavoli da 4 per sabato", "due tavoli per 4 persone", "vorrei due camere per 4 persone", "tre tavoli da sei", "due camere doppie per 2 persone ciascuna", "two rooms for 4 people", "un tavolo da 8 e uno da 6", "un tavolo per 4 e un altro per 6",
    # si cambia una prenotazione: quanti fanno in tutto non l'ha detto
    "aggiungi due persone alla prenotazione di sabato", "aggiungi mia moglie alla prenotazione", "togli due coperti dal tavolo di stasera", "togli una persona dalla prenotazione", "riduci la prenotazione di 2 persone", "aumenta di due persone il tavolo di sabato", "add two people to my booking",
    "remove one person from the booking", "add one more guest to the reservation", "non siamo più in 4 ma in 5", "we're not 4 but 5", "ho prenotato per 4, aggiungi un bambino", "abbiamo già un tavolo per 4, ne serve un altro per 2", "saremo in 5 invece di 4", "invita due persone alla riunione", "con un adulto in meno", "siamo in quattro, con un bambino in più",
    "siamo in quattro in famiglia, iscrivi mio figlio al corso di nuoto", "iscrivi i bambini al corso, siamo una famiglia di 4 persone", "siamo in 4 in casa, prenota il tampone", "nucleo familiare di 4 persone",
    # non si sa quanti sono, o se viene anche lui
    "per mia moglie e i ragazzi", "prenota per mia moglie e i due ragazzi di 9 e 13 anni", "siamo io, mia moglie e i bambini", "io e la mia famiglia", "siamo noi e i ragazzi", "vado con i miei figli al mare",
    "siamo io, mia moglie e i ragazzi, che vanno alle medie",
    # i conti non tornano
    "siamo in quattro: io, mia moglie e i tre bambini di 4, 6 e 9 anni", "per me e i miei tre figli di 10 e 14 anni", "siamo in 4, 2 adulti e 3 bambini", "un tavolo per 4, anzi siamo in 5",
    # forse, o, circa, in piu', in meno
    "siamo in 3 o 4", "siamo in quattro, forse cinque", "per 2 o 3 persone", "saremo circa in dieci", "siamo in quattro e prendi un posto in più", "siamo in quattro, ma mia figlia non viene",
    "siamo io, mia moglie e i due bambini di 6 e 9 anni, e forse mia suocera", "siamo io e mia moglie, magari viene anche mio fratello", "almeno 4 persone", "siamo in quattro senza contare i bambini",
    "siamo in due con un bambino", "siamo in quattro con due bambini piccoli", "un tavolo per 4, più i bambini", "siamo io, mia moglie e mio figlio che ne compie 13 ad aprile e l'altro di 9", "siamo io e mia moglie, e viene anche mia madre",
    "siamo in quattro. Aggiungi anche mio cugino", "siamo in quattro ma io non vengo",
    "siamo 2+2", "siamo in due più due", "siamo in 2 + un bimbo di 3 anni", "una matrimoniale per me e mia moglie e una singola per mia suocera", "due camere: una per noi e una per i nonni",
    "siamo io, mia moglie e nostro figlio, Andrea", "siamo Tobia, mia moglie ed io", "siamo io, mia moglie, Tobia e Zaira", "un tavolo per 100, io e mia moglie siamo vegetariani", "io e mia moglie siamo vegetariani, prenota per 6",
    "io e mia moglie siamo vegetariani, gli altri no", "siamo io, mia moglie e i due bambini, Luca, Anna e Marta", "2 adulti, un bambino di 10 anni e 1 di 3", "Prenota per mio fratello, sua moglie e due bambini di 4 e 7 anni",
    "Il signor Verdolini viene con la moglie e due figli di 10 e 12 anni", "io e mia moglie ci sposiamo, prenota la sala",
    # numeri che non sono persone
    "Apri la calcolatrice e fai 347 per 28, poi dimmi quanto fa.", "una stampa 40 per 60", "due per tre", "vorrei due posti auto", "un pulmino da 9 posti",
    "da 8 anni ci andiamo a pasquetta", "tra due giorni partiamo", "per due notti", "prenota per 3 giorni", "dividi il foglio in due", "la palestra è aperta dalle 8 alle 20 per 5 giorni", "fai 20 per 5", "siamo a 3 km dal mare", "una camera per il 4 marzo", "alle 8 in punto", "un'auto a 7 posti",
    "prendi 4 biglietti", "due camere e un parcheggio", "in due parole", "costa 4 euro a persona", "siamo aperti 5 giorni su 7",
    # persone di cui si parla, che non vengono da nessuna parte
    "vado da mia figlia", "compra un regalo per mia madre", "i bambini vogliono un cane e ne parlo insieme a mio marito", "mio figlio fa il pirata da 8 anni", "la ragazza che mi tiene i bambini si chiama Sofia", "cerca un regalo per me e mia moglie da dare ai miei",
    "scrivi una mail ai miei due colleghi", "mia nipote aspetta una bambina", "mio figlio ha 10 anni e vuole un pallone", "la zia di Marco ha due figli di 4 e 7 anni", "mia moglie ed io abbiamo litigato",
    "a gift for my wife", "my son is 9 and loves trains", "divide it in two", "for 3 days", "it takes two hours", "maybe four of us", "for 2 or 3 people", "me and my family",
    "", None, 12, "ciao",
]
for frase in NO:
    ver(f"tace: «{str(frase)[-90:]}»", chi_viene.persone(frase) is None, str(quanti(frase)))

# ------------------------------------------------------------------ un'ora non e' un numero di persone, e una fila detta senza virgole non si conta al ribasso (27/12/2026: «per 20.30 per 4» diventava 20 persone, «siamo Luca Sara e io» due)
for frase, voluto in (
    ("prenotami un tavolo per sabato 9 gennaio, per 20.30 per 4, a nome Dario Lupi, 333 5550142", (0, [], 4)), ("prenota un tavolo per 20:30 per quattro", (0, [], 4)), ("tavolo per 12.30 x 5", (0, [], 5)), ("prenota per sabato 9 per 4", (0, [], 4)),
    ("un tavolo per le 20.30 per 4", (0, [], 4)), ("un tavolo sabato 20:30 per 4", (0, [], 4)), ("a table for 8.30 for 4", (0, [], 4)), ("prenota per 13.00 per 6 da Verdolini", (0, [], 6)),
    # com'era: il numero detto prima dell'ora
    ("prenota per 4 per 20.30", (0, [], 4)), ("prenota per 4 alle 20.30", (0, [], 4)), ("un tavolo per 2 per le 21.15", (0, [], 2)),
    # la fila senza virgole: i parenti si contano tutti, e dopo «due adulti» un bambino e' uno in piu'
    ("siamo io mia moglie mio figlio e mia suocera", (3, [], 1)), ("siamo io mio marito mia figlia mio figlio", (2, [], 2)), ("siamo io mia moglie nostro figlio e la nonna", (3, [], 1)), ("due adulti un bambino", (2, [None], 0)),
    ("due adulti una bambina di 3 anni", (2, [3], 0)), ("siamo due adulti un ragazzo di 15 anni e una bambina di 8", (2, [15, 8], 0)), ("tre adulti un neonato", (3, [0], 0)), ("un adulto un bambino", (1, [None], 0)),
    # com'era: «il figlio mio», nome e cognome dopo la «e» o fra le virgole, e dopo la fila una cosa che non e' una persona
    ("siamo io e il figlio mio", (1, [], 1)), ("siamo io, l'amico mio e sua moglie", (3, [], 0)), ("2 adulti 1 bambino", (2, [None], 0)), ("2 adulti 2 notti", (2, [], 0)), ("due adulti una camera doppia", (2, [], 0)),
    ("siamo io e mia moglie una camera matrimoniale", (2, [], 0)), ("siamo io e Marta Verdolini", (1, [], 1)), ("io e Maria Grazia", (1, [], 1)), ("vengo con Marta Verdolini", (1, [], 1)), ("siamo io, Marta Verdolini e Luca Lupi", (1, [], 2)),
    ("siamo Marta Verdolini, Luca Lupi e io", (1, [], 2)), ("siamo Luca, Sara, Piero e io", (1, [], 3)), ("siamo io mia moglie Marta e Luca", (2, [], 1)), ("siamo io e mio figlio Luca", (1, [], 1)), ("siamo io e Marta Verdolini e Luca Lupi", (1, [], 2)),
):
    ver(f"chi viene: «{frase[-90:]}»", quanti(frase) == voluto, f"{quanti(frase)} invece di {voluto}")
for frase in (
    # un'ora, un prezzo, un'offerta: in quanti sono non l'ha detto nessuno
    "prenotami un tavolo per 20.30 a nome Verdolini", "prenota un tavolo da Verdolini per 20:30", "prenota da Verdolini per 21.00, a nome Lupi", "prenota per 20,30 un tavolo", "prenota il campo per 18.30", "prenota il taxi per 5.45", "book for 7.30",
    "prenota il campo per 1,5 ore", "fai 12.50 per 3", "fai 2 per 12.50 per 3", "quanto fa 12,50 per 3", "calcola 3 per 20.30 per 4", "prenota per 12.50 per 3", "prenota per 20,30 per 4", "prenota il 12 per 2", "c'è l'offerta del sabato 3 per 2",
    # due letture: tre persone dette a voce, o nome e cognome?
    "siamo Luca Sara e io", "siamo Luca Sara Piero e io", "saremo Marta Tobia Zoe e io", "veniamo Marta Tobia e io", "siamo Marta Verdolini e io", "vengono con me Luca Sara e Piero", "prenota per Luca Sara e me", "mio figlio Luca Sara e io",
    "siamo io e Luca Sara", "siamo io e Luca Sara e Piero", "siamo io e mio fratello Piero Sara e Luca",
    # dopo la fila ce n'e' un altro, e non si sa se e' uno in piu'
    "siamo io mia moglie un amico e mio fratello", "siamo io mia moglie i bambini e i nonni", "siamo due adulti un uomo e una donna", "vengo con mia figlia una bambina di 6 anni", "2 adulti 1 ridotto", "2 adulti, 1 senior", "2 adulti + 1 ridotto", "due adulti uno studente",
):
    ver(f"tace: «{frase[-90:]}»", chi_viene.persone(frase) is None, str(quanti(frase)))

# ------------------------------------------------------------------ come i siti scrivono le fasce d'eta'
S = chi_viene.PER_SEMPRE
BIGLIETTI = "Bambini fino a 3 anni: gratis, in braccio, non si prenotano. Ragazzi da 4 a 12 anni: 8 euro. Dai 13 anni in su: adulti, 16 euro."
FASCE = [
    ([BIGLIETTI], [(0, 3, "bambini", False), (4, 12, "ragazzi", True), (13, S, "adulti", True)]),
    (["· Bambini fino a 3 anni: gratis, in braccio, non si prenotano.", "· Ragazzi da 4 a 12 anni: 8 euro.", "· Dai 13 anni in su: adulti, 16 euro."], [(0, 3, "bambini", False), (4, 12, "ragazzi", True), (13, S, "adulti", True)]),
    (["Chi ha 13 anni o più viaggia come adulto: va contato fra gli adulti."], [(13, S, "adulti", True)]),
    (["I bambini fino a 3 anni viaggiano in braccio: non vanno contati."], [(0, 3, "bambini", False)]),
    (["0-3 gratis", "Ridotto 4-11: 6 €", "Intero dai 12 anni"], [(0, 3, "minori", True), (4, 11, "ridotti", True), (12, S, "adulti", True)]),
    (["Bambini fino a 12 anni"], [(0, 12, "bambini", True)]), (["Under 12: 5 €"], [(0, 11, "minori", True)]), (["Ragazzi under 18"], [(0, 17, "ragazzi", True)]),
    (["Over 65: 7 euro"], [(65, S, "anziani", True)]), (["Bambini (4-12 anni)"], [(4, 12, "bambini", True)]), (["Adulti (13+)"], [(13, S, "adulti", True)]), (["Bambini 4/12 anni"], [(4, 12, "bambini", True)]),
    (["Children (2-11)"], [(2, 11, "bambini", True)]), (["Under 3s go free"], [(0, 2, "minori", True)]), (["Adults 18 and over"], [(18, S, "adulti", True)]), (["Children aged 4 to 12: £5"], [(4, 12, "bambini", True)]),
    (["Infants (0-1)"], [(0, 1, "neonati", True)]), (["Children under 5 do not need a ticket"], [(0, 4, "bambini", False)]), (["Child 12 years and under"], [(0, 12, "bambini", True)]), (["From 13 years: adult fare"], [(13, S, "adulti", True)]),
    (["Ragazzi fino a 14 anni non compiuti"], [(0, 13, "ragazzi", True)]), (["Neonati 0-24 mesi: gratis"], [(0, 1, "neonati", True)]), (["Bambini sotto i 4 anni gratis"], [(0, 3, "bambini", True)]),
    (["Adulti 16 €, ragazzi 4-12 anni 8 €, under 4 gratis"], [(4, 12, "ragazzi", True), (0, 3, "minori", True)]), (["Ridotto: dai 6 ai 14 anni e over 65"], [(6, 14, "ridotti", True), (65, S, "ridotti", True)]),
    (["Ragazzi | da 4 a 12 anni | 8 euro"], [(4, 12, "ragazzi", True)]), (["Fino a 3 anni gratis se accompagnati da un adulto pagante"], [(0, 3, "minori", True)]), (["Bambini fino a 3 anni gratis. Non vanno prenotati."], [(0, 3, "bambini", False)]),
    (["Studenti fino a 26 anni: 9 €"], [(0, 26, "studenti", True)]), (["Tra i 4 e i 12 anni si paga il ridotto"], [(4, 12, "ridotti", True)]), (["Minori di 14 anni: 5 euro"], [(0, 13, "minori", True)]),
    # numeri che non sono eta'
    (["Gruppi da 10 a 20 persone: sconto"], []), (["Aperto dalle 9 alle 12"], []), (["Da 4 a 12 euro"], []), (["dal 4 al 12 marzo"], []), (["Bambini sotto i 120 cm: gratis"], []), (["Il treno compie 100 anni"], []), (["Corse alle 9:10 e alle 14:40"], []),
    (["Attivi da 12 anni sul territorio"], []), (["I minori di 14 anni devono essere accompagnati da un adulto"], []), (["Vietato ai minori di 18 anni"], []), (["Consigliato dai 6 anni"], []), (["Tavoli da 2 a 8 posti"], []), (["Famiglie (2 adulti e 2 ragazzi fino a 14 anni): 30 euro"], []),
    (["Prezzo adulti 16", "Telefono 0773 555 0199"], []), ([], []), ([None, 12], []),
]
for righe, volute in FASCE:
    viste = [tuple(f[:4]) for f in chi_viene.fasce(righe)]
    ver(f"fasce: {str(righe)[:90]}", viste == volute, f"{viste} invece di {volute}")


# ------------------------------------------------------------------ il conto: che cosa va in ogni campo
def campi(**valori):
    """I campi del modulo com'e' l'elenco della pagina: {numero: (tipo, nome, che cosa c'e' dentro)}."""
    return {n: (("menu a tendina" if nome.startswith("menu ") else "campo di testo"), nome.removeprefix("menu "), dentro) for n, (nome, dentro) in enumerate(valori["d"].items(), 1)}


for scritto, n in (("4", 4), ("4 persone", 4), ("3 adulti", 3), (" 2 ", 2), ("1 persona", 1), ("6+", None), ("+6", None), ("6 o più", None), ("Più di 8", None), ("oltre 6 persone", None), ("4 (max)", None), ("6 or more", None), ("5-6", None), ("2 persone, 1 camera", None), ("Scegli", None), ("", None)):
    ver(f"«{scritto}» nel campo: {n}", chi_viene._numero(scritto) == n, str(chi_viene._numero(scritto)))
for nome, tipo in (("Ospiti", "totale"), ("Ospiti (adulti)", "adulti"), ("Guests (adults only)", "adulti"), ("Persone (adulti e bambini)", "totale"), ("Numero persone (inclusi i bambini)", "totale"), ("Persone (max 8)", "totale"), ("Persone (bambini esclusi)", ""), ("Persone (senza bambini)", ""), ("Seggioloni", ""), ("Posti auto", ""), ("Persone con allergie", "")):
    ver(f"il campo «{nome}»: {tipo or 'non si tocca'}", chi_viene._campo(nome, "").tipo == tipo, chi_viene._campo(nome, "").tipo)
MARMO, TRENO = SI[0][0], {"Adulti": "", "Ragazzi": "", "Età dei ragazzi, separate da una virgola": "", "Nome e cognome": "Dario Lupi", "Telefono": "333 5550142"}
E = "Età dei ragazzi, separate da una virgola"


def conto(frase, righe, d, voci=None):
    p = chi_viene.persone(frase)
    return chi_viene.conto(p, chi_viene.fasce(righe), campi(d=d), voci)


ver("la prova minima del lavoro marmo", conto(MARMO, [BIGLIETTI], TRENO) == {"Adulti": "3", "Ragazzi": "1", E: "9"}, str(conto(MARMO, [BIGLIETTI], TRENO)))
ver("anche se l'AI ha gia' scritto 3, 2 e 9,13", conto(MARMO, [BIGLIETTI], {**TRENO, "Adulti": "3", "Ragazzi": "2", E: "9,13"}) == {"Adulti": "3", "Ragazzi": "1", E: "9"})
ver("o 4 e 1", conto(MARMO, [BIGLIETTI], {**TRENO, "Adulti": "4", "Ragazzi": "1", E: "9"}) == {"Adulti": "3", "Ragazzi": "1", E: "9"})
ver("basta la regola che sta nel rifiuto", conto(MARMO, ["Chi ha 13 anni o più viaggia come adulto: va contato fra gli adulti."], {**TRENO, "Adulti": "4", "Ragazzi": "2", E: "9,13"}) == {"Adulti": "3", "Ragazzi": "1", E: "9"})
ver("senza la regola: se la somma torna non si tocca", conto(MARMO, [], {**TRENO, "Adulti": "3", "Ragazzi": "1", E: "9"}) == {})
ver("senza la regola: se la somma non torna, i minori sono minori", conto(MARMO, [], {**TRENO, "Adulti": "3", "Ragazzi": "2", E: "9,13"}) == {"Adulti": "2", "Ragazzi": "2", E: "9, 13"}, str(conto(MARMO, [], {**TRENO, "Adulti": "3", "Ragazzi": "2", E: "9,13"})))
ver("il piccolo in braccio non si conta", conto("siamo io, mia moglie e i bambini di 2 e 6 anni", [BIGLIETTI], TRENO) == {"Adulti": "2", "Ragazzi": "1", E: "6"}, str(conto("siamo io, mia moglie e i bambini di 2 e 6 anni", [BIGLIETTI], TRENO)))
ver("museo: ridotto 4-11, l'undicenne si'", conto("Prenota il museo per me, mio marito e le bambine di 5 e 11 anni", ["Intero dai 12 anni: 12 €", "Ridotto 4-11 anni: 6 €"], {"Interi": "", "Ridotti": ""}) == {"Interi": "2", "Ridotti": "2"})
ver("la fascia sta nel nome del campo", conto("per me e i miei tre figli di 10, 14 e 17 anni", [], {"Adulti (18+)": "", "Ragazzi (12-17)": "", "Bambini (4-11)": ""}) == {"Adulti (18+)": "1", "Ragazzi (12-17)": "2", "Bambini (4-11)": "1"},
    str(conto("per me e i miei tre figli di 10, 14 e 17 anni", [], {"Adulti (18+)": "", "Ragazzi (12-17)": "", "Bambini (4-11)": ""})))
ver("in inglese", conto("for me, my wife and our two kids, 9 and 13", ["Children (4-12): £5", "Adults 13 and over: £9"], {"Adults": "3", "Children": "2", "Children's ages": "9,13"}) == {"Adults": "3", "Children": "1", "Children's ages": "9"},
    str(conto("for me, my wife and our two kids, 9 and 13", ["Children (4-12): £5", "Adults 13 and over: £9"], {"Adults": "3", "Children": "2", "Children's ages": "9,13"})))
ver("un campo per ogni eta'", conto("siamo io, mia moglie e i due bambini di 6 e 9 anni", ["Bambini fino a 12 anni"], {"Adulti": "2", "Bambini": "", "Età bambino 1": "", "Età bambino 2": ""}) == {"Adulti": "2", "Bambini": "2", "Età bambino 1": "6", "Età bambino 2": "9"},
    str(conto("siamo io, mia moglie e i due bambini di 6 e 9 anni", ["Bambini fino a 12 anni"], {"Adulti": "2", "Bambini": "", "Età bambino 1": "", "Età bambino 2": ""})))
ver("i neonati hanno il loro campo", conto("2 adulti, un bimbo di 6 anni e un neonato", [], {"Adulti": "", "Bambini (2-11)": "", "Neonati (0-1)": ""}) == {"Adulti": "2", "Bambini (2-11)": "1", "Neonati (0-1)": "1"},
    str(conto("2 adulti, un bimbo di 6 anni e un neonato", [], {"Adulti": "", "Bambini (2-11)": "", "Neonati (0-1)": ""})))
ver("chi non viene non si conta", conto("per mia moglie e i due ragazzi di 9 e 13 anni, io non vengo", [BIGLIETTI], TRENO) == {"Adulti": "2", "Ragazzi": "1", E: "9"})
ver("nessun ragazzo: quello di troppo torna a zero", conto("siamo io e mio figlio di 15 anni", [BIGLIETTI], {**TRENO, "Adulti": "1", "Ragazzi": "1", E: "15"}) == {"Adulti": "2", "Ragazzi": "0", E: ""}, str(conto("siamo io e mio figlio di 15 anni", [BIGLIETTI], {**TRENO, "Adulti": "1", "Ragazzi": "1", E: "15"})))
# il totale e basta: tavoli, camere, visite
ver("un tavolo per noi quattro", conto("un tavolo per noi quattro", [], {"Persone": "2", "Nome": ""}) == {"Persone": "4"})
ver("coperti, contando la famiglia", conto("un tavolo per me, i miei e mia sorella", [], {"Coperti": "3"}) == {"Coperti": "4"})
ver("il menu «4 persone»", conto("siamo in quattro", [], {"menu Per quante persone": "2 persone"}, {"per quante persone": ["1 persona", "2 persone", "3 persone", "4 persone", "Più di 8"]}) == {"Per quante persone": "4 persone"},
    str(conto("siamo in quattro", [], {"menu Per quante persone": "2 persone"}, {"per quante persone": ["1 persona", "2 persone", "3 persone", "4 persone", "Più di 8"]})))
ver("ospiti di una camera, coi ragazzi", conto("una camera per me, mio marito e i ragazzi di 9 e 13 anni", [], {"Ospiti": "2", "Notti": "3"}) == {"Ospiti": "4"})
ver("il totale accanto ad adulti e ragazzi", conto(MARMO, [BIGLIETTI], {"Adulti": "", "Ragazzi": "", "Totale persone": ""}) == {"Adulti": "3", "Ragazzi": "1", "Totale persone": "4"}, str(conto(MARMO, [BIGLIETTI], {"Adulti": "", "Ragazzi": "", "Totale persone": ""})))
# e quando non si tocca niente
VUOTI = [
    ("due bambini senza eta', e due campi per i minori", "2 adulti e 2 bambini", [], {"Adulti": "", "Bambini (4-11)": "", "Ragazzi (12-17)": ""}),
    ("solo il totale detto, e il sito vuole adulti e ragazzi", "siamo in quattro", [], {"Adulti": "2", "Ragazzi": "2"}),
    ("il figlio senza l'eta'", "siamo io e mio figlio", [BIGLIETTI], {"Adulti": "1", "Ragazzi": "1"}),
    ("i nonni, e c'e' il campo degli anziani", "siamo io, mia moglie e i nonni", [], {"Adulti": "4", "Over 65": "0"}),
    ("uno e' gia' contato fra gli studenti", "siamo io, mia moglie e il ragazzo di 9 anni", [BIGLIETTI], {"Adulti": "1", "Ragazzi": "1", "Studenti": "1"}),
    ("due regole che non vanno d'accordo", MARMO, ["Ragazzi da 4 a 12 anni: 8 euro", "Ragazzi fino a 14 anni: 5 euro"], {"Adulti": "", "Ragazzi": ""}),
    ("over 12: il dodicenne non si sa", "siamo io e mio figlio di 12 anni", ["Adulti over 12", "Ragazzi under 12"], {"Adulti": "1", "Ragazzi": "1"}),
    ("il piccolo di 2 anni e solo il totale: il seggiolone si conta?", "un tavolo per noi due e il piccolo di 2 anni", [], {"Persone": "2"}),
    ("persone e bambini insieme: i bambini sono dentro o fuori?", "2 adulti e 2 bambini di 6 e 9 anni", [], {"Persone": "4", "Bambini": "2"}),
    ("nessun campo di persone", MARMO, [BIGLIETTI], {"Nome e cognome": "", "Telefono": "", "Note per i bambini": "", "Camere": "1", "Nome dei ragazzi": ""}),
    ("giovani 13-25 a parte, e nel modulo non ci sono", MARMO, ["Bambini fino a 12 anni: 5 €", "Giovani 13-25 anni: 8 €", "Adulti dai 26 anni: 12 €"], {"Adulti": "", "Bambini": ""}),
    ("andata e ritorno con gli stessi nomi", MARMO, [BIGLIETTI], None),
]
for nome, frase, righe, d in VUOTI:
    c = campi(d=d) if d else {1: ("campo di testo", "Adulti", "2"), 2: ("campo di testo", "Ragazzi", "2"), 3: ("campo di testo", "Adulti", "2"), 4: ("campo di testo", "Ragazzi", "2")}
    esito = chi_viene.conto(chi_viene.persone(frase), chi_viene.fasce(righe), c)
    ver(f"non si tocca: {nome}", esito == {}, str(esito))
ver("chi non si sa non si conta", chi_viene.conto(None, [], campi(d=TRENO)) == {} == chi_viene.conto([], [], campi(d=TRENO)) == chi_viene.conto(chi_viene.persone(MARMO), [], {}))

# ------------------------------------------------------------------ nella pagina si parla anche d'altro: il miniclub, il menu', il noleggio hanno le loro eta', e un tredicenne finiva fra gli adulti
COSA = (chi_viene.radici("prenota una camera all'Hotel Verdolini per me, mio marito e i ragazzi di 9 e 13 anni"), chi_viene.radici("Hotel Verdolini, camere con vista e piscina hotelverdolini.test"))
DI_9_E_13, DI_15 = chi_viene.persone("una camera per me, mio marito e i ragazzi di 9 e 13 anni"), chi_viene.persone("siamo io, mio marito e mia figlia di 15 anni")


def cambia(riga, gente, a, b):
    esito = chi_viene.conto(gente, chi_viene.fasce([riga], COSA), campi(d={"Adulti": a, "Bambini": b}))
    return (esito["Adulti"], esito["Bambini"]) if esito and (esito["Adulti"], esito["Bambini"]) != (a, b) else None


ALTRO = (
    "Miniclub per bambini da 4 a 12 anni", "Laboratorio creativo per bambini da 6 a 10 anni", "Area giochi per bambini fino a 10 anni", "Menù bambini (fino a 10 anni): 12 euro", "Laboratorio per bambini da 6 a 10 anni: 8 euro", "Corso di nuoto per bambini 4-12 anni: 60 euro al mese",
    "Noleggio biciclette: bambini fino a 12 anni 5 euro, adulti 10 euro", "Animazione per ragazzi dai 6 ai 12 anni", "Piscina: ingresso gratuito per bambini sotto i 6 anni", "Bambini fino a 12 anni gratis in camera con i genitori", "Culla gratuita fino a 3 anni", "Seggiolini per bambini fino a 12 anni",
    "Il percorso è adatto a bambini da 6 anni in su", "Visita guidata per famiglie con bambini da 6 a 12 anni", "Menu baby 0-10 anni € 15", "Letto aggiunto per bambini fino a 12 anni: 20 euro", "Tassa di soggiorno: esenti i minori di 14 anni", "Riduzione bambini 3-12 anni: 30%",
    "Terzo letto: bambini 3-12 anni -50%", "Ingresso consentito ai ragazzi dai 14 anni", "Età minima 14 anni", "Bisogna avere almeno 14 anni", "Per prenotare bisogna avere 18 anni", "Da 30 anni accogliamo famiglie e ragazzi",
    "Da oltre 40 anni al vostro servizio", "Minori non accompagnati (5-12 anni): 50 euro a tratta", "Offerta 2 adulti + 2 bambini fino a 12 anni: 89 euro", "Parco giochi (3-10 anni)", "Baby dance e giochi per bambini 3-8 anni", "Centro estivo per ragazzi da 6 a 12 anni",
    "Mezza pensione: bambini fino a 12 anni 15 euro al giorno", "Supplemento bambini 3-12 anni: 20 euro a notte", "Kids club for children aged 4 to 12", "Children under 12 eat free", "Children under 12 stay free", "Bambini sotto i 12 anni soggiornano gratis",
    "Cot available for children up to 3 years", "Skipass: bambini 6-12 anni 30 euro", "Lezioni di sci per bambini dai 4 ai 12 anni", "Libri per ragazzi da 9 a 12 anni", "Giocattoli 3-12 anni", "Taglia 9-12 anni",
    "Scarpe bambino 4-12 anni", "Il film è consigliato a ragazzi dai 12 anni", "Dai 4 ai 12 anni", "4-12 anni", "Fino a 12 anni", "Under 12",
    "Audioguida bambini (6-12 anni): 3 euro", "Buffet: bambini fino a 12 anni metà prezzo", "Colazione: 8 euro, bambini fino a 12 anni 4 euro", "Navetta: bambini fino a 12 anni gratis", "Parcheggio gratuito. Bambini fino a 12 anni: miniclub.", "Miniclub aperto tutti i giorni. Bambini da 4 a 12 anni: gratis.",
    "Bambini fino a 12 anni: sconto 50% sul terzo letto", "Per i bambini fino a 12 anni pappe e biberon in cucina", "Torneo di calcetto under 12", "Squadra under 12", "Compleanni: feste per bambini da 4 a 12 anni", "Percorso avventura bambini: 6-12 anni, 12 euro",
    "Escursione in quad: guida dai 18 anni", "Spettacolo di burattini per bambini 3-10 anni")
for riga in ALTRO:
    ver(f"parla d'altro: «{riga}»", cambia(riga, DI_9_E_13, "2", "2") is None and cambia(riga, DI_15, "2", "1") is None, f"{cambia(riga, DI_9_E_13, '2', '2')} {cambia(riga, DI_15, '2', '1')}")
for riga in (
    "Bambini da 4 a 12 anni: 8 euro", "Ragazzi fino a 12 anni: 6 euro", "Adulti (dai 13 anni): 12 euro", "Sono considerati bambini gli ospiti fino a 12 anni", "Bambini (4-12 anni)", "Ragazzi 4-12 anni € 5,00",
    "Dai 13 anni in su: adulti", "Biglietto intero dai 13 anni", "Biglietto ridotto bambini 4-12 anni: 7 euro", "Si considera adulto chi ha compiuto 13 anni", "I ragazzi dai 13 anni pagano come gli adulti", "Chi ha 13 anni o più viaggia come adulto",
    "Children 4-12: £5", "Adults (13+): £12", "Children (up to 12 years): 5 €", "Per bambini si intendono i minori fino a 12 anni compiuti", "Bambino: da 2 a 12 anni non compiuti", "Ingresso bambini fino a 12 anni: 5 euro",
    "Intero: 12 euro. Ridotto ragazzi (6-12 anni): 7 euro.", "13 anni o più: biglietto da adulto", "Dai 13 anni si paga il biglietto intero", "Adulti dai 13 anni in su", "Tariffa bambini (0-12): 10 euro"):
    ver(f"a tredici anni e' un adulto: «{riga}»", cambia(riga, DI_9_E_13, "2", "2") == ("3", "1"), str(cambia(riga, DI_9_E_13, "2", "2")))
for riga in (   # tariffe vere: si leggono anche in mezzo a una pagina
    "Ragazzi da 4 a 12 anni: 8 euro", "Bambini fino a 3 anni: gratis, in braccio, non si prenotano.", "Dai 13 anni in su: adulti, 16 euro.", "Intero € 12,00 - Ridotto (6-17 anni) € 8,00 - Gratuito fino a 5 anni", "Biglietto intero: 14,00 €. Biglietto ridotto (dai 6 ai 14 anni): 9,00 €",
    "Ridotto ragazzi 6-14 anni, studenti universitari e over 65: 7 euro", "Gratuito per i bambini sotto i 6 anni", "I bambini al di sotto dei 4 anni non pagano", "I bambini fino a 4 anni entrano gratis", "Bambini 0-4 anni: ingresso libero",
    "Bambini 0-3 anni: free", "Adulti (dai 14 anni) 10 €; ragazzi (6-13 anni) 6 €; bambini (0-5 anni) gratis", "Tariffa bambino: 3-11 anni compiuti", "Adulto: da 12 anni", "Il biglietto ridotto spetta ai ragazzi dai 6 ai 18 anni",
    "Hanno diritto al biglietto ridotto i ragazzi fino a 18 anni", "Per i ragazzi fino a 12 anni il prezzo è di 5 euro", "Prezzo: 10 euro adulti, 5 euro bambini fino a 12 anni", "I minori di 12 anni pagano 5 euro", "Ragazzi (fino a 12 anni compiuti)",
    "Bambini e ragazzi fino a 14 anni: 6 €", "Under 14: 6 €", "Over 65: 8 €", "Neonati (0-23 mesi)", "Bambini (2-11 anni)",
    "Child (4-15 years): £6.50", "Under 4s go free", "Adults (16+): £12", "Children aged 5-15 pay half price", "Children under 5 are free",
    "Seniors (65+): £9", "Per ragazzi si intendono i passeggeri dai 4 ai 12 anni", "Sono considerati adulti tutti i passeggeri di età superiore ai 12 anni", "Si considerano bambini i passeggeri di età inferiore a 12 anni", "La tariffa bambini si applica dai 4 ai 12 anni non compiuti",
    "La tariffa ridotta è valida per i ragazzi dai 6 ai 14 anni", "Tariffa ragazzi (4-12 anni): 50% di sconto", "Dai 4 ai 12 anni sconto del 50%", "Dai 13 anni tariffa intera", "Ragazzi tra 6 e 12 anni: ridotto 5 euro",
    "Bimbi fino a 3 anni gratis se in braccio", "Per i bambini fino a 3 anni non è necessario il biglietto", "Ridotto 5 euro: 6-12 anni", "Adulti € 10 | Ragazzi 6-12 anni € 5 | Bambini 0-5 anni gratis", "Ragazzi | 4-12 anni | € 8,00",
    "Ingresso ridotto ragazzi da 6 a 14 anni", "Ingresso giornaliero ragazzi 4-12 anni 15 euro", "Biglietto ragazzi (4-12 anni) acquistabile online", "Biglietto festivo ragazzi (4-12 anni): 9 euro", "Tariffa residenti: 5 euro fino a 18 anni",
    "Prezzi per persona: adulti 40 euro, bambini 3-10 anni 25 euro", "Ragazzi fino ai 12 anni accompagnati da un adulto: 5 euro", "Ragazzi 6-12 anni (accompagnati da un adulto pagante): 5 euro", "Ragazzi (4-12 anni) 8 euro a corsa", "Andata e ritorno: adulti 16 euro, ragazzi 4-12 anni 8 euro",
    "Sola andata ragazzi 4-12 anni 5 euro", "Bambini fino a 4 anni: gratis (senza posto a sedere)", "Gratuito per bambini fino a 6 anni e disabili", "I ragazzi dai 4 ai 12 anni pagano la metà", "Children 4-12 half price",
    "Kids 4-12: 8 EUR", "Junior (4-12 anni): 8 euro", "Baby (0-3 anni): gratis"):
    ver(f"una tariffa: «{riga}»", chi_viene.fasce([riga], COSA) == chi_viene.fasce([riga]) != [], str(chi_viene.fasce([riga], COSA)))
# tutti gli incroci: chi viene, da che eta' si e' adulti (detto in cinque modi), e quattro righe che parlano d'altro in mezzo. Il conto giusto e' una somma: qui sotto, senza il codice
import random  # noqa: E402
random.seed(26)
DISTURBO = [r for r in ALTRO if not chi_viene.fasce([r], COSA)]
male, zitte, fatte = [], 0, 0
for grandi, nomi in ((1, "io"), (2, "io e mia moglie"), (4, "io, mia moglie e i miei suoceri")):
    for eta in ((9,), (5, 9), (9, 13), (13, 16), (5, 9, 13)):
        chi_e = chi_viene.persone(f"siamo {nomi.replace(' e ', ', ')} e " + (f"mio figlio di {eta[0]} anni" if len(eta) == 1 else f"i {'due' if len(eta) == 2 else 'tre'} figli di {', '.join(map(str, eta[:-1]))} e {eta[-1]} anni"))
        for limite in (3, 5, 11, 12, 13, 17):
            for sue in ([f"Ragazzi fino a {limite} anni: 8 euro"], [f"Adulti dai {limite + 1} anni"], [f"Under {limite + 1}: 5 euro", "Adulti: 9 euro"], [f"Chi ha {limite + 1} anni o più paga come adulto"], [f"Ragazzi (0-{limite} anni) 5 €", f"Adulti ({limite + 1}+) 9 €"]):
                piccoli = sum(e <= limite for e in eta)
                giusto, lette = {"Adulti": str(grandi + len(eta) - piccoli), "Ragazzi": str(piccoli)}, chi_viene.fasce([*random.sample(DISTURBO, 2), *sue, *random.sample(DISTURBO, 2)], COSA)
                for a, b in ((giusto["Adulti"], giusto["Ragazzi"]), (str(grandi), str(len(eta))), (str(grandi + 1), str(len(eta))), ("", "")):
                    esito, fatte = chi_viene.conto(chi_e, lette, campi(d={"Adulti": a, "Ragazzi": b})), fatte + 1
                    zitte += not esito
                    if esito and {k: esito.get(k) or "0" for k in giusto} != giusto:
                        male.append((chi_e, sue, a, b, esito))
ver(f"{fatte} incroci di famiglie e di regole: nessun conto sbagliato, e nessuno lasciato li'", fatte > 1500 and not male and not zitte, f"{len(male)} sbagliati, {zitte} zitti: {male[:2]}")
PISCINA = chi_viene.radici("i biglietti della piscina Verdolini")
ver("la piscina, se e' quella che prenota", len(chi_viene.fasce(["Piscina: ragazzi fino a 12 anni 6 euro"], (PISCINA, chi_viene.radici("Piscina Verdolini")))) == 1 and not chi_viene.fasce(["Piscina: ragazzi fino a 12 anni 6 euro"], (PISCINA, chi_viene.radici("Hotel Verdolini"))))
ver("«gratis fino a 6 anni» non dice niente di chi ne ha 9", conto(MARMO, ["Ragazzi fino a 6 anni: gratis"], {"Adulti": "3", "Ragazzi": "2"}) == {} != conto(MARMO, ["Ragazzi fino a 6 anni: 5 euro"], {"Adulti": "3", "Ragazzi": "2"}))
ver("«non si prenota dopo le 18» non parla dei bambini della riga di prima", chi_viene.fasce(["Bambini fino a 3 anni: 2 euro", "Non si prenota dopo le 18"])[0].si_conta)
for riga, volute in (("I ragazzi dai 13 anni pagano come gli adulti", [(13, S, "adulti")]), ("I ragazzi dai 13 anni pagano il biglietto intero", [(13, S, "adulti")]), ("Chi non ha ancora compiuto 13 anni paga 5 euro", [(0, 12, "minori")]), ("Ragazzi 4-12 anni € 5,00", [(4, 12, "ragazzi")]), ("Ragazzi dai 13 anni: 10 euro", []),
                     ("I ragazzi da 13 a 17 anni viaggiano come adulti", [(13, 17, "adulti")]), ("Ragazzi fino a 12 anni: pagano metà del biglietto intero", [(0, 12, "ragazzi")]), ("Fino a 11 anni i bambini viaggiano accompagnati da un adulto: 5 euro", [(0, 11, "bambini")])):
    ver(f"«{riga}»", [f[:3] for f in chi_viene.fasce([riga])] == volute, str(chi_viene.fasce([riga])))

# ------------------------------------------------------------------ quali campi parlano di quante persone
NOMI = {
    "adulti": ["Adulti", "N. adulti", "Numero di adulti (13+)", "Quanti adulti?", "Adults (age 16+)", "Adulti *", "Adulto", "Biglietti interi", "Biglietto intero € 12,00", "Interi", "Adult tickets", "Adulti - 16,00 €", "Adulti (dai 13 anni)"],
    "minori": ["Ragazzi", "Ragazzi (4-12 anni)", "Bambini 0-3 anni", "Numero bambini", "Children 2-11", "Kids", "Ridotto 4-11 anni - 6 €", "Under 12", "Neonati", "Infants (0-1)", "Bambini/Ragazzi", "Quanti ragazzi", "Bambini (fino a 12 anni)", "Minori"],
    "anziani": ["Over 65", "Senior", "Anziani", "Seniors (65+)"],
    "totale": ["Persone", "Numero di persone", "N° persone", "Per quante persone", "Quanti siete?", "In quanti siete", "Ospiti", "Number of guests", "Coperti", "Posti", "Numero posti", "Numero di partecipanti", "Party size", "Passeggeri", "Totale persone"],
    "eta": ["Età dei ragazzi, separate da una virgola", "Età bambino 1", "Età del primo bambino", "Children's ages", "Child 1 age", "Age of child 1", "Ages of children", "Bambino 2 (età)", "Età dei bambini (anni)"],
    "": ["Nome e cognome", "Nome dei ragazzi", "Note per i bambini", "Data di nascita bambino", "Camere", "Notti", "Posti auto", "Telefono", "Età", "Numero di biglietti", "Animali", "Seggiolini per bambini", "Menu bambini", "Nome dell'adulto che accompagna", "Codice fiscale", "", "Data", "Ora", "Email"],
    "altri": ["Studenti", "Disabili", "Adulti e ragazzi", "Residenti"],
}
for tipo, nomi in NOMI.items():
    for n in nomi:
        visto = chi_viene._campo(n, "")
        ver(f"il campo «{n}» e' {tipo or 'altro'}", visto.tipo == tipo, str(visto))

# ------------------------------------------------------------------ testi strani e lunghi: svelto, e senza errori
for storto in (None, 5, "", "   ", ["siamo in 4"], "siamo in " * 900, "§" * 50, "¤marta, §marta"):
    ver(f"testo storto {str(storto)[:20]!r}", chi_viene.persone(storto) is None)
for storte in (None, [], [None, 5, ""], ["12"], ["da a anni"], ["dai 99999 anni", "0-0", "12-4 anni"]):
    ver(f"righe storte {str(storte)[:30]}", chi_viene.fasce(storte) == [], str(chi_viene.fasce(storte)))
    ver(f"righe storte di una pagina {str(storte)[:30]}", chi_viene.fasce(storte, COSA) == [], str(chi_viene.fasce(storte, COSA)))
for strano in (None, 5, [], {}, "", "§¤", "0"):
    ver(f"richiesta storta {strano!r}", chi_viene.persone(strano) is None and chi_viene.per_tutto(strano) is False and chi_viene.radici(strano) == set())
peggio = (0.0, "")
for pezzo in ("siamo in quattro e ", "io, mia moglie, ", "io e ", "e ", "2 ", "mio figlio di 9 anni, ", "§luca, ", "Luca, ", "Tobia e ", "uno di 6 e l'altro di 9, ", "i due ragazzi, che hanno 9 e 13 anni. ", "per 4 persone ", "9 e 13 ", "a ", ", ", "(", "di ", "i miei ",
              "adulti: 2, bambini: 2 ", "dai 13 anni in su ", "4-12 anni ", "fino a 3 ", "0-3 ", "under 12 ", "Ragazzi da 4 a 12 anni: 8 euro. ", "Bambini fino a 3 anni: gratis, in braccio, non si prenotano. ", "ragazzi ", "\n", "non ", "tranne i ", "the ", "a 9-year-old, ", "12", "un tavolo e un treno per 4 ", "anzi ", "ma il "):
    for quante in (300, 6000 // len(pezzo), 60000 // len(pezzo)):
        lungo = pezzo * quante
        for nome, f in (("persone", lambda: chi_viene.persone(lungo)), ("persone corto", lambda: chi_viene.persone(lungo[:5990])), ("fasce", lambda: chi_viene.fasce([lungo] * 3)), ("fasce di una pagina", lambda: chi_viene.fasce([lungo] * 3, COSA)), ("fasce a righe", lambda: chi_viene.fasce([pezzo] * 900)),
                        ("conto", lambda: chi_viene.conto(chi_viene.persone(MARMO), chi_viene.fasce([BIGLIETTI]), {k: ("campo di testo", f"{lungo[:4000]} {k}", lungo[:4000]) for k in range(1, 40)}))):
            t0 = time.process_time()
            f()
            peggio = max(peggio, (time.process_time() - t0, f"{nome}: {pezzo!r} x {quante}"))
ver("con testi enormi resta svelto", peggio[0] < 1.5, str(peggio))
print("il piu' lento:", round(peggio[0], 2), peggio[1])

# Detto a voce, senza virgole e senza «e» (27/12/2026): quanti sono, o None quando non e' sicuro. Mai un numero sbagliato dato per certo
for frase, attesi in (
        ("un tavolo per me e Fido", 1),
        ("io e Luna", 2),
        ('siamo io e mio marito nostra figlia dorme dai nonni', None),
        ('siamo io e mio marito, nostra figlia dorme dai nonni', None),
        ('siamo io e mio marito. Nostra figlia dorme dai nonni', 2),
        ('siamo io e mio marito nostra figlia la lasciamo dai nonni', None),
        ('siamo io e mio marito, nostra figlia la lasciamo dai nonni', None),
        ('siamo io e mia moglie mio figlio ha la febbre', None),
        ('siamo io e mia moglie, mio figlio ha la febbre', None),
        ('siamo io e mia moglie mia madre tiene i bambini', None),
        ('siamo io e mia moglie, mia madre tiene i bambini', None),
        ('un tavolo per me e mia moglie mia suocera ci tiene il bambino', None),
        ('un tavolo per me e mia moglie, mia suocera ci tiene il bambino', None),
        ('siamo io e mia moglie mio fratello ci accompagna in macchina', None),
        ('siamo io e mia moglie, mio fratello ci accompagna in macchina', None),
        ('siamo io e mia moglie mio figlio non viene', None),
        ('siamo io e mia moglie mia suocera resta a casa', None),
        ('siamo io e mia moglie mio figlio sta dai nonni', None),
        ("siamo io e mia moglie nostro figlio e' in gita", None),
        ("siamo io e mia moglie, nostro figlio e' in gita", None),
        ('siamo io e mio marito mia sorella ci raggiunge dopo', None),
        ('siamo io e mio marito, mia sorella ci raggiunge dopo', None),
        ("prenota per me e mio marito nostro figlio ha gia' il biglietto", None),
        ('prenota per me e mia moglie mia figlia paga a parte', None),
        ('prenota per me e mia moglie, mia figlia paga a parte', None),
        ('un tavolo per me e mia moglie mio padre ha prenotato a nome Lupi', None),
        ('un tavolo per me e mia moglie, mio padre ha prenotato a nome Lupi', None),
        ("siamo io e mia moglie mio cognato lavora li'", None),
        ("siamo io e mia moglie, mio cognato lavora li'", None),
        ("vengo con mia moglie mia figlia la portiamo all'asilo", None),
        ("vengo con mia moglie, mia figlia la portiamo all'asilo", None),
        ('festeggiamo io e mio marito nostro figlio compie 18 anni', None),
        ('siamo in 5,2 adulti e 2 bambini', None),
        ('siamo in 5, 2 adulti e 2 bambini', None),
        ('un tavolo per 3.30 persone', None),
        ("prenota un tavolo per stasera siamo io e mio marito, nostro figlio non c'è", None),
        ('un tavolo per me e mia moglie mia madre è a dieta', 3),
        ('siamo io e mia moglie mio figlio arriva più tardi', None),
        ('siamo io mia moglie mio figlio', 3),
        ('siamo io mia moglie mio figlio alle 20', 3),
        ('siamo io mia moglie mio figlio per sabato', 3),
        ('siamo io mia moglie mio figlio grazie', 3),
        ('siamo io mia moglie mio figlio a nome Lupi', 3),
        ('siamo io mia moglie mio figlio. Alle 20', 3),
        ('siamo io mia moglie mio figlio, alle 20', 3),
        ('siamo io mia moglie mio figlio di 9 anni', 3),
        ('siamo io mia moglie mio figlio Andrea', 3),
        ('prenota per mia moglie mio figlio io non vengo', 2),
        ('prenota un tavolo per 20.30 per 4', 4),
        ('prenota un tavolo per 20.40 per 4', None),
        ('prenota un tavolo per 19.50 per 6', None),
        ('prenota un tavolo per 20.10 per 2', None),
        ('prenota un tavolo per 21.20 per 3', None),
        ('un tavolo per 20 e 30 per 4', None),
        ('un tavolo per 20:30 per 4', 4),
        ('un tavolo per 20:40 per 4', 4),
        ('prenota per 20.30 x 4', 4),
        ('prenota per 20.30 x4', None),
        ('a table for 7.30 for two', 2),
        ('book a table for 19:30 for 6', 6),
        ('prenota il campo per 18.30', None),
        ('prenota il campo per 18.30 per 1 ora', None),
        ('prenota il campo per 18.30 per 2 ore', None),
        ('prenota la sala per 9.00 per 3 giorni', None),
        ("un taxi per 5.45 per l'aeroporto", None),
        ('per 4.5', None),
        ('per 4,5', None),
        ('un tavolo per 4,5 persone', None),
        ('un tavolo per 4.20.30', None),
        ('siamo in 6:2 bambini', None),
        ('siamo in 4,2 bambini', None),
        ('per 10.000 persone', None),
        ('prenota per 1.000 persone', None),
        ('per 2.5 persone', None),
):
    gente = chi_viene.persone(frase)
    ver(f"a voce: «{frase}»", (len(gente) if gente is not None else None) == attesi, f"{gente}"[:200])

print(f"{giuste} giuste, {sbagliate} sbagliate")
sys.exit(1 if sbagliate else 0)
