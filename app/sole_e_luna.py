"""«A che ora tramonta il sole a Bari», «quando è luna piena», «che luna c'è stasera», «quante ore di luce ci sono oggi a Milano» (1/1/2027).

Orari e fasi si calcolano (formule di NOAA per il sole e di Jean Meeus per la luna) e sono stati confrontati con quelli dell'osservatorio navale americano: il sole entro 2 minuti,
le fasi entro 2 minuti (tests/test_sole_e_luna.py). Le montagne intorno non si sanno: l'orario e' quello a orizzonte libero."""
from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import comuni

_ROMA = ZoneInfo("Europe/Rome")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_GIORNI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
_sen, _cos = (lambda g: math.sin(math.radians(g))), (lambda g: math.cos(math.radians(g)))


def sole(giorno: date, lat: float, lon: float) -> tuple[datetime, datetime] | None:
    """Alba e tramonto nell'ora italiana; None dove quel giorno il sole non sorge o non tramonta."""
    def uno(segno: int) -> datetime | None:
        minuti = 720.0 - 4 * lon
        for _ in range(3):   # l'orario dipende da dove sta il sole a quell'ora: tre giri bastano
            t = (giorno.toordinal() - date(2000, 1, 1).toordinal() + minuti / 1440 - .5) / 36525
            l0 = (280.46646 + t * (36000.76983 + t * .0003032)) % 360
            m = 357.52911 + t * (35999.05029 - .0001537 * t)
            e = .016708634 - t * (.000042037 + .0000001267 * t)
            c = _sen(m) * (1.914602 - t * (.004817 + .000014 * t)) + _sen(2 * m) * (.019993 - .000101 * t) + _sen(3 * m) * .000289
            om = 125.04 - 1934.136 * t
            lam = l0 + c - .00569 - .00478 * _sen(om)
            ob = 23 + (26 + (21.448 - t * (46.815 + t * (.00059 - t * .001813))) / 60) / 60 + .00256 * _cos(om)
            dec = math.degrees(math.asin(_sen(ob) * _sen(lam)))
            y = math.tan(math.radians(ob / 2)) ** 2
            eq = 4 * math.degrees(y * _sen(2 * l0) - 2 * e * _sen(m) + 4 * e * y * _sen(m) * _cos(2 * l0) - .5 * y * y * _sen(4 * l0) - 1.25 * e * e * _sen(2 * m))
            x = _cos(90.833) / (_cos(lat) * _cos(dec)) - math.tan(math.radians(lat)) * math.tan(math.radians(dec))
            if not -1 <= x <= 1:
                return None
            minuti = 720 - 4 * lon - eq + segno * 4 * math.degrees(math.acos(x))
        return (datetime(giorno.year, giorno.month, giorno.day, tzinfo=timezone.utc) + timedelta(minutes=minuti)).astimezone(_ROMA)
    su, giu = uno(-1), uno(1)
    return (su, giu) if su and giu else None


_NUOVA = ((-.40720, 1, 0, 1, 0), (.17241, 0, 1, 0, 1), (.01608, 2, 0, 2, 0), (.01039, 0, 0, 0, 0), (.00739, 1, 0, -1, 1), (-.00514, 1, 0, 1, 1), (.00208, 0, 2, 0, 2))


