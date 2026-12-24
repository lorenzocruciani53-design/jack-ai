"""I conti semplici della domanda, fatti da un programma prima che risponda l'AI.

«Quanto fa il venti per cento di centotrentacinque?»: a voce, dove la calcolatrice non c'e', un'AI ha risposto «25,25» (24/12/2026). Qui i numeri detti a parole
diventano cifre, si riconoscono i conti che uno chiede davvero (percentuali, sconti, IVA, parti, divisioni tra persone, minuti in ore) e si danno gia' fatti.
Solo quelli scritti per intero nella domanda: i problemi da impostare («ho 3 mele…») restano all'AI. Con date e ore fa tempo.py.
"""
from __future__ import annotations

import math
import re

from . import strumenti

_UNITA = ("", "uno", "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "undici", "dodici", "tredici", "quattordici", "quindici", "sedici", "diciassette", "diciotto", "diciannove")
_DECINE = ("", "", "venti", "trenta", "quaranta", "cinquanta", "sessanta", "settanta", "ottanta", "novanta")


def _fino_a_mille() -> dict[str, int]:
    """Come si dicono i numeri da 0 a 999, anche coi due modi di dirli («centotto» e «centootto»)."""
    piccoli = {p: n for n, p in enumerate(_UNITA) if p}
    for d in range(2, 10):
        piccoli[_DECINE[d]] = d * 10
        for u in range(1, 10):
            piccoli[(_DECINE[d][:-1] if u in (1, 8) else _DECINE[d]) + _UNITA[u]] = d * 10 + u
            if u == 1:
                piccoli[_DECINE[d][:-1] + "un"] = d * 10 + 1
    tutti = {"zero": 0, **piccoli}
    for c in range(1, 10):
        cento = ("" if c == 1 else _UNITA[c]) + "cento"
        tutti[cento] = c * 100
        for parola, n in piccoli.items():
            tutti[cento + parola] = c * 100 + n
            if parola[0] in "ou":
                tutti[cento[:-1] + parola] = c * 100 + n
    return tutti


_NUMERI = _fino_a_mille()
_RE_MIGLIAIA = re.compile(r"^(?:(mille)|([a-z]{3,40}?)mila)([a-z]{0,40})$")


def _parola(p: str) -> int | None:
    """«tremilacinquecento» -> 3500; None se non e' un numero."""
    p = p.replace("é", "e").replace("è", "e").replace("ù", "u")
    if (n := _NUMERI.get(p)) is not None:
        return n
    m = _RE_MIGLIAIA.match(p)
    if not m:
        return None
    mille = 1 if m[1] else _NUMERI.get(m[2])
    resto = _NUMERI.get(m[3]) if m[3] else 0
    return None if mille is None or resto is None else mille * 1000 + resto


_RE_TOKEN = re.compile(r"[a-zà-ÿ]+|\d[\d.,]*\d|\d|[^\sa-zà-ÿ\d]|\s+")
_ARTICOLO = {"un", "uno", "una", "sei"}   # da soli quasi sempre non sono numeri: «una pizza», «sei sicuro»


# «Il 20% di 150mila euro» faceva 30, «il 4% di 2 milioni» 0,08.
_RE_GRANDI = re.compile(r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})+|\d+(?:[.,]\d+)?) ?(mila|milion[ei]|miliard[oi])\b(?! e (?:mezz|\d))")


def _per_intero(m: re.Match) -> str:
    v = _num(m[1]) * {"mila": 10 ** 3, "mili": 10 ** 6 if m[2].startswith("milion") else 10 ** 9}[m[2][:4]]
    return str(round(v)) if abs(v - round(v)) < 1e-6 else m[0]


