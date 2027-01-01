"""«Piedi in metri 6», «numero romano 2027», «fuso orario new york»: si scrive a Jack come in un motore di ricerca (1/1/2027).

Le risposte ci sono gia', ma per la frase intera: qui la forma corta diventa quella intera, e solo se e' tutta li'."""
from __future__ import annotations

import re

_N = r"(?P<n>-?\d{1,3}(?:\.\d{3})+(?:,\d{1,4})?|-?\d{1,9}(?:[.,]\d{1,4})?)"
_MISURA = r"(?:gradi )?[a-zà-ù²°/]{1,14}(?: quadrat[ie]| cub[ie]| nautiche)?"
_FORME = (
    (re.compile(rf"(?:converti |conversione |converti da |da )?(?P<da>{_MISURA}) (?:in|a) (?P<a>{_MISURA}):? {_N}"), "{n} {da} in {a}"),
    (re.compile(rf"(?:velocità|pressione|potenza|peso|lunghezza|altezza|temperatura|distanza|superficie) (?:di |da )?{_N} ?(?P<da>{_MISURA}) (?:in|a) (?P<a>{_MISURA})"), "{n} {da} in {a}"),
    (re.compile(rf"(?P<da>{_MISURA}) {_N} (?:in|a) (?P<a>{_MISURA})"), "{n} {da} in {a}"),
    (re.compile(rf"(?P<da>{_MISURA}) (?:in|a) (?P<a>{_MISURA}) {_N}"), "{n} {da} in {a}"),
    (re.compile(r"(?:numero |numeri |cifr[ae] )?(?:in )?roman[oi] (?:di |del )?(?P<n>\d{1,4})|(?P<n2>\d{1,4}) (?:in )?(?:numero |numeri )?roman[oi]"), "{n} in numeri romani"),
    (re.compile(r"(?P<n>[mdclxvi]{2,15}) (?:in (?:numeri|numero|cifre)(?: arabi| normali| normale)?|in arabo|che numero è|numero romano)"), "quanto vale {N}"),
    (re.compile(r"(?:segno(?: zodiacale)?|zodiaco|che segno) (?:del |dell'|di chi (?:è )?nat[oa] (?:il |l')|nat[oi] (?:il |l'))?(?P<n>\d{1,2}°? [a-z]{5,9}|\d{1,2}/\d{1,2})"), "che segno è il {n}"),
    (re.compile(r"è (?:un )?(?:numero )?primo (?:il )?(?P<n>\d{1,9})|(?P<n2>\d{1,9}) (?:è )?(?:un )?(?:numero )?primo(?: o no)?"), "{n} è un numero primo?"),
    (re.compile(r"(?:(?:qual è|qual'è) il )?(?:fuso(?: orario)?|ora(?: esatta)?(?: attuale)?|orario(?: attuale)?) (?:di |a |in |del |della |dell')?(?P<n>[a-zà-ù' ]{3,24})"), "che ore sono a {n}"),
    (re.compile(r"(?:(?:quant[aeio]|che) )?(?:differenza (?:di )?(?:orari[ao]|ore|or[ae]|fuso(?: orario)?)|ore di (?:differenza|fuso)|fuso(?: orario)?)(?: c'è| ci sono)? (?:con|tra (?:l'italia|roma|qui|noi) e) (?:la |il |l')?(?P<n>[a-zà-ù' ]{3,24})"), "che ore sono a {n}"),
    (re.compile(r"(?:che )?segno(?: zodiacale)? (?:sono|è|ho) (?:se )?(?:sono )?(?:nat[oa]|chi è nat[oa]|chi nasce) (?:il |l')(?P<n>\d{1,2}°? [a-z]{5,9}|\d{1,2}/\d{1,2})"), "che segno è il {n}"),
    (re.compile(r"(?:quant[oi] )?(?:giorni )?(?:mancano |manca )?a (?P<n>natale|pasqua|ferragosto|capodanno|halloween|carnevale)|(?:quanti )?giorni (?:a|per) (?P<n2>natale|pasqua|ferragosto|capodanno|halloween|carnevale)"), "quanti giorni mancano a {n}"),
    (re.compile(r"(?P<n>password|una password) (?:sicura|casuale|a caso|forte|nuova|robusta)|genera(?:tore)? (?:di )?(?P<n2>password)(?: sicura)?"), "crea una password"),
    (re.compile(r"(?P<n>[0-9a-f]{1,8}) (?:esadecimale )?in decimale"), "converti {n} in decimale"),
    (re.compile(r"(?:(?:scrivi|scrivimi|dimmi|leggi|gira) )?(?:la parola )?(?P<n>[a-zà-ù]{3,20}) (?:al contrario|a rovescio|alla rovescia)"), "scrivi al contrario la parola {n}"),
    (re.compile(r"(?:converti |trasforma )?(?P<n>\d{1,3}) or[ae] e (?P<m>\d{1,2})(?: minuti)? in minuti|quanti minuti (?:sono|fanno) (?P<n2>\d{1,3}) or[ae] e (?P<m2>\d{1,2})(?: minuti)?"), "{n} ore e {m} minuti in minuti"),
    (re.compile(r"che ore (?:sono|saranno|sarebbero) (?:a |in )(?P<n>[a-zà-ù' ]{3,24}) (?:se|quando) (?:qui|qua|da noi|in italia|a roma) (?:sono|saranno) (?:le )?(?P<m>\d{1,2}(?::\d\d)?)"), "se qui sono le {m} che ore sono a {n}"),
)


_FINISCE = re.compile(r"(?:in che giorno |che giorno |quando )(?:finisce|termina|finirà) (?:l'|la )?(primavera|estate|autunno|inverno)(?: (?:nel )?(\d{4}))?")
_DOPO = {"primavera": "l'estate", "estate": "l'autunno", "autunno": "l'inverno", "inverno": "la primavera"}


def lunga(testo) -> str:
    """La stessa domanda per intero, o "" se non e' una di queste forme."""
    if not isinstance(testo, str) or not 5 <= len(testo) <= 70 or "\n" in testo:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.").lower()
    if m := _FINISCE.fullmatch(t):   # una stagione finisce quando comincia la prossima
        return f"quando inizia {_DOPO[m[1]]}" + (f" {m[2]}" if m[2] else "")
    for forma, intera in _FORME:
        if m := forma.fullmatch(t):
            pezzi = {k: v for k, v in m.groupdict().items() if v}
            pezzi.setdefault("n", pezzi.get("n2", ""))
            pezzi.setdefault("m", pezzi.get("m2", ""))
            return intera.format(N=pezzi["n"].upper(), **pezzi)
    return ""
