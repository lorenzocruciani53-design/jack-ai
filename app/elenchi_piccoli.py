"""Elenchi, sequenze e lettere che un'AI a mente sbaglia: «somma 12,50 8,30 e 45», «quante vocali in…», «il più grande tra 0,9 e 0,11», «SOS in codice Morse»,
«i primi 10 numeri primi», «fammi lo spelling di Rossi» (1/1/2027). Come conti_piccoli.py: solo se la richiesta e' tutta qui; "" se non e' sua."""
from __future__ import annotations

import re
import unicodedata
from datetime import date

from .conti_detti import scritto

_MORSE = dict(zip("abcdefghijklmnopqrstuvwxyz0123456789", (".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. "
                                                           "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.").split()))
_CITTA = dict(zip("abcdefghijklmnopqrstuvwxyz", "Ancona Bologna Como Domodossola Empoli Firenze Genova Hotel Imola Jolly Kappa Livorno Milano Napoli Otranto Palermo Quarto Roma Savona Torino Udine Venezia Whisky Xilofono York Zara".split()))
_NATO = dict(zip("abcdefghijklmnopqrstuvwxyz", "Alfa Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar Papa Quebec Romeo Sierra Tango Uniform Victor Whiskey X-ray Yankee Zulu".split()))
_CIFRA = r"(?:\d{1,3}(?:\.\d{3})+|\d{1,9})(?:,\d{1,4}|\.\d{1,2})?"
_SCRIVI = r"(?:scrivi(?:mi)?|fammi|dammi|elenca(?:mi)?|dimmi|conta|genera|voglio|mostrami) (?:l'elenco (?:di|dei|delle|degli) |la lista (?:di|dei|delle|degli) )?"


def _num(x: str) -> float:
    return float(x.replace(".", "").replace(",", ".") if "," in x or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) else x)


def _senza_accenti(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).lower()


def _serie(t: str) -> str:
    come = r"(?:,? (?:separat[ie] da (?:una )?(virgol[ae]|spazi|spazio|trattini)|in (?:fila|colonna|ordine)|uno per riga))?"
    if m := re.fullmatch(rf"(?i)(?:{_SCRIVI})?(?:tutti )?(?:i )?(?:(numeri pari|numeri dispari|numeri primi|multipli di (\d{{1,4}})|numeri)) (?:da|dal|fra|tra) (\d{{1,5}}) (?:a|al|e) (\d{{1,5}}){come}", t):
        a, b, chi = int(m[3]), int(m[4]), m[1].lower()
        if chi.startswith("multipli") and not int(m[2]):
            return ""
        passa = {"numeri pari": lambda n: n % 2 == 0, "numeri dispari": lambda n: n % 2, "numeri primi": _primo}.get(chi, (lambda n: n % int(m[2]) == 0) if m[2] else lambda n: True)
        if abs(a - b) > 20000:
            return ""
        quelli = [n for n in (range(a, b + 1) if a <= b else range(a, b - 1, -1)) if passa(n)]
        riga = bool(re.search(r"(?i)in colonna|uno per riga", t))
        sep = "\n" if riga else {"v": ", ", "s": " ", "t": " - "}.get((m[5] or "v")[0].lower(), ", ")
        return f"```testo\n{sep.join(map(str, quelli))}\n```" if 1 < len(quelli) <= 500 else ""
    if m := re.fullmatch(rf"(?i)(?:{_SCRIVI})?(?:quali sono )?i primi (\d{{1,3}}) numeri (primi|pari|dispari|di fibonacci|della (?:sequenza|successione|serie) di fibonacci)", t):
        quanti, chi = int(m[1]), m[2].lower()
        if not 2 <= quanti <= 200 or "fibonacci" in chi and quanti > 60:
            return ""
        if "fibonacci" in chi:
            return f"**{', '.join(map(str, _fibonacci(quanti=quanti)))}**."
        quelli, n = [], 1
        while len(quelli) < quanti:
            n += 1
            if _primo(n) if chi == "primi" else n % 2 == (chi == "dispari") and n > 1:
                quelli.append(n)
        if chi == "dispari":
            quelli = [2 * k + 1 for k in range(quanti)]
        return f"**{', '.join(map(str, quelli))}**."
    if m := re.fullmatch(rf"(?i)(?:{_SCRIVI})?(?:la )?(?:sequenza|successione|serie|numeri) di fibonacci (?:fino a|minori di|entro) (\d{{1,9}})", t):
        return f"**{', '.join(map(str, _fibonacci(massimo=int(m[1]))))}**." if int(m[1]) >= 3 else ""
    if m := re.fullmatch(r"(?i)(?:fai |fammi )?(?:un |il )?(?:conta|conto|contare) alla rovescia (?:da|partendo da) (\d{1,3})(?: a (?:0|zero|1|uno))?", t):
        fine = 1 if re.search(r"(?i) a (?:1|uno)$", t) else 0
        return ", ".join(map(str, range(int(m[1]), fine - 1, -1))) + "." if 2 <= int(m[1]) <= 200 else ""
    if m := re.fullmatch(rf"(?i)(?:{_SCRIVI})?(?:la )?(?:(?:tabella|elenco|lista) (?:delle |di )?)?(?:le )?potenze (?:di|del) (\d{{1,3}}) fino a (?:(\d{{1,12}})|(?:alla |a )?(\d{{1,2}})[aª])", t):
        base, tetto, esponente = int(m[1]), int(m[2]) if m[2] else None, int(m[3]) if m[3] else 60
        righe = [(k, base ** k) for k in range(esponente + 1)] if base > 1 else []
        righe = [(k, v) for k, v in righe if tetto is None or v <= tetto]
        return "| Potenza | Valore |\n|---|---|\n" + "\n".join(f"| {base}^{k} | {v} |" for k, v in righe) if len(righe) > 1 else ""
    if re.fullmatch(rf"(?i)(?:{_SCRIVI})?(?:l')?alfabeto (?:al contrario|a rovescio|dalla z alla a)", t):
        return "**Z, V, U, T, S, R, Q, P, O, N, M, L, I, H, G, F, E, D, C, B, A**.\n\nCon le straniere: Z, Y, X, W, V, U, T, S, R, Q, P, O, N, M, L, K, J, I, H, G, F, E, D, C, B, A."
    return ""


