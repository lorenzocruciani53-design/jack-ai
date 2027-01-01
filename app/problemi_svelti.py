"""Ancora problemi di tutti i giorni gia' risolti accanto alla domanda (1/1/2027): quanto all'ora, quanto mi resta tolte le spese, quanti litri con 40 euro, quanti interessi in una rata, quattro operai e tre, la media se prendo 5.

Come in problemi_brevi.py (che li chiama per ultimi): ogni regola conta i numeri della domanda, e se ne avanza uno tace."""
from __future__ import annotations

import math
import re

from .conti_detti import _N, _num, scritto
from .conti_pratici import _euro, _numeri, _un_solo

_E = r"(?: ?(?:€|euro))"
_FRAZIONI = {"meta": (1, 2), "mezzo": (1, 2), "un quarto": (1, 4), "1 quarto": (1, 4), "tre quarti": (3, 4), "3 quarti": (3, 4), "un terzo": (1, 3), "1 terzo": (1, 3), "due terzi": (2, 3), "2 terzi": (2, 3)}


def _all_ora(t: str) -> list[str]:
    s, o = _un_solo(rf"{_N}{_E}", t), _un_solo(r"\b(\d{1,4}) ore\b", t)
    if not s or not o or _numeri(t) != 2 or not int(o[1]) or not re.search(r"\bquant\w+ (?:\w+ ){0,3}(?:all'ora|l'ora|a ora|per ora|ogni ora)\b|\bpaga oraria\b", t) \
            or re.search(rf"{_N}{_E} (?:l'|all'|a |per )ora\b|\b(?:a|alla|ogni|per) settimana\b|\bal giorno\b|\bsettimanali\b", t):   # «1400 al mese per 40 ore a settimana» e' un altro conto
        return []
    return [f"{_euro(_num(s[1]))} diviso {o[1]} ore = {_euro(_num(s[1]) / int(o[1]))} all'ora"]


_SPESE = r"affitto|mutuo|bollett[ae]|spesa|luce|gas|acqua|internet|telefono|macchina|auto|benzina|assicurazione|palestra|rata|rate|condominio|abbonament[oi]|cibo|uscite|svago|trasporti|scuola|asilo|mensa|finanziamento|treno|autobus|farmacia|regali|extra"


def _mi_resta(t: str) -> list[str]:
    """«Affitto 650, bollette 120, spesa 300, guadagno 1400, quanto mi resta?»"""
    dentro = list(re.finditer(rf"\b(?:guadagno|prendo|stipendio|stipendio di|entrate|entrate di|ho uno stipendio di|busta paga di|pensione|pensione di)(?: e di| netto di| netto)? {_N}", t)) or list(re.finditer(rf"\b(?:ho preso|prendo|guadagno|ho|entrano) {_N}{_E}? di (?:stipendio|pensione|busta paga)\b", t))
    fuori = list(re.finditer(rf"\b({_SPESE})(?: (?:di|da|a|e|sono|costa))? {_N}|{_N}{_E}? (?:di|per) (?:l'|il |la |le |lo )?({_SPESE})\b", t))
    if len(dentro) != 1 or len(fuori) < 2 or _numeri(t) != 1 + len(fuori) or not re.search(r"\bquanto (?:mi |ci )?(?:resta|rimane|avanza)\b|\bquanto posso (?:mettere da parte|risparmiare)\b|\bquanto riesco a risparmiare\b", t) or re.search(r"\bsettiman\w+|\bogni (?:due|tre|2|3)\b|\ball'anno\b|\bl'anno\b|\bin (?:due|2|tre|3|4)\b", t):
        return []
    spese = [_num(m[2] or m[3]) for m in fuori]
    s = _num(dentro[0][1])
    resta = s - sum(spese)
    return [f"spese: {' + '.join(scritto(x) for x in spese)} = {_euro(sum(spese))}; {_euro(s)} meno {_euro(sum(spese))} = " + (f"restano {_euro(resta)}" if resta >= 0 else f"mancano {_euro(-resta)}")]


def _litri_con(t: str) -> list[str]:
    p = _un_solo(rf"\b(?:a|costa|sta a|e a) {_N}{_E}?(?: al| a) litro", t)
    q = _un_solo(rf"\b(?:metto|faccio|ho|con|per|metti|mettendo) {_N}{_E}", t)
    if not p or not q or _numeri(t) != 2 or not _num(p[1]) or not re.search(r"\bquanti litri\b", t):
        return []
    return [f"{_euro(_num(q[1]))} diviso {scritto(_num(p[1]))} € al litro = {scritto(_num(q[1]) / _num(p[1]), 1)} litri"]


