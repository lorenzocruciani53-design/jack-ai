"""Quante persone, e di che eta', nei moduli dei siti: il conto lo fa l'app (26/12/2026).

«Siamo io, mia moglie e i due ragazzi, che hanno 9 e 13 anni», e sul treno storico gli adulti cominciano dai 13 anni. Con un'AI vera: 3 adulti e 2 ragazzi, poi 4 e 1, e la prenotazione e' partita per cinque (72 euro
al posto di 56), raccontata come fatta bene. La regola delle eta' stava nella pagina «Biglietti», che non ha aperto; poi gliel'ha detta il sito nel rifiuto, e il tredicenne l'ha contato due volte. Mettere ogni persona
nella sua fascia e sommare non e' un ragionamento. Un numero sbagliato dato per certo pero' e' peggio di niente: quando le parole dell'utente o quelle del sito lasciano un dubbio, qui la risposta e' None (o {}), e tutto
va come prima.

persone(chiesto):              chi viene, con le parole dell'utente: [Persona("moglie", None, False), Persona("ragazzi", 9, True), …]; None = non e' sicuro
fasce(righe, cosa):            le regole delle eta' scritte dal sito: [Fascia(4, 12, "ragazzi", True), Fascia(13, 199, "adulti", True), …]; «miniclub 4-12 anni» parla d'altro
conto(persone, fasce, campi):  che cosa va in ogni campo del modulo che parla di persone: {"Adulti": "3", "Ragazzi": "1", "Età dei ragazzi": "9"}; {} = non si sa"""
from __future__ import annotations

import re
from typing import NamedTuple

from . import conoscenti, fine_sito, quanto_in_tutto

MASSIMO, PER_SEMPRE = 60, 199   # piu' di sessanta persone non e' una prenotazione da fare da soli; «dai 13 anni in su» non finisce


class Persona(NamedTuple):
    chi: str             # «io», «moglie», «ragazzi»; "" = uno dei «quattro» che ha detto
    eta: int | None      # 8 mesi = 0; None = non l'ha detta
    minore: bool | None  # None = non si sa (il figlio senza l'eta', i «quattro»)


class Fascia(NamedTuple):
    da: int
    a: int
    voce: str            # adulti, ragazzi, bambini, neonati, ridotti, giovani, anziani, studenti; "" = non lo dice
    si_conta: bool       # «in braccio, non si prenotano»: False
    dubbia: int = -1     # «over 12»: il dodicenne non si sa
    gratis: bool = False  # «bambini fino a 6 anni gratis»: dice chi non paga, e non da che eta' si e' adulti


class _Gruppo(NamedTuple):
    chi: str
    quanti: int | None   # None = piu' d'uno, e non dice quanti
    minore: bool | None
    eta: tuple = ()


# ---------------------------------------------------------------- le parole
_NUM = {**quanto_in_tutto._NUMERI, "sedici": 16, "sixteen": 16, "diciassette": 17, "seventeen": 17, "diciotto": 18, "eighteen": 18, "diciannove": 19, "nineteen": 19}
_UNO = frozenset("un uno una a an one ein eine einen une uma".split())
_PAROLE_N = "|".join(sorted(set(_NUM) - _UNO, key=len, reverse=True))
_N = rf"(?:\d{{1,3}}|{_PAROLE_N}|one)(?![\w'])"                        # quante persone
_NE = rf"(?:\d{{1,3}}|{_PAROLE_N}|un|uno|una|one|a)(?![\w'])"            # quanti anni: «di un anno», «a one-year-old»
_DET = (r"(?:(?:il|lo|la|i|gli|le|un|uno|una|the|a|an|mi[oa]|miei|mie|nostr[oaie]|su[oa]|suoi|sue|my|our|his|her|their|anche|pure|poi|also|altr[oaie]|other|another|tutt[ie] e|both|all|ai|agli|alle|alla|al|coi|col|solo|soltanto|only|just)\s|l'|un'|all')")
_AGG = r"(?:(?:piccol[oaie]|grand[ei]|giovan[ei]|car[oaie]|futur[oa]|ex|anzian[oaie]|nuov[oa]|young|little|small|older|younger|elder|elderly|best|teenage)\s)?"
_CHI = (   # (parole, quante persone: 0 = lo dice il numero davanti, -2 = a coppie, minore: None = non si sa)
    (r"moglie|mogliettina|marito|compagn[oa]|fidanzat[oa]|convivente|partner|coniuge|consorte|wife|husband|spouse|girlfriend|boyfriend|fiancee?", 1, False),
    (r"amic[oa]|collega|cognat[oa]|cugin[oa]|sorella|fratello|genero|nuora|accompagnat(?:ore|rice)|badante|baby[ -]?sitter|tata|adult[oa]|uomo|donna|friend|colleague|coworker|cousin|brother-in-law|brother|sister-in-law|sister|nanny|adult|man|woman", 1, False),
    (r"madre|mamma|padre|papa|babbo|suocer[oa]|zi[oa]|nonn[oa]|bisnonn[oa]|mother-in-law|mother|mom|mum|father-in-law|father|dad|grand(?:ma|pa|mother|father)|uncle|aunt(?:ie)?", 1, False),
    (r"genitori|suoceri|nonni|bisnonni|parents|grandparents|in-laws|coppia|couple", 2, False),
    (r"coppie|couples", -2, False),
    (r"amici|amiche|collegh[ie]|cognat[ei]|cugin[ei]|sorelle|fratelli|zi[ie]|mamme|accompagnatori|adulti|adulte|uomini|donne|friends|colleagues|coworkers|cousins|brothers|sisters|adults|men|women|grown-ups", 0, False),
    (r"neonat[oa]|lattante|newborn|infant|baby", 1, True),
    (r"neonat[ie]|lattanti|newborns|infants|babies", 0, True),
    (r"bambin[oa]|bimb[oa]|bimbett[oa]|ragazzin[oa]|piccol[oa]|piccolin[oa]|nipotin[oa]|fratellino|sorellina|figliolett[oa]|minorenne|minore|adolescente|child|kid|toddler|teenager|little one", 1, True),
    (r"bambin[ie]|bimb[ie]|bimbett[ie]|ragazzin[ie]|piccol[ie]|nipotin[ie]|fratellini|sorelline|figliolett[ie]|minorenni|minori|adolescenti|children|kids|toddlers|teenagers|little ones", 0, True),
    (r"gemell(?:i|e|ini|ine)|twins", 2, None),
    (r"figli[oa]|figliol[oa]|nipote|ragazz[oa]|son|daughter|nephew|niece|grandson|granddaughter|grandchild|boy|girl", 1, None),
    (r"figlie|figli|figliol[ie]|nipoti|ragazz[ie]|sons|daughters|nephews|nieces|grandsons|granddaughters|grandchildren|boys|girls", 0, None),
    (r"persona|person", 1, None), (r"persone|people|persons", 0, None))
_NEONATI, _DELLA_COPPIA = re.compile(r"neonat|lattant|newborn|infant|bab(?:y|ies)\b"), re.compile(r"ragazz[oa]\b")
_PARENTE = "|".join(p for p, _q, _m in _CHI[:-2])
_QUALE = re.compile("|".join(f"(?P<k{i}>(?:{p}))" for i, (p, _q, _m) in enumerate(_CHI)))
_CODA = (r"(?P<coda>(?:\s(?:§\w+(?:\s¤\w+)?|¤\w+|maggiore|minore|piccol[oaie]|grand[ei]|gemell[oaei]|adult[oaie]|anzian[oaie]|paganti|di lavoro|d'infanzia|(?:mi[oa]|nostr[oaie])"
         rf"(?!\s{_AGG}(?!minor|piccol|adult|gemell)(?:{_PARENTE})(?![\w-]))|in tutto|in totale)(?!\w)){{0,2}})")   # «il figlio mio»; ma in «mia moglie mio figlio» quel «mio» e' del figlio
_UN_GRUPPO = re.compile(rf"(?P<det>{_DET}{{0,4}})(?:(?P<n>{_N})\s(?:{_DET}){{0,2}})?{_AGG}(?P<chi>{_PARENTE}|persona|persone|person|people|persons)(?![\w-]){_CODA}")
_GIRATO = re.compile(r"(?P<chi>adulti|adults|bambini|ragazzi|children|kids|neonati|infants)\s?[:=]?\s?(?P<n>\d{1,2})(?!\d|[.,:/]\d|\s?(?:anni|euro|€|years?))")   # «adulti: 2, bambini: 2»
_IO = re.compile(r"(?:(?:solo|soltanto|just|only|anche)\s)?(?:io stess[oa]|io|me stess[oa]|me|myself|(?:il sottoscritto|la sottoscritta))(?![\w'])(?!\s(?:pero\s|invece\s)?(?:non|resto|rimango|sto|no)\b)|(?<=\band )i(?![\w'])")
_NOI = re.compile(rf"(?:(?:solo|soltanto|tutti)\s)?noi\s(?:tutt[ie]\s(?:e|ed)\s)?(?P<n>{_N})(?!\s(?:anni|giorni|ore|notti|mesi|settimane|e mezz))|(?:(?:the|all|just|only)\s){{0,2}}(?P<n2>{_N})\sof\sus(?!\w)|us\s(?P<n3>{_N})")
_I_MIEI = re.compile(r"i\s(?:miei|nostri)(?=\s*(?:[,.;:!?)+&]|$)|\s(?:e|ed|con|coi|piu|anche|insieme|per|a|al|alle|domani|sabato|domenica)\b)")   # «per me, i miei e mia sorella»
_ANNI_FA_NOME = re.compile(rf"(?:(?:the|a|an|un|una|il|la|our|my|mi[oa]|nostr[oa])\s){{0,2}}(?:(?P<k>{_N})\s)?(?P<n>{_NE})\s?-?\s?(?P<u>year|month|week)s?\s?-?\s?olds?(?:\s(?P<chi>{_PARENTE})(?![\w-]))?(?!\w)")
_UNO_DI = re.compile(rf"(?:un[oa]|un altro|un'altra|l'altr[oa])\s(?:di|da)\s(?P<n>{_NE})\s(?P<u>ann[oi]|mes[ei])(?!\w)")
_ALTRI_N = re.compile(rf"(?:altr[ie]|other)\s(?P<n>{_N})(?!\s(?:anni|giorni|ore|notti|euro))|(?P<n2>{_N})\s(?:altr[ie]|others|more)(?=\s*(?:[,.;:!?)]|$))")
_TANTI = re.compile(rf"(?:{_DET}){{0,3}}(?:famiglia|famigliola|gruppo|comitiva|squadra|classe|altri|altre|parenti|tutti(?!\s(?:e|ed|insieme|adulti|grandi|quanti)\b)|family|group|team|others|relatives|crew|noi|us)(?!\w)")
_ANIMALE = re.compile(rf"(?:{_DET}){{0,3}}(?:(?:{_N})\s)?{_AGG}(?:can[ei]|cagnolin[oai]|cagnon[ei]|gatt[oia]|gattin[oi]|dogs?|cats?|puppy|pets?)(?!\w)|[§¤]?(?:fido|pluto|snoopy|rintintin|micio|fuffi|lassie)(?!\w)")   # «un tavolo per me e Fido» e' per uno. Luna, Leo e Kira possono essere persone
_NOME = re.compile(r"(?P<sicuro>§)\w+(?:\s[§¤]\w+){0,2}|¤\w+(?:\s[§¤]\w+){0,2}")
_POI = re.compile(r"\s?(?:,\s?(?P<e>(?:e|ed|and|piu|plus|con|anche|poi|insieme a|assieme a|with|&|\+)\s)?|[+&]\s?)|\s(?P<e2>e poi|e anche|and also|as well as|insieme ad|insieme a|assieme a|together with|e con|e|ed|and|piu|plus|con|with|coi|col)\s(?=\S)")
_ATTACCATO = re.compile(rf"\s(?=(?:mi[oa]|i miei|le mie|la mia|il mio|nostr[oa]|my|our)\s|{_N}\s{_AGG}(?:{_PARENTE})(?![\w-]))")   # «io mia moglie e due bambini», «2 adulti 2 bambini»
_UN_ALTRO = re.compile(rf"\s(?=(?:un|uno|una)\s{_AGG}(?:bambin[oa]|bimb[oa]|bimbett[oa]|neonat[oa]|lattante|ragazz[oa]|ragazzin[oa]|adolescente|minore|minorenne|adult[oa])(?![\w-]))")   # «due adulti un bambino»: un altro della fila. «Due adulti un uomo e una donna» no: sono loro
_NON_E_LEI = re.compile(r"\b(?:moglie|madre|mamma|sorella|figlia|nonna|zia|suocera|cognata|nuora|nipotina|fidanzata|compagna|amica)\s§(?:luca|andrea|nicola|mattia|elia|tobia|enea|\w{1,20}[ioe])\b(?<!irene)(?<!alice)(?<!beatrice)(?<!adele)(?<!agnese)(?<!matilde)(?<!noemi)(?<!ines)(?<!chloe)(?<!nicole)|"
                        r"\b(?:marito|padre|papa|fratello|figlio|nonno|zio|suocero|cognato|genero|fidanzato|compagno|amico)\s§\w{2,20}a\b(?<!luca)(?<!andrea)(?<!nicola)(?<!mattia)(?<!elia)(?<!tobia)(?<!enea)")   # «mia moglie Luca e Sara»: Luca non e' lei