def _primo(n: int) -> bool:
    return n > 1 and all(n % k for k in range(2, int(n ** .5) + 1))


def _fibonacci(quanti: int = 0, massimo: int = 0) -> list[int]:
    a, b, fuori = 0, 1, []
    while (len(fuori) < quanti) if quanti else a <= massimo:
        fuori.append(a)
        a, b = b, a + b
    return fuori


def _numeri_in_fila(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:somma(?:mi)?|fai la somma di|fammi la somma di|(?:quanto fa )?la somma di|totale di|addiziona)(?: (?:questi|questi numeri|i numeri|questi importi|queste cifre))?\s*:?\s*((?:€ ?)?{_CIFRA}(?: ?(?:€|euro))?(?:(?:\s*[;+\n]\s*|,\s+|\s+e\s+|\s+)(?:€ ?)?{_CIFRA}(?: ?(?:€|euro))?){{2,80}})", t):
        numeri = re.findall(_CIFRA, m[1])
        if any("." in x and "," not in x and not re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) for x in numeri) and any("," in x for x in numeri):
            return ""   # «12.50, 8,30»: la virgola divide o fa i decimali?
        v = [_num(x) for x in numeri]
        soldi = bool(re.search(r"(?i)€|euro", m[1]))
        totale = scritto(round(sum(v), 4))
        if soldi and re.search(r",\d$", totale):
            totale += "0"
        return f"Fa **{totale}{' €' if soldi else ''}** ({len(v)} numeri)."
    if m := re.fullmatch(rf"(?i)(?:qual è|quale è|chi è|è) (?:il )?(?:numero )?(più grande|maggiore|più piccolo|minore)(?: numero)? (?:(?:tra|fra) )?({_CIFRA}) (?:e|o) ({_CIFRA})", t):
        a, b = _num(m[2]), _num(m[3])
        if a == b:
            return f"Sono uguali: {m[2]} e {m[3]} valgono lo stesso."
        grande = m[1].lower() in ("più grande", "maggiore")
        vince, perde = (m[2], m[3]) if (a > b) == grande else (m[3], m[2])
        lunghi = max(len(x.split(",")[1]) if "," in x else 0 for x in (m[2], m[3]))
        perche = ""
        if lunghi and len({len(x.split(",")[1]) if "," in x else 0 for x in (m[2], m[3])}) > 1:
            pari = lambda x: (x if "," in x else x + ",").ljust(len(x.split(",")[0]) + 1 + lunghi, "0")
            perche = f" Con lo stesso numero di cifre si vede bene: {pari(vince)} e {pari(perde)}."
        return f"**{vince}** è {m[1].lower()} di {perde}.{perche}"
    return ""


