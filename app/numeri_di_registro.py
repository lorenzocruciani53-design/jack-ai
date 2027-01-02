"""Il registro che va avanti coi numeri: la lettera che c'e' gia' non si riscrive, e i numeri seguono la data (2/1/2027).

Sette scansioni da mettere nel protocollo, con un'AI vera: una era gia' la n. 208 ed e' tornata dentro come 212, e le altre erano numerate a caso (la 209 del 18, la 210 del 16). «In ordine di arrivo» l'aveva chiesto.
- fermo(stato, a, chiesto):  prima di aggiungere le righe. Se il foglio ha una colonna di numeri in fila, una riga uguale a una che c'e' (numero a parte) si dice qual e'; e se le righe del foglio vanno in ordine di data, anche
  le nuove, coi numeri di seguito. Una volta sola, con le righe giuste gia' pronte: la stessa chiamata ripetuta passa.
- nomi(stato, a):  «metti il numero di protocollo davanti al nome dei PDF»: il numero di ognuno e' quello della riga che parla di lui (mittente e oggetto scritti dentro al documento), non quello dell'elenco dei file.
Nel dubbio tace: due caffe' uguali lo stesso giorno senza numero, date che non si leggono, un ordine diverso detto dall'utente. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import conti_a_programma, dentro_i_documenti, di_chi_e, pronti_fogli
from .quale_riga import liscio

_ALTRO_ORDINE = re.compile(r"\b(?:in ordine (?:alfabetic\w|d[i']\s?(?!arriv|data|tempo|timbr|consegn|ricev)\w+)|nell'ordine (?:in cui|che)|cosi' come (?:te )?l\w* (?:ho|dico)|dal(?:la)? piu' (?:recent|nuov|car|grand)\w+|by (?:name|amount))")
_PICCOLE = frozenset("il lo la l i gli le un uno una di d a da in con su per tra fra del dello della dell dei degli delle al allo alla all ai agli alle dal dalla nel nella sul sulla e ed o che the of and for to".split())


def _n(v) -> str:
    return " ".join(liscio(str(v if v is not None else "")).split())


def _giorno(v) -> datetime.date | None:
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    s = str(v or "").strip()
    try:
        if m := re.fullmatch(r"(20\d\d)-(\d\d)-(\d\d)(?:[ T][\d:.]{4,15})?", s):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d|\d\d)", s):
            return datetime.date(int(m[3]) + (2000 if len(m[3]) == 2 else 0), int(m[2]), int(m[1]))
    except ValueError:
        pass
    return None


def _intero(v) -> int | None:
    if isinstance(v, bool) or v is None:
        return None
    s = str(v).strip()
    return int(float(s)) if re.fullmatch(r"\d{1,7}(?:\.0)?", s) else None


def _parole(v) -> frozenset:
    return frozenset(re.findall(r"[^\W_]+", _n(v))) - _PICCOLE


def _stessa(nuova: dict, vecchia: dict, colonne: list[str]) -> bool:
    """La stessa cosa registrata: la data uguale, e quello che c'e' scritto pure (l'oggetto puo' essere detto con una parola in meno)."""
    uguali, date = 0, 0
    for c in colonne:
        n, v = nuova.get(c), vecchia.get(c)
        if not _n(n) or not _n(v) or _n(v) == "(vuota)":
            continue
        if (g := _giorno(n)) or _giorno(v):
            if g != _giorno(v):
                return False
            date += 1
            continue
        if _n(n) == _n(v):
            uguali += 1
            continue
        a, b = _parole(n), _parole(v)
        if re.findall(r"\d+", _n(n)) != re.findall(r"\d+", _n(v)) or min(len(a), len(b)) < 2 or not (a <= b or b <= a) or min(len(a), len(b)) * 2 < max(len(a), len(b)):
            return False
        uguali += 1
    return date > 0 and uguali >= 2


def _file(a: dict) -> str:
    file = a.get("file")
    return re.split(r"[\\/]", str(file[0] if isinstance(file, list) and file else file or ""))[-1].lower()


def _tabella(stato: dict, a: dict) -> list[dict]:
    file = _file(a)
    testo = next((t for d, t in reversed(dentro_i_documenti.interi(stato).items()) if file and re.split(r"[\\/]", d)[-1].lower() in (file, file + ".xlsx")), None)
    tt = conti_a_programma.tabelle(testo) if testo else {}
    if suo := _n(a.get("foglio")):
        return next((rr for n, rr in tt.items() if _n(n) == suo), [])
    nuovi = {_n(k) for r in a["righe"] if isinstance(r, dict) for k in r}
    return max((rr for rr in tt.values() if rr), key=lambda rr: len(nuovi & {_n(k) for k in rr[0]}), default=[])


def _in_fila(righe: list[dict]) -> str:
    """La colonna dei numeri che vanno avanti di uno in uno fino all'ultima riga."""
    for c in righe[0]:
        nn = [_intero(r.get(c)) for r in righe[-12:]]
        if len(nn) > 2 and None not in nn and all(b - a == 1 for a, b in zip(nn, nn[1:])):
            return c
    return ""


