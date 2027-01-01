"""Date e ore con una risposta sola: «se qui sono le 9 che ore sono a New York?», «l'ultimo venerdì di marzo», «quando cambia l'ora?», «quanti giorni di ferie mi
servono dal 4 al 15 gennaio?» (1/1/2027). Le sa il programma, subito; come conti_piccoli.py, solo se la richiesta e' tutta qui. Le altre restano a tempo.py e all'AI."""
from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import da_stampare
from .tempo import _pasqua as da_stampare_pasqua, anni_in_cifre
from .conti_esatti import _di_lavoro, _GIORNI, _MESI

_FUSI = {
    "Europe/London": "londra|edimburgo|inghilterra|regno unito|scozia|dublino|irlanda", "Europe/Lisbon": "lisbona|portogallo|porto", "Atlantic/Canary": "tenerife|canarie|gran canaria|fuerteventura|lanzarote",
    "Europe/Paris": "parigi|francia", "Europe/Madrid": "madrid|barcellona|spagna", "Europe/Berlin": "berlino|germania|monaco", "Europe/Athens": "atene|grecia", "Europe/Bucharest": "bucarest|romania",
    "Europe/Istanbul": "istanbul|turchia", "Europe/Moscow": "mosca", "Africa/Cairo": "il cairo|cairo|egitto|sharm el sheikh", "Africa/Casablanca": "marrakech|casablanca|marocco", "Africa/Johannesburg": "città del capo|johannesburg|sudafrica",
    "Asia/Dubai": "dubai|abu dhabi|emirati", "Asia/Kolkata": "india|nuova delhi|mumbai|new delhi", "Asia/Bangkok": "bangkok|thailandia|phuket", "Asia/Ho_Chi_Minh": "vietnam|hanoi", "Asia/Singapore": "singapore",
    "Asia/Makassar": "bali", "Asia/Shanghai": "pechino|cina|shanghai", "Asia/Hong_Kong": "hong kong", "Asia/Seoul": "seul|seoul|corea|corea del sud", "Asia/Tokyo": "tokyo|tokio|giappone|osaka|kyoto",
    "Australia/Sydney": "sydney|melbourne", "Australia/Perth": "perth", "Pacific/Auckland": "auckland|nuova zelanda", "Indian/Maldives": "maldive", "Indian/Mauritius": "mauritius",
    "America/New_York": "new york|miami|boston|washington|philadelphia|toronto|atlanta|orlando", "America/Chicago": "chicago|dallas|houston|new orleans", "America/Denver": "denver",
    "America/Los_Angeles": "los angeles|san francisco|las vegas|california|seattle|san diego", "Pacific/Honolulu": "honolulu|hawaii", "America/Mexico_City": "città del messico", "America/Cancun": "cancun",
    "America/Havana": "l'avana|cuba|avana", "America/Santo_Domingo": "santo domingo|punta cana", "America/Sao_Paulo": "san paolo|rio de janeiro|rio", "America/Argentina/Buenos_Aires": "buenos aires|argentina", "America/Lima": "lima|perù",
    "America/Bogota": "bogotà|colombia", "Africa/Nairobi": "kenya|nairobi|zanzibar|tanzania", "Europe/Rome": "roma|milano|italia|napoli|torino|firenze|bologna|palermo|venezia|bari|genova"}
_CITTA = {c: fuso for fuso, citta in _FUSI.items() for c in citta.split("|")}
_DOVE = "|".join(sorted(map(re.escape, _CITTA), key=len, reverse=True))
_QUI = r"qui(?: da noi)?|da noi|da me|qua"
_POSTO = rf"(?:(?:a|in|ad|alle|ai|al|di|da|negli) )?({_DOVE}|{_QUI})"
_ORA = r"(?:le |l'|la )?(\d{1,2}|una)(?:[:.](\d{2}))?"
_G = "|".join(g.replace("ì", "[iì]'?") for g in _GIORNI)
_M = "|".join(_MESI)
_QUALE = {"primo": 1, "prima": 1, "secondo": 2, "seconda": 2, "terzo": 3, "terza": 3, "quarto": 4, "quarta": 4, "ultimo": -1, "ultima": -1}


def _giorno(nome: str) -> int:
    return next(i for i, g in enumerate(_GIORNI) if g[:3] == nome.lower()[:3])


