"""Date e orari nei campi dei moduli, come li direbbe una persona (24/12/2026).

Provando Jack con un'AI vera, un tavolo per «il 9 gennaio» non si riusciva a prenotare: «9 gennaio» il campo non lo capiva, «09/01/2026» era gia' passato (oggi
era il 24 dicembre 2026) e il sito rispondeva «Value must be 12/24/2026 or later»; l'AI a quel punto scriveva la data di oggi, o si arrendeva. Qui il giorno si
capisce scritto in tanti modi e in tante lingue, senza anno e' il prossimo, e se con quell'anno e' gia' passato e il campo non lo accetta si prende quello che
viene, dicendolo. Fuori dai limiti del campo non si scrive niente: si dice quali sono.
"""
from __future__ import annotations

import datetime
import difflib
import re
import unicodedata

# I mesi, dalle prime lettere: italiano, inglese, tedesco, francese, spagnolo, portoghese, olandese, polacco, ceco, croato, nordici, romeno, ungherese,
# russo, ucraino, bulgaro, greco, turco, finlandese, baltici, arabo, ebraico.
_MESI = (
    r"gen|jan|ene|xane|sty(?:c|$)|led(?:en|na|nu)|sij|sijec|ian|янв|сiч|січ|яну|ιαν|ocak|tammi|saus|jaan|يناير|כנואר|ינואר|januar",
    r"feb|fev|fevr|febb|lut|unor|velj|sub(?:at)?|фев|лют|φεβ|helmi|vas(?:ar)|veeb|فبراير|פברואר",
    r"mar(?!ras)|maer|maar|mrt|mrz|brez|ozu|мар|бер|μαρ|maalis|kov|marts|مارس|מרץ|מרס",
    r"apr|avr|abr|abril|kwi|dub|trav|апр|квi|кві|απρ|nis|huhti|bal|ابريل|أبريل|אפריל",
    r"mag|mai|may|maj|mei|kvet|svib|мая|маи|маж|трав|μαι|touko|geg|مايو|מאי",
    r"giu|jun|juin|juun|iun|cze(?:r|$)|cerv(?:en|na|nu)(?!e?n?e?c)|lipan|lipnj|июн|чер|юни|ιουν|haz|kesa|birz|يونيو|יוני",
    r"lug|jul|juil|juul|iul|lipi|lipc|cerven?e?c|srpan|srpnj|июл|лип|юли|ιουλ|tem|heina|liep|يوليو|יולי",
    r"ago|aug|avg|aou|sie(?:r|$)|srpe|srpna|kolov|авг|сер|αυγ|agu|elo|rugpj|أغسطس|اغسطس|אוגוסט",
    r"set|sep|szep|wrz|zari|ruj|сен|вер|септ|σεπ|eyl|syys|rugs|سبتمبر|ספטמבר",
    r"ott|oct|okt|out|paz|rij|окт|жов|οκτ|eki|loka|spal|أكتوبر|اكتوبر|אוקטובר",
    r"nov|noie|lis(?:t)|stud|ноя|ноe|ное|νοε|kas|marras|lapkr|نوفمبر|נובמבר",
    r"dic|dec|dez|des|dets|gru|pros|дек|гру|δεκ|aral|joulu|gruod|ديسمبر|דצמבר",
)
_MESE = [re.compile(rf"(?:{m})") for m in _MESI]
# Gli stessi per intero, dove si scrive con le nostre lettere: «settimana 3» non e' il 3 settembre, «martedì 5» non e' marzo, «il prossimo 3» non e' dicembre (in ceco comincia cosi').
_INTERI = tuple(m.split() for m in (
    "gennaio january januar janvier enero janeiro januari januara januarja janar gener xaneiro stycznia styczen leden ledna lednu sijecanj sijecnja ianuarie ocak tammikuu tammikuuta jaanuar janvaris sausis sausio",
    "febbraio february februar fevrier febrero fevereiro februari februara februarja febrer lutego luty unora unor veljaca veljace februarie subat helmikuu helmikuuta veebruar februaris vasaris vasario",
    "marzo march marz maerz mrz mars marco maart mrt marca marzec brezna brezen marec marcius martie mart maret ozujak ozujka maaliskuu maaliskuuta marts kovas kovo",
    "aprile april avril abril kwietnia kwiecien dubna duben travanj travnja aprila aprilie aprilis nisan huhtikuu huhtikuuta aprill balandis balandzio",
    "maggio may mai mayo maio mei maja maj maig kvetna kveten svibanj svibnja majus mayis toukokuu toukokuuta maijs geguze geguzes",
    "giugno june juni juin junio junho juny czerwca czerwiec cervna cerven lipanj lipnja junija iunie junius haziran kesakuu kesakuuta juuni junijs birzelis birzelio",
    "luglio july juli juillet julio julho juliol lipca lipiec cervence cervenec srpanj srpnja julija iulie julius temmuz heinakuu heinakuuta juuli julijs liepa liepos",
    "agosto august aout augustus agost sierpnia sierpien srpna srpen kolovoz kolovoza avgust avgusta augusti augusztus agustos agustus elokuu elokuuta augusts rugpjutis rugpjucio",
    "settembre september septembre septiembre setiembre setembro setembre wrzesnia wrzesien zari rujan rujna septembra septembrie szeptember eylul syyskuu syyskuuta septembris rugsejis rugsejo",
    "ottobre october oktober octobre octubre outubro outubre pazdziernika pazdziernik rijna rijen oktobra octombrie ekim lokakuu lokakuuta oktoober oktobris spalis spalio",
    "novembre november noviembre novembro listopada listopad studeni studenoga novembra noiembrie kasim marraskuu marraskuuta novembris lapkritis lapkricio",
    "dicembre december dezember decembre diciembre dezembro desembre desember grudnia grudzien prosince prosinec prosinac prosinca decembra decembrie aralik joulukuu joulukuuta detsember decembris gruodis gruodzio"))
