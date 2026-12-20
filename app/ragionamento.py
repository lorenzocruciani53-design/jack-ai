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

# ---------------------------------------------------------------- 1. smistamento

CHIACCHIERA, FATTO, RICERCA, RAGIONAMENTO, CODICE = "chiacchiera", "fatto", "ricerca", "ragionamento", "codice"

# Parole intere (\b): «api» non deve scattare dentro «capito», «java» dentro «javascript» va bene.
_RE_CODICE = re.compile(
    r"\b(codice|funzione|script|bug|debug|programma(?:re|zione)?|python|javascript|typescript|java|c\+\+|c#|html|css|"
    r"sql|classe|variabil[ei]|compila\w*|librer\w+|framework|algoritm\w+|endpoint|json|regex|terminale|git|"
    r"stack ?trace|eccezione|traceback|frontend|backend|database|query)\b|```", re.IGNORECASE)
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
_RE_NUMERI = re.compile(r"\d+(?:[.,]\d+)?\s*(?:[-+*/^x×%]|euro|€|anni|mesi|km|kg)", re.IGNORECASE)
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

    @property
    def profonda(self) -> bool:
        return self.difficolta >= 2


# «API» solo in maiuscolo: in italiano «api» sono anche quelle del miele.
_RE_API = re.compile(r"\bAPI\b")


