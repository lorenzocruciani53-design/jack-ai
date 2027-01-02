"""«Il programma mi dà 4601,20 euro, dal quaderno ne vengono 6827,70: da dove viene la differenza?» (2/1/2027).

Jack aveva dato la colpa a tutto un reparto, e per far tornare i conti aveva scritto «4.601,20 + 2.686,50 = 6.827,70», che non è vero. Le righe che fanno proprio quella cifra erano due, e si trovano contando:
- i_due():  quanto balla, dalle parole dell'utente: le due cifre, o la differenza se l'ha detta lui («mi mancano 45,30 euro»);
- quali():  le righe dei suoi dati che fanno proprio quella cifra: una sola, un gruppo intero («reparto: sala»), due o tre insieme, o una da sola contata col segno sbagliato (vale la metà).
Si dice solo quello che è uno solo: se due coppie diverse danno la stessa cifra si sta zitti. È un aiuto per chi risponde, non la risposta: il perché lo deve leggere nel programma o nel foglio."""
from __future__ import annotations

import csv
import itertools
import math
import re

from .quale_riga import liscio

_I = re.I
RIGHE, A_TRE = 400, 26   # righe guardate a due a due, e a tre a tre: oltre, le coppie giuste per caso sono troppe
_NUM = r"\d{1,3}(?:[. ]\d{3})++(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,2})?"
_SOLDI = re.compile(rf"(?<![\w.,/:-])(?:€\s?(?P<a>{_NUM})|(?P<b>{_NUM})\s?(?:€|euro\b|eur\b)|(?P<c>\d{{1,3}}(?:[. ]\d{{3}})++,\d{{2}}|\d{{1,9}}[.,]\d{{2}}))(?!\d|/|:\d)", _I)
_BALLA = re.compile(r"\b(?:differenz\w|scarto|ammanco|non (?:(?:mi|ci|gli|le) )?(?:torna\w{0,3}|quadra\w{0,3}|coincid\w{1,4}|combacia\w{0,3}|corrispond\w{1,4})|ballan?o?|mancan?o?|avanzan?o?|in (?:piu|meno)|dove (?:sta|e|ho|abbiamo) (?:l'errore|sbagliat\w|lo sbaglio)"
                    r"|(?:mentre|invece|ma) (?:\w{1,10} ){0,5}?(?:e|sono|c'e|vien\w{1,3}|veng\w{1,3}|risulta\w{0,3}|dice|dicono|fa|fanno|da|danno|segna\w{0,3}|trovo|ho|dovrebb\w{1,6}|e' )|dovrebb\w{1,6}|doesn'?t (?:match|add up)|difference|missing)\b", _I)
_QUANTO = re.compile(rf"\b(?:differenz\w (?:e )?di|scarto di|ammanco di|ballan?o?|mancan?o?|avanzan?o?)(?: (?:circa|proprio|esattamente|ancora|solo|di|i|gli))?\s(?=(?:€\s?)?(?:{_NUM}))", _I)
_E_MEZZO = re.compile(r"\b(\d{1,9}) ?(?:euro|€) e (?:(mezzo)\b|(\d{1,2}) ?cent\w*|(\d{2})(?=\s*(?:[.,;:!?)]|\Z|(?:e|in|nel|nella|dal|dalla|sul|rispetto|che|ma|da|di|a|tra|fra|non)\b)))")
# «Kg», «Iva %», «Ore», «Data»: numeri che non sono soldi (un revisore, 2/1/2027: dava la colpa alle pere, che pesavano 12,50 chili)
_NON_SOLDI = re.compile(r"\b(?:kg|chili|chilogramm\w|grammi|gr|peso|pesi|quantita|q\.?ta|qta|ore|ora|orario|minuti|tempo|tempi|durata|data|date|giorn[oi]|mese|anno|eta|km|chilometri|litri|lt|metri|mt|mq|cm|mm|pezzi|numero|num|nr|voto|voti|punti|punteggio|temperatura|gradi|"
                        r"iva|aliquota|sconto|sconti|percentuale|perc|tasso|altezza|larghezza|lunghezza|misura|misure|taglia|hours?|time|date|weight|qty|quantity|rate|discount|vat|age|score)\b|%")
_TOTALE = re.compile(r"(?:(?:sub ?)?total[ei]|saldo|somma)(?: (?:generale|complessivo|finale|iniziale|parziale|mese|mensile|annuo|annuale|anno|cassa|conto|corrente|al|del|di|euro|eur|€|dovuto|fattura|\d[\d/.-]*|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre)){0,4}\W{0,3}")
_RIGA = re.compile(r"\s{0,9}(\d{1,6})\| ?(.*)")
_VALE = re.compile(r"(?P<prima>[-−–+(]?)\s?(?:€\s?)?(?P<n>\d{1,3}(?:[. ]\d{3})++(?:,\d{1,2})?|\d{1,9}(?:[.,]\d{1,2})?)\s?(?:€|euro|eur)?\s?(?P<dopo>[-−–)]?)", _I)
_DATA = re.compile(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}")


