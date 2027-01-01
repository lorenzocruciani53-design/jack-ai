"""Il programma ha contato 3 vasetti, e nel file ne scrive 5 (1/1/2027).

Provando Jack con un'AI vera: gli ordini di un gruppo d'acquisto, «i Longo hanno disdetto, non contarli; se un produttore non arriva al minimo il file non glielo fare». Il programma aveva tolto i Longo e diceva 35 €, sotto al
minimo di 40. L'AI ha rifatto il conto a mente, coi Longo dentro: 61,50 €, e il file in piu'. Chi scrive un documento con una riga gia' contata dal programma, e un numero diverso, si ferma una volta: la stessa chiamata rifatta uguale passa.
Solo regole, sta sul server."""
from __future__ import annotations

import re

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


_UNO_PER_UNO = re.compile(r"\b(?:file|fogl\w+|excel|pdf|word|document\w+|tabell\w+|elenc\w+|scheda|schede|uno|una) (?:divers\w |separat\w |nuov\w )?(?:per|a|ad) (?:ogni|ognun\w|ciascun\w*|testa|famiglia|persona|mese|classe)\b|\bper (?:ogni|ciascun\w*) (?:famiglia|persona|mese|classe|socio|client\w|alunn\w|reparto|settimana)\b|\b(?:one|a) (?:file|sheet) (?:per|for each)\b")
_PROGRESSIVO = re.compile(r"(?:n|nr|no|num|numero|riga|progressivo|pos|posizione|posto|id|cod|codice|#)\.?[°º]?")


def _lo_stesso(scritto: float, n: float) -> bool:
    """Uguale, arrotondato, o in percentuale."""
    return any(abs(scritto - x) < 0.011 or x != int(x) and abs(scritto - x) < 1 for x in (n, n * 100) if abs(x) < 1e15)


def diversi(fatti: dict, a: dict, la_sua: bool = True) -> list[tuple[str, str, str, str]]:
    """[(la riga, la colonna, quello che sta per scrivere, quello che ha contato il programma)]. Il foglio di uno solo ha meno mele del totale di tutti, ed e' giusto: si guardano i numeri piu' grandi di tutto quello che
    ha contato, e gli altri solo se la tabella e' proprio la sua, coi numeri quasi tutti uguali. 7,3 per 7,33, 13 € per 12,60, 25,43% per 0,2543 sono lo stesso numero scritto in un altro modo; la riga si riconosce dal suo nome, non da «vasetti» o «pagato» (ricontrollo dell'1/1/2027)."""
    contati: dict[str, list[dict]] = {}
    sue = [r for r in (fatti.get("righe") or [])[:2000] if isinstance(r, dict)]
    for r in sue:
        for v in {_piano(v) for v in r.values() if isinstance(v, str) and len(v.strip()) > 2}:
            contati.setdefault(v, []).append(r)
    male = []
    for nomi, righe in _tabelle(a) if contati else ():
        scelte = []
        for r in righe:
            scritte = [_piano(x) for x in r if isinstance(x, str) and len(x.strip()) > 2 and programmino.numero(x) is None]
            trovate = [contati[t] for t in scritte if t in contati]
            scelte.append(min(trovate, key=len) if trovate and len(trovate) == len(scritte) else [])   # il nome che la riconosce meglio: «Miele di acacia», non «vasetti»
        una_per_una, altri, uguali, meno = [m for m in scelte if m], [], 0, []
        sua = la_sua and len(una_per_una) == len(sue) and all(len(m) == 1 for m in una_per_una) and len({id(m[0]) for m in una_per_una}) == len(sue)
        for r, mie in zip(righe, scelte):
            if not mie or len(mie) > 8:
                continue
            for c, x in zip(nomi, r):
                if x is None or isinstance(x, bool) or (scritto := programmino.numero(x)) is None or (k := next((k for q in mie for k in q if _stessa(c, k)), None)) is None:
                    continue
                giusti = [n for q in mie if not isinstance(q.get(k), bool) and (n := programmino.numero(q.get(k))) is not None]
                if not giusti or _PROGRESSIVO.fullmatch(_piano(c)):
                    continue
                if any(_lo_stesso(scritto, n) for n in (*giusti, sum(giusti))):
                    uguali += 1
                else:
                    (altri if scritto > sum(map(abs, giusti)) else meno).append((next(str(x) for x in r if isinstance(x, str) and _piano(x) in contati), c, str(x), " o ".join(dict.fromkeys(f"{n:g}".replace(".", ",") for n in giusti))))
        male += altri + (meno if sua and uguali >= len(altri) + len(meno) else [])
    return male


def fermo(stato: dict, a: dict) -> str:
    """"" = va bene, non si sa, o l'ha gia' sentito."""
    fatti = stato.get("risultati_a_programma")
    if not isinstance(fatti, dict) or not isinstance(a, dict):
        return ""
    from . import estranei   # solo qui: si appoggia a tante altre
    male = diversi(fatti, a, not _UNO_PER_UNO.search(liscio(str(estranei.intera(stato) or "")[:6000])) and len(_tabelle(a)) < 2)
    chiave = tuple(male[:20])
    if not male or len(male) > 40 or chiave in (gia := stato.setdefault("contro_i_conti", [])) or len(gia) >= 2:
        return ""
    gia.append(chiave)
    note, totali = [n for n in fatti.get("note") or []][:6], {k: v for k, v in list((fatti.get("totali") or {}).items())[:12]}
    return ("NON CREATO ANCORA: il programma che ha letto tutte le righe ha contato altri numeri. " + "; ".join(f"«{chi}», {c}: qui c'e' {x}, il programma dice {n}" for chi, c, x, n in male[:8]) + (f" (e altri {len(male) - 8})" if len(male) > 8 else "") + "."
            + (" Totali del programma: " + ", ".join(f"{k} {v:g}".replace(".", ",") if isinstance(v, (int, float)) and not isinstance(v, bool) else f"{k} {v}" for k, v in totali.items()) + "." if totali else "")
            + (" Come li ha fatti: " + "; ".join(dict.fromkeys(note)) + "." if note else "")
            + " Se contano la stessa cosa usa quelli, qui e nella risposta, e guarda se cambia quali documenti servono. Se invece i tuoi contano un'altra cosa (un altro periodo, un'altra persona), o sono giusti, ripeti la stessa chiamata.")
