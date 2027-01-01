"""Ancora conti di tutti i giorni gia' fatti, da dare all'AI insieme alla domanda (li chiama conti_pratici): sigarette, dosi per piu' persone, paga a ore, auto che perde valore, abbonamento al mese o
all'anno, ore di sonno, turni, litri di benzina, mancia, diagonale di uno schermo (1/1/2027).

«20 sigarette al giorno a 6 euro il pacchetto» diventava 120 € al giorno. Il testo arriva liscio: minuscolo, senza accenti, coi numeri in cifre. Ogni regola conta i numeri della domanda: se ne avanza uno, tace."""
from __future__ import annotations

import math
import re

from .conti_detti import _N, _num, scritto

_E = r" ?(?:€|euro)"


def _euro(v: float) -> str:
    t = scritto(round(v + 1e-9, 2))
    return (t + "0" if "," in t and len(t.split(",")[1]) == 1 else t) + " €"


def _quanti_numeri(t: str) -> int:
    return len(re.findall(r"\d+(?:[.,:]\d+)*", t))


def _ore(minuti: int) -> str:
    h, m = divmod(round(minuti), 60)
    return f"{h} or{'a' if h == 1 else 'e'}" + (f" e {m} minuti" if m else "") if h else f"{m} minuti"


def _sigarette(t: str) -> list[str]:
    if "sigarett" not in t or not (m := re.search(rf"\b(\d{{1,3}}) sigarette (?:al|ogni) (?:giorno|di)\b", t)) or not (p := re.search(rf"(?:€ ?)?{_N}(?:{_E})? (?:il|a|al|ogni) pacchetto|pacchetto (?:costa |da |a |viene |sta a )?(?:€ ?)?{_N}{_E}", t)):
        return []
    da = re.search(r"\bpacchett[oi] da (10|20|25)\b(?! ?(?:€|euro))", t)
    if _quanti_numeri(t) != 2 + bool(da) + bool(re.search(r"\b1 anno\b", t)):
        return []
    dentro, al_di = int(da[1]) if da else 20, int(m[1])
    uno = al_di / dentro * _num(p[1] or p[2])
    return [f"{al_di} sigarette al giorno, {dentro} per pacchetto, sono {scritto(al_di / dentro)} pacchett{'o' if al_di == dentro else 'i'} al giorno: {_euro(uno)} al giorno, circa {_euro(uno * 365 / 12)} al mese, {_euro(uno * 365)} all'anno"]


def _schermo(t: str) -> list[str]:
    if "diagonal" not in t or not (m := re.search(rf"{_N} ?(?:cm)? ?(?:x|×|per) ?{_N} ?(cm|centimetri|metri|m|mm)?\b", t)) or _quanti_numeri(t) != 2:
        return []
    a, b = _num(m[1]), _num(m[2])
    d = math.hypot(a, b)
    u = {"centimetri": "cm", "metri": "m"}.get(m[3] or "", m[3] or "")
    cm = d * {"cm": 1, "m": 100, "mm": .1}.get(u, 0)
    return [f"diagonale di {scritto(a)} × {scritto(b)}: {scritto(d)} {u}".rstrip() + (f", cioè {scritto(cm / 2.54, 1)} pollici" if cm and re.search(r"\bpollic\w+|\btv\b|\btelevis\w+|\bschermo\b|\bmonitor\b", t) else "")]


def _rende(t: str) -> list[str]:
    m = re.search(rf"\b(?:quanto (?:rend\w+|fruttan?o?|guadagno con|interessi? (?:danno|fanno|prendo))|che interessi)\b.{{0,30}}?(?:€ ?)?{_N}(?:{_E})?.{{0,25}}?\b(?:al|a|all) ?(?:tasso (?:del )?)?{_N} ?%(.*)$", t)
    if not m or re.search(r"\b(?:al mese|mensil\w+|rat[ae]|mutuo|prestito|versando|aggiung\w+)\b", t):
        return []
    anni = re.search(r"\b(?:in|per|dopo) (?:un|1|(\d{1,2})) ann[oi]\b", m[3])
    if re.search(r"\d", m[3]) and not anni or anni and _quanti_numeri(m[3]) > 1:
        return []
    c, p, n = _num(m[1]), _num(m[2]), int(anni[1]) if anni and anni[1] else 1
    if not 0 < p <= 30 or c < 50:
        return []
    lordo = c * ((1 + p / 100) ** n - 1)
    return [f"{_euro(c)} al {scritto(p)}% per {n} ann{'o' if n == 1 else 'i'}{'' if n == 1 else ', lasciando dentro gli interessi'}: {_euro(lordo)} lordi; tolta la tassa del 26% (conti deposito, fondi, azioni) {_euro(lordo * .74)}, del 12,5% (titoli di Stato) {_euro(lordo * .875)}; sui conti deposito c'è anche il bollo, 0,2% l'anno"]


