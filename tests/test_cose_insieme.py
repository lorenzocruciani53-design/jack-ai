"""«Storia economica e inglese in Esami dati», «una cartella per ogni materia, cioè chimica e latino», «dividi le foto in Belle e Brutte»: le cose e le cartelle dette insieme, coi nomi di due parole (app/cose_insieme.py, 26/12/2026).
E la cartella giusta: quella nominata, non il Desktop dove sta; quella da non toccare non si divide e non ci si mette niente; e quando due AI non sono d'accordo la terza domanda ha davanti tutte le cartelle dette dall'utente."""
from casa_finta import CHIESTE, R, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import asyncio
import re
import time

from app import cose_insieme as C
from app import divisa_dall_app as D
from app import in_ordine as O
from app import in_quale_cartella as Q

# ---- i nomi delle cartelle: (la richiesta, quelle che si devono leggere). Si leggeva «Esami», «Buste», «Spese», e nasceva una cartella dal nome sbagliato
NOMI = [
    ("Storia economica e inglese li ho già dati, mettili insieme in una cartella Esami dati. Le foto in Foto.", ["Esami dati", "Foto"]),
    ("Le buste paga in Buste paga, i contratti in Contratti.", ["Buste paga", "Contratti"]),
    ("Le ricevute del dentista vanno in Spese mediche e le bollette in Bollette.", ["Spese mediche", "Bollette"]),
    ("Metti i lavori finiti in Lavori chiusi, quelli aperti lasciali lì.", ["Lavori chiusi"]),
    ("Le ricette provate in Ricette riuscite e le altre in Ricette mancate", ["Ricette riuscite", "Ricette mancate"]),
    ("mettimi i preventivi scaduti nella cartella Preventivi vecchi e i disegni in Disegni", ["Preventivi vecchi", "Disegni"]),
    ("i verbali in una cartella Verbali approvati; le locandine in Locandine", ["Verbali approvati", "Locandine"]),
    ("le foto dei lavori in Foto cantiere, i ddt in Bolle", ["Foto cantiere", "Bolle"]),
    ("Sposta i referti in Esami sangue, se sono analisi, le lastre in Lastre", ["Esami sangue", "Lastre"]),
    ("Quelli di chimica in Materie scientifiche, quelli di latino in Materie umanistiche.", ["Materie scientifiche", "Materie umanistiche"]),
    ("Gli spartiti facili in Spartiti facili perché li uso coi bambini, i difficili in Spartiti difficili", ["Spartiti facili", "Spartiti difficili"]),
    ("Metti le tavole in Tavole definitive ma le bozze in Bozze", ["Tavole definitive", "Bozze"]),
    ("Le mail stampate in Lettere ricevute, che poi le rileggo, e le foto in Foto", ["Lettere ricevute", "Foto"]),
    ("Put the paid invoices in Paid invoices and the photos in Photos.", ["Paid invoices", "Photos"]),
    ("Les factures payées dans Factures payées et les photos dans Photos.", ["Factures payées", "Photos"]),
    ("Las facturas pagadas en Facturas pagadas y las fotos en Fotos.", ["Facturas pagadas", "Fotos"]),
    ("As faturas pagas em Faturas pagas e as fotos em Fotos.", ["Faturas pagas", "Fotos"]),
    ("Le fatture (quelle dei fornitori) in Fatture passive, le mie in Fatture attive", ["Fatture passive", "Fatture attive"]),
    ("i compiti corretti in Compiti corretti!", ["Compiti corretti"]),
    ("Metti le cose della palestra nella cartella Sala pesi sul desktop e le ricevute in Ricevute", ["Sala pesi", "Ricevute"]),
    # qui il nome finisce dove finiva: la parola dopo non c'entra
    ("Nella cartella Da ordinare delle Immagini ci sono foto di anni diversi: mettile in una cartella per ogni anno.", ["Da ordinare"]),
    ("I preventivi aperti in una cartella In attesa di firma, i chiusi in Chiusi.", ["In attesa di firma", "Chiusi"]),
    ("Metti le foto in Foto subito e i PDF in Carte adesso.", ["Foto", "Carte"]),
    ("Metti le foto in Foto velocemente.", ["Foto"]),
    ("Metti le foto in Foto, i PDF in Carte grazie.", ["Foto", "Carte"]),
    ("Le foto in Foto e i PDF in Carte capito?", ["Foto", "Carte"]),
    ("Le foto in Foto ordinate, i PDF in Carte.", ["Foto", "Carte"]),
    ("Le foto in Foto divise per anno e i PDF in Carte", ["Foto", "Carte"]),
    ("Metti le foto in Foto mi raccomando", ["Foto"]),
    ("Le foto in Foto domani, i PDF in Carte stasera.", ["Foto", "Carte"]),
    ("Metti in Foto anche gli screenshot e in Carte i PDF", ["Foto", "Carte"]),
    ("Sposta le foto in Foto rinominandole, e i PDF in Carte.", ["Foto", "Carte"]),
    ("Le foto in Foto separate, i video in Video.", ["Foto", "Video"]),
    ("Metti le foto in Foto quando puoi e i PDF in Carte.", ["Foto", "Carte"]),
    ("Metti le foto in Foto vediamo, i PDF in Carte.", ["Foto", "Carte"]),
    ("Put the photos in Photos now and the PDFs in Papers please.", ["Photos", "Papers"]),
    ("Put the photos in Photos first, then the PDFs in Papers.", ["Photos", "Papers"]),
    ("Leg die Fotos bitte in Fotos ab und die PDFs in Papiere.", ["Fotos", "Papiere"]),
    ("Mets les photos dans Photos maintenant et les PDF dans Papiers.", ["Photos", "Papiers"]),
    ("Pon las fotos en Fotos ahora y los PDF en Papeles.", ["Fotos", "Papeles"]),
    ("Põe as fotos em Fotos agora e os PDF em Papéis.", ["Fotos", "Papéis"]),
    ("Metti le foto in Foto senza rinominarle, i PDF in Carte così come sono", ["Foto", "Carte"]),
    ("Le foto in Foto oggi stesso, i PDF in Carte.", ["Foto", "Carte"]),
    ("Le foto in Foto comprese, i PDF in Carte.", ["Foto", "Carte"]),
    ("Metti le foto in Foto per favore e i PDF in Carte spero.", ["Foto", "Carte"]),
]
for detto, voluti in NOMI:
    n, r = Q.nomi(detto), [x["in"] for x in O.regole(detto)]
    ver(n == voluti and not [x for x in r if x not in voluti] and O.capite(detto), f"{voluti}: {detto[:90]}", (n, r, O.capite(detto)))

