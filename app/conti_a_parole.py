"""Altri conti detti a parole, gia' fatti accanto alla domanda (1/1/2027): uno paga solo 10 e gli altri?, quanto prendo al mese, in che anno sono nato, 240 e' quanto per cento di 800, da 36 a 42 che aumento e',
1000 euro in parti 2 a 3, il trapezio, le ore da lunedi' alle 9 a mercoledi' alle 17, due caffe' al giorno per un anno.

Come in problemi_svelti.py: ogni regola conta i numeri della domanda, e se ne avanza uno tace."""
from __future__ import annotations

import re

from .conti_detti import _N, _num, scritto
from .conti_pratici import _euro, _numeri, _un_solo

_E = r"(?: ?(?:€|euro))"
_GIORNI = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_G = "|".join(_GIORNI)


def _uno_paga_solo(t: str) -> list[str]:
    n = _un_solo(r"\b(?:siamo|eravamo|saremo) (?:in )?(\d{1,2})\b", t)
    p = _un_solo(rf"\b(?:uno|una|un amico|un'amica|mio \w+|mia \w+)(?: di noi)? (?:paga|mette|da|ha|puo mettere|puo dare|ha messo|ha pagato)(?: solo| solamente| soltanto| gia)? {_N}{_E}?", t)
    c = _un_solo(rf"\b(?:conto|totale|spesa|cena|pranzo)(?: e| di| totale| viene| e di| era| era di)* {_N}{_E}?", t)
    if not (n and p and c) or _numeri(t) != 3 or not re.search(r"\bquanto (?:pagano|mettono|tocca|devono \w+|paghiamo|viene a testa|a testa)\b", t):
        return []
    persone, tolto, conto = int(n[1]), _num(p[1]), _num(c[1])
    if persone < 3 or tolto >= conto:
        return []
    return [f"{_euro(conto)} meno {_euro(tolto)} = {_euro(conto - tolto)}, diviso gli altri {persone - 1} = {_euro((conto - tolto) / (persone - 1))} a testa"]


def _paga_al_mese(t: str) -> list[str]:
    o, g, e = _un_solo(r"\b(\d{1,2}) ore al giorno\b", t), _un_solo(r"\b(\d) giorni(?: a(?:lla)? settimana)?\b", t), _un_solo(rf"\b{_N}{_E}? (?:l'ora|all'ora|a ora|orari)\b", t)
    if not (o and g and e) or _numeri(t) != 3 or not re.search(r"\bquanto (?:\w+ ){0,3}(?:al|in un) mese\b", t) or not 0 < int(g[1]) <= 7:
        return []
    ore = int(o[1]) * int(g[1]); sett = ore * _num(e[1])
    return [f"{ore} ore a settimana × {_euro(_num(e[1]))} = {_euro(sett)} a settimana; in un mese ci sono in media 4,33 settimane (52 : 12), quindi circa {_euro(round(sett * 52 / 12))} al mese lordi, se la paga oraria è lorda"]


def _anno_di_nascita(t: str) -> list[str]:
    a, y = _un_solo(r"\bh[ao] (\d{1,3}) anni\b", t), _un_solo(r"\bnel ((?:19|20)\d\d)\b", t)
    if not (a and y) or _numeri(t) != 2 or not re.search(r"\b(?:in )?che anno (?:sono|e) nat[oa]\b|\bquando (?:sono|e) nat[oa]\b", t):
        return []
    n = int(y[1]) - int(a[1])
    return [f"chi ha {a[1]} anni nel {y[1]} è del {n} se il compleanno di quell'anno è già passato, del {n - 1} se deve ancora arrivare"]


def _quanto_per_cento(t: str) -> list[str]:
    m = re.search(rf"\b{_N}{_E}? (?:e |sono |che )?(?:quanto|a quanto|che|quale|il quanto) ?(?:per cento|percento|%|percentuale)(?: e| sono)? (?:di|su|rispetto a) {_N}{_E}?(?=$| ?[?.])", t)
    if not m or _numeri(t) != 2 or not _num(m[2]):
        return []
    a, b = _num(m[1]), _num(m[2])
    return [f"{scritto(a)} diviso {scritto(b)} × 100 = {scritto(100 * a / b, 2)}%"]


