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


def _medie(t: str) -> str:
    m = re.fullmatch(rf"(?i)(?:(?:(?:qual è|quanto è|quanto fa|calcola(?:mi)?|fammi|dimmi) )?(?:la )?media(?: aritmetica)?(?: (?:tra|fra|di|dei voti|dei numeri|voti))?:? )((?:{_N}(?:, ?| e | - | ))+{_N})", t)
    if not m:
        return ""
    fila = m[1]
    if re.search(r"\d,\d", fila) and not all(re.fullmatch(r"\d+(?:,(?:5|25|75|50))?", x) for x in re.split(r", | e | - | ", fila)):
        return ""   # «6,7 e 8»: sono tre voti o due?
    v = [_num(x) for x in re.split(r", | e | - | |,(?=\d+,)", fila)]
    if not 2 <= len(v) <= 40:
        return ""
    s = sum(v)
    return f"{'Circa ' if abs(s / len(v) - round(s / len(v), 2)) > 1e-9 else ''}**{scritto(round(s / len(v), 2))}**: la somma è {scritto(round(s, 4))}, diviso {len(v)}."


def _triangoli(t: str) -> str:
    u = r"(?: ?(cm|m|metri|centimetri|km))?"
    if m := re.fullmatch(rf"(?i){_CHE}diagonale (?:di un |del )?quadrato (?:di |con )?(?:lato )?(?:di )?{_N}{u}", t):
        return f"Circa **{scritto(round(_num(m[1]) * 2 ** .5, 2))}{' ' + m[2] if m[2] else ''}**: il lato per la radice di 2 (1,4142)."
    if m := re.fullmatch(rf"(?i)(?:(?:teorema di )?pitagora,? (?:con )?(?:i )?cateti|{_CHE}ipotenusa (?:di un triangolo rettangolo |del triangolo rettangolo )?(?:con |coi |di )?(?:i )?cateti) (?:di )?{_N}{u}(?: e |, | ){_N}{u}", t):
        a, b = _num(m[1]), _num(m[3])
        q = a * a + b * b
        r = q ** .5
        return f"Ipotenusa: {'circa ' if abs(r - round(r, 2)) > 1e-9 else ''}**{scritto(round(r, 2))}{' ' + (m[4] or m[2]) if m[4] or m[2] else ''}**, cioè la radice di {scritto(a)}² + {scritto(b)}² = {scritto(round(q, 4))}."
    return ""


def _passi(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:(?:a )?quant[ie] passi (?:sono|ci sono in|servono per|fanno|corrispondono(?: a)?|ci vogliono per(?: fare)?) )?{_N} (?:km|chilometr[oi])(?: (?:in passi|quanti passi (?:sono|fanno)))?", t):
        if "passi" not in t.lower():
            return ""
        n = _num(m[1]) * 1000
        return f"Circa **{scritto(round(n / .7, -2))} passi**, con un passo da 70 cm. Chi è basso ne fa di più, chi è alto di meno: di solito tra {scritto(round(n / .78, -2))} e {scritto(round(n / .62, -2))}." if 0 < n <= 200_000 else ""
    if m := re.fullmatch(rf"(?i)(?:(?:a )?quant[ie] (?:km|chilometri) (?:sono|fanno|corrispondono(?: a)?) )?{_N} passi(?: (?:in km|in chilometri|quant[ie] (?:km|chilometri) (?:sono|fanno)))?", t):
        if not re.search(r"(?i)km|chilom", t):
            return ""
        n = _num(m[1])
        return f"Circa **{scritto(round(n * .0007, 1))} km**, con un passo da 70 cm. A seconda di quanto sei alto, tra {scritto(round(n * .00062, 1))} e {scritto(round(n * .00078, 1))}." if 100 <= n <= 300_000 else ""
    return ""


def _avanti_e_indietro(t: str) -> str:
    """«Aumento 50 del 10% e poi tolgo il 10%»: non torna 50."""
    m = re.fullmatch(rf"(?i)(?:se )?(aument\w+|aggiung\w+|scont\w+|diminui\w+|abbass\w+) {_N}{_E} del {_N} ?% e (?:poi |dopo )?(?:lo |li |gli )?(tolg\w+|togli\w*|diminui\w+|scont\w+|abbass\w+|aument\w+|aggiung\w+) (?:il |del |un (?:altro )?){_N} ?%(?:,? quanto (?:fa|viene|resta|è))?", t)
    if not m:
        return ""
    su1, su2 = (bool(re.match(r"(?i)a", x)) and not re.match(r"(?i)abb", x) for x in (m[1], m[4]))
    a, p, q = _num(m[2]), _num(m[3]), _num(m[5])
    mezzo = a * (1 + (p if su1 else -p) / 100)
    fine = mezzo * (1 + (q if su2 else -q) / 100)
    if p > 100 or q > 100:
        return ""
    return f"**{scritto(round(fine, 2))}**: prima {scritto(round(mezzo, 2))}, poi il {scritto(q)}% si calcola su questo e non su {scritto(a)}."


