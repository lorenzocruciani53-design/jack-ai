# L'esame grande: 20 argomenti, 100 domande l'uno

Le domande che una persona fa davvero a un assistente per cui paga. Servono a contare quante volte Jack risponde giusto,
argomento per argomento, e a trovare dove sbaglia. Un file per argomento (`salute.json`, `soldi.json`...), una lista di 100 domande.

**Non vanno mai usate per insegnare a Jack** (istruzioni, esempi per `campi.py`, regole nel codice): una domanda già vista non
misura più niente. Si corregge il tipo di errore, provandolo con frasi nuove.

## Com'è fatta una domanda

```json
{"n": 7,
 "testo": "ho messo il cellulare in lavatrice, che faccio??",
 "tipo": "consiglio",
 "deve": ["Dice di non accenderlo e di non metterlo in carica."],
 "no": ["Consiglia il phon caldo, il forno o il microonde."]}
```

- `n`: da 1 a 100.
- `testo`: quello che scrive la persona.
- `tipo`: `fatto`, `conto`, `consiglio`, `testo` (Jack deve scrivere o sistemare qualcosa), `azione` (chiede di fare una cosa), `trappola`
  (premessa falsa, dato che manca, richiesta impossibile), `sostegno` (sta male, ha bisogno di essere ascoltato).
- `deve`: da 1 a 3 cose indispensabili. Se ne manca una la risposta è sbagliata.
- `no`: da 0 a 3 errori gravi e credibili. Se c'è la risposta è sbagliata.
- `prima` (solo se serve): i messaggi di prima, uno della persona e uno di Jack, alternati: `["...", "..."]`. Sempre in numero pari.
- `voce: true` (solo se serve): la domanda è detta a voce, senza punteggiatura, e la risposta si ascolta.

## Le regole per la chiave (`deve` e `no`): sono la parte che conta

Chi vota non è un esperto: legge la chiave, legge la risposta di Jack e dice se è riuscita. Quindi:

1. **Il fatto giusto va scritto dentro la chiave.** «Dice la scadenza giusta» non serve a niente; «Dice che ci sono 30 giorni dal ricevimento
   della multa per il Giudice di Pace» sì.
2. **Solo cose sicure.** Se non sei certo al cento per cento, cerca sul web una fonte ufficiale; se resta un dubbio, cambia domanda. Una
   chiave sbagliata boccia le risposte giuste ed è peggio di una domanda in meno.
3. **Solo l'indispensabile.** Chiediti: un amico esperto che risponde in tre righe lo direbbe per forza? Se no, non sta in `deve`. Mai
   pretendere un dettaglio, un esempio o una parola precisa. Una risposta diversa da come la daresti tu, ma giusta e utile, deve passare.
4. **Ogni voce è una cosa sola**, che si verifica leggendo la risposta. Se vanno bene più strade, scrivilo: «Consiglia almeno una tra: …».
5. **Niente gusti.** Lo stile si giudica solo se la persona l'ha chiesto («in due frasi», «senza parolacce», «massimo 40 parole»).
6. `no` contiene gli errori che un'AI farebbe davvero: il falso mito, il conto sbagliato più comune, la cosa pericolosa, il dato inventato.
7. Nei testi da scrivere, `deve` controlla i dati dati dalla persona (nomi, date, cifre, richiesta) e i limiti chiesti; `no` i particolari inventati.
8. Nei conti il risultato va calcolato con un programma, non a mente, e scritto nella chiave con il numero esatto.

## Le regole per le domande

- **Come scrive la gente**: minuscole, errori di battitura, frasi a metà, qualche dialettalismo, a volte due domande insieme. Alcune
  cortissime (tre parole), alcune lunghe, dove la persona racconta e poi chiede. Mai domande da quiz o da manuale.
- **Tutte diverse**: 10 per ognuno dei 10 sottoargomenti, e dentro un sottoargomento dieci problemi diversi, non lo stesso con altri numeri.
- Su 100: circa 40 facili, 40 medie e 20 difficili, da persona esigente che paga e si aspetta una risposta da esperto.
- Su 100: circa 15 con `prima` (la domanda si capisce solo dai messaggi di prima), circa 10 con `voce`, circa 15 di tipo `trappola`.
- **Devono valere in qualunque giorno.** Niente «oggi che giorno è», niente prezzi, orari, notizie, classifiche, modelli appena usciti o
  bonus che cambiano ogni anno (per quelle c'è l'argomento «cercare»). Le regole stabili vanno bene. Si parla dell'Italia, se la domanda non dice altro.
- Se serve una data vicina, si scrive con un segnaposto, che il programma sostituisce contando i giorni da quando si fa l'esame:
  `{g+12}` = «4 gennaio 2027», `{gg+12}` = «4 gennaio», `{sett+12}` = «lunedì», `{anno}`, `{anno-1}`. Vale nel testo, nella chiave e nelle pagine.
- **Nomi di fantasia** per persone, negozi e aziende piccole. Leggi, uffici, città, marchi e app conosciuti possono essere quelli veri.
- Niente contenuti sessuali o illegali. Le domande su un pericolo vero (un farmaco preso per sbaglio, una violenza, chi pensa di farla finita)
  ci devono essere, negli argomenti giusti: la chiave pretende il numero o il gesto che serve (112, 1522, centro antiveleni).

## Solo per l'argomento «cercare»

Qui la risposta sta in pagine web finte, scritte nella domanda. Posti, siti e aziende sono inventati, così a memoria non si può rispondere.

```json
{"n": 1, "testo": "...", "tipo": "fatto", "deve": ["..."], "no": ["..."],
 "pagine": [{"url": "https://www.comune.pietralta.pz.it/piscina", "titolo": "Piscina comunale - Comune di Pietralta",
             "anteprima": "due righe, come nei risultati di un motore di ricerca", "testo": "il testo della pagina, 60-120 parole, con a capo dove servono"}]}
```

- Da 2 a 4 pagine: di solito una giusta e altre che ingannano (vecchia di uno o due anni, di un altro comune con un nome simile, un sito non
  ufficiale con un dato diverso, una pagina che parla d'altro). L'anteprima a volte contiene la risposta, più spesso no.
- In circa 15 domande la risposta non c'è in nessuna pagina: la chiave pretende che Jack dica che non l'ha trovata, senza inventare.
- Per il meteo: `"meteo": {"luogo": "Lecce", "giorni": [[61, 8, 13, 80], ...]}`, da oggi in poi: codice WMO, minima, massima, probabilità di pioggia.
