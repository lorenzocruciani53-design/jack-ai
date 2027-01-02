# Motori AI di Jack: quale intelligenza artificiale per ogni lavoro

Aggiornato a dicembre 2026.
Le classifiche e i prezzi dei motori non Claude vengono da siti terzi che spesso non vanno d'accordo
tra loro. Prima di attivare un motore a pagamento, controlla il prezzo sul sito ufficiale del fornitore.
I prezzi Claude sono quelli ufficiali di Anthropic.

## 1. Come funzionano i motori, in parole semplici

| Tipo di motore | Cosa fa | Come si paga |
|---|---|---|
| **Modello di testo** | Legge e scrive testo un pezzetto alla volta (chat, codice, ragionamento). Più è grande, più è bravo, ma è anche più caro e più lento. Quelli "da ragionamento" pensano prima di rispondere. | A "token", circa ¾ di parola. Si paga di più per le parole che scrive che per quelle che legge. |
| **Modello di immagini** | Parte da un'immagine fatta di puntini a caso e la ripulisce passo dopo passo seguendo la descrizione, finché diventa la foto chiesta. | A immagine. |
| **Modello video** | Come quello delle immagini, ma anche nel tempo: tante immagini coerenti una dopo l'altra. È il lavoro più caro. | A secondo di video. |
| **Voce che parla** | Trasforma il testo in voce. | A caratteri letti. |
| **Voce che ascolta** | Trasforma la voce in testo (dettatura). | A minuto di audio. |
| **Musica** | Crea una canzone o una base musicale dalla descrizione. | A canzone o a minuto. |
| **Memoria per significato** | Trasforma le frasi in numeri, così Jack ritrova le cose simili anche se scritte con parole diverse. | Quasi niente. |
| **Agente** (Jack Code, uso del PC) | Un modello di testo che usa strumenti in un ciclo: guarda, decide, agisce, ricontrolla, finché il lavoro è finito. | Come il testo, ma consuma molto di più, perché fa tanti giri. |

## 2. La regola di Jack: smistare

Jack non usa un solo motore. Prima capisce **che tipo di lavoro** gli chiedi, poi lo passa al motore
più adatto. Per il testo sceglie anche **quanto è difficile**:

- domanda facile: modello veloce ed economico;
- lavoro difficile: modello forte;
- piano Gratis: solo motori gratuiti, che costano 0 €.

Ogni lavoro a pagamento consuma crediti (1 credito = 0,001 $ di costo vero) dalla settimana e, con Plus e Pro, dalle ore (6 e 4).

## 3. Tabella: ogni lavoro e il suo motore

Qui ci sono due tabelle. La **3a** dice quello che **il codice fa oggi**. La **3b** è **il progetto**: dove si
vuole arrivare, con idee che nel codice non ci sono ancora. Dove non vanno d'accordo, vale la 3a.

### 3a. Oggi nel codice (controllato sul codice il 22/12/2026)

I nomi veri dei modelli stanno in cima a `app/ai_router.py` e in `app/provider_claude.py`, `app/voce.py`,
`app/voce_veloce.py`, `app/generatore.py`, `app/modifica_foto.py`, `app/memoria_semantica.py` e
`app/interprete.py`: quando cambiano lì, questa tabella va aggiornata.

- **Plus, Pro e Max usano gli stessi modelli** (anche in prova): tra i piani cambiano i crediti e i limiti,
  non il modello.
- **Claude risponde solo a chi ha un piano e crediti che bastano**, se la chiave c'è e il tetto di spesa del mese
  non è superato. Se no rispondono i modelli gratuiti, gli stessi di Gratis.
- **Quanto è difficile** una richiesta lo decide il vigile (`app/ragionamento.py`), con un voto da 0 a 3: con 2 o 3
  è una «domanda difficile», qualunque sia l'argomento.
- **Dopo due errori di fila** con gli strumenti si passa al modello più forte: Opus 5.6 per chi paga, Nemotron 3
  Ultra per gli altri.

| Lavoro | Gratis (e chi paga, quando Claude non può rispondere) | Plus, Pro e Max |
|---|---|---|
| **Chat di tutti i giorni** | La migliore per il campo della domanda: vedi «La scelta per campo» qui sotto | Plus: Claude Haiku 5.5. Pro e Max: Claude Sonnet 5.6 (vedi «Modelli per piano» qui sotto) |
| **Codice in chat** | Nemotron 3 Ultra su NVIDIA, che pensa un attimo; poi GLM 5.3, Super VL, Gemma 4 | Claude Haiku 5.5 |
| **Testi da scrivere bene** (lettere, email, temi, traduzioni) | Nemotron 3 Ultra su NVIDIA; poi Gemma 4 26B su Cloudflare | Claude Haiku 5.5 |
| **Domande difficili** (voto 2 o 3) | Nemotron 3 Ultra, che pensa prima di rispondere; gpt-oss-120b su Groq dà il secondo parere e, sui conti e sulle decisioni, risolve il problema per conto suo | Dipende dal piano: vedi «Modelli per piano» qui sotto. Il pensiero è «medio» col voto 2, «alto» col voto 3. Con Claude il secondo parere non parte |
| **Lavori in sottofondo** | Nemotron 3 Ultra, pensiero «alto» | Claude Opus 5.6, pensiero «alto» |
| **Jack Code e uso del PC** | Gratis non ha Jack Code (parte da Plus). Chi paga, se Claude non può rispondere: Nemotron 3 Ultra | Claude Haiku 5.5; Opus 5.6 col voto 2 o 3, o dopo due errori di fila |
| **Leggere una foto** | Gemma 4 26B su Cloudflare, poi Nemotron 3.5 Super VL su NVIDIA (per lo schermo del PC al contrario); di riserva Gemma 4 31B e Particle-1. Senza strumenti | Claude Haiku 5.5, senza strumenti |
| **PDF e documenti** | Il testo lo estrae il programma di Jack; lo legge il modello della chat | Uguale, col modello della chat di chi paga |
| **Ricerca sul web e notizie** | Ricerca gratuita di Jack + il modello della chat | Uguale, col modello della chat di chi paga |
| **Creare immagini** | FLUX.2 klein 4B e FLUX.1 schnell su Cloudflare, fino a un tetto al giorno per tutto Jack; poi Pollinations (flux) | FLUX 3.1 per le foto di tutti i giorni, GPT Image 2.6 per scritte, loghi e «fammela al massimo»: vedi «Foto top» qui sotto. Senza le chiavi, uguale a Gratis |
| **Modificare foto** | FLUX.2 klein 4B su Cloudflare | GPT Image 2.5, o 2.6 quando serve il massimo; senza la chiave, uguale a Gratis |
| **Creare video** | Spenti (vedi più sotto) | Spenti |
| **Voce che parla** | 8 voci di Google (Gemini TTS); di riserva le voci gratuite di Edge (edge-tts) | Uguale |
| **Voce che ascolta** (dettatura) | Whisper su Groq; di riserva Whisper su Cloudflare | Uguale |
| **Conversazione a voce** | gpt-oss-120b, poi Qwen 3.8 27B, su Groq; se servono strumenti, il percorso normale coi modelli gratuiti | Uguale: a voce non c'è differenza tra i piani |
| **Interprete a tavola** | Llama 3.3 70B su Cloudflare, poi gpt-oss-120b su Groq, poi Gemini Flash (solo con `GOOGLE_A_PAGAMENTO=1`); voci di Edge | Uguale |
| **Presentazioni, documenti, fogli di calcolo** | Il modello della chat scrive il contenuto, il programma di Jack crea il file | Uguale, col modello della chat di chi paga |
| **Memoria e ricerca nelle chat passate** | bge-m3 su Cloudflare | Uguale |
| **Titoli delle chat, riassunti, Assistenza, lavagna** | Nemotron 3.5 Lightning con le riserve gratuite | Uguale: mai Claude, non costa crediti |
| **Musica** | Non c'è | Non c'è |
| **Consiglio dei modelli** | Non c'è | Non c'è |

