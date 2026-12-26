"""«prezzo_finan», «importo_tot», «data_nascita»: in un foglio nuovo i nomi delle colonne li legge una persona (26/12/2026).

Con un'AI vera «la ditta, il prezzo finito e fino a quando vale» e' diventato «ditta | prezzo_finan | scade». I conti erano giusti, ma chi apre il foglio pensa a un errore. Qui passano solo i fogli
nuovi: in quelli che ci sono gia' le intestazioni sono dell'utente.
- la riga in basso fra due parole (o la maiuscola in mezzo: «dataNascita») torna uno spazio, e la prima lettera di ogni colonna diventa maiuscola;
- una parola tagliata torna intera: quella che ha detto l'utente dopo la stessa parola («prezzo finito»), o l'unica della richiesta che comincia cosi'; «tot», «qta», «cod» si sanno;
- «quantita», «citta», «eta» riprendono l'accento.
Resta tutto com'e' se l'utente quel nome l'ha scritto proprio cosi', se il foglio serve a un programma (importare, gestionale, database), se una formula chiama la colonna per nome, o se due colonne
finirebbero con lo stesso nome. Solo codice, sul server."""
from __future__ import annotations

import re

from . import documenti
from .quale_riga import liscio

_I = re.IGNORECASE
_PER_UN_PROGRAMMA = re.compile(r"\b(?:import(?:are|arl\w{1,2}|azione|ed|ing)?|gestional\w{1,2}|data ?base|sql|csv|json|api|upload|caricar\w{1,4}\s(?:su|sul|sulla|nel|nella|in)|stampa unione|mail ?merge|crm|erp|script)\b", _I)
_IN_ITALIANO = re.compile(r"\b(?:il|gli|della|del|dei|che|con|una|nel|nella|fammi|crea|metti)\b", _I)
_UNITE = re.compile(r"[^\W_]+(?:_+[^\W_]+)+\Z")
_IN_MEZZO = re.compile(r"[a-zà-ù]{3,}(?:[A-ZÀ-Þ][a-zà-ù]{2,})+\Z")   # «dataNascita» sì, «iPhone» e «kWh» no
_INTERE = {"tot": "totale", "qta": "quantità", "qty": "quantità", "desc": "descrizione", "descr": "descrizione", "cod": "codice", "tel": "telefono", "cell": "cellulare", "num": "numero", "nr": "numero"}
_CON_L_ACCENTO = frozenset("quantita citta eta attivita unita priorita disponibilita modalita localita qualita societa novita universita nazionalita validita mensilita proprieta indennita tipicita capacita velocita".split())
_FINITE = frozenset("sport team hotel budget ticket test email mail link file computer tram stand bonus iban partner manager marketing design stock export import report check staff film club iva bar box set kit web gps euro nord ovest "
                    "contest target brand trend feedback deadline input output post chat blog user smartphone tablet monitor mouse laptop router".split())   # parole intere che finiscono con una consonante


def _intera(parola: str, prima: str, sue: list[str] | None) -> str:
    """«finan» dopo «prezzo» → «finito», se l'utente ha detto «il prezzo finito». sue: le parole della richiesta, in fila (None = non e' in italiano). Una che va bene resta com'e'."""
    if sue is None:
        return parola
    p, lisce = liscio(parola), [liscio(x) for x in sue]
    if p in lisce:   # l'ha detta lui: al massimo le manca l'accento
        return next((x.lower() for x, y in zip(sue, lisce) if y == p and x.lower() != p), parola)
    if p in _CON_L_ACCENTO:
        return p[:-1] + "à"
    if not p.isalpha() or p[-1:] in "aeiou" or p in _FINITE:
        return parola
    if len(p) >= 4 and prima:
        dopo = {lisce[i + 1]: sue[i + 1] for i, x in enumerate(lisce[:-1]) if x == liscio(prima) and len(lisce[i + 1]) > 3 and lisce[i + 1][:3] == p[:3]}
        if len(dopo) == 1:
            return next(iter(dopo.values())).lower()
    intere = {y: x for x, y in zip(sue, lisce) if len(p) >= 3 and y.startswith(p) and len(y) > len(p) + 1}
    return next(iter(intere.values())).lower() if len(intere) == 1 else _INTERE.get(p, parola)


def _per_esteso(nome: str, sue: list[str] | None) -> str:
    parole = [p for p in re.split(r"[_\s]+", re.sub(r"(?<=[a-zà-ù])(?=[A-ZÀ-Þ][a-zà-ù])", " ", nome) if _IN_MEZZO.match(nome) else nome) if p]
    fuori = []
    for i, p in enumerate(parole):
        fuori.append(p if p.isupper() and len(p) > 1 else _intera(p.lower() if _IN_MEZZO.match(nome) else p, parole[i - 1] if i else "", sue))
    t = " ".join(fuori)
    return t[:1].upper() + t[1:]


def corretti(nomi: list, chiesto: str) -> list | None:
    """I nomi delle colonne come li scriverebbe una persona. None = vanno gia' bene, o non si toccano."""
    testi = [n.strip() if isinstance(n, str) else "" for n in nomi]
    if not any(_UNITE.match(n) or _IN_MEZZO.match(n) for n in testi if len(n) <= 40) or _PER_UN_PROGRAMMA.search(chiesto):
        return None
    detto = chiesto.lower()
    if any(n.lower() in detto for n in testi if _UNITE.match(n) or _IN_MEZZO.match(n)):   # «con le colonne nome_file e data_scatto»
        return None
    sue = re.findall(r"[^\W\d_]+", chiesto)[:1500] if _IN_ITALIANO.search(chiesto) else None
    nuovi = [_per_esteso(t, sue) if t and len(t) <= 40 else n for n, t in zip(nomi, testi)]
    return nuovi if len({liscio(str(n)) for n in nuovi if n}) == sum(bool(n) for n in nuovi) else None


def nel_foglio(argomenti: dict, chiesto) -> tuple[dict, str]:
    """Prima di creare un Excel: (gli argomenti, la nota per l'AI)."""
    if documenti.SINONIMI.get(che := str(argomenti.get("formato") or "").strip().lower().lstrip("."), che) != "excel":
        return argomenti, ""
    fogli = documenti._i_fogli(str(argomenti.get("titolo") or ""), argomenti.get("fogli"), argomenti.get("tabella"), argomenti.get("sezioni"))
    messi, nuovi = [], []
    for nome, righe in fogli:
        cima = next((i for i, r in enumerate(righe[:6]) if sum(isinstance(c, str) and bool(c.strip()) for c in r) > 1), None)
        giusti = corretti(righe[cima], str(chiesto or "")[:10_000]) if cima is not None and len(righe) > cima + 1 else None
        vecchi = [liscio(str(v)) for v, n in zip(righe[cima], giusti) if v != n] if giusti else []
        if giusti and any(isinstance(c, str) and c.startswith("=") and any(v in liscio(c) for v in vecchi) for r in righe for c in r):   # «=prezzo_unit*quantita»
            giusti = None
        messi.append({"nome": nome, "righe": [*righe[:cima], giusti, *righe[cima + 1:]] if giusti else righe})
        nuovi += giusti or []
    if not nuovi:
        return argomenti, ""
    return {**{k: v for k, v in argomenti.items() if k not in ("tabella", "sezioni")}, "fogli": messi}, f" I nomi delle colonne li ho scritti per esteso: {', '.join(f'«{n}»' for n in nuovi[:24] if n)}. Se aggiungi altre righe usa questi."
