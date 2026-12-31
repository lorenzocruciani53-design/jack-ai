"""«I prezzi li trovi su TicketOne», «non ho trovato un concorso aperto»: prima di dirlo Jack cerca ancora (28/12/2026).

Con un'AI vera: nove concerti con la data e un prezzo solo, e per gli altri «cerca il singolo artista»; un concorso scaduto da tre mesi dato per aperto, e poi «non ho trovato niente»; il telefono di una
farmacia scritto a memoria. Che cosa cercare lo sa scrivere un programma: una ricerca per ogni riga rimasta senza il dato che voleva l'utente, o la sua domanda detta in altri modi e col mese giusto.
Partono tutte insieme, in cinque secondi, senza chiederlo all'AI: lei risponde di nuovo con quello che hanno trovato. Una volta sola per richiesta.
- che_cosa():   che cosa manca alla risposta, e le ricerche per trovarlo;
- altri_modi(): le parole da chiedere a un'AI svelta, quando la domanda e' una sola;
- nota():       che cosa si dice a chi deve rifare la risposta.
Solo dopo una ricerca sul web: in una risposta fatta con la posta o coi file dell'utente le righe sono roba sua, e non escono. Solo regole, sul server."""
from __future__ import annotations

import dataclasses
import datetime
import itertools
import re
from typing import NamedTuple

from . import cerca_bene, cielo, da_cercare, giorno_giusto, lavoro_pc, lo_fa_jack, per_intero, recapiti_inventati, smista, solo_la_cosa, tappe

QUANTE = 5       # ricerche insieme, quando si leggono anche le pagine
PER_RIGA = 9     # e quando si cerca un dato solo per ogni riga: quelle durano due secondi
_I = re.IGNORECASE
_liscio = lo_fa_jack._liscio
_MESI = "|".join(cerca_bene._I_MESI)


class Dato(NamedTuple):
    chiede: re.Pattern   # come lo chiede l'utente
    c_e: re.Pattern      # com'e' scritto, quando c'e'
    parla: re.Pattern    # la frase della risposta che ne parla
    parola: str          # come si cerca


def _dato(chiede: str, c_e: str, parla: str, parola: str) -> Dato:
    return Dato(re.compile(chiede, _I), re.compile(c_e, _I), re.compile(parla, _I), parola)


# «Trovami tre telefoni sotto i 300 euro», «cambiare la batteria del telefono»: e' l'apparecchio, e un numero da chiamare non l'ha chiesto nessuno (30/12/2026: cinque ricerche per niente).
_UN_NUMERO = re.compile(r"\bnumer\w+|\b(?:il|al|col|con|loro|suo|e|o) (?:telefono|cellulare) (?:(?:di|del|della|dello|dei|delle|e|o|per (?:chiam|prenot|contatt|inform)\w+)\b|dell')|\b(?:col|con il|e il|dammi il|mi dai il|qual e il) (?:telefono|cellulare)\W*(?:$|[?.,!])|\btelefono (?:e|o) (?:indirizz|orari|mail|email|sito)\w*", _I)
_L_APPARECCHIO = re.compile(
    r"\b(?:un|che|quale|quali|dei|degli|questi|quei|quel|nuov[oi]|vecchi[oa]?|mi[oe]i?|miglior\w?|cambi\w+|compr\w+|vend\w+|ripar\w+|regal\w+|cerco|due|tre|quattro|cinque|\d{1,2}) (?:(?:nuovi?|bei|buoni?|buon|bel|altr[oi]) )?(?:telefon(?:o|i|ino|ini)|cellular[ei])\b(?! (?:di|del(?! 20\d\d)|della|a cui|dove|per (?:chiam|prenot|contatt)\w*)\b| dell')|"
    r"\b(?:telefon[oi]|cellular[ei]) (?:sotto|entro|usat|nuov|economic|cines|android|da \d|con (?:la |il |una |un |tant|buon|doppi|dual|schermo|batteria)|per (?:mi[ao]|anzian|bambin|nonn|giocar)|che (?:dur|fot|prend|cost)|pieghevol|miglior|rott|spent|lent|scaric)\w*|"
    r"\b(?:batteria|schermo|display|memoria|cover|custodia|caricator\w|caricabatterie|vetro|fotocamera|microfono|altoparlante|backup|foto|contatti|applicazioni|app) (?:del|al|dal|sul|per il|di un|nel) (?:(?:mi|tu|su|nuov|vecchi)o )?(?:telefon|cellular)\w*|"
    r"\b(?:il|sul|al|dal|nel) (?:(?:mi|su)o )?(?:telefono|cellulare) (?:non |si |e (?:rott|lent|bloccat|spent|cadut)|va |scatta|scalda)", _I)


class _IlNumero:
    """Vuole un numero di telefono, e non un telefono. Si usa come una ricerca gia' pronta."""

    def __init__(self, chiede: re.Pattern):
        self._chiede = chiede

    def search(self, f: str):
        m = self._chiede.search(f)
        return m if m and (_UN_NUMERO.search(f) or not _L_APPARECCHIO.search(f)) else None


# «Costa dodici euro», «apre alle nove»: a parole e' detto lo stesso.
_POSTI = (r"farmaci[ae]|guardia medica|dottor\w*|medic[oi]|dentist\w|veterinari\w?|clinic\w+|ospedal\w|ristorant\w+|pizzeri\w+|trattori\w+|osteri\w+|bar|hotel|albergh?[oi]|negozi\w?|officin\w|meccanic[oi]|gommist\w|idraulic[oi]|elettricist\w|fabbr[oi]|parrucchier\w|uffici\w?|sportell\w|"
          r"questur\w|commissariat\w|carabinier\w|prefettur\w|polizia|vigili|municipi\w|tribunal\w|anagrafe|consolat\w|ambasciat\w|palestr\w|piscin\w|agenzi\w|avvocat[oi]|notai?o?|commercialist\w|supermercat\w|benzinai\w?|distributor\w|assistenza|museo|cinema|teatro|scuola|comune|biblioteca|stazione|pharmac\w+|doctors?|dentists?|restaurants?|shops?|stores?|plumbers?|hospitals?")
_NUMERO = (r"(?:un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici|quattordici|quindici|sedici|diciassette|diciotto|diciannove|(?:vent|trent|quarant|cinquant|sessant|settant|ottant|novant)\w{1,10}|\w{0,10}cento\w{0,14}|mille|\w{2,14}mila|"
           r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty)")
# «Museo Egizio 9–20», «lun 9–14»: un orario scritto cosi' e' un orario (30/12/2026: Jack l'aveva dato, e l'app aggiungeva in fondo righe a caso «con gli orari»). «6–12 anni», «10–12 gennaio», «9–20 €» no.
_NON_ORE = rf"(?![\d%]|[:.,/-]\d| ?(?:€|euro\b|eur\b|\$|£|°|ann[io]\b|giorn[io]\b|settiman|mes[ei]\b|minut|min\b|person|partecipant|post[io]\b|pezz[io]\b|pagin|punt[io]\b|grad[io]\b|km\b|kg\b|cm\b|mm\b|m\b|gb\b|volte\b|years?\b|days?\b|people\b)| (?:di )?(?:{_MESI})\b)"
_ORE_COSI = (rf"(?<![\d.,:/€$£'-])(?<!eta )(?<!eta: )(?:0?[5-9]|1[0-7])(?:[:.][0-5]\d)? ?[-–—] ?(?:1[2-9]|2[0-4])(?:[:.][0-5]\d)?{_NON_ORE}|"
             rf"\b(?:orari\w{{0,2}}|apert\w|apr\w{{1,3}}|chiud\w{{1,3}}|lun(?:edi)?|mar(?:tedi)?|mer(?:coledi)?|gio(?:vedi)?|ven(?:erdi)?|sab(?:ato)?|dom(?:enica)?|feriali|festivi|weekend|mattin\w|pomeriggi\w|hours|open|mon(?:day)?|tue(?:s(?:day)?)?|wed(?:nesday)?|thu(?:rs(?:day)?)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)\b[^€$£\d]{{0,24}}(?:[01]?\d|2[0-4])(?:[:.][0-5]\d)? ?[-–—] ?(?:[01]?\d|2[0-4])(?:[:.][0-5]\d)?{_NON_ORE}|\b(?:[01]?\d|2[0-3]) ?h(?:[0-5]\d)? ?(?:[-–—]|a) ?(?:[01]?\d|2[0-4]) ?h")   # «de 10h à 18h»
_DATI = (
    _dato(r"\bquant[oi] (?:mi |ci |ti )?(?:cost|veng|vien|si paga|si spende|pago\b|paghiamo|paga\b|spendo\b|spendiamo)\w*|\bprezz\w+|\bcost[oi]\b|\btariff\w+|\bhow much\b|\bprices?\b|\bcuanto (?:cuesta|vale)\w*|\bprecios?\b|\bcombien\b|\bprix\b|\bwie ?viel\b|\bpreise?\b|\bquanto custa\w*|\bprecos?\b",
          rf"\d\s?(?:€|euros?\b|eur\b|\$|usd\b|£|chf\b|dollari\b|sterline\b)|(?:€|£|\$|\beur|\bchf)\s?\d|\b{_NUMERO} (?:euros?|dollari|dollars|sterline|pounds)\b|\b(?:cost|vien)\w* (?:solo |circa |da |di |in tutto |a |it |is )?\d|\bprezzo\W{{1,4}}(?:\w{{1,8}} )?\d|\bgratis\b|\bgratuit\w{{1,3}}\b|\bingresso libero\b|\bfree\b|\bkostenlos\b",
          r"\bprezz\w+|\bcost(?:o|i|a|ano)\b|\btariff\w+|\bbigliett\w+|\bprices?\b|\btickets?\b|\bprecios?\b|\bprix\b|\bpreise?\b|\bprecos?\b", "prezzo"),
    _dato(r"\borari[oi]?\b|\ba che or[ae]\b|\bquando (?:apr|chiud|inizi|cominci)\w*|\bwhat time\b|\b(?:opening )?hours\b|\bshowtimes?\b|\ba que hora\b|\bhorarios?\b|\ba quelle heure\b|\bhoraires?\b|\buhrzeit\w*|\boffnungszeit\w*",
          rf"(?<![€$£] )(?<![€$£])\b\d{{1,2}}[:.]\d{{2}}\b(?!\s?(?:€|euro|\$|£))|\b(?:alle|ore|dalle|h) ?\d{{1,2}}\b|\b\d{{1,2}} ?(?:am|pm|uhr)\b|\b(?:alle|dalle|all'|ore|at) ?(?:{_NUMERO}|mezzogiorno|mezzanotte|noon|midnight)\b|\b(?:a|da) (?:mezzogiorno|mezzanotte)\b|"
          r"\b(?:e|sono|resta(?:no)?|rimane|rimangono|is|are|tutto il giorno|domani|oggi|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica) (?:sempre |anche )?(?:chius[oaie]|closed)\b|\bh ?24\b|\b24 ?(?:h|ore|hours)\b|\bsempre apert\w\b|" + _ORE_COSI, r"\borari[oi]?\b|\bhours?\b|\btimes?\b|\bhorarios?\b|\bhoraires?\b|\bzeiten\b", "orari"),
    _dato(r"\bquando scad\w*|\bscadenz\w+|\bentro quando\b|\bdeadline\b|\bfecha limite\b|\bdate limite\b|\bprazo\b", rf"\b\d{{1,2}}[/.]\d{{1,2}}[/.]\d{{2,4}}\b|\b\d{{1,2}}°? (?:{_MESI})\b", r"\bscad\w+|\bdeadline\b|\blimite\b|\bprazo\b", "scadenza"),
    # «Il numero di iscritti», «il numero del volo»: non e' un telefono (29/12/2026).
    _dato(rf"\btelefon\w+|\bcellulare\b|\bnumero verde\b|\bnumero (?:(?:del|della|di|dei|per) |dell')(?:(?:\w{{1,14}} ){{0,2}}?(?:{_POSTI})|(?:prenot|chiam|contatt|inform|parl)\w+)\b|\b(?:il|loro|suo|dammi il|un) numero(?=\W*(?:$|[?.,!]| e\b| o\b))|\bcontatt\w+|\brecapit\w+|\bphone\b|\bcontact\w*|\btelephone\b", r"\d(?:[ ./-]{0,2}\d){6,13}", r"\btelefon\w+|\bnumer\w+|\bcontatt\w+|\brecapit\w+|\bphone\b", "telefono"),
    _dato(r"\bindirizz\w+(?! (?:e-?mail|mail|di posta|web|internet|ip|del sito|pec|url)\b)|\bdove si trova\w*|\baddress\w*|\bdireccion\w*|\badresse\w*|\bendereco\w*", r"\b(?:via|viale|piazza|piazzale|corso|largo|vicolo|strada|street|road|avenue|rue|calle|avenida)\b", r"\bindirizz\w+|\baddress\w*|\badresse\w*", "indirizzo"),
)

_DATI = tuple(d._replace(chiede=_IlNumero(d.chiede)) if d.parola == "telefono" else d for d in _DATI)
# «Mi serve un idraulico a Lecce», «conosci qualcuno che ripara le lavatrici a Bari?»: il telefono non l'ha nominato, ma senza non se ne fa niente (30/12/2026).
_SI_CHIAMA = re.compile(r"\b(?:mi serve|ci serve|cerco|cerchiamo|conosci|trovami|trovaci|consigliami|ho bisogno di) (?:\w+ ){0,2}?(?:qualcuno che|chi (?:mi |ci )?(?:ripar|aggiust|sistem|mont|install|pul|tinteggi|sgomber)\w*|"
                        r"(?:idraulic|elettricist|fabbr|tecnic|muratore?|imbianchin|falegnam|caldaist|antennist|spurg|vetrai|giardinier|badant|baby ?sitter|colf|dogsitter)\w*)", _I)

_ALTROVE = re.compile(r"\b(?:l[oaie]|si) (?:trov|ved|legg|consult|controll|verific|scopr)\w*|\b(?:sono|e|siano) (?:disponibil|consultabil|indicat|visibil|riportat|pubblicat|reperibil)\w* (?:solo |soltanto |direttamente )?(?:su|sul|sui|sulla|sulle|nei|nel|nella|presso|in)\b", _I)
_NON_C_E = re.compile(r"\bnon (?:(?:l[ioae]|ne|ci|si|mi|viene|vengono|ancora|sempre|mai) ){0,3}(?:e |sono |ho |ha |hanno |e' )?(?:ancora |sempre )?(?:indic|riport|specific|disponibil|pubblic|present|visibil|elenc|scritt|dichiar|mostra|trov|vist|reperi|conferm|not[oi]\b|so\b)\w*|"
                      r"\bsenza (?:il |i |un |alcun )?(?:prezz|orari|scadenz)\w*|\bn/?d\b|\bsconosciut\w+|\bnot (?:listed|shown|available|found|indicated|specified|published|stated)\b", _I)
# Una riga che dice com'e' fatta la cosa di sopra («Luogo: Unipol Dome») non e' un'altra cosa da cercare.
_ETICHETTA = re.compile(r"^\W*(?:luogo|dove|quando|dat[ae]|giorn[oi]|or[ae]|orari[oi]?|bigliett\w{1,2}|prezz\w{1,2}|cost[oi]|tariff\w|indirizz\w{1,2}|telefon\w{1,2}|contatt\w|sit[oi]|link|font[ei]|stato|scadenz[ae]|ente|profilo|durata|genere|eta|voto|not[ae]|descrizione|disponibilita|requisiti|posti|"
                        r"come \w+|apertura|chiusura|servizi|venue|prices?|address|phone|hours|website|source|when|where|notes?|tel|cell(?:ulare)?|fax|e-?mail|mail|pec|whatsapp|segreteria|partenza|arrivo|iscrizioni)\b[^:|\n]{0,24}:", _I)