def _cento(scritto: str) -> int | None:
    """«1.180,00» → 118000. None = non si capisce."""
    t = scritto.replace(" ", "").replace("\u00a0", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return round(float(t) * 100)
    except ValueError:
        return None


def _vale(cella: str) -> int | None:
    m = _VALE.fullmatch(cella.strip())
    if not m or (v := _cento(m["n"])) is None:
        return None
    return -v if m["prima"] in "-−–(" and m["prima"] or m["dopo"] in "-−–)" and m["dopo"] else v


def i_due(chiesto) -> int:
    """Quanto balla, in centesimi. 0 = non l'ha detto, o non si capisce quali siano le due cifre."""
    t = " ".join(liscio(str(chiesto or "")[:6000]).replace("’", "'").split())
    if not _BALLA.search(t):
        return 0
    t = _E_MEZZO.sub(lambda m: f"{m[1]},{'50' if m[2] else (m[3] or m[4]).zfill(2)} euro", t)   # «mancano 5 euro e 50»
    if (m := _QUANTO.search(t)) and (q := _SOLDI.match(t, m.end())):
        return abs(_cento(q["a"] or q["b"] or q["c"]) or 0)
    cifre = list(dict.fromkeys(v for m in _SOLDI.finditer(t) if (v := _cento(m["a"] or m["b"] or m["c"]))))
    return abs(cifre[0] - cifre[1]) if len(cifre) == 2 else 0


def _righe(testo: str) -> list[tuple[int, str]]:
    """(il numero della riga, il testo): coi numeri davanti come li scrive Jack Code, o contandole."""
    righe = str(testo or "")[:400_000].split("\n")
    segnate = [(int(m[1]), m[2]) for r in righe if (m := _RIGA.fullmatch(r.rstrip("\r")))]
    return segnate or [(n, r.rstrip("\r")) for n, r in enumerate(righe, 1)]


def _pezzi(riga: str, segno: str) -> list[str]:
    """«Luce,"61,20"»: la virgola fra le virgolette non divide."""
    if '"' not in riga or len(riga) > 20_000:
        return riga.split(segno)
    try:
        return next(csv.reader([riga], delimiter=segno), [""])
    except csv.Error:
        return riga.split(segno)


def _senza_i_totali(valori: list) -> list:
    """Una riga di totale non e' una voce; «Saldo corso Bea» e «Totale tavolo 2» si', se non sono la somma di quelle sopra."""
    fuori, da_qui, in_tutto = [], 0, 0
    for x in valori:
        t = liscio(x[1])
        if re.search(r"\btotal[ei]?\b|\bsaldo\b|\bsomma\b|\bsubtotale\b", t) and (x[2] in (da_qui, in_tutto) or any(_TOTALE.fullmatch(liscio(c).strip()) for c in x[4].values())):
            da_qui = 0
            continue
        da_qui, in_tutto = da_qui + x[2], in_tutto + x[2]
        fuori.append(x)
    return fuori


def _tabella(testo: str) -> tuple[list[str], list[tuple[int, str, list[str]]]] | None:
    righe = [(n, r) for n, r in _righe(testo) if r.strip()]
    for segno in (";", "\t", "|", ","):
        divise = [(n, r, [c.strip().strip('"') for c in _pezzi(r.strip().strip("|" if segno == "|" else ""), segno)]) for n, r in righe]
        quante = [len(c) for _n, _r, c in divise if len(c) > 1]
        if len(quante) >= 3 and (tante := max(set(quante), key=quante.count)) > 1:
            buone = [x for x in divise if len(x[2]) == tante and not all(re.fullmatch(r":?-{2,}:?", c) for c in x[2])]
            if len(buone) >= 3 and len(buone) >= 0.7 * len(righe):
                return buone[0][2], buone[1:]
    return None


def _colonne(testo: str) -> list[tuple[str, list[tuple[int, str, int, str, dict]]]]:
    """Per ogni colonna di soldi: [(numero della riga, la riga, quanto vale, com'è scritto, le altre caselle)]."""
    if not (t := _tabella(testo)):
        return []
    testa, righe = t
    fuori = []
    for i, nome in enumerate(testa):
        valori = [(n, r, v, c[i], {testa[j]: c[j] for j in range(len(testa)) if j != i}) for n, r, c in righe if not _DATA.fullmatch(c[i]) and (v := _vale(c[i])) is not None]
        piene = [c for _n, _r, c in righe if c[i]]
        if _NON_SOLDI.search(liscio(nome)) and not re.search(r"€|\beuro?\b|import|prezz|cost|spes", liscio(nome)) and not any(re.search(r"€|\beur", x[3], _I) for x in valori):
            continue
        if len(valori) >= 2 and len(valori) >= 0.8 * len(piene) and any(re.search(r"[.,]\d{1,2}\D?$|€|euro", x[3], _I) for x in valori) and _vale(nome) is None:
            fuori.append((nome, _senza_i_totali(valori)[:RIGHE]))
    return fuori


_MODI = (("scritte col punto delle migliaia", re.compile(r"\d[. ]\d{3}(?!\d)")), ("col segno meno", re.compile(r"[-−–(]")), ("con «€» o «euro» accanto", re.compile(r"€|eur", _I)), ("col punto al posto della virgola", re.compile(r"\d\.\d{1,2}(?!\d)")))


def _che_hanno(scelte: list, tutte: list) -> str:
    """Che cosa hanno queste righe che le altre non hanno."""
    dentro = {x[0] for x in scelte}
    for come, segno in _MODI:
        if all(segno.search(x[3]) for x in scelte) and not any(segno.search(x[3]) for x in tutte if x[0] not in dentro):
            return f" {'È la sola' if len(scelte) == 1 else 'Sono le sole'} {come if len(scelte) > 1 else come.replace('scritte', 'scritta')}."
    return ""


def _trova(righe: list, d: int) -> tuple[str, list] | None:
    """(come fanno quella cifra, quali righe). None = nessuna, o più di una possibilità."""
    sole = [x for x in righe if abs(x[2]) == d]
    if len(sole) == 1:
        return "da sola fa proprio quella cifra", sole
    if sole:
        return None
    gruppi: dict[tuple, list] = {}
    for x in righe:
        for col, v in x[4].items():
            if v and len(v) < 60:
                gruppi.setdefault((col, liscio(v).strip()), []).append(x)
    interi = {tuple(y[0] for y in xx): (k, xx) for k, xx in gruppi.items() if 1 < len(xx) < len(righe) and abs(sum(y[2] for y in xx)) == d}
    if len(interi) == 1:
        (col, _v), xx = next(iter(interi.values()))
        return f"insieme fanno proprio quella cifra, e sono tutte quelle con «{col}» = «{xx[0][4][col]}»", xx
    for quante, al_massimo in ((2, RIGHE), (3, A_TRE)):
        if len(righe) > al_massimo:
            break
        giuste = list(itertools.islice((c for c in itertools.combinations([x for x in righe if x[2]], quante) if abs(sum(x[2] for x in c)) == d), 2))
        if len(giuste) == 1 and math.comb(len(righe), quante) > 0.02 * quante * max(abs(x[2]) for x in righe) and not _che_hanno(list(giuste[0]), righe):
            return None   # fra tante righe due che fanno quella cifra si trovano anche per caso: si dice solo se hanno qualcosa che le altre non hanno
        if len(giuste) == 1:
            return "insieme fanno proprio quella cifra, e nessun altro gruppo così piccolo la fa", list(giuste[0])
        if giuste:
            return None
    meta = [x for x in righe if 2 * abs(x[2]) == d]
    return ("vale proprio la metà: è una cifra contata col segno sbagliato, o due volte di troppo", meta) if len(meta) == 1 else None


def _euro(c: int) -> str:
    return f"{c / 100:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    """Le righe che fanno la differenza, per chi sta per spiegarla. "" = non l'ha chiesto, o non è una sola."""
    if stato.get("differenza_detta") or not (d := i_due(chiesto)):
        return ""
    trovate = [(doc, col, *t, righe) for doc, testo in list(testi.items())[:6] for col, righe in _colonne(testo) if (t := _trova(righe, d))]
    if len(trovate) != 1:
        return ""
    stato["differenza_detta"] = True
    doc, _col, come, righe, tutte = trovate[0]
    una = len(righe) == 1
    elenco = "; ".join(f"riga {x[0]} «{x[1].strip()[:140]}»" for x in righe[:12])
    nome = re.split(r"[\\/]", doc)[-1]
    return (f"\n\n(Conto fatto da Jack) La differenza di cui parla l'utente è {_euro(d)}. In «{nome}» {'questa riga' if una else 'queste righe'} {come}: {elenco}.{_che_hanno(righe, tutte)} Parti da qui: guarda che cosa succede a "
            f"{'questa' if una else 'queste'} e non alle altre, e di' il motivo solo se lo leggi nel programma o nei dati, con la riga che lo prova. I conti che scrivi devono tornare al centesimo.)".replace("centesimo.)", "centesimo."))