def cifre(testo: str) -> str:
    """I numeri detti a parole, in cifre: «due virgola cinque» -> «2,5», «mille e duecento» -> «1200», «tre milioni» -> «3000000», «venti per cento» -> «20%»."""
    pezzi = _RE_TOKEN.findall(testo.lower().replace("’", "'"))
    fuori, i = [], 0
    while i < len(pezzi):
        p = pezzi[i]
        n = _parola(p) if p.isalpha() else None
        dopo = pezzi[i + 2] if i + 2 < len(pezzi) and pezzi[i + 1].isspace() else ""
        per_cento = p == "cento" and len(fuori) >= 2 and fuori[-2] == "per"
        if n is None or per_cento or p in _ARTICOLO and not (p == "sei" and dopo in ("ore", "giorni", "euro", "mesi", "anni", "minuti", "persone", "settimane")) and dopo not in ("per", "percento", "virgola", "più", "piu", "meno", "diviso", "fratto", "milione", "milioni"):
            fuori.append(p)
            i += 1
            continue
        i += 1
        while i + 1 < len(pezzi) and pezzi[i].isspace():   # «mille e duecento», «mille duecento», «cento venti»
            salta = 3 if pezzi[i + 1] == "e" and i + 3 < len(pezzi) else 1
            altro = _parola(pezzi[i + salta]) if pezzi[i + salta].isalpha() else None
            grande = 1000 if n % 1000 == 0 and n else 100 if n % 100 == 0 and n else 0
            if altro is None or not grande or not 0 < altro < grande or pezzi[i + salta] in ("un", "uno", "una"):
                break
            n, i = n + altro, i + salta + 1
        if i + 1 < len(pezzi) and pezzi[i].isspace() and pezzi[i + 1] in ("milioni", "milione", "miliardi", "miliardo"):
            n, i = n * (10 ** 6 if pezzi[i + 1].startswith("milion") else 10 ** 9), i + 2
        scritto = str(n)
        if i + 3 < len(pezzi) and pezzi[i].isspace() and pezzi[i + 1] == "virgola" and pezzi[i + 3].isalpha() and (d := _parola(pezzi[i + 3])) is not None:
            scritto, i = f"{scritto},{d}", i + 4
            if d == 0 and i + 1 < len(pezzi) and pezzi[i].isspace() and pezzi[i + 1].isalpha() and (d := _parola(pezzi[i + 1])) is not None:   # «tre virgola zero cinque»
                scritto, i = f"{scritto}{d}", i + 2
        fuori.append(scritto)
    return _RE_GRANDI.sub(_per_intero, re.sub(r"(?<=\d) virgola (?=\d)", ",", re.sub(r"(?<=\d) *(?:per ?cento\b|%)", "%", "".join(fuori))))


