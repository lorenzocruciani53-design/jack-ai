"""Altri conti di tutti i giorni gia' fatti, da dare all'AI insieme alla domanda (conti_comuni.py li chiama): le parti disuguali, il prezzo di prima dello
sconto, il 3x2, gli operai che diventano 4, le piastrelle per una stanza, il parcheggio a ore (1/1/2027).

Il testo arriva gia' liscio: minuscolo, senza accenti, coi numeri in cifre. Una regola che non e' sicura non dice niente: meglio nessun conto che uno di traverso."""
from __future__ import annotations

import math
import re

from . import lavoro_in_tanti
from .conti_detti import _N, _num, scritto

_E = r" ?(?:€|euro)?"
_SOLDI = rf"(?:€ ?)?{_N} ?(?:€|euro)?"
_QUANTO = re.compile(r"\bquant\w*\b|\?")


def _euro(v: float) -> str:
    t = scritto(round(v + 1e-9, 2))   # 24,90 × 0,15 fa 3,735: si arrotonda a 3,74
    return (t + "0" if "," in t and len(t.split(",")[1]) == 1 else t) + " €"


def _parti_diverse(t: str) -> list[str]:
    """«120 euro in 4 ma uno paga doppio», «82 euro in 5, 2 sono bambini e pagano la meta'»."""
    m = re.search(rf"(?:€ ?)?{_N}{_E}[^.?!\d]{{0,25}}\b(?:in|tra|fra) (?:noi )?(\d{{1,2}})\b(?! ?(?:rate|mesi|anni|giorni|ore|euro|€))", t)
    if m:
        totale, n = _num(m[1]), int(m[2])
    elif (m := re.search(rf"\bsiamo (?:tutti )?in (\d{{1,2}})\b(?! ?(?:euro|€))[^?!\d]{{0,40}}(?:€ ?)?{_N} ?(?:€|euro)", t)):
        totale, n = _num(m[2]), int(m[1])
    else:
        return []
    resto = t[m.end():]
    if len(re.findall(r"\d+", resto)) > 1 or not 2 <= n <= 40:
        return []
    d = re.search(r"\b(?:(\d{1,2}|un[ao]?|il|la|al|alla|ma|io) ?[^.?!\d%]{0,40}?)\b(?:pag\w+ |prend\w+ |val\w+ |cont\w+ |spett\w+ |tocc\w+ |va )?(?:il |la |per )?(doppio|meta|triplo)\b(?! (?:prezzo|stagione|mese|settimana))", resto)
    if not d or len(re.findall(r"\b(?:doppio|meta|triplo)\b", resto)) > 1:
        return []
    quanti, peso = int(d[1]) if d[1].isdigit() else 1, {"doppio": 2, "meta": .5, "triplo": 3}[d[2]]
    if not 0 < quanti < n:
        return []
    una = totale / (n - quanti + quanti * peso)
    come = {2: "il doppio", .5: "la metà", 3: "il triplo"}[peso]
    return [f"{_euro(totale)} in {n}, con {'uno che conta' if quanti == 1 else f'{quanti} che contano'} {come} degli altri: {scritto(n - quanti + quanti * peso)} parti, quindi {_euro(una)} "
            f"ognuno degli altri {n - quanti} e {_euro(una * peso)} {'lui' if quanti == 1 else 'quelli'}"]


def _prezzo_di_prima(t: str) -> list[str]:
    if not re.search(r"\b(?:quanto (?:costava|era|valeva|veniva)|prezzo (?:originale|iniziale|pieno|di partenza|prima)|costava prima)\b", t) or len(re.findall(r"\d%", t)) != 1:
        return []
    q = re.search(rf"\b(?:scont\w+|ribass\w+|sald[oi])[^.?!\d]{{0,15}}{_N}%|{_N}% di (?:sconto|ribasso)", t)
    soldi = [x for x in re.findall(rf"{_N}(?!%)(?! ?(?:%|per ?cento))(?= ?(?:€|euro|$|[,?. ]))", t) if x]
    quota = _num(q[1] or q[2]) if q else 0
    soldi = [v for v in (_num(x) for x in soldi) if v != quota]
    if not 0 < quota < 100 or len(soldi) != 1:
        return []
    return [f"{_euro(soldi[0])} sono il {scritto(100 - quota)}% del prezzo di prima: prima costava {_euro(soldi[0] / (1 - quota / 100))} (il {scritto(quota)}% si toglie da quello, non si aggiunge a {scritto(soldi[0])})"]


def _tre_per_due(t: str) -> list[str]:
    m = re.search(r"\b([2-6]) ?(?:x|per) ?([1-5])\b(?= ?(?:su\w*|,|$|in offerta|dei|di|:))", t)
    if not m or int(m[2]) != int(m[1]) - 1 or not re.search(r"\b(?:offert\w+|sugli|sui|sulle|su|promozion\w+|prend\w+|compr\w+)\b", t):
        return []
    resto = t[:m.start()] + " " + t[m.end():]
    quanti = re.search(r"\b(?:prendo|compro|prendiamo|ne (?:prendo|compro|voglio|servono)|per) (?:ne )?(\d{1,3})\b(?! ?(?:€|euro|[.,]\d))", resto)
    if not quanti:
        return []
    altri = re.findall(_N, resto[:quanti.start(1)] + resto[quanti.end(1):])
    if len(altri) != 1:
        return []
    n, prezzo, ogni = int(quanti[1]), _num(altri[0]), int(m[1])
    pagati = n - n // ogni
    return [f"{m[1]}x{m[2]}: di {n} se ne pagano {pagati}, a {_euro(prezzo)} l'uno fanno {_euro(pagati * prezzo)} invece di {_euro(n * prezzo)}"]


_CHI = r"(?:operai[oe]?|person[ae]|murator[ei]|imbianchin[oi]|amic[hi]+|collegh[ie]|rubinett[oi]|pomp[ae]|macchin[ae]|cuoch[ie]|contadin[oi]|uomini|tubi|stampanti)"


_DURA_UGUALE = re.compile(r"\b(?:viaggi\w*|percor\w+|volo|strada|cammin\w+|concert\w*|sinfoni\w*|film|partita)\b")   # in quattro il viaggio non dura la meta'


def _in_piu_persone(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) ({_CHI})\b[^.?!\d]{{0,50}}\bin (\d{{1,3}}) (ore|giorni|minuti)\b[^.?!\d]{{0,30}}\b(\d{{1,3}}) (?:{_CHI})?\b(?! ?(?:ore|giorni|minuti))", t)
    if not m or not _QUANTO.search(t) or len(re.findall(r"\d+", t)) != 3 or not int(m[5]) or not int(m[1]):
        return []
    if _DURA_UGUALE.search(t):
        return [f"la durata non cambia col numero di persone: in {m[1]} o in {m[5]} ci vogliono sempre {m[3]} {m[4]}"]
    if lavoro_in_tanti._NON_SI_DIVIDE.search(t):
        return []
    lavoro = int(m[1]) * int(m[3])
    return [f"{m[1]} {m[2]} per {m[3]} {m[4]} fanno {lavoro} {m[4]} di lavoro: in {m[5]} ci mettono {scritto(lavoro / int(m[5]))} {m[4]}, se lavorano tutti allo stesso ritmo"]


def _media_pesata(t: str) -> list[str]:
    if "media" not in t or not re.search(r"\b(?:cfu|crediti)\b", t):
        return []
    coppie = [(_num(a), _num(b)) for a, b in re.findall(rf"(?<![\d.,]){_N}(?: ?e lode)? (?:da|con|x|per|\() ?{_N}", re.sub(r"\b30 e lode\b", "30", t))]
    usati = len(re.findall(r"\d+(?:[.,]\d+)?", re.sub(r"\b(?:su )?1[01]0(?:mi)?\b", "", t)))
    if len(coppie) < 2 or usati != 2 * len(coppie) or not all(18 <= v <= 30 and 0 < c <= 60 for v, c in coppie):
        return []
    somma, crediti = sum(v * c for v, c in coppie), sum(c for _, c in coppie)
    return [f"media ponderata: {' + '.join(f'{scritto(v)}×{scritto(c)}' for v, c in coppie)} = {scritto(somma)}, diviso {scritto(crediti)} crediti = {scritto(somma / crediti)}; su 110 sono {scritto(somma / crediti * 110 / 30)}"]


def _vasca_e_pavimento(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N} ?(?:m|metri)?,? (?:e )?(?:profond[ao]|alt[ao]|con (?:una )?profondita(?: di)?) ?(?:di )?{_N} ?(cm|m\b|metri)?", t)
    if m and re.search(r"\blitr[oi]\b|\bmetri cub\w+|\bquanta acqua\b", t) and re.search(r"\b(?:piscin\w+|vasc\w+|cistern\w+|acquari\w*|lagh\w+|serbatoi\w*|scav\w+|bacin\w+|acqua)\b", t):
        a, b, h = _num(m[1]), _num(m[2]), _num(m[3]) / (100 if m[4] == "cm" else 1)
        if max(a, b) <= 60 and 0 < h <= 5:
            return [f"{scritto(a)} × {scritto(b)} × {scritto(h)} metri = {scritto(a * b * h)} metri cubi, cioè {scritto(a * b * h * 1000)} litri fino all'orlo"]
    if re.search(r"\b(?:piastrell\w+|mattonell\w+)\b", t) and len(misure := re.findall(rf"{_N} ?(?:cm|m|metri)? ?(?:x|per) ?{_N}", t)) == 2 and len(re.findall(_N, t)) == 4:
        due = sorted((sorted(map(_num, x)) for x in misure), key=lambda x: x[0])
        (a, b), (p, q) = due
        if b <= 15 and p >= 10 and max(p, q) <= 200:
            una, stanza = p * q / 10000, a * b
            n = math.ceil(stanza / una - 1e-9)
            return [f"la stanza è {scritto(a)}×{scritto(b)} = {scritto(stanza)} metri quadrati e una piastrella {scritto(p)}×{scritto(q)} cm è {scritto(una, 4)}: ne servono {n}, col 10% in più per tagli e rotture {math.ceil(n * 1.1 - 1e-9)}"]
    return []


