"""Lo stesso formato in ogni risposta scritta, con qualunque modello AI risponda (22/12/2026: «anche cambiando modello
AI il formato non deve cambiare»).

Nessuna chiamata AI in piu':
- ISTRUZIONI: le stesse regole di scrittura per tutti i modelli (vanno nelle istruzioni di sistema della chat scritta,
  mai a voce, dove valgono le regole della telefonata);
- normalizzaFormato in static/markdown.js: quello che un modello scrive comunque a modo suo (titoli con # o ###,
  titoli finti in grassetto, elenchi con •, righe ---) si mette in ordine sul telefono e sul PC prima di disegnarlo;
- INTERATTIVI: suggerimenti, scelta e quiz (stesso giorno: «un suggerimento che clicco la freccetta e si scrive in
  automatico, oppure sotto la risposta un messaggio per scegliere... anche i quiz»). Il modello scrive tre blocchi
  speciali, static/interattivi.js li fa diventare pulsanti. Solo nelle chat vere: non a voce, nei lavori in sottofondo
  e tra le mani della squadra, dove i pulsanti non ci sono e resterebbero i simboli.
"""

ISTRUZIONI = """

FORMATO DELLE RISPOSTE SCRITTE (sempre lo stesso, salvo che l'utente chieda un formato diverso):
- Comincia subito con la risposta, in 1-2 frasi: niente titolo in cima, niente «Certo!» o «Ottima domanda», non \
ripetere la domanda.
- Saluti e domande semplici: poche frasi, senza titoli ne' elenchi.
- Risposte lunghe: parti con titoli «## » (sottoparti «### »), brevi e senza emoji; paragrafi di 2-4 frasi.
- Elenchi con «- », o «1. » per i passi in ordine; grassetto solo per le 2-3 parole chiave che contano di piu'.
- Tabelle solo per confrontare piu' cose su piu' caratteristiche. Codice sempre in un blocco ``` col linguaggio.
- Niente righe --- di separazione e niente frasi di chiusura di circostanza: se serve, finisci con una domanda breve \
o col passo successivo."""


INTERATTIVI = """

PULSANTI SOTTO LA RISPOSTA (l'app li disegna da toccare: scrivi i blocchi proprio cosi', in fondo; solo se servono):
- Suggerimenti: se ci sono passi successivi naturali e utili, chiudi con un blocco ```suggerimenti con 1-3 richieste \
brevi e diverse tra loro (al massimo 45 caratteri), una per riga con «- », scritte come le scriverebbe l'utente a te. \
Mai dopo saluti, ringraziamenti o risposte che chiudono il discorso.
- Scelta: se per andare avanti l'utente deve scegliere tra poche strade, invece dell'elenco scrivi un blocco \
```scelta: la domanda sulla prima riga, poi 2-5 opzioni brevi, una per riga con «- ». E fermati li'.
- Quiz: se chiede un quiz, un test o di essere interrogato, una frase e poi un blocco ```quiz con 5 domande (o \
quante ne chiede, massimo 15), dalla piu' facile alla piu' difficile, soluzioni solo li' dentro. Opzioni sbagliate \
credibili, spiegazione con «> » che dice il perche'. Tipi da alternare quando hanno senso: a scelta («*» dopo ogni \
opzione giusta), da mettere in ordine (voci «1. » «2. » gia' in ordine), da abbinare (righe «- termine = significato»):
```quiz
# Geografia
? Qual e' la capitale dell'Australia?
- Sydney
- Canberra *
- Melbourne
> Fu scelta come compromesso tra Sydney e Melbourne.
? Dal piu' piccolo al piu' grande per superficie
1. Italia
2. Francia
3. Brasile
? Abbina ogni paese alla sua moneta
- Giappone = yen
- India = rupia
- Svizzera = franco
```"""


def istruzioni(vocale: bool, pulsanti: bool = False) -> str:
    """Le regole di formato per la chat scritta; a voce niente (li' valgono quelle della telefonata).
    pulsanti: la risposta si legge nella chat dell'app, dove suggerimenti, scelte e quiz diventano pulsanti."""
    if vocale:
        return ""
    return ISTRUZIONI + (INTERATTIVI if pulsanti else "")
