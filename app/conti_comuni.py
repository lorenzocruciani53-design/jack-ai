"""I conti di tutti i giorni, gia' fatti e messi accanto alla domanda (24/12/2026).

«Conviene il pacco da 750 g a 3,45 o quello da 1,2 kg a 5,88?»: un'AI ha risposto «quello grande», e due righe sotto si e' corretta. «49 non e' un quadrato perfetto»; «se tre
giorni fa era martedi', dopodomani e' sabato»; di un mutuo gli interessi sbagliati di 30.000 euro. Sono conti con uno schema: qui si riconosce lo schema, si trovano i numeri e si
fa il conto. Se manca un pezzo, o la frase non e' chiara, non si dice niente: un conto sbagliato fatto dal programma e' peggio di nessun conto. Quelli scritti per intero
(«il 20% di 135») sono in conti_detti.py, le date in tempo.py."""
from __future__ import annotations

import ast
import math
import re
from fractions import Fraction
from typing import NamedTuple

from . import compiti_svelti, conti_a_parole, conti_da_controllare, conti_pratici, indovinelli, lavoro_in_tanti, problemi, problemi_brevi, problemi_misti, problemi_scuola, problemi_svelti
from .conti_detti import _N, _num, cifre, scritto

LUNGA = 600   # caratteri: in un testo piu' lungo i numeri sono di un'altra cosa
_ACCENTI = str.maketrans("àèéìòù’", "aeeiou'")


def _liscia(testo: str) -> str:
    return re.sub(r"\s+", " ", cifre(testo).translate(_ACCENTI)).strip()


def _euro(v: float) -> str:
    """«4,60 €», «711 €»."""
    t = scritto(round(v, 2))
    return (t + "0" if "," in t and len(t.split(",")[1]) == 1 else t) + " €"


# ------------------------------------------------------------------------------------------------ quantita' e prezzi
class _Quanto(NamedTuple):
    da: int
    a: int
    quanto: float   # in grammi, in millilitri o in pezzi
    tipo: str       # peso, volume, pezzi
    detto: str


_MISURE = {"kg": (1000, "peso"), "chil": (1000, "peso"), "g": (1, "peso"), "gr": (1, "peso"), "gramm": (1, "peso"), "hg": (100, "peso"), "ett": (100, "peso"),
           "l": (1000, "volume"), "lt": (1000, "volume"), "litr": (1000, "volume"), "cl": (10, "volume"), "dl": (100, "volume"), "ml": (1, "volume")}
_COSE = r"pezzi|uova|rotoli|pannolin\w+|capsule|pastiglie|compresse|lavaggi|bustine|lattine|bottiglie|merendine|yogurt|vasetti|fazzoletti|salviette|cialde|brioche|cornetti|panini|quaderni|penne|batterie|pile|tovaglioli|sacchetti|piatti|bicchieri"
_QUANTITA = re.compile(rf"(?:{_N} ?(?:x|\*|per|bottigli[ae]|lattin[ae]|vasett[oi]|confezion[ei]|pacch[io]|pacchett[oi]|scatol[ae]|bust[ae]|latt[ei]|barattol[oi]|flacon[ei]) ?(?:da |di )?)?"
                       rf"(?:{_N}|\b(un|uno|una|mezzo|mezza)) ?(kg|chil[oi]|gr|g|grammi|grammo|hg|ett[oi]|lt|l|litr[oi]|cl|dl|ml)\b( e mezz[oa])?(?! ?/)")
_PEZZI = re.compile(rf"{_N} ({_COSE})\b(?! (?:da|di) \d)")
_AL = r"(?:al|all'|il|l'|per|ogni|/|a) ?(kg|chilo|ett[oo]|hg|litro|l|lt|pezzo|uno)\b"
_PREZZO_UNITARIO = re.compile(rf"(?:€ ?)?{_N} ?(?:€|euro)? ?{_AL}")
_PREZZO = re.compile(rf"(?:€ ?{_N}|{_N} ?(?:€|euro\b))")
_A_TANTO = re.compile(rf"(?: di [a-z]+(?: [a-z]+)?)? ?,? ?(?:a|per|che costa|costa|costano|viene|vengono|sta a|e a|da|=|-|:|\(|x)? ?(?:€ ?)?{_N}(?! ?(?:kg|chil|g\b|gr\b|gramm|hg|ett|l\b|lt\b|litr|cl\b|dl\b|ml\b|%|{_COSE}|or[ae]\b|giorn|person|km\b))")


def _quantita(t: str) -> list[_Quanto]:
    fuori = []
    for m in _QUANTITA.finditer(t):
        volte, n, un, u, mezzo = m[1], m[2], m[3], m[4], m[5]
        per, tipo = _MISURE.get(u) or next(v for k, v in _MISURE.items() if len(k) > 2 and u.startswith(k))
        quanto = ((_num(n) if n else 0.5 if un.startswith("mezz") else 1) + (0.5 if mezzo else 0)) * per * (_num(volte) if volte else 1)
        if quanto:
            fuori.append(_Quanto(m.start(), m.end(), quanto, tipo, m[0].strip()))
    for m in _PEZZI.finditer(t):
        if _num(m[1]) and not any(q.da <= m.start() < q.a for q in fuori):
            fuori.append(_Quanto(m.start(), m.end(), _num(m[1]), "pezzi", m[0].strip()))
    return sorted(fuori)


_BASE = {"peso": (1000, "al kg"), "volume": (1000, "al litro"), "pezzi": (1, "al pezzo")}
_ORDINE = ("il primo", "il secondo", "il terzo", "il quarto")
_CHIEDE_UNITA = re.compile(r"\b(?:al (?:kg|chilo|litro|pezzo)|all'etto|l'uno|l'una|cadaun\w+|a pezzo)\b")
_CONFRONTA = re.compile(r"\b(?:conviene|convien|conveng\w+|meglio|costa (?:di )?(?:meno|piu)|risparmi\w+|quale (?:prendo|compro)|piu convenient\w+|che prendo|o quell[oai])\b")
_QUANTO_COSTA = re.compile(r"\bquant[oi]\b.{0,40}\b(?:pag\w+|cost\w+|vien\w+|spend\w+|fa|fanno|devo|sono|e)\b|\bquanto\b\W*$")


def _coppie(t: str) -> list[tuple[_Quanto, float]]:
    """Ogni quantita' col suo prezzo: «750 g a 3,45», «3,45 euro per 750 g»."""
    unitari = [(m.start(), m.end()) for m in _PREZZO_UNITARIO.finditer(t)]
    dentro = lambda i: any(a <= i < b for a, b in unitari)  # noqa: E731
    fuori, tutte = [], _quantita(t)
    for i, q in enumerate(tutte):
        m = _A_TANTO.match(t, q.a)
        if m and not dentro(m.start(1)) and (i + 1 == len(tutte) or m.end() <= tutte[i + 1].da):
            fuori.append((q, _num(m[1])))
    if len(fuori) == 1 and fuori[0][0].tipo == "pezzi" and (m := re.search(rf"\bo (?:quell[ao] da |una da |un pacco da |da )?{_N} (?:a|per) (?:€ ?)?{_N}", t[fuori[0][0].a:])):   # «12 uova a 3,20 o 6 a 1,80»
        fuori.append((_Quanto(fuori[0][0].a + m.start(1), fuori[0][0].a + m.end(1), _num(m[1]) or 1, "pezzi", m[1]), _num(m[2])))
    if not fuori:   # «3,45 euro per 750 g»
        for q in tutte:
            m = re.search(rf"(?:€ ?{_N}|{_N} ?(?:€|euro))(?: (?:per|la confezione da|il pacco da|quello da|quella da|un pacco da|una confezione da))? $", t[max(0, q.da - 60):q.da])
            if m and not dentro(max(0, q.da - 60) + m.start()):
                fuori.append((q, _num(m[1] or m[2])))
    return [(q, p) for q, p in fuori if p > 0]


def _spesa(t: str, coppie: list[tuple[_Quanto, float]]) -> str:
    """«2 kg di pane a 3,50 al kg e 1 kg di mele a 2 euro, quanto spendo?»: ogni cosa col suo prezzo, e la somma."""
    if not re.search(r"\bquant[oi]\b.{0,30}\b(?:spend\w+|pag\w+|vien\w+|cost\w+|fa|devo)\b", t):
        return ""
    cose, tutte = {q.da: (q, p, _euro(p)) for q, p in coppie}, _quantita(t)
    for m in _PREZZO_UNITARIO.finditer(t):
        davanti = [q for q in tutte if q.a <= m.start() and m.start() - q.a < 40 and q.da not in cose]
        if m[2] in ("pezzo", "uno") or not davanti:
            return ""
        per, tipo = _MISURE.get(m[2]) or next(v for k, v in _MISURE.items() if len(k) > 2 and m[2].startswith(k))
        q = davanti[-1]
        if q.tipo != tipo:
            return ""
        costo = q.quanto / per * _num(m[1])
        cose[q.da] = (q, costo, f"{_euro(_num(m[1]))} al {m[2]} = {_euro(costo)}")
    if len(cose) < 2 or len(cose) != len([q for q in tutte if not any(m.start() <= q.da < m.end() for m in _PREZZO_UNITARIO.finditer(t))]) or len(cose) == len(coppie) and _CONFRONTA.search(t):
        return ""
    if sum(q.tipo != "pezzi" and q.quanto not in (100, 1000) for q, p, d in cose.values() if d == _euro(p)) > 1:   # «2 kg a 1,80 e 3 kg a 2,20»: sono prezzi al chilo, non del sacchetto
        return ""
    return "; ".join(f"{q.detto} a {detto}" for q, _, detto in (cose[k] for k in sorted(cose))) + f": in tutto {_euro(sum(p for _, p, _ in cose.values()))}"


# «4 risme a 12,50 l'una, 2 toner a 38 euro e una cucitrice da 59,90, più IVA»: un ordine, una nota spese. Ogni numero deve avere il suo posto, se no si tace.
_RIGA_ORDINE = re.compile(rf"(?:(?P<n>(?<![\d.,/%])\d{{1,4}}(?![\d.,/%])) ?(?:x |pz\.? |pezzi (?:di )?)?|\bun(?:[oa] |'| ))(?P<cosa>[a-z][a-z' ]{{2,45}}?) ?[,:]? ?(?:a|da|=|costa(?:no)?) (?:€ ?)?{_N} ?(?:€|euro\b)?(?: ?(?:l'un[oa]|ciascun\w+|cadaun\w+|cad\b\.?|al pezzo|a pezzo))?")
_SENZA_IVA = re.compile(r"\b(?:senza (?:l')?iva|iva esclus\w+|al netto (?:dell')?iva|oltre (?:l')?iva|escluso iva)\b|(?:\+|\bpiu) ?(?:l')?iva\b|\baggiung\w+ (?:l')?iva\b")
_CON_IVA = re.compile(r"\biva (?:inclus\w+|compres\w+|gia dentro)|\bcompres[oa] (?:l')?iva\b|\bivat[oi]\b")


