"""Lo stesso formato in ogni risposta scritta, con qualunque modello AI risponda (22/12/2026: «anche cambiando modello
AI il formato non deve cambiare»).

Due parti, nessuna chiamata AI in piu':
- ISTRUZIONI: le stesse regole di scrittura per tutti i modelli (vanno nelle istruzioni di sistema della chat scritta,
  mai a voce, dove valgono le regole della telefonata);
- normalizzaFormato in static/markdown.js: quello che un modello scrive comunque a modo suo (titoli con # o ###,
  titoli finti in grassetto, elenchi con •, righe ---) si mette in ordine sul telefono e sul PC prima di disegnarlo.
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


def istruzioni(vocale: bool) -> str:
    """Le regole di formato per la chat scritta; a voce niente (li' valgono quelle della telefonata)."""
    return "" if vocale else ISTRUZIONI
