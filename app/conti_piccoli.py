"""Le richieste piccole di tutti i giorni che hanno una risposta sola: «1994 in numeri romani», «255 in esadecimale», «metti in ordine alfabetico: …», «mcm di 12 e 18»,
«1.245,50 euro in lettere», «quante ore ho lavorato: 8:30-13:00 e 14:15-18:00» (1/1/2027).

Andavano tutte a un'AI: mezzo minuto di attesa per una cosa che un programma sa subito, e ogni tanto sbagliata. Qui risponde il programma, e SOLO se la richiesta e' tutta qui:
ogni forma prende il messaggio intero, dall'inizio alla fine. Con una parola in piu' («e spiegami perche'») ci pensa l'AI."""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import date
from fractions import Fraction

from .conti_detti import _num, scritto

_N = r"(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
_INTERO = r"(\d{1,3}(?:\.\d{3})+|\d+)"
# Come comincia una richiesta: «mi dici», «Jack, quanto fa…», «puoi scrivere».
_INIZIO = re.compile(r"(?i)\A\s*(?:(?:ehi|ciao|ok|allora|senti|scusa|jack|per favore)[ ,]+)*(?:(?:mi )?(?:sai dire|dici|diresti|calcoli|fai)|sai dirmi|dimmi|puoi (?:dirmi|calcolare)|calcola(?:mi)?|trova(?:mi)?|fammi|vorrei sapere)?\s*")
_GRAZIE = re.compile(r"(?i)\b(?:per favore|per piacere|grazie(?: mille)?)\Z")

_ROMANI = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
# Il primo giorno di ogni segno, e il segno: di anno in anno puo' spostarsi di un giorno.
_SEGNI = ((1, 20, "Acquario"), (2, 19, "Pesci"), (3, 21, "Ariete"), (4, 20, "Toro"), (5, 21, "Gemelli"), (6, 21, "Cancro"), (7, 23, "Leone"), (8, 23, "Vergine"),
          (9, 23, "Bilancia"), (10, 23, "Scorpione"), (11, 22, "Sagittario"), (12, 22, "Capricorno"))
_TEMPO = {"second": 1, "minut": 60, "or": 3600, "giorn": 86400, "settiman": 604800}
# nome -> (grandezza, quanto vale, singolare, plurale)
_MISURE = {}
for _nomi, _che, _vale, _uno, _tanti in (
        ("mm|millimetr[oi]", "l", .001, "millimetro", "millimetri"), ("cm|centimetr[oi]", "l", .01, "centimetro", "centimetri"), ("m|metr[oi]", "l", 1, "metro", "metri"),
        ("km|chilometr[oi]", "l", 1000, "chilometro", "chilometri"), ("migli[oa]", "l", 1609.344, "miglio", "miglia"), ("pollic[ei]|inch", "l", .0254, "pollice", "pollici"),
        ("pied[ei]", "l", .3048, "piede", "piedi"), ("iard[ae]|yard", "l", .9144, "iarda", "iarde"), ("migli[oa] (?:marin[oa]|nautic(?:o|he))", "l", 1852, "miglio marino", "miglia marine"),
        ("g|gr|gramm[oi]", "p", 1, "grammo", "grammi"), ("hg|ett[oi]", "p", 100, "etto", "etti"), ("kg|chil[oi]|chilogramm[oi]", "p", 1000, "chilo", "chili"), ("quintal[ei]", "p", 1e5, "quintale", "quintali"),
        ("tonnellat[ae]", "p", 1e6, "tonnellata", "tonnellate"), ("libbr[ae]|lbs?", "p", 453.59237, "libbra", "libbre"), ("onc[ei]|onci[ae]|oz", "p", 28.349523125, "oncia", "once"),
        ("ml|millilitr[oi]", "v", .001, "millilitro", "millilitri"), ("cl|centilitr[oi]", "v", .01, "centilitro", "centilitri"), ("dl|decilitr[oi]", "v", .1, "decilitro", "decilitri"),
        ("l|lt|litr[oi]", "v", 1, "litro", "litri"), ("gallon[ei](?: american[oi])?", "v", 3.785411784, "gallone americano", "galloni americani"),
        ("mq|m2|m²|metr[oi] quadr(?:[oi]|at[oi])", "a", 1, "metro quadrato", "metri quadrati"), ("ettar[oi]", "a", 1e4, "ettaro", "ettari"), ("acr[oi]", "a", 4046.8564224, "acro", "acri"),
        ("kmq|km2|km²|chilometr[oi] quadrat[oi]", "a", 1e6, "chilometro quadrato", "chilometri quadrati")):
    _MISURE[_nomi] = (_che, _vale, _uno, _tanti)
_MISURA = "|".join(sorted(_MISURE, key=len, reverse=True))

