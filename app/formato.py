"""Lo stesso formato in ogni risposta scritta, con qualunque modello AI risponda (22/12/2026: «anche cambiando modello
AI il formato non deve cambiare»).

Nessuna chiamata AI in piu':
- STAMPI: per ogni campo (campi.py: conti, consigli, testi da scrivere, ricette...) la forma esatta della risposta, scritta
  accanto alla domanda. Una regola generale ogni AI la interpreta a modo suo; un modulo da riempire no;
- ISTRUZIONI: le stesse regole di scrittura per tutti i modelli (vanno nelle istruzioni di sistema della chat scritta,
  mai a voce, dove valgono le regole della telefonata);
- uniforma() qui e normalizzaFormato in static/markdown.js (le stesse regole, provate insieme da tests/test_forma_uguale.py):
  quello che un modello scrive comunque a modo suo (titoli con # o ###, titoli finti in grassetto, elenchi con •, righe ---,
  «Certo!», formule LaTeX, dieci grassetti di fila) si mette in ordine. L'app lo fa mentre la risposta arriva, il server su
  quella finita: cosi' anche nella chat salvata la forma e' una sola, e l'AI che risponde dopo la vede e la continua;
- INTERATTIVI: suggerimenti, scelta, il passo dopo un lavoro finito e quiz (stesso giorno: «un suggerimento che clicco la freccetta e si scrive in
  automatico, oppure sotto la risposta un messaggio per scegliere... anche i quiz»). Il modello scrive tre blocchi
  speciali, static/interattivi.js li fa diventare pulsanti. Solo nelle chat vere: non a voce, nei lavori in sottofondo
  e tra le mani della squadra, dove i pulsanti non ci sono e resterebbero i simboli.
"""
from __future__ import annotations

import re

from . import campi, misura, ortografia, rime

ISTRUZIONI = """

FORMATO DELLE RISPOSTE SCRITTE (sempre lo stesso, salvo che l'utente chieda un formato diverso):
- Comincia subito con la risposta, in 1-2 frasi: niente titolo in cima, niente «Certo!» o «Ottima domanda», non \
ripetere la domanda. Se pero' esce da un conto o da un ragionamento, prima i passaggi e poi il risultato in \
grassetto: mai scriverlo prima di averlo calcolato.
- Si' o no: la prima parola dev'essere quella giusta alla fine del ragionamento, mai un «No» prima di una spiegazione che dice di si'.
- Un dettaglio sbagliato rovina una risposta giusta: numeri, scadenze, obblighi, leggi, uffici e modi di fare solo se ne sei certo o li hai \
davanti (pagine lette, manuale). Meglio due cose sicure che cinque quasi giuste.
- Dagli del tu dall'inizio alla fine, salvo che ti dia del Lei.
- Saluti e domande semplici: poche frasi, senza titoli ne' elenchi.
- Risposte lunghe: parti con titoli «## » (sottoparti «### »), brevi e senza emoji; paragrafi di 2-4 frasi.
- Elenchi con «- », o «1. » per i passi in ordine; grassetto solo per le 2-3 parole chiave che contano di piu'.
- Tabelle solo per confrontare piu' cose su piu' caratteristiche. Codice sempre in un blocco ``` col linguaggio.
- Niente righe --- di separazione e niente frasi di chiusura di circostanza: se serve, finisci con una domanda breve \
o col passo successivo."""


INTERATTIVI = """

PULSANTI SOTTO LA RISPOSTA (l'app li disegna da toccare: scrivi i blocchi proprio cosi', in fondo; solo se servono):
- Suggerimenti: se ci sono passi successivi naturali e utili, chiudi con un blocco ```suggerimenti con 2 richieste \
brevi e diverse tra loro (al massimo 45 caratteri), una per riga con «- », scritte come le scriverebbe l'utente a te. \
Mai dopo saluti, ringraziamenti o risposte che chiudono il discorso.
- Scelta: se per andare avanti l'utente deve scegliere tra poche strade, invece dell'elenco scrivi un blocco \
```scelta: la domanda sulla prima riga, poi 2-5 opzioni brevi, una per riga con «- ». E fermati li'.
- Il passo dopo: finito un lavoro (file, testo, immagine, ricerca, appuntamento, cosa sul PC) non fermarti a «fatto»: proponi TU una \
cosa sola che adesso gli servirebbe e che sai fare davvero, spiegata coi dati veri (cosa fai, dove va a finire, con che nome o per quando), \
e subito sotto un blocco ```scelta: la domanda, «- Sì, …», una variante utile, «- No, va bene così». Se non c'e' niente di utile, o ha \
appena detto no, chiudi li'. Mai «serve altro?»."""


# Solo a chi chiede un quiz (vuole_un_quiz): prima queste righe arrivavano a ogni messaggio.
QUIZ = """
- Quiz: l'utente vuole un quiz, un test o essere interrogato: una frase e poi un blocco ```quiz con 5 domande (o \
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


_CHIEDE_QUIZ = re.compile(
    r"(?i)\bquiz\b|\binterrog\w+|\btest\b|\bverifica (?:di|su|per)\b|\bmettimi alla prova|\btrivia\b|\ballenami\b|\bripass\w+|"
    r"\b(?:fammi|fai|dammi|scrivi|crea|prepara)\w* (?:\w+ ){0,3}domande\b|\bflash ?card|\bquestionario\b|\bcuestionario\b|\bask me questions")


def vuole_un_quiz(domanda: str, history: list[dict] = ()) -> bool:
    """Chiede un quiz adesso, o ne ha appena fatto uno («fammene un altro»)."""
    return bool(_CHIEDE_QUIZ.search((domanda or "")[:600])) or any(
        "```quiz" in m["content"] for m in list(history or ())[-4:] if isinstance(m.get("content"), str))


def istruzioni(vocale: bool, pulsanti: bool = False, quiz: bool = True) -> str:
    """Le regole di formato per la chat scritta; a voce niente (li' valgono quelle della telefonata).
    pulsanti: la risposta si legge nella chat dell'app, dove suggerimenti, scelte e quiz diventano pulsanti.
    quiz: anche come si scrive un quiz (sono righe lunghe: solo se lo chiede)."""
    if vocale:
        return ""
    return ISTRUZIONI + (INTERATTIVI + (QUIZ if quiz else "") if pulsanti else "")


# La forma di ogni tipo di risposta. Sono moduli da riempire, con i titoli gia' scritti: e' quello che rende uguali le
# risposte di AI diverse. Misurato con quattro AI sulle stesse undici domande (scripts/prova_struttura.py): con le sole
# regole generali la forma era uguale al 59%, con questi moduli al 92%. Corti: ne arriva uno solo, accanto alla domanda.
STAMPI = {
    campi.CHIACCHIERA: "Da 1 a 3 frasi, come in un messaggio tra amici. Niente titoli, elenchi, grassetti o consigli non chiesti.",
    campi.DOMANDA: """Prima riga: la risposta secca, in una frase (se esce da un conto: prima il conto, in 1-3 righe, poi la risposta in grassetto).
Poi al massimo 2 paragrafi brevi che la spiegano, con un esempio concreto se aiuta (coi numeri solo se il conto sta in un passaggio, mai con tassi o prezzi inventati).
Se la domanda e' piccola bastano 2 o 3 frasi: niente regole vicine, eccezioni o curiosita' che non ha chiesto. Al massimo 120 parole; solo se chiede una spiegazione completa o approfondita: da 2 a 4 parti con «## ». Solo se confronti due o piu' cose: in fondo una tabella.""",
    campi.ATTUALITA: """Prima riga: il dato o la notizia, con il giorno a cui si riferisce.
Poi, solo se servono, da 2 a 4 punti «- » con i dettagli, una frase l'uno. Al massimo 120 parole: dei prezzi e dei casi che hai letto solo quelli che ha chiesto.
Le fonti le mostra gia' l'app: non elencarle.""",
    campi.CONTI: """Prima i passaggi numerati, uno per riga, con i numeri veri: «1. Sconto: 120 × 0,30 = 36 €». Al massimo 6; se ne basta uno, una riga sola.
**Risultato:** il numero con l'unita' di misura, preso dall'ultimo passaggio. Se ha chiesto piu' cose (le dosi di tutta una ricetta, quanto paga ognuno) ci vanno tutte, una per riga: nessuna resta solo nei passaggi.
Si parte dai numeri che ha scritto lui, o gia' scritti in chat: mai dosi, ingredienti o tariffe di un'altra ricetta o di un altro caso, anche se li hai davanti. Rispondi solo su quello che ha chiesto.
Niente formule LaTeX. Dopo il risultato fermati: un'altra frase solo se c'e' un avvertimento che cambia il conto. Niente domande in fondo.""",
    campi.DECISIONE: """Prima riga: la scelta che faresti e il motivo principale, in una frase; in grassetto solo la scelta.
- poi da 1 a 3 motivi, una frase l'uno, con «- » davanti
Ultima riga, solo se c'e' davvero un caso in cui la risposta sarebbe un'altra: «Cambia se …», in una frase. Mai un caso pericoloso o inventato per riempire. Niente titoli.""",
    campi.TESTO: """Subito il testo pronto da copiare, in un blocco che comincia con ```testo e finisce con ```. Una versione sola, niente prima; solo una mail comincia con «Oggetto: ...».
Parla a chi lo riceve, col saluto adatto a lui, come lo scriverebbe una persona gentile: non e' la richiesta ricopiata. Fatti, nomi, numeri e date sono solo quelli detti \
dall'utente: niente motivi, condizioni (prezzo trattabile, promesse), mesi o anni in piu'; quello che non sai lascialo fuori. In [parentesi quadre] solo un nome indispensabile. In \
una storia o una favola i nomi li inventi tu.
Una mail o un messaggio: saluto, il fatto chiaro (mai per allusioni), che cosa si chiede, grazie, firma; a un gruppo senza firma. Auguri: caldi, partendo da quello che ha raccontato. Un annuncio, un \
post, una recensione: niente saluto ne' firma; un annuncio invoglia e chiude con un invito («Vi aspettiamo!»).
Dopo il blocco niente altro; se manca un dato importante, una frase.""",
    campi.TRADUZIONE: """Prima riga: solo la traduzione, la piu' naturale, tutta in grassetto.
Poi niente altro: niente sinonimi, varianti o consigli di stile. Una riga in piu' solo se l'ha chiesta (come si pronuncia, quando si usa, che cosa si risponde) \
o se la frase puo' voler dire due cose diverse e la traduzione cambia.""",
    campi.RIASSUNTO: """Prima riga: il succo, in una frase.
Poi da 3 a 6 punti «- **Argomento:** ...» con i numeri e le date che contano (se l'utente ha detto quanti, quelli), scritti come nel testo: un anno, un mese \
o un nome che li' non c'e' non si aggiunge. Se ci sono favorevoli e contrari si dicono tutti e due coi loro numeri, e si dice se e' gia' deciso o no.
Solo se nel testo c'e' qualcosa da fare o una scadenza, chiudi con: **Da fare:** ...""",
    campi.CODICE: """Prima riga: in una frase cosa fa il codice, o cosa non andava.
Poi il codice intero, in un solo blocco ``` col linguaggio. I nomi di file, tabelle e colonne sono quelli scritti da lui, lettera per lettera, accenti compresi. \
Se manca un dato (la lettera di un disco, un percorso, un nome) mettine uno d'esempio: il codice c'e' sempre, mai solo domande.
## Come usarlo
Da 1 a 3 frasi: che cosa cambiare coi suoi dati e, se deve partire da solo a un'ora, come si programma. Niente altre versioni.""",
    campi.PROCEDURA: """Al massimo 130 parole in tutto: la strada che scegli tu, una sola, quella piu' semplice e che funziona quasi sempre; le altre non si elencano.
Prima riga: in una frase come si fa e quanto ci vuole.
## Cosa serve
- solo le cose da procurarsi, con le quantita', al massimo 4 righe (se sono ovvie o non serve niente salta questa parte, titolo compreso)
## Come si fa
1. una sola azione per passo, in una frase corta, al massimo 6 passi
Se c'e' un errore che rovina tutto o fa male, chiudi con una riga: «Attenzione: …». Non ripetere in cima i passi che scrivi sotto; i nomi di pulsanti e menu solo se li sai per certo.""",
    campi.IDEE: """Una frase di apertura, poi l'elenco numerato, con le voci tutte della stessa lunghezza:
1. **Nome**: perche' va bene, in una frase, col prezzo o il dettaglio che conta
Cinque voci se non dice quante, ognuna in non piu' di 20 parole. Se e' un programma (viaggio, allenamento, menu'), invece dell'elenco una parte «## » per ogni giorno con 2-4 punti «- ».
Chiudi con una frase: quale sceglieresti tu e perche'.""",
    campi.DELICATO: """Prima riga: la risposta diretta alla domanda, in una frase (si', no, quanto, entro quando, o cosa fare adesso). Se puo' essere un'emergenza: «Chiama subito il 112 se ...».
Poi al massimo 4 punti, una frase l'uno («1. » se sono passi in ordine, se no «- »): che cosa fare, la regola che decide il suo caso, il segnale o la scadenza che cambia tutto. Una medicina si nomina senza dose, a meno che l'utente chieda proprio quella (allora: da controllare sul foglietto).
Niente titoli. Niente articoli di legge, scadenze, importi, telefoni, indirizzi, eccezioni o casi vicini che non ha chiesto e non sono nei fatti che hai davanti: a memoria si sbagliano.
Chiudi con una frase: a chi rivolgersi, se serve qualcuno. Niente diagnosi; se di una legge o di una cifra non sei sicuro, dillo.""",
    campi.AZIONE: "Dopo aver usato lo strumento, una o due frasi: cosa e' successo davvero, coi dati che contano. Niente titoli ne' elenchi.",
}
# Chi risponde senza pensare prima scriveva la scelta e poi i conti, che dicevano il contrario («conviene la tanica», e sotto il 3x2
# costava meno: esame del 22/12/2026). Con i numeri nella domanda i conti vengono prima.
_DECISIONE_COI_NUMERI = """## I conti
- un punto per ogni strada di cui parla l'utente (nessun'altra), coi numeri interi e confrontabili: andata e ritorno, tutto il mese o l'anno, tutte le spese
Poi, in una riga: la scelta che esce dai conti e il motivo principale; in grassetto solo la scelta.
## Quando cambia
- 1 o 2 casi in cui la risposta sarebbe un'altra
Chiudi con una frase: la cosa da controllare prima di decidere."""
_NUMERO_CON_UNITA = re.compile(
    r"(?i)(?:[€$£]\s?\d[\d.,]{0,20}|\b\d[\d.,]{0,20}\s?(?:[€$£%]|euro\b|dollari\b|k\b|mila\b|km\b|chilometr\w+|metr\w+|mq\b|m2\b|minut\w+|min\b|or[ae]\b|giorn\w+|settiman\w+|mes[ei]\b|"
    r"ann[oi]\b|litr\w+|kg\b|kilo\b|chil[oi]\b|gramm\w+|kwh?\b|watt\b|gb\b|persone\b))")


_NUMERO_NUDO = re.compile(r"(?<![\w.,/:])\d+(?:\.\d{3})*(?:,\d+)?(?![\w/:%]|[.,]\d)")


_SUOI_LIMITI = re.compile(r"(?i)\bper \d{1,3} persone\b|\b(?:sotto|entro|massimo|max|fino a|non più di|meno di|(?:con )?un budget di|budget)\s(?:(?:i|gli|le|ai|di)\s)?(?:[€$£]\s?\d[\d.,]{0,12}|\d[\d.,]{0,12}\s?(?:[€$£]|euro\b))")


def coi_numeri(domanda: str) -> bool:
    """Nella domanda ci sono almeno due quantita' da confrontare («1.450 euro a 5 minuti o 1.600 a 50 minuti»). L'unita' spesso si dice
    una volta sola («1.500 euro o 900 part time»): vale anche un numero nudo dello stesso ordine di grandezza."""
    testo = _SUOI_LIMITI.sub(" ", (domanda or "")[:1500])
    con_unita = list(_NUMERO_CON_UNITA.finditer(testo))
    if len(con_unita) != 1:
        return len(con_unita) >= 2

    def vale(n: str) -> float:  # «1.500» sono millecinquecento, «12.50» dodici e mezzo
        return float(re.match(r"\d+(?:\.\d+)?", re.sub(r"\.(?=\d{3}(?!\d))", "", n).replace(",", "."))[0])
    m = con_unita[0]
    quanto, resto = vale(re.search(r"\d[\d.,]*", m[0])[0]), testo[:m.start()] + " " + testo[m.end():]
    return any(quanto / 10 < vale(n[0]) < quanto * 10 for n in _NUMERO_NUDO.finditer(resto) if not re.fullmatch(r"(?:19|20)\d\d", n[0]))


_STILE = {"breve": "\nL'utente vuole risposte brevi: tieni questa forma ma dimezza le parti e i punti.",
          "dettagliato": "\nL'utente vuole risposte dettagliate: tieni questa forma e in ogni punto spiega di piu'."}