def _detta(d: date, oggi: date | None = None) -> str:
    return f"{_GIORNI[d.weekday()]} {d.day}{'°' if d.day == 1 else ''} {_MESI[d.month - 1]}" + (f" {d.year}" if oggi is None or d.year != oggi.year else "")


def _a(posto: str) -> str:
    bello = " ".join(p if p in ("del", "de", "el", "di") else p[:1].upper() + p[1:] for p in posto.lower().split())
    if posto.lower() in ("italia", "inghilterra", "regno unito", "scozia", "irlanda", "portogallo", "francia", "spagna", "germania", "grecia", "romania", "turchia", "egitto", "marocco", "sudafrica", "india", "thailandia", "vietnam",
                         "cina", "corea", "corea del sud", "giappone", "nuova zelanda", "california", "argentina", "perù", "colombia", "kenya", "tanzania"):
        return f"in {bello}"
    return {"canarie": "alle Canarie", "maldive": "alle Maldive", "hawaii": "alle Hawaii", "emirati": "negli Emirati", "il cairo": "al Cairo", "cairo": "al Cairo", "l'avana": "all'Avana", "avana": "all'Avana"}.get(posto.lower(), f"{'ad' if bello[0] == 'A' else 'a'} {bello}")


def _fusi(t: str, adesso: datetime) -> str:
    casa = adesso.tzinfo
    if casa is None:
        return ""
    fuso = lambda p: casa if re.fullmatch(_QUI, p, re.I) else ZoneInfo(_CITTA[p.lower()])
    dove = lambda p: "qui" if re.fullmatch(_QUI, p, re.I) else _a(p)
    if m := re.fullmatch(rf"(?i)che or[ae] (?:sono|è|fa|fanno)(?: adesso| ora| in questo momento)? {_POSTO}(?: adesso| ora| in questo momento)?", t):
        da, a, parte = None, m[1], adesso
    else:
        if m := re.fullmatch(rf"(?i)(?:se|quando) (?:{_POSTO} )?(?:sono|è) {_ORA}(?: {_POSTO})?,? che or[ae] (?:sono|è|fa|fanno) {_POSTO}", t):
            da, h, mm, a = m[1] or m[4] or "qui", m[2], m[3], m[5]
            if m[1] and m[4]:
                return ""
        elif m := re.fullmatch(rf"(?i)(?:(?:la |una )?(?:riunione|chiamata|partita|call|diretta) )?(?:alle |all')(\d{{1,2}}|una)(?:[:.](\d{{2}}))? (?:di|a|ora di) ({_DOVE}),? (?:a )?che or[ae] (?:sono|è) {_POSTO}", t):
            da, h, mm, a = m[3], m[1], m[2], m[4]
        else:
            return ""
        ora, minuti = 1 if h.lower() == "una" else int(h), int(mm or 0)
        if ora > 24 or minuti > 59:
            return ""
        parte = adesso.astimezone(fuso(da)).replace(hour=ora % 24, minute=minuti, second=0, microsecond=0)
    arriva = parte.astimezone(fuso(a))
    parte_da = parte if da else adesso
    minuti = round((arriva.utcoffset() - parte_da.utcoffset()).total_seconds() / 60)
    quanto = "la stessa ora" + (" di qui" if not da else "") if not minuti else f"{abs(minuti) // 60}{f' ore e {abs(minuti) % 60} minuti' if abs(minuti) % 60 else ' ora' if abs(minuti) == 60 else ' ore'} {'avanti' if minuti > 0 else 'indietro'}"
    salto = (arriva.date() - parte_da.date()).days
    return f"{dove(a)[:1].upper()}{dove(a)[1:]} {'adesso ' if da is None else ''}sono le **{arriva:%H:%M}**" + (" del giorno dopo" if salto > 0 else " del giorno prima" if salto < 0 else "") + f" ({quanto})."


def _cambio_ora(anno: int) -> tuple[date, date]:
    ultima = lambda mese: max(date(anno, mese, g) for g in range(25, 32) if date(anno, mese, g).weekday() == 6)
    return ultima(3), ultima(10)