def _su_e_giu(t: str) -> list[str]:
    """«+10% e poi -10% su 200»: non si torna a 200."""
    m = re.search(rf"\b(aument\w+|rincar\w+|sal\w+|scont\w+|ribass\w+|cal\w+)[^.?!\d]{{0,15}}{_N}%[^.?!\d]{{0,20}}\b(?:poi|dopo)\b[^.?!\d]{{0,20}}\b(aument\w+|rincar\w+|sal\w+|scont\w+|ribass\w+|cal\w+)[^.?!\d]{{0,15}}{_N}%", t)
    if not m:
        return []
    su = [x.startswith(("aument", "rincar", "sal")) for x in (m[1], m[3])]
    soldi = re.findall(_N, t[:m.start()] + " " + t[m.end():])
    if su[0] == su[1] or not soldi or len({_num(x) for x in soldi}) != 1:
        return []
    v = prima = _num(soldi[0])
    passi = []
    for verso, q in zip(su, (m[2], m[4])):
        v *= 1 + _num(q) / 100 * (1 if verso else -1)
        passi.append(f"{'più' if verso else 'meno'} il {scritto(_num(q))}% = {_euro(v)}")
    return [f"{_euro(prima)} {'; poi '.join(passi)}: la seconda percentuale si calcola sul prezzo già cambiato" + (", quindi non si torna a quello di prima" if abs(v - prima) > .004 else "")]


def _prima_ora(t: str) -> list[str]:
    m = re.search(rf"{_N}{_E} (?:per )?la prima ora[^.?!\d]{{0,25}}{_N}{_E} (?:per )?(?:le |ogni |l'|all')?(?:ore )?(?:successiv\w+|seguent\w+|altre|dopo|ora in piu)", t)
    ore = re.search(r"\b(\d{1,2}) ore\b", t[m.end():] if m else "")
    if not ore or not 1 <= int(ore[1]) <= 24 or len(re.findall(r"\d+", t[m.end():])) != 1:
        return []
    a, b, n = _num(m[1]), _num(m[2]), int(ore[1])
    return [f"{n} ore: la prima {_euro(a)}, le altre {n - 1} a {_euro(b)} = {_euro(b * (n - 1))}; in tutto {_euro(a + b * (n - 1))}"]


def _eta(t: str) -> list[str]:
    m = re.search(r"\bha (\d{1,2}) anni[^.?!\d]{0,15}\bio (?:ne ho )?(\d{1,3})\b", t) or re.search(r"\bio ho (\d{1,3}) anni[^.?!\d]{0,25}\b(?:ne ha )?(\d{1,2})\b", t)
    volte = re.search(r"\bquanti anni (?:fa )?[^?!\d]{0,30}\b(doppio|triplo)\b", t)
    if not m or not volte or len(re.findall(r"\d+", t)) != 2:
        return []
    grande, piccolo = max(int(m[1]), int(m[2])), min(int(m[1]), int(m[2]))
    k = 2 if volte[1] == "doppio" else 3
    x = (grande - k * piccolo) / (k - 1)
    if x == int(x) and x:
        x = int(x)
        quando = f"fra {x} anni" if x > 0 else f"{-x} anni fa"
        return [f"{quando}: {grande + x} anni e {piccolo + x}, cioè {'il doppio' if k == 2 else 'il triplo'}"]
    return []


def _un_solo(rx: str, t: str):
    """Il pezzo cercato, solo se c'e' una volta sola."""
    trovati = list(re.finditer(rx, t))
    return trovati[0] if len(trovati) == 1 else None


def _numeri(t: str) -> int:
    return len(re.findall(r"\d+(?:[.,]\d+)*", t))


def _una_scontata(t: str) -> list[str]:
    """«3 magliette da 20 euro, la terza a meta' prezzo»."""
    m = re.search(rf"\b(\d{{1,2}}) [a-z]+ (?:da|a) {_N} ?(?:€|euro)(?: l'un[ao]| ciascun[ao])?,? (?:e |con |ma )?(?:la|il|l')? ?(second|terz|quart|ultim)[ao] (?:e |in |viene )?(?:a |al )?(meta prezzo|gratis|omaggio|regalo|\d{{1,2}}%)", t)
    if not m or _numeri(t) != (3 if m[4][0].isdigit() else 2) or not _QUANTO.search(t):
        return []
    n, prezzo, ogni = int(m[1]), _num(m[2]), {"second": 2, "terz": 3, "quart": 4}.get(m[3], int(m[1]))
    if n != ogni:   # 6 magliette con la terza a meta': una o due scontate? dipende dal negozio
        return []
    if m[4][0].isdigit():   # «la terza al 50%»: di sconto o del prezzo?
        if m[4] != "50%":
            return []
        una = prezzo / 2
    else:
        una = prezzo / 2 if m[4].startswith("meta") else 0
    return [f"{n - 1} a {_euro(prezzo)} e una {'a ' + _euro(una) if una else 'gratis'}: {_euro(prezzo * (n - 1) + una)} invece di {_euro(prezzo * n)}"]


def _resto_scontato(t: str) -> list[str]:
    """«84 euro con il 15% di sconto, pago con 100: quanto resto?»"""
    s, q, p = _un_solo(rf"{_N} ?(?:€|euro)(?= (?:con|meno|scontat\w+|e (?:ho|c'e)))", t), _un_solo(rf"{_N}%", t), _un_solo(rf"\b(?:pago|do|dato|pagato|pagando|paga) (?:con )?(?:una banconota da |un pezzo da )?{_N}", t)
    if not s or not q or not p or _numeri(t) != 3 or not re.search(r"\bresto\b", t) or not re.search(r"\bscont\w+|\bmeno (?:il|l')", t):
        return []
    da_pagare = round(_num(s[1]) * (1 - _num(q[1]) / 100), 2)
    if not 0 < _num(q[1]) < 100 or _num(p[1]) < da_pagare:
        return []
    return [f"{_euro(_num(s[1]))} meno il {scritto(_num(q[1]))}% = {_euro(da_pagare)}; pagando con {_euro(_num(p[1]))} il resto è {_euro(_num(p[1]) - da_pagare)}"]


def _una_voce_non_di_tutti(t: str) -> list[str]:
    """«Cena 96 euro in 4, ma il vino da 24 lo hanno bevuto solo in 2»."""
    m = re.search(rf"{_N} ?(?:€|euro) (?:in|tra|fra|per) (\d{{1,2}})\b[^.?!\d]{{0,12}}\b(?:ma|pero|di cui|e) (?:il |la |le |i |l')?([a-z]+) (?:da |di |costa(?:va)? |era |sono |e )?{_N} ?(?:€|euro)?[^.?!\d]{{0,30}}\b(?:bevut\w+|pres\w+|mangiat\w+|us\w+|divid\w+|pag\w+)[^.?!\d]{{0,12}}\b(?:solo |soltanto )?in (\d{{1,2}})\b", t)
    if not m or _numeri(t) != 4:
        return []
    totale, n, voce, parte, pochi = _num(m[1]), int(m[2]), m[3], _num(m[4]), int(m[5])
    if not 0 < pochi < n or not 0 < parte < totale:
        return []
    base = (totale - parte) / n
    return [f"tolti i {_euro(parte)} ({voce}) restano {_euro(totale - parte)}, in {n} fanno {_euro(base)} a testa; i {pochi} della voce «{voce}» aggiungono {_euro(parte / pochi)} a testa: pagano {_euro(base + parte / pochi)} loro e {_euro(base)} gli altri "
            f"{n - pochi} (se i {_euro(parte)} erano già compresi nei {_euro(totale)})"]


def _composto(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:€|euro) (?:investit\w+ |mess\w+ )?(?:al|a un tasso del|con interesse del|col) {_N}%[^.?!\d]{{0,35}}\b(?:per|dopo|in) (\d{{1,2}}) anni", t)
    if not m or not re.search(r"\bcompost[oi]\b", t) or _numeri(t) != 3 or re.search(r"\bmes[ei]\b|\bmensil\w+|\bal giorno\b", t):
        return []
    c, q, n = _num(m[1]), _num(m[2]), int(m[3])
    fine = c * (1 + q / 100) ** n
    return [f"{_euro(c)} al {scritto(q)}% l'anno composto: × {scritto(1 + q / 100, 4)} per {n} volte = {_euro(fine)}, cioè {_euro(fine - c)} di interessi prima delle tasse (con interesse semplice sarebbero {_euro(c * q / 100 * n)})"]


def _in_proporzione(t: str) -> list[str]:
    """«138 euro divisa in 3 in base ai giorni: 30, 20 e 10»."""
    m = re.search(rf"{_N} ?(?:€|euro)[^.?!\d]{{0,30}}(?:\b(?:in|tra|fra) (\d{{1,2}})\b[^.?!\d]{{0,20}})?\b(?:in base a\w*|in proporzione a\w*|a seconda de\w*)\b([^.?!\d]{{0,30}}?)((?:\d{{1,5}}(?:,\d+)?[a-z ]{{0,12}}(?:, | e |; )){{1,11}}\d{{1,5}}(?:,\d+)?)\b", t)
    if not m:
        return []
    pesi = [_num(x) for x in re.findall(r"\d+(?:,\d+)?", m[4])]
    if (m[2] and int(m[2]) != len(pesi)) or _numeri(t) != len(pesi) + 1 + bool(m[2]) or not all(pesi):
        return []
    totale, somma = _num(m[1]), sum(pesi)
    return [f"{_euro(totale)} diviso {scritto(somma)} in tutto = {scritto(totale / somma, 4)} € per ciascuno; quindi " + ", ".join(f"a chi ne ha {scritto(p)} toccano {_euro(totale * p / somma)}" for p in pesi)]


