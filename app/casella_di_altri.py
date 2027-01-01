"""Cerca «Sara», e scrive «Dario» nella colonna «Lunedì»: ma in quelle righe Sara sta sotto a mercoledì, e il lunedì c'era «Posturale - Irma» (1/1/2027).

Provando Jack con un'AI vera, su un orario di palestra: cinque lezioni di altri sono diventate «Dario». In una griglia la parola cercata sta in piu' colonne: la riga e' quella, la casella no.
- fermo():  il foglio e' gia' letto, la parola cercata sta in un'altra colonna, e nella casella da scrivere c'e' altro: si ferma una volta e fa vedere le righe.
Quando la parola sta sempre nella stessa colonna (il nome di chi ha pagato) la riga si cerca proprio cosi', e non dice niente. Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from . import conti_a_programma
from .quale_riga import liscio


def _n(t) -> str:
    return " ".join(liscio(str(t if t is not None else "")).split())


def _la_tabella(stato: dict, a: dict) -> list[dict]:
    file = a.get("file")
    file = re.split(r"[\\/]", str(file[0] if isinstance(file, list) and file else file or ""))[-1].lower()
    testo = next((t for d, t in reversed((stato.get("documenti_letti") or {}).items()) if file and re.split(r"[\\/]", d)[-1].lower() in (file, file + ".xlsx")), None)
    tt = conti_a_programma.tabelle(testo) if testo else {}
    suo = _n(a.get("foglio"))
    if suo and list(tt) != ["dati"]:   # un foglio solo, letto senza il suo nome
        return next((rr for n, rr in tt.items() if _n(n) == suo), [])
    return next(iter(tt.values())) if len(tt) == 1 else next((rr for rr in tt.values() if rr and any(_n(k) == _n(a.get("colonna")) for k in rr[0])), [])


def fermo(stato: dict, a: dict) -> str:
    quale, colonna = a.get("quale"), _n(a.get("colonna"))
    if a.get("che") != "scrivi" or not isinstance(quale, str) or not (cerca := _n(quale)) or len(cerca) < 2 or not colonna or a.get("casella"):
        return ""
    righe = _la_tabella(stato, a)
    sua = next((k for k in righe[0] if _n(k) == colonna), None) if righe else None
    if sua is None:
        return ""
    if sum(_n(next(iter(r.values()), "")) == cerca for r in righe) == 1:   # «Ada Bini», e nelle note di un altro c'e' «viene con Ada Bini»: la riga e' la sua
        return ""
    c_e = re.compile(rf"(?<!\w){re.escape(cerca)}(?!\w)")
    dove = [(n, [k for k, v in r.items() if c_e.search(_n(v))]) for n, r in enumerate(righe)]
    trovate = [(n, kk) for n, kk in dove if kk]
    if len({k for _n2, kk in trovate for k in kk}) < 2:   # sta in una colonna sola: e' il nome della riga
        return ""
    male = [(n, kk) for n, kk in trovate if sua not in kk and _n(righe[n].get(sua)) and _n(righe[n].get(sua)) not in (_n(a.get("valore")), "-", "(vuota)", "0")]
    chiave = f"{cerca}|{colonna}"
    if not male or chiave in stato.setdefault("caselle_di_altri", set()):
        return ""
    stato["caselle_di_altri"].add(chiave)
    return ("NON CAMBIATO ANCORA: " + "; ".join(f"nella riga «{' | '.join(str(v) for v in list(righe[n].values())[:2] if v)}» la parola «{quale}» sta sotto «{'», «'.join(kk[:4])}», e sotto «{sua}» c'e' «{righe[n][sua]}», che non c'entra" for n, kk in male[:4])
            + f". Scrivendo li' si perderebbe. Di' la casella giusta con «casella» (per esempio C4), col testo nuovo intero, una per volta. Se e' proprio «{sua}» che va cambiata, rifai la stessa chiamata.")
