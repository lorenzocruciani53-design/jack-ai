"""Un programmino di conti scritto da un'AI, fatto girare in un recinto (1/1/2027).

Le medie coi voti «6-», le bottiglie a casse da sei, le ore a cavallo della mezzanotte: a mente un'AI le sbaglia, ma il programma che le calcola lo scrive bene. Questo lo esegue, un pezzo alla volta, senza mai passare da exec:
si leggono solo i pezzi di Python che servono a fare conti (cicli, condizioni, funzioni, liste, dizionari), con le sole funzioni di questo elenco. Niente file, niente rete, niente attributi: quello che non c'e' qui fa fermare tutto.
Il server e' di tutti, e ogni cosa si paga prima di farla:
- il tempo: ogni passo, e ogni cosa che Python fa in un colpo solo (ordinare, confrontare, copiare) vale i passi che merita; ogni 300 si guarda l'orologio;
- la memoria: ogni lista o testo che nasce si conta una volta, e non si restituisce: cosi' non importa chi la tiene;
- la profondita': confrontare o usare come chiave una cosa dentro l'altra cinquantamila volte fa cadere Python intero, non solo il programmino.
esegui(codice, nomi) -> i nomi alla fine. Fermo = non si puo' eseguire, col perche' (da ridare all'AI)."""
from __future__ import annotations

import ast
import datetime
import gc
import math
import operator
import random
import re
import time
import types
import unicodedata
from decimal import ROUND_HALF_UP, Decimal
from sys import getsizeof
from zoneinfo import ZoneInfo

from . import fila_giusta, girone, scadenze_contate, scorte

PASSI, TEMPO, SPAZIO, GRANDE, FONDO = 4_000_000, 2.5, 120_000_000, 60_000, 24
_INTERO = 1 << 200


class Fermo(Exception):
    """Non si puo' eseguire."""

    def __init__(self, perche=""):
        super().__init__(str(perche)[:1500])


class _Ritorna(Exception):
    def __init__(self, v):
        super().__init__()
        self.v = v


class _Esce(Exception):
    pass


class _Continua(Exception):
    pass


_DUE = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.BitOr: operator.or_, ast.BitAnd: operator.and_, ast.BitXor: operator.xor}
_CONFRONTI = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Is: operator.is_, ast.IsNot: operator.is_not, ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
_METODI = {str: frozenset("zfill ljust rjust center strip lstrip rstrip lower upper swapcase split rsplit replace startswith endswith find rfind index rindex count join isdigit isdecimal isnumeric isalpha isalnum isspace isupper islower title capitalize partition rpartition removeprefix removesuffix splitlines casefold".split()),
           list: frozenset("append extend insert sort index count pop remove reverse copy clear".split()), dict: frozenset("get items keys values setdefault update pop popitem copy clear most_common".split()), tuple: frozenset(("index", "count")), float: frozenset(("is_integer",)), int: frozenset(("is_integer",)),
           set: frozenset("add update discard remove pop clear copy union intersection difference symmetric_difference issubset issuperset isdisjoint intersection_update difference_update symmetric_difference_update".split()),
           datetime.date: frozenset("weekday isoweekday isoformat isocalendar replace strftime date toordinal".split()), datetime.timedelta: frozenset(("total_seconds",))}
_CAMPI = {datetime.date: ("year", "month", "day"), datetime.timedelta: ("days", "seconds")}
_ERRORI = {e.__name__: e for e in (ValueError, TypeError, KeyError, IndexError, ZeroDivisionError, AttributeError, OverflowError, ArithmeticError, LookupError, AssertionError, StopIteration, Exception)}
_SUL_POSTO = {ast.BitOr: "update", ast.BitAnd: "intersection_update", ast.Sub: "difference_update", ast.BitXor: "symmetric_difference_update"}
_COPPIE, _VISTE, _LETTORE = type({}.items()), (type({}.keys()), type({}.values()), type({}.items())), type(iter([]))
_PIENE = (str, list, dict, set, tuple, *_VISTE)
_SEMPLICI = (str, int, float, type(None), datetime.date, datetime.timedelta)   # quello che si puo' scrivere in un testo
_FORMA = re.compile(r"(?:[ 0*]?[<>^])?[+ -]?(?:\d{1,2})?[,_]?(?:\.\d{1,2})?[fdgse%]?")
_NUMERO = re.compile(r"(?:€|eur|euro)? {0,2}([+-]?) {0,2}(?:€ {0,2})?(\d{1,3}(?:\.\d{3}){1,4}(?:,\d{1,6})?|\d{1,3}(?:,\d{3}){1,4}\.\d{1,6}|\d{1,12}(?:[.,]\d{1,6})?) {0,2}(?:€|euro|eur|kg|h|ore|%|pz)?", re.I)


DAVANTI = re.compile(r"\A(?:a partire da|da|circa|ca\.?|min(?:imo)?\.?|max\.?|massimo|from|about|ab|dès|desde|[~≈]) ?(?=[€\d])", re.I)   # «da 50,00 €»: il listino del calzolaio (1/1/2027)


def numero(x, punto: bool = False) -> float | None:
    """«1.234,50 €», «€ 12», «7», 7.5 → il numero; None se non e' un numero. «1.125» sono millecentoventicinque; con punto=True (un file che scrive «36.00») e' uno virgola uno."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    m = _NUMERO.fullmatch(DAVANTI.sub("", " ".join(x[:60].split()))) if isinstance(x, str) else None
    if not m:   # il voto «6-», «7 +»: il numero, e il segno lo guarda chi scrive il programma. «12,50-», il meno in fondo della contabilita', no: sarebbe il contrario
        v = re.fullmatch(r"\s{0,3}(\d{1,2}(?:[.,]\d)?) ?[+-]\s{0,3}", x) if isinstance(x, str) and len(x) < 12 else None
        return n if v and (n := float(v[1].replace(",", "."))) <= 30 else None
    t = m[2]
    if "," in t and "." in t:   # l'ultimo dei due segni e' quello dei decimali
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif t.count(".") > 1 or not punto and re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", t):   # «0.500 kg» e' mezzo chilo
        t = t.replace(".", "")
    return float(m[1] + t.replace(",", "."))


_MUCCHIO = re.compile(r"(?<!\d)(?<!\d[.,])(?:(?<![^\s(|;:=€])(?P<meno>[-−–]) {0,1}(?:€ {0,2})?(?=\d))?(?P<n>\d++(?:[.,]\d++)*+)")
_MISURA = re.compile(r" {0,2}(?:kg|g|gr|hg|mg|l|lt|ml|cl|dl|m|km|cm|mm|mq|mc|litr[io]|chil[io]|metr[io]|etti|etto|grammi)\b", re.I)
_QUALE_MISURA = r"(?:kg|hg|g|gr|mg|l|lt|ml|cl|dl|m|km|cm|mm|mq|mc|litr[io]|chil[io]|kilometri|chilometr[io]|metr[io]|ett[io]|grammi|pezz[io]|pz|person[ae]|post[io]|punt[io]|vot[io]|or[ae]|h|minut[io]|min|giorn[io]|settiman[ae]|mes[ei]|ann[io]|volt[ae]|copi[ae]|pagin[ae]|rat[ae])"
_COLLA_MISURA = re.compile(rf"(?i)(?P<a>[-−]?\d[\d.,]*+) ?{_QUALE_MISURA}\.?|(?:{_QUALE_MISURA}\.?|litri:|km:|n[.°]|nr\.?|tot\.?) ?(?P<b>\d[\d.,]*+)")
_COSE = re.compile(r" {0,2}(?!€|euro\b|eur\b|%|°|gradi\b)[^\W\d_]", re.I)


_UN_MENO = re.compile(r"(?m)^[ \t]{0,60}+(?P<k>[-−–] ?(?:€ ?)?\d[\d.,]*+ {0,2}[^\W\d_]{0,20}+)")
# il meno e' un meno quando c'e' anche chi aumenta («+900 stipendio», non «+39 333…»), quando si parte da un saldo, quando il foglio dice che sono movimenti (2/1/2027, rifatto dopo che «-120 tavolo nuovo» toglieva il meno a tutte le spese)
_UN_PIU = re.compile(r"(?m)^[ \t]{0,60}+\+ ?(?:€ ?)?\d{1,6}(?:\.\d{3})?(?:[,.]\d{1,2})?(?![\d.,]| ?\d)")
_IL_SALDO = re.compile(r"(?im)^[ \t]{0,60}+(?:saldo(?! punti)|estratto conto|fondo cassa|cassa iniziale|conto corrente|si parte da(?= (?:€ ?)?\d[\d.,]*+ ?(?:€|euro)))\b[^\n\d]{0,40}\d")
_IN_CASSA = re.compile(r"(?i)\bin cassa\b[^\n\d]{0,20}\d")
_MOVIMENTI = re.compile(r"(?i)\A(?:[^\n]{0,120}\n){0,2}?[^\n]{0,60}?\b(?:movimenti|saldo (?:di (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\w+|del mese|dell['’]anno|del conto|della cassa)|entrate e (?:le )?uscite|uscite e (?:le )?entrate|entrate/uscite|estratto conto|bilancio|prima nota|conto corrente|temperatur\w|gradi|sotto ?zero|dislivell\w|variazion\w|scostament\w)\b")
_ENTRA = re.compile(r"(?im)^[ \t]{0,60}+(?:€ ?)?\d[\d.,]*+ ?(?:€|euro)? {0,2}(?:di |dello |della )?(?:stipendi|pension|paghett|entrat|incass|rimbors|bonific|versament|accredit|mancia|vendit|regalo (?:di|della|del))")
_SOLDI = re.compile(r"(?im)^[ \t]{0,60}+[-−–] ?(?:€ ?\d|\d[\d.]*+,\d\d\b|\d[\d.,]*+ ?(?:€|euro\b|(?:di |per |dell[ao] |l['’])?(?:affitt|luce\b|gas\b|acqua\b|bollett|spesa\b|spese\b|benzin|gasoli|diesel|mutu|rat[ae]\b|condomin|telefon|internet|assicurazion|bollo|dentist|medic|farmaci|parrucchier|ristorant|pizzeri|abbonament|palestr|commission|preliev|bancomat|tass|imu\b|tari\b|multa|prestit|bonific|idraulic|elettricist|meccanic|parchegg|autostrad|suppler)))")
_COSE_IN_FILA = re.compile(r"(?im)^[ \t]{0,60}+[-−–] ?\d[\d.,]*+ {0,2}(?:uov|pacc|or[ae]\b|bigliett|bottigli|panin|pizz[ae]\b|birr|succh|pezz|person|sacch|scatol|confezion|litr|lt?\b|kg|hg|gr?\b|ett[io]\b|chil|vasett|lattin|mazz|fett|rotol|metr|fogli\b|copi[ae]\b|sedi[ae]\b|tavol)")
_DA_PRENDERE = re.compile(r"(?im)^[^\n\d]{0,40}\b(?:comprare|acquistare|prendere|portare|serv(?:e|ono)|occorr\w+|mancano|lista (?:della|per la) spesa|ordinare)\b[^\n\d]{0,30}$")


def _che_segni(t: str) -> bool:
    """In questo documento «-20» vuol dire venti in meno, e non e' il trattino di un elenco."""
    righe = _UN_MENO.findall(t)
    if _UN_PIU.search(t) or _IL_SALDO.search(t) or _MOVIMENTI.search(t) or _ENTRA.search(t) and _SOLDI.search(t):
        return True
    if not _IN_CASSA.search(t):
        return False
    return bool(_SOLDI.search(t)) or len(_COSE_IN_FILA.findall(t)) * 2 < len(righe) and any(float(n) > 12 for n in re.findall(r"(?m)^[ \t]{0,60}+[-−–] ?(\d{1,6})(?![\d.,])", t))   # «In cassa 200 euro», e sotto «-6 uova»


def coi_segni(testi) -> set[str]:
    """Le righe «-20 luce» dei documenti dove il meno e' un meno: lo dice il documento intero, e chi legge una riga alla volta non lo sa piu' («+900 stipendio» stava tre righe sotto, e il saldo usciva 1.325 al posto di 475: 2/1/2027)."""
    fuori: set[str] = set()
    for t in testi:
        if not isinstance(t, str) or not _UN_MENO.search(t := t[:200_000]) or not _che_segni(t):
            continue
        in_elenco, elenco = [], False
        for riga in t.split("\n"):   # «Comprare:», e sotto «-3 torte»: fino alla riga vuota sono cose, anche se sopra c'e' scritto quanto c'e' in cassa
            elenco = bool(riga.strip()) and (elenco or bool(_DA_PRENDERE.match(riga)))
            if not elenco:
                in_elenco.append(riga)
        fuori.update(m["k"].rstrip() for m in _UN_MENO.finditer("\n".join(in_elenco)))
    return fuori


