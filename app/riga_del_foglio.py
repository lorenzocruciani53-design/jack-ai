"""«Sella | nera | (vuota) | (vuota)» cambiata in «Sella | nera | Ricambi Fonti | 78»: sono le caselle vuote di un foglio, e si riempiono (2/1/2027).

Provando Jack con un'AI vera: il foglio dell'utente aveva due colonne da riempire, e l'AI ha provato sette volte a cambiare il testo della riga com'era stata letta, coi «|» e i «(vuota)». In un Excel quel testo non c'e'.
- compila(stato, a):  la stessa cosa detta come vuole pc_foglio («compila», la riga e le sue colonne). None = non e' questo caso.
Solo regole, e solo se la riga cercata e' proprio una di quelle lette, e i nomi delle colonne si vedono. Sta sul server."""
from __future__ import annotations

import re

from . import dentro_i_documenti
from .quale_riga import liscio

_VUOTA = re.compile(r"^\(?(?:vuot[ao]|empty|—|-|–)?\)?$")


def _celle(riga) -> list[str]:
    r = str(riga).strip()
    if r.startswith("|") and r.endswith("|") and len(r) > 2:   # «| Sella | nera |», come in una tabella scritta in chat. «Totale |  |  |» invece finisce con una casella vuota
        r = r[1:-1]
    return [" ".join(c.split()) for c in r.split("|")] if "|" in r else []


def _uguali(a: list[str], b: list[str]) -> bool:
    return len(a) == len(b) and all(liscio(x) == liscio(y) or _VUOTA.match(liscio(x)) and _VUOTA.match(liscio(y)) for x, y in zip(a, b))


def _fogli(testo: str) -> list[tuple[str, list[list[str]]]]:
    fuori = []
    for pezzo in re.split(r"(?m)^\[Foglio: ", "\n" + str(testo)[:400_000])[1:]:
        nome, _s, resto = pezzo.partition("]")
        righe = []
        for r in resto.split("\n")[1:]:
            if r.startswith(("CONTI GIA'", "(Testo scritto")):
                break
            righe.append(_celle(r))
        fuori.append((nome.strip(), righe))
    return fuori


def compila(stato: dict, a: dict) -> dict | None:
    if a.get("azione") != "cambia_testo":
        return None
    file = a["file"] if isinstance(a.get("file"), list) else [a.get("file")]
    cerca, testo = str(a.get("cerca") or "")[:20_000], str(a.get("testo") or a.get("con") or "")[:20_000]
    if len(file) != 1 or not str(file[0] or "").strip("[]\"' ").lower().endswith((".xlsx", ".xlsm")) or "|" not in cerca or "|" not in testo:
        return None
    solo = re.split(r"[\\/]", str(file[0]).strip("[]\"' "))[-1].lower()
    letti = [t for d, t in dentro_i_documenti.interi(stato).items() if re.split(r"[\\/]", str(d))[-1].lower() == solo]
    vecchie, nuove = [x for x in map(_celle, cerca.split("\n")) if x], [x for x in map(_celle, testo.split("\n")) if x]
    if not letti or not vecchie or len(vecchie) != len(nuove) or len(vecchie) > 200:
        return None
    for foglio, righe in _fogli(letti[-1]):
        fuori, testa_usata = [], None
        for v, n in zip(vecchie, nuove):
            quali = [i for i, r in enumerate(righe) if r and _uguali(r, v)]
            if len(quali) != 1 or len(n) != len(v) or liscio(n[0]) != liscio(v[0]) or _VUOTA.match(liscio(v[0])) or sum(bool(r) and liscio(r[0]) == liscio(v[0]) for r in righe) > 1:   # due righe «Rossi», gennaio e febbraio: «compila» non saprebbe quale
                break
            testa = next((r for r in righe[:quali[0]] if len(r) == len(v) and all(not _VUOTA.match(liscio(c)) for c in r)), None)   # la prima riga piena, tutta di nomi
            if testa is None or len({liscio(c) for c in testa}) != len(testa) or any(re.fullmatch(r"[\d.,/€ %-]+", c) for c in testa) or testa_usata not in (None, testa):
                break
            testa_usata = testa
            cambi = {testa[k]: n[k] for k in range(1, len(v)) if liscio(n[k]) != liscio(v[k]) and not _VUOTA.match(liscio(n[k]))}
            if any(_VUOTA.match(liscio(n[k])) and not _VUOTA.match(liscio(v[k])) for k in range(1, len(v))):   # una casella piena che si svuota: non e' riempire
                break
            if cambi:
                fuori.append({testa[0]: righe[quali[0]][0], **cambi})
        else:
            if fuori:
                return {**{k: x for k, x in a.items() if k not in ("cerca", "testo", "con", "azione")}, "azione": "foglio", "che": "compila", "foglio": foglio, "righe": fuori}
    return None