def _fase(k: float) -> datetime:
    """Il momento della fase k: intero = nuova, .25 primo quarto, .5 piena, .75 ultimo quarto (Meeus, capitolo 49)."""
    t = k / 1236.85
    jde = 2451550.09766 + 29.530588861 * k + t * t * (.00015437 + t * (-.00000015 + t * .00000000073))
    e = 1 - t * (.002516 + .0000074 * t)
    m = 2.5534 + 29.1053567 * k - t * t * (.0000014 + .00000011 * t)
    n = 201.5643 + 385.81693528 * k + t * t * (.0107582 + t * (.00001238 - t * .000000058))
    f = 160.7108 + 390.67050284 * k - t * t * (.0016118 + t * (.00000227 - t * .000000011))
    o = 124.7746 - 1.56375588 * k + t * t * (.0020672 + .00000215 * t)
    q = round(k % 1 * 4) % 4
    if q in (0, 2):
        a = (-.40720, .17241, .01608, .01039, .00739, -.00514, .00208) if q == 0 else (-.40614, .17302, .01614, .01043, .00734, -.00515, .00209)
        c = (a[0] * _sen(n) + a[1] * e * _sen(m) + a[2] * _sen(2 * n) + a[3] * _sen(2 * f) + a[4] * e * _sen(n - m) + a[5] * e * _sen(n + m) + a[6] * e * e * _sen(2 * m) - .00111 * _sen(n - 2 * f) - .00057 * _sen(n + 2 * f)
             + .00056 * e * _sen(2 * n + m) - .00042 * _sen(3 * n) + .00042 * e * _sen(m + 2 * f) + .00038 * e * _sen(m - 2 * f) - .00024 * e * _sen(2 * n - m) - .00017 * _sen(o))
    else:
        c = (-.62801 * _sen(n) + .17172 * e * _sen(m) - .01183 * e * _sen(n + m) + .00862 * _sen(2 * n) + .00804 * _sen(2 * f) + .00454 * e * _sen(n - m) + .00204 * e * e * _sen(2 * m) - .00180 * _sen(n - 2 * f)
             - .00070 * _sen(n + 2 * f) - .00040 * _sen(3 * n) - .00034 * e * _sen(2 * n - m) + .00032 * e * _sen(m + 2 * f) + .00032 * e * _sen(m - 2 * f) - .00028 * e * e * _sen(n + 2 * m) + .00027 * e * _sen(2 * n + m) - .00017 * _sen(o))
        w = .00306 - .00038 * e * _cos(m) + .00026 * _cos(n) - .00002 * _cos(n - m) + .00002 * _cos(n + m) + .00002 * _cos(2 * f)
        c += w if q == 1 else -w
    c += .000325 * _sen(299.77 + .107408 * k - .009173 * t * t) + .000165 * _sen(251.88 + .016321 * k) + .000164 * _sen(251.83 + 26.651886 * k) + .000126 * _sen(349.42 + 36.412478 * k)
    return datetime(2000, 1, 1, 12, tzinfo=timezone.utc) + timedelta(days=jde + c - 2451545.0, seconds=-70)   # 70 secondi: il tempo delle formule meno quello degli orologi


_NOMI = ("luna nuova", "primo quarto", "luna piena", "ultimo quarto")


def fasi(da: datetime, quante: int) -> list[tuple[int, datetime]]:
    """Le prossime fasi da quel momento: (0 nuova, 1 primo quarto, 2 piena, 3 ultimo quarto; quando)."""
    k = math.floor((da - datetime(2000, 1, 6, 18, tzinfo=timezone.utc)).total_seconds() / 86400 / 29.530588861 * 4) / 4 - .5
    fuori: list[tuple[int, datetime]] = []
    while len(fuori) < quante:
        if (quando := _fase(k)) >= da:
            fuori.append((round(k % 1 * 4) % 4, quando.astimezone(_ROMA)))
        k += .25
    return fuori


def luna(momento: datetime) -> tuple[str, int]:
    """Come si vede la luna in quel momento e quanta parte e' illuminata, in percento."""
    dopo = fasi(momento, 1)[0]
    prima = next(x for x in reversed([x for x in fasi(momento - timedelta(days=9), 3) if x[1] <= momento]))
    angolo = (prima[0] + (momento - prima[1]) / (dopo[1] - prima[1])) * 90
    vicina = min((prima, dopo), key=lambda x: abs(x[1] - momento))
    if abs(vicina[1] - momento) < timedelta(hours=20):
        nome = _NOMI[vicina[0]]
    else:
        nome = ("crescente, una falce", "crescente, più di metà", "calante, più di metà", "calante, una falce")[prima[0]]
    return nome, round((1 - _cos(angolo)) * 50)


def _detto(g: date) -> str:
    return f"{_GIORNI[g.weekday()]} {g.day}{'º' if g.day == 1 else ''} {_MESI[g.month - 1]}" + ("" if g.year == datetime.now(_ROMA).year else f" {g.year}")


