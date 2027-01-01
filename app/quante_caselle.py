"""«Quante crocette ci sono di ogni colore?»: uno schema a caselle, contato una per una (2/1/2027, con un'AI vera).

Lo schema di un ricamo: 52 caselle per 38, una lettera ognuna, «B» blu notte e «b» azzurro. L'AI le contava a occhio (1.221 al posto di 364) e quei numeri finivano nella legenda e nelle matassine da comprare. Contarle e' un
conto: lo fa il programma, con maiuscole e minuscole diverse, e accanto alla sigla mette il nome che ha nella legenda.
Uno schema = tante caselle corte e quasi tutte uguali fra loro, e una legenda (o l'utente che parla di caselle, crocette, perline). Solo codice, sul server."""
from __future__ import annotations

import collections
import re

from .quale_riga import liscio

_CONTA = re.compile(r"\bquant[eio]?\b|\bconta\w{0,4}\b|\bnumero d(?:i|elle|ei)\b|\bhow many\b|\bcount\b")
_CASELLE = re.compile(r"\b(?:casell[ae]|crocett[ae]|quadrett[oi]|quadratin[oi]|pixel|perlin[ae]|perle|magli[ae]|mattoncin[oi]|piastrell[ae]|tesser[ae]|punt[oi] croce|schema|mosaico|stitch\w{0,2}|squares|beads|tiles)\b")
_NUMERO = re.compile(r"[-+]?\d[\d.,:/%]*")
_CASELLE_MAX = 400_000


def _sigla(v: str) -> bool:
    return 0 < len(v) <= 3 and not _NUMERO.fullmatch(v)


def _della_legenda(r: list[str], c: int) -> bool:
    """«B | blu notte», «B | 311 | blu notte»: la sigla che spiega, non una casella dello schema."""
    dopo = r[c + 1:c + 3]
    lungo = lambda x: bool(x) and not _sigla(x) and not _NUMERO.fullmatch(x)  # noqa: E731
    return bool(dopo) and (lungo(dopo[0]) or len(dopo) > 1 and bool(_NUMERO.fullmatch(dopo[0])) and lungo(dopo[1]))


def schema(righe: list[list[str]]) -> collections.Counter | None:
    """Le sigle di un foglio e quante volte ci sono. None = non e' uno schema a caselle."""
    piene = [v for r in righe for v in r if v]
    if not 60 <= len(piene) <= _CASELLE_MAX or sum(sum(1 for v in r if v) >= 8 for r in righe) < 8:
        return None
    sigle = collections.Counter(v for r in righe for c, v in enumerate(r) if _sigla(v) and not _della_legenda(r, c))
    return sigle if len(sigle) <= 40 and sigle.total() >= 0.75 * len(piene) and sigle.total() >= 6 * len(sigle) else None


def legenda(fogli: list[tuple[str, list[list[str]]]], sigle) -> dict[str, str]:
    """{sigla: il suo nome}: una colonna che ha quasi tutte le sigle, una per riga, e accanto come si chiamano."""
    for _nome, righe in fogli:
        for c in range(min(200, max((len(r) for r in righe), default=0))):
            trovate = [(r[c], next((x for x in r[c + 1:c + 4] if x and not _sigla(x) and not _NUMERO.fullmatch(x)), "")) for r in righe[:400] if c < len(r) and r[c] in sigle and _della_legenda(r, c)]
            if len(trovate) == len({s for s, _n in trovate}) >= max(2, 0.6 * len(sigle)) and all(n for _s, n in trovate):
                return dict(trovate)
    return {}


def conti(fogli: list[tuple[str, list[list[str]]]], chiesto) -> list[str]:
    """Le righe per «CONTI GIA' FATTI». Vuoto = non c'e' uno schema, o non si chiede quante."""
    detto = liscio(str(chiesto or "")[:6000])
    if not _CONTA.search(detto):
        return []
    fuori = []
    for nome, righe in fogli[:6]:
        if not (sigle := schema(righe)):
            continue
        nomi = legenda([f for f in fogli[:6] if f[1] is not righe] + [(nome, righe)], sigle)
        if not nomi and not _CASELLE.search(detto):
            continue
        doppie = len({s.lower() for s in sigle}) < len(sigle)
        fuori.append((f"[{nome}] " if nome else "") + "caselle contate una per una" + (" (maiuscola e minuscola sono due cose diverse)" if doppie else "") + ": "
                     + "; ".join(f"«{s}»" + (f" {nomi[s][:40]}" if nomi.get(s) else "") + f" = {n}" for s, n in sorted(sigle.items(), key=lambda x: (-x[1], x[0]))) + f". In tutto {sigle.total()}")
    return fuori
