"""Altri problemi di tutti i giorni gia' risolti, da dare all'AI insieme alla domanda (li chiama problemi.fatti): cena in cinque, litri e chilometri, 3 per 2, quanti pacchi, «quanti anni avevo quando e' nata» (1/1/2027).

Come in problemi.py: ogni regola conta i numeri della domanda, e se ne avanza uno tace."""
from __future__ import annotations

import math
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from .conti_detti import _N, _num, scritto
from .conti_pratici import _euro, _numeri, _un_solo

_E = r"(?: ?(?:€|euro))"


def _quanto_manca(t: str) -> list[str]:
    """«Ho 250 ml di panna e la ricetta ne vuole 400, quanta ne manca?»"""
    m = re.search(rf"\b(?:ho|abbiamo|c'e|ci sono|avanzano) (?:solo |gia )?{_N} ?(ml|cl|g|gr|grammi|litri|kg|uova|euro|€)?\b[^.?!\d]{{0,30}}\b(?:ne (?:vuole|servono|occorrono|chiede|devo mettere)|(?:ricetta|dose) (?:vuole|chiede|dice)|me ne servono|ne voglio|devo arrivare a) {_N}(?: ?(?:ml|cl|g|gr|grammi|litri|kg|uova|euro|€)\b)?[^.?!\d]{{0,12}}\bquant\w+ (?:ne |me ne |mi )?manc\w+", t)
    if not m or _numeri(t) != 2:
        return []
    a, b, u = _num(m[1]), _num(m[3]), " " + m[2] if m[2] else ""
    return [f"{scritto(b)} − {scritto(a)} = ne mancano {scritto(b - a)}{u}"] if b > a else [f"non manca niente: {scritto(a)} sono più di {scritto(b)}"] if a > b else []


def _in_tanti(t: str) -> list[str]:
    """«Cena da 96 euro in 5 con 10% di mancia quanto a testa?», «in 4 compriamo un divano da 1290 euro»."""
    p = _un_solo(rf"\b(?:da|di|costa|viene|totale|speso|spesa) {_N}{_E}", t)
    n = _un_solo(r"\b(?:in|siamo in|siamo) (\d{1,3})\b(?! (?:mes|ann|giorn|or[ae]|rat|minut|settiman|negoz|pezz|kg|vers|volt|su\b|%|per cento))", t)
    q = _un_solo(rf"{_N} ?% (?:di )?(?:mancia|servizio)", t)
    if not p or not n or int(n[1]) < 2 or _numeri(t) != 2 + bool(q) or re.search(r"\bscont\w+|\btranne\b|\bbambin\w+|\bla meta\b|\bpiu\b|\brat[ae]\b|\bcoperto\b|\bio (?:metto|pago)\b", t):
        return []
    if not re.search(r"\ba testa\b|\bciascun\w+|\bper uno\b|\bognun\w+|\ba persona\b|\bcompriamo\b|\bdividiamo\b|\bci dividiamo\b", t):
        return []
    tutto, k = _num(p[1]), int(n[1])
    if q:
        con = tutto * (1 + _num(q[1]) / 100)
        return [f"{_euro(tutto)} più il {scritto(_num(q[1]))}% = {_euro(con)}; diviso {k} = {_euro(con / k)} a testa"]
    return [f"{_euro(tutto)} diviso {k} = {_euro(tutto / k)} a testa"]


def _km_al_litro(t: str) -> list[str]:
    k, l = _un_solo(rf"{_N} ?(?:km|chilometri)\b(?! al| con un)", t), _un_solo(rf"\bcon {_N} ?(?:litri|l)\b", t)
    if not k or not l or _numeri(t) != 2 or not _num(l[1]) or not re.search(r"\bquant\w+ (?:km|chilometri)? ?(?:ho fatto |fa |fanno )?(?:al|con un) litro|\bconsum\w+|\bquanto fa al litro\b", t):
        return []
    a, b = _num(k[1]), _num(l[1])
    return [f"{scritto(a)} km diviso {scritto(b)} litri = {scritto(a / b, 1)} km al litro, cioè {scritto(b / a * 100, 1)} litri ogni 100 km"]