# ---- (la richiesta, la cartella che si divide, {file: dove va dalle sole parole; None = le parole non lo dicono; "?" = basta che non sia dato per certo})
INSIEME = [
    # una cartella per ogni…, cioe' A, B e C
    ("mi fai una cartella per ogni materia che devo ancora dare, cioè chimica, latino e storia dell'arte, coi suoi file dentro?", "Scuola",
     {"chimica formule.pdf": "Chimica", "latino versione.txt": "Latino", "storia dell'arte Giotto.pdf": "Storia dell'arte", "storia riassunto.txt": None, "orario.png": None}),
    ("Dividi le fatture, una cartella per ogni cliente: Verdolini, Orsini e Bassetti.", "Fatture",
     {"fattura Verdolini marzo.pdf": "Verdolini", "orsini 12.pdf": "Orsini", "Bassetti e Orsini.pdf": "?", "fattura 9.pdf": None}),
    ("Voglio una cartella per ciascun figlio (Anna, Luca e Sara) con le loro pagelle.", "Pagelle", {"pagella anna 2024.pdf": "Anna", "luca seconda.pdf": "Luca", "sara.pdf": "Sara", "avviso.pdf": None}),
    ("Fai tre cartelle: antipasti, primi e dolci, e mettici le ricette giuste.", "Ricette", {"antipasto ai funghi.docx": "Antipasti", "primo di mare.docx": "Primi", "dolce di Natale.pdf": "Dolci", "tiramisu.pdf": None}),
    ("Una cartella per ogni cantiere, ossia Nocera, Angri e Scafati, e dentro ci metti foto e bolle.", "Lavori", {"foto Nocera 1.jpg": "Nocera", "bolla angri.pdf": "Angri", "scafati tetto.png": "Scafati", "listino.pdf": None}),
    ("One folder for each client, i.e. Smith, Rossi and Verdi, please.", "Clients", {"smith offer.pdf": "Smith", "Rossi 2.docx": "Rossi", "verdi.pdf": "Verdi", "price list.pdf": None}),
    ("Mi servono le cartelle Antipasti, Primi e Dolci: dividi le ricette lì dentro.", "Ricette", {"antipasto.docx": "Antipasti", "primi di mare.docx": "Primi", "dolci.pdf": "Dolci", "panettone.pdf": None}),
    ("Separa gli spartiti, una cartella per strumento: chitarra, pianoforte e violino.", "Spartiti", {"valzer chitarra.pdf": "Chitarra", "studio pianoforte 3.pdf": "Pianoforte", "violino scale.pdf": "Violino", "inno.pdf": None}),
    # piu' cose nella stessa cartella
    ("Storia economica e inglese li ho già dati, quindi quelli tutti insieme in una cartella Esami dati. Statistica in Statistica.", "Scuola",
     {"storia economica cap 2.pdf": "Esami dati", "inglese verbi.txt": "Esami dati", "statistica dati esercitazione.csv": "Statistica", "storia romana.pdf": None}),
    ("Le bollette e le ricevute in Casa, le foto in Foto.", "Varie", {"bolletta luce.pdf": "Casa", "ricevuta idraulico.pdf": "Casa", "gita.jpg": "?", "contratto.pdf": None}),
    ("Metti le bollette, le ricevute e gli scontrini in Spese e i contratti in Contratti.", "Varie", {"bolletta gas.pdf": "Spese", "ricevuta 3.pdf": "Spese", "scontrino bar.jpg": "Spese", "contratto casa.pdf": "Contratti"}),
    ("Le bollette della luce e del gas in Utenze, quelle del telefono in Telefono.", "Casa", {"bolletta luce maggio.pdf": "Utenze", "bolletta gas.pdf": "Utenze", "luce giardino.pdf": "?", "bolletta telefono 3.pdf": "Telefono", "telefono garanzia.pdf": "?", "bolletta acqua.pdf": "?"}),
    ("Gli appunti di storia e geografia in Umanistiche, quelli di chimica in Scienze.", "Scuola", {"appunti storia.docx": "Umanistiche", "appunti geografia.docx": "Umanistiche", "verifica geografia.pdf": "?", "appunti chimica.docx": "Scienze"}),
    ("Metti le buste paga e i cedolini in Buste paga, i contratti in Contratti.", "Lavoro", {"busta paga marzo.pdf": "Buste paga", "cedolino aprile.pdf": "Buste paga", "paga oraria.xlsx": "?", "contratto.pdf": "Contratti"}),
    ("Lattuga, pomodori e zucchine in una cartella Orto, le rose in Fiori", "Giardino", {"lattuga semina.pdf": "Orto", "pomodori 2025.jpg": "Orto", "zucchine.txt": "Orto", "rose potatura.pdf": "Fiori", "concime.pdf": None}),
    ("Le foto e gli schemi in Materiale, i contratti in Contratti", "Lavoro", {"gita.jpg": "?", "schema borsa.pdf": "Materiale", "contratto.pdf": "Contratti", "lista.txt": None}),
    ("Chitarra e basso mettili insieme in Corde; batteria e tamburi in Percussioni.", "Spartiti", {"chitarra 1.pdf": "Corde", "basso giro.pdf": "Corde", "batteria.pdf": "Percussioni", "tamburi.pdf": "Percussioni", "flauto.pdf": None}),
    ("Put the receipts and the invoices in Expenses, the photos in Photos.", "Stuff", {"receipt 3.pdf": "Expenses", "invoice Rossi.pdf": "Expenses", "beach.jpg": "?", "notes.txt": None}),
    # scritte dopo il codice, senza riguardarlo
    ("allora in officina ho le schede delle macchine, me le dividi per marca? Fiat, Ford e Toyota, una cartella ciascuna", "Schede", {"Fiat Panda freni.pdf": None, "listino.pdf": None}),
    ("Fammi una cartella per ogni nipote, cioè Giulia, Matteo e Alice, e mettici i loro disegni.", "Disegni", {"giulia casa.jpg": "Giulia", "Matteo drago.png": "Matteo", "alice.jpg": "Alice", "sole.jpg": None}),
    ("per ogni corso una cartella: ceramica, yoga e scacchi", "Corsi", {"iscritti ceramica.xlsx": "Ceramica", "yoga orari.pdf": "Yoga", "torneo scacchi.docx": "Scacchi", "volantino.pdf": None}),
    ("Le lastre e gli esami del sangue in Referti, le ricette in Ricette.", "Salute", {"lastra ginocchio.pdf": "Referti", "esami sangue marzo.pdf": "Referti", "ricetta tachipirina.pdf": "Ricette", "tessera.pdf": None}),
    ("Metti preventivi e fatture in una cartella Contabilità, le foto dei lavori in Cantieri fatti", "Ditta", {"preventivo Orsini.pdf": "Contabilità", "fattura 12.pdf": "Contabilità", "bagno.jpg": "?", "patente.pdf": None}),
    ("Quelle di Marta e quelle di Elena mettile in Figlie, il resto in Varie", "Pagelle", {"pagella marta.pdf": "Figlie", "elena seconda.pdf": "Figlie", "ricetta.pdf": "?"}),
    ("i canti di Natale e di Pasqua in Feste, quelli della domenica in Ordinari", "Coro", {"canti natale 1.pdf": "Feste", "canti pasqua.pdf": "Feste", "canti domenica 3.pdf": "Ordinari", "domenica turni.pdf": "?", "natale cena.pdf": "?"}),
    ("Separa le schede in quattro cartelle: rose, tulipani, ortensie e gerani.", "Vivaio", {"rosa rampicante.pdf": "Rose", "tulipano nero.jpg": "Tulipani", "ortensia blu.png": "Ortensie", "geranio.txt": "Gerani", "terriccio.pdf": None}),
    ("Dividi le schede degli atleti per squadra: Under 14, Under 16 e Prima.", "Atleti", {"iscrizioni.pdf": None}),
    ("Le delibere, i verbali e le convocazioni in Assemblee; bilanci e preventivi in Conti.", "Condominio", {"delibera 3.pdf": "Assemblee", "verbale maggio.docx": "Assemblee", "convocazione.pdf": "Assemblee", "bilancio 2025.xlsx": "Conti", "preventivo tetto.pdf": "Conti", "chiavi.txt": None}),
    ("Create one folder per dog: Rex, Luna and Birba, and move their vaccination papers there.", "Dogs", {"rex vaccine.pdf": "Rex", "Luna 2024.pdf": "Luna", "birba.pdf": "Birba", "kennel.pdf": None}),
    ("Pon las facturas y los recibos en Gastos, las fotos en Fotos.", "Casa", {"factura luz.pdf": "Gastos", "recibo agua.pdf": "Gastos", "nota.txt": None}),
    ("Leg die Rechnungen und die Quittungen in Ausgaben und die Verträge in Verträge.", "Buero", {"Rechnung 3.pdf": "Ausgaben", "Quittung Taxi.pdf": "Ausgaben", "Vertrag Wohnung.pdf": "Verträge", "Notiz.txt": None}),
    ("Mets les factures et les reçus dans Dépenses, les contrats dans Contrats.", "Bureau", {"facture eau.pdf": "Dépenses", "reçu taxi.pdf": "Dépenses", "contrat maison.pdf": "Contrats", "note.txt": None}),
    ("Italiano, storia e geografia le ho finite: mettile in Finite. Matematica in Da studiare.", "Scuola", {"italiano temi.docx": "Finite", "storia 3.pdf": "Finite", "geografia.pdf": "Finite", "matematica es.pdf": "Da studiare", "diario.txt": None}),
    ("mi metti le etichette del vino e dell'olio in Etichette bottiglie e i listini in Listini", "Cantina", {"etichetta vino rosso.pdf": "Etichette bottiglie", "etichetta olio.pdf": "Etichette bottiglie", "listino 2025.pdf": "Listini", "vino bianco.txt": "?"}),
    ("Divide my recipes into Starters, Mains and Desserts.", "Recipes", {"starter soup.pdf": "Starters", "main roast.pdf": "Mains", "dessert cake.pdf": "Desserts", "wine.pdf": None}),
    ("Raggruppa i moduli in Iscrizioni, Rinunce e Deleghe.", "Segreteria", {"iscrizione Verdolini.pdf": "Iscrizioni", "rinuncia Orsini.pdf": "Rinunce", "delega.pdf": "Deleghe", "orario.pdf": None}),
    # qui l'elenco non e' quello delle cartelle, o le cose nominate non vanno li'
    ("Ho fatture, contratti e foto dappertutto, metti le bollette in Bollette e le ricevute in Ricevute.", "Varie", {"fattura 1.pdf": None, "contratto.pdf": None, "bolletta.pdf": "Bollette", "ricevuta.pdf": "Ricevute"}),
    ("Una cartella per ogni cliente: fatture, contratti e preventivi stanno insieme.", "Clienti", {"fattura Orsini.pdf": None, "contratto Orsini.pdf": None}),
    ("Fai una cartella per ogni anno, cioè guarda la data delle foto e mettile lì.", "Foto", {"data matrimonio.jpg": None, "gita.jpg": None}),
    ("Una cartella per ogni paziente, con dentro referti, ricette e lastre.", "Studio", {"referto Orsini.pdf": None, "ricetta.pdf": None}),
    ("Per ogni cliente una cartella, e nel nome metti cognome, nome e anno.", "Clienti", {"cognome.pdf": None, "nome.txt": None}),
    ("Dividi le foto per mese: gennaio e febbraio le ho già fatte.", "Foto", {"gennaio neve.jpg": None, "marzo.jpg": None}),
    ("I contratti e le fatture pagate in Archivio, le foto in Foto.", "Ufficio", {"contratto Orsini.pdf": "?", "fattura pagata.pdf": "Archivio", "fattura 3.pdf": "?"}),
    ("Le fatture pagate e scadute in Archivio, le foto in Foto", "Ufficio", {"fattura pagata 3.pdf": "Archivio", "fattura scaduta.pdf": "Archivio", "patente scaduta.pdf": "?", "fattura 9.pdf": "?"}),
    ("Le due cartelle, Vecchie e Nuove, lasciale stare: metti solo le foto in Foto e i PDF in Carte.", "Lana", {"vecchie.txt": None, "gatto.jpg": "Foto", "listino.pdf": "Carte"}),
    ("Le cartelle Antipasti e Primi ci sono già: aggiungi una cartella Dolci con i dolci.", "Ricette", {"dolci.pdf": "Dolci"}),
    ("Fai una cartella per ogni tipo di file: ne ho tanti, foto, video e canzoni.", "Varie", {}),
    ("Una cartella per ogni cliente, tipo Verdolini e Orsini, e così via.", "Clienti", {"verdolini.pdf": "Verdolini", "Orsini 3.pdf": "Orsini", "Bassetti.pdf": None}),
    ("Metti la torta e il gelato in Dolci: anzi no, lascia tutto com'è.", "Ricette", {}),
    ("Le foto in Foto. Pane e vino li compro io domani.", "Varie", {"pane.txt": None, "vino.pdf": None}),
    ("Metti i contratti in Contratti, e poi chiama Orsini e Bassetti.", "Studio", {"orsini.txt": None, "bassetti.pdf": None, "contratto 1.pdf": "Contratti"}),
    ("Nella cartella Musica ho canzoni e spartiti: metti gli spartiti in Spartiti.", "Musica", {"canzone 1.mp3": None, "spartito valzer.pdf": "Spartiti"}),
    ("Una cartella per ogni regione, cioè vedi tu dal nome della città.", "Viaggi", {"nome hotel.pdf": None, "citta.txt": None}),
    ("Una cartella per ogni alunno: compiti, verifiche e note.", "Classe", {"compito Anna.pdf": None, "nota.pdf": None}),
    ("Vorrei una cartella per ogni libro (ne ho una ventina), con copertina, testo e note.", "Libri", {"copertina 1.jpg": None, "testo.docx": None}),
    ("Fai tre cartelle e chiamale come vuoi, basta che le foto e i video stiano separati.", "Varie", {"gita.jpg": None}),
    ("Quando hai diviso le foto in Mare e Montagna dimmi quante sono.", "Foto", {"ricevuta.pdf": None}),
    ("Le tende e i tappeti li ho venduti, le foto mettile in Foto.", "Casa", {"tenda 1.jpg": "Foto", "tappeto.pdf": None}),
    ("Metti in Foto le foto e in Video i video, salvo quelli di Anna e Luca.", "Varie", {}),
    ("Separa quelle buone e quelle brutte in due cartelle, Tenere e Buttare.", "Foto", {"IMG_1.jpg": None}),
    ("Una cartella per ogni collega, ad esempio Orsini o Bassetti.", "Ufficio", {"Verdolini.pdf": None, "orsini 2.pdf": "Orsini"}),
    ("Le lettere che ho scritto a Marta e quelle a Elena in Lettere spedite, le altre lasciale.", "Lettere", {}),
    # piu' cartelle dopo «in»: «Belle e Brutte» si leggeva come una cartella sola, e l'app ci avrebbe messo subito tutte le foto
    ("Dividi le foto in Belle e Brutte.", "Foto", {"IMG_1.jpg": None, "belle montagne.jpg": "Belle", "brutte prove.png": "Brutte", "belle parole.pdf": None}),
    ("Dividi le ricette in Primi, Secondi e Dolci", "Ricette", {"primo di mare.docx": "Primi", "secondo di pesce.docx": "Secondi", "dolce al cucchiaio.pdf": "Dolci", "arrosto.docx": None}),
    ("Smista i documenti in Fatture, Contratti e Preventivi, dentro la cartella Ufficio", "Ufficio", {"fattura 3.pdf": "Fatture", "contratto Orsini.docx": "Contratti", "preventivo.pdf": "Preventivi", "note.txt": None}),
    ("Separa i file in Lavoro e Casa", "Varie", {"lavoro turni.xlsx": "Lavoro", "casa bollette.pdf": "Casa", "listino.pdf": None}),
    ("Sort the files into Work and Home", "Stuff", {"work plan.docx": "Work", "home insurance.pdf": "Home", "beach.jpg": None}),
    ("Dividi le foto in «Prima» e «Dopo»", "Cantiere", {"IMG_1.jpg": None, "prima facciata.jpg": "Prima", "dopo facciata.jpg": "Dopo"}),
    ("Dividi le foto in Mare 2024 e Montagna 2024", "Foto", {"mare 2024 grotta.jpg": "Mare 2024", "mare 2019.jpg": "?", "montagna.jpg": "?"}),
    ("Separa le foto in Mare, Montagna e Città; i video in Video", "Gita", {"mare.jpg": "Mare", "montagna 3.jpg": "Montagna", "citta notte.png": "Città", "tuffo.mp4": "Video", "IMG_3.jpg": None}),
    # e queste erano gia' giuste, e lo restano
    ("Dividi le foto in Foto, e i PDF in Carte", "Varie", {"IMG_1.jpg": "Foto", "listino.pdf": "Carte", "note.txt": None}),
    ("Dividi: foto in Foto, PDF in Carte e Word in Testi", "Varie", {"IMG_1.jpg": "Foto", "listino.pdf": "Carte", "lettera.docx": "Testi"}),
    ("Metti i verbali in Verbali e delibere e le foto in Foto", "Condominio", {"IMG_1.jpg": "?", "listino.pdf": None}),
    # «gli altri», «le altre», «il resto»: di che cosa? «Le bollette della luce in Luce, le altre in Varie» metteva subito in Varie anche il contratto dell'affitto
    ("Le foto di Anna in Anna, le altre foto in Foto.", "Festa", {"anna torta.jpg": "Anna", "luca.jpg": "?", "listino.pdf": None}),
    ("Le bollette della luce in Luce e le altre in Varie.", "Casa", {"bolletta luce.pdf": "Luce", "bolletta gas.pdf": "?", "contratto affitto.pdf": "?"}),
    ("Dividi le foto in Mare e le altre in Varie", "Foto", {"mare.jpg": "Mare", "IMG_4.jpg": "?", "listino.pdf": "?"}),
    ("Separa le foto in Mare e il resto in Varie", "Foto", {"mare.jpg": "Mare", "IMG_4.jpg": "?"}),
    ("I contratti firmati in Firmati e gli altri in Da firmare.", "Studio", {"contratto Orsini firmato.pdf": "Firmati", "contratto Bassetti.pdf": "?", "fattura.pdf": "?"}),
    ("Le foto in Foto, i PDF in Carte e gli altri in Varie.", "Lana", {"a.jpg": "Foto", "b.pdf": "Carte", "c.txt": "Varie"}),
    ("Le foto in Foto, i PDF in Carte e tutto il resto in Varie.", "Lana", {"a.jpg": "Foto", "b.pdf": "Carte", "c.txt": "Varie"}),
    ("Quelli di Marta in Marta, gli altri in Varie.", "Compiti", {"marta tema.docx": "Marta", "luca tema.docx": "?"}),
    ("Quelli che cominciano per 2025 in Vecchi, gli altri file in Nuovi.", "Bandi", {"2025 bando.pdf": "Vecchi", "bando sport.pdf": "Nuovi"}),
    ("Metti le ricette dolci in Dolci e le altre ricette in Salati.", "Ricette", {"ricetta torta dolce.pdf": "?", "ricetta arrosto.pdf": "?", "spesa.txt": None}),
    ("Put Anna's photos in Anna and the other photos in Photos.", "Party", {"anna cake.jpg": "Anna", "luca.jpg": "?", "price list.pdf": None}),
    ("Put the invoices in Invoices and everything else in Misc.", "Stuff", {"invoice 3.pdf": "Invoices", "beach.jpg": "?", "notes.txt": "?"}),
    ("I PDF in Carte e gli altri documenti in Testi", "Lana", {"a.pdf": "Carte"}),
    ("Le foto in Foto e le altre cose in Varie.", "Lana", {"a.jpg": "Foto", "b.pdf": "Varie"}),
    ("Le foto in Foto, il resto in Varie. La lista dei gomitoli mi serve sempre sotto mano.", "Lana", {"a.jpg": "Foto", "b.pdf": "Varie", "lista gomitoli.txt": "?"}),
    ("Gli spartiti di chitarra in Chitarra, gli altri spartiti in Spartiti, i testi in Testi.", "Musica", {"valzer.mp3": None, "testo inno.docx": "Testi"}),
    ("Le ricevute del 2025 in Ricevute 2025, tutte le altre in Vecchie.", "Spese", {"contratto.pdf": "?"}),
    ("Metti le foto in Foto e i video in Video, gli altri lasciali dove sono.", "Gita", {"a.jpg": "Foto", "b.mp4": "Video", "c.txt": None}),
    ("Dividi le foto in Foto e il resto in Varie", "Gita", {"a.jpg": "Foto", "c.txt": "Varie"}),
    ("Metti le foto in Vacanze e il resto in Varie", "Gita", {"a.jpg": "Vacanze", "c.txt": "Varie"}),
    ("Las fotos en Fotos y las otras cosas en Varios.", "Cosas", {"a.jpg": "Fotos"}),
    ("Die Fotos in Fotos und den Rest in Verschiedenes.", "Zeug", {"a.jpg": "Fotos", "b.pdf": "Verschiedenes"}),
]
for detto, dove, file in INSIEME:
    d = O.dividi(detto, list(file), cartella="Desktop/" + dove)
    va = {f: c for c, ff in d["piano"].items() for f in ff}
    male = {f: (va.get(f), f in d["sicuri"]) for f, c in file.items() if (f in d["sicuri"] if c == "?" else va.get(f) != c or bool(c) and f not in d["sicuri"])}
    ver(not male, f"[{dove}] {detto[:110]}", (male, O.regole(detto)))

