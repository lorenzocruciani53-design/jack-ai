"""Altri problemi gia' risolti accanto alla domanda (1/1/2027): quale confezione conviene, quanto resto, a che ora esco, la teglia piu' grande, la dose nel secchio, i gradini, l'abbonamento o i biglietti.

Come in problemi_svelti.py (li chiama conti_comuni, per ultimi): ogni regola conta i numeri, e se ne avanza uno tace."""
from __future__ import annotations

import math
import re

from .conti_detti import _N, _num, scritto
from .conti_pratici import _euro, _numeri, _un_solo

_E = r"(?: ?(?:€|euro))"
_UN = {"litri": ("litro", 1000, "v"), "litro": ("litro", 1000, "v"), "l": ("litro", 1000, "v"), "ml": ("litro", 1, "v"), "cl": ("litro", 10, "v"), "kg": ("kg", 1000, "p"), "chili": ("kg", 1000, "p"), "chilo": ("kg", 1000, "p"),
       "g": ("kg", 1, "p"), "gr": ("kg", 1, "p"), "grammi": ("kg", 1, "p"), "etti": ("kg", 100, "p")}
_MIS = r"(litri|litro|l|ml|cl|kg|chili|chilo|grammi|gr|g|etti)"


def _quale_conviene(t: str) -> list[str]:
    """«Detersivo 2 litri a 5,60 o 3 litri a 7,90?», «un pacco da 12 costa 4,80 e uno da 20 costa 7», «4 da 125 g a 1,89 oppure 500 g a 1,69»."""
    if not re.search(r"\bconvien\w+|\bcosta meno\b|\bmeglio\b|\bquale\b|\b(?:o|oppure)\b.{0,40}$", t):
        return []
    pezzi = list(re.finditer(rf"(?:\b(\d{{1,3}}) ?(?:x|da|per) ?)?{_N} ?{_MIS} (?:a|costa|costano|viene|vengono|per) {_N}{_E}?", t))
    if len(pezzi) == 2 and _numeri(t) == sum(2 + bool(m[1]) + (0) for m in pezzi) and _UN[pezzi[0][3]][2] == _UN[pezzi[1][3]][2]:
        voci = []
        for m in pezzi:
            nome, peso, _ = _UN[m[3]]
            voci.append((_num(m[4]) / ((int(m[1]) if m[1] else 1) * _num(m[2]) * peso / 1000), f"{m[1] + ' da ' if m[1] else ''}{m[2]} {m[3]}", nome))
        a, b = voci
        if min(a[0], b[0]) <= 0:
            return []
        meno = min(voci)
        return [f"{a[1]}: {_euro(a[0])} al {a[2]}; {b[1]}: {_euro(b[0])} al {b[2]}: " + ("costano uguale" if abs(a[0] - b[0]) < .005 else f"conviene {meno[1]}")]
    pezzi = list(re.finditer(rf"\bd[ai] (\d{{1,4}})(?: [a-z]{{3,12}})? (?:costa|costano|a|viene|sta a) {_N}{_E}?", t))
    if len(pezzi) == 2 and _numeri(t) == 4 and all(int(m[1]) for m in pezzi):
        a, b = (( _num(m[2]) / int(m[1]), m[1]) for m in pezzi)
        return [f"quello da {a[1]}: {_centesimi(a[0])} l'uno; quello da {b[1]}: {_centesimi(b[0])} l'uno: " + ("costano uguale" if abs(a[0] - b[0]) < .0005 else f"conviene quello da {min(a, b)[1]}, se li usi tutti")]
    return []


quale_conviene = _quale_conviene   # conti_comuni la chiama solo se non ha gia' risposto coi suoi prezzi


def _centesimi(v: float) -> str:
    return f"{scritto(round(v * 100, 1))} centesimi" if v < 1 else _euro(v)


def _quanto_resto(t: str) -> list[str]:
    p = _un_solo(rf"\b(?:pago|do|ho|pagando|dando) (?:con )?(?:una banconota da |un pezzo da |un biglietto da )?{_N}{_E}?", t)
    if not p or not re.search(r"\b(?:quanto|che|di) resto\b|\bquanto (?:mi danno|mi da|mi devono) (?:di resto|indietro)\b|\bresto di quanto\b", t):
        return []
    fuori = t[:p.start()] + " " + t[p.end():]
    voci = list(re.finditer(rf"{_N} ?(?:kg|chili|litri|l|pezzi|etti)?(?: di)? ?[a-z]{{0,14}} ?(?:a|da) {_N}{_E}?", fuori))
    if not voci or _numeri(fuori) != 2 * len(voci) or "etti" in t:
        return []
    tot = sum(_num(m[1]) * _num(m[2]) for m in voci)
    v = _num(p[1]) - tot
    return [f"{' + '.join(f'{m[1]} × {m[2]}' for m in voci)} = {_euro(tot)}; {_euro(_num(p[1]))} meno {_euro(tot)} = " + (f"{_euro(v)} di resto" if v >= 0 else f"mancano {_euro(-v)}")]


