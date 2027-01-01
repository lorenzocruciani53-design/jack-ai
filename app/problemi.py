"""I problemi di tutti i giorni gia' risolti, da dare all'AI insieme alla domanda (li chiama conti_comuni): bicchieri in una bottiglia, ora di arrivo, quante torte, due etti a tanto al chilo, media delle eta' (1/1/2027).

Ogni regola conta i numeri della domanda: se ne avanza uno tace, perche' un conto lasciato a meta' e' peggio di nessun conto."""
from __future__ import annotations

import math
import re

from .conti_detti import _N, _num, scritto
from .conti_pratici import _durata, _euro, _numeri, _un_solo

_TEMPO = r"(?:(\d{1,3}) or[ae](?: e (?:(\d{1,2})(?: minuti)?|(mezz[ao])|(un quarto)))?|(un'ora)(?: e (?:(\d{1,2})(?: minuti)?|(mezz[ao])|(un quarto)))?|(\d{1,4}) minuti|(mezz'ora)|(tre quarti d'ora))(?![\w/])"
_LITRI = {"litro": 1000, "litri": 1000, "l": 1000, "dl": 100, "cl": 10, "ml": 1}
_PESI = {"g": 1, "gr": 1, "grammi": 1, "grammo": 1, "hg": 100, "etto": 100, "etti": 100, "kg": 1000, "chilo": 1000, "chili": 1000}
_U = r"(litr[oi]|l|dl|cl|ml)\b"
_K = r"(g|gr|gramm[io]|hg|ett[oi]|kg|chil[oi])\b"


def _minuti(m: re.Match, da: int = 1) -> tuple[int, int]:
    """(minuti, quanti numeri in cifre conteneva la durata)."""
    o, om, omezza, oq, una, um, umezza, uq, mn, mezzora, trequarti = m.groups()[da - 1:da + 10]
    if mn:
        return int(mn), 1
    if mezzora or trequarti:
        return 30 if mezzora else 45, 0
    return int(o or 1) * 60 + int(om or um or 0) + 30 * bool(omezza or umezza) + 15 * bool(oq or uq), bool(o) + bool(om or um)


def _forchetta(t: str) -> list[str]:
    m = re.search(rf"(?<![\d,.]){_N} ?(?:-|/|o|a) ?{_N} ?(?:€|euro) (?:a testa|a persona|l'uno|ciascuno|ognuno)\b", t)
    n = _un_solo(r"\b(?:siamo|saremo|eravamo) (?:in )?(\d{1,3})\b|\bper (\d{1,3}) persone\b|\b(\d{1,3}) (?:persone|amici|invitati)\b", t)
    if not m or not n or re.search(r"\bma\b|\btranne\b|\bbambin\w+", t) or _numeri(t) != 3 or _num(m[1]) >= _num(m[2]):
        return []
    a, b, k = _num(m[1]), _num(m[2]), int(n[1] or n[2] or n[3])
    return [f"{k} persone: da {k} × {_euro(a)} = {_euro(k * a)} a {k} × {_euro(b)} = {_euro(k * b)}"]


def _quanti_dentro(t: str) -> list[str]:
    m = re.search(rf"\bda {_N} ?{_U}[^.?!\d]{{0,25}}\bquant[ie] [a-z]+(?: [a-z]+)? (?:da|di) {_N} ?{_U}", t)
    if not m or _numeri(t) != 2 or not _num(m[3]) or re.search(r"\bne (?:ho )?(?:bev\w+|tolg\w+|us\w+)|\bmezz[oa]\b|\brest\w+", t):
        return []
    a, b = _num(m[1]) * _LITRI[m[2]], _num(m[3]) * _LITRI[m[4]]
    n = a / b
    return [f"{scritto(a)} ml diviso {scritto(b)} ml = {scritto(n)}" + (f", quindi {int(n)} pieni" if n > 1 and n != int(n) else "")] if n >= 1 else []


