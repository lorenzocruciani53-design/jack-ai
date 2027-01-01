"""«Tutti i martedì e i giovedì, dal 12 gennaio al 25 marzo; il centro certi giorni è chiuso, l'avviso è nei Download» (1/1/2027, con un'AI vera).

Jack ha scritto «saltando i giorni di chiusura, 8-10 febbraio e 16 marzo», e nel foglio le colonne del 9 febbraio e del 16 marzo c'erano. Contare i giorni è un lavoro da programma:
- conta():   i giorni della richiesta, quelli che saltano perche' in quelle ore e' chiuso, e quelli che restano anche se e' chiuso solo in parte;
- nota():    sotto all'avviso appena letto, l'elenco gia' pronto;
- togli():   in un foglio pronto da scrivere, le colonne (o le righe) vuote di un giorno di chiusura si tolgono; se sono piene, o manca una data, si dice quali sono.
Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import estranei
from .quale_riga import liscio

_SETTIMANA = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_G = "(?:" + "|".join(_SETTIMANA) + ")"
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_M = "(?:" + "|".join(_MESI) + ")"
# «tutti i martedì e i giovedì», «ogni lunedì», «il martedì, il mercoledì e il sabato»; «martedì 12 gennaio» e' un giorno solo
_OGNI = re.compile(rf"\b(?:tutt[ie] (?:i|le)|ogni|il|la|i|le|al|di|del|nei|solo il|solo di)\s{_G}\b(?!\s\d)(?:(?:\s?,\s?|\s(?:e|ed|o)\s)(?:(?:tutti i|ogni|il|la|i|al|di|del)\s)?{_G}\b(?!\s\d)){{0,5}}")
_DAL_AL = re.compile(rf"\bda(?:l)?\s({_G})\sa(?:l)?\s({_G})\b(?!\s\d)")
_FERIALI = re.compile(r"\b(?:tutti i giorni feriali|nei giorni feriali|dal lunedi al venerdi)\b")
_DATA = re.compile(rf"(?<![\d/.:])(?:{_G}\s)?(\d{{1,2}})[°º]?(?:\s({_M})|[/.-](\d{{1,2}})(?![\d]))(?:[/.\s-]((?:19|20)\d\d))?(?![\d])")
_TRATTO = re.compile(rf"\b(?:da(?:l|ll)?|dal giorno)\s(?:{_G}\s)?(\d{{1,2}})[°º]?(?:\s({_M}))?(?:\s((?:19|20)\d\d))?\s(?:fino\s)?a(?:l|ll)?\s(?:{_G}\s)?(\d{{1,2}})\s({_M})(?:\s((?:19|20)\d\d))?|(?<![\d/.:])(\d{{1,2}})\s?[-–]\s?(\d{{1,2}})\s({_M})(?:\s((?:19|20)\d\d))?")
_IN_FILA = re.compile(rf"(?<![\d/.:])((?:(?:{_G}\s)?\d{{1,2}}\s?(?:,|e|ed)\s?(?:il\s|l')?){{1,8}})(?:{_G}\s)?\d{{1,2}}\s({_M})(?:\s((?:19|20)\d\d))?")
_DA_MESE = re.compile(rf"\bda\s({_M})(?:\s((?:19|20)\d\d))?\s(?:fino\s)?ad?\s({_M})(?:\s((?:19|20)\d\d))?")
_UN_MESE = re.compile(rf"\b(?:di|a|per|del mese di|nel mese di|in)\s({_M})(?:\s((?:19|20)\d\d))?\b")
_ORE = re.compile(r"\bdalle\s(\d{1,2})(?:[:.](\d\d)|( e mezz[ao]))?\salle\s(\d{1,2})(?:[:.](\d\d)|( e mezz[ao]))?(?:\s(?:di|del|della)\s(sera|pomeriggio|mattina|mattino|notte))?")
_ALLE = re.compile(r"\balle\s(\d{1,2})(?:[:.](\d\d)|( e mezz[ao]))?(?:\s(?:di|del|della)\s(sera|pomeriggio|mattina|mattino))?")
_CHIUSO = re.compile(r"\b(?:chius[oaie]|chiude|chiudono|chiusur[ae]|sospes[oaie]|sospension[ei]|non (?:si (?:fa|fanno|tiene|svolge|puo' entrare)|c'e' (?:lezione|scuola|corso|servizio))|nessuna lezione|niente (?:lezion\w|scuola|corso)|ferie|vacanz[ae]|festivita|festivo|e' festa|inagibile)\b")
_TITOLO = re.compile(r"\b(?:giorni|date|giornate|periodi|calendario|avviso) (?:di|delle|dei) (?:chiusur[ae]|sospension[ei]|vacanz[ae]|ferie)\b|\bchiusure\b|\b(?:siamo|resta|restera'|rimane|rimarra'|sara') chius[oai] (?:nei (?:seguenti )?giorni|nelle seguenti date|in questi giorni)\b")
_APERTO = re.compile(r"\b(?:apert[oaie]|regolar\w+|si fa lezione)\b")
_RIAPRE = re.compile(r"\b(?:riapr\w+|si apre|apre|apert\w (?:dalle|dal)|dalle)\s(?:alle |dalle |ore |alle ore )?(\d{1,2})(?:[:.](\d\d))?")
_CHIUDE_ALLE = re.compile(r"\b(?:chiude|chiudiamo|si chiude|chius[oa] (?:dalle|dopo le)|chiusura (?:alle|anticipata alle)|aperto (?:solo )?fino alle)\s(?:ore |alle |alle ore )?(\d{1,2})(?:[:.](\d\d))?")
_FRA = re.compile(r"\bchius\w\s(?:\w+\s){0,3}?dalle\s(?:ore )?(\d{1,2})(?:[:.](\d\d))?\salle\s(?:ore )?(\d{1,2})(?:[:.](\d\d))?")
_LI_VUOLE = re.compile(r"\b(?:segna\w*|scriv\w*|mett\w*|indic\w*|evidenzi\w*|color\w*)\b[^.!?\n]{0,60}\bchius\w*\b|\banche (?:quelli|i giorni) (?:in cui e' |di )?chius\w*")
_PARTE = (("la mattina", (0.0, 13.0)), ("di mattina", (0.0, 13.0)), ("al mattino", (0.0, 13.0)), ("il mattino", (0.0, 13.0)), ("il pomeriggio", (13.0, 19.0)), ("di pomeriggio", (13.0, 19.0)), ("nel pomeriggio", (13.0, 19.0)), ("la sera", (18.0, 24.0)), ("di sera", (18.0, 24.0)))
MASSIMO = 400


def _in_cifre(t: str) -> str:
    from .mai_detto import _in_cifre
    return _in_cifre(t)


def _giorno(g, m, a) -> datetime.date | None:
    try:
        return datetime.date(int(a), m if isinstance(m, int) else _MESI.index(m) + 1, int(g))
    except (ValueError, TypeError):
        return None


def _ora(h, m, mezza, parte) -> float:
    n = int(h) + (int(m) / 60 if m else .5 if mezza else 0)
    return n + 12 if parte in ("sera", "pomeriggio") and n < 12 else n


def _quando(piano: str) -> tuple[float, float] | None:
    """Le ore della lezione. «Dalle sei alle otto di sera» sono le 18 e le 20."""
    if m := _ORE.search(piano):
        b = _ora(m[4], m[5], m[6], m[7])
        a = _ora(m[1], m[2], m[3], m[7] if m[7] and int(m[1]) < 12 and _ora(m[1], m[2], m[3], m[7]) < b else "")
        return (a, b) if 0 <= a < b <= 24 else None
    if m := _ALLE.search(piano):
        a = _ora(m[1], m[2], m[3], m[4])
        return (a, a + 1) if a < 24 else None
    return None


def _giorni_della_settimana(piano: str) -> set[int]:
    if _FERIALI.search(piano):
        return {0, 1, 2, 3, 4}
    if m := _DAL_AL.search(piano):
        a, b = _SETTIMANA.index(m[1]), _SETTIMANA.index(m[2])
        return {k % 7 for k in range(a, b + 1 if b >= a else b + 8)}
    trovati = [{_SETTIMANA.index(x) for x in re.findall(_G, m[0])} for m in _OGNI.finditer(piano)]
    return max(trovati, key=len, default=set())


def _da_quando_a_quando(piano: str, oggi: datetime.date) -> tuple[datetime.date, datetime.date] | None:
    date = []
    for m in _DATA.finditer(piano):
        mese = m[2] or int(m[3])
        if isinstance(mese, int) and not 1 <= mese <= 12:
            continue
        anni = [int(m[4])] if m[4] else [oggi.year, oggi.year + 1, oggi.year - 1]
        quale = [d for a in anni if (d := _giorno(m[1], mese, a))]
        if quale:
            date.append(next((d for d in quale if (d - oggi).days > -60), quale[0]) if not m[4] else quale[0])
    date = list(dict.fromkeys(date))
    if len(date) == 1 and (m := re.search(rf"\bda(?:l)?\s(?:{_G}\s)?(\d{{1,2}})\sa(?:l)?\s(?:{_G}\s)?(\d{{1,2}})\s({_M})", piano)):
        prima = _giorno(m[1], m[3], date[0].year)
        return (prima, date[0]) if prima and prima < date[0] else None
    if len(date) == 2:
        a, b = date
        if b < a and not re.search(r"(?:19|20)\d\d", piano):   # «dal 20 settembre al 5 giugno»
            b = _giorno(b.day, b.month, b.year + 1) or b
        a, b = min(a, b), max(a, b)
        return (a, b) if 6 < (b - a).days <= 400 else None
    if date:
        return None
    primo = lambda m, anno: _giorno(1, m, anno or (oggi.year if _MESI.index(m) + 1 >= oggi.month - 1 else oggi.year + 1))  # noqa: E731
    if m := _DA_MESE.search(piano):
        a, b = primo(m[1], m[2] or m[4]), primo(m[3], m[4] or m[2])
        if a and b and b < a and not (m[2] and m[4]):
            a, b = (a, _giorno(1, m[3], a.year + 1)) if m[2] or not m[4] else (_giorno(1, m[1], b.year - 1), b)
    elif len({x[1] for x in _UN_MESE.finditer(piano)}) == 1 and (m := _UN_MESE.search(piano)):
        a = b = primo(m[1], m[2])
    else:
        return None
    return (a, (b.replace(day=28) + datetime.timedelta(4)).replace(day=1) - datetime.timedelta(1)) if a and b else None


def _date_di(riga: str, da: datetime.date, a: datetime.date) -> set[datetime.date]:
    """I giorni detti in quella riga, che cadono fra `da` e `a`."""
    anni, fuori = sorted({da.year, a.year, a.year - 1}), set()
    metti = lambda g, m, y: fuori.update(d for anno in ([int(y)] if y else anni) if (d := _giorno(g, m, anno)) and da <= d <= a)  # noqa: E731
    for m in _TRATTO.finditer(riga):
        g1, m1, y1, g2, m2, y2 = (m[1], m[2] or m[5], m[3], m[4], m[5], m[6]) if m[1] else (m[7], m[9], m[10], m[8], m[9], m[10])
        for anno in [int(y2)] if y2 else anni:
            fine = _giorno(g2, m2, anno)
            inizio = _giorno(g1, m1, y1 or anno)
            if inizio and fine and inizio > fine and not y1:
                inizio = _giorno(g1, m1, anno - 1)
            if inizio and fine and 0 <= (fine - inizio).days <= 120:
                fuori.update(d for k in range((fine - inizio).days + 1) if da <= (d := inizio + datetime.timedelta(k)) <= a)
    for m in _IN_FILA.finditer(riga):
        for g in re.findall(r"\d{1,2}", m[1]):
            metti(g, m[2], m[3])
    for m in _DATA.finditer(riga):
        mese = m[2] or int(m[3])
        if not isinstance(mese, int) or 1 <= mese <= 12:
            metti(m[1], mese, m[4])
    return fuori


def _quanta_parte(riga: str) -> tuple[float, float]:
    """Da che ora a che ora e' chiuso, quel giorno."""
    if m := _FRA.search(riga):
        return int(m[1]) + int(m[2] or 0) / 60, int(m[3]) + int(m[4] or 0) / 60
    if re.search(r"\btutto il giorno\b|\btutta la giornata\b|\bintera giornata\b", riga):
        return 0.0, 24.0
    if m := _CHIUDE_ALLE.search(riga):
        return int(m[1]) + int(m[2] or 0) / 60, 24.0
    if m := _RIAPRE.search(riga):
        return 0.0, int(m[1]) + int(m[2] or 0) / 60
    return next((ore for parola, ore in _PARTE if re.search(rf"\b(?:chius\w|chiude|solo) (?:\w+ )?{parola}\b|\b{parola} (?:\w+ )?(?:chius\w|e' chius\w)", riga)), (0.0, 24.0))