def _dosi(t: str) -> list[str]:
    m = re.search(r"\bper (\d{1,2})(?: persone)?\b(.{3,160}?)\bper (\d{1,2})(?: persone)?\b(?! ?(?:minuti|ore|volte|euro|€|cm))", t)
    if not m or not re.search(r"\b(?:ricett\w+|dos[ei]|ingredient\w+|cucin\w+|persone|impast\w+|past[ae]|riso|farina|uov\w+)\b", t) or _quanti_numeri(t.replace(m[0], " ")):
        return []
    a, b = int(m[1]), int(m[3])
    voci = re.findall(rf"(?:([a-z]{{3,15}}) )?{_N} ?(g|gr|grammi|kg|ml|cl|dl|l|litri|etti|uova|uovo|cucchiai|cucchiaini|bicchieri|bustine)?\b(?: (?:di |d'?)?([a-z]{{3,15}}))?", m[2])
    if not 1 <= len(voci) <= 12 or not a or not b or a == b or len(voci) != _quanti_numeri(m[2]):
        return []
    fatte = []
    for prima, n, u, dopo in voci:
        nome = dopo if dopo and dopo not in ("per", "con", "quanto", "quanta", "quanti", "quante") else prima if prima not in ("con", "sono", "servono", "di", "ho") else ""
        u = {"gr": "g", "grammi": "g"}.get(u, u)
        fatte.append(f"{scritto(_num(n) * b / a)} {u}".strip() + (f" di {nome}" if nome and u else f" {nome}" if nome else ""))
    return [f"da {a} a {b} persone si moltiplica per {scritto(b / a, 3)}: {', '.join(fatte)}"]


def _paga(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,2}(?:[.,]5)?) ore (?:al|ogni) giorno\b", t)
    p = re.search(rf"(?:€ ?)?{_N}{_E} (?:all ?'? ?ora|l ?'? ?ora|ogni ora|orari)|\b(?:a|prendo|pagano|guadagno) (?:€ ?)?{_N}{_E}(?! (?:al|ogni) (?:giorno|mese))", t)
    g = re.search(r"\b(?:per )?(\d{1,2}) giorni\b", t)
    if not (m and p and g) or _quanti_numeri(t) != 3 or not re.search(r"\b(?:lavor\w+|guadagn\w+|pag\w+|prend\w+|stipendio|turn[oi])\b", t):
        return []
    h, e, n = _num(m[1]), _num(p[1] or p[2]), int(g[1])
    if re.search(r"\b(?:al|in un) mese\b", t):   # ci pensa conti_a_parole.py, con le settimane di un mese
        return []
    return [f"{scritto(h)} ore × {n} giorni = {scritto(h * n)} ore; a {_euro(e)} l'ora fanno {_euro(h * n * e)}"]


def _ogni_anno(t: str) -> list[str]:
    m = re.search(rf"(?:€ ?)?{_N}(?:{_E})?.{{0,40}}?\b(perd\w+|cal\w+|svalut\w+|scend\w+|cresc\w+|aument\w+|sal\w+|rivalut\w+)\b.{{0,15}}?{_N} ?% (?:del (?:suo )?valore )?(?:all ?'? ?|l ?'? ?|ogni )anno\b.{{0,40}}?\b(?:dopo|in|tra|fra) (\d{{1,2}}) anni", t)
    if not m or _quanti_numeri(t) != 3:
        return []
    c, p, n = _num(m[1]), _num(m[3]), int(m[4])
    su = m[2].startswith(("cresc", "aument", "sal", "rival"))
    v, passi = c, []
    for _ in range(n):
        v *= 1 + (p if su else -p) / 100
        passi.append(_euro(v))
    if not 0 < p < 100:
        return []
    return [f"{_euro(c)} {'più' if su else 'meno'} il {scritto(p)}% ogni anno, per {n} anni: {_euro(v)}" + (f" (anno per anno: {', '.join(passi)})" if 1 < n <= 6 else "") + f"; la percentuale si calcola ogni volta sul valore rimasto, non {scritto(p * n)}% in tutto"]


