"""Il «metodo» di Jack: come capisce che tipo di domanda ha davanti, come tiene il filo di un
lavoro lungo e cosa fa quando un passo va storto. Tutto qui dentro e' leggero: niente chiamate
AI in piu' sulle domande semplici (l'app deve restare fluidissima); la fatica in piu' si fa solo
dove serve davvero.

Tre pezzi:
1. valuta(): smistamento istantaneo (regole, zero attese) - categoria e difficolta' della domanda;
   quello che le regole non vedono lo segnala il modello veloce stesso con «[CI PENSO]» (vedi 1b);
2. Quaderno: la memoria di lavoro di una richiesta. Registra ogni strumento usato e com'e' andato;
   prima di ogni nuovo passo Jack rilegge il riassunto (obiettivo, fatto, fallito, cosa manca),
   cosi' non perde il filo anche quando i risultati vecchi vengono accorciati. Se un passo
   fallisce gli spiega come ragionare sul problema, non gli lascia ripetere un tentativo
   identico gia' fallito e, dopo due fallimenti di fila, fa passare a un modello piu' forte;
3. secondo_parere(): sulle domande difficili un altro modello rilegge la bozza prima della
   consegna e la corregge solo se trova errori veri.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime

from . import date_piccole
from . import conti_comuni, conti_detti, pronte, prove_lette, tempo

# ---------------------------------------------------------------- 1. smistamento

CHIACCHIERA, FATTO, RICERCA, RAGIONAMENTO, CODICE = "chiacchiera", "fatto", "ricerca", "ragionamento", "codice"

# La categoria «codice» vuole un blocco di codice oppure almeno DUE indizi diversi. Prima bastava una parola sola, e
# quasi tutte si usano anche fuori dal codice: «mutuo a tasso variabile», «la classe di mio figlio», «il programma di
# stasera», «codice fiscale», «compila il modulo» finivano al modello grande e lento senza motivo.
# Indizi certi: nomi di linguaggi e tecnologie, che in italiano non vogliono dire altro (parole intere: «java» non
# scatta dentro «javascript»; «c++» e «c#» contano anche a fine frase, dove \b non li vedeva).
_RE_CODICE_CERTO = re.compile(
    r"(?<![\w+#])(?:python|javascript|typescript|java|c\+\+|c#|html|css|sql|json|regex|github|git|debug|endpoint|"
    r"stack ?trace|traceback|frontend|backend)(?![\w+#])", re.IGNORECASE)
# Indizi incerti: parole da programmatore che si usano anche nella vita di tutti i giorni.
_RE_CODICE_FORSE = re.compile(
    r"\b(?:codic[ei]|funzion[ei]|script|bug|programm(?:a|i|are|azione)|class[ei]|variabil[ei]|compila\w*|librer\w+|"
    r"framework|algoritm\w+|terminale|eccezion[ei]|database|query)\b", re.IGNORECASE)
# Chiede di scrivere o sistemare qualcosa: accanto a un indizio certo e' il secondo indizio («fammi un sito in
# HTML», «ho un errore in Python»). Accanto a una parola comune no: «scrivimi un programma di allenamento».
_RE_FARE_CODICE = re.compile(
    r"\b(?:scriv[eio]\w*|riscriv[eio]\w*|crea(?:mi|re|to)?|fammi|mi fa(?:i|resti)|implement\w+|genera(?:mi|re)?|"
    r"costrui\w+|svilupp\w+|sistema(?:mi|re|lo|la)?|corregg\w+|aggiust\w+|risolv\w+|ottimizz\w+|convert\w+|"
    r"trasform\w+|non (?:funziona|va|parte|compila)|error[ei])\b", re.IGNORECASE)
# «Scrivimi una funzione che…», «fammi uno script che…», «crea un programma che…»: chi scrive cosi' vuole del codice
# anche senza nominare il linguaggio; il verbo attaccato alla parola fa da secondo indizio. «Script» e «programma»
# solo se segue «che» (c'e' anche lo script di un video e il programma di allenamento). «Codice» solo con
# «scrivere» e con «per», «di» o «che» subito dopo («scrivimi il codice per un bottone»): in Jack c'e' anche il
# codice per collegare il PC, il codice sconto, il codice fiscale, che si chiedono o si creano, non si «scrivono».
_RE_CHIEDE_CODICE = re.compile(
    r"\b(?:(?:ri)?scriv[eio]\w*|crea(?:mi|re)?|fammi|mi fa(?:i|resti)|implement\w+|genera(?:mi|re)?|svilupp\w+)\s+"
    r"(?:(?:il|lo|la|un|uno|una|questo|questa)\s+)?(?:funzione|algoritmo|query|(?:script|programm(?:a|ino))\s+che)\b|"
    r"\b(?:ri)?scriv[eio]\w*\s+(?:(?:il|un|del)\s+)?codice\s+(?:per|di|che)\b",
    re.IGNORECASE)
# Un link non e' un indizio: «scrivimi un riassunto di https://github.com/…/pagina.html» non e' una domanda di codice.
_RE_LINK = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
# Codice incollato senza i tre apici: forme che in una frase normale non compaiono. Ogni forma vale un indizio.
_RE_SINTASSI = re.compile(
    r"(?P<chiude></[a-zA-Z][\w-]*>)|"
    r"(?P<apre><(?:div|span|html|body|head|script|style|table|form|input|button|img|ul|li|h[1-6])(?:\s[^<>\n]*)?>)|"
    r"(?P<definisce>\b(?:def|function|func|fn|class)\s+\w+\s*[(:{])|"
    r"(?P<chiama>\b(?:print|println|printf|console\.log|System\.out\.print\w*)\s*\()|"
    r"(?P<assegna>\b(?:const|let|var|int|float|double|string|bool|char)\s+\w+\s*=)|"
    r"(?P<importa>^[ \t]*(?:import\s+[\w.]+[ \t\r]*(?:;|\bas\b|$)|from\s+[\w.]+\s+import\b|#include\s*[<\"]))|"
    r"(?P<freccia>\)\s*=>)|"
    r"(?P<sql>\bSELECT\b[^\n]{1,200}\bFROM\b)|"
    r"(?P<errore>\b[A-Z]\w+(?:Error|Exception)\b)|"
    r"(?P<apre_graffa>\{[ \t\r]*$)|(?P<chiude_graffa>^[ \t]*\}|\}[ \t\r]*$)", re.MULTILINE)
_RE_RICERCA = re.compile(
    r"\b(cerca|oggi|adesso|stasera|domani|ieri|ultim[eio]|notizi[ae]|attual[ei]|prezz[oi]|quanto costa|"
    r"meteo|previsioni|chi ha vinto|classifica|orari|quando esce|in tempo reale|"
    r"quotazion[ei]|borsa|2025|2026|2027|aggiornat[oi])\b", re.IGNORECASE)
# Parole che chiedono DAVVERO di ragionare (contano 1 ciascuna, al massimo 2) e parole comuni che lo fanno solo
# insieme ad altro (mezzo punto ciascuna, al massimo 1). Prima «perche'» + «consigli» bastavano per il modello piu'
# forte al massimo dello sforzo: «ho 30 anni, mi consigli una palestra?» costava come un problema di logica.
_RE_RAGIONAMENTO = re.compile(
    r"\b(analizza\w*|confronta\w*|pro e contro|vantaggi e svantaggi|spiega\w* (?:a fondo|nel dettaglio)|dimostra\w*|"
    r"progetta\w*|pianifica\w*|strategia|ragiona\w*|pensaci|riflett\w+|calcola\w*|probabilit\w+|logic\w+|"
    r"indovinell\w|trabocchett\w|rompicap\w|enigm\w|tranell\w|ottimizz\w+|cosa succede se|prevedi|ipotesi)\b",
    re.IGNORECASE)
_RE_RAGIONAMENTO_LIEVE = re.compile(
    r"\b(consigli\w*|conviene|valuta|valutare|decid\w+|decisione|spiega\w* (?:bene|perch[eé])|perch[eé]|come mai|"
    r"quanto (?:fa|viene|serve)|problema|risolv\w+|migliore|peggiore|differenza tra|stima\w*)\b", re.IGNORECASE)
_RE_SALUTO = re.compile(
    r"^\s*(ciao|ehi|hey|salve|buongiorno|buonasera|buonanotte|grazie|ok|okay|va bene|perfetto|si|s[iì]|no|"
    r"come stai|chi sei|tutto bene)\b[\s!?.]*$", re.IGNORECASE)
_RE_NUMERI = re.compile(r"(?<!\d)\d+(?:[.,]\d+)?\s*(?:[-+*/^x×%]|euro|€|anni|mesi|km|kg)", re.IGNORECASE)
# Quantita' anche scritte a parole («mezzo mattone», «il doppio», «la meta'»). «Un/uno/una» no: sono articoli;
# «sei» nemmeno: e' quasi sempre il verbo.
_RE_QUANTITA = re.compile(
    r"\d+(?:[.,]\d+)*|\b(?:due|tre|quattro|cinque|sette|otto|nove|dieci|venti|trenta|cento|mille|"
    r"mezz[oa]|doppio|triplo|met[aà])\b", re.IGNORECASE)
# Domande che chiedono di arrivare a un numero, un'ora o un giorno: con piu' dati in mezzo sono un conto da impostare.
_RE_CHIEDE_NUMERO = re.compile(
    r"\b(?:quant[ieoa]|in quanti|a che ora|che ora|che giorno|che angolo|quanto (?:pesa|costa|tempo|ci mett\w+))\b",
    re.IGNORECASE)


@dataclass
class Valutazione:
    categoria: str          # chiacchiera / fatto / ricerca / ragionamento / codice
    difficolta: int         # 0 banale, 1 normale, 2 serve ragionare, 3 serve ragionare a fondo
    motivi: list[str] = field(default_factory=list)
    punti: float = 0        # gli indizi contati: tra le difficili distingue le piu' dure

    @property
    def durissima(self) -> bool:
        """Tra le domande da 3, quelle con piu' indizi: con Plus e Pro solo queste valgono il modello piu' forte (Max: tutte)."""
        return self.difficolta >= 3 and self.punti >= 5

    @property
    def profonda(self) -> bool:
        return self.difficolta >= 2


# «API» solo in maiuscolo: in italiano «api» sono anche quelle del miele.
_RE_API = re.compile(r"\bAPI\b")


def _e_codice(testo: str) -> bool:
    """Vero con almeno due indizi diversi che si parla di codice: due parole da programmatore, due forme da codice
    incollato, oppure la richiesta di scrivere o correggere accanto a un indizio certo. (Il blocco con i tre apici
    lo guarda valuta(), su tutto il messaggio.)"""
    parole = _RE_LINK.sub(" ", testo)
    # I primi 5 caratteri: «funzione» e «funzioni» sono lo stesso indizio, «java» e «javascript» due.
    certi = {m.group(0).lower()[:5] for m in _RE_CODICE_CERTO.finditer(parole)}
    if _RE_API.search(parole):
        certi.add("api")
    indizi = len(certi) + len({m.group(0).lower()[:5] for m in _RE_CODICE_FORSE.finditer(parole)})
    if indizi >= 2 or _RE_CHIEDE_CODICE.search(parole):
        return True
    forme = {m.lastgroup for m in _RE_SINTASSI.finditer(testo)}
    if indizi + len(forme) >= 2:
        return True
    return bool((certi or forme) and _RE_FARE_CODICE.search(testo))


# Un conto solo, gia' scritto per intero («quanto fa il 17,5% di 2389,40 euro?», «2+2*2?», «calcola 15 per 37»): lo fa
# la calcolatrice col modello veloce. Prima prendeva voto 2 (per chi paga partiva il modello forte col metodo
# profondo) oppure, se cortissimo, passava per un saluto. Si riconosce togliendo numeri, operatori e le poche parole
# che servono a dirlo: se resta al massimo una parola («IVA», «sconto») non c'e' un racconto da capire. Con un
# racconto («ho 3 mele, ne mangio 2…») e' un conto da impostare, e li' si ragiona come prima.
_RE_OPERATORE = re.compile(
    r"[-+*/^×÷√%=]|(?<=\d)\s*[x:]\s*(?=\d)|\b(?:pi[uù]|meno|per|diviso|fratto|volte|percento|radice|quadrato|cubo|"
    r"elevato|met[aà]|doppio|triplo)\b", re.IGNORECASE)
_RE_PAROLE_DI_CONTO = re.compile(
    r"\b(?:quant[oie]?|fa|fanno|sono|viene|vale|calcol\w+|risultato|uguale|mi|me|puoi|sai|dimmi|dirmi|dire|favore|grazie|"
    r"il|lo|la|gli|le|un|uno|una|di|del|dello|della|dell|dei|degli|delle|al|allo|alla|alle|in|su|sul|da|con|ed|tra|fra|"
    r"pi[uù]|meno|per|diviso|fratto|volte|moltiplicato|sommato|euro|percento|cento|radice|quadrata|cubica|quadrato|"
    r"cubo|elevato|potenza|somma|prodotto|differenza|met[aà]|doppio|triplo|"
    r"due|tre|quattro|cinque|sei|sette|otto|nove|dieci|venti|trenta|quaranta|cinquanta|mille|mila|milion[ei])\b",
    re.IGNORECASE)
# Un'ora («alle 9:30») non e' una divisione.
_RE_ORA = re.compile(r"(?<![\d:])(?:[01]?\d|2[0-3]):[0-5]\d(?![\d:])")
# Cifre e operatori: un messaggio cortissimo cosi' («2+2*2?», «7 x 8», «15% di 80?») e' un conto, non un saluto.
# Il trattino e la barra da soli no: «3-4 giorni», «2-1», «12/05» sono risposte al volo, come «al 100%».
_RE_CIFRE_E_OPERATORI = re.compile(
    r"\d\s*(?:[+*^×÷]|x(?=\s*\d))\s*[\d(]|√\s*\d|\d\s*%\s*[a-zà-ù']{1,6}\s*\d", re.IGNORECASE)
# Oltre questa lunghezza si guardano solo l'inizio e la fine, dove sta la richiesta: un testo enorme incollato nella
# casella non deve tenere fermo il server (lo smistamento gira sul ciclo principale, piu' volte per messaggio).
_MAX_ESAME = 12_000


def _conto_singolo(testo: str) -> bool:
    if len(testo) > 120:
        return False
    testo = _RE_ORA.sub(" ", testo)
    if not _RE_QUANTITA.search(testo) or not _RE_OPERATORE.search(testo):
        return False
    resto = _RE_PAROLE_DI_CONTO.sub(" ", testo.replace("'", " ").replace("’", " "))
    # «Dimostra che 1+1=2» o un indovinello non sono un conto da calcolatrice, anche se sono corti.
    return len(re.findall(r"[^\W\d_]{2,}", resto)) <= 1 and not _RE_RAGIONAMENTO.search(resto)


# Pro e Max ragionano a fondo piu' spesso (21/12/2026): i casi di confine, che con Plus restano al modello veloce,
# per loro passano al ragionamento profondo. Si paga coi crediti come sempre (costo vero di ogni risposta), quindi il
# piano non puo' andare in perdita: cambia solo quanto della loro scorta usano per rispondere meglio.
SOGLIA_PROFONDA = 2
SOGLIA_PIANO = {"pro": 1.5, "max": 1}


def _soglia_profonda() -> float:
    """Da quanti punti una domanda e' «da ragionare a fondo» per chi sta scrivendo adesso. Fuori da una risposta (test,
    banco, lavori interni) o per chi non ha crediti per il modello forte: la soglia di sempre."""
    from . import crediti  # qui dentro: crediti non dipende da questo file
    chi = crediti._UTENTE.get()
    if not chi or not chi.get("claude") or chi.get("interno") or chi.get("non_pagante"):
        return SOGLIA_PROFONDA
    return SOGLIA_PIANO.get(chi.get("piano") or "", SOGLIA_PROFONDA)


def valuta(messaggio: str) -> Valutazione:
    """Smistamento istantaneo. Non chiede niente a nessun modello: guarda la forma della domanda
    (quante richieste contiene, parole che indicano un ragionamento, numeri da far tornare) e
    decide quanta cura serve. Sbagliare per eccesso costa attesa (e crediti, a chi paga), per difetto
    una risposta superficiale: nel dubbio tra 1 e 2 si sceglie 2 solo se ci sono almeno due indizi."""
    testo = (messaggio or "").strip()
    # Sotto i 12 caratteri e' quasi sempre una chiacchiera («e poi?»), ma non con cifre e operatori: «2+2*2?» e' una
    # domanda vera (prima passava per un saluto e restava senza pensiero, cioe' con la risposta d'istinto).
    if not testo or _RE_SALUTO.match(testo) or (len(testo) < 12 and not _RE_CIFRE_E_OPERATORI.search(testo)):
        return Valutazione(CHIACCHIERA, 0, ["saluto o messaggio brevissimo"])
    blocco_di_codice = "```" in testo
    if len(testo) > _MAX_ESAME:
        testo = testo[:_MAX_ESAME * 2 // 3] + "\n" + testo[-(_MAX_ESAME // 3):]
    codice = blocco_di_codice or _e_codice(testo)
    if not codice and _conto_singolo(testo):
        return Valutazione(FATTO, 1, ["conto singolo: basta la calcolatrice"])
    motivi: list[str] = []
    punti = 0
    ricerca = bool(_RE_RICERCA.search(testo))
    ragiona = len(_RE_RAGIONAMENTO.findall(testo))
    lievi = len(_RE_RAGIONAMENTO_LIEVE.findall(testo))
    domande = testo.count("?")
    elenchi = len(re.findall(r"(?m)^[ \t]*(?:[-*•]|\d+[.)])\s", testo))
    if ragiona or lievi:
        punti += min(ragiona, 2) + min(lievi * 0.5, 1)
        motivi.append("chiede di ragionare/decidere")
    if domande >= 2 or elenchi >= 3:
        punti += 1
        motivi.append("piu' richieste insieme")
    if codice and len(testo) > 100 and re.search(r"\b(scrivi|crea|implementa|genera|costruisci|sistema|correggi|"
                                                 r"perch[eé] non funziona|errore)\b", testo, re.IGNORECASE):
        punti += 1
        motivi.append("codice da scrivere o correggere")
    # La lunghezza da sola non e' difficolta': una mail incollata con «dimmi in due righe cosa vuole» e' lunga e ha
    # dei numeri dentro, ma non chiede di ragionare (prima prendeva voto 2 e, per chi paga, il modello forte). Vale
    # un punto solo se c'e' gia' un punto pieno per quello che viene chiesto: ragionare, piu' richieste, codice.
    if len(testo) > 280 and punti >= 1:
        punti += 1
        motivi.append("richiesta lunga")
    quantita = len(_RE_QUANTITA.findall(testo))
    if _RE_NUMERI.search(testo) or quantita >= 2:
        punti += 1
        motivi.append("numeri da far tornare")
        if quantita >= 2 and _RE_CHIEDE_NUMERO.search(testo):
            # «Ho 3 mele, ne mangio 2…: quante ne ho?» sembra facile ed e' proprio dove si sbaglia di getto.
            punti += 1
            motivi.append("conto da impostare")
    difficolta = 1 if punti < _soglia_profonda() else (2 if punti < 4 else 3)
    if codice:
        categoria = CODICE
    elif difficolta >= 2:
        categoria = RAGIONAMENTO
    elif ricerca:
        categoria = RICERCA
    else:
        categoria = FATTO
    return Valutazione(categoria, difficolta, motivi, punti)


# --- 1a. Fatti certi: le cose che i modelli sbagliano per come sono fatti e un programma no ---------
# Un modello legge le parole a pezzi (token), non lettera per lettera: «quante r in ferrari?» lo fa
# sbagliare anche quando e' bravo. Il conto lo fa l'app, esatto e istantaneo, e glielo passa.
_LETTERA = r"[«\"'“‘]?([a-zà-ÿ])[»\"'”’]?"
_PAROLA = r"[«\"'“‘]?(?!(?:frase|testo|parola|parole|seguente)\b(?: seguente| che)?(?: \w{1,9})? ?[:«\"“])([a-zà-ÿ]{2,40})[»\"'”’]?"
_RE_CONTA_LETTERA = re.compile(
    rf"\bquant[ei]\s+(?:volte\s+(?:compare|c'?\s*[eè]|appare|si\s+trova)\s+)?(?:(?:la\s+)?letter[ae]\s+)?{_LETTERA}"
    rf"(?:\s+(?:ha|contiene)\s+la\s+parola\s+|(?:\s+(?:ci\s+sono|compaiono|ha|contiene|ci\s+stanno|appaiono|trovi))?\s+(?:in|nella\s+parola|ne(?:l|lla)|dentro)\s+)"
    rf"(?:(?:la\s+)?parola\s+)?{_PAROLA}", re.IGNORECASE)
_RE_CONTA_LETTERA_2 = re.compile(
    rf"\b(?:la\s+)?parola\s+{_PAROLA}\s*+,?\s*+quant[ei]\s+(?:volte\s+)?(?:(?:la\s+)?letter[ae]\s+)?{_LETTERA}\b",
    re.IGNORECASE)
_RE_LUNGHEZZA = re.compile(rf"\bda\s+quante\s+lettere\s+(?:e'|è|e)\s+(?:fatta|composta)\s+(?:la\s+parola\s+)?{_PAROLA}|"
                           rf"\bquante\s+lettere\s+(?:ha|ci\s+sono\s+in|contiene)\s+(?:la\s+parola\s+)?{_PAROLA}",
                           re.IGNORECASE)


def fatti_certi(messaggio: str, adesso: datetime | None = None) -> str:
    """Note per il modello con i conti gia' fatti: sulle lettere di una parola e con date e ore (tempo.py), dove un'AI a mente
    sbaglia. "" se la domanda non ne chiede. adesso: nel fuso dell'utente."""
    testo = messaggio or ""
    note: list[str] = []
    for m in _RE_CONTA_LETTERA.finditer(testo):
        lettera, parola = m.group(1).lower(), m.group(2)
        note.append(f"nella parola «{parola}» la lettera «{lettera}» compare {parola.lower().count(lettera)} volte "
                    f"(lettera per lettera: {'-'.join(parola.lower())})")
    for m in _RE_CONTA_LETTERA_2.finditer(testo):
        parola, lettera = m.group(1), m.group(2).lower()
        note.append(f"nella parola «{parola}» la lettera «{lettera}» compare {parola.lower().count(lettera)} volte "
                    f"(lettera per lettera: {'-'.join(parola.lower())})")
    for m in _RE_LUNGHEZZA.finditer(testo):
        parola = m.group(1) or m.group(2)
        note.append(f"la parola «{parola}» ha {len(parola)} lettere ({'-'.join(parola.lower())})")
    fuori = ""
    if note:
        fuori = ("\n\n[Nota dell'app, conto esatto fatto da un programma: " + "; ".join(dict.fromkeys(note))
                 + ". Usa questo numero, non ricontare a mente.]")
    if conti := conti_detti.fatti(testo):
        fuori += "\n\n[Nota dell'app, conti esatti fatti da un programma: " + "; ".join(conti) + ". Se servono alla risposta usa questi numeri, non rifarli a mente.]"
    sua = date_piccole.gravidanza(testo, (adesso or datetime.now()).date()) or date_piccole.volo(testo) or date_piccole.scadenze_e_orari(testo, adesso or datetime.now())   # li' la data detta e' passata, e l'ora e' quella di un altro posto
    if con_date := [] if conti_comuni.ore_fra_giorni(testo) else [sua] if sua else tempo.fatti(testo, adesso or datetime.now()) or (tempo.fatti(pronte.pulita(testo), adesso or datetime.now()) if len(testo) <= 220 else []):
        fuori += ("\n\n[Nota dell'app, conti esatti con date e ore fatti da un programma: " + "; ".join(con_date)
                  + ". Usa questi, non rifarli a mente. Se l'utente intendeva un altro giorno o un'altra ora, rifalli con calcola.]")
    elif a_meta := tempo.giorni_a_meta(testo, adesso or datetime.now()):
        suo = re.search(r"(?i)\b(?:riassu|corregg|traduc|accorcia)", testo)  # il testo c'e' gia': «dal 3 al 28» non diventa «da domenica 3» (24/12/2026)
        fuori += ("\n\n[Nota dell'app, i giorni detti a metà: " + "; ".join(a_meta) + ". Scegli dal senso se è quello che viene o quello passato. Nel testo lascia i "
                  "giorni come li ha detti l'utente" + (", senza aggiungere mese, anno o giorno della settimana.]" if suo else
                                                        ": mese, anno o giorno della settimana aggiungili solo se servono, e allora questi.]"))
    return fuori