def chiusure(testo, da: datetime.date, a: datetime.date) -> list[tuple[set[datetime.date], tuple[float, float], str]]:
    """[(i giorni, le ore in cui e' chiuso, la frase com'e' scritta)]"""
    fuori, sotto = [], False
    for scritta in re.split(r"\n|(?<=[a-zà-ù)][.;])\s+(?=[A-ZÀ-Ý])", str(testo or "")[:200_000])[:4000]:
        riga = " ".join(liscio(scritta[:600]).split())
        if not riga:
            continue
        giorni = _date_di(riga, da, a)
        if _TITOLO.search(riga) and not giorni:
            sotto = True
            continue
        if _CHIUSO.search(riga):
            if not giorni and (m := re.search(rf"\bchius\w (?:\w+ )?(?:il|ogni|tutti i|la) ({_G})\b(?!\s\d)|\b(?:il|ogni|tutti i|la) ({_G})\b(?! \d)[^.;]{{0,30}}\bchius\w", riga)):
                k = _SETTIMANA.index(m[1] or m[2])
                giorni = {d for n in range((a - da).days + 1) if (d := da + datetime.timedelta(n)).weekday() == k}
        elif not sotto or _APERTO.search(riga) and not _RIAPRE.search(riga):
            giorni = set()
            sotto = sotto and not riga.endswith(".")
        if giorni:
            fuori.append((giorni, _quanta_parte(riga), " ".join(scritta.split())[:160]))
    return fuori