def _aumento(t: str) -> list[str]:
    m = re.search(rf"\b(aument\w+|alz\w+|diminu\w+|riduc\w+|abbass\w+) (?:di )?(?:€ ?)?{_N}(?:{_E})? (?:del|di un) {_N} ?%", t) or ((x := re.search(rf"(?:€ ?)?{_N}(?:{_E})? (aument\w+|diminu\w+|ridott\w+|cresciut\w+|calat\w+) (?:del|di un) {_N} ?%", t)) and [None, x[2], x[1], x[3]])
    if not m or _quanti_numeri(t) != 2:
        return []
    c, p, giu = _num(m[2]), _num(m[3]), m[1].startswith(("dim", "rid", "abb", "cal"))
    return [f"{scritto(c)} {'meno' if giu else 'più'} il {scritto(p)}% fa {scritto(c * (1 - p / 100 if giu else 1 + p / 100))} (il {scritto(p)}% è {scritto(c * p / 100)})"]


def _mese_o_anno(t: str) -> list[str]:
    a = re.search(rf"(?:€ ?)?{_N}(?:{_E})? (?:al|ogni) mese\b", t)
    b = re.search(rf"(?:€ ?)?{_N}(?:{_E})? (?:all ?'? ?|l ?'? ?|ogni )anno\b", t)
    if not (a and b) or _quanti_numeri(t) != 2 or not re.search(r"\b(?:conv\w+|megli\w+|costa (?:di )?meno|risparmi\w+|differenza)\b", t) or re.search(r"\b(?:guadagn\w+|stipend\w+|lord\w+|nett\w+)\b", t):
        return []
    m, y = _num(a[1]), _num(b[1])
    if not m or not y:
        return []
    pari = y / m
    if abs(m * 12 - y) < .005:
        return [f"{_euro(m)} al mese per 12 mesi fanno {_euro(m * 12)}: uguale all'annuale"]
    meno = y < m * 12
    return [f"{_euro(m)} al mese per 12 mesi fanno {_euro(m * 12)}; all'anno {_euro(y)}: " + (f"se lo tieni tutto l'anno l'annuale costa {_euro(m * 12 - y)} in meno; l'annuale conviene da {math.floor(pari + 1e-9) + 1} mesi in su, sotto è meglio il mensile" if meno else f"il mensile costa {_euro(y - m * 12)} in meno")]


def _sonno(t: str) -> list[str]:
    if (s := re.search(r"\bdormito dalle (\d{1,2})(?:[:.](\d\d))? alle (\d{1,2})(?:[:.](\d\d))?\b", t)) and _quanti_numeri(t) == 2 and int(s[1]) < 25 and int(s[3]) < 24:
        a, b = int(s[1]) % 24 * 60 + int(s[2] or 0), int(s[3]) * 60 + int(s[4] or 0)
        if 7 <= int(s[1]) <= 12 and int(s[3]) <= 10 and a >= b:
            a += 720
        return [f"dalle {a // 60 % 24:02d}:{a % 60:02d} alle {b // 60:02d}:{b % 60:02d} sono {_ore((b - a) % 1440)}"]
    m = re.search(r"\b(?:dorm\w+|addorment\w+|(?:vado|andato|andata|vai|andando) a (?:letto|dormire|nanna))\b.{0,12}?\b(?:alle|all|a|dalle) ?'? ?(\d{1,2}|mezzanotte)(?:[:.](\d{2})| e (mezza))?\b.{0,40}?\b(?:svegli\w+|alz\w+|fino)\b.{0,10}?\b(?:alle|all) ?'? ?(\d{1,2})(?:[:.](\d{2})| e (mezza))?\b", t)
    if not m or "quant" not in t or _quanti_numeri(t) != 1 + (m[1] != "mezzanotte"):
        return []
    h1, h2 = 0 if m[1] == "mezzanotte" else int(m[1]), int(m[4])
    if h1 > 24 or h2 > 23:
        return []
    a, b = h1 % 24 * 60 + int(m[2] or (30 if m[3] else 0)), h2 * 60 + int(m[5] or (30 if m[6] else 0))
    if 7 <= h1 <= 12 and h2 <= 10 and a >= b:   # «vado a letto alle 11 e mi sveglio alle 7»: sono le 23
        a += 720
    return [f"dalle {a // 60 % 24:02d}:{a % 60:02d} alle {b // 60:02d}:{b % 60:02d} sono {_ore((b - a) % 1440)}"]