def _ora_di_fine(t: str) -> list[str]:
    o = _un_solo(r"\b(?:part\w+|inizi\w+|cominci\w+|esc\w+|inforn\w+|sono|metto|entr\w+) (?:[a-z]+ ){0,2}?(?:alle |all'|le |l')(\d{1,2})(?:[:.](\d{2}))?(?!,?\d|[:.]\d)", t)
    if not o or int(o[1]) > 23 or int(o[2] or 0) > 59 or re.search(r"\bora (?:e|era) (?:cominci\w+|inizia\w+|partit\w+|uscit\w+)|\bfinit[oa] (?:alle|all')", t) or not re.search(r"\b(?:a che ora|quando|che ora)\b[^?.!]{0,25}\b(?:arriv\w+|fin\w+|term\w+|s?forn\w+|tolg\w+|pront\w+|esc\w+|e)\b", t):
        return []
    resto = t[:o.start()] + " " + t[o.end():]
    d = _un_solo(_TEMPO, resto)
    if not d or not re.search(r"\b(?:dur\w+|ci mett\w+|mette|impieg\w+|per|cuoc\w+|dopo|viaggio|servono|vogliono)\b[^.?!\d]{0,15}$", resto[:d.start()]):
        return []
    lungo, n = _minuti(d)
    if _numeri(resto) != n:
        return []
    fine = int(o[1]) * 60 + int(o[2] or 0) + lungo
    return [f"{int(o[1])}:{o[2] or '00'} più {_durata(lungo * 60)} fa le {fine // 60 % 24}:{fine % 60:02d}" + (" del giorno dopo" if fine >= 1440 else "")]


def _due_tonde(t: str) -> list[str]:
    d = [_num(x) for x in re.findall(rf"{_N} ?(?:cm|centimetri)\b", t)]
    if len(d) != 2 or _numeri(t) != 2 or not all(d) or d[0] == d[1] or not re.search(r"\b(?:pizz[ae]|tort[ae]|cerchi\w*|focacc\w+|tond\w+|diametr\w+|padell\w+)\b", t) or not re.search(r"\bpiu grand\w+|\bconvien\w+|\bin piu\b|\bdi piu\b", t) or re.search(r"\bcirconferenz\w+|€|\beuro\b|\balt\w+\b", t):
        return []
    a, b = sorted(d)
    return [f"conta la superficie, non il diametro: quella da {scritto(b)} cm è grande {scritto((b / a) ** 2, 2)} volte quella da {scritto(a)} cm, cioè il {scritto(((b / a) ** 2 - 1) * 100, 0)}% in più ({scritto(math.pi * b * b / 4, 0)} cm² contro {scritto(math.pi * a * a / 4, 0)})"]


def _ogni_giorno(t: str) -> list[str]:
    m = _un_solo(rf"{_N} (or[ae]|km|chilometri|pagine|minuti|bicchieri|passi|flessioni|caffe|litri) (?:a notte|al giorno|ogni giorno|ogni notte|per notte)\b", t)
    if not m or not re.search(r"\bquant[ieoa]\b", t) or re.search(r"\b(?:quanto ci|in quanto|quanti giorni)\b", t):
        return []
    resto = t[:m.start()] + " " + t[m.end():]
    g = _un_solo(r"\b(?:per|in) (?:(\d{1,3}) (giorni|settimane)|(una settimana)|(un anno))\b", resto)
    if not g or _numeri(resto) != bool(g[1]):
        return []
    n = int(g[1]) * (7 if g[2] == "settimane" else 1) if g[1] else 7 if g[3] else 365
    return [f"{scritto(_num(m[1]))} × {n} giorni = {scritto(_num(m[1]) * n)} {m[2]}"]


def _al_minuto(t: str) -> list[str]:
    m = re.search(rf"{_N} (litri|km|pagine|pezzi|metri|parole|battute)\b[^.?!\d]{{0,15}}\bin (\d{{1,4}}) (minuti|ore|giorni|secondi)\b", t)
    if not m or _numeri(t) != 2 or not int(m[3]) or not re.search(rf"\bquant[ie] {m[2]} (?:fa |sono |esce |escono |fanno )?(?:al|all'|ogni) ?(?:{ {'minuti': 'minuto', 'ore': 'ora', 'giorni': 'giorno', 'secondi': 'secondo'}[m[4]]})\b", t):
        return []
    return [f"{scritto(_num(m[1]))} diviso {m[3]} = {scritto(_num(m[1]) / int(m[3]))} {m[2]} {'all’ora' if m[4] == 'ore' else 'al ' + m[4][:-1] + 'o'}"]


