"""«Quattro file ics: trovami la prima volta che siamo liberi tutti e quattro per due ore di fila» (2/1/2027).

Un'AI legge le agende e il conto lo sbaglia: salta il corso che torna ogni lunedi', prende le 14:00Z per le due del pomeriggio (a Roma sono le tre), non vede le ferie di un giorno intero, conta un
appuntamento annullato. E quattro persone si presentano quando una non c'e'. Il conto lo fa il programma:
- impegni(ics, da, a):     gli impegni veri di un'agenda, in ora di Roma, con quelli che tornano, spostati e annullati;
- capisci(chiesto, oggi):  quanto deve durare, in che giorni, fra che ore, che cosa lasciare libero; quello che non ha detto si sceglie, e si dice (chiave «scelto»);
- buchi(agende, regole):   gli spazi liberi per tutti, e chi blocca i giorni prima;
- nota(testi, chiesto, oggi):  il conto gia' fatto, sotto ai file letti;
- sbagliato(nota, ics):    l'AI crea l'evento in un'altra ora.
I file li scrivono altri: una regola che non finisce mai, un INTERVAL=0 o un file enorme non devono fermare il server, percio' ogni giro ha un tetto. Quello che non si riesce a contare si dice,
non si salta in silenzio. Solo regole, sta sul server."""
from __future__ import annotations

import re
import unicodedata
from bisect import bisect_left, bisect_right
from calendar import monthrange
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo, available_timezones

from . import tempo
from .quale_riga import liscio

ROMA = ZoneInfo("Europe/Rome")
GIORNO = timedelta(days=1)
MASSIMO_TESTO, MASSIMI_EVENTI, MASSIME_VOLTE = 3_000_000, 20_000, 3_000
_PASSI_A_EVENTO, _PASSI_IN_TUTTO = 6_000, 150_000   # quanti giorni, settimane o mesi si guardano per un evento che torna, e per tutte le agende insieme
MASSIME_AGENDE, MASSIMI_SPAZI = 40, 60

# ---------------------------------------------------------------------------------------------------- un file .ics
_CAMPI = frozenset("DTSTART DTEND DURATION RRULE EXDATE RDATE RECURRENCE-ID STATUS TRANSP SUMMARY UID SEQUENCE".split())
_QUANDO = re.compile(r"(\d{4})(\d\d)(\d\d)(?:T(\d\d)(\d\d)(\d\d)?(Z)?)?", re.IGNORECASE)
_TZID = re.compile(r';TZID="?([^";]{1,120})', re.IGNORECASE)
_DURA = re.compile(r"([+-])?P(?:(\d{1,4})W)?(?:(\d{1,5})D)?(?:T(?:(\d{1,5})H)?(?:(\d{1,6})M)?(?:(\d{1,7})S)?)?", re.IGNORECASE)
_SIGLE = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_BYDAY = re.compile(r"([+-]?\d{1,2})?(MO|TU|WE|TH|FR|SA|SU)")
# Outlook i fusi li chiama alla sua maniera. Quelli che non stanno qui valgono come ora di Roma: «W. Europe Standard Time» e «Romance Standard Time» lo sono
_DI_WINDOWS = {"gmt standard time": "europe/london", "greenwich standard time": "atlantic/reykjavik", "eastern standard time": "america/new_york", "central standard time": "america/chicago",
               "mountain standard time": "america/denver", "pacific standard time": "america/los_angeles", "gtb standard time": "europe/bucharest", "fle standard time": "europe/kiev",
               "e. europe standard time": "europe/chisinau", "turkey standard time": "europe/istanbul", "russian standard time": "europe/moscow", "israel standard time": "asia/jerusalem",
               "arabian standard time": "asia/dubai", "india standard time": "asia/kolkata", "china standard time": "asia/shanghai", "tokyo standard time": "asia/tokyo",
               "aus eastern standard time": "australia/sydney", "e. south america standard time": "america/sao_paulo", "coordinated universal time": "utc"}


@lru_cache(maxsize=1)
def _i_fusi() -> dict[str, str]:
    return {n.lower(): n for n in available_timezones()}


@lru_cache(maxsize=1024)
def _fuso(nome: str) -> ZoneInfo:
    """Il fuso di un TZID; uno sconosciuto vale come ora di Roma. Si guarda in un elenco gia' letto: ventimila nomi inventati non fanno aprire ventimila file."""
    n = nome.strip().lower()
    pezzi, tutti = _DI_WINDOWS.get(n, n).split("/"), _i_fusi()
    vero = next((tutti[x] for k in (0, -3, -2) if (x := "/".join(pezzi[k:])) in tutti), None)   # «/citadel.org/20210210_1/Europe/Rome»
    try:
        return ZoneInfo(vero) if vero else ROMA
    except (OSError, ValueError, KeyError):
        return ROMA


def _in(t: datetime, da: ZoneInfo, a: ZoneInfo) -> datetime:
    return t if da is a else t.replace(tzinfo=da).astimezone(a).replace(tzinfo=None)


def _momento(parametri: str, valore: str, di_casa: ZoneInfo = ROMA) -> tuple[datetime, ZoneInfo, bool] | None:
    """(che ora e' li', in che fuso, e' un giorno intero). Un'ora senza fuso e' di chi la legge: Roma, o il fuso del suo evento."""
    m = _QUANDO.fullmatch(valore.strip()[:40].replace("-", "").replace(":", ""))
    if not m or not 1600 <= int(m[1]) <= 9000:
        return None
    try:
        giorno = datetime(int(m[1]), int(m[2]), int(m[3]))
        if m[4] is None:
            return giorno, di_casa, True
        if int(m[4]) > 24 or int(m[5]) > 59:
            return None
        t = giorno + timedelta(hours=int(m[4]), minutes=int(m[5]), seconds=min(int(m[6] or 0), 59))
    except ValueError:
        return None
    if m[7]:
        return t, _fuso("UTC"), False
    zona = _TZID.search(";" + parametri)
    return t, _fuso(zona[1]) if zona else di_casa, False


def _quanto_dura(valore: str) -> timedelta:
    m = _DURA.fullmatch(valore.strip()[:60])
    if not m or m[1] == "-":
        return timedelta()
    s, g, h, mi, se = (int(x or 0) for x in m.groups()[1:])
    return min(timedelta(days=7 * s + g, hours=h, minutes=mi, seconds=se), 3660 * GIORNO)


def _testa_e_valore(riga: str) -> tuple[str, str]:
    """«DTSTART;TZID="(UTC+01:00) Roma":20270111T090000»: i due punti fra virgolette non dividono."""
    posto = 0
    for i, pezzo in enumerate(riga.split('"')):
        if i % 2 == 0 and ":" in pezzo:
            k = posto + pezzo.index(":")
            return riga[:k], riga[k + 1:]
        posto += len(pezzo) + 1
    return riga, ""


def _pulito(t: str, lungo: int = 60) -> str:
    t = re.sub(r"\\([nN,;\\])", lambda m: " " if m[1] in "nN" else m[1], t[:400])
    t = " ".join("".join(c if c.isprintable() else " " for c in t).replace("«", "'").replace("»", "'").split())
    return t if len(t) <= lungo else t[:lungo - 1].rstrip() + "…"


def _interi(t: str | None, sotto: int, sopra: int) -> set[int]:
    return {n for x in (t or "").split(",")[:400] if re.fullmatch(r"[+-]?\d{1,4}", x) and (n := int(x)) and sotto <= n <= sopra}


def _regola(valore: str, base: datetime, fuso: ZoneInfo, intero: bool) -> dict | None:
    """Una RRULE, letta. «strana» = torna in un modo che qui non si sa contare: si conta la prima volta, e si dice."""
    r = dict(p.split("=", 1) for p in re.sub(r"\s", "", valore[:2000].upper()).split(";") if "=" in p)
    if "FREQ" not in r:
        return None
    che, giorni = r["FREQ"], {(int(m[1] or 0), _SIGLE.index(m[2])) for x in r.get("BYDAY", "").split(",")[:60] if (m := _BYDAY.fullmatch(x))}
    fino = None
    if "UNTIL" in r and (m := _momento("", r["UNTIL"], fuso)):
        fino = _in(m[0], m[1], ROMA if intero else fuso)
        if m[2] or intero:   # «UNTIL=20270531» su una lezione delle 9: il 31 maggio c'e' ancora
            fino = datetime.combine(fino.date(), time(23, 59, 59))
    conto = int(r["COUNT"]) if re.fullmatch(r"\d{1,15}", r.get("COUNT", "")) else 0
    ogni = min(int(r["INTERVAL"]), 10_000) if re.fullmatch(r"\d{1,15}", r.get("INTERVAL", "")) else 1
    mesi, del_mese = _interi(r.get("BYMONTH"), 1, 12), _interi(r.get("BYMONTHDAY"), -31, 31)
    strana = (che not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY") or "BYYEARDAY" in r or "BYWEEKNO" in r or r.get("BYHOUR", str(base.hour)) not in (str(base.hour), f"{base.hour:02d}")
              or r.get("BYMINUTE", str(base.minute)) not in (str(base.minute), f"{base.minute:02d}") or che == "YEARLY" and not mesi and any(n for n, _s in giorni))
    return {"che": che, "ogni": max(ogni, 1), "conto": conto, "fino": fino, "giorni": giorni, "mesi": mesi, "del_mese": del_mese, "posizioni": _interi(r.get("BYSETPOS"), -366, 366),
            "comincia": _SIGLE.index(r["WKST"]) if r.get("WKST") in _SIGLE else 0, "strana": strana}


