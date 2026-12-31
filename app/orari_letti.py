"""«Dune: 14:10, 16:30, 18:00», e quegli orari non li aveva letti nessuno (28/12/2026).

Provando Jack con un'AI vera su un sito di cinema che gli orari li dice solo aprendo il film: ha letto i titoli, e accanto ne ha scritti quarantotto, tutti inventati e tutti verosimili. Chi ci crede resta fuori.
quando_detto.py guarda la prima riga di chi chiede «a che ora»; qui si guardano tutti, per le cose che si leggono in giro: film, treni, negozi, musei. Dal 29/12/2026 anche in chat, coi risultati delle ricerche, e anche
uno solo quando e' proprio quello che ha chiesto: «il museo e' aperto 9:00–18:30», e nei risultati c'era solo il prezzo.
- manca(): la risposta torna indietro, con la strada per leggerli davvero;
- togli(): se li ridice, spariscono, e l'utente sa che non ci sono.
Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import datetime
import functools
import itertools
import re

from . import cerca_bene, date_campo, dove_eravamo, estranei, fatto_lingue, lo_fa_jack, mai_cercato, ora_giusta, per_intero, quando_detto

_I = re.IGNORECASE
VOLTE = 2
_SI_LEGGONO = re.compile(
    r"\b(?:film|cinema|spettacol\w+|proiezion\w+|programmazione|tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|traghett\w+|metro|tram|navett\w+|coincidenz\w+|orari[oi]?|che or[ae]|apert[oaie]|apr(?:e|ono)|apertur\w+|chius[oaie]|chiud\w+|chiusur\w+|partenz\w+|"
    r"concert\w+|teatr\w+|muse[oi]|mostr[ae]\b(?!mi)|partit[ae]|tv|televis\w+|canal[ei]|rai|farmaci[ae]|messa|messe|bibliotec\w+|sportell\w+|uffici\w*|ristorant\w+|pizzeri[ae]|negozi\w*|supermercat\w+|palestr\w+|piscin\w+|cors[oi]|lezion\w+|alba|tramonto|"
    r"movies?|showtimes?|trains?|flights?|ferr(?:y|ies)|open(?:ing)?|closes?|hours|museums?|shows?|matches|pharmac\w+|restaurants?|peliculas?|cines?|vuelos?|horarios?|abre[n]?|abierto|cierra[n]?|horaires?|ouvert\w*|ouvre\w*|ferme\w*|seances?|vols?|zug|zuge|flug|fluge|kino|geoffnet|offnet|schliesst|offnungszeit\w*|"
    r"what time|quelles? heures?|wie ?viel uhr|uhrzeit|que horas?)\b", _I)
# Un programma da inventare: li' gli orari li propone Jack. «Che turni fa la farmacia?», «il calendario delle partite», «sto organizzando una serata: a che ora comincia lo spettacolo?», «al piano di sotto»: quelli si leggono, e il controllo era spento (30/12/2026).
_LI_FA_JACK = re.compile(r"\b(?:itinerari\w*|scalett\w+|tabella di marcia|giornata tipo|orario (?:di studio|settimanale)|programma(?:mi|ci|re)|organizza(?:mi|ci|re|rmi|rci|rlo|rla)?|organizz(?:iamo|o)|pianific(?:a|ami|aci|are|armi|arci|hiamo|o)|piano (?:di (?:studi\w*|allenament\w+|lavoro|viaggio)|alimentare|settimanale|per)|"
                         r"itinerary|plan (?:me|my|a)|schedule (?:me|my))\b|"
                         r"\b(?:fammi|facci|fai|fare|farmi|farci|crea\w*|prepar\w+|scriv\w+|imposta\w*|stila\w*|butta giu|proponi\w*|suggerisci\w*|consiglia\w*|vorrei|voglio|mi serve|ho bisogno di|make|create|write|build|draft|give me)\b[^.?!\n]{0,40}\b(?:turni|agenda|calendario|programma|allenament\w+|tabella|schedule|timetable|calendar)\b", _I)
# «Gli allenamenti della settimana» li propone lui, ma «a che ora sono gli allenamenti?» sta scritto.
_ALLENAMENTI = re.compile(r"\ballenament\w+\b", _I)


_adesso = datetime.datetime.now


def _testi(stato: dict) -> list[str]:
    """Quello che ha letto: le pagine del browser, i risultati delle ricerche e le schede che aveva davanti in chat."""
    in_chat = [per_intero.di(m["content"]) for i, m in enumerate(stato.get("messages") or ()) if isinstance(m, dict) and isinstance(m.get("content"), str) and (m.get("role") == "tool" or i and m.get("role") == "system")] if stato.get("letto_web") else []
    from . import programma_film   # qui: si appoggia a mezzo programma
    return [str(t or "") for t in (programma_film.letto(stato), *(stato.get("letti_pc") or ()), *in_chat, *((stato.get("accanto"),) if in_chat and stato.get("accanto") else ()))]


# Un orario e' l'insieme dei minuti del giorno che puo' voler dire: «20:00» (1200,), «alle 8» (480, 1200). Fino al 30/12/2026 si guardava l'ora su dodici, e passavano «chiude alle 20:00» con «8:00-19:30» nella pagina
# e «apre alle 7:30» dove c'era solo 19:30. E' letto se almeno uno sta scritto: nel dubbio fra mattina e sera valgono tutti e due.
Ora = tuple[int, ...]
_PARTE_DEL_GIORNO = re.compile(r"\*{0,2}[ \t]{1,2}(?:(?:di|del|della|in the|at|du|de la|da|de|am)\s)?(?:(?P<mattina>mattin[ao]|morning|matin|ma[ñn]ana|madrugada|manh[ãa]|morgens|vormittags?)|(?P<sera>pomeriggio|sera|afternoon|evening|apr[eè]s-midi|soir|tarde|nachmittags?|abends?)|(?P<notte>notte|night|nuit|noche|noite|nachts?))\b", _I)
_DI_SERA = re.compile(r"\b(?:ser[ae]\b|serat\w+|serale|stasera|pomeriggi\w*|pomeridian\w+|nott\w*|stanotte|cena\b|cenare|tonight|evenings?\b|afternoons?\b|nights?\b|dinner|abend\w*|nachmittag\w*|nachts?\b|soir\w*|apr[eè]s-midi|nuits?\b|noche|tarde|noite|jantar|diner)", _I)
_AP = re.compile(r"\s?([ap])\.?\s?m\b", _I)
_AM_O_PM = re.compile(r"\d\s?[ap]\.?\s?m\b", _I)
_ACCANTO = re.compile(r"[\s,;/|()–—*-]*(?:(?:e|ed|o|alle|dalle|le|ore|to|and|bis|und|a|à|et|y|h)\b[\s,;/|()–—*-]*){0,3}", _I)   # fra due orari, senza una parola in mezzo


def _esatta(h: int, m: int, ap: str, dopo: str) -> Ora | None:
    """L'ora precisa, se si capisce: «20:00», «8 pm», «le 9 di sera». None = puo' essere di mattina o di sera."""
    if ap := ap or (x[1] if (x := _AP.match(dopo)) else ""):
        return (h % 12 + (12 if ap in "pP" else 0)) * 60 + m,
    if h == 0 or h > 12:
        return h % 24 * 60 + m,
    if (p := _PARTE_DEL_GIORNO.match(dopo)) and h < 12:
        return (h + 12 if p["sera"] or p["notte"] and h > 5 else h) * 60 + m,
    return None


def _intorno(t: str, da: int, a: int, quanto: int = 60) -> str:
    """Quello che sta li' accanto, nella stessa riga."""
    prima, dopo = t[max(0, da - quanto):da], t[a:a + quanto]
    return prima[prima.rfind("\n") + 1:] + " " + dopo.split("\n", 1)[0]


def _una_volta(legge):
    """Le pagine lette sono sempre quelle, e a ogni risposta si ripassano dieci volte: ognuna si legge una volta sola. Si tiene l'impronta, non il testo."""
    gia: dict[tuple[int, int], frozenset] = {}

    @functools.wraps(legge)
    def fa(t: str) -> frozenset:
        if len(t) < 300:
            return frozenset(legge(t))
        if (r := gia.get(chi := (hash(t), len(t)))) is None:
            if len(gia) >= 800:
                gia.clear()
            r = gia[chi] = frozenset(legge(t))
        return r
    return fa


@_una_volta
def _lette(t: str) -> set[int]:
    """I minuti del giorno di tutti gli orari scritti in una pagina. Largo apposta."""
    q, segni = quando_detto, []
    t = q._ATTACCATE.sub(r"\1, ", t)
    precise = set()   # dove cominciano i numeri delle ore coi minuti: in «dalle 8 e mezza» le 8 in punto non ci sono
    for m in q.LETTA.finditer(t):
        segni.append((m.start(), m.end(), int(m[1]), int(m[2]), m[3] or "", False))
        if not 0 < int(m[2]) <= 24 or re.fullmatch(r"\s?[:h]\s?|\.", t[m.end(1):m.start(2)], _I):   # «ore 13, 15 e 17», «alle 18 e 20»: possono essere due spettacoli, e si tengono tutti e due i modi
            precise |= {m.start(1), m.start(2)}
    sulle_24 = any(h > 12 for _da, _a, h, _m, _ap, _n in segni) or bool(re.search(r"(?<![\d:.,])0[1-9]:[0-5]\d", t))   # «08:00», «19:30»: questa pagina dice le ore su ventiquattro
    segni += [(m.start(), m.end(), int(m[1]), 30 if m[2] else 15 if m[3] else 45, "", False) for m in q._E_MEZZA.finditer(t)]
    precise |= {m.start(1) for m in q._E_MEZZA.finditer(t)}
    segni += [(m.start(), m.end(2) if m[2] else m.end(), int(m[1] or m[2] or m[3]), 0, "", True) for m in q._ORA_TONDA.finditer(t) if m.start(m.lastindex) not in precise]
    sulle_24 = sulle_24 or any(h > 12 for _da, _a, h, _m, _ap, _n in segni)
    segni += [(m.start(), m.end(), int(m[1] or m[2]), 0, "", True) for r in (q._FORSE_ORA, q._LETTA_TONDA) for m in r.finditer(t) if m.start(m.lastindex) not in precise]
    segni += [(m.start(1) + x.start(), m.start(1) + x.end(), int(x[0]), 0, "", True) for m in q._ALTRE_TONDE.finditer(t) for x in re.finditer(r"\d+", m[1]) if m.start(1) + x.start() not in precise]
    segni.sort()
    fuori: set[int] = {720 if m[1] else 0 for m in q._A_META.finditer(t)}
    fine, prima, in_dubbio = -99, 0, False
    for i, (da, a, h, m, ap, nuda) in enumerate(segni):
        esatta = _esatta(h, m, ap, t[a:a + 24])
        attaccata = 0 <= da - fine <= 14 and bool(_ACCANTO.fullmatch(t, fine, da))
        if esatta:
            quali = esatta
        else:
            intorno = _intorno(t, da, a, 40)
            vicina = nuda and any(altra[2] > 12 and abs(altra[0] - da) <= 60 for altra in segni[max(0, i - 3):i + 4])   # «9-13 / 16-20»
            dubbio = (not (sulle_24 or vicina) or attaccata and (in_dubbio or h * 60 + m < prima) or bool(_DI_SERA.search(intorno) or _AM_O_PM.search(intorno))   # «9:00-1:00 / 4:00-8:00», «cena 7:30»
                      or nuda and not vicina)
            quali = (h % 12 * 60 + m, (h % 12 + 12) * 60 + m) if dubbio else (h * 60 + m,)
        fuori.update(quali)
        if a > fine:
            fine, prima, in_dubbio = a, max(quali), len(quali) > 1
    return fuori