_OGGI = {**dict.fromkeys(("oggi", "today", "heute", "aujourd'hui", "hoy", "hoje", "vandaag", "dzis", "dnes", "сегодня", "今日", "今天", "오늘"), 0),
         **dict.fromkeys(("domani", "tomorrow", "morgen", "demain", "manana", "amanha", "jutro", "zitra", "завтра", "明日", "明天", "내일"), 1),
         **dict.fromkeys(("dopodomani", "day after tomorrow", "ubermorgen", "apres-demain", "pasado manana", "depois de amanha", "overmorgen", "pojutrze", "послезавтра", "明後日", "后天"), 2)}
_SETTIMANA = (r"luned|monday|montag|lundi|lunes|segunda", r"marted|tuesday|dienstag|mardi|martes|terca", r"mercoled|wednesday|mittwoch|mercredi|miercoles|quarta",
              r"gioved|thursday|donnerstag|jeudi|jueves|quinta", r"venerd|friday|freitag|vendredi|viernes|sexta", r"sabato|saturday|samstag|samedi|sabado", r"domenica|sunday|sonntag|dimanche|domingo")


def _piano(testo) -> str:
    t = unicodedata.normalize("NFKD", str(testo or "")).lower().replace("’", "'")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def _che_mese(parola: str) -> int:
    parola = re.sub(r"^ב(?=[א-ת]{3})", "", parola)  # in ebraico «di gennaio» si scrive tutt'attaccato
    trovati = [i for i, r in enumerate(_MESE, 1) if r.match(parola)] if len(parola) >= 3 else []
    if len(trovati) != 1 or parola.isascii() and not _si_scrive_cosi(parola, _INTERI[trovati[0] - 1]):
        return 0
    return trovati[0]


def _si_scrive_cosi(parola: str, nomi: list[str]) -> bool:
    """Il nome intero, accorciato («sett», «dic»), o con un errore di battitura («setembre»)."""
    if any(n.startswith(parola) for n in nomi):
        return True
    return 5 <= len(parola) <= 14 and not any(re.match(s, parola) for s in _SETTIMANA) and any(difflib.SequenceMatcher(None, parola, n).ratio() >= 0.8 for n in nomi if len(n) >= 6)


_QUANTI = {"un": 1, "una": 1, "uno": 1, "a": 1, "an": 1, "one": 1, "une": 1, "ein": 1, "eine": 1, "einem": 1, "einer": 1, "um": 1, "uma": 1, "due": 2, "two": 2, "deux": 2, "zwei": 2, "dos": 2,
           "dois": 2, "duas": 2, "tre": 3, "three": 3, "trois": 3, "drei": 3, "tres": 3, "quattro": 4, "four": 4, "quatre": 4, "vier": 4, "cuatro": 4, "quatro": 4, "cinque": 5, "five": 5, "cinq": 5,
           "funf": 5, "cinco": 5, "sei": 6, "six": 6, "sechs": 6, "seis": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "ten": 10, "dix": 10, "zehn": 10, "diez": 10, "dez": 10, "quindici": 15, "venti": 20}
