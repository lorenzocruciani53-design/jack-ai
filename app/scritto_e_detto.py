"""«Conti Ivan: 5,50», e nel foglio accanto a Conti Ivan Jack ha scritto 5,60 (1/1/2027).

Provando Jack con un'AI vera: le medie le aveva scritte nel foglio, e poi nella risposta le ha rifatte a mente, con altri numeri. Chi legge non sa a quale credere. Qui si tiene a mente quello che e' stato scritto in un foglio
in questa richiesta, riga per riga, e si guarda se la risposta, nella stessa colonna e accanto allo stesso nome, dice un altro numero. Una volta sola. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_NUMERO = re.compile(r"(?:€ ?)?(-?)(\d{1,3}(?:\.\d{3})+|\d{1,9})(?:([.,])(\d{1,4}))?(?: ?(?:€|euro|eur|%|h|ore|ora|kg|g|pz|pezzi|bottiglie|punti|l|m|mq|km|°))?", re.IGNORECASE)
_RILETTA = re.compile(r"^\s*- riga \d+: (.+)$", re.M)   # «- riga 4: Giorno: 01/12/2026 | Entrata: 09:00 | Ore: 3»
_SOMMA = re.compile(r"\s*=.{0,200}?[A-Z]{1,3}\$?\d{1,7}\s?:\s?\$?[A-Z]", re.S)   # una formula su un pezzo di colonna
_MASSIMO = 2000


def _quanto(x) -> tuple[float, int] | None:
    """(il numero, quante cifre dopo la virgola)."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x), 9
    m = _NUMERO.fullmatch(" ".join(str(x or "")[:40].replace("*", "").split()))
    if not m:
        return None
    intero, segno, dopo = m[2].replace(".", ""), m[3], m[4] or ""
    if segno == "." and "." in m[2]:
        return None
    return float(f"{m[1]}{intero}.{dopo or 0}"), len(dopo)


def _coppie(righe) -> list[dict[str, str]]:
    return [r for r in righe if isinstance(r, dict)] if isinstance(righe, (list, tuple)) else []


def _sue_righe(a: dict) -> list[dict[str, str]]:
    """Le righe di una chiamata; in un foglio nuovo possono essere valori in fila, coi nomi delle colonne nella prima."""
    righe = a.get("righe")
    if a.get("che") == "foglio" and isinstance(righe, (list, tuple)) and len(righe) > 1 and all(isinstance(r, (list, tuple)) for r in righe):
        testa = next((i for i, r in enumerate(righe[:3]) if sum(bool(str(v or "").strip()) for v in r) > 1), 0)
        return [{str(n): v for n, v in zip(righe[testa], r) if str(n or "").strip()} for r in righe[testa + 1:]]
    return _coppie(righe)


def alla_cieca(a: dict, colonne_sue=()) -> bool:
    """Scrive in piu' righe dei numeri che ha fatto lui, o la somma di caselle che non ha letto. Una casella sola col dato dell'utente, o una formula riga per riga, no: quella la calcola il foglio."""
    che, valori = a.get("che"), a.get("valori")
    if che == "scrivi":
        return not colonne_sue and bool(_SOMMA.match(str(a.get("valore") or "")))
    if che == "colonna":
        return isinstance(valori, (list, tuple)) and sum(_quanto(v) is not None for v in valori) >= 2
    if che == "aggiungi" and not colonne_sue and any(isinstance(v, str) and _SOMMA.match(v) for r in _coppie(a.get("righe")) for v in r.values()):   # il totale di una colonna appena fatta da Jack va bene
        return True
    return che in ("compila", "aggiungi", "foglio") and sum(any(_quanto(v) is not None for v in r.values()) for r in _sue_righe(a)) >= 2


_DA_SOLI = re.compile(r"Si sono aggiornati da soli i conti: ([^\n]{1,6000})")
_UNO_DA_SOLO = re.compile(r"(?P<dove>(?:[^;!\n]{1,60}!)?[A-Z]{1,3}\d{1,7}) \(«([^»\n]{1,120})»\) da [^;\n]{0,40}? a ([^;\n]{1,40}?)(?=;|\.?$)")


