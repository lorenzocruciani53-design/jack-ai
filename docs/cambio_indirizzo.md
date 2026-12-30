# Passare a jack.space (o a un altro indirizzo)

L'indirizzo di oggi, `https://jack-ai-eu.onrender.com`, **resta acceso per sempre**: lo usano le app già installate, i PC
collegati e Alexa. Quello nuovo si aggiunge allo stesso server. L'ordine conta: ogni passo funziona anche se il dopo non è fatto.

## 1. Prima di cambiare: il nome nuovo risponde

1. Comprare il dominio. Su Render, `jack-ai-eu` › Settings › Custom Domains: aggiungerlo, e copiare i valori DNS che dà dove si è comprato.
2. Aspettare il lucchetto (HTTPS), poi aprire `https://jack.space/salute`.
3. Nelle console dei servizi **aggiungere** i ritorni nuovi, senza togliere i vecchi: `/auth/google/callback` e
   `/connettori/ritorno` (Google, Microsoft, Spotify, Slack, GitHub e gli altri: l'elenco è in `docs/connettori.md`).
   Se ci sono: ritorno di Apple, avvisi di Stripe, regole CORS dell'archivio R2.
4. Email: autenticare il dominio nel servizio che le manda, poi cambiare il mittente.

## 2. Si cambia

5. Su Render: `SITE_URL=https://jack.space`. Sito, pagine legali, mappa del sito, email e ritorni degli accessi lo seguono da soli.
   Chi entra dall'indirizzo vecchio continua a funzionare, ma gli accessi con Google finiscono sul nuovo.
6. Provare: accesso con email, con Google, un connettore, un'email di conferma, una notifica.

## 3. Le app

7. Nella **stessa versione** cambiare: `desktop/jack_windows.py` (`INDIRIZZO`), `app/agente_pc.py` (`SERVER_TRASLOCATI`: eu → nuovo, e anche koka → nuovo),
   `app/rotte_code.py` (`JACK_ONLINE`), `app/linux_gnome.py`, `mobile/capacitor.config.json`, `mobile/prepara_android.py` (`SERVER`),
   `mobile/android-extra/IconaAppPlugin.java`, `alexa/skill-package/skill.json`, `.github/workflows/build-windows.yml`,
   `.github/workflows/sveglia.yml`, `scripts/prova_connettori.py`, e le prove `test_notifiche_app.py` e `test_trasloco.py`.
8. Aspettare i pacchetti, firmarli (`scripts/firma_aggiornamenti.py`, `scripts/firma_android.py`) e lasciare qualche giorno perché tutti si aggiornino.

## 4. Per ultimo

9. Su Render: `JACK_TRASLOCO=https://jack.space`. Chi apre Jack dal browser col nome vecchio passa al nuovo; chiamate, PC,
   Alexa e app vecchie restano dove sono (`app/trasloco.py`). Non prima del passo 8: un programma per PC non aggiornato
   si ritroverebbe su un indirizzo che non conosce.

## Cosa nota chi usa Jack

Al primo ingresso dal nome nuovo si rientra una volta, si riaccendono le notifiche del browser e chi aveva messo Jack fra le app
dal browser lo rimette. Le chat ci sono tutte. Le chat temporanee invece stanno solo nel browser, legate all'indirizzo: non passano.