def _letti(stato: dict) -> set[int]:
    """Gli orari scritti in quello che ha letto, detti dall'utente o nei messaggi di prima."""
    fuori: set[int] = set()
    for t in _testi(stato):
        fuori |= _lette(t[:200_000])
    for chi, t in (("user", estranei.intera(stato)), *(stato.get("detti_prima") or ())):
        fuori |= _lette(t := str(t or "")[:200_000])
        if chi == "user":   # «alle nove di sera», detto a parole
            fuori |= {x for h, m in ora_giusta.ore_dette(t) for x in (h * 60 + m, (h + 12) * 60 + m)}
    return fuori


def _senza_riquadri(risposta: str) -> str:
    """Senza i blocchi di codice e i pulsanti. Lunga uguale: i posti restano quelli."""
    return re.sub(r"```.*?(?:```|\Z)", lambda m: re.sub(r"[^\n]", " ", m[0]), risposta[:40_000], flags=re.S)


# «2h 06min», «1h50», «durata 1:50»: quanto dura, non a che ora. «20h30» e' un orario.
_E_UNA_DURATA = re.compile(r"\d{1,2}\s?h\s[0-5]\d|\d\s?h\s?[0-5]\d", _I)
_A_QUEST_ORA = re.compile(r"(?:\b(?:à|dès|vers|ore|alle|dalle|at|um|ab|las|às)|jusqu['’]à|\d\s?h\s?[0-5]?\d?\s?[-–])\s{0,2}$", _I)   # «ouvre à 9 h 30», «9h30-17h30»
_DE_A = re.compile(r"\s?(?:à|a|-|–)\s?\d{1,2}\s?h", _I)   # «de 9h30 à 17h30»: un orario. «Un film de 1h50» no
_DOPO_DURATA = re.compile(r"\s?(?:min\w*\b|m\b|')|\s(?:ore|h)\b(?!\s?\d)", _I)
_NON_E_UN_ORA = re.compile(r"\b(?:version[ei]?|release|capitolo|paragrafo|art|articolo|voto|punteggio|valutazion[ei]|rating|media|score|bewertung|note|nota|classe|euro\s6)\W{0,4}$", _I)   # «versione 2.10», «voto 4.50 su 5»
_DOPO_UN_VOTO = re.compile(r"\s?(?:(?:su\s|/\s?)(?:5|10)\b(?![.,]\d|\s?(?:€|euro\b))|out of\b|stell[ae]\b|stars?\b|⭐|★)", _I)   # «18.20 / 10,90€»: l'ora e il prezzo, non un voto (31/12/2026)
_PRIMA_DURATA = re.compile(r"\b(?:durat[ae]|dura|duration|dauer|duree|viaggio di|volo di|in sole?)\W{0,4}$", _I)
# «Di solito apre alle 9:00», «verso le 18»: dice da se' che non l'ha letto.
_A_OCCHIO = re.compile(r"\b(?:circa|verso|intorno a\w*|attorno a\w*|di solito|solitamente|in genere|generalmente|normalmente|di norma|spesso|quasi sempre|tipicamente|probabil\w+|dovrebb\w+|potrebb\w+|indicativ\w*|a memoria|usually|typically|normally|generally|about|around|probably|"
                       r"normalerweise|meistens|ungefahr|gegen|d'habitude|generalement|environ|vers|normalmente|alrededor|suele\w*)\b", _I)


def _ore(testo: str, tonde: bool = False, dubbie: bool = False) -> list[tuple[int, int, Ora, str]]:
    """Gli orari di quel testo: (da dove, fin dove, che ora puo' essere, com'e' scritto). «tonde»: anche «alle 9», «ore 18». «dubbie»: qui le 8:30 possono essere anche di sera (_in_dubbio). Le durate no."""
    trovati = []
    for m in quando_detto._ORA.finditer(testo):
        prima = testo[max(0, m.start() - 16):m.start()]
        if _E_UNA_DURATA.fullmatch(m[0].strip()) and not (_A_QUEST_ORA.search(prima) or re.search(r"\bde\s$", prima) and _DE_A.match(testo, m.end())):
            continue
        if _DOPO_DURATA.match(testo[m.end():m.end() + 8]) and "h" in m[0].lower() or _PRIMA_DURATA.search(prima):
            continue
        if "." in m[0] and (_NON_E_UN_ORA.search(prima) or _DOPO_UN_VOTO.match(testo, m.end())):
            continue
        trovati.append((m.start(), m.end(), [(int(m[1]), int(m[2]))], m[3] or "", False))
    for m in _DUE_CON_LA_BARRA.finditer(testo):
        if not any(da < m.end() and m.start() < a for da, a, *_r in trovati):
            trovati += [(m.start(1), m.end(2), [(int(m[1]), int(m[2]))], "", False), (m.start(3), m.end(4), [(int(m[3]), int(m[4]))], "", False)]
    if tonde:
        trovati += [(da, a, quali, ap, quali[0][1] == 0) for da, a, quali, ap in quando_detto.tonde_dette(testo) if not any(da < y and x < a for x, y, *_r in trovati)]
    trovati.sort(key=lambda x: x[:2])
    fuori, fine, prima_era = [], -99, 0
    for i, (da, a, quali, ap, nuda) in enumerate(trovati):
        minuti: list[int] = []
        for h, m in quali:
            if esatta := _esatta(h, m, ap, testo[a:a + 24]):
                minuti += esatta
            elif testo[da] != "0" and (dubbie or nuda and not any(o[2][0][0] > 12 and abs(o[0] - da) <= 80 and "\n" not in testo[min(o[0], da):max(o[0], da)] for o in trovati[max(0, i - 2):i + 3])   # «chiude alle 8»; «apre alle 9 e chiude alle 20»: qui le 9 sono di mattina
                                       or 0 <= da - fine <= 14 and h * 60 + m < prima_era and _ACCANTO.fullmatch(testo, fine, da) or _DI_SERA.search(_intorno(testo, da, a))):
                minuti += [h % 12 * 60 + m, (h % 12 + 12) * 60 + m]
            else:
                minuti.append(h * 60 + m)
        fuori.append((da, a, tuple(sorted(set(minuti))), " ".join(testo[da:a].replace("*", "").split())))
        fine, prima_era = a, max(minuti)
    return fuori


_SULLE_24 = re.compile(r"(?<![\d.,:/€$£])(?:1[3-9]|2[0-4])[:.][0-5]\d(?!\d|[.,:/]\d|\s?(?:€|euro\b|eur\b|\$|£|km\b|kg\b|%))")


def _in_dubbio(stato: dict, risposta: str) -> bool:
    """«It closes at 8:00», o una domanda su stasera: qui un'ora fino alle 12 puo' essere anche di sera. «It opens at 8:00 and closes at 20:00» no."""
    return bool(_DI_SERA.search(_chiesto(stato))) or (bool(_AM_O_PM.search(risposta[:16_000])) or fatto_lingue.lingua(risposta[:3000]) == "en") and not _SULLE_24.search(risposta[:16_000])


def _detti(risposta: str, tonde: bool = False, dubbie: bool = False) -> dict[Ora, str]:
    fuori: dict[Ora, str] = {}
    for _da, _a, ora, com_e in _ore(_senza_riquadri(risposta), tonde, dubbie):
        fuori.setdefault(ora, com_e)
    return fuori


# «Sono le 9:11»: che ore sono Jack lo sa. «Ikea chiude alle 21:00», detto alle nove di mattina, no: passava, perche' qui le 9 e le 21 sono la stessa ora (30/12/2026).
# «Le visite sono alle 10:45» e «aperta ora, chiude alle 22:30», dette alle 10:43, non dicono che ore sono.
_ADESSO_SONO = re.compile(r"\b(?:(?:sono|saranno)(?:\s[^\W\d_]{2,14}){0,3}\sle|(?:ora|orario) (?:esatt[ao]|attuale|local[ei]|di [^\W\d_]{2,20}|corrente)|(?:it['’]?s|it is|the time is|es ist|il est)(?:\s(?:now|currently|about|almost|exactly|already|just|right|jetzt|gerade|genau|fast|actuellement|environ|presque|maintenant)){0,2}|"
                          r"(?:son|sao)(?:\s(?:ahora|casi|ya|agora|quase)){0,2}(?:\sl?as)?)\W{0,4}$", _I)


def _di_adesso(risposta: str, dubbie: bool = False) -> set[Ora]:
    """Gli orari della risposta che dicono che ore sono adesso."""
    testo, adesso, fuori = _senza_riquadri(risposta), _adesso(), set()
    vicine = {(q := adesso + datetime.timedelta(minutes=n)).hour * 60 + q.minute for n in range(-15, 6)}
    for da, _a, ora, _c in _ore(testo, True, dubbie):
        sono = _ADESSO_SONO.search(lo_fa_jack._liscio(testo[max(0, da - 40):da]))
        if ora[0] % 5 and vicine & set(ora) or sono and {x % 720 for x in vicine} & {x % 720 for x in ora}:   # «sono le 9:11» si dice anche di sera
            fuori.add(ora)
    return fuori


# «Partenza 8:10, durata 1 h 30 min», e lui scrive «8:10 → 9:40»: e' un conto, non un'invenzione. Lo stesso per le partite della NBA dette nell'ora italiana, e per «0810», come si scrive negli aeroporti (29/12/2026).
_DURA = re.compile(r"(?<![\d:.,])(?P<h>\d{1,2})\s?(?:h(?=\d|\b)|(?:ore|ora|hours?|hrs?|std|horas?|heures?|stunden?)\b)\.?\s?(?:e\s)?(?:(?P<m>[0-5]?\d)(?:\s?(?:m|min\w*)\b|'|(?![\d:.,])))?|(?<![\d:.,])(?P<s>\d{1,3})\s?(?:(?:min|mins|minut[oie]|minutos?|minutes?|minuten)\b|['′])|\bdurat[ae]:?\s(?P<dh>\d{1,2})[:.](?P<dm>[0-5]\d)\b", _I)
_ATTACCATI = re.compile(r"(?<![\d.,:/€$£#-])(?P<h>[01]\d|2[0-3])(?P<m>[0-5]\d)(?![\d.,:/]|\s?(?:€|euro\b|km\b|m\b|mq\b|posti\b|giorni\b))")
_ORA_DI_UN_POSTO = re.compile(r"\b(?:[Oo]ra|[Oo]rario|[Oo]re) di (?!Apertur|Chiusur|Visita|Ingress)[A-Z][^\W\d_]{2,}")   # «ora di Tokyo», non «orario di apertura»: con quello qualunque orario inventato passava per un cambio di fuso (29/12/2026)
_ALTRO_FUSO = re.compile(r"\b(?:ora|orario|ore) (?:italian\w|local\w|nostr\w)|\bfus[oi]\b|\b(?:in|per l'|dall')\s?itali\w+|\b(?:our|your|local|italian) time\b|\bcet\b", _I)
_QUANDO_FINISCE = re.compile(r"\b(?:finisc\w+|finir\w+|termin\w+|arriv\w+|fine|uscit\w+|ends?|over|ending)\b", _I)


