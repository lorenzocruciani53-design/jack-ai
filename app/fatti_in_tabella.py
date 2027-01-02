"""«Una tabella, una riga per ogni fatto, dal primo all'ultimo»: e nel Word c'era un elenco coi trattini, col 16 novembre prima del 29 ottobre (2/1/2027, con un'AI vera).

Prima di creare il documento:
- un elenco di righe «14/09/2026: che cosa e' successo», se l'utente ha chiesto una tabella e non ce n'e' nessuna, diventa quella tabella;
- le righe che cominciano tutte con un giorno, se l'ha chiesta in ordine di tempo, vanno in ordine di tempo.
Non si cambia nemmeno una parola. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from .quale_riga import liscio

_TABELLA = re.compile(r"\b(?:(?:una|in|come) (?:(?:bella|semplice|piccola|unica|sola) )?tabell\w+|una riga per (?:ogni|ognuno|ciascun)\w*|un fatto per riga)\b")
_NIENTE_TABELLE = re.compile(r"\b(?:nient\w*|senza|non|no|evita\w*|invece di|al posto di)\s(?:\w+\s){0,3}?tabell")
_ALTRO_ORDINE = re.compile(r"\b(?:alfabetic\w+|decrescent\w+|recent[ei]|dall[ae] (?:piu'?|meno) (?!vecchi)|dal (?:piu'?|meno) (?!vecchi)|ultim[ei] in cima|(?:per|di) (?:importo|prezzo|importanza|nome|persona|cliente|luogo|costo)|piu'? (?:car|grav|important|lung)\w+)\b")
_IN_FILA = re.compile(r"\b(?:in fila|in ordine (?:di (?:tempo|data)|cronologico)|cronologi\w+|dal (?:primo|piu' vecchio) all'ultimo|dal primo al piu' recente|in ordine di quando)\b")
_AL_CONTRARIO = re.compile(r"\b(?:dall'ultimo al|dal piu' (?:recente|nuovo)|al contrario|ordine inverso)\b")
_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_GIORNO = r"(?:(?:lun|mar|mercol|gio|giov|ven|vener)ed[iì]\s|sabato\s|domenica\s)?(?:(?P<g>\d{1,2})[/.-](?P<m>\d{1,2})[/.-](?P<a>20\d\d)|(?P<g2>\d{1,2})°?\s(?P<m2>" + "|".join(_MESI) + r")\s(?P<a2>20\d\d))"
_UNA_DATA = r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}|\d{1,2}°?\s(?:" + "|".join(_MESI) + ")"   # «14/09/2026 - 16/09/2026: fiera» e' un periodo
_RIGA = re.compile(rf"^[ \t]{{0,4}}(?:[-*•–]\s{{1,3}}|\d{{1,3}}[.)]\s{{1,3}})?[*_]{{0,2}}(?P<quando>{_GIORNO})[*_]{{0,2}}\s{{0,2}}[:,–—-][*_]{{0,2}}\s{{0,3}}(?!{_UNA_DATA})(?P<che>\S[^\n]{{2,600}})$", re.I)
_SOLO_GIORNO = re.compile(rf"\A\W{{0,4}}{_GIORNO}(?:[,\s]{{1,3}}(?:ore |alle )?\d{{1,2}}[:.]\d\d)?\W{{0,4}}\Z", re.I)


def _piano(t) -> str:
    return " ".join(liscio(str(t or "")).replace("’", "'").split())


def _data(m) -> datetime.date | None:
    try:
        return datetime.date(int(m["a"]), int(m["m"]), int(m["g"])) if m["g"] else datetime.date(int(m["a2"]), _MESI.index(m["m2"].lower()) + 1, int(m["g2"]))
    except ValueError:
        return None


def _in_ordine(righe: list, prima) -> list:
    """Le righe dalla piu' vecchia; quelle dello stesso giorno come stavano. Una senza giorno: restano tutte com'erano."""
    date = [prima(r) for r in righe]
    return [r for _d, _i, r in sorted(((d, i, r) for i, (d, r) in enumerate(zip(date, righe))), key=lambda x: x[:2])] if None not in date else righe


def _e_una_tabella(t) -> bool:
    return isinstance(t, list) and len(t) > 1 and all(isinstance(r, (list, dict)) for r in t)


def a_posto(a, chiesto) -> tuple[dict, str]:
    """(la chiamata, che cosa si e' fatto)."""
    c = _piano(str(chiesto or "")[:6000])
    if not isinstance(a, dict) or not _TABELLA.search(c) or _NIENTE_TABELLE.search(c):
        return a, ""
    in_fila, sezioni = bool(_IN_FILA.search(c)) and not _AL_CONTRARIO.search(c) and not _ALTRO_ORDINE.search(c), a.get("sezioni") if isinstance(a.get("sezioni"), list) else []
    if _e_una_tabella(a.get("tabella")):
        testa, *righe = a["tabella"]
        if not in_fila or len(righe) < 3 or not all(isinstance(r, list) and r for r in righe):
            return a, ""
        nuove = _in_ordine(righe, lambda r: _data(m) if (m := _SOLO_GIORNO.match(str(r[0]))) else None)
        return ({**a, "tabella": [testa, *nuove]}, " Ho messo le righe in ordine di giorno.") if nuove != righe else (a, "")
    if a.get("tabella") or any(isinstance(s, dict) and (s.get("tabella") or s.get("righe") or " | " in str(s.get("testo") or "") or re.search(r"(?m)^\s*\|", str(s.get("testo") or ""))) for s in sezioni):
        return a, ""
    for i, s in enumerate(sezioni):
        if not isinstance(s, dict) or not isinstance(s.get("testo"), str) or len(s["testo"]) > 40_000:
            continue
        righe = s["testo"].split("\n")
        trovate = [(n, m, d) for n, r in enumerate(righe) if (m := _RIGA.match(r)) and (d := _data(m))]
        if len(trovate) < 3 or any(righe[n].strip() and n not in {x[0] for x in trovate} for n in range(trovate[0][0], trovate[-1][0] + 1)) or "".join(righe[trovate[-1][0] + 1:]).strip():   # sotto c'e' altro testo: la tabella andrebbe a finire dopo
            continue
        voci = [[m["quando"], (che := m["che"].strip().strip("*_ "))[:1].upper() + che[1:]] for _n, m, _d in trovate]
        if in_fila:
            voci = _in_ordine(voci, lambda r: _data(_SOLO_GIORNO.match(r[0])))
        if any(isinstance(x, dict) and str(x.get("testo") or "").strip() for x in sezioni[i + 1:]):
            return a, ""
        sopra = "\n".join(righe[:trovate[0][0]]).strip()
        return {**a, "sezioni": [*sezioni[:i], {**s, "testo": sopra}, *sezioni[i + 1:]], "tabella": [["Giorno", "Che cosa è successo" if re.search(r"\bcos'?a? (?:e'|era|sia) (?:success|accadut|capitat)", c) else "Che cosa"], *voci]}, " Ho messo i fatti in una tabella, uno per riga, come voleva lui."
    return a, ""


def pulito(stato: dict, a) -> tuple[dict, str, str]:
    from . import estranei   # solo qui: si appoggia a tante altre
    a, detto = a_posto(a, estranei.intera(stato))
    return a, detto, ""