METODO_PROFONDO = """

QUESTA DOMANDA RICHIEDE RAGIONAMENTO (deciso dall'app). Metodo:
1. Prima di scrivere chiarisci a te stesso cosa vuole davvero l'utente e cosa serve per rispondere
   bene (dati, conti, verifiche). Se la domanda ha piu' parti, rispondi a TUTTE.
2. Tutto cio' che e' un fatto verificabile (cifre, date, prezzi, notizie, specifiche) controllalo con
   gli strumenti invece di andare a memoria; ogni conto con calcola. I conti che non dipendono l'uno
   dall'altro chiedili tutti insieme nello stesso passo (piu' chiamate in una volta): si fa prima.
3. Ragiona per passi e controlla ogni passaggio. Considera almeno un'alternativa o un'obiezione
   prima di concludere: se cambia la risposta, dillo.
4. Distingui cio' che sai per certo da cio' che e' una stima; sii onesto sui limiti.
5. Chiudi con una conclusione chiara e pratica (cosa fare, qual e' la risposta), non solo un elenco.
6. Se sembra un indovinello o una domanda a trabocchetto, diffida della risposta che viene d'istinto:
   rileggi ogni parola della domanda e controlla che la conclusione torni davvero con tutti i dati."""


# ---------------------------------------------------------------- 1b. «ci penso»
# Le regole qui sopra non vedono tutto: «ci vado a piedi o in macchina?» non ha parole da ragionamento ma
# va pensata. Allora sul ramo veloce (che risponde di getto) e' il modello stesso a dirlo: se la domanda e'
# insidiosa scrive solo il segnale e Jack ricomincia col pensiero acceso. Sulle domande facili non costa niente:
# il modello risponde e basta; su quelle insidiose costa solo le prime parole del modello veloce.

