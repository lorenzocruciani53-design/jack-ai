"""«In ordine di cantante, e per ogni cantante dal più vecchio al più nuovo»: il secondo ordine, e il foglio che si ordina li' dov'e' (2/1/2027).

Provando Jack con un'AI vera: i dischi erano in fila per cantante, e dentro a ognuno gli anni alla rinfusa; e la risposta diceva «dal più vecchio al più nuovo».
Il PC ordina per una colonna sola, e a parita' lascia le righe come stavano: ordinando prima per anno e poi per cantante viene giusto. La prima delle due la fa l'app.
- seconda():  quale colonna viene dopo, e in che verso;
- prima_di(): l'AI sta per ordinare un foglio: le chiamate da fare prima;
- nota():     «me li metti in ordine di…», e il foglio e' uno solo: la chiamata pronta.
Nel dubbio niente. Solo regole, sta sul server."""
from __future__ import annotations

import datetime
import re

from . import conti_a_programma, ordine_chiesto
from .quale_riga import liscio

_COL = r"(?:il |la |lo |i |le |gli |l')?(?P<che>[a-z]{3,20}(?: (?:di|del|della) [a-z]{3,20})?)"
# dopo «in ordine di cantante»: «e per ogni cantante…», «e a parità di…», «e dentro ogni reparto…»
_DENTRO = re.compile(r"[\s,;:(]{0,4}(?:e,? |ed,? |poi,? |e poi,? |ma )?(?:per|in|a|di|dentro|dentro a|all'interno di|fra|tra) (?:ogni|ciascun[oa]?|parita' di|parita di|uno stesso|lo stesso|la stessa|gli stessi|le stesse|ognun[oa]|ciascun[oa])\b(?: (?!per |dal |dall|poi |in )[a-z]{3,20}\b)?[ ,:(]{0,3}(?:(?:mettili|mettile|ordinali|ordinale|ordinati|ordinate|messi|messe|vanno|li voglio|le voglio) )?")
_POI = re.compile(r"[\s,;:(]{0,4}(?:e |ed )?(?:poi|dopo|secondariamente|then(?: by)?|and then(?: by)?) (?:ancora |anche )?(?:di |per |in ordine di |in base a |by )?" + _COL)
_E_COL = re.compile(r" (?:e|ed|and) (?:di |per |in ordine di |by )?" + _COL + r"\b(?! (?:sono|e'|ha|hanno|mi|ti|ci|che)\b)")
_PER_COL = re.compile(r"(?:in ordine (?:alfabetico )?di |ordinat[ie] per |per |di |by )" + _COL)
_DAL = re.compile(r"(?:prima |comincia(?:ndo)? )?(?:dal(?:la)? |l'|il |la |i |le )?(?:(?!piu|meno)[a-z]{3,14} )?(?P<v>piu'?|meno) (?P<come>[a-z]{4,14})")
_VECCHIO, _NUOVO = re.compile(r"(?:vecchi|antic|lontan|remot)"), re.compile(r"(?:nuov|recent|giovan)")
_CARO, _POCO = re.compile(r"(?:car[oaie]|costos)"), re.compile(r"(?:economic|convenient)")
_ANNO = re.compile(r"\b(?:ann[oi]|annata|year|uscit[oa]|pubblicat[oa])\b")
# «me li metti in ordine», «riordinalo», «ordina il foglio»: il suo, li' dov'e'
_LI_DOV_E = re.compile(r"\b(?:(?:me |ce )?(?:li|le|lo|la) (?:metti|mettete|ordini|riordini|rimetti|sistemi|puoi (?:mettere|ordinare|riordinare))|(?:metti|rimetti|ordina|riordina|sistema)(?:me|ce)?(?:li|le|lo|la)|(?:metti|rimetti|ordina|riordina|sistema)(?:mi|ci)? (?:\w{1,8} )?(?:il |lo |la |l'|i |le |quel |quest[oa] )(?:mi[oa] )?(?:foglio|elenco|excel|tabella|lista|righe|file))\b")
_UN_ALTRO = re.compile(r"\b(?:nuov[oa] (?:file|foglio|excel|documento)|(?:file|foglio|excel|documento|elenco|lista) nuov[oa]|in un (?:altro|word|pdf|documento)|una copia|a parte|qui in chat|in chat|scrivimel[ie]|stamp\w+|pdf|word|senza (?:toccare|cambiare|modificare)|cartell[ae]|sottocartell\w+|rinomin\w+|i file|le foto)\b")


