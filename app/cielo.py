"""Che tempo fara': le previsioni vere chieste prima dell'AI (24/12/2026).

«Domenica voglio fare la grigliata, si puo'?»: senza guardare, un'AI ha risposto «si', non e' prevista pioggia», e davano temporale. Quando la domanda parla del tempo, o di
una cosa da fare all'aperto in uno dei prossimi giorni, e il posto e' detto, il programma chiede le previsioni (strumenti.meteo) mentre si prepara il resto e le mette accanto
alla domanda, col giorno giusto gia' in cima. Al servizio meteo va solo il nome del posto. Se il posto non si sa, l'AI lo chiede: non lo indovina."""
from __future__ import annotations

import asyncio
import re
from datetime import date, datetime, timedelta
from typing import NamedTuple

from . import campi, conoscenti, manuale, strumenti, tempo

ASPETTA = 6.0   # secondi: il servizio risponde in mezzo secondo, ma se tace la risposta non lo aspetta
QUANTI = 7      # i giorni che si possono sapere, oggi compreso


class Cielo(NamedTuple):
    luogo: str            # "" se non si sa dove
    giorno: date | None   # il giorno di cui chiede, None se piu' d'uno («nei prossimi giorni»)
    ultimo: date          # fin dove servono le previsioni
    fuori: bool           # vuole fare qualcosa all'aperto


_DEL_TEMPO = re.compile(
    r"\bmeteo\b|\bche tempo (?:fa|fara|c'e|ci sara|mett(?:e|ono)|danno|hanno messo|e previsto|farebbe|trovo|troviamo)\b|\bprevisioni (?:del tempo|meteo|per (?:oggi|domani|il weekend|\w+di\b|sabato|domenica))|"
    r"\b(?:piove(?:ra)?|pioverebbe|piovera'|nevica|nevichera|grandina|grandinera|diluvia)\b|\b(?:c'e|ci sara|fa|fara|danno|mette|mettono|arriva|e previst[ao]|dan) (?:\w+ )?(?:pioggia|neve|sole|temporal[ei]|nebbia|brutto tempo|bel tempo|maltempo|grandine)\b|"
    r"\b(?:rischio|pericolo|probabilita) (?:di )?(?:pioggia|neve|temporal[ei]|grandine)\b|\b(?:fa|fara) (?:molto |tanto |piu |cosi )?(?:caldo|freddo|fresco|bello|brutto)\b|\bquant[ie] gradi (?:ci sono|fa|fara|ci saranno|c'e)\b|"
    r"\b(?:serve|prendo|porto|prendere|portare|metto) (?:\w+ )?(?:ombrello|l'ombrello|impermeabile|l'impermeabile)\b|\bl'ombrello\b")
_ALL_APERTO = re.compile(
    r"\b(?:grigliat\w+|barbecue|bbq|pic ?-?nic|scampagnat\w+|merenda al parco|all'apert\w+|in spiaggia|al mare|in piscina scoperta|al parco|al lago|in montagna|a sciare|sulla neve|trekking|escursion\w+|"
    r"camminata|passeggiata|a passeggio|giro in (?:bici\w*|moto|barca|vespa)|in bici(?:cletta)?|in moto|in barca|a pesca(?:re)?|a funghi|in campeggio|in tenda|a correre|"
    r"(?:stend\w+|lav\w+|asciug\w+) (?:\w+ ){0,3}?(?:bucato|panni|lenzuola|macchina|auto|moto|vetri|tappet\w+)|stendere|(?:tagli\w+|falci\w+) l'erba|falciare|(?:dipinger\w+|tinteggiar\w+|vernici\w+) (?:\w+ ){0,3}?(?:fuori|estern\w+|ringhier\w+|cancell\w+|persian\w+|facciat\w+|balcon\w+)|"
    r"festa in (?:giardino|terrazz\w+|cortile)|gita|mercatin[oi]|fuochi d'artificio)\b")