SEGNALE_PENSA = "[CI PENSO]"

ISTRUZIONE_SEGNALE = f"""

PRIMA DI RISPONDERE (regola dell'app): ora rispondi di getto, senza ragionare prima. Se la domanda e' un
indovinello o a trabocchetto, un problema di logica, un conto da impostare (anche con i numeri scritti a
parole), una domanda pratica in cui la risposta che viene d'istinto potrebbe essere sbagliata (un dettaglio
che cambia tutto), o una decisione importante da pesare (soldi, salute, lavoro, casa), NON rispondere:
scrivi soltanto {SEGNALE_PENSA} e nient'altro, e l'app ti fara' ragionare con calma. Per tutto il resto
rispondi normalmente, senza segnale: saluti e chiacchiere, fatti semplici, traduzioni, testi da scrivere,
idee, consigli e ricette, riassunti, spiegazioni, ricerche."""

_CORNICE = " \t\r\n*_`>\"'«"


def e_segnale(testo: str | None) -> bool:
    """Vero se la risposta e' il segnale «ci penso» (anche se il modello lo mette in grassetto)."""
    if not testo:
        return False
    # A volte il modello toglie le quadre («**CI PENSO**.»): e' lo stesso segnale, non una risposta da mostrare.
    return (testo.lstrip(_CORNICE).upper().startswith(SEGNALE_PENSA)
            or testo.strip(_CORNICE + "[].!…").upper() == SEGNALE_PENSA.strip("[]"))


