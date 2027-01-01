"""«Scorporo IVA da 122», «45 su 60 in percentuale», «27/30 in centesimi», «10 km a 5:30 al km», «2000 watt a 230 volt quanti ampere» (1/1/2027).

Una formula sola, coi numeri che ci sono: se nella frase ne avanza uno, o c'e' una parola che non si conosce, si tace e risponde l'AI."""
from __future__ import annotations

import re

from .conti_detti import cifre, scritto

_N = r"(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,3})?)"
_E = r"(?: ?(?:€|euro))?"
_CHE = r"(?:(?:quant[oaie] (?:fa|è|e'|sono|viene|vengono)|calcola(?:mi)?|fammi|dimmi|mi calcoli|fai) )?(?:lo |la |l'|il )?"


def _num(x: str) -> float:
    return float(x.replace(".", "").replace(",", ".")) if "," in x or re.fullmatch(r"\d{1,3}(?:\.\d{3})+", x) else float(x)


def _soldi(v: float) -> str:
    t = f"{round(v + 1e-9, 2):,.2f}".replace(",", "·").replace(".", ",").replace("·", ".")
    return t.removesuffix(",00") + " €"


def _iva(t: str) -> str:
    if m := re.fullmatch(rf"(?i){_CHE}(?:scorpor[oa](?:re|mi)?|togli(?:ere|mi)?|leva(?:re|mi)?) (?:dell'|l'|d')?iva(?: (?:al |del |dell')?(\d{{1,2}}) ?%)? (?:da|di|su|a) (?:€ ?)?{_N}{_E}(?: (?:al |iva (?:al )?|con iva (?:al )?)(\d{{1,2}}) ?%)?|{_CHE}{_N}{_E} (?:iva (?:inclusa|compresa)|ivat[oi]) (?:quanto (?:è|fa|viene) )?(?:senza iva|imponibile|scorporat[oa]|netto|l'imponibile)", t):
        lordo, q = _num(m[2] or m[4]), int(m[1] or m[3] or 22)
        if q not in (4, 5, 10, 22) or m[1] and m[3]:
            return ""
        base = lordo / (1 + q / 100)
        return f"**{_soldi(base)}** senza IVA, più {_soldi(round(lordo, 2) - round(base + 1e-9, 2))} di IVA al {q}%."
    if m := re.fullmatch(rf"(?i){_CHE}(?:aggiung(?:i|ere|imi)|somma|metti|calcola|calcolo) (?:dell'|l'|d')?iva(?: (?:al |del )?(\d{{1,2}}) ?%)? (?:a|su|di|per) (?:€ ?)?{_N}{_E}(?: (?:al |iva (?:al )?)(\d{{1,2}}) ?%)?|{_CHE}(?:€ ?)?{_N}{_E} ?(?:\+|più|piu) (?:l')?iva(?: (?:al |del )?(\d{{1,2}}) ?%)?|{_CHE}iva(?: (?:al |del )?(\d{{1,2}}) ?%)? (?:su|di|per) (?:€ ?)?{_N}{_E}", t):
        base, q = _num(m[2] or m[4] or m[7]), int(m[1] or m[3] or m[5] or m[6] or 22)
        if q not in (4, 5, 10, 22) or m[1] and m[3]:
            return ""
        return f"**{_soldi(round(base * (1 + q / 100) + 1e-9, 2))}** con l'IVA al {q}%: {_soldi(base)} più {_soldi(base * q / 100)}."
    if m := re.fullmatch(rf"(?i){_CHE}(?:netto (?:di )?{_N}{_E} con |ritenuta (?:d'acconto )?(?:del 20 ?% )?su {_N}{_E}|ritenuta d'acconto (?:di|per) {_N}{_E})(?:(?:la )?ritenuta(?: d'acconto)?(?: del)? ?(?:20 ?%)?)?", t):
        lordo = _num(m[1] or m[2] or m[3])
        return f"Ritenuta d'acconto al 20%: **{_soldi(lordo * .2)}**. Ti restano **{_soldi(lordo * .8)}** netti su {_soldi(lordo)} lordi."
    return ""


