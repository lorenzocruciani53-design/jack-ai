"""I conti semplici della domanda, fatti da un programma prima che risponda l'AI.

«Quanto fa il venti per cento di centotrentacinque?»: a voce, dove la calcolatrice non c'e', un'AI ha risposto «25,25» (24/12/2026). Qui i numeri detti a parole
diventano cifre, si riconoscono i conti che uno chiede davvero (percentuali, sconti, IVA, parti, divisioni tra persone, minuti in ore) e si danno gia' fatti.
Solo quelli scritti per intero nella domanda: i problemi da impostare («ho 3 mele…») restano all'AI. Con date e ore fa tempo.py.
"""
from __future__ import annotations

import math
import re
from fractions import Fraction

from . import strumenti
from .conoscenti import NOMI

_UNITA = ("", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici", "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove")
_DECINE = ("", "", "venti", "trenta", "quaranta", "cinquanta", "sessanta", "settanta", "ottanta", "novanta")


def _fino_a_mille() -> dict[str, int]:
    """Come si dicono i numeri da 0 a 999, anche coi due modi di dirli («centotto» e «centootto»)."""
    piccoli = {p: n for n, p in enumerate(_UNITA) if p}
    for d in range(2, 10):
        piccoli[_DECINE[d]] = d * 10
        for u in range(1, 10):
            piccoli[(_DECINE[d][:-1] if u in (1, 8) else _DECINE[d]) + _UNITA[u]] = d * 10 + u
            if u == 1:
                piccoli[_DECINE[d][:-1] + "un"] = d * 10 + 1
    tutti = {"zero": 0, **piccoli}
    for c in range(1, 10):
        cento = ("" if c == 1 else _UNITA[c]) + "cento"
        tutti[cento] = c * 100
        for parola, n in piccoli.items():
            tutti[cento + parola] = c * 100 + n
            if parola[0] in "ou":
                tutti[cento[:-1] + parola] = c * 100 + n
    return tutti


_NUMERI = _fino_a_mille()
_RE_MIGLIAIA = re.compile(r"^(?:(mille)|([a-z]{3,40}?)mila)([a-z]{0,40})$")


def _parola(p: str) -> int | None:
    """«tremilacinquecento» -> 3500; None se non e' un numero."""
    p = p.replace("é", "e").replace("è", "e").replace("ù", "u")
    if (n := _NUMERI.get(p)) is not None:
        return n
    m = _RE_MIGLIAIA.match(p)
    if not m:
        return None
    mille = 1 if m[1] else _NUMERI.get(m[2])
    resto = _NUMERI.get(m[3]) if m[3] else 0
    return None if mille is None or resto is None else mille * 1000 + resto


_RE_TOKEN = re.compile(r"[a-zà-ÿ]+|\d[\d.,]*\d|\d|[^\sa-zà-ÿ\d]|\s+")
_ARTICOLO = {"un", "uno", "una", "sei"}   # da soli quasi sempre non sono numeri: «una pizza», «sei sicuro»


# «Il 20% di 150mila euro» faceva 30, «il 4% di 2 milioni» 0,08.
_RE_GRANDI = re.compile(r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?) ?(mila|milion[ei]|miliard[oi])\b(?! e (?:mezz|\d))")


def _per_intero(m: re.Match) -> str:
    v = _num(m[1]) * {"mila": 10 ** 3, "mili": 10 ** 6 if m[2].startswith("milion") else 10 ** 9}[m[2][:4]]
    return str(round(v)) if abs(v - round(v)) < 1e-6 else m[0]


# A voce «uno», «sei» e «un milione» restano parole, perche' quasi sempre non sono numeri. Qui lo sono di sicuro (1/1/2027).
_ORDINALI = {"quarta": 4, "quinta": 5, "sesta": 6, "settima": 7, "ottava": 8, "nona": 9, "decima": 10}
_A_VOCE = ((re.compile(r"(?<=\d) (più|piu|meno|per|diviso) (uno|sei)(?= ?[?.!]?$)"), lambda m: m[0] if m[0] == " per uno" and not re.search(r"\b(?:quanto|fa|calcola\w*)\b", m.string) else f" {m[1]} {1 if m[2] == 'uno' else 6}"),   # «uno per uno» e' uno alla volta
          
           (re.compile(r"\b(siamo|eravamo|saremo|essendo) (in )?sei\b(?= (?:e|a|amici|persone|in|con|ma|per)\b| ?[,.]|$)"), lambda m: f"{m[1]} {m[2] or ''}6"),
           (re.compile(r"\bun (milione|miliardo)\b(?! e mezz)(?= (?:di (?:euro|lire|dollari)|euro|diviso|per|meno|più|piu)\b)"), lambda m: "1000000" if m[1] == "milione" else "1000000000"),
           (re.compile(r"\b(?:un|1) metro e (\d\d)\b(?! ?(?:metri|euro|per|x|%))"), lambda m: f"1,{m[1]} metri"),
           (re.compile(r"\b(a|costa|costano|viene|sta a|pago) (uno|\d{1,3}) e (\d\d)(?= (?:al|alla|all'|l'uno|l'una|il|euro)\b| all'| l')"), lambda m: f"{m[1]} {1 if m[2] == 'uno' else m[2]},{m[3]}"),
           # «la media fra 6 e 7 e mezzo» faceva 6,5. «Alle 6 e mezzo» e' un'ora, «3 kg e mezzo» ce l'ha gia' chi pesa
           (re.compile(r"(?<![\d.,:/])(?<!\balle )(?<!\ble )(?<!\bdalle )(?<!\bdelle )(?<!\bore )(?<!\bverso le )(\d{1,4}) e mezzo\b(?! (?:chilo|litro|metro|etto|giro|bicchiere))"), r"\1,5"),
           (re.compile(r"(?<=\d) alla (quarta|quinta|sesta|settima|ottava|nona|decima)(?= ?[?.!]?$)"), lambda m: f" elevato alla {_ORDINALI[m[1]]}"))


def _a_voce(t: str) -> str:
    for cosa, con in _A_VOCE:
        t = cosa.sub(con, t)
    return t


def cifre(testo: str) -> str:
    """I numeri detti a parole, in cifre: «due virgola cinque» -> «2,5», «mille e duecento» -> «1200», «tre milioni» -> «3000000», «venti per cento» -> «20%»."""
    pezzi = _RE_TOKEN.findall(testo.lower().replace("’", "'"))
    fuori, i = [], 0
    while i < len(pezzi):
        p = pezzi[i]
        n = _parola(p) if p.isalpha() else None
        dopo = pezzi[i + 2] if i + 2 < len(pezzi) and pezzi[i + 1].isspace() else ""
        per_cento = p == "cento" and len(fuori) >= 2 and fuori[-2] == "per"
        # «ho preso sei, sette e otto», «sei e mezzo», «da uno a dieci»: qui e' un numero, non il verbo e non l'articolo
        poi = pezzi[i + 4] if dopo == "e" and i + 4 < len(pezzi) else pezzi[i + 3] if i + 3 < len(pezzi) and pezzi[i + 1] == "," else dopo
        conta = p == "sei" and (poi in ("mezzo", "mezza") or poi.isalpha() and poi not in _ARTICOLO and _parola(poi) is not None) or p == "uno" and dopo in ("a", "e") and len(fuori) >= 2 and fuori[-2] in ("da", "dall'", "tra", "fra") \
            and i + 4 < len(pezzi) and (pezzi[i + 4].isdigit() or pezzi[i + 4].isalpha() and _parola(pezzi[i + 4]) is not None)
        if n is None or per_cento or not conta and p in _ARTICOLO and not (p == "sei" and dopo in ("ore", "giorni", "euro", "mesi", "anni", "minuti", "persone", "settimane")) and dopo not in ("per", "percento", "virgola", "più", "piu", "meno", "diviso", "fratto", "milione", "milioni"):
            fuori.append(p)
            i += 1
            continue
        i += 1
        while i + 1 < len(pezzi) and pezzi[i].isspace():   # «mille e duecento», «mille duecento», «cento venti»
            salta = 3 if pezzi[i + 1] == "e" and i + 3 < len(pezzi) else 1
            altro = _parola(pezzi[i + salta]) if pezzi[i + salta].isalpha() else None
            grande = 1000 if n % 1000 == 0 and n else 100 if n % 100 == 0 and n else 0
            if altro is None or not grande or not 0 < altro < grande or pezzi[i + salta] in ("un", "uno", "una"):
                break
            n, i = n + altro, i + salta + 1
        if i + 1 < len(pezzi) and pezzi[i].isspace() and pezzi[i + 1] in ("milioni", "milione", "miliardi", "miliardo"):
            n, i = n * (10 ** 6 if pezzi[i + 1].startswith("milion") else 10 ** 9), i + 2
        scritto = str(n)
        if i + 3 < len(pezzi) and pezzi[i].isspace() and pezzi[i + 1] == "virgola" and pezzi[i + 3].isalpha() and (d := _parola(pezzi[i + 3])) is not None:
            scritto, i = f"{scritto},{d}", i + 4
            if d == 0 and i + 1 < len(pezzi) and pezzi[i].isspace() and pezzi[i + 1].isalpha() and (d := _parola(pezzi[i + 1])) is not None:   # «tre virgola zero cinque»
                scritto, i = f"{scritto}{d}", i + 2
        fuori.append(scritto)
    return _a_voce(_RE_GRANDI.sub(_per_intero, re.sub(r"(?<=\d) virgola (?=\d)", ",", re.sub(r"(?<=\d) *(?:per ?cento\b|%)", "%", "".join(fuori)))))


_N = r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})+(?:,\d{1,4})?|\d{1,12}(?:[.,]\d{1,4})?)(?![\d/]|[.,:]\d)"
_EURO = r"(?: ?(?:€|euro\b))?"
_UN = r"(?:il |l'|lo |la |un |uno )?"
_CHIEDE = r"(?:quanto (?:fa|fanno|e|viene|vale|sarebbe|fa(?:nno)? in tutto)|quant'e|calcola\w*|fammi|mi fai|risultato di|conto|somma|dimmi)"
_VOLTE = {"la meta": 1 / 2, "meta": 1 / 2, "il doppio": 2, "il triplo": 3, "il quadruplo": 4}
_DI_QUANTI = {"mezz": 2, "terz": 3, "quart": 4, "quint": 5, "sest": 6, "settim": 7, "ottav": 8, "non": 9, "decim": 10, "ventesim": 20, "centesim": 100}
_SEGNI = {"per": "*", "x": "*", "×": "*", "*": "*", "moltiplicato per": "*", "piu": "+", "+": "+", "meno": "-", "-": "-", "−": "-", "diviso per": "/", "diviso": "/", "fratto": "/", ":": "/", "÷": "/", "/": "/"}
_BELLI = {"*": "×", "/": ":", "+": "+", "-": "−"}
_SEGNO = r"(moltiplicato per|diviso per|diviso|fratto|per|piu|meno|[x×*+−:÷/-])"
_RE_PERCENTO_DI = re.compile(rf"{_N}% (?:di|su|dei|degli|delle|del|della|dello|sul|sui|sulle|sugli|dell'|d') ?(?:€ ?)?{_N}(?!%)")
_RE_SCONTO_SU = re.compile(rf"\b(sconto|ribasso|riduzione|aumento|rincaro|maggiorazione) (?:del |di |pari al )?{_UN}{_N}%.{{1,30}}?\b(?:su|di|da|a) (?:\w+ ){{0,3}}?(?:€ ?)?{_N}(?!%)")
_RE_SCONTATO = re.compile(rf"{_N}{_EURO}[^.?!\d]{{0,40}}?(?:\b(meno|scontat\w+|ribassat\w+|con (?:lo |uno )?sconto|piu|aumentat\w+|rincarat\w+|con (?:l'|un )?aumento)|([-+−])) ?(?:del |dell'|di )?{_UN}{_N}%(?! ?(?:di|del|dei|su|sul|sui) ?(?:€ ?)?\d)")
_RE_IVA = re.compile(rf"{_N}{_EURO} (?:piu |\+ ?)(?:l')?iva\b(?: ?\(?(?:agevolata |ridotta |ordinaria )?(?:al |del |all'|dell')?{_N}%)?")
_CONTINUA = re.compile(r" ?/ ?\d| (?:mezz[io]|terz[io]|quart[io]|quint[io]|sest[io]|settim[io]|ottav[io]|non[io]|decim[io])\b| \w+ e (?:mezz[oa]|un quarto|tre quarti)\b| (?:alla (?:seconda|terza|quarta|quinta)|al (?:quadrato|cubo)|elevat\w+)\b")
_RE_CHE_PERCENTUALE = re.compile(rf"\b(?:che|quale|quanto in) percentuale\b[^\d?!.]{{0,20}}{_N}{_EURO} (?:su|di|rispetto a) {_N}|{_N}{_EURO} (?:su|di) {_N}{_EURO}[^\d?!.]{{0,25}}\b(?:in percentuale|che percentuale)")
_RE_PARTE = re.compile(rf"\b(?:({'|'.join(_VOLTE)})|(un|[1-9]) ({'|'.join(_DI_QUANTI)})[oi]) di (?:€ ?)?{_N}(?!%)")
_RE_DIVISO_TRA = re.compile(rf"(?:\b(?:divid|spart)\w+ {_N}{_EURO}|{_N}{_EURO} (?:divis[oaie]|da dividere|dividere|spartit\w+|da spartire)) (?:in|tra|fra) (?:noi )?{_N}(?!%)")
_RE_RADICE = re.compile(rf"\bradice (quadrata |cubica )?di {_N}")
_RE_POTENZA = re.compile(rf"{_N} (al quadrato|al cubo|elevato (?:a|al|alla) \d{{1,2}}(?!\d)|alla (?:seconda|terza|quarta))(?! \w*metr)")
_RE_CATENA = re.compile(rf"{_N}{_EURO}(?: ?{_SEGNO} ?{_N}{_EURO}){{1,12}}(?!%)")
_RE_PASSO = re.compile(rf"{_N}|{_SEGNO}")
_TEMPI = {"second": 1 / 60, "minut": 1, "or": 60, "giorn": 1440, "settiman": 10080}
_RE_IN_TEMPO = re.compile(rf"\bquant[ie] (second|minut|or|giorn|settiman)[ie] (?:sono|fanno|ci sono in|ci stanno in|in|corrispondono a) (?:un |una |un')?{_N}? ?(second|minut|or|giorn|settiman)[ieoa]\b"
                          rf"(?: e (?:(mezz[ao]|un quarto|3 quarti)|{_N}(?: minuti)?))?")

