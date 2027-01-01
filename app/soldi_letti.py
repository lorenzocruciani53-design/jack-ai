"""«Escursione a Sintra: 38,50 euro», e quel prezzo non era scritto da nessuna parte (26/12/2026).

Provando Jack con un'AI vera: il controllo sui totali le diceva «rifallo con calcola», e per spiegarsi portava un conto d'esempio. L'AI ha calcolato l'esempio, e uno di quei numeri e' finito nella risposta al posto del
prezzo vero (70 euro). Un esempio coi numeri un'AI piccola lo copia: al suo posto qui ci sono i soldi che ha letto davvero, documento per documento.
- dopo_il_conto(): nel conto c'e' una cifra che non ha letto e che nessuno le ha detto: glielo si dice, e quel risultato non vale come «letto»;
- quali():         i soldi letti, da mettere nelle correzioni;
- verita():        la cifra mai letta e' rimasta nella risposta: l'utente lo sa.
Solo regole. Sta sul server."""
from __future__ import annotations

import contextlib
import re

from . import conti_giusti, ore_contate, somme

_I = re.IGNORECASE
_CIFRA = re.compile(r"(?<![\w.,])(?:\d{1,3}(?:[. ]\d{3})+(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?)(?![\w%]|[.,]\d)")
_SOLDI = re.compile(r"(?:€|\$|£) ?\d[\d.,]{0,14}\d|(?<![\w.,/:])\d[\d.,]{0,14} ?(?:€|euro\b|eur\b|\$|usd\b|£|chf\b)", _I)
_DI_TUTTI = {100.0, 1000.0, 10000.0, 365.0, 366.0, 360.0, 3600.0, 1024.0, 1440.0}   # percentuali, giorni, minuti: non li deve aver letti


def _fonti(stato: dict, chiesto) -> list[str]:
    return [str(chiesto or ""), *(str(t) for t in stato.get("letti_pc") or []), *(str(t) for _chi, t in stato.get("detti_prima") or [])]


def _di_dove(stato: dict) -> list[tuple[str, list[str]]]:
    fuori = []
    for dove, testo in (stato.get("documenti_letti") or {}).items():
        righe = [" ".join(r.split())[:110] for r in str(testo).splitlines()[:400] if _SOLDI.search(r[:300])]
        if righe:
            fuori.append((re.split(r"[\\/]", str(dove))[-1], righe[:3]))
    return fuori


def quali(stato: dict) -> str:
    """I soldi letti davvero, uno per documento. "" = non ha letto documenti coi prezzi."""
    letti = _di_dove(stato)
    return "I soldi scritti in quello che hai letto: " + "; ".join(f"«{nome}»: {' / '.join(righe)}" for nome, righe in letti[:14]) + "." if letti else ""


# «Paga: 9,50 l'ora», «mi danno 9 l'ora»: senza la parola euro (il sesto ricontrollo, 1/1/2027)
_LA_PAGA = re.compile(r"(?i)\b(?:paga|tariffa|compenso|danno|prend\w{1,3}|pagat\w|rate|lohn|stundenlohn|salario)\b\D{0,20}\d{1,3}(?:[.,]\d{1,2})?|\b\d{1,3}(?:[.,]\d{1,2})?\s?(?:l['’]ora|all['’]ora|/\s?h\b|/\s?ora\b|per ora\b|orari\w?\b|an hour|per hour|die stunde|de l['’]heure|la hora|por hora)")


def _per_quanto(espressione: str, m: re.Match, fonti: list[str]) -> bool:
    """«88*9.50»: e' la paga, e nessuno l'ha detta. «8.5*9», con «9 euro l'ora» scritto li', invece sono le ore (il quinto ricontrollo, 1/1/2027). «16.5/2» e' una media."""
    if re.match(r"\s{0,2}[:/]", espressione[m.end():]):
        return False
    vicino = re.search(r"([\d.,]{1,9})\s{0,2}[*×x:/]\s{0,2}$", espressione[:m.start()]) or re.match(r"\s{0,2}[*×x]\s{0,2}([\d.,]{1,9})", espressione[m.end():])
    if not vicino:
        return bool(re.search(r"[*×x:/]\s{0,2}$", espressione[:m.start()]) or re.match(r"\s{0,2}[*×x]", espressione[m.end():]))
    altro = vicino[1].strip(".,")
    return not any(somme._c_era(altro, [s[0]]) for t in fonti for s in (*_SOLDI.finditer(t[:200_000]), *_LA_PAGA.finditer(t[:200_000])))


