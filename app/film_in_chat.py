"""«Che film danno stasera a Lecce?», nella chat normale: i cinema della citta' li legge il server, tutti insieme, e l'elenco coi film, le ore e i prezzi lo scrive l'app, senza AI.

Con un'AI vera, dai pezzetti che da' un motore di ricerca (31/12/2026): «Storia – 18:45», che e' il genere di un film, oppure «guarda sul sito del cinema». Le pagine che si leggono anche da qui sono due: comingsoon.it, una pagina
per ogni cinema, coi prezzi; e mymovies.it, tutta la citta' in una pagina sola, ma di notte si riempie un po' alla volta (cerca_bene.FINO_A_CHE_ORA). Di certi cinema gli orari li ha solo uno dei due: si leggono insieme. Fuori esce solo il nome della citta'.
Vuole un consiglio, un film per bambini, un confronto: gli stessi dati vanno davanti all'AI. Un altro giorno, una pagina che non si apre: si cerca come prima. Sta sul server."""
from __future__ import annotations

import asyncio
import datetime
import functools
import html
import re
import time
from typing import NamedTuple

from . import cerca_bene, conoscenti, giorno_giusto, in_che_citta, lavoro_pc, nella_sua_citta, note_tradotte, pagine_dirette, programma_film, siti_lenti, solo_la_cosa, webpage

_I = re.IGNORECASE
UNO_PER_UNO, INSIEME = 24, 8   # quanti cinema si aprono per una domanda sola (Bologna ne ha 21, Roma 46), e quanti alla volta
ATTESA, RICORDATI = 9, 1200    # secondi: in tutto, e quanto valgono le pagine gia' lette
_CASA = "https://www.comingsoon.it"
_LETTE: dict[tuple, tuple[float, object]] = {}   # quello che c'era nelle pagine di poco fa, non le pagine
_SCHEDE: dict[str, str] = {}   # {"avengers-doomsday": la pagina che dice di che cosa parla}: gli indirizzi stanno nella pagina della provincia


class Cinema(NamedTuple):
    nome: str                       # «Multisala Massimo», «Elio a Calimera»
    url: str
    film: dict                      # {titolo: [(ora, com'e', prezzo)]}
    che_sono: dict = {}             # {titolo: "Commedia, 97 minuti"}


class Letti(NamedTuple):
    citta: str
    url: str
    frase: str                      # la domanda intera: «Avengers», sotto a un elenco di Roma, vuol dire «a che ora danno Avengers stasera a Roma?»
    cinema: tuple[Cinema, ...]
    mancano: tuple[str, ...] = ()   # la pagina non si e' aperta
    senza: tuple[str, ...] = ()     # nessuno dei due siti oggi ci mette un film
    a_meta: bool = False            # di notte, dove i cinema sono troppi per aprirli uno per uno
    in_provincia: bool = False      # nel suo paese non ce n'e' nessuno: sono quelli intorno
    nominato: bool = False          # il cinema, o la catena, l'ha detto lui: ci sono solo quelli
    tolti: tuple[str, ...] = ()     # quelli che non vuole: «tranne al Massimo»
    altrove: tuple[tuple[str, str], ...] = ()   # (il cinema che ha detto, il paese dove sta), se non e' nella citta' che ha detto
    di_quanti: int = 0              # i cinema della citta', quando qui ce ne sono meno della meta'
    iniziati: bool = False          # «adesso»: quelli gia' cominciati non ci sono piu'
    finiti: str = ""                # «adesso», e sono cominciati tutti: l'ora dell'ultimo
    anche: tuple[str, ...] = ()     # le pagine dell'altro sito, se di qualcuno gli orari vengono da li'
    solo_uno: bool = False          # l'altro sito non si e' aperto: di quelli in «senza» non si sa niente


# ------------------------------------------------------------------ che cosa vuole

_DEI_FILM = re.compile(r"\b(?:films?|movies?|cinema|multisala|dann[oa]|fann[oa]|proiettano|programmazione|orari\w?|spettacol\w)\b", _I)
# «A che ora danno Avatar stasera a Lecce?»: che Avatar e' un film si vede solo dopo aver letto che cosa danno.
# «Dove fanno i pasticciotti a Lecce?» no: con «fanno» ci vuole anche il cinema.
_UNO_SOLO = re.compile(r"\b(?:a che ora|quando|dove|in che cinema|in quale cinema|in che sala|orari\w?|stasera|oggi|ancora)\b.{0,40}\b(?:danno|proiettano)\b|\b(?:danno|proiettano)\b.{0,60}\b(?:al cinema|a che ora|stasera|oggi|ancora)\b|"
                       r"\b(?:a che ora|quando|dove|in che cinema|in quale cinema|in che sala)\b.{0,40}\b(?:dann[oa]|fann[oa]|proiett\w+|mettono|passano|vedere|guardare|inizia\w{0,2}|comincia\w{0,2}|c['’]\s?(?:è|e['’]?))(?!\w).{0,60}\b(?:cinema|film)\b|"   # «dove vendono i dvd», «quando è nato il cinema» no
                       r"\borari\w?\b.{0,60}\b(?:cinema|film|multisala)\b", _I)
_UN_CONSIGLIO = re.compile(r"\b(?:film|cinema)\b.{0,60}\b(?:consigl\w+|sugger\w+|vale la pena|merita\w*|da vedere|(?:posso|possiamo|potrei|potremmo) (?:vedere|guardare|andare a vedere))\b|\b(?:consigl\w+|sugger\w+|vale la pena|merita\w*)\b.{0,60}\b(?:film|cinema)\b|"
                           r"\b(?:c['’]\s?(?:è|e['’]?)|ci sono|danno|fanno|cerco|vorrei|vorremmo|voglio|vogliamo|trovami|cercami)\b.{0,24}\bfilm\s+(?!(?:oggi|stasera|su|a|al|in|di|del|dell\w*)\b)\w{4,}|"   # «c'è un film divertente stasera a Lecce?»
                           r"\b(?:qualcosa|qualche film|(?:cosa|che) c['’]\s?(?:è|e['’]?)|c['’]\s?(?:è|e['’]?))\b.{0,40}\b(?:bell\w+|buon\w?|carin\w|interessant\w|divertent\w|di nuovo|da ridere|adatt\w)\b.{0,40}\bcinema\b|\bcinema\b.{0,60}\b(?:qualcosa|qualche film)\b", _I)
_QUANTO = re.compile(r"\b(?:quant\w|prezz\w|cost\w{1,4}|bigliett\w{1,2}|dura\w{0,4}|finisc\w+|tram[ae]|gener[ei]|how (?:much|long)|prices?|tickets?|cost)\b", _I)   # «quanto costa andare al cinema a Lecce?»: i dati ci sono, ma l'elenco non e' la risposta
_FILM_ALL_ODEON = re.compile(r"\b[Ff]ilm\b.{0,40}\b(?:al|allo|alla|nel|all['’])\s?[A-ZÀ-Ý][\w'’]+ (?:di|a|in)\b")
_PROPRIO_AL_CINEMA = re.compile(r"\b(?:cinema|multisala|in sala|danno|proiettano|programmazione|playing|showing)\b", _I)   # «un film da vedere stasera», senza dire dove, si guarda anche a casa
_AL_CINEMA = re.compile(r"\b(?:al cinema|in sala|stasera|oggi|adesso|in programmazione|tonight|today)\b", _I)
_ALTRO = re.compile(r"\b(?:partit[ae]|calcio|messa|messe|concert\w|teatral\w|opera|mercat\w+|sagr[ae]|fuochi|lezion\w|cors[oi]|esam[ei]|vaccin\w|lavor\w+|assum\w+|tv|televisione|streaming|netflix|canale|rai|sky|festival|rassegn\w|attor[ei]|attric\w|regist[aei]|"
                    r"trailer|recension\w+|tram[ae]|voto|voti|abbonament\w|scont\w|offert\w|promozion\w|tesser\w|card|prezz\w|cost\w{1,4}|quanto|parcheggi\w*|telefon\w+|numero|indirizz\w|come (?:si )?(?:ci )?arriv\w+|prenot\w+|compr\w+|ricord\w+|scriv\w+|mand\w+|"
                    r"messaggi\w*|ambientat\w|girat\w|girar\w*|documentar\w|film\w* (?:su|sulla|sul|di)|apr(?:e|ono|ira)|chiud\w+|apertura|chiusura|esc(?:e|ono)|uscir\w+|porn\w{1,5}|erotic\w|luci rosse|biglietteri\w|all['’]\s?aperto|drive.?in)\b", _I)
# «Dove si trova il cinema Massimo?», «com'è il cinema Massimo?», «dove mangio vicino al cinema?», «un film da vedere a casa»: c'e' un cinema, o un film, e non vuole il programma. Li cerca la ricerca di sempre (31/12/2026).
_DOVE_STA = re.compile(r"\bdov['’]\s?(?:è|e['’]?)(?!\w)|\bdove\s+(?:si\s+trova\w{0,2}|sta(?:nno)?|rimane|è|e['’]|sono)(?!\w)|\bcom['’]\s?(?:è|e['’]?|era)(?!\w)|\bcome\s+(?:è|e['’]|sono)(?!\w)", _I)
_NON_UNA_SALA = re.compile(r"\b(?:muse[oi]|mostr[ae]|biennale|scuol[ae]|accademi[ae]|facolt[aà]|cors[oi]|storia|festival)\s+(?:\w+\s+)?(?:del|dell['’]arte|d['’]arte|di)\s(?:\w+\s+)?(?:cinema\w*|film)\b|\bcinema\s+venezia\s+mostra\b|\bsegreteri\w\b", _I)   # «orari museo del cinema Torino», «mostra del cinema Venezia»
_CERCA_ALTRO = re.compile(r"\b(?:che|quale|quali|qualche|dove|un|una|uno|consigl\w+|sugger\w+|cerco|trovami|cercami)\s+(?:(?:un|una|uno|qualche|buon\w{0,2}|bel\w{0,2}|posto|posso|possiamo|si|può|per|da|ci)\s+){0,3}(?:ristorant\w|pizzeri\w|pizza|trattori\w|osteri\w|pub|bar|local[ei]|hotel|albergh?\w|parcheggi\w*|mangi\w+|"
                          r"cen(?:o|are|iamo)|dorm\w+|dvd|blu.?ray|noleggi\w+|vend\w+|studi\w+|scuol\w|regalo|libr[oi])\b|\bcena\s+e\s+(?:poi\s+)?(?:film|cinema)\b|\b(?:film|cinema)\s+e\s+(?:poi\s+)?(?:cena|pizza)\b|(?<!vicino )\ba\s+casa\b|\bsul\s+(?:divano|pc|telefono|tablet)\b|\bin\s+(?:hotel|albergo|camera|dvd|treno|aereo)\b", _I)
_VUOLE_I_FILM = re.compile(r"\b(?:films?|movies?|showtimes?|playing|showing|dann[oa]|fann[oa]|proiett\w+|programmazion\w|programma|cartellone|orari\w?|spettacol[oi]|proiezion\w|(?:a\s+)?che\s+ora|cosa\s+c['’]\s?(?:è|e['’]?))(?!\w)", _I)


_I_CINEMA = re.compile(r"(?:trovami\s+)?(?:i\s+)?cinema\s+(?:(?:a|di|in)\s+)?(?:[^\W\d_][^\s\d?!.,;:]{1,24}\s?){1,3}", _I)   # «cinema Lecce», e niente altro: quali sono, e che cosa danno. Le parole dopo la citta' le guarda _altre()
_VA_BENE = frozenset("centro zona vicino vicini dintorni provincia aperto aperti multiplex mille perfetto ottimo dai magari invece preferisco preferirei meglio scelgo prendo proviamo provo senti scusa scusami direi facciamo andrei andremmo piacerebbe".split())


def _altre(frase: str, parole, nomi=(), film=None) -> set[str]:
    """Le parole della domanda che qui non si capiscono, tolti la citta', i cinema e i film che ha detto: «rapina» in «cinema Lecce rapina», «stati» in «in Europa quanti stati ci sono?»."""
    dette = set(parole).union(*(re.findall(r"[a-z0-9]{2,}", programma_film._piatto(n)) for n in nomi))
    return set(programma_film._che_altro(programma_film._liscio(frase), {"parole": dette, "film": film or {}})) - cerca_bene._PER_CHI_E_COME - _VA_BENE


# ---- di che giorno