def _parete(t: str) -> list[str]:
    """«Pittura per una parete 4x3, due mani, 10 mq al litro»: una parete, non la stanza intera (quella la sa conti_comuni)."""
    m = re.search(rf"\b(?:una|la) parete (?:di |da )?{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}", t)
    resa = _un_solo(rf"{_N} ?(?:mq|m2|metri quadr\w+) (?:al|per|con un) litro", t)
    mani = _un_solo(r"\b(\d|un[ao]?|due|tre) man[oi]\b", t)
    if not m or not resa or not mani or _numeri(t) != 3 + mani[1].isdigit() or not _num(resa[1]):
        return []
    quante = {"u": 1, "d": 2, "t": 3}.get(mani[1][0]) or int(mani[1])
    area = _num(m[1]) * _num(m[2])
    return [f"{scritto(_num(m[1]))} × {scritto(_num(m[2]))} = {scritto(area)} metri quadrati, per {quante} {'mano' if quante == 1 else 'mani'} {scritto(area * quante)}; a {scritto(_num(resa[1]))} al litro servono {scritto(area * quante / _num(resa[1]))} litri"]


def _scala(t: str) -> list[str]:
    m = re.search(r"\bscala (?:di )?1 ?[:/] ?(\d{1,3}(?:\.\d{3})+|\d{1,8})\b", t)
    if not m:
        return []
    resto, n = t[:m.start()] + " " + t[m.end():], int(m[1].replace(".", ""))
    d = _un_solo(rf"{_N} ?(cm|centimetri|mm|millimetri|km|chilometri|m|metri)\b", resto)
    if not d or _numeri(resto) != 1 or not n:
        return []
    metri = _num(d[1]) * {"c": .01, "k": 1000}.get(d[2][0], .001 if d[2] in ("mm", "millimetri") else 1)
    if d[2][0] == "c" or d[2] in ("mm", "millimetri"):
        vero = metri * n
        return [f"in scala 1:{scritto(n)}, {scritto(_num(d[1]))} {d[2]} sul disegno sono {scritto(vero / 1000) + ' km' if vero >= 1000 else scritto(vero) + ' metri'} veri"]
    return [f"in scala 1:{scritto(n)}, {scritto(_num(d[1]))} {d[2]} veri sono {scritto(metri / n * 100)} cm sul disegno"]


def _guadagno(t: str) -> list[str]:
    m = re.search(rf"\b(?:compr\w+|acquist\w+|pag\w+|mi costa|costa)\b[^.?!\d]{{0,20}}{_N}{_E}[^.?!\d]{{0,20}}\b(?:rivend\w+|vend\w+)\b[^.?!\d]{{0,12}}{_N}", t)
    if not m or not re.search(r"\b(?:margin\w+|ricaric\w+|guadagn\w+|percentual\w+)\b", t) or _numeri(t) != 2:
        return []
    a, b = _num(m[1]), _num(m[2])
    if not 0 < a < b:
        return []
    return [f"{_euro(b)} meno {_euro(a)} = {_euro(b - a)} di guadagno; il margine (sul prezzo di vendita) è il {scritto((b - a) / b * 100)}%, il ricarico (sul costo) è il {scritto((b - a) / a * 100)}%; tasse e spese a parte"]


def _avanzano(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,5}) [a-z]+ (?:e|per|tra|fra|da dividere (?:tra|fra)|divis\w+ (?:tra|fra)) (\d{1,4}) [a-z]+\b", t)
    if not m or not re.search(r"\b(?:a testa|ciascuno|per uno|ognuno)\b", t) or not re.search(r"\b(?:avanz\w+|rest\w+ fuori|ne restano|resto)\b", t) or _numeri(t) != 2 or not int(m[2]):
        return []
    a, b = int(m[1]), int(m[2])
    return [f"{a} diviso {b} = {a // b} a testa, e ne {'avanza 1' if a % b == 1 else f'avanzano {a % b}' if a % b else 'avanzano 0'}"]


def _col_cambio(t: str) -> list[str]:
    m, c = _un_solo(rf"{_N} ?(dollari|\$|sterline|£|franchi|euro|€)", t), _un_solo(rf"\b(?:cambio (?:a |di |e |euro[ /]dollaro (?:a |di )?)?|(?:dollari|sterline|franchi|euro) (?:a|al cambio di) ){_N}(?! ?(?:euro|€|dollari|\$|sterline|£|franchi))", t)
    if not m or not c or _numeri(t) != 2 or not _num(c[1]):
        return []
    v, k = _num(m[1]), _num(c[1])
    altra = re.search(r"\b(dollari|sterline|franchi)\b", t)
    if m[2] in ("euro", "€"):
        return [f"{scritto(v)} euro × {scritto(k, 4)} = {scritto(round(v * k, 2))} {altra[1]}, se il cambio dice quanti {altra[1]} vale un euro"] if altra else []
    nome = {"$": "dollari", "£": "sterline"}.get(m[2], m[2])
    return [f"{scritto(v)} {nome} diviso {scritto(k, 4)} = {_euro(v / k)}, se il cambio dice quanti {nome} vale un euro (il modo solito di scriverlo); al contrario sarebbero {_euro(v * k)}"]


def _rincaro(t: str) -> list[str]:
    m = re.search(rf"\b(?:affitto|canone|stipendio|abbonamento|retta|rata|prezzo)\b[^.?!\d]{{0,20}}{_N} ?(?:€|euro)[^.?!\d]{{0,20}}\b(?:aument\w+|rincar\w+|istat|adeguament\w+)\b[^.?!\d]{{0,20}}{_N}%", t)
    if not m or _numeri(t) != 2:
        return []
    a, q = _num(m[1]), _num(m[2])
    return [f"il {scritto(q)}% di {_euro(a)} è {_euro(a * q / 100)}: diventa {_euro(a * (1 + q / 100))}"]


def _paga_mensile(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,2}}) ore (?:a|alla) settimana[^.?!\d]{{0,15}}{_N} ?(?:€|euro)?[^.?!\d]{{0,8}}\b(?:l'ora|all'ora|ora|orari\w*)\b", t)
    if not m or not re.search(r"\bal mese\b|\bmensil\w+", t) or _numeri(t) != 2:
        return []
    ore, paga = int(m[1]), _num(m[2])
    return [f"{ore} ore a {_euro(paga)} = {_euro(ore * paga)} a settimana; in un anno ci sono 52 settimane, quindi al mese in media {_euro(ore * paga * 52 / 12)} (non × 4, che fa {_euro(ore * paga * 4)})"]


def _piedi_e_pollici(t: str) -> list[str]:
    m = _un_solo(r"\b(\d) pied[ei] (?:e )?(\d{1,2})(?: pollic[ei])?\b", t)
    return [f"{m[1]} piedi e {m[2]} pollici sono {scritto((int(m[1]) * 12 + int(m[2])) * 2.54)} cm"] if m and int(m[2]) < 12 else []


def _durata(secondi: float) -> str:
    s = round(secondi)
    o, m, s = s // 3600, s % 3600 // 60, s % 60
    pezzi = [f"{o} {'ora' if o == 1 else 'ore'}"] * bool(o) + [f"{m} {'minuto' if m == 1 else 'minuti'}"] * bool(m) + [f"{s} {'secondo' if s == 1 else 'secondi'}"] * bool(s and not o or not (o or m))
    return " e ".join(pezzi)


def _gara(t: str) -> list[str]:
    """«Una mezza maratona a 5:30 al km»."""
    passo = _un_solo(r"\b(\d{1,2})(?:[:'.](\d{2})| minuti e (\d{1,2})(?: secondi)?)?(?: minuti)?[\"']{0,2} ?(?:al|a) (?:km|chilometro)\b", t)
    if not passo or not _QUANTO.search(t):
        return []
    resto = t[:passo.start()] + " " + t[passo.end():]
    if "maratona" in resto:
        km, nome = (21.0975, "la mezza maratona (21,1 km)") if re.search(r"\bmezza\b", resto) else (42.195, "la maratona (42,2 km)")
        if _numeri(resto):
            return []
    elif (d := _un_solo(rf"{_N} ?(?:km|chilometri)\b", resto)) and _numeri(resto) == 1:
        km, nome = _num(d[1]), f"{scritto(_num(d[1]))} km"
    else:
        return []
    secondi = int(passo[1]) * 60 + int(passo[2] or passo[3] or 0)
    if not 120 <= secondi <= 1800 or not 0 < km <= 300:
        return []
    s = round(km * secondi)
    return [f"{nome} a {secondi // 60}:{secondi % 60:02d} al km si finisce in {s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d} (ore, minuti, secondi)"]


_PESO = {"kb": .001, "mb": 1, "mega": 1, "gb": 1000, "giga": 1000, "tb": 1e6, "tera": 1e6}
_PESI = r"(kb|mb|mega|gb|giga|tb|tera)"


def _file(t: str) -> list[str]:
    """Scaricare, quanti ne stanno, da MB a GB."""
    if (rete := _un_solo(rf"{_N} ?(?:mega(?:bit)?|mbps|mbit/s|mbit|mb/s|gigabit|gbps)\b(?! da)", t)) and re.search(r"\b(?:scaric\w+|download|connession\w+|velocita|fibra|adsl)\b", t):
        resto = t[:rete.start()] + " " + t[rete.end():]
        f = _un_solo(rf"{_N} ?{_PESI}\b", resto)
        v = _num(rete[1]) * (1000 if re.search(r"gigabit|gbps", rete[0]) else 1)
        if not f or _numeri(resto) != 1 or not v or "mb/s" in rete[0] or not _QUANTO.search(t):
            return []
        mb = _num(f[1]) * _PESO[f[2]]
        return [f"{scritto(v)} megabit al secondo sono {scritto(v / 8)} megabyte al secondo (un byte sono 8 bit): {scritto(_num(f[1]))} { {'giga': 'GB', 'mega': 'MB', 'tera': 'TB'}.get(f[2], f[2].upper())} si scaricano in {_durata(mb / (v / 8))} al massimo della velocità, di solito un po' di più"]
    uno, tutto = re.search(rf"\b(?:foto|file|video|canzoni|brani|film|immagini|documenti) (?:da|di) {_N} ?{_PESI}\b", t), None
    if uno and re.search(r"\bquant[ie]\b", t) and _numeri(t) == 2 and (tutto := re.search(rf"{_N} ?{_PESI}\b", t[:uno.start()] + " " * (uno.end() - uno.start()) + t[uno.end():])):
        a, b = _num(uno[1]) * _PESO[uno[2]], _num(tutto[1]) * _PESO[tutto[2]]
        return [f"{scritto(_num(tutto[1]))} {tutto[2].upper()} diviso {scritto(_num(uno[1]))} {uno[2].upper()} = circa {scritto(int(b / a))}; nella realtà un po' meno, perché una parte della memoria è occupata dal sistema"] if a and b >= a else []
    m = re.search(rf"\bquant[ie] {_PESI} (?:sono|fanno) {_N} ?{_PESI}\b|{_N} ?{_PESI} (?:in|quant[ie]) {_PESI}\b", t)
    if m and _numeri(t) == 1:
        da, a, n = (m[3], m[1], m[2]) if m[1] else (m[5], m[6], m[4])
        v = _num(n) * _PESO[da] / _PESO[a]
        return [f"{scritto(_num(n))} {da.upper()} sono {scritto(v, 4)} {a.upper()} (mille per volta, come sulle confezioni; alcuni programmi contano 1.024)"] if da != a else []
    return []


