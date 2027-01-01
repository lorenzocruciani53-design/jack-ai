"""«Uniscimi i due elenchi del coro, ognuno una volta sola, e il telefono e la mail presi da dove ci sono» (1/1/2027).

Provando Jack con un'AI vera: quattordici persone, tutte, in ordine, e a Marta Conti e a Bruno Tozzi il telefono vuoto. Nell'altro elenco c'era. La risposta diceva «telefono e mail presi da dove c'erano».
Mettere insieme due tabelle e' un lavoro da programma: prima che il foglio nuovo sia scritto, le caselle vuote si cercano per nome nei documenti letti in questa richiesta.
- pulito(): le riempie, quando il valore e' uno solo; se in due elenchi ce n'e' uno diverso non sceglie, e lo dice. E se deve unire gli elenchi e qualcuno e' rimasto fuori, lo fa rimettere (una volta).
Solo regole, niente AI. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_GENERI = (("il telefono", re.compile(r"\btel|\bcell|\bphone|\bmobile|\bnumero(?: di)?(?: tel| cell|$)|\brecapito tel")), ("la mail", re.compile(r"mail|\bposta\b")), ("l'indirizzo", re.compile(r"indirizz|\bvia\b|residenz|\baddress")),
           ("la data di nascita", re.compile(r"nascit|\bnat[oa]\b|birth")), ("il codice fiscale", re.compile(r"codice fisc|^c\.? ?f\.?$|^cod\.? fisc")), ("la citta'", re.compile(r"\bcitta\b|\bcomune\b|\bcity\b")), ("l'IBAN", re.compile(r"\biban\b")), ("la partita IVA", re.compile(r"partita iva|p\.? ?iva")))
_COGNOME, _NOME = re.compile(r"\bcognome|\bsurname|\blast name"), re.compile(r"\bnome\b|\bnominativo|\bname\b|\bcontatto\b|\bsoci[oa]\b|\bclient[ei]\b|\balliev[oi]\b|\balunn[oi]\b|\biscritt[oi]\b|\bpersona\b|\bragione sociale|\bditta\b|\bfornitor[ei]\b")
_UNISCE = re.compile(r"\bunisc\w*|\bunir\w*|\bunit[oaie]\b|\bfond(?:i|ere|imi|ili)\b|\b(?:mett\w*|metter\w*) (?:tutt[oi] )?insieme|\b(?:un|uno|una) (?:sol[oa]|unic[oa])\b|\b(?:elenco|foglio|file|lista|rubrica|tabella) (?:sol[oa]|unic[oa])\b|\bmerge\b|\bcombin\w+|\bone (?:single )?(?:list|file|sheet)\b")
_VUOTA = re.compile(r"\s*(?:\(vuota\)|[-–—/.?]*|n\.?d\.?|n/a|none|null|manca(?:nte)?|non (?:c'e|presente|disponibile|indicat[oa]))\s*", re.I)
_LA_VUOLE_VUOTA = re.compile(r"\bvuot\w+|\bin bianco\b|\ba mano\b|\bda (?:riempire|compilare|scrivere|completare)\b|\bli (?:metto|scrivo|riempio) io\b|\b(?:la|lo|li|le) (?:riempio|compilo|completo|scrivo) io\b|\bblank\b|\bempty\b")
_MASSIMO = 3000


def _genere(nome) -> str:
    n = liscio(nome).strip()
    return next((g for g, r in _GENERI if r.search(n)), "") if len(n) < 40 else ""


def _vuoto(v) -> bool:
    return v is None or bool(_VUOTA.fullmatch(str(v)))


def _chi(campi: list, quali: list[int]) -> frozenset:
    return frozenset(re.findall(r"[^\W\d_]{2,}", liscio(" ".join(str(campi[i]) for i in quali if i < len(campi) and not _vuoto(campi[i])))))


def _colonne(testa: list) -> tuple[list[int], dict[int, str]]:
    """(le colonne del nome, {colonna: che cosa c'e'}). [] = non e' una tabella di persone."""
    piani = [liscio(c).strip() for c in testa]
    generi = {i: g for i, c in enumerate(testa) if (g := _genere(c))}
    nomi = [next((i for i, p in enumerate(piani) if r.search(p) and i not in generi and (r is _COGNOME or not _COGNOME.search(p) or "nome e cognome" in p or "cognome e nome" in p)), None) for r in (_COGNOME, _NOME)]
    return list(dict.fromkeys(i for i in nomi if i is not None)), generi


def _tabelle(testo: str) -> list[tuple[list[str], list[list[str]]]]:
    """Le tabelle di persone di un documento letto: «a | b | c», o un csv con «;» o col tabulatore."""
    fuori, adesso = [], None
    for riga in str(testo or "").splitlines()[:_MASSIMO]:
        segno = next((s for s in (" | ", ";", "\t") if s in riga), "")
        campi = [c.strip() for c in riga.split(segno)] if segno else []
        if len(campi) < 2:
            adesso = adesso if riga.strip() and not riga.lstrip().startswith("[") else None
            continue
        nomi, generi = _colonne(campi)
        if nomi and generi and not any(re.search(r"\d{4}|@", c) for c in campi):
            adesso = (campi, [])
            fuori.append(adesso)
        elif adesso:
            adesso[1].append(campi)
    return [t for t in fuori if t[1]]