def _evento(g: dict) -> dict | None:
    if "DTSTART" not in g or not (inizio := _momento(*g["DTSTART"])):
        return None
    t, fuso, intero = inizio
    durata = GIORNO if intero else timedelta()
    if "DTEND" in g and (fine := _momento(*g["DTEND"], fuso)):
        durata = max(_in(fine[0], fine[1], fuso) - t, durata)   # la fine di un giorno intero e' il giorno dopo; chi la scrive uguale all'inizio intende un giorno
        if intero:
            durata = max(timedelta(days=durata.days), GIORNO)
    elif "DURATION" in g:
        durata = max(_quanto_dura(g["DURATION"][1]), durata)
    fuori, anche = set(), []
    for parametri, valori in g.get("EXDATE", ()):
        for v in valori.split(",")[:MASSIME_VOLTE]:
            if m := _momento(parametri, v, fuso):
                fuori.add(m[0].date() if m[2] else _in(m[0], m[1], ROMA).date() if intero else _in(m[0], m[1], ROMA))
    for parametri, valori in g.get("RDATE", ()):
        for v in valori.split(",")[:MASSIME_VOLTE]:
            da, _, a = v.partition("/")   # VALUE=PERIOD: «inizio/fine» o «inizio/quanto dura»
            if m := _momento(parametri, da, fuso):
                sua, qui = durata, _in(m[0], m[1], fuso)
                if a.strip()[:1].upper() == "P":
                    sua = _quanto_dura(a)
                elif a and (f := _momento(parametri, a, fuso)):
                    sua = max(_in(f[0], f[1], fuso) - qui, timedelta())
                anche.append((datetime.combine(qui.date(), t.time()) if m[2] else qui, sua))
    quale = None
    if "RECURRENCE-ID" in g and (m := _momento(*g["RECURRENCE-ID"], fuso)):
        quale = m[0].date() if m[2] else _in(m[0], m[1], ROMA)
    di = lambda k: g[k][1].strip().upper() if k in g else ""   # noqa: E731
    return {"uid": g["UID"][1].strip()[:300] if "UID" in g else "", "giro": int(di("SEQUENCE")) if re.fullmatch(r"\d{1,9}", di("SEQUENCE")) else 0, "quando": t, "fuso": fuso, "intero": intero,
            "durata": min(durata, 3660 * GIORNO), "regola": _regola(g["RRULE"][1], t, fuso, intero) if "RRULE" in g and quale is None else None, "fuori": fuori, "anche": anche if quale is None else [],
            "quale": quale, "annullato": di("STATUS") == "CANCELLED", "occupa": di("TRANSP") != "TRANSPARENT", "titolo": _pulito(g["SUMMARY"][1]) if "SUMMARY" in g else ""}


def _leggi(ics) -> tuple[list[dict], str, bool]:
    """(gli eventi, il nome dell'agenda, il file e' tutto qui)."""
    grezzo = str(ics or "")
    testo = re.sub(r"\n[ \t]", "", re.sub(r"\r\n?", "\n", grezzo[:MASSIMO_TESTO]))   # una riga lunga continua in quella sotto, che comincia con uno spazio
    eventi, nome, ora, sotto, intero = [], "", None, 0, len(grezzo) <= MASSIMO_TESTO

    def chiudi() -> None:
        if ora is not None and (e := _evento(ora)):
            eventi.append(e)

    for riga in testo.split("\n"):
        testa, due_punti, valore = riga.partition(":")
        if not due_punti:
            continue
        if testa.count('"') % 2:
            testa, valore = _testa_e_valore(riga)
        chiave, _, parametri = testa.partition(";")
        chiave = chiave.strip().upper()
        if chiave in ("BEGIN", "END"):
            cosa = valore.strip().upper()
            if cosa == "VEVENT":
                chiudi()
                ora, sotto = ({} if chiave == "BEGIN" else None), 0
                if len(eventi) >= MASSIMI_EVENTI:
                    intero, ora = False, None
                    break
            elif ora is not None:   # un avviso dentro l'evento: la sua DURATION non e' quella dell'evento
                sotto = max(0, sotto + (1 if chiave == "BEGIN" else -1))
        elif ora is None:
            if chiave == "X-WR-CALNAME" and not nome:
                nome = _pulito(valore, 40)
        elif not sotto and chiave in _CAMPI:
            if chiave in ("EXDATE", "RDATE"):
                ora.setdefault(chiave, []).append((parametri, valore))
            else:
                ora.setdefault(chiave, (parametri, valore))
    if ora is not None:   # il file finisce a meta' di un evento
        chiudi()
        intero = False
    return eventi, nome, intero and "END:VCALENDAR" in grezzo[-4000:].upper()


# ---------------------------------------------------------------------------------------------------- quelli che tornano
def _nel_mese(anno: int, mese: int, r: dict, base: date) -> list[date]:
    quanti = monthrange(anno, mese)[1]
    if r["del_mese"]:
        gg = {g if g > 0 else quanti + 1 + g for g in r["del_mese"]}
        settimana = {s for _n, s in r["giorni"]}
        return [d for g in sorted(gg) if 1 <= g <= quanti and (d := date(anno, mese, g)) and (not settimana or d.weekday() in settimana)]
    if not r["giorni"]:
        return [date(anno, mese, base.day)] if base.day <= quanti else []   # il 31 di febbraio non c'e', e quel mese si salta
    primo, gg = date(anno, mese, 1).weekday(), set()
    for n, s in r["giorni"]:
        tutti = range(1 + (s - primo) % 7, quanti + 1, 7)
        gg.update(tutti if not n else [tutti[n - 1 if n > 0 else n]] if abs(n) <= len(tutti) else [])
    return [date(anno, mese, g) for g in sorted(gg)]


def _del_periodo(r: dict, base: date, lunedi: date, k: int) -> tuple[date, list[date]] | None:
    """(quando comincia il k-esimo giorno, settimana, mese o anno della regola, i suoi giorni). None = troppo in la'."""
    che, avanti = r["che"], r["ogni"] * k
    if che == "DAILY":
        d = base + timedelta(days=avanti)
        va = (not r["mesi"] or d.month in r["mesi"]) and (not r["giorni"] or d.weekday() in {s for _n, s in r["giorni"]}) and (not r["del_mese"] or d.day in r["del_mese"] or d.day - monthrange(d.year, d.month)[1] - 1 in r["del_mese"])
        return d, [d] if va else []
    if che == "WEEKLY":
        da = lunedi + timedelta(days=7 * avanti)
        gg = [da + timedelta(days=x) for x in sorted({(s - r["comincia"]) % 7 for s in ({s for _n, s in r["giorni"]} or {base.weekday()})})]
        gg = [d for d in gg if not r["mesi"] or d.month in r["mesi"]]
    elif che == "MONTHLY":
        anno, mese = divmod(base.year * 12 + base.month - 1 + avanti, 12)
        da = date(anno, mese + 1, 1)
        gg = _nel_mese(anno, mese + 1, r, base) if not r["mesi"] or mese + 1 in r["mesi"] else []
    else:
        if (anno := base.year + avanti) > 9900:
            return None
        da = date(anno, 1, 1)
        gg = [d for mese in sorted(r["mesi"] or (range(1, 13) if r["del_mese"] or r["giorni"] else {base.month})) for d in _nel_mese(anno, mese, r, base)]
    if r["posizioni"]:   # «l'ultimo giorno lavorativo del mese»: BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1
        gg = sorted({gg[p - 1 if p > 0 else p] for p in r["posizioni"] if abs(p) <= len(gg)})
    return da, gg