# «L'ultimo ingresso e' un quarto d'ora prima della chiusura»: 18:45 viene da li'.
_DURA_A_PAROLE = tuple((re.compile(r, _I), n) for r, n in ((r"\b(?:un )?quarto d['’ ]ora\b|\bquarter of an hour\b|\bviertelstunde\b|\bquart d['’]heure\b", 15), (r"\bmezz['’ ]?ora\b|\bhalf an hour\b|\bhalbe stunde\b|\bdemi-heure\b|\bmedia hora\b", 30),
                                                           (r"\btre quarti d['’ ]ora\b", 45), (r"\bun['’ ]ora\b|\ban hour\b|\beine stunde\b|\bune heure\b|\buna hora\b", 60), (r"\bun['’ ]ora e mezz[ao]\b", 90), (r"\bdue ore\b|\btwo hours\b", 120)))


def _minuti(m: re.Match) -> int:
    return int(m["s"]) if m["s"] else int(m["h"] or m["dh"]) * 60 + int(m["m"] or m["dm"] or 0)


def _durate(testi) -> set[int]:
    """I minuti che dura qualcosa, da cinque minuti a undici ore. «20h30» e' un orario."""
    return set().union(*(_durate_di(str(t or "")[:200_000]) for t in testi))


@_una_volta
def _durate_di(t: str) -> set[int]:
    return {d for m in itertools.islice(_DURA.finditer(t), 2000) if 5 <= (d := _minuti(m)) < 660} | {n for r, n in _DURA_A_PAROLE if r.search(t)}


def _attaccati(stato: dict) -> set[int]:
    return set().union(*(_attaccati_in(t[:200_000]) for t in _testi(stato)))


@_una_volta
def _attaccati_in(t: str) -> set[int]:
    """«Partenze 0810 0935 1110»: tre almeno nella stessa riga, se no puo' essere un anno, o il numero di un volo. «1930 2030 2130» sembrano anni: valgono se sono in fila, uno dopo l'altro e senza parole in mezzo («dal 1930 al 1945» no)."""
    fuori: set[int] = set()
    for riga in t.split("\n"):
        tutti = list(itertools.islice(_ATTACCATI.finditer(riga[:4000]), 200))
        in_fila = len(tutti) >= 3 and all(int(a[0]) < int(b[0]) and not re.search(r"\w", riga[a.end():b.start()]) for a, b in zip(tutti, tutti[1:]))
        sicuri = [m for m in tutti if not 1900 <= int(m[0]) <= 2059]
        if len(sicuri) >= 3 or in_fila and (sicuri or int(tutti[-1][0]) - int(tutti[0][0]) > 60):
            fuori |= {int(m["h"]) * 60 + int(m["m"]) for m in (tutti if in_fila else sicuri)}
    return fuori


def _finiscono(stato: dict) -> set[int]:
    """«Dune ore 18:00, durata 155 min»: a che ora finisce ogni cosa di cui la pagina dice, li' vicino, quando comincia e quanto dura."""
    fuori: set[int] = set()
    for t in _testi(stato):
        righe = t[:120_000].split("\n")
        for i, riga in enumerate(righe[:3000]):
            if not (durate := _durate((riga,))) or len(durate) > 8:
                continue
            intorno = riga if quando_detto._ORA.search(riga) else "\n".join(righe[max(0, i - 2):i + 3])
            ore = [x for _da, _a, o, _c in _ore(intorno[:4000])[:24] for x in o]
            fuori |= {(o + d) % 1440 for o in ore for d in durate}
    return fuori


# Quello che comincia a un'ora e dura un tot. Un museo e un negozio no: li' un conto e' solo «un'ora prima della chiusura».
_CHE_DURA = re.compile(r"\b(?:film|cinema|spettacol\w+|proiezion\w+|tren[oi]|vol[oi]|aere[oi]|autobus|bus|pullman|traghett\w+|metro|tram|navett\w+|coincidenz\w+|viagg\w+|partenz\w+|arriv\w+|concert\w+|teatr\w+|partit[ae]|gioca\w*|cors[oi]|lezion\w+|movies?|showtimes?|trains?|flights?|ferr(?:y|ies)|"
                       r"match(?:es)?|games?|peliculas?|cines?|vuelos?|seances?|vols?|zug|zuge|flug|fluge|kino)\b", _I)


_UNA_VISITA = re.compile(r"\b(?:visit[ae]|tour|escursion\w+|git[ae]|crocier\w+|laborator\w+|appuntament\w+|riunion\w+|visits?|tours?|appointments?|meetings?|besichtigung\w*|visites?|visitas?)\b", _I)   # «a che ora finisce la visita delle 10?»: una visita dura; ma non dice quando chiude il museo
_APRE_O_CHIUDE = re.compile(r"\b(?:apr[eio]\w*|apert\w+|chiu[ds]\w+|open\w*|clos\w+|offnungs\w*|geoffnet|geschlossen|ouvert\w*|ferme\w*|abiert\w+|cerrad\w+|cierra\w*)\b", _I)
_PRIMA_DELLA_FINE = re.compile(r"\b(?:prima|before|vorher|avant|antes|ultim\w+ (?:ingress\w+|entrat\w+|access\w+|visit\w+)|last (?:entry|admission)|letzter einlass|derniere (?:entree|admission)|ultima entrada)\b", _I)


# «Una visita ogni 30 minuti dalle 10»: alle 11:30 ce n'e' una, e nella pagina non c'e' scritto.
_OGNI_TANTO = re.compile(r"\b(?:ogni|every|alle|toutes les|cada|jede|partenze? ogni|un[oa]? ogni)\s+(?:(?P<n>\d{1,3})\s?(?:min\w*|['’′])|(?P<mezza>mezz['’]?\s?ora|half (?:an )?hour|demi-heure|media hora|halbe stunde)|(?P<quarto>quarto d['’]\s?ora|quarter(?: of an)? hour)|(?P<ora>ora|hour|heure|hora|stunde))\b|\b(?P<sempre>hourly)\b", _I)


@_una_volta
def _ogni_quanto(t: str) -> set[tuple[int, int]]:
    """(da che ora, ogni quanti minuti), con le ore della stessa riga: «Visite ogni 30 minuti dalle 10»."""
    fuori: set[tuple[int, int]] = set()
    for m in itertools.islice(_OGNI_TANTO.finditer(t), 50):
        n = int(m["n"]) if m["n"] else 30 if m["mezza"] else 15 if m["quarto"] else 60
        if 5 <= n <= 240:
            riga = t[max(t.rfind("\n", 0, m.start()) + 1, m.start() - 200):min((t.find("\n", m.end()) + 1 or len(t) + 1) - 1, m.end() + 200)]
            fuori |= {(x, n) for _da, _a, o, _c in _ore(riga, True) for x in o}
    return fuori


def _calcolati(stato: dict, risposta: str, mai: set[Ora], letti: set[int], dubbie: bool = False) -> set[Ora]:
    """Fra gli orari mai letti, quelli che vengono da un conto: partenza piu' durata, o la stessa differenza di ore per tutti."""
    senza, buoni = _senza_riquadri(risposta), set()
    durate = _durate((*_testi(stato), estranei.intera(stato), *((senza,) if stato.get("letto_web") else ())))
    if not _CHE_DURA.search(chiesto := _chiesto(stato)) and not (_UNA_VISITA.search(chiesto) and not _APRE_O_CHIUDE.search(chiesto)):   # «la visita dura 2 ore e mezza» non dice che un museo aperto alle 9 chiude alle 18:30
        durate = {d for d in durate if d <= 60} if _PRIMA_DELLA_FINE.search(lo_fa_jack._liscio(senza)) else set()
    tutte = [x for _da, _a, o, _c in _ore(senza, True, dubbie) for x in o if x in letti]
    for riga in senza.split("\n") if durate else ():
        qui = [o for _da, _a, o, _c in _ore(riga, True, dubbie)]
        partenze = [x for o in qui for x in o if x in letti] or (tutte if len(tutte) <= 3 else [])   # «Aperta fino alle 20. L'ultima entrata e' alle 19:45»
        buoni |= {o for o in qui if o in mai and any((x - p) % 1440 in durate or (p - x) % 1440 in durate for x in o for p in partenze)}
    if mai - buoni and (passo := set().union(*(_ogni_quanto(t[:200_000]) for t in _testi(stato)))):
        buoni |= {o for o in mai if any((x - p) % 1440 % n == 0 for x in o for p, n in passo)}
    if mai - buoni and durate and _QUANDO_FINISCE.search(lo_fa_jack._liscio(f"{estranei.chiesto(stato)}\n{senza[:4000]}")):   # «Dune finisce alle 20:35»: quando comincia, nella risposta, puo' non esserci
        finiscono = _finiscono(stato)
        buoni |= {o for o in mai if finiscono & set(o)}
    if (resto := mai - buoni) and (_ALTRO_FUSO.search(lo_fa_jack._liscio(f"{estranei.intera(stato)}\n{senza[:6000]}")) or _ORA_DI_UN_POSTO.search(f"{estranei.intera(stato)}\n{senza[:6000]}")):
        if any(all(any((x - k * 60) % 1440 in letti for x in o) for o in resto) for k in range(1, 24)):
            buoni |= resto
    return buoni


def _dopo(stato: dict) -> str:
    """La richiesta di prima, se e' quella che continua e l'aveva fatta nel browser: gli orari nuovi li dovrebbe avere riletti (28/12/2026: «dopo le 8», e i treni dopo le 8 erano inventati)."""
    r, adesso = dove_eravamo._prima(stato), str(stato.get("chiesto") or stato.get("user_message") or "")
    if not r or not r["pagina"] or cerca_bene._ALTRO_LAVORO.search(adesso) or cerca_bene._ALTRO_TEMA.search(adesso):
        return ""
    return r["chiesto"] if cerca_bene.seguito(stato)[1] or dove_eravamo._continua(stato) else ""


# «A che ora apre?», «che orari fa?»: l'orario e' proprio quello che vuole sapere.
_CHIEDE_L_ORA = re.compile(r"\b(?:a|fino a|da) che or[ae]\b|\bche orar\w+\b|\borari?o?\b|\bquando (?:apre|aprono|chiude|chiudono|parte|partono|arriva|comincia|inizia|finisce|gioca)\b|\b(?:e|sono|sara|saranno|resta|trovo) (?:ancora |gia )?(?:apert|chius)[oaie]\b|"
                                    r"\bwhat time\b|\b(?:opening|business) hours\b|\b(?:is|are) [^.!?]{2,40} open\b|\bwhen (?:does|do) [^.!?]{2,40} (?:open|close|start|leave)\b|\bum wie ?viel uhr\b|\boffnungszeit\w*|\bhoraires?\b|\ba quelle heure\b|\ba que hora\b|\bhorarios?\b", _I)
_UN_CONTO_SUO = re.compile(r"\b(?:a che ora|quando) (?:devo|dovrei|mi conviene|conviene|posso|dobbiamo|mi (?:sveglio|alzo)|parto|esco|mi metto)\b|\bche ore (?:sono|saranno)\b|\bche ora (?:e|sara)\b(?=\W*$|\W*[?!.]| (?:a|in|adesso|ora|qui|li|da)\b)|\bfus[oi]\b", _I)


