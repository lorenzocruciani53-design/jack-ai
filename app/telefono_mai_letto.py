"""«Omar Fadda | 333 5550719», e nella sua mail un telefono non c'era (2/1/2027, con un'AI vera).

Sette persone avevano scritto il numero, una no: l'AI ne ha messo uno che somigliava agli altri, e nella risposta ha detto «hanno lasciato tutti il numero». Chi chiama trova un estraneo.
- fermo():   prima di scrivere un elenco: un telefono che non sta in niente di quello che l'utente ha detto o che Jack ha letto;
- manca():   lo stesso nella risposta.
Solo quando almeno altri due telefoni dell'elenco ci stanno davvero: e' un elenco ricopiato, e uno solo e' inventato. Zitto se c'e' di mezzo una foto, una lettura accorciata o una cosa per finta.
Una volta sola. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import recapiti_inventati

_DOVE = ("righe", "testo", "sezioni", "fogli", "tabella", "contenuto", "valori", "valore")


def _le_cifre(t: str) -> str:
    return re.sub(r"\D", "", t)


def inventati(stato: dict, testo: str) -> list[tuple[str, str]]:
    """[(il numero, la riga)]"""
    righe = [r for r in testo[:200_000].split("\n") if re.search(r"\d{2}[^\n]{0,12}\d{3}", r)][:600]
    numeri = [(m[0].strip(), r) for r in righe for m in recapiti_inventati.telefoni(r[:600]) if 9 <= len(_le_cifre(m[0])) <= 13 and not recapiti_inventati._DATA.match(m[0].strip())]
    if len(numeri) < 3 or recapiti_inventati._FINTO.search(" ".join(str(stato.get(k) or "") for k in ("richiesta_intera", "chiesto", "user_message"))[:20_000]) or recapiti_inventati._non_si_sa(stato):
        return []
    sa = _le_cifre(recapiti_inventati.saputo(stato))
    male = [(n, r) for n, r in numeri if _le_cifre(n)[-9:] not in sa]
    return male if male and len({_le_cifre(n) for n, _r in numeri}) - len({_le_cifre(n) for n, _r in male}) >= max(2, len(male)) else []


def _detti(male: list[tuple[str, str]]) -> str:
    return "; ".join(dict.fromkeys(f"«{n}» ({' '.join(re.sub(r'[*_|]+', ' ', r).strip(' ,-').split())[:90]})" for n, r in male[:8]))


def fermo(stato: dict, a: dict) -> str:
    if stato.get("telefono_mai_letto") or not stato.get("sul_pc") or not isinstance(a, dict) or not any(a.get(k) for k in _DOVE):
        return ""
    scritto = json.dumps({k: a[k] for k in _DOVE if a.get(k)}, ensure_ascii=False, default=str)
    male = inventati(stato, re.sub(r"[\]}{\[]|\\n", "\n", re.sub(r'"[,:]?\s?', " ", scritto)))
    if not male:
        return ""
    stato["telefono_mai_letto"] = True
    return (f"NON SCRITTO ANCORA: {_detti(male)} non sta in niente di quello che hai letto, e non l'ha detto l'utente. Un telefono non si inventa: in quella casella scrivi «manca», e nella risposta di' di chi manca. "
            "Se l'hai letto da qualche parte rileggi quel documento; se e' giusto ripeti la stessa chiamata.")


def manca(stato: dict, risposta) -> str:
    male = inventati(stato, risposta) if isinstance(risposta, str) and stato.get("sul_pc") else []
    return f"Nella risposta c'e' {_detti(male)}: non sta in niente di quello che hai letto, e non l'ha detto l'utente. Di' che quel numero manca; se l'hai scritto anche nel file, correggilo." if male else ""