# «6 ore e 45 a 11 euro l'ora»: l'AI, con accanto la scheda sulle pause, toglieva dieci minuti (24/12/2026).
_DI_ORE = rf"{_N} ?(?:ore|ora|h)\b(?:(?: e|,)? (?:(mezz[ao]|un quarto|3 quarti)\b|(\d{{1,2}})(?: ?(?:minuti|min)\b|(?= ?(?:a|x|per|da|quant\w*|che|cosa|mi|ci|alla|in|con)\b|all'|[?!,]|$)))?)?"
_L_ORA = r" ?((?:€|euro) ?)?(?:l'ora|all'ora|ad ora|per ora|per ogni ora|orari[ae]?|[/x] ?(?:h|ora))\b"
_RE_PAGA = (re.compile(rf"{_DI_ORE}[^\d?!.]{{0,40}}?\b(?:a|per|x|da) (?:€ ?)?{_N}{_L_ORA}"), re.compile(rf"{_N}{_L_ORA}[^\d?!]{{0,60}}?{_DI_ORE}"))
_RE_SOLDI = re.compile(r"€|\beuro\b|\b(?:guadagn|prend|pag|dann|lavor)")
_RE_ORE_ATTACCATE = re.compile(r"\b(\d{1,2}) ?h ?(\d{2})\b")
_RE_SOLO_IL_CONTO = re.compile(r"\b(?:quanto|quant'e|quant[ie]|calcola\w*|conto|percentuale|somma)\b")
_RE_NON_SOLO = re.compile(r"\b(?:poss\w+|dev\w+|spett\w+|obblig\w+|legg[ei]|legal\w+|diritt\w+|scad\w+|entro|tass[ae]|nett[oaie]|lord[oaie]|contribut\w+|conviene|giust[oa]|bast\w+|dos[ei]|medicin\w+|perche|come mai)\b")