def _vuota(v) -> bool:
    return not _n(v) or _n(v) == "(vuota)"


def sono_le_sue(stato: dict, a: dict, chiesto) -> dict:
    """«Scrivici di chi sono», e l'AI rimandava tutte le righe del foglio come nuove, con le caselle vuote riempite: e' «compila», non «aggiungi». Fermata, le scriveva una per volta fino al limite dei passaggi (2/1/2027). Solo se ogni riga c'e' gia', uguale in tutto, e di nuovo ha solo caselle vuote."""
    if a.get("che") != "aggiungi" or not isinstance(a.get("righe"), list) or not 0 < len(a["righe"]) <= 100 or not all(isinstance(r, dict) and r for r in a["righe"]) or pronti_fogli.di_nuovo(chiesto) or not (righe := _tabella(stato, a)) or len(righe) < 3 or not (numero := _in_fila(righe)):
        return a
    vere, per_numero, pronte = {_n(c): c for c in righe[0]}, {_intero(v[numero]): v for v in righe}, []
    for r in a["righe"]:
        r = {vere.get(_n(k), k): v for k, v in r.items()}
        sua = per_numero.get(_intero(r.get(numero)))
        if not sua or any(k not in sua for k in r):
            return a
        nuove = {c: v for c, v in r.items() if c != numero and not _vuota(v) and _vuota(sua[c])}
        scritte = [c for c, v in r.items() if c != numero and not _vuota(v) and not _vuota(sua[c])]
        if len(scritte) < 2 or any(_giorno(r[c]) != _giorno(sua[c]) if _giorno(sua[c]) else _n(r[c]) != _n(sua[c]) for c in scritte):
            return a
        if nuove:
            pronte.append({numero: str(sua[numero]), **nuove})
    return {**a, "che": "compila", "righe": pronte, "solo_vuote": True} if pronte else a


