/* «Novità»: dopo un aggiornamento Jack fa un piccolo giro guidato. Illumina il punto preciso,
   apre quello che c'e' di nuovo e lo spiega. Ogni novità compare UNA volta sola: quelle viste
   sono ricordate sull'account (vale per PC, telefono e sito).
   Mai un giro lungo: al massimo 5 passi, i piu' recenti (le altre si segnano viste). Chi torna dopo una
   settimana e mezza (o entra la prima volta) le vede solo se sono meno di 6, se no niente giro.
   QUANDO SI AGGIUNGE UN PASSO (regole di Lorenzo, 21/12: «alla gente non frega niente se ho aggiunto due font»):
   - solo una cosa NUOVA che la persona puo' USARE, o un cambiamento che VEDE e le serve. Mai correzioni,
     «piu' solido/preciso/veloce», dettagli interni, elenchi di sistemazioni: quelli non sono novita'.
   - titolo = cosa ci guadagna lei («Guarda il tuo PC da fuori casa»), non il nome della funzione.
   - testo: al massimo 2 frasi brevi (~200 caratteri): cosa fa e come si usa. Parole semplici.
   - `prova` (facoltativo): una frase d'esempio; il tasto «Prova» la scrive nella casella.
   - `id` NUOVO ogni volta: non riusarlo e non cambiarlo (ricomparirebbe). Togli i passi vecchi.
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
  // Le risposte del manuale, i primi passi in un'emergenza e la rilettura valgono per chi usa Jack in italiano.
  const inItaliano = () => !document.body.classList.contains("app-code") && (window.LINGUA_APP || "it") === "it";
  const inItalianoAlComputer = () => (window.LINGUA_APP || "it") === "it" && !matchMedia("(pointer: coarse)").matches; // i file sono quelli del computer, in Chat e in Code
  const PASSI = [
    { id: "un-documento-per-ognuno", dove: "#form-invio", solo: inItalianoAlComputer,
      titolo: "Un modello, un documento per ognuno", testo: "Attestati, lettere, inviti: di' a Jack qual è il modello in Word e in che foglio sono i nomi. Ti prepara un documento per ogni persona, già compilato.",
      prova: "Con il modello attestato.docx e il foglio iscritti.xlsx, che sono nei Documenti, preparami un attestato per ognuno" },
    { id: "grafico-nel-tuo-excel", dove: "#form-invio", solo: inItalianoAlComputer,
      titolo: "Il grafico, dentro al tuo Excel", testo: "Chiedilo, e Jack lo mette nel foglio accanto ai dati. Quando cambi un numero, cambia anche il grafico.",
      prova: "Metti in spese.xlsx, nei Documenti, un grafico a colonne delle spese mese per mese" },
    { id: "fogli-da-stampare", dove: "#form-invio", solo: inItaliano, // le frasi che li fanno partire sono in italiano
      titolo: "Fogli pronti da stampare", testo: "Cruciverba, sudoku, calendari, cartelli, etichette, cartelle della tombola: scrivi quale ti serve e hai il PDF. Se gli dai i numeri, Jack ti disegna anche il grafico.",
      prova: "Fammi un cruciverba con 10 parole sul mare" },
    { id: "file-mandati-in-chat", dove: "#form-invio", solo: () => inItaliano() && !document.body.classList.contains("app-code"), // le frasi che lo fanno partire sono in italiano
      titolo: "PDF e foto, sistemati qui in chat", testo: "Allega i file e scrivi «uniscili», «fanne un PDF» o «pesa troppo»: Jack ti ridà quello pronto da scaricare. Niente siti a cui affidare i tuoi documenti." },
    { id: "serve-la-tua-mano", dove: "#form-invio", solo: () => document.body.classList.contains("app-code") && !matchMedia("(pointer: coarse)").matches, // il browser di Jack accanto alla chat c'e' solo al computer
      titolo: "Quando serve la tua mano, Jack ti aspetta", testo: "Un sito chiede di entrare, o di dire che non sei un robot? Jack ti lascia la pagina pronta: quando hai finito glielo scrivi, e riparte da lì.",
      prova: "Entra nel mio account Netflix e dimmi quando si rinnova" },
    { id: "chat-che-si-parlano", dove: "#form-invio", solo: inItaliano, // le frasi che le fanno parlare sono in italiano
      titolo: "Le tue chat ora si parlano", testo: "Chiedi «a che punto sono le altre chat?» e Jack te lo dice in una volta. Oppure «chiedi alla chat Vacanze quanto costa l'albergo»: la risposta arriva dove stai scrivendo.",
      prova: "A che punto sono le altre chat?" },
    { id: "guida-dove-cliccare", dove: "#form-invio", solo: () => document.body.classList.contains("app-code") && !matchMedia("(pointer: coarse)").matches, // sul telefono la pagina accanto alla chat non c'e'
      titolo: "Non sai dove cliccare? Te lo mostra Jack", testo: "Scrivi «fammi vedere dove clicco per disdire Netflix»: Jack apre il sito e un riquadro colorato ti dice dove cliccare, un passo alla volta. I clic li fai tu.",
      prova: "Fammi vedere dove clicco per cambiare la password di Netflix" },
    { id: "guida-dentro-jack", dove: "#form-invio", solo: inItaliano, // le domande su Jack le capisce subito in italiano
      titolo: "Chiedi a Jack dov'è un pulsante", testo: "Scrivi «dove cambio la voce?»: ti risponde subito, e un riquadro ti porta fino al pulsante giusto.",
      prova: "Dove cambio la voce?" },
    { id: "chat-temporanee", dove: "#btn-temporanea-menu", apri: apriMenu, chiudi: chiudiMenu, solo: () => !document.body.classList.contains("app-code") && !!$("#btn-temporanea-menu"),
      titolo: "Una chat che poi sparisce", testo: "Resta solo su questo dispositivo e si cancella quando decidi tu: alla chiusura, dopo un'ora, un giorno o una settimana. Se una risposta ti serve, premi «Tieni»." },
    { id: "moduli-nel-tuo-foglio", dove: "#form-invio", solo: inItaliano, // provato sulle richieste scritte in italiano
      titolo: "Moduli e ricevute nel tuo foglio, da soli", testo: "Di' a Jack in quale cartella del PC sono e in che foglio vanno: li legge tutti e scrive una riga per ognuno. Poi dai un'occhiata tu, perché nei lavori lunghi può ancora sbagliare.",
      prova: "Leggi le ricevute nella cartella Ricevute sul desktop e riportale in spese.xlsx, una riga per ognuna" },
    { id: "disegna-fuori-da-paint", dove: "#form-invio", solo: () => inItaliano() && /Windows/.test(navigator.userAgent), // GIMP e Paint.NET: su Mac non riesce ancora
      titolo: "Disegna anche in GIMP e Paint.NET", testo: "Se sul computer hai uno di questi programmi, dai una foto a Jack e chiedigli di ricopiarla lì. Come in Paint, puoi guardarlo mentre disegna." },
    { id: "nome-chat-a-parole", dove: "#form-invio", solo: inItaliano, // la frase d'esempio e' in italiano
      titolo: "Dai tu il nome alla chat, scrivendolo", testo: "Scrivi «rinomina questa chat Vacanze» e resta quello. Se no ci pensa Jack: due o tre parole, aggiornate mentre parlate.",
      prova: "Rinomina questa chat Vacanze" },
    { id: "connettori-social-pagamenti", solo: () => $("#btn-jack-code")?.hidden === false, /* da Plus in su, come Jack Code */ dove: '[data-sezione="connettori"]', apri: apriSezione("connettori"), chiudi: chiudiImpostazioni,
      titolo: "Collega le app che usi ogni giorno", testo: "Social, pagamenti, newsletter, video, viaggi: le trovi in Impostazioni › Connettori. Cerca «Instagram» e scegli con quale app pubblicare." },
    { id: "jack-team-tra-i-piani", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack per tutta la tua azienda", testo: "Jack Team fa preventivi e fatture, tiene clienti e scadenze e ti consiglia sui numeri veri. È un abbonamento a parte: lo trovi in Impostazioni › Piano, sotto gli altri piani." },
    { id: "schermo-pc-nella-chat", dove: "#form-invio", solo: () => !!window.SchermoVivo, // solo dal telefono: al computer lo schermo ce l'hai davanti
      titolo: "Guarda il tuo PC mentre Jack ci lavora", testo: "Chiedi dal telefono una cosa da fare sul computer: nella chat vedi lo schermo dal vivo. Toccalo per ingrandirlo, e se qualcosa non ti va fermi tutto con Stop." },
    { id: "manuale-di-ogni-giorno", dove: "#form-invio", solo: inItaliano,
      titolo: "Chiedi a Jack le cose di ogni giorno", testo: "Documenti, bollette, lavoro, salute, casa, scuola: Jack ha un manuale controllato e ti dice regole, scadenze e a chi rivolgerti. Se vuoi una lettera, prima ti avvisa di quello che devi sapere.",
      prova: "entro quando posso restituire una cosa comprata online?" },
    { id: "jack-si-ricontrolla", dove: "#messaggi", solo: inItaliano,
      titolo: "Jack si ricontrolla da solo", testo: "Dopo averti risposto, Jack rilegge con calma quello che ha scritto. Se trova un errore corregge il messaggio e te lo dice in cima." },
    { id: "emergenza-primi-passi", dove: "#form-invio", solo: inItaliano,
      titolo: "In un'emergenza, i primi passi subito", testo: "Scrivi che cosa sta succedendo: Jack ti dice all'istante che cosa fare e che numero chiamare." },
    { id: "progetti-che-controllano", dove: "#btn-progetti", apri: apriMenu, chiudi: chiudiMenu, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack trova gli errori nei tuoi progetti", testo: "Racconta in una frase cosa vuoi fare e aggiungi preventivi, appunti e contratti: Jack prepara le tappe, ti dice cosa non torna e ti ricorda le scadenze. Quando serve scrivere a qualcuno, trovi il messaggio già pronto." },
    { id: "domanda-sopra-lo-schermo", dove: "#form-invio", solo: () => /Windows/.test(navigator.userAgent),
      titolo: "Rispondi a Jack senza cambiare finestra", testo: "Se mentre usa il tuo PC gli serve un sì o una scelta, la domanda compare in alto a destra sullo schermo: leggi cosa vuole fare e tocchi la risposta lì." },
    { id: "stato-chat-orbita", dove: "#elenco-conversazioni .voce-conversazione", apri: apriMenu, chiudi: chiudiMenu,
      solo: () => !!window.StatoChat && !!document.querySelector("#elenco-conversazioni .voce-conversazione"),
      titolo: "A che punto è ogni chat, a colpo d'occhio", testo: "Nell'elenco una cometa gira mentre Jack lavora, e diventa un pianeta quando ha finito. Se il segno è arancione, Jack aspetta una tua risposta." },
    { id: "siti-app-giochi", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Siti, app e giochi, in un minuto", testo: "Scrivi «fammi il sito della trattoria»: Jack ti mostra tre bozze gratis, ne scegli una e la finisce. Poi lo accendi con un tocco, e le prenotazioni ti arrivano sul telefono." },
    { id: "pagina-credito", dove: '[data-sezione="credito"]', apri: apriSezione("credito"), chiudi: chiudiImpostazioni, solo: () => typeof statoAccount !== "undefined" && !!(statoAccount?.credito?.mostra || statoAccount?.amministratore),
      titolo: "Il credito, coi prezzi chiari", testo: "Qui vedi quanto hai, quanto costa ogni lavoro e dove l'hai speso. Sono euro, non scadono, e un lavoro lo paghi solo se ti piace." },
    { id: "paint-identica-e-qualita", dove: "#form-invio",
      titolo: "Le tue foto in Paint, quasi identiche", testo: "Dai una foto a Jack e te la ricopia in Paint coi suoi colori veri. Mentre disegna ti chiede che qualità vuoi, anche con una notifica, e alla fine, se vuoi, te la salva sul PC." },
    { id: "uso-cerchietto", dove: "#btn-uso", apri: apriMenu, chiudi: chiudiMenu, solo: () => !!window.JackUso,
      titolo: "Quanto ti resta, a colpo d'occhio", testo: "L'orbita accanto al tuo nome avanza mentre usi Jack. Toccala: vedi quanto hai usato, in percentuale, e quando riparte." },
    { id: "riassunto-chat-premuta", dove: "#elenco-conversazioni .voce-conversazione", apri: apriMenu, chiudi: chiudiMenu,
      solo: () => !!window.JackRiassunto && !!document.querySelector("#elenco-conversazioni .voce-conversazione"),
      titolo: "Capisci una chat senza aprirla", testo: "Tieni premuta una chat nell'elenco, sul telefono o sul computer: leggi cosa hai chiesto, cosa è stato fatto e cosa aspetta da te." },
    { id: "vocali-tieni-premuto", dove: "#btn-mic",
      // Solo se «Tieni premuto per registrare» e' spento: con quello acceso la pressione lunga e' la dettatura.
      solo: () => { try { return !JSON.parse(localStorage.getItem("jack_mic") || "{}").premuto; } catch { return true; } },
      titolo: "Manda un vocale a Jack", testo: "Tieni premuto il microfono e parla: Jack ascolta il vocale e ti risponde. Scorri a sinistra per annullare, in su per non dover tenere premuto." },
    { id: "passaggi-col-tempo", dove: "#messaggi", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Vedi cosa sta facendo Jack", testo: "Mentre lavora leggi ogni passaggio, col suo tempo. A risposta finita restano raccolti in una riga: toccala per rivederli.",
      prova: "cerca sul web le notizie di oggi e riassumile in 5 punti" },
    { id: "pc-piu-chat-insieme", dove: "#form-invio",
      titolo: "Più chat sul PC, senza intralciarsi", testo: "Puoi dare un lavoro sul PC a più chat insieme: per il mouse fanno a turno. Se ne fermi una con Stop, le altre vanno avanti." },
    { id: "titolo-chat-in-alto", dove: "#titolo-chat", solo: () => !!document.getElementById("titolo-chat")?.offsetParent,
      titolo: "Tutto sulla chat, dal suo titolo", testo: "Tocca il titolo in alto: rinomini, fissi, condividi o elimini la chat senza cercarla nell'elenco." },
    { id: "comandi-istantanei-pc", dove: "#form-invio", solo: () => document.body.classList.contains("app-code") && (window.LINGUA_APP || "it") === "it", // i comandi istantanei capiscono l'italiano
      titolo: "Un comando e il PC lo fa subito", testo: "Scrivi «chiudi WhatsApp», «apri Paint» o «volume al 30» e Jack lo fa all'istante, senza altri permessi. Per un messaggio scrivi «scrivi a Mamma: arrivo tardi» e confermi una volta sola.",
      prova: "volume al 30" },
    { id: "chat-accanto-ovunque", dove: "#btn-accanto", apri: apriMenu, chiudi: chiudiMenu, solo: () => !!window.JackFinestre && !document.body.classList.contains("app-code"),
      titolo: "Più chat una accanto all'altra", testo: "Tocca qui per aprire un'altra chat accanto a questa. Trascina il bordo per allargarla, il titolo per spostarla." },
    { id: "quiz-scelte-suggerimenti", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Fatti interrogare da Jack", testo: "Chiedi un quiz su quello che vuoi e rispondi toccando: alla fine ripassi solo gli errori. Sotto le risposte trovi cosa chiedere dopo: tocca e parte.",
      prova: "fammi un quiz di 5 domande sulla storia di Roma" },
    { id: "chat-in-diretta-dispositivi", dove: "#messaggi",
      titolo: "La stessa chat su telefono e PC", testo: "Scrivi dal telefono e sul PC, con Jack aperto, vedi subito il messaggio e la risposta mentre arriva. Senza aggiornare la pagina." },
    { id: "pro-max-ragiona-di-piu", dove: "#form-invio",
      solo: () => typeof statoAccount !== "undefined" && ["pro", "max"].includes(statoAccount.piano) && !document.body.classList.contains("app-code"),
      titolo: "Col tuo piano Jack pensa di più", testo: "Con Pro e Max Jack ragiona a fondo più spesso e porta avanti più lavori in sottofondo insieme: 5 con Pro, 8 con Max.",
      prova: "confronta affitto e mutuo per una casa da 200.000 € e dimmi cosa mi conviene" },
    { id: "ricevute-azioni", dove: "#form-invio",
      titolo: "Vedi cosa ha fatto davvero Jack", testo: "Sotto la risposta c'è una riga per ogni cosa fatta: ✓ quando Jack l'ha ricontrollata, ! quando non ha potuto. Se una riga non c'è, quella cosa non è stata fatta.",
      prova: "ricordami domani alle 9 di chiamare il dentista" },
    { id: "pc-accendi-e-entra", dove: "#form-invio",
      titolo: "Accendi il PC da lontano", testo: "Scrivi «accendi il PC» e Jack accende il tuo computer fisso, se è collegato col cavo di rete e in casa c'è un altro tuo PC acceso.",
      prova: "accendi il PC" },
    { id: "pc-foto-schermo", dove: "#form-invio",
      titolo: "Guarda il tuo PC da fuori casa", testo: "Chiedi a Jack di farti vedere lo schermo: ti manda in chat la foto del tuo PC com'è adesso.",
      prova: "fammi vedere lo schermo del PC" },
    { id: "scrivi-mentre-lavora", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Scrivi anche mentre Jack lavora", testo: "Il messaggio si mette in fila e parte appena Jack finisce. Se è urgente, tocca «Ferma e invia»." },
    { id: "browser-di-jack", dove: "#form-invio",
      titolo: "Jack usa i siti senza toccare il tuo mouse", testo: "Quando cerca o confronta qualcosa sui siti dal tuo PC, Jack lavora in una finestra tutta sua: tu intanto usi il computer. Prima di pagare si ferma: quel clic lo fai tu.",
      prova: "confronta i prezzi di una friggitrice ad aria su tre siti" },
    { id: "squadra-di-jack", dove: "#form-invio", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Lavori grandi, fatti in parallelo", testo: "Per confrontare tanti prodotti o siti, Jack fa lavorare più aiutanti insieme e ti dà un risultato solo, prima. Con Plus fino a 4, con Pro 10, con Max 20.",
      prova: "confronta 5 offerte di internet per casa e dimmi la migliore" },
    { id: "gestione-contatore-gratis", dove: '[data-sezione="gestione"]', apri: apriSezione("gestione"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount.amministratore && !document.body.classList.contains("app-code"),
      titolo: "Gestione: quanto costa il Gratis oggi", testo: "In Gestione vedi quante persone usano Gratis oggi e quanto manca al limite delle risposte gratuite. Se ci si avvicina, ti arriva un'email." },
    { id: "mail-e-documenti", dove: "#btn-allega", solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack legge gli allegati delle mail", testo: "Con la posta collegata, Jack apre anche i PDF e i documenti allegati e te li riassume.",
      prova: "riassumimi l'allegato dell'ultima mail che ho ricevuto" },
    { id: "jack-code-piu-sicuro", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "I tuoi file sono al sicuro", testo: "Jack Code ti chiede il permesso prima di leggere file con password o fuori dalla cartella, e non cancella mai la tua cartella utente." },
    { id: "pc-collegati-con-conferma", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Nessuno si collega al tuo PC senza di te", testo: "La prima volta che colleghi un computer, Jack te lo chiede su quel computer: rispondi «Sì» lì davanti." },
    { id: "team-persone", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Invita soci e dipendenti nel Team", testo: "Da Team › Persone li inviti con la loro email: l'invito lo vede solo chi entra con quell'indirizzo, niente link da girare." },
    { id: "piani-anno-e-sconti", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code") && typeof statoAccount !== "undefined" && !!statoAccount?.vendita_aperta,
      titolo: "Un mese gratis pagando l'anno", testo: "Con Plus, Pro o Max puoi pagare una volta l'anno e hai un mese in regalo. Se paghi già ogni mese, ci passi con un pulsante da Impostazioni › Piano." },
    { id: "voce-puntini", dove: "#btn-voce", solo: () => !document.body.classList.contains("app-code"),
      titolo: "La voce di Jack ha un volto", testo: "Quando parli con Jack vedi una nuvola di puntini: si allarga mentre parli tu e ondeggia mentre ti risponde." },
    { id: "privacy-dati-riservati", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Scarica tutto quello che Jack sa di te", testo: "Da Privacy › «Scarica i miei dati» hai in un file chat, promemoria, app collegate e piano." },
    { id: "esci-da-tutti-anche-pc", dove: '[data-sezione="privacy"]', apri: apriSezione("privacy"), chiudi: chiudiImpostazioni,
      titolo: "Account più protetto", testo: "«Esci da tutti gli altri dispositivi» ora stacca anche i PC collegati: per ricollegarli tocca «Collega» su ognuno. Il link che conferma una nuova email non fa più entrare: dopo, accedi tu. Chi entra solo con Google o Apple, per le cose delicate rientra prima." },
    { id: "piani-cosa-ce-in-piu", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Cosa c'è in più in ogni piano", testo: "In Impostazioni › Piano ogni piano ti dice cosa ha in più di quello sotto: quanto uso in più (per esempio 4,7 volte quello di Plus), quante foto e file, e le funzioni nuove come Jack Code." },
    { id: "team-resoconto", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Il resoconto del mese", testo: "Il primo del mese il Team ha il suo resoconto: fatturato, incassato, quanto è rientrato dopo i solleciti, preventivi accettati, il lavoro nei moduli e le decisioni dei Tavoli. Solo numeri veri; il tempo risparmiato è una stima e lo dice. In Impostazioni, «Esporta tutto» scarica i vostri dati in un archivio." },
    { id: "team-pagamento", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Il pagamento del Team", testo: "Un solo pagamento per tutto il Team: per ora la fascia fino a 5 persone (all'anno, 1 mese gratis); quelle da 15 e 50 arrivano con gli inviti. Il ragionamento profondo si prende da un monte di crediti in comune, con un limite per persona se volete: chi paga riceve un avviso all'80%." },
    { id: "team-tavoli", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "I Tavoli del Team (in arrivo)", testo: "Quando si potranno invitare soci e dipendenti nel Team: un obiettivo («compriamo il furgone nuovo?») e le persone giuste: i vostri Jack ne discutono in sottofondo, ognuno dal punto di vista della sua persona, e voi intervenite quando volete. Poi la sintesi con pro e contro: tra soci si vota, in azienda decide il titolare. Il verbale dà i compiti, con un promemoria a chi li deve fare." },
    { id: "team-chat", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Le chat del Team", testo: "Nel Team c'è la chat: per ora con Jack (scrivi «@Jack» e risponde lui); i gruppi e le chat a due servono quando si potranno invitare le altre persone; «Cosa mi sono perso» riassume quello che non hai letto. Fuori orario i dipendenti non vengono disturbati, salvo i messaggi urgenti del titolare. La Bacheca racconta cosa succede nei moduli." },
    { id: "jack-team", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Jack Team", testo: "Per chi lavora con soci o dipendenti: un Team con i moduli del vostro mestiere già pronti (tra 57 settori, dagli elettricisti ai ristoranti). Preventivi col vostro logo che il cliente accetta da un link, fatture in PDF col QR del bonifico e il file per la fattura elettronica, e i solleciti pronti da mandare. Il titolare decide chi vede cosa: per esempio, le fatture solo lui." },
    { id: "uso-in-percentuale", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "Il tuo uso, in percentuale", testo: "Niente più numeri di crediti: in Impostazioni › Piano vedi a che punto sei, in percentuale, per queste ore e per la settimana. I piani si confrontano tra loro («4,7 volte l'uso di Plus»). Come si misura nel dettaglio è nei Termini di servizio." },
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
      titolo: "Invita un amico", testo: "In Impostazioni › Piano trovi il tuo link: mandalo a un amico. Quando si abbona, tu ricevi 7 giorni di Plus in più. E ora «100 + 20%» fa 120, come sulla calcolatrice." },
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
    // Solo quando i pagamenti sono accesi sul server: prima la pagina dice ancora «In arrivo».
    { id: "abbonamenti-e-ricarica", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      solo: () => typeof statoAccount !== "undefined" && !!statoAccount?.pagamenti?.attivi && !statoAccount.amministratore,
      titolo: "Abbonati con un clic", testo: "Ti abboni a Plus, Pro o Max: si rinnova da solo ogni mese e lo disdici con un clic. I siti, le app e i giochi sono compresi, e un sito resta sempre online." },
    { id: "code-trova-le-app", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack trova le tue app", testo: "Dici «vai su WhatsApp» e fa come faresti tu: usa quello già aperto, se no apre l'app e, se lì non hai fatto l'accesso, va su WhatsApp Web nell'account di Chrome dove lo usi. Dopo ogni passo vede subito cosa c'è sullo schermo: è molto più veloce." },
    { id: "code-usa-il-pc-bene", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack usa il PC per bene", testo: "Usa le finestre già aperte, il tuo profilo di Chrome e i pulsanti veri dei programmi: è molto più veloce e preciso. Prima di mandare un messaggio a qualcuno ti mostra a chi e cosa, parte solo se premi «Manda», e poi controlla che sia arrivato. I programmi li prova davvero prima di dirti che funzionano." },
    { id: "code-modalita-permessi", dove: ".code-modo", solo: () => !!document.querySelector(".code-modo")?.offsetParent,
      titolo: "Decidi tu cosa fa Jack da solo", testo: "Qui scegli la modalità: Auto, Manuale, Accetta modifiche, Pianificazione o Ignora autorizzazioni. Jack ti chiede il permesso solo quando serve, e i comandi pericolosi li vedi sempre in rosso. Al computer la cambi anche con Maiusc+Tab." },
    { id: "code-pieno-controllo-pc", dove: "#form-invio", solo: () => document.body.classList.contains("app-code"),
      titolo: "Jack comanda i tuoi PC", testo: "Jack sa quali PC sono collegati e li usa dalla chat: «alza il volume», «apri Excel sul PC2» (la luminosità solo su Windows). Dal telefono, mentre usa mouse e tastiera, vedi lo schermo in diretta." },
    { id: "foto-per-ogni-piano", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni,
      titolo: "Foto per ogni piano", testo: "Jack crea di nuovo le foto: con Gratis 20 al giorno, con Plus 100, e più il piano è alto più sono belle. Qui vedi quante te ne restano." },
    { id: "code-senza-cartella", dove: "#code-luogo", solo: () => document.body.classList.contains("app-code") && !document.getElementById("code-luogo")?.hidden,
      titolo: "Scrivi e invia, senza cartelle", testo: "In Jack Code la cartella ora è facoltativa: di base «Nessuna cartella» e Jack tiene i file in uno spazio suo. Nel menu trovi le sessioni, le tue cartelle e i Progetti. Al computer, in alto a destra, «File» mostra solo i file della sessione, non le cartelle del PC." },
    { id: "pc-senza-codici", dove: "#cambia-app", apri: apriMenu, chiudi: chiudiMenu, solo: () => !document.getElementById("cambia-app")?.hidden,
      titolo: "PC e telefono, senza codici", testo: "Apri Jack sul computer con lo stesso account del telefono: si collegano da soli, niente codici, e il PC resta raggiungibile anche con Jack chiuso. File e Browser stanno solo sul computer; sul telefono e sul tablet Jack Code è la chat." },
    { id: "piu-fluido-ovunque", dove: "#form-invio",
      titolo: "Più fluido", testo: "Le chat lunghe si aprono subito, senza ridisegnarsi due volte, e sul telefono il menu scorre liscio." },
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
    { id: "scarica-app", dove: "#btn-utente", apri: apriMenu, chiudi: chiudiMenu, solo: () => !window.dentroApp(),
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
    { id: "team-posto-potenziato", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Posto potenziato nel Team", testo: "Chi nel Team usa Jack tutto il giorno può avere un posto potenziato: 49 € al mese in più, 2,5 volte l'uso di Plus tutto suo. Gli altri usano la scorta comune, al massimo un quarto a testa (il titolare lo cambia). Lo trovi in Team › Impostazioni › Pagamento." },
    { id: "team-soci-dipendenti", dove: '[data-sezione="abbonamento"]', apri: apriSezione("abbonamento"), chiudi: chiudiImpostazioni, solo: () => !document.body.classList.contains("app-code"),
      titolo: "Soci con dipendenti nel Team", testo: "I soci votano e vedono tutto, i dipendenti solo quello che decidete voi. Se avete già un Team, si cambia in Team › Impostazioni › Chi siete." },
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
  // Sopra la voce, l'interprete, la fotocamera o «Grazie a te» (grazie.js) il giro non parte: aspetta che si chiudano.
  const occupato = (subito = false) => !!($(".overlay-conferma:not([hidden])") || $("#imp:not([hidden])") || document.body.classList.contains("voce-attiva")
    || $("dialog.interprete, dialog.vista, dialog.grazie, .cam, .chiamata, .invito-notifiche, .imp-foglio") // .chiamata: Jack che squilla
    // Mentre scrivi o Jack ti risponde il giro non si mette davanti (21/12: copriva Invia e i tocchi andavano persi).
    || (typeof inviandoOra !== "undefined" && inviandoOra) || (!subito && !!document.getElementById("input-messaggio")?.value.trim())
    || (daUnaNotifica && performance.now() < 8000)
    || (!subito && Date.now() - ultimoTocco < 4000));
  window.jackOccupato = () => occupato() || !!$("#novita") || !!window.GuidaJack?.attiva; // cosi' aspetta anche la domanda sulle notifiche (impostazioni.js)
  let ultimoTocco = 0;
  for (const tipo of ["pointerdown", "keydown"]) addEventListener(tipo, () => { ultimoTocco = Date.now(); }, true);
  // Toccata una notifica («/chat?c=…») prima si vede perche' Jack ti ha chiamato (attese.js), il giro dopo.
  const daUnaNotifica = new URLSearchParams(location.search).has("c");

  let saltata = false;
  window.saltaNovita = () => {
    saltata = true;
    segna(PASSI.map((p) => p.id));
    $("#novita")?.chiudi();
  };

  let attesa = 0;
  // subito: l'hai chiesto tu dall'Assistenza. Non aspetta il tocco appena fatto ne' quello che c'e' nella casella.
  function mostra(subito = false) {
    clearTimeout(attesa);
    if (saltata || $("#novita")) return;
    // Prima vengono le richieste obbligatorie (password, email, PIN): si aspetta. E anche le Impostazioni aperte
    // (es. al ritorno da un pagamento), la voce, l'interprete e la fotocamera: il giro parte quando si chiudono.
    if (occupato(subito)) { attesa = setTimeout(mostra, subito ? 250 : 1500, subito); return; }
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
        <button type="button" class="novita-prova" hidden></button>
        <button type="button" class="novita-mostra" hidden>Mostrami</button>
        <button type="button" class="novita-ok"></button>
      </div>`;
    // I tocchi sul giro non devono arrivare alla pagina (chiuderebbero il menu che sto mostrando).
    for (const tipo of ["pointerdown", "mousedown", "click"]) giro.addEventListener(tipo, (e) => e.stopPropagation());
    const luce = giro.querySelector(".novita-luce");
    const scheda = giro.querySelector(".novita-scheda");
    const ok = giro.querySelector(".novita-ok");
    const mostrami = giro.querySelector(".novita-mostra");
    const prova = giro.querySelector(".novita-prova");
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
      prova.hidden = !p.prova;
      prova.textContent = p.prova ? `Prova: «${p.prova}»` : "";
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
    // «Prova»: la frase d'esempio va nella casella (non parte da sola: la mandi tu, magari cambiandola).
    prova.addEventListener("click", () => {
      const frase = daVedere[n].prova;
      const casella = document.getElementById("input-messaggio");
      chiudi();
      if (casella && frase) {
        casella.value = frase;
        casella.dispatchEvent(new Event("input", { bubbles: true }));
        casella.focus();
      }
    });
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
  // Dall'app del Play Store non si compra niente: le novita' sui piani e sul credito li' non si dicono.
  const valePerTe = (p) => (!p.solo || p.solo()) && !(window.dalNegozio?.() && /"(?:abbonamento|credito)"/.test(p.dove));
  // Da Impostazioni → Assistenza: rivede le ultime novità, anche se già viste.
  window.rivediNovita = () => {
    if ($("#novita")) return;
    saltata = false;
    // Come al primo giro: ognuno rivede solo i passi che valgono per lui (Gestione solo a chi
    // gestisce, quelli di Jack Code solo in Code...).
    daVedere = PASSI.filter(valePerTe).slice(0, 5);
    mostra(true);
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
    daVedere = PASSI.filter((p) => !viste.has(p.id) && valePerTe(p));
    // Dopo tanto tempo (o al primo accesso) un giro lungo non serve: se sono 6 o piu', viste e basta.
    if (assente && daVedere.length > MASSIMO) { segna(daVedere.map((p) => p.id)); daVedere = []; }
    // Anche chi c'e' spesso ne vede al massimo 5, le piu' recenti (PASSI parte dalla piu' nuova).
    if (daVedere.length > MASSIMO) { segna(daVedere.slice(MASSIMO).map((p) => p.id)); daVedere = daVedere.slice(0, MASSIMO); }
    if (daVedere.length && !saltata) mostra();
  }
  setTimeout(avvia, 900);
})();
