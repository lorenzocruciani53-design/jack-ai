"""«Qual è la capitale dell'Australia?», «prefisso di Terni», «+44 di che paese è?», «che provincia è PG?» (1/1/2027).

I dati stanno in luoghi_dati.json. Un nome che non c'e' lo lascia all'AI, e cosi' i paesi con piu' di una capitale o con una capitale non riconosciuta da tutti."""
from __future__ import annotations

import json
import pathlib
import re
from functools import lru_cache

_ALTRI = {"inghilterra": "regno unito", "gran bretagna": "regno unito", "uk": "regno unito", "olanda": "paesi bassi", "usa": "stati uniti", "stati uniti d'america": "stati uniti", "america": "stati uniti", "cechia": "repubblica ceca", "emirati arabi": "emirati arabi uniti", "emirati": "emirati arabi uniti",
          "bosnia": "bosnia ed erzegovina", "bosnia erzegovina": "bosnia ed erzegovina", "macedonia": "macedonia del nord", "santo domingo": "repubblica dominicana", "rwanda": "ruanda", "moldova": "moldavia", "monaco": "principato di monaco", "montecarlo": "principato di monaco", "azerbaijan": "azerbaigian", "kazakhstan": "kazakistan", "federazione russa": "russia"}
_DEL = r"(?:di|del|dello|della|dell'|dei|degli|delle|d'|in|per|x)"
_NOME = r"([a-zà-ÿ][a-zà-ÿ' -]{1,32})"


@lru_cache(maxsize=1)
def _dati() -> dict:
    d = json.loads((pathlib.Path(__file__).parent / "luoghi_dati.json").read_text(encoding="utf-8"))
    nudo = lambda n: re.sub(r"(?i)\A(?:(?:il|lo|la|i|gli|le) |l')", "", n).lower()   # noqa: E731
    return {"stati": {nudo(n): (n, *v) for n, v in d["stati"].items()}, "capitali": {v[0].lower().split(" (")[0]: n for n, v in d["stati"].items() if v[0]},
            "sigle": d["province"], "province": {v[0].lower(): s for s, v in d["province"].items()}, "prefissi": {k.lower(): (k, v) for k, v in d["prefissi"].items()}}


def _stato(x: str):
    x = re.sub(r"(?i)\A(?:(?:il|lo|la|i|gli|le) |l')", "", x.strip().lower())
    return _dati()["stati"].get(_ALTRI.get(x, x))


def _di(n: str) -> str:
    """«dell'Australia», «degli Stati Uniti», «di Cuba»."""
    for a, d in (("l'", "dell'"), ("il ", "del "), ("lo ", "dello "), ("la ", "della "), ("i ", "dei "), ("gli ", "degli "), ("le ", "delle ")):
        if n.startswith(a):
            return d + n[len(a):]
    return "di " + n


def _nella(reg: str) -> str:
    return "nel" if reg in ("Lazio", "Molise") else "nelle" if reg == "Marche" else "in"


