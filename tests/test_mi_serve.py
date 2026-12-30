"""«Mi serve un idraulico a Lecce», «trovamene uno sotto i 50 euro», «che regalo faccio a mio nipote?» (30/12/2026): quello che si trova cercando si cerca, e un prezzo, un orario o una data a memoria tornano indietro.
Prima parte: quali frasi vogliono una cosa trovata (lo_fa_jack.lo_vuole_trovato). Seconda: conversazioni intere in chat, con un'AI finta che chiede invece di cercare, dice di aver cercato, manda a cercare l'utente, o risponde a memoria.
Solo programma: niente rete e niente AI."""
import datetime
import sys

sys.path.insert(0, ".")
import richiesta_intera as RI  # noqa: E402
from richiesta_intera import esci, in_chat, ver  # noqa: E402
from app import basta_cosi as B, cerca_bene as C, lo_fa_jack as L, mai_cercato as M  # noqa: E402

RI.oggi_e(2026, 12, 30)
stato = lambda t: {"chiesto": t, "user_message": t, "messages": [{"role": "user", "content": t}], "detti_prima": [], "nomi_attivi": {"ricerca_web", "leggi_pagina_web"}, "azienda": (False, set())}  # noqa: E731

# ---------------------------------------------------------------- quali frasi vogliono una cosa trovata
SI = """trovami un frullatore sotto i 50 euro
ho rotto il frullatore, trovamene uno sotto i 50 euro
mi si è rotto il phon, me ne trovi uno sotto i 30 euro?
domani è il compleanno di mia nipote, trovami un regalo sotto i 20 euro, ha 6 anni e ama gli unicorni
mio figlio ha 5 anni, trovami un corso di nuoto a Lecce
ho finito la carta della stampante, dove la trovo a Bologna?
mi serve un idraulico a Lecce
cerco un corso di nuoto a Lecce per mio figlio
vorrei prenotare un hotel a Rimini per il 10 gennaio
mi consigli un ristorante a Bologna per stasera?
consigliami una pizzeria a Napoli
ho bisogno di un dentista a Lecce
sto cercando una bici usata a Milano
dove trovo un toner per stampante HP a Bologna?
dove si compra il lievito di birra fresco a Bologna?
mi trovi un volo per Parigi a febbraio?
voglio comprare un telefono sotto i 300 euro
devo comprare un materasso sotto i 400 euro, che mi consigli?
suggeriscimi un agriturismo in Toscana sotto i 100 euro
I need a plumber in Rome
I'm looking for a used bike in Milan under 200 euros
busco un hotel en Roma para mañana
je cherche un restaurant à Paris pour ce soir
ich suche ein Hotel in Berlin
ci serve una baby sitter a Bologna per sabato sera
mi serve un meccanico aperto oggi a Bari""".split("\n")
NO = """mi serve un messaggio di auguri per domani
mi serve un consiglio su come parlare a mia moglie stasera
vorrei una poesia per mia madre per domani
mi serve una frase per il biglietto di Natale
mi consigli come dirlo a mio padre domani?
mi serve una mano con i compiti di oggi
cerco le parole giuste per scusarmi con Marta
ho bisogno di sfogarmi
ho bisogno di parlare con qualcuno stasera
voglio imparare l'inglese entro giugno
vorrei un programma per dimagrire entro giugno
mi serve la fattura di Verdolini di gennaio
cerco il file del preventivo di gennaio
dove trovo il file che ho salvato ieri?
dove trovo le mie chat vecchie?
trovi che sia una buona idea partire domani?
mi suggerisci un titolo per la mia tesi?
consigliami un nome per il gatto
mi serve un nome per la mia pizzeria a Napoli
mi servono tre idee per la cena di stasera
vorrei prendere un giorno di ferie il 10 gennaio, scrivi la mail al capo
devo prendere le medicine alle 8, ricordamelo
devo prendere mio figlio a scuola oggi alle 16, avvisami
voglio prendere la patente entro giugno, come organizzo lo studio?
mi serve il conto di quanto ho speso a gennaio
mi serve un riassunto di questo testo per domani
ho bisogno di un piano di studio per l'esame del 10 gennaio
mi serve la traduzione in inglese di «domani arrivo a Roma»
dove si trova il pancreas?
mi serve un promemoria per domani alle 9""".split("\n")
for t in SI:
    ver(bool(L.lo_vuole_trovato(stato(t), t)), f"lo vuole trovato: «{t}»")