def _tanti_turni(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,2}) (turni|giorni|giornate|lezioni|lezione|notti) (?:da|di) (\d{1,2})(?:[.,](\d{1,2}))? or[ae]( e mezz[ao])?\b", t)
    if not m or "ore" not in t or not re.search(r"\bquant", t) or _quanti_numeri(t) != 2:
        return []
    uno = (int(m[3]) + float(f"0.{m[4] or 0}") + (.5 if m[5] else 0)) * 60
    return [f"{m[1]} {m[2]} da {_ore(uno)} fanno {_ore(uno * int(m[1]))}"]


def _pieno(t: str) -> list[str]:
    p = re.search(rf"\ba (?:€ ?)?{_N}(?:{_E})? (?:al|a|il) litro\b", t)
    e = re.search(rf"(?:€ ?)?{_N}{_E}? (?:di )?(?:benzina|diesel|gasolio|gpl|metano)\b|\bcon (?:€ ?)?{_N}{_E}", t)
    if not (p and e) or not re.search(r"\bquanti litri\b", t) or _quanti_numeri(t) != 2 or not _num(p[1]):
        return []
    soldi = _num(e[1] or e[2])
    return [f"{_euro(soldi)} diviso {scritto(_num(p[1]), 3)} € al litro = {scritto(soldi / _num(p[1]))} litri"]


def _mancia(t: str) -> list[str]:
    m = re.search(rf"\b{_N} ?% di (?:sconto|mancia|commissione|caparra|acconto|anticipo|provvigione) su (?:un (?:conto|totale|prezzo) di )?(?:€ ?)?{_N}", t)
    if not m or _quanti_numeri(t) != 2:
        return []
    p, c = _num(m[1]), _num(m[2])
    che = re.search(r"sconto|mancia|commissione|caparra|acconto|anticipo|provvigione", m[0])[0]
    return [f"il {scritto(p)}% di {_euro(c)} è {_euro(c * p / 100)}" + (f"; in tutto {_euro(c * (1 + p / 100))}" if che in ("mancia", "commissione") else f"; paghi {_euro(c * (1 - p / 100))}" if che == "sconto" else f"; restano {_euro(c * (1 - p / 100))}" if che != "provvigione" else "")]


def _parte_di_parte(t: str) -> list[str]:
    parti = {"meta": (1, 2), "un terzo": (1, 3), "un quarto": (1, 4), "un quinto": (1, 5), "un decimo": (1, 10), "due terzi": (2, 3), "2 terzi": (2, 3), "tre quarti": (3, 4), "3 quarti": (3, 4), "1 terzo": (1, 3), "1 quarto": (1, 4), "1 quinto": (1, 5)}
    una = "|".join(parti)
    m = re.search(rf"\b(?:la |i )?({una}) (?:di|dei|della) (?:la )?({una}) di (?:€ ?)?{_N}", t)
    if not m:
        return []
    (a, b), (c, d), n = parti[m[1]], parti[m[2]], _num(m[3])
    return [f"{m[2]} di {scritto(n)} è {scritto(n * c / d)}, e {m[1].replace('meta', 'la metà')} di questo è {scritto(n * c / d * a / b)}"]


def _a_rate_uguali(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) (mesi|rate|settimane|bollettini) (?:a|da|di) (?:€ ?)?{_N}{_E}", t)
    if not m or _quanti_numeri(t) != 2 or not re.search(r"\b(?:in tutto|totale|quanto)\b", t) or re.search(r"%", t):
        return []
    return [f"{m[1]} {m[2]} a {_euro(_num(m[3]))} fanno {_euro(int(m[1]) * _num(m[3]))}"]


def _un_po_al_giorno(t: str) -> list[str]:
    m = re.search(rf"{_N} (pagin[ae]|eserciz\w+|parole|domande|capitoli|schede|articoli|flashcard)\b.{{0,40}}?\b(?:a |leggendo\w* |facendo\w* |con )?{_N} (?:pagine |parole |esercizi )?(?:al giorno|ogni giorno)", t)
    if not m or _quanti_numeri(t) != 2 or not re.search(r"\bquant[io] (?:giorni|tempo|ci)\b", t) or not _num(m[3]):
        return []
    n, u = _num(m[1]), _num(m[3])
    g = math.ceil(n / u - 1e-9)
    return [f"{scritto(n)} {m[2]} a {scritto(u)} al giorno: {g} giorni" + (f" (l'ultimo ne restano {scritto(n - (g - 1) * u)})" if abs(n / u - g) > 1e-9 else "") + (f", circa {scritto(g / 7, 0)} settimane" if g > 13 else "")]


