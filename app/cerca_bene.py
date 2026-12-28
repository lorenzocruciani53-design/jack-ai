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
from contextvars import ContextVar
from dataclasses import dataclass, replace
from urllib.parse import quote, quote_plus

import httpx

from . import cielo, dove_eravamo, estranei, guida_strade, lavoro_pc, lo_fa_jack, ora_giusta, parole_pc, pc_pagina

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


# ------------------------------------------------------------------ che cosa vuole

_CIFRA = r"(?P<{0}>\d{{1,3}}(?:[. ]\d{{3}})+|\d{{1,6}})(?:,\d{{1,2}})?"
_NON_SOLDI = r"(?!\s*(?:km|chilometri|metri|mq|m2|kg|chili|grammi|litri|cm|mm|gb|tb|mb|pollici|anni|giorni|notti|ore|minuti|mesi|settimane|persone|posti|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|[/:.\-]\d)\b)(?!\d)"
_FRA_DUE = re.compile(rf"\b(?:tra|fra|da|between|from|entre|zwischen)\s+(?:i\s+|gli\s+)?{_CIFRA.format('min')}\s*(?:€|euros?|eur)?\s+(?:e|a|ed|and|to|y|et|und)\s+(?:i\s+|gli\s+)?{_CIFRA.format('max')}\s*(?:€|euros?\b|eur\b)", _I)
_FINO_A = re.compile(rf"(?:\b(?:che\s{{1,3}})?(?:cost\w+|spend\w+|stia\w*|restando|rimanendo)\s{{1,3}})?\b(?:sotto(?:\s{{1,3}}a)?(?:\s{{1,3}}(?:i|gli|ai|agli))?|entro(?:\s{{1,3}}(?:i|gli))?|(?:a|con|per|di)?\s{{0,3}}meno\s{{1,3}}di|(?:al|un|prezzo|budget)?\s{{0,3}}(?:massimo|max\.?)(?:\s{{1,3}}(?:di|a|i))?|fino\s{{1,3}}a(?:i|gli)?|"
                     rf"non\s{{1,3}}(?:pi[uù]|oltre|sopra)(?:\s{{1,3}}(?:di|i|gli|caro\s{{1,3}}di))?|con\s{{1,3}}(?:un\s{{1,3}})?budget\s{{1,3}}(?:di\s{{1,3}}|massimo\s{{1,3}}(?:di\s{{1,3}})?)?|under|below|less\s{{1,3}}than|up\s{{1,3}}to|menos\s{{1,3}}de|hasta|moins\s{{1,3}}de|unter|bis)\s{{0,3}}€?\s{{0,3}}{_CIFRA.format('max')}{_NON_SOLDI}\s{{0,3}}(?:€|euros?\b|eur\b)?"
                     r"(?:\s{1,3}(?:al\s{1,3}massimo|a\s{1,3}notte|a\s{1,3}testa|a\s{1,3}persona|al\s{1,3}mese|per\s{1,3}notte|totali))*", _I)
_AL_MASSIMO = re.compile(rf"\b{_CIFRA.format('max')}\s*(?:€|euros?\b|eur\b)\s*(?:al\s+massimo|massimo|max\b|o\s+meno)|\b(?:ho|avrei|budget(?:\s+di)?|spendere)\s+(?:un\s+budget\s+di\s+)?(?:al\s+massimo\s+|massimo\s+)?{_CIFRA.format('budget')}\s*(?:€|euros?\b|eur\b)(?:\s+(?:da\s+spendere|di\s+budget))?", _I)
_ALMENO = re.compile(rf"\b(?:sopra(?:\s+(?:i|gli))?|almeno|da(?:i|gli)?|oltre(?:\s+(?:i|gli))?|pi[uù]\s+di|minimo|over|more\s+than)\s*€?\s*{_CIFRA.format('min')}\s*(?:€|euros?\b|eur\b)(?:\s+in\s+su)?", _I)
_USATO = re.compile(r"\b(?:usat[oaie]|di\s+seconda\s+mano|second[- ]?hand|used|segunda\s+mano|d'occasion|gebraucht\w*)\b", _I)
_MENO_CARO = re.compile(r"\b(?:(?:il|la|lo|i|gli|le|quell[oaie]|un|una)\s+)?(?:(?:pi[uù]|molto|abbastanza)\s+(?:economic\w+|convenient\w+|basso)|meno\s+(?:car[oaie]|costos[oaie])|che\s+cost\w+\s+(?:di\s+)?(?:meno|poco)|al\s+(?:miglior|minor)\s+prezzo|al\s+prezzo\s+pi[uù]\s+basso|a\s+(?:buon|poco|basso)\s+prezzo|"
                        r"economic(?:o|a|i|he)|cheap(?:est)?|m[aá]s\s+barat\w+|barat\w+|moins\s+ch\w+|pas\s+cher\w*|billig\w*|g[uü]nstig\w*)\b", _I)
_PERSONE = re.compile(r"\b(?:per|x|siamo(?:\s+in)?|for)\s+(?P<n>\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|two|three|four)\s*(?:persone|adulti|ospiti|people|adults|posti)?(?=\s|[,.;!?]|$)(?!\s*(?:notti|giorni|euro|€|ore|mesi|anni|rate|volte|litri|kg|cm|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))", _I)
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
_DAL_AL = re.compile(r"\b(?:dal(?:l')?|from|tra il|fra il)\s*(?P<da>\d{1,2})\s+(?:al(?:l')?|to|e il)\s*(?P<a>\d{1,2})\s+(?P<mese>[^\W\d_]{3,})", _I)   # «dal 10 al 12 gennaio»: anche il 10 e' di gennaio
_TORNO = re.compile(r"[,;]?\s*\b(?:e\s+)?(?:(?:con\s+)?(?:il\s+)?ritorno|torn(?:o|iamo|are|ando)|rientr(?:o|iamo|are|ando)|return(?:ing)?|back)\s+(?:il\s+|l'\s*|on\s+(?:the\s+)?|the\s+)?(?P<n>\d{1,2})\b"
                    r"(?!\s*(?:[:./]\d|euro|€|notti|giorni|persone|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre))", _I)   # «torno il 6»: il mese l'ha detto prima
