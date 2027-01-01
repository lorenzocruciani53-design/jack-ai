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
            "monete": d["monete"], "lingue": d["lingue"], "viaggio": d["viaggio"], "sigle": d["province"], "province": {v[0].lower(): s for s, v in d["province"].items()}, "prefissi": {k.lower(): (k, v) for k, v in d["prefissi"].items()}}


def _stato(x: str):
    x = re.sub(r"(?i)\A(?:(?:il|lo|la|i|gli|le) |l')", "", x.strip().lower())
    return _dati()["stati"].get(_ALTRI.get(x, x))


def _di(n: str) -> str:
    """«dell'Australia», «degli Stati Uniti», «di Cuba»."""
    for a, d in (("l'", "dell'"), ("il ", "del "), ("lo ", "dello "), ("la ", "della "), ("i ", "dei "), ("gli ", "degli "), ("le ", "delle ")):
        if n.startswith(a):
            return d + n[len(a):]
    return "di " + n


def _in(n: str) -> str:
    """«In Australia», «Negli Stati Uniti», «A Cuba»."""
    for a, d in (("il Principato", "Nel Principato"), ("gli ", "Negli "), ("le ", "Nelle "), ("i ", "Nei "), ("il Regno", "Nel Regno"), ("l'", "In "), ("il ", "In "), ("lo ", "In "), ("la ", "In ")):
        if n.startswith(a):
            return d + n[len(a):]
    return ("In " if n in ("Israele", "Andorra") else "A ") + n


def _moneta_e_lingua(t: str) -> str:
    """«Moneta della Svizzera», «che lingua si parla in Brasile», «in Polonia c'è l'euro?»."""
    if m := re.fullmatch(rf"(?i)(?:(?:qual|quale) (?:è|e'|e) |che |quale |dimmi )?(?:la )?(?:moneta|valuta)(?: ufficiale| nazionale)?(?: (?:si usa|usano|hanno|c'è|ha))?(?: {_DEL}| a)? ?{_NOME}|(?:in|a|nel|nei|negli|nelle) {_NOME} che (?:moneta|valuta|soldi) (?:si usa|si usano|usano|hanno|c'è|ci sono)|che soldi (?:si usano|usano) (?:in|a|nel|nei|negli|nelle) {_NOME}", t):
        s = _stato(m[1] or m[2] or m[3])
        v = s and _dati()["monete"].get(s[0])
        return f"{_in(s[0])} si usa **{' e '.join(v)}**." if v and len(v) > 1 else f"La moneta {_di(s[0])} è {_con_articolo(v[0])}." if v else ""
    if m := re.fullmatch(rf"(?i)(?:in|a|nel|nei|negli|nelle) {_NOME} (?:c'è|hanno|si usa|usano) l'euro|(?:c'è|si usa) l'euro (?:in|a|nel|nei|negli|nelle) {_NOME}", t):
        s = _stato(m[1] or m[2])
        v = s and _dati()["monete"].get(s[0])
        return "" if not v else f"**Sì**, {_in(s[0])[0].lower()}{_in(s[0])[1:]} si usa l'euro." if v == ["euro"] else f"**No**: {_in(s[0])[0].lower()}{_in(s[0])[1:]} si usa {' e '.join(map(_con_articolo, v))}."
    if m := re.fullmatch(rf"(?i)(?:che|quale|quali) lingu[ae] (?:si parlano|si parla|parlano|c'è) (?:in|a|nel|nei|negli|nelle) {_NOME}|(?:(?:qual|quale) (?:è|e'|e) |quali sono )?(?:la |le )?lingu[ae] (?:ufficial[ei] |parlat[ae] |nazional[ei] )?(?:{_DEL}|a|nel|nei|negli|nelle) ?{_NOME}|(?:in|a|nel|nei|negli|nelle) {_NOME} che lingu[ae] (?:si parla|si parlano|parlano)|cosa (?:si parla|parlano) (?:in|a|nel|nei|negli|nelle) {_NOME}", t):
        s = _stato(m[1] or m[2] or m[3] or m[4])
        v = s and _dati()["lingue"].get(s[0])
        if not v:
            return ""
        return f"{_in(s[0])} si parla **{v[0]}**." if len(v) == 1 else f"{_in(s[0])} le lingue ufficiali sono {len(v)}: **{', '.join(v[:-1])} e {v[-1]}**."
    return ""


