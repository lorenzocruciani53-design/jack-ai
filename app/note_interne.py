"""«Fai l'avviso della tombola da appendere in bacheca», e nell'avviso c'era anche «Note per l'allestimento: la palestra è occupata fino alle 17:30, non mettere nulla prima» (2/1/2027, con un'AI vera).

Un foglio che leggeranno tutti non ha la parte per chi organizza. pulito(): prima di creare il documento toglie la sezione che nel suo stesso titolo dice di essere per chi organizza, e Jack quelle cose le dice in chat.
Solo se il titolo lo dice chiaro, solo per avvisi, cartelli, locandine e inviti, e mai se l'utente di quella parte ha parlato lui. Solo regole."""
from __future__ import annotations

import re

from . import da_non_scrivere, estranei
from .quale_riga import liscio

_PER_TUTTI = re.compile(r"\b(?:avvis[oi]|cartell[oi](?!ne)|locandin[ae]|volantin[oi]|manifest[oi]|invit[oi]|bacheca|comunicat[oi]|flyer|poster|notice|leaflet|invitation)\b")
_CHI = r"(?:(?:lo )?staff|(?:l'|gli )?(?:allestiment\w|organizzator\w+|organizzazione)|chi (?:organizza|allestisce|si occupa (?:dell'allestimento|dell'organizzazione)))"   # «per la preparazione», «per chi prepara i dolci» sono di chi legge (revisore, 2/1/2027)
_TITOLO = re.compile(rf"\W{{0,6}}(?:(?:not[ae]|appunt[oi]|promemoria|memo|cose da ricordare|informazioni|indicazioni)\s(?:(?:di servizio|extra|private)\s)?per\s{_CHI}|(?:not[ae]|appunt[oi]|informazioni|promemoria) (?:intern[aeio]|organizzativ[aeio]|di servizio)|not[ae] per te"
                     r"|(?:internal|organi[sz]er'?s?) notes?|notes? for (?:the )?(?:organi[sz]ers?|staff|set-?up))\Z")
_IN_UN_TESTO = re.compile(r"\s{0,3}(?:#{1,6}\s|\*\*|[A-ZÀ-Þ])")


def _e_per_chi_organizza(titolo) -> bool:
    return bool(_TITOLO.match(" ".join(liscio(str(titolo or "")[:200]).replace("’", "'").split()).rstrip(" :*")))


def _nel_testo(testo: str) -> tuple[str, list[str]]:
    """Un testo solo, coi titoli dentro: via dal titolo «Note per chi organizza» fino al titolo dopo, o alla riga vuota."""
    righe, tenute, via, dentro = testo.split("\n"), [], [], False
    for r in righe:
        if (m := re.match(r"\s{0,3}(?:[-*•]\s)?[*_]{0,2}([^:\n]{4,60}):[*_]{0,2}\s{0,3}\S", r)) and _e_per_chi_organizza(m[1]):   # «Note per l'allestimento: la palestra e' occupata», tutto in una riga
            via.append(r.strip(" #*"))
            dentro = False
            continue
        if _IN_UN_TESTO.match(r) and len(r) < 90 and _e_per_chi_organizza(r):
            dentro = True
            via.append(r.strip(" #*:"))
            continue
        if dentro and (re.match(r"\s{0,3}(?:#{1,6}\s|\*\*[^*]{2,80}\*\*\s*\Z)", r) or not r.strip() and len(via) > 1):
            dentro = False
        if dentro:
            if r.strip():
                via.append(r.strip())
            continue
        tenute.append(r)
    return ("\n".join(tenute).rstrip(), via) if via else (testo, [])


def pulito(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per Jack, "")."""
    if not isinstance(a, dict) or not (isinstance(a.get("sezioni"), (str, list)) or isinstance(a.get("testo"), str) or isinstance(a.get("contenuto"), str)):
        return a, "", ""
    chiesto = " ".join(liscio(str(estranei.intera(stato) or "")[:6000]).split())
    if not _PER_TUTTI.search(chiesto) or re.search(r"\b(?:allesti|organizzat|organizzaz|staff|note\b|appunti\b|promemoria|segreteria|direttivo|volontar)", chiesto):
        return a, "", ""
    nuovi, via = dict(a), []
    sezioni = da_non_scrivere._vero(a.get("sezioni"))
    if isinstance(sezioni, list):
        tenute = []
        for s in sezioni:
            if isinstance(s, dict) and _e_per_chi_organizza(s.get("titolo")):
                via.append(" ".join(f"{s.get('titolo')}: {s.get('testo') or ''}".split())[:400])
                continue
            if isinstance(s, dict) and isinstance(s.get("testo"), str):
                testo, tolte = _nel_testo(s["testo"])
                if tolte:
                    via.append(" ".join(tolte)[:400])
                    s = {**s, "testo": testo}
            tenute.append(s)
        if via and any(isinstance(s, dict) and str(s.get("testo") or s.get("righe") or s.get("tabella") or s.get("titolo") or "").strip() for s in tenute):
            nuovi["sezioni"] = tenute
        else:
            via = []
    for k in ("testo", "contenuto"):
        if isinstance(a.get(k), str):
            testo, tolte = _nel_testo(a[k])
            if tolte and testo.strip():
                nuovi[k] = testo
                via.append(" ".join(tolte)[:400])
    if not via:
        return a, "", ""
    return nuovi, f" (Ho tolto dal foglio {' e '.join(f'«{v}»' for v in via)}: e' per chi organizza, e il foglio lo leggono tutti. Se serve, dillo all'utente in chat con una frase.)", ""
