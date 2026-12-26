"""«Un foglio con persona, corso e scadenza, in ordine di scadenza»: le righe in fila le mette il codice (26/12/2026).

Con un'AI vera le sette righe erano giuste e l'ordine no: a mente un elenco di date non lo mette in fila. Qui si guarda che ordine ha chiesto l'utente, qual e' la colonna, e si spostano le righe; la
riga del totale resta in fondo e i numeri progressivi restano 1, 2, 3. Se una data o un numero non si legge, o c'e' una formula in mezzo, non si tocca niente. Solo codice, sul server."""
from __future__ import annotations

import datetime
import re

from . import numeri_in_ordine
from .quale_riga import liscio

_I = re.IGNORECASE
_ART = r"(?:(?:la|il|lo|le|i|gli|the|der|dem|den|el|los|las|o|a|os|as|sua|loro)\s|l['’]\s?|all['’]\s?|d['’]\s?)?"
_ORDINE = re.compile(
    rf"\b(?:(?:in|per)\s(?:ordine|fila)\s(?:(?:de)?crescente\s|inverso\s)?(?:di|per|d['’])\s?|ordin(?:a|ale|ali|alo|ala|ate|ato|ata|ati|are|arle|arli)\s(?:per|in base a(?:l|lla|gli|lle)?)\s|(?:sort(?:ed)?|order(?:ed)?)\sby\s|in\sorder\sof\s|"
    rf"(?:sortiert|geordnet)\snach\s|(?:tri[ée]\w{{0,3}}|class[ée]\w{{0,3}})\spar\s|par\sordre\sde\s|ordenad\w{{1,3}}\spor\s|por\s(?:orden|ordem)\sde\s){_ART}(?P<che>[^\W\d_]{{3,20}}(?:\s(?:di|del|della)\s[^\W\d_]{{3,20}})?)", _I)
_ALFABETICO = re.compile(rf"\b(?:ordine\s|in\s)?(?:alfabetic\w{{1,6}}|alphabetical\w{{0,2}}|alphabetisch\w{{0,2}}|alphab[ée]tique\w{{0,4}}|alfab[ée]tic\w{{1,6}})\b(?:\s(?:order\s)?(?:di|per|by|nach|par|por)\s{_ART}(?P<che>[^\W\d_]{{3,20}}))?", _I)
_CRONOLOGICO = re.compile(r"\bcronologic\w{1,6}\b|\bchronological\w{0,2}\b|\bchronologisch\w{0,2}\b|\bchronologique\w{0,4}\b|\bcronol[óo]gic\w{1,6}\b", _I)
_DAL_AL = re.compile(r"\bdal(?:la|le|l['’])?\s(?:\w{3,14}\s)?(?:più|piu['’]?|meno)\s(?P<come>\w{3,14})\s(?:\w{3,14}\s)?(?:al|alla|alle|all['’])\b", _I)
_DATE_SI = re.compile(r"vecchi|recent|antic|vicin|lontan|prossim", _I)
_SOLDI_SI = re.compile(r"car[oaie]\b|cari\b|costos|econom|alt[oaie]\b|bass[oaie]\b|grand|piccol|pesant|legger", _I)
_INDIETRO = re.compile(r"\bdecrescent|\bdiscendent|\bdescending\b|\babsteigend|\bdécroissant|\bdescendente|\bordine inverso|\bal contrario\b|"
                       r"\b(?:prima|per prim[ie])\s(?:(?:i|le|gli|quell[ie]|quella|quello)\s)?(?:più|piu['’]?)\s(?:recent|nuov|car|costos|alt|grand|lontan)", _I)