def _percento(t: str) -> str:
    m = re.fullmatch(rf"(?i)(?:(?:che|quale|qual è la|a (?:che|quale)|in) (?:percentuale|percento|per cento) (?:è|sono|fa|corrisponde(?: a)?|corrispondono(?: a)?) |percentuale (?:di )?|quant[oi] (?:è|sono|fa) in percentuale |quant[oi] (?:per cento|percento|%) (?:è|sono|fa) ){_N} (?:su|di) {_N}|{_N} (?:su|di) {_N} (?:in percentuale|(?:che|quale) percentuale (?:è|fa)|quant[oi] (?:per cento|percento) (?:è|sono|fa)|in %)", t)
    if not m:
        return ""
    a, b = _num(m[1] or m[3]), _num(m[2] or m[4])
    return f"{'Circa ' if abs(a / b * 100 - round(a / b * 100, 2)) > 1e-9 else ''}**{scritto(round(a / b * 100, 2))}%**: {scritto(a)} diviso {scritto(b)}, per 100." if b else ""


_SCALE = {"decimi": 10, "trentesimi": 30, "centesimi": 100, "centodecimi": 110, "ventesimi": 20, "sessantesimi": 60}


def _voti(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:{_CHE}|converti |trasforma |a quanto corrisponde |quant'è )(?:un |il )?(?:voto (?:di )?)?{_N} ?(?:/|su) ?(\d{{2,3}}) (?:in|a) ({'|'.join(_SCALE)})(?: quant[oi] (?:fa|è))?", t):
        a, b, c = _num(m[1]), int(m[2]), _SCALE[m[3].lower()]
        if b not in (10, 20, 30, 50, 60, 100, 110) or a > b or b == c:
            return ""
        return f"{'Circa ' if abs(a * c / b - round(a * c / b, 2)) > 1e-9 else ''}**{scritto(round(a * c / b, 2))}** {m[3].lower()}."
    if m := re.fullmatch(rf"(?i)(?:(?:{_CHE}|con che )voto di (?:laurea|partenza)(?: (?:ho|parto|mi viene))? (?:con|se ho)(?: (?:la |una )?media(?: (?:ponderata|del|di))?)? {_N}|(?:con (?:la |una )?media (?:del |di |ponderata )?{_N},? (?:con che|che|da che) voto (?:di (?:laurea|partenza) )?(?:parto|ho|esco|mi laureo)(?: alla laurea)?))", t):
        x = _num(m[1] or m[2])
        return f"Parti da circa **{scritto(round(x * 110 / 30, 2))}** su 110: la media per 110, diviso 30. Poi si aggiungono i punti della tesi, che decide la tua facoltà." if 18 <= x <= 30 else ""
    return ""


def _tempo(secondi: float) -> str:
    s = round(secondi)
    h, m = divmod(s // 60, 60)
    return (f"{h} or{'a' if h == 1 else 'e'}, " if h else "") + f"{m} minut{'o' if m == 1 else 'i'}" + (f" e {s % 60} second{'o' if s % 60 == 1 else 'i'}" if s % 60 else "")


_GARE = {"maratona": 42.195, "mezza maratona": 21.0975, "mezza": 21.0975}


def _corsa(t: str) -> str:
    dist = rf"(?:(maratona|mezza maratona|mezza)|{_N} ?(?:km|chilometri))"
    if m := re.fullmatch(rf"(?i)(?:(?:in )?quanto (?:tempo )?(?:ci metto|faccio|impiego|tempo|corro|ci vuole)(?: a (?:fare|correre))?|tempo|che tempo faccio)?(?: ?(?:su|per|sui|sulla|a fare|in|nella|di))? ?(?:una |la |i |a )?{dist} (?:a|al|con) (?:passo (?:di )?|ritmo (?:di )?)?(\d{{1,2}})[:'.](\d{{2}})(?:''|\")? (?:al|a|/|per) ?(?:km|chilometro)(?: (?:in )?quanto (?:tempo )?(?:ci metto|faccio|impiego))?", t):
        km = _GARE.get((m[1] or "").lower()) or _num(m[2])
        p = int(m[3]) * 60 + int(m[4])
        return f"**{_tempo(km * p)}**, a {int(m[3])}:{m[4]} al km." if int(m[4]) < 60 and 150 <= p <= 900 and 0 < km <= 300 else ""
    if m := re.fullmatch(rf"(?i)(?:(?:a )?che (?:passo|ritmo|andatura) (?:devo tenere |serve |ci vuole |è |tenere )?(?:per )?(?:(?:fare|correre|finire|chiudere) )?)?(?:una |la |i |a )?{dist} (?:in|sotto le) (?:(\d{{1,2}}) or[ae])?(?: e )?(?:(\d{{1,3}})(?: minuti| min)?|mezza)?,? ?(?:(?:a )?che (?:passo|ritmo|andatura)(?: al km| al chilometro)?(?: è| serve| devo tenere)?)?(?: al km)?", t):
        if not re.search(r"(?i)passo|ritmo|andatura", t) or not (m[3] or m[4]):
            return ""
        km = _GARE.get((m[1] or "").lower()) or _num(m[2])
        s = int(m[3] or 0) * 3600 + int(m[4] or (30 if "mezza" in t.lower().split(" in ")[-1] else 0)) * 60
        p = round(s / km) if km else 0
        return f"**{p // 60}:{p % 60:02d} al km**, cioè {scritto(round(km / s * 3600, 1))} km/h." if 150 <= p <= 900 else ""
    return ""


_V = {"watt": "W", "w": "W", "volt": "V", "v": "V", "ampere": "A", "amper": "A", "a": "A", "ohm": "Ω", "kw": "kW"}


def _corrente(t: str) -> str:
    u = r"(kw|watt|w|volt|v|ampere|amper|a|ohm)"
    m = re.fullmatch(rf"(?i)(?:legge di ohm:? |(?:calcola |quant[ie] (watt|volt|ampere|amper|ohm) (?:sono|fanno|ha|assorbe|ci sono con|servono per) ))?(?:un \w+ da |un carico di )?{_N} ?{u}(?: (?:a|con|e|per|su)|,)? {_N} ?{u}(?: quant[ie] (watt|volt|ampere|amper|ohm)(?: (?:sono|fanno))?)?", t)
    if not m:
        return ""
    dati = {}
    for n, x in ((m[2], m[3]), (m[4], m[5])):
        s = _V[x.lower()]
        dati["W" if s == "kW" else s] = _num(n) * (1000 if s == "kW" else 1)
    if len(dati) != 2 or not all(dati.values()):
        return ""
    vuole = _V.get((m[1] or m[6] or "").lower())
    w, v, a, o = (dati.get(k) for k in "WVAΩ")
    conti = {"A": (w / v, "watt diviso volt") if w and v else (v / o, "volt diviso ohm") if v and o else None, "W": (v * a, "volt per ampere") if v and a else (v * v / o, "volt al quadrato diviso ohm") if v and o else None,
             "V": (w / a, "watt diviso ampere") if w and a else (a * o, "ampere per ohm") if a and o else None, "Ω": (v / a, "volt diviso ampere") if v and a else (v * v / w, "volt al quadrato diviso watt") if w and v else None}
    if not vuole:
        if not re.match(r"(?i)legge di ohm", t):
            return ""
        vuole = next(k for k in "AΩVW" if k not in dati and conti[k])
    if vuole in dati or not conti[vuole]:
        return ""
    r, come = conti[vuole]
    nome = {"A": "ampere", "W": "watt", "V": "volt", "Ω": "ohm"}[vuole]
    return f"{'Circa ' if abs(r - round(r, 2)) > 1e-9 else ''}**{scritto(round(r, 2))} {nome}**: {come}."


def _cerchio(t: str) -> str:
    m = re.fullmatch(rf"(?i){_CHE}(?:perimetro|circonferenza|lunghezza) (?:di un cerchio |del cerchio |di una circonferenza )?(?:di |con |che ha )?(?:un |il )?(raggio|diametro)(?: di| da)? {_N} ?(cm|m|metri|centimetri|mm|km)?", t)
    if not m:
        return ""
    d = _num(m[2]) * (2 if m[1].lower() == "raggio" else 1)
    return f"Circa **{scritto(round(d * 3.141592653589793, 2))}{' ' + m[3] if m[3] else ''}**: il diametro, {scritto(d)}, per 3,1416."


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 120 or not re.search(r"\d|dieci|cent|mille|maraton", testo):
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    try:
        for frase in dict.fromkeys((t, cifre(t))):
            if detto := _iva(frase) or _percento(frase) or _voti(frase) or _corsa(frase) or _corrente(frase) or _cerchio(frase):
                return detto
    except (ValueError, OverflowError, StopIteration, ZeroDivisionError):
        pass
    return ""