_G = rf"(?P<g>oggi|domani|dopodomani|stasera|stamattina|stanotte|adesso|ora|in questo periodo|(?:il )?(?:\d{{1,2}}|primo|1º) (?:{'|'.join(_MESI)})(?: \d{{4}})?)"
_C = r"(?:a|ad|in) (?P<c>[a-zà-ù][a-zà-ù' \-]{1,35}?)"
_DOVE_QUANDO = rf"(?:(?: {_C})?(?: {_G})?|(?: {_G.replace('<g>', '<g2>')})(?: {_C.replace('<c>', '<c2>')})?)"
_SOLE = re.compile(rf"(?:(?:mi dici |sai |dimmi )?(?:a )?che ora |quando )(?:(?P<su>sorge|sorgerà|spunta|nasce|si alza)|(?P<giu>tramonta|tramonterà|cala|va giù|scende)) il sole{_DOVE_QUANDO}|(?:(?:a )?che ora (?:è|c'è|fa)|quando è|orario(?: del| dell')?|ora del|ora dell')? ?(?:l'|il )?(?P<cosa>alba e(?: il)? tramonto|alba|tramonto){_DOVE_QUANDO.replace('<c>', '<c3>').replace('<g>', '<g3>').replace('<g2>', '<g4>').replace('<c2>', '<c4>')}")
_BUIO = re.compile(rf"(?:(?:a )?che ora |quando )(?:(?P<buio>fa|si fa|diventa|viene) (?:buio|notte|scuro)|(?P<luce>fa giorno|si fa giorno|diventa giorno|fa luce)){_DOVE_QUANDO}")
_LUCE = re.compile(rf"quante ore di (?:luce|sole|giorno) ci sono{_DOVE_QUANDO}|quanto dura (?:il giorno|la luce){_DOVE_QUANDO.replace('<c>', '<c3>').replace('<g>', '<g3>').replace('<g2>', '<g4>').replace('<c2>', '<c4>')}")
_CHE_LUNA = re.compile(rf"(?:che (?:tipo di )?luna c'è|com'è la luna|che fase (?:lunare|di luna|della luna) c'è|(?:in )?(?:che|quale) fase (?:è|sta) la luna|fase lunare|la luna com'è|luna)(?: di)? {_G}|(?:che luna c'è|com'è la luna|in che fase è la luna|fase lunare|che fase lunare c'è|che fase lunare è|la luna è crescente o calante|luna crescente o calante)")
_QUANDO_LUNA = re.compile(r"(?:quando (?:è|c'è|sarà|ci sarà|cade|viene) |(?:la )?(?:prossima )(?=luna)|(?:quand'è )|(?:data )(?=luna))?(?:la )?(?:prossima )?(?P<q>luna piena|luna nuova|plenilunio|novilunio|primo quarto(?: di luna)?|ultimo quarto(?: di luna)?)(?: prossima)?(?P<mese> (?:di|a) (?:" + "|".join(_MESI) + r")(?: \d{4})?)?")
_CALENDARIO = re.compile(r"(?:(?:il |fammi (?:il |un )?|dammi (?:il )?)?calendario lunare|(?:le |quali sono le )?fasi lunari|(?:le )?fasi della luna)(?: (?:di|del|per il|per|a))? (?P<m>(?:" + "|".join(_MESI) + r")(?: \d{4})?|questo mese|mese)")


def _giorno(detto: str | None, oggi: date) -> date | None:
    d = (detto or "oggi").strip()
    if d in ("domani", "dopodomani"):
        return oggi + timedelta(days=1 + (d == "dopodomani"))
    if not (m := re.fullmatch(r"(?:il )?(\d{1,2}|primo|1º) (\w+)(?: (\d{4}))?", d)):
        return oggi
    n, mese = 1 if m[1] in ("primo", "1º") else int(m[1]), _MESI.index(m[2]) + 1
    for anno in ((int(m[3]),) if m[3] else (oggi.year, oggi.year + 1)):
        try:
            g = date(anno, mese, n)
        except ValueError:
            return None
        if m[3] or g >= oggi:
            return g if 1950 <= anno <= 2100 else None
    return None


def _pezzo(m: re.Match, lettera: str) -> str | None:
    return next((v for k, v in m.groupdict().items() if v and re.fullmatch(lettera + r"\d?", k)), None)


