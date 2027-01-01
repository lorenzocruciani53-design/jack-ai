"""Le domande a cui risponde il programma, senza chiamare nessuna AI (26/12/2026).

«Che ore sono a Tokyo?» costava 6.400 token e qualche secondo, per una cosa che un orologio sa gia'. Qui ci sono: l'ora qui e nelle citta', la data, quanto manca a un
giorno, le conversioni, il cambio delle monete (Banca Centrale Europea), il tempo che fa in una citta', i promemoria detti con giorno e ora precisi, le spese da segnare,
dove l'utente ha messo le sue cose.

La regola: si risponde solo se la frase INTERA e' una di queste, scritta in italiano e con tutto quello che serve. Una parola in piu', un'ora che puo' essere del mattino
o della sera, un posto con due fusi, un servizio che non risponde: None, e ci pensa l'AI come sempre. Meglio lasciarne passare una che capirne male una."""
from __future__ import annotations

import asyncio
import re
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from . import campi, cielo, conti_detti, quotidiano, strumenti, tempo

ASPETTA = 4.0   # secondi, per il cambio e per il tempo: se il servizio tace, risponde l'AI

_PRIMA = re.compile(r"^(?:(?:ehi|ciao|ok|okay|allora|senti|scusa|scusami|jack|per favore|mi (?:sai dire|dici|diresti|puoi dire)|sai dirmi|sapresti dirmi|dimmi|puoi dirmi|potresti dirmi|mi ricordi|toglimi una curiosita:?|domanda veloce:?|secondo te|sai)[ ,]+)+")
_DOPO = re.compile(r"(?:[ ,]+(?:per favore|per piacere|grazie(?: mille)?|jack|esattamente|di preciso|precisamente))+$")


def _domanda(testo: str) -> str:
    t = re.sub(r"[?!.\s]+$", "", campi._piatto(testo))
    for _ in range(2):
        t = re.sub(r"[?!.,\s]+$", "", _DOPO.sub("", _PRIMA.sub("", t)))
    return t


# ----------------------------------------------------------------------------------------------------------- ora e data
# Solo posti con un'ora sola: Stati Uniti, Russia, Australia, Canada e Brasile ne hanno piu' d'una, e li' risponde l'AI.
_FUSI = {
    "Europe/Rome": "italia roma milano napoli torino", "Europe/London": "londra inghilterra|regno unito|gran bretagna|scozia|edimburgo|manchester", "Europe/Dublin": "dublino irlanda",
    "Europe/Paris": "parigi francia nizza marsiglia lione", "Europe/Madrid": "madrid barcellona siviglia valencia ibiza maiorca", "Atlantic/Canary": "tenerife canarie fuerteventura lanzarote|gran canaria",
    "Europe/Lisbon": "lisbona porto portogallo", "Europe/Berlin": "berlino germania monaco amburgo francoforte|monaco di baviera", "Europe/Vienna": "vienna austria", "Europe/Zurich": "zurigo svizzera ginevra lugano",
    "Europe/Brussels": "bruxelles belgio", "Europe/Amsterdam": "amsterdam olanda|paesi bassi", "Europe/Copenhagen": "copenaghen danimarca", "Europe/Stockholm": "stoccolma svezia", "Europe/Oslo": "oslo norvegia",
    "Europe/Helsinki": "helsinki finlandia", "Atlantic/Reykjavik": "reykjavik islanda", "Europe/Athens": "atene grecia creta mykonos santorini", "Europe/Bucharest": "bucarest romania", "Europe/Sofia": "sofia bulgaria",
    "Europe/Budapest": "budapest ungheria", "Europe/Warsaw": "varsavia cracovia polonia", "Europe/Prague": "praga|repubblica ceca", "Europe/Tirane": "tirana albania", "Europe/Zagreb": "zagabria croazia",
    "Europe/Malta": "malta", "Europe/Kyiv": "kiev ucraina", "Europe/Moscow": "mosca", "Europe/Istanbul": "istanbul turchia ankara", "Africa/Cairo": "cairo|il cairo|egitto|sharm el sheikh|marsa alam", "Africa/Casablanca": "marocco casablanca marrakech",
    "Africa/Tunis": "tunisi tunisia", "Africa/Nairobi": "nairobi kenya", "Africa/Johannesburg": "johannesburg|citta del capo|sudafrica|sud africa", "Africa/Lagos": "nigeria lagos", "Africa/Dakar": "dakar senegal",
    "Indian/Mauritius": "mauritius", "Indian/Maldives": "maldive", "Asia/Dubai": "dubai|abu dhabi|emirati|emirati arabi", "Asia/Riyadh": "riad riyad|arabia saudita", "Asia/Qatar": "doha qatar", "Asia/Jerusalem": "gerusalemme israele|tel aviv",
    "Asia/Tehran": "teheran iran", "Asia/Karachi": "pakistan karachi", "Asia/Kolkata": "india mumbai|nuova delhi|delhi|calcutta", "Asia/Dhaka": "bangladesh dacca", "Asia/Colombo": "sri lanka", "Asia/Bangkok": "bangkok tailandia thailandia phuket",
    "Asia/Ho_Chi_Minh": "vietnam|ho chi minh|hanoi", "Asia/Singapore": "singapore", "Asia/Kuala_Lumpur": "kuala lumpur|malesia", "Asia/Makassar": "bali", "Asia/Jakarta": "giacarta jakarta", "Asia/Manila": "filippine manila",
    "Asia/Shanghai": "cina pechino shanghai", "Asia/Hong_Kong": "hong kong", "Asia/Taipei": "taiwan taipei", "Asia/Seoul": "seul seoul|corea del sud|corea", "Asia/Tokyo": "tokyo tokio giappone osaka kyoto",
    "Australia/Sydney": "sydney melbourne", "Australia/Brisbane": "brisbane", "Australia/Perth": "perth", "Pacific/Auckland": "auckland|nuova zelanda", "America/New_York": "new york|boston|miami|washington|philadelphia|orlando",
    "America/Toronto": "toronto montreal", "America/Chicago": "chicago houston dallas|new orleans", "America/Denver": "denver", "America/Los_Angeles": "los angeles|san francisco|las vegas|seattle|san diego|california", "America/Vancouver": "vancouver",
    "Pacific/Honolulu": "honolulu hawaii", "America/Havana": "cuba|l'avana|avana", "America/Santo_Domingo": "santo domingo|repubblica dominicana", "America/Mexico_City": "citta del messico", "America/Cancun": "cancun",
    "America/Bogota": "bogota colombia", "America/Lima": "lima peru", "America/Sao_Paulo": "san paolo|rio de janeiro|rio", "America/Argentina/Buenos_Aires": "buenos aires|argentina", "America/Caracas": "caracas venezuela",
}


