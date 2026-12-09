# Modifiche da fare a Jack

Solo le cose ancora da fare (quelle gia' risolte sono state tolte da qui, restano nella
cronologia di git/nelle versioni precedenti di questo file se servono). Si va avanti un
punto alla volta.

## 3. Documenti/audio/video

- [ ] **Chiave GROQ_API_KEY mancante su Render.** Serve per trascrivere vocali e la voce
  nei video (Groq Whisper, gratuito). Senza, probabilmente falliscono in silenzio.
  **Serve il tuo intervento**: chiave gratuita da console.groq.com, da aggiungere su
  Render (mai incollarla in chat) - poi la metto a posto io.

## 4. Generare immagini e video

- [ ] **Chiave POLLINATIONS_API_KEY mancante su Render.** Senza, Jack genera sempre
  immagini piccole (max 768px) e con il logo "pollinations.ai". **Serve il tuo
  intervento**: chiave gratuita da enter.pollinations.ai, da aggiungere su Render (mai
  incollarla in chat). Messo in pausa su tua richiesta ("ci pensiamo dopo").

## 6. Codice

- [ ] **Messo in pausa su tua richiesta.** Stress test con un programma complesso vero
  (una copia, non l'originale) per verificare che pc_esegui_codice sappia davvero
  trovare e correggere da solo un errore difficile, senza aiuto. Da fare quando vuoi
  riprenderlo.

- [x] **Più servizi AI gratuiti (non solo OpenRouter) + "consiglio di modelli".** Fatto:
  - `app/provider_ai.py` (nuovo): OpenRouter, Groq, NVIDIA NIM, Google Gemini, Cloudflare
    Workers AI - tutti gratis, senza carta. I modelli disponibili su ognuno NON sono scritti
    fissi nel codice: vengono chiesti al servizio stesso (endpoint /models, con cache di 1h),
    così restano aggiornati da soli anche se la lista cambia nel tempo.
  - **Riserva automatica**: se OpenRouter esaurisce il limite giornaliero gratuito, Jack
    prova in automatico Groq/NVIDIA NIM/Gemini/Cloudflare (quelli che hai configurato),
    invece di fermarsi. Verificato con test con finte risposte (non con chiamate vere, visto
    che oggi la quota OpenRouter era già esaurita): funziona sia il passaggio all'altro
    servizio sia il rilancio dell'errore originale quando nessun altro è configurato.
  - **Consiglio di modelli** (interruttore nelle Impostazioni > Funzioni, spento di default):
    su una domanda complessa (lunga, o con parole come "confronta", "analizza", "progetta"),
    più modelli di servizi diversi rispondono IN PARALLELO (tempo di attesa vicino a quello
    di una sola chiamata, non si somma), poi il modello più forte disponibile legge tutte le
    bozze e scrive la risposta finale. Nessuno strumento (ricerca web, PC) in questo percorso:
    solo ragionamento puro, per restare semplice e veloce. Verificato con test con finte
    risposte di 3 provider diversi: interroga tutti, raccoglie le bozze, sintetizza.
  - Oggi hai solo OPENROUTER_API_KEY (e GROQ_API_KEY) impostate: per usare davvero NVIDIA
    NIM/Gemini/Cloudflare come riserva o nel consiglio, servono le loro chiavi gratuite
    (vedi `.env.example` per dove prenderle - build.nvidia.com, aistudio.google.com,
    dash.cloudflare.com). Senza quelle chiavi il codice funziona lo stesso, salta solo i
    servizi non configurati.
  - **Non ancora verificato con una chiamata AI vera** (oggi quota OpenRouter esaurita):
    da riprovare domani con una domanda complessa reale, e idealmente con almeno una delle
    chiavi extra impostata per vedere il consiglio di modelli con più di un servizio vero.

## 8. Controllo del PC

- [x] **Controllo remoto del PC in tempo reale da telefono: fatto, va provato davvero da
  te - non ho potuto testarlo con un telefono vero.** In Impostazioni → Computer e app →
  "Vedi e controlla questo PC dal telefono": acceso lì (solo dal PC stesso, come "Jack sul
  telefono"), dal telefono apri /schermo-remoto (o inquadra il codice) e vedi lo schermo
  in diretta (flusso continuo di fotogrammi, non foto a intervalli) e puoi toccare per
  cliccare/doppio click, scorrere con uno swipe verticale, scrivere testo e premere
  Invio/Esc. Tecnicamente non è WebRTC ma un flusso JPEG via WebSocket sulla stessa Wi-Fi
  di casa: niente server esterni, niente STUN/TURN, stesso identico livello di rete di
  "Jack sul telefono". **Sicurezza**: si accende solo dalla finestra sul PC stesso, solo
  account sviluppatore, richiede anche "Jack sul telefono" attivo, e lo stesso schermo/
  input sono protetti dalle stesse regole di rete locale già in uso. Ho testato io stesso,
  in modo sicuro: catturare un fotogramma reale dello schermo, il calcolo delle coordinate
  relative→reali, e che l'intera app FastAPI (incluso il nuovo websocket) parte senza
  errori. **Non ho potuto testare**: il collegamento vero da un secondo dispositivo sulla
  stessa rete, né i comandi di click/scrittura/scorrimento con un input reale (avrebbero
  mosso il mouse e scritto sul PC vero mentre lavoravo: l'ho evitato apposta). Prima di
  fidarti, provalo davvero con il telefono.
- [x] **Jack puo' ora modificare anche il proprio codice, se lo accendi tu.** Nuovo
  interruttore in Impostazioni -> Computer e app -> "Lascia che Jack modifichi anche il
  proprio codice" (spento di default, solo sviluppatore): quando e' acceso, la cartella
  di Jack si aggiunge alle cartelle consentite e gli strumenti pc_leggi_file/
  pc_modifica_file/pc_scrivi_file/pc_cerca_file funzionano anche li', con le stesse
  copie di sicurezza automatiche e le stesse conferme di sempre. Restano SEMPRE protetti,
  anche con l'interruttore acceso: .git, .env e credenziali (non ci si arriva in nessun
  caso, verificato con un test). Jack viene avvisato nel prompt di essere prudente,
  visto che qui non c'e' nessuna revisione prima che la modifica si applichi (diverso da
  come lavora Claude Code in questa sessione).

## 10. Aspetto e impostazioni

- [x] **Traccia del ragionamento in diretta: fatto.** Ora appare subito "Sto pensando…"
  accanto ai puntini animati (prima restavano muti se Jack non usava nessuno strumento),
  e si aggiorna in tempo reale con quello che fa davvero ("Cerco sul web…", "Leggo la
  pagina…", "Controllo il meteo…", "Agisco sul PC…", ecc. - un'etichetta per ogni
  strumento, non solo le ricerche). Il riepilogo "Procedimenti" ora elenca TUTTI i passi
  fatti, non solo le ricerche, ed è salvato col messaggio (nuova colonna `extra` nella
  tabella messages - serve il tuo intervento: eseguila su Supabase insieme alle altre),
  quindi resta anche riapendo una chat vecchia, non solo mentre la guardi dal vivo.
  Nota realistica: non è un vero flusso di "pensieri" della IA passo-passo come i modelli
  di ragionamento - i modelli gratuiti usati da Jack non lo esporrebbero comunque; è
  un'etichetta onesta per ogni azione concreta che Jack fa davvero (ricerca, lettura,
  calcolo, PC...), non testo inventato per sembrare più sofisticato di quanto sia.
- [x] **Impostazioni riesaminate davvero (le ho aperte e guardate una per una in un
  ambiente di prova, non a occhio).** Risultato onesto: viste dal vivo sono già ordinate
  e pulite (temi/colori con anteprima, interruttori con spiegazione, sezioni divise bene
  - Account, Aspetto, Funzioni, Internet e siti, Notifiche, Privacy e dati, Benessere,
  Computer e app). Un problema vero l'ho trovato e corretto: "Promemoria e notifiche" (il
  nuovo avviso dei promemoria) era finito nella sezione sbagliata, "Computer e app" (per
  sviluppatori col PC), invece che in "Notifiche" dove ora è, insieme all'altro avviso
  già esistente - prima un utente senza PC/account sviluppatore non l'avrebbe mai trovato.
  Non ho trovato altri problemi strutturali che giustifichino di rifare tutto da zero:
  se senti ancora che qualcosa in particolare è scomodo o confuso, dimmi quale pagina/
  impostazione, così lo sistemo mirato invece di rischiare di rompere quello che oggi
  funziona bene.

