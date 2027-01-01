"""«Trova l'errore: 3/4 + 1/2 = 4/6» e «una casa da 180.000 con il 20% di anticipo, quanto mi serve subito?» (1/1/2027).

Un'AI scriveva «MCD di 4 e 2 = 4», e per le spese della casa dava un totale piu' basso della somma delle sue voci."""
from __future__ import annotations

import math
import re
from fractions import Fraction

from .conti_detti import _N, _num, scritto

_FRAZIONI = re.compile(r"(?<![\d/,.])(\d{1,3})/(\d{1,3}) ?([+\-−–]) ?(\d{1,3})/(\d{1,3}) ?= ?(\d{1,4})(?:/(\d{1,4}))?(?![\d/,])")
_CHIEDE = re.compile(r"\b(?:errore|sbagliat[oaie]|sbaglio|giust[oaie]|corrett[oaie]|corregg\w+|vero|verific\w+|controll\w+|esatt[oaie])\b")


def _frazioni(t: str) -> list[str]:
    trovate = list(_FRAZIONI.finditer(t))
    if len(trovate) != 1 or not _CHIEDE.search(t):
        return []
    a, b, segno, c, d, su, giu = trovate[0].groups()
    a, b, c, d = int(a), int(b), int(c), int(d)
    if not (b and d) or giu and not int(giu):
        return []
    piu = segno == "+"
    vero, detto = Fraction(a, b) + Fraction(c if piu else -c, d), Fraction(int(su), int(giu or 1))
    m = math.lcm(b, d)
    segno = "+" if piu else "−"
    passi = (f"il minimo comune multiplo di {b} e {d} è {m}: {a * m // b}/{m} {segno} {c * m // d}/{m} = {a * m // b + (c if piu else -c) * m // d}/{m}" if b != d else f"stesso denominatore: {a}/{b} {segno} {c}/{d} = {a + (c if piu else -c)}/{b}")
    if vero == detto:
        return [f"è giusto: {passi}"]
    intero = f", cioè {vero.numerator // vero.denominator} e {vero.numerator % vero.denominator}/{vero.denominator}" if vero > 1 and vero.denominator > 1 else ""
    perche = "; l'errore è aver sommato sopra con sopra e sotto con sotto" if piu and giu and int(su) == a + c and int(giu) == b + d else ""
    return [f"{su}{'/' + giu if giu else ''} è sbagliato{perche}; {passi}{f' = {vero}' if vero.denominator != m else ''}{intero}"]


_CASA = re.compile(r"\b(?:casa|appartamento|immobile|bilocale|trilocale|villetta)\b")


def _casa(t: str) -> list[str]:
    """Il mutuo, l'anticipo e le spese attorno: il prezzo e la percentuale devono essere gli unici numeri."""
    if not _CASA.search(t) or not re.search(r"\b(?:anticip\w+|acconto|di tasca)\b", t) or not re.search(r"\b(?:quant\w+|serv\w+)\b", t) or re.search(r"\b(?:affitt\w+|rata|rate|tasso|interess\w+|metto da parte|risparmi\w*)\b", t):
        return []
    quota = re.findall(rf"{_N} ?%", t)
    numeri = re.findall(_N, t)
    if len(quota) != 1 or len(numeri) != 2:
        return []
    prezzo, q = next((_num(n) for n in numeri if n != quota[0]), 0), _num(quota[0])
    if not 30_000 <= prezzo <= 2_000_000 or not 5 <= q <= 60:
        return []
    anticipo = prezzo * q / 100

    def mila(v):
        return scritto(round(v / 100) * 100)
    agenzia, notaio, tasse, banca = (prezzo * 0.03 * 1.22, prezzo * 0.04 * 1.22), (2500, 6000), (1000, max(1000, prezzo * 0.012)), (500, 1500)
    poco, tanto = (sum(x[i] for x in (agenzia, notaio, tasse, banca)) for i in (0, 1))
    return [f"anticipo {scritto(q)}% di {scritto(prezzo)} = {scritto(anticipo)} €; alla banca {scritto(prezzo - anticipo)} €; poi ci sono le spese, a stima: agenzia 3-4% più IVA {mila(agenzia[0])}-{mila(agenzia[1])} €, "
            f"notaio per i due atti {scritto(notaio[0])}-{scritto(notaio[1])} €, tasse se è prima casa da un privato circa {scritto(tasse[0])}-{mila(tasse[1])} €, perizia e pratica della banca {banca[0]}-{scritto(banca[1])} €: in tutto {mila(poco)}-{mila(tanto)} €; "
            f"quindi subito servono circa {scritto(round((anticipo + poco) / 1000) * 1000)}-{scritto(round((anticipo + tanto) / 1000) * 1000)} €, meno se non c'è l'agenzia"]


def fatti(t: str) -> list[str]:
    return _frazioni(t) or _casa(t)