def _unita(x) -> str:
    """«12 ore» e «120 €» della stessa persona sono due cose."""
    t = str(x).lower()
    return next((u for u, come in (("€", r"€|\beuro"), ("%", r"%"), ("ore", r"\bore\b|\bh\b|\d:\d\d"), ("kg", r"\bkg\b")) if re.search(come, t)), "")


def _ricalcolati(stato: dict, testo: str) -> None:
    """«Offerte!C4 («Chiave blindata + telecomando») da 60,00 € a 62,00 €»: il foglio quel conto l'ha rifatto da solo, e la risposta diceva 66 (1/1/2027). Vale anche col nome che sta nella stessa riga: «Casa nuova»."""
    for m in _DA_SOLI.finditer(testo[:60_000]):
        for u in list(_UNO_DA_SOLO.finditer(m[1]))[:60]:
            if (q := _quanto(u[3])) is None:
                continue
            nomi, suo = {liscio(u[2]).strip()}, liscio(u[2]).strip()
            for t in list((stato.get("documenti_letti") or {}).values())[:12]:
                righe = [[liscio(c).strip() for c in riga.split(" | ")] for riga in str(t or "")[:200_000].split("\n") if " | " in riga]
                for celle in righe:
                    if suo in celle:   # un nome che sta anche in un'altra riga («Chiave») non e' di questa
                        nomi |= {c for c in celle[:3] if re.search(r"[^\W\d_]{3}", c) and len(c) < 80 and _quanto(c) is None and c != "(vuota)" and sum(c in r for r in righe) == 1}
            for n in nomi:
                stato.setdefault("rifatti_dal_foglio", {}).setdefault(n, {})[u["dove"].strip().upper()] = (q[0], _unita(u[3]))


def segna(stato: dict, azione: str, a: dict, esito) -> None:
    """Dopo una chiamata riuscita: che numero c'e' adesso accanto a ogni nome."""
    if azione == "annulla":
        stato.pop("numeri_scritti", None)
        stato.pop("rifatti_dal_foglio", None)
        return
    if azione != "foglio" or not isinstance(esito, dict) or not int(esito.get("quanti") or 0) or len(stato.get("numeri_scritti") or ()) > _MASSIMO:
        return
    righe, che = [], str(a.get("che") or "")
    _ricalcolati(stato, str(esito.get("testo") or ""))
    if che in ("compila", "aggiungi", "foglio"):
        righe = _sue_righe(a)
        if che == "foglio":   # le formule: il loro risultato lo dice il foglio, riletto
            righe = [*righe, *(dict(p.split(": ", 1) for p in r.split(" | ") if ": " in p) for r in _RILETTA.findall(str(esito.get("testo") or "")[:60_000]))]
    elif che == "scrivi" and a.get("quale") and a.get("colonna") and not a.get("tutte"):
        righe = [{"": a["quale"], str(a["colonna"]): a.get("valore")}]
    elif che == "colonna":
        righe = [dict(p.split(": ", 1) for p in r.split(" | ") if ": " in p) for r in _RILETTA.findall(str(esito.get("testo") or "")[:60_000])]
        righe = [{k: v for k, v in r.items() if k == str(a.get("nome_colonna")) or _quanto(v) is None} for r in righe]
    for r in righe[:_MASSIMO]:
        nomi = [liscio(str(v)).strip() for v in r.values() if isinstance(v, str) and len(v) < 80 and re.search(r"[^\W\d_]{2}", v) and not v.lstrip().startswith("=")]
        for colonna, v in r.items():
            if (q := _quanto(v)) is None or not (dove := liscio(str(colonna)).strip()):
                continue
            for n in nomi[:3]:
                stato.setdefault("numeri_scritti", {}).setdefault(n, {})[dove] = q[0]


def _uguali(detto: tuple[float, int], scritto: float) -> bool:
    """«5,6» e 5,60 si'; «7,1» e 7,06 anche: l'ha arrotondato chi racconta."""
    n, cifre = detto
    return abs(n - scritto) <= 0.5 * 10 ** -min(cifre, 4) + 1e-9