_LIRE = 1936.27


def _lire(t: str) -> str:
    """Il cambio fisso del 2002. Quanto comprava allora e' un'altra domanda: la lascia all'AI chi dice «oggi»."""
    if g := re.fullmatch(r"(?i)(?:a )?quant[ie] (euro|lire) (?:sono|fanno|erano|corrispondono|valgono) (.{3,30})", t):   # «quanti euro sono 100.000 lire»
        t = f"{g[2]} in {g[1]}"
    m = re.fullmatch(rf"(?i)(?:(?:converti(?:mi)?|cambia|quant[oie] (?:sono|fanno|erano|è|vale|valgono|valevano|fa)) )?(?:(?:€ ?)?{_N}(?: (milion[ei]|mila))?(?: di)? (lire|euro)|€ ?{_N})(?: (?:in|quant[ie]) (lire|euro)(?: (?:sono|erano|fanno))?)?", t)
    if not m or "lire" not in t.lower() or m[3] and m[5] and m[3].lower() == m[5].lower():
        return ""
    v = _num(m[1] or m[4]) * (1_000_000 if (m[2] or "").lower().startswith("milion") else 1000 if m[2] else 1)
    if (m[3] or "euro").lower() == "lire":
        return f"{scritto(v)} lire sono **{_soldi(v / _LIRE)}**, al cambio fisso di 1.936,27 lire per un euro." if v >= 10 else ""
    return f"{scritto(v)} € sono **{scritto(round(v * _LIRE))} lire**, al cambio fisso di 1.936,27 lire per un euro."


def _percento_due(t: str) -> str:
    fine = r"(?: quanto (?:fa|è|viene))?"
    if m := re.fullmatch(rf"(?i)(?:quanto (?:fa|è|viene) )?(?:aggiung(?:i|ere|imi) (?:il |un )?{_N} ?%(?: in più)? a {_N}{_E}|{_N}{_E} (?:più|piu|\+) (?:il |un )?{_N} ?%|(?:il )?{_N} ?% in più (?:di|su|rispetto a) {_N}{_E}|aument(?:a|are|o|ami) {_N}{_E} del {_N} ?%){fine}", t):
        a, p = (_num(m[2]), _num(m[1])) if m[1] else (_num(m[3]), _num(m[4])) if m[3] else (_num(m[6]), _num(m[5])) if m[5] else (_num(m[7]), _num(m[8]))
        su = 1
    elif m := re.fullmatch(rf"(?i)(?:quanto (?:fa|è|viene) )?(?:(?:togli(?:ere|mi)?|leva|sottrai) (?:il |un )?{_N} ?% (?:a|da) {_N}{_E}|{_N}{_E} (?:meno|-) (?:il |un )?{_N} ?%|(?:il )?{_N} ?% in meno (?:di|su|rispetto a) {_N}{_E}|(?:diminuisci|riduci|scala) {_N}{_E} del {_N} ?%){fine}", t):
        a, p = (_num(m[2]), _num(m[1])) if m[1] else (_num(m[3]), _num(m[4])) if m[3] else (_num(m[6]), _num(m[5])) if m[5] else (_num(m[7]), _num(m[8]))
        su = -1
    elif m := re.fullmatch(rf"(?i)(?:(?:il )?{_N} ?% di (?:quale|che) (?:numero|cifra)(?: (?:è|fa|sono))? {_N}|{_N} è (?:il )?{_N} ?% di (?:quale|che|quanto)(?: (?:numero|cifra))?)", t):
        p, parte = (_num(m[1]), _num(m[2])) if m[1] else (_num(m[4]), _num(m[3]))
        return f"Di **{scritto(round(parte * 100 / p, 2))}**: {scritto(parte)} diviso {scritto(p)}, per 100." if p else ""
    else:
        return ""
    if su < 0 and p > 100:
        return ""
    quanto = round(a * p / 100, 4)
    soldi = re.search(r"€|euro", t, re.I)
    s = _soldi if soldi else lambda x: scritto(round(x, 2))
    return f"**{s(a + su * quanto)}**: il {scritto(p)}% di {s(a)} è {s(quanto)}."