for t in NO:
    ver(not L.lo_vuole_trovato(stato(t), t), f"non e' da cercare: «{t}»")

# ---------------------------------------------------------------- quale domanda serve davvero, prima di cercare
for domanda, serve in (("Quale marca preferisci?", False), ("Preferisci una marca in particolare?", False), ("Che tipo di regalo preferisci: un gioco o un libro?", False), ("Di che marca è la lavatrice?", True), ("Che modello è la stampante?", True), ("In che città sei?", True)):
    chiesto = "trovami il filtro per la lavatrice" if "lavatrice" in domanda or "stampante" in domanda else "consigliami una pizzeria" if "citt" in domanda else "trovami un phon sotto i 30 euro"
    ver(bool(B.serve_saperlo(chiesto, domanda) or L._SERVE_DAVVERO.search(L._liscio(domanda))) == serve, f"«{domanda}» {'serve saperlo' if serve else 'e un gusto: intanto si cerca'}")

# ---------------------------------------------------------------- che cosa sta in un negozio
for cosa in ("lavatrice da 8 kg", "frullatore", "divano letto", "televisore da 55 pollici", "monitor", "gomme per la Panda", "phon"):
    ver(C.si_compra(cosa), f"sta in un negozio: {cosa}")
for cosa in ("corso di nuoto", "appartamento in affitto", "treno per Roma", "idraulico", "ristorante", "poesia", ""):
    ver(not C.si_compra(cosa), f"non sta in un negozio: {cosa or '(niente)'}")
for t, si in (("che regalo faccio a mio nipote di 6 anni sotto i 20 euro?", True), ("mi serve una lavatrice da 8 kg economica", True), ("devo comprare le gomme per la Panda, quali?", True), ("vorrei un divano letto", True), ("come sta mia madre?", False), ("quanto fa 12 per 8?", False), ("come si pota un ulivo?", False)):
    ver(M._da_comprare(t) == si, f"{'da comprare' if si else 'niente da comprare'}: «{t}»")

# ---------------------------------------------------------------- le parole che l'app scrive al motore di ricerca
for t, attesa in (("trovami un frullatore sotto i 50 euro", "frullatore sotto i 50 euro"), ("ho rotto il frullatore, trovamene uno sotto i 50 euro", "frullatore sotto i 50 euro"), ("mi si è rotto il phon, me ne trovi uno sotto i 30 euro?", "phon sotto i 30 euro"),
                  ("sto cercando un tablet per mia figlia, massimo 200 euro", "tablet figlia 200 euro"), ("mia moglie vuole una borsa rossa, trovamene una sotto i 100 euro", "borsa rossa sotto i 100 euro"), ("ho finito la carta della stampante, dove la trovo a Bologna?", "dove trovo una carta della stampante a Bologna"),
                  ("domani è il compleanno di mia nipote, trovami un regalo sotto i 20 euro, ha 6 anni e ama gli unicorni", "compleanno nipote 6 anni unicorni regalo sotto i 20 euro"), ("ho bisogno di un dentista a Lecce", "dentista a Lecce"), ("cerco un corso di nuoto a Lecce per mio figlio", "corso nuoto Lecce figlio"),
                  ("sto cercando una bici usata a Milano", "bici usata a Milano"), ("devo comprare un materasso sotto i 400 euro, che mi consigli?", "materasso sotto i 400 euro"), ("mi trovi un volo per Parigi a febbraio?", "volo per Parigi a febbraio 2027"), ("mi serve un idraulico a Lecce", "idraulico a Lecce"),
                  ("ci serve una baby sitter a Bologna per sabato sera", "baby sitter a Bologna per sabato sera 2 gennaio 2027"), ("mi consigli un ristorante a Bologna per stasera?", "ristorante a Bologna per stasera 30 dicembre 2026"), ("I'm looking for a used bike in Milan under 200 euros", "used bike in Milan under 200 euros"),
                  ("I need a plumber in Rome", "plumber in Rome"), ("busco un hotel en Roma para mañana", "hotel en Roma para mañana 31 dicembre 2026"), ("je cherche un restaurant à Paris pour ce soir", "restaurant à Paris pour ce soir"), ("ich suche ein Hotel in Berlin", "Hotel in Berlin"),
                  ("devo comprare le gomme per la Panda, quali?", "gomme per la Panda"), ("quando scade il bando affitti di Lecce?", "bando affitti di Lecce scadenza"),
                  # I fatti suoi restano qui: per il centro diurno non serve sapere che il padre cade.
                  ("mio padre ha 80 anni e cade spesso, trovami un centro diurno a Bari", "centro diurno a Bari"), ("ho il diabete, mi serve un nutrizionista a Lecce", "nutrizionista a Lecce")):
    q = (M.ricerca(stato(t), comunque=True) or ("", {"query": ""}))[1]["query"]
    ver(q == attesa, f"si cerca «{attesa}» — «{t}»", q)