_OGGI = re.compile(r"\b(?:stasera|stanotte|oggi|in\s+questo\s+momento|today|tonight)\b", _I)
_DOMANI = re.compile(r"\b(?:dopodomani|domani|tomorrow|ma[nñ]ana|demain|morgen)\b", _I)

# «Guidami a trovare», «vai su Amazon e trovami», «mi serve»: come lo chiede, non che cosa.
_CHIEDE = re.compile(r"^\W*(?:(?:quanto (?:mi )?(?:cost(?:a|ano|erebbe)|viene|vengono)|confront\w+|paragon\w+|mi servono|mi serve(?:rebbe)?|ho bisogno di|avrei bisogno di|sto cercando|riesci a|un attimo|per favore|per piacere|ciao|ehi|jack|okay|ok|allora|senti|scusa|e|poi|adesso|ora|mi|ci|io|puoi|potresti|vorrei|voglio|devo|dovrei|cerco|please|can you|i want to|i need|how to|how do i)\b[\s,:]*|"
                     r"(?:guid|accompagn|aiut|port|trov|cerc|mostr|consigli|prenot|compr|ordin|apr|guard|cont|leggi|scegli|prend|procur|segnal|find|search|show|book|look|busc|cherch|such)\w*(?:\s+(?:me|vedere|for|up))?[\s,:]+(?:a\s+|ad\s+)?|"
                     r"(?:vai|vado|andare|andiamo|entra|entrare|visita|go|fammi|fare|vedere|dimmi|dirmi|sapere|scoprire|a|ad|e|in|per|to|for|the)\b[\s,:]*(?=\S))+", _I)
_POI = re.compile(r"(?:\s*[,;.]\s*(?:e\s+)?|\s+(?:e|ed|poi|and|y|et|und)\s+)(?:poi\s+)?(?:dimmi|fammi|mostrami|dirmi|leggimi|aprim\w+|apri|elencami|scegli\w*|ordina\w*|confront\w*|mandam\w*|scrivim\w*|salva\w*|metti\w*|aggiung\w*|prenot\w*|compr\w*|riassum\w*|vedere|quant[oaie]|quale|qual|che|cosa|"
                  r"con\s+(?:prezz|recension|link|foto)|tell|show|give|list|dis|dime|sag)\w*\b.*$", _I | re.S)
_ORPELLI = re.compile(r"\b(?:(?:che|e)\s+(?:abbia(?:no)?|sia(?:no)?|ha|hanno|vada(?:no)?\s+bene|funzioni(?:no)?)(?:\s+(?:il|la|lo|un|una|dei|delle))?|per\s+(?:me|noi|favore)|disponibil[ei]|in\s+vendita|qualche|qualcosa\s+(?:di|come)|un\s+paio\s+di|un\s+po'\s+di|alcun[ie]|tutt[ei]|tutti\s+gli|"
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
    ("ferragosto", lambda a: datetime.date(a, 8, 15)), ("halloween", lambda a: datetime.date(a, 10, 31))))
_I_MESI = {m: n for nomi in ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "january february march april may june july august september october november december") for n, m in enumerate(nomi.split(), 1)}
_SOLO_MESE = re.compile(rf"\b(?:(?:a|ad|in|per|verso|durante|entro)\s+(?:(?:il\s+)?mese\s+di\s+|(?:meta['’]?|metà|inizio|fine)\s+)?|(?:nel\s+|il\s+)mese\s+di\s+)(?P<m>{'|'.join(_I_MESI)})\b(?:\s+(?P<a>20\d\d)\b)?", _I)


def _un_mese(t: str, oggi: datetime.date) -> tuple[datetime.date | None, str]:
    """«Un volo per Parigi a febbraio»: il mese e basta, e la frase senza."""
    if not (m := _SOLO_MESE.search(t)):
        return None, t
    n, anno = _I_MESI[m["m"].lower()], int(m["a"] or 0) or oggi.year + (_I_MESI[m["m"].lower()] < oggi.month)
    return datetime.date(anno, n, 1), t[:m.start()] + " " + t[m.end():]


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
        sabato = oggi + datetime.timedelta((5 - oggi.weekday()) % 7)
        return (sabato, sabato + datetime.timedelta(1)), senza, False
    primo = mese + datetime.timedelta((5 - mese.weekday()) % 7)
    tutti = [g for n in range(5) if (g := primo + datetime.timedelta(7 * n)).month == mese.month]
    q = quale["q"].lower() if quale else ""
    sabato = tutti[-1] if q == "ultimo" else tutti[("primo", "secondo", "terzo", "quarto").index(q)] if q else tutti[1]
    if sabato < oggi:
        sabato = next((g for g in tutti if g >= oggi), oggi + datetime.timedelta((5 - oggi.weekday()) % 7))
    return (sabato, sabato + datetime.timedelta(1)), resto, not q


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
        if m := regola.search(t):
            massimo, t = _numero(m["max"] or (m.groupdict().get("budget") or "")), t[:m.start()] + " " + t[m.end():]
            break
    if m := _ALMENO.search(t):
        minimo, t = _numero(m["min"]), t[:m.start()] + " " + t[m.end():]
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