def valuta(messaggio: str) -> Valutazione:
    """Smistamento istantaneo. Non chiede niente a nessun modello: guarda la forma della domanda
    (lunghezza, quante richieste contiene, parole che indicano un ragionamento, numeri da far
    tornare) e decide quanta cura serve. Sbagliare per eccesso costa qualche secondo, per difetto
    una risposta superficiale: nel dubbio tra 1 e 2 si sceglie 2 solo se ci sono almeno due indizi."""
    testo = (messaggio or "").strip()
    if not testo or _RE_SALUTO.match(testo) or len(testo) < 12:
        return Valutazione(CHIACCHIERA, 0, ["saluto o messaggio brevissimo"])
    motivi: list[str] = []
    punti = 0
    codice = bool(_RE_CODICE.search(testo) or _RE_API.search(testo))
    ricerca = bool(_RE_RICERCA.search(testo))
    ragiona = len(_RE_RAGIONAMENTO.findall(testo))
    lievi = len(_RE_RAGIONAMENTO_LIEVE.findall(testo))
    domande = testo.count("?")
    elenchi = len(re.findall(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", testo))
    if ragiona or lievi:
        punti += min(ragiona, 2) + min(lievi * 0.5, 1)
        motivi.append("chiede di ragionare/decidere")
    if len(testo) > 280:
        punti += 1
        motivi.append("richiesta lunga")
    if domande >= 2 or elenchi >= 3:
        punti += 1
        motivi.append("piu' richieste insieme")
    quantita = len(_RE_QUANTITA.findall(testo))
    if _RE_NUMERI.search(testo) or quantita >= 2:
        punti += 1
        motivi.append("numeri da far tornare")
        if quantita >= 2 and _RE_CHIEDE_NUMERO.search(testo):
            # «Ho 3 mele, ne mangio 2…: quante ne ho?» sembra facile ed e' proprio dove si sbaglia di getto.
            punti += 1
            motivi.append("conto da impostare")
    if codice and len(testo) > 100 and re.search(r"\b(scrivi|crea|implementa|genera|costruisci|sistema|correggi|"
                                                 r"perch[eé] non funziona|errore)\b", testo, re.IGNORECASE):
        punti += 1
        motivi.append("codice da scrivere o correggere")
    difficolta = 1 if punti < 2 else (2 if punti < 4 else 3)
    if codice:
        categoria = CODICE
    elif difficolta >= 2:
        categoria = RAGIONAMENTO
    elif ricerca:
        categoria = RICERCA
    else:
        categoria = FATTO
    return Valutazione(categoria, difficolta, motivi)


# --- 1a. Fatti certi: le cose che i modelli sbagliano per come sono fatti e un programma no ---------
# Un modello legge le parole a pezzi (token), non lettera per lettera: «quante r in ferrari?» lo fa
# sbagliare anche quando e' bravo. Il conto lo fa l'app, esatto e istantaneo, e glielo passa.
_LETTERA = r"[«\"'“‘]?([a-zà-ÿ])[»\"'”’]?"
_PAROLA = r"[«\"'“‘]?([a-zà-ÿ]{2,40})[»\"'”’]?"
_RE_CONTA_LETTERA = re.compile(
    rf"\bquant[ei]\s+(?:volte\s+(?:compare|c'?\s*[eè]|appare|si\s+trova)\s+)?(?:(?:la\s+)?letter[ae]\s+)?{_LETTERA}"
    rf"(?:\s+(?:ci\s+sono|compaiono|ha|contiene|ci\s+stanno|appaiono|trovi))?\s+(?:in|nella\s+parola|ne(?:l|lla)|dentro)\s+"
    rf"(?:(?:la\s+)?parola\s+)?{_PAROLA}", re.IGNORECASE)
_RE_CONTA_LETTERA_2 = re.compile(
    rf"\b(?:la\s+)?parola\s+{_PAROLA}\s*,?\s*quant[ei]\s+(?:volte\s+)?(?:(?:la\s+)?letter[ae]\s+)?{_LETTERA}\b",
    re.IGNORECASE)
_RE_LUNGHEZZA = re.compile(rf"\bda\s+quante\s+lettere\s+(?:e'|è|e)\s+(?:fatta|composta)\s+(?:la\s+parola\s+)?{_PAROLA}|"
                           rf"\bquante\s+lettere\s+(?:ha|ci\s+sono\s+in|contiene)\s+(?:la\s+parola\s+)?{_PAROLA}",
                           re.IGNORECASE)


def fatti_certi(messaggio: str) -> str:
    """Note per il modello con i conti sulle lettere gia' fatti ("" se la domanda non ne chiede)."""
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
    if not note:
        return ""
    return ("\n\n[Nota dell'app, conto esatto fatto da un programma: " + "; ".join(dict.fromkeys(note))
            + ". Usa questo numero, non ricontare a mente.]")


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
    r"Espressione non valida|Luogo non trovato|Simbolo non trovato|NON ESEGUITO)", re.IGNORECASE)
_RE_FALLITO_DENTRO = re.compile(r"\b(traceback|exception|timed out|http (?:4|5)\d\d|status(?: code)? (?:4|5)\d\d|"
                                r"non valid[oa]|non riuscit[oa]|fallit[oa]|non disponibile)\b", re.IGNORECASE)
# Strumenti che «elencano»: «nessun promemoria» e' una risposta, non un problema da risolvere.
_SOLO_INFORMATIVI = {"piano", "elenca_promemoria", "elenca_informazioni_salvate", "lavori_in_sottofondo", "data_ora",
                     "ricorda_informazione", "dimentica_informazione", "elimina_promemoria"}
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
    if not testo:
        return "nessun risultato"
    if nome in _SOLO_INFORMATIVI:
        return ""
    if _RE_FALLITO.match(testo):
        return _breve(testo, 160)
    if len(testo) < 300 and _RE_FALLITO_DENTRO.search(testo):
        return _breve(testo, 160)
    return ""


@dataclass
class Quaderno:
    obiettivo: str
    passi: list[tuple[str, bool, str]] = field(default_factory=list)  # (descrizione, riuscito, dettaglio)
    falliti: set[str] = field(default_factory=set)
    errori_di_fila: int = 0
    rinforzato: bool = False

    def gia_fallito(self, nome: str, argomenti: dict) -> bool:
        return _firma(nome, argomenti) in self.falliti

    # Dopo una modifica riuscita ai file lo stesso comando puo' dare un esito diverso (si corregge e si riprova):
    # i fallimenti ricordati non valgono piu'.
    _CAMBIANO = {"scrivi_file", "modifica_file", "elimina_file", "ripristina_file", "scrivi_file_progetto",
                 "modifica_file_progetto", "elimina_file_progetto", "crea_file"}
    # I comandi: un codice di uscita diverso da 0, un tempo scaduto o il PC che non risponde sono un risultato
    # (o un intoppo di rete), non un tentativo sbagliato da non rifare.
    _COMANDI = {"esegui_comando", "pc_comando"}

    def registra(self, nome: str, argomenti: dict, risultato: str, errore_extra: str = "") -> str:
        """Ritorna il motivo del fallimento ('' se il passo e' andato bene)."""
        if nome == "piano":
            return ""
        motivo = errore_extra or fallito(nome, risultato)
        dettaglio = ", ".join(f"{k}={_breve(v, 40)}" for k, v in list(argomenti.items())[:2]) if argomenti else ""
        descr = f"{nome}({dettaglio})"
        if motivo and nome not in self._COMANDI:
            self.falliti.add(_firma(nome, argomenti))
        elif not motivo and nome in self._CAMBIANO:
            self.falliti.clear()
        if motivo:
            self.errori_di_fila += 1
            self.passi.append((descr, False, motivo))
        else:
            self.errori_di_fila = 0
            self.passi.append((descr, True, _breve(risultato, 70)))
        return motivo

    def serve_promemoria(self) -> bool:
        """Il riassunto si mostra solo quando aiuta: lavori di almeno 3 passi o dopo un problema."""
        return len(self.passi) >= 3 or any(not ok for _d, ok, _x in self.passi)

    def riassunto(self) -> str:
        righe = [f"QUADERNO DI LAVORO (nota automatica dell'app: tienilo a mente, non citarlo all'utente).",
                 f"Obiettivo: {_breve(self.obiettivo, 300)}"]
        visibili = self.passi[-MAX_RIGHE_QUADERNO:]
        if len(self.passi) > len(visibili):
            righe.append(f"(+{len(self.passi) - len(visibili)} passi precedenti)")
        for descr, ok, det in visibili:
            righe.append(f"{'✓' if ok else '✗'} {descr} → {det}")
        falliti = sum(1 for _d, ok, _x in self.passi if not ok)
        if falliti:
            righe.append(f"Tentativi falliti finora: {falliti}. Non ripetere quelli identici.")
        righe.append("Prima del prossimo passo chiediti: cosa manca ancora per completare l'obiettivo? "
                     "Se hai tutto, rispondi; altrimenti fai il passo piu' utile.")
        return "\n".join(righe)


# ---------------------------------------------------------------- 3. secondo parere

def serve_soluzione_indipendente(v: Valutazione) -> bool:
    """Conti da far tornare o decisioni da ragionare: li vale la pena di una seconda soluzione da confrontare."""
    return v.profonda and any(m in v.motivi for m in ("numeri da far tornare", "chiede di ragionare/decidere"))


PROMPT_INDIPENDENTE = """Risolvi il problema dell'utente da solo, ragionando con cura passo per passo e ricontrollando i
conti. Poi scrivi SOLO la soluzione, in italiano e in poche righe: i passaggi chiave, i numeri e la conclusione.
Se mancano dati, di' quali ipotesi fai. Se serve un'informazione aggiornata che non puoi sapere, dillo."""

PROMPT_REVISORE = """Sei il revisore di Jack, un assistente AI. Ricevi la domanda dell'utente, i dati raccolti con gli
strumenti e la bozza di risposta. Controlla con occhio critico:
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


async def secondo_parere(domanda: str, bozza: str, dati: str, chiama, indipendente: str = "",
                         insidiosa: bool = False) -> str | None:
    """Ritorna la risposta corretta oppure None se la bozza va bene (o il revisore non risponde
    in tempo: meglio consegnare la bozza che far aspettare). `chiama(messages)` -> testo."""
    if not bozza or len(bozza) < 40:
        return None
    contenuto = (AVVISO_TRABOCCHETTO if insidiosa else "") + f"DOMANDA:\n{domanda[:4000]}\n\n"
    if dati:
        contenuto += f"DATI RACCOLTI CON GLI STRUMENTI:\n{dati[:6000]}\n\n"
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
    m = re.search(r"^\**\s*CORRETTA\s*:?\**\s*\n?(.*)$", testo, re.DOTALL | re.IGNORECASE | re.MULTILINE)
    if not m:
        return None
    # Senza dire qual e' l'errore non si cambia niente: «avrei risposto diversamente» non basta.
    errore = re.search(r"^\**\s*ERRORE\s*:?\**\s*(.+)$", testo[:m.start()], re.IGNORECASE | re.MULTILINE)
    if not errore or len(errore.group(1).strip()) < 15:
        return None
    corretta = m.group(1).strip()
    # Un revisore che taglia mezza risposta non la sta correggendo: la sta peggiorando.
    if len(corretta) < max(40, len(bozza) * 0.6):
        return None
    return corretta