# ---- la cartella giusta: «la cartella Lana, sul desktop», e davanti c'e' il Desktop (con un'AI vera si dividevano i file del Desktop, e quando arrivava quella giusta era tardi)
UNCINETTO = "Sul desktop ho la cartella Lana, ci butto di tutto. Metti gli schemi in Schemi e le foto in Foto; la cartella Mercatino non toccarla."
for detto, dove, si in ((UNCINETTO, "Desktop/Lana", True), (UNCINETTO, "Desktop", False), (UNCINETTO, "Desktop/Lana/Mercatino", False), ("Il desktop è un macello: le foto in Foto, i PDF in Carte.", "Desktop", True), ("Sistemami i download: le foto in Foto e i PDF in Carte.", "Download", True),
                        ("Nella cartella delle bollette, sul desktop, metti la luce in Luce e il gas in Gas.", "Desktop", False), ("Nella cartella delle bollette, sul desktop, metti la luce in Luce e il gas in Gas.", "Desktop/Bollette", True),
                        ("Metti le foto in una cartella Foto sul desktop e i PDF in una cartella Carte sul desktop, stanno tutti in Documenti.", "Documenti", True), ("Dividi i file del desktop: foto in Foto, PDF in Carte. La cartella Lavoro non toccarla.", "Desktop", True),
                        ("Put the photos in Photos and the PDFs in Papers, in the Clients folder on my desktop.", "Desktop", False), ("Put the photos in Photos and the PDFs in Papers, in the Clients folder on my desktop.", "Desktop/Clients", True)):
    elenco = f"PC1: {dove} (C:\\\\x): 1 cartelle, 4 file.\n- Mercatino/ (2 file)\n" + "\n".join(f"- {f} — 1 KB, 01/12/2026" for f in ("schema 1.pdf", "gatto.jpg", "listino.pdf", "note.txt"))
    s = {}
    O.sotto_l_elenco(s, detto, elenco, {})
    ver(bool(s.get("in_ordine")) == si and Q.e_questa(detto, dove) == si, f"si divide {dove}? {'si' if si else 'no'}: {detto[:70]}", (bool(s.get("in_ordine")), Q.e_questa(detto, dove)))

