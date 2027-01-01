"""«Intolleranza al lattosio: Lea (tavolo 2, non viene)», nel foglio per la cucina del ristorante (AI vera, 1/1/2027).

Un documento che va ad altri dice chi c'e'. Chi ha detto di no ci finisce quando l'AI ricopia le note di tutti, e il ristorante si prepara per uno che non arriva.
- fermo(stato, a, chiesto): la riga che nomina uno che non viene. Una volta sola: se l'utente li vuole scritti, la stessa chiamata rimandata passa.
Tace se l'elenco di chi manca l'ha chiesto lui, e se il documento e' per se'. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import da_non_scrivere
from .quale_riga import liscio

# «non viene» e poi la frase finisce, o dice dove e perche': «non viene usata», «non vengono serviti» e' un'altra cosa
_NO = r"(?:non (?:viene|vengono)(?=\s?(?:[(),;.]|$|(?:piu|per|perche|al?|alla|con|ma|quindi|sabato|domenica|stasera)\b))|non (?:verra|verranno|ci sara|ci saranno|partecipa|partecipano|sara presente)|(?:ha|hanno) (?:detto (?:di )?no|disdetto|rinunciato)|assent[ei]|not coming|won't come|can't come)"
# una nota accanto a un nome: fra parentesi, o dopo una virgola o un trattino in fondo alla riga. «Chi non viene avvisi entro venerdi» e' per chi legge.
_PAROLE = ("non", "not ", "n't", "assent", "disdett", "rinunciat", "detto")
_NOTA = re.compile(rf"\((?:[^()\n]{{0,60}}[\s,;:-])?{_NO}\b[^()\n]{{0,60}}\)|[,;:–—-]\s{{0,2}}{_NO}\s{{0,2}}[.;]?\s{{0,2}}$"
                   # «- Lea intollerante al lattosio non viene (Tavolo 2)»: la riga parla di lei, e finisce li'
                   rf"|^(?=\s{{0,4}}[-•*–—]|[^()\n]{{2,90}}\([^()\n]{{0,40}}\)\W{{0,3}}$)\W{{0,6}}(?=\w)(?!(?:chi|se|quando|qualcuno|nessuno|quell\w|tutti|e|il|la|lo|le|gli|i)\b)[^.!?\n]{{2,70}}?\s{_NO}\s{{0,2}}(?:\([^()\n]{{0,40}}\))?\s{{0,2}}[.;]?\s{{0,2}}$")
_LI_VUOLE = re.compile(r"\b(?:anche|segna\w*|scriv\w*|mett\w*|indic\w*|elenc\w*|lista|nota|foglio|documento|presenze|assenze|assenti)\b[^.!?\n]{0,60}\b(?:(?:chi|quell[iae] che|se)\b[^.!?\n]{0,20}\bnon (?:viene|vengono|c'e|ci sono|ci sara|ci saranno|partecip\w+)|assen\w+|ha(?:nno)? disdetto|ha(?:nno)? detto (?:di )?no)")
_NEGATO = re.compile(r"\bnon\s(?:ci\s|li\s|lo\s|la\s)?(?:mett\w+|scriv\w+|segn\w+|indic\w+|elenc\w+|nomin\w+|va|vanno)\b|\b(?:togli\w*|lascia\w* fuori|escludi\w*|senza)\b")


def _li_vuole(chiesto) -> bool:
    return any(_LI_VUOLE.search(f) and not _NEGATO.search(f) for f in re.split(r"[.!?;\n]", liscio(str(chiesto or "")[:6000])))


def _righe(x, quanto: int = 0) -> list[str]:
    if isinstance(x, str):
        return x[:200_000].split("\n")
    if quanto > 8 or not isinstance(x, (dict, list, tuple)):
        return []
    if isinstance(x, (list, tuple)) and x and all(isinstance(c, (str, int, float, type(None))) for c in x):
        return [" | ".join("" if c is None else str(c) for c in x)] if any(isinstance(c, str) and len(c) < 80 for c in x) else [r for c in x for r in _righe(c, quanto + 1)]
    return [r for v in (x.values() if isinstance(x, dict) else x) for r in _righe(v, quanto + 1)][:20_000]


def fermo(stato: dict, a, chiesto) -> str:
    if not isinstance(a, dict) or stato.get("chi_non_viene_detto") or a.get("azione") == "cambia_testo" or not da_non_scrivere._vale(chiesto) or _li_vuole(chiesto):
        return ""
    righe = [" ".join(r.split()) for k in ("testo", "contenuto", "sezioni", "tabella", "fogli", "diapositive") for r in _righe(a.get(k)) if any(p in r.lower() for p in _PAROLE)]
    dentro = list(dict.fromkeys(r for r in righe if re.search(r"[A-ZÀ-Þ][a-zà-ÿ]", r) and _NOTA.search(liscio(r[:2000]))))
    if not dentro:
        return ""
    stato["chi_non_viene_detto"] = True
    return ("NON FATTO: questo documento lo leggeranno altri, e dentro c'e' chi non viene: " + "; ".join(f"«{r[:160]}»" for r in dentro[:5]) + ". A chi lo riceve non serve, e puo' contarlo per sbaglio: togli quei pezzi, controlla che non siano nei totali, "
            "e rimanda la chiamata con tutto il resto uguale. Se l'utente li vuole scritti, rimanda questa stessa chiamata cosi' com'e'.")
