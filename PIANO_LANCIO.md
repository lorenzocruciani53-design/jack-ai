# Piano di lancio di Jack (versione a pagamento)

Stato: bozza del 16 dicembre 2026. Le parti fiscali e legali sono un orientamento,
**non una consulenza**: vanno confermate da un commercialista prima di incassare un euro.

```
 FASE 0        FASE 1              FASE 2           FASE 3              FASE 4        FASE 5
 Decisioni --> Prodotto        --> Beta gratuita --> Legale e fiscale --> Lancio   --> Gestione
 (1 sett.)     definitivo          chiusa            (in parallelo        a pagamento  continua
               (1-3 mesi)          (1 mese)          alla fase 2)
```

---

## FASE 0 · Decisioni da prendere subito

| Decisione | Proposta | Perché |
|---|---|---|
| Cosa si vende | **"Jack Web"**: chat, memoria, PDF/immagini, ricerca web, ragionamento, agenti | È ciò che ha senso dare a sconosciuti |
| Jack Code | **Dal piano Plus in su** (Plus, Pro, Max); non nel piano gratuito | Decisione del 16/12. Per il pubblico va rifatto in modo sicuro: lavora sui file del progetto dell'utente, mai sul tuo computer o su quello di altri |
| Cosa resta solo tuo | Controllo del PC, schermo remoto, WhatsApp | Dati a rischio di persone sconosciute: impossibile renderle sicure per il pubblico |
| Tecnologia | **Restare in Python (FastAPI)**, non rifare in Next.js | Jack funziona già; riscriverlo costa mesi e non porta niente all'utente. Lo schema SQL dei punti già scritto (`web/supabase/...`) vale anche per Python |
| Modelli | **Solo modelli a pagamento** per gli utenti paganti | I modelli gratuiti hanno limiti giornalieri condivisi, spesso usano i dati per addestrarsi e non reggono clienti veri |
| Pagamenti | **Merchant of Record** (Paddle, Lemon Squeezy, Polar o Stripe Managed Payments) invece di Stripe diretto | Il venditore legale diventa lui: gestisce l'IVA di tutti i Paesi. Tu fatturi solo a lui una volta al mese. Costa circa il 5% invece del 1,5%, ma ti toglie la parte fiscale più difficile |

---

## FASE 1 · Prodotto definitivo (tecnico)

### 1.1 Due versioni dallo stesso codice
- **Jack personale** (il tuo PC): tutto acceso, come oggi.
- **Jack Web** (online): le funzioni pericolose spente *nel codice* (non solo nascoste) con un interruttore tipo `JACK_PUBBLICO=1`.

### 1.2 Account veri per tanti utenti
- Oggi gli account sono `ADMIN1/ADMIN2` + tabella `users`. Serve: registrazione con email,
  conferma email, password dimenticata, cancellazione dell'account (obbligatoria per il GDPR).
- Proposta: **Supabase Auth** (fa già tutto questo, gratis fino a 50.000 utenti al mese).
- Ogni dato (chat, memoria, file) legato all'utente, con la Row Level Security già scritta.

### 1.3 Piani e punti (correggere i conti)
Il sistema "punti fissi per messaggio" proposto da Gemini **perde soldi**. Calcolo con
messaggi di media lunghezza (~10.000 token in entrata, ~1.000 in uscita):

| Piano | Prezzo | Uso massimo possibile | Costo API se lo usa tutto |
|---|---|---|---|
| Plus | 20 €/mese | 50 messaggi Sonnet ogni 5 h | ~250 $/mese |
| Max | 200 €/mese | 250 messaggi Opus ogni 5 h | ~2.000 $/mese |

La maggior parte degli utenti usa molto meno, ma bastano pochi utenti molto attivi per andare in perdita. Correzioni:
1. **Punti in base al costo reale**: OpenRouter dice quanto è costata ogni risposta.
   Si prenota una stima prima, poi si scala il costo vero (1 punto = una cifra fissa, es. 0,01 $).
2. **Limite settimanale** oltre a quello di 5 ore (come fa Claude): è ciò che protegge il margine.
3. **Tetto di spesa globale** su OpenRouter (credito prepagato + avviso) per non avere mai sorprese.
4. Prezzi da decidere **dopo la beta**, guardando il costo vero per utente (fase 2).

### 1.4 Hosting e affidabilità
- Render **free** si addormenta dopo 15 minuti: per clienti paganti serve un piano a pagamento
  (circa 7-25 $/mese), Supabase Pro (25 $/mese, backup giornalieri) quando ci sono utenti veri.
- Dominio proprio (es. `jack-ai.it`, ~10-15 €/anno) + email di contatto.
- Log degli errori (es. Sentry, gratuito per piccoli volumi).

### 1.5 Sicurezza (prima di aprire al pubblico)
- Cambiare tutte le chiavi che sono passate in chat in passato (già nel RESOCONTO).
- Limiti di frequenza per IP e per utente, blocco dei file troppo grandi.
- Filtro dei contenuti vietati (le policy di Anthropic/OpenAI valgono anche per i tuoi utenti:
  se un utente abusa, la chiave bloccata è la tua).