_UNITA = ("", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici", "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove")
_DECINE = ("", "", "venti", "trenta", "quaranta", "cinquanta", "sessanta", "settanta", "ottanta", "novanta")


_E_MEZZO = re.compile(r"(?i)\b(\d{1,4}|un|uno|una) ((?:ett|chil|litr|metr|chilometr|quintal|ettar|tonnellat|migli|pied|pollic)[a-z]{1,2}|kg|km|cm|l|hg) e mezz[oa]\b")


def _intero(t: str) -> int:
    return int(t.replace(".", ""))


def romano(n: int) -> str:
    fuori = ""
    for vale, segno in _ROMANI:
        fuori += segno * (n // vale)
        n %= vale
    return fuori


def da_romano(t: str) -> int:
    """Il valore, o 0 se non e' scritto bene («IIII», «IC»)."""
    n, resto = 0, t
    for vale, segno in _ROMANI:
        while resto.startswith(segno):
            n, resto = n + vale, resto[len(segno):]
    return n if not resto and 0 < n < 4000 and romano(n) == t else 0


def _sotto_mille(n: int) -> str:
    c, d = divmod(n, 100)
    fuori = ("" if not c else ("" if c == 1 else _UNITA[c]) + "cento")
    if d < 20:
        return fuori + _UNITA[d]
    decina, u = _DECINE[d // 10], d % 10
    return fuori + (decina[:-1] if u in (1, 8) else decina) + _UNITA[u]


def in_lettere(n: int) -> str:
    """1245 -> «milleduecentoquarantacinque». Fino a 999.999.999."""
    if not n:
        return "zero"
    milioni, n = divmod(n, 1_000_000)
    mila, n = divmod(n, 1000)
    fuori = ("un milione " if milioni == 1 else re.sub(r"uno\Z", "un", _sotto_mille(milioni)) + " milioni ") if milioni else ""
    fuori += ("mille" if mila == 1 else re.sub(r"uno\Z", "un", _sotto_mille(mila)) + "mila") if mila else ""
    fuori = (fuori + _sotto_mille(n)).strip()
    return fuori[:-3] + "tré" if fuori.endswith("tre") and len(fuori) > 3 and not fuori.endswith(" tre") else fuori


def fattori(n: int) -> dict[int, int]:
    fuori, p = {}, 2
    while p * p <= n:
        while n % p == 0:
            fuori[p], n = fuori.get(p, 0) + 1, n // p
        p += 1 if p == 2 else 2
    if n > 1:
        fuori[n] = fuori.get(n, 0) + 1
    return fuori


def _alla(n: int) -> str:
    return str(n).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))


# ------------------------------------------------------------------ i testi e gli elenchi

_MAIUSCOLO = re.compile(r"(?is)\A(?:mi )?(?:scriv\w+|mett\w+|trasform\w+|convert\w+|fa\w*|cambi\w+)?\s*+(?:questo testo |questa frase |tutto |questo )?(?:in |a )?(?:caratteri |lettere |tutto )?(maiuscol|minuscol)[oaie](?: (?:questo testo|questa frase|questo))?\s*+:\s*+(.+)\Z")
_CONTRARIO = re.compile(r"(?is)\A(?:mi )?(?:scriv\w+|gir\w+|mett\w+|come si (?:scrive|legge|dice))\s*+(?:(?:la |questa )?(?:parola|frase) )?(?:al contrario|a rovescio|alla rovescia|all'incontrario)(?: (?:la parola|la frase))?(?:\s*+:\s*+|\s+(?=[«\"“]|[\w'’]+\s*+[?!.]*\Z))(.+)\Z")
_CONTA = re.compile(r"(?is)\A(?:mi )?cont\w* (?:le |i |quante |quanti )?(parole|lettere|caratteri)(?: (?:di|in|a|del|della)?\s*+(?:questo testo|questa frase|questo|questa|testo|frase))?(?: (?:ci sono|ha))?\s*+:\s*+(.+)\Z")
_ORDINE = re.compile(r"(?is)\A(?:mi )?(?:mett\w+|ordin\w+|riordin\w+|scriv\w+)?\s*+(?:questi|queste|questa lista|questo elenco|i numeri|questi numeri|queste parole|questi nomi)?\s*+(?:in )?(?:ordine )?(alfabetico|crescente|decrescente|dal più piccolo al più grande|dal più grande al più piccolo)(?: (?:questi|queste|questa lista|questo elenco|questi numeri|queste parole|questi nomi))?\s*+:\s*+(.+)\Z")
_DOPPIONI = re.compile(r"(?is)\A(?:mi )?(?:togli\w*|elimin\w+|lev\w+|cancell\w+) (?:i |gli |tutti i )?(?:doppioni|doppi|duplicati|ripetuti|elementi ripetuti)(?: (?:da|in) (?:questa lista|questo elenco|qui|questi numeri|questi nomi|queste parole))?\s*+:\s*+(.+)\Z")


def _blocco(t: str) -> str:
    return "" if "```" in t else f"```testo\n{t}\n```"


def _voci(t: str) -> tuple[list[str], str]:
    """Le voci di un elenco e com'erano divise: a capo, punto e virgola o virgola."""
    t = t.strip().strip(".")
    if "\n" in t:
        return [x for r in t.splitlines() if (x := re.sub(r"\A\s*(?:[-•*]|\d+[.)])\s+", "", r).strip())], "\n"
    segno = ";" if ";" in t else ","
    voci = [x.strip() for x in t.split(segno)]
    if segno == "," and len(voci) > 1 and (m := re.fullmatch(r"(\S+) e (\S+)", voci[-1])):   # «mela, pera e fico»
        voci[-1:] = m.groups()
    return [x for x in voci if x], segno + " "


def _senza_accenti(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))