def _costano(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,4}}) ([a-z]{{3,15}}) (?:costano|costavano|vengono|li pago|le pago|le ho pagate|li ho pagati) (?:€ ?)?{_N}(?:{_E})?\b.{{0,15}}?\bquanto (?:costano|costeranno|vengono|pago per|pagherei per|spendo per|costerebbero) (?:le |i |gli )?(\d{{1,4}})(?: ([a-z]{{3,15}}))?", t)
    if not m or _quanti_numeri(t) != 3 or m[5] and m[5][:3] != m[2][:3]:
        return []
    a, tot, b = int(m[1]), _num(m[3]), int(m[4])
    return [f"{m[1]} {m[2]} a {_euro(tot)} sono {_euro(tot / a)} l'un{'a' if m[2].endswith('e') else 'o'}; {b} costano {_euro(tot / a * b)}"] if a else []


def _lavaggi(t: str) -> list[str]:
    v = re.search(r"\b(\d{1,2}) (?:lavaggi|cicli|volte|lavatrici|asciugature) (?:al|a|alla|ogni|per) settimana\b", t)
    k = re.search(rf"\b{_N} ?kwh\b", t)
    p = re.search(rf"\b(?:a|costa|pago) (?:€ ?)?{_N}(?:{_E})?(?: (?:al|a|il) kwh| per kwh|\?|$| *[.,])", t[k.end():]) if k else None
    if not (v and k and p) or _quanti_numeri(t) != 3:
        return []
    n = int(v[1]) * 52 / 12
    return [f"{v[1]} a settimana sono circa {scritto(n, 1)} al mese: {scritto(n * _num(k[1]), 1)} kWh, cioè {_euro(n * _num(k[1]) * _num(p[1]))} al mese e {_euro(int(v[1]) * 52 * _num(k[1]) * _num(p[1]))} all'anno"]


def _meta_mese(t: str) -> list[str]:
    m = re.search(rf"(?:€ ?)?{_N}(?:{_E})? (?:in|tra|fra) (?:noi )?(\d{{1,2}})(?: (?:persone|coinquilini|inquilini|amici))?\b.{{0,40}}?\b(?:un[oa]|1|il quarto|l'altro)\b.{{0,30}}?\b(?:solo |per |c'era |stato |stata )+(?:la )?meta (?:del )?(?:mese|periodo|tempo|bimestre)\b", t)
    if not m or _quanti_numeri(t) not in (2, 3):
        return []
    tot, n = _num(m[1]), int(m[2])
    if not 2 <= n <= 20:
        return []
    una = tot / (n - .5)
    return [f"{_euro(tot)} in {n}, uno solo per metà del tempo: {scritto(n - .5)} quote, {_euro(una)} ognuno degli altri {n - 1} e {_euro(una / 2)} lui"]


def _scatoloni(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) ?(?:x|×|per) ?(\d{{1,3}}) ?(?:x|×|per) ?(\d{{1,3}})\b(?: ?cm)?.{{0,60}}?\b{_N} ?(?:metri cubi|metri cubici|mc|m3|m³)\b", t)
    if not m or not re.search(r"\bquant[ie]\b", t) or _quanti_numeri(t) != 4:
        return []
    uno = int(m[1]) * int(m[2]) * int(m[3]) / 1e6
    if not uno:
        return []
    n = _num(m[4]) / uno
    return [f"uno da {m[1]}×{m[2]}×{m[3]} cm occupa {scritto(uno, 3)} metri cubi: in {scritto(_num(m[4]))} ce ne starebbero {math.floor(n)} senza vuoti; nella realtà si perde spazio, circa {math.floor(n * .8 / 10) * 10 or math.floor(n * .8)}"]