def _volte(e: dict, da: datetime, a: datetime, passi: list[int]):
    """Quando comincia, ogni volta, nel suo fuso: le 9 restano le 9 anche quando cambia l'ora legale.
    Non si parte dal principio: una lezione di ogni giorno cominciata nel 2015 a oggi e' gia' tornata quattromila volte, e contandole dall'inizio il tetto arriverebbe prima della settimana chiesta."""
    base, r = e["quando"], e["regola"]
    yield base
    if not r or r["strana"]:
        return
    g0, ora, ogni, conto = base.date(), base.time(), r["ogni"], r["conto"]
    dal, ultimo = da.date() - timedelta(days=e["durata"].days + 3), a.date() + 2 * GIORNO
    lunedi = g0 - timedelta(days=(g0.weekday() - r["comincia"]) % 7)
    salto = max(0, {"DAILY": (dal - g0).days, "WEEKLY": (dal - lunedi).days // 7, "MONTHLY": (dal.year - g0.year) * 12 + dal.month - g0.month, "YEARLY": dal.year - g0.year}[r["che"]] // ogni)
    fatte = 1
    if conto and salto:
        if r["che"] == "WEEKLY" and not r["mesi"] and not r["posizioni"] or r["che"] == "DAILY" and not (r["mesi"] or r["giorni"] or r["del_mese"]):
            prima = _del_periodo(r, g0, lunedi, 0)[1]
            fatte = 1 + len(prima) * salto - sum(d <= g0 for d in prima)
        else:
            salto = 0   # quante volte e' gia' tornato si sa solo contandole
    for k in range(salto, salto + _PASSI_A_EVENTO):
        if passi[0] <= 0 or not (periodo := _del_periodo(r, g0, lunedi, k)):
            break
        passi[0] -= 1
        if periodo[0] > ultimo:
            return
        for d in periodo[1]:
            if d <= g0:
                continue
            t = datetime.combine(d, ora)
            if r["fino"] and t > r["fino"] or conto and fatte >= conto:
                return
            fatte += 1
            if d >= dal:
                yield t
    e["a_meta"] = True


def _agenda(ics, da: datetime, a: datetime, passi: list[int] | None = None) -> dict:
    """Tutto quello che serve di un'agenda: {"impegni", "liberi" (segnati «disponibile»), "nome", "eventi", "intera", "strani": i titoli di quelli che non si sono potuti contare tutti}."""
    da, a = (min(max(t if t.tzinfo is None else t.astimezone(ROMA).replace(tzinfo=None), datetime(1601, 1, 1)), datetime(8999, 1, 1)) for t in (da, a))
    passi = passi if passi is not None else [_PASSI_IN_TUTTO]
    eventi, nome, intera = _leggi(ics)
    ultimo: dict = {}   # lo stesso evento mandato due volte: vale l'ultima versione (SEQUENCE piu' alta)
    for e in eventi:
        if e["uid"]:
            k = (e["uid"], e["quale"])
            ultimo[k] = max(ultimo.get(k, 0), e["giro"])
    spariti = {(e["uid"], e["quale"], e["quando"]) for e in eventi if e["uid"] and e["annullato"] and e["giro"] == ultimo[e["uid"], e["quale"]]}
    finite = {e["uid"]: e["giro"] for e in eventi if e["uid"] and e["annullato"] and e["quale"] is None and e["giro"] == ultimo[e["uid"], None]}
    altrove: dict[str, set] = {}   # le volte spostate o annullate una per una
    for e in eventi:
        if e["uid"] and e["quale"] is not None:
            altrove.setdefault(e["uid"], set()).add(e["quale"])
    fuori = {"impegni": set(), "liberi": set(), "strani": []}
    for e in eventi:
        uid = e["uid"]
        if e["annullato"] or uid and (e["giro"] < ultimo[uid, e["quale"]] or (uid, e["quale"], e["quando"]) in spariti or e["quale"] is not None and finite.get(uid, -1) >= e["giro"]):
            continue
        via = e["fuori"] | altrove.get(uid, set()) if e["quale"] is None and uid in altrove else e["fuori"]
        dove, viste, fuso = fuori["impegni" if e["occupa"] else "liberi"], 0, e["fuso"]
        for t, durata in [*((t, e["durata"]) for t in _volte(e, da, a, passi)), *e["anche"]]:
            i = _in(t, fuso, ROMA)
            if via and (i in via or t.date() in via):
                continue
            f = _in(t + durata, fuso, ROMA)
            if i < a and (f > da or i == f >= da):
                dove.add((i, max(i, f), e["titolo"]))
                viste += 1
                if viste >= MASSIME_VOLTE:
                    e["a_meta"] = True
                    break
        if (e.get("a_meta") or e["regola"] and e["regola"]["strana"]) and len(fuori["strani"]) < 20:
            fuori["strani"].append(e["titolo"] or "senza titolo")
    return {"impegni": sorted(fuori["impegni"]), "liberi": sorted(fuori["liberi"]), "strani": fuori["strani"], "nome": nome, "eventi": len(eventi), "intera": intera}


def impegni(ics: str, da: datetime, a: datetime) -> list[tuple[datetime, datetime, str]]:
    """Gli impegni (inizio, fine, titolo) che toccano quell'intervallo, in ora di Roma e senza fuso. Un giorno intero va da mezzanotte a mezzanotte."""
    return _agenda(ics, da, a)["impegni"]


# ---------------------------------------------------------------------------------------------------- che cosa ha chiesto
_SETT = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_S = "|".join(_SETT)
_MESI = tuple(tempo.MESI)
_M = "|".join(_MESI)
_IN_CIFRE = {liscio(p): n for p, n in tempo._NUMERI.items() if "'" not in p and "’" not in p}
_DEL_MESE = {**{p: n for p, n in _IN_CIFRE.items() if 1 <= n <= 31 and p not in ("un", "una")}, "primo": 1}
_N = rf"(?:\d{{1,2}}|(?:{'|'.join(sorted(_IN_CIFRE, key=len, reverse=True))})\b)"
_G = rf"(?:\d{{1,2}}(?![\d:/]|[.,]\d|\s?[%€])°?|(?:{'|'.join(sorted(_DEL_MESE, key=len, reverse=True))})\b)"


def _un_giorno(k: int) -> str:
    """«lunedi undici gennaio», «il 12», «20/1/2027»."""
    return (rf"(?:(?P<s{k}>{_S})\s)?(?:il\s|l')?(?:(?P<b{k}>\d{{1,2}})/(?P<c{k}>\d{{1,2}})(?:/(?P<y{k}>\d{{4}}|\d\d))?(?![\d/])|(?P<g{k}>{_G})(?:\s(?:di\s)?(?P<m{k}>{_M})\b)?(?:\s(?:del\s)?(?P<a{k}>20\d\d)\b)?)")


_DA_A = re.compile(rf"\b(?P<prep>dal\s|dall'|da\s|fra\s|tra\s){_un_giorno(1)}(?:\s(?:fino\s|sino\s)?(?:a|al|e|ed)\s|\s(?:fino\s)?all'|\s?[-–]\s?){_un_giorno(2)}")
_TRATTINO = re.compile(rf"(?<![\d/.,:])(?P<g1>\d{{1,2}})\s?[-–]\s?(?P<g2>\d{{1,2}})\s(?P<m2>{_M})\b(?:\s(?P<a2>20\d\d)\b)?")
_UNA_DATA = re.compile(rf"(?<![\w/.,:]){_un_giorno(1)}")
_VICINO = re.compile(r"\b(oggi|stasera|domani|domattina|dopodomani|dopo domani)\b")
_DA_SETT_A_SETT = re.compile(rf"\b(?P<prep>da|dal|dalla|tra|fra)\s(?:il\s)?(?P<s1>{_S})(?:\sprossimo)?\s(?:a|al|alla|e)\s(?:il\s)?(?P<s2>{_S})\b")
_ENTRO = re.compile(r"\b(?:entro|fino a|fino al|fino all'|prima di|prima del|prima dell'|non oltre|non dopo)\s?$")
_IN_POI = re.compile(r"\b(?:dopo|a partire da|a partire dal|a partire dall'|dal|dall'|da)\s?$")
_SETTIMANA_DEL = re.compile(r"\bsettimana (?:del|dell'|dal|dall'|di|da|che (?:inizia|comincia|parte)(?: il| con| da| dal)?)\s?$")
# «La festa e' sabato 20 marzo»: e' il giorno della festa, non quello in cui vedersi
_ALTRA_COSA = re.compile(r"\b(?:festa|compleanno|matrimonio|spettacolo|gita|saggio|concerto|fiera|torneo|evento|sagra|mostra)(?:\s[\w']{1,15}){0,4}\s$")
_NO = re.compile(r"\b(?:tranne|esclus\w{1,3}|salvo|eccetto|niente|mai|senza|non|meno|no)\s(?:(?:di|il|i|al|la|per)\s){0,2}$")
_ANCHE = re.compile(r"\b(?:anche|pure|compres[oaie]|inclus[oaie])\s(?:(?:di|il|i|al|la)\s)?$")
_UNO_QUALUNQUE = re.compile(r"\b(?:un|una|di|il|la|i|le|ogni|qualche|qualsiasi)\s$")

_CERCA = re.compile(r"\b(?:quando|prim[oaie]|che giorn\w|che or[ae]|qual[ie]?|trov\w{1,8}|cerc\w{1,8}|dimmi|dammi|individu\w{1,8}|incroci\w{1,8}|confront\w{1,8}|guard\w{1,8}|controll\w{1,8}|vedi|calcol\w{1,8}|"
                    r"propon\w{1,8}|sugger\w{1,8}|serv\w{1,8}|orari\w?|fammi)\b")
_LIBERI = re.compile(r"\b(?<!non )(?:siamo|sono|sei|e'?|siete|saremo|saranno|sara'?|saro'?|saremmo|sarebbero|fossimo|siano|sia|sarei|ho|abbiamo|hanno|ha|restiamo|avremmo|avremo)\s(?:[\w']{1,18}\s){0,4}liber[oaie]\b"
                     r"(?!\s(?:professionist\w|di \w{1,12}(?:are|ere|ire)\b))")
_NON_PERSONE = re.compile(r"\b(?:post[oi]|parchegg\w{1,3}|tavol\w{1,3}|sedi[ae]|mani|gb|giga|tb|disco|memoria|uso|accesso|ingresso)\b")
_COMUNE = re.compile(r"\b(?:buc[oh]i?|spazi?o?|slot|fasc[ei]\w?|or[ae]|orari\w?|moment[oi]|disponibilita|finestr[ae]|giorn[oi]|giornat[ae]|dat[ae])\s(?:[\w']{1,15}\s){0,4}(?:in comune|comuni)\b")
_LIBERA_PER_TUTTI = re.compile(r"\b(?:buc[oh]i?|spazi?o?|slot|fasc[ei]\w?|or[ae]|orari\w?|moment[oi]|finestr[ae]|giorn[oi]|giornat[ae]|dat[ae]|mattin[ae]|pomerigg\w{1,2}|ser[ae])\s(?:[\w']{1,15}\s){0,2}liber[oaie]\s(?:per|a|di|in|nell[ea])\s(?:tutt|entramb|noi|comune|agend|calendar|nostr)")
_VA_BENE = re.compile(r"\b(?:or[ae]|orari\w?|giorn[oi]|dat[ae]|moment[oi]|quando|slot|volta|buco|spazio)\b[^.?!]{0,60}?\b(?:va|vada|vanno|vadano|andrebbe|andasse|stia|sta)\s(?:[\w']{1,10}\s)?(?:bene|comod\w)\s(?:a|per)\s(?:tutt|entramb|noi)")
_VEDERCI = re.compile(r"\b(?:quando|che giorno|che ora|(?:volta|giorno|data|ora|momento) (?:che|in cui))\s(?:[\w']{1,12}\s){0,3}?(?:possiamo|potremmo|riusciamo|riusciremmo|si puo|si potrebbe|poter)\s(?:[\w']{1,12}\s){0,3}?"
                      r"(?:(?:veder|incontrar|trovar|riunir|sentir)(?:ci|si)\b|far\w{1,3} (?:la |una |questa |l'|un )?(?:riunione|incontro|call|chiamata|videochiamata)\b)"
                      r"|\b(?:quando|che giorno|che ora|volta (?:che|in cui)|giorno (?:che|in cui)) ci (?:possiamo|potremmo|riusciamo a|vediamo|si puo)\b(?:\s(?:vedere|incontrare|trovare|riunire|sentire)\b|\s?[?]?$|\s(?:tutt|insieme))")
_NESSUNO = re.compile(r"\bnessuno (?:di (?:noi|loro) )?(?:ha|abbia|e'?|sia) (?:[\w']{1,10} ){0,2}(?:impegn|occupat)|\bsenza impegni\b")
_BUCO = re.compile(r"\b(?:trov|cerc|individu|propon|sugger|dimm|damm)\w{0,8}\s(?:[\w']{1,15}\s){0,4}(?:buc[oh]i?|slot)\b(?!\s(?:di sicurezza|ner[oi]|nel (?:muro|codice)))")
_INCROCIA = re.compile(r"\b(?:incroci|confront)\w{1,6}\s(?:[\w']{1,15}\s){0,4}(?:agend|calendar)\w{1,3}\b")
_PER_VEDERSI = re.compile(r"\b(?:quando|che ora|che giorno|liber[oaie]|riunion[ei]|incontr\w{1,5}|vederci|disponibil\w{1,4})\b")
_SE_A_QUELL_ORA = re.compile(r"\bse (?:siamo|sono|e'?|sei) (?:[\w']{1,15} ){0,3}liber")

_QUARTI = re.compile(r"\b(un quarto|tre quarti)(?: d'| di )ora\b|\b(?:un )?paio (?:d'|di )ore\b|\bmezza giornata\b")
_NON_E_LA_DURATA = re.compile(r"\b(?:tra|fra|ogni|dopo|pausa(?: pranzo)?(?: di| da)?|(?:viaggio|preavviso|anticipo|strada) di)\s$")
_NON_E_LA_DURATA_DOPO = re.compile(r"\s(?:di (?:pausa|pranzo|viaggio|strada|macchina|treno|preavviso|anticipo|intervallo|distanza)|prima|fa|dopo(?! (?:pranzo|le|l')))\b")
_E_LA_DURATA = re.compile(r"\b(?:per|almeno|dura|durata(?: di)?|(?:riunione|incontro|slot|buco|spazio|chiamata|call) (?:di|da)|vederci|vedere|servono|serve)\s$")
_E_LA_DURATA_DOPO = re.compile(r"\s(?:di fila|consecutiv\w|di seguito|filat\w|inter[ae]|pien[ae]|liber[ae]|insieme|tutt[ie])\b")
_TUTTO_IL = re.compile(r"\b(?:(?P<a>giorno|giornata|mattina|mattinata|pomeriggio|serata|sera) inter[oa]|tutt[oa] (?:il |la )(?P<b>giorno|giornata|mattina|mattinata|pomeriggio|serata|sera))\b")

_PAUSA = r"(?:si (?:mangia|pranza)|mangiamo|pranziamo|pranzo|pausa|lasci\w{1,6} liber\w|non (?:si puo|possiamo|va bene|vale)|si stacca|c'e chiuso)"
_PAUSA_PRIMA = re.compile(r"\b(?:pausa|pranz(?:o|a|iamo)|mangia(?:mo)?|tranne|salvo|eccetto|esclus\w{1,3}|niente|non|no)\b[^,.;]{0,25}$")
_PAUSA_DOPO = re.compile(rf"[\s,(]{{1,3}}(?:[\w']{{1,12}}\s){{0,3}}?{_PAUSA}\b")
_PARTE = {"mattina": (time(9), time(13)), "pomeriggio": (time(14), time(18)), "sera": (time(19), time(23))}
# «vederci a pranzo», «una cena di due ore»: e' l'ora in cui vogliono vedersi. «Pausa pranzo», «dopo cena», «a pranzo no» sono altre cose (2/1/2027)
_A_TAVOLA = re.compile(r"\b(?<!dopo )(?<!prima di )(?<!prima del )(?<!pausa )(?<!pausa di )(?<!pausa per )(?<!tranne )(?<!salvo )(?<!escluso )(?:(?:a|per(?: (?:il|la|un|una))?|un|una|di|il|la) (?P<che>pranzo|cena|aperitivo|colazione)|(?P<v>pranzare|cenare|pranziamo insieme|ceniamo))\b(?! (?:no\b|non |si (?:mangia|stacca)|mai\b|escluso|di lavoro di ieri))")
_TAVOLE = {"pranzo": (time(12), time(15)), "cena": (time(19), time(23)), "aperitivo": (time(18), time(20)), "colazione": (time(8), time(10))}
_MATTINA, _POMERIGGIO, _SERA = re.compile(r"(?<!non di )\b(?:mattin[aeo]|mattinat[ae]|domattina)\b"), re.compile(r"(?<!non di )\bpomerigg(?:io|i)\b"), re.compile(r"(?<!buona )(?<!non di )\b(?:sera|stasera|serat[ae]|sere)\b")
_LA_PRIMA = re.compile(r"\bprim[oa] (?:volta|data|ora|orario|buco|spazio|slot|momento|giorno|occasione|finestra|fascia|possibil\w{1,3}|disponibil\w{1,3}|liber\w|utile)\b|\b(?:appena|il prima possibile|al piu presto|quanto prima)\b")
_TUTTE = re.compile(r"\bquando\b|\bche (?:giorni|ore|orari|date)\b|\btutt[ie] (?:gli|i|le) (?:orari|buchi|spazi|ore|momenti|volte|slot|possibilita|date|fasce)\b|\b(?:elenc\w{1,5}|quali|opzioni|alternative|qualche|buchi|orari|ore libere|giorni liberi|disponibilita)\b")


def _testi(chiesto) -> tuple[str, str]:
    """(minuscolo, minuscolo senza accenti), lunghi uguale: quello che si trova nell'uno sta allo stesso posto nell'altro. «E'» e «e» qui contano: «alle nove è una» non sono le nove e uno."""
    t = re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(chiesto or "")[:8000]).lower().replace("’", "'"))
    t = re.sub(r"\borett([ae])\b", r"or\1", t)
    t = re.sub(rf"\b(dalle|alle|le|delle) ore (?={_N})", r"\1 ", t)
    t = re.sub(rf"\b((?:fra|tra) (?:le |l'){_N}) e (?={_N}(?! e l))", r"\1 e le ", t)   # «tra le nove e diciotto» non sono le nove e diciotto minuti
    return t, t if t.isascii() else "".join((liscio(c) or " ")[0] for c in t)