def _voci(testo: str) -> list[str]:
    """«londra inghilterra|regno unito»: le parole sole sono divise da uno spazio, i nomi di piu' parole dalla riga."""
    pezzi = testo.split("|")
    if len(pezzi) == 1:
        return [testo] if testo in _COMPOSTI else testo.split()
    return [v for i, p in enumerate(pezzi) for v in ([p] if i or p in _COMPOSTI else p.split())]


_COMPOSTI = frozenset(("sri lanka", "hong kong", "kuala lumpur", "citta del messico", "new york", "los angeles", "santo domingo", "san paolo", "buenos aires"))
_DOVE = {v: fuso for fuso, testo in _FUSI.items() for v in _voci(testo)}
_ORA_QUI = re.compile(r"che or[ae] (?:sono|e|fa|si e fatta|abbiamo)(?: (?:adesso|ora|qui))?|(?:adesso |ora )che or[ae] (?:sono|e)")
_ORA_LA = re.compile(r"(?:adesso |ora )?che or[ae] (?:sono|e|fa|fanno)(?: (?:adesso|ora))? (?:a|ad|in|nel|nelle|negli|alle|al) (?P<p>[a-z' ]{3,24}?)(?: (?:adesso|ora|in questo momento))?")
_SE_QUI = re.compile(r"(?:se |quando )?(?:qui|da me|da noi|in italia) (?:sono|e|fossero) (?:le |l')(?P<h>\d{1,2})(?:[:.](?P<m>\d{2}))?,? (?:a|ad|in) (?P<p>[a-z' ]{3,24}?) (?:che or[ae] (?:sono|e|fa|fanno|sarebbero)|quanto fa)")
_DATA = re.compile(r"(?:che (?:giorno(?: della settimana)?|data) (?:e|era|sara)|quanti ne abbiamo|che giorno abbiamo)(?: (?P<q>oggi|domani|dopodomani|ieri|l'altro ieri|avantieri))?")
_SCARTI = {"oggi": 0, "domani": 1, "dopodomani": 2, "ieri": -1, "l'altro ieri": -2, "avantieri": -2}
_ANNO = re.compile(r"in che (anno|mese) siamo")
_QUANTO_MANCA = re.compile(r"(?:quant[oi](?: giorni)? manca(?:no)?|quanti giorni (?:manca(?:no)?|ci sono)|tra quanti giorni (?:e|cade|arriva)|fra quanti giorni (?:e|cade|arriva)) (?:all'|alla |al |a |per )?(?P<d>.{4,30})")
_CHE_GIORNO_CADE = re.compile(r"(?:(?:in )?che giorno (?:della settimana )?(?:e|cade|viene|sara|capita)|quando (?:e|cade|viene|sara|capita)) (?:il |l'|la )?(?P<d>.{4,30})")


def _maiuscole(nome: str) -> str:
    return " ".join(p if p in ("di", "del", "de", "el") else p[:1].upper() + p[1:] for p in nome.split())


def _ora(t: datetime, vocale: bool) -> str:
    if not vocale:
        return f"**{t:%H:%M}**"
    # A voce «l'1» si legge «l'uno», e «le 0 e 5» non lo dice nessuno.
    return {0: "mezzanotte", 1: "una"}.get(t.hour, str(t.hour)) + (f" e {t.minute}" if t.minute else " in punto")


def _verbo(t: datetime, vocale: bool) -> str:
    return "è l'" if t.hour == 1 else "è " if vocale and not t.hour else "sono le "


def _sono_le(t: datetime, vocale: bool) -> str:
    verbo = _verbo(t, vocale)
    return verbo[0].upper() + verbo[1:] + _ora(t, vocale)


def _forte(testo: str, vocale: bool) -> str:
    return testo if vocale else f"**{testo}**"


def _una_data(testo: str, oggi: date) -> date | None:
    """La data, se il pezzo e' una data e nient'altro."""
    dette = [d for d in tempo._date(testo, oggi) if d[3] in ("precisa", "senza anno")]
    if len(dette) != 1 or testo[:dette[0][0]].strip() or testo[dette[0][1]:].strip():
        return None
    return dette[0][2]


def _giorni(n: int) -> str:
    return "1 giorno" if n == 1 else f"{n} giorni"


