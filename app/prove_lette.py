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
    fuori, lunghi, corti = [], 0, 0
    for m in reversed(stato.get("messages") or ()):
        if isinstance(m, dict) and m.get("role") == "tool" and isinstance(t := per_intero.di(m.get("content")), str) and t.strip():
            lungo = len(t) > 400   # dodici conti di fila («20:30 + 4 minuti») spingevano fuori il foglio da cui venivano, e chi ricontrollava diceva «mi hanno dato solo una riga» (1/1/2027)
            lunghi, corti = lunghi + lungo, corti + (not lungo)
            if (lunghi if lungo else corti) <= 12:
                fuori.append(t[:200_000])
    return fuori[::-1]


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


# «320 euro» era giusto, e chi ricontrollava l'ha fatto diventare 490 con tre figli dai nomi inventati: delle iscrizioni gli arrivava solo la prima riga, tagliata a meta' (1/1/2027)
TUTTO, UNO = 20_000, 12_000
_TAGLIATO = "\n[… qui il testo continua e non si vede: quello che manca in questo punto la bozza l'ha letto, e NON e' un errore]"
_MAIUSCOLA = re.compile(r"(?<=[a-zà-ÿ,;(] )([A-ZÀ-Þ][a-zà-ÿ'’]{2,20})(?![\w'’])")
_IN_TESTA = re.compile(r"(?m)^[ \t]{0,8}(?:[-*•]|\d{1,2}[.)]|\|)?[ \t]{0,3}\**([A-ZÀ-Þ][a-zà-ÿ'’]{2,20})(?: [A-ZÀ-Þ][a-zà-ÿ'’]{2,20})?\**[ \t]{0,3}([(:|–-][^\n]{6,200})$")


_NON_E_UN_NOME = frozenset("lunedì martedì mercoledì giovedì venerdì sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre attenzione nota buona buon totale euro italia inoltre quindi infine".split())


def documenti(stato: dict) -> str:
    """I testi letti in questa richiesta, interi: per chi ricontrolla una risposta nata dai file. "" se non ha letto file (le pagine del web sono lunghe, e di quelle basta righe())."""
    if not (stato.get("sul_pc") or stato.get("letti_pc") or stato.get("documenti_letti")) or not (testi := _testi(stato)):
        return ""
    fuori, resta = [], TUTTO
    for t in reversed(testi):   # gli ultimi letti sono quelli da cui viene la risposta
        if resta < 400:
            fuori.append(_TAGLIATO.strip())
            break
        quanto = min(UNO, resta)
        fuori.append(t if len(t) <= quanto else t[:quanto].rsplit("\n", 1)[0] + _TAGLIATO)
        resta -= len(fuori[-1])
    return "\n---\n".join(reversed(fuori))


def nomi_inventati(corretta, bozza, *noti) -> list[str]:
    """I nomi che in quella corretta compaiono dal niente: ne' nei documenti, ne' nella bozza, ne' in quello che ha scritto l'utente. Chi ricontrolla ha solo quei testi: se li' non ci sono, se li e' inventati."""
    if not isinstance(corretta, str) or not isinstance(bozza, str):
        return []
    saputo = " ".join(str(t or "") for t in (bozza, *noti)).lower().replace("’", "'")
    nuovo = lambda n: n.lower() not in _NON_E_UN_NOME and not re.search(rf"(?<!\w){re.escape(n.lower().replace('’', chr(39)))}(?!\w)", saputo)  # noqa: E731
    in_mezzo = [m[1] for m in itertools.islice(_MAIUSCOLA.finditer(corretta[:20_000]), 200) if nuovo(m[1])]
    code = {re.sub(r"\W+", " ", m[2]).strip().lower() for m in _IN_TESTA.finditer(bozza[:20_000])}   # «- Nora (scuola media): 110 euro» diventata «- Maria (scuola media): 110 euro»
    in_testa = [m[1] for m in _IN_TESTA.finditer(corretta[:20_000]) if nuovo(m[1]) and re.sub(r"\W+", " ", m[2]).strip().lower() in code]
    return list(dict.fromkeys([*in_mezzo, *in_testa]))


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
