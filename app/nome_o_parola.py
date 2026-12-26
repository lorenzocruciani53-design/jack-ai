"""«Fammi i conti delle gomme» non parla della signora Conti, «che tipo di gomme» non parla della Tipo di Belli.

Il controllo indipendente (25/12/2026): a voce, senza maiuscole, bastava che una parola qualunque della richiesta stesse in una casella dell'elenco, e Jack apriva da solo la scheda di Franco Costa a chi chiedeva
«quanto costa l'abbonamento». Tante parole di tutti i giorni sono anche cognomi, nomi di persona o modelli di macchina: di quelle ci si fida solo se la frase le usa come un nome.

- un_nome(parola, testo, cella): in quella frase e' un nome? («la signora conti», «conti adele», «le gomme di belli», «la tipo», «costa ha pagato»);
- negato(nome, testo): «non Marta: Pia», «Marta Verdolini non c'entra».

Solo regole, senza AI. Le parole arrivano gia' minuscole e senza accenti (quale_riga.liscio)."""
from __future__ import annotations

import re

# Parole di tutti i giorni che sono anche cognomi, nomi di persona, citta' o modelli. Nel dubbio stanno qui: se la frase le usa come un nome valgono lo stesso.
DOPPIE = frozenset("""
tipo tipi punto punti uno una due polo golf idea ulisse stilo marea tema delta fiesta focus corsa astra meriva serie classe modello
conti conto costa costi coste pace forte forti marina marine marino rosa rose bianca bianco bianchi bianche nera nero neri nere rossa rosso rossi rosse verde verdi bruna bruno bruni brune bionda biondi biondo grigio grigi grigia viola azzurra azzurro celeste
bello bella belli belle bel buono buona buoni bono caro cara cari care dolce dolci amaro fresco freschi freddo caldo calda caldi secco secchi asciutto bagnato umile giusto giusti giusta santo santi santa sante beato beata
grande grandi piccolo piccola piccoli piccole basso bassa bassi alto alta alti lungo lunga lunghi longo corto corti stretto larga largo grosso grossi grossa magro magri grasso grassi pieno piena vuoto vecchio vecchia vecchi nuovo nuova nuovi nuove giovane giovani antico antichi
monte monti valle valli fiume fiumi lago laghi mare costiera serra serre orto orti campo campi prato prati bosco boschi selva colle colli piano piana riva sponda isola scoglio sasso sassi pietra pietre rocca rocco grotta grotte cava cave fonte fontana fontane pozzo pozzi
villa ville casa case chiesa chiese torre torri ponte ponti porta porte porto porti strada strade via vie piazza castello castelli palazzo palazzi muro muri cantina cantine bottega botteghe mulino molino fornaci fornace forno stalla capanna
greco greca greci romano romana romani romani toscano toscana lombardo veneziano genovese napolitano siciliano sardo calabrese pugliese abruzzese marchigiano tedesco tedeschi francese spagnolo inglese turco turchi
roma milano torino napoli palermo genova bologna firenze bari catania venezia verona messina padova trieste brescia parma modena prato ancona siena pisa trento bergamo ferrara ravenna latina lucca novara piacenza rimini salerno sassari foggia perugia terni pescara lecce aosta asti como cuneo
sole luna stella stelle cielo nuvola vento neve pioggia nebbia tempesta estate inverno primavera autunno aurora alba
fiore fiori fiorella gemma perla margherita giglio gigli foglia ginestra gelsomina iris ortensia edera oliva olive olivo mela mele pera pere pesca pesche limone limoni arancio arance uva fava fave ceci fagioli cipolla cipolle carota zucca grano farina pane latte miele sale pepe riso pasta vino
leone leoni gatto gatti cane cani lupo lupi volpe volpi volpini gallo galli gallina orso orsi toro tori bue agnello agnelli capra colombo colomba merlo merli falco falchi aquila grillo grilli formica farfalla mosca passero passeri tordo fagiano cavallo cavalli mulo cinghiale riccio ricci
barba barbe testa teste gamba gambe mano mani bocca fronte pelle cuore naso occhio occhi orecchio capo spalla piede piedi pelo dente denti
sarto sarti ferrari ferraro fabbro ferro ferri marinaio pastore pastori contadino barbiere barbieri medico medici notaio giudice giudici pittore cuoco cuochi maestro maestri mercante cacciatore pescatore pescatori soldato soldati guerra guerriero cavaliere cavalieri conte marchese duca re regina papa vescovo abate monaco frate prete
vita gioia letizia speranza fede grazia grazie vittoria gloria serena sereno chiara chiaro lieta allegra allegro amato amata amici amico benedetta benedetto benedetti angelo angeli pasqua pasquale natale domenica domenico sabato venerdi luglio agosto augusto aprile maggio giugno marzo mattina mattino sera notte giorno festa
martello catena corona corda spada lancia mina oro argento bronzo rame acciaio vetro carta penna pennello libro libri quadro quadri specchio lampada tavolo sedia letto cassa borsa sacco sacchi bandiera campana palla tazza bottiglia coltello forbici chiave chiavi
prima primo primi seconda secondo terza terzo quarta quinta ultima ultimo ultime prossima prossimo visita visite controllo controlli nota note lavoro lavori spesa spese pranzo cena gara corso corsi scuola ufficio negozio magazzino mercato giardino
aperto aperta chiuso chiusa pagato pagata libero libera liberi attivo attiva urgente normale pronto pronta fermo ferma mancante completo completa parziale totale mezzo mezza intero intera unico unica singolo doppio doppia tanto molto poco troppo sempre mai ancora bene male
cambio porto resta passa passo arrivo ritiro giro giri mando mandato vado metto levo levi porti conta conti segni segna tira tiri salva salvo salvi salvatore vinci vincenti diamante sperandio
mark bill rose will may june april august grant frank hope grace faith joy chip sue rich price king young long short brown white black green gray grey baker cook carter hill wood woods field fields lake rivers stone cash page day love good best small little strong sharp swift wise power church bishop pope rice berry cherry ford fox wolf bird fish major
klein gross lang kurz schwarz weiss braun koch bauer richter kaiser winter sommer herbst berg stein fuchs vogel engel sonntag freitag ernst
petit grand blanc noir roux marchand boulanger berger fontaine pierre claire
flores campos rios leon cruz santos reyes blanco rubio moreno delgado gordo vega paz luz pilar dolores mercedes consuelo angel domingo
""".split())
_PERSONA = r"(?:signor[aei]?|signorina|sig ?(?:ra|na)?|dottor(?:e|essa)?|dott ?(?:ssa)?|avv(?:ocat[oa])?|ing(?:egner(?:e|a)?)?|geom(?:etra)?|prof(?:essor(?:e|essa)?)?|maestr[oa]|client[ei]|pazient[ei]|soci[oa]|inquilin[oa]|condomin[oa]|fornitore|famiglia|ditta|impresa|cognome|nome|di nome|" \
           r"mr|mrs|ms|miss|frau|herrn?|monsieur|madame|mme|senora?|senhora?|don|donna|suor|nonn[oa]|zi[oa]|amic[oa]|colleg[ha]a?)"