def _ordine(t: str) -> list[str]:
    """La somma di un elenco di cose col loro prezzo, con l'IVA se la chiede."""
    if not re.search(r"\btotal\w+|\bin tutto\b|\bsomm\w+|\bfammi il conto\b|\bquanto (?:fa|fanno|viene|vengono|spendo|pago|devo)\b", t) or re.search(r"\bscont\w+|\bkg\b|\bchil[oi]\b|\betto\b|\blitr[oi]\b|\bspedizion\w+|\bogni\b|\bal (?:mese|giorno|metro)\b", t):
        return []
    righe = [m for m in _RIGA_ORDINE.finditer(t)]
    resto = _RIGA_ORDINE.sub(" ", t)
    quote = [_num(m[1]) for m in re.finditer(rf"{_N} ?%", resto)]
    if len(righe) < 2 or len(quote) > 1 or re.search(r"\d", re.sub(rf"{_N} ?%", " ", resto)):
        return []
    parti = [(int(m["n"] or 1), m["cosa"].strip(), _num(m[3])) for m in righe]
    netto = sum(n * p for n, _, p in parti)
    riga = " + ".join(f"{n} × {_euro(p)}" if n > 1 else _euro(p) for n, _, p in parti) + f" = {_euro(netto)}"
    if "iva" not in t or _CON_IVA.search(t) and not _SENZA_IVA.search(t):
        return [riga]
    quota = quote[0] if quote else 22
    if quota not in (4, 5, 10, 22) or not (_SENZA_IVA.search(t) or re.search(r"\bcon (?:l')?iva\b", t)):
        return []
    iva = round(netto * quota / 100, 2)
    return [f"{riga} senza IVA; IVA al {scritto(quota)}% = {_euro(iva)}; totale con l'IVA {_euro(netto + iva)}"]


def _prezzi(t: str) -> list[str]:
    if ordine := _ordine(t):
        return ordine
    note, coppie = [], _coppie(t)
    if (m := re.search(r"(?<![\d.,])([2-9]) ?(?:x|per) ?([1-8])\b(?! ?(?:cm|m\b|metri|mm))", t)) and int(m[1]) > int(m[2]) and re.search(r"\bofferta\b|\bpromo\w*|\b(?:il|col|con il|in|un|al) [2-9] ?x ?[1-8]\b", t):   # «il 3x2 su uno shampoo da 4,50»
        soldi = [_num(x[1] or x[2]) for x in _PREZZO.finditer(t)] or [_num(x[1]) for x in re.finditer(rf"\b(?:da|a|costa) {_N}(?! ?x)", t[m.end():])]
        if len(soldi) == 1:
            presi, pagati = int(m[1]), int(m[2])
            return [f"{presi}x{pagati} su un pezzo da {_euro(soldi[0])}: {presi} pezzi si pagano {_euro(soldi[0] * pagati)}, cioè {_euro(soldi[0] * pagati / presi)} l'uno, uno sconto del {scritto((1 - pagati / presi) * 100)}% (solo se ne servono davvero {presi})"]
    tipi = {q.tipo for q, _ in coppie}
    if len(coppie) >= 2 and len(tipi) == 1 and len(coppie) <= 4 and (_CONFRONTA.search(t) or _CHIEDE_UNITA.search(t)):
        per, detto = _BASE[tipi.pop()]
        ognuno = [p / q.quanto * per for q, p in coppie]
        riga = "; ".join(f"{q.detto} a {_euro(p)} vengono {_euro(u) if u >= 0.1 else scritto(u, 4) + ' €'} {detto}" for (q, p), u in zip(coppie, ognuno))
        minimo = min(ognuno)
        if len([u for u in ognuno if abs(u - minimo) < 0.005]) > 1:
            return [f"{riga}: costano uguale"]
        i = ognuno.index(minimo)
        return [f"{riga}: conviene {_ORDINE[i]} ({coppie[i][0].detto}), che costa meno {detto}"]
    if (somma := _spesa(t, coppie)):
        return [somma]
    if len(coppie) == 1 and _CHIEDE_UNITA.search(_PREZZO_UNITARIO.sub(" ", t)):
        q, p = coppie[0]
        per, detto = _BASE[q.tipo]
        if "etto" in _CHIEDE_UNITA.search(t)[0]:
            per, detto = 100, "all'etto"
        return [f"{q.detto} a {_euro(p)} vengono {_euro(p / q.quanto * per)} {detto}"]
    if not _QUANTO_COSTA.search(t):
        return note
    if len(coppie) == 1 and not _PREZZO_UNITARIO.search(t):   # «3 kg costano 7,50, quanto costano 5 kg?»
        q, p = coppie[0]
        altre = [x for x in _quantita(t) if x.tipo == q.tipo and x.da != q.da]
        if len(altre) == 1 and (re.search(r"\bquanto (?:\w+ ){0,3}$", t[:altre[0].da]) or re.match(r" (?:\w+ ){0,2}?quanto\b", t[altre[0].a:])):
            return [f"se {q.detto} costano {_euro(p)}, {altre[0].detto} costano {_euro(p / q.quanto * altre[0].quanto)}"]
    unitari = list(_PREZZO_UNITARIO.finditer(t))
    if len(unitari) == 1 and not coppie and re.search(r"€|euro|cost|pag|prezz|spend", t):   # «28 euro al kg, quanto pago un etto e mezzo?»
        m = unitari[0]
        u = m[2]
        if u in ("pezzo", "uno"):
            return note
        per, tipo = _MISURE.get(u) or next(v for k, v in _MISURE.items() if len(k) > 2 and u.startswith(k))
        altre = [q for q in _quantita(t) if q.tipo == tipo and not m.start() <= q.da < m.end()]
        if len(altre) == 1 and not re.search(r"\bkm\b|chilometr", t):
            return [f"{altre[0].detto} a {_euro(_num(m[1]))} {'al' if u != 'etto' else 'all’'}{' ' if u != 'etto' else ''}{u} fanno {_euro(altre[0].quanto / per * _num(m[1]))}"]
    return note


# ------------------------------------------------------------------------------------------------ strada, benzina, velocita'
_KM = re.compile(rf"{_N} ?(?:km|chilometri)\b(?! ?(?:/|al l|con un l|all'ora|orari|per litro|ogni litro|l'ora))")
_CONSUMO = re.compile(rf"{_N} ?(?:l|litri)? ?(?:ogni|per|x|/|su|ai|a) ?100(?: ?(?:km|chilometri))?\b")
_KM_LITRO = re.compile(rf"{_N} ?(?:km|chilometri)? ?(?:al|con un|per|ogni|/) ?(?:litro|l)\b")
_AL_LITRO = re.compile(rf"{_N} ?(?:€|euro)? ?(?:al|a|il|/) ?(?:litro|l)\b|\b(?:benzina|gasolio|diesel|metano|gpl|carburante) (?:\w+ ){{0,3}}?(?:€ ?)?{_N}(?! ?(?:km|litri|l\b|ogni|per 100|%))")
_VELOCE = re.compile(rf"(?:\ba |\bai |\bdi )?{_N} ?(?:km/h|kmh|km all'ora|km orari|chilometri all'ora|chilometri orari|all'ora|orari)\b")
_TEMPO = re.compile(rf"\bin (?:{_N} ?(?:ore|ora|h)\b)?(?: ?(?:e )?{_N} ?(?:minuti|min|')(?!\w))?(?P<mezzo> e mezz[ao])?")
_IN_QUANTI = re.compile(r"\b(?:siamo in|in|tra|fra|divis\w+ (?:in|per)|dividiamo in) (\d{1,2})(?= ?(?:persone|amici|$|[?!.,]))")


def _ore(h: float) -> str:
    m = round(h * 60)
    return f"{m // 60} or{'a' if m // 60 == 1 else 'e'}" + (f" e {m % 60} minuti" if m % 60 else "") if m >= 60 else f"{m} minuti"


def _primo(cerca, t: str, prima: list[str]):
    """Il pezzo che serve: nella domanda, o in quelle di prima («e se fossero 500 km?»)."""
    return next((x for x in (cerca(s) for s in (t, *prima)) if x is not None), None)


def _strada(t: str, prima: list[str]) -> list[str]:
    def consumo(s):
        tutti = {_num(m[1]) for m in _CONSUMO.finditer(s)} | {100 / _num(m[1]) for m in _KM_LITRO.finditer(s) if _num(m[1]) > 4 and not re.search(r"€|euro", m[0])}
        return tutti.pop() if len(tutti) == 1 else None

    def al_litro(s):
        tutti = {v for m in _AL_LITRO.finditer(s) if 0.3 <= (v := _num(m[1] or m[2])) <= 4}
        if not tutti and (_KM_LITRO.search(s) or _CONSUMO.search(s)) and re.search(r"\b(?:cost\w+|spend\w+|quanto)\b", s):   # «un'auto che fa 15 km al litro, a 1,80»: il prezzo detto senza euro
            tutti = {_num(x) for x in re.findall(r"(?<![\w,.])(?:a|con (?:la |il )?(?:benzina|diesel|gasolio) a) ([12][.,]\d{2,3})(?![\d,.]|\s?(?:km|litri|l\b|m\b|metri|%))", s)}
        return tutti.pop() if len(tutti) == 1 else None
    km = [m for m in _KM.finditer(_CONSUMO.sub(" ", _KM_LITRO.sub(" ", t)))]
    note = []
    di_carburante = re.search(r"\b(?:benzina|gasolio|diesel|metano|gpl|carburante|litr\w+|consum\w+|pieno|spend\w+)\b", t) or prima and re.search(r"\b(?:benzina|gasolio|diesel|carburante|litri)\b", prima[0]) and re.match(r"(?:e|ma)\b", t)
    if len(km) == 1 and di_carburante and (c := _primo(consumo, t, prima)) and 1 < c < 60:
        quanti = _num(km[0][1])
        litri = quanti * c / 100
        riga = f"{scritto(quanti)} km a {scritto(c)} litri ogni 100 km = {scritto(litri)} litri"
        if p := _primo(al_litro, t, prima):
            costo = litri * p
            riga += f", a {scritto(p, 3)} € al litro = {_euro(costo)}"
            if (m := _IN_QUANTI.search(t)) and 1 < int(m[1]) < 10:
                riga += f", cioè {_euro(costo / int(m[1]))} a testa in {m[1]}"
        note.append(riga + (" (andata e ritorno il doppio, se i km sono solo quelli dell'andata)" if re.search(r"\band\w+ e ritorno\b|\ba/r\b", t) else ""))
    veloce = _VELOCE.search(t)
    senza = _VELOCE.sub(" ", t)
    km = [m for m in _KM.finditer(senza)]
    if veloce and len(km) == 1 and re.search(r"\b(?:quanto|quante ore|tempo|a che ora)\b", t) and not re.search(r"\bmult\w*|\blimite\b|\bautovelox\b", t) and _num(veloce[1]):
        note.append(f"{scritto(_num(km[0][1]))} km a {scritto(_num(veloce[1]))} km/h di media = {_ore(_num(km[0][1]) / _num(veloce[1]))}, senza soste")
    elif veloce and not km and re.search(r"\bquant[ie] (?:km|chilometri)\b|\bquanta strada\b", t) and (m := re.search(rf"\b(?:in|per|dopo) (?:{_N} ?(?:ore|ora)\b|(un'ora))(?: e (?:(mezz[ao]|un quarto)|{_N} minuti))?", senza)):
        h = (_num(m[1]) if m[1] else 1) + (0.5 if (m[3] or "").startswith("mezz") else 0.25 if m[3] else _num(m[4]) / 60 if m[4] else 0)
        note.append(f"{_ore(h)} a {scritto(_num(veloce[1]))} km/h di media = {scritto(h * _num(veloce[1]))} km")
    elif not veloce and len(km) == 1 and (m := _TEMPO.search(senza)) and (m[1] or m[2]) and re.search(r"\b(?:media|velocita|passo|ritmo|andatura|al km|quanto (?:vado|sono andat\w+|andavo))\b", t):
        h = (_num(m[1]) if m[1] else 0) + (_num(m[2]) / 60 if m[2] else 0) + (0.5 if m["mezzo"] else 0)
        d = _num(km[0][1])
        if h and d:
            passo = round(h * 3600 / d)
            note.append(f"{scritto(d)} km in {_ore(h)} = {scritto(d / h, 1)} km/h di media" + (f", cioè {passo // 60} minuti e {passo % 60:02d} secondi al km" if d / h < 25 else ""))
    return note