def forse_segnale(testo: str) -> bool:
    """Vero finche' l'inizio di una risposta in arrivo potrebbe ancora essere il segnale: intanto non si
    mostra niente, cosi' l'utente non vede mai comparire e sparire «[CI PENSO]»."""
    inizio = testo.lstrip(_CORNICE).upper()
    nudo = SEGNALE_PENSA.strip("[]")
    return (SEGNALE_PENSA.startswith(inizio[: len(SEGNALE_PENSA)])
            or nudo.startswith(inizio.lstrip("[")[: len(nudo)]))

# ---------------------------------------------------------------- 2. quaderno di lavoro

_RE_FALLITO = re.compile(
    r"^\s*(ERRORE|Errore|Error|Non sono riuscit|Non riesco|Non ho potuto|Non è stato possibile|Impossibile|"
    r"Nessun risultato|Non ho trovato|Pagina non (?:trovata|disponibile)|Timeout|Questa funzione è disattivata|"
    r"Espressione non valida|Luogo non trovato|Simbolo non trovato|NON ESEGUITO|"
    # Risposte che vogliono dire «non fatto» anche se il servizio ha risposto (21/12/2026): prima contavano come riuscite
    # e coprivano «ho mandato», «ho salvato» detti da Jack («PC1 e' spento», «Non trovo il PC», la pausa sul PC...).
    # Col nome del computer davanti («PC1: NON FATTO: fra i programmi che partono da soli non c'e' «Teams»») passava per riuscito, e «Fatto» pure (25/12/2026).
    r"[^\n:]{1,40}: (?:NON (?:FATTO|CAMBIATO|SCRITTO|RIUSCIT[OAIE]|MANDATO|STAMPATO|RINOMINATO|SPOSTAT[OI]|BUTTATI|CREAT[OA]|AGGIUNT[OA]|SOSTITUITO|FINITO)|Niente di fatto|Errore)\b|"
    # Le fermate dell'app: senza queste «NON SCELTO» dentro una fila contava come riuscito, e il gesto dopo premeva «Prenota»; e dopo «NON RINOMINATO» si poteva dire «rinominati» (26/12/2026).
    # «NON SPOSTATI: l'utente ha chiesto solo quelli gia' scaduti» passava per uno spostamento fatto (28/12/2026)
    r"NON (?:RINOMINATO|SPOSTAT[OI]|BUTTATI|CREAT[OA]|AGGIUNT[OA]|SCELTO|SOSTITUITO|INCOLLATO|FINITO|SALVAT[OA])\b|"   # «NON SALVATO ANCORA: manca la spunta», e quella scheda contava come registrata (27/12/2026)
    r"SENZA EFFETTO|FERMO AL GESTO|FERMATO|BLOCCATO|NON ACCETTATO|NON HO CAMBIATO PAGINA|NON CLICCATO|(?:INVIO )?NON PREMUTO|Quello è un campo password|NON MANDATO|NON CARICATO|NON CHIUSO|NON APERTO|NON SCRITTO|NON CERCATO|NON HO CHIUSO NIENTE|NON CAMBIATO|NON DISEGNATO|NON CONFERMATO|NON RIFATT[OA]|NON RIUSCIT[OAIE]|PAUSA:|Non trovo|Non l'ho trovat|Non fatto|Non registrato|"
    r"Nessun[ao]? (?:foto|disegno|immagine|video|mano)\b|La memoria [eè]'? piena|Codice di uscita [1-9-]|"
    r"\S+ e' spent|\(nessun risultato|Strumento non disponibile|Strumento sconosciuto|"
    # Il PC non si puo' usare (collegamento_pc, ai_router._pc_scelto), anche con un nome di piu' parole («PC ufficio»).
    r"[^\n:]{1,30} e' (?:spento(?: o senza Jack|: si puo')|scollegato per ora)|Per sicurezza [^\n:]{1,30} va ricollegato|"
    r"L'utente (?:non ha PC|ha piu' PC accesi)|"
    # Le frasi di ai_router._strumento_mancante (strumento spento o che qui non c'e'): dal 21/12 non dicevano piu'
    # «disattivata» e contavano come riuscite.
    r"Questa funzione (?:e'|è) spenta|Questa funzione adesso non|Questo strumento c'(?:e'|è) solo|"
    r"Questo strumento non c'(?:e'|è)|L'utente non ha collegato|La squadra qui non c'(?:e'|è))", re.IGNORECASE)
