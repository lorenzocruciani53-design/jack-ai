"""«13,99 + 16,99 + 35,00 + 2,99 + 4,99… in un anno te ne vanno via circa 883,44 €», e fanno 887,52 (1/1/2027).

Provando Jack con un'AI vera: l'elenco di che cosa si paga ogni mese era giusto, il totale dell'anno fatto a mente. Qui si rifa' con le righe che stanno nella risposta stessa, e si cambia solo la cifra del totale.
Solo i totali al mese e all'anno, solo se ci vanno vicino (chi e' lontano parla di un'altra cosa), e solo se di ogni riga si capisce quanto costa e ogni quanto. Con sconti, prove, «circa» fra le righe, «solo questi tre», un prezzo che cambiera'
(«da gennaio passa a 13,99», «ad agosto e' chiusa»), una cosa in piu' («con il canone della tv»), o se quella cifra sta scritta in quello che ha letto, la risposta resta com'e'. Solo regole, sta sul server."""
from __future__ import annotations

import re

from . import conti_giusti
from .quale_riga import liscio

_CIFRA = r"(?:\d{1,3}(?:\.\d{3}){1,3}(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?)"
_SOLDI = re.compile(rf"(?<![\w.,/-])(?:€\s?(?P<a>{_CIFRA})(?![\d]|[.,]\d)|(?P<b>{_CIFRA})\s?(?:€|euro\b|eur\b))", re.I)
_VOCE = re.compile(r"\s{0,8}(?:[-•*–]|\d{1,2}[.)])\s{1,4}(?=\S)")
_RIGA_TOTALE = re.compile(r"(?:total|in tutto|tutto insieme|somma|insieme)")
_AL_MESE = re.compile(r"\b(?:al mese|ogni mese|tutti i mesi|mensil\w{1,4}|a month|per month|monthly|every month)\b|/ ?(?:mese|month|mo)\b")
_ALL_ANNO = re.compile(r"\b(?:all'anno|l'anno|in un anno|ogni anno|per un anno|annu\w{1,4}|in (?:12|dodici) mesi|a year|per year|yearly|in a year)\b|/ ?(?:anno|year)\b")
# con queste in una riga non si sa quanto si paga ogni mese, o se si paga ancora
_RIGA_NO = re.compile(r"\b(?:circa|quasi|forse|gratis|gratuit\w|prova|promo\w*|scont\w*|primo mese|primi|poi|fino a|dal|da (?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)|disdett\w|cancellat\w|sospes\w|rimbors\w*|scadut\w|finit\w|una volta|una tantum|"
                      r"bimestr\w*|trimestr\w*|semestr\w*|settiman\w*|al giorno|a testa|ciascun\w|ognun\w|ogni (?:due|tre|quattro|sei|\d{1,2})|a rate|rat[ae]|about|free|trial|weekly|quarterly|each|facoltativ\w|opzional\w|meno|invece)\b|(?<![^\W\d_])[x×]\s?\d|\d\s?[x×](?![^\W\d_])|~|\+")   # «2 x 35», e non «Netflix 12,99»
# con queste nella frase del totale si parla d'altro che della somma di quelle righe
_FRASE_NO = re.compile(r"\b(?:risparm\w+|risparmier\w*|scont\w+|togli\w*|togliendo|tolt\w|disdic\w+|disdett\w|cancell\w+|senza|tranne|eccetto|esclus\w|solo|soltanto|primi|prime|altr[ie]|oltre|iva|spedizion\w*|commission\w*|differenz\w*|in meno|in piu|compres\w|inclus\w|aggiung\w+|insieme a\w*|"
                       r"hai speso|hai pagato|avete speso|sono andat\w|spendevi|pagavi|prima|scors\w|passat\w|finora|era|erano|gratis|prova|(?:10|11|undici|dieci) mesi|quest[ie] (?:due|tre|quattro|cinque)|ognun\w|ciascun\w|a testa|media|al giorno|settiman\w*|saves?|saving|without|only|except|plus|extra|budget|massimo|limite|stipendi\w*|guadagn\w*|entrat\w)\b")
