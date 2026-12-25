# Il manuale di Jack

Fatti controllati che `app/manuale.py` mette accanto alla domanda, solo quando servono. Le AI gratuite scrivono bene ma ricordano male:
dosi, scadenze, leggi italiane, numeri da chiamare, rimedi che non funzionano. Qui ci sono quelli giusti. Nessuna AI in più e nessuna
attesa in più: la voce si trova con le parole della domanda.

Un file per argomento, un elenco di voci:

```json
{"nome": "Mischiare la candeggina con altri prodotti",
 "chiede": ["posso mescolare candeggina e aceto", "varechina con ammoniaca", "ho mischiato due detersivi e brucia la gola"],
 "sapere": "Mai mischiarla con acidi (aceto, anticalcare, viakal), ammoniaca o alcol: libera gas che irritano e possono uccidere. Si usa da sola, con acqua fredda e la finestra aperta. Se si è già fatto: uscire dalla stanza, aprire le finestre da fuori, non versare altro. Tosse, bruciore o fiato corto: 112 o un centro antiveleni.",
 "mai": "Non è vero che candeggina e aceto insieme puliscono meglio.",
 "fonte": "https://…", "fino": "2027-12-31"}
```

- `nome`: di cosa parla, in poche parole. Una voce, un argomento: se servono due risposte diverse sono due voci.
- `chiede`: da 4 a 8 modi in cui lo dice la gente, corti, con parole DIVERSE tra loro (quelle semplici, quelle sbagliate ma usate, il
  sintomo e non solo il nome della cosa). È da qui che la voce si trova: una parola che non c'è né qui né nel nome non la trova nessuno.
- `anche` (facoltativo, al massimo 20): altri modi di chiederla, con parole ancora diverse. Servono solo alla ricerca con le parole (a voce, o quando
  il servizio del significato non risponde): si cambiano senza rifare i significati.
- `sapere`: al massimo 600 caratteri. La prima frase è la risposta. Poi solo quello che cambia la risposta: numeri con l'unità, condizioni
  («se è a tempo determinato…»), cosa fare per primo, quando e chi chiamare. Fatti in frasi corte, non un discorso all'utente.
- `mai` (facoltativo, al massimo 200 caratteri): l'errore che dicono in tanti, e perché è sbagliato. Una frase vera e intera, che si capisce da sola: Jack la
  legge dopo «Attenzione:» («Raschiare col ferro riga la cromatura», non «Raschiare col ferro»).
- `fonte`: la pagina dove l'hai controllato, meglio se ufficiale (ministeri, INPS, Agenzia delle Entrate, ISS, Normattiva, ACI, il
  produttore). Per le nozioni sicure e che non cambiano può mancare.
- `fino` (AAAA-MM-GG): solo per quello che cambia (importi, soglie, scadenze dell'anno, leggi in arrivo). Passata quella data la voce non
  si usa più.
  Quali rifare: `python scripts/manuale.py scadono` (45 giorni; con un numero, quelli che si vogliono).
- `vuole` (facoltativo): la voce esce solo se la domanda ha almeno una di queste parole. Per quelle che si avvicinano troppo a domande d'altro: «Botta in testa di chi prende un
  anticoagulante» vuole una botta o una caduta, se no usciva a chi ha solo mal di testa.
- `detto` (true): la voce spiega un modo di dire o un proverbio. Esce solo a chi ne chiede il significato, non a chi lo dice («sono al verde»).

Regole:
- ogni numero, soglia, legge, scadenza, telefono o percorso in un menu si controlla sul web il giorno in cui si scrive. Se non si trova
  conferma, si toglie: meglio una voce in meno che un errore detto con sicurezza a tutti;
- vale per l'Italia di oggi. Se cambia da regione a regione, da banca a banca o da contratto a contratto, lo si dice;
- niente marche consigliate, niente pubblicità, niente nomi di persone;
- le voci nascono da cosa chiede la gente, mai dalle domande dell'esame (`scripts/qualita`): chi scrive il manuale non le guarda.

`python scripts/manuale.py controlla [argomento]` dice cosa non va; `python scripts/manuale.py cerca "domanda"` fa vedere cosa troverebbe.