_IO_IN_FONDO = re.compile(r"\s(?=(?:io|me)(?:$|[.,;:!?]|\s(?:per|alle?|il|la|domani|stasera|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|grazie|a nome)\b))")   # «mia moglie mio fratello io»
# «Siamo io e mia moglie, mia madre tiene i bambini», «mio figlio ha la febbre», «nostra figlia la lasciamo dai nonni»: a voce, senza «e», quello che comincia con «mia madre» puo' essere un'altra frase, e lei non viene.
# Chi viene ha dopo di se' la fine della frase, un altro della fila, o quello che chiede l'utente; se c'e' altro (un verbo suo) il conto non e' sicuro (27/12/2026: tre posti invece di due, dati per certi).
_DOPO_CHI_VIENE = re.compile(r"\s?(?:$|[.,;:!?)(+&/-]|(?:e(?!['’])|ed|and|piu|plus|poi|anche|io|me|con|with|insieme|assieme|tutti|tutte|in tutto|in totale|per|a|al|alla|alle|all'|da|dal|dalle|di|de|del|ore|verso|entro|nel|nella|in(?!\sarrivo)|su|sul|sulla|domani|dopodomani|oggi|stasera|"
                             r"stamattina|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|grazie|please|at|on|for|from|to|tonight|tomorrow|vor+e\w*|vogliamo|voglio|volevamo|volevo|vorrei|dobbiamo|abbiamo|siamo|saremo|veniamo|verremo|cerchiamo|partiamo|andiamo|prenot\w*|fai|fammi|"
                             r"facci|metti\w*|scriv\w*|scegl\w*|cerc\w*|compra\w*|trova\w*|manda\w*|ci serv\w*|mi serv\w*|se possibile|possibilmente|senza|basta|niente|we|we'd|i'd|book|get|need|(?:un|una|uno|due|tre|quattro|il|la|le|i|gli|lo|l'|un'|the|two|mi[oae]|miei|nostr[oaie]|my|our)(?!\s\w+(?:iamo|iate)\b)|\d+)(?![\w])|[§¤])")
_CONTATO = re.compile(rf"(?:{_N}|un|uno|una)\s")
_ALTRO_BIGLIETTO = re.compile(rf"\s?[,+&]?\s?(?:{_N}|un|uno|una)\s(?:ridott[oi]|seniors?|over|under|anzian[oi]|pensionat[oi]|student[ei]|students?|studentess[ae]|giovan[ei]|junior|disabil[ei])(?![\w-])")   # «2 adulti 1 ridotto»: un'altra persona, che la fila non conta

# ---- le eta'
_ANNI = r"(?:ann[oi]|mes[ei]|settiman[ae]|giorn[oi]|years?|yrs?|months?|weeks?|days?)"
_ETA = re.compile(rf"(?P<n>{_NE})(?:\s(?:e mezz[oa]|and a half))?(?:\s?-?\s?(?P<u>{_ANNI})(?!\w)(?:\s?-?\s?old(?!\w))?(?:\s(?:e mezz[oa]|and a half))?)?(?!\s?(?:€|%|:\d))")
_PRIMA_DELL_ETA = re.compile(r"\s?(?P<v>,)?\s?(?:(?P<t>\()\s?)?(?P<c>(?:(?:che|i quali|le quali|who|both|entrambi|tutti e due|tutte e due)\s){0,2}(?:ne\s)?(?:hanno|ha|are|is|have)\s(?:gia\s|rispettivamente\s|both\s|tutti e due\s)?|(?:rispettivamente\s)?(?:di|d')\s?(?:anni\s|eta\s)?|"
                             r"eta\s?:?\s|(?:who are\s)?ages?d?\s?:?\s|of\s|anni\s)?(?:rispettivamente\s)?")
_FRA_ETA = re.compile(r"\s?,\s?(?:(?:e|ed|and)\s)?|\s(?:e|ed|and|&)\s(?:di\s)?")
_DOPO_L_ETA = re.compile(r"\s*(?:[),.;:!?+&]|$)|\s§|\s(?:e|ed|and|con|coi|piu|plus|per|il|la|i|le|un|una|a|al|alle|domani|sabato|domenica|insieme|with|on|at|from|to|for|the|in|we|vorremmo|partiamo|viaggiamo)\b")
_CHI_DEI_DUE = (r"(?:(?:il|la|the)\s(?:prim[oa]|second[oa]|terz[oa]|quart[oa]|piu grande|piu piccol[oa]|grande|piccol[oa]|maggiore|minore|maschio|femmina|first|second|third|older one|younger one|oldest|youngest|older|younger|eldest|elder|other one|other|boy|girl)|"
                r"un[oa]|l'altr[oa]|un altro|un'altra|one|another|§\w+|¤\w+)")
_UNO_PER_UNO = re.compile(rf"{_CHI_DEI_DUE}(?!\w)\s?,?\s?\(?(?:(?:che\s|who\s)?(?:ne ha|ha|di|is|of|aged|has)\s)?(?:anni\s)?(?P<n>{_NE})(?:\s?-?\s?(?P<u>{_ANNI})(?!\w)(?:\sold(?!\w))?(?:\se mezzo)?)?(?=\s*(?:[),.;:!?]|$)|\s(?:e|ed|and)\b)\)?")
_SOLO_NOMI = re.compile(r"\s?[,:(]?\s?(?P<nomi>[§¤]\w+(?:\s?,\s?[§¤]\w+){0,6}\s(?:e|ed|and|&)\s[§¤]\w+)\)?")
_ETA_DOPO = re.compile(r"\b(?:(?:i|le|the|our|my|nostri|nostre|miei|mie)\s){0,3}(?:due\s|tre\s|two\s|three\s)?(?:ragazzi|ragazze|bambini|bambine|bimbi|bimbe|figli|figlie|piccoli|gemelli|gemelle|kids|children|boys|girls|twins|loro|they)\s(?:ne\s)?(?:hanno|sono di|are|have)\s")
_ETA_DOPO_UNO = re.compile(r"\b(?:(?:il|la|l'|the|our|my|nostr[oa]|mi[oa])\s?){0,3}(?:ragazz[oa]|bambin[oa]|bimb[oa]|figli[oa]|piccol[oa]|kid|child|son|daughter|boy|girl|he|she)\s(?:ne\s)?(?:ha|is|has)\s")

# ---- dove si dice chi viene
_PERS = r"(?:person[ae]|ospit[ei]|copert[oi]|passegger[oi]|viaggiator[ei]|partecipant[ei]|commensal[ei]|invitat[oi]|visitator[ei]|people|persons?|guests?|passengers?|travell?ers?|diners?|visitors?|pax)"
_VERBO = (r"(?:siamo|saremo|saremmo|partiamo|partiremo|partiremmo|andiamo|andremo|andremmo|veniamo|verremo|verremmo|viaggiamo|viaggeremo|saliamo|saliremo|ceniamo|ceneremo|pranziamo|pranzeremo|mangiamo|dormiamo|dormiremo|arriviamo|arriveremo|"
          r"partecipiamo|parteciperemo|stiamo)")
_WE = r"(?:we are|we're|we'll be|we will be|there are|there're|there will be|there'll be|it's|it is|it'll be|it will be|we have)"
_SOLO = r"(?:(?:solo|soltanto|tutti|gia|in tutto|sempre|only|just)\s)?"
_FORTE = re.compile(rf"(?:\b(?:{_VERBO}|sono|saranno|{_WE}|they are|viaggiano|per|x|for|of|viaggiatori|passeggeri|ospiti|partecipanti|coming)\s?:?\s{_SOLO}|(?:vengono|viene|verranno|verra|partono|parte)\scon\s|\(\s?|:\s?)$")
_CON_ME = re.compile(r"\b(?:con me (?:ci sono|c'e|vengono|viene|verranno|verra|ci saranno|partono|ho|porto)|(?:vengono|viene|verranno|verra|partono|parte) con me|with me (?:are|is|will be)|"
                     r"(?:ci vado|vado|vengo|parto|viaggio|viaggero|partiro|andro|verro|saro|sono|salgo|ceno|i'm|i am|i'll be|i will be)\s(?:[\w']+\s){0,4}(?:con|insieme a|insieme ad|assieme a|with))\s$")
_ANDIAMO = re.compile(rf"\s(?:ci\s|we\s|vorremmo\s|vogliamo\s|dobbiamo\s|possiamo\s|would like to\s|want to\s|will\s|are\s(?:going\sto\s)?)?(?:{_VERBO}|venire|partire|andare|viaggiare|salire|cenare|pranzare|mangiare|dormire|prenotare|partecipare|visitare|prenotiamo|prendiamo|prenderemo|"
                      r"we|are|will be|travel(?:l?ing)?|going|coming|come|go|fly|visit|stay|book|attend|join|arrive|leave)\b")
_E_CON = re.compile(r"\s(?:[\w']+\s){1,7}?(?:con|coi|insieme a|insieme ai|assieme a|with|together with)\s(?=\S)")
_FINE = (r"(?=\s*(?:[,.;:!?)]|$)|\s(?:e|ed|con|dal|dalla|dalle|al|alla|alle|a|ma|per|che|di cui|tra cui|fra cui|compres[oaie]|inclus[oaie]|contando|in tutto|in totale|domani|dopodomani|stasera|oggi|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|il|la|nel|nella|sul|sulla|verso|vicino|"
         r"possibilmente|and|with|from|to|at|on|in|tonight|tomorrow|today|this|next|total|altogether|please|including|near|by|per favore|grazie|fuori|dentro|partiamo|arriviamo|vorremmo|da(?=\s\D))\b(?!\smezz))")
_TOTALI = tuple(re.compile(r) for r in (
    rf"\b(?:siamo|saremo|saremmo|ci siamo|we are|we're|we'll be|we will be|there will be|there'll be)\s{_SOLO}(?:in\s)?(?P<n>{_N})(?:\s{_PERS})?{_FINE}",
    rf"\b(?:{_VERBO}|sono|saranno|viaggiano|arrivano|vengono|cenano)\s(?:[\w']+\s){{0,4}}?in\s(?P<n>{_N}){_FINE}",
    rf"\b(?:per|x|for)\s{_SOLO}(?:tutti e\s|all\s)?(?P<n>{_N})(?:\s{_PERS})?{_FINE}",
    rf"(?<![\w.,/-])(?P<n>{_N})\s{_PERS}(?!\w)(?!\s(?:in piu|al massimo|a camera|per camera|a stanza|a tavolo|alla volta|each|per room))",
    rf"\b(?:prenot\w+|riserv\w+|blocc\w+|vorre\w+|vogli\w+|serv(?:ono|irebbero)|book|reserve|need|want|get)\s(?:[\w']+\s){{0,3}}?(?P<n>{_N})\s(?:posti|seats)(?!\s(?:auto|macchina|letto|barca|moto|camper))\b",
    rf"\b(?:tavol[oi]|tavolino|table|booking|reservation|prenotazione|cena|pranzo|dinner|lunch|party|gruppo|group|famiglia|family|camera|stanza|room|comitiva|compagnia)\s(?:da|di|per|for|of)\s(?P<n>{_N})(?:\s{_PERS})?{_FINE}"))
_DA_SOLO = re.compile(r"\b(?:solo io|solo per me|per me sol[oa]|just me|only me|only for me|just for me|by myself|on my own|(?:vengo|vado|parto|viaggio|viaggero|sono|saro|ceno|pranzo|mangio|dormo|partecipo)\s(?:io\s)?(?:da\s)?sol[oa]|(?:i'm|i am|travell?ing|going|coming)\s(?:[\w']+\s)?alone|(?:per|for)\s(?:una|one|1)\s(?:sola\s)?(?:persona|person))\b")
_DI_CUI = re.compile(r"\s?[,(]?\s?(?:di cui|tra cui|fra cui|dei quali|delle quali|compres[oaie]|inclus[oaie]|contando|including|of whom|of which|counting)\s")
_IO_NO = re.compile(r"\bio\s(?:pero\s|invece\s)?(?:non\s(?:ci\s)?(?:vengo|sono|saro|parto|viaggio|salgo|vado|partecipo|verro|andro)|(?:resto|rimango|sto)\b|no\b)|\bsenza di me\b|\bi(?:'m| am) not (?:coming|going|travell?ing)\b|\bi won't be (?:there|coming|joining)\b|\bi'm staying (?:home|at home)\b|\bwithout me\b|\bnot me\b|\bnon per me\b")
_NON_VIENE = re.compile(r"\bnon\s(?:ci\s)?(?:viene|vengono|verra|verranno|sara|saranno|partecip\w+|parte|partono|puo venire|possono venire)\b|\b(?:isn't|aren't|not|won't be|can't be)\s(?:coming|going|joining)\b|\bcan't (?:come|make it)\b|\brest(?:a|ano)\s(?:a casa|qui)\b")
_FORSE = re.compile(r"\b(?:forse|probabilmente|circa|almeno|al massimo|massimo|piu o meno|non so se|intorno a|quasi|dipende|se ce la fa\w*|se riesc\w+|eventualmente|maybe|perhaps|probably|about|around|at least|at most|roughly|or so|possibly|might|up to|minimo|fino a)\b")
_MAGARI = re.compile(rf"\bmagari\s(?:[\w']+\s){{0,3}}?(?:{_N}|vien\w|vengono|{_PARENTE})")
_IN_PIU = re.compile(rf"\b(?:post[oi]|person[ae]|bigliett[oi]|copert[oi]|un[oa]|{_PARENTE}|{_N}|seats?|tickets?|places?|person)\s(?:[\w']+\s){{0,2}}?(?:in piu|in meno|extra|di scorta|di riserva)\b|\b(?:extra|additional|spare|another)\s(?:seat|ticket|place|person|guest)\b")
_O = re.compile(rf"\b(?:{_N})\s?(?:o|od|oppure|or|/|-)\s?(?:in\s|forse\s|magari\s|anche\s|maybe\s)?(?:{_N})(?!\s?(?:anni|euro|€))")
_TOLTI = re.compile(rf"\b(?:tranne|eccetto|esclus[oaie]|a parte|senza contare|senza|except|excluding|without|not counting)\s(?:{_DET}){{0,3}}(?:{_N}\s)?{_AGG}(?:{_PARENTE})\b")
_PRESTO = re.compile(rf"\b(?:compi\w+|quasi\s{_NE}|ne fa\s{_NE}|sta per far\w+|turn(?:s|ing)|almost\s{_NE}|nearly\s{_NE})\b")   # «ne compie 13 ad aprile»: il giorno del viaggio quanti ne ha?
_PER_ALTRI = re.compile(r"\bregal\w+|\bgifts?\b|\bsorpresa\b|\bper loro\b|\bfor them\b|\bal posto (?:mio|suo|nostro|loro)\b")
_QUANTE = rf"(?:[2-9]|1\d|{_PAROLE_N})"
_POSTI_PER = r"(?:tavol[oi]|tavolini|camer[ae]|stanz[ae]|appartament[oi]|bungalow|tend[ae]|piazzol[ae]|prenotazion[ei]|grupp[oi]|famigli[ae]|tables?|rooms?|apartments?|bookings?|groups?|tents?)"
_PIU_D_UNO = re.compile(rf"\b{_QUANTE}\s{_POSTI_PER}\s(?:[\w']+\s){{0,2}}?(?:da|di|per|for|of)\s(?:[\w']+\s)?{_N}|\b(?:e|ed|and|piu|plus)\s(?:un[oa']?\s?altr[oa]|un[oa]|another|one)\s(?:da|per|for|of)\s{_N}|"
                        rf"\b(?:ciascun[oa]|ognun[oa]|cadaun[oa]|per ogni (?:tavolo|camera|stanza)|each|per (?:table|room))\b")   # «due tavoli da 4»: sono otto