# «A che ora è meglio cenare?», «a che ora mi sveglio per il treno delle 8:10?», «quando conviene seminare i pomodori?»: un consiglio, o un conto sulla sua giornata. Non sta scritto in nessuna pagina, e tornava indietro (30/12/2026).
_E_LA_SUA_GIORNATA = re.compile(r"\ba che ora (?:esco|usciamo|parto da casa|ceno|ceniamo|pranzo|mangio|mangiamo|vado a (?:letto|dormire))\b|\b(?:(?:a|per) che ora|quando|che ora|what time|when)\b[^.?!\n]{0,40}\b(?:devo|dovrei|dovremmo|dobbiamo|mi conviene|conviene|e meglio|sarebbe meglio|mi consigli\w*|e giusto|e consigliabile|si dovrebbe|bisogna|fa bene|mi|ci|should (?:i|we)|do i need to)\b[^.?!\n]{0,30}\b"
                                r"(?:svegli\w*|alz\w+|uscir\w*|esco|(?:andare|vado|mettermi|metterlo|metterla) a (?:letto|dormire|nanna)|dormir\w*|addorment\w+|cen(?:are|o)|pranz(?:are|o)|mangiare|mangio|colazione|merenda|allenar\w+|alleno|correre|studiar\w+|inforn\w+|mett\w+ (?:[^\W\d_]{2,14} ){0,3}(?:in forno|la sveglia|sul fuoco)|cucinare|annaffiare|innaffiare|wake|get up|leave home|go to (?:bed|sleep)|eat|set (?:my|the) alarm)\b", _I)
_UN_CONSIGLIO = re.compile(r"\b(?:e|sarebbe) (?:il |l'|la )?(?:piu )?(?:meglio|giusto|consigliabile|ideale|opportuno|sano|momento|ora|periodo) ?(?:migliore|giust[oa]|ideale)?\b|\b(?:conviene|converrebbe|si dovrebbe|dovrei|dovremmo|mi consigli\w*|si consiglia|fa (?:bene|male)|best (?:time|month|period)|should (?:i|we|one))\b", _I)
_CHE_ORA_E = re.compile(r"\b(?:orari[oi]?|che or[ae]|hours|cors[oi]|lezion\w+)\b", _I)


def _un_consiglio(chiesto: str) -> bool:
    """Quello che chiede non sta scritto da nessuna parte: lo decide Jack con lui. Un treno, un film o un bando si', anche se chiede «quando conviene»."""
    return bool(_E_LA_SUA_GIORNATA.search(chiesto)) or bool(_UN_CONSIGLIO.search(chiesto)) and not (_SI_LEGGONO.search(_CHE_ORA_E.sub(" ", chiesto)) or _UN_BANDO.search(chiesto))


def _li_fa_jack(chiesto: str) -> bool:
    return bool(_LI_FA_JACK.search(chiesto)) or bool(_ALLENAMENTI.search(chiesto)) and not _CHIEDE_L_ORA.search(chiesto)


def _chiesto(stato: dict) -> str:
    """Quello che vuole sapere, con la richiesta di prima se questa la continua: «e domani?» dopo «che film danno stasera a Pescara?»."""
    seguito = " ".join(mai_cercato._richieste(stato)) if stato.get("letto_web") else ""
    return lo_fa_jack._liscio(f"{estranei.chiesto(stato)}\n{_dopo(stato)}\n{seguito}")


def _non_letti(stato: dict, risposta: str, detti, dubbie: bool = False) -> set[Ora]:
    letti = _letti(stato)
    if (mai := {ora for ora in detti if not letti & set(ora)}) and (mai := {ora for ora in mai if not _attaccati(stato) & set(ora)} - _di_adesso(risposta, dubbie)):
        mai -= _calcolati(stato, risposta, mai, letti, dubbie)
    return mai


def mai_lette(stato: dict, risposta: str) -> set[int]:
    """I minuti del giorno degli orari della risposta che nessuna pagina dice. Lo usa programma_film.py."""
    dubbie = _in_dubbio(stato, risposta)
    return {x for ora in _non_letti(stato, risposta, _detti(risposta, False, dubbie), dubbie) for x in ora}


_PROPONE = re.compile(r"\b(?:es\.|(?:ad|per) esempio|tipo|se (?:vuoi|preferisci|ti va)|vuoi|preferisci|ti (?:va|andrebbe|interessa)|posso|potrei|provo a|if you (?:want|like|prefer)|would you|do you want|shall i|e\.g|for (?:example|instance)|"
                      r"si (?:quieres|prefieres)|por (?:ejemplo|exemplo)|quieres|puedo|si tu (?:veux|preferes)|veux-tu|par exemple|zum beispiel|z\. ?b|wenn du|mochtest du|soll ich|se (?:quiser|preferir)|queres|posso)", _I)
_DI_QUALCOSA = re.compile(r"\b(?:del|dell[ae]?|dello|dal|dall[ae]?|the|of|de|del|des|von|um|do|das)\W{0,3}(?:ore\W{1,2})?$", _I)


def _propone(testo: str, da: int) -> bool:
    """«Se vuoi, provo a prenotare per stasera alle 20:00», «dimmi la data (es. 14 febbraio)»: lo propone lui. «Vuoi il treno delle 8:10?» invece doveva averlo letto."""
    prima = re.split(r"(?<=[.!?])\s+(?=[^\W\d_])", testo[max(0, da - 160, testo.rfind("\n", 0, da) + 1):da])[-1]
    return bool(_PROPONE.search(lo_fa_jack._liscio(prima))) and not _DI_QUALCOSA.search(prima)


def _a_occhio(testo: str, ora: Ora, dubbie: bool = False) -> bool:
    """«Di solito apre alle 9:00»: ogni volta che lo dice, dice anche che non e' sicuro; o lo propone."""
    dove = [(da, a) for da, a, o, _c in _ore(testo, True, dubbie) if o == ora]
    return bool(dove) and all(_A_OCCHIO.search(lo_fa_jack._liscio(testo[max(0, da - 60, testo.rfind("\n", 0, da) + 1):a + 12])) or _propone(testo, da) for da, a in dove)


def inventati(stato: dict, risposta, senza_niente: bool = False) -> list[str]:
    """Gli orari della risposta che non stanno scritti da nessuna parte. [] = vanno bene, o qui non si puo' dire: uno solo puo' essere un conto («parte alle 8:10 e ci mette due ore»), se non e' proprio quello che ha chiesto."""
    if not isinstance(risposta, str) or stato.get("vocale") or not (senza_niente or (stato.get("browser_dove") or stato.get("pagine_viste")) and stato.get("letti_pc") or stato.get("letto_web") or _dopo(stato)):
        return []
    chiesto = _chiesto(stato)
    if not _SI_LEGGONO.search(chiesto) or _li_fa_jack(chiesto) or _un_consiglio(chiesto):
        return []
    dubbie = _in_dubbio(stato, risposta)
    detti = _detti(risposta, False, dubbie)
    mai = _non_letti(stato, risposta, detti, dubbie) if len(detti) >= 2 else set()
    if len(mai) >= 4 or len(mai) >= 2 and len(mai) * 2 > len(detti):
        return [com_e for ora, com_e in detti.items() if ora in mai]
    if _UN_CONTO_SUO.search(chiesto) or not 1 <= len(detti := _detti(risposta, True, dubbie)) <= 4:   # in un elenco lungo uno solo diverso puo' essere un conto; in due righe e' la risposta
        return []
    mai, testo = _non_letti(stato, risposta, detti, dubbie), _senza_riquadri(risposta)
    return [com_e for ora, com_e in detti.items() if ora in mai and not _a_occhio(testo, ora, dubbie)]


def da_un_conto(stato: dict, risposta) -> bool:
    """Tutti gli orari mai letti della risposta vengono da un conto su quelli letti. Lo usa quando_detto.py, che guarda la prima riga."""
    if not isinstance(risposta, str) or not _testi(stato) or not (detti := _detti(risposta, False, dubbie := _in_dubbio(stato, risposta))):
        return False
    letti, adesso = _letti(stato) | _attaccati(stato), _di_adesso(risposta, dubbie)
    mai = {o for o in detti if not letti & set(o) and o not in adesso}
    return bool(mai) and mai <= _calcolati(stato, risposta, mai, letti, dubbie)


_IL_CAPO = re.compile(r"\s*(?:(?:[-*•·–]|\d{1,2}[.)]|#{1,4}|>)\s+)?")
_UNA_VOCE = re.compile(r"^\s*(?:[-*•·–|]|\d{1,2}[.)]\s|#{1,4}\s)")
_UN_CINEMA = re.compile(r"\b(?:cinema|cine|multisala|multiplex|uci|the space|sala|sale|teatro)\b", _I)
_FRA_VIRGOLETTE = re.compile(r"\*\*[^*\n]{1,120}\*\*|«[^»\n]{1,120}»|“[^”\n]{1,120}”|\"[^\"\n]{1,120}\"|(?<![\w*])\*[^*\n]{1,120}\*(?![\w*])|(?<!\w)_[^_\n]{1,120}_(?!\w)")


def _citta(stato: dict, risposta: str) -> str:
    """L'unica citta' di cui si parla: quella che ha detto l'utente, se no quella della risposta. "" = nessuna, o piu' d'una."""
    # Nella risposta conta la citta' dei cinema, non quella di un titolo: con «Napoli - New York» in programma si finiva nei cinema di Napoli (28/12/2026).
    detta = _FRA_VIRGOLETTE.sub(lambda m: m[0] if _UN_CINEMA.search(m[0]) else " ", "\n".join(r for r in risposta[:4000].split("\n") if not _UNA_VOCE.match(r) or _UN_CINEMA.search(r)))
    for testo in (estranei.intera(stato), detta):
        dette = {z.split("/")[1]: w for w in re.findall(r"[^\W\d_]{4,}(?:\s(?:Emilia|Calabria))?", testo) if w[:1].isupper() and (z := cerca_bene._zona(w))}
        if dette:
            return next(iter(dette.values())) if len(dette) == 1 else ""
    return ""


def _dove_ci_sono(stato: dict, risposta: str) -> str:
    """La strada per leggerli davvero, pronta da fare."""
    chiesto = lo_fa_jack._liscio(estranei.chiesto(stato))
    if "pc_browser_apri" not in str(stato.get("nomi_attivi") or ""):
        return "Leggili dove stanno scritti: apri il risultato giusto con leggi_pagina_web, o cerca ancora con parole piu' precise (ricerca_web)."
    if re.search(r"\b(?:film|cinema|movies?|showtimes?)\b", chiesto) and (citta := _citta(stato, risposta)) and (url := cerca_bene.da_dove(f"che film danno stasera a {citta}")) and \
            not any("mymovies.it" in str(x) for x in (*(stato.get("diretti") or ()), *(stato.get("browser_dove") or {}).values())):
        stato["dritto_pronto"] = url
        return f"I cinema di {citta}, con gli orari di ogni film, sono tutti in una pagina: {lo_fa_jack._da_fare(stato, 'pc_browser_apri', {'url': url, 'spiegazione': 'Leggo gli orari di oggi'})}."
    if mano := lo_fa_jack._davanti(stato)[0]:
        from . import cerco_ancora, pagina_del_dato   # qui: si appoggiano a tante altre
        chiuse = pagina_del_dato._chiuse(stato)[1]
        if chiuse and (nome := pagina_del_dato._quale(stato, "", chiuse, [d for d in cerco_ancora._DATI if d.parola == "orari"])):   # «Visita», «Orari e tariffe»: si sa quale, e la apre l'app (30/12/2026)
            return f"Leggili dove stanno, nella pagina «{re.sub('[«»]', '', nome)}»: {lo_fa_jack._da_fare(stato, 'pc_browser_clicca', {'mano': mano, 'nome': nome})}."
        return f"Leggili dove stanno: apri la voce giusta nella pagina che hai davanti (pc_browser_clicca, mano {mano}, poi pc_browser_leggi), o cerca la stessa cosa in un altro sito."
    if (r := dove_eravamo._prima(stato)) and r["pagina"] and _dopo(stato):
        return f"Rileggili dove li avevi letti prima: {lo_fa_jack._da_fare(stato, 'pc_browser_apri', {'url': r['aperto'] or r['pagina'][1], 'spiegazione': 'Riapro i risultati'})}."
    return "Leggili dove stanno scritti: apri la pagina giusta con pc_browser_apri, poi pc_browser_leggi."


