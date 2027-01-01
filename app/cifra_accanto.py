"""«Chi manca: Anna Ferri (30 €)», e nel foglio accanto ad Anna Ferri c'e' 45 (1/1/2027).

Un'AI vera ha letto bene chi non aveva pagato, e sbagliato la cifra di una persona: trenta era la quota di un'altra. Chi le scrive chiede i soldi sbagliati. Qui si guarda riga per riga della risposta:
un nome che sta in una tabella letta adesso, una cifra sola in euro accanto, e quella cifra non c'e' in nessuna riga che parla di quella persona, che di cifre ne ha una sola.
Se ne ha due (un acconto, uno sconto) puo' essere un conto: sta zitto. Solo regole. Sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_NOME = re.compile(r"[^\W\d_][^\W\d_'’.-]{1,20}(?: [^\W\d_][^\W\d_'’.-]{1,20}){1,3}")
_CIFRA = re.compile(r"(?:€ ?)?(\d{1,3}(?:\.\d{3})+|\d{1,7})(?:,(\d{1,2})|\.(\d{1,2}))?(?: ?(?:€|euro|eur))?", re.IGNORECASE)
_EURO = re.compile(r"(?:€ ?(?P<a>\d[\d.,]{0,12}\d|\d))|(?<![\d.,])(?P<b>\d[\d.,]{0,12}\d|\d) ?(?:€|euro\b|eur\b)", re.IGNORECASE)
_NUMERI = re.compile(r"(?<![\d.,/:])(?<!\d-)\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?(?![\d/:-])|(?<![\d.,/:])(?<!\d-)\d{1,7}(?:[.,]\d{1,2})?(?![\d/:-]|[.,]\d)")
_UN_CONTO = re.compile(r"\b(?:total\w*|in tutto|complessiv\w*|somma|insieme|media|scont\w*|divis\w*|a testa|arretrat\w*|mor[ao]|interess\w*|rest\w{1,3}|ancora|differenz\w*|mesi|volte|rate?|x|per(?= ?\d)) ?\b")
# «Anna Ferri (30 €)», «Anna Ferri deve ancora 30 €»: la quota. «Ha gia' dato 20», «15 di tessera», «passa a 50» sono altre cifre
_LA_QUOTA = set("deve devono dare pagare versare quota importo sua la il di del della per e non ha pagato manca mancante euro eur mese corso attende da a in cifra iscritto iscritta chi no si".split()) | set(
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre owes due unpaid fee".split())
_MASSIMO = 120_000
# La colonna dei soldi. Con le ore, i pezzi o il numero della camera accanto al nome, gli euro della risposta sono un conto
_DI_SOLDI = re.compile(r"€|\b(?:euro|eur|quot\w*|import\w*|prezz\w*|cost\w*|total\w*|dovut\w*|da dare|da pagare|da versare|saldo|tariff\w*|somm\w*|stipend\w*|compens\w*|canon\w*|rat[ae]|affitt\w*|spes[ae]|amount|price|fee|due|betrag|montant|importe)\b")
# «10 euro l'ora», «aumentale del 10 per cento»: la cifra giusta non e' quella scritta
_FA_I_CONTI = re.compile(r"%|\bper cento\b|\b(?:all'|l')ora\b|\b(?:a|per) (?:notte|persona|testa|giorno|pezzo|settimana|mese)\b|\baument\w*|\bgia (?:dat|pagat|vers)\w*|\baggiung\w*|\bmeno\b|\bpiu\b|\bsconto\b|\braddoppi\w*|\bmeta\b")
_NON_CIFRE = re.compile(r"\S+\.[a-z]{2,4}\b|\b(?:19|20)\d\d\b|\b\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\b|\b\d{1,2} (?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\w*")


def _quanto(t: str) -> float | None:
    m = _CIFRA.fullmatch(" ".join(t.split()))
    return float(m[1].replace(".", "") + "." + (m[2] or m[3] or "0")) if m else None


def _tabelle(testi) -> tuple[dict[frozenset, tuple[str, set, set]], list[str]]:
    """({le parole del nome: (com'e' scritto, le cifre della sua riga, quelle che sono soldi)}, tutte le righe)."""
    gente: dict[frozenset, tuple[str, set, set]] = {}
    testa: list[str] = []
    righe = [r for t in testi for r in str(t or "")[:_MASSIMO].split("\n")][:6000]
    for r in righe:
        celle = [c.strip() for c in re.split(r" \| |;|\t", r)]
        if not 2 <= len(celle) <= 40:
            continue
        if not re.search(r"\d", r) and sum(bool(c) for c in celle) >= 2 and (not testa or _DI_SOLDI.search(liscio(r))):
            testa = [liscio(c) for c in celle]
        nomi = [c for c in celle if _NOME.fullmatch(c) and c[0].isupper()]
        cifre = {q for c in celle if (q := _quanto(c)) is not None}
        if len(nomi) == 1 and cifre:
            chi = frozenset(liscio(nomi[0]).split())
            sua = gente.setdefault(chi, (nomi[0], set(), set()))
            sua[1].update(cifre)
            sua[2].update(q for i, c in enumerate(celle) if (q := _quanto(c)) is not None and _DI_SOLDI.search(liscio(c) + " " + (testa[i] if i < len(testa) else "")))
    return gente, righe


def sbagliate(stato: dict, risposta, intera) -> list[tuple[str, str, float]]:
    """[(chi, la cifra detta, quella del documento)]."""
    testi = [*(stato.get("letti_pc") or ()), *(stato.get("documenti_letti") or {}).values()]
    if not testi or not isinstance(risposta, str) or not _EURO.search(risposta):
        return []
    gente, righe = _tabelle(testi)
    if not 2 <= len(gente) <= 600:
        return []
    dette = {q for m in _NUMERI.finditer(str(intera or "")) if (q := _quanto(m[0])) is not None}
    chiede = _NON_CIFRE.sub(" ", liscio(str(intera or "")[:8000]))
    if _FA_I_CONTI.search(chiede):
        return []
    fuori, guardate = [], 0
    for riga in risposta[:20_000].split("\n"):
        euro, piana = list(_EURO.finditer(riga)), liscio(riga)
        if len(euro) != 1 or len(riga) > 240 or "|" in riga and len(_NUMERI.findall(riga)) > 1:   # in una tabella con piu' cifre quella puo' essere un conto
            continue
        parole = set(re.findall(r"[^\W\d_]+", piana))
        chi = [k for k in gente if k <= parole and re.search(r"\b" + r"[ .,'-]{1,3}".join(map(re.escape, liscio(gente[k][0]).split())) + r"\b", piana)]
        detta = _quanto((euro[0]["a"] or euro[0]["b"]).rstrip(".,"))
        guardate += len(chi) == 1 and detta is not None
        if len(chi) != 1 or detta is None or detta in dette or len(gente[chi[0]][1]) != 1 or gente[chi[0]][1] != gente[chi[0]][2] or detta in gente[chi[0]][1]:
            continue
        resto = piana.replace(liscio(euro[0][0]), " ")
        if _UN_CONTO.search(resto := re.sub(re.escape(liscio(gente[chi[0]][0])), " ", resto)) or set(re.findall(r"[^\W\d_]+", resto)) - chi[0] - _LA_QUOTA:
            continue
        sue = [liscio(r) for r in righe if chi[0] <= set(re.findall(r"[^\W\d_]+", liscio(r)))]
        if any(_quanto(m[0]) == detta for r in sue for m in _NUMERI.finditer(r)):
            continue
        fuori.append((gente[chi[0]][0], euro[0][0].strip(), next(iter(gente[chi[0]][1]))))
    return fuori if len(fuori) == 1 or len(fuori) * 2 <= guardate else []   # quasi tutte diverse: e' un conto fatto per tutti, non uno sbaglio


def manca(stato: dict, risposta, intera) -> str:
    """Che cosa non va nella risposta. "" = le cifre sono quelle. Una volta sola."""
    if stato.get("cifre_accanto") or not (no := sbagliate(stato, risposta, intera)):
        return ""
    stato["cifre_accanto"] = True
    return ("; ".join(f"di «{chi}» dici {detta}, e nel documento accanto a quel nome c'è {vera:g}".replace(".", ",") for chi, detta, vera in no[:6])
            + ". Metti la cifra che c'è nel documento; se è un conto tuo, scrivi da che cosa viene")