def _testi(t: str) -> str:
    if m := _MAIUSCOLO.match(t):
        return _blocco(m[2].strip().upper() if m[1].lower() == "maiuscol" else m[2].strip().lower())
    if (m := _CONTRARIO.match(t)) and len(m[1]) <= 500 and "\n" not in m[1].strip():
        dentro = re.sub(r"[?!.]+\Z", "", m[1].strip()).strip("«»\"“” ")
        return f"**{dentro[::-1]}**" if dentro and not re.search(r"[*`_]", dentro) else ""
    if m := _CONTA.match(t):
        dentro, cosa = m[2].strip(), m[1].lower()
        if cosa == "parole":
            n = len(re.findall(r"[^\W_]+(?:-[^\W_]+)*", dentro))
            return f"Sono **{scritto(n)} parole**." if n != 1 else "È **1 parola**."
        lettere, tutti = sum(c.isalpha() for c in dentro), len(dentro)
        return f"Sono **{scritto(lettere)} lettere**." if cosa == "lettere" else f"Sono **{scritto(tutti)} caratteri** con gli spazi, {scritto(sum(not c.isspace() for c in dentro))} senza."
    if m := _ORDINE.match(t):
        voci, segno = _voci(m[2])
        come = m[1].lower()
        if len(voci) < 2:
            return ""
        if come == "alfabetico":
            return _blocco(segno.join(sorted(voci, key=lambda v: (_senza_accenti(v), v))))
        if segno == ", " and any(re.fullmatch(r"\d+,\d+", v) for v in voci) or not all(re.fullmatch(r"[-−]?" + _N, v) for v in voci):
            return ""
        return _blocco(segno.join(sorted(voci, key=lambda v: _num(v.lstrip("-−")) * (-1 if v[0] in "-−" else 1), reverse=come in ("decrescente", "dal più grande al più piccolo"))))
    if m := _DOPPIONI.match(t):
        voci, segno = _voci(m[1])
        visti: dict[str, str] = {}
        for v in voci:
            visti.setdefault(" ".join(v.lower().split()), v)
        tolti = len(voci) - len(visti)
        if len(voci) < 2:
            return ""
        return "Non c'è nessun doppione." if not tolti else f"{_blocco(segno.join(visti.values()))}\n\n{'Ho tolto 1 doppione' if tolti == 1 else f'Ho tolto {tolti} doppioni'}: ne restano {len(visti)}."
    return ""


# ------------------------------------------------------------------ i numeri

def _numeri(t: str) -> str:
    if (m := re.fullmatch(rf"(?i)(?:(?:scriv\w+|convert\w+|trasform\w+|come si scrive|quanto fa|il numero|l'anno) )*{_INTERO} in (?:numeri |cifre )?roman[ioe]|(?:come si scrive )?in (?:numeri |cifre )roman[ie] {_INTERO}", t)):
        n = _intero(m[1] or m[2])
        return f"{n} in numeri romani è **{romano(n)}**." if 0 < n < 4000 else "Coi numeri romani di solito si arriva a 3999: più su servono segni speciali, con una linea sopra." if n >= 4000 else ""
    if (m := re.fullmatch(r"(?:[Qq]uanto (?:fa|vale)|[Cc]he numero è|[Cc]he cifra è|[Cc]osa vuol dire|[Ss]criv\w+|[Cc]onvert\w+|[Cc]he anno è)? ?(?:(?:il |[Ii]n )?[Nn]umero romano )?([IVXLCDM]{2,15})(?: (?:che numero è|quanto (?:fa|vale)|che anno è))?(?: in (?:cifre|numeri)(?: arab\w+| normali)?)?", t)) and (n := da_romano(m[1])) \
            and (len(t) > len(m[1])):
        return f"{m[1]} è **{n}**."
    if (m := re.fullmatch(rf"(?i)(?:(?:scriv\w+|convert\w+|quanto fa|il numero|come si scrive|quant'è) )*{_INTERO} in (binario|esadecimale|ottale)(?: quanto fa)?", t)) and (n := _intero(m[1])) < 10 ** 15 and not (m[2].lower() == "binario" and re.fullmatch(r"(?i)(?:quanto fa |il numero )?[01]{2,} in binario(?: quanto fa)?", t)):   # «1010 in binario»: da o verso?
        return f"{scritto(n)} in {m[2].lower()} è **{format(n, {'b': 'b', 'e': 'X', 'o': 'o'}[m[2][0].lower()])}**."
    if m := re.fullmatch(r"(?i)(?:(?:che numero è|quanto vale|il numero) )+([01]{2,48})(?: in| dal| da)? binario(?: (?:in|a) decimale)?", t):
        return f"{m[1]} in binario è **{scritto(int(m[1], 2))}**."
    if m := re.fullmatch(r"(?i)(?:(?:scriv\w+|come si scrive|convert\w+|trasform\w+) )?(?:in lettere )?(?:il numero |la cifra |l'importo (?:di )?)?(?:€ ?)?" + _N + r" ?(euro|€)?(?: in (?:lettere|parole))?(?: (?:su|per) un assegno)?", t):
        if re.search(r"(?i)\bin (?:lettere|parole)\b", t):
            v = _num(m[1])
            intero, cent = int(v), round((v - int(v)) * 100)
            if intero < 10 ** 9 and abs(v * 100 - round(v * 100)) < 1e-6:
                if m[2]:
                    return f"**{in_lettere(intero)}/{cent:02d}** euro.\n\nCosì si scrive su un assegno o in una ricevuta: le lettere tutte attaccate e i centesimi dopo la barra."
                return f"**{in_lettere(intero)}**" + (f" virgola **{'zero ' if cent < 10 and m[1].split(',')[-1].startswith('0') else ''}{in_lettere(int(m[1].split(',')[-1]))}**" if cent and "," in m[1] else "") + "." if not cent or "," in m[1] else ""
    if (m := re.fullmatch(rf"(?i)(?:scompon\w+|scomposizione di|fattorizz\w+|(?:i |quali sono i )?fattori primi di) (?:il numero )?{_INTERO}(?: in fattori(?: primi)?)?", t)) and 1 < (n := _intero(m[1])) <= 10 ** 10:
        f = fattori(n)
        return f"**{scritto(n)} è un numero primo**: si divide solo per 1 e per sé stesso." if f == {n: 1} else f"{scritto(n)} = **{' × '.join(str(p) + (_alla(k) if k > 1 else '') for p, k in f.items())}**"
    if (m := re.fullmatch(rf"(?i)(?:il numero )?{_INTERO} è (?:un numero )?primo", t)) and 1 < (n := _intero(m[1])) <= 10 ** 10:
        p = next(iter(f := fattori(n)))
        return f"**Sì**, {scritto(n)} è un numero primo." if f == {n: 1} else f"**No**: {scritto(n)} = {scritto(p)} × {scritto(n // p)}."
    if m := re.fullmatch(r"(?i)(?:il |l'|qual è il |quanto fa il )?(m\.?c\.?m\.?|minimo comune multiplo|m\.?c\.?d\.?|massimo comun(?:e)? (?:divisore|denominatore)) (?:di|tra|fra) (\d{1,9}(?:(?:, ?| e | ed |,? e )\d{1,9}){1,7})", t):
        ns = [int(x) for x in re.findall(r"\d+", m[2])]
        if min(ns) < 1:
            return ""
        multiplo = m[1].lower().replace(".", "") in ("mcm", "minimo comune multiplo")
        return f"Il {'minimo comune multiplo' if multiplo else 'massimo comun divisore'} di {', '.join(map(str, ns[:-1]))} e {ns[-1]} è **{scritto((math.lcm if multiplo else math.gcd)(*ns))}**."
    if (m := re.fullmatch(r"(?i)(?:scriv\w+ )?(?:la )?tabellina del(?:l['’])? ?(\d{1,3})", t)) and int(m[1]):
        return "\n".join(f"{m[1]} × {k} = **{int(m[1]) * k}**" + ("  " if k < 10 else "") for k in range(1, 11))
    return ""


