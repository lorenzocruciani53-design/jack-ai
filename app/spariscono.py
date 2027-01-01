"""«L'albergo l'ho lasciato a ottobre, da novembre lavoro in mensa»: e dal curriculum l'albergo era sparito (1/1/2027).

Provando Jack con un'AI vera: per aggiungere il lavoro nuovo ha messo le sue righe al posto di quelle del lavoro di prima. «Controllato, il resto e' rimasto com'era», e l'esperienza di tre anni non c'era piu'. Quando il testo nuovo
non ha niente di quello che sostituisce, ci si ferma una volta (la stessa chiamata rifatta uguale passa), ma solo in due casi: l'utente ha chiesto di aggiungere, o se ne va una cosa con la sua data, di un curriculum, un diario, un
registro. Un menu, un orario, una cura cambiati si riscrivono per intero, ed e' giusto cosi'. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

# Riscrivere, sostituire, accorciare: le righe di prima se ne vanno per forza.
_RISCRIVE = re.compile(r"\b(?:riscriv|sostitui|rimpiazz|rifa(?:i|mm|re|cci)|accorci|riassum|sintetizz|traduc|semplific|riformul|scambi|invert|al posto (?:di|del\w*|dell|suo|loro)\b|invece (?:di|del\w*|dell)\b|rewrit|replac|instead of|shorten|summari|translat)\w*")
_TOGLIE = re.compile(r"\b(?:togl|toli|tolg|elimin|cancell|rimuov|lev(?:a|ami|are|al\w)\b|via\b|non (?:serve|servono|c'e|ci sono|vale|valgono|esiste|si fa|ci va|ci vanno|metter|lo voglio|la voglio) ?(?:piu)?|salta\w*\b|annullat|disdett|delet|remov|drop\b)\w*")
_AGGIUNGE = re.compile(r"\b(?:aggiung\w*|aggiunt[ao]|un'? ?altr[ao]|in piu|inserisc\w*|add(?: another)?)\b")
_CAMBIA = re.compile(r"\b(?:cambi|corregg|modific|spost|sistem)\w*")
_MESI = "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
_DATA = re.compile(rf"\b(?:(?:{_MESI})\s{{1,3}}(?:19|20)\d\d|\d{{1,2}}[/.-]\d{{1,2}}[/.-](?:19|20)?\d\d|(?:19|20)\d\d\s{{0,3}}[-–]\s{{0,3}}(?:(?:19|20)\d\d|oggi|in corso))\b")
_VUOTE = frozenset(f"del della dello dei degli delle dal dalla nel nella nelle sul sulla per con che chi una uno gli the and mio mia suo sua loro anni anno mese giorno corso oggi {_MESI.replace('|', ' ')}".split())


def _parole(t) -> set[str]:
    return {p[:6] for p in re.findall(r"[^\W\d_]{3,}", liscio(str(t or ""))) if p not in _VUOTE}


def _righe(t) -> list[str]:
    return [r.strip() for r in str(t or "")[:20_000].replace("\r", "").split("\n") if r.strip()]


def _cose(vecchie: list[str]) -> list[tuple[bool, list[str]]]:
    """[(comincia con la sua data?, le sue righe)]: «Gennaio 2024 - in corso», e sotto il lavoro di quegli anni."""
    fuori: list[tuple[bool, list[str]]] = []
    for r in vecchie[:400]:
        datata = bool(_DATA.search(liscio(r[:300])))
        if datata or not fuori:
            fuori.append((datata, []))
        fuori[-1][1].append(r)
    return fuori


def _sparite(righe: list[str], resta: set[str]) -> list[str]:
    con_parole = [r for r in righe if _parole(r)]
    via = [r for r in con_parole if len(_parole(r) & resta) * 3 <= len(_parole(r))]
    return via if via and len(via) * 3 >= len(con_parole) * 2 else []


def quali(a: dict, chiesto) -> list[str]:
    """Le righe che se ne vanno senza che l'abbia chiesto."""
    vecchie, nuovo = _righe(a.get("cerca")), str(a.get("testo") or "")[:20_000]
    if len(vecchie) < 2 or not nuovo.strip() or not isinstance(chiesto, str):
        return []
    piano, resta, nuova = liscio(chiesto[:8000]).replace("’", "'"), _parole(nuovo), liscio(nuovo)
    if _RISCRIVE.search(piano):
        return []
    toglie = [_parole(_TOGLIE.sub(" ", x)) for x in re.split(r"[.;!?\n]+|, ", piano) if _TOGLIE.search(x)]
    detta = lambda righe: any(len(p) < 2 or p & _parole(" ".join(righe)) for p in toglie)  # noqa: E731 - «la baby sitter toglila»: e' proprio quella
    if _DATA.search(nuova):   # una cosa di prima con la sua data, non una cosa cambiata: nel testo nuovo quel giorno non c'e' piu', e delle sue righe nemmeno
        for datata, righe in _cose(vecchie):
            if datata and _DATA.search(liscio(righe[0][:300]))[0] not in nuova and len(via := _sparite(righe[:5], resta)) >= 2 and not detta(righe):
                return list(dict.fromkeys([righe[0], *via]))
    if _AGGIUNGE.search(piano) and not _CAMBIA.search(piano) and (via := _sparite(vecchie, resta)) and not detta(vecchie):
        return via
    return []


def fermo(stato: dict, a: dict, chiesto) -> str:
    if not isinstance(a, dict) or str(a.get("togli")).lower() in ("true", "1", "si", "sì", "yes") or not (via := quali(a, chiesto)):
        return ""
    chiave = " ".join(liscio(str(a.get("cerca"))[:4000]).split())[:400]
    if chiave in (gia := stato.setdefault("spariti_detti", [])) or len(gia) >= 2:
        return ""
    gia.append(chiave)
    return ("NON CAMBIATO ANCORA: cosi' dal documento spariscono " + ", ".join(f"«{r[:90]}»" for r in via[:4]) + ", e l'utente non ha chiesto di toglierle. Se vuole una cosa in piu', in «testo» metti quella nuova e, sotto o sopra, anche le righe che c'erano, "
            "cambiando solo quello che ha detto lui (per esempio la data in cui e' finita). Se invece vanno tolte davvero, ripeti la stessa chiamata.")