_MESI, _GIORNI = "|".join(giorno_giusto.MESI), r"luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabat[oi]|domenic(?:a|he)"
_NUMERI = "due|tre|quattro|cinque|sei|sette|nove|dieci|dodici|tredici|quattordici|quindici|sedici|diciassette|diciotto|diciannove|venti|ventuno|ventidue|ventitr[eé]|ventiquattro|venticinque|ventisei|ventisette|ventotto|ventinove|trenta|trentuno"
_OGGI = re.compile(r"\b(?:stasera|stanotte|(?:que)?sta\s+sera|oggi|adesso|tonight|today|now)\b", _I)
# Un giorno che non e' oggi, nei modi che che_giorni() non vede: l'elenco di oggi, per «cinema Lecce ieri» o «film a Lecce a febbraio», e' sbagliato. Nel dubbio si cerca come prima (31/12/2026).
_ALTRO_GIORNO = re.compile(
    rf"\b(?:(?:avant)?ieri|doma(?:ni|ttina|i)|domni|dmn|dopodomani|posdomani|{_GIORNI}|{_MESI}|week\s?-?\s?end|settiman\w|mese|prossimamente|prossimi|scors[oaie]|estate|feste|vigilia|befana|epifania|pasqua|pasquetta|ferragosto|capodanno|san\s+silvestro|halloween|carnevale|"
    r"tomorrow|yesterday|(?:mon|tues|wednes|thurs|fri|satur|sun)days?|demain|mañana|amanhã)\b|"
    r"\b(?:lun|mar|mer|gio|ven|sab|dom)\.?\s+(?:sera|mattina|pomeriggio|prossimo|\d{1,2}(?![\d.:/]))|\b(?:next|last|this)\s+(?:week|month|year|night)\b|\b(?:in|on)\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\b|"
    r"\b(?:a|per|dopo|entro|prima\s+di|sera\s+di|notte\s+di|giorno\s+di)\s+natale\b|\b(?:in|d['’]|quest['’]|l['’]|questa|a)\s?(?:inverno|primavera|autunno)\b|\b(?:l|quest|nell|all)['’]\s?anno\b|\b(?:nuovo|prossimo|primo\s+dell['’])\s?anno\b|\banno\s+nuovo\b|\b(?:nel|dal|per\s+il|inizio)\s+20\d\d\b|"
    r"\b(?:che|quale|quali|tutti\s+i|prossimi|altr[oi]|nei|questi|ogni|qualche|(?:fra|tra|per)\s+\S{1,12})\s+giorn[oi]\b|\bgiorn[oi]\s+(?:dopo|prima|seguent\w|successiv\w|ferial\w|festiv\w)\b|\b(?:fra|tra|nei|prossimi)\s+\S{1,12}\s+mesi\b|\b(?:fino\s+a|da|per)\s+quando\b|\bpi[uù]\s+(?:avanti|in\s+l[aà])(?!\w)|"
    r"\b\d{1,2}\s+(?:genn?|febb?|mar|apr|mag|giu|lug|ago|sett?|ott|nov|dic)\b|(?<![\d/])(?:0?[1-9]|[12]\d|3[01])/(?:0?[1-9]|1[0-2])(?:/\d{2,4})?(?![\d/])(?!\s?(?:ann[oi]|person[ae]|amic\w|ragazz\w|€|euro))|\b\d{1,2}([.-])\d{1,2}\1(?:20)?\d\d\b|\b20\d\d-\d\d-\d\d\b|"
    r"\b(?:il|dal|del|al)\s+(?:giorno\s+)?(?:[1-9]|[12]\d|3[01])(?![\w°]|[.,:/]\d)(?!\s?(?:€|euro|films?|or[ae]|ann[oi]|min\w*|post[oi]|person[ae]|sal[ae]|spettacol\w|cinema|%|per\s+cento)(?!\w))|\bl['’]\s?(?:8|11|otto|undici)(?!\w)|"
    rf"\b(?:il|dal)\s+(?:{_NUMERI})(?=\s?(?:[?.!,;]|$|a\s|al\s))", _I)
_FINO_A = re.compile(r"\bfino\s+(?:a|ad|al|alla|all['’])\s?\S{1,20}(?:\s+(?:prossim\w|sera|mattina))?", _I)
_RACCONTA = re.compile(r"(?:^|(?<=[,.;!?]\s))(?![^,.;!?]{0,120}\?)[^,.;!?]{0,60}\b(?:ho|abbiamo|devo|dobbiamo|parto|partiamo|riparto|torno|torniamo|lavoro|lavoriamo|ero|eravamo)\b[^,.;!?]{0,60}(?:[,.;!]|$)", _I)
_UNA_VIA = re.compile(rf"\b(?:via|viale|corso|piazza|largo)\s+\S{{1,12}}\s+(?:{_MESI})\b", _I)


def _di_oggi(frase) -> bool:
    """Vuole sapere di oggi, o non dice nessun giorno. «Domani sono a Lecce, che film danno?», «… stasera a Lecce? E sabato?» no: l'altro giorno conta anche nella parte che racconta."""
    t, oggi = _UNA_VIA.sub(" ", " ".join(str(frase or "").split())[:600]), cerca_bene.oggi_da_lui()
    if _OGGI.search(t):   # «ieri ho visto Salsedine, che film danno stasera a Lecce?», «sono qui fino a domenica»: la domanda e' di stasera
        t = _RACCONTA.sub(lambda m: m[0] if in_che_citta._posti(m[0]) else " ", _FINO_A.sub(" ", t))
        t = re.sub(r"\bcapodanno\b", " ", t, flags=_I) if (oggi.month, oggi.day) in ((12, 31), (1, 1)) else t
    v, mese = cerca_bene.capisci_tutto(t), giorno_giusto.MESI[oggi.month - 1]
    t = re.sub(rf"\b(?:(?:il|di|del)\s+)?0?{oggi.day}(?:\s+{mese}|/0?{oggi.month}(?:/(?:20)?{oggi:%y})?)(?:\s+{oggi.year})?\b|\bil\s+{oggi.day}\b(?![.,:/]\d)", " ", t, flags=_I)
    return not (v.mese or {*programma_film.che_giorni(t), *v.giorni} - {oggi} or _ALTRO_GIORNO.search(t))


# ---- di quale posto: per sapere in che provincia sta un paese si chiede fuori (cerca_bene._provincia), e li' un nome di persona non ci deve andare

_COMINCIA_DA_POSTO = re.compile(r"(?:san|santa|villa|porto|monte|castel\w*|borgo|isola|torre|marina di)\s+\S|santo stefano|sant['’]\s?\S|vittoria$", _I)
_PERSONE = solo_la_cosa._NOMI | frozenset("marina asia margherita ivana graziella concetta oronzo igor alex omar karim fatima ahmed mohamed olga svetlana tamara moira gloria ottavia mariella pina enza rossana morena ramona samanta deborah sharon ambra perla nives azzurra dalila zoe".split())


def _un_paese(dove: str, frase: str) -> str:
    """Il posto, se puo' essere un paese. «Ines abita a Lecce»: Lecce, non Ines. "" = e' una persona, o non si sa: fuori non si chiede (31/12/2026)."""
    if in_che_citta._posti(dove, True) or cerca_bene._zona(dove):
        return dove
    if noti := in_che_citta._posti(frase):
        return cerca_bene.dove_li_danno(re.sub(rf"\b{re.escape(dove)}\b", " ", frase), noti) if len(noti) == 1 and dove else ""
    parole = {programma_film._liscio(p) for p in re.findall(r"[^\W\d_]{3,}", dove)}   # «Francavilla Fontana»: un cognome solo non basta, se c'e' altro
    return dove if parole and (_COMINCIA_DA_POSTO.match(dove) or not parole & (_PERSONE | {"santo", "santa"} | solo_la_cosa.le_persone(frase)) and not parole <= conoscenti.COGNOMI) else ""


_MA_NON = re.compile(r"(?:,\s?|\s)(?:ma|però|pero|purch[eé]|basta\s+che)\s(?:non|niente|no|ci|sia|siano)\s[^?.!,]{1,50}", _I)   # «un film stasera a Lecce, ma non un horror»: quali vanno bene lo dice l'AI
_COSA_FANNO = re.compile(r"\b(?:che\s+)?(?:cosa|che)\s+(?:fanno|danno|proiettano|mettono|passano|c['’]\s?(?:è|e['’]?))(?=\s.{0,20}\b(?:al|nei)\s+cinema\b)", _I)


def quale_citta(frase, casa: str = "") -> str:
    """La citta' di cui vuole sapere i film di oggi. "" = parla d'altro, di un altro giorno, o la citta' non si sa. casa: dove sta lui, se l'ha raccontato."""
    t = " ".join(str(frase or "").split())
    if not 8 < len(t) <= 160 or lavoro_pc._INDIRIZZO.search(t) or not _di_oggi(t) or _NON_UNA_SALA.search(t) or _DOVE_STA.search(t) and not re.search(r"\b(?:danno|fanno|proiettano)\b", t, _I):
        return ""
    # «Cosa fanno al cinema stasera a Bari? Siamo in due», «… vicino a Bari»: conta la domanda, e quello che ci sta attorno lo guarda chi risponde
    vicino = _senza_vicino(t, next(iter(re.findall(r"\b(?:a|ad|in)\s+([A-ZÀ-Ý][\w'’]+)\W*$", t)), "-"))[0]   # «che film danno a Lecce vicino a casa mia?», «… near Termini station?»
    vicino = vicino if vicino and in_che_citta._posti(vicino) == in_che_citta._posti(t) else ""   # «a Bari e vicino a Lecce»: sono due, e non se ne toglie una
    for detta in dict.fromkeys((t, t.partition("?")[0], _MA_NON.sub("", t), re.sub(r"\bvicino a\b", "a", _COSA_FANNO.sub("che film danno", t), flags=_I), vicino)):
        if len(detta) > 8 and (detto := cerca_bene.che_danno(detta)):
            return _un_paese(detto.removeprefix("che film danno a "), t)
    posti = in_che_citta._posti(t)
    if not posti and casa and _PROPRIO_AL_CINEMA.search(t) and in_che_citta._posti(casa) and (detto := cerca_bene.che_danno(f"{t.rstrip(' ?!.')} a {casa}")):
        return detto.removeprefix("che film danno a ")
    if len(posti) != 1 or _ALTRO.search(t) or cerca_bene._NON_IN_SALA.search(t):
        return ""
    in_uno = _I_CINEMA.fullmatch(t) or _DEI_FILM.search(t) and (cerca_bene._CATENE.search(t) or cerca_bene._UN_CINEMA_DETTO.search(t) or _FILM_ALL_ODEON.search(t))   # «film all'UCI di Milano stasera»
    if _CERCA_ALTRO.search(t) and not re.search(r"\b(?:danno|proiettano)\b", t, _I):
        return ""
    return _un_paese(cerca_bene.dove_li_danno(t, posti), t) if in_uno or _UNO_SOLO.search(t) or _UN_CONSIGLIO.search(t) and (_AL_CINEMA.search(t) or programma_film.che_giorni(t)) else ""


_DICE_CINEMA = re.compile(r"\b(?:al|nei|in che|in quale|un) cinema\b|\bcinema (?:stasera|oggi|domani)\b|\bin sala\b|\bmultisala\b|\b(?:at|in) the (?:cinema|movies|theat(?:er|re)s?)\b", _I)
_UN_GIORNO = re.compile(r"\b(?:stasera|stanotte|questa sera|oggi|domani|dopodomani|sabato|domenica|(?:luned|marted|mercoled|gioved|venerd)[iì]|tonight|today|tomorrow)\b", _I)


# In Jack Code i film di una citta' li legge il server, come nella chat: due secondi, e tutti e due i siti. Se vuole vedere il sito, o farci un'altra cosa, si apre il browser.
_VUOLE_IL_SITO = re.compile(r"\b(?:guid\w{1,5}|apr\w{1,5}|mostr\w{1,5}|f(?:ammi|a['’]?|ai|acci)\s+vedere|vai|vacci|entra\w{0,3}|sit[oi]|browser|chrome|edge|firefox|schermo|pagin[ae]|clicc\w{1,4}|sched[ae]|link|prenot\w{1,6}|compr\w{1,5}|acquist\w{1,5}|bigliett[oi]|post[oi]|salv\w{1,6}|scriv\w{1,5}|mett(?!ono)\w{1,5}|crea\w{0,3}|file|cartell[ae]|document[oi]|"
                            r"fogli[oa]|tabell[ae]|excel|word|pdf|whatsapp|e-?mail|calendario|promemoria|ricord\w{1,5}|guide|open|show|book|browse|website|page|screen)\b|\w\.(?:it|com|net|eu|org)\b", _I)


def in_code(chiesto, history=()) -> str:
    """La domanda intera («Lecce», sotto a «in quale città?», compresa), se in Jack Code la puo' leggere il server. "" = no."""
    from . import due_parole, in_due_volte   # qui: si appoggiano a mezzo programma
    if not isinstance(chiesto, str) or len(chiesto) > 160:
        return ""
    storia = list(history or ())
    intera = in_due_volte.tutta(chiesto, storia)[0] or chiesto
    intera = due_parole.per_intero(intera, storia) or intera   # «film stasera Lecce»
    return intera if not _VUOLE_IL_SITO.search(intera) and quale_citta(intera) else ""


def _senza_posto(frase) -> bool:
    """Chiede i film di un giorno, e il posto non c'e': con una citta' accanto sarebbe la domanda che si sa leggere."""
    t = " ".join(str(frase or "").split())
    return bool(8 < len(t) <= 120 and _UN_GIORNO.search(t) and not lavoro_pc._INDIRIZZO.search(t) and not in_che_citta._posti(t) and not cerca_bene.capisci(t).dove and not cerca_bene._CATENE.search(t)
                and not in_che_citta._NON_AL_CINEMA.search(t) and cerca_bene.che_danno(f"{t.rstrip(' ?!.')} a Lecce"))


def manca_la_citta(frase, consentiti=None) -> bool:
    """«Che film danno stasera al cinema?»: dove, lo sa solo lui. Lasciata all'AI diceva quali film escono oggi in Italia, e «per gli orari controlla il sito del tuo cinema» (31/12/2026, con un'AI vera)."""
    return bool(pagine_dirette._si_puo(_CASA, consentiti) and _senza_posto(frase) and _DICE_CINEMA.search(str(frase)))   # se poi le pagine non le puo' aprire, chiederla e' un giro a vuoto