# ------------------------------------------------------------------------------------------------ percentuali
_PREZZI_NETTI = re.compile(r"\b(?:prezz[oi]|import[oi]|cifr[ae]) (?:[a-z']+ ){0,2}(?:senza (?:l')?iva|iva esclus\w+|al netto)|(?:\+|\bpiu) ?(?:l')?iva\b")


def _percentuali(t: str) -> list[str]:
    quote = [_num(m[1]) for m in re.finditer(rf"{_N}%", t)]
    if len(quote) in (2, 3) and re.search(r"\b(?:scont\w+|sald[oi]|ribass\w+|promozion\w+|(?:mi |ti )?fanno (?:gia )?(?:il|un))\b", t) and re.search(r"\b(?:poi|ulterior\w+|extra|altr[oi]|in piu|aggiuntiv\w+|cassa|sopra)\b", t) and all(0 < q < 100 for q in quote):
        if len(quote) == 3 and quote[2] == quote[0] + quote[1]:   # «il 30% più un altro 10%: è il 40%?»: l'ultimo e' la somma che ha fatto lui, non un terzo sconto
            quote.pop()
        soldi = [_num(m[1] or m[2]) for m in _PREZZO.finditer(t)]
        if len(soldi) == 1 and not re.search(r"\biva\b|\btass\w+|\baument\w+|\brincar\w+|\binteress\w+|\bpiu il\b|\bcommission\w+", t):
            passi, v = [], soldi[0]
            for q in quote:
                v *= 1 - q / 100
                passi.append(f"meno il {scritto(q)}% = {_euro(v)}")
            return [f"{_euro(soldi[0])} {'; poi '.join(passi)}. In tutto lo sconto è del {scritto((1 - v / soldi[0]) * 100)}%, non del {scritto(sum(quote))}%"]
    if re.search(r"\bpercentual\w+|\bper ?cento\b|(?<!\d)%|\bdi quanto (?:e |ha )?(?:\w+ )?(?:aument|sal|cresc|cal|scen|sces|dimin|rincar)\w*", t) and not quote:
        m = (re.search(r"\bpassat\w+|\baument\w+|\bsal\w+|\bsces\w+|\bcal\w+|\bdiminu\w+|\bcresc\w+|\bcresciut\w+|\brincar\w+|\bscont\w+|\bribass\w+|\bvariazion\w+|\bdifferenza\b|\bandat\w+", t) and not re.search(r"\bdai? \d+ ai? \d+ ann[oi]\b", t)
             and re.search(rf"\bda (?:€ ?)?{_N}(?: ?(?:€|euro))? (?:e |(?:e |ad?) )?(?:\w+ ){{0,2}}?a (?:€ ?)?{_N}", t)
             or re.search(rf"\b(?:prima|costava|era|erano|pagavo|prendevo|pesavo)\b[^\d?!]{{0,40}}{_N}[^\d?!]{{0,40}}\b(?:ora|adesso|oggi|invece|poi)\b[^\d?!]{{0,40}}{_N}", t))
        if m and (a := _num(m[1])) and (b := _num(m[2])) and a != b:
            return [f"da {scritto(a)} a {scritto(b)} è {'un aumento' if b > a else 'un calo'} di {scritto(abs(b - a))}, cioè del {scritto(abs(b - a) / a * 100)}%"]
    if m := re.search(rf"{_N}% (?:di |d')?iva (?:su|di) (?:€ ?)?{_N}", t):
        return [f"il {scritto(_num(m[1]))}% di IVA su {_euro(_num(m[2]))} è {_euro(_num(m[1]) * _num(m[2]) / 100)}: in tutto {_euro(_num(m[2]) * (1 + _num(m[1]) / 100))}"]
    if re.search(r"\bsenza (?:l')?iva\b|\bscorpor\w+|\bimponibile\b|\bquant\w*'? ?(?:e |c'e )?(?:di |l')iva\b", t) and re.search(r"\biva (?:inclus\w+|compres\w+)|\bivat[oi]\b|\bcon (?:l')?iva\b|\bcompresa (?:l')?iva\b|\bscorpor\w+", t):
        soldi, quota = [_num(m[1] or m[2]) for m in _PREZZO.finditer(t)], quote[0] if len(quote) == 1 else 22
        if len(soldi) == 1 and quota in (4, 5, 10, 22) and not _PREZZI_NETTI.search(t):
            return [f"{_euro(soldi[0])} con l'IVA al {scritto(quota)}% dentro: senza IVA sono {_euro(soldi[0] / (1 + quota / 100))}, l'IVA è {_euro(soldi[0] - soldi[0] / (1 + quota / 100))}"]
    return []


# ------------------------------------------------------------------------------------------------ mutui, prestiti, risparmi
_CAPITALE = re.compile(rf"(?:€ ?{_N}|{_N} ?(?:€|euro\b|k\b))")
_ANNI = re.compile(r"(?<!\bho )(?<!\babbiamo )(?<!\bdopo )(?<!\bdopo i )(?<![\d.,])(\d{1,2}) ann[oi]\b(?! (?:fa|di eta|compiuti)\b)")
_MESI = re.compile(r"(?<![\d.,])(\d{1,3}) (?:mesi|rate|mensilita)\b")
_TASSO = re.compile(rf"{_N}%")
_MUTUO = re.compile(r"\b(?:mutuo|prestito|finanziament\w+|rat[ae] mensil\w+)\b")


def _rata(capitale: float, tasso: float, mesi: int) -> float:
    r = tasso / 1200
    return capitale / mesi if not r else capitale * r / (1 - (1 + r) ** -mesi)


def _capitale(s: str) -> float | None:
    soldi = [_num(m[1] or m[2]) * (1000 if m[0].endswith("k") else 1) for m in _CAPITALE.finditer(s)]
    if not soldi and _MUTUO.search(s):   # «un mutuo da 120000 a 25 anni»
        soldi = [_num(m[1]) for m in re.finditer(rf"\b(?:da|di) {_N}(?! ?(?:%|ann|mes|rat))", s)]
    grandi = [v for v in soldi if v >= 1000]
    return grandi[0] if len(grandi) == 1 else None


def _mesi_detti(s: str) -> int | None:
    anni, mesi = _ANNI.findall(s), _MESI.findall(s)
    return int(anni[0]) * 12 if len(anni) == 1 and not mesi else int(mesi[0]) if len(mesi) == 1 and not anni else None


def _tasso(s: str) -> float | None:
    quote = [_num(m[1]) for m in _TASSO.finditer(s)]
    return quote[0] if len(quote) == 1 and 0 <= quote[0] <= 30 else None


def _prestiti(t: str, prima: list[str]) -> list[str]:
    m = re.search(rf"\b(\d{{1,3}}) rate (?:mensili |fisse )?(?:da|di) (?:€ ?)?{_N}", t)
    if m and (c := _capitale(t[:m.start()] + t[m.end():])) and (rata := _num(m[2])) and int(m[1]) > 1:
        n, tutto = int(m[1]), int(m[1]) * rata
        if tutto < c:
            return []
        giu, su = 0.0, 200.0
        for _ in range(60):
            meta = (giu + su) / 2
            giu, su = (meta, su) if _rata(c, meta, n) < rata else (giu, meta)
        return [f"{n} rate da {_euro(rata)} sono {_euro(tutto)}: {_euro(tutto - c)} in più dei {_euro(c)} avuti" + (f", un tasso di circa il {scritto(giu, 1)}% l'anno senza contare le spese" if tutto > c else "")]
    parla = _MUTUO.search(t) or prima and _MUTUO.search(prima[0]) and re.search(r"\b(?:ann[oi]|mesi|rate|%|tasso)|%", t)
    if not parla or re.search(r"\b(?:estin\w+|surrog\w+|manc\w+|rest\w+|gia pagat\w+|variabile|dopo (?:i )?\d+ (?:anni|mesi|rate))\b", t):
        return []
    vecchi = [p for p in prima if _MUTUO.search(p)][:1] + prima
    c, mesi, tasso = _primo(_capitale, t, vecchi), _primo(_mesi_detti, t, vecchi), _primo(_tasso, t, vecchi)
    durate = [int(a) * 12 for a in dict.fromkeys(_ANNI.findall(t))]
    if not (c and tasso is not None):
        return []
    if not 1 < len(durate) <= 3:
        durate = [mesi] if mesi else []
        altra = _primo(_mesi_detti, "", vecchi)
        if durate and altra and altra != durate[0] and _mesi_detti(t):   # «e se lo faccio di 30 anni?»: accanto anche quello di prima, per confrontarli
            durate.append(altra)
    fatti = []
    for n in durate:
        if 2 <= n <= 480:
            r = _rata(c, tasso, n)
            fatti.append(f"{scritto(n / 12)} anni" * (n % 12 == 0) + f"{n} mesi" * (n % 12 != 0) + f": rata di circa {scritto(round(r))} € al mese, interessi in tutto circa {scritto(round((r * n - c) / 100) * 100 if c > 20000 else round(r * n - c))} €")
    return [f"{_euro(c).replace(',00', '')} al {scritto(tasso)}% fisso, {'; '.join(fatti)}"] if fatti else []


_SENZA_TASSE = re.compile(r"\b(?:senza|non) (?:cont\w+|consider\w+|calcol\w+|toglier\w*|mettere) (?:anche )?(?:le )?tasse\b|\btasse esclus\w+|\blord[oiae]\b")


def _mettendo_via(t: str, al_mese: float) -> list[str]:
    """«200 euro al mese per 5 anni al 2%, quanto avrò?»: ogni versamento rende solo da quando c'e'."""
    tasso, mesi = _tasso(t), _mesi_detti(t)
    if not (tasso and mesi and al_mese and 2 <= mesi <= 720) or len(_PREZZO.findall(t)) != 1:
        return []
    al_mese_rende = (1 + tasso / 100) ** (1 / 12) - 1
    versati, in_tutto = al_mese * mesi, al_mese * ((1 + al_mese_rende) ** mesi - 1) / al_mese_rende
    quanto = f"{scritto(mesi / 12)} ann{'o' if mesi == 12 else 'i'}" if mesi % 12 == 0 else f"{mesi} mesi"
    return [f"{_euro(al_mese)} al mese per {quanto}: messi da parte {_euro(versati)}; col {scritto(tasso)}% l'anno diventano circa {_euro(round(in_tutto))}, cioe' circa {_euro(round(in_tutto - versati))} di interessi prima delle tasse"]


