"""Il secondo parere vede le righe da cui vengono i numeri della risposta, e un dato letto non lo cancella (30/12/2026).

«Quanto si paga di TARI a Lecce per 80 metri quadri in due?»: nella pagina c'era scritto 312,57 €, e la risposta lo diceva. Chi ricontrolla riceveva solo le prime righe di quella pagina, il numero
non lo trovava, e all'utente arrivava «l'importo non puo' essere calcolato». Il dato giusto, trovato, buttato via."""
from __future__ import annotations

import itertools
import re

from . import per_intero

QUANTO, PEZZI = 3500, 40
_NUMERO = re.compile(r"(?<![\w.,:])\d(?:[\d.,:]{0,14}\d)?(?![\w])")
_SOLDI = re.compile(r"(?:€|\beuro)\s?(\d(?:[\d.,]{0,12}\d)?)|(?<![\d.,:])(\d(?:[\d.,]{0,12}\d)?)\s?(?:€|euro\b)", re.I)
_ORE = re.compile(r"(?<![\d.,:€])(\d{1,2}[:.]\d\d)()(?![\d.,:]|\s?(?:€|euro\b))", re.I)
_MISURE = re.compile(r"(?<![\d.,:])(\d(?:[\d.,]{0,12}\d)?)()\s?(?:km\b|chilometri\b|kwh\b|minuti\b)", re.I)


def _testi(stato: dict) -> list[str]:
    fuori = []
    for m in stato.get("messages") or ():
        if isinstance(m, dict) and m.get("role") == "tool" and isinstance(t := per_intero.di(m.get("content")), str) and t.strip():
            fuori.append(t[:200_000])
    return fuori[-12:]


def _dove(numero: str, testo: str):
    return itertools.islice(re.finditer(rf"(?<![\d.,]){re.escape(numero)}(?![\d]|[.,]\d)", testo), 2)


def righe(stato: dict, bozza) -> str:
    """I pezzi delle pagine lette in cui stanno i numeri della risposta. "" se non ce n'e'."""
    if not isinstance(bozza, str) or not (testi := _testi(stato)):
        return ""
    dove = []
    for n in list(dict.fromkeys(_NUMERO.findall(bozza[:8000])))[:PEZZI]:
        if len(n) < 2 or re.fullmatch(r"(?:19|20)\d\d", n):
            continue
        dove += [(i, max(0, m.start() - 140), min(len(t), m.end() + 100)) for i, t in enumerate(testi) for m in _dove(n, t)]
    fuori, quanto = [], 0
    for i, gruppo in itertools.groupby(sorted(set(dove)), key=lambda x: x[0]):
        da, a = None, None
        uniti = []
        for _i, inizio, fine in gruppo:
            if da is not None and inizio <= a:
                a = max(a, fine)
                continue
            if da is not None:
                uniti.append((da, a))
            da, a = inizio, fine
        uniti.append((da, a))
        for da, a in uniti:
            pezzo = " ".join(testi[i][da:a].split())
            if quanto + len(pezzo) > QUANTO:
                return "\n".join(fuori)
            fuori.append(f"… {pezzo} …")
            quanto += len(pezzo)
    return "\n".join(fuori)


def _dati(testo: str, regola: re.Pattern, quanti: int = 200) -> list[str]:
    return [re.sub(r"[.,](?=\d{3}(?!\d))", "", m[1] or m[2]).replace(".", ",") for m in itertools.islice(regola.finditer(testo), quanti)]


def perde_un_dato(stato: dict, bozza, corretta) -> bool:
    """La risposta aveva prezzi, orari o chilometri scritti nelle pagine lette, e in quella corretta non ne resta neanche uno di quel genere: non e' una correzione."""
    if not isinstance(bozza, str) or not isinstance(corretta, str) or not (testi := _testi(stato)):
        return False
    chiesti = str(stato.get("chiesto") or "")
    regola = max((_SOLDI, _ORE, _MISURE), key=lambda r: len(_dati(bozza, r)))   # quello di cui parla di piu'
    letti = {d for t in testi for d in _dati(t, regola, 3000)} - set(_dati(chiesti, regola))
    return bool(set(_dati(bozza, regola)) & letti) and not set(_dati(corretta, regola)) & letti
