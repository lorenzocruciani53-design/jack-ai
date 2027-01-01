"""«E se siamo in 8?», «e del 50%?», «e a Tokyo?»: la domanda intera, ripresa da quella di prima (1/1/2027).

I conti li fa il programma, ma solo se la domanda e' tutta li': al secondo messaggio su venti diciotto tornavano a farli le AI a mente.
Qui si rimette insieme la frase cambiando una cosa sola. Se non e' chiaro quale, si tace: ci pensa l'AI come prima. Solo regole, niente AI."""
from __future__ import annotations

import re

from .conti_detti import _parola, cifre

LUNGA = 70   # una domanda di seguito e' corta: piu' lunga dice gia' tutto
_ATTACCO = re.compile(r"(?i)\A(?:ok|bene|grazie|perfetto|ah|scusa|allora|jack)?[, ]{0,3}(?:e|ed|ma|invece|e invece|o)\b[, ]{0,2}(?:(?:invece|allora|poi|adesso|ora)\b[, ]{0,2})?")
_SE = re.compile(r"(?i)\A(?:se|qualora|mettiamo che|facciamo|per|con)\b")
_ANCORA = re.compile(r"(?i)\A(?:di nuovo|ancora(?: una(?: volta)?| uno)?|un altro|un'altra(?: volta)?|rifai|rifallo|rilancia|ritira|dammene un altr[oa]|dimmene un altro|un altro numero)\Z")
_A_SORTE = re.compile(r"(?i)\btesta o croce\b|\ba caso\b|\bdad[oi]\b|\bestrai\b|\bsorteggi\w*|\bmonetina\b|\bpesca una carta\b")
_NUMERO = re.compile(r"(?<![\d.,/:])\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\d/:])|(?<![\d.,/:])\d+(?:[.,]\d+)?(?![\d/:]|[.,]\d)")
_MESI = "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
_GIORNO = re.compile(rf"(?i)\b(?:il |l')?(?:\d{{1,2}}|primo)°? (?:{_MESI})(?: \d{{4}})?\b")
_FESTE = r"natale|pasqua|pasquetta|capodanno|ferragosto|epifania|befana|carnevale|san valentino|halloween|santo stefano|ognissanti|san silvestro"
_STESSA_COSA = (   # le misure che vogliono dire lo stesso
    ("%", "per cento", "percento"), ("€", "euro"), ("km", "chilometri", "chilometro"), ("kg", "chili", "chilo"), ("g", "grammi", "grammo"), ("litri", "litro", "l"), ("anni", "anno"), ("mesi", "mese"), ("giorni", "giorno"),
    ("ore", "ora"), ("minuti", "minuto"), ("rate", "rata"), ("persone", "persona", "amici"), ("metri", "metro", "m"), ("cm", "centimetri"), ("pagine", "pagina"), ("gradi", "grado"), ("pezzi", "pezzo"), ("fette", "fetta"))
_FAMIGLIA = {n: gruppo[0] for gruppo in _STESSA_COSA for n in gruppo}
_VUOTE = frozenset("e se il lo la i gli le un una di da a in con su per che ne ci si mi ma del della al alla invece fosse fossero sono era ho ha o".split())


def _piano(testo: str) -> str:
    return re.sub(r"\s+", " ", testo.replace("’", "'")).strip().rstrip(" ?!.,")


def _misura(t: str, fine: int) -> str:
    m = re.match(r"\s?(%|€|[a-zà-ù]+)", t[fine:].lower())
    return _FAMIGLIA.get(m[1], "") if m else ""


def _prima_parola(t: str, inizio: int) -> str:
    m = re.search(r"([a-zà-ù']+) ?\Z", t[:inizio].lower())
    return m[1] if m else ""


def _vicine(t: str, inizio: int) -> set[str]:
    """Le radici delle parole piene appena prima del numero, nello stesso pezzo di frase: «siamo in 8» -> {siam}."""
    pezzo = re.split(r"[,.;?!]|\d", t[:inizio].lower())[-1]
    return {p[:4] for p in re.findall(r"[a-zà-ù]+", pezzo)[-3:] if p not in _VUOTE and len(p) > 3}


def _cambia_numero(seguito: str, prima: str) -> str:
    nuovi, vecchi = list(_NUMERO.finditer(seguito)), list(_NUMERO.finditer(prima))
    if len(nuovi) != 1 or not vecchi:
        return ""
    n = nuovi[0]
    resto = re.findall(r"[a-zà-ù]+", (seguito[:n.start()] + " " + seguito[n.end():]).lower())
    misura, radici = _misura(seguito, n.end()), _vicine(seguito, n.start())
    strane = [p for p in resto if p not in _VUOTE and p not in _FAMIGLIA and p[:4] not in prima.lower()]
    if strane:   # parla di una cosa che prima non c'era
        return ""
    if misura:
        buoni = [v for v in vecchi if _misura(prima, v.end()) == misura]
    else:
        buoni = [v for v in vecchi if radici and radici & _vicine(prima, v.start())]
        if not buoni and not radici:
            p = _prima_parola(seguito, n.start())
            buoni = [v for v in vecchi if p in ("di", "alla", "per", "in", "a", "da") and _prima_parola(prima, v.start()) == p] or (vecchi if len(vecchi) == 1 else [])
    if len(buoni) != 1:
        return ""
    v = buoni[0]
    return prima[:v.start()] + n[0] + prima[v.end():]


