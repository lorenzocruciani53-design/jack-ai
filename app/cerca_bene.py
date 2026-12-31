"""Le parole giuste nella ricerca di un sito, e i risultati gia' filtrati (28/12/2026).

«Guidami su Subito a trovare una bici usata a Milano sotto i 200 euro»: Jack scriveva tutta la frase nella casella, zero risultati, e il prezzo massimo non lo trovava. «Un hotel a Napoli per il 10
gennaio sotto i 100 euro»: otto volte «Napoli» in una casella col suo calendario. Quello che vuole una persona sono sempre le stesse cose: che cosa, dove, quando, fino a quanto. E i siti piu' usati
hanno tutti un indirizzo che apre i risultati gia' cosi', lo stesso che si apre premendo «Cerca» dopo aver messo i filtri.
- capisci():  che cosa vuole, in pezzi: la cosa, il posto, i giorni, il prezzo;
- diretto():  l'indirizzo dei risultati su quel sito, coi filtri gia' messi. "" = quel sito non si sa, o manca un pezzo;
- da_dove():  non ha detto quale sito: quello dove si cerca di solito quella cosa;
- parole():   quello che si scrive in una casella di ricerca: «bici», non tutta la frase.
Gli indirizzi sono provati uno per uno col browser di Jack: se un giorno un sito li cambia si apre la sua pagina iniziale, e si cerca li' come prima."""
from __future__ import annotations

import asyncio
import base64
import datetime
import re
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, replace
from urllib.parse import quote, quote_plus, unquote_plus

import httpx

from . import cielo, conti_detti, dove_eravamo, estranei, fine_sito, guida_strade, lavoro_pc, lo_fa_jack, ora_giusta, parole_pc, pc_pagina, solo_la_cosa, tempo

_I = re.IGNORECASE


@dataclass(frozen=True, slots=True)
class Voluto:
    cosa: str = ""                               # «bici», «cuffie bluetooth»
    dove: str = ""                               # «Milano», o dove va
    da: str = ""                                 # da dove parte
    minimo: int = 0
    massimo: int = 0
    usato: bool = False
    meno_caro: bool = False
    giorni: tuple[datetime.date, ...] = ()
    persone: int = 0
    affitto: bool = False
    ora: int | None = None                       # da che ora: «domani mattina» 6, «alle 18» 18
    mese: datetime.date | None = None            # «a febbraio», senza dire il giorno: il primo del mese
    notti: int = 0                               # «per una settimana» 7
    settimana: bool = False                      # «la settimana prossima», «un weekend di giugno»: il giorno l'ha messo l'app
    bambini: int = 0                             # «una famiglia con due bambini»: oltre alle «persone»
    eta: tuple[int, ...] = ()                    # gli anni dei bambini, se li ha detti
    entro: tuple[int, int] | None = None         # «devo essere a Roma alle 9»: a che ora deve gia' essere li'


# ------------------------------------------------------------------ che cosa vuole

_CIFRA = r"(?P<{0}>\d{{1,3}}(?:[. ]\d{{3}})+|\d{{1,6}})(?:,\d{{1,2}})?"
_NON_SOLDI = r"(?!\s*(?:km|chilometri|metri|mq|m2|kg|chili|grammi|litri|cm|mm|gb|tb|mb|pollici|anni|giorni|notti|ore|minuti|mesi|settimane|person[ae]|post[oi]|local[ei]|van[oi]|stell[ae]|scal[oi]|cambi[o]?|ospit[ei]|adult[oi]|bambin[oi]|stanz[ae]|camer[ae]|bagn[oi]|pian[oi]|watt|volt|mah|porte|pezzi|pagine|nott[ei]|minut[oi]|or[ae]|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|[/:.\-]\d)\b)(?!\d)"
_FRA_DUE = re.compile(rf"\b(?:tra|fra|da(?:i|gli)?|between|from|entre|zwischen)\s{{1,3}}(?:i\s{{1,3}}|gli\s{{1,3}})?{_CIFRA.format('min')}\s{{0,3}}(?:€|euros?|eur)?\s{{1,3}}(?:e|a|ai|agli|ed|and|to|y|et|und)\s{{1,3}}(?:i\s{{1,3}}|gli\s{{1,3}})?{_CIFRA.format('max')}\s{{0,3}}(?:€|euros?\b|eur\b)", _I)
_FINO_A = re.compile(rf"(?:\b(?:che\s{{1,3}})?(?:cost\w+|spend\w+|stia\w*|restando|rimanendo)\s{{1,3}})?\b(?:sotto(?:\s{{1,3}}a)?(?:\s{{1,3}}(?:i|gli|le|ai|agli|alle))?|(?:che\s{{1,3}})?non\s{{1,3}}super\w{{1,4}}(?:\s{{1,3}}(?:i|gli|le))?|entro(?:\s{{1,3}}(?:i|gli))?|(?:a|con|per|di)?\s{{0,3}}meno\s{{1,3}}di|(?:al|un|prezzo|budget)?\s{{0,3}}(?:massimo|max\.?)(?:\s{{1,3}}(?:di|a|i))?|fino\s{{1,3}}a(?:i|gli)?|"
                     rf"non\s{{1,3}}(?:pi[uù]|oltre|sopra)(?:\s{{1,3}}(?:di|i|gli|caro\s{{1,3}}di))?|(?:che\s{{1,3}})?(?:non|senza)\s{{1,3}}(?:(?:mi|ci|voglio|vorrei|posso|vogliamo|possiamo|devo)\s{{1,3}}){{0,2}}(?:cost|spend|super|and|vad)\w{{1,5}}\s{{1,3}}(?:pi[uù]|oltre|sopra)(?:\s{{1,3}}(?:di|i|gli|a|ai))?|con\s{{1,3}}(?:un\s{{1,3}})?budget\s{{1,3}}(?:di\s{{1,3}}|massimo\s{{1,3}}(?:di\s{{1,3}})?)?|under|below|less\s{{1,3}}than|up\s{{1,3}}to|menos\s{{1,3}}de|hasta|moins\s{{1,3}}de|unter|bis)\s{{0,3}}(?:circa\s{{1,3}})?€?\s{{0,3}}{_CIFRA.format('max')}{_NON_SOLDI}\s{{0,3}}(?:€|euros?\b|eur\b)?"
                     r"(?:\s{1,3}(?:al\s{1,3}massimo|a\s{1,3}notte|a\s{1,3}testa|a\s{1,3}persona|al\s{1,3}mese|per\s{1,3}notte|totali))*", _I)
_AL_MASSIMO = re.compile(rf"\b{_CIFRA.format('max')}\s*(?:€|euros?\b|eur\b)\s*(?:al\s+massimo|massimo|max\b|o\s+meno)|\b(?:ho|avrei|budget(?:\s+di)?|spendere)\s+(?:un\s+budget\s+di\s+)?(?:al\s+massimo\s+|massimo\s+)?{_CIFRA.format('budget')}\s*(?:€|euros?\b|eur\b)(?:\s+(?:da\s+spendere|di\s+budget))?", _I)
_ALMENO = re.compile(rf"\b(?:(?:sopra(?:\s+(?:i|gli))?|almeno|da(?:i|gli)|oltre(?:\s+(?:i|gli))?|pi[uù]\s+di|minimo|over|more\s+than)\s*€?\s*{_CIFRA.format('min')}\s*(?:€|euros?\b|eur\b)(?:\s+in\s+su)?|da\s*€?\s*{_CIFRA.format('poi')}\s*(?:€|euros?\b|eur\b)\s+in\s+su)", _I)
_CIRCA = re.compile(rf"\b(?:(?:intorno|attorno)\s{{1,3}}a(?:i|gli|lle)?|circa|sui|sugli|da|pi[uù]\s{{1,3}}o\s{{1,3}}meno|around|about)\s{{1,3}}€?\s{{0,3}}{_CIFRA.format('n')}\s{{0,3}}(?:€|euros?\b|eur\b)(?:\s{{1,3}}(?:a\s{{1,3}}notte|a\s{{1,3}}testa|a\s{{1,3}}persona|al\s{{1,3}}mese|per\s{{1,3}}notte))?|\b{_CIFRA.format('poi')}\s{{0,3}}(?:€|euros?\b|eur\b)\s{{1,3}}(?:circa|pi[uù]\s{{1,3}}o\s{{1,3}}meno)\b", _I)   # «intorno ai 500 euro»: fra 400 e 600
_USATO = re.compile(r"\b(?:usat[oaie]|di\s+seconda\s+mano|second[- ]?hand|used|segunda\s+mano|d'occasion|gebraucht\w*)\b", _I)
_MENO_CARO = re.compile(r"\b(?:(?:il|la|lo|i|gli|le|quell[oaie]|un|una)\s+)?(?:(?:pi[uù]|molto|abbastanza)\s+(?:economic\w+|convenient\w+|basso)|meno\s+(?:car[oaie]|costos[oaie])|che\s+cost\w+\s+(?:di\s+)?(?:meno|poco)|al\s+(?:miglior|minor)\s+prezzo|al\s+prezzo\s+pi[uù]\s+basso|a\s+(?:buon|poco|basso)\s+prezzo|"
                        r"economic(?:o|a|i|he)|cheap(?:est)?|m[aá]s\s+barat\w+|barat\w+|moins\s+ch\w+|pas\s+cher\w*|billig\w*|g[uü]nstig\w*)\b", _I)
_PERSONE = re.compile(r"\b(?:per|x|siamo(?:\s+in)?|for)\s+(?:(?:massimo|max|almeno|circa)\s+)?(?P<n>\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|two|three|four)\s*(?:persone|adulti|ospiti|people|adults|posti)?(?=\s|[,.;!?]|$)(?!\s*(?:notti|giorni|euro|€|ore|mesi|anni|rate|volte|litri|kg|cm|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))", _I)
# «Due persone», «una persona sola», «viaggio da solo»: senza «per» vale solo per i viaggi e per dormire («una tenda 4 persone» e' una tenda).
_PERSONE_NUDE = re.compile(r"(?:\b(?:siamo\s+)?in\s+)?\b(?P<n>\d{1,2}|una?|due|tre|quattro|cinque|sei|sette|otto|one|two|three|four)\s+(?:person[ae]|adult[oi]|ospit[ei]|passegger[oi]|viaggiator[ei]|people|person|adults?|passengers?)\b(?:\s+sol[aeio]\b)?|\bin\s+(?P<in>[2-8]|due|tre|quattro|cinque|sei|sette|otto)(?=\s*(?:[,.;:!?]|$))|\b(?:da|parto\s+da|vado\s+da|viaggio\s+da)\s+(?P<solo>sol[oa])\b", _I)
_QUANTI = {"un": 1, "una": 1, "one": 1, "due": 2, "two": 2, "tre": 3, "three": 3, "quattro": 4, "four": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8}
# «Una famiglia con due bambini», «due adulti e un bambino di 3 anni»: gli alberghi vogliono sapere quanti sono e quanti anni hanno.
_BAMBINI = re.compile(r"(?:\b(?:pi[uù]|e|con|di\s{1,3}cui)\s{1,3})?\b(?P<n>\d|una?|un'|due|tre|quattro|cinque|one|two|three|a)\s{0,3}(?:bambin[oaie]|figli[oae]?|neonat[oaie]|ragazzin[oaie]|bimb[oaie]|child(?:ren)?|kids?)\b"
                      r"(?:\s{1,3}(?:di|da|aged?)\s{1,3}(?P<eta>\d{1,2}(?:\s{0,3}(?:,|e|ed|and)\s{0,3}\d{1,2}){0,4})\s{1,3}(?:ann[oi]|years?|(?P<mesi>mes[ei]|months?)))?", _I)
_A_NOTTE = re.compile(r"\b(?:a|per|ogni|al(?:la)?)\s{1,3}(?:notte|giorno)\b|\b(?:per|a)\s{1,3}night\b", _I)
_DI_CUI = re.compile(r"\b(?:di\s{1,3}cui|compres[iae]|inclus[iae]|including)\b", _I)
_AFFITTO = re.compile(r"\b(?:in\s+affitto|affittare|affitto|da\s+affittare|to\s+rent|for\s+rent|en\s+alquiler)\b", _I)
_NOTTI = re.compile(r"(?<!tra )(?<!fra )(?<!ogni )(?<!entro )(?:\bper\s+)?\b(?P<n>\d{1,2}|una|due|tre|quattro|cinque|sei|sette)\s+(?P<che>nott[ei]|giorni|settiman[ae])\b", _I)
_PARTI_DEL_GIORNO = ((re.compile(r"\b(?:di\s+|la\s+|nella\s+|in\s+)?mattin(?:a|ata|o)\b|\bmorning\b", _I), 6), (re.compile(r"\b(?:di\s+|nel\s+|il\s+)?pomeriggio\b|\bdopo\s+pranzo\b|\bafternoon\b", _I), 13), (re.compile(r"\b(?:di\s+|la\s+|in\s+)?ser(?:a|ata)\b|\bstasera\b|\bevening\b|\btonight\b", _I), 18))
_WEEKEND = re.compile(r"\b(?:(?:questo|il\s+prossimo|prossimo|nel|per\s+il|il)\s+)?(?:week\s?-?end|fine\s+settimana)\b", _I)
_WEEKEND_DEL = re.compile(r"\b(?:week\s?-?end|fine\s+settimana)\s+(?:del(?:l['’])?|of)\s*(?:the\s+)?\d{1,2}\b", _I)   # «per il weekend del 16 gennaio»: si torna la domenica
_QUANTI_KM = re.compile(r"[,;]?\s{0,3}\b(?:(?:e\s{1,3})?(?:con|che\s{1,3}abbia(?:no)?|di)\s{1,3})?(?:(?:meno|massimo|max|non\s{1,3}pi[uù]|al\s{1,3}massimo|sotto|entro|circa|fino)\s{1,3}(?:di\s{1,3}|i\s{1,3}|a\s{1,3})?)?(?:\d{1,3}[. ]?\d{3}|\d{1,3}\s?mila)\s{0,3}(?:km|chilometri)\b", _I)
_TORNO = re.compile(r"[,;]?\s*\b(?:e\s+)?(?:(?:con\s+)?(?:il\s+)?ritorno|torn(?:o|iamo|are|ando)|rientr(?:o|iamo|are|ando)|return(?:ing)?|back)\s+(?:il\s+|l'\s*|on\s+(?:the\s+)?|the\s+)?(?P<n>\d{1,2})\b"
                    r"(?!\s*(?:[:./]\d|euro|€|notti|giorni|persone|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))", _I)   # «torno il 6»: il mese l'ha detto prima
_OGGI = re.compile(r"\b(?:stasera|stanotte|oggi|in\s+questo\s+momento|today|tonight)\b", _I)
_DOMANI = re.compile(r"\b(?:dopodomani|domani|tomorrow|ma[nñ]ana|demain|morgen|amanh[aã])\b", _I)
# «The day after tomorrow», «pasado mañana» e «après-demain» erano domani: l'albergo si cercava per la notte prima (31/12/2026).
_FRA_DUE_GIORNI = re.compile(r"\b(?:(?:the\s{1,3})?day\s{1,3}after\s{1,3}tomorrow|pasado\s{1,3}ma[nñ]ana|apr[eè]s[-\s]{1,3}demain|[uü]bermorgen|depois\s{1,3}de\s{1,3}amanh[aã])\b", _I)
_SUL_PRESTO = re.compile(r"\b(domani|mattin(?:a|ata|o)|pomeriggio|sera(?:ta)?|stasera)\s{1,3}(?:sul\s{1,3})?(?:presto|prestissimo|tardi)\b", _I)   # «un idraulico a Lecce domattina presto»: si cercava «idraulico presto»

# «Guidami a trovare», «vai su Amazon e trovami», «mi serve»: come lo chiede, non che cosa.
_CHIEDE = re.compile(r"^\W*(?:(?:dove|(?:in|da)\s{1,3}(?:che|quale)\s{1,3}negozio|su\s{1,3}(?:che|quale)\s{1,3}sito)\s{1,3}(?:(?:mi|ci|ne|si)\s{1,3})?(?:(?:posso|possiamo|pu[oò]|puoi|potrei|conviene)\s{1,3})?(?:trov|compr|acquist|prend|prenot|ordin)\w{1,6}\b[\s,:]*|"   # «dove trovo delle cuffie sotto i 50 euro»
                     r"(?:quanto (?:mi )?(?:cost(?:a|ano|erebbe)|viene|vengono)|confront\w+|paragon\w+|mi servono|mi serve(?:rebbe)?|ho bisogno di|avrei bisogno di|sto cercando|riesci a|un attimo|per favore|per piacere|ciao|ehi|jack|okay|ok|allora|senti|scusa|e|poi|adesso|ora|mi|ci|io|puoi|potresti|vorrei|voglio|devo|dovrei|cerco|please|can you|i want to|i need|how to|how do i)\b[\s,:]*|"
                     r"(?:guid|accompagn|aiut|port|trov|cerc|mostr|consigli|prenot|compr|ordin|apr|guard|cont|leggi|scegli|prend|procur|segnal|find|search|show|book|look|busc|cherch|such)\w*(?:\s+(?:me|vedere|for|up))?[\s,:]+(?:a\s+|ad\s+)?|"
                     r"(?:vai|vado|andare|andiamo|entra|entrare|visita|go|fammi|fare|vedere|dimmi|dirmi|sapere|scoprire|a|ad|e|in|per|to|for|the)\b[\s,:]*(?=\S))+", _I)
_POI = re.compile(r"(?:\s*[,;.]\s*(?:e\s+)?|\s+(?:e|ed|poi|and|y|et|und)\s+)(?:poi\s+)?(?:dimmi|fammi|mostrami|dirmi|leggimi|aprim\w+|apri|elencami|scegli\w*|ordina\w*|confront\w*|mandam\w*|scrivim\w*|salva\w*|metti\w*|aggiung\w*|prenot\w*|compr\w*|riassum\w*|vedere|quant[oaie]|quale|qual|che|cosa|"
                  r"con\s+(?:prezz|recension|link|foto)|tell|show|give|list|dis|dime|sag)\w*\b.*$", _I | re.S)
_ORPELLI = re.compile(r"\bcon\s+(?:(?:un[ao]?|il|la|dei|delle)\s+|l['’])?(?:buon\w{0,2}|ottim\w|bell\w{0,2}|gran(?:de|di)?|discret\w|elevat\w|lung\w{1,2}|alt\w)\s+(?:batteria|autonomia|fotocamera|schermo|display|memoria|classe\s+energetica|capienza|qualit[aà]|audio|suono|potenza|durata|prestazioni)\b|\bl['’]un[oa]\b|\b(?:a\s+occhio(?:\s+e\s+croce)?|pi[uù]\s+o\s+meno|grosso\s+modo|indicativamente)\b|\bche\s+(?:(?:mi|ci|gli|le)\s+)?st\w{1,5}\s+bene(?:\s+(?:sopra|sotto|insieme))?\b|\b(?:ciascun[oa]|cadaun[oa]|ognun[oa]|al\s+pezzo|quell[oaie]|quegli|(?:che|e)\s+(?:abbia(?:no)?|sia(?:no)?|ha|hanno|vada(?:no)?\s+bene|funzioni(?:no)?)(?:\s+(?:il|la|lo|un|una|dei|delle))?|per\s+(?:me|noi|favore)|disponibil[ei]|in\s+vendita|qualche|qualcosa\s+(?:di|come)|un\s+paio\s+di|un\s+po'\s+di|alcun[ie]|tutt[ei]|tutti\s+gli|"
                      r"annunci(?:o)?(?:\s+(?:di|per))?|offert[ae](?:\s+(?:di|per))?|prezz[oi](?:\s+(?:dell['’]|(?:di|del|dello|della|dei|degli|delle|per)\b))?|il\s+costo\s+(?:di|del|della)|buon[oaie]|bell[oaie]|miglior[ei]|sul\s+sito|sito|(?:le\s+|la\s+)?ricett[ae]\s+(?:di|del|della|dello|dei|delle|degli|dell')|(?:il\s+)?significat[oi]\s+(?:di|del|della|dell')|(?:la\s+)?definizion[ei]\s+(?:di|del|della|dell')|online|on\s+line|su\s+internet|sul\s+web|con\s+le\s+recensioni\s+migliori)\b", _I)
_BORDI = re.compile(r"^(?:\W+|(?:il|lo|la|i|gli|le|l'|un|uno|una|un'|dei|degli|delle|del|dello|della|di|da|per|a|ad|in|con|e|su|che|the|an?|some|for|of|un[ae]?s?|des?|les?|ein\w*)\b(?=\s|'|$))+|(?:\W+|(?<=\s)(?:di|da|per|a|ad|in|con|e|su|sul|che|il|la|un|una|of|for|in|on|at|to|del|della|dal|dalla|al|alla|nel|nella|zona|vicino)$)+$", _I)
_DAVANTI_AL_POSTO = re.compile(r"(?:\b(?:vicino|intorno|attorno|nei\s+dintorni|nei\s+pressi|zona|in\s+zona|in\s+provincia|provincia|in\s+centro|centro)\s*)?\b(?:a|ad|in|di|al|alla|near|at|en|[àa])\s+$|\b(?:zona|quartiere)\s+$", _I)


def _pasqua(anno: int) -> datetime.date:
    a, b, c = anno % 19, anno // 100, anno % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    x = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * x) // 451
    return datetime.date(anno, (h + x - 7 * m + 114) // 31, (h + x - 7 * m + 114) % 31 + 1)


_FESTE = tuple((re.compile(rf"\b(?:(?:per|a|di|la\s+notte\s+di|il\s+giorno\s+di|for|on)\s+)?(?:{nome})\b", _I), quando) for nome, quando in (
    ("capodanno|san\\s+silvestro|new\\s+year'?s\\s+eve", lambda a: datetime.date(a, 12, 31)), ("la\\s+vigilia(?:\\s+di\\s+natale)?|christmas\\s+eve", lambda a: datetime.date(a, 12, 24)), ("natale|christmas(?:\\s+day)?", lambda a: datetime.date(a, 12, 25)),
    ("(?:la\\s+)?befana|(?:l')?epifania", lambda a: datetime.date(a, 1, 6)), ("san\\s+valentino|valentine'?s\\s+day", lambda a: datetime.date(a, 2, 14)), ("pasquetta|easter\\s+monday", lambda a: _pasqua(a) + datetime.timedelta(1)), ("pasqua|easter", _pasqua),
    ("ferragosto", lambda a: datetime.date(a, 8, 15)), ("halloween", lambda a: datetime.date(a, 10, 31)), ("(?:l')?immacolata", lambda a: datetime.date(a, 12, 8)), ("(?:gli\\s+)?ognissanti|(?:tutti\\s+)?i\\s+(?:santi|morti)", lambda a: datetime.date(a, 11, 1)),
    ("25\\s+aprile|(?:la\\s+)?(?:festa\\s+della\\s+)?liberazione", lambda a: datetime.date(a, 4, 25)), ("(?:1|primo)\\s+maggio", lambda a: datetime.date(a, 5, 1)), ("2\\s+giugno|(?:la\\s+)?festa\\s+della\\s+repubblica", lambda a: datetime.date(a, 6, 2))))
_CARNEVALE = (re.compile(r"\bcarnevale\b", _I), lambda a: _pasqua(a) - datetime.timedelta(47))   # il martedi' grasso


def di_festa(testo, oggi: datetime.date | None = None, che_viene: bool = False) -> tuple[list[datetime.date], int]:
    """(i giorni della festa che ha detto, l'anno con cui la chiamano le pagine): «a capodanno» detto a dicembre 2026 -> 31 dicembre 2026 e 1 gennaio 2027, e «Capodanno 2027». ([], 0) = non ne ha detta nessuna.
    Il 31 dicembre 2026 si cercava «Capodanno 2026», che per chi scrive le pagine e' quello di un anno prima: i concerti del 2025 sono usciti come «il programma di quest'anno» (AI vera, 31/12/2026).
    che_viene: «il prossimo Natale», il 28 dicembre, e' quello dopo; se no per qualche giorno e' ancora quello appena passato («i mercatini di Natale ci sono ancora?»)."""
    oggi, t = oggi or oggi_da_lui(), str(testo or "")[:4000]
    for regola, quando in (*_FESTE, _CARNEVALE):
        if not (m := regola.search(t)):
            continue
        ancora = 0 if che_viene else 12 if re.search(r"(?i)natale|christmas|vigilia", m[0]) else 6
        g = next(x for a in (oggi.year - 1, oggi.year, oggi.year + 1, oggi.year + 2) if (x := quando(a)) >= oggi - datetime.timedelta(ancora))
        capodanno = "capodanno" in m[0].lower()
        return [g, g + datetime.timedelta(1)] if capodanno else [g], g.year + capodanno
    return [], 0


# «Il weekend di Pasqua», «il ponte del 25 aprile»: la festa coi giorni liberi che ha attaccati.
_DI_PONTE = re.compile(r"\b(?:(?:per|nel|durante)\s{0,3})?(?:il\s{1,3}|l['’]\s{0,3})?(?:ponte|week\s?-?end|fine\s{1,3}settimana)\s{1,3}(?:lungo\s{1,3})?(?:(?:di|del|della|dei|degli|per)\s{1,3}|dell['’]\s{0,3})", _I)
_ATTACCATI = ((-2, 0), (-3, 0), (0, 4), (0, 3), (0, 2), (0, 1), (-1, 0))   # se cade di lunedi', di martedi'…: da quando a quando
_I_MESI = {m: n for nomi in ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "january february march april may june july august september october november december") for n, m in enumerate(nomi.split(), 1)}
_SOLO_MESE = re.compile(rf"\b(?:(?:a|ad|in|per|verso|durante|entro)\s+(?:(?:il\s+)?mese\s+di\s+|(?:meta['’]?|metà|inizio|fine)\s+)?|(?:nel\s+|il\s+)mese\s+di\s+)(?P<m>{'|'.join(_I_MESI)})\b(?:\s+(?P<a>20\d\d)\b)?", _I)


_MESE_DOPO = re.compile(r"\b(?:(?:per|nel|entro|durante)\s{1,3})?(?:il\s{1,3})?(?:mese\s{1,3}(?:prossimo|dopo|che\s{1,3}viene)|prossimo\s{1,3}mese)\b|\bnext\s{1,3}month\b", _I)


def _un_mese(t: str, oggi: datetime.date) -> tuple[datetime.date | None, str]:
    """«Un volo per Parigi a febbraio», «il mese prossimo»: il mese e basta, e la frase senza."""
    if not (m := _SOLO_MESE.search(t)):
        if not (m := _MESE_DOPO.search(t)):
            return None, t
        return (oggi.replace(day=1) + datetime.timedelta(32)).replace(day=1), t[:m.start()] + " " + t[m.end():]
    n, anno = _I_MESI[m["m"].lower()], int(m["a"] or 0) or oggi.year + (_I_MESI[m["m"].lower()] < oggi.month)
    return datetime.date(anno, n, 1), t[:m.start()] + " " + t[m.end():]


# «Quanto ho speso a novembre?», chiesto il 31 dicembre, e' quello appena passato: qui un mese era sempre il prossimo, e all'AI si diceva «Novembre, nella richiesta, e' novembre 2027» (31/12/2026, con un'AI vera).
_FATTO_ALLORA = (r"(?!(?:prenot|fiss|programm|organizz|pianific|annunci|conferm|rimand|spost|invit)at|(?:previst|decis|iscritt|promess)[oaie])(?:\w{1,14}(?:at|ut|it)|\w{0,6}(?:spes|pres|fatt|dett|scritt|lett|vist|mess|pers|vint|chius|apert|cors|scels|success|mort|rott|rimast|acces|moss))[oaie]\b")
_SUCCESSO_ALLORA = r"(?:(?:stat|success|andat|uscit|venut|arrivat|partit|mort|nat|cambiat|costat|nevicat|piovut|salit|sces|cresciut|calat|aumentat|finit)[oaie])\b"
_CHIEDE_DI_PRIMA = re.compile(rf"\b(?:quant[oaei]?|che|cosa|cos|quali?|dove|chi|come?|com|quando)\b(?:\W{{1,3}}\w{{1,20}}){{0,5}}?\W{{1,3}}(?:(?:ho|hai|ha|abbiamo|avete|hanno)\W{{1,3}}(?:(?:gia|mai|poi)\W{{1,3}})?{_FATTO_ALLORA}|(?:e|sono|siamo|siete)\W{{1,3}}(?:(?:gia|mai|poi)\W{{1,3}})?{_SUCCESSO_ALLORA})|"
                              r"\b(?:how|what|which|where|who|when)\b(?:\W{1,3}\w{1,20}){0,4}?\W{1,3}(?:did|was|were)\b", _I)