def _quanti_ne_prendo(t: str) -> list[str]:
    s = _un_solo(rf"\bcon {_N}{_E}", t)
    c = _un_solo(rf"\b(?:se (?:costa|costano|viene|vengono|stanno|sta)|(?:da|a)) (?:a )?{_N}{_E}?(?: l'uno| l'una| ciascuno| ognuno)?(?=$| ?[?.!])", t)
    if not s or not c or _numeri(t) != 2 or not _num(c[1]) or not re.search(r"\bquant[ie] [a-z]+(?: [a-z]+)? (?:posso|potrei|riesco|compro|prendo|ci)\b", t) or "litri" in t:
        return []
    n = math.floor(_num(s[1]) / _num(c[1]) + 1e-9)
    return [f"{scritto(_num(s[1]))} diviso {scritto(_num(c[1]))} = {n} interi, e avanzano {_euro(_num(s[1]) - n * _num(c[1]))}"]


def _abbonamento_o_biglietti(t: str) -> list[str]:
    b = _un_solo(rf"\b(?:biglietto|corsa|ingresso|entrata|singolo|biglietti)(?: singol[ao])?(?: costa| a| da)? {_N}", t)
    a = _un_solo(rf"\babbonamento(?: mensile| annuale)?(?: costa| a| da)? {_N}", t)
    n = _un_solo(r"\b(\d{1,3}) (?:viaggi|corse|volte|ingressi|biglietti|entrate)\b(?: al giorno)?", t)
    g = _un_solo(r"\bper (\d{1,3}) giorni\b", t)
    if not (a and b and n) or not _num(b[1]) or _numeri(t) != 3 + bool(g) or bool(g) != ("al giorno" in n[0]):
        return []
    volte = int(n[1]) * (int(g[1]) if g else 1)
    tot, abb = volte * _num(b[1]), _num(a[1])
    return [f"{volte} volte × {_euro(_num(b[1]))} = {_euro(tot)}, l'abbonamento {_euro(abb)}: " + (f"conviene l'abbonamento, {_euro(tot - abb)} in meno" if tot > abb else f"convengono i biglietti, {_euro(abb - tot)} in meno" if tot < abb else "è uguale") + f"; l'abbonamento conviene da {math.floor(abb / _num(b[1]) + 1e-9) + 1} volte in su"]


def _noleggio(t: str) -> list[str]:
    g = _un_solo(rf"{_N}{_E}? (?:al giorno|a giorno|ogni giorno)[^.?!\d]{{0,12}}\bper (\d{{1,3}}) giorni\b", t)
    k = _un_solo(rf"{_N}{_E}? (?:al|a|ogni) (?:km|chilometro)\b[^.?!\d]{{0,14}}{_N} ?(?:km|chilometri)\b", t)
    if not g or not k or _numeri(t) != 4:
        return []
    a, b = _num(g[1]) * int(g[2]), _num(k[1]) * _num(k[2])
    return [f"{_euro(a)} per {g[2]} giorni + {_euro(b)} per {k[2]} km = {_euro(a + b)}"]


def _a_testa_misto(t: str) -> list[str]:
    """«Volo 120 a testa, hotel 300 in tutto, siamo in 4, quanto a testa?»"""
    n = _un_solo(r"\b(?:siamo in|in|siamo) (\d{1,2})\b(?! ?(?:€|euro|giorni|notti))", t)
    testa = list(re.finditer(rf"\b([a-z]{{3,14}}) (?:a |da |costa |di )?{_N}{_E}? (?:a testa|a persona|ciascuno|l'uno)\b", t))
    tutto = list(re.finditer(rf"\b([a-z]{{3,14}}) (?:a |da |costa |di )?{_N}{_E}? (?:in tutto|in totale|totali|da dividere|complessivi)\b", t))
    if not n or int(n[1]) < 2 or not testa or not tutto or _numeri(t) != 1 + len(testa) + len(tutto):
        return []
    k = int(n[1])
    a, b = sum(_num(m[2]) for m in testa), sum(_num(m[2]) for m in tutto)
    return [f"{_euro(a)} a testa + {_euro(b)} diviso {k} = {_euro(a + b / k)} a testa, {_euro(a * k + b)} in tutto"]


