"""«A che ora è il corso di yoga del giovedì?»: un orario o una data che Jack non ha mai letto non si dice (24/12/2026).

Provando Jack con un'AI vera: nel programma di una palestra aveva guardato solo la scheda «Iscritti», gli orari stavano in «Corsi», e ha risposto «alle 18:30, con Miriam». Era tutto inventato:
alle 19:15, con Marta. Gli orari e i giorni letti si tengono a mente; se quello che sta per dire non c'e', si rimanda a guardare (fine_lavoro.py). Solo regole, niente AI."""
from __future__ import annotations

import datetime
import re

from . import date_campo

_I = re.IGNORECASE
_VUOLE_ORA = re.compile(r"\bche or(?:a|e|ario|ari)\b|\borari[oi]?\b|\bwhat time\b|\b(?:opening|business) hours\b|\btimetable\b|\bschedule\b|\bwie ?viel uhr\b|\buhrzeit\b|\b[öo]ffnungszeit\w{0,3}|\bquelle heure\b|\bhoraires?\b|"
                        r"\bqu[eé] horas?\b|\bhor[aá]rios?\b", _I)
_VUOLE_DATA = re.compile(r"\bquando\b|\bche giorno\b|\bche data\b|\bscad(?:e|ono|enz[ae]|rà|ut[oa])\b|\bdata d[ie]\w{0,4}\b|\bwhen\b|\bwhat (?:day|date)\b|\bexpir\w{0,6}|\bdeadline\b|\bdue date\b|\bwann\b|\bablauf\w{0,6}|"
                         r"\bdatum\b|\bquand\b|\bquelle date\b|\b[ée]ch[ée]ance\b|\bcu[aá]ndo\b|\bqu[eé] (?:d[ií]a|fecha)\b|\bvence\w{0,4}|\bvencimiento\b|\bque dia\b|\bvalidade\b", _I)
_NON_ORA = r"(?![\d%]|[.,:/]\d|\s?(?:€|euro\b|eur\b|\$|£|kg\b|gb\b|mb\b|km\b|cm\b|mm\b))"
_ORA = re.compile(rf"(?<![\d.,:/€$£])(?<![€$£] )([01]?\d|2[0-4])\s?[:.h]\s?([0-5]\d){_NON_ORA}(?:\s?([ap])\.?m\b)?", _I)
_ORA_TONDA = re.compile(rf"(?<![\w.,:/])(?:ore|alle|dalle|at|um|ab|las|às|à)\s([01]?\d|2[0-4]){_NON_ORA}(?!\s?(?:persone|people|posti|anni|giorni|mesi))|(?<![\d.,:/])(\d|1[0-2])\s?[ap]\.?m\b|(?<![\d.,:/])([01]?\d|2[0-4])\s?uhr\b", _I)
_CONTA_ALTRO = r"\s?(?:ann[io]\b|years?\b|yrs?\b|jahre\b|ans\b|a[ñn]os\b|person\w+|giorn\w+|nott[ei]\b|post[oi]\b|€|euro\b|eur\b|[km]?m\b|cm\b|[gm]b\b|kg\b|%)"   # «ragazzi 6-14 anni» non sono ore
_FORSE_ORA = re.compile(rf"(?<![\d.,:/])([01]?\d|2[0-4])(?=\s?(?:[-–—/]|alle\b|to\b|bis\b|h\b))(?!\s?[-–—/]\s?\d{{1,3}}{_CONTA_ALTRO})|(?<=[-–—/])\s?([01]?\d|2[0-4])(?!\d|[:.,]\d|{_CONTA_ALTRO})", _I)   # «9-13 / 15-19», come lo scrivono i negozi; «20.00 – 22.)», in fondo a una frase