def _giorni(t: str, oggi: datetime.date) -> tuple[tuple[datetime.date, ...], str]:
    """I giorni detti, in ordine, e la frase senza."""
    if m := _DAL_AL.search(t):
        t = f"{t[:m.start()]} il {m['a']} {m['mese']}, il {m['da']} {m['mese']} {t[m.end():]}" if int(m["da"]) < int(m["a"]) else t
    detti = ora_giusta.giorni_detti(t, oggi)
    fuori = []
    for (mese, giorno), com_e in detti.items():
        try:
            g = datetime.date(oggi.year, mese, giorno)
            fuori.append(g if g >= oggi else datetime.date(oggi.year + 1, mese, giorno))
        except ValueError:
            continue
        t = re.sub(rf"(?i)(?:\b(?:per|dal|al|il|del|da|a|entro|nel|fino\s+al|tra|fra|on|from|to)\s+)*(?:\b(?:il|the|l')\s*)?{re.escape(com_e)}", " ", t, count=1)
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


def _che_ora(t: str) -> int | None:
    """Da che ora: «di mattina» 6, «dopo le 8» 8, «alle 6 di sera» 18."""
    ore, ora = ora_giusta.ore_dette(t), next((da for regola, da in _PARTI_DEL_GIORNO if regola.search(t)), None)
    if len(ore) != 1:
        return ora
    (o, _m), = ore
    return o + 12 if o < 6 or re.search(r"(?i)\b(?:1[3-9]|2[0-3])[:.]?\d{0,2}\b", next(iter(ore.values()))) else o


# «Un regalo per un bambino di 5 anni che ama i dinosauri»: si cerca «regalo … dinosauri».
_CHE_AMA = re.compile(r"\s{1,3}(?:che\s{1,3}(?:ama|adora|va\s{1,3}matt[oa]\s{1,3}per|[eè]'?\s{1,3}(?:appassionat[oa]|fan)\s{1,3}d(?:i|ei|el|ella|egli))|(?:a\s{1,3}cui|che\s{1,3}gli)\s{1,3}(?:piac(?:e|ciono)))\s{1,3}(?:(?:i|il|la|le|gli|lo)\s{1,3}|l')?(?=\w)", _I)
_FAI_TU = re.compile(r"^\W{0,4}(?:(?:ok(?:ay)?|s[iì]|va bene|fai tu|fallo tu|fai pure|falle tu|cercal[oaie] tu|scegli tu|procedi|perfetto)\b[\s,.!;:]{1,4}){1,4}(?=\w)", _I)   # «sì, fai tu»: e' il via, non quello che cerca


def capisci(testo, oggi: datetime.date | None = None) -> Voluto:
    """«Una bici usata a Milano sotto i 200 euro» -> bici, Milano, 200, usata."""
    from . import si_corregge   # «dal 4 al 10 gennaio, anzi all'11»: vale l'ultima cosa detta
    oggi, t = oggi or oggi_da_lui(), " ".join(str(testo or "").replace("’", "'").split())[:600]
    t = " ".join(si_corregge.con_l_ultima(t).split()) or t
    t = _CHE_AMA.sub(" ", _FAI_TU.sub("", t, count=1) or t)
    viaggio = guida_strade.viaggio(t)
    if not viaggio or not viaggio[0]:
        viaggio = _due_posti(t) or viaggio
    minimo, massimo, resto = _prezzi(_QUANTI_KM.sub(" ", t))   # «meno di 90.000 chilometri» non e' un prezzo, e nella casella di ricerca non trova niente: i chilometri si leggono negli annunci
    meno_caro = bool(_MENO_CARO.search(resto))   # «che costi meno di 100 euro» non e' «il meno caro»
    un_weekend = _WEEKEND.search(resto) and _weekend(resto, oggi)
    giorni, resto = _giorni(resto, oggi)
    un_weekend = un_weekend if un_weekend and giorni == un_weekend[0] else None
    if len(giorni) == 1 and giorni[0].weekday() >= 4 and _WEEKEND_DEL.search(t):
        giorni = (giorni[0] - datetime.timedelta(1), giorni[0]) if giorni[0].weekday() == 6 else (giorni[0], giorni[0] + datetime.timedelta(6 - giorni[0].weekday()))
    persone, ora, notti, settimana, bambini, eta = 0, None, 0, bool(un_weekend and un_weekend[2]), 0, ()
    if len(giorni) == 1 and (m := _TORNO_DOPO.search(resto)) and 0 < (n := _quanti_giorni(m)) <= 60:
        giorni, resto = (giorni[0], giorni[0] + datetime.timedelta(n)), resto[:m.start()] + " " + resto[m.end():]
    if not giorni:
        giorni, resto, settimana = _contando(resto, oggi)
    mese, resto = _un_mese(resto, oggi) if not giorni else (None, resto)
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
    ora = _che_ora(t) if viaggio else ora
    resto = _senza_sito(resto)
    if viaggio:
        return Voluto(cosa=m[0].lower() if (m := guida_strade._UN_MEZZO.search(t)) else "", da=viaggio[0], dove=viaggio[1], minimo=minimo, massimo=massimo, meno_caro=meno_caro, giorni=giorni, persone=persone, ora=ora, mese=mese, notti=notti, settimana=settimana, bambini=bambini, eta=eta)
    dove, resto = _posto(resto)
    cosa = _cosa(resto)
    if un_weekend and massimo and _A_NOTTE.search(t) and not _DORMIRE.search(cosa):   # «un weekend a Rimini, massimo 100 euro a notte»
        cosa = f"hotel {cosa}".strip()
    if massimo or minimo or _COSE.search(cosa) or _DORMIRE.search(cosa) or _IN_VACANZA.search(cosa) or _USATO.search(t):
        cosa = _QUANTI_NE.sub("", cosa) or cosa
    return Voluto(cosa=cosa, dove=dove, minimo=minimo, massimo=massimo, usato=bool(_USATO.search(t)), meno_caro=meno_caro, giorni=giorni, persone=persone, affitto=bool(_AFFITTO.search(t)), ora=ora, mese=mese, notti=notti, settimana=settimana, bambini=bambini, eta=eta)


_QUANTI_NE = re.compile(r"^(?:(?:un\s+)?paio\s+di|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|[2-9]|10|two|three|four|five|ten)\s+(?=[^\W\d_]{3,}[ieshx]\b|hotel\b)", _I)