def _quante_volte(t: str) -> list[str]:
    """«Quanti bicchieri da 200 ml in 1,5 litri?»"""
    m = re.search(rf"\bquant[ie] (bicchier[ei]|bottigli\w+|tazz\w+|lattin\w+|vasett\w+|porzion\w+|dosi|sacchett\w+|flacon\w+|boccett\w+) da {_N} ?(ml|cl|l|litri|litro|g|grammi|kg)\b.{{0,30}}?\b(?:in|con|da) {_N} ?(ml|cl|l|litri|litro|g|grammi|kg|chili|chilo)\b", t)
    k = {"ml": 1, "cl": 10, "l": 1000, "litri": 1000, "litro": 1000, "g": 1, "grammi": 1, "kg": 1000, "chili": 1000, "chilo": 1000}
    if not m or _quanti_numeri(t) != 2 or (m[3] in ("g", "grammi", "kg")) != (m[5] in ("g", "grammi", "kg", "chili", "chilo")):
        return []
    n = _num(m[4]) * k[m[5]] / (_num(m[2]) * k[m[3]])
    intere = math.floor(n + 1e-9)
    return [f"{scritto(_num(m[4]))} {m[5]} diviso {scritto(_num(m[2]))} {m[3]} = {scritto(n)}" + (f": {intere} {m[1]} pien{'i' if m[1].startswith(('bicchier', 'vasett', 'sacchett', 'flacon')) else 'e'} e ne avanza un po'" if n - intere > 1e-6 and intere else "")]


def _tanti_prezzi(t: str) -> list[str]:
    """«3 kg di mele a 1,80 al chilo e 2 kg di pere a 2,40», «12 caffe' a 1,20»"""
    if re.search(r"\b(?:scont\w+|iva|rata|rate|mese|mensil\w+|anno|persone|testa|ciascuno guadagn\w+|vend\w+|guadagn\w+|resto|%|per cento|g|gr|grammi|ml|cl|conviene|pacco|pacchi|confezion\w+|formato|mq|metri|km|gol|set|punti|reti|pari|gradi|ci stanno|ore|ora|giorn\w+|minut\w+|al litro|cent(?:esimi)?|watt|w|kw|kwh|volt|v|amper\w*|ma|mah|ah|ohm|h?hz|[mg]hz|mega\w*|giga\w*|[mgkt]b|bit|byte|giri|passi|battit\w+|calori\w+|kcal|cavalli|cv|bar|pixel|dpi|metr[oi]|piedi|pollici|livell\w+|velocit\w+|fotogramm\w+|fps)\b|%", t) and not re.search(r"\bal litro\b", t):
        return []
    pezzi = re.findall(rf"(?<![\d.,a-z]){_N} ?(?:(kg|chili|chilo|litri|litro|l|etti|etto) )?(?:di |d')?([a-z' ]{{0,24}}?)\b(?:a (?:€ ?)?|da (?=\d[\d.,]* ?(?:€|euro)))(?! ?(?:€ ?)?\d[\d.,]* ?(?:km|kg|cm|mm|ml|cl|m\b|l\b|g\b|gradi|punti|set|gol|watt|pollici|posti|piazze)){_N}(?:{_E})?(?: (?:l'uno|l'una|ciascun[oa]|cadaun[oa]|al (?:chilo|kg|litro|pezzo|etto)|a pezzo|ognun[oa]))?(?![\d%]|[.,]\d)(?= ?(?:\Z|[,;.?!+(]|(?:e|piu|ed|quant\w*|in tutto|in totale|totale|tot|cosa|come|che|fammi|dimmi|calcola\w*|fai|ho|devo|sono|fanno|viene|vengono|l'un[oa]|al|la|il|per favore)\b))", t)
    if not 1 <= len(pezzi) <= 8 or _quanti_numeri(t) != 2 * len(pezzi) or any(not p[1] and not p[2].strip() for p in pezzi) or any(p[2].split()[:1] in (["a"], ["da"], ["per"]) for p in pezzi):
        return []
    if re.search(r"\bal kg\b|\bal chilo\b", t) and any(p[1] in ("etti", "etto") for p in pezzi) or len(pezzi) == 1 and not re.search(r"\bquant|\bcost|\btotal|\bcont", t) and not re.fullmatch(rf"{_N} [a-z' ]{{3,24}} a {_N}(?:{_E})?\W*", t):
        return []
    righe = [(_num(q), _num(p), (f"{u} di " if u and nome.strip() else f"{u} " if u else "") + nome.strip()) for q, u, nome, p in pezzi]
    if any(not q or q > 10000 or re.match(r"(?:euro|soldi|dollari)\b", n) for q, _p, n in righe):   # «benzina 50 euro a 1,75»: si divide, non si moltiplica
        return []
    conto = [f"{scritto(q)} {n.strip()} × {_euro(p)} = {_euro(q * p)}" for q, p, n in righe]
    return ["; ".join(conto) + (f"; in tutto {_euro(sum(q * p for q, p, _n in righe))}" if len(righe) > 1 else "")]


