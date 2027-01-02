"""Chi nasce, chi muore e chi si sposa in un atto vecchio, e quale atto parla di quale persona (2/1/2027).

Un'AI vera ha dato a Pietro, che in Comune dichiarava la morte del padre, il giorno in cui era morto il padre; ha detto che della zia non c'era l'atto, e c'era; e ha visto un litigio fra due atti che dicevano la stessa cosa.
Le formule degli atti sono sempre quelle: «è comparso…», «è morta…, di anni…, figlia del fu… e della fu…», «una bambina nata ieri da lui e da…», «si sono uniti in matrimonio…».
- leggi(testo, atto):  {"che", "chi": [persona…], "dichiara", "e_suo"}; persona = {"nome", "padre", "madre", "anni", "mesi", "nato", "con"};
- insieme(atti):  le righe che si ricavano mettendo insieme tutti gli atti: le due Caterine distinte dall'eta', di chi non c'e' l'atto di morte, e le nascite che non coincidono.
Nel dubbio non dice niente. Sta sul server."""
from __future__ import annotations

import datetime
import re

from . import date_degli_atti
from .quale_riga import liscio

_PAROLA = r"(?:[DL]['’])?[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{1,24}(?:['’-][A-ZÀ-ÖØ-Þ]?[a-zà-öø-ÿ]{1,24})?"
_NOME = rf"{_PAROLA}(?:\s{_PAROLA}){{1,5}}"   # «Maria Orsola Pedri», «Anna De Santis»: nome e cognome
_FU = r"(?:(?:del|della|di|da)\s)?(?:fu|furono|vivente|defunt[oa]|quondam|q\.)?\s?"
_GENITORI = re.compile(rf"\bfigli[oa]\s{_FU}(?P<p>{_NOME})(?P<in>[^.;]{{0,120}}?)[\s,]e\s(?:di|del|della|da)\s(?:fu\s|defunta\s|vivente\s)?(?P<m>{_NOME})")
_COMPARE = re.compile(rf"(?i:(?:è|e'|sono|si è|si e')\s(?:person[a-z]+mente\s)?(?:comparso|comparsa|presentato|presentata|costituito))(?:\sil\s[a-z]+\b)?(?:\savanti a me)?,?\s(?P<c>{_NOME})")
_MORTO = re.compile(rf"(?i:\b(?:è|e'|era|sia)\s(?:mort[oa]|decedut[oa]|mancat[oa](?:\sai\svivi)?|passat[oa]\sa\smiglior\svita|cessat[oa]\sdi\svivere))(?P<dove>[^.;]{{0,160}}?)[\s,](?P<c>{_NOME})(?=,\s(?:su[oa]|d'|di\s(?:anni|mesi|giorni)|figli|mogli|marit|vedov|nubil|celib|nat[oa]|cont|d['’]anni))")
_ETA = re.compile(r"\b(?:di|d'|dell'eta' di)\s?(?P<che>anni|mesi|giorni)\s(?P<n>[a-z]{2,24}|\d{1,3})\b")
_CHI_E = re.compile(r",\s(?P<s>su[oa]\s(?:padre|madre|figli[oa]|mogli[e]|marito|zi[oa]|nonn[oa]|fratello|sorella|suocer[oa]|cognat[oa]|nipote|cugin[oa]|genero|nuora))\b")
_CON = re.compile(rf"\b(?P<c>vedov[oa]|marito|moglie|coniugat[oa]|sposat[oa])\s(?:di|con|a|del fu|della fu)\s(?P<n>{_NOME})")
_DA_LUI = re.compile(rf"(?i:\bda\slui(?:\sstesso|\sdichiarante)?)(?:\s[a-zà-ÿ]+)?\s(?:ed?|unit[oa]\sin\smatrimonio)\s(?:da|dalla|con)\s(?:sua\smoglie\s|sua\slegittima\smoglie\s|donna\s)?(?P<m>{_NOME})")
_DA_DUE = re.compile(rf"\bnat[oa]\b[^.;]{{0,140}}?\bda\s(?P<p>{_NOME})[^.;]{{0,80}}?[\s,]e\sda\s(?:sua\smoglie\s)?(?P<m>{_NOME})")
_CHIAMATO = re.compile(rf"(?i:\b(?:il\snome|i\snomi|nome|nomi)\s(?:di|del)\s)(?P<n>{_PAROLA}(?:,?\s{_PAROLA}){{0,4}})")
_SPOSI = re.compile(rf"(?i:\b(?:matrimonio|sposati|congiunti|uniti))\b[^.;:]{{0,40}}?[\s,:](?P<a>{_NOME})(?=,)")
_POI = re.compile(rf"[,;]\s(?:e|ed|con)\s(?:la\s[a-z]+\s)?(?P<b>{_NOME})(?=,)")
_COGNOMI = ("de", "di", "del", "della", "dalla", "dal", "da", "lo", "la", "li", "degli", "dei", "delle")