_DI_CASA = re.compile(rf"\b(?:siamo|saremmo|we are|we're)\s(?:in\s)?{_N}\s(?:persone\s)?(?:in|a|al|nel|nella|at)\s(?:the\s)?(?:famiglia|casa|ufficio|lavoro|studio|negozio|classe|squadra|azienda|ditta|condominio|palazzo|home|work|office)\b|\bnucleo familiare\b|\bstato di famiglia\b|\bisee\b|\bhousehold\b|"
                      rf"\b(?:iscriv|registr|segn|enrol|sign up)\w*\s(?:up\s)?(?:{_DET}){{0,2}}{_AGG}(?:{_PARENTE})(?!\w)")   # quanti sono in casa, e chi va al corso, non sono la stessa cosa
_SI_CAMBIA = re.compile(rf"\b(?:(?:aggiung|aggiunt|togli|tolg|leva|rimuov|elimin|aument|ridu[rc]|diminu|invit|remov|increas|reduc)\w*|add(?:ing)?)\s(?:[\w'§¤]+\s){{0,4}}?{_N}\s(?:altr[ie]\s|more\s)?(?:{_PERS}|post[oi]|seats?|places?|{_PARENTE})\b|"
                        rf"\bnon\s(?:siamo|saremo|eravamo)\s(?:piu\s|mica\s)?(?:in\s)?{_N}|\b(?:we are|we're)\s(?:not|no longer)\s{_N}")   # «aggiungi due persone alla prenotazione»: quanti fanno in tutto non l'ha detto. «Non siamo piu' in 4 ma in 5»
_CIFRA = rf"(?:\d{{1,2}}|{_PAROLE_N})(?![\w:])"
_NON_SONO_PERSONE = re.compile(   # ore, giorni, telefoni, soldi, notti; «la quattro», «il tavolo 7»; «per me va bene»
    rf"\b(?:alle|dalle|delle|le|ore|at|around)\s(?:ore\s)?(?:\d{{1,2}}[:.,]\d{{2}}(?!\d)|{_CIFRA})(?!\s(?:{_PARENTE}|persone)\b)|\b\d{{1,2}}[:.,]\d{{2}}\b|\b\d{{1,2}}\s?(?:am|pm)\b|"
    rf"\b{_CIFRA}\s(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|jan|may|jun|jul|aug|sep|oct|dec)[a-z]{{0,7}}\b|\b\d{{1,2}}[/.-]\d{{1,2}}(?:[/.-]\d{{2,4}})?\b|\+?\d[\d\s./-]{{4,20}}\d|\d{{3,}}|"
    rf"(?:\b(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|il|la|nella|al|dal|del|numero|opzione|camera|stanza|tavolo|number|option|room|table)\s|\ball'){_CIFRA}|€\s?\d{{1,5}}|\b\d{{1,5}}\s?(?:€|euro|eur)(?!\w)|"
    rf"(?<!\w){_N}\s(?:ann[oi]|nott[ei]|giorn[oi]|or[ae]|minut[oi]|settiman[ae]|mes[ei]|km|camer[ae]|stanz[ae]|years?|nights?|days?|hours?|minutes?|weeks?|months?|rooms?)\b|"
    r"\b(?:per me|a me|secondo me|for me)\s(?:va|vanno|e|it|that|fine|ok|bene)\b|\bfine (?:with|by) me\b")
_SI_CORREGGE = re.compile(rf"\b(?:anzi|scusa\w*|no|o meglio|volevo dire|intendevo|aspetta|mi correggo|sbagliat[oa]|sbaglio|actually|sorry|wait|i meant?|or rather)\b[\s,.:;!-]{{0,40}}(?:[\w'§¤]+[\s,.]{{1,40}}){{0,3}}?(?:{_N}|(?:{_PARENTE}|io|me)(?!\w))|"
                          rf"\b(?:facciamo|diciamo|mettiamo|make it|make that|cioe)\s(?:pure\s|per\s|in\s|no\s)?{_N}(?=\s*(?:[,.;:!?]|$))")   # «per quattro persone, anzi facciamo cinque»: chi parla si corregge cosi'
_ALTRO_NUMERO = tuple(re.compile(r) for r in (   # «noi siamo in quattro e loro in tre», «io e mia moglie, in tutto 4 coi bambini»: se non e' lo stesso, non si sa
    rf"\b(?<!non )(?<!not )in\s(?:tutto\s(?:siamo\s|saremo\s|sono\s)?|totale\s)?(?P<n>{_N})(?=\s*(?:[,.;:!?)]|$)|\s(?:oggi|domani|stasera|domenica|sabato|lunedi|martedi|mercoledi|giovedi|venerdi|coi|con|e|ed|ma|pero|perche|se|anche|o|contando|compres\w+|di cui)\b)",
    rf"(?<!\w)(?P<n>{_N})\s(?:in tutto|in totale|totali|altogether|in total)\b"))
_ALTRI_ANCORA = re.compile(rf"\b(?:altr[ie]|other|another)\s{_N}|\bnon\s(?:[\w']+\s){{0,2}}?(?:cont(?:o|at[oaie]|iamo)|compres[oaie]|inclus[oaie])\b|\bnot\s(?:counting|included|including)\b")   # «poi arrivano altri due», «i bambini non li ho contati»
_ALTRE_VOLTE = re.compile(r"\b(?:di solito|normalmente|solitamente|in genere|(?:l'anno|il mese|la settimana|la volta) scors[oa]|la scorsa volta|l'(?:altra|ultima) volta|stavolta|questa volta|ieri|usually|normally|last (?:time|year|week|month)|this time|yesterday)\b")   # «di solito siamo in 4»
_UNO_DI_LORO = rf"(?:(?:{_PARENTE}|io|me|un[oa]|quello|quella|mio|suo|grande|maggiore|minore)(?!\w)|[§¤]\w+)"
_PERO = re.compile(rf"\b(?:ma|pero|invece|solo che|but|however|though)\b[\s,]{{1,3}}(?:[\w']+[\s,]{{1,3}}){{0,3}}?{_UNO_DI_LORO}|(?<!\w){_UNO_DI_LORO}[\s,]{{1,3}}(?:[\w']+[\s,]{{1,3}}){{0,3}}?(?:pero|invece|though)\b|"
                   r"\b(?:ho|ha|abbiamo|hanno|has|have)\s(?:gia|already)\b|\b(?:rest(?:a|ano|era|eranno)|riman(?:e|gono)|sta|stanno|stays?)\s(?:a casa|coi|con|dai|dalla|dal|da|home|with)\b")   # «i due ragazzi, ma il grande ci raggiunge là»; «mia suocera ha già il biglietto»; «uno resta coi nonni»
_COSE = (   # che cosa si prenota: con due cose diverse, «per 4» e' di una sola
    r"tavol[oi]|cen[ae]|pranz[oi]|ristorant[ei]|pizzeria|trattoria|osteria|table|dinner|lunch|restaurant", r"tren[oi]|trains?", r"vol[oi]|aere[oi]|flights?|planes?", r"traghett[oi]|nav[ei]|aliscaf[oi]|crocier[ae]|ferry|ferries|boat|cruise", r"pull?man|autobus|bus|corriera|coach", r"taxi|navett[ae]|transfer|shuttle",
    r"camer[ae]|stanz[ae]|alberg[oi]|hotel|b&b|agriturismo|locanda|appartament[oi]|ostello|rooms?|hostel|apartment", r"muse[oi]|mostr[ae]|galleria|castell[oi]|cav[ae]|grott[ae]|museum|exhibition|gallery|castle", r"cinema|film|movies?", r"teatro|spettacol[oi]|concert[oi]|opera|theat(?:re|er)|show|concert",
    r"piscina|terme|spa|pool", r"palestra|cors[oi]|lezion[ei]|gym|class|lessons?", r"camp[oi]|calcetto|padel|tennis", r"dentista|oculista|dermatolog[oa]|medic[oa]|parrucchier[ea]|estetista|barbiere|dentist|doctor|hairdresser", r"partit[ae]|stadio|match|stadium", r"zoo|acquario|parco|aquarium|park", r"gita|gite|escursion[ei]|tour|trip")
_UNA_COSA = re.compile(rf"(?:(?<![\w'])(?:il|lo|la|i|gli|le|un|uno|una|the|an?|{_N}|prenot\w+|compr\w+|prend\w+|book|buy|get|biglietti|tickets)\s(?:(?:mio|mia|nostr[oa]|solit[oa]|prim[oa]|prossim[oa]|bigliett[oi]|tickets?)\s)?(?:(?:per|del|della|dello|dei|di|for|to)\s(?:il|la|lo|i|gli|the)?\s?)?|(?<![\w'])l'|(?<![\w'])un')(?:" + "|".join(f"(?P<c{k}>{c})" for k, c in enumerate(_COSE)) + r")(?!\w)")
_TANTI_POSTI = re.compile(rf"(?<![\w.,/-])(?P<n>{_N})\s(?:bigliett[oi]|ingress[oi]|posti|tickets?|seats)(?!\w)(?!\s(?:auto|macchina|barca|moto|camper|letto)\b)")
_SOLO_PER_ME = re.compile(r"\b(?:solo per me|per me sol[oa]|only for me|just for me)\b(?!\s?,?\s?(?:e|ed|con|coi|piu|and|with)\b)")
_IN_GENERALE = re.compile(rf"\b(?:{_VERBO}|sono|saranno|vengono|{_WE})(?!\w)")
_SI_AGGIUNGE = re.compile(r"\b(?:vien[ei]|vengono|verra|verranno|si aggiung\w+|aggiung\w+|port[oai]|portiamo|partecip\w+|ci (?:sara|saranno|raggiung\w+)|anche|pure|piu|plus|insieme|coming|joins?|joining|add|bring\w*|too)\b")
_CLAUSOLA = re.compile(r"(?:vor+e\w*|vogl\w*|volev\w*|dev\w*|dobb\w*|mi|ci|ti|vi|si|se|poi|non|no|niente|nessun\w*|senza|basta|possibilmente|quello|quella|questo|questa|prend\w*|prenot\w*|fai|fammi|facci|metti\w*|scriv\w*|scegl\w*|cerc\w*|compr\w*|pag\w*|serv\w*|part\w*|torn\w*|arriv\w*|and[ir]\w*|dorm\w*|cen\w*|"
                       r"ho|abbiamo|siamo|sono|saremo|e'|ha|hanno|per|a|in|da|alle|dal|dalle|al|domani|dopodomani|stasera|sabato|domenica|lunedi|martedi|mercoledi|giovedi|venerdi|grazie|we|we'd|it|please|at|on|for|from|to|book|get|not|don't|with|need|want|would|i'd|i'll|\d{1,2}[:.]\d{2}|"
                       r"(?:un|una|uno|il|lo|la|le|i|gli|the|a|an|l'|un'|due|tre|two)\s?(?:tavol|camer|stanz|post|colazion|cen|pranz|parcheggi|bigliett|lett|cull|seggiolin|seggiolon|navett|trasfer|nom|telefon|numer|dat|giorn|or[ae]|tren|visit|guid|men|hotel|alberg|ritorn|andat|finestr|vist|table|room|seat|ticket|name|phone|date|train|"
                       r"cot|window|view|return|breakfast|dinner|lunch|high ?chair|crib)\w*)(?!\w)")
_ALTRA_GENTE = re.compile(r"\b(?:gli altri|le altre|altre persone|altra gente|the others|everyone else|il resto d\w+|tutti gli)\b")
_TUTTI_GRANDI = re.compile(r"\b(?:tutt[ie]\s(?:adult[ie]|maggiorenni|grandi)|all\s(?:adults|grown-ups))\b")
_SPECIALI = re.compile(r"\b(?:over|sopra i|oltre i|piu di)\s\d{2}\b|\b(?:pensionat|anzian|disabil|invalid|student|universitar|resident)\w*|\bseniors?\b|\bsoci[oe]?\b|\b(?:abbiamo|we are|we're|entrambi|tutti e due)\s(?:[\w']+\s){0,3}(?:6[0-9]|[7-9]\d)\b")   # il biglietto non e' quello di tutti
_FINE_FRASE = re.compile(r"[.;!?](?=\s|$)")