def _da_a(t: str) -> list[str]:
    m = re.search(rf"\bda {_N}{_E}? a {_N}{_E}?\b", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bche (?:aumento|calo|differenza|percentuale|diminuzione|variazione|rincaro|sconto)\b|\b(?:aumento|calo|variazione|differenza|rincaro) (?:in )?(?:percentuale|per cento|percento)\b|\bdi quanto (?:e )?(?:aumentat|salit|sces|calat|diminuit)\w+", t):
        return []
    a, b = _num(m[1]), _num(m[2])
    if not a or a == b or re.search(r"\b(?:or[ae]|minuti|anni|gradi|taglia|km|metri)\b", t):
        return []
    return [f"da {scritto(a)} a {scritto(b)}: {'+' if b > a else '−'}{scritto(abs(b - a))}, cioè {'un aumento' if b > a else 'un calo'} del {scritto(100 * abs(b - a) / a, 2)}% (si divide per il numero di partenza)"]


def _in_parti(t: str) -> list[str]:
    m = re.search(r"\b(?:in parti|in proporzione|in rapporto|nel rapporto|in proporzione di|in quote)(?: di)? (\d{1,3}) (?:a|e) (\d{1,3})\b", t)
    s = _un_solo(rf"\b(?:divid\w+|ripart\w+|spartir\w+|dividere) {_N}{_E}?", t)
    if not m or not s or _numeri(t) != 3 or not int(m[1]) or not int(m[2]):
        return []
    a, b, x = int(m[1]), int(m[2]), _num(s[1])
    dire = _euro if re.search(r"€|\beuro\b", t) else scritto
    return [f"{a} + {b} = {a + b} parti, da {dire(x / (a + b))} l'una: {dire(x * a / (a + b))} e {dire(x * b / (a + b))}"]


def _trapezio(t: str) -> list[str]:
    b, h = _un_solo(rf"\bbasi (?:di |da )?{_N}(?: ?(?:cm|m|metri))? e (?:di )?{_N}", t), _un_solo(rf"\balt(?:ezza|o)(?: di| e)? {_N}", t)
    if "trapezio" not in t or not b or not h or _numeri(t) != 3 or not re.search(r"\b(?:area|superficie)\b", t):
        return []
    x, y, z = _num(b[1]), _num(b[2]), _num(h[1])
    return [f"area del trapezio = ({scritto(x)} + {scritto(y)}) × {scritto(z)} : 2 = {scritto((x + y) * z / 2)}"]


def ore_fra_giorni(t: str) -> list[str]:
    m = re.search(rf"\bda(?:l|lla)? ({_G}) (?:alle|all'|a) ?(\d{{1,2}})(?:[:.](\d\d))? (?:al|alla|a|fino a|fino al|fino alla) ({_G}) (?:alle|all'|a) ?(\d{{1,2}})(?:[:.](\d\d))?\b", t)
    if not m or not re.search(r"\bquant[eo] (?:ore|tempo)\b", t) or len(re.findall(r"\d+", t)) != sum(1 for i in (2, 3, 5, 6) if m[i]):
        return []
    h1, h2, m1, m2 = int(m[2]), int(m[5]), int(m[3] or 0), int(m[6] or 0)
    if max(h1, h2) > 24 or max(m1, m2) > 59:
        return []
    minuti = (_GIORNI.index(m[4]) - _GIORNI.index(m[1])) % 7 * 1440 + (h2 - h1) * 60 + m2 - m1
    minuti += 7 * 1440 if minuti <= 0 else 0
    o, r = divmod(minuti, 60)
    return [f"da {m[1]} a {m[4]}, con le ore dette, passano {o} ore" + (f" e {r} minuti" if r else "") + f" in tutto (notti comprese)"]


def _ogni_giorno(t: str) -> list[str]:
    q = _un_solo(r"\b(\d{1,2}) ([a-z]{3,14}) al giorno\b", t)
    p = _un_solo(rf"\b(?:a|da|che costa|che costano|costano|costa)(?: circa)? {_N}{_E}?(?: l'un[oa]| ciascun[oa]| a pacchetto)?", t)
    f = re.search(r"\b(?:in un|all'|al|per un) ?(anno|mese)\b", t)
    if not q or not p or not f or _numeri(t) != 2 or not re.search(r"\bquanto (?:mi |ci )?(?:spendo|costa|costano|spenderei|mi costa|spende|fa|fanno)\b", t) or q[2] in ("ore", "volte", "km", "chilometri", "litri", "minuti"):
        return []
    al_giorno = int(q[1]) * _num(p[1]); giorni = 365 if f[1] == "anno" else 30
    return [f"{q[1]} × {_euro(_num(p[1]))} = {_euro(al_giorno)} al giorno; × {giorni} giorni = {_euro(al_giorno * giorni)} {'in un anno' if giorni == 365 else 'in un mese'}"]


def _resa(t: str) -> list[str]:
    m, r = _un_solo(rf"\b{_N} (?:metri quadr[iati]+|mq|m2)\b", t), _un_solo(rf"\b(?:con )?(?:una )?resa (?:di )?{_N}", t)
    u = re.search(r"\bquant[ie] (kg|chili|litri)\b", t)
    if not m or not r or not u or _numeri(t) != 2 or not _num(r[1]):
        return []
    x = _num(m[1]) / _num(r[1]); cosa = "kg" if u[1] != "litri" else "litri"
    return [f"{scritto(_num(m[1]))} mq diviso una resa di {scritto(_num(r[1]))} mq = {scritto(x, 2)} {cosa} per una mano, {scritto(2 * x, 2)} {cosa} per due mani"]


def _al_giorno(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,3}) ore in (\d{1,2}) giorni\b", t)
    if not m or _numeri(t) != 2 or not int(m[2]) or not re.search(r"\bquant[eo] (?:ore )?(?:\w+ )?al giorno\b", t):
        return []
    minuti = round(int(m[1]) * 60 / int(m[2])); o, r = divmod(minuti, 60)
    return [f"{m[1]} ore diviso {m[2]} giorni = {scritto(int(m[1]) / int(m[2]), 2)}, cioè {o} ore" + (f" e {r} minuti" if r else "") + " al giorno"]