# Quello che si LEGGE, largo apposta: «8.30/13.00», «10:00,15:30», «20:45:00», «dalle 15 e 30», «9 h 30», «h 21», «a mezzanotte». Col solo _ORA non si vedevano, e la risposta giusta spariva come inventata (30/12/2026).
# «9-13 e 15-19», «9-13, 15.30-19.30»: il 15 comincia un'altra fascia, e non sono i minuti delle 13 (30/12/2026).
_ATTACCATE = re.compile(r"(?<![\d:.,])(\d{1,2}\s?[-–—]\s?\d{1,2}),(?=\d{1,2}\s?[-–—]\s?\d{1,2}(?![\d:.,]))")   # «9-13,15-19»
_DUE_FASCE = r"(?:(?<=[-–—/])|(?<=[-–—/]\s)|(?<=[^d]alle\s)|(?<=to\s)|(?<=bis\s))\d{1,2}(?:\s?[.,]\s|\s(?:e|and|und|et|y)\s)(?:[01]?\d|2[0-4])(?:\s?[-–—/]\s?|\s(?:alle|a|to|bis)\s)\d"
LETTA = re.compile(rf"(?<![\d€$£])(?<![€$£] )(?!{_DUE_FASCE})([01]?\d|2[0-4])(?:\s?[:h]\s?|\.|\s?(?:[.,]|\se\s)\s?(?=\d\d(?![:.h]\d\d)))([0-5]\d)(?!\d|\s?(?:€|euro\b|eur\b|\$|£)|\s?[./]\s?(?:19|20)\d\d)(?:\s?([ap])\.?\s?m\b)?", _I)
# «Visite alle 10, 11, 12 e 15», «ore 18 e 20»: un elenco di ore tonde.
_ALTRE_TONDE = re.compile(rf"\b(?:ore|alle|h|orari[oi]?:?|partenze:?|spettacoli:?|at|um|às|las|à)\s{{1,2}}((?:[01]?\d|2[0-4])(?:(?:\s?,\s?|\s(?:e|o|and|und|et|y)\s)(?:alle |ore )?(?:[01]?\d|2[0-4])(?!\d)){{1,9}}){_NON_ORA}(?!{_CONTA_ALTRO})", _I)
_E_MEZZA = re.compile(r"(?<![\d.,:/])([01]?\d|2[0-4])\se\s(?:(mezz[ao])|(un quarto)|(tre quarti))\b", _I)
_LETTA_TONDA = re.compile(r"\bh\.?\s?([01]?\d|2[0-4])\b(?![:.,]\d)|\b(?:until|till|by|bis|fino a|jusqu['’]à)\s([01]?\d|2[0-4])\b(?![:.,/]\d|\s?(?:€|%))", _I)
_A_META = re.compile(r"\b(?:(mezzogiorno|noon|midday|mittags?|midi|mediod[ií]a|meio[- ]dia)|(mezzanotte|midnight|mitternachts?|minuit|medianoche|meia[- ]noite))\b", _I)
# Quello che si DICE: «alle 9», «alle 18 e 30», «at 10 a.m.», «um 18 Uhr». Dopo viene una parolina, un giorno, un verbo: se viene un nome si contano delle cose (_conta).
_TONDA_DETTA = re.compile(r"(?<![\w.,:/])(?:(?<!\d )ore|alle|dalle|at|um|ab|las|às|à)\s\*{0,2}(?P<o>[01]?\d|2[0-4])(?![\d%]|[.,:/]\d|\s?(?:€|euros?\b|eur\b|\$|£|kg\b|gb\b|mb\b|km\b|cm\b|mm\b|m[²q]?\b|mq\b|ml\b|min\w*\b|gradi\b|°))"
                          r"(?:\s?h\s?(?P<h>[0-5]\d)(?!\d)|\s?(?P<ap>[ap])\.?\s?m\b|\s{1,2}e\s{1,2}(?P<e>mezz[ao]\b|un quarto\b|tre quarti\b|[0-5]\d(?!\d|[.,:]\d|\s?[€%]))|\s{1,2}meno\s{1,2}(?P<x>un quarto|venti|dieci|cinque|20|15|10|5)\b)?|"
                          r"(?<![\d.,:/])(?P<o2>\d|1[0-2])\s?(?P<ap2>[ap])\.?\s?m\b|(?<![\d.,:/])(?P<o3>[01]?\d|2[0-4])\s?uhr\b", _I)
