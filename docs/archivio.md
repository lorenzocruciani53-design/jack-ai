# Archivio degli allegati (Cloudflare R2)

Serve per gli allegati grandi: video fino a 2 GB e un'ora, documenti e audio fino a 500 MB.
Senza archivio Jack funziona lo stesso. I file passano dal server e finiscono nel database, come prima,
ma si fermano a **20 MB** per tutti i piani. Anche la pagina Piano mostra 20 MB, così non si promette niente
che non c'è.

## Come si accende (una volta sola, circa 5 minuti)

1. Entra in [dash.cloudflare.com](https://dash.cloudflare.com) con l'account Cloudflare di Jack (lo stesso di
   Workers AI).
2. A sinistra apri **R2 Object Storage**. La prima volta Cloudflare chiede di attivarlo. Serve una carta, anche
   se resti nella parte gratuita.
3. Sempre in R2, apri **Gestisci token API** (Manage API tokens) e poi **Crea token API**:
   - Permessi: **Admin Read & Write**. Serve perché Jack crea da solo il bucket e le sue regole.
   - Il resto lascialo com'è e conferma.
4. Cloudflare mostra **Access Key ID** e **Secret Access Key**. Copiale subito: la seconda non la rivedi più.
5. Su Render, in **Environment** del servizio di Jack, aggiungi:
   - `R2_ACCESS_KEY_ID` = l'Access Key ID;
   - `R2_SECRET_ACCESS_KEY` = la Secret Access Key;
   - `R2_ACCOUNT_ID` = l'ID dell'account Cloudflare. Lo vedi nella pagina di R2, a destra. Se su Render c'è già
     `CLOUDFLARE_ACCOUNT_ID`, questo puoi saltarlo.
6. Salva: Render riavvia Jack.

Il resto lo fa Jack la prima volta che qualcuno allega un file:
- crea il bucket `jack-allegati`;
- dà al browser il permesso di caricarci i file (CORS);
- imposta la pulizia automatica: i video del piano Gratis si cancellano dopo un giorno, i caricamenti lasciati
  a metà dopo un giorno.

Facoltativo:
- `R2_BUCKET`, per un altro nome del bucket;
- `R2_ENDPOINT`, per un bucket nella zona UE: `https://<account>.eu.r2.cloudflarestorage.com`.

## Come funziona

- **Il file non passa dal server.** Il telefono o il computer chiede a Jack un indirizzo per caricarlo, valido
  un'ora e solo per quel file, e lo manda dritto all'archivio, con la barra di avanzamento. Poi manda a Jack
  solo il messaggio.
- **Il file è privato.** Nell'archivio è diviso per utente con un codice segreto, non col nome. Per aprirlo
  Jack controlla che sia tuo e dà un collegamento che scade dopo un'ora.
- **Jack legge il file e salva il testo accanto**: il contenuto di un PDF fino a 1000 pagine, la trascrizione di
  audio e video. Nei messaggi dopo lo rilegge con lo strumento `leggi_allegato`, a pezzi o cercando una parola.
- **Si cancella** quando cancelli la chat o il progetto con le sue chat, e quando elimini l'account.
- I limiti di ogni piano stanno in `app/piani.py` (`ALLEGATI`). Si vedono in Impostazioni › Piano, con quanto
  hai usato oggi e lo spazio occupato.

## Copie di sicurezza del database

- Con database e archivio accesi, ogni notte Jack copia tutte le tabelle nell'archivio, sotto
  `copie-database/<data e ora>/`: per ogni tabella uno o più file `<tabella>-0001.jsonl.gz` (uno ogni 16 MB di righe)
  e, alla fine, `FATTO.json`. **Senza `FATTO.json` la copia è rimasta a metà** (se è troppo grande c'è
  `INCOMPLETA.json`). Se ne tengono 7 (con un database oltre 100 MB se ne fa una ogni tre notti). Il
  contenuto di allegati e immagini create non c'è: solo il loro elenco. Si spegne con `COPIA_DATABASE=0` (codice in `app/backup.py`).
- Quando è stata fatta l'ultima si legge nella riga interna `_copia_database` delle preferenze (`_finita`,
  `_cartella`, `_righe`, `_peso`, ed eventualmente `_errore`).

## Quanto costa

R2 regala ogni mese **10 GB** di spazio, 1 milione di caricamenti e 10 milioni di letture. Scaricare i file non
costa mai. Oltre i 10 GB si pagano circa **0,015 $ al mese per GB**. Un utente Gratis che riempie tutto il suo
1 GB costa circa 1,5 centesimi al mese, uno Max con 100 GB pieni circa 1,5 $.

## Trascrizioni lunghe

Audio e video si trascrivono con Groq, gratis: circa 8 ore di audio al giorno in tutto, per tutti gli utenti
insieme. Se la quota finisce a metà di un file, Jack trascrive la parte che riesce e lo dice nella risposta.