def _tipo_anno(v) -> int | None:
    t = str(int(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) else str(v).strip()
    return int(t) if re.fullmatch(r"(?:1[0-9]|20)\d\d", t) else None


def _dei_giorni(testa: list[str], corpo: list[list]) -> int | None:
    """La colonna delle date, o quella dell'anno. Se sono due non si sceglie."""
    def piene(i):
        return [r[i] for r in corpo if i < len(r) and not ordine_chiesto._vuoto(r[i])]
    date = [i for i in range(len(testa)) if (v := piene(i)) and all(isinstance(x, (datetime.date, datetime.datetime)) or ordine_chiesto._giorno(x) is not None for x in v)]
    anni = [i for i in range(len(testa)) if _ANNO.search(liscio(testa[i])) and (v := piene(i)) and all(_tipo_anno(x) is not None for x in v)]
    buone = date or anni
    return buone[0] if len(buone) == 1 else None


def _quella(testa: list[str], corpo: list[list], che: str) -> int | None:
    """La colonna che ha detto: solo se si chiama proprio cosi'."""
    nomi, tolta = [liscio(x).strip() for x in testa], re.sub(r" (?:di|del|della) .*", "", che)
    for c in (che, tolta):
        uguali = [i for i, n in enumerate(nomi) if n == c] or [i for i, n in enumerate(nomi) if len(c) > 3 and any(q[:len(c) - 1] == c[:-1] and abs(len(q) - len(c)) < 2 for q in n.split())]
        if len(uguali) == 1:
            return uguali[0]
    return _dei_giorni(testa, corpo) if re.fullmatch(r"(?:data|date|giorno|anno)", che) else None


def seconda(chiesto, ordine: dict, testa: list, corpo: list[list], prima: int | None) -> tuple[int, bool] | None:
    """(la colonna che viene dopo la prima, al contrario). «ordine» e' uno di ordine_chiesto.voluti."""
    if ordine.get("a") is None or not testa or not all(isinstance(x, str) for x in testa):
        return None
    coda = liscio(re.sub(r"[ \t\xa0]+", " ", str(chiesto or "")[ordine["a"]:ordine["a"] + 220])).replace("’", "'")
    quale, indietro = None, False
    if m := _DENTRO.match(coda):
        resto = coda[m.end():]
        if d := _DAL.match(resto):
            come, meno = d["come"], d["v"] == "meno"
            if _VECCHIO.match(come) or _NUOVO.match(come):
                quale, indietro = _dei_giorni(testa, corpo), bool(_NUOVO.match(come)) != meno
            elif _CARO.match(come) or _POCO.match(come):
                quale, indietro = ordine_chiesto._colonna(testa, corpo, {"che": "", "tipo": "numero", "soldi": True}), bool(_CARO.match(come)) != meno
        elif d := _PER_COL.match(resto):
            quale = _quella(testa, corpo, d["che"])
            indietro = bool(re.match(r"[^.;:!?\n]{0,30}\b(?:decrescente|al contrario|dal(?:la)? piu'? (?:recent|nuov|alt|grand|car))", resto[d.end():]))
    elif m := _POI.match(coda) or _E_COL.match(coda):
        quale = _quella(testa, corpo, m["che"])
        indietro = bool(re.match(r"[ ,]{0,2}(?:decrescente|al contrario|dal(?:la)? piu'? (?:recent|nuov|alt|grand|car))", coda[m.end():]))
    return (quale, indietro) if quale is not None and quale != prima else None


def _tabella(testo, a: dict | None = None) -> tuple[str, list[str], list[list]] | None:
    """(il foglio, i nomi delle colonne, le righe): quello detto, o quello dove sta la colonna."""
    tutte = {n: rr for n, rr in conti_a_programma.tabelle(testo).items() if len(rr) > 2}
    if a and a.get("foglio"):
        tutte = {n: rr for n, rr in tutte.items() if liscio(n).strip() == liscio(str(a["foglio"])).strip()}
    if a and a.get("colonna"):
        tutte = {n: rr for n, rr in tutte.items() if any(liscio(str(k)).strip() == liscio(str(a["colonna"])).strip() for k in rr[0])}
    if len(tutte) != 1:
        return None
    nome, righe = next(iter(tutte.items()))
    testa = [str(k) for k in righe[0]]
    return nome, testa, [[r.get(k) for k in righe[0]] for r in righe]


def prima_di(a: dict, chiesto, testo) -> list[dict]:
    """L'AI sta per mettere in ordine un foglio per la prima delle due colonne: quello che va fatto subito prima."""
    if a.get("che") != "ordina" or not a.get("colonna") or not (t := _tabella(testo, a)):
        return []
    nome, testa, corpo = t
    prima = next(i for i, k in enumerate(testa) if liscio(k).strip() == liscio(str(a["colonna"])).strip())
    for o in ordine_chiesto.voluti(chiesto):
        if ordine_chiesto._colonna(testa, corpo, o) == prima and (s := seconda(chiesto, o, testa, corpo, prima)):
            return [{"foglio": nome, "che": "ordina", "colonna": testa[s[0]], **({"al_contrario": True} if s[1] else {})}]
    return []


def nota(stato: dict, chiesto, testi: dict, scrivi=True) -> tuple[str, list]:
    """(che cosa dire all'AI, la chiamata pronta). Solo se vuole il suo foglio in ordine, li' dov'e', e di fogli letti ce n'e' uno."""
    piano = liscio(str(chiesto or "")[:4000]).replace("’", "'")
    if not stato.get("sul_pc") or stato.get("ordine_doppio") or not scrivi or not _LI_DOV_E.search(piano) or _UN_ALTRO.search(piano):
        return "", []
    fogli = {d: t for d, t in {**(stato.get("documenti_letti") or {}), **testi}.items() if str(d).lower().endswith(".xlsx")}
    if len(fogli) != 1 or not (ordini := ordine_chiesto.voluti(chiesto)) or len(ordini) > 2:
        return "", []
    doc, testo = next(iter(fogli.items()))
    for nome, righe in conti_a_programma.tabelle(testo).items():
        if len(righe) < 3:
            continue
        testa, corpo = [str(k) for k in righe[0]], [[r.get(k) for k in righe[0]] for r in righe]
        o = ordini[0]
        if not o["che"] or (i := ordine_chiesto._colonna(testa, corpo, o)) is None or _quella(testa, corpo, o["che"]) != i:
            continue
        s = seconda(chiesto, o, testa, corpo, i)
        stato["ordine_doppio"] = True
        chiama = ("pc_foglio", {"file": doc, "foglio": nome, "che": "ordina", "colonna": testa[i], **({"al_contrario": True} if o["indietro"] else {})})
        verso = " (dal piu' grande o dal piu' recente)" if s and s[1] else ""
        anche = f", e a parita' di «{testa[s[0]]}»{verso}: il secondo ordine lo aggiunge l'app da sola" if s else ""
        return f"\n\nL'utente vuole il foglio «{nome}» in ordine di «{testa[i]}»{anche}. Si fa in una chiamata sola, e le righe restano intere: non serve rifare il file ne' chiedere il permesso.", [chiama]
    return "", []
