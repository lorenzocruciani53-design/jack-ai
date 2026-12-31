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


# «Lo stesso importo di Gennaio», «il doppio dei metri di Rita Bassi»: il nome dice da dove viene il dato, non di chi e' la casella.
_PARAGONE = re.compile(r"\b(?:stess[oaie]|doppio|tripl\w+|meta|ugual\w*|come (?:dice|ha dett|ha chiest|quell|per|fatt|i |il |la |le )|quant[oaie]|rispetto|pari a|copi\w+|same|double|twice|half|like|than|equal|gleich\w*|doppelt\w*|m[eê]me|mismo|igual)[^.;:\n]{0,30}$")


def _parla_di_lei(parole: dict[int, set], colonne: set, riga: int, detto: str) -> bool:
    """Nella spiegazione c'e' una parola che ha solo quella riga: «i metri di Piero, come dice Anna Verdi», «il banco dei libri»."""
    sue = {p for p in parole.get(riga, set()) - colonne if len(p) >= 3}
    return any(p in sue and sum(p in x for x in parole.values()) == 1 for p in _parole(detto))


def di_un_altro(chi: dict[int, str], parole: dict[int, set], colonne: set, lettere: str, riga: int, detto: str, valore) -> str:
    """Perche' non si scrive li'. "" = va bene."""
    if _parla_di_lei(parole, colonne, riga, str(detto or "")[:1000]):   # (31/12/2026, controllo del codice: i metri di Rita passavano da 3 a 6)
        return ""
    insisti = f" Se invece e' proprio la riga di «{str(chi.get(riga))[:60]}» quella da cambiare, ripeti la stessa chiamata."
    detto, frase = str(detto or "")[:1000], f" {' '.join(re.findall(r'[^\W_]+', liscio(str(detto or ''))[:1000]))} "
    if riga not in chi:
        return ""
    dette = [r for r, n in chi.items() if (dov_e := frase.find(f" {' '.join(re.findall(r'[^\W_]+', liscio(n)))} ")) >= 0 and not _PARAGONE.search(frase[max(0, dov_e - 60):dov_e + 1])]
    if dette:
        return "" if riga in dette or len(dette) > 1 or _parole(chi[dette[0]]) & _parole(valore) else (
            f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{chi[dette[0]][:60]}», che sta alla riga {dette[0]}: la sua casella e' {lettere}{dette[0]}." + insisti)
    for m in _NOME.finditer(detto):
        parti = m[0].split()
        if len(parti) > 2 and (m.start() == 0 or detto[:m.start()].rstrip()[-1:] in ".:;!?"):   # «Aggiorno Ivo Conti»: la prima e' il verbo
            parti = parti[1:]
        elif len(parti) == 2 and m.start() == 0:
            continue
        suo = _parole(" ".join(parti))
        e_lui = lambda r: suo <= parole.get(r, set()) or bool(x := _parole(chi.get(r))) and x <= suo   # «Conti» e' Ivo Conti; «Conti Ada» no  # noqa: E731, B023
        if not suo or suo & (colonne | _parole(valore)) or e_lui(riga) or _PARAGONE.search(liscio(detto[max(0, m.start() - 60):m.start()])):
            continue
        altrove = [r for r in parole if e_lui(r)]
        if len(altrove) == 1:
            return f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{' '.join(parti)}», che sta alla riga {altrove[0]}: la sua casella e' {lettere}{altrove[0]}." + insisti
        if not altrove:
            return (f"NON SCRITTO: {lettere}{riga} e' nella riga di «{chi[riga][:60]}», e tu parli di «{' '.join(parti)}», che in questo foglio non c'e'. Se va messo nel foglio e' una riga nuova: pc_foglio con «che»: «aggiungi» e tutti i suoi dati." + insisti)
    return ""


def _dal_nome(dati: bytes, a: dict, detto: str) -> str:
    """Lo stesso con «quale»: «Piero Pace» e la spiegazione che parla di Ivo Conti, che nel foglio non c'e' ancora (31/12/2026: i suoi 5 metri sono finiti a Piero). Solo fra due persone."""
    chi, parole, colonne = _righe(dati, a)
    sue = [r for r, n in chi.items() if liscio(n) == liscio(a["quale"]).strip()]
    if len(sue) != 1 or not _NOME.fullmatch(chi[sue[0]]):
        return ""
    col = next((c for c, n in valori_mancanti._apri(dati, a)[2].nomi.items() if liscio(str(n or "")) == liscio(a.get("colonna") or "")), None)
    return di_un_altro(chi, parole, colonne, _lettere(col), sue[0], detto, a.get("valore")) if col is not None else ""


def _lettere(n) -> str:
    if not isinstance(n, int):
        return str(n)
    fuori = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        fuori = chr(65 + r) + fuori
    return fuori


async def guarda(stato: dict, a: dict, spiegazione, chiedi) -> str:
    """Il rifiuto, con la chiamata giusta: una volta sola per ogni casella. "" = si puo' scrivere, o non si sa."""
    m, quale = _CASELLA.fullmatch(str(a.get("casella") or "").strip()), isinstance(a.get("quale"), str) and a["quale"].strip()
    if a.get("che") != "scrivi" or not (m or quale) or not str(spiegazione or "").strip():
        return ""
    questa = (str(a.get("file")), str(a.get("casella") or "").upper(), liscio(quale or ""), liscio(str(a.get("colonna") or "")))
    if questa in stato.get("caselle_di_altri", ()):
        return ""
    dati, _nome = await valori_mancanti._letto(a, chiedi)
    no = ""
    if dati:
        with contextlib.suppress(Exception):   # un foglio che non si capisce: lo dice il PC
            no = await argini.in_corsia("documenti", lambda: _dal_nome(dati, a, str(spiegazione)) if quale else di_un_altro(*_righe(dati, a), m[1].upper(), int(m[2]), str(spiegazione), a.get("valore")))
    if no:
        stato.setdefault("caselle_di_altri", set()).add(questa)
    return no
