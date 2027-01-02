"""Quattro scontrini, tre bollette, le fatture del mese: il totale di ognuno lo trova l'app, e li somma (26/12/2026).

Un documento per volta l'AI ne perdeva uno, prendeva «Contanti 20,00» al posto del totale, o sommava a mente. Le tabelle le sommano gia' somme.py e medie.py; qui ogni documento e' un conto solo.
- totale_di(): il totale di quel documento, None se non e' chiaro (e si dice);
- insieme():   la nota sotto ai documenti letti: ognuno col suo giorno, mese per mese, e in tutto; se due sembrano la stessa carta, si dice.

Solo regole, in sei lingue. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import re

from . import conti_giusti, numeri_in_ordine, somme

_I = re.IGNORECASE
_UN_CONTO = re.compile(r"\b(?:scontrin\w*|ricevut\w*|fattur\w*|bollett\w*|parcell\w*|notul\w*|not[ae] spes[ae]|pedagg\w*|multe?\b|bigliett\w*|quietanz\w*|receipts?|invoices?|bills?|tickets?|rechnung\w*|quittung\w*|kassenbon\w*|beleg\w*|"
                       r"factur\w*|reçus?|recib\w*|tique\w*|fatur\w*|tal(?:ão|ões))", _I)
_FORTE = re.compile(r"\b(?:da pagare|da versare|dovuto|a saldo|complessiv\w*|total[ei]? (?:document\w*|fattur\w*|bollett\w*|ricevut\w*|general\w*|ordine)|importo (?:total\w*|pagato)|total\w* (?:a|à|zu|due)\b|amount due|balance due|grand total|total amount|"
                    r"zu zahlen|endbetrag|gesamtbetrag|rechnungsbetrag|à payer|net à payer|montant total|a pagar|importe total|valor total)", _I)
_TOTALE = re.compile(r"\b(?:total[ei]?|tot\.?|gesamt\w*|summe)\b", _I)
_DEBOLE = re.compile(r"\b(?:importo|amount|betrag|montant|importe|valor|prezzo|price|preis|prix|precio|preço)\b", _I)
# «Totale IVA», «Totale imponibile», «Contanti 20,00»: non e' quanto si e' speso. «Totale IVA inclusa» si'.
_NO = re.compile(r"\bsub ?-?total|\bparzial|\bimponibil|\b(?:iva|i\.v\.a\.?|vat|mwst|ust|tva)\b(?!\W{0,3}(?:compr|incl|inkl|ttc))|\bscont|\brisparmi|\bpunti\b|\bpezzi\b|\barticol|\bcontant|\bresto\b|\bacconto\b|\bgi[aà] (?:pagat|versat)|\bnetto\b(?! a pagare)|"
                 r"\bdi cui\b|\bprecedent|\bscadut|\btax\b|\bdiscount|\bsaved?\b|\bcash\b|\bchange\b|\bitems?\b|\bdeposit\b|\bnetto\b|\brabatt|\bbar\b|\brückgeld|\bremise|\brendu\b|\besp[eè]ces|\bht\b|\bdescuento|\befectivo|\bcambio\b|\bdesconto|\btroco\b|\bore\b|\bkm\b|\bkg\b", _I)
_CON_L_IVA = re.compile(r"\bcon (?:l['’]\s?)?iva\b|\biva (?:compres|inclus)\w|\bivato\b", _I)
_CIFRA = re.compile(r"(?<![\d.,/:-])(?P<n>\d{1,3}(?:[.' ]\d{3}){1,3},\d{2}|\d{1,3}(?:[,' ]\d{3}){1,3}\.\d{2}|\d{1,7}[.,]\d{2}|\d{1,6}(?=\s{0,2}(?:€|euro\b|eur\b|\$|£|chf\b)))(?![\d/:%]|[.,]\d|\s?(?:%|kg|km|lt?\b|kwh|mc|m³))", _I)
_CON_DAVANTI = re.compile(r"(?:€|\beuro?\b|\$|£|\bchf\b)\s{0,3}(?P<n>\d{1,6})(?![\d.,/:%])", _I)
_VALUTE = (("€", re.compile(r"€|\beuro?\b", _I)), ("$", re.compile(r"\$|\busd\b", _I)), ("£", re.compile(r"£|\bgbp\b", _I)), ("CHF", re.compile(r"\bchf\b|\bfranken\b", _I)))
_TABELLE = (".xlsx", ".xls", ".csv", ".ods", ".tsv", ".xlsm")
_MESI = ("", "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
QUANTI = 40


def _cifre(riga: str) -> list[float]:
    try:
        return [float(conti_giusti.numero(re.sub(r"[ ']", "", m["n"]))) for m in _CIFRA.finditer(riga[:400])] or [float(m["n"]) for m in _CON_DAVANTI.finditer(riga[:400])]
    except (ValueError, ArithmeticError):
        return []


def totale_di(testo) -> float | None:
    """Quanto si e' pagato con quel documento. None = non c'e' scritto, o i totali sono piu' d'uno e non si sa quale."""
    righe = [" ".join(r.split()) for r in str(testo or "").splitlines()[:600] if r.strip()]
    for quale in (_FORTE, _TOTALE, _DEBOLE):
        trovati, con_iva = [], []
        for i, r in enumerate(righe):
            r = (ivato := bool(_CON_L_IVA.search(r))) and re.sub(r"(?i)\bcon (?:l['’]\s?)?iva\b", "", r) or r
            if not (m := quale.search(r)) or _NO.search(r[:m.start()]) and quale is not _FORTE or _NO.search(r[m.end():m.end() + 24]):
                continue
            cifre = _cifre(r[m.end():])
            if not cifre and i + 1 < len(righe) and not re.search(r"[^\W\d_]{4,}", re.sub(r"(?i)\beuro?\b", "", righe[i + 1])):   # la cifra e' andata a capo
                cifre = _cifre(righe[i + 1])
            trovati += cifre[-1:]
            con_iva += cifre[-1:] if ivato else []
        diversi = sorted({round(x, 2) for x in trovati if x > 0})
        if len(diversi) == 1:
            return diversi[0]
        if len(uno := {round(x, 2) for x in con_iva if x > 0}) == 1 and max(diversi) in uno:   # «Totale: 378,00», e sotto «Totale con l'IVA: 461,16»
            return max(diversi)
        if len(diversi) > 2 and abs(sum(diversi[:-1]) - diversi[-1]) < 0.02:   # «Totale energia», «Totale trasporto», «Totale»: l'ultimo li tiene tutti
            return diversi[-1]
        if diversi:
            return None
    return None