def _testo(t) -> str:
    return re.sub(r"\s+", " ", str(t or "")[:20_000]).replace("’", "'")


def _eta(pezzo: str) -> dict:
    m = _ETA.search(liscio(pezzo))
    n = date_degli_atti._numero(m["n"]) if m else None
    return {m["che"]: n} if n is not None else {}


def _nato(pezzo: str) -> datetime.date | None:
    """«nata a Montalto il dodici di marzo milleottocentosettantaquattro»: il giorno, se c'e' tutto."""
    piano = date_degli_atti._piano(pezzo)
    m = re.search(r"\bnat[oa]\b(?! ieri| stamattina| questa)", piano)
    d = date_degli_atti._INTERA.search(piano[m.start():m.start() + 160]) if m else None
    return date_degli_atti._data(d["g"], d["m"], d["a"]) if d else None


def _persona(nome: str, pezzo: str) -> dict:
    g, c = _GENITORI.search(pezzo), _CON.search(pezzo)
    return {"nome": nome, **({"padre": g["p"], "madre": g["m"]} if g else {}), **_eta(pezzo[:g.start()] if g else pezzo[:200]),
            **({"nato": d} if (d := _nato(pezzo[:g.start()] if g else pezzo[:300])) else {}), **({"con": c["n"]} if c else {})}


def _cognome(nome: str) -> str:
    pp = nome.split()
    return " ".join(pp[-2:] if len(pp) > 2 and pp[-2].lower() in _COGNOMI else pp[-1:])


def leggi(testo, atto: dict | None) -> dict | None:
    """atto: quello di date_degli_atti.leggi. None = non si capisce chi e'."""
    if not atto or not atto.get("che"):
        return None
    t = _testo(testo)
    c = _COMPARE.search(t)
    chi = c["c"] if c else ""
    if atto["che"] == "morte":
        m = _MORTO.search(t)
        if not m:
            return None
        pezzo = t[m.end("c"):m.end("c") + 500]
        suo = _CHI_E.match(pezzo)
        giorni = [d for s, d, _v in atto["giorni"] if date_degli_atti.e_un_ieri(s)]
        morto = _persona(m["c"], pezzo)
        if not morto.get("padre") and chi and (g := _DA_LUI.search(pezzo)):   # «sua figlia, di mesi cinque, nata da lui e da Maria sua moglie»
            morto |= {"padre": chi, "madre": g["m"]}
        return {"che": "morte", "quando": giorni[0] if len(set(giorni)) == 1 else None, "chi": [morto], "dichiara": chi, "e_suo": suo["s"] if suo else ""}
    if atto["che"] == "nascita":
        g, due, nome = _DA_LUI.search(t), _DA_DUE.search(t), _CHIAMATO.search(t)
        padre, madre = (chi, g["m"]) if g and chi else (due["p"], due["m"]) if due else ("", "")
        if not padre or not nome:
            return None
        giorni = [d for s, d, _v in atto["giorni"] if date_degli_atti.e_un_ieri(s)]
        quando = giorni[0] if len(set(giorni)) == 1 else None
        nomi = nome["n"].replace(",", "")
        cognome = _cognome(padre)
        if nomi.split()[-1] == cognome.split()[-1]:
            nomi = nomi[:-len(cognome)].strip() or nomi
        return {"che": "nascita", "quando": quando, "chi": [{"nome": f"{nomi} {cognome}", "padre": padre, "madre": madre, **({"nato": quando} if quando else {})}], "dichiara": chi, "e_suo": ""}
    a = _SPOSI.search(t)
    if not a:
        return None
    resto = t[a.end("a"):a.end("a") + 1500]
    primi = _GENITORI.search(resto)
    b = _POI.search(resto, primi.end() - 1 if primi else 0)
    if not b or not primi or _GENITORI.search(resto[:b.start()], primi.end()):
        return None
    uno, altra = _persona(a["a"], resto[:b.start()]), _persona(b["b"], resto[b.end("b"):])
    return {"che": "matrimonio", "quando": atto["atto"], "chi": [{**uno, "con": altra["nome"]}, {**altra, "con": uno["nome"]}], "dichiara": "", "e_suo": ""}


def _figlio(p: dict) -> str:
    return f", di {p['padre']} e di {p['madre']}" if p.get("padre") else ""