## 11. Dove si usa Jack

- [ ] **Da provare quando si vuole**: installare davvero scripts/ su un PC Windows (o in
  una cartella diversa dello stesso PC) per controllare che
  installa_jack.bat/avvia_jack.bat funzionino da capo a fondo con i file aggiornati.

## 12. Bug e lag

**Regola fissa per ogni nuova funzione da qui in avanti: l'app non deve mai laggare,
deve restare sempre fluidissima.** Prima di considerare chiusa una funzione nuova, va
controllato che non abbia rallentato l'interfaccia (richieste in parallelo dove possibile,
niente blocchi dell'interfaccia in attesa di risposte lente, niente render inutili).

- [ ] **Da segnalare/raccogliere: cancellare una chat che "torna" dopo un po'.** Il
  codice e' stato riletto a fondo e sembra corretto; puo' essere il ritardo generale di
  rete gia' corretto in parte. Se capita ancora, serve sapere ESATTAMENTE cosa si vede.
- [ ] **Da segnalare/raccogliere: altri casi di lag non ancora specificati.** Servira'
  sapere ESATTAMENTE cosa si stava facendo per riprodurli.
- [ ] **Render che si "addormenta" dopo ~15 minuti di inattivita'** (30-60 secondi per
  risvegliarsi). Si potrebbe evitare con un ping gratuito ogni 10 minuti, ma consuma piu'
  in fretta le ore gratuite mensili di Render: da valutare se conviene.

