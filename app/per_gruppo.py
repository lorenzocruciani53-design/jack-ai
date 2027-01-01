"""«Per ogni tavolo quanti adulti e quanti bambini, solo chi ha detto di sì»: il conto lo fa il programma (1/1/2027).

Provando Jack con un'AI vera: il foglio degli invitati letto bene, e al tavolo 1 quattro bambini invece di tre, sommati a mente. Sotto al foglio appena letto adesso c'e' gia' la somma gruppo per gruppo:
- il gruppo e' la colonna detta dopo «per ogni» (Tavolo, Turno, Classe…); si sommano le colonne di numeri nominate nella richiesta;
- «solo chi ha detto di sì / chi viene / chi ha confermato»: valgono le righe col si' nell'unica colonna fatta di si' e no; chi non ha risposto e chi ha detto no si dicono a parte;
- «noi nel foglio non ci siamo: siamo due adulti e due bambini, al tavolo 1»: una riga in piu', presa dalle parole dell'utente.
Una colonna coi numeri scritti a parole, un filtro che non si capisce («solo a dicembre», «quante ne ha fatte Ugo», «tranne…»), eta' e prezzi che non si sommano, ore scritte 3.30, due tabelle che vanno bene: niente. Chi riceve questi conti non li rifa':
se contano una riga di troppo, la risposta e' sbagliata. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .colonna_si_no import _NO, _SI, _tabelle
from .quale_riga import liscio
from .somme_scritte import _COLONNA_NO, _QUANTI_SONO, _UN_PREZZO, _bello, _numero, _radice

_PER = re.compile(r"\b(?:per|in|a|di|ad|for|je|pro|pour|por|para)?\s?(?:ogni|ciascun\w*|ognun\w|tutti i|tutte le|singol[oai]|each|every|jede[nsmr]?|chaque|cada)\s([^\W\d_]{3,20})\b|\b(?:divis\w|divid\w*|raggrupp\w*|suddivis\w)\s(?:\w+\s){0,2}?per\s([^\W\d_]{3,20})\b")
_CONTA = re.compile(r"\b(?:quant[oaie]|quanti|somm\w+|total\w+|cont\w{1,4}|in tutto|how many|how much|count|sum|wie ?viel\w*|combien|cuant\w+|quantos)\b")
_SOLO_SI = re.compile(r"\b(?:solo|soltanto|solamente|only|nur|seulement|solo a)\b[^.;\n]{0,30}\b(?:chi|quell[iea]|le persone|gli invitati|le famiglie|those|who|die|ceux|los que|quien\w*)\b[^.;\n]{0,40}\b(?:(?:detto|risposto|scritto)(?: di| che)? si|conferm\w*|vien\w|vengono|viene|partecip\w+|ader\w+|said yes|confirmed|coming|zugesagt|dit oui|dicho que si)\b")
_TUTTI_SI = re.compile(r"\b(?:tutti gli invitati|anche chi (?:non|ha detto no)|compres\w chi)\b")
_PAROLE = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10}
_QUANTO = r"(\d{1,3}|un[oa]?|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)"
# chiede di contarne solo una parte, o non una somma: quali righe, qui non si sa
_UNA_PARTE = re.compile(r"\b(?:tranne|eccett\w+|esclu\w+|sopra|sotto|oltre|almeno|piu di|meno di|maggior\w|minor\w|solo|soltanto|solamente|fino al?|dal \d|dal? (?:lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|non (?:contare|contarl\w|considerare|sommare)|togli\w*|leva(?:re|mi|ci)?|in media|media|medi[oe]|average|massim\w|minim\w|except|only|over|under|without|at least)\b")
_RIGA_DI_TOTALE = re.compile(r"(?:sub-?\s?total\w*|total\w*|tot\.?|somma|in tutto)(?:\s|$|:)")
_VUOTE = frozenset(("", "(vuota)", "-", "—", "?", "nan", "none"))


def _vuota(c) -> bool:
    return liscio(str(c if c is not None else "")).strip() in _VUOTE


def _si_no(righe: list[list[str]], k: int) -> bool:
    dette = [liscio(r[k]).strip(" .!") for r in righe if k < len(r) and not _vuota(r[k])]
    return len(dette) >= 2 and all(d in _SI or d in _NO or d in ("si'", "no grazie") for d in dette) and any(d in _SI or d == "si'" for d in dette)


def _dal_messaggio(piano: str, gruppo: str, colonne: list[str], valori: set[str]) -> tuple[str, list[float]] | None:
    """«siamo due adulti e due bambini, al tavolo 1»: (il gruppo, i numeri nell'ordine delle colonne)."""
    for frase in re.split(r"[.;!?\n]+", piano):
        if not re.search(r"\b(?:siamo|noi|io|aggiung\w*|metti(?:ci)? anche|piu)\b", frase):
            continue
        if re.search(r"\b(?:gia|in tutto|ha detto|ha scritto|hanno detto|segnat\w|compres\w)\b", frase):   # «siamo gia' nel foglio», «siamo 20 in tutto»: non sono altri
            continue
        dove = re.search(rf"\b{re.escape(_radice(gruppo))}\w{{0,3}}\s(?:numero\s|n\.?\s)?(\w{{1,12}})\b", frase)
        if not dove or dove[1] not in valori or len(re.findall(rf"\b{re.escape(_radice(gruppo))}\w{{0,3}}\s(?:numero\s|n\.?\s)?(?:{'|'.join(map(re.escape, valori))})\b", frase)) > 1:
            continue
        quanti = []
        for c in colonne:
            m = re.search(rf"\b{_QUANTO}\s{re.escape(_radice(c))}\w{{0,3}}\b", frase)
            quanti.append(float(_PAROLE.get(m[1], 0) or m[1]) if m else 0.0)
        if any(quanti):
            return dove[1], quanti
    return None


def _ne_nomina_uno(chiesto: str, piano: str, righe: list[list[str]], salta: set[int]) -> bool:
    """«Quante ore ha fatto Ugo», «a dicembre»: una casella della tabella e' nella richiesta, e forse ne vuole solo quelle."""
    for r in righe:
        for k, c in enumerate(r):
            if k in salta or _vuota(c) or len(c) > 60 or _numero(c) is not None:
                continue
            tutta = " ".join(liscio(c).split())
            if len(tutta) >= 3 and len(tutta.split()) <= 3 and tutta not in _SI and tutta not in _NO and re.search(rf"(?<!\w){re.escape(tutta)}(?!\w)", piano):
                return True
            if len(c.split()) <= 3 and any(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", chiesto) for p in re.findall(r"[A-ZÀ-Ý][^\W\d_]{2,}", c)):
                return True
    return False


def _coi_minuti(colonna: list[str], titolo: str) -> bool:
    """«3.30», «4,45» sotto a «Ore»: ore e minuti, o tre ore e tre decimi? Non si sa."""
    code = [m[1] for c in colonna if (m := re.search(r"\d[.,](\d\d)\b", str(c)))]
    return bool(code) and bool(re.search(r"\b(?:or[ae]|h|tempo|durata|hours?|time)\b", titolo)) and all(int(c) < 60 and c not in ("25", "50") for c in code)


def conto(chiesto, testo: str) -> dict:
    """I conti gruppo per gruppo. {} = non li ha chiesti, o non si capisce."""
    piano = " ".join(liscio(str(chiesto or "")[:6000]).split(" "))
    dette = [a or b for a, b in _PER.findall(piano)]
    if not dette or not _CONTA.search(piano):
        return {}
    buone = []
    for t in _tabelle(testo or ""):
        testa = [" ".join(liscio(c).strip(" ?:.").split()) for c in t[0]] if t else []
        righe = [r for r in t[1:] if not any(_RIGA_DI_TOTALE.match(liscio(c).strip(" *")) for c in r)]
        gruppi = [k for k, c in enumerate(testa) if c and len(c.split()) <= 2 and any(_radice(d) == _radice(c.split()[0]) for d in dette)]
        if len(gruppi) != 1 or len(righe) < 3:
            continue
        g = gruppi[0]
        numeri = [k for k, c in enumerate(testa) if k != g and c and sum(k < len(r) and _numero(r[k]) is not None for r in righe) >= 2 and all(k >= len(r) or _vuota(r[k]) or _numero(r[k]) is not None for r in righe)]
        numeri = [k for k in numeri if not _COLONNA_NO.search(testa[k]) and not (_UN_PREZZO.search(testa[k]) and any(_QUANTI_SONO.search(c) for i, c in enumerate(testa) if i != g)) and not _coi_minuti([r[k] for r in righe if k < len(r)], testa[k]) and re.search(rf"\b{re.escape(_radice(testa[k].split()[0]))}\w{{0,3}}\b", piano)]
        numeri = [k for k in numeri if len(numeri) == 1 or not _UN_PREZZO.search(testa[k])]   # bottiglie e prezzo: il prezzo non si somma
        if numeri and len({r[g] for r in righe if g < len(r) and not _vuota(r[g])}) >= 2:
            buone.append((t, testa, righe, g, numeri))
    if len(buone) != 1:
        return {}
    t, testa, righe, g, numeri = buone[0]
    filtri = [k for k in range(len(testa)) if k != g and k not in numeri and _si_no(righe, k)]
    solo = bool(_SOLO_SI.search(piano))
    if solo and len(filtri) != 1 or not solo and filtri and not _TUTTI_SI.search(piano):   # c'e' un si' o no e non ha detto come contarlo: non si tira a indovinare
        return {}
    if _UNA_PARTE.search(_SOLO_SI.sub(" ", piano)) or _ne_nomina_uno(str(chiesto or "")[:6000], piano, righe, {g, *numeri, *filtri}):
        return {}
    if any(g >= len(r) or _vuota(r[g]) for r in righe) and (g == 0 or sum(g >= len(r) or _vuota(r[g]) for r in righe) * 4 > len(righe)):   # caselle unite: il nome del gruppo sta solo nella prima riga
        return {}
    f = filtri[0] if solo else None
    come = {}   # «Scuola» e «scuola» sono lo stesso cantiere
    nome = lambda r: str(next((c for k, c in enumerate(r) if k != g and k not in numeri and k != f and not _vuota(c)), r[0]))[:50]  # noqa: E731
    dentro, vuote, no, senza = {}, [], [], []
    for r in righe:
        if f is not None:
            v = liscio(r[f]).strip(" .!") if f < len(r) else ""
            if _vuota(v):
                vuote.append(nome(r))
                continue
            if v not in _SI and v != "si'":
                no.append(nome(r))
                continue
        if g >= len(r) or _vuota(r[g]):
            senza.append(nome(r))
            continue
        dentro.setdefault(come.setdefault(" ".join(liscio(r[g]).split()), str(r[g]).strip()), []).append((nome(r), [(_numero(r[k]) or 0.0) if k < len(r) else 0.0 for k in numeri]))
    if not dentro or len(dentro) > 60:
        return {}
    suo = _dal_messaggio(piano, testa[g].split()[0], [testa[k].split()[0] for k in numeri], {liscio(x) for x in dentro})
    if suo:
        next(v for x, v in dentro.items() if liscio(x) == suo[0]).append(("detti dall'utente nel messaggio", suo[1]))
    return {"gruppo": t[0][g].strip(), "colonne": [t[0][k].strip() for k in numeri], "dentro": dentro, "vuote": vuote, "no": no, "senza": senza, "filtro": t[0][f].strip() if f is not None else "", "righe": len(righe)}


def nota(stato: dict, chiesto, documenti: dict[str, str]) -> str:
    """Da aggiungere sotto al foglio appena letto. Una volta per documento."""
    fuori = ""
    for doc, testo in documenti.items():
        if doc in stato.setdefault("per_gruppo", []) or not (c := conto(chiesto, testo)):
            continue
        stato["per_gruppo"].append(doc)
        fila = lambda q: ", ".join(f"{n} {_bello(x)}" for n, x in zip(c["colonne"], q))  # noqa: E731
        somma = lambda voci: [sum(v[i] for _n, v in voci) for i in range(len(c["colonne"]))]  # noqa: E731
        chiave = lambda x: (0, int(x[0]), "") if x[0].isdigit() else (1, 0, x[0])  # noqa: E731
        tutti = somma([v for voci in c["dentro"].values() for v in voci])
        fuori += (f"\n\nCONTI GIA' FATTI da Jack, {c['gruppo']} per {c['gruppo']}" + (f", solo le righe con «{c['filtro']}» = sì" if c["filtro"] else "") + ": sono esatti, usa questi senza rifarli a mente.\n"
                  + "\n".join(f"- {c['gruppo']} {g}: {fila(somma(voci))} ({'; '.join(f'{n}: {fila(q)}' for n, q in voci[:25])})" for g, voci in sorted(c["dentro"].items(), key=chiave))
                  + f"\n- In tutto: {fila(tutti)}" + (f", cioè {_bello(sum(tutti))} sommando le colonne" if len(tutti) > 1 else "") + (". Quelli detti dall'utente nel messaggio ci sono gia' dentro: non aggiungerli un'altra volta" if any(n == "detti dall'utente nel messaggio" for voci in c["dentro"].values() for n, _q in voci) else "") + "."
                  + (f"\nLa casella «{c['filtro']}» è vuota, non hanno ancora risposto: {', '.join(c['vuote'][:30])}. Non sono nei conti." if c["vuote"] else "") + (f"\nHanno detto no: {', '.join(c['no'][:30])}. Non sono nei conti." if c["no"] else "")
                  + (f"\nSenza «{c['gruppo']}», fuori dai conti: {', '.join(c['senza'][:30])}." if c["senza"] else "")
                  + "\nI dubbi e le cose da sapere si dicono nella risposta: nel documento vanno solo i dati.")
    return fuori