def _a_testa(t: str) -> list[str]:
    m = re.search(rf"\b{_N}{_E} in (\d{{1,3}})\b", t)
    if not m or _numeri(t) != 2 or int(m[2]) < 2 or not re.search(r"\bquanto (?:\w+ ){0,2}(?:a testa|ciascuno|ognuno|per uno)\b", t):
        return []
    return [f"{_euro(_num(m[1]))} diviso {m[2]} = {_euro(_num(m[1]) / int(m[2]))} a testa"]


def _bottiglie(t: str) -> list[str]:
    m = re.search(rf"\bquant[ei] (bottigli[ae]|bicchieri|lattine|taniche|caraffe|borracce|fiaschi) da {_N}(?: ?(l|litri|litro|cl|ml))? (?:per fare|per|servono per|ci vogliono per|fanno|in) {_N} litri\b", t)
    if not m or _numeri(t) != 2 or not _num(m[2]):
        return []
    una = _num(m[2]) * {"cl": 0.01, "ml": 0.001}.get(m[3], 1); n = _num(m[4]) / una
    if not 0.01 <= una <= 50 or n > 100000:
        return []
    intere = round(n) if abs(n - round(n)) < 1e-9 else int(n) + 1
    return [f"{scritto(_num(m[4]))} litri diviso {scritto(una, 3)} = {scritto(n, 2)}: servono {intere} {m[1]}"]


def _volte_gli_anni(t: str) -> list[str]:
    m = re.search(r"\bh[ao] (?:il )?(doppio|triplo|quadruplo) (?:degli anni|dell'eta) (?:di |del |della |dei )(?:mi[oa] |su[oa] )?\w+,? che (?:ne ha|ha) (\d{1,2})(?: anni)?\b", t)
    if not m or _numeri(t) != 1:
        return []
    k = {"doppio": 2, "triplo": 3, "quadruplo": 4}[m[1]]
    return [f"{k} × {m[2]} = {k * int(m[2])} anni"]


def _straordinario(t: str) -> list[str]:
    o, e = _un_solo(r"\b(\d{1,3}) ore\b", t), _un_solo(rf"\b(?:a|da) {_N}{_E}", t)
    p = _un_solo(r"(?:\bpiu|\+|\bmaggiorat[eoi]|\bmaggiorazione|\bcon)(?: il| del| la)?(?: maggiorazione)?(?: del)? ?(\d{1,3}) ?(?:%|per cento|percento)", t)
    if not (o and e and p) or _numeri(t) != 3 or "straordinari" not in t:
        return []
    ora = _num(e[1]) * (1 + int(p[1]) / 100)
    return [f"{_euro(_num(e[1]))} più il {p[1]}% = {_euro(ora)} l'ora; × {o[1]} ore = {_euro(ora * int(o[1]))} lordi"]


_IN_GIORNI = {"giorno": 1, "giorni": 1, "settimana": 7, "settimane": 7, "mese": 365 / 12, "mesi": 365 / 12, "anno": 365, "anni": 365}