def _mensilita(t: str) -> list[str]:
    n = _un_solo(r"\b(?:per|su|x|con|in) (12|13|14|15) (?:mensilita|mesi|mensili)\b", t)
    s = _un_solo(rf"(?<![\d.,]){_N}{_E}?(?= (?:lord|nett|per|al|all'|euro|€|di|l'anno|su|x|con))", t)
    if not n or not s or _numeri(t) != 2:
        return []
    v, k = _num(s[1]), int(n[1])
    if re.search(r"\bral\b|\ball'anno quanto\b|\bquanto (?:all'anno|l'anno|annu\w+)\b", t) and not re.search(r"\b(?:al mese|mensile) (?:\w+ )?(?:su|per|in)\b", t) and v < 15000:
        return [f"{_euro(v)} × {k} = {_euro(v * k)} all'anno"]
    if re.search(r"\b(?:all'anno|l'anno|annui?|ral|annual\w+)\b", t) and re.search(r"\bal mese\b|\bmensil\w+ lord\w+", t) and v >= 5000:
        return [f"{_euro(v)} diviso {k} = {_euro(v / k)} a mensilità"]
    return []


def _somma_di_ore(t: str) -> list[str]:
    giorni = r"lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica"
    voci = list(re.finditer(rf"\b(?:{giorni}):? (\d{{1,2}})(?:,5)? or[ae](?: e (mezz[ao]|un quarto|3 quarti|tre quarti|\d{{1,2}})(?: minuti)?)?", t))
    if len(voci) < 2 or len(re.findall(rf"\b(?:{giorni})\b", t)) != len(voci) or re.search(r"\d,\d", t) or not re.search(r"\btotale\b|\bin tutto\b|\bquant[eo]\b|\bsomma\b", t):
        return []
    minuti = sum(int(m[1]) * 60 + {"": 0, "mezzo": 30, "mezza": 30, "un quarto": 15, "3 quarti": 45, "tre quarti": 45}.get(m[2] or "", int(m[2]) if (m[2] or "").isdigit() else 0) for m in voci)
    cifre = sum(1 + bool(re.search(r"\d", m[2] or "")) for m in voci)
    if _numeri(t) != cifre:
        return []
    return [f"in tutto {minuti // 60} ore" + (f" e {minuti % 60} minuti" if minuti % 60 else "")]


def _ora(h: int) -> str:
    return f"{h // 60 % 24}:{h % 60:02d}"


def _esco_alle(t: str) -> list[str]:
    """«Il treno parte alle 7:42, ci metto 25 minuti e voglio arrivare 10 minuti prima»."""
    h = _un_solo(r"\b(?:parte|inizia|comincia|apre|e|ho|ce l'ho|devo essere (?:li|la)|appuntamento|lezione|visita|entro)(?: [a-z]+){0,3} (?:alle|all'|per le) ?(\d{1,2})(?:[:.](\d\d))?\b", t)
    c = _un_solo(r"\b(?:ci metto|ci vogliono|impiego|dista|a|ci metto circa|strada di) (\d{1,3}) minuti\b", t)
    a = _un_solo(r"\b(\d{1,3}) minuti (?:prima|di anticipo)\b|\banticipo di (\d{1,3}) minuti\b", t)
    if not h or not c or not a or int(h[1]) > 23 or _numeri(t) != 3 + 0 * bool(h[2]) + (1 if h[2] and "." not in h[0] else 0):
        return []
    prima = int(a[1] or a[2])
    arrivo = int(h[1]) * 60 + int(h[2] or 0) - prima
    return [f"per essere lì alle {_ora(arrivo)} ({prima} minuti prima) con {c[1]} minuti di strada si esce alle {_ora(arrivo - int(c[1]))}"]


def _finisce_entro(t: str) -> list[str]:
    d = _un_solo(r"\b(\d{1,2}) or[ae](?: e (\d{1,2}|mezza|mezzo|un quarto|3 quarti))?(?: minuti)?\b", t)
    h = _un_solo(r"\b(?:sono le|inizia alle|comincia alle|se inizia alle|parto alle|lo metto alle) (\d{1,2})[:.](\d\d)\b", t)
    if not d or not h or "mezzanotte" not in t or not re.search(r"\bfinisc\w+|\barriv\w+", t):
        return []
    m = {"mezza": 30, "mezzo": 30, "un quarto": 15, "3 quarti": 45}.get(d[2] or "", int(d[2]) if (d[2] or "").isdigit() else 0)
    fine = int(h[1]) * 60 + int(h[2]) + int(d[1]) * 60 + m
    return [f"finisce alle {_ora(fine)}: " + (f"{fine - 1440} minuti dopo mezzanotte" if fine > 1440 else "giusto a mezzanotte" if fine == 1440 else f"{1440 - fine} minuti prima di mezzanotte")]