_QUEL_MESE = (rf"(?:\b(?:a|ad|in|nel|durante|il|l|del|dal|al|lo|on)\W{{1,3}}){{1,3}}(?:(?:scorso|mese|di|of)\W{{1,3}}){{0,3}}(?:\d{{1,2}}\W{{1,3}}(?:(?:e|al|a|to)\W{{1,3}}(?:il\W{{1,3}})?\d{{1,2}}\W{{1,3}})?)?(?:{'|'.join(_I_MESI)})\b")
_POCO_DOPO = re.compile(rf"(?:\W{{1,3}}(?!(?:che|per|e|ed|ma|se|quando|mentre|poi|entro|and|but|for|that|if)\b)\w{{1,20}}){{0,5}}?\W{{1,3}}{_QUEL_MESE}", _I)
_POCO_PRIMA = re.compile(rf"{_QUEL_MESE}(?:\W{{1,3}}(?!(?:e|ed|ma|se|poi|and|but)\b)\w{{1,20}}){{0,3}}\W{{1,3}}\Z", _I)


def _gia_passato(testo: str) -> bool:
    """Chiede di una cosa gia' successa in quel mese. «Dove ho messo il file? Mi serve a giugno» no: quello deve venire."""
    f = pc_pagina.senza_accenti(testo[:600])
    return any(_POCO_DOPO.match(f, m.end()) or _POCO_PRIMA.search(f[max(0, m.start() - 60):m.start()]) for m in _CHIEDE_DI_PRIMA.finditer(f))


def _un_anno_prima(g: datetime.date) -> datetime.date:
    try:
        return g.replace(year=g.year - 1)
    except ValueError:   # il 29 febbraio
        return g


_DI_MESE = re.compile(rf"\b(?:di|d')\s{{0,3}}(?P<m>{'|'.join(_I_MESI)})\b", _I)
_QUALE_WEEKEND = re.compile(r"(?:\b(?:per\s{1,3}|nel\s{0,3})?(?:il\s{1,3}|l['’]\s{0,3}))?\b(?P<q>primo|secondo|terzo|quarto|ultimo)\s{1,3}(?=(?:week\s?-?end|fine\s+settimana)\b)", _I)


def _weekend(t: str, oggi: datetime.date) -> tuple[tuple[datetime.date, ...], str, bool]:
    """(sabato e domenica, la frase senza, se il giorno l'ha messo l'app). «Un weekend al mare a giugno» e' di giugno: con un'AI vera erano usciti gli alberghi del 2 gennaio (28/12/2026)."""
    quale = _QUALE_WEEKEND.search(t)
    t = _QUALE_WEEKEND.sub("", t)
    if not (m := _WEEKEND.search(t)):
        return (), t, False
    senza = t[:m.start()] + " " + t[m.end():]
    mese, resto = _un_mese(_DI_MESE.sub(r"a \g<m>", senza), oggi)
    if not mese:
        sabato = oggi + datetime.timedelta((5 - oggi.weekday()) % 7 + (7 if oggi.weekday() == 5 and re.search(r"(?i)prossimo|next", m[0]) else 0))   # «il prossimo weekend», detto di sabato
        return (sabato, sabato + datetime.timedelta(1)), senza, False
    q = quale["q"].lower() if quale else ""

    def scelto(mese: datetime.date) -> datetime.date | None:
        primo = mese + datetime.timedelta((5 - mese.weekday()) % 7)
        tutti = [g for n in range(5) if (g := primo + datetime.timedelta(7 * n)).month == mese.month]
        sabato = tutti[-1] if q == "ultimo" else tutti[("primo", "secondo", "terzo", "quarto").index(q)] if q else tutti[1]
        return sabato if sabato >= oggi else next((g for g in tutti if g >= oggi), None)
    sabato = scelto(mese) or scelto(mese.replace(year=mese.year + 1))   # «un weekend di dicembre», detto il 31: quello dell'anno dopo, non il 2 gennaio (31/12/2026)
    return (sabato, sabato + datetime.timedelta(1)), resto, not q


_QUALE_DEL_MESE = re.compile(r"\b(?P<q>prim|second|terz|quart|ultim|first|third|fourth|last)[oa]?\s$")
_DAVANTI_AL_GIORNO = re.compile(r"(?:\b(?:per|di|in|al|on|for)\s)?(?:(?:\b(?:un[ao]?|il|la|i|le|ogni|qualche|the|an?)\s|\bl')(?:(?:prim|second|terz|quart|ultim)[oa]\s|(?:first|second|third|fourth|last)\s)?)?$")


def _un_sabato_di(t: str, oggi: datetime.date) -> tuple[tuple[datetime.date, ...], str, bool]:
    """(il giorno, la frase senza, se l'ha messo l'app). «Un treno per un sabato di febbraio», «il primo venerdì di marzo», «a febbraio, di sabato»: fino al 30/12/2026 era sabato prossimo, e si apriva il 2 gennaio."""
    from . import giorno_giusto   # qui: si appoggia a questo modulo
    t = " ".join(t.split())
    piatto = giorno_giusto._piano(t)
    m = next((m for r in giorno_giusto._UN_SABATO_DI if (m := r.search(piatto))), None)
    if not m or len(piatto) != len(t) or re.match(r"\s\d{1,2}\b", piatto[m.end():]):   # «a febbraio, sabato 13»: il giorno l'ha detto
        return (), t, False
    mese = _un_mese(f"a {m['m']} {m['a'] or ''}" if m["m"] else "il mese prossimo", oggi)[0]
    q = x["q"] if (x := _QUALE_DEL_MESE.search(piatto[:m.start("g")])) else ""

    def scelto(mese: datetime.date) -> datetime.date | None:
        primo = mese + datetime.timedelta((next(i for i, x in enumerate(giorno_giusto._SUOI_GIORNI) if re.fullmatch(x, m["g"])) - mese.weekday()) % 7)
        tutti = [g for n in range(5) if (g := primo + datetime.timedelta(7 * n)).month == mese.month]
        giorno = tutti[-1] if q in ("ultim", "last") else tutti[{"prim": 0, "first": 0, "second": 1, "terz": 2, "third": 2, "quart": 3, "fourth": 3}[q]] if q else tutti[1]
        return giorno if giorno >= oggi else next((g for g in tutti if g >= oggi), None)
    giorno = scelto(mese) or (scelto(mese.replace(year=mese.year + 1)) if m["m"] and not m["a"] else None)   # «un sabato di dicembre», detto il 31: quello dell'anno dopo, non il 2 gennaio (31/12/2026)
    senza = t[:_DAVANTI_AL_GIORNO.search(piatto[:m.start()]).start()] + " " + t[m.end():]
    return ((giorno,), senza, not q) if giorno else ((), senza, False)   # «un sabato di dicembre 2026», detto il 31: non ce n'e' piu', e «sabato» non e' il 2 gennaio


def _il_ponte(t: str, oggi: datetime.date) -> tuple[tuple[datetime.date, ...], str]:
    """(dal primo all'ultimo giorno, la frase senza) di «il weekend di Pasqua». () = non lo dice."""
    if not (m := _DI_PONTE.search(t)) or not (festa := next(((f, quando) for regola, quando in _FESTE if (f := regola.match(t, m.end()))), None)):
        return (), t
    f, quando = festa
    giorni = lambda g: (g - datetime.timedelta(1), g + datetime.timedelta(1)) if quando is _pasqua else tuple(g + datetime.timedelta(n) for n in _ATTACCATI[g.weekday()])  # noqa: E731
    due = giorni(quando(oggi.year))
    return due if due[0] >= oggi else giorni(quando(oggi.year + 1)), t[:m.start()] + " " + t[f.end():]


def _un_giorno_del_mese(mese: datetime.date, oggi: datetime.date) -> datetime.date:
    """Un giorno qualunque di quel mese, per far vedere dei prezzi: il secondo martedi', quando costa meno. In questo mese, uno che deve ancora venire."""
    giorno = mese + datetime.timedelta((1 - mese.weekday()) % 7 + 7)
    return giorno if giorno > oggi else min(oggi + datetime.timedelta(3), (mese + datetime.timedelta(32)).replace(day=1) - datetime.timedelta(1))


def _numero(x) -> int:
    return int(re.sub(r"\D", "", x)) if x else 0


_A_PAROLE = {**{p: n * 10 for n, p in enumerate("venti trenta quaranta cinquanta sessanta settanta ottanta novanta cento".split(), 2)}, "centocinquanta": 150, "duecentocinquanta": 250,
             **{f"{p}cento": n * 100 for n, p in enumerate("due tre quattro cinque sei sette otto nove".split(), 2)}, "mille": 1000, "millecinquecento": 1500, **{f"{p}mila": n * 1000 for n, p in enumerate("due tre quattro cinque sei sette otto nove dieci".split(), 2)},
             "quindicimila": 15_000, "ventimila": 20_000, "centomila": 100_000, "duecentomila": 200_000}
_MILA = re.compile(r"\b(\d{1,3})(?:[.,](\d))?\s?(?:mila|k)\b", _I)
_IN_PAROLE = re.compile(rf"\b({'|'.join(sorted(_A_PAROLE, key=len, reverse=True))})(?=\s*(?:€|euro\b))", _I)


def _prezzi(t: str) -> tuple[int, int, str]:
    """(minimo, massimo, la frase senza il prezzo)."""
    minimo = massimo = 0
    t = _MILA.sub(lambda m: str(int(m[1]) * 1000 + int(m[2] or 0) * 100), t)   # «200mila euro»; chi parla dice «cinquanta euro»
    t = _IN_PAROLE.sub(lambda m: str(_A_PAROLE[m[1].lower()]), t)
    if m := _FRA_DUE.search(t):
        return _numero(m["min"]), _numero(m["max"]), t[:m.start()] + " " + t[m.end():]
    for regola in (_AL_MASSIMO, _FINO_A):
        if (m := regola.search(t)) and ((quanto := _numero(m["max"] or (m.groupdict().get("budget") or ""))) >= 10 or re.search(r"(?i)€|eur", m[0])):   # «massimo 3» senza euro non e' un prezzo
            massimo, t = quanto, t[:m.start()] + " " + t[m.end():]
            break
    if not massimo and not (m := _ALMENO.search(t)) and (m := _CIRCA.search(t)):   # «un portatile da 500 euro» costa sui 500; «da 500 euro in su» no
        quanto = _numero(m["n"] or m["poi"])
        return quanto * 4 // 5, quanto * 6 // 5, t[:m.start()] + " " + t[m.end():]
    if m := _ALMENO.search(t):
        minimo, t = _numero(m["min"] or m["poi"]), t[:m.start()] + " " + t[m.end():]
    return minimo, massimo, t


# «Tra due settimane», «fra 3 giorni»: un giorno preciso, detto contando da oggi. «La settimana prossima»: un giorno di quella.
_FRA_QUANTO = re.compile(r"\b(?:tra|fra)\s+(?P<n>\d{1,2}|un[ao]?|due|tre|quattro|cinque|sei|sette|otto)\s+(?P<che>giorn[oi]|settiman[ae]|mes[ei])\b", _I)
_SETTIMANA_DOPO = re.compile(r"\b(?:per\s+|nel)?la\s+(?:prossima\s+settimana|settimana\s+(?:prossima|dopo|che\s+viene))\b|\bnext\s+week\b", _I)


# «Parto domani e torno tra una settimana», «…e torno dopo tre giorni»: si conta da quando parte.
_TORNO_DOPO = re.compile(r"[,;]?\s*\b(?:e\s+)?(?:torn|ritorn|rientr)(?:o|iamo|are|ando)\s+(?:(?:tra|fra|dopo)\s+)?(?P<n>\d{1,2}|un[ao]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)\s+(?P<che>giorn[oi]|settiman[ae])(?:\s+dopo)?\b", _I)


def _quanti_giorni(m) -> int:
    return (int(m["n"]) if m["n"].isdigit() else _QUANTI.get(m["n"].lower(), 1)) * (7 if m["che"].lower().startswith("settiman") else 1)


def _contando(t: str, oggi: datetime.date) -> tuple[tuple[datetime.date, ...], str, bool]:
    """(il giorno detto contando da oggi, la frase senza, se ha detto solo la settimana)."""
    if m := _FRA_QUANTO.search(t):
        n, che = int(m["n"]) if m["n"].isdigit() else _QUANTI.get(m["n"].lower(), 1), m["che"].lower()
        g = oggi + datetime.timedelta(n * (7 if che.startswith("settiman") else 30 if che.startswith("mes") else 1))
        return (oggi, g) if re.search(r"(?i)\b(?:torn|ritorn|rientr)\w*\s*$", t[:m.start()]) else (g,), t[:m.start()] + " " + t[m.end():], False
    if m := _SETTIMANA_DOPO.search(t):
        return (oggi + datetime.timedelta(8 - oggi.weekday()),), t[:m.start()] + " " + t[m.end():], True   # il martedi'
    return (), t, False


_NON_E_UN_GIORNO = (r"(?!\s{0,3}(?:[:.,/%]\s?\d|[%°€]|euro\b|or[ae]\b|nott|giorn|person|adult|ospit|bambin|ann[oi]\b|mes[ei]\b|min\b|minut|stell|post[oi]\b|pian[oi]\b|local[ei]\b|mila\b|per\s?cento|cm\b|kg\b|km\b|gb\b|pollici|" + "|".join(_I_MESI) + r"))")
_DAL_AL = re.compile(rf"\b(?:dal(?:l')?|from|tra\s{{1,3}}il|fra\s{{1,3}}il)\s{{0,3}}(?P<da>\d{{1,2}})\s{{1,3}}(?:al(?:l')?|to|e\s{{1,3}}il)\s{{0,3}}(?P<a>\d{{1,2}})\b(?:\s{{1,3}}(?:di\s{{1,3}})?(?P<mese>{'|'.join(_I_MESI)})\b|{_NON_E_UN_GIORNO})", _I)   # «dal 10 al 12 gennaio»: anche il 10 e' di gennaio
_COL_NUMERO = re.compile(r"(?P<prima>\b(?:il|dal|al|del|giorno|per|entro|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\s{1,3}|\b(?:l|dall|all|dell)'\s?)(?P<g>\d{1,2})\s?/\s?(?P<m>\d{1,2})(?!\s?[/\d]|[.,]\d)", _I)   # «il 16/1»
_IL_GIORNO = re.compile(rf"(?P<prima>\b(?:il(?:\s{{1,3}}giorno)?|giorno|dal)\s{{1,3}}|\b(?:l|dall)'\s?)(?P<g>\d{{1,2}})\b{_NON_E_UN_GIORNO}", _I)   # «per il 16»


