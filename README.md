# Jack

Assistente AI personale, accessibile da un browser, per 2 account (i "programmatori").
Jack instrada le domande verso modelli AI gratuiti, può fare ricerche sul web, ricorda
le conversazioni tra una sessione e l'altra, e si può usare anche a voce.

Oltre al nucleo (chat, più modelli, ricerca web, voce, login, memoria) Jack ora sa anche
**generare immagini e brevi video animati**. Le fasi successive (siti web, automazione
casa/telefono/PC) si aggiungono sopra questa base, una alla volta.

## Gestione account (i 2 sviluppatori)

I 2 account fissi (gli sviluppatori) possono creare account per altre persone, senza
limiti su loro stessi. Si fa parlando direttamente con Jack in chat (es. "crea un
account per Mario"): Jack chiede le informazioni che mancano, poi — prima di eseguire
davvero l'azione — chiede di riconfermare la propria password tramite un modulo
dedicato (mai scritta in chat, per non lasciarla nella cronologia). Una volta
confermato, Jack genera un **link di invito**: chi lo apre entra già loggato e al
primo accesso può scegliere la sua password (il link è valido 7 giorni e si usa una
sola volta).

Lo stesso vale per bloccare un account (a tempo, es. "per 24 ore", oppure per sempre),
sbloccarlo, eliminarlo o cambiare il limite di messaggi al giorno (di default 40,
in stile "piano gratuito": nessun sistema di pagamento). Un account sviluppatore non
può mai essere bloccato, limitato o eliminato da un altro. C'è anche una pagina dedicata
**"/admin"** (visibile solo ai 2 sviluppatori, link vicino al logout) con l'elenco di
tutti gli account creati (non gli sviluppatori) e pulsanti rapidi per le stesse azioni,
comoda per una visione d'insieme senza passare dalla chat.

**Tutti gli account** (i 2 sviluppatori compresi) hanno una password provvisoria alla
creazione: al primo accesso riuscito, Jack chiede di sceglierne una nuova (obbligatorio,
solo quella prima volta) e poi, una volta sola, di collegare un indirizzo email di
recupero (questo passaggio si può rimandare, e si trova comunque in qualsiasi momento
nel pannello "Aspetto" insieme a quanto tempo hai usato Jack oggi). Chi dimentica la
password clicca "Password dimenticata?" nella pagina di accesso: se l'account ha
un'email collegata, riceve un link via email (valido un'ora, un solo utilizzo) per
sceglierne una nuova. L'invio usa [Resend](https://resend.com) (gratis fino a 100
email/giorno): senza la chiave `RESEND_API_KEY`, questa funzione risponde con un
messaggio che lo spiega invece di bloccarsi, il resto dell'app funziona lo stesso.

I 2 account sviluppatori nascono dalle variabili d'ambiente `ADMIN1/2_*` solo la
primissima volta che l'app parte (se non esistono già nel database): da lì in poi è il
database ad avere l'ultima parola sulla loro password, cambiata al primo accesso come
per chiunque altro. Quelle variabili restano utili solo per "recuperare" un account
sviluppatore se venisse eliminato per sbaglio da un redeploy del database.

## Menu, progetti e blocco con PIN

- **Menu laterale** a scomparsa: sul PC resta aperto o si nasconde con il pulsante in alto;
  quando è nascosto basta portare il mouse sul bordo sinistro per farlo comparire. Sul
  telefono si apre con ☰. In fondo: voce, impostazioni, gestione account, esci.
- **Sezioni**: *Fissati* (progetti e chat fissati), *Progetti*, *Chat*. Le chat create
  dentro un progetto restano nel progetto e non compaiono tra quelle recenti.
- **Menu ⋯** (o tasto destro) su ogni chat: fissa, rinomina, sposta in un progetto,
  blocca con PIN, elimina. Sui progetti: nuova chat, fissa, rinomina e istruzioni, blocca,
  elimina (tenendo o eliminando le chat).
- **Istruzioni di progetto**: Jack le segue in tutte le chat di quel progetto.
- **PIN** (4-8 cifre, creato la prima volta che blocchi qualcosa o da Impostazioni):
  chat e progetti bloccati restano con il titolo nascosto ("Chat bloccata") finché non
  inserisci il PIN, poi per 30 minuti. Il controllo è fatto dal server (non basta
  aggirare la pagina), dopo 5 errori il PIN va in pausa 5 minuti e le chat bloccate non
  vengono mai usate dalla ricerca di Jack nelle conversazioni passate. Il pulsante 🔒 nel
  menu le richiude subito. Il PIN non si può recuperare, quindi ricordalo.