## 13. Cosa manca del tutto

- [x] **Promemoria/attivita' programmate: fatto e confermato in produzione.** Jack ora
  puo' crearti un promemoria (es. "ricordamelo domani alle 9") e, alla data/ora, ti manda
  una notifica push vera (standard Web Push, gratis, nessuna chiave a pagamento) anche se
  Jack non e' aperto - basta attivarla in Impostazioni → Notifiche. Un controllo sul
  server guarda ogni minuto i promemoria scaduti. Le 3 tabelle Supabase sono state create
  (confermato "Success" sul tuo progetto), le chiavi VAPID sono state rigenerate e messe
  su Render, deploy verde.
- [ ] **Bug trovato in produzione: su Android, dall'icona "app installata" (non da Chrome
  normale), le notifiche risultano del tutto disattivate e grigie nelle impostazioni di
  sistema del telefono - non si possono riaccendere in nessun modo.** Successo sia sul tuo
  telefono che su quello di un collega. Causa probabile: Android a volte installa Jack
  come semplice scorciatoia (shortcut) invece che come "app web" vera e propria (WebAPK),
  e in quel caso il sistema non le assegna un canale di notifiche indipendente, quindi
  resta bloccato per sempre, qualsiasi cosa faccia il sito. **Soluzione pratica per ora:**
  usare Jack da Chrome normale (stessa chat, stesso login, solo senza l'icona sulla Home):
  da li' le notifiche funzionano, perche' le gestisce Chrome e non una "app" a parte. Da
  approfondire se vuoi recuperare anche l'icona: servirebbe capire perche' l'installazione
  non diventa un'app web vera (requisiti PWA/WebAPK di Chrome, es. serve piu' interazione
  con il sito prima di installarlo, o va disinstallata e reinstallata dopo aver cancellato
  i dati del sito in Chrome) - non riproducibile da qui perche' serve un vero telefono
  Android per provare.
- [ ] **Modalita' voce vera (conversazione parlata, non solo vocali).** Oggi: vocale ->
  trascritto -> risposta in testo, letta ad alta voce con la voce robotica del
  telefono/browser. Manca la vera modalita' vocale con voce naturale dell'IA: richiede un
  servizio di sintesi vocale di qualita' (i migliori sono a pagamento; esistono
  alternative gratuite ma piu' robotiche, da valutare).
- [ ] **Modificare un'immagine che gli mandi (non solo generarne una nuova).** Pollinations
  (il servizio gratuito usato) non supporta bene questo tipo di modifica: servirebbe un
  servizio diverso, da valutare.