def fermo(stato: dict, a: dict, chiesto) -> str:
    if a.get("che") != "aggiungi" or not isinstance(a.get("righe"), list) or not 0 < len(a["righe"]) <= 100 or not all(isinstance(r, dict) and r for r in a["righe"]) or not (righe := _tabella(stato, a)):
        return ""
    if len(righe) < 3 or not (numero := _in_fila(righe)):
        return ""
    colonne = list(righe[0])
    vere = {_n(c): c for c in colonne}
    nuove = [{vere.get(_n(k), k): v for k, v in r.items()} for r in a["righe"]]
    altre = [c for c in colonne if c != numero]
    if stato.get("registro_detto"):   # gliel'ha gia' detto: passa, e i numeri che ha dato servono ai nomi dei file
        stato.setdefault("registro_righe", []).extend((n, {c: r.get(c) for c in altre}) for r in nuove if (n := _intero(r.get(numero))) is not None)
        return ""
    gia, restano = [], []
    for r in nuove:
        sua = next((v for v in righe[-400:] if _stessa(r, v, altre)), None) if not pronti_fogli.di_nuovo(chiesto) else None
        (gia.append((r, sua)) if sua else restano.append(r))
    piano = _n(str(chiesto or "")[:6000])
    ultimo = _intero(righe[-1][numero])
    data = next((c for c in altre if len(gg := [_giorno(r.get(c)) for r in righe]) > 2 and None not in gg and gg == sorted(gg) and len(set(gg)) > 2), "")
    in_ordine, spostate = restano, False
    suoi = {n for r in restano if (n := _intero(r.get(numero))) is not None}
    altrove = " ".join([piano, *(str(t)[:20_000] for d, t in (stato.get("documenti_letti") or {}).items() if re.split(r"[\\/]", d)[-1].lower() != _file(a))])[:400_000]
    decisi = bool(suoi) and suoi <= {int(x) for x in re.findall(r"(?<![\d.,/])\d{1,7}(?![\d/]|[.,]\d)", altrove)}   # i numeri li ha detti l'utente, o sono scritti sulle lettere
    if data and not decisi and len(restano) > 1 and not _ALTRO_ORDINE.search(piano) and all(_giorno(r.get(data)) for r in restano):
        in_ordine = sorted(restano, key=lambda r: _giorno(r[data]))
        spostate = in_ordine != restano
    suoi = [_intero(r.get(numero)) for r in in_ordine]
    sbagliati = not decisi and len(set(suoi)) == len(suoi) and any(suoi) and all(s is not None for s in suoi) and suoi != list(range(ultimo + 1, ultimo + 1 + len(suoi))) and sorted(suoi)[0] in range(ultimo + 1, ultimo + 2 + len(gia))
    if not gia and not spostate and not sbagliati:
        stato.setdefault("registro_righe", []).extend((n, {c: r.get(c) for c in altre}) for r in restano if (n := _intero(r.get(numero))) is not None)
        return ""
    stato["registro_detto"] = True
    pronte = [{**r, **({numero: ultimo + 1 + i} if numero in r or any(suoi) else {})} for i, r in enumerate(in_ordine)]
    detto = []
    if gia:
        detto.append("; ".join(f"«{' | '.join(str(r[c]) for c in altre if r.get(c))[:120]}» c'e' gia', e' la n. {sua[numero]}" for r, sua in gia[:20]) + ": non si registra un'altra volta, e se serve il suo numero e' quello che ha gia'")
    if spostate:
        detto.append(f"le righe del foglio vanno in ordine di «{data}», e queste no")
    elif sbagliati and not gia:
        detto.append(f"i numeri vanno avanti dal {ultimo}")
    return ("NON SCRITTO ANCORA: " + "; ".join(detto) + "."
            + (f" Le righe giuste, da scrivere cosi': {json.dumps({'che': 'aggiungi', 'righe': pronte}, ensure_ascii=False, default=str)}, con lo stesso «file» e lo stesso foglio. Dove usi il numero (il nome di un file, la risposta) usa questi." if pronte else " Non resta niente da aggiungere: dillo.")
            + " Se l'utente le vuole proprio come le hai scritte, rifai la stessa chiamata.")


def riga_di_un_altro(stato: dict, a: dict, chiesto) -> str:
    """Il registro e' giusto, e lui «corregge» la n. 209, che e' di Carla, colla data della lettera dell'acquedotto: una casella per volta la riga diventava di un altro (protocollo, 2/1/2027). Una volta per riga."""
    valore = str(a.get("valore") or "").strip()
    if a.get("che") != "scrivi" or not valore or not isinstance(a.get("colonna"), str) or (quale := _intero(a.get("quale"))) is None or quale in (detti := stato.get("righe_di_un_altro") or []):
        return ""
    righe = _tabella(stato, {**a, "righe": [{a["colonna"]: valore}]}) or []
    numero = _in_fila(righe) if len(righe) > 2 else ""
    sua = next((r for r in righe if numero and _intero(r.get(numero)) == quale), None) or next((r for n, r in reversed(stato.get("registro_righe") or []) if n == quale), None)
    if not sua or not (colonna := next((c for c in sua if _n(c) == _n(a["colonna"])), "")):
        return ""
    nuova = " | ".join(str(v) for v in {**sua, colonna: valore}.values() if v not in (None, ""))
    if not (trovati := [x for x in di_chi_e.di_un_altro(stato, nuova, str(chiesto or "")) if x[1] in valore]):
        return ""
    stato["righe_di_un_altro"] = [*detti, quale]
    return f"NON SCRITTO: la n. {quale} e' di un altro documento. {di_chi_e._detto(trovati)}. La riga com'e' adesso va bene: lasciala cosi', e se «{valore}» serve da qualche parte e' nella riga del documento dove sta scritto. Se l'utente ha chiesto proprio questo cambio, rifai la stessa chiamata."