def _valuta(testo: str) -> str:
    dette = [v for v, come in _VALUTE if come.search(testo[:20_000])]
    return dette[0] if len(dette) == 1 else ""


def _soldi(x: float, valuta: str) -> str:
    detto = f"{x:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{detto} {valuta or '€'}"


def segna(stato: dict, chiesto, documenti: dict) -> None:
    """Un documento appena letto: {dove: tutte le sue parole}."""
    if not isinstance(chiesto, str) or not somme.vuole(chiesto):
        return
    letti = stato.setdefault("totali_letti", {})
    for dove, testo in (documenti or {}).items():
        nome = re.split(r"[\\/]", str(dove))[-1]
        if not nome or nome.lower().endswith(_TABELLE) or not isinstance(testo, str) or len(letti) >= QUANTI:
            continue
        if not (_UN_CONTO.search(chiesto) or _UN_CONTO.search(nome) or _UN_CONTO.search(testo[:3000])):
            continue
        quando = numeri_in_ordine.data_di(testo)[0]
        prima = next((" ".join(r.split())[:40] for r in testo.splitlines() if len(re.findall(r"[^\W\d_]", r)) >= 4), "")
        letti[str(dove)] = {"nome": nome[:80], "totale": totale_di(testo), "quando": quando, "chi": prima, "valuta": _valuta(testo)}