_RE_FALLITO_DENTRO = re.compile(r"\b(traceback|exception|timed out|http (?:4|5)\d\d|status(?: code)? (?:4|5)\d\d|"
                                r"non valid[oa]|non riuscit[oa]|fallit[oa]|non disponibile)\b", re.IGNORECASE)
# Strumenti che «elencano»: «nessun promemoria» e' una risposta, non un problema da risolvere.
# Non quelli che scrivono (ricorda_informazione, dimentica_informazione, elimina_promemoria): «Non ho trovato quel
# promemoria» o «La memoria e' piena» sono azioni non fatte, non risposte (21/12/2026).
_SOLO_INFORMATIVI = {"piano", "elenca_promemoria", "elenca_informazioni_salvate", "lavori_in_sottofondo", "data_ora"}
# Un controllo di Jack che dice gia' lui che cosa fare («quelli che mancano chiediglieli»): la guida qui sotto, col suo «non arrenderti», lo spingerebbe da un'altra parte.
_DICE_CHE_FARE = re.compile(r"\s*NON (?:ACCETTATO|HO CAMBIATO PAGINA|SCRITTO|CAMBIATO|CERCATO|PREMUTO|FATTO|RIFATT[OA]|CLICCATO|CONFERMATO|MANDATO|DISEGNATO|SALVATO)\b")