def _quanto(parola: str) -> int:
    return int(parola) if parola.isdigit() else _NUM.get(parola, 0)


_CON_LA_MAIUSCOLA = re.compile(r"(?<![\w'’])[A-ZÀ-Þ][a-zà-ÿ]{2,20}(?!\w)")
_GIA_PARENTI = frozenset("mamma papa nonna nonno zia zio babbo".split())
_MINUSCOLI = re.compile(r"(?<![\w§¤'])(?:" + "|".join(sorted(conoscenti.NOMI - _GIA_PARENTI - frozenset("vito franca franco guido massimo gaia serena chiara vera rosa viola salvatore fiore livia ornella carmine vita".split()))) + r")(?!\w)")


def _testo(chiesto) -> str:
    """Minuscolo e senza accenti, coi nomi di persona riconoscibili (§marta, ¤tobia) e le righe divise da un punto."""
    crudo = fine_sito.senza(str(chiesto)[:6000]).replace("§", " ").replace("¤", " ")

    def nome(m: re.Match) -> str:
        parola = quanto_in_tutto._piano(m[0])
        if parola in conoscenti.NOMI:
            return m[0] if parola in _GIA_PARENTI else "§" + m[0]
        return m[0] if re.search(r"(?:^|[.!?\n]\s{0,3})$", crudo[max(0, m.start() - 4):m.start()]) else "¤" + m[0]
    piano = quanto_in_tutto._piano(re.sub(r"\s*\n\s*", " . ", _CON_LA_MAIUSCOLA.sub(nome, crudo)))
    return _MINUSCOLI.sub(lambda m: "§" + m[0], piano)


# ---------------------------------------------------------------- persone()
def _anni(n: str, unita) -> int | None:
    v, u = _quanto(n), str(unita or "anni")
    if u.startswith(("mes", "month")):
        v //= 12
    elif u.startswith(("settiman", "week", "giorn", "day")):
        v = 0
    return v if v <= 120 else None


def _lista_eta(t: str, i: int, quante: int | None) -> tuple[list[int], int, bool]:
    """«9 e 13 anni», «6, 9 e 11»: ([9, 13], dove finisce, c'e' scritto «anni»)."""
    trovate, fine = [], i
    while len(trovate) < (quante or 12) and (m := _ETA.match(t, i)):
        if not m["u"] and not _DOPO_L_ETA.match(t, m.end()):   # «e 2 amici», «2 posti»: non e' un'eta'
            break
        trovate.append((m["n"], m["u"]))
        fine = m.end()
        poi = _FRA_ETA.match(t, fine)
        if not poi:
            break
        i = poi.end()
    unita, eta = None, []
    for n, u in reversed(trovate):
        unita = u or unita
        eta.append(_anni(n, unita))
    return ([] if None in eta else eta[::-1]), fine, bool(unita)


def _uno_per_uno(t: str, i: int) -> tuple[list[int], int]:
    """«uno di 6 e l'altro di 9 anni», «Tobia, 6 anni, e Zoe, 9 anni», «il grande ha 11 anni e la piccola 7»."""
    eta, fine = [], i
    while len(eta) < 12 and (m := _UNO_PER_UNO.match(t, i)):
        e = _anni(m["n"], m["u"])
        if e is None:
            return [], i
        eta.append(e)
        fine = m.end()
        poi = _FRA_ETA.match(t, fine)
        if not poi:
            break
        i = poi.end()
    return eta, fine


def _le_eta(t: str, i: int, quanti: int | None) -> tuple[tuple, int]:
    """Le eta' dette subito dopo un gruppo di «quanti»: ((9, 13), dove finisce). () = non ci sono, o non tornano."""
    apre = re.compile(r"\s?[,:(.]?\s?\(?").match(t, i)
    eta, fine = _uno_per_uno(t, apre.end())
    if eta and len(eta) == (quanti or len(eta)) and (quanti != 1 or len(eta) == 1) and (len(eta) > 1 or quanti == 1):
        return tuple(eta), fine + (t[fine:fine + 1] == ")")
    if quanti != 1 and (m := _SOLO_NOMI.match(t, i)) and len(re.findall(r"[§¤]", m["nomi"])) == (quanti or 0):   # «i due bambini, Luca e Anna, di 6 e 9 anni»
        i = m.end()
    m = _PRIMA_DELL_ETA.match(t, i)
    eta, fine, con_anni = _lista_eta(t, m.end(), quanti)
    if not eta or not (m["c"] or m["t"] or con_anni or m["v"] and quanti and len(eta) == quanti > 1):
        return (), i
    if quanti and len(eta) not in (1, quanti) or not quanti and len(eta) < 2:   # «i miei tre figli di 10 e 14 anni»
        return (-1,), fine
    if m["t"] and (chiude := re.compile(r"\s?\)").match(t, fine)):
        fine = chiude.end()
    return tuple(eta * (quanti if quanti and len(eta) == 1 else 1)), fine


def _membro(t: str, i: int, dopo_e: bool) -> tuple[_Gruppo, int] | None:
    """Una persona, o un gruppo, che comincia in i."""
    if m := _IO.match(t, i):
        return _Gruppo("io", 1, False), m.end()
    if m := _NOI.match(t, i):
        return _Gruppo("noi", _quanto(m["n"] or m["n2"] or m["n3"]), None), m.end()
    if m := _ANNI_FA_NOME.match(t, i):
        k = _quanto(m["k"]) if m["k"] else 1
        return _Gruppo(m["chi"] or "bambino", k, None, (_anni(m["n"], m["u"]),) * min(k, MASSIMO)), m.end()
    if m := _UNO_DI.match(t, i):
        return _Gruppo("bambino", 1, None, (_anni(m["n"], m["u"]),)), m.end()
    if m := _GIRATO.match(t, i):
        return _Gruppo(m["chi"], int(m["n"]), not m["chi"].startswith("adult")), m.end()
    if m := _UN_GRUPPO.match(t, i):
        chi, n = m["chi"], _quanto(m["n"]) if m["n"] else None
        _p, base, minore = _CHI[int(_QUALE.fullmatch(chi).lastgroup[1:])]
        if chi.startswith("piccol") and not (m["det"] or n) or chi.startswith("pe") and not re.search(r"\b(?:altr[aei]|other)\s", m["det"]):   # «piccolo» e' una persona solo con «il»; «due persone, me e Francesca» e' il totale
            return None
        if base == 1 and (n or 1) != 1 or base == -2 and not n:
            return None
        if _DELLA_COPPIA.fullmatch(chi) and re.search(r"\bmi[oa]\s", m["det"]):   # «io e la mia ragazza»
            minore = False
        if m["coda"] and re.search(r"\s(?:adult|grand|anzian)", m["coda"]):
            minore = False if minore is None else minore
        if m["coda"] and re.search(r"\spiccol", m["coda"]) or minore is None and base == 0 and chi.startswith("ragazz") and not re.search(r"\baltr[ie]\s", m["det"]):
            minore = True if minore is None else minore
        quanti = 2 * n if base == -2 else n * 2 if base == 2 and n and chi in ("coppia", "couple") else base or n
        if base == 2 and n and n != 2 and chi not in ("coppia", "couple"):   # «i tre gemelli»
            quanti = n
        return _Gruppo(chi, quanti, minore), m.end()
    if m := _I_MIEI.match(t, i):
        return _Gruppo("genitori", 2, False), m.end()
    if m := _ALTRI_N.match(t, i):
        return _Gruppo("altri", _quanto(m["n"] or m["n2"]), None), m.end()
    if m := _ANIMALE.match(t, i):
        return _Gruppo("cane", 0, None), m.end()
    if m := _TANTI.match(t, i):
        return _Gruppo("tutti", None, None), m.end()
    if (m := _NOME.match(t, i)) and (m["sicuro"] or dopo_e or _PRIMA_DELL_ETA.match(t, m.end())["c"] and _le_eta(t, m.end(), 1)[0]):
        return _Gruppo(m[0].lstrip("§¤"), 1, None), m.end()
    return None


def _fila(t: str, i: int) -> tuple[list[_Gruppo], int, bool]:
    """La fila di persone che comincia in i: (gruppi, dove finisce, resta un dubbio)."""
    gruppi, fine, dopo_e, nomi, inizio, incerta = [], i, False, set(), i, False
    while len(gruppi) < 30:
        if not (x := _membro(t, i, dopo_e)):
            if dopo_e and not _CLAUSOLA.match(t, i) or gruppi and re.match(r"[§¤]", t[i:i + 1]):   # «e tutta la banda»: qualcuno c'e', e non si sa chi
                return gruppi, fine, True
            break
        nome, (g, fine) = t[i:i + 1] in "§¤", x
        due_nomi, contato = t.count("§", i, fine) > 1, bool(_CONTATO.match(t, i))
        di_fila = nome and " " in t[i:fine] or due_nomi   # «Luca Sara», «mio figlio Luca Sara»: nome e cognome, o due persone dette a voce?
        if g.quanti != 0 and g.chi != "tutti" and not g.eta:
            eta, dove = _le_eta(t, fine, g.quanti)
            if eta == (-1,) or eta and g.quanti and len(eta) != g.quanti:
                return gruppi, fine, True
            if eta:
                g, fine = g._replace(eta=eta, quanti=g.quanti or len(eta)), dove
                if m := re.compile(r"\s§\w+(?=\s*(?:[,.;:!?)]|$)|\s(?:e|ed|and)\b)").match(t, fine):   # «mio figlio di 9 anni Andrea»
                    fine = m.end()
            elif g.quanti != 1 and not nome and (m := _SOLO_NOMI.match(t, fine)):   # «i due bambini, Luca e Anna»: sono loro
                if len(re.findall(r"[§¤]", m["nomi"])) != (g.quanti or 0):
                    return gruppi, fine, True
                fine = m.end()
        # «nostro figlio, Andrea»: un altro, o e' lui?
        if nome and not dopo_e and gruppi and gruppi[-1].chi not in nomi | {"io", "noi"} and not (g.eta and g.eta[0] < 18 and gruppi[-1].minore is False):
            return gruppi, fine, True
        if gruppi and not dopo_e and not nome and g.chi not in ("io", "noi", "tutti") and not _DOPO_CHI_VIENE.match(t, fine):
            return gruppi, fine, True
        if due_nomi or not nome and _NON_E_LEI.search(t[i:fine]) and re.match(r"\s(?:e|ed|and)\s§", t[fine:fine + 6]):   # «mio marito Luca Sara», «mia moglie Luca e Sara»: a voce, quanti sono?
            incerta = True
        nomi |= {g.chi} if nome else set()
        gruppi.append(g)
        poi = _POI.match(t, fine) or _ATTACCATO.match(t, fine) or _IO_IN_FONDO.match(t, fine) or contato and _UN_ALTRO.match(t, fine)
        if not poi:
            break
        if di_fila and (due_nomi or not dopo_e) and "," not in t[inizio:poi.end()]:   # «siamo Luca Sara e io»: a voce sono tre. Con le virgole («Marta Verdolini, Luca e io») o dopo una «e» («io e Marta Verdolini») e' una persona sola
            incerta = True
        i, dopo_e = poi.end(), bool(poi.re is _POI and (poi["e"] or poi["e2"]))
    # «io mia moglie un amico e mio fratello», «io mia moglie i bambini e i nonni», «2 adulti 1 ridotto»: subito dopo ce n'e' un altro, e la fila non l'ha preso
    altro = _membro(t, fine + 1, False) if gruppi and t[fine:fine + 1] == " " else None
    return gruppi, fine, incerta or bool(altro and altro[0].quanti != 0 and altro[0].chi not in ("io", "noi", "tutti") or gruppi and _ALTRO_BIGLIETTO.match(t, fine))


def _frase(t: str, da: int, a: int) -> tuple[int, int]:
    """La frase che contiene il tratto da-a."""
    inizio = max((m.end() for m in _FINE_FRASE.finditer(t, 0, da)), default=0)
    dopo = _FINE_FRASE.search(t, a)
    return inizio, dopo.start() if dopo else len(t)


def _finite(gruppi: list[_Gruppo], totale: int | None) -> list[Persona] | None:
    """I gruppi, persona per persona. Un gruppo solo senza numero lo dice il totale."""
    gruppi = [g for g in gruppi if g.quanti != 0]
    ignoti = [k for k, g in enumerate(gruppi) if g.quanti is None]
    if len(ignoti) > 1 or ignoti and not totale:
        return None
    if ignoti:
        manca = totale - sum(g.quanti or 0 for g in gruppi)
        if manca < (2 if gruppi[ignoti[0]].chi != "tutti" else 1):
            return None
        gruppi[ignoti[0]] = gruppi[ignoti[0]]._replace(quanti=manca)
    if sum(g.quanti for g in gruppi) > MASSIMO or sum(g.chi == "io" for g in gruppi) > 1:
        return None
    # «2 adulti e 2 ragazzi», «noi due e il piccolo»: di la' gli adulti, di qua i minori
    contro, fuori = any(g.chi.startswith("adult") for g in gruppi), []
    coi_piccoli = any(g.minore or any(e < 18 for e in g.eta) for g in gruppi)
    for g in gruppi:
        minore = g.minore
        if minore is None and not g.eta:
            minore = False if g.chi == "noi" and coi_piccoli else True if contro and re.match(r"figli|ragazz|son|daughter|boy|girl|nipot|gemell|twin", g.chi) else None
        for k in range(g.quanti):
            eta = g.eta[k] if g.eta else 0 if _NEONATI.match(g.chi) else None
            fuori.append(Persona("io" if g.chi == "noi" and not k and minore is False else g.chi if g.chi not in ("noi", "tutti", "altri") else "", eta, minore if eta is None else eta < 18))
    return fuori