def solo_un_conto(messaggio: str) -> bool:
    """La domanda chiede solo quanto fa, e il conto l'ha gia' fatto il programma: le schede del manuale accanto confondono e basta."""
    piana = (messaggio or "").lower().translate(str.maketrans("àèéìòù", "aeeiou"))
    return len(piana) <= 300 and bool(_RE_SOLO_IL_CONTO.search(piana)) and not _RE_NON_SOLO.search(piana) and piana.count("?") < 2 and bool(fatti(messaggio))


# «Quanto fa il 20% di 135?»: tutta la domanda e' il conto. Con 27 scritto accanto, a voce un'AI ha detto «venti euro» (24/12/2026).
_RE_PRIMA = re.compile(r"^(?:(?:ehi|ciao|ok|allora|senti|scusa|jack|per favore|mi (?:sai dire|dici|diresti|fai|calcoli)|sai dirmi|dimmi|puoi (?:dirmi|calcolare|calcolarmi)|calcola(?:mi)?|fammi|(?:il )?(?:risultato|conto)(?: di)?|"
                       r"quanto (?:fa|fanno|e|viene|vale|sarebbe|farebbe)|quant'e|qual e|qual'e)[ ,:]+)+")
_CODE = ("per favore", "grazie", "jack", "in totale", "in tutto", "esattamente", "di preciso", "quanto fa", "quanto fanno", "quanto viene", "quant'e", "fa", "uguale", "quanto e")
_A_PAROLE = {" × ": " per ", " : ": " diviso ", " + ": " più ", " − ": " meno ", " = ": " fa "}


def risposta(messaggio: str, vocale: bool = False, primo: bool = True) -> str:
    """La risposta gia' pronta, se la domanda e' un conto e basta: sempre giusta e subito. "" se c'e' altro da capire.
    `primo`: e' il primo messaggio della chat. Dopo, «4x5» da solo puo' essere la misura di una stanza."""
    if not isinstance(messaggio, str) or len(messaggio) > 160 or "\n" in messaggio.strip():
        return ""
    t = re.sub(r"\s+", " ", cifre(messaggio).translate(str.maketrans("àèéìòù", "aeeiou"))).strip(" ?!.,=")
    for coda in _CODE * 2:
        t = t.removesuffix(" " + coda).rstrip(" ?!.,=")
    chiede = _RE_PRIMA.match(t) or re.search(r"\b(?:quanto|quant'e|fa|uguale)\b", messaggio.lower())
    t = _RE_PRIMA.sub("", t, count=1)
    soldi = t.endswith((" euro", "€"))
    t = t.removesuffix("euro").removesuffix("€").rstrip()
    modi = (t, re.sub(r"^(?:il|lo|la|i) |^l'", "", t))
    if not chiede and re.fullmatch(r"\d+(?: ?[-–] ?\d+)+", t):   # «4-4-2», «2-1», «10-12»
        return ""
    if (chiede or primo and re.search(r"[+×*x:]", t)) and _RE_FRAZIONI.fullmatch(t) and (fatto := _frazioni(t)):
        detto, passaggi = fatto
        if vocale:
            return ""   # «5 fratto 4» letto cosi' com'e' non si capisce: lo dice l'AI, col conto gia' fatto accanto
        prima, ultimo = detto.rsplit(" = ", 1)
        return f"{prima} = **{ultimo}**" + (f"\n\n{passaggi}" if passaggi else "")
    if not (chiede or primo) or not any(r.fullmatch(m) for r in (_RE_PERCENTO_DI, _RE_PARTE, _RE_RADICE, _RE_POTENZA, _RE_CATENA) for m in modi) or len(fatto := fatti(messaggio)) != 1:
        return ""
    detto = re.sub(r",(\d)$", r",\g<1>0", fatto[0]) if soldi else fatto[0]
    if vocale:
        for segno, parola in _A_PAROLE.items():
            detto = detto.replace(segno, parola)
    else:
        prima, ultimo = detto.rsplit(" ", 1)
        detto = f"{prima} **{ultimo}**"
    return detto[0].upper() + detto[1:] + (" euro." if soldi else ".")


