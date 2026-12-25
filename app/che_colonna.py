"""In una tabella con due prezzi per riga, a quale colonna appartiene ognuno (25/12/2026).

Provando Jack con un'AI vera, dalla pagina di un rifugio arrivava cosi':
    · | Bassa stagione | Alta stagione
    · Mezza pensione | 55 € | 63 €
e nel file ha scritto «mezza pensione 55 € (alta stagione)». I nomi stanno una riga sopra, e un'AI piccola li perde. Qui ognuno va accanto al suo numero:
    · Mezza pensione | Bassa stagione: 55 € | Alta stagione: 63 €
Solo dove ci si puo' sbagliare: due numeri o piu' nella stessa riga, e una tabella che non e' enorme."""
from __future__ import annotations

import re

_CELLE = re.compile(r"^(\s*· ?)(.*\|.*)$")
_NUMERO = re.compile(r"\d")
_VALORE = re.compile(r"(?i)^[^\w\d]{0,3}(?:€|\$|£|eur\b|usd\b)?\s?[-+]?\d[\d.,:/ ]{0,16}\s?(?:€|\$|£|%|eur\w*|usd|chf|[a-zà-ÿ²³°]{1,6}\b|/\s?\w{1,10}){0,3}\W{0,2}$")
_SOLDI = re.compile(r"(?i)€|\$|£|\beuro?\b|\busd\b|\bchf\b|\d%")
MASSIMO_RIGHE, MASSIMO_COLONNE, IN_PIU = 25, 7, 3000


def _celle(riga: str) -> tuple[str, list[str]]:
    m = _CELLE.match(riga) if len(riga) <= 600 else None
    return (m[1], [c.strip() for c in m[2].split("|")]) if m else ("", [])


def _e_testa(celle: list[str], sotto: list[str]) -> bool:
    """I nomi delle colonne: parole, e non altri valori. La prima puo' essere vuota. «1 notte | 2 notti» sono nomi se sotto ci sono dei prezzi."""
    if not 3 <= len(celle) <= MASSIMO_COLONNE or len(celle[0]) > 40 or any(not 1 < len(c) <= 40 or _SOLDI.search(c) for c in celle[1:]) or len({c.lower() for c in celle[1:]}) != len(celle) - 1:
        return False
    prezzi = len(sotto) == len(celle) and any(_SOLDI.search(c) for c in sotto[1:])
    return all(not _VALORE.match(c) or prezzi and re.search(r"[^\W\d_]{3}", c) for c in celle[1:])


def nomi_accanto(testo) -> str:
    """Lo stesso testo, coi nomi delle colonne accanto ai numeri che si possono scambiare."""
    if not isinstance(testo, str) or testo.count("|") < 4 or len(testo) > 400_000:
        return testo
    righe, i, in_piu = testo.split("\n"), 0, 0
    while i < len(righe):
        _segno, testa = _celle(righe[i])
        if not testa or not _e_testa(testa, _celle(righe[i + 1])[1] if i + 1 < len(righe) else []):
            i += 1
            continue
        fine = i + 1
        while fine < len(righe) and len(c := _celle(righe[fine])[1]) == len(testa) and c[0]:
            fine += 1
        corpo = [(j, *_celle(righe[j])) for j in range(i + 1, fine)]
        if 1 <= len(corpo) <= MASSIMO_RIGHE and any(sum(bool(_VALORE.match(x)) for x in c[1:]) >= 2 for _j, _s, c in corpo):
            for j, segno, c in corpo:
                if sum(bool(_NUMERO.search(x)) for x in c[1:]) < 2:
                    continue
                nuova = segno + " | ".join([c[0], *(f"{n}: {x}" if x and not x.lower().startswith(n.lower()) else x for n, x in zip(testa[1:], c[1:]))])
                if (in_piu := in_piu + len(nuova) - len(righe[j])) > IN_PIU:
                    return "\n".join(righe)
                righe[j] = nuova
        i = max(fine, i + 1)
    return "\n".join(righe)