def _forme(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:quant'è |qual è |quanto fa )?(?:l')?(area|circonferenza|la circonferenza|perimetro)(?: e (?:la )?(?:circonferenza))? (?:di un|del) cerchio (?:di|con) (raggio|diametro)(?: di)? {_N} ?(mm|cm|m|km)?", t):
        r = _num(m[3]) / (2 if m[2].lower() == "diametro" else 1)
        u = f" {m[4].lower()}" if m[4] else ""
        if m[1].lower() == "area":
            return f"π × {scritto(r)}² = **{scritto(math.pi * r * r)}{u}{'²' if u else ''}**"
        return f"2 × π × {scritto(r)} = **{scritto(2 * math.pi * r)}{u}**"
    if m := re.fullmatch(rf"(?i)(?:quant'è |qual è |quanto fa )?(?:l')?ipotenusa (?:di un triangolo (?:rettangolo )?)?(?:di|con|coi)(?: cateti)? {_N} ?(mm|cm|m|km)? e {_N} ?(mm|cm|m|km)?", t):
        if m[2] and m[4] and m[2].lower() != m[4].lower():
            return ""
        a, b, u = _num(m[1]), _num(m[3]), m[4] or m[2]
        c = math.hypot(a, b)
        return f"√({scritto(a)}² + {scritto(b)}²) = √{scritto(a * a + b * b)} = **{scritto(c)}{' ' + u.lower() if u else ''}**"
    return ""


# ------------------------------------------------------------------ tempo, misure, soldi

def _misura(t: str):
    return next((v for k, v in _MISURE.items() if re.fullmatch(rf"(?i)(?:{k})", t)), None)


def _quanto_vale(v: float) -> str:
    return scritto(v, 2 if abs(v) >= 10 else 3)


def _misure(t: str) -> str:
    if m := re.fullmatch(rf"(?i)({_N}|un['oa]?|mezz[oa]) ?({_MISURA}),? quant[iae] ({_MISURA}) (?:sono|fanno|è|fa)", t):   # «un chilo e mezzo quanti grammi sono»
        t = f"quanti {m[4]} sono {m[1]} {m[3]}"
    if m := re.fullmatch(rf"(?i)(?:quant[iae] (?P<a>{_MISURA}) (?:sono|fanno|ci sono in|è|fa|in) (?P<n>{_N}|un['oa]?|mezz[oa]) ?(?P<da>{_MISURA}))"
                         rf"|(?:(?:convert\w+|trasform\w+|quanto fa|quanto fanno|quanto sono|quant'è) )?(?P<n2>{_N}) ?(?P<da2>{_MISURA}) in (?P<a2>{_MISURA})(?: quanto fa| quant'è| quanto sono)?", t):
        g = m.groupdict()
        da, a, n = _misura(g["da"] or g["da2"]), _misura(g["a"] or g["a2"]), (g["n"] or g["n2"]).lower()
        quanto = 1.0 if n.startswith("un") else .5 if n.startswith("mezz") else _num(n)
        if not da or not a or da[0] != a[0] or da is a:
            return ""
        v = quanto * da[1] / a[1]
        esatto = abs(v - round(v, 2 if abs(v) >= 10 else 3)) < 1e-9 * max(1, abs(v))
        return f"{scritto(quanto, 3)} {da[2] if quanto == 1 else da[3]} {'è' if quanto == 1 else 'sono'} {'' if esatto else 'circa '}**{_quanto_vale(v)} {a[2] if v == 1 else a[3]}**."
    if m := re.fullmatch(r"(?i)(?:quant[iae] (cm|centimetri|metri|m) (?:sono|è|fa|fanno) |(?:quanto è (?:alto )?)?)(\d) pied[ei](?: e)? (\d{1,2})(?: pollic[ei])?(?: in (?:cm|centimetri|metri))?", t):
        cm = (int(m[2]) * 12 + int(m[3])) * 2.54
        return f"{m[2]} piedi e {m[3]} pollici sono circa **{scritto(cm, 1)} cm**, cioè {scritto(cm / 100)} metri."
    if m := re.fullmatch(rf"(?i)quant[iae] (second|minut|or|giorn|settiman)[iea] (?:(?:ci sono|ci stanno|ha|sono|dura|ci sono in tutto)(?: in)?|in) (?:un |una |un'|uno )?{_N}? ?(minut|or|giorn|settiman|ann|mes)[oaie](?: (?:di )?(\d+) giorni)?", t):
        quanti, a = _num(m[2]) if m[2] else 1.0, m[1].lower()
        da = m[3].lower()
        if da == "mes" and not m[4] or da != "mes" and m[4]:
            return ""
        secondi = quanti * (365 * 86400 if da == "ann" else int(m[4]) * 86400 if da == "mes" else _TEMPO[da])
        if secondi < _TEMPO[a] or a == da:
            return ""
        v = secondi / _TEMPO[a]
        return f"**{'circa ' if abs(v - round(v, 2)) > 1e-9 else ''}{scritto(v)} {({'second': 'secondi', 'minut': 'minuti', 'or': 'ore', 'giorn': 'giorni', 'settiman': 'settimane'})[a]}**" + ((" (366 se è bisestile)." if a == "giorn" else ", contando un anno di 365 giorni.") if da == "ann" else ".")
    return ""