def _capitale(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:(?:qual|quale) (?:è|e'|e) |dimmi )?(?:la )?capitale {_DEL} ?{_NOME}", t):
        s = _stato(m[1])
        return "" if not s or not s[1] else f"La capitale {_di(s[0])} è **{s[1]}**" + (", ma governo e parlamento stanno all'Aia." if s[0] == "i Paesi Bassi" else ".")
    if m := re.fullmatch(rf"(?i)(?:di (?:che|quale) (?:stato|paese|nazione) è (?:la )?capitale {_NOME}|{_NOME} (?:di (?:che|quale) (?:stato|paese|nazione) è (?:la )?capitale|è (?:la )?capitale di (?:che|quale) (?:stato|paese|nazione)|(?:è la )?capitale di (?:cosa|dove)))", t):
        x = (m[1] or m[2]).strip().lower()
        n = _dati()["capitali"].get(x)
        return f"**{x.title() if x != 'il cairo' else 'Il Cairo'}** è la capitale {_di(n)}." if n else ""
    return ""


def _prefisso(t: str) -> str:
    if m := re.fullmatch(rf"(?i)(?:(?:qual|quale) (?:è|e'|e) |che |dimmi )?(?:il )?prefisso(?: (?:telefonico|internazionale|telefonico internazionale|nazionale|ha|è))?(?: {_DEL})? ?{_NOME}", t):
        x = m[1].strip().lower()
        if s := _stato(x):
            return f"Il prefisso {_di(s[0])} è **+{s[2]}** (o 00{s[2]})." if s[2] else ""
        if (c := _dati()["prefissi"].get(x)) and "internazionale" not in t.lower():
            return f"Il prefisso di {c[0]} è **{c[1]}**."
        return ""
    if m := re.fullmatch(r"(?i)(?:(?:di (?:che|quale) (?:paese|stato|nazione|città|citta|zona|posto)|di dove|che|da dove (?:chiama|viene)|a (?:che|quale) (?:paese|città|citta|stato) corrisponde|dove è|dov'è|cos'è) (?:è )?(?:il )?)?(?:prefisso|numero col prefisso|numero con prefisso)?(?: è)? ?((?:\+|00)[1-9]\d{0,2}|0\d{1,3})(?: (?:di (?:che|quale) (?:paese|stato|nazione|città|citta|zona) è|di dove è|che prefisso è|è (?:il prefisso )?di (?:dove|che paese|che città|quale città|quale paese)|(?:è )?(?:il )?prefisso di (?:dove|cosa)))?", t):
        if len(t) < 9 or not re.search(r"(?i)prefiss|paese|stato|nazione|citt|dove|zona", t):
            return ""
        if m[1].startswith(("+", "00")):
            n = m[1].lstrip("+0")
            di = [s[0] for s in _dati()["stati"].values() if s[2] == n]
            return f"**{m[1]}** è il prefisso {' e '.join(_di(x) for x in sorted(di, key=lambda x: x != 'gli Stati Uniti'))}." if di and m[1] in ("+" + n, "00" + n) else ""
        posti = [k for k, v in _dati()["prefissi"].values() if v == m[1]]
        capo = [p for p in posti if p.lower() in _dati()["province"]]
        fila = (capo + [p for p in posti if p not in capo])[:5]
        return "" if not posti else f"**{m[1]}** è il prefisso di {fila[0]}." if len(posti) == 1 else f"**{m[1]}** è il prefisso della zona di {', '.join(fila[:-1])} e {fila[-1]}."
    return ""


def _provincia(t: str) -> str:
    d = _dati()
    if m := re.fullmatch(r"(?i)(?:(?:che|quale) (?:provincia|targa) (?:è|ha)|(?:la )?(?:sigla|targa)(?: della provincia)?|provincia(?: con sigla)?|a (?:che|quale) provincia corrisponde(?: la sigla)?|di (?:che|quale) provincia è(?: la (?:sigla|targa))?) \(?([a-z]{2})\)?|(?:la )?(?:sigla |targa |provincia )?\(?([a-z]{2})\)? (?:che|di che|di quale|quale) provincia è", t):
        s = (m[1] or m[2]).upper()
        if s not in d["sigle"] or (m[1] or m[2]).lower() in ("me", "te", "va", "vi", "si", "ne", "li", "le", "mi", "ti") and (m[1] or m[2]).islower():
            return ""
        nome, reg = d["sigle"][s]
        return f"**{s}** è la provincia di **{nome}**, {_nella(reg)} {reg}."
    if m := re.fullmatch(rf"(?i)(?:(?:qual|quale) (?:è|e'|e) |che )?(?:la )?(?:sigla|targa)(?: (?:della |di )?provincia| automobilistica| ha)?(?: {_DEL})? ?{_NOME}", t):
        s = d["province"].get(m[1].strip().lower())
        return f"La sigla di {d['sigle'][s][0]} è **{s}**." if s and re.search(r"(?i)provincia|targa|automobil", t) else ""
    if m := re.fullmatch(rf"(?i)(?:in|di) (?:che|quale) regione (?:è|si trova|sta|stanno) (?:la provincia di )?{_NOME}|{_NOME} (?:in|di) (?:che|quale) regione (?:è|si trova|sta)", t):
        s = d["province"].get((m[1] or m[2]).strip().lower())
        if not s:
            return ""
        reg = d["sigle"][s][1]
        return f"{d['sigle'][s][0]} è {_nella(reg)} **{reg}**."
    return ""


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 90:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    return _capitale(t) or _prefisso(t) or _provincia(t)