def _insieme_faremo(t: str) -> list[str]:
    a = _un_solo(r"\bho (\d{1,3})(?: anni)?\b", t)
    b = _un_solo(r"\b(?:mi[ao]|suo|sua|lei|lui) (?:\w+ )?(?:ne ha )?(\d{1,3})\b", t)
    c = _un_solo(r"\b(?:faremo|avremo|faremo insieme|avremo insieme|fare|avere) (\d{1,3})\b", t)
    if not (a and b and c) or _numeri(t) != 3 or "insieme" not in t or not re.search(r"\b(?:tra|fra) quanti anni\b|\bquando\b", t):
        return []
    oggi, tot = int(a[1]) + int(b[1]), int(c[1])
    return [f"oggi insieme fate {oggi} anni, e ogni anno che passa ne aggiunge 2: ({tot} − {oggi}) diviso 2 = fra {scritto((tot - oggi) / 2)} anni"] if tot > oggi else []


def _quanto_duro(t: str) -> list[str]:
    m = _un_solo(rf"\b(?:ho|abbiamo|restano|rimangono|ho ancora) {_N}{_E}?", t)
    g = _un_solo(rf"\b(?:spendo|spendiamo|uso|usiamo|consumo|mangio|bevo) {_N}{_E}?(?: \w+)? (al giorno|ogni giorno|alla settimana|ogni settimana|al mese|ogni mese)", t)
    if not m or not g or _numeri(t) != 2 or not _num(g[1]) or not re.search(r"\bquant\w+ (?:giorni|settimane|mesi|tempo)\b|\bquanto (?:dur\w+|mi dur\w+|ci dur\w+|mi bastano|resisto|vado avanti)\b", t):
        return []
    v = _num(m[1]) / _num(g[1])
    unita = {"giorno": ("giorno", "giorni"), "settimana": ("settimana", "settimane"), "mese": ("mese", "mesi")}[g[2].split()[-1]]
    n = math.floor(v + 1e-9)
    avanza = _num(m[1]) - n * _num(g[1])
    return [f"{scritto(_num(m[1]))} diviso {scritto(_num(g[1]))} = {scritto(v)}: bastano per {n} {unita[n != 1]}" + (f" e avanzano {scritto(avanza)}" if avanza > 1e-6 else "")]


def _conto_diviso(t: str) -> list[str]:
    """«3 pizze da 8,50 e 4 birre da 5, diviso 4»"""
    voci = list(re.finditer(rf"\b(\d{{1,3}}) [a-z]{{3,14}}(?: [a-z]{{4,12}})? (?:da|a) {_N}{_E}?", t))
    n = _un_solo(r"\b(?:diviso|diviso in|diviso per|in|siamo in|siamo|divisi in|da dividere in) (\d{1,3})\b(?! ?(?:€|euro|rate|mesi))", t)
    if len(voci) < 2 or not n or int(n[1]) < 2 or _numeri(t) != 2 * len(voci) + 1 or not re.search(r"\bdivi\w+\b|\ba testa\b|\bciascun\w*\b|\ba persona\b", t) or re.search(r"\bscont\w+|\bcoperto\b|\bmancia\b|\btranne\b|\bma\b", t):
        return []
    tot = sum(int(m[1]) * _num(m[2]) for m in voci)
    return [f"{' + '.join(f'{m[1]} × {scritto(_num(m[2]))}' for m in voci)} = {_euro(tot)}; diviso {n[1]} = {_euro(tot / int(n[1]))} a testa"]


def _interessi_rata(t: str) -> list[str]:
    r = _un_solo(rf"\b(?:rata|rate)(?: mensil[ei])? (?:da|di) {_N}{_E}?|{_N}{_E}? (?:al mese|di rata)\b", t)
    n = _un_solo(r"\b(?:per|in) (\d{1,3}) (mesi|rate|anni)\b", t)
    p = _un_solo(rf"\b(?:auto|macchina|moto|prestito|finanziamento|telefono|divano|cucina|acquisto|cifra|importo|prezzo)\b(?: \w+)? (?:da|di) {_N}{_E}?|\b(?:costa|vale|costava) {_N}{_E}?", t)
    if not (r and n and p) or _numeri(t) != 3 or not re.search(r"\binteress\w+|\bquanto (?:pago )?(?:in piu|di piu)\b|\bin tutto\b", t) or re.search(r"\banticip\w+|\bmaxirata\b|\bacconto\b|\btasso\b|%", t):
        return []
    rata, mesi, prezzo = _num(r[1] or r[2]), int(n[1]) * (12 if n[2] == "anni" else 1), _num(p[1] or p[2])
    tot = rata * mesi
    return [f"{scritto(rata)} × {mesi} = {_euro(tot)} in tutto; meno {_euro(prezzo)} = {_euro(tot - prezzo)} di interessi e spese, il {scritto((tot - prezzo) / prezzo * 100, 1)}% in più"] if tot > prezzo > 0 else []