# ---- la cartella da non toccare: non ci si mette niente, nemmeno se lo dice l'AI. Una che c'e' gia', nominata per metterci qualcosa, resta buona
ELENCO = "PC1: Desktop/Lana (C:\\\\x\\\\Lana): 2 cartelle, 3 file.\n- Mercatino/ (2 file)\n- Foto/ (1 file)\n" + "\n".join(f"- {f} — 1 KB, 01/12/2026" for f in ("banchetto.pdf", "gatto.jpg", "listino.pdf"))
c = Q.controllate(UNCINETTO, {"banchetto.pdf": "Mercatino", "gatto.jpg": "Foto", "listino.pdf": "Mercatino/Listini"}, ELENCO)
ver(c == {"banchetto.pdf": "?", "gatto.jpg": "Foto", "listino.pdf": "?"}, "in Mercatino non ci va niente", c)
d = Q.domanda(UNCINETTO, "Desktop/Lana", ["banchetto.pdf"], ELENCO)[1]["content"]
ver("CI SONO GIA' LI' DENTRO: Foto\n" in d and "HA NOMINATO L'UTENTE: Schemi, Foto" in d, "e all'AI non si propone nemmeno", d)
ver(D.ferme("Metti le foto nella cartella Mercatino. La cartella Mercatino non toccarla troppo.") == set() and D.ferme(UNCINETTO) == {"mercatino"}, "nominata anche per metterci qualcosa: non e' ferma", D.ferme(UNCINETTO))
# «una per ogni corso, cioe' judo e yoga»: una cartella che non ha detto non vale, nemmeno se il file si chiama cosi'
CORSI = "Nella cartella Palestra mi fai una cartella per ogni corso, cioè judo e yoga? Pilates è finito, mettilo in Corsi finiti."
elenco = "PC1: Desktop/Palestra (C:\\\\x): 0 cartelle, 4 file.\n" + "\n".join(f"- {f} — 1 KB, 01/12/2026" for f in ("judo.pdf", "pilates.pdf", "yoga.pdf", "nuoto.pdf"))
c = Q.controllate(CORSI, {"judo.pdf": "Judo", "pilates.pdf": "Pilates", "yoga.pdf": "yoga", "nuoto.pdf": "Nuoto"}, elenco)
ver(c == {"judo.pdf": "Judo", "pilates.pdf": "?", "yoga.pdf": "Yoga", "nuoto.pdf": "?"} or c == {"judo.pdf": "Judo", "pilates.pdf": "?", "yoga.pdf": "yoga", "nuoto.pdf": "?"}, "solo quelle che ha detto lui", c)
c = Q.controllate("Una cartella per ogni cliente, tipo Verdolini e Orsini.", {"bassetti.pdf": "Bassetti"}, elenco)
ver(c == {"bassetti.pdf": "Bassetti"}, "«tipo Verdolini e Orsini» e' un esempio: Bassetti ha la sua", c)