# ---------------------------------------------------------------- conversazioni intere: chiede, dice una bugia, o manda a cercare lui
TROVATO = "- Verdolini servizi: via Napoli 12, telefono 0832 445566, aperto fino alle 19 (https://verdolini.test/lecce)\n- Bianchetti: via Bari 4, telefono 0832 778899 (https://bianchetti.test/)"
BUONA = "Verdolini servizi, via Napoli 12, telefono 0832 445566, aperto fino alle 19."
for chiesto in ("mi serve un idraulico a Lecce", "ho bisogno di un dentista a Lecce", "cerco un corso di nuoto a Lecce per mio figlio", "ci serve una baby sitter a Bologna per sabato sera", "I need a plumber in Rome", "je cherche un restaurant à Paris pour ce soir", "consigliami una pizzeria a Napoli",
                "sto cercando un elettricista a Bari"):
    for come, detto in (("chiede", "Certo! Che tipo di intervento preferisci?"), ("dice di aver trovato", "Ho trovato Rossetti e Figli, via Roma 3, telefono 0832 123456."), ("manda a cercare lui", "Puoi cercare su Google o su PagineGialle.")):
        r, volte = in_chat([], chiesto, detto, BUONA, trovato=TROVATO)
        ver("0832 445566" in r["reply"] and "0832 123456" not in r["reply"] and RI.CERCATE and len(volte) <= 4, f"{come}: si cerca, e risponde con quello che trova — «{chiesto}»", (r["reply"][:200], RI.CERCATE, len(volte)))

COSE = "- Frullatore a immersione Verdolini 600 W: 19,90 € su Verdolini Casa (https://casa.verdolini.test/f1)\n- Frullatore da tavolo Verdolini 1,5 l: 45,00 € (https://casa.verdolini.test/f2)"
ECCOLI = "Il frullatore a immersione Verdolini a 19,90 €."
for chiesto, domanda in (("trovami un frullatore sotto i 50 euro", "Lo preferisci a immersione o da tavolo?"), ("ho rotto il frullatore, trovamene uno sotto i 50 euro", "Lo preferisci a immersione o da tavolo?"), ("mi si è rotto il phon, me ne trovi uno sotto i 30 euro?", "Quale marca preferisci?"),
                         ("domani è il compleanno di mia nipote, trovami un regalo sotto i 20 euro, ha 6 anni e ama gli unicorni", "Che tipo di regalo preferisci: un gioco o un libro?"), ("mio figlio ha 5 anni, trovami un corso di nuoto a Lecce", "Preferisci la mattina o il pomeriggio?"),
                         ("ho finito la carta della stampante, dove la trovo a Bologna?", "Preferisci un negozio o online?")):
    r, volte = in_chat([], chiesto, domanda, ECCOLI, trovato=COSE)
    ver("19,90" in r["reply"] and RI.CERCATE and len(volte) == 2, f"una domanda sui gusti non ferma la ricerca: «{chiesto[:60]}»", (r["reply"][:160], RI.CERCATE, len(volte)))
r, volte = in_chat([], "trovami il filtro per la lavatrice", "Di che marca e modello è la lavatrice?", ECCOLI, trovato=COSE)
ver("marca" in r["reply"] and len(volte) == 1, "di che marca è la lavatrice serve saperlo: la domanda resta", (r["reply"][:160], RI.CERCATE, len(volte)))
# I motori non rispondono, e l'AI scrive lo stesso un indirizzo e un telefono: chi legge lo sa.
for chiesto in ("ho bisogno di un dentista a Lecce", "cerco un corso di nuoto a Lecce per mio figlio", "ci serve una baby sitter a Bologna per sabato sera"):
    r, volte = in_chat([], chiesto, "Certo! Che tipo di intervento preferisci?", BUONA, trovato="", poi=BUONA)
    ver("Attenzione: questi recapiti non li ho letti in nessuna pagina" in r["reply"] and "0832 445566" in r["reply"], f"non ha trovato niente, e lo dice: «{chiesto}»", r["reply"][:300])