def dice_che_fare(risultato) -> bool:
    return bool(_DICE_CHE_FARE.match(str(risultato or "")))


NON_RIPETERE = ("NON ESEGUITO: hai gia' provato esattamente questa azione con gli stessi dati ed e' fallita. "
                "Ripeterla non cambia l'esito: cambia strategia (altri termini, altra fonte, altro strumento, "
                "altro percorso o approccio) oppure, se davvero non c'e' modo, spiega all'utente il problema.")

GUIDA_PROBLEMA = """PROBLEMA (nota automatica dell'app, non dell'utente): {cosa}
Non arrenderti e non inventare. Ragiona come un esperto:
1. Perche' e' fallito? (dati sbagliati, percorso/nome errato, sito che blocca, servizio giu', approccio sbagliato)
2. Qual e' la prossima mossa piu' sensata? (correggi l'input, prova un'altra fonte o un altro strumento,
   aggira l'ostacolo, scomponi il problema in pezzi piu' piccoli)
3. Falla subito. Solo se hai esaurito le strade sensate, spiega all'utente cosa non va e cosa puo' fare lui."""

MAX_RIGHE_QUADERNO = 14


def _breve(testo: str, n: int = 90) -> str:
    testo = " ".join(str(testo).split())
    return testo if len(testo) <= n else testo[: n - 1] + "…"


def _firma(nome: str, argomenti: dict) -> str:
    try:
        testo = json.dumps(argomenti, sort_keys=True, ensure_ascii=False)
    except (TypeError, ValueError):
        testo = str(argomenti)
    # Tutto il testo, non i primi 400 caratteri: due modifiche diverse sembravano identiche (il «nuovo» lungo
    # copriva percorso e «vecchio») e Jack rifiutava la correzione giusta. L'impronta tiene poco posto.
    return nome + ":" + hashlib.sha1(testo.encode("utf-8", "replace")).hexdigest()


def fallito(nome: str, risultato: str) -> str:
    """Se il risultato di uno strumento e' un fallimento ritorna il motivo in breve, altrimenti ''."""
    testo = (risultato or "").strip()
    if nome in ("ricerca_web", "ricerca_approfondita"):   # sopra i risultati ci possono essere i link ai negozi, e un «Errore: i motori non rispondono» passava per una ricerca riuscita (30/12/2026)
        from . import negozi   # solo qui: si appoggia a mezzo programma
        testo = negozi.del_web(testo).strip()
    if not testo:
        return "nessun risultato"
    if nome in _SOLO_INFORMATIVI:
        return ""
    if _RE_FALLITO.match(testo):
        return _breve(testo, 160)
    # Senza il testo tra virgolette: «Recupero esame fallito» o "bonifico non riuscito" sono parole dell'utente
    # dentro un evento o un promemoria creati davvero, non un errore (21/12/2026).
    senza_citazioni = re.sub(r"«[^»]*»|\"[^\"]*\"|“[^”]*”", " ", testo)
    if len(testo) < 300 and _RE_FALLITO_DENTRO.search(senza_citazioni):
        return _breve(testo, 160)
    return ""