def _nel_mese(t: str, oggi: date) -> str:
    def anno_di(mese: int, detto) -> int:
        return int(detto) if detto else oggi.year + (mese < oggi.month)
    if m := re.fullmatch(rf"(?i)(?:(?:che giorno|quand'?|quando|che data) ?(?:è|cade|sarà) |qual è )?(?:il |l'|la )?(primo|prima|secondo|seconda|terzo|terza|quarto|quarta|ultimo|ultima) ({_G}) (?:di|del mese di) ({_M})(?: (?:del )?(\d{{4}}))?(?: che giorno è| quando è| quando cade)?", t):
        mese, k, g = _MESI.index(m[3].lower()) + 1, _QUALE[m[1].lower()], _giorno(m[2])
        anno = anno_di(mese, m[4])
        quelli = [d for d in range(1, calendar.monthrange(anno, mese)[1] + 1) if date(anno, mese, d).weekday() == g]
        return f"È **{_detta(date(anno, mese, quelli[k if k < 0 else k - 1]), None)}**."
    if m := re.fullmatch(rf"(?i)quant[ie] ({_G}|domeniche|sabati) (?:ci sono|ha|cadono)?(?: in| a| ad| nel mese di| di)? ?({_M})(?: (?:del )?(\d{{4}}))?", t):
        mese, g = _MESI.index(m[2].lower()) + 1, _giorno(m[1])
        anno = anno_di(mese, m[3])
        quelli = [d for d in range(1, calendar.monthrange(anno, mese)[1] + 1) if date(anno, mese, d).weekday() == g]
        return f"Sono **{len(quelli)}**: {', '.join(map(str, quelli[:-1]))} e {quelli[-1]} {_MESI[mese - 1]} {anno}."
    if m := re.fullmatch(rf"(?i)quanti giorni (?:ha|ci sono(?: in| a| ad)?|dura)(?: il mese di)? ({_M})(?: (?:del )?(\d{{4}}))?", t):
        mese = _MESI.index(m[1].lower()) + 1
        if mese == 2 and not m[2]:
            return "**28**, e 29 negli anni bisestili."
        return f"**{calendar.monthrange(int(m[2] or 2027), mese)[1]} giorni**."
    return ""


def _sul_calendario(t: str, oggi: date) -> str:
    if re.fullmatch(r"(?i)(?:quando (?:si )?cambia|quando cambiamo|quando c'è il cambio del)(?: l'| dell')? ?ora(?: legale| solare)?(?: quest'anno)?|quando (?:torna|inizia|comincia|arriva|finisce|scatta) l'ora (?:legale|solare)", t):
        prossime = [(d, estate) for anno in (oggi.year, oggi.year + 1) for d, estate in zip(_cambio_ora(anno), (True, False)) if d >= oggi]
        if re.search(r"(?i)\bl'ora (?:legale|solare)", t):
            vuole = bool(re.search(r"(?i)legale", t)) != bool(re.search(r"(?i)finisce", t))
            prossime = [x for x in prossime if x[1] is vuole]
        d, estate = prossime[0]
        return (f"Nella notte fra sabato e **{_detta(d)}**: " + ("alle 2 si va alle 3, **un'ora avanti**. Si dorme un'ora in meno e comincia l'ora legale." if estate else "alle 3 si torna alle 2, **un'ora indietro**. Si dorme un'ora in più e torna l'ora solare."))
    if re.fullmatch(r"(?i)(?:in )?che settimana (?:dell'anno )?(?:siamo|è)(?: dell'anno)?(?: questa| oggi)?|in che settimana dell'anno siamo|che numero di settimana (?:è|siamo)", t):
        anno, settimana, _ = oggi.isocalendar()
        return f"È la settimana **{settimana}**" + (f" del {anno}" if anno != oggi.year else "") + ", contate da lunedì come nei calendari di lavoro."
    if m := re.fullmatch(rf"(?i)(?:quanti giorni di ferie (?:mi servono|devo (?:chiedere|prendere)|servono|ci vogliono|sono)|quante ferie (?:mi servono|devo prendere)) (?:per stare a casa )?dal(?:l')? ?(\d{{1,2}})(?:°)?(?: ({_M}))? al(?:l')? ?(\d{{1,2}}) ({_M})(?: (\d{{4}}))?", t):
        fine_mese, da_mese = _MESI.index(m[4].lower()) + 1, _MESI.index((m[2] or m[4]).lower()) + 1
        anno = int(m[5]) if m[5] else oggi.year
        try:
            a = date(anno, fine_mese, int(m[3]))
            if not m[5] and a < oggi:
                a = a.replace(year=anno + 1)
            da = date(a.year - (da_mese > fine_mese), da_mese, int(m[1]))
        except ValueError:
            return ""
        if not 0 <= (a - da).days <= 200:
            return ""
        feste: dict = {}
        giorni = [da + timedelta(k) for k in range((a - da).days + 1)]
        lavoro = [d for d in giorni if _di_lavoro(d, feste)]
        sabati = sum(d.weekday() == 5 and d not in da_stampare.feste(d.year) for d in giorni)
        saltate = [d for d in giorni if d.weekday() < 5 and d not in lavoro]
        return (f"**{len(lavoro)} giorni**, se lavori dal lunedì al venerdì" + (f" ({', '.join(_detta(d, d) for d in saltate)} {'è festa e non si conta' if len(saltate) == 1 else 'sono festa e non si contano'})" if saltate else "")
                + (f". Se lavori anche il sabato sono {len(lavoro) + sabati}." if sabati else "."))
    if m := re.fullmatch(r"(?i)(?:in che anno|quando) (?:compio|faccio|compirò|farò) (\d{2,3}) anni se sono (?:del|nat[oa] nel) (\d{4})", t):
        anno = int(m[2]) + int(m[1])
        return f"Nel **{anno}**." if 1900 <= int(m[2]) <= oggi.year else ""
    return ""