_IN_CASA = re.compile(r"\b(?:caldo|freddo|fresco|gradi) (?:qui )?in (?:casa|camera|ufficio|cucina|bagno|macchina|auto|classe|garage|cantina|mansarda|negozio|salotto)\b")
_CHIEDE = re.compile(r"\?|\b(?:si puo|posso|possiamo|conviene|che (?:dici|dite|ne dici|ne pensi)|secondo te|com'e|come sara|va bene|rischio|meglio|dimmi|sai|volevo sapere|vorrei sapere|consigli\w*)\b")
_DAL_VIVO = re.compile(r"\b(?:adesso|ora|oggi|stamattina|stamani|stasera|stanotte|stavolta|pomeriggio)\b")
_PIU_GIORNI = re.compile(r"\b(?:prossimi giorni|questi giorni|in settimana|questa settimana|tutta la settimana|settimana prossima|prossima settimana|nei giorni)\b")
_FINE_SETTIMANA = re.compile(r"\b(?:week ?-?end|fine settimana|finesettimana)\b")
_IL_NUMERO = re.compile(r"\b(?:il|per il|al) (?P<n>[12]?\d|3[01])\b(?! (?:euro|km|metri|persone|%|per cento|gradi|anni|ore|minuti))(?![:.,]\d)")
# «Perché piove?», «che tempo faceva nel 1985», «montare a neve», «pioggia acida»: non si guarda fuori.
_NON_E_FUORI = re.compile(r"\b(?:perche (?:piove|nevica|grandina|fa|c'e)|faceva|pioveva|nevicava|ha (?:fatto|piovuto|nevicato)|a neve|pioggia acida|come si (?:forma|dice)|significa|vuol dire|tradu\w+|in inglese|proverbio|poesia|"
                          r"analisi|che tempo (?:verbale|e il verbo)|scrivi\w*|racconta\w*|storia|favola|serra|frase|soggetto|verbo|impersonale|sinonim\w+|modo di dire|grammatica\w*|avverbi\w*|complement\w+)\b")

# «Casa piccola e piove: organizzami il pomeriggio», «cosa faccio se piove»: che tempo fa lo dice lui, e Jack gli chiedeva la citta' per controllare (1/1/2027).
_LO_DICE = re.compile(r"(?:(?<!dimmi)(?<!sapere)(?<!vedi)(?<!vedere)(?<!guarda)(?<!guardi)(?<!controlla)(?<!capire)(?<!sai)(?<!dirmi) se| e|,? ma|\b(?:siccome|visto che|dato che|poiche|quando|anche se|e se)) (?:oggi |fuori |qui |poi |invece )?"
                      r"(?:piove|nevica|diluvia|grandina|fa (?:\w+ )?(?:caldo|freddo|fresco|brutto|bello)|c'e (?:il )?(?:sole|brutto tempo|bel tempo|maltempo|nebbia|neve|temporale))\b(?! ?\?)")
_PREP = r"(?:a|ad|in|per|su|sul|sulla|sullo|verso|di|da|fino a|vicino a|dalle parti di|zona|provincia di)"
_CON_LA_MAIUSCOLA = re.compile(r"(?<![\w'’])(?P<prep>(?i:" + _PREP + r")) (?P<p>[A-ZÀ-Þ][\wà-ÿ'’-]*(?: (?:(?:di|del|della|dei|delle|sul|sulla|in|al|d['’]) ?)?[A-ZÀ-Þ][\wà-ÿ'’-]*){0,3})")
_SENZA_MAIUSCOLA = re.compile(r"\b(?P<prep>a|ad|in) (?P<p>[a-z'-]{3,}(?: (?:di|del|della|al|sul) [a-z'-]{3,})?)\b")
_NON_UN_POSTO = frozenset("""natale capodanno pasqua pasquetta ferragosto epifania befana carnevale halloween ognissanti immacolata vigilia lunedi martedi mercoledi giovedi venerdi sabato domenica
gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre jack whatsapp google instagram facebook amazon internet casa lavoro scuola ufficio vespa messa duomo piazza centro montagna spiaggia piscina mare parco""".split())
# I posti scritti in minuscolo: i capoluoghi e quelli dove si va di piu'. Gli altri si riconoscono se non sono una parola comune.
_POSTI = frozenset("""roma milano torino napoli palermo genova bologna firenze bari catania venezia verona messina padova trieste taranto brescia parma modena reggio perugia ravenna livorno cagliari foggia rimini
salerno ferrara sassari latina monza siracusa pescara bergamo forli cesena trento vicenza terni bolzano novara piacenza ancona andria arezzo udine pesaro lecce alessandria barletta pistoia pisa catanzaro lucca
brindisi treviso como varese caserta asti ragusa cremona cosenza pavia trapani massa carrara viterbo potenza crotone matera agrigento benevento campobasso isernia aosta savona imperia spezia cuneo biella vercelli
verbania lecco lodi mantova sondrio belluno rovigo gorizia pordenone siena grosseto prato macerata fermo ascoli rieti frosinone teramo chieti avellino enna caltanissetta nuoro oristano olbia sicilia sardegna
liguria toscana umbria calabria puglia abruzzo molise basilicata campania lazio marche veneto piemonte lombardia salento cilento versilia riccione jesolo cesenatico viareggio sorrento positano amalfi capri ischia
taormina cefalu gallipoli otranto vieste livigno cortina bormio madesimo courmayeur cervinia sestriere londra parigi madrid barcellona lisbona berlino vienna praga amsterdam bruxelles dublino atene budapest
varsavia cracovia istanbul marsiglia nizza valencia siviglia monaco zurigo ginevra lugano oslo stoccolma copenaghen helsinki reykjavik tenerife ibiza maiorca creta corfu santorini mykonos malta tokyo dubai miami""".split())