def _num(t: str) -> float:
    return float(t.replace(".", "").replace(",", ".")) if "," in t or re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+", t) else float(t)


def scritto(v: float, decimali: int = 2) -> str:
    """All'italiana: 1.234,5. Due decimali, o quattro se e' un numero piccolo."""
    if v != v or math.isinf(v):
        return ""
    d = decimali if abs(v) >= 1 or not v else 4 if abs(v) >= 0.001 else min(12, 1 - math.floor(math.log10(abs(v))))   # 0,0000012
    t = f"{round(v + (1e-9 if v >= 0 else -1e-9), d):,.{d}f}".rstrip("0").rstrip(".") if d else f"{v:,.0f}"
    if not t.strip("-0.,"):   # «5 − 5 = -0»
        return "0"
    return t.replace(",", "§").replace(".", ",").replace("§", ".") or "0"


# «2/3 + 3/4 - 1/6»: un'AI ha scritto «2/3 = 4/12» e il risultato era sbagliato (24/12/2026).
_FRAZ = r"\d{1,4}(?: ?/ ?\d{1,4})?"
_RE_FRAZIONI = re.compile(rf"(?<![\d.,/])(?=[^a-z]{{0,120}}\d ?/ ?\d){_FRAZ}(?: ?(?:\bper\b|\bx\b|\bpiu\b|\bmeno\b|\bdiviso(?: per)?\b|[x×*+−:÷-]) ?{_FRAZ}){{1,8}}(?![\d/]|[.,]\d)")
_RE_PEZZO_FRAZ = re.compile(r"(\d{1,4})(?: ?/ ?(\d{1,4}))?|(per|x|piu|meno|diviso(?: per)?|[×*+−:÷-])")
_RE_FRAZIONE_DI = re.compile(rf"(?<![\d.,/])(\d{{1,3}}) ?/ ?(\d{{1,3}}) di (?:€ ?)?{_N}(?!%)")
_RE_DI_FRAZIONI = re.compile(rf"\b{_CHIEDE}\b|\bfrazion\w+|\bespression\w+|\brisolv\w+|\bspieg\w+")


