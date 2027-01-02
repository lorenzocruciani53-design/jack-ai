"""«Mi scrivi nel foglio di chi è ogni cosa, e il telefono?»: le righe ci sono gia', con quelle due caselle vuote (2/1/2027).

Provando Jack con un'AI vera: le dodici cose dello scaffale erano gia' nel foglio, e l'AI ne ha aggiunte sotto altre dieci, uguali, col nome e il telefono. In cima le caselle erano ancora vuote.
fermo(): le righe che sta per aggiungere sono quelle che ci sono gia'. Una volta sola, con la chiamata giusta gia' scritta. Mai se l'utente ha detto di aggiungere. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import json
import re

from . import conti_a_programma, ordine_chiesto, pronti_fogli
from .quale_riga import liscio

_AGGIUNGE = re.compile(r"\b(?:aggiung|inseri|accod|add\b|append|nuov[ae] rig)")
_SEGNA = re.compile(r"\b(?:segn|registr|annot|scriv|mett)")   # una riga sola con «segna» puo' essere proprio nuova
_VUOTE = frozenset("con per del della dei delle degli dal dalla nel nella una uno gli alla alle allo come sul sulla scritto scritta".split())


def _radici(v) -> set[str]:
    return {p[:5] for p in re.findall(r"[^\W_]{3,}", liscio(str(v))) if p not in _VUOTE}


def _testo(v) -> bool:
    """Parole, non un numero, una data o un telefono."""
    return isinstance(v, str) and bool(re.search(r"[^\W\d_]{3}", v)) and ordine_chiesto._numero(v) is None and ordine_chiesto._giorno(v) is None


def _uguali(a, b) -> bool:
    if liscio(str(a)).strip() == liscio(str(b)).strip():
        return True
    x, y = _radici(a), _radici(b)
    return min(len(x), len(y)) >= 2 and len(x & y) >= .7 * min(len(x), len(y)) and len(x & y) >= .5 * max(len(x), len(y))


def _stesso_numero(a, b) -> bool:
    return str(a).strip() == str(b).strip() or (x := ordine_chiesto._numero(a)) is not None and x == ordine_chiesto._numero(b) or (g := ordine_chiesto._giorno(a)) is not None and g == ordine_chiesto._giorno(b)


def _quale(nuova: dict, righe: list[dict]) -> tuple[int, list[str]] | None:
    """(che riga e', le caselle vuote che la nuova riempirebbe). Una sola, e senza parole diverse."""
    buone = []
    for i, r in enumerate(righe):
        insieme = [k for k in nuova if not ordine_chiesto._vuoto(r.get(k)) and not ordine_chiesto._vuoto(nuova[k])]
        parole = [k for k in insieme if _testo(r[k]) and _testo(nuova[k])]
        vuote = [k for k in nuova if ordine_chiesto._vuoto(r.get(k)) and not ordine_chiesto._vuoto(nuova[k])]
        if not vuote or not parole or not all(_uguali(r[k], nuova[k]) for k in parole):
            continue
        altri = [k for k in insieme if k not in parole]
        uguali = sum(_stesso_numero(r[k], nuova[k]) for k in altri)
        if len(parole) >= 2 or uguali:
            buone.append((len(parole), uguali, i, vuote))
    if not buone:
        return None
    meglio = max(b[:2] for b in buone)
    prime = [b for b in buone if b[:2] == meglio]
    return (prime[0][2], prime[0][3]) if len(prime) == 1 else None


def fermo(stato: dict, a: dict, chiesto, testo) -> str:
    righe = a.get("righe")
    if a.get("che") != "aggiungi" or a.get("anche_doppie") or stato.get("righe_gia_li") or not isinstance(righe, list) or not 0 < len(righe) <= 300 or not all(isinstance(r, dict) for r in righe) \
            or _AGGIUNGE.search(piano := liscio(str(chiesto or "")[:6000])) or len(righe) == 1 and _SEGNA.search(piano) or pronti_fogli.di_nuovo(chiesto):
        return ""
    for nome, tutte in conti_a_programma.tabelle(testo).items():
        if a.get("foglio") and liscio(str(a["foglio"])).strip() != liscio(nome).strip() or not 2 <= len(tutte) <= 3000:
            continue
        nomi = {liscio(str(k)).strip(): k for k in tutte[0]}
        nuove = [{nomi[q]: v for k, v in r.items() if (q := liscio(str(k)).strip()) in nomi} for r in righe]
        if not all(len(n) >= 2 for n in nuove):
            continue
        quali = [_quale(n, tutte) for n in nuove]
        trovate = [(n, q) for n, q in zip(nuove, quali) if q]
        if len(trovate) < max(1, len(nuove) / 2) or len({q[0] for _n, q in trovate}) < len(trovate) or len(trovate) == 1 and len(nuove) > 1:
            continue
        stato["righe_gia_li"] = True
        chiave = next((k for k in tutte[0] if all(not ordine_chiesto._vuoto(r.get(k)) for r in tutte) and len({str(r[k]).strip().lower() for r in tutte}) == len(tutte) and not any(k in q[1] for _n, q in trovate)
                       and not isinstance(tutte[0][k], (datetime.date, datetime.datetime))), None)
        fuori = [" ".join(str(next((v for v in n.values() if _testo(v)), "")).split())[:60] for n, q in zip(nuove, quali) if not q]
        if chiave:
            come = "Da scrivere cosi', in una chiamata sola: pc_foglio " + json.dumps({"file": a.get("file"), "foglio": nome, "che": "compila", "solo_vuote": True, "righe": [{chiave: tutte[i][chiave], **{k: n[k] for k in vuote}} for n, (i, vuote) in trovate]}, ensure_ascii=False, default=str)
        else:
            come = "Riempi le loro caselle con «scrivi»: «quale» = le parole di quella riga, «colonna», «valore»"
        quante = "queste righe ci sono" if len(trovate) > 1 else "questa riga c'e'"
        return (f"NON SCRITTO ANCORA: nel foglio «{nome}» {quante} gia', con delle caselle vuote: vanno riempite li', non aggiunte sotto una seconda volta. {come}."
                + (f" Nel foglio invece non c'e' una riga per {', '.join(f'«{x}»' for x in fuori[:8])}: se l'utente voleva solo riempire, quelle non si aggiungono, e si dice." if fuori else "")
                + " Prima ricontrolla che ognuna sia davvero la sua, anche coi giorni: una cosa trovata PRIMA che uno la perdesse non e' la sua, e quella casella resta vuota.")
    return ""
