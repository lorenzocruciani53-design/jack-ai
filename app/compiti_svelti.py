"""I compiti che hanno una risposta sola (1/1/2027): proporzioni, derivate e integrali dei polinomi e delle funzioni note, semplifica 18/24, 20% in frazione, arrotonda, notazione scientifica, binario di 25, divisori, «1234 e' divisibile per 3?».

Il programma risponde subito e dice la regola in una riga: un'AI veloce qui sbaglia spesso un segno. Quello che non riconosce per intero lo lascia all'AI."""
from __future__ import annotations

import math
import re
from datetime import date
from fractions import Fraction

_N = r"-?\d{1,9}(?:[.,]\d{1,6})?"
_PRIMA = r"(?:(?:jack|ok|ciao),? |(?:mi )?(?:puoi |sai )?(?:calcola(?:re|mi)?|trova(?:re|mi)?|risolvi(?:mi)?|risolvere|fa(?:i|mmi)?|fare|dimmi|dire|qual è|quanto (?:fa|è|vale)) |(?:il |la |lo |l'))*"
_SU = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _num(x: str) -> Fraction:
    return Fraction(x.replace(",", "."))


def _s(v) -> str:
    v = Fraction(v)
    if v.denominator == 1:
        return str(v.numerator).replace("-", "−")
    d = v.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    if d == 1 and v.denominator <= 10000:
        return f"{float(v):.6f}".rstrip("0").replace(".", ",").replace("-", "−")
    return f"{v.numerator}/{v.denominator}".replace("-", "−")


def proporzione(testo: str) -> str:
    """«3 : 5 = x : 20», con la x in uno dei quattro posti."""
    q = rf"({_N}|x)"
    m = re.fullmatch(rf"(?i){_PRIMA}(?:la |questa )?(?:proporzione)?(?: ?:)? ?{q} ?(?::|/|sta a|÷) ?{q} ?(?:=|come|::) ?{q} ?(?::|/|sta a|÷) ?{q}", testo)
    if not m:
        return ""
    a, b, c, d = (x.lower() for x in m.groups())
    if [a, b, c, d].count("x") != 1:
        return ""
    if "x" in (a, d):
        sopra, sotto, chi = (b, c), d if a == "x" else a, "i medi"
    else:
        sopra, sotto, chi = (a, d), c if b == "x" else b, "gli estremi"
    if not _num(sotto):
        return ""
    v = _num(sopra[0]) * _num(sopra[1]) / _num(sotto)
    return f"**x = {_s(v)}**\nSi moltiplicano {chi} e si divide per l'altro: {sopra[0]} × {sopra[1]} : {sotto} = {_s(v)}."


def _polinomio(t: str) -> dict[int, Fraction] | None:
    t = t.replace(" ", "").replace("−", "-").replace("**", "^").replace("·", "").replace("*", "").translate(str.maketrans({"²": "^2", "³": "^3", "⁴": "^4", "⁵": "^5"}))
    t = re.sub(r"\((\d+)/(\d+)\)", r"\1/\2", t)
    if not t or not re.fullmatch(r"(?:[+-]?(?:\d{1,6}(?:[.,]\d{1,4}|/\d{1,4})?x(?:\^\d{1,2})?|x(?:\^\d{1,2})?(?:/\d{1,4})?|\d{1,6}(?:[.,]\d{1,4}|/\d{1,4})?)(?=[+-]|$)){1,8}", t):
        return None
    p: dict[int, Fraction] = {}
    for m in re.finditer(r"([+-]?)(?:(\d+(?:[.,]\d+|/\d+)?)?(x)(?:\^(\d+))?(?:/(\d+))?|(\d+(?:[.,]\d+|/\d+)?))", t):
        if m[5] == "0" or (m[2] or m[6] or "").endswith("/0"):
            return None
        k = Fraction((m[2] or "1").replace(",", ".")) if m[3] else Fraction(m[6].replace(",", "."))
        k = -k if m[1] == "-" else k
        g = int(m[4] or 1) if m[3] else 0
        p[g] = p.get(g, Fraction(0)) + (k / int(m[5]) if m[5] else k)
    return p


