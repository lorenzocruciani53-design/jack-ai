# Jack su Alexa

Con la skill «Jack» si parla con Jack dagli Echo: «Alexa, apri Jack» e poi si fanno domande, oppure
direttamente «Alexa, chiedi a Jack cosa ho in agenda domani». Jack risponde a voce come in chat, usa le
app collegate in Impostazioni › Connettori (mail, impegni, cose da fare...) e lascia tutto nella chat
«Alexa». Se una risposta richiede più di qualche secondo, Alexa dice che la trovi in chat e arriva una
notifica.

Il codice è in `app/alexa.py` (rotte in `app/main.py`), il pacchetto della skill in `alexa/skill-package/`.
Finché su Render mancano `ALEXA_SKILL_ID` e `ALEXA_CLIENT_SECRET`, in Impostazioni › Connettori Alexa
compare come «Presto».

## Come funziona

- **Collegamento dell'account** (OAuth 2, «Auth Code Grant»): quando si abilita la skill, l'app Alexa apre
  `https://jack-ai-eu.onrender.com/alexa/collega`. Chi non è entrato in Jack fa l'accesso e torna lì da
  solo; poi preme «Consenti». Amazon riceve un codice monouso (vale 5 minuti) e lo scambia su
  `/alexa/token` con i gettoni di Jack. «Scollega Alexa» in Impostazioni › Connettori annulla subito
  tutti i gettoni dati ad Amazon.
- **Richieste della skill** (`POST /alexa`): ognuna è firmata da Amazon. Jack controlla la catena dei
  certificati (scaricata da `s3.amazonaws.com/echo.api/`, emessa per `echo-api.amazon.com`), la firma
  `Signature-256` sul corpo, l'orario (massimo 150 secondi) e l'id della skill. Tutto il resto viene
  rifiutato.
- **Crediti**: ogni domanda consuma un messaggio come in chat; se Jack non risponde il credito torna.

## Da fare una volta (sviluppatore Amazon, gratis)

1. Entra su [developer.amazon.com/alexa/console/ask](https://developer.amazon.com/alexa/console/ask) con un
   account Amazon (lo stesso degli Echo su cui vuoi provarla) › **Create Skill**.
   - Nome: **Jack**; lingua: **Italian (IT)**.
   - Tipo: **Other** › **Custom**; hosting: **Provision your own**; modello: **Start from scratch**.
2. **Build › Interaction Model › JSON Editor**: incolla il contenuto di
   `alexa/skill-package/interactionModels/custom/it-IT.json` › **Save** › **Build skill**.
   Il nome con cui si apre è «jack» (Invocations › Skill Invocation Name).
3. **Build › Endpoint**: **HTTPS**, Default Region `https://jack-ai-eu.onrender.com/alexa`, certificato:
   *«My development endpoint is a sub-domain of a domain that has a wildcard certificate from a certificate
   authority»*. Salva.
4. **Build › Account Linking**: attiva *«Do you allow users to create an account or link to an existing
   account with you?»* e lascia spento *«Allow users to enable skill without account linking»*.
   - Authorization Grant Type: **Auth Code Grant**
   - Your Web Authorization URI: `https://jack-ai-eu.onrender.com/alexa/collega`
   - Access Token URI: `https://jack-ai-eu.onrender.com/alexa/token`
   - Your Client ID: `jack-alexa`
   - Your Secret: una stringa lunga a caso, per esempio da
     `python -c "import secrets; print(secrets.token_urlsafe(32))"` (la stessa va su Render, punto 6)
   - Your Authentication Scheme: **HTTP Basic (Recommended)**
   - Scope: `jack`
   - Domain List e Default Access Token Expiration Time: lasciali vuoti.
   Salva. Gli «Alexa Redirect URLs» che compaiono sotto Jack li accetta già da solo.
5. In alto nella pagina della skill c'è il suo id (**Copy Skill ID**, inizia con `amzn1.ask.skill.`).
6. Su Render › Environment:
   - `ALEXA_SKILL_ID` = l'id del punto 5
   - `ALEXA_CLIENT_SECRET` = il segreto del punto 4
   - `ALEXA_CLIENT_ID` solo se al punto 4 hai scritto un Client ID diverso da `jack-alexa`
   Salva: Render riparte da solo.

## Prova

1. Nella console Amazon, scheda **Test**: «Skill testing is enabled in» › **Development**.
2. Nell'app Amazon Alexa sul telefono (stesso account Amazon): **Più › Skill e giochi › Le tue skill ›
   Sviluppatore** › Jack › **Abilita** › entra in Jack › **Consenti**.
3. Su un Echo: «Alexa, apri Jack» › «che giorno è oggi?». Oppure scrivi le frasi nella scheda Test della
   console. In Jack compare la chat «Alexa» con le domande e le risposte.

## Fatto il 26/12/2026 (cose da sapere)

- La skill «Jack» esiste ed è **in prova**: la usa solo chi è invitato. Finché su Render non c'è `ALEXA_PUBBLICA=1` gli altri
  leggono «Presto» (chi l'ha già collegata la vede collegata). Metterlo il giorno in cui Amazon la approva.
- Nella registrazione da sviluppatore Amazon rifiuta «Jack» come nome dell'attività: va bene «Jack AI».
- Se nell'app Alexa la skill non si trova: **Distribution › Availability › Beta Test** › si aggiunge l'email dell'account Amazon ›
  **Copy link**, da aprire sul telefono. Dura 90 giorni (questa fino al 26/03/2027), poi si riapre.
- Il link attiva la skill ma può non collegare l'account. Nella scheda **Test** si scrive «apri jack»: sullo schermo simulato
  compare un codice QR che apre la pagina «Collegare Alexa a Jack?».

## Pubblicazione (per tutti)

**Distribution**: descrizioni, frasi d'esempio e icone sono già in `alexa/skill-package/skill.json`
(icone in `alexa/skill-package/assets/images/`, 108 e 512 pixel). Informativa privacy:
`https://jack-ai-eu.onrender.com/privacy`, termini: `https://jack-ai-eu.onrender.com/termini`.
Paese: Italia. Poi **Certification › Submit for review**: Amazon prova la skill con l'account di prova
scritto in «Testing instructions» (crea un account di Jack apposta e scrivi lì email e password).

Con l'[ASK CLI](https://developer.amazon.com/docs/smapi/quick-start-alexa-skills-kit-command-line-interface.html)
si può caricare tutto il pacchetto in un colpo (`ask deploy` dalla cartella `alexa/`), ma la console
basta e avanza.

## Limiti

- Amazon non permette a un'app esterna di dare ordini agli Echo o farli parlare quando vuole: si parla
  con Jack dalla skill, non il contrario.
- Alexa aspetta al massimo 8 secondi: le risposte lunghe (ricerche, lavori) arrivano in chat con una
  notifica.
- Il nome «jack» per aprire la skill è una parola sola: se Amazon lo rifiuta in certificazione, si può
  usare «assistente jack» (cambia `invocationName` e la frase d'esempio).