_INTORNO = frozenset(("italia", "italy", "sicilia", "sardegna", "liguria", "toscana", "umbria", "calabria", "puglia", "abruzzo", "molise", "basilicata", "campania", "lazio", "marche", "veneto", "piemonte", "lombardia", "friuli",
                      "friuli-venezia giulia", "friuli venezia giulia", "trentino", "alto adige", "trentino-alto adige", "emilia", "romagna", "emilia-romagna", "emilia romagna", "valle d'aosta", "francia", "spagna", "svizzera", "austria", "germania"))
_FESTA = re.compile(r"(?:santo stefano|san silvestro|san valentino|san giovanni|san martino|santa lucia|san giuseppe|san lorenzo)$")


# Una parola mai vista, con la maiuscola, puo' essere un posto o una persona: lo dicono le parole prima. Nel dubbio non e' un posto, e dove si va lo chiede l'AI.
_PRIMA_DI_UN_POSTO = {
    "da": re.compile(r"\b(?:part\w+|lontan[oaie]|km|chilometri)$"),
    "di": re.compile(r"\b(?:lag(?:o|hi|una)|mar[ei]|marin[ae]|port[oi]|cost[ae]|valli?|valle|mont[ei]|terme|comuni?|comune|citta|(?:spiagg|parc|mercatin|sagr|centr|stadi|aeroport|montagn|collin|isol|golf|borg|castell|fier|piazz|"
                     r"frazion|stazion|pist|pali|lungomar|rivier|perifer|dintorn|temp|mete|prevision|ciel|ordinanz|regolament|sindac|municipi|anagraf)\w*)(?: (?:di natale|storico|comunale|grande|vecchi[oa]|liber[oa]))?$"),
    "per": re.compile(r"\b(?:part|viagg|tren|vol[oi]|strad|temp|mete|prevision|dann|mett|piogg|neve|sole)\w*(?: da(?:l|lla)? [\w'-]+(?: [\w'-]+)?)?$"),
    "su": re.compile(r"\b(?:(?:temp|mete|prevision|piov|nevic|piogg|neve|sole|nebbi|ciel)\w*|fa|fara)$")}
# «Lo dico a», «porto il vino a», «insieme a»: dopo c'e' una persona.
_A_QUALCUNO = re.compile(r"\b(?:dic[oei]|dicono|diciamo|dett[oaie]|dir(?:e|o|gli|l[eoai]|glielo|gliela)|di(?:gli|lle|temi)|scriv\w+|scritt[oaie]|chied\w+|chiest[oaie]|telefon\w*|rispond\w+|rispost[oaie]|raccont\w+|spieg\w+|"
                         r"piac\w+|tocc\w+|ricord\w+|conferm\w+|insieme|accanto|davanti|grazie|auguri|"
                         r"(?:do|dare|darl[oaie]|dat[oaie]|ridar\w*|mand(?:o|a|i|are|iamo|at[oaie]|arl[oaie])|prest(?:are|iamo|at[oaie]|arl[oaie])|presto(?= (?:il|lo|la|i|gli|le|un[ao]?|l')\b)|regal\w+|consegn(?:o|are|iamo|at[oaie]|arl[oaie])|"
                         r"restitu\w+|propo(?:n|st)\w+|promett\w+|promess[oaie]|"
                         r"port(?:o|a|i|are|iamo|at[oaie]|arl[oaie])(?! (?:\w+ )?(?:signor|bambin|figli|nipot|can[ei]\b|gatt|nonn|genitor|famigli|mogli|marit|mamma|madre|papa|padre|ragazz|amic|client|class)))(?: [\w']+){0,3})$")