def _risparmi(t: str) -> list[str]:
    if _MUTUO.search(t) or not (re.search(r"\b(?:invest\w+|rend\w*|interess\w+|conto deposito|btp|buon[oi] (?:fruttifer\w+|del tesoro|postal\w+)|vincol\w+|deposit\w+|librett\w+)\b", t)
                                or re.search(r"\b(?:l'anno|all'anno|annu\w+)\b", t) and re.search(r"\bnon l[iao]? ?tocc\w+|\bl[ia] lasci\w+|\bquanto (?:divent\w+|avro|avrei|mi ritrov\w+)\b", t) and not re.search(r"\binflazion\w+|\baffitt\w+|\bstipendi\w+|\baument\w+", t)):
        return []
    if (ogni := re.findall(rf"{_N} ?(?:€|euro) (?:al|ogni) mese\b", t)) or re.search(r"\b(?:al|ogni) mese\b", t):
        return _mettendo_via(t, _num(ogni[0])) if len(ogni) == 1 else []
    c, tasso, mesi = _capitale(t), _tasso(t), _mesi_detti(t)
    if not (c and tasso and mesi):
        return []
    anni = mesi / 12
    semplice, composto = c * tasso / 100 * anni, c * ((1 + tasso / 100) ** anni - 1)
    quota = 12.5 if re.search(r"\bbtp|\bbuon[oi]|\btitoli di stato", t) else 26
    riga = f"{_euro(c)} al {scritto(tasso)}% l'anno per {scritto(anni)} ann{'o' if anni == 1 else 'i'}: {_euro(semplice)} di interessi lordi se vengono pagati ogni anno"
    if _SENZA_TASSE.search(t) and anni > 1 and re.search(r"\b(?:lasci\w+|reinvest\w+|si somm\w+|compost\w+|anche gli interessi|non l[ia] tocc\w+)\b", t):
        return [f"{_euro(c)} al {scritto(tasso)}% l'anno per {scritto(anni)} anni, con gli interessi lasciati dentro e senza contare tasse e bollo: {_euro(c + composto)}, di cui {_euro(composto)} di interessi"]
    return [riga + (f", {_euro(composto)} se restano dentro e si sommano" if anni > 1 else "") + f"; le tasse sugli interessi sono il {scritto(quota)}%, quindi netti {_euro(semplice * (1 - quota / 100))}" + (f" o {_euro(composto * (1 - quota / 100))}" if anni > 1 else "")]


_AL_MESE = r"(?:al mese|ogni mese|mensil[ei]|per mese|tutti i mesi)"
_RENDE_AL_MESE = re.compile(rf"{_N} ?(?:%|per ?cento) ?(?:\w+ )?{_AL_MESE}\b|\b{_AL_MESE} (?:mi )?(?:guadagn\w+|rend\w+|fa|faccio|fanno|prend\w+) (?:circa )?(?:il |del )?{_N} ?(?:%|per ?cento)")
_SOLDI = re.compile(rf"(?:€ ?{_N}|{_N} ?(k|mila|€|euro)\b)", re.I)
_TOGLIE = re.compile(r"\b(?:ritir\w+|prelev\w+|prend\w+|tolg\w+|togli\w+|tir\w+ (?:fuori|via|su)|lev\w+|spend\w+|stipendio)\b")
_AGGIUNGE = re.compile(r"\b(?:aggiung\w+|mett\w+|vers\w+|deposit\w+|ricaric\w+)\b")
_ORDINALI = {"secondo": 2, "terzo": 3, "quarto": 4, "quinto": 5, "sesto": 6}


def _crescita(t: str) -> list[str] | None:
    """«3000 euro al 2% al mese: se ne ritiro 100 al mese o lascio tutto, dopo un anno?». L'AI diceva 2.540 e sono 2.463 (31/12/2026). None = non parla di un tanto per cento al mese."""
    quote = [_num(m[1] or m[2]) for m in _RENDE_AL_MESE.finditer(t)]
    if not quote or re.search(r"\b(?:prestit\w+|mutu\w+|rat[ae]|debit\w+|carta di credito|inflazion\w+|sconto|affitt\w+)\b", t):
        return None
    if len(quote) != 1 or not 0 < quote[0] <= 30:
        return []
    capitali, ogni, segno = [], [], -1
    for m in _SOLDI.finditer(t):
        v = _num(m[1] or m[2]) * (1000 if (m[3] or "").lower() in ("k", "mila") else 1)
        if re.match(rf"(?: euro| €)? {_AL_MESE}\b", t[m.end():]):
            prima = t[max(0, m.start() - 45):m.start()]
            if not (toglie := _TOGLIE.search(prima)) and not _AGGIUNGE.search(prima):
                return []
            ogni.append(v)
            segno = -1 if toglie else 1
        else:
            capitali.append(v)
    if len(capitali) != 1 or len(ogni) > 1 or capitali[0] < 50:
        return []
    c, q, mossa = capitali[0], quote[0] / 100, segno * ogni[0] if ogni else 0
    durate = [int(x) * 12 for lista in re.findall(r"\b((?:\d{1,2}(?:, ?| e | o ))*\d{1,2}) anni\b", t) for x in re.findall(r"\d+", lista)] + [int(x) for x in re.findall(r"\b(\d{1,3}) mesi\b", t)]
    if re.search(r"\bun anno\b", t):
        durate.append(12)
    durate = sorted({d for d in durate if 1 <= d <= 360})[:5] or [12]
    da = next((12 * (_ORDINALI[m[1]] - 1) for m in re.finditer(r"\bdal (\w+) anno\b", t) if m[1] in _ORDINALI), 0)

    def dopo(mesi: int, con: bool) -> float:
        v = c
        for i in range(mesi):
            v = v * (1 + q) + (mossa if con and i >= da else 0)
            if v <= 0:
                return 0.0
        return v

    def detto(mesi: int) -> str:
        return ("un anno" if mesi == 12 else f"{mesi // 12} anni") if mesi % 12 == 0 else f"{mesi} mesi"
    note = [f"{_euro(c)} al {scritto(quote[0])}% al mese lasciando dentro tutto: " + "; ".join(f"dopo {detto(d)} {_euro(dopo(d, False))}" for d in durate)]
    if mossa:
        verbo = "togliendo" if mossa < 0 else "aggiungendo"
        note.append(f"{verbo} {_euro(abs(mossa))} al mese" + (f" dall'inizio dell'anno {da // 12 + 1}" if da else "") + ": " + "; ".join(
            f"dopo {detto(d)} restano {_euro(dopo(d, True))}" + (f", e ne ha presi {_euro(abs(mossa) * max(0, d - da))}" if mossa < 0 and d > da and dopo(d, True) else "") for d in durate))
        if mossa < 0:
            note.append(f"il primo mese il guadagno e' {_euro(c * q)}: togliendo di piu' il capitale scende, togliendo di meno cresce")
    note.append(f"il {scritto(quote[0])}% al mese sono il {scritto(((1 + q) ** 12 - 1) * 100, 1)}% l'anno, tasse escluse: un guadagno cosi' tutti i mesi non lo garantisce nessuno, e va detto in una frase")
    return note


def _tfr(t: str) -> list[str]:
    if not re.search(r"\b(?:tfr|liquidazione|trattamento di fine rapporto)\b", t) or not re.search(r"\blord\w+|\bral\b|\bstipendio\b|\bprendo\b|\bguadagn\w+", t) or re.search(r"\banticip\w+|\btass\w+|\bnett[oi]\b", t):
        return []
    soldi = [_num(m[1]) for m in re.finditer(rf"{_N}(?! ?(?:ann|mes|%))", t) if _num(m[1]) >= 800]
    if len(soldi) != 1:
        return []
    al_mese = bool(re.search(r"\bal mese\b|\bmensil\w+", t)) or soldi[0] < 6000
    if al_mese and not re.search(r"\bal mese\b|\bmensil\w+|\bstipendio\b", t):
        return []
    anno = soldi[0] * 13 if al_mese else soldi[0]
    lordo, inps = anno / 13.5, anno * 0.005
    riga = f"TFR di un anno con {_euro(anno)} lordi{' (13 mensilità)' if al_mese else ''}: {scritto(anno)} diviso 13,5 = {_euro(lordo)}, meno lo 0,50% per l'INPS ({_euro(inps)}) = circa {_euro(round(lordo - inps))}"
    anni = _ANNI.findall(t)
    return [riga + (f"; per {anni[0]} anni circa {scritto(round((lordo - inps) * int(anni[0]) / 100) * 100)} €, più le rivalutazioni di ogni anno (tutto lordo)" if len(anni) == 1 and int(anni[0]) > 1 else " lordi")]


# ------------------------------------------------------------------------------------------------ scuola: voti, equazioni
_VOTO = r"(?<![\d.,/])(10|[1-9])(?:([.,]\d{1,2})|( e mezzo|\+|-| meno))?(?![\d/%]|[.,]\d)"


def _voti(t: str) -> list[str]:
    if m := re.search(rf"\bmedia (?:aritmetica )?(?:tra|fra|dei numeri|di) ({_N}(?:(?:,? e |, ?){_N}){{1,14}})", t):   # «la media tra 12, 15 e 21»
        numeri = [_num(x) for x in re.findall(_N, m[1])]
        return [f"la media di {', '.join(scritto(v) for v in numeri)} è {scritto(sum(numeri))} diviso {len(numeri)} = {scritto(sum(numeri) / len(numeri))}"]
    if not re.search(r"\b(?:vot[oi]|pres[oi]|prend\w+|verific\w+|interrogazion\w+|compit\w+|pagella|quadrimestre|scuola|che media (?:ho|viene|mi viene|faccio|esce))\b", t) \
            or not re.search(r"\bmedia\b|\bche voto (?:devo|dovrei|mi serve|serve)\b", t) or re.search(r"\b(?:km|kg|euro|ore|cfu|crediti|velocita|eta|anni|gradi|mg)\b|€", t):
        return []
    obiettivo = None
    if m := re.search(rf"\b(?:per (?:avere|arrivare|portar\w+|ottenere|prendere)|arrivare|alzar\w+|portar\w+) (?:\w+ ){{0,4}}?(?:il |al |a |(?:la |una )?media (?:del |dell ?'? ?|al |all ?'? ?|a |di )|di )?{_VOTO}", t):
        obiettivo = float(m[1]) + (float("0" + m[2].replace(",", ".")) if m[2] else 0.5 if (m[3] or "").endswith("mezzo") else 0)
        t = t[:m.start()] + t[m.end():]
    if m := re.search(rf"\bmedia (?:del |di |dell')?{_VOTO}.{{0,30}}?\b(\d{{1,2}}) (?:voti|verifiche|interrogazioni|compiti)\b", t):
        media, n = float(m[1]) + (float("0" + m[2].replace(",", ".")) if m[2] else 0.5 if (m[3] or "").endswith("mezzo") else 0), int(m[4])
        if obiettivo and 0 < n < 40:
            serve = obiettivo * (n + 1) - media * n
            return [f"con una media di {scritto(media)} in {n} voti, per arrivare a {scritto(obiettivo)} col prossimo serve {scritto(serve)}" + (": in un voto solo non si può, ne servono di più" if serve > 10 else "")]
        return []
    m = re.search(rf"{_VOTO}(?:(?:,? e |, ?| ){_VOTO}){{1,14}}", t)
    if not m:
        return []
    voti = [float(v[0]) + (float("0" + v[1].replace(",", ".")) if v[1] else 0.5 if v[2].endswith("mezzo") else 0.25 if v[2] == "+" else -0.25 if v[2] else 0) for v in re.findall(_VOTO, m[0])]
    if len(voti) < 2:
        return []
    somma, n = sum(voti), len(voti)
    riga = f"la media di {', '.join(scritto(v) for v in voti)} è {scritto(somma)} diviso {n} = {scritto(somma / n)}"
    if obiettivo:
        serve = obiettivo * (n + 1) - somma
        riga += f"; per arrivare a {scritto(obiettivo)} col prossimo voto serve {scritto(serve)}" + (" (in un voto solo non si può)" if serve > 10 else " (basta qualsiasi voto)" if serve < 1 else "")
    return [riga]


