# Connettori di Jack

In **Impostazioni › Connettori** ogni persona collega le sue app, anche più account dello stesso
servizio (per esempio Gmail personale e Gmail del lavoro). Jack le usa solo quando glielo chiedi in chat
e, prima di mandare una mail, aggiungere un evento o cambiare qualcosa, chiede sempre la conferma col
pulsante.

Le autorizzazioni (mai le password) stanno **cifrate** nell'account, con una chiave ricavata da
`SECRET_KEY`: se `SECRET_KEY` cambia, i collegamenti vanno rifatti (Jack lo dice da solo).

## Quelli che funzionano subito (MCP)

Notion, Todoist, Dropbox, Canva, Airtable, ClickUp, monday.com, Miro, Calendly, Zapier, Jira e Confluence,
Linear, Figma, Jotform, Wix, Webflow, Hugging Face, Netlify, Vercel, Supabase, Sentry, Cloudflare, più
qualsiasi indirizzo MCP scritto a mano («Connettore personalizzato»).

Non serve configurare niente: Jack si registra da solo presso il servizio (registrazione dinamica OAuth)
e la persona dà il permesso sulla pagina del servizio. Gli strumenti sono quelli che offre il servizio.

## Quelli che servono chiavi (da fare una volta su Render)

Indirizzo di ritorno da registrare ovunque: **`https://jack-ai-koka.onrender.com/connettori/ritorno`**
(se cambi dominio, cambia anche questo). Senza chiavi questi connettori restano nell'elenco come «Presto».

### Gmail, Google Drive, Google Calendar → `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`

Le stesse chiavi accendono anche «Entra con Google».

1. [console.cloud.google.com](https://console.cloud.google.com) › crea un progetto (es. «Jack»).
2. «API e servizi» › «Libreria»: abilita **Gmail API**, **Google Drive API**, **Google Calendar API**.
3. «Schermata consenso OAuth»: tipo **Esterno**, nome «Jack», email di assistenza, link a
   `https://jack-ai-koka.onrender.com/privacy` e `/termini`. Negli ambiti aggiungi:
   `gmail.readonly`, `gmail.compose`, `drive.readonly`, `drive.file`, `calendar.events`, `openid`, `email`.
4. «Credenziali» › «Crea credenziali» › **ID client OAuth** › «Applicazione web». URI di reindirizzamento:
   `https://jack-ai-koka.onrender.com/connettori/ritorno` e `https://jack-ai-koka.onrender.com/auth/google/callback`.
5. Copia ID e segreto su Render (Environment) come `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET`.
6. Stato di pubblicazione:
   - **In produzione** (consigliato): funziona per chiunque, ma finché Google non verifica l'app compare
     l'avviso «Google non ha verificato questa app» (si va avanti con «Avanzate») e valgono al massimo
     100 persone. Gmail e Drive sono ambiti «riservati»: per toglierli dal limite serve la verifica di
     Google con la valutazione di sicurezza.
   - **Test**: solo gli utenti di prova aggiunti a mano, e i collegamenti scadono dopo 7 giorni.

### Spotify → `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`

1. [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) › «Create app».
2. Redirect URI: `https://jack-ai-koka.onrender.com/connettori/ritorno`; API: **Web API**.
3. «Settings»: copia Client ID e Client secret su Render.
4. In modalità sviluppo funziona solo per gli account aggiunti in «User Management»; per aprirla a tutti
   va chiesta l'estensione a Spotify. Far partire la musica da Jack richiede **Spotify Premium**.

### Outlook e OneDrive → `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`

1. [portal.azure.com](https://portal.azure.com) › «Registrazioni app» › «Nuova registrazione».
2. Tipi di account: **account in qualsiasi directory dell'organizzazione e account Microsoft personali**.
3. URI di reindirizzamento, piattaforma **Web**: `https://jack-ai-koka.onrender.com/connettori/ritorno`.
4. «Certificati e segreti» › nuovo segreto client (scade: segnati la data e rinnovalo prima).
5. «Autorizzazioni API» › Microsoft Graph › delegate: `offline_access`, `openid`, `email`, `profile`,
   `User.Read`, `Mail.ReadWrite`, `Mail.Send`, `Calendars.ReadWrite`, `Files.ReadWrite`.
6. Su Render: «ID applicazione (client)» → `MICROSOFT_CLIENT_ID`, il valore del segreto → `MICROSOFT_CLIENT_SECRET`.

## Alexa

Amazon non permette a nessuna app esterna di comandare i dispositivi Echo (niente API pubbliche per
dare ordini ad Alexa o farla parlare). Le strade possibili sono il contrario («Alexa, chiedi a Jack…»,
con una skill da pubblicare sullo sviluppatore Amazon) oppure passare da Home Assistant o Zapier
collegati come connettori.

## App Android

L'app apre le pagine di accesso in Chrome. Alla fine Chrome mostra un **codice di 6 cifre** e il
pulsante «Torna su Jack»: dall'APK nuovo il pulsante riapre l'app e completa da solo; altrimenti si scrive
il codice in Impostazioni › Connettori. Serve perché solo chi ha avviato il collegamento, dentro il suo
account, possa completarlo.
