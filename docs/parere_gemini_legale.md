[gemini-3.8-flash]
Il piano è solido e i calcoli sui costi reali dell'API hanno evitato un disastro finanziario annunciato.

Ecco il quadro legale/tecnico mirato per Jack, dal blocco della beta fino al lancio.

---

### 1. Cosa serve per forza PRIMA di aprire la beta (in ordine di priorità)

Anche se sei un privato senza partita IVA e il servizio è gratuito, **tratti dati personali di cittadini UE**, quindi il GDPR si applica integralmente fin dal primo utente esterno.

1. **Informativa Privacy e Termini d'Uso pubblicati e visibili** (Bloccante): Devono essere accessibili tramite link fisso nel footer di ogni pagina (specie login/registrazione) anche senza autenticazione.
2. **Identificazione del Titolare** (Bloccante): Come persona fisica senza P.IVA, nell'informativa devi inserire nome, cognome e un'email di contatto dedicata (es. `privacy@tuodominio.it`). Non serve l'indirizzo di casa se esponi un canale di contatto telematico diretto, ma l'identità dev'essere chiara.
3. **Consenso esplicito al momento del signup** (Bloccante): Checkbox non pre-spuntata per presa visione privacy policy e accettazione termini d'uso (con limite d'età).
4. **Taglio netto dei modelli AI che si addestrano sui dati** (Bloccante per beta pubblica): I modelli gratuiti (Groq free tier, Pollinations pubblico, endpoint gratuiti OpenRouter) spesso usano i prompt per il training. Per il GDPR questo richiede un consenso specifico separato e un rischio enorme per dati sensibili inseriti in chat. Per la beta usa *solo* endpoint che garantiscono zero-retention / no-training (es. OpenRouter con flag privacy attivo o chiavi API commerciali dirette).
5. **Funzionalità di eliminazione account** (Priorità 2, prima del termine della beta): Diritto alla cancellazione (Art. 17 GDPR).

---

### 2. Punti tecnici da cambiare nell'app

Ecco gli interventi da fare nel codice prima dell'onboarding:

#### A. Registrazione: Checkbox legali ed Età minima (14 o 18 anni)
In Italia l'età minima per il consenso digitale ai sensi dell'Art. 2-quinquies del Codice Privacy è **14 anni** (18 anni se c'è pagamento, ma per la beta bastano 14).
* **Frontend** (`web/index.html` o template di auth):
  Aggiungere nel form di registrazione (e in quello di Google Auth al primo accesso):
  ```html
  <div class="legal-checks">
    <label>
      <input type="checkbox" id="chk-terms" required>
      Dichiaro di avere almeno 14 anni e accetto i <a href="/terms" target="_blank">Termini di Servizio</a> e l'<a href="/privacy" target="_blank">Informativa Privacy</a>.
    </label>
  </div>
  ```
* **Backend** (`server.py` o router auth):
  Non fidarsi solo del client. Verificare che il payload di registrazione includa `accepted_terms: bool` e salvare nel database (`users`):
  `accepted_terms_at: TIMESTAMP WITH TIME ZONE`.

#### B. Eliminazione Account completa (Diritto all'oblio - Art. 17)
Oggi la tabella `users` cancella l'utente, ma spesso restano orfani i file caricati o i vettori di memoria.
* **Database/SQL**: Assicurarsi che le foreign key abbiano `ON DELETE CASCADE`:
  - `chats` -> `messages` -> `CASCADE`
  - `memories` -> `CASCADE`
  - `user_projects` -> `CASCADE`
* **File storage** (Backend Python):
  All'endpoint `DELETE /api/account`:
  1. Cancellare fisicamente i file salvati su disco/bucket associati all'utente (allegati, immagini generate, cartelle Jack Code).
  2. Cancellare la riga da `users` (e da Supabase Auth se usato).

#### C. Export dati (Diritto alla portabilità - Art. 20)
* Endpoint rapido `GET /api/account/export`: Raccoglie in un unico file JSON scaricabile: cronologia chat, messaggi, memorie a lungo termine e profilo. È sufficiente per rispettare l'Art. 20 senza implementazioni complesse.

#### D. Switch modelli AI: Bloccare il training
* Nel backend di chiamata a OpenRouter (`server.py` o modulo LLM):
  Aggiungere gli header obbligatori per garantire la privacy:
  ```python
  headers = {
      "Authorization": f"Bearer {OPENROUTER_API_KEY}",
      "HTTP-Referer": "https://jack-ai.it",
      "X-Title": "Jack AI",
  }
  # Nelle opzioni account di OpenRouter: spuntare "Ignore providers that store prompts"
  ```
  *Nota*: Per Pollinations o modelli terzi non trasparenti, disattivali nella versione pubblica: usa solo provider con DPA chiara.

---

### 3. Struttura dei documenti obbligatori

#### Informativa Privacy (Privacy Policy)
1. **Titolare del Trattamento**: Nome, Cognome, Email di contatto dedicata.
2. **Dati Personali Raccolti**:
   - Dati account: email, username, hash password (o ID Google).
   - Dati di utilizzo: prompt inseriti, cronologia conversazioni, allegati (PDF, immagini, codice).
   - Dati tecnici e memorie: memoria a lungo termine generata dall'AI, preferenze UI.
3. **Finalità e Basi Giuridiche**:
   - Esecuzione del servizio/contratto (fornire la chat e le funzionalità richieste).
   - Legittimo interesse (sicurezza dell'infrastruttura, prevenzione abusi).
4. **Fornitori Terzi e Trasferimento Dati Extra-UE**:
   - Database: Supabase Inc. (regione UE Francoforte, con Standard Contractual Clauses - SCC).
   - Hosting: Render Services Inc. (USA, soggetto a Data Privacy Framework / SCC).
   - Modelli AI: OpenRouter, Anthropic, OpenAI, Google Cloud. Dichiarare esplicitamente: *"I contenuti dei messaggi sono trasmessi ai provider LLM esclusivamente per elaborare la risposta e non vengono usati per l'addestramento dei modelli."*
   - Notifiche ed Email: Resend/Brevo.
5. **Periodo di Conservazione**:
   - Dati conservati fino alla cancellazione dell'account da parte dell'utente.
   - Log tecnici di sicurezza: max 30-90 giorni.
6. **Diritti dell'Utente (GDPR)**:
   - Accesso, rettifica, cancellazione, esportazione, revoca del consenso, reclamo al Garante Privacy.
7. **Cookie e Archiviazione Locale**:
   - Dichiarare l'assenza di cookie di profilazione o tracciamento marketing. Uso esclusivo di token di sessione (cookie tecnici) e `localStorage` per preferenze UI (tema, sidebar). *Nessun cookie banner invasivo richiesto se rimani così.*

#### Termini e Condizioni di Servizio (ToS)
1. **Oggetto e Natura della Beta**:
   - Servizio fornito a titolo gratuito e "così com'è" (as-is), in fase di sviluppo/test. Nessuna garanzia di uptime o continuità.
2. **Requisiti di Accesso**: Età minima (14 anni), veridicità dei dati di registrazione.
3. **Natura delle Risposte AI e Disclaimer (AI Act)**:
   - Avviso esplicito: *"Jack è un'intelligenza artificiale. I contenuti generati possono contenere inesattezze, allucinazioni o errori. L'utente è l'unico responsabile delle decisioni prese sulla base dell'output."*
4. **Uso Consentito e Vietato (Acceptable Use Policy)**:
   - Divieto di reverse engineering, attacchi denial-of-service.
   - Divieto di generazione di contenuti illegali, pedopornografia, incitamento all'odio, armi, malware o tentativi di jailbreak malevolo.
5. **Proprietà Intellettuale**:
   - L'utente mantiene la proprietà dei propri input e output, nei limiti concessi dai termini dei singoli provider AI. Jack AI mantiene la proprietà della piattaforma e del codice.
6. **Limitazione di Responsabilità**:
   - Esclusione di danni diretti o indiretti per perdita dati o interruzioni di servizio durante la beta.
7. **Cancellazione e Sospensione Account**:
   - Facoltà dell'amministratore di bloccare account che abusano del servizio.

---

### 4. Dove serve un professionista

* **iubenda / Termly** (Fattibile in autonomia per la Beta):
  Per la fase beta puoi generare i testi tramite iubenda o Termly integrando i singoli servizi (Supabase, Render, OpenRouter). Copre il 90% delle esigenze finché non c'è scambio di denaro.
* **Avvocato specializzato tech/privacy** (Necessario prima del lancio a pagamento):
  Prima di passare a Merchant of Record e abbonamenti a 20-200€/mese, serve una revisione su:
  1. Clausole di limitazione di responsabilità (se un utente usa Jack Code in produzione e fa danni, devi essere blindato).
  2. Clausola di rinuncia al diritto di recesso di 14 giorni per i beni digitali ad esecuzione immediata (Art. 59 Codice del Consumo).
* **Commercialista** (Priorità assoluta appena finisce la beta):
  La classificazione INPS (Commercianti con ~4.500€/anno fissi vs Gestione Separata senza fissi) determinerà se il progetto è sostenibile nei primi 6 mesi. Non aprire la P.IVA prima di aver quantificato questo aspetto.