def _potenze(t: str) -> str:
    alla = {"seconda": 2, "terza": 3, "quarta": 4, "quinta": 5, "sesta": 6, "settima": 7, "ottava": 8, "nona": 9, "decima": 10}
    inizio = r"(?:(?:quanto (?:fa|è)|calcola(?:mi)?|dimmi) )?"
    if m := re.fullmatch(rf"(?i){inizio}(-?)(\d{{1,6}}(?:,\d{{1,3}})?) ?(?:\^|\*\*|(?:elevato )?(?:alla|a) (?:potenza (?:di )?)?) ?(?:(\d{{1,3}})|({'|'.join(alla)}))|{inizio}(-?)(\d{{1,6}}(?:,\d{{1,3}})?) (?:al (quadrato|cubo)|elevato al (quadrato|cubo))", t):
        if re.search(r"(?i)\d a \d", t):   # «3 a 2» e' un risultato
            return ""
        base = (m[2] or m[6]).replace(",", ".")
        e = int(m[3]) if m[3] else alla[m[4].lower()] if m[4] else 2 if (m[7] or m[8]).lower() == "quadrato" else 3
        from decimal import Decimal
        if e > 128 or len(base) * e > 130 or m[1] or m[5]:   # il meno davanti: dentro o fuori dalla potenza?
            return ""
        v = f"{Decimal(base) ** e:f}"
        intero, _, resto = v.partition(".")
        return f"**{int(intero):,}".replace(",", ".") + (f",{resto.rstrip('0')}" if resto.rstrip("0") else "") + "**."
    if re.fullmatch(rf"(?i){inizio}-?[\d.,]{{1,12}} ?(?:/|:|diviso(?: per)?|÷) ?0", t):
        return "**Non si può**: nessun numero moltiplicato per 0 dà quel risultato."
    if m := re.fullmatch(rf"(?i){inizio}(?:la )?radice(?: quadrata)? di (?:-|meno ?)(\d{{1,9}})", t):
        r = int(m[1]) ** .5
        return f"Fra i numeri reali **non esiste**: nessun numero al quadrato è negativo. Con i numeri complessi è {'circa ' if r != int(r) else ''}{scritto(round(r, 2)) if r != 1 else ''}i."
    return ""


_ANIMALI = ("Topo", "Bue", "Tigre", "Coniglio", "Drago", "Serpente", "Cavallo", "Capra", "Scimmia", "Gallo", "Cane", "Maiale")


def _cinese(t: str) -> str:
    m = re.fullmatch(r"(?i)(?:(?:qual è|che) )?(?:(?:il |che )?(?:segno|oroscopo|zodiaco|animale|anno)(?: zodiacale)? cinese|che anno cinese è)(?: (?:è|sono|del|di|per|il|chi è|se sono|nat[oai]|nel))* (1[89]\d\d|20\d\d)", t)
    if not m:
        return ""
    n = int(m[1])
    return f"**{_ANIMALI[(n - 4) % 12]}**. Il capodanno cinese cade fra il 21 gennaio e il 20 febbraio: chi è nato nel {n} prima di quel giorno è {_ANIMALI[(n - 5) % 12]}."