# «Da», «con», «a casa di», «la signora»: anche qui.
_DI_QUALCUNO = re.compile(r"\b(?:da|dal|dalla|dai|dagli|dalle|con|col|signora?|sig\.?|dott\.?|dottor|dottoressa|prof\.?|professor|avvocato|zi[ao]|nonn[ao]|"
                          r"(?:cas[ae]|fest[ae]|compleann[oi]|giardino|grigliat[ae]|matrimoni[oa]?|macchina|terrazz[oa]|cen[ae]|pranz[oi]|moglie|marito|figli[oa]|genitori|famiglia|villetta|cortile|orto|comunione|cresima|battesimo|laurea) "
                          r"d(?:i|el|ella|ei))$")
# «A casa Verdolini», «a trovare Verdolini», «Verdolini mi ha invitato»: il nome da solo, senza «di» o «da».
_E_LUI = re.compile(r"\b(?:trovare|cas[ae]|famiglia|signori|coniugi|fratelli|sorelle|cugin[oaie]|cognat[oaie]|collega|amic[oa]|matrimonio|nozze|villa)$")
_FA_QUALCOSA = re.compile(
    r"^(?: e (?:(?:il|la|sua|suo|i|le) )*[\w']+)? (?:(?:mi|ti|gli|le|vi) (?!conv|serv|bagn|piac|interess|sa\b|pare|sembra)\w+|ci (?:ha|hanno|aveva\w*|aspett\w+|ospit\w+|invit\w+|chiam\w+|port\w+|raggiung\w+|vien\w+|vengono|offr\w+|prest\w+|accompagn\w+|fa|manda|scrive|telefona)\b|"
    r"(?:ha|hanno|aveva) (?:detto|invitato|chiesto|scritto|prenotato|organizzato|comprato|bisogno|la|una|il|un|i|le)\b|(?:compi\w*|si (?:spos|laure|trasfer)\w+|inaugur\w+|festeggi\w+|ospit\w+|organizz\w+|invit\w+|traslo\w+|battezz\w+|gioc(?:a|ano)|corr(?:e|ono)|lavor(?:a|ano)|"
    r"aspett\w+|dice|dicono|vuole|vogliono|vorrebbe\w*|pensa\w*|chiede\w*|viene|vengono|arriva(?:no)?|parte|partono|torna(?:no)?|porta(?:no)?|monta(?:no)?|fa(?:nno)? (?:la|una|il|un|i|le)|sta(?:nno)? \w+ndo|da(?:nno)? una \w+|e (?:sua|suo|la|il|io|mio|mia))\b)")
# Davanti al nome di un posto: una preposizione, oppure niente («Vallerosa domani?», «meteo Vallerosa»). «Aiuto Verdolini a traslocare» e «Verdolini inaugura il negozio» no.
_QUANDO_E_TEMPO = (r"(?:domani|domattina|dopodomani|oggi|stasera|stanotte|stamattina|stamani|adesso|ora|ieri|(?:lune|marte|mercole|giove|vener)di|sabato|domenica|mattina|pomeriggio|sera|notte|week ?-?end|fine settimana|settimana|"
                   r"met(?:eo|o|io)|tempo|previsioni|temperatur\w+|pio(?:ve|ver|gg)\w*|nevic\w*|neve|sole|vento|nebbia|gradi|fa (?:freddo|caldo|bello|brutto)|fara)")
_DAVANTI_A_UN_POSTO = re.compile(r"(?:^|[\s(«\"])(?:a|ad|in|da|di|del|dello|della|dei|degli|delle|dell'|d'|verso|su|per|zona|al|allo|alla|ai|agli|alle|all'|nel|nello|nella|nei|negli|nelle|nell'|sul|sullo|sulla|sui|sugli|sulle|sull'|tra|fra|lungo|sopra|sotto|"
                                 r"vicino|oltre|citta|paese|comune|localita|frazione|destinazione|partenza|arrivo|tappa|\d{1,5}(?:/?[a-z])?)$")