- **Barra di scrittura**: "+" a sinistra (file, foto, video, audio), microfono tutto a
  destra, invio accanto.
- Le chat vuote che lasci aperte senza scrivere vengono scartate da sole.

Per far funzionare progetti e PIN su Supabase rilancia `schema.sql` (aggiunge le tabelle
e le colonne nuove).

## Impostazioni

L'icona ⚙ in basso nel menu laterale apre il pannello Impostazioni, diviso in sezioni:

- **Account**: nome utente, email di recupero, cambio password (chiede quella attuale),
  PIN di blocco, esci, tempo d'uso di oggi.
- **Aspetto**: 4 temi pronti (Caldo, Scuro, Chiaro neutro, Natura) più controlli manuali:
  colori, carattere dell'interfaccia e delle risposte, dimensione del testo, larghezza
  della chat (stretta/media/ampia/piena), spaziatura, forma delle bolle, animazioni
  on/off, ripristino. I colori secondari si calcolano da soli. Queste scelte restano nel
  browser (localStorage): ogni dispositivo ha il suo aspetto.
- **Funzioni**: interruttori per immagini e video, memoria a lungo termine, ricerca nelle
  chat passate, stile delle risposte (brevi/equilibrate/dettagliate), lettura a voce.
  Sono salvati sul server per utente (`app/preferenze.py`) e una funzione spenta non
  viene proprio offerta all'AI come strumento.
- **Internet e siti**: elenco dei siti che Jack può consultare (aggiungi/rimuovi).
- **Notifiche**: avviso del browser quando arriva una risposta e la scheda è in secondo
  piano.
- **Privacy e dati**: vedi e cancella le cose che Jack ricorda di te (una o tutte),
  esporta i tuoi dati, cancella tutte le chat (chiede la password).
- **Benessere**: promemoria di pausa dopo un certo tempo di utilizzo.
- **Computer e app**: installazione come app (PWA) e stato del salvataggio dei dati.
  Il controllo del PC è per ora un segnaposto disabilitato.

Le risposte di Jack sono mostrate in Markdown (titoli, elenchi, tabelle, codice con
pulsante "Copia", link); il rendering non usa mai innerHTML, quindi niente HTML iniettato.

Endpoint nuovi: `GET/PATCH /api/preferenze`, `GET /api/memoria`,
`DELETE /api/memoria/{id}`, `POST /api/memoria/cancella-tutto`, `GET /api/esporta`,
`POST /api/cambia-password`. Su Supabase rilancia `schema.sql` (tabella
`preferenze_utente` e RLS attivo sulle tabelle).

## Come funziona