def _espressione(t: str) -> str:
    """«(12+8)*3-10:2», con le parentesi; «2 alla 10»."""
    if m := re.fullmatch(r"(?i)(?:quanto fa |calcola(?:mi)? |risolvi |quanto è )?(\d{1,4}) (?:alla|elevato alla|elevato a) (\d{1,2})", t):
        v = int(m[1]) ** int(m[2])
        return f"{m[1]} elevato alla {m[2]} fa **{v:,}**.".replace(",", ".") if v < 10 ** 30 else ""
    m = re.fullmatch(r"(?i)(?:quanto fa |calcola(?:mi)? |risolvi |quanto è |fammi )?([\d(\[{-][\d\s+\-−*x×/:÷^().,\[\]{}]{4,120}?)(?: ?=| fa| quanto fa)?", t)
    if not m or not re.search(r"[+\-−*x×/:÷^]", m[1][m[1].find("(") + 1:m[1].rfind(")")] if "(" in m[1] else "") or len(re.findall(r"\d+", m[1])) < 3 or re.search(r"\d\s+\d|\)\s*\d|\d\.\d{3}", m[1]):
        return ""
    conto = m[1].strip().translate(str.maketrans("[]{}:÷×−", "()()//*-")).replace("x", "*").replace("X", "*")
    conto = re.sub(r"(?<=[\d)])\s*\(", "*(", conto)
    from . import strumenti   # qui, perche' strumenti si porta dietro mezza app
    uscito = strumenti.calcola(conto).rsplit(" = ", 1)
    if len(uscito) != 2 or not re.fullmatch(r"-?\d+(?:\.\d+)?", uscito[1]):
        return ""
    v = float(uscito[1])
    return f"{m[1].strip()} = {'' if abs(v - round(v, 4)) < 1e-9 else 'circa '}**{scritto(v, 4)}**" if abs(v) < 1e14 else ""


_TEMPI = {"second": 1, "minut": 60, "or": 3600, "giorn": 86400}
_PESI = {"grammi": 1, "grammo": 1, "g": 1, "etti": 100, "etto": 100, "kg": 1000, "chili": 1000, "chilo": 1000}


# Quanto vale ogni misura nella piu' piccola della sua famiglia, e come si scrive
_MISURE_DETTE = {**{n: ("tempo", v) for v, nomi in ((1, "secondo secondi"), (60, "minuto minuti"), (3600, "ora ore"), (86400, "giorno giorni")) for n in nomi.split()},
                 **{n: ("peso", v) for v, nomi in ((1, "grammo grammi g"), (100, "etto etti hg"), (1000, "chilo chili chilogrammi kg"), (100000, "quintale quintali"), (1000000, "tonnellata tonnellate")) for n in nomi.split()},
                 **{n: ("volume", v) for v, nomi in ((1, "millilitro millilitri ml"), (10, "centilitro centilitri cl"), (100, "decilitro decilitri dl"), (1000, "litro litri l")) for n in nomi.split()},
                 **{n: ("lungo", v) for v, nomi in ((1, "millimetro millimetri mm"), (10, "centimetro centimetri cm"), (1000, "metro metri m"), (1000000, "chilometro chilometri km")) for n in nomi.split()}}
_IN_PARTI = {"mezzo": .5, "mezza": .5, "mezz'": .5, "un quarto": .25, "1 quarto": .25, "tre quarti": .75, "3 quarti": .75}
_UNA_MISURA = (r"(\d{1,6}(?:,\d{1,3})?|un'|una|un|uno|mezz[oa]|mezz'|(?:un|1|tre|3) quart[oi] (?:di |d'))\s?(" + "|".join(sorted(_MISURE_DETTE, key=len, reverse=True)) + r")(?: e (mezz[oa]|(?:un|1|tre|3) quart[oi]))?(?![a-z'])")
_TRA_MISURE = re.compile(rf"(?:quant[iea] \w+ (?:sono|fanno|ci sono in) )?{_UNA_MISURA}(?: di [a-z]+)?(?: in (?:tutto )?({'|'.join(sorted(_MISURE_DETTE, key=len, reverse=True))}))?")
_DUE_TEMPI = re.compile(rf"(?:quanto fa(?:nno)? )?{_UNA_MISURA} (più|meno|\+|-) {_UNA_MISURA}")