def numeri(testo: str, punto: bool = False, meno: set[str] | frozenset = frozenset()) -> list[float]:
    """Tutti i numeri di un testo, in fila. «−84,30» e' meno; «-3 uova» in cima alla riga e' un trattino di un elenco; «3,7,12,15» sono quattro numeri; «n.5», «€.12,50» si leggono (2/1/2027)."""
    fuori, segni = [], bool(_UN_PIU.search(testo[:200_000]))   # «+900,00 stipendio»: in quell'elenco i segni sono segni
    for m in _MUCCHIO.finditer(testo[:200_000]):
        t, segno = m["n"], 1
        if m["meno"]:
            in_cima = not testo[max(0, testo.rfind("\n", 0, m.start()) + 1, m.start() - 4):m.start()].strip()
            if in_cima and meno and (k := _UN_MENO.match(testo[m.start():m.end() + 24])) and k["k"].rstrip() in meno:
                fuori += [-v for v in [numero(t, punto)] if v is not None]
                continue
            else:
                staccato = testo[m.end("meno")] == " "
            dopo = testo[m.end():m.end() + 12]
            segno = 1 if staccato or in_cima and not segni and _COSE.match(dopo) and not (re.search(r"[.,]\d\d\Z", t) and not _MISURA.match(dopo)) else -1   # «-20,00 luce» e' un'uscita, «-3 uova» e «-1,50 l di latte» sono trattini
        if t.count(",") >= 2 and not re.fullmatch(r"\d{1,3}(?:,\d{3})+\.\d{1,6}", t) or t.count(".") >= 2 and not re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,6})?", t):   # un elenco attaccato, una data
            vv = [numero(x, punto) for x in (re.split(r"[.,]", t) if "." in t else t.split(","))]
        else:
            vv = [numero(t, punto)]
        fuori += [v * (segno if i == 0 else 1) for i, v in enumerate(vv) if v is not None]
    return fuori


def pezzi(riga: str) -> list[str]:
    """La riga divisa ai punti e virgola e alle virgole, senza rompere i numeri coi decimali: «12 litri, 21,48 euro», «Ada;12,50;3» (2/1/2027)."""
    def decimale(t: str, i: int) -> bool:
        prima, dopo = re.search(r"(?<![\d,])\d{1,9}\Z", t[max(0, i - 11):i]), re.match(r"\d{1,7}(?![\d]|,\d)", t[i + 1:i + 10])
        return bool(prima and dopo) and (len(dopo[0]) <= 2 or len(dopo[0]) == 3 and len(prima[0]) <= 2 and bool(re.match(r" ?(?:kg|g|gr|hg|l|lt|ml|cl|m|km|mq|mc|litr[io]|chil[io]|metr[io]|grammi)\b|\s*(?:[,;]|\Z)", t[i + 1 + len(dopo[0]):i + 14], re.I)))
    t, da, fuori = riga[:200_000], 0, []
    for m in re.finditer(r"[,;]", t):
        if m[0] == ";" or not decimale(t, m.start()):
            fuori.append(t[da:m.start()])
            da = m.end()
    return [p.strip() for p in [*fuori, t[da:]] if p.strip()]


# «VOLPE: Ci sta, ci sta.», «Ada (ridendo): no», «12/11/26, 14:03 - Ada: arrivo»
_DICE = re.compile(r"\s{0,8}(?:\[?(?P<quando>\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4},? {1,2}\d{1,2}[:.]\d\d(?:[:.]\d\d)?)\]?\s{0,2}[-–]?\s{0,2})?\*{0,2}(?P<chi>[^\W\d_][\w'’.]{0,24}(?: [\w'’.&]{1,24}){0,3})\*{0,2}(?: ?\([^()\n]{1,80}\))?\*{0,2} ?:\*{0,2}(?:\s{1,4}(?P<testo>\S.*)|\s{0,4}\Z)")
_PARTE_DEL_TESTO = re.compile(r"\s{0,8}(?:scena|atto|quadro|parte|capitolo|prologo|epilogo|intervallo|sequenza|episodio)\b", re.I)


def battute(testo: str) -> list[dict]:
    """Un copione, un'intervista, una chat salvata: una riga per ogni «NOME: quello che dice», con la parte in cui sta e quella che viene subito prima. Le indicazioni fra parentesi restano fuori (2/1/2027)."""
    fuori, parte = [], ""
    for riga in testo[:400_000].split("\n"):
        r = riga.strip()
        if not r or r[0] == "(" and r[-1] == ")" or r[0] == "[" and r[-1] == "]":
            continue
        m = _DICE.match(r[:20_000])
        if _PARTE_DEL_TESTO.match(r) and len(r) <= 120 and not (m and m["testo"] and fuori and any(b["chi"] == m["chi"] for b in fuori)):
            parte = r
        elif m and (m["testo"] or m["chi"].isupper()):
            fuori.append({"parte": parte, "chi": m["chi"].strip(), "testo": m["testo"] or "", "quando": m["quando"] or "", "prima_chi": fuori[-1]["chi"] if fuori else "", "prima_testo": fuori[-1]["testo"] if fuori else ""})
        elif fuori and fuori[-1]["parte"] == parte:   # la battuta che va a capo
            fuori[-1]["testo"] = f"{fuori[-1]['testo']} {r}".strip()
    for prima, b in zip(fuori, fuori[1:]):   # «prima» con tutta la battuta, anche quella andata a capo
        b["prima_testo"] = prima["testo"]
    return fuori


# «Ugo Verdi, 28 dicembre» e sotto quello che ha scritto: i messaggi ricopiati in un file
_CHI_SCRIVE = re.compile(r"\s{0,8}(?:da: ?|from: ?)?\*{0,2}(?P<chi>[^\W\d_][\w'’.]{0,24}(?: [\w'’.&]{1,24}){0,3})\*{0,2}(?:,| [-–]| ?\() ?(?P<quando>(?:(?:lun|mar|mer|gio|ven|sab|dom)[a-zì]{0,6},? )?(?:il )?\d{1,2}°?(?:[/.-]\d{1,2}(?:[/.-]\d{2,4})?| (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]{0,8}(?: \d{4})?)"
                         r"(?:,? (?:ore |alle |h )?\d{1,2}[:.]\d\d)?)\)?\*{0,2}(?: ?: ?(?P<testo>\S.*))?\s*", re.I)


def messaggi(testo: str) -> list[dict]:
    """[{"chi", "quando", "testo"}]: ogni messaggio intero, con chi l'ha scritto sopra. I programmi cercavano il nome nella riga che dice «ci ritiriamo», e li' c'e' solo «io e Piero» (il torneo di briscola, 2/1/2027)."""
    fuori = []
    for riga in testo[:400_000].split("\n"):
        r = riga.strip()
        if (m := _CHI_SCRIVE.fullmatch(r[:2000])) and all(p[0].isupper() or p in ("di", "de", "del", "della", "dello", "da", "la", "e") for p in m["chi"].split()):
            fuori.append({"chi": m["chi"].strip(), "quando": m["quando"], "testo": m["testo"] or ""})
        elif r and fuori:
            fuori[-1]["testo"] = f"{fuori[-1]['testo']}\n{r}".strip()
    return fuori


def sono_messaggi(testo) -> bool:
    """Almeno due, e sotto ogni nome c'e' scritto qualcosa."""
    mm = messaggi(testo) if isinstance(testo, str) else []
    return len(mm) >= 2 and sum(len(m["testo"]) >= 8 for m in mm) >= len(mm) * .8


def e_un_dialogo(testo) -> bool:
    """Almeno sei battute, e almeno due persone che parlano piu' di una volta."""
    bb = battute(testo) if isinstance(testo, str) else []
    dette = [b["chi"].lower() for b in bb]
    return len(bb) >= 6 and sum(dette.count(x) >= 2 for x in list(set(dette))[:60]) >= 2 and len(bb) >= len([r for r in testo.split("\n") if r.strip()]) / 3


def arrotondati(a: float, b: float) -> bool:
    """Lo stesso numero, salvo il mezzo centesimo; o uno dei due e' l'altro arrotondato: 15,98 e 16,0. «12,50» e «12,40» no, e con le centinaia 1.250 e 1.249,95 sono cinque centesimi di differenza."""
    if abs(a - b) <= .0051:
        return True
    cifre = lambda x: 0 if "e" in (r := repr(float(x))) else len(r.partition(".")[2].rstrip("0"))  # noqa: E731
    (n, corto), (_m, lungo) = sorted(((cifre(a), a), (cifre(b), b)), key=lambda x: x[0])
    return max(abs(a), abs(b)) < 100 and _m > max(n, 1) and abs(tondo(lungo, max(n, 1)) - corto) < 1e-9


def ore(x) -> float | None:
    """«9:30» → 9.5; «00:30» → 0.5; «9» → 9."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    m = re.fullmatch(r"\s*(\d{1,3})(?:[:.]([0-5]\d)(?::([0-5]\d))?)?\s*", x[:20]) if isinstance(x, str) else None
    return int(m[1]) + int(m[2] or 0) / 60 + int(m[3] or 0) / 3600 if m else None


def durata(da, a) -> float | None:
    """Le ore fra due orari: «20:30» e «00:30» → 4. Chi esce a un'ora piu' piccola di quella in cui e' entrato e' uscito il giorno dopo."""
    x, y = ore(da), ore(a)
    return None if x is None or y is None else y - x + (24 if y < x else 0)


def in_fascia(da, a, dopo=None, prima=None) -> float | None:
    """Di quelle ore, quante cadono dopo le 20 (dopo), prima delle 20 (prima), o fra le 22 e le 6 (dopo e prima). Un'AI lo faceva con float("22.30"), e mezz'ora diventava diciotto minuti (1/1/2027)."""
    x, y, d, p = ore(da), ore(a), ore(dopo) if dopo is not None else None, ore(prima) if prima is not None else None
    if x is None or y is None or dopo is not None and d is None or prima is not None and p is None:
        return None
    y += 24 if y < x else 0
    dentro = lambda inizio, fine: max(0.0, min(y, fine) - max(x, inizio))  # noqa: E731
    if d is None:
        return dentro(0, p)
    if p is None:
        return dentro(d, 48)
    return dentro(d, p) + dentro(d + 24, p + 24) if d < p else dentro(0, p) + dentro(d, p + 24) + dentro(d + 24, 48)


class Riga(dict):
    """Una riga dei dati. Una colonna che non c'e' si dice, anche con .get(): «m.get("Annata")» in un foglio senza annate dava sempre niente, e le bottiglie rimaste erano quelle di partenza (1/1/2027)."""


class _Pronto(dict):
    """defaultdict e Counter: quello che manca nasce da solo."""
    nasce = None


def tondo(x, n=None):
    """round() come lo fanno tutti: 6,125 → 6,13. Quello di Python, a meta' esatta, va al pari."""
    if not isinstance(x, (int, float)) or isinstance(x, int) and not (n or 0) < 0 or not abs(x) < 1e15:
        return round(x, n) if n else round(x)
    n = max(-12, min(int(n or 0), 12))
    v = Decimal(str(round(x, 9))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP)
    return float(v) if n > 0 else int(v)


def festivo(x) -> bool:
    """Una domenica o una festa italiana (Natale, 8 dicembre, Pasquetta…)."""
    from .da_stampare import feste
    d = data(x)
    return d is not None and (d.weekday() == 6 or d in feste(d.year))


_IN_PAROLE = re.compile(r"\s*(?:(?:lun|mar|mer|gio|ven|sab|dom)[a-zìi']{0,7},?\s{1,3})?(\d{1,2})[°º]?\s{1,3}(?:di\s{1,3})?(gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)[a-z]{0,6}\.?,?\s{1,3}(?:del\s{1,3})?(\d{4})\s*\Z", re.I)
_TRE_LETTERE = "gen feb mar apr mag giu lug ago set ott nov dic".split()