_FRAZIONI = {"mezz": 2, "meta": 2, "metà": 2, "terz": 3, "quart": 4, "quint": 5, "sest": 6, "settim": 7, "ottav": 8, "non": 9, "decim": 10}
_SU = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9}


def _frazione(a: str, b: str) -> tuple[int, int] | None:
    sotto = next((v for k, v in _FRAZIONI.items() if re.fullmatch(k + "[oiae]?", b)), 0)
    sopra = int(a) if a.isdigit() else _SU.get(a, 0)
    return (sopra, sotto) if sopra and sotto else None


def _eur(v: float) -> str:
    """16,50 e non 16,5; 305 e non 305,00."""
    return scritto(round(v)) if abs(v - round(v)) < 0.005 else f"{scritto(int(v))},{round(v * 100) % 100:02d}"


def _spiccioli(t: str) -> str:
    """Un'ora e mezza in minuti, un terzo di due quarti, monete, resto della divisione, IVA, due sconti uno dopo l'altro."""
    ora = r"(?:(un'|una |\d{1,2} |due |tre |quattro |cinque |sei )or[ae]) e (mezz[oa]|un quarto|tre quarti|(\d{1,2})(?: minuti)?)"
    if m := re.fullmatch(rf"(?i)(?:quanti minuti (?:sono|fa|fanno|è|ci sono in) {ora}|{ora},? (?:quanti minuti (?:sono|fa|fanno)|in minuti))", t):
        h, resto, minuti = m.group(1, 2, 3) if m[1] else m.group(4, 5, 6)
        h = h.strip().lower(); ore = 1 if h in ("un'", "una") else int(h) if h.isdigit() else _SU[h]
        mi = int(minuti) if minuti else {"m": 30, "u": 15, "t": 45}[resto[0].lower()]
        return f"**{ore * 60 + mi} minuti**." if mi < 60 else ""
    fr = r"(\d{1,2}|un|una|due|tre|quattro|cinque|sei|sette|otto|nove) ([a-zà]{3,7})"
    if m := re.fullmatch(rf"(?i)quant[oi] (?:fa|fanno|è|sono|vale) {fr} (di|più|piu|meno|per|diviso) {fr}", t):
        a, b = _frazione(m[1].lower(), m[2].lower()), _frazione(m[4].lower(), m[5].lower())
        if not a or not b:
            return ""
        x, y, come = Fraction(*a), Fraction(*b), m[3].lower()
        v = x * y if come in ("di", "per") else x - y if come == "meno" else x / y if come == "diviso" else x + y
        segno = {"di": "×", "per": "×", "meno": "−", "diviso": ":"}.get(come, "+")
        return f"{a[0]}/{a[1]} {segno} {b[0]}/{b[1]} = **{v}**" + ("." if v.denominator == 1 else f", cioè {'circa ' if v.denominator not in (2, 4, 5, 8, 10) else ''}{scritto(float(v), 3)}.")
    if m := re.fullmatch(rf"(?i)quanti centesimi (?:sono|fanno|ci sono in) {_N} ?(?:€|euro)", t):
        c = _num(m[1]) * 100
        return f"**{scritto(c)} centesimi**." if abs(c - round(c)) < 1e-6 else ""
    if m := re.fullmatch(rf"(?i)quant[ei] (monete|banconote) da {_N} ?(centesimi|cent|euro|€) (?:servono|ci vogliono|sono|fanno|ci sono)(?: per(?: fare| avere)?| in)? {_N} ?(?:€|euro)", t):
        una, tot = round(_num(m[2]) * (1 if m[3].lower().startswith("cent") else 100)), round(_num(m[4]) * 100)
        if una not in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000) or tot < una:
            return ""
        return f"**{scritto(tot // una)} {m[1].lower()}**" + ("." if not tot % una else f", e restano {_eur(tot % una / 100)} €.")
    if m := re.fullmatch(rf"(?i)(?:quant'è |quanto è |qual è |quanto fa |calcola )?(?:il )?resto (?:di|della divisione(?: di)?|tra) (\d{{1,9}}) (?:diviso|:|/|fratto|per|e) (?:per )?(\d{{1,6}})", t):
        a, b = int(m[1]), int(m[2])
        return f"Il resto è **{scritto(a % b)}**: {scritto(a)} = {scritto(b)} × {scritto(a // b)} + {scritto(a % b)}." if b else ""
    if m := re.fullmatch(rf"(?i)quant[ao] (?:pago|si paga|è|devo pagare)(?: di)? (?:l')?iva (?:su|per) {_N} ?(?:€|euro)?(?: (?:al|con (?:l'iva|aliquota) al) (4|5|10|22) ?%?)?", t):
        v, p = _num(m[1]), int(m[2] or 22)
        return f"Al {p}% sono **{_eur(v * p / 100)} €**: {_eur(v)} € più IVA fanno {_eur(v * (100 + p) / 100)} €. Se invece i {_eur(v)} € la comprendono già, l'IVA è {_eur(v - v / (1 + p / 100))} €."
    if m := re.fullmatch(r"(?i)(?:quanto (?:fa|è) )?(?:uno |lo )?sconto del (\d{1,2}) ?%?(?:,? e)?(?: poi)?(?: di)? (?:un altro|uno|altro|un ulteriore|ancora|più)(?: sconto)?(?: del)? (\d{1,2}) ?%?(?: (?:quanto (?:è|fa)|a quanto corrisponde)(?: in tutto| in totale)?)?", t):
        a, b = int(m[1]), int(m[2]); tot = 100 - (100 - a) * (100 - b) / 100
        return f"In tutto è il **{scritto(tot, 2)}%**, non il {a + b}%: il secondo sconto si fa sul prezzo già scontato. Su 100 €: {100 - a} €, poi {_eur((100 - a) * (100 - b) / 100)} €." if a and b else ""
    if m := re.fullmatch(r"(?i)(?:se )?(?:ho |sono )?(\d{1,4}) monet[ae] da (\d{1,2}) (euro|centesimi|cent)(?:,? e|,) (\d{1,4})(?: monete)? da (\d{1,2}) (euro|centesimi|cent),? (?:quanto ho|quanto fa|quanto fanno|quanti euro (?:ho|sono)|quanto sono)(?: in tutto| in totale)?", t):
        v = sum(int(n) * int(q) * (1 if u.lower() == "euro" else .01) for n, q, u in (m.group(1, 2, 3), m.group(4, 5, 6)))
        return f"**{_eur(v)} €**."
    if m := re.fullmatch(rf"(?i)(?:trova )?un numero (?:più|piu|sommato a|e) (?:il suo |la sua )?(doppio|triplo|quadruplo|met[aà])(?: insieme)? (?:fa|fanno|è uguale a|è|dà|=) {_N},? (?:che|qual è il|quale) numero(?: è)?", t):
        k = {"d": Fraction(3), "t": Fraction(4), "q": Fraction(5), "m": Fraction(3, 2)}[m[1][0].lower()]
        x = Fraction(str(_num(m[2]))) / k; altro = Fraction(str(_num(m[2]))) - x
        return f"È **{scritto(float(x), 3)}**: {scritto(float(x), 3)} + {scritto(float(altro), 3)} = {scritto(_num(m[2]), 3)}." if (x * 1000).denominator == 1 else ""
    return ""