_N = r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})+(?:,\d{1,4})?|\d{1,12}(?:[.,]\d{1,4})?)(?![\d/]|[.,:]\d)"
_EURO = r"(?: ?(?:€|euro\b))?"
_UN = r"(?:il |l'|lo |la |un |uno )?"
_CHIEDE = r"(?:quanto (?:fa|fanno|e|viene|vale|sarebbe|fa(?:nno)? in tutto)|quant'e|calcola\w*|fammi|mi fai|risultato di|conto|somma|dimmi)"
_VOLTE = {"la meta": 1 / 2, "meta": 1 / 2, "il doppio": 2, "il triplo": 3, "il quadruplo": 4}
_DI_QUANTI = {"mezz": 2, "terz": 3, "quart": 4, "quint": 5, "sest": 6, "settim": 7, "ottav": 8, "non": 9, "decim": 10, "ventesim": 20, "centesim": 100}
_SEGNI = {"per": "*", "x": "*", "×": "*", "*": "*", "moltiplicato per": "*", "piu": "+", "+": "+", "meno": "-", "-": "-", "−": "-", "diviso per": "/", "diviso": "/", "fratto": "/", ":": "/", "÷": "/", "/": "/"}
_BELLI = {"*": "×", "/": ":", "+": "+", "-": "−"}
_SEGNO = r"(moltiplicato per|diviso per|diviso|fratto|per|piu|meno|[x×*+−:÷/-])"
_RE_PERCENTO_DI = re.compile(rf"{_N}% (?:di|su|dei|degli|delle|del|della|dello|sul|sui|sulle|sugli|dell'|d') ?(?:€ ?)?{_N}(?!%)")
_RE_SCONTO_SU = re.compile(rf"\b(sconto|ribasso|riduzione|aumento|rincaro|maggiorazione) (?:del |di |pari al )?{_UN}{_N}%.{{1,30}}?\b(?:su|di|da|a) (?:\w+ ){{0,3}}?(?:€ ?)?{_N}(?!%)")
_RE_SCONTATO = re.compile(rf"{_N}{_EURO}[^.?!\d]{{0,40}}?(?:\b(meno|scontat\w+|ribassat\w+|con (?:lo |uno )?sconto|piu|aumentat\w+|rincarat\w+|con (?:l'|un )?aumento)|([-+−])) ?(?:del |dell'|di )?{_UN}{_N}%(?! ?(?:di|del|dei|su|sul|sui) ?(?:€ ?)?\d)")
_RE_IVA = re.compile(rf"{_N}{_EURO} (?:piu |\+ ?)(?:l')?iva\b(?: ?\(?(?:agevolata |ridotta |ordinaria )?(?:al |del |all'|dell')?{_N}%)?")
_RE_CHE_PERCENTUALE = re.compile(rf"\b(?:che|quale|quanto in) percentuale\b[^\d?!.]{{0,20}}{_N}{_EURO} (?:su|di|rispetto a) {_N}|{_N}{_EURO} (?:su|di) {_N}{_EURO}[^\d?!.]{{0,25}}\b(?:in percentuale|che percentuale)")
_RE_PARTE = re.compile(rf"\b(?:({'|'.join(_VOLTE)})|(un|[1-9]) ({'|'.join(_DI_QUANTI)})[oi]) di (?:€ ?)?{_N}(?!%)")
_RE_DIVISO_TRA = re.compile(rf"(?:\b(?:divid|spart)\w+ {_N}{_EURO}|{_N}{_EURO} (?:divis[oaie]|da dividere|dividere|spartit\w+|da spartire)) (?:in|tra|fra) (?:noi )?{_N}(?!%)")
_RE_RADICE = re.compile(rf"\bradice (quadrata |cubica )?di {_N}")
_RE_POTENZA = re.compile(rf"{_N} (al quadrato|al cubo|elevato (?:a|al|alla) \d{{1,2}}(?!\d)|alla (?:seconda|terza|quarta))(?! \w*metr)")
_RE_CATENA = re.compile(rf"{_N}{_EURO}(?: ?{_SEGNO} ?{_N}{_EURO}){{1,12}}(?!%)")
_RE_PASSO = re.compile(rf"{_N}|{_SEGNO}")
_TEMPI = {"second": 1 / 60, "minut": 1, "or": 60, "giorn": 1440, "settiman": 10080}
_RE_IN_TEMPO = re.compile(rf"\bquant[ie] (second|minut|or|giorn|settiman)[ie] (?:sono|fanno|ci sono in|ci stanno in|in|corrispondono a) (?:un |una |un')?{_N}? ?(second|minut|or|giorn|settiman)[ieoa]\b"
                          rf"(?: e (?:(mezz[ao]|un quarto|3 quarti)|{_N}(?: minuti)?))?")

# «6 ore e 45 a 11 euro l'ora»: l'AI, con accanto la scheda sulle pause, toglieva dieci minuti (24/12/2026).
_DI_ORE = rf"{_N} ?(?:ore|ora|h)\b(?:(?: e|,)? (?:(mezz[ao]|un quarto|3 quarti)\b|(\d{{1,2}})(?: ?(?:minuti|min)\b|(?= ?(?:a|x|per|da|quant\w*|che|cosa|mi|ci|alla|in|con)\b|all'|[?!,]|$)))?)?"
_L_ORA = r" ?((?:€|euro) ?)?(?:l'ora|all'ora|ad ora|per ora|per ogni ora|orari[ae]?|[/x] ?(?:h|ora))\b"
_RE_PAGA = (re.compile(rf"{_DI_ORE}[^\d?!.]{{0,40}}?\b(?:a|per|x|da) (?:€ ?)?{_N}{_L_ORA}"), re.compile(rf"{_N}{_L_ORA}[^\d?!]{{0,60}}?{_DI_ORE}"))
_RE_SOLDI = re.compile(r"€|\beuro\b|\b(?:guadagn|prend|pag|dann|lavor)")
_RE_ORE_ATTACCATE = re.compile(r"\b(\d{1,2}) ?h ?(\d{2})\b")
_RE_SOLO_IL_CONTO = re.compile(r"\b(?:quanto|quant'e|quant[ie]|calcola\w*|conto|percentuale|somma)\b")
_RE_NON_SOLO = re.compile(r"\b(?:poss\w+|dev\w+|spett\w+|obblig\w+|legg[ei]|legal\w+|diritt\w+|scad\w+|entro|tass[ae]|nett[oaie]|lord[oaie]|contribut\w+|conviene|giust[oa]|bast\w+|dos[ei]|medicin\w+|perche|come mai)\b")


