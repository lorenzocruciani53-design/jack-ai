"""I conti scritti nelle risposte, rifatti da un programma (23/12/2026).

Le AI fanno i passaggi giusti e poi sbagliano l'ultima cifra («82 ÷ (1,75 × 1,75) = 26,7», ed e' 26,8) o proprio il risultato. Qui si
rileggono le uguaglianze scritte in cifre e si rifanno. Nessuna AI: un paio di millesimi.

- sbagliati(testo): le uguaglianze che non tornano, col risultato vero;
- arrotonda_bene(testo): mette a posto da se' quelle sbagliate solo nell'ultima cifra, anche dove il numero e' ripetuto dopo.

Quello che non si capisce con certezza (percentuali sommate, unita' diverse, frazioni di ore) si lascia stare."""
from __future__ import annotations

import ast
import math
import operator
import re
from typing import NamedTuple

# I «+» in fondo e «(?>» non tornano indietro: senza, una fila lunga di numeri senza «=» teneva fermo tutto (test_testi_ostili.py).
_NUM = r"(?>\d{1,3}(?:[.\u202f\u00a0 ]\d{3})++(?!\d)(?:,\d++)?|\d++(?:[.,]\d++)?)"
_UNITA = (r"(?:\s?(?:€|euro\b|kg\b|gr?\b|mg\b|m?l\b|litr[oi]\b|km\b|cm\b|m²|m2\b|mq\b|m\b|or[ae]\b|h\b|minut[oi]\b|min\b|giorn[oi]\b|settiman[ae]\b|mes[ei]\b|"
          r"ann[oi]\b|person[ae]\b|pezz[oi]\b|rat[ae]\b|volt[ae]\b|kcal\b|kwh\b|watt\b|w\b)(?:/[^\W\d]\w*+)?)?+")
_SPAZI = r"[^\S\n]{0,4}+"
_VALORE = rf"\({{0,4}}+{_SPAZI}{_NUM}{_UNITA}{_SPAZI}\){{0,4}}+"
_UGUALE = re.compile(rf"(?<![\w.,=€%])(?P<conto>[-−–]?[^\S\n]?{_VALORE}(?:{_SPAZI}(?:[+\-−–×x*·÷/]|(?<=[\d\s)]):){_SPAZI}{_VALORE}){{1,30}}+){_SPAZI}(?P<segno>=|≈|→)"
                     rf"{_SPAZI}\*{{0,3}}+{_SPAZI}€?{_SPAZI}(?P<risultato>[-−–]?{_NUM})(?![^\S\n]*(?:[+\-−–×x·÷:(]|\*(?!\*))|/\d|\s?%|[\d.,]*\d)", re.I)
# «x + 3 + 4 = 10», «√9 + 3 = 6», «il 10% di 50 + 3 = 8»: il conto comincia prima, e rifatto da li' in poi verrebbe diverso.
_COMINCIA_PRIMA = re.compile(r"(?:[+\-−–×*·÷/^√]|\b(?:log|ln|sin|sen|cos|tan)|\bradice(?: quadrata| cubica)?(?: di)?|(?:%|\bper ?cento|\bmet[aà]|\bdoppio|\btriplo|\b(?:terz|quart|quint|decim)[oi]) (?:di|del))$", re.I)
_OPERATORI = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


class Sbagliato(NamedTuple):
    conto: str        # come l'ha scritto l'AI
    detto: str        # il risultato che ha scritto
    giusto: str       # quello vero, scritto con le stesse cifre
    poco: bool        # solo l'ultima cifra (un arrotondamento fatto male)
    dove: tuple[int, int]


def numero(t: str) -> float:
    """«1.250,50» -> 1250.5; «0.125» e «3.5» restano decimali, «1.250» in italiano e' milleduecentocinquanta."""
    t = re.sub(r"[\u202f\u00a0 ]", "", t.replace("−", "-").replace("–", "-"))
    if "," in t:
        return float(t.replace(".", "").replace(",", "."))
    return float(t.replace(".", "")) if re.fullmatch(r"-?[1-9]\d{0,2}(?:\.\d{3})+", t) else float(t)