_DAVANTI = re.compile(r"(\D{0,14}?)0{0,5}(\d{1,7})(?!\d)")


def _di_lui(testo: str, righe: list[tuple[int, dict]]) -> int | None:
    """Il numero della riga che parla di questo documento: almeno due caselle (chi, che cosa) tutte scritte li' dentro, e una riga sola cosi'."""
    dentro = frozenset(re.findall(r"[^\W_]+", _n(testo[:60_000])))
    punti = {}
    for n, r in righe:
        piene = [p for v in r.values() if _giorno(v) is None and (p := _parole(v)) and any(len(x) > 2 and not x.isdigit() for x in p)]
        quante = sum(p <= dentro for p in piene)
        if quante > 1:
            punti[n] = max(punti.get(n, 0), sum(len(p) for p in piene if p <= dentro))
    meglio = sorted(punti, key=lambda n: -punti[n])
    return meglio[0] if meglio and (len(meglio) == 1 or punti[meglio[0]] > punti[meglio[1]]) else None


def nomi(stato: dict, a: dict) -> str:
    """Prima di cambiare i nomi, coi nomi giusti pronti. Una volta; un'altra solo se intanto sono cambiate le righe del registro: i nomi giusti detti prima avevano i numeri di prima (2/1/2027)."""
    file, nuovi = a.get("file"), a.get("nomi")
    if a.get("azione") != "rinomina" or len(detti := stato.get("nomi_registro_detti") or []) >= 3 or not isinstance(file, list) or not isinstance(nuovi, list) or len(file) != len(nuovi) or not 0 < len(file) <= 100 or not all(isinstance(x, str) for x in (*file, *nuovi)):
        return ""
    letti = {re.split(r"[\\/]", d)[-1].lower(): str(t) for d, t in (stato.get("documenti_letti") or {}).items()}
    righe, com_e = [], lambda r: tuple(_n(v) for v in r.values() if _giorno(v) is None)  # noqa: E731
    for d, t in letti.items():
        if d.endswith((".xlsx", ".xlsm", ".xls", ".ods", ".csv")):
            for rr in conti_a_programma.tabelle(t).values():
                if len(rr) > 2 and (c := _in_fila(rr)):
                    righe += [(_intero(r[c]), {k: v for k, v in r.items() if k != c}) for r in rr[-400:] if _intero(r[c]) is not None]
    nel_foglio = {com_e(r) for _n_, r in righe}
    righe += {com_e(r): (n, r) for n, r in stato.get("registro_righe") or [] if com_e(r) not in nel_foglio}.values()   # la stessa riga provata prima con un altro numero, e rifiutata: vale l'ultima, e prima ancora quella che sta nel foglio (protocollo, 2/1/2027)
    if len(righe) < 3:
        return ""
    ci_sono, giusti, sbagliati = {n for n, _r in righe}, [], []
    for f, nuovo in zip(file, nuovi):
        m = _DAVANTI.match(re.split(r"[\\/]", nuovo)[-1])
        if not m or int(m[2]) not in range(min(ci_sono), max(ci_sono) + len(file) + 1):   # non e' un numero del registro
            return ""
        suo = _di_lui(letti.get(re.split(r"[\\/]", f)[-1].lower(), ""), righe)
        if suo is None or suo == int(m[2]):
            giusti.append(nuovo)
            continue
        inizio = len(nuovo) - len(re.split(r"[\\/]", nuovo)[-1])
        giusti.append(nuovo[:inizio + m.start(2)] + str(suo) + nuovo[inizio + m.end(2):])
        sbagliati.append((re.split(r"[\\/]", f)[-1], int(m[2]), suo))
    if not sbagliati or giusti in detti:
        return ""
    stato["nomi_registro_detti"] = [*detti, giusti]
    return ("NON CAMBIATO ANCORA: nel registro " + "; ".join(f"«{f}» e' la n. {suo}, non la {n}" for f, n, suo in sbagliati[:40]) + " (chi scrive e di che cosa parla lo dicono il documento e la riga)."
            + f" I nomi giusti, nello stesso ordine dei file: {json.dumps(giusti, ensure_ascii=False)}. Rifai la chiamata con questi «nomi», e nella risposta di' gli stessi numeri. Se i numeri li ha decisi l'utente, rifai la stessa chiamata.")
