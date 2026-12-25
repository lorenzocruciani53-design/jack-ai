"""Il contenuto di un documento, comunque lo scriva un'AI (25/12/2026). «Fammi un Excel con le ricevute»: la tabella arrivava come testo («Data,Negozio,Importo» e sotto le righe) al posto delle
liste; Jack rispondeva «servono le righe», l'AI ripeteva la stessa chiamata altre tre volte, e se ne andava mezzo minuto. Qui si capisce da soli: testo coi separatori, tabella col segno |,
righe coi nomi delle colonne, intestazioni a parte, una scheda per ogni riga, dati messi sotto un altro nome."""
from __future__ import annotations

import csv
import re

MAX_RIGHE = 2000
_I = re.IGNORECASE
_RIGHE = ("righe", "rows", "dati", "data", "valori", "values", "celle", "tabella", "table", "contenuto", "content", "testo", "text")
_COLONNE = ("colonne", "intestazioni", "intestazione", "columns", "headers", "header")
_NOMI = ("nome", "titolo", "name", "title", "heading")
_PUNTI = ("punti", "elenco", "voci", "items", "bullets", "list")
_TESTI = ("testo", "contenuto", "content", "text", "corpo", "body", "paragrafi", "paragrafo", "paragraphs", "righe", "lines")
_LINEA = re.compile(r"^[\s|:+=_-]{3,}$")   # |---|---|
_CENTESIMI, _INTERI = re.compile(r"\d{1,2}(?:\s?(?:€|euro|eur|%))?", _I), re.compile(r"(?:€\s?)?-?\d{1,3}(?:\.?\d{3}){0,5}")
_COPPIA = re.compile(r"^(?:[-•*]\s{1,3})?\*{0,2}([^:*|]{1,40})\*{0,2}:\*{0,2}\s{1,5}(\S.{0,300})$")


def _pieno(v) -> bool:
    return v not in (None, "", [], {})


def _spezza(riga: str, sep: str) -> list[str]:
    if sep == "|":
        return [c.strip().strip("*").strip() for c in riga.strip().strip("|").split("|")]
    try:
        return [c.strip() for c in next(csv.reader([riga], delimiter=sep, skipinitialspace=True), [])]
    except csv.Error:
        return [c.strip() for c in riga.split(sep)]


def _centesimi(celle: list[str], quante: int) -> list[str]:
    """«14/12/2026, Vivaio, 132,75»: la virgola dei centesimi non e' una colonna in piu'."""
    while len(celle) > quante:
        k = next((i for i in range(len(celle) - 1, 0, -1) if _CENTESIMI.fullmatch(celle[i]) and _INTERI.fullmatch(celle[i - 1])), 0)
        if not k:
            break
        celle = [*celle[:k - 1], f"{celle[k - 1]},{celle[k]}", *celle[k + 1:]]
    return celle


def dal_testo(testo) -> list[list]:
    """Le righe di una tabella scritta come testo, la prima coi nomi delle colonne. [] = non e' una tabella."""
    voci = [r.strip() for r in str(testo or "")[:400_000].replace("\r", "\n").split("\n")]
    voci = [r for r in voci if r and not r.startswith("```") and not _LINEA.match(r[:300])][:MAX_RIGHE]
    for sep in ("\t", "|", ";", ","):
        da = next((i for i, r in enumerate(voci[:3]) if len(_spezza(r, sep)) > 1), None)   # sopra ci puo' stare il titolo
        if da is None:
            continue
        testa, corpo = _spezza(voci[da], sep), [_spezza(r, sep) for r in voci[da + 1:]]
        if sep == ",":
            corpo = [_centesimi(c, len(testa)) for c in corpo]
        if corpo and sum(len(c) == len(testa) for c in corpo) >= max(1, len(corpo) - 2):   # in fondo ci puo' stare un totale
            return [testa, *corpo]
    return []


def righe(dato) -> list[list]:
    """Le righe di una tabella: liste, testo coi separatori, o un oggetto per ogni riga («{"Data": …, "Negozio": …}»)."""
    if isinstance(dato, str):
        return dal_testo(dato)
    if isinstance(dato, dict):
        dentro = next((dato[k] for k in _RIGHE if _pieno(dato.get(k))), None)
        if dentro is not None:
            return righe(dentro)
        if dato and all(isinstance(v, list) for v in dato.values()):   # una lista per ogni colonna
            lungo = min(MAX_RIGHE, max(map(len, dato.values())))
            return [[str(k) for k in dato], *[[v[i] if i < len(v) else "" for v in dato.values()] for i in range(lungo)]]
        return []
    if not isinstance(dato, list) or not dato:
        return []
    if all(isinstance(r, dict) for r in dato):
        nomi = list(dict.fromkeys(str(k) for r in dato[:MAX_RIGHE] for k in r))
        return [nomi, *[[r.get(k, "") for k in nomi] for r in dato[:MAX_RIGHE]]]
    if all(isinstance(r, str) for r in dato):
        return dal_testo("\n".join(dato)) or [[r] for r in dato]
    return [r for r in dato if isinstance(r, list)]