# ---- quando le due letture non sono d'accordo, la terza domanda ha davanti tutte le cartelle dette dall'utente: con un'AI vera erano «Inglese» e «Universita'», e quella giusta era «Esami dati»
def letture(detto, elenco, *risposte):
    """Le domande fatte, e com'e' finita. risposte: {file: cartella} per ogni domanda."""
    domande, s = [], {}

    async def chiedi(messaggi, gettoni, altra):
        domande.append(messaggi[1]["content"])
        righe = re.findall(r"(?m)^(\d+)\. (.+?\.\w{3,4})(?: \(|$| — )", messaggi[1]["content"].split("I FILE (")[1])
        dice = risposte[min(len(domande), len(risposte)) - 1]
        return "\n".join(f"{n} = {dice.get(f, '?')}" for n, f in righe)

    async def leggi(quali):
        return {}
    O.sotto_l_elenco(s, detto, elenco, {})
    va, no = asyncio.run(Q.dividi(s, detto, elenco, {}, leggi, chiedi))
    return va, no, s["da_dividere"]["sicuri"], domande


STUDIO = "Nella cartella Studio, sul desktop, fai una cartella per ogni cliente. Quelli che non seguo più mettili tutti in Vecchi clienti."
elenco = "PC1: Desktop/Studio (C:\\\\x\\\\Studio): 0 cartelle, 5 file.\n" + "\n".join(f"- {f} — 1 KB, 01/12/2026" for f in ("Bassetti.pdf", "Orsini 2.pdf", "Orsini.pdf", "Verdolini.pdf", "Neri.pdf"))
bene = {"Bassetti.pdf": "Bassetti", "Orsini 2.pdf": "Orsini", "Orsini.pdf": "Orsini", "Verdolini.pdf": "Verdolini"}
va, no, sicuri, domande = letture(STUDIO, elenco, {**bene, "Neri.pdf": "Neri"}, {**bene, "Neri.pdf": "Studio"}, {"Neri.pdf": "Vecchi clienti"})
ver(len(domande) == 3 and "scegli fra: Neri / Vecchi clienti / RESTA" in domande[2], "la terza domanda propone anche quella detta dall'utente", domande[2:][:1])
ver(va.get("Neri.pdf") == "Vecchi clienti" and "Neri.pdf" not in sicuri and set(bene) <= set(sicuri) and not no, "e la risposta vale, ma come consiglio: quella da sola l'app non la sposta", (va, sicuri, no))
va, no, sicuri, domande = letture(STUDIO, elenco, {**bene, "Neri.pdf": "Neri"}, {**bene, "Neri.pdf": "Studio"}, {"Neri.pdf": "Bianchi"})
ver("Neri.pdf" in no and "Neri.pdf" not in va, "una che non c'era fra le scelte non vale", (va, no))

