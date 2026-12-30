"""I conti scritti nelle risposte, rifatti da un programma (23/12/2026).

Le AI fanno i passaggi giusti e poi sbagliano l'ultima cifra («82 ÷ (1,75 × 1,75) = 26,7», ed e' 26,8) o proprio il risultato. Qui si
rileggono le uguaglianze scritte in cifre e si rifanno. Nessuna AI: un paio di millesimi.

- sbagliati(testo): le uguaglianze che non tornano, col risultato vero;
- arrotonda_bene(testo, chiesto): mette a posto da se' quelle sbagliate solo nell'ultima cifra, anche dove il numero e' ripetuto dopo, e il risultato scritto
  davanti a un conto tra parentesi quando quello giusto c'e' gia' da un'altra parte.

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
_UGUALE = re.compile(rf"(?<![\w.,=€%])(?P<conto>[-−–]?[^\S\n]?{_VALORE}(?:{_SPAZI}(?:[+\-−–×x*·÷/]|(?<=\s):|(?<=[\d)]):(?=\S)){_SPAZI}{_VALORE}){{1,30}}+){_SPAZI}(?P<segno>=|≈|→)"
                     rf"{_SPAZI}\*{{0,3}}+{_SPAZI}€?{_SPAZI}(?P<risultato>[-−–]?{_NUM})(?![^\S\n]*(?:[+\-−–×x·÷:(]|\*(?!\*))|/\d|\s?%|[\d.,]*\d)", re.I)
# «Mercato: 113,30 euro (caffe' 75 x 0,50 + cioccolata 14 x 0,70 + …)», «caffe' 75 x 0,50 + … = 113,30» (26/12/2026): fra i numeri ci sono i nomi delle voci. Si rifa' solo se ogni addendo e' fatto cosi': un nome,
# e un numero per un altro («caffe' 75 x 0,50», «75 caffe' x 0,50»).
_EURO = r"(?:[^\S\n]?(?:€|euro\b|eur\b)(?:/[^\W\d_]{1,12}+)?+)?+"
_NOME = r"(?:(?!x\b)[^\W\d_](?:[^\W\d_]|['’-]){0,23}+:?+[^\S\n]{1,2}+){1,3}+"
_PER = r"[^\S\n]{0,2}+[x×*·][^\S\n]{0,2}+€?[^\S\n]{0,2}+"
_VOCE = rf"(?:{_NOME}(?:{_NUM}{_EURO}{_PER}{_NUM}{_EURO}|\({_NUM}{_EURO}{_PER}{_NUM}{_EURO}\))|{_NUM}[^\S\n]{{1,2}}+{_NOME}[x×*·][^\S\n]{{0,2}}+€?[^\S\n]{{0,2}}+{_NUM}{_EURO})"
_VOCI = rf"(?P<conto>{_VOCE}(?:[^\S\n]{{0,2}}+\+[^\S\n]{{0,2}}+{_VOCE}){{1,30}}+)"
_VOCI_UGUALE = re.compile(rf"(?<![\w.,=€%/'’-]){_VOCI}{_SPAZI}(?P<segno>=|≈|→){_SPAZI}\*{{0,3}}+{_SPAZI}€?{_SPAZI}(?P<risultato>{_NUM})(?![^\S\n]*(?:[+\-−–×x·÷:(]|\*(?!\*))|/\d|\s?%|[\d.,]*\d)", re.I)
_VOCI_DIETRO = re.compile(rf"(?<![\w.,/])(?P<risultato>{_NUM}){_EURO}\*{{0,3}}+[^\S\n]?\*{{0,3}}+\({_VOCI}[^\S\n]{{0,2}}+\)", re.I)
# Un nome che cambia il conto: «meno 3 x 2», «30 minuti x 12», «2 dozzine x 0,40».
_NON_E_UNA_VOCE = re.compile(r"\b(?:meno|scont\w*|iva|tass[ae]|circa|quasi|met[aà]|mezz\w*|doppi\w*|tripl\w*|terz\w*|quart\w*|percento|cento|mila|mille|milion\w*|minut\w*|second[oi]|gramm\w*|ett[oi]|centilitr\w*|millilitr\w*|centimetr\w*|centesim\w*|dozzin\w*|pai[oa]|"
                             r"less|minus|half|double|about|seconds?|grams?|cents?|dozens?|pairs?|vat|tax|weniger|halb\w*|dutzend|moins|menos)\b", re.I)
# Davanti a un numero che non e' il risultato di quella parentesi: «ne hai trovati 113,30 (caffe' 75 x 0,50 + …)», «circa 100 (…)», «mancano 10 euro (…)». E una frase lunga che non parla di un totale.
_ALTRO_NUMERO = re.compile(r"\b(?:trovat|incassat|raccolt|vendut|guadagn|dichiarat|registrat|anticip|accont|pagat|versat|contat|contant|ricevut|manca|avanz|differen|rest[oa]\b|scont|arrotond|tond[oi]\b|forfait|in (?:più|piu'|meno)\b|invece|foglio\b|cassa\b|"
                           r"saldo\b|scritt|segnat|(?:c|n|v)'(?:è|e'|era|erano|ha|hai)\b|ci (?:sono|erano)|ne (?:hai|ha|hanno|avevi)\b|circa|quasi|quota|minimo|massimo|found|paid|missing|short|counted|collected|round|there (?:is|are|was|were)\b|about|around|instead|"
                           r"gefunden|bezahlt|fehl|etwa|trouv|payé|manqu|environ|arrondi|encontr|falta|redonde)|[≈~<>]", re.I)
_E_IL_TOTALE = re.compile(r"\b(?:total\w*|tutto|fa|fanno|viene|vengono|cost\w+|spes[ae]|spend\w+|dov\w+|dev\w+|import\w*|prezz\w+|come|comes|should|expected|gesamt|insgesamt|kostet|macht|machen|coûte\w*|cuesta\w*)\b", re.I)
# «x + 3 + 4 = 10», «√9 + 3 = 6», «il 10% di 50 + 3 = 8», «caffe' 75 x 0,50 + te' 2 x 1 + 5 = 44,50»: il conto comincia prima, e rifatto da li' in poi verrebbe diverso.
_COMINCIA_PRIMA = re.compile(r"(?:[+\-−–×*·÷/^√]|(?<!\w)x|[+×·÷][^\S\n]{0,2}(?:[^\W\d_](?:[^\W\d_]|['’-]){0,23}[^\S\n]{0,2}){1,3}|\b(?:log|ln|sin|sen|cos|tan)|\bradice(?: quadrata| cubica)?(?: di)?|(?:%|\bper ?cento|\bmet[aà]|\bdoppio|\btriplo|\b(?:terz|quart|quint|decim)[oi]) (?:di|del))$", re.I)
_OPERATORI = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


class Sbagliato(NamedTuple):
    conto: str        # come l'ha scritto l'AI
    detto: str        # il risultato che ha scritto
    giusto: str       # quello vero, scritto con le stesse cifre
    poco: bool        # solo l'ultima cifra (un arrotondamento fatto male)
    dove: tuple[int, int]
    voci: bool = False   # fra i numeri ci sono i nomi delle voci: puo' essere sbagliato il totale, o quello che c'e' nel conto


def numero(t: str) -> float:
    """«1.250,50» -> 1250.5; «0.125» e «3.5» restano decimali, «1.250» in italiano e' milleduecentocinquanta. All'inglese «12,500,000» e «1,299.00»: ValueError, e la chat intera cadeva (30/12/2026)."""
    t = re.sub(r"[\u202f\u00a0 ]", "", t.replace("−", "-").replace("–", "-"))
    if re.fullmatch(r"-?\d{1,3}(?:(?:,\d{3}){2,}(?:\.\d+)?|,\d{3}\.\d+)", t):
        return float(t.replace(",", ""))
    try:
        if "," in t:
            return float(t.replace(".", "").replace(",", "."))
        return float(t.replace(".", "")) if re.fullmatch(r"-?[1-9]\d{0,2}(?:\.\d{3})+", t) else float(t)
    except ValueError:
        if re.fullmatch(r"-?\d[\d.,]*", t):   # «20.12.2026», «1.2.3»: non e' una cifra di niente, e non deve fermare la risposta
            return float(re.sub(r"[.,]", "", t))
        raise


def _valuta(nodo) -> float:
    if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPERATORI:
        return _OPERATORI[type(nodo.op)](_valuta(nodo.left), _valuta(nodo.right))
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
        return -_valuta(nodo.operand)
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
        return float(nodo.value)
    raise ValueError   # non e' un conto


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


def _con_le_voci(testo: str) -> tuple[list[Sbagliato], list[tuple[int, int]]]:
    """I conti coi nomi delle voci: (quelli che non tornano, dove sono scritti tutti quelli col risultato in fondo)."""
    fuori, posti = [], []
    if "+" not in testo or not re.search(r"\d[^\S\n]?(?:€[^\S\n]?|euro )?[x×*·]|[^\W\d_] [x×*·][^\S\n]?€?[^\S\n]?\d", testo, re.I):
        return [], []
    for m in (*_VOCI_UGUALE.finditer(testo), *_VOCI_DIETRO.finditer(testo)):
        conto, detto, dietro = m["conto"], m["risultato"], m.re is _VOCI_DIETRO
        prima = testo[testo.rfind("\n", 0, m.start()) + 1:m.start()].rstrip(" \u00a0\u202f(")
        if not dietro:
            posti.append(m.span())
        frase = re.split(r"[.;:!?]\s|,\s", prima)[-1]
        if _NON_E_UNA_VOCE.search(re.sub(r"\d", " ", conto)) or not dietro and _COMINCIA_PRIMA.search(prima.removesuffix("**").rstrip()[-30:]) or dietro and (
                _ALTRO_NUMERO.search(frase[-80:]) or len(re.findall(r"[^\W\d_]{2,}", frase[-200:])) > 4 and not _E_IL_TOTALE.search(frase[-80:]) or re.match(r"[^\n.;]{0,20}\b(?:arrotond|tond[oi]|scont|circa|round|forfait)", testo[m.end():m.end() + 40], re.I)):
            continue
        try:
            numeri, scritto = [numero(x[0]) for x in re.finditer(_NUM, conto)], numero(detto)
        except ValueError:
            continue
        vero, passo = sum(a * b for a, b in zip(numeri[::2], numeri[1::2])), 10.0 ** -_decimali(detto)
        lontano, un_pelo = abs(vero - scritto), 1e-6 * max(1.0, abs(vero))
        # «104 euro (…)» di 103,30: arrotondato in su, e puo' averlo fatto apposta
        if len(numeri) % 2 or not vero or not scritto or lontano <= 0.5 * passo + un_pelo or dietro and lontano < passo - un_pelo or not dietro and m["segno"] != "=" and lontano <= max(passo, 0.02 * vero):
            continue
        volte = max(vero, scritto) / min(vero, scritto)
        if volte > 1.6 if dietro else volte > 1.9 and abs(volte - round(volte)) < 0.01:   # troppo lontano da quella parentesi: e' un altro numero. Il doppio esatto: «per due giorni», «a testa»
            continue
        giusto = _scritto(vero, detto)
        fuori.append(Sbagliato(conto.strip(), detto, giusto, abs(numero(giusto) - vero) > un_pelo and abs(numero(giusto) - scritto) <= passo * 1.0001, m.span("risultato"), True))
    return fuori, posti


def sbagliati(testo: str) -> list[Sbagliato]:
    fuori, posti = _con_le_voci(testo or "")
    for m in _UGUALE.finditer(testo or ""):
        if any(a <= m.start("risultato") < b for a, b in posti):
            continue   # l'ultimo pezzo di «caffe' 75 x 0,50 + merendine 25 x 1,20 = 67,50»: da solo non torna, e non deve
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
    return sorted(fuori, key=lambda s: s.dove)


_CODICE = re.compile(r"```.*?(?:```|\Z)", re.S)
_NUMERO = re.compile(rf"(?<![\w.,]){_NUM}")


def _correggi(testo: str, chiesto: str) -> str:
    """Un passaggio di arrotonda_bene."""
    codice = [m.span() for m in _CODICE.finditer(testo)]
    dove: dict[float, int] = {}   # ogni numero della risposta, dov'e' la prima volta
    for m in _NUMERO.finditer(testo):
        dove.setdefault(numero(m[0]), m.start())
    suoi = {numero(m[0]) for m in _NUMERO.finditer((chiesto or "")[:20000])}
    da_fare = []
    for s in sbagliati(testo):
        inizio, detto = s.dove[0], abs(numero(s.detto))
        if (s.poco and re.search(r"[.,]\d", s.detto) and detto not in suoi and dove.get(detto, inizio) >= inizio - 1
                and abs(numero(s.giusto)) not in dove and not any(a <= inizio < b for a, b in codice)):
            da_fare.append(s)
    for s in reversed(da_fare):
        a, b = s.dove
        dopo = testo[b:]
        if len(da_fare) <= 10:   # «IMC = 26,7. Il tuo **26,7** vuol dire…»
            dopo = re.sub(rf"(?<![\w.,]){re.escape(s.detto)}(?![\d]|[.,]\d)", s.giusto, dopo)
        testo = testo[:a] + s.giusto + dopo
    return testo


# «Usa circa 560 ml (400 ml × 1,75)» e tre righe sopra, giusto, «400 g × (7 ÷ 4) = 700 g» (24/12/2026): il numero davanti alla parentesi e' il suo risultato solo se
# una parte sola del conto e' nella stessa unita' («20 piastrelle (30 × 60 cm)» non lo e'), e si cambia solo se quello giusto e' gia' scritto altrove.
_PARTE = rf"{_NUM}{_UNITA}"
_TRA_PARENTESI = re.compile(rf"(?<![\w.,/])(?P<detto>{_NUM})(?P<unita>{_UNITA})(?P<mezzo>[^\S\n]?\*{{0,2}}[^\S\n])\((?P<conto>{_PARTE}(?:{_SPAZI}[×x*·÷/]{_SPAZI}{_PARTE}){{1,4}})\)", re.I)


def _unita(pezzo: str) -> str:
    return re.sub(rf"^{_NUM}\s?", "", pezzo.strip()).lower()


def _prima_della_parentesi(testo: str) -> str:
    def rifai(m: re.Match) -> str:
        parti = [_unita(p) for p in re.split(r"[×x*·÷/]", m["conto"], flags=re.I)]
        sua = _unita(m["detto"] + m["unita"])
        try:
            vero, detto = _rifai(m["conto"]), numero(m["detto"])
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
            return m[0]
        giusto = _scritto(vero, m["detto"])
        altrove = {numero(x[0]) for x in _NUMERO.finditer(testo[:m.start()] + " " + testo[m.end():])}
        if not sua or parti.count(sua) != 1 or any(p and p != sua for p in parti) or abs(vero - detto) <= 0.02 * abs(vero) + 0.5 or numero(giusto) not in altrove:
            return m[0]
        return giusto + m["unita"] + m["mezzo"] + "(" + m["conto"] + ")"
    return _TRA_PARENTESI.sub(rifai, testo)


def arrotonda_bene(testo: str, chiesto: str = "") -> str:
    """Le ultime cifre sbagliate messe a posto, anche dove lo stesso numero e' ripetuto dopo («**26,7**»). Un numero che c'era gia' prima, o nella domanda,
    non e' il risultato di quel conto: in «100,00 € in tre: 33,33 × 3 = 100,00 €» si lascia. Cosi' come quando il numero giusto e' scritto li' accanto («33,34 €
    per il primo, 33,33 € per gli altri»): e' voluto."""
    prima = nuovo = _prima_della_parentesi(testo or "") if "(" in (testo or "") else testo or ""
    if "=" not in prima and "≈" not in prima and "→" not in prima:
        return prima
    for _ in range(3):   # cambiato lo sconto, cambia anche il totale che lo usa
        ancora = _correggi(nuovo, chiesto)
        if ancora == nuovo:
            break
        nuovo = ancora
    return nuovo if nuovo == prima or len(sbagliati(nuovo)) < max(1, len(sbagliati(prima))) else prima