def _eta_piu_avanti(t: str, gruppi: list[_Gruppo], dopo: int) -> list[_Gruppo]:
    """«… e i due ragazzi. I ragazzi hanno 9 e 13 anni»: le eta' dette nella frase dopo."""
    senza = [k for k, g in enumerate(gruppi) if not g.eta and g.quanti != 0 and re.match(r"figli|ragazz|bamb|bimb|picc|gemel|nipot|kid|child|son|daugh|boy|girl|twin|minor", g.chi)]
    if len(senza) != 1:
        return gruppi
    g = gruppi[senza[0]]
    for m in (_ETA_DOPO if g.quanti != 1 else _ETA_DOPO_UNO).finditer(t, dopo):
        eta, _fine, _a = _lista_eta(t, m.end(), g.quanti)
        if eta and (len(eta) == g.quanti or g.quanti is None and len(eta) > 1 or len(eta) == 1 and g.quanti):
            gruppi = [*gruppi]
            gruppi[senza[0]] = g._replace(quanti=g.quanti or len(eta), eta=tuple(eta * (g.quanti if g.quanti and len(eta) == 1 else 1)))
            break
    return gruppi


_UN_ORA = re.compile(rf"\b(?:alle|ore|verso le|per le|at|around)\s(?:ore\s)?(?:\d{{1,2}}(?:[:.,]\d{{2}})?|{_PAROLE_N})\s$|(?<![\w.,:])(?:[01]?\d|2[0-3]):[0-5]\d\s$|(?<!\d\s)\b(?:per|for)\s(?:[01]?\d|2[0-3])\.(?:00|15|30|45)\s$|"
                     r"\b(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|giorno)\s(?:[5-9]|[12]\d|3[01])\s$")   # «per 20.30 per 4», «tavolo 20:30 per 4», «sabato 9 per 4»: un'ora o un giorno, non un conto. «Sabato 3 per 2» puo' essere un'offerta, «per 12.50 per 3» un prezzo


def _i_totali(t: str) -> list[tuple[int, int, int]]:
    """[(quanti, da, a)]: «siamo in quattro», «un tavolo per 6», «party of 4»."""
    fuori = []
    for r in _TOTALI:
        for m in r.finditer(t):
            if re.match(r"[:.,]\d", t[m.end("n"):m.end("n") + 2]):   # «per 20.30», «per 20:30», «per 1,5 ore»: un'ora o un numero con la virgola, non persone
                continue
            if re.match(r"\s(?:e|ed)\s(?:15|30|45|mezza|mezzo|un quarto|quindici|trenta|quarantacinque)\b(?!\s(?:person|post))", t[m.end("n"):m.end("n") + 24]):   # «per 20 e 30 per 4»
                continue
            if not (n := _quanto(m["n"])) or re.search(rf"(?<![\w])(?:\d[\d.,]*|{_PAROLE_N})\s$", t[max(0, m.start() - 18):m.start()]) and m[0][:2] in ("pe", "x ", "fo") and not _UN_ORA.search(t[max(0, m.start() - 30):m.start()]):   # «347 per 28»; ma «alle 20 per 5» si'
                continue
            if re.search(r"(?:\b(?:ogni|altr[ei]|other|every|su|di)|[-/])\s?$", t[max(0, m.start("n") - 8):m.start("n")]) and not re.search(r"\b(?:da|di|per|for|of)\s$", m[0][:m.start("n") - m.start()]):
                continue
            fuori.append((n, m.start(), m.end("n")))
    return fuori


def persone(chiesto) -> list[Persona] | None:
    """Chi viene, contato con le parole dell'utente. None = non lo dice, o non e' sicuro."""
    return _persone(chiesto)[0]


def per_tutto(chiesto) -> bool:
    """«Siamo in quattro»: vale per tutto quello che ha chiesto. «Un tavolo per 4» solo per il tavolo."""
    return _persone(chiesto)[1]


def ci_ripensa(testo) -> bool:
    """Nel resto della richiesta si corregge, o qualcuno manca o si aggiunge: «anzi no, facciamo 5»."""
    t = _NON_SONO_PERSONE.sub(" . ", _testo(testo))
    return any(r.search(t) for r in (_SI_CORREGGE, _PERO, _SI_CAMBIA, _NON_VIENE, _IO_NO, _ALTRI_ANCORA, _ALTRE_VOLTE, _TOLTI, _IN_PIU))


def _persone(chiesto) -> tuple[list[Persona] | None, bool]:
    if not isinstance(chiesto, str) or not chiesto.strip() or len(chiesto) > 6000:
        return None, False
    t = _testo(chiesto)
    if _PER_ALTRI.search(t) or _IN_PIU.search(t) or _PIU_D_UNO.search(t) or _DI_CASA.search(t) or _SI_CAMBIA.search(t) or _ALTRE_VOLTE.search(t) or _O.search(t) and re.search(rf"\b(?:siamo|saremo|per|for|we are|are|in)\s(?:in\s)?{_O.pattern}|{_O.pattern}\s(?:{_PERS}|{_PARENTE})\b", t):
        return None, False
    io_no, totali = _IO_NO.search(t), _i_totali(t)
    if _NON_VIENE.search(_IO_NO.sub(" ", t)):
        return None, False
    file, i = [], 0
    for m in re.finditer(rf"(?<![\w'§¤-])(?=(?:{_DET})?(?:{_N}|{_AGG}(?:{_PARENTE})(?!\w)|io\b|me\b|i\s(?:miei|nostri)\b|noi\b|§|a\s\d|a\s\w+-|a\s\w+\syear))", t):
        if m.start() < i:
            continue
        gruppi, fine, dubbio = _fila(t, m.start())
        if gruppi:
            file.append((gruppi, m.start(), fine, dubbio))
            i = max(fine, m.start() + 1)
    speciali = bool(_SPECIALI.search(t))
    buone, usate = [], []
    for gruppi, da, a, dubbio in file:
        if da < (usate[-1][1] if usate else 0):
            continue
        prima, dopo, chi = t[max(0, da - 90):da], t[a:a + 90], {g.chi for g in gruppi}
        con_me = bool(_CON_ME.search(prima))
        forte, gente = bool(_FORTE.search(prima)), sum(g.quanti or 2 for g in gruppi)
        inizia, finisce = _frase(t, da, a)
        dubbio = dubbio or bool(re.search(r"[§¤]\w+\s?,\s?(?:e\s|ed\s)?$", prima))   # «siamo Tobia, mia moglie ed io»
        if chi & {"io", "noi"}:
            piu = _E_CON.match(t, a) if _ANDIAMO.match(t, a) else None
            if piu and piu.end() <= finisce and (altri := _fila(t, piu.end()))[0]:   # «io e mia moglie partiamo coi due ragazzi»
                gruppi, a, dubbio = [*gruppi, *altri[0]], altri[1], dubbio or altri[2]
                gente = sum(g.quanti or 2 for g in gruppi)
            isolata = bool(re.match(r"\s*(?:$|[.,;:!?)])", t[a:a + 4])) and (not t[inizia:da].strip() or bool(re.search(r"[,:(]\s?$", prima)))
            vale = (gente > 1 or "noi" in chi) and (con_me or forte or isolata or bool(_ANDIAMO.match(t, a)))
        elif con_me:
            gruppi, vale = [_Gruppo("io", 1, False), *gruppi], True
        elif chi and all(g.chi.startswith(("adult", "bambin", "ragazz", "child", "kid", "neonat", "minor", "infant", "bimb")) or g.eta for g in gruppi) and any(g.chi.startswith("adult") for g in gruppi):
            vale = True   # «2 adulti e 2 bambini»
        elif _DI_CUI.search(prima) and _DI_CUI.search(prima).end() == len(prima):
            vale = "di cui"
        elif re.search(rf"\b(?:{_VERBO}|we are|we're|we'll be|there are|there will be)\s{_SOLO}$", prima) and not chi <= {"tutti", "persone", "people", "persone"}:
            vale = gente > 1
        else:
            vale = bool(io_no) and forte and gente > 0 and "tutti" not in chi
        if vale:
            buone.append((gruppi, da, a, dubbio, vale))
            usate.append((da, a))
    dette = [x[2] for x in totali] + [b[2] for b in buone]
    pulito = _NON_SONO_PERSONE.sub(lambda m: " " * len(m[0]), t) if dette else ""
    if any(m.start() >= min(dette) for r in (_SI_CORREGGE, _PERO) for m in r.finditer(pulito)) or any(not any(b[1] <= m.start() < b[2] for b in buone) for m in _ALTRI_ANCORA.finditer(pulito)):
        return None, False
    gente = _insieme(t, buone, totali, io_no, file)
    if gente and any(_quanto(m["n"]) != len(gente) for r in (*_ALTRO_NUMERO, _TANTI_POSTI) for m in r.finditer(pulito)):
        return None, False
    if not gente or len(gente) > 1 and _SOLO_PER_ME.search(t):
        return None, False
    in_generale = any(_IN_GENERALE.search(t[max(0, da - 26):a]) for da, a in [*((x[1], x[2]) for x in totali if x[0] == len(gente)), *((b[1], b[2]) for b in buone)])
    if not in_generale and len({m.lastgroup for m in _UNA_COSA.finditer(t)}) > 1:
        return None, False   # «un tavolo per 4, e i biglietti del treno»: quanti ne vanno in treno non l'ha detto. «Siamo in quattro» invece vale per tutte e due
    if _TUTTI_GRANDI.search(t):
        gente = [p._replace(minore=False) if p.minore is None else p for p in gente]
    return ([p._replace(minore=None) if p.eta is None and p.minore is False else p for p in gente] if speciali else gente), in_generale


def solo_eta(risposta) -> list[int]:
    """«9 e 13 anni», «hanno 9 e 13», «uno 9 e l'altra 13»: solo eta', la risposta a «quanti anni hanno?». [] = dice altro."""
    if not isinstance(risposta, str) or not 0 < len(risposta) < 90:
        return []
    t = re.sub(r"^(?:ciao|si|allora|certo|i ragazzi|i bambini|i figli|i piccoli|loro|sono|they are|they're|the kids are)\b[\s,:]*", "", _testo(risposta).strip(" .!"))
    t = re.sub(r"^(?:ne\s)?(?:hanno|ha|sono di|di|are)\s(?:rispettivamente\s)?", "", t)
    eta, fine = _uno_per_uno(t, 0)
    if not eta or t[fine:].strip(" .!"):
        eta, fine, _anche = _lista_eta(t, 0, None)
    return eta if eta and not t[fine:].strip(" .!") else []


_GENTE = re.compile(rf"(?<![\w'])(?:{_N}|(?:{_PARENTE}|{_PERS}|io|me|noi|us|we|myself|alone)(?!\w))|\b(?:da sol[oaie]|famiglia|family|gruppo|tranne|eccetto|except)\b")


def ne_parla(risposta) -> bool:
    """Una risposta breve che cambia quanti sono, o potrebbe: «no, in 5», «facciamo cinque», «sì ma senza mia moglie», «viene anche Marta». Non «sì, alle 20:30», «il telefono è 333 5550142», «domenica 10»."""
    t = _NON_SONO_PERSONE.sub(" . ", _testo(risposta))
    return bool(_GENTE.search(t) or _IN_PIU.search(t) or _NON_VIENE.search(t) or _IO_NO.search(t) or re.search(r"[§¤]", t) and re.search(rf"{_SI_AGGIUNGE.pattern}|\b(?:senza|without)\b", t))


def _insieme(t: str, buone: list, totali: list, io_no, file: list) -> list[Persona] | None:
    """La fila e il totale messi insieme: devono tornare."""
    if len(buone) + len(totali) > 12 or len(file) > 60:   # un elenco, o un testo incollato: non e' piu' una persona che dice chi viene
        return None
    dentro = lambda da, a: any(x <= da and a <= y for _g, x, y, *_ in buone)  # noqa: E731
    totali = [x for x in totali if not dentro(x[1], x[2]) and not any(da <= x[2] - 1 < a for _g, da, a, *_ in buone)]
    if len({n for n, *_ in totali}) > 1 or any(n > MASSIMO for n, *_ in totali) or any(d for *_, d, _v in buone) or buone and _ALTRA_GENTE.search(t):
        return None
    totale = totali[0][0] if totali else None
    piene = [b for b in buone if b[4] != "di cui"]
    parte = [b for b in buone if b[4] == "di cui"]
    tratti = [(b[1], b[2]) for b in buone] + [(da, a) for _n, da, a in totali]
    if not tratti:
        solo = _DA_SOLO.search(t)
        return [Persona("io", None, False)] if solo and not io_no and not _dubbio(t, [solo.span()], file, set()) else None
    if _dubbio(t, tratti, file, {g.chi for b in buone for g in b[0]}):
        return None
    if len(piene) > 1:   # detta due volte: vale se e' la stessa
        viste = [_finite(_eta_piu_avanti(t, b[0], b[2]), totale) for b in piene]
        if None in viste or len({len(v) for v in viste}) > 1:
            return None
        piene = [max(zip(piene, viste), key=lambda x: sum(p.eta is not None for p in x[1]))[0]]
    if piene:
        gruppi = piene[0][0]
        if bool(io_no) == any(g.chi in ("io", "noi") for g in gruppi):
            if io_no:
                return None
        fuori = _finite(_eta_piu_avanti(t, gruppi, piene[0][2]), totale)
        return None if fuori is None or not fuori or totale and len(fuori) != totale else fuori
    if io_no or not totale:
        return None
    if not parte:   # «siamo in quattro, i bambini hanno 6 e 9 anni»
        m = _ETA_DOPO.search(t)
        eta = _lista_eta(t, m.end(), None)[0] if m else []
        parte = [([_Gruppo("bambini", len(eta), True, tuple(eta))], 0, 0, False, "di cui")] if 1 < len(eta) < totale else []
    if parte:
        piccoli = _finite(_eta_piu_avanti(t, parte[0][0], parte[0][2]), None) if len(parte) == 1 else None
        if not piccoli or len(piccoli) >= totale or not all(p.minore for p in piccoli):
            return None
        return [Persona("", None, False)] * (totale - len(piccoli)) + piccoli
    return [Persona("io", None, False)] if totale == 1 else [Persona("", None, None)] * totale