_DA_SOLO_PRIMA = re.compile(rf"(?:^|^(?:(?:allora|scusa(?:mi|te|temi)?|ma|ed?|o|invece|quindi|ciao|ehi|senti|jack|ok|poi|salve|buongiorno|buonasera)[ ,]*){{1,3}}|[.,;:!?\n(«\"-]\s*|(?:^|\s){_QUANDO_E_TEMPO}(?: (?:e|o|ma|e a))?)$")
# Un indirizzo non e' un posto di cui si chiede il tempo: la via e il numero non servono e restano qui.
_UNA_VIA = re.compile(r"(?:bar|ristorante|trattoria|pizzeria|hotel|albergo|agriturismo|campeggio|studio|palestra|parrocchia|scuola|ospedale|stadio|ufficio|officina|via|viale|vicolo|piazza(?! (?:armerina|brembana|al serchio))|piazzale|piazzetta|largo|corso|contrada|localita|loc|frazione|fraz|strada(?! (?:in |san zeno))|traversa|salita|calle|rione|quartiere|"
                      r"condominio|residence|lungomare|lungolago|lungarno|lungotevere|v\.le|p\.zza|p\.le|c\.so|c\.da)\.? \S")
_DOPO_LA_VIA = re.compile(r"\b(?:via|viale|vicolo|piazza|piazzale|largo|corso|contrada|strada|lungomare|v\.|p\.zza|c\.so)\.? ?(?:(?:di|del|della|dei|degli|delle) )?$")
_NON_E_UN_NOME = re.compile(r"[\d@:]|\w{2}\.\w{2}|\bwww\b")
_FINO_AL_NUMERO = re.compile(r"^.*\d\S*(?: (?:[a-z]|bis|ter)(?= ))?", re.I | re.S)
_COMINCIA_UN_POSTO = re.compile(r"(?:san|santa|santo|sant'\w+|monte|castel\w*|porto|borgo|lago|val|valle|villa|isola|marina|torre|rocca|ponte|colle|campo|serra|riva|forte|costa|pieve|poggio|punta|cala)$")


def _e_un_posto(parole: list[str], prep: str, prima: str) -> bool:
    if parole[0] in _POSTI:   # «la laurea di Ginevra» e «vado da Ginevra Verdolini» no
        return parole[0] not in conoscenti.NOMI or not _DI_QUALCUNO.search(f"{prima} {prep}") or bool(_PRIMA_DI_UN_POSTO["da"].search(prima))
    if parole[0] in _NON_UN_POSTO or parole[0] in conoscenti.NOMI:
        return False
    if parole[0] in conoscenti.COGNOMI and (len(parole) < 2 or parole[1] in conoscenti.NOMI):   # «Forte dei Marmi», «Torre del Greco» restano posti
        return False
    if prep in _PRIMA_DI_UN_POSTO:
        return bool(_PRIMA_DI_UN_POSTO[prep].search(prima))
    return prep not in ("a", "ad") or not _A_QUALCUNO.search(prima)


def _davanti(testo: str, dove_e: int) -> str:
    return campi._piatto(testo[max(0, dove_e - 60):dove_e])


def dove(domanda: str) -> str:
    """Il posto che ha detto, com'e' scritto. "" se non c'e'. Una persona («da Marco», «da Verdolini») non e' un posto."""
    parte_da, da_qui = "", 0
    while m := _CON_LA_MAIUSCOLA.search(domanda, da_qui):
        parole, prep = campi._piatto(m["p"]).split(), campi._piatto(m["prep"])
        da_qui = m.start("p") + 1   # «i mercatini di Natale di Vallerosa»: dopo «Natale» si guarda ancora
        if parole and not _FESTA.match(" ".join(parole)) and not _UNA_VIA.match(" ".join(parole)) and _e_un_posto(parole, prep, _davanti(domanda, m.start())):
            if prep not in ("da", "provincia di"):
                return m["p"].strip(" '’-")
            parte_da = parte_da or m["p"].strip(" '’-")   # «parto da Bologna per Rimini», «in provincia di Cuneo a Vallerosa»: conta dove va
    t = campi._piatto(domanda)
    for m in _SENZA_MAIUSCOLA.finditer(t):
        parola = m["p"].split()[0]
        if parola in _POSTI:
            return m["p"] if len(m["p"].split()) > 1 and m["p"].split()[-1] not in manuale.vocabolario() else parola
    if _DEL_TEMPO.search(t):   # «che tempo fa a vallerosa?»: dopo aver chiesto del tempo, una parola che non e' di tutti i giorni e' un posto
        for m in _SENZA_MAIUSCOLA.finditer(t):
            parola = m["p"].split()[0]
            if len(parola) > 3 and parola not in manuale.vocabolario() and not _UNA_VIA.match(t, m.start("p")) and _e_un_posto([parola], m["prep"], _davanti(t, m.start())):
                return parola
    return parte_da