def _quanto_vale(quanto: str, misura: str, parte: str | None) -> tuple[str, float]:
    tipo, v = _MISURE_DETTE[misura]
    quanto = re.sub(r" (?:di |d')$", "", quanto)
    q = _num(quanto) if quanto[0].isdigit() and "quart" not in quanto else _IN_PARTI.get(quanto, 1)
    return tipo, v * (q + (_IN_PARTI[parte] if parte else 0))


def _misure_a_voce(t: str) -> str:
    """«Mezzo chilo in grammi», «un quarto d'ora in secondi», «due ore e mezza più quaranta minuti»: come si dicono parlando."""
    if len(t) > 90 or not re.search(r"(?i)\bin\b|\bpiù\b|\bmeno\b|[+-]|\bquant[iea]\b", t):
        return ""
    from .conti_detti import cifre
    t = re.sub(r"^quanti? è |^quant'è ", "", cifre(t)).strip()
    if m := _DUE_TEMPI.fullmatch(t):
        (a, x), (b, y) = _quanto_vale(*m.group(1, 2, 3)), _quanto_vale(*m.group(5, 6, 7))
        v = x + y if m[4] in ("più", "+") else x - y
        if a != "tempo" or b != "tempo" or v < 0 or v % 60 or v >= 86400:
            return ""
        ore, minuti = divmod(int(v) // 60, 60)
        return "Fa **" + (" e ".join(p for p in (f"{ore} {'ora' if ore == 1 else 'ore'}" if ore else "", f"{minuti} {'minuto' if minuti == 1 else 'minuti'}" if minuti else "") if p) or "0 minuti") + "**."
    if not (m := _TRA_MISURE.fullmatch(t)) or not (verso := m[4]):
        return ""
    (tipo, x), (altro, uno) = _quanto_vale(*m.group(1, 2, 3)), _MISURE_DETTE[verso]
    if tipo != altro:
        return ""
    v = x / uno
    if round(v, 3) == 0 or v >= 10 ** 12:
        return ""
    if verso in ("ora", "ore") and v != int(v) and v < 1000 and x % 60 == 0:   # «90 minuti in ore»: 1 ora e 30, che 1,5 confonde
        minuti = int(x) // 60
        return "Sono **" + (f"{minuti // 60} {'ora' if minuti < 120 else 'ore'} e " if minuti >= 60 else "") + f"{minuti % 60} minuti**" + (f", cioè {scritto(v, 2)} ore." if abs(v - round(v, 2)) < 1e-9 else ".")
    return f"{'Sono' if v != 1 else 'È'} {'' if abs(v - round(v, 3)) < 1e-9 else 'circa '}**{scritto(v, 3)} {verso}**."


_FRAZIONE_DETTA = r"(un|una|due|tre|quattro|cinque|sei|sette|otto|nove) (mezz[oi]|terz[oi]|quart[oi]|quint[oi]|sest[oi]|settim[oi]|ottav[oi]|non[oi]|decim[oi])"
_FRAZIONI_DETTE = re.compile(rf"(?i)(?:quanto fa(?:nno)? )?{_FRAZIONE_DETTA} (più|meno|per|diviso) {_FRAZIONE_DETTA}")


def _frazioni_dette(t: str) -> str:
    """«Un terzo più un quarto» e' 1/3 + 1/4."""
    if not (m := _FRAZIONI_DETTE.fullmatch(t)):
        return ""
    from . import conti_detti
    sopra = "zero un due tre quattro cinque sei sette otto nove".split()
    sotto = {"mez": 2, "ter": 3, "qua": 4, "qui": 5, "ses": 6, "set": 7, "ott": 8, "non": 9, "dec": 10}
    n = lambda a, b: f"{sopra.index('un' if a.lower() == 'una' else a.lower())}/{sotto[b.lower()[:3]]}"   # noqa: E731
    return conti_detti.risposta(f"quanto fa {n(m[1], m[2])} { {'più': '+', 'meno': '-', 'per': '*', 'diviso': ':'}[m[3].lower()]} {n(m[4], m[5])}")


def _misure_miste(t: str) -> str:
    """«3 ore e 20 minuti in minuti», «2 kg e 300 grammi in grammi», «1 ora e 90 minuti», e i conti a mente che ingannano."""
    u = r"(second|minut|or|giorn)[oaie]"
    if m := re.fullmatch(rf"(?i)(?:quant[iea] \w+ (?:sono|fanno) )?(\d{{1,5}}|un'|una|un) ?{u} e (\d{{1,5}}) {u}(?: (?:in|quant[iea]) {u}(?: sono| fanno)?)?", t):
        s = (int(m[1]) if m[1].isdigit() else 1) * _TEMPI[m[2].lower()] + int(m[3]) * _TEMPI[m[4].lower()]
        if _TEMPI[m[4].lower()] >= _TEMPI[m[2].lower()]:
            return ""
        if m[5]:
            v, nome = s / _TEMPI[m[5].lower()], {"second": ("secondo", "secondi"), "minut": ("minuto", "minuti"), "or": ("ora", "ore"), "giorn": ("giorno", "giorni")}[m[5].lower()]
            return f"Sono {'' if abs(v - round(v, 2)) < 1e-9 else 'circa '}**{scritto(v)} {nome[0] if v == 1 else nome[1]}**."
        if int(m[3]) * _TEMPI[m[4].lower()] >= _TEMPI[m[2].lower()] and m[2].lower() == "or" and m[4].lower() == "minut":
            return f"Sono **{s // 3600} ore" + (f" e {s % 3600 // 60} minuti" if s % 3600 else "") + "**."
        return ""
    if m := re.fullmatch(r"(?i)(?:quanti \w+ (?:sono|fanno) )?(\d{1,5}(?:,\d{1,3})?) ?(kg|chili|chilo|etti|etto) e (\d{1,5}) ?(etti|etto|grammi|g)(?: in (grammi|g|etti|kg|chili))", t):
        v = (_num(m[1]) * _PESI[m[2].lower()] + int(m[3]) * _PESI[m[4].lower()]) / _PESI[m[5].lower()]
        return f"Sono **{scritto(v, 3)} {'grammi' if m[5].lower() == 'g' else m[5].lower()}**."
    if re.fullmatch(r"(?i)(?:quanto fa |quanto è )?\d{1,12}(?:,\d+)? ?(?:diviso|:|/|÷|fratto) ?(?:0|zero)", t):
        return "Non si può: dividere per zero non ha un risultato."
    if re.match(r"(?i)(?:quanto fa )?meno [a-z\d]+ (?:più|meno) [a-z\d]+\Z", t):   # «meno cinque più tre»
        from .conti_detti import cifre
        t = re.sub(r"(?<=\d) ?più ?", "+", re.sub(r"(?<=\d) ?meno ?", "-", re.sub(r"\bmeno (?=\d)", "-", cifre(t), count=1)))
    if m := re.fullmatch(r"(?i)(?:quanto fa )?-(\d{1,9}(?:,\d+)?) ?([+\-−]) ?(\d{1,9}(?:,\d+)?)", t):
        v = -_num(m[1]) + _num(m[3]) * (1 if m[2] == "+" else -1)
        return f"−{m[1]} {m[2].replace('-', '−')} {m[3]} = **{scritto(v).replace('-', '−')}**."
    if m := re.fullmatch(r"(?i)(?:quanto fa )?(\d{1,9}) ?(?:diviso|:|/) ?(\d{1,6}) (?:con|col) (?:il )?resto|(?:qual è il )?resto (?:di|della divisione) (\d{1,9}) ?(?:diviso|:|/|per) ?(\d{1,6})", t):
        a, b = int(m[1] or m[3]), int(m[2] or m[4])
        return f"{a} : {b} = **{a // b} con resto {a % b}**." if b else ""
    return ""


_DATA = r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})"