def _eta(t: str, oggi: date) -> str:
    if m := re.fullmatch(r"(?i)(?:se )?(?:(?:mi[ao] |il mio |la mia )?[a-zà-ÿ]{3,15} )?h[ao] (\d{1,3}) anni,? (?:in che|che|quale) anno (?:è|sono|sei) nat[oa]", t):
        n = oggi.year - int(m[1])
        return f"Nel **{n}** se quest'anno li ha già compiuti, altrimenti nel **{n - 1}**.".replace("li ha", "li hai" if re.search(r"(?i)sono nat", t) else "li ha") if 1 <= int(m[1]) <= 120 else ""
    if m := re.fullmatch(r"(?i)(?:se )?(?:io )?sono (?:nat[oa] nel|del) ((?:19|20)\d{2}),? (?:quanti anni ho|che età ho)|quanti anni ho se sono (?:nat[oa] nel|del) ((?:19|20)\d{2})", t):
        n = oggi.year - int(m[1] or m[2])
        return f"**{n}** se quest'anno li hai già compiuti, altrimenti **{n - 1}**." if 1 <= n <= 120 else ""
    if m := re.fullmatch(r"(?i)[^\d?]{0,40}\bnat[oa] nel (1\d{3}|20\d{2})[^\d?]{0,20}\bmort[oa] nel (1\d{3}|20\d{2}),? (?:quanti anni aveva|a quanti anni è mort[oa]|quanto ha vissuto|quanti anni ha vissuto)", t):
        n = int(m[2]) - int(m[1])
        return f"**{n}** se li aveva già compiuti quell'anno, altrimenti **{n - 1}**." if 1 <= n <= 122 else ""
    if m := re.fullmatch(r"(?i)(?:io )?ho (\d{1,2}) anni,? (?:tra|fra) quanti anni ne (?:avrò|faccio|compio|farò) (\d{2,3})", t):
        n = int(m[2]) - int(m[1])
        return f"Tra **{n} {'anno' if n == 1 else 'anni'}**, nel {oggi.year + n} o poco dopo: dipende da quando li compi." if 0 < n < 100 else ""
    if m := re.search(rf"(?i)\b(3[01]|29|30|31)(?: (?:di )?)({_M})\b(?: (\d{{4}}))?", t):
        g, mese = int(m[1]), _MESI.index(m[2].lower()) + 1
        lungo = 29 if mese == 2 and not m[3] else calendar.monthrange(int(m[3] or 2028), mese)[1]
        if g > lungo and re.match(r"(?i)(?:quant|che giorno|quando|in che)", t):
            quanti = f"{calendar.monthrange(int(m[3]), mese)[1]} giorni" if m[3] else "28 giorni, 29 negli anni bisestili" if mese == 2 else f"{lungo} giorni"
            return f"Il {g} {m[2].lower()}{' ' + m[3] if m[3] else ''} non esiste: {m[2].lower()} ha {quanti}."
    return ""