def _ogni_giorno(t: str) -> str:
    """Tre per due, dividere la spesa, da un prezzo all'altro, bottiglie in litri, ipotenusa, cucchiai in millilitri, come si fa la media."""
    euro = r" ?(?:€|euro)?"
    if m := re.fullmatch(rf"(?i)(?:quanto (?:pago|costa|viene|spendo|risparmio) (?:con )?)?(?:il |un |offerta |sconto )?([2-9]) ?[x×] ?([1-8]) (?:su|per|con) (?:un |una )?(?:prodott[oi]|articol[oi]|cos[ae]|pezz[oi]|confezion[ei])? ?(?:da|che cost[ao]|a) {_N}{euro}(?: l'un[oa]| ciascun[oa])?(?:,? quanto (?:pago|spendo|viene|costa|risparmio))?", t):
        prendi, paghi, v = int(m[1]), int(m[2]), _num(m[3])
        if prendi <= paghi:
            return ""
        return f"Ne prendi {prendi} e paghi **{_eur(paghi * v)} €** invece di {_eur(prendi * v)}: {_eur(paghi * v / prendi)} € l'uno, cioè il {scritto((prendi - paghi) * 100 / prendi, 1)}% in meno."
    if m := re.fullmatch(rf"(?i)(?:siamo )?(?:in )?(\d{{1,3}}) (?:persone|amici|ragazzi)(?: (?:che )?(?:divid\w+|devono dividere|per dividere)|,? dividere) {_N}{euro}(?:,? quanto (?:a testa|ciascuno|l'uno|pagano|paga ognuno|viene a testa|fa a testa))?", t):
        n, v = int(m[1]), _num(m[2])
        if n < 2 or not v:
            return ""
        uno = int(v * 100 / n + 1e-6) / 100; resta = round(v * 100 - uno * 100 * n)
        return f"**{_eur(uno)} € a testa**" + ("." if not resta else f": manca{'no' if resta > 1 else ''} {resta} centesim{'i' if resta > 1 else 'o'}, che mette qualcuno.")
    if m := re.fullmatch(rf"(?i)da {_N}{euro} a {_N}{euro}(?:,? (?:quanto (?:è|e|fa) (?:di|lo) sconto|che sconto è|quanto è in percentuale|che percentuale è|quanto (?:è|e) in (?:meno|più)|di quanto è (?:sceso|calato|salito|aumentato)))", t):
        a, b = _num(m[1]), _num(m[2])
        if not a or a == b or (b > a and "scont" in t.lower()):
            return ""
        return f"È il **{scritto(abs(a - b) * 100 / a, 1)}% in {'meno' if b < a else 'più'}**: {_eur(abs(a - b))} di differenza su {_eur(a)}."
    if m := re.fullmatch(rf"(?i)quanti litri (?:sono|fanno|ci sono in) (\d{{1,4}}) (?:bottigli[ae]|lattin[ae]|bicchier[ei]|bottigliett[ae]|brick|confezion[ei])(?: d'acqua| di [a-zà-ù]{{3,12}})? da {_N} ?(cl|ml|centilitri|millilitri|litri|litro|l)", t):
        u = m[3].lower(); v = int(m[1]) * _num(m[2]) / (100 if u[0] == "c" else 1000 if u[0] == "m" else 1)
        return f"**{scritto(v, 3)} litri**."
    if m := re.fullmatch(rf"(?i)(?:qual è |quanto (?:è|misura|fa) |calcola(?:re)? |trova(?:re)? )?(?:l')?ipotenusa(?: (?:di un triangolo(?: rettangolo)?)?)?(?: ?(?:con|di|coi|se i))?(?: (?:i )?cateti(?: (?:di|sono|misurano))?)? {_N}(?: cm| m)? e {_N}( cm| m)?", t):
        a, b = _num(m[1]), _num(m[2]); c = math.sqrt(a * a + b * b); u = m[3] or ""
        return f"**{'' if abs(c - round(c, 2)) < 1e-9 else 'circa '}{scritto(c, 2)}{u}**: è la radice di {scritto(a * a, 4)} + {scritto(b * b, 4)} = {scritto(a * a + b * b, 4)}." if a and b else ""
    if m := re.fullmatch(rf"(?i)quanti (cucchiai|cucchiaini)(?: (?:sono|fanno|servono per|ci vogliono per|per))? {_N} ?(ml|millilitri|cl|centilitri)(?: (?:di|d') ?(?:acqua|latte|olio|vino|brodo|aceto))?", t):
        ml = _num(m[2]) * (10 if m[3].lower()[0] == "c" else 1); piccoli = m[1].lower() == "cucchiaini"
        if not 5 <= ml <= 500:
            return ""
        return f"Circa **{scritto(ml / (5 if piccoli else 10), 1)} {m[1].lower()}** da cucina ({5 if piccoli else 10} ml l'uno)." + ("" if piccoli else f" Con i misurini da 15 ml sono {scritto(ml / 15, 1)}.")
    if re.fullmatch(r"(?i)come (?:si )?(?:calcol\w|fa|trova|faccio a calcolare) (?:a calcolare )?(?:la|una) media(?: aritmetica| dei voti| di più numeri)?", t):
        return "Si sommano tutti i numeri e si divide per **quanti sono**. Con 6, 7 e 8: 21 diviso 3 fa **7**.\n\nSe i voti hanno un peso diverso, per esempio i crediti, si moltiplica ogni voto per il suo peso, si somma e si divide per la somma dei pesi: 28 da 6 crediti e 30 da 12 fanno (168 + 360) diviso 18, cioè 29,33."
    return ""


