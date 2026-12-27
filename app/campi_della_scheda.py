"""Le colonne dell'elenco non sono i campi della scheda (27/12/2026).

Nel catalogo si legge «Giocatori: 2 - 5», «Età: 8+», «Durata: 45 min», «Stato: Completo»; nella scheda ci sono «Giocatori, minimo», «Giocatori, massimo», «Età minima (anni)», «Durata (minuti)», «Mancano dei pezzi». Un'AI vera ha
preparato le cinque righe giuste coi nomi dell'elenco, e intanto davanti c'era la finestra dei Documenti che aveva aperto per leggere la lettera: niente registrato, e da li' in poi si e' persa.
- torna():  la finestra del programma dove stava l'elenco, quando davanti ce n'e' un'altra che non c'entra;
- adatta(): le stesse cose coi nomi dei campi che ci sono, e i numeri senza «min» e «+».
Solo codice, sul server."""
from __future__ import annotations

import re

from . import pc_pagina
from .quale_riga import liscio

_DI_FILE = re.compile(r"\b\d[\d.,]{0,9} (?:KB|MB|byte)\b|\bFile folder\b|\bCartella di file\b", re.I)
_CAMPI = ("campo di testo", "area di testo", "menu a tendina", "casella", "scelta", "cursore")
_DA_A = re.compile(r"\s*(?:da |from )?(\d{1,4})\s*(?:-|–|—|a|to|/)\s*(\d{1,4})\s*(?:[^\W\d_]{1,12})?\s*", re.I)
_CON_UNITA = re.compile(r"\s*(?:da |dai |from )?(\d{1,4})\s*(?:\+|min\w{0,5}\.?|ann[io]|years?|pezzi|pz|in su|e oltre)\s*(?:\+|in su)?\s*", re.I)
_MIN, _MAX = re.compile(r"\b(?:min\w{0,6}|da|from|almeno)\b"), re.compile(r"\b(?:max\w{0,6}|mass\w{0,6}|a|to|fino)\b")
_VUOLE_UN_NUMERO = re.compile(r"\((?:min\w{0,5}|anni|years?|cm|mm|m|kg|g|pezzi|n\.?)\)|\bminim[oa]\b|\bmassim[oa]\b|\b(?:copie|quantita|numero)\b")
_INTERO, _ROTTO = re.compile(r"complet[oaie]|complete|intero|vollstandig|complet"), re.compile(r"incomplet[oaie]|incomplete|unvollstandig|mancano pezzi|da completare")
_PEZZI_CHE_MANCANO = re.compile(r"\b(?:mancan[oti]\w*|manca|missing|fehlen\w*|incomplet\w*)\b")


def torna(stato: dict, titolo: str = "") -> str:
    """Il titolo della finestra con l'elenco di prima, se e' una sola e davanti ce n'e' un'altra. "" = non si sa."""
    davanti = pc_pagina.piano(titolo or (stato.get("titoli_pc") or [""])[-1])
    altre = [k[1] for k, righe in (stato.get("righe_delle_finestre") or {}).items()
             if k[0][0] == "schermo" and k[1] and pc_pagina.piano(k[1]) != davanti and not any(_DI_FILE.search(str(r)) for r in righe[:40])]
    return altre[0] if len(set(altre)) == 1 else ""


def _due(elenco: dict, nome: str) -> tuple[str, str] | None:
    """(«Giocatori, minimo», «Giocatori, massimo») per «Giocatori»."""
    breve = pc_pagina.corto(nome)
    suoi = [v[1] for v in elenco.values() if v[0] in _CAMPI and v[1] and len(breve) >= 3 and pc_pagina.piano(v[1]).startswith(breve) and pc_pagina.corto(v[1]) != breve]
    minimo, massimo = [n for n in suoi if _MIN.search(liscio(n)[len(breve):])], [n for n in suoi if _MAX.search(liscio(n)[len(breve):])]
    return (minimo[0], massimo[0]) if len(minimo) == len(massimo) == 1 and minimo != massimo else None


def _senza_segni(nome) -> str:
    return " ".join(re.findall(r"\w+", liscio(str(nome))))


def adatta(elenco: dict, righe: list[dict], campo) -> None:
    """Cambia le righe sul posto. campo(nome) = il campo della scheda con quel nome ({"n": …}), o None. Quello che non si riconosce resta com'era, e lo dice chi registra."""
    for r in righe:
        nuova = {}
        for k, v in r.items():
            t = str(v if v is not None else "").strip()
            if (coppia := _due(elenco, str(k))) and coppia[0] not in r and (m := _DA_A.fullmatch(t) or re.fullmatch(r"(\d{1,4})\s*(?:[^\W\d_]{1,12})?", t)):
                nuova[coppia[0]], nuova[coppia[1]] = m[1], m[m.lastindex]
                continue
            c = campo(k)
            if not c and len(uguali := [x[1] for x in elenco.values() if x[0] in _CAMPI and x[1] and _senza_segni(x[1]) == _senza_segni(k)]) == 1 and uguali[0] not in r:   # «Giocatori minimo», e il campo e' «Giocatori, minimo»
                k, c = uguali[0], campo(uguali[0])
            if c and c.get("t") in ("campo di testo", "cursore") and _VUOLE_UN_NUMERO.search(liscio(c["n"])) and (m := _CON_UNITA.fullmatch(t)):
                nuova[k] = m[1]
                continue
            if not c and (_INTERO.fullmatch(liscio(t)) or _ROTTO.fullmatch(liscio(t))):
                caselle = [x[1] for x in elenco.values() if x[0] in _CAMPI and x[1] and _PEZZI_CHE_MANCANO.search(liscio(x[1]))]
                if len(caselle) == 1:
                    if caselle[0] not in r:
                        nuova[caselle[0]] = "sì" if _ROTTO.fullmatch(liscio(t)) else "no"
                    continue
            nuova[k] = v
        r.clear()
        r.update(nuova)


_SOLO_PER = re.compile(r"\b(?:solo|soltanto|solamente|esattamente|giusto|only|nur|just) (?:per|in|for|fur) (\w{1,12})\b")


def solo_per(elenco: dict, righe: list[dict], documenti: dict, chiesto="") -> None:
    """«È solo per due»: il minimo e il massimo sono lo stesso numero. L'AI ha scritto il minimo, il massimo l'ha lasciato vuoto, e il programma non l'ha preso (27/12/2026)."""
    from .durate import _n   # solo qui
    testi = [str(t or "")[:40_000] for t in [*list((documenti or {}).values())[:60], chiesto]]
    for r in righe:
        nome = liscio(str(next((v for k, v in r.items() if k.lower() != "riga" and isinstance(v, str) and v.strip()), ""))).strip()
        if len(nome) < 4:
            continue
        for k in [k for k, v in r.items() if str(v if v is not None else "").strip().isdigit()]:
            testa = re.split(r"\W*\b(?:min|max|mass)\w*", liscio(str(k)))[0].strip(" ,(")
            coppia = _due(elenco, testa) if len(testa) >= 3 and testa != liscio(str(k)) else None
            if not coppia or k not in coppia:
                continue
            altro = coppia[1] if k == coppia[0] else coppia[0]
            if str(r.get(altro) or "").strip() not in ("", "0", "1"):
                continue
            detti = {_n(m[1]) for t in testi for riga in t.splitlines() if len(riga) < 1500 and nome in liscio(riga) for m in _SOLO_PER.finditer(liscio(riga))}
            if detti == {int(str(r[k]).strip())}:   # anche se nell'altro ha messo «1»: «solo per due» e' da 2 a 2 (27/12/2026)
                r[altro] = str(r[k]).strip()