def sconosciuti(stato: dict, chiesto, espressione) -> list[str]:
    """Le cifre del conto che non ha letto e che nessuno le ha detto. Quelle piccole e intere no: sono le persone, i giorni, i pezzi."""
    fonti, fuori = _fonti(stato, chiesto), []
    di_ore = ore_contate.serve(chiesto)   # «22-6.30» sono 8,5 ore: non c'e' scritto, e il conto giusto veniva buttato (1/1/2027)
    for m in list(_CIFRA.finditer(str(espressione or "")[:1000]))[:60]:
        try:
            v = conti_giusti.numero(m[0])
            if di_ore and v <= 24 and v * 4 == int(v * 4) and not _per_quanto(str(espressione), m, fonti):
                continue
            if v >= 2 and v not in _DI_TUTTI and (v != int(v) or v >= 100) and not somme._c_era(m[0], fonti):
                fuori.append(m[0])
        except (ValueError, ArithmeticError):
            continue
    return list(dict.fromkeys(fuori))


def dopo_il_conto(stato: dict, chiesto, espressione, esito: str) -> tuple[str, bool]:
    """(il risultato di «calcola», con quello che non va; vale come cosa letta?)."""
    if not stato.get("sul_pc") or not (stato.get("documenti_letti") or stato.get("letti_pc")) or not (ignoti := sconosciuti(stato, chiesto, espressione)):
        return esito, True
    veri = quali(stato)
    return (f"{esito}\nATTENZIONE: {', '.join(f'«{x}»' for x in ignoti[:6])} non {'e' if len(ignoti) == 1 else 'sono'} in niente di quello che hai letto, e l'utente non l'ha detto: questo risultato non usarlo. "
            + (veri + " Rifai il conto con quelli che servono." if veri else "Rifai il conto coi numeri veri.")), False


# «Dieci euro l'ora», «60 euro a notte», «con l'aumento del dieci per cento»: il prezzo di uno, o la percentuale, l'ha detto lui
_DI_UNO = re.compile(r"(?i)(\d{1,5}(?:[.,]\d{1,2})?)\s?(?:€|euro|eur)?\s?(?:l['’]\s?ora|all['’]\s?ora|/\s?(?:h|ora|notte|pezzo)\b|(?:a|al|alla|per|ogni|ciascun\w?)\s(?:ora|notte|testa|persona|pezzo|giorno|mese|volta|lezione|km|metro|mq|kg|chilo|ognuno)\b|l['’]un[oa]\b|cad\w*|an hour|per hour|a night|each)")
_PER_CENTO = re.compile(r"(?i)(\d{1,2}(?:[.,]\d{1,2})?)\s?(?:%|per\s?(?:cento|100)\b|percent\b|prozent\b)")


def _conti_chiesti(stato: dict, chiesto) -> set[int]:
    """I centesimi che vengono dal conto chiesto: «quanto devo dare a ognuno, sono dieci euro l'ora» e 12 ore fanno 120, che non e' scritto da nessuna parte ed e' giusto."""
    from .mai_detto import _in_cifre
    detto = _in_cifre(str(chiesto or "")[:6000])
    uno, cento = [[conti_giusti.numero(x) for x in list(dict.fromkeys(r.findall(detto)))[:6]] for r in (_DI_UNO, _PER_CENTO)]
    if not uno and not cento:
        return set()
    letti = {conti_giusti.numero(m[0]) for t in (detto, *(str(t)[:60_000] for t in stato.get("letti_pc") or [])) for m in list(_CIFRA.finditer(t))[:600]}
    interi = [n for n in range(2, 13) if re.search(rf"\b{n}\b", detto)] or [1]   # «60 euro a notte, due notti»
    fuori = {round(u * n * k * 100) for u in uno for n in letti for k in (1, *interi)}
    return fuori | {round(n * (100 + s * p) / 100 * 100) for p in cento for n in letti for s in (1, -1)} | {round(n * p) for p in cento for n in letti}


