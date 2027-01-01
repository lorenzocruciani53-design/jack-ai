"""«4 operai finiscono un muro in 6 giorni, dopo 2 giorni uno si ammala» e «due offerte: 1.450 vicino casa o 1.700 a 50 minuti d'auto» (1/1/2027).

Un'AI vera diceva «7 giorni e 8 ore» (un terzo di giornata di lavoro non sono 8 ore) e, per il posto lontano, contava 140 km al giorno e anche bollo e assicurazione, che si
pagano comunque. Qui si fa il conto solo se ogni numero della frase ha il suo posto: se ne avanza uno non si dice niente."""
from __future__ import annotations

import re
from fractions import Fraction

from .conti_detti import _N, _num, scritto

_PAROLE = {"uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10}
_CHI = r"(?:operai|muratori|imbianchini|persone|amici|colleghi|ragazzi|volontari|braccianti|giardinieri|macchine|macchinari|trattori|pompe|rubinetti|stampanti|robot|addetti|lavoratori|dipendenti|sart[ei]|uomini)"
_TEMPO = r"(giorn[oi]|or[ae]|minut[oi])"
# Un viaggio, un film o un figlio non durano meno se si e' in tanti.
_NON_SI_DIVIDE = re.compile(r"\b(?:viaggi\w*|percor\w+|vol[oi]|strada|cammin\w+|cors[ae]|marcia|concert\w*|sinfoni\w*|film|partit\w+|bambin[oi]|figli\w*|gravidanz\w*|cuoc\w+|cuocer\w*|cottura|asciug\w+|dorm\w+|mangi\w+|bev\w+|litri|euro|€|km|metri|pagat\w*|paga|costa\w*)\b")
_FANNO = re.compile(rf"\b(\d{{1,3}}) {_CHI}\b(?: (?!in\b|dopo\b|quant)[a-z']+){{1,8}} in (\d{{1,3}}) {_TEMPO}\b|\b(\d{{1,3}}) {_CHI}\b (?:ci )?(?:mettono|impiegano|servono) (\d{{1,3}}) {_TEMPO}\b")
_DOPO = re.compile(rf"\bdopo (\d{{1,3}}) {_TEMPO}\b")
_MENO = re.compile(r"\b(\d{1,2}) (?:di loro |operai[oi]? |muratori |person[ae] |si )*(?:si )?(?:ammala\w*|assent\w*|manca\w*|va(?:nno)? via|se ne va(?:nno)?|lascia\w*|rompe|rompono|ferma\w*|smett\w+|licenzi\w+)\b|\b(?:si ammala\w*|se ne va(?:nno)?|va(?:nno)? via|manca\w*|si rompe|si rompono) (?:in )?(\d{1,2})\b")
_PIU = re.compile(r"\b(?:arriva\w*|(?:si|se ne) aggiung\w+|aggiungo|ne aggiungo|vengono) (?:(?:altr[ie]|in) )?(\d{1,2})\b|\b(\d{1,2}) in piu\b")
_IN_QUANTI = re.compile(rf"\b(?:quant\w+|tempo|e|con)\b.{{0,60}}?\b(?:in |con |a |per )?(\d{{1,3}})(?: {_CHI})?\b")


def _in_cifre(t: str) -> str:
    return re.sub(r"\b(?:uno|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)\b(?= (?:di loro|si|se|in piu|va|vanno|manca|lascia|operai|muratori|person|ore|giorni|amici|colleghi|pompe|rubinetti|macchine)|[ ?.]*$)",
                  lambda m: str(_PAROLE[m[0]]), t)


def _durata(v: Fraction, unita: str) -> str:
    """7 e un terzo, in giorni di lavoro: «7 giorni e un terzo di giornata: si finisce l'ottavo giorno». In ore: «5 ore e 20 minuti»."""
    if unita.startswith("giorn"):
        if v.denominator == 1:
            return f"{v} giorn{'o' if v == 1 else 'i'}"
        parte = {Fraction(1, 2): "mezza giornata", Fraction(1, 3): "un terzo di giornata", Fraction(2, 3): "due terzi di giornata", Fraction(1, 4): "un quarto di giornata", Fraction(3, 4): "tre quarti di giornata"}.get(v % 1, "un pezzo di giornata")
        intero = int(v)
        return (f"{intero} giorn{'o' if intero == 1 else 'i'} e {parte}" if intero else parte) + f" ({scritto(float(v), 2)}), cioè si finisce durante il giorno di lavoro numero {intero + 1}"
    minuti = round(v * (60 if unita.startswith("or") else 1))
    if minuti < 60:
        return f"{minuti} minuti"
    return f"{minuti // 60} or{'a' if minuti < 120 else 'e'}" + (f" e {minuti % 60} minuti" if minuti % 60 else "")


def _squadra(t: str) -> list[str]:
    t = re.sub(r"\b1 (?=[a-z]+ in \d)", "", _in_cifre(t))   # «riempiono 1 vasca in 4 ore»
    m = _FANNO.search(t)
    if not m or _NON_SI_DIVIDE.search(t) or not re.search(r"\bquant|\b(?:e )?(?:con|in) \d+ ?(?:\?|$)", t):
        return []
    g = 1 if m[1] else 4
    quanti, tempo, unita = int(m[g]), int(m[g + 1]), m[g + 2]
    resto = t[:m.start()] + " " + t[m.end():]
    numeri = re.findall(r"\d+", resto)
    if not quanti or not tempo:
        return []
    totale = quanti * tempo
    cosa = {"g": "giornate", "o": "ore", "m": "minuti"}[unita[0]]
    d, meno, piu = _DOPO.search(resto), _MENO.search(resto), _PIU.search(resto)
    if d and bool(meno) != bool(piu) and len(numeri) == 2 and d[2][0] == unita[0]:
        prima, cambio = int(d[1]), int(next(x for x in (meno or piu).groups() if x))
        dopo = quanti + (cambio if piu else -cambio)
        if not 0 < prima < tempo or dopo < 1 or (meno or piu).start() < d.end() <= (meno or piu).start(1):
            return []
        resta = Fraction(totale - quanti * prima, dopo)
        return [f"il lavoro è {quanti} × {tempo} = {totale} {cosa} di lavoro; nei primi {prima} se ne fanno {quanti * prima}, ne restano {totale - quanti * prima}, divise per {dopo} = {scritto(float(resta), 2)}; in tutto {_durata(prima + resta, unita)}, "
                "se lavorano tutti allo stesso ritmo"]
    if len(numeri) == 1 and not d:
        cambio = int(numeri[0])
        if meno or piu:
            cambio = quanti + (cambio if piu else -cambio)
        elif not _IN_QUANTI.search(resto):
            return []
        if cambio < 1:
            return []
        return [f"il lavoro è {quanti} × {tempo} = {totale} {cosa} di lavoro; in {cambio}: {totale} : {cambio} = {_durata(Fraction(totale, cambio), unita)}, se lavorano tutti allo stesso ritmo"]
    return []


_STIPENDIO = re.compile(rf"(?:€ ?)?(?<![\d.,]){_N}(?: ?(?:€|euro))?(?: nett[oi])?(?! ?(?:minut|min\b|km|chilometr|or[ae]\b|giorn|mes|%|ann))")
_LAVORO = re.compile(r"\b(?:offert[ae]|lavor[oi]|stipendi[oo]?|post[oi]|contratt[oi]|nett[oi]|mi pagano|mi danno|mi offrono)\b")
_MEZZI = re.compile(r"\b(?:tren[oi]|autobus|bus|metro|pullman|mezzi|bici\w*|piedi)\b")
_QUANTO_LONTANO = re.compile(r"\b(\d{1,3}) ?(minut[io]|min|km|chilometri)\b( al giorno| andata e ritorno| a/r| tra andata e ritorno)?")
GIORNI = 21   # di lavoro in un mese


def _due_posti(t: str) -> list[str]:
    """Il posto pagato di piu' ma lontano: quanto resta, e quante ore di strada."""
    t = re.sub(r"\b(?:2|due) (?=(?:offert|lavor|post|stipend|contratt|propost))", "", t)
    lontani = list(_QUANTO_LONTANO.finditer(t))
    if len(lontani) != 1 or not _LAVORO.search(t) or not re.search(r"\b(?:convien\w*|meglio|consigli\w*|scegl\w+|quale|accett\w+|vale la pena|cosa (?:fare|faccio))\b", t):
        return []
    v = lontani[0]
    senza = t[:v.start()] + " " * (v.end() - v.start()) + t[v.end():]
    soldi = [_num(m[1]) for m in _STIPENDIO.finditer(senza)]
    if re.search(r"\b(?:lord[oi]|ral|l'anno|annu\w+|all'anno|settimana|smart|part time)\b", t):
        return []
    if len(soldi) == 2 and all(500 <= s <= 9000 for s in soldi) and soldi[0] != soldi[1]:
        in_piu = abs(soldi[0] - soldi[1])
    elif len(soldi) == 1 and 20 <= soldi[0] <= 2000 and re.search(r"\bin piu\b", t):
        in_piu = soldi[0]
    else:
        return []
    quanto, tutto = int(v[1]), bool(v[3])
    if not 5 <= quanto <= 200:
        return []
    note = [f"la differenza è {scritto(in_piu)} € al mese"]
    viaggi = GIORNI * (1 if tutto else 2)
    if v[2].startswith("min"):
        note.append(f"di strada fanno circa {round(quanto * viaggi / 60)} ore al mese ({GIORNI} giorni{'' if tutto else ', andata e ritorno'})")
        km = None if _MEZZI.search(t) else (quanto * 0.6 * viaggi, quanto * viaggi)   # da 36 a 60 km/h di media
    else:
        km = (quanto * viaggi,) * 2
    if km and not _MEZZI.search(t):
        def fra(a, b, di):
            x, y = (int(round(k * p / di) * di) for k, p in zip(km, (a, b)))
            return f"{scritto(x)}-{scritto(y)}" if x != y else scritto(x)
        note.append(f"chilometri al mese {'circa ' if km[0] == km[1] else 'stimati dai minuti, '}{fra(1, 1, 50)}; di carburante circa {fra(0.10, 0.12, 10)} €; contando anche gomme, tagliandi e usura circa {fra(0.18, 0.25, 10)} €. "
                    "Bollo e assicurazione si pagano comunque, se l'auto c'è già: non contarli. Di' che sono stime e quale dato le cambia (chilometri veri, giorni da casa)")
    return ["; ".join(note)]


def fatti(t: str) -> list[str]:
    """t: gia' in minuscolo e senza accenti (conti_comuni._liscia)."""
    return _squadra(t) or _due_posti(t)