def _date_in_ordine(t: str) -> str:
    m = re.fullmatch(rf"(?i)(?:metti(?:mi)?|ordina(?:mi)?|riordina) (?:queste date )?(?:in ordine (?:di data|cronologico)|(?:per|di) data|queste date|cronologicamente)(?:,? (dalla più recente|dalla più nuova|dalla più vecchia|dalla prima))?\s*:?\s*({_DATA.replace('(', '(?:')}(?:\s*(?:,|;|\n| e |\s)\s*{_DATA.replace('(', '(?:')}){{1,80}})", t)
    if not m:
        return ""
    try:
        quelle = [(date(int(a) + (2000 if len(a) == 2 else 0), int(mm), int(g)), x[0]) for x in re.finditer(_DATA, m[2]) for g, mm, a in (x.groups(),)]
    except ValueError:
        return ""
    quelle.sort(key=lambda x: x[0], reverse=bool(m[1] and re.search("(?i)recente|nuova", m[1])))
    return "```testo\n" + "\n".join(x for _, x in quelle) + "\n```"


def _lettere(t: str) -> str:
    if m := (re.fullmatch(r"(?i)(?:scrivi(?:mi)?|traduci|metti|come si (?:scrive|dice)|dimmi)? ?[«\"“']?(.{1,120}?)[»\"”']? in (?:codice |alfabeto )?morse", t) or re.fullmatch(r"(?i)(?:il )?codice morse (?:di|per|della parola) [«\"“']?(.{1,120}?)[»\"”']?", t)):
        parole = _senza_accenti(m[1]).split()
        if not parole or not all(c in _MORSE or c in ",.!?'" for p in parole for c in p) or re.search(r"(?i)\b(?:come|cosa|perche|quest[oae]|frase|testo|una lettera|un messaggio|una parola|qualcosa)\b", m[1]):
            return ""
        return f"```testo\n{' / '.join(' '.join(_MORSE[c] for c in p if c in _MORSE) for p in parole)}\n```\nLa barra divide le parole." if len(parole) > 1 else f"```testo\n{' '.join(_MORSE[c] for c in parole[0] if c in _MORSE)}\n```"
    if m := re.fullmatch(r"(?i)(?:(?:fammi|fai|dammi|dimmi) )?(?:lo spelling|spelling|l'alfabeto telefonico|alfabeto telefonico) (?:di|per|del cognome|della parola|del nome) [«\"“']?([a-zàèéìòù' ]{2,40}?)[»\"”']?(?: (?:con le città|(?:in |per l')?(inglese|internazionale|nato)))?", t):
        tavola = _NATO if m[2] else _CITTA
        return "\n\n".join(", ".join(f"**{c.upper()}** come {tavola[c]}" for c in p if c in tavola) for p in re.sub(r"[']", " ", _senza_accenti(m[1])).split()) + "."
    if m := re.fullmatch(r"(?i)quant[ei] (vocali|consonanti)(?: e quante (vocali|consonanti))? (?:(?:ci sono|ha|contiene|si trovano)(?= )|(?=in |nella ))(?: ?in(?= )| ?nella parola| nella frase| la parola| la frase)?\s*:?\s*[«\"“']?(.{2,300}?)[»\"”']?", t):
        if re.fullmatch(r"(?i)(?:l'|in |nell')?(?:alfabeto|italiano|inglese)(?: italiano| inglese)?", m[3]):
            return ""
        lettere = [c for c in _senza_accenti(m[3]) if c.isalpha()]
        vocali = [c for c in lettere if c in "aeiou"]
        conto = {"vocali": len(vocali), "consonanti": len(lettere) - len(vocali)}
        if m[2] and m[2].lower() != m[1].lower():
            return f"**{conto['vocali']} vocali** e **{conto['consonanti']} consonanti**."
        quali = vocali if m[1].lower() == "vocali" else [c for c in lettere if c not in "aeiou"]
        return f"**{len(quali)}**" + (f": {'-'.join(quali)}." if 0 < len(quali) <= 30 else ".")
    if m := re.fullmatch(r"(?is)(?:togli|elimina|leva|rimuovi) (?:gli )?spazi (?:doppi|in più|di troppo)(?: da(?: questo testo)?)?\s*:\s*(.{2,4000})", t):
        testo = "\n".join(re.sub(r"[ \t]+", " ", r).strip() for r in m[1].split("\n"))
        return f"```testo\n{testo}\n```" if "```" not in testo else ""
    return ""


def risposta(testo) -> str:
    """La risposta pronta, o "" se non e' una di queste, tutta intera."""
    if not isinstance(testo, str) or not 4 <= len(testo) <= 4000 or "```" in testo:
        return ""
    t = testo.replace("’", "'").strip().rstrip(" ?.!,")
    t = re.sub(r"(?i)\A(?:(?:ehi|ciao|ok|scusa|senti|jack|per favore|mi|puoi|sai) ){0,4}", "", t) if re.match(r"(?i)(?:ehi|ciao|ok|scusa|senti|jack|per favore|mi|puoi|sai) ", t) and not re.search(r"(?i)\bmorse\b", t) else t
    t = re.sub(r"(?i),? (?:per favore|grazie)\Z", "", t).rstrip(" ?.!,")
    if r := _lettere(t):
        return r
    if len(t) > 1500:
        return ""
    t = re.sub(r"[ \t]+", " ", t)
    return _espressione(t) or _misure_miste(t) or _misure_a_voce(t.lower()) or _frazioni_dette(t) or _serie(t) or _numeri_in_fila(t) or _date_in_ordine(t)