# Una citta' detta prima vale ancora se la domanda nuova la continua, se li' voleva sapere che cosa fare o che tempo fa, o se ha detto che adesso e' li'. «Mia sorella abita a Torino», «una mail al mio capo di Torino», «quanto dista Torino»: i film di Torino non li vuole (31/12/2026).
_CONTINUA = re.compile(r"^\W{0,3}(?:(?:ok|okay|bene|perfetto|ottimo|grazie|allora|va bene|jack)\b[\s,.!]{1,4}){0,2}(?:e|ed|invece|and)\s|\b(?:l[iì]|l[aà])\s+(?:che|cosa|al|quali)\b|\b(?:lì|là|laggiù|lassù|there)(?!\w)|\bli\s?[?.!]{0,3}$|\b(?:da|in)\s+quell[ae]\s+(?:parti|zona|citt[aà])(?!\w)|\bin\s+zona\b", _I)
_COSA_FARE_LI = re.compile(r"\b(?:cosa|che|dove|qualcosa|quali)\s+(?:(?:si|ci|mi|posso|possiamo|potrei|potremmo|può|c['’]\s?è|di|da|bello|bella|buono|bene|consigli\w*|altro|poter|andare\s+a)\s+){0,4}(?:fare|fanno|facciamo|vedere|visitare|mangi\w+|cen(?:o|are|iamo)|pranz\w+|bere|andare|succede|suonano|danno|dormire)\b|\bc['’]\s?è\s+(?:di\s+bello|da\s+(?:fare|vedere))\b|"
                           r"\b(?:ristorant\w|pizzeri\w|trattori\w|osteri\w|local[ei]|event[oi]|concert[oi]|mostr[ae]|muse[oi]|spettacol[oi]|mercatin[oi]|festa|hotel|albergh?\w|parcheggi\w*|che\s+tempo|meteo|previsioni|piov\w+|pioggia|nevic\w+|temperatura|weather|rain\w*|films?|cinema|movies?)\b", _I)
_PARLA_D_ALTRO = re.compile(r"\b(?:e-?mail|lettera|messaggio|scriv\w+|mand\w+|rispond\w+|traduc\w+|riassum\w+|storia|dist[ae]\w*|chilometr\w|km|cap[oi]|collegh?\w|treno|volo|(?:abita|abitano|vive|vivono|studia|studiano|lavora|lavorano|sta|stanno|è|sono)\s+(?:[\w'’]+\s+){0,2}?(?:a|ad|in|di)(?=\s+§))(?!\w)", _I)
_CI_SONO = re.compile(r"(?<!non )\b(?:sono|siamo|sto|stiamo|vado|andiamo|andr[oò]|andremo|abito|abitiamo|vivo|viviamo|mi\s+trovo|ci\s+troviamo|parto|partiamo|arrivo|arriviamo|resto|restiamo|passo|passiamo|dormo|dormiamo|ceno|ceniamo)\s+"
                      r"(?:(?:stasera|oggi|adesso|ora|qui|già|ancora|sempre|anche|noi|tutti|fuori|di\s+passaggio|in\s+(?:vacanza|giro|viaggio|gita|trasferta|centro|albergo|hotel)|per\s+lavoro|a\s+(?:cena|pranzo)|con\s+(?:(?:la|il|le|i|un|una|mi[aeo]|miei|du\w|tre)\s+){0,2}\w+),?\s+){0,3}(?:a|ad|in|di|per|verso)\s+§", _I)


def dove_ne_parlava(stato: dict) -> str:
    """«Che tempo fa domani a Lecce?», e poi «che film danno stasera al cinema?»: e' ancora Lecce, se negli ultimi messaggi ha nominato quella e basta, e se la domanda c'entra con quella."""
    sue = [str(t)[:600] for chi, t in stato.get("detti_prima") or () if chi == "user"][-3:]
    posti = set().union(*(in_che_citta._posti(t) for t in sue)) if sue else set()
    dove = next((d for t in reversed(sue) if (d := cerca_bene.dove_li_danno(t, posti)) and in_che_citta._posti(d) == posti), "") if len(posti) == 1 else ""
    if not dove:
        return ""
    if _CONTINUA.search(chiesto := str(stato.get("chiesto") or "")[:200]):   # sotto a «che tempo fa domani a Torino?», «e al cinema che danno?» e' domani anche quella: «-» non e' una citta', e si cerca come prima
        da = next(n for n, t in enumerate(sue) if in_che_citta._posti(t))
        return dove if _OGGI.search(chiesto) or _di_oggi(" ".join(sue[da:])) else "-"
    for n, t in enumerate(sue):
        if not in_che_citta._posti(t):
            continue
        if n and len(t.split()) <= 4:   # «Torino», sotto a «che tempo fa domani?»: vale quello che chiedeva prima
            t = f"{sue[n - 1]} {t}"
        t = re.sub(rf"\b{re.escape(dove)}\b", "§", t, flags=_I)
        if _CI_SONO.search(t) and _di_oggi(re.sub(r"\bquest[ai] (?:settimana|giorni)\b", " ", _FINO_A.sub(" ", t), flags=_I)) or _COSA_FARE_LI.search(t) and not _PARLA_D_ALTRO.search(t):
            return dove
    return ""


_E_I_FILM = re.compile(r"\W{0,3}(?:e|ed|invece)\s+(?:(?:i|che|quali)\s+film|(?:al|il|i)\s+cinema)(?:\s+(?:che\s+)?(?:ci\s+sono|danno|fanno))?(?:\s+(?:stasera|oggi|adesso))?\W{0,4}", _I)


def _e_i_film(t: str, history) -> str:
    """«E i film?», sotto a «che tempo fa stasera a Torino?»: la domanda intera. "" = non e' quella."""
    if not _E_I_FILM.fullmatch(t):
        return ""
    prima = [(m.get("role"), m["content"]) for m in history or () if isinstance(m.get("content"), str)]
    dove = dove_ne_parlava({"chiesto": t, "detti_prima": prima})
    di_sera = " stasera" if re.search(r"\bstasera\b", f"{t} {next((x for chi, x in reversed(prima) if chi == 'user'), '')[:300]}", _I) else ""
    return f"che film danno{di_sera} a {dove}?" if in_che_citta._posti(dove) else ""


ANCHE_AL_CINEMA = "Per i film al cinema, invece, dimmi in quale città."


def anche_al_cinema(stato: dict, risposta):
    """«Che film danno stasera?», e la risposta parla solo della tv: forse voleva il cinema, e per quello manca solo la citta'."""
    sue = str(stato.get("chiesto") or "")
    if (not isinstance(risposta, str) or stato.get("sul_pc") or stato.get("vocale") or "?" in risposta[-200:] or not _senza_posto(sue) or _DICE_CINEMA.search(sue)
            or not in_che_citta._NON_AL_CINEMA.search(risposta) or re.search(r"\b(?:al cinema|in sala|nei cinema|multisala)\b", risposta, _I)):
        return risposta
    return f"{risposta.rstrip()}\n\n{ANCHE_AL_CINEMA}"


# ------------------------------------------------------------------ le pagine

async def _presa(chiave: str, prendi):
    """Quello che dice una pagina, o quello che diceva poco fa. None = non si apre."""
    adesso, giorno = time.monotonic(), cerca_bene.oggi_da_lui()
    if (c_era := _LETTE.get((chiave, giorno))) and adesso - c_era[0] < RICORDATI:
        return c_era[1]
    if (un_sito := chiave.startswith("http")) and not siti_lenti.si_aspetta(chiave):
        return None
    try:
        trovato = await (siti_lenti.in_tempo(chiave, prendi(chiave), 5) if un_sito else asyncio.wait_for(prendi(chiave), 5))
    except Exception as exc:  # noqa: BLE001 - chiusa, lenta: c'e' l'altro sito, o la ricerca di sempre
        print(f"[film] pagina non letta: {type(exc).__name__}", flush=True)
        return None
    if trovato is not None:
        for vecchia in [k for k, (q, _t) in _LETTE.items() if adesso - q > RICORDATI] + list(_LETTE)[:max(0, len(_LETTE) - 500)]:
            _LETTE.pop(vecchia, None)
        _LETTE[(chiave, giorno)] = (adesso, trovato)
    return trovato


_DI_TANTI = frozenset("cinema sale film orari programmazione reggio porto santa sant santo monte villa castel torre borgo marina terme della delle degli".split())


def _parla_di(posto: str, testa: str) -> bool:
    """La pagina e' di quel posto: il nome sta nella testata, o nell'indirizzo del cinema. Una pagina spostata, o di un'altra citta', coi suoi orari direbbe il falso: vale come non letta (31/12/2026)."""
    nudo, li = cerca_bene._trattini(posto), cerca_bene._trattini(testa)
    parole = lambda x: {p for p in x.split("-") if len(p) > 3 and p not in _DI_TANTI}  # noqa: E731
    return bool(nudo) and (bool(parole(nudo) & parole(li)) or f"-{nudo}-" in f"-{li}-" or any(p in nudo for p in parole(li)))   # mymovies.it: «Cinema Forlì Cesena», e nell'indirizzo «forlicesena»


_GRUPPO = re.compile(r'<div class="h3">\s{0,20}<b>(\d{1,3})</b>\s{0,20}<a[^>]{0,300}>\s{0,20}Cinema a ([^<]{2,50}?)\s{0,20}</a>')
_UNO = re.compile(r'<a class="cs-box" href="?(/cinema/[^"\s>]{3,160})"?\s{1,5}title="([^"]{1,120})"')


async def _elenco(url: str) -> list[tuple[str, str, str]] | None:
    """I cinema di una provincia: [(il cinema, il paese, l'indirizzo)]. Nel testo della pagina gli indirizzi non ci sono."""
    async with webpage._cliente(5) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"})
        if r.status_code != 200 or not str(r.url).startswith(_CASA + "/cinema/"):
            return None
        pagina = webpage._decodifica(r.content, r.headers.get("content-type", ""))[:1_500_000]
    return await asyncio.to_thread(_dalla_provincia, url, pagina)   # un milione di caratteri: fuori dal giro principale, o gli altri aspettano


def _dalla_provincia(url: str, pagina: str) -> list[tuple[str, str, str]] | None:
    segni = list(_GRUPPO.finditer(pagina))
    testata = [m[1] for m in re.finditer(r"<(?:title|h1)\b[^>]{0,200}>([^<]{1,200})", pagina[:200_000])]
    if not _parla_di(url.rstrip("/").rpartition("/")[2], " - ".join([*testata, *(html.unescape(m[2]) for m in segni)])):
        return None
    if len(_SCHEDE) > 3000:
        _SCHEDE.clear()
    _SCHEDE.update({m[2]: _CASA + m[1] for m in _LA_SCHEDA.finditer(pagina)})
    trovati = {}
    for m, dopo in zip(segni, [*segni[1:], None]):
        for va, nome in _UNO.findall(pagina[m.end():dopo.start() if dopo else m.end() + 60_000]):
            trovati.setdefault(va, (re.sub(r"(?: -){2,}", " -", " ".join(html.unescape(nome).split())), html.unescape(m[2]).strip(), _CASA + va))
    return list(trovati.values()) or None


_LA_SCHEDA = re.compile(r'href="?(/film/([a-z0-9-]{1,120})/\d{1,9}/scheda/)')
_LA_TRAMA = re.compile(r"(?m)^LA TRAMA DI [^\n]{1,160}\n")
_FINITA = re.compile(r"(?m)^(?:COMPRA IL BIGLIETTO|LA NOSTRA RECENSIONE|GUARDA |CURIOSIT|FRASI |IL CAST|INTERPRETI|TRAILER|FOTO |NEWS|DOVE VEDERE|PREMI)[^\n]{0,200}$")
TRAME, UNA_TRAMA = 10, 330   # di quanti film si guarda di che cosa parlano, e quanto se ne legge


async def _una_scheda(url: str) -> tuple[str, str, str] | None:
    """(il titolo, il genere, di che cosa parla). None = la pagina e' fatta in un altro modo."""
    testo = await webpage.leggi_pagina(url, 30_000)
    if not (m := _LA_TRAMA.search(testo)):
        return None
    trama = testo[m.end():m.end() + 6000]
    trama = " ".join((trama[:fine.start()] if (fine := _FINITA.search(trama)) else trama[:1500]).split())
    corta = trama if len(trama) <= UNA_TRAMA else (trama[:UNA_TRAMA].rpartition(". ")[0] + "." if ". " in trama[80:UNA_TRAMA] else trama[:UNA_TRAMA].rpartition(" ")[0] + "…")
    genere = re.search(r"\nGenere:\n((?:[^\n]{2,30}\n(?:,\n)?){1,5}?)Durata:\n(\d{2,3}) min", testo)
    return testo.partition("\n")[0].partition(" - Film (")[0].strip(), ", ".join(g for g in genere[1].split("\n") if g and g != ",") + f", {genere[2]} minuti" if genere else "", corta


def _niente_li(letti: Letti) -> bool:
    """All'ora che vuole lui oggi non c'e' niente, da nessuna parte: la sera di Capodanno i cinema chiudono presto, e il film delle 17 passava per quello della sera (31/12/2026, con un'AI vera, tre volte)."""
    da, a = programma_film.fascia(programma_film._liscio(letti.frase))
    return bool(letti.cinema) and not any(da <= programma_film._tardi(x[0]) < a for c in letti.cinema for ore in c.film.values() for x in ore)


def _di_sera(letti: Letti) -> list[dict]:
    """Cinema per cinema, i film all'ora che vuole lui; se a quell'ora non c'e' niente, tutti."""
    da, a = programma_film.fascia(programma_film._liscio(letti.frase))
    film = [{t: v for t, ore in c.film.items() if (v := [x for x in ore if da <= programma_film._tardi(x[0]) < a])} for c in letti.cinema]
    return film if any(film) else [c.film for c in letti.cinema]