def _batteria(t: str) -> list[str]:
    cap, usa = _un_solo(rf"{_N} ?mah\b", t), _un_solo(rf"{_N} ?ma\b(?!h)", t)
    if not cap or not usa or _numeri(t) != 2 or not _num(usa[1]):
        return []
    return [f"{scritto(_num(cap[1]))} mAh diviso {scritto(_num(usa[1]))} mA = {scritto(_num(cap[1]) / _num(usa[1]))} ore in teoria; nella realtà circa l'80-90%"]


def _calorie(t: str) -> list[str]:
    """Il fabbisogno con la formula di Mifflin-St Jeor, solo per adulti e solo se ci sono tutti i dati."""
    if not re.search(r"\b(?:calori\w+|kcal|fabbisogno|metabolismo)\b", t) or re.search(r"\b(?:incint\w+|gravidanz\w+|allatt\w+|diabet\w+|anoress\w+|bulimi\w+)\b", t):
        return []
    sesso, anni = re.search(r"\b(uomo|maschio|ragazzo|donna|femmina|ragazza)\b", t), _un_solo(r"\b(\d{2}) anni\b", t)
    peso, alto = _un_solo(rf"{_N} ?(?:kg|chil[io])\b", t), _un_solo(r"\b(1[.,]\d{2})\b(?: ?m\b| metri)?|\b(1\d{2}) ?(?:cm|centimetri)\b", t)
    if not sesso or not anni or not peso or not alto or _numeri(t) != 3:
        return []
    cm, kg, eta = float(alto[1].replace(",", ".")) * 100 if alto[1] else int(alto[2]), _num(peso[1]), int(anni[1])
    if not 18 <= eta <= 80 or not 40 <= kg <= 200 or not 140 <= cm <= 215:
        return []
    base = 10 * kg + 6.25 * cm - 5 * eta + (5 if sesso[1] in ("uomo", "maschio", "ragazzo") else -161)
    tondo = lambda x: scritto(round(x / 10) * 10)
    return [f"a riposo circa {tondo(base)} kcal al giorno (formula di Mifflin-St Jeor); per restare al peso di adesso circa {tondo(base * 1.2)} se sta quasi sempre seduto, {tondo(base * 1.375)} con un po' di movimento 1-3 volte a settimana, {tondo(base * 1.55)} con sport 3-5 volte. "
            "È una stima: può sbagliare del 10%, e per una dieta serve il medico o il dietista"]


def _minuti_in_ore(t: str) -> list[str]:
    m = _un_solo(r"\b(\d{2,5}) minuti\b", t)
    if not m or _numeri(t) != 1 or int(m[1]) <= 60 or not re.search(r"\bquante ore\b|\bin ore\b", t):
        return []
    return [f"{m[1]} minuti sono {_durata(int(m[1]) * 60)}"]


_GRAMMI = {"g": 1, "gr": 1, "grammi": 1, "kg": 1000, "chilo": 1000, "chili": 1000, "ml": 1, "cl": 10, "litro": 1000, "litri": 1000}


def _consumo(t: str) -> list[str]:
    """«300 g al giorno, sacco da 12 kg a 40 euro», «3 pastiglie al giorno, scatola da 30»: quanto dura e quanto costa al mese."""
    u = r"(g|gr|grammi|kg|chil[oi]|ml|cl|litr[oi])"
    al_di = _un_solo(rf"{_N} ?(?:{u}\b ?)?(?:[a-z']+ ){{0,3}}(?:al|ogni) giorno\b", t)
    pacco = _un_solo(rf"\b(?:pacchett\w+|pacc\w+|confezion\w+|scatol\w+|sacc\w+|capsule|flacon\w+|barattol\w+|bottigli\w+|tanic\w+) (?:[a-z]+ )?(?:da|di|con) {_N} ?{u}?\b", t)
    if not al_di or not pacco or al_di.end() > pacco.start() or not _QUANTO.search(t) or bool(al_di[2]) != bool(pacco[2]):
        return []
    if al_di[2] and ("l" in al_di[2]) and al_di[2] not in ("chilo", "chili") and pacco[2] in ("g", "gr", "grammi", "kg", "chilo", "chili"):
        return []
    a, b = _num(al_di[1]) * _GRAMMI.get(al_di[2], 1), _num(pacco[1]) * _GRAMMI.get(pacco[2], 1)
    resto = t[:al_di.start()] + " " + t[al_di.end():pacco.start()] + " " + t[pacco.end():]
    if not a or b < a or _numeri(resto) > 1:
        return []
    nota = f"una confezione dura {scritto(b / a, 1)} giorni"
    if prezzo := re.search(rf"\b(?:a|da|costa|per|paga\w+) {_N} ?(?:€|euro)", resto):
        return [f"{nota}; al giorno {_euro(_num(prezzo[1]) * a / b)}, in un mese di 30 giorni circa {_euro(_num(prezzo[1]) * a / b * 30)}, in un anno {_euro(_num(prezzo[1]) * a / b * 365)}"]
    return [nota] if not _numeri(resto) else []


def _giorni_al_mese(t: str) -> list[str]:
    m = re.search(rf"{_SOLDI} al giorno\b[^.?!\d]{{0,25}}\b(?:per )?(\d{{1,2}}) giorni (?:al|a) (mese|settimana)\b", t)
    if not m or _numeri(t) != 2 or int(m[2]) > (31 if m[3] == "mese" else 7):
        return []
    v = _num(m[1]) * int(m[2])
    return [f"{_euro(_num(m[1]))} × {m[2]} = {_euro(v)} {'al mese' if m[3] == 'mese' else 'a settimana'}, cioè {_euro(v * (12 if m[3] == 'mese' else 52))} in un anno senza togliere ferie e feste"]


def _ore_al_giorno(t: str) -> list[str]:
    ore, paga = _un_solo(rf"{_N} ore al giorno\b", t), _un_solo(rf"{_SOLDI} (?:l'ora|all'ora|ad ora|orari)", t)
    giorni = _un_solo(r"\b(\d) giorni\b", t)
    quanti = int(giorni[1]) if giorni else 5 if re.search(r"\bda(?:l)? lunedi a(?:l)? venerdi\b", t) else 6 if re.search(r"\bda(?:l)? lunedi a(?:l)? sabato\b", t) else 0
    if not ore or not paga or not quanti or _numeri(t) != 2 + bool(giorni) or not re.search(r"\bsettiman\w+|\bal mese\b", t):
        return []
    v = _num(ore[1]) * quanti
    return [f"{scritto(_num(ore[1]))} ore × {quanti} giorni = {scritto(v)} ore a settimana, a {_euro(_num(paga[1]))} fanno {_euro(v * _num(paga[1]))} a settimana e in media {_euro(v * _num(paga[1]) * 52 / 12)} al mese"]


def _secondo_pezzo(t: str) -> list[str]:
    q = _un_solo(rf"{_N}% (?:di sconto )?sul secondo\b", t)
    if not q or _numeri(t) not in (2, 3):
        return []
    resto = t[:q.start()] + " " + t[q.end():]
    numeri = [_num(x) for x in re.findall(_N, resto)]
    prezzo = numeri[-1]
    if len(numeri) != _numeri(resto) or len(numeri) == 2 and numeri[0] != 2:
        return []
    due = prezzo * (1 - _num(q[1]) / 100)
    return [f"il primo {_euro(prezzo)}, il secondo {_euro(due)}: in tutto {_euro(prezzo + due)}, cioè il {scritto(_num(q[1]) / 2)}% in meno sul totale (se {_euro(prezzo)} è il prezzo di uno)"]


def _sconto_e_coupon(t: str) -> list[str]:
    q, c = _un_solo(rf"{_N}%", t), _un_solo(rf"\b(?:coupon|buono(?: sconto)?|codice sconto) (?:da|di) {_SOLDI}", t)
    if not q or not c or _numeri(t) != 3:
        return []
    a, b = sorted((q, c), key=lambda m: m.start())
    prezzo = _num(re.search(_N, t[:a.start()] + " " + t[a.end():b.start()] + " " + t[b.end():])[1])
    p, k = _num(q[1]) / 100, _num(c[1])
    if not prezzo > k or not 0 < p < 1:
        return []
    return [f"su {_euro(prezzo)}: prima lo sconto e poi il coupon fa {_euro(prezzo * (1 - p) - k)}; prima il coupon e poi lo sconto {_euro((prezzo - k) * (1 - p))}: l'ordine lo decide il negozio"]


def _media_materie(t: str) -> list[str]:
    if not re.search(r"\bmedia\b", t) or re.search(r"\b(?:arriv\w+|serv\w+|devo|cfu|crediti)\b", t):
        return []
    v = [_num(x) for x in re.findall(rf"{_N} (?:in|di|a) (?!media)[a-z]+", t)]
    if not 2 <= len(v) <= 15 or _numeri(t) != len(v) or not all(1 <= x <= 10 for x in v):
        return []
    return [f"media: ({' + '.join(scritto(x) for x in v)}) : {len(v)} = {scritto(sum(v) / len(v))}"]