def solo_un_conto(messaggio: str) -> bool:
    """La domanda chiede solo quanto fa, e il conto l'ha gia' fatto il programma: le schede del manuale accanto confondono e basta."""
    piana = (messaggio or "").lower().translate(str.maketrans("àèéìòù", "aeeiou"))
    return len(piana) <= 300 and bool(_RE_SOLO_IL_CONTO.search(piana)) and not _RE_NON_SOLO.search(piana) and piana.count("?") < 2 and bool(fatti(messaggio))


# «Quanto fa il 20% di 135?»: tutta la domanda e' il conto. Con 27 scritto accanto, a voce un'AI ha detto «venti euro» (24/12/2026).
_RE_PRIMA = re.compile(r"^(?:(?:ehi|ciao|ok|allora|senti|scusa|jack|per favore|mi (?:sai dire|dici|diresti|fai|calcoli)|sai dirmi|dimmi|puoi (?:dirmi|calcolare|calcolarmi)|calcola(?:mi)?|fammi|(?:il )?(?:risultato|conto)(?: di)?|"
                       r"quanto (?:fa|fanno|e|viene|vale|sarebbe|farebbe)|quant'e|qual e|qual'e)[ ,:]+)+")
_CODE = ("per favore", "grazie", "jack", "in totale", "in tutto", "esattamente", "di preciso")
_A_PAROLE = {" × ": " per ", " : ": " diviso ", " + ": " più ", " − ": " meno ", " = ": " fa "}


def risposta(messaggio: str, vocale: bool = False, primo: bool = True) -> str:
    """La risposta gia' pronta, se la domanda e' un conto e basta: sempre giusta e subito. "" se c'e' altro da capire.
    `primo`: e' il primo messaggio della chat. Dopo, «4x5» da solo puo' essere la misura di una stanza."""
    if not isinstance(messaggio, str) or len(messaggio) > 160 or "\n" in messaggio.strip():
        return ""
    t = re.sub(r"\s+", " ", cifre(messaggio).translate(str.maketrans("àèéìòù", "aeeiou"))).strip(" ?!.,=")
    for coda in _CODE * 2:
        t = t.removesuffix(" " + coda).rstrip(" ?!.,=")
    chiede = _RE_PRIMA.match(t)
    t = t[chiede.end():] if chiede else t
    soldi = t.endswith((" euro", "€"))
    t = t.removesuffix("euro").removesuffix("€").rstrip()
    modi = (t, re.sub(r"^(?:il|lo|la|i) |^l'", "", t))
    if not chiede and re.fullmatch(r"\d+(?: ?[-–] ?\d+)+", t):   # «4-4-2», «2-1», «10-12»
        return ""
    if not (chiede or primo) or not any(r.fullmatch(m) for r in (_RE_PERCENTO_DI, _RE_PARTE, _RE_RADICE, _RE_POTENZA, _RE_CATENA) for m in modi) or len(fatto := fatti(messaggio)) != 1:
        return ""
    detto = re.sub(r",(\d)$", r",\g<1>0", fatto[0]) if soldi else fatto[0]
    if vocale:
        for segno, parola in _A_PAROLE.items():
            detto = detto.replace(segno, parola)
    else:
        prima, ultimo = detto.rsplit(" ", 1)
        detto = f"{prima} **{ultimo}**"
    return detto[0].upper() + detto[1:] + (" euro." if soldi else ".")


def _num(t: str) -> float:
    return float(t.replace(".", "").replace(",", ".")) if "," in t or re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+", t) else float(t)


def scritto(v: float, decimali: int = 2) -> str:
    """All'italiana: 1.234,5. Due decimali, o quattro se e' un numero piccolo."""
    if v != v or math.isinf(v):
        return ""
    d = decimali if abs(v) >= 1 or not v else 4 if abs(v) >= 0.001 else min(12, 1 - math.floor(math.log10(abs(v))))   # 0,0000012
    t = f"{round(v + (1e-9 if v >= 0 else -1e-9), d):,.{d}f}".rstrip("0").rstrip(".") if d else f"{v:,.0f}"
    if not t.strip("-0.,"):   # «5 − 5 = -0»
        return "0"
    return t.replace(",", "§").replace(".", ",").replace("§", ".") or "0"


def _circa(v: float) -> str:
    detto = scritto(v)
    return detto if abs(_num(detto.lstrip("-")) - abs(v)) < 1e-6 else f"circa {detto}"