_DI_DATA = re.compile(r"(?:dat[ae]|giorn[oi]|tempo|quando|date[ns]?|days?|datum|tag|jours?|fechas?|d[ií]as?)\Z", _I)
_IN_FONDO = re.compile(r"(?i)\s{0,4}(?:total|somma|media\b|gesamt|summe|suma\b|average|sum\b)")
_SU_TUTTE = re.compile(r"=[A-Za-z.]{2,12}\([A-Z]{1,3}\d{1,5}:[A-Z]{1,3}\d{1,5}\)\s*\Z")
_NUMERO = re.compile(r"\s{0,4}[€$£]?\s?(-?\d{1,3}(?:[.' ]\d{3})+(?:,\d{1,4})?|-?\d{1,12}(?:[.,]\d{1,4})?)\s?(?:€|\$|£|euro?|kg|g|km|cm|mm|m|mq|l|litri|ore|h|min|minuti|%|pz|pezzi)?\s{0,4}", _I)
_PERSONE = re.compile(r"(?:cognom|nom[ei]\b|nominativ|person|client|allievo|alliev|alunn|iscritt|soci|titol|name|kunde|nombre|apellido|surname|customer|client)", _I)
_ORA = re.compile(r"(?<!\d)([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d|[./]\d)")


def _vuoto(v) -> bool:
    return v is None or isinstance(v, str) and not v.strip()