def insieme(stato: dict) -> str:
    """La nota coi totali di tutti quelli letti in questa richiesta. "" = meno di due, o e' la stessa di prima."""
    letti = stato.get("totali_letti") or {}
    chiari = {d: v for d, v in letti.items() if v["totale"] is not None}
    if len(chiari) < 2 or stato.get("totali_detti") == len(letti):
        return ""
    stato["totali_detti"] = len(letti)
    valute = {v["valuta"] for v in chiari.values() if v["valuta"]}
    ordinati = sorted(chiari.values(), key=lambda v: (v["quando"] is None, v["quando"] or 0, v["nome"].lower()))
    nota = "\n\nI TOTALI, trovati dall'app in ognuno:" + "".join(
        f"\n- «{v['nome']}»" + (f" ({v['chi']}" + (f", {v['quando']:%d/%m/%Y}" if v["quando"] else "") + ")" if v["chi"] or v["quando"] else "") + f": {_soldi(v['totale'], v['valuta'])}" for v in ordinati)
    if len(valute) > 1:
        nota += "\nSono in monete diverse: non sommarli insieme."
    else:
        moneta = next(iter(valute), "")
        mesi: dict[tuple[int, int], list[float]] = {}
        for v in ordinati:
            if v["quando"]:
                mesi.setdefault((v["quando"].year, v["quando"].month), []).append(v["totale"])
        if len(mesi) > 1:
            nota += "\nMese per mese: " + "; ".join(f"{_MESI[m]} {a} {_soldi(sum(x), moneta)} ({len(x)})" for (a, m), x in sorted(mesi.items())) + "."
        nota += f"\nIN TUTTO {_soldi(sum(v['totale'] for v in ordinati), moneta)} ({len(ordinati)} documenti)."
    visti: dict[tuple, str] = {}
    for v in ordinati:
        chiave = (v["totale"], v["quando"], v["chi"].lower())
        if v["quando"] and v["chi"] and chiave in visti:
            nota += f"\n«{visti[chiave]}» e «{v['nome']}» sembrano la stessa carta: se lo sono, contala una volta sola ({_soldi(v['totale'], v['valuta'])} in meno) e dillo."
        visti.setdefault(chiave, v["nome"])
    if poco := [v["nome"] for v in letti.values() if v["totale"] is None]:
        nota += "\nNon e' chiaro il totale di " + ", ".join(f"«{n}»" for n in poco[:8]) + ": guardalo tu qui sopra, e se manca dillo."
    nota += "\nSe ne ha chiesti solo alcuni (un mese, un negozio), somma solo quelli."
    stato["letti_pc"] = [*(stato.get("letti_pc") or [])[-60:], nota]   # sono numeri che ha davanti, non inventati
    return nota


# ---- sta per scrivere un totale che in quel documento non c'e'

_COLONNA_TOTALE = re.compile(r"\b(?:total[ei]?|import[oi]|spes[aeo]|costo|cost|euro?|prezzo|da pagare|a pagare|pagat[oa]|amount|betrag|summe|montant|importe|valor)\b|^\s*(?:€|\$|£)\s*$", _I)
# «La mia parte», «riportate al mese», «senza il canone», «la stima dell'anno»: numeri che nelle bollette non ci sono, e sono giusti (il quarto ricontrollo, 1/1/2027)
_LA_SUA_PARTE = re.compile(r"\b(?:la |solo la |della )?(?:mia|nostra|sua|tua|loro) parte\b|\bparte (?:mia|sua|tua|nostra)\b|\b(?:io|me|noi|lui|lei) e (?:mi[oa]|su[oa]|l[ao']|il|un[oa']?|[a-z]{3,12})\b[^.;:!?\n]{0,25}\b(?:pag\w+|divid\w+|facciamo|facendo|a met[aà]|uguale|ciascun\w|uno? per uno?)\b|\bdividiamo\b|\bdividere\b|\bcoinquilin\w+|\bun (?:terzo|quarto|quinto)\b|\bdue terzi\b|\bterz[io]\b|\b(?:facciamo|facendo|dividiamo|paghiamo|pagano) (?:uno? per uno?|uguale|insieme|in (?:due|tre|quattro|cinque|sei|\d))\b|"
                           r"\bin (?:due|tre|quattro|cinque|\d)\b(?!\s(?:fogl|colonn|file|pagin|part|rig|minut|second|giorn|copi))|\b(?:viviamo|abitiamo|siamo) in\b|\b(?:riportat|rapportat|calcolat|ripartit|spalmat|distribuit)\w+|\bbimestral\w*|\btrimestral\w*|\bstim[ae]\b|\bprevision\w*|\bfacendo finta\b|\bipoti\w+|\bsupponendo\b|\bper tutto l'anno\b|\bun anno intero\b|"
                           r"\b(?:senza|togliendo|togli|tolt[oaie]|tolgo|levando|leva|esclus[oaie]|escludendo|meno) (?:il |lo |la |l'|i |gli |le |quell\w |un |una )?(?:canone|rai\b|iva\b|tass[ae]|quot[ae]|arretrat\w|mor[ae]|spes[ae]|dispositiv\w|trasport\w|bollo|acconto|addizional\w|\d)|\bcanone\b|\bgi[aà] (?:dat[oaie]|pagat[oaie]|versat[oaie])\b|\bho (?:gi[aà] )?(?:dato|pagato|versato) \d|\bquello che (?:pago|devo|metto|spendo|tocca)\b|\bquanto (?:pago|devo|metto|tocca|mi tocca)\b|\btocca a\b|\bmoltiplicat\w+", _I)