def _con_articolo(moneta: str) -> str:
    return ("l'" if moneta[0] in "aeiou" else "la " if moneta.split()[0] in _FEMMINILI else "lo " if moneta[0] in "yzź" or moneta[:2] in ("sc", "zł") else "il ") + f"**{moneta}**"


_FEMMINILI = frozenset("corona grivnia lempira lira naira ouguiya pula rufiyaa rupia sterlina".split())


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


@lru_cache(maxsize=1)
def _comuni() -> dict[str, list[tuple[str, str]]]:
    """Ogni comune con la sua provincia (ISTAT); cinque nomi stanno in due province."""
    fuori: dict[str, list[tuple[str, str]]] = {}
    for sigla, nomi in json.loads((pathlib.Path(__file__).parent / "comuni_province.json").read_text(encoding="utf-8")).items():
        if len(sigla) == 2:
            for n in nomi.split("|"):
                fuori.setdefault(n.lower(), []).append((n, sigla))
    return fuori


def _comune(t: str) -> str:
    dove = r"(?:è|si trova|sta|e')"
    m = re.fullmatch(rf"(?i)(?:(?:(?:in|di|a|sotto) )?(?:che|quale) (provincia|regione) {dove}|(?:qual è la |la )?(provincia)(?: {dove})?) (?:di |del |della |dell'|il comune di |la città di )*{_NOME}|{_NOME} (?:{dove} )?(?:in|di|sotto|a) (?:che|quale) (provincia|regione)(?: {dove})?|{_NOME} (provincia)", t)
    if not m:
        return ""
    nome, cosa = (m[3] or m[4] or m[6]).strip().lower(), (m[1] or m[2] or m[5] or m[7]).lower()
    trovati, sigle = _comuni().get({"reggio calabria": "reggio di calabria", "reggio emilia": "reggio nell'emilia"}.get(nome, nome), []), _dati()["sigle"]
    if not trovati or any(sigle[s][1] == "Sardegna" and sigle[s][0].lower() != nome for _n, s in trovati):   # le province sarde stanno cambiando: le fonti non vanno d'accordo
        return ""
    if len(trovati) > 1:
        return f"Ce ne sono due: {trovati[0][0]} in provincia di " + " e una in provincia di ".join(f"**{sigle[s][0]}** ({sigle[s][1]})" for _n, s in trovati) + "."
    n, s = trovati[0]
    if sigle[s][0].lower() == nome:
        return f"{n} è capoluogo della provincia che porta il suo nome (**{s}**), {_nella(sigle[s][1])} {sigle[s][1]}."
    if cosa == "regione":
        return f"{n} è {_nella(sigle[s][1])} **{sigle[s][1]}**, in provincia di {sigle[s][0]}."
    return f"{n} è in provincia di **{sigle[s][0]}** ({s}), {_nella(sigle[s][1])} {sigle[s][1]}."


_FORMA = {"A": "due lame piatte", "B": "due lame piatte e un tondo", "C": "due poli tondi, la spina sottile dei caricatori", "D": "tre poli tondi grossi", "E": "due fori tondi e un perno", "F": "la Schuko, tonda con due fori", "G": "tre poli rettangolari", "H": "tre poli tondi a triangolo",
          "I": "due o tre lame piatte inclinate", "J": "quella svizzera a tre poli", "K": "quella danese a tre poli", "L": "quella italiana a tre poli in fila", "M": "tre poli tondi grossi", "N": "tre poli tondi, quasi in fila", "O": "tre poli tondi"}
