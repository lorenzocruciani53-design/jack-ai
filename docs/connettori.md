# Connettori di Jack

In **Impostazioni › Connettori** ogni persona collega le sue app, anche più account dello stesso
servizio (per esempio Gmail personale e Gmail del lavoro). Jack le usa solo quando glielo chiedi in chat
e, prima di mandare una mail, aggiungere un evento, creare un file o una playlist o cambiare qualcosa,
chiede sempre la conferma col pulsante.

Le autorizzazioni (mai le password) stanno **cifrate** nell'account, con una chiave ricavata da
`SECRET_KEY`: se `SECRET_KEY` cambia, i collegamenti vanno rifatti (Jack lo dice da solo).

## Cosa fa da solo e cosa chiede

- **Legge senza chiedere**: cerca e legge mail, file, eventi, attività, contatti e note. Di una mail legge
  anche il testo degli allegati (PDF, Word, Excel, PowerPoint, file di testo): al massimo 3 per mail,
  10 MB l'uno e 15 MB in tutto; degli altri dice il nome. Un PDF scansionato (pagine fatte di immagini) da posta e Drive
  non si legge: Jack lo dice e propone di allegarlo in chat, dove ne guarda le prime pagine come foto.
- **Chiede col pulsante**: mandare una mail (le bozze no), aggiungere un evento, aggiungere o spuntare una
  cosa da fare, scrivere una pagina di appunti, creare un documento o un foglio in Drive o in OneDrive,
  creare una playlist. Dove il pulsante non c'è (a voce, nei lavori in sottofondo) queste cose non partono.
- **Servizi MCP**: uno strumento parte senza pulsante solo se si dichiara «di sola lettura» *e* il servizio
  è nel catalogo di Jack. In un connettore personalizzato (indirizzo scritto a mano) quell'etichetta la
  scrive il servizio stesso, quindi Jack chiede comunque; con «Sempre in questa chat» lo chiede una volta.
- Quello che Jack legge dalle app collegate è **riservato**: da quel momento la chat passa solo da servizi
  che non usano i dati per addestrare i modelli.

## Quelli che funzionano subito (MCP)

L'elenco completo è nel codice: `CATALOGO` in `app/connettori.py` e `ALTRE` in `app/catalogo_app.py`. In più, qualsiasi
indirizzo MCP scritto a mano («Connettore personalizzato»).

I servizi cambiano idea: il 25/12/2026 Canva, Dropbox, Figma, Gamma e Intercom non accettavano più Jack, e nell'app
risultavano pronti. **Ogni tanto lanciare `python scripts/prova_connettori.py`** (circa un minuto): dice quali accettano
ancora Jack e aprono la loro pagina d'accesso.

Non serve configurare niente: Jack si registra da solo presso il servizio (registrazione dinamica OAuth)
o, dove si può, mostrando la sua scheda pubblica (`/connettori/jack.json`, Client ID Metadata Document),
e la persona dà il permesso sulla pagina del servizio. Gli strumenti sono quelli che offre il servizio.

**Pubblici, senza account**: Kiwi.com (voli), trivago (hotel), Excalidraw (disegni), DeepWiki (progetti
di GitHub), Microsoft Learn (documentazione). Si collegano con un tocco e non chiedono nessun permesso.

Le icone delle app stanno in `static/connettori/<id>.svg` (o `.png`): loghi ufficiali dei servizi,
puliti (niente script, niente collegamenti esterni). Un'app nuova nel catalogo vuole la sua icona lì,
con lo stesso nome dell'id.

## Quelli che servono chiavi (da fare una volta su Render)

Indirizzo di ritorno da registrare ovunque: **`https://jack-ai-eu.onrender.com/connettori/ritorno`**
(se cambi dominio, cambia anche questo). Senza chiavi questi connettori restano nell'elenco come «Presto».

### Gmail, Drive, Calendar, Attività, Contatti, YouTube → `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`

Le stesse chiavi accendono anche «Entra con Google».