_EQUAZIONE = re.compile(r"(?<![\w.,])([-+(]?[\dxy(][\dxy²³^*+\-/(). ,·]{0,60}=[\dxy²³^*+\-/(). ,·]{1,60})")


def _come_espressione(s: str) -> str:
    s = s.replace("²", "^2").replace("³", "^3").replace("·", "*").replace(" ", "").rstrip(".,").replace(",", ".").replace("^", "**")
    s = re.sub(r"(?<=[\d)xy])(?=[xy(])", "*", s)
    return re.sub(r"(?<=[xy)])(?=\d)", "*", s)


def _valore(nodo, x: Fraction, y: Fraction) -> Fraction:
    if isinstance(nodo, ast.Expression):
        return _valore(nodo.body, x, y)
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
        return Fraction(str(nodo.value))
    if isinstance(nodo, ast.Name) and nodo.id in "xy":
        return x if nodo.id == "x" else y
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, (ast.USub, ast.UAdd)):
        v = _valore(nodo.operand, x, y)
        return -v if isinstance(nodo.op, ast.USub) else v
    if isinstance(nodo, ast.BinOp):
        a, b = _valore(nodo.left, x, y), _valore(nodo.right, x, y)
        if isinstance(nodo.op, ast.Add):
            return a + b
        if isinstance(nodo.op, ast.Sub):
            return a - b
        if isinstance(nodo.op, ast.Mult):
            return a * b
        if isinstance(nodo.op, ast.Div) and b:
            return a / b
        if isinstance(nodo.op, ast.Pow) and b.denominator == 1 and 0 <= b <= 4:
            return a ** int(b)
    raise ValueError   # non e' un'equazione di quelle semplici: chi chiama non fa il conto


def _f(v: Fraction) -> str:
    if v.denominator == 1:
        return str(v.numerator).replace("-", "−")
    d = v.denominator
    while d % 2 == 0:
        d //= 2
    while d % 5 == 0:
        d //= 5
    return f"{v.numerator}/{v.denominator}".replace("-", "−") + f" ({'' if d == 1 else 'circa '}{scritto(float(v))})".replace("-", "−")


def _equazioni(testo: str) -> list[str]:
    t = testo.lower().replace("−", "-").replace("–", "-")
    t = re.sub(r"\b([xy]) ?(?:al quadrato|alla seconda|quadro|quadrato)\b", r"\1^2", t)   # senza, «x al quadrato - 5x + 6 = 0» diventava 5x + 6 = 0
    if m := re.search(r"(?:-?\d+(?:,\d+)?|x) ?: ?(?:-?\d+(?:,\d+)?|x) ?= ?(?:-?\d+(?:,\d+)?|x) ?: ?(?:-?\d+(?:,\d+)?|x)(?![\w,])", t):   # «3 : 5 = x : 20» diventava 5 = x
        detto = compiti_svelti.proporzione(m[0])
        return [detto.replace("**", "").replace("\n", ". ").rstrip(".")] if detto else []
    if re.search(r"\b(?:al cubo|alla terza|alla quarta|sotto radice|radice)\b", t):
        return []
    trovate = []
    for m in _EQUAZIONE.finditer(t):
        pezzo = re.sub(r"(?:[+*/.,(\- ]+)$", "", m[1])
        if re.search(r"[xy][23](?=[ +\-=)]|$)", pezzo) and (re.search(r"[xy](?![23]\b)(?:[ +\-=)]|$)", pezzo) or re.search(r"= ?0$", pezzo)):   # «x2-5x+6=0»: x alla seconda
            pezzo = re.sub(r"([xy])([23])(?=[ +\-=)]|$)", r"\1^\2", pezzo)
        if not re.search(r"[xy]", pezzo) or pezzo.count("=") != 1 or re.search(r"\d ?x ?\d", pezzo) or re.fullmatch(r" ?[xy] ?= ?-?[\d., ]+", pezzo):   # «5 x 8 = 40» e' una moltiplicazione
            continue
        sinistra, destra = pezzo.split("=")
        try:
            trovate.append((ast.parse(_come_espressione(sinistra), mode="eval"), ast.parse(_come_espressione(destra), mode="eval"), pezzo.strip()))
        except (SyntaxError, ValueError):
            return []
    if not 1 <= len(trovate) <= 2:
        return []

    def diff(i, x, y=0):
        return _valore(trovate[i][0], Fraction(x), Fraction(y)) - _valore(trovate[i][1], Fraction(x), Fraction(y))
    try:
        if len(trovate) == 2:   # due equazioni con x e y, di primo grado
            righe = []
            for i in (0, 1):
                k = diff(i, 0, 0)
                a, b = diff(i, 1, 0) - k, diff(i, 0, 1) - k
                if diff(i, 2, 3) != 2 * a + 3 * b + k or diff(i, -5, 7) != -5 * a + 7 * b + k:
                    return []
                righe.append((a, b, -k))
            (a, b, c), (d, e, f) = righe
            det = a * e - b * d
            if not det:
                return ["il sistema non ha una soluzione sola: " + ("ne ha infinite" if a * f == c * d and b * f == c * e else "è impossibile")]
            return [f"il sistema ha x = {_f((c * e - b * f) / det)} e y = {_f((a * f - c * d) / det)}"]
        if "y" in trovate[0][2]:
            return []
        c = diff(0, 0)
        piu, meno = diff(0, 1), diff(0, -1)
        a, b = (piu + meno) / 2 - c, (piu - meno) / 2
        if any(diff(0, x) != a * x * x + b * x + c for x in (2, 3, -7)):
            return []   # di terzo grado, o con la x sotto una frazione
    except (ValueError, ZeroDivisionError, OverflowError, TypeError, RecursionError):
        return []
    if not a:
        if not b:
            return [f"{trovate[0][2]}: " + ("è vera per ogni x (indeterminata)" if not c else "è impossibile, non ha soluzioni")]
        return [f"{trovate[0][2]}: la soluzione è x = {_f(-c / b)}"]
    delta = b * b - 4 * a * c
    davanti = f"{trovate[0][2]}: a = {_f(a)}, b = {_f(b)}, c = {_f(c)}; delta = {_f(b * b)} − 4 · {_f(a) if a > 0 else f'({_f(a)})'} · {_f(c) if c >= 0 else f'({_f(c)})'} = {_f(delta)}"
    if delta < 0:
        return [davanti + ", negativo: nessuna soluzione reale"]
    r = Fraction(math.isqrt(delta.numerator), math.isqrt(delta.denominator))
    if r * r == delta:
        x1, x2 = (-b - r) / (2 * a), (-b + r) / (2 * a)
        return [davanti + (f", una soluzione doppia: x = {_f(x1)}" if not delta else f" = {_f(r).split(' (')[0]}², quindi la radice è {_f(r)}; soluzioni x = {_f(min(x1, x2))} e x = {_f(max(x1, x2))}")]
    s = math.sqrt(delta)
    x1, x2 = sorted(((-float(b) - s) / (2 * float(a)), (-float(b) + s) / (2 * float(a))))
    return [davanti + f", la radice non è intera (circa {scritto(s)}); soluzioni circa x = {scritto(x1)} e x = {scritto(x2)}".replace("-", "−")]


# ------------------------------------------------------------------------------------------------ che giorno e'
_GIORNI = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
_BEI_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_POSTO = (r"(oggi|ieri|domani|dopodomani|l'altro ?ieri|avantieri|ieri l'altro|(?:tra|fra) (?:\d{1,4}|un[ao]?) (?:giorn[oi]|settiman[ae])|(?:\d{1,4}|un[ao]?) (?:giorn[oi]|settiman[ae]) fa|(?:\d{1,4}|un[ao]?) (?:giorn[oi]|settiman[ae]) dopo)")
_SE_ERA = re.compile(rf"\bse {_POSTO} (?:e|era|fosse|sara|sarebbe|e stato|fu) (?:di )?({'|'.join(_GIORNI)})\b")
_CHE_GIORNO = re.compile(rf"\bche giorno (?:e|era|sara|sarebbe|della settimana (?:e|era|sara|sarebbe)|cade|viene|capita) {_POSTO}|\b{_POSTO} (?:che giorno|cosa) (?:e|era|sara|sarebbe|cade|viene|capita)|\b{_POSTO},? che giorno\b")


def _spostato(detto: str) -> int:
    fissi = {"oggi": 0, "ieri": -1, "domani": 1, "dopodomani": 2}
    if detto in fissi:
        return fissi[detto]
    if not (m := re.search(r"(\d+|\bun[ao]?\b)", detto)):
        return -2
    n = (int(m[1]) if m[1].isdigit() else 1) * (7 if "settiman" in detto else 1)
    return -n if detto.endswith("fa") else n


def _indovinello(t: str) -> list[str]:
    """«Se tre giorni fa era martedi' che giorno sara' dopodomani?»: e' un gioco, il calendario vero non c'entra."""
    if not (m := _SE_ERA.search(t)):
        return []
    dopo = _CHE_GIORNO.search(t[:m.start()] + " | " + t[m.end():])
    if not dopo:
        return []
    chiede = next(g for g in dopo.groups() if g)
    oggi = (_GIORNI.index(m[2]) - _spostato(m[1])) % 7
    if m[1] == "oggi":
        return [f"se oggi è {_BEI_GIORNI[oggi]}, {chiede} {'era' if _spostato(chiede) < 0 else 'è'} {_BEI_GIORNI[(oggi + _spostato(chiede)) % 7]}"]
    return [f"se {m[1]} {'era' if _spostato(m[1]) < 0 else 'è'} {_BEI_GIORNI[_GIORNI.index(m[2])]}, oggi è {_BEI_GIORNI[oggi]} e {chiede} {'era' if _spostato(chiede) < 0 else 'è'} {_BEI_GIORNI[(oggi + _spostato(chiede)) % 7]}"]