def orologio(t: str, adesso: datetime, vocale: bool = False) -> str:
    """L'ora, la data, quanto manca. t: la domanda gia' ripulita (_domanda). "" se non e' una di queste."""
    if _ORA_QUI.fullmatch(t):
        return _sono_le(adesso, vocale) + "."
    if m := _ORA_LA.fullmatch(t):
        fuso = _DOVE.get(m["p"].strip())
        if not fuso:
            return ""
        la = adesso.astimezone(ZoneInfo(fuso))
        scarto = round((la.utcoffset() - adesso.utcoffset()).total_seconds() / 60)
        giorno = (la.date() - adesso.date()).days
        prep = re.search(r"(?:adesso|ora|sono|e|fa|fanno) (a|ad|in|nel|nelle|negli|alle|al) " + re.escape(m["p"].strip()), t)[1]
        detto = f"{prep[:1].upper()}{prep[1:]} {_maiuscole(m['p'].strip())} {_verbo(la, vocale)}{_ora(la, vocale)}"
        if giorno:
            detto += f" di {'domani' if giorno > 0 else 'ieri'}, {tempo.GIORNI[la.weekday()]} {la.day} {tempo.MESI[la.month - 1]}"
        if not scarto:
            return detto + ", la stessa ora che c'è da te."
        ore, minuti = divmod(abs(scarto), 60)
        quanto = " e ".join(x for x in ((f"{ore} or{'a' if ore == 1 else 'e'}" if ore else ""), (f"{minuti} minuti" if minuti else "")) if x)
        return f"{detto}: {quanto} {'avanti' if scarto > 0 else 'indietro'} rispetto a te."
    if m := _SE_QUI.fullmatch(t):   # «se qui sono le 15 a new york che ore sono»
        fuso, ore, minuti = _DOVE.get(m["p"].strip()), int(m["h"]), int(m["m"] or 0)
        if not fuso or ore > 24 or minuti > 59:
            return ""
        qui = adesso.replace(hour=ore % 24, minute=minuti, second=0, microsecond=0)
        la = qui.astimezone(ZoneInfo(fuso))
        giorno = (la.date() - qui.date()).days
        return f"A {_maiuscole(m['p'].strip())} {_verbo(la, vocale)}{_ora(la, vocale)}" + (f" del giorno {'dopo' if giorno > 0 else 'prima'}" if giorno else "") + "."
    oggi = adesso.date()
    if m := _DATA.fullmatch(t):
        quale = m["q"] or "oggi"
        n = _SCARTI[quale]
        verbo = "è" if n == 0 else "sarà" if n > 0 else "era"
        nome = {"avantieri": "L'altro ieri"}.get(quale, quale[:1].upper() + quale[1:])
        return f"{nome} {verbo} {_forte(tempo.giorno_scritto(oggi + timedelta(days=n)), vocale)}."
    if m := _ANNO.fullmatch(t):
        return f"Siamo nel {_forte(str(oggi.year), vocale)}." if m[1] == "anno" else f"Siamo a {_forte(tempo.MESI[oggi.month - 1], vocale)} {oggi.year}."
    for forma in (_QUANTO_MANCA, _CHE_GIORNO_CADE):
        if not (m := forma.fullmatch(t)) or (g := _una_data(m["d"], oggi)) is None:
            continue
        n = (g - oggi).days
        scritta = tempo.giorno_scritto(g)
        if n == 0:
            return f"È oggi, {scritta}."
        if forma is _CHE_GIORNO_CADE:
            quanto = f": tra {_giorni(n)}" if n > 0 else ""
            return f"{'È' if n > 0 else 'Era'} {_forte(scritta, vocale)}{quanto}."
        if n < 0:
            return ""
        settimane, resto = divmod(n, 7)
        dettaglio = "" if n < 14 or vocale else f" ({settimane} settimane{f' e {_giorni(resto)}' if resto else ''})"
        return f"{'Manca' if n == 1 else 'Mancano'} {_forte(_giorni(n), vocale)}{dettaglio}: è {scritta}."
    return ""


# ---------------------------------------------------------------------------------------------------------- conversioni
# (che cosa misura, quanto vale nell'unita' di base, come si scrive). I galloni no: quello inglese e quello americano sono diversi.
_UNITA: dict[str, tuple[str, float, str]] = {}


def _metti(cosa: str, vale: float, scritta: str, *nomi: str) -> None:
    for n in nomi:
        _UNITA[n] = (cosa, vale, scritta)


_metti("lungo", 1, "metri", "m", "mt", "metri", "metro")
_metti("lungo", 1000, "km", "km", "chilometri", "chilometro")
_metti("lungo", 0.01, "cm", "cm", "centimetri", "centimetro")
_metti("lungo", 0.001, "mm", "mm", "millimetri", "millimetro")
_metti("lungo", 1609.344, "miglia", "miglia", "miglio")
_metti("lungo", 1852, "miglia nautiche", "miglia nautiche", "miglia marine", "miglio nautico")
_metti("lungo", 0.3048, "piedi", "piedi", "piede", "ft", "feet")
_metti("lungo", 0.0254, "pollici", "pollici", "pollice", "inch", "inches")
_metti("lungo", 0.9144, "iarde", "iarde", "iarda", "yard", "yards")
_metti("potente", 1, "kW", "kw", "kilowatt", "chilowatt")
_metti("potente", 0.73549875, "cavalli", "cavalli", "cavallo", "cv")
_metti("pesa", 1, "grammi", "g", "gr", "grammi", "grammo")
_metti("pesa", 1000, "kg", "kg", "chili", "chilo", "chilogrammi", "chilogrammo")
_metti("pesa", 100, "etti", "etti", "etto", "hg")
_metti("pesa", 0.001, "mg", "mg", "milligrammi", "milligrammo")
_metti("pesa", 100_000, "quintali", "quintali", "quintale")
_metti("pesa", 1_000_000, "tonnellate", "tonnellate", "tonnellata")
_metti("pesa", 453.59237, "libbre", "libbre", "libbra", "lb", "lbs", "pounds")
_metti("pesa", 28.349523125, "once", "once", "oncia", "oz")
_metti("tiene", 1, "litri", "l", "lt", "litri", "litro")
_metti("tiene", 0.1, "dl", "dl", "decilitri", "decilitro")
_metti("tiene", 0.01, "cl", "cl", "centilitri", "centilitro")
_metti("tiene", 0.001, "ml", "ml", "millilitri", "millilitro")
_metti("tiene", 1000, "metri cubi", "metri cubi", "metro cubo", "mc")
_metti("largo", 1, "metri quadri", "mq", "metri quadri", "metri quadrati", "metro quadro", "metro quadrato")
_metti("largo", 10_000, "ettari", "ettari", "ettaro")
_metti("largo", 1_000_000, "km quadrati", "kmq", "chilometri quadrati", "chilometri quadri")
_metti("largo", 4046.8564224, "acri", "acri", "acro")
_metti("corre", 1, "km/h", "km/h", "kmh", "km orari", "chilometri orari", "chilometri all'ora", "km all'ora")
_metti("corre", 1.609344, "miglia orarie", "mph", "miglia orarie", "miglia all'ora")
_metti("corre", 3.6, "metri al secondo", "m/s", "metri al secondo")
_metti("corre", 1.852, "nodi", "nodi", "nodo")
_metti("scalda", 0, "°C", "°c", "c", "gradi celsius", "gradi centigradi", "celsius", "centigradi", "gradi c")
for _n, _v, _s, *_altri in ((100_000, "bar", "bar"), (100, "mbar", "mbar", "millibar"), (100, "hPa", "hpa", "hectopascal", "ettopascal"), (1, "Pa", "pa", "pascal"), (6894.757293, "psi", "psi"), (101_325, "atm", "atm", "atmosfere", "atmosfera"), (133.322387, "mmHg", "mmhg")):
    _metti("preme", _n, _v, _s, *_altri)
