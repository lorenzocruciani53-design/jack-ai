"""Una riga copiata dal documento dice quello che dice il documento (26/12/2026).

Cinque guide di un'autoscuola da mettere nel programma. Nel foglio l'ultima diceva «automatico», e nel modulo c'e' la casella «Cambio automatico»: l'AI ha scritto «no» in tutte e cinque, e Elisa Marra si
trovava la macchina col cambio manuale. La colonna si chiama «Cambio», la casella «Cambio automatico»: quello che manca al nome della colonna e' proprio quello che c'e' scritto nella riga. Lo stesso quando
in un campo e' finito il dato della riga di sopra. Qui si ritrova la riga del documento e si rimette quello che dice lei; mai se di quella cosa ha parlato l'utente («tutte col manuale»). Solo codice, sul server."""
from __future__ import annotations

import re

from . import pc_pagina
from .quale_riga import liscio

_PICCOLE = frozenset("di del della delle dei degli il lo la le un una con per e in al alla of the and with von der die das mit und du de des les el los las y con do da dos das os as".split())
_NUMERI = re.compile(r"^[\d\s.,:/€%+-]+$")


def _parole(x) -> frozenset:
    """Le parole di una casella, senza ordine: «Elisa Marra» e «Marra Elisa», «9:00» e «09:00» sono la stessa cosa."""
    return frozenset((p.lstrip("0") or "0") if p.isdigit() else p for p in re.findall(r"[^\W_]+", liscio(str("" if x is None else x)[:300])))


def _nome(x) -> frozenset:
    parole = _parole(re.sub(r"\([^)]{0,80}\)", " ", str(x or "")))
    return frozenset(parole - _PICCOLE) or parole


def tabelle(testo) -> list[tuple[list[str], list[list[str]]]]:
    """[(colonne, righe)] delle tabelle di un documento letto: «Giorno | Ora | Allievo», e sotto le righe con lo stesso numero di caselle."""
    fuori, testa, righe = [], [], []
    for riga in [*str(testo or "")[:200_000].splitlines()[:4000], ""]:
        celle = [c.strip() for c in riga.split(" | ")] if " | " in riga else []
        if testa and len(celle) == len(testa):
            righe.append(celle)
            continue
        if testa and righe:
            fuori.append((testa, righe))
        testa, righe = [], []
        if len(celle) >= 3 and sum(bool(c) for c in celle) >= 3 and len(set(celle)) == len(celle) and not any(re.search(r"\d", c) for c in celle):
            testa = celle
    return fuori


def _quale(righe: list[list[str]], valori: list[frozenset]) -> int | None:
    """La riga del documento che ha dentro piu' caselle di quella da registrare, se e' una sola."""
    punti = []
    for i, r in enumerate(righe):
        sue = [_parole(c) for c in r]
        punti.append((sum(v in sue for v in valori), i))
    punti.sort(key=lambda p: (-p[0], p[1]))
    if not punti or punti[0][0] < 2 or punti[0][0] * 2 < len(valori) or len(punti) > 1 and punti[1][0] == punti[0][0]:
        return None
    return punti[0][1]


def spunta(colonne: list[str], righe: list[list[str]], casella: str) -> tuple[int, frozenset] | None:
    """(la colonna, che cosa ci deve essere scritto) per una casella del modulo: «Cambio automatico» = colonna «Cambio», «automatico». Un insieme vuoto = la colonna si chiama come la casella, e dice si' o no."""
    voluto = _nome(casella)
    trovate = []
    for i, c in enumerate(colonne):
        suo = _nome(c)
        if not suo or not suo <= voluto:
            continue
        resto = voluto - suo
        scritte = [_parole(r[i]) - _PICCOLE for r in righe if r[i]]
        if not resto and any(pc_pagina.si_o_no(r[i]) is not None or r[i].strip().lower() in ("x", "✓", "✔") for r in righe):
            trovate.append((i, frozenset()))
        elif resto and any(resto <= s for s in scritte):
            trovate.append((i, frozenset(resto)))
    return trovate[0] if len(trovate) == 1 else None


def spunte(testo, riga: str, caselle: list[str]) -> dict[str, bool]:
    """Come vanno le caselle del modulo per quella riga del documento («sabato 23 | 10:00 | … | automatico»): {"Cambio automatico": True}. Quelle di cui il documento non parla non ci sono."""
    voluta = " ".join(str(riga or "").replace("|", " ").split())
    for colonne, righe in tabelle(testo) if caselle and len(voluta) >= 8 else ():
        for r in righe:
            if " ".join(" ".join(r).split())[:len(voluta)] == voluta or " ".join(" ".join(c for c in r if c not in ("", "-")).split())[:len(voluta)] == voluta:
                return {c: si for c in caselle if (dove := spunta(colonne, righe, c)) and (si := dice(r[dove[0]], dove[1])) is not None}
    return {}


def dice(cella: str, voluto: frozenset) -> bool | None:
    """La casella del modulo va spuntata, per quella riga del documento? None = non si sa."""
    if voluto:
        return bool(voluto <= _parole(cella)) if cella.strip() else None
    return True if cella.strip().lower() in ("x", "✓", "✔") else False if not cella.strip() or cella.strip() in ("-", "–", "—", "/") else pc_pagina.si_o_no(cella)