_QUARTI = {"mezza": 30, "mezzo": 30, "un quarto": 15, "tre quarti": 45, "venti": 20, "dieci": 10, "cinque": 5}
_DOPO_UN_ORA = frozenset((
    "alle dalle fino sino oppure circa della del dello delle degli dei dal dalla dallo dagli dai con per tra fra sul sulla nel nella nello negli nei all allo agli ogni tutti tutte tranne esclus escluso esclusa compreso compresa anche solo quindi perche quando mentre invece pero che dove dopo prima poi ma se non una uno gli sono "
    "sera mattina mattino pomeriggio notte stasera stamattina stanotte oggi domani dopodomani ieri mezzogiorno mezzanotte precise punto spaccate puntuali puntuale esatte esatto tonde orario ora ingresso ultimo ultima continuato feriali festivi giorno giorni lunedi martedi mercoledi giovedi venerdi sabato domenica lun mar mer gio ven sab dom gennaio febbraio marzo "
    "aprile maggio giugno luglio agosto settembre ottobre novembre dicembre apre aprono aprira chiude chiudono chiudera chiuso chiusa aperto aperta aperti aperte comincia cominciano inizia iniziano finisce finiscono termina terminano parte partono partira arriva arrivano arrivera gioca giocano giochera esce escono passa passano torna c'e ci sara saranno "
    "danno fanno resta rimane trovi trovate entra entrano serve servono conviene puoi potete "
    "and until till from with for the then but when while because only every each daily sharp o'clock tonight tomorrow today morning evening afternoon night monday tuesday wednesday thursday friday saturday sunday mon tue wed thu fri sat sun january february march april may june july august september october november december weekdays weekends before "
    "after open opens opened close closes closed start starts end ends leave leaves arrive arrives begin begins run runs local time last first except including they you it's its which where there this that "
    "uhr und oder bis von vom zum zur fur mit der die das den dem ein eine ist sind wenn aber nur auch taglich heute morgen abend abends morgens nachmittags nachts montag dienstag mittwoch donnerstag freitag samstag sonntag offnet offnen schliesst schliessen geoffnet geschlossen beginnt endet fahrt kommt "
    "heure heures aux des les une dans pour avec mais est sont puis jusqu jusque matin soir midi minuit tous toutes chaque lundi mardi mercredi jeudi vendredi samedi dimanche ouvre ferme ouvert commence part arrive sauf pile "
    "hora horas del los las para pero son hasta desde cada todos todas manana tarde noche lunes martes miercoles jueves viernes sabado domingo abre cierra abierto empieza llega excepto punto "
    "ate aos das dos com sao mas segunda terca quarta quinta sexta fecha aberto comeca sai chega manha noite exceto").split())
_PAROLA_DOPO = re.compile(r"\*{0,2}[ \t]{1,3}\*{0,2}([^\W\d_]{2,}(?:['’][^\W\d_]{1,8})?)")
_L_ALTRO_NUMERO = re.compile(r"\*{0,2}(?:\s(?:alle|a|to|bis|à|às|e|and|und|et|y|o|or)\s|\s?[-–/]\s?)\*{0,2}(\d{1,3})(?![\d.,:]|\s?h)", _I)   # «telefona alle 2-3 più comode» (30/12/2026)


def _conta(testo: str, fine: int) -> bool:
    """Il numero che finisce li' conta delle cose: «dalle 2 alle 3 lezioni», «dalle 24 alle 48 ore», «scendi alle 4 fontane», «it's at 12 Via Roma». Non e' un'ora (30/12/2026)."""
    for _ in range(3):
        if not (altro := _L_ALTRO_NUMERO.match(testo, fine)):
            break
        if int(altro[1]) > 24:
            return True
        fine = altro.end()
    if not (m := _PAROLA_DOPO.match(testo, fine)):
        return False
    parola = date_campo._piano(m[1])
    return parola in ("ore", "hours", "stunden", "min", "minuti", "minutes", "mesi", "anni") or len(parola) >= 3 and parola not in _DOPO_UN_ORA