# «C'è un film per bambini stasera a Lecce?»: un'AI piccola elencava tutto, senza dire se ce n'era uno (31/12/2026, con un'AI vera). Il genere sta sulla scheda del film: quali sono e a che ora lo dice l'app.
_PER_BAMBINI = re.compile(r"\b(?:per|con|coi|adatt\w a|port\w{1,5}|ho|abbiamo)\s+(?:(?:il|lo|la|i|gli|le|un|una|uno|mi[oa]|miei|mie|nostr\w|due|tre|quattro|\d)\s+){0,3}(?:bambin\w{1,2}|bimb\w{1,2}|figli\w?|figliol\w|nipot\w{1,4}|ragazzin\w|famigli\w|piccol\w)\b|"
                          r"\bai\s+bambini\b|\b(?:for|with)\s+(?:(?:my|the|our|two|three|\d)\s+){0,2}(?:kids?|child(?:ren)?|famil\w{1,3}|sons?|daughters?|grand\w{3,9})\b", _I)
_DA_BAMBINI = re.compile(r"\b(?:animazione|famiglia|family|ragazzi)\b", _I)
_FORSE_DA_BAMBINI, _DA_GRANDI = re.compile(r"\b(?:avventura|fantasy|fantastico|musicale?)\b", _I), re.compile(r"\b(?:drammatico|horror|thriller|guerra|erotico|noir|giallo|poliziesco)\b", _I)


# «C'è un horror al cinema stasera a Roma?», «una commedia a Bari»: lo stesso per gli altri generi. (Come si dice, che cosa ha chiesto, com'e' scritto sulla scheda.)
_GENERI_CHIESTI = (("un film per bambini", _PER_BAMBINI, _DA_BAMBINI), *((nome, re.compile(rf"\b(?:{detto})\b", _I), re.compile(rf"\b(?:{scritto})\b", _I)) for nome, detto, scritto in (
    ("un film d'animazione", r"carton[ei]|(?:d['’]\s?|di\s+)animazione|cartoons?|animated", "animazione"), ("un horror", r"horror|(?:di|da|fa\w{0,4})\s+paura|scary", "horror"), ("una commedia", r"commedi[ae]|comic[oi]|divertent\w|da\s+ridere|comed(?:y|ies)|funny", "commedia|comico"),
    ("un film d'azione", r"(?:d['’]\s?|di\s+)azione|action", "azione"), ("un thriller", r"thriller|(?:un|film)\s+giallo|gialli|poliziesc\w{1,2}", "thriller|giallo|noir|poliziesco"),
    ("un film di fantascienza", r"fantascienza|sci-?fi|science\s+fiction", "fantascienza"), ("un documentario", r"documentar(?:io|i|y|ies)", "documentario"), ("un musical", r"musicals?", "musicale?"),
    ("un film drammatico", r"drammatic[oi]|dramas?", "drammatico"), ("un film d'avventura", r"(?:d['’]\s?|di\s+)avventur[ae]|adventure", "avventura"), ("un film fantasy", r"fantasy", "fantasy|fantastico"))))
_NON_LO_VUOLE = re.compile(r"\b(?:non|niente|no|tranne|senza|meno|eccetto|né|ne|not|except)\b[^.?!\n]{0,40}\Z", _I)


def _che_genere(frase: str) -> tuple[str, re.Pattern] | None:
    """(come si dice, com'e' scritto sulla scheda) del genere che chiede. None = nessuno, piu' d'uno, o quello che non vuole. «Un cartone per mia figlia»: per bambini."""
    detti = [(nome, sua, m) for nome, detto, sua in _GENERI_CHIESTI if (m := detto.search(frase))]
    return detti[0][:2] if detti and (len(detti) == 1 or detti[0][1] is _DA_BAMBINI) and not any(_NON_LO_VUOLE.search(frase[:m.start()]) for _n, _s, m in detti) else None


def _di_quel_genere(letti: Letti, di_sera: list[dict], prima: set[str], generi: dict[str, str]) -> list[str]:
    """Le righe da dare all'AI: quali film sono di quel genere, se ce n'e' all'ora che chiede, dove e quando. [] = non chiede un genere, o le schede non si sono lette."""
    if not generi or not (chiesto := _che_genere(letti.frase)):
        return []
    (nome, sua), bambini = chiesto, chiesto[1] is _DA_BAMBINI
    dove = lambda t, film: "; ".join(f"{c} {', '.join(dict.fromkeys(programma_film.scritta(x[0]) for x in ore))}" for c, ore in [(c.nome, f[t]) for c, f in zip(letti.cinema, film) if t in f][:4])  # noqa: E731
    in_piu = [c.film for c in letti.cinema]
    adesso = [t for t in dict.fromkeys(t for f in di_sera for t in f) if t not in prima and sua.search(generi.get(t, ""))]
    ad_altre_ore = [t for t in sorted(prima) if sua.search(generi.get(t, ""))]
    che = "di animazione o per famiglie" if bambini else "di quel genere"
    if adesso:
        righe = [f"L'utente vuole {nome}. All'ora che chiede, {che}, ci sono: {'. '.join(f'{t} ({generi[t]}): {dove(t, di_sera)}' for t in adesso[:8])}." + (f" E poi {', '.join(adesso[8:28])}." if len(adesso) > 8 else "") + " Comincia da questi."]
    else:
        righe = [f"L'utente vuole {nome}, e all'ora che chiede, {che}, non ce n'e' nessuno: dillo per prima cosa." + (f" Oggi ce n'e' a un'altra ora, proponiglielo: {'. '.join(f'{t}: {dove(t, in_piu)}' for t in ad_altre_ore[:5])}." if ad_altre_ore else "")]
    if bambini and not adesso and (forse := [t for t in sorted(prima) if t not in ad_altre_ore and _FORSE_DA_BAMBINI.search(generi.get(t, "")) and not _DA_GRANDI.search(generi[t])]):   # «L'impero dei sensi» a chi porta il figlio, no
        righe.append(f"Oggi, a un'altra ora, ci sono anche questi, che pero' non e' detto siano adatti ai piu' piccoli: {'. '.join(f'{t} ({generi[t]}): {dove(t, in_piu)}' for t in forse[:4])}.")
    return righe


async def di_che_parlano(letti: Letti) -> dict[str, str]:
    """{titolo: di che cosa parla}, per chi vuole un consiglio. A memoria un'AI diceva «un gruppo di amici a Capodanno» di un film su un ospedale (31/12/2026)."""
    if _QUANTO.search(letti.frase):
        return {}
    conta, vuole = {}, _che_genere(letti.frase)
    for film in [c.film for c in letti.cinema] if vuole else _di_sera(letti):
        for t in film:
            conta[t] = conta.get(t, 0) + 1
    e_di_quello = lambda t: bool(vuole and vuole[1].search(_GENERI.get(cerca_bene._trattini(t), "")))  # noqa: E731
    quali = [(t, u) for t in sorted(conta, key=lambda t: (not e_di_quello(t), -conta[t])) if (u := _SCHEDE.get(cerca_bene._trattini(t)))][:TRAME]
    try:
        lette = await asyncio.wait_for(asyncio.gather(*(_presa(u, _una_scheda) for _t, u in quali)), 4)
    except asyncio.TimeoutError:
        return {}
    return {t: f"{s[1]}. {s[2]}" if s[1] else s[2] for (t, _u), s in zip(quali, lette) if s and s[2] and cerca_bene._trattini(s[0]) == cerca_bene._trattini(t)}


_CHE_FILM_E = re.compile(r"(?m)^(?P<t>[^\n]{1,120})\n(?:\([^\n]{1,160}\)\n)?Genere:\n(?P<g>[^\n]{2,80})\n(?:Durata:\n(?P<d>\d{2,3}) Minuti)?", _I)


_DOVE_E = re.compile(r"\nInformazioni su[^\n]{0,120}((?:\n[^\n]{0,160}){1,4})|\n(Il Cinema [^\n]{2,120} si trova a [^\n]{2,160})")


async def _un_cinema(url: str) -> tuple[dict, dict, str] | None:
    return await asyncio.to_thread(_dal_suo_testo, await webpage.leggi_pagina(url, 80_000))


def _dal_suo_testo(testo: str) -> tuple[dict, dict, str] | None:
    """(i film di oggi, che film sono, dove sta) di un cinema solo. Un cinema senza film ha la stessa pagina, ma senza «Orari e prezzi». None = la pagina e' fatta in un altro modo."""
    if not programma_film._IL_CINEMA_LI.match(testo.partition("\n")[0].strip()) or "\nInformazioni su" not in testo:
        return None
    film = {t: ore for t, ore in programma_film._di_comingsoon(programma_film._righe(testo)).items() if ore}
    if not film and "\nOrari e prezzi\n" in testo:
        return None
    return film, {programma_film._bello(m["t"].strip()): m["g"].strip() + (f", {m['d']} minuti" if m["d"] else "") for m in _CHE_FILM_E.finditer(testo)}, " - ".join([testo.partition("\n")[0], *(m[1] or m[2] for m in _DOVE_E.finditer(testo))])


async def _una_citta(url: str) -> dict | None:
    return await asyncio.to_thread(_dalla_citta, url, await webpage.leggi_pagina(url, 400_000))


# «SALUTE!», una frase di chi l'ha visto, «Commedia», «,», «Italia»: sotto al titolo c'e' il genere di ogni film, anche di quelli di cui non si apre la scheda.
_GENERE_LI = re.compile(r"(?m)^(?P<t>[^\na-zà-öø-ÿ]{2,120})\n(?:\([^\n]{1,60}\)\n)?(?:[^\n]{12,400}\n)?(?P<g>(?:(?:Animazione|Avventura|Azione|Biografico|Commedia|Documentario|Drammatico|Family|Famiglia|Fantascienza|Fantastico|Fantasy|Giallo|"
                        r"Guerra|Horror|Musicale?|Noir|Poliziesco|Ragazzi|Religioso|Sentimentale|Spionaggio|Sportivo|Storico|Thriller|Western)\n(?:,\n)?){1,6})")
_GENERI: dict[str, str] = {}   # {titolo senza accenti: "Animazione, Avventura"}, dei film visti nelle pagine delle citta'


def _dalla_citta(url: str, testo: str) -> dict | None:
    """mymovies.it, un film sotto l'altro, ognuno coi suoi cinema -> {cinema: {titolo: [(ora, com'e', prezzo)]}}."""
    cinema: dict[str, dict] = {}
    if not _parla_di(url.rstrip("/").rpartition("/")[2], testo.partition("\n")[0].partition(":")[0]):
        return None
    if len(_GENERI) > 2000:
        _GENERI.clear()
    _GENERI.update({cerca_bene._trattini(m["t"]): ", ".join(g for g in m["g"].split("\n") if g.strip(",")) for m in _GENERE_LI.finditer(testo)})
    for titolo, ore in programma_film.dei_cinema(testo).items():
        for ora, come, costa in ore:
            nome, lingua = programma_film._del_cinema(come)
            qui = cinema.setdefault(re.sub(r"^CINEMA\b", "Cinema", nome), {}).setdefault(titolo, [])
            if (ora, lingua, costa) not in qui:
                qui.append((ora, lingua, costa))
    return cinema or None


def _detti(nomi: list[str], frase: str, posti: set[str]) -> list[str]:
    """«All'UCI di Milano», «al Massimo»: i cinema della catena, o quello col nome che ha detto. [] = nessuno."""
    if catena := cerca_bene._CATENE.search(frase):
        chi = catena[0].replace(" ", "").lower()
        return [n for n in nomi if chi in n.replace(" ", "").lower()]
    parole = {p for p in nella_sua_citta._parole(frase) if p not in programma_film._SI_CAPISCE and p not in cerca_bene._PER_CHI_E_COME}
    return nella_sua_citta._di_quale([*nomi, "-"] if len(nomi) == 1 else nomi, parole, posti | nella_sua_citta._DI_CONTORNO)   # con un cinema solo _di_quale() non sceglie, e «all'Astra» finiva a quello col nome uguale di un altro paese


def _un_nome(frase: str, posti: set[str]) -> bool:
    """«Al cinema Verdi»: uno, col suo nome. «Cinema Lecce», «orari cinema Lecce»: tutti quelli di Lecce."""
    return any(set(re.findall(r"[^\W\d_]{3,}", programma_film._liscio(m[0]))) - posti - nella_sua_citta._DI_CONTORNO - programma_film._SI_CAPISCE for m in cerca_bene._UN_CINEMA_DETTO.finditer(frase))


# «Tranne al Massimo», «ma non all'Odeon», «il Lumiere è chiuso»: tutti gli altri. Prima li' restava solo quello (31/12/2026).
_TRANNE = re.compile(r"\b(?:tranne|eccetto|escluso|esclusa|escludendo|salvo|fuorch[eé]|a\s+parte|tolto|togliendo|all['’]infuori|senza\s+contare|senza(?=\s+(?:il|lo|la|l['’]))|(?:(?:ma|e|per[oò]|anche|solo)\s+)?non(?=\s+(?:al|allo|alla|all['’]|nel|nello|nella|nell['’]|il|lo|la|l['’])))(?!\w)\s?(?:[^?!.;,]|,(?!\s?(?:e|ma|che|cosa|dove|quali)\b)){2,70}", _I)
_NON_LI = re.compile(r"(?:\b(?:ma|e|tanto|perch[eé])\s+)?\b(?:al|allo|alla|all['’]|nel|il|lo|la|l['’])\s?(?:cinema\s+|multisala\s+)?[^\W\d_]\S{2,20}(?:\s\S{3,20})?\s+(?:(?:ci|c['’])\s?(?:sono|siamo|ero)\s+(?:gi[aà]\s+)?(?:stat|andat)\w|è\s+(?:gi[aà]\s+|troppo\s+)?(?:chius|lontan|scomod|pien|esaurit)\w|no|non\s+(?:ci\s+)?(?:va|vado|andiamo|voglio|vogliamo|(?:mi|ci)\s+piace))(?!\w)(?!\s?\?)", _I)
# «Al massimo alle 20», «spendo al massimo 10 euro»: non e' il cinema Massimo. «Che danno al Massimo alle 20?» sì.
_AL_MASSIMO = re.compile(r"(?<!danno )(?<!fanno )(?<!ettano )(?<!film )(?<!cinema )\bal\s+massimo(?=,?\s?(?:\d|€|(?:un|una|uno|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici|quindici|venti|alle|all['’]una|entro|verso|fino|prima|per\s+le|spend\w{1,5}|pag\w{1,5})(?!\w)))|(?:\d|€|\b(?:euro|or[ae]|persone|minuti|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|spend\w{1,5}|pag\w{1,5}))\s?(?-i:al\s+massimo)\b", _I)


