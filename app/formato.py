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

from . import campi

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
Poi 1 o 2 paragrafi brevi che la spiegano, con un esempio concreto se aiuta (coi numeri solo se il conto sta in un passaggio, mai con tassi o prezzi inventati).
Solo se l'argomento e' grande: da 2 a 4 parti con «## ». Solo se confronti due o piu' cose: in fondo una tabella.""",
    campi.ATTUALITA: """Prima riga: il dato o la notizia, con il giorno a cui si riferisce.
Poi, solo se servono, da 2 a 4 punti «- » con i dettagli, una frase l'uno.
Le fonti le mostra gia' l'app: non elencarle.""",
    campi.CONTI: """Prima i passaggi numerati, uno per riga, con i numeri veri: «1. Sconto: 120 × 0,30 = 36 €». Al massimo 6; se ne basta uno, una riga sola.
**Risultato:** il numero con l'unita' di misura, preso dall'ultimo passaggio.
Niente formule LaTeX. Se c'e' qualcosa da sapere, chiudi con una frase.""",
    campi.DECISIONE: """Prima riga: la scelta che faresti e il motivo principale, in una frase; in grassetto solo la scelta.
## Perché
- da 1 a 3 motivi, una frase l'uno
## Quando cambia
- 1 o 2 casi in cui la risposta sarebbe un'altra
Chiudi con una frase: la cosa da controllare prima di decidere.""",
    campi.TESTO: """Subito il testo pronto da copiare, in un blocco che comincia con ```testo e finisce con ```.
Una versione sola, niente frasi prima del blocco. Se e' una mail la prima riga e' «Oggetto: ...».
Usa solo quello che ha detto l'utente, senza aggiungere nomi, motivi, condizioni (prezzo trattabile, avvertimenti, promesse), mesi, anni o giorni della settimana, e scrivilo in modo che si possa mandare cosi' \
com'e': quello che non sai si gira con parole che vanno bene lo stesso («al più presto», «nei prossimi giorni»). Tra [parentesi quadre] solo un \
dato senza cui il testo non sta in piedi: un nome, un importo, una data. In una storia o in una favola invece i nomi li inventi tu: mai parentesi.
Dopo il blocco niente altro, a meno che manchi un dato importante: allora una frase.""",
    campi.TRADUZIONE: """Prima riga: solo la traduzione, la piu' naturale, tutta in grassetto.
Poi, solo se cambia il senso, una riga con la sfumatura o l'alternativa.""",
    campi.RIASSUNTO: """Prima riga: il succo, in una frase.
Poi da 3 a 6 punti «- **Argomento:** ...» con i numeri e le date che contano (se l'utente ha detto quanti, quelli), scritti come nel testo: un anno, un mese \
o un nome che li' non c'e' non si aggiunge.
Solo se nel testo c'e' qualcosa da fare o una scadenza, chiudi con: **Da fare:** ...""",
    campi.CODICE: """Prima riga: in una frase cosa fa il codice, o cosa non andava.
Poi il codice intero, in un solo blocco ``` col linguaggio.
## Come usarlo
Da 1 a 3 frasi. Niente altre versioni.""",
    campi.PROCEDURA: """Prima riga: in una frase come si fa e quanto ci vuole.
## Cosa serve
- le cose che servono, con le quantita' (se non serve niente salta questa parte)
## Come si fa
1. una sola azione per passo, al massimo 8 passi
## Attenzione
- da 1 a 3 errori da evitare""",
    campi.IDEE: """Una frase di apertura, poi l'elenco numerato, con le voci tutte della stessa lunghezza:
1. **Nome**: perche' va bene, in una frase, col prezzo o il dettaglio che conta
Cinque voci se non dice quante. Se e' un programma (viaggio, allenamento, menu'), invece dell'elenco una parte «## » per ogni giorno con 2-4 punti «- ».
Chiudi con una frase: quale sceglieresti tu e perche'.""",
    campi.DELICATO: """Prima riga: la risposta diretta alla domanda, in una frase (si', no, quanto, entro quando, o cosa fare adesso). Se puo' essere un'emergenza: «Chiama subito il 112 se ...».
## Cosa fare
1. da 1 a 4 passi in ordine, solo quelli che servono davvero; una medicina si nomina senza dose, a meno che l'utente chieda proprio quella (allora: da controllare sul foglietto)
## Quando non aspettare
- da 1 a 3 segnali o scadenze che cambiano tutto (se non ce ne sono davvero, o la domanda era solo un'informazione, lascia via questa parte)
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


def coi_numeri(domanda: str) -> bool:
    """Nella domanda ci sono almeno due quantita' da confrontare («1.450 euro a 5 minuti o 1.600 a 50 minuti»). L'unita' spesso si dice
    una volta sola («1.500 euro o 900 part time»): vale anche un numero nudo dello stesso ordine di grandezza."""
    testo = (domanda or "")[:1500]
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


def vuole_altra_forma(domanda: str) -> bool:
    return bool(_ALTRA_FORMA.search((domanda or "")[:600]))


# Dove viene naturale chiedere altro, le proposte ci sono sempre, con qualunque AI (prima una le metteva e l'altra no).
_CON_PROPOSTE = {campi.DOMANDA, campi.DECISIONE, campi.PROCEDURA, campi.IDEE, campi.DELICATO, campi.CODICE}
_PROPOSTE = ("\nIn fondo a tutto, un blocco che comincia con ```suggerimenti e finisce con ```: 2 richieste brevi che l'utente potrebbe "
             "farti dopo, una per riga con «- ».")


# Una frase da tradurre va in grassetto, una mail in un blocco da copiare: lo si decide qui, perche' ogni AI lo decide a modo suo.
_TRADUZIONE_LUNGA = """Subito la traduzione, la piu' naturale, in un blocco che comincia con ```testo e finisce con ```, con gli stessi a capo.
Dopo il blocco, solo se cambia il senso, una riga con la sfumatura o l'alternativa."""