def _ore(t: str) -> str:
    """«quante ore ho lavorato: 8:30-13:00 e 14:15-18:00»."""
    m = re.fullmatch(r"(?i)(?:quant[eo] (?:ore )?(?:ho|ha|abbiamo) (?:lavorato|fatto)(?: in tutto| oggi| ieri)?|quante ore (?:sono|fanno)|somma(?:mi)? (?:queste |le )?ore)(?: in tutto)?\s*[:,]?\s*(?:se (?:ho fatto|faccio) )?(.+)", t, re.S)
    if not m:
        return ""
    ora = r"(\d{1,2})(?:[:.](\d{2}))?"
    turno = re.compile(rf"(?i)(?:dalle |dall'|dal )?{ora} ?(?:-|–|alle|all'|/|a) ?{ora}")
    turni, resto = turno.findall(m[1]), turno.sub("", m[1])
    if not turni or len(turni) > 31 or re.search(r"[^\s,;e.]", resto.replace("poi", "").replace("\n", " ")):
        return ""
    parti = []
    for a, b, c, d in turni:
        da, al = int(a) * 60 + int(b or 0), int(c) * 60 + int(d or 0)
        if int(a) > 24 or int(c) > 24 or int(b or 0) > 59 or int(d or 0) > 59 or da == al:
            return ""
        parti.append((f"{int(a)}:{b or '00'}-{int(c)}:{d or '00'}", (al - da) % 1440))
    detto = lambda x: (f"{x // 60} {'ora' if x // 60 == 1 else 'ore'}" if x >= 60 else "") + (" e " if x >= 60 and x % 60 else "") + (f"{x % 60} {'minuto' if x % 60 == 1 else 'minuti'}" if x % 60 else "")
    tutto = sum(x for _, x in parti)
    righe = "\n".join(f"- {come}: {detto(x)}" for come, x in parti)
    return (f"{righe}\n\n" if len(parti) > 1 else "") + f"In tutto **{detto(tutto)}**" + (f", cioè {scritto(tutto / 60)} ore." if tutto % 60 else ".")