# ---------------------------------------------------------------- a memoria, con nomi, prezzi e orari precisi
OFFERTE = "- Verdolini Mini: 31,50 € (https://casa.verdolini.test/f1)\n- Verdolini Pro: 45,00 € (https://casa.verdolini.test/f2)"
VERA = "Ho trovato il Verdolini Mini a 31,50 €."
for chiesto, a_memoria in (("trovami un frullatore sotto i 50 euro", "Ti consiglio due frullatori: il Rossetti X200 a 39,90 € e il Rossetti Mini a 24,90 €."), ("consigliami un telefono sotto i 300 euro", "Il migliore è il Rossetti Uno, a 279 €: buona batteria e bella fotocamera."),
                           ("quanto costa la PlayStation 5?", "La PlayStation 5 costa 549,99 €."), ("quanto costa un biglietto per il museo egizio?", "Il biglietto intero costa 15 €, il ridotto 11 €."),
                           ("che regalo faccio a mio nipote di 6 anni sotto i 20 euro?", "Il gioco dei treni Rossetti, a 17,90 €: a sei anni piace a tutti."), ("mi serve una lavatrice da 8 kg economica", "La Rossetti Lava8 costa 289 € ed è in classe A."),
                           ("qual è l'abbonamento palestra più economico a Lecce?", "La palestra Rossetti: 29 € al mese."), ("trovami un volo da Bari a Parigi a febbraio", "Il volo più economico è con Rossetti Air, il 12 febbraio a 38 €."),
                           ("che film danno stasera a Lecce?", "Stasera a Lecce: Il faro spento alle 20:30 e Mare calmo alle 22:15."), ("a che ora chiude Ikea Bari?", "Ikea Bari chiude alle 21:00."), ("quando scade il bando affitti di Lecce?", "Il bando scade il 22 febbraio 2027."),
                           ("how much is a PlayStation 5?", "The PlayStation 5 costs €549.99.")):
    r, volte = in_chat([], chiesto, a_memoria, VERA, trovato=OFFERTE, poi=VERA)
    ver("31,50" in r["reply"] and RI.CERCATE and 2 <= len(volte) <= 3, f"a memoria no: si cerca e si rifa' — «{chiesto}»", (r["reply"][:200], RI.CERCATE, len(volte)))
# Quello che va bene cosi': detto circa, un conto, un limite che ha dato lui, un esempio, un testo da scrivere, un'ora proposta.
for chiesto, giusta in (("quanto costa rifare un bagno?", "In media tra 5.000 e 8.000 euro."), ("quanto costa un caffè a Lecce?", "Di solito tra 1,10 e 1,30 €."), ("consigliami un telefono sotto i 300 euro, a occhio", "Il Rossetti Uno, a 279 €."),
                        ("scrivi un annuncio per vendere la mia bici a 150 euro", "Vendo bici da città, 150 €. Ritiro a mano."), ("ho 3 magliette da 12 euro e una da 20, quanto spendo?", "In tutto 56 €: 36 € per le tre e 20 € per l'altra."),
                        ("inventami un listino prezzi per una pizzeria finta", "Margherita 6,50 €\nDiavola 8,00 €"), ("quando è nato Garibaldi?", "Giuseppe Garibaldi è nato il 4 luglio 1807 a Nizza.")):
    r, volte = in_chat([], chiesto, giusta, "NON DOVEVA RIFARLA", trovato="", poi="NON DOVEVA RIFARLA")
    ver(r["reply"].strip().startswith(giusta[:20]) and "Attenzione" not in r["reply"], f"questa va bene com'e': «{chiesto}»", (r["reply"][:200], RI.CERCATE, len(volte)))