def _eta_media(t: str) -> list[str]:
    m = re.search(r"\b(?:di|da|hanno|eta:?|sono) ((?:\d{1,3}(?:, ?| e )){1,11}\d{1,3})(?: anni)?\b", t)
    if not m or not re.search(r"\b(?:eta media|media delle eta|in media)\b", t):
        return []
    eta = [int(x) for x in re.findall(r"\d+", m[1])]
    resto = re.findall(r"\d+", t[:m.start()] + " " + t[m.end():])
    if resto not in ([], [str(len(eta))]):
        return []
    return [f"({' + '.join(map(str, eta))}) diviso {len(eta)} = {scritto(sum(eta) / len(eta))} anni di media"]


def _quante_torte(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,4}) (?:persone|bambini|invitati|amici|ospiti|adulti|ragazzi)\b[^.?!\d]{0,20}\b(\d{1,2}) ([a-z]{4,12}) (?:a testa|ciascuno|ognuno|l'uno|per uno)\b[^.?!\d]{0,25}\b(?:ha|sono|contiene|da|fa|ne ha|si taglia in) (\d{1,3})\b", t)
    q = re.search(r"\bquant[ei] ([a-z]{4,12})", t)
    if not m or not q or _numeri(t) != 3 or not int(m[4]) or q[1] == m[3] or q[1] in ("persone", "bambini"):
        return []
    n, k, z = int(m[1]), int(m[2]), int(m[4])
    v = n * k / z
    return [f"{n} × {k} = {n * k} {m[3]}; diviso {z} = {scritto(v)}" + (f", quindi {math.ceil(v)} {q[1]}" if v != int(v) else f" {q[1]}")]


def _etti_al_chilo(t: str) -> list[str]:
    p = re.search(rf"{_N} ?(?:€|euro)? ?(?:al|a|/) ?(?:kg|chilo)\b", t)
    if not p:
        return []
    resto = t[:p.start()] + " " + t[p.end():]
    q = _un_solo(rf"{_N} ?{_K}", resto)
    fisso = None if q else _un_solo(r"\b(mezzo chilo|un etto e mezzo|un etto|un chilo e mezzo|tre quarti di chilo|un quarto di chilo)\b", resto)
    if not q and not fisso or _numeri(resto) != bool(q) or "%" in t or not re.search(r"\bquant\w+\b[^?]{0,20}\b(?:spes\w*|spend\w+|pag\w+|cost\w+|fa|viene)\b", resto):
        return []
    if q and re.match(r" e mezzo", resto[q.end():]):   # «1 etto e mezzo», «2 chili e mezzo»
        return [f"{scritto((_num(q[1]) + .5) * _PESI[q[2]] / 1000, 3)} kg × {_euro(_num(p[1]))} al chilo = {_euro((_num(q[1]) + .5) * _PESI[q[2]] / 1000 * _num(p[1]))}"]
    g = _num(q[1]) * _PESI[q[2]] if q else {"mezzo chilo": 500, "un etto e mezzo": 150, "un etto": 100, "un chilo e mezzo": 1500, "tre quarti di chilo": 750, "un quarto di chilo": 250}[fisso[1]]
    return [f"{scritto(g / 1000, 3)} kg × {_euro(_num(p[1]))} al chilo = {_euro(g / 1000 * _num(p[1]))}"]


def _peso_perso(t: str) -> list[str]:
    m = re.search(rf"\bda {_N} ?(?:kg|chili)?\b[^.?!\d]{{0,25}}\b(?:sceso|scesa|passat[oa]|salit[oa]|dimagrit[oa]|arrivat[oa])?[^.?!\d]{{0,10}}\ba {_N}(?: ?(?:kg|chili)\b)?", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bkg\b|\bchili\b", t) or not re.search(r"\bpercentual\w+|\bche %|\bquant\w+ (?:per cento|%)", t):
        return []
    a, b = _num(m[1]), _num(m[2])
    return [f"{scritto(abs(a - b))} kg {'in meno' if b < a else 'in più'}, il {scritto(abs(a - b) / a * 100, 1)}% del peso di prima"] if a and a != b else []


def _eta_alla_nascita(t: str) -> list[str]:
    m = re.search(r"\bha (\d{2,3})(?: anni)?\b[^.?!\d]{0,12}\bio(?: ne ho| ho)? (\d{1,2})\b[^.?!\d]{0,10}\bquanti anni aveva quando (?:sono nat[oa]|mi ha avut[oa])\b", t)
    return [f"{m[1]} − {m[2]} = {int(m[1]) - int(m[2])} anni, o uno in meno secondo i mesi dei compleanni"] if m and _numeri(t) == 2 and int(m[1]) > int(m[2]) else []


_PARTI = {"meta": (1, 2), "la meta": (1, 2), "un terzo": (1, 3), "due terzi": (2, 3), "2 terzi": (2, 3), "3 quarti": (3, 4), "2 quinti": (2, 5), "3 quinti": (3, 5), "4 quinti": (4, 5), "5 sesti": (5, 6), "un quarto": (1, 4), "tre quarti": (3, 4), "un quinto": (1, 5), "due quinti": (2, 5), "tre quinti": (3, 5), "quattro quinti": (4, 5), "un sesto": (1, 6), "cinque sesti": (5, 6), "un decimo": (1, 10)}


def _una_parte(t: str) -> list[str]:
    n = re.search(r"\b(?:siamo|sono|ci sono|in)(?: in)? (\d{1,5})\b", t)
    f = [x for x in re.finditer(r"\b(?:i |il |la |l')?(" + "|".join(sorted(_PARTI, key=len, reverse=True)) + r")\b (?:sono|e|ha|hanno|porta|portano) ([a-z]+)", t)]
    q = re.search(r"\bquant[ie] (?:sono (?:i |le |gli )?)?([a-z]+)", t)
    if len(re.findall(r"\b(?:meta|terz[oi]|quart[oi]|quint[oi]|sest[oi]|decim[oi])\b", t)) != 1:
        return []
    if not n or len(f) != 1 or not q or _numeri(t) != 1 + f[0][1][0].isdigit():
        return []
    a, b = _PARTI[f[0][1]]
    tutti = int(n[1])
    if tutti * a % b:
        return []
    si = tutti * a // b
    return [f"{a}/{b} di {tutti} è {si} ({f[0][2]}); gli altri sono {tutti - si}"]


def _dose(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(g|gr|grammi|kg|ml|cl|litri|uova|cucchiai|bicchieri)\b[^.?!\d]{{0,25}}\bper (\d{{1,3}}) ([a-z]+)\b[^.?!\d]{{0,10}}\b(?:quant\w+|e)\b[^.?!\d]{{0,25}}\bper (?:farne )?(\d{{1,3}})\b", t)
    if not m or _numeri(t) != 3 or not int(m[3]) or m[4] in ("minuti", "ore", "giorni", "euro"):
        return []
    a, x, y = _num(m[1]), int(m[3]), int(m[5])
    return [f"{scritto(a)} {m[2]} diviso {x} per {y} = {scritto(a * y / x, 1)} {m[2]}"]


def _buono(t: str) -> list[str]:
    b = _un_solo(rf"{_N} ?(?:€|euro)? di buon[oi]\b|\bbuon[oi](?: [a-z]+){{0,2}} (?:da|di) {_N}", t)
    if not b or "%" in t or _numeri(t) != 2 or not re.search(r"\bquant\w+ (?:pago|devo pagare|devo aggiungere|metto|resta|mi resta|aggiungo|mi manca)\b", t) or re.search(r"\b(?:rata|rate|scad\w+|al mese|pasto)\b", t):
        return []
    spesa = _num(re.search(_N, t[:b.start()] + " " + t[b.end():])[1])
    v = _num(b[1] or b[2])
    return [f"{_euro(spesa)} meno il buono da {_euro(v)}: restano da pagare {_euro(spesa - v)}"] if spesa > v else [f"il buono da {_euro(v)} copre tutta la spesa di {_euro(spesa)}: avanzano {_euro(v - spesa)}"]


def _tempo_per_cosa(t: str) -> list[str]:
    d = _un_solo(rf"\b(?:ho|abbiamo|in) {_TEMPO}", t)
    c = _un_solo(r"\b(\d{1,3}) (?:cose|compiti|domande|esercizi|argomenti|capitoli|stanze|persone|clienti|materie|interventi)\b", t)
    if not d or not c or not int(c[1]) or not re.search(r"\bquant\w+\b[^?]{0,25}\b(?:ognun[oa]|ciascun[oa]|a testa|l'un[oa]|per uno|per una|a domanda|a persona)\b", t):
        return []
    lungo, n = _minuti(d)
    return [f"{lungo} minuti diviso {c[1]} = {_durata(lungo * 60 / int(c[1]))} per ognuno"] if _numeri(t) == n + 1 else []


def _si_scarica(t: str) -> list[str]:
    q = [_num(x) for x in re.findall(rf"{_N} ?%", t)]
    m = re.search(rf"\b(?:al |all'|ha il |ho il ){_N} ?%[^.?!\d]{{0,25}}\b(?:perde|scende|cala|consuma|si scarica)\b[^.?!\d]{{0,12}}{_N} ?% (?:ogni|all'|al) ?(ora|giorno|minuto)\b", t)
    if not m or len(q) != 2 or _numeri(t) != 2 or not q[1] or not re.search(r"\b(?:quanto dura|quando (?:si spegne|finisce|arriva)|quanto (?:resta|manca)|quante ore)\b", t):
        return []
    v = q[0] / q[1]
    return [f"{scritto(q[0])} diviso {scritto(q[1])} = " + (_durata(v * 3600) if m[3] == "ora" else f"{scritto(v, 1)} {'giorni' if m[3] == 'giorno' else 'minuti'}") + ", se continua allo stesso ritmo"]


def _andatura(t: str) -> list[str]:
    k, d = _un_solo(rf"{_N} ?(?:km|chilometri)\b(?!/h| all'ora)", t), _un_solo(rf"\bin {_TEMPO}", t)
    if not k or not d or not re.search(r"\bvelocita\b|\ba quanto (?:andavo|vado|andava|sono andat[oa])\b|\bkm/h\b", t):
        return []
    lungo, n = _minuti(d)
    return [f"{scritto(_num(k[1]))} km in {_durata(lungo * 60)} sono {scritto(_num(k[1]) / lungo * 60, 1)} km/h di media"] if lungo and _numeri(t) == n + 1 else []


def _resto_dopo(t: str) -> list[str]:
    """«Ho 50 euro, compro 3 magliette da 12 euro, quanto mi resta?»: tre volte dodici, non tre e poi dodici."""
    m = re.search(rf"\b(?:ho|avevo|parto da|con) {_N} ?(?:€|euro)[^.?!\d]{{0,30}}\b(\d{{1,3}}) ([a-z]{{3,}}(?: [a-z]{{2,}}){{0,2}}) (?:da|a) {_N} ?(?:€|euro)?(?: l'un[oa]| ciascun[oa]| cadaun[oa])?[^.?!\d]{{0,15}}[,.?]? ?(?:e )?(?:quant[oi]|cosa|che) (?:resto )?(?:mi |ne )?(?:mi )?(?:rest\w+|riman\w+|avanz\w+|danno)", t)
    if not m or _numeri(t) != 3 or "%" in t:
        return []
    a, n, p = _num(m[1]), int(m[2]), _num(m[4])
    fine = a - n * p
    return [f"{n} × {_euro(p)} = {_euro(n * p)}; {_euro(a)} meno {_euro(n * p)} = {_euro(fine)}" if fine >= 0 else f"{n} × {_euro(p)} = {_euro(n * p)}: con {_euro(a)} mancano {_euro(-fine)}"]


def _piu_cose(t: str) -> list[str]:
    """«Ho 50 euro, compro 3 magliette da 12 euro e 2 calzini da 4, quanto mi resta?»"""
    m = re.search(rf"\b(?:ho|avevo|con|parto da) {_N} ?(?:€|euro)\b(.{{10,160}}?)(?:quant[oi]|cosa|che) (?:resto )?(?:mi |ne )?(?:mi )?(?:rest\w+|riman\w+|avanz\w+|danno)", t)
    if not m or "%" in t or re.search(r"\b(?:scont\w*|offert\w+|gratis|meta|trovo|ricev\w+|guadagn\w+)\b", t):
        return []
    righe = re.findall(rf"\b(\d{{1,3}}|un|una|uno) ?([a-z][a-z' ]{{2,30}}?) (?:da|a) {_N}(?: ?(?:€|euro))?(?: l'un[oa])?(?= ?(?:,|e |\.|$))", m[2] + " ")
    conti = [(int(n) if n.isdigit() else 1, _num(p)) for n, _c, p in righe]
    if len(conti) < 2 or _numeri(t) != 1 + len(conti) + sum(n.isdigit() for n, _c, _p in righe):
        return []
    tutto, a = sum(n * p for n, p in conti), _num(m[1])
    return [" + ".join(f"{n} × {_euro(p)}" if n > 1 else _euro(p) for n, p in conti) + f" = {_euro(tutto)}; " + (f"{_euro(a)} meno {_euro(tutto)} = {_euro(a - tutto)}" if a >= tutto else f"con {_euro(a)} mancano {_euro(tutto - a)}")]


def _a_che_ora_partire(t: str) -> list[str]:
    o = _un_solo(r"\b(?:arriv\w+|essere|volo|treno|appuntamento|lezione|visita|entro)\b[^.?!\d]{0,30}?\b(?:alle |all'|delle |dell'|le )(\d{1,2})(?:[:.](\d{2}))?(?!,?\d|[:.]\d)", t)
    if not o or int(o[1]) > 23 or int(o[2] or 0) > 59 or not re.search(r"\ba che ora\b", t):
        return []
    resto = t[:o.start()] + " " + t[o.end():]
    d = _un_solo(_TEMPO, resto)
    if not d or not (re.search(r"\b(?:ci mett\w+|ci vogliono|ci vuole|dista|viaggio|strada)\b[^.?!\d]{0,15}$", resto[:d.start()]) and re.search(r"\b(?:part\w+|usc\w+|esc\w+)\b", resto) or re.match(r" prima\b", resto[d.end():])):
        return []
    lungo, n = _minuti(d)
    if _numeri(resto) != n:
        return []
    via = int(o[1]) * 60 + int(o[2] or 0) - lungo
    return [f"{int(o[1])}:{o[2] or '00'} meno {_durata(lungo * 60)} fa le {via // 60 % 24}:{via % 60:02d}" + (" del giorno prima" if via < 0 else "")]


def _quanto_ne_prendo(t: str) -> list[str]:
    p = re.search(rf"{_N} ?(?:€|euro)? ?(?:al|a|/) ?(kg|chilo|etto|all'etto)\b|{_N} ?(?:€|euro)? all'etto\b", t)
    if not p:
        return []
    chilo = _num(p[3]) * 10 if p[3] else _num(p[1]) * (10 if "etto" in p[2] else 1)
    resto = t[:p.start()] + " " + t[p.end():]
    if _numeri(resto) == 0 and p[3] and re.search(r"\bal (?:kg|chilo)\b", resto):
        return [f"{_euro(_num(p[3]))} all'etto × 10 = {_euro(chilo)} al chilo"]
    s = _un_solo(rf"\bcon {_N} ?(?:€|euro)\b", resto)
    if not s or _numeri(resto) != 1 or not chilo or not re.search(r"\bquant\w+\b", t):
        return []
    g = _num(s[1]) / chilo * 1000
    return [f"{_euro(_num(s[1]))} diviso {_euro(chilo)} al chilo = {scritto(g, 0)} g"]


def _al_metro_o_l_uno(t: str) -> list[str]:
    if m := re.search(rf"\b(?:pagat\w+|costa\w*|vale) {_N} ?(?:€|euro)?[^.?!\d]{{0,20}} {_N} (?:mq|metri quadr\w+|m2)\b[^?]{{0,12}}\bquanto\b[^?]{{0,15}}\bal (?:mq|metro)", t):
        a, b = _num(m[1]), _num(m[2])
        return [f"{_euro(a)} diviso {scritto(b)} = {_euro(a / b)} al metro quadro"] if b and _numeri(t) == 2 else []
    m = re.search(rf"\b(?:pacco|confezione|cassa|scatola|cartone|set) (?:da|di|con) (\d{{1,4}}) ([a-z]+)\b[^.?!\d]{{0,20}}\b(?:costa|a|viene|pagat\w+) {_N}[^?\d]{{0,15}}\bquanto\b[^?]{{0,15}}\b(?:una?|l'un[oa]|ognun[oa]|ciascun[oa]|cadaun[oa])\b", t)
    if not m or _numeri(t) != 2 or not int(m[1]):
        return []
    v = _num(m[3]) / int(m[1])
    return [f"{_euro(_num(m[3]))} diviso {m[1]} = {_euro(v) if v >= .1 else scritto(v, 3) + ' €'} l'una"]


def _quota_su(t: str) -> list[str]:
    """«27 domande giuste su 40», «su 1200 iscritti hanno votato 780»."""
    if "%" in t or _numeri(t) != 2 or not re.search(r"\b(?:percentual\w+|affluenza|per cento|in percento)\b", t) or re.search(r"€|\beuro\b", t):
        return []
    m = re.search(rf"{_N} (?:[a-z]+ ){{0,3}}su {_N}\b", t) or re.search(rf"\bsu (?P<b>\d[\d.]*) [a-z]+[^.?!\d]{{0,25}}\b(?:\w+ ){_N}", t)
    if not m:
        return []
    a, b = (_num(m[2]), _num(m["b"])) if "b" in m.re.groupindex else (_num(m[1]), _num(m[2]))
    return [f"{scritto(a)} diviso {scritto(b)} = {scritto(a / b * 100, 1)}%"] if 0 < a <= b else []


def _copre(t: str) -> list[str]:
    """Il seme, il concime: tanti grammi al metro quadro. La vernice la sa gia' conti_comuni."""
    g = _un_solo(rf"{_N} ?(g|grammi|ml) (?:al|per|a|ogni) (?:mq|m2|metro quadr[oa]t?o?)\b", t)
    if not g:
        return []
    resto = t[:g.start()] + " " + t[g.end():]
    a, l = _un_solo(rf"{_N} ?(?:m |metri )?(?:x|per) ?{_N}", resto), _un_solo(rf"{_N} ?(?:mq|metri quadr\w+|m2)\b", resto)
    if (a is None) == (l is None) or _numeri(resto) != (2 if a else 1):
        return []
    area = _num(a[1]) * _num(a[2]) if a else _num(l[1])
    tot = area * _num(g[1])
    sigla = "g" if g[2] != "ml" else "ml"
    return [f"{scritto(area)} metri quadrati × {scritto(_num(g[1]))} {sigla} = {scritto(tot)} {sigla}" + (f", cioè {scritto(tot / 1000, 2)} {'kg' if sigla == 'g' else 'litri'}" if tot >= 1000 else "")]


def _si_riempie(t: str) -> list[str]:
    a, b = _un_solo(rf"{_N} litri\b(?! (?:al|all'|a|ogni) ?(?:minuto|ora|secondo))", t), _un_solo(rf"{_N} litri (?:al|all'|a|ogni) ?(minuto|ora|secondo)\b", t)
    if not a or not b or _numeri(t) != 2 or not _num(b[1]) or not re.search(r"\b(?:in )?quant[oi]\b", t):
        return []
    s = _num(a[1]) / _num(b[1]) * {"minuto": 60, "ora": 3600, "secondo": 1}[b[2]]
    return [f"{scritto(_num(a[1]))} diviso {scritto(_num(b[1]))} = circa {_durata(round(s / 60) * 60 if s > 300 else s)}"]


def _un_po_per_volta(t: str) -> list[str]:
    """«Se risparmio 50 euro a settimana quando arrivo a 2000?», «devo restituire 3600 euro, pago 150 al mese»."""
    p = _un_solo(rf"{_N} ?(?:€|euro)? (al mese|a settimana|al giorno|alla settimana|ogni mese|ogni settimana|ogni giorno)\b", t)
    if not p or _numeri(t) != 2 or not _num(p[1]) or re.search(r"%|\binteress\w+|\btass\w+|\bpagine\b|\bstipendio\b", t) or not re.search(r"\b(?:quando (?:arriv\w+|finisc\w+|avro)|in quanto\b|in quanti|quant[ie] (?:mesi|settimane|giorni)|quanto ci (?:metto|vuole))\b", t) or not re.search(r"\b(?:risparmi\w+|mett\w+|restitu\w+|debito|pag\w+|dev\w+)\b", t):
        return []
    tutto = _num(re.search(_N, t[:p.start()] + " " + t[p.end():])[1])
    n, che = tutto / _num(p[1]), "mesi" if "mese" in p[2] else "settimane" if "settimana" in p[2] else "giorni"
    if n < 1:
        return []
    k = math.ceil(n - 1e-9)
    anni = f", cioè {_anni(k)}" if che == "mesi" and k >= 12 else f", circa {scritto(k / 4.345, 0)} mesi" if che == "settimane" and k > 8 else ""
    return [f"{_euro(tutto)} diviso {_euro(_num(p[1]))} = {scritto(n, 1)}, quindi {k} {che}{anni}, senza interessi"]


def _anni(mesi: int) -> str:
    a, m = divmod(mesi, 12)
    return f"{a} {'anno' if a == 1 else 'anni'}" + (f" e {m} {'mese' if m == 1 else 'mesi'}" if m else "")


def _quota_di_quota(t: str) -> list[str]:
    m = re.search(rf"\b(?:il |l')?{_N} ?% (?:di |del |dell')(?:il |l')?{_N} ?% (?:di|su) {_N}", t)
    if not m or _numeri(t) != 3:
        return []
    a, b, c = (_num(m[i]) for i in (1, 2, 3))
    return [f"il {scritto(b)}% di {scritto(c)} è {scritto(c * b / 100)}, e il {scritto(a)}% di questo è {scritto(c * b * a / 10000)}"]


def _maggiorate(t: str) -> list[str]:
    o, q, p = _un_solo(rf"{_N} ore\b", t), _un_solo(rf"{_N} ?%", t), _un_solo(rf"\b(?:a|paga(?: oraria)?(?: di)?) {_N}(?: ?(?:€|euro))?(?: l'ora| all'ora)?(?! ?%)", t)
    if not o or not q or not p or _numeri(t) != 3 or not re.search(r"\bmaggiora\w+", t) or not re.search(r"\bstraordinar\w+|\bnotturn\w+|\bfestiv\w+", t):
        return []
    h, k, e = _num(o[1]), _num(q[1]), _num(p[1])
    uno = e * (1 + k / 100)
    return [f"{_euro(e)} più il {scritto(k)}% = {scritto(uno, 3)} € l'ora; × {scritto(h)} ore = {_euro(h * uno)} lordi"]


def _ore_in_cifre(t: str) -> str:
    """«Alle 6 e mezza» -> «alle 6:30», «le 8 meno un quarto» -> «le 7:45»."""
    def cambia(m: re.Match) -> str:
        o = int(m[2]) * 60 + {"e mezz": 30, "e un q": 15, "e tre ": 45, "e 3 qu": 45, "meno u": -15, "meno 1": -15}[m[3][:6]]
        return f"{m[1]}{o // 60 % 24}:{o % 60:02d}"
    return re.sub(r"\b(alle |le |delle |dalle )(\d{1,2}) (e mezz[ao]|e un quarto|e (?:tre|3) quarti|meno (?:un|1) quarto)\b", cambia, t)


def fatti(t: str) -> list[str]:
    t = _ore_in_cifre(t)
    for regola in (_piu_cose, _a_che_ora_partire, _quanto_ne_prendo, _al_metro_o_l_uno, _quota_su, _copre, _si_riempie, _un_po_per_volta, _quota_di_quota, _maggiorate, _resto_dopo, _forchetta, _quanti_dentro, _ora_di_fine, _due_tonde, _ogni_giorno, _al_minuto, _eta_media, _quante_torte, _etti_al_chilo, _peso_perso, _eta_alla_nascita, _una_parte, _dose, _buono, _tempo_per_cosa, _si_scarica, _andatura):
        if note := regola(t):
            return note
    return []