def diversi(stato: dict, risposta) -> list[tuple[str, str, str, float]]:
    """[(il nome, la colonna, il numero detto, quello scritto nel foglio)]."""
    gente = stato.get("numeri_scritti") or {}
    # «Totale» in due fogli, o un nome di cui si e' scritto anche un altro numero: quale intende non si sa (ricontrollo dell'1/1/2027)
    da_soli = {n: next(iter(v.values())) for n, v in (stato.get("rifatti_dal_foglio") or {}).items() if len(v) == 1 and n not in gente}
    if not (gente or da_soli) or not isinstance(risposta, str):
        return []
    fuori, testa = [], []
    for riga in risposta[:40_000].split("\n"):
        if riga.count("|") >= 2:
            celle = [" ".join(c.replace("*", "").split()) for c in riga.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in celle if c):
                continue
            if not testa:
                testa = [liscio(c).strip() for c in celle]
                continue
            chi = next((n for c in celle if (n := liscio(c).strip()) in gente), None)
            for i, c in enumerate(celle):
                if chi and i < len(testa) and testa[i] in gente[chi] and (q := _quanto(c)) and not _uguali(q, gente[chi][testa[i]]):
                    fuori.append((next(x for x in celle if liscio(x).strip() == chi), testa[i], c, gente[chi][testa[i]]))
            continue
        testa = []
        # «- **Conti Ivan**: 5,50»: un nome e un numero soli, e di lui ne e' stato scritto uno solo
        m = re.fullmatch(r"\s{0,6}(?:[-*•]\s{1,4}|\d{1,3}[.)]\s{1,4})?(\S.{1,68}?\S)\s{0,4}(?::|→|=| [–—-] )\s{0,4}(\S.{0,24}?)\s{0,3}[.;,]?\s{0,4}", riga.replace("*", "")) if len(riga) < 120 else None
        # «- Casa nuova: 66,00 € (chiave 24 € + telecomando 42 €)»: un conto che il foglio ha rifatto da solo
        solo = re.fullmatch(r"\s{0,6}(?:[-*•]\s{1,4})?(\S.{1,68}?\S)\s{0,4}(?::|→|=| [–—-] )\s{0,4}(\d[\d.,]{0,12}(?: ?(?:€|euro|%|kg|ore|h))?)(?:\s{1,3}\([^()\n]{0,160}\))?\s{0,3}[.;,]?\s{0,4}", riga.replace("*", "")) if da_soli and len(riga) < 300 else None
        if solo and (vero := da_soli.get(liscio(solo[1]).strip())) is not None and (q := _quanto(solo[2])) and not _uguali(q, vero[0]) and ((di := _unita(solo[2])) == vero[1] or di in ("", "€") and vero[1] in ("", "€")):
            fuori.append((solo[1].strip(), "il conto che il foglio fa da solo", solo[2], vero[0]))
            continue
        if m and (sua := gente.get(liscio(m[1]).strip())) and len(sua) == 1 and (q := _quanto(m[2])) and not _uguali(q, next(iter(sua.values()))):
            fuori.append((m[1].strip(), next(iter(sua)), m[2], next(iter(sua.values()))))
    return fuori


def _bello(n: float) -> str:
    return f"{n:.4f}".rstrip("0").rstrip(".").replace(".", ",")


def manca(stato: dict, risposta) -> str:
    """Che cosa non va nella risposta. "" = dice quello che ha scritto. Una volta sola."""
    if stato.get("scritto_e_detto") or not (no := diversi(stato, risposta)):
        return ""
    stato["scritto_e_detto"] = True
    return ("nella risposta dici " + "; ".join(f"«{chi}», {dove}: {detto}, e nel foglio c'e' {_bello(vero)}" for chi, dove, detto, vero in no[:8])
            + ". Dev'essere lo stesso numero. Se fra i CONTI GIA' FATTI c'è quello del foglio, correggi la risposta e non rifare il conto a mente; se invece è sbagliato il foglio, correggilo adesso con pc_foglio e poi rispondi")