- **Conversazioni multiple**: barra laterale (si apre/chiude con l'icona ☰) con l'elenco
  delle chat, come ChatGPT/Claude.ai. Si possono rinominare (icona matita) ed eliminare
  (icona cestino). Il titolo si genera da solo guardando l'argomento della conversazione:
  subito al primo messaggio, poi si aggiorna in background solo se cambia davvero
  argomento (non ad ogni messaggio, per non essere ridondante).

- **Backend**: Python (FastAPI)
- **Modelli AI**: [OpenRouter](https://openrouter.ai) — una sola API key gratuita dà accesso
  a diversi modelli gratuiti (Llama, DeepSeek...). **Il modello si sceglie da solo**, non
  l'utente: un'euristica in `app/ai_router.py` (`scegli_modello`) guarda il contenuto del
  messaggio (es. parole o blocchi di codice → modello orientato al codice, altrimenti
  modello generico).
- **Ricerca web**: [DuckDuckGo](https://pypi.org/project/ddgs/), gratis, nessuna chiave.
  **Decide l'AI stessa quando serve**, tramite function calling: il modello riceve uno
  strumento `ricerca_web` e lo richiama di sua iniziativa se la domanda richiede dati
  recenti. Se il modello scelto in quel momento non supporta il function calling, c'è un
  controllo di riserva a parole chiave (`_serve_probabilmente_ricerca`) che fa comunque
  una ricerca quando sembra necessaria.
- **Login**: niente registrazione pubblica, solo account creati dai 2 sviluppatori (vedi
  sopra "Gestione account"). Password salvate solo come hash bcrypt nel database (mai in
  chiaro).
- **Recupero password**: [Resend](https://resend.com) (gratis fino a 100 email/giorno),
  per il link di reset quando qualcuno ha collegato un'email e dimentica la password.
- **Memoria persistente**: [Supabase](https://supabase.com) (database Postgres gratuito),
  una conversazione per riga, salvata per account non per dispositivo (stessa cronologia
  da telefono e PC). Se non configuri Supabase, l'app funziona lo stesso ma le
  conversazioni si perdono quando il server si riavvia.
- **Profilo a lungo termine**: oltre alla cronologia delle singole chat, Jack può salvare
  (strumento `ricorda_informazione`, di sua iniziativa quando è il caso) fatti su un
  utente che restano validi anche in conversazioni future diverse, e può elencarli o
  dimenticarli su richiesta ("cosa ricordi di me?", "dimentica che..."). Può anche
  ricercare per parola chiave in tutte le conversazioni passate di un utente, anche
  quelle non più tra le ultime visibili ("cosa ti avevo detto su...?").
- **Legge qualsiasi link**: se condividi un indirizzo web (o un PDF online), Jack lo apre
  davvero e ne legge il contenuto (strumento `leggi_pagina_web`, `app/webpage.py`) prima
  di risponderti, invece di limitarsi a commentare l'indirizzo. Per sicurezza rifiuta
  indirizzi che puntano alla rete interna del server (es. `localhost`, IP privati).
- **Voce**: Web Speech API del browser (microfono per parlare, sintesi vocale per farti
  rispondere a voce) — gratis, funziona meglio su Chrome/Edge.
- **Allegati**: foto (capite da un modello con visione), documenti PDF/testo (il testo
  viene letto e dato in pasto al modello), messaggi vocali allegati (trascritti con
  [Groq Whisper](https://console.groq.com), gratis, chiave separata), video (Jack lo
  "vede" davvero: estrae alcuni fotogrammi rappresentativi con ffmpeg e trascrive la
  traccia audio con Groq Whisper, poi analizza entrambi insieme).
- **Generazione immagini**: chiedi "generami un'immagine di..." e Jack la crea con
  [Pollinations](https://pollinations.ai) e te la mostra direttamente in chat. Jack
  scrive da solo una descrizione dettagliata (soggetto, luce, inquadratura) e, se non
  chiedi un disegno o un cartone, punta a una fotografia realistica. Se il risultato non
  ti piace, usa "↻ Rigenera" oppure chiedigli di cambiarlo.
  - **Senza chiave** (predefinito): gratis, ma immagini a 768 px, qualità media e un
    piccolo logo "pollinations.ai" in un angolo (fa parte delle condizioni del servizio
    anonimo: Jack non lo ritaglia).
  - **Con una chiave gratuita** (`POLLINATIONS_API_KEY`): immagini più grandi (fino a
    1344 px), modelli migliori e **nessun logo**. Si crea su
    [enter.pollinations.ai/keys](https://enter.pollinations.ai/keys) (accedi, "Create
    key", copia subito il valore che inizia con `sk_`: viene mostrato una volta sola).
    Con `POLLINATIONS_MODEL` puoi scegliere il modello. Se la chiave non è valida o ha
    finito il credito, Jack ripiega da solo sul servizio anonimo.
- **Generazione video**: chiedi "fammi un video di..." e Jack crea un'immagine e la anima
  in un MP4 16:9 di ~9 secondi con un movimento di camera (avvicinamento/panoramica).
  **Non è un filmato con movimento reale**: è un'immagine che si muove. (Montare più
  immagini diverse faceva "trasformare" il soggetto da una all'altra, per questo il
  predefinito è una sola; `VIDEO_NUM_FRAME` > 1 le monta con stacchi dal nero.)
  - **Video vero** (movimento reale, persone e auto che si muovono): lo fanno solo i
    modelli generativi di Pollinations, **tutti a pagamento** (qualche centesimo al
    secondo). Per attivarlo servono `POLLINATIONS_API_KEY`, credito sul tuo account
    Pollinations e `POLLINATIONS_VIDEO_MODEL` (es. `alibaba/wan-2.2-fast`, il più
    economico); durata con `VIDEO_DURATA_SECONDI` (default 5). Se qualcosa non va
    (credito finito, errore) Jack ripiega sul video animato e lo dice.
- **Modifica e rigenera**: passa il mouse su un tuo messaggio e clicca la matita per
  modificarlo e rimandarlo (la conversazione riparte da lì), oppure usa "↻ Rigenera"
  sull'ultima risposta di Jack. Non disponibile per i messaggi con un file allegato.
- Immagini e video generati sono visibili solo a chi ha fatto login. Con Supabase
  restano salvati (tabella `media`); senza, si perdono al riavvio del server.

## Usarlo sul tuo PC (Windows), passo per passo

Non serve nessun server: Jack gira sul tuo computer e lo apri dal browser.

1. **Installa Python** (una volta sola): vai su https://www.python.org/downloads/ ,
   scarica la versione 3.12 e, nell'installer, **metti la spunta su "Add python.exe to
   PATH"** prima di cliccare Install.
2. **Scarica Jack**: su GitHub, nel repository `jack-ai`, clicca **Code → Download ZIP**,
   poi estrai la cartella dove vuoi (es. `Documenti\Jack`).
3. **Fai doppio clic su `installa_jack.bat`**. La prima volta:
   - installa da solo i componenti (un paio di minuti, serve Internet);
   - ti fa 3 domande: nome utente, password provvisoria e la chiave gratuita di
     [OpenRouter](https://openrouter.ai) (sezione "Keys", "Create Key"). Mentre scrivi
     le password o incolli la chiave non vedrai nulla: è normale;
   - crea l'icona **Jack** sul desktop e nel menu Start e apre Jack come **app**, in una
     finestra tutta sua (usa Microsoft Edge o Chrome, già presenti sul PC).
4. Entra con il tuo nome utente: Jack ti chiede di scegliere una nuova password.

Le volte dopo basta il doppio clic sull'icona **Jack**: il server parte da solo in
background e si spegne quando chiudi la finestra. (In alternativa resta `avvia_jack.bat`,
che lo apre in una scheda del browser con una finestra nera da chiudere per spegnerlo.) Account, conversazioni, memoria e immagini restano salvati nella cartella
`dati_locali` (non condividerla: contiene i tuoi dati). Se rifai il download di Jack,
copia dentro la nuova cartella il file `.env` e la cartella `dati_locali` per non perdere
nulla. Se Jack non parte, l'errore compare in un avviso e, in dettaglio, in `dati_locali\jack.log`.

> Jack è raggiungibile solo dal tuo PC (`127.0.0.1`), non da altri dispositivi.
> Con Python 3.14 alcuni componenti potrebbero non avere ancora i pacchetti pronti:
> usa 3.12 o 3.13.

### La finestra di Jack

L'icona «Jack» sul desktop apre una finestra tutta sua (senza barra del browser, estensioni
o menu) usando WebView2 di Windows tramite `pywebview` (`requirements_finestra.txt`,
installato da `installa_jack.bat`). Se non è disponibile ripiega da sola su Edge/Chrome in
modalità app. Se compaiono ancora barre del browser stai aprendo un'altra scorciatoia
(es. un'app «installata» dal browser): disinstallala e usa l'icona creata da `installa_jack.bat`.

### Jack che agisce sul tuo PC

Solo nell'app installata sul computer, solo per gli account sviluppatore, solo dalla
finestra di Jack sul PC stesso (mai da telefono o da altri dispositivi). Si accende in
Impostazioni → Computer e app. Poi puoi scrivere cose come «aprimi Chrome con l'account
Lorenzo e cerca offerte di lavoro» oppure «nel file voti.txt della cartella Scuola cambia
il voto di matematica da 6 a 8». Jack può: aprire siti (anche con un profilo/account di
Chrome, Edge o Brave), aprire cartelle e programmi per nome, cercare, leggere, creare e
modificare file di testo. Quando agisce, sotto la risposta compare l'elenco di cosa ha fatto.

Limiti e sicurezza (applicati dal codice, non dall'AI): niente comandi liberi; i file si
toccano solo nelle cartelle che scegli (di base Desktop, Documenti, Download); mai la
cartella di Jack, chiavi/credenziali (`.ssh`, `.env`, `*.pem`…) o cartelle di sistema;
prima di ogni modifica la versione precedente viene copiata in `dati_locali/backup_pc`.
Conferme: «Solo se modifica» (predefinito: chiede per modificare/creare file e avviare
programmi), «Sempre» o «Mai». Word/PDF/immagini non si possono modificare (solo testo).

### Aggiornamenti automatici

Ogni volta che apri Jack dall'icona, prima di partire controlla su GitHub se c'è una
versione più nuova (`scripts/aggiorna.py`) e, se c'è, scarica i file nuovi sopra quelli
vecchi. **Non tocca mai** `.env`, `dati_locali/` (le tue chat) e `.venv/`. Se manca
Internet o qualcosa va storto, Jack parte comunque con la versione che ha; l'esito è in
`dati_locali\aggiornamenti.log`. Se cambiano i componenti Python li reinstalla da solo.
L'aggiornamento si vede all'apertura successiva (chiudi e riapri Jack).

Il repository è privato, quindi serve **una volta sola** un token GitHub di sola lettura:
GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens →
Generate new token; Repository access: *Only select repositories* → `jack-ai`;
Permissions → Repository permissions → **Contents: Read-only**. Poi doppio clic su
`imposta_aggiornamenti.bat` e incolla il token (non lo vedrai mentre scrivi): viene
salvato solo in `.env` sul tuo PC. Se il repository diventa pubblico il token non serve.

## Setup in locale (per sviluppatori, Linux/Mac)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Poi compila `.env`:

1. **SECRET_KEY**: `python -c "import secrets; print(secrets.token_hex(32))"`
2. **I 2 account**: scegli username a piacere per `ADMIN1_USERNAME` / `ADMIN2_USERNAME`.
   Per la password esegui `python scripts/hash_password.py`, te la chiede in modo
   nascosto e stampa l'hash da metter in `ADMIN1_PASSWORD_HASH` / `ADMIN2_PASSWORD_HASH`.
3. **OPENROUTER_API_KEY**: registrati gratis su [openrouter.ai](https://openrouter.ai),
   sezione "Keys", crea una chiave.
4. **GROQ_API_KEY** (opzionale, solo per trascrivere i messaggi vocali allegati):
   registrati gratis su [console.groq.com](https://console.groq.com), crea una chiave.
5. **SUPABASE_URL / SUPABASE_KEY** (consigliato: senza, chat e account si perdono a ogni
   riavvio del server): crea un progetto gratuito su [supabase.com](https://supabase.com),
   nell'SQL editor incolla ed esegui tutto `schema.sql`, poi in Project Settings → API
   copia "Project URL" (SUPABASE_URL) e la chiave **`service_role`** (SUPABASE_KEY,
   è segreta: non condividerla; `schema.sql` blocca l'accesso a chi ha solo la chiave `anon`).
6. **RESEND_API_KEY** (opzionale, solo per il recupero password via email): registrati
   gratis su [resend.com](https://resend.com), crea una API key.

Avvio:

```bash
uvicorn app.main:app --reload
```

Apri `http://127.0.0.1:8000`.

## Deploy gratuito su Render

Il repository include `render.yaml`: Render legge da lì build/start command e sa quali
variabili d'ambiente chiederti, senza bisogno di configurarle a mano una per una.

1. Prepara prima Supabase (punto 5 qui sopra) e la chiave OpenRouter (punto 1).
2. Vai su [render.com](https://render.com) e registrati con il tuo account GitHub.
3. "New" → "Blueprint", scegli il repository `jack-ai`: Render legge `render.yaml`.
   Ti chiede solo: `ADMIN1_USERNAME` (il tuo nome utente), `ADMIN1_PASSWORD` (una password
   provvisoria: al primo accesso Jack te ne fa scegliere una nuova), `OPENROUTER_API_KEY`,
   `SUPABASE_URL`, `SUPABASE_KEY`. La chiave di sessione la genera Render e l'indirizzo
   del sito Jack lo legge da solo (volendo puoi forzarlo con `SITE_URL`).
   Chiavi facoltative (voce, immagini, email): aggiungile dopo da Environment, vedi
   i punti 3-6 qui sopra.
4. Premi Apply/Deploy e aspetta qualche minuto: l'indirizzo (`...onrender.com`) compare
   in cima alla pagina del servizio. Nota sul piano free: il servizio può "addormentarsi" dopo un periodo di
   inattività e richiedere qualche secondo per risvegliarsi alla richiesta successiva —
   normale, non è un errore.

In alternativa, qualsiasi altro hosting Python (es. Railway) funziona lo stesso: comando
di build `pip install -r requirements.txt`, comando di avvio
`uvicorn app.main:app --host 0.0.0.0 --port $PORT`, stesse variabili d'ambiente.

## Roadmap

- **Fase 1**: chat multi-modello, ricerca web, voce, login, memoria ✅
- **Fase 2**: generazione immagini ✅, generazione video (animazione di immagini) ✅,
  creazione siti web
- **Fase 3**: automazione casa (Home Assistant), telefono (Tasker/Scorciatoie), PC
  — tutto con permesso esplicito, mai accesso non autorizzato
- **Fase 4**: dati finanziari in tempo reale, modulo didattico di cybersecurity

## Limiti da tenere a mente

- **Limite giornaliero gratuito di OpenRouter**: il piano gratuito senza credito
  consente **circa 50 richieste di modello al giorno in tutto** (non per utente, ma per
  l'intero account). Con 2 utenti che chiacchierano un po' si può raggiungere: quando
  succede, Jack lo dice con un messaggio chiaro invece di dare un errore tecnico. Per
  alzare il limite a ~1000/giorno basta aggiungere un piccolo credito (es. 10 $) su
  OpenRouter — resta comunque economico perché i modelli usati sono gratuiti.
  Attenzione anche al fatto che una singola risposta può costare più di una richiesta
  (es. quando Jack usa uno strumento come la ricerca web o la lettura di un link).
- Nessun modello gratuito "conosce perfettamente" ogni campo: per temi delicati
  (finanza, salute, legale) le risposte vanno sempre verificate. In particolare i calcoli
  aritmetici (interessi, rate) possono avere piccoli errori di arrotondamento: usali come
  stima, non come valore esatto.
- **Immagini e video generati**: dipendono dal servizio gratuito Pollinations, che a
  volte è lento o momentaneamente non disponibile (Jack riprova da solo e, se non ci
  riesce, te lo dice). Un'immagine richiede di solito 5-30 secondi. Senza chiave il
  servizio accetta una richiesta alla volta, ravvicinate al massimo ogni ~45 secondi,
  quindi un video può richiedere alcuni minuti; con la chiave è molto più veloce.
- Jack non accede a dispositivi, account o reti senza il permesso esplicito del
  proprietario, e non aiuta ad attaccare sistemi altrui — per design.
- L'analisi video guarda solo alcuni fotogrammi campionati (non ogni istante) più
  l'audio: azioni molto rapide o dettagli visivi tra un fotogramma e l'altro possono
  non essere notati.
- Il profilo a lungo termine ricorda solo ciò che Jack ha scelto di salvare durante le
  conversazioni: non è un riassunto completo e retroattivo di tutto quello che è stato
  detto.


## Jack sul telefono

**Stessa Wi-Fi di casa (consigliato).** Sul computer: Impostazioni → *Computer e app* → *Jack sul telefono* → accendi
*Usa Jack dal telefono*, poi chiudi e riapri Jack. Compaiono un indirizzo (es. `http://192.168.1.20:8000`) e un
codice QR: inquadralo col telefono, accedi con lo stesso nome utente e password. La prima volta Windows chiede se
consentire Jack sulla rete: scegli *Reti private*. Con "Aggiungi a schermata Home" del browser diventa un'icona come un'app.

**Anche fuori casa (facoltativo).** Doppio clic su `telefono_internet.bat`: crea un indirizzo https temporaneo con un
tunnel gratuito Cloudflare (nessun account) che resta attivo finché la finestra è aperta. Su https il telefono può installare Jack come app vera.

**Sicurezza.** Da telefono si può solo chattare: il controllo del computer funziona soltanto dalla finestra di Jack
sul PC stesso (si controllano indirizzo di chi chiama e nome del sito, quindi anche un tunnel non lo sblocca).
Il login blocca per 15 minuti dopo 5 password sbagliate dallo stesso indirizzo (o 15 in totale).

## Risposte in streaming

Il testo appare mentre Jack lo scrive, si vede cosa sta facendo («Cerco sul web…») e il pulsante di invio diventa
**Stop**: se lo premi, la parte già scritta resta nella chat con la nota «risposta interrotta».
