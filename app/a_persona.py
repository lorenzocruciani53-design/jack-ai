"""Un prezzo che non e' «a persona» non si moltiplica per le persone (25/12/2026).

Provando Jack con un'AI vera: «partiamo in due, lasciamo la macchina nove giorni: con quale parcheggio spendiamo meno?». Aveva letto tutte e quattro le pagine, e poi ha contato il posto auto due
volte, «5,50 € × 9 giorni × 2 persone»; a persona c'era solo la navetta. Succede uguale con le camere («80 € a notte») e con gli affitti. Chi rilegge la risposta ha detto OK.
Qui si guarda la riga della pagina da cui viene quel prezzo: se non dice «a persona», l'AI rifa' il conto. Solo regole, niente AI."""
from __future__ import annotations

import re

from . import conti_giusti
from .quale_riga import liscio

_I = re.IGNORECASE
_A_CIFRE = {"due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5,
            "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "dois": 2, "duas": 2, "quatro": 4}
_N = r"(\d{1,2}|" + "|".join(_A_CIFRE) + ")"
_PERSONE = r"(?:person[ea]\w*|adult[ie]?\b|adults?\b|people|ospiti|guests?|passegger\w+|passengers?|erwachsene\w*|gaste|personnes?|adultes?|personas?|pessoas?|adultos?|leute)"
_IN_QUANTI = re.compile(rf"\b(?:in|siamo(?: in)?|per|saremo(?: in)?|we are|for|zu|wir sind(?: zu)?|a|nous sommes|somos|on est)\s+{_N}\b(?!\s*(?:giorn|nott|or[ae]\b|minut|settiman|mes[ei]\b|ann[oi]\b|euro|€|km|pagin|righ|file|foto|day|night|week|"
                        rf"tag|nacht|nuit|jour|noche|dia|noite|stanz|camer|bagn|volt|part|pezz|copi|modi|citt|post[oi]|[a-z]*%))|\b{_N}\s+{_PERSONE}", _I)
_VALE_PER_UNO = re.compile(rf"\b(?:a|per|pro|par|por|each|ogni|cadaun\w*|ciascun\w*)\s?(?:{_PERSONE}|testa|kopf|tete|cabeza|cabeca|head|ospite|biglietto|bambin\w+|adulto)\b|\b(?:cadaun\w*|ciascun\w*|each|a testa|p\.?p\.?|pers\.)", _I)
_CIFRA = r"\d{1,5}(?:[.,]\d{1,2})?"
_PRODOTTO = re.compile(rf"(?P<p>{_CIFRA})\s?(?:€|euro\b|eur\b)(?P<dopo>[^=\n|;]{{0,90}})", _I)
_PER_TANTI = re.compile(rf"[×x*·]\s?(?P<n>\d{{1,2}})\b\s?(?P<cosa>[^\W\d]{{0,14}})", _I)


def in_quanti(chiesto) -> int:
    """In quante persone sono, da come l'ha scritto. 0 = non lo dice, o e' una sola."""
    m = _IN_QUANTI.search(liscio(str(chiesto or "")[:3000]))
    if not m:
        return 0
    detto = m[1] or m[2]
    n = int(detto) if detto.isdigit() else _A_CIFRE[detto]
    return n if 2 <= n <= 20 else 0


def _righe_del_prezzo(p: float, testi) -> tuple[list[str], bool]:
    """(le righe lette dove c'e' quel prezzo, una dice che vale per persona?)."""
    trovate, a_persona = [], False
    for t in testi:
        righe = [r.strip(" ·\t") for r in str(t)[:60_000].splitlines() if len(r) < 400]
        generale = any(_VALE_PER_UNO.search(liscio(r)) and not re.search(r"\d", r) for r in righe)   # «I prezzi sono a persona»: vale per tutta la pagina
        for r in righe:
            if any(abs(conti_giusti.numero(x) - p) < 0.001 for x in re.findall(rf"(?<![\d.,]){_CIFRA}(?![\d]|[.,]\d)(?=\s?(?:€|euro|eur\b))|(?<=€\s)(?<![\d.,]){_CIFRA}(?![\d])|(?<=€){_CIFRA}(?![\d])", r)):
                trovate.append(r)
                a_persona = a_persona or generale or bool(_VALE_PER_UNO.search(liscio(r)))
    return list(dict.fromkeys(trovate)), a_persona


def controlla(stato: dict, chiesto, risposta: str) -> str:
    """Quello che non va nel conto che sta per dire, detto a Jack. "" = va bene, o da qui non si sa."""
    n = in_quanti(chiesto)
    testi = [t for t in (stato.get("letti_pc") or []) if isinstance(t, str)]
    if not n or not testi or not isinstance(risposta, str):
        return ""
    altrove = _IN_QUANTI.sub(" ", liscio(str(chiesto)[:3000]))   # «per 2 persone, 2 notti»: un «× 2» senza nome puo' essere le notti
    altri_n = bool(re.search(rf"(?<![\d.,])(?:{'|'.join([str(n), *(k for k, v in _A_CIFRE.items() if v == n)])})(?![\w.,]\d|\w)", altrove))
    for m in list(_PRODOTTO.finditer(risposta[:12_000]))[:80]:
        volte = [q for q in _PER_TANTI.finditer(m["dopo"]) if int(q["n"]) == n]
        per_loro = next((q for q in volte if re.match(_PERSONE, liscio(q["cosa"]))), None)
        senza_nome = next((q for q in volte if not q["cosa"]), None)
        if not per_loro and (not senza_nome or altri_n):
            continue
        try:
            p = conti_giusti.numero(m["p"])
        except ValueError:
            continue
        righe, a_persona = _righe_del_prezzo(float(p), testi)
        if not righe or a_persona:
            continue
        loro = list(dict.fromkeys(r.strip(" ·\t")[:120] for t in testi for r in str(t)[:60_000].splitlines() if len(r) < 400 and re.search(r"\d", r) and _VALE_PER_UNO.search(liscio(r))))[:4]
        conto = (m["p"] + " €" + m["dopo"]).strip(" *_(")[:80]
        return (f"Nel conto «{conto}» hai moltiplicato per le {n} persone un prezzo che non e' a persona: nella pagina c'e' scritto «{righe[0][:140]}», e si paga una volta sola anche in {n}. "
                + (f"A persona ci sono solo: {'; '.join(f'«{r}»' for r in loro)}. " if loro else "")
                + "Rifai il conto di ognuno da capo, una voce alla volta, guardando nella sua pagina a che cosa si riferisce ogni prezzo (al giorno, a settimana intera, a persona, a viaggio, una volta sola)"
                + (", coi totali fatti da calcola" if "calcola" in str(stato.get("nomi_attivi") or "") else "") + "; poi rispondi col piu' conveniente e coi numeri giusti dappertutto.")
    return ""