def _uno_mette_di_piu(t: str) -> list[str]:
    m = _un_solo(rf"\b(?:due (?:amic\w+|person\w+|fratelli|sorelle)|in (?:due|2)|(?:2) (?:amic\w+|person\w+|fratelli|sorelle))\b[^.?!\d]{{0,40}}{_N}{_E}?", t)
    d = _un_solo(rf"\b(?:uno|una|io) (?:mett[eo]|pag[ao]|da) {_N}{_E}? (?:in )?(?:piu|di piu)", t)
    if not m or not d or not re.search(r"\bdivid\w+|\bquanto\b", t) or _numeri(t) - len(re.findall(r"\b2 (?:amic|person|fratell|sorell)|\bin 2\b", t)) != 2:
        return []
    a, b = _num(m[1]), _num(d[1])
    return [f"({scritto(a)} + {scritto(b)}) diviso 2 = {_euro((a + b) / 2)} chi mette di più, {_euro((a - b) / 2)} l'altro"] if a > b else []


def _quanti_contenitori(t: str) -> list[str]:
    m = re.search(rf"\bquant[ie] (barattoli|bottiglie|taniche|sacchi|confezioni|scatole|secchi|damigiane|vasetti|pacchi|latte|bidoni|buste|bustine|flaconi|lattine) (?:da|di) {_N} ?(litri|l|kg|chili|ml|cl|g|grammi|mq|metri)\b[^.?!\d]{{0,40}}{_N} ?(litri|l|kg|chili|ml|cl|g|grammi|mq|metri)\b", t)
    if not m or _numeri(t) != 2 or not _num(m[2]):
        return []
    quanto = {"litri": ("v", 1000), "l": ("v", 1000), "cl": ("v", 10), "ml": ("v", 1), "kg": ("p", 1000), "chili": ("p", 1000), "g": ("p", 1), "grammi": ("p", 1), "mq": ("a", 1), "metri": ("m", 1)}
    (ta, a), (tb, b) = quanto[m[3]], quanto[m[5]]
    if ta != tb:
        return []
    v = _num(m[4]) * b / (_num(m[2]) * a)
    return [f"{scritto(_num(m[4]))} {m[5]} diviso {scritto(_num(m[2]))} {m[3]} = {scritto(v)}: " + (f"servono {math.ceil(v - 1e-9)} {m[1]}" if v > math.floor(v + 1e-9) + 1e-9 else f"bastano {scritto(v)} {m[1]}, senza avanzi")]


def _ogni_ora(t: str) -> list[str]:
    m = _un_solo(rf"\b(?:perde|consuma|produce|fa|scarica|riempie|butta) {_N} ?(litri|ml|gocce|pezzi|kwh|watt|metri cubi|copie|pagine) (?:all'|l'|ogni |al |alla )(ora|minuto|giorno)\b", t)
    d = re.findall(r"\b(?:in|ogni) (?:una |un |tutta la |tutto il )?(ora|giorno|settimana|mese|anno)\b|\bal (giorno|mese)\b|\balla (settimana)\b|\ball'(anno)\b", t)
    d = [next(g for g in x if g) for x in d if any(x)]
    if not m or _numeri(t) != 1 or not re.search(r"\bquant\w+\b", t):
        return []
    dopo = [x for x in d if x != m[3]]
    ore = {"minuto": 1 / 60, "ora": 1, "giorno": 24, "settimana": 168, "mese": 720, "anno": 8760}
    if len(dopo) != 1 or ore[dopo[0]] <= ore[m[3]]:
        return []
    volte = round(ore[dopo[0]] / ore[m[3]], 6)
    return [f"{scritto(_num(m[1]))} × {scritto(volte)} = {scritto(_num(m[1]) * volte)} {m[2]} in {'un' if dopo[0] in ('giorno', 'mese', 'anno') else 'una'} {dopo[0]}" + (" (di 30 giorni)" if dopo[0] == "mese" else "")]


def _pieno_a(t: str) -> list[str]:
    n = _un_solo(rf"\b(?:serbatoio|cisterna|botte|tanica|damigiana|vasca|piscina|bidone|contenitore)\b[^.?!\d]{{0,20}}\bda {_N} ?(litri|l)\b", t)
    f = re.findall(r"\b(?:pien[oa]|riempit[oa]|resta|rimane|sta|e|segna|ce n'e) (?:a|per|circa a|fino a|solo a)? ?((?:tre|3|un|1) quart[oi]|3/4|1/4|(?:due|2) terzi|2/3|(?:un|1) terzo|1/3|meta|mezzo)\b", t)
    if not n or len(f) != 1 or not re.search(r"\bquant\w+\b", t):
        return []
    a, b = _FRAZIONI.get(f[0]) or tuple(int(x) for x in f[0].split("/"))
    if _numeri(re.sub(r"\b\d(?:/\d| quart[oi]| terz[oi])\b", " ", t)) != 1:
        return []
    v = _num(n[1]) * a / b
    return [f"{a}/{b} di {scritto(_num(n[1]))} litri = {scritto(v)} litri dentro; per riempirlo ne mancano {scritto(_num(n[1]) - v)}"]