def _per_quanto_tempo(t: str) -> list[str]:
    """«20 euro al giorno per 3 settimane», «metto da parte 50 euro al mese per 2 anni»"""
    m = re.search(rf"\b{_N}{_E}? (?:al|a|alla|all'|ogni) ?(giorno|settimana|mese|anno) per (\d{{1,3}}|un|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci) (giorn[oi]|settiman[ae]|mes[ei]|ann[oi])\b", t)
    if not m or not re.search(r"€|euro", t) or _numeri(t) != 1 + m[3].isdigit() or re.search(r"%|per cento|percento|interess\w*|rendiment\w*|inflazione|tass[eoi]|ore|debito|presto|prestito|mutuo|finanziamento", t):
        return []
    quante = int(m[3]) if m[3].isdigit() else {"un": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10}[m[3]]
    ogni, durata = m[2], m[4]
    if _IN_GIORNI[durata] < _IN_GIORNI[ogni]:
        return []
    volte = quante * {("mese", "anno"): 12, ("mese", "anni"): 12, ("giorno", "mese"): 30, ("giorno", "mesi"): 30, ("settimana", "anno"): 52, ("settimana", "anni"): 52, ("settimana", "mese"): 52 / 12, ("settimana", "mesi"): 52 / 12}.get((ogni, durata), _IN_GIORNI[durata] / _IN_GIORNI[ogni])
    circa = "" if abs(volte - round(volte)) < 1e-9 and (ogni, durata[:3]) not in (("giorno", "mes"), ("giorno", "ann"), ("settimana", "ann"), ("settimana", "mes")) else "circa "
    return [f"{_euro(_num(m[1]))} × {scritto(volte, 1)} {dict(giorno='giorni', settimana='settimane', mese='mesi', anno='anni')[ogni]} = {circa}{_euro(_num(m[1]) * volte)}"]


def _al_mese_con_interessi(t: str) -> list[str]:
    """«100 euro al mese per 10 anni al 3%»: quanto si mette e quanto diventa"""
    m = re.search(rf"\b{_N}{_E} (?:al|ogni) mese per (\d{{1,2}}) anni\b", t)
    p = _un_solo(rf"\b(?:al|del|con (?:un|il)(?: rendimento| interesse)?(?: del| al)?) {_N} ?(?:%|per cento|percento)", t)
    if not m or not p or _numeri(t) != 3 or not int(m[2]) or not 0 < _num(p[1]) <= 15 or re.search(r"\b(?:rat[ae]|mutuo|prestito|presto|finanziament\w*|debito|tass[ae]|inflazione|stipendio|aument\w*|sconto)\b", t):
        return []
    from .conti_comuni import _mettendo_via   # la formula sta gia' li', e li' si importa questo file
    return _mettendo_via(t, _num(m[1]))


def _mensilita(t: str) -> list[str]:
    m = re.search(rf"\b{_N}{_E}?(?: (?:nett[oi]|lord[oi]))?(?: al mese)? (?:per|x|su) (1[2-5]) mensilita\b", t)
    if not m or _numeri(t) != 2 or _num(m[1]) < 100 or re.search(r"\b(?:debito|tasse)\b", t):
        return []
    if _num(m[1]) > 12000 or _num(m[1]) > 5000 and re.search(r"\bral\b|\bannu\w+|\bl'anno\b", t):   # 28.000 l'anno in 14 mesi
        return [f"{_euro(_num(m[1]))} l'anno : {m[2]} mensilità = {_euro(_num(m[1]) / int(m[2]))} al mese, lordi se la cifra è lorda"]
    if re.search(r"\bquanto\b.*\bal mese\b", t):
        return []
    tot = _num(m[1]) * int(m[2])
    return [f"{_euro(_num(m[1]))} × {m[2]} = {_euro(tot)} l'anno, cioè {_euro(tot / 12)} al mese in media (se ogni mensilità è uguale: sul netto la tredicesima è di solito un po' più bassa)"]


