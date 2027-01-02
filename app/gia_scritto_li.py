"""«Segna chi ha pagato e poi dimmi chi manca», e nelle Note di Ugo al posto di «porta i tappetini» c'era «da scrivere - mancante dicembre» (2/1/2027, con un'AI vera).

Quella colonna nessuno l'aveva nominata, e quello che c'era l'aveva scritto l'utente: non torna piu' da solo.
- fermo(): prima di scrivere in un foglio: una casella con dentro delle parole, in una colonna che la richiesta non nomina, che riceverebbe altre parole. Ferma una volta, e dice quali; la stessa chiamata
  ripetuta uguale passa.
Zitto se l'utente chiede di aggiornare, correggere o cambiare, se le parole nuove le ha dette lui, se quelle vecchie ci restano dentro, se la casella l'ha scritta Jack in questa richiesta. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import conti_a_programma
from .quale_riga import liscio

_CAMBIA = re.compile(r"\b(?:aggiorn|corregg|corrett|cambi|modific|sostitu|rimpiazz|sovrascriv|riscriv|sistem|rifa|rifai|metti a posto|rinnov|spost|tradu|accorci|riordin|completa|update|correct|change|replace|overwrite|fix|translat)\w*")
_SEGNI = re.compile(r"(?:si|no|x|ok|s|n|v|fatto|pagato|da pagare|presente|assente|[✓✗✔✘☑☐-]|\W*)", re.I)


def _piano(t) -> str:
    return " ".join(liscio(str(t if t is not None else "")).replace("’", "'").split())


def _nominata(colonna: str, chiesto: str) -> bool:
    return any(re.search(rf"\b{re.escape(p[:max(4, len(p) - 1)])}", chiesto) for p in re.findall(r"[a-z]{4,}", _piano(colonna))) or _piano(colonna) in chiesto


def coperte(stato: dict, a: dict, chiesto) -> list[tuple[str, str, str]]:
    """[(chi, la colonna, che cosa c'e' scritto)]"""
    c, righe = _piano(str(chiesto or "")[:6000]), a.get("righe")
    if a.get("che") != "compila" or a.get("solo_vuote") or not isinstance(righe, list) or not 0 < len(righe) <= 300 or not c or _CAMBIA.search(c):
        return []
    file = a.get("file")
    file = re.split(r"[\\/]", str(file[0] if isinstance(file, list) and file else file or ""))[-1].lower()
    testo = next((t for d, t in (stato.get("documenti_letti") or {}).items() if re.split(r"[\\/]", str(d))[-1].lower().startswith(file) and file), "")
    fogli = conti_a_programma.tabelle(testo) if testo else {}
    sue = [t for n, t in fogli.items() if t and (len(fogli) == 1 or _piano(n) == _piano(a.get("foglio")))]
    if len(sue) != 1 or len(sue[0]) > 5000:
        return []
    vere, per_valore, fuori = {_piano(k): k for k in sue[0][0]}, {}, []
    for r in sue[0]:
        for v in r.values():
            if (p := _piano(v)) and len(p) > 1:
                per_valore.setdefault(p, []).append(r)
    for r in righe:
        if not isinstance(r, dict):
            return []
        chi = next((per_valore[p][0] for v in r.values() if (p := _piano(v)) in per_valore and len(per_valore[p]) == 1), None)
        for k, v in r.items() if chi else ():
            col, nuovo = vere.get(_piano(k)), _piano(v)
            c_era = _piano(chi.get(col)) if col else ""
            if len(re.findall(r"[a-z]", c_era)) < 4 or _SEGNI.fullmatch(c_era) or not nuovo or c_era in nuovo or nuovo in c_era or nuovo in c or _nominata(col, c):
                continue
            fuori.append((str(next((x for x in chi.values() if re.search(r"[A-Za-zÀ-ú]{3}", str(x))), ""))[:80], col, str(chi[col])[:120]))
    return fuori


def fermo(stato: dict, a: dict, chiesto) -> str:
    firma = json.dumps({k: a.get(k) for k in ("file", "foglio", "righe")}, ensure_ascii=False, sort_keys=True, default=str)[:20_000]
    if firma in (dette := stato.setdefault("gia_scritto_li", [])) or len(dette) >= 2 or not (cc := coperte(stato, a, chiesto)):
        return ""
    dette.append(firma)
    colonne = ", ".join(f"«{x}»" for x in dict.fromkeys(col for _c, col, _v in cc))
    return (f"NON SCRITTO ANCORA: nella colonna {colonne} c'e' gia' quello che ci ha scritto l'utente, e lui non l'ha nominata: " + "; ".join(f"{chi}: «{v}»" for chi, _col, v in cc[:12])
            + f". Cosi' lo perderebbe. Togli {colonne} dalle righe e rifalla solo col resto; se non resta niente non scriverla, e rispondi. Quello che volevi dirgli diglielo nella risposta. Se l'ha chiesto proprio lui, rimandala uguale.")