def _somma_di(t: str) -> list[str]:
    """«Di 5, 8 e 12 anni, quanto fa la somma delle eta'?»"""
    if not re.search(r"\bsomma (?:delle|dell'|di tutte le) eta\b", t):
        return []
    eta = re.search(r"\b(?:di|hanno) ((?:\d{1,3}(?: anni)?(?:, | e |,)){1,9}\d{1,3}) anni\b", t)
    n = [int(x) for x in re.findall(r"\d+", eta[1])] if eta else []
    fuori = re.findall(r"\d+", t.replace(eta[0], " ")) if eta else []
    if not 2 <= len(n) <= 10 or any(int(x) != len(n) for x in fuori):
        return []
    return [f"{' + '.join(map(str, n))} = {sum(n)} anni in tutto"]


def _conto_con_mancia(t: str) -> list[str]:
    """«Divido il conto di 86,50 in 5 con il 10% di mancia»"""
    if "mancia" not in t or _quanti_numeri(t) != 3:
        return []
    c = re.search(rf"\b(?:cont[oi]|divid\w*)(?: in \d{{1,2}})? (?:e |di |da |totale di |e di |il conto di )?(?:€ ?)?{_N}(?! ?%)", t)
    p, n = re.search(rf"{_N} ?(?:%|per cento)", t), re.search(r"\b(?:in|siamo in|siamo|tra|fra) (\d{1,2})\b(?! ?(?:%|€|euro))", t)
    if not c or not p or not n or not 2 <= int(n[1]) <= 60 or not 0 < _num(p[1]) <= 30:
        return []
    tot = _num(c[1]) * (1 + _num(p[1]) / 100)
    return [f"{_euro(_num(c[1]))} più il {scritto(_num(p[1]))}% di mancia ({_euro(tot - _num(c[1]))}) fa {_euro(tot)}: diviso {n[1]}, {_euro(tot / int(n[1]))} a testa"]


def _bolletta(t: str) -> list[str]:
    """«La bolletta e' di 128 euro per 2 mesi in 3 persone»"""
    m = re.search(rf"\b(?:bolletta|affitto|spesa|abbonamento)\b.{{0,25}}?{_N}{_E}.{{0,25}}?\b(?:per|in|ogni) (\d{{1,2}}) mesi\b.{{0,20}}?\b(?:in|siamo in|siamo|per|tra|fra) (\d{{1,2}})(?: persone| coinquilini)?\b", t)
    if not m or _quanti_numeri(t) != 3 or not int(m[2]) or int(m[3]) < 2:
        return []
    tot, mesi, n = _num(m[1]), int(m[2]), int(m[3])
    return [f"{_euro(tot)} diviso {n} sono {_euro(tot / n)} a testa; al mese {_euro(tot / mesi)} in tutto, {_euro(tot / mesi / n)} a testa"]


def _interesse(t: str) -> list[str]:
    """«2000 euro al 3% per 5 anni», «il 4% di interesse su 1500»"""
    if m := re.search(rf"\b(?:il |al )?{_N} ?% (?:di )?interess\w+ (?:annu\w+ )?su (?:€ ?)?{_N}", t):
        if _quanti_numeri(t) == 2:
            return [f"il {scritto(_num(m[1]))}% di {_euro(_num(m[2]))} è {_euro(_num(m[1]) * _num(m[2]) / 100)} all'anno, lordi"]
    m = re.fullmatch(rf"(?:quanto (?:fanno|diventano|rendono) )?{_N}{_E} (?:al|all') ?{_N} ?% (?:annuo )?(?:per|in|dopo) (\d{{1,2}}) anni\W*", t)
    if not m or not 0 < _num(m[2]) <= 30 or not int(m[3]):
        return []
    c, p, n = _num(m[1]), _num(m[2]), int(m[3])
    return [f"se sono soldi messi da parte al {scritto(p)}% per {n} anni: {_euro(c * (1 + p / 100) ** n)} lasciando dentro gli interessi, {_euro(c * (1 + p * n / 100))} se gli interessi si prendono ogni anno (lordi)"]