def _meno_operai(t: str) -> list[str]:
    """«Se 4 operai ci mettono 6 giorni, 3 operai quanti?»: meno gente, piu' tempo."""
    m = re.search(r"\b(?:se )?(?:in )?(\d{1,3}) (operai|persone|muratori|imbianchini|pittori|amici|contadini|braccianti|macchine|rubinetti|pompe|stampanti|giardinieri|ragazzi) (?:ci mettono|ci mettiamo|impiegano|finiscono(?: \w+){0,3} in|fanno(?: \w+){1,3} in|riempiono(?: \w+){1,3} in) (\d{1,3}) (giorni|ore|minuti|settimane)\b", t)
    if not m or _numeri(t) != 3:
        return []
    k = re.search(rf"\b(\d{{1,3}})(?: {m[2]})?\b", t[m.end():])
    if not k or not int(k[1]) or not re.search(r"\bquant\w+\b", t) or t[m.end():][k.end():].lstrip().startswith(m[4]):
        return []
    tot = int(m[1]) * int(m[3])
    return [f"il lavoro è {m[1]} × {m[3]} = {tot} {m[4]} di una persona sola" .replace("di una persona sola", "per uno solo") + f"; diviso {k[1]} = {scritto(tot / int(k[1]))} {m[4]}, se lavorano tutti allo stesso ritmo"]


def _media_se_prendo(t: str) -> list[str]:
    m = _un_solo(rf"\b(?:ho|media (?:del|di)|media e|ho la media del|ho una media di) {_N}(?: di media)?\b", t)
    n = _un_solo(r"\b(?:con|su|in|di) (\d{1,2}) (?:voti|esami|verifiche|interrogazioni|compiti)\b", t)
    p = _un_solo(rf"\bse (?:prendo|prendessi|all'esame prendo|al prossimo prendo) (?:un |un altro )?{_N}\b", t)
    if not (m and n and p) or _numeri(t) != 3 or "media" not in t:
        return []
    k = int(n[1])
    v = (_num(m[1]) * k + _num(p[1])) / (k + 1)
    return [f"({scritto(_num(m[1]))} × {k} + {scritto(_num(p[1]))}) diviso {k + 1} = {scritto(v)}"]


def _pezzo_di_un_chilo(t: str) -> list[str]:
    p = _un_solo(rf"\b(?:1|un) (?:kg|chilo)\b(?: di \w+)? (?:costa|viene|sta|a|sta a) {_N}{_E}?", t)
    q = _un_solo(r"\b(\d{2,4}) ?(?:g|gr|grammi)\b", t)
    if not p or not q or _numeri(t) != 2 + bool(re.search(r"\b1 (?:kg|chilo)\b", t)) or not re.search(r"\bquanto\b|\bprezzo\b", t):
        return []
    return [f"{q[1]} grammi a {scritto(_num(p[1]))} € al kg = {_euro(_num(p[1]) * int(q[1]) / 1000)}"]


def _frazione_letta(t: str) -> list[str]:
    """«Ho letto 3/5 di un libro di 350 pagine, quante me ne mancano?»"""
    m = re.search(rf"\b(?:letto|fatto|percorso|speso|usato|studiato|mangiato|venduto|finito|camminato|corso|pagato|bevuto) (?:gia |i |gli )?(\d{{1,2}})/(\d{{1,2}})\b[^.?!\d]{{0,40}}?\b(?:di|da|su|dei|dei miei|del mio) ?(?:\w+ )?{_N}", t)
    if not m or not 0 < int(m[1]) < int(m[2]) or _numeri(t.replace(f"{m[1]}/{m[2]}", " ")) != 1 or not re.search(r"\bquant\w+\b", t):
        return []
    n = _num(m[3])
    v = n * int(m[1]) / int(m[2])
    return [f"{m[1]}/{m[2]} di {scritto(n)} = {scritto(v)}; ne mancano {scritto(n - v)}"]


_REGOLE = (_all_ora, _mi_resta, _litri_con, _insieme_faremo, _quanto_duro, _conto_diviso, _interessi_rata, _uno_mette_di_piu, _quanti_contenitori, _ogni_ora, _pieno_a, _meno_operai, _media_se_prendo, _pezzo_di_un_chilo, _frazione_letta)


def fatti(t: str) -> list[str]:
    for regola in _REGOLE:
        if note := regola(t):
            return note
    return []