# ------------------------------------------------------------------------------------------------ altre misure
_CAMBI = (   # (parola, altra parola, quanto vale una nell'altra, come si scrive)
    (r"migli[ao]", r"(?:km|chilometr\w+)", 1.609344, "miglia", "km"), (r"(?:pollic[ei]|inch\w*)", r"(?:cm|centimetr\w+)", 2.54, "pollici", "cm"), (r"(?:libbr[ae]|pounds?|lbs?)", r"(?:kg|chil[oi])", 0.45359237, "libbre", "kg"),
    (r"(?:piedi|piede|feet|ft)", r"(?:m|metr[oi])", 0.3048, "piedi", "metri"), (r"(?:onc[ei]|once|oz)", r"(?:g|gr|grammi)", 28.349523, "once", "grammi"), (r"gallon[ei]", r"(?:l|litr[oi])", 3.785412, "galloni americani", "litri"),
    (r"(?:nodi|nodo)", r"(?:km/h|km|chilometri)", 1.852, "nodi", "km/h"), (r"ettar[oi]", r"(?:mq|m2|metri quadr\w+)", 10000, "ettari", "metri quadrati"))


def _misure(t: str) -> list[str]:
    note = []
    for da, a, vale, nome, altro in _CAMBI:
        for x, y, per, n1, n2 in ((da, a, vale, nome, altro), (a, da, 1 / vale, altro, nome)):
            m = re.search(rf"{_N} ?{x}\b[^\d?!]{{0,40}}\b(?:in|quant[ie]|a quant[ie]|sono) (?:\w+ ){{0,2}}?{y}\b|\b(?:quant[ie]|in) {y}\b[^\d?!]{{0,30}}{_N} ?{x}\b", t)
            if m and not note:
                v = _num(m[1] or m[2])
                note.append(f"{scritto(v)} {n1} sono {scritto(v * per)} {n2}")
    gradi = r"(?:gradi )?(?:°|gradi)? ?"
    if m := re.search(rf"(?<![\d.,])(-?\d{{1,4}}(?:[.,]\d)?) ?{gradi}(?:f|fahrenheit)\b", t):
        v = float(m[1].replace(",", "."))
        note.append(f"{scritto(v)} °F sono {scritto((v - 32) * 5 / 9, 1)} °C")
    elif (m := re.search(rf"\b(?:da |dai )?(?:gradi )?fahrenheit (?:(?:a|in) (?:gradi )?(?:celsius|centigradi):? )?(-?\d{{1,4}}(?:[.,]\d)?)(?![\d.,])", t)) and re.search(r"(?:a|in) (?:gradi )?(?:celsius|centigradi)\b", t):   # «da fahrenheit 98.6 a celsius»
        v = _num(m[1])
        note.append(f"{scritto(v)} °F sono {scritto((v - 32) * 5 / 9, 1)} °C")
    elif "fahrenheit" in t and (m := re.search(rf"(?<![\d.,])(-?\d{{1,4}}(?:[.,]\d)?) ?{gradi}(?:c|centigradi|celsius)?\b", t)):
        v = float(m[1].replace(",", "."))
        note.append(f"{scritto(v)} °C sono {scritto(v * 9 / 5 + 32, 1)} °F")
    return note


def _superfici(t: str) -> list[str]:
    tre = re.search(rf"{_N} ?(?:cm|m|metri)? ?(?:x|per) ?{_N} ?(?:cm|m|metri)? ?(?:x|per) ?{_N}(?! ?(?:mq|m2|m²|metri quadr)) ?(cm|m\b|metri)?", t)
    if tre and re.search(r"\blitr[oi]\b|\bvolume\b|\bmetri cub\w+|\bmc\b|\bcapien\w+|\bquanta acqua\b", t):
        a, b, c = (_num(tre[i]) for i in (1, 2, 3))
        litri = a * b * c / 1000 if (tre[4] or "") == "cm" or min(a, b, c) > 9 else a * b * c * 1000
        return [f"{scritto(a)} × {scritto(b)} × {scritto(c)} {'cm' if litri == a * b * c / 1000 else 'metri'} = {scritto(litri)} litri, cioè {scritto(litri / 1000, 3)} metri cubi"]
    if tre:
        return []
    due = re.search(rf"{_N} ?(cm|m|metri)? ?(?:x|per) ?{_N} ?(cm|m|metri)?\b", t)
    if not due:
        return []
    a, b, u = _num(due[1]), _num(due[3]), (due[4] or due[2] or "")
    mq = re.search(rf"{_N} ?(?:mq|m2|m²|metri quadr\w+)", t)
    if re.search(r"\b(?:piastrell\w+|mattonell\w+|listell\w+|pannell\w+)\b", t) and mq and (u == "cm" or min(a, b) >= 5):
        una = a * b / 10000
        n = math.ceil(_num(mq[1]) / una - 1e-9)
        return [f"una piastrella {scritto(a)}×{scritto(b)} cm è {scritto(una, 4)} metri quadrati: per {scritto(_num(mq[1]))} mq ne servono {scritto(n)}, col 10% in più per tagli e rotture {scritto(math.ceil(n * 1.1 - 1e-9))}"]
    if re.search(r"\b(?:quanti (?:metri quadr\w+|mq|m2)|superficie|area|quant\w+ (?:e|sono) grand\w+)\b", t) and not mq:
        area = a * b / (10000 if u == "cm" else 1)
        return [f"{scritto(a)} × {scritto(b)} {'cm' if u == 'cm' else 'metri'} = {scritto(area)} metri quadrati"]
    return []


def _rete(t: str) -> list[str]:
    """100 mega di linea sono 12,5 megabyte al secondo: 12 sul computer non sono pochi."""
    linea = (re.search(rf"\b(?:fibra|adsl|fttc|ftth|linea|connessione|internet|contratto|abbonamento|rete)\b[^\d?!]{{0,25}}(?:a |da |di )?{_N} ?(giga(?:bit)?|gbps|mega(?:bit)?|mbps|mb/?s?|mbit)\b", t)
             or re.search(rf"{_N} ?(gbps|gigabit|mbps|megabit|mbit)\b", t) or re.search(rf"{_N} ?(mega|giga) (?:di |in )?(?:fibra|adsl|download|scaricamento|linea)\b", t))
    if not linea:
        return []
    mega = _num(linea[1]) * (1000 if linea[2].startswith("g") else 1)
    if not 1 <= mega <= 25000:
        return []
    note = [f"una linea da {scritto(mega)} megabit al secondo scarica al massimo {scritto(mega / 8)} megabyte al secondo (8 bit fanno un byte): è il numero che si vede quando si scarica un file"]
    resto = t[:linea.start()] + " " + t[linea.end():]
    if file := re.search(rf"{_N} ?(gb|giga(?:byte)?|gigabyte)\b", resto):
        secondi = _num(file[1]) * 8000 / mega
        note.append(f"{scritto(_num(file[1]))} GB a {scritto(mega)} mega: almeno {_ore(secondi / 3600) if secondi >= 60 else scritto(secondi, 0) + ' secondi'}, di solito un po' di più")
    elif visti := re.search(rf"\b(?:scaric\w+|download|segna|vedo|arriv\w+|va|vanno|steam)\b[^\d?!]{{0,40}}{_N} ?(?:mega(?:byte)?|mb/?s?)\b", resto):
        v = _num(visti[1])
        if 0.7 * mega / 8 <= v <= 1.1 * mega / 8:
            note.append(f"quindi {scritto(v)} megabyte al secondo su una linea da {scritto(mega)} mega è la velocità giusta: la linea va come deve")
    return note


def _corpo_e_cucina(t: str, prima: list[str]) -> list[str]:
    note = []
    if re.search(r"\b(?:bmi|indice di massa|massa corporea|peso forma|sovrappeso|sottopeso|normopeso|peso (?:e )?(?:giusto|ideale))\b", t):
        kg = re.search(rf"\bpes\w+ (?:circa )?{_N}|{_N} ?(?:kg|chili)\b", t)
        alto = re.search(r"\balt(?:[oa]|ezza)(?: e| di|:)? (?:circa )?(?:(1|2)(?:[.,]| e | metro e |m)(\d{1,2})|(1\d\d|2[0-2]\d)(?: ?cm)?)\b|\b(1|2)[.,](\d{2}) ?(?:m|metri|di altezza)?\b|\b(1\d\d) ?cm\b", t)
        if kg and alto:
            h = float(f"{alto[1]}.{alto[2]}") if alto[1] else float(f"{alto[4]}.{alto[5]}") if alto[4] else float(alto[3] or alto[6]) / 100
            peso = _num(kg[1] or kg[2])
            if 1.3 <= h <= 2.2 and 30 <= peso <= 250:
                v = peso / h / h
                nome = "sottopeso (sotto 18,5)" if v < 18.5 else "peso normale (tra 18,5 e 24,9)" if v < 25 else "sovrappeso (tra 25 e 29,9)" if v < 30 else "obesità (da 30 in su)"
                note.append(f"indice di massa corporea: {scritto(peso)} kg diviso {scritto(h)} al quadrato = {scritto(v, 1)}, {nome}; con questa altezza il peso normale va da {scritto(18.5 * h * h, 0)} a {scritto(24.9 * h * h, 0)} kg. Vale per gli adulti, non in gravidanza, e non distingue i muscoli dal grasso")
    da = re.search(r"\b(?:ricett\w+|dosi|ingredienti|porzion\w+|tort\w+|dolce)\b[^\d?!]{0,30}\b(?:per|da) (\d{1,2})\b", t)
    a = re.search(r"\b(?:siamo|saremo|siete|sono|saranno|invitati|farl[ao] per|la faccio per|faccio per|la voglio per|la vorrei per|mi serve per|adattal\w+ (?:per|a)|portal\w+ a)(?: in)? (\d{1,2})\b", t)
    if not (da and a) and (due := re.findall(r"(?<![\d.,])(\d{1,2}) (?:persone|porzioni|adulti|invitati)\b", t)) and len(due) == 1 and re.search(r"\bper (\d{1,2})(?= ?(?:quant\w+|$|[?!.,]))", t):   # «se per 4 persone servono 500 g, per 7 quanta ne serve?»
        da, a = re.search(r"(?<![\d.,])(\d{1,2}) (?:persone|porzioni|adulti|invitati)\b", t), re.search(r"\bper (\d{1,2})(?= ?(?:quant\w+|$|[?!.,]))", t)
    if da and a and (x := int(da[1])) and (y := int(a[1])) and x != y:
        f = y / x
        cose = [q for q in _quantita(t) if q.tipo in ("peso", "volume")]
        uova = {int(n) for n in re.findall(r"(?<![\d.,])(\d{1,2}) (?:uov[ao]|tuorli|albumi)\b", " ".join([t, *prima]))}
        if len(uova) == 1 and (u := uova.pop()) and re.search(r"\buov[ao]\b|\btuorli\b|\balbumi\b", t):
            note.append(f"da {x} a {y} persone: {u} uova × {scritto(f)} = " + (f"{y * u // x}" if y * u % x == 0 else f"{scritto(u * f)}, cioè {max(1, round(u * f))}"))
        note.append(f"da {x} a {y} persone si moltiplica tutto per {scritto(f)}" + ("".join(f"; {q.detto} diventano {scritto(q.quanto * f, 0)} {'g' if q.tipo == 'peso' else 'ml'}" for q in cose[:6])))
    return note