_PARLA_DI_ORARI = re.compile(r"\b(?:orari\w*|apert\w+|apr[eo]\w*|chiu[sd]\w+|lun\w*|mar(?:tedi)?|mer\w*|gio\w*|ven\w*|sab\w*|dom\w*|feriali|festivi|hours|open\w*|closed?|mon\w*|tue\w*|wed\w*|thu\w*|fri\w*|sat\w*|sun\w*|offnungszeit\w*|horaires?|horarios?)\b", _I)
_UNA_FASCIA = re.compile(r"(?<![\d.,:/€])(?:[01]?\d|2[0-4])(?:[:.,][0-5]\d)?\s?(?:[-–—/]|alle|to|bis)\s?(?:[01]?\d|2[0-4])(?:[:.,][0-5]\d)?(?![\d:/]|\s?(?:€|euro|ann[io]\b))", _I)   # «lun 9-14»


def _quelli_letti(stato: dict, quanti: int = 5, solo_i_suoi: bool = False) -> str:
    """Le righe con un orario che ha davvero davanti: chi si e' sbagliato li ritrova subito. «solo_i_suoi»: quelle che parlano della cosa chiesta, da far vedere all'utente."""
    righe, parole = [], {p for p in re.findall(r"[^\W\d_]{4,}", _chiesto(stato)) if p not in _SOLO_IL_GIORNO and not _PARLA_DI_ORARI.fullmatch(p) and p not in ("sono", "quando", "quale", "dimmi", "sapere")}
    for t in reversed(_testi(stato)[-6:]):
        sua = not solo_i_suoi or any(p in lo_fa_jack._liscio(t[:60_000]) for p in parole)
        for r in t[:60_000].split("\n") if sua else ():
            if len(r) >= 1500 or not re.search(r"[^\W\d_]{3}", r) or not (quando_detto.LETTA.search(r[:400]) or quando_detto.ore(r[:400]) or _PARLA_DI_ORARI.search(lo_fa_jack._liscio(r[:400])) and _UNA_FASCIA.search(r[:400])):
                continue
            if solo_i_suoi and not _PARLA_DI_ORARI.search(piatta := lo_fa_jack._liscio(r[:400])) and not any(p in piatta for p in parole):
                continue
            righe.append(re.sub(r"[«»]", "", re.sub(r"^\s*[-·•*]\s*|\s*\(?https?://\S+", "", " ".join(r.split()))).strip()[:160])
    return ", ".join(f"«{r}»" for r in list(dict.fromkeys(x for x in righe if x))[:quanti])


# ------------------------------------------------------------------ le date

# «Quando scade il bando affitti di Lecce?» → «il 31 gennaio 2027», e in quello che aveva trovato non c'era: in chat le date non le guardava nessuno (30/12/2026). Sul PC ci pensa fine_lavoro.py, con quando_detto.py.
_UN_BANDO = re.compile(r"\b(?:band[oi]|concors[oi]|iscrizion[ei]|domand[ae] di|scadenz[ae]|sald[oi]|sagr[ae]|fier[ae]|mercatin[oi]|event[oi]|festival|grants?|sales|events?|deadlines?)\b", _I)
_FINISCE_IL = re.compile(r"\b(?:scad\w+|entro|fino a\w*|termin\w+|chiu[ds]\w+|deadline|until|by|expir\w+|closes?|due|frist|bis|jusqu\w*|hasta|venc\w+|prazo|ate)\b", _I)
_DA_UN_CONTO = re.compile(r"\b(?:entro|dopo|passat[ie]|fra|tra|within|after|in|nach|dans|apres|dentro de|en)\s(?:[^\W\d_]{1,12}\s){0,2}(?:\d{1,3}|un[oa]?|due|tre|quattro|sei|dieci|trenta|sessanta|novanta|two|three)\s?(?:giorn[oi]|mes[ei]|settiman[ae]|ann[oi]|days?|weeks?|months?|years?|tagen?|wochen?|monaten?|jours?|mois|dias?|semanas?|meses)\b|"
                          r"\b\d{1,3}\s?(?:giorn[oi]|mes[ei]|settiman[ae]|ann[oi]|days?|weeks?|months?|years?)\s(?:dopo|dal\w*|prima|da|after|before|from|later)\b", _I)
_LE_FESTE = re.compile(r"\b(?:natale|vigilia|santo stefano|capodanno|san silvestro|epifania|befana|pasqu\w+|carnevale|ferragosto|ognissanti|immacolata|san valentino|festa (?:della|del|dei)|halloween|solstizi\w*|equinozi\w*|christmas|new year\w*|easter|valentine\w*)\b", _I)
_QUALE_DELLE = r"\b(?P<quale>prim|first|erst|premier|second|deuxieme|zweit|segund|terz|third|dritt|troisieme|tercer|quart|fourth|viert|quatrieme|cuart|ultim|last|letzt|dernier|ogni|tutt|every|jed|chaque|cada|tous)\w{0,6}\W{1,3}(?:[^\W\d_]{1,12}\W{1,3}){0,2}"
_LA_NUMERO = {"prim": 1, "firs": 1, "erst": 1, "prem": 1, "seco": 2, "deux": 2, "zwei": 2, "segu": 2, "terz": 3, "thir": 3, "drit": 3, "troi": 3, "terc": 3, "quar": 4, "four": 4, "vier": 4, "quat": 4, "cuar": 4, "ulti": -1, "last": -1, "letz": -1, "dern": -1}   # le altre: tutte


_che_mese = functools.lru_cache(maxsize=20_000)(date_campo._che_mese)
_NUMERO_O_PAROLA = re.compile(r"\d+|[^\W\d_]{3,}")
_IN_CIFRE = re.compile(r"(?<!\d)(\d{1,2})\s?[/.\-]\s?(\d{1,2})(?!\d)")


def _giorni_scritti(piani: list[str]) -> set[tuple[int, int]]:
    """I giorni (mese, giorno) scritti in quei testi, in un modo qualunque: «31 gennaio», «31/01», «2027-01-31», «January 31», «dal 10 al 31 gennaio». Largo apposta: nel dubbio l'aveva letto."""
    fuori: set[tuple[int, int]] = set()
    for t in piani:
        for m in _IN_CIFRE.finditer(t):
            fuori |= {(int(m[1]), int(m[2])), (int(m[2]), int(m[1]))}
        pezzi = [(m.start(), m[0]) for m in _NUMERO_O_PAROLA.finditer(t)]
        for i, (dove, parola) in enumerate(pezzi):
            if parola[0].isdigit() or not (mese := _che_mese(parola)):
                continue
            for passo in (-1, 1):
                k = i + passo
                while 0 <= k < len(pezzi) and abs(pezzi[k][0] - dove) <= 30:
                    if len(pezzi[k][1]) <= 2 and pezzi[k][1].isdigit():
                        fuori.add((mese, int(pezzi[k][1])))
                    k += passo
    return fuori


def _dal_giorno_della_settimana(mese: int, giorno: int, piani: list[str], prima: str) -> bool:
    """«Domenica 3 gennaio», e nella pagina c'e' «la prima domenica del mese», «tutte le domeniche», o «domenica» e basta per una cosa di questa settimana. prima: quello che nella risposta sta davanti alla data."""
    oggi = cerca_bene.oggi_da_lui()
    for anno in (oggi.year, oggi.year + 1):
        try:
            d = datetime.date(anno, mese, giorno)
        except ValueError:
            continue
        nome = rf"(?:{date_campo._SETTIMANA[d.weekday()]})"
        if d < oggi:
            continue
        detto = bool(re.search(rf"\b{nome}", date_campo._piano(prima)))
        if (d - oggi).days <= 7 and any(re.search(rf"\b{nome}", t) for t in piani):
            return True
        quante = (d.day - 1) // 7 + 1
        for m in (m for t in piani for m in itertools.islice(re.finditer(_QUALE_DELLE + nome, t), 40)):
            n = next((_LA_NUMERO[p[:4]] for p in reversed(m[0].split()[:-1]) if p[:4] in _LA_NUMERO), 0)   # «ogni prima domenica»: conta «prima»
            if n in (quante, 0 if detto else quante, -1 if (d + datetime.timedelta(7)).month != d.month else quante):
                return True
    return False


def date_inventate(stato: dict, risposta, senza_niente: bool = False) -> list[str]:
    """I giorni della risposta che non stanno scritti da nessuna parte, per chi chiede «quando scade?» o «che concerti ci sono?». [] = vanno bene, o qui non si puo' dire.
    senza_niente: anche se non ha ancora letto niente (mai_cercato._a_mente): li' un giorno di tanti anni fa e' storia, e si sa."""
    if not isinstance(risposta, str) or stato.get("vocale") or stato.get("sul_pc") or not (senza_niente or stato.get("letto_web") or stato.get("a_mente")) or any(stato.get(k) for k in ("con_allegati", "con_foto", "privata")):
        return []
    chiesto = _chiesto(stato)
    chiede = "data" in quando_detto.vuole(chiesto)
    if _li_fa_jack(chiesto) or _un_consiglio(chiesto) or not (chiede or _SI_LEGGONO.search(chiesto) or _UN_BANDO.search(chiesto)):
        return []
    testo = _senza_riquadri(risposta)
    dette = dict(itertools.islice(quando_detto.giorni(testo).items(), 40))
    if not dette:
        return []
    oggi = cerca_bene.oggi_da_lui()
    vicini = {(d.month, d.day) for d in (oggi + datetime.timedelta(n) for n in (-1, 0, 1))}
    if sum(len(t) for t in _testi(stato)) > 1_000_000:   # come prezzi_letti.py: oltre non si guarda, e non si dice niente
        return []
    piani = [date_campo._piano(str(t)[:200_000]) for t in (*_testi(stato), estranei.intera(stato), *(t for _chi, t in stato.get("detti_prima") or ())) if t]
    scritti = _giorni_scritti(piani)

    def va_bene(k: tuple[int, int]) -> bool:
        if k in vicini or k in scritti:
            return True
        for m in itertools.islice(re.finditer(re.escape(dette[k]).replace(r"\ ", r"\s+"), testo), 6):
            frase = lo_fa_jack._liscio(testo[max(0, testo.rfind("\n", 0, m.start()) + 1, m.start() - 160):m.end() + 60].split("\n")[0])
            if _A_OCCHIO.search(frase[:len(frase) - 40]) or _DA_UN_CONTO.search(frase) or _LE_FESTE.search(frase) or _propone(testo, m.start()):
                return True
        if senza_niente and (g := date_campo._giorni(dette[k], None)) and g[0][0] and g[0][0] < oggi.year:
            return True
        i = testo.find(dette[k])
        return _dal_giorno_della_settimana(*k, piani, testo[max(0, i - 18):i] if i >= 0 else "")
    mai = {k for k in dette if not va_bene(k)}
    if not mai:
        return []
    if len(mai) >= 2 and len(mai) * 2 > len(dette):
        return [v for k, v in dette.items() if k in mai]
    if not chiede:
        return []
    prima = quando_detto._in_testa(testo, quando_detto.giorni)   # la riga che l'utente legge come risposta
    if prima and all(k in mai for k in prima):
        return list(prima.values())
    riga = next((r for r in testo.splitlines() if quando_detto.giorni(r)), "")   # «pubblicato il 1° dicembre, scade il 31 gennaio»: la prima l'aveva letta, la seconda no
    return [v for k, v in prima.items() if k in mai and _FINISCE_IL.search(lo_fa_jack._liscio(riga[max(0, riga.find(v) - 30):max(0, riga.find(v))]))] if _FINISCE_IL.search(chiesto) else []