# Correggere non e' scrivere: con il modulo di chi scrive una mail le AI piccole riscrivevano il messaggio da capo, o rispondevano a chi
# l'aveva mandato (22/12/2026). L'elenco dopo il testo fa guardare ogni errore: su 12 in quattro testi di prova li hanno tolti tutti.
_CORREZIONE = """Subito il testo corretto, per intero, in un blocco che comincia con ```testo e finisce con ```. Cambia solo gli errori: il resto \
resta parola per parola com'era. Se dentro c'e' una domanda non risponderle: correggila.
Dopo il blocco una riga per ogni errore: «- prima → dopo (motivo in poche parole)». Se non ce ne sono, dillo in una frase."""
_CHIEDE_DI_CORREGGERE = re.compile(
    r"(?i)\b(?:corregg(?:i(?!mi se)\w*|ere|ete|erlo|erla|ermi)|correzione|proofread|korrigier\w*|corriger?|corrige(?:me|lo|la)?|(?:controll|guard|ved|legg|rilegg|trov|togli)\w* .{0,25}\berrori\b|"
    r"error[ei] (?:di )?(?:grammatic\w+|ortografic\w+|ortografia|battitura|italiano)|(?:fix|correct) (?:the |my |this )?(?:\w+ )?(?:errors?|mistakes?|grammar|spelling|text|sentence))\b")
_ANCHE_RISCRIVERE = re.compile(r"(?i)\b(?:riscriv\w+|riformul\w+|miglior\w+|rend(?:i|erl[oa]|imel[oa]|il[oa])\b|accorci\w+|allung\w+|pi[uù] (?:formal|gentil|cort|brev|elegant|professional|semplic|chiar)\w*)")


def da_correggere(domanda: str) -> bool:
    """Vuole il suo testo com'e', senza gli errori: non una versione nuova («correggi e rendila piu' formale»)."""
    inizio, fine = (domanda or "")[:200], (domanda or "")[-120:]
    return any(_CHIEDE_DI_CORREGGERE.search(x) for x in (inizio, fine)) and not any(_ANCHE_RISCRIVERE.search(x) for x in (inizio, fine))