def _ne_parla(chiesto: str, parole) -> bool:
    """L'utente ha detto qualcosa di quella casella, o quel dato: lo decide lui, non il foglio."""
    dette = _parole(chiesto)
    radici = {p[:5] for p in dette if len(p) >= 4}
    return any(p in dette or len(p) >= 4 and p[:5] in radici for p in parole if p not in _PICCOLE)


def correggi(stato: dict, righe: list[dict], campo, chiesto) -> list[str]:
    """Cambia, nelle righe da registrare, quello che non torna col documento da cui vengono; dice che cosa. campo(nome) = il campo del modulo ({"t", "n", …}) o None."""
    chiesto, fuori = str(chiesto or "")[:6000], []
    documenti = [(d, t) for d, t in list((stato.get("documenti_letti") or {}).items())[-8:] if " | " in str(t)]
    if not documenti or not righe:
        return fuori
    tutte = [(d, *x) for d, t in documenti for x in tabelle(t)]
    for r in righe:
        campi = {k: c for k in r if k.lower() != "riga" and (c := campo(k))}
        dati = {k: v for k, v in r.items() if k in campi and campi[k]["t"] not in ("casella", "scelta") and str(v or "").strip()}
        valori = [_parole(v) for v in dati.values() if _parole(v)]
        trovate = [(d, colonne, sue, i) for d, colonne, sue in tutte if (i := _quale(sue, valori)) is not None]
        if len(trovate) != 1:
            continue
        _d, colonne, sue, i = trovate[0]
        for k, c in campi.items():
            if c["t"] == "casella":
                if not (dove := spunta(colonne, sue, c["n"])) or _ne_parla(chiesto, _nome(c["n"])):
                    continue
                giusta = dice(sue[i][dove[0]], dove[1])
                messa = r[k] if isinstance(r[k], bool) else pc_pagina.si_o_no(r[k])
                if giusta is None or bool(messa) == giusta:
                    continue
                r[k] = "sì" if giusta else "no"
                fuori.append(f"«{_di_chi(dati)}»: «{c['n'][:40]}» {'spuntata' if giusta else 'non spuntata'}, perche' nel documento c'e' scritto «{(sue[i][dove[0]] or 'niente')[:40]}»")
            elif c["t"] != "scelta" and str(r[k] or "").strip():
                stesse = [n for n, x in enumerate(colonne) if _nome(x) and _nome(x) == _nome(c["n"])]
                if len(stesse) != 1 or not (giusto := sue[i][stesse[0]].strip()) or _parole(giusto) == _parole(r[k]):
                    continue
                if _parole(r[k]) not in [_parole(x[stesse[0]]) for n, x in enumerate(sue) if n != i] or _ne_parla(chiesto, _parole(r[k])):   # solo se e' il dato di un'altra riga: scritto in un altro modo va bene
                    continue
                if _NUMERI.match(giusto) and not _NUMERI.match(str(r[k])):
                    continue
                fuori.append(f"«{_di_chi(dati)}»: in «{c['n'][:40]}» ci va «{giusto[:60]}», come nel documento, non «{str(r[k])[:60]}»")
                r[k] = giusto
    return fuori


_SCRITTI = ("campo di testo", "area di testo", "menu a tendina", "campo")


def a_mano(stato: dict, elenco: dict, scelte: dict, chiesto) -> list[dict]:
    """Il modulo riempito un campo alla volta, un attimo prima di «Aggiungi guida»: quello che non torna con la riga del documento, da rimettere a posto. [{"numero", "nome", "testo"} o {..., "metti": True/False}]."""
    r, tipi = {}, {}
    for n, (tipo, nome, dentro) in elenco.items():
        if not nome or nome in r or tipo not in (*_SCRITTI, "casella"):
            continue
        if tipo == "casella" and dentro.startswith(("spuntat", "non spuntat")):
            r[nome], tipi[nome] = "sì" if dentro.startswith("spuntat") else "no", (n, "casella")
        elif tipo != "casella" and str(dentro or "").strip():
            r[nome], tipi[nome] = dentro, (n, tipo)
    if sum(t != "casella" for _n, t in tipi.values()) < 3:
        return []
    com_era = dict(r)
    correggi(stato, [r], lambda k: {"t": tipi[k][1], "n": k} if k in tipi else None, chiesto)
    fuori = []
    for k, v in r.items():
        if v == com_era[k]:
            continue
        if tipi[k][1] == "casella":
            fuori.append({"numero": tipi[k][0], "nome": k, "testo": "", "metti": v == "sì"})
        else:
            voci = scelte.get(pc_pagina.piano(k)) or []
            fuori.append({"numero": tipi[k][0], "nome": k, "testo": next((x for x in voci if _parole(x) == _parole(v)), v)})
    return fuori


def _di_chi(dati: dict) -> str:
    con_lettere = [str(v) for v in dati.values() if re.search(r"[^\W\d_]{3}", str(v))]
    return " · ".join((con_lettere or [str(v) for v in dati.values()])[:3])[:90]


def nota(corrette: list[str]) -> str:
    return "\n(Dall'app: ho registrato come dice il documento. " + "; ".join(corrette[:8]) + ".)" if corrette else ""
