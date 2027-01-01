"""Una riga nuova in una tabella di Word: ogni casella sotto il suo titolo, e nella tabella giusta (1/1/2027).

Provando Jack con un'AI vera: «sposta la tombola al sabato alle 21:30». Nel programma ci sono due tabelle uguali, «Ora | Che cosa | Dove», una per giorno. L'AI ha scritto «Tombola | Piazza della Fontana | sabato alle 21:30»
in fondo a quella della domenica, e ha detto di averla messa al sabato. Il PC risponde con la riga accanto e quella nuova: qui si guarda se l'ora sta dove le altre hanno l'ora, e sotto quale titolo e' finita. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_ORA = re.compile(r"(?:alle |ore |h ?)?\d{1,2}[:.]\d\d(?: ?[-–] ?\d{1,2}[:.]\d\d)?")
_DATA = re.compile(r"\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?")
_CIFRA = re.compile(r"(?:€ ?)?\d[\d.,]{0,12}(?: ?(?:€|euro|%|kg|g|pz|ore|h))?")
_C_E_UN_ORA = re.compile(r"(?<![\d:.,])\d{1,2}[:.]\d\d(?![\d:.,])")
_GIORNI = re.compile(r"\b(?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b")


def _genere(c: str) -> str:
    c = " ".join(c.split()).lower()
    return "l'ora" if _ORA.fullmatch(c) else "la data" if _DATA.fullmatch(c) else "un numero" if _CIFRA.fullmatch(c) else ""


def _celle(riga: str) -> list[str]:
    return [c.strip() for c in re.sub(r"^\s*-\s", "", riga).split(" | ")]


def _aggiunte(esito) -> tuple[list[str], list[str]]:
    """(la riga che c'era, quelle nuove) come le ridice il PC. ([], []) = non era una tabella."""
    testo = str((esito or {}).get("testo") or "")[:20_000]
    if "della tabella" not in testo or "dice:" not in testo:
        return [], []
    righe = [r.strip() for r in testo.split("dice:", 1)[1].split("\n") if " | " in r]
    return (righe[:1], righe[1:]) if len(righe) > 1 else ([], [])


def _titolo(testo: str, riga: str) -> tuple[str, int]:
    """(il titolo sopra la tabella che ha questa riga, quante tabelle con quella testata ci sono)."""
    righe = [r.strip() for r in str(testo or "")[:200_000].split("\n")]
    qui = next((i for i, r in enumerate(righe) if r and liscio(r) == liscio(riga)), -1)
    if qui < 0:
        return "", 0
    su = qui
    while su > 0 and " | " in righe[su - 1]:
        su -= 1
    return next((r for r in reversed(righe[:su]) if r and " | " not in r), ""), sum(liscio(r) == liscio(righe[su]) for r in righe)


def nota(a: dict, esito, letto) -> str:
    """Sotto il risultato di «in_fondo» in una tabella. "" = e' al posto suo."""
    if a.get("azione") != "cambia_testo" or not a.get("in_fondo"):
        return ""
    prima, nuove = _aggiunte(esito)
    if not prima:
        return ""
    modello, storte = [_genere(c) for c in _celle(prima[0])], []
    for r in nuove[:20]:
        celle = _celle(r)
        for i, che in enumerate(modello[:len(celle)]):
            if che and celle[i] and not _genere(celle[i]) and (any(_genere(c) == che for j, c in enumerate(celle) if j != i and not (j < len(modello) and modello[j])) or che == "l'ora" and any(_C_E_UN_ORA.search(c) for j, c in enumerate(celle) if j != i)):
                storte.append((r, i, che))
                break
    fuori = "".join(f"\n(Dall'app: nella riga nuova «{r[:120]}» le caselle sono nell'ordine sbagliato: nella colonna {i + 1} le altre righe hanno {che}, come «{prima[0][:80]}». Togli quella riga e rimettila con ogni cosa sotto il suo titolo.)" for r, i, che in storte[:2])
    titolo, quante = _titolo(letto, prima[0])
    if quante > 1 and titolo:
        suo, dette = set(_GIORNI.findall(liscio(titolo))), {g for r in nuove for g in _GIORNI.findall(liscio(r))}
        if dette and suo and not dette & suo:
            fuori += f"\n(Dall'app: di tabelle cosi' ce ne sono {quante}, e questa riga l'hai messa in quella sotto «{titolo[:80]}», ma la riga parla di {', '.join(sorted(dette))}. Toglila da qui e mettila nell'altra tabella, in fondo a quella.)"
        else:
            fuori += f"\n(Dall'app: di tabelle cosi' ce ne sono {quante}. La riga nuova sta in quella sotto «{titolo[:80]}»: se l'utente la voleva in un'altra, spostala adesso.)"
    return fuori
