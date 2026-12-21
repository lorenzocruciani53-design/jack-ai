/* «Novità»: dopo un aggiornamento Jack fa un piccolo giro guidato. Illumina il punto preciso,
   apre quello che c'e' di nuovo e lo spiega. Ogni novità compare UNA volta sola: quelle viste
   sono ricordate sull'account (vale per PC, telefono e sito).
   Mai un giro lungo: al massimo 5 passi, i piu' recenti (le altre si segnano viste). Chi torna dopo una
   settimana e mezza (o entra la prima volta) le vede solo se sono meno di 6, se no niente giro.
   A OGNI MODIFICA CHE SI VEDE: aggiungi un passo con un `id` NUOVO (frasi brevi, parole semplici)
   e togli quelli vecchi. Non riusare un id e non cambiarlo: ricomparirebbe.
   `dove` = cosa illuminare, `apri` = cosa mostrare prima, `chiudi` = come rimetterlo a posto. */
(() => {
  const $ = (s) => document.querySelector(s);
  // Le Impostazioni si aprono per il giro e si richiudono dopo.
  const apriSezione = (id) => () => { $("#btn-impostazioni")?.click(); setTimeout(() => $(`[data-sezione="${id}"]`)?.click(), 60); };
  const chiudiImpostazioni = () => $('[aria-label="Chiudi le impostazioni"]')?.click();
  // Il menu a scomparsa si apre il tempo di indicarne una voce (senza cambiare la scelta salvata).
  let menuAperto = false;
  const apriMenu = () => { const m = $("#sidebar"); if (m?.classList.contains("chiusa")) { m.classList.remove("chiusa"); menuAperto = true; } };
  const chiudiMenu = () => { if (menuAperto) $("#sidebar")?.classList.add("chiusa"); menuAperto = false; };
  const PASSI = [
    { id: "pc-accendi-e-entra", dove: "#form-invio",
      titolo: "Accendi il PC da lontano", testo: "Scrivi «accendi il PC» e Jack accende un tuo computer fisso collegato col cavo di rete: il segnale lo manda un altro tuo PC acceso in casa, e in un paio di minuti è pronto. Un portatile solo Wi-Fi da spento non si accende. Solo su Windows: se accendi «Accesso da lontano» dal menu di Jack vicino all'orologio, quando il PC è alla schermata di accesso o bloccato Jack ti mostra una casella per il PIN. Lo scrivi tu, va solo al PC e non viene salvato." },
    { id: "browser-di-jack", dove: "#form-invio",
      titolo: "Il browser di Jack", testo: "Quando Jack cerca o confronta qualcosa sui siti dal tuo PC, ora usa un browser tutto suo: lavora da dentro la pagina senza muovere il tuo mouse, così intanto puoi continuare a usare il computer. Per più siti insieme apre più finestre affiancate, ognuna con la sua freccia colorata e il suo nome. Si ferma prima di pagare: quel clic lo fai tu. Se un sito ti chiede di entrare col tuo account, fallo tu nella sua finestra la prima volta; poi Jack se lo ricorda." },
    { id: "squadra-di-jack", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "La squadra di Jack", testo: "Per un lavoro che si divide in pezzi, come confrontare più siti o prodotti, Jack chiama più mani che lavorano insieme, una per pezzo: le vedi nel riquadro «Squadra», ognuna col suo colore, e poi Jack mette insieme i risultati. Quante mani dipende dal lavoro: fino a 4 con Plus, 10 con Pro, 20 con Max. Se costa più di 100 crediti, prima te lo chiede." },
    { id: "pc-frecce-e-fai-veloce", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Disegni in Paint: frecce e «fai veloce»", testo: "Quando Jack ricopia una foto in Paint lavora a zone: vedi più frecce, una per ogni parte del disegno, e il numero dipende da quanto è grande il lavoro. Se prendi il mouse le frecce spariscono e resta solo il tuo cursore; lascialo un paio di secondi e ripartono. Se vuoi finire prima, scrivi «fai veloce» in chat mentre disegna: passa al pennello grosso per il resto." },
    { id: "pc-paint-piu-affidabile", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack sul PC: più preciso", testo: "Quando gli chiedi di ricopiare una foto in Paint si mette subito al lavoro, senza chiederti la qualità, e con Paint appena aperto non si ferma più al primo colore. Se chiude una finestra controlla che sia chiusa davvero: se il programma chiede di salvare, te lo dice. Se qualcosa non va prova un'altra strada, e se proprio non ci riesce ti spiega il perché. Nelle risposte non compaiono più nomi di comandi." },
    { id: "gestione-contatore-gratis", dove: '[data-sezione="gestione"]', apri: apriSezione("gestione"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount.amministratore && !document.body.classList.contains("app-code"),
      titolo: "Gestione: Gratis oggi", testo: "Solo per chi gestisce Jack. In Gestione vedi quante persone con Gratis hanno scritto oggi e quante risposte gratuite sono già state usate, servizio per servizio. Se ti avvicini al limite ti arriva un'email, al massimo una al giorno: è il momento di decidere un budget per il Gratis." },
    { id: "gratis-tetto-giorno", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Gratis: messaggi di oggi", testo: "Con Gratis ora c'è anche un tetto di messaggi al giorno, che riparte a mezzanotte: lo vedi qui, sotto l'uso della settimana. Così le risposte gratuite restano veloci per tutti. In più Jack ricorda quali servizi sono pieni o fermi e non perde tempo a chiamarli: quando sono occupati, la risposta arriva prima." },
    { id: "chat-solida-senza-rete", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Chat più solida", testo: "Se manca la rete Jack te lo dice e ti fa riprovare: niente più schermate ferme su «Caricamento…». Se premi Stop, la parte già scritta resta; se Jack non riesce a rispondere vedi subito il perché, e se i servizi sono lenti te lo dice dopo pochi minuti. Una risposta troppo lunga si ferma con un avviso: scrivi «continua» e va avanti. I lavori in sottofondo riprendono da dove erano rimasti." },
    { id: "risposte-piu-ordinate", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Risposte più ordinate", testo: "Gli elenchi hanno i sotto-punti rientrati e il testo barrato si vede barrato. Ai conti semplici Jack risponde subito. Se chiedi dove si trova una cosa, ti indica la sezione giusta delle Impostazioni. «Dimentica…» toglie solo quel ricordo, e se l'indizio è troppo vago non cancella niente. Un link non può più scrivere a Jack al posto tuo: al massimo trovi il testo nella casella, e decidi tu se mandarlo." },
    { id: "mail-e-documenti", dove: "#btn-allega", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Mail e documenti", testo: "Con la posta collegata Jack legge anche i PDF e i documenti allegati a una mail. Un PDF fatto di scansioni o foto lo guarda come immagini invece di darti errore. Un PDF in russo, greco, arabo o cinese te lo prepara in Word, dove le lettere si leggono bene. Per i vecchi .doc, .xls e .ppt ti spiega come salvarli. E prima di creare un documento nel tuo Drive o OneDrive, o una playlist, ti chiede conferma." },
    { id: "voce-e-promemoria-ora-giusta", dove: "#btn-voce", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Voce e promemoria", testo: "Quando tocchi l'altoparlante sotto una risposta, il tasto resta acceso mentre Jack prepara e legge l'audio. Leggere ad alta voce e ascoltarti hanno un tetto al giorno: se finisce, Jack te lo dice e riprende il giorno dopo. Se vivi fuori dall'Italia, i promemoria che si ripetono arrivano sempre alla tua ora, anche quando cambia l'ora legale." },
    { id: "team-ruoli-e-tavoli", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Team: ruoli e Tavoli", testo: "A un Tavolo siedono al massimo 8 persone, così la discussione resta chiara. Chi si occupa solo del pagamento vede il pagamento e i dati dell'azienda, non chat, Bacheca e Tavoli. Un socio non può togliere dal Team chi l'ha creato o chi lo paga. Se il Team è pieno quando accetti, l'invito resta valido. Un preventivo accettato lo riapre solo chi gestisce i preventivi, le fatture vecchie si importano con gli sconti e nel registro resta chi ha tolto un incasso." },
    { id: "jack-code-piu-sicuro", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack Code più sicuro", testo: "Jack non cancella mai tutta la tua cartella utente, nemmeno con «Ignora autorizzazioni». Ti chiede il permesso se un comando può leggere file fuori dalla cartella o file con chiavi e password, e in Auto prima di avviare un programma che ha appena scritto. «Ignora autorizzazioni» vale solo nella sessione in cui la accendi; «Sempre in questa chat» dura 7 giorni e resta anche quando Jack si aggiorna." },
    { id: "pc-collegati-con-conferma", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Collegare un PC, con conferma", testo: "La prima volta che colleghi un computer al tuo account, Jack sul computer te lo chiede con una sua finestrella: rispondi «Sì» lì davanti. Se scolleghi un PC «Per sempre» il suo collegamento smette di valere: per rimetterlo tocca «Collega» da quel PC." },
    { id: "team-persone", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Nel Team entrano le persone", testo: "Da Team › Persone inviti soci o dipendenti con la loro email: l'invito lo vede solo chi entra in Jack con quell'indirizzo, niente link da girare. Ora ci sono anche le fasce da 15 e 50 persone. Nelle fatture trovi la ritenuta per agenti e condomini, la cassa previdenziale, il numero da cui ripartire e il «Rimanda» per quelle scartate dallo SDI. Le scadenze del Team arrivano come notifica." },
    { id: "app-piu-comoda", dove: "#form-invio",
      titolo: "Più comodo, su ogni dispositivo", testo: "Nell'app per Android ora entri anche con Google. In Jack Code il Python parte subito dalla seconda volta e la ricerca dei progetti filtra mentre scrivi. Se chiedi qualcosa al PC mentre è spento, Jack ti avvisa appena si riaccende. Su Windows, dal menu dell'icona di Jack vicino all'orologio ora puoi anche disinstallarlo." },
    { id: "risposte-piu-solide", dove: "#form-invio",
      titolo: "Risposte più solide", testo: "Se premi Stop prima che Jack scriva, la tua domanda resta nella chat e la riprendi quando vuoi. Le chat lunghissime si aprono intere, anche oltre i mille messaggi. Se un servizio è lento o sparisce, Jack passa da solo al successivo invece di farti aspettare, e i lavori in sottofondo ripartono anche dopo un guasto del server." },
    { id: "piani-anno-e-sconti", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Più valore per chi si abbona", testo: "Con Plus, Pro o Max ora anche i messaggi di tutti i giorni e le foto che alleghi li fa il cervello più bravo, non quello del piano Gratis. Puoi pagare ogni anno e avere due mesi in regalo, e se hai un codice sconto lo scrivi nella pagina di pagamento. Su Gratis i lavori in sottofondo vanno uno alla volta e costano 5 crediti." },
    { id: "sicurezza-tentativi", dove: "#form-invio",
      titolo: "Account più protetto", testo: "Dopo 5 PIN o codici sbagliati Jack ti fa aspettare, e ogni volta un po' di più (fino a un giorno): il conto resta anche quando Jack si aggiorna. I PC collegati rinnovano da soli il loro codice; un PC rimasto spento per mesi va ricollegato. Quando qualcuno guarda lo schermo del PC da un altro dispositivo, l'icona di Jack vicino all'orologio ha un punto rosso." },
    { id: "voce-puntini", dove: "#btn-voce", solo: () => !document.body.classList.contains("app-code"),
      titolo: "La voce ha un volto nuovo", testo: "Quando parli con Jack ora c'è una nuvola di puntini che respira: si allarga mentre parli tu, si stringe mentre pensa e ondeggia quando risponde. Ha i colori della voce che hai scelto, e anche le voci da scegliere si presentano così." },
    { id: "app-piu-ordinata", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Piccole cose sistemate", testo: "L'app tiene sul telefono solo l'ultima versione dei suoi file (prima si accumulavano a ogni aggiornamento). Le app che pubblichi hanno l'icona di Jack, e nelle novità le funzioni solo per Windows lo dicono." },
    { id: "privacy-dati-riservati", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "I tuoi dati, più protetti", testo: "Quello che Jack legge dalle app collegate (posta, Drive…) e i dati del Team vanno solo a servizi che non li conservano e non li usano per addestrarsi, anche nei messaggi dopo. «Scarica i miei dati» ora contiene tutto: promemoria, app collegate, dispositivi, piano e Team. I messaggi su sonno e umore partono solo se li accendi tu." },
    { id: "team-fatture-precise", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Fatture del Team più precise", testo: "Le note di credito ora possono essere anche parziali: la fattura resta da incassare per la differenza. La fattura prende la data giusta quando la emetti, il codice destinatario del cliente si controlla prima (7 caratteri) e l'IBAN lo cambiano solo il titolare o i soci." },
    { id: "risposte-piu-leggere", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Più veloce", testo: "Le domande di tutti i giorni partono prima: il ragionamento profondo si accende solo quando serve davvero. Le chat lunghe si riaprono senza sparire e ricomparire, e se i servizi sono tutti pieni, chi ha Plus o più riceve comunque la risposta." },
    { id: "piano-solo-cose-vere", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Il Piano, più chiaro", testo: "In Impostazioni › Piano trovi solo quello che il tuo piano ha davvero oggi. Le foto ritoccate e i disegni per Paint contano come foto normali. E se la prova finisce a metà settimana, l'uso resta nella stessa percentuale: non ti ritrovi bloccato fino a lunedì." },
    { id: "esci-da-tutti-anche-pc", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni,
      titolo: "Account più protetto", testo: "«Esci da tutti gli altri dispositivi» ora stacca anche i PC collegati: per ricollegarli tocca «Collega» su ognuno. Il link che conferma una nuova email non fa più entrare: dopo, accedi tu. Chi entra solo con Google o Apple, per le cose delicate rientra prima." },
    { id: "piani-cosa-ce-in-piu", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Cosa c'è in più in ogni piano", testo: "In Impostazioni › Piano ogni piano ti dice cosa ha in più di quello sotto: quanto uso in più (per esempio 3,7 volte quello di Plus), quante foto e file, e le funzioni nuove come Jack Code." },
    { id: "team-nella-pagina-piano", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack Team tra gli abbonamenti", testo: "In Impostazioni › Piano trovi anche Jack Team con i suoi prezzi: è un abbonamento a parte, per tutto il Team, e non è compreso in Plus, Pro o Max. La sezione Famiglia non c'è più." },
    { id: "team-resoconto", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Il resoconto del mese", testo: "Il primo del mese il Team ha il suo resoconto: fatturato, incassato, quanto è rientrato dopo i solleciti, preventivi accettati, il lavoro nei moduli e le decisioni dei Tavoli. Solo numeri veri; il tempo risparmiato è una stima e lo dice. In Impostazioni, «Esporta tutto» scarica i vostri dati in un archivio." },
    { id: "team-pagamento", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Il pagamento del Team", testo: "Un solo pagamento per tutto il Team: per ora la fascia fino a 5 persone (all'anno, 2 mesi gratis); quelle da 15 e 50 arrivano con gli inviti. Durante la prova si paga solo quando finisce. Il ragionamento profondo si prende da un monte di crediti in comune, con un limite per persona se volete: chi paga riceve un avviso all'80%." },
    { id: "team-tavoli", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "I Tavoli del Team (in arrivo)", testo: "Quando si potranno invitare soci e dipendenti nel Team: un obiettivo («compriamo il furgone nuovo?») e le persone giuste: i vostri Jack ne discutono in sottofondo, ognuno dal punto di vista della sua persona, e voi intervenite quando volete. Poi la sintesi con pro e contro: tra soci si vota, in azienda decide il titolare. Il verbale dà i compiti, con un promemoria a chi li deve fare." },
    { id: "team-chat", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Le chat del Team", testo: "Nel Team c'è la chat: per ora con Jack (scrivi «@Jack» e risponde lui); i gruppi e le chat a due servono quando si potranno invitare le altre persone; «Cosa mi sono perso» riassume quello che non hai letto. Fuori orario i dipendenti non vengono disturbati, salvo i messaggi urgenti del titolare. La Bacheca racconta cosa succede nei moduli." },
    { id: "jack-team", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack Team", testo: "Per chi lavora con soci o dipendenti: un Team con i moduli del vostro mestiere già pronti (tra 57 settori, dagli elettricisti ai ristoranti). Preventivi col vostro logo che il cliente accetta da un link, fatture in PDF col QR del bonifico e il file per la fattura elettronica, e i solleciti pronti da mandare. Il titolare decide chi vede cosa: per esempio, le fatture solo lui. 14 giorni di prova gratuita: si crea da qui." },
    { id: "uso-in-percentuale", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "Il tuo uso, in percentuale", testo: "Niente più numeri di crediti: in Impostazioni › Piano vedi a che punto sei, in percentuale, per queste ore e per la settimana. I piani si confrontano tra loro («3,7 volte l'uso di Plus») e l'uso extra si compra in euro. Come si misura nel dettaglio è nei Termini di servizio." },
    { id: "dipinge-in-paint", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack dipinge in Paint", testo: "Sui PC Windows: manda una foto e scrivi «disegnala in Paint», oppure descrivi cosa vuoi («dipingimi in Paint un faro sul mare in tempesta, a olio»): Jack crea l'opera, te la mostra e la dipinge col mouse in un foglio nuovo di Paint, colore per colore. Ci mette circa dieci minuti: intanto non toccare il mouse (Esc lo ferma). Per foto piene di particolari chiedi «al massimo dettaglio»: ci vuole da mezz'ora a due ore." },
    { id: "casella-pulita", dove: "#form-invio",
      titolo: "Più pulita e più leggibile", testo: "Carattere nuovo e un po' più grande. Nella casella a destra c'è un solo cerchio: a casella vuota parli con Jack, appena scrivi diventa Invia. Le impostazioni del microfono ora stanno nel «+»." },
    { id: "jack-si-fa-vivo", dove: '[data-sezione="notifiche"]', apri: apriSezione("notifiche"), chiudi: chiudiImpostazioni,
      titolo: "Jack si fa vivo da solo", testo: "Ora ogni tanto Jack ti scrive per primo: per un compleanno che si avvicina, per chiederti com'è andata una visita o un esame, se dormi poco da qualche giorno, e la domenica sera con la settimana che arriva. Al massimo una volta al giorno, mai di notte: lo regoli qui." },
    { id: "cinquanta-lingue", dove: '[data-sezione="personalizza"]', apri: apriSezione("personalizza"), chiudi: chiudiImpostazioni,
      titolo: "Jack in 50 lingue", testo: "Jack parla la tua lingua: menu, pulsanti, notifiche e voce, in 50 lingue (anche arabo ed ebraico, da destra a sinistra). La sceglie da solo dal telefono, e la cambi in Personalizzazione › Lingua dell'app." },
    { id: "prezzi-nella-tua-valuta", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "Prezzi nella tua valuta", testo: "Se vivi fuori dall'area euro, sotto ogni piano vedi quanto costa nella tua valuta, al cambio ufficiale di oggi. E la pagina di pagamento parla la tua lingua." },
    { id: "jack-del-tuo-paese", dove: '[data-sezione="personalizza"]', apri: apriSezione("personalizza"), chiudi: chiudiImpostazioni,
      titolo: "Jack del tuo paese", testo: "Jack sa dove vivi (lo capisce dal dispositivo, e lo cambi in Personalizzazione › Paese): tasse, documenti, numeri utili, feste e valuta sono quelli del tuo paese, e usa la tua ora anche se sei all'estero." },
    { id: "prenota-e-scrivi-a-tutti", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack fa le commissioni", testo: "Prova «prenotami un tavolo da Mario per sabato alle 20»: Jack trova il contatto, scrive il messaggio e lo manda per email o WhatsApp, dopo il tuo OK. E con la posta collegata, «scrivi a tutti i genitori che la gita è spostata» manda una mail a testa, col nome di ognuno: vedi l'elenco e confermi una volta sola." },
    { id: "voci-sofia-luca", dove: "#btn-voce", solo: () => !document.body.classList.contains("app-code"),
      titolo: "8 voci nuove, da scegliere a voce", testo: "Sofia, Giulia, Marta, Elena, Luca, Marco, Pietro e Nico: voci naturali, ognuna col suo carattere, e parlano qualsiasi lingua. Nella conversazione a voce tocca il nome in alto: scorri le carte e ognuna si presenta da sola." },
    { id: "menu-piu-corto", dove: "#btn-allega",
      titolo: "Il «+» in ordine", testo: "Il «+» ora è corto e chiaro: Foto e video, File, Scatta una foto, Registra un video." },
    { id: "progetti-in-alto", dove: "#btn-progetti", apri: apriMenu, chiudi: chiudiMenu, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Progetti in alto", testo: "In cima al menu: Nuova chat, Progetti e Cerca, tutti vicini. «Progetti» apre la pagina con tutti i tuoi progetti; quando ne hai, sotto compare anche la sezione Progetti, che si apre e si chiude con la freccia." },
    { id: "chat-piu-comoda-dicembre", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Una chat più comoda", testo: "Sul telefono il tasto Indietro chiude il menu o la finestra aperta, invece di uscire. Il nuovo nome di una chat resta anche se intanto Jack finisce di rispondere. Puoi incollare o trascinare una foto mentre Jack risponde: parte col prossimo messaggio. Il codice lungo scorre senza scatti, e «Cerca» mostra tutte le chat giuste, anche quando una chat ha tanti risultati." },
    { id: "voce-interrompi-e-ehi-jack", dove: "#btn-voce",
      titolo: "La voce, più affidabile", testo: "Se interrompi Jack mentre parla, si ferma davvero e risponde alla tua nuova domanda. «Ehi Jack» manda l'audio solo quando qualcuno parla (il puntino sul pulsante ti dice che ascolta). «Leggi ad alta voce» usa la voce che hai scelto, e quello che avevi scritto nella casella non si perde più." },
    { id: "jack-nella-vita-di-tutti-i-giorni", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack per tutti i giorni", testo: "Prova a dire: «il passaporto è nel secondo cassetto» (anche con la foto) e mesi dopo «dov'è il passaporto?». «Fammi le schede di questi appunti» e poi «interrogami». «Chiamami alle 7»: all'ora giusta ti arriva una notifica come una chiamata, la tocchi e Jack te lo dice a voce. E ogni primo del mese ti arriva il resoconto delle spese." },
    { id: "lavagna-accanto-alla-chat", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "La lavagna", testo: "Quando Jack ti scrive una lettera, un testo lungo o un codice, sotto la risposta c'è l'icona della lavagna: si apre accanto alla chat. Lo correggi a mano, selezioni un pezzo e chiedi «più formale» o «più corto», e Jack cambia solo quello. Poi copi o scarichi." },
    { id: "invita-un-amico", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "Invita un amico", testo: "In Impostazioni › Piano trovi il tuo link: mandalo a un amico. Lui parte con Plus gratis per 7 giorni, e quando si abbona tu ricevi 7 giorni di Plus in più. E ora «100 + 20%» fa 120, come sulla calcolatrice." },
    { id: "gestione-utenti", dove: '[data-sezione="gestione"]', apri: apriSezione("gestione"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount.amministratore,
      titolo: "Gestione: utenti e server", testo: "Solo per chi gestisce Jack. Cerca un utente e aiutalo se non riesce a entrare: link per la password, esci da tutti i dispositivi, togli i due passaggi, sospendi. Ogni azione resta nel suo registro. Qui leggi anche le segnalazioni e vedi quali servizi del server sono spenti e che chiavi mancano." },
    { id: "assistenza-guidata-e-scrivici", dove: '[data-sezione="assistenza"]', apri: apriSezione("assistenza"), chiudi: chiudiImpostazioni,
      titolo: "Un'assistenza che ti segue", testo: "In Assistenza scegli l'argomento e la domanda, senza scrivere niente. Jack controlla anche il tuo account e ti dice se c'è qualcosa da sistemare. Se non trovi la risposta tocca «Altro…» e scrivi con parole tue. Le idee e i problemi in «Scrivici» arrivano a chi sviluppa Jack." },
    { id: "whatsapp-legge-davvero", dove: "#form-invio",
      titolo: "WhatsApp sul PC, senza giri a vuoto", testo: "Jack ora entra in chat e gruppi dalla ricerca (anche il gruppo dove ti scrivi da solo) e quando ti dice cosa ha risposto qualcuno lo legge parola per parola: se non ha ancora risposto te lo dice, non inventa." },
    { id: "pensa-prima-di-rispondere", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack pensa prima di rispondere", testo: "Alle domande vere Jack ora ci pensa un attimo prima di rispondere: cade molto meno nei trabocchetti e nei conti (nelle nostre prove da 26 a 29 giuste su 30). Ai saluti risponde subito, come prima." },
    { id: "guardami-e-rifallo", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Guardami e rifallo", testo: "Sui PC Windows: scrivi «guardami: ti faccio vedere come preparo la fattura» e falla a mano sul PC: Jack fa una foto a ogni clic (non registra i tasti), impara i passi e li salva. Poi basta «rifai la fattura per Rossi» e la fa lui." },
    { id: "app-online-con-un-link", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Un'idea diventa un'app con un link", testo: "Scrivi «fammi un'app per dividere le spese della cena» e Jack la crea e la mette online: ti dà un link che apre chiunque dal telefono, anche senza Jack. Chiedi una modifica e si aggiorna allo stesso link." },
    { id: "avvisami-se-e-buongiorno", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Avvisami se… e il buongiorno", testo: "Scrivi «avvisami se il volo per Londra scende sotto 80 €»: Jack controlla da solo ogni tanto, anche di notte, e ti scrive solo quando succede. Oppure «fammi il buongiorno ogni mattina alle 7»: tempo, impegni e notizie, e «Alexa, chiedi a Jack il buongiorno» te lo legge." },
    { id: "collega-scollega-i-pc", dove: "#code-luogo", solo: () => document.body.classList.contains("app-code") && !document.getElementById("code-luogo")?.hidden,
      titolo: "Collega e scollega i PC con un tocco", testo: "Apri Jack su un computer nuovo e ti chiede «Avviare la connessione?», lì e sul telefono. Da qui apri «I tuoi PC»: scolleghi «Per ora», e lo ricolleghi con un tocco da dove vuoi, oppure «Per sempre»." },
    { id: "code-ricorda-dove-hai-accesso", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Si ricorda dove sei collegato", testo: "Se WhatsApp non è collegato nell'app o in un profilo di Chrome, Jack prova da solo l'altro profilo (o Edge) dove lo usi, e la volta dopo va dritto lì. Ti chiede di collegarti solo se non c'è da nessuna parte." },
    { id: "code-ricontrolla-prima-di-mandare", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Ricontrolla prima di mandare", testo: "Prima di mandare un messaggio Jack ricontrolla: la persona giusta (non il gruppo dove c'è, non un'altra con lo stesso nome), le tue condizioni come «se non gliel'ho già scritto» e il testo. Se hai due Marco ti chiede quale." },
    { id: "si-aggiorna-da-solo-e-mac", dove: "#form-invio",
      titolo: "Si aggiorna da solo, anche sul Mac", testo: "Jack prende le novità da solo, senza reinstallare: se lo tieni aperto si rinnova mentre non lo guardi, e l'app del telefono si aggiorna con un tocco su «Aggiorna». E c'è Jack per Mac: scaricalo da «Scarica l'app» e il Mac si collega a Jack Code come un PC." },
    { id: "connettori-app-collegate", dove: '[data-sezione="connettori"]', apri: apriSezione("connettori"), chiudi: chiudiImpostazioni,
      titolo: "Collega le tue app", testo: "Nuovo in Impostazioni: Connettori. Collega Notion, Todoist, Dropbox, Canva e tante altre app, anche con più account. Poi chiedi «cosa ho da fare oggi?» o «cerca il contratto su Dropbox». Prima di cambiare qualcosa Jack ti chiede sempre." },
    { id: "connettori-icone-categorie-alexa", dove: '[data-sezione="connettori"]', apri: apriSezione("connettori"), chiudi: chiudiImpostazioni,
      titolo: "65 app, con le loro icone", testo: "I Connettori sono divisi per categoria: tocca un'app per vedere cosa sa fare Jack e collegarla. Nuove: Google Attività e Contatti, YouTube, To Do, OneNote, voli con Kiwi.com e hotel con trivago. E presto parlerai con Jack anche dagli Echo: «Alexa, apri Jack»." },
    { id: "allegati-piu-grandi", dove: "#btn-allega", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Allega anche file grandi", testo: "Ora puoi allegare video, documenti e audio più lunghi: Jack li legge per intero e, se dopo gli fai un'altra domanda, li riapre da solo. Quanto puoi allegare col tuo piano lo vedi in Impostazioni › Piano." },
    { id: "codice-via-email", dove: '[data-sezione="account"]', apri: apriSezione("account"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount?.email,
      titolo: "Un codice per le cose importanti", testo: "Per cambiare password o email, scegliere un PIN nuovo o eliminare l'account ti mandiamo un codice per email. E se qualcuno entra da un dispositivo nuovo, te lo diciamo subito." },
    { id: "recesso-14-giorni", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount?.pagamenti?.attivi && !statoAccount.amministratore,
      titolo: "Ripensarci entro 14 giorni", testo: "Dopo un acquisto qui compare «Recedi dal contratto qui»: entro 14 giorni chiudi e ti rimborsiamo quello che non hai usato. Prima di pagare ti chiediamo una conferma." },
    { id: "chat-lunghe-riassunto", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Le chat lunghe non perdono il filo", testo: "Quando una chat diventa molto lunga, Jack ne ricorda l'inizio con un riassunto: le tue richieste restano parola per parola, le sue risposte in breve. Se gli manca un dettaglio, te lo chiede invece di inventarlo." },
    { id: "abbonarsi-durante-la-prova", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount?.pagamenti?.plus_paghi_dal,
      titolo: "Abbonati senza perdere la prova", testo: "Se ti abboni a Plus mentre lo stai provando, paghi solo quando la prova finisce: i giorni gratis restano tuoi. E se disdici prima, non paghi niente." },
    // Solo quando i pagamenti sono accesi sul server: prima la pagina dice ancora «In arrivo».
    { id: "abbonamenti-e-ricarica", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount?.pagamenti?.attivi && !statoAccount.amministratore,
      titolo: "Abbonamenti e ricarica automatica", testo: "Qui ti abboni a Plus, Pro o Max: si rinnova da solo ogni mese e lo disdici con un clic. L'uso extra lo compri in euro, della cifra che vuoi, e con la ricarica automatica arriva da solo quando stai per finirlo, mai oltre il massimo che scegli tu." },
    { id: "code-trova-le-app", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack trova le tue app", testo: "Dici «vai su WhatsApp» e fa come faresti tu: usa quello già aperto, se no apre l'app e, se lì non hai fatto l'accesso, va su WhatsApp Web nell'account di Chrome dove lo usi. Dopo ogni passo vede subito cosa c'è sullo schermo: è molto più veloce." },
    { id: "code-usa-il-pc-bene", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack usa il PC per bene", testo: "Usa le finestre già aperte, il tuo profilo di Chrome e i pulsanti veri dei programmi: è molto più veloce e preciso. Prima di mandare un messaggio a qualcuno ti mostra a chi e cosa, parte solo se premi «Manda», e poi controlla che sia arrivato. I programmi li prova davvero prima di dirti che funzionano." },
    { id: "code-modalita-permessi", dove: ".code-modo", solo: () => !!document.querySelector(".code-modo")?.offsetParent,
      titolo: "Decidi tu cosa fa Jack da solo", testo: "Qui scegli la modalità: Auto, Manuale, Accetta modifiche, Pianificazione o Ignora autorizzazioni. Jack ti chiede il permesso solo quando serve, e i comandi pericolosi li vedi sempre in rosso. Al computer la cambi anche con Maiusc+Tab." },
    { id: "code-pieno-controllo-pc", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack comanda i tuoi PC", testo: "Jack sa quali PC sono collegati e li usa dalla chat: «alza il volume», «apri Excel sul PC2» (la luminosità solo su Windows). Quando usa lo schermo, in alto si apre una tendina col PC in diretta: la pieghi, la ingrandisci o la chiudi." },
    { id: "editor-piu-bello", dove: "#btn-editor-code", solo: () => !!document.getElementById("btn-editor-code")?.offsetParent,
      titolo: "Editor rinnovato", testo: "Ogni tipo di file ha il suo colore, le schede e «Esegui» sono più vivi, e gli avvisi sono finestre di Jack, non più quelle grigie del sistema." },
    { id: "foto-per-ogni-piano", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "Foto per ogni piano", testo: "Jack crea di nuovo le foto: con Gratis 20 al giorno, con Plus 100, e più il piano è alto più sono belle. Qui vedi quante te ne restano." },
    { id: "plus-gratis-7-giorni", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "7 giorni di Plus gratis", testo: "Ogni account ha 7 giorni di Plus gratis, che partono da soli: Jack Code compreso, senza carta. Qui vedi quanti giorni restano. Alla fine scegli tu: ti abboni o resti su Gratis." },
    { id: "code-senza-cartella", dove: "#code-luogo", solo: () => document.body.classList.contains("app-code") && !document.getElementById("code-luogo")?.hidden,
      titolo: "Scrivi e invia, senza cartelle", testo: "In Jack Code la cartella ora è facoltativa: di base «Nessuna cartella» e Jack tiene i file in uno spazio suo. Nel menu trovi le sessioni, le tue cartelle e i Progetti. Al computer «Editor» c'è sempre e mostra solo i file della sessione, non le cartelle del PC." },
    { id: "pc-senza-codici", dove: "#cambia-app", apri: apriMenu, chiudi: chiudiMenu, solo: () => !document.getElementById("cambia-app")?.hidden,
      titolo: "PC e telefono, senza codici", testo: "Apri Jack sul computer con lo stesso account del telefono: si collegano da soli, niente codici, e il PC resta raggiungibile anche con Jack chiuso. Editor e anteprima stanno solo sul computer; sul telefono e sul tablet Jack Code è la chat." },
    { id: "piu-fluido-ovunque", dove: "#form-invio",
      titolo: "Più fluido", testo: "Le chat lunghe si aprono subito, senza ridisegnarsi due volte, e sul telefono il menu scorre liscio." },
    { id: "editor-code", dove: "#btn-editor-code", solo: () => !!document.getElementById("btn-editor-code")?.offsetParent,
      titolo: "L'editor, accanto alla chat", testo: "Al computer, dentro una sessione, «Editor» apre i file della cartella come in Visual Studio Code: schede, colori del codice e terminale. «Esegui» avvia il programma, Ctrl+S salva. Se chiedi «creami un programma e mostramelo», Jack lo apre da solo." },
    { id: "niente-trabocchetti", dove: "#input-messaggio", titolo: "Jack non cade nei trabocchetti",
      testo: "Indovinelli, conti travestiti da domande facili, «ci vado a piedi o in macchina?»: ora Jack se ne accorge da solo. Vedi «Ci penso meglio…», ragiona con calma e un secondo modello ricontrolla. Alle domande semplici risponde veloce come prima." },
    { id: "veloce-anche-nelle-ore-piene", dove: "#input-messaggio", titolo: "Veloce anche nelle ore piene",
      testo: "Quando il servizio principale è pieno, Jack usa una copia dello stesso modello: la risposta comincia ad arrivare in meno di un secondo, come sempre. E i conti sulle lettere li fa giusti (le «r» di Ferrari sono 3)." },
    { id: "app-logo-nuovo", dove: ".sidebar-riga-alta .marchio", apri: apriMenu, chiudi: chiudiMenu,
      solo: () => !!(window.Capacitor?.isNativePlatform?.() || window.pywebview),
      titolo: "Logo nuovo anche nell'app", testo: "Se sulla schermata Home vedi ancora il logo vecchio, Jack te lo dice e ti fa scaricare l'app nuova. Jack per Windows da ora si aggiorna da solo." },
    { id: "ogni-schermo", dove: "#form-invio",
      titolo: "Fatto per ogni schermo", testo: "Jack si adatta ai telefoni piccoli e grandi, agli iPhone col notch, ai pieghevoli e agli schermi doppi come il Surface Duo: niente pezzi tagliati o fuori posto." },
    { id: "jack-code-app", dove: "#cambia-app", apri: apriMenu, chiudi: chiudiMenu, solo: () => !document.getElementById("cambia-app")?.hidden,
      titolo: "Jack Code è un'app a parte", testo: "Qui passi da Chat a Code. In Code scegli il PC e la cartella: Jack lavora sui file veri, anche dal telefono e su più PC, e accanto vedi l'anteprima dei siti che costruisce e le modifiche riga per riga." },
    { id: "menu-bloccati-sopra", dove: "#elenco-conversazioni", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Menu riordinato", testo: "Sotto Cerca ora trovi subito le chat e i progetti bloccati, poi i Progetti e infine le Chat, divise per giorno." },
    { id: "logo-orbita", dove: ".logo-jack-piccolo", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Logo nuovo", testo: "Jack ha un logo nuovo: l'atomo ridotto all'essenziale, con due orbite e un elettrone. Lo trovi qui, sull'icona dell'app e nella scheda del browser." },
    { id: "scarica-app", dove: "#btn-utente", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Jack come app", testo: "Dal menu del tuo account, «Scarica l'app»: per Windows c'è un programma vero, per Android l'app da installare, e per iPhone, iPad e Mac i passi per averlo come app. La pagina capisce da sola che dispositivo usi." },
    { id: "azioni-messaggi", dove: "#messaggi",
      titolo: "Messaggi più puliti", testo: "Sotto ogni messaggio ora ci sono solo icone, con il nome che compare passandoci sopra: Copia diventa una spunta verde quando hai copiato. Anche le risposte di Jack hanno l'ora." },
    { id: "voce-rinnovata", dove: "#btn-voce",
      titolo: "La voce, rifatta", testo: "Parla in qualsiasi lingua: Jack la capisce da solo e ti risponde con un ritmo naturale. Le voci hanno nomi chiari («Italiana femminile», «Italiana maschile»), mentre parli vedi le tue parole e poi la frase che Jack sta dicendo. In Impostazioni > Voce «Interrompimi parlando» e «Ehi Jack» ora funzionano anche nell'app del PC." },
    { id: "memoria-automatica", dove: '[data-sezione="memoria"]', apri: apriSezione("memoria"), chiudi: chiudiImpostazioni,
      titolo: "Jack si ricorda da solo", testo: "Quando gli racconti qualcosa di importante su di te, Jack se lo segna senza chiedertelo. In Memoria trovi i ricordi divisi per categoria: tocca per correggerli, la × per farglieli dimenticare." },
    { id: "impostazioni-nuove", dove: '[data-sezione="account"]', apri: apriSezione("account"), chiudi: chiudiImpostazioni,
      titolo: "Impostazioni rinnovate", testo: "In Account trovi tutto a colpo d'occhio, anche l'utilizzo: passa sopra un giorno del grafico per vedere cosa hai fatto. Il tema si sceglie da tre anteprime, la lingua da una tendina con «Automatica», e «Riconfigura Jack» rifà i primi passi." },
    { id: "barra-per-giorno", dove: "#elenco-conversazioni", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Chat divise per giorno", testo: "Nel menu le chat sono raggruppate in Oggi, Ieri, Ultimi 7 giorni e così via. I progetti stanno sotto, in una sezione che apri e chiudi toccando il titolo." },
    { id: "invio-piu-comodo-touch", dove: "#btn-invia", titolo: "Invia con un tocco",
      testo: "Sui dispositivi touch il pulsante Invia è più grande, così è più facile toccarlo." },
    { id: "impostazioni-complete", dove: '[data-sezione="personalizza"]', apri: apriSezione("personalizza"), chiudi: chiudiImpostazioni,
      titolo: "Impostazioni complete", testo: "Ora scegli la lingua delle risposte, correggi un ricordo toccandolo, vedi e cancelli i promemoria in Notifiche e ci mandi una segnalazione da Assistenza." },
    { id: "impostazioni-chat", dove: '[data-sezione="chat"]', apri: apriSezione("chat"), chiudi: chiudiImpostazioni,
      titolo: "Archivio e link condivisi", testo: "Nella nuova sezione Chat ritrovi le chat archiviate e, se ne hai, i link che hai condiviso, da copiare o revocare. In Memoria ora puoi anche aggiungere un ricordo a mano." },
    { id: "privacy-e-termini", dove: '[data-sezione="assistenza"]', apri: apriSezione("assistenza"), chiudi: chiudiImpostazioni,
      titolo: "Privacy e termini", testo: "In Assistenza trovi l'informativa privacy e i termini di servizio: quali dati usa Jack, a chi li manda e i tuoi diritti." },
    { id: "rifiniture-gemini", dove: "#form-invio", titolo: "Interfaccia rifinita",
      testo: "Anteprima di Jack Code come un foglio staccato, casella più morbida, pulsanti più comodi da toccare sul telefono e che rispondono al tocco." },
    { id: "nuova-chat-minimale", dove: "#form-invio", titolo: "Una pagina pulita",
      testo: "Appena apri una chat nuova trovi solo il saluto e la casella per scrivere." },
    { id: "foto-e-suggerimenti", dove: "#form-invio", titolo: "Foto e testo, in ordine",
      testo: "Quando mandi una foto con un messaggio, il testo ora sta sotto la foto." },
    { id: "ogni-angolo-rifinito", dove: '[data-sezione="voce"]', apri: apriSezione("voce"), chiudi: chiudiImpostazioni,
      titolo: "Rifinito angolo per angolo", testo: "Le voci ora stanno su due colonne, l'utilizzo si legge in tre numeri, il menu «+» si apre accanto al pulsante e la pagina d'accesso è più pulita." },
    { id: "grafica-pulita", dove: '[data-sezione="aspetto"]', apri: apriSezione("aspetto"), chiudi: chiudiImpostazioni,
      titolo: "Jack, tutto nuovo", testo: "Grafica pulita e leggera: niente più luci e sfumature. In Aspetto scegli Chiaro, Scuro o Automatico, il colore dell'app e quello dei messaggi che mandi." },
    { id: "impostazioni-da-zero", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni,
      titolo: "Impostazioni più semplici", testo: "Ogni cosa al suo posto: la Voce ha la sua sezione, e sicurezza, dispositivi collegati e i tuoi dati stanno insieme in Privacy e sicurezza." },

    { id: "email-confermata", dove: '[data-sezione="account"]', apri: apriSezione("account"), chiudi: chiudiImpostazioni,
      titolo: "La tua email, confermata", testo: "Ora entri in Jack con la tua email. Se la cambi in Impostazioni ti arriva un link al nuovo indirizzo: l'email cambia solo quando lo apri, così nessuno può prendersi il tuo account per sbaglio." },
    { id: "pensa-e-ricorda", dove: "#input-messaggio", titolo: "Jack pensa prima di rispondere, e ricorda meglio",
      testo: "Sulle domande difficili ora Jack ci pensa su prima di scrivere (vedi «Ci penso su…»), sempre gratis. Sui conti e sulle scelte un secondo modello risolve lo stesso problema per conto suo e alla fine le due soluzioni si confrontano: se non coincidono, Jack ricontrolla. E ritrova le chat passate per significato: se chiedi dell'abbonamento in palestra, si ricorda di quando gli hai detto che ti eri iscritto al fitness." },
    { id: "ragiona-meglio", dove: "#input-messaggio", titolo: "Jack ragiona meglio",
      testo: "Sulle domande difficili (decisioni, conti, confronti) Jack ora controlla i fatti e fa i conti con gli strumenti invece di andare a memoria, e prima di risponderti un secondo modello rilegge la risposta. Se un passo va storto cerca un'altra strada da solo: lo vedi nel «Ragionamento» sopra la risposta." },
    { id: "lavori-in-sottofondo", dove: "#input-messaggio", titolo: "Lavori lunghi in sottofondo",
      testo: "Chiedi qualcosa di grosso, per esempio «fammi in sottofondo una ricerca completa sulle auto elettriche»: Jack ci lavora da solo, anche più cose insieme, e intanto puoi scrivergli d'altro. In alto vedi «Jack sta lavorando»: toccalo per seguire i passi o fermarlo. Quando finisce trovi il risultato nella chat e ti arriva una notifica." },
    { id: "vocali-nuovi", dove: "#btn-mic", titolo: "Il microfono, rifatto",
      testo: "Mentre parli il testo si scrive da solo, con l'onda della tua voce e il tempo. Puoi annullare, tenere il testo o inviarlo subito. Con la freccetta accanto scegli il microfono, la lingua, «tieni premuto per registrare» e «invia appena finisco»." },
    { id: "pulizia-menu-e-messaggi", dove: "#form-invio", titolo: "Più pulito",
      testo: "Passa il mouse su un tuo messaggio: vedi quando l'hai scritto e i tasti Modifica, Copia e Reinvia (sul telefono basta un tocco). Il menu chiuso ora sparisce del tutto: avvicinati al bordo sinistro e ricompare." },
    { id: "cerca-nel-browser", dove: "#form-invio", titolo: "Cerca come si deve",
      testo: "Jack legge più fonti tutte insieme, parte dal sito ufficiale e ti dice da dove viene la risposta; se le cifre non coincidono te lo dice." },
    { id: "fotocamera-e-modifica", dove: "#btn-allega", titolo: "Scatta e registra da qui",
      testo: "Nel «+» ora ci sono «Scatta una foto» e «Registra un video». Rifatti anche l'invio e la modifica dei messaggi." },
    { id: "tante-foto", dove: "#btn-allega", titolo: "Tante foto insieme, senza blocchi",
      testo: "Puoi allegarne anche decine: si alleggeriscono da sole, Jack le guarda numerate e il messaggio resta nella chat anche se la risposta tarda." },
    { id: "file-e-orari", dove: "#input-messaggio",
      titolo: "PowerPoint e lavori a orario", testo: "Prova: «fammi un PowerPoint sul mare» oppure «ogni mattina alle 8 preparami le notizie». Lo trovi pronto." },
    { id: "due-passaggi", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni,
      titolo: "Accesso in due passaggi", testo: "Se vuoi, oltre alla password Jack chiede il codice del telefono. Le password nuove hanno almeno 8 caratteri." },
    { id: "voce-mani-libere", dove: '[data-sezione="voce"]', apri: apriSezione("voce"), chiudi: chiudiImpostazioni,
      titolo: "A voce senza toccare", testo: "Qui puoi accendere «Interrompimi parlando» e, sul computer, «Ehi Jack». Sono spenti finché non li accendi." },
    { id: "risposta-pronta", dove: "#btn-utente", apri: apriMenu, chiudi: chiudiMenu,
      titolo: "Ti avvisa lui", testo: "Se chiudi Jack mentre risponde, con le notifiche attive ti avvisa quando ha finito. E in alto ti dice se manca la rete." },
    { id: "file-da-scaricare", dove: "#input-messaggio",
      titolo: "Word, Excel e PDF", testo: "Prova: «fammi un PDF con la lettera per il condominio» o «un Excel delle spese del mese». Sotto la risposta trovi il pulsante per scaricarlo." },
    { id: "copia-settimanale", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni,
      titolo: "I tuoi dati, al sicuro", testo: "In Privacy e sicurezza puoi ricevere ogni settimana, per email, una copia dei tuoi dati." },
    { id: "modifica-foto", dove: "#btn-allega",
      titolo: "Modifica le tue foto", testo: "Manda una foto e scrivi «togli il sole e metti un arcobaleno» o «sfondo al mare»: Jack cambia solo quello. Poi puoi chiedere altre modifiche." },
    { id: "registro", dove: "#input-messaggio",
      titolo: "Il tuo registro", testo: "Di' «ho speso 30 euro di benzina» o «oggi 5 km di corsa», anche con la foto di uno scontrino: Jack lo segna. Poi chiedi «quanto ho speso questo mese?»." },
    { id: "app-vera-android", dove: "#input-messaggio",
      titolo: "Jack come app vera", testo: "Su Android, se le notifiche dell'icona di Jack erano grigie: toglila e reinstalla Jack da Chrome (⋮ › Installa app). Ora diventa un'app vera, con le sue notifiche. E si apre anche senza rete." },
    { id: "avviso-ia", dove: "#input-messaggio",
      titolo: "Jack può sbagliare", testo: "Sotto la casella ora c'è un promemoria: Jack è un'intelligenza artificiale e a volte sbaglia. Prima di mandare preventivi, fatture o cose importanti, dai sempre un'occhiata." },
    { id: "team-posto-potenziato", dove: '[data-sezione="team"]', apri: apriSezione("team"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Posto potenziato nel Team", testo: "Chi nel Team usa Jack tutto il giorno può avere un posto potenziato: 49 € al mese in più, 2,5 volte l'uso di Plus tutto suo. Gli altri usano la scorta comune, al massimo un quarto a testa (il titolare lo cambia). Lo trovi in Team › Impostazioni › Pagamento." },
    { id: "foto-piu-belle", dove: "#input-messaggio",
      titolo: "Foto più belle", testo: "Le foto che chiedi a Jack ora sono più belle, e restano gratis: prova con «fammi una foto di…»." },
  ];
  const CHIAVE = "jack_novita_viste";
  const viste = new Set();
  try {
    JSON.parse(localStorage.getItem(CHIAVE) || "[]").forEach((id) => viste.add(id));
    // Il modo vecchio di ricordarle (un solo codice per tutto il giro).
    const vecchio = localStorage.getItem("jack_novita_vista") || "";
    if (vecchio === "2026-12-13-l") viste.add("pc-pronto");
    if (/^2026-12-13-[hil]$/.test(vecchio)) ["voce-veloce", "dettatura-casella"].forEach((id) => viste.add(id));
  } catch {}
  let daVedere = [];

  // Segnate appena il giro compare: chiudere Jack a meta' non lo fa tornare.
  function segna(ids) {
    ids.forEach((id) => viste.add(id));
    try { localStorage.setItem(CHIAVE, JSON.stringify([...viste])); } catch {}
    fetch("/api/novita", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ viste: [...viste] }) }).catch(() => {});
  }

  // Si vede davvero: ha una misura, sta nello schermo, non e' nascosto e niente gli sta sopra
  // (sul telefono le Impostazioni aprono la pagina sopra l'elenco delle sezioni).
  const visibile = (el) => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0 && r.right > 0 && r.left < innerWidth && r.bottom > 0 && r.top < innerHeight)) return false;
    if (getComputedStyle(el).visibility === "hidden") return false;
    const x = Math.min(Math.max(r.left + r.width / 2, 0), innerWidth - 1);
    const y = Math.min(Math.max(r.top + r.height / 2, 0), innerHeight - 1);
    const sopra = document.elementsFromPoint(x, y).find((e) => !e.closest(".novita"));
    return !sopra || el.contains(sopra) || sopra.contains(el);
  };
  // Il punto da illuminare: quello del passo; nelle Impostazioni del telefono, se la sezione e'
  // coperta dalla sua pagina, il titolo della pagina. Se non si vede niente: nessun alone.
  const bersaglio = (p) => {
    const el = $(p.dove);
    if (visibile(el)) return el;
    if (p.dove.startsWith("[data-sezione=")) {
      const titolo = $("#imp:not([hidden]) #imp-pagina-titolo");
      if (visibile(titolo)) return titolo;
      // Impostazioni chiuse: si illumina il tasto da cui si aprono.
      const tasto = $("#btn-utente");
      if (visibile(tasto)) return tasto;
    }
    return null;
  };
  // Sopra la voce, l'interprete o la fotocamera il giro non parte: aspetta che si chiudano.
  const occupato = () => !!($(".overlay-conferma:not([hidden])") || $("#imp:not([hidden])") || document.body.classList.contains("voce-attiva")
    || $("dialog.interprete, dialog.vista, .cam")
    // Mentre scrivi o Jack ti risponde il giro non si mette davanti (21/12: copriva Invia e i tocchi andavano persi).
    || (typeof inviandoOra !== "undefined" && inviandoOra) || !!document.getElementById("input-messaggio")?.value.trim()
    || Date.now() - ultimoTocco < 4000);
  let ultimoTocco = 0;
  for (const tipo of ["pointerdown", "keydown"]) addEventListener(tipo, () => { ultimoTocco = Date.now(); }, true);

  let saltata = false;
  window.saltaNovita = () => {
    saltata = true;
    segna(PASSI.map((p) => p.id));
    $("#novita")?.chiudi();
  };

  function mostra() {
    if (saltata) return;
    // Prima vengono le richieste obbligatorie (password, email, PIN): si aspetta. E anche le Impostazioni aperte
    // (es. al ritorno da un pagamento), la voce, l'interprete e la fotocamera: il giro parte quando si chiudono.
    if (occupato()) return setTimeout(mostra, 1500);
    segna(daVedere.map((p) => p.id));
    const giro = document.createElement("div");
    giro.id = "novita";
    giro.className = "novita";
    giro.innerHTML = `
      <div class="novita-luce"></div>
      <div class="novita-scheda" role="dialog" aria-modal="true" aria-labelledby="novita-titolo">
        <button type="button" class="novita-x" aria-label="Chiudi">✕</button>
        <div class="novita-etichetta">✦ Novità <span></span></div>
        <h2 id="novita-titolo"></h2>
        <p></p>
        <button type="button" class="novita-mostra" hidden>Mostrami</button>
        <button type="button" class="novita-ok"></button>
      </div>`;
    // I tocchi sul giro non devono arrivare alla pagina (chiuderebbero il menu che sto mostrando).
    for (const tipo of ["pointerdown", "mousedown", "click"]) giro.addEventListener(tipo, (e) => e.stopPropagation());
    const luce = giro.querySelector(".novita-luce");
    const scheda = giro.querySelector(".novita-scheda");
    const ok = giro.querySelector(".novita-ok");
    const mostrami = giro.querySelector(".novita-mostra");
    let n = -1;
    let timer = null;

    function posiziona() {
      const el = bersaglio(daVedere[n]);
      const r = el ? el.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2, width: 0, height: 0 };
      const m = r.width ? 6 : 0;
      // Se il punto non e' sullo schermo, niente alone: solo la scheda al centro.
      Object.assign(luce.style, { left: r.left - m + "px", top: (r.width ? r.top - m : -200) + "px", width: r.width + m * 2 + "px", height: r.height + m * 2 + "px" });
      // La scheda va dalla parte dove c'e' piu' spazio, senza uscire dallo schermo.
      const alta = scheda.offsetHeight, larga = scheda.offsetWidth;
      const sotto = r.top + r.height / 2 < innerHeight / 2;
      let y = sotto ? r.top + r.height + m + 14 : r.top - m - 14 - alta;
      y = Math.max(12, Math.min(y, innerHeight - alta - 12));
      const x = Math.max(12, Math.min(r.left + r.width / 2 - larga / 2, innerWidth - larga - 12));
      scheda.style.left = x + "px";
      scheda.style.top = y + "px";
    }

    function vai(i) {
      // Se il passo dopo usa la stessa finestra, resta aperta: chiuderla e riaprirla subito la farebbe sparire.
      if (daVedere[n]?.chiudi !== daVedere[i].chiudi) daVedere[n]?.chiudi?.();
      n = i;
      const p = daVedere[n];
      // Le Impostazioni non si aprono da sole (21/12: appena entrato ti ritrovavi nelle Impostazioni senza averle
      // toccate): si illumina il tasto e «Mostrami» le apre, se vuoi. Menu e altri punti si aprono come prima.
      const inImpostazioni = p.chiudi === chiudiImpostazioni && !$("#imp:not([hidden])");
      mostrami.hidden = !inImpostazioni;
      if (!inImpostazioni) p.apri?.();
      scheda.classList.remove("pronta");
      clearTimeout(timer);
      timer = setTimeout(() => { // si aspetta che menu e barra abbiano finito di aprirsi
        giro.querySelector(".novita-etichetta span").textContent = `${n + 1} di ${daVedere.length}`;
        giro.querySelector("h2").textContent = p.titolo;
        giro.querySelector("p").textContent = p.testo;
        ok.textContent = n === daVedere.length - 1 ? "OK" : "Avanti";
        posiziona();
        scheda.classList.add("pronta");
        ok.focus({ preventScroll: true });
      }, p.apri ? 420 : 280); // sul telefono la pagina delle Impostazioni scorre dentro: si aspetta che sia ferma
    }

    const esc = (e) => { if (e.key === "Escape") chiudi(); };
    const rimisura = () => posiziona();
    function chiudi() {
      if (!giro.id) return;
      giro.removeAttribute("id"); // gia' chiuso: resta solo l'uscita animata
      giro.classList.add("esce");
      clearTimeout(timer);
      daVedere[n]?.chiudi?.();
      document.removeEventListener("keydown", esc);
      window.removeEventListener("resize", rimisura);
      setTimeout(() => giro.remove(), 220);
    }
    giro.chiudi = chiudi; // per il tasto Indietro
    giro.querySelector(".novita-x").addEventListener("click", chiudi);
    ok.addEventListener("click", () => (n < daVedere.length - 1 ? vai(n + 1) : chiudi()));
    mostrami.addEventListener("click", () => {
      mostrami.hidden = true;
      daVedere[n].apri?.();
      clearTimeout(timer);
      timer = setTimeout(posiziona, 420);
      setTimeout(posiziona, 900); // a pannello fermo (mentre scorre l'alone finiva sulla voce sbagliata)
    });
    document.addEventListener("keydown", esc);
    window.addEventListener("resize", rimisura);
    document.body.appendChild(giro);
    vai(0);
  }
  // Da Impostazioni → Assistenza: rivede le ultime novità, anche se già viste.
  window.rivediNovita = () => {
    if ($("#novita")) return;
    saltata = false;
    // Come al primo giro: ognuno rivede solo i passi che valgono per lui (Gestione solo a chi
    // gestisce, quelli di Jack Code solo in Code...).
    daVedere = PASSI.filter((p) => !p.solo || p.solo()).slice(0, 5);
    mostra();
  };
  // Prima si chiede all'account cosa e' gia' stato visto (su un altro dispositivo, o qui).
  const MASSIMO = 5;
  async function avvia() {
    let assente = false;
    try {
      const r = await fetch("/api/novita");
      if (r.ok) {
        const d = await r.json();
        d.viste.forEach((id) => viste.add(id));
        assente = !!d.assente;
      }
    } catch {}
    // solo(): passi che valgono solo per qualcuno (es. Jack Code, dal piano Plus): gli altri non li vedono.
    daVedere = PASSI.filter((p) => !viste.has(p.id) && (!p.solo || p.solo()));
    // Dopo tanto tempo (o al primo accesso) un giro lungo non serve: se sono 6 o piu', viste e basta.
    if (assente && daVedere.length > MASSIMO) { segna(daVedere.map((p) => p.id)); daVedere = []; }
    // Anche chi c'e' spesso ne vede al massimo 5, le piu' recenti (PASSI parte dalla piu' nuova).
    if (daVedere.length > MASSIMO) { segna(daVedere.slice(MASSIMO).map((p) => p.id)); daVedere = daVedere.slice(0, MASSIMO); }
    if (daVedere.length && !saltata) mostra();
  }
  setTimeout(avvia, 900);
})();