def _di_qualcuno(t: str, piano: str, m: re.Match) -> bool:
    """«Quando è libera Elvira» si'; «e che rimetta l'attrezzo libero», «121 GB liberi sul disco» no."""
    if m[0].startswith("e ") and t[m.start()] == "e" and not piano[:m.start()].endswith("quando "):
        return False
    return not _NON_PERSONE.search(piano[max(0, m.start() - 25):m.end()])


# «Trova una sera per una cena con Ada e Ugo, i calendari sono nei Download» (2/1/2027): un giorno da scegliere insieme, e le agende di piu' d'uno
_UN_GIORNO_PER = re.compile(r"\b(?:trov|cerc|sceg|propon|sugger|individu|serv|vorr|vogli|decid)\w{0,9}\s(?:[\w']{1,10}\s){0,2}?(?:un|una|il|la|quale)\s(?:[\w']{1,10}\s)?(?:ser(?:a|ata)|pomeriggio|mattin(?:a|ata)|giorn(?:o|ata)|data|ora|orario|moment[oi])\s(?:[\w']{1,10}\s){0,2}?"
                          r"per\s(?:(?:un|una|il|la|le|i|fare|organizzare)\s|l'|un'){0,2}(?:cen|pranz|aperitiv|colazion|riunion|incontr|veder|trovar|assemble|chiamat|call|videochiamat|partit|prov|uscit|uscir|mangiar|pizz|ritrov|rimpatriat|sopralluog|allenament)")
_LE_AGENDE = re.compile(r"\b(?:agende|calendari|impegni di (?:tutti|ognuno|ciascuno)|(?:agenda|calendario) (?:di|del|della)\s[^.;?!]{1,60}?\se\s(?:quell[oa]|di|del|della|il|la|l')\s?)")


def _chiede(t: str, piano: str) -> bool:
    if _UN_GIORNO_PER.search(piano) and _LE_AGENDE.search(piano):
        return True
    if not _CERCA.search(piano):
        return False
    if any(_di_qualcuno(t, piano, m) for m in _LIBERI.finditer(piano)):
        return not (_SE_A_QUELL_ORA.search(piano) and re.search(rf"\b(?:alle|all'|per le) ?{_N}", piano) and not re.search(r"\b(?:quando|trov\w+|prima|dalle)\b", piano))   # «guarda se sono libero domani alle 15»: vuole un si' o un no
    return any(x.search(piano) for x in (_COMUNE, _LIBERA_PER_TUTTI, _VA_BENE, _VEDERCI, _NESSUNO, _BUCO)) or bool(_INCROCIA.search(piano) and _PER_VEDERSI.search(piano))


def _durata(t: str, piano: str) -> tuple[int, str]:
    """(quanti minuti, che cosa si e' dovuto scegliere)."""
    dette = [(i, f, m) for i, f, m in tempo._durate(t) if 5 <= m <= 1440]
    for m in _QUARTI.finditer(piano):
        dette.append((m.start(), m.end(), 15 if m[1] == "un quarto" else 45 if m[1] else 240 if "giornata" in m[0] else 120))
    buone = [(i, f, m) for i, f, m in sorted(dette) if not _NON_E_LA_DURATA.search(piano[max(0, i - 25):i]) and not _NON_E_LA_DURATA_DOPO.match(piano, f)]
    if not buone:
        return 60, "quanto dura non l'ha detto: un'ora"
    if len({m for _i, _f, m in buone}) > 1:
        sicure = [x for x in buone if _E_LA_DURATA.search(piano[max(0, x[0] - 25):x[0]]) or _E_LA_DURATA_DOPO.match(piano, x[1])]
        scelta = (sicure or buone)[0][2]
        return scelta, "" if len({m for _i, _f, m in sicure}) == 1 else f"ha detto piu' di una durata: contate {tempo._durata_scritta(scelta)}"
    return buone[0][2], "mezza giornata contata come 4 ore" if "giornata" in piano[buone[0][0]:buone[0][1]] else ""


