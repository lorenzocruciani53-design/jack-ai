"""Una tabella con una riga per ognuno, e nella riga non c'e' scritto di chi e' (26/12/2026).

Provando Jack con un'AI vera: «una tabella Excel con un liceo per riga, e di ognuno il paese, l'open day, le ore e il contributo». Cinque schede lette, cinque righe giuste, quattro colonne: paese, open day, ore, contributo.
Il nome del liceo no: «un liceo per riga» l'aveva preso per detto. Chi apre il foglio non sa di che scuola parla.

Le voci lette una per una (pc_ognuno) il programma le ha ancora: ogni riga si riconosce dai suoi dati, e il nome si rimette davanti. Solo se ogni riga e' di una voce sola e nessuna dice gia' di chi e'; con le formule le
colonne non si spostano, e lo si dice all'AI. Solo regole. Sta sul server.
"""
from __future__ import annotations

import re

from .quale_riga import liscio

_SENZA = re.compile(r"\banonim\w*|\bsenza (?:il |i |scrivere il |mettere il )?nom[ei]\b|\bwithout (?:the )?names?\b|\bohne namen?\b|\bsans (?:le |les )?noms?\b|\bsin (?:el |los )?nombres?\b|\bsem (?:o |os )?nomes?\b", re.I)
_IN_FONDO = re.compile(r"(?i)\A\s*(?:total\w*|somma|media|in tutto|tutti|sum|average|gesamt|summe|promedio|moyenne|m[eé]dia)\b")


def _pezzi(testo) -> list[str]:
    return re.findall(r"[a-z0-9]+", liscio(str(testo)))


def segna(stato: dict, lette: list[tuple[str, str, list[str]]]) -> None:
    """Le voci appena lette una per una: {nome: che cosa c'era scritto}."""
    voci = stato.setdefault("voci_lette", {})
    for nome, _dove, righe in lette:
        # Il link dice «Liceo scientifico del Colle Borgo Alto», la pagina comincia con «Liceo scientifico del Colle»: il nome e' quello.
        vero = next((r.strip() for r in righe[:4] if 3 <= len(r.strip()) <= 80 and liscio(nome).startswith(liscio(r.strip()))), nome.split(" | ")[0].strip())
        voci[vero[:120]] = "\n".join([nome, *righe])[:4000]
    for vecchia in list(voci)[:-60]:
        del voci[vecchia]


def _voti(riga: list, cose: list[tuple[str, str, set]]) -> list[int]:
    """Per ogni voce, quante caselle di questa riga ci sono scritte dentro."""
    celle = [p for c in riga if (p := _pezzi(c)) and (len(p) > 1 or len(p[0]) > 1)]
    voti = []
    for _nome, piatto, parole in cose:
        n = 0
        for p in celle:
            pesano = [x for x in p if len(x) > 3 or x.isdigit() and len(x) > 1] or p
            n += f" {' '.join(p)} " in piatto or len(pesano) > 1 and all(x in parole for x in pesano)
        voti.append(n)
    return voti


def _di_chi(righe: list[list], cose: list[tuple[str, str, set]]) -> tuple[int, list[int | None]] | None:
    """(da che riga cominciano i dati, di quale voce e' ognuna). None = non si sa con certezza."""
    quali = []
    for riga in righe:
        voti = _voti(riga, cose)
        primo = max(voti)
        quali.append(voti.index(primo) if primo >= 2 and voti.count(primo) == 1 else _da_una_frase(riga, cose, voti) if primo == 1 else None)
    da = 1 if quali and quali[0] is None else 0
    corpo = quali[da:]
    if len(corpo) > 2 and corpo[-1] is None and any(_IN_FONDO.match(str(c)) for c in righe[-1]):
        corpo = corpo[:-1]
    if len(corpo) < 2 or None in corpo or len(set(corpo)) < len(corpo):
        return None
    return da, quali