def _date_da_rileggere(stato: dict, risposta) -> str:
    if stato.get("date_rimandate") or stato.get("schermo_fermato") or not (fuori := date_inventate(stato, risposta)):
        return ""
    stato["date_rimandate"] = 1
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono date che non stanno scritte in niente di quello che hai letto: {', '.join(f'«{x}»' for x in fuori[:8])}{' e altre' if len(fuori) > 8 else ''}. "
            f"Una data inventata fa perdere una scadenza, o fa partire per niente: non si scrive mai. {_dove_ci_sono(stato, risposta)} Poi ridai la risposta per intero, con le date che leggi davvero; quelle che non trovi lasciale fuori, e di' che non ci sono scritte.")


def _date_dubbie(stato: dict, risposta):
    """L'ha ridetta, e non l'ha letta: l'utente lo sa. La stessa frase di fine_lavoro.la_verita, che e' gia' in tutte le lingue."""
    if not (fuori := date_inventate(stato, risposta)):
        return risposta
    from . import come_lo_voleva   # solo qui
    return come_lo_voleva.sopra_la_domanda(risposta, "Attenzione: «{}» non l'ho visto scritto in quello che ho letto. Controlla che sia giusto.".format("», «".join(fuori[:5])))


def manca(stato: dict, risposta) -> str:
    """Prima che la risposta arrivi all'utente: la nota per leggerli davvero, "" se va bene cosi'."""
    if stato.get("orari_rimandati", 0) >= VOLTE or stato.get("schermo_fermato") or not (fuori := inventati(stato, risposta)):
        return _date_da_rileggere(stato, risposta)
    from . import in_che_citta   # solo qui: si appoggia a questo
    if in_che_citta.manca_solo_quella(stato, risposta) and not in_che_citta.casa_sua(stato):   # «AL CINEMA (ore 21:00)», e la citta' non l'ha detta: quegli orari non li puo' trovare. Li toglie l'app, e la chiede (30/12/2026)
        return ""
    stato["orari_rimandati"] = stato.get("orari_rimandati", 0) + 1
    if fai := lo_fa_jack.leggila(stato, f"gli orari {', '.join(f'«{x}»' for x in fuori[:8])}"):   # la sede l'ha aperta, e ha risposto senza leggerla (30/12/2026)
        return f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono orari che non hai letto: {', '.join(f'«{x}»' for x in fuori[:8])}. La pagina che hai davanti non l'hai letta tutta: leggila adesso, {fai}. Poi ridai la risposta con gli orari scritti li'."
    return (f"(Controllo automatico di Jack, non dell'utente) Nella risposta ci sono orari che non stanno scritti in niente di quello che hai letto: {', '.join(f'«{x}»' for x in fuori[:8])}{' e altri' if len(fuori) > 8 else ''}. "
            f"Un orario inventato fa trovare chiuso, o fa perdere il film: non si scrive mai. {f'Quelli che hai letto stanno qui: {letti}. ' if not stato.get('browser_dove') and (letti := _quelli_letti(stato)) else ''}{_dove_ci_sono(stato, risposta)} Poi ridai la risposta per intero, con gli orari che leggi davvero; quelli che non trovi lasciali fuori, e di' che non ci sono scritti.")


# Le stesse parole sono in note_tradotte.py, per chi non scrive in italiano.
ALCUNI = "Alcuni orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso."
NESSUNO = "Gli orari non li ho trovati scritti nelle pagine che ho letto, quindi non te li do a caso."
QUESTI = "Gli orari che ho letto sono questi: {}."


# Dove finisce una frase col suo orario: senza, non dice niente. «Il museo apre», «il primo spettacolo comincia». «Domani danno Il faro» si'.
_FINISCE_NEL_VUOTO = re.compile(r"\b(?:apr[eio]\w*|apert\w+|chiu[ds]\w+|cominc\w+|inizi\w+|finisc\w+|termin\w+|part(?:e|ono|i|ite|iamo|ira|iranno|iva)|partenz\w+|arriv\w+|fino|verso|orari\w*|ora|ore|dalle|alle|sono|sara|saranno|e|c'e|ci sono|entrare|ingress\w+|entrat\w+|"
                                r"is|are|it's|opens?|opened|closes?|closed|starts?|begins?|ends?|leaves?|arrives?|departs?|hours|times?|at|from|until|"
                                r"ist|sind|hat|offnet|offnen|geoffnet|schliess\w+|geschlossen|beginnt|endet|fahrt|kommt|est|sont|ouvr\w+|ouvert\w*|ferm\w+|commence\w*|part|arrive\w*|abre\w*|abiert\w+|cierra\w*|cerrad\w+|empieza\w*|sale|llega|es|son|fecha\w*|abert\w+|comeca\w*|chega\w*|sao)\W*$", _I)
_DOVE_ERA, _SOLO_A_QUELL_ORA = "\ue000", "\ue001"   # il posto da cui se n'e' andato un orario; e «gratis dopo le 18:00», che senza l'orario diventa falso
_DOPO_O_PRIMA = re.compile(r"(?<![^\s(«\"*–—,;:-])(?:(?:solo|soltanto|only)\s)?(?:dopo|prima del|prima|entro|oltre|passate|after|before|past|by|nach|vor|apres|après|avant|despu[eé]s de|antes de|depois d|antes d)\s?(?:(?:le|l['’]|la|las|les|as|às|the)\s?)?(?:ore\s)?$", _I)
_VALE_A_QUELL_ORA = re.compile(r"\b(?:gratuit\w*|gratis|scont\w+|ridott\w+|vietat\w+|proibit\w+|consentit\w+|permess\w+|ammess\w+|possibile|attiv[aoie]|disponibil[ei]|valid[aoie]|previst\w+|programmat\w+|fissat\w+|obbligatori\w+|garantit\w+|a pagamento|"
                               r"free|discount\w*|reduced|half price|forbidden|allowed|permitted|available|valid|active|scheduled|required|kostenlos|kostenfrei|verboten|erlaubt|moglich|verfugbar|gultig|gratuite?s?|interdite?s?|autorisee?s?|possible|disponibles?|valable|prohibid\w+|permitid\w+|proibid\w+|disponivel)\b", _I)
# Le paroline che vanno via insieme all'orario: «fino alle 18:00», «from 9 to 5», «um 18 Uhr», «alle 9 di sera».
_DAVANTI_ALL_ORA = re.compile(r"(?:(?<![^\s(«\"*–—,;:-])(?:a partire|solo|solamente|soltanto|verso|circa|intorno|attorno|fino|sino|dalle|alle|delle|dall['’]|all['’]|per|tra|fra|le|ore|orario|da|a|h|from|until|till|to|at|by|between|around|about|only|von|ab|um|bis|gegen|zwischen|ca\.|de|des|dès|du|à|au|vers|"
                              r"jusqu['’]à|entre|partir|desde|hasta|las|la|às|as|das|até)\s{0,2}|(?<=['’])à\s)$", _I)
_DOPO_L_ORA = re.compile(r"\s?(?:[ap]\.?\s?m\b\.?|uhr\b|heures?\b|horas?\b|hrs?\b|h\b|in punto\b|precise\b|o['’]clock\b|sharp\b|circa\b|(?:di|del|della|in the|at|du|de la|da)\s(?:mattin[ao]|pomeriggio|sera|notte|morning|afternoon|evening|night|matin|soir|ma[ñn]ana|tarde|noche|manh[ãa]|noite)\b)", _I)
_PUNTO_DI_AM = re.compile(r"[ap]\.\s?m$", _I)
_CONTINUA = re.compile(r"\.(?=\**(?:[,;:)]|\s+(?:[a-z(–—-]|(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)[a-z]{0,6}\b)))")
_FINO_A = re.compile(r"\s{0,9}(?:[-–—→/]|->|alle|a|to|bis|until|fino alle|à|a las|às|e le|and)\s{0,9}", _I)   # «9:00–14:00»: se uno dei due non l'ha letto, meta' orario non serve a niente
_FRA_LE_ORE = re.compile(r"\s*(?:[,;/·•|&+]\s*)?(?:\b(?:e|ed|o|oppure|and|or|und|oder|et|ou|y)\b\s*)?(?:poi\s*)?", _I)
_UNA_CONGIUNZIONE = re.compile(r"^\W*(?:e|ed|ma|poi|mentre|and|but|then|while|und|aber|dann|et|mais|puis|y|pero|mas)\s+", _I)
_I_PEZZI = re.compile(r"([,;:]\s+|\s[–—-]\s|\s+(?=(?:e|ed|ma|poi|mentre|and|but|then|while|und|aber|et|mais|puis|y|pero|mas)\s))")
# Un pezzo che da solo non sta in piedi: «dal lunedì al sabato», «con una pausa», «from Monday to Friday».
_DA_SOLO_NO = re.compile(r"^\W*(?:secondo|come (?:scri|dic|indic|riport|si legge|da |sul |nel )\w*|stando|according|as (?:stated|written|shown|per)|laut|selon|segun|segundo|con|per|dal|dalla|dalle|dallo|dai|da|nel|nella|nei|negli|in|di|del|della|dei|a|al|alla|alle|ai|agli|tranne|escluso|esclus[ai]|compres[oaie]|ma solo|anche|quindi|percio|cosi|perche|poiche|siccome|dato che|visto che|because|since|so|weil|denn|also|parce|car|donc|porque|asi que|entao|with|from|on|for|except|including|every|mit|fur|von|vom|am|an|ausser|taglich|avec|pour|du|de|sauf|tous|para|desde|excepto|todos)\b", _I)
# «Il museo [apre alle 9:00] e costa 14 €»: il soggetto passa a chi viene dopo, se comincia col verbo. «It [opens at 9:00] and tickets cost €14»: li' ce n'e' gia' un altro.
_COL_VERBO = re.compile(r"^\W*(?:cost\w+|dur[ae]\w*|chiu[ds]\w*|apr[eio]\w*|e|sono|sara\w*|ha|hanno|arriv\w+|part(?:e|ono|ira)|finisc\w+|cominc\w+|inizi\w+|termin\w+|viene|vengono|rest(?:a|ano)|riman\w+|dista\w*|offr\w+|preved\w+|comprend\w+|includ\w+|accett\w+|gioca\w*|va|vanno|torna\w*|ferma\w*|cambia\w*|passa\w*|"
                        r"costs?|closes?|opens?|is|are|has|have|lasts?|ends?|starts?|runs?|offers?|includes?|takes?|arrives?|leaves?|departs?|stops?|plays?|kostet|kosten|schliess\w+|offnet|ist|sind|hat|haben|dauert|endet|beginnt|kommt|fahrt|coute\w*|ferme\w*|ouvre\w*|est|sont|a|ont|dure|finit|commence|arrive|part|"
                        r"cuesta\w*|cierra\w*|abre\w*|es|son|tiene\w*|dura|termina|empieza|llega|sale|custa\w*|fecha\w*|sao|tem|comeca|chega|sai)\b(?!['’])", _I)