def _paga(ore: str, parte: str | None, minuti: str | None, euro: str) -> list[str]:
    in_piu = {"m": 30, "u": 15, "3": 45}[parte[0]] if parte else int(minuti or 0)
    if in_piu > 59 or not 0 < (quante := _num(ore)) <= 1000:
        return []
    detto = f"{scritto(quante)} ore" + (f" e {in_piu} minuti" if in_piu else "")
    in_ore = f" ({scritto(quante + in_piu / 60, 4)} ore)" if in_piu else ""
    return [f"{detto}{in_ore} a {scritto(_num(euro))} euro l'ora fanno {_circa((quante + in_piu / 60) * _num(euro))} euro"]


# Quello che queste regole non sanno leggere: la nota direbbe un conto sbagliato, e l'AI ha l'ordine di non rifarlo.
_RE_PER_MILLE = re.compile(r"(?i)(?:\b(?:il|del|al|un) |\b(?:l|dell|all)['’])\d+(?:,\d+)? ?per ?mille\b|\bper ?mille (?:di|su|sul|del|dell)|‰")
_RE_COM_ERA = re.compile(r"\b(?:prima|costava|valeva|originale|prezzo pieno|di partenza|senza (?:lo )?sconto|gia scontat\w+)\b")
_RE_PRIMA_DEL_CONTO = re.compile(r"(?:\d ?[:%]|[-−+*×/÷^(]|\b(?:meno|piu|per|diviso|fratto|elevato a(?:lla)?)) ?$")
_RE_DOPO_IL_CONTO = re.compile(r" ?(?:[-−+*×:/÷^)]|(?:meno|piu|per|x|diviso|fratto|elevato|al quadrato|al cubo)\b) ?[\d(a]|,\d|\^")