def _cosa(t: str) -> str:
    """Quello che resta tolti il modo di chiederlo, il prezzo, il posto e i giorni: la cosa."""
    t = _POI.sub("", t)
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
    (r"(?:computer|pc\b|notebook|portatil[ei]|macbook|laptop|tablet|ipad|stampant[ei]|monitor|scheda\s+video|tastiera)", "informatica"), (r"lavatric[ei]|frigorifer[oi]|frigo\b|lavastovigli[ae]|forn[oi]\b|asciugatric[ei]|condizionator[ei]|aspirapolvere|microonde", "elettrodomestici"),
    (r"passeggin[oi]|seggiolin[oi]|culla|lettin[oi]|giocattol[oi]|trio\b", "bambini-giocattoli"), (r"divan[oi]|tavol[oi]|sedi[ae]\b|armadi\w*|lett[oi]\b|scrivani[ae]|libreri[ae]|poltron[ae]|cucin[ae]\b|lampad\w+|specchi\w*|comodin[oi]|materass[oi]|mobil[ei]\b", "arredamento-casalinghi"),
    (r"chitarr[ae]|pianofort[ei]|batteria\s+(?:acustica|elettronica)|tastiera\s+musicale|violin[oi]|amplificator[ei]", "strumenti-musicali"), (r"libr[oi]\b|fumett[oi]", "libri-riviste"), (r"fotocamer[ae]|reflex|obiettiv[oi]|macchina\s+fotografica|drone", "fotografia"),
    (r"tapis|cyclette|manubri|sci\b|scarponi|racchett[ae]|surf|tavola\s+da", "sport"), (r"tosaerba|decespugliator[ei]|trapan[oi]|motoseg[ae]|gazebo", "giardino-fai-da-te"), (r"televisor[ei]|tv\b|casse\b|soundbar|giradischi|proiettor[ei]", "audio-video"),
    (r"auto\b|macchin[ae]\b|automobil[ei]|panda\b|punto\b|golf\b|clio\b|yaris|fiat|ford|audi|bmw|toyota|renault|peugeot|citroen|volkswagen|opel|suv\b", "auto")))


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
    filtri = [f for r, f in _DI_BOOKING if r.search(v.cosa)] + ([f"class={_STELLE.get(stelle[1].lower(), stelle[1])}"] if stelle else []) + ([f"price=EUR-min-{v.massimo // _in_tutto(v)}-1"] if v.massimo and entra else [])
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
    tutto = _campo(1, 28) + _campo(2, 2) + tratta(giorni[0], da, a) + (tratta(giorni[-1], a, da) if torna else b"") + _campo(8, 1) * (v.persone or 1) + _campo(9, 1) + _campo(14, 1) + _campo(19, 1 if torna else 2)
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
    adesso, giorno = ADESSO.get() or datetime.datetime.now(), v.giorni[0] if v.giorni else oggi_da_lui()
    ora = v.ora if v.ora is not None else adesso.hour if giorno == adesso.date() else 6
    torna = v.giorni[-1] if len(v.giorni) > 1 else None   # «isRoundTrip=false» per il sito vale come vero, e resta ad aspettare il ritorno: per la sola andata non si scrive
    return _con(_TRENITALIA, departureStation=_stazione(v.da), arrivalStation=_stazione(v.dove), departureDate=f"{giorno:%d-%m-%Y}", departureTime=f"{ora:02d}", isRoundTrip="true" if torna else "",
                returnDate=f"{torna:%d-%m-%Y}" if torna else "", returnTime="12" if torna else "", noOfAdults=v.persone or 1) + "&noOfChildren=0"


_LOCALI = ((re.compile(r"\bmonolocal\w+", _I), 1), (re.compile(r"\bbilocal\w+", _I), 2), (re.compile(r"\btrilocal\w+", _I), 3), (re.compile(r"\bquadrilocal\w+", _I), 4))


def _case(v: Voluto, casa: str) -> str:
    if not v.dove:
        return ""
    stanza, locali = re.search(r"(?i)\b(?:stanz[ae]|camer[ae]|posto\s+letto)\b", v.cosa), next((n for r, n in _LOCALI if r.search(v.cosa)), 0)
    return _con(f"https://www.immobiliare.it/{'affitto' if v.affitto else 'vendita'}-{'stanze' if stanza and v.affitto else 'case'}/{_trattini(v.dove)}/", criterio="prezzo" if v.meno_caro else "", ordine="asc" if v.meno_caro else "",
                prezzoMinimo=v.minimo, prezzoMassimo=v.massimo, localiMinimo=locali, localiMassimo=locali)


def _cinema(v: Voluto, casa: str) -> str:
    """Quello che danno oggi nei cinema di quella città."""
    if not v.dove or v.giorni and v.giorni[0] != oggi_da_lui():
        return ""
    return f"https://www.mymovies.it/cinema/{_di_mymovies(_zona(v.dove).partition('/')[2] or v.dove)}/" if "mymovies" in casa or not casa else f"https://www.comingsoon.it/cinema/{_trattini(v.dove)}/"