_RE_CAMBIO = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s++(?P<prima>[^→\n]{1,160}?)\s*+(?:→|[-=]>)\s*+(?P<dopo>[^→\n]{1,160}?)\s*(?:\(.*|[:;]\s.*)?$")
_RE_BLOCCO_INTERO = re.compile(r"(?ms)^```(?:testo|text|txt|markdown)?[ \t]*\n(.*?)^```[ \t]*$")


def applica_correzioni(risposta: str, domanda: str) -> str:
    """Facendo l'elenco l'AI trova anche errori che nel testo sopra aveva lasciato («centra → c'entra»): li toglie il programma. Solo i
    casi sicuri: parole di almeno tre lettere che nel testo dell'utente c'erano una volta e ci sono ancora, senza quelle giuste."""
    blocco = _RE_BLOCCO_INTERO.search(risposta or "")
    if not blocco:
        return risposta

    def cerca(cosa: str) -> re.Pattern:
        return re.compile(r"(?<!\w)" + re.sub(r"['’]", "['’]", re.escape(cosa)) + r"(?!\w)")
    testo = blocco[1]
    for riga in risposta[blocco.end():].split("\n"):
        if not (m := _RE_CAMBIO.match(riga)):
            continue
        prima, dopo = (re.sub(r"[*_`«»\"“”]", "", m[x]).strip(" .,") for x in ("prima", "dopo"))
        if len(prima) < 3 or not dopo or prima == dopo or dopo[0] == "(" or re.search(r"/|…|\.\.\.|\boppure\b", dopo) or " o " in dopo and " o " not in prima:
            continue
        com_era, giusto = cerca(prima), cerca(dopo)
        if (len(com_era.findall(domanda)) == 1 == len(com_era.findall(testo)) and not giusto.search(com_era.sub("", testo))
                and not (com_era.search(dopo) and giusto.search(testo))):
            testo = com_era.sub(lambda _: dopo, testo)
    return risposta[:blocco.start(1)] + testo + risposta[blocco.end(1):]


def testo_lungo(domanda: str, history: list[dict] = ()) -> bool:
    """Quello su cui si lavora e' piu' di una frase: nel messaggio, o nella risposta di prima («e in inglese?»)."""
    if len(domanda or "") > 140:
        return True
    prima = next((m["content"] for m in reversed(list(history or ())) if m.get("role") == "assistant" and isinstance(m.get("content"), str)), "")
    return len(domanda or "") < 45 and len(prima) > 160


def stampo(campo: str, sicurezza: int, stile: str = "", pulsanti: bool = True, lungo: bool = False, numeri: bool = False,
           correggere: bool = False) -> str:
    """La forma da dare alla risposta, da mettere in fondo al messaggio dell'utente (li' anche un modello piccolo la segue; in
    fondo a istruzioni lunghe no). Solo se il campo e' sicuro: una forma sbagliata e' peggio di nessuna forma.
    lungo: da tradurre c'e' piu' di una frase. numeri: nella decisione ci sono quantita' da confrontare. correggere: il testo c'e' gia'."""
    if sicurezza < 2 or campo not in STAMPI:
        return ""
    proposte = _PROPOSTE if pulsanti and campo in _CON_PROPOSTE and stile != "breve" else ""
    modulo = (_TRADUZIONE_LUNGA if campo == campi.TRADUZIONE and lungo else _DECISIONE_COI_NUMERI if campo == campi.DECISIONE and numeri
              else _CORREZIONE if campo == campi.TESTO and correggere else STAMPI[campo])
    return ("\n\n[COME SCRIVERE LA RISPOSTA alla domanda qui sopra (nota dell'app: seguila senza citarla). Usa esattamente questa "
            "forma, a meno che l'utente ne voglia un'altra, adesso o nelle sue istruzioni. I titoli «## » e le parole in grassetto "
            "si copiano, nella lingua della risposta; il resto sono istruzioni per te.\n" + modulo + proposte
            + _STILE.get(stile, "") + "]")


# ------------------------------------------------------------------------------------------------ le istruzioni ricopiate
# Un'AI ogni tanto ricopia il modulo invece di seguirlo: dentro la risposta si leggeva «Chiudi con una frase: la cosa da controllare prima di decidere.»,
# sopra i pulsanti la domanda era «la domanda», e in fondo restava «Suggerimenti:» da solo (voti del 24/12/2026).
def _parole(frase: str) -> str:
    return " ".join(re.findall(r"\w+", campi._piatto(frase)))


_RE_FINE_FRASE = re.compile(r"(?<=[.!?])\s+")
_RICOPIATE = {p for modulo in (*STAMPI.values(), _DECISIONE_COI_NUMERI, _TRADUZIONE_LUNGA, _CORREZIONE, _PROPOSTE) for riga in modulo.split("\n") if not riga.startswith("#")
              for f in (riga, *_RE_FINE_FRASE.split(riga), re.sub(r"(?i)^.*chiudi con una frase\s*:", "", riga)) if (p := _parole(f)).count(" ") >= 4}
_RE_CHIUDI_CON = re.compile(r"(?i)^(\W*)chiudi con una frase\s*:\s*")
_BLOCCHI_COI_PULSANTI = r"```(?:suggeriment[oi]|suggestion[ei]|suggestions|seguito|scelt[ae]|opzioni)\b"
_RE_ETICHETTA_SOLA = re.compile(r"(?mi)^[ \t>#*_-]*(?:suggeriment[oi]|proposte|scelt[ae]|opzioni|pulsanti)[ \t*_]*:?[ \t*_]*\n\s*(?=" + _BLOCCHI_COI_PULSANTI + r"|\Z)")
_RE_SEGNAPOSTO = re.compile(r"(?mi)(?<=\n)[ \t]*(?:[-*?][ \t]*)?(?:la (?:tua )?domanda|domanda|una variante utile|s[iì],? ?(?:…|\.\.\.))[ \t]*:?[ \t]*\n")
_RE_SCELTA = re.compile(r"(?ms)^```(?:scelt[ae]|opzioni)[ \t]*\n.*?^```")


def senza_copiature(testo: str) -> str:
    """La risposta senza i pezzi del modulo che l'AI ha ricopiato invece di seguirli. Il codice e i testi da copiare restano come sono."""
    if not isinstance(testo, str) or not testo.strip():
        return testo
    righe, blocco = [], False
    for riga in testo.split("\n"):
        if riga.lstrip().startswith("```"):
            blocco = not blocco
        elif not blocco and riga.strip():
            if _parole(riga) in _RICOPIATE:
                continue
            frasi = _RE_FINE_FRASE.split(riga)
            tenute = [f for f in frasi if _parole(f) not in _RICOPIATE] if len(frasi) > 1 else frasi
            if len(tenute) < len(frasi):
                riga = " ".join(tenute)
            if m := _RE_CHIUDI_CON.match(riga):
                riga = m[1] + riga[m.end():m.end() + 1].upper() + riga[m.end() + 1:]
        righe.append(riga)
    pulito = _RE_SCELTA.sub(lambda m: _RE_SEGNAPOSTO.sub("", m[0]), "\n".join(righe))
    pulito = _RE_ETICHETTA_SOLA.sub("", pulito + ("" if pulito.endswith("\n") else "\n"))
    return testo if pulito.strip() == testo.strip() else re.sub(r"\n{3,}", "\n\n", pulito).strip()


# ------------------------------------------------------------------------------------------------ mettere in ordine
# Le stesse regole di normalizzaFormato (static/markdown.js), sul testo finito: chi cambia una riga qui la cambia anche li'.
_EMOJI = (r"(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u231A-\u23FF\u2194-\u21AA\u3030\u303D\u3297\u3299\u2122\u2139]"
          r"[\uFE0F\u200D\U0001F3FB-\U0001F3FF]*)+\s*")
_RE_EMOJI = re.compile("^" + _EMOJI)
_SEGNI = "✅❌✔✖☑⚠⭐"   # questi dicono qualcosa (fatto, no, attenzione): restano
_RE_SEPARATORE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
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
_RE_APERTURA = re.compile(r"(?i)^(?:certo(?: che s[iì])?|certamente|assolutamente|volentieri|ottima domanda|bella domanda|sure|certainly|"
                          r"of course|great question)(?:\s*[!.]+\s*|,\s*(?=ecco\b|here\b))")
_RE_ECCO = re.compile(r"(?i)^(?:ecco|here(?:'s| is| are))\b[^.!?\n]{0,90}:$")
_RE_CHIUSURA = re.compile(r"(?i)^(?:fammi sapere|se hai (?:altre |altri |qualche )?(?:domand|dubb|bisogn)|spero (?:che )?(?:ti |questo |sia )|"
                          r"resto a (?:tua )?disposizione|non esitare|let me know|hope this helps|feel free)")
_FORMULE = {r"\times": "×", r"\cdot": "·", r"\div": "÷", r"\approx": "≈", r"\leq": "≤", r"\geq": "≥", r"\le": "≤", r"\ge": "≥", r"\neq": "≠",
            r"\pm": "±", r"\pi": "π", r"\infty": "∞", r"\Rightarrow": "⇒", r"\rightarrow": "→", r"\to": "→", r"\degree": "°", r"\circ": "°",
            r"\sum": "Σ", r"\Delta": "Δ", r"\alpha": "α", r"\beta": "β", r"\ldots": "…", r"\dots": "…", r"\quad": " ", r"\left": "", r"\right": ""}
_RE_FORMULE = re.compile("|".join(re.escape(k) + r"(?![a-zA-Z])" for k in sorted(_FORMULE, key=len, reverse=True)))
_ALTI = str.maketrans("0123456789+-n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ")


def _senza_formule(riga: str) -> str:
    """Le formule LaTeX scritte come le legge una persona: \\(120 \\times 0{,}7\\) -> 120 × 0,7. L'app non le disegna."""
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


def uniforma(testo: str) -> str:
    """La risposta finita, messa in ordine: due livelli di titolo, elenchi con «-» e «1.», niente separatori ne' frasi di
    circostanza, un grassetto per riga, formule leggibili, i testi da copiare in blocchi ```testo. Il codice resta com'e'."""
    if not isinstance(testo, str) or not testo.strip():
        return testo
    fuori: list[str] = []
    blocco = ""            # "codice" o "testo", dentro un blocco ```
    primo_livello, titoli_veri, testo_prima, ecco, salta = 0, False, False, "", -1
    righe = testo.replace("\r\n", "\n").replace("\r", "\n").split("\n")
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
            fuori.append(grezza.replace("**", "").replace("__", "") if blocco == "testo" else grezza)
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
                riga = riga[m.end():]
                if not riga:
                    continue
                riga = riga[0].upper() + riga[1:]
            if _RE_ECCO.match(riga):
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
    # «Fammi sapere se hai domande!» in fondo a una risposta gia' completa (tre parti, o un titolo, un elenco): via.
    # In due righe tra amici («Mi dispiace. Se hai bisogno, sono qui.») no: li' e' la risposta.
    if (len(fuori) >= 3 and fuori[-2] == "" and _RE_CHIUSURA.match(fuori[-1]) and len(fuori[-1]) <= 200
            and (fuori.count("") >= 2 or any(re.match(r"#{2,3} |\s*(?:-|\d+\.) |```|\|", r) for r in fuori[:-2]))):
        fuori = fuori[:-2]
        while fuori and fuori[-1] == "":
            fuori.pop()
    return "\n".join(fuori)