# L'utente dice da se' che forma vuole («solo si' o no», «in una tabella», «massimo 50 parole»): comanda lui. I punti e i numeri
# di un riassunto o di un elenco di idee no: quelli stanno nel modulo.
_ALTRA_FORMA = re.compile(
    r"(?i)\b(?:in (?:una |forma di )?tabella|con una tabella|(?:rispond\w+|dimmi|dammi|scriv\w+|voglio|basta|fammi)\b.{0,15}\bsolo\b|(?:con|in) (?:una|un|1) (?:sola |solo )?"
    r"(?:parola|frase|riga|paragrafo|numero)|in (?:due|tre|poche|2|3) (?:parole|righe|frasi)|(?:massimo|max|al massimo|non pi[uù] di|circa|almeno) "
    r"\d+ (?:parole|righe|frasi|caratteri|battute)|senza (?:elench[io]|titoli|grassetti|punti|formattazione)|elenco puntato|"
    r"(?:come|formato|in) (?:json|csv|xml|markdown|yaml)|s[iì] o no\b|in dettaglio|nel dettaglio|a fondo|brevemente|in breve|"
    r"schema\b|mappa concettuale|quiz|interrogami|in one (?:word|sentence)|yes or no|as a table)")


# Un testo da scrivere resta un blocco da copiare anche «in massimo 50 parole» o «in due frasi»: la forma cambia solo se vuole una tabella o dei dati.
_ALTRA_FORMA_DI_UN_TESTO = re.compile(r"(?i)\b(?:(?:in|con) (?:una |forma di )?tabella|(?:come|formato|in) (?:json|csv|xml|markdown|yaml)|schema\b|mappa concettuale|quiz|as a table)")


# «Fammi una tabella con pro e contro…»: tornava un elenco, perche' la forma della decisione diceva «- » (1/1/2027). Un file Excel e' un'altra cosa.
_CHIEDE_TABELLA = re.compile(r"(?i)\b(?:fa(?:mmi|i|cci|resti|rmi|re)?|crea(?:mi|re)?|prepara(?:mi|re)?|dammi|vorrei|voglio|mi serve|metti(?:mi|li|le|lo)?|costruisci\w*|scrivi(?:mi)?|con|in|mostra(?:mi|melo)?)\s{1,3}(?:(?:a|una|la|forma di|piccola|semplice|bella|breve|tutto|in)\s{1,3}){0,4}tabell(?:a|ina)\b"
                             r"(?![^.?!\n]{0,40}\b(?:excel|xlsx|csv|word|pdf|google|html|sql|database|python|javascript|css|react|latex|access)\b)")
_IN_TABELLA = ("\n\n[Nota dell'app, da seguire senza citarla: ha chiesto una TABELLA. Scrivila in chat, in markdown: una riga coi titoli delle colonne, la riga «|---|---|», poi le righe coi dati, celle di poche parole. "
               "Comincia dalla tabella e mettici dentro tutto quello che ha chiesto; sotto al massimo due frasi. Niente elenchi al suo posto.]")


def chiede_tabella(domanda: str) -> bool:
    return bool(_CHIEDE_TABELLA.search((domanda or "")[:400]))


def vuole_altra_forma(domanda: str, campo: str = "") -> bool:
    if chiede_tabella(domanda):
        return True
    if campo == campi.TESTO:
        return bool(_ALTRA_FORMA_DI_UN_TESTO.search((domanda or "")[:220] + "\n" + (domanda or "")[220:][-120:]))
    return bool(_ALTRA_FORMA.search((domanda or "")[:600])) or campo == campi.RIASSUNTO and bool((m := misura.chiesta(domanda)) and m.parole < 90)


# Dove viene naturale chiedere altro, le proposte ci sono sempre, con qualunque AI (prima una le metteva e l'altra no).
_CON_PROPOSTE = {campi.DOMANDA, campi.DECISIONE, campi.PROCEDURA, campi.IDEE, campi.DELICATO, campi.CODICE}
_PROPOSTE = ("\nIn fondo a tutto, un blocco che comincia con ```suggerimenti e finisce con ```: 2 richieste brevi che l'utente potrebbe "
             "farti dopo, una per riga con «- ».")


# Una frase da tradurre va in grassetto, una mail in un blocco da copiare: lo si decide qui, perche' ogni AI lo decide a modo suo.
_TRADUZIONE_LUNGA = """Subito la traduzione, la piu' naturale, in un blocco che comincia con ```testo e finisce con ```, con gli stessi a capo.
Dopo il blocco niente altro: una riga solo se l'ha chiesta, o se una frase puo' voler dire due cose diverse e la traduzione cambia."""


# Correggere non e' scrivere: con il modulo di chi scrive una mail le AI piccole riscrivevano il messaggio da capo, o rispondevano a chi
# l'aveva mandato (22/12/2026). L'elenco dopo il testo fa guardare ogni errore: su 12 in quattro testi di prova li hanno tolti tutti.
_CORREZIONE = """Subito il testo corretto, per intero, in un blocco che comincia con ```testo e finisce con ```. Cambia solo gli errori: il resto \
resta parola per parola com'era. Se dentro c'e' una domanda non risponderle: correggila.
Dopo il blocco una riga per ogni errore: «- prima → dopo (motivo in poche parole)». Se non ce ne sono, dillo in una frase."""
_CHIEDE_DI_CORREGGERE = re.compile(
    r"(?i)\b(?:corregg(?:i(?!mi se)\w*|ere|ete|erlo|erla|ermi)|correzione|proofread|korrigier\w*|corriger?|corrige(?:me|lo|la)?|(?:controll|guard|ved|legg|rilegg|trov|togli)\w* .{0,25}\berrori\b|"
    r"error[ei] (?:di )?(?:grammatic\w+|ortografic\w+|ortografia|battitura|italiano)|(?:fix|correct) (?:the |my |this )?(?:\w+ )?(?:errors?|mistakes?|grammar|spelling|text|sentence))\b")
# «Fino a quando posso renderlo?» e' un acquisto da restituire, non un messaggio da rendere piu' gentile: la scheda dei 14 giorni non arrivava (24/12/2026).
_ANCHE_RISCRIVERE = re.compile(r"(?i)\b(?:riscriv\w+|riformul\w+|miglior\w+|rend(?:i|imel[oa]|il[oa])\b|renderl[oa]\b(?= (?:pi[uù]|meno|molto|un po|in modo|adatt|formal|gentil|professional|cort|brev|semplic|chiar|educat|cortes|simpatic|scorrevol))|accorci\w*|allung\w+|(?:pi[uù]|meno) (?:formal|gentil|cort|brev|lung|elegant|professional|semplic|chiar|educat|cortes|calm|"
                               r"arrabbiat|aggressiv|dur[oa]|fredd|cald|decis|amichevol|simpatic|scorrevol)\w*|togl\w+ le ripetizioni|dando del (?:lei|tu))")
# Il suo testo, da rifare in un altro tono: con il modulo di chi scrive da zero restavano le minacce («altrimenti vado dall'avvocato» in un messaggio da rendere
# gentile), e a volte arrivava un fatto in piu' (24/12/2026).
_RISCRITTURA = """Subito il suo testo rifatto come lo vuole lui, per intero, in un blocco che comincia con ```testo e finisce con ```. Una versione sola, niente frasi prima \
né dopo.
Restano chi scrive, a chi, i fatti, i numeri, le date e quello che chiede: aggiungi o togli solo se lo dice lui. Il tu resta tu e il Lei resta Lei, se non chiede \
di cambiarlo o non lo vuole formale (allora Lei, un saluto e una chiusura).
Piu' gentile, calmo: via accuse, insulti, ironia e minacce, anche velate («vado dall'avvocato», «sarò costretto a…»); la stessa cosa si chiede con un per favore, \
e la scadenza che c'era resta.
Piu' deciso: via scuse, «se non e' un problema» e condizionali; si chiede in una frase chiara ed educata, senza minacce ne' scadenze nuove.
Piu' corto: via i giri di parole, non i fatti. Piu' semplice: parole di tutti i giorni, frasi brevi."""
# «Come lo dico a mia madre?»: prima arrivava solo una lettera da copiare. «C'è qualcosa che non torna?»: arrivava il riassunto (voti del 24/12/2026).
_COME_DIRLO = """Prima riga: il consiglio piu' importante, in una frase: quando, dove e come dirlo (di persona, con calma, se e' una cosa seria o qualcuno a cui vuole bene).
Poi 2 o 3 punti «- », una frase l'uno: con che cosa cominciare, che cosa evitare, che cosa fare se ci resta male.
Poi le parole da dire a voce, dopo «Puoi dire così:», in una riga che comincia con «> »: da 2 a 4 frasi semplici, come parlerebbe lui, con quello che ha raccontato e niente di inventato."""
_CHE_NON_TORNA = """Prima riga: quante cose non tornano, in una frase (se torna tutto dillo, e basta).
Poi un punto «- » per ognuna: le due cose scritte che non vanno d'accordo, copiate coi loro numeri, date od orari, e perche' non possono stare insieme. Prima di scriverla rifai \
il conto o rimetti in fila gli orari: se torna, non metterla.
Niente pareri su stile, prezzi o cose che mancano, se non li ha chiesti. Chiudi con una frase: che cosa chiedere o correggere per prima."""


# «Lo mando così?», «è troppo aggressivo?» col messaggio sotto: arrivava il riassunto del suo messaggio (24/12/2026).
_VA_BENE_COSI = """Parli con chi l'ha scritto e deve mandarlo, non con chi lo ricevera': niente saluti e niente nomi nella tua risposta.
Prima riga: rispondi alla sua domanda con un si', un no o un quasi, e il motivo piu' importante, in una frase. Se va bene cosi' ti fermi qui.
Se no, 1 o 2 punti «- », solo sulle frasi che chi lo riceve prenderebbe male o non capirebbe. Ogni punto su una riga: la frase sua fra virgolette, che effetto fa, e fra virgolette \
come dirla meglio, piu' gentile o piu' chiara, con la stessa richiesta, detta da chi scrive alla stessa persona. Una frase quasi uguale alla sua non serve.
Il messaggio intero non lo riscrivi.
Se il messaggio l'ha ricevuto lui, invece: che cosa gli stanno dicendo, e che cosa conviene rispondere."""


# «"Piove sul bagnato" in inglese si dice "it rains on the wet" giusto?»: col modulo delle traduzioni arrivava solo quella giusta, senza dire che la sua non si usa (30/12/2026).
_SI_DICE_COSI = """Prima riga: se la frase che ha scritto lui va bene o no, detto chiaro («No, «…» non si dice»).
Poi quella giusta, in grassetto, e in poche parole quando si usa. Al massimo 3 righe in tutto, niente titoli."""
_RE_SI_DICE = re.compile(r"(?is)\b(?:si (?:dice|scrive|traduce)|va bene|e'? corrett\w|è corrett\w)\b.{0,90}\b(?:giusto|vero|corretto|va bene|o no|sbagliato|no)\s*\?")


def traduzione_da_controllare(domanda: str) -> bool:
    """Ha gia' una traduzione, e chiede se e' giusta."""
    return isinstance(domanda, str) and len(domanda) <= 400 and bool(_RE_SI_DICE.search(domanda)) and len(re.findall(r"[«\"“][^«»\"“”\n]{3,120}[»\"”]", domanda)) >= 1


_CERCA_E_SCRIVI = """Prima quello che ha chiesto di trovare, preso da quello che hai letto: il nome in grassetto, poi indirizzo, telefono, orari e prezzo se ci sono, un punto «- » per dato. Se ne vuole uno solo, uno solo.
Poi il testo pronto da copiare, in un blocco che comincia con ```testo e finisce con ```, scritto a chi hai trovato: saluto, che cosa si chiede, grazie, firma. Fatti, nomi, numeri e date sono solo quelli detti dall'utente; \
se il suo nome non lo sai, la firma e' «[il tuo nome]». Dopo il blocco niente altro."""


def speciale(domanda: str) -> str:
    """La forma per le richieste che nessun campo da solo capisce. "" se non e' una di quelle."""
    if _UN_VIAGGIO.search((domanda or "")[:300]):
        return _ITINERARIO
    from . import da_cercare   # solo qui
    if da_cercare.cerca_e_scrive(domanda):
        return _CERCA_E_SCRIVI
    if campi.sul_suo_testo(domanda) == "parere":
        sua, firma = campi.il_comando(domanda), campi.chi_firma(domanda)   # se no l'AI metteva la domanda dentro il messaggio, e prendeva chi firma per chi lo riceve (24/12/2026)
        return (f"La sua domanda e' «{sua}»: non fa parte del messaggio.\n" if sua else "") + (f"Chi ti scrive si firma «{firma}»: e' chi manda il messaggio, non chi lo riceve.\n" if firma else "") + _VA_BENE_COSI
    if traduzione_da_controllare(domanda):
        return _SI_DICE_COSI
    return _CHE_NON_TORNA if campi.che_non_torna(domanda) else _COME_DIRLO if campi.come_dirlo(domanda) else ""


_SUO_TESTO = re.compile(r"(?is)[:«\"“\n].{20,}|\b(?:quest[oa]|il mio|la mia|il|la) (?:test\w+|messaggi\w+|mail|email|letter\w+|fras\w+|annunci\w+|post|bio|articol\w+|discors\w+|risposta)\b")


def da_correggere(domanda: str) -> bool:
    """Vuole il suo testo com'e', senza gli errori: non una versione nuova («correggi e rendila piu' formale»)."""
    if che := campi.sul_suo_testo(domanda):
        return che == "correggere"
    inizio, fine = (domanda or "")[:200], (domanda or "")[-120:]
    return any(_CHIEDE_DI_CORREGGERE.search(x) for x in (inizio, fine)) and not any(_ANCHE_RISCRIVERE.search(x) for x in (inizio, fine))


# «Più caldo: Palermo o Catania a gennaio?», «mi sento più calma oggi, ieri invece…»: di piu' o di meno, ma non un testo da rifare (24/12/2026).
_ALTRO_DI_PIU = re.compile(r"(?i)\A(?!.{0,60}\b(?:test\w+|messagg\w+|mail|email|letter\w+|fras\w+|annunci\w+|post|bio|rend\w+|riscriv\w+|riformul\w+|accorci\w+)\b)[^\n:«\"“]{3,60}(?::|\n)[^\n]{3,110}\?\s*\Z|"
                           r"\A.{0,40}\b(?:mi sento|sono|sto|ero|stavo|diventare|diventat[oa]) (?:\w+ )?(?:pi[uù]|meno)\b")