def _battiscopa(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bbattiscopa\b|\bperimetro\b|\bzoccolin[oi]\b|\brecinzione\b|\brecintare\b", t) or not re.search(r"\bquant\w+\b|\bperimetro\b", t):
        return []
    a, b = _num(m[1]), _num(m[2])
    return [f"il giro è 2 × ({scritto(a)} + {scritto(b)}) = {scritto(2 * (a + b))} metri" + (", meno la larghezza delle porte; conviene prenderne un 10% in più per i tagli" if "battiscopa" in t or "zoccolin" in t else "")]


def _latte_di_vernice(t: str) -> list[str]:
    m = re.search(rf"\b{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}", t)
    c = _un_solo(rf"\bcopre {_N} ?(?:mq|metri quadr\w+|m2)\b", t)
    if not m or not c or _numeri(t) != 3 or not _num(c[1]) or not re.search(r"\bquant\w+ (?:latt[ae]|barattol\w+|second\w+|confezion\w+)", t):
        return []
    area = _num(m[1]) * _num(m[2])
    n = math.ceil(area / _num(c[1]) - 1e-9)
    return [f"{scritto(_num(m[1]))} × {scritto(_num(m[2]))} = {scritto(area)} mq; diviso {scritto(_num(c[1]))} = {scritto(area / _num(c[1]))}, quindi {n} per una mano; con due mani {math.ceil(2 * area / _num(c[1]) - 1e-9)}"]


def _rata_per_anni(t: str) -> list[str]:
    m = re.search(rf"{_N}{_E}? (?:al mese|ogni mese|mensili|di rata)\b[^.?!\d]{{0,12}}\bper (\d{{1,2}}) ann[oi]\b", t)
    if not m or _numeri(t) != 2 or "%" in t or not re.search(r"\b(?:quanto|in tutto|totale|alla fine)\b", t) or re.search(r"\binteress\w+|\brend\w+|\bmetto\b|\binvest\w+", t):
        return []
    a, n = _num(m[1]), int(m[2])
    return [f"{_euro(a)} × 12 mesi × {n} anni = {_euro(a * 12 * n)}"]


def _sconto_avuto(t: str) -> list[str]:
    m = re.search(rf"\b(?:pagat\w+|preso|presa) (?:solo )?{_N}{_E}?\b[^.?!\d]{{0,40}}\b(?:costava|costavano|che ne costava|veniva|invece di|al posto di|da listino) {_N}", t) or re.search(rf"\b(?P<b>\d[\d.,]*){_E}? [^.?!\d]{{0,30}}\b(?:pagat\w+|preso|presa) (?:solo )?{_N}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\b(?:che|quanto|quale) (?:di )?(?:sconto|percentuale|ho risparmiato)|\bpercentual\w+", t):
        return []
    a, b = (_num(m[2]), _num(m["b"])) if "b" in m.re.groupindex else (_num(m[1]), _num(m[2]))
    return [f"{_euro(b)} − {_euro(a)} = {_euro(b - a)} in meno, uno sconto del {scritto((b - a) / b * 100, 1)}%"] if 0 < a < b else []


def _grammi_al_chilo(t: str) -> list[str]:
    """«350 grammi di prosciutto a 28 euro al chilo», senza altro: vuole il prezzo."""
    m = re.fullmatch(rf"{_N} ?(g|gr|grammi|etti|hg|kg|chili)(?: di [a-z ]{{2,30}})? a {_N}{_E}? (?:al|a|/) ?(chilo|kg|etto|hg)", t.strip(" ?!."))
    if not m:
        return []
    kg = _num(m[1]) * {"g": .001, "gr": .001, "grammi": .001, "etti": .1, "hg": .1}.get(m[2], 1)
    prezzo = _num(m[3]) * (10 if m[4] in ("etto", "hg") else 1)
    return [f"{scritto(kg, 3)} kg × {_euro(prezzo)} al chilo = {_euro(kg * prezzo)}"]


def _tante_righe(t: str) -> list[str]:
    """«Una pizza costa 7,50, quanto costano 6 pizze e 6 birre da 4 euro?»"""
    u = re.search(rf"\bun[oa]? ([a-z]{{3,14}}) (?:costa|viene|sta a|a) {_N}{_E}?", t)
    if not u or not re.search(r"\bquanto\b", t) or "%" in t:
        return []
    resto = t[u.end():]
    suo = re.search(rf"\b(\d{{1,3}}) ({re.escape(u[1][:-1])}[a-z]{{1,3}})\b(?! (?:da|a) \d)", resto)
    altre = re.findall(rf"\b(\d{{1,3}}) ([a-z]{{3,14}}) (?:da|a) {_N}", resto)
    if not suo or _numeri(t) != 2 + 2 * len(altre) or not altre:
        return []
    conti = [(int(suo[1]), suo[2], _num(u[2])), *((int(n), c, _num(p)) for n, c, p in altre)]
    return [" + ".join(f"{n} {c} × {_euro(p)}" for n, c, p in conti) + f" = {_euro(sum(n * p for n, _c, p in conti))}"]


def _quanto_dura(t: str) -> list[str]:
    """«In un pacco ci sono 24 merendine, ne mangiamo 3 al giorno, quanto durano?»"""
    g = _un_solo(r"\b(\d{1,4}) (?:[a-z]+ )?(al giorno|a settimana|alla settimana|al mese)\b", t)
    if not g or not int(g[1]) or not re.search(r"\b(?:quanto dur\w+|quant[ie] (?:giorni|settimane|mesi)|per quanto)\b", t) or re.search(r"%|€|\beuro\b|\bpagin\w+|\bkm\b|\bogni\b|\bpersone\b|\bin (?:due|tre|quattro|cinque)\b", t):
        return []
    q = _un_solo(r"\b(\d{1,5}) [a-z]{3,}", t[:g.start()] + " | " + t[g.end():])
    if not q or _numeri(t) != 2:
        return []
    n, che = int(q[1]) / int(g[1]), "giorni" if "giorno" in g[2] else "settimane" if "settimana" in g[2] else "mesi"
    return [f"{q[1]} diviso {g[1]} = {scritto(n, 1)}" + (f" {che}" if n == int(n) else f": bastano per {int(n)} {che} interi, e avanza qualcosa")] if n >= 1 else []


def _nato_nel(t: str, anno: int) -> list[str]:
    m = _un_solo(r"\b(?:nat[oa]|classe)(?: nel| del)? ((?:19|20)\d\d)\b", t)
    if not m or _numeri(t) != 1 or not re.search(r"\bquanti anni\b[^?]{0,20}\b(?:compi\w*|fa|fara|ha|ho|avra|avro)\b", t) or re.search(r"\bquando\b|\baveva|\bavevo", t):
        return []
    eta = anno - int(m[1])
    return [f"{anno} − {m[1]} = quest'anno compie {eta} anni; prima del compleanno ne ha {eta - 1}"] if 0 < eta < 125 else []


def _avevo_quando(t: str) -> list[str]:
    """«Mia figlia ha 8 anni e io 41, quanti anni avevo quando è nata?»"""
    m = re.search(r"\b(?:figli[oa]|nipote|fratell\w+|sorell\w+|bambin[oa]|lui|lei)\b(?: [a-z]+)? ha (\d{1,2})(?: anni)?\b[^.?!\d]{0,12}\bio(?: ne ho| ho)? (\d{1,3})\b[^.?!\d]{0,12}\bquanti anni avevo quando (?:e nat[oa]|l'ho avut[oa])", t)
    return [f"{m[2]} − {m[1]} = {int(m[2]) - int(m[1])} anni, o uno in meno secondo i mesi dei compleanni"] if m and _numeri(t) == 2 and int(m[2]) > int(m[1]) else []


def _km_per_giorni(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(km|chilometri|ore|minuti|euro|€) al giorno (?:per|in) (\d{{1,3}}) giorn[io]\b", t)
    if not m or _numeri(t) != 2 or re.search(r"\bsolo andata\b|\banda(?:ta|re) \d|\bora\b|\bin piu\b|%", t):
        return []
    a, n = _num(m[1]), int(m[3])
    return [f"{scritto(a)} × {n} giorni = {scritto(a * n)} {m[2]}"]


def _al_metro_quadro(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}(?: ?(?:m|metri)\b)?[^.?!\d]{{0,20}}\b(?:costa|a|viene|pago) {_N}{_E}? (?:al|a|/) ?(?:mq|metro quadr\w+|m2)\b", t)
    if not m or _numeri(t) != 3 or "%" in t:
        return []
    a, b, p = (_num(m[i]) for i in (1, 2, 3))
    return [f"{scritto(a)} × {scritto(b)} = {scritto(a * b)} mq; × {_euro(p)} = {_euro(a * b * p)}"]


def _a_testa_a_settimana(t: str) -> list[str]:
    n, e, s = _un_solo(r"\b(?:ho|abbiamo|siamo|per) (?:in )?(\d{1,2})(?: (?:figli|figlie|nipoti|bambini|ragazzi|persone|dipendenti))?\b(?! settiman)", t), _un_solo(rf"{_N}{_E} (?:a testa|ciascuno|l'uno|ognuno) (a settimana|alla settimana|al giorno|al mese)\b", t), _un_solo(r"\b(\d{1,2}) (settimane|giorni|mesi)\b", t)
    if not n or not e or not s or _numeri(t) != 3 or {"a settimana": "settimane", "alla settimana": "settimane", "al giorno": "giorni", "al mese": "mesi"}[e[2]] != s[2] or not re.search(r"\bquanto\b", t):
        return []
    return [f"{n[1]} × {_euro(_num(e[1]))} × {s[1]} {s[2]} = {_euro(int(n[1]) * _num(e[1]) * int(s[1]))}"]


def _quanti_ne_compro(t: str) -> list[str]:
    """«Con 50 euro quante confezioni da 3,49 compro?»"""
    m = re.search(rf"\bcon {_N}{_E}? quant[ie] [a-z]+(?: [a-z]+)? (?:da|a) {_N}{_E}?(?: l'un[oa])?\b(?! ?(?:g|gr|grammi|kg|ml|litri|cl|l|cm|persone|pezzi)\b)", t)
    if not m or _numeri(t) != 2 or not _num(m[2]) or _num(m[2]) > _num(m[1]):
        return []
    a, b = _num(m[1]), _num(m[2])
    n = int(a / b + 1e-9)
    return [f"{_euro(a)} diviso {_euro(b)}: {n}, per {_euro(n * b)}" + (f", e avanzano {_euro(a - n * b)}" if a - n * b > .004 else "")]


def _ognuno_del_pacco(t: str) -> list[str]:
    """«Un pacco di pannolini da 40 a 12,80, quanto costa ognuno?»"""
    m = re.search(rf"\b(?:pacco|confezione|scatola|cassa|cartone) di ([a-z]+) da (\d{{1,4}}) (?:a|costa|viene) {_N}{_E}?[^.?!\d]{{0,8}}\bquanto (?:costa|viene|pago|sono)\b", t)
    if not m or _numeri(t) != 2 or not int(m[2]):
        return []
    v = _num(m[3]) / int(m[2])
    return [f"{_euro(_num(m[3]))} diviso {m[2]} = {_euro(v) if v >= .1 else scritto(v, 3) + ' €'} l'uno"]


def _tre_per_due(t: str) -> list[str]:
    o = _un_solo(r"\b([2-6]) ?(?:x|per) ?([1-5])\b(?! ?(?:metri|m|cm)\b)", t)
    p = _un_solo(rf"\ba {_N}{_E}? (?:l'un[oa]|ciascun[oa]|cadaun[oa]|al pezzo)\b", t)
    if not o or not p or int(o[1]) <= int(o[2]):
        return []
    n = _un_solo(r"\b(\d{1,3}) [a-z]{3,}", t[max(o.end(), p.end()):]) or _un_solo(r"\b(\d{1,3}) (?!per\b)[a-z]{3,}", t[:min(o.start(), p.start())])
    if not n or _numeri(t) != 4:
        return []
    k, a, b, e = int(n[1]), int(o[1]), int(o[2]), _num(p[1])
    paga = k // a * b + k % a
    return [f"{k} pezzi con il {a}x{b}: se ne pagano {paga}, {paga} × {_euro(e)} = {_euro(paga * e)} invece di {_euro(k * e)}"]


def _ridotti_e_interi(t: str) -> list[str]:
    i, r = _un_solo(rf"\binter[oi](?: costa| a| e| viene)? {_N}", t) or _un_solo(rf"\badulti {_N}{_E}", t), _un_solo(rf"\bridott[oi](?: costa| a| e| viene)? {_N}", t) or _un_solo(rf"\bbambini {_N}{_E}", t)
    a, b = _un_solo(r"\b(\d{1,2}) adult[oi]\b", t), _un_solo(r"\b(\d{1,2}) (?:bambin[oi]|ragazz[oi]|anzian[oi]|student[ei])\b", t)
    if not i or not r or not a or not b or _numeri(t) != 4:
        return []
    x, y = int(a[1]) * _num(i[1]), int(b[1]) * _num(r[1])
    return [f"{a[1]} × {_euro(_num(i[1]))} + {b[1]} × {_euro(_num(r[1]))} = {_euro(x + y)}"]


def _vizio(t: str) -> list[str]:
    """«Ogni sigaretta costa 0,30, ne fumo 15 al giorno, quanto spendo al mese?»"""
    p, g = _un_solo(rf"\b(?:ogni|un|una|il|la) [a-z]+(?: al bar)? (?:costa|mi costa|viene) {_N}", t), _un_solo(r"\bne [a-z]+ (?:circa )?(\d{1,3}) (al giorno|a settimana|alla settimana)\b", t)
    q = re.search(r"\bquanto (?:spendo|mi costa|spendiamo|costa)[^?]{0,10} (al mese|all'anno|in un anno|in un mese|l'anno|a settimana)\b", t)
    if not p or not g or not q or _numeri(t) != 2 or g[2] != "al giorno" and "settimana" in q[1]:
        return []
    uno = _num(p[1]) * int(g[1])
    volte, che = ((30, "giorni") if "mese" in q[1] else (7, "giorni") if "settimana" in q[1] else (365, "giorni")) if g[2] == "al giorno" else (52, "settimane") if "ann" in q[1] else (52 / 12, "settimane")
    return [f"{g[1]} × {_euro(_num(p[1]))} = {_euro(uno)} {g[2]}; × {scritto(volte, 2)} {che} = {_euro(uno * volte)} {q[1]}"]


def _fette(t: str) -> list[str]:
    m = re.search(r"\b(?:mangiat\w+|pres\w+|tolt\w+) (\d{1,2}) (?:fette|pezzi|spicchi)\b[^.?!\d]{0,20}\b(?:da|di|in) (\d{1,2})\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bfrazion\w+|\bche parte\b|\bquant\w+ (?:ne )?(?:rest\w+|riman\w+|avanz\w+)", t) or int(m[1]) >= int(m[2]):
        return []
    a, b = int(m[2]) - int(m[1]), int(m[2])
    d = math.gcd(a, b)
    return [f"restano {a} fette su {b}: {a}/{b}" + (f", cioè {a // d}/{b // d}" if d > 1 else "") + " della pizza"[: 12 if "pizza" in t else 0]]


def _quota_dello_stipendio(t: str) -> list[str]:
    """«L'affitto è il 35% dello stipendio di 1600 euro, quanto è?»"""
    m = re.search(rf"\b(?:e|sono|vale|prende) (?:il |l'|circa il )?{_N} ?% (?:del|dello|della|dell'|di) ?[a-z ]{{3,25}}? (?:di|che e|da) {_N}{_E}\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bquant\w+\b", t) or re.search(r"\brest\w+|\briman\w+|\bin piu\b|\baument\w+|\bscont\w+", t):
        return []
    return [f"il {scritto(_num(m[1]))}% di {_euro(_num(m[2]))} = {_euro(_num(m[1]) * _num(m[2]) / 100)}"]


_META = {"mezzo": .5, "mezza": .5, "1/2": .5, "3/4": .75, "1/4": .25, "tre quarti": .75, "un quarto": .25}


def _ne_uso(t: str) -> list[str]:
    """«Ho 3/4 di litro di latte e ne uso 200 ml, quanto resta?»"""
    m = re.search(r"\bho (mezzo|3/4|1/4|1/2|tre quarti|un quarto)(?: di)? (litro|chilo|kg)\b[^.?!\d]{0,25}\bne (?:uso|prendo|consumo|tolgo|bevo) (\d{1,3}) ?(ml|g|gr|grammi)\b", t)
    if not m or len(re.findall(r"\d+(?:/\d)?", t)) != 1 + m[1][0].isdigit() or not re.search(r"\bquant\w+ (?:me )?(?:ne )?(?:mi )?(?:rest\w+|riman\w+|avanz\w+)", t):
        return []
    a, b = round(_META[m[1]] * 1000), int(m[3])
    u = "ml" if m[2] == "litro" else "g"
    return [f"{m[1]} di {m[2]} sono {a} {u}; {a} − {b} = {a - b} {u}"] if a >= b and (u == "ml") == (m[4] == "ml") else []


def _mese_piu_spese(t: str) -> list[str]:
    """«Affitto 750 euro più 80 di spese, quanto all'anno?»"""
    m = re.search(rf"\b(?:affitto|canone)\b[^.?!\d]{{0,20}}{_N}{_E}? (?:piu|e|\+) {_N}{_E}? (?:di |al mese di )?(?:spese|condominio|utenze)\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\ball'anno\b|\bin un anno\b|\bl'anno\b", t):
        return []
    a, b = _num(m[1]), _num(m[2])
    return [f"{_euro(a)} + {_euro(b)} = {_euro(a + b)} al mese; × 12 = {_euro(12 * (a + b))} all'anno, se anche le spese sono al mese"]


def _somma_di_righe(t: str) -> list[str]:
    """«Compro 2 biglietti da 45 euro e 2 da 30, quanto spendo?»"""
    m = re.search(rf"\b(\d{{1,3}}) ([a-z]{{3,16}}) (?:da|a) {_N}{_E}? e (\d{{1,3}}) (?:da|a) {_N}{_E}?", t)
    if not m or _numeri(t) != 4 or not re.search(r"\bquanto\b[^?]{0,15}\b(?:spend\w+|pag\w+|cost\w+|fa|viene|tutto)\b", t):
        return []
    a, p, b, q = int(m[1]), _num(m[3]), int(m[4]), _num(m[5])
    return [f"{a} × {_euro(p)} + {b} × {_euro(q)} = {_euro(a * p + b * q)}"]


def _quanti_km(t: str) -> list[str]:
    """«Consuma 5,5 litri per 100 km, quanti km con 40 litri?»"""
    c, l = _un_solo(rf"{_N} ?(?:litri|l) (?:per|ogni|ai|a|su|/) ?100 ?(?:km|chilometri)\b", t), _un_solo(rf"\bcon (?:un pieno di |un serbatoio da )?{_N} ?(?:litri|l)\b", t)
    if not c or not l or _numeri(t) != 3 or not _num(c[1]) or not re.search(r"\bquant\w+ (?:km|chilometri|strada)\b", t):
        return []
    a, b = _num(l[1]), _num(c[1])
    return [f"{scritto(a)} diviso {scritto(b)} × 100 = circa {scritto(a / b * 100, 0)} km"]


def _meta_piena(t: str) -> list[str]:
    m = re.search(rf"\b(?:da|di) {_N} litri (?:e |che e )?(?:pien[ao] (?:a |per )(?:la )?(meta|un terzo|un quarto|tre quarti|3/4|1/4)|(mezz[ao]) pien[ao])\b", t)
    if not m or not re.search(r"\bquant\w+\b", t) or len(re.findall(r"\d+(?:[.,/]\d+)*", t)) != 1 + bool(m[2] and m[2][0].isdigit()):
        return []
    f = {"meta": .5, "un terzo": 1 / 3, "un quarto": .25, "tre quarti": .75, "3/4": .75, "1/4": .25}.get(m[2] or "meta", .5)
    return [f"{scritto(_num(m[1]))} litri × {(m[2] or 'meta').replace('meta', 'metà')} = {scritto(_num(m[1]) * f)} litri"]


def _al_metro(t: str) -> list[str]:
    """«Un metro di stoffa costa 12 euro, 2 metri e mezzo?»"""
    m = re.search(rf"\bun (metro|chilo|litro)\b[^.?!\d]{{0,25}}\b(?:costa|viene|sta a|a) {_N}{_E}?[,;]? (?:e |quanto (?:costano|vengono|pago per|fanno) )?(\d{{1,3}}(?:,\d{{1,2}})?) (metri|chili|litri)( e mezzo)?\b", t)
    if not m or _numeri(t) != 2 or {"metro": "metri", "chilo": "chili", "litro": "litri"}[m[1]] != m[4]:
        return []
    n = _num(m[3]) + .5 * bool(m[5])
    return [f"{scritto(n)} {m[4]} × {_euro(_num(m[2]))} = {_euro(n * _num(m[2]))}"]


def _scatole_di_medicina(t: str) -> list[str]:
    """«30 giorni di medicina, una scatola ne ha 12, ne prendo 2 al giorno, quante scatole?»"""
    g, s, d = _un_solo(r"\b(\d{1,3}) giorni\b", t), _un_solo(r"\b(?:scatola|confezione|blister|pacco)\b[^.?!\d]{0,15}\b(?:ne ha|ha|da|contiene|ne contiene|ce ne sono) (\d{1,3})\b", t), _un_solo(r"\b(\d{1,2})(?: [a-z]+)? al giorno\b", t)
    if not g or not s or not d or _numeri(t) != 3 or not int(s[1]) or not re.search(r"\bquant[ei] (?:scatole|confezioni|blister|pacchi)\b", t):
        return []
    n = int(g[1]) * int(d[1])
    return [f"{g[1]} giorni × {d[1]} = {n}; diviso {s[1]} = {scritto(n / int(s[1]))}, quindi {math.ceil(n / int(s[1]))} da comprare"]


def _in_un_anno(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(cm|euro|€|kg|km|mm|litri|ore) (?:al|ogni) mese\b", t)
    if not m or _numeri(t) != 1 or "%" in t or not re.search(r"\bin un anno\b|\ball'anno\b", t) or re.search(r"\binteress\w+|\bgia\b|\bstipendio\b|\btredicesima\b|\bguadagn\w+", t):
        return []
    return [f"{scritto(_num(m[1]))} × 12 mesi = {scritto(_num(m[1]) * 12)} {m[2]}"]


def _metri_cubi(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:mq|metri quadr\w+|m2)\b[^.?!\d]{{0,20}}\balt\w+ {_N}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bmetri cubi\b|\bmc\b|\bm3\b|\bvolume\b", t):
        return []
    return [f"{scritto(_num(m[1]))} mq × {scritto(_num(m[2]))} m = {scritto(_num(m[1]) * _num(m[2]))} metri cubi"]


def _quante_ne_compro(t: str) -> list[str]:
    """«Se 3 penne costano 4,50 quante ne compro con 12 euro?»"""
    m = re.search(rf"\b(\d{{1,4}}) [a-z]+(?: [a-z]+)? (?:costano|vengono) {_N}{_E}?[^.?!\d]{{0,25}}\bquant[ie] ne (?:compro|prendo|posso comprare|posso prendere) con {_N}", t)
    if not m or _numeri(t) != 3 or not _num(m[2]):
        return []
    n, p, s = int(m[1]), _num(m[2]), _num(m[3])
    k = int(s / (p / n) + 1e-9)
    return [f"una costa {_euro(p / n)}; con {_euro(s)} ne compri {k}" + (f" e avanzano {_euro(s - k * p / n)}" if s - k * p / n > .004 else "")]


def _per_chilo_di_peso(t: str) -> list[str]:
    """«Il bambino pesa 12 kg, 0,5 ml per kg, quanti ml?»: solo il conto, la dose la decide il medico."""
    d, k = _un_solo(rf"{_N} ?(mg|ml) ?(?:per|/|al|a|ogni) ?(?:kg|chilo)\b", t), None
    if d:
        k = _un_solo(rf"{_N} ?(?:kg|chili)\b", t[:d.start()] + " | " + t[d.end():])
    if not d or not k or _numeri(t) != 2:
        return []
    return [f"{scritto(_num(d[1]))} {d[2]} × {scritto(_num(k[1]))} kg = {scritto(_num(d[1]) * _num(k[1]))} {d[2]}: è solo il conto, la dose e ogni quanto darla le dicono il medico o il foglietto"]


def _il_totale_da_una_quota(t: str) -> list[str]:
    m = re.search(rf"\b(?:il |l')?{_N} ?% (?:sono|e|corrisponde a|vale|fa) {_N}{_E}?\b[^.?!\d]{{0,25}}\b(?:totale|intero|100 ?%|tutto)\b", t)
    if not m or _numeri(t.replace("100%", "").replace("100 %", "")) != 2 or not _num(m[1]):
        return []
    return [f"{scritto(_num(m[2]))} diviso {scritto(_num(m[1]))} × 100 = {scritto(_num(m[2]) / _num(m[1]) * 100)}"]


def _che_percentuale_resta(t: str) -> list[str]:
    m = re.search(rf"\b(?:speso|usato|consumato|finito|fatto|letto) {_N}{_E}?(?: [a-z]+)? su {_N}\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bpercentual\w+[^?]{0,15}\b(?:rest\w+|riman\w+|manc\w+)", t) or not 0 < _num(m[1]) <= _num(m[2]):
        return []
    a, b = _num(m[1]), _num(m[2])
    return [f"{scritto(b)} − {scritto(a)} = {scritto(b - a)}, cioè resta il {scritto((b - a) / b * 100, 1)}%"]


def _debito_un_anno(t: str) -> list[str]:
    m = re.search(rf"\b(?:debito|prestito|presto|prestato|chiesto) (?:di )?{_N}{_E}? al {_N} ?% (?:annuo|all'anno|l'anno)\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bdopo un anno\b|\bfra un anno\b|\btra un anno\b", t):
        return []
    a, q = _num(m[1]), _num(m[2])
    return [f"interessi: il {scritto(q)}% di {_euro(a)} = {_euro(a * q / 100)}; in tutto {_euro(a * (1 + q / 100))}, se nel frattempo non hai pagato niente"]


def _eta_in_piu(t: str) -> list[str]:
    if m := re.search(r"\bho (\d{1,2}) anni (in piu|in meno) (?:di|del|della|dello) [a-z ]{3,25}? che (?:ne ha|ha) (\d{1,3})\b", t):
        v = int(m[3]) + int(m[1]) * (1 if m[2] == "in piu" else -1)
        return [f"{m[3]} {'+' if m[2] == 'in piu' else '−'} {m[1]} = hai {v} anni"] if _numeri(t) == 2 and v > 0 else []
    if m := re.search(r"\bha il (doppio|triplo) (?:dei miei anni|della mia eta)\b[^.?!\d]{0,10}\bio (?:ne )?ho (\d{1,2})\b", t):
        k = 2 if m[1] == "doppio" else 3
        return [f"{m[2]} × {k} = {int(m[2]) * k} anni"] if _numeri(t) == 1 else []
    if m := re.search(r"\b(?:tra|fra) (\d{1,2}) anni (?:avro|compiro|ne avro) (\d{1,3})\b", t):
        return [f"{m[2]} − {m[1]} = adesso hai {int(m[2]) - int(m[1])} anni"] if _numeri(t) == 2 and int(m[2]) > int(m[1]) else []
    return []


def _piu_l_uno(t: str) -> list[str]:
    """«4 gomme da 85 euro più 15 euro di montaggio l'una»"""
    m = re.search(rf"\b(\d{{1,3}}) ([a-z]{{3,16}}) (?:da|a) {_N}{_E}?(?: l'un[oa])? (?:piu|\+) {_N}{_E}? (?:di |per )(?:il |la )?[a-z]+ (?:l'un[oa]|ciascun[oa]|a [a-z]+)", t)
    if not m or _numeri(t) != 3:
        return []
    n, a, b = int(m[1]), _num(m[3]), _num(m[4])
    return [f"{_euro(a)} + {_euro(b)} = {_euro(a + b)} l'una; × {n} = {_euro(n * (a + b))}"]


def _rincaro(t: str) -> list[str]:
    """«La benzina è passata da 1,70 a 1,85, su 50 litri quanto spendo in più?»"""
    m = re.search(rf"\bda {_N}{_E}? a {_N}{_E}?\b", t)
    q = _un_solo(rf"\b(?:su|per|con) {_N} (litri|kg|chili|pezzi|kwh|metri cubi)\b", t)
    if not m or not q or _numeri(t) != 3 or not re.search(r"\bquanto\b[^?]{0,20}\bin (?:piu|meno)\b|\bquanto risparmio\b", t) or _IN_UN_ANNO.search(t) or "al mese" in t:
        return []
    a, b, k = _num(m[1]), _num(m[2]), _num(q[1])
    return [f"{_euro(abs(b - a))} {'in più' if b > a else 'in meno'} × {scritto(k)} {q[2]} = {_euro(abs(b - a) * k)}"] if a != b else []


def _primi_mesi(t: str) -> list[str]:
    """«29,90 al mese con i primi 3 mesi a 19,90, quanto il primo anno?»"""
    m = re.search(rf"{_N}{_E}? al mese\b[^.?!\d]{{0,20}}\bprimi (\d{{1,2}}) mesi (?:a|sono a|costano) {_N}", t)
    if not m or _numeri(t) != 3 or not re.search(r"\b(?:primo anno|in un anno|all'anno)\b", t) or int(m[2]) > 12:
        return []
    a, n, b = _num(m[1]), int(m[2]), _num(m[3])
    return [f"{n} × {_euro(b)} + {12 - n} × {_euro(a)} = {_euro(n * b + (12 - n) * a)} il primo anno"]


def _rate_piu_anticipo(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) rate (?:mensili )?(?:da|di) {_N}{_E}?", t)
    a = _un_solo(rf"{_N}{_E}? (?:di|come) (?:anticipo|acconto)\b|\b(?:anticipo|acconto) (?:di|da) {_N}", t)
    if not m or not a or _numeri(t) != 3 or "%" in t or not re.search(r"\b(?:in tutto|totale|quanto (?:costa|pago|spendo|viene))\b", t):
        return []
    n, r, x = int(m[1]), _num(m[2]), _num(a[1] or a[2])
    return [f"{n} × {_euro(r)} + {_euro(x)} = {_euro(n * r + x)}"]


def _acconto(t: str) -> list[str]:
    m = re.search(rf"\b(?:acconto|anticipo|caparra) (?:del |di )?{_N} ?% (?:su|di) {_N}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\b(?:manca|resta|rimane|saldo)\b", t):
        return []
    q, v = _num(m[1]), _num(m[2])
    return [f"acconto: il {scritto(q)}% di {_euro(v)} = {_euro(v * q / 100)}; restano {_euro(v * (1 - q / 100))}"]


def _ne_ho_usate(t: str) -> list[str]:
    """«Ho 8 ore di permesso, ne ho usate 3 e mezza, quante ne restano?»"""
    m = re.search(rf"\b(?:ho|avevo|abbiamo|avevamo) {_N} ([a-z]+)\b[^.?!\d]{{0,25}}\bne (?:ho|abbiamo) (?:gia )?(?:usat\w|fatt\w|pres\w|mangiat\w|dat\w|pers\w|spes\w|vendut\w|regalat\w|lett\w|bevut\w) {_N}( e mezz[ao])?\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bquant\w+ (?:me )?(?:ne )?(?:mi )?(?:rest\w+|riman\w+|manc\w+|avanz\w+|ho ancora)", t):
        return []
    a, b = _num(m[1]), _num(m[3]) + .5 * bool(m[4])
    return [f"{scritto(a)} − {scritto(b)} = {scritto(a - b)} {m[2]}"] if a >= b else []


def _tanti_soldi_in(t: str) -> list[str]:
    """«Mille euro in 7 persone»: una frase cosi' corta vuole solo la divisione."""
    m = re.fullmatch(rf"(?:dividere |dividi )?(?:{_N}|(mille|cento|duemila|cinquecento)){_E} (?:in|tra|fra|per) (\d{{1,3}}) (?:persone|amici|fratelli|figli|soci|colleghi)", t.strip(" ?!."))
    if not m or not int(m[3]):
        return []
    a = _num(m[1]) if m[1] else {"mille": 1000, "cento": 100, "duemila": 2000, "cinquecento": 500}[m[2]]
    return [f"{_euro(a)} diviso {m[3]} = {_euro(a / int(m[3]))} a testa"]


def _piu_spedizione(t: str) -> list[str]:
    m = re.search(rf"{_N}{_E} (?:[a-z]+ ){{0,2}}(?:scontat\w+ del|con lo sconto del|meno il|con il) {_N} ?%[^.?!\d]{{0,12}}\b(?:piu|e) {_N}{_E}? (?:di |per )(?:la )?(?:spedizione|consegna|trasporto|montaggio)\b", t)
    if not m or _numeri(t) != 3:
        return []
    a, q, s = (_num(m[i]) for i in (1, 2, 3))
    return [f"{_euro(a)} meno il {scritto(q)}% = {_euro(a * (1 - q / 100))}; più {_euro(s)} = {_euro(a * (1 - q / 100) + s)}"]


def _insieme(t: str) -> list[str]:
    """«Ada ha 3 anni più di Leo e insieme ne hanno 27», «mazza e palla costano 1,10 in tutto, la mazza 1 euro più della palla», «Ada ha il doppio degli anni di Leo e insieme ne hanno 27»."""
    s = _un_solo(rf"\b(?:insieme|in tutto|in totale|la somma)(?: (?:dell[ae] loro eta|delle eta|dei due))? (?:(?:ne|si|ci) )?(?:hanno|fanno|costano|pesano|e|fa|abbiamo|pagano|spendono) {_N}|\b(?:hanno|fanno|costano|pesano|abbiamo|spendono) {_N}{_E}?(?: anni| chili| kg)? (?:insieme|in tutto|in totale)\b", t)
    if not s or not re.search(r"\bquant\w+\b|\bche eta\b", t) or re.search(r"\b(?:tre|3) (?:amic|fratell|sorell|figl|ragazz|person)\w+|\bfra \d+ anni\b|\bmeno\b", t):
        return []
    tutto = _num(s[1] or s[2])
    v = re.findall(r"\bil (doppio|triplo|quadruplo)\b", t)
    d = _un_solo(rf"{_N}{_E}?(?: anni| chili| kg| caramelle| figurine| libri)? (?:in )?(?:piu|di piu) (?:di|del|della|dell'|dei|delle|rispetto)", t)
    if len(v) == 1 and not d and _numeri(t) == 1:
        k = {"doppio": 2, "triplo": 3, "quadruplo": 4}[v[0]]
        return [f"uno è {k} volte l'altro e insieme fanno {scritto(tutto)}: {scritto(tutto)} diviso {k + 1} = {scritto(tutto / (k + 1))} il più piccolo, {scritto(tutto * k / (k + 1))} il più grande"]
    if d and not v and _numeri(t) == 2 and _num(d[1]) < tutto:
        piu = _num(d[1])
        a, b = (tutto + piu) / 2, (tutto - piu) / 2
        return [f"({scritto(tutto)} + {scritto(piu)}) diviso 2 = {scritto(a)} il più grande, {scritto(b)} il più piccolo: insieme {scritto(tutto)}, differenza {scritto(piu)}"]
    return []


_REGOLE = (_ne_uso, _mese_piu_spese, _somma_di_righe, _quanti_km, _meta_piena, _al_metro, _scatole_di_medicina, _in_un_anno, _metri_cubi, _quante_ne_compro, _per_chilo_di_peso, _il_totale_da_una_quota, _che_percentuale_resta, _debito_un_anno,
           _eta_in_piu, _piu_l_uno, _rincaro, _primi_mesi, _rate_piu_anticipo, _acconto, _ne_ho_usate, _tanti_soldi_in, _piu_spedizione,
           _quanto_manca, _in_tanti, _km_al_litro, _battiscopa, _latte_di_vernice, _rata_per_anni, _sconto_avuto, _grammi_al_chilo, _tante_righe, _quanto_dura, _avevo_quando, _km_per_giorni, _al_metro_quadro, _a_testa_a_settimana,
           _quanti_ne_compro, _ognuno_del_pacco, _tre_per_due, _ridotti_e_interi, _vizio, _fette, _quota_dello_stipendio)


# Una cosa in piu' che il conto non sa: «ma uno paga solo l'acqua», «ne ho gia' una scatola», «se la quarta e' gratis», «piu' iva», «con una finestra»
_ALTRO = re.compile(r"\bma\b|\bpero\b|\btranne\b|\bgratis\b|\bgia\b|\biva\b|\bfinestr\w+|\btredicesima\b|\bescluso\b|\besclus[aei]\b|\bsolo l[a']|\bun altro\b|\bun'altra\b|\baltr[ie]\b|\bogni due\b|\bil doppio (?!dei miei)|\bse ne\b|\bse un\w*\b")
_IN_UN_ANNO = re.compile(r"\b(?:in un anno|all'anno|l'anno)\b")


def fatti(t: str, anno: int = 0) -> list[str]:
    if note := _insieme(t):
        return note
    if _ALTRO.search(re.sub(r"\b(?:ne ho|gia)(?: gia)? (?:usat|fatt|pres|mangiat|dat|pers|spes|vendut|regalat|lett|bevut)\w", " ", t)):
        return []
    for regola in _REGOLE:
        if note := regola(t):
            return note
    return _nato_nel(t, anno or datetime.now(ZoneInfo("Europe/Rome")).year)
