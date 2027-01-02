"""«Me lo riempi tu?», e l'AI scriveva una casella per volta (2/1/2027).

Provando Jack con un'AI vera: il modulo della conta aveva 12 righe e 4 colonne, e ogni numero era una chiamata. A meta' e' arrivata al limite dei passaggi, e ha risposto «tutto inserito» con una tabella giusta: nel foglio cinque righe erano vuote.
- segna():  che cosa c'e' scritto adesso, riga per riga: lo dice il PC quando rilegge;
- fermo():  alla quarta casella da sola nello stesso foglio: le altre tutte insieme, in una chiamata. Una volta sola;
- manca():  ha finito, e nelle colonne che ha riempito restano delle caselle vuote;
- verita(): e se lo dice lo stesso, in fondo c'e' quali.
Se l'utente ha detto di lasciarne qualcuna vuota, niente. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from . import conti_a_programma, ordine_chiesto
from .quale_riga import liscio

DI_FILA = 3
_TUTTO = re.compile(r"\b(?:riemp\w*|compil\w*|complet\w*|finisci\w*|fill (?:it |this )?(?:in|out)|modul[oi])\b")
_VUOTE_APPOSTA = re.compile(r"\b(?:vuot[aeio]|in bianco|solo (?:dove|se|quell[aeio]|chi|le|i|gli|la|il)|dove (?:sai|sei sicur|si e' sicur|puoi|c'e')|se (?:non )?(?:sei|lo sai|ci sono|c'e')|leave .{0,20}(?:blank|empty))\b")
_RIGA = re.compile(r"(?m)^(?:- riga \d+(?:, com'era)?|  adesso): (.+)$")
_DA_SALTARE = re.compile(r"\b(?:total\w*|somma|media|altr[aeio]|note|firma|data|scriv\w+|eventual\w+|other)\b")


def _corto(f) -> str:
    return liscio(re.split(r"[\\/]", str((f[0] if f else "") if isinstance(f, list) else f or ""))[-1])


def _nome(r: dict):
    """La prima casella con delle parole, o il primo valore: e' il nome della riga."""
    return next((str(v).strip() for v in r.values() if isinstance(v, str) and re.search(r"[^\W\d_]{2}", v)), None) or next((str(v).strip() for v in r.values() if v is not None and str(v).strip()), "")


def segna(stato: dict, a: dict, esito: dict) -> None:
    if a.get("che") not in ("scrivi", "compila") or not isinstance(esito, dict) or not int(esito.get("quanti") or 0):
        if a.get("che") not in (None, "guarda"):   # righe spostate, tolte, aggiunte: quello di prima non vale piu'
            (stato.get("una_casella") or {}).pop(_corto(a.get("file")), None)
        return
    c = stato.setdefault("una_casella", {}).setdefault(_corto(a.get("file")), {"righe": {}, "quante": 0, "sole": 0, "foglio": ""})
    c["sole"] = c["sole"] + 1 if a["che"] == "scrivi" and not a.get("tutte") else 0
    testo = str(esito.get("testo") or "")[:60_000]
    if m := re.search(r"foglio «([^»\n]{1,60})»", testo):
        c["foglio"] = m[1]
    for riga in _RIGA.findall(testo)[:400]:
        r = {k.strip(): v.strip() for p in riga.split(" | ") if ": " in p for k, v in [p.split(": ", 1)]}
        if nome := _nome(r):
            c["righe"][liscio(nome)] = r
    c["quante"] += 1 if a["che"] == "scrivi" else len(a.get("righe") or ()) if isinstance(a.get("righe"), list) else 1


def _adesso(c: dict, testo) -> tuple[list[str], list[tuple[str, dict]]] | None:
    """(le colonne, [(nome, riga)]): quello che c'era, con sopra quello che ha scritto."""
    tutte = conti_a_programma.tabelle(testo)
    righe = next((rr for n, rr in tutte.items() if liscio(n).strip() == liscio(c["foglio"]).strip()), None) or (next(iter(tutte.values())) if len(tutte) == 1 else None)
    if not righe or len(righe) > 400:
        return None
    fuori = []
    for r in righe:
        r = {str(k): v for k, v in r.items()}
        if not (nome := _nome(r)):
            continue
        fuori.append((nome, {**r, **{k: v for k, v in (c["righe"].get(liscio(nome)) or {}).items() if k in r}}))
    return [str(k) for k in righe[0]], fuori


def _vuote(c: dict, testo) -> dict[str, list[str]]:
    """{riga: le colonne vuote}: solo fra le colonne che ha riempito lui in almeno due righe, e dove la riga ha un nome suo."""
    if not (t := _adesso(c, testo)):
        return {}
    colonne, righe = t
    sue = [k for k in colonne if sum(k in r and not ordine_chiesto._vuoto(r.get(k)) for r in c["righe"].values()) >= 2 and any(ordine_chiesto._vuoto(r.get(k)) for _n, r in righe)]
    fuori = {n: v for n, r in righe if not _DA_SALTARE.search(liscio(n)) and len(n) < 60 and (v := [k for k in sue if ordine_chiesto._vuoto(r.get(k))])}
    return fuori if len(righe) >= 3 else {}