- [ ] **Collegamenti a servizi esterni (Gmail, Google Calendar, Drive/Documenti, e altre
  app) - richiesto, ricerca fatta, da costruire.** Vuoi poter collegare piu' account
  email (es. due Gmail diversi) e dire cose come "mandami due email, una dall'account X
  e una dall'account Y, entrambe a Z", sempre con conferma esplicita prima di mandare
  davvero (stessa logica delle altre azioni sensibili).

  **Come funziona (OAuth2), in breve:** login una volta per account dentro Jack,
  autorizzazione sulla pagina vera del servizio (non dentro Jack), Jack salva due token
  cifrati (uno per usare l'account, uno per rinnovarlo) - mai la password. Piu' account
  email si collegano fianco a fianco; Jack capisce quale usare da come scrivi.

  **Serve il tuo intervento, nessuno di questi passaggi lo posso fare io:**
  1. Creare gratis un progetto su Google Cloud Console (console.cloud.google.com).
  2. Abilitare Gmail API, Google Calendar API, Google Drive API (gratuite per uso
     personale, quota generosa).
  3. Configurare la schermata di consenso OAuth (nome app, logo, email di contatto).
  4. Creare le credenziali OAuth "Applicazione web": Google da' un Client ID (non
     segreto) e un Client Secret (segreto, va su Render, mai in chat).
  5. Aggiungerti come "utente di test" (fino a 100 persone, gratis, senza la verifica
     ufficiale di Google che richiederebbe settimane). Compromesso: il login va
     rifatto ogni 7 giorni finche' l'app resta in modalita' test - va benissimo per
     uso personale.

  **Appena hai Client ID/Secret su Render**, costruisco: il modulo di login OAuth e i
  token cifrati (piu' account per persona/servizio), una pagina Impostazioni → "Account
  collegati", e gli strumenti invia_email/leggi_email/crea_evento_calendario/
  leggi_prossimi_eventi/crea_documento_google/leggi_documento_google, con conferma
  prima di ogni azione reale.

  **Altre app gratis da aggiungere dopo, in ordine di comodita':** Telegram (il piu'
  facile - solo un bot token gratuito, 2 minuti, nessuna procedura OAuth), Microsoft
  Outlook/Calendar (Microsoft Graph API, gratis), Notion, Trello/Todoist, Dropbox,
  Slack/Discord (tutte API gratuite).
- [ ] **Nessun "canvas"/editor collaborativo** (come Canvas di ChatGPT o Artifacts di
  Claude): scrivere testo/codice in un riquadro a parte modificabile pezzo per pezzo.
  Fattibile gratis ma richiede una nuova parte di interfaccia.
- [ ] **Jack gestisce da solo Render/Supabase (self-management), con conferma esplicita.**
  Nuovi strumenti tipo imposta_variabile_render/esegui_sql_supabase, stessa logica di
  conferma gia' usata per le azioni sul PC: una volta che gli dai una chiave API di Render
  e una di Supabase (generate una volta sola da te, salvate su Render come le altre
  chiavi), Jack puo' da solo mettere variabili d'ambiente, eseguire migrazioni SQL, ecc. -
  niente piu' passaggi manuali come quelli di oggi per le chiavi VAPID.