# ---- una richiesta intera, come quella dell'AI vera ma con un altro mestiere: le regole ci sono tutte nelle parole, e si fa senza chiedere niente a nessuno
PALESTRA = ("ho la cartella Palestra sul desktop che è un macello e a gennaio cominciano i corsi. mi fai una cartella per ogni corso che parte adesso, cioè pilates, yoga e nuoto libero, coi suoi file dentro? judo e danza classica sono finiti, "
            "quindi quelli tutti insieme in una cartella Corsi finiti. se però nel nome c'è scritto annullato il file va in una cartella Annullati, di qualunque corso sia. la cartella Fornitori non la toccare. le cartelle nuove falle dentro Palestra")
ROBA = {"pilates orari.pdf": "Pilates", "pilates iscritti.xlsx": "Pilates", "yoga locandina.jpg": "Yoga", "yoga iscritti annullato.xlsx": "Annullati", "nuoto libero tariffe.pdf": "Nuoto libero", "nuoto libero corsie annullato.docx": "Annullati",
        "judo saggio.pdf": "Corsi finiti", "danza classica foto.jpg": "Corsi finiti", "danza classica annullato.txt": "Annullati", "Fornitori/tappeti.pdf": "Fornitori"}


def roba(nome, file):
    pulita()
    d = SC / nome
    for n in file:
        (d / n).parent.mkdir(parents=True, exist_ok=True)
        (d / n).write_text("x", encoding="utf-8")
    return d