def _ora(minuti: int) -> time:
    return time(minuti // 60 % 24, minuti % 60)


def _bella(t) -> str:
    return f"{t.hour}:{t.minute:02d}"


def _ore_dette(t: str, piano: str) -> list[list]:
    """[[da dove, fin dove, minuti, com'e' scritta]]: l'una, le due e le cinque di una riunione sono del pomeriggio."""
    def resta(m: re.Match) -> str:
        return m[0] if re.search(rf"(?:{_N}|\d|mezza|quarto) (?:di|della) $", piano[max(0, m.start() - 22):m.start()]) else "_" * len(m[0])
    sera = bool(_SERA.search(piano)) and not _MATTINA.search(piano)
    ore = [[i, f, m, piano[i:f]] for i, f, m in tempo._ore(re.sub(r"\b(?:sta)?sera\b", resta, t)) if not re.match(r"\sore\b", piano[f:f + 5])]
    for x in ore:
        del_mattino = re.search(r"mattin|notte|\b0\d|mezzanotte", x[3])
        if not del_mattino and (60 <= x[2] < 420 or 420 <= x[2] < 480 and re.search(r"\bdopo\s?$", piano[max(0, x[0] - 6):x[0]] + ("dopo " if x[3].startswith("dopo") else ""))):
            x[2] += 720
    if sera and ore and all(x[2] < 720 for x in ore):
        for x in ore:
            x[2] += 720
    return ore


def _orario(t: str, piano: str) -> tuple[time, time, list[tuple[time, time]], str]:
    """(dalle, alle, le pause, che cosa si e' dovuto scegliere)."""
    ore, coppie, sole, k = _ore_dette(t, piano), [], [], 0
    while k < len(ore):
        uno, due = ore[k], ore[k + 1] if k + 1 < len(ore) else None
        davanti = piano[max(0, uno[0] - 8):uno[0]]
        if due and len(mezzo := piano[uno[1]:due[0]]) < 12:
            dalle = (uno[3].startswith("dall") or davanti.endswith("da ")) and re.fullmatch(r"\s?(?:fino )?(?:a )?", mezzo) and (due[3].startswith(("all", "fino all")) or mezzo.endswith("a "))
            tra = davanti.endswith(("fra ", "tra ")) and re.fullmatch(r"\s?ed? ", mezzo)
            nudi = ":" in uno[3] and ":" in due[3] and re.fullmatch(r"\s?[-–]\s?", mezzo)
            if dalle or tra or nudi:
                a, b = uno[2], due[2]
                if a >= b > 720 and 720 <= a < a - 720 + b:
                    a -= 720   # «dalle nove alle otto di sera»: le nove sono del mattino
                elif a < 720 < b and re.search("sera|pomeriggio", due[3]) and a >= 300 and a + 720 < b and not re.search(r"mattin", piano):
                    a += 720   # «dalle otto alle dieci di sera»
                elif b <= a < 720 and b + 720 > a:
                    b += 720   # «dalle nove alle sette»
                coppie.append((uno[0], due[1], a, b or 1440))
                k += 2
                continue
        sole.append(uno)
        k += 1
    pause, finestre, scelto, usate = [], [], [], set()
    for n, (i, f, a, b) in enumerate(coppie):
        prima = piano[max(coppie[n - 1][1] if n else 0, i - 35):i]
        dopo = piano[f:min(coppie[n + 1][0] if n + 1 < len(coppie) else len(piano), f + 50)]
        dentro = any(x is not coppie[n] and x[2] <= a and b <= x[3] and x[3] - x[2] > b - a for x in coppie)
        if dentro:
            if _PAUSA_PRIMA.search(prima) or re.search(_PAUSA, dopo) or a >= 720 and b <= 900:
                pause.append((a, b))
        elif _PAUSA_PRIMA.search(prima) or b - a <= 180 and _PAUSA_DOPO.match(dopo) and not (n + 1 < len(coppie) and coppie[n + 1][2] >= a and coppie[n + 1][3] <= b):
            pause.append((a, b))
        else:
            finestre.append((a, b))
    dalle, alle = None, None
    if finestre:
        finestre.sort()
        dalle, alle = finestre[0][0], max(b for _a, b in finestre)
        fin_qui = finestre[0][1]
        for a, b in finestre[1:]:   # «dalle 9 alle 12 o dalle 15 alle 18»: in mezzo non si puo'
            if a > fin_qui:
                pause.append((fin_qui, a))
            fin_qui = max(fin_qui, b)
    for x in sole:
        prima = piano[max(0, x[0] - 12):x[0]] + x[3]
        if re.search(r"\b(?:prima|fino|entro|oltre|dopo|massimo)\b", prima):
            if re.search(r"non prima|(?<!non )\bdopo\b", prima):
                dalle = x[2] if dalle is None else dalle
            else:
                alle = x[2] if alle is None else alle
        elif _PAUSA_PRIMA.search(piano[max(0, x[0] - 20):x[0]]) or _PAUSA_DOPO.match(piano[x[1]:x[1] + 30]):
            if 660 <= x[2] <= 900 and not pause:
                pause.append((x[2], x[2] + 60))
                scelto.append(f"la pausa contata di un'ora, {_bella(_ora(x[2]))}-{_bella(_ora(x[2] + 60))}")
        elif x[3].startswith("dall"):
            dalle = x[2] if dalle is None else dalle
    senza = "".join(c for n, c in enumerate(piano) if not any(x[0] <= n < x[1] for x in ore)) if ore else piano
    parti = [p for p, r in (("mattina", _MATTINA), ("pomeriggio", _POMERIGGIO), ("sera", _SERA)) if r.search(senza)]
    tavola = None if pause or coppie or re.search(r"\bpausa\b|\bsi (?:mangia|pranza)\b", piano) else _A_TAVOLA.search(piano)
    quale = (tavola["che"] or ("pranzo" if "pranz" in tavola["v"] else "cena")) if tavola else ""
    if quale and dalle is None and alle is None:
        da, a = _TAVOLE[quale]
        scelto.append(f"{quale} contat{'o' if quale in ('pranzo', 'aperitivo') else 'a'} dalle {_bella(da)} alle {_bella(a)}")
        dalle, alle = da.hour * 60, a.hour * 60
    elif parti and not finestre and (dalle is None) != (alle is None) and (_PARTE[parti[0]][0].hour * 60 <= (dalle if alle is None else alle) <= _PARTE[parti[-1]][1].hour * 60):   # «la mattina, non prima delle 10»: fino all'una, e non fino a sera
        da, a = _PARTE[parti[0]][0], _PARTE[parti[-1]][1]
        scelto.append(f"{' e '.join(parti)} contat{'a' if parti == ['mattina'] or parti == ['sera'] else 'o'} dalle {_bella(da)} alle {_bella(a)}")
        dalle, alle = da.hour * 60 if dalle is None else dalle, a.hour * 60 if alle is None else alle
    elif dalle is None and alle is None and parti:
        da, a = _PARTE[parti[0]][0], _PARTE[parti[-1]][1]
        scelto.append(f"{' e '.join(parti)} contat{'a' if parti == ['mattina'] or parti == ['sera'] else 'o'} dalle {_bella(da)} alle {_bella(a)}")
        dalle, alle = da.hour * 60, a.hour * 60
    elif dalle is None and alle is None:
        dalle, alle = 540, 1080
        scelto.append("l'orario non l'ha detto: dalle 9:00 alle 18:00")
    elif alle is None:
        alle = 1080 if dalle < 960 else max(1320, min(dalle + 120, 1439))
        scelto.append(f"fino a che ora non l'ha detto: alle {_bella(_ora(alle))}")
    elif dalle is None:
        dalle = 540 if alle > 600 else max(0, alle - 180)
        scelto.append(f"da che ora non l'ha detto: dalle {_bella(_ora(dalle))}")
    if not pause and re.search(r"\b(?:pausa|ora di) (?:il )?pranzo\b|\bsi (?:mangia|pranza)\b", piano) and not re.search(r"\b(?:senza|niente|anche (?:in|a|durante la)) (?:la )?(?:pausa|pranzo)\b", piano):
        pause.append((780, 840))
        scelto.append("la pausa pranzo contata dalle 13:00 alle 14:00")
    return _ora(dalle), _ora(alle), [(_ora(a), _ora(b)) for a, b in sorted(set(pause))], "; ".join(scelto)


def _n(x: str | None) -> int:
    x = (x or "").strip("°")
    return int(x) if x.isdigit() else _DEL_MESE.get(x) or _IN_CIFRE.get(x, 0)


def _letta(m: re.Match, k: int) -> tuple[int | None, int, int, int]:
    """(giorno della settimana, giorno, mese, anno) di una data; 0 = non detto."""
    d = m.groupdict()
    sett = _SETT.index(d[f"s{k}"]) if d.get(f"s{k}") else None
    if d.get(f"b{k}"):
        anno = int(d[f"y{k}"] or 0)
        return sett, int(d[f"b{k}"]), int(d[f"c{k}"]), anno + 2000 if 0 < anno < 100 else anno
    return sett, _n(d.get(f"g{k}")), _MESI.index(d[f"m{k}"]) + 1 if d.get(f"m{k}") else 0, int(d.get(f"a{k}") or 0)


def _quelle(prima: tuple, ultima: tuple, oggi: date) -> tuple[date, date, str] | None:
    """Dal giorno «prima» al giorno «ultima», i piu' vicini da oggi in poi. Il mese detto una volta sola vale per tutti e due, e il giorno della settimana aiuta a scegliere quale."""
    s1, g1, m1, a1 = prima
    s2, g2, m2, a2 = ultima
    if m1 and not m2:
        m2, a2 = (m1, a1) if g2 >= g1 else (m1 % 12 + 1, a1 + (m1 == 12) if a1 else 0)
    possibili = []
    for k in range(0, 13 * 12 if m2 else 13):
        anno, mese = divmod(oggi.year * 12 + oggi.month - 1 + k, 12) if not a2 else (a2, k)
        mese += 1
        if mese > 12 or m2 and mese != m2:
            continue
        try:
            fine = date(anno, mese, g2)
            if m1:
                inizio = date(a1 or (anno if (m1, g1) <= (mese, g2) else anno - 1), m1, g1)
            else:
                pm = anno * 12 + mese - 1 - (g1 > g2)
                inizio = date(pm // 12, pm % 12 + 1, g1)
        except ValueError:
            continue
        if inizio > fine or fine < oggi and not a2:
            continue
        giusti = (s1 is None or inizio.weekday() == s1) and (s2 is None or fine.weekday() == s2)
        if giusti and (not possibili or not m2):
            return inizio, fine, ""
        possibili.append((inizio, fine))
        if m2:
            break
    if not possibili:
        return None
    inizio, fine = possibili[0]
    return inizio, fine, f"il giorno della settimana che ha detto non torna: il {inizio.day} {_MESI[inizio.month - 1]} {inizio.year} e' {tempo.GIORNI[inizio.weekday()]}" + (f", il {fine.day} {tempo.GIORNI[fine.weekday()]}" if fine != inizio else "")


def _fine_mese(d: date) -> date:
    return d.replace(day=monthrange(d.year, d.month)[1])


def _periodo(resto: str, oggi: date) -> tuple[date, date, str] | None:
    """Le settimane e i mesi: «la settimana prossima», «nei prossimi dieci giorni», «a gennaio»."""
    domenica = oggi + timedelta(days=6 - oggi.weekday())
    questa = re.search(r"\b(?:questa settimana|in settimana|entro la settimana|settimana in corso)\b", resto)
    prossima = re.search(r"\b(?:settimana prossima|prossima settimana|settimana che viene|settimana entrante)\b", resto) or questa and re.search(r"\b[oe] (?:la |quella )?prossima\b", resto)
    if questa or prossima:
        return oggi if questa else domenica + GIORNO, domenica + 7 * GIORNO if prossima else domenica, ""
    if m := re.search(rf"\b(?:tra|fra) ({_N}) settiman[ae]\b", resto):
        da = oggi + timedelta(days=7 * min(_n(m[1]), 50) - oggi.weekday())
        return da, da + 6 * GIORNO, ""
    if m := re.search(rf"\b(?:prossim[ie]|entro|nel giro di)\s(?:(?:i|le)\s)?(?:prossim[ie]\s)?(?:({_N})\s)?(giorn[oi]|settiman[ae]|mes[ei])\b", resto):
        quanti, che = _n(m[1]) or {"g": 7, "s": 3, "m": 2}[m[2][0]], m[2][0]
        giorni = min(quanti * {"g": 1, "s": 7, "m": 30}[che], 366)
        return oggi + GIORNO, oggi + timedelta(days=giorni), "" if m[1] else f"contati i prossimi {giorni} giorni"
    if re.search(r"\b(?:mese prossimo|prossimo mese|mese che viene)\b", resto):
        da = _fine_mese(oggi) + GIORNO
        return da, _fine_mese(da), ""
    if re.search(r"\b(?:questo mese|entro (?:la )?(?:fine )?(?:del |di )?mese|entro fine mese|fine mese)\b", resto):
        return oggi + GIORNO if oggi < _fine_mese(oggi) else oggi, _fine_mese(oggi), ""
    mesi = list(re.finditer(rf"\b(?P<che>prima settimana|seconda settimana|terza settimana|quarta settimana|ultima settimana|prima meta|seconda meta|meta|inizio|inizi|fine|entro(?: la)? fine|entro|mese)?\s?(?:a|in|per|di|nel mese di|e|o|da|tra|fra|entro)?\s?\b(?P<m>{_M})\b(?:\s(?:del\s)?(?P<a>20\d\d)\b)?", resto))
    mesi = [m for m in mesi if m["che"] or re.search(r"\b(?:a|in|per|di|e|o|da|tra|fra|nel mese di)\s$", resto[max(0, m.start("m") - 12):m.start("m")])]
    if not mesi:
        return None
    estremi, scelto = [], ""
    for m in mesi[:3]:
        mese, che = _MESI.index(m["m"]) + 1, m["che"] or ""
        anno = int(m["a"]) if m["a"] else oggi.year + (mese < oggi.month)
        da, a = date(anno, mese, 1), _fine_mese(date(anno, mese, 1))
        for parola, x, y in (("prima settimana", 1, 7), ("seconda settimana", 8, 14), ("terza settimana", 15, 21), ("quarta settimana", 22, 28), ("ultima settimana", a.day - 6, a.day), ("prima meta", 1, 15), ("seconda meta", 16, a.day),
                             ("meta", 10, 20), ("inizi", 1, 10), ("fine", a.day - 10, a.day)):
            if che.startswith(parola):
                da, a = da.replace(day=x), da.replace(day=y)
                scelto = f"«{che} di {m['m']}» contat{'a' if 'settimana' in che or 'meta' in che else 'o'} dal {x} al {y}"
                break
        if che.startswith("entro"):
            da = oggi + GIORNO
        estremi.append((da, a))
    da, a = min(x for x, _y in estremi), max(y for _x, y in estremi)
    return max(da, oggi) if a >= oggi else da, a, scelto


def _giorni(piano: str, oggi: date) -> dict:
    """{"da", "a", "giorni", "date" (solo se ne ha detti alcuni), "scelto"}"""
    resto, scelto, periodo, date_dette, nominati, entro, in_poi, precisi = piano, [], None, [], set(), None, None, False

    def togli(m: re.Match) -> None:
        nonlocal resto
        resto = resto[:m.start()] + "·" * (m.end() - m.start()) + resto[m.end():]

    for m in [*_DA_A.finditer(piano), *_TRATTINO.finditer(piano)]:
        prima, ultima = _letta(m, 1), _letta(m, 2)
        prep = (m.groupdict().get("prep") or "").strip()
        sicuro = prep in ("dal", "dall'") or prima[0] is not None or ultima[0] is not None or prima[2] or ultima[2] or " il " in m[0] or " l'" in m[0]
        if not periodo and sicuro and (prep or ultima[2]) and prima[1] and ultima[1] and (q := _quelle(prima, ultima, oggi)):   # «da due a quattro persone» no
            periodo, precisi = q, True
            nominati |= {x for x in (prima[0], ultima[0]) if x is not None}
            togli(m)
    for m in _UNA_DATA.finditer(resto):
        sett, g, mese, anno = _letta(m, 1)
        davanti = resto[max(0, m.start() - 45):m.start()]
        articolo = re.match(rf"(?:(?:{_S})\s)?(?:il\s|l')", m[0]) or re.search(r"(?:\b(?:dal|del|al)\s|(?:all|dell|dall)')$", davanti)
        if not g or not (mese or sett is not None or articolo) or not mese and (m["g1"] in ("primo", "uno") or re.match(r"\s(?:file|person\w|agend\w|calendar\w|or[ae]|minut\w|euro|per cento|di noi)\b", resto[m.end():m.end() + 14])):
            continue
        q = _quelle((sett, g, mese, anno), (sett, g, mese, anno), oggi)
        if not q:
            continue
        togli(m)
        if _ALTRA_COSA.search(davanti):
            entro = entro or q[0] - GIORNO
            scelto.append(f"il {q[0].day} {_MESI[q[0].month - 1]} e' il giorno dell'evento: cercato prima")
        elif _SETTIMANA_DEL.search(davanti):
            periodo = periodo or (q[0] - timedelta(days=q[0].weekday()), q[0] + timedelta(days=6 - q[0].weekday()), q[2])
        elif _ENTRO.search(davanti):
            entro = q[0] - (GIORNO if re.search(r"\bprima (?:di|del|dell')\s?$", davanti) else timedelta())
        elif _IN_POI.search(davanti):
            in_poi = q[0] + (GIORNO if re.search(r"\bdopo\s?$", davanti) else timedelta())
        else:
            date_dette.append((q[0], m["m1"] is None and not m["b1"]))
            if q[2]:
                scelto.append(q[2])
    if any(senza for _d, senza in date_dette) and any(not senza for _d, senza in date_dette):   # «il 12 o il 14 febbraio»: il mese vale anche per il 12
        col_mese = next(d for d, senza in date_dette if not senza)
        date_dette = [(d.replace(year=col_mese.year, month=col_mese.month) if senza and d.day <= 28 else d, False) for d, senza in date_dette]
    for m in re.finditer(r"\b(?:tra|fra|da)\s(oggi|domani)\b|\bentro (oggi|domani|dopodomani)\b", resto):
        if m[1]:
            in_poi = in_poi or oggi + timedelta(days=m[1] == "domani")
            togli(m)
    insieme = set()
    if m := _DA_SETT_A_SETT.search(resto):
        x, y = _SETT.index(m["s1"]), _SETT.index(m["s2"])
        togli(m)
        insieme = {(x + k) % 7 for k in range((y - x) % 7 + 1)}
        nominati |= insieme
        if m["prep"] in ("da", "tra", "fra") and not periodo and not _periodo(resto, oggi):
            da = oggi + timedelta(days=(x - oggi.weekday()) % 7)
            periodo = (da, da + timedelta(days=(y - x) % 7), "")
    altro = _periodo(resto, oggi)
    if altro and not periodo and not date_dette and entro is None:
        periodo = altro
    solo, tolti, in_piu, generici, come, dove = set(), set(), set(), False, "", -99
    for m in re.finditer(rf"\b({_S}|sabati|domeniche|week ?end|fine settimana)\b(?:\sprossimo)?", resto):
        davanti = resto[max(0, m.start() - 30):m.start()]
        quali = {5, 6} if m[1][:1] in "wf" else {5} if m[1] == "sabati" else {6} if m[1] == "domeniche" else {_SETT.index(m[1])}
        seguita = m.start() - dove < 10 and re.search(r"(?:\b[eo]|,)\s(?:(?:il|di|la)\s)?$", davanti)   # «tranne il lunedi' e il martedi'»
        come = come if seguita and come else "no" if _NO.search(davanti) else "anche" if _ANCHE.search(davanti) or re.match(r"\s(?:compres|inclus)", resto[m.end():m.end() + 9]) else "solo"
        dove = m.end()
        if len(quali) == 1 and come == "solo" and (_ENTRO.search(davanti) or _IN_POI.search(davanti)):   # «entro venerdi'», «da lunedi' in poi»
            g = oggi + timedelta(days=(min(quali) - oggi.weekday()) % 7 or 7)
            if _ENTRO.search(davanti):
                entro = entro or g - (GIORNO if re.search(r"\bprima (?:di|del)\s?$", davanti) else timedelta())
            else:
                in_poi = in_poi or g + (GIORNO if re.search(r"\bdopo\s?$", davanti) else timedelta())
            come = ""
            continue
        {"no": tolti, "anche": in_piu, "solo": solo}[come].update(quali)
        generici = generici or come == "solo" and bool(_UNO_QUALUNQUE.search(davanti)) and m[1][:1] not in "wf"
    dette = None
    if not periodo and date_dette:
        dette = sorted({d for d, _s in date_dette})
        periodo = (dette[0], dette[-1], "")
    vicini = [oggi + timedelta(days={"oggi": 0, "stasera": 0, "domani": 1, "domattina": 1}.get(x[1], 2)) for x in _VICINO.finditer(resto)]
    if not periodo and (m := _VICINO.search(resto)) and not (solo or entro or in_poi):
        if re.search(r"\bentro\s$", resto[:m.start()][-8:]):
            entro = vicini[0]
        else:
            dette = sorted(set(vicini))
            periodo = (dette[0], dette[-1], "")
    if not periodo and solo and not generici and entro is None and in_poi is None:   # «giovedi' o venerdi'»: i prossimi
        dette = sorted(oggi + timedelta(days=(s - oggi.weekday()) % 7 or 7) for s in solo)
        if solo == {5, 6} and oggi.weekday() == 5:
            dette = [oggi, oggi + GIORNO]
        periodo = (dette[0], dette[-1], "")
    if periodo:
        da, a, perche = periodo
        if perche:
            scelto.append(perche)
        if in_poi and da < in_poi <= a:
            da = in_poi
        if entro and da <= entro < a:
            a = entro
    elif in_poi:
        da, a = in_poi, entro if entro and entro >= in_poi else in_poi + 13 * GIORNO
        if a != entro:
            scelto.append("fino a che giorno non l'ha detto: due settimane")
    elif entro and entro >= oggi:
        da, a = (oggi + GIORNO if entro > oggi else oggi), entro
    else:
        da, a = oggi + GIORNO, oggi + timedelta(days=28 if generici else 14)
        scelto.append(f"i giorni non li ha detti: cercato nelle prossime {'quattro' if generici else 'due'} settimane, da domani")
    if da < oggi <= a:
        da = oggi
    a = min(a, da + 366 * GIORNO)
    dentro = {(da + timedelta(days=k)).weekday() for k in range(min((a - da).days + 1, 7))}
    if dette:
        giorni = {d.weekday() for d in dette}
    elif solo:
        giorni = solo | in_piu
    elif insieme and not insieme & {5, 6}:
        giorni = insieme | in_piu
    else:
        giorni = set(range(5)) | in_piu | (insieme | nominati) & {5, 6} | ({5, 6} if re.search(r"\b(?:tutti i giorni|qualsiasi giorno|qualunque giorno|festivi compresi)\b", piano) else set())
        if precisi and (a - da).days < 3 or 6 in giorni:   # «dal 16 al 17» sono un sabato e una domenica, e li ha detti lui; «da venerdi' a domenica» ha in mezzo il sabato
            giorni |= {5, 6}
        elif {5, 6} & dentro - giorni:
            scelto.append("contati solo i giorni dal lunedì al venerdì" + (" e il sabato" if 5 in giorni else ""))
    giorni -= tolti
    if not giorni & dentro:
        giorni = dentro - tolti or dentro
        scelto = [x for x in scelto if not x.startswith("contati solo")]
        scelto.append("in quei giorni c'e' solo il fine settimana")
    return {"da": da, "a": a, "giorni": giorni, **({"date": set(dette)} if dette and len(dette) > 1 else {}), "scelto": "; ".join(scelto)}


def capisci(chiesto: str, oggi: date) -> dict | None:
    """Che cosa cercare. None = non chiede quando si e' liberi. «scelto» dice quello che non ha detto lui: cosi' la risposta lo puo' dire."""
    t, piano = _testi(chiesto)
    if not _chiede(t, piano):
        return None
    minuti, scelto = _durata(t, piano)
    dalle, alle, pause, scelto_ore = _orario(t, piano)
    quando = _giorni(piano, oggi)
    if (m := _TUTTO_IL.search(piano)) and scelto:   # «una giornata intera»: tutta la fascia, senza pause in mezzo
        quale = m["a"] or m["b"]
        if "l'orario non l'ha detto" in scelto_ore or "contat" in scelto_ore:
            dalle, alle = _PARTE.get({"mattinata": "mattina", "serata": "sera"}.get(quale, quale), (time(9), time(18)))
        minuti, pause = (alle.hour * 60 + alle.minute - dalle.hour * 60 - dalle.minute) % 1440 or 1440, []
        scelto, scelto_ore = f"{m[0]}: dalle {_bella(dalle)} alle {_bella(alle)}", ""
    tutte = bool(_TUTTE.search(piano)) and not _LA_PRIMA.search(piano)
    return {"minuti": minuti, "da": quando["da"], "a": quando["a"], "dalle": dalle, "alle": alle, "pause": pause, "giorni": quando["giorni"], "tutte": tutte,
            "scelto": "; ".join(x for x in (scelto, scelto_ore, quando["scelto"]) if x), **({"date": quando["date"]} if "date" in quando else {})}


# ---------------------------------------------------------------------------------------------------- il conto
def _al_minuto(i: datetime, f: datetime) -> tuple[datetime, datetime]:
    """Uno che finisce alle 10:29:59 finisce alle 10:30."""
    return i.replace(second=0, microsecond=0), (f + timedelta(seconds=59)).replace(second=0, microsecond=0) if f.second or f.microsecond else f


def _uniti(tratti) -> list[tuple[datetime, datetime]]:
    fuori: list = []
    for i, f in sorted(tratti):
        if fuori and i <= fuori[-1][1]:
            fuori[-1] = (fuori[-1][0], max(f, fuori[-1][1]))
        elif f > i:
            fuori.append((i, f))
    return fuori


def _toccano(uniti: list, i: datetime, f: datetime) -> list:
    """I tratti (gia' uniti, in ordine) che si accavallano con quello."""
    k = max(0, bisect_right(uniti, (i, datetime.max)) - 1)
    return [x for x in uniti[k:bisect_left(uniti, (f,))] if x[1] > i and x[0] < f]


def _le_giornate(regole: dict) -> list[tuple[date, datetime, datetime, list]]:
    """[(giorno, da che ora, a che ora, le pause)] dei giorni buoni."""
    fuori, d = [], regole["da"]
    while d <= regole["a"] and len(fuori) <= 366:
        if d.weekday() in regole["giorni"] and (not regole.get("date") or d in regole["date"]):
            i, f = datetime.combine(d, regole["dalle"]), datetime.combine(d, regole["alle"])
            f += GIORNO if f <= i else timedelta()   # fino a mezzanotte, o dopo
            fuori.append((d, i, f, [(datetime.combine(d, x), datetime.combine(d, y)) for x, y in regole.get("pause") or () if x < y]))
        d += GIORNO
    return fuori


def _quasi(giornate: list, per_uno: dict, durata: timedelta) -> list[dict]:
    """Nessuno spazio va bene a tutti: i due dove ne mancano di meno. Si prova da ogni punto in cui qualcuno si libera o sta per essere occupato."""
    trovati = []
    for _d, i, f, pause in giornate[:62]:
        punti = {i, f - durata, *(y for _x, y in pause), *(x - durata for x, _y in pause)}
        for uniti in per_uno.values():
            for x, y in _toccano(uniti, i, f)[:40]:
                punti |= {y, x - durata}
        for p in sorted(p for p in punti if i <= p and p + durata <= f)[:150]:
            if any(x < p + durata and y > p for x, y in pause):
                continue
            manca, quanto = [], timedelta()
            for nome, uniti in per_uno.items():
                if sopra := _toccano(uniti, p, p + durata):
                    manca.append(nome)
                    quanto += sum((min(y, p + durata) - max(x, p) for x, y in sopra), timedelta())
            trovati.append((len(manca), quanto, p, manca))
    fuori = []
    for _quanti, _quanto, p, manca in sorted(trovati):
        if all(p.date() != x["inizio"].date() for x in fuori) or len(giornate) == 1 and all(abs(p - x["inizio"]) >= durata for x in fuori):
            fuori.append({"inizio": p, "fine": p + durata, "manca": manca})
        if len(fuori) == 2:
            break
    return fuori


def buchi(agende: dict[str, str], regole: dict) -> dict:
    """{"primo": (inizio, fine) o None, "tutti": gli spazi interi, "perche": [{"giorno", "chi": [(nome, inizio, fine, titolo)]}] dei giorni prima (e del giorno stesso, fino a quell'ora),
    "migliori": se non ce n'e' nessuno, i due con chi manca, "attenti": quello che il programma non ha potuto contare, "nomi"}."""
    durata, giornate = timedelta(minutes=max(1, int(regole["minuti"]))), _le_giornate(regole)
    passi, agende = [_PASSI_IN_TUTTO], dict(list(agende.items())[:MASSIME_AGENDE])
    da, a = datetime.combine(regole["da"], time()), datetime.combine(regole["a"], time()) + 2 * GIORNO
    lette = {nome: _agenda(ics, da, a, passi) for nome, ics in agende.items()}
    per_uno = {nome: _uniti(_al_minuto(i, f) for i, f, _t in x["impegni"] if f > i) for nome, x in lette.items()}
    occupati = _uniti(x for uniti in per_uno.values() for x in uniti)
    tutti = []
    for _d, i, f, pause in giornate:
        libero = i
        for x, y in _uniti([*pause, *_toccano(occupati, i, f)]):
            if min(x, f) - libero >= durata:
                tutti.append((libero, min(x, f)))
            libero = max(libero, y)
        if f - libero >= durata:
            tutti.append((libero, f))
        if len(tutti) >= MASSIMI_SPAZI:
            break
    tutti = tutti[:MASSIMI_SPAZI]
    primo = (tutti[0][0], tutti[0][0] + durata) if tutti else None
    prima = {d: (i, min(f, primo[0]) if primo else f) for d, i, f, _p in giornate if not primo or i < primo[0]}
    prima = dict(list(prima.items())[:31])
    chi: dict[date, list] = {d: [] for d in prima}
    for nome, x in lette.items():
        for i, f, titolo in x["impegni"]:
            d = max(i.date(), regole["da"])
            while prima and f > i and d <= min(f.date(), max(prima)):
                if d in prima and i < prima[d][1] and f > prima[d][0] and len(chi[d]) < 40:
                    chi[d].append((nome, i, f, titolo))
                d += GIORNO
    attenti = []
    for nome, x in lette.items():
        if not x["intera"]:
            attenti.append(f"il file di {nome} non e' arrivato tutto: qualche impegno puo' mancare")
        if not x["eventi"]:
            attenti.append(f"nell'agenda di {nome} non c'e' nessun evento")
        if x["strani"]:
            attenti.append(f"nell'agenda di {nome} tornano in un modo che il programma non sa contare: " + ", ".join(f"«{s}»" for s in x["strani"][:4]))
        if primo:
            attenti += [f"{nome} ha «{t}» alle {_bella(i)} di quel giorno, e non dice quanto dura" for i, f, t in x["impegni"] if i == f and primo[0] <= i < primo[1]][:2]
            attenti += [f"{nome} quel giorno ha «{t}», ma nell'agenda e' segnato come disponibile" for i, f, t in x["liberi"]
                        if i < primo[1] and f > primo[0] and re.search(r"\b(?:ferie|vacanz\w|viaggio|malatt\w{1,2}|permesso|fuori|trasferta)\b", liscio(t))][:2]
    return {"primo": primo, "tutti": tutti, "perche": [{"giorno": d, "chi": sorted(chi[d], key=lambda x: (x[1], x[0]))} for d in prima], "migliori": [] if primo else _quasi(giornate, per_uno, durata),
            "attenti": attenti[:12], "nomi": list(lette)}


# ---------------------------------------------------------------------------------------------------- la nota per l'AI
_TITOLO = "\n\nORE LIBERE IN COMUNE, gia' contate da un programma (impegni che tornano, ferie, annullati e fusi orari compresi): usa queste, non rifare il conto."
_TUTTI = re.compile(r"\b(?:tutt[ie]|insieme|nessuno|in comune|siamo|possiamo|noi|io|vederci|ci)\b")
_QUANTE = re.compile(rf"\btutt[ie] e ({_N})|\b({_N}) (?:file|agende|calendari|ics)\b")


def _nomi(testi: dict[str, str]) -> dict[str, str]:
    """{nome della persona: il suo .ics}. Due agende che si chiamano tutt'e due «Calendario» prendono il nome del file."""
    suoi = []
    for dove, t in testi.items():
        t = str(t or "")
        if t.lstrip("\ufeff \t\r\n")[:15].upper() == "BEGIN:VCALENDAR" or "BEGIN:VEVENT" in t[:MASSIMO_TESTO]:
            file = re.sub(r"\.\w{1,5}$", "", re.split(r"[\\/]", str(dove))[-1]).strip() or "agenda"
            m = re.search(r"(?im)^X-WR-CALNAME[^:\n]{0,80}:([^\r\n]{1,200})", t[:20_000])
            suoi.append((_pulito(m[1], 40) if m else "", _pulito(file, 40), t))
    fuori: dict[str, str] = {}
    for detto, file, t in suoi[:MASSIME_AGENDE]:
        nome = detto if detto and sum(x[0].lower() == detto.lower() for x in suoi) == 1 else f"{detto} ({file})" if detto else file
        k, base = 2, nome
        while nome in fuori:
            nome, k = f"{base} {k}", k + 1
        fuori[nome] = t
    return fuori


def _spazio(i: datetime, f: datetime) -> str:
    return f"{tempo.giorno_scritto(i.date())}, dalle {_bella(i)} alle {_bella(f)}"


def _festa(d: date) -> str:
    from .programmino import festivo
    return " (e' un giorno di festa: dillo)" if d.weekday() != 6 and festivo(d) else ""


def _chi_e_quando(d: date, chi: list) -> str:
    """«Elvira 9:00-11:15 «Corso»; Renzo tutto il giorno «Ferie»»."""
    fuori, giorno = [], datetime.combine(d, time())
    for nome, i, f, titolo in chi[:8]:
        da, a = max(i, giorno), min(f, giorno + GIORNO)
        fuori.append(f"{nome} " + ("tutto il giorno" if a - da >= GIORNO else f"{_bella(da)}-{'24:00' if a == giorno + GIORNO else _bella(a)}") + (f" «{titolo}»" if titolo else ""))
    return "; ".join(fuori) + (f"; e altri {len(chi) - 8} impegni" if len(chi) > 8 else "")


def nota(testi: dict[str, str], chiesto: str, oggi: date) -> str:
    """Il conto gia' fatto, per chi deve rispondere. "" = non chiede questo, o fra i file non c'e' un'agenda."""
    if not (agende := _nomi(testi or {})) or not (r := capisci(chiesto, oggi)):
        return ""
    piano = _testi(chiesto)[1]
    nominati = {n: t for n, t in agende.items() if (p := re.match(r"[^\W\d_]{3,}", liscio(n))) and re.search(rf"\b{p[0]}\b", piano)}
    if nominati and not _TUTTI.search(piano):   # «quando e' libera Elvira?»: le altre agende non c'entrano
        agende = nominati
    b, durata = buchi(agende, r), tempo._durata_scritta(r["minuti"])
    quando = tempo.giorno_scritto(r["da"]) if r["da"] == r["a"] else " o ".join(map(tempo.giorno_scritto, sorted(r["date"])[:6])) if r.get("date") else f"da {tempo.giorno_scritto(r['da'])} a {tempo.giorno_scritto(r['a'])}"
    righe = [_TITOLO, f"Cercato: {durata} di fila, {quando}, fra le {_bella(r['dalle'])} e le {_bella(r['alle'])}" + (", lasciando libero " + ", ".join(f"{_bella(x)}-{_bella(y)}" for x, y in r["pause"]) if r["pause"] else "")
             + f". Agende contate: {len(agende)} ({', '.join(agende)})."]
    if r["scelto"]:
        righe.append(f"Questo non l'ha detto l'utente, l'ha scelto il programma (dillo in una frase): {r['scelto']}.")
    dette = [_n(m[1] or m[2]) for m in _QUANTE.finditer(piano)]
    if dette and agende is not nominati and len(agende) < max(dette) <= MASSIME_AGENDE:
        righe.append(f"ATTENZIONE: l'utente parla di {max(dette)} agende, e qui ce ne sono {len(agende)}: prima di rispondere leggi quelle che mancano, o dillo.")
    if b["attenti"]:
        righe.append("Da dire all'utente: " + "; ".join(b["attenti"]) + ".")
    if primo := b["primo"]:
        fine = b["tutti"][0][1]
        righe.append(f"LA PRIMA ORA BUONA: {_spazio(*primo)}{_festa(primo[0].date())}" + (f"; lo spazio libero arriva fino alle {_bella(fine)}." if fine > primo[1] else "."))
        if primo[0].date() == oggi:
            righe.append("E' oggi: se quell'ora e' gia' passata, prendi la prossima qui sotto.")
        altre = b["tutti"][1:]
        if altre:
            righe.append(("Le vuole tutte. Le altre" if r["tutte"] else "Le altre") + f" (spazi interi, {durata} ci stanno):")
            righe += [f"- {_spazio(*x)}{_festa(x[0].date())}" for x in altre[:12]]
            if len(altre) > 12:
                righe.append(f"- e altri {len(altre) - 12}{' o piu' + chr(39) if len(b['tutti']) >= MASSIMI_SPAZI else ''} dopo questi.")
        elif r["tutte"]:
            righe.append("Le vuole tutte: e' l'unica.")
    else:
        righe.append(f"NESSUNA ORA VA BENE A TUTTI: in quei giorni e in quelle ore non c'e' nessuno spazio di {durata} di fila. Dillo.")
        if b["migliori"]:
            righe.append("Le due migliori, con chi manca:" if len(b["migliori"]) > 1 else "La migliore, con chi manca:")
            righe += [f"- {_spazio(x['inizio'], x['fine'])}: manca {', '.join(x['manca'])}" for x in b["migliori"]]
    if giorni := [x for x in b["perche"] if x["chi"]][:10]:
        righe.append("Chi blocca" + (" prima:" if b["primo"] else ":"))
        righe += [f"- {tempo.giorno_scritto(x['giorno'])}: {_chi_e_quando(x['giorno'], x['chi'])}" for x in giorni]
    if primo:
        righe.append("Se vuole il file .ics dell'incontro, l'ora si scrive cosi':")
        righe += [f"DTSTART;TZID=Europe/Rome:{primo[0]:%Y%m%dT%H%M%S}", f"DTEND;TZID=Europe/Rome:{primo[1]:%Y%m%dT%H%M%S}"]
    return "\n".join(righe)


_NELLA_NOTA = re.compile(r"(?m)^DT(?:START|END);TZID=Europe/Rome:(\d{8}T\d{6})$")
_ELENCATA = re.compile(rf"(?m)^(?:- |LA PRIMA ORA BUONA: )\w{{6,9}}[iìa-z]? (\d{{1,2}}) ({_M}) (\d{{4}}), dalle (\d{{1,2}}):(\d\d) alle (\d{{1,2}}):(\d\d)")


def sbagliato(stato_nota: str, ics_creato: str) -> str:
    """L'AI crea l'evento: se l'ora non e' quella della nota, la frase che dice qual e'. "" = va bene, o non si puo' dire (piu' eventi, o nessuno)."""
    testo = str(stato_nota or "")
    if _TITOLO.strip() not in testo or len(eventi := _leggi(ics_creato)[0]) != 1:
        return ""
    e = eventi[0]
    i, f = _in(e["quando"], e["fuso"], ROMA), _in(e["quando"] + e["durata"], e["fuso"], ROMA)
    giuste = [datetime.strptime(x, "%Y%m%dT%H%M%S") for x in _NELLA_NOTA.findall(testo)[-2:]]
    if len(giuste) != 2:
        return "" if "NESSUNA ORA VA BENE A TUTTI" not in testo else f"L'evento del {_spazio(i, f)} non va bene a tutti: nei giorni chiesti un'ora libera per tutti non c'e'. Prima chiedi all'utente quale preferisce, e di' chi manca."
    if not e["intero"] and [i, f] == giuste:
        return ""
    spazi = []
    for g, mese, anno, h, m, hh, mm in _ELENCATA.findall(testo):
        d = datetime(int(anno), _MESI.index(mese) + 1, int(g))
        da, a = d + timedelta(hours=int(h), minutes=int(m)), d + timedelta(hours=int(hh), minutes=int(mm))
        spazi.append((da, a + GIORNO if a <= da else a))
    if arriva := re.search(r"lo spazio libero arriva fino alle (\d{1,2}):(\d\d)", testo):
        a = giuste[0].replace(hour=int(arriva[1]), minute=int(arriva[2]))
        spazi.append((giuste[0], a + GIORNO if a <= giuste[0] else a))
    libera = not e["intero"] and any(da <= i and f <= a for da, a in spazi)
    lunga = f - i == giuste[1] - giuste[0]
    if "Le vuole tutte" in testo and lunga and (libera or "dopo questi." in testo and i > max(a for _da, a in spazi)):
        return ""   # ha chiesto l'elenco: una di quelle la puo' aver scelta lui
    perche = "e' un giorno intero, senza l'ora" if e["intero"] else "non dura quanto ha chiesto" if i == giuste[0] else "e' libera, ma non e' la prima" if libera else "non e' fra quelle libere per tutti"
    return f"L'ora dell'evento {perche}: quella giusta e' {_spazio(*giuste)} (DTSTART;TZID=Europe/Rome:{giuste[0]:%Y%m%dT%H%M%S}, DTEND;TZID=Europe/Rome:{giuste[1]:%Y%m%dT%H%M%S})."


def fermo(stato: dict, a: dict) -> str:
    """Sta per scrivere il file del calendario con un'altra ora: due volte al massimo, e mai la stessa chiamata due volte."""
    if not (ore := stato.get("ore_libere")) or stato.get("ora_sbagliata", 0) >= 2 or not isinstance(testo := a.get("testo"), str) or "BEGIN:VEVENT" not in testo[:200_000] or stato.get("ora_gia_detta") == testo:
        return ""
    if no := sbagliato(ore, testo[:200_000]):
        stato["ora_sbagliata"], stato["ora_gia_detta"] = stato.get("ora_sbagliata", 0) + 1, testo
        return f"NON SCRITTO ANCORA: {no} Le agende le ha incrociate un programma: correggi l'ora nel file, e di' quella anche nella risposta."
    return ""