def _dubbio(t: str, tratti: list[tuple[int, int]], file: list, chi: set) -> bool:
    """Vicino a chi viene c'e' un «forse», un «tranne», o qualcun altro che non si e' capito se viene."""
    famiglie = {_famiglia(c) for c in chi}
    v_dopo = lambda y: bool(chi) and bool(re.match(r"\s*(?:[,.;:!?)]|$)|\s(?:e|ed|and|con)\b", t[y:y + 6]))  # noqa: E731   «… e mia figlia di 13»: un'altra
    for da, a in tratti:
        inizia, finisce = _frase(t, da, a)
        prima, dopo = t[max(inizia, da - 34):da], t[a:min(finisce, a + 34)]
        if _FORSE.search(prima) or _FORSE.match(dopo.lstrip(" ,(")) or _FORSE.search(t[da:a]) or _MAGARI.search(t[inizia:finisce]) or _TOLTI.search(t[inizia:finisce]) or _PRESTO.search(t[inizia:finisce]):
            return True
        if re.match(rf"\s?,?\s?(?:e\s)?(?:forse|magari|maybe|perhaps|probabilmente|anzi|no)\s(?:[\w']+\s){{0,3}}?(?:{_N}|{_PARENTE})", t[a:a + 80]):
            return True
        for gruppi, x, y, _d in file:   # «per 4, piu' i bambini»; «siamo in due con un bambino»
            if any(u <= x < v or u < y <= v for u, v in tratti) or all(g.chi in ("tutti", "io", "noi", "cane") for g in gruppi):
                continue
            altri = {_famiglia(g.chi) for g in gruppi} - famiglie
            if inizia <= x < finisce and (altri or v_dopo(y)) and re.search(r"(?:\b(?:con|coi|col|e|ed|piu|per|anche|pure|insieme a|assieme a|with|and|plus|for|or|o)|[+&])\s$", t[max(0, x - 14):x]) and not re.search(r"\bcompleann\w+\s(?:di|per)\s$", t[max(0, x - 24):x]):
                return True
    for gruppi, x, y, _d in file:   # «Aggiungi anche mio cugino»
        if any(u <= x < v or u < y <= v for u, v in tratti) or all(g.chi in ("tutti", "io", "noi", "cane") for g in gruppi):
            continue
        if {_famiglia(g.chi) for g in gruppi} - famiglie and (_SI_AGGIUNGE.search(t[max(_frase(t, x, y)[0], x - 40):x]) or _SI_AGGIUNGE.match(t[y:y + 30].lstrip())):
            return True
    return False


def _famiglia(chi: str) -> str:
    """I ragazzi, i figli e i bambini di prima sono sempre loro."""
    return "piccoli" if re.match(r"figli|ragazz|bamb|bimb|picc|gemel|nipot|kid|child|son|daugh|boy|girl|twin|minor|neonat|baby|infant|adolesc|teen|toddl", chi) else re.sub(r"[aeio]\Z", "", chi)


# ---------------------------------------------------------------- fasce()
MINORI = ("ragazzi", "bambini", "neonati", "ridotti", "minori")
_VOCI = (("adulti", r"adult(?:[oaie]|s)?|inter[oaie]|grown-?ups?|prezzo pieno|tariffa piena|full (?:price|fare)"), ("neonati", r"neonat[oaie]|lattant[ei]|infants?|newborns?|bab(?:y|ies)"), ("ragazzi", r"ragazz\w{1,4}|adolescent[ei]|teens?|teenagers?|youths?|juniors?"),
         ("bambini", r"bambin[oaie]|bimb[oaie]|piccoli|children|child|kids?|toddlers?|minorenn[ei]|minori(?!\s(?:di|dei|degli|a)\b)|minore(?!\s(?:di|dei)\b)"), ("ridotti", r"ridott[oaie]|riduzion[ei]|reduced|concessions?|concessionary"),
         ("anziani", r"anzian[oaie]|seniors?|pensionat[oaie]|terza eta"), ("giovani", r"giovan[ei]|young (?:adults?|people)"), ("studenti", r"student[ei]?s?|studentess[ae]|universitar[ie]"), ("altri", r"disabil[ei]|invalid[ie]|resident[ei]|soci[oe]?|accompagnator[ei]|militari|insegnanti|docenti|disabled|carers?|members?"))
_VOCE = re.compile(r"(?<![\w-])(?:" + "|".join(f"(?P<{k}>{v})" for k, v in _VOCI) + r")(?![\w-])")
_U = r"(?P<u>ann[oi]|years?(?:\sold)?|yrs?(?:\sold)?|y/?o|mesi|months?(?:\sold)?)(?!\w)"
_Q = r"(?:ai\s|agli\s|dei\s|degli\s|i\s|gli\s|the age of\s|age\s|di\s)?"
_TRATTI = tuple((genere, re.compile(r)) for genere, r in (
    ("sotto", rf"\bnon\s(?:ha|hanno|abbia|abbiano)\s(?:ancora\s)?compiuto\s(?:i\s|gli\s|il\s)?(?P<b>\d{{1,2}})(?!\d|[.,:/-]\d)[°º]?(?:\s?{_U})?"),
    ("da", rf"\b(?:ha|hanno|abbia|abbiano)\s(?:gia\s)?compiuto\s(?:i\s|gli\s|il\s)?(?P<a>\d{{1,2}})(?!\d|[.,:/-]\d)[°º]?(?:\s?{_U})?(?P<su>)"),
    ("tra", rf"\b(?:da|dai|dagli|dall'|tra|tra i|tra gli|fra|fra i|fra gli|from|between|aged?|ages)\s?(?P<a>\d{{1,2}})(?:\s?(?:anni|mesi|years?|months?|compiuti)){{0,2}}(?:\s?[-–—/]\s?|\s(?:a|ai|agli|e|e i|e gli|to|and|through)\s|\sall')(?P<b>\d{{1,2}})(?!\d)(?:\s?{_U})?"),
    ("tra", rf"(?<![\d.,:/€-])(?P<a>\d{{1,2}})\s?(?:[-–—/]|\sto\s)\s?(?P<b>\d{{1,2}})(?!\d|[.,:/-]\d)(?:\s?{_U})?"),
    ("fino", rf"\b(?:fino|sino|entro|up to|until|massimo|max\.?)\s(?:a\s)?{_Q}(?P<b>\d{{1,2}})(?!\d|[.,:/-]\d)(?:\s?{_U})?"),
    ("fino", rf"(?<![\d.,:/€-])(?P<b>\d{{1,2}})(?:\s?{_U})?\s(?:and under|or under|and younger|or younger|o meno|e meno)(?!\w)"),
    ("sotto", rf"\b(?:sotto|al di sotto|under|minori|minore|meno|inferiore|inferiori|younger than|less than|below)\s{_Q}(?:a\s)?(?P<b>\d{{1,2}})(?!\d|[.,:/-]\d)s?(?:\s?{_U})?"),
    ("oltre", rf"\b(?:over|oltre|sopra|maggiori|maggiore|superiore|superiori|piu|older than|above)\s{_Q}(?:a\s)?(?P<a>\d{{1,2}})(?!\d|[.,:/-]\d)s?(?:\s?{_U})?"),
    ("da", rf"(?<![\d.,:/€-])(?P<a>\d{{1,2}})(?:\s?{_U})?\s?(?P<su>\+(?!\s?\d)|\b(?:in su|in poi|e oltre|ed oltre|o piu|e piu|compiuti|and over|and above|and up|and older|or older|or over|or more|upwards)(?!\w))"),
    ("da", rf"\b(?:da|dai|dagli|a partire da|a partire dai|a partire dagli|compiuti i|from|aged)\s(?P<a>\d{{1,2}})(?!\d|[.,:/-]\d)(?:\s?{_U})?(?P<su>\s?(?:in su|in poi|compiuti|e oltre|ed oltre|and over|and up|and older|or older|upwards)(?!\w))?")))
_NON_ANNI = re.compile(r"\s?(?:€|\$|£|%|°|euro?\b|eur\b|chf\b|person\w*|pers\b|ospit\w+|posti|letti|seats?|people|guests?|pax|giorn\w+|nott\w+|nights?|days?|or[ae]\b|h\b|hours?|minut\w*|min\b|km|kg|cm|mt?\b|mq|metri|litri|volte|minori\b|adult\w+|bambin\w+|ragazz\w+|gennaio|febbraio|marzo|"
                       r"aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may\b|june|july|august|september|october|november|december)|[:]\d|[.,]\d")
_NON_COMPIUTI = re.compile(r"\s?\(?(?:anni\s)?(?:non (?:ancora )?compiuti|esclus[oi]|excluded|not included|exclusive)\b")
_NON_SI_CONTA = re.compile(r"\bnon\s(?:si\s)?(?:prenota(?:no)?|conta(?:no)?|indica(?:no)?|segna(?:no)?|inserisc\w+|conteggia(?:no)?|occupa(?:no)?)\b|\bnon\s(?:va|vanno|viene|vengono|devono essere|deve essere|sono|e')\s(?:\w+\s)?(?:contat|prenotat|indicat|inserit|conteggiat|segnat|dichiarat|aggiunt|segnalat)\w+|"
                           r"\bnon\s(?:serve|occorre|e' necessari\w|e necessari\w|hanno bisogno|ha bisogno|necessita(?:no)?)\s(?:di\s)?(?:alcun\s|il\s|un\s|la\s)?(?:prenot\w+|bigliett\w+|contarl\w|indicarl\w|inserirl\w|aggiungerl\w|posto)|\bsenza\s(?:bisogno di\s)?(?:prenotazion\w+|prenotare|biglietto)\b|\bin braccio\b|"
                           r"\b(?:do not|don't|does not|doesn't)\s(?:need|require|count|have to be)\b|\bno\s(?:ticket|booking|reservation)s?\s(?:is\s|are\s)?(?:needed|required|necessary)\b|\bnot\s(?:be\s)?(?:counted|booked|added)\b|\bon\s(?:your|an adult's|a parent's|their parents?'?s?)\slaps?\b")
_ALTRA_REGOLA = re.compile(r"\bvietat\w+|\bdiviet\w+|\baccompagnat\w+|\bobblig\w+|\bautorizza\w+|\bconsigliat\w+|\badatt[oaie]\b|\bpatent\w+|\bcasc\w+|\bresponsab\w+|\bnon ammess\w+|\bnon possono\b|\bnon puo\b|\baccompanied\b|\bnot (?:allowed|permitted|admitted)\b|\brecommended\b|\bsuitable\b|\bseggiolin\w+|\bcintur\w+|\bmust\b|\bsul territorio\b|\battiv\w+\sda\b")
_SI_PAGA = re.compile(r"€|\$|£|\beuro?\b|\bgratis\b|\bgratuit\w+|\bfree\b|\bridott\w+|\bpaga(?:no)?\b|\bprezzo\b|\btariff\w+|\bfare\b|\bprice\b|\bscont\w+")
_PACCHETTO = re.compile(r"\bfamigli\w+|\bfamily\b|\bfamilies\b|\bpacchett\w+|\bpackage\b|\bgrupp[oi]\b|\bgroups?\b|\bscuol\w+|\bscolaresch\w+|\bschools?\b|\bcomitiv\w+")
_DA_ADULTO = re.compile(r"\b(?:pag|viaggi|cont|consider|entr|val|prenot|tratt|charg|count|pay|travel|treat)\w*\s(?:(?!accompagn)\w+\s){0,3}?(?:(?:come|as|like)\s(?:(?:gli|un|an?|the)\s)?|da\s)adult|\bconsider\w*\s(?:gia\s)?adult|"
                        r"\b(?:pag|acquist|compr|serv|occorr|pay|need)\w*\s(?:(?!meta|mezz|ridott|half)\w+\s){0,2}?(?:(?:bigliett\w|tariff\w|prezz\w|ticket|fare|price)\s(?:inter[oa]|pien[oa])|full\s(?:ticket|fare|price))\b")   # «i ragazzi dai 13 anni pagano come gli adulti»
