# Il Jack di prova

Un secondo Jack, uguale a quello vero ma con un **database suo**. Serve per provare una modifica prima di
pubblicarla per tutti. In alto, su ogni pagina, c'è una piccola etichetta arancione **«Jack di prova»**, così
non lo confondi con quello vero.

Il Jack di prova non può toccare niente di vero:

- **non parte** se gli dai il database del Jack vero, la chiave di Stripe dei soldi veri (`sk_live_`) o l'archivio
  dei file del Jack vero. Nei log di Render trovi il motivo: «Jack di prova, non parto: …»;
- il database vero, appena il Jack vero si riavvia con questo codice, ha dentro un segno «vero». Il Jack di prova
  lo legge e non parte, anche se un indirizzo è copiato male;
- le **email** partono solo verso il tuo indirizzo di prova (`EMAIL_PROVA`). Le altre non partono: nei log trovi
  l'oggetto e i link, utili per confermare gli account finti;
- le **notifiche** arrivano solo all'account che ha come email `EMAIL_PROVA`;
- i lavori a orario (buongiorno, promemoria, Jack che si fa vivo, copia per email, «Jack ti chiama») girano come
  sul Jack vero, ma quello che manderebbero fuori si ferma qui sopra;
- i **pagamenti** funzionano solo con le chiavi di prova di Stripe (`sk_test_`);
- Google e gli altri motori di ricerca non lo mettono nei risultati.

## Attenzione alle ore gratuite di Render

Render gratis dà **750 ore al mese per tutto l'account**, non per ogni servizio. Il Jack vero, sveglio giorno e
notte, ne usa da solo circa 744. Se le ore finiscono, Render **spegne tutti i servizi gratuiti fino al mese dopo,
anche il Jack vero**.

Il Jack di prova si addormenta da solo dopo 15 minuti senza visite, e mentre dorme non consuma ore. Però:

- quando hai finito di provare, su Render apri **jack-prova** › **Settings** › **Suspend Web Service**. La volta
  dopo premi **Resume**;
- non aggiungerlo a `sveglia.yml` e non collegarci il PC (Jack Code): lo terrebbero sveglio;
- la soluzione tranquilla è il Jack vero sul piano a pagamento di Render (Starter): lì le ore non contano più, e il
  Jack di prova può restare acceso quanto vuoi.

## Una volta sola (circa 20 minuti)

### 1. Il database di prova (Supabase, gratis)