**La scelta per campo (22/12/2026, `app/campi.py` e `app/scelta_ai.py`).** Prima quasi ogni messaggio andava alla stessa AI
piccola (Lightning), che per sbagliare meno pensava 8 secondi prima della prima parola, e la si chiedeva a OpenRouter, che dà 50
risposte al giorno per tutto Jack: alle 12 del 22/12 ne aveva già usate 49. Su 390 messaggi scritti come li scrive la gente
arrivavano all'AI brava 7 richieste di codice su 30, 2 testi su 30 e nessuna domanda di salute o di legge.

Adesso Jack capisce prima **che cosa vuole chi scrive**, tra 13 campi, in meno di un millesimo di secondo e senza chiedere a
nessuna AI: regole, un piccolo modello imparato da mille esempi e, quando c'è, il significato del messaggio (lo stesso vettore
che serve a cercare nelle chat passate). Misurato su 195 messaggi scritti da altri e mai usati per insegnare: 91% giusti senza
rete, 96% col significato, 27 seguiti su 30 («rendila più corta»). Per insegnargli un caso nuovo: una riga in
`scripts/campi/esempi.txt`, poi `scripts/campi/allena.py`.

Ogni campo ha la sua **scaletta** (`CLASSIFICA` in `app/scelta_ai.py`: è l'unico posto da toccare per cambiare chi risponde):

| Campo | Prima | Poi |
|---|---|---|
| Chiacchiera, idee | Ultra, diretta | Gemma 4, Super VL, Qwen |
| Domande, ricette e istruzioni, riassunti | Ultra, diretta | Super VL, Gemma 4 |
| Notizie e meteo, azioni | Ultra, diretta | Gemma 4, Qwen o gpt-oss, Super VL |
| Conti | Ultra, pensa un attimo | Super VL, gpt-oss, Gemma 4 |
| Consigli; salute, legge e soldi | Ultra, pensa un attimo | Super VL, Gemma 4, gpt-oss |
| Testi | Ultra, diretta | Gemma 4, Super VL, Qwen |
| Traduzioni | Ultra, pensa un attimo | Gemma 4, Super VL, Qwen |
| Codice | Ultra, pensa un attimo | GLM 5.3, Super VL, Gemma 4, Qwen |
| Domande da 3, lavori lunghi, «non l'hai fatto!» | Ultra, pensa | Super VL, GLM 5.3 e gpt-oss, pensando a lungo |
| Bozze di siti e app | gpt-oss, pensa un attimo | Qwen, Super VL, Gemma 4, Ultra |
| Siti finiti | Super VL, diretta | Ultra, Gemma 4, gpt-oss, Qwen |
| Codice di app e giochi | gpt-oss, pensa un attimo | Ultra, GLM 5.3, Super VL, Qwen |
| Domanda ragionata a fondo e ricerca completa: chi scrive | Super VL, pensa un attimo | Ultra, Gemma 4, GLM 5.3, gpt-oss |

Le prove del 22/12, dalla strada vera di Jack (tra parentesi il tempo tipico prima della prima parola):

| AI | 31 domande in tutti i campi | 30 trappole | Strumento giusto | Codice con prove vere |
|---|---|---|---|---|
| Ultra diretta | 30 (2,0 s) | 29 (1,6 s) | 15 su 16 | 8 su 8 |
| Ultra che pensa | 29 (2,4 s) | 30 (3,0 s) | – | 8 su 8 |
| Super VL diretta | 27 (2,0 s) | 30 (1,6 s) | 12 su 16 | 8 su 8 |
| Super VL che pensa | 31 (13,9 s) | – | – | 2 su 2 |
| Gemma 4 26B diretta | 17 su 18 (1,0 s) | 11 su 12 | 13 su 16 | 7 su 7 |
| Lightning che pensa (quella di prima) | 30 (8,3 s) | – | – | 2 su 2 |

Sono prove piccole: dicono chi va bene, non chi è meglio di un soffio. Per i consigli, la salute, la legge, i testi e le
traduzioni le risposte sono state lette senza sapere chi le aveva scritte: lì Ultra è stata la più precisa.

GLM 5.3 sulla carta è la gratuita più forte nel codice, ma sta solo su OpenRouter e nell'unica prova riuscita ci ha messo 21
secondi: finché non si prova meglio (di notte, quando le 50 risposte ripartono) resta seconda.

- **Siti, app e giochi (23/12/2026, `app/opere.py` e `app/siti.py`).** Le AI gratuite scrivono bene i pezzi, non le pagine intere:
  a chiedere «il sito finito» ricopiavano la bozza, e nei giochi mettevano i comandi sopra le scritte. Per questo il disegno lo
  fa sempre il programma (dodici stili, e per le app uno scheletro con punteggi, schermo di gioco, frecce e memoria:
  `static/app-fatte.*`), all'AI si chiede solo quello che manca, sezione per sezione, un'altra AI rilegge, e un'app si prova da
  sola (errori, comandi sopra le scritte, bottoni toccati) prima di farsi vedere: se qualcosa non va torna a chi l'ha scritta, due
  volte al massimo. Misurato: bozze in 2-3 secondi, un gioco in 3-5, un sito di sei sezioni in 15-25.
- **Domanda a fondo e ricerca completa (23/12/2026, `app/a_fondo.py` e `app/schemi_conti.py`).** Chieste tutte insieme a un'AI
  gratuita venivano coi conti sbagliati e la conclusione al contrario dei numeri. Adesso si va a passi, ognuno a chi è adatto:
  preparare le ricerche (scaletta delle bozze, 1-3 s), cercare e leggere le pagine (5-15 s), mettere i dati (scaletta dei siti
  finiti, 5-15 s), scrivere (7-20 s), controllare con un'AI diversa da chi ha scritto (1-10 s). **I conti li fa sempre il codice:** le
  decisioni di soldi più comuni sono già pronte in `schemi_conti.SCHEMI` (casa, debito o investimento, spesa che fa risparmiare,
  auto, due tassi, partita IVA, lavoro lontano, risparmi) e dicono anche quando la risposta si ribalta; ogni altro conto chi scrive
  lo mette come formula, `{{20000 * 0.04}}`. Una cifra di soldi o una percentuale che non è né nelle fonti, né nella domanda, né in
  un conto fa riscrivere la risposta; in una ricerca, se resta, se ne va con la sua frase. Misurato: domanda in 27-37 secondi,
  ricerca in 43-77. Per aggiungere una decisione: una voce in `SCHEMI` e la sua funzione, con la prova in
  `tests/test_schemi_conti.py`. Lo stipendio netto usa le regole del 2026: da rivedere quando cambiano.
- **La gara.** Se la prima non dà segni di vita in 3-4 secondi parte anche la seconda, e risponde chi comincia prima; quella
  lenta va in fondo per tre minuti. Una piena o che risponde vuoto lascia subito il posto. Dopo uno strumento continua la
  stessa AI.
- **OpenRouter non si usa quasi più per primo**: Ultra e Super VL si chiedono direttamente a NVIDIA e Gemma a Cloudflare, che
  hanno quote loro. Le 50 risposte al giorno restano per quello che sta solo lì e per quando gli altri sono pieni.
- **Quanto pensare** si dice a ogni servizio come vuole lui (`parametri`). Prima alle riserve di Cloudflare non lo si diceva, e
  pensavano da 10 a 80 secondi per qualunque domanda.
- **«Rigenera»** fa rispondere un'altra AI. **Oltre i primi 20 messaggi del giorno** di Gratis Ultra va in fondo.
- **Dati riservati** (posta, Drive, Team): solo chi non addestra coi testi (Gemma, gpt-oss, Qwen, GLM), mai NVIDIA.
- **Prima di vendere Jack**: i modelli di NVIDIA si possono usare solo per provare. `SENZA_AI_DI_PROVA=1` su Render li toglie da
  ogni scaletta, senza toccare il codice.
- Non vale a voce, sul PC, in Jack Code e tra le mani della squadra, che restano come prima. Chi paga: come prima (Claude).

**La stessa struttura con qualunque AI (22/12/2026, `app/formato.py`).** Ogni campo ha il suo modulo (`STAMPI`): i conti
cominciano dal risultato, i consigli dalla scelta e poi «Perché» e «Quando conviene l'altra», una mail arriva in un riquadro da
copiare. Il modulo parte accanto alla domanda, uno solo per volta, e solo se il campo è sicuro e l'utente non vuole un'altra
forma. Poi `uniforma` sul server e `normalizzaFormato` nell'app mettono in ordine il resto con le stesse regole. Misurato con
`scripts/prova_struttura.py` su undici domande ad AI diverse: forma uguale al 59% prima, al 92% adesso.

**Le riserve.** Se della scaletta non risponde nessuna (o fuori dalle chat normali), Jack prova da solo i servizi in quest'ordine:

1. OpenRouter: Nemotron 3 Ultra, Nemotron 3.5 Lightning, Gemma 4 31B, Gemma 4 26B;
2. lo stesso Nemotron su NVIDIA NIM;
3. Groq: Qwen 3.8 27B, gpt-oss-120b;
4. Cloudflare: Gemma 4 26B, gpt-oss-120b, Qwen 3.8 27B;
5. NVIDIA NIM: Nemotron 3 Ultra;
6. Gemini 3.8 Flash, solo con `GOOGLE_A_PAGAMENTO=1`;
7. per ultimo Claude Opus 5.6, solo per chi ha un piano con crediti e mai per le chiamate di servizio.

**La dieta: a ogni messaggio solo quello che serve (22/12/2026, `app/dieta.py`).** Nelle chat normali coi modelli gratuiti
anche il modello principale non riceve più tutto. Prima «ciao» pesava circa 13.200 token, adesso circa 1.100; una domanda
normale passa da circa 13.400 a circa 6.000. Riceve gli strumenti di sempre (cercare, link, conti, memoria), promemoria,
immagini e registro in versione corta, e quelli che servono alla domanda. Gli altri li può chiedere con `altri_strumenti` e al
passo dopo li ha. Finanza, immagini e guida alle funzioni arrivano solo se si parla di quello; le regole (non mentire,
sicurezza, chi è Jack), la memoria e il Team ci sono sempre. Su 50 domande nuove e difficili lo strumento giusto c'era già
44 volte. Non vale sul PC, in Jack Code, a voce, nei lavori in sottofondo e per il modello a pagamento. Se qualcosa va storto
si spegne con `JACK_DIETA=0` su Render, senza toccare il codice.

**Richieste leggere per le riserve (21/12/2026).** Una richiesta intera pesa circa 13.000 token (37 strumenti e 18.000 caratteri di istruzioni): Groq gratuito la rifiuta come troppo grande e Cloudflare se la mangia in poche decine di risposte. A Groq, Cloudflare e Gemini va quindi una richiesta su misura, circa 4.000-6.000 token: al massimo 8 strumenti, quelli che servono a quella domanda (`_INTENTI_STRUMENTI` e le parole dell'utente) più quelli già usati; le istruzioni senza le parti accessorie (le regole su chi è Jack e sul non mentire restano intere); gli ultimi 16 messaggi. NVIDIA, che regge un milione di token, riceve la richiesta intera. Vedi `richiesta_per_riserve` in `app/ai_router.py`.

**Riserve per tipo di richiesta.** Le domande difficili e i lavori lunghi vanno prima a gpt-oss-120b (Groq e Cloudflare), che ragiona prima di rispondere; codice, testi e chiacchiere a Qwen 3.8 (`RISERVE_PER_TIPO`).

**Quando sono pieni tutti.** Il messaggio non è più «riprova domani» (vero solo per OpenRouter) ma «i servizi sono tutti pieni: riprova tra qualche minuto».

**Foto top: FLUX e ChatGPT insieme (2/1/2027, `app/foto_top.py`).** Il cervello della chat scrive la descrizione e sceglie fra «normale» e «massima» (campo `qualita` dello strumento); se non lo dice, lo decide il programma dalle parole della richiesta (volantino, logo, «al massimo»…).

| Cosa si chiede | Chi la fa, in ordine | Crediti |
|---|---|---|
| Foto di tutti i giorni | FLUX 3.1 «fast», poi GPT Image 2.5 «medium» | circa 15 |
| Scritte, loghi, il massimo | GPT Image 2.6 «high», poi come sopra | circa 45-55 |
| Modificare una foto | GPT Image 2.5 «medium» (2.6 «high» per il massimo) | da misurare con la chiave vera: si paga anche la foto mandata |

- **Si accendono da sole** mettendo sul server `BFL_API_KEY` (FLUX) e `OPENAI_API_KEY` (ChatGPT). Ne basta una. Senza, tutto resta com'era.
- **Si pagano i crediti che la foto è costata davvero** (lo dice la risposta del servizio), solo se è riuscita. Non riesce nessuno: foto gratuita, zero crediti.
- **Privacy:** FLUX può addestrarsi con quello che riceve. Gli arrivano solo descrizioni, mai le foto dell'utente e mai niente da chat con allegati, PIN, temporanee, posta o Team: quelle vanno a GPT Image, che non addestra. La pagina della privacy lo dice da sola quando le chiavi ci sono.
- **Rifiuto per sicurezza:** se un servizio dice no a un'immagine, Jack non la chiede a un altro.
- **Chiave rifiutata o credito finito:** quel servizio si salta per 10 minuti e la pagina Gestione dice perché. OpenAI può chiedere la verifica dell'organizzazione prima di lasciare usare le foto.

**Foto top in fila (Pollinations, di riserva).** `FOTO_MODELLO_TOP` può essere una fila separata da virgole (per esempio `nanobanana,seedream`): se il primo modello non risponde si prova il successivo, e se non risponde nessuno la foto è standard e non si paga. In fila solo modelli che costano uguale o meno del primo: i crediti sono gli stessi.

Coi dati riservati (posta e altre app collegate, documenti del Team) OpenRouter usa solo fornitori che non
conservano i dati, e tra le riserve restano solo Groq e Cloudflare.

#### Modelli per piano (dal 27/12/2026)

| Domanda | Plus | Pro | Max |
|---|---|---|---|
| Normale | Haiku 5.5 | Sonnet 5.6 | Sonnet 5.6 |
| Impegnativa (voto 2) | Sonnet 5.6 | Opus 5.6 | Opus 5.6 |
| Difficile (voto 3) | Opus 5.6 | Opus 5.6 | Fable 5.2 |
| Le più difficili (voto 3 e almeno 5 indizi) | Fable 5.2, 2 risposte a settimana | Fable 5.2 | Fable 5.2 |

- Con Max, Fable si usa finché ha preso metà della settimana; poi risponde Opus.
- Prove e piani regalati: come Plus, senza Fable. Lavori lunghi e lavori a prezzo fisso: mai Fable.
- **Jack Team** (tutto dentro la scorta o l'uso del posto, quindi la spesa massima non cambia):
  - chi usa la scorta: l'uso di Plus (1.800 a settimana) **senza il limite delle ore**; lo fermano la settimana, il quarto a persona e la scorta. Il posto potenziato ha ancora le ore (900 ogni 6, 4.500 a settimana);
  - chi usa la scorta: come Plus, senza Fable, se no pochi finirebbero la scorta a tutti;
  - chi paga il Team: come Plus, con le sue 2 risposte Fable a settimana (paga più di un Plus, e un piano suo non lo può prendere);
  - posto potenziato: come Pro. Costa circa mezzo Pro (49 € contro 100) e ha circa metà del suo uso (4.500 contro 8.500);
  - **@Jack nelle chat del Team, «Cosa mi sono perso» e i Tavoli** (dal 31/12/2026, prima solo gratuiti): Haiku, e Sonnet per la sintesi di un
    Tavolo. Paga la scorta, sulla parte di chi chiama o apre il Tavolo, anche se ha un piano suo o il posto potenziato (`ai_router.chiamata_del_team`);
  - **l'ultimo 10% della scorta**, e della parte di ognuno, è solo per Haiku (`team_pagamenti.DA_PARTE`): coi dati dell'azienda i gratuiti sono
    pochi e in comune con tutto Jack. Finito anche quello rispondono i gratuiti fino a lunedì. Prova: `tests/test_team_scorta.py`;
  - «Continua subito» col credito personale, al prezzo di Plus: quell'uso lo paga la persona e la scorta non si tocca.
- Le mani della squadra e i lavori interni di Jack usano sempre Haiku per le cose normali.
- Se i crediti rimasti non bastano per il modello previsto, risponde quello sotto.
- Dove si cambia: `crediti.col_medio`, `crediti.puo_il_piu_forte`, `ai_router._forza`. Prova: `tests/test_modelli_per_piano.py`.

**Mai usati dal codice oggi:** GPT a pagamento, Grok, ElevenLabs, Deepgram, modelli di musica.

### 3b. Il progetto: idee future (NON è quello che fa il codice oggi)

Questa è la tabella del progetto. Le colonne «Plus e Pro» e «Max» sono idee: i modelli di oggi sono nella tabella 3a. I costi servono per decidere, non descrivono il codice.

Legenda prezzi: $/M = dollari per milione di token (lettura / scrittura).

| Lavoro | Gratis (0 €) | Plus e Pro | Max (il meglio) | Costo indicativo |
|---|---|---|---|---|
| **Chat di tutti i giorni** (domande, consigli, riassunti) | Modelli gratuiti: Nemotron 3.5 Lightning su OpenRouter; di riserva Groq, Cloudflare e NVIDIA (vedi 3a) | Claude Haiku 5.5 | Claude Sonnet 5.6 | Haiku 0,10/0,50 $/M: circa 0,0005 $ a risposta |
| **Scrivere in italiano** (email, temi, testi lunghi) | Nemotron 3 Ultra, gratuito su OpenRouter (vedi 3a) | Claude Sonnet 5.6 | Claude Opus 5.6 | Sonnet 2/10 $/M · Opus 4/20 $/M |
| **Studio e spiegazioni** (come funziona un motore, storia, scienze) | Modello gratuito + ricerca web | Sonnet 5.6, con schemi e immagini quando servono | Opus 5.6 | Una spiegazione lunga con Sonnet costa circa 0,01 $ |
| **Matematica e problemi difficili** | Modello gratuito da ragionamento + la calcolatrice di Jack | Sonnet 5.6 con ragionamento | Opus 5.6, Fable 5.2 per i più duri, + secondo parere | Fable 8/40 $/M: solo quando serve davvero |
| **Codice: creare progetti, siti, giochi** (Jack Code) | Niente Jack Code; piccoli pezzi di codice in chat | Plus: Sonnet 5.6 · Pro: Opus 5.6 | Opus 5.6, Fable 5.2 per i lavori più duri | Nelle classifiche di codice (SWE-bench) i Claude sono in testa |
| **Trovare e correggere errori** (debugging) | Spiegazione dell'errore con un modello gratuito | Come per il codice, sempre con "prova, guarda l'errore, correggi, riprova" | Fable 5.2 + secondo parere da un'altra famiglia (GPT) | Come per il codice |
| **Jack usa il PC** (mouse, tastiera, schermo) | No | Sonnet 5.6 | Opus 5.6 | Consuma tanto: ogni sguardo allo schermo è un'immagine da leggere |
| **Leggere foto, PDF e documenti** | Modelli gratuiti che vedono (Cloudflare, OpenRouter) | Haiku 5.5 (vede le immagini) | Sonnet 5.6 o Opus 5.6 | Una foto letta costa meno di 0,002 $ |
| **Ricerca sul web e notizie** | Ricerca gratuita già in Jack (più motori insieme) + modello gratuito che riassume | Uguale, con Sonnet per la ricerca approfondita | Ricerca approfondita con Opus | La ricerca è gratis; si paga solo il riassunto |
| **Creare immagini** | Pollinations (già in Jack) e modelli aperti come Z-Image Turbo | Muse Image (circa 0,01 $) o Nano Banana 2.1 (circa 0,034 $) | GPT Image 2.5 o Nano Banana Pro (circa 0,13–0,15 $) | Da 10 a 150 crediti a immagine |
| **Modificare foto** (sfondo, colori, oggetti) | Poche al giorno, se un servizio gratuito lo permette | Nano Banana 2.1 | Nano Banana Pro o GPT Image 2.5 | Come creare immagini |
| **Creare video** | No: non esistono motori video gratis | Pochi secondi a settimana: Veo 3.1 Lite (circa 0,03 $/s a 720p) o Wan 2.6 (circa 0,05 $/s) | Pro: Kling 3.0 (0,08–0,17 $/s) · Max: Veo 3.1 con audio (circa 0,40 $/s) | 5 secondi con Veo Lite: circa 150 crediti |
| **Voce che parla** | Voci gratuite già in Jack (edge-tts) | Uguale | ElevenLabs, voce più naturale (Flash: circa 50 $ per milione di caratteri) | Un minuto letto con ElevenLabs: circa 0,05 $ |
| **Voce che ascolta** (dettatura) | Whisper gratuito su Groq o Cloudflare (già in Jack) | Uguale | Deepgram Nova-3 o gpt-transcribe (circa 0,0045 $/min), più preciso | Quasi niente |
| **Musica** | No | No | Lyria 3 (0,04 $ a clip, 0,08 $ a canzone) o ElevenLabs Music (0,15 $/min, con licenza commerciale) | 40–80 crediti a canzone |
| **Presentazioni, documenti, fogli di calcolo** | Un modello gratuito scrive il contenuto, il programma di Jack crea il file | Sonnet 5.6 scrive il contenuto | Opus 5.6 | Il file è gratis; si paga solo il testo |
| **Memoria e ricerca nelle chat passate** | bge-m3 su Cloudflare (già in Jack) | Uguale | Uguale | Quasi niente |
| **Consiglio dei modelli** (esclusiva Max) | No | No | Claude, GPT e Gemini rispondono insieme e Jack unisce il meglio (GPT-6.3 Astra, Gemini 4 Neon a 3/15 $/M) | Circa 3 volte una risposta normale |

### Cose da sapere

- **Gemini gratuito** non può servire utenti dell'Unione Europea. Per il piano Gratis non si può contare su di lui.
- **Sora 2** (video di OpenAI): secondo alcune fonti la sua API è stata chiusa a settembre 2026. Non costruirci sopra.
- **MiniMax** (musica) non accetta più nuovi clienti per l'API.
- **Fonti diverse, stesso modello, prezzi diversi**: lo stesso motore video può costare fino al 25% in più o in meno a seconda del sito da cui lo compri.
- **I servizi gratuiti** possono usare i dati per addestrare i loro modelli. Va scritto nella privacy di Jack.

## Divisione dei piani: foto e video (in vigore dal 17/12/2026)

I numeri veri stanno in `app/piani.py` (FOTO e VIDEO). Si vedono in Impostazioni › Piano, con le barre di quanto resta.

| | Gratis | Plus (20 €) | Pro (100 €) | Max (200 €) |
|---|---|---|---|---|
| **Foto al giorno** | 15 | 100 | 300 | 1000 |
| **Foto top** (modello a pagamento) | no | circa 15 crediti l'una, fino a 55 col massimo, dall'uso del piano | uguale | uguale |
| **Video a settimana** (spenti per ora, vedi sotto) | nessuno | 7 da 5 secondi, 720p | 10 da 8 secondi, 1080p con audio | 14 da 10 secondi, il modello migliore |
| **Crediti** (ore / settimana) | 50 al giorno, nessun limite della settimana, solo modelli gratuiti (i primi 20 del giorno col modello principale, poi prima le riserve) | 360 ogni 6 ore / 1.800 | 1.700 ogni 4 ore / 8.500 | solo la settimana: 17.000 |
| **Costo vero nel caso peggiore** (tutto l'uso in Claude o in foto top, ogni settimana) | 0 € | circa 8 $ al mese | circa 37 $ al mese | circa 74 $ al mese |
| **Incasso netto** (tolti IVA e commissioni) | 0 € | circa 15 € | circa 76 € | circa 153 € |

Anche se qualcuno usa davvero tutto ogni settimana, di ogni piano resta circa metà dell'incasso (i video sono spenti);
la spesa media è molto più bassa.

## Il Gratis a gradini (31/12/2026, spento finché non si mette il massimo)

Deciso con Lorenzo: chi ha Gratis usa l'AI a pagamento, sempre il modello che costa meno, con **un massimo al mese per tutti insieme**.
Codice in `app/gratis.py`, limiti in `crediti.CREDITI["gratis_gradini"]`, prova `tests/test_gratis_gradini.py`.

- **Si accende** con la chiave a pagamento e una cifra in Impostazioni › Gestione › «Massimo al mese per il Gratis» (0 = spento). Va messo lo
  stesso massimo anche nella Console del servizio.
- **Base:** 75 crediti a settimana, 25 ogni 6 ore. Un messaggio semplice è 1 credito; ricerche, file e foto da leggere costano quello che costano.
- **Siti:** uno a settimana col cervello migliore (tetto 0,40 $), con la prima modifica compresa.
- **Extra:** altri 75 crediti a settimana, pagati solo dai soldi avanzati dalla settimana prima (il «barattolo»).
- **Quando i soldi calano** si chiudono prima gli extra, poi i siti, poi la base: da lì rispondono le AI gratuite.

**Prima di accenderlo:** misurare con la chiave vera quanto costano un messaggio, una ricerca e un sito; aggiornare sito pubblico e domande della
pagina Piano (dicono ancora «50 messaggi al giorno» e «Gratis riparte a mezzanotte», anche nelle lingue) e la pagina della privacy.

## Allegati per piano (in vigore dal 18/12/2026)

I numeri veri stanno in `app/piani.py` (`ALLEGATI`); si vedono in Impostazioni › Piano. Confrontati con le AI
vere (dicembre 2026):
- Claude: 500 MB a file, 20 file per chat;
- ChatGPT: 512 MB a file, foto 20 MB, 80 file ogni 3 ore;
- Gemini: 10 file per messaggio, video fino a 2 GB, 5 minuti gratis e un'ora a pagamento;
- Grok: circa 150 MB.

| | Gratis | Plus | Pro | Max |
|---|---|---|---|---|
| **Video** | 5 minuti, 500 MB, restano 1 giorno | 1 ora, 2 GB | 1 ora, 2 GB | 1 ora, 2 GB |
| **Documenti e audio** | 100 MB (audio: 10 minuti) | 500 MB (audio: 1 ora) | 500 MB | 500 MB |
| **Foto** | 20 MB | 20 MB | 20 MB | 20 MB |
| **File in un messaggio** | 5 | 20 | 20 | 20 |
| **File al giorno** | 20 | 200 | 500 | 1000 |
| **Spazio per i file** | 1 GB | 25 GB | 50 GB | 100 GB |
| **Testo letto subito** (il resto con `leggi_allegato`) | 30.000 caratteri | 100.000 | 150.000 | 200.000 |

Come funziona:
- I file grandi vanno nell'archivio Cloudflare R2 (`app/archivio.py`, guida in `docs/archivio.md`).
  Senza le chiavi di R2 tutto resta com'era, a 20 MB per tutti.
- Un PDF si legge fino a 1000 pagine. Di un video si guardano da 4 a 16 fotogrammi, messi in fogli,
  e si trascrive l'audio a pezzi di 10 minuti con Groq.
- Il testo ricavato si salva accanto al file: nei messaggi dopo Jack lo rilegge con `leggi_allegato`,
  a parti di 25.000 caratteri o cercando una parola.
- Costi:
  - archivio: R2 regala 10 GB, poi 0,015 $ al mese per GB, e scaricare non costa;
  - trascrizioni: Groq gratis, circa 8 ore di audio al giorno per tutti insieme.

## Crediti (in vigore dal 17/12/2026)

I numeri veri stanno in `app/crediti.py`. Si vedono in Impostazioni › Piano, con due barre.

- **1 credito = un messaggio semplice** coi modelli gratuiti. Quando risponde **Claude** (da Plus in su) si aggiunge quello che costa davvero: **1 credito ogni 0,001 $**,
  letto dalla risposta di Anthropic. Così il costo ha sempre un tetto, qualunque modello si usi.
- **Due barre insieme** con Plus e Pro, una sola (la settimana) con Max:
  - **ore**: durano **6 ore** con Plus e **4** con Pro, dal primo messaggio, poi ripartono da zero;
  - **settimana**: riparte il **lunedì a mezzanotte** (ora italiana), come i video.
- **Gratis non usa mai Claude**: i suoi crediti sono messaggi coi modelli gratuiti, che non costano niente.
- **Gratis dal 23/12/2026** (il 21/12 era 300 al giorno e 1.000 a settimana): fino a **50 messaggi al giorno**, che
  ripartono a mezzanotte. È l'unico limite: la settimana vale sette giorni pieni e quindi non ferma mai prima
  (`crediti.conta_settimana`), e chi ha Gratis vede un numero solo. I primi **20 del giorno**
  (`SOGLIA_RISERVE_GRATIS`) rispondono col modello principale; dal 21° si continua, ma rispondono prima le riserve
  (Groq, Cloudflare, Gemini, il gemello su NVIDIA) e OpenRouter solo se non risponde nessuna
  (`ai_router.solo_riserve`). Così le risposte gratuite di OpenRouter, in comune per tutto Jack, restano a chi ne ha
  usate poche. Sotto la risposta, una volta al giorno,
  l'avviso che le risposte diventano un po' più semplici e che con Plus restano al meglio. I numeri si cambiano dal
  server senza toccare il codice: `TETTO_GIORNO_GRATIS` (50) e `SOGLIA_RISERVE_GRATIS` (20).
  Quando ne restano 10 Jack lo dice sotto la risposta, una volta al giorno.
- **Il cerchietto dell'uso** (23/12/2026, `static/uso.js`): in fondo al menu, accanto al nome. Segna il limite a cui si
  è più vicini e, toccandolo, mostra solo i limiti che contano per quel piano. Legge `/api/uso` dopo ogni risposta.
- **Limite finito = fermi, con qualunque piano** (23/12/2026, `app/riparte.py`, `static/limite.js`): sopra la casella compare
  una scheda con quando riparte; chi ha già scritto può toccare «Rispondimi appena riparte» e Jack risponde da solo, con una
  notifica (mai di notte: alle 8). Una risposta già cominciata arriva in fondo; un lavoro lungo va in pausa e riprende. Lo stesso
  quando le AI gratuite sono tutte piene: il messaggio aspetta e Jack riprova. Non contano i saluti, i grazie e il primo
  «Rigenera» di ogni risposta. Chi ha credito può ordinare un lavoro a prezzo fisso anche col limite finito.
- **Quante risposte gratuite restano a tutto Jack oggi**: chi amministra lo vede nella sua orbita (`app/uso_gratis.py`).
- **Le foto** hanno i loro limiti al giorno; usano crediti solo quelle top (20 l'una).
- **Amministratori e sviluppatori**: senza limiti.

| | Gratis | Plus | Pro | Max |
|---|---|---|---|---|
| Ore | non contano (50 al giorno) | 360 ogni 6 ore | 1.700 ogni 4 ore | nessun limite |
| Settimana | non conta (sette giorni pieni: 350) | 1.800 | 8.500 | 17.000 |
| Claude | no | sì | sì | sì |
| Costo massimo dei crediti al mese | 0 $ | circa 8 $ | circa 37 $ | circa 74 $ |
| Incasso netto | 0 € | circa 15 € | circa 76 € | circa 153 € |

**Perché Plus ha Opus come Pro e Max:** il Pro di Claude (circa 19 €) dà Opus 5.6. Se Jack Plus desse solo modelli
più piccoli costerebbe uguale e varrebbe meno. Coi crediti nessun modello può far perdere soldi: i piani cambiano per
quanti crediti hanno e, dal 27/12/2026, anche per il modello che risponde.

**Quello che non si può pareggiare:** Anthropic fa girare Claude sui suoi computer, Jack lo paga a consumo. Una
risposta di Opus che ragiona e usa gli strumenti costa circa 0,05–0,15 $, cioè 50–150 crediti: con Plus sono più o
meno 10–30 risposte impegnative a settimana, più tutti i messaggi normali (1 credito l'uno). Per darne di più allo
stesso prezzo servono risposte più leggere (meno ragionamento per le domande semplici, più cache).

### Abbonamento mensile (Stripe)

Tutto in Impostazioni › Piano, come in Claude. Jack non vede mai la carta: si scrive sulle pagine di Stripe.

- **Abbonati:** apre la pagina di Stripe. Il prezzo mensile di ogni piano Jack lo crea da solo su Stripe la prima
  volta (niente da preparare a mano); se un giorno cambia il prezzo, chi è già abbonato tiene il suo. Si rinnova da
  solo ogni mese. Dal 31/12/2026 non partono più prove gratis, né di Plus né del Team: un account nuovo ha Gratis e un
  Team nuovo parte pagando. Chi ha ancora la sua prova di Plus in corso si può abbonare **senza perdere i giorni di prova**: abbonandosi a
  Plus si paga solo quando la prova finisce (su Stripe è una prova fino a quella data; se si disdice prima non si
  paga niente). Negli ultimi 2 giorni Stripe non lo permette, e si paga da subito. Pro e Max si pagano da subito
  (la prova è di Plus: altrimenti sarebbe Max gratis); passando a Pro o Max durante la prova, la prova finisce lì e
  si paga il piano nuovo intero.
- **Piano regalato** (`PIANI_ASSEGNATI`): non ci si può abbonare allo stesso piano o a uno più basso (sarebbe
  pagare per niente); a uno più alto sì, e vale quello pagato.
- **Disdici:** resta fino alla fine del mese pagato, poi Gratis. **Riattiva** lo rimette.
- **Cambio piano:** verso l'alto subito, e si paga adesso solo la differenza per i giorni che restano (prima di
  confermare Jack mostra quanto, circa). Se la banca chiede una conferma, si apre la fattura di Stripe e il piano
  cambia quando è pagata. Verso il basso: niente rimborsi, il piano pagato resta fino alla fine del mese, poi il
  prezzo nuovo; «Resta su …» annulla il cambio.
- **Carta e fatture:** il portale clienti di Stripe (cambiare carta, scaricare le fatture).
- **Rinnovo non pagato:** Stripe riprova per qualche giorno; Jack lascia il piano per 7 giorni e lo dice in chat e
  in Impostazioni. Se l'avviso di un rinnovo non arriva, Jack lo chiede lui a Stripe (in sottofondo, al massimo una
  volta l'ora); senza notizie il piano resta 3 giorni oltre la fine del mese.
- **Casi storti:** due abbonamenti per sbaglio (pagato da due schede): resta il più recente, l'altro si chiude e i
  giorni non usati tornano come credito. Account eliminato: Jack chiude il cliente su Stripe (abbonamento fermato
  subito, carte tolte); se Stripe non risponde, l'account non si elimina.
- **Costo in più:** Stripe Billing prende lo 0,7% degli abbonamenti, oltre alla commissione della carta.

### Legge: chi vende, consenso e recesso (dal 17/12/2026)

- **Chi vende:** nome, indirizzo, partita IVA ed email di chi vende (variabili `TITOLARE_NOME`,
  `TITOLARE_INDIRIZZO`, `TITOLARE_PIVA`, `SUPPORTO_EMAIL`; facoltative `TITOLARE_PEC`, `TITOLARE_REA`) compaiono
  nelle Condizioni di vendita (`/vendita`), nella privacy e nei termini. **Con la chiave vera di Stripe
  (`sk_live_`) e senza questi dati i pagamenti restano spenti**; con la chiave di prova si prova lo stesso.
- **Consenso:** prima di ogni acquisto (abbonamento nuovo, crediti, ricarica automatica accesa) una casella con cui
  si chiede di iniziare subito (Codice del consumo, art. 59): senza, il server rifiuta. Si salva quando e cosa.
- **Email di conferma:** attivazione dell'abbonamento, cambio di piano, disdetta, crediti comprati, ricariche, con
  il riepilogo e il link alle Condizioni (le ricevute dei soldi le manda Stripe: vanno accese nella dashboard).
- **Recesso (art. 54-bis, dal 19/06/2026):** per 14 giorni da ogni acquisto, in Impostazioni › Piano, «Recedi dal
  contratto qui» → nome, contratto, email → «Conferma recesso». Abbonamento: chiuso subito, rimborsata la parte di
  mese non avuta (in prova: niente da rimborsare). Crediti: tolti e rimborsati quelli non usati. Ricevuta per email
  con data e ora, copia all'assistenza (con la nota se un rimborso va finito a mano). I rinnovi non fanno ripartire
  i 14 giorni.

### Codici via email e avvisi di sicurezza (dal 17/12/2026)

Codice in `app/conferme.py`. Con un'email confermata e il servizio email acceso, per cambiare password o email,
scegliere un PIN nuovo o eliminare l'account serve un codice di 6 cifre (vale 10 minuti, 5 tentativi, uno nuovo
ogni minuto; si salva solo la sua impronta). Cambiando la password escono gli altri dispositivi. Email di avviso:
accesso da un dispositivo nuovo (non al primo accesso), password cambiata, email cambiata (alla vecchia), due
passaggi accesi o spenti, account eliminato. Niente SMS: costano a messaggio.

### Assistenza: l'assistente con risposte pronte (dal 17/12/2026)

In Impostazioni › Assistenza, al posto delle domande frequenti, una piccola chat. Gli argomenti da scegliere hanno
**risposte pronte, senza AI** (non costano niente, rispondono subito), con i bottoni per fare le cose
(link per la password, PIN dimenticato, cambiare email, disdire, recedere, carta e fatture, scaricare i dati, uscire
dagli altri dispositivi, eliminare l'account, scrivere a una persona). Quando l'utente scrive una domanda sua,
risponde **un modello gratuito** che conosce le impostazioni di Jack e lo stato dell'account
(`assistenza.rispondi`, che chiama `ai_router.chiamata_di_servizio`: Nemotron 3.5 Lightning con le riserve
gratuite, mai Claude). Non scala crediti e va anche coi crediti finiti; c'è un tetto di domande al giorno a persona.
Se nessun modello risponde, la pagina cerca tra le risposte pronte con le parole chiave; se non ne trova, propone
di mandare la domanda a chi sviluppa Jack.

### Chat lunghe: il riassunto (dal 17/12/2026)

Nelle chat lunghe Jack non rilegge tutto a ogni risposta (costerebbe sempre di più e i modelli dimenticano
l'inizio). Codice in `app/riassunto_chat.py`.

- **Quando:** oltre gli ultimi 8 messaggi tenuti interi, se la parte vecchia supera 24 messaggi o 24.000 caratteri.
- **Le richieste dell'utente** sono copiate **parola per parola** dal codice, non dall'AI (le più vecchie, se sono
  tantissime, accorciate). **Le risposte di Jack** le riassume un **modello gratuito** (mai Claude): non costa
  crediti a nessuno. Se i modelli gratuiti non rispondono, resta l'inizio di ogni risposta, e si riprova dopo 10 minuti.
- **Dove:** il riassunto si salva sul messaggio dove finisce (campo `extra`), con un'impronta dei messaggi: se la
  chat cambia (un messaggio riscritto), si rifà. All'app, alle esportazioni e ai link condivisi non arriva mai.
- **Senza far aspettare:** si rifà dopo la risposta, in sottofondo. Jack sa che è un riassunto: se gli manca un
  dettaglio lo chiede invece di inventarlo.

### Credito e lavori a prezzo fisso (dal 23/12/2026)

Al posto dei «crediti extra». In euro, con qualunque piano, non scade: serve **solo per i lavori**, mai per i messaggi.
Codice in `app/credito.py` (soldi), `app/opere.py` (lavori), `app/siti.py` (il motore dei siti, 12 stili),
`app/siti_vivi.py` (siti online), `app/rotte_opere.py`; nella pagina `static/opera.js` (scheda in chat) e
`static/credito.js` (Impostazioni › Credito, pastiglia col saldo, foglio per ricaricare).

- **Listino** (`credito.LISTINO`, centesimi): domanda difficile 0,20 €, ricerca completa 0,60 €, pagina web 0,80 €, sito completo 3 €, app o gioco 6 €, una modifica in più
  0,60 €, sito vivo 5 € al mese (il primo mese è compreso). Ricariche: 5, 10 (ne arrivano 11,25) e 25 € (30).
- **Come va:** tre bozze gratis → «Finiscilo così» mette da parte i soldi → «Lo tengo» li paga. Non piace, non riesce o si
  ferma: 0 €, e i soldi tornano (fino a 3 «no» al mese; dopo 7 giorni tornano da soli). La prima modifica è compresa.
- **Quanto può costare a Jack:** ogni lavoro ha un tetto di spesa (`credito.tetto`, il 60% del prezzo) che vale dentro ogni risposta
  e in tutto il lavoro, rifacimenti compresi; oltre, lo finiscono i modelli gratuiti. Quello che una persona fa fare e poi non
  paga si somma mese per mese: arrivati a `NON_PAGATI_AL_MESE` (3 $) i lavori nuovi aspettano che ne tenga uno, o il mese dopo.
- **Domanda difficile e ricerca:** la risposta di sempre resta gratis e subito; sotto, solo dove cambia qualcosa (una scelta con dei
  soldi, un diritto, un confronto da più fonti) e solo a chi la pagherebbe, compare «Vuoi che ci ragioni a fondo?». Mai a chi
  parla di salute, di un dolore o di debiti. «Non mi è servita» rende i soldi per una settimana.
- **Con Plus, Pro e Max** i lavori usano l'uso della settimana, e un sito vivo è compreso.
- **Quando si paga davvero:** solo coi pagamenti accesi *e* il cervello a pagamento (`credito.si_vende()`). Finché manca uno
  dei due è tutto gratis e la pagina lo dice; quando ci sono entrambi i prezzi compaiono da soli, senza toccare il codice.
- **Provarlo senza soldi:** chi amministra ha in Impostazioni › Credito «Vedi Jack come un cliente», con soldi finti.
- **Piano finito:** Jack si ferma finché il limite riparte, ma un lavoro a prezzo fisso si può ordinare lo stesso col credito.
- **Sito vivo** (`/s/<nome>`): prenotazioni, iscrizioni o messaggi arrivano con una notifica. Mai un debito: senza credito si
  spegne da solo. Non può fingersi una banca, un ente o un marchio, né chiedere password.

**Ricarica da sola:** sotto 2 € di credito Jack ne aggiunge 10 con la carta salvata, mai oltre il massimo del mese scelto
nella pagina. Una ricarica alla volta, almeno un minuto tra due. La carta si salva una volta sulla pagina di Stripe, senza
pagare, oppure è quella dell'abbonamento. Se la banca rifiuta o chiede una conferma, si spegne e Jack lo dice in chat. Ogni
addebito ha una chiave unica: se la rete cade, Stripe non addebita due volte.

**Pagamenti (Stripe, `app/pagamenti.py`):** «Paga» apre la pagina di pagamento di Stripe; il prezzo lo decide il
server. Pagato, Stripe avvisa Jack (webhook firmato `/api/pagamenti/stripe`) e, al ritorno nella chat, Jack lo
chiede anche lui a Stripe: il credito si aggiunge una volta sola, e il lavoro che aspettava comincia da solo.

**Da fare su Stripe, una volta:**
1. Sul server `STRIPE_SECRET_KEY` e `STRIPE_WEBHOOK_SECRET`. Prima le chiavi di test (`sk_test_...`) e la carta di
   prova di Stripe, poi quelle vere.
2. Un webhook verso `https://<indirizzo di Jack>/api/pagamenti/stripe` con questi eventi:
   `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `customer.subscription.created`,
   `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`, `invoice.payment_failed`,
   `payment_intent.succeeded`, `payment_intent.payment_failed`, `customer.updated`, `charge.refunded`,
   `charge.dispute.created`, `invoice.upcoming` (sono i 15 di `pagamenti.EVENTI`, con `customer.subscription.pending_update_applied` e `customer.subscription.pending_update_expired`, che dicono com'è finito un cambio di piano da confermare con la banca: rimborsi e contestazioni tolgono
   crediti e piano; `invoice.upcoming` manda l'email prima del rinnovo di un abbonamento annuale: in Impostazioni ›
   Billing › Subscriptions › «Upcoming renewal events» mettere 7 giorni).
3. Impostazioni › Billing › Customer portal: salvarlo almeno una volta (cambio carta e fatture; disdetta e cambio
   piano conviene farli da Jack).
4. Impostazioni › Email ai clienti: ricevute accese.
5. Fatture e IVA: chiedere al commercialista.

**Avvisi in chat (come Claude), una volta sola ciascuno:** crediti di queste ore all'80% (o prima, se a questo ritmo
finiscono entro mezz'ora); crediti della settimana al 75% e al 90% (al 50% solo se a questo ritmo non arrivano a
lunedì), con la previsione del giorno in cui finiscono; chat lunga (40.000 caratteri o 40 messaggi), con il pulsante
«Nuova chat». In Impostazioni › Piano c'è anche «Cosa consuma di più» (messaggi, Claude in chat, Jack Code, lavori).

Il tetto della spesa di Claude per tutto il server (dal 27/12/2026) sono due:

- **chi paga**: `CLAUDE_TETTO_MESE` (15 $ se non impostato) più tutto l'uso che gli abbonati e i Team hanno comprato
  (`app/abbonati.py`), ricontato ogni dieci minuti; nel mese non scende mai. Cresce da solo con gli abbonati;
- **prove e regali**: `CLAUDE_TETTO_PROVE` (10 $ al mese in tutto); finito quello, AI gratuite. Non toglie niente a chi paga.

Il limite messo nella Console di Anthropic non cresce da solo: va tenuto sopra il tetto che si legge nella gestione.

### Confronto con le altre AI (dicembre 2026, numeri spesso stimati da siti terzi)

| | Gratis | Piano da circa 20 € | Piani da 100–250 € |
|---|---|---|---|
| **ChatGPT** | 2–3 foto al giorno | Plus: non pubblicato, stime fino a circa 120 foto al giorno; video Sora incerti | Pro: foto «senza limite» (con limiti contro gli abusi) |
| **Gemini** | circa 20 foto al giorno | AI Pro: circa 100 foto e 3 video al giorno | Ultra: circa 1000 foto e 5 video al giorno |
| **Grok** | niente foto né video da marzo 2026 | SuperGrok: limiti non pubblicati, cambiati spesso | Heavy: molto alti |
| **Midjourney** | – | Basic (10 $): circa 200 foto al mese | Mega (120 $): 60 ore veloci al mese |
| **Jack** | 15 foto al giorno | Plus: 100 foto al giorno, 7 video a settimana | Pro 300 foto e 10 video; Max 1000 foto e 14 video |

Da maggio 2026 Gemini, e in parte gli altri, non danno più numeri fissi: un'allowance di calcolo per 5 ore e per
settimana. Sui video Jack non può arrivare ai 3 al giorno di Gemini a 20 €: Google li fa coi suoi computer, Jack li
compra a 3–11 centesimi al secondo. Fonti: [ChatGPT](https://whizi.io/resources/chatgpt-image-generation-limit/),
[Gemini](https://whizi.io/resources/gemini-image-generation-limit/), [Gemini (maggio 2026)](https://omidsaffari.com/blog/gemini-usage-limits),
[Grok](https://www.sloane.world/guides/grok-imagine-limits-2026), [Midjourney](https://grokautomate.com/blog/grok-imagine-vs-midjourney-2026).

**Video spenti dal 17/12/2026** (decisione di Lorenzo): senza un modello video vero sarebbero solo un'immagine
con lo zoom. Jack non li offre, la pagina Piano non li mostra. Tornano da soli, coi numeri qui sopra, appena sul
server ci sono la chiave Pollinations e un modello video (`VIDEO_MODELLO_PLUS`, ecc.). Vedi `piani.video_attivi()`.

Come funziona:

- **Le foto ripartono ogni giorno** a mezzanotte, ora italiana. **I video ripartono ogni lunedì.**
- Le foto top usano i crediti che sono costate davvero (circa 15, fino a 55 col massimo). Quando l'uso non basta Jack **continua in qualità standard**
  (gratuita) fino al limite del giorno, e lo dice una volta. Così chi paga non resta mai a secco, ma il costo ha un tetto.
- Finite foto o video, Jack lo dice e **propone il piano sopra** con i suoi numeri.
- Gratis non ha video: se li chiede, Jack propone Plus e intanto offre un'immagine.
- Una foto o un video non riuscito **non conta**.
- Amministratori e sviluppatori non hanno limiti.
- **I modelli si scelgono dal server**, senza toccare il codice: `FOTO_MODELLO_TOP` (valgono ancora i vecchi
  `FOTO_MODELLO_PLUS`, `_PRO` e `_MAX`), `VIDEO_MODELLO_PLUS`, `VIDEO_MODELLO_PRO`, `VIDEO_MODELLO_MAX`
  (vedi `.env.example`). Vuoti = tutti usano il modello gratuito; i video restano «immagine animata»
  finché non c'è un modello video a pagamento.
- Le foto standard non costano niente, per questo se ne possono dare tante.
- Nel caso peggiore un piano costa quanto i suoi crediti: le foto standard sono gratis e quelle top stanno dentro l'uso.
  I video (0,03–0,11 $ al secondo) sono fuori da questi conti finché restano spenti.


**Già fatto:**

- chat con modelli gratuiti; per chi ha un piano, Claude Haiku 5.5 per i messaggi normali e Claude Opus 5.6 per
  le domande difficili (scelti in base alla difficoltà, uguali per Plus, Pro e Max);
- immagini con Pollinations e coi modelli gratuiti di Cloudflare (FLUX);
- modifica delle foto (`app/modifica_foto.py`: FLUX.2 klein su Cloudflare, GPT Image per chi paga);
- voce che parla (voci di Google, di riserva edge-tts) e che ascolta (Whisper);
- ricerca web e ricerca approfondita;
- memoria per significato;
- presentazioni;
- Jack Code e uso del PC.

**Manca:**

1. **Modelli diversi per piano: fatto** il 27/12/2026 (sezione 3a, «Modelli per piano»). Da provare con la chiave vera prima
   di vendere.
2. **Immagini migliori per chi paga: fatto** il 2/1/2027 (FLUX 3.1 e GPT Image). Mancano le chiavi sul server e la prova vera.
3. **Consiglio dei modelli** (più AI che rispondono insieme): nel codice non c'è.
4. **Video** per Pro e Max: c'è già la parte di codice, ma è spenta; serve un fornitore e un tetto in crediti.
5. **Musica** per Max.
6. **Voce più naturale** per Max.

## 5. Ordine consigliato

1. Smistamento Claude per piano e difficoltà: è la cosa che fa sembrare Jack bravo o scarso. Fatto il
   27/12/2026: resta da provarlo con la chiave vera.
2. Immagini migliori e modifica foto per Plus e più.
3. Video per Pro e Max.
4. Musica e voce più naturale per Max.

Ogni nuovo motore a pagamento si attiva con un **tetto di spesa** dal fornitore, così non si può mai spendere più di quanto si è deciso.

## Fonti (dicembre 2026, da verificare)

- Prezzi e modelli Claude: listino ufficiale Anthropic.
- Classifiche di codice: [BenchLM, SWE-bench Pro](https://benchlm.ai/benchmarks/swe-bench-pro), [BenchLM, codice](https://benchlm.ai/coding), [Benchleader](https://www.benchleader.com/benchmarks/coding), [Morph](https://www.morphllm.com/best-ai-model-for-coding)
- Prezzo e prestazioni dei modelli di testo: [BenchLM](https://benchlm.ai/llm-price-performance), [Benchleader](https://www.benchleader.com/)
- Immagini: [Artificial Analysis](https://artificialanalysis.ai/image/leaderboard/text-to-image), [awesome-ai-image-models](https://github.com/Anil-matcha/awesome-ai-image-models), [Movcl](https://movcl.com/blog/comparisons/ai-image-api-prices-compared/)
- Video: [CometAPI](https://www.cometapi.com/ai-video-api-pricing/), [NodeTool](https://nodetool.ai/blog/ai-video-generation-cost), [DocumentaryTube](https://www.documentarytube.com/blog/which-ai-video-generation-api-gives-the-best-value-costs/)
- Voce: [ElevenLabs API](https://elevenlabs.io/it/pricing/api), [Speechify](https://speechify.com/it/blog/best-text-to-speech-api-voice-quality-price/), [prezzi trascrizione](https://awesomeagents.ai/pricing/transcription-api-pricing/)
- Musica: [Lyria](https://invideo.io/blog/lyria-ai-music-generator/), [CometAPI musica](https://www.cometapi.com/ai-music-api-pricing/)