1. [console.cloud.google.com](https://console.cloud.google.com) › crea un progetto (es. «Jack»).
2. «API e servizi» › «Libreria»: abilita **Gmail API**, **Google Drive API**, **Google Calendar API**,
   **Google Tasks API**, **People API** e **YouTube Data API v3**.
3. «Schermata consenso OAuth»: tipo **Esterno**, nome «Jack», email di assistenza, link a
   `https://jack-ai-eu.onrender.com/privacy` e `/termini`. Negli ambiti aggiungi:
   `gmail.readonly`, `gmail.compose`, `drive.readonly`, `drive.file`, `calendar.events`, `tasks`,
   `contacts.readonly`, `contacts.other.readonly`, `youtube.readonly`, `openid`, `email`.
4. «Credenziali» › «Crea credenziali» › **ID client OAuth** › «Applicazione web». URI di reindirizzamento:
   `https://jack-ai-eu.onrender.com/connettori/ritorno` e `https://jack-ai-eu.onrender.com/auth/google/callback`.
5. Copia ID e segreto su Render (Environment) come `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET`.
6. Stato di pubblicazione:
   - **In produzione** (consigliato): funziona per chiunque, ma finché Google non verifica l'app compare
     l'avviso «Google non ha verificato questa app» (si va avanti con «Avanzate») e valgono al massimo
     100 persone. Gmail e Drive sono ambiti «riservati»: per toglierli dal limite serve la verifica di
     Google con la valutazione di sicurezza.
   - **Test**: solo gli utenti di prova aggiunti a mano, e i collegamenti scadono dopo 7 giorni.

### Spotify → `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`

1. [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) › «Create app».
2. Redirect URI: `https://jack-ai-eu.onrender.com/connettori/ritorno`; API: **Web API**.
3. «Settings»: copia Client ID e Client secret su Render.
4. In modalità sviluppo funziona solo per gli account aggiunti in «User Management»; per aprirla a tutti
   va chiesta l'estensione a Spotify. Far partire la musica da Jack richiede **Spotify Premium**.

### Outlook, OneDrive, To Do, OneNote → `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`

1. [portal.azure.com](https://portal.azure.com) › «Registrazioni app» › «Nuova registrazione».
2. Tipi di account: **account in qualsiasi directory dell'organizzazione e account Microsoft personali**.
3. URI di reindirizzamento, piattaforma **Web**: `https://jack-ai-eu.onrender.com/connettori/ritorno`.
4. «Certificati e segreti» › nuovo segreto client (scade: segnati la data e rinnovalo prima).
5. «Autorizzazioni API» › Microsoft Graph › delegate: `offline_access`, `openid`, `email`, `profile`,
   `User.Read`, `Mail.ReadWrite`, `Mail.Send`, `Calendars.ReadWrite`, `Contacts.Read`, `Files.ReadWrite`,
   `Tasks.ReadWrite`, `Notes.ReadWrite`.
6. Su Render: «ID applicazione (client)» → `MICROSOFT_CLIENT_ID`, il valore del segreto → `MICROSOFT_CLIENT_SECRET`.

### Slack, GitHub, Asana, Box, HubSpot → `<NOME>_CLIENT_ID`, `<NOME>_CLIENT_SECRET`

Sono MCP ufficiali che non accettano la registrazione automatica: vogliono un'app registrata da Jack una
volta. In tutti e cinque l'indirizzo di ritorno è `https://jack-ai-eu.onrender.com/connettori/ritorno`;
i permessi li chiede Jack stesso al momento del collegamento (quelli che dichiara il servizio).

- **Slack** (`SLACK_CLIENT_ID`, `SLACK_CLIENT_SECRET`): [api.slack.com/apps](https://api.slack.com/apps) ›
  «Create New App» › «From scratch» › «OAuth & Permissions»: aggiungi il Redirect URL; «Basic Information»:
  Client ID e Client Secret. Segui la guida di Slack per i client MCP se chiede di attivare altro.
- **GitHub** (`GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`): [github.com/settings/developers](https://github.com/settings/developers)
  › «OAuth Apps» › «New OAuth App»: Homepage `https://jack-ai-eu.onrender.com`, Authorization callback URL
  quello sopra; poi «Generate a new client secret».
- **Asana** (`ASANA_CLIENT_ID`, `ASANA_CLIENT_SECRET`): [app.asana.com/0/my-apps](https://app.asana.com/0/my-apps)
  › «Create new app» › «OAuth»: aggiungi il Redirect URL e copia Client ID e Client secret.
- **Box** (`BOX_CLIENT_ID`, `BOX_CLIENT_SECRET`): [developer.box.com](https://developer.box.com) › «My Apps» ›
  «Create Platform App» › autenticazione dell'utente (OAuth 2.0) › «Configuration»: Redirect URI, Client ID,
  Client Secret.
- **HubSpot** (`HUBSPOT_CLIENT_ID`, `HUBSPOT_CLIENT_SECRET`): [developers.hubspot.com](https://developers.hubspot.com)
  › crea un'app per il server MCP di HubSpot con il Redirect URL sopra e copia Client ID e Client secret.

- **Canva, Dropbox, Figma, Gamma, Intercom** (`CANVA_`, `DROPBOX_`, `FIGMA_`, `GAMMA_`, `INTERCOM_`…): accettano solo
  programmi approvati da loro. Va chiesto al servizio di accettare Jack, poi si mettono le chiavi che danno.
- **WhatsApp Business e pubblicità di Instagram e Facebook** (`META_CLIENT_ID`, `META_CLIENT_SECRET`):
  [developers.facebook.com](https://developers.facebook.com), app di tipo azienda. Meta chiede la verifica dell'azienda.
- **X, Discord, Zoom, DocuSign** (`X_`, `DISCORD_`, `ZOOM_`, `DOCUSIGN_`…): un'app nel loro sito per sviluppatori.
  Mai provati con una chiave vera.

Finché le due chiavi di un servizio non ci sono, quel servizio resta «Presto». La chiave di Jack non
finisce mai nei dati delle persone: si rilegge dalla configurazione a ogni rinnovo dell'accesso.

## Alexa

Il contrario di un'app collegata: dagli Echo si parla con Jack («Alexa, apri Jack»). Si attiva con
`ALEXA_SKILL_ID` e `ALEXA_CLIENT_SECRET` dopo aver creato la skill: tutti i passi sono in
[docs/alexa.md](alexa.md). Amazon non permette invece a un'app esterna di comandare gli Echo.

## App Android

L'app apre le pagine di accesso in Chrome. Alla fine Chrome mostra un **codice di 6 cifre** e il
pulsante «Torna su Jack»: dall'APK nuovo il pulsante riapre l'app e completa da solo; altrimenti si scrive
il codice in Impostazioni › Connettori. Serve perché solo chi ha avviato il collegamento, dentro il suo
account, possa completarlo.

## Prima di aprire a tutti (passi fuori dal codice)

- **Google**: chiedere la verifica dell'app. Fino ad allora chi collega Gmail o Drive vede l'avviso «app
  non verificata» e si collegano al massimo 100 persone (vedi sopra, punto 6).
- **Spotify**: chiedere l'estensione. In modalità sviluppo entrano solo gli account aggiunti a mano.
- **Microsoft**: il segreto client scade. Segnare la data e metterne uno nuovo su Render prima.
- **Alexa**: la skill funziona per tutti solo dopo la certificazione di Amazon ([docs/alexa.md](alexa.md)).
- **Cambio di dominio**: l'indirizzo di ritorno `…/connettori/ritorno` è registrato presso ogni servizio
  (Google, dove c'è anche `…/auth/google/callback`, Spotify, Microsoft, Slack, GitHub, Asana, Box, HubSpot),
  e la skill di Alexa ha i suoi (`…/alexa`, `…/alexa/collega`, `…/alexa/token`): vanno cambiati tutti,
  altrimenti i collegamenti danno errore.
- **Nomi delle chiavi su Render**: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `SPOTIFY_CLIENT_ID`,
  `SPOTIFY_CLIENT_SECRET`, `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, `ALEXA_SKILL_ID`,
  `ALEXA_CLIENT_SECRET`, e per Slack, GitHub, Asana, Box e HubSpot `<NOME>_CLIENT_ID` e
  `<NOME>_CLIENT_SECRET`. Un servizio senza le sue chiavi resta «Presto».
- **Tenere fermo** `SECRET_KEY`: con una chiave diversa tutti i collegamenti vanno rifatti.