@dataclass
class Quaderno:
    obiettivo: str
    passi: list[tuple[str, bool, str]] = field(default_factory=list)  # (descrizione, riuscito, dettaglio)
    falliti: set[str] = field(default_factory=set)
    rimandati: set[str] = field(default_factory=set)
    a_vuoto: dict[str, int] = field(default_factory=dict)   # gesti andati a vuoto, e quante volte: valgono finche' lo schermo resta quello
    volte: dict[str, int] = field(default_factory=dict)     # quante volte in tutto e' fallito lo stesso gesto
    errori_di_fila: int = 0
    rinforzato: bool = False

    def gia_fallito(self, nome: str, argomenti: dict) -> bool:
        firma = _firma(nome, argomenti)  # un clic a vuoto si puo' riprovare una volta (il programma era occupato), non all'infinito
        return firma in self.falliti or self.a_vuoto.get(firma, 0) >= 2

    # Dopo una modifica riuscita ai file lo stesso comando puo' dare un esito diverso (si corregge e si riprova):
    # i fallimenti ricordati non valgono piu'.
    _CAMBIANO = {"scrivi_file", "modifica_file", "elimina_file", "ripristina_file", "scrivi_file_progetto",
                 "modifica_file_progetto", "elimina_file_progetto", "crea_file", "pc_file_cambia", "pc_foglio"}
    # I comandi: un codice di uscita diverso da 0, un tempo scaduto o il PC che non risponde sono un risultato
    # (o un intoppo di rete), non un tentativo sbagliato da non rifare.
    _COMANDI = {"esegui_comando", "pc_comando"}
    # «Non l'ho riscritto: il file e' cambiato, guardalo»: guardato il file, la stessa identica chiamata e' giusta.
    # Lo stesso sullo schermo: «Non ho toccato niente: davanti c'e' un'altra finestra», con l'elenco nuovo.
    # «NON SCRITTO ANCORA: quel foglio non l'avevi letto, l'ho aperto io»: coi numeri davanti la stessa chiamata puo' essere quella giusta, e veniva respinta come gia' fallita (1/1/2027).
    # Le fermate che valgono una volta sola («NON CREATO: le ore non tornano», «NON RINOMINATO ANCORA»): la stessa chiamata, ripetuta, puo' essere quella giusta. Alla terza basta.
    _DA_RIVEDERE = re.compile(r"NON (?:SCRITTO ANCORA|RINOMINATO|SPOSTATO|CREAT[OA]|AGGIUNTO|SCELTO|SALVATO)\b|NON CAMBIATO ANCORA\b|NON CAMBIATO: quest[ae] rig(?:a c'e'|he ci sono) gia' nel foglio|NON PREMUTO: (?:prima controlla\.|da quando questa pagina)|NON HO CAMBIATO PAGINA: prima salva\.|NON ACCETTATO: |Errore: (Non l'ho (riscritto|scritto|eliminato)\b|(non ho potuto cliccare il campo [^\n]*?: )?"
                              r"Non ho toccato niente\b)")
    _MUOVONO = {"pc_clicca", "pc_clicca_elemento", "pc_scrivi_testo", "pc_premi_tasti", "pc_scorri", "pc_trascina", "pc_apri",
                "pc_finestre", "pc_chiudi", "pc_messaggio", "pc_finestra_usa", "pc_browser_apri", "pc_browser_clicca", "pc_browser_scrivi",
                "pc_browser_tasti", "pc_browser_scorri", "pc_browser_chiudi", "pc_browser_copia", "pc_browser_incolla"}
    _INTERI = ("a", "cc", "destinatari", "dove", "cosa", "quando", "inizio", "scadenza")
    # Il mouse serve a un'altra chat, o ce l'ha in mano l'utente: passa da solo, la stessa chiamata dopo e' giusta.
    _PASSA_DA_SOLO = re.compile(r"Errore: [^\n]*(altro lavoro di Jack|L'utente sta usando il PC)")
    # Chi dice «rifai questa stessa chiamata: questa volta parte», e chi ferma una volta sola per come e' scritta una cosa: rifatta uguale trovava «hai gia' provato esattamente questa azione»,
    # e il promemoria delle 17 non nasceva mai (26/12/2026). Le altre fermate restano ferme: chi ripete uguale di solito sta girando a vuoto.
    _INVITA = re.compile(r"\b(?:rifai|ripeti|rimanda) (?:questa|la) stessa (?:identica )?(?:chiamata|azione)(?! (?:con|co[il]|ma|senza|usando)\b)|\b(?:richiamala|rimandala|rifalla|ripetila) uguale\b|^NON FATTO: mentre lo diceva l'utente si e' corretto|"
                         r"^NON SCRITTO: (?:nel testo hai lasciato «|«[^\n]{1,400}» (?:racconta una cosa che l'utente ha detto solo a te|dice agli altri una cosa che negli appunti))")

    def registra(self, nome: str, argomenti: dict, risultato: str, errore_extra: str = "") -> str:
        """Ritorna il motivo del fallimento ('' se il passo e' andato bene)."""
        if nome == "piano":
            return ""
        motivo = errore_extra or fallito(nome, risultato)
        if nome in ("pc_passi", "pc_ognuno"):  # ogni gesto della fila e' gia' qui, col suo nome (passi_pc.py)
            if motivo:
                firma = _firma(nome, argomenti)
                self.volte[firma] = self.volte.get(firma, 0) + 1
                if self.volte[firma] >= 2:  # la stessa fila, ferma due volte: rifarebbe da capo anche i gesti riusciti
                    self.falliti.add(firma)
            return motivo
        coppie = list(argomenti.items())[:2] if argomenti else []
        # Cosa fa davvero uno strumento con piu' azioni (_nome_del_passo), e a chi, che cosa e quando (quale_fatto): questi si scrivono interi.
        for chiave in ("azione", "solo_bozza", "ripeti", "porta_davanti", "affianca", "metti", *self._INTERI):
            if argomenti and argomenti.get(chiave) and chiave not in dict(coppie):
                coppie.append((chiave, argomenti[chiave]))
        dettaglio = ", ".join(f"{k}={_breve(v, 200 if k in self._INTERI else 40)}" for k, v in coppie)
        descr = f"{nome}({dettaglio})"
        if motivo and (risultato or "").startswith("NON PREMUTO: e' gia' fatto."):   # gia_concluso: non e' un gesto andato male, e in una fila di righe lo stesso pulsante serve a quella dopo
            self.passi.append((descr, False, motivo))
            return motivo
        if motivo and (self._DA_RIVEDERE.match(risultato or "") or self._INVITA.search((risultato or "")[:4000])) and _firma(nome, argomenti) not in self.rimandati:
            self.rimandati.add(_firma(nome, argomenti))
        elif motivo and (risultato or "").startswith("SENZA EFFETTO"):
            self.a_vuoto[_firma(nome, argomenti)] = self.a_vuoto.get(_firma(nome, argomenti), 0) + 1
        elif motivo and nome in self._MUOVONO and not self._PASSA_DA_SOLO.match(risultato or ""):
            # «E' coperto da un avviso», «e' spento»: identico non si rifa' adesso, ma tolto l'avviso e' proprio quello giusto. Al
            # terzo identico pero' basta: se no due gesti che si alternano girerebbero senza fine.
            firma = _firma(nome, argomenti)
            self.a_vuoto[firma] = 2
            self.volte[firma] = self.volte.get(firma, 0) + 1
            if self.volte[firma] >= 3:
                self.falliti.add(firma)
        elif motivo and nome not in self._COMANDI and not self._PASSA_DA_SOLO.match(risultato or ""):
            self.falliti.add(_firma(nome, argomenti))
        elif not motivo and nome in self._CAMBIANO:
            self.falliti.clear()
        if not motivo and nome in self._MUOVONO:
            self.a_vuoto.clear()  # lo schermo adesso e' un altro: lo stesso clic puo' essere giusto
        if motivo:
            self.errori_di_fila += 1
            self.passi.append((descr, False, motivo))
        else:
            self.errori_di_fila = 0
            self.passi.append((descr, True, _breve(risultato, 70)))
        return motivo

    def serve_promemoria(self) -> bool:
        """Il riassunto si mostra solo quando aiuta: lavori di almeno 3 passi o dopo un problema. Un controllo che ha appena detto che cosa fare resta l'ultima parola."""
        return len(self.passi) >= 3 or any(not ok and not dice_che_fare(motivo) for _d, ok, motivo in self.passi)

    def riassunto(self, saputo: str = "") -> str:
        righe = [f"QUADERNO DI LAVORO (nota automatica dell'app: tienilo a mente, non citarlo all'utente).",
                 f"Obiettivo: {_breve(self.obiettivo, 300)}"]
        visibili = self.passi[-MAX_RIGHE_QUADERNO:]
        if len(self.passi) > len(visibili):
            righe.append(f"(+{len(self.passi) - len(visibili)} passi precedenti)")
        for descr, ok, det in visibili:
            righe.append(f"{'✓' if ok else '✗'} {descr} → {det}")
        falliti = sum(1 for _d, ok, _x in self.passi if not ok)
        if falliti:
            righe.append(f"Tentativi falliti finora: {falliti}. Non ripetere quelli identici, se non e' l'errore stesso a dirlo.")
        if saputo:
            righe.append(saputo)
        # Un'AI piccola rispondeva a questa nota riscrivendosi il quaderno prima di ogni gesto: dagli 8 ai 40 secondi ogni volta, con l'utente che aspetta (24/12/2026).
        righe.append("Cosa manca ancora per l'obiettivo? Se niente, rispondi all'utente con parole tue. Se manca qualcosa chiama SUBITO lo strumento del passo piu' utile: "
                     "non riscrivere questo quaderno, non fare riassunti della situazione, non spiegare che cosa farai.")
        return "\n".join(righe)


# ---------------------------------------------------------------- 3. secondo parere

def serve_soluzione_indipendente(v: Valutazione) -> bool:
    """Conti da far tornare o decisioni da ragionare: li vale la pena di una seconda soluzione da confrontare."""
    return v.profonda and any(m in v.motivi for m in ("numeri da far tornare", "chiede di ragionare/decidere"))