def _fraz(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def _frazioni(conto: str) -> tuple[str, str] | None:
    """(«2/3 + 3/4 − 1/6 = 5/4 (cioè 1,25)», il passaggio col denominatore comune). None se non e' un conto con le frazioni."""
    numeri, segni = [], []
    for m in _RE_PEZZO_FRAZ.finditer(conto):
        if m[3]:
            segni.append(_SEGNI[m[3]])
        elif m[2] and not int(m[2]):
            return None
        else:
            numeri.append((int(m[1]), int(m[2] or 1)))
    if len(numeri) != len(segni) + 1 or not any(b > 1 for _, b in numeri):
        return None
    scritta = " ".join(x for i, (a, b) in enumerate(numeri) for x in ([_BELLI[segni[i - 1]]] if i else []) + [f"{a}/{b}" if b > 1 else str(a)])
    termini, segno_dei = [Fraction(*numeri[0])], ["+"]
    for s, n in zip(segni, numeri[1:]):
        if s == "/" and not n[0]:
            return None
        if s in "*/":
            termini[-1] = termini[-1] * Fraction(*n) if s == "*" else termini[-1] / Fraction(*n)
        else:
            termini.append(Fraction(*n))
            segno_dei.append(s)
    totale = sum(-x if s == "-" else x for s, x in zip(segno_dei, termini))
    detto = f"{scritta} = {_fraz(totale)}" + (f" (cioè {_circa(float(totale))})".replace("cioè circa", "circa") if totale.denominator > 1 else "")
    if len(termini) < 2:
        solo_per = "/" not in segni
        su, giu = math.prod(a for a, _ in numeri), math.prod(b for _, b in numeri)
        return detto, ("Si moltiplicano i numeri sopra tra loro e quelli sotto tra loro: " + f"{su}/{giu}" + (f", che si semplifica in {_fraz(totale)}." if Fraction(su, giu) == totale and _fraz(totale) != f"{su}/{giu}" else ".")
                       if solo_per else "Per dividere si moltiplica per la frazione capovolta.")
    sotto = math.lcm(*(x.denominator for x in termini))
    sopra = [x.numerator * (sotto // x.denominator) for x in termini]
    riga = " ".join(x for i, (s, n) in enumerate(zip(segno_dei, sopra)) for x in ([_BELLI[s]] if i else []) + [f"{n}/{sotto}"])
    intero = sum(-n if s == "-" else n for s, n in zip(segno_dei, sopra))
    fine = f"{intero}/{sotto}" + ("" if _fraz(totale) == f"{intero}/{sotto}" else ", cioè 0" if not totale else f", che si semplifica in {_fraz(totale)}")
    prima = "Prima le moltiplicazioni e le divisioni, poi si porta tutto" if any(s in "*/" for s in segni) else "Si porta tutto"
    return detto, f"{prima} allo stesso denominatore, {sotto}: {riga} = {fine}." if sotto > 1 else ""


# «Marta ha pagato 90 di benzina, Luca 30, io niente: come pareggiamo?»: i conti di ognuno erano giusti, ma alla fine i soldi andavano alla persona sbagliata (24/12/2026).
_RE_PAREGGIA = re.compile(r"\b(?:pareggi\w*|(?:fare|far|siamo|essere) pari|alla pari|chi deve (?:dare |ridare )?(?:quanto|quanti|soldi)|chi deve (?:dare|ridare) (?:i soldi )?a chi|chi (?:deve|da) (?:quanto |cosa )?a chi|chi paga chi|chi da (?:i soldi )?a chi|(?:fare|facciamo|fai|fammi|rifare) i conti|"
                          r"quanto (?:deve|devo|dobbiamo|devono) (?:dare|ridare|restituire|darmi|dargli|darle|ridarmi|ridargli)|quanto (?:mi|gli|le) (?:deve|devono|devo)|divid\w+ (?:le |la |i |il |tutte le |queste )?(?:spes[ae]|costi|conto)|(?:le |la )?spes[ae] (?:da )?divi\w+|sald\w+ i conti|come ci (?:sistemiamo|regoliamo))\b")
_VERBO_SPESO = r"(?:ha|ho|hai) (?:gia |poi |anche |solo |invece )?(?:pagat[oa]|spes[oa]|mess[oa]|anticipat[oa]|sborsat[oa]|versat[oa]|tirat[oa] fuori)"
_NIENTE = r"(?:niente|nulla|zero|0(?: ?euro)?)"
_RE_HA_PAGATO = re.compile(rf"\b([a-z]{{2,20}}) (?:{_VERBO_SPESO} )?(?:(?:il |la |lo |i |le |l')?[a-z]+ (?:per |a |da )?)??(?:€ ?)?(?:{_N}{_EURO}|({_NIENTE}))(?! ?(?:%|person\w+|giorn\w+|nott\w+|ann\w+|or[ae]\b|amic\w+|di noi))")
_RE_QUANTI_SIAMO = re.compile(r"\b(?:siamo|eravamo|saremo|in tutto|in|tra|fra)(?: in)? (\d{1,2})(?: (?:person[ae]|amic[hie]+|ragazz[ie]))?\b(?! ?(?:%|€|euro|giorn\w+|nott\w+|or[ae]\b|settiman\w+))")
_NON_NOMI = frozenset(("in", "di", "da", "per", "a", "e", "ha", "ho", "con", "su", "tra", "fra", "il", "la", "lo", "le", "gli", "un", "una", "uno", "che", "poi", "altri", "altre", "euro", "circa", "solo", "invece", "siamo", "eravamo", "spesa", "benzina", "hotel", "cena", "pranzo",
                       "albergo", "casa", "autostrada", "pagato", "speso", "messo", "anticipato", "tutto", "totale", "quasi", "piu", "meno", "sono", "era", "sera", "giorni", "del", "della", "dei", "delle", "al", "alla", "biglietti", "taxi", "treno", "noi", "ognuno", "pago", "fa", "costa", "costato"))


_IL_TOTALE = frozenset(("abbiamo", "avevamo", "totale", "tutto"))
_NON_E_UN_NOME = re.compile(r"(?:[aeou]no|[aei]va|[aiu]t[aoei]|[aei]re|ion[ei])\Z")   # «c'erano 15 euro di mancia»
# «200 per l'hotel e 50 per la benzina»: sono soldi della stessa persona.
_RE_E_ANCHE = re.compile(rf"(?: (?:per|di|in|a) (?:(?:il|lo|la|i|gli|le|un|una) |l')?[a-z]+)?,? ?(?:e |piu |\+ ?)(?:altri |altre |anche |poi )*(?:€ ?)?{_N}{_EURO}(?! ?(?:%|person\w+|giorn\w+|nott\w+|ann\w+|or[ae]\b|amic\w+))")
_RE_ALTRI_NUMERI = re.compile(rf"{_N}(?! ?(?:%|person\w+|giorn\w+|nott\w+|settiman\w+|mes[ei]\b|ann\w+|or[ae]\b|amic\w+|ragazz\w+|km\b|di noi|volt\w+))")


# «ha anticipato tutto Franco, 150 euro», «ho pagato io 120 euro»: il nome viene dopo.
_RE_POI_IL_NOME = re.compile(rf"\b(h[ao] (?:gia )?(?:pagato|anticipato|messo|speso|sborsato))(?: tutt[oa])?(?: lui| lei)? ([a-z]{{2,20}}),? (?=(?:€ ?)?{_N}{_EURO})")


def _pareggio(t: str) -> list[str]:
    """Chi ha speso quanto, quanto tocca a testa e chi deve dare a chi, con meno passaggi possibile."""
    if not _RE_PAREGGIA.search(t) or re.search(r"%|\bper ?cento\b", t):   # «il 30 per cento lo tengono loro, il resto e' mio»: non sono spese da dividere in parti uguali (27/12/2026)
        return []
    t = _RE_POI_IL_NOME.sub(lambda m: f"{m[2]} {m[1]} " if m[2] in NOMI or m[2] == "io" else m[0], t)
    spese: dict[str, float] = {}
    visti, fine, insieme = 0, 0, None
    while m := _RE_HA_PAGATO.search(t, fine):
        nome, fine = "tu" if m[1] in ("io", "ho") else m[1], m.end()
        if nome in _NON_NOMI and not (nome in _IL_TOTALE and m[2]) or nome not in NOMI and _NON_E_UN_NOME.search(nome):
            continue
        visti += bool(m[2])
        if nome in _IL_TOTALE:   # «abbiamo speso 300 in 4»: e' la somma, non una persona
            insieme = _num(m[2]) if m[2] else insieme
            continue
        spese[nome] = spese.get(nome, 0.0) + (_num(m[2]) if m[2] else 0.0)
        while m[2] and (ancora := _RE_E_ANCHE.match(t, fine)):
            spese[nome], visti, fine = spese[nome] + _num(ancora[1]), visti + 1, ancora.end()
    if insieme is not None and abs(insieme - sum(spese.values())) > 0.01:
        return []
    quanti = _RE_QUANTI_SIAMO.search(t)
    if visti != len(_RE_ALTRI_NUMERI.findall(_RE_QUANTI_SIAMO.sub(" ", t))):   # una cifra che non si sa di chi e': il conto sarebbe sbagliato
        return []
    n = int(quanti[1]) if quanti else len(spese)
    if not spese or not max(2, len(spese)) <= n <= 20 or not sum(spese.values()):
        return []
    if len(spese) == 1:   # ha pagato tutto uno
        (uno, totale), = spese.items()
        a_chi = "a te" if uno == "tu" else f"{'ad' if uno[0] == 'a' else 'a'} {uno.capitalize()}"
        return [f"{scritto(totale)} euro in {n} fanno {_circa(totale / n)} euro a testa: chi non ha pagato{', cioè anche tu,' if uno != 'tu' else ''} deve darli {a_chi}, che in tutto {'ricevi' if uno == 'tu' else 'riceve'} {_circa(totale - totale / n)} euro"]
    if n > len(spese) and "tu" not in spese:
        spese["tu"] = 0.0
    altri = n - len(spese)
    testa = sum(spese.values()) / n
    chi = lambda x: "tu" if x == "tu" else x if x.startswith(("chi ", "la ")) else x.capitalize()
    senza = ["chi non ha pagato niente"] if altri == 1 else [f"la {i}ª persona che non ha pagato" for i in range(1, altri + 1)]
    devono = [[x, testa - v] for x, v in spese.items() if testa - v > 0.005] + [[x, testa] for x in senza]
    avanza = [[x, v - testa] for x, v in spese.items() if v - testa > 0.005]
    giri = []
    for x, quanto in ([d[0], d[1]] for d in sorted(devono, key=lambda d: -d[1])):
        for a in sorted(avanza, key=lambda a: -a[1]):
            passa = min(quanto, a[1])
            if passa > 0.005:
                giri.append(f"{chi(x)} ti dà {_circa(passa)} euro" if a[0] == "tu" else f"{chi(x)} {'dai' if x == 'tu' else 'dà'} {_circa(passa)} euro {'ad' if a[0][0] == 'a' else 'a'} {a[0].capitalize()}")
                quanto, a[1] = quanto - passa, a[1] - passa
    if not giri or len(giri) > 12:
        return []
    speso = ", ".join(f"{chi(x)} {scritto(v)}" for x, v in spese.items())
    return [f"spese: {speso}; in tutto {_circa(sum(spese.values()))} euro, {_circa(testa)} a testa in {n}; per pareggiare: " + ", ".join(giri) + ", e nessun altro passaggio"]


def _circa(v: float) -> str:
    detto = scritto(v)
    return detto if abs(_num(detto.lstrip("-")) - abs(v)) < 1e-6 else f"circa {detto}"


def _paga(ore: str, parte: str | None, minuti: str | None, euro: str) -> list[str]:
    in_piu = {"m": 30, "u": 15, "3": 45}[parte[0]] if parte else int(minuti or 0)
    if in_piu > 59 or not 0 < (quante := _num(ore)) <= 1000:
        return []
    detto = f"{scritto(quante)} ore" + (f" e {in_piu} minuti" if in_piu else "")
    in_ore = f" ({scritto(quante + in_piu / 60, 4)} ore)" if in_piu else ""
    return [f"{detto}{in_ore} a {scritto(_num(euro))} euro l'ora fanno {_circa((quante + in_piu / 60) * _num(euro))} euro"]


# «18 euro l'ora per 26 ore: se ne metto via un quinto quanto mi resta?»: la seconda meta' del conto (24/12/2026).
_RE_NE_VIA = re.compile(rf"\bne (?!teng|tien|conserv)(?:[a-z]+ ){{1,3}}?(?:(un|[1-9]) ({'|'.join(_DI_QUANTI)})[oi]\b|(?:la )?(meta)\b|(?:il |l')?{_N}%)")
_RE_QUANTO_RESTA = re.compile(r"\b(?:quant[oi]|cosa|quanti soldi)\b[^?.!\d]{0,30}?\b(?:rest|riman|avanz)(?:a|e|ano|ono|erebbe|erebbero|era|eranno|rebbe|ra)\b")


def _quanto_resta(t: str, note: list[str]) -> list[str]:
    """Quello che resta di una cifra tolta la parte che ha detto. La cifra e' il conto appena fatto, o l'unica in euro della domanda."""
    parti = _RE_NE_VIA.findall(t)
    fatte = [m[1] for n in note if (m := re.search(r"fanno ([\d.]+(?:,\d+)?) euro$", n))]
    dette = re.findall(rf"(?:€ ?{_N}|{_N} ?(?:€|euro\b))", t)
    if len(parti) != 1 or not _RE_QUANTO_RESTA.search(t) or not (len(fatte) == 1 or not note and len(dette) == 1):
        return []
    quanti, di_quanti, meta, percento = parti[0]
    parte = 0.5 if meta else _num(percento) / 100 if percento else (1 if quanti == "un" else int(quanti)) / _DI_QUANTI[di_quanti]
    totale = _num(fatte[0] if fatte else dette[0][0] or dette[0][1])
    if not 0 < parte < 1:
        return []
    nome = "la metà" if meta else f"il {scritto(_num(percento))}%" if percento else f"{quanti} {di_quanti}{'o' if quanti == 'un' else 'i'}"
    return [f"{nome} di {scritto(totale)} euro {'sono' if quanti not in ('', 'un') else 'è'} {_circa(totale * parte)} euro: ne restano {_circa(totale * (1 - parte))}"]


# «6 ore a 35 euro l'ora più 180 di materiali, IVA 22»: a voce l'AI ha detto 500 euro e 20 invece di 475,80 (24/12/2026).
_RE_E_POI = re.compile(rf"(?:\bpiu\b|\+|,| e) ?(?:altri |circa )?(?:€ ?)?{_N}{_EURO} (?:euro )?(?:di|per|del|della|dei) (?:il |la |i |l')?(material\w+|pezz\w+|ricamb\w+|trasfert\w+|chiamat\w+|uscit\w+|viaggi\w*|trasport\w+|attrezz\w+|vernic\w+|spes[ae]|noleggi\w*|prodott\w+)\b")
_RE_CON_IVA = re.compile(rf"\biva\b(?: ?(?:ordinaria|agevolata|ridotta))?(?: ?(?:al|del|a|=|:))? ?{_N} ?%?|{_N} ?% (?:di )?iva\b")
_RE_SENZA_IVA = re.compile(r"\b(?:senza iva|iva (?:esclusa|inclusa|compresa|esente)|esente|forfettari\w*|ivat\w+|non (?:metto|applico|si applica) (?:l')?iva)\b")


def _preventivo(t: str, note: list[str]) -> list[str]:
    """Ore, materiali e IVA messi insieme, se la domanda chiede il totale."""
    lavoro = next((_num(m[1]) for n in note if (m := re.search(r"l'ora fanno (?:circa )?([\d.,]+) euro$", n))), None)
    if lavoro is None or sum("l'ora fanno" in n for n in note) != 1:
        return []
    voci = [(_num(m[1]), m[2]) for m in _RE_E_POI.finditer(t)]
    iva = None if _RE_SENZA_IVA.search(t) else _RE_CON_IVA.search(t)
    quota = _num(iva[1] or iva[2]) if iva else 0
    if not voci and not iva or quota > 25:
        return []
    base = lavoro + sum(v for v, _ in voci)
    detto = " + ".join([scritto(lavoro)] + [scritto(v) for v, _ in voci]) + f" = {scritto(base)} euro" if voci else f"{scritto(base)} euro"
    if not iva:
        return [f"lavoro {'e ' + voci[0][1] if voci else ''}: {detto}".replace(" :", ":")]
    return [f"senza IVA {detto}; IVA al {scritto(quota)}% {_circa(base * quota / 100)} euro; totale {_circa(base * (1 + quota / 100))} euro"]


# Quello che queste regole non sanno leggere: la nota direbbe un conto sbagliato, e l'AI ha l'ordine di non rifarlo.
_RE_PER_MILLE = re.compile(r"(?i)(?:\b(?:il|del|al|un) |\b(?:l|dell|all)['’])\d+(?:,\d+)? ?per ?mille\b|\bper ?mille (?:di|su|sul|del|dell)|‰")
_RE_COM_ERA = re.compile(r"\b(?:prima|costava|valeva|originale|prezzo pieno|di partenza|senza (?:lo )?sconto|gia scontat\w+)\b")
_RE_PRIMA_DEL_CONTO = re.compile(r"(?:\d ?[:%]|[-−+*×/÷^(]|\b(?:meno|piu|per|diviso|fratto|elevato a(?:lla)?)) ?$")
_RE_DOPO_IL_CONTO = re.compile(r" ?(?:[-−+*×:/÷^)]|(?:meno|piu|per|x|diviso|fratto|elevato|al quadrato|al cubo)\b) ?[\d(a]|,\d|\^")


_RE_UNO_DIVERSO = re.compile(rf"\b(?:divid\w*|spartir\w*|spartisc\w*|conto (?:di|da)) (?:il conto (?:di|da) )?(?:€ ?)?{_N}{_EURO}? (?:in|tra|fra) (\d{{1,3}})\b(?! ?(?:rate|mesi|anni))[^.!?]{{0,90}}?\b(?:€ ?)?{_N}{_EURO}? (?:in )?(meno|piu) (?:degli altri|di tutti|di noi|rispetto)")


# «87,60 in 3, io ho bevuto 12 euro in più»: anche detto cosi' la parte non e' uguale per tutti, e «diviso 3 fa 29,2» portava fuori strada (1/1/2027).
_RE_UNO_IN_PIU = re.compile(rf"\b(?:divid\w*|spartir\w*|spartisc\w*|conto (?:di|da)) (?:il conto (?:di|da) )?(?:€ ?)?{_N}{_EURO}? (?:in|tra|fra) (\d{{1,3}})\b(?! ?(?:rate|mesi|anni))[^.!?\d]{{0,60}}?\bh[oa] [^.!?\d]{{0,40}}?(?:€ ?)?{_N}{_EURO}? (?:in|di) (meno|piu)\b")
_RE_NON_UGUALI = re.compile(r"\d[^.!?]{0,20}\b(?:in|di) (?:piu|meno)\b|\b(?:tranne|solo io|a parte|doppio|triplo|la meta|di piu|di meno|non uguali|in base|in proporzione|a seconda|solo in)\b")


def fatti(messaggio: str) -> list[str]:
    """I conti gia' fatti, da dare all'AI. [] se la domanda non ne ha."""
    testo = messaggio or ""
    if not 3 <= len(testo) <= 600 or "```" in testo or "http" in testo:
        return []
    t = re.sub(r"\s+", " ", cifre(testo).translate(str.maketrans("àèéìòù", "aeeiou")))
    if not re.search(r"\d", t) or _RE_PER_MILLE.search(testo) or re.search(r"\d ?(?:mila|milion|miliard)", t):
        return []
    from . import ore_e_minuti
    if (tempo := ore_e_minuti.fatti(t)) is not None:   # «1 ora e 45 più 2 ore e 30»: non e' «45 + 2»
        return tempo
    from . import conti_quotidiani   # sigarette, dosi, sonno, abbonamenti: la domanda e' tutta li', coi suoi numeri contati
    if suo := conti_quotidiani.fatti(t):
        return suo
    note: list[str] = []
    if m := _RE_UNO_DIVERSO.search(t) or _RE_UNO_IN_PIU.search(t):   # «187,50 in 5, Luca paga 10 euro in meno degli altri»: l'AI toglieva 10 dalla quota uguale, e la somma non era piu' quella che diceva lui (31/12/2026)
        totale, n, diff = _num(m[1]), int(m[2]), _num(m[3]) * (-1 if m[4] == "meno" else 1)
        altri = (totale - diff) / n
        if 2 <= n <= 100 and altri > 0 and altri + diff >= 0:
            return [f"{scritto(totale)} euro in {n}, con uno che paga {scritto(abs(diff))} euro in {m[4]} degli altri: lui {_circa(altri + diff)} euro, ognuno degli altri {n - 1} {_circa(altri)} euro (la differenza è proprio {scritto(abs(diff))} e la somma torna {scritto(totale)})"]
    for m in _RE_IVA.finditer(t):
        base, quota = _num(m[1]), _num(m[2]) if m[2] else 22
        note.append(f"{scritto(base)} più IVA al {scritto(quota)}% fa {_circa(base * (1 + quota / 100))} (l'IVA è {_circa(base * quota / 100)})")
    a_pezzi = re.search(r"\b(?:coupon|buon[oi]|second[oa]|terz[oa]|ultim[oa]) ?(?:sconto|pezzo|da|di|articolo|capo|paio|prodotto)\b", t)   # «20% sul secondo pezzo», «e un coupon da 10»: il conto non e' uno sconto solo
    for m in () if a_pezzi else _RE_SCONTO_SU.finditer(t):
        quota, base = _num(m[2]), _num(m[3])
        if 1900 <= base <= 2100 and len(re.findall(_N, t)) > 2:   # «dal gennaio 2027 su 1500 euro»
            continue
        giu = m[1] in ("sconto", "ribasso", "riduzione")
        nome = "lo sconto" if giu else "l'aumento"
        note.append(f"{scritto(base)} con {nome} del {scritto(quota)}% fa {_circa(base * (1 - quota / 100 if giu else 1 + quota / 100))} ({nome} è {_circa(base * quota / 100)})")
    if not note and not _RE_COM_ERA.search(t):
        for m in () if a_pezzi else _RE_SCONTATO.finditer(t):
            base, quota = _num(m[1]), _num(m[4])
            giu = (m[2] or "").startswith(("meno", "scont", "ribass", "con lo sconto", "con uno sconto", "con sconto")) or (m[3] or "") in ("-", "−")
            note.append(f"{scritto(base)} {'meno' if giu else 'più'} il {scritto(quota)}% fa {_circa(base * (1 - quota / 100 if giu else 1 + quota / 100))} (il {scritto(quota)}% è {_circa(base * quota / 100)})")
    if not note:
        for m in _RE_PERCENTO_DI.finditer(t):
            note.append(f"il {scritto(_num(m[1]))}% di {scritto(_num(m[2]))} è {_circa(_num(m[1]) * _num(m[2]) / 100)}")
    if len(re.findall(r"\d%", t)) > max(1, len(note)):   # «20% e poi 10%»: un conto solo dei due non e' la risposta
        note = []
    for m in _RE_CHE_PERCENTUALE.finditer(t):
        a, b = _num(m[1] or m[3]), _num(m[2] or m[4])
        if b:
            note.append(f"{scritto(a)} su {scritto(b)} è il {_circa(a / b * 100)}%".replace("il circa", "circa il"))
    for m in _RE_PARTE.finditer(t):
        if _CONTINUA.match(t[m.end():]):   # «la meta' di tre quarti» non e' la meta' di 3, «un quarto di 1 chilo e mezzo» non e' un quarto di 1
            continue
        quanto = _VOLTE[m[1]] if m[1] else (1 if m[2] == "un" else int(m[2])) / _DI_QUANTI[m[3]]
        note.append(f"{re.sub(r' di [^ ]*$', '', m[0]).replace('la meta', 'meta').replace('meta', 'la metà')} di {scritto(_num(m[4]))} è {_circa(_num(m[4]) * quanto)}")
    for m in _RE_DIVISO_TRA.finditer(t):
        if (parti := _num(m[3])) and not _RE_NON_UGUALI.search(t[m.end():]) and not re.search(r"\d%|\bmancia\b", t[:m.start()]) and "mancia" not in t[m.end():]:   # «il 15% di mancia su 64 euro diviso in 2»: non e' 64 : 2
            note.append(f"{scritto(_num(m[1] or m[2]))} diviso {scritto(parti)} fa {_circa(_num(m[1] or m[2]) / parti)}")
    for m in _RE_RADICE.finditer(t):
        cubica = (m[1] or "").startswith("cub")
        note.append(f"la radice {'cubica' if cubica else 'quadrata'} di {scritto(_num(m[2]))} è {_circa(round(_num(m[2]) ** (1 / 3 if cubica else 1 / 2), 9))}")
    for m in _RE_POTENZA.finditer(t):
        a = {"al quadrato": 2, "al cubo": 3, "alla seconda": 2, "alla terza": 3, "alla quarta": 4}.get(m[2]) or int(re.search(r"\d+", m[2])[0])
        if _num(m[1]) ** min(a, 60) < 1e15:
            note.append(f"{scritto(_num(m[1]))} elevato alla {a} fa {_circa(_num(m[1]) ** a)}")
    for m in _RE_IN_TEMPO.finditer(t):
        if re.match(r" ?(?:(?:e|,|piu|\+) ?\d|(?:or|giorn|second|settiman|mes)[ieoa]\b)", t[m.end():]):   # «2 giorni e 5 ore»
            continue
        quanto = (_num(m[2]) if m[2] else 1) * _TEMPI[m[3]]
        quanto += {"mezz": 0.5, "un quarto": 0.25, "3 quarti": 0.75}.get(m[4].rstrip("ao") if m[4] and m[4].startswith("mezz") else m[4], 0) * _TEMPI[m[3]] if m[4] else _num(m[5]) if m[5] and m[3] == "or" else 0
        if m[1] != m[3]:
            note.append(f"{re.sub(r'^quant[ie] [a-z]+ (?:sono|fanno|ci sono in|ci stanno in|in|corrispondono a) ', '', m[0])} = {_circa(quanto / _TEMPI[m[1]])} {m[1]}{'e' if m[1] in ('or', 'settiman') else 'i'}")
    con_ore = _RE_ORE_ATTACCATE.sub(r"\1 ore e \2", t)
    di_soldi = bool(_RE_SOLDI.search(t))   # «a 100 all'ora» da solo e' una velocita'
    for m in _RE_PAGA[0].finditer(con_ore):
        note += _paga(m[1], m[2], m[3], m[4]) if m[5] or di_soldi else []
    if not any("l'ora" in n for n in note):
        for m in _RE_PAGA[1].finditer(con_ore):
            note += _paga(m[3], m[4], m[5], m[1]) if m[2] or di_soldi else []
    note += _quanto_resta(t, note)
    note += _preventivo(t, note)
    note += _pareggio(t)
    for m in _RE_FRAZIONE_DI.finditer(t):
        if int(m[2]) > 1 and int(m[1]) and not re.search(rf"{m[1]} ?/ ?{m[2]}/\d", t):
            note.append(f"{m[1]}/{m[2]} di {scritto(_num(m[3]))} è {_circa(_num(m[3]) * int(m[1]) / int(m[2]))}")
    if not note and _RE_DI_FRAZIONI.search(t):
        for m in _RE_FRAZIONI.finditer(t):
            if fatto := _frazioni(m[0]):
                note.append(fatto[0] + (f"; {fatto[1][0].lower() + fatto[1][1:].rstrip('.')}" if fatto[1] else ""))
    if not note and (re.search(rf"\b{_CHIEDE}\b", t) or _RE_CATENA.fullmatch(t.strip(" ?!.="))):
        for m in _RE_CATENA.finditer(t):
            if _RE_PRIMA_DEL_CONTO.search(t[:m.start()]) or _RE_DOPO_IL_CONTO.match(t[m.end():]):   # «-5 + 3», «(10-2)*3+1», «100:4+5»: e' un pezzo del conto
                continue
            passi = [(x[1], x[2]) for x in _RE_PASSO.finditer(re.sub(r"€|euro", "", m[0]))]
            conto = " ".join(repr(_num(n)) if n else _SEGNI[s] for n, s in passi)
            fatto = re.search(r"= (-?[\d.e+-]+)$", strumenti.calcola(conto))
            if fatto and abs(float(fatto[1])) < 1e15:
                note.append(f"{' '.join(scritto(_num(n), 4) if n else _BELLI[_SEGNI[s]] for n, s in passi)} = {_circa(float(fatto[1]))}")
    return list(dict.fromkeys(note))[:4]