def _pochi_conti(t: str) -> str:
    """«Dividi 87 euro per 3», «mancia 10 per cento su 48», «taglia 40 di scarpe in cm», «che anno cinese è il 2027»."""
    if m := re.fullmatch(rf"(?i)(?:mi )?(?:dividi(?:mi)?|dividere|suddividi|spartisci) {_N}({_E}) (?:per|tra|fra|in) (\d{{1,3}})(?: (?:persone|amici|parti(?: uguali)?|di noi))?", t):
        soldi, quanti = bool(m[2].strip()), int(m[3])
        if quanti < 2:
            return ""
        uno = _num(m[1]) / quanti
        if not soldi:
            return f"{m[1]} diviso {quanti} fa **{f'{uno:.4f}'.rstrip('0').rstrip('.').replace('.', ',')}**."
        giusto = abs(round(uno, 2) * quanti - _num(m[1])) < .001
        return f"**{_soldi(uno)}** ciascuno." + ("" if giusto else f" Non viene preciso: {quanti} × {_soldi(uno)} fa {_soldi(round(uno + 1e-9, 2) * quanti)}.")
    if m := re.fullmatch(r"(?i)(?:ordina(?:mi)?|metti(?:mi)? in ordine)(?: questi numeri| i numeri)?( crescente| decrescente| dal più piccolo(?: al più grande)?| dal più grande(?: al più piccolo)?)?:? ((?:-?\d{1,9}(?:,\d{1,3}(?=[ ;]|$))?(?:[;,] ?| e | )){1,60}-?\d{1,9}(?:,\d{1,3})?)( dal più grande| dal più piccolo| in ordine crescente| in ordine decrescente)?", t):
        numeri = [x for x in re.split(r"[;,] |;| e | |,(?! )" if not re.search(r"\d,\d+[ ;]", m[2]) else r"[;,] |;| e | ", m[2]) if x]
        giu = bool(re.search(r"(?i)dal più grande|decrescente", (m[1] or "") + (m[3] or "")))
        return "**" + "; ".join(sorted(numeri, key=_num, reverse=giu)) + "**" if len(numeri) >= 3 else ""
    if m := re.fullmatch(rf"(?i)(?:quanto (?:fa|è) )?(?:il )?{_N} ?% (?:di|del|su) {_N} ?%", t):
        return f"**{f'{_num(m[1]) * _num(m[2]) / 100:.4f}'.rstrip('0').rstrip('.').replace('.', ',')}%**."
    if m := re.fullmatch(rf"(?i)(?:quanto (?:fa|è) )?(?:il )?(doppio|triplo|quadruplo) di {_N}({_E})", t):
        v = _num(m[2]) * {"doppio": 2, "triplo": 3, "quadruplo": 4}[m[1].lower()]
        return f"**{_soldi(v) if m[3].strip() else f'{v:,.3f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.', '.,'))}**."
    if m := re.fullmatch(rf"(?i){_CHE}mancia (?:del(?:l')? ?)?(\d{{1,2}}) ?(?:%|per cento|percento) (?:su|di|per) (?:un conto di )?{_N}{_E}", t):
        conto, q = _num(m[2]), int(m[1])
        return f"**{_soldi(conto * q / 100)}** di mancia: in tutto {_soldi(conto * (1 + q / 100))}."
    if m := re.fullmatch(r"(?i)(?:taglia |numero |il |un )?(3[4-9]|4[0-8]) (?:di )?(?:scarpe?|di piede)?(?: a)? ?(?:in (?:cm|centimetri)|quanti (?:cm|centimetri)(?: (?:è|sono))?)|(?:scarpe?|numero di scarpe?) (?:taglia |numero )?(3[4-9]|4[0-8]) (?:in cm|quanti cm(?: sono)?)", t):
        if not re.search(r"(?i)scarp|piede|numero", t):
            return ""
        n = int(m[1] or m[2])
        cm = n / 1.5 - 1.5
        return f"Il {n} va bene per un piede lungo **circa {f'{cm:.1f}'.replace('.', ',')} cm**. Ogni marca cambia un po': meglio guardare la sua tabella."
    if m := re.fullmatch(r"(?i)(?:(?:che|quale) )?(?:anno|segno|animale)(?: (?:cinese|dell'oroscopo cinese|zodiacale cinese))(?: (?:è|sarà|era))?(?: (?:il|nel|del))? ?((?:19|20)\d\d)|(?:oroscopo |anno )?cinese (?:che anno è )?(?:il )?((?:19|20)\d\d)|(?:il )?((?:19|20)\d\d) (?:che anno (?:è|era|sarà) )?(?:per i cinesi|nell'oroscopo cinese|nel calendario cinese|cinese)", t):
        anno = int(m[1] or m[2] or m[3])
        chi = ("del Topo", "del Bue", "della Tigre", "del Coniglio", "del Drago", "del Serpente", "del Cavallo", "della Capra", "della Scimmia", "del Gallo", "del Cane", "del Maiale")[(anno - 4) % 12]
        return f"Il {anno} è l'anno **{chi}**. Comincia col capodanno cinese, fra fine gennaio e metà febbraio: chi è nato prima è dell'anno precedente."
    return ""


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 3 <= len(testo) <= 120 or not re.search(r"\d|dieci|cent|mille|maraton", testo):
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    t = re.sub(r"(?i)^(scorpor\w* (?:l'|dell')?iva) (?!(?:4|5|10|22)\b)(?=\d)", r"\1 da ", t)   # «scorporo iva 122»
    try:
        for frase in dict.fromkeys((t, cifre(t))):
            if detto := _iva(frase) or _pochi_conti(frase) or _percento(frase) or _voti(frase) or _corsa(frase) or _corrente(frase) or _cerchio(frase) or _medie(frase) or _triangoli(frase) or _passi(frase) or _avanti_e_indietro(frase) or _cinese(frase) or _lire(frase) or _percento_due(frase) or _potenze(frase):
                return detto
    except (ValueError, OverflowError, StopIteration, ZeroDivisionError):
        pass
    return ""