_ALTRI_CONTI = re.compile(r"%|\bper cento\b|\bpercent|\b(?:a testa|a persona|per persona|a famiglia|per famiglia|a coppia|quot[ae]|parti uguali|ciascun[oa]|ognun[oa] (?:di noi|deve|dei|paga)|siamo (?:in )?(?:\d+|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)|"
                          # «quanto viene al mese», «il costo mensile» e' un altro conto; «le bollette mensili», «ogni mese pago le bollette» no
                          r"(?:cost\w{1,3}|medi[ao]|quant[oa]|spes[ae]|speso|spendo|import[oi]|rat[ae]|quot[ae]|viene|totale)\b[^.;:!?\n]{0,25}\b(?:al mese|mensil\w*|bimestral\w*|trimestral\w*|semestral\w*|annu\w*|all['’]\s?anno|(?:in|per) un anno|ogni (?:mese|anno|giorno|settimana)|al giorno|giornalier\w*|a settimana|settimanal\w*)|al (?:litro|chilo|metro|pezzo|kg|km)|centesimi|"
                          r"commission\w*|manci[ae]|differenz\w*|(?:quanto|che|cosa) (?:mi |ci |gli |le |ne )?(?:manca(?:no)?|resta(?:no)?|rimane)|(?:mi|ci|gli) (?:manca(?:no)?|resta(?:no)?|rimane)\b(?! (?:solo|soltanto|quest[aoei]|quell[aoei]|il|la|un[ao]?)\b)|resto (?:da|che)|manca(?:no)? (?:da|ancora)|resta(?:no)? da|avanz\w*|accont\w*|anticip\w*|caparr\w*|rat[ae]|interess[ei]|mora|penal[ei]|rimbors\w*|moltiplic\w*|raddoppi\w*|"
                          r"met[aà]|divi(?:d|s)\w*|scont(?:[oi]|a|at\w*|are|arl\w|istica)|aument\w*|arrotond\w*|iva\b(?!\s{1,3}(?:compres|inclus|gi[aà] compres))|imponibil\w*|nett[oi]|convert\w*|cambio|in (?:dollari|sterline|franchi)|per person|each owes|split|half|round\w*|discount\w*|vat|net)\b", _I)


def _un_numero(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"(?:€|\$|£|euro)? ?(\d{1,3}(?:[.' ]\d{3}){0,5}(?:,\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?) ?(?:€|\$|£|euro?|eur)?", " ".join(str(v)[:40].split()), _I)
    try:
        return float(conti_giusti.numero(re.sub(r"[ ']", "", m[1]))) if m else None
    except (ValueError, ArithmeticError):
        return None


def _righe_scritte(argomenti: dict) -> list[dict]:
    """Ogni riga che sta per scrivere, {colonna: valore}, da un foglio nuovo, da una tabella o da «pc_foglio»."""
    fuori: list[dict] = []
    tabelle = [f.get("righe") for f in argomenti.get("fogli") or [] if isinstance(f, dict)] if isinstance(argomenti.get("fogli"), list) else []
    tabelle += [argomenti.get("tabella"), argomenti.get("righe")]
    for righe in tabelle:
        if not isinstance(righe, list):
            continue
        fuori += [r for r in righe[:400] if isinstance(r, dict)]
        liste = [r for r in righe[:400] if isinstance(r, list)]
        if len(liste) > 1 and all(isinstance(c, str) for c in liste[0]):
            fuori += [{str(c): v for c, v in zip(liste[0], r)} for r in liste[1:]]
    return fuori