_metti("scalda", 1, "°F", "°f", "f", "gradi fahrenheit", "fahrenheit", "gradi f")
_metti("scalda", 2, "K", "kelvin", "gradi kelvin")
_NOMI = "|".join(sorted(map(re.escape, _UNITA), key=len, reverse=True))
_VERSO = r"(?:in|a|sono|fanno|equivalgono a|corrispondono a)"
_N = r"(?P<n>-?\d{1,3}(?:\.\d{3})+(?:,\d{1,4})?|-?\d{1,9}(?:[.,]\d{1,4})?|un|una)"
_CONVERTE = (re.compile(rf"(?:quant[oiae] (?:sono|fanno|fa|e|vale|valgono|corrispondono(?: a)?)|converti(?:mi)?|trasforma(?:mi)?|a quant[oiae] (?:corrispondono|equivalgono))? ?{_N} ?(?P<da>{_NOMI}) in (?P<a>{_NOMI})"),
             re.compile(rf"{_N} ?(?P<da>{_NOMI}) (?:quant[oiae] (?:sono|fanno) in|quant[oiae]) (?P<a>{_NOMI})(?: (?:sono|fanno))?"),
             re.compile(rf"quant[oiae] (?P<a>{_NOMI}) {_VERSO} {_N} ?(?P<da>{_NOMI})"))


def _quanto(m: re.Match) -> float:
    return 1.0 if m["n"] in ("un", "una") else -conti_detti._num(m["n"][1:]) if m["n"][0] == "-" else conti_detti._num(m["n"])


def conversione(t: str, vocale: bool = False) -> str:
    """«5 miglia in km», «quanti etti sono 350 grammi». "" se non e' una conversione, o se le due misure non sono della stessa cosa."""
    c = conti_detti.cifre(t)
    m = next((m for forma in _CONVERTE if (m := forma.fullmatch(c))), None)
    if not m:
        return ""
    (cosa, da, scritta), (altra, a, in_che) = _UNITA[m["da"]], _UNITA[m["a"]]
    if cosa != altra or scritta == in_che:
        return ""
    n = _quanto(m)
    if cosa == "scalda":
        celsius = n if da == 0 else (n - 32) * 5 / 9 if da == 1 else n - 273.15
        if celsius < -273.15:
            return ""
        v = celsius if a == 0 else celsius * 9 / 5 + 32 if a == 1 else celsius + 273.15
    elif n < 0:
        return ""
    else:
        v = n * da / a
    if vocale:
        scritta, in_che = (_A_VOCE.get(x, x) for x in (scritta, in_che))
    prima, dopo = conti_detti.scritto(n, 4), conti_detti.scritto(v, 1 if cosa == "scalda" else 2)
    esatto = abs(v - float(dopo.replace(".", "").replace(",", "."))) <= 1e-9 * abs(v)   # quello scritto e' il valore preciso, o arrotondato?
    scritta, in_che = (_UNO.get(x, x) if quanti == "1" else x for x, quanti in ((scritta, prima), (in_che, dopo)))
    return f"{prima} {scritta} {'corrisponde a' if prima == '1' else 'sono'}{'' if esatto else ' circa'} {_forte(f'{dopo} {in_che}', vocale)}."


_A_VOCE = {"km": "chilometri", "cm": "centimetri", "mm": "millimetri", "kg": "chili", "mg": "milligrammi", "dl": "decilitri", "cl": "centilitri", "ml": "millilitri", "km/h": "chilometri orari",
           "km quadrati": "chilometri quadrati", "°C": "gradi", "°F": "gradi Fahrenheit", "K": "kelvin"}
# «1 miglio», non «1 miglia» (26/12/2026).
_UNO = {"metri": "metro", "miglia": "miglio", "miglia nautiche": "miglio nautico", "piedi": "piede", "pollici": "pollice", "iarde": "iarda", "grammi": "grammo", "etti": "etto", "quintali": "quintale",
        "tonnellate": "tonnellata", "libbre": "libbra", "once": "oncia", "litri": "litro", "metri cubi": "metro cubo", "metri quadri": "metro quadro", "ettari": "ettaro", "acri": "acro",
        "miglia orarie": "miglio orario", "metri al secondo": "metro al secondo", "nodi": "nodo", "chilometri": "chilometro", "centimetri": "centimetro", "millimetri": "millimetro", "chili": "chilo",
        "milligrammi": "milligrammo", "decilitri": "decilitro", "centilitri": "centilitro", "millilitri": "millilitro", "chilometri orari": "chilometro orario", "chilometri quadrati": "chilometro quadrato",
        "gradi": "grado", "gradi Fahrenheit": "grado Fahrenheit"}