# Le province che quel sito scrive a modo suo (viste tutte il 28/12/2026): con «/cinema/pesaro/» la pagina si apre lo stesso, ma vuota
_PROVINCE_SUE = {"pesaro": "pesaroeurbino", "pesarourbino": "pesaroeurbino", "forli": "forlicesena", "massa": "massacarrara", "ascoli": "ascolipiceno", "vibo": "vibovalentia", "monzabrianza": "monza", "monzaebrianza": "monza", "monzaedellabrianza": "monza", "barletta": "barlettaandriatrani", "andria": "barlettaandriatrani",
                 "trani": "barlettaandriatrani", "reggionellemilia": "reggioemilia", "reggiodicalabria": "reggiocalabria", "bolzanobozen": "bolzano", "valledaosta": "aosta", "verbania": "verbanocusioossola", "carbonia": "carboniaiglesias", "sudsardegna": "cagliari", "olbia": "olbiatempio"}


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
    if not e_una_ricerca(testo, oggi):
        return ""
    testo = _senza_il_nome(str(testo), url)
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
                   r"giocattol[oi]|peluche|puzzle|lego|giochi?\s+da\s+tavolo|regal[oi]\s+(?:di\s+\w+\s+)?(?:per|a|da)\b|bambol[ae]|costruzioni)\b", _I)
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
_LO_CERCA = re.compile(r"\b(?:trova|cerca)(?:\b|mi|ci|mene|cene|telo|mela|melo)|\b(?:guidami|cerco|mi\s{1,3}serv\w{1,6}|(?:vorrei|voglio|devo)\s{1,3}(?:comprar|acquistar|prender|prenotar|trovar)\w{1,4})\b", _I)
_LO_DICE_LUI = re.compile(r"\b(?:dal|nel|del|su|il|la|questo|questa|mio|mia|in\s+questa)\s+(?:sito|app|programma|file|cartella|codice|pagina|scheda|documento|foglio|mail|email|chat|calendario|agenda)\b", _I)


# Un sito detto col suo nome e basta: «il meteo di domani a Bologna su 3bmeteo».
_A_NOME = tuple((re.compile(rf"\b(?:su|sul sito(?: di| del)?|nel sito(?: di| del)?|da|on|en|sur|auf)\s+(?:{nome})\b(?!\.\w)", _I), sito) for nome, sito in (
    ("giallo ?zafferano", "giallozafferano.it"), ("3 ?b ?meteo", "3bmeteo.com"), ("ilmeteo", "ilmeteo.it"), ("idealo", "idealo.it"), ("mymovies", "mymovies.it"), ("coming ?soon", "comingsoon.it"), ("treccani", "treccani.it"),
    ("trenitalia", "trenitalia.com"), ("uni ?euro", "unieuro.it"), ("media ?world", "mediaworld.it")))


def da_dove(testo, oggi: datetime.date | None = None) -> str:
    """«Trovami un treno da Bologna a Rimini per domani», senza dire dove: i risultati nel sito dove si cerca di solito, coi filtri gia' messi. "" = non si sa, o manca un pezzo (dove parte, la città)."""
    t = " ".join(str(testo or "").split())
    if (m := _NON_LO_CERCA.search(t[:600])) and ("annuncio" in m[0].lower() or not _LO_CERCA.search(t[:600])):   # «ho comprato la bici, adesso trovami un casco usato» si cerca
        return ""
    if 8 < len(t) <= 400 and not lavoro_pc._CODICE.search(t) and not _SI_COSTRUISCE.search(t) and not _LO_DICE_LUI.search(t) and e_una_ricerca(t, oggi) and (li := next((x for r, sito in _A_NOME if r.search(t) and (x := diretto(t, sito, oggi))), "")):
        return li
    if not 8 < len(t) <= 400 or lavoro_pc._INDIRIZZO.search(t) or lavoro_pc._CODICE.search(t) or _SI_COSTRUISCE.search(t) or _LO_DICE_LUI.search(t) or guida_strade.sito(t) or not e_una_ricerca(t, oggi):
        return ""
    if due := divisa(t, oggi):   # prima quella che ha detto prima: l'altra la apre risultati()
        return due[0][2]
    v = capisci(t, oggi)
    if _UN_TRENO.search(t):
        return _treni(v, "") if v.da and v.dove else ""
    if _UN_VOLO.search(t):
        return _voli(v, "")
    if v.da:
        return ""
    if _DORMIRE.search(t):
        return _booking(v, "")
    if _IN_VACANZA.search(t) or v.notti and _UNA_CASA.search(v.cosa):   # «un appartamento a Rimini per una settimana»
        return _airbnb(v, "")
    if _UN_SOGGIORNO.search(t) and v.dove and not _NON_E_DORMIRE.search(t) and not _UNA_CASA.search(t):
        return _booking(v, "")
    if _UN_LAVORO.search(t):
        return _lavoro(v, "")
    if _UNA_CASA.search(v.cosa or t) and (v.affitto or _VENDITA.search(t) or _AL_MESE.search(t)):   # «sotto i 900 euro al mese» e' un affitto
        return _case(v if v.affitto or _VENDITA.search(t) else replace(v, affitto=True), "")
    if v.usato and v.cosa:
        return _subito(v, "")
    if _AL_CINEMA.search(t):
        return _cinema(v, "")
    if v.cosa and not v.usato and _GRANDI.search(v.cosa) and (v.massimo and re.search(r"(?i)€|\beuro\b", t) or re.search(r"(?i)\bclasse\s+energetica\b", t)):
        return _MEDIAWORLD(v, "mediaworld.it")
    if v.cosa and v.massimo and re.search(r"(?i)€|\beuro\b", t) and (_COSE.search(v.cosa) or any(r.search(v.cosa) for r, nome in _CATEGORIE if nome != "auto") or re.search(r"(?i)\b(?:compr|acquist)\w+", t)):
        return _amazon(v, "amazon.it")
    return ""