def _uno_paga_tanto(t: str) -> list[str]:
    """«Affitto 700 in 3, uno ha la stanza piccola e paga 200»."""
    m = re.search(rf"{_SOLDI} (?:in|tra|fra) (\d{{1,2}})\b(?! ?(?:rate|mesi|anni|giorni))[^.?!\d]{{0,15}}\bun[oa]? [^.?!\d]{{0,40}}\b(?:paga|mette|da|versa) (?:solo )?{_SOLDI}", t)
    if not m or _numeri(t) != 3 or not 2 <= int(m[2]) <= 30 or _num(m[3]) >= _num(m[1]):
        return []
    a, n, b = _num(m[1]), int(m[2]), _num(m[3])
    return [f"{_euro(a)} meno {_euro(b)} di uno = {_euro(a - b)}, in {n - 1} fanno {_euro((a - b) / (n - 1))} ciascuno"]


def _resto_diviso(t: str) -> list[str]:
    m = re.search(rf"\bho {_SOLDI},? (?:il |l'){_N}% [^.?!\d]{{0,30}}\b(?:il )?resto [^.?!\d]{{0,20}}\b(?:in|tra|fra) (\d{{1,2}})\b", t)
    if not m or _numeri(t) != 3 or not int(m[3]) or not 0 < _num(m[2]) < 100:
        return []
    a, q, n = _num(m[1]), _num(m[2]), int(m[3])
    return [f"il {scritto(q)}% di {_euro(a)} è {_euro(a * q / 100)}; restano {_euro(a * (1 - q / 100))}, diviso {n} = {_euro(a * (1 - q / 100) / n)}"]


def _in_quote(t: str) -> list[str]:
    """«100 euro, io 40% e lui 60%»."""
    q = [_num(x) for x in re.findall(rf"{_N}%", t)]
    if not 2 <= len(q) <= 8 or abs(sum(q) - 100) > .01 or _numeri(t) != len(q) + 1 or not re.search(r"\bdivid\w+|\bspart\w+|\bquot[ae]\b", t):
        return []
    a = _num(re.search(rf"{_N}(?!%)(?![\d.,])", re.sub(rf"{_N}%", " ", t))[1])
    return [f"{_euro(a)}: " + ", ".join(f"il {scritto(x)}% è {_euro(a * x / 100)}" for x in q)]