# --------------------------------------------------------------------------------------------------------------- monete
_MONETE = {"EUR": ("euro", "€"), "USD": ("dollari", "dollaro", "dollari americani", "dollaro americano", "usd", "$"), "GBP": ("sterline", "sterlina", "gbp", "£"), "JPY": ("yen",),
           "CHF": ("franchi svizzeri", "franco svizzero", "franchi", "chf"), "CAD": ("dollari canadesi", "dollaro canadese"), "AUD": ("dollari australiani", "dollaro australiano"),
           "SEK": ("corone svedesi", "corona svedese"), "NOK": ("corone norvegesi", "corona norvegese"), "DKK": ("corone danesi", "corona danese"), "CZK": ("corone ceche", "corona ceca"),
           "PLN": ("zloty",), "HUF": ("fiorini ungheresi", "fiorino ungherese"), "CNY": ("yuan", "renminbi"), "TRY": ("lire turche", "lira turca"), "INR": ("rupie indiane", "rupia indiana"),
           "BRL": ("real brasiliani", "reais"), "THB": ("baht", "bath"), "RON": ("lei rumeni", "leu rumeno")}
_CODICE = {n: c for c, nomi in _MONETE.items() for n in nomi}
_MON = "|".join(sorted(map(re.escape, _CODICE), key=len, reverse=True))
_CAMBIA = (re.compile(rf"(?:quant[oi] (?:sono|fanno|fa|e|vale|valgono)|converti(?:mi)?|cambia(?:mi)?)? ?{_N} ?(?P<da>{_MON}) in (?P<a>{_MON})"),
           re.compile(rf"quant[oi] (?P<a>{_MON}) (?:sono|fanno|valgono) {_N} ?(?P<da>{_MON})"),
           re.compile(rf"(?:quanto vale|a quanto sta|a quanto e) (?P<n>un|una|il|la|lo) (?P<da>{_MON})(?: (?:in (?P<a>{_MON})|oggi|adesso))?"))
_TASSI: dict[tuple[str, str], tuple[float, float, str]] = {}   # (da, a) -> (quando l'abbiamo chiesto, tasso, giorno della BCE)


async def _tasso(da: str, a: str) -> tuple[float, str] | None:
    c = _TASSI.get((da, a))
    if c and time.monotonic() - c[0] < 3600:
        return c[1], c[2]
    async with httpx.AsyncClient(timeout=ASPETTA) as client:
        r = await client.get("https://api.frankfurter.dev/v1/latest", params={"base": da, "symbols": a})
        r.raise_for_status()
        d = r.json()
    tasso, giorno = float(d["rates"][a]), str(d["date"])
    _TASSI[(da, a)] = (time.monotonic(), tasso, giorno)
    return tasso, giorno


async def cambio(t: str, vocale: bool = False) -> str:
    """«100 dollari in euro», col cambio della Banca Centrale Europea. "" se non e' questo, o se il servizio non risponde."""
    c = conti_detti.cifre(t)
    m = next((m for forma in _CAMBIA if (m := forma.fullmatch(c))), None)
    if not m:
        return ""
    da, a = _CODICE[m["da"]], _CODICE[m["a"] or "euro"]
    n = 1.0 if m["n"] in ("un", "una", "il", "la", "lo") else _quanto(m)
    if da == a or n <= 0:
        return ""
    try:
        tasso, giorno = await asyncio.wait_for(_tasso(da, a), ASPETTA)
        g = date.fromisoformat(giorno)
    except Exception:  # noqa: BLE001 - servizio fermo o risposta strana: ci pensa l'AI
        return ""
    v = n * tasso
    nome = lambda cod, quanti: _MONETE[cod][1] if quanti == 1 and len(_MONETE[cod]) > 1 and cod != "EUR" else _MONETE[cod][0]  # noqa: E731
    detto = f"{conti_detti.scritto(n)} {nome(da, n)} {'è' if n == 1 else 'sono'} {_forte(f'{conti_detti.scritto(v)} {nome(a, 0)}', vocale)}"
    return detto + (f", col cambio della Banca Centrale Europea del {g.day} {tempo.MESI[g.month - 1]}." if vocale else
                    f".\n\nÈ il cambio della Banca Centrale Europea del {g.day} {tempo.MESI[g.month - 1]} {g.year}: in banca, con la carta o agli sportelli di cambio di solito si paga qualcosa in più.")


# ------------------------------------------------------------------------------------------------------- il tempo che fa
_GIORNO = r"(?:oggi|domani|dopodomani|adesso|ora|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)"
_METEO = re.compile(rf"(?:(?:che|com'e il|come sara il) tempo(?: (?:fa|fara|c'e|ci sara))?|(?:il )?meteo|(?:le )?previsioni(?: del tempo| meteo)?)(?: (?P<g1>{_GIORNO}))?(?: (?:a|ad|in|di|per))? (?P<p>[a-z' -]{{3,30}}?)(?: (?P<g2>{_GIORNO}))?")