def conta(chiesto, documenti: dict, oggi: datetime.date | None = None) -> dict | None:
    """{"giorni": [...], "saltano": [(giorno, perche')], "restano": [(giorno, perche')], "incerti": […]}. None = non e' un calendario con delle chiusure."""
    piano = " ".join(liscio(_in_cifre(str(chiesto or "")[:6000])).split())
    if not (giorni := _giorni_della_settimana(piano)) or not (tratto := _da_quando_a_quando(piano, oggi or datetime.date.today())):
        return None
    da, a = tratto
    tutti = [d for n in range((a - da).days + 1) if (d := da + datetime.timedelta(n)).weekday() in giorni]
    if not 3 <= len(tutti) <= MASSIMO:
        return None
    ore, perche = _quando(piano), {}
    for testo in [*documenti.values(), chiesto]:
        for chiusi, (x, y), frase in chiusure(testo, da, a):
            for d in chiusi & set(tutti):
                tocca = None if (x, y) != (0.0, 24.0) and ore is None else ore is None or ore[0] < y and ore[1] > x
                if d not in perche or perche[d][0] is not True:
                    perche[d] = (tocca, frase)
    if not perche:
        return None
    di = lambda come: [(d, perche[d][1]) for d in tutti if d in perche and perche[d][0] is come]  # noqa: E731
    return {"giorni": [d for d in tutti if perche.get(d, (False,))[0] is not True], "saltano": di(True), "restano": di(False), "incerti": di(None), "da": da, "a": a}