_MESE = r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)"
# un prezzo che cambia, un mese che non si paga, una cosa divisa: il totale non e' piu' la somma per dodici. Vale anche se sta nella frase prima
_CAMBIA = re.compile(rf"\b(?:se|if|quando|pass(?:a|ano|i|era|ando|ate|erai|eranno) a[il]?|aument\w*|rincar\w*|costera\w*|costeranno|diminui\w*|abbass\w*|(?:sale|salgono|salira|scende|scendono|scendera|cala|calera) a|da {_MESE}|dal (?:\d|prossimo|mese)|(?:a|ad|in|per) {_MESE}|chiu[ds]\w*|non (?:si|lo|la|li|le) pag\w*|paus\w*|divid\w*|divis\w|meta|"
                     r"(?:piano|abbonamento|versione|formula|tariffa|pagamento|pagando\w*|opzione) annual\w*|tutto insieme|in un'unica|anno (?:prossimo|nuovo)|prossimo anno|metti in conto|from (?:january|february|march|april|may|june|july|august|september|october|november|december)|starting|goes (?:up|down)|switch\w*|yearly plan|annual plan)\b")
_CAMBIERA = re.compile(rf"\b(?:pass(?:a|ano|era|eranno) a[il]? (?:\d|€)|aumenta(?:no)?\b|aumentera\w*|rincar\w+|costera\w*|costeranno|chius[ao] (?:ad|a|in|per) |chiude a|non (?:si|lo|la) pag\w*|(?:contat\w|contando|considera\w*|calcolat\w|tenut\w conto)\b[^.!?\n]{{0,60}}\b(?:da|ad|a|in) {_MESE})")
# «con il canone della tv arrivi a…»: c'e' dentro anche un'altra cosa
_CON = re.compile(r"\bcon (?:l'|(?:il|lo|la|i|gli|le|un|una|uno|quell[aeio]|anche) )(?!prezz|cost|tariff|cifr|stess|voc[ie]\b|import)|\b(?:with|including) (?:the|a|your) (?!price|cost|same)")
_ALTRA_CIFRA = re.compile(r"(?<![\w.,/-])\d{1,6}[.,]\d{2}(?![\w]|[.,/]\d)")
_SE_NON_TOGLI = re.compile(r"\b(?:se |anche |e )?(?:non|senza) (?:ne |li |le )?(?:togli\w*|disdic\w*|disdire|cancell\w*|tolg\w*|cambi\w*|tocc\w*)(?: (?:nessun\w|niente|nulla|altro))?|\b(?:if you (?:don't|do not) (?:cancel|change) (?:any|anything))")
_CIRCA = re.compile(r"\b(?:circa|quasi|piu o meno|intorno a\w*|sui|poco (?:piu|meno) di|all'incirca|about|around|roughly|almost|over|oltre)\b|~|≈")
MASSIMO = 40_000


def _piana(t: str) -> str:
    return " ".join(liscio(re.sub(r"[*_`]", "", t)).replace("’", "'").split())


def _quanto(m: re.Match) -> float | None:
    try:
        return conti_giusti.numero(m["a"] or m["b"])
    except ValueError:
        return None


def _ogni_quanto(piana: str) -> str:
    mese, anno = bool(_AL_MESE.search(piana)), bool(_ALL_ANNO.search(piana))
    return "" if mese == anno else "mese" if mese else "anno"


def _voce(testo: str) -> tuple[float, str] | None:
    """(quanto, ogni quanto) di una riga. None = non si capisce."""
    cifre, piana = list(_SOLDI.finditer(testo)), _piana(testo)
    if len(cifre) != 1 or (n := _quanto(cifre[0])) is None or n <= 0 or _RIGA_NO.search(piana) or bool(_AL_MESE.search(piana)) and bool(_ALL_ANNO.search(piana)):
        return None
    return n, _ogni_quanto(piana)