def _insieme(t: str) -> list[str]:
    """«In 3 ci mettono 8 ore, in 4 quanto?»: piu' sono, meno ci mettono."""
    m = re.search(r"\b(?:in|se) (\d{1,3})(?: (?:operai|persone|muratori|imbianchini|amici|colleghi))?\b[^.?!\d]{0,60}\b(?:in|ci mettono|ci mettiamo|impiegano|impieghiamo|ci vogliono) (\d{1,3}) (ore|giorni|minuti)\b[^.?!\d]{0,30}\b(?:in|se (?:siamo|sono|fossero|fossimo)(?: in)?) (\d{1,3})\b(?! (?:ore|giorni|minuti))", t)
    if not m or not re.search(r"\bquant\w+", t) or not int(m[4]):
        return []
    tempo = int(m[1]) * int(m[2]) / int(m[4])
    return [f"{m[1]} per {m[2]} {m[3]} fanno {int(m[1]) * int(m[2])} {m[3]} di lavoro: in {m[4]} ci mettono {_ore(tempo) if m[3] == 'ore' else f'{scritto(tempo)} {m[3]}'}"]


_SIAMO = re.compile(r"\b(?:siamo|eravamo|saremo|siamo stati|siamo andati|cena|pranzo|pizza|tavolo) (?:tutti )?(?:in |per )?(\d{1,2})\b(?! ?(?:euro|€|ore\b|giorni|anni|%|mesi|minuti|[.,]\d))|\b(?:in|tra|fra) (\d{1,2}) (?:persone|amici|amiche|colleghi)\b")
_SOLO_QUELLO = re.compile(rf"\b(?:(?P<io>(?:io )?(?:ho|avevo))|(?P<chi>[a-z]{{3,}}) (?:ha|aveva)) (?:preso|mangiato|bevuto|ordinato|consumato|speso) (?:solo|soltanto|solamente|appena|giusto)\b[^\d?!.;]{{0,60}}?(?:€ ?)?{_N} ?(?:€|euro)")


def _uno_ha_preso_poco(t: str, scritta: str) -> list[str]:
    """«In 4 a cena, 126 euro, ma Marco ha preso solo un antipasto da 12»: lui paga il suo, il resto si divide tra gli altri (24/12/2026: «non si puo' calcolare»)."""
    quanti, lui = _SIAMO.search(t), _SOLO_QUELLO.search(t)
    soldi = [_num(m[1] or m[2]) for m in _PREZZO.finditer(t)]
    if not (quanti and lui and len(soldi) == 2 and re.search(r"\bquant\w+|\bcome (?:ci )?(?:dividiamo|si divide)|\bdivid\w+", t)) or len(_SOLO_QUELLO.findall(t)) > 1:
        return []
    n, suo = int(quanti[1] or quanti[2]), _num(lui[lui.lastindex])
    totale = max(soldi)
    if not (3 <= n <= 30 and suo in soldi and 0 < suo < totale / 2):
        return []
    nome = next((p for p in re.findall(r"[^\W\d_]+", scritta) if _liscia(p) == lui["chi"]), "") if lui["chi"] else ""
    chi = "tu paghi i tuoi" if lui["io"] else f"{nome[:1].upper()}{nome[1:]} paga i suoi"
    return [f"{chi} {_euro(suo)}; restano {_euro(totale - suo)}, che diviso gli altri {n - 1} fanno {_euro((totale - suo) / (n - 1))} a testa"]


def _corrente(t: str) -> list[str]:
    w = re.search(rf"{_N} ?(kw|kilowatt|w|watt)\b(?! ?h)", t)
    ore = re.search(rf"{_N} ?(?:ore|h)\b(?: (?:al|ogni) giorno)?|(?P<una>\bun'ora) (?:al|ogni) giorno", t)
    if not (w and ore and re.search(r"\b(?:consum\w+|cost\w+|spend\w+|bolletta|corrente|kwh)\b", t)):
        return []
    kw = _num(w[1]) / (1 if w[2].startswith("k") else 1000)
    h = 1 if ore["una"] else _num(ore[1])
    giorni = re.search(r"(?<![\d.,])(\d{1,3}) giorni\b", t)
    n, detto = (int(giorni[1]), f"in {giorni[1]} giorni") if giorni else (30, "in un mese") if re.search(r"\bmes[ei]\b|\bmensil\w+", t) else (1, "al giorno")
    if kw > 30 or not 0 < h <= 24:
        return []
    kwh = kw * h * n
    riga = f"{scritto(kw, 3)} kW per {scritto(h)} or{'a' if h == 1 else 'e'}{' al giorno' if n > 1 else ''} fanno al massimo {scritto(kwh)} kWh {detto}"
    if p := re.search(rf"{_N} ?(€|euro|cent\w*)? ?(?:al|a|per|/|il) ?(?:kwh|kilowattora)\b", t):
        prezzo = _num(p[1]) / (100 if (p[2] or "").startswith("cent") else 1)
        return [f"{riga}, a {scritto(prezzo, 3)} € al kWh = {_euro(kwh * prezzo)}"]
    return [riga + ": per sapere quanto costa si moltiplica per il prezzo al kWh della bolletta"]


_AL_GIORNO = re.compile(rf"(?:{_N}|\b(un|una|uno)) (?:[a-z']+ ){{1,3}}?(?:al|ogni) giorno\b")


def _un_po_alla_volta(t: str) -> list[str]:
    """«Un pacchetto al giorno a 6 euro, quanto in un anno?», «150 euro al mese, in quanto arrivo a 5.000?», «1.400 al mese per 40 ore»."""
    if _MUTUO.search(t) or not re.search(r"\bquant\w+", t):
        return []
    soldi = [_num(m[1] or m[2]) for m in _PREZZO.finditer(t)]
    al_giorno = _AL_GIORNO.search(t)
    if al_giorno and re.search(r"\b(?:g|gr|grammi|kg|chil[io]|ml|cl|litr[io]|km)\b", al_giorno[0]) or re.search(r"\bgiorni (?:al|a|ogni) (?:mese|settimana)\b", t):   # 300 grammi non sono 300 pezzi
        return []
    if al_giorno and len(soldi) == 1 and re.search(r"\b(?:spend\w+|cost\w+|risparmi\w+)\b", t) and re.search(r"\bann[oi]\b|\bmes[ei]\b", t) and not re.search(r"\bkwh?\b|\bwatt\b|\bore\b", t):
        al_di = (_num(al_giorno[1]) if al_giorno[1] else 1) * soldi[0]
        if al_giorno[1] and re.search(r"\beuro al giorno\b|€ al giorno", t):
            al_di = soldi[0]
        if confezione := re.search(r"\b(?:pacchett\w+|confezion\w+|scatol\w+|pacc\w+|stecc\w+|barattol\w+|flacon\w+) (?:da|di|con) (\d{1,4})\b(?! ?(?:€|euro|[.,]\d))", t):   # 10 sigarette, 6 euro il pacchetto da 20
            if not al_giorno[1] or not int(confezione[1]):
                return []
            al_di /= int(confezione[1])
        return [f"{_euro(al_di)} al giorno sono circa {_euro(al_di * 30)} al mese e {_euro(al_di * 365)} all'anno"]
    al_mese = [_num(m[1] or m[2]) for m in re.finditer(rf"(?:€ ?{_N}|{_N} ?(?:€|euro)?) (?:al|ogni) mese\b", t)]
    if len(al_mese) != 1 or not al_mese[0]:
        return []
    if (m := re.search(rf"{_N} ore (?:a|alla|la|per|ogni) settiman\w+", t)) and re.search(r"\ball'ora\b|\bl'ora\b|\borari[ao]\b", t) and 1 <= _num(m[1]) <= 60:
        ore = _num(m[1]) * 52 / 12
        return [f"{_euro(al_mese[0])} al mese per {scritto(_num(m[1]))} ore a settimana (circa {scritto(ore, 0)} ore al mese) = circa {_euro(al_mese[0] / ore)} l'ora"]
    altri = [v for v in soldi if v != al_mese[0]]
    if re.search(r"\b(?:risparmi\w+|da parte|metto|mettendo|mettessi|arriv\w+|accumul\w+)\b", t):
        if len(altri) == 1 and altri[0] > al_mese[0] and re.search(r"\b(?:in quanto|quanto (?:tempo|ci metto|ci mettiamo)|quanti mesi|quando)\b", t):
            n = math.ceil(altri[0] / al_mese[0] - 1e-9)
            anni, mesi = divmod(n, 12)
            detto = " e ".join(x for x in (f"{anni} ann{'o' if anni == 1 else 'i'}" if anni else "", f"{mesi} mes{'e' if mesi == 1 else 'i'}" if mesi else "") if x)
            return [f"per arrivare a {_euro(altri[0])} con {_euro(al_mese[0])} al mese servono {n} mesi" + (f", cioè {detto}" if n > 12 else "")]
        n = _mesi_detti(t)
        if not altri and n:
            return _mettendo_via(t, al_mese[0]) if _tasso(t) else [f"{_euro(al_mese[0])} al mese per {n} mesi sono {_euro(al_mese[0] * n)}, senza interessi"]
    return []


def _pittura(t: str) -> list[str]:
    """Le pareti di una stanza 4x5 alta 2,70: per la vernice o la carta da parati."""
    m = re.search(rf"{_N} ?(?:m|metri)? ?(?:x|per) ?{_N}(?! ?(?:x|per|cm))[^\d?!]{{0,40}}\b(?:alt[aoei]|altezza|soffitt\w+)[^\d?!]{{0,15}}{_N}", t)
    if not m or not re.search(r"\b(?:pittur\w+|vernic\w+|imbianc\w+|tinteggi\w+|carta da parati|pareti|dipinger\w+)\b", t):
        return []
    a, b, h = _num(m[1]), _num(m[2]), _num(m[3])
    if not (1 <= a <= 30 and 1 <= b <= 30 and 2 <= h <= 6):
        return []
    pareti = 2 * (a + b) * h
    return [f"stanza {scritto(a)}×{scritto(b)} alta {scritto(h)} metri: le pareti sono {scritto(pareti)} metri quadrati (porte e finestre comprese, da togliere) e il soffitto {scritto(a * b)}"]