# «Chiude alle 20:15. Fai in tempo.»: tolto l'orario, non c'e' piu' niente da cui dirlo.
_NE_VIENE_CHE = re.compile(r"^\W*(?:(?:quindi|percio|cosi|dunque|allora|ma|e|so|then|also|donc)\W+)?(?:(?:fai|fate|sei|siete|sarai|dovresti farcela|ce la fai)\b[^.!?]{0,30}\b(?:in tempo|tardi|presto)|ce la fai|(?:hai|avete|ti restano|mancano|manca|you(?: still)? have|du hast|il te reste|te quedan)\b[^.!?]{0,24}\b(?:or[ae]|minut\w+|tempo|hours?|minutes?|time|stunden?|minuten|heures?|horas?|minutos?)\b|"
                           r"(?:sbrigati|affrettati|muoviti|hurry|you(?:'ll| will)? (?:make it|be (?:in time|late))|beeil dich|depeche)\b)[^.!?]{0,60}[.!?]*\W*$", _I)
_DUE_CON_LA_BARRA = re.compile(r"(?<![\d€$£.,:/])([01]?\d|2[0-4])[:.]([0-5]\d)\s?/\s?([01]?\d|2[0-4])[:.]([0-5]\d)(?!\d|[.,:/]\d|\s?(?:€|euro\b|eur\b|\$|£))")   # «8.30/13.00», copiato com'e' scritto nella pagina
_E_APERTO = re.compile(r"\b(?:apert\w+|apr[eio]\w*|chius\w+|chiud\w+|open\w*|clos\w+|geoffnet|offnet|geschlossen|ouvert\w*|ouvre|ferme\w*|abiert\w+|abre\w*|cerrad\w+|cierra\w*|abert\w+|fechad\w+)\b", _I)
_I_GIORNI = re.compile(r"\b(?:lun\w*|mar(?:tedi)?|mer\w*|gio(?:vedi)?|ven(?:erdi)?|sab\w*|dom\w*|giorn[oi]|oggi|domani|feriali|festivi|monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekdays?|weekends?|daily|every day|today|tomorrow|montags?|dienstags?|mittwochs?|donnerstags?|freitags?|samstags?|sonntags?|taglich|heute|"
                       r"lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|jours?|lunes|martes|miercoles|jueves|viernes|sabado|domingo|dias?|segunda|terca|quarta|quinta|sexta)\b", _I)

_SOLO_UN_GIORNO = re.compile(rf"(?:e|ed|and|und|et|y)?\s?(?:(?:il|la|le|di|on|am|den|the|el|los) ?)?{_I_GIORNI.pattern}", _I)
_FINISCE_COL_GIORNO = re.compile(rf"{_I_GIORNI.pattern}\W*$", _I)


def _dice_qualcosa(pezzo: str) -> bool:
    """Quello che resta di un pezzo di frase dopo aver tolto l'orario serve ancora a qualcosa: «La classica per bambini è il lunedì» si', «Il museo apre» e «dal lunedì al sabato» no."""
    if _SOLO_A_QUELL_ORA in pezzo:
        return False
    piatto = lo_fa_jack._liscio(pezzo.replace(_DOVE_ERA, " ")).strip()
    parole = re.findall(r"[^\W_]+", piatto)
    if any(p.isdigit() for p in parole):
        return True
    if _VALE_A_QUELL_ORA.search(piatto):   # «ingresso gratuito dalle 17:00»: senza l'orario e' un'altra cosa
        return False
    giorni = bool(_I_GIORNI.search(piatto))
    if giorni and _E_APERTO.search(piatto) and len(parole) >= 2 and not _DA_SOLO_NO.match(piatto):   # «è aperto dal lunedì al venerdì», «lunedì chiuso»
        return not (_FINISCE_NEL_VUOTO.search(piatto) and _DOVE_ERA in pezzo and not _I_GIORNI.search(_dopo_il_verbo(piatto)))
    if not set(parole) - _SOLO_IL_GIORNO - _NON_DICONO:
        return False
    if _DOVE_ERA in pezzo and not re.search(rf"{_DOVE_ERA}\W*[^\W\d_]{{3}}", pezzo) and _FINISCE_NEL_VUOTO.search(piatto):
        return False
    return sum(len(p) > 1 for p in parole) >= 3 or giorni or not pezzo.replace(_DOVE_ERA, " ").strip()[:1].isalnum()


def _dopo_il_verbo(piatto: str) -> str:
    """«domenica apre» → "", «apre la domenica» → «la domenica»: solo il secondo dice qualcosa."""
    return piatto[max((m.end() for m in _E_APERTO.finditer(piatto)), default=0):]


def _senza_le_ore(testo: str, ore: list[tuple[int, int, Ora, str]], falsi: set) -> str:
    """Il testo senza gli orari falsi, con _DOVE_ERA al posto di quelli che non hanno lasciato niente. «Alle 10:00, 11:10 e 12:00», e le 11:10 no: «alle 10:00 e 12:00»."""
    voci: list[list] = []   # (da, a, falso), una fascia «9:00–13:00» e' una voce sola
    for m in sorted(ore):
        da, a = m[0], m[1]
        while p := _DAVANTI_ALL_ORA.search(testo, max(0, da - 14), da):
            da = p.start()
        while d := _DOPO_L_ORA.match(testo, a):
            a = d.end()
        while testo[max(0, da - 2):da] == "**" == testo[a:a + 2]:   # «alle **18:00** (apre alle 10:00)»: restava «chiude alle (apre alle 10:00)» (30/12/2026)
            da, a = da - 2, a + 2
            while p := _DAVANTI_ALL_ORA.search(testo, max(0, da - 14), da):
                da = p.start()
        solo = False
        if p := _DOPO_O_PRIMA.search(testo, max(0, m[0] - 24), m[0]):
            da, solo = min(da, p.start()), True
        if _PUNTO_DI_AM.search(testo, da, a) and _CONTINUA.match(testo, a):   # «opens at 10 a.m. from Monday»: quel punto non chiude la frase
            a += 1
        if voci and _FINO_A.fullmatch(testo, voci[-1][1], m[0]) or voci and da <= voci[-1][1]:
            voci[-1] = [voci[-1][0], a, voci[-1][2] or m in falsi, voci[-1][3] or solo]
        else:
            voci.append([da, a, m in falsi, solo])
    fuori, fine, i = [], 0, 0
    while i < len(voci):
        k = i   # quelle in fila, una dopo l'altra: «10:00, 11:10 e 12:00»
        while k + 1 < len(voci) and _FRA_LE_ORE.fullmatch(testo, voci[k][1], voci[k + 1][0]):
            k += 1
        fila, tenute = voci[i:k + 1], [v for v in voci[i:k + 1] if not v[2]]
        fuori.append(testo[fine:fila[0][0]])
        if len(tenute) == len(fila):
            fuori.append(testo[fila[0][0]:fila[-1][1]])
        elif not tenute:
            fuori.append(_DOVE_ERA + (_SOLO_A_QUELL_ORA if any(v[3] for v in fila) else ""))
        else:
            capo = "" if tenute[0] is fila[0] else _solo_davanti(testo, fila[0], ore)
            ultimo = testo[fila[-2][1]:fila[-1][0]]
            for n, v in enumerate(tenute):
                pezzo = testo[v[0]:v[1]]
                fuori.append((capo if capo and pezzo[:1].isdigit() else "") + pezzo if not n else (ultimo if n == len(tenute) - 1 else testo[fila[fila.index(v) - 1][1]:v[0]]) + pezzo)
        fine, i = fila[-1][1], k + 1
    return "".join(fuori) + testo[fine:]


def _solo_davanti(testo: str, voce: list, ore: list) -> str:
    """«alle » di «alle 10:00»."""
    return testo[voce[0]:next((m[0] for m in sorted(ore) if m[0] >= voce[0]), voce[0])]