def _quanto_all_ora(t: str) -> list[str]:
    """«quanto guadagno all'ora se prendo 1400 al mese»: se non dice le ore, a tempo pieno."""
    m, o = _un_solo(rf"\b{_N}{_E}?(?: (?:nett[oi]|lord[oi]))? al mese\b", t), _un_solo(r"\b(\d{1,2}) ore (?:a|alla) settimana\b", t)
    if not m or _numeri(t) != 1 + bool(o) or _num(m[1]) < 100 or not re.search(r"\bquanto (?:\w+ ){0,3}(?:all'ora|l'ora|a ora|per ora)\b", t) or "giorn" in t or o and not int(o[1]):
        return []
    ore = int(o[1]) if o else 40
    return [f"{_euro(_num(m[1]))} al mese × 12 : 52 settimane : {ore} ore = circa {_euro(_num(m[1]) * 12 / 52 / ore)} l'ora" + ("" if o else ", contando 40 ore a settimana (ore non dette: dire che cambia se sono meno)") + "; con tredicesima e ferie pagate vale un po' di più"]


_QUANTI = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10}


def _ne_restano(t: str) -> list[str]:
    n = r"(\d{1,4}|" + "|".join(_QUANTI) + ")"
    m = re.fullmatch(rf"(?:io )?(?:ho|avevo|ci sono|c'erano|ha|aveva) {n} ([a-z]{{3,15}}),? (?:e )?(?:se )?(?:ne|me ne) (?:mangio|mangia|mangi|do|regalo|regala|vendo|vende|perdo|perde|butto|butta|uso|rompo|tolgo|mangiano|cadono|ho mangiat[oaie]|ho dat[oaie]|ho pers[oaie]) {n}(?: (?:a|al|alla) (?:\w+ )?\w+)?[,.]? (?:e )?quant[ei] (?:\2 )?(?:me )?(?:ne )?(?:\2 )?(?:restano|rimangono|resta|ho ancora|avanzano)(?: \2)?\W*", t)
    if not m:
        return []
    a, b = (int(x) if x.isdigit() else _QUANTI[x] for x in (m[1], m[3]))
    return [f"{a} − {b} = {a - b} {m[2]}"] if 0 <= b < a and a - b > 1 else [f"{a} − {b} = {a - b}"] if b <= a else []


def _da_bere(t: str) -> list[str]:
    """«Quante bottiglie da 75 cl per 20 persone con 2 bicchieri a testa»: il bicchiere da tavola si riempie a 150 ml, e lo si dice."""
    b = _un_solo(rf"\bbottigli[ae] da {_N} ?(l|litri|litro|cl|ml)\b", t)
    p, c = _un_solo(r"\b(\d{1,4}) (?:persone|ospiti|invitati|amici)\b", t), _un_solo(r"\b(\d{1,2}) bicchieri (?:a testa|ciascuno|ciascuna|per uno|a persona|ognuno)\b", t)
    if not (b and p and c) or _numeri(t) != 3 or not re.search(r"\bquant[ei] bottigli[ae]\b", t):
        return []
    una = _num(b[1]) * {"cl": 10, "ml": 1}.get(b[2], 1000); tot = int(p[1]) * int(c[1]) * 150
    if not 200 <= una <= 5000 or not tot:
        return []
    return [f"{p[1]} persone × {c[1]} bicchieri = {int(p[1]) * int(c[1])} bicchieri; a 150 ml l'uno (un bicchiere di vino, non colmo) fanno {scritto(tot / 1000, 2)} litri: {int(-(-tot // una))} bottiglie da {b[1]} {b[2]}"]


def _nipoti(t: str) -> list[str]:
    n = r"(\d{1,2}|" + "|".join(_QUANTI) + ")"
    m = re.fullmatch(rf"(?:se )?(?:ho|ha|una persona ha|un nonno ha|una nonna ha) {n} figli,? (?:e |che )?(?:ogni figlio|ognuno(?: di loro)?|ciascuno|ogni figli[oa]) (?:ne )?ha {n}(?: figli| bambini)?,? quanti nipoti (?:ho|ha|sono|avro|avra)\W*", t)
    if not m:
        return []
    a, b = (int(x) if x.isdigit() else _QUANTI[x] for x in (m[1], m[2]))
    return [f"{a} figli × {b} figli ciascuno = {a * b} nipoti"]


def fatti(t: str) -> list[str]:
    for regola in (_uno_paga_solo, _paga_al_mese, _anno_di_nascita, _quanto_per_cento, _da_a, _in_parti, _trapezio, ore_fra_giorni, _ogni_giorno, _resa, _al_giorno, _a_testa, _bottiglie, _volte_gli_anni, _straordinario, _al_mese_con_interessi, _per_quanto_tempo, _mensilita, _quanto_all_ora, _ne_restano, _da_bere, _nipoti):
        if note := regola(t):
            return note
    return []