# Le cose di qualcuno: «la scheda di conti», «l'appuntamento della costa». «Il numero di conti» no.
_DI_LUI = (r"(?:sched[ae]|gomme|pneumatic[oi]|appuntament[oi]|quot[ae]|fattur[ae]|ricevut[ae]|telefono|cellulare|macchin[ae]|auto|ordin[ei]|visit[ae]|pratic[ah]e?|abbonament[oi]|prenotazion[ei]|rig[ah]e?|post[oi]|turn[oi]|consegn[ae]|indirizz[oi]|mail|email|can[ei]|gatt[oi]|bici|rat[ae]|debit[oi]|pacc[oh]i?|"
           r"roba|tesser[ae]|iscrizion[ei]|certificat[oi]|ricett[ae]|camer[ae]|stanz[ae]|quell[aoei]|cas[ae]|figli[oa]?|mogli[e]|marito|mamma|madre|padre|papa|compleann[oi]|stipendi[oi]?|preventiv[oi]|contratt[oi]|document[oi]|cartell[ae]|dat[oi]|ferie|or[ae]|lezion[ei]|saldo|conto|bollett[ae]|"
           r"file|record|card|order|invoice|appointment|booking|phone|car)")
_FA = r"(?:ha|hanno|vuole|vorrebbe|deve|dovrebbe|mi ha|ci ha|gli|le|non ha|non viene|non vuole|arriva|viene|chiede|paga|paghera|ritira|passa a|e venut[oa]|e passat[oa]|e arrivat[oa]|e malat[oa]|e in ferie|si e|has|wants|is coming|paid|hat|a paye|ha pagado)"
_ARTICOLO = r"(?:la|lo|il|l|una?|the|der|die|das|le|el)"


def _pulito(testo: str) -> str:
    return " " + " ".join(re.sub(r"[^\w]+", " ", testo).split()) + " "