def _del_sole(t: str, adesso: datetime) -> str:
    m = _SOLE.fullmatch(t) or _BUIO.fullmatch(t) or _LUCE.fullmatch(t)
    if not m:
        return ""
    d = m.groupdict()
    if d.get("cosa") and t in ("alba", "tramonto", "il tramonto", "l'alba"):   # una parola sola: vuole altro
        return ""
    if d.get("cosa") and not re.search(r"\bor[ae]\b|orario|quando", t) and not (_pezzo(m, "c") or _pezzo(m, "g")):
        return ""
    g = _giorno(_pezzo(m, "g"), adesso.date())
    if not g:
        return ""
    if detta := _pezzo(m, "c"):
        if not (c := comuni.trova(detta)):
            return ""
        posti = [c]
    else:
        posti = [c for n in ("Milano", "Roma", "Palermo") if (c := comuni.trova(n))]
    quando = {0: "Oggi", 1: "Domani"}.get((g - adesso.date()).days, _detto(g).capitalize())
    righe = []
    for c in posti:
        if not (s := sole(g, c.lat, c.lon)):
            return ""
        su, giu = (x + timedelta(seconds=30) for x in s)
        dove = ("ad " if c.nome[0] == "A" else "a ") + c.nome
        durata = int((giu - su).total_seconds() // 60)
        if d.get("su") or d.get("luce") or d.get("cosa") == "alba":
            righe.append((dove, f"il sole sorge alle **{su:%H:%M}**"))
        elif d.get("buio"):
            righe.append((dove, f"il sole tramonta alle **{giu:%H:%M}** e mezz'ora dopo è buio"))
        elif d.get("giu") or d.get("cosa") == "tramonto":
            righe.append((dove, f"il sole tramonta alle **{giu:%H:%M}**"))
        elif d.get("cosa"):
            righe.append((dove, f"alba alle **{su:%H:%M}**, tramonto alle **{giu:%H:%M}**"))
        else:
            righe.append((dove, f"ci sono **{durata // 60} ore e {durata % 60} minuti** di luce, dalle {su:%H:%M} alle {giu:%H:%M}"))
    if len(righe) == 1:
        return f"{quando} {righe[0][0]} {righe[0][1]}."
    return f"{quando} " + "; ".join(f"{dove} {cosa}" if n == 0 else f"{dove} " + re.sub(r"^.*?(?=\*\*)", "", cosa).replace(" e mezz'ora dopo è buio", "") for n, (dove, cosa) in enumerate(righe)) + ". Dimmi la tua città e ti do l'orario preciso."


def _della_luna(t: str, adesso: datetime) -> str:
    if m := _CHE_LUNA.fullmatch(t):
        g = _giorno(m["g"], adesso.date())
        if not g:
            return ""
        nome, quanta = luna(datetime(g.year, g.month, g.day, 21, tzinfo=_ROMA))
        piena = next(x for x in fasi(datetime(g.year, g.month, g.day, 21, tzinfo=_ROMA), 5) if x[0] == 2)
        quando = {0: "Stasera", 1: "Domani sera"}.get((g - adesso.date()).days, _detto(g).capitalize())
        return f"{quando}: **{nome}**, illuminata al {quanta}%." + ("" if nome == "luna piena" else f" La prossima luna piena è {_detto(piena[1].date())}.")
    if (m := _QUANDO_LUNA.fullmatch(t)) and (t.startswith(("quand", "prossima", "la prossima", "data")) or m["mese"]):
        quale = {"luna nuova": 0, "novilunio": 0, "primo quarto": 1, "luna piena": 2, "plenilunio": 2, "ultimo quarto": 3}[m["q"].removesuffix(" di luna")]
        if m["mese"]:
            p = m["mese"].split()[1:]
            mese = _MESI.index(p[0]) + 1
            anno = int(p[1]) if len(p) > 1 else adesso.year + (mese < adesso.month)
            if not 1950 <= anno <= 2100:
                return ""
            x = [q for f, q in fasi(datetime(anno, mese, 1, tzinfo=_ROMA), 9) if f == quale and q.month == mese]
            if not x:
                return f"A {p[0]} {anno} non c'è {_NOMI[quale]}."
            return " e ".join(f"**{_detto(q.date()).capitalize() if n == 0 else _detto(q.date())}** alle {q:%H:%M}" for n, q in enumerate(x)) + "."
        q = [q for f, q in fasi(adesso, 9) if f == quale][:2]
        tra = (q[0].date() - adesso.date()).days
        return f"**{_detto(q[0].date()).capitalize()}** alle {q[0]:%H:%M}, {'oggi' if not tra else 'domani' if tra == 1 else f'tra {tra} giorni'}. Quella dopo è {_detto(q[1].date())}."
    if m := _CALENDARIO.fullmatch(t):
        p = m["m"].split()
        mese = _MESI.index(p[0]) + 1 if p[0] in _MESI else adesso.month
        anno = int(p[1]) if len(p) > 1 and p[1].isdigit() else adesso.year + (mese < adesso.month)
        if not 1950 <= anno <= 2100:
            return ""
        x = [(f, q) for f, q in fasi(datetime(anno, mese, 1, tzinfo=_ROMA), 7) if q.month == mese]
        return f"La luna a {_MESI[mese - 1]} {anno}:\n\n" + "\n".join(f"- **{_detto(q.date()).capitalize()}**, alle {q:%H:%M}: {_NOMI[f]}" for f, q in x)
    return ""


def risposta(testo, adesso: datetime) -> str:
    """L'orario o la fase, o "" se la frase dice altro o il posto non e' un comune d'Italia."""
    if not isinstance(testo, str) or not 4 <= len(testo) <= 100 or "\n" in testo or not re.search(r"(?i)sole|lun[ae]|lunar|alba|tramonto|buio|giorno|luce|notte|scuro|lunio|quarto", testo):
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,").lower()
    adesso = adesso.astimezone(_ROMA) if adesso.tzinfo else adesso.replace(tzinfo=_ROMA)
    t = re.sub(r"^((?:orario|ora) (?:del )?(?:alba|tramonto|dell'alba)) (?=[a-zà-ù' ]+$)(?!(?:a|ad|in|oggi|domani|dopodomani|di|il) )(?!(?:oggi|domani|dopodomani)$)", r"\1 a ", t)
    return _del_sole(t, adesso) or _della_luna(t, adesso)