_CORTI = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")


def _detto(d: datetime.date) -> str:
    return f"{_CORTI[d.weekday()]} {d:%d/%m/%Y}"


def nota(stato: dict, chiesto, testi: dict) -> str:
    """Sotto al documento con le chiusure."""
    if stato.get("giorni_aperti") or not any(_CHIUSO.search(liscio(str(t)[:60_000])) for t in testi.values()) or not (c := conta(chiesto, stato.get("documenti_letti") or testi)):
        return ""
    stato["giorni_aperti"] = c
    righe = [f"\n\nGIORNI GIA' CONTATI da Jack con un programma, dal {c['da']:%d/%m/%Y} al {c['a']:%d/%m/%Y}, tolti quelli di chiusura. Sono {len(c['giorni'])}: {', '.join(map(_detto, c['giorni']))}."]
    if c["saltano"]:
        righe.append("SALTANO: " + "; ".join(f"{_detto(d)} («{p}»)" for d, p in c["saltano"]) + ".")
    if c["restano"]:
        righe.append("RESTANO, perche' in quelle ore e' aperto: " + "; ".join(f"{_detto(d)} («{p}»)" for d, p in c["restano"]) + ".")
    if c["incerti"]:
        righe.append("DA DIRE all'utente, perche' e' chiuso solo in parte e l'ora non si sa: " + "; ".join(f"{_detto(d)} («{p}»)" for d, p in c["incerti"]) + ".")
    testo = "\n".join(righe) + "\nUsa questi, cosi' come sono."
    stato.setdefault("letti_pc", []).append(testo)
    return testo