_CERCA_PRESE = (r"(?:che|quali|quale|che tipo di) (?:pres[ae]|spin[ae]|corrente|voltaggio|tensione|adattator[ei])(?: elettric\w+| di corrente)? (?:c'è|ci sono|usano|si usa|si usano|serve|mi serve|servono|hanno|ha|bisogna portare|devo portare)|(?:serve|mi serve|ci vuole|devo portare|bisogna portare) (?:un |l')?adattatore|"
                r"(?:il |l')?(?:voltaggio|tensione|adattatore|corrente)(?: elettric\w+| di corrente| da viaggio)?|(?:le |la )?(?:pres[ae]|spin[ae])(?: elettric\w+| di corrente)?|quanti volt (?:ci sono|c'è|hanno)?|com'è la (?:presa|corrente)|come sono le prese")
_A = r"(?:in|a|nel|nei|negli|nelle|nella|per|per il|per la|per l'|per gli|del|della|dell'|di|degli|delle|dei) ?"


def _prese_e_guida(t: str) -> str:
    """«Che adattatore serve in Inghilterra?», «che voltaggio c'è in America?», «in Giappone si guida a sinistra?»."""
    if m := re.fullmatch(rf"(?i)(?:{_CERCA_PRESE}) (?:{_A})?{_NOME}|{_A}{_NOME} (?:{_CERCA_PRESE})", t):
        s = _stato(m[1] or m[2])
        v = s and _dati()["viaggio"].get(s[0], "").split("|")
        if not v or len(v) != 3 or s[0] == "l'Italia":
            return ""
        volt, tipi = v[0].replace("/", " o "), list(v[1])
        dove = _in(s[0])
        entra = [x for x in tipi if x in "CEFJKLNH"]
        quali = " e ".join(f"**{x}** ({_FORMA[x]})" for x in tipi) if len(tipi) <= 3 else "**" + ", ".join(tipi) + "**"
        nota = ("La spina sottile a due poli dei caricatori entra senza niente; per quelle a tre poli italiane serve un adattatore." if entra == tipi else "Una parte delle prese prende la spina sottile a due poli, ma porta un adattatore." if entra else "Serve un adattatore.")
        bassa = int(v[0].split("/")[0]) < 200
        return f"{dove} ci sono **{volt} volt** e prese di tipo {quali}. {nota}" + (" Guarda anche che sul caricatore ci sia scritto «100-240 V»: telefoni e computer di solito ce l'hanno, phon e piastre spesso no." if bassa else "")
    if m := re.fullmatch(rf"(?i)(?:in |a |nel |nei |negli |nelle ){_NOME} (?:si |come si )?(?:guida|guidano)(?: (?:a|sulla|tenendo la))?(?: (?:destra|sinistra))?(?: o (?:a )?(?:destra|sinistra))?|(?:(?:da |su )?(?:che|quale) (?:lato|parte) |dove |come )?(?:si )?(?:guida|guidano)(?: (?:a|sulla|tenendo la) (?:destra|sinistra))?(?: o (?:a )?(?:destra|sinistra))? (?:in|a|nel|nei|negli|nelle) {_NOME}", t):
        s = _stato(re.sub(r"(?i)(?: come)? si\Z", "", m[1] or m[2]))
        lato = (_dati()["viaggio"].get(s[0], "") if s else "")[-1:]
        if not re.search(r"(?i)destra|sinistra|lato|parte", t) or lato not in ("s", "d"):
            return ""
        return f"{_in(s[0])} si guida a **{'sinistra' if lato == 's' else 'destra'}**" + (", col volante a destra." if lato == "s" else ", come in Italia." if s[0] != "l'Italia" else ".")
    return ""


def risposta(testo) -> str:
    if not isinstance(testo, str) or not 6 <= len(testo) <= 90:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    return _capitale(t) or _moneta_e_lingua(t) or _prese_e_guida(t) or _prefisso(t) or _provincia(t) or _comune(t)