- [x] **Jack come vero "agente" che implementa funzionalita' intere da solo quando glielo
  chiedi, non solo singole righe: fatto.** Aggiunto un nuovo strumento `pc_cerca_nel_codice`
  (cerca un testo dentro il CONTENUTO dei file, come grep - non solo nei nomi), cosi' Jack
  trova da solo dove intervenire invece di leggere i file alla cieca uno per uno. Alzato il
  limite di passaggi consecutivi concessi quando l'automodifica e' attiva (da 12 a 30), per
  dargli margine di esplorare-leggere-scrivere-verificare su piu' file in una volta sola.
  Aggiunta una guida precisa nel prompt: esplora prima (elenca/cerca file, cerca nel
  codice, imita lo stile gia' presente), leggi per intero prima di modificare, preferisci
  modifiche mirate a riscritture totali, verifica la sintassi con l'esecuzione di codice
  (py_compile) prima di dichiararsi finito, poi riassumi esattamente cosa ha cambiato.
  Testato a fondo tutto cio' che non serve l'intelligenza artificiale vera (la funzione di
  ricerca nel codice, la registrazione dello strumento, che resti senza conferma perche'
  di sola lettura). **Non ancora testato con una vera richiesta AI in autonomia su piu'
  passaggi**: oggi ho esaurito il limite giornaliero gratuito di richieste OpenRouter (circa
  50/giorno) mentre testavo altro - riprova domani a chiedere a Jack di costruire qualcosa
  di piccolo per vedere l'agente in azione dal vivo.
  **Inoltre, su tua richiesta esplicita**: questa capacita' (automodifica del codice) ora
  e' riservata SOLO al tuo account (quello della variabile ADMIN1_USERNAME su Render) - un
  secondo account sviluppatore (es. quello di un collega, ADMIN2) non puo' attivarla ne'
  usarla, anche se tecnicamente e' anche lui "sviluppatore": l'opzione nelle impostazioni
  non gli compare proprio.
  **Limite onesto, non aggirabile**: nessun modello gratuito e' forte quanto quello con
  cui lavoro io in questa sessione - questo resta un tetto di qualita' reale, non
  risolvibile senza spendere. Quello che ho rinforzato e' il PROCESSO che segue: ora deve
  pianificare ad alta voce prima di scrivere, scrivere un file alla volta, TESTARE
  davvero ogni pezzo di logica nuova con casi concreti (non solo controllare che il codice
  compili), rileggersi in modo critico come se controllasse il lavoro di un altro, e
  dire onestamente se qualcosa non e' riuscito a verificarlo - invece di dichiararsi
  finito dopo un solo tentativo. Aiuta parecchio su un modello debole, ma non lo porta al
  livello di un assistente di programmazione vero.
- [ ] **Generare file veri da scaricare** (PDF, Word, Excel, uno zip di codice), non solo
  rispondere dentro la chat.
- [ ] **Routine automatiche ricorrenti**, non solo un promemoria singolo: es. "ogni
  mattina alle 7 mandami meteo e notizie del giorno" senza doverlo richiedere ogni volta.
- [ ] **Selettore automatico di modello**: Jack sceglie da solo un modello gratuito piu'
  "pesante" per domande difficili (codice complesso, ragionamento lungo) e uno piu'
  leggero/veloce per le cose semplici, invece di usarne sempre uno fisso.
- [ ] **Attivazione a voce ("Ehi Jack")** invece di dover toccare il telefono - fattibile
  solo nell'app installata sul PC, non da browser/telefono.
- [ ] **Domotica** (Home Assistant, prese smart, luci) se in futuro ci sono dispositivi
  smart in casa - Jack che controlla la casa, non solo risponde.
- [ ] **Un vero "secondo cervello"**: dati strutturati che Jack tiene per te (spese,
  allenamenti, abitudini) su cui nota pattern e ti avvisa lui stesso, senza che tu debba
  chiedere.
- [ ] **Jack naviga da solo sul web per compiere azioni** (non solo leggere/cercare):
  compilare form, prenotare, confrontare prezzi - sempre con conferma prima di ogni
  azione reale, come gia' fa per il PC.
- [ ] **Leggere scontrini/fatture da foto** e registrarle da solo nel "secondo cervello"
  (spese).
- [ ] **Un vero agente multi-passo per task lunghi**: obiettivo complesso -> piano a step
  -> esecuzione -> aggiornamenti man mano, invece di una risposta sola tutta insieme.
- [ ] **Notizie/riassunto quotidiano su misura**, non solo se richiesto.
- [ ] **OCR da foto di testo scritto a mano** (appunti, lavagne).
- [ ] **Backup automatico periodico dei dati** (non solo "scarica i tuoi dati" a
  richiesta).
- [ ] **Modalita' "studio con me"**: quiz, ripasso a step, spiegazioni progressive.
- [x] **Condivisione pubblica di una conversazione con un link: fatto, serve il tuo
  intervento per attivarlo su Render.** Dal menu di una chat (i 3 puntini) → "Condividi
  (link pubblico)": crea un link che chiunque può aprire per leggere quella conversazione,
  senza account. Se rinomini/scrivi altro nella chat il link si aggiorna da solo; se la
  elimini o la blocchi col PIN, il link smette subito di funzionare; si puo' disattivare
  in ogni momento dallo stesso menu. **Serve il tuo intervento**: nel tuo progetto
  Supabase (SQL Editor) esegui anche la nuova tabella `condivisioni` che ho aggiunto in
  schema.sql (stessa cosa dei promemoria sopra) - senza questo i link non si salvano su
  Render (in locale funziona già, l'ho testato).