def fogli(dato) -> list[dict]:
    """[{"nome", "righe"}], qualunque cosa ci sia al posto di «fogli»."""
    if isinstance(dato, str):
        dato = [{"righe": dato}]
    elif isinstance(dato, dict):
        dato = [dato] if any(k in dato for k in _RIGHE) else [{"nome": k, "righe": v} for k, v in dato.items()]
    if not isinstance(dato, list) or not dato:
        return []
    if all(isinstance(r, (list, str)) for r in dato) or all(isinstance(r, dict) and not any(k in r for k in (*_RIGHE, *_COLONNE)) for r in dato):
        dato = [{"righe": dato}]   # le righe messe direttamente al posto dei fogli
    fuori = []
    for f in dato:
        if not isinstance(f, dict):
            continue
        sue, testa = righe(next((f[k] for k in _RIGHE if _pieno(f.get(k))), None)), next((f[k] for k in _COLONNE if _pieno(f.get(k))), None)
        if isinstance(testa, str):
            testa = next((_spezza(testa, s) for s in ("\t", "|", ";", ",") if s in testa), [testa])
        if isinstance(testa, list) and [str(x) for x in testa] != [str(x) for x in (sue[:1] or [[]])[0]]:
            sue = [testa, *sue]
        if sue:
            fuori.append({"nome": next((str(f[k]) for k in _NOMI if _pieno(f.get(k))), ""), "righe": sue})
    return fuori


def _a_parole(valore, punti: bool = False) -> str:
    if isinstance(valore, list):
        return "\n".join(("- " if punti else "") + _a_parole(v) for v in valore if _pieno(v))
    if isinstance(valore, dict):
        return "\n".join(f"{k}: {_a_parole(v)}" for k, v in valore.items() if _pieno(v))
    return "" if valore is None else str(valore)


def parti(dato) -> list[dict]:
    """[{"titolo", "testo"}]: le parti di un documento, anche se sono un testo solo o hanno i nomi di un'altra lingua."""
    fuori = []
    for s in dato if isinstance(dato, list) else [dato] if isinstance(dato, (str, dict)) and dato else []:
        if isinstance(s, dict):
            titolo = next((k for k in ("titolo", *_NOMI) if isinstance(s.get(k), str)), "")
            pezzi = [_a_parole(s[k], k in _PUNTI) for k in (*_TESTI, *_PUNTI) if _pieno(s.get(k))]
            if not pezzi:
                pezzi = [_a_parole(v) for k, v in s.items() if k != titolo and _pieno(v)]
            fuori.append({"titolo": s.get(titolo) or "", "testo": "\n".join(pezzi)})
        elif isinstance(s, (str, int, float, list)):
            fuori.append({"titolo": "", "testo": _a_parole(s)})
    return fuori


def _schede(testo: str) -> dict:
    """«Data: 14/12/2026», «Negozio: Vivaio», «Importo: 132,75», una sotto l'altra: i dati di una riga sola."""
    voci = [r.strip() for r in testo.splitlines() if r.strip()]
    trovate = [m.groups() for r in voci if (m := _COPPIA.match(r))]
    return {k.strip(): v.strip().strip("*") for k, v in trovate} if len(trovate) > 1 and len(trovate) >= len(voci) - 1 else {}


def dalle_parti(dato, titolo: str = "") -> list[dict]:
    """I fogli di un Excel il cui contenuto e' arrivato come parti di un testo: le tabelle che ci sono, o una scheda per riga, o una voce per riga."""
    pezzi = parti(dato)
    if trovati := [{"nome": p["titolo"] or titolo, "righe": r} for p in pezzi if (r := dal_testo(p["testo"]))]:
        return trovati
    schede = [s for p in pezzi for blocco in re.split(r"\n\s{0,20}\n", p["testo"]) if (s := _schede(blocco))]
    if len(schede) > 1 and len(set(schede[0]).intersection(*schede)) > 1:
        return [{"nome": titolo, "righe": righe(schede)}]
    if len(schede) == 1:
        return [{"nome": titolo, "righe": [["Voce", "Valore"], *map(list, schede[0].items())]}]
    voci = [re.sub(r"^(?:[-•*]|\d{1,3}[.)])\s{1,5}", "", r.strip()) for p in pezzi for r in p["testo"].splitlines() if r.strip()]
    return [{"nome": titolo, "righe": [[titolo or "Voce"], *[[v] for v in voci]]}] if len(voci) > 1 and all(len(v) <= 80 for v in voci) else []


_DI_CREA_FILE = {"formato", "titolo", "sezioni", "tabella", "fogli", "in", "cartella", "file", "nome", "spiegazione"}


def sistemati(argomenti: dict, excel: bool) -> dict:
    """I dati di crea_file, col contenuto rimesso al posto giusto se era sotto un altro nome («contenuto», «testo», «dati», «colonne»)."""
    a = dict(argomenti)
    altri = {str(k): v for k, v in a.items() if k not in _DI_CREA_FILE and _pieno(v)}
    if not altri or any(_pieno(a.get(k)) for k in ("sezioni", "fogli")) or _pieno(a.get("tabella")) and not any(k in altri for k in _COLONNE):
        return a
    if excel or _pieno(a.get("tabella")):
        suoi = fogli([{"nome": str(a.get("titolo") or ""), **altri, **({"righe": a["tabella"]} if _pieno(a.get("tabella")) else {})}])
        return {**a, "fogli": suoi} if excel and suoi else {**a, "tabella": suoi[0]["righe"]} if suoi else {**a, "sezioni": parti(list(altri.values()))}
    sue = [x for v in altri.values() if isinstance(v, list) and any(isinstance(y, dict) for y in v) for x in parti(v)]   # «contenuto»: [{"titolo": …, "testo": …}]
    resto = {k: v for k, v in altri.items() if not (isinstance(v, list) and any(isinstance(y, dict) for y in v))}
    return {**a, "sezioni": [*(parti([{"titolo": "", **resto}]) if resto else []), *sue]}


COME_SI_FA = ("Per un foglio Excel servono le righe. Rifai la chiamata cosi': «fogli»: [{\"nome\": \"Foglio 1\", \"righe\": [[\"Data\", \"Negozio\", \"Importo\"], [\"14/12/2026\", \"Vivaio Verdi\", 132.75]]}], "
              "con una lista per ogni riga: la prima coi nomi delle colonne, poi i dati veri, i numeri scritti come numeri.")