# «Un treno da Bologna a Roma per venerdì mattina e un hotel vicino alla stazione Termini per due notti»: sono due ricerche, e il posto, i giorni e quanti sono li dice una volta sola (28/12/2026).
_E_ANCHE = re.compile(r"(?:\s{0,3}[,;.+]\s{0,3}|\s{1,3})(?:(?:e|ed|pi[uù]|poi|anche|and|plus|con)\s{1,3}){1,4}(?:(?:poi|anche|trova\w*|cerca\w*|prenota\w*|mi\s{1,3}serve|vorrei|also|find\s{1,3}me|(?:dorm|allogg|pernott|sta)\w*\s{1,3}(?:in|a|da))\s{1,3}){0,4}(?:(?:un|uno|una|il|lo|la|dei|degli|a|an|the)\s{1,3}|l'\s{0,3})?(?:[^\W\d_]+\s{1,3})?$", _I)
_LI_VICINO = re.compile(r"\b(?:vicin[oa]|accanto|di\s{1,3}fronte|nei\s{1,3}pressi|near|close\s{1,3}to)\s{0,3}(?:a(?:l|llo|lla|i|gli|lle)?|all'|di|del|della|dell'|to)?\s{0,3}(?P<che>(?:stazione|aeroporto|porto|fiera|duomo|centro\s{1,3}storico|ospedale|universit[aà]|stadio|metro\w*)(?:\s{1,3}(?:di\s{1,3})?(?!per\b|sotto\b|con\b|da\b|e\b|a\b|il\b|in\b|di\b)[^\W\d_][\w'’]*)?|(?-i:[A-ZÀ-Ý][\w'’]+(?:\s{1,3}(?:di\s{1,3}|del\s{1,3}|della\s{1,3})?[A-ZÀ-Ý][\w'’]+){0,2}))", _I)


def divisa(testo, oggi: datetime.date | None = None) -> tuple[tuple[str, Voluto, str], tuple[str, Voluto, str]] | None:
    """Un viaggio e dove dormire, chiesti insieme: ((il pezzo di frase, che cosa vuole, l'indirizzo dei risultati), lo stesso per l'altra), nell'ordine in cui li ha detti. None = e' una ricerca sola."""
    oggi, t = oggi or oggi_da_lui(), " ".join(str(testo or "").replace("’", "'").split())[:600]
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
    t, chiusi = " ".join(str(testo or "").split())[:600], {casa(x) for x in chiusi if x}
    if not e_una_ricerca(t, oggi):
        return ""
    if due := divisa(t, oggi):   # di due cose si cerca altrove quella che lui non ha fatto vedere
        t, v, _url = next((p for p in due if casa(p[2]) in chiusi), due[0])
    else:
        v = capisci(t, oggi)
    if _AL_CINEMA.search(t):
        era = _cinema
    elif _UN_TRENO.search(t):
        era = _treni
    elif _DORMIRE.search(t) or _IN_VACANZA.search(t) or _UN_SOGGIORNO.search(t) and v.dove and not _NON_E_DORMIRE.search(t):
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
                                r"registr\w*|assistenza|contatt\w*|disd\w*|annull\w*|cancell\w*|elimin\w*|modific\w*|impostazion\w*|notific\w*|acced\w*|login|entrare\s+(?:nel|in)|messagg\w*|rispond\w*|seguir\w*|playlist|lavora\w*\s+con|orari\s+(?:di|del|dei)|numero\s+(?:di\s+telefono|verde)|"
                                r"my\s+\w+|sign\s+(?:in|up)|cancel|delete|sell|upload|settings|orders?)\b", _I)
_CERCA_QUALCOSA = re.compile(r"\b(?:che\s+film|(?:danno|proiettano)\b.*\bfilm|trov|cerc|ricerc|compr|acquist|prenot|procur|vorrei|voglio|serv(?:e|ono|irebbe)|quanto\s+cost|prezz|offert|ricett|meteo|previsioni|che\s+tempo|tren[oi]\b|vol[oi]\b|hotel|albergh?|consigli|guarda|vedere|mostra|find|search|buy|book|look|busc|compra|cherch|achet|such|kauf|procur)\w*", _I)


def e_una_ricerca(testo, oggi: datetime.date | None = None) -> bool:
    """Vuole trovare qualcosa in quel sito («una bici sotto i 200 euro»), e non fare una cosa sua («i miei ordini», «disdire»)."""
    t = " ".join(str(testo or "").split())[:600]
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
            f"Per trovare il giorno che costa meno premi il campo «Partenza»: si apre il calendario, e sotto ogni giorno di {_MESI[g.month - 1]} c'e' il suo prezzo. " if v.da else "")
    if v.settimana and v.giorni:
        solo_il_mese = f"L'utente ha detto solo la settimana: il giorno l'ha messo l'app, {v.giorni[0].day}/{v.giorni[0].month}/{v.giorni[0].year}, e nella risposta dillo. " if len(v.giorni) < 2 else (
            f"L'utente ha detto solo il mese: quale weekend l'ha messo l'app, {v.giorni[0].day}/{v.giorni[0].month}/{v.giorni[0].year} - {v.giorni[-1].day}/{v.giorni[-1].month}/{v.giorni[-1].year}, e nella risposta dillo. ")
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
_IN_LINGUA = re.compile(r"(?i)^\W*(?:versione (?:originale|inglese)|v\.? ?o\.?\b|lingua originale|in (?:3d|imax)|3d\b|imax\b|dolby|screenx|4dx)")
_NON_E_UNA_SALA = re.compile(r"(?i)^\W*(?:vai a|acquista|guardalo|ritira|scopri|ospiti\b|prezzo|prenota|biglietti)")
_GENERI = re.compile(r"\b(?:Commedia|Drammatico|Azione|Avventura|Animazione|Fantascienza|Thriller|Horror|Documentario|Fantasy|Biografico|Storico|Musicale|Sentimentale|Western|Giallo|Guerra|Noir|Politico|Grottesco|Family|Sportivo)\b")
_FINE_CINEMA = re.compile(r"(?i)^\W*(?:altri cinema|in provincia|anche a\b|recensione\b|cerca\b|guarda il trailer)")


