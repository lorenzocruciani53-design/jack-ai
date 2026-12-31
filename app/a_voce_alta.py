"""Quello che l'AI scrive prima di usare uno strumento si vede fra i passaggi. «Apro la pagina degli orari» va bene; «The user wants the opening hours, I should call ricerca_web» no:
sono pensieri suoi, a volte in inglese, e chi legge non sa di che parla (31/12/2026). Vale in chat e in Jack Code: ci passano tutti e due (ai_router._commento)."""
from __future__ import annotations

import re

_FRASI = re.compile(r"(?<=[.!?…])\s+(?=\S)")
# Di chi parla con se stesso: di lui in terza persona, degli strumenti, delle istruzioni.
_PENSA = re.compile(r"(?i)\b(?:l['’]utente|the user|user (?:wants|asks|is)|il sistema (?:dice|chiede|mi)|system prompt|the (?:tool|function|instructions?|system)|(?:lo|gli|uno|dello|degli|allo) strument[oi]|(?:tool|function)[ _]?calls?|chiamata (?:allo|a uno|di) |"
                    r"nota dell['’]app|controllo automatico|secondo le (?:istruzioni|regole)|le (?:mie )?istruzioni|dalle istruzioni|per istruzioni|as (?:an ai|instructed)|parametr[oi]|json|query)\b|\b[a-z]{2,20}(?:_[a-z]{2,20}){1,4}\b(?!\.\w)|"
                    r"^\W{0,3}(?:hmm+|okay|ok,? so|wait|actually|aspetta,|allora,? (?:devo|dovrei|vediamo)|we (?:need|should|must|have)|i (?:need|should|must|have|think|will|can|'ll)|let me|let['’]s|first,? i|now i|so,? (?:i|the|we)|devo (?:prima )?(?:capire|decidere|usare|chiamare|rispondere)|dovrei|bisogna che io)\b")


def pulito(testo, chiesto="") -> str:
    """Le frasi da far vedere. "" = nessuna. I nomi dei file (due_parole.txt) non sono strumenti."""
    if not isinstance(testo, str) or not (testo := " ".join(testo[:3000].split())):
        return ""
    from . import fatto_lingue   # qui: legge mezzo programma
    sua = fatto_lingue.lingua(chiesto)

    def straniera(frase: str) -> bool:   # un pensiero in inglese a chi scrive in italiano
        return sua not in ("", "en") and len(frase.split()) >= 4 and fatto_lingue.lingua(frase) == "en"
    return " ".join(f for f in _FRASI.split(testo) if not _PENSA.search(f) and not straniera(f)).strip()
