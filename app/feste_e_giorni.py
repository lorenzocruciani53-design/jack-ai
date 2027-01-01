"""«Giorni festivi 2027», «ponti 2027», «quando è la festa della mamma», «90 giorni da oggi», «scadenza a 60 giorni dal 15 gennaio» (1/1/2027).

Le feste nazionali sono quelle del calendario da stampare (da_stampare.feste, col 4 ottobre dal 2026). Il patrono no: cambia da un comune all'altro, e si dice."""
from __future__ import annotations

import re
from datetime import date, timedelta

from . import da_stampare
from .conti_detti import cifre

_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_GIORNI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
_M = "|".join(_MESI)
_DATA = rf"(?:il |l'|dal |dall'|al |all')?(\d{{1,2}})°? ({_M})(?: (?:del )?(\d{{4}}))?"


def _detta(d: date, anno: bool = False) -> str:
    return f"{_GIORNI[d.weekday()]} {d.day} {_MESI[d.month - 1]}{f' {d.year}' if anno else ''}"


def _giorno(g: str, m: str, a: str | None, oggi: date, dopo: bool = True) -> date | None:
    """Senza anno: il prossimo."""
    try:
        d = date(int(a) if a else oggi.year, _MESI.index(m.lower()) + 1, int(g))
        return d if a or not dopo or d >= oggi else d.replace(year=d.year + 1)
    except ValueError:
        return None


def _nesima(anno: int, mese: int, giorno: int, n: int) -> date:
    d = date(anno, mese, 1)
    return d + timedelta((giorno - d.weekday()) % 7 + 7 * (n - 1))


def _feste(t: str, oggi: date) -> str:
    m = re.fullmatch(r"(?i)(?:(?:quali|quanti|quando|che) (?:sono|ci sono) )?(?:tutti )?(?:i |le )?(?:(?:giorni |giornate )?(?:festiv[iteà]+|rossi|di festa)|feste nazionali|feste|festività|calendario (?:delle )?(?:feste|festività))(?: (?:nazionali|italian[ei]|in italia|segnati in rosso|del calendario))?(?: (?:del|nel|di|per il))?(?: (?:(20\d\d)|(quest'anno|l'anno prossimo|dell'anno prossimo|di quest'anno)))?(?: in italia)?", t)
    if m and (m[1] or m[2]):
        anno = int(m[1]) if m[1] else oggi.year + ("prossimo" in m[2])
        f = sorted(da_stampare.feste(anno).items())
        return f"Le feste nazionali del {anno}:\n\n" + "\n".join(f"- {_detta(d)}: **{n}**" for d, n in f) + "\n\nA queste si aggiunge il patrono del tuo comune."
    m = re.fullmatch(r"(?i)(?:(?:quali|quando|quanti) (?:sono|ci sono) )?(?:i )?(?:ponti|calendario (?:dei )?ponti|ponti e feste)(?: (?:del|nel|di|per il))?(?: (?:(20\d\d)|(quest'anno|dell'anno prossimo|l'anno prossimo|di quest'anno)))", t)
    if m:
        anno = int(m[1]) if m[1] else oggi.year + ("prossimo" in m[2])
        f, righe, perse = da_stampare.feste(anno), [], []
        for d, n in sorted(f.items()):
            g = d.weekday()
            if n in ("Pasqua",):
                continue
            if g == 1 and d - timedelta(1) not in f and (d - timedelta(1)).year == anno:
                righe.append(f"- **{n}**, {_detta(d)}: prendendo lunedì {(d - timedelta(1)).day} sono 4 giorni")
            elif g == 3 and d + timedelta(1) not in f:
                righe.append(f"- **{n}**, {_detta(d)}: prendendo venerdì {(d + timedelta(1)).day} sono 4 giorni")
            elif g in (0, 4):
                righe.append(f"- **{n}**, {_detta(d)}: 3 giorni di fila senza ferie")
            elif g > 4:
                perse.append(f"{n} ({_GIORNI[g]})")
        return f"I ponti del {anno}, per chi lavora dal lunedì al venerdì:\n\n" + "\n".join(righe) + (f"\n\nCadono nel fine settimana: {', '.join(perse)}." if perse else "")
    return ""