# Il nome della colonna dice che e' un altro conto: «Importo per persona», «Costo al mese», «Quota», «Senza IVA».
_ALTRA_COLONNA = re.compile(r"\b(?:mi[oae]|su[oae]|tu[oae]|nostr[oaie]|parte|bimestral\w*|trimestral\w*|semestral\w*|stimat\w*|previst\w*|stima|per|a|al|ad|alla|di(?!\s{1,3}(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|quest\w|ogni|ciascun\w|spesa|\d))|senza|quot[ae]|rat[ae]|rest[oa]|manc\w*|differenz\w*|medi[ao]|iva|imponibile|nett[oi]|scont\w*|spes[ae] di|test[ae]|personal?e?|mensil\w*|annu\w*|each|per person|share)\b", _I)
_NUMERI_A_PAROLE = dict(zip("un uno una due tre quattro cinque sei sette otto nove dieci undici dodici quindici venti trenta quaranta cinquanta cento duecento mille".split(), (1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 30, 40, 50, 100, 200, 1000)))


def _numeri_detti(chiesto: str) -> list[float]:
    """Quelli della richiesta, anche a parole: «due euro di commissione»."""
    return [*sorted(_tutti(chiesto))[:20], *sorted({float(_NUMERI_A_PAROLE[p]) for p in re.findall(r"[^\W\d_]+", chiesto.lower()) if p in _NUMERI_A_PAROLE} - {1.0})]


def _di_alcune_voci(testo: str, totale: float) -> set[float]:
    """La frutta e la verdura di quello scontrino: la somma di alcune sue righe. Con tante righe, solo quelle di fila e a due a due."""
    voci = [round(x, 2) for x in dict.fromkeys(_tutti(testo)) if 0 < x <= totale + 0.01][:60]
    somme_: set[float] = {0.0}
    if len(voci) <= 14:
        for v in voci:
            somme_ |= {round(x + v, 2) for x in somme_ if x + v <= totale + 0.01}
        return somme_
    return somme_ | {round(sum(voci[i:j]), 2) for i in range(len(voci)) for j in range(i + 1, min(i + 9, len(voci) + 1))} | {round(a + b, 2) for a in voci for b in voci}


def _parole(testo: str) -> set[str]:
    return {p for p in re.findall(r"[^\W_]{3,}", str(testo).lower())}


_OGNI_NUMERO = re.compile(r"(?<!\d)(?:\d{1,3}(?:[.' ]\d{3}){1,3}(?:,\d{1,2})?|\d{1,3}(?:,\d{3}){1,3}(?:\.\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?)(?![.,]?\d)")


def _tutti(testo: str) -> set[float]:
    """Ogni numero scritto li', anche «1.000,00» e «1,220.00». Quello che si legge in due modi, in tutti e due."""
    fuori = set()
    for n in dict.fromkeys(_OGNI_NUMERO.findall(testo[:60_000])):
        for x in (re.sub(r"[ ']", "", n), re.sub(r"[ '.]", "", n), re.sub(r"[ ',]", "", n)):
            try:
                fuori.add(round(float(conti_giusti.numero(x)), 2))
            except (ValueError, ArithmeticError):
                continue
    return fuori


def _anche(letti: dict, nomi: dict[str, set[str]], parole: set[str], chiesto: str) -> set[float]:
    """Gli altri numeri giusti, dai totali letti: due scontrini dello stesso negozio o dello stesso mese insieme, il totale che cresce riga per riga, quanto manca dopo l'acconto, la rata, quello di prima piu' dieci euro."""
    tutti = list(letti.items())
    suoi = [v["totale"] for d, v in tutti if nomi[d] & parole]
    fuori = {sum(suoi), sum(v["totale"] for v in letti.values())}
    per_mese: dict[tuple, float] = {}
    for ordine in (tutti, sorted(tutti, key=lambda x: (x[1]["quando"] is None, x[1]["quando"] or 0, x[1]["nome"].lower())), sorted(tutti, key=lambda x: x[1]["nome"].lower())):
        somma = 0.0
        for _d, v in ordine:
            somma += v["totale"]
            fuori.add(somma)
    for _d, v in tutti:
        if v["quando"]:
            mese = (v["quando"].year, v["quando"].month)
            per_mese[mese] = per_mese.get(mese, 0.0) + v["totale"]
    fuori |= set(per_mese.values())
    for x in [*fuori, *(v["totale"] for v in letti.values())]:
        for q in _numeri_detti(chiesto):
            fuori |= {x + q, x - q, x * q, x * q / 100, x * (100 + q) / 100, x * (100 - q) / 100} | ({x / q} if q else set())
    return {round(x, 2) for x in fuori} | {float(round(x)) for x in fuori} | {float(int(x)) for x in fuori}   # «senza centesimi»