def _tolti(frase: str, nomi: list[str], posti: set[str]) -> tuple[list[str], str]:
    """(i cinema che non vuole, la frase senza quel pezzo)."""
    via: list[str] = []
    for regola in (_TRANNE, _NON_LI):
        for m in reversed(list(regola.finditer(frase))):
            if not (quelli := _detti(nomi, m[0], posti)):
                continue
            sue = set().union(*map(nella_sua_citta._parole, quelli)) | {"cinema", "multisala"}
            fine = max((x.end() for x in re.finditer(r"[^\W\d_]{3,}", m[0]) if programma_film._liscio(x[0]) in sue or cerca_bene._CATENE.search(x[0])), default=len(m[0])) if regola is _TRANNE else len(m[0])
            via, frase = via + quelli, " ".join(f"{frase[:m.start()].rstrip(' ,')} {frase[m.start() + fine:]}".split())
    return list(dict.fromkeys(via)), re.sub(r" (?=[?!.,;])", "", frase)


_UNA_PERSONA = r"[^\W\d_]{3,14}"
_CON_CHI = re.compile(rf"(?P<prima>^|[\s,.;(])(?:(?:ci\s+)?(?:vado|andiamo|vengo|veniamo|sono|siamo|esco|usciamo|porto|invito)\s+)?(?:(?<!film )(?<!films )(?:con|insieme\s+a|assieme\s+a)|per|da|porto|invito|(?:(?:per|con)\s+)?(?:io|me|te|noi|lui|lei)\s?(?:,|\se)(?!\w))\s+(?:(?:il|la|mi[oa]|nostr[oa]|{solo_la_cosa._SUOI})\s+){{0,3}}"
                      rf"(?P<chi>{_UNA_PERSONA}(?:(?:\s?,\s?|\s+ed?\s+){_UNA_PERSONA}){{0,3}})|(?P<lei>\b{_UNA_PERSONA})(?=\s+(?:vuole|vorrebbe|viene|verrebbe|dice|chiede|abita|vive|preferisce|adora|odia|compie)\b|\s+(?:è|e['’]|sta|lavora|studia|torna|arriva)\s+(?:di|a|ad|in|con|da|qui)\b)|\b(?P<noi>{_UNA_PERSONA})\s+ed?\s+(?:io|me)\b", _I)


def _senza_chi(t: str) -> str:
    """«Ci vado con Massimo», «per me e Aurora», «sono da Ines», «io e Massimo»: persone, non cinema, e i film in programma non cambiano (31/12/2026). Il film con un attore («il film con Massimo Verdolini») resta com'e'."""
    def via(m: re.Match) -> str:
        if not (resto := m["chi"]):
            return " " if programma_film._liscio(m["lei"] or m["noi"]) in _PERSONE else m[0]
        while (n := re.match(rf"(?:\s?,\s?|\s+ed?\s+)?({_UNA_PERSONA})\b", resto)) and programma_film._liscio(n[1]) in _PERSONE:
            resto = resto[n.end():]
        return m[0] if resto == m["chi"] else f"{m['prima']}{resto}"
    return re.sub(r" (?=[?!.,;])", "", " ".join(_CON_CHI.sub(via, t).split())).lstrip(" ,.;")


async def _uno_per_uno(quali: list[tuple[str, str, str]]) -> tuple[list[Cinema], list[str], list[str]]:
    """(quelli coi film, quelli che oggi non ne hanno, quelli che non si aprono, o che dicono di stare in un altro posto). quali: (il nome, l'indirizzo, il paese)."""
    insieme = asyncio.Semaphore(INSIEME)

    async def una(nome: str, url: str, paese: str):
        async with insieme:
            d = await _presa(url, _un_cinema)
            return nome, url, d if d and (_parla_di(paese, d[2]) or _parla_di(url.split("/")[4], d[2])) else None

    letti = await asyncio.gather(*(una(*q) for q in quali))
    return [Cinema(n, u, *d[:2]) for n, u, d in letti if d and d[0]], [n for n, _u, d in letti if d and not d[0]], [n for n, _u, d in letti if d is None]


# Gli orari di certi cinema li ha uno solo dei due siti. Il 31/12/2026 su comingsoon.it a Taranto c'era il Teatro Orfeo, e il Savoia (venti spettacoli) e l'Ariston stavano su mymovies.it; a Matera al contrario. Con uno solo, «stasera a Lecce non risultano spettacoli» era falso.
_NON_E_IL_NOME = frozenset("cinema cinemas cine cineteatro cinemateatro cinematografo teatro theatre multisala multicinema multiplex cineplex cityplex maxicinema sala sale circuito autore essai nuovo nuova comunale the di del".split())
_DI_CATENA = frozenset("uci space notorious eplanet cinelandia giometti movieplanet planet arcadia cineteca auditorium arena centro parco piazza palazzo san santa santo sant".split())   # non basta che abbiano uguale questa: «The Space Campus» e «The Space Centro»
PAESI, IN_PIU = 4, 3   # di quanti paesi si apre la pagina, sull'altro sito; e quanti secondi lo si aspetta, quando il primo ha finito


def _pagina_di_la(provincia: str, paese: str) -> tuple[str, bool]:
    """(la pagina di quel paese su mymovies.it, se e' solo sua): «/cinema/lecce/», «/cinema/lecce/surbo/». Quella di Forlì ha anche i cinema di Cesena. provincia: come la scrive comingsoon.it."""
    base, suo = f"https://www.mymovies.it/cinema/{cerca_bene._di_mymovies(provincia)}/", cerca_bene._trattini(paese).replace("-", "")
    return (base, base.endswith(f"/{suo}/")) if cerca_bene._zona(paese) or cerca_bene.di_comingsoon(paese) else (f"{base}{suo}/", True)


# Si confronta ogni cinema di un sito con ognuno dell'altro: a Roma sono duemila confronti, sempre con gli stessi nomi.
@functools.lru_cache(maxsize=4096)
def _suo_nome(nome: str, paese: str) -> frozenset[str]:
    parole = set(re.findall(r"[a-z0-9]{2,}", programma_film._piatto(nome))) - set(re.findall(r"[a-z0-9]{2,}", programma_film._piatto(paese)))
    return frozenset(parole - _NON_E_IL_NOME or parole)


@functools.lru_cache(maxsize=4096)
def _tutto_attaccato(nome: str) -> frozenset[str]:
    """«Casa Cinema» e «Cinema CasaCinema»."""
    t = re.sub(r"[^a-z0-9]", "", programma_film._piatto(nome))
    return frozenset({t, t.removeprefix("cinema")} - {"", "cinema"})


def _quanto_e_lui(uno: str, altro: str, paese: str) -> int:
    """«Multisala Massimo» e «Massimo Multisala», «UCI Cinemas Bari» e «Uci Cinemas Showville», «Altrocinema» e «Laltrocinema Cicolella». 0 = e' un altro."""
    a, b = _suo_nome(uno, paese), _suo_nome(altro, paese)
    if _tutto_attaccato(uno) & _tutto_attaccato(altro):
        return 100
    if not a or not b or a == b:
        return 100 * bool(a and b)
    if a <= b or b <= a:
        return max(2, 10 * len(a & b) - len(a ^ b))
    return int(any(len(x) > 5 and len(y) > 5 and x not in _DI_CATENA and abs(len(x) - len(y)) < 3 and (x in y or y in x) for x in a for y in b))