_MOBILI = (
    (r"festa della mamma", lambda a: _nesima(a, 5, 6, 2), "la seconda domenica di maggio"), (r"festa del pap[aà]", lambda a: date(a, 3, 19), "San Giuseppe"), (r"festa della donna", lambda a: date(a, 3, 8), ""),
    (r"festa dei nonni", lambda a: date(a, 10, 2), ""), (r"black friday", lambda a: _nesima(a, 11, 3, 4) + timedelta(1), "il giorno dopo il quarto giovedì di novembre"), (r"(?:giorno del )?ringraziamento|thanksgiving", lambda a: _nesima(a, 11, 3, 4), "negli Stati Uniti, il quarto giovedì di novembre"),
    (r"cyber monday", lambda a: _nesima(a, 11, 3, 4) + timedelta(4), "il lunedì dopo il Black Friday"), (r"(?:mercoled[iì] delle )?ceneri", lambda a: da_stampare.pasqua(a) - timedelta(46), "46 giorni prima di Pasqua"), (r"marted[iì] grasso", lambda a: da_stampare.pasqua(a) - timedelta(47), "l'ultimo giorno di carnevale"),
    (r"gioved[iì] grasso", lambda a: da_stampare.pasqua(a) - timedelta(52), ""), (r"(?:domenica delle )?palme", lambda a: da_stampare.pasqua(a) - timedelta(7), "la domenica prima di Pasqua"), (r"venerd[iì] santo", lambda a: da_stampare.pasqua(a) - timedelta(2), ""),
    (r"ascensione", lambda a: da_stampare.pasqua(a) + timedelta(42), "in Italia la sesta domenica dopo Pasqua"), (r"pentecoste", lambda a: da_stampare.pasqua(a) + timedelta(49), "50 giorni con Pasqua compresa"), (r"corpus domini", lambda a: da_stampare.pasqua(a) + timedelta(63), "in Italia la seconda domenica dopo Pentecoste"),
    (r"festa della repubblica", lambda a: date(a, 6, 2), ""), (r"(?:festa della )?liberazione", lambda a: date(a, 4, 25), ""), (r"festa de(?:l lavoro|i lavoratori)", lambda a: date(a, 5, 1), ""), (r"san francesco", lambda a: date(a, 10, 4), "di nuovo festa nazionale dal 2026"),
    (r"(?:prima )?domenica di avvento|(?:inizio dell')?avvento", lambda a: date(a, 12, 24) - timedelta((date(a, 12, 24).weekday() + 1) % 7 + 21), "la quarta domenica prima di Natale"),
)


def _quando(t: str, oggi: date) -> str:
    m = re.fullmatch(r"(?i)(?:quando (?:è|e'|cade|viene|sarà|si festeggia)|che giorno (?:è|cade|viene|sarà)|(?:in )?che data (?:è|cade)|data) (?:il |la |l'|le |lo |della |del |dell'|delle )?(.{4,30}?)(?: (?:del |nel )?(20\d\d|quest'anno))?", t)
    if not m:
        return ""
    for nome, regola, come in _MOBILI:
        if re.fullmatch(f"(?i){nome}", m[1]):
            anno = int(m[2]) if m[2] and m[2].isdigit() else oggi.year
            d = regola(anno)
            if not m[2] and d < oggi:
                d = regola(anno + 1)
            n = (d - oggi).days
            return f"**{_detta(d, True).capitalize()}**" + (f", {come}" if come else "") + (": è oggi." if not n else f": tra {n} giorni." if n > 1 else ": è domani." if n == 1 else ".")
    return ""


def _piu_giorni(t: str, oggi: date) -> str:
    """«90 giorni da oggi», «tra 90 giorni che giorno è», «60 giorni dal 15 gennaio»."""
    u = r"(\d{1,4}) (giorni|settimane)"
    che = r"(?:che (?:giorno|data) (?:è|e'|sarà|era|cade)|quando (?:è|sarà|cade))"
    if m := re.fullmatch(rf"(?i)(?:{u} (?:da|a partire da) oggi(?: {che})?|(?:{che} )?(?:tra|fra) {u}(?: {che})?|{che} {u} (?:da|a partire da) oggi)", t):
        if re.match(r"(?i)(?:tra|fra) \d+ \w+\Z", t):   # «tra 10 giorni» da solo risponde a qualcos'altro
            return ""
        n, quale = next((int(m[i]), m[i + 1]) for i in (1, 3, 5) if m[i])
        d = oggi + timedelta(n * (7 if quale.lower() == "settimane" else 1))
        return f"**{_detta(d, True).capitalize()}**."
    if m := re.fullmatch(rf"(?i)(?:{u} fa(?: {che})|{che} {u} fa)", t):
        n, quale = (int(m[1] or m[3]), m[2] or m[4])
        return f"**{_detta(oggi - timedelta(n * (7 if quale.lower() == 'settimane' else 1)), True).capitalize()}**."
    if m := re.fullmatch(rf"(?i)(?:(?:quando (?:scade|scadono|finisce|finiscono)|scadenza(?: a)?|{che}) )?{u} (?:da|a partire da|dopo) ?{_DATA}(?: {che}| quando scade)?|(?:(?:quando (?:scade|scadono|finisce|finiscono)|scadenza(?: a)?|{che}) )?{u} {_DATA}", t):
        if "dal" not in t.lower() and "da " not in t.lower() and "dopo" not in t.lower():
            return ""
        n, quale, g, mese, a = m.groups()[:5] if m[1] else m.groups()[5:]
        da = _giorno(g, mese, a, oggi, dopo=False)
        if not da:
            return ""
        d = da + timedelta(int(n) * (7 if quale.lower() == "settimane" else 1))
        fine = " Cade nel fine settimana: molte scadenze passano al primo giorno lavorativo, ma dipende da quale." if d.weekday() > 4 and "scad" in t.lower() else ""
        return f"**{_detta(d, True).capitalize()}**, contando {n} {quale.lower()} dal {da.day} {_MESI[da.month - 1]} {da.year} (quel giorno escluso).{fine}"
    return ""