async def che_tempo_fa(domanda: str, t: str, adesso: datetime, vocale: bool = False) -> str:
    """«Che tempo fa domani a Pisa?»: solo per i posti che si conoscono e solo se il servizio trova proprio quello."""
    m = _METEO.fullmatch(t)
    if not m or m["g1"] and m["g2"]:
        return ""
    posto = m["p"].strip()
    if posto not in cielo._POSTI or posto in cielo._INTORNO or campi._piatto(cielo.dove(domanda) or posto) != posto:   # una regione non ha un tempo solo
        return ""
    quale, oggi = m["g1"] or m["g2"] or "oggi", adesso.date()
    if quale in ("oggi", "adesso", "ora"):
        giorno = oggi
    elif quale in _SCARTI:
        giorno = oggi + timedelta(days=_SCARTI[quale])
    else:
        giorno = oggi + timedelta(days=(next(i for i, g in enumerate(tempo.GIORNI) if campi._piatto(g) == quale) - oggi.weekday()) % 7)
        if giorno == oggi:   # «sabato» detto di sabato: questo o il prossimo?
            return ""
    n = (giorno - oggi).days
    if n >= cielo.QUANTI:
        return ""
    try:
        trovato = await asyncio.wait_for(strumenti.meteo(_maiuscole(posto), n + 1), ASPETTA)
    except Exception:  # noqa: BLE001
        return ""
    testa = re.match(r"Meteo per ([^.]+)\. Adesso: ([^\n]+)\.", trovato or "")
    riga = next((r["cosa"] for r in cielo._RIGA.finditer(trovato or "") if int(r["g"]) == giorno.day), "")
    d = re.fullmatch(r"(?P<cielo>[^,]+), min (?P<min>-?\d+)°C, max (?P<max>-?\d+)°C(?:, pioggia (?P<p>\d+)%)?", riga)
    if not testa or not d or campi._piatto(testa[1].split(",")[0]) != posto:   # un omonimo, o un nome che il servizio scrive in un altro modo
        return ""
    luogo = testa[1].split(", ")
    dove = luogo[0] if vocale or len(luogo) < 2 else f"{luogo[0]} ({', '.join(luogo[1:])})"
    pioggia = f", probabilità di pioggia {d['p']}{' per cento' if vocale else '%'}" if d["p"] else ""
    gradi = "" if vocale else "°C"
    del_giorno = f"{d['cielo']}, tra {d['min']}{gradi} e {d['max']}{gradi or ' gradi'}{pioggia}"
    if n:
        nome = quale if quale in _SCARTI else tempo.GIORNI[giorno.weekday()]
        data = f", {tempo.GIORNI[giorno.weekday()]} {giorno.day} {tempo.MESI[giorno.month - 1]}" if quale in _SCARTI else f" {giorno.day} {tempo.MESI[giorno.month - 1]}"
        return f"{nome[:1].upper()}{nome[1:]}{data}, a {dove}: {_forte(d['cielo'], vocale)}{del_giorno[len(d['cielo']):]}."
    adesso_la = testa[2].split(", umidità")[0]
    if vocale:
        adesso_la = re.sub(r" \(percepiti [^)]*\)", "", adesso_la).replace("°C", " gradi")
    return f"A {dove} adesso: {_forte(adesso_la, vocale)}. Per oggi: {del_giorno}."


# ------------------------------------------------------------------------------- quello che c'e' da segnare: (strumento, argomenti)
_RICORDAMI = re.compile(r"(?i)^(?:(?:ehi|ciao|ok|senti|jack|per favore|mi puoi|puoi)[ ,]+)*(?:ricordami|ricordarmi|mi ricordi)[ ,]+(?P<r>.{8,140}?)[\s.!?]*$")
_INFINITO = re.compile(r"(?i)^(?:di |d['’])(?P<f>(?!essere\b)[a-zà-ÿ]{1,14}(?:are|ere|ire|rre|ar|er|ir)(?:e|mi|ti|si|ci|lo|la|li|le|gli|ne|gliel[oaie]|glielo)?\b.{0,90})$")
# Una frase con una condizione, un'altra data o due cose da fare la capisce l'AI.
_NON_CHIARO = re.compile(r"(?i)\b(?:se|quando|ogni|tutt[ieao]|che|chi|prima|dopo|entro|finche|poi|oppure|anche|non|tra|fra|per (?:il|l'|la|le|domani|oggi|luned|marted|mercoled|gioved|venerd|sabato|domenica)|chiamami|svegliami|minut\w+|or[ae]|"
                         r"settiman\w+|mes[ei]|ann[oi]|giorn[oi]|mattin\w*|pomerigg\w*|ser[ae]|nott[ei]|stasera|stamattina|domani|oggi)\b|[\d;:\n]")
_PEZZO_QUANDO = (r"(?:(?:per |il |l['’])?(?:oggi|domani|dopodomani|stasera|domani (?:mattina|sera)|(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)(?: (?:mattina|sera))?|"
                 rf"\d{{1,2}} (?:{'|'.join(tempo.MESI)}))(?: (?:sera|mattina))?)")
_PEZZO_ORA = r"(?:(?:alle(?: ore)?|all['’]) ?(?:\d{1,2}(?:[:.]\d{2}| e (?:mezz[ao]|un quarto|\d{2}))?|una|mezzogiorno)(?: (?:di|del|della) (?:mattina|mattino|pomeriggio|sera))?|a mezzogiorno)"
_QUANDO_PRIMA = re.compile(rf"(?i)^(?P<q>{_PEZZO_QUANDO}[ ,]+{_PEZZO_ORA}|{_PEZZO_ORA}[ ,]+{_PEZZO_QUANDO}|{_PEZZO_ORA})[ ,]+(?P<cosa>di .+|d['’].+)$")
_QUANDO_IN_FONDO = re.compile(rf"(?i)^(?P<cosa>(?:di |d['’]).+?)(?<![ ,])[ ,]++(?P<q>{_PEZZO_QUANDO}[ ,]+{_PEZZO_ORA}|{_PEZZO_ORA}[ ,]+{_PEZZO_QUANDO}|{_PEZZO_ORA})$")