def _schedario(testi) -> tuple[dict, dict]:
    """({(chi, che cosa): {valore nudo: valore}}, {chi: come si scrive}) da tutti gli elenchi letti."""
    sa, gente = {}, {}
    for testo in testi:
        for testa, righe in _tabelle(testo):
            nomi, generi = _colonne(testa)
            visti = [_chi(r, nomi) for r in righe]
            for r, chi in zip(righe, visti):
                if not chi or visti.count(chi) > 1:   # due «Ugo Conti» nello stesso elenco: non si sa di chi e'
                    continue
                gente.setdefault(chi, " ".join(r[i] for i in sorted(nomi, reverse=bool(_COGNOME.search(liscio(testa[nomi[0]])) and len(nomi) > 1)) if i < len(r)))
                for i, g in generi.items():
                    if i < len(r) and not _vuoto(r[i]):
                        nudo = re.sub(r"\D", "", r[i])[-9:] if g == "il telefono" else re.sub(r"\W", "", liscio(r[i]))
                        sa.setdefault((chi, g), {}).setdefault(nudo, r[i])
    return sa, gente


def _le_righe(a: dict) -> list[tuple[list, list]]:
    """Le tabelle che sta per scrivere: [(i nomi delle colonne, le righe)], le righe sono quelle vere (liste o dizionari), da cambiare li'."""
    fuori = []
    for f in [a, *(f for f in a.get("fogli") or () if isinstance(f, dict))]:
        for k in ("righe", "tabella"):
            righe = f.get(k)
            if not isinstance(righe, list) or len(righe) < 2:
                continue
            if all(isinstance(r, dict) for r in righe):
                fuori.append((list(dict.fromkeys(str(c) for r in righe for c in r)), righe))
            elif all(isinstance(r, list) for r in righe):
                fuori.append(([str(c) for c in righe[0]], righe[1:]))
    return fuori


def nel_foglio(stato: dict, a: dict) -> tuple[dict, str]:
    """Le righe da aggiungere a un foglio che c'e' gia' («aggiungimi al foglio dei soci quelli dell'altro elenco»): lo stesso. (la chiamata, la nota)"""
    righe = a.get("righe")
    if a.get("che") != "aggiungi" or not isinstance(righe, list) or not righe or not all(isinstance(r, dict) for r in righe):
        return a, ""
    nuovo = {"formato": "excel", "righe": [dict(r) for r in righe] + [{}]}   # con una riga sola non sarebbe una tabella
    _a, nota, _no = pulito(stato, nuovo, unisce=False)
    return ({**a, "righe": nuovo["righe"][:-1]}, nota) if nota else (a, "")


def pulito(stato: dict, a: dict, unisce: bool = True) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per Jack, il rifiuto)"""
    if str(a.get("formato") or "") not in ("excel", "csv", "word", "pdf", "contatti") or a.get("azione") == "cambia_testo" or not (tabelle := _le_righe(a)):
        return a, "", ""
    from . import estranei   # solo qui: si appoggia a tante altre
    letti = [str(t) for t in (stato.get("documenti_letti") or {}).values() if t]
    sa, gente = _schedario(letti)
    if not gente or _LA_VUOLE_VUOTA.search(chiede := liscio(estranei.intera(stato))):   # «la colonna del telefono lasciala vuota, la riempio io»
        return a, "", ""
    messi, diversi, scritti, da_persone = [], [], set(), False
    for testa, righe in tabelle:
        nomi, generi = _colonne(testa)
        if not nomi:
            continue
        da_persone = True
        for r in righe:
            campi = [r.get(c) for c in testa] if isinstance(r, dict) else list(r)
            if not (chi := _chi(campi, nomi)):
                continue
            scritti.add(chi)
            for i, g in generi.items():
                if i < len(campi) and not _vuoto(campi[i]) or not (valori := sa.get((chi, g))):
                    continue
                if len(valori) > 1:
                    diversi.append(f"{g} di {gente[chi]} ({' o '.join(list(valori.values())[:3])})")
                    continue
                valore = next(iter(valori.values()))
                if isinstance(r, dict):
                    r[testa[i]] = valore
                else:
                    r.extend([""] * (i + 1 - len(r)))
                    r[i] = valore
                messi.append(f"{g} di {gente[chi]}")
    nota = f" (Ho riempito io le caselle vuote che negli elenchi letti c'erano: {', '.join(messi[:20])}{f' e altre {len(messi) - 20}' if len(messi) > 20 else ''}. Il file e' gia' giusto, non rifarlo.)" if messi else ""
    nota += f" (Queste caselle le ho lasciate vuote, perche' negli elenchi ci sono due valori diversi: {'; '.join(diversi[:8])}. Dillo all'utente.)" if diversi else ""
    fuori = [v for chi, v in gente.items() if unisce and not any(chi <= s or s <= chi for s in scritti)] if da_persone and len(letti) > 1 and _UNISCE.search(chiede) else []
    if fuori and len(fuori) * 2 < len(gente) and not stato.get("uniti_detti"):
        stato["uniti_detti"] = True
        return a, "", (f"NON SCRITTO: l'utente vuole gli elenchi uniti, e nelle tue righe non ci sono: {', '.join(fuori[:30])}. Rimanda la stessa chiamata con tutti, {len(gente)} in tutto, ognuno una volta sola. "
                       "Se qualcuno non ci deve andare, ripeti questa stessa chiamata: la prossima volta passa.")
    return a, nota, ""