1. Entra in [supabase.com](https://supabase.com) con l'account di Jack. Un account gratuito può avere 2 progetti.
2. **New project**. Nome: `jack-prova`. Regione: **Central EU (Frankfurt)**. Scegli una password e conservala.
3. Quando il progetto è pronto apri **SQL Editor**, incolla **tutto** il file `schema.sql` (è nella cartella
   principale di Jack) e premi **Run**. Crea tutte le tabelle, vuote.
4. Apri **Project Settings** › **API** (o **Data API** e **API Keys**). Copia:
   - **Project URL**: va in `SUPABASE_URL`;
   - la **Secret key** (comincia con `sb_secret_`; la vecchia si chiama `service_role`): va in `SUPABASE_KEY`.

### 2. Il ramo «prova» su GitHub

Il Jack di prova prende il codice dal ramo `prova`, non da `main`. Così una modifica arriva prima lì, e solo dopo
sul Jack vero. Per crearlo basta dire a Claude: «crea il ramo prova». Oppure, dalla cartella di Jack:

```
git push origin main:prova
```

### 3. Il servizio su Render

Si crea a mano, una volta sola (non sta in `render.yaml` apposta: se il Jack vero è collegato a un Blueprint,
Render lo creerebbe da solo a ogni aggiornamento). **New** › **Web Service** › il repository di Jack, poi:

- Name: `jack-prova` · Region: **Frankfurt** · Branch: `prova` · Instance type: **Free**;
- Build Command: `pip install -r requirements.txt`;
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

### 4. Le chiavi del Jack di prova

In **jack-prova** › **Environment** scrivi queste. Puoi incollarle tutte insieme con **Add from .env**.

| Nome | Cosa ci va |
|---|---|
| `JACK_AMBIENTE` | `prova` |
| `SECRET_KEY` | una frase casuale lunga, **diversa** da quella del Jack vero |
| `SUPABASE_URL`, `SUPABASE_KEY` | quelle del progetto **jack-prova** (punto 1) |
| `SUPABASE_URL_VERO` | l'indirizzo del database **vero**: lo trovi in `SUPABASE_URL` del servizio jack-ai-eu. Serve solo per controllo |
| `EMAIL_PROVA` | la tua email: è l'unica a cui il Jack di prova scrive |
| `STRIPE_SECRET_KEY` | facoltativa. Solo **`sk_test_…`**: su Stripe accendi **Test mode** e copia la Secret key |
| `STRIPE_WEBHOOK_SECRET` | facoltativa. Il `whsec_…` di un webhook **in Test mode** verso `https://<indirizzo di jack-prova>/api/pagamenti/stripe` |
| `OPENROUTER_API_KEY`, `MISTRAL_API_KEY`, `GROQ_API_KEY` | le stesse del Jack vero vanno bene, ma le risposte gratuite del giorno sono in comune: tante prove le tolgono al Jack vero. Meglio chiavi nuove, a parte |
| `ANTHROPIC_API_KEY` | facoltativa e **a pagamento**. Se la metti, metti anche `CLAUDE_TETTO_MESE` = `2` e `CLAUDE_TETTO_PROVE` = `1` |
| `BREVO_API_KEY`, `EMAIL_MITTENTE` | le stesse del Jack vero vanno bene: le email partono comunque solo verso `EMAIL_PROVA` |
| `SITE_NAME` | `Jack` |
| `PYTHON_VERSION` | `3.12.7` |

**Mai** sul Jack di prova:

- la chiave Stripe `sk_live_…`;
- `SUPABASE_URL` e `SUPABASE_KEY` del Jack vero;
- `R2_BUCKET` = `jack-allegati`: le chiavi R2 puoi metterle, il Jack di prova usa da solo un archivio a parte
  (`jack-prova-allegati`);
- `JACK_TRASLOCO` e `JACK_PERSONALE`.

L'accesso con Google e i connettori sono facoltativi. Se li vuoi, nelle loro console aggiungi anche l'indirizzo
del Jack di prova tra quelli permessi.

### 5. La prima apertura

Render pubblica e ti dà l'indirizzo, per esempio `https://jack-prova.onrender.com`. Aprilo: in alto vedi
l'etichetta «Jack di prova». Registrati con l'email di `EMAIL_PROVA`: è un account nuovo, nel database di prova.

Se il servizio non parte, apri **Logs**: la riga «Jack di prova, non parto: …» dice cosa sistemare.

## Ogni giorno

1. **Mandare una modifica sul Jack di prova.** Di' a Claude: «mettila sul Jack di prova». Oppure, dalla cartella
   di Jack:

   ```
   git push -f origin HEAD:prova
   ```

   Render la pubblica da solo in 2 o 3 minuti. Il Jack vero non cambia.
2. **Provare.** La prima apertura dopo una pausa ci mette 30-60 secondi: il Jack di prova si stava riposando.
3. **Se va bene**, la modifica va su `main` come sempre e arriva al Jack vero. Se non va, si corregge e si rimanda
   sul ramo `prova`.
4. **Quando hai finito**: **Suspend** su Render (vedi «Attenzione alle ore gratuite»).

Da sapere:

- le email agli account finti non partono. In **Logs** trovi «[prova] email non mandata…» con il link di conferma:
  aprilo e l'account è confermato;
- per pagare in prova usa la carta di prova di Stripe `4242 4242 4242 4242`, una data futura qualsiasi e un CVC
  qualsiasi. Non si muovono soldi;
- Supabase gratis mette in pausa un progetto fermo da 7 giorni. Se il Jack di prova dice che il database non
  risponde, apri il progetto su Supabase e premi **Restore**;
- quando nel codice arriva una tabella o una colonna nuova, la riga va eseguita nell'SQL Editor di **tutti e due**
  i database (si trova in fondo a `schema.sql`).