def _chiave(titolo: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", programma_film._piatto(titolo)))   # «Avengers - Doomsday» e «Avengers: Doomsday»


def _coi_titoli(film: dict, titoli: dict[str, str]) -> dict:
    """Lo stesso film scritto in un modo solo in tutto l'elenco. titoli: {_chiave: com'e' scritto}, e ci si aggiungono quelli nuovi."""
    fuori: dict[str, list] = {}
    for t, ore in film.items():
        fuori.setdefault(titoli.setdefault(_chiave(t), t), []).extend(ore)
    return fuori


def _stesse_ore(uno: dict, altro: dict) -> bool:
    """Lo stesso cinema con due nomi («Museo del Cinema» e «Cineteca Milano MIC»): gli stessi film alle stesse ore."""
    a, b = ({(_chiave(t), x[0]) for t, ore in f.items() for x in ore} for f in (uno, altro))
    return min(len(a), len(b)) >= 3 and len(a & b) * 5 >= min(len(a), len(b)) * 3


def _a_coppie(quali: list[tuple[str, str, str]], cinema: dict[str, dict], paese: str, letti: dict[str, Cinema]) -> dict[str, str]:
    """{come lo chiama comingsoon.it: come lo chiama mymovies.it}, nella pagina di quel paese. Prima le coppie sicure: «Eplanet Catania» ed «Eplanet Ariston Catania» sono due."""
    parole, coppie, fuori = lambda x: set(cerca_bene._trattini(x).split("-")), [], {}  # noqa: E731
    della_catena = lambda nomi, c: sum(bool(_suo_nome(n, paese) & c) for n in nomi)  # noqa: E731
    for nome, _u, p in quali:
        for n, film in cinema.items():
            quanto = _quanto_e_lui(nome, n, paese) if p == paese or parole(p) <= parole(n) else 0   # «The Space Quartucciu» sta anche nella pagina di Cagliari
            if 1 < quanto < 100 and (c := _suo_nome(nome, paese) & _suo_nome(n, paese)) <= _DI_CATENA and (della_catena(cinema, c) > 1 or della_catena([x for x, _y, z in quali if z == paese], c) > 1):
                quanto = 0
            if quanto < 100 and nome in letti and _stesse_ore(letti[nome].film, film):
                quanto = 50
            coppie.append((quanto, nome, n))
    for quanto, nome, n in sorted(coppie, key=lambda x: -x[0]):
        if quanto and nome not in fuori and n not in fuori.values():
            fuori[nome] = n
    return fuori


def _anche_di_la(quali: list[tuple[str, str, str]], coi_film: list[Cinema], di_la: dict[str, tuple[str, dict, bool]], tolti=(), solo_questi: bool = False) -> list[Cinema]:
    """I cinema di comingsoon.it, e quelli che oggi li' non hanno orari ma di la' si'. solo_questi: ha detto lui quale vuole."""
    letti, titoli, in_piu = {c.nome: c for c in coi_film}, {_chiave(t): t for c in coi_film for t in c.film}, []
    for paese, (url, cinema, solo_suo) in di_la.items():
        coppie = _a_coppie(quali, cinema, paese, letti)
        for nome, lui in coppie.items():
            if nome not in letti:
                letti[nome] = Cinema(nome, url, _coi_titoli(cinema[lui], titoli))
        if solo_suo and not solo_questi:   # quelli che comingsoon.it non ha proprio
            in_piu += [Cinema(n, url, _coi_titoli(f, titoli)) for n, f in cinema.items() if n not in coppie.values() and not any(_quanto_e_lui(n, t, paese) for t in tolti)]
    return [letti[n] for n, _u, _p in quali if n in letti] + in_piu


async def _anche_di_qua(soli: list[tuple[str, str, str]], scelti: list[Cinema], quanto: float) -> tuple[list[Cinema], list[str], list[str]] | None:
    """Una citta' grande presa da mymovies.it, e i cinema che ha solo comingsoon.it (a Catania due multisale su sei). (tutti, quelli senza orari, quelli che non si aprono). None = non si e' fatto in tempo."""
    try:
        altri, senza, mancano = await asyncio.wait_for(_uno_per_uno(soli), max(0.1, quanto))
    except asyncio.TimeoutError:
        return None
    titoli = {_chiave(t): t for c in scelti for t in c.film}
    return scelti + [c._replace(film=_coi_titoli(c.film, titoli)) for c in altri if not any(_stesse_ore(c.film, s.film) for s in scelti)], senza, mancano


async def _leggi(citta: str, frase: str, stretta: bool = False) -> Letti | None:
    """stretta: ha detto solo «cinema Lecce», o «il cinema Massimo di Lecce»: con una parola che non si capisce («rapina», «accessibile») cerca altro."""
    entro = time.monotonic() + ATTESA - 1
    detta, citta = citta, in_che_citta._DETTE_FUORI[c].capitalize() if (c := cerca_bene._trattini(citta)) in in_che_citta._DETTE_FUORI else citta   # «Rome»: sulle pagine i cinema si chiamano «… Roma»
    chi, posti = cerca_bene._trattini(citta), in_che_citta._posti(citta)
    parole = posti | nella_sua_citta._parole(citta) | nella_sua_citta._parole(detta)   # «in Rome» non e' il cinema «Welcome to Rome»
    adesso = cerca_bene.ADESSO.get()
    di_notte = adesso is not None and adesso.hour < cerca_bene.FINO_A_CHE_ORA
    capoluogo = cerca_bene._zona(citta).partition("/")[2]
    provincia = cerca_bene.di_comingsoon(capoluogo or citta) or cerca_bene.di_comingsoon(await _presa(f"provincia di {chi}", lambda _k: cerca_bene._provincia(citta)) or "")
    url = f"{_CASA}/cinema/{provincia}/"
    tutti = await _presa(url, _elenco) or [] if provincia else []
    del_paese = lambda p: cerca_bene._trattini(p) == chi or bool(in_che_citta._posti(p) & posti)  # noqa: E731
    nome_intero = lambda n, p: n if del_paese(p) or cerca_bene._trattini(p) in cerca_bene._trattini(n) else f"{n} a {p}"  # noqa: E731
    suoi = [(nome_intero(n, p), u, p) for n, p, u in tutti if del_paese(p)]
    intorno = [(nome_intero(n, p), u, p) for n, p, u in tutti if not del_paese(p)]
    tolti, resto = _tolti(frase, [q[0] for q in suoi + intorno], parole)
    if tolti and suoi and all(q[0] in tolti for q in suoi):   # l'unico del paese non lo vuole: «li' non ci sono cinema» sarebbe falso
        return None
    suoi, intorno, cercati = [q for q in suoi if q[0] not in tolti], [q for q in intorno if q[0] not in tolti], _AL_MASSIMO.sub(" ", resto)
    catena = cerca_bene._CATENE.search(cercati)
    qui, fuori = _detti([q[0] for q in suoi], cercati, parole), _detti([q[0] for q in intorno], cercati, parole)
    detti = qui + [n for n in fuori if catena or not qui]   # «all'UCI di Milano»: in citta' c'e' Bicocca, e intorno altri tre
    di_uno = bool(catena) or _un_nome(cercati, parole)
    if stretta and tutti and _altre(cercati, parole, detti):
        return None
    if detti:
        quali = [q for q in suoi + intorno if q[0] in detti]
    elif di_uno:   # «al cinema Verdi», e li' non c'e': gli altri non gli interessano
        quali = []
    else:
        quali = suoi + intorno if len(suoi + intorno) <= nella_sua_citta.SEDI else suoi or intorno
    pochi = len(quali) <= nella_sua_citta.LI
    in_provincia = bool(quali) and not suoi and not detti
    if in_provincia and not pochi:   # di venti cinema in giro per la provincia non si fa un elenco: solo se nel paese ne ha uno l'altro sito
        quali, in_provincia = [], False
    altrove = tuple((n.removesuffix(f" a {p}"), p) for n, _u, p in quali) if detti and not qui and not catena else ()   # «all'Astra di Foggia», e l'Astra e' a Cerignola: si dice

    async def di_la(paesi: list[str]) -> dict[str, tuple[str, dict, bool]]:
        pagine = [(p, *_pagina_di_la(provincia, p)) for p in dict.fromkeys(paesi)][:PAESI]
        return {p: (u, letti, sola) for (p, u, sola), letti in zip(pagine, await asyncio.gather(*(_presa(u, _una_citta) for _p, u, _s in pagine))) if letti}

    async def uno_per_uno() -> Letti | None:
        suo = next((p for _n, _u, p in quali if del_paese(p)), citta)
        del_suo = asyncio.create_task(di_la([suo]))
        try:
            coi_film, senza, mancano = await _uno_per_uno(quali)
            altri = dict.fromkeys(p for n, _u, p in quali if p != suo and (n in senza or n in mancano))
            trovati = {}
            for pagine in (del_suo, di_la(list(altri))) if altri else (del_suo,):   # se l'altro sito e' lento, bastano quelli che ci sono gia'
                try:
                    trovati |= await asyncio.wait_for(pagine, max(0.1, min(IN_PIU, entro - time.monotonic())))
                except asyncio.TimeoutError:
                    pass
        finally:
            del_suo.cancel()
        nel_suo, provincia_e_basta = trovati.get(suo), in_provincia
        if in_provincia and nel_suo and nel_suo[2]:   # comingsoon.it li' non ha cinema, e l'altro si': i suoi, e non quelli intorno
            coi_film, senza, mancano, provincia_e_basta = [Cinema(n, nel_suo[0], f) for n, f in nel_suo[1].items()], [], [], False
        else:
            coi_film = _anche_di_la(quali, coi_film, trovati, tolti, bool(detti))
        nomi = {c.nome for c in coi_film}
        senza, mancano = [n for n in senza if n not in nomi], [n for n in mancano if n not in nomi]
        lette = tuple(dict.fromkeys(c.url if "mymovies.it" in c.url else url for c in coi_film))
        return Letti(detta, lette[0], resto, tuple(coi_film), tuple(mancano), tuple(senza), in_provincia=provincia_e_basta, nominato=bool(detti), tolti=tuple(tolti), altrove=altrove,
                     anche=lette[1:], solo_uno=not nel_suo) if coi_film and len(mancano) * 2 < len(quali) else None

    for da_mymovies in (True, False) if not quali or not pochi and not (di_notte and len(quali) <= UNO_PER_UNO) else (False, True):
        if da_mymovies:
            dove = cerca_bene._cinema(cerca_bene.Voluto(dove=citta), "") if capoluogo and not in_provincia else _pagina_di_la(provincia, citta)[0] if provincia and not in_provincia else ""
            if not (letti := await _presa(dove, _una_citta) if dove else None):
                continue
            via, resto_li = _tolti(frase, list(letti), parole)
            detti_li = _detti([n for n in letti if n not in via], cercati_li := _AL_MASSIMO.sub(" ", resto_li), parole)
            if not detti_li and di_uno or stretta and not tutti and _altre(cercati_li, parole, detti_li):
                continue
            scelti = [Cinema(n, dove, f) for n, f in letti.items() if n not in via and (not detti_li or n in detti_li)]
            gia_li = {} if detti_li else _a_coppie(suoi, letti, citta, {})   # una volta sola: rifatte per ognuno, a Roma erano sette secondi di conti, e con altre richieste insieme non si faceva in tempo (31/12/2026)
            soli = [] if detti_li else [q for q in suoi if q[0] not in gia_li]   # gli altri li apre lui, uno per uno: non lo chiede a chi ha chiesto i film
            con_loro = await _anche_di_qua(soli, scelti, entro - time.monotonic()) if soli and len(soli) <= UNO_PER_UNO else None if soli else (scelti, [], [])
            tutti_quanti, senza, mancano = con_loro or (scelti, [], [])
            if tutti_quanti:
                return Letti(detta, dove, resto_li, tuple(tutti_quanti), tuple(mancano), tuple(senza), a_meta=di_notte, nominato=bool(detti_li), tolti=tuple(via),
                             di_quanti=0 if con_loro or di_notte or len(scelti) * 2 >= len(suoi) else len(suoi), anche=(url,) if len(tutti_quanti) > len(scelti) else ())
        elif quali and len(quali) <= UNO_PER_UNO and (letti := await uno_per_uno()):
            return letti
    return None


# In quanti sono, e con chi: i film in programma non cambiano. Coi bambini sì, e lì consiglia l'AI.
_IN_QUANTI = re.compile(r"(?:[,.;?!]\s{0,3}|\s{1,3})(?:e\s{1,3})?(?:(?:siamo|andiamo|saremo)\s{1,3}(?:in\s{1,3})?(?:due|tre|quattro|cinque|sei|\d{1,2})|(?:per|in)\s{1,3}(?:due|tre|quattro|cinque|sei|\d{1,2})(?:\s{1,3}persone)?|(?:(?:ci\s{1,3})?(?:vado|andiamo|sono|vengo)\s{1,3})?con\s{1,3}(?:(?:la|il|i|le|un|una|gli)\s{1,3})?(?:mi[aeo]\s{1,3}|miei\s{1,3})?"
                        r"(?:ragazz[aoi]|fidanzat[ao]|compagn[ao]|moglie|marito|amic[aohei]{1,2}|sorell[ae]|fratell[oi]|genitori|mamma|pap[aà]))\s{0,3}[.!?]{0,5}$", _I)


# Sotto all'elenco: «chi c'è in Salsedine?», «com'è Salsedine?», «L'Odeon com'è?» non vogliono gli orari. Di che cosa parla, invece, si legge nella scheda del film (31/12/2026).
_NON_GLI_ORARI = re.compile(r"\b(?:chi|perch[eé]|hai|sai|conosci|com['’]\s?(?:è|e['’]?|era)|come\s+(?:è|e['’]|sono|mai|si)|cos['’]\s?(?:è|e['’]?|era)|(?:che\s+)?cosa\s+(?:è|sono|significa|vuol)|vuol\s+dire|signific\w+)(?!\w)", _I)
_DI_CHE_PARLA = re.compile(r"\bdi\s+(?:che|cosa)\s+(?:cosa\s+)?(?:parla\w{0,2}|tratta\w{0,2})\b|\b(?:la|qual\s+è\s+la|che)\s+trama\b|\bche\s+(?:film|storia|genere)\s+è(?!\w)", _I)
# «Che film danno adesso?», alle cinque del pomeriggio. «A che ora», «un'ora», «mezz'ora» no.
_ADESSO = re.compile(r"\b(?:adesso|in questo momento|a quest['’]ora|(?:tra|fra) poco|right now|now)\b|(?<!che )(?<!quale )(?<!mezza )(?<!['’])\bora\b(?!\s+(?:di|del|della|in\s+cui)\b)", _I)
MINUTI = 15   # da quanto puo' essere cominciato un film per entrarci ancora


def _senza_i_titoli(t: str, history) -> str:
    """Quello che ha scritto, senza i film dell'elenco di prima: «domani» in «C'è ancora domani» non e' un giorno."""
    ultima = next((m.get("content") for m in reversed(list(history or ())) if m.get("role") == "assistant"), "")
    ultima = ultima if isinstance(ultima, str) else ""
    titoli = re.findall(r"\*\*([^*\n]{2,100})\*\*", ultima) + [x for r in _GLI_ALTRI for m in r.finditer(ultima) for x in m[1].split(", ")]
    for titolo in sorted((x for x in titoli if len(x) > 2), key=len, reverse=True):
        t = re.sub(rf"(?<!\w){re.escape(titolo)}(?!\w)", " ", t, flags=_I)
    return t


def _da_adesso(letti: Letti) -> Letti:
    """«Che film danno adesso?», alle nove di sera: quelli gia' cominciati non servono piu'."""
    ora = cerca_bene.ADESSO.get() or datetime.datetime.now()
    return letti if ora.hour < 14 or not _ADESSO.search(letti.frase) or programma_film.solo_stasera._DI_STASERA.search(letti.frase) else _non_cominciati(letti)


def _non_cominciati(letti: Letti) -> Letti:
    ora = cerca_bene.ADESSO.get() or datetime.datetime.now()
    da = ora.hour * 60 + ora.minute - MINUTI
    restano = [c._replace(film={t: v for t, ore in c.film.items() if (v := [x for x in ore if programma_film._tardi(x[0]) >= da])}) for c in letti.cinema]
    if not any(c.film for c in restano):
        return letti._replace(finiti=_l_ultimo(letti))
    quanti = lambda cinema: sum(len(ore) for c in cinema for ore in c.film.values())  # noqa: E731
    return letti._replace(cinema=tuple(c for c in restano if c.film), iniziati=quanti(restano) < quanti(letti.cinema))


def _l_ultimo(letti: Letti) -> str:
    return programma_film.scritta(max((x[0] for c in letti.cinema for ore in c.film.values() for x in ore), key=programma_film._tardi, default="00:00"))


_SOLO_FILM = re.compile(r"\b(?:(horror|thriller)|carton[ei]\s+animat[oi])\b(?!\s+(?:nights?|fest\w*|party|house|show)\b)", _I)
_FILM_AL_CINEMA = re.compile(r"\b(?:(horror|thriller|commedi[ae]|gialli|(?<=un )giallo)|carton[ei](?:\s+animat[oi])?)\b", _I)


def _un_film(t: str) -> str:
    """«C'è un horror stasera a Roma?», «danno un cartone animato oggi a Lecce?»: sono film, anche se non lo dice. «Una commedia» solo al cinema: puo' essere a teatro."""
    if re.search(r"\b(?:films?|movies?)\b", t, _I):
        return t
    return (_FILM_AL_CINEMA if re.search(r"\bcinema\b", t, _I) else _SOLO_FILM).sub(lambda m: f"film {m[1]}" if m[1] else "film d'animazione", t, count=1)


async def leggi(frase, consentiti: list[str] | None = None, casa: str = "", history=()) -> Letti | None:
    """I cinema della sua citta', letti adesso. None = non e' una domanda per queste pagine, o non si sono aperte."""
    t, quando = " ".join(str(frase or "").split())[:400], ""
    t = _un_film(_e_i_film(t, history) or t)
    t = f"{senza.rstrip(' ?!.,')}?" if (senza := _IN_QUANTI.sub("", t)) != t and quale_citta(senza, casa) else t
    intera, t = t, _senza_chi(t)
    if not (citta := quale_citta(t, casa)):
        nuda = _senza_i_titoli(t, history)
        citta, quando = _sotto_all_elenco(history) if 2 < len(t) <= 80 and (_DI_CHE_PARLA.search(nuda) or not _ALTRO.search(nuda)) and not _NON_GLI_ORARI.search(nuda) and _di_oggi(nuda) else ("", "")
    if not citta or not all(pagine_dirette._si_puo(u, consentiti) for u in (_CASA, "https://www.mymovies.it")):
        return None
    if not quando and not in_che_citta._posti(t) and in_che_citta._posti(casa):   # la citta' l'ha detta prima: da qui in poi e' come se fosse scritta qui, e quello che chiedeva prima («che tempo fa domani a Lecce?») non c'entra
        t = f"{t.rstrip(' ?!.')} {'in' if note_tradotte._che_lingua(t) == 'en' else 'a'} {citta}?"
    try:
        letti = await asyncio.wait_for(_leggi(citta, t, not quando and not _VUOLE_I_FILM.search(t) and not _UN_CONSIGLIO.search(t)), ATTESA)
        if not letti:
            return None
        tutti = programma_film._insieme([c.film for c in letti.cinema])
        if intera != t and programma_film._nominati(intera, tutti, nella_richiesta=True) - programma_film._nominati(t, tutti, nella_richiesta=True):   # «Un regalo per Aurora» e' un film
            letti = letti._replace(frase=intera)
        letti = _da_adesso(letti)
        t, da_sola = letti.frase, not quando and bool(cerca_bene.che_danno(letti.frase) or not in_che_citta._posti(letti.frase))
        if _I_CINEMA.fullmatch(t) and not letti.nominato:
            di_piu = " ".join(p for p in re.findall(r"\w+", t) if programma_film._liscio(p) in cerca_bene._PER_CHI_E_COME)   # «cinema Lecce bambini»: quali vanno bene lo dice l'AI
            return letti._replace(frase=f"Che film danno{' stasera' if programma_film.solo_stasera._DI_STASERA.search(t) else ''} a {citta}?{f' Per {di_piu}' if di_piu else ''}")
        if da_sola or _UN_CONSIGLIO.search(t):
            return letti
        nominati = programma_film._nominati(t, tutti, nella_richiesta=True)
        if quando and _DI_CHE_PARLA.search(t):
            letti = letti._replace(cinema=tuple(c._replace(film={x: ore for x, ore in c.film.items() if x in nominati}) for c in letti.cinema if nominati & set(c.film)), frase=f"Di che parla {' e '.join(sorted(nominati))}?")
            return letti if nominati and await di_che_parlano(letti) else None
        if quando:   # «Avengers», «l'Adriano»: due parole sotto all'elenco di prima
            if _altre(t, nella_sua_citta._parole(citta), [*(c.nome for c in letti.cinema), *letti.mancano, *letti.senza] if letti.nominato else (), tutti):   # «in Europa quanti stati ci sono?»
                return None
            detto = re.sub(r"^(?:e\s+)?(?:a che ora danno\s+|dove danno\s+|quelli\s+|per\s+)?(?:al(?:la|lo)?\s+|all['’]\s?|del(?:la|lo)?\s+|dell['’]\s?|l['’]\s?|il\s+|la\s+|lo\s+)?", "", t, flags=_I).strip(" ?!.")
            return letti._replace(frase=f"A che ora danno {detto}{quando} a {citta}?" if nominati else f"Che film danno al cinema {detto}{quando} a {citta}?") if nominati or letti.nominato else None
        if letti.nominato and not nominati and not programma_film._CHE_FILM.search(programma_film._liscio(t)):   # «film all'UCI di Milano stasera», «orari The Space Bologna»
            letti = letti._replace(frase=f"Che film danno? {t}")
        return letti if nominati or letti.nominato or re.search(r"\b(?:films?|movies?|cinemas?)\b", t, _I) else None   # «a che ora fanno i fuochi»: non era un film
    except Exception as exc:  # noqa: BLE001 - quello che si aggiunge non deve mai togliere la risposta
        print(f"[film] cinema non letti: {type(exc).__name__}: {exc}"[:200], flush=True)
        return None


# ------------------------------------------------------------------ la risposta

_FRASI = {   # la pagina che non si apre, oggi senza orari, «e altri 5 cinema», gli altri titoli, la proposta, di notte, i cinema intorno
    "": ("Gli orari di {} adesso non si aprono.", "Di {} oggi non ho trovato gli orari.", "e altri {} cinema", "Ci sono anche: {}.", "Dimmi un film o un cinema di {} e ti do tutti gli orari.",
         "A quest'ora il programma di oggi non è ancora completo: dopo le 8 ci sono anche gli altri cinema.", "A {} non risultano cinema aperti: questi sono quelli della provincia."),
    "en": ("The times for {} won't open right now.", "I couldn't find today's times for {}.", "and {} more cinemas", "Also showing: {}.", "Tell me a film or a cinema in {} and I'll give you all the times.",
           "At this hour today's programme isn't complete yet: the other cinemas are added after 8 am.", "No cinemas are listed in {}: these are the ones nearby."),
    "de": ("Die Zeiten für {} lassen sich gerade nicht öffnen.", "Für {} habe ich heute keine Zeiten gefunden.", "und {} weitere Kinos", "Außerdem laufen: {}.", "Nenn mir einen Film oder ein Kino in {}, dann bekommst du alle Zeiten.",
           "Um diese Uhrzeit ist das heutige Programm noch nicht vollständig: Nach 8 Uhr kommen die übrigen Kinos dazu.", "In {} sind keine Kinos gelistet: Das sind die in der Umgebung."),
    "fr": ("Les horaires de {} ne s'ouvrent pas pour le moment.", "Je n'ai pas trouvé les horaires d'aujourd'hui pour {}.", "et {} autres cinémas", "À l'affiche aussi : {}.", "Dis-moi un film ou un cinéma de {} et je te donne tous les horaires.",
           "À cette heure-ci, le programme du jour n'est pas encore complet : les autres cinémas arrivent après 8 h.", "Aucun cinéma n'est indiqué à {} : voici ceux des environs."),
    "es": ("Los horarios de {} no se abren ahora mismo.", "No he encontrado los horarios de hoy de {}.", "y otros {} cines", "También hay: {}.", "Dime una película o un cine de {} y te doy todos los horarios.",
           "A esta hora el programa de hoy aún no está completo: los demás cines aparecen después de las 8.", "En {} no aparece ningún cine: estos son los de los alrededores."),
    "pt": ("Os horários de {} não abrem neste momento.", "Não encontrei os horários de hoje de {}.", "e mais {} cinemas", "Também em cartaz: {}.", "Diz-me um filme ou um cinema de {} e dou-te todos os horários.",
           "A esta hora o programa de hoje ainda não está completo: os outros cinemas aparecem depois das 8.", "Em {} não aparece nenhum cinema: estes são os dos arredores."),
}
_PROPOSTA = [re.compile(re.escape(f[4]).replace(r"\{\}", r"(.{2,40}?)")) for f in _FRASI.values()]
_GLI_ALTRI = [re.compile(re.escape(f[3]).replace(r"\{\}", r"([^\n]{2,2000}?)") + r"(?=\n|$)") for f in _FRASI.values()]
_IN_FONDO = {   # tante pagine che non si aprono, pochi cinema su tanti, il cinema che sta in un altro paese, «adesso» senza quelli gia' cominciati, «adesso» e sono cominciati tutti
    "": ("Di altri {} cinema la pagina non si è aperta.", "A {} i cinema sono {}: qui ci sono solo gli orari di {}. Se mi dici un altro cinema, lo guardo.", "{} è a {}.", "Gli spettacoli già cominciati non ci sono.", "A {} gli spettacoli di oggi sono già cominciati tutti: l'ultimo era alle {}."),
    "en": ("The pages of {} other cinemas didn't open.", "{} has {} cinemas: only the times of {} are here. Tell me another cinema and I'll check it.", "{} is in {}.", "Showings that have already started are left out.", "In {} all of today's showings have already started: the last one was at {}."),
    "de": ("Die Seiten von {} weiteren Kinos ließen sich nicht öffnen.", "In {} gibt es {} Kinos: Hier stehen nur die Zeiten von {}. Nenn mir ein anderes Kino, dann sehe ich nach.", "{} ist in {}.", "Vorstellungen, die schon begonnen haben, fehlen hier.", "In {} haben heute schon alle Vorstellungen begonnen: Die letzte war um {}."),
    "fr": ("Les pages de {} autres cinémas ne se sont pas ouvertes.", "À {} il y a {} cinémas : voici seulement les horaires de {}. Dis-m'en un autre et je regarde.", "{} est à {}.", "Les séances déjà commencées n'y sont pas.", "À {} toutes les séances d'aujourd'hui ont déjà commencé : la dernière était à {}."),
    "es": ("Las páginas de otros {} cines no se han abierto.", "En {} hay {} cines: aquí solo están los horarios de {}. Dime otro cine y lo miro.", "{} está en {}.", "Las sesiones que ya han empezado no aparecen.", "En {} ya han empezado todas las sesiones de hoy: la última era a las {}."),
    "pt": ("As páginas de outros {} cinemas não abriram.", "Em {} há {} cinemas: aqui só estão os horários de {}. Diz-me outro cinema e eu vejo.", "{} fica em {}.", "As sessões que já começaram não aparecem.", "Em {} já começaram todas as sessões de hoje: a última era às {}."),
}
_STASERA_NIENTE = {   # dopo le 18 non c'e' niente: l'ultimo di oggi deve ancora cominciare, o e' gia' cominciato
    "": ("Stasera a {} non risultano spettacoli: oggi l'ultimo è alle {}.", "Stasera a {} non risultano spettacoli: oggi l'ultimo era alle {}.", "oggi"),
    "en": ("No showings are listed in {} this evening: today's last one is at {}.", "No showings are listed in {} this evening: today's last one was at {}.", "today"),
    "de": ("Für heute Abend sind in {} keine Vorstellungen gelistet: Die letzte heute ist um {}.", "Für heute Abend sind in {} keine Vorstellungen gelistet: Die letzte heute war um {}.", "heute"),
    "fr": ("Aucune séance n'est indiquée ce soir à {} : la dernière d'aujourd'hui est à {}.", "Aucune séance n'est indiquée ce soir à {} : la dernière d'aujourd'hui était à {}.", "aujourd'hui"),
    "es": ("Esta noche no aparece ninguna sesión en {}: la última de hoy es a las {}.", "Esta noche no aparece ninguna sesión en {}: la última de hoy fue a las {}.", "hoy"),
    "pt": ("Esta noite não aparece nenhuma sessão em {}: a última de hoje é às {}.", "Esta noite não aparece nenhuma sessão em {}: a última de hoje foi às {}.", "hoje"),
}
_PROPOSTA += [re.compile(re.escape(f[1]).replace(r"\{\}", r"(.{2,40}?)", 1).replace(r"\{\}", r"\d{1,3}")) for f in _IN_FONDO.values()]   # «se mi dici un altro cinema, lo guardo»: e «il Capitol», dopo, lo guarda
CINEMA_PER_FILM, FILM, ALTRI_FILM = 3, 12, 30
_VICINO_A = re.compile(r"\b(?:vicin[oaie]|pressi|zona|quartiere|distan\w+|lontan\w+|raggiungibil\w|a piedi|near(?:by|est)?|close to|walking)\b", _I)


def _sotto_all_elenco(history) -> tuple[str, str]:
    """(la citta', " stasera" o " oggi"), se l'ultima cosa detta da Jack e' l'elenco di una citta' grande. ("", "") = no."""
    ultima = next((m.get("content") for m in reversed(list(history or ())) if m.get("role") == "assistant"), "")
    m = next((m for r in _PROPOSTA if (m := r.search(ultima[-1500:]))), None) if isinstance(ultima, str) else None
    return (m[1], " stasera" if re.search(r"\b(?:stasera|tonight)\b", ultima[:200]) else " oggi") if m else ("", "")


def nello_stato(stato: dict, letti: Letti) -> None:
    """I programmi dove li cercano i controlli di programma_film.py: gli stessi di quando le pagine le apre il PC."""
    oggi = cerca_bene.oggi_da_lui()
    parole = lambda c: frozenset(re.findall(r"[a-z0-9]{2,}", programma_film._piatto(f"{c.nome} {letti.citta}")))  # noqa: E731
    stato["programmi"] = {(c.url, n): {"film": c.film, "giorno": (oggi.day, oggi.month), "titolo": c.nome, "parole": parole(c), "piu_cinema": False, "righe": {}} for n, c in enumerate(letti.cinema)}
    stato["della_citta"], stato["ognuno_letti"], stato["parole_sue"] = {"lette", ("quante", len(letti.cinema))}, len(letti.cinema), letti.frase


def _per_film(scelti: list[tuple[dict, dict]], lingua: str, solo_suoi: bool = False) -> str:
    """Quando i cinema sono tanti: un film per riga, coi primi tre cinema. Se ne ha nominato uno, tutti i cinema di quello."""
    frasi, di = _FRASI.get(lingua) or _FRASI["en"], {}
    for p, film in scelti:
        nome = programma_film._il_cinema(p["titolo"]) or p["titolo"][:60]
        for t, ore in film.items():
            di.setdefault(t, []).append(f"{nome} {programma_film.una_riga('', ore, lingua).partition(' – ')[2]}")
    voci = sorted(di.items(), key=lambda x: -len(x[1]))
    if solo_suoi:
        return "\n\n".join(f"**{t}**\n" + "\n".join(f"- {x}" for x in dove) for t, dove in voci)
    quanti = lambda dove: len(dove) if len(dove) == CINEMA_PER_FILM + 1 else CINEMA_PER_FILM  # noqa: E731 - «e altri 1 cinema» no
    righe = [f"- **{t}** – {' · '.join(dove[:quanti(dove)])}" + (f" · {frasi[2].format(len(dove) - quanti(dove))}" if len(dove) > quanti(dove) else "") for t, dove in voci[:FILM]]   # il punto e virgola c'e' gia' fra un prezzo e l'altro
    return "\n".join(righe) + (f"\n\n{frasi[3].format(', '.join(t for t, _d in voci[FILM:FILM + ALTRI_FILM]))}" if len(voci) > FILM else "")


_AL_CINEMA_LI = {"en": ("In {} tonight:", "In {} today:"), "de": ("Heute Abend in {}:", "Heute in {}:"), "fr": ("Ce soir à {} :", "Aujourd'hui à {} :"), "es": ("Esta noche en {}:", "Hoy en {}:"), "pt": ("Esta noite em {}:", "Hoje em {}:")}


def _testa(buoni: list[dict], sue: str, giorno, lingua: str, citta: str) -> str:
    """In italiano la riga di programma_film.py. Nelle altre lingue non aveva ne' il giorno ne' il posto, e «Here's what's on:» nella chat spariva come un preambolo."""
    if not lingua:
        testa = programma_film._testa(buoni, sue, giorno, lingua)
        return testa if cerca_bene._trattini(citta) in cerca_bene._trattini(testa) else testa.replace(" in programma", f" in programma a {citta}", 1)
    return (_AL_CINEMA_LI.get(lingua) or _AL_CINEMA_LI["en"])[0 if programma_film.solo_stasera._DI_STASERA.search(sue) else 1].format(programma_film._il_cinema(buoni[0]["titolo"]) if len(buoni) == 1 else citta)


# «… stasera a Roma vicino a Termini?»: gli indirizzi qui non ci sono, e con l'elenco davanti un'AI vera ha scritto «Cinema Tiziano, via degli Avignonesi, ~1,2 km» (31/12/2026, due volte su due). Lo dice l'app, e da' quelli di tutta la citta'.
_VICINO_A_COSA = re.compile(r"[\s,]{1,3}(?:(?:che\s+(?:sia|siano|sta|stanno)|più|il\s+più)\s+)?(?P<v>(?:qui\s+)?vicin[oaie]|nei\s+pressi|dalle\s+parti|(?:in|nella)\s+zona|nel\s+quartiere|near(?:by)?|close\s+to)(?!\w)(?:\s+(?:to|the|a|ad|al|allo|alla|alle|ai|agli|all['’]|di|del|dello|della|dell['’]|dei)(?!\w))?\s{0,2}(?P<dove>(?:[^\W\d_][\w'’]*\s?){0,6})", _I)
_QUANTO_DISTANO = {"": ("Non so quali cinema sono {}, perché qui gli indirizzi non ci sono. Questi sono tutti quelli di {}.", "i più vicini a te"), "en": ("I can't tell which cinemas are {}, because the addresses aren't listed here. These are all the ones in {}.", "closest to you")}
_DA_LUI = frozenset(("", "me", "noi", "te", "casa", "casa mia", "casa nostra", "qui", "here", "my home", "my place", "my house", "us"))


def _senza_vicino(frase: str, citta: str) -> tuple[str, str, str]:
    """(la frase senza quel pezzo, il pezzo com'e' scritto, vicino a che cosa). «vicino a Termini a Roma»: Termini."""
    if not (m := _VICINO_A_COSA.search(frase)):
        return "", "", ""
    dove = re.split(rf"(?:^|\s+)(?:stasera|oggi|stanotte|adesso|questa\s+sera|tonight|today|this\s+evening|con|che|dove|senza|per|with|and|ed?|(?:a|ad|in|at)\s+{re.escape(citta)})(?!\w)", m["dove"], maxsplit=1, flags=_I)[0].rstrip()
    fine = m.start("dove") + len(dove)
    return " ".join(f"{frase[:m.start()]} {frase[fine:]}".split()).replace(" ?", "?"), " ".join(frase[m.start("v"):fine].split()), dove


def _vicino_no(stato: dict, letti: Letti, lingua: str) -> str:
    """Quanto distano non si sa, e sotto l'elenco di tutti. "" = resta all'AI: la frase ha anche altro, o ha nominato lui i cinema."""
    senza, pezzo, dove = _senza_vicino(letti.frase, letti.citta)
    if not senza or lingua not in _QUANTO_DISTANO or stato.get("vocale") or letti.nominato or letti.in_provincia or _VICINO_A.search(senza) or in_che_citta._posti(letti.frase) != in_che_citta._posti(senza):
        return ""
    altro = {"chiesto": senza, "user_message": senza, "messages": [{"role": "user", "content": senza}], "detti_prima": [], "normale": True}
    nello_stato(altro, di_tutta := letti._replace(frase=senza))
    frase, a_te = _QUANTO_DISTANO[lingua]
    return f"{frase.format(a_te if programma_film._liscio(dove) in _DA_LUI else pezzo, letti.citta)}\n\n{resto}" if (resto := risposta(altro, di_tutta)) else ""


def _stasera_no(stato: dict, letti: Letti, lingua: str) -> str:
    """«Stasera a Lecce non risultano spettacoli: oggi l'ultimo è alle 17:00», e sotto quelli di oggi. "" = resta all'AI: di qualche cinema non si sa, o ha nominato lui quale."""
    if stato.get("vocale") or letti.mancano or letti.a_meta or letti.di_quanti or letti.nominato or letti.tolti or letti.solo_uno and letti.senza:
        return ""
    ancora, finito, oggi = _STASERA_NIENTE.get(lingua) or _STASERA_NIENTE["en"]
    di_oggi = _non_cominciati(letti._replace(frase=programma_film.solo_stasera._DI_STASERA.sub(oggi, letti.frase)))
    if di_oggi.finiti:
        return finito.format(letti.citta, di_oggi.finiti)
    altro = {"chiesto": di_oggi.frase, "user_message": di_oggi.frase, "messages": [{"role": "user", "content": di_oggi.frase}], "detti_prima": [], "normale": True}
    nello_stato(altro, di_oggi)
    return f"{ancora.format(letti.citta, _l_ultimo(letti))}\n\n{resto}" if (resto := risposta(altro, di_oggi)) else ""


def risposta(stato: dict, letti: Letti) -> str:
    """L'elenco gia' scritto. "" = resta all'AI: vuole un consiglio, un confronto, altro oltre ai film."""
    sue = programma_film._sue(stato)
    lingua = note_tradotte.di_chi_legge(next((str(t) for chi, t in reversed(stato.get("detti_prima") or ()) if chi != "user"), ""), sue)
    frasi, altre, uno = _FRASI.get(lingua) or _FRASI["en"], _IN_FONDO.get(lingua) or _IN_FONDO["en"], len(letti.cinema) == 1
    if _UN_CONSIGLIO.search(letti.frase) or _QUANTO.search(letti.frase) or _che_genere(letti.frase):
        return ""
    if programma_film.solo_stasera._DI_STASERA.search(letti.frase) and not letti.finiti and _niente_li(letti._replace(frase="stasera")):
        return _stasera_no(stato, letti, lingua)
    if _VICINO_A.search(letti.frase):
        return _vicino_no(stato, letti, lingua)
    if not programma_film.gia_pronta(stato, una=uno, certa=True):
        return ""
    if letti.finiti:
        return altre[4].format(letti.citta, letti.finiti)
    buoni, giorno = programma_film._buoni(stato, sue)
    scelti = list(zip(buoni, programma_film._in_ognuno(buoni, sue)))
    suoi, tanti = programma_film._li_vuole(sue, programma_film._tutti_insieme(buoni)) == "suoi", len(letti.cinema) > nella_sua_citta.LI
    corpo = _per_film(scelti, lingua, suoi) if tanti else programma_film.elenco(scelti[0][1], lingua) if uno else programma_film._uno_sotto_l_altro(scelti, lingua)   # venti cinema uno sotto l'altro non si leggono
    e = {"": " e ", "en": " and ", "de": " und ", "fr": " et ", "es": " y ", "pt": " e "}.get(lingua, " and ")
    insieme = lambda nomi: ", ".join(nomi[:-1]) + (e if len(nomi) > 1 else "") + nomi[-1]  # noqa: E731
    prima, vuoti = ([] if tanti else [programma_film._il_cinema(p["titolo"]) for p, v in scelti if not v and programma_film._solo_prima(p["film"], sue) == si] for si in (True, False))
    in_fondo = [frase.format(insieme(list(nomi))) for frase, nomi in ((programma_film._STASERA_LI.get(lingua) or programma_film._STASERA_LI["en"], prima), (programma_film._NIENTE_LI.get(lingua) or programma_film._NIENTE_LI["en"], vuoti), (frasi[1], () if suoi or tanti else letti.senza), (frasi[0], letti.mancano)) if 0 < len(nomi) <= 6]
    in_fondo += [f for f, c_e in ((frasi[1].format(frasi[2].partition(" ")[2].format(len(letti.senza))), len(letti.senza) > 6 and not suoi and not tanti), (altre[0].format(len(letti.mancano)), len(letti.mancano) > 6), (altre[1].format(letti.citta, letti.di_quanti, len(letti.cinema)), letti.di_quanti), (altre[3], letti.iniziati), (frasi[5], letti.a_meta), (frasi[4].format(letti.citta), tanti and not suoi)) if c_e]
    sopra = [frasi[6].format(letti.citta)] if letti.in_provincia else [" ".join(altre[2].format(*x) for x in letti.altrove)] if letti.altrove else []
    return "\n\n".join([*sopra, _testa(buoni, sue, giorno, lingua, letti.altrove[0][1] if letti.altrove else letti.citta), corpo, *in_fondo])


def per_l_ai(stato: dict, letti: Letti, trame: dict[str, str] | None = None) -> str:
    """Gli stessi dati come risultati di una ricerca, per quando la risposta la deve scrivere l'AI. trame: di che cosa parlano (di_che_parlano)."""
    oggi, che_sono = programma_film._data((cerca_bene.oggi_da_lui().day, cerca_bene.oggi_da_lui().month)), {}
    for c in letti.cinema:
        che_sono |= {t: x for t in c.film if (x := c.che_sono.get(t) or _GENERI.get(cerca_bene._trattini(t)))}
    righe = [f"- Cinema a {letti.citta}, {oggi}: i film e gli orari veri di oggi, letti adesso ({u})" for u in dict.fromkeys((letti.url, *letti.anche))]
    di_sera = _di_sera(letti)   # «stasera»: con davanti anche quelli delle 16 li consigliava per la sera (31/12/2026, con un'AI vera)
    prima = {t for c in letti.cinema for t in c.film} - {t for f in di_sera for t in f}
    if not letti.finiti and _niente_li(letti):
        righe.append(f"All'ora che chiede l'utente oggi {'in questi cinema ' if letti.mancano or letti.a_meta or letti.di_quanti or letti.solo_uno and letti.senza else ''}non c'e' nessuno spettacolo: l'ultimo di oggi e' alle {_l_ultimo(letti)}. Dillo per prima cosa. Questi sono quelli delle altre ore.")
    if _VICINO_A.search(letti.frase):
        righe.append("Gli indirizzi dei cinema e le distanze qui non ci sono: non scrivere vie, minuti o chilometri, e non dire quali sono vicini: non lo sai, e va detto per prima cosa.")
    if letti.in_provincia:
        righe.append(f"A {letti.citta} non risultano cinema: questi sono quelli della provincia, dillo.")
    if len(letti.cinema) > nella_sua_citta.LI:
        righe.append(_per_film(list(zip(stato["programmi"].values(), di_sera)), "")[:9000])
    else:
        righe += [f"**{c.nome}**\n{programma_film.elenco(f)}" for c, f in zip(letti.cinema, di_sera) if f]
    generi = {t: ", ".join(dict.fromkeys(g.strip() for x in (che_sono.get(t), (trame or {}).get(t, "").partition(" minuti. ")[0] if " minuti. " in (trame or {}).get(t, "")[:90] else "") if x for g in x.split(",") if not re.search(r"\d", g)))
              for t in {*che_sono, *(trame or {})}}
    righe += (di_quello := _di_quel_genere(letti, di_sera, prima, generi))
    if prima and not (di_quello and _PER_BAMBINI.search(letti.frase)):   # a chi porta il figlio, quelli dei grandi non si nominano
        righe.append(f"Oggi, a un'altra ora, ci sono anche: {', '.join(sorted(prima)[:20])}.")   # detta cosi' perche' un'AI piccola la ricopia: «non li proporre», scritto all'utente
    if trame:
        trame = {t: x for t, x in trame.items() if not di_quello or t not in prima or t in "\n".join(di_quello)}
        righe.append("Che film sono, e di che cosa parlano:\n" + "\n".join(f"- {t}: {x}" for t, x in trame.items()))
        che_sono = {t: x for t, x in che_sono.items() if t not in trame and (not di_quello or t not in prima)}
    if che_sono:
        righe.append("Che film sono: " + "; ".join(f"{t} ({x})" for t, x in list(che_sono.items())[:40]))
    if letti.senza:
        righe.append(f"Di questi cinema oggi non si trovano gli orari, e se sono chiusi non si sa: {', '.join(letti.senza)}.")
    if letti.mancano:
        righe.append(f"La pagina di questi cinema adesso non si apre, dillo: {', '.join(letti.mancano)}.")
    if letti.a_meta:
        righe.append("A quest'ora il programma di oggi non e' ancora completo (si completa verso le 8): dillo.")
    if letti.di_quanti:
        righe.append(f"A {letti.citta} i cinema sono {letti.di_quanti}, e qui ci sono solo gli orari di {len(letti.cinema)}: dillo.")
    if letti.tolti:
        righe.append(f"Senza {', '.join(letti.tolti)}: l'utente non {'li' if len(letti.tolti) > 1 else 'lo'} vuole, non {'proporli' if len(letti.tolti) > 1 else 'proporlo'}.")
    righe += [f"{nome} e' a {paese}, non a {letti.citta}: dillo." for nome, paese in letti.altrove]
    if letti.iniziati:
        righe.append("Gli spettacoli gia' cominciati li ha tolti l'app: l'utente chiede di adesso.")
    if letti.finiti:
        righe.append(f"L'utente chiede di adesso, e oggi gli spettacoli sono gia' cominciati tutti, l'ultimo alle {letti.finiti}: dillo per prima cosa.")
    return ("Questi sono i cinema della sua citta', coi film e gli orari di oggi: rispondi con questi, a ogni cinema i suoi, e non mandare l'utente a guardarseli sul sito. Se chiede un consiglio, o un genere, scegli fra questi film e di' perche'. "
            "Film e orari che qui non ci sono non scriverli; se quello che chiede qui non c'e', dillo. Dei film di' solo quello che c'e' scritto qui, con parole tue: date d'uscita, seguiti e trame a memoria no; se di un film qui non c'e' di che cosa parla, di' solo il genere.\n" + "\n".join(righe))
