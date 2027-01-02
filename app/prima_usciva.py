"""Lo stesso comando, prima e dopo una correzione: in ogni riga manca qualcosa che c'era (2/1/2027).

Provando Jack Code con un'AI vera: le barche ritirate andavano messe in fondo «senza posizione e senza punti». L'AI le ha messe in fondo, e ha tolto la posizione e i punti anche a tutte le altre; poi ha rilanciato
novembre, che andava bene, e ha scritto «confermata, stessa cosa di prima».
L'app tiene l'uscita di ogni comando andato bene. Quando lo stesso comando gira di nuovo, le righe si riconoscono dalle parole («Tre Mozzi»), e si guarda se a tutte manca un pezzo che prima avevano. Se cambiano i valori va
bene: e' quello che si stava correggendo. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_PAROLA = re.compile(r"[^\W\d_]{3,}")
_PEZZO = re.compile(r"\d+(?:[.,:/-]\d+)*+|[^\W\d_]++|[€$%]")   # «10 euro», «10€», «ada;10;euro»: come sono attaccati non conta
_BUONA = re.compile(r"Codice di uscita 0\b[^\n]*\n?")
# Ha chiesto lui di togliere, di accorciare, di cambiare come si presenta
_TOGLIERE = re.compile(r"\b(?:togli\w*|tolg\w+|elimin\w+|rimuov\w+|leva\w*|nascond\w+|semplific\w+|accorci\w+|riscriv\w+|formato|non (?:mostr|stamp|scriv|far veder)\w*|piu (?:cort|semplic|pulit)\w+|remove|hide)\b")
RIGHE, TIENI, VOLTE = 400, 12, 2


def _righe(uscita: str) -> list[list[str]]:
    return [_PEZZO.findall(r) for r in _BUONA.sub("", uscita[:60_000], count=1).split("\n")[:RIGHE] if r.strip()]


def _chi(pezzi: list[str]) -> frozenset:
    return frozenset(liscio(p) for r in pezzi for p in _PAROLA.findall(r))


def persi(prima: str, adesso: str) -> tuple[list[str], list[str], str] | None:
    """(la riga di prima, la stessa adesso, che cosa manca) se a tutte le righe riconosciute manca un pezzo. None = no, o non si sa."""
    vecchie, nuove = _righe(prima), _righe(adesso)
    if len(vecchie) < 3 or len(nuove) < 3:
        return None
    da_tutte = frozenset.intersection(*(_chi(v) for v in vecchie)) if vecchie else frozenset()   # «punti»: sta in ogni riga, non dice di chi e'
    nomi = [_chi(v) - da_tutte for v in vecchie]
    coppie = []
    for n in nuove:
        suoi = _chi(n) - da_tutte
        stesse = [i for i, x in enumerate(nomi) if suoi and suoi == x]
        if len(stesse) == 1:
            coppie.append((vecchie[stesse[0]], n))
    if len(coppie) < 3 or len(coppie) < 0.6 * sum(bool(x) for x in nomi):
        return None
    mancano = []
    for v, n in coppie:
        resta = list(n)
        via = [p for p in v if not (p in resta and (resta.remove(p) or True))]
        if len(via) <= len(resta):   # cambiato, non perso
            mancano.append(())
        else:
            mancano.append(tuple(via))
    if sum(bool(m) for m in mancano) < max(3, 0.9 * len(coppie)):
        return None
    k = next(i for i, m in enumerate(mancano) if m)
    return coppie[k][0], coppie[k][1], " ".join(mancano[k])


def _chiave(comando) -> str:
    return " ".join(str(comando or "").split())


def _si_guarda(chiesto: str) -> bool:
    return not _TOGLIERE.search(" ".join(liscio(str(chiesto or "")[:6000]).split()))


def dopo(stato: dict, comando: str, uscita: str, chiesto: str) -> str:
    """Da aggiungere al risultato del comando. Si confronta con la prima volta che e' andato bene in questa richiesta."""
    if not _BUONA.match(uscita) or not (c := _chiave(comando)) or len(uscita) > 60_000:
        return ""
    viste, perse = stato.setdefault("uscite_di", {}), stato.setdefault("colonne_perse", {})
    if c not in viste:
        if len(viste) < TIENI:
            viste[c] = uscita
        return ""
    if not _si_guarda(chiesto) or not (p := persi(viste[c], uscita)):
        perse.pop(c, None)
        return ""
    nuovo = c not in perse
    perse[c] = [" ".join(p[0])[:160], " ".join(p[1])[:160], p[2][:80]]
    if not nuovo or stato.get("colonne_dette", 0) >= VOLTE:
        return ""
    stato["colonne_dette"] = stato.get("colonne_dette", 0) + 1
    return f"\n\n(Controllo fatto da Jack: lo stesso comando, prima e adesso) {_detto(perse[c])} Se non l'ha chiesto l'utente, rimettilo per tutte le righe che ce l'avevano."


def _detto(p) -> str:
    return f"In ogni riga manca qualcosa che prima c'era. Prima: «{p[0]}». Adesso: «{p[1]}». Manca: «{p[2]}»."


def manca(stato: dict) -> str:
    """Sta per dire che va bene, e manca ancora. Una volta sola."""
    if not (perse := stato.get("colonne_perse")) or stato.get("colonne_alla_fine") or stato.get("detto_no"):
        return ""
    stato["colonne_alla_fine"] = True
    c, p = next(iter(perse.items()))
    return (f"(Controllo automatico di Jack, non dell'utente) Con «{c[:120]}» l'uscita non è più quella di prima. {_detto(p)} L'utente non ha chiesto di toglierlo: rimettilo per tutte le righe che ce l'avevano, lasciando a posto quello che hai "
            "corretto, rilancia e guarda. Se invece andava tolto davvero, diglielo in una riga. La risposta di prima l'utente non l'ha vista, e di questo controllo non parlare.")