def _valuta(nodo) -> float:
    if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPERATORI:
        return _OPERATORI[type(nodo.op)](_valuta(nodo.left), _valuta(nodo.right))
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
        return -_valuta(nodo.operand)
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
        return float(nodo.value)
    raise ValueError("non e' un conto")


def _rifai(conto: str) -> float:
    pulito = re.sub(rf"(?P<n>{_NUM}){_UNITA}", lambda m: repr(numero(m.group("n"))), conto, flags=re.I)
    for da, a in (("−", "-"), ("–", "-"), ("×", "*"), ("x", "*"), ("X", "*"), ("·", "*"), ("÷", "/"), (":", "/")):
        pulito = pulito.replace(da, a)
    return _valuta(ast.parse(pulito.strip(), mode="eval").body)


def _scritto(valore: float, come: str) -> str:
    """Il numero con gli stessi decimali e lo stesso modo di separare le migliaia di «come»."""
    nudo = re.sub(r"[-−–]", "", come)
    decimali = len(nudo.rsplit(",", 1)[1]) if "," in nudo else 0 if numero(nudo) == int(numero(nudo)) and "." not in nudo else (
        0 if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+", nudo) else len(nudo.rsplit(".", 1)[1]) if "." in nudo else 0)
    punto = "." in nudo and "," not in nudo and decimali > 0  # 3.5 scritto all'inglese
    arrotondato = math.floor(abs(valore) * 10 ** decimali + 0.5 + 1e-9) / 10 ** decimali
    t = f"{arrotondato:,.{decimali}f}"
    t = t.replace(",", "") if punto else t.replace(",", "§").replace(".", ",").replace("§", "." if re.search(r"\d\.\d{3}", nudo) else "")
    return ("-" if valore < 0 else "") + t


def _decimali(t: str) -> int:
    s = _scritto(0.0, t)
    return len(re.split(r"[.,]", s)[1]) if re.search(r"[.,]", s) else 0


def sbagliati(testo: str) -> list[Sbagliato]:
    fuori = []
    for m in _UGUALE.finditer(testo or ""):
        conto, detto = m.group("conto"), m.group("risultato")
        prima = testo[testo.rfind("\n", 0, m.start()) + 1:m.start()].rstrip(" \u00a0\u202f(")
        prima = prima.removesuffix("**").rstrip()  # il grassetto che si apre
        if re.match(r"[-−–]\s", conto):
            if prima:
                continue  # «a - 3 + 4 = 10»
            conto = conto[1:]  # il trattino di un elenco, non un meno
        if _COMINCIA_PRIMA.search(prima[-30:]):
            continue
        if conto.count("(") != conto.count(")") or re.fullmatch(r"\s*\d+\s*[-−–/:]\s*\d+\s*", conto) and m.group("segno") == "→":
            continue  # «12-15 → 3»: un intervallo o un'ora, non un conto
        try:
            vero, scritto = _rifai(conto), numero(detto)
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
            continue
        passo = 10.0 ** -_decimali(detto)
        if abs(vero - scritto) <= 0.5 * passo + 1e-6 * max(1.0, abs(vero)):
            continue
        if m.group("segno") != "=" and abs(vero - scritto) <= max(passo, 0.02 * abs(vero)):
            continue  # «≈ 9 litri»: e' un circa, e va bene
        giusto = _scritto(vero, detto)
        fuori.append(Sbagliato(conto.strip(), detto, giusto, abs(numero(giusto) - scritto) <= passo * 1.0001, m.span("risultato")))
    return fuori


def arrotonda_bene(testo: str) -> str:
    """Le ultime cifre sbagliate messe a posto, anche dove lo stesso numero e' ripetuto dopo («**26,7**»)."""
    for s in sbagliati(testo):
        if s.poco and s.detto in testo and re.search(r"[.,]\d", s.detto):
            inizio = next((x.dove[0] for x in sbagliati(testo) if x.conto == s.conto and x.detto == s.detto), None)
            if inizio is not None:
                testo = testo[:inizio] + re.sub(rf"(?<![\d.,]){re.escape(s.detto)}(?![\d]|[.,]\d)", s.giusto, testo[inizio:])
    return testo
