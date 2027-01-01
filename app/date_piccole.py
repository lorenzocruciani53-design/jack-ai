"""Date e ore con una risposta sola: «se qui sono le 9 che ore sono a New York?», «l'ultimo venerdì di marzo», «quando cambia l'ora?», «quanti giorni di ferie mi
servono dal 4 al 15 gennaio?» (1/1/2027). Le sa il programma, subito; come conti_piccoli.py, solo se la richiesta e' tutta qui. Le altre restano a tempo.py e all'AI."""
from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import da_stampare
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


def risposta(testo, adesso: datetime) -> str:
    """La risposta pronta, o "" se non e' una di queste, tutta intera. adesso: l'ora di chi scrive, col suo fuso."""
    if not isinstance(testo, str) or not 8 <= len(testo) <= 160:
        return ""
    t = re.sub(r"\s+", " ", testo.replace("’", "'")).strip(" ?!.,")
    t = re.sub(r"(?i)\A(?:(?:ehi|ciao|ok|scusa|senti|jack|per favore|mi dici|sai dirmi|dimmi|mi sai dire)[ ,]+)+|[ ,]+(?:per favore|grazie)\Z", "", t).strip(" ?!.,")
    try:
        return _fusi(t, adesso) or _nel_mese(t, adesso.date()) or _sul_calendario(t, adesso.date())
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
