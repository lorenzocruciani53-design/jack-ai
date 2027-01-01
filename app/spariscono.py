"""«L'albergo l'ho lasciato a ottobre, da novembre lavoro in mensa»: e dal curriculum l'albergo era sparito (1/1/2027).

Provando Jack con un'AI vera: per aggiungere il lavoro nuovo ha messo le sue righe al posto di quelle del lavoro di prima. «Controllato, il resto e' rimasto com'era», e l'esperienza di tre anni non c'era piu'. Quando il testo nuovo
non ha niente di quello che sostituisce, e l'utente non ha chiesto di toglierlo ne' di riscriverlo, ci si ferma una volta: la stessa chiamata rifatta uguale passa. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

# Riscrivere, sostituire, accorciare: le righe di prima se ne vanno per forza.
_RISCRIVE = re.compile(r"\b(?:riscriv|sostitui|rimpiazz|rifa(?:i|mm|re|cci|tt)|accorci|riassum|sintetizz|traduc|semplific|riformul|scambi|invert|al posto (?:di|del\w*|dell)\b|invece (?:di|del\w*|dell)\b|rewrit|replac|instead of|shorten|summari|translat)\w*")
_TOGLIE = re.compile(r"\b(?:togl|toli|tolg|elimin|cancell|rimuov|lev(?:a|ami|are|al\w)\b|via\b|non (?:serve|servono|c'e|ci sono|vale|valgono|esiste|si fa|ci va|ci vanno|metter|lo voglio|la voglio) ?(?:piu)?|salta\w*\b|annullat|disdett|delet|remov|drop\b)\w*")
_VUOTE = frozenset("del della dello dei degli delle dal dalla nel nella nelle sul sulla per con che chi una uno gli the and mio mia suo sua loro anni anno mese giorno corso gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())


def _parole(t) -> set[str]:
    return {p[:6] for p in re.findall(r"[^\W\d_]{3,}", liscio(str(t or ""))) if p not in _VUOTE}


def _righe(t) -> list[str]:
    return [r.strip() for r in str(t or "")[:20_000].replace("\r", "").split("\n") if r.strip()]


def quali(a: dict, chiesto) -> list[str]:
    """Le righe che se ne vanno senza che l'abbia chiesto."""
    vecchie, nuovo = _righe(a.get("cerca")), str(a.get("testo") or "")
    if len(vecchie) < 2 or not nuovo.strip() or not isinstance(chiesto, str):
        return []
    piano, resta = liscio(chiesto[:8000]).replace("’", "'"), _parole(nuovo)
    if _RISCRIVE.search(piano):
        return []
    con_parole = [r for r in vecchie if len(_parole(r)) >= 2]
    via = [r for r in con_parole if len(_parole(r) & resta) * 3 <= len(_parole(r))]
    if len(via) < 2 or len(via) * 3 < len(con_parole) * 2:
        return []
    # «la baby sitter toglila»: e' proprio quella
    for frase in re.split(r"[.;!?\n]+|, ", piano):
        if _TOGLIE.search(frase) and (_parole(_TOGLIE.sub(" ", frase)) & _parole(" ".join(via)) or len(_parole(_TOGLIE.sub(" ", frase))) < 2):
            return []
    return via


def fermo(stato: dict, a: dict, chiesto) -> str:
    if not isinstance(a, dict) or str(a.get("togli")).lower() in ("true", "1", "si", "sì", "yes") or not (via := quali(a, chiesto)):
        return ""
    chiave = " ".join(liscio(str(a.get("cerca"))).split())[:400]
    if chiave in (gia := stato.setdefault("spariti_detti", [])) or len(gia) >= 2:
        return ""
    gia.append(chiave)
    return ("NON CAMBIATO ANCORA: cosi' dal documento spariscono " + ", ".join(f"«{r[:90]}»" for r in via[:4]) + ", e l'utente non ha chiesto di toglierle. Se vuole una cosa in piu', in «testo» metti quella nuova e, sotto o sopra, anche le righe che c'erano, "
            "cambiando solo quello che ha detto lui (per esempio la data in cui e' finita). Se invece vanno tolte davvero, ripeti la stessa chiamata.")