def promemoria(messaggio: str, adesso: datetime) -> dict | None:
    """«Ricordami domani alle 9 di chiamare il dentista» -> {"testo", "quando"}. None se manca qualcosa, o se l'ora puo' essere del mattino o della sera."""
    m = _RICORDAMI.match(" ".join(messaggio.split()))
    pezzi = m and (_QUANDO_PRIMA.match(m["r"]) or _QUANDO_IN_FONDO.match(m["r"]))
    if not pezzi or pezzi.re is _QUANDO_IN_FONDO and pezzi["q"].lower().startswith("per "):   # «prenotare per domani alle 20»
        return None
    cosa, quando = _INFINITO.match(pezzi["cosa"]), pezzi["q"]
    # «Prenotare per domani alle 20», «il volo di domani alle 9»: l'ora e' della cosa, non del promemoria.
    if not cosa or _NON_CHIARO.search(campi._piatto(cosa["f"])) or re.search(r"(?i)\b(?:di|del|della|per|da|dal|dalla|a|al|alla|in|con|su|entro|e)$", cosa["f"].strip()):
        return None
    ore, oggi = tempo._ore(quando), adesso.date()
    if len(ore) != 1:
        return None
    minuti = ore[0][2]
    detta = re.search(r"(?i)mattin|sera|pomeriggio|mezzogiorno", quando)
    if not detta and not 7 * 60 <= minuti:   # «alle 3», «alle 6 e mezza»: del mattino o del pomeriggio?
        return None
    if re.search(r"(?i)mattin", quando) and not 4 * 60 <= minuti <= 12 * 60 or re.search(r"(?i)sera", quando) and minuti < 16 * 60:
        return None
    dette = tempo._date(quando, oggi)
    if len(dette) > 1 or not dette and re.search(rf"(?i){_PEZZO_QUANDO}", quando):
        return None
    giorno = dette[0][2] if dette else oggi
    if dette and dette[0][3] == "settimana" and giorno - oggi == timedelta(days=7):   # «sabato» detto di sabato
        return None
    momento = datetime.combine(giorno, datetime.min.time(), adesso.tzinfo) + timedelta(minutes=minuti)
    if momento <= adesso + timedelta(minutes=1):
        return None
    testo = cosa["f"].strip()
    return {"testo": testo[:1].upper() + testo[1:], "quando": momento.strftime("%Y-%m-%dT%H:%M"), "_cosa": testo, "_giorno": giorno, "_ora": f"{momento:%H:%M}"}


_SPESE = {"benzina": "benzina diesel gasolio metano", "supermercato": "supermercato spesa alimentari", "ristorante": "ristorante pizza pizzeria cena pranzo sushi trattoria", "bar": "bar caffe colazione aperitivo gelato",
          "farmacia": "farmacia medicine", "bollette": "bolletta bollette luce gas acqua", "trasporti": "treno autobus bus metro taxi parcheggio autostrada pedaggio casello", "casa": "affitto condominio",
          "abbigliamento": "vestiti scarpe", "salute": "dentista medico visita", "cura personale": "parrucchiere barbiere", "tempo libero": "cinema palestra libri libro"}
_TIPO_SPESA = {v: k for k, voci in _SPESE.items() for v in voci.split()}
_SPESA = re.compile(r"(?:segna(?:mi)?|registra(?:mi)?|aggiungi|annota(?:mi)?)(?: (?:una |la )?spesa(?: di)?)? (?P<n>\d{1,5}(?:[.,]\d{1,2})?) ?(?:euro|€)(?: (?:e|virgola) (?P<c>\d{2}))? "
                    r"(?:di|per|per il|per la|per i|per le|al|alla|dal|dalla|in) (?P<cosa>[a-z']+)(?: (?P<q>oggi|ieri))?")


def spesa(t: str) -> dict | None:
    """«Segna 30 euro di benzina» -> la voce del registro. None se la spesa non e' di quelle che si riconoscono."""
    m = _SPESA.fullmatch(conti_detti.cifre(t))
    if not m or m["cosa"] not in _TIPO_SPESA:
        return None
    valore = conti_detti._num(m["n"]) + (int(m["c"]) / 100 if m["c"] else 0)
    if valore <= 0 or m["c"] and re.search(r"[.,]", m["n"]):
        return None
    tipo = _TIPO_SPESA[m["cosa"]]
    return {"categoria": "spese", "descrizione": m["cosa"] if tipo == m["cosa"] else f"{tipo} ({m['cosa']})", "valore": round(valore, 2), "unita": "€", "data": m["q"] or "oggi", "_cosa": m["cosa"]}


_COSE = (r"(?:passaport[oi]|chiavi|chiave|garanzi[ae]|carta d['’]identit[aà]|tesser[ae]|patente|libretto|caricatore|caricabatterie|occhiali|telecomando|document[oi]|contratt[oi]|scontrin[oi]|ricevut[ae]|bollett[ae]|portafoglio|"
         r"orologio|anell[oi]|collana|orecchini|cuffie|valigi[ae]|trapano|cacciavite|metro|torcia|ombrello|estintore)")
_LE_COSE = rf"(?P<art>il|lo|la|i|gli|le|l['’])\s?(?P<cosa>{_COSE}(?: (?:di|del|della|dell['’]|dello|dei|delle|da) ?[a-zà-ÿ]+(?: [a-zà-ÿ]+)?)?)"
_MESSA = re.compile(rf"(?i)^(?:(?:jack|ok|senti)[ ,]+)*(?:ricorda(?:ti)?|segna(?:ti)?|memorizza|tieni a mente) che (?:ho messo {_LE_COSE}|{_LE_COSE.replace('?P<art>', '?P<art2>').replace('?P<cosa>', '?P<cosa2>')} (?:è|e['’]|sono|sta|stanno)) "
                    r"(?P<dove>(?:nel|nello|nella|nell['’]|nei|negli|nelle|in|sul|sullo|sulla|sull['’]|sui|sulle|sotto|sopra|dentro|dietro|accanto)\b ?[a-zà-ÿ0-9 '’]{3,70}?)[\s.!]*$")
_NON_DOVE = re.compile(r"(?i)\b(?:scad\w+|ritard\w+|vendita|prestito|riparazion\w+|se|quando|perch[eé]|ma|per[oò]|ricordami|dimmi|e (?:la|il|le|i|lo|gli)|fino|mano|giro|regalo)\b")
_DOV_E = re.compile(rf"(?i)^(?:(?:jack|ehi|senti|mi dici|sai|dimmi)[ ,]+)*(?:dove (?:ho messo|avevo messo|sono|sta|stanno|è|tengo)|dov['’]\s?(?:è|e['’]?|era)) {_LE_COSE}[\s?.!]*$")


