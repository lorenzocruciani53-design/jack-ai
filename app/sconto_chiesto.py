"""«Mi hanno detto che in tre si paga meno, ma come si fa non lo so: guarda tu sul sito» (27/12/2026).

Un'AI vera ha riempito tutto il modulo giusto e l'ha mandato, col campo «Codice sconto» vuoto: il codice stava nella pagina «Quote e sconti», nel menu in alto, e non l'ha mai aperta. Quando l'utente chiede come si paga meno e
nella pagina c'e' un link che ne parla, l'app lo dice subito, prima che riempia: dopo, uscendo dal modulo, si perde tutto. Una volta per sito. Solo regole, sul server."""
from __future__ import annotations

import re

from . import elenco_visto, estranei, pc_pagina
from .quale_riga import liscio

_LO_CHIEDE = re.compile(r"\b(?:pag\w{1,6}|cost\w{1,4}|spend\w{1,4}) (?:di )?meno\b|\bscont\w{1,3}\b|\briduzion[ei]\b|\bcodice promo\w*|\bpromozion[ei]\b|\bdiscount\w*|\bpay less\b|\brabatt\w*|\bermassigung\w*|\breduction\w*|\bdescuento\w*|\bdesconto\w*")
_NON_LO_VUOLE = re.compile(r"\b(?:senza|niente|nessuno|non (?:voglio|mi interessa|serve)) (?:lo |gli |alcuno )?scont\w*")
_NE_PARLA = re.compile(r"\b(?:scont\w{1,3}|promo\w*|riduzion[ei]|agevolazion[ei]|convenzion[ei]|discounts?|offers?|rabatte?|ermassigung\w*|reductions?|descuentos?|descontos?)\b")
_CAMPI = ("campo di testo", "area di testo")


_CAMPO_CODICE = re.compile(r"\b(?:codic[ei]|coupon|voucher|buono|promo\w*|discount code|promo code|gutschein\w*|rabattcode|code promo|codigo)\b")
# «Basta scrivere INSIEME27 nella casella del codice sconto»: tutto maiuscolo, con almeno quattro segni, nella stessa frase dove si parla di sconto
_UN_CODICE = re.compile(r"(?<![\w-])(?=[A-Z0-9-]{0,19}[A-Z]{2})[A-Z0-9][A-Z0-9-]{3,19}(?![\w-])")


def codice(stato: dict, nome: str, a: dict) -> tuple[str, str] | None:
    """(il campo, il codice) quando l'utente ha chiesto come si paga meno, sul sito c'e' scritto un codice solo, e il modulo sta per partire col campo vuoto.
    Un'AI l'aveva letto, non l'ha messo, e ha risposto «sconto applicato» (27/12/2026). Se non vale per lui, il sito lo dice."""
    if nome != "pc_browser_clicca" or stato.get("codice_messo"):
        return None
    chiesto = liscio(str(estranei.intera(stato) or "")[:6000])
    if not _LO_CHIEDE.search(chiesto) or _NON_LO_VUOLE.search(chiesto):
        return None
    elenco = elenco_visto._elenco(stato, nome, a)
    campi = [v for v in elenco.values() if v[0] == "campo di testo" and _CAMPO_CODICE.search(liscio(v[1])) and _NE_PARLA.search(liscio(v[1]))]
    if len(campi) != 1 or campi[0][2]:
        return None
    casa = re.match(r"https?://[^/\s]+", str((stato.get("dove_pc") or {}).get(elenco_visto._chiave(nome, str(stato.get("pc_id") or ""), a)) or ""))
    trovati = set()
    for letto in (stato.get("letti_pc") or [])[-40:] if casa else ():
        if casa[0] not in str(letto)[:1500]:   # un codice letto su un altro sito non c'entra
            continue
        for frase in re.split(r"[\n!?]|\.\s", str(letto)[:20_000]):
            if _CAMPO_CODICE.search(f := liscio(frase)) and _NE_PARLA.search(f):
                trovati |= set(_UN_CODICE.findall(frase))
    if len(trovati) != 1:
        return None
    stato["codice_messo"] = True
    return campi[0][1], trovati.pop()


def nota(stato: dict, nome: str, a: dict, esito) -> str:
    """"" = non l'ha chiesto, qui non se ne parla, o e' gia' stato detto."""
    if nome not in ("pc_browser_apri", "pc_browser_clicca", "pc_browser_elementi", "pc_browser_scrivi") or not isinstance(esito, str) or stato.get("sconto_detto"):
        return ""
    chiesto = liscio(str(estranei.intera(stato) or "")[:6000])
    if not _LO_CHIEDE.search(chiesto) or _NON_LO_VUOLE.search(chiesto):
        return ""
    elenco = elenco_visto._elenco(stato, "pc_browser_clicca", {"mano": a.get("mano") or 1})
    link = [(n, v[1]) for n, v in elenco.items() if v[0] == "link" and len(v[1]) <= 60 and _NE_PARLA.search(liscio(v[1]))]
    if len(link) != 1 or any(v[0] in _CAMPI and v[2] for v in elenco.values()):   # gia' riempito: uscendo si perderebbe tutto
        return ""
    if pc_pagina.piano(link[0][1]) in pc_pagina.piano(esito[:600].split("Usa questi numeri")[0]):   # ci e' gia' sopra
        return ""
    stato["sconto_detto"] = True
    return (f"\n(L'utente ha chiesto come si paga meno, e il sito ha la pagina «{link[0][1]}». Aprila adesso, prima di riempire il modulo: pc_browser_clicca con mano {a.get('mano') or 1}, numero {link[0][0]} e nome «{link[0][1]}», poi "
            "pc_browser_leggi. Se c'e' un codice per il suo caso mettilo nel campo dello sconto, e alla fine digli quanto risparmia.)")