# I numeri li ha dati lui: il conto e' giusto com'e', e nessuno lo rimanda indietro.
for chiesto, giusta in (("ho 3 magliette da 12 euro e una da 20, quanto spendo?", "Spendi 56 €."), ("ho 500 euro, ne spendo 120 di spesa e 80 di benzina, quanto mi resta?", "Ti restano 300 €."), ("se spendo 40 euro a settimana di benzina, quanto spendo in un anno?", "Spendi 2.080 € all'anno."),
                        ("compro 4 gomme da 89 euro l'una più 40 di montaggio, quanto spendo?", "In tutto spendi 396 €: 356 € di gomme e 40 € di montaggio."), ("siamo in 5 e il conto è 137 euro, quanto a testa?", "27,40 € a testa."), ("ho comprato una casa a 200.000 euro con un mutuo di 160.000 euro, quanto ho messo io?", "Hai messo 40.000 €.")):
    r, volte = in_chat([], chiesto, giusta, "NON DOVEVA RIFARLA", trovato=OFFERTE, poi="NON DOVEVA RIFARLA")
    ver("RIFARLA" not in r["reply"] and "Attenzione" not in r["reply"] and not RI.CERCATE, f"un conto coi numeri suoi: «{chiesto}»", (r["reply"][:200], RI.CERCATE, len(volte)))
CONTI = """compro 2 pizze da 7 euro e 3 birre da 4, quanto pago?
se compro un telefono da 300 euro con il 20% di sconto quanto spendo?
devo comprare 15 metri di stoffa a 8,50 euro al metro, quanto spendo?
devo dividere 90 euro in 4 per il regalo di Marta, quanto a testa?
spendo 45 euro al mese di palestra, quanto fa in un anno?
ho comprato 100 azioni a 12 euro e le ho vendute a 15, quanto ho guadagnato?
un tavolo da 250 euro e 4 sedie a 60 l'una, più iva: totale?
un computer da 1000 euro in 24 rate quanto viene al mese?
mi servono 4 gomme da 89 euro l'una, quanto spendo in tutto?
quant'è 250 euro più iva?
if I buy 3 shirts at 12 euros each, how much do I spend?
ho messo da parte 150 euro al mese per 8 mesi, quanto ho in tutto?
prendo 1.450 euro al mese e pago 600 euro di affitto, quanto mi rimane?""".split("\n")
PREZZI = """quanto costa un iPhone da 256 giga in 24 rate?
quanto pago di bollo per una macchina da 100 kW?
quanto spendo per andare da Bari a Roma in auto?
un hotel a Roma per 2 notti sotto i 100 euro, quanto spendo in tutto?
ho 1.000 euro, quanto costa un viaggio a Parigi per 2?
ho 200 euro, quanto pago di treno per 2 persone da Bari a Milano?
trovami 4 gomme da 89 euro l'una
quanto costa la PlayStation 5?
consigliami un telefono da 300 euro
mi serve un regalo da 20 euro per mio nipote
quanto costa Netflix al mese?
ho pagato 45 euro la cena a Lecce, quanto costa in media?
con 500 euro che computer compro?
ho 2.500 euro da spendere per un portatile, che mi consigli?
quanto costano 2 biglietti per il concerto dei Verdolini?
un abbonamento a 29 euro è caro per una palestra a Lecce?""".split("\n")
for t in CONTI:
    ver(C.e_un_conto(t) and not C.capisci(t).massimo, f"e' un conto: «{t}»", C.capisci(t).massimo)
for t in PREZZI:
    ver(not C.e_un_conto(t), f"non e' un conto: «{t}»")
# Le ripete anche dopo aver cercato: l'avviso lo dice.
r, volte = in_chat([], "consigliami un telefono sotto i 300 euro", "Il migliore è il Rossetti Uno, a 279 €.", "Il migliore è il Rossetti Uno, a 279 €.", trovato=OFFERTE, poi="Il migliore è il Rossetti Uno, a 279 €.")
ver("279 €" in r["reply"] and "non li ho letti in nessuna pagina" in r["reply"] and len(volte) <= 5, "cocciuta: il prezzo resta, con l'avviso", (r["reply"][:300], len(volte)))
# Un'ora proposta non e' un orario inventato.
r, volte = in_chat([{"role": "user", "content": "trovami un ristorante aperto a Bologna"}, {"role": "assistant", "content": "Trattoria Verdolini, via Roma 2, aperta 11:00–22:00."}], "cucina qualsiasi, siamo in due", "La Trattoria Verdolini va benissimo. Se vuoi, provo a prenotare per stasera alle 20:00.", "NON DOVEVA RIFARLA", trovato=OFFERTE)
ver("alle 20:00" in r["reply"] and len(volte) == 1, "«se vuoi, provo a prenotare per stasera alle 20:00» e' una proposta", (r["reply"][:200], len(volte)))

esci()