def tonde_dette(testo: str) -> list[tuple[int, int, list[tuple[int, int]], str]]:
    """Le ore dette senza i due punti in una risposta: (da dove, fin dove, che ore possono essere, am o pm). «Alle 9 e 10» sono le 9:10, o le 9 e le 10."""
    fuori = []
    for m in _TONDA_DETTA.finditer(testo):
        h, a, ap = int(m["o"] or m["o2"] or m["o3"]), m.end(), (m["ap"] or m["ap2"] or "").lower()
        quali = [(h, int(m["h"] or 0))]
        if m["x"]:
            quali = [((h - 1) % 24, 60 - (_QUARTI.get(m["x"].lower()) or int(m["x"])))]
        elif m["e"] and not m["e"].isdigit():
            quali = [(h, _QUARTI[m["e"].lower()])]
        elif m["e"] and not _conta(testo, a):
            quali = [(h, int(m["e"]))] + ([(h, 0), (int(m["e"]), 0)] if int(m["e"]) <= 24 else [])
        elif m["e"]:   # «alle 18 e 30 persone»
            a = m.end("o")
        elif not ap and not m["h"] and not m["o3"] and not m[0].lower().startswith("ore") and _conta(testo, a):
            continue
        fuori.append((m.start(), a, quali, ap))
    return fuori


DATA_DETTA = re.compile(r"\b\d{1,2}(?:°|º|st|nd|rd|th|er|\.)?\s+(?:di |de |of )?[^\W\d_]{3,12}(?:\s+(?:di |de |del )?\d{4})?\b|\b\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})\b|\b\d{4}-\d{2}-\d{2}\b")


def giorni_di(testo) -> set[tuple[int, int]]:
    """I giorni (mese, giorno) che quel testo puo' dire, scritto in un modo o nell'altro."""
    return {(m, g) for _anno, m, g in date_campo._giorni(str(testo or "")[:60], datetime.date.today()) if 1 <= m <= 12 and 1 <= g <= 31}


def vuole(chiesto) -> str:
    """"ora", "data", "ora data" o "": che cosa vuole sapere."""
    testo = str(chiesto or "")[:4000]
    return " ".join(x for x, c_e in (("ora", _VUOLE_ORA.search(testo)), ("data", _VUOLE_DATA.search(testo))) if c_e)


def ore(testo, anche_forse: bool = False) -> dict[tuple[int, int], str]:
    """Gli orari di quel testo, {(ora su dodici, minuti): com'e' scritto}. Le 19:15 e le 7:15 di sera sono la stessa cosa. «anche_forse»: pure i numeri nudi di «9-13», per quello che si legge."""
    testo, fuori = str(testo or ""), {}
    for m in _ORA.finditer(testo):
        fuori.setdefault((int(m[1]) % 12, int(m[2])), " ".join(m[0].split()))
    for m in _ORA_TONDA.finditer(testo):
        fuori.setdefault((int(m[1] or m[2] or m[3]) % 12, 0), " ".join(m[0].split()))
    if anche_forse:
        testo = _ATTACCATE.sub(r"\1, ", testo)
        for m in LETTA.finditer(testo):
            fuori.setdefault((int(m[1]) % 12, int(m[2])), " ".join(m[0].split()))
        for m in _E_MEZZA.finditer(testo):
            fuori.setdefault((int(m[1]) % 12, 30 if m[2] else 15 if m[3] else 45), m[0])
        for m in _ALTRE_TONDE.finditer(testo):
            for x in re.findall(r"\d+", m[1]):
                fuori.setdefault((int(x) % 12, 0), m[0])
        for r in (_FORSE_ORA, _LETTA_TONDA, _A_META):
            for m in r.finditer(testo):
                fuori.setdefault((int(x) % 12 if (x := m[1] or m[2]).isdigit() else 0, 0), m[0])
    return fuori