def com_e(d):
    return {f.name: (f.parent.name if f.parent != d else "RESTA") for f in d.rglob("*") if f.is_file()}


DOMANDE_AI, vera = [], R.chat_completion


async def con_la_sua(*a, **k):
    finta = R._una_riga

    async def riga(messaggi, *x, **y):
        if "in che cartella va" in messaggi[0]["content"]:
            DOMANDE_AI.append(messaggi[1]["content"])
        return await finta(messaggi, *x, **y)
    R._una_riga = riga
    return await vera(*a, **k)

R.chat_completion = con_la_sua
giuste = {n.split("/")[-1]: c for n, c in ROBA.items()}
d = roba("Palestra", ROBA)
r, volte = jack(PALESTRA, [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Palestra"})], "Fatto: una cartella per ogni corso, i finiti in Corsi finiti e tre in Annullati.")
ver(com_e(d) == giuste and len(volte) <= 4 and not DOMANDE_AI, "ogni file al posto suo, senza domande e senza che l'AI sposti niente (poi racconta, una volta per tappa)", (com_e(d), len(volte), DOMANDE_AI))
# prima guarda il Desktop, come ha fatto quella vera: li' non si tocca niente
d = roba("Palestra", ROBA)
(SC / "judo volantino.pdf").write_text("x", encoding="utf-8")
(SC / "yoga musica.mp3").write_text("x", encoding="utf-8")
(SC / "appunti.txt").write_text("x", encoding="utf-8")
r, volte = jack(PALESTRA, [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop"})], [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Palestra"})], "Fatto.")
ver(com_e(d) == giuste and {f.name for f in SC.iterdir() if f.is_file()} == {"judo volantino.pdf", "yoga musica.mp3", "appunti.txt"}, "i file del Desktop restano sul Desktop", (com_e(d), [f.name for f in SC.iterdir()]))
# «dividi le foto in Belle e Brutte»: quali siano belle non lo dice il nome, e da sola non sposta niente
d = roba("Foto gita", ["IMG_1.jpg", "IMG_2.jpg", "IMG_3.jpg", "IMG_4.jpg"])
r, volte = jack("Nella cartella Foto gita, sul desktop, dividi le foto in Belle e Brutte.", [("pc_file_leggi", {"azione": "elenca", "cartella": "Desktop/Foto gita"})], "Quali sono quelle belle?")
ver(set(com_e(d).values()) == {"RESTA"} and not (d / "Belle e Brutte").exists(), "belle e brutte: non le sposta, e non fa una cartella sola", com_e(d))