def _qualcuno(parola: str, detto: str, sola: bool) -> bool:
    """Nelle parole di chi scrive e' la persona da cui va, con cui sta o a cui lo dice, e mai un posto."""
    if len(parola) < 3 or parola in _POSTI:
        return False
    volte = [(_davanti(detto, m.start()), detto[m.end():m.end() + 60]) for m in re.finditer(rf"\b{re.escape(parola)}\b", detto)]
    lo_e = bool(volte) and sola and (parola in conoscenti.NOMI or parola in conoscenti.COGNOMI)   # «Brambilla ci ospita sabato»
    for v, dopo in volte:
        prima, _, prep = v.rpartition(" ")
        if _E_LUI.search(v) or _DI_QUALCUNO.search(v) and not (prep == "da" and _PRIMA_DI_UN_POSTO["da"].search(prima)) or prep in ("a", "ad") and _A_QUALCUNO.search(prima):
            lo_e = True
        elif prep in ("a", "ad", "in", "da", "verso", "su", "per", "zona"):
            return False
        elif _FA_QUALCOSA.match(dopo):
            lo_e = True
    return lo_e


def _se_e_un_posto(nome: str, detto: str) -> bool | None:
    """Il nome intero nelle parole di chi scrive: True se una volta sta dove sta un posto, False se sta sempre dove sta una persona. None se non l'ha scritto."""
    volte = [(detto[max(0, m.start() - 60):m.start()].rstrip(" "), detto[m.end():m.end() + 60]) for m in re.finditer(rf"(?<!\w){re.escape(nome)}(?!\w)", detto)]
    if not volte:
        return None
    for prima, dopo in volte:
        persona = _E_LUI.search(prima) or _DI_QUALCUNO.search(prima) and not (prima.endswith(" da") and _PRIMA_DI_UN_POSTO["da"].search(prima[:-3])) or _A_QUALCUNO.search(re.sub(r" ad?$", "", prima)) and re.search(r" ad?$", prima)
        if not persona and (_DAVANTI_A_UN_POSTO.search(prima) or _DA_SOLO_PRIMA.search(prima) and not _FA_QUALCOSA.match(dopo)):
            return True
    return False


_PAROLA = re.compile(r"[^\W_][\w'’-]*")
_parole = _PAROLA.findall


def _il_nome(pezzo: str, suo: str) -> str:
    """Il nome del posto in un pezzo di quello che ha scelto l'AI. "" se e' una persona, una via o un numero."""
    if re.search(r"\d", pezzo):   # «Via dei Tigli 12 Vallerosa» e «40121 Vallerosa» sono Vallerosa, e «Vallerosa 27 dicembre» anche
        dopo = _FINO_AL_NUMERO.sub("", pezzo).strip()
        pezzo = re.split(r"\d", pezzo, maxsplit=1)[0].strip() if campi._piatto(dopo).partition(" ")[0] in _NON_UN_POSTO else dopo
    piatto, parole = campi._piatto(pezzo), _parole(pezzo)
    if not parole or _NON_E_UN_NOME.search(piatto) or any(_UNA_VIA.match(piatto, m.start()) for m in re.finditer(r"\b\w", piatto)):
        return ""
    if piatto in _POSTI and piatto not in conoscenti.NOMI or len(parole) > 1 and _COMINCIA_UN_POSTO.match(campi._piatto(parole[0])):
        return pezzo
    if len(parole) > 6 or pezzo[0].islower() and campi._piatto(parole[0]) in manuale.vocabolario():   # una frase, non un nome
        return dove(pezzo)
    return "" if any(_qualcuno(campi._piatto(p), suo, len(parole) == 1) for p in parole) or _se_e_un_posto(piatto, suo) is False else pezzo


