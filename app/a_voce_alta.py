"""Quello che l'AI scrive prima di usare uno strumento si vede fra i passaggi. «Apro la pagina degli orari» va bene; «The user wants the opening hours, I should call ricerca_web» no:
sono pensieri suoi, a volte in inglese, e chi legge non sa di che parla (31/12/2026). Vale in chat e in Jack Code: ci passano tutti e due (ai_router._commento).

Stretto apposta. In Code «apro package.json», «correggo la query», «rinomino user_id», «quando l'utente preme il pulsante» sono frasi per chi legge: una parola tecnica da sola non basta mai."""
from __future__ import annotations

import functools
import re

_FRASI = re.compile(r"(?<=[.!?…])\s+(?=\S)")
_FRA_VIRGOLETTE = re.compile(r"«[^»]{0,300}»|“[^”]{0,300}”|\"[^\"]{0,300}\"|`[^`]{0,300}`")
_PENSA = re.compile(
    # di lui in terza persona: solo coi verbi di chi gli deve rispondere. «Quando l'utente preme» parla dell'app che sta scrivendo
    r"(?i)(?:l['’]utente|\bthe user)\s+(?:dice|vuole|voleva|chiede|chiedeva|intende|ha\s+(?:chiesto|detto|scritto)|sta\s+chiedendo|wants|asked|asks|said|is\s+asking)\b|\b(?:rispond\w{1,6}|dir\w{0,3}|dic\w{1,5}|rifer\w{1,4})\s(?:\w{1,12}\s){0,3}all['’]utente\b|\bdavanti all['’]utente\b|\bil quaderno dice\b|"
    r"\b(?:lo strumento|the tool)\s+(?:non\s+)?(?:ha|dà|da|dice|risponde|restituisce|returned|says|failed|did)\b|\b(?:us(?:o|are)|chiam(?:o|are))\s+(?:lo|uno)\s+strumento\b|nota dell['’]app\b|controllo automatico di jack|system prompt|"
    r"\bsecondo le (?:mie )?(?:istruzioni|regole),?\s+(?:devo|dovrei|posso|non posso)\b|\bl['’]obiettivo è (?:completato|raggiunto)\b|\bil controllo (?:automatico )?ha ragione\b|\b(?:nella|della|la|dalla|con la) mano \d\b|\bsenza effetto\)|"
    r"^\W{0,3}(?:hmm+\b|jack ha (?:usato|aperto|letto|cercato|cliccato)\b|ragiono su\b|non insist(?:ere|iamo)\b|dovrei\b|devo (?:prima )?(?:decidere|rispondere)\b|okay,? so\b|(?:so,? )?(?:we|i) (?:need|should|must)\b)")
# «Biglietti: Open 17 €, intero 15 €» sembrava inglese per una parola sola, e una risposta perdeva il nome della mostra (31/12/2026).
_INGLESE = re.compile(r"(?i)\b(?:the|is|are|was|to|i|i'll|we|need|should|may|must|let|this|that|it|and|of|for)\b")
# Tolto un pensiero, quello che resta deve stare in piedi da solo: «Apro la pagina», «Ho trovato il sito». Un pezzo di elenco, o «Devi leggere tutto i…», no.
_DICE_CHE_FA = re.compile(r"(?i)^\W{0,2}(?:(?:adesso|ora|poi|intanto|prima)\s)?(?:ho\s\w{3,}|(?!questo|quello|solo|quando|sono\b|devo\b|primo|secondo\b|dentro)[a-zà-ù]{2,16}o)\s")


def _comincia(frase: str) -> bool:
    """Un inizio di frase: una maiuscola o una cifra, anche dopo «**» e «-», o il nome di un sito («mediaworld.it non mi fa entrare»)."""
    nuda = re.sub(r"^[\W_]+", "", frase)
    return bool(nuda) and (nuda[0].isupper() or nuda[0].isdigit() and not re.match(r"\d{1,2} \w+ 20\d\d\W*$", nuda) or "." in nuda.split()[0].rstrip("."))


@functools.lru_cache(maxsize=1)
def _strumenti() -> re.Pattern:
    from . import chiamate_scritte
    return re.compile(r"\b(?:" + "|".join(sorted((re.escape(n) for n in chiamate_scritte.NOMI if "_" in n), key=len, reverse=True)) + r")\b(?!\.\w)")


def pulito(testo, chiesto="") -> str:
    """Le frasi da far vedere. "" = nessuna."""
    if not isinstance(testo, str) or not (testo := " ".join(testo[:3000].split())):
        return ""
    from . import fatto_lingue   # qui: legge mezzo programma
    sua, coperto = fatto_lingue.lingua(chiesto), _FRA_VIRGOLETTE.sub(lambda m: "x" * len(m[0]), testo)   # il punto dentro un titolo non finisce la frase

    def pensiero(frase: str, nuda: str) -> bool:
        if _PENSA.search(nuda) or _strumenti().search(frase):
            return True
        if _DICE_CHE_FA.match(frase):   # «Apro The Space Cinema Bologna» e' italiano: l'inglese e' il nome
            return False
        nuda = re.sub(r"\S*[._/]\S+|x{4,}", " ", nuda)
        return sua not in ("", "en") and len(nuda.split()) >= 4 and bool(_INGLESE.search(nuda)) and fatto_lingue.lingua(nuda) == "en"   # un pensiero in inglese a chi scrive in italiano
    tagli = [0, *(m.end() for m in _FRASI.finditer(coperto)), len(testo)]
    pezzi = [(testo[a:b].strip(), coperto[a:b].strip()) for a, b in zip(tagli, tagli[1:]) if b > a]
    pezzi = [p for n, p in enumerate(pezzi) if not n or p[0] != pezzi[n - 1][0]]   # la stessa frase due volte di fila. Lontane no: due mostre possono chiudere lo stesso giorno
    primo = next((n for n, (f, nuda) in enumerate(pezzi) if pensiero(f, nuda)), None)
    if primo is None:
        return " ".join(f for f, _nuda in pezzi)
    # Dopo un pensiero, di un ragionamento lungo restavano pezzi senza capo ne' coda: vale quello che ha detto prima, o se no la prima cosa che dice di fare.
    if prima := " ".join(f for f, _nuda in pezzi[:primo] if len(f.split()) >= 3 and _comincia(f) and not f.endswith("…")):
        return prima
    return next((f for f, nuda in pezzi[primo:] if _DICE_CHE_FA.match(f) and not f.endswith("…") and not pensiero(f, nuda)), "")