_GRATIS = re.compile(r"\bgratis\b|\bgratuit\w+|\bfree\b|\bscont\w+|\bomaggio\b|\besent[ei]\b|\bnon pag\w+|%|\bdiscount\w*")
_COSTA = re.compile(r"(?:€|\$|£)\s?\d+(?:[.,]\d+)?|(?<![\d.,])\d+(?:[.,]\d+)?\s?(?:€|\$|£|%|euro?\b|eur\b)|(?<![\d.,])\d+[.,]\d{2}\b|\b20\d\d\b|(?<![\d.,])\d{1,3}\W*$")
_DI_TARIFFA = re.compile(   # le parole che servono a dire chi paga quanto. Una in piu' («miniclub», «taglia», «biciclette»), e la riga parla d'altro
    r"(?:come|il|lo|la|i|gli|le|l|un|uno|una|di|del|dello|della|dei|degli|delle|dell|d|al?|allo|alla|ai|agli|alle|all|da|dal|dallo|dalla|dai|dagli|dalle|dall|in|nel|nello|nella|nei|negli|nelle|su|sul|sulla|sui|sulle|con|per|tra|fra|ed?|od?|oppure|ma|se|che|chi|cui|quest[oaie]|quell[oaie]|ogni|tutt[oaie]|"
    r"sol[oia]|soltanto|anche|liber[oaie]|spetta(?:no)?|diritto|si applica|applica(?:no)?|valid[oaie]|necessari[oa]|giornalier[oaie]|senza|sedere|invece|mentre|quindi|cioe|non|si|ci|son[oa]|siano|sia|essere|viene|vengono|vanno|va|vale|valgono|h?a|hanno|abbiano|abbia|deve|devono|poi|oltre|piu|meno|fino|sino|entro|sopra|sotto|almeno|massimo|minimo|max|min|ann[oi]|mes[ei]|eta|anagrafica|giorn[oi]|nott[ei]|data|momento|partenza|"
    r"soggiorn[oa]|soggiornano|testa|person[ae]|cad|cadauno|tratt[ae]|cors[ae]|andata|ritorno|singol[oa]|ferial[ei]|festiv[oi]|weekend|fine|settimana|stagione|alta|bassa|media|estate|inverno|nulla|niente|meta|mezz[oa]|braccio|document[oi]|tessera|identita|carta|online|cassa|special[ei]|normal[ei]|standard|base|unic[oa]|nostr[oaie]|"
    r"bigliett\w+|tariff\w+|prezz[oi]|cost[aoi]|costano|quot[ae]|ingress[oi]|entrat[ae]|entrano?|pag\w+|viaggi\w*|considera\w*|intend\w+|intes[oaie]|conta\w{0,2}|contat[oaie]|compiut[oaie]|compres[oaie]|inclus[oaie]|esclus[oaie]|gratuit\w+|gratis|scont\w+|omaggio|esent[ei]|occupa\w*|prenota\w*|indica\w*|inseri\w+|"
    r"seleziona\w*|scegli\w*|acquist\w+|serv(?:e|ono)|occorr\w+|rientra\w*|passegger[oi]|visitator[ei]|viaggiator[ei]|partecipant[ei]|ospit[ei]|client[ei]|categori[ae]|fasc(?:ia|e)|(?:superior|inferior|maggior|minor)[ei]|accompagnat[oaie]|genitor[ei]|post[oi]|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|"
    r"gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|euro?|eur|"
    r"the|an|of|for|from|to|and|or|with|on|at|by|up|until|under|over|between|aged?|ages|years?|old|yrs?|months?|is|are|be|as|full|half|reduced|free|only|each|per|people|guests?|passengers?|visitors?|travell?ers?|pay(?:s|ing)?|paid|charged?|counted|counts?|travels?|go(?:es)?|stays?|enters?|tickets?|fares?|prices?|rates?|"
    r"costs?|entry|entrance|admission|need|needs|require[sd]?|booked|do|does|not|no|lap|one|way|return|single|trip|day|night|inclusive|exclusive|younger|older|upwards|above|below|less|more|than|who|they|their|those|these|all|any|both|considered|when|if|s|t)")
_ALTRA_COSA = re.compile(r"\b(?:mini ?club|(?:baby|kids?'?|junior|teen) (?:club|park|dance)|animazion\w+|animator\w+|laborator\w+|workshops?|(?<!in )cors[oi] di|lezion\w+|lessons?|area giochi|parco giochi|giochi|playground|menu|noleggi\w*|affitt\w+|rentals?|hire|piscin\w+|pools?|centr[oi] estiv\w|summer camps?|campus|baby ?sitt\w+|"
                         r"spiagg\w+|ombrellon\w|escursion\w+|excursions?|ristorant\w+|restaurants?|colazion\w|breakfast|pranz\w|lunch|cen[ae]|dinner|buffet|mezza pensione|pensione completa|(?:half|full) board|cull[ae]|lettin\w|letto aggiunto|letti aggiunti|(?:terzo|quarto|terzi|quarti) lett[oi]|cots?|cribs?|extra beds?|"
                         r"tass[ae]|impost[ae]|(?:city|tourist) tax|supplement\w+|parcheggi\w*|parking|navett\w|shuttle|audio ?guid\w+|seggiol\w+|passeggin\w|attrezzatur\w+|ski ?pass|sci|ski|bici\w*|biciclett\w|bikes?|casc(?:o|hi)|tagli[ae]|sizes?|libr[oi]|books?|giocattol\w|toys?|torne[oi]|squadr[ae]|campionat\w|compleann\w|"
                         r"birthdays?|feste|(?:non|senza) accompagn\w+|unaccompanied)\b")
_PER_TANTI = re.compile(r"(?<![\d.,-])\d{1,2}\s(?:adult|bambin|ragazz|figli|bimb|child|kid)\w*(?!\s?\(?\d)")   # «2 adulti + 2 bambini fino a 12 anni: 89 euro» e' un pacchetto
_DICE_CHI = re.compile(r"\b(?:consider\w+|inten\w+|cont(?:a|ano|at[oaie])|viaggi\w+|charged|travels?|counted)\b")
_UNITI = re.compile(r"(?:\s?(?:anni|years?))?\s?(?:,|/|\s(?:e|ed|o|oppure|and|or))\s?(?:per\s|for\s)?(?:gli\s|i\s|the\s)?$")


def _eta_da(m: re.Match, genere: str) -> tuple[int, int, int]:
    """(da, a, l'eta' che resta dubbia), in anni."""
    mesi = str(m["u"] or "").startswith(("mes", "month"))
    n = lambda k: int(m[k]) // (12 if mesi else 1)  # noqa: E731
    fine = lambda k: (int(m[k]) + 11) // 12 - 1 if mesi else int(m[k])  # noqa: E731   «0-24 mesi»: chi ha compiuto due anni e' fuori
    if genere == "tra":
        return n("a"), fine("b"), -1
    if genere == "fino":
        return 0, fine("b"), -1
    if genere == "sotto":
        return 0, fine("b") if mesi else int(m["b"]) - 1, -1
    if genere == "oltre":
        return n("a"), PER_SEMPRE, n("a")
    return n("a"), PER_SEMPRE, -1


def _tratti(frase: str) -> list[tuple[int, int, int, int, int]]:
    """[(comincia, finisce, da, a, dubbia)] le fasce d'eta' di una frase: non i prezzi, i gruppi, gli orari."""
    visti = []
    for genere, r in _TRATTI:
        for m in r.finditer(frase):
            if any(x < m.end() and m.start() < y for x, y, *_ in visti) or not m["u"] and _NON_ANNI.match(frase, m.end()):
                continue
            prima, dopo = frase[max(0, m.start() - 26):m.start()], frase[m.end():m.end() + 24]
            vicina = bool((v := list(_VOCE.finditer(prima))) and re.fullmatch(r"\s?(?:[:(,|–—-]\s?)?(?:eta\s|di eta\s|aged?\s|under\s|biglietto\s|ticket\s)?", prima[v[-1].end():])) or bool(re.match(r"\s?[):,|–—-]?\s?(?:go\s|e\s)?(?:gratis|free|gratuit\w)\b", dopo)) or bool((x := _VOCE.search(dopo)) and re.fullmatch(r"\s?[):,|–—-]?\s?", dopo[:x.start()]))
            if not m["u"] and not vicina and not (genere in ("sotto", "oltre") and re.match(r"(?:under|over)\b", m[0])):
                continue
            da, a, dubbia = _eta_da(m, genere)
            fine = m.end()
            if a != PER_SEMPRE and (x := _NON_COMPIUTI.match(frase, fine)):
                a, fine = a - 1, x.end()
            if da <= a and da <= 99 and (genere != "da" or m["su"] or vicina or _VOCE.search(frase) or _SI_PAGA.search(frase)):
                visti.append((m.start(), fine, da, a, dubbia))
    return sorted(visti)


def _della_voce(m: re.Match | None) -> str:
    return next((k for k, v in m.groupdict().items() if v), "") if m else ""


def radici(testo) -> set[str]:
    """Le parole di un testo, senza le finali: «cava di marmo», «cave», «il marmo»."""
    return {p[:5] for p in re.findall(r"[^\W\d_]{3,}", quanto_in_tutto._piano(str(testo or "")[:4000]))}


def parla_d_altro(frase: str, cosa: tuple) -> bool:
    """«Miniclub», «Menù bambini», «Noleggio bici»: un'altra cosa dello stesso sito, che ha le sue eta'. A meno che sia proprio quella che l'utente prenota: lo dice lui, e lo dice la pagina."""
    return any(not (cosa and m[0][:5] in cosa[0] and m[0][:5] in cosa[1]) for m in _ALTRA_COSA.finditer(frase))


def _solo_chi_paga(frase: str, tratti: list, cosa: tuple) -> bool:
    """La frase dice chi paga da adulto e chi no, e nient'altro: tolti gli anni, i prezzi e chi viene non resta che un «biglietto», un «si considera», o il nome di quello che l'utente prenota."""
    if parla_d_altro(frase, cosa) or _PER_TANTI.search(frase) or not (_VOCE.search(frase) or _SI_PAGA.search(frase) or _DICE_CHI.search(frase)):
        return False
    nudo, da = "", 0
    for x, y, *_ in tratti:
        nudo, da = f"{nudo}{frase[da:x]} ", y
    nudo = _VOCE.sub(" ", _COSTA.sub(" ", nudo + frase[da:]))
    return not re.search(r"\d", nudo) and all(_DI_TARIFFA.fullmatch(p) or p[:5] in cosa[0] or p[:5] in cosa[1] for p in re.findall(r"[^\W\d_]+", nudo))


def fasce(righe, cosa: tuple | None = None) -> list[Fascia]:
    """Le regole delle eta' scritte dal sito, nelle etichette, nella pagina o nel rifiuto. Quelle che parlano d'altro (chi va accompagnato, i gruppi, i pacchetti) no. cosa: (le radici di quello che chiede l'utente, quelle
    del titolo e dell'indirizzo): le righe sono prese da una pagina intera, e vale solo quella che non parla d'altro; un tredicenne finiva fra gli adulti per il «Miniclub da 4 a 12 anni». None = il nome di un campo, o la risposta del sito a questo modulo."""
    fuori, letto = [], 0
    for riga in list(righe or [])[:600]:
        if not isinstance(riga, str) or not re.search(r"\d", riga) or letto > 100_000:
            continue
        letto += min(len(riga), 1500)
        qui, prima_c_era = len(fuori), ""
        for frase in re.split(r"(?<=[.;!?])\s+", quanto_in_tutto._piano(riga[:1500]))[:40]:
            tratti, titolo = _tratti(frase) if re.search(r"\d", frase) else [], prima_c_era
            prima_c_era = "" if tratti else frase
            if not tratti:
                if len(fuori) > qui and _NON_SI_CONTA.match(re.sub(r"^\W*(?:e|ed|questi|quindi|they|these|and)\s", "", frase)):   # «Bambini fino a 3 anni gratis. Non vanno prenotati.»
                    fuori[-1] = fuori[-1]._replace(si_conta=False)
                continue
            if _PACCHETTO.search(frase) or _ALTRA_REGOLA.search(frase) and not _SI_PAGA.search(frase) or cosa is not None and (parla_d_altro(titolo, cosa) or not _solo_chi_paga(frase, tratti, cosa)):
                qui = len(fuori)
                continue
            davanti = bool(_VOCE.search(frase[:tratti[0][0]]))
            for k, (x, y, da, a, dubbia) in enumerate(tratti):
                prima, dopo = frase[tratti[k - 1][1] if k else 0:x], frase[y:tratti[k + 1][0] if k + 1 < len(tratti) else len(frase)]
                viste = list(_VOCE.finditer(prima if davanti else dopo))
                quale = _della_voce(viste[-1 if davanti else 0]) if viste else ""
                if len(viste) > 1 and re.fullmatch(r"\s(?:e|ed|o|and|or)\s|\s?/\s?", (prima if davanti else dopo)[viste[-2 if davanti else 0].end():viste[-1 if davanti else 1].start()]):   # «adulti e ragazzi dai 13 anni»
                    quale = "altri"
                if not quale and k and fuori and _UNITI.fullmatch(prima):
                    quale = fuori[-1].voce
                if da >= 10 and _DA_ADULTO.search(dopo):
                    quale = "adulti"
                elif a <= 17 and quale == "adulti" or not quale and a <= 17:   # «fino a 3 anni gratis se accompagnati da un adulto»
                    quale = "minori"
                elif not quale and da >= 55:
                    quale = "anziani"
                if a == PER_SEMPRE and quale in ("ragazzi", "bambini", "neonati", "minori"):   # «ragazzi dai 13 anni»: fino a quando?
                    continue
                pezzo = (prima if k == 0 else "") + frase[x:y] + dopo
                conta = not _NON_SI_CONTA.search(pezzo)
                if not conta and re.search(r"\b(?:se|solo se|if)\b[^.;]{0,30}\b(?:in braccio|on (?:your|a))", pezzo):   # «gratis se in braccio»: e se no?
                    quale, conta = "altri", True
                fuori.append(Fascia(da, a, quale, conta, dubbia, bool(_GRATIS.search(pezzo))))
    return list(dict.fromkeys(fuori))


# ---------------------------------------------------------------- conto()
class _Campo(NamedTuple):
    nome: str
    tipo: str            # adulti, minori, anziani, eta, totale, altri; "" = non parla di quante persone
    voce: str            # la parola che usa: ragazzi, bambini, ridotti…
    fasce: tuple         # quelle scritte nel suo nome: «Bambini (4-11)»
    dentro: str