def _cottura(t: str) -> list[str]:
    k = _un_solo(rf"{_N} ?(?:kg|chili)\b", t)
    m = _un_solo(r"\b(\d{1,3}) minuti (?:ogni|al|per|per ogni|a) (?:kg|chilo)\b", t)
    p = _un_solo(r"\b(?:piu|\+|e altri|piu altri) (\d{1,3}) minuti\b", t)
    if not k or not m or _numeri(t) != 2 + bool(p):
        return []
    tot = _num(k[1]) * int(m[1]) + (int(p[1]) if p else 0)
    return [f"{scritto(_num(k[1]))} × {m[1]}" + (f" + {p[1]}" if p else "") + f" = {scritto(tot)} minuti" + (f", cioè {int(tot) // 60} {'ora' if tot < 120 else 'ore'} e {round(tot) % 60} minuti" if tot >= 60 else "")]


def _quanti_vengono(t: str) -> list[str]:
    h = _un_solo(rf"\bho {_N} ?(?:g|gr|grammi|kg|ml|uova|litri)\b", t)
    r = _un_solo(rf"\b(?:ne vuole|ne servono|vuole|servono|ce ne vogliono|ne chiede) {_N} ?(?:g|gr|grammi|ml|kg|uova|litri)? (?:per|ogni) (\d{{1,3}}) ([a-z]{{4,14}})\b", t)
    if not h or not r or _numeri(t) != 3 or not _num(r[1]) or not re.search(r"\bquant[ei]\b", t) or "kg" in t and re.search(r"\b(?:g|gr|grammi)\b", t):
        return []
    v = _num(h[1]) / _num(r[1])
    return [f"{scritto(_num(h[1]))} diviso {scritto(_num(r[1]))} = {scritto(v)} volte la ricetta: {math.floor(v * int(r[2]) + 1e-9)} {r[3]}"]


def _stampo(t: str) -> list[str]:
    """Lo stampo tondo piu' grande: conta il quadrato del diametro."""
    if not re.search(r"\b(?:stampo|teglia|tortiera)\b", t) or re.search(r"\brettangol\w+|\bquadrat[oa]\b|\d ?[x×] ?\d", t) or _numeri(t) != 2:
        return []
    m = re.findall(r"(?<![\d.,])(1[4-9]|2\d|3\d|40)(?: ?cm)?\b(?![.,]\d)", t)
    if len(m) != 2 or m[0] == m[1]:
        return []
    a, b = int(m[0]), int(m[1])
    return [f"da {a} a {b} cm, stampi tondi: ({b} diviso {a}) al quadrato = {scritto((b / a) ** 2)}: le dosi si moltiplicano per {scritto(round((b / a) ** 2, 1))} a parità di altezza"]


def _diluito(t: str) -> list[str]:
    m = _un_solo(r"\b1 ?(?:a|:|/|su) ?(\d{1,3})\b", t)
    a = _un_solo(rf"{_N} ?(litri|litro|l|ml) (?:d'|di )?acqua\b", t)
    if not m or not a or _numeri(t) != 3 or not re.search(r"\bdilu\w+", t) or not int(m[1]):
        return []
    ml = _num(a[1]) * (1 if a[2] == "ml" else 1000)
    return [f"una parte ogni {m[1]} d'acqua: {scritto(ml)} ml diviso {m[1]} = {scritto(ml / int(m[1]), 0)} ml"]


def _dose_per_litro(t: str) -> list[str]:
    d = _un_solo(rf"{_N} ?(ml|g|gr|grammi|gocce|tappi|cucchiai|misurini) (?:per|ogni|a|al) (?:ogni )?(?:1 )?litro\b", t)
    s = _un_solo(rf"\b(?:secchio|annaffiatoio|innaffiatoio|tanica|vasca|acquario|serbatoio|bidone|pompa|spruzzino)\b[^.?!\d]{{0,10}}\bda {_N} ?(?:litri|l)\b|\bper {_N} ?litri\b", t)
    if not d or not s or _numeri(t) - bool(re.search(r"\b1 litro\b", t)) != 2:
        return []
    l = _num(s[1] or s[2])
    return [f"{scritto(_num(d[1]))} × {scritto(l)} = {scritto(_num(d[1]) * l)} {d[2]}"]