def fatti(messaggio: str) -> list[str]:
    """I conti gia' fatti, da dare all'AI. [] se la domanda non ne ha."""
    testo = messaggio or ""
    if not 3 <= len(testo) <= 600 or "```" in testo or "http" in testo:
        return []
    t = re.sub(r"\s+", " ", cifre(testo).translate(str.maketrans("àèéìòù", "aeeiou")))
    if not re.search(r"\d", t) or _RE_PER_MILLE.search(testo) or re.search(r"\d ?(?:mila|milion|miliard)", t):
        return []
    note: list[str] = []
    for m in _RE_IVA.finditer(t):
        base, quota = _num(m[1]), _num(m[2]) if m[2] else 22
        note.append(f"{scritto(base)} più IVA al {scritto(quota)}% fa {_circa(base * (1 + quota / 100))} (l'IVA è {_circa(base * quota / 100)})")
    for m in _RE_SCONTO_SU.finditer(t):
        quota, base = _num(m[2]), _num(m[3])
        if 1900 <= base <= 2100 and len(re.findall(_N, t)) > 2:   # «dal gennaio 2027 su 1500 euro»
            continue
        giu = m[1] in ("sconto", "ribasso", "riduzione")
        nome = "lo sconto" if giu else "l'aumento"
        note.append(f"{scritto(base)} con {nome} del {scritto(quota)}% fa {_circa(base * (1 - quota / 100 if giu else 1 + quota / 100))} ({nome} è {_circa(base * quota / 100)})")
    if not note and not _RE_COM_ERA.search(t):
        for m in _RE_SCONTATO.finditer(t):
            base, quota = _num(m[1]), _num(m[4])
            giu = (m[2] or "").startswith(("meno", "scont", "ribass", "con lo sconto", "con uno sconto", "con sconto")) or (m[3] or "") in ("-", "−")
            note.append(f"{scritto(base)} {'meno' if giu else 'più'} il {scritto(quota)}% fa {_circa(base * (1 - quota / 100 if giu else 1 + quota / 100))} (il {scritto(quota)}% è {_circa(base * quota / 100)})")
    if not note:
        for m in _RE_PERCENTO_DI.finditer(t):
            note.append(f"il {scritto(_num(m[1]))}% di {scritto(_num(m[2]))} è {_circa(_num(m[1]) * _num(m[2]) / 100)}")
    if len(re.findall(r"\d%", t)) > max(1, len(note)):   # «20% e poi 10%»: un conto solo dei due non e' la risposta
        note = []
    for m in _RE_CHE_PERCENTUALE.finditer(t):
        a, b = _num(m[1] or m[3]), _num(m[2] or m[4])
        if b:
            note.append(f"{scritto(a)} su {scritto(b)} è il {_circa(a / b * 100)}%".replace("il circa", "circa il"))
    for m in _RE_PARTE.finditer(t):
        quanto = _VOLTE[m[1]] if m[1] else (1 if m[2] == "un" else int(m[2])) / _DI_QUANTI[m[3]]
        note.append(f"{re.sub(r' di [^ ]*$', '', m[0]).replace('la meta', 'meta').replace('meta', 'la metà')} di {scritto(_num(m[4]))} è {_circa(_num(m[4]) * quanto)}")
    for m in _RE_DIVISO_TRA.finditer(t):
        if (parti := _num(m[3])):
            note.append(f"{scritto(_num(m[1] or m[2]))} diviso {scritto(parti)} fa {_circa(_num(m[1] or m[2]) / parti)}")
    for m in _RE_RADICE.finditer(t):
        cubica = (m[1] or "").startswith("cub")
        note.append(f"la radice {'cubica' if cubica else 'quadrata'} di {scritto(_num(m[2]))} è {_circa(round(_num(m[2]) ** (1 / 3 if cubica else 1 / 2), 9))}")
    for m in _RE_POTENZA.finditer(t):
        a = {"al quadrato": 2, "al cubo": 3, "alla seconda": 2, "alla terza": 3, "alla quarta": 4}.get(m[2]) or int(re.search(r"\d+", m[2])[0])
        if _num(m[1]) ** min(a, 60) < 1e15:
            note.append(f"{scritto(_num(m[1]))} elevato alla {a} fa {_circa(_num(m[1]) ** a)}")
    for m in _RE_IN_TEMPO.finditer(t):
        if re.match(r" ?(?:(?:e|,|piu|\+) ?\d|(?:or|giorn|second|settiman|mes)[ieoa]\b)", t[m.end():]):   # «2 giorni e 5 ore»
            continue
        quanto = (_num(m[2]) if m[2] else 1) * _TEMPI[m[3]]
        quanto += {"mezz": 0.5, "un quarto": 0.25, "3 quarti": 0.75}.get(m[4].rstrip("ao") if m[4] and m[4].startswith("mezz") else m[4], 0) * _TEMPI[m[3]] if m[4] else _num(m[5]) if m[5] and m[3] == "or" else 0
        if m[1] != m[3]:
            note.append(f"{re.sub(r'^quant[ie] [a-z]+ (?:sono|fanno|ci sono in|ci stanno in|in|corrispondono a) ', '', m[0])} = {_circa(quanto / _TEMPI[m[1]])} {m[1]}{'e' if m[1] in ('or', 'settiman') else 'i'}")
    con_ore = _RE_ORE_ATTACCATE.sub(r"\1 ore e \2", t)
    di_soldi = bool(_RE_SOLDI.search(t))   # «a 100 all'ora» da solo e' una velocita'
    for m in _RE_PAGA[0].finditer(con_ore):
        note += _paga(m[1], m[2], m[3], m[4]) if m[5] or di_soldi else []
    if not any("l'ora" in n for n in note):
        for m in _RE_PAGA[1].finditer(con_ore):
            note += _paga(m[3], m[4], m[5], m[1]) if m[2] or di_soldi else []
    if not note and (re.search(rf"\b{_CHIEDE}\b", t) or _RE_CATENA.fullmatch(t.strip(" ?!.="))):
        for m in _RE_CATENA.finditer(t):
            if _RE_PRIMA_DEL_CONTO.search(t[:m.start()]) or _RE_DOPO_IL_CONTO.match(t[m.end():]):   # «-5 + 3», «(10-2)*3+1», «100:4+5»: e' un pezzo del conto
                continue
            passi = [(x[1], x[2]) for x in _RE_PASSO.finditer(re.sub(r"€|euro", "", m[0]))]
            conto = " ".join(repr(_num(n)) if n else _SEGNI[s] for n, s in passi)
            fatto = re.search(r"= (-?[\d.e+-]+)$", strumenti.calcola(conto))
            if fatto and abs(float(fatto[1])) < 1e15:
                note.append(f"{' '.join(scritto(_num(n), 4) if n else _BELLI[_SEGNI[s]] for n, s in passi)} = {_circa(float(fatto[1]))}")
    return list(dict.fromkeys(note))[:4]