def _piu_commissione(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) [a-z]+ (?:da|a) {_SOLDI} (?:piu|e|\+) {_SOLDI} (?:di|per la|di) (?:commission\w+|prevendita|spedizione|diritti)[a-z ]{{0,20}}\b(l'uno|ciascuno|a biglietto|per biglietto|ognuno|cadauno)\b", t)
    if not m or _numeri(t) != 3:
        return []
    n, a, b = int(m[1]), _num(m[2]), _num(m[3])
    return [f"{n} × ({_euro(a)} + {_euro(b)}) = {_euro(n * (a + b))}"]


def _albergo(t: str) -> list[str]:
    a = re.search(rf"{_SOLDI} a notte (?:per|x) (\d{{1,2}}) notti\b", t)
    b = re.search(rf"\btassa (?:di soggiorno )?(?:di |da )?{_SOLDI} a (?:persona|testa) (?:a|per) notte\b", t)
    g = _un_solo(r"\b(?:siamo in|in|per) (\d{1,2})(?: persone)?\b(?! notti)", t)
    if not a or not b or not g or _numeri(t) != 4:
        return []
    camera, tassa = _num(a[1]) * int(a[2]), _num(b[1]) * int(a[2]) * int(g[1])
    return [f"camera {_euro(_num(a[1]))} × {a[2]} notti = {_euro(camera)}; tassa {_euro(_num(b[1]))} × {g[1]} persone × {a[2]} notti = {_euro(tassa)}; in tutto {_euro(camera + tassa)} (se {_euro(_num(a[1]))} è il prezzo della camera, non a persona)"]


def _uova(t: str) -> list[str]:
    m = re.search(r"\bper (\d{1,2})(?: persone)?\b[^.?!\d]{0,25}\b(\d{1,2}) uova\b[^.?!\d]{0,20}\b(?:per|siamo in|in) (\d{1,2})\b", t)
    if not m or _numeri(t) != 3 or not int(m[1]):
        return []
    v = int(m[2]) * int(m[3]) / int(m[1])
    return [f"{m[2]} uova : {m[1]} × {m[3]} = {scritto(v)}" + (f": {math.floor(v)} o {math.ceil(v)} uova, o {math.floor(v)} intere e un pezzo di una sbattuta" if v != int(v) else " uova")]


def _orario_arrivo(t: str) -> list[str]:
    o, k, v = _un_solo(r"\bpart\w+ (?:alle |all')(\d{1,2})(?:[:.](\d{2}))?\b", t), _un_solo(rf"{_N} ?(?:km|chilometri)\b(?!/h| all'ora)", t), _un_solo(rf"\ba {_N}(?: km/h| all'ora| km all'ora)?(?: di media)\b", t)
    if not o or not k or not v or _numeri(re.sub(r"(\d{1,2})[:.](\d{2})\b", r"\1", t, count=1)) != 3 or not _num(v[1]) or int(o[1]) > 23 or not re.search(r"\barriv\w+", t):
        return []
    minuti = round(_num(k[1]) / _num(v[1]) * 60)
    fine = int(o[1]) * 60 + int(o[2] or 0) + minuti
    return [f"{scritto(_num(k[1]))} km a {scritto(_num(v[1]))} di media sono {_durata(minuti * 60)}: partendo alle {o[1]}:{o[2] or '00'} si arriva alle {fine // 60 % 24:02d}:{fine % 60:02d}" + (" del giorno dopo" if fine >= 1440 else "") + ", senza soste"]


def _tempo_per_prezzo(t: str) -> list[str]:
    m = re.search(rf"\bdalle (\d{{1,2}})(?:[:.](\d{{2}}))? alle (\d{{1,2}})(?:[:.](\d{{2}}))?[^?!\d]{{0,20}}{_N} ?(?:€|euro) (?:l'ora|all'ora|a ora|ogni ora)", t)
    if not m or max(int(m[1]), int(m[3])) > 24 or len(re.findall(r"\d+(?:[:.,]\d+)?", t)) != 3:
        return []
    minuti = (int(m[3]) * 60 + int(m[4] or 0) - int(m[1]) * 60 - int(m[2] or 0)) % 1440
    ore = minuti / 60
    return [f"sono {_durata(minuti * 60)}, a {_euro(_num(m[5]))} l'ora fanno {_euro(ore * _num(m[5]))}" + (f" ({_euro(math.ceil(ore) * _num(m[5]))} se si pagano le ore intere)" if ore != int(ore) else "")]


def _percento_e_poi(t: str) -> list[str]:
    if m := re.search(rf"\bmancia (?:del |di )?{_N}% su {_SOLDI} (?:in|diviso|divis\w+ in) (\d{{1,2}})\b", t):
        tutto = _num(m[2]) * (1 + _num(m[1]) / 100)
        return [f"{_euro(_num(m[2]))} più il {scritto(_num(m[1]))}% di mancia = {_euro(tutto)}, diviso {m[3]} = {_euro(tutto / int(m[3]))} a testa"] if _numeri(t) == 3 and int(m[3]) else []
    if (m := re.search(rf"{_N}% di {_N} (piu|meno) {_N}(?!%)(?![\d.,])", t)) and _numeri(t) == 3:
        v = _num(m[1]) * _num(m[2]) / 100
        return [f"il {scritto(_num(m[1]))}% di {scritto(_num(m[2]))} è {scritto(v)}; {m[3].replace('piu', 'più')} {scritto(_num(m[4]))} = {scritto(v + _num(m[4]) * (1 if m[3] == 'piu' else -1))}"]
    if (m := re.search(rf"{_N} (piu|meno) il {_N}% (?:e poi )?(piu|meno) il {_N}%", t)) and _numeri(t) == 3:
        v = _num(m[1])
        a = v * (1 + _num(m[3]) / 100 * (1 if m[2] == "piu" else -1))
        b = a * (1 + _num(m[5]) / 100 * (1 if m[4] == "piu" else -1))
        return [f"{scritto(v)} {m[2].replace('piu', 'più')} il {scritto(_num(m[3]))}% = {scritto(a)}; {m[4].replace('piu', 'più')} il {scritto(_num(m[5]))}% di {scritto(a)} = {scritto(b)}"]
    if (m := re.search(rf"{_N}% in (piu|meno) (?:di|su) {_N}", t)) and _numeri(t) == 2 and not re.search(r"\bmezzo\b|\bmezza\b", t):
        v = _num(m[3]) * (1 + _num(m[1]) / 100 * (1 if m[2] == "piu" else -1))
        return [f"{scritto(_num(m[3]))} {'più' if m[2] == 'piu' else 'meno'} il {scritto(_num(m[1]))}% = {scritto(v)}"]
    return []


def _mutuo_che_serve(t: str) -> list[str]:
    q = _un_solo(rf"\banticip\w+ (?:del |di |il )?{_N}%|\b{_N}% di anticipo", t)
    if not q or _numeri(t) != 2 or not re.search(r"\bmutuo\b|\bfinanzia\w+|\bprestito\b", t):
        return []
    v, p = _num(re.search(_N, t[:q.start()] + " " + t[q.end():])[1]), _num(q[1] or q[2])
    return [f"anticipo del {scritto(p)}% su {_euro(v)}: {_euro(v * p / 100)}; da finanziare restano {_euro(v * (1 - p / 100))}, più le spese (notaio, imposte, perizia), che di solito non rientrano nel mutuo"] if 0 < p < 100 and v > 1000 else []


def _resto_semplice(t: str) -> list[str]:
    m = re.search(rf"\b(?:pago|spesa di|conto di|devo) {_SOLDI} (?:e (?:do|pago)|con|do)(?: con)?(?: una banconota| un pezzo)?(?: da)? {_SOLDI}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bresto\b", t) or _num(m[2]) < _num(m[1]):
        return []
    return [f"{_euro(_num(m[2]))} meno {_euro(_num(m[1]))} = {_euro(_num(m[2]) - _num(m[1]))} di resto"]


def _rate_rimaste(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) rate (?:su|di) (\d{{1,3}}) (?:da|di) {_SOLDI}", t)
    if not m or _numeri(t) != 3 or not int(m[1]) < int(m[2]) or not re.search(r"\b(?:manca\w*|rest\w+|riman\w+)\b", t):
        return []
    a, b, v = int(m[1]), int(m[2]), _num(m[3])
    return [f"restano {b - a} rate da {_euro(v)} = {_euro((b - a) * v)}; già pagati {_euro(a * v)}"]


def _volte_al_giorno(t: str) -> list[str]:
    """«20 gocce 3 volte al giorno, il flacone ne ha 600»."""
    m = re.search(r"\b(\d{1,4}) (gocce|ml|compresse|pastiglie|capsule|bustine|cucchiai) (\d{1,2}|due|tre|quattro) volte al giorno\b", t)
    if not m:
        return []
    volte, resto = {"due": 2, "tre": 3, "quattro": 4}.get(m[3]) or int(m[3]), t[:m.start()] + " " + t[m.end():]
    p = re.search(r"\b(?:flacone|scatola|confezione|boccetta|pacco|tubetto)\b[^.?!\d]{0,20}\b(\d{1,5})\b", resto)
    a = int(m[1]) * volte
    if not p or _numeri(resto) != 1 or not a or not re.search(r"\bdura\b|\bgiorni\b|\bbasta\b", resto) or m[2] in ("gocce", "ml", "cucchiai") and (m[2] == "ml") != bool(re.match(r" ?ml\b", resto[p.end():])):
        return []
    return [f"{m[1]} × {volte} = {a} {m[2]} al giorno; {p[1]} diviso {a} = {scritto(int(p[1]) / a, 1)} giorni"]


def _un_tanto_al_giorno(t: str) -> list[str]:
    """«15 euro al giorno, per quanti giorni mi bastano 200 euro?», «20 pagine al giorno, il libro ne ha 480»."""
    g = _un_solo(rf"{_N} ?(€|euro|pagine|capitoli|esercizi|parole) al giorno\b", t)
    if not g or _numeri(t) != 2 or not _num(g[1]):
        return []
    resto = t[:g.start()] + " " + t[g.end():]
    v, soldi = _num(re.search(_N, resto)[1]), g[2] in ("€", "euro")
    if soldi and not re.search(r"\bbast\w+|\bquanti giorni\b|\bdur\w+", t) or not soldi and not re.search(r"\b(?:libro|romanzo|manuale|ne ha|in tutto|totale)\b", t) or v < _num(g[1]) or re.search(r"\b(?:mesi|mese|anni|anno|settiman\w+)\b", resto):
        return []
    n = v / _num(g[1])
    if soldi and re.search(r"\bconvien\w+|\bnoleggi\w*|\baffitt\w+", t):   # noleggiare o comprare: conta il primo giorno in cui si e' speso di piu'
        pari = math.floor(n + 1e-9)
        return [f"{_euro(_num(g[1]))} al giorno: {pari} giorni costano {_euro(pari * _num(g[1]))}, {pari + 1} giorni {_euro((pari + 1) * _num(g[1]))}; comprare a {_euro(v)} conviene dal giorno {pari + 1}"] if re.search(r"\bcompr\w+", t) else []
    return [f"{scritto(v)} diviso {scritto(_num(g[1]))} al giorno = {scritto(n, 1)} giorni" + (f" ({int(n)} interi)" if soldi and n != int(n) else f", quindi {math.ceil(n)} giorni" if n != int(n) else "")]


def _stipendio_meno_voci(t: str) -> list[str]:
    m = re.search(rf"\b(?:stipendio|guadagn\w+|prendo|entrate|pensione)\b[^.?!\d]{{0,20}}{_SOLDI}((?:[^.?!\d]{{1,40}}\d[\d.,]*){{1,8}})[^.?!\d]{{0,15}}[,.:?]? ?(?:e )?(?:quant[oi]|cosa|che cosa) (?:mi |ne )?(?:mi )?(?:rest\w+|riman\w+|avanz\w+)", t)
    if not m or re.search(r"%|\b(?:al giorno|settiman\w+|all'anno|ore|anni|rate)\b", t):
        return []
    usciti = [_num(x) for x in re.findall(_N, m[2])]
    if _numeri(t) != len(usciti) + 1 or sum(usciti) > _num(m[1]):
        return []
    return [f"{_euro(_num(m[1]))} meno {' meno '.join(_euro(x) for x in usciti)} = {_euro(_num(m[1]) - sum(usciti))}"]


def _tornare_pari(t: str) -> list[str]:
    t = re.sub(rf"\b(?:ho|avevo) {_N}( (?:€|euro))?(?= (?:e|ma) perd)(.*)\btornare a \1(?! ?\d)", r"\3 tornare pari", t)   # «ho 100 e perdo il 50%: quanto per tornare a 100?»
    q = _un_solo(rf"\b(?:perso|perdo|perde|sceso|scende|calato|cala|crolla|crollato|perdita)[^.?!\d]{{0,20}}{_N} ?(?:%|per cento|percento)", t)
    if not q or not re.search(r"\btornar\w* (?:in |a )?(?:pari|pareggio|prima)\b|\brecuper\w+|\brifar(?:mi|si)\b", t) or _numeri(t) > 2 or not 0 < _num(q[1]) < 100:
        return []
    p = _num(q[1])
    nota = f"dopo un calo del {scritto(p)}% per tornare pari serve un aumento del {scritto((1 / (1 - p / 100) - 1) * 100)}%, non del {scritto(p)}%"
    altro = re.search(_N, t[:q.start()] + " " + t[q.end():])
    return [nota + (f": {_euro(_num(altro[1]))} diventano {_euro(_num(altro[1]) * (1 - p / 100))}" if altro and _num(altro[1]) > 100 else "")]


def _pagano_meno(t: str) -> list[str]:
    """«Siamo 7, 210 euro, 2 non bevono e pagano 5 euro in meno»."""
    m = re.search(rf"\bsiamo (?:in )?(\d{{1,2}})\b[^.?!\d]{{0,25}}{_SOLDI}[^.?!\d]{{0,20}}\b(\d{{1,2}}) [^.?!\d]{{0,30}}\bpagano {_SOLDI} in meno\b", t)
    if not m or _numeri(t) != 4 or not int(m[3]) < int(m[1]):
        return []
    n, tot, k, d = int(m[1]), _num(m[2]), int(m[3]), _num(m[4])
    a = (tot + k * d) / n
    return [f"({_euro(tot)} + {k} × {_euro(d)}) diviso {n} = {_euro(a)} chi paga intero ({n - k}), {_euro(a - d)} gli altri {k}"] if a > d else []


def _ettari(t: str) -> list[str]:
    m = _un_solo(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}", t)
    if not m or _numeri(t) != 2 or not re.search(r"\bettar\w+", t):
        return []
    v = _num(m[1]) * _num(m[2])
    return [f"{scritto(_num(m[1]))} × {scritto(_num(m[2]))} metri = {scritto(v)} metri quadrati, cioè {scritto(v / 10000, 4)} ettari (un ettaro è 10.000 metri quadrati)"]


def _passo_tenuto(t: str) -> list[str]:
    m = re.search(rf"{_N} ?km in (\d{{1,2}}):(\d{{2}})(?::(\d{{2}}))?(?![\d:])", t)
    if not m or not _num(m[1]) or _numeri(t) != 3 + bool(m[4]):
        return []
    km = _num(m[1])
    s = int(m[2]) * 3600 + int(m[3]) * 60 + int(m[4]) if m[4] else int(m[2]) * 60 + int(m[3])
    if not 120 <= s / km <= 1200:   # «10 km in 1:05» e' un'ora e cinque
        s = int(m[2]) * 3600 + int(m[3]) * 60
        if m[4] or not 120 <= s / km <= 1200:
            return []
    passo = round(s / km)
    return [f"{scritto(km)} km in {_durata(s)} sono {passo // 60}:{passo % 60:02d} al km, cioè {scritto(km / s * 3600, 1)} km/h"]


def _passo_in_minuti(t: str) -> list[str]:
    """«5 chilometri in 27 minuti»: solo i tempi di chi cammina o corre."""
    m = re.search(rf"{_N} ?(?:km|chilometri) in (\d{{1,3}}) minuti(?: e (\d{{1,2}}) secondi)?", t)
    if not m or _numeri(t) != 2 + bool(m[3]) or not _num(m[1]) or re.search(r"\b(?:auto|macchina|treno|moto|bici\w*|autobus|aereo|traffico|scooter|passo|velocita|andatura|ritmo|media)\b", t):   # le altre domande le sa gia' conti_comuni
        return []
    km, s = _num(m[1]), int(m[2]) * 60 + int(m[3] or 0)
    passo = round(s / km)
    return [f"{scritto(km)} km in {_durata(s)} sono {passo // 60}:{passo % 60:02d} al km, cioè {scritto(km / s * 3600, 1)} km/h"] if 150 <= passo <= 1200 else []


def _diviso_in_rate(t: str) -> list[str]:
    m = re.search(rf"{_SOLDI} (?:in|diviso in|divisi in) (\d{{1,3}}) rate\b", t)
    if not m or _numeri(t) != 2 or not 2 <= int(m[2]) <= 120 or re.search(r"\b(?:divid\w+|prestito|mutuo|finanziament\w+|interess\w+|tan|taeg)\b", t):
        return []
    return [f"{_euro(_num(m[1]))} in {m[2]} rate senza interessi sono {_euro(_num(m[1]) / int(m[2]))} l'una"]


def _conto_a_testa(t: str) -> list[str]:
    m = re.search(rf"\b(?:siamo|eravamo|saremo) (?:in )?(\d{{1,3}})\b[^.?!\d]{{0,40}}\b(?:conto|totale|spesa|speso|cena|pranzo)\b[^.?!\d]{{0,20}}{_SOLDI}", t)
    if not m or _numeri(t) != 2 or int(m[1]) < 2 or not re.search(r"\b(?:a testa|ciascuno|ognuno|per uno|a persona)\b", t):
        return []
    return [f"{_euro(_num(m[2]))} diviso {m[1]} = {_euro(_num(m[2]) / int(m[1]))} a testa"]


def _figli_a_testa(t: str) -> list[str]:
    m = re.search(rf"\b(?:ha|ho|abbiamo|hanno) (\d{{1,2}}) (?:figl\w+|nipot\w+|dipendenti|amic\w+|invitati)\b[^.?!\d]{{0,40}}{_SOLDI} (?:a testa|ciascuno|ognuno|l'uno|a ognuno|a ciascuno)\b", t)
    if not m or _numeri(t) != 2:
        return []
    return [f"{m[1]} × {_euro(_num(m[2]))} = {_euro(int(m[1]) * _num(m[2]))}"]


def _sbalzo(t: str) -> list[str]:
    """«Da 12 gradi a meno 3, quanto scende?»."""
    m = re.search(r"\bda (meno |-)?(\d{1,3}) ?(?:gradi|°c?)? a (meno |-)?(\d{1,3})\b(?! ?(?:€|euro|%))", t)
    if not m or _numeri(t) != 2 or not (m[1] or m[3]) or not re.search(r"\bgrad[oi]\b|°|\btemperatur\w+|\bscend\w+|\bsal[ei]\w*|\bsbalzo\b", t):
        return []
    a, b = int(m[2]) * (-1 if m[1] else 1), int(m[4]) * (-1 if m[3] else 1)
    return [f"da {str(a).replace('-', '−')} a {str(b).replace('-', '−')} sono {abs(a - b)} gradi {'in meno' if b < a else 'in piu'}".replace("in piu", "in più")]


def _volte_all_ora(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,2}) (?:volte |corse )?(?:all'ora|ogni ora)\b", t)
    if not m or _numeri(t) != 1 or not int(m[1]) or not re.search(r"\b(?:bus|autobus|tram|metro|treno|navett\w+|passa\w*|ogni quant\w+)\b", t) or not re.search(r"\bogni quant|\baspett\w+|\bminuti\b", t):
        return []
    return [f"{m[1]} all'ora vuol dire uno ogni {scritto(60 / int(m[1]), 1)} minuti"]


def _comprato_a_rate(t: str) -> list[str]:
    """«Una bici da 400 euro in 10 rate da 45»: 400 e' il prezzo, non si somma alle rate."""
    r = _un_solo(rf"\b(\d{{1,3}}) rate (?:mensili |fisse )?(?:da|di) {_SOLDI}", t)
    if not r or _numeri(t) != 3 or re.search(r"\b(?:anticip\w+|accont\w+|subito|prestit\w+|finanziament\w+|mutuo|maxirata|piu)\b(?! (?:rispetto|del)|[ ?.]*$)", t):
        return []
    p = _num(re.search(_N, t[:r.start()] + " " + t[r.end():])[1])
    tutto = int(r[1]) * _num(r[2])
    if not p or not .7 * p <= tutto <= 3 * p:
        return []
    d = tutto - p
    return [f"{r[1]} rate da {_euro(_num(r[2]))} sono {_euro(tutto)}: " + (f"{_euro(d)} in più del prezzo di {_euro(p)}, cioè il {scritto(d / p * 100)}%" if d > .004 else f"come il prezzo di {_euro(p)}, senza interessi" if abs(d) < .005 else f"{_euro(-d)} in meno di {_euro(p)}")]


def _al_banco(t: str) -> list[str]:
    """«Prosciutto a 24,90 al kg, un etto e mezzo»."""
    kg = _un_solo(rf"{_SOLDI} (?:al|il|per) (?:kg|chilo)\b", t)
    if not kg:
        return []
    e = _un_solo(rf"(?:{_N}|\b(un|mezzo)) ett[oi](?: (e mezzo))?\b", t[:kg.start()] + " # " + t[kg.end():])
    if not e or _numeri(t) != 1 + bool(e[1]):
        return []
    etti = (_num(e[1]) if e[1] else .5 if e[2] == "mezzo" else 1) + (.5 if e[3] else 0)
    return [f"{scritto(etti)} {'etto' if etti == 1 else 'etti'} sono {scritto(etti * 100)} grammi: a {_euro(_num(kg[1]))} al kg fanno {_euro(_num(kg[1]) * etti / 10)}"]


def _ogni_tanti_mesi(t: str) -> list[str]:
    m = _un_solo(rf"{_SOLDI} ogni (\d{{1,2}}) mesi\b", t)
    if not m or _numeri(t) != 2 or not int(m[2]) or not _QUANTO.search(t):
        return []
    v = _num(m[1]) / int(m[2])
    return [f"{_euro(_num(m[1]))} ogni {m[2]} mesi sono {_euro(v)} al mese e {_euro(v * 12)} all'anno"]


def _mensilita(t: str) -> list[str]:
    m = _un_solo(r"\b(1[2-6]) mensilita\b", t)
    if not m or _numeri(t) != 2:
        return []
    v = _num(re.search(_N, t[:m.start()] + " " + t[m.end():])[1])
    if re.search(r"\b(?:ral|all'anno lordi|annu[oai]\w*)\b", t) and re.search(r"\bal mese\b|\bmensil\w+", t[:m.start()]):
        return [f"{_euro(v)} diviso {m[1]} mensilità = {_euro(v / int(m[1]))} a mensilità, lordi se la cifra è lorda"] if v > 5000 else []
    return [f"{_euro(v)} × {m[1]} mensilità = {_euro(v * int(m[1]))} all'anno"] if re.search(r"\b(?:all'|in un |ogni |l')anno\b|\bannu\w+", t) and v < 20000 else []


def _casa(t: str) -> list[str]:
    mq = r"(?:mq|m2|metri quadr\w+)"
    m = re.search(rf"{_N} ?{mq}\b[^.?!\d]{{0,15}}\ba {_SOLDI} (?:al|a) {mq}", t)
    if m and _numeri(re.sub(r"\bm2\b", "mq", t)) == 2:
        return [f"{scritto(_num(m[1]))} metri quadrati a {_euro(_num(m[2]))} l'uno = {_euro(_num(m[1]) * _num(m[2]))}"]
    q = _un_solo(rf"{_N}%", t)
    if q and re.search(r"\b(?:agenzia|provvigion\w+|commission\w+)\b", t) and re.search(r"\bpiu (?:l')?iva\b|\+ ?iva\b", t) and _numeri(t) == 2:
        v = _num(re.search(_N, t[:q.start()] + " " + t[q.end():])[1])
        a = v * _num(q[1]) / 100
        return [f"il {scritto(_num(q[1]))}% di {_euro(v)} è {_euro(a)}; con l'IVA al 22% {_euro(a * 1.22)}"]
    return []


def _calo(t: str) -> list[str]:
    """«Ho perso 4 chili su 82», «pagata 15000, ora vale 9000», «da 50 a 35 litri»."""
    if _numeri(t) != 2:
        return []
    if m := re.search(rf"\b(?:perso|presi|preso|guadagnato|risparmiato|tolto) {_N} ?(?:[a-z€]+ )?su {_N}", t):
        a, b = _num(m[1]), _num(m[2])
        return [f"{scritto(a)} su {scritto(b)} è il {scritto(a / b * 100)}%"] if b and a <= b and re.search(r"\bpercentual\w+|%", t) else []
    if (m := re.search(rf"\b(?:pagat\w+|comprat\w+|cost\w+) {_SOLDI}[^?!\d]{{0,15}}\b(?:ora|adesso|oggi)\b[^?!\d]{{0,12}}\b(?:vale|valgono|costa|costano) {_SOLDI}", t)) or (
            m := re.search(rf"\bda {_N} ?([a-z]+)? a {_N} ?(?:[a-z]+)?\b[^?!\d]{{0,35}}\bpercentual\w+", t)):
        a, b = _num(m[1]), _num(m[m.lastindex])
        if not a or a == b or re.search(r"\b(?:ore|minuti|anni|giorni)\b", t):
            return []
        return [f"da {scritto(a)} a {scritto(b)}: {scritto(abs(a - b))} in {'meno' if b < a else 'più'}, cioè il {scritto(abs(a - b) / a * 100)}%"]
    return []


def _fette(t: str) -> list[str]:
    m = re.search(r"\b(\d{1,3}) (?:pizze|torte|confezioni|scatole|pacchi|casse) (?:da|con|di) (\d{1,3}) (fette|pezzi|bottiglie|biscotti|cioccolatini|uova)\b", t)
    gente = _un_solo(r"\b(?:siamo in |in )?(\d{1,3})\b", t[:m.start()] + " # " + t[m.end():]) if m else None
    if not gente or _numeri(t) != 3 or not int(gente[1]) or not re.search(r"\b(?:a testa|ciascuno|ognuno|per uno)\b", t):
        return []
    n, g = int(m[1]) * int(m[2]), int(gente[1])
    return [f"{m[1]} × {m[2]} = {n} {m[3]}, diviso {g} = {n // g} a testa" + (f" e ne avanzano {n % g}" if n % g else "")]


def _strada_fatta(t: str) -> list[str]:
    v, m = _un_solo(rf"{_N} ?(?:km/h|km all'ora|chilometri all'ora|all'ora)", t), _un_solo(r"\b(\d{1,3}) minuti\b", t)
    if not v or not m or _numeri(t) != 2 or not re.search(r"\bquant[ie] (?:km|chilometri|strada)\b", t):
        return []
    return [f"{m[1]} minuti a {scritto(_num(v[1]))} km/h sono {scritto(_num(v[1]) * int(m[1]) / 60)} km"]




def _in_tasca(t: str) -> list[str]:
    """Quanto resta, quanto si risparmia, quanto mettere via, un abbonamento in un anno."""
    if _numeri(t) == 2 and (m := re.search(rf"\b(?:guadagn\w+|prend\w+|stipendio|entrate)\b[^.?!\d]{{0,25}}{_SOLDI}[^.?!\d]{{0,25}}\b(?:spend\w+|uscite|spese)\b[^.?!\d]{{0,15}}{_SOLDI}", t)) and re.search(r"\b(?:risparmi\w+|rest\w+|avanz\w+|metto via)\b", t) and not re.search(r"\bal giorno\b|\bsettiman\w+|\brisparmi\w+ [^?]{0,20}\b(?:\d+|due|tre) ann", t):
        a, b = _num(m[1]), _num(m[2])
        return [f"{_euro(a)} meno {_euro(b)} = {_euro(a - b)} al mese, cioè {_euro((a - b) * 12)} in un anno se sono cifre mensili (con 12 mensilità)"] if a > b else []
    if _numeri(t) == 2 and (m := re.search(rf"\bmettere (?:via|da parte)\b[^.?!\d]{{0,40}}{_SOLDI}[^.?!\d]{{0,15}}\b(?:tra|fra|in|entro) (\d{{1,3}}) (mesi|anni)\b", t)) and re.search(r"\bal mese\b|\bogni mese\b", t) and int(m[2]):
        mesi = int(m[2]) * (12 if m[3] == "anni" else 1)
        return [f"{_euro(_num(m[1]))} diviso {mesi} mesi = {_euro(_num(m[1]) / mesi)} al mese"]
    if m := re.search(rf"\b(?:ho|avevo|parto da) {_SOLDI}[,.]? (?:e )?(?:ne )?(?:spendo|ho speso|pago|ho pagato|compro|tolgo)((?:[^.?!\d]{{0,25}}\d+(?:,\d+)?){{1,8}})[^.?!\d]{{0,15}}[,.?]? ?(?:e )?quant[oi] (?:mi |ne )?(?:mi )?(?:rest\w+|riman\w+|avanz\w+)", t):
        usciti = [_num(x) for x in re.findall(_N, m[2])]
        if re.search(rf"\d [a-z ]+ (?:da|a) {_N}", m[2]):   # «3 magliette da 12»: un prezzo per tanti pezzi
            return []
        if _numeri(t) != len(usciti) + 1 or "%" in t or sum(usciti) > _num(m[1]):
            return []
        return [f"{_euro(_num(m[1]))} meno {' meno '.join(_euro(x) for x in usciti)} = {_euro(_num(m[1]) - sum(usciti))}"]
    if (m := re.search(rf"\bho speso ((?:{_SOLDI}(?:, | e |; )[^\d,;.?!]{{0,15}}){{1,12}}{_SOLDI})[^\d?]{{0,12}}\bquanto\b[^?\d]{{0,20}}\b(?:in tutto|totale|speso)\b", t)):
        v = [_num(x) for x in re.findall(_N, m[1])]
        return [f"{' + '.join(scritto(x) for x in v)} = {_euro(sum(v))}"] if _numeri(t) == len(v) > 1 else []
    if _numeri(t) == 1 and (m := re.search(rf"{_SOLDI} (al|ogni) (mese|giorno)\b", t)) and re.search(r"\b(?:in un|all'|ogni|al) ?anno\b", t) and _QUANTO.search(t) and not re.search(r"\bann[oi] scors|\blord\w+|\bnett\w+|\bstipendio\b", t):
        k = (14 if "quattordicesima" in t else 13 if "tredicesima" in t else 12) if m[3] == "mese" else 365
        return [f"{_euro(_num(m[1]))} × {k} = {_euro(_num(m[1]) * k)} in un anno"]
    return []


def _tanti_a_tanto(t: str) -> list[str]:
    """«45 litri a 1,78», «5 kg di mele a 2,30 al kg»."""
    m = re.search(rf"{_N} ?(litri|kg|chili|metri|pezzi|bottiglie|ore) (?:di [a-z]+ )?a {_N}(?: ?(?:€|euro))?(?: (?:al|l'|il|a|all'|per) ?(?:uno?a?|kg|chilo|litro|metro|pezzo|bottiglia|ora))?(?= ?(?:[?.,]|$| quant\w+))", t)
    if not m or _numeri(t) != 2 or m[2] in ("ore", "pezzi", "bottiglie") and not re.search(r"\b(?:l'un[oa]|all'ora|l'ora|al pezzo|a bottiglia)\b", t) or re.search(r"\b(?:temperatura|grad\w+|pressione|distan\w+)\b", t):
        return []
    return [f"{scritto(_num(m[1]))} {m[2]} a {_euro(_num(m[3]))} = {_euro(_num(m[1]) * _num(m[3]))}"]


def _iva(t: str) -> list[str]:
    q, prezzo = _un_solo(r"\biva (?:al |del |inclusa al |compresa al )?(4|5|10|22)\b ?%?|\b(4|5|10|22)% (?:di )?iva\b", t), None
    if not q or _numeri(t) != 2:
        return []
    prezzo, a = _num(re.search(_N, t[:q.start()] + " " + t[q.end():])[1]), int(q[1] or q[2])
    if re.search(r"\bsenza\b|\bscorpor\w+|\bcompresa\b|\binclusa\b|\bcon (?:l')?iva\b|\bivat\w+", t) and re.search(r"\bsenza\b|\bscorpor\w+|\bimponibile\b|\bnetto\b", t):
        return [f"{_euro(prezzo)} con l'IVA al {a}%: senza sono {_euro(prezzo / (1 + a / 100))} (diviso {scritto(1 + a / 100)}, non meno il {a}%) e l'IVA è {_euro(prezzo - prezzo / (1 + a / 100))}"]
    if re.search(r"\bcompresa\b|\binclusa\b|\bivat\w+|\bsenza\b|\blegge\b|\btotale\b|\bcon (?:l')?iva\b", t) or not re.search(r"\biva [^?]{0,15}\bsu |(?:\bpiu |\+ ?)(?:l')?iva\b|\baggiung\w+", t):
        return []
    return [f"IVA al {a}% su {_euro(prezzo)}: {_euro(prezzo * a / 100)}, in tutto {_euro(prezzo * (1 + a / 100))}"]


def _che_percentuale(t: str) -> list[str]:
    m = re.search(rf"{_N} (?:e |rispetto a [^\d]{{0,5}})?(?:che|quale|quanta) percentuale (?:di|su|rispetto a) {_N}|\bche percentuale (?:e|sono|fa|fanno) {_N} (?:su|di|rispetto a) {_N}", t)
    if not m or _numeri(t) != 2:
        return []
    a, b = _num(m[1] or m[3]), _num(m[2] or m[4])
    return [f"{scritto(a)} su {scritto(b)} è il {scritto(a / b * 100)}%"] if b else []


def _figure(t: str) -> list[str]:
    """Perimetri, aree e volumi coi numeri nella domanda."""
    n = [_num(x) for x in re.findall(_N, t)]
    if not n or len(n) != _numeri(t) or len(n) > 3 or not all(n) or re.search(r"\b(?:costa\w*|euro|pittur\w+|piastrell\w+|diagonale)\b", t):
        return []
    f = lambda v: scritto(v)
    if "rettangolo" in t and "triangolo" not in t and len(n) == 2 and re.search(r"\b(?:lati|base|per|x|e)\b", t):
        if "perimetro" in t and "area" not in t:
            return [f"perimetro: 2 × ({f(n[0])} + {f(n[1])}) = {f(2 * sum(n))}"]
        if re.search(r"\barea\b", t) and "perimetro" not in t and re.search(r"\barea (?:di|del) ", t):
            return [f"area: {f(n[0])} × {f(n[1])} = {f(n[0] * n[1])}"]
    if "triangolo" in t and len(n) == 2 and re.search(r"\barea\b", t) and "base" in t and "altezza" in t:
        return [f"area: {f(n[0])} × {f(n[1])} : 2 = {f(n[0] * n[1] / 2)}"]
    if re.search(r"\bcubo\b", t) and len(n) == 1 and re.search(r"\b(?:lato|spigolo)\b", t):
        return [f"cubo di lato {f(n[0])}: volume {f(n[0] ** 3)}, superficie totale {f(6 * n[0] ** 2)}"]
    if "quadrato" in t and len(n) == 1 and "lato" in t:
        if re.search(r"\b(?:di|con|e|ha) (?:un'|l'|un |una |ha )?area (?:di |e )?", t) and re.search(r"\bquant\w+[^?]{0,30}\blato\b|\btrova\w* il lato\b", t):
            return [f"lato: radice di {f(n[0])} = {f(n[0] ** .5)}"]
        if re.search(rf"\blato (?:di |lungo |e |= ?)?{_N}", t):
            return [f"quadrato di lato {f(n[0])}: perimetro {f(4 * n[0])}, area {f(n[0] ** 2)}"]
    return []


def _tasso_zero(t: str) -> list[str]:
    m = re.search(rf"{_N} ?(?:€|euro)[^.?!\d]{{0,25}}\b(?:in|per) (\d{{1,3}}) (?:mesi|rate)\b", t)
    if not m or not re.search(r"\btasso (?:zero|0)\b|\bsenza interessi\b|\binteressi (?:zero|0)\b", t) or _numeri(re.sub(r"\b(?:tasso|interessi) 0\b", "", t)) != 2 or not int(m[2]):
        return []
    return [f"{_euro(_num(m[1]))} in {m[2]} rate senza interessi: {_euro(_num(m[1]) / int(m[2]))} al mese (da guardare il TAEG: se non è 0 ci sono spese)"]


def fatti(t: str) -> list[str]:
    for regola in (_uno_paga_tanto, _resto_diviso, _in_quote, _piu_commissione, _albergo, _uova, _orario_arrivo, _tempo_per_prezzo, _percento_e_poi, _mutuo_che_serve, _resto_semplice, _rate_rimaste, _volte_al_giorno, _un_tanto_al_giorno, _stipendio_meno_voci, _tornare_pari,
                   _pagano_meno, _ettari, _passo_tenuto, _passo_in_minuti, _diviso_in_rate, _conto_a_testa, _figli_a_testa, _sbalzo, _volte_all_ora, _comprato_a_rate, _al_banco, _ogni_tanti_mesi, _mensilita, _casa, _calo, _fette, _strada_fatta, _consumo, _giorni_al_mese, _ore_al_giorno, _secondo_pezzo, _sconto_e_coupon, _media_materie, _parti_diverse, _prezzo_di_prima, _tre_per_due, _in_piu_persone, _media_pesata, _vasca_e_pavimento, _su_e_giu, _prima_ora, _eta,
                   _una_scontata, _resto_scontato, _una_voce_non_di_tutti, _composto, _in_proporzione, _parete, _scala, _guadagno, _avanzano, _col_cambio, _rincaro, _paga_mensile, _piedi_e_pollici,
                   _gara, _file, _batteria, _calorie, _tasso_zero, _minuti_in_ore,
                   _in_tasca, _tanti_a_tanto, _iva, _che_percentuale, _figure):
        if note := regola(t):
            return note
    return []