def risposta(testo, adesso: datetime) -> str:
    """La risposta pronta, o "" se non e' una di queste, tutta intera. adesso: l'ora di chi scrive, col suo fuso."""
    if not isinstance(testo, str) or not 8 <= len(testo) <= 160:
        return ""
    t = re.sub(r"\s+", " ", testo.replace("’", "'")).strip(" ?!.,")
    t = re.sub(r"(?i)\A(?:(?:ehi|ciao|ok|scusa|senti|jack|per favore|mi dici|sai dirmi|dimmi|mi sai dire)[ ,]+)+|[ ,]+(?:per favore|grazie)\Z", "", t).strip(" ?!.,")
    t = anni_in_cifre(t)
    if re.search(r"(?i)\banni\b", t):   # «ha novantadue anni»
        from .conti_detti import _parola
        t = re.sub(r"(?i)\b([a-zéù]{3,20})(?= anni\b)", lambda m: str(n) if (n := _parola(m[1].lower())) else m[0], t)
    try:
        return _fusi(t, adesso) or _nel_mese(t, adesso.date()) or _sul_calendario(t, adesso.date()) or _eta(t, adesso.date())
    except (KeyError, IndexError, OverflowError):   # un fuso che manca sul computer: ci pensa l'AI
        return ""


_GRAVIDANZA = re.compile(rf"(?i)\bultim[ae] (?:mestruazion[ei]|ciclo)\b[^\d?]{{0,25}}(\d{{1,2}})(?:°)? ({_M})(?: (\d{{4}}))?|\bultimo ciclo\b[^\d?]{{0,25}}(\d{{1,2}})(?:°)? ({_M})(?: (\d{{4}}))?")


def gravidanza(testo, oggi: date) -> str:
    """«Ultime mestruazioni il 10 novembre, quando nasce?»: 280 giorni da quel giorno, che e' sempre gia' passato."""
    m = _GRAVIDANZA.search(testo) if isinstance(testo, str) and len(testo) <= 600 else None
    if not m or not re.search(r"(?i)\b(?:incinta|gravidanza|nasc\w+|parto|settiman\w+|termine|dpp)\b", testo):
        return ""
    g, mese, anno = (m[1], m[2], m[3]) if m[1] else (m[4], m[5], m[6])
    try:
        d = date(int(anno) if anno else oggi.year, _MESI.index(mese.lower()) + 1, int(g))
        if not anno and d > oggi:
            d = d.replace(year=d.year - 1)
    except ValueError:
        return ""
    passati = (oggi - d).days
    if not 0 <= passati <= 300:
        return ""
    return (f"ultime mestruazioni {_detta(d)}: la data presunta del parto è {_detta(d + timedelta(280))} (280 giorni dopo), e oggi sono {passati // 7} settimane"
            + (f" e {passati % 7} {'giorno' if passati % 7 == 1 else 'giorni'}" if passati % 7 else "") + ". È una stima: la precisa il ginecologo con l'ecografia")


def volo(testo) -> str:
    """«Parto alle 13:10, volo di 11 ore e 20, fuso +7»: l'ora di arrivo e' quella di la', non quella di casa."""
    if not isinstance(testo, str) or len(testo) > 400 or not re.search(r"(?i)\bfuso\b", testo) or not re.search(r"(?i)\b(?:vol\w+|aereo|part\w+|atterr\w+)\b", testo):
        return ""
    parto = re.findall(r"(?i)\bpart\w+ (?:alle |all')(\d{1,2})(?:[:.](\d{2}))?", testo)
    dura = re.findall(r"(?i)\b(\d{1,2}) ore(?: e (\d{1,2})(?: minuti)?| e (mezz[ao]))?", testo)
    fuso = re.findall(r"(?i)\bfuso(?: orario)?(?: di| è di|:)? ?([+\-−]|più |meno )(\d{1,2})(?! ?[:.,]\d)", testo)
    if not len(parto) == len(dura) == len(fuso) == 1 or int(parto[0][0]) > 23 or int(fuso[0][1]) > 14:
        return ""
    avanti = int(fuso[0][1]) * (-1 if fuso[0][0].strip().lower() in "-−meno" and fuso[0][0].strip() not in "+" else 1)
    casa = datetime(2027, 1, 10, int(parto[0][0]), int(parto[0][1] or 0)) + timedelta(hours=int(dura[0][0]), minutes=30 if dura[0][2] else int(dura[0][1] or 0))
    la = casa + timedelta(hours=avanti)
    quando = lambda d: f"{d:%H:%M}" + {9: " del giorno prima", 10: "", 11: " del giorno dopo"}.get(d.day, " di due giorni dopo")
    return f"all'arrivo qui sono le {quando(casa)}; là, col fuso di {avanti:+d} ore, l'orologio segna le {quando(la)}"


