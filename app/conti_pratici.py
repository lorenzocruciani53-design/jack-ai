"""Altri conti di tutti i giorni gia' fatti, da dare all'AI insieme alla domanda (conti_comuni.py li chiama): le parti disuguali, il prezzo di prima dello
sconto, il 3x2, gli operai che diventano 4, le piastrelle per una stanza, il parcheggio a ore (1/1/2027).

Il testo arriva gia' liscio: minuscolo, senza accenti, coi numeri in cifre. Una regola che non e' sicura non dice niente: meglio nessun conto che uno di traverso."""
from __future__ import annotations

import math
import re

from .conti_detti import _N, _num, scritto

_E = r" ?(?:€|euro)?"
_QUANTO = re.compile(r"\bquant\w*\b|\?")


def _euro(v: float) -> str:
    t = scritto(round(v, 2))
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


def _in_piu_persone(t: str) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) ({_CHI})\b[^.?!\d]{{0,50}}\bin (\d{{1,3}}) (ore|giorni|minuti)\b[^.?!\d]{{0,30}}\b(\d{{1,3}}) (?:{_CHI})?\b(?! ?(?:ore|giorni|minuti))", t)
    if not m or not _QUANTO.search(t) or len(re.findall(r"\d+", t)) != 3 or not int(m[5]) or not int(m[1]):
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


def fatti(t: str) -> list[str]:
    for regola in (_parti_diverse, _prezzo_di_prima, _tre_per_due, _in_piu_persone, _media_pesata, _vasca_e_pavimento, _su_e_giu, _prima_ora, _eta):
        if note := regola(t):
            return note
    return []