def _scrivi(p: dict[int, Fraction]) -> str:
    fuori = ""
    for g in sorted(p, reverse=True):
        k = p[g]
        if not k:
            continue
        a = abs(k)
        numero = "" if a == 1 and g else str(a.numerator) if a.denominator == 1 else f"{a.numerator}/{a.denominator}" if not g else f"({a.numerator}/{a.denominator})"
        pezzo = numero + ("" if not g else "x" if g == 1 else "x" + str(g).translate(_SU))
        fuori += (" − " if k < 0 else " + ") + pezzo if fuori else ("−" if k < 0 else "") + pezzo
    return fuori or "0"


_DERIVATE = {"sin(x)": "cos(x)", "cos(x)": "−sin(x)", "tan(x)": "1 + tan²(x), cioè 1/cos²(x)", "e^x": "eˣ", "ln(x)": "1/x", "log(x)": "1/x, se «log» è il logaritmo naturale; in base 10 è 1/(x · ln 10)", "sqrt(x)": "1/(2√x)", "1/x": "−1/x²", "arctan(x)": "1/(1 + x²)", "arcsin(x)": "1/√(1 − x²)", "arccos(x)": "−1/√(1 − x²)", "cot(x)": "−1/sin²(x)"}
_INTEGRALI = {"sin(x)": "−cos(x) + C", "cos(x)": "sin(x) + C", "tan(x)": "−ln|cos(x)| + C", "e^x": "eˣ + C", "ln(x)": "x · ln(x) − x + C", "1/x": "ln|x| + C", "sqrt(x)": "(2/3) x√x + C", "1/(1+x^2)": "arctan(x) + C"}


def _funzione(t: str) -> str:
    t = re.sub(r"\s+", "", t.lower().replace("²", "^2").replace("ˣ", "^x"))
    t = re.sub(r"(?:sen|seno|sin)(?:di)?\(?x\)?", "sin(x)", t)
    t = re.sub(r"(?:coseno|cos)(?:di)?\(?x\)?", "cos(x)", t) if not t.startswith("arc") else t
    t = re.sub(r"(?:tangente|tan|tg)(?:di)?\(?x\)?", "tan(x)", t) if not t.startswith(("arc", "cot")) else t
    t = re.sub(r"(?:√|radicequadratadi|radicedi|radice\(|sqrt)\(?x\)?\)?", "sqrt(x)", t)
    t = re.sub(r"^arct(?:an|g)\(?x\)?$", "arctan(x)", re.sub(r"^arcs(?:in|en)\(?x\)?$", "arcsin(x)", re.sub(r"^arccos\(?x\)?$", "arccos(x)", re.sub(r"^cotg?\(?x\)?$", "cot(x)", t))))
    return re.sub(r"^ln\(?x\)?$", "ln(x)", re.sub(r"^log\(?x\)?$", "log(x)", re.sub(r"^e(?:\^|alla)\(?x\)?$", "e^x", t)))


def _analisi(t: str) -> str:
    m = re.fullmatch(rf"(?i){_PRIMA}(derivata|derivare|deriva|integrale|integra|primitiva|d/dx)(?: prima| indefinito)? ?(?:di |della funzione |del polinomio |della |di f\(x\) ?= ?|f\(x\) ?= ?|y ?= ?)*(.{{1,60}}?)(?: ?dx)?", t)
    if not m:
        return ""
    integra = m[1].lower()[0] in "ip"
    cosa = m[2].strip()
    if (p := _polinomio(cosa)) is not None and ("x" in cosa or re.fullmatch(r"[\d.,/]+", cosa)):
        if integra:
            q = {g + 1: k / (g + 1) for g, k in p.items()}
            return f"**∫ ({_scrivi(p)}) dx = {_scrivi(q)} + C**\nOgni potenza sale di uno e si divide per il nuovo esponente."
        q = {g - 1: k * g for g, k in p.items() if g}
        return f"**f'(x) = {_scrivi(q)}**\nDi f(x) = {_scrivi(p)}: ogni esponente scende davanti a moltiplicare e cala di uno."
    f = (_INTEGRALI if integra else _DERIVATE).get(_funzione(cosa))
    return f"**{f}**." if f else ""