_QUANDO = rf"(?:il |l'|dal |dall')?(\d{{1,2}})(?:°)?(?:[/.-](\d{{1,2}})(?:[/.-](\d{{4}}|\d{{2}}))?| ({_M})(?: (?:del )?(\d{{4}}))?)(?![\d/])"
_PASSATE = re.compile(r"(?i)\b(?:comprat\w+|acquistat\w+|arrivat\w+|ricevut\w+|consegnat\w+|pres[oa]|ritirat\w+|iniziat\w+|firmat\w+|notificat\w+)\b")


def _trova(m, k: int, oggi: date, passata: bool) -> date | None:
    """La data nei gruppi k..k+4 di _QUANDO. Senza l'anno: quella passata piu' vicina, o la prossima."""
    try:
        mese = int(m[k + 1]) if m[k + 1] else _MESI.index(m[k + 3].lower()) + 1
        anno = m[k + 2] or m[k + 4]
        d = date((int(anno) + (2000 if len(anno) == 2 else 0)) if anno else oggi.year, mese, int(m[k]))
        if not anno and passata and d > oggi:
            d = d.replace(year=d.year - 1)
        return d if anno or passata or d >= oggi else d.replace(year=d.year + 1)
    except ValueError:
        return None


def _piu(d: date, n: int, unita: str) -> date:
    u = unita[0].lower()
    if u in "gs":
        return d + timedelta(n * (7 if u == "s" else 1))
    mesi = d.year * 12 + d.month - 1 + n * (12 if u == "a" else 1)
    return date(mesi // 12, mesi % 12 + 1, min(d.day, calendar.monthrange(mesi // 12, mesi % 12 + 1)[1]))


_QUANTI = r"(\d{1,3}|un[oa']?|due|tre|quattro|cinque|sei|sette|dieci|quindici) ?(giorn[oi]|settiman[ae]|mes[ei]|ann[oi])"
_IN_CIFRE = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "dieci": 10, "quindici": 15}


def _quanti(x: str) -> int:
    return int(x) if x.isdigit() else 1 if x.lower().startswith("un") else _IN_CIFRE[x.lower()]