def _fra_due(t: str, oggi: date) -> str:
    m = re.fullmatch(rf"(?i)(?:quant[ie] )?(giorni(?: lavorativi| feriali)?)(?: (?:ci sono|passano|sono|mancano))? (?:tra|fra|da)? ?{_DATA} (?:e |a |al |fino al )?{_DATA}", t)
    if not m:
        return ""
    a, b = _giorno(m[2], m[3], m[4] or m[7], oggi, dopo=False), _giorno(m[5], m[6], m[7] or m[4], oggi, dopo=False)
    if a and b and b < a and not m[7] and not m[4]:
        b = _giorno(m[5], m[6], str(a.year + 1), oggi)
    if not a or not b or not 0 < (b - a).days <= 3700:
        return ""
    if " " in m[1]:
        rosse = {d for anno in range(a.year, b.year + 1) for d in da_stampare.feste(anno)}
        n = sum((x := a + timedelta(k)).weekday() < 5 and x not in rosse for k in range((b - a).days + 1))
        return f"**{n} giorni lavorativi**, da {_detta(a)} a {_detta(b, True)} compresi. Ho contato dal lunedì al venerdì, senza le feste nazionali."
    n = (b - a).days
    return f"**{n} giorni** da {_detta(a)} a {_detta(b, True)}" + (f", cioè {n // 7} settimane{f' e {n % 7} giorn' + ('o' if n % 7 == 1 else 'i') if n % 7 else ''}" if n >= 14 else "") + f". Contando anche il primo giorno sono {n + 1}."


def _eta(t: str, oggi: date) -> str:
    m = re.fullmatch(r"(?i)(?:quanti anni ha(?:i|nno)? (?:chi (?:è|e') )?|(?:che )?età (?:di chi (?:è|e') )?|quanti anni (?:ho|compio) se sono )nat[oai] nel (19\d\d|20\d\d)", t)
    if not m or not 0 < (n := oggi.year - int(m[1])) < 120:
        return ""
    return f"**{n - 1} o {n} anni**: nel {oggi.year} ne compie {n}."


def _e_festa(t: str, oggi: date) -> str:
    """«Domani è festa?», «è festa il 2 giugno?», «lunedì si lavora?»."""
    quando = rf"(oggi|domani|dopodomani|{'|'.join(_GIORNI)}|(?:il |l')?\d{{1,2}} (?:{_M})(?: \d{{4}})?)"
    if m := re.fullmatch(r"(?i)(?:che|quale) (?:festa|festività) (?:è|c'è|cade|si festeggia) (oggi|domani)|(?:oggi|domani) che festa è", t):
        d = oggi + timedelta("domani" in t.lower())
        quando = "Domani" if d != oggi else "Oggi"
        return f"{quando} è **{festa}**." if (festa := da_stampare.feste(d.year).get(d)) else f"{quando}, {_detta(d)}, **non è festa** in tutta Italia."
    m = re.fullmatch(rf"(?i)(?:ma )?(?:è (?:un giorno )?(?:festa|festiv[oa]|rosso) {quando}|{quando} (?:è (?:un giorno )?(?:festa|festiv[oa]|rosso)|si lavora|sono aperti gli uffici))", t)
    if not m:
        return ""
    q = (m[1] or m[2]).lower()
    if q in ("oggi", "domani", "dopodomani"):
        d = oggi + timedelta(("oggi", "domani", "dopodomani").index(q))
    elif q in _GIORNI:
        d = oggi + timedelta((_GIORNI.index(q) - oggi.weekday()) % 7 or 7)
    else:
        x = re.fullmatch(_DATA, q)
        d = _giorno(x[1], x[2], x[3], oggi) if x else None
    if not d:
        return ""
    festa = da_stampare.feste(d.year).get(d)
    if festa:
        return f"Sì, {_detta(d)} è festa: **{festa}**."
    return f"No, {_detta(d)} è una **domenica** come le altre, senza feste nazionali." if d.weekday() == 6 else f"No, {_detta(d)} **non è festa** in tutta Italia. Può esserlo solo per il patrono del tuo comune."


def risposta(testo, oggi: date) -> str:
    if not isinstance(testo, str) or not 5 <= len(testo) <= 120 or "\n" in testo.strip():
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    for frase in dict.fromkeys((t, cifre(t))):
        if detto := _feste(frase, oggi) or _quando(frase, oggi) or _piu_giorni(frase, oggi) or _fra_due(frase, oggi) or _eta(frase, oggi) or _e_festa(frase, oggi):
            return detto
    return ""