def _testo_di(stato: dict, file: str) -> str:
    for dove in ("testi_per_il_file", "documenti_letti"):
        for d, t in (stato.get(dove) or {}).items():
            if _corto(d) == file or _corto(d).rpartition(".")[0] == file.rpartition(".")[0]:
                return str(t or "")
    return ""


def fermo(stato: dict, a: dict, chiesto) -> str:
    """Sta per scrivere la quarta casella da sola."""
    file = _corto(a.get("file"))
    c = (stato.get("una_casella") or {}).get(file)
    if a.get("che") != "scrivi" or a.get("tutte") or not c or c["sole"] < DI_FILA or c.get("detto") or not (t := _adesso(c, _testo_di(stato, file))):
        return ""
    c["detto"] = True
    colonne, righe = t
    usate = {k for r in c["righe"].values() for k, v in r.items() if k in colonne and not ordine_chiesto._vuoto(v)} | {k for k in colonne if liscio(k).strip() == liscio(str(a.get("colonna") or "")).strip()}
    chiave = next((k for k in colonne if all(not ordine_chiesto._vuoto(r.get(k)) for _n, r in righe)), colonne[0])
    dopo = colonne.index(chiave) + 1
    aperte = [(n, v) for n, r in righe if not re.search(r"\b(?:total\w*|somma|media)\b", liscio(n)) and (v := [k for k in colonne[dopo:] if (k in usate or not _VUOTE_APPOSTA.search(liscio(str(chiesto or "")))) and ordine_chiesto._vuoto(r.get(k))])]
    if len(aperte) < 2:
        return ""
    esempio = {"file": a.get("file"), "foglio": c["foglio"], "che": "compila", "righe": [{chiave: aperte[0][0], **{k: "il suo valore" for k in aperte[0][1][:4]}}]}
    return ("NON SCRITTO ANCORA: una casella per volta i passaggi finiscono prima del foglio. Le caselle che vanno riempite scrivile TUTTE in una chiamata sola, una voce in «righe» per ogni riga (anche gli zeri): pc_foglio "
            + json.dumps(esempio, ensure_ascii=False, default=str) + ". Ancora vuote: " + "; ".join(f"{n}: {', '.join(v)}" for n, v in aperte[:60]) + ". Quelle che devono restare vuote lasciale fuori.")


def _rimaste(stato: dict, risposta, chiesto) -> tuple[str, dict[str, list[str]]]:
    """Le caselle vuote che dovevano essere piene: lo dice la richiesta («riempimi il modulo»), o la risposta che quei numeri li racconta."""
    piano, detto = liscio(str(chiesto or "")[:6000]).replace("’", "'"), liscio(str(risposta or "")[:20_000])
    if _VUOTE_APPOSTA.search(piano):
        return "", {}
    for file, c in (stato.get("una_casella") or {}).items():
        if c["quante"] < 3 or not (vuote := _vuote(c, _testo_di(stato, file))):
            continue
        raccontate = [n for n in vuote if re.search(rf"(?m)^\s*\|?[\s*-]*{re.escape(liscio(n))}[*\s]*(?:\||:|–|-).*\d", detto)]
        if _TUTTO.search(piano) and len(vuote) <= 40 or len(raccontate) >= 1:
            return file, vuote if _TUTTO.search(piano) else {n: vuote[n] for n in raccontate}
    return "", {}


def manca(stato: dict, risposta, chiesto) -> str:
    file, vuote = _rimaste(stato, risposta, chiesto)
    if not vuote or stato.get("caselle_rimaste"):
        return ""
    stato["caselle_rimaste"] = True
    c = stato["una_casella"][file]
    return (f"Nel foglio «{c['foglio'] or file}» restano vuote delle caselle nelle colonne che hai riempito: " + "; ".join(f"{n}: {', '.join(v)}" for n, v in list(vuote.items())[:60])
            + ". Scrivile adesso TUTTE in una chiamata sola (pc_foglio, «che»: \"compila\", una voce in «righe» per ogni riga, anche gli zeri). Se qualcuna deve restare vuota, dillo all'utente, e perche'. Non dire che ci sono gia'.")


def verita(stato: dict, risposta, chiesto) -> str:
    """Gliel'ha detto il controllo, e sono vuote lo stesso. "" = niente da aggiungere."""
    if not stato.get("caselle_rimaste") or not isinstance(risposta, str):
        return ""
    file, vuote = _rimaste(stato, risposta, chiesto)
    if not vuote or re.search(r"\bvuot[aeio]\b|\bin bianco\b", liscio(risposta)):
        return ""
    per_colonna: dict[str, list[str]] = {}
    for n, v in vuote.items():
        for k in v:
            per_colonna.setdefault(k, []).append(n)
    return f"Attenzione: nel foglio «{file.rpartition('.')[0] or file}» queste caselle sono ancora vuote: " + "; ".join(f"{k} ({', '.join(v[:20])})" for k, v in per_colonna.items()) + "."