def film_in_sala(testo) -> str:
    """La pagina dei cinema di una citta' in righe corte: «SALUTE! (Commedia, 97 minuti): CINEMA EUROPA 15:30 17:30; …». Com'e' scritta sono quarantamila caratteri di recensioni, e gli orari di tutti i film
    non ci stavano (28/12/2026). "" = non e' scritta cosi', o quel giorno non c'e' niente."""
    fuori = []
    for blocco in re.split(r"(?i)\n\W*guarda il trailer\W*\n", "\n" + str(testo or ""))[1:]:
        righe = [x for r in blocco.split("\n") if (x := " ".join(r.split())) and re.search(r"\w", x)]
        voto = next((i for i, r in enumerate(righe[:6]) if re.search(r"(?i)\b(?:consigliato|assolutamente)\b", r)), -1)
        titolo = next((r for r in righe[voto + 1:voto + 5] if r == r.upper() and re.search(r"[^\W\d_]", r) and not re.match(r"MYMO|CRITICA|PUBBLICO", r)), "")
        oggi = next((i for i, r in enumerate(righe) if re.match(r"(?i)oggi a(?:l cinema|\b)", r)), -1)
        if not titolo or oggi < 0:
            continue
        sale, nome, ore = [], [], []
        for r in [*righe[oggi + 1:], ""]:
            if _LE_ORE.fullmatch(r or "-"):
                ore.append(r)
                continue
            if _IN_LINGUA.match(r):
                ore.append(f"({r.strip(' :').lower()}:")
                continue
            if ore:
                dette = " ".join(ore) + (")" if any(o.startswith("(") for o in ore) else "")
                sale.append(f"{', '.join(nome[:2])} {dette}".strip())
                nome, ore = [], []
            if not r or _FINE_CINEMA.match(r):
                break
            if not _NON_E_UNA_SALA.match(r):
                nome.append(r[:60])
        durata = re.search(r"(?i)([^.]{0,120})\. durata (\d{2,3}) min", " ".join(righe))
        cose = ", ".join([*dict.fromkeys(_GENERI.findall(durata[1])), f"{durata[2]} minuti"]) if durata else ""
        if sale:
            fuori.append(f"{titolo[:90]}{f' ({cose})' if cose else ''}: {'; '.join(sale[:12])}" + ("; e in altri cinema" if re.search(r"(?im)^\W*altri cinema", blocco) else ""))
    return "\n".join(dict.fromkeys(fuori))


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
    if aperto.startswith("FERMATO") or lo_fa_jack._NON_ENTRA.search(aperto[:3000]):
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
        perche = "In citta' quel cinema non c'e': questi sono quelli della provincia." if film_in_sala(testo) else "In citta' oggi non danno niente: questi sono i cinema della provincia."
        testo, da_dove_viene = await _i_film(dritto, testo, usa, a, mano, chiesto)
        if not da_dove_viene:
            return testo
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
    return bool(lo_fa_jack._NON_ENTRA.search(aperto[:3000]) or _PAGINA_PERSA.search(aperto[:500]) and not re.search(r"\(4(?:04|10)\b|\b404\b", aperto[:500]))


_PAGINA_PERSA = re.compile(r"(?i)«[^»]*\b(?:404|not found|pagina non trovata|non esiste|page not found|errore|ci dispiace)\b[^»]*»|il sito risponde con un errore")
_MOTORI = re.compile(r"(?i)^(?:www\.)?(?:google|bing|duckduckgo|yahoo|ecosia|startpage)\.")


def da_scrivere(stato: dict, nome: str, a: dict) -> dict:
    """Nella casella di ricerca di un sito va la cosa, non tutta la frase: «bici usata a Milano sotto i 200 euro» non trova niente. In un motore di ricerca invece la frase aiuta."""
    testo = str(a.get("testo") or "")
    if nome != "pc_browser_scrivi" or a.get("file") or len(testo.split()) < 4 or not parole_pc.di_ricerca(a.get("nome")) or _MOTORI.match(str((stato.get("browser_dove") or {}).get(str(a.get("mano") or 1)) or "")):
        return a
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
_SI_E_BASTA = re.compile(r"\W*(?:s[iì]|certo|ok(?:ay)?|va bene|vai|procedi|fallo|continua|yes|sure)(?:\W+(?:grazie|dai|pure|procedi|vai|fallo|certo))*\W*", _I)
_DA_FARE_LI = re.compile(r"\b(?:apr|guard|cerc|proced|prenot|acquist|compr|legg|controll|ved|mostr|continu|filtr|confront)\w*", _I)
_TORNA_ANCHE = re.compile(r"\b(?:torn\w+|ritorn\w+|fino a[li]?)\b", _I)
_ALTRO_TEMA = re.compile(r"\b(?:dist(?:a|ano|anza|anze)|quanti (?:km|chilometri)|che tempo|meteo|prevision\w+|piov\w+|temperatur\w+|dove (?:si )?mangi\w+|ricett\w+|notizi\w+|cos['’]?\s?[eè]|cosa (?:signific\w+|vuol dire|vedere|fare|visitare)|come (?:si|faccio|posso|stai|va|funziona)|raccont\w+|consigli su|what's|how (?:do|to)|weather)\b", _I)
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
    liscio = lambda t: pc_pagina.senza_accenti(str(t or "")).lower()  # noqa: E731
    note = {p[:5] for p in _UNA_PAROLA.findall(liscio(f"{prima} " + " ".join(str(t)[:4000] for _chi, t in (stato.get("detti_prima") or [])[-2:])))}
    nuove = [p for p in _UNA_PAROLA.findall(adesso) if liscio(p) not in _DEL_SEGUITO and liscio(p)[:5] not in note]
    if not nuove:
        return False
    senza = re.sub(rf"\b(?:{'|'.join(map(re.escape, nuove))})\b", " ", adesso)
    return da_dove(_aggiunge(prima, senza, oggi), oggi) == url


_UNA_STAZIONE = re.compile(r"\s+(?:centrale|termini|tiburtina|ostiense|garibaldi|porta\s+(?:nuova|garibaldi|susa|genova|vescovo)|(?:s\.?\s?m\.?|santa\s+maria)\s+novella|campo\s+di\s+marte|mestre|santa\s+lucia|lambrate|rogoredo|afragola|brignole|piazza\s+principe)$", _I)