# ------------------------------------------------------------------------------------------------ quanto chiedere per un lavoro
_UNITA_LAVORO = r"ore|ora|giorni|giorno|giornate|giornata|lezioni|lezione|incontri|incontro|sedute|seduta|turni|turno|viaggi|viaggio|uscite|uscita|interventi|intervento"
_AL_PEZZO = r"(?: ?(?:l'or[ae]|all'ora|l'un[ao]|ciascun\w+|cadaun\w+|al giorno|a giornata|a lezione|a incontro|a seduta|a turno|/ ?h\b|/ ?ora))"
_ORE_A = re.compile(rf"{_N} ({_UNITA_LAVORO})\b(?: di (?!\d)[a-z]+)? ?,? ?(?:a|per|x|\*|da|pagat[ae]) ?(€ ?)?{_N}( ?(?:€|euro\b))?({_AL_PEZZO})?(?! ?(?:{_UNITA_LAVORO}|minut\w+|km|%|person\w+)\b)")
_A_ORA = re.compile(rf"(€ ?)?{_N}( ?(?:€|euro\b))?{_AL_PEZZO}[^\d?!]{{0,20}}?\bper {_N} ({_UNITA_LAVORO})\b")
_DI_CHE = r"material\w+|pezz[oi]|ricamb\w+|trasfert\w+|viaggi\w*|benzina|spese|uscita|chiamata|attrezzatur\w+|smaltiment\w+|trasport\w+|parcheggi\w*|spedizion\w+|prodott[oi]|color[ei]|vernic\w+|legn\w+|tessut\w+"
_IN_PIU = re.compile(rf"(?:\+|\bpiu|\be|\bcon) ?(?:altri |altre )?(?:€ ?)?{_N} ?(?:€|euro)? (?:di |per (?:i |il |la |le )?|d')?({_DI_CHE})\b")
_IVA_SOPRA = re.compile(rf"(?:\+|\bpiu|\baggiung\w+|\bcon|\be|\bpoi) ?(?:l')?iva\b(?: ?(?:al |del |a )?{_N} ?%?)?|\biva ?(?:al |del |a )?{_N} ?%? ?(?:esclusa|a parte|da aggiungere)?(?=\W|$)|\biva (?:esclusa|a parte|da aggiungere)\b")
_RITENUTA = re.compile(rf"\britenut\w+(?: d'acconto)?(?: (?:del |al |di )?{_N} ?%)?|{_N} ?% di ritenuta(?: d'acconto)?")
_IL_TOTALE = re.compile(r"\bquant\w*\b|\btotale\b|\bconto\b|\bfattur\w+|\bpreventiv\w+|\bcalcol\w+")
_NON_SI_SA = re.compile(r"\b(?:forfett\w+|cassa\b|rivalsa|inps|inail|contribut\w+|tass[ae]|irpef|al mese|a settimana|alla settimana|settimanal\w+|mensil\w+|ore al giorno|giorni (?:al|alla)\b|straordinar\w+|stipendi\w+|busta paga|"
                        r"scont\w+|compres[ao]|inclus[ao]|rimborso|ferie|a testa|ognuno|ciascuno di|senza (?:l')?iva|scorpor\w+|imponibile|quant\w*'? ?(?:e |c'e |paghi |pago )?(?:di |l')iva)\b|"
                        rf"\britenut\w+(?: d'acconto)? (?:di |da |= ?|: ?)?(?:€ ?)?{_N}(?! ?%)")
_PER_LAVORO = re.compile(r"\b(?:iva|ritenut\w+|manodopera|lavor\w+|fattur\w+|preventiv\w+|client\w+|ripetizion\w+)\b")


def _lavoro(t: str) -> list[str]:
    """«6 ore a 35 euro l'ora piu' 180 di materiali, IVA 22, quant'e'?»: quello che si chiede a un cliente. A voce diceva «500 euro e 20», e sono 475,80 (24/12/2026).
    Ogni numero della frase deve avere il suo posto: se ne avanza uno non si dice niente."""
    if not _IL_TOTALE.search(t) or _NON_SI_SA.search(t) or re.search(r"\b(?:km|chilometr\w+|velocita)\b", t):
        return []
    usati, voci = set(), []
    for m in _ORE_A.finditer(t):
        if not (_PER_LAVORO.search(t) if not (m[3] or m[5]) else m[6] or _PER_LAVORO.search(t)):   # «un volo di 3 ore a 80 euro»: e' il prezzo di tutto; «2 ore a 130 all'ora»: sono chilometri
            return []
        usati |= {m.start(1), m.start(4)}
        voci.append((f"{scritto(_num(m[1]))} {m[2]} a {_euro(_num(m[4]))} = {_euro(_num(m[1]) * _num(m[4]))}", _num(m[1]) * _num(m[4])))
    for m in () if voci else _A_ORA.finditer(t):
        if not (m[1] or m[3] or _PER_LAVORO.search(t)):
            return []
        usati |= {m.start(2), m.start(4)}
        voci.append((f"{scritto(_num(m[4]))} {m[5]} a {_euro(_num(m[2]))} = {_euro(_num(m[2]) * _num(m[4]))}", _num(m[2]) * _num(m[4])))
    for m in _IN_PIU.finditer(t):
        if m.start(1) not in usati:
            usati.add(m.start(1))
            voci.append((f"{_euro(_num(m[1]))} di {m[2]}", _num(m[1])))
    iva, trattenuta = _IVA_SOPRA.search(t), _RITENUTA.search(t)
    quota = quota_iva = 0.0
    if iva:
        n = next((g for g in (1, 2) if iva[g]), 0)
        quota_iva = _num(iva[n]) if n else 22
        if quota_iva not in (4, 5, 10, 22):
            return []
        usati |= {iva.start(n)} if n else set()
    if trattenuta:
        n = next((g for g in (1, 2) if trattenuta[g]), 0)
        quota = _num(trattenuta[n]) if n else 20
        if not 0 < quota <= 50:
            return []
        usati |= {trattenuta.start(n)} if n else set()
    if not voci and (iva or trattenuta):   # «un lavoro da 1.200 euro piu' IVA»
        soldi = [m for m in _PREZZO.finditer(t) if (m.start(1) if m[1] else m.start(2)) not in usati]
        if len(soldi) != 1 or iva and not re.match(r"\+|piu|aggiung|poi|.*(?:esclusa|a parte|da aggiungere)", iva[0]):   # «un divano da 800 euro con IVA»: e' gia' dentro
            return []
        m, g = soldi[0], 1 if soldi[0][1] else 2
        usati.add(m.start(g))
        voci.append((_euro(_num(m[g])), _num(m[g])))
    if not voci or {m.start(1) for m in re.finditer(_N, t)} != usati:
        return []
    somma = sum(v for _, v in voci)
    if trattenuta and not iva and len(voci) == 1 and re.search(r"\b(?:nett[oi]|pulit[oi]|in mano|in tasca)\b", t) and re.search(r"\b(?:vogli\w+|vorre\w+|prendern\w+|averne|restin\w+|restar\w+|arrivin\w+|che lordo|quanto lordo|di lordo|lordo devo)\b", t):
        lordo = somma / (1 - quota / 100)
        return [f"per averne {_euro(somma)} netti con la ritenuta del {scritto(quota)}% il compenso lordo è {_euro(lordo)} (la ritenuta è {_euro(lordo - somma)})"]
    pezzi = ["; ".join(d for d, _ in voci) + (f": in tutto {_euro(somma)}" if len(voci) > 1 else "")]
    if iva:
        pezzi.append(f"IVA al {scritto(quota_iva)}% {_euro(somma * quota_iva / 100)}: totale {_euro(somma * (1 + quota_iva / 100))}")
    if trattenuta:
        resta = somma * (1 + quota_iva / 100 - quota / 100)
        pezzi.append(f"ritenuta d'acconto del {scritto(quota)}% su {_euro(somma)}: {_euro(somma * quota / 100)}, quindi arrivano {_euro(resta)}")
    return ["; ".join(pezzi)] if len(voci) > 1 or iva or trattenuta or " = " in voci[0][0] else []


def fatti(messaggio: str, prima: list[str] = ()) -> list[str]:
    """I conti pronti per questa domanda. prima: le ultime domande dell'utente, dalla piu' recente («e se lo faccio di 30 anni?»)."""
    if not isinstance(messaggio, str) or not 5 <= len(messaggio) <= LUNGA or "```" in messaggio or "http" in messaggio:
        return []
    t = re.sub(r"\b(\d{1,2} or[ae]) e (\d{1,2})(?=$| ?[?.,](?!\d)| (?:che|quant\w+|a che|di media|qual)\b)", r"\1 e \2 minuti", _liscia(messaggio))   # «200 km in 2 ore e 30»
    if indovinello := _indovinello(t) or indovinelli.fatti(t):
        return indovinello
    if not re.search(r"\d", t):
        return []
    if note := _equazioni(messaggio):
        return note
    if note := conti_a_parole.fatti(t):
        return note
    vecchie = [_liscia(p) for p in list(prima)[:4] if isinstance(p, str) and len(p) <= LUNGA]
    if note := _uno_ha_preso_poco(t, messaggio):
        return note
    if (note := _crescita(t)) is not None:
        return note
    if note := _lavoro(t):
        return note
    if note := lavoro_in_tanti.fatti(t) or conti_da_controllare.fatti(t):
        return note
    note = [*_prestiti(t, vecchie), *_risparmi(t), *_tfr(t), *_rete(t), *_corpo_e_cucina(t, vecchie), *_corrente(t), *_un_po_alla_volta(t), *_solo_conti(t, vecchie)]
    return list(dict.fromkeys(note or _prezzi(t) or problemi_misti.quale_conviene(t)))[:4]


def ore_fra_giorni(messaggio: str) -> bool:
    """«Da lunedì alle 9 a mercoledì alle 17»: le ore le conta conti_a_parole.py, e «dalle 9 alle 17 sono 8 ore» sarebbe sbagliato."""
    return isinstance(messaggio, str) and len(messaggio) <= LUNGA and bool(conti_a_parole.ore_fra_giorni(_liscia(messaggio)))


def _solo_conti(t: str, vecchie: list[str]) -> list[str]:
    if note := conti_pratici.fatti(t) or problemi.fatti(t) or problemi_brevi.fatti(t) or problemi_svelti.fatti(t) or problemi_misti.fatti(t) or problemi_scuola.fatti(t):
        return note
    return [*_voti(t), *_strada(t, vecchie), *_percentuali(t), *_superfici(t), *_pittura(t), *_insieme(t), *_misure(t)]


_ALTRO = re.compile(r"\b(?:poss\w+|dev[eo](?! prendere)|spett\w+|obblig\w+|legg[ei]|legal\w+|diritt\w+|scad\w+|entro|tass[ae]|contribut\w+|medicin\w+|perche|come mai|dos[ei]|consigli\w*)\b")


def solo_il_conto(messaggio: str) -> bool:
    """La domanda e' tutta un conto, e il conto e' gia' fatto: le schede del manuale accanto («Carnevale» per il gioco dei giorni) confondono e basta."""
    if not isinstance(messaggio, str) or len(messaggio) > 300 or messaggio.count("?") > 1 or _ALTRO.search(_SENZA_TASSE.sub(" ", t := _liscia(messaggio))):
        return False
    if _SENZA_TASSE.search(t) and _risparmi(t) and not re.search(r"\bconvien\w+|\bmeglio\b|\bsicur\w+|\brisch\w+|\bbollo\b", t):   # «metto 8000 euro al 2%… senza contare le tasse»: la scheda sul bollo confonde
        return True
    return bool(gioco_dei_giorni(messaggio) or indovinelli.fatti(t) or _equazioni(messaggio) or _lavoro(t) and "ritenut" not in t or _uno_ha_preso_poco(t, messaggio) or fatti(messaggio) and (_solo_conti(t, []) or _prezzi(t)))


def accanto(messaggio: str, history: list[dict] = ()) -> str:
    """La nota da mettere accanto alla domanda, "" se non c'e' niente da contare."""
    prima = [m["content"] for m in reversed(list(history or ())) if m.get("role") == "user" and isinstance(m.get("content"), str)][:4]
    note = fatti(messaggio, prima)
    return f"\n\n[Nota dell'app, conti esatti fatti da un programma: {'. '.join(note)}. Se rispondono a quello che chiede usa questi numeri e queste conclusioni, senza rifarli e senza dirne altri: niente esempi, ipotesi o tassi che non ha chiesto.]" if note else ""


def gioco_dei_giorni(messaggio: str) -> bool:
    """«Se ieri era lunedi'…»: le date vere, accanto, confonderebbero."""
    return isinstance(messaggio, str) and 5 <= len(messaggio) <= LUNGA and bool(_indovinello(_liscia(messaggio)))