_OPERAZIONE = re.compile(r"(?i)\A(più|piu|meno|per|diviso(?: per| in)?|[+x×*:/-]) ?(\d[\d.,]*)\Z")


def _una(seguito: str, prima: str) -> str:
    """La domanda intera da una di seguito e quella di prima (gia' intera), "" se non si capisce."""
    t = _piano(seguito)
    if not t or len(t) > LUNGA or "\n" in seguito:
        return ""
    if _ANCORA.match(t):
        return prima if _A_SORTE.search(prima) else ""
    m = _ATTACCO.match(t)
    corpo = t[m.end():].strip() if m else t if _SE.match(t) else ""
    if not corpo or len(corpo) < 1:
        return ""
    corpo, sotto = cifre(corpo), cifre(_piano(prima))
    # «e a Tokyo?», «e a Pasqua?», «e marzo?», «e il 15 aprile?»
    if g := re.fullmatch(_GIORNO.pattern, re.sub(r"(?i)\A(?:al|all'|fino al|per il) ", "", corpo), re.I):
        detti = list(_GIORNO.finditer(sotto))
        return sotto[:detti[0].start()] + ("il " if detti[0][0].lower().startswith("il ") and not g[0].lower().startswith("il ") else "") + g[0] + sotto[detti[0].end():] if len(detti) == 1 else ""
    if re.fullmatch(rf"(?i)(?:a |in |di |quanti ne ha )?(?:{_MESI})(?: \d{{4}})?", corpo) and not _GIORNO.search(sotto):
        detti = list(re.finditer(rf"(?i)\b(?:{_MESI})(?: \d{{4}})?\b", sotto))
        nuovo = re.search(rf"(?i)(?:{_MESI})(?: \d{{4}})?", corpo)[0]
        return sotto[:detti[0].start()] + nuovo + sotto[detti[0].end():] if len(detti) == 1 else ""
    if f := re.fullmatch(rf"(?i)(?:a |al |per )?({_FESTE})", corpo):
        detti = list(re.finditer(rf"(?i)\b(?:{_FESTE})\b", sotto))
        return sotto[:detti[0].start()] + f[1] + sotto[detti[0].end():] if len(detti) == 1 else ""
    if (c := re.fullmatch(r"(?i)(?:a|ad|in) ([a-zà-ù' ]{3,25})", corpo)) and (ora := re.fullmatch(r"(?i)((?:che or[ae] (?:sono|è|sarà|fa)|che fuso orario c'è)(?: adesso| ora)?) (?:a|ad|in) [a-zà-ù' ]{3,25}", sotto)):
        return f"{ora[1]} {corpo.split()[0]} {c[1]}"
    return _cambia_numero(corpo, sotto)


def _le_domande(history) -> list[str]:
    """Le ultime, intere; "" al posto di quelle lunghe o con un allegato, che non si possono riprendere."""
    return [c if isinstance(c := m.get("content"), str) and len(c) <= 600 and "/media/" not in c else "" for m in list(history or ())[-12:] if m.get("role") == "user"]


def intera(chiesto, history) -> str:
    """«e se siamo in 8?» dopo «siamo in 6 e il conto è 90 euro» -> «siamo in 8 e il conto è 90 euro». "" se non e' di seguito o non e' chiaro."""
    if not isinstance(chiesto, str) or len(chiesto) > LUNGA + 20 or not (dette := _le_domande(history)):
        return ""
    if not (_ATTACCO.match(chiesto.strip()) or _SE.match(chiesto.strip()) or _ANCORA.match(_piano(chiesto))):
        return ""
    base = ""
    for d in dette[-4:]:   # «20% di 150», «e di 300?», «e il 30%?»: si riparte dall'ultima intera
        base = (_una(d, base) if base else "") or d
    return _una(chiesto, base)


def conto(chiesto, history) -> str:
    """La domanda su cui fare i conti: quella ricomposta, o com'e'."""
    from . import timer_detto
    nuova = intera(chiesto, history) or operazione(chiesto, history)
    return chiesto if not nuova or timer_detto.chiesto(nuova) else nuova   # «e 10 minuti?» dopo un timer non ne fa partire un altro


def operazione(chiesto, history) -> str:
    """«e diviso 2?» dopo un conto: l'operazione sul risultato appena dato. Il numero e' quello in grassetto nell'ultima risposta di Jack."""
    if not isinstance(chiesto, str) or len(chiesto) > 40:
        return ""
    t = _piano(chiesto)
    m = _ATTACCO.match(t)
    op = _OPERAZIONE.match(cifre(t[m.end():].strip() if m else t))
    ultima = next((x for x in reversed(list(history or ())) if x.get("role") == "assistant"), {}).get("content")
    if not op or not isinstance(ultima, str) or len(ultima) > 200:
        return ""
    grassetti = re.findall(r"\*\*(−|-)?(\d{1,3}(?:\.\d{3})*(?:,\d+)?|\d+(?:,\d+)?)\*\*", ultima)
    if len(grassetti) != 1 or grassetti[0][0] or "circa" in ultima:
        return ""
    return f"quanto fa {grassetti[0][1]} {op[1]} {op[2]}"