def messaggi_di_prima(storia) -> str:
    """Gli ultimi messaggi della chat, in breve, per chi controlla la bozza o risolve la domanda per conto suo. Senza, «quindi per 3 uova
    quanto zucchero?» voleva dire un'altra cosa, e la correzione rovinava una risposta giusta (23/12/2026)."""
    ultimi = [m for m in storia or () if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str) and m["content"].strip()][-4:]
    return "\n".join(f"{'UTENTE' if m['role'] == 'user' else 'JACK'}: {m['content'].strip()[:800]}" for m in ultimi)


_DI_PRIMA = "MESSAGGI DI PRIMA NELLA CHAT (servono solo a capire la domanda):\n{}\n\n"

PROMPT_INDIPENDENTE = """Risolvi il problema dell'utente da solo, ragionando con cura passo per passo e ricontrollando i
conti. Poi scrivi SOLO la soluzione, in italiano e in poche righe: i passaggi chiave, i numeri e la conclusione.
Se mancano dati, di' quali ipotesi fai. Se serve un'informazione aggiornata che non puoi sapere, dillo.
Se ci sono i messaggi di prima, la domanda va letta insieme a quelli."""

_UN_GESTO = re.compile(r"(?i)\b(spost|cre|rinomin|cancell|copi|salv|organizz|invi|mand|aggiorn|registr|sistem|archivi|elimin|compil|prenot|caric|scaric|apert|chius|inser|aggiunt|scritt)(?:at[oaie]|it[oaie]|[oaie]|azione|amento)\b")


def aggiunge_gesti(bozza: str, corretta: str) -> bool:
    """Il revisore ha solo la domanda e la bozza, e non tocca niente: se nella sua versione compare un gesto che nella bozza non c'era, l'ha inventato (27/12/2026: «File spostati: …», e non era stato spostato niente)."""
    di = lambda t: {m[1].lower() for m in _UN_GESTO.finditer(str(t or ""))}  # noqa: E731
    return bool(di(corretta) - di(bozza))


PROMPT_REVISORE = """Sei il revisore di Jack, un assistente AI. Ricevi la domanda dell'utente, i dati raccolti con gli
strumenti e la bozza di risposta. Se ci sono i messaggi di prima, la domanda va letta insieme a quelli: «e se fossero 3?» parla
di quello che si diceva. Controlla con occhio critico:
- risponde a TUTTO quello che e' stato chiesto?
- ci sono errori di logica, conti sbagliati, affermazioni contraddette dai dati raccolti?
- ci sono fatti dati per certi che sembrano inventati?
- se c'e' una SOLUZIONE INDIPENDENTE (un altro modello ha risolto la domanda per conto suo, senza vedere la
  bozza): i numeri e la conclusione coincidono? Se no, rifai tu i conti passo per passo per capire chi ha
  ragione. Correggi la bozza solo se e' lei a sbagliare; la soluzione indipendente puo' sbagliare anch'essa.
La bozza e' stata ragionata con calma: NON cambiarne la conclusione solo perche' tu avresti risposto diversamente
d'istinto (sulle domande a trabocchetto la risposta d'istinto e' proprio quella sbagliata). Un errore vero e'
uno che sai dimostrare: un conto rifatto che da' un altro numero, un fatto contraddetto dai dati raccolti, una
parte della domanda ignorata, un dettaglio della domanda che la bozza non ha considerato.
Se la bozza va bene (anche se si potrebbe scrivere diversamente) rispondi esattamente: OK
Solo se ci sono errori veri, rispondi con:
ERRORE: <in una riga, qual e' l'errore e come lo dimostri>
CORRETTA:
<la risposta intera corretta, in italiano, nello stesso stile e formato della bozza, senza commenti sulla revisione>"""

AVVISO_TRABOCCHETTO = ("ATTENZIONE: questa domanda sembra facile ma e' insidiosa (indovinello, trabocchetto o conto "
                       "travestito). Rileggila parola per parola prima di giudicare la bozza.\n\n")


def con_i_messaggi_di_prima(domanda: str, prima: str) -> str:
    return _DI_PRIMA.format(prima) + f"DOMANDA DI ADESSO:\n{domanda}" if prima else domanda


async def secondo_parere(domanda: str, bozza: str, dati: str, chiama, indipendente: str = "",
                         insidiosa: bool = False, prima: str = "", dai_documenti: bool = False) -> str | None:
    """Ritorna la risposta corretta oppure None se la bozza va bene (o il revisore non risponde
    in tempo: meglio consegnare la bozza che far aspettare). `chiama(messages)` -> testo. dai_documenti: la risposta viene da file letti per intero, e un nome che li' non c'e' e' inventato."""
    if not bozza or len(bozza) < 40:
        return None
    contenuto = (AVVISO_TRABOCCHETTO if insidiosa else "") + (_DI_PRIMA.format(prima) if prima else "") + f"DOMANDA:\n{domanda[:4000]}\n\n"
    if dati:
        contenuto += f"DATI RACCOLTI CON GLI STRUMENTI:\n{dati[:24000 if dai_documenti else 9600]}\n\n"
    if indipendente:
        contenuto += f"SOLUZIONE INDIPENDENTE DI UN ALTRO MODELLO:\n{indipendente[:4000]}\n\n"
    contenuto += f"BOZZA:\n{bozza[:12000]}"
    try:
        testo = await asyncio.wait_for(chiama([{"role": "system", "content": PROMPT_REVISORE},
                                               {"role": "user", "content": contenuto}]), 30)
    except Exception:  # noqa: BLE001 - revisione fallita: si consegna la bozza
        return None
    testo = (testo or "").strip()
    if re.match(r"^\W*OK\W*$", testo, re.IGNORECASE):
        return None
    m = re.search(r"^\**[^\S\n]*CORRETTA\s*:?\**\s*\n?(.*)$", testo, re.DOTALL | re.IGNORECASE | re.MULTILINE)
    if not m:
        return None
    # Senza dire qual e' l'errore non si cambia niente: «avrei risposto diversamente» non basta.
    errore = re.search(r"^\**[^\S\n]*ERRORE\s*:?\**\s*(.+)$", testo[:m.start()], re.IGNORECASE | re.MULTILINE)
    if not errore or len(errore.group(1).strip()) < 15:
        return None
    corretta = m.group(1).strip()
    if dai_documenti and prove_lette.nomi_inventati(f"{errore.group(1)}\n{corretta}", bozza, domanda, dati, prima, indipendente):
        return None
    # Un revisore che taglia mezza risposta non la sta correggendo: la sta peggiorando.
    if len(corretta) < max(40, len(bozza) * 0.6):
        return None
    return corretta