def messa(messaggio: str) -> dict | None:
    """«Ricordati che il passaporto è nel cassetto della camera» -> {"cosa", "dove"}."""
    m = _MESSA.match(" ".join(messaggio.split()))
    if not m or _NON_DOVE.search(m["dove"]):
        return None
    return {"cosa": (m["cosa"] or m["cosa2"]).strip(), "dove": m["dove"].strip(), "_art": (m["art"] or m["art2"]).lower()}


def dov_e(messaggio: str, username: str, vocale: bool = False) -> str:
    """«Dove ho messo il passaporto?»: la risposta se l'aveva fatta ricordare, e ce n'e' una sola che va bene. "" se no: l'AI cerca anche nella memoria."""
    m = _DOV_E.match(" ".join(messaggio.split()))
    if not m or not username:
        return ""
    cercata = campi._piatto(m["cosa"])
    trovate = [c for c in quotidiano.cerca_cose(username, m["cosa"]) if re.search(rf"\b{re.escape(cercata)}\b", campi._piatto(c.get("cosa") or ""))]
    if len(trovate) != 1 or not trovate[0].get("dove"):
        return ""
    c = trovate[0]
    try:
        g = date.fromisoformat(c.get("data") or "")
        quando = f" Me l'hai fatto segnare il {g.day} {tempo.MESI[g.month - 1]} {g.year}."
    except ValueError:
        quando = ""
    foto = f"\n\n![{c['cosa']}]({c['foto']})" if c.get("foto") and not vocale else ""
    dove = c["dove"].strip(" .")
    return f"{dove[:1].upper()}{dove[1:]}.{quando}{foto}"


# ---------------------------------------------------------------------------------------------------------------- tutto
def _puo_servire(testo: str) -> bool:
    return isinstance(testo, str) and 4 <= len(testo.strip()) <= 160 and "\n" not in testo.strip()


async def risposta(messaggio: str, adesso: datetime, username: str = "", vocale: bool = False, web: bool = True) -> str:
    """La risposta pronta, "" se serve l'AI. web: l'utente lascia che Jack guardi su internet (cambio e tempo)."""
    if not _puo_servire(messaggio):
        return ""
    t = _domanda(messaggio)
    fatta = orologio(t, adesso, vocale) or conversione(t, vocale)
    if not fatta and username and _DOV_E.match(" ".join(messaggio.split())):
        fatta = await asyncio.to_thread(dov_e, messaggio, username, vocale)
    if not fatta and web:
        fatta = await cambio(t, vocale) or await che_tempo_fa(messaggio, t, adesso, vocale)
    return fatta


def da_segnare(messaggio: str, adesso: datetime) -> tuple[str, dict] | None:
    """(strumento, argomenti) se la frase chiede solo di segnare una cosa, e c'e' tutto. Le chiavi con «_» servono a dirlo (detto), non allo strumento."""
    from . import battitura, promemoria_detto
    if not _puo_servire(messaggio):
        return None
    if re.search(r"(?i)\b(?:ricorda|svegl|promemor|avvisa)", corretto := battitura.corretta(messaggio)):   # «ricordami dmn alle 18»: prima si capisce il giorno, se no «dmn» finiva nel testo
        messaggio = corretto
    if p := promemoria(messaggio, adesso) or promemoria_detto.da_creare(messaggio, adesso):   # il secondo: le sveglie, «fra due ore», «ogni lunedì alle 19» (1/1/2027)
        return "crea_promemoria", p
    if v := spesa(_domanda(messaggio)):
        return "registra_nel_registro", v
    if c := messa(messaggio):
        return "ricorda_cosa", c
    return None


def argomenti(nome: str, a: dict) -> dict:
    puliti = {k: v for k, v in a.items() if not k.startswith("_")}
    return {"voci": [puliti]} if nome == "registra_nel_registro" else puliti


def detto(nome: str, a: dict, esito: str, oggi: date) -> str:
    """Quello che si dice, guardando com'e' andata davvero. "" se non e' riuscito: ci pensa l'AI."""
    if nome == "crea_promemoria" and "_detto" in a:
        from . import promemoria_detto
        return promemoria_detto.detto(a, esito)
    if nome == "crea_promemoria":
        g = a["_giorno"]
        n = (g - oggi).days
        quando = ("oggi" if n == 0 else f"domani, {tempo.GIORNI[g.weekday()]} {g.day} {tempo.MESI[g.month - 1]}," if n == 1 else f"{tempo.GIORNI[g.weekday()]} {g.day} {tempo.MESI[g.month - 1]}") + f" alle {a['_ora']}"
        spente = " Le notifiche sono spente: l'avviso lo vedrai quando apri Jack. Le accendi in Impostazioni › Notifiche." if "Le notifiche non sono attive" in esito else ""
        if esito.startswith("Promemoria creato"):
            return f"Va bene: {quando} ti ricordo di {a['_cosa']}.{spente}"
        return f"Questo promemoria c'era già: {quando} ti ricordo di {a['_cosa']}.{spente}" if esito.startswith("C'era gia'") else ""
    if nome == "registra_nel_registro":
        return f"Segnato nel registro: {conti_detti.scritto(a['valore'])} € di {a['_cosa']}{', ieri' if a['data'] == 'ieri' else ''}." if esito.startswith("Registrato:") else ""
    art = a["_art"] if a["_art"][-1] in "'’" else a["_art"] + " "
    molti = a["_art"] in ("i", "gli", "le")
    return f"Me lo segno: {art}{a['cosa']} {'sono' if molti else 'è'} {a['dove']}." if esito.startswith("Salvato:") else ""