def _in_ordine(frase: str) -> str:
    frase = re.sub(r"\(\s*[,;:]?\s*\)|\*\*\s*\*\*", "", frase.replace(_SOLO_A_QUELL_ORA, "").replace(_DOVE_ERA, " "))
    frase = re.sub(r"[ \t]{2,}", " ", re.sub(r"\s+([,;:.!?)])", r"\1", re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", re.sub(r"[ \t]{2,}", " ", frase))))
    return frase if frase.count("**") % 2 == 0 else frase.replace("**", "")


def _una_frase(frase: str) -> str:
    """«Parte alle 8:10 e arriva \ue000.»: «Parte alle 8:10.» I pezzi che senza l'orario non dicono niente se ne vanno, gli altri restano. "" = non e' rimasto niente."""
    if _DOVE_ERA not in frase:
        return frase
    frase = re.sub(r"\s*\(([^()]{0,300})\)", lambda m: m[0] if _DOVE_ERA not in m[1] else f" ({x})" if (x := _una_frase(m[1]).strip(" .,;")) else "", frase)
    frase = _POI_LA_PARENTESI.sub(_dalla_parentesi, frase).lstrip()   # «chiude alle 18:00 (apre alle 10:00)»: «chiude», da solo, direbbe che e' chiuso
    fine = m[0] if (m := re.search(r"[.!?…]+\W{0,4}$", frase)) else ""
    pezzi = _I_PEZZI.split(frase[:len(frase) - len(fine)])
    tenuti, soggetto, orfano, saltato = [], "", False, ""   # [(separatore, pezzo)]
    for i in range(0, len(pezzi), 2):
        prima, p = pezzi[i - 1] if i else "", pezzi[i]
        if _DOVE_ERA in p and not _dice_qualcosa(p) and not (tenuti and _SOLO_UN_GIORNO.fullmatch(lo_fa_jack._liscio(p.replace(_DOVE_ERA, " "))) and _FINISCE_COL_GIORNO.search(lo_fa_jack._liscio(tenuti[-1][1]))):   # «il lunedì e il mercoledì dalle 17:00»
            saltato = saltato or prima or " "
            piatto = p.replace(_DOVE_ERA, " ").rstrip()
            if not tenuti and (v := _VERBO_IN_FONDO.search(piatto)) and re.search(r"[^\W\d_]{2}", piatto[:v.start()]):
                soggetto = piatto[:v.start()].strip()
                if not set(re.findall(r"[^\W_]+", lo_fa_jack._liscio(soggetto))) - _SOLO_IL_GIORNO - _NON_DICONO - {"oggi", "domani", "today", "tomorrow", "heute", "morgen", "aujourd", "hui", "demain", "hoy", "manana", "hoje", "amanha", "it", "si", "no"}:
                    soggetto = ""
            orfano = True
            continue
        if orfano and not tenuti:
            if not re.search(r"\d", p) and _DA_SOLO_NO.match(_UNA_CONGIUNZIONE.sub("", lo_fa_jack._liscio(p) + " ")) or not re.search(r"[^\W\d_]{2}", p):
                continue
            nudo = _UNA_CONGIUNZIONE.sub("", p).strip()
            p = f"{soggetto} {nudo}" if soggetto and _COL_VERBO.match(lo_fa_jack._liscio(nudo)) else nudo[:1].upper() + nudo[1:]
            prima = ""
        elif saltato.strip():   # «**Treno 9544**: parte alle 8:17 e arriva alle 10:13»: «**Treno 9544**: arriva alle 10:13»
            prima, p = saltato if ":" in saltato or not prima.strip() else prima, _UNA_CONGIUNZIONE.sub("", p) if not prima.strip() else p
        saltato = ""
        tenuti.append((prima, p))
    while tenuti and not re.search(r"[^\W_]", tenuti[-1][1].replace(_DOVE_ERA, "")):
        tenuti.pop()
    if not tenuti or orfano and not any(re.search(r"\d", p) or _dice_qualcosa(p) for _s, p in tenuti):
        return ""
    resta = "".join(s + p for s, p in ([("", tenuti[0][1])] + tenuti[1:]))
    resta = re.sub(r"^[\s,;:]+|[\s,;:–—-]+$", "", _in_ordine(resta))
    return (resta[:1].upper() + resta[1:] if frase[:1].isupper() or frase[:1] == _DOVE_ERA else resta) + fine


_VERBO_D_ORARIO = (r"(?:^|\s)(?:apre|aprono|aprirà|chiude|chiudono|chiuderà|comincia|cominciano|inizia|iniziano|finisce|finiscono|termina|terminano|parte|partono|partirà|arriva|arrivano|arriverà|è|sono|sarà|è apert[oaie]|sono apert[ie]|è chius[oa]|"
                   r"opens|closes|starts|begins|ends|leaves|arrives|is|are|is open|öffnet|schließt|beginnt|endet|ist|ouvre|ferme|commence|part|arrive|est|abre|cierra|empieza|sale|llega|es|fecha|começa|chega)")
_VERBO_IN_FONDO = re.compile(_VERBO_D_ORARIO + r"\W*$", _I)
_POI_LA_PARENTESI = re.compile(rf"{_VERBO_D_ORARIO}\s{{0,3}}{_DOVE_ERA}\s{{0,3}}\(([^()]{{3,200}})\)", _I)
_GIORNO_IN_TESTA = re.compile(r"\s{0,3}(?:(?:il|la|di|ogni|on|le|el|am) )?(?P<g>luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|(?:mon|tues|wednes|thurs|fri|satur|sun)day)s?,?\s{1,3}", _I)


def _dalla_parentesi(m: re.Match) -> str:
    """«Il sabato la piscina chiude alle 18:00 (sabato apre alle 10:00)»: tolte le 18, quello che sta fra parentesi diventa la frase, e il giorno non si dice due volte."""
    dentro, giorno = m[1], _GIORNO_IN_TESTA.match(m[1])
    if giorno and lo_fa_jack._liscio(giorno["g"]) in lo_fa_jack._liscio(m.string[:m.start()]):
        dentro = dentro[giorno.end():]
    return f" {dentro}" if _COL_VERBO.match(lo_fa_jack._liscio(dentro)) else f" ({m[1]})"


_UNA_NUOVA_FRASE = re.compile(r"(?<=[.!?])(?<!\s[ap]\.m\.)(?<!\d[ap]\.m\.)(?<!\b\w\.)\s+(?=[^\sa-zà-ÿ])|(?<=[ap]\.m\.)\s+(?=(?!Mon|Tue|Wed|Thu|Fri|Sat|Sun|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[A-Z])")


# Quello che resta di «- Da martedì a domenica: 9:00–18:30» senza le ore: niente che serva.
_SOLO_IL_GIORNO = frozenset(("da dal dalla dalle dalla a al alla alle ai e ed il lo la le i gli tutti tutte ogni giorno giorni festivi festivo feriali feriale prefestivi festivita lunedi martedi mercoledi giovedi venerdi sabato domenica lun mar mer gio ven sab dom orario orari apertura aperture "
                             "chiusura aperto aperta aperti aperte apre aprono chiude chiudono chiuso ingresso ultimo ultima entrata biglietteria mattina mattino pomeriggio sera serale oggi domani stasera ore ora dopo prima fino partenza partenze arrivo arrivi inizio fine "
                             "monday tuesday wednesday thursday friday saturday sunday mon tue wed thu fri sat sun from to open opens closes hours daily every day last entry admission and").split())
_NON_DICONO = frozenset(("che chi cui del della delle dei degli di un uno una per con in su nel nella sono sara saranno c ci si non anche solo quindi invece poi ma o mentre piu orientativamente continuato comincia cominciano inizia iniziano finisce finiscono termina terminano parte partono partira arriva arrivano arrivera entrare "
                         "the it its is are at until till for of on in it's he she they we you your s and then but closes close closed starts start begins begin ends end leaves leave arrives arrive time times "
                         "es ist sind er sie das der die den dem von vom bis um ab am und zum uhr montag dienstag mittwoch donnerstag freitag samstag sonntag geoffnet offnet offnen schliesst schliessen geschlossen beginnt endet taglich offnungszeiten "
                         "le la les il elle est sont de du des au aux et a ouvre ouvert ouverte ferme ferment fermeture ouverture commence part arrive lundi mardi mercredi jeudi vendredi samedi dimanche heures horaires tous jours "
                         "el los las es son esta y abre abren cierra cierran empieza sale llega lunes martes miercoles jueves viernes sabado domingo todos dias horario horarios hora horas abierto cerrado "
                         "o os as ao aos das dos e fecha comeca chega segunda terca quarta quinta sexta feira aberto fechado").split())
_UN_TITOLO = re.compile(r"\s{0,12}(?:#{1,4}\s{1,4}\S.{0,120}|\*\*[^*\n]{1,80}\*\*:?[^\n]{0,60}|[^\s|][^\n|]{0,79}:)\s{0,12}$")


def _senza_titoli_vuoti(righe: list[tuple[str, bool]]) -> list[str]:
    """«**Orari**:», e sotto non e' rimasto niente. Ogni riga con «l'ho tolta io»."""
    tenute = []
    for i, (riga, tolta) in enumerate(righe):
        if tolta:
            continue
        if _UN_TITOLO.match(riga):
            sotto = next(((r, t) for r, t in righe[i + 1:] if t or r.strip()), ("", False))
            resta = next((r for r, t in righe[i + 1:] if not t and r.strip()), "")
            if sotto[1] and not re.match(r"\s*(?:[-•·–|]|\*(?!\*)|\d{1,2}[.)]\s)", resta):
                continue
        tenute.append(riga)
    return tenute


# «Ecco invece gli orari completi delle proiezioni di stasera», e sotto non ce n'e' piu' nessuno (AI vera, Cinelandia, 28/12/2026): «Ecco invece le proiezioni di stasera».
_ECCO_GLI_ORARI = re.compile(r"\b((?:ecco|questi sono|di seguito|qui sotto)(?: (?!gli\b)\w{1,12}){0,2}) gli orari(?: [a-z]{3,12}i)? (delle |dei |degli |della |dello |del |dell['’])(?=\w)", _I)
_SOLO_LE_COSE = {"delle": "le ", "dei": "i ", "degli": "gli ", "della": "la ", "dello": "lo ", "del": "il ", "dell'": "l'"}


def togli(stato: dict, risposta):
    """L'ultima difesa: gli orari mai letti spariscono dalla risposta, le date restano con un avviso, e l'utente lo sa."""
    return _date_dubbie(stato, _togli_le_ore(stato, risposta))


def _togli_le_ore(stato: dict, risposta):
    if not (quali := inventati(stato, risposta)):
        return risposta
    dubbie, piatta = _in_dubbio(stato, risposta), _senza_riquadri(risposta)
    tonde = len(_detti(risposta, True, dubbie)) <= 4 or any(not re.search(r"\d\D\d", x) for x in quali)
    dette, letti, adesso = _ore(piatta, tonde, dubbie), _letti(stato) | _attaccati(stato), _di_adesso(risposta, dubbie)
    mai = {o for _da, _a, o, _c in dette if not letti & set(o) and o not in adesso}
    mai -= _calcolati(stato, risposta, mai, letti, dubbie)
    falsi = {m for m in dette if m[2] in mai}
    falsi |= {x for a, b in zip(dette, dette[1:]) if (a in falsi or b in falsi) and _FINO_A.fullmatch(risposta, a[1], b[0]) for x in (a, b)}
    righe, tolti, inizio = [], 0, 0
    for riga in risposta.split("\n"):
        qui = [(da - inizio, a - inizio, o, c) for da, a, o, c in dette if inizio <= da < inizio + len(riga)]
        via = {(da - inizio, a - inizio, o, c) for da, a, o, c in falsi if inizio <= da < inizio + len(riga)}
        inizio += len(riga) + 1
        if not via:
            righe.append((riga, False))
            continue
        tolti += len(via)
        nuova = _senza_le_ore(riga, qui, via)
        if riga.lstrip().startswith("|"):
            nuova = re.sub(r"\|[ \t]*(?=\|)", "| — ", re.sub(rf"\|[ \t]*{_DOVE_ERA}[ \t]*(?=\|)", "| — ", nuova).replace(_DOVE_ERA, "").replace(_SOLO_A_QUELL_ORA, ""))
            righe.append((nuova, not set(re.findall(r"[^\W\d_]+", lo_fa_jack._liscio(nuova))) - _SOLO_IL_GIORNO))
            continue
        capo = m[0] if (m := _IL_CAPO.match(nuova)) else ""
        frasi, tolta = [], False
        for f in _UNA_NUOVA_FRASE.split(nuova[len(capo):]):
            if not (x := "" if tolta and _NE_VIENE_CHE.match(lo_fa_jack._liscio(f)) else _una_frase(f).strip()):
                tolta = True
                continue
            frasi, tolta = [*frasi, x], _DOVE_ERA in f
        resta = " ".join(frasi).strip()
        if capo.strip() and resta and not set(re.findall(r"[^\W_]+", lo_fa_jack._liscio(resta))) - _SOLO_IL_GIORNO:   # «- Da martedì a domenica»
            resta = ""
        righe.append((capo + resta, not resta))
    testo = re.sub(r"\n{3,}", "\n\n", "\n".join(_senza_titoli_vuoti(righe))).strip()
    if not tolti:
        return risposta
    from . import come_lo_voleva   # solo qui
    restano = _ore(_senza_riquadri(testo), tonde, dubbie)
    if len(restano) * 4 <= tolti and tolti >= 2:
        testo = _ECCO_GLI_ORARI.sub(lambda m: f"{m[1]} {_SOLO_LE_COSE[m[2].strip().lower().replace('’', chr(39))]}", testo)
    letti_li = _quelli_letti(stato, 2, solo_i_suoi=True) if not restano and _CHIEDE_L_ORA.search(_chiesto(stato)) else ""   # l'orario c'era, e l'AI ne ha detto un altro
    nota = QUESTI.format(letti_li) if letti_li else ALCUNI if restano else NESSUNO
    return come_lo_voleva.sopra_la_domanda(testo, nota).strip() if testo else nota