def _frazioni(t: str) -> str:
    if (m := re.fullmatch(rf"(?i){_PRIMA}(?:semplifica(?:re|mi)?|riduci(?:mi)?|ridurre)(?: ai minimi termini)?(?: la)?(?: frazione)? (\d{{1,9}}) ?/ ?(\d{{1,9}})(?: ai minimi termini)?", t)) and int(m[2]):
        a, b = int(m[1]), int(m[2])
        g = math.gcd(a, b)
        return f"**{a // g}/{b // g}**" + (f": si dividono tutti e due per {g}." if g > 1 else ": è già ai minimi termini.") if b // g != 1 else f"**{a // g}**."
    if m := re.fullmatch(rf"(?i){_PRIMA}(\d{{1,4}}(?:[.,]\d{{1,3}})?) ?(?:%|per ?cento) (?:in|come|a|sotto forma di) frazione", t):
        f = _num(m[1]) / 100
        return f"**{f.numerator}/{f.denominator}**" + (f", cioè {m[1]}/100 semplificata." if "," not in m[1] and "." not in m[1] and f.denominator != 100 else ".")
    return ""


_QUANTI = {"un": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6}


def _scritti_diversi(t: str) -> str:
    if m := re.fullmatch(rf"(?i){_PRIMA}(?:arrotonda(?:re|mi)?|arrotondamento di) (-?\d{{1,12}}[.,]\d{{1,15}}) (?:a|alla|al|ai|agli) (?:(\d{{1,2}}|un|uno|due|tre|quattro|cinque|sei) (?:cifre? )?(?:decimal[ei]|cifre dopo la virgola|cifra dopo la virgola)|(unità|intero|numero intero|decimo|centesimo|millesimo|decimi|centesimi|millesimi))", t):
        n = (int(m[2]) if m[2].isdigit() else _QUANTI[m[2].lower()]) if m[2] else {"u": 0, "i": 0, "n": 0, "d": 1, "c": 2, "m": 3}[m[3][0].lower()]
        if n > 12:
            return ""
        x = _num(m[1])
        su = (abs(x) * 10 ** n + Fraction(1, 2)).__floor__()
        cifre = str(su).rjust(n + 1, "0")
        return f"**{'−' if x < 0 and su else ''}{cifre[:-n] + ',' + cifre[-n:] if n else cifre}**."
    if m := re.fullmatch(rf"(?i){_PRIMA}(?:notazione (?:scientifica|esponenziale) (?:di|del numero|per)|scrivi in notazione scientifica|(?:scrivi|converti|metti) (?=\S+ in notazione)) ?(-?\d[\d.]*(?:,\d+)?|0[.]\d+)(?: in notazione scientifica)?|{_PRIMA}(-?\d[\d.]*(?:,\d+)?) in notazione scientifica", t):
        x = m[1] or m[2]
        x = x if re.fullmatch(r"-?0\.\d+", x) else re.sub(r"\.(?=\d{3}(?:\D|$))", "", x) if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?", x) else x
        try:
            v = _num(x)
        except ValueError:
            return ""
        if not v or len(x) > 30:
            return ""
        e = 0
        a = abs(v)
        while a >= 10:
            a, e = a / 10, e + 1
        while a < 1:
            a, e = a * 10, e - 1
        m_ = f"{float(a):.10f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"**{'−' if v < 0 else ''}{m_} × 10{str(e).translate(_SU)}**."
    if m := re.fullmatch(rf"(?i){_PRIMA}(?:numero )?(binario|esadecimale|ottale) (?:di|del numero|per) (\d{{1,12}})|{_PRIMA}(?:scrivi|converti|trasforma|scrivere|convertire) (\d{{1,12}}) in (binario|esadecimale|ottale)", t):
        base, n = (m[1] or m[4]).lower(), int(m[2] or m[3])
        return f"{n} in {base} è **{format(n, {'binario': 'b', 'esadecimale': 'X', 'ottale': 'o'}[base])}**."
    return ""


