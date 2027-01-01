"""«Scritto bello grande, che ci vede poco» (1/1/2027).

Provando Jack con un'AI vera: il foglietto per la mamma usciva coi caratteri di sempre, e dentro c'era scritto «Scritto grande per chi ci vede poco». La grandezza la mette il codice, dalle parole dell'utente.
Qui anche i titoli coi segni delle pagine web («Borgo &lt;-&gt; Fontanella», e il file si chiamava cosi').
pulito(): prima di creare un documento. Solo regole."""
from __future__ import annotations

import html
import re

from . import documenti, estranei
from .quale_riga import liscio

_GRANDE = re.compile(r"\b(?:scritt[oaie]|caratter[ei]|lettere|parole|testo|scritte|font|stampat[oaie])(?: (?:bell[oaie]?|molto|piu|ben|un po'?|proprio|tutt[oaie]|in|con|a|i|le|dei|delle|abbastanza|il|la)){0,4} (?:in )?(?:grand[ei]|grandissim\w|gross[oaie]|ingrandit[oaie]|enorm[ei])\b"
                     r"|\b(?:bell[oaie]?|molto|piu) grand[ei],? (?:che|cosi|perche) (?:si legg|ci ved|non ci ved|e' per|e per|lo legg)|\b(?:che |perche )?(?:ci ved(?:e|ono|o) (?:poco|male|pochissimo)|non (?:ci )?ved(?:e|ono|o) (?:bene|piu bene))\b|\b(?:legg\w+|ved\w+|si legga|leggibile) (?:bene )?da lontano\b"
                     r"|\b(?:scriv\w+|stamp\w+|fa(?:llo|lla|mmel[oa])|mett\w+|scritt[oaie]) (?:tutto |tutti |bello |belli )?in grande\b|\bingrandi(?:sci|re|mi|to)\b[^.!?\n]{0,30}\b(?:caratter\w|scritt\w|testo|font)\b|\b(?:large|big|bigger|huge) (?:print|text|letters|font|type)\b|\bgro(?:ss|ß)e[rn]? (?:schrift|buchstaben)\b|\bgros(?:ses)? (?:caracteres|lettres)\b|\bletra (?:muy |bien )?grande\b|\bletras? grandes?\b")
_NON_TROPPO = re.compile(r"\b(?:non (?:troppo|tanto|cosi|scritt\w (?:troppo|tanto)) grand[ei]|piu piccol[oaie])\b")
# «Scritto grande per chi ci vede poco.»: e' quello che ha chiesto a Jack, non una riga del foglio.
_UNA_RIGA = re.compile(r"(?im)^[ \t]*[(\[*_-]{0,3}[ \t]*(?:scritt[oaie]|stampat[oaie]|testo|caratteri|carattere)(?: (?:bell[oaie]?|molto|in|a|ben))? (?:caratteri )?grand[ei](?:[ ,]+(?:per|che|così|cosi|in modo)\b[^.\n]{0,60})?[.!)\]*_]{0,4}[ \t]*(?:\n|\Z)")
_SEGNI = re.compile(r"&(?:lt|gt|amp|quot|apos|nbsp|[rl]arr|ndash|mdash|rsquo|[aeiou](?:grave|acute)|#\d{2,5});", re.I)
_DEL_CODICE = re.compile(r"\b(?:html|codice|xml|entita|tag)\b")
# «Una lettera al dottore: mia madre non ci vede bene da un occhio»: e' la cosa da scrivere, non come scriverla
_SI_PARLA_DEGLI_OCCHI = re.compile(r"\b(?:dottor\w*|medic(?:o|a|i|he)\b|oculist\w*|ottic[oi]|ospedale|visita|ricetta medica|sintom\w*|referto|assicurazion\w*|invalid\w*|inps|denuncia|da (?:un|quell)\W?\s?occhio|dall'occhio|da quando|da (?:ieri|giorni|settimane|mesi)|da (?:vicino|lontano)|di notte)\b")
_CI_VEDE_POCO = re.compile(r"\b(?:che |perche )?(?:ci ved(?:e|ono|o) (?:poco|male|pochissimo)|non (?:ci )?ved(?:e|ono|o) (?:bene|piu bene))\b")
SCALA = 1.8


def vuole(chiesto) -> bool:
    t = liscio(str(chiesto or "")[:6000])
    if _SI_PARLA_DEGLI_OCCHI.search(t):
        t = _CI_VEDE_POCO.sub(" ", t)
    return bool(_GRANDE.search(t)) and not _NON_TROPPO.search(t)


def _in_ogni_testo(x, fai, giu: int = 0):
    if isinstance(x, str):
        return fai(x)
    if giu > 8:
        return x
    if isinstance(x, dict):
        return {k: _in_ogni_testo(v, fai, giu + 1) for k, v in x.items()}
    return [_in_ogni_testo(v, fai, giu + 1) for v in x] if isinstance(x, list) else x


def pulito(stato: dict, a: dict) -> tuple[dict, str, str]:
    """(gli argomenti, "", ""): mette anche la grandezza dei caratteri, che vale per il documento che si crea adesso."""
    chiesto = estranei.intera(stato)
    grande = vuole(chiesto)
    documenti.SCALA.set(SCALA if grande else 1.0)
    del_codice = bool(_DEL_CODICE.search(liscio(str(chiesto or "")[:6000])))

    def fai(t: str) -> str:
        if not del_codice and "&" in t and _SEGNI.search(t) and "</" not in t:
            t = html.unescape(t).replace("\xa0", " ")
        return _UNA_RIGA.sub("", t) if grande and len(t) < 200_000 else t
    nuovi = {k: _in_ogni_testo(v, fai) if k in ("titolo", "testo", "sezioni", "tabella", "fogli", "contenuto") else v for k, v in a.items()}
    if isinstance(nuovi.get("titolo"), str) and "titolo" in nuovi:   # diventa anche il nome del file: «Borgo Vecchio <-> Fontanella» no
        nuovi["titolo"] = re.sub(r"\s{0,3}(?:<?[-=]{1,2}>|<[-=]{1,2})\s{0,3}", " - ", nuovi["titolo"])
        nuovi["titolo"] = re.sub(r"<(?!\s?[\d=])|(?<![\w%])>(?!\s?[\d=])|(?<=\w)>(?!\s?[\d=])", "", nuovi["titolo"])   # «a < 4 gradi», «> 20%» invece vogliono dire qualcosa: dal nome del file li toglie il PC
    return nuovi, "", ""