_RIEMPITIVO = re.compile(r"\b(?:numero|number|num|nr|n|di|dei|degli|delle|del|della|quant[ie]|how|many|of|the|biglietti|biglietto|tickets?|posti|posto|ingressi|ingresso|tariffa|tariffe|seleziona|inserisci|indica|scegli|select|enter|choose|no|totale|total|in|tutto|per|for|siete|sarete|"
                         r"viaggiano|partecipano|x|obbligatorio|required|paganti|a|partire|dai|da|ai|fino|anni|anno|years?|yrs?|old|eta|over|under|and|e|o|piu|su|oltre|sotto|i|gli|prezzo|euro|eur|cad|cadauno|each)\b")
_TOTALE = re.compile(r"(?:persone|persona|ospiti|ospite|coperti|partecipanti|passeggeri|viaggiatori|visitatori|commensali|invitati|people|persons|person|guests?|passengers|travell?ers|visitors|diners|pax|party size|size party|seats)(?:\s(?:persone|ospiti|guests|people))?")
_QUANTI_SIETE = re.compile(r"(?:in\s)?quanti (?:siete|sarete)|(?:(?:n|nr|num|numero|quanti|number of|how many)\s)?(?:di\s)?(?:posti|seats)(?:\sa sedere)?|how many (?:of you|are you|are there)")
_DI_ETA = re.compile(r"\W{0,6}(?:indica(?:re|te)?\s|inserisci\s|specifica(?:re)?\s|scrivi\s|qual e\s)?(?:l'|le\s)?(?:eta|anni|ages?)\b\W{0,3}(?:(?:de[il]|degli|delle|della|dell'|di|of|the|each|every|ogni|ciascun\w?|singoli?)\s?){0,3}(?:(?:prim|second|terz|quart)[oa]\s|\d\W{0,3})?"
                     r"(?:bambin|ragazz|figli|minor|bimb|neonat|child|kid|infant|teen)\w*|\W{0,6}(?:bambin|ragazz|figli|minor|bimb|child|kid|infant)\w*(?:'?s'?)?\W{0,3}(?:\d{1,2}\W{0,4})?(?:eta|ages?)\b(?!\W{0,3}\d{1,2}\W{0,3}(?:-|–|a\b|to\b))")
_ANZIANI = re.compile(r"nonn|bisnonn|genitor|suocer|madre|padre|mamma|papa|babbo|zi[oaie]\b|parent|grand(?:ma|pa|mother|father)|mother|father|mom|mum|dad|uncle|aunt|in-law")


def _campo(nome: str, dentro: str) -> _Campo:
    n = quanto_in_tutto._piano(nome)[:160]
    if _DI_ETA.match(n):
        return _Campo(nome, "eta", _della_voce(_VOCE.search(n)), (), dentro)
    sue = tuple(fasce([n]))
    nudo = re.sub(r"[^\w\s]|\d+", " ", re.sub(r"\([^()]*\)|(?:€|\$|£)\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?(?:€|\$|£|euro\b)", " ", n))
    if _QUANTI_SIETE.fullmatch(" ".join(nudo.split())):
        return _Campo(nome, "totale", "", sue, dentro)
    nudo = " ".join(_RIEMPITIVO.sub(" ", nudo).split())
    voci = [_della_voce(m) for m in _VOCE.finditer(nudo)]
    if nudo and _TOTALE.fullmatch(nudo):
        parentesi = " ".join(re.findall(r"\(([^()]*)\)", n))
        quali = {"minori" if (v := _della_voce(m)) in MINORI else v for m in _VOCE.finditer(parentesi)}
        if len(quali) == 1 and not re.search(r"\b(?:compres|inclus|contando|includ|anche|also)", parentesi) or quali and re.search(r"\b(?:esclus|senza|non|exclud|without|not|no)\w*\b", parentesi):
            return _Campo(nome, "adulti" if quali == {"adulti"} and re.fullmatch(r"\W*(?:solo\s|only\s)?(?:adulti|adults)(?:\sonly)?\W*", parentesi) else "", "adulti" if quali == {"adulti"} else "", sue, dentro)   # «Ospiti (adulti)»
        return _Campo(nome, "totale", "", sue, dentro)
    if not nudo:   # «Under 12», «Over 65»: solo la fascia
        voci = [f.voce for f in sue if f.voce]
    elif not voci or _VOCE.sub(" ", nudo).strip():   # «Note per i bambini», «Nome dei ragazzi»
        return _Campo(nome, "", "", (), dentro)
    quali = {"minori" if v in MINORI else v for v in voci}
    if len(quali) != 1:
        return _Campo(nome, "altri" if quali else "", "", sue, dentro)
    tipo = quali.pop()
    return _Campo(nome, tipo if tipo in ("adulti", "minori", "anziani") else "altri", voci[0], sue, dentro)


_CIRCA = re.compile(r"(?i)\+\s?\d|\b(?:pi[uù]|oltre|almeno|minimo|massimo|max|fino a|more|over|up to|at least|or fewer)\b")   # «6 o più»: non si sa quanti


def _numero(testo) -> int | None:
    m = re.fullmatch(r"\D{0,24}(\d{1,3})(?![\d+])\D{0,24}", str(testo or "").strip())
    return int(m[1]) if m and not _CIRCA.search(m[0]) else None


def _dentro_la(eta: int, regole) -> bool | None:
    """L'eta' sta in una di queste fasce? None = le regole non vanno d'accordo, o e' proprio sul confine."""
    regole = list(regole)
    if any(f.dubbia == eta for f in regole):
        return None
    si, no = [f for f in regole if f.da <= eta <= f.a], [f for f in regole if not f.da <= eta <= f.a]
    if si and any(x.da <= y.a and y.da <= x.a for x in si for y in no):   # «ragazzi da 4 a 12» e «ragazzi fino a 14»
        return None
    return bool(si)


def _dove(p: Persona, conta: list[_Campo], regole: list[Fascia]) -> tuple[str | None, bool]:
    """(il campo dove va contata questa persona, "" = non si conta; None = non si sa), e se lo dice la regola del sito."""
    adulti, minori, anziani = ([c for c in conta if c.tipo == t] for t in ("adulti", "minori", "anziani"))
    grande = adulti[0].nome if len(adulti) == 1 else None
    if p.eta is None:
        if p.minore is False:
            return (None, False) if anziani and _ANZIANI.match(p.chi) else (grande, True)
        if len(minori) == 1 and (p.minore or p.minore is None and p.chi and _della_voce(_VOCE.search(p.chi)) == minori[0].voce):
            return (None, False) if any(not f.si_conta for f in regole) else (minori[0].nome, False)
        return None, False
    sue = {c.nome: list(c.fasce) or [f for f in regole if f.si_conta and (f.voce == c.voce or c.tipo != "minori" and f.voce == c.tipo)] for c in conta}
    if len(minori) == 1 and not sue[minori[0].nome]:
        sue[minori[0].nome] = [f for f in regole if f.si_conta and f.voce in MINORI]
    esiti = {c.nome: _dentro_la(p.eta, sue[c.nome]) if sue[c.nome] else False for c in conta}
    if None in esiti.values():
        return None, False
    nel_nome = [c.nome for c in conta if c.fasce and esiti[c.nome]]
    if nel_nome:
        return (nel_nome[0], True) if len(nel_nome) == 1 else (None, False)
    fuori, dicono = [f for f in regole if not f.si_conta], [n for n, si in esiti.items() if si]
    if fuori and (via := _dentro_la(p.eta, fuori)) is not False:
        return ("", True) if via and not dicono else (None, False)
    if dicono:
        return (dicono[0], True) if len(dicono) == 1 else (None, False)
    if any(f.da <= p.eta <= f.a for f in regole):   # «giovani 13-25», e nel modulo non ci sono
        return None, False
    regola_adulti, regola_minori = sue.get(grande) or [], [f for c in minori for f in sue[c.nome]]
    if not regola_adulti and regola_minori and grande and not any(c.tipo == "altri" for c in conta) and p.eta > max(f.a for f in regola_minori) and not all(f.gratis for f in regola_minori):
        return grande, True   # «ragazzi fino a 12 anni»: a 13 e' un adulto. «Fino a 6 anni gratis» invece non dice niente di chi ne ha 9
    if regola_adulti and not regola_minori and len(minori) == 1 and p.eta < min(f.da for f in regola_adulti):
        return minori[0].nome, True   # «chi ha 13 anni o piu' viaggia come adulto»: a 9 e' un ragazzo
    if regola_adulti or regola_minori:
        return None, False
    return (grande if p.eta >= 18 else minori[0].nome if len(minori) == 1 else None), False


def _in_file(campi: dict) -> dict[str, list[_Campo]]:
    """I campi che parlano di quante persone, per tipo."""
    letti = [_campo(str(nome), str(dentro or "")) for _n, (tipo, nome, dentro) in sorted((campi or {}).items()) if nome and tipo in ("campo di testo", "area di testo", "menu a tendina")]
    return {t: [c for c in letti if c.tipo == t] for t in ("adulti", "minori", "anziani", "eta", "totale", "altri")}


def manca_la_regola(gente, regole, campi: dict) -> bool:
    """Il modulo divide adulti e ragazzi, e per qualcuno di loro il sito non ha ancora detto dove va contato."""
    per = _in_file(campi)
    return bool(per["adulti"] and per["minori"]) and any(p.eta is not None and not _dove(p, [*per["adulti"], *per["minori"], *per["anziani"]], list(regole or []))[1] for p in gente or [])


def _voce_del_menu(voci: list[str], n: int) -> str | None:
    giuste = [v for v in voci if _numero(v) == n]
    return giuste[0] if len(giuste) == 1 else None


def conto(gente, regole, campi: dict, voci: dict | None = None) -> dict[str, str]:
    """{campo: valore} per tutti i campi che parlano di quante persone, anche quelli gia' giusti. {} = non si sa, o non serve. Senza la regola del sito, un modulo dove la somma torna non si tocca: la regola puo' averla letta l'AI."""
    gente, regole = list(gente or []), list(regole or [])
    per = _in_file(campi)
    letti = [c for tipo in per.values() for c in tipo]
    if not gente or not letti or len({c.nome for c in letti}) != len(letti) or any(len(per[t]) > 1 for t in ("adulti", "anziani", "totale")) or any(_numero(c.dentro) for c in per["altri"]):
        return {}
    conta, fuori = [*per["adulti"], *per["minori"], *per["anziani"]], {}
    if conta:
        if not per["adulti"] or not per["minori"] and not per["anziani"] and any(p.minore is not False for p in gente):
            return {}
        posti = [_dove(p, conta, regole) for p in gente]
        if any(dove is None for dove, _s in posti):
            return {}
        quanti = {c.nome: sum(dove == c.nome for dove, _s in posti) for c in conta}
        scritti = [_numero(c.dentro) for c in conta]
        if not all(certo for _d, certo in posti) and sum(x or 0 for x in scritti) == len(gente):
            return {}
        fuori = {c.nome: str(quanti[c.nome]) for c in conta if quanti[c.nome] or c.dentro.strip() not in ("", "0")}
        coi_campi = {c.nome: c for c in per["minori"]}
        piccoli = [(p, coi_campi[dove]) for p, (dove, _s) in zip(gente, posti) if dove in coi_campi]
        fuori |= _le_eta_nei_campi(per["eta"], piccoli, per["minori"])
        totale = sum(quanti.values())
    else:
        nessuno = [f for f in regole if not f.si_conta]
        if any(p.eta is not None and p.eta <= 3 and _dentro_la(p.eta, regole) is not True or p.eta is None and p.minore and nessuno or nessuno and p.eta is not None and _dentro_la(p.eta, nessuno) is None for p in gente):
            return {}   # il piccolo di due anni: al ristorante si conta, in treno no
        totale = sum(not (nessuno and p.eta is not None and _dentro_la(p.eta, nessuno)) for p in gente)
    if per["totale"]:
        fuori[per["totale"][0].nome] = str(totale)
    for _n, (tipo, nome, _d) in (campi or {}).items():
        if tipo == "menu a tendina" and fuori.get(nome):   # «4 persone»
            scelte = (voci or {}).get(quanto_in_tutto._piano(nome)) or []
            giusta = _voce_del_menu(scelte, int(fuori[nome])) if scelte and fuori[nome].isdigit() else fuori[nome]
            if giusta is None:
                return {}
            fuori[nome] = giusta
    return fuori


def _le_eta_nei_campi(campi: list[_Campo], piccoli: list, minori: list[_Campo]) -> dict[str, str]:
    """Le eta' di quelli contati fra i minori: tutte in un campo, o una per campo."""
    if not campi or any(p.eta is None for p, _c in piccoli):
        return {}
    voce = campi[0].voce
    if len({c.voce for c in campi}) == 1 and sum(c.voce == voce for c in minori) == 1 and len(minori) > 1:   # «Età dei ragazzi», e i bambini hanno un altro campo
        piccoli = [(p, c) for p, c in piccoli if c.voce == voce]
    eta = [str(p.eta) for p, _c in piccoli]
    if len(campi) == 1 and not re.search(r"\d\W*$", campi[0].nome):
        return {campi[0].nome: ", ".join(eta)} if eta or campi[0].dentro.strip() else {}
    if len(eta) > len(campi):
        return {}
    if sorted(x for c in campi if (x := c.dentro.strip())) == sorted(eta):   # ci sono gia' tutte, in un altro ordine
        return {}
    return {c.nome: eta[k] if k < len(eta) else "" for k, c in enumerate(campi) if k < len(eta) or c.dentro.strip()}