def _il_prossimo(n: int, da: datetime.date, mese: datetime.date | None = None) -> datetime.date | None:
    """Il primo «16» da quel giorno in poi, o da quel mese."""
    primo = max(da.replace(day=1), mese or da.replace(day=1))
    for i in range(primo.month - 1, primo.month + 12):
        try:
            if (g := datetime.date(primo.year + i // 12, i % 12 + 1, n)) >= da:
                return g
        except ValueError:
            continue
    return None


_IL_PRIMO = re.compile(rf"\b(?:primo|1[°º]|1st|first)(?=\s{{1,3}}(?:di\s{{1,3}}|of\s{{1,3}})?(?:{'|'.join(_I_MESI)})\b)", _I)   # «il primo gennaio»
_MESE_E_GIORNO = re.compile(r"\b(january|february|march|april|may|june|july|august|september|october|november|december)\s(\d{1,2})(?:st|nd|rd|th)?\b(?!\s?(?:€|:|[.,]\d|\d))", _I)


def _coi_mesi(t: str, oggi: datetime.date) -> str:
    """«Il 16», «il 16/1», «dal 30 al 3 gennaio»: gli stessi giorni, col mese scritto. Un giorno senza il mese vale solo per chi viaggia o dorme fuori: «il 2 per mille» no."""
    t = _MESE_E_GIORNO.sub(r"\2 \1", _IL_PRIMO.sub("1", re.sub(r"(?i)\bnew\s{1,3}year['’]?s\s{1,3}day\b", "1 january", t)))   # «on January 10»
    t = _COL_NUMERO.sub(lambda m: f"{m['prima']}{int(m['g'])} {_MESI[int(m['m']) - 1]}" if 0 < int(m["g"]) < 32 and 0 < int(m["m"]) < 13 else m[0], t)
    fuori_casa = bool(_DORMIRE.search(t) or _IN_VACANZA.search(t) or _UN_SOGGIORNO.search(t) or _UNA_CASA.search(t) or guida_strade._UN_MEZZO.search(t))
    col_mese = lambda g: f"il {g.day} {_MESI[g.month - 1]}"  # noqa: E731
    if m := _DAL_AL.search(t):
        da, a = int(m["da"]), int(m["a"])
        if m["mese"]:
            n = _I_MESI[m["mese"].lower()]
            return f"{t[:m.start()]} il {a} {_MESI[n - 1]}, il {da} {_MESI[n - 1 if da < a else n - 2]} {t[m.end():]}" if da != a else t   # «dal 30 al 3 gennaio»: il 30 e' di dicembre
        primo = fuori_casa and _il_prossimo(da, oggi, _un_mese(t, oggi)[0])
        return f"{t[:m.start()]} {col_mese(_il_prossimo(a, primo))}, {col_mese(primo)} {_un_mese(t[m.end():], oggi)[1]}" if primo and da != a and _il_prossimo(a, primo) else t
    mese, senza = _un_mese(t, oggi)   # «a luglio, il 16»
    if not fuori_casa or not (m := _IL_GIORNO.search(senza)) or ora_giusta.giorni_detti(t, oggi) or not (g := _il_prossimo(int(m["g"]), oggi, mese)):   # «il 10 febbraio, e torno il 14»: il 14 e' di febbraio
        return t
    return f"{senza[:m.end()]} {_MESI[g.month - 1]}{senza[m.end():]}"


_DA_A = re.compile(r"\b(?:dal(?:l')?|from|tra\s{1,3}il|fra\s{1,3}il)\s{0,3}\d{1,2}\b[^,;.!?\n]{0,20}?\s(?:al(?:l')?|to|e\s{1,3}il)\s{0,3}\d{1,2}\b", _I)


def _giorni(t: str, oggi: datetime.date) -> tuple[tuple[datetime.date, ...], str]:
    """I giorni detti, in ordine, e la frase senza."""
    t = _SUL_PRESTO.sub(r"\1", _FRA_DUE_GIORNI.sub("dopodomani", t))
    ponte, senza = _il_ponte(t, oggi)
    if ponte:
        return ponte, senza
    uno, t, _app = _un_sabato_di(t, oggi)
    if uno:
        return uno, t
    a_meta = _DAL_AL.search(t)   # «dal 28 al 3 gennaio»: il mese del primo l'abbiamo messo noi
    t = _coi_mesi(t, oggi)
    detti, com_era = ora_giusta.giorni_detti(t, oggi), t.lower()
    fuori = []
    for (mese, giorno), com_e in detti.items():
        try:
            g = datetime.date(oggi.year, mese, giorno)
            fuori.append(g if g >= oggi else datetime.date(oggi.year + 1, mese, giorno))
        except ValueError:
            continue
        t = re.sub(rf"(?i)(?:\b(?:per|dal|al|il|del|da|a|entro|nel|fino\s+al|tra|fra|on|from|to)\s+)*(?:\b(?:il|the|l')\s*)?{re.escape(com_e)}", " ", t, count=1)
    if len(fuori) == 2 == len(detti) and _DA_A.search(com_era) and fuori[sorted((0, 1), key=lambda i: com_era.find(list(detti.values())[i].lower()))[0]] == max(fuori) != min(fuori):
        fuori = []
    if len(fuori) == 2 and a_meta and (max(fuori) - min(fuori)).days > 31:   # «dal 5 al 3 gennaio», detto il 30 dicembre: erano undici mesi d'albergo (30/12/2026)
        fuori = []
    if len(fuori) == 1 and fuori[0] > oggi and _OGGI.search(com_era) and re.search(rf"\b(?:ritorno|torn\w{{1,4}}|rientr\w{{1,4}})\s{{1,3}}(?:(?:il|per\s{{1,3}}il|poi)\s{{1,3}}|l'\s{{0,3}})?{re.escape(next(iter(detti.values())).lower())}", com_era):
        fuori.insert(0, oggi)   # «andata stasera e ritorno il 7 gennaio»: si cercava l'andata il 7 (30/12/2026)
    if len(fuori) == 1 and (m := _TORNO.search(t)) and 0 < (n := int(m["n"])) < 32:
        parte = fuori[0]
        try:
            fuori.append(parte.replace(day=n) if n >= parte.day else (parte.replace(day=1) + datetime.timedelta(32)).replace(day=n))
            t = t[:m.start()] + " " + t[m.end():]
        except ValueError:
            pass
    if not fuori and _WEEKEND.search(t):
        due, t, _app = _weekend(t, oggi)
        fuori = list(due)
    if not fuori and (m := _DOMANI.search(t)):
        fuori = [oggi + datetime.timedelta(2 if m[0].lower() == "dopodomani" else 1)]
    if not fuori and _OGGI.search(t):
        fuori = [oggi]
    if not fuori and (_DORMIRE.search(t) or _IN_VACANZA.search(t) or guida_strade._UN_MEZZO.search(t)) and (trovata := next(((r, quando) for r, quando in _FESTE if r.search(t)), None)):   # «un hotel a Roma per capodanno»; un albero di Natale no
        g = trovata[1](oggi.year)
        fuori, t = [g if g >= oggi else trovata[1](oggi.year + 1)], trovata[0].sub(" ", t, count=1)
    return tuple(sorted(set(fuori))), _OGGI.sub(" ", _DOMANI.sub(" ", t))


_SU_UN_SITO = re.compile(r"\b(?:(?:sul|nel|dal|del)\s+sito\s+(?:di\s+|del(?:la)?\s+)?|su(?:l|lla)?\s+|dal?\s+|alla\s+|on\s+|en\s+|sur\s+|auf\s+)?(?:www\.)?(?:" + "|".join(
    ("giallo ?zafferano", "3 ?b ?meteo", "il ?meteo(?=\\.it)", "trova ?prezzi", "idealo", "subito(?=\\.it)", "mymovies", "coming ?soon", "wikipedia", "treccani", "trenitalia", "italo(?: ?treno)?", "google\\s+play(?:\\s+store)?", "play\\s+store", "(?<=su )google", "internet",
     "uni ?euro", "media ?world", "(?<=su )steam", "(?<=su )(?:la ?)?feltrinelli", "(?<=lla )feltrinelli", "libraccio", "just ?watch")) + r")\b", _I)


def _senza_il_nome(testo: str, url: str) -> str:
    """«Cerca il nome della rosa su libraccio», sul sito del Libraccio: «su libraccio» non si cerca (28/12/2026: la Feltrinelli non trovava niente)."""
    pezzi = casa(url).split(".")
    nome = max(pezzi[:-1], key=len) if len(pezzi) > 1 else ""
    nome = nome[2:] if nome.startswith("la") and len(nome) > 7 else nome
    if len(nome) < 4:
        return testo
    return re.sub(r"(?i)[\s,]{0,3}\b(?:su(?:l|lla|llo)?|nel|dal|da|alla|on|en|sur|auf|at)\s{1,3}(?:(?:sito|pagina|negozio|store)\s{1,3}(?:di\s{1,3}|del(?:la)?\s{1,3})?)?(?:la\s?)?" + r"\s?".join(map(re.escape, nome)) + r"\b(?:\.\w{2,3}\b)?", " ", testo, count=1)


def _senza_sito(t: str) -> str:
    t = lavoro_pc._INDIRIZZO.sub(" ", t)
    if trovato := guida_strade.sito(t):
        a, b = trovato[2]
        t = t[:a] + " " + t[b:]
    return _SU_UN_SITO.sub(" ", t)


def _posto(t: str) -> tuple[str, str]:
    """(il posto detto, la frase senza)."""
    dove = cielo.dove(t)
    if not dove:
        return "", t
    dove = dove.split(" per ")[0].split(" sotto ")[0].strip(" ,.;:!?")
    i = t.lower().find(dove.lower())
    if i < 0:
        return dove, t
    prima = _DAVANTI_AL_POSTO.sub("", t[:i])
    if lago := re.search(r"(?i)(?:\b(?:sul|al|del|vicino\s+al|intorno\s+al)\s+)?\b(?P<che>lago|isola|costiera|riviera|golfo)\s+(?P<di>di\s+|d['’]\s?|del\s+|della\s+)?$", t[:i]):   # «sul lago di Garda»: Garda e' un paese
        return f"{lago['che'].capitalize()} {lago['di'] or ''}{t[i:i + len(dove)]}", t[:lago.start()] + " " + t[i + len(dove):]
    return dove if dove[:1].isupper() else dove.title(), prima + " " + t[i + len(dove):]


def _due_posti(t: str) -> tuple[str, str] | None:
    """«Un volo Roma New York», «treno da bologna a rimini»: due posti conosciuti uno dopo l'altro, anche in minuscolo o senza «da» e «a»."""
    if not (m := guida_strade._UN_MEZZO.search(t)):
        return None
    noto = lambda x: _aeroporti(x) or _zona(x)  # noqa: E731
    dopo = [x for p in re.split(r"\s+|(?<=\w)[-–—/](?=\w)", t[m.end():])[:12] if (x := p.strip(" ,.;:!?-–—"))]
    dopo = dopo[1:] if dopo and dopo[0].lower() in ("da", "from", "di") else dopo
    for i in range(min(4, len(dopo)), 0, -1):
        if not noto(da := " ".join(dopo[:i])):
            continue
        poi = dopo[i + 1:] if len(dopo) > i and dopo[i].lower() in ("a", "ad", "per", "verso", "to") else dopo[i:]
        for j in range(min(4, len(poi)), 0, -1):
            if noto(a := " ".join(poi[:j])):
                return tuple(x if x[:1].isupper() else x.title() for x in (da, a))
    return None


# «Che arrivi entro le 10», «devo essere a Roma alle 9», «ho un colloquio a Roma alle 9»: quell'ora e' l'arrivo, e chi arriva in tempo parte prima.
_ALLE = r"(?:entro|prima\s{1,3}del(?:le\b|l')|per\b|al(?:le\b|l')|by|before|at)\s{0,3}(?:le\s{1,3}|l'\s{0,3})?\d"
_ARRIVARE = re.compile(rf"\b(?:arriv\w{{1,5}}|essere|esserci|trovar(?:mi|ci))\b(?:(?!\bpart)[^;.!?]){{0,40}}?\b{_ALLE}", _I)
_ASPETTATO = re.compile(rf"{solo_la_cosa._UN_IMPEGNO.pattern}(?:(?!\b(?:part|dopo\b|treno|volo|aereo))[^;.!?]){{0,60}}?\b(?:{_ALLE}|dell(?:e\b|')\s{{0,3}}\d)", _I)
_PRIMA_DELLE = re.compile(r"\b(?:prima\s{1,3}del(?:le\b|l')|entro\s{1,3}(?:le\b|l')|before|by)\s{0,3}\d", _I)


# «Domani sera devo essere a Napoli per cena alle 8»: sono le 20, e il treno si cercava alle 5 di mattina (30/12/2026). «Parto stasera e devo essere a Roma alle 8» no.
_DI_SERA = re.compile(r"\b(?:stasera|sera(?:ta)?|pomeriggio|tonight|evening|afternoon|a\s{1,3}cena|per\s{1,3}(?:la\s{1,3})?cena)\b", _I)
_CHE_GIORNO = r"stasera|tonight|oggi|domani|dopodomani|tomorrow|(?:luned|marted|mercoled|gioved|venerd)[iì]|sabato|domenica"
_UN_GIORNO, _UNA_SERA = re.compile(rf"\b(?:{_CHE_GIORNO})\b", _I), re.compile(rf"\b(?:stasera|tonight|(?:{_CHE_GIORNO})\s{{1,3}}sera)\b", _I)
_DOMANI_QUANDO = re.compile(r"\b(domani|dopodomani|tomorrow)\s{1,3}(?:mattina|pomeriggio|sera|notte|morning|afternoon|evening|night)\b", _I)
_SUBITO_DOPO = re.compile(r"(?:\s{1,3}(?!(?:e|ed|poi|ma|la|torn\w*|part\w*|rientr\w*)\b)[\w'’]{1,12}){0,3}?\s{0,3}\b(?:mattin(?:a|ata|o)|pomeriggio|sera(?:ta)?|stasera|notte|morning|afternoon|evening|tonight)\b", _I)   # «alle 9 di sera»; «alle 9 e la sera torno» no
_PARTO_QUANDO = re.compile(rf"\b(?:{_CHE_GIORNO}|stanotte)(?:\s{{1,3}}(?:mattina|pomeriggio|sera|notte))?\s{{1,3}}part(?:o|iamo|e|ono)\b|\bpart(?:o|iamo|e|ono)\s{{1,3}}[^,;.!?\n]{{0,30}}?\b(?:{_CHE_GIORNO}|stanotte|il\s{{1,3}}\d{{1,2}}(?:\s{{1,3}}[a-z]{{5,9}})?)(?:\s{{1,3}}(?:mattina|pomeriggio|sera|notte))?\b", _I)
_E_PRIMA_DICE_SERA = re.compile(rf"{_DI_SERA.pattern}(?:\s{{1,3}}(?!(?:part\w*|domani|dopodomani|e|ed|poi|ma)\b)[\w'’]{{1,14}}){{0,4}}\s{{0,3}}$", _I)


def _che_ora(t: str) -> int | None:
    """Da che ora: «di mattina» 6, «dopo le 8» 8, «alle 6 di sera» 18, «prima delle 10» 6."""
    parte = next((da for regola, da in _PARTI_DEL_GIORNO if regola.search(t)), None)

    def intera(o: int, com_e: str) -> int:
        if re.match(r"(?:1[3-9]|2[0-3])\b", com_e):
            return o + 12
        dopo = t[i + len(com_e):i + len(com_e) + 24] if (i := t.find(com_e)) >= 0 else ""
        sua = next((da for regola, da in _PARTI_DEL_GIORNO if regola.search(dopo)), parte)   # «alle 7 di sera»
        return 12 if o == 0 else o if sua == 6 or re.match(r"(?i)\s*di notte", dopo) else o + 12 if sua or o < 6 else o
    ore = sorted(intera(o, com_e) for (o, _m), com_e in ora_giusta.ore_dette(t).items())
    if not ore:
        return parte
    return max(5, ore[0] - 4) if _PRIMA_DELLE.search(t) else ore[0]


def _deve_esserci(t: str, da: str, a: str) -> tuple[tuple[int, int], str] | None:
    """(L'ora in cui deve gia' essere li', la frase senza quell'ora). None = non l'ha detta."""
    t = conti_detti.cifre(re.sub(r"(?i)\b(?:a|per|entro|prima\s{1,3}di)\s{1,3}mezzogiorno\b", "per le 12", t))   # «alle nove e mezza»: chi detta a voce le ore le dice a parole
    di_sera = bool(_UNA_SERA.search(t)) and len({g.lower() for g in _UN_GIORNO.findall(t)}) == 1   # «stasera parto da Napoli, devo arrivare a Roma entro le 9»; «parto stasera, domani devo essere a Roma alle 9» no
    for regola in (_ARRIVARE, _ASPETTATO):
        for m in regola.finditer(t):
            detto = f"{m[0]}{t[m.end():][:12]}"
            if regola is _ASPETTATO and (re.search(r"(?i)\b(?:dopo|finit\w|usc\w{1,4}\s{1,3}da)\s{1,3}(?:\w{1,6}\s{1,3}){0,2}$", t[:m.start()]) or da and da.lower() in detto.lower() and a.lower() not in detto.lower()):
                continue   # «ho una riunione a Bologna alle 9, poi vado a Firenze»: li' ci parte
            ore = ora_giusta.ore_dette(detto)
            if ore:
                (_o, minuti), com_e = list(ore.items())[-1]
                i = t.find(com_e, m.start())
                coda = c[0] if i >= 0 and (c := _SUBITO_DOPO.match(t, i + len(com_e))) else ""
                ora = _che_ora(f"alle {com_e} {coda}")
                if ora is not None and ora < 12 and (di_sera or _DI_SERA.search(m[0] + coda) or _E_PRIMA_DICE_SERA.search(t[max(0, m.start() - 60):m.start()])) and not re.search(r"(?i)\bmattin", m[0] + coda):
                    ora += 12   # «stasera alle 9»
                if ora is not None:
                    return (ora, minuti), f"{t[:m.start()]} {t[m.end():].lstrip('0123456789:.')}"
    return None


# Dove sono i capoluoghi (latitudine, longitudine): serve solo a sapere quante ore prima si parte, piu' o meno.
_DOVE_SONO = {n: (float(la), float(lo)) for n, la, lo in (x.split(",") for x in (
    "chieti,42.35,14.17 laquila,42.35,13.40 pescara,42.46,14.21 teramo,42.66,13.70 matera,40.67,16.60 potenza,40.64,15.80 catanzaro,38.91,16.59 cosenza,39.30,16.25 crotone,39.08,17.13 reggio-calabria,38.11,15.65 vibo-valentia,38.68,16.10 "
    "avellino,40.91,14.79 benevento,41.13,14.78 caserta,41.07,14.33 napoli,40.85,14.27 salerno,40.68,14.76 bologna,44.49,11.34 ferrara,44.84,11.62 forli-cesena,44.22,12.04 modena,44.65,10.93 parma,44.80,10.33 piacenza,45.05,9.70 ravenna,44.42,12.20 "
    "reggio-emilia,44.70,10.63 rimini,44.06,12.57 gorizia,45.94,13.62 pordenone,45.96,12.66 trieste,45.65,13.77 udine,46.06,13.24 frosinone,41.64,13.34 latina,41.47,12.90 rieti,42.40,12.86 roma,41.90,12.50 viterbo,42.42,12.10 genova,44.41,8.93 "
    "imperia,43.89,8.03 la-spezia,44.10,9.82 savona,44.31,8.48 bergamo,45.70,9.67 brescia,45.54,10.22 como,45.81,9.08 cremona,45.13,10.02 lecco,45.86,9.39 lodi,45.31,9.50 mantova,45.16,10.79 milano,45.46,9.19 monza,45.58,9.27 pavia,45.19,9.16 "
    "sondrio,46.17,9.87 varese,45.82,8.83 ancona,43.62,13.52 ascoli-piceno,42.85,13.58 fermo,43.16,13.72 macerata,43.30,13.45 pesaro-urbino,43.91,12.91 campobasso,41.56,14.66 isernia,41.59,14.23 alessandria,44.91,8.61 asti,44.90,8.21 biella,45.57,8.05 "
    "cuneo,44.39,7.55 novara,45.45,8.62 torino,45.07,7.69 verbania,45.92,8.55 vercelli,45.32,8.42 bari,41.12,16.87 brindisi,40.63,17.94 foggia,41.46,15.54 lecce,40.35,18.17 taranto,40.46,17.24 cagliari,39.22,9.12 nuoro,40.32,9.33 oristano,39.90,8.59 "
    "sassari,40.73,8.56 agrigento,37.31,13.58 caltanissetta,37.49,14.06 catania,37.50,15.09 enna,37.57,14.28 messina,38.19,15.55 palermo,38.12,13.36 ragusa,36.93,14.73 siracusa,37.08,15.28 trapani,38.02,12.51 arezzo,43.46,11.88 firenze,43.77,11.25 "
    "grosseto,42.76,11.11 livorno,43.55,10.31 lucca,43.84,10.50 massa-carrara,44.04,10.14 pisa,43.72,10.40 pistoia,43.93,10.92 prato,43.88,11.10 siena,43.32,11.33 bolzano,46.50,11.35 trento,46.07,11.12 perugia,43.11,12.39 terni,42.56,12.64 "
    "aosta,45.74,7.32 belluno,46.14,12.22 padova,45.41,11.88 rovigo,45.07,11.79 treviso,45.67,12.24 venezia,45.44,12.33 verona,45.44,10.99 vicenza,45.55,11.55").split())}
_VELOCI = frozenset("torino milano brescia verona padova venezia bologna firenze roma napoli salerno reggio-emilia".split())
_LENTE_REGIONI = frozenset(("sicilia", "sardegna", "calabria", "basilicata", "molise", "abruzzo", "valle-daosta"))


def _quante_ore_prima(da: str, a: str) -> int:
    """Quante ore prima si parte, per arrivare in treno: la distanza, e un'ora di margine. Dove non si sa, quattro."""
    (reg_a, _, x), (reg_b, _, y) = _zona(da).partition("/"), _zona(a).partition("/")
    if x not in _DOVE_SONO or y not in _DOVE_SONO:
        return 4
    (la, lo), (lb, lp) = _DOVE_SONO[x], _DOVE_SONO[y]
    km = (((la - lb) * 111) ** 2 + ((lo - lp) * 81) ** 2) ** 0.5
    all_ora = 130 if x in _VELOCI and y in _VELOCI else 95 if km > 300 else 50 if {reg_a, reg_b} & _LENTE_REGIONI else 70
    return max(2, int(1 + km / all_ora + 0.99))


# «Un regalo per un bambino di 5 anni che ama i dinosauri»: si cerca «regalo … dinosauri».
_CHE_AMA = re.compile(r"(?:\s{1,3}|,\s{0,3})(?:(?:lui\s{1,3}|lei\s{1,3})?(?:ama|adora|colleziona|va\s{1,3}matt[oa]\s{1,3}per|(?:gli|le)\s{1,3}piac(?:e|ciono)|(?:[eè]|e')\s{1,3}(?:appassionat[oa]|fan)\s{1,3}d(?:i|ei|el|ella|egli))(?=\s{1,3}(?:i|il|la|le|gli|lo|di)\s|\s{1,3}l')|che\s{1,3}(?:ama|adora|va\s{1,3}matt[oa]\s{1,3}per|colleziona|gioca\s{1,3}a|suona|pratica|[eè]'?\s{1,3}(?:un[ao]?'?\s{0,3})?(?:appassionat[oa]|fan|tifos[oa])\s{1,3}d(?:i|ei|el|ella|egli|elle))|(?:a\s{1,3}cui|che\s{1,3}gli)\s{1,3}(?:piac(?:e|ciono)))\s{1,3}(?:(?:i|il|la|le|gli|lo)\s{1,3}|l')?(?=\w)", _I)
_FAI_TU_IN_FONDO = re.compile(r"[\s,.;:!–—-]{1,4}(?:(?:e|poi|quindi|dai)\s{1,3}){0,2}(?:fai|fallo|falle|falla|scegli|cerca|cercal[oaie]|decidi|vedi|pensaci|guarda)\s{1,3}(?:un\s{1,3}po['’]\s{1,3})?tu\b(?:\s{1,3}(?:per\s{1,3}(?:me|favore)|grazie|jack|che\s{1,3}sai))*[\s.!]*$", _I)   # «da 8 kg, fai tu»: cercava «lavatrice da 8 kg fai tu» (30/12/2026)
_FAI_TU = re.compile(r"^\W{0,4}(?:(?:ok(?:ay)?|s[iì]|va bene|fai tu|fallo tu|fai pure|falle tu|cercal[oaie] tu|scegli tu|procedi|perfetto)\b[\s,.!;:]{1,4}){1,4}(?=\w)", _I)   # «sì, fai tu»: e' il via, non quello che cerca


def capisci(testo, oggi: datetime.date | None = None) -> Voluto:
    """«Una bici usata a Milano sotto i 200 euro» -> bici, Milano, 200, usata. Di «ho il diabete, trovami delle scarpe comode» conta quello che chiede (solo_la_cosa.py): il resto e' suo, e in un sito non si scrive."""
    testo = tempo.giorni_in_chiaro(str(testo or "")[:20_000])
    f, tutta = solo_la_cosa.leggi(testo), solo_la_cosa.senza_nomi(" ".join(testo.split())[:600])
    if not f.chiede:
        return capisci_tutto(tutta, oggi)
    tutto, da_li = f.tutto, solo_la_cosa._parte_da_li(tutta)
    if (m := _DOMANI_QUANDO.search(tutta)) and m[0].lower() not in tutto.lower():   # «domani pomeriggio» qui arrivava come «domani»
        tutto = re.sub(rf"(?i)\b{m[1]}\b", m[0], tutto, count=1)
    v = capisci_tutto(tutto, oggi)
    if v.dove and not v.da and da_li != tutta and (via := guida_strade.viaggio(da_li)) and via[1] == v.dove:   # «sono a Bologna e venerdì mattina devo andare a Firenze, che treno prendo?»: da dove parte restava fuori (30/12/2026)
        v = capisci_tutto(f"da {via[0]}; {tutto}", oggi)
    if v.da and v.dove and not v.entro and (altro := capisci_tutto(da_li, oggi)).entro and (altro.da, altro.dove) == (v.da, v.dove):   # «ho un colloquio a Firenze domani alle 9, parto da Bologna»: dell'impegno serve anche l'ora
        v = replace(v, entro=altro.entro, ora=altro.ora)
    return v if f.tutto == f.chiede or v.da else replace(v, cosa=capisci_tutto(f.chiede, oggi).cosa)


_DA_REGALARE = re.compile(r"\b(?:regal|gioc[oh]|giocattol|modellin|libr[oi]|fumett|poster|puzzle|costum|magliett|tazz[ae]|gift|toy|book)\w*\b", _I)


def capisci_tutto(testo, oggi: datetime.date | None = None) -> Voluto:
    """Lo stesso, di tutta la frase com'e'."""
    from . import si_corregge   # «dal 4 al 10 gennaio, anzi all'11»: vale l'ultima cosa detta
    oggi, t = oggi or oggi_da_lui(), tempo.giorni_in_chiaro(" ".join(str(testo or "").replace("’", "'").split())[:600])
    t = " ".join(si_corregge.con_l_ultima(t).split()) or t
    t = re.sub(r"(?i)\b(a|da|di)ll'aquila\b", lambda m: f"{m[1]} L'Aquila", t)
    t = re.sub(r"(?<=\w )(?:en|à|em|nach) (?=[A-ZÀ-Þ][a-zß-ÿ])", "a ", t)   # «hotel en Roma», «hotel à Paris» (31/12/2026)
    t = _FAI_TU_IN_FONDO.sub("", t) or t
    t = _CHE_AMA.sub(" ", _FAI_TU.sub("", t, count=1) or t)
    viaggio = guida_strade.viaggio(t)
    if viaggio and (mezzo := guida_strade._UN_MEZZO.search(t)) and _DA_REGALARE.search(t[:mezzo.start()]) and not re.search(r"(?i)(?:\b(?:un|uno|una|il|lo|la|i|gli|le|dei|due)|[:'’])\s{0,3}$", t[:mezzo.start()]):
        viaggio = None   # «un gioco per mio figlio di 6 anni che ama i treni»: non parte per «figlio»
    if not viaggio or not viaggio[0]:
        viaggio = _due_posti(t) or viaggio
    minimo, massimo, resto = _prezzi(_QUANTI_KM.sub(" ", t))
    if (minimo or massimo) and e_un_conto(t):   # «3 magliette da 12 euro e una da 20, quanto spendo?»: 12 euro non e' il massimo che vuole spendere (30/12/2026)
        minimo = massimo = 0
    if minimo or massimo:   # «40 euro per persona»: cercava «ristorante di pesce per persona»
        resto = re.sub(r"(?i)\b(?:a|per)\s{1,3}(?:testa|persona|coperto|cranio)\b", " ", resto)
    # «meno di 90.000 chilometri» non e' un prezzo, e nella casella di ricerca non trova niente: i chilometri si leggono negli annunci
    meno_caro = bool(_MENO_CARO.search(resto))   # «che costi meno di 100 euro» non e' «il meno caro»
    un_weekend = _WEEKEND.search(resto) and _weekend(resto, oggi)
    un_sabato = _un_sabato_di(resto, oggi)
    giorni, resto = _giorni(resto, oggi)
    un_weekend = un_weekend if un_weekend and giorni == un_weekend[0] else None
    if len(giorni) == 1 and giorni[0].weekday() >= 4 and _WEEKEND_DEL.search(t):
        giorni = (giorni[0] - datetime.timedelta(1), giorni[0]) if giorni[0].weekday() == 6 else (giorni[0], giorni[0] + datetime.timedelta(6 - giorni[0].weekday()))
    persone, ora, notti, settimana, bambini, eta = 0, None, 0, bool(un_weekend and un_weekend[2] or un_sabato[2] and giorni == un_sabato[0]), 0, ()
    if len(giorni) == 1 and (m := _TORNO_DOPO.search(resto)) and 0 < (n := _quanti_giorni(m)) <= 60:
        giorni, resto = (giorni[0], giorni[0] + datetime.timedelta(n)), resto[:m.start()] + " " + resto[m.end():]
    if not giorni:
        giorni, resto, settimana = _contando(resto, oggi)
    mese, resto = _un_mese(resto, oggi) if not giorni else (None, resto)
    if (mese and mese > oggi or giorni and min(giorni) > oggi) and not re.search(r"\b20\d\d\b", t) and _gia_passato(t):
        mese, giorni = mese and _un_anno_prima(mese), tuple(_un_anno_prima(g) for g in giorni)
    fuori_casa = bool(viaggio or _DORMIRE.search(t) or _IN_VACANZA.search(t) or _UNA_CASA.search(t) or _UN_SOGGIORNO.search(t))   # un viaggio, o dove dormire: contano le notti e quanti sono
    if un_weekend and fuori_casa and (m := _NOTTI.search(resto)) and m["che"].lower().startswith("nott"):   # «un weekend, due notti»: dal venerdi'
        n, resto = int(m["n"]) if m["n"].isdigit() else _QUANTI.get(m["n"].lower(), 1), resto[:m.start()] + " " + resto[m.end():]
        parte = giorni[0] - datetime.timedelta(1 if n > 1 and giorni[0] > oggi else 0)
        giorni = (parte, parte + datetime.timedelta(max(1, min(n, 14))))
    if fuori_casa and (m := _BAMBINI.search(resto)):
        bambini, eta = int(m["n"]) if m["n"].isdigit() else _QUANTI.get(m["n"].lower().rstrip("'"), 1), tuple(min(int(x), 17) for x in re.findall(r"\d+", m["eta"] or "")) if not m["mesi"] else (1,)
        resto = resto[:m.start()] + " " + resto[m.end():]
    if fuori_casa and len(giorni) < 2 and (m := _NOTTI.search(resto)) and (n := (int(m["n"]) if m["n"].isdigit() else _QUANTI.get(m["n"].lower(), 1)) * (7 if m["che"].lower().startswith("settiman") else 1)) <= 60:
        notti, resto = n, resto[:m.start()] + " " + resto[m.end():]
        giorni = (giorni[0], giorni[0] + datetime.timedelta(n)) if giorni else ()
    if (m := _PERSONE.search(resto)) or fuori_casa and (m := _PERSONE_NUDE.search(resto)):
        detti = m["n"] or m.groupdict().get("in") or "uno"
        persone, resto = int(detti) if detti.isdigit() else _QUANTI.get(detti.lower(), 1), resto[:m.start()] + " " + resto[m.end():]
        if bambini and persone > bambini and _DI_CUI.search(t):   # «siamo in quattro, di cui due bambini»
            persone -= bambini
    for regola, da in _PARTI_DEL_GIORNO:
        if regola.search(t):   # «stasera» e' anche un giorno, e dalla frase e' gia' uscita
            ora, resto = da, regola.sub(" ", resto)
            break
    entro = _deve_esserci(t, *viaggio) if viaggio else None
    if viaggio:
        altro = re.sub(_PARTI_DEL_GIORNO[0][0], " ", entro[1]) if entro else re.split(r"(?i)\b(?:ritorno|torn(?:o|iamo)|rientr(?:o|iamo))\b", t)[0] or t if len(giorni) == 2 else t   # «domani sera vado a Roma, torno domenica mattina»
        ora = _che_ora(altro)   # «parto dopo le 7, devo essere a Roma alle 10»
        if entro and (ora is None or not ora_giusta.ore_dette(altro)):   # «domani sera devo essere a Roma alle 8, parto da Milano»: non basta partire di sera
            ora = min(24 if ora is None else ora, max(4, entro[0][0] - _quante_ore_prima(*viaggio)))
        if entro and (m := _PARTO_QUANDO.search(t)) and (parte := _giorni(m[0], oggi)[0]) and giorni and parte[0] < giorni[-1]:   # «domani devo essere a Roma alle 8, parto stasera da Napoli»: si cercava domani alle 18 (30/12/2026)
            giorni, ora, entro = parte[:1], _che_ora(m[0]), None
    resto = _senza_sito(resto)
    if viaggio:
        return Voluto(cosa=m[0].lower() if (m := guida_strade._UN_MEZZO.search(t)) else "", da=viaggio[0], dove=viaggio[1], minimo=minimo, massimo=massimo, meno_caro=meno_caro, giorni=giorni, persone=persone, ora=ora, mese=mese, notti=notti, settimana=settimana, bambini=bambini, eta=eta, entro=entro and entro[0])
    dove, resto = _posto(resto)
    cosa = _cosa(resto)
    if un_weekend and massimo and _A_NOTTE.search(t) and not _DORMIRE.search(cosa):   # «un weekend a Rimini, massimo 100 euro a notte»
        cosa = f"hotel {cosa}".strip()
    if massimo or minimo or _COSE.search(cosa) or _DORMIRE.search(cosa) or _IN_VACANZA.search(cosa) or _USATO.search(t):
        cosa = _QUANTI_NE.sub("", cosa) or cosa
        cosa = solo_la_cosa.per_cercarla(cosa) or cosa   # «bici per mio padre» -> «bici»
    return Voluto(cosa=cosa, dove=dove, minimo=minimo, massimo=massimo, usato=bool(_USATO.search(t)), meno_caro=meno_caro, giorni=giorni, persone=persone, affitto=bool(_AFFITTO.search(t)), ora=ora, mese=mese, notti=notti, settimana=settimana, bambini=bambini, eta=eta)


_QUANTI_NE = re.compile(r"^(?:(?:un\s+)?paio\s+di|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|[2-9]|10|two|three|four|five|ten)\s+(?=[^\W\d_]{3,}[ieshx]\b|hotel\b)", _I)


_LO_VUOLE_LUI = re.compile(r"^\W*(?:(?:vuole|vogliono|vorrebbe(?:ro)?|desidera(?:no)?|cercano)\b|(?:ha|hanno|avrebbe(?:ro)?)\s+bisogno\s+d(?:i\b|['’]))\s*", _I)   # «mia sorella vuole delle cuffie»


def _cosa(t: str) -> str:
    """Quello che resta tolti il modo di chiederlo, il prezzo, il posto e i giorni: la cosa."""
    t = _LO_VUOLE_LUI.sub("", _POI.sub("", t), count=1)
    t = _CHIEDE.sub("", t, count=1)
    for regola in (_CHE_ARRIVI, _USATO, _MENO_CARO, _AFFITTO, _ORPELLI):
        t = regola.sub(" ", t)
    t = re.split(r"[.;:!?\n]", t)[0]
    prima = None
    while prima != t:
        prima, t = t, _BORDI.sub("", " ".join(t.split())).strip(" ,'\"«»-")
    return " ".join(re.sub(r"(?<!\d),|,(?!\d)", " ", t).split()[:8])[:80]


def parole(testo, oggi: datetime.date | None = None) -> str:
    """Quello che si scrive in una casella di ricerca. Una cosa detta corta resta com'e'."""
    t = " ".join(str(testo or "").split())
    v = capisci(t, oggi)
    if not v.cosa or not (v.massimo or v.minimo or v.giorni or v.usato or v.meno_caro or len(t.split()) > 7 or (m := _CHIEDE.match(t)) and m[0].strip()):
        return t
    return f"{v.cosa} {v.dove}".strip() if v.dove and not v.da else v.cosa


# ------------------------------------------------------------------ i risultati, coi filtri gia' messi

_REGIONI = {r: c.split() for r, c in {
    "abruzzo": "chieti laquila pescara teramo", "basilicata": "matera potenza", "calabria": "catanzaro cosenza crotone reggio-calabria vibo-valentia", "campania": "avellino benevento caserta napoli salerno",
    "emilia-romagna": "bologna ferrara forli-cesena modena parma piacenza ravenna reggio-emilia rimini", "friuli-venezia-giulia": "gorizia pordenone trieste udine", "lazio": "frosinone latina rieti roma viterbo",
    "liguria": "genova imperia la-spezia savona", "lombardia": "bergamo brescia como cremona lecco lodi mantova milano monza pavia sondrio varese", "marche": "ancona ascoli-piceno fermo macerata pesaro-urbino", "molise": "campobasso isernia",
    "piemonte": "alessandria asti biella cuneo novara torino verbania vercelli", "puglia": "bari brindisi foggia lecce taranto", "sardegna": "cagliari nuoro oristano sassari",
    "sicilia": "agrigento caltanissetta catania enna messina palermo ragusa siracusa trapani", "toscana": "arezzo firenze grosseto livorno lucca massa-carrara pisa pistoia prato siena", "trentino-alto-adige": "bolzano trento", "umbria": "perugia terni",
    "valle-daosta": "aosta", "veneto": "belluno padova rovigo treviso venezia verona vicenza"}.items()}


def _trattini(x: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", pc_pagina.senza_accenti(x).lower()).strip("-")


def _zona(dove: str) -> str:
    """«Milano» -> «lombardia/milano», per i siti che dividono l'Italia cosi'. "" = non e' un capoluogo."""
    citta = {"milan": "milano", "rome": "roma", "naples": "napoli", "florence": "firenze", "turin": "torino", "venice": "venezia", "genoa": "genova"}.get(_trattini(dove), _trattini(dove))
    return next((f"{r}/{c}" for r, citte in _REGIONI.items() for c in citte if c == citta or c.split("-")[0] == citta and citta in ("forli", "pesaro", "massa", "ascoli", "vibo")), "")


def _con(base: str, **parti) -> str:
    detti = [f"{k.strip('_')}={v if isinstance(v, int) else quote_plus(str(v))}" for k, v in parti.items() if v not in ("", None, 0, False)]
    return base + ("&" if "?" in base else "?") + "&".join(detti) if detti else base


def _idealo(v: Voluto, casa: str) -> str:
    return _con("https://www.idealo.it/risultati.html", q=v.cosa) + (f"&p={v.minimo}.0-{v.massimo}.0" if v.massimo else "")


def _amazon(v: Voluto, casa: str) -> str:
    return _con(f"https://www.{casa}/s", k=v.cosa, s="price-asc-rank" if v.meno_caro else "") + (f"&rh=p_36%3A{v.minimo * 100 or ''}-{v.massimo * 100 or ''}" if v.massimo or v.minimo else "")


def _ebay(v: Voluto, casa: str) -> str:
    return _con(f"https://www.{casa}/sch/i.html", _nkw=v.cosa, _udlo=v.minimo, _udhi=v.massimo, _sop=15 if v.meno_caro else 0, LH_ItemCondition=3000 if v.usato else 0).replace("nkw=", "_nkw=").replace("udlo=", "_udlo=").replace("udhi=", "_udhi=").replace("sop=", "_sop=")


# In «tutte le categorie» Subito il prezzo non lo guarda (28/12/2026: «bici sotto i 200 euro» e la prima costava 3.700): si entra in quella giusta.
_CATEGORIE = tuple((re.compile(rf"\b(?:{regola})", _I), nome) for regola, nome in (
    (r"bici\w*|mtb\b|mountain\s?bike|e-?bike", "biciclette"), (r"iphone|smartphone|cellular[ei]|telefon[oi]|samsung\s+galaxy|galaxy\s+s\d+|xiaomi|smartwatch", "telefonia"),
    (r"scooter|vespa\b|moto\b|motorin[oi]|ducati|yamaha|kawasaki", "moto-e-scooter"), (r"playstation|ps[345]\b|xbox|nintendo|switch\b|videogioc\w+|joystick|game\s?boy", "videogiochi"),
    (r"(?:computer|pc\b|notebook|portatil[ei]|macbook|laptop|tablet|ipad|stampant[ei]|monitor|scheda\s+video|tastiera)", "informatica"), (r"lavatric[ei]|frigorifer[oi]|frigo\b|lavastovigli[ae]|forn[oi]\b|asciugatric[ei]|condizionator[ei]|aspirapolvere|microonde|macchin[ae]\s+(?:da\s+cucire|(?:del|da|per\s+il)\s+caff\w+|per\s+(?:la\s+)?pasta)|macchinett[ae]\b", "elettrodomestici"),
    (r"passeggin[oi]|seggiolin[oi]|culla|lettin[oi]|giocattol[oi]|trio\b", "bambini-giocattoli"), (r"divan[oi]|tavol[oi]|sedi[ae]\b|armadi\w*|lett[oi]\b|scrivani[ae]|libreri[ae]|poltron[ae]|cucin[ae]\b|lampad\w+|specchi\w*|comodin[oi]|materass[oi]|mobil[ei]\b", "arredamento-casalinghi"),
    (r"chitarr[ae]|pianofort[ei]|batteria\s+(?:acustica|elettronica)|tastiera\s+musicale|violin[oi]|amplificator[ei]", "strumenti-musicali"), (r"libr[oi]\b|fumett[oi]", "libri-riviste"), (r"fotocamer[ae]|reflex|obiettiv[oi]|macchina\s+fotografica|drone", "fotografia"),
    (r"tapis|cyclette|manubri|sci\b|scarponi|racchett[ae]|surf|tavola\s+da", "sport"), (r"tosaerba|decespugliator[ei]|trapan[oi]|motoseg[ae]|gazebo", "giardino-fai-da-te"), (r"televisor[ei]|tv\b|casse\b|soundbar|giradischi|proiettor[ei]", "audio-video"),
    (r"auto\b|macchin[ae]\b(?!\s+(?:da|del|dello|per|a|fotografic\w+|elettrostatic\w+)\b)|automobil[ei]|panda\b|punto\b|(?<!da )(?<!di )golf\b(?!\s+(?:di|in)\b)|clio\b|yaris|fiat|ford|audi|bmw|toyota|renault|peugeot|citroen|volkswagen|opel|suv\b", "auto")))


def _subito(v: Voluto, casa: str) -> str:
    regione, _, citta = _zona(v.dove).partition("/")   # fuori dai capoluoghi si cerca in tutta Italia, col nome del posto fra le parole
    regione = regione or (_trattini(v.dove) if _trattini(v.dove) in _REGIONI else "")   # «in Emilia Romagna»
    dentro = "appartamenti" if v.affitto else next((nome for regola, nome in _CATEGORIE if regola.search(v.cosa)), "usato")
    cosa = "" if v.affitto else re.sub(r"(?i)\A(?:auto(?:mobil[ei])?|macchin[ae]|vettur[ae])\b\s*", "", v.cosa) if dentro == "auto" else v.cosa
    return _con(f"https://www.subito.it/annunci-{regione or 'italia'}/{'affitto' if v.affitto else 'vendita'}/{dentro}/" + (f"{citta}/" if citta else ""), q=" ".join(x for x in (cosa, "" if regione else v.dove) if x),
                ps=v.minimo, pe=v.massimo, order="priceasc" if v.meno_caro else "")


def _vinted(v: Voluto, casa: str) -> str:
    return _con(f"https://www.{casa}/catalog", search_text=v.cosa, price_from=v.minimo, price_to=v.massimo, currency="EUR" if v.massimo or v.minimo else "", order="price_low_to_high" if v.meno_caro else "")


def _notte(v: Voluto) -> tuple[str, str]:
    if not v.giorni and v.mese:
        g = _un_giorno_del_mese(v.mese, oggi_da_lui())
        return g.isoformat(), (g + datetime.timedelta(v.notti or 1)).isoformat()
    if not v.giorni:
        return "", ""
    return v.giorni[0].isoformat(), (v.giorni[-1] if len(v.giorni) > 1 else v.giorni[0] + datetime.timedelta(1)).isoformat()


# «Un agriturismo con la piscina»: i filtri di Booking, com'e' scritto nell'indirizzo.
_DI_BOOKING = tuple((re.compile(rf"\b(?:{parole})\b", _I), filtro) for parole, filtro in (
    (r"agriturism\w+|farm\s?stays?", "ht_id=210"), (r"b\s?(?:&|e|and)\s?b|bed\s+(?:and|&)\s+breakfast", "ht_id=208"), (r"ostell[oi]|hostels?", "ht_id=203"), (r"appartament[oi]|apartments?", "ht_id=201"), (r"animali|can[ei]|gatt[oi]|pets?", "hotelfacility=4"), (r"piscin[ae]|swimming\s+pool|pool", "hotelfacility=433"),
    (r"parcheggi\w*|posto\s+auto|parking", "hotelfacility=2"), (r"colazion[ei]|breakfast\s+included", "mealplan=1"), (r"cancellazione\s+gratuita|cancellabil\w+|free\s+cancellation", "fc=2")))


_SENZA = re.compile(r"(?i)\b(?:senza|non|no|without)\s+(?:\w+\s+){0,2}$")   # «senza piscina»
_AL_PIU, _ALMENO_N = re.compile(r"(?i)\b(?:massimo|max|al\s+massimo|fino\s+a|non\s+pi[uù]\s+di|meno\s+di)\s+(?:di\s+|a\s+)?$"), re.compile(r"(?i)\b(?:almeno|minimo|da|pi[uù]\s+di|non\s+meno\s+di)\s+(?:di\s+|a\s+)?$")
_STELLE = {"una": "1", "due": "2", "tre": "3", "quattro": "4", "cinque": "5"}


ANNI = 6   # quanti ne ha un bambino di cui non l'ha detto: Booking li vuole per forza


def _in_tutto(v: Voluto) -> int:
    """Per quante notti e' quel prezzo: «un weekend, massimo 300 euro» sono 300 in tutto, «un hotel sotto i 100 euro» e' a notte."""
    notti = (v.giorni[-1] - v.giorni[0]).days if len(v.giorni) > 1 else v.notti
    return max(1, notti) if notti > 1 and v.dove and not v.da and not _DORMIRE.search(v.cosa) else 1


def _coi_bambini(v: Voluto) -> str:
    return "".join(f"&age={anni}" for anni in (v.eta + (ANNI,) * v.bambini)[:v.bambini])


def _booking(v: Voluto, casa: str) -> str:
    if not v.dove:
        return ""
    entra, esce = _notte(v)
    stelle = re.search(r"\b([1-5]|una|due|tre|quattro|cinque) stell[ea]\b", v.cosa, _I)
    n = int(_STELLE.get(stelle[1].lower(), stelle[1])) if stelle else 0
    quali = () if not n else range(1, n + 1) if _AL_PIU.search(v.cosa[:stelle.start()]) else range(n, 6) if _ALMENO_N.search(v.cosa[:stelle.start()]) else (n,)   # «almeno 4 stelle»: anche 5
    filtri = [f for r, f in _DI_BOOKING if (m := r.search(v.cosa)) and not _SENZA.search(v.cosa[:m.start()])] + [f"class={q}" for q in quali]
    if entra and (v.massimo or v.minimo):
        filtri.append(f"price=EUR-{v.minimo // _in_tutto(v) or 'min'}-{v.massimo // _in_tutto(v) or 'max'}-1")
    return _con("https://www.booking.com/searchresults.it.html", ss=v.dove, checkin=entra, checkout=esce, group_adults=v.persone or 2, group_children=v.bambini, no_rooms=1, order="price" if v.meno_caro else "", nflt=";".join(filtri), selected_currency="EUR") + _coi_bambini(v)


def _airbnb(v: Voluto, casa: str) -> str:
    entra, esce = _notte(v)
    dove = f"{v.dove}--Italia" if _zona(v.dove) else v.dove   # «Roma» da sola ha aperto Roma Norte, a Città del Messico
    return "" if not v.dove else _con(f"https://www.airbnb.it/s/{quote(dove)}/homes", checkin=entra, checkout=esce, adults=v.persone or 2, children=v.bambini, price_max=v.massimo)


def _voli(v: Voluto, casa: str) -> str:
    da, a = _aeroporti(v.da), _aeroporti(v.dove)
    giorni = v.giorni or ((g := _un_giorno_del_mese(v.mese, oggi_da_lui()), *([g + datetime.timedelta(v.notti)] if v.notti else [])) if v.mese else ())
    if not da or not a or not giorni:
        return ""

    # Lo stesso che Google mette nell'indirizzo dopo «Cerca»: una tratta per ogni viaggio (il giorno, da dove, verso dove), i passeggeri, l'economica, e se torna.
    def tratta(giorno: datetime.date, da: list[str], a: list[str]) -> bytes:
        return _campo(3, _campo(2, giorno.isoformat()) + b"".join(_campo(13, _campo(1, 1) + _campo(2, s)) for s in da) + b"".join(_campo(14, _campo(1, 1) + _campo(2, s)) for s in a))
    torna = len(giorni) > 1
    tutto = _campo(1, 28) + _campo(2, 2) + tratta(giorni[0], da, a) + (tratta(giorni[-1], a, da) if torna else b"") + _campo(8, 1) * (v.persone or 1) + _campo(8, 2) * v.bambini + _campo(9, 1) + _campo(14, 1) + _campo(19, 1 if torna else 2)
    return "https://www.google.com/travel/flights/search?tfs=" + base64.urlsafe_b64encode(tutto).decode().rstrip("=") + "&hl=it&curr=EUR"


def _campo(numero: int, valore) -> bytes:
    """Un campo com'e' scritto in quell'indirizzo (protobuf): un numero, o un pezzo con la sua lunghezza."""
    def varint(n: int) -> bytes:
        fuori = bytearray()
        while n > 127:
            fuori.append(n & 127 | 128)
            n >>= 7
        return bytes([*fuori, n])
    if isinstance(valore, int):
        return varint(numero << 3) + varint(valore)
    dentro = valore.encode() if isinstance(valore, str) else valore
    return varint(numero << 3 | 2) + varint(len(dentro)) + dentro


_AEROPORTI = {nome.replace("_", " "): sigle.split(",") for nome, _, sigle in (x.partition(":") for x in (
    "bologna:BLQ milano:MXP,LIN,BGY milan:MXP,LIN,BGY malpensa:MXP linate:LIN orio_al_serio:BGY bergamo:BGY roma:FCO,CIA rome:FCO,CIA fiumicino:FCO ciampino:CIA napoli:NAP naples:NAP venezia:VCE,TSF venice:VCE,TSF treviso:TSF torino:TRN turin:TRN pisa:PSA "
    "firenze:FLR,PSA florence:FLR,PSA genova:GOA verona:VRN bari:BRI brindisi:BDS lecce:BDS catania:CTA palermo:PMO trapani:TPS cagliari:CAG olbia:OLB alghero:AHO sassari:AHO lamezia_terme:SUF lamezia:SUF reggio_calabria:REG pescara:PSR ancona:AOI rimini:RMI "
    "perugia:PEG trieste:TRS parma:PMF cuneo:CUF comiso:CIY lampedusa:LMP "
    "parigi:CDG,ORY,BVA paris:CDG,ORY,BVA londra:LHR,LGW,STN,LTN,LCY london:LHR,LGW,STN,LTN,LCY barcellona:BCN barcelona:BCN madrid:MAD siviglia:SVQ valencia:VLC malaga:AGP bilbao:BIO ibiza:IBZ maiorca:PMI palma_di_maiorca:PMI minorca:MAH tenerife:TFS,TFN "
    "gran_canaria:LPA lanzarote:ACE fuerteventura:FUE lisbona:LIS lisbon:LIS porto:OPO faro:FAO berlino:BER berlin:BER monaco_di_baviera:MUC monaco:MUC francoforte:FRA amburgo:HAM colonia:CGN dusseldorf:DUS stoccarda:STR amsterdam:AMS eindhoven:EIN "
    "bruxelles:BRU,CRL brussels:BRU,CRL vienna:VIE zurigo:ZRH ginevra:GVA basilea:BSL praga:PRG prague:PRG budapest:BUD varsavia:WAW,WMI cracovia:KRK danzica:GDN bucarest:OTP sofia:SOF atene:ATH athens:ATH salonicco:SKG santorini:JTR mykonos:JMK creta:HER,CHQ "
    "rodi:RHO corfu:CFU zante:ZTH malta:MLA dublino:DUB dublin:DUB edimburgo:EDI manchester:MAN copenaghen:CPH stoccolma:ARN oslo:OSL helsinki:HEL reykjavik:KEF riga:RIX vilnius:VNO tallinn:TLL tirana:TIA belgrado:BEG zagabria:ZAG spalato:SPU dubrovnik:DBV "
    "istanbul:IST,SAW nizza:NCE lione:LYS marsiglia:MRS tolosa:TLS bordeaux:BOD lourdes:LDE lussemburgo:LUX new_york:JFK,EWR los_angeles:LAX miami:MIA san_francisco:SFO boston:BOS chicago:ORD las_vegas:LAS washington:IAD toronto:YYZ montreal:YUL cancun:CUN "
    "l'avana:HAV avana:HAV citta_del_messico:MEX san_paolo:GRU rio_de_janeiro:GIG buenos_aires:EZE tokyo:HND,NRT osaka:KIX seul:ICN pechino:PEK,PKX shanghai:PVG hong_kong:HKG bangkok:BKK,DMK singapore:SIN bali:DPS delhi:DEL mumbai:BOM dubai:DXB abu_dhabi:AUH "
    "doha:DOH tel_aviv:TLV il_cairo:CAI cairo:CAI sharm_el_sheikh:SSH marsa_alam:RMF marrakech:RAK casablanca:CMN tunisi:TUN djerba:DJE zanzibar:ZNZ maldive:MLE mauritius:MRU sydney:SYD melbourne:MEL citta_del_capo:CPT nairobi:NBO").split())}


def _aeroporti(dove: str) -> list[str]:
    return _AEROPORTI.get(" ".join(pc_pagina.senza_accenti(dove).lower().replace("’", "'").split()), [])


ADESSO: ContextVar[datetime.datetime | None] = ContextVar("adesso_da_lui", default=None)   # che ora e' da chi scrive: il server sta in un altro fuso


def oggi_da_lui() -> datetime.date:
    return (ADESSO.get() or datetime.datetime.now()).date()


# Trenitalia da un nome prende la prima cosa che trova: «Milano» sono tutte le sue stazioni, ma «Pescara» e' l'aeroporto e «Firenze» non ha treni.
_STAZIONI = {"firenze": "Firenze S. M. Novella", "florence": "Firenze S. M. Novella", "verona": "Verona Porta Nuova", "pescara": "Pescara Centrale", "reggio calabria": "Reggio Di Calabria Centrale", "la spezia": "La Spezia Centrale",
             "como": "Como S. Giovanni", "lamezia terme": "Lamezia Terme Centrale", "lamezia": "Lamezia Terme Centrale", "rome": "Roma", "milan": "Milano", "naples": "Napoli", "venice": "Venezia", "turin": "Torino", "genoa": "Genova"}
_TRENITALIA = "https://www.lefrecce.it/Channels.Website.WEB/website/auth/handoff?action=searchTickets&lang=it&referrer=www.trenitalia.com&tripType=on&ynFlexibleDates=off"


def _stazione(nome: str) -> str:
    """Come la scrive Trenitalia: «Firenze Santa Maria Novella» per lei non esiste, e il modulo resta fermo."""
    sua = re.sub(r"(?i)^(firenze)\s+(?:s(?:an)?ta\.?\s+maria\s+novella|s\.?\s?m\.?\s?n(?:ovella|\.)?)$", "Firenze S. M. Novella", " ".join(nome.split()))
    return _STAZIONI.get(sua.lower()) or re.sub(r"(?i)^(venezia|roma|como)\s+(?:san(?:ta)?|s\.)\s+(?=(?:lucia|pietro|giovanni)$)", r"\1 S. ", sua)


def _treni(v: Voluto, casa: str) -> str:
    """Il modulo della pagina iniziale di Trenitalia, gia' compilato."""
    if not v.da or not v.dove:
        return ""
    adesso, giorno = ADESSO.get() or datetime.datetime.now(), v.giorni[0] if v.giorni else _un_giorno_del_mese(v.mese, oggi_da_lui()) if v.mese else oggi_da_lui()
    ora = v.ora if v.ora is not None else adesso.hour if giorno == adesso.date() else 6
    torna = v.giorni[-1] if len(v.giorni) > 1 else None   # «isRoundTrip=false» per il sito vale come vero, e resta ad aspettare il ritorno: per la sola andata non si scrive
    return _con(_TRENITALIA, departureStation=_stazione(v.da), arrivalStation=_stazione(v.dove), departureDate=f"{giorno:%d-%m-%Y}", departureTime=f"{ora:02d}", isRoundTrip="true" if torna else "",
                returnDate=f"{torna:%d-%m-%Y}" if torna else "", returnTime="12" if torna else "", noOfAdults=v.persone or 1) + f"&noOfChildren={v.bambini}"


_LOCALI = ((re.compile(r"\bmonolocal\w+", _I), 1), (re.compile(r"\bbilocal\w+", _I), 2), (re.compile(r"\btrilocal\w+", _I), 3), (re.compile(r"\bquadrilocal\w+", _I), 4))


def _case(v: Voluto, casa: str) -> str:
    if not v.dove:
        return ""
    stanza, locali = re.search(r"(?i)\b(?:stanz[ae]|camer[ae]|posto\s+letto)\b", v.cosa), next((n for r, n in _LOCALI if r.search(v.cosa)), 0)
    minimi = massimi = locali
    if not locali and (m := re.search(r"(?i)\b(?P<n>[1-6]|un|due|tre|quattro|cinque)\s+local[ei]\b", v.cosa)):   # «massimo 3 locali»
        n = int(m["n"]) if m["n"].isdigit() else _QUANTI.get(m["n"].lower(), 1)
        minimi, massimi = 0 if _AL_PIU.search(v.cosa[:m.start()]) else n, 0 if _ALMENO_N.search(v.cosa[:m.start()]) else n
    return _con(f"https://www.immobiliare.it/{'affitto' if v.affitto else 'vendita'}-{'stanze' if stanza and v.affitto else 'case'}/{_trattini(v.dove)}/", criterio="prezzo" if v.meno_caro else "", ordine="asc" if v.meno_caro else "",
                prezzoMinimo=v.minimo, prezzoMassimo=v.massimo, localiMinimo=minimi, localiMassimo=massimi)


def _cinema(v: Voluto, casa: str) -> str:
    """Quello che danno oggi nei cinema di quella città."""
    if not v.dove or v.giorni and v.giorni[0] != oggi_da_lui():
        return ""
    return f"https://www.mymovies.it/cinema/{_di_mymovies(_zona(v.dove).partition('/')[2] or v.dove)}/" if "mymovies" in casa or not casa else f"https://www.comingsoon.it/cinema/{di_comingsoon(v.dove) or _trattini(v.dove)}/"


# Le province che quel sito scrive a modo suo (viste tutte il 28/12/2026): con «/cinema/pesaro/» la pagina si apre lo stesso, ma vuota
_PROVINCE_SUE = {"pesaro": "pesaroeurbino", "pesarourbino": "pesaroeurbino", "forli": "forlicesena", "massa": "massacarrara", "ascoli": "ascolipiceno", "vibo": "vibovalentia", "monzabrianza": "monza", "monzaebrianza": "monza", "monzaedellabrianza": "monza", "barletta": "barlettaandriatrani", "andria": "barlettaandriatrani",
                 "trani": "barlettaandriatrani", "reggionellemilia": "reggioemilia", "reggiodicalabria": "reggiocalabria", "bolzanobozen": "bolzano", "valledaosta": "aosta", "verbania": "verbanocusioossola", "carbonia": "carboniaiglesias", "sudsardegna": "cagliari", "olbia": "olbiatempio"}


# Come le chiama comingsoon.it: quelle che non si trovano col nome della citta' («/cinema/pesaro/» non c'e', viste tutte il 31/12/2026).
_LE_SUE_PROVINCE = ("agrigento alessandria ancona aosta arezzo ascoli-piceno asti avellino bari barletta-andria-trani belluno benevento bergamo biella bologna bolzano brescia brindisi cagliari caltanissetta campobasso "
                    "carbonia-iglesias caserta catania catanzaro chieti como cosenza cremona crotone cuneo enna fermo ferrara firenze foggia forli frosinone genova gorizia grosseto imperia isernia l-aquila la-spezia latina "
                    "lecce lecco livorno lodi lucca macerata mantova massa-carrara matera messina milano modena monza-brianza napoli novara nuoro ogliastra olbia-tempio oristano padova palermo parma pavia perugia "
                    "pesaro-urbino pescara piacenza pisa pistoia pordenone potenza prato ragusa ravenna reggio-calabria reggio-emilia rieti rimini roma rovigo salerno sassari savona siena siracusa sondrio taranto teramo "
                    "terni torino trapani trento treviso trieste udine varese venezia verbano-cusio-ossola vercelli verona vibo-valentia vicenza viterbo").split()
_LI_E = {**{p.replace("-", ""): p for p in _LE_SUE_PROVINCE}, "forlicesena": "forli", "cesena": "forli", "pesaro": "pesaro-urbino", "urbino": "pesaro-urbino", "pesaroeurbino": "pesaro-urbino", "monza": "monza-brianza", "monzaebrianza": "monza-brianza",
         "verbania": "verbano-cusio-ossola", "verbanocusioossola": "verbano-cusio-ossola", "massa": "massa-carrara", "carrara": "massa-carrara", "massaecarrara": "massa-carrara", "ascoli": "ascoli-piceno", "vibo": "vibo-valentia", "olbia": "olbia-tempio",
         "carbonia": "carbonia-iglesias", "iglesias": "carbonia-iglesias", "barletta": "barletta-andria-trani", "andria": "barletta-andria-trani", "trani": "barletta-andria-trani", "barlettaandriatrani": "barletta-andria-trani",
         "valledaosta": "aosta", "reggionellemilia": "reggio-emilia", "reggiodicalabria": "reggio-calabria", "bolzanobozen": "bolzano", "laquila": "l-aquila"}


def di_comingsoon(posto: str) -> str:
    """«Pesaro» -> «pesaro-urbino». "" = non e' una provincia: un paese sta nella pagina della sua."""
    return _LI_E.get(_trattini(posto).replace("-", ""), "")


def _di_mymovies(posto: str) -> str:
    """«Forlì» -> «forlicesena», «La Spezia» -> «laspezia»."""
    senza = _trattini(posto).replace("-", "")
    return _PROVINCE_SUE.get(senza, senza)


def _lavoro(v: Voluto, casa: str) -> str:
    mestiere = re.sub(r"(?i)^(?:un\s+|il\s+)?(?:post[oi]|lavor[oi]|offert[ae]|annunci\w*)(?:\s+(?:di\s+lavoro|da|come|per|di))*\s*", "", v.cosa)
    return _con("https://www.linkedin.com/jobs/search/", keywords=mestiere, location=v.dove) if mestiere else ""


def _zalando(v: Voluto, casa: str) -> str:
    return _con("https://www.zalando.it/catalogo/", q=v.cosa, price_from=v.minimo, price_to=v.massimo, order="price" if v.meno_caro else "")


def _semplice(base: str, campo: str = ""):
    """I siti dove basta la cosa: «{}» nell'indirizzo, o in un campo."""
    return lambda v, casa: "" if not v.cosa else base.format(quote(v.cosa) if "{}" in base else "") if not campo else _con(base, **{campo: v.cosa})


def _tre_b(v: Voluto, casa: str) -> str:
    fra = (v.giorni[0] - oggi_da_lui()).days if v.giorni else 0
    return f"https://www.3bmeteo.com/meteo/{_trattini(v.dove)}" + (f"/{fra}" if 0 < fra < 15 else "") if v.dove else ""


def _il_meteo(v: Voluto, casa: str) -> str:
    fra = (v.giorni[0] - oggi_da_lui()).days if v.giorni else 0
    return f"https://www.ilmeteo.it/meteo/{quote(v.dove.replace(' ', '+'), safe='+')}" + ("/domani" if fra == 1 else "/dopodomani" if fra == 2 else "") if v.dove else ""


_RISULTATI = {
    "amazon": _amazon, "ebay": _ebay, "subito.it": _subito, "vinted": _vinted, "booking.com": _booking, "airbnb": _airbnb, "3bmeteo.com": _tre_b, "ilmeteo.it": _il_meteo,
    "youtube.com": _semplice("https://www.youtube.com/results", "search_query"), "giallozafferano.it": lambda v, casa: f"https://www.giallozafferano.it/ricerca-ricette/{quote_plus(v.cosa)}/", "ikea.com": _semplice("https://www.ikea.com/it/it/search/", "q"),
    "mediaworld.it": _semplice("https://www.mediaworld.it/it/search.html", "query"), "unieuro.it": _semplice("https://www.unieuro.it/online/", "q"), "trovaprezzi.it": _semplice("https://www.trovaprezzi.it/categoria.aspx?id=-1", "libera"),
    "wikipedia.org": _semplice("https://it.wikipedia.org/w/index.php", "search"), "treccani.it": _semplice("https://www.treccani.it/vocabolario/ricerca/{}/"), "trenitalia.com": _treni, "lefrecce.it": _treni, "immobiliare.it": _case,
    "mymovies.it": _cinema, "comingsoon.it": _cinema, "linkedin.com": _lavoro, "zalando.it": _zalando, "decathlon.it": _semplice("https://www.decathlon.it/search", "Ntt"),
    "lafeltrinelli.it": _semplice("https://www.lafeltrinelli.it/search/", "query"), "libraccio.it": _semplice("https://www.libraccio.it/src/", "FT"), "store.steampowered.com": _semplice("https://store.steampowered.com/search/", "term"),
    "play.google.com": _semplice("https://play.google.com/store/search?c=apps", "q"), "justwatch.com": _semplice("https://www.justwatch.com/it/cerca", "q"), "idealo.it": _idealo,
}
_BASTA_IL_POSTO = frozenset({_booking, _airbnb, _voli, _treni, _tre_b, _il_meteo, _case, _cinema})


def casa(url) -> str:
    return re.sub(r"(?i)^(?:https?://)?(?:www\.|m\.|it\.)?", "", str(url or "")).split("/")[0].split(":")[0].lower()


def _alla_porta(url) -> bool:
    """La pagina iniziale di un sito, e non una sua pagina precisa."""
    dopo = re.sub(r"(?i)^(?:https?://)?[^/]+", "", str(url or "").strip()).split("#")[0].strip("/")
    return not dopo or bool(re.fullmatch(r"(?i)(?:it|en|it-it|it/it|it_it|index\.(?:html?|php)|home|homepage)(?:/(?:it|home))?", dopo))


def diretto(testo, url, oggi: datetime.date | None = None) -> str:
    """L'indirizzo dei risultati di quello che ha chiesto, su quel sito. "" = si apre com'era."""
    dove = casa(url)
    fai = next((f for nome, f in _RISULTATI.items() if dove == nome or "." not in nome and dove.startswith(nome + ".") and dove.count(".") < 3), None)
    if not fai or not _alla_porta(url):
        return ""
    f = solo_la_cosa.leggi(testo)
    if not e_una_ricerca(f.insieme or testo, oggi) or not f.chiede and not cielo._DEL_TEMPO.search(str(testo)):   # «ieri ho comprato una bici su Subito»: non chiede niente
        return ""
    testo = _senza_il_nome(f.insieme or str(testo), url)
    v = _la_parte(testo, fai, oggi) or capisci(testo, oggi)
    if fai not in _BASTA_IL_POSTO and not (v.cosa or v.affitto and fai is _subito):
        return ""
    return fai(v, dove)


# ------------------------------------------------------------------ non ha detto dove

_UN_TRENO = re.compile(r"\btren[oi]\b|\bfrecciaross\w+|\bfrecce\b|\bintercity\b|\btrains?\b|\bzug\b|\bzüge\b", _I)
_UN_VOLO = re.compile(r"\bvol[oi]\b|\baere[oi]\b|\bflights?\b|\bvuelos?\b|\bvols?\b|\bfl[uü]ge?\b", _I)
_DORMIRE = re.compile(r"\bhotel\b|\balbergh?[oi]\b|\bb\s?(?:&|e|and)\s?b\b|\bdove\s+dormire\b|\bagriturism[oi]\b|\bostell[oi]\b", _I)
_UNA_CASA = re.compile(r"\b(?:appartament[oi]|cas[ae]|monolocal[ei]|bilocal[ei]|trilocal[ei]|quadrilocal[ei]|stanz[ae]|camer[ae]|vill[ae]|attic[oi])\b", _I)
_AL_MESE = re.compile(r"\b(?:al\s+mese|mensil[ei]|a\s+month)\b", _I)
_CHE_ARRIVI = re.compile(r"\bche\s+(?:mi\s+)?arriv(?:i|ino|a|ano)\b(?:\s+(?:entro|prima\s+di|per)\b)?", _I)   # «che arrivi entro sabato»: si guarda nei risultati, non si scrive nella ricerca
_VENDITA = re.compile(r"\b(?:in\s+vendita|da\s+comprare|compr\w+|acquist\w+)\b", _I)
_COSE = re.compile(r"\b(?:cuffi[ae]|auricolar\w+|scarp[ae]|zain[oi]|orologi\w*|power\s?bank|caricabatteri\w*|mouse|giacc\w+|maglion\w+|profum[oi]|cover|friggitric\w+|macchin[ae]\s+(?:del|da|per\s+il)\s+caff\w+|robot\s+(?:da\s+cucina|aspira\w+)|valigi[ae]|trolley|"
                   r"ombrell[oi]|lampadin\w+|router|hard\s?disk|ssd\b|chiavett[ae]|webcam|microfon[oi]|asciugacapelli|piastr[ae]|rasoi[oi]?|spazzolin[oi]|"
                   r"stuf[ae]|barbecue|tappet[oi]|piumon[ei]|lenzuol\w+|copert[ae]|cuscin[oi]|occhiali|borsett[ae]|stival\w*|felp[ae]|magliett[ae]|pantalon\w*|jeans|cappell[oi]|guant[oi]|sacc(?:o|hi)\s+a\s+pelo|tend[ae]\s+da\s+campeggio|frullator[ei]|tostapane|bollitor[ei]|"
                   r"giocattol[oi]|trenin[oi]|modellin[oi]|cas[ae]\s+(?:delle|per\s+le)\s+bambol\w+|cucci[ae]|tiragraffi|lettier[ae]|guinzagli\w+|peluche|puzzle|lego|giochi?\s+da\s+tavolo|regal[oi]\s+(?:di\s+\w+\s+)?(?:per|a|da)\b|bambol[ae]|costruzioni)\b", _I)
# Le cose di tutti i giorni che si comprano in un negozio qualunque: «trovami un phon sotto i 30 euro». Su 152 provate, 96 non aprivano niente (30/12/2026). Conta la prima parola: «un corso di chitarra», «un quadro normativo» no.
_SI_COMPRANO = re.compile(r"^(?:(?:set|kit|confezion[ei]|pacc[oh]\w?|pai[ao]|scatol[ae]|coppi[ae]|ricambi[oi]?)\s{1,3}(?:di|da|per)\s{1,3}|(?:nuov|piccol|grand|bell|buon|mini|vecchi)\w{0,3}\s{1,3}){0,3}(?:"
                          r"phon\b|fon\b|bilanc(?:ia|e)\b|scop[ae]\b|ferr[oi]\s+da\s+stiro|assi?\s+da\s+stiro|stendin[oi]|mok[ae]\b|caffettier[ae]|pentol\w{1,3}|padell[ae]|casseruol[ae]|tegli[ae]|piatt[oi]\b|bicchier[ei]|tazz[ae]\b|tazzin[ae]|posat[ae]\b|coltell\w{1,4}|taglier[ei]|tovagli\w{1,4}|caraff[ae]|brocc\w{1,2}\b|"
                          r"scolapiatt[io]|grattugi[ae]|frust[ae]\s+elettric\w+|minipimer|impastatric[ei]|planetari[ae]|tritacarne|tritatutto|affettatric[ei]|grigli[ae]|bistecchier[ae]|centrifug[ae]|spremiagrumi|estrattor[ei]|yogurtier[ae]|gelatier[ae]|vaporier[ae]|fornett[oi]|fornell[oi]|contenitor[ei]|barattol[oi]|"
                          r"avvitator[ei]|scal[ae]\b|scalett[ae]|martell[oi]|cacciavit\w|pinz[ae]\b|seghett[oi]|seg[ah]e?\b|smerigliatric[ei]|compressor[ei]|saldatric[ei]|saldator[ei]|livell[ae]\b|metro\s+laser|vernic[ei]|pennell[oi]|silicone|rubinett[oi]|miscelator[ei]|soffion[ei]|serratur[ae]|lucchett[oi]|maniglie?\b|"
                          r"tend[ae]\b|tendin[ae]|zanzarier[ae]|ventilator[ei]|umidificator[ei]|deumidificator[ei]|purificator[ei]|stufett[ae]|termoventilator[ei]|termosifon[ei]|toner|cartucc[ei]\w?|risme?\b|penn[ae]\b|pennarell[oi]|matit[ae]|evidenziator[ei]|quadern\w{1,3}|agend[ae]\b|calendari[oi]?|astucc[io]\w?|cartell(?:ett|in)[ae]\b|"
                          r"pigiam[ai]|calz[ae]\b|calzin[oi]|calzettoni|mutand[ae]|boxer|reggisen[oi]|canottier[ae]|cintur[ae]|portafogl\w{1,2}|bors[ae]\b|borson[ei]|marsupi[oi]?|sciarp[ae]|scialle|ciabatt[ae]|pantofol[ae]|sandal[oi]|sneakers|scarponcin[oi]|costum[ei]\b|accappato[io]\w?|asciugaman[oi]|tel[oi]\s+(?:mare|bagno)|giubbott[oi]|"
                          r"cappott[oi]|piumin[oi]|impermeabil[ei]|k-?way|camici[ae]\b|camicett[ae]|polo\b|gonn[ae]|vestit[oi]\b|vestitin[oi]|tut[ae]\b|leggings|gilet|cardigan|cravatt[ae]|papillon|grembiul[ei]|bretelle|"
                          r"tappetin[oi]|materassin[oi]|pallon[ei]|palline|pes[oi]\b|elastic[oi]|cors[ae]\s+da\s+saltare|pattin[oi]|slittin[oi]|skateboard|monopattin[oi]|ciaspole|bastoncini|cann[ae]\s+da\s+pesca|mulinell[oi]|amac[ah]\w|gonfiabil[ei]|piscin[ae]\s+gonfiabil\w+|ombrellon[ei]|sdrai[oe]?|borracc[ei]\w?|thermos|termos|torc[ei]\w?|"
                          r"pil[ae]\b|batteri[ae]\b|power\s?station|binocol[oi]|telescopi[oi]?|microscopi[oi]?|bors[ae]\s+frigo|frigo(?:\s+|rifer[oi]\s+)portatil\w+|pannolin[oi]|biberon|ciucc[io]\w?|baby\s?monitor|seggiolon[ei]|fasciato[io]\w?|tiralatte|crem[ae]\s+(?:solar|per|idratant|viso|mani|corpo|antirughe)\w*|"
                          r"shampoo|balsamo|bagnoschiuma|dentifric\w{1,2}|integrator[ei]|vitamin[ae]|protein[ae]\s+in\s+polvere|capsul[ae]|cialde|videocamer[ae]|telecamer[ae]|dash\s?cam|cass[ae]\s+(?:bluetooth|acustic\w+|portatil\w)|speaker|altoparlant[ei]|pianol[ae]|ukulele|cav[oi]\b|cavett[oi]|adattator[ei]|hub\s+usb|prolung[ah]\w?|"
                          r"multipres[ae]|ciabatt[ae]\s+elettric\w+|pres[ae]\s+(?:intelligent|smart|elettric|usb|da|multipl)\w*|interruttor[ei]|pellicol[ae]|custodi[ae]|support[oi]\b|treppied[ei]\w?|cavallett[oi]|smart\s?band|romanz[oi]|manual[ei]\b|dizionari[oi]?|dvd\b|blu-?ray|cd\b|vinil[ei]|quadr[oi]\b(?!\s+(?:normativ|elettric|general))|"
                          r"cornic[ei]|poster|scarpier[ae]|appendiabit[io]|attaccapann[io]|grucce|cestin[oi]|pattumier[ae]|sacchett[oi]|detersiv[oi]|spugne|mocio|mop\b|mensol[ae]|scaffal\w{1,2}|cassettier[ae]|sgabell[oi]|pouf|tavolin[oi]|zerbin[oi]|plaid|copridivan[oi]|coprilett[oi]|copripiumin[oi]|feder[ae]\b|candel[ae]|portacandel[ae]|"
                          r"termometr[oi]|misurator[ei]\s+di\s+pression\w+|saturimetr[oi]|aerosol|cerott[oi]|crocchett[ae]|acquari[oi]?|gabbi[ae]|vas[oi]\b|terriccio|sem[ei]\s+d[aie]|zapp[ae]|vang[ae]|rastrell[oi]|idropulitric[ei]|tub[oi]\s+(?:da|per)|irrigator[ei]|annaffiato\w{1,2}|svegli[ae]|collan[ae]|collanin[ae]|orecchin[oi]|anell[oi]\b|"
                          r"braccial\w{1,4}|ciondol[oi]|rossett[oi]|smalt[oi]\b|mascara|trucc[oh]\w?|palett[ae]\b|campanell[oi]|videocitofon[oi]|estintor[ei]|cric\b|caten[ae]\s+da\s+neve|gomm[ae]\s+(?:invernal|estiv|quattro|4|da|per|auto)\w*|pneumatic[oi]|tergicristall[oi]|navigator[ei]|alber[oi]\s+di\s+natale|lucin[ae]|addobb[oi]|"
                          r"palloncin[oi]|maschere?\b|parrucc(?:a|he)|hair\s?dryer|blender|kettle|toaster|backpack|headphones|earbuds|charger|lamp\b|chair|desk\b|mattress|pillow|blanket|jacket|sweater|shoes|watch\b)(?!\w)", _I)
_NON_SI_COMPRA = re.compile(r"\b(?:nolegg\w+|affitt\w+|in\s+prestito|in\s+spiaggia|(?:in|nel|al)\s+(?:un\s+)?campeggi\w+|al\s+ristorante|(?<!\bkit per )(?<!\bset per )(?<!\battrezzi per )(?<!\bcolla per )(?<!\btoppa per )(?<!\btoppe per )(?<!\bpezzi per )(?<!\bricambi per )(?<!\bnastro per )(?<!\bstucco per )(?<!\bresina per )(?<!\butensili per )(?:ripar\w+|aggiust\w+))\b", _I)   # «un kit per riparare la bici» si compra
# Tre frigoriferi con la classe energetica: su Amazon quella non c'e' quasi mai, e di quelli che vende un altro il prezzo non si vede. Dopo ottantotto domande all'AI la tabella non c'era ancora. MediaWorld scrive nome, prezzo e classe gia'
# nell'elenco (28/12/2026).
_GRANDI = re.compile(r"\b(?:frigorifer[oi]|frigo|congelator[ei]|freezer|lavatric[ei]|lavasciug\w+|asciugatric[ei]|lavastovigli[ae]|forn[oi]\s+(?:elettric[oi]|da\s+incasso|a?\s*microonde)|microonde|pian[oi]\s+(?:cottura|a\s+induzione)|"
                     r"condizionator[ei]|climatizzator[ei]|televisor[ei]|televisioni?|(?:smart\s?)?tv|scaldabagn[oi])\b", _I)
_AL_CINEMA = re.compile(r"\bcinema\b|\bfilm\b(?=.*\b(?:stasera|oggi|danno|proiett\w+|programma\w*|in\s+sala)\b)|\b(?:danno|proiettano)\b.*\bfilm\b", _I)
_IN_VACANZA = re.compile(r"\b(?:cas[ae]|appartament[oi]|alloggi\w*)\s+(?:per\s+(?:le\s+)?)?vacanz[ae]\b", _I)
# «Un weekend al mare a Rimini», «una vacanza in Umbria»: dove dormire, anche se l'albergo non l'ha nominato. Con «cosa fare», «eventi», «mercatini» vuole altro.
_UN_SOGGIORNO = re.compile(r"\b(?:week\s?-?end|fine\s+settimana|vacanz[ae]|soggiorn\w+|pernott\w+|notte|notti)\b", _I)
_NON_E_DORMIRE = re.compile(r"\b(?:cosa|che\s+(?!cost)|qual[ei]|dove\s+(?!dorm|allogg|pernott|star)|event\w*|concert\w*|mostr[ae]\b|mercatin\w*|sagr[ae]|fest[aei]\b|festival|meteo|tempo|prevision\w*|piov\w*|itinerar\w*|programm\w*|ide[ae]\b|consigli\w*|organizz\w*|pianific\w*|"
                            r"pacchett\w*|crocier\w*|ristorant\w*|mangiare|cen[ae]\b|lavor\w*|apert\w*|orari\w*|git[ae]\b|escursion\w*|spettacol\w*|film|cinema|teatr\w*|partit[ae]|vol[oi]\b|aere[oi]|tren[oi]|traghett\w*|noleggi\w*|auto\b|bigliett\w*|scuol\w*|campeggi\w*|tend[ae]\b|libr\w*)", _I)
_UN_LAVORO = re.compile(r"\b(?:post[oi]\s+di\s+lavoro|offert[ae]\s+di\s+lavoro|annunci\s+di\s+lavoro|lavor[oi])\s+(?:da|come|per)\s+\w{4,}", _I)
_SI_COSTRUISCE = re.compile(r"^\W*(?:\w+\W+){0,3}?(?:cre[ao]\w*|fa[im]\w*|costrui\w+|svilupp\w+|programma\w*|implement\w+|aggiung\w+|scriv\w+|modific\w+|disegn\w+|build|create|make|write|add)\W+(?:\w+\W+){0,3}?(?:pagin\w+|app\w*|sit[oi]|programm\w+|script|funzion\w+|gioc\w+|cod\w+|bot|page|site|function|tool|tabell\w+|test\w*|"
                            r"testo|mail|email|messaggi\w*|tema|storia|racconto|poesia|post)\b", _I)
# «Ho comprato una bici usata e il cambio è rotto», «Conviene comprare o affittare casa a Pescara?», «cerco casa in affitto, scrivi un annuncio», «Dammi 5 idee regalo»: racconta, chiede un parere o vuole un testo (28/12/2026, dopo averne lette 64 mila).
_NON_LO_CERCA = re.compile(r"\b(?:ho|hai|ha|abbiamo|avete|hanno|avevo|aveva)\s{1,3}(?:(?:gi[aà]|appena|mai|solo|anche)\s{1,3}){0,2}(?:comprat|acquistat|ordinat|pres|pagat|vendut|usat|prenotat|fatt|affittat)[oaie]\b|"
                           r"\b(?:conviene|meglio|convenga)\s{1,3}(?:di\s{1,3})?(?:\w+\s{1,3}){0,2}?\w+(?:are|ere|ire)\s{1,3}(?:\w+\s{1,3}){0,3}?o(?:ppure)?\s{1,3}(?:\w+\s{1,3}){0,3}?\w+(?:are|ere|ire)\b|"
                           r"\b(?:scriv|prepar|cre|pubblic|mett|inser)\w*\s{1,3}(?:\w+\s{1,3}){0,2}annuncio\b|\bfammi\s{1,3}(?:un\s{1,3}|l'\s{0,3})annuncio\b|\b(?:dammi|dimmi|dacci|suggeriscimi|proponimi|fammi|scrivimi)\s{1,3}(?:\w+\s{1,3}){0,3}idee\b|"
                           r"\bnon\s{1,3}usat[oaie]\b|\busat[oaie]\s{1,3}(?:(?:per|solo|circa|al\s{1,3}massimo)\s{1,3}){0,2}(?:un[ao]?|due|tre|quattro|poch\w{1,3}|\d{1,2})\s{1,3}(?:volt|ann|mes|settiman|giorn|or)\w{1,3}\b", _I)
# «Un furgone da 20.000 euro in 48 rate al 6%: ce la faccio?»: vuole un conto. Un'auto, una casa e un cucciolo su Amazon non ci sono.
_A_RATE = re.compile(r"\b\d{1,3}\s{1,3}rat[ae]\b|\b(?:anticipo|acconto|finanziament\w{1,3}|leasing|mutuo|tan|taeg)\b|\bal\s{1,3}\d{1,2}(?:[.,]\d{1,2})?\s?%", _I)
# «Un maglione da 80 euro scontato del 30%, quanto viene?», «un tavolo da 250 e 4 sedie a 60 l'una, più iva: totale?»: fa i conti, non compra (30/12/2026). «Trovami un maglione scontato del 30%» si cerca.
_UN_CALCOLO = re.compile(r"\b(?:scont|ribass)\w{1,6}\s{1,3}(?:(?:del|di|al)\s{1,3}|del?l['’])?\d{1,2}(?:[.,]\d)?\s?%|\d\s?%\s{1,3}(?:(?:di|in)\s{1,3}(?:meno|scont\w{1,3})|(?:di|su|of)\s{1,3}\d|off\b)|(?:pi[uù]|\+|escl\w{0,6}|senza|con)\s{1,3}(?:l['’]\s?)?iva\b|\biva\s{1,3}(?:esclus|inclus|compres)|"
                         r"\bmeno\s{1,3}(?:il\s{1,3})?\d{1,2}\s?%|\btotale\s{0,3}\?|\bl['’]un[oa]\b[^?]{0,80}\bquant[oi]\b|\bquant[oi]\s{1,3}(?:viene|vengono|fa|fanno|pago|paghiamo|spendo|spendiamo)\s{1,3}(?:in\s{1,3}tutto|in\s{1,3}totale|al\s{1,3}mese|a\s{1,3}testa)\b", _I)
# «Ho 3 magliette da 12 euro e una da 20, quanto spendo?», «40 euro a settimana, quanto fa in un anno?», «ho 500 euro, ne spendo 120 e 80: quanto mi resta?»: i numeri li ha dati lui, e vuole il conto. «Quanto pago di treno per due?» no.
_SOLDI_DETTI = re.compile(r"(?:€|\$|£)\s?\d|\d\s?(?:€|\$|£|%|euros?\b|eur\b|dollar\w{0,3}\b|sterlin\w\b|pounds?\b|per\s{1,3}cento\b)", _I)
_QUANTO_IN_TUTTO = re.compile(r"\bquant[oiae]\b[^?!.;\n]{0,40}?\b(?:spend\w{1,6}|spes[oi]|pag(?:o|a|hi|hiamo|ano|are|ato|her\w{1,5})|vien\w{0,5}|vengono|verr\w{1,7}|f(?:a|anno)|risparmi\w{0,5}|guadagn\w{1,5}|mett(?:o|e|iamo|ere)|mess[oi]|d(?:o|evo|obbiamo|iamo))\b|\bquant['’]\s?[eè](?![\w'’])|\bquanto\s{1,3}(?:[eè]|sono)(?![\w'’])|"
                              r"\btotale\b|\bin\s{1,3}tutto\b|\bhow\s{1,3}much\b[^?!.;\n]{0,30}\b(?:spend|pay|save|total|owe|earn)\b|\bin\s{1,3}total\b", _I)
_QUANTO_RESTA = re.compile(r"\bquant[oiae]\b[^?!.;\n]{0,30}?\b(?:rest\w{1,5}|riman\w{1,5}|rimang\w{1,4}|rimarr\w{1,5}|avanz\w{1,5}|guadagnat\w|guadagno|a\s{1,3}testa|ciascun\w|per\s{1,3}uno)\b|\bhow\s{1,3}much\b[^?!.;\n]{0,30}\b(?:left|each)\b", _I)
_UN_PO_ALLA_VOLTA = re.compile(r"\d\s?(?:€|euros?\b|eur\b)?\s{0,3}(?:(?:al|a|alla|ogni|per|l['’]|all['’]|/)\s{0,3}(?:mese|settimana|giorno|anno|or[ae]|metro|m2|mq|kg|chil\w{1,2}|litr\w|testa|person\w|un[oa]|pezzo|month|week|day|year|hour|each)\b|(?:l['’]\s?un[oa]|ciascun\w|cadaun\w|each)\b)|"
                               r"\b(?:\d{1,4}|un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|dodici|venti)\s{1,3}(?:[^\W\d_]{2,20}\s{1,3}){1,4}(?:a|da|per|at)\s{1,3}(?:€\s?)?\d|\b(?:in|per|tra|fra|diviso|by)\s{1,3}(?:\d{1,3}|due|tre|quattro|cinque|sei|sette|otto|dieci|dodici)\s{1,3}(?:rat[ae]|mesi|volte)\b|"
                               r"\b(?:divid|divis|spart|split)\w{0,6}\b[^?!;\n]{0,40}?\b(?:in|per|tra|fra|between|by)\s{1,3}(?:\d{1,3}|due|tre|quattro|cinque|sei|sette|otto|dieci|dodici)\b", _I)
_LO_VUOLE_TROVARE = re.compile(r"\b(?:trova|cerca|trovar|cercar)(?:\b|mi|ci|mene|cene|telo|mela|melo)|\b(?:guidami|cerco|cerchiamo|consigli\w{0,3}|suggeri\w{1,5}|find|recommend)\b|\b(?:sotto|entro|massimo|max|fino\s{1,3}a|meno\s{1,3}di|non\s{1,3}(?:oltre|pi[uù]\s{1,3}di)|under|up\s{1,3}to)\s{1,3}(?:(?:i|gli|ai|a)\s{1,3})?(?:€\s?)?\d", _I)


# «La pizza costa 8 euro e siamo in 7, quanto spendiamo?», «la palestra costa 35 al mese, quanto spendo in un anno?», «parto alle 8 e ci metto 4 ore, a che ora arrivo?» (30/12/2026): i pezzi li ha detti tutti lui, anche senza
# «euro», e la domanda non ne aggiunge altri. «La benzina costa 1,80, quanto spendo da Lecce a Milano?», «quanto pago di tasse?»: manca qualcosa che non ha detto, e si cerca. Si guarda su lo_fa_jack._liscio.
_IN_LETTERE = r"(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|quindici|venti|trenta)"
_PREZZO_SUO = re.compile(r"[€$£]\s?\d|\d\s?(?:[€$£]|(?:euros?|eur|dollar\w{0,3}|sterlin\w|centesimi|cent|pounds?)\b)|"
                         r"\b(?:cost\w{1,6}|vien\w{0,3}|vengono|pag\w{1,6}|vend\w{1,5}|compr\w{1,5}|prend\w{1,5}|pres[oaie]|guadagn\w{1,5}|affitto|bollett\w|rat[ae]|spes[aeo]|spend\w{1,5}|stipendio|totale|conto|prezzo|abbonamento|mensa|benzina|luce|gas) (?:[a-z']{1,14} ){0,4}?(?:[a-z]{1,4}')?\d+(?:[.,]\d+)*"
                         r"(?=\W*$|[;?!)]|[.,](?!\d)| (?:e|ed|o|al|alla|a testa|a persona|a settimana|a notte|a lezione|all'\w+|l'un[oa]|l'ora|ciascun\w|cadaun\w|piu|meno|con|ma|quanto|se|ogni|scontat\w)\b)|\d (?:al (?:mese|giorno|kg|chilo|litro|metro)|l'(?:ora|un[oa]|anno)|all'(?:ora|anno)|a (?:testa|notte|settimana|persona|lezione))\b")
_PER_QUANTI = re.compile(r"\bsiamo (?:in )?" + _IN_LETTERE + r"\b|\b(?:in|per|tra|fra|diviso) " + _IN_LETTERE + r"\b|\b" + _IN_LETTERE + r" (?:person|amic|invitat|adult|bambin|ospit|collegh|figli|ragazz|or[ae]\b|giorn|nott|settiman|mes[ei]\b|ann[oi]\b|volt|litr|chil|pezz|metr|bigliett)|"
                         r"\b(?:in|ogni|al|all'|a|alla|per|l') ?(?:un'?a? )?(?:anno|mese|settimana|giorno)\b|\bandata e ritorno\b|\bmeta\b|\bdoppio\b")
_QUANTO_VIENE = re.compile(r"\bquant[oiae] (?:[a-z']{1,12} ){0,3}?(?:spend\w{1,6}|spes[oi]|pag\w{1,8}|mett\w{1,5}|mess[oi]|perd\w{1,5}|perso|(?:ci )?rimett\w{1,5}|incass\w{1,6}|ricav\w{1,6}|guadagn\w{1,6}|risparmi\w{0,5}|arriv\w{1,5}|rest\w{1,5}|rima[nr]\w{1,6}|avanz\w{1,5}|manc\w{1,5}|d(?:evo|obbiamo|o|iamo|a)|"
                           r"tocc\w{1,3}|sborso|cost\w{1,6}|vien\w{0,3}|vengono|verr\w{1,5}|f(?:a|anno)|e|raccolgo|(?:ho|abbiamo|avro|avremo)(?=[?!.,;]|$| (?:in|a|alla|da|per|dopo)\b)|a testa|ciascuno|per uno)\b|\bquant'e\b")
# Una tariffa, una regola o un cambio non sono nei suoi numeri, nemmeno quando la domanda non li nomina: «prendo 1.600 euro lordi, quanto mi arriva?».
_SERVE_UNA_TARIFFA = re.compile(r"\b(?:lord[oiae]|nett[oiae]|tass[ae]|imu|tari|bollo|irpef|inps|isee|naspi|pension[ei]|disoccupazione|maternita|assegno|bonus|contribut\w{1,2}|interess[ei]|mutuo di|mutuo da|notaio|multa|verbale|sanzione|cambio|dollar[oi]|sterlin[ae]|franchi|yen|valuta|inflazione|btp|cedolare|forfettari\w|"
                                r"partita iva|fattura|bando|concorso|rimborso|garanzia legale|prescri\w{1,8})\b")
_L_ORA_SUA = re.compile(r"\b(?:alle|dalle|verso le|per le|le|all'|dall') ?(?:\d{1,2}(?:[:.,]\d{2})?(?![\d/])|una\b|" + _IN_LETTERE + r"\b)|\b(?:mezzogiorno|mezzanotte)\b")
_IL_GIORNO_SUO = re.compile(r"\b(?:il|dal|l'|dall'|al|del|dell') ?\d{1,2}[°º]? (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)\b|\b\d{1,2}/\d{1,2}\b|\b(?:da|dal) (?:oggi|domani|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)\b")
_DURA = r"\b(?:\d{1,3}|un'?a?|mezz'|" + _IN_LETTERE + r") ?"
_DURA_ORE, _DURA_GIORNI = re.compile(_DURA + r"(?:or[ae]|minut[oi])\b"), re.compile(_DURA + r"(?:giorn[oi]|settiman[ae]|mes[ei]|ann[oi])\b")
_QUANDO_VIENE = re.compile(r"\b(?:(?:a |per |entro )?che (?:ora|giorno|data)|quando|fino a (?:quando|che (?:ora|giorno))) (?:[a-z']{1,12} ){0,3}?(?P<va>arriv\w{1,6}|torn\w{1,6}|rientr\w{1,6}|esc[oe]|usc\w{1,5}|part\w{1,4}|finisc\w{1,4}|fini\w{1,4}|scad\w{1,5}|termin\w{1,4}|ricominci\w{1,5}|riprend\w{1,5}|smonto|stacco|"
                           r"svegli\w{1,5}|alz\w{1,5}|dura\w{0,2}|f(?:accio|are|arlo|arla)|lo faccio|devo|posso|inizi\w{1,4}|cominci\w{1,4}|e|sara)\b")
_NEL_CONTO = frozenset("tutto totale totali testa persona persone uno una ciascuno ciascuna ognuno ognuna ogni per anno anni mese mesi settimana settimane giorno giorni ora ore notte notti volta volte fine alla allo all alle dalla nel nella del della delle dei degli dal con senza piu meno circa poi cosi "
                       "allora adesso davvero noi voi insieme tutti tutte sconto sconti iva compresa compreso inclusa gli che mio mia miei mie suo sua andata ritorno unita lordo netto due tre quattro cinque sei sette otto nove dieci undici dodici quindici venti trenta quindi invece esattamente precisamente andare "
                       "arrivare uscire tornare partire svegliarmi alzarmi finire entrare farlo farla essere rifarlo rifarla casa pronta pronto pronti pronte libero libera".split())


def _coi_suoi_numeri(t: str) -> bool:
    """Un prezzo suo e un altro numero, e «quanto spendo?»; un'ora (o un giorno) e una durata, e «a che ora arrivo?». E nella domanda niente che non avesse gia' detto. t: su lo_fa_jack._liscio."""
    if _SERVE_UNA_TARIFFA.search(t):
        return False
    for chiede, bastano in ((_QUANTO_VIENE, lambda x: _PREZZO_SUO.search(x) and (len(re.findall(r"(?<![\w.,])\d+(?:[.,]\d+)*", t)) > 1 or _PER_QUANTI.search(t))),
                            (_QUANDO_VIENE, lambda x: _L_ORA_SUA.search(x) and _DURA_ORE.search(x) or _IL_GIORNO_SUO.search(x) and _DURA_GIORNI.search(x))):
        for m in chiede.finditer(t):
            fino = re.search(r"[?!.;,](?!\d)|\bse\b|$", t[m.end():]).start() + m.end()
            resto, dopo = t[:m.start()] + " " + t[fino:], t[m.end():fino]
            if chiede is _QUANDO_VIENE and m["va"][:4] in ("arri", "torn", "rien"):   # «a che ora arrivo a Roma?»: dove va non cambia il conto
                dopo = re.sub(r"\b(?:a|ad|in|da|al|alla|all')\s?[a-z']{2,20}", " ", dopo)
            if bastano(resto):
                dette = {p[:4] for p in re.findall(r"[a-z]{3,}", resto)}
                if all(p in _NEL_CONTO or p[:4] in dette for p in re.findall(r"[a-z]{3,}", dopo)):
                    return True
    return False


def e_un_conto(testo) -> bool:
    """I numeri li ha dati l'utente, e chiede quanto fa: non c'e' niente da cercare (30/12/2026: «Ti restano 300 €» tornava indietro come un prezzo inventato)."""
    t = " ".join(str(testo or "")[:800].split())
    if _LO_VUOLE_TROVARE.search(t):
        return False
    if _coi_suoi_numeri(piano := lo_fa_jack._liscio(t)):
        return True
    if not (soldi := len(_SOLDI_DETTI.findall(t))) or any(_SERVE_UNA_TARIFFA.search(re.split(r"[?!.;,](?!\d)", piano[m.end():])[0]) for m in _QUANTO_VIENE.finditer(piano)):   # «guadagno 1.600 euro al mese, quanto pago di tasse?»
        return False
    numeri = len(re.findall(r"(?<![\w.,])\d+(?:[.,]\d+)*", t))
    return bool(_UN_CALCOLO.search(t) or _QUANTO_IN_TUTTO.search(t) and (soldi > 1 or _UN_PO_ALLA_VOLTA.search(t)) or _QUANTO_RESTA.search(t) and numeri > 1)


_NON_SU_AMAZON = re.compile(r"^\W*(?:aut[oa]\b|automobil\w+|macchin[ae]\b(?!\s+(?:da|del|dei|per|fotografic\w))|furgon\w+|camion\w*|camper|roulotte|moto\b|motociclett\w+|motorin\w+|scooter|vesp[ae]\b|barc\w+|gommon\w+|trattor\w+|cas[ae]\b(?!\s+(?:delle|per\s+le)\s+bambol)|vill[ae]\b|appartament\w+|"
                            r"terren\w+|box\s+auto|garage|negozi\w*|cavall[oi]\b|can[ei]\b|cagnolin\w+|gatt[oi]\b|gattin\w+|cucciol\w+|azion[ei]\b|bitcoin|quot[ae]\b|bigliett\w+)", _I)
_LO_CERCA = re.compile(r"\b(?:trova|cerca)(?:\b|mi|ci|mene|cene|telo|mela|melo)|\b(?:guidami|cerco|mi\s{1,3}serv\w{1,6}|(?:vorrei|voglio|devo)\s{1,3}(?:comprar|acquistar|prender|prenotar|trovar)\w{1,4})\b", _I)
_LO_DICE_LUI = re.compile(r"\b(?:dal|nel|del|su|il|la|questo|questa|mio|mia|in\s+questa)\s+(?:sito|app|programma|file|cartella|codice|pagina|scheda|documento|foglio|mail|email|chat|calendario|agenda)\b", _I)


# Un sito detto col suo nome e basta: «il meteo di domani a Bologna su 3bmeteo».
_A_NOME = tuple((re.compile(rf"\b(?:su|sul sito(?: di| del)?|nel sito(?: di| del)?|da|on|en|sur|auf)\s+(?:{nome})\b(?!\.\w)", _I), sito) for nome, sito in (
    ("giallo ?zafferano", "giallozafferano.it"), ("3 ?b ?meteo", "3bmeteo.com"), ("ilmeteo", "ilmeteo.it"), ("idealo", "idealo.it"), ("mymovies", "mymovies.it"), ("coming ?soon", "comingsoon.it"), ("treccani", "treccani.it"),
    ("trenitalia", "trenitalia.com"), ("uni ?euro", "unieuro.it"), ("media ?world", "mediaworld.it")))


# Quello che fa una persona, o a cui si va: non sta sullo scaffale di un negozio, anche se dentro c'e' il nome di una cosa che si vende. «Un tecnico per la lavatrice sotto i 100 euro» apriva MediaWorld (30/12/2026).
_SI_FA_FARE = re.compile(r"^\W*(?:(?:un[ao]?|il|lo|la|i|gli|le|dei|delle|degli|qualche|due|tre|brav\w|buon\w{0,2}|ottim\w|dell['’]|l['’])\s*){0,3}(?:cors[oi]|corsi|lezion[ei]|ripetizion[ei]|scuol[ae]|maestr[oaie]|insegnant[ei]|istruttor\w{1,3}|professor\w{1,4}|prof|workshop|seminari\w?|master|stage|concert[oi]|spettacol[oi]|"
                         r"visit[ae]|tour|git[ae]|escursion[ei]|abbonament[oi]|iscrizion[ei]|riparazion[ei]|riparator\w{1,3}|installazion[ei]|installator\w{1,3}|manutenzion[ei]|manutentor\w{1,2}|assistenza|montaggi\w?|montator[ei]|smontaggi\w?|pulizi[ae]|puliment\w{1,2}|smaltiment\w|ritiro|traslo\w{1,3}|preventiv[oi]|"
                         r"tecnic[oi]|idraulic[oi]|elettricist[aei]|meccanic[oi]|falegnam[ei]|fabbr[oi]|murator[ei]|imbianchin[oi]|giardinier[ei]|artigian[oi]|antennist[aei]|caldaist[aei]|frigorist[aei]|person[ae]|qualcuno|ditt[ae]|centr[oi]\s+assistenza)\b(?!\s+(?:in\s+dvd|giocattolo))", _I)
# «Una staffa per la tv», «un copri lavatrice», «il telecomando del condizionatore»: la cosa da comprare e' l'altra.
_E_PER_QUELLO = re.compile(r"\b(?:per|d[ia]|del(?:l[oa])?|dell['’]|dei|delle|con|sotto|sopra|porta|copri|salva|reggi|cavo|filtr[oi]|ricambi\w?|sacch\w+|supporto)\b", _I)


# «Riparare il frigorifero», «far ritirare il materasso vecchio», «spedire una bici»: un lavoro da far fare. «Un cellulare con i tasti grandi», «un tagliere di legno» sono cose (30/12/2026).
_DA_FARE = re.compile(r"^\W*(?:far(?:e|mi|si|ti|lo|la|li|le|ci)?\s+\w{2,16}(?:[aei]re|rre)\b|"
                      r"(?!(?:compr|acquist|regal|prend|trov|cerc|ordin|scegl|avere|ricev|cellular|collar|altar|bicchier|taglier|brac\w?ier|candelier|forzier|panier|cavalier|scolar|solar|militar)\w*)\w{2,16}(?:[aei]re|rre|[aei]rsi)\s+"
                      r"(?:(?:un[ao]?|il|lo|la|i|gli|le|dei|delle|degli|quest[oaie]|mi[oae]|nostr[oaie]|cas[ae]|due|tre)\s|un['’]|l['’]))", _I)
# «Un negozio di scarpe», «un mercatino dell'usato», «una sarta», «un posto dove buttare il frigorifero»: un posto, o una persona. La libreria e la carrozzina si comprano.
_UN_POSTO_DOVE = re.compile(r"^\W*(?:(?:un[ao]?|il|lo|la|i|gli|le|dei|delle|degli|qualche|due|tre|brav\w|buon\w{0,2}|ottim\w|altr\w|dell['’]|l['’]|un['’])\s*){0,3}(?:negozi\w{0,2}|mercatin\w|mercat[oi]|outlet|rivendit\w{1,3}|magazzin\w|concessionari\w{0,2}|"
                            r"post[oi](?!\s+letto)|punt[oi]\s+vendita|parchegg\w{1,2}|sart[aei]|sarto|sartori\w|calzola\w{1,4}|ciclist\w|gommist\w|carrozz(?:ier|eri)\w{1,2}|lavanderi\w|lavasecco|tintori\w|officin\w|isol[ae]\s+ecologic\w{1,2}|ricicleri\w|discaric\w{1,2}|"
                            r"garanzi\w|ferrament\w|parrucchier\w|estetist\w)\b", _I)


def si_fa_fare(cosa) -> bool:
    """«corso di nuoto», «tecnico per la lavatrice», «riparare il frigorifero», «negozio di scarpe»: non sta in vendita in un negozio."""
    cosa = str(cosa or "")[:300]
    return bool(_SI_FA_FARE.match(cosa) or _DA_FARE.match(cosa) or _UN_POSTO_DOVE.match(cosa))


def _un_elettrodomestico(cosa: str) -> bool:
    cosa = fine_sito.senza(cosa)   # «i film su verdolini.tv»: non e' un televisore
    m = _GRANDI.search(cosa)
    return bool(m) and not _E_PER_QUELLO.search(cosa[:m.start()]) and not si_fa_fare(cosa)


def si_compra(cosa) -> bool:
    """«lavatrice da 8 kg», «frullatore», «divano letto»: sta in un negozio. «corso di nuoto», «appartamento», «treno» no."""
    cosa = fine_sito.senza(str(cosa or "")[:300])
    return bool(cosa) and not _NON_SI_COMPRA.search(cosa) and not si_fa_fare(cosa) and bool(_COSE.search(cosa) or _SI_COMPRANO.match(cosa) or _GRANDI.search(cosa) or any(r.search(cosa) for r, nome in _CATEGORIE))


# «Domani prendo il treno da Bologna per Firenze, a che ora parte il primo?»: chiede di quel treno, senza ridirlo.
_DEL_VIAGGIO = re.compile(r"\b(?:a\s{1,3}che\s{1,3}or[ae]|quanto\s{1,3}(?:(?:mi|ci|si)\s{1,3})?(?:cost|vien|verr|spend|mett|vuol|dur)\w{0,6}|(?:che|quali)\s{1,3}orari|(?:il|l['’])\s{0,3}(?:primo|ultimo)|il\s{1,3}(?:meno\s{1,3}caro|pi[uù]\s{1,3}(?:economico|veloce|comodo))|(?:il|un)\s{1,3}biglietto|ce\s{1,3}n['’]\s?[eè])\b", _I)


def _senza_il_perche(v: Voluto) -> Voluto:
    """«Un materasso per l'ernia»: nell'indirizzo del negozio va il materasso."""
    return replace(v, cosa=solo_la_cosa.per_chi_vende(v.cosa) or v.cosa)


# «Cosa danno al cinema stasera a Lecce?», «film stasera Lecce», «orari cinema Lecce»: e' la domanda di «che film danno», detta in un altro modo. Di venti modi l'app ne capiva cinque: negli altri la pagina la doveva aprire l'AI, e se rispondeva
# «guarda sul sito del cinema» non c'era niente che la fermasse (31/12/2026). Qui ogni parola si deve capire: con «in tv», «aprire un cinema», «ho visto un film» non e' piu' quella domanda.
_CHE_DANNO = re.compile(r"\b(?:films?|movies?)\b(?=.{0,80}\b(?:cinema|sal[ae]|stasera|oggi|stanotte|tonight|today|danno|fanno|proiettano|mettono|trasmettono|ci\s+sono|c['’]\s?(?:è|e['’]?)|programma\w*|orari|playing|showing|are\s+on)\b|\s+(?:a|in|at)\s+[A-ZÀ-Ý])"
                        r"|\b(?:stasera|oggi|tonight|today|orari|programmazione)\b.{0,80}\b(?:films?|movies?)\b|\bshowtimes\b|\b(?:playing|showing|on|danno|fanno|proiettano|mettono|trasmettono|c['’]\s?(?:è|e['’]?)|programmazione|programma|orari|spettacoli|cartellone)\b.{0,80}\b(?:cinema|multisala)\b|\b(?:cinema|multisala)\b.{0,80}\b(?:danno|fanno|proiettano|mettono|trasmettono|programmazione|programma|orari|spettacoli|cartellone|stasera|oggi|tonight|today|cosa\s+(?:c['’]\s?(?:è|e['’]?)|ci\s+sono))(?!\w)", _I)
_UN_CINEMA_DETTO = re.compile(r"\b(?i:cinema|multisala|multiplex)\s+(?:[A-ZÀ-Ý][\w'’]+\s?){1,3}")   # «al cinema Massimo»: il suo nome
_PER_CHI_E_COME = frozenset("bambini ragazzi famiglia famiglie piccoli adulti 3d imax 4k horror comici comico commedia commedie animazione cartoni thriller azione fantascienza romantico romantici amore drammatico drammatici storico storici avventura guerra western musicale giallo gialli belli bello nuovi nuovo adatti adatto doppiati funny scary animated cartoons kids children family action comedy comedies romantic "
                             "figlio figlia figli figlie bimbo bimba bimbi bimbe bambino bambina nipote nipoti nipotino nipotina nipotini".split())
_NON_IN_SALA = re.compile(r"\bfilms?\s+su(?:l|llo|lla|i|gli|lle)?\s+(?!\S{2,40}\.\w{2,4}\b)|\bapr\w{1,4}\s+(?:un|il)\s+(?:nuovo\s+)?cinema\b|\bc['’]\s?(?:è|e['’]?)\s+(?:ancora\s+|almeno\s+)?(?:un|il|qualche)\s+(?:\w+\s+)?(?:cinema|multisala|multiplex)\b|\b(?:quant\w|prezz\w|cost\w{1,4})\b.{0,40}\bbigliett", _I)


def dove_li_danno(t: str, posti: set[str]) -> str:
    """La citta' com'e' scritta nella domanda: «a La Spezia», «film stasera Reggio Emilia»."""
    from . import in_che_citta   # qui: si appoggia a questo
    parole = re.findall(r"[^\W\d_]{2,30}", t)
    if posti == {"aquila"}:   # «programmazione cinema L'Aquila oggi»: dava «Aquila», che non e' una provincia
        return "L'Aquila"
    return capisci(t).dove or next((f"{a} {b}" for a, b in zip(parole, parole[1:]) if a[0].isupper() and _zona(f"{a} {b}")), "") or next((p for p in parole if posti and in_che_citta._posti(p) == posti), "")


def che_danno(testo) -> str:
    """La domanda sui film di una citta', detta come le altre regole la sanno leggere: «che film danno a Lecce». "" = vuole altro, o la citta' non c'e' (o sono due)."""
    from . import in_che_citta, programma_film   # qui: si appoggiano a questo
    t = " ".join(str(testo or "").split())
    if not 8 < len(t) <= 140 or not _CHE_DANNO.search(t) or _NON_IN_SALA.search(t) or len(posti := in_che_citta._posti(t)) > 1:
        return ""
    dove = dove_li_danno(t, posti)
    if not dove or posti and in_che_citta._posti(dove) != posti:
        return ""
    altre = programma_film._che_altro(lo_fa_jack._liscio(_UN_CINEMA_DETTO.sub("cinema ", t.replace(dove, " "))), {"parole": frozenset(), "film": {}})
    return "" if set(altre) - _PER_CHI_E_COME - {"films"} else f"che film danno a {dove}"


def da_dove(testo, oggi: datetime.date | None = None) -> str:
    """«Trovami un treno da Bologna a Rimini per domani», senza dire dove: i risultati nel sito dove si cerca di solito, coi filtri gia' messi. "" = non si sa, o manca un pezzo (dove parte, la città)."""
    t = " ".join(str(testo or "").split())
    if (m := _NON_LO_CERCA.search(t[:600])) and ("annuncio" in m[0].lower() or not _LO_CERCA.search(t[:600])):   # «ho comprato la bici, adesso trovami un casco usato» si cerca
        return ""
    if not 8 < len(t) <= 400 or lavoro_pc._CODICE.search(t) or _SI_COSTRUISCE.search(t) or _LO_DICE_LUI.search(t) or _A_RATE.search(t) or _UN_CALCOLO.search(t) and not _LO_CERCA.search(t) or e_un_conto(t):
        return ""
    if (film := che_danno(t)) and not lavoro_pc._INDIRIZZO.search(t):
        return _cinema(replace(capisci(t, oggi), dove=film.removeprefix("che film danno a ")), "")
    f = solo_la_cosa.leggi(testo)
    if not f.chiede:   # «ieri ho perso il treno da Milano a Roma, che rabbia»: racconta, e non si apre niente
        return ""
    detto, t = t, f.tutto
    if e_una_ricerca(t, oggi) and (li := next((x for r, sito in _A_NOME if r.search(t) and (x := diretto(t, sito, oggi))), "")):
        return li
    if lavoro_pc._INDIRIZZO.search(detto) or guida_strade.sito(detto) or not e_una_ricerca(t, oggi):
        return ""
    if due := divisa(testo, oggi):   # prima quella che ha detto prima: l'altra la apre risultati()
        return due[0][2]
    v, cerca = capisci(testo, oggi), lambda regola: solo_la_cosa.e_la_testa(f.chiede, regola)   # «un ristorante vicino all'hotel» non cerca un hotel
    di_quello = bool(v.da and v.dove and _DEL_VIAGGIO.search(f.chiede))
    if cerca(_UN_TRENO) or di_quello and _UN_TRENO.search(t):
        return _treni(v, "") if v.da and v.dove else ""
    if cerca(_UN_VOLO) or di_quello and _UN_VOLO.search(t):
        return _voli(v, "")
    if v.da:
        return ""
    if cerca(_DORMIRE):
        return _booking(v, "")
    if cerca(_IN_VACANZA) or v.notti and _UNA_CASA.search(v.cosa):   # «un appartamento a Rimini per una settimana»
        return _airbnb(v, "")
    if cerca(_UN_SOGGIORNO) and v.dove and not _NON_E_DORMIRE.search(t) and not _UNA_CASA.search(t):
        return _booking(v, "")
    if _UN_LAVORO.search(t):
        return _lavoro(v, "")
    if _UNA_CASA.search(v.cosa or t) and (v.affitto or _VENDITA.search(t) or _AL_MESE.search(t)):   # «sotto i 900 euro al mese» e' un affitto
        return _case(v if v.affitto or _VENDITA.search(t) else replace(v, affitto=True), "")
    if v.usato and v.cosa and not si_fa_fare(v.cosa):   # «un mercatino dell'usato a Lecce» e' un posto
        return _subito(_senza_il_perche(v), "")
    if _AL_CINEMA.search(t):
        return _cinema(v, "")
    if v.cosa and si_fa_fare(v.cosa):
        return ""
    if v.cosa and not v.usato and _un_elettrodomestico(v.cosa) and not _NON_SI_COMPRA.search(t) and (v.massimo and re.search(r"(?i)€|\beuro\b", t) or re.search(r"(?i)\bclasse\s+energetica\b", t)):
        return _MEDIAWORLD(_senza_il_perche(v), "mediaworld.it")
    if v.cosa and not _NON_SU_AMAZON.match(v.cosa) and (v.massimo or v.minimo) and re.search(r"(?i)€|\beuro\b", t) and not _NON_SI_COMPRA.search(t) and not (v.persone and re.match(r"(?i)tavol[oi]\b", v.cosa)) and (_COSE.search(v.cosa) or _GRANDI.search(v.cosa) or not v.dove and _SI_COMPRANO.match(v.cosa) or any(r.search(v.cosa) for r, nome in _CATEGORIE if nome != "auto") or re.search(r"(?i)\b(?:compr|acquist)\w+", t)):
        return _amazon(_senza_il_perche(v), "amazon.it")
    return ""


# «Un treno da Bologna a Roma per venerdì mattina e un hotel vicino alla stazione Termini per due notti»: sono due ricerche, e il posto, i giorni e quanti sono li dice una volta sola (28/12/2026).
_E_ANCHE = re.compile(r"(?:\s{0,3}[,;.+]\s{0,3}|\s{1,3})(?:(?:e|ed|pi[uù]|poi|anche|and|plus|con)\s{1,3}){1,4}(?:(?:poi|anche|trova\w*|cerca\w*|prenota\w*|mi\s{1,3}serve|vorrei|also|find\s{1,3}me|(?:dorm|allogg|pernott|sta)\w*\s{1,3}(?:in|a|da))\s{1,3}){0,4}(?:(?:un|uno|una|il|lo|la|dei|degli|a|an|the)\s{1,3}|l'\s{0,3})?(?:[^\W\d_]+\s{1,3})?$", _I)
_LI_VICINO = re.compile(r"\b(?:vicin[oa]|accanto|di\s{1,3}fronte|nei\s{1,3}pressi|near|close\s{1,3}to)\s{0,3}(?:a(?:l|llo|lla|i|gli|lle)?|all'|di|del|della|dell'|to)?\s{0,3}(?P<che>(?:stazione|aeroporto|porto|fiera|duomo|centro\s{1,3}storico|ospedale|universit[aà]|stadio|metro\w*)(?:\s{1,3}(?:di\s{1,3})?(?!per\b|sotto\b|con\b|da\b|e\b|a\b|il\b|in\b|di\b)[^\W\d_][\w'’]*)?|(?-i:[A-ZÀ-Ý][\w'’]+(?:\s{1,3}(?:di\s{1,3}|del\s{1,3}|della\s{1,3})?[A-ZÀ-Ý][\w'’]+){0,2}))", _I)


def divisa(testo, oggi: datetime.date | None = None) -> tuple[tuple[str, Voluto, str], tuple[str, Voluto, str]] | None:
    """Un viaggio e dove dormire, chiesti insieme: ((il pezzo di frase, che cosa vuole, l'indirizzo dei risultati), lo stesso per l'altra), nell'ordine in cui li ha detti. None = e' una ricerca sola."""
    oggi, t = oggi or oggi_da_lui(), solo_la_cosa.leggi(testo).insieme.replace("’", "'")
    viaggia, dorme = _UN_TRENO.search(t) or _UN_VOLO.search(t), _DORMIRE.search(t) or _IN_VACANZA.search(t)
    if not viaggia or not dorme:
        return None
    taglio = max(viaggia.start(), dorme.start())
    if not (m := _E_ANCHE.search(t[:taglio])) or m.start() < 8:
        return None
    pezzi = [t[:m.start()], re.sub(r"(?i)^(?:(?:e|ed|pi[uù]|poi|anche|and|plus|con)\s{1,3}){1,4}", "", t[m.start():].strip(" ,;.+"))]
    primo, secondo = (capisci(p, oggi) for p in pezzi)
    il_viaggio, il_letto = (primo, secondo) if viaggia.start() < dorme.start() else (secondo, primo)
    treno, frase = bool(_UN_TRENO.search(t)), pezzi[0 if il_viaggio is primo else 1]
    if not il_viaggio.da:   # «un hotel a Roma per venerdì e un treno da Bologna»: dove va l'ha gia' detto
        da, dove = _un_posto_noto(frase, "da|from|partendo da"), _un_posto_noto(frase, "a|ad|per|to|for") or il_letto.dove
        il_viaggio = replace(il_viaggio, da=da, dove=dove, cosa="treno" if treno else "volo")
    if not il_viaggio.da or not il_viaggio.dove:
        return None
    vicino = _LI_VICINO.search(pezzi[1 if il_viaggio is primo or il_letto is secondo else 0])
    dove = il_letto.dove or il_viaggio.dove
    persone, tutti = il_viaggio.persone or il_letto.persone, il_viaggio.giorni or il_letto.giorni
    mese, notti = il_viaggio.mese or il_letto.mese, il_letto.notti
    if il_letto.giorni:
        letto = il_letto.giorni
    elif not tutti:
        letto = ()
    else:
        letto = (tutti[0], tutti[0] + datetime.timedelta(notti)) if notti else tutti
    il_letto = replace(il_letto, cosa=re.sub(r"(?i)\s*\b(?:l[iì]|l[aà])\b.*$", "", il_letto.cosa) or "hotel", dove=f"{vicino['che'].strip()}, {dove}" if vicino and dove.lower() not in vicino["che"].lower() else dove, giorni=letto, mese=None if letto else mese, persone=persone)
    il_viaggio = replace(il_viaggio, giorni=il_viaggio.giorni or tutti[:1], mese=None if tutti else mese, persone=persone, ora=il_viaggio.ora if il_viaggio.ora is not None else _che_ora(pezzi[1 if frase == pezzi[0] else 0]))
    url_viaggio, url_letto = _treni(il_viaggio, "") if treno else _voli(il_viaggio, ""), _booking(il_letto, "") if _DORMIRE.search(t) else _airbnb(il_letto, "")
    if not url_viaggio or not url_letto:
        return None
    a, b = (frase, il_viaggio, url_viaggio), (pezzi[1] if frase == pezzi[0] else pezzi[0], il_letto, url_letto)
    return (a, b) if frase == pezzi[0] else (b, a)


def _la_parte(testo, fai, oggi: datetime.date | None = None) -> Voluto | None:
    """Di due ricerche in una frase, quella che si fa in quel sito."""
    due = divisa(testo, oggi) if fai in (_treni, _voli, _booking, _airbnb) else None
    return next((v for _p, v, _u in due if bool(v.da) == (fai in (_treni, _voli))), None) if due else None


def _google_hotel(v: Voluto, casa: str) -> str:
    return "" if not v.dove else _con("https://www.google.com/travel/search?hl=it&curr=EUR", q=f"hotel a {v.dove}" + (f" {v.giorni[0].day} {_MESI[v.giorni[0].month - 1]} {v.giorni[0].year}" if v.giorni else "") + (f" sotto {v.massimo} euro" if v.massimo else ""))


def _maps_treno(v: Voluto, casa: str) -> str:
    return "" if not (v.da and v.dove) else _con("https://www.google.com/maps/dir/?api=1&hl=it", origin=f"{v.da} stazione", destination=f"{v.dove} stazione", travelmode="transit")


_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_IDEALO, _MEDIAWORLD = _RISULTATI["idealo.it"], _RISULTATI["mediaworld.it"]
# Dove si trova la stessa cosa, quando un sito non fa entrare Jack: dal posto dove si cerca di solito al secondo.
_LO_STESSO = ((frozenset({_booking, _airbnb}), (("google.com", _google_hotel), ("booking.com", _booking))), (frozenset({_treni}), (("google.com", _maps_treno),)), (frozenset({_tre_b, _il_meteo}), (("3bmeteo.com", _tre_b), ("ilmeteo.it", _il_meteo))),
              (frozenset({_cinema}), (("mymovies.it", _cinema), ("comingsoon.it", _cinema))), (frozenset({_case}), (("subito.it", _subito), ("immobiliare.it", _case))), (frozenset({_subito, _vinted}), (("subito.it", _subito), ("vinted.it", _vinted), ("ebay.it", _ebay))),
              (frozenset({_amazon, _ebay, _IDEALO, _MEDIAWORLD, _RISULTATI["unieuro.it"], _RISULTATI["trovaprezzi.it"], _zalando}), (("idealo.it", _IDEALO), ("mediaworld.it", _MEDIAWORLD), ("amazon.it", _amazon))))


def altrove(testo, chiusi, oggi: datetime.date | None = None) -> str:
    """Un sito non fa entrare Jack: la stessa ricerca gia' fatta in un altro che ce l'ha. «chiusi»: quelli che non l'hanno fatto entrare. "" = non si sa dove, e la cerca l'AI."""
    f, chiusi = solo_la_cosa.leggi(che_danno(testo) or testo), {casa(x) for x in chiusi if x}
    t = f.tutto or (solo_la_cosa.senza_nomi(" ".join(str(testo or "").split())[:600]) if cielo._DEL_TEMPO.search(str(testo or "")) else "")
    if not e_una_ricerca(t, oggi):
        return ""
    if due := divisa(testo, oggi):   # di due cose si cerca altrove quella che lui non ha fatto vedere
        t, v, _url = next((p for p in due if casa(p[2]) in chiusi), due[0])
    else:
        v = capisci(t, oggi)
    if _AL_CINEMA.search(t):
        era = _cinema
    elif solo_la_cosa.e_la_testa(t, _UN_TRENO):
        era = _treni
    elif solo_la_cosa.e_la_testa(t, _DORMIRE) or _IN_VACANZA.search(t) or _UN_SOGGIORNO.search(t) and v.dove and not _NON_E_DORMIRE.search(t):
        era = _booking
    elif _UNA_CASA.search(v.cosa) and (v.affitto or _VENDITA.search(t)):
        era = _case
    elif v.usato:
        era = _subito
    else:   # la cosa non dice dove si cerca: lo dice il sito che ha nominato
        era = next((f for nome, f in _RISULTATI.items() for c in chiusi if c == nome or "." not in nome and c.startswith(nome + ".")), None) or (_amazon if v.cosa and (_COSE.search(v.cosa) or v.massimo) else None)
    for nome, fai in next((posti for gruppo, posti in _LO_STESSO if era in gruppo), ()):
        if nome not in chiusi and (fai in _BASTA_IL_POSTO or fai in (_google_hotel, _maps_treno) or v.cosa) and (url := fai(v, nome)):
            return url
    return ""


# «Guidami a disdire», «i miei ordini», «mettere in vendita la bici»: con le parole della richiesta non si cerca niente.
_NON_E_UNA_RICERCA = re.compile(r"\b(?:account|password|profilo|carrello|ordin[ei]\b|(?<!per\s)mi(?:ei|e|o|a)\s+\w+|lista\s+(?:dei\s+)?desideri|abbonament\w*|fattur\w*|\breso\b|rimbors\w*|spedizion\w*|pacc[oh]\w*|recensir\w*|vender\w*|mett\w+\s+in\s+vendita|vendo\b|pubblic\w*|caric(?:are|a|armi)\b|iscri\w*|"
                                r"registr\w*|assistenza|contatt\w*|disd\w*|annull\w*|cancell\w*|elimin\w*|modific\w*|impostazion\w*|notific\w*|acced\w*|login|entrare\s+(?:nel|in)|messagg\w*|rispond\w*|seguir\w*|playlist|lavora\w*\s+con|orari\s+(?:di|del|dei)(?!\s+(?:tren|vol[oi]\b|frecc))|numero\s+(?:di\s+telefono|verde)|"
                                r"my\s+\w+|sign\s+(?:in|up)|cancel|delete|sell|upload|settings|orders?)\b", _I)
_CERCA_QUALCOSA = re.compile(r"\b(?:che\s+film|(?:danno|proiettano)\b.*\bfilm|trov|cerc|ricerc|compr|acquist|prenot|procur|vorrei|voglio|serv(?:e|ono|irebbe)|quanto\s+cost|prezz|offert|ricett|meteo|previsioni|che\s+tempo|tren[oi]\b|vol[oi]\b|hotel|albergh?|consigli|guarda|vedere|mostra|find|search|buy|book|look|busc|compra|cherch|achet|such|kauf|procur)\w*", _I)


_PER_I_SUOI = re.compile(rf"\bper\s{{1,3}}(?:(?:il|la|lo|i|le|gli)\s{{1,3}}|l['’]\s?)?{solo_la_cosa._MIO}\s{{1,3}}(?=(?:\w{{1,16}}\s{{1,3}})?{solo_la_cosa._SUOI}\b)", _I)


def e_una_ricerca(testo, oggi: datetime.date | None = None) -> bool:
    """Vuole trovare qualcosa in quel sito («una bici sotto i 200 euro»), e non fare una cosa sua («i miei ordini», «disdire»)."""
    t = " ".join(str(testo or "").split())[:600]
    t = _PER_I_SUOI.sub("per ", t)   # «un regalo per la mia collega» non e' una cosa sua da cercare
    return bool(t) and not _NON_E_UNA_RICERCA.search(t) and bool(_CERCA_QUALCOSA.search(t) or _prezzi(t)[1])


# ------------------------------------------------------------------ nel lavoro di Jack

def _detto(v: Voluto) -> str:
    """«bici, a Milano, fino a 200 €»: che cosa c'e' in quei risultati."""
    soldi = f"da {v.minimo} a {v.massimo} €" if v.minimo and v.massimo else f"fino a {v.massimo} €" if v.massimo else f"da {v.minimo} € in su" if v.minimo else ""
    giorni = " - ".join(f"{g.day}/{g.month}/{g.year}" for g in v.giorni[:2]) or (f"{_MESI[v.mese.month - 1]} {v.mese.year}" if v.mese else "")
    soldi += " a notte" if soldi and _DORMIRE.search(v.cosa) else " in tutto" if soldi and _in_tutto(v) > 1 else ""
    return ", ".join(x for x in (v.cosa, f"da {v.da}" if v.da else "", f"a {v.dove}" if v.dove else "", giorni, f"{v.notti} notti" if v.notti > 1 else "", f"{v.persone} {'person' if not v.bambini else 'adult'}{('a' if not v.bambini else 'o') if v.persone == 1 else 'e' if not v.bambini else 'i'}" if v.persone else "",
                               (f"{v.bambini} bambin{'o' if v.bambini == 1 else 'i'}" + (f" di {' e '.join(map(str, v.eta))} anni" if v.eta else "")) if v.bambini else "", soldi, "dal meno caro" if v.meno_caro else "") if x)


def gia_filtrati(chiesto, v: Voluto | None = None, url: str = "") -> str:
    v, solo_il_mese, tetto = v or capisci(chiesto), "", ""
    if url and (v.massimo or v.minimo) and str(v.massimo or v.minimo) not in url:   # questo sito il prezzo nell'indirizzo non lo prende: ci sono anche gli altri
        tetto = f"Il prezzo qui non e' filtrato: vanno bene solo quelli {_detto(Voluto(minimo=v.minimo, massimo=v.massimo))}. "
        v = replace(v, minimo=0, massimo=0)
    if v.mese and not v.giorni:
        g = _un_giorno_del_mese(v.mese, oggi_da_lui())
        f = g + datetime.timedelta(v.notti)
        solo_il_mese = f"L'utente ha detto solo il mese: il giorno l'ha messo l'app, {g.day}/{g.month}/{g.year}{f' - {f.day}/{f.month}/{f.year}' if v.notti else ''}, e nella risposta dillo. " + (
            f"Per trovare il giorno che costa meno premi il campo «Partenza»: si apre il calendario, e sotto ogni giorno di {_MESI[g.month - 1]} c'e' il suo prezzo. " if v.da and "/travel/flights" in (url or "/travel/flights") else "")
    if v.settimana and v.giorni:
        solo_il_mese = f"Il giorno preciso l'utente non l'ha detto: l'ha messo l'app, {v.giorni[0].day}/{v.giorni[0].month}/{v.giorni[0].year}, e nella risposta dillo. " if len(v.giorni) < 2 else (
            f"L'utente ha detto solo il mese: quale weekend l'ha messo l'app, {v.giorni[0].day}/{v.giorni[0].month}/{v.giorni[0].year} - {v.giorni[-1].day}/{v.giorni[-1].month}/{v.giorni[-1].year}, e nella risposta dillo. ")
    if v.entro and v.da:
        solo_il_mese += f"Deve essere a {v.dove} per le {v.entro[0]}:{v.entro[1]:02d}: contano solo quelli che arrivano prima, e il primo da proporre e' quello che arriva poco prima; se qui non ce n'e' nessuno guarda le altre soluzioni. "
    if v.bambini and not v.eta:
        solo_il_mese += f"Quanti anni hanno i bambini non l'ha detto: qui i prezzi sono per {v.persone or 2} adulti e {v.bambini} bambin{'o' if v.bambini == 1 else 'i'} di {ANNI} anni, e nella risposta dillo in due parole. "
    elif not v.persone and not v.bambini and (v.da or _DORMIRE.search(v.cosa) or _IN_VACANZA.search(v.cosa) or v.notti or "booking.com" in url):
        solo_il_mese += f"Quante persone sono non l'ha detto: qui i prezzi sono per {1 if v.da else 2}, e nella risposta dillo in due parole. "
    return (f"Questi sono gia' i risultati di: {_detto(v)}. {solo_il_mese}{tetto or "I filtri li ha messi l'app nell'indirizzo: non rimetterli. "}Non rifare la ricerca. Rispondi con quelli piu' adatti, coi nomi, i prezzi e quello che serve per "
            "scegliere; togli quelli che non c'entrano con la richiesta. ")


VOLTE, OGNI = 7, 1.5   # quante volte si guarda se i risultati ci sono, e ogni quanti secondi


async def quando_arriva(leggi) -> tuple[str, bool]:
    """Quello che c'e' scritto quando i risultati ci sono: Trenitalia ci mette qualche secondo, e fino ad allora la pagina e' vuota. (il testo, ha dovuto aspettare)."""
    letto = ""
    for volta in range(VOLTE):
        letto = await leggi()
        testo = str(letto or "").partition("\n")[2]
        if str(letto or "").startswith(("Errore", "FERMATO", "L'utente", "NON ")) or len(testo) >= 600:
            return letto, volta > 0
        await asyncio.sleep(OGNI)
    return letto, True


TUTTO = 24_000   # quanto si legge di una pagina di risultati: gli orari dei film stavano nel secondo pezzo, e Jack diceva che non c'erano (28/12/2026)


async def anche_il_resto(testo: str, leggi, quanto: int = TUTTO) -> tuple[str, str]:
    """Una pagina lunga il computer la da' a pezzi: si prende anche il resto. «leggi(parte)» → (il testo, "" oppure quello che ha detto se l'utente l'ha fermato)."""
    pezzi, parte = [], 1
    while True:
        qui, continua, _ = str(testo or "").partition(f"\n… (parte {parte} di ")
        pezzi.append(qui)
        if not continua or parte >= 6 or sum(map(len, pezzi)) >= quanto:
            break
        parte += 1
        letto = str(await leggi(parte) or "")
        if letto.startswith("FERMATO"):
            return "", letto
        if letto.startswith(("Errore", "NON ", "L'utente")):
            break
        testo = letto.partition("\n")[2]
    tutto = "\n".join(r for p in pezzi for r in p.split("\n") if re.search(r"\w", r))   # senza le righe di soli segni («❯» accanto a ogni provincia)
    return (tutto if len(tutto) <= quanto else tutto[:quanto].rsplit("\n", 1)[0] + "\n… (ce n'e' ancora: pc_browser_leggi con «cerca» e la parola)"), ""


_LE_ORE = re.compile(r"\s*\d{1,2}[:.]\d{2}(?:\s+\d{1,2}[:.]\d{2})*\s*")
_IN_LINGUA = re.compile(r"(?i)^\W*(?:versione (?:originale|inglese|3d|imax)|v\.? ?o\.?\b|lingua originale|in (?:3d|imax)|3d\b|imax\b|dolby|screenx|4dx)")
_NON_E_UNA_SALA = re.compile(r"(?i)^\W*+(?:vai a|acquista|guardalo|ritira|scopri|ospiti\b|prezzo|prenota|biglietti|chiudi$|atmos$|tel\W{0,3}\+?\d|[\d\s/.+-]{6,}$)")
_BIGLIETTI_DA = re.compile(r"(?i)^\W*acquista da\W{0,3}(\d{1,3}(?:,\d{2})?)\s?€?$")
BIGLIETTI = re.compile(r" \(biglietti (?:scontati )?da [\d,]+ €\)")
_GENERI = re.compile(r"\b(?:Commedia|Drammatico|Azione|Avventura|Animazione|Fantascienza|Thriller|Horror|Documentario|Fantasy|Biografico|Storico|Musicale|Sentimentale|Western|Giallo|Guerra|Noir|Politico|Grottesco|Family|Sportivo)\b")
_ALTRI_CINEMA = re.compile(r"(?i)^\W*(?:altri cinema(?:\s+keyboard_arrow_down)?|keyboard_arrow_down)\W*$")
_FINE_CINEMA = re.compile(r"(?i)^\W*(?:in provincia|anche a\b|recensione\b|cerca\b|guarda il trailer)")


def film_in_sala(testo, quanti: int = 12) -> str:
    """La pagina dei cinema di una citta' in righe corte: «SALUTE! (Commedia, 97 minuti): CINEMA EUROPA 15:30 17:30; …». Com'e' scritta sono quarantamila caratteri di recensioni, e gli orari di tutti i film
    non ci stavano (28/12/2026). "" = non e' scritta cosi', o quel giorno non c'e' niente. quanti: al massimo, i cinema di ogni film."""
    fuori = []
    for blocco in re.split(r"(?i)\n\W*guarda il trailer\W*\n", "\n" + str(testo or ""))[1:]:
        righe = [x for r in blocco.split("\n") if (x := " ".join(r.split())) and re.search(r"\w", x)]
        voto = next((i for i, r in enumerate(righe[:6]) if re.search(r"(?i)\b(?:consigliato|assolutamente)\b", r)), -1)
        titolo = next((r for r in righe[voto + 1:voto + 5] if r == r.upper() and re.search(r"[^\W\d_]", r) and not re.match(r"MYMO|CRITICA|PUBBLICO", r)), "")
        oggi = next((i for i, r in enumerate(righe) if re.match(r"(?i)oggi a(?:l cinema|\b)", r)), -1)
        if not titolo or oggi < 0:
            continue
        sale, nome, ore, costa, altri = [], [], [], "", -1
        for r in [*righe[oggi + 1:], ""]:
            if _LE_ORE.fullmatch(r or "-"):
                ore.append(r)
                continue
            if _IN_LINGUA.match(r):   # «Versione 3D:Versione originale con sottotitoli:»: conta l'ultima
                ore.append(f"({r.strip(' :').rpartition(':')[2].strip().lower()}:")
                continue
            if ore:
                dette = " ".join(ore) + (")" if any(o.startswith("(") for o in ore) else "")
                sale.append(f"{', '.join(nome[:2])}{costa if costa[-1:] == ')' else ''} {dette}".strip())
                nome, ore, costa = [], [], ""
            if _ALTRI_CINEMA.match(r):   # nel browser gli altri si aprono con quel pulsante; letta dal server, la pagina li ha gia' sotto: a Roma si leggevano 96 spettacoli su 509 (31/12/2026)
                nome, altri = [], len(sale)
                continue
            if not r or _FINE_CINEMA.match(r):
                break
            if da := _BIGLIETTI_DA.match(r):
                costa = f" (biglietti {costa}da {da[1]} €)"
            elif not _NON_E_UNA_SALA.match(r):
                nome.append(r[:60])
            elif "scontato" in r.lower():
                costa = "scontati "
        unite = "\n".join(righe)
        durata = re.search(r"(?i)(?:\.\s|\n)durata (\d{2,3}) min", unite)   # letta dal server, la pagina ha il punto in una riga da solo: genere e durata non c'erano mai (30/12/2026)
        cose = ", ".join([*dict.fromkeys(_GENERI.findall(unite[max(0, durata.start() - 120):durata.start()].rpartition(".")[2])), f"{durata[1]} minuti"]) if durata else ""
        if sale:
            fuori.append(f"{titolo[:90]}{f' ({cose})' if cose else ''}: {'; '.join(sale[:quanti])}" + ("; e in altri cinema" if len(sale) > quanti or altri == len(sale) else ""))
    righe = "\n".join(dict.fromkeys(fuori))
    return BIGLIETTI.sub("", righe) if "\n" in righe else righe   # i prezzi solo nella pagina di un film solo: accanto a ogni cinema di quindici film sarebbero mezza pagina


_CATENE = re.compile(r"\b(?:uci|the ?space|cinelandia|cineplex|giometti|notorious|cinecity|multiplex|movieplanet|arcadia|star ?plex)", _I)


_DELLA_PROVINCIA = re.compile(r"^(?:citt[aà]\s+metropolitana|provincia(?:\s+autonoma)?|libero\s+consorzio\s+comunale|metropolitan\s+city|province)\s+(?:di|della|del|dell'|d'|of)\s*", _I)


async def _provincia(paese: str) -> str:
    """«Casalecchio di Reno» -> «bologna», dal servizio che Jack usa gia' per il meteo: sui siti dei cinema un paese sta dentro alla sua provincia. "" = non si sa."""
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            trovati = (await c.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": paese[:60], "count": 3, "language": "it", "countryCode": "IT"})).json().get("results") or []
    except (httpx.HTTPError, ValueError, AttributeError):
        return ""
    lui = next((p for p in trovati if _trattini(str(p.get("name"))) == _trattini(paese)), {})
    return _di_mymovies(_DELLA_PROVINCIA.sub("", str(lui.get("admin2") or "")))


# MYmovies, dieci minuti dopo mezzanotte: del giorno nuovo i film non li aveva ancora messi, e un'AI vera ha girato a vuoto un minuto e mezzo (31/12/2026).
FINO_A_CHE_ORA = 8
_NIENTE_IN_SALA = re.compile(r"(?i)\bnon (?:sono presenti|ci sono) film in programmazione\b")


async def _i_film(dritto: str, testo: str, usa, a: dict, mano, chiesto="") -> tuple[str, str]:
    """(il testo da dare all'AI, l'indirizzo da dove viene) per i cinema di una citta': se in citta' non c'e' niente, o non c'e' il cinema che ha detto lui, quelli della provincia."""
    in_citta, sua = film_in_sala(testo), next((re.sub(r"\W", "", m[0]).lower() for m in _CATENE.finditer(str(chiesto or ""))), "")
    if in_citta and (not sua or sua in re.sub(r"[^a-z]", "", in_citta.lower())):
        return in_citta, dritto
    if "mymovies.it/cinema/" not in dritto or "/provincia/" in dritto:
        return testo, dritto
    intorno = "/".join(dritto.split("/")[:5]) + "/provincia/"
    aperto = await usa("pc_browser_apri", {**a, "url": intorno, "cosa": intorno, "spiegazione": "Guardo anche i cinema qui intorno"})
    if aperto.startswith("FERMATO"):
        return aperto, ""
    letto = (await quando_arriva(lambda: usa("pc_browser_leggi", {"mano": mano})))[0]
    if letto.startswith("FERMATO"):
        return letto, ""
    altro, fermato = await anche_il_resto(letto.partition("\n")[2], lambda parte: usa("pc_browser_leggi", {"mano": mano, "parte": parte}), 60_000)
    film = "" if fermato else film_in_sala(altro)
    if in_citta and (not film or sua not in re.sub(r"[^a-z]", "", film.lower())):   # nemmeno li': restano quelli della citta'
        film, intorno = in_citta, dritto
    return (fermato, "") if fermato else (film, intorno) if film else (testo, dritto)


def _lo_dice(stato: dict, chiuso: str, aperto: str) -> str:
    """Che cosa scrivere all'utente quando si e' cambiato sito: se quel sito l'aveva detto lui lo deve sapere, se no basta da dove viene."""
    nome = chiuso.split(".")[0]
    if len(nome) > 2 and re.sub(r"[\W_]", "", nome) in re.sub(r"[\W_]", "", pc_pagina.senza_accenti(estranei.intera(stato) or "").lower()):
        stato["cambiato_sito"] = (chiuso, aperto)
        return f"{chiuso} non fa entrare Jack, e la stessa ricerca l'app l'ha fatta su {aperto}: all'utente lo dice gia' l'app, sotto la risposta. Tu da' solo i risultati. "
    return f"I risultati vengono da {aperto}: nella risposta di' solo questo, senza parlare di altri siti provati. "


def dillo(stato: dict, risposta):
    """In fondo alla risposta: il sito che aveva detto lui non ha fatto entrare Jack, e da dove vengono i risultati. Lasciato da scrivere all'AI, un'AI vera l'ha scritto venti volte di seguito (28/12/2026)."""
    if not isinstance(risposta, str) or not risposta.strip() or not (due := stato.get("cambiato_sito")) or str(due[1]) not in str(stato.get("browser_dove") or ""):
        return risposta
    chiuso, aperto = due
    piatta, nomi = re.sub(r"[\W_]", "", risposta.lower()), [re.sub(r"[\W_]", "", c.split(".")[0]) for c in due]
    if all(n in piatta for n in nomi) and _L_HA_DETTO.search(risposta):   # l'ha gia' detto con parole sue
        return risposta
    testo, separa, dopo = risposta.partition("\n```")
    return f"{testo.rstrip()}\n\n«{chiuso}» non mi ha fatto entrare, quindi ho guardato su «{aperto}».{chr(10) if separa else ''}{separa}{dopo}"


_L_HA_DETTO = re.compile(r"\bnon (?:mi |ci |si )?(?:ha |hanno )?(?:fatto entrare|fa entrare|lascia\w* entrare|apre|carica|funziona|risponde|(?:sono |e )?(?:riuscit|raggiungibil|accessibil)\w*|posso (?:aprir|acceder|entrar)\w*)|\bblocc\w+|\bblock\w*|\bbloque\w*|\bblockier\w*", _I)


async def altrove_subito(stato: dict, chiuso: str, mano, usa) -> str:
    """Il sito che Jack stava usando non lo fa entrare, e si sa dov'e' la stessa ricerca (lo_fa_jack.muro l'ha messa in «dritto_pronto»): si apre e si legge adesso. "" = non si e' potuto."""
    if not (altro := stato.get("dritto_pronto")):
        return ""
    return await risultati(stato, {"url": altro, "mano": mano or 1, "spiegazione": "Cerco la stessa cosa in un altro sito"}, usa, chiuso)


def _lo_stesso(uno, due) -> bool:
    return str(uno or "").rstrip("/").lower() == str(due or "").rstrip("/").lower()


async def risultati(stato: dict, a: dict, usa, da: str = "") -> str:
    """Jack sta per aprire la pagina iniziale di un sito che sa cercare: si aprono subito i risultati di quello che ha chiesto l'utente, e si leggono. "" = si apre com'era. «usa(nome, argomenti)»: il browser di Jack. da: il sito che non l'ha fatto entrare."""
    chiesto, url = cosa_cerca(stato), str(a.get("url") or a.get("cosa") or "")
    gia, pronta = stato.setdefault("diretti", []), stato.pop("dritto_pronto", "")
    dritto = url if pronta and _lo_stesso(url, pronta) else diretto(chiesto, url)
    if not dritto or casa(dritto) in gia:
        return ""
    if "mymovies.it/cinema/" in dritto and (paese := capisci(chiesto).dove) and not _zona(paese) and (provincia := await _provincia(paese)) and f"/{provincia}/" not in dritto:
        dritto = dritto.replace("/cinema/", f"/cinema/{provincia}/", 1)   # «a Imola»: i suoi cinema stanno sotto a Bologna
    gia.append(casa(dritto))
    mano = a.get("mano") or 1
    stato["dritto_aperto"] = dritto
    due = divisa(chiesto) or ()
    pezzo = next((p for p in due if casa(p[2]) == casa(dritto)), None)
    quanto = TUTTO * 2 // 3 if pezzo else TUTTO
    aperto = await usa("pc_browser_apri", {**a, "url": dritto, "cosa": dritto, "spiegazione": a.get("spiegazione") or "Apro i risultati"})
    altro, chiuso = "", _lo_dice(stato, da, casa(dritto)) if da else ""
    if not aperto.startswith("FERMATO") and _non_fa_entrare(aperto) and lo_fa_jack._cerca_e_basta(stato):
        altro = altrove(chiesto, [*lo_fa_jack._muri(stato), *gia])
    if altro and casa(altro) not in gia:
        gia.append(casa(altro))
        stato.setdefault("muri", []).append(casa(dritto))
        stato["dritto_aperto"] = altro
        aperto = await usa("pc_browser_apri", {**a, "url": altro, "cosa": altro, "spiegazione": "Cerco la stessa cosa in un altro sito"})
        chiuso = _lo_dice(stato, da or casa(dritto), casa(altro))
        dritto = altro
    if aperto.startswith("FERMATO") or lo_fa_jack.non_entra(aperto):
        return aperto
    if aperto.startswith(("Errore", "NON ", "L'utente")) or _PAGINA_PERSA.search(aperto[:500]):   # quell'indirizzo non va piu': si parte dalla pagina iniziale
        porta = "https://" + dritto.split("/")[2] + "/"
        return await usa("pc_browser_apri", {**a, "url": porta, "cosa": porta}) if pronta else ""
    letto, ha_aspettato = await quando_arriva(lambda: usa("pc_browser_leggi", {"mano": mano}))
    testa, _, testo = letto.partition("\n")
    if letto.startswith("FERMATO"):
        return letto
    if ha_aspettato:   # l'elenco di prima era quello di una pagina ancora vuota
        aperto = await usa("pc_browser_elementi", {"mano": mano})
    if "/travel/flights" in dritto and not _UN_PREZZO.search(testo) and not letto.startswith("Errore"):   # Google a volte apre il modulo dei voli vuoto
        nuovo = await _riempi_i_voli(pezzo[1] if pezzo else capisci(chiesto), usa, mano)
        if nuovo.startswith("FERMATO"):
            return nuovo
        if nuovo:
            letto, aperto = nuovo, await usa("pc_browser_elementi", {"mano": mano})
            testa, _, testo = letto.partition("\n")
    if letto.startswith("Errore") or len(testo) < 200 or "/travel/flights" in dritto and not _UN_PREZZO.search(testo):   # quelli non sono risultati
        return aperto
    if _NIENTE_TROVATO.search(testo[:6000]) and len(testo) < 9000 and not _UN_PREZZO.search(testo):
        v = pezzo[1] if pezzo else capisci(chiesto)
        corta = " ".join(v.cosa.split()[:2]) or v.dove
        return (f"{testa}\n(Con le parole «{v.cosa or v.dove}» questo sito non trova niente. Non fermarti qui: cerca con meno parole («{corta}») nella casella di ricerca del sito, con pc_browser_scrivi e invio; se non ce n'e' una, cerca la stessa cosa altrove.)\n"
                f"CHE COSA C'E' SCRITTO:\n{testo[:2500]}\n\nQUELLO CHE SI PUO' PREMERE:\n" + aperto.partition("\n")[2][:3500].rsplit("\n", 1)[0])
    al_cinema = "mymovies.it/cinema/" in dritto
    testo, fermato = await anche_il_resto(testo, lambda parte: usa("pc_browser_leggi", {"mano": mano, "parte": parte}), 60_000 if al_cinema else quanto)
    if fermato:
        return fermato
    if al_cinema:
        in_citta = film_in_sala(testo)
        perche = "In citta' quel cinema non c'e': questi sono quelli della provincia." if in_citta else "In citta' oggi questo sito non ha niente: questi sono i cinema della provincia."
        testo, da_dove_viene = await _i_film(dritto, testo, usa, a, mano, chiesto)
        if not da_dove_viene:
            return testo
        a_meta = (not in_citta or (ADESSO.get() or datetime.datetime.now()).hour < FINO_A_CHE_ORA) and bool(_zona(che_danno(chiesto).removeprefix("che film danno a ") or capisci(chiesto).dove))   # a Bari, alle due di notte: «in citta' non danno niente», e i cinema aperti erano sette (31/12/2026)
        if (a_meta or _NIENTE_IN_SALA.search(testo) and not film_in_sala(testo)) and lo_fa_jack._cerca_e_basta(stato) and (altro := altrove(chiesto, [*lo_fa_jack._muri(stato), *gia])) and casa(altro) not in gia:
            stato["cerca_altrove"] = ("pc_browser_apri", {"url": altro, "mano": mano, "spiegazione": "Guardo anche su un altro sito"})   # lo fa l'app al prossimo passo (al_posto_suo.subito)
        testa, testo = testa.replace(dritto, da_dove_viene) + (f"\n({perche})" if da_dove_viene != dritto else ""), testo[:TUTTO]
    uno = (f"{testa}\n({chiuso}{gia_filtrati(chiesto, pezzo and pezzo[1], dritto)}Se qui c'e' la risposta dalla adesso; se no vai avanti da qui.)\nCHE COSA C'E' SCRITTO:\n{testo}\n\nQUELLO CHE SI PUO' PREMERE:\n" + aperto.partition("\n")[2][:3500].rsplit("\n", 1)[0])
    altra = next((p for p in due if p is not pezzo and casa(p[2]) not in gia), None) if pezzo and not da else None
    if not altra:
        return uno
    stato["dritto_pronto"], sua = altra[2], int(mano) + 1 if str(mano).isdigit() else 2
    letta = await risultati(stato, {**{k: x for k, x in a.items() if k == "pc"}, "url": altra[2], "mano": sua, **({"spiegazione": "Cerco anche il viaggio"} if altra[1].da else {"spiegazione": "Cerco anche dove dormire"})}, usa)
    if letta.startswith("FERMATO"):
        return letta
    if not letta or letta.startswith(("Errore", "NON ", "L'utente")):
        return f"{uno}\n\n(L'utente ha chiesto anche un'altra cosa: «{altra[0]}». Quella pagina non si e' aperta: cercala adesso tu, con mano {sua}, prima di rispondere.)"
    return f"L'UTENTE HA CHIESTO DUE COSE, E QUI SOTTO CI SONO TUTTE E DUE: rispondi con tutte e due.\n\n=== 1. {pezzo[0]}\n{uno}\n\n=== 2. {altra[0]}\n{letta}"


_UN_PREZZO = re.compile(r"\d\s?€|€\s?\d")
_NIENTE_TROVATO = re.compile(r"(?im)^\W{0,6}(?:0|zero|ness\w{2,3}|no)\s(?:risultat[oi]|ricett[ae]|prodott[oi]|annunci[o]?|articol[oi]|element[oi]|results?|items|products|recipes)\b|\bnon (?:sono stat[ei] trovat[ei]|(?:abbiamo|ho|è stato|sono stati) trovat[oi]) (?:ness|alcun|risultat|ricett|prodott)\w*|\bnon ha prodotto (?:alcun )?risultat[oi]|\bno results (?:found|for)\b")


async def _riempi_i_voli(v: Voluto, usa, mano) -> str:
    """Il modulo di Google Voli col giorno gia' scritto e i posti vuoti: si scrive da dove e verso dove, e si preme «Cerca». Quello che si legge dopo, o "" se i prezzi non ci sono nemmeno cosi'."""
    if not v.da or not v.dove:
        return ""
    for casella, posto in (("Da dove vuoi partire?", v.da), ("Dove vuoi andare?", v.dove)):
        scritto = await usa("pc_browser_scrivi", {"mano": mano, "nome": casella, "testo": posto, "invio": True, "sostituisci": True, "spiegazione": f"Scrivo «{posto}»"})
        if scritto.startswith("FERMATO"):
            return scritto
        if scritto.startswith(("Errore", "NON ", "L'utente")):
            return ""
    premuto = await usa("pc_browser_clicca", {"mano": mano, "nome": "Cerca", "spiegazione": "Cerco i voli"})
    if premuto.startswith(("FERMATO", "Errore", "NON ", "L'utente")):
        return premuto if premuto.startswith("FERMATO") else ""
    letto = ""
    for volta in range(VOLTE):
        if volta:
            await asyncio.sleep(OGNI)
        letto = await usa("pc_browser_leggi", {"mano": mano})
        if letto.startswith("FERMATO") or _UN_PREZZO.search(letto):
            return letto
    return ""


def _non_fa_entrare(aperto: str) -> bool:
    """Bloccato, o una pagina d'errore al posto dei risultati («Ci dispiace», 503): provare un altro indirizzo dello stesso sito non serve."""
    return bool(lo_fa_jack.non_entra(aperto) or _PAGINA_PERSA.search(aperto[:500]) and not re.search(r"\(4(?:04|10)\b|\b404\b", aperto[:500]))


_PAGINA_PERSA = re.compile(r"(?i)«[^»]*\b(?:404|not found|pagina non trovata|non esiste|page not found|errore|ci dispiace)\b[^»]*»|il sito risponde con un errore")
_MOTORI = re.compile(r"(?i)^(?:www\.)?(?:google|bing|duckduckgo|yahoo|ecosia|startpage)\.")


_CHE_CERCA = re.compile(r"(?i)[?&#](?:q|query|p|text|search)=([^&#]*)")


def nel_motore(stato: dict, nome: str, a: dict) -> tuple[str, Callable[[str], dict]]:
    """Quello che il browser di Jack sta per mandare a un motore di ricerca, e come si cambia: una frase al posto dell'indirizzo, «google.com/search?q=…», la casella di Google. ("", …) = non ne manda."""
    if nome == "pc_browser_apri":
        dove = str(a.get("url") or a.get("cosa") or "").strip()
        if not solo_la_cosa.e_un_indirizzo(dove):
            return dove, lambda x: {**a, "url": x, **({"cosa": x} if "cosa" in a else {})}
        m = _CHE_CERCA.search(dove) if _MOTORI.match(re.sub(r"(?i)^https?://", "", dove)) else None
        return (unquote_plus(m[1]), lambda x: {**a, "url": f"{dove[:m.start(1)]}{quote_plus(x)}{dove[m.end(1):]}"}) if m else ("", lambda x: a)
    if nome != "pc_browser_scrivi" or a.get("file") or not parole_pc.di_ricerca(a.get("nome")) or not _MOTORI.match(str((stato.get("browser_dove") or {}).get(str(a.get("mano") or 1)) or "")):
        return "", lambda x: a
    return str(a.get("testo") or "").strip(), lambda x: {**a, "testo": x}


def da_scrivere(stato: dict, nome: str, a: dict) -> dict:
    """Nella casella di ricerca di un sito va la cosa, non tutta la frase: «bici usata a Milano sotto i 200 euro» non trova niente. In un motore di ricerca invece la frase aiuta."""
    testo = str(a.get("testo") or "")
    dove = str((stato.get("browser_dove") or {}).get(str(a.get("mano") or 1)) or "")
    if nome != "pc_browser_scrivi" or a.get("file") or not parole_pc.di_ricerca(a.get("nome")) or _MOTORI.match(dove):
        return a
    if len(testo.split()) < 4:
        solo = solo_la_cosa.per_il_motore(testo, cosa_cerca(stato)) if any(casa(dove) == s or "." not in s and casa(dove).startswith(s + ".") for s in _RISULTATI) else testo   # «bici Marco Verdolini», in un negozio: per chi e' non lo deve sapere
        return {**a, "testo": solo} if solo and solo != testo else a
    if re.search(rf"[«\"“]\s*{re.escape(testo.strip())}\s*[»\"”]", estranei.intera(stato)):   # l'ha detta fra virgolette: si cerca proprio quella
        return a
    corto = parole(testo)
    return {**a, "testo": corto} if corto and corto != testo else a


def con_la_nota(chiesti: dict, scritti: dict, esito: str) -> str:
    """Quello che si e' scritto davvero, e che cosa resta da filtrare."""
    if scritti is chiesti or not isinstance(esito, str) or esito.startswith(("Errore", "NON ", "FERMATO", "L'utente")):
        return esito
    v = capisci(chiesti.get("testo"))
    resta = _detto(replace(v, cosa="", dove=v.dove if v.dove and v.dove.lower() not in str(scritti["testo"]).lower() else ""))
    return f"(Ho scritto solo «{scritti['testo']}»: con tutta la frase una ricerca non trova niente.{f' Adesso, nei risultati, restano da mettere coi filtri: {resta}.' if resta else ''})\n{esito}"


# ---- la richiesta dopo: «dopo le 8, una persona sola», sotto ai treni appena trovati
_GRAZIE = re.compile(r"\W{0,9}(?:(?:ok(?:ay)?|va bene|perfetto|ottimo|bene|no|s[iì]|grande|bravo)\W{1,9}){0,2}(?:grazie(?:\s{1,3}(?:mille|tante|jack|ciao|cos[iì]|lo stesso))*|ciao|a posto(?: cos[iì])?|basta(?: cos[iì])?|va bene(?: cos[iì])?|perfetto|ottimo|ok(?:ay)?|no|niente|"
                     r"thanks?(?: you)?(?: so much)?|gracias|merci|danke|obrigad[oa])\W{0,20}", _I)
_ALTRO_LAVORO = re.compile(r"\b(?:scriv\w+|mand\w+|invi[ao]\w*|cre[ao]\w*|prepar\w+|disegn\w+|spieg\w+|traduc\w+|calcol\w+|ricord\w+|riassum\w+|cancell\w+|elimin\w+|install\w+|scaric\w+|salv\w+|copi[ao]\w*|spost\w+|chiud\w+|stamp\w+|musica|tabell\w+|file|excel|word|"
                           r"pdf|document\w+|e?-?mail|messaggi\w*|whatsapp|promemoria|calendario|perch[eé]|come mai|chi (?:sei|è))\b", _I)
_SI_E_BASTA = re.compile(r"\W{0,9}(?:s[iì]|certo|ok(?:ay)?|va bene|vai|procedi|fallo|continua|yes|sure|(?:cerca|trova)(?:mel|cel|l)[oaie])(?:\W{1,9}(?:grazie|dai|pure|procedi|vai|fallo|certo|tu|per favore|(?:cerca|trova)(?:mel|cel|l)[oaie])){0,6}\W{0,9}", _I)
_DA_FARE_LI = re.compile(r"\b(?:apr|guard|cerc|proced|prenot|acquist|compr|legg|controll|ved|mostr|continu|filtr|confront)\w*", _I)
_TORNA_ANCHE = re.compile(r"\b(?:torn\w+|ritorn\w+|fino a[li]?)\b", _I)
_ALTRO_TEMA = re.compile(r"\b(?:dist(?:a|ano|anza|anze)|quanti (?:km|chilometri)|che tempo|meteo|prevision\w+|piov\w+|temperatur\w+|dove (?:si )?mangi\w+|ricett\w+|notizi\w+|cos['’]?\s?[eè]|cosa (?:signific\w+|vuol dire|vedere|fare|visitare)|come (?:si|faccio|posso|stai|va|funziona)|raccont\w+|consigli su|what's|how (?:do|to)|weather)\b", _I)
# «Senza limite di prezzo», «va bene anche 150 euro», «e il ritorno per domenica?», «anzi dopo le 10»: ognuna prende il posto di quello che aveva detto prima.
_SENZA_TETTO = re.compile(r"\b(?:senza\s+(?:un\s+|nessun\s+)?(?:limit\w+|tett\w+|massimo)(?:\s+(?:di|al|sul|per\s+il)\s+(?:prezzo|spesa|budget|costo|soldi))?|(?:a\s+)?(?:qualsiasi|qualunque)\s+(?:prezzo|cifra)|"
                          r"(?:il\s+)?(?:prezzo|costo|budget)\s+(?:non\s+(?:[eè]'?\s+(?:un\s+problema|importante)|importa|conta|m'\s?importa|mi\s+interessa)|qualsiasi|libero)|non\s+(?:importa|conta|mi\s+interessa)\s+(?:il\s+)?(?:prezzo|costo))\b", _I)
_SOLO_SOLDI = re.compile(rf"\A\W*(?:(?:mi|ci|va(?:nno)?|bene|anche|pure|fino|facciamo|sui|a|al|ai|con|un|posso|possiamo|spendere|arrivare|spendo|arrivo|direi|diciamo|ho|budget|di|max|massimo|o|magari|allora|no|ok|s[iì])\s+){{0,7}}€?\s?{_CIFRA.format('max')}\s?(?:€|euro\b)\W*\Z", _I)
_ANCHE_A = re.compile(rf"\A\W*(?:(?:no|ok|s[iì]|mi|ci|va(?:nno)?|bene|anche|pure|allora|magari|facciamo|diciamo|posso|possiamo|direi|o)\s+){{0,5}}(?:fino\s+a(?:i)?|(?<=anche\s)(?:a|ai)|(?<=pure\s)(?:a|ai)|arrivare\s+a(?:i)?|spendere(?:\s+(?:fino\s+a(?:i)?|anche))?|budget(?:\s+(?:di|a))?|massimo|max)\s+{_CIFRA.format('max')}\W*\Z", _I)
_IL_RITORNO = re.compile(r"\A\W*(?:(?:e|ed|anche|poi|invece|ok|bene|per|al|il|del)\s+){0,4}ritorno\b", _I)
_LE_ORE_DETTE = re.compile(r"\b(?:(?:dopo|verso|entro|tra|fra|per|e|oltre)\s{1,3}(?:le\b|l')|d?al(?:le\b|l')|prima\s{1,3}del(?:le\b|l'))\s{0,3}(?:\d{1,2}(?:[:.]\d{2})?|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici)\b"
                           r"(?:\s{1,3}e\s{1,3}(?:mezz[ao]|un\s{1,3}quarto)\b)?(?!\s{0,3}(?:€|euro\b|%|person|nott|giorn))", _I)
_CONGIUNGE = re.compile(r"[?!]+|\b(?:ma|anzi|invece|piuttosto|magari|allora|quindi|per[oò]|insomma|ok(?:ay)?|va bene|perfetto|ottimo|facciamo|preferi\w+|vorre\w+|vogli\w+|meglio(?= (?:sotto|entro|per|a|ad|il|la|dal|dopo|prima|di|in|se|con|senza)\b))\b", _I)
# «Anzi il 12», «per il 14», «dal 10 al 12»: il mese e' quello di cui si stava parlando.
_GIORNO_NUDO = re.compile(r"\b(?:(?:anzi|meglio|invece|oppure|parto|partiamo|partenza|partendo|arrivo|arriviamo|arrivando|e se)\s+(?:il\s+|l['’]\s*)|per\s+(?:il\s+|l['’]\s*)|dal\s+|al\s+|dall['’]\s*|all['’]\s*|e il\s+|on the\s+)(?P<n>\d{1,2})\b"
                          r"(?!\s*(?:[:.,/%]\d|°|€|euro|nott|giorn|person|adult|ospit|or[ae]\b|ann|mes|min|stell|post|pian|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))|\A\W*(?:il|l['’])\s*(?P<solo>1[1-9]|2\d|3[01])\W*\Z", _I)
_DAL_AL_NUDO = re.compile(r"\b(?:dal(?:l')?|from|tra il|fra il)\s*\d{1,2}\s+(?:al(?:l')?|to|e il)\s*(?P<n>\d{1,2})\b(?!\s+[^\W\d_]{3,}|\s*(?:[:.,/%]\d|€))", _I)
_UNA_PAROLA = re.compile(r"[^\W\d_]{4,}")
# Le parole di chi continua la ricerca di prima. Una che non e' qui, ne' in quello che si e' gia' detto, ne' cambia i risultati («e il ristorante?»), parla d'altro.
_DEL_SEGUITO = frozenset("""questo questa questi queste quello quella quelli quelle quel primo prima secondo seconda terzo terza quarto quarta quinto quinta ultimo ultima altro altra altri altre solo sola soli solamente soltanto anche ancora meno piu caro cara cari care
economico economica economici economiche costoso costosa costosi veloce veloci rapido rapida diretto diretta diretti cambio cambi senza sotto sopra entro oltre circa massimo minimo almeno fino dopo tardi presto sera mattina mattino pomeriggio notte notti giorno giorni settimana mese
andata ritorno torno torniamo tornare parto partiamo partenza partire partono parte arrivo arriva arrivano arrivare arriviamo persona persone adulto adulti bambino bambini bambina bambine ragazzi neonato singola doppia matrimoniale camera camere stanza letto letti vicino vicina lontano centro stazione aeroporto
mare spiaggia piscina colazione parcheggio cucina bagno privato animali cane gatto terrazza balcone giardino aria condizionata wifi stelle vista usato usata usati usate nuovo nuova nuovi nuove rosso rossa nero nera bianco bianca blu verde grande piccolo piccola grandi piccoli taglia misura marca modello colore uomo donna elettrica elettrico
invece anzi meglio oppure magari allora quindi pero insomma preferisco preferirei vorrei voglio vorremmo vogliamo puoi potresti riesci trovare trova trovami trovamene trovane cerca cercami cercane guarda guardami guardane vedi vediamo vedere mostra mostrami fammi fanne dimmi dimmene dammi controlla
prenota prenotami prenotalo prenotala prenotiamo prenderei prendi prendo prendiamo prendere compra compralo comprami scegli scelgo scelta apri aprimi aprilo aprila proseguo procedi vado andiamo andare bene okay quanto quanta quanti quante costa costano costerebbe viene vengono dura durano durata impiega minuti orario orari prezzo prezzi quale quali dove quando
sono siamo saremo saremmo siete viaggio viaggiamo treno treni volo voli hotel albergo alberghi casa case appartamento film cinema sala sale spettacolo spettacoli annuncio annunci offerta offerte link sito pagina biglietto biglietti posto posti disponibile disponibili qualsiasi qualunque indifferente uguale stesso stessa stessi stesse
tutto tutta tutti tutte niente nessuno nessuna grazie favore piacere subito adesso oggi domani dopodomani stasera domenica lunedi martedi mercoledi giovedi venerdi sabato weekend euro soldi budget spendere circa mila cento
gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre january february march april june july august september october november december
delle della dello degli dell dalle dalla dallo dagli alle alla allo agli nelle nella nello negli sulle sulla come cosa ecco hanno tipo entrambi tutt pranzo cena colazione centrale termini tiburtina garibaldi porta nuova susa mestre santa lucia maria novella
only with without cheaper cheapest first second third direct earlier later instead from please show find what about more less""".split())


def _col_mese(prima: str, dopo: str, oggi: datetime.date) -> str:
    """«Anzi il 12», quando si parlava del 10 gennaio: il 12 gennaio."""
    m, di_prima = _DAL_AL_NUDO.search(dopo) or _GIORNO_NUDO.search(dopo), capisci(prima, oggi).giorni
    if not m or not di_prima or capisci(dopo, oggi).giorni:
        return dopo
    quale, da = m.lastgroup, di_prima[0]
    try:
        g = da.replace(day=int(m[quale]))
        g = g if g >= oggi else (da.replace(day=1) + datetime.timedelta(32)).replace(day=g.day)
    except ValueError:
        return dopo
    return f"{dopo[:m.end(quale)]} {_MESI[g.month - 1]}{dopo[m.end(quale):]}"


def _parla_d_altro(stato: dict, prima: str, adesso: str, url: str, oggi: datetime.date) -> bool:
    """«E il ristorante?», sotto ai treni: una parola che nessuno ha detto prima, e che i risultati non li cambia."""
    if _dei_soldi(adesso):
        return False
    adesso = ", ".join(p.testo for p in solo_la_cosa._pezzi(adesso) if p.genere != "sua") or adesso   # «dormo di fianco, matrimoniale»: del fianco non si cerca niente, e la misura e' quella
    liscio = lambda t: pc_pagina.senza_accenti(str(t or "")).lower()  # noqa: E731
    note = {p[:5] for p in _UNA_PAROLA.findall(liscio(f"{prima} " + " ".join(str(t)[:4000] for _chi, t in (stato.get("detti_prima") or [])[-2:])))}
    qui = set(_UNA_PAROLA.findall(_posto(adesso)[0]))
    nuove = [p for p in _UNA_PAROLA.findall(adesso) if liscio(p) not in _DEL_SEGUITO and liscio(p)[:5] not in note and p not in qui]
    if not nuove:
        return False
    senza = re.sub(rf"\b(?:{'|'.join(map(re.escape, nuove))})\b", " ", adesso)
    return da_dove(_aggiunge(prima, senza, oggi), oggi) == url


_UNA_STAZIONE = re.compile(r"\s{1,3}(?:centrale|termini|tiburtina|ostiense|garibaldi|porta\s{1,3}(?:nuova|garibaldi|susa|genova|vescovo)|(?:s\.?\s?m\.?|santa\s{1,3}maria)\s{1,3}novella|campo\s{1,3}di\s{1,3}marte|mestre|santa\s{1,3}lucia|lambrate|rogoredo|afragola|brignole|piazza\s{1,3}principe)$", _I)


def _un_posto_noto(t: str, verso: str) -> str:
    """Il posto dopo «da» o dopo «a», se e' una citta', una stazione o un aeroporto che si conosce; "" = non ce n'e'."""
    for m in re.finditer(rf"(?i)\b(?:{verso})\s+(?=[^\W\d_])", t):
        dopo = [p.strip(" ,.;:!?") for p in re.split(r"\s+", t[m.end():])[:4]]
        for i in range(len(dopo), 0, -1):
            if (nome := " ".join(dopo[:i])) and not re.search(r"[,.;:!?]", " ".join(re.split(r"\s+", t[m.end():])[:i])[:-1]) and (nome.lower() in _STAZIONI or _aeroporti(nome) or _zona(nome) or (s := _UNA_STAZIONE.search(nome)) and _zona(nome[:s.start()])):
                return nome if nome[:1].isupper() else nome.title()
    return ""


def _dei_soldi(t: str) -> re.Match | None:
    """«Va bene anche 150 euro», «posso arrivare a 200»: solo quanto spende."""
    return _SOLO_SOLDI.match(t) or ((m := _ANCHE_A.match(t)) and _numero(m["max"]) >= 20 and m or None)


def _che_aggiunge(t: str) -> str:
    return t if _dei_soldi(t) or _SENZA_TETTO.search(t) and len(t.split()) < 9 else solo_la_cosa.che_aggiunge(t)


def _aggiunge(prima: str, dopo: str, oggi: datetime.date) -> str:
    """La ricerca di prima con quello che ha detto dopo. Un giorno, un'ora o un prezzo nuovo prende il posto di quello di prima: «e per domenica?» non e' un viaggio che torna domenica."""
    dopo = _col_mese(prima, dopo, oggi)
    dopo = " ".join(_CONGIUNGE.sub(" ", dopo).split()).strip(" ,;.")
    if _SENZA_TETTO.search(dopo):
        prima, dopo = _prezzi(prima)[2], _SENZA_TETTO.sub(" ", dopo)
    elif m := _dei_soldi(dopo):
        dopo = f"massimo {m['max']} euro"
    v, era = capisci(dopo, oggi), capisci(prima, oggi)
    if _IL_RITORNO.match(dopo) and v.giorni and era.da and _UN_TRENO.search(prima):   # il treno per tornare: gli stessi posti, al contrario
        return " ".join(f"trovami un treno da {era.dove} a {era.da}{f' per {era.persone} persone' if era.persone else ''}, {_IL_RITORNO.sub(' ', dopo)}".split())
    if (v.giorni or v.mese) and not _TORNA_ANCHE.search(dopo):
        prima = _un_mese(_contando(_giorni(prima, oggi)[1], oggi)[1], oggi)[1]
    elif _NOTTI.search(dopo) and not _WEEKEND.search(prima):   # «anzi tre notti»: da quando resta quello di prima
        prima = _NOTTI.sub(" ", prima)
        if len(era.giorni) > 1:
            prima = f"{_giorni(prima, oggi)[1]}, il {era.giorni[0].day} {_MESI[era.giorni[0].month - 1]}"
    if _PERSONE.search(dopo) or _PERSONE_NUDE.search(dopo):
        prima = _PERSONE_NUDE.sub(" ", _PERSONE.sub(" ", prima))
    if _BAMBINI.search(dopo):
        prima = _BAMBINI.sub(" ", prima)
    if v.massimo or v.minimo:
        prima = _prezzi(prima)[2]
    if any(r.search(dopo) for r, _da in _PARTI_DEL_GIORNO) or ora_giusta.ore_dette(dopo):
        for r, _da in _PARTI_DEL_GIORNO:
            prima = r.sub(" ", prima)
        prima = _LE_ORE_DETTE.sub(" ", prima)
    if (viaggio := capisci(prima, oggi)).da:
        for verso, era in (("da|from|partendo da|partenza da", viaggio.da), ("a|ad|per|verso|in|to|for", viaggio.dove)):   # «e per Londra?», «da Milano Centrale»
            if (nuovo := _un_posto_noto(dopo, verso)) and (qui := re.search(rf"(?i)\b{re.escape(era)}\b", prima)):
                prima = prima[:qui.start()] + nuovo + prima[qui.end():]
                dopo = re.sub(rf"(?i)\b(?:e\s+)?(?:{verso})\s+{re.escape(nuovo)}\b", " ", dopo, count=1)
    elif (posto := _posto(dopo)[0]) and _zona(posto) and re.search(r"(?i)\b(?:a|ad|in|e)\s+$", dopo[:max(0, dopo.lower().find(posto.lower()))]):   # «e a Firenze?»
        prima = _posto(prima)[1]
    return " ".join(f"{prima}, {dopo}".split())


_CHIEDE_DOVE = re.compile(r"\b(?:citta|paese|zona|localita|region[ei]|destinazion\w+|dove|luogo|posto|comune|provincia|cinema|where|city|town|donde|ciudad|ville|stadt|cidade)\b", _I)
_NON_E_UN_POSTO = re.compile(r"\W{0,3}(?:a|ad|al|alla|allo|ai|in|su|sul|sulla|nel|nella|da|di|per|vicino|qui|li|si|sì|no|non|ok|va|boh|qualsiasi|qualunque|un|una|uno|la|il|lo|le|i|gli|quell\w+|quest\w+|tutt\w+|dove|entramb\w+|prim\w+|second\w+|domani|oggi|stasera|grazie|cerca|fai|dimmi|"
                             r"at|in|near|any|the|yes|here|no|en|cerca|aqui|dans|ici)\b", _I)


def _in_quel_posto(detti: list, adesso: str) -> str:
    """«Da quale citta' vuoi che cerchi?», «Bologna»: a Bologna."""
    ultima = str(next((t for chi, t in reversed(detti) if chi != "user"), ""))[-1500:]
    domanda = next((f for f in reversed(re.split(r"(?<=[.!?\n])\s+", ultima)) if "?" in f or re.search(r"\b(?:dimmi|scrivimi|fammi sapere|tell me)\b", f, _I)), "")
    primo, virgola, altro = adesso.partition(",")
    if virgola and altro.strip() and len(primo) <= 40:   # «Rimini, due notti»
        return f"{_in_quel_posto(detti, primo.strip())},{altro}"
    if _zona(adesso) and not _NON_E_UN_POSTO.match(adesso):   # «Rimini», anche senza che gliel'abbia chiesto
        return f"a {adesso}"
    if domanda and len(adesso) <= 60 and _CHIEDE_DOVE.search(pc_pagina.senza_accenti(domanda)) and len(adesso.split()) <= 4 and re.fullmatch(r"[^\W\d_][^\W\d_ '’.\-]*(?:[ '’.\-][^\W\d_]+){0,4}\W{0,3}", adesso) and not _NON_E_UN_POSTO.match(adesso):
        return f"a {adesso}"
    return adesso


def _in_una_riga(t) -> str:
    return " ".join(str(t or "").split("\n\n[Nota automatica")[0].replace("’", "'").split())


def _adesso(stato: dict) -> str:
    """Quello che ha scritto adesso, e basta: senza gli allegati, senza i messaggi di prima e senza le risposte di Jack."""
    return str(estranei._richiesta(stato) or "").split("\n\n[Nota automatica")[0]


def _un_altro_sito(domanda: str, url: str) -> tuple[bool, str]:
    """«Vuoi che guardi anche su Italo?», sotto ai treni di Trenitalia: (nomina un altro sito, il suo indirizzo se si sa)."""
    if s := guida_strade.sito(domanda):
        return casa(s[1]) != casa(url) and not ("trenitalia" in s[1] and "lefrecce" in url), s[1]
    m = _SU_UN_SITO.search(domanda)
    nome = re.sub(r"(?i)^(?:sul|nel|dal|del|su(?:lla|l)?|da|alla)\s+(?:sito\s+)?|\W", "", m[0]).lower() if m else ""
    return bool(nome) and nome not in re.sub(r"\W", "", url.lower()) and not (nome == "trenitalia" and "lefrecce" in url), ""


def seguito(stato: dict, oggi: datetime.date | None = None) -> tuple[str, str]:
    """«Dopo le 8, una persona sola», sotto ai treni appena trovati: (la ricerca di prima con quello che ha aggiunto, l'indirizzo). La pagina non ce l'ha piu' davanti, e un'AI vera i treni dopo le 8 li ha inventati
    (28/12/2026). ("", "") = ringrazia, chiede un'altra cosa, o prima non c'era una ricerca."""
    oggi, adesso = oggi or oggi_da_lui(), _in_una_riga(_adesso(stato))
    if not adesso or not stato.get("detti_prima") or len(adesso.split()) > 16 or _GRAZIE.fullmatch(adesso) and dove_eravamo.ha_finito(stato) or _ALTRO_LAVORO.search(adesso) or _ALTRO_TEMA.search(adesso) or lavoro_pc._INDIRIZZO.search(adesso) or da_dove(adesso, oggi):
        return "", ""
    if not (adesso := _che_aggiunge(adesso)) or _IL_RITORNO.match(adesso) and not capisci(adesso, oggi).giorni:   # «si chiama Luca e ha l'asma»: la ricerca e' la stessa di prima. «E il ritorno?», senza dire quando: glielo chiede l'AI
        return "", ""
    detti, dopo, chiusi, domanda = list(stato.get("detti_prima") or []), [], dove_eravamo.muri(stato), []
    adesso = _in_quel_posto(detti, adesso)
    if _SI_E_BASTA.fullmatch(adesso):   # «sì»: a che cosa?
        domanda = re.findall(r"[^.!?\n]{3,300}\?", str(next((t for chi, t in reversed(detti) if chi != "user"), ""))[-1500:])
        if not domanda or not _DA_FARE_LI.search(domanda[-1]) or _ALTRO_LAVORO.search(domanda[-1]):
            return "", ""
    else:
        dopo.append(adesso)
    for testo in [_in_una_riga(t) for chi, t in reversed(detti) if chi == "user"][:4]:
        insieme = solo_la_cosa.leggi(testo).insieme or testo
        for x in reversed(dopo):
            insieme = _aggiunge(insieme, x, oggi)
        url = da_dove(insieme, oggi)
        if da_dove(testo, oggi) or chiusi and e_una_ricerca(testo, oggi) or url and capisci(insieme, oggi).dove and not capisci(testo, oggi).dove:   # l'ultimo: mancava solo il posto
            if chiusi and (not url or casa(url) in chiusi):   # quel sito non l'ha fatto entrare: si va subito dove c'e' la stessa cosa
                url = altrove(insieme, chiusi, oggi)
                stato["cambiato_sito"] = (chiusi[0], casa(url)) if url else ()
            un_altro, quale = _un_altro_sito(domanda[-1], url) if domanda and url else (False, "")
            if un_altro:   # «sì»: su Italo, e non un'altra volta su Trenitalia
                url = diretto(insieme, quale, oggi) if quale else ""
            return (insieme, url) if url and not (dopo and _parla_d_altro(stato, testo, adesso, url, oggi)) else ("", "")
        if len(testo.split()) > 16 or _ALTRO_LAVORO.search(testo) or _ALTRO_TEMA.search(testo):
            break
        if not _SI_E_BASTA.fullmatch(testo) and not _GRAZIE.fullmatch(testo) and (aggiunto := _che_aggiunge(testo)):
            dopo.append(aggiunto)
    return "", ""


def cosa_cerca(stato: dict) -> str:
    """La ricerca, con le parole dell'utente e basta: quella di adesso, o quella di prima con quello che ha aggiunto. Le risposte di Jack non ci entrano: il volo di prima finiva nell'albergo di adesso (29/12/2026)."""
    if stato.get("ricerca_intera"):
        return stato["ricerca_intera"]
    adesso, detti = _adesso(stato), list(stato.get("detti_prima") or [])
    riga = _in_una_riga(adesso)
    if stato.get("richiesta_intera") or solo_la_cosa.leggi(adesso).chiede or not (estranei._un_seguito(riga) or estranei._aspettava(stato)) or _ALTRO_TEMA.search(riga) or _ALTRO_LAVORO.search(riga):
        return adesso
    prima = next((x for x in (_in_una_riga(t) for chi, t in reversed(detti) if chi == "user") if solo_la_cosa.leggi(x).chiede), "")
    dopo = "" if _SI_E_BASTA.fullmatch(riga) or _GRAZIE.fullmatch(riga) else _che_aggiunge(riga)
    return adesso if not prima else _aggiunge(prima, _in_quel_posto(detti, dopo), oggi_da_lui()) if dopo else prima


def primo_passo(stato: dict) -> tuple[str, dict] | None:
    """Si sa gia' dove si cerca quella cosa: la pagina dei risultati la apre l'app, e l'AI parte da li'."""
    if stato.get("guidata") or stato.get("browser_dove") or not lo_fa_jack._vale(stato):
        return None
    if _GRAZIE.fullmatch(_adesso(stato)) and dove_eravamo.ha_finito(stato):
        return None
    intera, url = seguito(stato)
    if url and _SI_E_BASTA.fullmatch(_in_una_riga(_adesso(stato))) and (li := dove_eravamo.ancora_li(stato, url, ("pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Riapro i risultati"}))):   # «sì»: la pagina e' ancora quella, magari un passo piu' avanti dei risultati
        stato["ricerca_intera"] = intera
        return li
    if url:
        stato["ricerca_intera"], stato["dritto_pronto"] = intera, url
        return "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Riapro i risultati"}
    if url := da_dove(_adesso(stato)):   # solo quello che chiede adesso: «trovami un hotel a Rimini», sotto a un volo, riapriva il volo
        stato["dritto_pronto"] = url
        return "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Apro i risultati"}
    if url := lo_fa_jack.da_guardare(cosa_cerca(stato)):   # «fammi vedere quanto costa Spotify»: dritto nel suo sito, senza passare dallo schermo dell'utente
        if not stato.get("richiesta_intera") and lo_fa_jack.da_guardare(_adesso(stato)) != url:   # l'aveva chiesto prima, e adesso va avanti da li'
            if dove_eravamo.ha_finito(stato):
                return None
            if li := dove_eravamo.ancora_li(stato, url, ("pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Apro il sito"})):
                return li
        return "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Apro il sito"}
    return None