def _giorno(v):
    if isinstance(v, datetime.datetime):
        return v
    if isinstance(v, datetime.date):
        return datetime.datetime(v.year, v.month, v.day)
    t = str(v)[:80]
    date = {g for _da, g, _f in numeri_in_ordine._date(t, datetime.date.today())}
    if len(date) != 1 or not re.search(r"\b20\d\d\b|[/.-]\d\d\b(?!\s*:)", t) or isinstance(v, (int, float)):   # senza l'anno non si sa se e' quello passato o quello che viene
        return None
    g, ora = date.pop(), _ORA.search(re.sub(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}", " ", t))
    return datetime.datetime(g.year, g.month, g.day, *(int(x) for x in ora.groups())) if ora else datetime.datetime(g.year, g.month, g.day)


def _numero(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = _NUMERO.fullmatch(str(v)[:60])
    if not m:
        return None
    t = m[1].replace(" ", "").replace("'", "")
    segno, t = (-1, t[1:]) if t.startswith("-") else (1, t)
    return segno * numeri_in_ordine._valore(t)


def voluti(chiesto) -> list[dict]:
    """Gli ordini detti dall'utente: {"che": «scadenza», "tipo": data | numero | testo | "", "indietro": bool}."""
    fuori, testo = [], str(chiesto or "")[:6000]
    for m in _ORDINE.finditer(testo):
        che = liscio(m["che"])
        tipo = "data" if _DI_DATA.match(che) else ""
        fuori.append({"che": "" if tipo == "data" else che, "tipo": tipo, "da": m.start(), "a": m.end()})
    for m in _ALFABETICO.finditer(testo):
        fuori.append({"che": liscio(m["che"] or ""), "tipo": "testo", "da": m.start(), "a": m.end()})
    for m in _CRONOLOGICO.finditer(testo):
        fuori.append({"che": "", "tipo": "data", "da": m.start(), "a": m.end()})
    if not fuori and (m := _DAL_AL.search(testo)) and (tipo := "data" if _DATE_SI.match(m["come"]) else "numero" if _SOLDI_SI.match(m["come"]) else ""):
        fuori.append({"che": "", "tipo": tipo, "da": m.start(), "a": m.end()})
    for o in fuori:
        vicino = testo[max(0, o["da"] - 30):o["a"] + 90]
        o["indietro"] = bool(numeri_in_ordine._ALL_INDIETRO.search(vicino) or _INDIETRO.search(vicino))
    return fuori


def _colonna(testa: list, corpo: list[list], o: dict) -> int | None:
    nomi = [liscio(x) for x in testa]
    piene = lambda i: [r[i] for r in corpo if i < len(r) and not _vuoto(r[i])]  # noqa: E731
    di_tipo = {"data": _giorno, "numero": _numero}.get(o["tipo"])
    if o["che"]:
        uguali = [i for i, n in enumerate(nomi) if n == o["che"]]
        parole = [p[:5] for p in o["che"].split() if len(p) > 3]
        simili = uguali or [i for i, n in enumerate(nomi) if parole and all(any(q.startswith(p) for q in n.split()) for p in parole)]
        if len(simili) == 1:
            return simili[0]
        if o["tipo"] != "testo":
            return None
    if di_tipo:
        buone = [i for i in range(len(nomi)) if (v := piene(i)) and all(di_tipo(x) is not None for x in v) and not (o["tipo"] == "numero" and [_numero(x) for x in v] == list(range(1, len(v) + 1)))]
        return buone[0] if len(buone) == 1 else None
    testi = [i for i in range(len(nomi)) if (v := piene(i)) and all(isinstance(x, str) and _giorno(x) is None and _numero(x) is None for x in v)]
    return next((i for i in testi if _PERSONE.match(nomi[i])), testi[0] if testi else None)


def in_fila(righe, ordini: list[dict]) -> str:
    """Mette in ordine le righe sotto la prima (che sono i nomi delle colonne), dentro alla lista che riceve. "" = non c'era da spostare niente, o non si puo' dire con certezza."""
    if not isinstance(righe, list) or len(righe) < 3 or not all(isinstance(r, list) for r in righe) or not all(isinstance(x, str) and x.strip() for x in righe[0]):
        return ""
    testa, fine = righe[0], len(righe)
    while fine > 1 and (not any(not _vuoto(x) for x in righe[fine - 1]) or any(_IN_FONDO.match(str(x)) or _SU_TUTTE.match(str(x)) for x in righe[fine - 1] if isinstance(x, str))):
        fine -= 1
    if any(str(x).startswith("=") and not _SU_TUTTE.match(str(x)) for r in righe[fine:] for x in r):
        return ""   # «=C2*2»: parla di una riga sola, e quella si sposterebbe
    corpo = righe[1:fine]
    if len(corpo) < 2 or any(sum(not _vuoto(x) for x in r) < 2 or any(str(x).startswith("=") for x in r) for r in corpo):
        return ""   # titoletti in mezzo, o formule che parlano di altre righe
    for o in ordini:
        i = _colonna(testa, corpo, o)
        if i is None:
            continue
        valori = [r[i] if i < len(r) else None for r in corpo]
        pieni = [v for v in valori if not _vuoto(v)]
        come = next((f for f in ((_giorno, _numero) if not o["tipo"] else {"data": (_giorno,), "numero": (_numero,)}.get(o["tipo"], ())) if pieni and all(f(v) is not None for v in pieni)), None)
        if come is None:
            if o["tipo"] in ("data", "numero") or any(_giorno(v) is not None or _numero(v) is not None for v in pieni):
                continue   # qualcuna si legge e qualcuna no
            come = liscio
        ora = [r for r, v in zip(corpo, valori) if not _vuoto(v)]
        fila = sorted(ora, key=lambda r: come(r[i]), reverse=o["indietro"]) + [r for r, v in zip(corpo, valori) if _vuoto(v)]
        if fila == corpo:
            return ""
        contate = [n for n in range(len(testa)) if n != i and [_numero(r[n]) if n < len(r) else None for r in corpo] == list(range(1, len(corpo) + 1))]
        fila = [[(corpo[k][n] if n in contate else x) for n, x in enumerate(r)] for k, r in enumerate(fila)]
        righe[1:fine] = fila
        return str(testa[i]).strip()[:60]
    return ""


def nel_documento(argomenti: dict, chiesto) -> str:
    """Per crea_file: tutte le tabelle che ci sono dentro. Torna che cosa dire all'AI, "" = niente."""
    if not (ordini := voluti(chiesto)):
        return ""
    lista = lambda x: x if isinstance(x, list) else []  # noqa: E731
    tabelle = [f.get("righe") for f in lista(argomenti.get("fogli")) if isinstance(f, dict)] + [argomenti.get("tabella")]
    tabelle += [s.get("tabella") for s in lista(argomenti.get("sezioni")) if isinstance(s, dict)]
    fatte = list(dict.fromkeys(x for t in tabelle if (x := in_fila(t, ordini))))
    return f" Le righe le ho messe io in ordine di {', '.join(f'«{x}»' for x in fatte)}, come ha chiesto l'utente: non rifare il file per quello." if fatte else ""