def un_nome(parola: str, testo: str, cella: str, riga: set[str] | frozenset = frozenset()) -> bool:
    """parola: gia' liscia, e sta nella richiesta. testo: la richiesta liscia. cella: la casella dove sta, liscia. riga: tutte le parole di quella riga. Tre lettere («ivo», «pia») sono poche: anche quelle devono essere usate come un nome."""
    if parola not in DOPPIE and len(parola) > 3:
        return True
    t, p, sue = _pulito(testo[:4000]), re.escape(parola), [x for x in re.findall(r"\w+", cella) if x != parola]
    if t.strip() == parola:   # ha risposto solo quello: «Quale?» «Costa»
        return True
    if len(re.findall(r"[^\W\d_]{2,}", cella)) >= 2:   # una persona, una ditta: «Belli Orazio»
        vicine = "|".join(map(re.escape, (x for x in sue if len(x) > 2)))
        return bool(vicine and re.search(rf" (?:{p} (?:{vicine})|(?:{vicine}) {p}) ", t) or re.search(rf" {_PERSONA} (?:di |del |della )?{p} ", t) or re.search(rf" {_DI_LUI} (?:di|del|della|dello|dell|d|of|von|de|du) {p} ", t)
                    or re.search(rf" (?:che|e|se|quando|anche|perche|that|and) {p} {_FA} |^ {p} {_FA} ", t) or _roba_sua(t, p, riga - {parola}))
    # una casella d'una parola sola, un modello o un posto: «la tipo», «con la polo». «Che tipo», «di tipo», «una polo nuova» no.
    return bool(re.search(rf" (?:la|lo|il|l|della|dello|del|sulla|sul|alla|al|dalla|dal|quell[oa]|quest[oa]|the|die|der) {p} ", t) or re.search(rf" quell[oa] (?:di|del|della) {p} ", t))


def _roba_sua(t: str, p: str, riga: set[str]) -> bool:
    """«La golf di costa»: golf e' un'altra casella della sua riga."""
    altre = "|".join(map(re.escape, sorted((x for x in riga if x.isalpha() and len(x) > 2), key=len)[:40]))
    return bool(altre) and bool(re.search(rf" (?:{altre}) (?:di|del|della|dello|dell|d|of|von|de|du) {p} ", t))


# Un posto o una ditta, non la riga: «Marina di Grosseto», «Forte dei Marmi». Col testo com'e' scritto, maiuscole comprese.
_UN_POSTO = re.compile(r"\b([A-ZÀ-Ý][^\W\d_]{2,20}) (?:di|del|dei|della|delle|degli|dello|d['’]|sul|sulla|in) ?([A-ZÀ-Ý][^\W\d_]{2,20})")
_DA_POSTO = frozenset("marina forte costa lido porto monte monti villa castello castel torre torri ponte valle piana riva riviera campo colle santa santo serra isola rocca san sant marine mare golfo passo piano borgo casale castelli bagni terme fonte lago cava".split())
_PLURALE = re.compile(r"(?:\b(?:i|gli|dei|degli|delle|nei|sui|due|tre|quattro|molti|tanti|questi|quei|quegli|miei|nostri|suoi|buon|buona|un|una|uno|qualche|nuova|nuovo|altra|altro)\s|\bun['’])$", re.I)


def maiuscolo(parola: str, testo: str) -> bool:
    """Scritta con la maiuscola, e' la persona? «Ho fatto i Conti», «Buona Pace», «Che tempo fa a Marina di Grosseto?» no. testo: com'e' scritto. Vale se almeno una volta e' un nome."""
    if parola not in DOPPIE:
        return True
    from .quale_riga import liscio
    volte = [m for m in re.finditer(r"\b[A-ZÀ-Ý][^\W\d_]{1,30}", testo[:4000]) if liscio(m[0]) == parola]
    if not volte:
        return True   # c'e' solo minuscola: decide un_nome
    posti = {m.start() for m in _UN_POSTO.finditer(testo[:4000]) if liscio(m[1]) in _DA_POSTO}
    return any(m.start() not in posti and not _PLURALE.search(testo[max(0, m.start() - 12):m.start()]) for m in volte)


_NON = r"(?:non|no|ne|tranne|eccetto|fuorche|invece di|invece che|invece della|invece del|anziche|not|nicht|pas|except|rather than)"
_POI_NON = r"(?:non (?:c entra(?:no)?|centra|e (?:lei|lui|quell[oa]|quest[oa])|lei|lui|serve)|no\b(?! (?:problem|pag)))"


def negato(nome: set[str], testo: str) -> bool:
    """«Verdolini, non Marta: Pia» con {marta}; «Marta Verdolini non c'entra» con {marta, verdolini}. testo: liscio. Tutte le volte che lo dice."""
    if not nome or len(nome) > 5:
        return False
    alt = "|".join(map(re.escape, sorted(nome, key=len, reverse=True)))
    t = _pulito(testo[:4000])
    volte = list(re.finditer(rf" (?:{alt})(?: (?:{alt})){{{len(nome) - 1}}}(?= )", t))
    return bool(volte) and all(re.search(rf" {_NON}(?: (?:e|la|il|lo|quell[oa]|di|del|della|per|con|a|al|alla|the|die|der|mrs?|signor[ae]?)){{0,3}}$", t[max(0, m.start() - 60):m.start()]) or re.match(rf" {_POI_NON}", t[m.end():m.end() + 40]) for m in volte)