def riga(x: dict) -> str:
    """Una riga per atto, dopo le date."""
    p = x["chi"][0]
    if x["che"] == "morte":
        eta = next((f", di {p[k]} {k}" for k in ("anni", "mesi", "giorni") if p.get(k) is not None), "")
        racconta = f". Lo dichiara {x['dichiara']}, che NON e' chi muore" + (f": chi muore e' «{x['e_suo']}»" if x["e_suo"] else "") if x["dichiara"] else ""
        return f" MUORE {p['nome']}{eta}{_figlio(p)}" + (f", sposato/a con {p['con']}" if p.get("con") else "") + racconta + "."
    if x["che"] == "nascita":
        return f" NASCE {p['nome']}{_figlio(p)}."
    return " SI SPOSANO " + " e ".join(f"{q['nome']} ({_figlio(q)[2:]})" if q.get("padre") else q["nome"] for q in x["chi"]) + "."


def _stessi(a: dict, b: dict) -> bool:
    """Lo stesso nome, e i genitori non dicono il contrario."""
    return liscio(a["nome"]) == liscio(b["nome"]) and all(not a.get(k) or not b.get(k) or liscio(a[k]) == liscio(b[k]) for k in ("padre", "madre"))


def _torna(nato: datetime.date, morto: datetime.date, p: dict) -> bool:
    giorni = (morto - nato).days
    if giorni < 0:
        return False
    if p.get("anni") is not None:
        return abs(giorni / 365.25 - p["anni"] - .5) <= 1.6
    if p.get("mesi") is not None:
        return abs(giorni / 30.4 - p["mesi"] - .5) <= 1.6
    return p.get("giorni") is None or abs(giorni - p["giorni"]) <= 2


def insieme(atti: dict[str, dict]) -> list[str]:
    """atti: {nome del file: quello di leggi()}."""
    nascite = [(f, x["chi"][0], x["quando"]) for f, x in atti.items() if x["che"] == "nascita" and x["quando"]]
    morti = [(f, x["chi"][0], x["quando"]) for f, x in atti.items() if x["che"] == "morte" and x["quando"]]
    nozze = [(f, p, x["quando"]) for f, x in atti.items() if x["che"] == "matrimonio" for p in x["chi"]]
    b, righe, legati = date_degli_atti.bella, [], set()
    for f, p, quando in morti:
        sue = [(g, q, d) for g, q, d in nascite if _stessi(p, q) and _torna(d, quando, p)]
        tutte = [(g, q, d) for g, q, d in nascite if _stessi(p, q)]
        if len(sue) == 1:
            legati.add(sue[0][0])
            altre = [x for x in tutte if x[0] != sue[0][0]]
            righe.append(f"- {p['nome']} morto/a il {b(quando)} («{f}») e' chi e' nato/a il {b(sue[0][2])} («{sue[0][0]}»)" + (f", e non chi e' nato/a il {b(altre[0][2])} («{altre[0][0]}»): lo dice l'eta'" if altre else "") + ".")
    senza = []
    for g, q, d in nascite:
        if g not in legati and not any(_stessi(p, q) for _f, p, _x in morti):
            senza.append(f"{q['nome']} (nato/a il {b(d)})")
    for _g, q, _d in nozze:
        if not any(_stessi(p, q) for _f, p, _x in morti) and not any(_stessi(q, n) for _f, n, _x in nascite) and q["nome"] not in senza:
            senza.append(q["nome"])
    if senza and morti:
        righe.append(f"- Fra questi atti NON c'e' quello della morte di: {', '.join(senza[:20])}. Il giorno in cui sono morti non si sa: non metterci quello di un altro.")
    dette = [(f, p, p["nato"]) for f, x in atti.items() for p in x["chi"] if p.get("nato")]
    visti = set()
    for i, (f, p, d) in enumerate(dette):
        diversi = [(g, d2) for g, q, d2 in dette[i + 1:] if d2 != d and _stessi(p, q) and p.get("padre") and q.get("padre") and not any(g == x and f == y or g == y and f == x for x, y in visti) and abs((d2 - d).days) < 365 * 12]
        for g, d2 in diversi:
            if atti[f]["che"] == atti[g]["che"] == "nascita":   # due fratelli con lo stesso nome
                continue
            if "nascita" in (atti[f]["che"], atti[g]["che"]) and len([1 for _h, q, _d in nascite if _stessi(p, q)]) > 1:
                continue
            visti.add((f, g))
            righe.append(f"- NON COINCIDONO: di {p['nome']} «{f}» dice che e' nato/a il {b(d)}, «{g}» il {b(d2)}. Non scegliere tu, se l'utente non ha detto quale vale: dillo nella risposta.")
    return righe