def solo_il_posto(luogo, *detto):
    """Il posto scelto dall'AI, senza le persone, le vie e i numeri: «da Verdolini a Bologna» e «Via dei Tigli 12, Bologna» sono Bologna. "" se non resta niente. detto: i messaggi di chi scrive."""
    if not isinstance(luogo, str) or not luogo.strip():   # un'AI puo' scrivere anche un numero o un elenco
        return "" if luogo and not isinstance(luogo, str) else luogo
    suo = campi._piatto("\n".join(d.split("\n\n[", 1)[0][:1500] for d in detto if isinstance(d, str)))   # senza le note del programma
    pezzi = [p.strip() for p in re.split(r"[,;()\[\]\n]+", luogo[:200]) if p.strip()]
    nomi = [n for p in pezzi if (n := _il_nome(p, suo))]
    if nomi and nomi == pezzi and len(luogo) <= 200:
        return luogo
    nomi = [n for n in nomi if not re.fullmatch(r"[A-Z]{2}", n)] or nomi   # «Vallerosa (BO)»
    if nomi:   # in un indirizzo la citta' viene per ultima, poi al massimo la regione o il Paese
        intorno = [n for n in nomi if campi._piatto(n) in _INTORNO]
        paesi = [n for n in nomi if n not in intorno]
        return ", ".join([next((n for n in paesi if campi._piatto(n) in _POSTI), paesi[-1])] + intorno if paesi else intorno)
    for m in _PAROLA.finditer(luogo[:200]):   # «via Roma 12» non e' Roma
        p = campi._piatto(m.group())
        if p in _POSTI and not _DOPO_LA_VIA.search(campi._piatto(luogo[:m.start()]) + " ") and _se_e_un_posto(p, suo) is not False:
            return m.group()
    return ""


SERVE_UN_POSTO = ("NON GUARDATO: per le previsioni serve solo il nome di una citta' o di un paese, non una persona, una via o un numero. Se l'utente l'ha detto, richiama lo strumento con quel nome e basta. "
                  "Se no, chiedigli in che citta' si va, e intanto rispondi a quello che si puo' dire senza le previsioni.")


def _giorni(t: str, domanda: str, oggi: date) -> tuple[date | None, date] | None:
    """(il giorno di cui chiede, l'ultimo che serve). None se non dice quando."""
    dette = [g for _, _, g, _ in tempo._date(domanda, oggi) if g >= oggi]
    if _FINE_SETTIMANA.search(t):
        domenica = oggi + timedelta(days=(6 - oggi.weekday()) % 7)
        return None, domenica
    if _PIU_GIORNI.search(t):
        return None, oggi + timedelta(days=QUANTI - 1)
    if dette:
        return (dette[0], dette[0]) if len(set(dette)) == 1 else (None, max(dette))
    if m := _IL_NUMERO.search(t):
        n = int(m["n"])
        for i in range(0, 32):
            if (oggi + timedelta(days=i)).day == n:
                return (oggi + timedelta(days=i),) * 2
    return (oggi, oggi) if _DAL_VIVO.search(t) else None


def cosa_guardare(domanda, adesso: datetime) -> Cielo | None:
    """Le previsioni da chiedere, o None se la domanda non parla del tempo che fara'."""
    if not isinstance(domanda, str) or not 8 <= len(domanda) <= 400:
        return None
    t = campi._piatto(domanda)
    del_tempo = bool(_DEL_TEMPO.search(_LO_DICE.sub(" ", t)))
    fuori = bool(_ALL_APERTO.search(t))
    if not (del_tempo or fuori) or _NON_E_FUORI.search(t) or _IN_CASA.search(t):
        return None
    quando = _giorni(t, domanda, adesso.date())
    if not del_tempo and not (quando and _CHIEDE.search(t)):   # «mi piace andare al mare a Rimini»: non chiede niente
        return None
    luogo = dove(domanda)
    if not del_tempo and not luogo:   # «domani al mare che mi porto?»: senza posto non serve chiederglielo per forza
        return None
    giorno, ultimo = quando or (adesso.date(), adesso.date() + timedelta(days=2))
    return Cielo(luogo, giorno, ultimo, fuori)


def quanti_giorni(c: Cielo, oggi: date) -> int:
    return max(3, min(QUANTI, (c.ultimo - oggi).days + 1))


