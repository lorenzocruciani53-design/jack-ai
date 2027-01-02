"""Otto camminate registrate, e due file erano la stessa: nel foglio c'era due volte, e il totale la contava due volte (2/1/2027, con un'AI vera).

Chi copia i file dal telefono ne ha spesso due uguali con due nomi («Attivita.gpx», «Attivita (1).gpx»). L'AI li legge uno alla volta e non se ne accorge; un programma confronta le parole e lo sa.
- nota(): sotto a un documento letto: «e' uguale parola per parola a quello letto prima».
Mai per le copie che ha fatto Jack, e mai per i testi corti (due moduli vuoti sono uguali per forza). Solo regole, sul server."""
from __future__ import annotations

import hashlib
import re

CORTO = 120


def _solo(dove) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


def _impronta(testo) -> str:
    t = re.sub(r"\s+", " ", str(testo or "")).strip()
    return hashlib.sha1(t.encode("utf-8", "replace")).hexdigest() if len(t) >= CORTO else ""


def _l_ha_fatto_lui(stato: dict, dove) -> bool:
    """Una copia, o un documento che ha scritto Jack in questa richiesta."""
    nome = _solo(dove)
    return nome in (stato.get("messi_sul_pc") or {}) or any(len(f) > 2 and re.search(r"\b(?:Copiat|Scritt|Unit|Salvat|Rinominat|Spostat)\w", str(f[2])[:4000]) and nome in str(f[2])[:20_000] for f in stato.get("fatti_pc") or [])


def nota(stato: dict, testi: dict[str, str]) -> str:
    visti, uguali = stato.setdefault("letti_per_contenuto", {}), []
    for dove, testo in list((testi or {}).items())[:60]:
        if not (suo := _impronta(testo)) or _l_ha_fatto_lui(stato, dove):
            continue
        prima = visti.setdefault(suo, str(dove))
        if prima != str(dove):
            uguali.append((_solo(dove), _solo(prima) if _solo(dove) != _solo(prima) else prima))
    if not uguali:
        return ""
    return ("\n\n(Dall'app, non dall'utente) " + "; ".join(f"«{a}» e' uguale parola per parola a «{b}»" for a, b in uguali[:12])
            + ": e' la stessa cosa salvata due volte. In un elenco, in un conto o in un totale va messa UNA volta sola; non cancellare niente se non l'ha chiesto, e di' all'utente che c'e' un doppione.")