_IN_CASELLA = re.compile(rf"^\W*(?:(?:{_G}|lun|mar|mer|gio|ven|sab|dom)\.?,?\s)?(?:(\d{{1,2}})[/.-](\d{{1,2}})(?:[/.-](\d{{4}}|\d\d))?|((?:19|20)\d\d)-(\d\d)-(\d\d)(?:[t ]00:00(?::00)?)?|(\d{{1,2}})\s({_M}|{'|'.join(m[:3] for m in _MESI)})\.?(?:\s((?:19|20)\d\d))?)(?:\s(?:{_G}))?\W*$")


def _data_di(v, c: dict) -> datetime.date | None:
    """La data scritta in una casella, e nient'altro."""
    m = _IN_CASELLA.match(" ".join(liscio(str(v or ""))[:60].split()))
    if not m:
        return None
    g, mese, anno = (m[1], int(m[2]), m[3]) if m[1] else (m[6], int(m[5]), m[4]) if m[4] else (m[7], next(i for i, x in enumerate(_MESI, 1) if x.startswith(m[8])), m[9])
    anno = anno and (anno if len(anno) == 4 else "20" + anno)
    return next((d for y in ([anno] if anno else (c["da"].year, c["a"].year)) if (d := _giorno(g, mese, y)) and c["da"] <= d <= c["a"]), None)


_NON_SI_FA = re.compile(r"\b(?:chius\w|salt\w|festa|no|niente|nessuna|sospes\w|vacanza)\b")


def _testi(a) -> list[str]:
    fuori, da_vedere = [], [a]
    while da_vedere and len(fuori) < 200:
        x = da_vedere.pop()
        for k, v in (list(x.items()) if isinstance(x, dict) else list(enumerate(x)) if isinstance(x, list) else [])[:400]:
            if isinstance(v, str) and k in ("testo", "contenuto", "text", "content") and v.count("\n") >= 2:
                fuori.append(v[:200_000])
            elif isinstance(v, (dict, list)):
                da_vedere.append(v)
    return fuori


def _in_cima(riga: str, c: dict) -> datetime.date | None:
    """«- Martedì 9 febbraio: dalle 18 alle 20»: la data con cui comincia la riga."""
    t = " ".join(liscio(riga[:120]).split()).lstrip("-*•–—| \t")
    m = _DATA.match(t) or re.match(rf"(?:{_G}|lun|mar|mer|gio|ven|sab|dom)\.?,? (?=\d)", t) and _DATA.match(t, re.match(rf"(?:{_G}|lun|mar|mer|gio|ven|sab|dom)\.?,? ", t).end())
    return _data_di(t[:m.end()], c) if m else None


_VUOTA = re.compile(r"^[\s_.…·☐□◻-]*$")


def _tabelle(a) -> list[tuple[object, str | int]]:
    """Dove stanno le tabelle dentro agli argomenti: [(chi la tiene, la chiave)]."""
    fuori, da_vedere = [], [a]
    while da_vedere and len(fuori) < 30:
        x = da_vedere.pop()
        voci = list(x.items()) if isinstance(x, dict) else list(enumerate(x)) if isinstance(x, list) else []
        for k, v in voci[:400]:
            if isinstance(v, list) and len(v) > 1 and (all(isinstance(r, list) for r in v) or all(isinstance(r, dict) for r in v)) and k in ("righe", "rows", "tabella", "table", "dati", "data", "valori"):
                fuori.append((x, k))
            elif isinstance(v, (dict, list)):
                da_vedere.append(v)
    return fuori