def dette(testo) -> dict[tuple[int, int], str]:
    """Gli orari che una risposta dice. Come ore(), ma «dalle 2 alle 3 lezioni» no, e «alle 18 e 30» sono le 18:30."""
    testo, fuori = str(testo or ""), {}
    for m in _ORA.finditer(testo):
        fuori.setdefault((int(m[1]) % 12, int(m[2])), " ".join(m[0].split()))
    for da, a, quali, _ap in tonde_dette(testo):
        fuori.setdefault((quali[0][0] % 12, quali[0][1]), " ".join(testo[da:a].split()))
    return fuori


def giorni(testo) -> dict[tuple[int, int], str]:
    """I giorni di quel testo, {(mese, giorno): com'e' scritto}."""
    fuori, visti = {}, set()
    for m in DATA_DETTA.finditer(str(testo or "")):
        if m[0] in visti:
            continue
        visti.add(m[0])
        if len(visti) > 1500:   # l'estratto conto di dieci anni: basta e avanza
            break
        for g in giorni_di(m[0]):
            fuori.setdefault(g, " ".join(m[0].split()))
    return fuori


def segna(stato: dict, chiesto, testo) -> None:
    """Un testo appena letto: gli orari e i giorni che ci sono dentro."""
    cosa = vuole(chiesto)
    if not cosa:
        return
    letti = stato.setdefault("quando_letti", {"ora": set(), "data": set()})
    testo = str(testo or "")[:200_000]
    if "ora" in cosa:
        letti["ora"].update(ore(testo, True))
    if "data" in cosa:
        letti["data"].update(giorni(testo))


def _in_testa(risposta, trova) -> dict:
    """Quelli della prima riga che ne dice uno: e' quella che l'utente legge come risposta. Con un'AI vera era «18:15 e Marta Serra», e sotto la riga giusta del programma, con 19:15: bastava
    quella perche' la risposta sembrasse letta (24/12/2026)."""
    return next((detti for riga in str(risposta or "").splitlines() if (detti := trova(riga))), {})


def mai_letto(stato: dict, chiesto, risposta) -> str:
    """L'orario o il giorno che sta per dire, se in quello che ha letto non c'e' e non l'ha detto nemmeno l'utente. "" = c'era (o non ne dice)."""
    cosa, letti = vuole(chiesto), stato.get("quando_letti") or {"ora": set(), "data": set()}
    prima = "\n".join([*(str(testo)[:20_000] for _chi, testo in stato.get("detti_prima") or []), *(str(t)[:20_000] for t in (stato.get("letti_pc") or [])[-6:])])   # detto nei messaggi di prima, o contato dall'app: «finisce il 13 gennaio» non e' scritto da nessuna parte (1/1/2027)
    if "ora" in cosa and (detti := _in_testa(risposta, dette)) and not set(detti) & (letti["ora"] | set(ore(chiesto, True)) | set(ore(prima, True))):
        return next(iter(detti.values()))
    if "data" in cosa and (detti := _in_testa(risposta, giorni)):
        oggi = datetime.date.today()
        vicini = {(d.month, d.day) for d in (oggi + datetime.timedelta(days=n) for n in (-1, 0, 1))}   # «oggi, 24 dicembre»
        if not set(detti) & (letti["data"] | set(giorni(chiesto)) | set(giorni(prima)) | vicini):
            return next(iter(detti.values()))
    return ""


def ne_dice_altri(stato: dict, chiesto, risposta) -> bool:
    """Oltre a quello della prima riga ne dice anche uno che ha letto davvero: puo' averci fatto i conti sopra."""
    cosa, letti = vuole(chiesto), stato.get("quando_letti") or {"ora": set(), "data": set()}
    return "ora" in cosa and bool(set(dette(risposta)) & letti["ora"]) or "data" in cosa and bool(set(giorni(risposta)) & letti["data"])