async def guarda(c: Cielo, oggi: date) -> str:
    """La nota pronta: chiede le previsioni, se si sa dove e se il giorno non e' troppo lontano."""
    trovato = ""
    if c.luogo and not _troppo_lontano(c, oggi):
        try:
            trovato = await asyncio.wait_for(strumenti.meteo(c.luogo, quanti_giorni(c, oggi)), ASPETTA)
        except Exception:  # noqa: BLE001 — se il servizio non risponde Jack lo dice, e non indovina
            trovato = ""
    return nota(c, trovato, oggi)


def guardato(detto: str) -> bool:
    """Vero se nella nota ci sono le previsioni vere."""
    return "[Previsioni vere" in detto


def _troppo_lontano(c: Cielo, oggi: date) -> bool:
    return bool(c.giorno) and c.giorno > oggi + timedelta(days=QUANTI - 1)


_RIGA = re.compile(r"(?m)^- \w+ (?P<g>\d{1,2}) (?P<m>\w+): (?P<cosa>.*)$")
_PIOGGIA = re.compile(r"pioggia (\d+)%")
_BRUTTO = re.compile(r"temporale|pioggia forte|pioggia gelata|rovesci|neve|grandine")


def nota(c: Cielo, trovato: str, oggi: date) -> str:
    """Da mettere accanto alla domanda. trovato: quello che ha detto strumenti.meteo, "" se non ha risposto."""
    if not c.luogo:
        return ("\n\n[Nota dell'app, da seguire senza citarla: chiede del tempo e non dice dove. Se sai in che città è, usa lo strumento meteo; se no chiedigliela in una frase. "
                "Non dire che tempo farà senza averlo guardato.]")
    if _troppo_lontano(c, oggi):
        return (f"\n\n[Nota dell'app, da seguire senza citarla: le previsioni arrivano a una settimana e {tempo.giorno_scritto(c.giorno)} è più in là: digli che è presto per saperlo e quando guardare, "
                "e se serve di' com'è di solito in quel periodo, dicendo che è solo una media.]")
    if "Meteo per" not in (trovato or ""):
        perche = f"il servizio meteo non trova «{c.luogo}»" if "Non trovo" in (trovato or "") else "adesso il servizio meteo non risponde"
        return f"\n\n[Nota dell'app, da seguire senza citarla: {perche}. Dillo in una frase, senza dire che tempo farà: non lo sai. Poi rispondi al resto di quello che chiede.]"
    righe = {m["g"]: m[0][2:] for m in _RIGA.finditer(trovato)}
    sua = righe.get(str(c.giorno.day)) if c.giorno else ""
    for quanti, nome in ((0, "oggi"), (1, "domani"), (2, "dopodomani")):   # «domani mercoledì 30», e mercoledì 30 era oggi (30/12/2026)
        g = oggi + timedelta(days=quanti)
        trovato = re.sub(rf"(?m)^(- \w+ {g.day} \w+)(?=:)", rf"\1 ({nome})", trovato, count=1)
    fuori = [f"\n\n[Previsioni vere, chieste adesso al servizio meteo.\n{trovato}"]
    if sua:
        fuori.append(f"Il giorno di cui chiede: {sua}.")
        pioggia = int(m[1]) if (m := _PIOGGIA.search(sua)) else 0
        if c.fuori and (pioggia >= 50 or _BRUTTO.search(sua)):
            meglio = [r for g, r in righe.items() if g != str(c.giorno.day) and not _BRUTTO.search(r) and (not (p := _PIOGGIA.search(r)) or int(p[1]) < 35)][:2]
            fuori.append("Per una cosa all'aperto quel giorno NON va bene: diglielo subito, con la percentuale" + (f", e proponi un giorno migliore ({'; '.join(meglio)})." if meglio else ".") + " Al chiuso (garage, veranda, gazebo chiuso, tenda) non si griglia e non si accende niente: monossido.")
        elif c.fuori:
            fuori.append("Per una cosa all'aperto il tempo quel giorno va bene: diglielo, con la percentuale di pioggia." if pioggia < 35 else
                         "Per una cosa all'aperto è incerto: diglielo, con la percentuale, e consiglia di riguardare il giorno prima.")
    fuori.append("Rispondi con questi numeri, senza inventarne altri, e di' di che giorno parli.]")
    return "\n".join(fuori)