def _da_una_frase(riga: list, cose: list[tuple[str, str, set]], voti: list[int]) -> int | None:
    """Una riga con due caselle, «8» e «Sì, è cresciuta con due gatti»: il numero di una cifra non dice niente, la frase intera sta in una scheda sola, ed e' la sua (26/12/2026)."""
    frasi = [f" {' '.join(p)} " for c in riga if len(p := _pezzi(c)) >= 3]
    chi = [i for i, (_nome, piatto, _parole) in enumerate(cose) if any(f in piatto for f in frasi)]
    return chi[0] if len(chi) == 1 and voti[chi[0]] == max(voti) else None


def _proprie(nomi: list[str]) -> list[set[str]]:
    """Le parole che distinguono ognuno: di «Liceo artistico La Fornace», «artistico» e «fornace»."""
    parole = [{p for p in _pezzi(n) if len(p) > 2} for n in nomi]
    comuni = {p for s in parole for p in s if sum(p in x for x in parole) * 2 >= len(parole) and len(parole) > 1}
    return [s - comuni for s in parole]


def _colonna(nomi: list[str]) -> str:
    """«Liceo» se lo sono tutti, se no «Nome»."""
    prime = [next(iter(re.findall(r"[^\W\d_]{4,}", n)), "") for n in nomi]
    return prime[0][0].upper() + prime[0][1:].lower() if prime[0] and sum(liscio(p) == liscio(prime[0]) for p in prime) >= len(prime) * .8 else "Nome"


def _sistema(righe, voci: dict[str, str]):
    """(le righe col nome davanti, il nome della colonna, le coppie) o None."""
    if not isinstance(righe, list) or len(righe) < 2 or not all(isinstance(r, list) and r for r in righe):
        return None
    cose = [(n, f" {' '.join(p)} ", set(p)) for n, t in voci.items() for p in [_pezzi(t)]]
    if not (trovate := _di_chi(righe, cose)):
        return None
    da, quali = trovate
    nomi, proprie = [n for n, _p, _s in cose], _proprie([n for n, _p, _s in cose])
    if any(not proprie[q] or proprie[q] & set(_pezzi(" ".join(map(str, r)))) for r, q in zip(righe, quali) if q is not None):   # qualcuna lo dice gia', magari a pezzi
        return None
    capo = _colonna([nomi[q] for q in quali if q is not None])
    return [[capo if da and i == 0 else nomi[q] if q is not None else "", *r] for i, (r, q) in enumerate(zip(righe, quali))], capo, [(i, nomi[q]) for i, q in enumerate(quali) if q is not None]


def davanti(stato: dict, a: dict, chiesto) -> tuple[dict, str, str]:
    """Sta per creare il foglio: (gli argomenti, la nota per Jack, il rifiuto)."""
    voci = stato.get("voci_lette") or {}
    if len(voci) < 2 or not isinstance(a, dict) or _SENZA.search(str(chiesto or "")[:4000]):
        return a, "", ""
    fogli, nota = a.get("fogli"), ""
    if isinstance(fogli, list):
        nuovi = []
        for f in fogli:
            fatto = _sistema(f.get("righe"), voci) if isinstance(f, dict) else None
            if not fatto:
                nuovi.append(f)
                continue
            righe, capo, coppie = fatto
            if any(isinstance(c, str) and c.startswith("=") for r in f["righe"] for c in r):   # le lettere delle colonne dentro alle formule cambierebbero
                return a, "", ("NON CREATO: nella tabella non c'e' scritto di chi e' ogni riga. Aggiungi una colonna «" + capo + "»: " + ", ".join(f"riga {i + 1} = «{n}»" for i, n in coppie[:30]) + ". Poi rifai la chiamata, con le formule a posto.")
            nuovi.append({**f, "righe": righe})
            nota = f" (Nella tabella non c'era scritto di chi e' ogni riga: ho messo io la prima colonna, «{capo}».)"
        return ({**a, "fogli": nuovi}, nota, "") if nota else (a, "", "")
    if fatto := _sistema(a.get("tabella"), voci):
        return {**a, "tabella": fatto[0]}, f" (Nella tabella non c'era scritto di chi e' ogni riga: ho messo io la prima colonna, «{fatto[1]}».)", ""
    return a, "", ""