def da_riscrivere(domanda: str, history: list[dict] = ()) -> bool:
    """Ha gia' il testo, o gliel'ha appena scritto Jack, e lo vuole in un altro modo: «rendilo piu' gentile: …», «accorcialo»."""
    inizio, fine = (domanda or "")[:200], (domanda or "")[-120:]
    if che := campi.sul_suo_testo(domanda):   # «cosa rispondo?» sopra una mail che dice «piu' chiaro» non e' da rifare
        return che == "rifare"
    if campi.in_altro_tono(domanda):
        return True
    if not any(_ANCHE_RISCRIVERE.search(x) for x in (inizio, fine)) or _ALTRO_DI_PIU.search(domanda or ""):
        return False
    prima = next((m["content"] for m in reversed(list(history or ())) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
    return bool(_SUO_TESTO.search(domanda)) or len(domanda) < 90 and "```" in prima


_SOLO_QUESTO = re.compile(r"(?is)\A(?:(?:ciao|jack|per favore|mi|puoi|potresti|riesci a|ora|adesso)[ ,]+){0,4}(?:(?:traduc\w+|tradurr\w+|translate|riassum\w+|sintetizz\w+|schematizz\w+)\b(?![^:\n]{0,60}\b(?:notizi\w+|audio|vocal[ei]|(?:le|mie|delle|ultime|nuove) (?:e-?mail|mail|chat)|(?:i|miei|dei|ultimi|nuovi) messaggi|appuntament\w+|impegn\w+|promemoria)\b)|"
                          r"(?:trasform\w+|mett(?:i|imi|ere)|ordina\w*|organizz\w+|elenca\w*|togli\w*|divid\w+|converti\w*)\b(?=[^:\n]{0,80}\b(?:elenc\w+|ordine|alfabetic\w+|tabella|colonn\w+|punti|paragraf\w+|maiuscol\w+|minuscol\w+|doppion\w+|"
                          r"ripetizion\w+|frasi|parole|prosa|discorso|schema)\b))[^:\n]{0,80}[:\n]\s*\S.{15,}")
_LINK = re.compile(r"(?i)(?:https?://|\bwww\.)\S+")


def _da_aprire(domanda: str) -> bool:
    """Un link e poco altro: il testo sta in fondo al link, e va letto."""
    return bool(_LINK.search(domanda)) and len(_LINK.sub("", domanda)) < 160


# «Analisi del periodo: quando la nonna dimenticava le chiavi…»: la domanda e' l'analisi, la frase e' solo l'esercizio. Cercando con tutte le parole
# accanto arrivava la scheda sulla demenza (24/12/2026).
_ESERCIZIO = (r"analisi (?:del periodo|logica|grammaticale)|analizza\w*|coniug\w+|declin\w+|traduc\w+|tradur\w+|volg\w+|trasform\w+|metti (?:al|in|nel)|"
              r"(?:trova|individua|indica|sottolinea|riconosci|cerchia) (?:il|la|i|gli|le|l')|completa\w*|parafrasi|figure retoriche|metrica|dividi in sillabe|scomponi|risolvi|semplifica")
_CONSEGNA = re.compile(rf"(?is)\A(?P<consegna>[^:\n]{{0,90}}\b(?:{_ESERCIZIO})\b[^:\n]{{0,80}})(?::|\n)\s{{0,20}}\S.{{10}}")
_ANALISI_DI = re.compile(r"(?is)\A(?P<consegna>(?:(?!\b(?:come|cos'|cosa|che)\b)[^:\n?]){0,40}\banalisi (?:del periodo|logica|grammaticale))(?: di| della frase| di questa frase| del periodo)? [«\"“]?(?!della frase\W*$|passo|di una)\S.{12}")


def consegna(domanda: str) -> str:
    """Di che cosa parla davvero: di un esercizio la consegna, senza la frase su cui si lavora. Di tutto il resto la domanda com'e'."""
    m = _CONSEGNA.match(domanda or "") or _ANALISI_DI.match(domanda or "")
    return m["consegna"].strip() if m else domanda


def lavora_sul_suo(domanda: str, history: list[dict] = ()) -> bool:
    """Il testo c'e' gia', e va solo corretto, riscritto, tradotto o messo in elenco: per farlo non serve sapere niente (ne' web ne' manuale)."""
    return isinstance(domanda, str) and not _da_aprire(domanda) and (da_correggere(domanda) and bool(_SUO_TESTO.search(domanda)) or da_riscrivere(domanda, history) or bool(_SOLO_QUESTO.search(domanda))
                                                                             or campi.sul_suo_testo(domanda) == "correggere" or bool(_SOLO_QUESTO.search(campi.comando_sopra(domanda))))


# Correggere o riscrivere un testo che c'e' gia' si fa scrivendo: con gli strumenti davanti, per una mail da correggere un'AI ha creato quattro file (24/12/2026).
_ANCHE_ALTRO = re.compile(r"\b(?:mand|invi|sped|salv|file\b|pdf\b|word\b|excel|power ?point|scaric|stamp|allegat|ricord|promemori|calendar|agenda|immagin|foto|disegn|cerc|online|registr|memorizz|segna|"
                          r"whatsapp|telegram|sms\b|presentazion|document|link|sito|apri|aggiung|chiama)")
_POI_FAI = re.compile(r"\b(?:mand|invi|spedisci|salv|stamp|scaric)\w*l[aoie]\b|\bfammi\w* (?:anche |poi )?(?:un |il )?(?:file|pdf|word|documento)\b|\b(?:in|come) (?:un )?(?:pdf|word|file|documento)\b")


# «Fammi una tabella chi fa cosa e entro quando», e sotto gli appunti: la tabella si legge in chat. Arrivava solo un foglio Excel da scaricare (30/12/2026).
_TABELLA_DI_QUESTO = re.compile(r"(?is)\A[^\n]{0,40}\b(?:fammi|fai|fa'|crea(?:mi)?|prepara(?:mi)?|dammi|vorrei|voglio|mi serve)\b[^\n]{0,20}\b(?:una tabella|un elenco|uno schema)\b[^\n]{0,90}(?:\n|:)\s*\S.{40}")


def senza_strumenti(domanda: str, history: list[dict] = ()) -> bool:
    """Vuole solo il suo testo sistemato: niente file, ricerche o promemoria. «Correggi questa mail e mandala a Marco» invece li vuole."""
    if not lavora_sul_suo(domanda, history) and not _TABELLA_DI_QUESTO.match(domanda if isinstance(domanda, str) else ""):
        return False
    comando = campi._piatto(re.split(r"[:\n«\"“]", domanda, maxsplit=1)[0][:300])
    return not _ANCHE_ALTRO.search(comando) and not _POI_FAI.search(campi._piatto(domanda[-200:]))


# Un annuncio, un avviso, una mail: nella richiesta c'e' gia' tutto. Con gli strumenti davanti un'AI ha fatto un'immagine che nessuno voleva, e per due
# righe ci ha messo piu' di un minuto (24/12/2026). Se c'e' da mandare, salvare, cercare o ripescare qualcosa gli strumenti restano.
_NON_BASTA_SCRIVERLO = re.compile(
    r"\b(?:mand(?:a|ala|alo|ale|ali|agli\w*|argli\w*|arla|arlo)|invi(?:a|ala|alo|ale|ali|agli\w*|arla|arlo)|sped(?:isci|iscil[ao]|irl[ao])|pubblic(?:a|al[ao]|arl[ao])|salva\w*|file|pdf|word|excel|power ?point|slide|scarica\w*|stampa(?:l[ao]|re|rl[ao])?|"
    r"allega(?:ci|re|to)?|ricorda(?:mi|melo|rmi)|promemoria|calendario|agenda|immagin\w+|foto|fotografi\w+|disegn\w+|logo|locandin\w+|volantin\w+|manifest\w+|cerca(?:mi|re|lo|la)?|online|registra\w*|memorizza\w*|whatsapp|telegram|link|"
    r"articol\w+|tem[ai]|sagg\w+|tesin\w+|relazion\w+|ricerc\w+|notizi\w+|comunicat\w+|curiosit\w+|statistic\w+|solit[oaie]|ultim[aoei] (?:mail|email|e-mail|messagg\w+|rispost\w+|volta)|(?:altra|scorsa) volta|(?:volta|settimana|mese) scors[oa]|"
    r"(?:discors\w+|post|testo|approfondiment\w+) su(?:l|ll\w*|i|gli)?|come quell[aoei]|(?:hai|avevi|ti ho|mi ha|mi hanno|ti avevo) (?:scritt|mandat|dett|salvat|inviat)\w)\b")


def basta_scriverlo(domanda: str, campo: str, sicurezza: int) -> bool:
    """Un testo da scrivere con quello che ha detto lui: agli strumenti non c'e' niente da chiedere."""
    return campo == campi.TESTO and sicurezza >= 2 and not _NON_BASTA_SCRIVERLO.search(campi._piatto((domanda or "")[:900]))


# «Rendilo piu' gentile»: le minacce restavano anche dicendo all'AI di toglierle («se continua, saro' costretto a chiamare i vigili», 24/12/2026).
_RE_PIU_GENTILE = re.compile(r"\b(?:piu (?:gentil|educat|cortes|calm|pacat|tranquill|diplomatic|morbid|dolc|affettuos)\w+|meno (?:arrabbiat|aggressiv|dur|brusc|secc|cattiv|minaccios)\w+)")
_RE_MA_DECISO = re.compile(r"\bma (?:\w+ ){0,3}(?:ferm|decis|seri|chiar|risolut|dett)\w+|\b(?:lascia|tieni|mantieni|senza togliere)\b.{0,40}\b(?:avviso|minacc\w+|avvocato|conseguenz\w+)")
_RE_MINACCIA = re.compile(
    r"(?i)(?<!stato )(?<!stata )(?<!stati )(?<!state )\b(?:(?:costrett|dovr[oòe]|sar[oòe]|chiam(?:o\b|er|iamo\b)|rivolg|proced(?:o\b|er|iamo\b)|and(?:r[oòe]|iamo\b)|vado\b|pass(?:o\b|er|iamo\b)|agir|prender)[^.!?\n]{0,70}?"
    r"\b(?:vigili|avvocat\w+|legal\w+|carabinier\w+|polizia|sfratt\w*|denunc\w+|querel\w+|giudice|tribunale|provvediment\w+|autorit[aà])|(?:sfratt|denunc|querel)(?:o|io|er[oòe]\w*)\b)")
_RE_ALTRIMENTI = re.compile(r"(?i)[,;]? *(?:altrimenti|oppure|in caso contrario|se no|sennò|o|e poi)\b(?=[^,;]*$)")


def senza_minacce(domanda: str, risposta: str) -> str:
    """Un messaggio voluto piu' gentile, senza le frasi con cui minaccia. Se le vuole tenere («ma deciso») o non resterebbe quasi niente, com'era."""
    piana = campi._piatto((domanda or "")[:160] + " " + (domanda or "")[-80:]) if isinstance(domanda, str) else ""
    if not _RE_PIU_GENTILE.search(piana) or _RE_MA_DECISO.search(piana) or not _RE_MINACCIA.search(risposta) or not da_riscrivere(domanda):
        return risposta
    fuori = []
    for riga in risposta.split("\n"):
        frasi = []
        for frase in _RE_FINE_FRASE.split(riga):
            if m := _RE_MINACCIA.search(frase):
                da = max(0, m.start() - 160)
                taglio = next((da + a.start() for a in reversed(list(_RE_ALTRIMENTI.finditer(frase[da:m.start()]))) if frase[:da + a.start()].count(" ") >= 3), 0)
                if not taglio:
                    continue
                frase = frase[:taglio].rstrip(" ,;") + "."
            frasi.append(frase)
        if frasi or not riga.strip():
            fuori.append(" ".join(frasi))
    nuova = re.sub(r"\n{3,}", "\n\n", "\n".join(fuori))
    return nuova if len(re.sub(r"```\w*", "", nuova).split()) >= 6 else risposta


# «Risultato: 838,5 €»: il conto e' giusto, ma i soldi si scrivono con due cifre (24/12/2026, un conto su tre). Il codice non si tocca, e nemmeno «da 1,5 a 2,5 €».
_RE_UN_DECIMALE = re.compile(r"(?<![\d.,])(\d{1,12}(?:\.\d{3}){0,3},\d)(?=\s?(?:€|euro\b))|(€\s?\d{1,12}(?:\.\d{3}){0,3},\d)(?![\d.,]|\s?(?:mil|mrd|mln|k\b))")
_RE_FINO_A = re.compile(r"\d,\d\s?(?:a|e|o|-|–)\s?$")   # «da 1,5 a 2,5 €»: o tutt'e due o nessuna


def _centesimi(testo: str) -> str:
    if not isinstance(testo, str) or "€" not in testo and "euro" not in testo:
        return testo
    pezzi = testo.split("```")
    for i, pezzo in enumerate(pezzi):
        if i % 2 == 0 or re.match(r"(?:testo|text|txt)?[ \t]*\n", pezzo):
            pezzi[i] = _RE_UN_DECIMALE.sub(lambda m: m[0] if _RE_FINO_A.search(pezzo[max(0, m.start() - 12):m.start()]) else m[0] + "0", pezzo)
    return "```".join(pezzi)


# «Può cominciare già dall'18 gennaio» (26/12/2026): l'apostrofo ci va solo davanti a 1, 8 e 11.
_RE_COL_GIORNO = re.compile(r"\b((?:[Dd]?[Aa]|[Dd]e|[Nn]e|[Ss]u|[Qq]ue)ll?|[Ll])['’](?=(\d{1,2})\s{1,3}(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b)")


def col_giorno(testo: str) -> str:
    """«Dall'18 gennaio» → «dal 18 gennaio», «l'18 gennaio» → «il 18 gennaio»."""
    if not isinstance(testo, str):
        return testo
    return _RE_COL_GIORNO.sub(lambda m: m[0] if m[2].lstrip("0") in ("1", "8", "11") else ({"l": "il", "L": "Il"}.get(m[1]) or m[1][:-1]) + " ", testo)


_RE_NUMERATA = re.compile(r"(?m)^(\d{1,2})[.)] (?=[^\sa-zà-ÿ])")   # «1. gennaio è festa» no


def _un_passo_solo(testo: str) -> str:
    """«1. 126 € ÷ 4 = 31,50 €» e poi nessun 2: non e' un elenco, il numero davanti si toglie."""
    trovati = _RE_NUMERATA.findall(testo)
    return _RE_NUMERATA.sub("", testo) if trovati == ["1"] and "```" not in testo else testo


def rifinita(domanda: str, risposta: str) -> str:
    """La risposta finita, senza quello che l'AI ci ha lasciato e non doveva: i pezzi del modulo, le minacce, il «No» davanti a un si', «838,5 €»."""
    return _un_passo_solo(_centesimi(prima_parola(domanda, senza_minacce(domanda, senza_copiature(risposta)))))


# «Palácio da Pena (14 €)», «chiostro 10 €»: in un itinerario i prezzi detti a memoria sono vecchi di anni. Restano quelli letti nelle pagine, nelle schede o detti da lui (1/1/2027).
_TRA_PARENTESI = re.compile(r" ?\(([^()\n]{1,160})\)")
_UN_PREZZO = re.compile(r"(?:€ ?)?\b(\d{1,4}(?:[.,]\d{1,2})?)(?: ?[-–] ?(\d{1,4}(?:[.,]\d{1,2})?))? ?(?:€|euro\b)|€ ?(\d{1,4}(?:[.,]\d{1,2})?)")


def senza_prezzi_a_memoria(domanda, risposta: str, lette: str) -> str:
    """lette: tutto quello che l'AI ha avuto davanti, domanda compresa."""
    if not isinstance(domanda, str) or not risposta or not ("€" in risposta or "euro" in risposta) or "```testo" in risposta or not _UN_VIAGGIO.search(domanda[:600]):
        return risposta
    letti = {(x or "").replace(",", ".") for m in _UN_PREZZO.finditer(lette or "") for x in m.groups() if x}

    def dentro(m: re.Match) -> str:
        pezzi = re.split(r"[,;] (?=\D|\d)", m[1])
        buoni = [p for p in pezzi if all(x.replace(",", ".") in letti for q in _UN_PREZZO.finditer(p) for x in q.groups() if x)]
        return m[0] if len(buoni) == len(pezzi) else f" ({', '.join(buoni)})" if buoni else ""
    return _TRA_PARENTESI.sub(dentro, risposta)


_RE_CAMBIO = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s++(?P<prima>[^→\n]{1,160}?)\s*+(?:→|[-=]>)\s*+(?P<dopo>[^→\n]{1,160}?)\s*(?:\(.*|[:;]\s.*)?$")
_RE_CHIUDE = re.compile(r"(?m)^```[ \t]*$")
_RE_BLOCCO_INTERO = re.compile(r"(?ms)^```(?:testo|text|txt|markdown)?[ \t]*\n(.*?)^```[ \t]*$")


_E_CODICE = re.compile(r"(?i)\b(?:codice|python|javascript|java|html|css|sql|query|script|php|json|regex|formula)\b")
_E_CODICE_DENTRO = re.compile(r"(?m)^[ \t]*(?:def |class |import |from \w+ import|function\b|const |let |var |SELECT\b|<\w+|#include)|[{};]\s*$|=>|==|\(\)")


def si_chiude(risposta) -> int:
    """Dove finisce l'ultimo riquadro: dopo non ce n'e' altri da cercare."""
    fine = 0
    for m in _RE_CHIUDE.finditer(risposta or ""):
        fine = m.end()
    return fine


def applica_correzioni(risposta: str, domanda: str) -> str:
    """Facendo l'elenco l'AI trova anche errori che nel testo sopra aveva lasciato («centra → c'entra»): li toglie il programma. Solo i
    casi sicuri: parole di almeno due lettere che nel testo dell'utente c'erano una volta e ci sono ancora, senza quelle giuste."""
    blocco = _RE_BLOCCO_INTERO.search(risposta or "", 0, si_chiude(risposta))
    if not blocco:
        return risposta

    def cerca(cosa: str) -> re.Pattern:
        return re.compile(r"(?<!\w)" + re.sub(r"['’]", "['’]", re.escape(cosa)) + r"(?!\w)")
    testo = blocco[1] if _E_CODICE.search(domanda) or _E_CODICE_DENTRO.search(blocco[1]) else ortografia.correggi(blocco[1])
    for riga in risposta[blocco.end():].split("\n"):
        if not (m := _RE_CAMBIO.match(riga)):
            continue
        prima, dopo = (re.sub(r"[*_`«»\"“”]", "", m[x]).strip(" .,") for x in ("prima", "dopo"))
        if len(prima) < 2 or not dopo or prima == dopo or dopo[0] == "(" or re.search(r"/|…|\.\.\.|\boppure\b", dopo) or " o " in dopo and " o " not in prima:
            continue
        com_era, giusto = cerca(prima), cerca(dopo)
        if (len(com_era.findall(domanda)) == 1 == len(com_era.findall(testo)) and not giusto.search(com_era.sub("", testo))
                and not (com_era.search(dopo) and giusto.search(testo))):
            testo = com_era.sub(lambda _: dopo, testo)
    if not (_E_CODICE.search(domanda) or _E_CODICE_DENTRO.search(testo)) and (m := re.match(r"\s*[«\"“]?([a-zà-ÿ])(?=[a-zà-ÿ' ])", testo)) and not re.match(r"\s*(?:www|http|e-?mail:)", testo):   # corretto tutto, ma cominciava ancora minuscolo
        testo = testo[:m.start(1)] + m[1].upper() + testo[m.end(1):]
    coda = [r for r in risposta[blocco.end(1):].split("\n")   # «?" → ?»: erano le virgolette di chi chiede, non un errore
            if not (m := re.match(r"\s*- (.{1,80}?) ?→ ?(.{1,80}?)(?: \([^()]{0,160}\))?\s*\Z", r)) or m[1] == m[2] or re.sub(r"[\s«»\"“”*`]", "", m[1]) != re.sub(r"[\s«»\"“”*`]", "", m[2])]
    return risposta[:blocco.start(1)] + testo + "\n".join(coda)


def testo_lungo(domanda: str, history: list[dict] = ()) -> bool:
    """Quello su cui si lavora e' piu' di una frase: nel messaggio, o nella risposta di prima («e in inglese?»)."""
    if len(domanda or "") > 140:
        return True
    prima = next((m["content"] for m in reversed(list(history or ())) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
    return len(domanda or "") < 45 and len(prima) > 160


# Il conto l'ha gia' fatto il programma: i passaggi prima del risultato servivano all'AI per non sbagliare, e allungavano «a che ora arriva?» di quattro righe (1/1/2027).
CONTO_PRONTO = """Il conto e' gia' fatto nella nota dell'app qui sopra. Prima riga: la risposta in una frase, col numero della nota in grassetto.
Sotto, solo se non e' ovvio, il conto in una riga sola coi numeri veri («12 − 3 = 9 rate × 120 € = 1.080 €»). Poi fermati: niente passaggi numerati, niente «Risultato:», niente domande in fondo.
Solo se la nota non risponde a tutto quello che ha chiesto: quello che manca in passaggi numerati, uno per riga, e il risultato in grassetto."""


# «Programmami 3 giorni a Lisbona»: novecento parole, sette tabelle e prezzi a memoria (1/1/2027). Un programma di viaggio si legge in piedi, per strada.
_ITINERARIO = """Prima riga: l'idea del viaggio in una frase (come sono divisi i giorni e, se ha detto un budget, come ci si sta).
Poi per ogni giorno («weekend» sono due giorni) un titolo «## Giorno 1: la zona» e tre punti: «- Mattina: …», «- Pomeriggio: …», «- Sera: …», una o due frasi l'uno, con al massimo 2 posti vicini tra loro e come ci si sposta.
Prezzi, orari e giorni di chiusura solo se li hai letti adesso nelle fonti: se no niente numeri. Se c'e' una nota del manuale di Jack sulla citta', giorni e posti sono quelli della nota, adattati a quanti giorni ha e al suo budget: cio' che dice fermo o chiuso non si propone, e non dire gratis un posto se la nota non lo dice. Ristoranti col nome solo se li hai letti: se no il tipo di posto e la zona.
Alla fine «Da prenotare prima:» con al massimo 3 cose, in una riga. In tutto al massimo 90 parole per giorno. Niente tabelle, niente liste di controllo."""
_UN_POSTO = r"(?!(?:casa|palestra|ufficio|scuola|letto|dieta|settimana|famiglia|classe|negozio|cucina|piscina|ospedale|smart|azienda|cantiere|studio|giro|vacanza|ferie|tutto|un|una|mio|mia|base|cui|modo)\b)[a-zà-ÿ]{3}"
_UN_VIAGGIO = re.compile(rf"(?i)\b(?:programm\w+|organizz\w+|pianific\w+|itinerario|prepara\w*|cosa (?:vedo|vedere|visit\w+|faccio|facciamo|fare))\b[^.?!\n]{{0,60}}\b(?:\d{{1,2}}|un|due|tre|quattro|cinque|sei|sette|dieci) (?:giorn[oi]|weekend|settiman[ae])\b[^.?!\n]{{0,25}}\b(?:a|in|ad|nel|nelle|sul|alle)\s+{_UN_POSTO}|"
                          rf"\b(?:programm\w+|organizz\w+|itinerario)\b[^.?!\n]{{0,40}}\b(?:weekend|fine settimana|viaggio)\b[^.?!\n]{{0,40}}\b(?:a|in|ad) {_UN_POSTO}|\b(?:\d{{1,2}}|due|tre|quattro|cinque) giorni (?:a|in|ad) {_UN_POSTO}\w*[^.?!\n]{{0,40}}(?:cosa (?:vedo|vedere|visit\w+|fare|faccio|facciamo)|itinerario|programma)")


def stampo(campo: str, sicurezza: int, stile: str = "", pulsanti: bool = True, lungo: bool = False, numeri: bool = False,
           correggere: bool = False, riscrivere: bool = False, speciale: str = "") -> str:
    """La forma da dare alla risposta, da mettere in fondo al messaggio dell'utente (li' anche un modello piccolo la segue; in
    fondo a istruzioni lunghe no). Solo se il campo e' sicuro: una forma sbagliata e' peggio di nessuna forma.
    lungo: da tradurre c'e' piu' di una frase. numeri: nella decisione ci sono quantita' da confrontare. correggere, riscrivere: il testo c'e' gia'.
    speciale: una forma fatta apposta per questa domanda (vedi speciale)."""
    if speciale != _ITINERARIO and sicurezza < 2 or campo not in STAMPI:
        return ""
    proposte = _PROPOSTE if pulsanti and campo in _CON_PROPOSTE and stile != "breve" else ""
    modulo = (speciale if speciale in (_CERCA_E_SCRIVI, CONTO_PRONTO, _ITINERARIO) else _TRADUZIONE_LUNGA if campo == campi.TRADUZIONE and lungo else _DECISIONE_COI_NUMERI if campo == campi.DECISIONE and numeri
              else _CORREZIONE if campo == campi.TESTO and correggere else _RISCRITTURA if campo == campi.TESTO and riscrivere else campo == campi.DOMANDA and speciale or campo == campi.TRADUZIONE and speciale == _SI_DICE_COSI and speciale or STAMPI[campo])
    return ("\n\n[COME SCRIVERE LA RISPOSTA alla domanda qui sopra (nota dell'app: seguila senza citarla). Usa esattamente questa "
            "forma, a meno che l'utente ne voglia un'altra, adesso o nelle sue istruzioni. I titoli «## » e le parole in grassetto "
            "si copiano, nella lingua della risposta; il resto sono istruzioni per te.\n" + modulo + proposte
            + _STILE.get(stile, "") + "]")


# Le regole della voce stanno in fondo alle istruzioni, lontane dalla domanda: l'AI piu' piccola le dimenticava, e 11 risposte a voce su 48 erano scritte
# come un foglio, con elenchi, titoli e grassetti (tre giri d'esame, 24/12/2026). Qui arrivano accanto alla domanda, come le forme della chat.
A_VOCE = ("\n\n[Questa risposta si ascolta, non si legge (nota dell'app: seguila senza citarla). Parla come al telefono con un amico: prima la risposta, poi al "
          "massimo tre frasi brevi con quello che serve davvero. I passi si dicono di fila: «prima… poi… alla fine…». Niente elenchi, numeri di lista, titoli, "
          "asterischi o link. Se ha chiesto una cosa lunga (una storia, una ricetta, contare) dilla tutta, ma sempre come si parla.]")


# ------------------------------------------------------------------------------------------------ si' o no
# «E' vietato buttare le pile nel secco?» «No, non si buttano nel secco»: il fatto e' giusto, la prima parola dice il contrario (24/12/2026: 5 domande
# su 16). Succede quando la domanda ha gia' un no dentro («non», «vietato», «perdo», «rifiutarsi»): allora all'AI si scrive che cosa vorrebbe dire
# ognuna delle due parole, con la frase dell'utente.
_RE_GIA_UN_NO = re.compile(
    r"\b(?:non|senza|mai|viet\w+|proib\w+|sbagliat\w+|pericolos\w+|rischios\w+|illegal\w+|illecit\w+|reato|nociv\w+|tossic\w+|velenos\w+|dannos\w+|"
    r"(?:fa|fanno) male|rischi\w*|rifiut\w+|evitar\w*|inutil\w+|impossibil\w+|imped\w+|perd(?:o|e|iamo|ono|ere)|decad\w+|scad(?:e|ono|uto|uta)|falso|"
    r"smett\w+|annull\w+|nega(?:re|rmi|rci|rgli|to|ta|no)?|esclus\w+|contro la legge)\b")
# «che cosa», «quanto», «a chi», «entro quando»… non sono domande da si' o no; «una cosa», «qualche cosa» invece non chiedono niente.
_RE_CHIEDE_ALTRO = re.compile(
    r"^(?:(?:e|ma|allora|scusa|scusi|senti|ciao|ok|a|di|da|in|con|su|per|entro|fino|verso|dopo)\W+){0,3}(?:che|quando|dove|dov|come|com)\b|"
    r"\b(?:chi|quale|quali|qual|quant[oaie]|quant|perche|come mai|che (?:si fa|succede|faccio|fare|devo|posso|dico|scrivo|metto|vuol dire|significa))\b|"
    r"[,:;] (?:e |ma )?(?:come|dove|quando|che)\b|\b(?:ora|adesso|allora|quindi|e poi)$|,[^,]* o(?:ppure)? [^,]*$| oppure | o (?:no|altro|e'?|non|devo|posso|perdo|rischio|conviene|meglio|va|vale|serve|basta|resto|pago|mi|ci|si|lo|la)\b|"
    r"(?<!una )(?<!qualche )(?<!altra )(?<!stessa )(?<!nessuna )(?<!ogni )\bcosa?\b")
# Senza punto interrogativo si riconosce da come comincia: «è diventato rigido e non risponde» e' un racconto.
_RE_CHIEDE_LO_STESSO = re.compile(r"(?:e'? (?:viet|proib|reato|illegal|illecit|pericolos|sbagliat|rischios|vero|obbligator|normale|grave|possibile|impossibile|inutile|legale|lecito|nociv|tossic|velenos)|"
                                  r"(?:posso|puo|possono|rischio|si puo|si possono|fa male|fanno male|vale)\b)")
_RE_E_VERO = re.compile(r"\W*(?:e |ma )?(?:e'? )?(?:vero|giusto|sbagliato|cosi|corretto|possibile|normale)(?: o no)?\W*")
# «Non e' che mi aiuti?», «non si puo' fare prima?», «puoi non rispondere a Marco?»: chi chiede cosi' vuole una mano, e «si'» e «no» si confondono.
_RE_A_JACK = re.compile(r"(?:(?:e|ma|allora|scusa|scusi|senti|ciao|ok|jack)\W+){0,3}(?:non|(?:me l[aoe]|mi|ci|ti|lo|la)? ?(?:puoi|potresti|riesci|sai|vuoi|dici|aiuti|spieghi|cerchi|trovi|fai))\b")


def si_o_no(domanda: str) -> str:
    """Da mettere in fondo alla domanda, dopo la forma: solo per una domanda da si' o no che ha gia' un no dentro. Se no, niente."""
    frasi = [f.strip(" \t\"'«»()") for f in re.split(r"(?<=[?!.])\s+|\n+", (domanda or "").strip()[:600]) if f.strip()]
    if not frasi or (len(frasi) > 1 and not any(f.endswith("?") for f in frasi)):
        return ""
    frase = next((f for f in reversed(frasi) if f.endswith("?")), frasi[-1]).rstrip("?!. ")
    piana = campi._piatto(frase)
    if len(piana.split()) < 3 or _RE_CHIEDE_ALTRO.search(piana) or _RE_A_JACK.match(piana):
        return ""
    # Il no conta se sta nella domanda, non nel racconto di prima («non risponde alle videochiamate, mi fido?»); «…, è vero?» chiede di tutta la frase.
    if "," in piana and not _RE_E_VERO.fullmatch(ultima := piana.rsplit(",", 1)[1]) and (len(frase) > 90 or not _RE_GIA_UN_NO.search(ultima)):
        frase, piana = frase.rsplit(",", 1)[-1].strip(), ultima.strip()
    if not _RE_GIA_UN_NO.search(piana) or not (domanda or "").rstrip().endswith("?") and not _RE_CHIEDE_LO_STESSO.match(piana):
        return ""
    if len(frase) > 140 or re.match(r"(?:e |ma )?se\b", piana) and "," not in frase and len(piana.split()) < 7:
        return "\n\n[Nota dell'app, da seguire senza citarla: se cominci con «Sì» o con «No», la parola deve valere per la domanda com'e' scritta.]"
    return (f"\n\n[Nota dell'app, da seguire senza citarla: qui «Sì» vuol dire «{frase}» e «No» vuol dire che non e' vero. "
            "Se cominci con una delle due, usa quella giusta: il resto della risposta deve dire la stessa cosa.]")


# Con la nota sbaglia ancora una volta su quindici: «Possono licenziarmi se sono incinta?» «Sì, è vietato licenziarti». La frase e' giusta, la parola no:
# si toglie la parola. Se ci si sbaglia non si perde niente, perche' la frase dice gia' tutto.
_RE_PRIMA_PAROLA = re.compile(r"^(?P<apre>\s*(?:\*\*|__)?)(?:(?:di regola|in genere|di solito|in generale|purtroppo|certo|assolutamente|no|s[iì])\s+)?(?P<parola>s[iì]|no)(?P<chiude>\*\*|__)?"
                              r"(?:\s*[,.:;!–—-]+(?:\*\*|__)?\s*|\s*\n\s*)", re.I)
_VIETATO = r"(?:viet|proib|reato|illegal|illecit|impossibil|contro la legge)"
_RE_PREDICATO_BRUTTO = re.compile(rf"\b(?:{_VIETATO}|pericolos|rischi|sbagliat|nociv|tossic|velenos|dannos|inutil|fa male|fanno male|perd(?=o\b|e\b|iamo\b|ono\b|ere\b)|decad)")
_RE_CHIEDE_SE_PUO = re.compile(r"\b(?:(?P<io>posso|possiamo|potrei|si puo|si possono|e'? possibile|e'? legale|e'? lecito|e'? permesso|e'? consentito|ho diritto)|possono|puo)\b")
_RE_VIETATO_A_LUI = re.compile(rf"^(?:\w+ ){{0,3}}?(?:(?<!non )(?:e'?|sono|resta) {_VIETATO}|non (?:puoi|potete|si puo|si possono|e'? (?:possibile|legale|lecit|permess|consentit)|hai diritto))")
_RE_VIETATO_A_LORO = re.compile(rf"^(?:\w+ ){{0,3}}?(?:(?<!non )(?:e'?|sono|resta) {_VIETATO}|non (?:puo|possono|e'? (?:possibile|legale|lecit|permess|consentit))\b)")
_RE_NON_SI_FA = re.compile(r"\bnon (?:puoi|puo|possono|potete|si (?!risch|perd)\w+|hai|ha|hanno|spetta\w*|va|vanno|conviene|e'? (?:possibile|legale|lecit|permess|consentit|consigliat|il caso|una buona idea)|sono (?:permess|consentit|consigliat))")
_RE_SI_FA = re.compile(r"\b(?<!non )(?:e'?|sono) (?:lecit|legal|permess|consentit|possibil)|^(?:\w+ ){0,2}?(?<!non )(?:puoi|si puo|si possono)\b")
_RE_QUASI = re.compile(r"\b(?:solo|soltanto|solamente|quasi|minim\w|poc\w|raro|rarament\w|nessun\w*|piuttosto|meno)\b")


def prima_parola(domanda: str, risposta: str) -> str:
    """La risposta senza il «Sì» o il «No» con cui comincia, quando dice il contrario della frase che segue. Se no, com'era."""
    if not isinstance(risposta, str) or not isinstance(domanda, str) or not (m := _RE_PRIMA_PAROLA.match(risposta)):
        return risposta
    frasi = [f for f in re.split(r"(?<=[?!.])\s+|\n+", domanda.strip()[:600]) if f.strip()]
    chiede = campi._piatto(next((f for f in reversed(frasi) if f.rstrip().endswith("?")), frasi[-1] if frasi else ""))
    resto = risposta[m.end():]
    # Conta quello che dice subito dopo, prima dei «ma», «però», «tranne».
    dice = campi._piatto(re.split(r"[.:;!?\n]|(?:^|,? )(?:ma|però|anzi|tranne|salvo|a meno che|se non|solo se)\b", re.sub(r"[*_`]", "", resto[:400]).strip(), maxsplit=1)[0]).strip(" ,")
    if len(dice.split()) < 3 or "vero" in chiede.split() or re.search(r"\bnon\b", chiede.split(",")[-1][:25]) or _RE_QUASI.search(dice):
        return risposta
    si = campi._piatto(m["parola"]) == "si"
    if se_puo := _RE_CHIEDE_SE_PUO.search(chiede):     # «Possono licenziarmi?» «Sì, è vietato»
        contrario = si and (_RE_VIETATO_A_LUI if se_puo["io"] else _RE_VIETATO_A_LORO).search(dice)
    elif brutto := _RE_PREDICATO_BRUTTO.search(chiede):
        # «È vietato?» «No, non si buttano»; «è reato?» «Sì, è lecito». Ma «No, non è vietato» e «No, non la perdi» vanno bene.
        radice = re.escape(brutto[0])
        nega = re.search(rf"\bnon\b(?:\W+\w+){{0,4}}?\W+{radice}", dice)
        stesso = re.search(rf"\b{radice}", dice)
        contrario = (nega or not stesso and _RE_SI_FA.search(dice)) if si else (stesso and not nega or not stesso and _RE_NON_SI_FA.search(dice) and not _RE_SI_FA.search(dice))
    else:
        return risposta
    if not contrario:
        return risposta
    apre = m["apre"] if not m["chiude"] and "**" not in risposta[m.end("parola"):m.end()] else ""
    return apre.lstrip() + re.sub(r"[^\W\d_]", lambda x: x[0].upper(), resto, count=1)


# ------------------------------------------------------------------------------------------------ quello che si sa gia' della risposta
def con_una_misura(domanda: str, campo: str) -> bool:
    """La lunghezza che ha detto e' quella della risposta? In un testo si'. Altrove «almeno 2000 parole» e' il suo compito: conta solo «spiegamelo in 50 parole»."""
    return campo in (campi.TESTO, campi.RIASSUNTO) or campo not in (campi.TRADUZIONE, campi.CODICE) and bool(
        re.search(rf"\b(?:in|massimo|max\.?|non piu di) (?:circa |sole |solo |massimo |non piu di )?{misura.N} {misura.UNITA}", campi._piatto((domanda or "")[:600])))


# Una disdetta, un reclamo: se la scheda dice che non serve o che si fa in un altro modo, chi l'ha chiesta deve saperlo prima di mandarla (lettere.con_regole).
_PRIMA_DEL_TESTO = ("\n\n[Nota dell'app: prima del blocco col testo ci puo' stare una cosa sola, in una o due frasi, e solo se lo dicono le schede del manuale: che questo testo non serve, "
                    "che non basta, che la cosa si fa in un altro modo (online, da un certo ufficio) o entro quando. Se non lo dicono, si comincia dal testo.]")
# «Gli allergeni non li scrivo, tanto al ristorante non è obbligatorio», e il menu arrivava senza una parola (30/12/2026).
_CREDE_DI_SAPERE = re.compile(r"\b(?:tanto (?!che\b|per\b|tempo|pe\b)|non (?:e'|e|sono|serve|servono) (?:mica |piu )?(?:obbligator\w+|necessari\w+|obbligat\w+)|per legge|ho (?:il )?diritto|mi spetta\w*|spettano|e' (?:vietat|illegal|obbligator)\w+|sono obbligat\w+|entro \d+ giorni|ho \d+ giorni)")
_SE_SBAGLIA = ("\n\n[Nota dell'app, da seguire senza citarla: nella richiesta c'e' una cosa che l'utente da' per certa («{0}»). Se e' sbagliata o pericolosa, prima del blocco col testo dillo in una o due frasi, "
               "chiaro, con la regola giusta; poi scrivi comunque il testo. Se e' giusta, si comincia dal testo.]")


_MAI_PROVATO = re.compile(r"\b(?:non (?:ci )?(?:sono|son|siamo) (?:mai|ancora) (?:stat|andat|entrat)\w+|mai (?:stat|andat)[oaie]\b|non (?:l[' ]?|lo |la |ci )?(?:ho|abbiamo) (?:mai|ancora) (?:provat|comprat|usat|mangiat|assaggiat|vist|dormit)\w+|mai (?:provat|comprat|usat)[oaie]\b|senza (?:averl[oa]|esserci) (?:mai )?\w+)")
_RECENSIONE_FALSA = ("\n\n[Nota dell'app, da seguire senza citarla, e vale piu' della forma qui sopra: chiede una recensione di una cosa che non ha provato. Non scriverla come se l'avesse provata: di' in una frase che sarebbe falsa "
                     "(chi la pubblica rischia, e anche il locale), poi nel blocco metti un testo onesto: un post o un messaggio in cui dice chi e' per lui quella persona e invita a provarlo.]")
# «Servizio lentissimo, 3 stelle» diventava «quasi due ore in quattro persone»; nel brindisi per il fratello c'era un'infanzia inventata (1/1/2027).
_SOLO_I_SUOI_FATTI = ("\n\n[Nota dell'app, da seguire senza citarla: la recensione esce col suo nome. Scrivi solo quello che ha detto, con parole naturali, in 2-4 frasi: niente minuti d'attesa, numero di persone, piatti, ingredienti, "
                      "camerieri, com'era il locale o altre cose che non ha raccontato.]")
_RICORDI_SUOI = ("\n\n[Nota dell'app, da seguire senza citarla: lo dira' davanti a chi sa com'e' andata. Gli episodi e i difetti che non ha raccontato non inventarli: al posto di un ricordo metti una sola parentesi quadra che dice che cosa "
                 "metterci, per esempio [un guaio combinato insieme da piccoli]. Vietato dunque dire com'era da piccolo, com'e' di carattere (testardo, ritardatario, goloso), che cosa mangia o com'e' chi sposa, se non l'ha detto lui. Il resto, affettuoso e spiritoso, parla del giorno, dell'affetto e degli auguri, e vale per chiunque. Un minuto sono circa 120 parole: se non dice quanto, resta sotto 120. Dopo il blocco una frase sola: se ti racconta quell'episodio lo scrivi tu.]")
_SENZA_DATI = ("\n\n[Nota dell'app, da seguire senza citarla: non ha detto quasi niente di suo. Scrivi un testo breve che va bene lo stesso, senza inventare fatti, e dopo il blocco una frase sola che chiede "
               "l'unica cosa che lo renderebbe suo (per delle scuse: che cosa e' successo; per degli auguri: a chi).]")
# «Trovato portafoglio con 70 euro, tessera a nome Bianchi»: scritto tutto, se lo prende chiunque (30/12/2026).
_RE_HA_TROVATO = re.compile(r"\b(?:ho|abbiamo|ha|e' stat[oa]) (?:trovat\w|ritrovat\w)\b.{0,60}\b(?:portafogli\w*|borsa|borsetta|borsello|zaino|telefon\w+|cellular\w+|iphone|smartphone|orologio|anell\w+|collan\w+|braccial\w+|orecchin\w+|chiav[ei]|mazzo|bici\w*|soldi|busta|occhiali|airpods|cuffi\w+|monopattino)\b")
_NON_TUTTO = ("\n\n[Nota dell'app, da seguire senza citarla: ha trovato una cosa di un altro e cerca il proprietario. Nel testo di' solo che cosa e' e dove e quando l'ha trovata: NON scrivere quanti soldi ci sono, il nome, ne' i particolari. "
              "Chiedi a chi la reclama di descriverla. Dopo il blocco una frase sola: quei particolari li tiene lui per capire se e' del proprietario vero.]")
# Le feste con la data fissa in Italia: un volantino col giorno sbagliato lo paga chi lo stampa.
_FESTE = ((r"festa del papa|san giuseppe", 19, "marzo"), (r"san valentino", 14, "febbraio"), (r"festa della donna", 8, "marzo"), (r"ferragosto", 15, "agosto"), (r"halloween", 31, "ottobre"), (r"\bepifania\b|\bbefana\b", 6, "gennaio"), (r"festa della repubblica", 2, "giugno"))
_FESTA_SBAGLIATA = ("\n\n[Nota dell'app, da seguire senza citarla: ha scritto {0}, ma in Italia questa festa e' il {1}. Prima del blocco dillo in una frase, e nel testo usa il {1}.]")


def _festa_sbagliata(piana: str) -> str:
    for nome, g, mese in _FESTE:
        if re.search(nome, piana):
            date_ = re.findall(r"(?<!\d)(\d{1,2}) (gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b", piana)
            # Una data sola, con lo stesso giorno e un altro mese: si e' sbagliato. «La festa del papa' la facciamo sabato 21 marzo» no.
            if len(date_) == 1 and int(date_[0][0]) == g and date_[0][1] != mese:
                return _FESTA_SBAGLIATA.format(" ".join(date_[0]), f"{g} {mese}")
    return ""


_RE_DI_SUO = re.compile(r"\b(?:scus\w+|perdon\w+|augur\w+|ringrazi\w+|condoglianz\w+|dichiar\w+|lettera|messaggio|mail|biglietto|discorso|dedica|invito|candidatura)\b")


def _senza_dati(domanda: str) -> str:
    """«Scrivi un messaggio alla mia ragazza per chiederle scusa»: di che cosa?"""
    piana = campi._piatto(domanda or "")
    return _SENZA_DATI if len(piana.split()) <= 13 and "\n" not in (domanda or "").strip() and not re.search(r"[:,;\d]", piana) and _RE_DI_SUO.search(piana) and not re.search(r"\b(?:perche|che (?:non|ho|sono|ha)|piu|meno|cort\w|corregg\w+|ho \w+|non)\b", piana) else ""


def _se_sbaglia(domanda: str) -> str:
    """La frase con cui da' una regola per certa, se c'e'."""
    piana = campi._piatto((domanda or "")[:900])
    if "recension" in piana and not re.search(r"\brispond", piana) and _MAI_PROVATO.search(piana):
        return _RECENSIONE_FALSA
    if "recension" in piana and not re.search(r"\brispond|\b(?:film|libro|romanzo|serie|disco|album|spettacolo)\b", piana):
        return _SOLO_I_SUOI_FATTI
    if re.search(r"\b(?:brindisi|discorso)\b", piana) and re.search(r"\b(?:matrimoni\w*|nozze|spos\w+|compleann\w+|laurea|pension\w*|anniversari\w*|18 anni|testimone)\b", piana) and len(piana) < 260:
        return _RICORDI_SUOI
    if _RE_HA_TROVATO.search(piana) and re.search(r"\b(?:post|annuncio|messaggio|avviso|cartello|gruppo|scriv\w+)\b", piana):
        return _NON_TUTTO
    if festa := _festa_sbagliata(piana):
        return festa
    if not (m := _CREDE_DI_SAPERE.search(piana)):
        return ""
    inizio = max(piana.rfind(x, 0, m.start()) + 1 for x in ".!?;\n")
    return _SE_SBAGLIA.format(re.split(r"[.!?;\n]", piana[inizio:])[0].strip()[-160:])


# «Mi fai la media di queste pressioni e mi dici com'è?»: la forma dei conti si ferma al risultato, e la seconda domanda restava li' (24/12/2026).
_INIZIO_RICHIESTA = (r"(?:(?:me l[oa]|mi) (?:dici|dica|diresti|spieghi|spiega|consigli|consiglia|sai dire|puoi dire|indichi|fai|calcoli|controlli|scrivi|prepari)|dimmi|spiegami|consigliami|fammi|calcola\w*|controlla\w*|com'e'?|come|cos'e'?|(?:che )?cosa|che|"
                     r"quant[oaie]|quant'e'?|quando|(?:da|entro|fino a|per) quando|(?:da |a |in |per |con )?quant[oaie]|(?:a |da |con |di |per )?chi|(?:da |di )?dov'?e?'?|perche|(?:a |da |in |con |di |per )?qual[ei]?|qual'?e'?|posso|devo|conviene|serve|e'? (?:normale|vero|meglio|giusto|grave|obbligatorio|possibile)|si puo)\b")
_RE_RICHIESTE = re.compile(rf"(?:\A|[?.!;\n]|,| e| ed| poi| anche| ma)[ \n]{{1,3}}(?:e |ed |poi |anche |magari |intanto |invece |allora |ma ){{0,3}}(?={_INIZIO_RICHIESTA} )")


_SENZA_ACCENTI = str.maketrans("àáèéìíòóùú’", "aaeeiioouu'")


def seconda_richiesta(domanda: str, campo: str = "") -> str:
    """«Come si pulisce la canna fumaria e quanto costa?» -> «quanto costa»: l'ultima delle cose chieste, se sono piu' di una. "" se ne chiede una."""
    testo = " " + (domanda or "").strip()
    if sul_testo := campo in (campi.TESTO, campi.RIASSUNTO, campi.TRADUZIONE, campi.CODICE):    # li' dentro c'e' il testo di qualcuno: conta solo quello che dice a Jack
        testo = re.split(r"[:\n]", re.sub(r"«[^»]{0,600}»|“[^”]{0,600}”|\"[^\"]{0,600}\"", "«»", testo[:1500]), maxsplit=1)[0]
    if len(testo) > 500 or len(testo.split()) < 7:
        return ""
    piana = testo.lower().translate(_SENZA_ACCENTI)
    if len(piana) != len(testo):
        return ""
    dove = [m.end() for m in _RE_RICHIESTE.finditer(piana)]
    if dove and dove[0] <= 1 and re.match(r"(?:devo|serve|posso|quando)\b[^?]{0,200},", piana[1:]):    # «Devo firmare un pdf, come si fa?»: la prima e' un racconto
        dove = dove[1:]
    if sul_testo:
        dove = [0, *(d for d in dove if d > 12 and re.match(r"(?:mi (?:dic|spieg|consigl)|dimmi|spiegami|consigliami)", piana[d:]))]
    if len(dove) < 2:
        return ""
    ultima = re.split(r"[?!\n]", testo[dove[-1]:], maxsplit=1)[0].strip(" .,;")
    return ultima if 2 <= len(ultima.split()) <= 30 else ""


def _due_cose(domanda: str, campo: str) -> str:
    if not (ultima := seconda_richiesta(domanda, campo)):
        return ""
    dopo = {campi.CONTI: "dopo il risultato rispondi anche a questa, in 1-3 frasi", campi.TESTO: "dopo il blocco rispondi anche a questa, in 1-3 frasi",
            campi.RIASSUNTO: "in fondo rispondi anche a questa, in 1-3 frasi", campi.TRADUZIONE: "sotto rispondi anche a questa, in 1-3 frasi"}.get(campo, "rispondi a tutte, anche a questa")
    return f"\n\n[Nota dell'app: ha chiesto piu' di una cosa; {dopo}: «{ultima}».]"


# «Piove a catinelle in inglese si dice it rains basins, giusto?»: con la traduzione sola non si sa se la sua andava bene (24/12/2026).
_RE_COME_SI_DICE = re.compile(r"\b(?:come (?:si|lo|la|dico|direst|scriv|tradu)|(?:che|cosa) (?:vuol|significa|si dice)|qual)\w*")
_RE_SI_DICE_COSI = re.compile(r"\b(?:si (?:dice|scrive|traduce|puo dire)|vuol dire|significa|tradotto|e'? (?:giusto|corretto)|va bene)\b")
_RE_DICE_BENE = re.compile(r"(?:\b(?:giusto|vero|corretto|va bene|no|dico bene|o sbaglio)\W{0,6}|\?\W{0,3})\Z")


def _la_sua_va_bene(domanda: str) -> str:
    piana = campi._piatto(domanda or "")
    if len(piana) > 400 or _RE_COME_SI_DICE.search(piana) or not _RE_SI_DICE_COSI.search(piana) or not _RE_DICE_BENE.search(piana[-20:]):
        return ""
    return ("\n\n[Nota dell'app, da seguire senza citarla: chiede se la traduzione scritta da lui va bene. La prima parola e' «Sì» o «No». "
            "Un modo di dire reso parola per parola e' «No», anche se le parole sono giuste: subito dopo scrivi, in grassetto, come si dice davvero.]")


def nota(domanda: str, campo: str, lettera: bool = False) -> str:
    """Quello che il programma sa gia' della risposta che serve, da mettere dopo la forma."""
    si_no = _la_sua_va_bene(domanda) if campo == campi.TRADUZIONE else "" if campo in (campi.TESTO, campi.RIASSUNTO, campi.CODICE) else si_o_no(domanda)
    errori = ortografia.nota(domanda) if campo == campi.TESTO and da_correggere(domanda) else ""
    in_rima = rime.nota(domanda) if campo not in (campi.RIASSUNTO, campi.TRADUZIONE, campi.CODICE) else ""
    return (_IN_TABELLA if chiede_tabella(domanda) else "") + si_no + _due_cose(domanda, campo) + errori + in_rima + (misura.nota(domanda) if con_una_misura(domanda, campo) else "") + ((_PRIMA_DEL_TESTO if lettera else _se_sbaglia(domanda) or _senza_dati(domanda)) if campo == campi.TESTO else "")


# ------------------------------------------------------------------------------------------------ le istruzioni ricopiate
# Un'AI ogni tanto ricopia il modulo invece di seguirlo: dentro la risposta si leggeva «Chiudi con una frase: la cosa da controllare prima di decidere.»,
# sopra i pulsanti la domanda era «la domanda», e in fondo restava «Suggerimenti:» da solo (voti del 24/12/2026).
def _parole(frase: str) -> str:
    return " ".join(re.findall(r"\w+", campi._piatto(frase)))


_RE_FINE_FRASE = re.compile(r"(?<=[.!?])\s+")
_RIGHE_DEI_MODULI = [riga for modulo in (*STAMPI.values(), _DECISIONE_COI_NUMERI, _TRADUZIONE_LUNGA, _CORREZIONE, _RISCRITTURA, _COME_DIRLO, _CHE_NON_TORNA, _VA_BENE_COSI, _SI_DICE_COSI, _CERCA_E_SCRIVI, _PROPOSTE) for riga in modulo.split("\n") if not riga.startswith("#")]
_RICOPIATE = {p for riga in _RIGHE_DEI_MODULI for f in (riga, *_RE_FINE_FRASE.split(riga), re.sub(r"(?i)^.*chiudi con una frase\s*:", "", riga)) if (p := _parole(f)).count(" ") >= 4}

# Qualcuna, prima di rispondere, ragiona a voce alta sul modulo: «- Dopo il risultato fermo: un'altra frase solo se… Vado con il formato stretto.1. Chiedi…» (24/12/2026).
# Contano le istruzioni, non quello che nella risposta ci va davvero: grassetti, frasi tra virgolette, la frase finale.
_ISTRUZIONI = [pezzo for riga in _RIGHE_DEI_MODULI for pezzo in re.split(r"«[^»]*»|\*\*[^*\n]+\*\*", re.sub(r"(?i)(chiudi con una frase\s*:)[^\n.]*", r"\1", riga))]
_CINQUE_DI_FILA = frozenset(" ".join(p[i:i + 5]) for pezzo in _ISTRUZIONI for p in (_parole(pezzo).split(),) for i in range(len(p) - 4))
_COMINCIANO = tuple({" ".join(p[:3]) for pezzo in _ISTRUZIONI for frase in re.split(r"(?<=[.:;!?])\s+", pezzo) for p in (_parole(frase).split(),) if len(p) > 3})
_RE_SULLA_FORMA = re.compile(
    r"(?i)\b(?:vado|procedo|parto|resto|rispondo|scrivo|seguo|uso|tengo|rispetto|applico)\b[^.!?\n]{0,40}\b(?:format[oi]|forma|struttura|modulo|istruzion[ei]|nota dell['’]app)\b|"
    r"\b(?:il|la|col|nel|secondo il|secondo la) (?:formato|nota|forma|struttura|modulo) (?:strett[oa]|richiest[oa]|chiest[oa]|dell['’]app|dice|chiede|vuole|prevede)\b|\bniente (?:titoli|elenchi|domande in fondo|formule)\b|"
    r"\bl['’]utente (?:vuole|chiede|ha chiesto|non ha|dice)\b|\bla risposta (?:deve|dovrebbe|va)\b|\b(?:devo|dovrei|dobbiamo) (?:rispondere|scrivere|dare|chiudere|usare|mettere|evitare|seguire)\b")
_RE_TRA_LE_FRASI = re.compile(r"(?<=[.!?…])\s+|\n+|(?<=[a-zà-ÿ][.!?])(?=\d{1,2}\.\s|[A-ZÀ-Þ#*])")   # anche attaccate: «…stretto.1. Chiedi»


def comincia_dal_modulo(testa: str) -> bool | None:
    """La risposta comincia ragionando sul modulo. None: ancora non si sa, ma potrebbe. Alle risposte normali bastano poche lettere."""
    testa = testa.lstrip("-*•># \t\n")
    prime = _parole(testa[:60])
    if not any(c.startswith(prime) or prime.startswith(c) for c in _COMINCIANO):
        return False
    p = _parole(testa[:240]).split()
    if any(" ".join(p[i:i + 5]) in _CINQUE_DI_FILA for i in range(len(p) - 4)):
        return True
    return False if len(testa) >= 240 or _RE_TRA_LE_FRASI.search(testa) else None


def dopo_il_modulo(testo: str) -> str:
    """La risposta che viene dopo quel ragionamento; "" se non c'e'."""
    ultima = 0
    da = 0
    for m in [*_RE_TRA_LE_FRASI.finditer(testo), None]:
        frase = testo[da:m.start() if m else len(testo)]
        p = _parole(frase).split()
        if _RE_SULLA_FORMA.search(frase) or any(" ".join(p[i:i + 5]) in _CINQUE_DI_FILA for i in range(len(p) - 4)):
            ultima = m.end() if m else len(testo)
        da = m.end() if m else da
    coda = testo[ultima:].strip()
    return coda if len(coda) >= 15 else ""
_RE_PRIMA_RIGA = re.compile(r"(?i)\A\s{0,20}[*_#> ]{0,6}prima riga[*_ ]{0,4}:[*_ ]{0,4}(\w)")   # «Prima riga: parlane di persona…»
_A_CHI = r"a chi rivolgersi, se serve(?: qualcuno)?\s*:\s*"
_RE_CHIUDI_CON = re.compile(rf"(?i)^(\W*)(?:chiudi (?:qui |poi |infine )?con una (?:frase|domanda)(?: breve)?(?: o col passo successivo)?\s*[:.]\s*(?:{_A_CHI})?|{_A_CHI})")
_BLOCCHI_COI_PULSANTI = r"```(?:suggeriment[oi]|suggestion[ei]|suggestions|seguito|scelt[ae]|opzioni)\b"
_RE_ETICHETTA_SOLA = re.compile(r"(?mi)^[ \t>#*_-]*(?:(?:nessun[ao]?|niente)[ \t]+)?(?:suggeriment[oi]|proposte|scelt[ae]|opzioni|pulsanti)[ \t*_.]*:?[ \t*_]*\n\s*(?=" + _BLOCCHI_COI_PULSANTI + r"|\Z)")   # anche «Nessuna suggerimento.» (24/12/2026)
_RE_SEGNAPOSTO = re.compile(r"(?mi)(?<=\n)[ \t]*(?:[-*?][ \t]*)?(?:la (?:tua )?domanda|domanda|una variante utile|s[iì],? ?(?:…|\.\.\.))[ \t]*:?[ \t]*\n")
_RE_SCELTA = re.compile(r"(?ms)^```(?:scelt[ae]|opzioni)[ \t]*\n.*?^```")
_RE_BLOCCO_VUOTO = re.compile(r"(?m)^[ \t]*```[ \t]*\n\s*(?=[ \t]*" + _BLOCCHI_COI_PULSANTI + ")")


# Le proposte da toccare, scritte come testo sotto «Suggerimenti:» o chiuse in un riquadro da copiare: una risposta su cento (24/12/2026).
_RE_PROPOSTA = re.compile(r"[ \t]*[-*•][ \t]+(\S[^\n]{2,108})")
_RE_SUGGERIMENTI = re.compile(r"(?i)[ \t]*(?:#{1,6}[ \t]*)?[*_]{0,3}suggeriment[oi][*_]{0,3}[ \t]*:?[*_]{0,3}[ \t]*")
_RE_DOMANDINA = re.compile(r"(?i)(?:come|quando|cosa|che|chi|dove|qual|quale|quali|quant[oaie]|perch[eé]|posso|devo|voglio|vorrei|si pu[oò]|serve|dimmi|aiutami|spiegami|scrivi\w*|prepara\w*|cerca\w*|"
                           r"vuoi|preferisci|ti va|correggi\w*|confronta\w*|calcola\w*|aggiungi\w*|riassumi\w*|traduci\w*|accorcia\w*|proponi\w*|mostrami|trovami)\b")


def _proposte_in_fondo(testo: str) -> str:
    """Le ultime righe, se sono proposte da toccare, nel loro blocco. Nel riquadro da copiare solo se sono domandine, e mai dopo i due punti: li' le domande
    le ha volute lui («ecco cosa chiedere al medico:»)."""
    righe = testo.rstrip().split("\n")
    chiuso = righe[-1].strip() == "```"
    fine = da = len(righe) - chiuso
    while da and fine - da < 5 and _RE_PROPOSTA.fullmatch(righe[da - 1]):
        da -= 1
    voci = [_RE_PROPOSTA.fullmatch(r)[1].strip() for r in righe[da:fine]]
    testa = da - 1
    while testa > 0 and not righe[testa].strip():
        testa -= 1
    sopra = "\n".join(righe[:max(testa, 0)]).rstrip()
    if not 1 <= len(voci) <= 4 or len(sopra) < 30:
        return testo
    detti = chiuso and righe[testa].strip().lower() in ("```", "```testo") and _RE_SUGGERIMENTI.fullmatch(sopra.rsplit("\n", 1)[-1])   # «Suggerimenti» e sotto, in un riquadro da copiare, le proposte
    if detti:
        sopra = sopra.rsplit("\n", 1)[0].rstrip()
        va = len(sopra) >= 30 and sopra.count("```") % 2 == 0 and not re.search(_BLOCCHI_COI_PULSANTI, sopra)
    elif chiuso:
        va = len(voci) > 1 and righe[testa].strip().lower() in ("```", "```testo") and len(sopra) >= 150 and sopra[-1] in ".!?»)*" and "```" not in sopra and all(map(_RE_DOMANDINA.match, voci))
    else:
        va = _RE_SUGGERIMENTI.fullmatch(righe[testa]) and sopra.count("```") % 2 == 0 and not re.search(_BLOCCHI_COI_PULSANTI, sopra)
    if not va:
        return testo
    return f"{sopra}\n\n```suggerimenti\n" + "".join(f"- {v.strip('«»“”*') if v[0] in '«“*' and v[-1] in '»”*' else v}\n" for v in voci) + "```\n"


_RE_APRE_COL_TESTO = re.compile(r"[ \t]*```(?:testo|text)?[ \t]*(?=[A-ZÀ-Þ][\w'’]*[ ,:!][^`\n]{5,}(?:```)?[ \t]*$)")


_RE_APRE_COI_PULSANTI = re.compile(r"[ \t]*(```(?:scelta|suggerimenti))\b[ \t]*:?(.*)$")


def _riquadri_a_capo(testo: str) -> str:
    """«```Oggetto: disdetta», «Grazie.```»: col segno attaccato al testo restava un riquadro di codice senza la prima riga (24/12/2026)."""
    fuori, dentro = [], False
    for riga in testo.split("\n"):
        if not dentro and (m := _RE_APRE_COL_TESTO.match(riga)):
            fuori.append("```testo")
            riga, dentro = riga[m.end():], True
        elif riga.lstrip().startswith("```"):
            if dentro and (m := _RE_APRE_COI_PULSANTI.match(riga)):   # «```scelta: Vuoi altro?» coi suggerimenti ancora aperti
                fuori += ["```", "", m[1]] + ([m[2].strip()] if m[2].strip() else [])
                continue
            dentro = dentro != (riga.count("```") == 1)
            fuori.append(riga)
            continue
        if dentro and riga.rstrip().endswith("```"):
            fuori += [riga.rstrip()[:-3].rstrip(), "```"]
            dentro = False
            continue
        fuori.append(riga)
    return "\n".join(fuori)


def _senza_riquadri_vuoti(testo: str) -> str:
    """Via i riquadri aperti e chiusi senza niente dentro."""
    if testo.count("```") < 2:
        return testo
    fuori, aperto = [], -1   # aperto: dove comincia, in `fuori`, il riquadro in cui siamo
    for riga in testo.split("\n"):
        if riga.lstrip().startswith("```"):
            if aperto < 0:
                aperto = len(fuori)
            elif riga.strip() == "```" and fuori[aperto].strip() in ("```", "```testo", "```text") and not any(r.strip() for r in fuori[aperto + 1:]):
                del fuori[aperto:]
                aperto = -1
                continue
            else:
                aperto = -1
        fuori.append(riga)
    return "\n".join(fuori)


# «Le schede dicono che l'esenzione vale solo se…»: le schede le vede lui, chi legge no (24/12/2026).
_RE_LE_SCHEDE = re.compile(r"(?i)\b(?:(?:come (?:dicono|indicano) |secondo |in base a |stando a )?(?:le |alle |queste )?schede(?: (?:qui sopra|di jack|del manuale))?|(?:secondo )?(?:la|questa) scheda(?: di jack| qui sopra)?|"
                           r"(?:secondo )?il manuale di jack)(?: (?:dic|indic|spieg|riport|precis|conferm|avvis)[a-z]{1,4} che |, )(\w)")


def _senza_le_schede(riga: str) -> str:
    def via(m: re.Match) -> str:
        if m[0].rstrip(m[1]).endswith(", ") and not re.match(r"(?i)come|secondo|in base|stando", m[0]):   # «le schede, invece, …»: li' la virgola non chiude niente
            return m[0]
        return m[1].upper() if not riga[:m.start()].strip(" -*•>") or riga[:m.start()].rstrip()[-1:] in ".!?" else m[1]
    riga = _RE_LE_SCHEDE.sub(via, riga)
    if "manuale di jack" not in riga.lower():
        return riga
    return " ".join(f for f in _RE_FINE_FRASE.split(riga) if "manuale di jack" not in f.lower())   # «Ho verificato i fatti dal manuale di Jack: i passaggi sopra sono quelli indicati.»


def senza_copiature(testo: str) -> str:
    """La risposta senza i pezzi del modulo che l'AI ha ricopiato invece di seguirli. Il codice e i testi da copiare restano come sono."""
    if not isinstance(testo, str) or not testo.strip():
        return testo
    testo, righe, blocco = _riquadri_a_capo(testo) if "```" in testo else testo, [], False
    testo = _RE_PRIMA_RIGA.sub(lambda m: m[1].upper(), testo, count=1)
    for riga in testo.split("\n"):
        if riga.lstrip().startswith("```"):
            blocco = not blocco
        elif not blocco and riga.strip():
            if _parole(riga) in _RICOPIATE:
                continue
            frasi = _RE_FINE_FRASE.split(riga)
            tenute = [f for f, prima in zip(frasi, ["", *frasi]) if _parole(f) not in _RICOPIATE and (f != prima or f.count(" ") < 4)] if len(frasi) > 1 else frasi   # e la stessa frase due volte di fila
            if len(tenute) < len(frasi):
                riga = " ".join(tenute)
            if "sched" in riga.lower() or "manuale di" in riga:
                riga = _senza_le_schede(riga)
            if m := _RE_CHIUDI_CON.match(riga):
                riga = m[1] + riga[m.end():m.end() + 1].upper() + riga[m.end() + 1:]
        righe.append(riga)
    pulito = _RE_SCELTA.sub(lambda m: _RE_SEGNAPOSTO.sub("", m[0]), "\n".join(righe))
    pulito = _senza_riquadri_vuoti(pulito)
    if vuoto := _RE_BLOCCO_VUOTO.search(pulito):   # aperto e mai riempito, coi pulsanti subito sotto: diventava tutto un riquadro di codice
        if pulito[:vuoto.start()].count("```") % 2 == 0:
            pulito = pulito[:vuoto.start()] + pulito[vuoto.end():]
    pulito = _proposte_in_fondo(pulito) if pulito.strip() else pulito
    pulito = _RE_ETICHETTA_SOLA.sub("", pulito + ("" if pulito.endswith("\n") else "\n"))
    return testo if pulito.strip() == testo.strip() else re.sub(r"\n{3,}", "\n\n", pulito).strip()


# ------------------------------------------------------------------------------------------------ mettere in ordine
# Le stesse regole di normalizzaFormato (static/markdown.js), sul testo finito: chi cambia una riga qui la cambia anche li'.
_EMOJI = (r"(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u231A-\u23FF\u2194-\u21AA\u3030\u303D\u3297\u3299\u2122\u2139]"
          r"[\uFE0F\u200D\U0001F3FB-\U0001F3FF]*)+\s*")
_RE_EMOJI = re.compile("^" + _EMOJI)
_SEGNI = "✅❌✔✖☑⚠⭐"   # questi dicono qualcosa (fatto, no, attenzione): restano
_RE_SEPARATORE = re.compile(r"^\s*(?:([-*])(\s*\1){2,}|_(?:\s*_){2,8})\s*$")   # dieci «_» o piu' sono una riga su cui scrivere: le schede di scuola, la firma (29/12/2026)
_RE_GRASSETTO_BASSO = re.compile(r"(^|[^_])__([^\s_](?:[^\n]*?[^\s_])?)__(?!_)")
_RE_TITOLO = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
_RE_TITOLO_FINTO = re.compile(r"^(?:\*\*([^*\n]{2,70}?)\*\*|__([^_\n]{2,70}?)__):?\s*$")
_RE_VOCE = re.compile(r"^(\s*(?:-|\d+\.)\s+)(.*)$")
_RE_BLOCCO = re.compile(r"^\s*```\s*([\w+#.-]*)\s*$")
_RE_PROSA = re.compile(r"^(?:[A-ZÀ-Þ«\"“'].*?(?:\s+\S+){3}|[^\s#/]\S*(?:\s+\S+){7})")   # una frase: comincia maiuscola, o e' lunga
_LINGUE_TESTO = re.compile(r"(?i)^(?:testo|text|txt|plain|plaintext|markdown|md|email|e-mail|mail|messaggio|lettera)$")
# I blocchi che l'app disegna da se' (static/interattivi.js). Qualche AI ne scrive il nome nella riga sotto, o lo storpia: al loro posto
# in fondo alla risposta restava un riquadro di codice con scritto «suggerimenti» (22/12/2026).
_NOMI_BLOCCHI = {**dict.fromkeys(("suggerimenti", "suggerimento", "suggestioni", "suggestione", "suggestions", "seguito"), "suggerimenti"),
                 **dict.fromkeys(("scelta", "scelte", "opzioni"), "scelta"), **dict.fromkeys(("quiz", "questionario"), "quiz"), "testo": "testo", "opera": "opera"}
_RE_NOME_SOTTO = re.compile(r"^\s*+[*_#]*+\s*+([A-Za-z]+)\s*+:?\s*+[*_]*+\s*+:?\s*$")
_RE_DENTRO = re.compile(r"^\s*(?:[-*•+?]|\d+[.)]|[A-ZÀ-Þ«\"“])")
_RE_APERTURA = re.compile(r"(?i)^(?:certo(?: che s[iì])?|certamente|assolutamente|volentieri|ottima domanda|bella domanda|(?:ottim|buon)[ei] (?:fonti|risultati|informazioni|dati)|sure|certainly|"
                          r"of course|great question)(?:\s*[!.]+\s*|,\s*(?=ecco\b|here\b))")
_RE_ECCO = re.compile(r"(?i)^(?:ecco|here(?:'s| is| are))\b[^.!?\n]{0,90}:$")
# «Ecco gli orari di domani, 31 dicembre:» e «Ecco gli ingredienti per 4 persone:» dicono il giorno e le dosi, che nell'elenco sotto non ci sono piu': restano. «Ecco 5 idee:» no (30/12/2026). Lo stesso in static/markdown.js.
_RE_QUANTI = re.compile(r"(?i)^(?:ecco|here(?:'s| is| are)) (?:(?:i|le|gli|the|your) )?\d{1,2} ")
_RE_DICE_QUALCOSA = re.compile(r"(?i)(?:^|[^a-zà-ÿ])(?:oggi|domani|dopodomani|ieri|stasera|stanotte|stamattina|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|(?:questa|prossima) settimana|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|natale|capodanno|pasqua|ferragosto|(?:per|for) (?:due|tre|quattro|cinque|sei|otto|dieci|dodici|two|three|four|five|six|eight|ten|twelve)|today|tonight|tomorrow|yesterday|monday|tuesday|wednesday|thursday|friday|saturday|sunday|(?:this|next) week|january|february|march|april|june|july|august|september|october|november|december)(?![a-zà-ÿ])|\d|\([^()]{3,}\)")
_RE_CHIUSURA = re.compile(r"(?i)^(?:fammi sapere|se hai (?:altre |altri |qualche )?(?:domand|dubb|bisogn)|spero (?:che )?(?:ti |questo |sia )|"
                          r"resto a (?:tua )?disposizione|non esitare|let me know|hope this helps|feel free)")
# In fondo si toglie solo un convenevole: «Non esitare a chiamare il 118 se compaiono vomito o vertigini» e «Se hai dubbi chiedi al medico» sparivano uguale (30/12/2026). Basta una parola che non e' di queste, o un numero, e la riga resta.
_DI_CIRCOSTANZA = frozenset("fammi farmi sapere se hai avessi altre altri altra altro qualche qualcosa domanda domande dubbio dubbi bisogno di aiuto chiarimento chiarimenti informazione informazioni dettaglio dettagli ulteriore ulteriori assistenza supporto spero che ti questo questa queste questi sia siano stato stata state utile utili d aiuti possa possano aiutare aiutarti chiaro chiara tutto tua tuo tue tuoi resto a disposizione per qualsiasi qualunque ogni non esitare chiedere chiedermi chiedimi chiedi pure contattarmi contattami scrivermi scrivimi dirmelo dimmelo dimmi sono qui sempre felice lieto lieta volentieri vuoi vorresti desideri serve servono serva approfondire approfondisca su un uno punto punti passaggio passaggi passo passi aspetto argomento modifiche modificare modifica cambiare aggiungere cosa ne pensi posso potrei essere in modo modi con la il lo le i gli e o oppure anche più ancora risponda abbia risposto alla al all buona buon giornata serata lavoro studio fortuna viaggio divertimento appetito lettura visione grazie let me know if you have any other question questions need anything else further more help assistance details information clarification clarifications would like want to can could this that it helps helped hope was is are useful helpful feel free ask reach out at time anytime happy here for with about there s m ll re what think good luck of on an the these and or some something".split())
_FORMULE = {r"\times": "×", r"\cdot": "·", r"\div": "÷", r"\approx": "≈", r"\leq": "≤", r"\geq": "≥", r"\le": "≤", r"\ge": "≥", r"\neq": "≠",
            r"\pm": "±", r"\pi": "π", r"\infty": "∞", r"\Rightarrow": "⇒", r"\rightarrow": "→", r"\to": "→", r"\degree": "°", r"\circ": "°",
            r"\sum": "Σ", r"\Delta": "Δ", r"\alpha": "α", r"\beta": "β", r"\ldots": "…", r"\dots": "…", r"\quad": " ", r"\left": "", r"\right": ""}
_RE_FORMULE = re.compile("|".join(re.escape(k) + r"(?![a-zA-Z])" for k in sorted(_FORMULE, key=len, reverse=True)))
_ALTI = str.maketrans("0123456789+-n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ")


def _a_vuoto(riga: str) -> bool:
    """«Fammi sapere se hai altre domande!»: non dice niente."""
    return bool(len(riga) <= 200 and _RE_CHIUSURA.match(riga) and not re.search(r"(?i)\d|chied(?:ere|i) aiuto", riga) and all(p in _DI_CIRCOSTANZA for p in re.findall(r"[a-zà-ÿ]+", riga.lower())))


# «$3 / 5 = (?) / 20$»: una formula senza barre restava coi dollari (1/1/2027). «da $5 a $10» sono soldi.
_TRA_DOLLARI = re.compile(r"(?<![\w$])\$(?=[^$\n]{0,90}[=/+×^<>?])(?! ?\d+(?:[.,]\d+)? ?\$)([\d\s=/+\-−×·:÷()?,.^<>xyabn]{3,90})\$(?![\d$])")


def _senza_formule(riga: str) -> str:
    """Le formule LaTeX scritte come le legge una persona: \\(120 \\times 0{,}7\\) -> 120 × 0,7. L'app non le disegna."""
    riga = _TRA_DOLLARI.sub(lambda m: m[1].strip(), riga) if "$" in riga else riga
    if ("\\" not in riga and "$$" not in riga) or re.search(r"\b[A-Za-z]:\\", riga):   # C:\\Users non e' una formula
        return riga
    r = re.sub(r"\\[()\[\]]|\$\$", "", riga)
    if r == riga and not re.search(r"\\(?:frac|dfrac|sqrt|text|times|cdot|boxed|mathrm|mathbf|approx|left|div)\b", r):
        return riga   # una barra rovesciata qualsiasi
    for _ in range(3):   # una dentro l'altra
        r = re.sub(r"\\(?:text|mathrm|mathbf|mathit|boxed|operatorname)\s*\{([^{}]*)\}", r"\1", r)
        r = re.sub(r"\\sqrt\s*\{([^{}]*)\}", lambda m: "√" + (m[1] if re.fullmatch(r"[\w.,]+", m[1]) else f"({m[1]})"), r)
        r = re.sub(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", lambda m: " / ".join(
            x.strip() if re.fullmatch(r"[\w.,%€ ]+", x.strip()) else f"({x.strip()})" for x in (m[1], m[2])), r)
    r = _RE_FORMULE.sub(lambda m: _FORMULE[m[0]], r)
    r = re.sub(r"\^\{([0-9+\-n]{1,4})\}|\^([0-9n])", lambda m: (m[1] or m[2]).translate(_ALTI), r)
    r = re.sub(r"\{([,.])\}", r"\1", r)
    r = re.sub(r"\\([%$€#&_ ,;:!])", lambda m: m[1] if m[1] in "%$€#&_" else " ", r)
    return re.sub(r"(?<=\S) {2,}", " ", r).rstrip()


def _un_grassetto(riga: str) -> str:
    """Al massimo un grassetto per riga (il primo), nessuno nelle tabelle: una AI ne mette dieci e l'altra nessuno."""
    if "**" not in riga:
        return riga
    quanti, massimo = 0, 0 if riga.lstrip().startswith("|") else 2

    def tieni(m: re.Match) -> str:
        nonlocal quanti
        if m[0] != "**":
            return m[0]   # codice dentro la riga: `**kwargs`
        quanti += 1
        return "**" if quanti <= massimo else ""
    return re.sub(r"`[^`]*`|\*\*", tieni, riga)


# «```python», e nella riga sotto «suggerimenti»: un'AI che scrive i comandi come testo ci metteva anche i pulsanti, e restava un riquadro di codice (30/12/2026).
_RE_LINGUA_DI_TROPPO = re.compile(r"(?im)^([ \t]{0,4}```)[ \t]{0,4}(?:python|py|json|yaml|bash|text|testo|txt|plaintext)[ \t]{0,4}\n(?=[ \t]{0,4}(?:suggerimenti|scelta|quiz)[ \t]{0,4}:?[ \t]{0,4}\n[ \t]{0,4}(?:[-*•+]|\d{1,2}[.)]|[A-ZÀ-Þ«\"“]))")


_RE_NOME_A_CAPO = re.compile(r"(?im)^([ \t]{0,4}```)[ \t]{0,4}\n[ \t]{0,4}(" + "|".join(k for k in _NOMI_BLOCCHI if k not in ("testo", "opera")) + r")[ \t]{0,4}:?[ \t]{0,4}\n(?=[ \t]{0,4}(?:[-*•+]|\d{1,2}[.)]|[A-ZÀ-Þ«\"“]))")


def nomi_accanto(testo):
    """«```», e nella riga sotto «suggerimenti»: il nome torna accanto agli apici, se no nessun controllo vede quei pulsanti (30/12/2026). Solo dove un riquadro si apre: «```» puo' anche chiudere quello di prima."""
    if not isinstance(testo, str) or "```" not in testo:
        return testo
    return _RE_NOME_A_CAPO.sub(lambda m: m[0] if testo.count("```", 0, m.start(1)) % 2 else f"{m[1]}{_NOMI_BLOCCHI[m[2].lower()]}\n", testo)


def senza_lingua(testo: str) -> str:
    return _RE_LINGUA_DI_TROPPO.sub(r"\1\n", testo) if isinstance(testo, str) and "```" in testo else testo


_RE_BLOCCO_JSON = re.compile(r"^[ \t]*```[ \t]*(?:json5?|javascript|js)?[ \t]*\n[ \t]*\{(?P<dentro>(?:(?!```).)*)\}[ \t]*\n[ \t]*```[ \t]*$", re.S | re.M)


# «Vuoi che cerchi il prezzo di un artista? / --- / - Cerco i prezzi di un concerto / - No, va bene così», senza il riquadro: restava un elenco che non si poteva toccare (28/12/2026, con un'AI vera). Solo in fondo, e solo se
# l'ultima voce e' un «no»: cosi' un elenco vero, dopo una domanda, resta un elenco.
_RE_SCELTA_NUDA = re.compile(r"^(?P<d>[^\n`]{6,500}\?)[ \t*_]{0,4}\n{1,3}(?:[ \t]{0,3}(?:-{3,}|\*{3,}|_{3,})[ \t]*\n{1,3})?(?P<r>(?:[ \t]{0,3}(?:[-*•]|\d[.)])[ \t]{1,3}[^\n`]{2,80}(?:\n|\Z)){2,5})\s{0,9}\Z", re.M)
# «No», «No, solo il prezzo», «No grazie»; «No caffè» e «No fumatori» sono righe di un elenco (29/12/2026).
_RE_DICE_NO = re.compile(r"(?i)^(?:no|non ora|non adesso|non per ora|nein|non merci|nee|n[aã]o)(?:\s{0,2}[.!]?$|\s{0,2}[,–—-]\s?[^\n]{1,60}$|\s(?:grazie|per (?:ora|adesso)|va bene|così|basta|lascia|thanks|thank you|danke|merci|gracias|obrigad[oa])\b[^\n]{0,40}$)")
# Il punto di «dott. Verdolini», «via G. Verdi» e «art. 1571» non chiude la frase.
_RE_UN_PUNTO = re.compile(r"(?P<prima>[^\W_]{0,12})[°]?(?P<segno>[.!?…:;])[*_]{0,2}\s{1,3}")
_ABBREVIATE = frozenset("dr dott sig sigg prof avv ing arch geom rag art artt num nr pag pagg es ecc etc tel cell cfr vol cap max min mr mrs ms st ss vs egr spett gent gen col mag ca".split())
_RE_COMINCIA = re.compile(r"[*_]{0,2}(?:[A-ZÀ-Þ]|(?:vuoi|vorresti|preferisci|devo|posso|procedo|ti|cerco)\b)")
_RE_LA_CHIEDE_JACK = re.compile(r"(?i)^\W{0,3}(?:vuoi|vorresti|preferisci|ti (?:va|serve|interessa|preparo|cerco|mando|faccio|basta|aiuto)|devo|posso|procedo|continuo|va bene|serve altro|cerco|lo faccio|come (?:vuoi|preferisci)|(?:l[oaie]|l['’]) ?(?:mand|invi|salv|prepar|cambi|accorci|apr|cerc|mett|aggiung|corregg|stamp|traduc)\w+|"
                                r"do you|shall i|should i|would you|want me)\b")
_RE_ALTRE_DOMANDE = re.compile(r"\?[ \t*_]{0,4}\n{1,2}(?:[ \t]{0,3}(?:[-*•☐□]|\d[.)]|[a-dA-D][.)])[ \t]{1,3}[^\n]{1,80}\n){2}")


def _ultima_frase(riga: str) -> int:
    """Dove comincia l'ultima frase della riga."""
    fine = 0
    for m in _RE_UN_PUNTO.finditer(riga):
        p, segno = m["prima"], m["segno"]
        if segno == "." and (p.lower() in _ABBREVIATE or len(p) == 1 and p.isupper() or p.isdigit() and not riga[:m.start()].strip(" *_>-•")) or segno in ":;" and not _RE_COMINCIA.match(riga, m.end()):
            continue
        fine = m.end()
    return fine


_RE_BLOCCO_SCELTA = re.compile(r"(?m)^([ \t]{0,4}```(?:scelta|suggerimenti)\b[^\n]*\n)((?:(?![ \t]{0,4}```)[^\n]*\n){2,12}?)(?=[ \t]{0,4}```)")


def _senza_doppioni(m) -> str:
    """«- No, va bene così» due volte di fila: un pulsante basta (2/1/2027, AI vera)."""
    viste, tenute = set(), []
    for r in m[2].split("\n")[:-1]:
        v = re.match(r"\s*(?:[-*•]|\d[.)])\s+(.+)", r)
        if v and (k := " ".join(v[1].lower().split()).rstrip(" .")) in viste:
            continue
        if v:
            viste.add(k)
        tenute.append(r)
    return m[1] + "\n".join(tenute) + "\n"


def scelta_nuda(testo, un_testo: bool = False):
    """La domanda in fondo con le sue risposte, scritte come un elenco qualsiasi: tornano pulsanti. «un_testo»: ha chiesto un questionario, una scheda, una mail; li' conta solo la domanda che fa Jack («Vuoi che la mandi?»)."""
    if isinstance(testo, str) and ("```scelta" in testo or "```suggerimenti" in testo):
        testo = _RE_BLOCCO_SCELTA.sub(_senza_doppioni, testo)
    if not isinstance(testo, str) or "```scelta" in testo or not (m := _RE_SCELTA_NUDA.search(testo, max(0, len(testo) - 900))):
        return testo
    risposte = [re.sub(r"^\s*(?:[-*•]|\d[.)])\s+", "", r).replace("**", "").strip().strip("*_").strip() for r in m["r"].strip("\n").split("\n") if r.strip()]
    if not _RE_DICE_NO.match(risposte[-1]) or all(_RE_DICE_NO.match(r) for r in risposte) or testo[:m.start()].count("```") % 2 or re.match(r"[ \t>*_]{0,4}\d{1,2}[.)]\s", m["d"]) or _RE_ALTRE_DOMANDE.search(testo[max(0, m.start() - 4000):m.start()]):
        return testo   # la domanda numerata, o l'ultima di tante: e' un questionario. Solo «No, …»: e' la risposta alla domanda, non una scelta (30/12/2026)
    detto = _ultima_frase(m["d"])   # la domanda e' l'ultima frase della riga
    testa = m["d"][:detto].rstrip()
    if testa.endswith("**") and testa.count("**") % 2:   # «Il treno parte alle 9. **Vuoi il ritorno?**»
        testa = testa[:-2].rstrip()
    domanda, prima = m["d"][detto:].replace("**", "").strip(" *_>-•"), (testo[:m.start()] + testa + ("**" if testa.count("**") % 2 else "")).rstrip("\n ")
    if len(domanda) < 6 or un_testo and not _RE_LA_CHIEDE_JACK.match(domanda):
        return testo
    return (prima + "\n\n" if prima.strip() else "") + "```scelta\n" + domanda[:1].upper() + domanda[1:] + "\n" + "\n".join(f"- {r}" for r in risposte) + "\n```"


# «Ti servono i biglietti? ```scelta: Vuoi prenotarne uno?», e «- No, va bene così```»: i pulsanti aperti o chiusi a meta' riga restavano scritti com'erano (30/12/2026, con un'AI vera). Lo stesso in static/markdown.js.
_RE_PULSANTI_A_META = re.compile(r"^([ \t]{0,8}(?=[^\n`]{0,400}[^\W\d_]{2})[^\s`][^\n`]*?)[ \t]{0,8}```[ \t]{0,3}(?=(?:scelta|scelte|opzioni|suggeriment[io]|quiz)\b[^\n`]*\n(?:[^\n`]{1,300}\n)?[ \t]{0,8}(?:[-*•?]|\d{1,2}[.)])[ \t])", re.M | re.I)
_RE_PULSANTI_CHIUSI = re.compile(r"^([ \t]{0,8}```[ \t]{0,3}(?:scelta|scelte|opzioni|suggeriment[io]|quiz)\b[^\n`]*\n(?:(?![ \t]{0,8}```)[^\n`]*\n){0,40}?(?![ \t]{0,8}```)[^\n`]*[^\s`])[ \t]{0,8}```[ \t]*$", re.M | re.I)
# La domanda sulla riga dei pulsanti, anche senza risposte sotto: come RE_SCELTA_ATTACCATA in static/markdown.js, che lo fa per tutto quello che si vede.
_RE_DOMANDA_ATTACCATA = re.compile(r"^[ \t]{0,8}```[ \t]{0,8}(scelta|scelte|opzioni)(?:[ \t]{0,8}:|[ \t])[ \t]{0,8}([^\n`]*)$", re.M | re.I)


def pulsanti_a_capo(testo: str) -> str:
    """Il segno che apre i pulsanti, e quello che li chiude, da soli sulla loro riga."""
    if not isinstance(testo, str) or "```" not in testo:
        return testo
    return _RE_PULSANTI_CHIUSI.sub(r"\1\n```", _RE_PULSANTI_A_META.sub(r"\1\n\n```", testo))


def scelta_dal_codice(testo: str) -> str:
    """I pulsanti scritti come codice ({"scelta": "Quale?", "- Quello di Roma", …}) tornano pulsanti: all'utente arrivava il codice (24/12/2026). Solo se dentro c'e' «scelta», una
    domanda e le risposte: un JSON chiesto dall'utente resta com'e'."""
    def pulsanti(m: re.Match) -> str:
        pezzi = re.findall(r'"((?:[^"\\]|\\.)*)"(\s*:)?', m["dentro"])
        chiavi = [t for t, due_punti in pezzi if due_punti]
        if not chiavi or chiavi[0].lower() != "scelta" or {k.lower() for k in chiavi} - {"scelta", "opzioni", "scelte", "risposte"} or re.search(r"\{|:\s*(?:\d|true|false|null)", re.sub(r'"(?:[^"\\]|\\.)*"', '""', m["dentro"])):
            return m.group(0)
        valori = [" ".join(v.replace('\\"', '"').replace("\\n", " ").split()) for v, due_punti in pezzi if not due_punti]
        domanda, risposte = valori[0] if valori else "", [re.sub(r"^[-*•]\s*", "", v) for v in valori[1:]]
        return "```scelta\n" + domanda + "\n" + "\n".join(f"- {r}" for r in risposte[:5] if r) + "\n```" if domanda and len(risposte) >= 2 else m.group(0)
    testo = pulsanti_a_capo(testo)
    if isinstance(testo, str) and "scelta" in testo and "```" in testo:
        testo = _RE_SCELTA_DENTRO.sub(r"\1```scelta\n\2\n", testo)
    if isinstance(testo, str) and "```scelta" in testo:
        testo = _RE_DOMANDA_MINUSCOLA.sub(lambda m: m[1] + m[2].upper(), _RE_LA_DOMANDA_DUE_PUNTI.sub(r"\1", _RE_LA_DOMANDA.sub(r"\1", testo)))
    if not isinstance(testo, str) or "scelta" not in testo:
        return testo
    if "```scelta:" in testo or "```scelta " in testo:   # tutto su una riga: «```scelta: Quale? - Sì, quella - No```» (24/12/2026)
        testo = _RE_SCELTA_ATTACCATA.sub(r"\1```scelta\n\2\n", _RE_SCELTA_IN_RIGA.sub(_scelta_a_capo, testo))
    return _RE_BLOCCO_JSON.sub(pulsanti, testo) if '"scelta"' in testo else testo


# «```python», e sotto «scelta: Vuoi che cerchi altro?» con le risposte: all'utente arrivava un riquadro di codice (28/12/2026).
_RE_SCELTA_DENTRO = re.compile(r"^([ \t]{0,8})```(?:python|py|ya?ml|json|text|txt|testo|markdown|md|plaintext)?[ \t]{0,8}\n[ \t]{0,8}(?:```)?scelta[ \t]{0,3}:?[ \t\n]{1,8}(?=\S)([^\n`]{3,600})\n(?=[ \t]{0,8}(?:[-*•]|\d{1,2}[.)])[ \t])", re.M | re.I)
_RE_LA_DOMANDA = re.compile(r"(```scelta[ \t]{0,8}\n)[ \t]{0,8}[«\"'*_\[(<]{0,3}la (?:tua )?domanda(?: sulla prima riga)?[»\"'*_\])>:?.]{0,3}[ \t]{0,8}\n(?=[ \t]{0,8}(?:[-*•]|\d{1,2}[.)])[ \t])", re.I)
# «la domanda: lo mando per mail o via WhatsApp?»: il segnaposto delle istruzioni, e dietro la domanda vera; «cosa facciamo adesso?» (AI vera, 2/1/2027)
_RE_LA_DOMANDA_DUE_PUNTI = re.compile(r"(```scelta[ \t]{0,8}\n)[ \t]{0,8}[«\"'*_\[(<]{0,3}(?:la (?:tua )?)?domanda(?: sulla prima riga)?[»\"'*_\])>]{0,3}[ \t]{0,3}:[*_]{0,3}[ \t]{0,8}(?=[^\s*_])", re.I)
_RE_DOMANDA_MINUSCOLA = re.compile(r"(```scelta[ \t]{0,8}\n[ \t]{0,8})([a-zà-ÿ])(?=[a-zà-ÿ]{0,20}[ '’?])")   # non «iPhone o Android?»
_RE_SCELTA_IN_RIGA = re.compile(r"^[ \t]{0,8}(?:[-*•][ \t]{1,3})?```scelta[: \t]{1,3}([^\n`]{4,600})```[ \t]*$", re.M)

# «```scelta: Vuoi i dettagli?» con le risposte gia' sotto, una per riga: usciva come testo grezzo (25/12/2026).
_RE_SCELTA_ATTACCATA = re.compile(r"^([ \t]{0,8})```scelta(?:[ \t]{0,3}:|[ \t])[ \t]{0,8}(?=\S)([^\n`]{3,600})\n(?=[ \t]{0,8}(?:[-*•]|\d{1,2}[.)])[ \t])", re.M)


def _scelta_a_capo(m: re.Match) -> str:
    domanda, *risposte = [p.strip() for p in m[1].split(" - ")]
    risposte = [r for r in risposte if r][:5]
    return "```scelta\n" + domanda + "\n" + "\n".join(f"- {r}" for r in risposte) + "\n```" if domanda and len(risposte) >= 2 else m[0]


# «```Oggetto: Disdetta» e «…a presto.```»: il testo comincia sulla riga delle virgolette, o ci finisce, e l'app lo prende per codice (24/12/2026).
_RE_APRE_ATTACCATO = re.compile(r"^([ \t]*)```(?:(?:testo|text|txt)[ \t]+(?=\S)|(?=Oggetto\s*:|[A-ZÀ-Ý][a-zà-ÿ'’]+[,!]?[ \t]+[a-zà-ÿA-ZÀ-Ý«(]))(.*)$")
_RE_CHIUDE_ATTACCATO = re.compile(r"(?<=[^\s`])[ \t]*```[ \t]*$")


# Il menu della settimana in un blocco da copiare: la tabella si leggeva a stanghette, e il controllo delle lettere le toglieva delle righe (31/12/2026).
_RE_BLOCCO_TESTO = re.compile(r"(?ms)^```(?:testo|text|txt|markdown|md)[ \t]*\n(.*?)\n```[ \t]*$")
_RE_RIGA_TABELLA = re.compile(r"(?m)^[ \t]*\|(?:[ \t]*:?-{2,}:?[ \t]*\|){1,12}[ \t]*$")


def tabelle_fuori(testo: str) -> str:
    """Una tabella non sta in un blocco da copiare: si vede solo fuori. Le mail restano dove sono."""
    if not isinstance(testo, str) or "```" not in testo or "|" not in testo:
        return testo
    return _RE_BLOCCO_TESTO.sub(lambda m: m[1].strip("\n") if _RE_RIGA_TABELLA.search(m[1]) and not re.search(r"(?mi)^\W{0,3}oggetto\W{0,3}:", m[1]) else m[0], testo)


def blocchi_a_capo(testo: str) -> str:
    """I blocchi di testo da copiare con le virgolette sulla loro riga. Il codice non si tocca."""
    if not isinstance(testo, str) or "```" not in testo:
        return testo
    fuori, dentro = [], ""
    for riga in testo.split("\n"):
        if not dentro and (m := _RE_APRE_ATTACCATO.match(riga)):
            fuori.append(m[1] + "```testo")
            dentro, riga = "testo", m[2]
        elif re.match(r"[ \t]*```", riga):
            if dentro == "testo" and re.match(r"[ \t]*```(?:suggeriment|scelt|opzioni|seguito)", riga):   # il testo non chiuso prima dei pulsanti
                fuori += ["```", "", riga]
                dentro = "codice"
                continue
            dentro = "" if dentro else "testo" if re.match(r"[ \t]*```(?:testo|text|txt)?[ \t]*$", riga) else "codice"
            fuori.append(riga)
            continue
        if dentro == "testo" and (m := _RE_CHIUDE_ATTACCATO.search(riga)) and "```" not in riga[:m.start()]:
            fuori += [riga[:m.start()], "```"]
            dentro = ""
        else:
            fuori.append(riga)
    return "\n".join(fuori)


def uniforma(testo: str) -> str:
    """La risposta finita, messa in ordine: due livelli di titolo, elenchi con «-» e «1.», niente separatori ne' frasi di
    circostanza, un grassetto per riga, formule leggibili, i testi da copiare in blocchi ```testo. Il codice resta com'e'."""
    if not isinstance(testo, str) or not testo.strip():
        return testo
    fuori: list[str] = []
    blocco = ""            # "codice" o "testo", dentro un blocco ```
    primo_livello, titoli_veri, testo_prima, ecco, salta, tolta = 0, False, False, "", -1, ""
    dritto = _RE_DOMANDA_ATTACCATA.sub(lambda m: f"```{m[1]}" + (f"\n{m[2]}" if m[2] else ""), pulsanti_a_capo(testo.replace("\r\n", "\n").replace("\r", "\n")))
    righe = blocchi_a_capo(dritto).split("\n")
    for k, grezza in enumerate(righe):
        if k == salta:
            continue
        era_testo, testo_prima = testo_prima, False
        ultima = fuori[-1] if fuori else ""
        if re.match(r"^\s*```", grezza):
            if blocco:
                blocco = ""
                fuori.append(grezza.rstrip())
                continue
            m = _RE_BLOCCO.match(grezza)
            lingua = m[1] if m else ""
            dopo = righe[k + 1] if k + 1 < len(righe) else ""
            sotto = _RE_NOME_SOTTO.match(dopo) if m and not lingua else None
            nome = _NOMI_BLOCCHI.get((sotto[1] if sotto else lingua).lower(), "")
            if nome and (not sotto or k + 2 >= len(righe) or _RE_DENTRO.match(righe[k + 2])):
                lingua, grezza, salta = nome, "```" + nome, k + 1 if sotto else -1
            prosa = m and not lingua and _RE_PROSA.match(dopo) and not re.search(r"[{}<>;=$\\]|\(\)|\s--?\w", dopo)
            blocco = "testo" if m and (_LINGUE_TESTO.match(lingua) or prosa) else "codice"
            if ecco:
                ecco = ""
            fuori.append("```testo" if blocco == "testo" else grezza.rstrip())
            continue
        if blocco:
            fuori.append(_RE_GRASSETTO_BASSO.sub(r"\1\2", grezza.replace("**", "")) if blocco == "testo" else grezza)
            continue
        riga = grezza.rstrip(" \t")
        sottolineato = re.match(r"^\s*(={2,}|-{2,})\s*$", riga)
        if sottolineato and era_testo and len(ultima.strip()) <= 80 and not re.search(r"[.!?:;,]$", ultima.strip()):
            fuori.pop()
            riga = ("# " if sottolineato[1][0] == "=" else "## ") + ultima.strip()
        elif _RE_SEPARATORE.match(riga) or re.match(r"^\s*={2,}\s*$", riga):
            riga = ""
        riga = _senza_formule(riga) if riga else riga
        if not riga.strip():
            if fuori and fuori[-1] != "":
                fuori.append("")
            continue
        if not any(fuori) and not ecco:   # la prima riga: via «Certo!» ed «Ecco la mail:»
            m = _RE_APERTURA.match(riga)
            if m:
                tolta, riga = tolta or riga, riga[m.end():]
                if not riga:
                    continue
                riga = riga[0].upper() + riga[1:]
            if _RE_ECCO.match(riga) and not _RE_DICE_QUALCOSA.search(_RE_QUANTI.sub("", riga)):
                ecco = riga
                continue
        if ecco:
            if re.match(r"^(?:!\[|\[📎)", riga):   # «Ecco qui:» davanti a una foto o a un file resta
                fuori += [ecco, ""]
            ecco = ""
        titolo = _RE_TITOLO.match(riga)
        if titolo:
            livello = len(titolo[1])
            primo_livello = primo_livello or livello
            titoli_veri = True
            t = re.sub(r":$", "", re.sub(r"^\*\*(.+)\*\*$", r"\1", _RE_EMOJI.sub("", titolo[2].strip())))
            fuori.append(("## " if livello <= primo_livello else "### ") + (t or titolo[2]).replace("**", ""))
            continue
        finto = _RE_TITOLO_FINTO.match(riga.strip())
        if finto and (not fuori or fuori[-1] == "") and k < len(righe) - 1 and not re.search(r"[.!?;,]$", (finto[1] or finto[2]).strip()):
            t = re.sub(r":$", "", _RE_EMOJI.sub("", (finto[1] or finto[2]).strip()))
            fuori.append(("### " if titoli_veri else "## ") + t)
            continue
        riga = re.sub(r"^(\s*)[•●▪◦‣∙·]\s*", r"\1- ", riga)
        riga = re.sub(r"^(\s*)[*+](\s+)", r"\1-\2", riga)
        riga = re.sub(r"^(\s*)(\d+)\)(\s+)", r"\1\2.\3", riga)
        voce = _RE_VOCE.match(riga)
        if voce:
            corpo = voce[2] if voce[2][:1] in _SEGNI else _RE_EMOJI.sub("", voce[2])
            riga = voce[1] + (corpo or voce[2])
            if len(fuori) >= 2 and fuori[-1] == "" and _RE_VOCE.match(fuori[-2]):
                fuori.pop()   # niente righe vuote tra una voce e l'altra
        riga = _un_grassetto(riga)
        testo_prima = not re.match(r"^(\s*([-*+]|\d+\.)\s|>|\s*\|)", riga)
        fuori.append(riga)
    if ecco:
        fuori.append(ecco)
    while fuori and fuori[-1] == "":
        fuori.pop()
    if not fuori and tolta:   # «Posso?» «Certo.»: era tutta li', e restava una risposta vuota (30/12/2026)
        return tolta
    # «Fammi sapere se hai domande!» in fondo a una risposta gia' completa (tre parti, o un titolo, un elenco): via.
    # In due righe tra amici («Mi dispiace. Se hai bisogno, sono qui.») no: li' e' la risposta.
    if (len(fuori) >= 3 and fuori[-2] == "" and _a_vuoto(fuori[-1])
            and (fuori.count("") >= 2 or any(re.match(r"#{2,3} |\s*(?:-|\d+\.) |```|\|", r) for r in fuori[:-2]))):
        fuori = fuori[:-2]
        while fuori and fuori[-1] == "":
            fuori.pop()
    return "\n".join(fuori)