def _di_lui(riga: dict, documento: dict, testo: str) -> bool:
    """«Affitto casa | 640», e il documento e' «spesa casa.txt»: di affitto li' non si parla, la riga e' un'altra cosa."""
    prima = next((str(v) for v in riga.values() if isinstance(v, str) and re.search(r"[^\W\d_]{3}", v)), "")
    sue = _parole(f"{testo[:20_000]} {documento['nome']} {documento['chi']}")
    mesi = {_MESI[documento["quando"].month], str(documento["quando"].year)} if documento["quando"] else set()
    tronca = lambda p: p[:5]  # noqa: E731
    li = {tronca(p) for p in sue | mesi | {"bolletta", "fattura", "scontrino", "ricevuta", "spesa", "totale", "documento"}}
    return all(tronca(p) in li for p in _parole(re.sub(r"[\d/.]+", " ", prima)) if len(p) > 3)


def non_suoi(stato: dict, argomenti: dict, chiesto) -> str:
    """«gennaio | 120,50», e la bolletta di gennaio appena letta dice 81,40 (31/12/2026). Solo una riga che parla di un documento solo, con un numero che non sta in nessun posto. "" = si scrive. Una volta sola per le stesse righe."""
    letti = {d: v for d, v in (stato.get("totali_letti") or {}).items() if v["totale"] is not None}
    if len(letti) < 2 or not isinstance(argomenti, dict) or _ALTRI_CONTI.search(str(chiesto or "")[:6000]) or _LA_SUA_PARTE.search(str(chiesto or "")[:6000].replace("’", "'")):
        return ""
    nomi = {d: _parole(re.sub(r"\.\w{2,5}$", "", v["nome"])) | _parole(v["chi"]) for d, v in letti.items()}
    solo_sue = {d: pp - set().union(*(altre for e, altre in nomi.items() if e != d)) for d, pp in nomi.items()}
    visti = {str(chiesto or "")} | {str(t) for t in (stato.get("documenti_letti") or {}).values()}
    ci_sono = set().union(*map(_tutti, visti))
    ci_sono |= {round(v["totale"], 2) for v in letti.values()}
    no = []
    for r in _righe_scritte(argomenti):
        parole = _parole(" ".join(str(v) for v in r.values() if isinstance(v, str)))
        suoi = [d for d, pp in solo_sue.items() if pp & parole]
        if len(suoi) != 1 or not _di_lui(r, letti[suoi[0]], str((stato.get("documenti_letti") or {}).get(suoi[0]) or "")):
            continue
        for c, v in r.items():
            if not _COLONNA_TOTALE.search(str(c)[:80]) or (n := _un_numero(v.lstrip("- −") if isinstance(v, str) else v)) is None:
                continue
            n = abs(n)   # «le uscite col segno meno»
            if _ALTRA_COLONNA.search(re.sub(r"(?i)\b(?:da pagare|a pagare|di spesa)\b", "", str(c)[:80])):
                break
            # solo la prima colonna di soldi: nelle altre ci sono i conti che ha chiesto lui (quanto manca, la rata)
            if round(n, 2) not in ci_sono and round(n, 2) not in _anche(letti, nomi, parole, str(chiesto or "")[:6000]) and round(n, 2) not in _di_alcune_voci(str((stato.get("documenti_letti") or {}).get(suoi[0]) or ""), letti[suoi[0]]["totale"]):
                d = letti[suoi[0]]
                no.append(f"«{next(iter(solo_sue[suoi[0]] & parole))}»: hai messo {_soldi(n, d['valuta'])}, e in «{d['nome']}» c'e' {_soldi(d['totale'], d['valuta'])}")
            break
    if not no or stato.get("totali_non_suoi") == (firma := " ".join(no)[:4000]):
        return ""
    stato["totali_non_suoi"] = firma
    return "NON SCRITTO: i totali non sono quelli dei documenti che hai letto. " + "; ".join(no[:12]) + ". Rifai la chiamata coi numeri dei documenti. Se invece l'utente ha chiesto un altro conto (una quota, una rata, solo una parte), quel numero e' giusto: rimanda la stessa chiamata uguale, e si scrive."