_E_UNA_FRASE = re.compile(r"^(?:puoi|devi|se|per|quando|non|ti|ci|vuoi|dimmi|ecco|posso|ho|sono|you|if|to|when|do|does|don't|not|confronta|cerca|cercami|apri|mostra(?:mi)?(?!\s(?:d(?:i|el|ello|ella|ei|egli|elle)\b|d['’]))|guarda|vai|clicca|scegli|trova(?:mi)?|chiedi|scrivi(?:mi)?|manda(?:mi)?|scarica|prenota|compra|controlla|verifica|"
                          r"nome e cognome|data e firma|compare|find|open|show|check|see|book)\b|\b(?:dimmi|ho (?:lett|trovat|cercat|guardat)\w*|vuoi che|se vuoi|vedi sopra)\b", _I)
# «Telefona alle 2-3 più comode e chiedi se hanno posto», «Alternativa pratica: …»: e' un consiglio, e l'app andava a cercarne il prezzo (30/12/2026, con un'AI vera). «Prova a prendermi», «Porta Venezia», «Visita guidata» sono cose.
_UN_CONSIGLIO = re.compile(r"^\W*(?:telefona(?:re|gli|le)?|chiama(?:re|l[ieo]|tel[ie])?(?: (?:prima|subito|direttamente|il (?:numero|centralino)|i|le|gli|loro))?(?=\W|$)(?! (?:il mio|me|mi))|contatta(?:re|l[ieo])?|valuta(?:re)? |considera(?:re)? |ricorda(?:ti|re)?\b|(?:si|ti|vi) (?:consigli|raccomand|suggeri|ricord|segnal|preg)\w{1,6}\b|tieni (?:conto|presente|a mente)|evita(?:re)? (?:di|i|le|il|la|gli|lo)\b|"
                          r"preferisci |punta su|aspetta (?:a|di|che)|passa (?:da|dal|dalla|direttamente|prima) |visita (?:il sito|la pagina|i|le|gli) |prova (?:anche |ancora )?(?:a (?:cerc|chied|chiam|guard|telefon|contatt|scriv|sent)|con |su )|fai (?:un|una|attenzione|presto)\b|usa (?:il|la|un|una|i|le) |leggi (?:il|la|le|gli|i|bene|prima|anche|sempre) |porta con te|meglio (?:chiam|telefon|prenot|andare|verific|se)|"
                          r"call (?:the|them|ahead|to|and|at|before|first) |ask |contact (?:the|them) |try (?:to|a|the|calling|asking)|consider |remember |avoid |"
                          r"(?:(?:il mio |un |un' ?|una |altr[ao] |l' ?)?(?:alternativ[ae]|consigli[oa]?|suggeriment[oi]|trucc[oh]\w?|soluzion[ei] (?:pratic|alternativ|miglior|economic|rapid|veloc|semplic|consigliat)\w*|avvertenz[ae]|in piu)\b[^:–—\n]{0,30}(?:[:–—]|$)|(?:nota(?: bene)?|n\.? ?b\.?|bonus|promemoria|tips?|notes?) ?(?:[:–—]|$)))", _I)
_LINEA = re.compile(r"^[\s|:\-]{3,}$")
_LINK = re.compile(r"https?://[^\s<>()\[\]«»|]{1,300}|\bwww\.[^\s<>()\[\]«»|]{1,300}", _I)
_SEGNI = re.compile(r"[*_`#«»“”\"\[\]()|<>~]+")


# «🎸 5 febbraio», «(30 km)», «da confermare»: a un motore di ricerca non servono (29/12/2026).
_FACCINE = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u23FF\u2460-\u24FF\u25A0-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]+")
_UNA_DESCRIZIONE = re.compile(r"\((?=[\sa-zà-ú\d~+])[^()\n]{0,160}\)")   # «(Museo del Cinema)», «(Alcatraz)»: quello e' un altro nome, e resta
_NON_SI_SA = re.compile(r"(?:(?<=[–—|:;,])|^)\s*(?:da (?:confermare|definire|verificare|comunicare|annunciare)|non (?:ancora )?(?:indicat|disponibil|specificat|pervenut|comunicat|trovat|not)\w*|n\.?\s?/?\s?d\.?|n/a|tba|tbd|sconosciut\w+|in arrivo|"
                        r"not (?:listed|available|shown)|[-–—?]+)\s*(?=[–—|;,]|$)", _I)