def scadenze_e_orari(testo, adesso: datetime) -> str:
    """Una data piu' o meno un tempo, le medicine ogni tante ore, un turno di notte. "" se non e' una di queste, da sola."""
    if not isinstance(testo, str) or not 8 <= len(testo) <= 200:
        return ""
    t, oggi = re.sub(r"\s+", " ", testo.replace("’", "'")), adesso.date()
    if (m := re.fullmatch(r"(?i)(?:il |un |faccio il |ho il )?turno (?:dalle |di notte )?(\d{1,2})(?:[:.](\d{2}))?(?: ?- ?| alle | a )(\d{1,2})(?:[:.](\d{2}))?,? (?:quante ore (?:sono|fa|faccio|dura)|quanto dura)[ ?.]*", t)) and int(m[1]) <= 24 and int(m[3]) <= 24:
        minuti = (int(m[3]) * 60 + int(m[4] or 0) - int(m[1]) * 60 - int(m[2] or 0)) % 1440
        return f"dalle {m[1]}{':' + m[2] if m[2] else ''} alle {m[3]}{':' + m[4] if m[4] else ''} sono {minuti // 60} ore" + (f" e {minuti % 60} minuti" if minuti % 60 else "") + (" (finisce il giorno dopo)" if int(m[3]) < int(m[1]) else "")
    lavorativi = re.search(r"(?i)\blavorativ\w+|\bferial\w+", t)
    date_dette = list(re.finditer(rf"(?i)(?<![\d/.,:]){_QUANDO}", t))
    if len(date_dette) == 1 and not lavorativi:
        passata = bool(_PASSATE.search(t))
        d = _trova(date_dette[0], 1, oggi, passata)
        senza = t[:date_dette[0].start()] + " # " + t[date_dette[0].end():]
        durate = list(re.finditer(rf"(?i)\b{_QUANTI}\b", senza))
        if d and re.search(r"(?i)\bogni\b", senza) and len(durate) == 1 and (k := re.search(r"(?i)\b(?:prossime|prime) (\d{1,2}) (?:date|volte|scadenze)|\b(\d{1,2}) (?:date|volte|scadenze)", senza)):
            n, quante = _quanti(durate[0][1]), int(k[1] or k[2])
            if 1 <= quante <= 30 and n:
                return f"a partire da {_detta(d)}, ogni {durate[0][0]}: " + "; ".join(_detta(_piu(d, n * i, durate[0][2])) for i in range(quante)) + " (la prima è il giorno di partenza)"
        elif d and len(durate) == 1 and not re.search(r"\d", re.sub(rf"(?i)\b{_QUANTI}\b", "", senza)):
            n, u = _quanti(durate[0][1]), durate[0][2]
            if re.search(r"(?i)\bprima (?:del|dell'|di|della)? ?(?:l'|il )?#", senza.replace("  ", " ")):
                return f"{durate[0][0]} prima di {_detta(d)}: {_detta(_piu(d, -n, u))}"
            if passata or re.search(r"(?i)#\s*(?:piu|più|\+)\s*(?:\d|un|due|tre)|\bdopo (?:il |l')?\s?#|\ba (?:partire |contare )?#|\bdal?\s*#|#\s*(?:dura|per|vale)", senza):
                return f"{durate[0][0]} dopo {_detta(d)}: {_detta(_piu(d, n, u))}"
    if date_dette:
        return ""
    if m := re.search(r"(?i)\bogni (\d{1,2}|due|tre|quattro|sei|otto|dodici) ore\b", t):
        ogni = {"due": 2, "tre": 3, "quattro": 4, "sei": 6, "otto": 8, "dodici": 12}.get(m[1].lower()) or int(m[1])
        resto = t[:m.start()] + " " + t[m.end():]
        prima = re.findall(r"(?i)\b(?:dalle|alle) (?:ore )?(\d{1,2})(?:[:.](\d{2}))?\b", resto)
        if ogni in (2, 3, 4, 6, 8, 12) and len(prima) == 1 and len(re.findall(r"\d+", resto)) == 1 + bool(prima[0][1]) and int(prima[0][0]) < 24 and not re.search(r"(?i)\b(?:terza|quarta|quinta|ultima|ennesima|saltat\w+|dimenticat\w+)\b", resto):
            inizio = datetime(2027, 1, 1, int(prima[0][0]) + (12 if re.search(r"(?i)\bdi sera\b|\bdel pomeriggio\b", resto) and int(prima[0][0]) < 12 else 0), int(prima[0][1] or 0))
            return f"ogni {ogni} ore: {', '.join(f'{inizio + timedelta(hours=ogni * k):%H:%M}' for k in range(24 // ogni))}, e poi di nuovo alle {inizio:%H:%M}; sono {24 // ogni} volte al giorno"
    if m := re.search(rf"(?i)\b(?:quando (?:è|cade|inizia|viene)|che giorno è) (?:il )?(carnevale|martedì grasso|giovedì grasso|le ceneri|mercoledì delle ceneri|(?:la )?pentecoste|(?:l')?ascensione)(?: (?:nel |del )?(\d{{4}}))?", t):
        anno = int(m[2]) if m[2] else oggi.year
        if 1900 < anno < 2100:
            quale = lambda a: da_stampare_pasqua(a) + timedelta({"g": -52, "c": -46}.get("g" if m[1].lower().startswith("gio") else "c" if "ceneri" in m[1].lower() else "", 49 if "pentec" in m[1].lower() else 39 if "ascens" in m[1].lower() else -47))
            d = quale(anno)
            if not m[2] and d < oggi:
                d = quale(anno + 1)
            extra = f"; il giovedì grasso è {_detta(d - timedelta(5))}, le Ceneri {_detta(d + timedelta(1))} (a Milano il carnevale finisce il sabato dopo, {_detta(d + timedelta(4))})" if m[1].lower() in ("carnevale", "martedì grasso") else ""
            return f"{'martedì grasso' if extra else m[1]}: {_detta(d)}{extra}"
    return ""