def _tabella(righe: list[str]) -> list[tuple[float, str]] | None:
    """Le voci di una tabella, se la colonna dei soldi e' una sola."""
    celle = [[c.strip() for c in r.strip().strip("|").split("|")] for r in righe]
    celle = [r for r in celle if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
    if len(celle) < 3 or len({len(r) for r in celle}) != 1:
        return None
    testa, corpo = celle[0], celle[1:]
    if _RIGA_TOTALE.match(_piana(corpo[-1][0])):
        corpo = corpo[:-1]
    colonne = [i for i in range(len(testa)) if any(_SOLDI.search(r[i]) for r in corpo) or _SOLDI.search(testa[i])]
    if len(colonne) != 1:
        return None
    voci = [_voce(f"{r[colonne[0]]}") if not _RIGA_NO.search(_piana(" ".join(r))) else None for r in corpo]
    come = _ogni_quanto(_piana(testa[colonne[0]]))
    return [(v[0], v[1] or come) for v in voci if v] if all(voci) else None


def _elenchi(righe: list[str]) -> list[tuple[int, int, list[tuple[float, str]] | None, list[int]]]:
    """(prima riga, riga dopo l'ultima, le voci, le righe del totale messe fra le voci)."""
    fuori, i = [], 0
    while i < len(righe):
        da, suoi, totali = i, [], []
        if righe[i].count("|") >= 2:
            while i < len(righe) and righe[i].count("|") >= 2:
                i += 1
            fuori.append((da, i, _tabella(righe[da:i]), []))
            continue
        while i < len(righe) and (_VOCE.match(righe[i]) or suoi and not righe[i].strip() and i + 1 < len(righe) and _VOCE.match(righe[i + 1])):
            if m := _VOCE.match(righe[i]):
                testo = righe[i][m.end():]
                if suoi and _RIGA_TOTALE.match(_piana(testo)):
                    totali.append(i)
                else:
                    suoi.append(_voce(testo))
            i += 1
        if suoi or totali:
            fuori.append((da, i, suoi if all(suoi) else None, totali))
        i = max(i, da + 1)
    return fuori


def _cifre_del_totale(riga: str) -> list[tuple[re.Match, str]]:
    """[(la cifra, «mese» o «anno»)] di una riga che dice quanto fa in tutto: «73,96 € al mese, cioe' 887,52 € in un anno»."""
    fuori = []
    for frase in re.finditer(r"[^.!?]{1,400}(?:[.!?](?=\d)[^.!?]{0,400}){0,8}", riga):
        piana = _SE_NON_TOGLI.sub(" ", _piana(frase[0]))
        cifre = list(_SOLDI.finditer(riga, frase.start(), frase.end()))
        if not 1 <= len(cifre) <= 2 or _FRASE_NO.search(piana) or _CAMBIA.search(piana) or _CON.search(piana):
            continue
        sue = []
        for k, m in enumerate(cifre):
            dopo = _piana(riga[m.end():cifre[k + 1].start() if k + 1 < len(cifre) else frase.end()])
            davanti = _piana(riga[cifre[k - 1].end() if k else frase.start():m.start()])
            subito = re.match(r"\W{0,3}(?:in tutto |totali |circa )?(?:al |ogni |tutti i |in un |all'|l'|mensil|annu|/|a |per )", dopo)
            quando = _ogni_quanto(dopo[:24]) if subito else ""
            quando = quando or _ogni_quanto(davanti) or (_ogni_quanto(dopo) if len(cifre) == 1 else "")
            if quando:
                sue.append((m, quando))
        # una cifra al mese e una all'anno, e nient'altro: un altro importo nella frase («Spotify costa 99 €») e' un altro conto
        if len(sue) == len(cifre) == len({q for _m, q in sue}) and not any(all(not m.start() <= x.start() < m.end() for m in cifre) for x in _ALTRA_CIFRA.finditer(riga, frase.start(), frase.end())):
            fuori += sue
    return fuori


def _va_bene(detto: float, scritto: str, giusto: float, circa: bool) -> bool:
    if abs(detto - giusto) < 0.006:
        return True
    tondo = "," not in scritto and not re.search(r"\.\d{1,2}$", scritto)
    return tondo and (abs(detto - giusto) <= 1 or circa and abs(detto - giusto) <= max(5, giusto * 0.03) or detto % 10 == 0 and abs(detto - giusto) <= max(5, giusto * 0.015))


def _sbagliati(risposta, chiesto="") -> list[tuple[int, int, int, str, str]]:
    """[(la riga, da dove, a dove, la cifra scritta, quella giusta)]."""
    if not isinstance(risposta, str) or len(risposta) > MASSIMO or "€" not in risposta and "euro" not in risposta.lower():
        return []
    righe = re.sub(r"(?s)```.*?```", lambda m: re.sub(r"[^\n]", " ", m[0]), risposta).split("\n")   # le posizioni restano quelle
    elenchi, fuori = _elenchi(righe), []
    nel_detto = _ogni_quanto(_piana(str(chiesto or "")[:6000]))
    for n, (da, a, voci, totali) in enumerate(elenchi):
        if not voci or len(voci) < 2:
            continue
        sopra = next((k for k in range(da - 1, max(-1, da - 3), -1) if righe[k].strip()), None)
        sopra = sopra if sopra is not None and not any(x <= sopra < y for x, y, _v, _t in elenchi) and not righe[sopra].lstrip().startswith("#") else None
        come = (_ogni_quanto(_piana(righe[sopra])) if sopra is not None else "") or next((c for _q, c in voci if c), "") * (len({c for _q, c in voci if c}) == 1)
        voci = [(q, c or come or nel_detto) for q, c in voci]
        if any(not c for _q, c in voci):
            continue
        al_mese, all_anno = sum(q for q, c in voci if c == "mese"), sum(q for q, c in voci if c == "anno")
        if not al_mese:
            continue
        giusti = {"mese": None if all_anno else round(al_mese, 2), "anno": round(al_mese * 12 + all_anno, 2)}
        fine = elenchi[n + 1][0] if n + 1 < len(elenchi) else len(righe)
        sotto = []
        for k in range(a, fine):
            if righe[k].lstrip().startswith("#") or len(sotto) == 2:
                break
            if righe[k].strip():
                sotto.append(k)
        detti, prima = [], _piana(righe[sopra]) if sopra is not None else ""
        for k in [*([sopra] if sopra is not None else []), *totali, *sotto]:
            trovate = _cifre_del_totale(righe[k])
            prima += " . " + _piana(righe[k] if k != sopra else "")
            if _CAMBIA.search(_SE_NON_TOGLI.sub(" ", prima)):   # «Da gennaio Netflix passa a 13,99. In un anno spenderai 719,76 €»
                break
            detti += [(m, quando, k) for m, quando in trovate]
        if _CAMBIERA.search(_piana(" . ".join(righe[a:min(fine, a + 30)]))):   # lo spiega dopo il totale
            continue
        mensili = [v for m, quando, _k in detti if quando == "mese" and (v := _quanto(m))]
        for m, quando, k in detti:
            riga = righe[k]
            detto, scritto, giusto = _quanto(m), m["a"] or m["b"], giusti[quando]
            if giusto is None or detto is None or abs(detto - giusto) > max(1.5, giusto * 0.05) or any(abs(detto - q) < 0.006 for q, _c in voci) or _va_bene(detto, scritto, giusto, bool(_CIRCA.search(_piana(riga[max(0, m.start() - 24):m.start()])))):
                continue
            if quando == "anno" and any(abs(v * 12 - detto) < 0.006 and _va_bene(v, str(int(v)) if v == int(v) else f"{v:.2f}".replace(".", ","), giusti["mese"] or v, True) for v in mensili):
                continue   # «74 € al mese, 888 € l'anno»: ha arrotondato prima
            nuovo = f"{giusto:.2f}" if re.search(r"\.\d{1,2}$", scritto) else conti_giusti._scritto(giusto, "1.000,00" if re.search(r"\.\d{3}", scritto) else "0,00")   # «€297.76» resta col punto
            da, a = m.span("a" if m["a"] else "b")
            if (k, da, a, scritto, nuovo) not in fuori:
                fuori.append((k, da, a, scritto, nuovo))
    coppie = {(s, g) for _k, _da, _a, s, g in fuori}
    return fuori if len({s for s, _g in coppie}) == len(coppie) else []


def sbagliati(risposta, chiesto="") -> list[tuple[str, str]]:
    """[(la cifra scritta, quella giusta)]."""
    return list(dict.fromkeys((s, g) for _k, _da, _a, s, g in _sbagliati(risposta, chiesto)))


def corretta(stato: dict, risposta):
    """La risposta col totale giusto. Uguale a prima se torna, se non si capisce, o se quella cifra l'ha letta da qualche parte."""
    from . import estranei, somme   # solo qui
    chiesto = estranei.intera(stato)
    if not (no := _sbagliati(risposta, chiesto)):
        return risposta
    letti = [str(chiesto or ""), *(str(t) for t in stato.get("letti_pc") or []), *(str(t) for t in (stato.get("documenti_letti") or {}).values())]
    no = [x for x in no if not somme._c_era(x[3], letti)]
    righe, dove = risposta.split("\n"), {(k, da, a): g for k, da, a, _s, g in no}
    for scritto, giusto in {(s, g) for _k, _da, _a, s, g in no if re.search(r"[.,]\d{2}$", s)}:   # ridetto piu' avanti, coi centesimi e con l'euro: e' lo stesso totale. «725 foto» no
        for k, r in enumerate(righe):
            if not _VOCE.match(r) or _RIGA_TOTALE.match(_piana(r[_VOCE.match(r).end():])):
                dove |= {(k, *m.span("a" if m["a"] else "b")): giusto for m in _SOLDI.finditer(r) if (m["a"] or m["b"]) == scritto}
    for (k, da, a), giusto in sorted(dove.items(), reverse=True):
        righe[k] = righe[k][:da] + giusto + righe[k][a:]
    return "\n".join(righe)