def _quanta_strada(t: str) -> list[str]:
    """«Auto a 130 km/h per 2 ore e 15»"""
    m = re.search(rf"{_N} ?(?:km/h|km all'ora|chilometri all'ora|all'ora|km orari|chilometri orari)\b.{{0,15}}?\b(?:per|in) (?:(\d{{1,2}}) or[ae](?: e (?:(mezza|un quarto|tre quarti)|(\d{{1,2}})(?: minuti)?))?|(\d{{1,3}}) minuti)\b", t)
    if not m or _quanti_numeri(t) != 2 + bool(m[4]) or re.search(r"\b(?:frena\w*|arresto|multa|autovelox)\b", t):
        return []
    minuti = int(m[5]) if m[5] else int(m[2]) * 60 + ({"mezza": 30, "un quarto": 15, "tre quarti": 45}.get(m[3], 0) if m[3] else int(m[4] or 0))
    return [f"a {scritto(_num(m[1]))} km/h per {_ore(minuti)} si fanno {scritto(_num(m[1]) * minuti / 60)} km"] if minuti else []


def _materiale(t: str) -> list[str]:
    """«Quanta ghiaia per 10 mq alta 5 cm?»"""
    m = re.search(rf"\bquant[aoi] (ghiaia|terra|terriccio|sabbia|cemento|calcestruzzo|massetto|corteccia|pacciamatura|lapillo|argilla espansa)\b.{{0,40}}?{_N} ?(?:mq|m2|m²|metri quadr\w+)\b.{{0,40}}?{_N} ?(?:cm|centimetri)\b", t)
    if not m or _quanti_numeri(t) != 2:
        return []
    v = _num(m[2]) * _num(m[3]) / 100
    peso = {"ghiaia": 1.5, "sabbia": 1.5, "cemento": 2.4, "calcestruzzo": 2.4, "massetto": 2.0}.get(m[1])
    return [f"{scritto(_num(m[2]))} mq × {scritto(_num(m[3]))} cm = {scritto(v, 3)} metri cubi, cioè {scritto(v * 1000, 0)} litri" + (f"; di {m[1]} pesano circa {scritto(v * peso, 2)} tonnellate" if peso else f": {math.ceil(v * 1000 / 50)} sacchi da 50 litri")]


def _al_giorno(t: str) -> list[str]:
    """«Bevo 2 litri al giorno, quanti in un anno?»"""
    m = re.search(rf"\b{_N} ([a-z]{{2,12}})(?: d[i'] ?[a-z]{{2,12}})? (?:al|ogni) giorno\b.{{0,30}}?\b(?:in|ogni|all') ?(?:un |1 )?(settimana|mese|anno)\b", t)
    if not m or not re.search(r"\bquant", t) or _quanti_numeri(t) != 1 + bool(re.search(r"\b1 (?:settimana|mese|anno)\b", t)) or m[2] in ("euro", "volte", "volta", "ore", "ora", "sigarette"):
        return []
    x, n = _num(m[1]), {"settimana": 7, "mese": 30, "anno": 365}[m[3]]
    return [f"{scritto(x)} {m[2]} al giorno per {n} giorni = {scritto(x * n)} {m[2]}"]


def _fogli(t: str) -> list[str]:
    """«Stampo 3 copie di 48 pagine fronte retro, quanti fogli?»"""
    m = re.search(r"\b(\d{1,4}) copie (?:di|da) (?:un \w+ (?:di|da) )?(\d{1,4}) pagine\b|\b(\d{1,4}) pagine (?:per|in) (\d{1,4}) copie\b", t)
    if not m or not re.search(r"\bquanti fogli\b|\bquanta carta\b", t) or _quanti_numeri(t) != 2:
        return []
    copie, pagine = (int(m[1]), int(m[2])) if m[1] else (int(m[4]), int(m[3]))
    due = re.search(r"\bfronte[ -]?(?:e )?retro\b", t)
    a_copia = math.ceil(pagine / 2) if due else pagine
    return [f"{pagine} pagine {'fronte e retro' if due else 'su una facciata'} sono {a_copia} fogli a copia: per {copie} copie {a_copia * copie} fogli" + ("" if due else f" ({math.ceil(pagine / 2) * copie} se si stampa fronte e retro)")]


_REGOLE = (_quante_volte, _conto_con_mancia, _bolletta, _somma_di, _interesse, _quanta_strada, _materiale, _fogli, _al_giorno, _sigarette, _schermo, _rende, _dosi, _paga, _ogni_anno, _aumento, _mese_o_anno, _sonno, _tanti_turni, _pieno, _mancia, _parte_di_parte, _a_rate_uguali, _un_po_al_giorno, _costano, _lavaggi, _meta_mese, _scatoloni, _tanti_prezzi)


def fatti(t: str) -> list[str]:
    for regola in _REGOLE:
        try:
            if note := regola(t):
                return note
        except (ValueError, OverflowError, ZeroDivisionError):
            return []
    return []
