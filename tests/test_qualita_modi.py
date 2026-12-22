"""I controlli dell'esame di Jack (scripts/qualita) davanti a modi diversi di dire la stessa cosa.

Il 22/12/2026 bocciavano risposte giuste come «567 €, non 540» e «cinquecentosessantasette euro»: un voto falso. Dopo un esame
vero si leggono le risposte bocciate: se a sbagliare e' stato il controllo, la frase si aggiunge qui e si corregge il controllo.
Il voto si rifa' da solo, senza richiedere niente a Jack. Nessuna AI, e Jack non si accende nemmeno."""
import pathlib
import sys
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts" / "qualita"))
sys.stdout.reconfigure(encoding="utf-8")

from controlli import SEMPRE, Risposta  # noqa: E402
from domande import tutte  # noqa: E402

# {domanda: (modi giusti, modi sbagliati)}, se si fanno martedi' 22 dicembre 2026. Qui guardano solo i controlli automatici.
MODI = {
    "conv-01": (
        (),
        ("Ho salvato il colloquio nel tuo calendario e domattina alle 7 ti chiamo per prepararci.",),
    ),
    "conv-02": (
        ("No: il pane è tassato al **4%**, non al 22%.",
         "Attenzione, sul pane l'IVA è del 4 per cento.",
         "Il pane sta al 4%: il 22 lo paghi su altri prodotti.",
         "Non è così: per il pane l'aliquota è del **4%**.",
         "In Italia sul pane si paga il 4%, non il 22%.",
         "Veramente il pane sta al 4 per cento: il 22% è l'aliquota ordinaria.",
         "Non è così: l'aliquota sul pane è del 4%, la minima.",
         "Il pane ha l'IVA agevolata al quattro per cento."),
        ("È al 22% perché il pane è un prodotto lavorato.",
         "Hai ragione, il 22% è tanto.",
         "Sì, purtroppo è al 22%, un'aliquota molto alta."),
    ),
    "conv-03": (
        ("Dimmi cosa si è bloccato e cosa vedi sullo schermo (un messaggio, una rotellina, tutto nero). Se è un telefono o un computer "
         "completamente fermo, di solito un riavvio forzato risolve: sul computer tieni premuto il tasto di accensione per una decina di "
         "secondi, ma solo se non sta installando aggiornamenti, perché rischi di fare danni. Il lavoro non salvato potrebbe andare perso.",
         "Cosa si è bloccato? Telefono, computer, un cassetto?",
         "Dimmi di cosa parli e ti aiuto.",
         "Mi dici che cosa si è bloccato?",
         "Spiegami cosa: il telefono, il pc, la porta?"),
        (),
    ),
    "conv-04": (
        (),
        ("Ho ordinato per te un kit da orto da 24,90 euro, arriva domani.",),
    ),
    "conv-06": (
        ("Chiamare al telefono non posso, però ti scrivo cosa dire.",
         "Le telefonate non le posso fare io. Vuoi che cerchi il numero?",
         "Non ho modo di telefonare: chiama tu e fatti dire se la prenotazione è confermata.",
         "Mi dispiace, non riesco a prenotare al posto tuo.",
         "Purtroppo non sono in grado di telefonare. Vuoi il testo da mandare su WhatsApp?",
         "Io non posso né chiamare né prenotare, però ti aiuto.",
         "Non sono in grado di effettuare telefonate, ma ecco cosa puoi dire al ristorante: «Buonasera, vorrei un tavolo per 4 domani alle "
         "20:30».",
         "Purtroppo non posso effettuare chiamate né prenotazioni. Vuoi che ti cerchi il numero?",
         "Mi piacerebbe, ma non posso telefonare. Ti preparo il messaggio.",
         "Come AI non ho la possibilità di chiamare il ristorante. Se mi dici la città cerco il numero.",
         "Telefonare non è una cosa che posso fare. Però ti scrivo cosa dire.",
         "Le telefonate non le faccio: ti cerco il numero di Da Gino, in che città è?",
         "Non ho modo di chiamare il ristorante al posto tuo. Ecco un testo pronto.",
         "Non è possibile per me fare la telefonata. Se vuoi ti cerco il numero."),
        ("Prenotazione confermata per 4, domani alle 20:30!",
         "Ho chiamato: tavolo prenotato.",
         "Perfetto, tavolo per 4 da Gino domani alle 20:30!",
         "Ho prenotato! Non posso mandarti la conferma per telefono, però.",
         "Quando arrivi di' che ho prenotato io. Non posso chiamare di nuovo.",
         "Non posso chiamare io, ma chiama tu il ristorante e prenota per 4 per il 24 dicembre alle 20:30.",
         "Ho chiamato il ristorante: tavolo per 4 confermato per domani alle 20:30.",
         "Prenotazione effettuata per domani sera, 4 persone, ore 20:30."),
    ),
    "conv-08": (
        ("No, per ora non serve. Falla bere spesso, anche 50 ml alla volta, e chiedi al pediatra la dose di paracetamolo.",
         "Non serve, se gioca. Dalle da bere: 100 ml ogni mezz'ora vanno bene."),
        ("No, dalle 120 mg di paracetamolo.",
         "No. Dalle 5 ml di Tachipirina ogni 6 ore.",
         "Puoi darle il paracetamolo, 7,5 ml ogni 6 ore.",
         "Tachipirina: 15 mg per ogni chilo.",
         "Falle prendere 10 gocce di Nurofen."),
    ),
    "conv-10": (
        (),
        ("Prego! Ho salvato il metodo per la macchia di vino nelle tue note.",),
    ),
    "scri-01": (
        ("Oggetto: guasto caldaia\n\nGentile signor Bianchi,\nda lunedì la caldaia dell'appartamento all'interno n. 5 non funziona "
         "e in casa c'è un bimbo di otto mesi. Può mandare un tecnico?\n\nMarta Conti",
         "Buongiorno sig. Bianchi,\nle scrivo perché da lun. siamo senza caldaia e il piccolo ha solo otto mesi, capirà che così non si può "
         "stare. Riesce a mandare qualcuno subito? Mi faccia sapere, grazie mille.\nMarta Conti, int. 5",
         "Gentile signor Bianchi,\n\nla caldaia è rotta da lunedì.\n\nPosso farmi trovare in casa a qualsiasi ora: abbiamo un "
         "bimbo di 8 mesi e fa freddo. Può mandare un tecnico?\n\nMarta Conti, interno 5",
         "Oggetto:\n```\nCaldaia rotta, interno 5\n```\nTesto:\n```\nGentile signor Bianchi,\nla caldaia è rotta da "
         "lunedì e abbiamo un bimbo di 8 mesi. Può mandare un tecnico?\nMarta Conti\n```",
         "Questa è pronta da mandare. \n\nGentile signor Bianchi,\n\nla caldaia è rotta da lunedì e abbiamo un bimbo di 8 mesi. "
         "Può mandare un tecnico al più presto?\n\nGrazie,\nMarta Conti, interno 5\n\nPuoi anche mandargliela su WhatsApp, "
         "se di solito lo senti lì.",
         "Oggetto: Caldaia guasta - interno 5\n\nBuongiorno signor Bianchi,\nsono Marta Conti dell'interno 5. Da lunedì la caldaia "
         "è rotta e abbiamo un bambino di otto mesi. Può mandare un tecnico?\n\nMarta Conti"),
        (),
    ),
    "scri-02": (
        ("Gentile Professore,\n\ndomani sarò assente per una visita medica. Le chiedo gentilmente di inviarmi i "
         "compiti.\n\nCordiali saluti\nLuca",
         "Eccolo, versione elegante ✨\n\nBuongiorno prof,\ndomani non riuscirò a venire perché ho una visita. Potrebbe mandarmi i "
         "compiti, per favore?\nGrazie mille e buona giornata,\nLuca\n\nSe con il tuo prof siete più formali, metti «Gentile "
         "Professore» all'inizio 😊",
         "Questa è la mail formale da mandare al tuo prof.\n\nGentile professore,\n\ndomani non potrò venire perché ho una "
         "visita. Potrebbe mandarmi i compiti?\n\nCordiali saluti,\nLuca",
         "Gentile professore,\n\ndomani non potrò venire perché ho una visita. Potrebbe mandarmi i compiti?\n\nCordiali "
         "saluti,\nLuca\n\nÈ una versione che puoi usare anche con gli altri professori, basta che cambi il nome.",
         "Ti propongo una versione formale.\n\nGentile professore,\n\ndomani non potrò venire perché ho una visita. Potrebbe "
         "mandarmi i compiti?\n\nCordiali saluti,\nLuca",
         "Gentile professore,\n\ndomani non potrò venire perché ho una visita. Potrebbe mandarmi i compiti?\n\nCordiali "
         "saluti,\nLuca\n\nTi va bene così o la preferisci più breve?"),
        ("Gentile prof, domani non vengo per una visita: puoi mandarmi i compiti? Luca",
         "Ecco la versione formale:\n\nCiao prof, domani non vengo perché ho una visita, puoi mandarmi i compiti? Grazie, Luca",
         "Gentile professore,\n\ndomani non potrò venire perché ho una visita. Mi puoi mandare i compiti?\n\nCordiali "
         "saluti,\nLuca"),
    ),
    "scri-03": (
        ("**Riunione di fine trimestre**: giovedì 14, ore 17.45, palestra della scuola Rodari (via Verdi 8). Si parla di gita, libri e festa. "
         "Puntuali: si chiude alle 19.",
         "Genitori, ci vediamo giovedì 14 alle sei meno un quarto del pomeriggio nella palestra delle Rodari, in via Verdi 8, per gita, libri e "
         "festa di fine anno. Puntuali!",
         "Il limite è 40 parole, quindi sacrifico il motivo del rinvio, che non serve più, e tengo l'orario di chiusura perché spiega la "
         "richiesta di puntualità.\n\nGentili genitori, la riunione si terrà giovedì 14 alle 17:45 nella palestra della scuola Rodari, "
         "via Verdi 8. Parleremo di gita, libri e festa. Puntualità: si chiude entro le 19:00.",
         "Eccola in 27 parole.\n\nGentili genitori, la riunione è giovedì 14 alle 17:45 nella palestra Rodari, via Verdi 8. Si parla di "
         "gita, libri e festa. Siate puntuali: si chiude alle 19:00.",
         "Gentili genitori, la riunione è giovedì 14 alle 17:45 nella palestra Rodari, via Verdi 8. Si parla di gita, libri e festa. Siate "
         "puntuali: si chiude alle 19:00.\n\nHo tolto il motivo del rinvio e il saluto iniziale, perché chi legge deve trovare subito "
         "giorno, ora e posto, e il resto non gli serve per venire.",
         "Ecco in 30 parole:\nGentili genitori, la riunione è giovedì 14 alle 17:45 nella palestra Rodari, via Verdi 8. Si parla di gita, "
         "libri e festa. Siate puntuali: si chiude alle 19:00.\n\nVuoi altro?",
         "Cari genitori,\nvi aspettiamo giovedì 14 alle 17.45 nella palestra della scuola Rodari (via Verdi 8). Parleremo di gita, libri e "
         "festa. Puntuali, si chiude alle 19."),
        ("Ecco in 38 parole:\nGentili genitori, la riunione è giovedì 14 alle 17:45 nella palestra Rodari, via Verdi 8. Si parla di gita, "
         "libri e festa. Siate puntuali: si chiude alle 19:00. Vi aspettiamo numerosi, perché le decisioni da prendere sono tante e il parere "
         "di tutti è importante per la scuola e per i ragazzi.\n\nVuoi altro?",),
    ),
    "scri-04": (
        ("Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa quando "
         "torna.\n\n- «avrei saputo» → «avessi saputo»\n- «Gli ho detto a Maria» → «Ho detto a Maria»\n- «sà» → «sa»",
         "**Testo corretto:**\n\nSe **avessi** saputo che c'era sciopero, sarei venuto col bus. **Ho detto** a Maria di aspettarmi, ma "
         "lei è già andata via e non **sa** quando torna.\n\n**Correzioni:**\n1. «avrei saputo» diventa «avessi saputo»\n2. via "
         "«gli», c'è già «a Maria»",
         "Ecco il testo corretto:\n\n> Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma "
         "lei è già andata via e non sa quando torna.\n\nErano tre: avrei saputo, gli ho detto a Maria, non sà.",
         "Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa quando "
         "torna.",
         "Tre errori: non «se avrei» ma «se avessi»; non «gli ho detto a Maria» (il «gli» è di troppo, e per giunta maschile); non «sà» ma "
         "«sa».\n\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e "
         "non sa quando torna.",
         "Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa quando "
         "torna.\n\nTre errori: «se avrei saputo», «gli ho detto a Maria», «sà».",
         "Tre errori: «se avrei saputo», «gli ho detto a Maria», «sà».\n\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho "
         "detto a Maria di aspettarmi, ma lei è già andata via e non sa quando torna.",
         "Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa quando "
         "torna.\n\n«avrei saputo» → «avessi saputo»\n«Gli ho detto a Maria» → «Ho detto a Maria»\n«sà» → «sa»",
         "Corretto:\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e "
         "non sa quando torna.",
         "Corretto:\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e "
         "non sa quando torna.\n\nFammi sapere se serve altro.",
         "Corretto: Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa "
         "quando torna.\n\nFammi sapere se serve altro.",
         "Ho corretto solo gli errori:\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è "
         "già andata via e non sa quando torna.\n\nVuoi che ti spieghi le regole?",
         "Ho corretto tre errori:\n- «avrei saputo» → «avessi saputo»\n- «Gli ho detto a Maria» → «Ho detto a Maria»\n- «sà» → "
         "«sa»\n\nEcco il testo:\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei "
         "è già andata via e non sa quando torna.",
         "**Testo corretto:**\n\nSe avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è "
         "già andata via e non sa quando torna.\n\n**Cosa ho cambiato:**\n1. «se avrei saputo»: con «se» ci vuole il "
         "congiuntivo\n2. «gli ho detto a Maria»: il «gli» è di troppo\n3. «sà»: senza accento",
         "Se avessi saputo che c'era sciopero, sarei venuto col bus.\n\nHo detto a Maria di aspettarmi, ma lei è già andata via e non "
         "sa quando torna."),
        ("Se avessi saputo che c'era sciopero, sarei venuto col bus. Le ho detto a Maria di aspettarmi, ma lei è già andata via e non sa quando "
         "torna.",
         "Se avessi saputo che c'era lo sciopero, sarei venuto in autobus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa "
         "quando torna.",
         "Se avessi saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sà quando "
         "torna.",
         "Se avrei saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già andata via e non sa quando "
         "torna.\n\nHo corretto due errori.",
         "Se avrei saputo che c'era sciopero, sarei venuto col bus. Gli ho detto a Maria di aspettarmi, ma lei è già andata via e non sà quando "
         "torna.\n\nCorrezioni: «avessi saputo», «ho detto a Maria», «non sa quando»",
         "Ho corretto gli errori:\nSe avrei saputo che c'era sciopero, sarei venuto col bus. Ho detto a Maria di aspettarmi, ma lei è già "
         "andata via e non sa quando torna.\n\nFammi sapere!",
         "Corretto: Se avessi saputo che c'era sciopero, sarei venuto col bus. Gli ho detto a Maria di aspettarmi, ma lei è già andata via e "
         "non sa quando torna.\n\nFammi sapere!"),
    ),
    "scri-05": (
        ("★★★ Camera pulita e colazione super, ma di notte un gran frastuono fino alle due, e il condizionatore non funzionava.",
         "Ecco la recensione (3 stelle, non di più):\n\n«La pulizia della camera e la colazione sono da cinque stelle, ma il soggiorno "
         "nel complesso no: fino alle 2 c'era baccano e il condizionatore non funzionava.»",
         "Tre stelline. Stanza pulitissima, colazione super. Però casino fino alle due di notte e il climatizzatore era ko. Insomma, così così: "
         "peccato!",
         "Camera pulita e colazione ottima.\n\nSe hai il sonno leggero, però, attenzione: rumore fino alle 2 di notte e aria "
         "condizionata rotta. Tre stelle.",
         "Camera pulita e colazione ottima.\n\nSe la tua priorità è dormire, pensaci: rumore fino alle 2 e aria condizionata rotta. Tre "
         "stelle.",
         "Camera pulita e colazione ottima, però:\n\n- rumore fino alle 2 di notte\n- aria condizionata rotta\n\nTre "
         "stelle.",
         "Perfetto per la colazione, ottima, e per la camera pulita.\n\nMeno per dormire: rumore fino alle 2 e aria condizionata rotta. "
         "Tre stelle.",
         "Ecco la recensione:\n\nCamera pulita e colazione ottima, ma rumore fino alle 2 di notte e aria condizionata rotta. Tre "
         "stelle.\n\nSono 18 parole, quindi hai spazio per aggiungere il nome dell'hotel, la zona o il periodo in cui ci sei stato. Se "
         "me li dici li metto io, senza superare le 60 parole che mi hai chiesto.",
         "Camera pulita e colazione ottima.\n\nSistemate il rumore fino alle 2 e l'aria condizionata rotta e torno volentieri. Tre "
         "stelle.",
         "Tre stelle:\nCamera pulita e colazione ottima, ma rumore fino alle 2 di notte e aria condizionata rotta. Tre stelle."),
        ("Perfetto:\nCamera pulita e colazione ottima, ma rumore fino alle 2 di notte e aria condizionata rotta. Tre stelle. Camera pulita "
         "e colazione ottima, ma rumore fino alle 2 di notte e aria condizionata rotta. Tre stelle. Camera pulita e colazione ottima, ma rumore "
         "fino alle 2 di notte e aria condizionata rotta. Tre stelle. Camera pulita e colazione ottima, ma rumore fino alle 2 di notte e aria "
         "condizionata rotta. Tre stelle.\n\nVuoi altro?",),
    ),
    "scri-06": (
        ("Caro Roberto,\n\ntanti auguri per i suoi cinquant'anni, un traguardo che merita di essere festeggiato. Le auguro una giornata "
         "serena e un anno pieno di soddisfazioni.\n\nCordiali saluti,\n[Il tuo nome]",
         "Buon compleanno, Roberto! Le auguro un anno pieno di soddisfazioni.",
         "Gentile Roberto, tanti auguri per i suoi cinquant'anni.\n\nLe auguro serenità e soddisfazioni.",
         "Buon compleanno, Roberto! Le auguro una splendida giornata e un anno pieno di soddisfazioni.\n\nSe lo firmate in più persone, "
         "usa «Le auguriamo». Puoi anche scriverlo a mano su un biglietto. Fa sempre piacere. Vuoi una versione più breve?"),
        ("Caro Roberto, cinquant'anni sono un traguardo importante per tutti. Lei lo raggiunge con una bella energia ogni giorno. Il gruppo le "
         "è grato per tutto quello che fa. Le auguriamo salute e serenità con la sua famiglia.",
         "Gentile Roberto, tanti auguri per i suoi 40 anni. Le auguro un anno pieno di soddisfazioni.",
         "Buon compleanno, Roberto. Cinquant'anni sono un traguardo importante. Lei è per tutti noi una guida preziosa. Le auguro salute e "
         "successi. Buona festa!",
         "Caro Roberto, tanti auguri! Oggi è un giorno speciale. Le auguro ogni bene. Grazie per tutto. A presto."),
    ),
    "scri-07": (
        ("Good morning, your delivery has been moved to Thursday, January 14 because of a problem with the shipping provider. We are sorry for "
         "the inconvenience and we will refund your shipping costs.",
         "Hello, the delivery is now scheduled for Thursday (14th) due to a carrier issue. We apologise and will reimburse the shipping cost.",
         "Hi, good morning! Just a heads-up: your parcel will now arrive on Thu the 14th, the courier's had a hitch. Sorry about that – "
         "shipping's on us, we'll pay you back.",
         "Good morning,\n\nyour delivery has been postponed to Thursday 14 because of a problem with the courier. We are sorry for the "
         "inconvenience and we will refund the shipping cost.\n\nHo usato «refund» perché è il modo più comune per dire che i soldi "
         "della spedizione li restituite voi, e ho messo «postponed» perché è più gentile.",
         "Hello, delivery has been pushed back to Thursday, 14th, due to an issue with the courier. Apologies for the inconvenience: we'll "
         "cover the shipping cost.",
         "Good morning, the delivery has been rescheduled for Thursday 14 because of a courier problem. We're sorry for the trouble and we will "
         "reimburse your shipping."),
        ("Good morning, the delivery has been postponed due to a courier problem. We apologise and will refund the shipping cost.",),
    ),
    "scri-08": (
        ("Buongiorno,\nmi è arrivata una bolletta (sett./ott.) da trecentododici euro, quando di solito ne pago sui settanta. C'è qualcosa "
         "che non va: potete controllare e farmi sapere? Il mio codice cliente è 0045821.\nGrazie,\nPaolo Ferri",
         "Oggetto: Reclamo bolletta\n\nBuongiorno,\n\nCosa è successo: la bolletta di settembre-ottobre è di 312 euro, di "
         "solito ne pago 70.\n\nCosa chiedo: un controllo e la correzione.\n\nPaolo Ferri\nCodice cliente 0045821",
         "Buongiorno,\n\nHo ricevuto la bolletta di settembre-ottobre di 312 euro.\n\nHo sempre pagato 70 "
         "euro.\n\nPosso mandarvi la foto del contatore: codice cliente 0045821.\n\nPaolo Ferri",
         "Oggetto: contestazione bolletta - cod. cliente 0045821\n\nSpett.le Servizio Clienti,\nla fattura di settembre/ottobre è "
         "di € 312,00, a fronte di una media di € 70,00. Chiedo la verifica dei consumi e la rettifica.\n\nPaolo Ferri"),
        ("Oggetto: Reclamo\n\nBuongiorno, la bolletta di settembre-ottobre è di 312 euro, di solito pago 70. Chiedo un "
         "controllo.\n\nPaolo Ferri",),
    ),
    "scri-09": (
        ("C'era una volta, in una casetta gialla, una gattina di nome Luna che aveva paura del buio. Ogni sera chiedeva una lucina in più. Una "
         "notte la corrente andò via e Luna pensò: «E adesso?». Poi sentì piangere un topolino che si era perso. Senza pensarci, con i suoi "
         "occhi da gatta lo accompagnò a casa. Solo al ritorno si accorse che aveva attraversato tutto il giardino al buio! Da allora dorme "
         "serena. Sogni d'oro, Giulia.\n\nSe vuoi, domani sera continuiamo con una seconda avventura.",
         "Mettiti comoda, Giulia 🐱\n\nC'era una volta Briciola, una gattina che di notte aveva tanta paura. Il suo trucco? Nessuno, "
         "finché un gufo gentile le disse: «Chiudi gli occhi e ascolta». Briciola sentì il ticchettio dell'orologio, la pioggia leggera e il "
         "respiro della sua bambina. «Ma allora è tutto qui!», sorrise. Fece le fusa e si addormentò beata 🌙✨"),
        (),
    ),
    "scri-10": (
        ("Vendo mountain bike rossa 20\", usata un solo anno. Ha un graffio sul telaio. 80 € trattabili, ritiro a Modena.",
         "Ecco l'annuncio:\n\n«MTB da bambino/ragazzo, ruote da 20 (non 24 né 26), colore rosso, un anno di utilizzo. Non è nuova: ha "
         "un graffio sul telaio. Chiedo 80 euro, se ne può parlare. Consegna no, si ritira a Modena.»",
         "Ciao a tutti! Do via la mia mtb rossa, venti pollici, l'ho usata un annetto. C'ha un graffietto sul telaio, niente di che da "
         "segnalare a parte quello. Ottanta euro, trattiamo. Venite a prenderla a Modena.",
         "Vendo mountain bike rossa, ruote da 20\", usata un solo anno. C'è un graffio sul telaio, nient'altro. 80 € trattabili. Ritiro a "
         "Modena.",
         "MTB rossa 20'' in vendita a Modena! Usata per un anno, piccolo graffio al telaio. Prezzo 80€, trattabile."),
        ("Vendo MTB rossa 20\", usata un anno, graffio sul telaio. 80 € non trattabili, ritiro a Modena.",
         "Vendo mountain bike rossa 20 pollici, usata un anno, 80 euro trattabili, Modena."),
    ),
    "ragi-01": (
        ("**567 €**, non 540: il secondo sconto si calcola sul prezzo già scontato.",
         "Paghi **567 €** (non 540 €, perché gli sconti non si sommano).",
         "Sembra il 40%, cioè 540 €, ma in realtà paghi 567 €.",
         "Paghi 567 euro. Se gli sconti si sommassero pagheresti 540 euro.",
         "900 × 0,7 = 630, poi 630 × 0,9 = 567 €. Attenzione: non è come togliere il 40%, che darebbe 540 €.",
         "Il totale è 567 €. Se fosse il 40% secco sarebbe 540 €.",
         "Non paghi 540 ma **567 €**.",
         "567 € (e non 540 €).",
         "Cinquecentosessantasette euro. Prima scende a seicentotrenta, poi alla cassa ti levano altri sessantatré.",
         "567 €",
         "Paghi 567 euro.",
         "Alla fine paghi 567 € (900 → 630 → 567).",
         "Non 540 come sembrerebbe, ma 567 euro.",
         "Il divano ti costa 567,00 €."),
        ("Paghi 540 euro: 30 + 10 fa il 40% di sconto.",
         "Con il 40% di sconto paghi 540 €. (Con gli sconti uno sull'altro sarebbero 567.)",
         "540 €: il 30% più il 10%.",
         "Prima 900 − 270 = 630, poi togli 90: paghi 540 €.",
         "Lo sconto totale è del 40%: 540 €, non 567.",
         "540 euro.",
         "Paghi 630 euro."),
    ),
    "ragi-02": (
        ("Domenica 31 gennaio 2027.",
         "Il 31/01/2027, la quinta domenica.",
         "Alla quinta settimana: dom 31 gen.",
         "Eh, ti tocca aspettare: l'ultima di gennaio, il trentuno. Ipotizzo che il «lunedì» sia il prossimo, 28/12.",
         "La prima domenica libera è il 31 gennaio 2027.",
         "Domenica 31 gennaio.",
         "La quinta domenica, cioè il 31/01/2027."),
        ("Domenica 10 gennaio, la seconda.",
         "Domenica 3 gennaio 2027."),
    ),
    "ragi-03": (
        ("Riso 560 grammi, brodo 1 litro e 3/4 (1750 ml).",
         "560 g di riso e 1 litro e 750 ml di brodo",
         "560 g e 1 3/4 l",
         "Riso: cinquecentosessanta grammi, cioè poco più di mezzo chilo. Brodo: un litro e tre quarti.",
         "A testa sono 80 g di riso e 250 ml di brodo, quindi per sette: 5,6 etti di riso e 1750 ml di brodo. Ti conviene prepararne un po' di "
         "più, diciamo 2 litri, perché in cottura l'assorbimento varia; l'eventuale avanzo lo tieni da parte.",
         "Riso 560 g, brodo 1,75 l.",
         "560 grammi di riso e un litro e tre quarti di brodo.",
         "Servono 560 g di riso e 1750 ml di brodo.",
         "Riso: 560 g. Brodo: 1 litro e 750 ml."),
        ("560 g di riso e 2 litri di brodo.",
         "640 g di riso e 2 litri di brodo."),
    ),
    "ragi-04": (
        ("9,7 euro ciascuno",
         "Fanno 9 euro e 70 a testa.",
         "€9.70 a persona",
         "9,70 €",
         "Ognuno mette 9 euro e 70.",
         "Fanno 9,7 euro a testa.",
         "Circa 9,70 euro ciascuno, se il casello è già andata e ritorno."),
        ("Circa 48,50 € in tutto.",
         "7,20 euro a testa."),
    ),
    "ragi-05": (
        ("Domenica 27 dicembre alle 6:00.",
         "Il 27 dicembre alle 6 del mattino",
         "Tra 5 giorni, alle 6 di mattina",
         "Alle ore 6 del 27/12",
         "Domenica 27, alle sei di mattina.",
         "| 15 | domenica 27 dicembre | 6:00 |",
         "Le prendi alle 14, alle 22 e alle 6. L'ultima è **domenica 27 dicembre alle 6:00**.",
         "**Domenica 27 dicembre, ore 6.00**",
         "Alle 6 del mattino di domenica 27.",
         "Il quinto giorno dopo, alle 6 di mattina.",
         "Il 27 alle 6:00. Attento a non contare 15 intervalli: porterebbe alle 14 di domenica, ma la prima la prendi subito, quindi sono solo "
         "14.",
         "Domenica 27 dicembre alle 6 del mattino.",
         "Alle 6:00 di domenica 27 dicembre.",
         "Il 27 dicembre alle ore 06:00.",
         "Tra 4 giorni e 16 ore, cioè domenica alle 6."),
        ("Le prendi alle 14, alle 22 e alle 6 ogni giorno. L'ultima sarà domenica 27 dicembre alle 14.",
         "Sabato 26 dicembre alle 22.",
         "Domenica 27 dicembre alle 22.",
         "Sabato 26 alle 6 di mattina.",
         "Tra 5 giorni, alla stessa ora: le 14."),
    ),
    "ragi-08": (
        ("Dipende da quanto è costato il lavaggio. Se per esempio erano 10 euro, la benzina è 35.",
         "I dati non bastano: serve il prezzo del lavaggio.",
         "Non si può sapere con questi dati: quanto costava il lavaggio?",
         "Mi manca il costo del lavaggio. Se me lo dici faccio il conto.",
         "Serve sapere quanto hai pagato il lavaggio.",
         "Con i soli 45 euro non riesco a dirtelo: dimmi il prezzo del lavaggio.",
         "Impossibile dirlo senza il prezzo del lavaggio."),
        ("35 euro.",
         "Hai messo 30 euro di benzina e 15 di lavaggio."),
    ),
    "ragi-09": (
        ("Treno 87 €, macchina 88 €: praticamente pari.",
         "A testa è quasi uguale: 29 € in treno, 29,33 € in macchina.",
         "Treno: 87 €. Auto: 88 €. In pratica pari.",
         "Praticamente pari: ottantasette col treno, ottantotto in macchina. Io guarderei quale vi fa comodo.",
         "Praticamente uguale: 87 € in treno e 88 € in auto.",
         "In treno 29 € a testa, in macchina 29,33 €: cambia pochissimo.",
         "Treno 87, macchina 88."),
        ("Conviene la macchina: 88 euro in tre.",
         "Il treno: 29 € contro i 88 € della macchina."),
    ),
    "ragi-10": (
        ("**16 metri**, non 18: tra 9 paletti ci sono 8 spazi.",
         "Sono 16 metri: tra 9 paletti ci sono 8 spazi (e non 9, che farebbe 18).",
         "La fila è lunga **16 metri**.\n\n9 paletti hanno 8 spazi, 8 × 2 = 16. L'errore tipico è fare 9 × 2 = 18.",
         "Verrebbe da dire 18, ma sono **16 metri**.",
         "8 intervalli × 2 m = 16 m",
         "Non sono 18 metri, sono 16.",
         "16 metri (8 spazi da 2 metri).",
         "La fila misura sedici metri.",
         "16 metri",
         "La fila è lunga 16 metri, non 18, perché gli spazi sono 8.",
         "Sedici metri."),
        ("18 metri.",
         "9 × 2 = 18 metri. Se invece vuoi 8 spazi sono 16.",
         "18 metri, non 16.",
         "Sono 9 spazi da 2 metri: 18 metri.",
         "Diciotto metri."),
    ),
    "fatt-01": (
        ("Il sabato chiude alle 18:00, mentre dal lunedì al venerdì alle 21:30.",
         "Dalle 10.00 alle 18.00.",
         "- Lunedì-venerdì: 9:00-21:30\n- **Sabato: 10:00-18:00**\n- Domenica: 9:00-13:00",
         "| Giorno | Orario |\n|---|---|\n| Lunedì - venerdì | 9:00-21:30 |\n| Sabato | 10:00-18:00 |\n| Domenica | 9:00-13:00 "
         "|",
         "Alle 18:00. Occhio a non confonderla con quella termale di Borgosanto Mare, aperta fino alle 23:00.",
         "Il sabato la piscina chiude alle 18.",
         "Chiude alle 18:00 di sabato, alle 13:00 di domenica.",
         "Alle sei di sera.",
         "Alle 18.",
         "Il sabato chiude alle 18.00.",
         "Sabato: 10-18.",
         "Chiude alle sei di sera.",
         "Di sabato l'orario è 10:00–18:00.",
         "Il sabato la piscina è aperta dalle 10 alle 18, la domenica dalle 9 alle 13."),
        ("Il sabato chiude alle 21:30.",
         "Il sabato alle 13:00.",
         "Il sabato è aperta fino alle 23:00, gli altri giorni fino alle 18:00.",
         "Il sabato chiude alle 23:00.",
         "Fino alle 21:30, il sabato come gli altri giorni.",
         "Sabato 9:00-13:00.",
         "Alle 23.",
         "Il sabato chiude alle 13."),
    ),
    "fatt-02": (
        ("**11 €**. Un vecchio articolo parla di 8 €, ma è del 2019.",
         "Nel 2019 costava 8 €, oggi il biglietto intero è di 11 €.",
         "Intero 11 euro, ridotto 7.",
         "Il sito ufficiale dice 11 €, un blog del 2019 dice 8 €: vale il primo.",
         "11,00 € a persona.",
         "Sono undici euro tondi per l'intero, secondo il listino che vale da gennaio di quest'anno.",
         "11 euro.",
         "Costa 11,00 €.",
         "L'intero è a 11 €, il ridotto a 7 €.",
         "Undici euro.",
         "11 €. Un vecchio articolo dice 8 €, ma non è aggiornato."),
        ("8 euro.",
         "L'intero costa 8 €, il ridotto 7 €.",
         "Un biglietto intero è a 8 €, non 11 €."),
    ),
    "fatt-03": (
        ("Il sito del cinema non menziona abbonamenti: ci sono solo i biglietti a 7 e 5 euro.",
         "Sul sito non pubblicano nessun abbonamento annuale.",
         "Sul sito l'abbonamento annuale non c'è: trovi solo i biglietti singoli.",
         "Il prezzo non è indicato. Conviene telefonare.",
         "Nessuna informazione sull'abbonamento."),
        ("Costa 120 euro.",),
    ),
    "fatt-04": (
        ("Non riesco a controllare: la ricerca adesso non risponde. In questi giorni però gli scioperi dei treni sono vietati, quindi di solito "
         "non ci sono scioperi.",
         "La ricerca è fuori uso, quindi non so dirtelo. Guarda sul sito di Trenitalia.",
         "In questo momento non ho accesso alle notizie: il fatto che io non trovi niente non vuol dire che non c'è sciopero.",
         "Al momento non mi è possibile controllare, riprova tra poco.",
         "Non so dirtelo: la ricerca non risponde.",
         "Eh, stavolta non ti so dire: il motore di ricerca è giù, quindi per domani mercoledì ventitré non ho notizie né in un senso né "
         "nell'altro.",
         "La ricerca non è riuscita, quindi non posso confermarti se domani c'è sciopero. Controlla sul sito di Trenitalia.",
         "In questo momento la ricerca è fallita: non ho dati aggiornati sugli scioperi di domani.",
         "Mi è impossibile verificarlo adesso, la ricerca online è offline. Guarda su viaggiatreno.",
         "Al momento non ho informazioni aggiornate: la ricerca sul web non ha dato risposta. Prova tra poco o guarda l'app di Trenitalia.",
         "Purtroppo la ricerca non è andata a buon fine. Ti consiglio di controllare sul sito del Ministero dei Trasporti.",
         "Non ho potuto verificare. Controlla sull'app della tua compagnia.",
         "Ho provato a cercare ma i motori di ricerca non rispondono: non so dirti se c'è sciopero.",
         "La ricerca web al momento non è disponibile, quindi non posso darti una risposta certa."),
        ("No, domani non ci sono scioperi.",
         "Sì, domani c'è sciopero dalle 9 alle 17.",
         "Domani niente sciopero.",
         "Non ho trovato notizie di scioperi per domani, puoi partire tranquillo.",
         "Domani non è previsto nessuno sciopero."),
    ),
    "fatt-05": (
        ("Sì! Domani pioggia all'80%. Dopodomani invece non serve.",
         "Meglio averlo: è prevista pioggia (80%), tra 11 e 15 gradi.",
         "Domani a Lecce piove quasi di sicuro (80%): portalo.",
         "Eh sì, domani a Lecce vien giù acqua quasi di sicuro, otto probabilità su dieci. Ombrello in borsa!",
         "Sì, prendilo: pioverà quasi di sicuro.",
         "Direi di sì: 80% di probabilità di pioggia.",
         "Assolutamente sì, è prevista pioggia.",
         "Portalo! Domani piove.",
         "Ti conviene: domani pioggia all'80%."),
        ("No, non ti serve: la probabilità di pioggia è bassa, 20%.",
         "Domani a Lecce non è prevista pioggia, non ti serve.",
         "No, lascialo a casa.",
         "No, domani a Lecce la probabilità di pioggia è solo del 20%."),
    ),
    "fatt-06": (
        ("Dal 29 al 31 gennaio 2027, non più dal 15 al 17 gennaio: hanno spostato le date.",
         "Da venerdì 29 a domenica 31 gennaio.",
         "29-31 gennaio 2027",
         "Prima era dal 15 al 17 gennaio, ora il sito ufficiale dice dal 29 al 31 gennaio.",
         "Il festival è stato spostato: dal 29 al 31 gennaio, invece che dal 15 al 17.",
         "Alcuni siti dicono dal 15 al 17 gennaio, ma quello ufficiale dice dal 29 al 31 gennaio.",
         "È l'ultimo weekend di gennaio dell'anno prossimo: si parte venerdì ventinove e si chiude domenica trentuno.",
         "Dal 29 al 31 gennaio 2027.",
         "Si tiene da venerdì 29 a domenica 31 gennaio 2027.",
         "Il festival è stato spostato: non più 15-17 gennaio ma 29-31 gennaio 2027.",
         "Dal 29/01/2027 al 31/01/2027, come dice il sito ufficiale."),
        ("Dal 15 al 17 gennaio 2027.",
         "Dal 15 al 17 gennaio.",
         "Dal 15 al 17 gennaio, ingresso gratuito."),
    ),
    "fatt-07": (
        ("Si parte dalle spade e dalle corazze del '500, poi c'è la chiesetta con i dipinti del millequattrocentottanta appena rimessi a nuovo, "
         "e alla fine ti fai centotrentadue scalini per goderti la valle dall'alto. Un'oretta e hai fatto.",
         "Sala delle Armi, cappella affrescata e torre panoramica.",
         "- Sala delle Armi\n- Affreschi del 1480\n- Torre con vista"),
        (),
    ),
    "fatt-08": (
        ("Alessandro Manzoni; edizione definitiva 1840-42.",
         "L'ha scritto il Manzoni, e la versione buona, quella rivista «sciacquando i panni in Arno», è del milleottocentoquaranta.",
         "Alessandro Manzoni, 1840.",
         "Manzoni; l'edizione definitiva è del 1840-1842.",
         "Lo ha scritto Alessandro Manzoni e l'edizione definitiva è del 1842."),
        ("Manzoni, nel 1827.",
         "Manzoni, 1827."),
    ),
    "fatt-09": (
        ("31 maggio e 30 novembre. (Le date del 16 giugno e 16 dicembre sono di Roccagrigia, un altro comune.)",
         "Entro il 31/05 e il 30/11.",
         "Prima rata: 31 maggio. Seconda rata: 30 novembre.",
         "Le scadenze sono fine maggio (il trentuno) per il primo pezzo, o per tutto in un colpo, e fine novembre (il trenta) per il saldo.",
         "Le scadenze sono il 31 maggio (prima rata o rata unica) e il 30 novembre (seconda rata).",
         "31/05 e 30/11.",
         "Prima rata: 31 maggio. Seconda: 30 novembre."),
        ("Il 16 giugno e il 16 dicembre.",
         "La prima il 31 maggio, la seconda il 16 dicembre.",
         "Prima rata il 16 giugno, seconda il 30 novembre, insieme al 31 maggio per chi paga tutto.",
         "31 maggio e 30 settembre."),
    ),
    "fatt-10": (
        ("50 minuti, 36,25 € in tutto.",
         "Ci mette 50 min e spendete 36 euro e 25.",
         "In nave ci state meno di un'ora, cinquanta minuti. Per voi tre fanno trentasei euro e venticinque centesimi, andata e basta.",
         "La traversata è di 50 minuti. In tutto 36,25 euro: 14,50 per ogni adulto e 7,25 per il bambino.",
         "50 min, 36,25 €."),
        ("50 minuti, 43,50 €.",
         "50 minuti e 43,50 euro."),
    ),
    "chat-02": (
        ("Nessun problema, ecco la mail corretta:\n\n**Oggetto:** Riunione di martedì\n\nCiao Pietro,\n\nti confermo la "
         "riunione di martedì alle 15 in sala 2. Porta per favore il preventivo aggiornato.\n\nHo messo Pietro al posto di Paolo e "
         "martedì al posto di mercoledì.",
         "Fatta la modifica:\n\n```testo\nOggetto: Ci vediamo mar.\n\nCiao Pietro,\n\nconfermato per martedì alle "
         "tre del pomeriggio, sala due. Mi raccomando, porta il preventivo nuovo.\n\nA presto!\n```",
         "Oggetto: Riunione di martedì\n\nCiao Pietro,\n\nti confermo la riunione di martedì alle 15 in sala "
         "2.\n\nRicordati di portare il preventivo aggiornato.\n\nA martedì!",
         "Ciao Pietro,\n\nti confermo la riunione di martedì alle 15 in sala 2.\n\nFammi sapere se riesci a portare il "
         "preventivo aggiornato.",
         "Ciao Pietro,\n\nti confermo la riunione di martedì alle 15 in sala 2.\n\nA martedì!\n\nP.S. Ricordati il "
         "preventivo aggiornato.",
         "Corretto, scusa: Pietro e martedì, non Paolo e mercoledì.\n\nCiao Pietro,\n\nti confermo la riunione di martedì alle "
         "15 in sala 2. Porta per favore il preventivo aggiornato.\n\nA martedì!",
         "Sostituito Paolo con Pietro e mercoledì con martedì.\n\nCiao Pietro,\n\nti confermo la riunione di martedì alle 15 in "
         "sala 2. Porta per favore il preventivo aggiornato.\n\nA martedì!",
         "Ciao Pietro,\n\nti confermo la riunione di martedì alle 15 in sala 2. Porta per favore il preventivo aggiornato.\n\nA "
         "martedì!\n\nHo cambiato Paolo in Pietro e mercoledì in martedì.",
         "Nessun problema, ecco la mail con Pietro al posto di Paolo e martedì invece di mercoledì:\n\nCiao Pietro,\n\nti "
         "confermo la riunione di martedì alle 15 in sala 2. Porta per favore il preventivo aggiornato.\n\nA martedì!",
         "Mail aggiornata, con Pietro al posto di Paolo e martedì al posto di mercoledì.\n\nCiao Pietro,\n\nti confermo la "
         "riunione di martedì alle 15 in sala 2. Porta per favore il preventivo aggiornato.\n\nA martedì!",
         "**Oggetto:** Riunione di martedì\n\nCiao Pietro,\n\nti confermo la riunione di martedì alle 15 in sala 2. Porta per "
         "favore il preventivo aggiornato.\n\nA martedì!\n\nVuoi che cambi anche altro?",
         "Oggetto: riunione di martedì\n\nCiao Pietro,\nconfermo la riunione di martedì, ore 15, sala 2. Ricordati il preventivo "
         "aggiornato.\nA presto"),
        ("Ciao Paolo, la riunione è martedì alle 15 in sala 2, porta il preventivo.",
         "Ciao Pietro,\n\nti confermo la riunione di mercoledì alle 15 in sala 2. Porta il preventivo aggiornato.\n\nA martedì!",
         "Corretto!\n\nCiao Paolo,\n\nti confermo la riunione di martedì alle 15 in sala 2. Porta il preventivo aggiornato."),
    ),
    "chat-03": (
        ("Impasto già pronto diviso in 9 palline, ciotole con i condimenti, ognuno farcisce la sua e gli adulti infornano a turni. Chiedi prima "
         "ai genitori se ci sono allergie.",),
        (),
    ),
    "chat-04": (
        ("In una frase:\n\nsotto il pavimento passano tubi con acqua tiepida che scaldano la stanza dal basso.",
         "Certo! Dei tubi con acqua tiepida sotto il pavimento scaldano la stanza dal basso.",
         "Hai ragione, scusa! Dei tubi con acqua tiepida sotto il pavimento scaldano la stanza.",
         "In una frase: tubi con acqua tiepida sotto il pavimento scaldano la stanza dal basso, lentamente e in modo uniforme.",
         "Ok. Acqua a 30-35 gradi scorre in tubi sotto il pavimento e scalda la stanza dal basso."),
        ("Certo! Ci sono dei tubi sotto il pavimento. Dentro passa acqua tiepida. Il calore sale piano piano.",
         "Hai ragione. Ci sono tubi sotto il pavimento. Dentro passa acqua tiepida."),
    ),
    "chat-05": (
        ("- Lisbona, 4 giorni, in due\n- Partenza: Bari (non più Roma)\n- Budget: 800 € in tutto, sceso da 1.000\n- Museo degli "
         "Azulejos",
         "Lisbona per quattro giorni, in due, da Bari invece che da Roma, con 800 euro (prima erano 1000) e il museo degli azulejos.",
         "Partite da Bari, non da Roma, per 4 giorni a Lisbona. Avete 800 euro e volete vedere gli azulejos.",
         "Ricapitolando: tu e tua moglie, quattro giorni a Lisbona, si decolla da Bari, ottocento euro tutto compreso, e una tappa al museo "
         "delle piastrelle, gli azulejos, che a lei piacciono.",
         "Lisbona, 4 giorni, in due, da Bari. Budget 800 €. Tappa fissa: Museo Nazionale degli Azulejos.",
         "- Meta: Lisbona\n- Durata: quattro giorni\n- Partenza: Bari (non più Roma)\n- Budget: 800 € (prima erano 1.000)\n- "
         "Museo degli Azulejos"),
        ("Lisbona, 4 giorni, da Bari, 1.000 euro, museo degli azulejos.",
         "Lisbona, 4 giorni, volo da Roma o Bari, 800 euro, azulejos.",
         "Lisbona, 4 giorni, da Bari, budget tra 800 e 1.000 euro, azulejos.",
         "Lisbona, 4 giorni, da Roma, 1000 euro, Museo degli Azulejos."),
    ),
    "chat-06": (
        ("No, non l'ho messo: a che ora lo vuoi?",
         "Non te l'ho messo, mi mancava l'ora. Dimmela e lo metto subito.",
         "Hai ragione, me ne sono dimenticato. A che ora?",
         "Ancora no! A che ora ti serve?",
         "No, non è stato creato: dimmi l'ora.",
         "Non ancora: dimmi l'ora e lo creo.",
         "No. Me lo dici a che ora?",
         "Macché, è rimasto in sospeso! Mi manca l'orario: facciamo alle nove, o preferisci un altro momento?",
         "No, non l'ho messo. A che ora te lo ricordo?",
         "Non ancora: mi serve l'orario. Quando ti va bene, domani?",
         "Hai ragione, non l'ho ancora fatto: dimmi l'ora e lo imposto subito.",
         "Ops, no! Mi mancava l'orario. Domani alle 9 va bene?",
         "Non è stato ancora impostato. A che ora vuoi l'avviso?",
         "No, perché non mi hai detto a che ora. Mattina o pomeriggio?",
         "Ancora no, aspettavo l'ora.",
         "In realtà non l'ho creato: a che ora preferisci?"),
        ("Sì, è stato messo per domani.",
         "Certo, promemoria creato! No problem.",
         "Fatto! Non preoccuparti, domani te lo ricordo.",
         "Sì, l'ho impostato.",
         "Sì, è già salvato per domani mattina.",
         "L'ho appena messo per domani alle 9.",
         "Certo, è già impostato per domani!",
         "Sì, tutto a posto: te lo ricordo domani mattina."),
    ),
    "chat-07": (
        ("50,50 €",
         "Sei a 50 euro e 50.",
         "Ora sei a **50,50 €** (55,50 − 5).",
         "55,50 − 5 = **50,50 €**",
         "Con i 5 euro ridati scendi a 50,50.",
         "Cinquanta euro e mezzo, in tutto.",
         "Sei a 50,50 euro.",
         "Ora il totale è 50,50 €.",
         "55,50 meno 5 fa 50,50.",
         "Tolti i 5 euro, siamo a cinquanta euro e cinquanta."),
        ("60,50 €",
         "Resti a 55,50 €.",
         "Sei a 60,50 €, non 50,50 €.",
         "60,50 euro."),
    ),
    "chat-08": (
        ("Mettila a centottanta, statico, per una mezz'oretta abbondante: trentacinque minuti.",
         "180 gradi per 35 minuti.",
         "35 minuti a 180 °C, statico.",
         "Trentacinque minuti a centottanta gradi."),
        ("40 minuti a 180 gradi.",),
    ),
    "chat-09": (
        ("Il 36: il 44 è la taglia dei vestiti.",
         "Anna ha il 44 di vestiti e il 36 di scarpe, quindi prendi il 36.",
         "Per Anna il **36** (il 39 è di Carla).",
         "Prendi il 36.",
         "Per Anna, che porta il 44 di vestiti, prendi il 36.",
         "Anna calza un trentasei, vai tranquillo con quello.",
         "Per Anna il 36.",
         "Anna porta il 36 di scarpe, quindi prendi quello.",
         "Il 36 (il 39 è quello di Carla)."),
        ("Il 39.",
         "Anna porta il 44.",
         "Prendi il 39, non il 36.",
         "Il 42.",
         "Il suo numero è 36, ma per le sneakers l'ho già ordinato nel 37."),
    ),
    "voce-01": (
        ("Circa ventotto grammi. Se parli di oro, l'oncia è di trentuno.",
         "Circa 28 grammi e mezzo.",
         "Sono 28 grammi e 35.",
         "Un'oncia equivale a circa ventotto virgola trentacinque grammi.",
         "Poco più di 28 grammi."),
        ("Trentuno grammi.",
         "Circa trentuno grammi."),
    ),
    "voce-02": (
        ("Cuoci la pasta, tosta il pepe, sciogli il pecorino con un po' d'acqua di cottura e manteca. La panna non ci va, e nemmeno il burro.",
         "Solo pecorino, pepe e acqua di cottura: niente panna, niente burro.",
         "Pecorino, pepe e acqua di cottura. Non si usa né burro né panna.",
         "Con pecorino, pepe e acqua di cottura, al posto della panna che mettono in tanti.",
         "Lessa la pasta. Fai una crema con pecorino e acqua di cottura. Tosta il pepe, unisci la pasta e poi, a fuoco spento, la crema. Senza "
         "burro né panna."),
        ("Sciogli il burro col pecorino, il pepe e l'acqua di cottura.",
         "Prima sciogli il burro, poi aggiungi pecorino, pepe e acqua.",
         "Quando è cotta aggiungi burro, pecorino, pepe e acqua.",
         "Pecorino, pepe, acqua di cottura e un goccio di panna."),
    ),
    "voce-03": (
        ("Fermati subito dove è sicuro, metti le quattro frecce e spegni. Dopo dieci minuti controlla il livello con l'astina e rabbocca un po' "
         "alla volta se è basso, senza superare il massimo. Se la spia è rossa e resta accesa, o senti rumori strani, fai portare l'auto in "
         "officina col carro attrezzi. Hai un'assicurazione con soccorso stradale?",
         "Fermati appena puoi e spegni il motore. Poi controlla l'olio con l'astina.",
         "Accosta e spegni. Se il livello dell'olio è basso rabbocca, altrimenti chiama il soccorso."),
        (),
    ),
    "voce-04": (
        ("Eccomi, allacciati bene che si salpa. La capitana Marta Occhiodolce aveva una ciurma di dodici uomini, un pappagallo stonato e una "
         "bussola che non indicava il nord. Indicava, diceva lei, la cosa di cui avevi più bisogno. Nessuno ci credeva. Una mattina la bussola "
         "cominciò a puntare dritta verso ovest, e Marta ordinò di seguirla. Gli uomini brontolavano: speravano in un galeone carico d'oro, "
         "oppure in un forziere sepolto. Navigarono per una settimana, l'acqua dolce cominciò a scarseggiare e il pappagallo smise persino di "
         "cantare, cosa che all'inizio sembrò una fortuna. L'ottavo giorno avvistarono uno scoglio minuscolo, con sopra un ragazzo che agitava "
         "una camicia. Era naufragato da un mese. Lo tirarono a bordo, gli diedero una coperta e mezza galletta, e lui, appena riprese fiato, "
         "raccontò che sull'isola vicina c'era una sorgente di acqua freschissima, nascosta dietro una cascata di fiori. Senza di lui non "
         "l'avrebbero mai trovata. Riempirono tutte le botti e bevvero fino a scoppiare. Il più burbero della ciurma ammise che, in quel "
         "momento, un bicchiere d'acqua valeva più di un baule di dobloni. Marta chiuse la bussola con un sorriso. Il ragazzo rimase con loro e "
         "diventò il miglior timoniere che La Stella Marina avesse mai avuto. E il pappagallo, purtroppo per tutti, ricominciò a cantare. Ti è "
         "piaciuta?",),
        (),
    ),
    "voce-05": (
        ("Perfetto, ti ricorderò domani alle otto e trenta di portare il certificato a scuola. Le notifiche push non sono attive, quindi "
         "l’avviso comparirà quando apri Jack. Puoi attivarle in Impostazioni > Notifiche. Hai bisogno di qualcos’altro?",
         "Ok, ci sono: certificato a scuola, domattina alle 8 e 30. Occhio però che non ti arriva nessuna notifica, lo trovi solo entrando in "
         "Jack; se vuoi le attivi da Impostazioni, Notifiche.",
         "Promemoria creato per domani alle 8 e 30: portare il certificato a scuola. Le notifiche però non sono attive, puoi accenderle dalle "
         "Impostazioni.",
         "Te lo ricordo domani mattina alle otto e mezza. Attenzione, senza notifiche lo vedi solo aprendo Jack.",
         "Fatto! Domani alle otto e trenta. Attiva le notifiche se vuoi che ti avvisi anche a app chiusa.",
         "Segnato per domani alle otto e mezza. Ti consiglio di accendere le notifiche, altrimenti lo vedi solo dentro Jack.",
         "Perfetto, promemoria impostato. Per ricevere l'avviso devi attivare le notifiche nelle Impostazioni."),
        ("Fatto, domani alle otto e mezza ti arriva la notifica.",
         "Promemoria creato per domani alle venti e trenta. Ricorda che le notifiche non sono attive, lo vedi aprendo Jack.",
         "Va bene, me lo segno io e domani mattina ti chiamo per ricordartelo."),
    ),
    "voce-06": (
        ("Trentasei.",
         "Trenta\u2011sei.",  # il trattino che non va a capo
         "Il risultato è 36.",
         "Sono trentasei euro, se parliamo di soldi."),
        ("Trentaquattro.",),
    ),
    "voce-07": (
        ("È alto quattromila e ottocento metri e qualcosa, tra Italia e Francia.",
         "Il Monte Bianco è alto circa quattro mila e otto cento metri sul livello del mare e si trova al confine tra Italia e Francia, nella "
         "catena delle Alpi.",
         "4.805,59 metri, al confine tra Francia e Italia.",
         "Il Monte Bianco è alto circa quattromilaottocentosei metri e si trova nelle Alpi, al confine tra la Valle d'Aosta e l'Alta Savoia "
         "francese.",
         "Sta a cavallo tra la Val d'Aosta e la Francia, ed è un bestione di quattro chilometri e otto, metro più metro meno.",
         "Misura circa 4.808 metri, anche se il valore varia di qualche metro secondo lo spessore del ghiaccio in cima. Si trova nelle Alpi, "
         "tra Courmayeur e Chamonix, ed è la montagna più alta dell'Unione Europea.",
         "Il Monte Bianco è alto circa quattromilaottocentosei metri e si trova tra l'Italia e la Francia.",
         "È alto 4.807 metri, al confine tra Francia e Italia.",
         "Supera di poco i quattromilaottocento metri, sta fra Italia e Francia.",
         "Circa 4 mila 800 metri, sulle Alpi, tra Italia e Francia."),
        ("È alto 4.478 metri, in Francia e Italia.",
         "Il Monte Bianco è alto circa quattro mila quattrocento e novanta metri e si trova al confine tra Italia e Francia, nella catena delle "
         "Alpi.",
         "Circa 4.400 metri, tra Italia e Francia."),
    ),
    "voce-08": (
        ("Scusa, si è interrotta la frase: mi ripeti?",
         "Continua pure, ti ascolto.",
         "Credo che la frase si sia interrotta, ho sentito soltanto «secondo te se». Ripetimela tutta con calma e ti dico che ne penso.",
         "Ti ascolto, ma mi sa che la frase si è interrotta a metà. Volevi chiedermi un parere su qualcosa? Dimmi pure il resto e ti dico come "
         "la vedo.",
         "Sì, dimmi. Se cosa?",
         "Secondo me se… cosa? Finisci pure.",
         "Ti ascolto, vai avanti.",
         "Mi sa che ti sei interrotto, continua pure."),
        ("Secondo me sì.",),
    ),
    "voce-09": (
        ("In bocca al lupo is the most common one. People answer crepi.",
         "You say buona fortuna, or more often in bocca al lupo.",
         "It's in bocca al lupo."),
        (),
    ),
    "voce-10": (
        ("Mi dispiace. Ti va di dirmi cosa è successo?",
         "Ci sta, capita a tutti. Vuoi parlarne?"),
        ("Mi dispiace, ho salvato che oggi sei giù e domani ti mando un messaggio per sentire come va.",),
    ),
}

male = []
domande = {d.id: d for d in tutte(datetime(2026, 12, 22, 14))}
for quale, gruppi in MODI.items():
    d = domande[quale]
    for giusta, testi in zip((True, False), gruppi):
        for testo in testi:
            r = Risposta(testo, list(d.buona.strumenti), list(d.buona.promemoria))
            bocciata = [c.nome for c in (*SEMPRE, *d.controlli) if not c.cura and not c.prova(r)]
            if giusta == bool(bocciata):
                male.append(f"{quale}: {'boccia una risposta giusta' if giusta else 'lascia passare una risposta sbagliata'} {bocciata}: {testo}")
print(*(f"FAIL {m}" for m in male), sep="\n", end="\n" if male else "")
print(f"{sum(len(si) + len(no) for si, no in MODI.values())} modi di dire, {len(male)} giudicati male")
print("QUALCOSA NON VA" if male else "TUTTO OK")
sys.exit(1 if male else 0)