# ---- testi enormi
for nome, testo in (("virgole", "le foto in Foto, " * 400), ("e e e", "bollette e " * 600), ("cartelle:", "tre cartelle: a, b, c, " * 280), ("per ogni", "una cartella per ogni cliente " * 200), ("dividi", "dividi le foto in Mare e Montagna, " * 180), ("dividi in", "dividi in " * 700), ("maiuscole", "A" * 6500),
                    ("nomi", "in Aa Bb Cc Dd " * 400), ("spazi", "le bollette" + " " * 6000 + "e il gas in Casa"), ("altre", "le altre in Varie, " * 330), ("altre foto", "le altre foto " * 460), ("aperte", "una cartella per ogni (" * 280), ("cioe", "cioè " * 1300), ("punti", ".in A" * 1300), ("due punti", "in X: " * 1100)):
    t = time.process_time()
    O.regole(testo), O.capite(testo), O.vuole(testo), Q.nomi(testo), C.solo_queste(testo), C.senza_l_elenco(testo), D.ferme(testo), D.ne_nomina_un_altra(testo), O.dividi(testo, ["a.jpg", "bolletta.pdf", "c.txt"], cartella="Desktop/Casa")
    ver(time.process_time() - t < 1.5, f"testo enorme: {nome}", round(time.process_time() - t, 2))

fine()