- Test: due utenti non devono mai vedere i dati l'uno dell'altro.

---

## FASE 2 · Beta gratuita chiusa (senza partita IVA)

- 10-30 persone invitate, **gratis**, nessun pagamento: si può fare senza partita IVA.
- Scopo: trovare i bug e **misurare quanto costa davvero un utente al mese** per ogni tipo di uso.
- Servono già: informativa privacy e termini (anche in versione beta), perché tratti dati di altri.
- Alla fine: decidere prezzi e limiti con numeri veri.

---

## FASE 3 · Legale e fiscale (Italia)

### 3.1 Commercialista (primo passo, prima di tutto il resto)
Domande da portargli:
1. Regime **forfettario**? (fino a 85.000 €/anno di ricavi; imposta del 5% per i primi 5 anni
   se è un'attività nuova, poi 15%, su una parte dei ricavi)
2. Vendere abbonamenti a una piattaforma è **attività commerciale** (Camera di Commercio,
   INPS commercianti con contributi minimi fissi di alcune migliaia di euro l'anno, anche
   senza guadagni) o **professionale** (INPS gestione separata, in percentuale sul reddito)?
   **Questa scelta cambia moltissimo quanto paghi.**
3. Codice ATECO giusto (es. 62.01 software, 63.1x portali web).
4. Con un Merchant of Record: come si fattura a lui (reverse charge) e cosa resta da fare a me per l'IVA.
5. Scadenze di tasse e contributi (saldo e acconti, di solito a giugno e novembre).

Costo indicativo: apertura partita IVA spesso inclusa, poi ~500-1.200 €/anno per il forfettario.

### 3.2 Documenti obbligatori sul sito
| Documento | Cosa contiene |
|---|---|
| **Informativa privacy (GDPR)** | Chi tratta i dati, quali, perché, quanto a lungo, a chi vanno (Supabase, OpenRouter e i provider dei modelli, il sistema di pagamento), trasferimenti fuori UE, diritti dell'utente |
| **Termini e condizioni** | Cosa offre il servizio, piani, limiti, uso vietato, responsabilità (l'AI può sbagliare), chiusura dell'account |
| **Cookie policy** | Se usi solo cookie tecnici (sessione) basta un'informativa breve, niente banner |
| **Condizioni di abbonamento** | Rinnovo automatico, disdetta facile online, diritto di recesso di 14 giorni (rinunciabile solo con consenso esplicito all'inizio immediato) |
| **Dati del venditore** | Nome, partita IVA, contatto (obbligatori per legge sul sito) |

Strumenti: iubenda (~30-100 €/anno, genera e aggiorna i testi) oppure un avvocato per una revisione.

### 3.3 GDPR in pratica
- Registro dei trattamenti (un documento, anche semplice).
- Accordi di trattamento dati (DPA) con Supabase, OpenRouter, sistema di pagamento: di solito si accettano online.
- Supabase in **regione UE** (Francoforte).
- OpenRouter: impostare di **non usare provider che addestrano sui prompt** (opzione nelle impostazioni privacy).
- Età minima: consiglio 18 anni per i piani a pagamento (14 anni è il minimo in Italia per il consenso ai servizi online).
- Cancellazione dei dati su richiesta e quando si cancella l'account.

### 3.4 AI Act (UE)
- Dire chiaramente all'utente che sta parlando con un'intelligenza artificiale.
- Segnalare come generate dall'AI le immagini che Jack crea.
- Jack non è un sistema "ad alto rischio" (non decide su lavoro, crediti, salute): bastano questi obblighi di trasparenza.

### 3.5 Nome e marchio
- "Jack" è un nome molto comune: controllare su UIBM/EUIPO che non sia già un marchio
  registrato nel settore software/AI prima di investire sul nome (il dominio da solo non protegge).

---

## FASE 4 · Lancio a pagamento

1. Partita IVA aperta, Merchant of Record approvato (chiede sito, documenti legali, prezzi visibili).
2. Pagina prezzi, pagina "Account" con piano, punti, disdetta.
3. Webhook dei pagamenti → aggiorna il piano su Supabase (le funzioni SQL sono già pronte).
4. Prima apertura a pochi utenti (es. quelli della beta con uno sconto), poi pubblico.

## FASE 5 · Gestione continua

- Ogni mese: ricavi vs costi API per piano; correggere limiti/prezzi se un piano perde.
- Tenere i soldi delle tasse da parte appena incassati (regola semplice: ~30% di ogni incasso su un conto separato, finché il commercialista non dà il numero giusto).
- Aggiornare l'elenco dei modelli (OpenRouter cambia spesso).

---

## Costi indicativi prima di guadagnare

| Voce | Costo |
|---|---|
| Hosting (Render + Supabase Pro) | ~35-50 $/mese |
| Dominio | ~15 €/anno |
| Documenti legali (iubenda) | ~30-100 €/anno |
| Commercialista | ~500-1.200 €/anno |
| Contributi INPS (se attività commerciale) | minimi fissi di alcune migliaia di euro/anno: **da chiedere** |
| Credito API per la beta | 50-200 $ |