def _pulita(riga: str) -> str:
    senza = re.sub(r"\s*\|\s*", " – ", _LINK.sub(" ", re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+", "", riga[:600])).strip().strip("|"))
    senza = _NON_SI_SA.sub(" ", _UNA_DESCRIZIONE.sub(" ", _FACCINE.sub(" ", senza)).replace(" @ ", " – "))
    return " ".join(_SEGNI.sub(" ", senza).split()).strip(" -–—:,;.·")


# Accanto al nome ci puo' stare l'indirizzo, o quando e' aperto: «**Centro Nuoto Lecce** (Via di Ussano 55)», «**Palazzo Reale** — sabato e domenica 10–19:30» (30/12/2026).
_TESTA = re.compile(r"^\s{0,3}(?:(?P<voce>\d{1,2}[.)]|[-*•])\s+)?(?:\*\*|__)(?P<nome>[^*_\n]{3,90})(?:\*\*|__)\s{0,3}:?(?P<accanto>\s{0,3}(?:\([^()\n]{2,90}\)|[–—-]\s[^\n]{2,90}|[^\w\s()*:–—-]{1,8}))?\s*$|^\s{0,3}#{2,6}\s+(?P<titolo>\S[^\n]{2,90})$|^\s{0,3}(?P<numero>\d{1,2}[.)])\s+(?P<cosa>[^:|\n]{3,90}):?\s*$")
_NON_UNA_COSA = re.compile(r"^\W*(?:numero verde|suggeriment\w+|font[ei]|not[ae]|riepilogo|riassunto|in (?:sintesi|breve|pratica|alternativa)|consigli\w*|informazioni|come|cosa|che cosa|perche|attenzione|altr[eio]|conclusion\w+|prezz\w+|orari\w?|cost[oi]|dove|quando|quant[oaie]|contatt\w|"
                           r"concert\w|event\w|risultat\w|summary|tips|sources?|notes?)\b", _I)


_LEGA = r"(?:(?:di|del|dello|della|dei|degli|delle|da|dal|dalla|al|alla|e|ed|il|la|lo|i|gli|le|the|of|and|de|du|des|el|los|las|von|der|die|das)\s|[ldn]['’])"
_COL_NOME = re.compile(rf"(?!(?i:vicin[oa]|con|a|ad|per|senza|davanti|accanto|dietro|sopra|sotto|fuori|dentro|lungo|tra|apert[oa]|chius[oa]|via|viale|piazza|largo|vicolo|metro|fermata|zona|quartiere)\b)[A-ZÀ-Þ][\w'’&.]{{0,30}}\s{{1,3}}{_LEGA}{{0,3}}[A-ZÀ-Þ][\w'’&]{{0,30}}[a-zà-ú]")   # «Hotel Verdolini», «Osteria del Porto»; «Scuola di sport», «Vicino al Duomo» no
_UN_GIORNO = re.compile(rf"\b\d{{1,2}}°? (?:{_MESI})\b|\b\d{{1,2}}/\d{{1,2}}\b", _I)
_COI_DUE_PUNTI = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+(?:\*\*|__)[^*_\n]{2,60}(?::\s?(?:\*\*|__)|(?:\*\*|__)\s?:)")
_CONTATTO = re.compile(r"^\W*(?:(?:tel|telefon\w|cell(?:ulare)?|e-?mail|mail|pec|whatsapp|indirizzo|segreteria|address|phone)\b(?:[^:|\n]{0,24}:|\W{0,4}\d)|\+?\d(?:[ ./-]{0,2}\d){6,13}\W*$|\S{2,40}@\S{3,40}\W*$)", _I)
_UNA_VIA = re.compile(r"(?:Via|Viale|Piazza|Piazzale|Corso|Largo|Vicolo|Strada)\s(?:[a-zà-ú']{1,6}\s){0,2}[A-ZÀ-Þ0-9][^:\n]{1,50}\d")   # «Corso per bambini dai 4 anni» no
_SOLO_QUANDO = re.compile(rf"\W{{0,9}}(?:(?:{_MESI}|(?:luned|marted|mercoled|gioved|venerd)i|sabato|domenica|oggi|domani|domattina|dopodomani|stasera|mattin[ao]|pomeriggio|sera|notte|weekend|fine settimana|settimana|mese|ore|dalle|alle|al|dal|il|di|e|questo|questa|prossim[oa]|20\d\d|\d{{1,2}})\b\W{{0,9}})+", _I)


def _che_sono(voci: list[str], titolo: str = "") -> str:
    """Le voci sotto a un titolo. "cose": sotto a «Vicino alla stazione» ci sono tre alberghi, sotto a «Palazzo Reale» cinque mostre coi loro giorni. "dettagli": sotto a «Centro Nuoto Lecce» la segreteria, il telefono, i corsi, e
    l'app ne cercava il prezzo una per una (30/12/2026). "" = non si capisce."""
    if voci and _SOLO_QUANDO.fullmatch(_liscio(titolo)):   # «**Sabato 3 gennaio**», e sotto quello che c'e' quel giorno
        return "cose"
    contatto = [bool(_CONTATTO.match(re.sub(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+", "", _liscio(v))) or _UNA_VIA.match(_pulita(v))) for v in voci]
    detta = [c or bool(_ETICHETTA.match(_liscio(v))) for c, v in zip(contatto, voci)]
    nomi = sum(not e and (bool(_COL_NOME.match(_pulita(v))) or _una_cosa(v) and not (any(detta) and _COI_DUE_PUNTI.match(v) and not _UN_GIORNO.search(_liscio(v)))) for e, v in zip(detta, voci))
    if nomi * 2 > len(voci) or len(voci) > 1 and not any(detta) and sum(bool(_UN_GIORNO.search(_liscio(v))) for v in voci) * 2 > len(voci):
        return "cose"
    di_uno = bool(_COL_NOME.match(_pulita(titolo))) and any(len(re.findall(r"[^\W\d_]{2,}", _pulita(v))) > 1 for v in voci)   # «**Hotel Verdolini**», e sotto «Colazione inclusa»; non «**Palazzo Reale**», e sotto «Matisse» e «Boldini»
    return "dettagli" if voci and not nomi and (di_uno or any(contatto) or sum(detta) * 2 >= len(voci)) else ""


def _il_titolo_di(riga: str) -> str:
    """Il nome in grassetto della riga che sta sopra a delle voci, o la riga stessa se e' un nome e basta: «Centro Nuoto Lecce (Via di Ussano 55)»."""
    if m := re.search(r"(?:\*\*|__)([^*_\n]{3,60})(?:\*\*|__)", riga):
        return m[1]
    nuda = _pulita(re.sub(r"\([^()\n]{0,90}\)", " ", riga))
    return nuda if _SOLO_QUANDO.fullmatch(_liscio(nuda)) or _COL_NOME.match(nuda) and len(nuda.split()) <= 6 and not re.search(r"[.!?]\W*$", riga) and not _E_UNA_FRASE.search(_liscio(nuda)) else ""


def _di_chi_sono(righe: list[str]) -> dict[int, list[int]]:
    """{riga: le voci che le stanno sotto}: quelle piu' rientrate, i trattini sotto a un numero, o l'elenco sotto alla frase che lo presenta."""
    fuori, rientro = {}, lambda k: len(righe[k]) - len(righe[k].lstrip())
    voce = [bool(lo_fa_jack._VOCE.match(r)) and "|" not in r[:3] for r in righe]
    for j in range(1, len(righe)):
        for k in range(j - 1, max(-1, j - 40), -1) if voce[j] else ():
            if not righe[k].strip():
                if not k or not righe[k - 1].strip():   # una riga vuota puo' stare fra le voci, o sotto alla frase che le presenta; due no
                    break
            elif voce[k] and (rientro(k) < rientro(j) or rientro(k) == rientro(j) and righe[k].lstrip()[0].isdigit() and not righe[j].lstrip()[0].isdigit()) or not voce[k] and rientro(k) <= rientro(j):
                fuori.setdefault(k, []).append(j)
                break
    return fuori


def _a_gruppi(righe: list[str]) -> list[tuple[str, str]]:
    """«**Editors**», e sotto «- Dove: Alcatraz», «- Quando: 3 febbraio»: una cosa sola, scritta su piu' righe. [(il nome e il giorno, tutto quello che ne dice)]; [] se la risposta non e' fatta cosi'."""
    teste = []
    for i, r in enumerate(righe[:-1]):
        if not (m := _TESTA.match(r)):
            continue
        if m["voce"] or m["numero"]:   # «1. **Editors**»: di sotto ci vuole una riga che gli sta sotto
            sua = re.match(r"\s{2,}\S", righe[i + 1]) or re.match(r"\s*[-*•]\s", righe[i + 1]) and not _TESTA.match(righe[i + 1])
            if m["accanto"] and not (m["voce"][0].isdigit() and re.match(r"\s*[-*•]\s", righe[i + 1])):   # «- **Editors** – Alcatraz», e sotto «- Sfera Ebbasta»: sono due voci
                sua = len(righe[i + 1]) - len(righe[i + 1].lstrip()) > len(r) - len(r.lstrip())
        else:
            sua = (dopo := next((x for x in righe[i + 1:i + 3] if x.strip()), "")) and not _TESTA.match(dopo)
        if sua:
            teste.append((i, m["nome"] or m["titolo"] or m["cosa"]))
    gruppi, sotto = [], []
    for (i, nome), fine in zip(teste, [i for i, _n in teste[1:]] + [len(righe)]):
        corpo = []
        for x in righe[i + 1:fine]:
            if not x.strip() and corpo:
                break
            corpo += [x] if x.strip() else []
        nome = _pulita(_L_INDIRIZZO.sub("", nome))
        if len(re.findall(r"[^\W\d_]{3,}", nome)) and not _NON_UNA_COSA.match(_liscio(nome)) and not _E_UNA_FRASE.search(_liscio(nome)) and "?" not in nome and not _SOLO_QUANDO.fullmatch(_liscio(nome)):
            testo = _LINK.sub(" ", "\n".join([nome, *corpo]))
            giorno = "" if _UNA_DATA.search(_liscio(nome)) else next((m[0] for m in re.finditer(rf"\b\d{{1,2}}°? (?:{_MESI})\b(?: 20\d\d)?", testo, _I) if not _DA_QUANDO.search(testo[max(0, m.start() - 40):m.start()])), "")
            sotto.append(_che_sono([x for x in corpo if lo_fa_jack._VOCE.match(x)], nome))
            gruppi.append((f"{nome} – {giorno}" if giorno else nome, "\n".join([_LINK.sub(" ", righe[i]), testo])))
    if sotto.count("cose") * 2 > len(sotto):   # tre alberghi sotto a «Vicino alla stazione»: si cercano loro
        return []
    fatti_cosi = sum(s == "dettagli" or any(_ETICHETTA.match(_liscio(x)) for x in t.split("\n")[2:]) or bool(re.search(r"\d", t.split("\n", 1)[1])) for s, (_n, t) in zip(sotto, gruppi))
    return gruppi if (len(gruppi) > 1 or sotto == ["dettagli"]) and fatti_cosi * 2 >= len(gruppi) else []


_L_INDIRIZZO = re.compile(r"\s*\((?:via|viale|piazza|piazzale|corso|largo|vicolo|strada|zona|c/o)\b[^()\n]{0,80}\)", _I)
_DA_QUANDO = re.compile(r"\b(?:dal(?:l['’])?|apert[oa]|chius[oa]|riprend\w+|ricominci\w+|riapr\w+|iscrizion\w+|entro)\b[^.;\n]{0,25}$", _I)   # «aperta dal 31 agosto», «i corsi riprendono il 21 settembre»: non e' il giorno di quella cosa


# «### Attenzione alle chiusure festive», «**Consigli**»: le righe li' sotto non sono cose trovate.
_DI_CONTORNO = re.compile(r"^\W*(?:attenzione|avvertenz\w+|not[ae]|consigli\w*|suggeriment\w+|font[ei]|come|perche|da sapere|cosa sapere|prima di|informazioni (?:utili|pratiche)|chiusur\w+|chiuso|riepilogo|riassunto|in (?:sintesi|breve)|conclusion\w+|prossim[ie] pass\w+|tips|notes?|sources?|summary|"
                          r"piattaform\w+|portal[ei]|siti|link\b|dove (?:altro )?(?:cercar\w+|prenotar\w+|comprar\w+|acquistar\w+|guardar\w+|confrontar\w+)|cosa (?:manca|ti conviene|puoi fare|fare)|where to (?:look|search|book|buy)|useful (?:sites|links))\b", _I)
# «Molti musei civici sono chiusi il 1° gennaio»: e' un'avvertenza, non un museo.
_DI_TANTI = re.compile(r"^\W*(?:molt[ie]|alcun[ie]|tutt[ie]|tant[ie]|divers[ie]|quasi tutt[ie]|la maggior parte|many|most|some|all)\b.{0,80}\b(?:sono|e|hanno|restano|offrono|prevedono|chiud\w+|apr\w+|are|have|offer|close|open)\b", _I)
# «Partywoo – sale feste a Lecce, preventivi gratuiti dai proprietari»: è un sito dove si cerca, e «Partywoo Lecce prezzo» non dice quanto costa una sala. «Le ville fuori città costano di più» è una frase (AI vera, 30/12/2026).
_UN_PORTALE = re.compile(r"\b(?:portal[ei]\b|piattaform\w|aggregator\w|comparator\w|motore di ricerca|annunci\b|sito (?:di|per|che|dove|con) (?:annunc|confront|cerc|prenot|raccogli|elenc|recension)\w*|preventiv\w (?:gratuit\w|dirett\w)|(?:richied|chied)\w+ (?:un )?preventiv\w|confront\w (?:di |tra |la )?(?:capienza|prezzi|offerte|preventivi)|listing|marketplace)")
_SITI_DOVE_SI_CERCA = re.compile(r"^\W*(?:su |sul sito |sito (?:di )?)?(?:(?:airbnb|booking|expedia|trivago|vrbo|hostelworld|agoda|kayak|skyscanner|tripadvisor|the ?fork|pagine ?gialle|paginebianche|idealista|wikicasa|bakeca|kijiji|vinted|wallapop|idealo|trovaprezzi|"
                                 r"ticketone|ticketmaster|vivaticket|eventbrite|partywoo|guida ?location|prontopro|cronoshare|instapro|infojobs|autoscout(?:24)?|getyourguide|musement|viator|autodoc|trainline|omio|rome2rio)\b|"
                                 r"(?:subito(?:\.it)?|ebay|amazon|immobiliare\.it|google(?: maps| voli| hotel)?|indeed|linkedin|facebook(?: marketplace)?|instagram|youtube|groupon)\W*$|[a-z0-9][\w-]{1,40}\.(?:it|com|net|org|eu|events|info|app|co)\b(?![/@]))", _I)
_UNA_FRASE_IN_GENERALE = re.compile(r"^[\s*•\-\d.)]*(?:(?:Il|Lo|La|I|Gli|Le|Un|Una|Nei|Nelle|In)\s|L['’])(?=[a-zà-ú])[^:–—|\n]{0,90}\s(?:costa(?:no)?|[eè]|sono|hanno|ha|offr\w+|convien\w+|dipend\w+|vari\w+|includ\w+|comprend\w+|preved\w+|aument\w+|sal(?:e|gono)|scend\w+|part(?:e|ono)|cambi(?:a|ano)|(?:si|ci) \w+(?:a|e|ano|ono))\b")


def _un_sito(riga: str, chiesto: str) -> bool:
    nome = m["nome"] if (m := _COL_SUO_NOME.match(riga)) else _TRA.split(_pulita(riga), maxsplit=1)[0]
    if (m := _SITI_DOVE_SI_CERCA.match(_liscio(nome))) and not any(p in chiesto for p in re.findall(r"[a-z]{5,}", m[0])):   # «quanto costa Amazon Prime?»: lì è la cosa che vuole
        return True
    return bool(_UN_PORTALE.search(_liscio(riga)))


_COL_SUO_NOME = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+(?:\*\*|__|\*|«)(?P<nome>[^*_«»\n]{3,90}?)(?:\*\*|__|\*|»)")


def _una_cosa(riga: str) -> bool:
    """«- **Matisse** — fino al 21 febbraio». «- **Dove:** Alcatraz» no."""
    return bool((m := _COL_SUO_NOME.match(riga)) and not _ETICHETTA.match(f"{_liscio(m['nome']).rstrip(' :')}:"))


def _un_titolo(righe: list[str], i: int):
    """La riga e' un titolo con delle cose sotto. «1. **Editors**», e sotto «- Prezzo: 43,70 €», e' una cosa; «1. **Palazzo Reale**», e sotto «   - **Matisse** …», un titolo (30/12/2026)."""
    m = _TESTA.match(righe[i])
    if not m or not (m["voce"] or m["numero"]):
        return m
    sotto = next((x for x in righe[i + 1:i + 3] if x.strip()), "")
    dentro = len(sotto) - len(sotto.lstrip()) > len(righe[i]) - len(righe[i].lstrip()) or righe[i].lstrip()[:1].isdigit() and re.match(r"\s*[-*•]\s", sotto)
    return m if dentro and _una_cosa(sotto) else None


def _a_sezioni(righe: list[str]) -> dict[int, str]:
    """«### MUDEC», e sotto «- **Matisse** — fino al 21 febbraio»: il titolo dice dove, e la cosa e' quella sotto. {riga: il titolo}; {} se la risposta non e' fatta cosi'."""
    dove, sopra, titoli = {}, "", 0
    dettagli = {j for _k, voci in _di_chi_sono(righe).items() if _che_sono([righe[j] for j in voci], _il_titolo_di(righe[_k])) == "dettagli" for j in voci}
    for i, r in enumerate(righe):
        if m := _un_titolo(righe, i):
            sopra, titoli = _pulita(m["nome"] or m["titolo"] or m["cosa"] or ""), titoli + 1
        elif sopra and _una_cosa(r) and i not in dettagli:
            dove[i] = sopra
    return dove if titoli and len(set(dove.values())) * 2 >= titoli else {}


def _e_il_resto(righe: list[str], i: int, sezioni) -> str:
    """La cosa della riga i, con le righe che le stanno sotto: il prezzo puo' essere li'."""
    fuori = [righe[i]]
    for j in range(i + 1, min(i + 9, len(righe))):
        if j in sezioni or _TESTA.match(righe[j]) or not righe[j].strip() and len(fuori) > 1:
            break
        fuori.append(righe[j])
    return "\n".join(fuori)


def righe_senza(risposta: str, dato: Dato, mai: frozenset = frozenset(), chiesto: str = "") -> list[str]:
    """Le cose elencate nella risposta che non hanno accanto il dato che voleva l'utente. mai: i prezzi che non ha letto da nessuna parte, e che quindi non contano."""
    def c_e(testo: str) -> bool:
        if not dato.c_e.search(_liscio(testo)):
            return False
        if not mai:
            return True
        detti = {" ".join(m[0].split()) for m, _v in _prezzi_di(testo)}
        return not detti or not detti <= mai or bool(re.search(r"(?i)\bgratis\b|\bgratuit|ingresso libero", testo))
    righe, fuori = re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S).split("\n"), []
    sezioni = _a_sezioni(righe)
    if not sezioni and (gruppi := _a_gruppi(righe)):
        return [nome for nome, testo in gruppi if not c_e(testo)]
    righe = [_LINK.sub(" ", r) for r in righe]   # «/e?x=1» non e' una domanda, e «/free» non e' un prezzo
    contorno, salta, tutte = False, set(), {}
    for k, voci in {} if sezioni else _di_chi_sono(righe).items():
        che = _che_sono([righe[j] for j in voci], _il_titolo_di(righe[k]))
        if che == "cose" and lo_fa_jack._VOCE.match(righe[k]):   # «1. **Vicino alla stazione**», e sotto gli alberghi
            salta.add(k)
        elif che == "dettagli":
            salta.update(voci)
            tutte[k] = "\n".join(righe[j] for j in (k, *voci))
    for i, r in enumerate(righe):
        if (m := _TESTA.match(r)) and not (m["voce"] or m["numero"]):
            contorno = bool(_DI_CONTORNO.match(_liscio(_pulita(m["nome"] or m["titolo"] or ""))))
        if contorno or i in salta or lo_fa_jack._VOCE.match(r) and (_UNA_FRASE_IN_GENERALE.match(r) or _un_sito(r, chiesto)):
            continue
        if i in tutte and not lo_fa_jack._VOCE.match(r):   # «Ho trovato il **Centro Nuoto Lecce**, in via di Ussano 55:», e sotto il telefono e gli orari
            if (nome := _pulita(_il_titolo_di(r))) and not c_e(tutte[i]) and not _NON_UNA_COSA.match(_liscio(nome)) and "?" not in r:
                fuori.append(nome)
            continue
        if i in sezioni:
            if not c_e(tutta := _e_il_resto(righe, i, sezioni)) and "?" not in r:
                nome, giorno = _pulita(_COL_SUO_NOME.match(r)["nome"]), re.search(rf"\b\d{{1,2}}°? (?:{_MESI})\b(?: 20\d\d)?", tutta, _I)
                fuori.append(" – ".join(x for x in (nome, "" if _DI_CONTORNO.match(_liscio(sezioni[i])) or _DI_TUTTO.search(_liscio(sezioni[i])) else re.sub(r"^(?:A|Al|Alla|Ai|Alle|In|Nel|Nella|Presso)\s(?=[A-ZÀ-Þ])", "", sezioni[i]), giorno[0] if giorno else "") if x))
            continue
        if not lo_fa_jack._VOCE.match(r) or _LINEA.match(r) or sezioni and _un_titolo(righe, i) or i + 1 < len(righe) and _LINEA.match(righe[i + 1]) and "|" in r:   # la testata della tabella
            continue
        f = _liscio(r)
        if c_e(tutte.get(i, r)) or _DI_TANTI.match(f) or _ETICHETTA.match(f) or "?" in r or lo_fa_jack._TOCCA_A_LUI.search(f) or len(re.findall(r"[^\W\d_]{3,}", pulita := _pulita(r))) < 1:
            continue
        if pulita[:1].islower() or _E_UNA_FRASE.search(_liscio(pulita)) or _UN_CONSIGLIO.match(_liscio(pulita)):
            continue
        fuori.append(pulita)
    return fuori


def _ne_parla_e_basta(risposta: str, dato: Dato) -> bool:
    """La risposta parla di quel dato senza darlo: «per i prezzi guarda su TicketOne», «non sono indicati», «se vuoi cerco il prezzo di uno». Il titolo di un elenco e la testata di una tabella no."""
    for riga in re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S).split("\n"):
        voce = bool(lo_fa_jack._VOCE.match(riga)) or riga.lstrip().startswith("#")
        if riga.rstrip(" *_").endswith(":"):
            continue
        for frase in re.split(r"(?<=[.!?])\s+", riga):
            f = _liscio(frase).strip("*_ ")
            if not dato.parla.search(f) or dato.c_e.search(f):
                continue
            if not voce or _NON_C_E.search(f) or _ALTROVE.search(f) or lo_fa_jack._NON_CI_E_ARRIVATO.search(f) or lo_fa_jack._DA_VERIFICARE.search(f) or lo_fa_jack._TOCCA_A_LUI.search(f):
                return True
    return False


# ------------------------------------------------------------------ che cosa cercare

_IN_CODA = re.compile(r"(?:[\s,;–—-]{1,4}|^)(?:il |i )?(?:prezz|cost|bigliett|tariff|orari|scadenz|telefon|indirizz)\w{0,4}\b[^,;]{0,40}$", _I)
_E_POI = re.compile(r"\s*(?:[;?!\n]|[.,](?!\w)|\s(?:e|ed|poi|and|then|y|et|und)\s+(?=(?:poi |anche )?(?:dimmi|fammi|dammi|mandami|scrivimi|mettimi|scaric\w+|salva\w*|prenot\w+|dirmi|sapere|quant[oi]|quando|a che|che ora|tell|show|give|download|dime|dis-moi|sag)\b))", _I)
# Le cose che a un certo giorno finiscono. «Un ristorante aperto stasera» e' un'altra cosa.
_CON_SCADENZA = re.compile(r"\b(?:concors\w|band[oi]|selezion[ei]|avvis[oi]|gar[ae]|iscrizion[ei]|candidatur\w|bonus|agevolazion\w|contribut\w|incentiv\w|offert[ae]|promozion[ei]|borse? di studio|asta|aste|codic[ei]|coupon|sconti?|buon[oi]|cors[oi]|tirocin\w+|stage|posizion[ei]|"
                           r"competitions?|calls?|tenders?|grants?|scholarships?|jobs?|positions?|vouchers?|concursos?|becas?|concours|bourses?|stipendi\w*|ausschreibung\w*|editais|edital|bolsas?)\b", _I)
_APERTO = re.compile(r"\b(?:(?:ancora |gia |attualmente |tuttora )?(?:apert[oaie]|attiv[oaie]|in corso|valid[oaie]|in vigore|in scadenza)|(?:still |currently )?(?:open|active|ongoing)|abiert[oa]s?|ouverte?s?|offene?[nrs]?|abert[oa]s?)\b", _I)


def _anno(testo: str, oggi: datetime.date) -> str:
    anni = {a for a in re.findall(r"\b20\d\d\b", testo) if int(a) >= oggi.year}
    return anni.pop() if len(anni) == 1 else ""


def _con_l_anno(testo: str, anno) -> str:
    """«3 febbraio, Editors» -> «3 febbraio 2027, Editors»."""
    m = re.search(rf"(?i)\b(?:{_MESI})\b", testo) if anno and not re.search(r"\b20\d\d\b", testo) else None
    return f"{testo[:m.end()]} {anno}{testo[m.end():]}" if m else testo


_TRA = re.compile(r"\s*[–—]\s+|\s-\s|\s?[:;,]\s")
_UNA_DATA = re.compile(rf"\b(?:{_MESI})\b|\b(?:luned|marted|mercoled|gioved|venerd)i\b|\b(?:sabato|domenica)\b|\d{{1,2}}[/.]\d{{1,2}}", _I)


_SOLO_ORA = re.compile(r"\W*(?:(?:dalle|alle|ore|h|at|from)\W*)*\d{1,2}(?:[:.]\d{2})?\W*(?:am|pm|h)?\W*", _I)


def _il_nome(riga: str) -> str:
    """«3 febbraio – Editors – Alcatraz» -> «Editors»; «Verdolini, che si trova in centro ed è aperto fino alle 22» -> «Verdolini»."""
    return next((p.strip() for p in _TRA.split(riga) if re.search(r"[^\W\d_]{3,}", p) and not _UNA_DATA.search(_liscio(p)) and not _SOLO_ORA.fullmatch(p)), riga)


# «Ho cercato online: il primo è il Centro Azzurro, in via Roma 12»: il nome e' «Centro Azzurro».
_COMINCIA_DICENDO = re.compile(r"^\W*(?:(?:ho|abbiamo|i|i['’]ve)\s+\w+[^:.;,\n]{0,40}:\s*|ecco[^:.;,\n]{0,40}:\s*|(?:(?:il|la|lo|the)\s+)?(?:prim[oa]|second[oa]|terz[oa]|miglior[ei]?|pi[uù]\s+vicin[oa]|unic[oa]|first|best|nearest)\b[^,;:.\n]{0,40}?\s(?:[eèé]['’]?|sono|si\s+chiama|is)\s+)(?:(?:il|la|lo|l['’]|un|una|the)\s*(?=(?-i:[A-ZÀ-Þ])))?", _I)


def _per_una_riga(riga: str, parola: str, dove: str, anno: str, corta: bool = False) -> str:
    """Le parole per cercare il dato di quella riga. corta: solo il nome, il posto e il mese, per quando con tutto il resto non si trova niente."""
    t = _IN_CODA.sub("", riga).strip(" -–—:,;.") or riga
    while (senza := _COMINCIA_DICENDO.sub("", t, count=1)) != t and re.search(r"[^\W\d_]{3}", senza):
        t = senza
    nome = _il_nome(t)
    # Dopo il nome puo' esserci il resto della cosa («Editors – Alcatraz») o una descrizione («Premium Family: fino a 6 account per chi vive nella stessa casa»): quella ai motori non serve.
    coda = t[t.find(nome) + len(nome):]
    if corta or parola.startswith("indirizzo"):
        t = nome
    elif re.match(r"\s{0,4}[:;,–—-]?\s{0,4}[a-zà-ú]", coda) or len(coda) > 60:
        t = t[:t.find(nome) + len(nome)]
    t = " ".join(_con_l_anno(_TRA.sub(" ", t), anno).split()[:14])
    if dove and _liscio(dove) not in _liscio(t):
        t += f" {dove}"
    if corta and (m := re.search(rf"(?i)\b(?:{_MESI})\b", riga)):
        t += f" {m[0]} {anno}"
    return " ".join(f"{t} {parola}".split())


# «Mi trovi cinque agriturismi», «quali sono i musei», «che treni ci sono»: a un motore di ricerca serve la cosa. «Due giorni a Trento» e «3 notti» restano: quanti giorni sono conta (29/12/2026).
_LA_DOMANDA = re.compile(r"^\W*(?:(?:mi|ci|me|you|please|can you)\s+(?:trov(?:i|eresti|ate)|cerch(?:i|eresti)|dic(?:i|i se)|diresti|sai dire|sapresti dire|(?:puoi|potresti|sai)\s+\w+|consigli|suggerisci|proponi|find|show)\s+|(?:quali|quale|qual|quanti|quante|what|which)\s+(?:sono|e'|è|ci sono|sarebbero|are|is)\s+|"
                         r"(?:(?:io\s+)?(?:sto|stiamo|stavo)\s+cercando|cerco|cerchiamo|cercavo|(?:mi|ci)\s+servirebbe(?:ro)?|ci\s+serv(?:e|ono)|(?:vorrei|vorremmo|voglio|vogliamo|devo|dobbiamo|dovrei)\s+(?:comprar|acquistar|prenotar|trovar|cercar|prender|ordinar|noleggiar)(?:e|mi)|(?:i['’]?m|i\s+am|we['’]?re|we\s+are)\s+looking\s+for|"
                         r"(?:estoy\s+|estamos\s+)?busca(?:ndo|mos)|busco|necesit(?:o|amos)|(?:je\s+cherche|nous\s+cherchons|il\s+(?:me|nous)\s+faut)|(?:ich|wir)\s+(?:suchen?|brauchen?)|procuro|estou\s+procurando|preciso\s+de|ci sono|c'è|ci sarebbero|are there|is there|find(?: me)?|show me|i need|mi serv(?:e|ono)|ho bisogno di|avrei bisogno di|(?:consiglia|suggerisci|proponi|indica)(?:mi|ci)|(?:recommend|suggest)(?: me)?)\s+|(?:quale|quali|che|which)\s+(?=[^?]{4,120}\s(?:mi|ci)\s(?:consigli|suggerisci|proponi)\W*$))", _I)
_DA_SPENDERE = re.compile(r"^(?:ho|abbiamo|avrei|avremmo|con)\s+(?:un budget di\s+|circa\s+|al massimo\s+)?(?P<quanto>(?:€\s?)?\d[\d.,]{0,8}\s?(?:€|euro\b)?)(?:\s+(?:da spendere|di budget|a disposizione))?\s+(?:per|in|su)\s+(?:compr\w+\s+|prend\w+\s+)?(?:un[oa]?\s+|un['’]|il\s+|la\s+|dei\s+|delle\s+|degli\s+)?(?P<cosa>[^\W\d_][^,;.!?]{2,60}?)\W*$", _I)   # «ho 2.500 euro da spendere per un portatile» -> «portatile 2.500 euro»
_CE_NE_SONO = re.compile(r"^(?:che|quali|quale|which|what)\s+(\w{3,20}(?:\s\w{4,20})?)\s+(?:ci sono|c'è|ci sarebbero|(?:mi |ci )?(?:consigli|suggerisci|proponi)|are there)\b", _I)
_ARTICOLO = re.compile(r"(?i)^(?:un[oa]?|il|lo|la|i|gli|le|dei|delle|degli|a|an|the|une?|des|el|los|las|una|eine?n?)\s+(?=\w)|^(?:un|l|gl)['’](?=\w)")
_QUANTI_NE_VUOLE = re.compile(rf"^(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|un paio di|qualche|alcun[ie]|two|three|four|five|six|ten|\d{{1,2}})\s+(?!(?:giorn|nott|settiman|mes[ei]\b|ann[io]\b|or[ae]\b|minut|person|adult|bambin|post[io]\b|camer|stell|porte\b|ruote\b|metri|pollici|terre\b|euro|days?\b|nights?\b|weeks?\b|people|hours?\b|{_MESI})\w*)(?=[^\W\d_]{{4}})", _I)
_IL_DATO_IN_TESTA = re.compile(r"^(?:a\s+)?(?:che ora|quando|(?:fino a|entro|da) quando|quanto|how much|when|what time)\s+(?:si\s+|do(?:es)?\s+|is\s+)?(?:apr|chiud|inizi|cominci|part|finisc|scad|cost|vien|vengon|spend|pag|open|clos|start|end)\w*\s+(?:(?:di|per|for)\s+)?(?=\w)", _I)
_IN_FONDO_ALLA_DOMANDA = re.compile(r"\s+(?:mi|ci)\s+(?:consigli|suggerisci|proponi)\W*$|\s+(?:do you recommend|can you find)\W*$", _I)


# «Organizzo una festa per 30 persone, trovami una sala a Lecce», «guardo la partita stasera, su che canale danno Lecce Bari?»: quello che chiede viene dopo, e al motore andava solo la prima parte (30/12/2026).
_ADESSO_CHIEDE = re.compile(r"^\W*(?:(?:e|ma|poi|quindi|allora|adesso|ora)\s+)?(?:(?:(?:mi|ci)\s+)?(?:trov|cerc(?!hi|a\s+di)|consigli|sugger|indic|procur|serv)\w+|(?:su|a|da|di|in|con|per|fino\s+a)\s+(?:che|qual\w{0,2}|quant\w)|che(?!\s+(?:abbia|sia|faccia|costi|non|si\s+trovi|stia|accett|permett|ne\s+dici)\w*)|qual[ei]?|"
                            r"quant[oaie]|dov['’]?\s?[eè]?|quando|chi|com['’]\s?[eè]|come|c['’]\s?[eè]|ci\s+sono|find|what|where|how|which)(?!\w)", _I)
_NON_DICE_CHE_COSA = re.compile(r"\b(?:consigli\w*|suggerisc\w*|propon\w*|dic[io]|pens[io]|prendo|prendiamo|compro|compriamo|scelgo|faccio|facciamo|piac\w+|cost[ai]\w{0,3}|trov[oai]\w{0,3}|vien\w|vengono|sono|hanno|danno|dove|come|quale|quali|quant[oaie]|quando|meglio|migliore|conviene|devo|posso|serve|servono)\b", _I)
_GIA_CHIEDE = re.compile(r"^\W*(?:(?:e|ma|poi|quindi|allora|jack|ciao|senti|scusa)\W+){0,3}(?:(?:mi|ci|me|ce)\s+(?:l[oaie]\s+|ne\s+)?)?(?:trov|consigli|sugger|dimm|dammi|fammi|mostr|guidam|apr|vai\b|vedi\b|guarda\b|controll|puoi|potresti|sai\b|che\b|qual|quant|dov|quando|chi\b|come\b|com['’])", _I)


# «Stasera cucino il risotto, quanto brodo serve?»: il giorno non c'entra. Per un treno, un ristorante, una partita si'.
_CONTA_IL_GIORNO = re.compile(r"\b(?:tren|vol[oi]\b|bus\b|autobus|pullman|tragh|navett|hotel|albergh|b&b|camer|stanz|appartament|apert|chius|orari|a che ora|meteo|tempo\b|piov|film|cinema|teatr|concert|event|spettacol|partit|canale|mostr|muse|mercat|sagr|fest|ristorant|pizzer|trattori|local[ei]|farmaci|guardia|"
                              r"dentist|medic|bigliett|post[oi]\b|prenot|parchegg|ztl|scioper|traffic|neve|spiagg|cosa (?:fare|faccio|c'e)|dove (?:and|port|mang|cen|vad)|aperitiv|negoz|supermercat|train|flight|open|weather)")


def _chi_chiede(chiesto: str) -> tuple[str, str]:
    """(quello che dice prima, quello che chiede). ("", "") = comincia gia' chiedendo, o e' una cosa sola."""
    pezzi = [p.strip() for p in _E_POI.split(chiesto.strip()[:400]) if p and p.strip()]
    if len(pezzi) < 2 or _GIA_CHIEDE.match(pezzi[0]) or len(pezzi[0].split()) < 3 and (_CORTESIA.match(pezzi[0]) or not solo_la_cosa.e_un_tema(pezzi[0])):   # «celiachia, che esami si fanno?»
        return "", ""
    for i, p in enumerate(pezzi[1:], 1):
        if _ADESSO_CHIEDE.match(p) and re.search(r"[^\W\d_]{4,}", _NON_DICE_CHE_COSA.sub(" ", lo_fa_jack.parole_da_cercare(p))):   # «che mi consigli?», «quanto costa?»: parla ancora della cosa di prima
            prima = ", ".join(pezzi[:i])
            cerca_gia = re.match(r"(?i)\W*(?:cerco|cerchiamo|(?:sto|stiamo)\s+cercando|(?:mi|ci)\s+serv\w+|vorrei|vorremmo|voglio|vogliamo)\b", prima)
            return (prima, chiesto[max(0, chiesto.find(p)):]) if not cerca_gia or solo_la_cosa._FATTI_SUOI.search(_liscio(prima)) or solo_la_cosa._IN_UN_POSTO.search(p) and not solo_la_cosa._IN_UN_POSTO.search(prima) else ("", "")
    return "", ""


# «Un hotel a Rimini, con la piscina», «…, vicino al mare», «…, che accetti i cani».
_PRECISA = re.compile(r"^\W*(?:(?:e|ed|ma|possibilmente|preferibilmente|meglio\s+se|se\s+possibile|magari|anche|almeno|solo|però|basta)\s+){0,3}(?:(?:che\s+)?(?:abbia(?:no)?|sia(?:no)?|faccia(?:no)?|stia(?:no)?|accett(?:i|ino)|permett(?:a|ano)|si\s+trovi(?:no)?|c['’]\s?è|ci\s+sia(?:no)?)\s+(?:(?:il|lo|la|i|gli|le)\s+|l['’])?)?", _I)
_NON_TROPPO = re.compile(r"\b(?:che\s+)?non\s+(?:sia(?:no)?\s+|deve\s+)?(?:cost\w+\s+)?(?:troppo|tanto|molto)(?:\s+car[oaie]|\s+costos\w)?\b|\bpoco\s+(?:car[oaie]|costos\w)\b", _I)
_CORTESIA = re.compile(r"^\W*(?:(?:grazie|per\s+favore|per\s+cortesia|se\s+(?:puoi|riesci|ti\s+va|possibile)|subito|urgente|in\s+fretta|velocemente|mi\s+raccomando|ok|bene|dai|jack|ciao|insomma|ecco|tipo|boh|sai|capito|qual[ei]|quant[oaie]|dove|come|quando|che|cosa|chi|please|thanks|quello\s+che\s+(?:costa|trovi|vuoi)|va\s+bene|vanno\s+bene|fai\s+tu|scegli\s+tu)\b\W*)+(?:mille|tante)?\W*$", _I)


# «Un tablet per mia figlia, massimo 200 euro», «un regalo sotto i 20 euro, ha 6 anni e ama gli unicorni»: quello che dice dopo la virgola serve a cercare, e restava fuori (30/12/2026).
_AL_MASSIMO = re.compile(r"\b(?:(?:al\s{1,3})?massimo|max\.?|sotto|entro|fino\s{1,3}a|non\s{1,3}(?:oltre|pi[uù]\s{1,3}di)|meno\s{1,3}di|under|up\s{1,3}to|less\s{1,3}than|menos\s{1,3}de|moins\s{1,3}de|unter)\s{1,3}(?:(?:i|gli|ai|a)\s{1,3})?(?:€\s?)?\d[\d.,]{0,8}\s?(?:€|euros?\b|eur\b)|"
                         r"\b\d[\d.,]{0,8}\s?(?:€|euro\b)(?=\s{1,3}(?:al\s{1,3})?(?:massimo|max)\b)", _I)


# «Trovami un avvocato a Lecce, per la separazione da Gaspare»: quello che e' suo l'app non lo aggiunge da sola. Nel dubbio esce meno.
_E_SUO = re.compile(rf"\b(?:(?!vicin[oaie]\s+(?:a|ad|al|ai|alla|alle|allo|agli)\b|vicin[oaie]\s+all['’])(?:{solo_la_cosa._SUOI})|amante|ex|stipendi\w|reddit\w|guadagn\w+|debit\w|pagator\w|protest\w+|segret\w|incint\w|problem\w|malatti\w|dolor\w|via|viale|piazza|corso|codice)\b|@|\d{{5,}}", _I)


def _e_da_dire(p: str, cosa: str = "") -> bool:
    """Una precisazione che si puo' mandare a un motore: niente nomi, niente salute, niente fatti suoi. «Un materasso, per il mal di schiena»: li' dice com'e' la cosa da comprare."""
    piatta = _liscio(p)
    com_e = re.match(r"\W*(?:per|contro|adatt\w+ (?:a|al|alla|a chi ha)) (?!mi[oae]i?\b|(?:il|la|i|le) mi[oae]i?\b)", piatta) and cerca_bene.si_compra(cosa) and not re.search(rf"\b(?:{solo_la_cosa._GUAI})", piatta) and not re.search(rf"(?i)\b(?:{solo_la_cosa._SUOI})\b", p)
    if not com_e and (_E_SUO.search(p) or solo_la_cosa._DELICATO.search(piatta)):
        return False
    detti = [_liscio(m[0]) for m in re.finditer(r"(?<![\w'’])[A-ZÀ-Þ][\w'’-]{2,}(?:\s+(?:(?:di|del|della)\s+)?[A-ZÀ-Þ][\w'’-]{2,}){0,3}", p)]
    return all(d in cielo._POSTI or all(w in smista._SI_PUO or w in smista._MARCHE or w in cielo._POSTI for w in d.split() if w not in ("di", "del", "della")) for d in detti)


def _e_anche(cosa: str, dopo: str) -> str:
    """La cosa, con quanto vuole spendere e, per un regalo, gli anni e i gusti di chi lo riceve."""
    fuori = [cosa]
    if (m := _AL_MASSIMO.search(dopo)) and not re.search(r"(?i)\d\s?(?:€|euro)|€\s?\d", cosa):
        fuori.append(m[0])
    if solo_la_cosa._UN_REGALO.search(cosa):
        if (m := solo_la_cosa._HA_GLI_ANNI.search(dopo)) and not re.search(r"(?i)\bann[oi]\b", cosa):
            fuori.append(f"{m['n']} anni")
        if m := solo_la_cosa._COSA_LE_PIACE.search(dopo):
            fuori.append(" ".join(solo_la_cosa._PAROLINE.sub(" ", m["cosa"]).split()[:5]))
    for p in _E_POI.split(dopo):
        if not p or not p.strip() or len(" ".join(fuori).split()) > 11 or solo_la_cosa._NON_LO_DOMANDA.match(p) or _CORTESIA.match(p) or _AL_MASSIMO.search(p) or solo_la_cosa._genere(p.strip(), "") != "resto" or not _e_da_dire(p, cosa):
            continue
        nuda = " ".join(_ARTICOLO.sub("", _PRECISA.sub("", _NON_TROPPO.sub("economico", p.strip()), count=1)).split()[:6])
        if nuda and _liscio(nuda) not in _liscio(" ".join(fuori)):
            fuori.append(nuda)
    return " ".join(" ".join(fuori).split())


_CHIEDE_UNA_COSA = re.compile(r"^\W*(?:(?:jack|ciao|senti|per\s+favore|e|ma|poi)\W+){0,3}(?:trova|cerca|consiglia|suggerisci|procura|indica)(?:mi|ci)?\s+|^\W*(?:(?:mi|ci)\s+(?:trovi|cerchi|consigli|suggerisci|serv\w+)|cerco|cerchiamo|(?:sto|stiamo)\s+cercando|(?:vorrei|voglio|devo|vorremmo|vogliamo|dobbiamo)\s+(?:comprar|acquistar|prender|trovar|noleggiar|prenotar)\w+)\s+", _I)


def _la_cosa(chiesto: str, parola: str = "") -> str:
    """«Trova un concorso aperto per istruttore amministrativo in Emilia Romagna, dimmi quando scade» -> «concorso aperto per istruttore amministrativo in Emilia Romagna». parola: il dato che si scrive in fondo, e davanti non serve."""
    prima = next((p for p in _E_POI.split(chiesto.strip()[:400]) if p and ((n := len(re.findall(r"[^\W\d_]{4,}", lo_fa_jack.parole_da_cercare(p)))) >= 2 or n and _CHIEDE_UNA_COSA.match(p))), chiesto)   # «trovami un frigorifero, colore nero»: una parola sola, ma e' quella
    t = intera = lo_fa_jack.parole_da_cercare(prima, m[0].split("/")[0] if (m := lavoro_pc._INDIRIZZO.search(prima)) and "@" not in m[0] else "")   # «… su inps.it»: il nome del sito serve anche a chi cerca
    for forma, al_suo_posto in ((_LA_DOMANDA, ""), (_DA_SPENDERE, r"\g<cosa> \g<quanto>"), (_CE_NE_SONO, r"\1"), *(((_IL_DATO_IN_TESTA, ""),) if parola else ()), (_ARTICOLO, ""), (_QUANTI_NE_VUOLE, ""), (_IN_FONDO_ALLA_DOMANDA, "")):
        t = forma.sub(al_suo_posto, t, count=1).strip()
    dopo = chiesto[da + len(prima):][:300] if prima is not chiesto and (da := chiesto.find(prima)) >= 0 else ""
    dopo = "" if dopo.lstrip().startswith("?") and "?" in dopo.lstrip()[1:] else dopo   # «il Milan ha vinto ieri? e l'Inter?»: e' un'altra domanda
    detta = _e_anche(t, dopo) if dopo and t else t
    return detta if len(re.findall(r"[^\W\d_]{3,}", detta)) >= 2 or len(t) > 5 and len(intera.split()) < 5 else _ARTICOLO.sub("", intera)


def _mese(g: datetime.date) -> str:
    return f"{giorno_giusto.MESI[g.month - 1]} {g.year}"


# «Lunedì dell'Angelo», «martedì grasso», «venerdì santo»: il giorno sta nel nome, e non e' il prossimo lunedi', martedi' o venerdi'. Alla ricerca si attaccava «4 gennaio 2027» (30/12/2026). Quanti giorni da Pasqua.
_DA_PASQUA = tuple((re.compile(rf"\b(?:{r})\b"), n) for r, n in (
    (r"lunedi (?:dell'angelo|di pasqua)|easter monday", 1), (r"domenica di pasqua|easter sunday", 0), (r"sabato santo|holy saturday", -1), (r"venerdi santo|good friday", -2), (r"giovedi santo|holy thursday|maundy thursday", -3), (r"mercoledi santo", -4), (r"martedi santo", -5),
    (r"lunedi santo", -6), (r"domenica delle palme|palm sunday", -7), (r"mercoledi delle ceneri|ash wednesday", -46), (r"martedi (?:grasso|di carnevale)|fat tuesday|shrove tuesday", -47), (r"lunedi (?:grasso|di carnevale)", -48), (r"domenica (?:grassa|di carnevale)", -49), (r"sabato (?:grasso|di carnevale)", -50),
    (r"giovedi grasso", -52)))


def la_festa(testo: str, oggi: datetime.date) -> datetime.date | None:
    """Quando cade la festa col giorno della settimana nel nome: quella dell'anno che dice, o la prossima. None = non ne nomina nessuna."""
    f = _liscio(testo)
    quanti, sconti = next((n for r, n in _DA_PASQUA if r.search(f)), None), re.search(r"\bblack friday\b|\bcyber monday\b", f)
    if quanti is None and not sconti:
        return None

    def cade(anno: int) -> datetime.date:
        return cerca_bene._pasqua(anno) + datetime.timedelta(quanti) if quanti is not None else datetime.date(anno, 11, 22) + datetime.timedelta((3 - datetime.date(anno, 11, 22).weekday()) % 7 + (1 if "black" in sconti[0] else 4))   # dopo il quarto giovedi' di novembre
    detto = re.search(r"\b20\d\d\b", f)
    g = cade(int(detto[0]) if detto else oggi.year)
    return g if detto or g >= oggi else cade(oggi.year + 1)


def _capito(testo: str, oggi: datetime.date):
    v = cerca_bene.capisci(testo)
    return dataclasses.replace(v, giorni=(g,)) if (g := la_festa(testo, oggi)) else v


def _in_altri_modi(chiesto: str, oggi: datetime.date, parola: str = "") -> list[str]:
    """La stessa domanda scritta come la scriverebbe chi sa che giorno e': un bando ancora aperto scade il mese prossimo, e le pagine col mese nel titolo sono quelle nuove.
    Quello che l'utente racconta prima di chiedere non e' la domanda: «mio figlio è autistico, che centri ci sono a Bari?» finiva al motore come «mio figlio è autistico», e basta (30/12/2026)."""
    chiesto = da_cercare.senza_giri(solo_la_cosa.col_suo_nome(chiesto).replace("’", "'"))
    d = solo_la_cosa.divisa(chiesto)
    if d.racconto or d.dove:
        modi = _in_altri_modi(d.intera, oggi, parola)
        insieme = d.con_l_argomento(modi[0])   # del racconto solo l'argomento: niente nomi, e niente frasi su di se'
        if (quando := _capito(chiesto, oggi).giorni) and len(quando) == 1 and _CONTA_IL_GIORNO.search(_liscio(d.intera)) and not cerca_bene.capisci(d.intera).giorni:   # «domani ho un colloquio a Milano: che treni ci sono da Bologna?»
            insieme = f"{insieme} {quando[0].day} {_mese(quando[0])}"
        return [insieme] if not d.basta else list(dict.fromkeys([modi[0], insieme, *modi[1:]] if len(insieme.split()) > 14 else [insieme, *modi]))
    chiesto = d.domanda or chiesto
    prima, chiede = _chi_chiede(chiesto)
    if chiede:
        v = _capito(chiesto, oggi)
        insieme = _con_l_anno(f"{solo_la_cosa.di_prima(prima, chiede)} {_in_altri_modi(chiede, oggi, parola)[0]}".strip(), (v.giorni[0] if v.giorni else v.mese or oggi).year)
        return [f"{insieme} {v.giorni[0].day} {_mese(v.giorni[0])}" if len(v.giorni or ()) == 1 and _CONTA_IL_GIORNO.search(_liscio(chiede)) and f"{v.giorni[0].day} {_mese(v.giorni[0])}" not in insieme else insieme]
    cosa, dopo = _la_cosa(chiesto, parola), oggi + datetime.timedelta(12)
    if _APERTO.search(cosa) and _CON_SCADENZA.search(cosa):
        nuda = " ".join(_APERTO.sub(" ", cosa).split())
        return [f"{nuda} scadenza {_mese(dopo)}", f"{nuda} {_mese(oggi)}", f"{cosa} {dopo.year}"]
    v = _capito(chiesto, oggi)
    con = " ".join(f"{cosa} {parola}".split()) if parola and _liscio(parola) not in _liscio(cosa) else cosa
    giorno = v.giorni[0] if len(v.giorni or ()) == 1 else None
    preciso = _con_l_anno(con, (v.giorni[0] if v.giorni else v.mese or oggi).year)
    if giorno and preciso == con and f"{giorno.day} {_mese(giorno)}" not in con:
        preciso = f"{con} {giorno.day} {_mese(giorno)}"
        if la_festa(chiesto, oggi) and re.match(r"\W*(?:quando|che giorno|in che (?:giorno|data)|when)\b", _liscio(con)):   # la data e' quello che vuole sapere
            preciso = con if str(giorno.year) in con else f"{con} {giorno.year}"
    return list(dict.fromkeys((preciso, con)))


# ------------------------------------------------------------------ che cosa manca

# «Trovami tre agriturismi e dimmi quanto costano»: ogni riga ha il suo prezzo. In «quanto costa il biglietto del museo, e a che ora apre?» le righe sono i pezzi di una cosa sola.
_LO_VUOLE_IN_ELENCO = re.compile(r"\b(?:trov|cerc|elenc|confront|propon|consigli)\w*\b|\b(?:quali|che|qualche|alcun[ie]|due|tre|quattro|cinque|dieci|\d{1,2}) (?:film|concert\w|spettacol\w|event\w|hotel|albergh\w|ristorant\w|locali|agriturism\w|treni|voli|cors\w|libr\w|regal\w|modell\w|prodott\w|mostr\w|muse\w)\b|\bquali sono\b|\bche \w{4,20} ci sono\b|\bwhat are\b|"
                                 r"\b(?:find|list|compare|which|recommend)\b|\b(?:busca|encuentra|compara|trouve|cherche|compare|finde|suche|vergleich\w*|procura|encontra)\b", _I)
_NIENTE = re.compile(r"\bnon (?:ho|abbiamo|sono riuscit[oa] a|riesco a|sto) (?:ancora |mai )?(?:trova\w+)\b|\bnon (?:(?:ci )?(?:sono|risulta\w*|esist\w+)|c'e|trovo|vedo|compa\w+)\b|\bnessun[oa]?\b|\b(?:could ?n[o']t|could not|did ?n[o']t|did not|can ?n[o']t|cannot|unable to) find\b|\bno (?:results?|open|current|available)\b|"
                     r"\bno (?:he encontrado|encontre|hay)\b|\bn'ai (?:pas|rien) trouve\b|\bkeine?[nrs]?\b[^.!?\n]{0,40}\bgefunden\b|\bnao encontrei\b", _I)
_ENTRO_QUANDO = re.compile(r"\b(?=((?:scad\w+|entro|fino al|chius\w+|termin\w+|candidatur\w+|domand[ae]|deadline|until|by|closes?|expir\w+|before)\b[^.!?\n|]{0,60}))", _I)   # si guarda e basta: due «scade» vicini hanno ognuno la sua data
_FUORI = ("ricerca_web(", "ricerca_approfondita(", "leggi_pagina_web(", "pc_browser_", "altri_strumenti(", "data_ora(", "calcola(", "meteo(")


def _solo_web(stato: dict) -> bool:
    """Ha gia' cercato, e solo fuori. Con la posta, i file o un programma di mezzo quelle righe sono dell'utente."""
    passi = [str(p[0]) for p in getattr(stato.get("quaderno"), "passi", None) or ()]
    if not (stato.get("letto_web") or any(p.startswith(_FUORI[:4]) for p in passi)) or not all(p.startswith(_FUORI) for p in passi):
        return False
    return not stato.get("browser_dove") or not (lavoro_pc._E_ROBA_SUA.search(lo_fa_jack.le_sue_parole(stato)) or any("TOCCA ALL'UTENTE" in str(e) for _n, _a, e in stato.get("fatti_pc") or ()))


def _mai_guardato(stato: dict) -> bool:
    """In questa richiesta non ha guardato niente, da nessuna parte: quello che scrive lo sa a memoria."""
    from . import mai_cercato   # solo qui
    return not mai_cercato._ha_usato(stato)


def _scadute(chiesto: str, risposta: str, oggi: datetime.date) -> list[str]:
    """Le scadenze gia' passate di quello che la risposta da' per aperto. [] = ce n'e' una che deve ancora venire, o non l'ha chiesto aperto."""
    if not _APERTO.search(f := _liscio(chiesto)) or not _CON_SCADENZA.search(f):
        return []
    piano, date = giorno_giusto._piano(risposta[:8000]).replace("*", "").replace("_", " "), {}
    for m in _ENTRO_QUANDO.finditer(piano):
        for d in giorno_giusto._UNA_DATA.finditer(m[1]):
            if g := giorno_giusto._data(int(d["n"]), d["m"], d["a"], oggi):
                date[g] = " ".join(d[0].split())
        for d in re.finditer(r"\b(\d{1,2})[/.](\d{1,2})[/.](20\d\d)\b", m[1]):
            try:
                date[datetime.date(int(d[3]), int(d[2]), int(d[1]))] = d[0]
            except ValueError:
                continue
    return [date[g] for g in sorted(date)] if date and all(g < oggi for g in date) else []


def _a_vuoto(chiesto: str, risposta: str) -> bool:
    """Comincia dicendo che quello che voleva non c'e'."""
    sue = {p[:7] for p in re.findall(r"[a-z]{5,}", _liscio(lo_fa_jack.parole_da_cercare(chiesto)))}
    prime = [_liscio(f) for f in lo_fa_jack._frasi(risposta)[:3]]
    return any(_NIENTE.search(f) and any(p in f for p in sue) for f in prime) and len(lo_fa_jack._voci(risposta)) < 5


# «Ti basta aprire MYmovies», «dai un'occhiata a TicketOne: trovi tutte le date», «ho trovato qualche elenco generico»: dice dove guardare, e non quello che voleva. «Stasera puoi guardare Perfetti sconosciuti» invece e' la risposta (29/12/2026).
_DOVE_GUARDARE = re.compile(
    r"\b(?:puoi|potresti|ti basta|basta|ti conviene|conviene|devi|prova a|ti (?:consiglio|suggerisco) di|you (?:can|should|could|may want to)|try|puedes|tu peux|du kannst|voce pode)\b[^.!?\n]{0,30}?\b(?:aprir\w*|consult\w+|visit\w+|controllar\w*|verificar\w*|cercar\w*|andar\w* su\w*|"
    r"dar\w* un'? ?occhiata|check\w*|open\w*|search\w*|look (?:at|on|it up)|go to|abrir|buscar|chercher|ouvrir|nachschau\w*|procurar)\b|"
    r"^\W{0,6}(?:(?:poi|ora|intanto|per (?:[a-z']{1,16} ?){1,6}|for (?:[a-z']{1,16} ?){1,6})\W{1,3})?(?:apri|consulta|visita|vai (?:su|sul|sulla)|controlla|cerca|verifica|check|visit|open|go to|search)\b|\b(?:dai|date) un'? ?occhiata\b|\b(?:take|have) a look\b|\bcheck out\b|"
    r"\b(?:l[aeio]|ne|ci|te l[aeio]) (?:trov|ved|legg|elenc|mostr|raccogl|confront)\w*\b[^.!?\n]{0,40}\b(?:su|sul|sullo|sulla|sull'\w+|nel|nello|nella|nell'\w+|qui)\b|\btrovi (?:tutt\w+|l'elenco|la lista|gli orari|i prezzi|le date)\b|"
    r"\bho trovato (?:solo |soltanto )?(?:qualche|alcun[ie]|divers[ie]|vari[e]?|de[il]|dei|delle|molt[ie]|un paio di) (?:\w+ )?(?:elench?[io]|sit[oi]|pagin[ae]|articol[oi]|risultat[oi]|link|portal[ei]|guid[ae])\b", _I)
# …e il posto dev'essere in rete, o avere un nome: «puoi aprire lo sportello e passare l'aceto» e' come si pulisce un forno.
_IN_RETE = re.compile(r"\b(?:sit[oi]|app|pagin[ae]|portal[ei]|online|web|internet|rete|google|maps|mappe|link|motor[ei] di ricerca|piattaform[ae]|social|canal[ei]|website|sites?|pages?|webseite\w*|seite\w*|sitio|pagina|elench?[io]|articol[oi]|risultat[oi]|guid[ae])\b", _I)
_UN_NOME_DOPO = re.compile(r"(?i:apri(?:re)?|consulta(?:re)?|visita(?:re)?|vai|andare|controlla(?:re)?|verifica(?:re)?|cerca(?:re)?|cercarl[aeio]|occhiata|check|open|visit|look|search|trov\w+)(?:\s+(?i:su|sul|sullo|sulla|a|ad|al|allo|alla|in|il|lo|la|on|at|the|to|di|del|della)){0,2}\s+(?:sull'|l'|all')?[A-Z][\w.&'-]{2,}")
_VUOLE_IL_POSTO = re.compile(r"\b(?:dove|(?:che|quale|qual e il|un) (?:sito|app|applicazione|portale|pagina)|link|sito (?:di|del|della|ufficiale)|where|which (?:site|website|app)|website|donde|ou est|wo)\b", _I)
# «Ho trovato la Trattoria Verdolini, ma il lunedi' e' chiusa», «il bando e' scaduto a ottobre»: il primo trovato non va, e si e' fermato li'.
_NON_VALE_PIU = re.compile(
    r"\b(?:e|sono|era|erano|risulta|risultano|si e|si sono|gia) (?:(?:gia|ormai|purtroppo|ora|adesso|stat[oaie]) ){0,2}(?:chius[oaie]|finit[oaie]|terminat[oaie]|scadut[oaie]|esaurit[oaie]|annullat[oaie]|conclus[oaie]|al completo)\b|"
    r"\bnon (?:e|sono) piu (?:disponibil\w|apert\w|in vendita|valid\w|attiv\w|in programma)\b|\b(?:tutto esaurito|sold out)\b|\b(?:is|are|was|has|have) (?:already |now |been )?(?:closed|over|ended|expired|cancel\w+|full)\b|\besta (?:cerrad|agotad)\w\b|\best (?:ferme|complet|termine)\w?\b|\bist (?:geschlossen|ausverkauft|vorbei)\b", _I)
# «Trovami la data di fine della guerra», «cerca se il negozio e' ancora aperto»: li' «finita» e «chiuso» sono la risposta.
_VUOLE_SAPERE_SE = re.compile(r"\b(?:trov|cerc|dimm|dirm|control|verific|scopr|guard|find|check|tell)\w*(?: (?:me|out))? (?:se|quando|come|perche|chi|(?:che )?cosa|quanto|la data|il giorno|l'anno|il motivo|la storia|la fine|(?:le )?(?:informazioni|notizie)|if|whether|when|how|why|who|what)\b", _I)
_NE_HA_UN_ALTRO = re.compile(r"\b(?:ci sono|there are|invece|in alternativa|anche|altriment\w|al suo posto|pero c'e|(?<!non )(?:e|sono|resta|restano) (?:apert|disponibil|liber|valid)\w+|apre|riapre|ancora (?:liber|apert|disponibil)\w+|instead|alternatively|also|another|still|opens|reopens)\b", _I)


def _solo_dove(chiesto: str, risposta: str) -> bool:
    """Dice dove andare a guardare, e di quello che voleva non c'e' niente."""
    if len(risposta) > 600 or _VUOLE_IL_POSTO.search(_liscio(chiesto)) or re.search(r"\d|[«“\"]", _LINK.sub(" ", risposta)):
        return False
    rimanda, resto = False, 0
    for f in lo_fa_jack._frasi(risposta):
        if _DOVE_GUARDARE.search(liscia := _liscio(f)) and (rimanda or _IN_RETE.search(liscia) or _UN_NOME_DOPO.search(f)):   # «Dai un'occhiata a TicketOne: trovi tutte le date»: il posto l'ha gia' detto
            rimanda = True
        elif not lo_fa_jack._SI_OFFRE.search(liscia) and not liscia.rstrip().endswith("?"):
            resto += len(re.findall(r"[a-z]{2,}", liscia))
    return rimanda and resto <= 2


def _ancora_buono(frase: str, oggi: datetime.date) -> bool:
    """Nella stessa frase ce n'e' un altro che vale ancora: «quello di Valfresca e' scaduto, quello di Ferrarola scade il 14 gennaio 2027»."""
    pezzi = [p for x in re.split(r"[,;:]|\b(?:ma|mentre|invece|per[oò]|e(?!['’])|but|while|and)\b", frase, flags=_I) if not _NON_VALE_PIU.search(p := giorno_giusto._piano(x))]   # la «e», non la «è»
    return any((g := giorno_giusto._data(int(d["n"]), d["m"], d["a"], oggi)) and g >= oggi for p in pezzi for d in giorno_giusto._UNA_DATA.finditer(p))


def _il_primo_e_chiuso(chiesto: str, risposta: str, oggi: datetime.date) -> bool:
    """Ne ha trovato uno solo, che non va bene: chiuso, finito, scaduto, esaurito. E non ne ha cercato un altro."""
    vuole = _liscio(chiesto)
    if len(risposta) > 500 or not _LO_VUOLE_IN_ELENCO.search(vuole) or _VUOLE_SAPERE_SE.search(vuole) or len(lo_fa_jack._voci(risposta)) > 1:
        return False
    frasi = [(f, liscia) for f in lo_fa_jack._frasi(risposta) if not lo_fa_jack._SI_OFFRE.search(liscia := _liscio(f)) and not liscia.rstrip().endswith("?")]
    return (0 < len(frasi) <= 3 and any(_NON_VALE_PIU.search(p) for _f, p in frasi)
            and all((_NON_VALE_PIU.search(p) or len(p.split()) <= 4 or _DOVE_GUARDARE.search(p)) and not _NE_HA_UN_ALTRO.search(p) and not _ancora_buono(f, oggi) for f, p in frasi))


_UN_POSTO = re.compile(rf"\b(?:{_POSTI})\b|\bdove (?:si |posso |possiamo |vado a |andiamo a |andare a |conviene )?(?:mangi|cen|pranz|bev|dorm|allogg|pernott|compr|acquist|trov|ripar|noleggi|affitt|parchegg)\w*", _I)   # «dove mangio il pasticciotto più buono a Lecce»: quattro vie a memoria (30/12/2026)


_POI = re.compile(r"[,;]?\s+(?:che|ed? è|è|si trova|sta|puoi|dove|aperta?|chiude|which|that|is|open)\s|(?<=\w[\w)])[.:;]\s")   # «Trattoria Verdolini, che si trova…», «Farmacia Verdolini. Ecco il numero»: il nome finisce li'


def _solo_nome(riga: str) -> str:
    for m in _POI.finditer(riga):
        if len(re.findall(r"[^\W\d_]{3,}", riga[:m.start()])) >= 2:
            return riga[:m.start()]
    return riga


_ECCO = re.compile(r"^\W*(?:ecco(?:lo|la|li|le|ti)?|trovat[oaie]|cert[oa]|si|ok|perfetto|here (?:it is|you go|is|are)|sure|found)\b[^:\n]{0,40}:\s*", _I)


def _dal_nome(riga: str) -> str:
    """«È di turno la **Farmacia Verdolini**, in centro» -> «Farmacia Verdolini, in centro»: quello che c'e' prima del nome a un motore non serve."""
    riga = _ECCO.sub("", riga)
    if m := re.search(r"\*\*([^*\n]{3,80})\*\*", riga):
        if re.search(r"[^\W\d_]{3,}", m[1]) and not _ETICHETTA.match(_liscio(m[1])):
            return _solo_nome(riga[m.start():])
    if re.match(r"\W*(?:[A-ZÀ-Þ][\w'’]+\.?\s+){1,4}[A-ZÀ-Þ][\w'’]+", riga):   # comincia gia' col nome: «Verde Vecchia Bologna, che si trova nella stazione di…»
        return _solo_nome(riga)
    m = _UN_POSTO.search(_liscio(riga)) if len(_liscio(riga)) == len(riga) else None
    return _solo_nome(riga[m.start():]) if m and re.match(r"\w+\s+(?:\w{1,5}\s+){0,2}[A-ZÀ-Þ]", riga[m.start():]) else riga


# «Crea un documento con i miei recapiti», «fammi la firma per le mail»: quei numeri li sa lui, e sul web non ci sono.
_UN_RECAPITO_SUO = re.compile(r"\b(?:mi[oae]|miei|nostr[oaie]|my|our|meinen?|meiner?|mon|mes|mis?|meus?|minha)\s(?:\w{1,16}\s)?(?:numer[oi]|telefon\w+|cellulare|indirizz[oi]|recapit[oi]|contatt[oi]|dati|sede|studio|ditta|azienda|negozio|address\w*|number|phone|adresse|telefonnummer|direccion)\b|"
                              r"\bbigliett\w+ da visita\b|\bbusiness cards?\b|\b(?:la|una|mia|the|my|email) (?:firma|signature)\b|\bcarta intestata\b|\brubrica\b|\bscheda contatto\b|\b(?:intestazion|etichett)\w+\b", _I)


def _un_nome(riga: str, chiesto: str) -> bool:
    """In quella riga c'e' un nome da cercare, che nella richiesta non c'era: «Farmacia Comunale Centrale», e non «Si trova in»."""
    gia = set(re.findall(r"[^\W\d_]+", _liscio(chiesto)))
    return len(re.findall(r"[^\W\d_]{3,}", riga)) >= 2 and not _NON_UNA_COSA.match(riga) and any(_liscio(p) not in gia for p in re.findall(r"(?<![.!?] )\b[A-ZÀ-Þ][\w'’]{2,}", riga))


_RECAPITI = (recapiti_inventati._TEL, recapiti_inventati._VIA, recapiti_inventati._MAIL)
# «Quanto costa la visita?», e in fondo «per prenotare: 081 5554321», mai letto: chi lo chiama trova un altro anche se il numero non l'aveva chiesto (30/12/2026).
_PER_CHIAMARE = re.compile(r"\b(?:tel|telefon\w*|chiam\w+|cell|cellular\w*|whatsapp|centralin\w+|numero verde|prenot\w+|contatt\w+|scriv\w+|e-?mail|mail|call|phone|contact|book(?:ing)?|llam\w+|appel\w+|anruf\w*|lig(?:ue|ar))\b", _I)

# «Scegli il nome, per esempio mario.verdolini@gmail.com», «nome.cognome@azienda.it»: non sono da usare.
_MAIL_DI_ESEMPIO = re.compile(r"\b(?:(?:il[._-]?)?tu[oa]|your|nome|cognome|name|first|last|user|utente|username|indirizzo|qualcosa|mario[._]?rossi|john[._]?doe)[\w.+-]{0,40}@\S|@(?:(?:il)?tu[oa]|your|esempio|example|dominio|domain|azienda|company|provider|test)[\w-]{0,30}\.|"
                              r"\b(?:esempio|example|e\.g)\b[^.!?\n@]{0,30}\s\S{1,60}@|\b(?:come|tipo|like)\s\W{0,3}[^\s@]{1,60}@", _I)

_A_CHI_SCRIVE = re.compile(r"\b(?:a chi|(?:a|su) (?:che|quale|quali)(?: \w+){1,3}|dove) (?:\w+ ){0,3}(?:scriv\w+|mand\w+|invi\w+)\b", _I)   # vuole l'indirizzo, non un testo


def _un_recapito(testo: str) -> bool:
    return bool(recapiti_inventati.telefoni(testo) or recapiti_inventati._VIA.search(testo) or recapiti_inventati._MAIL.search(testo))


def _a_memoria(stato: dict, chiesto: str, risposta: str, quali: bool = False) -> list:
    """Le righe con un telefono o un indirizzo che non sta in niente di quello che Jack ha letto: chi li usa chiama un altro (la farmacia di turno, 28/12/2026). «quali»: per ogni riga, proprio quei recapiti."""
    f = _liscio(chiesto)
    from . import mai_cercato   # solo qui: si appoggia a questo
    senza = re.sub(r"```.*?```", " ", risposta[:12_000], flags=re.S)
    if (not (_UN_POSTO.search(f) or _DATI[3].chiede.search(f) or _DATI[4].chiede.search(f) or mai_cercato.gli_serve(chiesto) or quali and _PER_CHIAMARE.search(_liscio(senza)))
            or recapiti_inventati._FINTO.search(chiesto) or lo_fa_jack._SI_SCRIVE.search(f) or _UN_RECAPITO_SUO.search(f) or recapiti_inventati._non_si_sa(stato)):
        return []
    if not _un_recapito(senza):
        return []
    sa, fuori = recapiti_inventati._sa(stato, senza_le_risposte=True), []
    for r in senza.split("\n"):
        nuda = _LINK.sub(" ", r[:600])
        if visti := [(a, b) for a, b in recapiti_inventati._mai_visti(nuda, sa) if any(x.fullmatch(nuda[a:b]) for x in _RECAPITI) and not ("@" in nuda[a:b] and _MAIL_DI_ESEMPIO.search(nuda[max(0, a - 45):b]))]:
            fuori.append([nuda[a:b].strip() for a, b in visti] if quali else _pulita(_dal_nome(recapiti_inventati._senza(nuda, visti))))
    return fuori


NOTA = "Attenzione: questi recapiti non li ho letti in nessuna pagina: {}. Controllali prima di usarli."


def recapiti(stato: dict, risposta) -> str:
    """L'app ha gia' cercato ancora, e nella risposta c'e' lo stesso un telefono o un indirizzo mai letto: prima di darlo all'utente l'AI lo rifa' con quelli veri (30/12/2026). "" = va bene cosi'."""
    if stato.get("recapiti_rimandati") or not (stato.get("cercato_da_capo") or stato.get("mai_cercato")) or not (fuori := _inventati(stato, risposta)):
        return ""
    from . import mai_cercato   # solo qui: si appoggia a questo
    if not stato.get("letto_web") and not stato.get("recapiti_cercati") and (fai := mai_cercato.ricerca(stato, comunque=True)):   # non ha letto niente: cerca l'app, e poi risponde (31/12/2026)
        stato["cerca_adesso"], stato["recapiti_cercati"] = fai, True
    else:
        stato["recapiti_rimandati"] = True
    letti = [t for m in stato.get("messages") or () if isinstance(m, dict) and m.get("role") == "tool" and isinstance(t := per_intero.di(m.get("content")), str)][-8:] + [t for t in (stato.get("letti_pc") or [])[-4:] if isinstance(t, str)]
    righe = [re.sub(r"[«»]", "", " ".join(r.split())[:150]) for t in letti for r in t.split("\n")[:900] if _un_recapito(r[:400])]
    veri = "; ".join(f"«{r}»" for r in list(dict.fromkeys(righe))[:6])
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono recapiti che non stanno scritti in niente di quello che hai letto: {', '.join(f'«{x}»' for x in fuori[:6])}. Chi li usa chiama un altro, o va nel posto sbagliato: a memoria non si danno mai. "
            + (f"I recapiti che hai letto stanno qui: {veri}. " if veri else "") + "Ridai la risposta per intero con i soli posti e recapiti che leggi davvero. Se il telefono o l'indirizzo non c'e' scritto, di' che non l'hai trovato e dove si guarda, e non metterne uno a memoria. Di questo controllo non parlargli.")


def _inventati(stato: dict, risposta) -> list[str]:
    """I telefoni e gli indirizzi della risposta che nessuna pagina letta ha. Con un documento, la posta o un file di mezzo non si dice: potrebbero venire da li'."""
    if (not isinstance(risposta, str) or not risposta.strip() or stato.get("vocale") or stato.get("privata") or stato.get("detto_no") or stato.get("documenti_letti") or stato.get("con_allegati") or stato.get("con_foto")
            or lo_fa_jack._e_un_comando(risposta) or not (_solo_web(stato) or _mai_guardato(stato) or stato.get("cercato_ancora") and all(str(p[0]).startswith(_FUORI) for p in getattr(stato.get("quaderno"), "passi", None) or ()))):
        return []
    from . import basta_cosi, mai_cercato, senza_prove   # solo qui
    if not (fuori := _a_memoria(stato, lo_fa_jack.le_sue_parole(stato), risposta, quali=True)):
        return []
    # «Qual è la mail del comune?» da sola sembra la sua posta: ma se ha cercato, e solo sul web, quel recapito o l'ha letto li' o se l'e' inventato (30/12/2026). Qui non esce niente: si avvisa e basta.
    if not mai_cercato._dal_web(stato, mai_cercato._richieste(stato)) and (not stato.get("letto_web") or basta_cosi.della_ditta(stato) or mai_cercato.nel_messaggio(stato) or basta_cosi.vuole_un_testo(stato) and not _A_CHI_SCRIVE.search(_liscio(lo_fa_jack.le_sue_parole(stato)))):
        return []
    noti = senza_prove._noti()   # il Telefono Amico, l'INPS: i numeri che l'app sa gia'. A chi sta male non si dice «questo non l'ho letto da nessuna parte» (30/12/2026)
    return [y for y in dict.fromkeys(y.lstrip("(") if ")" not in y else y for r in fuori for y in r) if re.search(r"[^\W\d_]{2}", y) or re.sub(r"\D", "", y) not in noti]


def dillo(stato: dict, risposta):
    """Le ricerche sono finite, e nella risposta c'e' ancora un telefono o un indirizzo mai letto: chi legge almeno lo sa. Con un documento, la posta o un file di mezzo no: potrebbe venire da li'."""
    if not (fuori := _inventati(stato, risposta)):
        return risposta
    from . import come_lo_voleva   # solo qui
    return come_lo_voleva.sopra_la_domanda(risposta, NOTA.format(", ".join(f"«{x}»" for x in fuori[:12])))


# «### Da vedere ora (aperte a Capodanno)», «### Altre sedi»: un titolo che non e' il nome di un posto.
_DI_TUTTO = re.compile(r"\b(?:altr[eio]|da (?:vedere|visitare|non perdere)|le|gli|i|in corso|apert[eio]|tutt[eio]|principali|migliori|gratuit[eio]|per (?:bambini|famiglie)|mostre|concerti|eventi|ristoranti|hotel|musei|questo weekend|other|best|top|all)\b", _I)


def _prezzi_di(testo: str) -> list:
    from . import prezzi_letti   # qui: si appoggia a questo
    return prezzi_letti._detti(prezzi_letti._unite(testo))


_VERSO_IL_PREZZO = re.compile(r"(?:[\s:,;(–—-]|\b(?:a partire|circa|intorno|sui|sugli|da|a|ai|al|di|per|solo|appena|intero|ridott[oi]|bigliett[oi]|ingress[oi]|prezz[oi]|cost[oai]|costano|tariff[ae]|from|about|only|tickets?)\b)+$", _I)


def _senza_i_prezzi(riga: str) -> str:
    """«Matisse – MUDEC – circa 14 €», «5 febbraio – Sfera Ebbasta: circa 55 €»: quello che si va a cercare non si scrive nella ricerca, e il nome si'."""
    from . import prezzi_letti   # qui: si appoggia a questo
    pezzi = []
    for p in re.split(r"\s[–—]\s", riga):
        if detti := _prezzi_di(p):
            p = _VERSO_IL_PREZZO.sub("", prezzi_letti._unite(p)[:detti[0][0].start()][-300:])
        if len(re.findall(r"[^\W_]", p)) > 2:
            pezzi.append(p)
    return " – ".join(pezzi) if pezzi else riga


def _uno_per_posto(righe: list[str]) -> list[str]:
    """Quattro mostre a Palazzo Reale e una al MUDEC: prima una per posto, cosi' si sa qualcosa di tutti."""
    visti, prima, dopo = set(), [], []
    for r in righe:
        posti = {_liscio(p) for p in re.split(r"\s[–—]\s", r)[1:] if re.match(r"[A-ZÀ-Þ]", p.strip()) and not _UNA_DATA.search(_liscio(p))}
        (dopo if posti & visti else prima).append(r)
        visti |= posti
    return prima + dopo


class Manca(NamedTuple):
    perche: str                   # che cosa si dice all'AI
    ricerche: tuple[str, ...]     # quelle che sa scrivere il programma
    altre: bool = False           # serve anche un'AI svelta che la dica in altri modi
    dato: Dato | None = None      # si cerca un dato solo, una ricerca per riga: basta l'anteprima che ce l'ha
    corte: tuple[str, ...] = ()   # le stesse, una per una, con meno parole
    righe: tuple[str, ...] = ()   # le cose a cui manca

    def _dove(self, testo: str) -> int:
        """Dove sta il dato in quel testo. Il prezzo di un biglietto vuole accanto la parola «biglietti», e non un parcheggio o la metropolitana. -1 = non c'e'."""
        f = _liscio(testo)
        for m in itertools.islice(self.dato.c_e.finditer(f), 20) if self.dato else ():
            vicino = _FINE_FRASE.split(f[max(0, m.start() - 90):m.start()])[-1] + m[0] + _FINE_FRASE.split(f[m.end():m.end() + 60])[0]
            if self.dato.parola != "prezzo biglietti" or _BIGLIETTI.search(vicino) and not _ALTRI_BIGLIETTI.search(vicino):
                return m.start()
        return -1

    def lo_dice(self, testo: str) -> bool:
        return self._dove(testo) >= 0

    def intorno(self, testo: str, largo: int = 260) -> str:
        """Il pezzo di testo che lo dice."""
        testo = " ".join(testo.split())
        if len(testo) <= largo:
            return testo
        da = max(0, min(self._dove(testo) - largo * 2 // 3, len(testo) - largo))
        return ("…" if da else "") + testo[da:da + largo] + ("…" if da + largo < len(testo) else "")


_FINE_FRASE = re.compile(r"[.!?](?=\s)|[;\n|]")
_BIGLIETTI = re.compile(r"\bbigliett\w+|\btickets?\b|\bprevendit\w+|\bposto unico\b", _I)
_ALTRI_BIGLIETTI = re.compile(r"\b(?:atm|metro\w*|bus|autobus|tram|treno|navett\w|parchegg\w+|parking|ordinario|urban[oi]|malpensa express|taxi)\b", _I)


def _per_riga(perche: str, righe: list[str], parola: str, dato: Dato, dove: str, anno: str) -> Manca:
    righe = [_senza_i_prezzi(r) for r in _uno_per_posto(righe)] if dato.parola == "prezzo" else righe
    coppie = dict((_per_una_riga(r, parola, dove, anno), _per_una_riga(r, parola, dove, anno, corta=True)) for r in reversed(righe[:PER_RIGA]))
    lunghe = tuple(reversed(coppie))
    return Manca(perche, lunghe, False, dato._replace(parola=parola), tuple(coppie[x] for x in lunghe), tuple(_liscio(_il_nome(r)) for r in righe[:PER_RIGA]))


def altro_da_fare(stato: dict) -> bool:
    """In un lavoro a tappe questi controlli valgono solo per quelle dove vuole sapere una cosa: «rinomina le foto per data» non aspetta un dato (30/12/2026: erano spenti in tutte, e «✓ Il prezzo lo trovi nella sezione «Menù»»)."""
    return tappe.attive(stato) and not lo_fa_jack._cerca_e_basta(stato)


_VUOLE_I_POSTI = re.compile(r"\b(?:ristoranti|trattorie|pizzerie|osterie|locali|hotel|alberghi|agriturismi|b&b|negozi|palestre|piscine|centri|officine|farmacie|spiagge|bar|pub|discoteche|cinema|teatri|musei|campeggi|campi estivi)\b(?=.*\b(?:a|ad|in|nel|nella|vicino|zona) (?!casa\b)\w{3,})", _I)
_CATEGORIA = re.compile(r"^\W{0,6}(?:\d{1,2}[.)]\s*)?\W{0,4}(?:ristoranti|trattorie|pizzerie|osterie|locali|hotel|alberghi|agriturismi|b&b|bed and breakfast|negozi|palestre|piscine|centri|officine|farmacie|spiagge|bar|pub|discoteche|strutture|pacchetti|catene|grandi|piccoli|formule|menu|serate)\b(?P<dopo>[^:–—\n|]{0,70})", _I)


def solo_categorie(chiesto: str, risposta: str) -> bool:
    """«Ristoranti aperti a Capodanno a Lecce» → «Trattorie e pizzerie: 50–70 €», «Ristoranti stellati: 150–300 €»: e quali, non lo dice (30/12/2026)."""
    if not _VUOLE_I_POSTI.search(chiesto) or re.search(r"\b(?:differenz\w+|meglio|conviene|in genere|di solito)\b", chiesto):
        return False
    voci = [r for r in risposta.split("\n") if re.match(r"\s{0,6}(?:[-*•]|\d{1,2}[.)])\s", r)]
    nude = [r for r in voci if (m := _CATEGORIA.match(r)) and not re.search(r"(?<!^)\b[A-ZÀ-Þ][\w'’]{2,}", m["dopo"])]
    return len(nude) >= 3 and len(nude) >= 0.7 * len(voci)


def li_sa_gia(stato: dict) -> bool:
    """I cinema della sua citta' li ha appena letti tutti il server (film_in_chat.py): «stasera per bambini non c'e' niente» e' la risposta. Cercando ancora si finiva su un altro sito, e un cartone di domani diventava di stasera (AI vera, 31/12/2026)."""
    return "lette" in (stato.get("della_citta") or ()) and not stato.get("sul_pc")


def che_cosa(stato: dict, risposta) -> Manca | None:
    """Che cosa manca alla risposta, se si puo' ancora cercare. None = va bene cosi', o non e' roba da web."""
    with tappe.come_da_sola(stato):
        return None if altro_da_fare(stato) else _che_cosa(stato, risposta)


# «Il sito del Comune non risponde: per le date esatte ti consiglio di andare su comune.bari.it» (AI vera, 30/12/2026): le stesse date stavano in altre tre pagine trovate.
_NON_SI_E_APERTO = re.compile(r"\b(?:non (?:risponde|(?:e|era|sono) raggiungibil\w|si apr\w{1,4}|(?:posso|riesco a|potevo) (?:conferm|verific|legger|aprir|garantir|controll)\w*|(?:ho|sono) (?:potut|riuscit)\w (?:a )?(?:legger|aprir|verific|controll|consult|conferm|entrar)\w*)|"
                               r"could ?n[o']?t (?:open|read|verify|confirm|access|load))\b")
_VACCI_TU = re.compile(r"\b(?:ti (?:consiglio|suggerisco|conviene|invito)\b[^.!?\n]{0,30}\b(?:andar|consult|controll|verific|visit|guard|contatt|chiam|telefon)\w*|"
                       r"(?:consulta|visita|controlla|verifica|contatta|vai|guarda|telefona|chiama)(?:l[aoie])? (?:direttamente |anche |tu )?(?:su|sul|sulla|sui|il|la|lo|i|le|l'|al|allo|alla|nel|nella)\b|check the (?:official )?(?:site|website))")


def _si_e_arreso(risposta: str) -> bool:
    """Non ha potuto leggere una pagina, e a guardarci manda l'utente."""
    p = _liscio(risposta[:6000])
    return bool(_NON_SI_E_APERTO.search(p) and _VACCI_TU.search(p))


# «Per sapere come si paga ti conviene controllare il sito del Comune»: era proprio quello che aveva chiesto («come si paga la TARI a Bari e quando scade?»), e la pagina era fra quelle trovate (AI vera, 31/12/2026).
_PER_SAPERLO = re.compile(r"\bper (?:sapere|conoscere|vedere|scoprire|capire) (?:(?:esattamente|precisamente|bene|di preciso) )?(?P<cosa>(?:come|quando|quanto|dove|chi|qual[ei]|(?:a )?che) (?:(?:si|ti|e|sono|va|vanno|devi|puoi|ci|il|lo|la|i|gli|le) ){0,2}[a-z]{4,})\b[^.!?\n]{0,260}")


def _lo_lascia_a_lui(chiesto: str, risposta: str) -> str:
    """La parte della sua domanda («come si paga») che la risposta gli dice di guardarsi da solo. "" = nessuna."""
    sua = _liscio(chiesto)
    return next((m["cosa"] for m in _PER_SAPERLO.finditer(_liscio(risposta[:6000])) if _VACCI_TU.search(m[0]) and re.search(rf"\b{re.escape(m['cosa'])}\b", sua)), "")


def _che_cosa(stato: dict, risposta) -> Manca | None:
    chiesto = lo_fa_jack.le_sue_parole(stato)
    if (not isinstance(risposta, str) or len(risposta.strip()) < 20 or (secondo := bool(stato.get("cercato_da_capo"))) and (stato.get("cercato_a_vuoto") or stato.get("cercato_due_volte") or not stato.get("righe_cercate")) or stato.get("vocale") or stato.get("privata") or stato.get("detto_no") or stato.get("schermo_fermato") or not isinstance(chiesto, str) or not 5 < len(chiesto) <= 700
            or "ricerca_web" not in str(stato.get("nomi_attivi") or "") or not (cercato := _solo_web(stato)) and not _mai_guardato(stato) or lo_fa_jack._SI_SCRIVE.search(_liscio(chiesto)) or lo_fa_jack._e_un_comando(risposta)):
        return None
    lasciato = _lo_lascia_a_lui(chiesto, risposta) if cercato and not secondo else ""
    arreso = bool(lasciato) or cercato and not secondo and _si_e_arreso(risposta)
    if lo_fa_jack._VUOLE_SAPERLO.search(_liscio(chiesto)) and not arreso:   # «come si paga la TARI?»: a una spiegazione non manca niente, se non dice che il sito non rispondeva
        return None
    from . import in_che_citta, mai_cercato   # solo qui: si appoggiano a questo
    if in_che_citta.giusta(stato, risposta) and in_che_citta._da_qualcosa(risposta):   # «in quale citta'?», coi film gia' elencati: cercare ancora non gliela fa sapere
        return None
    oggi, f, intera = cerca_bene.oggi_da_lui(), _liscio(chiesto), mai_cercato.unita(stato)
    if not secondo and (righe := _a_memoria(stato, chiesto, risposta)) and (cercato or mai_cercato._dal_web(stato, mai_cercato._richieste(stato))):
        dove = cerca_bene.capisci(intera).dove
        return Manca("Nella risposta c'e' un telefono o un indirizzo che non sta in niente di quello che hai letto: un recapito a memoria non si da'.",
                     tuple(dict.fromkeys([*_in_altri_modi(intera, oggi)[:2], *(_per_una_riga(r, "indirizzo telefono", dove, "") for r in righe if _un_nome(r, intera))]))[:QUANTE])
    if not cercato or li_sa_gia(stato):
        return None
    if not secondo and (vecchie := _scadute(chiesto, risposta, oggi)):
        return Manca(f"L'utente lo vuole ancora aperto, e oggi e' {giorno_giusto.dice(oggi)}: {', '.join(vecchie[:4])} e' gia' passato, quindi quello non vale.", tuple(_in_altri_modi(intera, oggi)), True)
    for dato in _DATI:
        if not dato.chiede.search(f) and not (dato.parola == "telefono" and _SI_CHIAMA.search(f)):
            continue
        ne_parla, c_e = _ne_parla_e_basta(risposta, dato), bool(dato.c_e.search(_liscio(risposta)))
        parola = "prezzo biglietti" if dato.parola == "prezzo" and "bigliett" in f else dato.parola
        in_elenco = (_LO_VUOLE_IN_ELENCO.search(f) or lo_fa_jack.lo_vuole_trovato(stato, chiesto)) and lo_fa_jack._cerca_e_basta(stato)
        mai = frozenset()
        if in_elenco and c_e and dato.parola == "prezzo":   # «circa 15 €» accanto a dodici mostre, e non l'aveva letto da nessuna parte: di quelle il prezzo manca (30/12/2026)
            from . import prezzi_letti
            mai = frozenset(prezzi_letti.inventati(stato, risposta, a_occhio=True))
        if in_elenco and (righe := [r for r in righe_senza(risposta, dato, mai, _liscio(chiesto)) if _liscio(_il_nome(r)) not in (stato.get("righe_cercate") or ())]) and (ne_parla or mai or len(righe) > 1 and not c_e):
            dove, anno = cerca_bene.capisci(intera).dove, _anno(f"{chiesto}\n{risposta}", oggi)
            quante = "una" if len(righe) == 1 else str(len(righe))
            return _per_riga(f"L'utente ti ha chiesto anche questo: {parola}. Per {quante} delle cose che hai trovato non c'e', e l'hai lasciato a lui.", righe, parola, dato, dove, anno)
        if ne_parla and not c_e and not secondo:
            return Manca(f"L'utente ti ha chiesto questo: {parola}. Nella risposta non c'e'.", tuple(_in_altri_modi(intera, oggi, parola)), True)
    if secondo:   # la seconda volta si cerca solo quello che manca accanto alle cose nuove
        return None
    if solo_categorie(f, risposta):
        return Manca("L'utente vuole sapere quali sono, e nella risposta ci sono solo categorie («trattorie», «hotel»): servono i nomi, col prezzo, il telefono o l'indirizzo che leggi.", tuple(_in_altri_modi(intera, oggi)), True)
    if lo_fa_jack._cerca_e_basta(stato) and _a_vuoto(chiesto, risposta) and not (lo_fa_jack._vale(stato) and cerca_bene.altrove(chiesto, [])):   # un hotel, un treno, una bici usata: li' si va avanti nel browser, coi filtri gia' messi
        return Manca("Hai scritto che quello che voleva l'utente non l'hai trovato, dopo aver cercato poco.", tuple(_in_altri_modi(intera, oggi)), True)
    if lo_fa_jack._cerca_e_basta(stato) and lasciato:
        return Manca(f"L'utente ti ha chiesto anche questo: {lasciato}. Gli hai scritto di guardarselo da solo.", tuple(_in_altri_modi(intera, oggi, lasciato)), True)
    if lo_fa_jack._cerca_e_basta(stato) and arreso:
        return Manca("Una pagina non si e' aperta, e quello che manca l'hai lasciato da guardare all'utente: sta anche in altri siti.", tuple(_in_altri_modi(intera, oggi)), True)
    if lo_fa_jack._cerca_e_basta(stato) and _solo_dove(chiesto, risposta):
        return Manca("Hai scritto dove andare a guardare, e quello che voleva l'utente non c'e'.", tuple(_in_altri_modi(intera, oggi)), True)
    if lo_fa_jack._cerca_e_basta(stato) and _il_primo_e_chiuso(chiesto, risposta, oggi):
        return Manca("Quello che hai trovato non va bene: e' chiuso, finito, scaduto o esaurito, e l'utente ne vuole uno che vada bene adesso. Se nemmeno qui ce n'e' un altro, dillo.", tuple(_in_altri_modi(intera, oggi)), True)
    return None


_FALLA = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Cercare non si propone: si cerca. Fallo adesso con ricerca_web, con parole diverse da quelle gia' usate{gia}. Poi rispondi per intero, con quello che avevi gia' trovato e "
          "quello che trovi adesso; se non salta fuori niente dillo in una riga, senza chiedere se devi continuare.")
_PROPONE_DI_CERCARE = re.compile(r"\b(?:cerc|ricerc|controll|guard|verific|approfond|search|look|check|busc|busq|cherch|such|procur)\w*", _I)


# «Sì, ci sono diverse offerte. Vuoi che ti apra qualcuno di questi link?», e nemmeno un annuncio: le pagine le apre lei, e poi risponde (AI vera, 30/12/2026).
_SI_OFFRE_DI_APRIRLE = re.compile(r"\b(?:(?:vuoi|preferisci) (?:davvero )?che (?:io )?(?:(?:ti|lo|la|li|le|ne) )?(?:provi (?:a|ad) )?|(?:posso|potrei) (?:anche )?(?:provare (?:a|ad) )?|se (?:vuoi|preferisci|ti va),? )(?:apr|legg|guard|controll|entr|verific)\w*\b[^?\n]{0,60}?\b(?:link|annunc\w|pagin\w|sit[oi]|portal\w|risultat\w|collegament\w|elenc\w+)\b", _I)
_UNA_RIGA_DI_DATI = re.compile(r"(?m)^[ \t]{0,6}(?:[-*•|]|\d{1,2}[.)])[ \t]{0,3}\S|https?://|\d ?(?:€|euro\b)|\b\d{1,2}[:.]\d\d\b|\b0\d{2,3}[ /.-]?\d{5}|```")
_APRILE_TU = ("(Controllo automatico di Jack, non dell'utente) Hai scritto «{frase}». Non si propone: si fa. Apri tu adesso, con leggi_pagina_web, le pagine che hai trovato (due o tre bastano) e rispondi per intero con quello che c'e' scritto: nomi, posti, prezzi, date. "
              "Se non si aprono, riporta quello che dicono i risultati della ricerca, coi loro link, senza chiedere se devi continuare.")


def aprile_tu(stato: dict, risposta) -> str:
    if not isinstance(risposta, str) or not 40 < len(risposta) < 900 or stato.get("cerca_lei") or stato.get("vocale") or stato.get("privata") or stato.get("detto_no") or stato.get("sul_pc") or "leggi_pagina_web" not in str(stato.get("nomi_attivi") or "") or _UNA_RIGA_DI_DATI.search(risposta):
        return ""
    from . import basta_cosi   # lui conosce questo modulo
    frase = next((f for f in lo_fa_jack._frasi(risposta) if _SI_OFFRE_DI_APRIRLE.search(_liscio(f))), "")
    if not frase or basta_cosi.vuole_un_testo(stato) or lo_fa_jack._si_fa_solo_li(lo_fa_jack._scelto_da_lui(stato)):
        return ""
    stato["cerca_lei"] = True
    return _APRILE_TU.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200])


def si_offre(stato: dict, risposta) -> str:
    """«Vuoi che provi una ricerca piu' mirata sui siti di biglietti?»: quelle dell'app non hanno trovato niente, e la sua la fa lei, senza chiedere. Una volta sola, "" se va bene cosi'."""
    with tappe.come_da_sola(stato):
        return _si_offre(stato, risposta) or aprile_tu(stato, risposta)


def _si_offre(stato: dict, risposta) -> str:
    if (not isinstance(risposta, str) or not stato.get("cercato_a_vuoto") or stato.get("cerca_lei") or stato.get("vocale") or stato.get("privata") or stato.get("detto_no") or not lo_fa_jack._cerca_e_basta(stato)
            or "ricerca_web" not in str(stato.get("nomi_attivi") or "")):
        return ""
    frase = next((f for f in lo_fa_jack._frasi(risposta) if lo_fa_jack._SI_OFFRE.search(p := _liscio(f)) and _PROPONE_DI_CERCARE.search(p)), "")
    if not frase:
        return ""
    stato["cerca_lei"] = True
    gia = [str(p[0]).partition("(")[2].rstrip(")") for p in getattr(stato.get("quaderno"), "passi", None) or () if str(p[0]).startswith(_FUORI[:2])][-3:]
    return _FALLA.format(frase=" ".join(re.sub(r"[«»]", "", frase).split())[:200], gia=f" ({'; '.join(re.sub(r'^(?:query|cosa)=', '', g)[:80] for g in gia)})" if gia else "")


# ------------------------------------------------------------------ la stessa domanda, detta da un'AI svelta

def altri_modi(stato: dict) -> list[dict]:
    """La richiesta a un'AI svelta: tre ricerche scritte in un altro modo."""
    gia = [str(p[0]) for p in getattr(stato.get("quaderno"), "passi", None) or () if str(p[0]).startswith(_FUORI[:2])][-4:]
    with tappe.come_da_sola(stato):
        chiesto = lo_fa_jack._detto(stato)
    return [{"role": "user", "content": f"Oggi e' {giorno_giusto.dice(cerca_bene.oggi_da_lui())}. Una persona ha chiesto: «{chiesto}». Le ricerche gia' fatte non l'hanno trovato: {'; '.join(gia) or 'nessuna'}.\n"
             "Scrivi altre 3 ricerche per un motore di ricerca, diverse da quelle e fra loro, che lo troverebbero: parole precise, il nome del posto, il mese e l'anno se conta quando. Una per riga, nella lingua della persona, "
             "senza numeri davanti, senza virgolette e senza altro testo."}]


def lette(testo) -> list[str]:
    """Le ricerche scritte dall'AI svelta, una per riga."""
    fuori = []
    for r in str(testo or "").split("\n"):
        r = " ".join(re.sub(r"^\s*(?:[-*•]|\d{1,2}[.):])\s*", "", r).strip(" \"'«»“”`").split())
        if 8 <= len(r) <= 140 and len(re.findall(r"[^\W\d_]{3,}", r)) >= 2 and not r.endswith(":") and not lo_fa_jack.non_sono_parole(r):
            fuori.append(r)
    return fuori[:3]


_BLOCCO = re.compile(r"(?m)^(?=- )")
_DOVE = re.compile(r"\((https?://[^\s()]{4,300})\)")


def senza_doppioni(trovati: list[tuple[str, str]], quanto: int = 2600) -> list[tuple[str, str]]:
    """[(ricerca, che cosa ha trovato)]: la stessa pagina una volta sola, l'avviso in testa solo alla prima, e il giusto di ognuna. Un'AI piccola in cinque pagine uguali si perde."""
    visti, fuori = set(), []
    for query, testo in trovati:
        testa, *blocchi = _BLOCCO.split(testo or "")
        tenuti, lungo = [], 0
        for b in blocchi:
            dove = m[1] if (m := _DOVE.search(b)) else b[:80]
            if dove in visti or lungo and lungo + len(b) > quanto:
                continue
            visti.add(dove)
            tenuti.append(b.strip()[:quanto])
            lungo += len(b)
        if tenuti:
            fuori.append((query, ("" if fuori else testa) + "\n".join(tenuti)))
    return fuori


_NOTA = ("(Controllo automatico di Jack, non dell'utente) {perche} Le ricerche che mancavano le ha appena fatte l'app, tutte insieme: qui sopra c'e' quello che hanno trovato. L'utente ha chiesto «{chiesto}» e vede solo l'ultima "
         "risposta: ridagliela intera, con quello che avevi gia' trovato e coi dati nuovi, ognuno preso da quello che hai letto. Se una di quelle pagine lo dice meglio, leggila con leggi_pagina_web. Quello che non c'e' nemmeno qui dillo "
         "in una riga sola, col suo nome: niente a memoria, e non mandare l'utente a cercarselo. Di questo controllo, e di come hai letto i dati, non parlargli.")


def nota(stato: dict, manca: Manca) -> str:
    with tappe.come_da_sola(stato):
        return _NOTA.format(perche=manca.perche, chiesto=lo_fa_jack._detto(stato))