_FRA = re.compile(rf"\b(?:tra|fra|in|within|dans|en|dentro de|em|daqui a|over|om)\s+(\d{{1,3}}|{'|'.join(sorted(_QUANTI, key=len, reverse=True))})\s+"
                  r"(?:(giorn[oi]|days?|jours?|dias?|tag(?:e|en)?|dag(?:en)?)|(settiman[ae]|weeks?|semaines?|semanas?|wochen?|weken)|(mes[ei]|months?|mois|mes(?:es)?|monat(?:e|en)?|maand(?:en)?))\b")


def _fra_quanto(t: str, oggi: datetime.date) -> datetime.date | None:
    """«tra 3 settimane», «in two weeks», «fra un mese». («3 settimane» era diventato il 3 settembre.)"""
    if not (m := _FRA.search(t)):
        return None
    n = int(m[1]) if m[1].isdigit() else _QUANTI[m[1]]
    if m[4]:
        mesi = oggi.year * 12 + oggi.month - 1 + n
        return next(g for d in range(oggi.day, 27, -1) if (g := _data(mesi // 12, mesi % 12 + 1, d))) if oggi.day > 28 else _data(mesi // 12, mesi % 12 + 1, oggi.day)
    return oggi + datetime.timedelta(n * (7 if m[3] else 1))


def _anno(testo: str) -> int | None:
    if not testo:
        return None
    n = int(testo)
    return n if n > 99 else 2000 + n


def _giorni(testo: str, oggi: datetime.date | None) -> list[tuple[int | None, int, int]]:
    """I giorni che quel testo puo' dire (senza «oggi» solo quelli scritti per intero: «lunedì» e «domani» no): (anno o None, mese, giorno). Il primo e' quello che direbbe un italiano; «12/24/2026» si puo' leggere solo all'americana."""
    intero, t = unicodedata.normalize("NFKC", str(testo or "")), _piano(testo)
    if m := re.search(r"(?:(\d{4})\s*[年년]\s*)?(\d{1,2})\s*[月월]\s*(\d{1,2})\s*[日号號일]", intero):
        return [(_anno(m[1] or ""), int(m[2]), int(m[3]))]
    if m := re.search(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)", t):
        return [(int(m[1]), int(m[2]), int(m[3]))]
    for m in re.finditer(r"(?<![\d:])(\d{1,2})(?:\s?[.°ºª]|er|st|nd|rd|th|e|o|a)?\s*(?:di |de |do |of |d')?\s*([^\W\d_]{3,})\.?,?\s*(?:de |del |do )?\s*(\d{4})?", t):
        if mese := _che_mese(m[2]):
            return [(_anno(m[3] or ""), mese, int(m[1]))]
    for m in re.finditer(r"([^\W\d_]{3,})\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?![\d:])(?:,?\s*(\d{4}))?", t):
        if m[1] not in ("marca", "marco") and (mese := _che_mese(m[1])):   # «5 marca», «5 de março» si'; «marca 5» no
            return [(_anno(m[3] or ""), mese, int(m[2]))]
    for m in re.finditer(r"(?<![\d:.])(\d{1,2})(?:\s?[/.\-]\s?(\d{1,2})(?:\s?[/.\-]\s?(\d{4}|\d{2}))?| (\d{1,2}) (\d{4}))(?![\d:])", t):
        a, b, anno = int(m[1]), int(m[2] or m[4]), _anno(m[3] or m[5] or "")
        if min(a, b) >= 1 and (a <= 31 and b <= 12 or a <= 12 and b <= 31):
            return [(anno, b, a), (anno, a, b)]
    if oggi and (g := _fra_quanto(t, oggi)):
        return [(g.year, g.month, g.day)]
    for i, nomi in enumerate(_SETTIMANA if oggi else ()):   # «martedì 5»: il primo 5 che cade di martedi'; se nei prossimi due mesi non c'e', uno dei due e' sbagliato e non si tira a indovinare
        if m := re.search(rf"\b(?:{nomi})[^\W\d_]*+\.?,? (?:(?:il|the|le|el|den|dem|der|o|a|dia) )?(\d{{1,2}})(?:st|nd|rd|th|\.(?!\d))?(?![\d:.,/h\-]| ?h\b| \d)", t):
            g = next((g for k in range(62) if (g := oggi + datetime.timedelta(k)).day == int(m[1]) and g.weekday() == i), None)
            return [(g.year, g.month, g.day)] if g else []
    for parola in sorted(_OGGI, key=len, reverse=True) if oggi else ():
        if parola in t or parola in intero:
            g = oggi + datetime.timedelta(_OGGI[parola])
            return [(g.year, g.month, g.day)]
    for i, nomi in enumerate(_SETTIMANA if oggi else ()):
        if re.search(rf"\b(?:{nomi})", t):
            g = oggi + datetime.timedelta((i - oggi.weekday()) % 7 or 7)
            return [(g.year, g.month, g.day)]
    return []


def _data(anno: int, mese: int, giorno: int) -> datetime.date | None:
    try:
        return datetime.date(anno, mese, giorno)
    except ValueError:
        return None


def scritta(g: datetime.date) -> str:
    return f"{g.day:02d}/{g.month:02d}/{g.year}"


def _limite(testo) -> datetime.date | None:
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", str(testo or ""))
    return _data(int(m[1]), int(m[2]), int(m[3] or 1)) if m else None


def _limiti(dal, al) -> str:
    return (f"dal {scritta(dal)}" if dal else "") + (" " if dal and al else "") + (f"al {scritta(al)}" if al else "")


def giorno(testo, dal: str = "", al: str = "", oggi: datetime.date | None = None) -> tuple[datetime.date | None, str]:
    """(il giorno, che cosa si e' capito) per un campo che accetta date «dal»-«al»; (None, il perche') se non si puo'."""
    oggi, primo, ultimo = oggi or datetime.date.today(), _limite(dal), _limite(al)
    va = lambda g: bool(g) and not (primo and g < primo) and not (ultimo and g > ultimo)
    modi = _giorni(testo, oggi)
    if not modi:
        return None, f"In questo campo va una data come 25/12/2026: «{str(testo)[:40]}» non si capisce."
    fuori = None
    for anno, mese, g in modi:
        if anno is None:  # senza anno: il prossimo
            da = max(oggi, primo) if primo else oggi
            prossimo = next((x for x in (_data(da.year + i, mese, g) for i in range(9)) if x and x >= da), None)
            if va(prossimo):
                return prossimo, f"il prossimo: {scritta(prossimo)}"
            fuori = fuori or prossimo
            continue
        detto = _data(anno, mese, g)
        if va(detto):
            return detto, ""
        if detto and ultimo and detto > ultimo and re.search(r"(?<!\d)\d{1,2}\D\d{1,2}\D\d{2}(?!\d)", str(testo)) and va(_data(anno - 100, mese, g)):
            return _data(anno - 100, mese, g), ""  # «12/5/78»: una nascita
        fuori = fuori or detto
    if fuori and primo and fuori < primo and primo >= oggi - datetime.timedelta(400):  # quell'anno e' gia' passato: chi prenota parla del prossimo
        prossimo = next((x for x in (_data(primo.year + i, fuori.month, fuori.day) for i in range(2)) if x and x >= primo), None)
        if va(prossimo):
            return prossimo, f"il {scritta(fuori)} e' gia' passato e qui non si puo' scegliere: ho messo quello che viene, {scritta(prossimo)}"
    if not fuori:
        return None, f"«{str(testo)[:40]}» non e' un giorno che esiste: serve una data come 25/12/2026."
    return None, f"Qui si puo' scegliere solo una data {_limiti(primo, ultimo)}: il {scritta(fuori)} no. Non ho scritto niente."


_ORE_DETTE = {n: i for i, n in enumerate(("due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici"), 2)}


def orario(testo) -> str | None:
    """«20:30», «20.30», «20h30», «ore 20», «8:30 pm», «8 PM» -> «20:30»."""
    t = _piano(re.sub(r"\d{1,4}\s?[/\-]\s?\d{1,2}(?:\s?[/\-]\s?\d{2,4})?|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b", " ", str(testo or "")))
    t = re.sub(r"\b([ap])\.? ?m\b\.?", r"\1m", t)
    t = re.sub(r"\s*\b(?:di |della |del |de la |du |in the |am )?(?:sera|pomeriggio|evening|afternoon|abends?|nachmittags?|soir|apres-midi|tarde|noche)\b", "pm", t)
    t = re.sub(r"\s*\b(?:di |della |del |de la |du |in the |am )?(?:mattin[ao]|morning|morgens|matin|manana)\b", "am", t)
    t = re.sub(r"\bmezzogiorno\b|\bnoon\b|\bmidi\b|\bmediodia\b", "12:00", re.sub(r"\bmezzanotte\b|\bmidnight\b|\bminuit\b|\bmedianoche\b", "00:00", t))
    t = re.sub(r"\b(?<=alle )(%s)\b|\b(?<=ore )(%s)\b" % (("|".join(_ORE_DETTE),) * 2), lambda m: str(_ORE_DETTE[m[1] or m[2]]), t)
    t = re.sub(r"\ball'una\b", "alle 1", t)
    t = re.sub(r"\b(\d{1,2})(?::00)? e (mezz[ao]|un quarto|[1-5]\d)(?! (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic))\s*(am|pm)?", lambda m: f"{m[1]}:{ {'u': '15', 'm': '30'}.get(m[2][0], m[2]) }{m[3] or ''}", t)
    m = re.search(r"(?<!\d)(\d{1,2})\s?[:.h]\s?(\d{2})(?!\d)(?::\d{2})?\s*(am|pm)?", t) or re.search(r"(?<!\d)(\d{1,2})()\s?(?:h|uhr|uur)?\s?(am|pm)\b", t) \
        or re.search(r"(?:\bore|\balle|\bat|\bum|\ba las|\bas|\ba|\bkl\.?|\bo|\bom|^)\s*(\d{1,2})()()\s?(?:h|uhr|uur)?$", t)
    if not m:
        return None
    ore, minuti = int(m[1]), int(m[2] or 0)
    if m[3] and ore <= 12:
        ore = ore % 12 + (12 if m[3] == "pm" else 0)
    return f"{ore:02d}:{minuti:02d}" if ore < 24 and minuti < 60 else None


def nel_campo(tipo: str, testo, dal: str = "", al: str = "", oggi: datetime.date | None = None) -> tuple[str | None, str]:
    """(il valore come lo vuole il browser, una nota da dire) per un campo «date», «datetime-local», «time» o «month»; (None, il perche') se non si puo'."""
    if tipo == "time":
        ora = orario(testo)
        if not ora:
            return None, f"In questo campo va un orario come 14:30: «{str(testo)[:40]}» non si capisce."
        primo, ultimo = str(dal or "")[:5], str(al or "")[:5]
        if primo and ora < primo or ultimo and ora > ultimo and not (primo and ultimo < primo):
            return None, "Qui si puo' scegliere solo un orario" + (f" dalle {primo}" if primo else "") + (f" alle {ultimo}" if ultimo else "") + f": le {ora} no. Non ho scritto niente."
        return ora, ""
    if tipo == "month":
        t = _piano(testo)
        if m := re.search(r"\b(\d{4})-(\d{1,2})\b", t) or re.search(r"\b(\d{4})/(\d{1,2})\b", t):
            anno, mese = int(m[1]), int(m[2])
        elif m := re.search(r"\b(\d{1,2})[/.\- ](\d{4})\b", t):
            anno, mese = int(m[2]), int(m[1])
        elif (m := re.search(r"([^\W\d_]{3,})\.?\s*(?:de |del )?(\d{4})?", t)) and _che_mese(m[1]):
            mese, da = _che_mese(m[1]), oggi or datetime.date.today()
            anno = int(m[2]) if m[2] else da.year + (mese < da.month)
        else:
            g, perche = giorno(testo, "", "", oggi)
            if not g:
                return None, "In questo campo va un mese come 01/2027: «" + str(testo)[:40] + "» non si capisce."
            anno, mese = g.year, g.month
        return (f"{anno:04d}-{mese:02d}", "") if 1 <= mese <= 12 else (None, "In questo campo va un mese come 01/2027.")
    g, nota = giorno(testo, dal, al, oggi)
    if not g:
        return None, nota
    return g.isoformat() + (f"T{orario(testo) or '00:00'}" if tipo == "datetime-local" else ""), nota
