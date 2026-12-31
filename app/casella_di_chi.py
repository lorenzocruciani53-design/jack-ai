"""«Aggiorno i metri di Ivo Conti», e la casella e' di un altro (31/12/2026).

Provando Jack con un'AI vera, nel foglio delle bancarelle: Ivo Conti non c'era ancora, l'AI ha scritto 5 in C3 «per Ivo Conti», e C3 era di Piero Pace. Due errori in uno, e la risposta diceva che era tutto a posto.
Quando la chiamata da' solo la casella («C3»), prima di scrivere si guarda di chi e' quella riga: se lei stessa dice un altro nome non si scrive, e le si dice dov'e' quello giusto, o che non c'e'. Se non fa nomi non si dice niente.
"""
from __future__ import annotations

import contextlib
import re

from . import argini, valori_mancanti
from .quale_riga import liscio

_CASELLA = re.compile(r"(?:.*!)?\$?([A-Za-z]{1,3})\$?(\d{1,6})")
_NOME = re.compile(r"(?<![^\W_])[A-ZÀ-Ý][a-zà-ÿ'’]{1,20}(?:\s[A-ZÀ-Ý][a-zà-ÿ'’]{1,20}){1,3}(?![^\W_])")


def _parole(t) -> set[str]:
    return set(re.findall(r"[^\W\d_]{2,}", liscio(str(t or ""))))


def _righe(dati: bytes, a: dict):
    """(come si chiama ogni riga: {riga: nome}, tutte le parole di quella riga, tutte quelle del foglio, i nomi delle colonne)."""
    _libro, f, t = valori_mancanti._apri(dati, a)
    tutte = list(t.dati)
    colonne = [c for c, n in sorted(t.nomi.items()) if str(n or "").strip()]
    chi = {}
    for c in colonne:   # la prima colonna di scritte: quella dei nomi
        voci = {r: " ".join(f.si_legge(r, c).split()) for r in tutte}
        voci = {r: v for r, v in voci.items() if re.search(r"[^\W\d_]{3,}", v)}
        if len(voci) >= 2 and len(set(map(liscio, voci.values()))) == len(voci):
            chi = voci
            break
    parole = {r: set().union(*(_parole(f.si_legge(r, c)) for c in colonne)) for r in tutte}
    return chi, parole, set().union(*(_parole(n) for n in t.nomi.values()), _parole(a.get("file")), _parole(a.get("cartella")), _parole(f.nome))   # «i metri del Mercatino di Natale» non e' una persona: e' il foglio


def di_un_altro(chi: dict[int, str], parole: dict[int, set], colonne: set, lettere: str, riga: int, detto: str, valore) -> str:
    """Perche' non si scrive li'. "" = va bene."""
    detto, frase = str(detto or "")[:1000], f" {' '.join(re.findall(r'[^\W_]+', liscio(str(detto or ''))[:1000]))} "
    if riga not in chi:
        return ""
    dette = [r for r, n in chi.items() if f" {' '.join(re.findall(r'[^\W_]+', liscio(n)))} " in frase]
    if dette:
        return "" if riga in dette or len(dette) > 1 or _parole(chi[dette[0]]) & _parole(valore) else (
            f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{chi[dette[0]][:60]}», che sta alla riga {dette[0]}. Ripeti con «casella»: «{lettere}{dette[0]}».")
    for m in _NOME.finditer(detto):
        parti = m[0].split()
        if len(parti) > 2 and (m.start() == 0 or detto[:m.start()].rstrip()[-1:] in ".:;!?"):   # «Aggiorno Ivo Conti»: la prima e' il verbo
            parti = parti[1:]
        elif len(parti) == 2 and m.start() == 0:
            continue
        suo = _parole(" ".join(parti))
        e_lui = lambda r: suo <= parole.get(r, set()) or bool(x := _parole(chi.get(r))) and x <= suo   # «Conti» e' Ivo Conti; «Conti Ada» no  # noqa: E731, B023
        if not suo or suo & (colonne | _parole(valore)) or e_lui(riga):
            continue
        altrove = [r for r in parole if e_lui(r)]
        if len(altrove) == 1:
            return f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{' '.join(parti)}», che sta alla riga {altrove[0]}. Ripeti con «casella»: «{lettere}{altrove[0]}»."
        if not altrove:
            return (f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{' '.join(parti)}», che in questo foglio non c'e'. Se va messo nel foglio e' una riga nuova: pc_foglio con «che»: «aggiungi» e tutti i suoi dati.")
    return ""


async def guarda(a: dict, spiegazione, chiedi) -> str:
    """Il rifiuto, con la chiamata giusta. "" = si puo' scrivere, o non si sa."""
    m = _CASELLA.fullmatch(str(a.get("casella") or "").strip())
    if a.get("che") != "scrivi" or not m or a.get("quale") or not str(spiegazione or "").strip():
        return ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            return await argini.in_corsia("documenti", lambda: di_un_altro(*_righe(dati, a), m[1].upper(), int(m[2]), str(spiegazione), a.get("valore")))
    return ""
