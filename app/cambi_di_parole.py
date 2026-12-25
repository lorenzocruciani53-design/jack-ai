"""Una parola cambiata per sbaglio non si rimette a posto cambiandola al contrario, e un prezzo non si aumenta cambiando le parole accanto (25/12/2026).

Provando Jack con un'AI vera. «Le torte intere costano 2 euro in piu', tranne quelle senza glutine»: Jack ha cambiato «Torte intere» in «senza glutine», se n'e' accorto, e ha cambiato «senza glutine» in
«Torte intere»: cosi' sono diventate «Torte intere» anche le scritte «senza glutine» che nel listino c'erano gia'. I prezzi erano rimasti quelli.
- al_contrario: il cambio opposto all'ultimo fatto diventa «annulla», che rimette il file com'era byte per byte;
- numeri: l'utente parla di prezzi, quantita', percentuali da cambiare, e la chiamata tocca solo parole: non si fa, e si dice la strada giusta."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_I = re.IGNORECASE


def _file(a: dict) -> str:
    f = a.get("file")
    f = [f] if isinstance(f, str) else list(f or [])
    return re.split(r"[\\/]", str(f[0]))[-1].strip().lower() if len(f) == 1 else ""


def _pari(x) -> str:
    return " ".join(str(x or "").split()).lower()


def segna(stato: dict, azione: str, a: dict, esito: dict) -> None:
    """Dopo una cosa fatta sui file: se era un cambio di parole, qual era. Una cosa diversa in mezzo, e «annulla» non torna piu' su quello."""
    if azione == "cambia_testo" and int(esito.get("quanti") or 0) and _file(a) and _pari(a.get("cerca")) and _pari(a.get("testo")):
        stato["ultimo_cambio"] = (_file(a), _pari(a["cerca"]), _pari(a["testo"]))
    elif int(esito.get("quanti") or 0) or azione == "annulla":
        stato.pop("ultimo_cambio", None)


def al_contrario(stato: dict, azione: str, a: dict) -> bool:
    ultimo = stato.get("ultimo_cambio")
    return bool(azione == "cambia_testo" and ultimo and ultimo == (_file(a), _pari(a.get("testo")), _pari(a.get("cerca"))) and ultimo[1] != ultimo[2])


_SOLDI = r"(?:euro|eur\b|€|\$|£|%|per ?cento|percent|prozent|centesimi|cents?\b|pour ?cent|por ?ciento|por ?cento)"
_DI_QUANTO = re.compile(
    rf"\d\s?{_SOLDI}[^.;\n]{{0,12}}\b(?:in )?(?:piu|meno|more|less|mehr|weniger|(?:de|en) (?:plus|moins)|mas|menos|mais)\b|"
    rf"\b(?:piu|meno|more|less|mehr|weniger)\b[^.;\n]{{0,8}}\d+(?:[.,]\d+)?\s?{_SOLDI}|"
    r"\b(?:aument|rincar|alza|abbass|ridu[cr]|scont|maggior|diminui|raise|increas|lower|reduc|discount|erhoh|senk|rabatt|augment|baiss|sub[ei]|rebaj|desconto|descuento)\w*\b[^.;\n]{0,70}\d", _I)
_PAROLA_CON_PAROLA = re.compile(r"\b(?:sostitui\w*|rimpiazz\w*|al posto d\w+|invece d\w+|la (?:parola|scritta)|rinomin\w*|cambia(?:re|mi)?\s+[«\"“'][^»\"”'\n]{1,80}[»\"”']|replace|instead of|the word|ersetz\w*|statt|remplac\w*|au lieu|reemplaz\w*|en lugar)\b", _I)


def numeri(chiesto, a: dict) -> str:
    """Il rifiuto per un cambio di sole parole quando l'utente ha chiesto di cambiare dei numeri. "" = si puo' fare."""
    if not isinstance(chiesto, str) or re.search(r"\d", f"{a.get('cerca')}{a.get('testo')}"):
        return ""
    t = liscio(chiesto[:4000])
    m = _DI_QUANTO.search(t)
    if not m or _PAROLA_CON_PAROLA.search(t):
        return ""
    cerca, nuovo = _pari(a.get("cerca")), _pari(a.get("testo"))
    if cerca and nuovo and re.search(rf"{re.escape(liscio(cerca))}\W{{0,3}}\s(?:in|con|to|with|by|mit|durch|par|por)\s\W{{0,3}}{re.escape(liscio(nuovo))}", t):
        return ""
    quale = _file(a)
    detto = (f"NON CAMBIATO: l'utente ha chiesto di cambiare dei numeri («{chiesto[max(0, m.start() - 25):m.end() + 5].strip()}»), e questa chiamata cambia solo parole («{str(a.get('cerca'))[:40]}» in «{str(a.get('testo'))[:40]}»): "
             "le scritte devono restare come sono. ")
    if quale.endswith((".xlsx", ".xlsm")):
        giusta = {"file": a.get("file"), "che": "scrivi", "quale": "<le righe da cambiare: una parola che c'e' scritta>", "tutte": True, "tranne": "<le parole di quelle da lasciare come sono, se ce ne sono>",
                  "colonna": "<la colonna dei numeri>", "valore": "<+2, -1,50, +10%>"}
        return detto + "In un foglio Excel si fa in una volta: pc_foglio con " + json.dumps(giusta, ensure_ascii=False) + "."
    return detto + "Leggi il file, e cambia i numeri uno per uno: in «cerca» il pezzo di riga col numero vecchio, in «testo» lo stesso pezzo col numero nuovo."