def _divisori(t: str) -> str:
    if (m := re.fullmatch(rf"(?i){_PRIMA}(?:tutti )?(?:i |gli )?divisori (?:di|del numero|del) (\d{{1,7}})|{_PRIMA}(?:per )?(?:quali|che) numeri (?:è divisibile|si divide|dividono) (?:il )?(\d{{1,7}})|{_PRIMA}quali sono (?:tutti )?i divisori (?:di|del) (\d{{1,7}})", t)):
        n = int(m[1] or m[2] or m[3])
        if not n:
            return ""
        d = sorted({x for i in range(1, math.isqrt(n) + 1) if n % i == 0 for x in (i, n // i)})
        return f"Sono **{len(d)}**: {', '.join(map(str, d))}." + (" È un numero primo." if len(d) == 2 else "")
    if (m := re.fullmatch(rf"(?i)(?:jack,? )?(?:il numero |il )?(?:è )?(?:divisibile )?(?:il numero |il )?(\d{{1,15}}) (?:è )?(?:divisibile )?per (\d{{1,6}})", t)) and "divisibile" in t.lower() and int(m[2]):
        n, k = int(m[1]), int(m[2])
        r = n % k
        perche = ""
        somma = sum(map(int, m[1]))
        if k in (3, 9):
            perche = f" La somma delle cifre è {somma}, che {'' if somma % k == 0 else 'non '}si divide per {k}."
        return (f"**Sì**: {n} : {k} = {n // k}." if not r else f"**No**: {n} : {k} fa {n // k} con resto {r}.") + perche
    return ""


_PARTI = {"la metà": Fraction(1, 2), "un terzo": Fraction(1, 3), "due terzi": Fraction(2, 3), "un quarto": Fraction(1, 4), "tre quarti": Fraction(3, 4), "un quinto": Fraction(1, 5), "due quinti": Fraction(2, 5), "tre quinti": Fraction(3, 5), "quattro quinti": Fraction(4, 5),
          "un sesto": Fraction(1, 6), "cinque sesti": Fraction(5, 6), "un ottavo": Fraction(1, 8), "tre ottavi": Fraction(3, 8), "un decimo": Fraction(1, 10), "il doppio": Fraction(2), "il triplo": Fraction(3), "un mezzo": Fraction(1, 2)}
_P = "|".join(_PARTI)
_COSE = {"chilo": ("g", 1000), "chilogrammo": ("g", 1000), "litro": ("ml", 1000), "ora": ("minuti", 60), "metro": ("cm", 100), "etto": ("g", 100)}
_ANNI = range(1900, 2200)


def _it(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{float(f):.4f}".rstrip("0").rstrip(".").replace(".", ",")


def _parti_e_primi(t: str) -> str:
    """La meta' di tre quarti, un quarto di un chilo e mezzo, 91 e' primo?, quante volte 0,25 sta in 10, quanti venerdi' 13 nel 2027."""
    b = t.lower()
    quanto = r"(?:quanto (?:è|fa|sono) )?"
    if m := re.fullmatch(rf"{quanto}({_P}) (?:di|dei|del) (?:({_P})|(\d{{1,4}}) ?/ ?(\d{{1,4}}))", b):
        di = _PARTI[m[2]] if m[2] else Fraction(int(m[3]), int(m[4]))
        f = _PARTI[m[1]] * di
        return f"**{f.numerator}/{f.denominator}**, cioè {'circa ' if f * 10000 % 1 else ''}{_it(f)}." if f.denominator != 1 else f"**{f.numerator}**."
    if m := re.fullmatch(rf"{quanto}({_P}) di (?:(un|uno|una|1|due|2|tre|3) )?(chil|litr|or|metr|ett|chilogramm)([oia])(?: e (mezzo|mezza|un quarto|tre quarti))?", b):
        cosa = m[3] + ("a" if m[3] == "or" else "o")
        n = {"un": 1, "uno": 1, "una": 1, "1": 1, "due": 2, "2": 2, "tre": 3, "3": 3}.get(m[2] or "un")
        v = _PARTI[m[1]] * (n + {"mezzo": Fraction(1, 2), "mezza": Fraction(1, 2), "un quarto": Fraction(1, 4), "tre quarti": Fraction(3, 4)}.get(m[5], 0)) * _COSE[cosa][1]
        return f"**{'circa ' if v.denominator != 1 else ''}{round(float(v), 1):g} {_COSE[cosa][0]}**.".replace("e+", "") if v < 100000 else ""
    if m := re.fullmatch(r"(?:il )?(?:numero )?(\d{1,12}) (?:è )?(?:un )?(?:numero )?primo|(?:è )?(?:un )?(?:numero )?primo (?:il )?(\d{1,12})|è primo (?:il numero )?(\d{1,12})", b):
        n = int(m[1] or m[2] or m[3])
        if n < 2:
            return f"**No**: {n} non è un numero primo; il più piccolo è 2."
        d = next((i for i in range(2, math.isqrt(n) + 1) if n % i == 0), 0)
        return f"**No**: {n} = {d} × {n // d}." if d else f"**Sì**, {n} è un numero primo: si divide solo per 1 e per se stesso."
    if m := re.fullmatch(r"quante volte (?:ci )?(?:sta|entra|c'è)(?: lo| il)? (\d+(?:[.,]\d+)?) (?:in|nel|nello|dentro) (\d+(?:[.,]\d+)?)", b):
        a, c = _num(m[1]), _num(m[2])
        if not a:
            return ""
        v = c / a
        return f"**{_it(v)} volte**." if v.denominator == 1 else f"**{int(v)} volte** intere (il risultato esatto è {'circa ' if v * 10000 % 1 else ''}{_it(v)})."
    if m := re.fullmatch(r"(?:quanti|quali|quando sono i) venerdì (13|17)(?: ci sono| cadono| sono)? (?:nel|del) (\d{4})", b):
        g, anno = int(m[1]), int(m[2])
        if anno not in _ANNI:
            return ""
        mesi = [n for k, n in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1) if date(anno, k, g).weekday() == 4]
        return f"Nel {anno} {'ce n’è **uno**' if len(mesi) == 1 else f'ce ne sono **{len(mesi)}**'}: {', '.join(f'{g} {x}' for x in mesi)}.".replace("’", "'") if mesi else f"Nel {anno} **nessuno**."
    if m := re.fullmatch(r"quanti cubetti (?:da|di) (\d{1,3}) ?(?:cm|centimetri)?(?: ci stanno| stanno| entrano)? in un cubo (?:da|di) (\d{1,4}) ?(?:cm|centimetri)?", b):
        a, c = int(m[1]), int(m[2])
        return f"**{(c // a) ** 3}**: ce ne stanno {c // a} per lato, e {c // a} × {c // a} × {c // a} = {(c // a) ** 3}." if a and c >= a else ""
    return ""


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 5 <= len(testo) <= 140 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").replace("–", "-").split()).strip().rstrip("?!").rstrip()
    t = t[:-1].rstrip() if t.endswith(".") else t
    try:
        return proporzione(t) or _analisi(t) or _frazioni(t) or _scritti_diversi(t) or _divisori(t) or _parti_e_primi(t)
    except (ValueError, ZeroDivisionError, OverflowError):
        return ""