def data(x, *resto) -> datetime.date | None:
    """«12/12/2026», «2026-12-12», «sabato 12 dicembre 2026» → la data; data(2026, 12, 25) anche."""
    if resto:
        return datetime.date(int(x), *map(int, resto[:2]))
    if isinstance(x, datetime.datetime):
        return x.date()
    if isinstance(x, datetime.date):
        return x
    t = x[:40] if isinstance(x, str) else ""
    try:
        if m := _IN_PAROLE.match(t):
            return datetime.date(int(m[3]), _TRE_LETTERE.index(m[2].lower()) + 1, int(m[1]))
        if m := re.match(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", t):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.match(r"\s*(?:(?:lun|mar|mer|gio|ven|sab|dom)[a-zìi']{0,7},?\s{1,3})?(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?\s*$", t):
            return datetime.date(int(m[3]) + (2000 if len(m[3]) < 3 else 0), int(m[2]), int(m[1]))
    except ValueError:
        pass
    return None


def oggi() -> datetime.date:
    return datetime.datetime.now(ZoneInfo("Europe/Rome")).date()


_I_MESI = {"it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre", "en": "January February March April May June July August September October November December",
           "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember", "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
           "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro"}


def data_a_parole(x, lingua="it") -> str | None:
    """«12/03/1971» → «12 marzo 1971», il primo del mese «1° marzo 2027»; None se non e' una data (1/1/2027: negli attestati, accanto al luogo di nascita)."""
    if (d := data(x)) is None:
        return None
    lingua = str(lingua)[:2].lower() if str(lingua)[:2].lower() in _I_MESI else "it"
    mese = _I_MESI[lingua].split()[d.month - 1]
    return f"{d.day}{'.' if lingua == 'de' else '°' if lingua == 'it' and d.day == 1 else 'er' if lingua == 'fr' and d.day == 1 else ''}{' de' if lingua in ('es', 'pt') else ''} {mese}{' de' if lingua in ('es', 'pt') else ''} {d.year}"


def soldi(x, lingua="it") -> str | None:
    """1250.5 → «1.250,50» («1,250.50» in inglese), senza il segno dell'euro; None se non e' un numero."""
    v = numero(x)
    if v is None or not abs(v) < 1e13:
        return None
    t = f"{tondo(v, 2):,.2f}"
    return t if str(lingua)[:2].lower() == "en" else t.replace(",", " ").replace(".", ",").replace(" ", ".")


_FEMMINA = re.compile(r"(?:f|fem|femmin[ae]|femminile|donna|sig\.? ?r?a\.?|signor(?:a|ina)|dott\.? ?ssa|dottoressa|prof\.? ?ssa|professoressa|female|woman|mrs\.?|ms\.?|miss|w|weiblich|frau|femme|mme|mlle|mujer|sra\.?|feminino)", re.I)
_MASCHIO = re.compile(r"(?:m|masch?i?o?|maschile|uomo|sig\.?r?|signor|signore|dott\.?|dottor|dottore|prof\.?|professore|male|man|mr\.?|männlich|herr|homme|hombre|sr\.?|masculino)", re.I)


_NUMERI = re.compile(r"(?<![\d.,])(?:\d{1,3}(?:\.\d{3}){1,4}+(?:,\d{1,4})?|\d{1,15}(?:[.,]\d{1,6})?)(?!\d)")
_TITOLI = {"sig", "ra", "ssa", "signor", "signora", "signorina", "sigra", "sign", "dott", "dottor", "dottoressa", "ing", "avv", "geom", "prof", "professor", "professoressa", "don", "maestra", "maestro", "mr", "mrs"}
_VIAGGIO = {"a", "ad", "al", "alla", "da", "dal", "dalla", "per", "in", "contro", "e", "o", "non", "con", "su"}   # «da Roma a Milano» girato e' un'altra cosa


def _il_nome(x: str) -> str:
    piano = "".join(c for c in unicodedata.normalize("NFD", x[:2000].casefold()) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", piano)) or " ".join(x[:2000].split())


_CODA = re.compile(r"\w\s?([+\-−#*]{1,3})\s*\Z")


def stesso_nome(a: str, b: str) -> bool:
    """«Conti, Dario» e «Dario Conti». Non «Milano - Roma» e «Roma - Milano», ne' «0+» e «0-» (2/1/2027)."""
    code = [(m[1].replace("−", "-") if (m := _CODA.search(x)) else "") if len(x) <= 8 else "" for x in (a, b)]
    x, y = _il_nome(a), _il_nome(b)
    if code[0] != code[1] or any(re.search(r"(?<!\w)[^\W\d_a-zà-ÿ]", z) and any(p[:1].islower() and _il_nome(p) not in _PRIMA_DEL_COGNOME for p in z[:200].split()) for z in (a, b)) and x != y:   # «Ada batte Ugo»
        return False
    if x == y:
        return True
    pa, pb = ([_il_nome(p) if re.search(r"\w", p) else "" for p in z[:200].split()] for z in (a, b))
    return 2 <= len(pa) <= 4 and sorted(pa) == sorted(pb) and all(p and all(q.isalpha() for q in p.split()) for p in pa) and not _VIAGGIO & {*x.split()}


_PRIMA_DEL_COGNOME = frozenset("de di del della dello dei degli d da dal dalla dalle lo la li van von".split())
_M = r"[A-ZÀ-ÖØ-Þ][\w'’.]{0,30}"
_DUE_NOMI = re.compile(rf"(?<!\w){_M}(?: (?:e|ed|and|con) | ?[/&+,] ?){_M}|(?<!\w){_M} [-–] {_M} {_M}")
_DI_BATTESIMO = frozenset("ada adele agnese aldo alessandra alessandro alessia alessio alice amedeo amina anita anna antonella antonio arianna beatrice bea beppe bianca bruno camilla carla carlo carmela carmen caterina cecilia chiara cinzia claudia claudio cristina cristiano daniela daniele dario davide diego donatella edoardo elena eleonora elia elio elisa emanuela emanuele emma enrico enzo erica ernesto ettore eva fabio fabrizio federica federico filippo fiona flavia flavio francesca francesco franco fulvio gabriele gabriella gaia giacomo gianluca gianni ginevra gino giorgia giorgio giovanna giovanni giulia giuliana giulio giuseppe giuseppina grazia greta guido ida ilaria ines irene ivan ivo jacopo laura lea leonardo leo lia lidia linda lino livia lorenza lorenzo luca lucia luciana luciano lucio luigi luisa maddalena manuela marcella marcello marco margherita maria marina mario marisa marta martina massimo matilde matteo maurizio mauro michela michele mirko monica nadia nicola nicolo nina noemi olga omar oscar ottavia paola paolo patrizia pia piero pietro pino raffaele raffaella renata renato renzo riccardo rita roberta roberto rocco romano rosanna salvatore samuele sandra sandro sara sergio silvana silvia silvio simona simone sofia sonia stefania stefano susanna teresa tina tommaso ugo umberto valentina valeria valerio vera veronica vincenzo viola virginia vito vittoria vittorio walter yara zoe".split())
_UN_LOCALE = frozenset("panificio bar ristorante pizzeria trattoria farmacia studio ditta officina ferramenta panetteria forno macelleria pasticceria gelateria hotel albergo impresa edicola libreria cartoleria lavanderia salumeria autofficina carrozzeria tipografia srl spa snc sas".split())
_UNA_VIA = re.compile(r"(?i)\s{0,3}(?:via|viale|vicolo|piazza|piazzale|corso|largo|strada|contrada)\s(?!.*\d)")


def _netto(x: str) -> str:
    """Il nome senza il numero che ha accanto: «12 Ada Conti», «Ada Conti 1985», «Conti (interno 4)», «Ditta Conti». «Ada Conti 2» e «Farina 00» restano: sono un'altra persona, e un'altra farina."""
    y = re.sub(r"\([^()]{0,100}\)", " ", x[:300])
    y = re.sub(r"(?i)\A\s*(?:(?:n|nr)[.°º]? ?)?\d{1,4}\s?[).:°-]?\s+(?=[^\W\d_]{2})", "", y)
    y = re.sub(r"(?i)(?<=[\w)])\s+\d{1,5}(?:[.,]\d{1,3})?\s?(?:kg|hg|gr?|chil[oi]|gramm[oi]|lt?|cl|ml|litr[oi]|euro|€|pz|pezzi|or[ae]|h)\.?\s*\Z", "", y)   # «Farina 00 1 kg», «Ada Conti 30 euro»
    y = re.sub(r"\A\s*ditta\s+(?=\w)", "", re.sub(r"\s*\+\s*\d{1,2}\s*\Z", "", y), flags=re.I)
    y = re.sub(r"(?i)(?<=\w)\s+(?:s\.?r\.?l\.?s?|s\.?n\.?c\.?|s\.?p\.?a\.?|s\.?a\.?s\.?|fresc(?:o|a|hi|he)|semolat[oa]|biologic(?:o|a|i|he)|bio)\s*\Z", "", y)   # «Conti srl», «uova fresche»
    if not _UNA_VIA.match(re.sub(r"\d", "", y)) and len(re.findall(r"[^\W\d_]{2,}", y)) >= 2:
        y = re.sub(r"\s+(?:\d{2,}(?:[.,]\d{1,2})?|[1-5]\s?[A-Z])\s*\Z", "", y)   # «Ada Conti 1985», «Ada Conti 3 B»
    return " ".join(y.split()) or x


def _accanto(x: str) -> set[str]:
    """Quello che _netto() ha tolto e che puo' farne un'altra cosa: il 42 di «Maglia Rossa 42», il 1985 di «Ada Conti 1985», l'srl. Il numero dell'elenco («7) Ada») e «+ 1» no."""
    y = re.sub(r"\A\s*(?:(?:n|nr)\.? ?)?\d{1,4}\s?[).:°-]\s*(?=[^\W\d_]{2})", "", re.sub(r"\s*\+\s*\d{1,2}\s*\Z", "", x[:300]))
    y = re.sub(r"(?i)\A\s*ditta\s+|\([^()\d]{0,100}\)", " ", y)
    y = re.sub(r"(?i)(?<=\b\d)\s+(?=[a-z]\b(?!\.))", "", y)   # «3 B» e «3B»
    resta = re.findall(r"[^\W_]+", _netto(x).lower())
    return {p for p in re.findall(r"[^\W_]+", re.sub(r"\b([a-z])\.(?=[a-z]\b)", r"\1", y.lower())) if p not in resta}


_UN_ALTRO = frozenset("jr junior sr senior figlio figlia padre madre nipote bis ter ii iii iv nuovo nuova vecchio vecchia".split())


def parole_del_nome(x: str) -> list[str] | None:
    """Le parole di un nome, col «De Luca» e il «D'Angelo» tutti d'un pezzo: «Luca» non e' «Anna De Luca». None = non e' un nome di persona: «latte di mandorla»."""
    fuori, attesa = [], ""
    for p in re.findall(r"[^\W_]+(?:['’][^\W\d_]{2,})?\.?", x[:200]):
        piano = _il_nome(p).replace(" ", "")
        if not attesa and len(piano) > 0 and piano in _PRIMA_DEL_COGNOME and not p.endswith("."):
            attesa, minuscola = piano, p.islower()
            continue
        if attesa and minuscola and p[:1].islower() and (not x.islower() or attesa in ("di", "del", "della", "dello", "dei", "degli")):
            return None
        fuori.append(attesa + piano)
        attesa = ""
    return fuori + ([attesa] if attesa else [])


def sesso(x) -> str | None:
    """«F», «Sig.ra», o un codice fiscale (le donne hanno il giorno di nascita piu' 40) → «F» o «M»; None se non si sa di sicuro. Dal nome di battesimo no: «Andrea», «Simone», «Nicola»."""
    t = " ".join(x[:40].split()) if isinstance(x, str) else ""
    if m := re.fullmatch(r"[A-Za-z]{6}[0-9LMNPQRSTUVlmnpqrstuv]{2}[A-Za-z]([0-9LMNPQRSTUVlmnpqrstuv]{2})[A-Za-z][0-9LMNPQRSTUVlmnpqrstuv]{3}[A-Za-z]", t):
        giorno = int("".join(c if c.isdigit() else str("LMNPQRSTUV".index(c)) for c in m[1].upper()))   # negli omocodici le cifre sono lettere
        return "F" if 41 <= giorno <= 71 else "M" if 1 <= giorno <= 31 else None
    return "F" if _FEMMINA.fullmatch(t) else "M" if _MASCHIO.fullmatch(t) else None


_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")


def _in_lettere(d: datetime.date, come: str) -> str:
    """strftime coi soli segni delle date in cifre: quello vero, su Linux, con «%999999999d» si prende un giga."""
    if re.search(r"%(?!-?[dm]|[YyAaBb%])", come) or len(come) > 60:
        raise Fermo("le date si scrivono con %d, %m, %Y, %A (il giorno) e %B (il mese)")
    g, m = _GIORNI[d.weekday()], scorte.MESI[d.month - 1]   # i nomi in italiano: il vero strftime li darebbe in inglese
    pezzi = {"d": f"{d.day:02}", "-d": str(d.day), "m": f"{d.month:02}", "-m": str(d.month), "Y": f"{d.year:04}", "y": f"{d.year % 100:02}", "%": "%", "A": g, "a": g[:3], "B": m, "b": m[:3]}
    return re.sub(r"%(-?.)", lambda x: pezzi[x[1]], come)


def _dalle_lettere(x, come):
    """datetime.strptime, per le date."""
    if not isinstance(x, str) or not isinstance(come, str):
        raise TypeError("strptime() vuole due testi")
    if re.search(r"%[^dmYy]", come) or len(come) > 30:
        raise Fermo("strptime qui legge solo le date (%d, %m, %Y, %y): per gli orari ci sono ore() e durata()")
    return datetime.datetime.strptime(x[:60], come).date()


class _Classe:
    """«math», «date», «timedelta»…: un nome con dentro altre cose, che a volte si chiama e a volte fa da tipo."""
    def __init__(self, cose=None, fa=None, tipo=None):
        self.cose, self.fa, self.tipo = cose or {}, fa, tipo


class _Metodo:
    """«conta.get» dato come key=, o «str.lower»."""
    def __init__(self, di, nome, tipo=None):
        self.di, self.nome, self.tipo = di, nome, tipo


class _Funzione:
    def __init__(self, nomi, fissi, corpo, dove):
        self.nomi, self.fissi, self.corpo, self.sopra = nomi, fissi, corpo, (dove, *dove.get("__sopra__", ()))

    def chiama(self, giro: _Giro, a: list, k: dict):
        if len(a) > len(self.nomi) or k and (set(k) - set(self.nomi) or set(k) & set(self.nomi[:len(a)])):
            raise TypeError("i parametri non sono quelli della funzione")
        qui = {"__sopra__": self.sopra}
        if self.fissi:
            qui.update(zip(self.nomi[-len(self.fissi):], self.fissi))
        qui.update(zip(self.nomi, a))
        qui.update(k)
        if any(x not in qui for x in self.nomi):
            raise TypeError("manca un parametro")
        giro.profonde += 1
        if giro.profonde > FONDO:
            raise Fermo("troppe funzioni una dentro l'altra")
        prima = giro.riga   # la riga che la chiama: se poi e' quella a sbagliare, l'errore e' li' e non dentro alla funzione
        try:
            giro.corpo(self.corpo, qui)
            giro.riga = prima
        except _Ritorna as r:
            giro.riga = prima
            return r.v
        except (_Esce, _Continua):
            raise Fermo("«break» o «continue» fuori posto") from None
        finally:
            giro.profonde -= 1
        return None


class _Giro:
    def __init__(self, nomi: dict, passi: int, punto: bool):
        self.passi, self.prossimo, self.fine, self.spazio, self.punto = passi, passi, time.thread_time() + TEMPO, SPAZIO, punto
        self.fondo, self.profonde, self.mondo, self.come = 0, 0, dict(nomi), {}
        self.persi, self.ultimo, self.file, self.accorciati = {}, "", [], {}
        self.meno = coi_segni((nomi["documenti"] if isinstance(nomi.get("documenti"), dict) else {}).values())
        fogli = nomi.get("fogli")
        self.celle = {id(v) for righe in (fogli.values() if isinstance(fogli, dict) else ()) if isinstance(righe, list) for r in righe if isinstance(r, dict) for v in r.values() if isinstance(v, str)}
        self.sue = {n[2:]: getattr(self, n) for n in dir(type(self)) if n.startswith("f_")}
        self.quale = {id(f): n for n, f in self.sue.items()}
        self.tipi = {"int": int, "float": float, "str": str, "list": list, "dict": dict, "bool": bool, "tuple": tuple, "set": set}
        self.quale.update({id(t): n for n, t in self.tipi.items()})
        s = self.sue
        giorno = _Classe({"today": s["oggi"], "fromisoformat": s["data"]}, s["data"], datetime.date)
        durano, contano, pronti = _Classe(fa=self._tempo, tipo=datetime.timedelta), _Classe(fa=self._conta, tipo=dict), _Classe(fa=self._pronto, tipo=dict)
        ora = _Classe({"strptime": _dalle_lettere, "today": s["oggi"], "now": s["oggi"]}, s["data"], datetime.date)
        soli = {"ceil": math.ceil, "floor": math.floor, "trunc": math.trunc, "sqrt": math.sqrt, "fabs": math.fabs, "isnan": math.isnan, "isinf": math.isinf}
        self.semplici = {id(f) for f in (_dalle_lettere, *soli.values())}
        self.moduli = {"math": _Classe({**soli, "inf": math.inf, "pi": math.pi}), "datetime": _Classe({"date": giorno, "timedelta": durano, "datetime": ora}), "collections": _Classe({"defaultdict": pronti, "Counter": contano})}
        self.altri = {"math": self.moduli["math"], "date": giorno, "timedelta": durano, "datetime": ora, "defaultdict": pronti, "Counter": contano}

    def chiudi(self):
        """Le funzioni e il mondo si tengono l'un l'altro: senza scioglierli, la memoria di un programma grande resterebbe occupata."""
        for d in (self.mondo, self.sue, self.come, self.quale, self.altri, self.moduli):
            d.clear()
        if self.spazio < SPAZIO // 2:
            gc.collect()

    # ---- quello che costa
    def _orologio(self):
        if self.passi < 0 or time.thread_time() > self.fine:
            raise Fermo("troppi passi: c'e' un ciclo che non finisce, o i dati sono troppi")
        self.prossimo = self.passi - 300

    def _paga(self, n: int):
        self.passi -= n
        if self.passi < self.prossimo:
            self._orologio()

    def _occupa(self, n: int):
        self.spazio -= n
        if self.spazio < 0:
            raise Fermo("troppa memoria: i dati che crea sono troppi")

    def _nato(self, v, di: int = 0):
        """Una cosa appena fatta: niente di enorme, e quello che pesa («di» = quanto pesa ognuna delle cose nuove dentro)."""
        t = type(v)
        if t is int:
            if not -_INTERO < v < _INTERO:
                raise Fermo("un numero e' diventato troppo grande")
        elif t is complex:
            raise Fermo("la radice di un numero negativo non si fa")
        elif isinstance(v, (str, list, dict, set, tuple)):
            if len(v) > GRANDE:
                raise Fermo("qualcosa e' diventato troppo grande")
            self._occupa(getsizeof(v) + di * len(v))
            if len(v) > 200:
                self._paga(len(v) // 50)
        return v

    def _costa(self, *vv, chiave: bool = False):
        """Quello che si legge tutto, anche dentro (confrontare, ordinare, fare da chiave), conta per quanto e' grande e per quanto va in fondo: una lista che contiene se stessa cento volte fermerebbe il server."""
        livello, visti, fondo = [v for v in vv if isinstance(v, _PIENE)], 0, 0
        if chiave and any(type(v) is int and v.bit_length() > 60 for v in vv):   # 2**61-1, e i suoi multipli, per un dizionario sono tutti uguali
            raise Fermo("un numero cosi' grande non puo' fare da chiave")
        while livello:
            fondo, sotto = fondo + 1, []
            if fondo > 30:
                raise Fermo("troppe cose una dentro l'altra")
            for v in livello:
                if isinstance(v, str):
                    visti += len(v) // 40
                    continue
                visti += 1 + len(v)
                if visti > 2 * GRANDE:
                    raise Fermo("qualcosa e' diventato troppo grande")
                for x in v.values() if isinstance(v, dict) else v:
                    if isinstance(x, _PIENE):
                        if not isinstance(x, str) or len(x) > 40:
                            sotto.append(x)
                    elif chiave and type(x) is int and x.bit_length() > 60:
                        raise Fermo("un numero cosi' grande non puo' fare da chiave")
            livello = sotto
        if visti > 7:
            self._paga(visti // 8)

    def _sta(self, n: int):
        if n > GRANDE:
            raise Fermo("qualcosa e' diventato troppo grande")
        self._paga(n // 40)

    def _leggibile(self, x):
        """Quello che si puo' scorrere, cosi' com'e'."""
        if isinstance(x, types.GeneratorType):   # «sum(… for …)»: un pezzo alla volta, paga da solo
            return x
        if type(x) is _LETTORE:
            return self._nato(list(x))
        if not isinstance(x, (*_PIENE, range)):
            raise TypeError(f"'{type(x).__name__}' object is not iterable")
        self._sta(len(x))
        return x

    def _fila(self, x) -> list:
        """Le cose dentro, in una lista nuova."""
        if isinstance(x, types.GeneratorType):
            fuori = []
            for v in x:
                fuori.append(v)
                if len(fuori) > GRANDE:
                    raise Fermo("qualcosa e' diventato troppo grande")
            return self._nato(fuori)
        x = self._leggibile(x)
        self._occupa(8 * len(x))
        return self._nato(list(x), 32 if isinstance(x, range) else 76 if isinstance(x, (str, _COPPIE)) else 0)

    def _scorre(self, x):
        """Quello che legge un «for»: una lista che cresce intanto si vede crescere, come in Python."""
        return x if isinstance(x, (list, tuple, str, range, _LETTORE)) else self._fila(x)

    def _no(self, che):
        raise Fermo(f"«{che}» usato cosi' non va bene")

    def _chiavi(self, x: list, k: dict, che: str) -> dict:
        """key= e reverse=: le chiavi si calcolano prima, e si paga quello che costa confrontarle."""
        if set(k) - {"key", "reverse"}:
            raise TypeError(f"{che}() ha dei parametri che non conosco")
        if k.get("key") is None:
            self._costa(x)
            fuori = {}
        else:
            chiavi = [self._chiama(k["key"], [v], {}) for v in x]
            self._costa(chiavi)
            lette = iter(chiavi)
            fuori = {"key": lambda _v: next(lette)}
        self._paga(len(x) * len(x).bit_length() // 16)
        return {**fuori, "reverse": bool(k["reverse"])} if "reverse" in k else fuori

    # ---- le funzioni che ci sono
    def f_len(self, x):
        return len(x)

    def f_sum(self, x, /, start=0):
        if isinstance(start, str):
            raise TypeError("sum() can't sum strings")
        if isinstance(start, (list, tuple)):   # «sum(liste, [])»: una lista sola, senza rifarla ogni volta
            fuori = list(start)
            for v in self._leggibile(x):
                if type(v) is not type(start):
                    raise TypeError("sum() di cose diverse")
                fuori += v
                self._paga(1 + len(v) // 40)
                if len(fuori) > GRANDE:
                    raise Fermo("qualcosa e' diventato troppo grande")
            return self._nato(type(start)(fuori))
        return self._nato(sum(self._leggibile(x), start))

    def f_any(self, x):
        return any(self._leggibile(x))

    def f_all(self, x):
        return all(self._leggibile(x))

    def _estremo(self, quale, x, k):
        if "default" in k and len(x) == 1:
            k, riserva = {n: v for n, v in k.items() if n != "default"}, [k["default"]]
        else:
            riserva = None
        vv = self._fila(x[0]) if len(x) == 1 else list(x)
        if not vv and riserva:
            return riserva[0]
        if "reverse" in k:
            raise TypeError("min() e max() non hanno reverse")
        return quale(vv, **self._chiavi(vv, k, "max"))

    def f_min(self, *x, **k):
        return self._estremo(min, x, k)

    def f_max(self, *x, **k):
        return self._estremo(max, x, k)

    def f_sorted(self, x, /, **k):
        vv = self._fila(x)
        return sorted(vv, **self._chiavi(vv, k, "sorted"))

    def f_next(self, x, *se_no):
        if not isinstance(x, (types.GeneratorType, _LETTORE)):
            x = iter(self._fila(x))
        return next(x, *se_no[:1])

    def f_iter(self, x):
        return iter(self._fila(x))

    def f_int(self, x=0):
        return int(x) if not isinstance(x, str) or len(x) < 30 else self._no("int")

    def f_float(self, x=0.0):
        return float(x) if not isinstance(x, str) or len(x) < 60 else self._no("float")

    def f_str(self, x=""):
        return self._testo(x)

    def f_bool(self, x=False):
        return bool(x)

    def f_list(self, x=()):
        return self._fila(x)

    def f_tuple(self, x=()):
        return self._nato(tuple(self._fila(x)))

    def f_set(self, x=()):
        vv = self._fila(x)
        self._costa(vv, chiave=True)
        return self._nato(set(vv))

    def f_dict(self, x=(), /, **k):
        if not isinstance(x, dict):
            x = self._fila(x)
            self._costa([v[0] if isinstance(v, (list, tuple)) and v else v for v in x], chiave=True)
        else:
            self._sta(len(x))
        return self._nato({**dict(x), **k}, 40)

    def f_range(self, *x):
        return range(*x)

    def f_enumerate(self, x, start=0):
        return self._nato(list(enumerate(self._leggibile(x) if not isinstance(x, types.GeneratorType) else self._fila(x), start)), 100)

    def f_zip(self, *x, strict=False):
        vv = [self._fila(v) for v in x]
        self._occupa(min(map(len, vv), default=0) * (48 + 8 * len(vv)))
        return self._nato(list(zip(*vv, strict=bool(strict))))

    def f_map(self, f, *x):
        return self._nato([self._chiama(f, list(v), {}) for v in zip(*[self._fila(v) for v in x])])

    def f_filter(self, f, x):
        return self._nato([v for v in self._fila(x) if (self._chiama(f, [v], {}) if f is not None else v)])

    def f_reversed(self, x):
        return self._fila(x)[::-1]

    def f_isinstance(self, x, t):
        tt = [q.tipo if isinstance(q, _Classe) else q for q in (t if isinstance(t, tuple) else (t,))]
        if not all(isinstance(q, type) for q in tt):
            raise TypeError("isinstance() vuole un tipo")
        return isinstance(x, tuple(tt))

    def f_type(self, x):
        if isinstance(x, dict):
            return dict
        return type(x) if type(x) in self.tipi.values() else self._no("type")

    def f_abs(self, x):
        return abs(x)

    def f_divmod(self, a, b):
        return divmod(a, b)

    def f_pow(self, a, b):
        return self._due(ast.Pow, a, b)

    def f_ord(self, x):
        return ord(x)

    def f_chr(self, x):
        return chr(x)

    def f_round(self, x, ndigits=None):
        return tondo(x, ndigits)

    def f_print(self, *_x, **_k):
        return None

    def _letto(self, v, *testi):
        """Un testo con dentro una cifra a cui si risponde None si segna: il programma di solito lo salta, e «12,50-» sparirebbe dal conto senza dirlo (1/1/2027). Se subito dopo ne legge un pezzo fatto da lui (non un'altra casella: dopo «7½» puo' venire un «7»), l'ha spezzato."""
        for x in testi:
            if not isinstance(x, str):
                continue
            if v is not None:
                if self.ultimo and id(x) not in self.celle and x and x in self.ultimo and not re.search(r"\d", self.ultimo.replace(x, "", 1)) and self.persi.get(self.ultimo):
                    self.persi[self.ultimo] -= 1
                self.ultimo = ""
            elif re.search(r"\d", x[:60]) and (x in self.persi or len(self.persi) < 200):
                self.ultimo = x[:60]
                self.persi[self.ultimo] = self.persi.get(self.ultimo, 0) + 1
        return v

    def f_numero(self, x):
        n = numero(x, self.punto)
        if n is None and isinstance(x, str) and (m := _COLLA_MISURA.fullmatch(x[:60].strip())):   # «25 litri», «km 49.470»: la misura non e' un'altra cosa (AI vera, 2/1/2027)
            n = numero(m["a"] or m["b"], self.punto)
        return self._letto(n, x)

    def f_numeri(self, x):
        """Tutti i numeri di un testo, scritti all'italiana: «km 49.214, 12 litri, 21,48 euro» → [49214, 12, 21.48]. Un'AI spezzava 49.214 in 49 e 214 (2/1/2027)."""
        t = x if isinstance(x, str) else ""
        self._paga(len(t) // 20 + 2)
        return self._nato([int(v) if v == int(v) else v for v in numeri(t, self.punto, self.meno)], 40)

    def f_pezzi(self, x):
        """La riga divisa alle virgole, senza rompere i numeri: «12 litri, 21,48 euro» → ["12 litri", "21,48 euro"] (2/1/2027)."""
        t = x if isinstance(x, str) else ""
        self._paga(len(t) // 20 + 2)
        return self._nato(pezzi(t), 60)

    def f_battute(self, x):
        t = x if isinstance(x, str) else ""
        self._paga(len(t) // 10 + 2)
        return self._nato([self._nato(b, 200) for b in battute(t)])

    def f_messaggi(self, x):
        t = x if isinstance(x, str) else ""
        self._paga(len(t) // 10 + 2)
        return self._nato([self._nato(m, 200) for m in messaggi(t)])

    def f_girone(self, squadre, giorni, campi=1, non_puo=None):
        """Il calendario di un torneo tutti contro tutti (girone.py)."""
        squadre, giorni = self._fila(squadre), [data(g) if isinstance(g, str) and data(g) else g for g in self._fila(giorni)]
        non_puo = {k: [data(g) if isinstance(g, str) and data(g) else g for g in (v if isinstance(v, (list, tuple, set, frozenset)) else [v])] for k, v in dict(non_puo or {}).items()}
        self._costa(squadre, giorni, non_puo)
        self._paga(20_000)
        try:
            fatto = girone.calendario(squadre, giorni, campi, non_puo)
            self.file.append({"girone": girone.messo_dentro(squadre, giorni, campi, non_puo)})
        except girone.Impossibile as exc:
            raise Fermo(f"girone: {exc}") from exc
        except TypeError as exc:
            raise Fermo("girone: «giorni» e' una lista di date, e «non_puo» un dizionario {squadra: [date]}") from exc
        return fatto

    def f_mescola(self, x):
        """Le stesse cose in un ordine tirato a sorte: per un sorteggio un'AI provava con hash() e id() (2/1/2027)."""
        return self._nato(random.sample(vv := self._fila(x), len(vv)))

    def f_ore(self, x):
        return self._letto(ore(x), x)

    def f_durata(self, da, a, dopo=None, prima=None):
        v = durata(da, a) if dopo is None and prima is None else in_fascia(da, a, dopo, prima)
        return v if v is not None else self._letto(v, *(x for x in (da, a, dopo, prima) if x is not None and ore(x) is None))

    def f_data(self, x, *resto, **k):
        return data(x, *resto, *(k[n] for n in ("year", "month", "day") if n in k)) if resto or k else self._letto(data(x), x)

    def f_festivo(self, x):
        self._letto(data(x), x)
        return festivo(x)

    def f_data_a_parole(self, x, lingua="it"):
        return self._letto(data_a_parole(x, lingua), x)

    def f_soldi(self, x, lingua="it"):
        return self._letto(soldi(x, lingua), x)

    def f_metti_in_fila(self, nomi, non_vicini=(), chi=None, primo=None, ultimo=None, prima=(), posti=None, distanza=1, in_tondo=False, vicini=()):
        """L'ordine che rispetta le regole lo cerca fila_giusta.py; quello che non si e' potuto evitare resta scritto."""
        self._costa(nomi, list(non_vicini or ()), dict(chi or {}), list(prima or ()), dict(posti or {}))
        self._paga(20_000)
        try:
            fila, restano, certo = fila_giusta.in_fila(self._fila(nomi), non_vicini, chi, primo, ultimo, prima, posti, distanza, in_tondo, vicini)
        except fila_giusta.Impossibile as exc:
            raise Fermo(f"metti_in_fila: {exc}") from exc
        self.file.append({"ordine": fila, "vicini": restano, "certo": certo})
        return list(fila)

    def f_turni(self, posti, persone, quanti=1, non_puo=None, massimo=None, riposo=0, fissi=None):
        self._costa(list(posti or ()), list(persone or ()), dict(non_puo or {}), dict(fissi or {}))
        self._paga(20_000)
        try:
            fatti = fila_giusta.turni(self._fila(posti), self._fila(persone), quanti, non_puo, massimo, riposo, fissi)
        except fila_giusta.Impossibile as exc:
            raise Fermo(f"turni: {exc}") from exc
        self.file.append({"turni": fatti})
        return {k: list(v) for k, v in fatti.items()}

    def f_giorni(self, dal, al, ogni=1, solo=None, tranne=()):
        """Le date che contano, da un giorno a un altro (scorte.py)."""
        return self._scorte(scorte.giorni, data(dal), data(al), ogni, solo, tranne)

    def f_scorta(self, ci_sono, al_giorno, quando, confezione=None):
        """Fino a quando basta una cosa che si consuma (scorte.py)."""
        fatta = self._scorte(scorte.scorta, ci_sono, al_giorno, quando, confezione)
        self.file.append({"scorta": fatta})
        return dict(fatta)

    def f_piu_tempo(self, giorno, anni=0, mesi=0, settimane=0, giorni=0):
        """Il giorno tanto tempo dopo, o prima col meno: il 31 agosto piu' sei mesi e' l'ultimo di febbraio. «anno + 1» e 365 giorni sbagliano."""
        d = data(giorno)
        for quanto, che in ((anni, "anni"), (mesi, "mesi"), (settimane, "settimane"), (giorni, "giorni")):
            if isinstance(quanto, bool) or not isinstance(quanto, (int, float, Decimal)) or quanto != quanto or abs(quanto) > 40_000:
                raise Fermo(f"piu_tempo: «{che}» vuole un numero")
            if che == "anni" and quanto != int(quanto):   # un anno e mezzo
                quanto, che = quanto * 12, "mesi"
            if quanto != int(quanto):
                raise Fermo(f"piu_tempo: «{che}» vuole un numero intero (mezzo anno = mesi=6, un mese e mezzo = mesi=1, giorni=15)")
            if d is not None and quanto:
                d = scadenze_contate.piu(d, int(quanto), che)
        if d is None:
            raise Fermo("piu_tempo: il primo valore dev'essere una data, data(anno, mese, giorno)")
        return d

    def f_settimana(self, giorno):
        """«da lunedì 7 a domenica 13 dicembre 2026» (scorte.py)."""
        return self._scorte(scorte.settimana, data(giorno))

    def _scorte(self, fai, *x):
        self._costa(*(v for v in x if v is not None))
        self._paga(4_000)
        try:
            return fai(*x)
        except scorte.Sbagliato as exc:
            raise Fermo(f"{fai.__name__}: {exc}") from exc

    def f_sesso(self, x):
        return sesso(x)

    def f_uguale(self, a, b):
        """«VOLPE» e «Volpe», «Nicolò» e «nicolo'»: lo stesso nome, scritto in due modi (2/1/2027)."""
        if not (isinstance(a, str) and isinstance(b, str)):
            self._costa(a, b)
            return a == b
        self._paga((len(a) + len(b)) // 20 + 2)
        return stesso_nome(a, b)

    def f_trova(self, nome, nomi):
        nomi = self._fila(nomi)
        if (v := self._trova(nome, nomi)) is None and isinstance(nome, str) and (m := re.match(r"\s{0,3}(?:(?:il|lo|la|i|gli|le|the)\s{1,3}|l['’]\s?)(?=\w)", nome[:200], re.I)):   # «la Volpe», «L'Orso»: l'articolo non e' il nome. «La Rosa» prima si cerca intero
            return self._trova(nome[m.end():], nomi)
        return v

    def _trova(self, nome, nomi):
        """Il nome com'e' scritto nell'elenco: «Conti Dario», «CONTI», «D. Conti» → «Dario Conti». None se non c'e', o se possono essere due (2/1/2027)."""
        tutti = list(dict.fromkeys(x for x in nomi if isinstance(x, str)))
        self._paga(len(tutti) + 2)
        if not isinstance(nome, str) or not (suo := _il_nome(nome)) or len(suo) > 200:
            return None
        if giusti := [x for x in tutti if self.f_uguale(x, nome)]:
            return giusti[0] if len(giusti) == 1 else nome if nome in giusti else None
        # «12 Ada Conti», «7) Ada Conti», «Ada Conti 1985», «Conti (interno 4)», «Ada Conti + 1»: un numero accanto al nome non ne fa un altro, se cosi' ce n'e' uno solo
        netti = {x: _netto(x) for x in tutti if len(x) < 200}
        if giusti := [x for x, n in netti.items() if (n != x or _netto(nome) != nome) and self.f_uguale(n, _netto(nome)) and not ((qui := _accanto(x)) and (li := _accanto(nome)) and qui != li)]:   # «Maglia Rossa 44» non e' «Maglia Rossa 42»: 160 euro al posto di 110 (2/1/2027)
            if len(giusti) == 1 and re.search(r"\([^()]{0,40}\d", nome) and not stesso_nome(self.accorciati.setdefault(giusti[0], nome), nome):   # «Conti (interno 4)» e «Conti (interno 6)»
                raise Fermo(f"trova: nell'elenco c'e' solo «{giusti[0][:60]}», e nei documenti ce n'e' piu' d'uno: non si puo' sapere quale dei due e'. Lasciali fuori e scrivilo in note")
            return giusti[0] if len(giusti) == 1 else None
        nome = re.sub(r"\([^()]{0,100}\)", " ", nome[:300]).strip() or nome[:300]   # «Moro Lidia (presidente)»
        di_persone = sum(any(p.lower() in _DI_BATTESIMO for p in re.findall(r"[^\W\d_]+", x[:200])) for x in tutti[:400]) * 2 >= min(len(tutti), 400)
        di_locali = sum(any(p.lower() in _UN_LOCALE for p in re.findall(r"[^\W\d_]+", x[:200])) for x in tutti[:400]) * 2 >= min(len(tutti), 400)
        if (parole := parole_del_nome(nome)) is None or nome.count(",") > 1 or "," in nome and all(len(p.split()) > 1 for p in nome.split(",")):   # «Tozzi, Villa, Fonti», «Ivo Tozzi, Renzo Villa»: piu' persone, non una
            return None
        parole = [p for p in parole if p not in _TITOLI] or parole

        def dentro(corte, lunghe) -> bool:   # ogni parola dell'uno sta nell'altro, e almeno una e' intera: «D. Conti» in «Dario Conti». «interno 1» non e' «interno 10»
            lunghe = list(lunghe)
            for p in sorted(corte, key=len, reverse=True):
                if not (q := next((q for q in lunghe if q == p), None) or next((q for q in lunghe if len(p) == 1 and p.isalpha() and q.isalpha() and q.startswith(p) and len(corte) > 1), None)):
                    return False
                lunghe.remove(q)
            return any(len(p) > 1 and p.isalpha() for p in corte) and not _UN_ALTRO & {*lunghe} and not (_UNA_VIA.match(nome) and any(p.isdigit() for p in lunghe))   # «via Roma» non e' «via Roma 10»
        suoi = {x: q for x in tutti if len(x) < 200 and (q := parole_del_nome(x))}
        def un_altra_cosa(corto: str, lungo: str) -> bool:
            """«pasta» e «pasta frolla», «Farina 00» e «farina», «Juventus B» e «Juventus», «Panificio Conti» e «Conti»: la parola in piu' ne fa un'altra."""
            sue = {_il_nome(p) for p in re.findall(r"[^\W_]+", corto)}
            in_piu = [p for p in re.findall(r"[^\W_]+(?![\w.])", lungo) if _il_nome(p) not in sue]
            return any(p.isdigit() or len(p) == 1 and p.isupper() and not re.search(rf"(?<!\w){p}\.", lungo) or p.lower() in _UN_LOCALE and not (di_locali and lungo != nome) for p in in_piu)
        if giusti := [x for x, q in suoi.items() if dentro(parole, q) and not un_altra_cosa(nome, x) and not (nome[:1].islower() and not di_persone and any(p[:1].islower() and p not in _DI_BATTESIMO and _il_nome(p) not in {*parole, *_TITOLI, *_PRIMA_DEL_COGNOME} for p in re.findall(r"[^\W\d_]+", re.sub(r"\([^()]{0,100}\)", " ", x))))]:
            return giusti[0] if len(giusti) == 1 else None
        # nell'elenco c'e' solo «Rossi»: vale per chi si chiama cosi', se e' uno solo. «Farina integrale» non e' «farina»
        if _DUE_NOMI.search(nome) and not ((m := re.fullmatch(r"\s*([^\W\d_]+) ?, ?([^\W\d_]+)\s*", nome)) and m[1].lower() not in _DI_BATTESIMO):   # «Ada Conti e Ugo Neri», con in elenco solo Ada: sono due, e Ugo sparirebbe
            return None
        in_piu = lambda q: any(p[:1].islower() for p in re.findall(r"[^\W\d_]+", nome) if _il_nome(p) not in {*q, *_TITOLI, *_PRIMA_DEL_COGNOME})  # noqa: E731
        giusti = [x for x, q in suoi.items() if q and dentro(q, parole) and not un_altra_cosa(x, nome) and (len(re.findall(r"(?<!\w)[^\W\d_a-zà-ÿ]", x)) >= 2 or not in_piu(q))]   # «Lidia Moro presidente» e' Lidia Moro
        if len(giusti) != 1:
            return None
        gia = self.accorciati.setdefault(giusti[0], nome)
        if not stesso_nome(gia, nome):
            raise Fermo(f"trova: nell'elenco c'e' solo «{giusti[0][:60]}», e nei documenti ci sono «{gia[:60]}» e «{nome[:60]}»: non si puo' sapere chi dei due e'. Lasciali fuori tutti e due e scrivilo in note")
        return giusti[0]

    def f_oggi(self, *_x):
        return oggi()

    def _tempo(self, days=0, seconds=0, minutes=0, hours=0, weeks=0):
        return datetime.timedelta(days=days, seconds=seconds, minutes=minutes, hours=hours, weeks=weeks)

    def _conta(self, x=()):
        vv, fuori = self._fila(x) if not isinstance(x, dict) else x, _Pronto()
        fuori.nasce = 0
        self._costa(vv, chiave=True)
        for v in vv:
            fuori[v] = fuori.get(v, 0) + 1 if vv is not x else x[v]
        return self._nato(fuori, 40)

    def _pronto(self, nasce=None, x=()):
        fuori = _Pronto(self.f_dict(x))
        fuori.nasce = nasce
        return fuori

    def _testo(self, v) -> str:
        if isinstance(v, _SEMPLICI):
            return v if isinstance(v, str) else str(v)
        if not isinstance(v, (*_PIENE, _Pronto)):
            raise Fermo("questo non si puo' scrivere in un testo")
        # «'tanica' in str(riga)»: una riga intera in un testo, com'e' da leggere e non com'e' scritta in Python (2/1/2027: due programmi giusti buttati per questo)
        self._costa(v)
        pezzi, lungo = [], 0
        for x in v:
            t = (f"{self._pezzo_scritto(x)}: " if isinstance(v, dict) else "") + self._pezzo_scritto(v[x] if isinstance(v, dict) else x)
            pezzi.append(t)
            lungo += len(t) + 2
            if lungo > GRANDE:
                raise Fermo("qualcosa e' diventato troppo grande")
        return self._nato(", ".join(pezzi))

    def _pezzo_scritto(self, x) -> str:
        return "" if x is None else self._testo(x)

    def _chiama(self, f, a: list, k: dict):
        self._paga(1)
        if isinstance(f, _Funzione):
            return f.chiama(self, a, k)
        if isinstance(f, _Classe) and f.fa is not None:
            f = f.fa
            if getattr(f, "__self__", None) is self and id(f) not in self.quale:
                return f(*[self._fila(x) if type(x) is _LETTORE else x for x in a], **k)
        if isinstance(f, _Metodo):
            if f.tipo is None:
                return self._metodo(f.di, f.nome, a, k)
            if not a or not isinstance(a[0], f.tipo):
                raise TypeError(f"«{f.nome}» vuole un valore di quel tipo")
            return self._metodo(a[0], f.nome, a[1:], k)
        if id(f) in self.semplici:
            return self._nato(f(*a, **k))
        nome = self.quale.get(id(f))
        if nome:
            v = self.sue[nome](*a, **k)
            return self._nato(v) if type(v) in (int, str) else v
        raise Fermo("si possono chiamare solo le funzioni dell'elenco")

    def _metodo(self, v, nome: str, a: list, k: dict):
        """v.nome(…), coi soli metodi dell'elenco, e quello che costa pagato prima."""
        t = next((t for t, quali in _METODI.items() if isinstance(v, t)), None)
        if t is None or nome not in _METODI[t]:
            if nome.startswith("_") or hasattr(type(v), nome) or not any(nome in quali for quali in _METODI.values()):
                raise Fermo(f"«.{nome}()» non si puo' usare qui")
            raise AttributeError(f"'{type(v).__name__}' object has no attribute '{nome}'")
        a = [self._nato(list(x)) if type(x) is _LETTORE else x for x in a]
        if t is str:
            self._paga(len(v) // 200)
            self._costa(*a)
            if nome == "join":
                vv = self._leggibile(a[0]) if a else ()
                if isinstance(vv, str) or all(isinstance(x, str) for x in vv):
                    self._sta(sum(map(len, vv)) + len(v) * len(vv))
            elif nome in ("zfill", "ljust", "rjust", "center") and a and isinstance(a[0], int):
                self._sta(a[0])
            elif nome == "replace" and len(a) > 1 and isinstance(a[0], str) and isinstance(a[1], str) and len(a[1]) > len(a[0]):
                self._sta(len(v) + (v.count(a[0]) if a[0] else len(v) + 1) * (len(a[1]) - len(a[0])))
            if "split" in nome or "partition" in nome:   # i pezzi, tutti insieme, pesano quanto il testo
                self._occupa(getsizeof(v))
            return self._nato(getattr(v, nome)(*a, **k), 60 if "split" in nome else 0)
        if t is list:
            if nome == "sort":
                v.sort(**self._chiavi(v, k, "sort"))
                return None
            if nome in ("index", "count", "remove"):
                self._costa(v, *a)
            elif nome == "extend" and a:
                a = [self._fila(a[0])]
                self._sta(len(v) + len(a[0]))
            else:
                self._occupa(60)
                self._paga(len(v) // 400)
        elif t is dict:
            if nome == "most_common":
                if not isinstance(v, _Pronto):
                    raise AttributeError("'dict' object has no attribute 'most_common'")
                fuori = sorted(self._nato(list(v.items()), 72), key=lambda c: c[1], reverse=True)
                self._paga(len(v))
                return fuori[:a[0]] if a and a[0] is not None else fuori
            if isinstance(v, Riga) and nome == "get" and a and isinstance(a[0], str) and a[0] not in v:
                raise Fermo(f"la colonna {a[0][:80]!r} in quel foglio non c'e'. Ci sono: {', '.join(map(repr, v))}")
            if nome in ("get", "pop", "setdefault"):
                self._costa(*a[:1], chiave=True)
                self._occupa(60 if nome == "setdefault" else 0)
            elif nome == "update" and a:
                a = [self.f_dict(a[0])]
                self._sta(len(v) + len(a[0]))
            elif nome == "copy":
                self._sta(len(v))
        elif t is set:
            self._costa(*a, chiave=True)
            if nome in ("add", "discard", "remove"):
                self._occupa(60)
            elif nome not in ("pop", "clear"):
                a = [x if isinstance(x, (set, dict)) else self._fila(x) for x in a]
                self._sta(len(v))
                self._sta(len(v) + sum(map(len, a)) if nome in ("update", "union", "symmetric_difference", "symmetric_difference_update") else 0)
                self._occupa(64 * sum(map(len, a)))
        elif t is tuple:
            self._costa(v, *a)
        elif t is datetime.date:
            if nome == "strftime":
                return self._nato(_in_lettere(v, self._testo(a[0] if a else k.get("format", ""))))
            if nome == "date":
                return v
            if nome == "isocalendar":
                return tuple(v.isocalendar())
        fuori = getattr(v, nome)(*a, **k)
        if t in (list, dict, set) and len(v) > GRANDE:
            raise Fermo("qualcosa e' diventato troppo grande")
        return self._nato(fuori) if nome in ("copy", "union", "intersection", "difference", "symmetric_difference") else fuori

    # ---- le istruzioni
    def corpo(self, righe, qui: dict):
        for r in righe:
            self.riga = r   # dove si e' fermato, se si ferma
            self._paga(1)
            (self.come.get(type(r)) or self._cerca("i_", r))(r, qui)
            self.riga = r   # di nuovo lei: dentro c'erano le righe di una funzione o di un ciclo, e l'errore di quella dopo le veniva dato (ricontrollo del 1/1/2027)

    def _cerca(self, che: str, n):
        f = self.come[type(n)] = getattr(self, che + type(n).__name__, self._mai)
        return f

    def _mai(self, n, _qui):
        raise Fermo(f"«{type(n).__name__}» non si puo' usare qui")

    def i_Expr(self, n, qui):
        if not isinstance(n.value, ast.Constant):
            self.vale(n.value, qui)

    def i_Pass(self, n, qui):
        pass

    def i_Import(self, n, qui):
        for a in n.names:
            if a.name not in self.moduli:
                raise Fermo("niente import: usa le funzioni dell'elenco" + (" (le cifre di un testo: ''.join(c for c in x if c.isdigit()))" if a.name == "re" else ""))
            qui[a.asname or a.name] = self.moduli[a.name]

    def i_ImportFrom(self, n, qui):
        for a in n.names:
            if n.level or n.module not in self.moduli or a.name not in self.moduli[n.module].cose:
                raise Fermo("niente import: usa le funzioni dell'elenco")
            qui[a.asname or a.name] = self.moduli[n.module].cose[a.name]

    def i_Break(self, n, qui):
        raise _Esce

    def i_Continue(self, n, qui):
        raise _Continua

    def i_Return(self, n, qui):
        raise _Ritorna(self.vale(n.value, qui) if n.value else None)

    def _parametri(self, a: ast.arguments, qui) -> tuple[list, list]:
        if a.vararg or a.kwarg or a.posonlyargs or a.kwonlyargs:
            raise Fermo("una funzione semplice, senza parametri con l'asterisco")
        return [x.arg for x in a.args], [self.vale(d, qui) for d in a.defaults]

    def i_FunctionDef(self, n, qui):
        if n.decorator_list:
            raise Fermo("una funzione semplice, senza decoratori")
        self._dove(n.name, qui)[n.name] = _Funzione(*self._parametri(n.args, qui), n.body, qui)

    def i_Assign(self, n, qui):
        v = self.vale(n.value, qui)
        for t in n.targets:
            self._metti(t, v, qui)

    def i_AnnAssign(self, n, qui):
        if n.value is not None:
            self._metti(n.target, self.vale(n.value, qui), qui)

    def i_AugAssign(self, n, qui):
        t, op = n.target, type(n.op)
        if op not in _DUE:
            self._mai(n.op, qui)
        if isinstance(t, ast.Name):
            if "__sopra__" in qui and t.id not in qui and t.id not in qui.get("__globali__", ()) and t.id not in qui.get("__fuori__", ()):   # in Python e' un errore; qui il totale di fuori restava a zero, zitto (1/1/2027)
                raise Fermo(f"«{t.id}» dentro alla funzione non ha ancora un valore: se e' quella di fuori, nella funzione scrivi prima «global {t.id}»")
            self._metti(t, self._piu(op, self.v_Name(t, qui), self.vale(n.value, qui)), qui)
        elif isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Slice):
            dove, chiave = self.vale(t.value, qui), self.vale(t.slice, qui)
            self._scrivi(dove, chiave, self._piu(op, self._prendi(dove, chiave), self.vale(n.value, qui)))
        else:
            self._mai(t, qui)

    def _piu(self, op, a, b):
        """«+=»: una lista resta quella, e cresce."""
        if op is ast.Add and isinstance(a, list):
            self._metodo(a, "extend", [b], {})
        elif isinstance(a, set) and op in _SUL_POSTO and isinstance(b, (set, *_VISTE)):
            self._metodo(a, _SUL_POSTO[op], [b], {})
        elif isinstance(a, dict) and op is ast.BitOr and isinstance(b, dict):
            self._metodo(a, "update", [b], {})
        else:
            return self._due(op, a, b)
        return a

    def _dove(self, nome: str, qui: dict) -> dict:
        """Dove sta scritto quel nome: qui, se non ha detto «global» o «nonlocal»."""
        if nome in qui.get("__globali__", ()):
            return self.mondo
        if nome in qui.get("__fuori__", ()):
            return next((s for s in qui["__sopra__"] if nome in s), qui)
        return qui

    def _metti(self, t, v, qui):
        if isinstance(t, ast.Name):
            (self._dove(t.id, qui) if "__sopra__" in qui else qui)[t.id] = v
        elif isinstance(t, (ast.Tuple, ast.List)):
            stella = next((i for i, x in enumerate(t.elts) if isinstance(x, ast.Starred)), None)
            if stella is None and isinstance(v, (*_PIENE, range)) and len(v) != len(t.elts):
                raise ValueError("i valori non sono tanti quanti i nomi")
            vv = v if type(v) in (list, tuple) and len(v) < 50 else self._fila(v)
            if stella is not None:
                dopo = len(t.elts) - stella - 1
                if len(vv) < stella + dopo:
                    raise ValueError("i valori non sono tanti quanti i nomi")
                vv = [*vv[:stella], vv[stella:len(vv) - dopo], *vv[len(vv) - dopo:]]
            if len(vv) != len(t.elts):
                raise ValueError("i valori non sono tanti quanti i nomi")
            for x, y in zip(t.elts, vv):
                self._metti(x.value if isinstance(x, ast.Starred) else x, y, qui)
        elif isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Slice):
            self._scrivi(self.vale(t.value, qui), self.vale(t.slice, qui), v)
        else:
            self._mai(t, qui)

    def _scrivi(self, dove, chiave, v):
        if not isinstance(dove, (list, dict)):
            raise TypeError("li' non si puo' scrivere") if isinstance(dove, (str, tuple, int, float, type(None))) else Fermo("li' non si puo' scrivere")
        if isinstance(dove, dict):
            self._costa(chiave, chiave=True)
            self._occupa(100)
        dove[chiave] = v
        if len(dove) > GRANDE:
            raise Fermo("qualcosa e' diventato troppo grande")

    def i_Delete(self, n, qui):
        for t in n.targets:
            if isinstance(t, ast.Name):
                dove = self._dove(t.id, qui)
                if t.id not in dove:
                    raise Fermo(f"«{t.id}» non esiste")
                del dove[t.id]
            elif isinstance(t, ast.Subscript) and isinstance(v := self.vale(t.value, qui), (list, dict)):
                chiave = self._fetta(t.slice, qui) if isinstance(t.slice, ast.Slice) else self.vale(t.slice, qui)
                self._costa(chiave, chiave=True)
                self._paga(len(v) // 400)
                del v[chiave]
            else:
                self._mai(t, qui)

    def i_Assert(self, n, qui):
        if not self.vale(n.test, qui) and not self._quasi(n.test, qui):
            raise AssertionError(self._testo(self.vale(n.msg, qui))[:200] if n.msg else "")

    def _quasi(self, t, qui) -> bool:
        """«assert 16.39 == 16.4»: lo stesso numero, arrotondato di meno o di piu' (2/1/2027)."""
        if not (isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Eq)):
            return False
        a, b = self.vale(t.left, qui), self.vale(t.comparators[0], qui)
        if not all(type(x) in (int, float) for x in (a, b)) or float not in (type(a), type(b)):
            return False
        return arrotondati(a, b)

    def i_Global(self, n, qui):
        qui["__globali__"] = {*qui.get("__globali__", ()), *n.names}

    def i_Nonlocal(self, n, qui):
        qui["__fuori__"] = {*qui.get("__fuori__", ()), *n.names}

    def i_If(self, n, qui):
        self.corpo(n.body if self.vale(n.test, qui) else n.orelse, qui)

    def _cicla(self, n, qui) -> bool:
        try:
            self.corpo(n.body, qui)
        except _Continua:
            pass
        except _Esce:
            return False
        return True

    def i_For(self, n, qui):
        for v in self._scorre(self.vale(n.iter, qui)):
            self._paga(1)
            self._metti(n.target, v, qui)
            if not self._cicla(n, qui):
                return
        self.corpo(n.orelse, qui)

    def i_While(self, n, qui):
        while self.vale(n.test, qui):
            self._paga(1)
            if not self._cicla(n, qui):
                return
            self.riga = n   # si torna alla condizione
        self.corpo(n.orelse, qui)

    def i_Try(self, n, qui):
        try:
            self._prova(n, qui)
        except (Fermo, RecursionError, MemoryError):
            raise
        except BaseException:
            self.corpo(n.finalbody, qui)
            raise
        self.corpo(n.finalbody, qui)

    def _prova(self, n, qui):
        try:
            self.corpo(n.body, qui)
        except (Fermo, _Ritorna, _Esce, _Continua, RecursionError, MemoryError):
            raise
        except Exception as exc:  # noqa: BLE001 - solo gli errori che il programmino dice di aspettarsi
            for h in n.handlers:
                nomi = [h.type] if isinstance(h.type, ast.Name) else h.type.elts if isinstance(h.type, ast.Tuple) else []
                if h.type is None or any(isinstance(x, ast.Name) and isinstance(exc, _ERRORI.get(x.id, ())) for x in nomi):
                    if h.name:
                        qui[h.name] = str(exc)[:200]
                    self.corpo(h.body, qui)
                    if h.name:
                        qui.pop(h.name, None)
                    return
            raise
        self.corpo(n.orelse, qui)

    def i_Match(self, n, qui):
        v = self.vale(n.subject, qui)
        for c in n.cases:
            if self._somiglia(c.pattern, v, qui) and (c.guard is None or self.vale(c.guard, qui)):
                return self.corpo(c.body, qui)

    def _somiglia(self, p, v, qui) -> bool:
        self._paga(1)
        if isinstance(p, ast.MatchValue):
            return self._confronta(ast.Eq, v, self.vale(p.value, qui))
        if isinstance(p, ast.MatchSingleton):
            return v is p.value
        if isinstance(p, ast.MatchOr):
            return any(self._somiglia(x, v, qui) for x in p.patterns)
        if isinstance(p, ast.MatchSequence) and not any(isinstance(x, ast.MatchStar) for x in p.patterns):
            return isinstance(v, (list, tuple)) and len(v) == len(p.patterns) and all(self._somiglia(x, y, qui) for x, y in zip(p.patterns, v))
        if isinstance(p, ast.MatchAs):
            if p.pattern is not None and not self._somiglia(p.pattern, v, qui):
                return False
            if p.name:
                self._dove(p.name, qui)[p.name] = v
            return True
        raise Fermo("«match» qui confronta solo dei valori: usa if ed elif")

    # ---- i valori
    def vale(self, n, qui: dict):
        self.passi -= 1
        if self.passi < self.prossimo:
            self._orologio()
        t = type(n)
        if t is ast.Constant:
            return n.value
        if t is ast.Name:
            return self.v_Name(n, qui)
        self.fondo += 1
        if self.fondo > 400:
            raise Fermo("troppe cose una dentro l'altra")
        try:
            return (self.come.get(t) or self._cerca("v_", n))(n, qui)
        finally:
            self.fondo -= 1

    def v_Name(self, n, qui):
        nome = n.id
        if nome in qui:
            return qui[nome]
        for dove in qui.get("__sopra__", ()):
            if nome in dove:
                return dove[nome]
        for dove in (self.mondo, self.tipi, self.sue, self.altri):
            if nome in dove:
                return dove[nome]
        if (vero := _IN_ITALIANO.get(nome)) and vero in self.sue:   # «assert tutti(…)»: un'AI che pensa in italiano (2/1/2027)
            return self.sue[vero]
        raise Fermo(f"«{nome[:80]}» non esiste: usa solo i dati e le funzioni dell'elenco")

    def _due(self, op, a, b):
        ta, tb = type(a), type(b)
        if op is ast.Pow:
            if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
                raise TypeError("la potenza si fa fra due numeri")
            if ta is int and tb is int and b > 0 and a.bit_length() * b > 400:
                raise Fermo("un numero e' diventato troppo grande")
        elif ta in (int, float) and tb in (int, float):
            pass
        elif op is ast.Mult:
            if isinstance(a, (str, list, tuple)) or isinstance(b, (str, list, tuple)):
                fila, quante = (a, b) if isinstance(a, (str, list, tuple)) else (b, a)
                if isinstance(quante, int):
                    self._sta(max(0, quante) * len(fila))
        elif op is ast.Add:
            if isinstance(a, (str, list, tuple)) and isinstance(b, (str, list, tuple)):
                self._sta(len(a) + len(b))
        elif op is ast.Mod and isinstance(a, str):
            raise Fermo("il «%» coi testi non si usa qui: scrivi f\"{x:.2f}\"")
        elif op is ast.BitOr and all(isinstance(x, (type, _Classe)) or isinstance(x, tuple) and x and all(isinstance(y, (type, _Classe)) for y in x) for x in (a, b)):   # isinstance(x, int | float)
            return (*(a if isinstance(a, tuple) else (a,)), *(b if isinstance(b, tuple) else (b,)))
        elif isinstance(a, (dict, set, *_VISTE)) or isinstance(b, (dict, set, *_VISTE)):
            self._costa(a, b, chiave=True)
            self._occupa(64 * sum(len(x) for x in (a, b) if isinstance(x, (dict, set, *_VISTE))))
        return self._nato(_DUE[op](a, b))

    def v_BinOp(self, n, qui):
        if type(n.op) not in _DUE:
            self._mai(n.op, qui)
        return self._due(type(n.op), self.vale(n.left, qui), self.vale(n.right, qui))

    def v_UnaryOp(self, n, qui):
        v = self.vale(n.operand, qui)
        if isinstance(n.op, ast.Not):
            return not v
        return -v if isinstance(n.op, ast.USub) else +v if isinstance(n.op, ast.UAdd) else self._mai(n.op, qui)

    def v_BoolOp(self, n, qui):
        v = None
        for x in n.values:
            v = self.vale(x, qui)
            if bool(v) is isinstance(n.op, ast.Or):
                return v
        return v

    def _confronta(self, op, a, b):
        if op in (ast.In, ast.NotIn):
            if isinstance(b, range):   # «0.5 in range(60000)» li guarderebbe tutti
                dentro = isinstance(a, (int, float)) and a == a and abs(a) < 1e18 and int(a) == a and int(a) in b
                return dentro is (op is ast.In)
            if type(b) is _LETTORE:
                b = self._fila(b)
            if isinstance(b, (dict, set, _VISTE[0])):
                self._costa(a, chiave=True)
            elif isinstance(b, str):
                self._paga(len(b) // 200)
            else:
                self._costa(a, b)
        elif op not in (ast.Is, ast.IsNot) and isinstance(a, _PIENE) and isinstance(b, _PIENE) and not (type(a) is type(b) is str and len(a) < 1000):
            self._costa(a, b)
        return _CONFRONTI[op](a, b)

    def v_Compare(self, n, qui):
        a = self.vale(n.left, qui)
        for op, x in zip(n.ops, n.comparators):
            b = self.vale(x, qui)
            if not self._confronta(type(op), a, b):
                return False
            a = b
        return True

    def v_IfExp(self, n, qui):
        return self.vale(n.body if self.vale(n.test, qui) else n.orelse, qui)

    def _tutti(self, nodi, qui) -> list:
        """I valori uno per uno, aprendo quelli con la stella."""
        fuori = []
        for x in nodi:
            if isinstance(x, ast.Starred):
                vv = self._fila(self.vale(x.value, qui))
                self._sta(len(fuori) + len(vv))
                fuori += vv
            else:
                fuori.append(self.vale(x, qui))
        return fuori

    def v_List(self, n, qui):
        return self._nato(self._tutti(n.elts, qui))

    def v_Tuple(self, n, qui):
        return self._nato(tuple(self._tutti(n.elts, qui)))

    def v_Set(self, n, qui):
        return self.f_set(self._tutti(n.elts, qui))

    def v_Dict(self, n, qui):
        fuori = {}
        for k, v in zip(n.keys, n.values):
            if k is None:
                v = self.vale(v, qui)
                if not isinstance(v, dict):
                    raise TypeError("dopo ** ci va un dizionario")
                self._sta(len(fuori) + len(v))
                fuori.update(v)
            else:
                chiave = self.vale(k, qui)
                self._costa(chiave, chiave=True)
                fuori[chiave] = self.vale(v, qui)
        return self._nato(fuori)

    def _fetta(self, s, qui) -> slice:
        return slice(*(self.vale(x, qui) if x else None for x in (s.lower, s.upper, s.step)))

    def _prendi(self, v, chiave):
        if not isinstance(v, (list, dict, str, tuple, range)):
            raise TypeError(f"'{type(v).__name__}' object is not subscriptable")
        if isinstance(v, dict):
            self._costa(chiave, chiave=True)
            if isinstance(v, (_Pronto, Riga)) and chiave not in v:
                if isinstance(v, Riga):
                    raise KeyError(f"{str(chiave)[:80] if isinstance(chiave, _SEMPLICI) else '?'}: in quel foglio le colonne sono {', '.join(map(str, v))}"[:900])
                if v.nasce is None:
                    raise KeyError("la chiave non c'e'")
                if v.nasce == 0 and type(v.nasce) is int:
                    return 0
                self._scrivi(v, chiave, self._chiama(v.nasce, [], {}))
            elif isinstance(chiave, str) and chiave not in v and len(v) <= 200:   # scritta «costo (euro)» e cercata «costo»: se e' una sola e' quella
                senza = lambda k: re.sub(r"\s{0,3}\([^()]{1,40}\)\s*$", "", k).strip().lower()  # noqa: E731
                simili = [k for k in v if isinstance(k, str) and senza(k[:200]) == senza(chiave[:200])]
                if len(simili) != 1:
                    raise KeyError(f"{chiave[:80]}: le chiavi sono {', '.join(str(k)[:40] for k in list(v)[:20] if isinstance(k, _SEMPLICI))}"[:600])
                return v[simili[0]]
        return v[chiave]

    def v_Subscript(self, n, qui):
        v = self.vale(n.value, qui)
        if isinstance(n.slice, ast.Slice):
            if not isinstance(v, (list, str, tuple, range)):
                raise TypeError("li' dentro non si prende un pezzo")
            self._paga(len(v) // 50)
            return self._nato(v[self._fetta(n.slice, qui)])
        return self._prendi(v, self.vale(n.slice, qui))

    def v_JoinedStr(self, n, qui):
        pezzi, lungo = [], 0
        for x in n.values:
            pezzi.append(str(x.value) if isinstance(x, ast.Constant) else self._in_testo(x, qui))
            lungo += len(pezzi[-1])
            self._sta(lungo)
        return self._nato("".join(pezzi))

    def _in_testo(self, n, qui) -> str:
        v, come = self.vale(n.value, qui), self.v_JoinedStr(n.format_spec, qui) if n.format_spec else ""
        if n.conversion == 115 or n.conversion in (97, 114) and not isinstance(v, str):
            v = self._testo(v)
        elif n.conversion in (97, 114):
            v = self._nato(repr(v))
        t = self._testo(v)
        if isinstance(v, datetime.date) and "%" in come:
            return _in_lettere(v, come)
        if not _FORMA.fullmatch(come):
            raise Fermo("quel modo di scrivere i numeri non si usa qui")
        if not come:
            return t
        if not isinstance(v, (int, float, str)):
            raise TypeError(f"unsupported format string passed to {type(v).__name__}.__format__")
        return format(v, come)

    def v_Lambda(self, n, qui):
        return _Funzione(*self._parametri(n.args, qui), [ast.Return(n.body)], qui)

    def v_NamedExpr(self, n, qui):
        v, dove = self.vale(n.value, qui), qui
        while "__piccolo__" in dove:   # dentro a una lista «per ogni», il nome resta fuori
            dove = dove["__sopra__"][0]
        self._dove(n.target.id, dove)[n.target.id] = v
        return v

    def _pieni(self, generatori, qui: dict):
        if not generatori:
            yield qui
            return
        g = generatori[0]
        for v in self._scorre(self.vale(g.iter, qui)):
            self._paga(1)
            self._metti(g.target, v, qui)
            if all(self.vale(c, qui) for c in g.ifs):
                yield from self._pieni(generatori[1:], qui)

    def _dentro(self, qui: dict) -> dict:
        return {"__sopra__": (qui, *qui.get("__sopra__", ())), "__piccolo__": True}

    def _genera(self, n, qui):
        """I valori di «… for …», uno alla volta. Lo leggono subito sum, any, all, next, min e max: al programmino non arriva mai."""
        for q in self._pieni(n.generators, self._dentro(qui)):
            yield self.vale(n.elt, q)

    def v_ListComp(self, n, qui):
        return self._fila(self._genera(n, qui))

    def v_GeneratorExp(self, n, qui):
        return iter(self.v_ListComp(n, qui))

    def v_SetComp(self, n, qui):
        return self.f_set(self.v_ListComp(n, qui))

    def v_DictComp(self, n, qui):
        fuori = {}
        for q in self._pieni(n.generators, self._dentro(qui)):
            self._scrivi(fuori, self.vale(n.key, q), self.vale(n.value, q))
        return self._nato(fuori)

    def v_Attribute(self, n, qui):
        v = self.vale(n.value, qui)
        if isinstance(v, _Classe):
            if n.attr in v.cose:
                return v.cose[n.attr]
            raise Fermo(f"«.{n.attr[:60]}» non si puo' usare qui")
        for t, quali in _CAMPI.items():
            if isinstance(v, t) and n.attr in quali:
                return getattr(v, n.attr)
        if isinstance(v, type) and n.attr in _METODI.get(v, ()):   # key=str.lower
            return _Metodo(None, n.attr, v)
        if any(isinstance(v, t) and n.attr in quali for t, quali in _METODI.items()):   # key=conta.get
            return _Metodo(v, n.attr)
        if v is None and any(n.attr in quali for quali in (*_METODI.values(), *_CAMPI.values())):
            raise AttributeError(f"'NoneType' object has no attribute '{n.attr}'")
        raise Fermo(f"«.{n.attr[:60]}» non si puo' usare qui")

    def v_Call(self, n, qui):
        metodo = isinstance(n.func, ast.Attribute)
        f = self.vale(n.func.value if metodo else n.func, qui)
        if metodo and isinstance(f, (type, _Classe)):   # str.strip(x), date.today(), dict.fromkeys(x)
            if f is dict and n.func.attr == "fromkeys":
                vv = self._tutti(n.args, qui)
                chiavi = self._fila(vv[0]) if vv else self._no("fromkeys")
                self._costa(chiavi, chiave=True)
                return self._nato(dict.fromkeys(chiavi, *vv[1:2]), 40)
            f, metodo = self.v_Attribute(n.func, qui), False
        if not metodo and len(n.args) and isinstance(n.args[0], ast.GeneratorExp) and self.quale.get(id(f)) in ("sum", "any", "all", "next", "min", "max"):
            a = [self._genera(n.args[0], qui), *self._tutti(n.args[1:], qui)]
        else:
            a = self._tutti(n.args, qui)
        k = {}
        for x in n.keywords:
            if x.arg:
                k[x.arg] = self.vale(x.value, qui)
            else:
                dd = self.vale(x.value, qui)
                if not isinstance(dd, dict) or len(dd) > 200 or not all(isinstance(q, str) for q in dd):
                    self._no("**")
                k.update(dd)
        return self._metodo(f, n.func.attr, a, k) if metodo else self._chiama(f, a, k)


_OGGI = ("oggi", "data_ora", "data_oggi", "data_odierna", "adesso", "ora_attuale", "today", "oggi_data", "data_di_oggi")
_IN_ITALIANO = {"tutti": "all", "tutte": "all", "ogni": "all", "qualcuno": "any", "qualcuna": "any", "almeno_uno": "any", "almeno_una": "any", "somma": "sum", "lunghezza": "len", "quanti": "len", "ordina": "sorted", "ordinati": "sorted", "massimo": "max", "minimo": "min", "arrotonda": "round"}
_NOMI = ("id", "arg", "name", "attr", "asname", "module", "rest", "kwd_attrs", "names")


def _controlla(albero) -> None:
    """Prima di partire: nessun nome di quelli interni («__x__»), nessun valore che non serve ai conti."""
    for n in ast.walk(albero):
        if isinstance(n, ast.Constant) and (not isinstance(n.value, (int, float, str, type(None))) and n.value is not ... or isinstance(n.value, int) and not -_INTERO < n.value < _INTERO):
            raise Fermo("un valore che non serve ai conti")
        for c in _NOMI:
            v = getattr(n, c, None)
            for x in v if isinstance(v, list) else (v,):
                if isinstance(x, str) and x.startswith("__") and x.strip("_"):
                    raise Fermo(f"«{x[:60]}» non si puo' usare qui")


_PARENTESI = re.compile(r"closing parenthesis '[)\]}]' does not match opening parenthesis '([(\[{])'")


_APOSTROFO = re.compile(r"(?<![^\W_])([^\W\d_]{1,20})'(?=[^\W\d_])")


def _all_italiana(riga: str) -> str:
    """La riga che non si legge, con gli apostrofi dentro alle parole («c'e'», «l'ha») che non chiudono piu' il testo, e «per x in» al posto di «for x in»."""
    riga = riga[:4000]
    senza = _APOSTROFO.sub(lambda m: m[0] if m[1].lower() in ("f", "r", "b", "fr", "rf", "u", "in", "not", "or", "and", "if", "else", "return") else m[1] + "\\'", riga)
    if senza == riga:   # «gia' scritto», «e' vuota»: gli accenti fatti con l'apostrofo
        senza = re.sub(r"(?<= )((?:c'|c\\'|cos'|dov')?(?:e|gia|piu|puo|cosi|perche|sara|meta|ne|finche|poiche|giu|la|li|si|cioe|citta|qualita|quantita|pero|da|di|do|fa|va|po))'(?=[ ,.;:])", r"\1\\'", riga)
    return senza if senza != riga else re.sub(r"\bper (\w{1,30}(?:, ?\w{1,30}){0,3}) in\b", r"for \1 in", riga)


def _sta_in_piedi(riga: str) -> bool:
    """Questa riga, da sola, si legge? Un pezzo di elenco o di dizionario vale."""
    r = riga.strip().rstrip(",")
    for prima, dopo in (("", ""), ("[", "]"), ("{", "}"), ("", " pass")):
        try:
            ast.parse(prima + r + dopo)
            return True
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            continue
    return False


def _righe_all_italiana(righe: list[str], da: int) -> list[str]:
    """«note = [» mai chiusa: l'errore e' qualche riga sotto, dove 'L'aiuola e' unica' chiude il testo a meta' (AI vera, 2/1/2027). Si tocca solo la riga che da sola non si legge e raddrizzata si'."""
    fuori = list(righe)
    for i in range(da, min(len(righe), da + 200)):
        if "'" not in righe[i] or len(righe[i]) > 2000 or _sta_in_piedi(righe[i]):
            continue
        r = righe[i]
        for _volta in range(4):
            if (dopo := _all_italiana(r)) == r:
                break
            r = dopo
            if _sta_in_piedi(r):
                fuori[i] = r
                break
    return fuori


def _albero(codice: str) -> ast.Module:
    """ast.parse, con le due sviste che un'AI fa di continuo messe a posto: «])» al posto di «})», e «dal = data(…)» scritto sotto a dove serve (1/1/2027)."""
    for _volta in range(16):
        try:
            albero = ast.parse(codice)
            break
        except SyntaxError as exc:
            righe = codice.split("\n")
            if _volta < 15 and 0 < (exc.lineno or 0) <= len(righe) and (nuova := _all_italiana(righe[exc.lineno - 1])) != righe[exc.lineno - 1]:   # 'non c'e' nessuno': l'apostrofo chiudeva il testo (2/1/2027)
                righe[exc.lineno - 1] = nuova
                codice = "\n".join(righe)
                continue
            if _volta < 15 and "never closed" in str(exc.msg) and (dritte := _righe_all_italiana(righe, max(0, (exc.lineno or 1) - 1))) != righe:
                codice = "\n".join(dritte)
                continue
            if _volta == 15 or not (m := _PARENTESI.search(str(exc.msg))) or not 0 < (exc.lineno or 0) <= len(righe) or (exc.offset or 0) < 1:
                raise
            r, dove = righe[exc.lineno - 1], len(righe[exc.lineno - 1].encode()[:exc.offset - 1].decode("utf-8", "ignore"))
            dove = exc.offset - 1 if r[exc.offset - 1:exc.offset] in (")", "]", "}") else dove
            if r[dove:dove + 1] not in (")", "]", "}"):
                raise
            righe[exc.lineno - 1] = r[:dove] + {"(": ")", "[": "]", "{": "}"}[m[1]] + r[dove + 1:]
            codice = "\n".join(righe)
    scritti, usati = {}, {}   # quante volte si scrive un nome, e in che riga si legge la prima volta
    for i, s in enumerate(albero.body):
        for n in ast.walk(s):
            if isinstance(n, ast.Name):
                if isinstance(n.ctx, ast.Store):
                    scritti[n.id] = scritti.get(n.id, 0) + 1
                else:
                    usati.setdefault(n.id, i)
    suoi = {*scritti, *(x.arg for x in ast.walk(albero) if isinstance(x, ast.arg)), *(x.name for x in ast.walk(albero) if isinstance(x, ast.FunctionDef))}
    if {*_OGGI} & {*usati} - suoi:   # «data_ora.year», «giorno < oggi»: la data di oggi scritta come una cosa e non come una funzione (AI vera, 2/1/2027)
        chiamati = {id(n.func) for n in ast.walk(albero) if isinstance(n, ast.Call)}
        for n in ast.walk(albero):
            for campo, v in ast.iter_fields(n):
                for k, x in enumerate(v) if isinstance(v, list) else [(None, v)]:
                    if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id in _OGGI and x.id not in suoi:
                        nuovo = ast.copy_location(ast.Name("oggi", ast.Load()), x)
                        nuovo = nuovo if id(x) in chiamati else ast.copy_location(ast.Call(nuovo, [], []), x)
                        if k is None:
                            setattr(n, campo, nuovo)
                        else:
                            v[k] = nuovo
    posto = {}
    for i, s in enumerate(albero.body):
        nome = s.targets[0].id if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name) else ""
        if nome and usati.get(nome, i) < i and scritti[nome] == 1 and all(isinstance(n, (ast.Constant, ast.Call, ast.UnaryOp, ast.USub, ast.Load)) or isinstance(n, ast.Name) and n.id in ("data", "ore") for n in ast.walk(s.value)):
            posto[i] = usati[nome] - .5
    if posto:
        albero.body = [s for _p, _i, s in sorted(((posto.get(i, i), i, s) for i, s in enumerate(albero.body)), key=lambda x: x[:2])]
    return albero


def _dove(codice: str, giro) -> str:
    """La riga dove si e' fermato, com'e' scritta: senza, chi lo corregge cambiava un'altra riga (1/1/2027)."""
    nodo, righe = getattr(giro, "riga", None), codice.splitlines()
    n, fine = getattr(nodo, "lineno", 0), getattr(nodo, "end_lineno", 0) or 0
    return f" (alla riga {n}: {' '.join(' '.join(righe[n - 1:min(fine, n + 7)]).split())[:260]})" if 0 < n <= len(righe) else ""


def esegui(codice: str, nomi: dict, passi: int = PASSI, punto: bool = False, persi: list | None = None, file: list | None = None) -> dict:
    """I nomi che ci sono alla fine. Fermo = non si puo', col perche'. «punto»: nei dati «1.125» e' uno virgola uno (numero()). In «persi» finiscono i testi con una cifra che numero(), ore(), durata() e data() non hanno letto."""
    if len(codice) > 12_000:
        raise Fermo("il programma e' troppo lungo")
    try:
        albero = _albero(codice)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        n = getattr(exc, "lineno", None) or 0
        righe = codice.splitlines()
        raise Fermo(f"non si legge: {type(exc).__name__} alla riga {n or '?'}" + (f", {str(getattr(exc, 'msg', ''))[:120]}: {righe[n - 1].strip()[:200]}" if 0 < n <= len(righe) else "")) from None
    _controlla(albero)
    giro = _Giro(nomi, passi, punto)
    try:
        giro.corpo(albero.body, giro.mondo)
        if persi is not None:
            persi += [x for x, n in giro.persi.items() if n > 0]
        if file is not None:   # gli ordini e i turni trovati, con quello che non si e' potuto evitare
            file += giro.file
        return {k: v for k, v in giro.mondo.items() if not k.startswith("__") and not isinstance(v, (_Funzione, _Classe, _Metodo, type)) and not callable(v)}
    except (_Ritorna, _Esce, _Continua):
        raise Fermo("«return», «break» o «continue» fuori posto") from None
    except Fermo as exc:
        raise Fermo(str(exc)) from None
    except RecursionError:
        raise Fermo("troppe cose una dentro l'altra") from None
    except Exception as exc:  # noqa: BLE001 - l'errore e' del programmino: torna a chi l'ha scritto
        raise Fermo(f"{type(exc).__name__}: {str(exc)[:900]}{_dove(codice, giro)}") from None
    finally:
        giro.chiudi()