def _coi_patti(stato: dict, chiesto) -> set[int]:
    """I centesimi che vengono dai patti scritti nel documento: «3 mesi di ritardo», 650 euro al mese e la mora del 5 per cento fanno 2.047,50 (1/1/2027)."""
    from .mai_detto import _in_cifre
    testi = [str(t)[:60_000] for t in (stato.get("documenti_letti") or {}).values()][:8]
    detto = _in_cifre(str(chiesto or "")[:6000])
    quanti = [n for n in range(1, 61) if n == 1 or re.search(rf"(?<![\d.,/:]){n} (?:mes[ei]|mensilita|mensilità|settiman\w|giorn\w|nott\w|ann[oi]|person\w|volt\w|rat[ae]|ore|ora|month\w*|day\w*|week\w*)\b", detto, _I)][:5]
    cento = [0.0, *dict.fromkeys(float(conti_giusti.numero(x)) for t in testi for x in _PER_CENTO.findall(t))][:5]
    soldi = list(dict.fromkeys(float(conti_giusti.numero(m[1] or m[2] or m[3])) for t in testi for m in list(somme._SOLDI.finditer(t))[:60]))[:60]
    return {round(s * n * f * 100) for s in soldi for n in quanti for p in cento for f in {1 + p / 100, 1 - p / 100, p / 100 or 1.0}}


def verita(stato: dict, risposta: str, chiesto) -> str:
    """La cifra che nessuno ha scritto e' ancora li'."""
    fuori, fonti, detti = [], _fonti(stato, chiesto), [m[1] or m[2] or m[3] for m in list(somme._SOLDI.finditer(risposta[:8000]))[:24]]
    somma, insieme = lambda x: round(conti_giusti.numero(x) * 100), {0}  # noqa: E731
    for x in list(dict.fromkeys(d for d in detti if d and somme._c_era(d, fonti)))[:14]:   # «in tutto 415»: la somma di quelli veri, anche se l'ha fatta a mente
        insieme |= {y + somma(x) for y in insieme}
    for t in list((stato.get("documenti_letti") or {}).values())[:8]:   # «i soffitti sono 390 euro in piu'»: 1.650 e 390, nello stesso preventivo, fanno 2.040 (1/1/2027)
        with contextlib.suppress(ValueError, ArithmeticError):
            suoi = list(dict.fromkeys(somma(m[1] or m[2] or m[3]) for m in list(somme._SOLDI.finditer(str(t)[:60_000]))[:40]))
            insieme |= {a + b for n, a in enumerate(suoi) for b in suoi[n + 1:]} if len(suoi) <= 12 else set()
    with contextlib.suppress(ValueError, ArithmeticError):
        insieme |= _conti_chiesti(stato, chiesto)
    with contextlib.suppress(ValueError, ArithmeticError):
        insieme |= _coi_patti(stato, chiesto)
    for m in list(somme._SOLDI.finditer(risposta[:8000]))[:12]:
        if somme._inventato(stato, str(chiesto or ""), risposta, m) and somma(m[1] or m[2] or m[3]) not in insieme:
            fuori.append(m[1] or m[2] or m[3])
    fuori = list(dict.fromkeys(fuori))[:3]
    return (f"Attenzione: {' e '.join(f'«{x}»' for x in fuori)} non {'l' if len(fuori) == 1 else 'li'}{chr(39) if len(fuori) == 1 else ' '}ho {'trovato scritto' if len(fuori) == 1 else 'trovati scritti'} da nessuna parte. "
            "Controlla prima di usarl" + ("o." if len(fuori) == 1 else "i.")) if fuori else ""
