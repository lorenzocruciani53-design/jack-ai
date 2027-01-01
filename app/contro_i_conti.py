"""Il programma ha contato 3 vasetti, e nel file ne scrive 5 (1/1/2027).

Provando Jack con un'AI vera: gli ordini di un gruppo d'acquisto, «i Longo hanno disdetto, non contarli; se un produttore non arriva al minimo il file non glielo fare». Il programma aveva tolto i Longo e diceva 35 €, sotto al
minimo di 40. L'AI ha rifatto il conto a mente, coi Longo dentro: 61,50 €, e il file in piu'. Chi scrive un documento con una riga gia' contata dal programma, e un numero diverso, si ferma una volta: la stessa chiamata rifatta uguale passa.
Solo regole, sta sul server."""
from __future__ import annotations

from . import programmino
from .quale_riga import liscio


def _piano(x) -> str:
    return " ".join(liscio(str(x)).split())


def _tabelle(a: dict) -> list[tuple[list[str], list[list]]]:
    """[(i nomi delle colonne, le righe)], da «righe», «tabella» e «fogli». Le righe possono essere liste (la prima e' la testata) o dizionari."""
    fuori = []
    for righe in [a.get("righe"), a.get("tabella"), *((f.get("righe") for f in a["fogli"][:20] if isinstance(f, dict)) if isinstance(a.get("fogli"), list) else ())]:
        if not isinstance(righe, list) or not righe:
            continue
        if all(isinstance(r, dict) for r in righe):
            nomi = list(dict.fromkeys(str(k) for r in righe[:400] for k in r))
            fuori.append((nomi, [[r.get(k) for k in nomi] for r in righe[:400]]))
        elif all(isinstance(r, (list, tuple)) for r in righe) and len(righe) > 1:
            fuori.append(([str(x if x is not None else "") for x in righe[0]], [list(r) for r in righe[1:400]]))
    return fuori


def _stessa(colonna: str, k: str) -> bool:
    return bool(colonna) and _piano(colonna) == _piano(k)


def diversi(fatti: dict, a: dict) -> list[tuple[str, str, str, str]]:
    """[(la riga, la colonna, quello che sta per scrivere, quello che ha contato il programma)]"""
    contati: dict[str, list[dict]] = {}
    for r in (fatti.get("righe") or [])[:2000]:
        for k, v in r.items():
            if isinstance(v, str) and len(v.strip()) > 2:
                contati.setdefault(_piano(v), []).append(r)
    male = []
    for nomi, righe in _tabelle(a) if contati else ():
        for r in righe:
            testi = [_piano(x) for x in r if isinstance(x, str) and programmino.numero(x) is None]
            sue = [contati[t] for t in testi if t in contati]
            if not sue:
                continue
            mie = min(sue, key=len)   # il nome che la riconosce meglio: «Miele di acacia», non «kg»
            if len(mie) > 8:
                continue
            for c, x in zip(nomi, r):
                if x is None or isinstance(x, bool) or (scritto := programmino.numero(x)) is None or (k := next((k for q in mie for k in q if _stessa(c, k)), None)) is None:
                    continue
                giusti = [n for q in mie if (n := programmino.numero(q.get(k))) is not None and not isinstance(q.get(k), bool)]
                if giusti and not any(abs(scritto - n) < 0.011 for n in (*giusti, sum(giusti))):   # «Mele Fuji» e «mele fuji »: si sommano
                    male.append((next(str(x) for x in r if isinstance(x, str) and _piano(x) in contati), c, str(x), " o ".join(dict.fromkeys(f"{n:g}".replace(".", ",") for n in giusti))))
    return male


def fermo(stato: dict, a: dict) -> str:
    """"" = va bene, non si sa, o l'ha gia' sentito."""
    fatti = stato.get("risultati_a_programma")
    if not isinstance(fatti, dict) or not isinstance(a, dict):
        return ""
    male = diversi(fatti, a)
    chiave = tuple(male[:20])
    if not male or len(male) > 40 or chiave in (gia := stato.setdefault("contro_i_conti", [])) or len(gia) >= 2:
        return ""
    gia.append(chiave)
    note, totali = [n for n in fatti.get("note") or []][:6], {k: v for k, v in list((fatti.get("totali") or {}).items())[:12]}
    return ("NON CREATO ANCORA: il programma che ha letto tutte le righe ha contato altri numeri. " + "; ".join(f"«{chi}», {c}: qui c'e' {x}, il programma dice {n}" for chi, c, x, n in male[:8]) + (f" (e altri {len(male) - 8})" if len(male) > 8 else "") + "."
            + (" Totali del programma: " + ", ".join(f"{k} {v:g}".replace(".", ",") if isinstance(v, (int, float)) and not isinstance(v, bool) else f"{k} {v}" for k, v in totali.items()) + "." if totali else "")
            + (" Come li ha fatti: " + "; ".join(dict.fromkeys(note)) + "." if note else "")
            + " Usa quelli, qui e nella risposta, e guarda se cambia quali documenti servono. Se invece sono giusti i tuoi, ripeti la stessa chiamata.")