def _un_posto_noto(t: str, verso: str) -> str:
    """Il posto dopo «da» o dopo «a», se e' una citta', una stazione o un aeroporto che si conosce; "" = non ce n'e'."""
    for m in re.finditer(rf"(?i)\b(?:{verso})\s+(?=[^\W\d_])", t):
        dopo = [p.strip(" ,.;:!?") for p in re.split(r"\s+", t[m.end():])[:4]]
        for i in range(len(dopo), 0, -1):
            if (nome := " ".join(dopo[:i])) and not re.search(r"[,.;:!?]", " ".join(re.split(r"\s+", t[m.end():])[:i])[:-1]) and (nome.lower() in _STAZIONI or _aeroporti(nome) or _zona(nome) or (s := _UNA_STAZIONE.search(nome)) and _zona(nome[:s.start()])):
                return nome if nome[:1].isupper() else nome.title()
    return ""


def _aggiunge(prima: str, dopo: str, oggi: datetime.date) -> str:
    """La ricerca di prima con quello che ha detto dopo. Un giorno, un'ora o un prezzo nuovo prende il posto di quello di prima: «e per domenica?» non e' un viaggio che torna domenica."""
    dopo = _col_mese(prima, dopo, oggi)
    dopo = " ".join(_CONGIUNGE.sub(" ", dopo).split()).strip(" ,;.")
    v = capisci(dopo, oggi)
    if (v.giorni or v.mese) and not _TORNA_ANCHE.search(dopo):
        prima = _un_mese(_giorni(prima, oggi)[1], oggi)[1]
    if v.massimo or v.minimo:
        prima = _prezzi(prima)[2]
    if any(r.search(dopo) for r, _da in _PARTI_DEL_GIORNO) or ora_giusta.ore_dette(dopo):
        for r, _da in _PARTI_DEL_GIORNO:
            prima = r.sub(" ", prima)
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


def seguito(stato: dict, oggi: datetime.date | None = None) -> tuple[str, str]:
    """«Dopo le 8, una persona sola», sotto ai treni appena trovati: (la ricerca di prima con quello che ha aggiunto, l'indirizzo). La pagina non ce l'ha piu' davanti, e un'AI vera i treni dopo le 8 li ha inventati
    (28/12/2026). ("", "") = ringrazia, chiede un'altra cosa, o prima non c'era una ricerca."""
    pulito, oggi = lambda t: " ".join(str(t or "").split("\n\n[Nota automatica")[0].replace("’", "'").split()), oggi or oggi_da_lui()  # noqa: E731
    adesso = pulito(stato.get("user_message") or stato.get("chiesto"))
    if not adesso or not stato.get("detti_prima") or len(adesso.split()) > 16 or _GRAZIE.fullmatch(adesso) or _ALTRO_LAVORO.search(adesso) or _ALTRO_TEMA.search(adesso) or lavoro_pc._INDIRIZZO.search(adesso) or da_dove(adesso, oggi):
        return "", ""
    detti, dopo, chiusi = list(stato.get("detti_prima") or []), [], dove_eravamo.muri(stato)
    adesso = _in_quel_posto(detti, adesso)
    if _SI_E_BASTA.fullmatch(adesso):   # «sì»: a che cosa?
        domanda = re.findall(r"[^.!?\n]{3,300}\?", str(next((t for chi, t in reversed(detti) if chi != "user"), ""))[-1500:])
        if not domanda or not _DA_FARE_LI.search(domanda[-1]) or _ALTRO_LAVORO.search(domanda[-1]):
            return "", ""
    else:
        dopo.append(adesso)
    for testo in [pulito(t) for chi, t in reversed(detti) if chi == "user"][:4]:
        insieme = testo
        for x in reversed(dopo):
            insieme = _aggiunge(insieme, x, oggi)
        url = da_dove(insieme, oggi)
        if da_dove(testo, oggi) or chiusi and e_una_ricerca(testo, oggi) or url and capisci(insieme, oggi).dove and not capisci(testo, oggi).dove:   # l'ultimo: mancava solo il posto
            if chiusi and (not url or casa(url) in chiusi):   # quel sito non l'ha fatto entrare: si va subito dove c'e' la stessa cosa
                url = altrove(insieme, chiusi, oggi)
                stato["cambiato_sito"] = (chiusi[0], casa(url)) if url else ()
            return (insieme, url) if url and not (dopo and _parla_d_altro(stato, testo, adesso, url, oggi)) else ("", "")
        if len(testo.split()) > 16 or _ALTRO_LAVORO.search(testo) or _ALTRO_TEMA.search(testo):
            break
        if not _SI_E_BASTA.fullmatch(testo) and not _GRAZIE.fullmatch(testo):
            dopo.append(testo)
    return "", ""


def cosa_cerca(stato: dict) -> str:
    """La ricerca, con le parole dell'utente: quella di adesso, o quella di prima con quello che ha aggiunto."""
    return stato.get("ricerca_intera") or estranei.chiesto(stato)


def primo_passo(stato: dict) -> tuple[str, dict] | None:
    """Si sa gia' dove si cerca quella cosa: la pagina dei risultati la apre l'app, e l'AI parte da li'."""
    if stato.get("guidata") or stato.get("browser_dove") or not lo_fa_jack._vale(stato):
        return None
    if _GRAZIE.fullmatch(str(stato.get("user_message") or stato.get("chiesto") or "")):
        return None
    intera, url = seguito(stato)
    if url:
        stato["ricerca_intera"], stato["dritto_pronto"] = intera, url
        return "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Riapro i risultati"}
    chiesto = estranei.chiesto(stato)
    if url := da_dove(chiesto):
        stato["dritto_pronto"] = url
        return "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Apro i risultati"}
    if url := lo_fa_jack.da_guardare(chiesto):   # «fammi vedere quanto costa Spotify»: dritto nel suo sito, senza passare dallo schermo dell'utente
        return "pc_browser_apri", {"url": url, "mano": 1, "spiegazione": "Apro il sito"}
    return None