def _soldi_e_date(t: str, oggi: date) -> str:
    if m := re.fullmatch(rf"(?i)(?:quanto consumo se |quanto (?:fa|consuma|ho consumato)(?: (?:la macchina|l'auto|al litro))?(?: se)? ?)?(?:faccio |ho fatto |fa |percorro |fa )?{_N} ?(?:km|chilometri) con {_N} ?(?:l|lt|litri)(?:,? (?:quanto (?:consumo|consuma|fa (?:al|con un) litro|faccio al litro)|che consumo (?:ho|fa)))?", t):
        km, litri = _num(m[1]), _num(m[2])
        if re.search(r"(?i)consum|litro|quanto", t) and km and litri:
            return f"**{scritto(km / litri, 1)} km con un litro**, cioè {scritto(litri / km * 100, 1)} litri ogni 100 km."
        return ""
    if m := re.fullmatch(rf"(?i)(?:scorpor\w+|togli\w*) (?:l')?iva (?:al |del )?(?:(\d{{1,2}}) ?% )?(?:da|di|a) {_N} ?(?:euro|€)?(?: (?:al|con (?:l')?iva al) (\d{{1,2}}) ?%)?", t):
        al = int(m[1] or m[3] or 0)
        if not al:
            return ""
        tutto = _num(m[2])
        netto = round(tutto / (1 + al / 100) + 1e-9, 2)
        bello = lambda v: re.sub(r",(\d)\Z", r",\g<1>0", scritto(v)) + " €"
        return f"Senza IVA sono **{bello(netto)}**, e l'IVA al {al}% è {bello(tutto - netto)}: insieme fanno i {bello(tutto)}."
    if m := re.fullmatch(rf"(?i)(?:(?:con )?uno? stipendio(?: di)?|guadagno|prendo|stipendio) {_N} ?(?:euro |€ )?al mese (?:per|x|con) (1[234]) mensilit[àa],? (?:quanto (?:fa|è|prendo|guadagno)|quanti soldi sono)(?: (?:in un|all'|l')\s?anno)?", t):
        return f"{scritto(_num(m[1]))} × {m[2]} = **{scritto(_num(m[1]) * int(m[2]))} € l'anno**."
    if m := re.fullmatch(r"(?i)(?:qual è il |quand'è il |quando è il )?(?:il )?prossimo anno bisestile", t):
        anno = oggi.year + 1
        while anno % 4 or not anno % 100 and anno % 400:
            anno += 1
        return f"Il prossimo è il **{anno}**."
    if (m := re.fullmatch(r"(?i)(?:il )?(\d{4}) (?:è|era|sarà|è stato) (?:un anno )?bisestile|(?:è|era|sarà) bisestile il (\d{4})", t)) and (anno := int(m[1] or m[2])) > 1582:
        return f"**{'Sì' if anno % 4 == 0 and (anno % 100 or anno % 400 == 0) else 'No'}**, il {anno} {'ha' if anno >= oggi.year else 'aveva'} {366 if anno % 4 == 0 and (anno % 100 or anno % 400 == 0) else 365} giorni."
    if m := re.fullmatch(rf"(?i)(?:che|quale) segno(?: zodiacale)? (?:è|sono|ha|sei|di)?(?: chi è nat[oa]| se sono nat[oa]| essendo nat[oa])? ?(?:il|l')? ?(\d{{1,2}})(?:°)? ({'|'.join(_MESI)})(?: \d{{4}})?", t):
        giorno, mese = int(m[1]), _MESI.index(m[2].lower()) + 1
        try:
            date(2024, mese, giorno)
        except ValueError:
            return ""
        prima = [s for s in _SEGNI if (s[0], s[1]) <= (mese, giorno)]
        segno = (prima or _SEGNI)[-1]
        confine = min(abs((date(2023 + (1 if s[0] == 1 and mese == 12 else 0), s[0], s[1]) - date(2023, mese, min(giorno, 28 if mese == 2 else giorno))).days) for s in _SEGNI) <= 1
        return f"**{segno[2]}**." + (" È proprio a cavallo fra due segni: a seconda dell'anno e dell'ora può cambiare." if confine else "")
    return ""


def risposta(testo, oggi: date | None = None) -> str:
    """La risposta pronta, o "" se la richiesta non e' una di queste, tutta intera."""
    if not isinstance(testo, str) or not testo.strip() or len(testo) > 4000:
        return ""
    t = testo.strip().replace("’", "'")
    if fatto := _testi(re.sub(r"(?i)\A(?:jack[ ,]+)?(?:per favore[ ,]+)?(?:puoi |mi puoi |potresti )?", "", t, count=1)):
        return fatto
    if len(t) > 200 and "\n" not in t or len(t) > 1200:
        return ""
    breve = _GRAZIE.sub("", t.rstrip(" \n\t,?!.")).rstrip(" \n\t,?!.")
    for forma in dict.fromkeys((breve, _INIZIO.sub("", breve, count=1))):
        una = re.sub(r"\s+", " ", forma).strip()
        una = _E_MEZZO.sub(lambda m: f"{m[1] if m[1].isdigit() else 1},5 {m[2]}", una) if len(una) <= 120 else una   # «2 etti e mezzo», «un chilo e mezzo»
        if fatto := _ore(una) or (len(una) <= 120 and (_numeri(una) or _spiccioli(una) or _ogni_giorno(una) or _forme(una) or _misure(una) or _soldi_e_date(una, oggi or date.today()))):
            return fatto
    return ""