def _giri_di_recinto(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}", t)
    g = _un_solo(r"\b(?:con |a )?(\d{1,2}) (?:giri|file|fili)\b", t)
    if not m or not g or _numeri(t) != 3 or not re.search(r"\brecint\w+|\bperimetro\b|\bfilo\b|\brete\b", t):
        return []
    p = 2 * (_num(m[1]) + _num(m[2]))
    return [f"il giro è 2 × ({scritto(_num(m[1]))} + {scritto(_num(m[2]))}) = {scritto(p)} metri; per {g[1]} giri {scritto(p * int(g[1]))} metri"]


def _cornice(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:cm)? ?(?:x|per) ?{_N}", t)
    c = _un_solo(rf"\b(?:cornice|bordo|passepartout)\b[^.?!\d]{{0,14}}{_N}", t)
    if not m or not c or _numeri(t) != 3 or not re.search(r"\bmisur\w+|\bestern\w+|\bquanto\b|\bgrande\b", t):
        return []
    a, b, k = _num(m[1]), _num(m[2]), _num(c[1])
    return [f"la cornice si conta due volte per lato: {scritto(a + 2 * k)} × {scritto(b + 2 * k)}"]


def _pannelli(t: str) -> list[str]:
    m = list(re.finditer(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}", t))
    if len(m) != 2 or _numeri(t) != 4 or not re.search(r"\b(?:pannell[io]|lastr[ae]|tavol[ie]|tappeti|materassin[io]|tende|post[oi] auto|ombrelloni)\b", t) or not re.search(r"\bquant[ie]\b", t):
        return []
    a, b, c, d = (_num(x) for k in m for x in (k[1], k[2]))
    if min(a, b, c, d) <= 0 or max(c, d) > max(a, b):
        return []
    f = lambda x, y: math.floor(x / y + 1e-9)   # noqa: E731
    dritti, girati = f(a, c) * f(b, d), f(a, d) * f(b, c)
    return [f"messi in file tutti nello stesso verso: {scritto(a)}×{scritto(b)} ne tiene {max(dritti, girati)} (nell'altro verso {min(dritti, girati)}), senza contare bordi e passaggi"]


def _gradini(t: str) -> list[str]:
    h = _un_solo(rf"\b(?:altezza|alta|dislivello|salire|alto)(?: di| da)? {_N} ?(?:m|metri|cm)?\b", t)
    g = _un_solo(r"\b(?:gradin[oi]|alzat[ae])(?: da| di| alt[ioe]| alte)*(?: circa)? (\d{1,2})(?:,\d)? ?(?:cm)?\b", t)
    if not h or not g or _numeri(t) != 2 or not re.search(r"\bquant[ie]\b", t):
        return []
    cm = _num(h[1]) * (100 if _num(h[1]) < 20 else 1)
    n = round(cm / int(g[1]))
    return [f"{scritto(cm)} cm diviso {g[1]} = {scritto(cm / int(g[1]), 1)}: {n} gradini da {scritto(cm / n, 1)} cm l'uno, perché devono essere tutti uguali"] if n > 1 else []


def _il_triplo_dell_altro(t: str) -> list[str]:
    m = _un_solo(r"\b(?:uno|una|il piccolo|la piccola|il primo|la prima) (?:ne )?ha (\d{1,3})(?: anni| euro)? e (?:l'altr[oa]|il grande|la grande|il secondo|la seconda) (?:ne ha )?(?:il |la )?(doppio|triplo|quadruplo|meta)\b", t)
    if not m or not re.search(r"\bquant[ie]\b", t):
        return []
    k = {"doppio": 2, "triplo": 3, "quadruplo": 4, "meta": .5}[m[2]]
    return [f"{m[1]} × {scritto(k)} = {scritto(int(m[1]) * k)}; insieme {scritto(int(m[1]) * (1 + k))}"]


_REGOLE = (_quanto_resto, _quanti_ne_prendo, _abbonamento_o_biglietti, _noleggio, _a_testa_misto, _mensilita, _somma_di_ore, _esco_alle, _finisce_entro, _cottura, _quanti_vengono, _stampo, _diluito, _dose_per_litro,
           _giri_di_recinto, _cornice, _pannelli, _gradini, _il_triplo_dell_altro)


def fatti(t: str) -> list[str]:
    for regola in _REGOLE:
        if note := regola(t):
            return note
    return []