def _pulita(t: list, c: dict, via: set) -> tuple[list, list[datetime.date], list[datetime.date]]:
    """(la tabella senza i giorni chiusi, quelli tolti, quelli che restano da togliere a mano perche' li' c'e' scritto qualcosa)."""
    tolti, pieni = [], []
    if isinstance(t[0], dict):
        chiavi = {k: d for r in t for k in r if (d := _data_di(k, c)) in via}
        for k, d in chiavi.items():
            (tolti if all(_VUOTA.match(str(r.get(k) if r.get(k) is not None else "")) for r in t) else pieni).append(d)
        buone = [{k: v for k, v in r.items() if chiavi.get(k) not in tolti} for r in t] if tolti else t
        celle = lambda r: list(r.values())  # noqa: E731
    else:
        testa = next((i for i, r in enumerate(t[:4]) if sum(_data_di(v, c) is not None for v in r) >= 3), None)
        buone = t
        if testa is not None:
            posti = {j: d for j, v in enumerate(t[testa]) if (d := _data_di(v, c)) in via}
            for j, d in posti.items():
                sotto = [str(r[j]) for i, r in enumerate(t) if i > testa and j < len(r) and r[j] is not None]
                (tolti if all(_VUOTA.match(v) for v in sotto) else pieni).append(d)
            togliere = {j for j, d in posti.items() if d in tolti}
            lungo = len(t[testa])
            buone = [[v for j, v in enumerate(r) if j not in togliere] if len(r) == lungo or i == testa else r for i, r in enumerate(t)] if togliere else t
        celle = lambda r: r  # noqa: E731
    fuori = []
    for r in buone:
        date = [d for v in celle(r) if (d := _data_di(v, c))]
        if len(date) == 1 and date[0] in via and len(celle(r)) < 12:
            altro = [str(v) for v in celle(r) if v is not None and _data_di(v, c) is None and not _VUOTA.match(str(v)) and not re.fullmatch(rf"(?:{_G}|\W)*", liscio(str(v)))]
            if not altro:
                tolti.append(date[0])
                continue
            if not any(_NON_SI_FA.search(liscio(x)) for x in altro):
                pieni.append(date[0])
        fuori.append(r)
    return fuori, tolti, pieni


def togli(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti senza i giorni chiusi, che cosa dire sotto al file fatto, il rifiuto). Il rifiuto una volta sola."""
    c = stato.get("giorni_aperti")
    if not c or not isinstance(a, dict) or _LI_VUOLE.search(liscio(estranei.intera(stato))):
        return a, "", ""
    via, tolti, pieni, mancano = {d for d, _p in c["saltano"]}, [], [], []
    try:
        nuovo = json.loads(json.dumps(a, ensure_ascii=False))
    except (TypeError, ValueError):
        return a, "", ""
    for chi, k in _tabelle(nuovo):
        t = chi[k]
        ci_sono = {d for r in t for v in ([*r, *r.values()] if isinstance(r, dict) else r) if (d := _data_di(v, c))}
        if len(ci_sono & {*c["giorni"], *via}) < 3 or len(ci_sono - {*c["giorni"], *via}) > len(ci_sono) / 4:
            continue   # non e' il calendario di quei giorni
        chi[k], suoi, resta = _pulita(t, c, via)
        tolti, pieni = tolti + suoi, pieni + resta
        ordine = [d for d in c["giorni"] if min(ci_sono) <= d <= max(ci_sono)]
        mancano += [d for d in ordine if d not in ci_sono]
    for testo in _testi(nuovo):   # un elenco scritto in un Word: una riga per giorno
        righe = [(r, d) for r in testo.split("\n")[:2000] if (d := _in_cima(r, c))]
        if len({d for _r, d in righe} & {*c["giorni"], *via}) >= 3:
            pieni += [d for r, d in righe if d in via and not _NON_SI_FA.search(liscio(r))]
            ci_sono = {d for _r, d in righe}
            mancano += [d for d in c["giorni"] if min(ci_sono) <= d <= max(ci_sono) and d not in ci_sono]
    firma = tuple(map(str, sorted({*pieni, *mancano})))
    if firma and firma not in stato.setdefault("giorni_detti", []):
        stato["giorni_detti"].append(firma)
        che = ([f"ci sono dei giorni in cui e' chiuso: {', '.join(_detto(d) for d in sorted(set(pieni)))}"] if pieni else []) + ([f"mancano questi: {', '.join(_detto(d) for d in sorted(set(mancano)))}"] if mancano else [])
        return a, "", f"NON CREATO: in quel calendario {' e '.join(che)}. I giorni giusti sono {len(c['giorni'])}: {', '.join(map(_detto, c['giorni']))}. Rifai la stessa chiamata con questi, e il resto uguale."
    if not tolti:
        return a, "", ""
    tolti = sorted(set(tolti))
    return nuovo, f"\n(Dall'app: ho tolto {', '.join(map(_detto, tolti))}, perche' in quelle ore e' chiuso. I giorni nel file sono {len(c['giorni'])}: nella risposta di' questo numero.)", ""
