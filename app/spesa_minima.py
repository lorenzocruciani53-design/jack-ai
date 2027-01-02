"""«Da chi compro che cosa per spendere il meno possibile in tutto, spedizioni comprese?» (2/1/2027).

Sei pezzi, tre negozi: un PDF, un listino Excel senza IVA, una mail. Un'AI prende ogni pezzo dove costa meno e paga tre spedizioni, dimentica l'IVA, non vede che con 9 euro in piu' la spedizione diventa gratis,
o compra la marmitta di un'altra moto. I conti li fa il programma, provando tutte le combinazioni:
- vuole(chiesto), limite(chiesto):  e' questa richiesta? e da quanti negozi al massimo;
- lista(testi):                     le cose da comprare: la tabella col negozio e il prezzo ancora vuoti, o un elenco senza prezzi;
- offerta(dove, testo):             un negozio: le voci coi prezzi, l'IVA, la spedizione, da quanto e' gratis;
- per_lui(cosa, voce):              quanto costa a lui: la confezione da 10, il prezzo al litro, «3 rulli 15 euro» che e' di tutti e tre;
- abbina(cose, voci):               quale voce e' quale cosa. Due che vanno bene uguale, o un avviso che non si capisce: e' un dubbio, e si dice;
- migliore(lista, offerte):         il conto. Ogni dubbio si riprova anche nell'altro modo, cosi' si sa se cambia il risultato;
- nota(testi, chiesto):             tutto pronto per chi scrive la risposta.
Soldi in Decimal, e in centesimi interi dentro alla ricerca. Solo regole, sta sul server."""
from __future__ import annotations

import re
import time
from bisect import bisect_left, insort
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, InvalidOperation
from itertools import accumulate

from .quale_riga import liscio

MASSIMO = 200_000
_TEMPO, _TEMPO_DUBBI = 0.6, 0.3   # secondi: il conto vero, e tutte insieme le prove «e se invece»
_CENT, _ZERO = Decimal("0.01"), Decimal(0)
_NEGOZIO = r"(?:negozi\w?|fornitor[ei]|ditt[ae]|rivenditor[ei]|venditor[ei]|post[oi]|sit[oi]|magazzin[oi]|ferrament[ae]|ricambist[aie]|shops?|stores?|suppliers?)"
_C_E_UN_NEGOZIO = re.compile(rf"\b{_NEGOZIO}\b|\b(?:preventiv|offert|listin)\w")
_CIFRE = {"un": 1, "uno": 1, "una": 1, "one": 1, "due": 2, "two": 2, "tre": 3, "three": 3, "quattro": 4, "four": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12}


def _piano(t, quanto: int = 6000) -> str:
    return re.sub(r"\s+", " ", liscio(str(t or "")[:quanto]).replace("’", "'")).replace("piu'", "piu").replace("pero'", "pero").strip()


# ---- la richiesta
_COMPRA = re.compile(r"\b(?:compr(?!es)|acquist|ordin(?:o\b|are|i\b|iam|arl|and)|prend|pezz[oi]\b|material|fornitor|negoz|spedizion|buy|order)")
_DA_CHI = re.compile(r"\ba chi (?:l[aeio] )?ordin(?:o|are|iamo)\b|\bda chi(?: [\w']{1,15}){0,3}? (?:(?:compr|ordin|acquist)(?:o|are|iamo|i|ar\w{2,4})|prend(?:o|ere|iamo|i|er\w{2,4})|convien\w{0,3}|convenga)\b")
_DOVE = re.compile(r"\b(?:dove|in che negozio|in quale negozio)(?: [\w']{1,15}){0,3}? (?:convien\w{0,3}|convenga|(?:spend|cost|risparmi)\w{0,5}(?: di)?(?: meno)?)\b")
_DOVE_COMPRO = re.compile(r"\bdove (?:[\w']{1,8} ){0,2}(?:compr(?:o|are|iamo|ar\w{2,4})|prend(?:o|ere|iamo|er\w{2,4})|ordin(?:o|are|iamo|ar\w{2,4}))\b")
_MENO = re.compile(r"\bspend\w{1,7} (?:in tutto |proprio )?(?:il |di |al )?(?:meno|minimo)\b|\bspesa minima\b|\b(?:combinazion|mix)\w{0,2}\b.{0,40}\b(?:meno|economic|convenient|miglior)")
# «Come divido la spesa fra i due supermercati per risparmiare?»
_DIVIDO = re.compile(rf"\b(?:divid|spart|ripart|split)\w{{1,6}} (?:[\w']{{1,12}} ){{0,3}}?(?:spesa|acquist[oi]|ordin[ei]|lista|cose|roba|material\w|pezzi) (?:[\w']{{1,12}} ){{0,3}}?(?:fra|tra) (?:[\w']{{1,12}} ){{0,3}}?(?:{_NEGOZIO}|supermercat[oi])\b")
_QUALE = re.compile(r"\b(?:qual[ei]?|che|chi|which)\b.{0,50}\b(?:cost(?:a|ano|erebbe)(?: di)? meno|convien\w{0,3}|convenga|piu convenient\w|piu economic\w|cheap\w{2,3})\b")
_CONFRONTA = re.compile(r"\b(?:confront|paragon|compar)\w{1,7}\b.{0,80}\b(?:prezz|offert|listin|preventiv|fornitor|negoz)")
_INGLESE = re.compile(r"\bwhere (?:should|do|can) (?:i|we) (?:buy|order|get)\b|\bcheapest (?:way|combination|supplier|shop|store)\b")
_TETTO = re.compile(rf"\b(?:al massimo|massimo|al piu|non piu di|max\.?|at most|no more than)(?: (?:da|in|con|di|from))? (\d{{1,2}}|{'|'.join(_CIFRE)})\b(?: (?:sol[oi] )?(\w{{1,20}}))?|\b(?:da|in|con) (\d{{1,2}}|{'|'.join(_CIFRE)}) {_NEGOZIO} (?:al massimo|massimo|al piu|max|e basta|at most)\b")
_UNO_SOLO = re.compile(rf"\b(?:da|in|con|from) (?:uno? |una |one )?(?:sol[oa]|unic[oa]|single) {_NEGOZIO}\b|\b(?:da|in|con|from) (?:un|uno|una|one)(?: {_NEGOZIO})? (?:sol[oa]|soltanto|only)\b|\b(?:tutto|tutti|tutte|ogni cosa) (?:insieme )?(?:da|in) (?:uno\b(?! (?:o|dei|degli|dell)\b)|(?:uno?|una) {_NEGOZIO}\b)|\b(?:nello|dallo|dalla|nella|lo) stess[oa] {_NEGOZIO}\b|\bun (?:ordine solo|solo ordine|unico ordine)\b"
                       rf"|\b(?:solo|soltanto|solamente|unicamente|esclusivamente) (?:da|in|con|presso) (?:un|uno|una)\b(?: {_NEGOZIO}\b|(?=\s?(?:[,.;:!?)]|$)|\s(?:per|pero|ma|cosi|grazie|quello)\b))"   # «Solo da un negozio» (2/1/2027)
                       rf"|(?<!\bse )(?<!\bc'e )(?<!\bc'e' )(?<!\banche )(?:\b(?:un|una) {_NEGOZIO} (?:sol[oa]|unic[oa]|soltanto|e basta)|\b(?:un|uno|una) (?:sol[oa]|unic[oa]) {_NEGOZIO}|\b(?:solo|soltanto) (?:un|una) {_NEGOZIO}|\buna (?:sola spedizione|spedizione sola))\b(?! (?:che|ha|hanno|non|vende|fa|costa)\b)")
_NON_UNO = re.compile(r"\bnon (?:voglio|vorrei|devo|dobbiamo|deve|serve|occorre|bisogna|e'?|per forza|solo|compro|compriamo|prendo|ordino|posso|pretendo)\b[^.!?;:,\n]{0,35}$|\bnon $|\b(?:conosc\w{1,4}|trov\w{1,5}|c'e'?|esiste|rimast\w|vist\w|chiest\w)\b[^.!?;:,\n]{0,15}$")
_NON_IMPORTA = re.compile(r"\b(?:non (?:mi |ci |m')?(?:importa|interessa|cambia|e un problema|fa niente|e per forza|per forza|serve|devo|deve|dev'essere)|non necessariamente|va bene anche|anche se|posso anche|fa lo stesso|don't mind)\b[^.!?;\n]{0,45}?\b(?:piu di (?:un[oa]?|due|tre|\d{1,2})\b|piu (?:negoz|fornitor|post|ordin)\w{1,3}\b|(?:uno?|una)(?: \w{1,12})? sol[oa]\b|un (?:solo|unico)\b|lo stesso \w{1,12})")
_NO_PIU_DI = re.compile(rf"\b(?:non (?:voglio|vorrei|posso|ho voglia di|mi va di|farmi|fammi)|senza|evita\w* di)\b[^.!?;\n]{{0,30}}?\bda piu di (\d{{1,2}}|{'|'.join(_CIFRE)})\b")
_NO_PIU_DI_NEGOZI = re.compile(rf"\b(?:non (?:voglio|vorrei|posso|ho voglia di|mi va di)|senza|evita\w* di)\b[^.!?;\n]{{0,30}}?\bpiu di (\d{{1,2}}|{'|'.join(_CIFRE)}) {_NEGOZIO}\b")   # «non voglio girare piu' di due negozi»
_DUE_O_TRE = re.compile(rf"\b(?:da|in|con|presso) (?:(?:\d{{1,2}}|{'|'.join(_CIFRE)}) o (?:al massimo )?(?=\w{{1,10}} {_NEGOZIO}\b)|uno o (?:al massimo )?(?=due\s?(?:[,.;:!?)]|$)))(\d{{1,2}}|{'|'.join(_CIFRE)})\b")   # «da uno o due negozi»
_UN_PACCO = re.compile(r"\b(?:un (?:pacco|collo) sol[oa]|un sol[oa] (?:pacco|collo))\b(?! (?:di|da)\b)|\b(?:tutt[oaie]|ogni cosa) (?:insieme )?(?:dallo|nello) stesso(?=\s?(?:[,.;:!?)]|$)|\s(?:per|cosi|e|che)\b)")
# «se possibile da un solo negozio», «preferirei un negozio solo»: e' una preferenza, non un obbligo. «Da uno solo non riesco, quindi dividi» e' il contrario, «da un fornitore serio» parla del fornitore (2/1/2027)
_PREFERENZA = re.compile(r"\b(?:se (?:e' |e |fosse |ci )?(?:possibile|si puo|puoi|riesci|riusciamo|riesco|conviene)|possibilmente|preferi\w{1,6}|preferenza|meglio|magari|idealmente|mi piacerebbe|sarebbe (?:bello|comodo|l'ideale)|non (?:e'? |sono )?(?:obbligat\w{1,5}|necessari\w|indispensabil\w|vincolant\w|tassativ\w|un obbligo))\b")
_POI_NO = re.compile(rf" ?(?:(?:{_NEGOZIO}) )?(?:(?:pero |ma )?non (?:riesc|poss|ce la|si puo|mi convien|convien|bast|trov|vogli|va bene|ci (?:riesc|sta)|e' possibile|e possibile)|(?:pero |ma )?(?:seri[oa]|affidabil|di fiducia|fidat|onest|italian|local|vicin|certificat|specializzat|conosciut|che (?:sia|abbia|faccia)|(?:pero|ma) (?:dev|ha\b|fa\b|abbia|che (?:sia|faccia|abbia))))")
_E_DIVIDENDO = re.compile(r"\b(?:dividend\w|divis\w|dividi\w{0,4}|dividere|separat\w|da piu (?:di|negoz|fornitor))")


def _solo_preferenza(piano: str, m: re.Match) -> bool:
    """Il pezzo che parla di un negozio solo: nella stessa frase c'e' un «se possibile»?"""
    prima, dopo = re.split(r"[.!?\n]", piano[max(0, m.start() - 200):m.start()])[-1], re.split(r"[.!?\n]", piano[m.end():m.end() + 120])[0]
    return bool(_PREFERENZA.search(prima) or _PREFERENZA.search(dopo) or _POI_NO.match(piano[m.end():m.end() + 80]) or re.match(r"[^.!?\n]{0,25}\bquanto\b", dopo) and _E_DIVIDENDO.search(piano[m.end():m.end() + 200]))


_PER_CONFRONTO = re.compile(r"\b(?:quant[oi]|rispetto|invece (?:di|che)|confronto|differenza|anche)\b[^.!?;\n]{0,60}$")
_CIASCUNO_IL_SUO = re.compile(r"\bda chi\b.{0,30}\b(?:cosa|quali?|pezzo per pezzo)\b|\bda piu (?:di un|negoz|fornitor)")


def limite(chiesto) -> int | None:
    """Da quanti negozi al massimo; None = quanti si vuole. «Non mi importa se ordino da piu' di uno» non e' un limite."""
    piano = _NON_IMPORTA.sub(" ", _piano(chiesto))
    if m := _NO_PIU_DI.search(piano) or _NO_PIU_DI_NEGOZI.search(piano) or _DUE_O_TRE.search(piano):
        return int(_CIFRE.get(m[1]) or m[1]) or None
    for m in _TETTO.finditer(piano):
        if m[3] or not m[2] or re.fullmatch(rf"{_NEGOZIO}|ordin[ie]|spedizion[ie]|pacch[io]|e|per|ma|cosi|che|se|grazie|dimmi|quale|dove|da", m[2]):   # «al massimo 200 euro» e «due giorni» non sono negozi
            return int(_CIFRE.get(m[1] or m[3]) or m[1] or m[3]) or None
    for m in [*_UNO_SOLO.finditer(piano), *_UN_PACCO.finditer(piano)]:
        if not _NON_UNO.search(piano[:m.start()]) and not _solo_preferenza(piano, m) and not (_PER_CONFRONTO.search(piano[:m.start()]) and _CIASCUNO_IL_SUO.search(piano)):   # «…e quanto spenderei prendendo tutto da uno solo?»: lo vuole sapere, non lo vuole fare
            return 1
    return None


def _preferisce_uno(chiesto) -> bool:
    """«Se possibile da un solo negozio»: il conto si fa lo stesso senza limite, e si dice quanto costa in piu'."""
    piano = _NON_IMPORTA.sub(" ", _piano(chiesto))
    return any((_PREFERENZA.search(re.split(r"[.!?\n]", piano[max(0, m.start() - 200):m.start()])[-1]) or _PREFERENZA.search(re.split(r"[.!?\n]", piano[m.end():m.end() + 120])[0])) and not _NON_UNO.search(piano[:m.start()]) for m in _UNO_SOLO.finditer(piano))


_IN_ORDINE_PER = re.compile(r"\b(?:ri)?ordin(?:a|ami|ali|ale|are) (?:[\w']{1,12} ){1,5}?per (?:negozi\w|prezz\w|nome|fornitor\w|data|cost\w|convenienza)\b[^.!?;]{0,80}")   # «Ordina il foglio per negozio e metti prima chi costa meno»
_PRENOTA = re.compile(r"\b(?:prenot\w{1,6}|alberg\w{1,2}|hotel|vol[oi]\b|vacanz\w|viagg\w{1,3}|tren[oi]\b|bigliett\w)")


def vuole(chiesto) -> bool:
    piano = _piano(chiesto)
    if _DA_CHI.search(piano) or _INGLESE.search(piano):
        return True
    piano = _IN_ORDINE_PER.sub(" ", piano)
    compra, negozio, meno = bool(_COMPRA.search(piano)), bool(_C_E_UN_NEGOZIO.search(piano)), bool(re.search(r"\b(?:meno|convien|convenga|convenient|risparmi|economic|minim)", piano))
    if meno and _DIVIDO.search(piano):
        return True
    if compra and (_DOVE.search(piano) and meno or _DOVE_COMPRO.search(piano) and meno or _MENO.search(piano) or _CONFRONTA.search(piano) and meno):
        return True
    return bool(negozio and _QUALE.search(piano) and not (_PRENOTA.search(piano) and not compra) or any((m[3] or re.fullmatch(_NEGOZIO, m[2] or "")) for m in _TETTO.finditer(piano)))


# ---- i numeri
_NUM = r"(?:\d{1,3}(?:\.\d{3}){1,2}(?:,\d{1,2})?|\d{1,6}(?:[.,]\d{1,4})?)"


def _soldi(x, punto: bool = False) -> Decimal | None:
    """«€ 1.234,50», «6.8», «20». punto: in questa colonna il punto sono i decimali (un Excel scrive 8.125, e non e' ottomila)."""
    t = re.sub(r"(?i)\s|€|euro?\b|\+iva|\(vuota\)", "", str(x if x is not None else "")[:40])
    if not re.fullmatch(r"\d{1,9}(?:[.,]\d{1,12})?|\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+\.\d{1,2}", t):
        return None
    if not punto and re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d{1,2})?", t):
        t = t.replace(".", "")
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+\.\d{1,2}", t):
        t = t.replace(",", "")
    try:
        return Decimal(t.replace(",", "."))
    except InvalidOperation:
        return None


def _cent(x: Decimal) -> Decimal:
    return x.quantize(_CENT, ROUND_HALF_UP)


def _ivato(prezzo: Decimal, iva: Decimal | None) -> Decimal:
    return _cent(prezzo * (100 + (iva or _ZERO)) / 100)


def _it(x) -> str:
    return f"{_cent(Decimal(x)):,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")


# ---- le tabelle. numero_detto.fogli butta le righe corte e si ferma a una riga che comincia con «(vuota)»: qui servono tutte
_FOGLIO = re.compile(r"^\[Foglio: ([^\]\n]{0,100})\]\s*$")
_VUOTE = frozenset(("", "(vuota)", "-", "–", "—", "...", "…", "?", "none", "nan"))
_RUOLI = {"pacco": re.compile(r"(?:(?:pz|pezzi|n|nr|q\.?ta|quantita)\.? ?(?:per |/|x |a )? ?)?(?:conf\b\.?|confezion[ei]|scatol[ae]|pacc(?:o|hi)|imballo)$"),
          "unita": re.compile(r"(?:u\.? ?m\.?|unita(?: di)?(?: misura)?)$"),
          "codice": re.compile(r"(?:cod\w{0,5}|sku|ref\w{0,8}|rif\w{0,10}|ean|id|n\.? ?art\w{0,4})\b"),
          "chi": re.compile(r"(?:da chi|negozi\w|fornitor\w|dove\b|venditor\w|ditta|rivenditor\w|shop|supplier|store|pres\w da|comprat\w da)"),
          "iva": re.compile(r"(?:aliquota|iva|% ?iva|vat)(?: ?%| \(%\))?$"),
          "sconto": re.compile(r"(?:sconto|sc\.?|% sconto)(?: ?%)?$"),
          "prezzo": re.compile(r"(?:.{0,30}\b)?(?:prezz\w|cost[oi]\b|importo|euro\b|price|cost\b|listino|ivat\w|imponibile|netto|totale)|€|(?:in |prezzi? in )?offerta$|scontat\w|promo\w{0,8}$|(?:in )?sald[oi]$|riservat\w$"),
          "disponibile": re.compile(r"(?:disponibil\w{1,3}|giacenz\w|stato|stock|magazzino|scort\w)\b"),
          "quanti": re.compile(r"(?:quantita|quant[ie]|q\.? ?ta\b|qta|qt|qty|quantity|pz|n\.?|nr\.?|n°|numero|num\.?)(?:\b|$)"),
          "nome": re.compile(r"(?:il |la |i |le )?(?:pezz[oi]|cos[ae]|che cosa|articol[oi]|prodott[oi]|descrizion[ei]|material[ei]|ricambi?|ricambio|voc[ei]|nome|oggett[oi]|ingredient[ei]|merce|item|product|description|denominazione|attrezz\w{1,5}|component[ei]|da comprare|lista|cosa serve)\b"),
          "nota": re.compile(r"(?:not[ae]|dettagli\w?|caratteristic\w{1,3}|specific\w{1,4}|misur[ae]|color[ei]|modell[oi]|tagli[ae]|format[oi]|tip[oi]|marc[ah]e?|variant[ei]|come|osservazion[ei]|avvertenz[ae]|notes?|size|colou?r)\b")}


def _ruolo(cella: str) -> str:
    c = _piano(cella, 60) if cella else ""
    return c and next((r for r, x in _RUOLI.items() if x.match(c)), "")


def _righe(testo) -> list[str]:
    testo = str(testo or "")[:MASSIMO].replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ").replace("\u202f", " ")
    righe = testo.split("\n")[:6000]
    if " | " not in testo:   # un CSV: «Pezzo;Nota;Prezzo»
        for segno in (";", "\t"):
            quante = [r.count(segno) for r in righe if segno in r]
            prima = next((r for r in righe if segno in r), "")
            if len(quante) > 1 and max(quante) == min(quante) and sum(bool(_ruolo(c)) for c in prima.split(segno)[:30]) > 1:
                return [" | ".join(c.strip().strip('"') for c in r.split(segno)) if segno in r else r for r in righe]
    return righe


def _tabelle(righe: list[str]) -> tuple[list[dict], list[str]]:
    """([{"foglio", "prima", "colonne", "righe"}], le righe sciolte)"""
    tabelle, sciolte, foglio, prima, ora = [], [], "", [], None
    for riga in righe:
        if m := _FOGLIO.match(riga):
            foglio, prima, ora = m[1], [], None
            continue
        if " | " not in riga:
            sciolte.append(riga)
            if riga.strip():
                prima.append(riga.strip()[:300])
            continue
        celle = ["" if c.strip().lower() in _VUOTE else c.strip() for c in riga.strip().strip("|").split(" | ")[:40]]
        piene = [c for c in celle if c]
        if not any(x.isalnum() for c in piene for x in c):   # «--- | ---» sotto alla testata
            continue
        ruoli = [_ruolo(c) for c in celle] if len(piene) > 1 and not any(c[0].isdigit() or len(c) > 59 for c in piene) else []
        if sum(map(bool, ruoli)) > 1 and any(r in ("nome", "prezzo", "quanti", "chi") for r in ruoli) and all(_soldi(c) is None for c in piene):
            ora = {"foglio": foglio, "prima": prima[-6:], "colonne": celle, "righe": []}
            tabelle.append(ora)
            continue
        if ora is None:
            ora = {"foglio": foglio, "prima": prima[-6:], "colonne": [], "righe": []}
            tabelle.append(ora)
        ora["righe"].append(celle)
    return tabelle, sciolte


def _colonna(t: dict, i: int) -> list[str]:
    return [r[i] if i < len(r) else "" for r in t["righe"]]


def _di_numeri(celle: list[str]) -> bool:
    piene = [c for c in celle if c]
    return bool(piene) and sum(bool(re.match(r"(?:€ ?)?\d[\d.,]{0,12}(?: ?(?:€|euro|pz|pezzi|x|kg|m|mt|metri|l|litri|sacchi|mq|mc|g|gr|ml|lt))?\.?$", c.lower())) for c in piene) * 2 > len(piene)


def _di_parole(celle: list[str]) -> bool:
    piene = [c for c in celle if c]
    return bool(piene) and sum(bool(re.search(r"[^\W\d_]{2}", c)) for c in piene) * 2 > len(piene) and not _di_numeri(celle)


# ---- la lista
_NON_UNA_COSA = re.compile(r"(?:le |la |il )?(?:spes[ae] di (?:spedizion|trasport)|spedizion|trasport|consegna\b|sub ?-?total|total|tot\b|somma\b|in tutto|iva\b|sconto\b|imponibile|merce\b|spesa totale)")
_E_UNA_LISTA = re.compile(r"\b(?:compr(?:are|o)\b|da prendere|da ordinare|acquist\w{2,4}|list[ae]\b|serv(?:e|ono)\b|occorr\w{2,4}|material[ei]|spesa|pezzi|fabbisogno|shopping|to buy)")
_PUNTO = re.compile(r"^\s{0,12}(?:[-–—•*·▪●☐□✓]|\[ ?\]|\d{1,2}[.)])\s{1,4}(?=\S)")


def _quante(x: str):
    """«2», «3 pz», «1,5»; None = non si capisce"""
    m = re.match(r"(?:n\.? ?|x ?)?(\d{1,5}(?:[.,]\d{1,3})?)(?!\d)", _piano(x, 30))
    n = Decimal(m[1].replace(",", ".")) if m else Decimal(_CIFRE.get((_piano(x, 30).split(" ") or [""])[0], -1))
    return None if n < 0 else int(n) if n == int(n) else n


def _cosa(nome: str, nota: str = "", quanti=1) -> dict:
    return {"nome": re.sub(r"\s+", " ", nome).strip(" .;:")[:160], "nota": re.sub(r"\s+", " ", nota).strip()[:400], "quanti": quanti}


_MISURA = r"(?:kg|chil[oi]|g|gr|grammi|litr[oi]|lt|l|ml|metr[oi]|mt|m|mq|mc|cm|mm)"


def _da_riga(riga: str) -> dict | None:
    """«2 cavi della frizione», «sella (nera, a due posti)», «viti x 4», «5 litri di vernice»"""
    t, quanti, misura = _PUNTO.sub("", riga[:300]).strip(), 1, ""
    if m := re.match(rf"(?i)(\d{{1,5}}(?:[.,]\d{{1,3}})?)\s?({_MISURA})\b\.?\s{{1,3}}(?:di\s{{1,3}}|d')?(?=[^\W\d_]{{3}})", t):   # cinque litri non sono cinque cose
        misura, t = f" {m[1]} {m[2]}", t[m.end():]
    elif m := re.match(rf"(?i)(\d{{1,3}}|{'|'.join(k for k in _CIFRE if k not in ('un', 'uno', 'una', 'one'))})(?:\s?[x×]|\s?pz\.?|\s?pezzi(?: di)?)?\s+(?=[^\W\d_]{{3}})", t):
        quanti, t = _quante(m[1]) or 1, t[m.end():]
    elif m := re.search(r"(?<!\d)\s{1,2}(?:[x×]\s?(\d{1,3})|\((\d{1,3})(?: pz\.?| pezzi)?\))$|(?:,\s?|\s)(\d{1,3})\s?(?:pz\.?|pezzi)$", t):
        quanti, t = int(m[1] or m[2] or m[3]) or 1, t[:m.start()]
    m = re.search(r"\s?(?:[(:;]|,(?!\d))|\s[-–—]\s", t)
    nome, nota = (t[:m.start()], t[m.end():].rstrip(") ")) if m else (t, "")
    return _cosa(nome.rstrip() + misura, nota, quanti) if re.search(r"[^\W\d_]{3}", nome) and len(nome) < 90 and not _NON_UNA_COSA.match(_piano(nome)) else None


def _elenco(dove: str, righe: list[str]) -> list[dict]:
    """Un elenco scritto a mano. Una riga con un prezzo = non e' la lista, e' un negozio."""
    if any(_PREZZO.search(r[:600]) for r in righe):
        return []
    testa = _piano(re.split(r"[\\/]", dove)[-1].replace("_", " ") + " " + " ".join(r[:200] for r in righe[:400] if r.strip() and not _PUNTO.match(r)), 3000)
    if not _E_UNA_LISTA.search(testa):
        return []
    punti = [r for r in righe if _PUNTO.match(r)]
    if len(punti) < 2:
        inizio = next((i for i, r in enumerate(righe) if r.strip() and _E_UNA_LISTA.search(_piano(r, 200))), None)
        if inizio is None:
            return []
        if (dopo := righe[inizio].partition(":")[2].strip()) and re.search(r",| e ", dopo):
            punti = re.split(r"\s?,(?!\d)\s?|\s(?:e|ed)\s", dopo[:3000])
        else:
            punti = [r for r in righe[inizio + 1:] if r.strip()]
            if any(len(r) > 90 or re.search(r"[.!?]\s*$", r) for r in punti):   # frasi, non cose
                return []
    return [c for r in punti if (c := _da_riga(r))]


def lista(testi: dict[str, str]) -> dict | None:
    """{"dove", "foglio", "cose": [{"nome", "nota", "quanti"}], "colonne", "titolo"}. None = non c'e', o ce n'e' piu' d'una e non si sa quale."""
    trovate = []
    for dove, testo in list((testi or {}).items())[:30]:
        righe = _righe(testo)
        tabelle, _s = _tabelle(righe)
        for t in tabelle:
            ruoli = [_ruolo(c) for c in t["colonne"]]
            if not ruoli:
                continue
            celle = [_colonna(t, i) for i in range(len(ruoli))]
            nomi = [i for i, r in enumerate(ruoli) if r == "nome" and _di_parole(celle[i])] or [i for i, r in enumerate(ruoli) if r == "" and _di_parole(celle[i])][:1]
            if not nomi:
                continue
            n = nomi[0]
            buone = [k for k, r in enumerate(t["righe"]) if celle[n][k] and re.search(r"[^\W\d_]{2}", celle[n][k]) and not _NON_UNA_COSA.match(_piano(celle[n][k], 80))]
            prezzi, chi = [i for i, r in enumerate(ruoli) if r == "prezzo"], [i for i, r in enumerate(ruoli) if r == "chi"]
            vuoti, senza_chi = any(all(not celle[i][k] for i in prezzi) for k in buone) if prezzi else False, any(all(not celle[i][k] for i in chi) for k in buone) if chi else False
            if not buone or len(buone) > 400 or prezzi and not vuoti:
                continue
            quali = [i for i, r in enumerate(ruoli) if (r == "quanti" or r == "nome" and i != n) and _di_numeri([celle[i][k] for k in buone])][:1]
            note = [i for i, r in enumerate(ruoli) if r == "nota" or r == "nome" and i not in (n, *quali)]
            titolo = " ".join([re.split(r"[\\/]", dove)[-1].rsplit(".", 1)[0].replace("_", " "), t["foglio"], *t["prima"]])
            detta = bool(_E_UNA_LISTA.search(_piano(titolo)))
            if not prezzi and not chi and not (detta or quali) or not prezzi and not chi and offerta(dove, testo):
                continue
            cose = []
            for k in buone:
                q = _quante(celle[quali[0]][k]) if quali and celle[quali[0]][k] else None
                if q == 0:   # non gliene servono
                    continue
                c = _cosa(celle[n][k], "; ".join(celle[i][k] for i in note if celle[i][k]), q or 1)
                if q and (m := re.match(rf"\d{{1,5}}(?:[.,]\d{{1,3}})?\s?{_MISURA}\b", _piano(celle[quali[0]][k], 30))):   # «Cemento | 25 kg»: un sacco da 25, e non 25 sacchi
                    c = {**_cosa(c["nome"], "; ".join(filter(None, (c["nota"], m[0])))), "misura": True}
                if quali and q is None:
                    c["dubbio"] = "nel foglio non c'e' scritto quanti: ne ho contato uno"
                elif prezzi and any(celle[i][k] for i in (*prezzi, *chi)):
                    c["dubbio"] = "nel foglio ha gia' un negozio o un prezzo: l'ho contata lo stesso"
                cose.append(c)
            if cose:
                trovate.append((4 * vuoti + 2 * senza_chi + 2 * detta + bool(quali), {"dove": dove, "foglio": t["foglio"], "cose": _unici(cose), "colonne": t["colonne"], "titolo": titolo[:600]}))
        if not tabelle and (cose := _elenco(dove, righe)):
            trovate.append((1, {"dove": dove, "foglio": "", "cose": _unici(cose[:400]), "colonne": [], "titolo": " ".join(r.strip()[:200] for r in righe if r.strip() and not _PUNTO.match(r))[:600]}))
    if not trovate:
        return None
    alto = max(p for p, _l in trovate)
    prime = [x for p, x in trovate if p == alto]
    return prime[0] if all([(c["nome"], c["nota"], c["quanti"]) for c in x["cose"]] == [(c["nome"], c["nota"], c["quanti"]) for c in prime[0]["cose"]] for x in prime) else None


def _unici(cose: list[dict]) -> list[dict]:
    """Due righe «Guarnizione» con due note: «Guarnizione (carter)», «Guarnizione (testa)». La scelta si dice per nome."""
    volte, visti = {}, set()
    for c in cose:
        volte[c["nome"]] = volte.get(c["nome"], 0) + 1
    for k, c in enumerate(cose):
        if volte[c["nome"]] > 1 and c["nota"] and not c["nome"].endswith(")"):
            c = cose[k] = {**c, "nome": f"{c['nome']} ({c['nota'][:60]})"}
        base, n = c["nome"], 2
        while c["nome"] in visti:
            c = cose[k] = {**c, "nome": f"{base} [{n}]"}
            n += 1
        visti.add(c["nome"])
    return cose


# ---- un negozio
_PREZZO = re.compile(rf"(?:€|\beuro?\b|\beur\b)\s{{0,12}}(?P<a>{_NUM})(?!\w|[.,]\d)|(?<![\w.,/])(?P<b>{_NUM})\s{{0,3}}(?:€|euro\b|eur\b)(?!\s{{0,12}}(?:\d{{1,6}}[.,]\d\d(?!\d)|\d{{1,6}}\s{{0,3}}(?:$|[,;(])))", re.I)
_IN_FONDO = re.compile(r"(?:(?<=\s)(?P<a>\d{1,3}(?:\.\d{3}){1,2},\d\d|\d{1,6}[.,]\d\d)|(?:\.{3}|\s{3}|\t|[:=]|\s[-–—]\s)\s{0,3}(?P<b>\d{1,5}(?:[.,]\d{1,2})?))\s{0,5}(?P<dopo>\([^()]{0,200}\)|[,;][^\d]{0,200})?$")
_PARLA_DI_SOLDI = re.compile(r"€|\b(?:euro|eur|prezz\w|listino|iva)\b", re.I)
_TESTA_MAIL = re.compile(r"^\s{0,4}(?:da|from|mittente|a|to|cc|ccn|oggetto|subject|data|date|inviato|sent|re|allegati)\s{0,2}:", re.I)
_NON_UNA_VOCE = re.compile(r"(?:(?:le |la |il |i |per la |per il |\+ |piu )?(?:spes[ae]\b|spedizion|spedir|spedisc|trasport|consegn|corriere|sub ?-?total|total|tot\b|imponibile|iva\b|i\.v\.a|sconto|scont[io]\b|acconto|caparra|anticipo|saldo|bonifico|contrassegno|imball|ordine minim|minimo|ritiro|importo|netto a|bollo|contributo|ordin[ei] |shipping|delivery|postage|free\b|vat\b|minimum)|(?:da|dai|oltre|sopra|sotto|fino|entro|per ordini|per acquisti|a partire|se |almeno|solo|e' di|e di|gratis|poi|altrimenti|from|over)\b|$)")
_SPEDIZIONE = re.compile(r"\b(?:spedi(?:zion|sc|am|re\b|t)|trasport|consegn|corriere|porto franco|shipping|delivery)")
_DI_SPEDIZIONE = r"(?:(?:la|le|il|i|per|con|piu|\+|e) ){0,3}(?:(?:spes[ae]|cost[oi]|contribut[oi]|prezz[oi]|tariff[ae])(?: (?!per\b|di\b|del)[a-z]{3,10})? (?:di|del|della|per|per la|per il) ?)?(?:spediz|spedisc|spediam|consegn|trasport|corrier|porto (?:franco|assegnat)|shipping|delivery)"
_LA_SPEDISCE = re.compile(r"^(?:il |i |le |la )?(?:cost[oi]|spes[ae]|contribut[oi]|prezz[oi]|tariff[ae]|quot[ae]) (?:[a-z]{3,10} )?(?:di|del|della|dell'|per|per il|per la) ?(?:corrier|spediz|consegn|trasport)")   # «Costo del corriere 12 euro»
# le parole di una riga che non nomina nessun articolo: «Prezzi IVA compresa.», «Pagamento anticipato.», «Merce pronta in 3 giorni.»
_DI_CONTORNO = re.compile(r"(?:prezz\w|tutt\w|merce|listino|offert\w|preventiv\w|import\w|articol\w|sono|son|e'?|si|gia|sempre|intend\w{2,4}|compres\w|inclus\w|esclus\w|iva|vat|ivat\w|i|il|lo|la|le|gli|l'?|al|ai|a|di|del|dei|con|senza|e|ed|in|da|per|su|ogni|non|piu|pagament\w|anticipat\w|bonific\w|consegna|contrassegno|cart\w|alla|all'?|ordin\w{1,3}|conferma|validit\w|valid\w|giorn\w|lavorativ\w|settiman\w|mes[ei]|fino|pront\w|disponibil\w|magazzino|subito|grazie|presto|salut\w|cordial\w|distint\w|buon\w{0,5}|giornata|sera|ciao|euro|nett\w|lord\w|ric\w{2,8}|sped\w{2,8}|resta\w{0,4}|attes\w|consegn\w{1,4}|cas[ae]|domicilio|corriere|poste?|pacco|tel\w{0,6}|cell\w{0,7}|fax|orari\w?|p|dispos\w{2,8}|vostr\w|nostr\w|vi|ti|le)")


def _solo_contorno(t: str) -> bool:
    """Non nomina nessuna cosa da comprare: «Vi spedisco tutto con» si', «Vi spedisco la sella a» no."""
    return all(_DI_CONTORNO.fullmatch(p) for p in re.findall(r"[a-z]+'?", _piano(t, 400)))


def _a_frasi(riga: str) -> list[str]:
    """Una riga lunga, una frase alla volta. E in una corta la spedizione per conto suo: «Prezzi IVA compresa. Consegna 10 euro.» diventava un articolo da 10 euro, e sparivano la spedizione e l'IVA (2/1/2027).
    Mai se cosi' un articolo resta senza il suo prezzo: «Pittura bianca, consegna gratis, 48 euro»."""
    parti = re.split(r"(?<=[^\d\s][.;!?])\s{1,3}(?=[A-ZÈ])(?!IVA)", riga) if len(riga) > 60 else [riga]
    fuori = []
    for r in parti:
        if _SPEDIZIONE.search(_piano(r, 1000)):
            da = 0
            for m in re.finditer(rf"(?:[.;!?]\s{{1,3}}|,\s{{1,3}}|\s[-–—|]\s{{1,3}}|\s(?=e(?:d)?\s))(?=(?i:{_DI_SPEDIZIONE}))|(?<=[^\d\s])[.;!?]\s{{1,3}}(?=[A-ZÈ])", r[:1000]):
                sinistra, destra = r[da:m.start()], r[m.end():m.end() + 300]
                if not re.match(rf"(?i:{_DI_SPEDIZIONE})", destra):   # «Consegna in 3 giorni. Pittura 48 euro»
                    if sinistra.strip() and _solo_contorno(sinistra) and not destra.startswith("IVA"):
                        fuori.append(r[da:m.start() + 1])
                        da = m.end()
                    continue
                in_giorni = re.match(r"[^\d]{0,40}\b(?:in|entro|tra|dopo)\s\d", destra) or not re.match(r"[^\d.,;]{0,40}?(?:€|euro|[:\s])\s{0,3}\d", destra)   # fra «consegna» e il prezzo c'e' altro
                subito, col_prezzo = not _PREZZO.search(sinistra) and not in_giorni, _PREZZO.search(sinistra) or re.search(r"\s\d{1,5}[.,]\d\d\s{0,3}$", sinistra)   # «Nastro carta 3,50 - consegna 10 euro»
                if sinistra.strip() and (_solo_contorno(sinistra) or _PREZZO.search(destra) and (subito if m[0][0] in ".;!?" else col_prezzo and not in_giorni)):
                    fuori.append(r[da:m.start() + (m[0][0] in ".;!?")])
                    da = m.end()
            r = r[da:]
        fuori.append(r)
    return fuori


_IVA_FRASE = re.compile(r"\(?\s?(?:(?:\+|piu|più|oltre|con|senza|escl\w{0,3}\.?|incl\w{0,3}\.?|compres\w|gi[aà]'?|qui)\s{0,2}){0,3}(?:l')?\bi\.?v\.?a\b\.?(?:\s(?:al\s)?\d{1,2}\s?%)?(?:\s(?:gi[aà]'?\s|[eè]'?\s|non\s){0,3}(?:compres\w|inclus\w|incl\b\.?|esclus\w|escl\b\.?))?\)?|\bivat[oaie]\b", re.I)
_PARTITA_IVA = re.compile(r"\b(?:p\.? ?|part(?:ita|\.)? ?)iva\b[^,;]{0,25}")
_IVA_SENZA = re.compile(r"(?:\b(?:senza|esclusa|escl\.?|piu|oltre|al netto|netto|no|manca|non (?:comprend|inclu[dt]|conten)\w{1,4}|aggiung\w{1,4}|aggiunta|excl\w{0,6}\.?|plus)|\+)\s?(?:a |di |del|la |l)?l?'?\s?(?:iva|vat)\b|\b(?:iva|vat)\b[^.;]{0,25}?\b(?:esclus\w|escl\b|non (?:e |sono )?(?:compres|inclus)|a parte|da aggiungere|va aggiunt|excluded|not included)|\b(?:compres|inclus)\w (?!l'iva)[^.;,]{0,10}\bma non l'iva")
_IVA_CON = re.compile(r"\b(?:iva|vat)\b(?: al)?(?: \d{1,2} ?%)?[^.;,]{0,14}?\b(?:compres|inclus|incl\b|dentro|included)|\b(?:compres\w|inclus\w|comprensiv\w (?:di|dell)|compreso di)\s?'?\s?(?:l'|anche l'|di )?(?:iva|vat)\b|\bcon (?:l')?(?:iva|vat)\b|\bivat[oaie]\b")
_AGGIUNGI = re.compile(r"\b(?:aggiung\w{1,4}|aggiunt[oaie]|piu|\+)\s?(?:il |l'|un |del )?(\d{1,2}) ?%")
_GRATIS = re.compile(r"\b(?:gratis|gratuit\w|omaggio|porto franco|free|non si paga|non (?:la )?(?:paga|pagate|paghi)|offert[ao] da noi|a carico nostro|a nostro carico|compres[ao]|inclus[ao])\b")
_SOGLIA = re.compile(rf"\b(da|dai|oltre|sopra|superior\w|supera\w{{0,3}}|superat\w|a partire da|a partire dai|almeno|piu di|raggiung\w{{1,4}}|fino a|sotto|from|over|above)(?: (?:i|gli|a|ai|ad|di|un minimo di|l'importo di))? ?(?:€|euro)? ?({_NUM})(?!\w|[.,]\d| ?%| (?:giorn|or[ae]\b|kg|pezz|settiman))")
_MINIMO = re.compile(rf"\b(?:(?:ordin[ei]|importo|acquisto|spesa) minim\w|minimo (?:d'ordine|di ordine|ordinabile|di spesa)|minimum order)[^\d.;]{{0,20}}?({_NUM})(?!\w|[.,]\d)")
_ALTRO = re.compile(r"\b(?:scont[oi]\b|omaggio|contrassegno|imball\w{1,5}|promo\w{0,6}|se (?:prend|compr|ordin)\w{1,4}[^.;]{0,20} tutt|supplement\w)")
_ATTENTO = re.compile(r"\b(?:non|solo|soltanto|pero|purtroppo|esaurit\w|attenzione|tranne|manca|finit\w|only|unfortunately)\b")
_GENERICHE = re.compile(r"(?i)\b(?:listin[oi]|preventiv[oi]|offert[ae]|prezzi|prezziario|catalogo|fattura|ordine|proforma|quotazione|price list|quote)\b|\b(?:19|20)\d\d\b|\bn(?:\.|r\.?|°)\s?\d{1,8}\b|\b\d{3,8}\b")
_SALUTO = re.compile(r"(?i)(?:buon|salve|ciao|gentil|spett|egreg|car[oaie]\b|ecco|come|grazie|in (?:riferimento|risposta|allegato)|con riferimento|oggetto|pagina|data|foglio|a seguito|le |vi |ti |mi )")


def _bel_nome(t: str) -> str:
    """«RICAMBI FONTI S.R.L.» → «Ricambi Fonti S.R.L.»"""
    t = re.sub(r"\s+", " ", t).strip(" -–—,;:.|\"'*#_=")[:60]
    t += "." if re.search(r"(?i)\b[a-z]\.[a-z.]{0,4}[a-z]$", t) else ""   # «S.r.l.»
    if t.upper() != t:
        return t if t[:1].isupper() else t[:1].upper() + t[1:]
    return " ".join(p if "." in p or p in ("SRL", "SNC", "SAS", "SPA", "SRLS") or not re.search("[AEIOU]", p) else p.lower() if i and p in ("DI", "DEL", "DELLA", "DEI", "E", "&", "DA", "IL", "LA", "AL", "PER") else p.capitalize() for i, p in enumerate(t.split(" ")))


_NON_UN_NOME = re.compile(r"\b(?:iva|ivat\w|valid[aieo]|scadenza|esclus\w|compres[aoie]|inclus\w|cadaun\w|al pezzo|scontat\w|sconti?|netti|lordi|aggiornat\w|in euro|prezz[oi]|listin[oi]|offert[ae]|preventiv[oi]|totale)\b")


def _senza_generiche(t: str) -> str:
    t = re.sub(r"\s+", " ", _GENERICHE.sub(" ", t)).strip(" -–—,;:.|()")
    return re.sub(r"(?i)^(?:(?:di|del|della|dei|da|dal|dalla|per|il|la|negozio|ditta)\s){1,4}|(?:\s(?:di|del|della|dei|da|per|al|n))$", "", t).strip(" -–—,;:.|()")


def _nome_negozio(dove: str, righe: list[str]) -> str:
    for r in righe[:30]:
        if m := re.match(r"\s{0,4}(?:da|from|mittente)\s{0,2}:\s{0,4}(.{1,200})", r, re.I):
            nome = m[1].split("<")[0].strip(" \"'")
            if nome and "@" not in nome:
                return _bel_nome(nome)
            if x := re.search(r"([\w.-]{1,60})@([\w-]{2,40})\.", m[1]):
                return _bel_nome(re.sub(r"[._-]", " ", x[1] if x[2].lower() in ("gmail", "libero", "hotmail", "outlook", "yahoo", "virgilio", "tiscali", "alice", "pec", "icloud", "live") else x[2]))
    dette = [x for r in righe[:12] if (x := r.strip()) and not _FOGLIO.match(x) and " | " not in x]
    for r in sorted(dette[:5], key=lambda r: not (r.split(" - ")[0].upper() == r.split(" - ")[0] and bool(re.search("[A-Z]{3}", r)))):   # prima una riga tutta maiuscola, poi la prima riga
        testa = re.split(r"\s[-–—]\s|\s{3,}|,|\s\|\s", r)[0]
        nome = _senza_generiche(testa)
        if _NON_UN_NOME.search(_piano(nome, 200)):   # «Prezzi IVA compresa» non e' un negozio (2/1/2027)
            continue
        if re.search(r"\b(?:p\.? ?iva|partita iva|tel\b|telefono|cell\b|via [a-z]|piazza [a-z]|www)|@|\d{6}", _piano(r, 200)) and not re.search(r"\bvia [a-z]|,", _piano(r[len(testa):], 200)):
            continue
        if re.search(r"[^\W\d_]{2}", nome) and len(nome) < 60 and len(nome.split()) < 7 and not _SALUTO.match(nome) and not _PREZZO.search(r) and not _PUNTO.match(r) and not (re.search(r"[.:!?]\s*$", r) and not re.search(r"(?i)\b(?:s\.?r\.?l|s\.?n\.?c|s\.?p\.?a|s\.?a\.?s)\.$|\b(?:prezzi|listino)\b.{1,30}:$", r)) and not _SPEDIZIONE.search(_piano(r)):
            return _bel_nome(nome)
    stelo = re.sub(r"[_-]+", " ", re.split(r"[\\/]", str(dove))[-1].rsplit(".", 1)[0]).strip()
    suo = _senza_generiche(stelo)
    return _bel_nome(suo) if re.search(r"[^\W\d_]{2}", suo) and not _NON_UN_NOME.search(_piano(suo, 200)) and not _GENERICHE.search(re.sub(r"\d", "", suo)) else f"il negozio di «{re.split(r'[/\\\\]', str(dove))[-1][:50]}»" if stelo else "Negozio"


def _nome_voce(t: str) -> str:
    t = re.sub(r"^\s*(?:[A-Z]{1,5}[-.]?\d{2,}[A-Z\d]{0,6}|\d{4,})\s+(?=\S)", "", _PUNTO.sub("", t))
    if (x := t.rpartition(":"))[2].strip() and (len(x[0].split()) > 3 or _SALUTO.match(x[0].strip())):   # «ecco i prezzi: sella»
        t = x[2]
    if _SALUTO.match(t.strip()) and "," in t:
        t = t.rpartition(",")[2]
    t = t.replace("…", " ").strip(" .:=-–—_,;|\t(*+")
    t = re.sub(r"(?i)^(?:(?:e|ed|poi|mentre|invece|anche|il|lo|la|i|gli|le|un|una)\s|l'){1,3}", "", t)
    for _ in range(3):
        t = re.sub(r"(?i)\s(?:viene|vengono|costa|costano|sta|stanno|a|ad|è|e'|sono|fa|fanno|di|da|(?:glie)?l[aeio] (?:faccio|metto|do|lascio)|prezzo|cad\.?|n\.?|pz\.?)$", "", t).strip(" .:=-–—_,;|\t(")
    return re.sub(r"\s+", " ", t)[:160]


_IN_CODA = re.compile(r"(?i)(?<!min)(?<!min\.)(?<!minimo)(?<!almeno)(?:\s?[,(]\s?|\s)(?:(\d{1,4})\s?(?:pz\.?|pezzi)|(?<!\d\s)(?<!mm\s)(?<!cm\s)[x×]\s?(\d{1,3}))\s?\)?[\s.:=–-]{0,9}$")   # non «Viti 4 x 40»
_L_UNO = re.compile(r"\b(?:l'un[oa]|cad\b\.?|cadaun\w|ciascun\w|al pezzo|a pezzo|ogni pezzo|per uno|each|a testa)")
_IN_TUTTO = re.compile(r"\b(?:in tutto|in totale|totale|complessiv\w|tutt[ie] (?:e )?(?:\d|due|tre|quattro|cinque|sei)|per tutt[ie]|il tutto)\b")


_DAVANTI = re.compile(rf"(?i)(\d{{1,3}}|{'|'.join(k for k in _CIFRE if k not in ('un', 'uno', 'una', 'one'))})(?:\s?[x×]|\s?pz\.?|\s?pezzi(?: di)?)?\s{{1,3}}(?=([^\W\d_]{{3,30}}))")


def _quanti_davanti(nome: str) -> tuple[int, str]:
    """«3 rulli» → (3, «rulli»); «2 posti», «50 cc», «12 volt» non sono quantita'."""
    m = _DAVANTI.match(nome)
    if not m or _radice(liscio(m[2])) in _UNITA or not (n := int(_CIFRE.get(m[1].lower()) or (m[1] if m[1].isdigit() else 0))):
        return 1, nome
    return n, nome[m.end():]


def _voci_di_riga(riga: str, soldi: bool) -> tuple[list[dict], str]:
    """(le voci, quello che nella riga non e' una voce: «…, spedizione 8 euro»)"""
    trovati = [(m.start(), m.end(), _soldi(m["a"] or m["b"])) for m in _PREZZO.finditer(riga)][:30]
    if not trovati and soldi and (m := _IN_FONDO.search(riga)):
        k = "a" if m["a"] else "b"
        trovati = [(m.start(k), m.end(k), _soldi(m[k]))]
    voci, da = [], 0
    for i, (inizio, fine, prezzo) in enumerate(trovati):
        mezzo, avviso, quanti_, specie = riga[da:inizio], "", 1, ""
        uno = bool(_L_UNO.search(_piano(mezzo[-60:])))
        if (m := _IN_CODA.search(mezzo[-60:])) and not _PACCO.search(_piano(mezzo)):   # «Bicchieri, 6 pezzi  euro 9,00»
            quanti_, specie, mezzo = int(m[1] or m[2]) or 1, "pezzi", mezzo[:-60] + mezzo[-60:][:m.start()]
        if voci or i:   # fra un prezzo e l'altro: la fine della voce di prima, e il nome di questa
            tagli = list(re.finditer(r"[,;.]\s|\s(?:e|ed|mentre|poi|invece)\s", mezzo + " "))
            taglio = tagli[-1] if tagli else None
            nome, avviso = (_nome_voce(mezzo[taglio.end():]), mezzo[:taglio.start()]) if taglio else ("", mezzo)
        else:
            if x := re.match(r"\s{0,8}(\d{1,3})\s?(?:[x×]|pz\.?)\s{1,3}(?=[^\W\d_])", mezzo):   # «2 x Sella € 156»
                quanti_ = int(x[1])
            nome = _nome_voce(mezzo[x.end():] if x else mezzo)
        da = fine
        if (voci or i) and not re.search(r"[^\W\d_]{3}", nome) and voci:   # due prezzi per la stessa cosa
            sua, p = voci[-1], _piano(mezzo)
            if re.search(r"\b(?:scontat\w|sconto|ora|adesso|per (?:te|lei|voi))\b", p):
                sua["prezzo"] = prezzo
            elif re.fullmatch(r"(?:a|ad|->?|→|=?>)", p) and prezzo < sua["prezzo"] and re.search(r"\bda\s{0,3}$", riga[:trovati[i - 1][0]], re.I):   # «da 60,00 euro a 52,00 euro»: vale quello di adesso (2/1/2027)
                sua["prezzo"] = prezzo
            elif sua["prezzo"] * sua.get("n", 0) == prezzo:   # «3 x rulli  5,00  15,00»: cinque l'uno
                del sua["n"], sua["specie"]
            elif not re.search(r"\b(?:invece|anziche|era|prima)\b", p) and prezzo != sua["prezzo"] and not any(sua["prezzo"] * q == prezzo for q in sua["_numeri"]):
                sua["oppure"] = prezzo
                sua["avviso"] += f" due prezzi sulla riga, {_it(sua['prezzo'])} e {_it(prezzo)}"
            continue
        if voci and avviso.strip(" ,;."):
            voci[-1]["avviso"] += " " + avviso
        numeri, taglio = [], tagli[-1] if voci and tagli else None
        for _ in range(4):   # «Sella   1   78,00   € 78,00»: le colonne di prima
            if not (m := re.search(r"(?:\s{2,}|\t)(\d{1,6}(?:[.,]\d{1,2})?)$|\s(\d{1,6}[.,]\d\d)$", nome_grezzo := (nome if numeri or voci else mezzo.rstrip(" .:=\t€")))):
                break
            numeri.append(_soldi(m[1] or m[2]))
            nome = nome_grezzo[:m.start()]
        nome = _nome_voce(nome) if numeri else nome
        if m := re.search(r"(?i)\s(?:n\.?|nr\.?|pz\.?|q\.?t[aà]\.?:?)\s?(\d{1,4})$", nome):   # «Sella n.1»
            nome, quanti_ = nome[:m.start()], int(m[1])
        if quanti_ == 1 and (davanti := _quanti_davanti(nome))[1] != nome:   # «3 rulli  euro 15,00» (2/1/2027)
            (quanti_, nome), specie = davanti, "davanti"
        intero = next((x for x in numeri if x and x != prezzo and any(x * q == prezzo for q in (*numeri, quanti_) if q and q == int(q))), None)
        if (no := _NON_UNA_VOCE.match(_piano(nome, 200)) or _LA_SPEDISCE.search(_piano(nome, 200)) or _SPEDIZIONE.search(_piano(nome, 200)) and _solo_contorno(nome)) or not re.search(r"[^\W\d_]{2}", nome) or not prezzo:
            if voci or no:
                return voci, riga[inizio - len(mezzo) + (taglio.end() if voci and taglio else 0):]
            continue
        voci.append({"nome": nome, "prezzo": intero or prezzo, "avviso": " l'uno" if uno else "", "_numeri": [x for x in numeri if x], **({"n": quanti_, "specie": specie} if specie == "davanti" or quanti_ > 1 and not intero else {})})
        if intero:
            voci[-1].pop("n", None)
    if voci and da < len(riga):
        voci[-1]["avviso"] += " " + riga[da:]
    return voci, "" if voci else riga


def _a_voce(riga: str) -> tuple[list[dict], str]:
    """«guarnizioni 23, cavo frizione 9, sella 2 posti 78»: i prezzi dettati, senza «euro». Almeno tre di fila."""
    pezzi = [p.strip() for p in re.split(r",(?!\d)|;|\.(?!\d)|:\s|\se\s", riga[:3000]) if p.strip()]
    si = {k: m for k, p in enumerate(pezzi) if len(p) < 90 and (m := re.fullmatch(r"(.{0,70}[^\W\d_]{2}.{0,12}?)\s(\d{1,5}(?:[.,]\d{1,2})?)", p)) and not _NON_UNA_VOCE.match(_piano(p))}
    if len(si) < 3 or len(si) * 3 < len(pezzi) * 2:
        return [], riga
    return [{"nome": _nome_voce(m[1]), "prezzo": _soldi(m[2]), "avviso": ""} for m in si.values() if _soldi(m[2])], ". ".join(p for k, p in enumerate(pezzi) if k not in si)


def _rifinisci(v: dict) -> dict:
    """L'avviso pulito; «+ IVA» sulla riga e' di questa voce; «(esaurito)» scritto prima del prezzo e' un avviso."""
    avviso, piano = v["avviso"], _piano(v["avviso"], 600)
    if m := re.search(r"\(([^()]{2,120})\)|\b(?:esaurit\w|non disponibil\w|usat[oaie]\b|rigenerat\w|fuori produzione)", v["nome"], re.I):
        if _NON_C_E.search(_piano(m[0])) or _LIMITA.search(_piano(m[0])):
            v["nome"], avviso = re.sub(r"\s+", " ", v["nome"][:m.start()] + " " + v["nome"][m.end():]).strip(" -,;") or v["nome"], m[0].strip("() ") + " " + avviso
    if re.search(r"\biva\b|\bvat\b|\bivat", piano):
        if _IVA_SENZA.search(piano):
            v["iva"] = Decimal(x[1]) if (x := re.search(r"(\d{1,2}) ?%", piano)) else Decimal(22)
        elif _IVA_CON.search(piano):
            v["iva"] = _ZERO
        avviso = _IVA_FRASE.sub(" ", avviso)
    avviso = re.sub(r"\s+", " ", avviso).strip(" ,;.:-–—|*")
    if m := _AL_DOPO.match(avviso):   # «euro 5,50 al litro»
        v["al"], avviso = m[1], avviso[m.end():].strip(" ,;.:-–—|*")
    elif (m := _AL_PRIMA.search(v["nome"])) and m.start() > 2:
        v["al"], v["nome"] = m[1], v["nome"][:m.start()].strip(" ,;.:(-–—")
    return {"nome": v["nome"], "prezzo": v["prezzo"], "avviso": avviso[:300], **{k: v[k] for k in ("iva", "n", "specie", "al", "oppure") if k in v}}


_A_MISURA = r"(kg|kilo|chilo|chilogrammo|quintale|etto|litro|lt|l|metro quadr(?:at)?o|metro cubo|mq|m2|m²|mc|m3|metro lineare|metro|mt|m)"
_AL_DOPO = re.compile(rf"(?i)[\s(]{{0,3}}(?:al |il |ogni |per |a |all'|l'|/ ?|x )(?:un )?{_A_MISURA}\b(?!\s?\d)\)?")
_AL_PRIMA = re.compile(rf"(?i)[\s,(]{{1,3}}(?:prezzo )?(?:al |a |all'|(?:€|euro|eur)?\s?/\s?){_A_MISURA}\)?$")


_NON_C_E = re.compile(r"\b(?:esaurit\w|(?:al momento |ora |attualmente )?non (?:e |sono |e' )?(?:piu )?(?:disponibil|in produzione|in magazzino|prodott|c'e\b(?! (?:problem|fretta))|ci sono\b(?! problem)|ordinabil)|non (?:ce )?(?:l'|ne |la |lo |le |li )?(?:ho|abbiamo|teniamo|trattiamo|tengo|facciamo)\b|fuori (?:produzione|catalogo|commercio)|terminat\w|(?:e'?|sono|ho|abbiamo|gia) finit[oaie]\b|finit[oaie] le scorte|indisponibil|out of stock|sold out|discontinued)")
_LIMITA = re.compile(r"\b(?:solo|soltanto|solamente|pero|ma|purtroppo|unic\w|tranne|usat\w|rigenerat\w|ricondizionat\w|compatibil\w|adattabil\w|difett\w{1,4}|attenzione|divers\w|non|only|used|but|due prezzi)\b")


_AL_TESTA = re.compile(rf"(?:\bal |\ba |\bper |/ ?){_A_MISURA}\b")


def _di_tabella(t: dict, fuori_: list[str]) -> list[dict]:
    """Le voci di un listino: «Codice | Articolo | Prezzo». In fuori_ le righe che non lo sono: «Spedizione | | 7,50»."""
    ruoli = [_ruolo(c) for c in t["colonne"]] or [""] * max((len(r) for r in t["righe"]), default=0)
    celle = [_colonna(t, i) for i in range(len(ruoli))]
    prezzi = [i for i, r in enumerate(ruoli) if r == "prezzo" and _di_numeri(celle[i])] or ([i for i in range(len(ruoli)) if ruoli[i] == "" and _di_numeri(celle[i])][-1:] if not t["colonne"] else [])
    nomi = [i for i, r in enumerate(ruoli) if r == "nome" and _di_parole(celle[i])] or [i for i, r in enumerate(ruoli) if r == "" and _di_parole(celle[i])][:1]
    if not prezzi or not nomi:
        return []

    def conta(i):   # se ce n'e' piu' d'uno: prima lo scontato, poi quello con l'IVA, poi il prezzo e basta; il totale della riga per ultimo
        c = _piano(t["colonne"][i], 60) if t["colonne"] else ""
        return 0 if re.search(r"scontat|promo|riservat|special|offert|sald[oi]\b", c) else 4 if re.search(r"\b(?:vecchio|pieno|barrato|precedente|prima)\b", c) else 1 if _IVA_CON.search(c) else 5 if re.search(r"total|importo", c) else 4 if "listino" in c and "prezz" not in c else 3 if _IVA_SENZA.search(c) or "netto" in c or "imponibile" in c else 2
    prezzi.sort(key=conta)
    col = {r: next((i for i, x in enumerate(ruoli) if x == r), None) for r in ("iva", "sconto", "disponibile", "quanti", "unita", "pacco")}
    pezzi = next((i for i, r in enumerate(ruoli) if r == "nome" and i not in nomi and _di_numeri(celle[i]) and "pezzi" in _piano(t["colonne"][i], 60)), None)
    punto = {i: not any("," in c for c in celle[i]) and any(re.search(r"\.(?:\d\d?|\d{4,})$", c) for c in celle[i]) for i in prezzi}
    note = [i for i, r in enumerate(ruoli) if r == "nota"]
    dettagli = [i for i in note if re.match(r"misur|color|modell|tagli|format|tip|marc|variant|dettagl|caratt|specif|size", _piano(t["colonne"][i], 60))]
    fuori = []
    for k in range(len(t["righe"])):
        i = next((i for i in prezzi if _soldi(celle[i][k], punto[i])), None)
        nome, prima = ", ".join(celle[x][k] for x in (*nomi, *dettagli) if celle[x][k]), next(filter(None, t["righe"][k]), "")
        testa = _piano(t["colonne"][i], 60) if t["colonne"] and i is not None else ""
        if sum(map(bool, t["righe"][k])) > 1 and (x := next((x for x in (prima, nome) if _NON_UNA_VOCE.match(_piano(x, 200))), None)) is not None:
            fuori_.append(f"{x} {celle[i][k]} euro" + (" IVA compresa" if _IVA_CON.search(testa) else " + IVA" if _IVA_SENZA.search(testa) else "") if i is not None else " ".join(filter(None, t["righe"][k])))
            continue
        if i is None or not re.search(r"[^\W\d_]{2}", nome):
            continue
        v = {"nome": re.sub(r"\s+", " ", nome)[:160], "prezzo": _soldi(celle[i][k], punto[i]), "avviso": "; ".join(celle[x][k] for x in note if x not in dettagli and celle[x][k])}
        if col["disponibile"] is not None and (d := _piano(celle[col["disponibile"]][k], 60)):
            v["avviso"] += "; non disponibile" if d in ("no", "0", "non", "n", "esaurito", "esaurita") else "" if re.fullmatch(r"si|s|ok|x|yes|\d{1,6}|disponibil\w{1,2}", d) else "; " + celle[col["disponibile"]][k]
        if col["sconto"] is not None and conta(i) and (sconto := celle[col["sconto"]][k]).strip("0%, "):
            quanto = Decimal(m[1].replace(",", ".")) if (m := re.fullmatch(r"-? ?(\d{1,2}(?:[.,]\d{1,2})?) ?%?", sconto.strip())) else None
            altri = {x: p for x in prezzi if (p := _soldi(celle[x][k], punto[x]))}
            tolto = {x for x, p in altri.items() for y, pieno in altri.items() if x != y and quanto and p < pieno and abs(_cent(pieno * (100 - quanto) / 100) - p) <= _CENT}   # «Prezzo 10, Sconto 50%, Netto 5»: il conto torna
            if len(tolto) == 1:
                v["prezzo"] = altri[tolto.pop()]
            else:
                v["avviso"] += f"; sconto {sconto}, ma non si sa se gia' tolto"
                if quanto:
                    v["oppure"] = _cent(v["prezzo"] * (100 - quanto) / 100)
        q = _quante(celle[col["quanti"]][k] or "1") if col["quanti"] is not None else None
        if q and q != 1 and q == int(q):
            v |= {"n": int(q), "specie": "importo" if conta(i) == 5 else "colonna"}   # «Quantita' 3, Importo 15,00»: 15 e' di tutti e tre
        elif col["quanti"] is None and pezzi is not None and (q := _quante(celle[pezzi][k] or "1")) and q != 1 and q == int(q):
            v |= {"n": int(q), "specie": "pezzi"}
        elif col["quanti"] is None and (davanti := _quanti_davanti(v["nome"]))[1] != v["nome"]:
            v["n"], v["nome"], v["specie"] = *davanti, "davanti"
        if col["pacco"] is not None and (pacco := _piano(celle[col["pacco"]][k], 60)):   # «Viti | 10 pz | 4,00», sotto «Confezione»
            if m := re.fullmatch(r"(?:da |x ?)?(\d{1,4})(?: ?(?:pz\.?|pezzi))?", pacco):
                v["avviso"] = (f"(confezione da {m[1]}) " if int(m[1]) > 1 else "") + v["avviso"]
            elif re.search(rf"\d ?{_MISURA}$", pacco):
                v["nome"] += ", " + pacco
            elif _PACCO.search(pacco):
                v["avviso"] = f"({pacco}) " + v["avviso"]
        if (m := _AL_TESTA.search(testa)) or col["unita"] is not None and (m := re.fullmatch(_A_MISURA + "|(metri|litri|chili)", _piano(celle[col["unita"]][k], 30))):
            v["avviso"] = f"al {m[1] or dict(metri='metro', litri='litro', chili='kg')[m[2]]} " + v["avviso"]
        v = _rifinisci(v)
        if _IVA_CON.search(testa):
            v["iva"] = _ZERO
        elif (m := re.search(r"\d{1,2}", celle[col["iva"]][k]) if col["iva"] is not None else None) and int(m[0]) in (4, 5, 10, 22):
            v["iva"] = Decimal(m[0])
        elif _IVA_SENZA.search(testa):
            v["iva"] = Decimal(m[1]) if (m := re.search(r"(\d{1,2}) ?%", testa)) else Decimal(22)
        fuori.append(v)
    return fuori


def _frasi(righe: list[str]) -> list[str]:
    """Le frasi fuori dalle voci; un PDF va a capo a meta' frase: se la riga dopo comincia minuscola e' la stessa."""
    unite, lunga = [], False
    for r in righe:
        r = r.strip()[:1500]
        if r and lunga and r[0].islower() and unite[-1][-1] not in ".;:!?" and len(unite[-1]) < 1500:
            unite[-1] += " " + r
        else:
            unite.append(r)
        lunga = len(r) > 34
    return [f for r in unite if r for f in re.split(r"(?<=[.;!?])\s{1,3}(?=\D)|(?<=[^\d][.;!?])\s{1,3}", r) if f.strip()][:3000]


def _iva_detta(frasi: list[str], altro: list[str]) -> tuple[Decimal | None, str]:
    """(l'IVA della merce, e quella della spedizione: "con", "senza", "")."""
    merce, sped, quanta = [], "", None
    for f in frasi:
        p = _PARTITA_IVA.sub(" ", _piano(f, 1500))
        if m := _AGGIUNGI.search(p):
            quanta = quanta or Decimal(m[1])
        if not re.search(r"\b(?:iva|vat|ivat\w)\b", p):
            continue
        if re.match(r"(?:\+ ?)?iva\b", p) and (_PREZZO.search(f) or re.search(r"\d[.,]\d\d\s*$", f)) and not _IVA_CON.search(p):   # «IVA 22%   euro 53,68» in fondo a un preventivo
            merce.append("senza")
            quanta = quanta or (Decimal(m[1]) if (m := re.search(r"(\d{1,2}) ?%", p)) else None)
            continue
        for m in [*_IVA_SENZA.finditer(p), *(() if _IVA_SENZA.search(p) and len(re.findall(r"\b(?:iva|vat)\b", p)) < 2 else _IVA_CON.finditer(p))][:6]:
            come = "senza" if m.re is _IVA_SENZA else "con"
            if come == "con" and any(x.start() < m.end() and m.start() < x.end() for x in _IVA_SENZA.finditer(p)):
                continue
            di_chi = [(x.start(), "s" if _SPEDIZIONE.match(x[0]) else "t" if x[0].startswith("total") else "m") for x in re.finditer(r"\b(?:spedizion\w|trasport\w|consegna|corriere|total[ei]\b|prezz[oi]\b|listino|merce|articoli|pezzi|import[oi]\b|(?<!in )tutt[oie]\b)", p)]
            prima = [x for x in di_chi if x[0] <= m.start()] or [x for x in di_chi[:1] if "," not in p[m.end():x[0]]]   # «IVA compresa, consegna 20 euro»: e' l'IVA della merce
            suo = prima[-1][1] if prima else "m"
            if suo == "s":
                sped = come
                if len(prima) > 1 and prima[-2][1] == "m" and re.search(r"\be\b|,", p[prima[-2][0]:prima[-1][0]]) and not re.search(r"\d", p[prima[-2][0]:prima[-1][0]]):   # «prezzi e spedizione IVA compresa»
                    merce.append(come)
            elif suo == "m":
                merce.append(come)
                if come == "con" and re.search(r"(?<!in )\btutt[oie]\b", p) or any(x[1] == "s" for x in di_chi) and not re.search(r"\d", p):
                    sped = sped or come
            if come == "senza" and not quanta and (x := re.search(r"(\d{1,2}) ?%", p)):
                quanta = Decimal(x[1])
    if not merce:
        return None, sped
    if len(set(merce)) > 1:
        altro.append("sull'IVA dice due cose diverse")
        return None, sped
    if merce[0] == "con":
        return _ZERO, sped
    if not quanta:
        altro.append("dice che l'IVA va aggiunta ma non quanta: contata al 22%")
    return quanta or Decimal(22), sped


def _spedizione_detta(frasi: list[str], altro: list[str]) -> tuple[Decimal | None, Decimal | None, bool]:
    """(quanto costa, da quanto e' gratis, «oltre» e non «da»)"""
    costo, soglia, oltre, zero = None, None, False, False
    for i, f in enumerate(frasi):
        p = _piano(_IVA_FRASE.sub(" ", f), 1500)
        if not _SPEDIZIONE.search(p) and not (i and _SPEDIZIONE.search(_piano(frasi[i - 1], 1500)) and _SOGLIA.search(p) and _GRATIS.search(p)):   # «Spedizione 9,90. Gratis da 150 euro»
            continue
        if re.search(r"\britir\w{1,4}\b", p) and not re.search(r"\bspedi", p):
            senza = [x for x in re.split(r"[;(]|,(?!\d)|\s(?:o|oppure|mentre|invece)\s", f) if not re.search(r"(?i)\britir", x) and _SPEDIZIONE.search(_piano(x, 600)) and _PREZZO.search(x)]
            if not senza:
                continue
            altro.append(f"si puo' anche ritirare in negozio («{f.strip()[:120]}»): contata la consegna, e se passa lui a ritirare non la paga")   # «Ritiro in negozio gratis, consegna a domicilio 15 euro»
            p = _piano(_IVA_FRASE.sub(" ", senza[0]), 1500)
        gratis, tagli = bool(_GRATIS.search(p)), []
        for m in _SOGLIA.finditer(p):
            tagli.append(m.span())
            if gratis and soglia is None and (x := _soldi(m[2])) and (m[1] != "sotto" or re.search(r"\b(?:sopra|oltre|poi|altrimenti)\b.{0,15}\b(?:grati|free)", p[m.end():])):
                soglia, oltre = x, m[1] in ("oltre", "sopra", "piu di", "fino a", "over", "above") or m[1].startswith("super")
        resto = p
        for a, b in reversed(tagli):
            resto = resto[:a] + " ~ " + resto[b:]
        if re.search(r"\b(?:sotto|altrimenti|se no|per (?:ordini|importi) inferior)", resto) and not tagli:
            resto = p
        soldi = [x for m in _PREZZO.finditer(resto) if (x := _soldi(m["a"] or m["b"])) is not None]
        if not soldi and _SPEDIZIONE.search(resto):
            nude = re.finditer(rf"(?<![\w.,/~])({_NUM})(?![\w/%]|[.,]\d| ?(?:%|giorn|or[ae]\b|kg|settiman|pezz|coll[io]|lavorativ|[-/]))", resto)
            soldi = [x for m in nude if (x := _soldi(m[1])) is not None and (re.search(r"[.,]\d", m[1]) or x < 100)][:1]
        if soldi:
            if costo is None:
                costo = soldi[0]
                if re.search(r"\b(?:a|al|per|ogni|per ogni|cad\w{0,5}) ?(?:pezz|coll[io]|articol|kg|chil|pacc)", resto):
                    altro.append(f"la spedizione non e' una sola per tutto («{f.strip()[:120]}»): contata una volta")
                elif len(set(soldi)) > 1:
                    altro.append(f"dice piu' di un prezzo per la spedizione («{f.strip()[:160]}»): contato il primo")
            elif soldi[0] != costo:
                altro.append(f"dice piu' di un prezzo per la spedizione: contati {_it(costo)} euro")
        elif gratis and not tagli:
            zero = True
    if zero and costo is None and soglia is None:
        costo = _ZERO
    return costo, soglia, oltre


_E_UN_TOTALE = re.compile(r"(?:il |la )?(?:sub ?-?total|total|tot\b|imponibile|somma\b|importo|in tutto|netto a|merce\b)(?![^\d]{0,12}\biva \d)")


def _di_uno_o_di_tutti(voci: list[dict], fuori: list[str], iva: Decimal | None, spedizione: Decimal | None) -> None:
    """«3 rulli  euro 15,00»: quindici l'uno, o tutti e tre? Lo dice la riga («l'uno», «in tutto»), o il totale in fondo all'offerta. Se no e' un dubbio, e si dice (2/1/2027).
    Alla fine: "per" = il prezzo e' di tutti e n; "n" = non si sa; niente = e' di uno."""
    scritti = [v for v in voci if "n" in v]
    if not scritti:
        return
    davanti = [v["n"] for v in scritti if v["specie"] == "davanti"]
    in_fila = len(davanti) > 2 and (davanti == list(range(1, len(davanti) + 1)) or len(davanti) == len(voci) and all(a < b for a, b in zip(davanti, davanti[1:])))   # «1 Rullo, 2 Pennello, 3 Secchio», o i codici: numera le righe
    somme = [x for r in fuori if _E_UN_TOTALE.match(_piano(r, 300)) for m in [*_PREZZO.finditer(r[:300])][-1:] or ([_IN_FONDO.search(r[:300])] if _IN_FONDO.search(r[:300]) else []) if (x := _soldi(m["a"] or m["b"]))]

    def torna(merce: Decimal) -> bool:
        con = {merce, *({_ivato(merce, iva)} if iva else ())}
        return any(abs(x - y) <= (Decimal("0.05") if iva else _ZERO) for x in somme for c in con for y in (c, c + (spedizione or _ZERO)))
    di_tutti = torna(sum((v["prezzo"] for v in voci), _ZERO))
    di_uno = torna(sum((v["prezzo"] * v.get("n", 1) for v in voci), _ZERO))
    unitari = any(re.search(r"\bprezz\w (?:unitari\w?\b|al pezzo|per pezzo|cadaun\w|cad\b|l'uno)", _piano(r, 300)) for r in fuori)
    for v in scritti:
        n, specie, p = v.pop("n"), v.pop("specie"), _piano(v["avviso"])
        if n < 2 or _L_UNO.search(p) or unitari or di_uno and not di_tutti:
            continue
        if specie == "importo" or _IN_TUTTO.search(p) or di_tutti and not di_uno and not in_fila:
            v["per"], v["avviso"] = n, _IN_TUTTO.sub(" ", v["avviso"]).strip(" ,;.")
            v |= {"pezzi": True} if specie == "pezzi" else {}
        elif specie != "colonna":
            v |= {"n": n, **({"pezzi": True} if specie == "pezzi" else {"in_fila": True} if in_fila else {})}
            v["avviso"] = (v["avviso"] + _non_si_sa(n)).strip() if not in_fila else v["avviso"]


def _non_si_sa(n: int) -> str:
    return f" ma sulla riga c'e' scritto n. {n}, e non si sa se il prezzo e' di uno"


def offerta(dove: str, testo: str) -> dict | None:
    """Un negozio: {"negozio", "voci": [{"nome", "prezzo", "avviso"}], "iva", "spedizione" (com'e' da pagare), "gratis_da"}; in piu' "oltre", "minimo", "altro" (quello che non si sa contare), "testa". None = nessun prezzo."""
    tutte = _righe(testo)
    for righe in ([r for r in tutte if not r.lstrip().startswith(">")], tutte):   # in una mail le righe con «>» sono quelle della domanda
        tabelle, sciolte = _tabelle(righe)
        soldi = bool(_PARLA_DI_SOLDI.search("\n".join(righe)))
        voci, fuori = [], []
        for t in tabelle:
            voci += _di_tabella(t, fuori)
            fuori += [" ".join(c for c in r if c) for r in t["righe"] if sum(map(bool, r)) == 1]
        ultima = None
        sciolte = [x[:1000] for r in sciolte for x in _a_frasi(r)][:6000]   # una mail tutta in un paragrafo: una frase alla volta
        for k, riga in enumerate(sciolte):
            if _TESTA_MAIL.match(riga) and k < 40 or not riga.strip():
                ultima = None if not riga.strip() else ultima
                continue
            sue, resto = _voci_di_riga(riga, soldi)
            if not sue and ultima and re.fullmatch(rf"\s*(?:€|euro)?\s*{_NUM}\s*(?:€|euro)?\s*", riga, re.I) and isinstance(ultima, str):   # il nome su una riga e il prezzo su quella sotto
                sue, resto = _voci_di_riga(ultima + "   " + riga.strip(), soldi)
                if sue and fuori and fuori[-1] == ultima:
                    fuori.pop()
            if sue:
                voci += sue
                ultima = sue[-1]
                fuori += [resto] if resto.strip() else []
            elif isinstance(ultima, dict) and re.match(r"\s{0,12}\(|\s{3,}[a-z*]", riga) and not _PREZZO.search(riga):   # sotto alla voce: «   (solo quella della 50)»
                ultima["avviso"] += " " + riga.strip()
            else:
                fuori.append(riga)
                ultima = riga if re.search(r"[^\W\d_]{3}", riga) and len(riga) < 120 else None
        if len(voci) > 1 and not any(_PREZZO.search(r) for r in sciolte):   # «sella 65» in mezzo a «faro: 30»: puo' essere il prezzo, e «marmitta 125» no
            for r in [r for r in fuori if (m := re.fullmatch(r"\s{0,6}([^\d\n]{3,60}) (\d{1,4}(?:[.,]\d{1,2})?)\s{0,3}", r)) and not _NON_UNA_VOCE.match(_piano(m[1])) and not _GENERICHE.search(r)]:
                m = re.fullmatch(r"\s{0,6}(.{3,60}) (\d{1,4}(?:[.,]\d{1,2})?)\s{0,3}", r)
                voci.append({"nome": _nome_voce(m[1]), "prezzo": _soldi(m[2]) or _ZERO, "avviso": f"ma non si capisce se {m[2]} e' il prezzo"})
                fuori.remove(r)
            voci = [v for v in voci if v["prezzo"]]
        dettati = False
        if not voci:
            for r in [r for r in fuori if r.count(",") + r.count(";") > 1]:
                sue, resto = _a_voce(r)
                if sue:
                    voci, dettati = voci + sue, True
                    fuori[fuori.index(r)] = resto
        if voci:
            break
    else:
        return None
    frasi, altro = _frasi(fuori), ["scrive i numeri senza «euro»: li ho presi per prezzi"] if dettati else []
    voci = [_rifinisci(v) if "_numeri" in v else v for v in voci][:5000]
    _avvisi_sparsi(voci, frasi)
    iva, iva_sped = _iva_detta(frasi, altro)
    sue = {v.get("iva") for v in voci}
    if iva is None and len(sue) == 1 and None not in sue:   # «7 euro + IVA» su ogni riga
        iva = sue.pop()
    spedizione, gratis_da, oltre = _spedizione_detta(frasi, altro)
    if spedizione and iva_sped == "senza":
        spedizione = _ivato(spedizione, iva or Decimal(22))
    _di_uno_o_di_tutti(voci, fuori, iva, spedizione)
    minimo = next((_soldi(m[1]) for f in frasi if (m := _MINIMO.search(_piano(f, 1500)))), None)
    for f in frasi:
        p = _piano(f, 1500)
        if _ALTRO.search(p) and not (_GRATIS.search(p) and _SPEDIZIONE.search(p)) and not re.match(r"(?:spese (?:di )?)?(?:imball\w{1,5} (?:e|\+) (?:trasport|spediz|consegn)|(?:trasport|spediz|consegn)\w{1,5} (?:e|\+) imball)", p) and len(altro) < 6:
            altro.append(f"dice anche «{f.strip()[:160]}»: non e' nel conto")
    intestazione = {*fuori, *(r for r in tutte[:40] if _TESTA_MAIL.match(r) or _FOGLIO.match(r))}
    testa = " ".join(x for x in (re.split(r"[\\/]", str(dove))[-1].rsplit(".", 1)[0], *(r.strip()[:200] for r in fuori[:6])) if x)
    return {"negozio": _nome_negozio(dove, [r for r in tutte if r in intestazione]), "voci": voci, "iva": iva, "spedizione": spedizione, "gratis_da": gratis_da, "oltre": oltre, "minimo": minimo, "iva_spedizione": iva_sped, "altro": altro, "testa": testa[:800]}


def _avvisi_sparsi(voci: list[dict], frasi: list[str]) -> None:
    """«La marmitta purtroppo e' solo quella della 50», scritto sotto all'elenco: e' un avviso della marmitta."""
    attente = [(f, set(_parole(f))) for f in frasi[:400] if _ATTENTO.search(_piano(f, 600)) and len(f) < 400]
    if not attente:
        return
    per_testa: dict[str, list[tuple[dict, set]]] = {}
    for v in voci:
        if (pp := _parole(v["nome"])) and (testa := _testa(pp)):
            per_testa.setdefault(testa, []).append((v, set(pp)))
    for f, parole in attente:
        for testa in parole & per_testa.keys():
            sue = per_testa[testa]
            for v, pp in sue:
                if (len(sue) == 1 or pp <= parole) and f.strip() not in v["avviso"]:
                    v["avviso"] = (v["avviso"] + " " + f.strip()).strip()[:400]


# ---- quale voce e' quale cosa
_VUOTISSIME = frozenset("il lo la i gli le l un uno una di d del dello della dei degli delle dell a al allo alla ai agli alle all da dal dallo dalla dai dalle dall in nel nello nella nei nelle nell con col su sul sulla sulle per tra fra e ed o od ha ho quella quello quelle quelli questo questa che tipo cm2 euro eur the of for and".split())
_SINONIMI = {"davanti": "davanti", "anteriore": "davanti", "anteriori": "davanti", "avanti": "davanti", "frontale": "davanti", "dietro": "dietro", "posteriore": "dietro", "posteriori": "dietro", "retro": "dietro",
             "destro": "dx", "destra": "dx", "destri": "dx", "destre": "dx", "dx": "dx", "sinistro": "sx", "sinistra": "sx", "sinistri": "sx", "sinistre": "sx", "sx": "sx",
             "serie": "serie", "kit": "serie", "set": "serie", "sopra": "sopra", "superiore": "sopra", "superiori": "sopra", "sotto": "sotto", "inferiore": "sotto", "inferiori": "sotto"}
_CONTRARI = [frozenset(x.split()) for x in ("davanti dietro", "dx sx", "sopra sotto", "intern estern", "maschi femmin", "uom donn", "grand piccol", "lung cort", "central lateral", "cald fredd", "manual elettric", "nuov usat", "benzin diesel")]
_COLORI = frozenset("ner bianc ross blu verd giall grig marron azzurr aranci rosa viol beig oro argent cromat crem bordeaux trasparent".split())
_MATERIE = frozenset("legn ferr acciai plastic allumin otton ram gomm pell vetr ghis inox coton lan zincat pvc ceramic marm".split())
_UNITA = frozenset("mm cm m mt metr litr l lt ml kg g gr w watt v volt a ah amper post pollic dent for pezz pz person port ant vi pol ann giorn settiman or mes gir grad cavall strat piazz tasch casset bar gb tb hz euro x minut lavorativ mq mc".split())
_UGUALI = {"mt": "m", "metr": "m", "gr": "g", "lt": "l", "litr": "l", "watt": "w", "volt": "v", "amper": "a"}
_VALE = {"mm": ("lungo", 1), "cm": ("lungo", 10), "m": ("lungo", 1000), "g": ("pesa", 1), "kg": ("pesa", 1000), "ml": ("tiene", 1), "l": ("tiene", 1000), "mq": ("copre", 1), "mc": ("riempie", 1)}
_IN_LISTINO = {"kg": "kg", "kilo": "kg", "chilo": "kg", "chilogrammo": "kg", "litro": "l", "lt": "l", "l": "l", "metro": "m", "mt": "m", "m": "m", "metro lineare": "m", "mq": "mq", "m2": "mq", "m²": "mq", "metro quadro": "mq", "metro quadrato": "mq", "mc": "mc", "m3": "mc", "metro cubo": "mc"}
_TEMPI_E_PEZZI = frozenset("ann giorn settiman or mes pezz pz euro minut lavorativ x".split())
_RIEMPITIVE = frozenset("serie complet coppi pai grupp confezion original nuov special tutt compres standard".split())
_INNOCUE = _RIEMPITIVE | frozenset("disponibil pront conseg consegn subit magazzin garanzi cad cadaun ciascun uno pezz pz inclus ottim qualit richiest circ già gi spediz spedizion prezz final finit vost lei voi car".split())


def _radice(p: str) -> str:
    """«guarnizioni», «guarnizione», «guarnizzioni» → guarnizion; «dischi», «disco» → disc"""
    if p in _SINONIMI:
        return _SINONIMI[p]
    if p in _CIFRE and p not in ("un", "uno", "una", "one"):
        return str(_CIFRE[p])
    corta = p.rstrip("aeiou")
    corta = corta if len(corta) > 1 else p
    corta = corta[:-1] if len(corta) > 3 and corta.endswith("h") else corta
    return re.sub(r"([a-z])\1", r"\1", corta) if len(corta) > 5 else corta


def _pezzi(testo: str) -> list[str]:
    """Le parole e i segni, in ordine; «biposto» = «2 posti», «ant.» = anteriore."""
    t = liscio(str(testo or "")[:600]).replace("’", "'")
    t = re.sub(r"\bant\.(?!\w)", "anteriore ", re.sub(r"\bpost\.(?!\w)", "posteriore ", t))
    t = re.sub(r"\bbipost[oi]\b", "2 posti", re.sub(r"\bmonopost[oi]\b", "1 posto", t))
    return re.findall(r"[a-z]{1,5}-?\d{3,}[a-z]?|\d+(?:[.,]\d+)?|[a-z]+\b(?:\.(?=\s?[a-z(]))?|[,;.:()/]", t)


def _parole(testo: str) -> list[str]:
    fuori = []
    for p in _pezzi(testo):
        nuda = p.rstrip(".")
        if not nuda or not nuda[-1].isalnum() or nuda in _VUOTISSIME:
            continue
        fuori.append(nuda.replace(",", ".") if nuda[0].isdigit() else nuda if nuda[-1].isdigit() or re.search(r"\d", nuda) else _radice(nuda))
    return fuori


def _testa(parole: list[str]) -> str:
    """La parola che dice che cos'e': «serie guarnizioni motore» → guarnizioni"""
    return next((p for i, p in enumerate(parole) if p not in _RIEMPITIVE and not re.search(r"\d", p) and not (i and parole[i - 1][0].isdigit() and (p in _VALE or p in _UGUALI))), "")


def _misure(testo: str) -> tuple[dict[str, set[str]], set[str]]:
    """({unita': {numeri}}, i numeri nudi): «due posti, 10 mm, quella della 125» → {post: {2}, mm: {10}}, {125}"""
    con, nudi, pp = {}, set(), _pezzi(testo)
    for i, p in enumerate(pp):
        n = p.replace(",", ".") if p[0].isdigit() else str(_CIFRE[p]) if p in _CIFRE else ""
        if not n:
            continue
        dopo = _radice(pp[i + 1].rstrip(".")) if i + 1 < len(pp) and pp[i + 1][0].isalpha() else ""
        if dopo in _UNITA and not (dopo == "a" and pp[i + 1] == "a"):
            con.setdefault(_UGUALI.get(dopo, dopo), set()).add(n)
        elif p[0].isdigit() and not re.fullmatch(r"(?:19|20)\d\d", n):
            nudi.add(n)
    return con, nudi


_NEGA = re.compile(r"\b(?:non|no|niente|mai|tranne|esclus\w|divers\w|sbagliat\w|incompatibil\w|evita\w{0,3})\b")


def _nota_divisa(nota: str) -> tuple[str, set[str]]:
    """(quello che vuole, le parole che non vuole): «quella della 125, la 50 ha l'attacco diverso e non monta» → («quella della 125», {50})"""
    t = re.sub(r"\bnon (?:e'?|sono|va bene|vanno bene|voglio) (?=quell|la |il |per )", "non ", _piano(nota, 400))
    t = re.sub(r"\b(?=(?:non|no) (?:quell|la |il |lo |le |in |di |del|con ))|(?<!non )(?<!no )\b(?=(?:la|il|quell[ao] (?:da|del|della)) \d)", ";", t)
    vuole_, vietate = [], set()
    for c in re.split(r"[,;:()]|\. |\b(?:ma|pero|perche|invece|altrimenti)\b", t):
        if not _NEGA.search(c):
            vuole_.append(c)
            continue
        pp = set(_parole(c))
        vietate |= {p for p in pp if re.fullmatch(r"\d+(?:\.\d+)?", p) and not p.startswith(("19", "20")) or p in _COLORI or p in _MATERIE or any(p in x for x in _CONTRARI)}
        if m := re.search(r"\b(?:non|no|niente|tranne|evita\w{0,3}) (?:quell\w{1,2} )?(?:(?:la|il|lo|le|in|di|del|della|con)\b )?(\w{3,20})(?: (\w{4,20}))?", c):
            vietate |= {_radice(x) for x in m.groups() if x and x not in _VUOTISSIME and not re.match(r"mont|va\b|vann|import|interess|urgen|funzion|bene|serv|pass|attacc|ho\b|e\b|trov|so\b", x)}
    chiesto = " , ".join(vuole_)
    return chiesto, vietate - set(_parole(chiesto))


def _contrario(voluto: str, vietate: set[str], offerto: str, avviso: bool = False) -> bool:
    """Quello che il negozio scrive e' un'altra cosa: «un posto» e ne vuole due, «rossa» e la vuole nera, «quella della 50»."""
    a, b = set(_parole(voluto)), set(_parole(offerto))
    if vietate & b:
        return True
    (con_a, nudi_a), (con_b, nudi_b) = _misure(voluto), _misure(offerto)
    uguali = {cosa for cosa, _n in _valgono(con_a) & _valgono(con_b)}
    for u in con_a.keys() - _TEMPI_E_PEZZI:
        if u in _VALE and _VALE[u][0] in uguali:
            continue
        if u in con_b and not con_a[u] & con_b[u] or u in _VALE and any(x != u and _VALE.get(x, "")[:1] == _VALE[u][:1] and con_a[u] & con_b[x] for x in con_b):
            return True
    if nudi_a and nudi_b and not nudi_a & nudi_b and (not avviso or re.search(r"\b(?:sol[oa]|soltanto|quell[ao]|per (?:la|il)|unic[ao])\b", _piano(offerto))):
        return True
    if any((a & g) and (b & g) and not a & b & g for g in (_COLORI, _MATERIE)):
        return True
    return any(len(a & g) == 1 and (b & g) and not a & b & g for g in _CONTRARI)


def _avviso(voluto: str, vietate: set[str], note: set[str], avviso: str) -> str:
    """"" va bene, "no" non c'e' o e' un'altra cosa, "fuori" un dubbio che lo tiene fuori dal conto, "dentro" un dubbio da dire"""
    if not avviso.strip():
        return ""
    p = _piano(avviso, 600)
    suo, non_suo = _nota_divisa(avviso)   # «non e' quella della 50» non e' «quella della 50»
    if _NON_C_E.search(p) or non_suo & set(_parole(voluto)) or _contrario(voluto, vietate, suo, True):
        return "no"
    spiegata = non_suo and non_suo <= vietate
    resto = {x for x in _parole(suo if spiegata else avviso) if x not in note and x not in _INNOCUE and len(x) > 1}
    nega = not spiegata and re.search(r"\b(?:non|senza)\b", p)
    if not resto and not nega or not (resto - {"pero", "per", "ma", "sol", "soltant"}) and not nega:
        return ""
    return "fuori" if _LIMITA.search(p) else "dentro"


_NON_MISURA = r"(?!\d|[.,x×/]\d|\s?(?:mm|cm|m|mt|metr[oi]|litr[oi]|l|lt|ml|kg|chil[oi]|g|gr|grammi|w|watt|v|volt|a|cc|post[oi]|moduli|vie|strati|%)(?![a-z]))"
_PACCO = re.compile(r"\b(?:conf\b\.?|confezion[ei]\b|scatol[ae]\b|pacc(?:o|hi|hett[oi])\b|pack\b|multipack\b|blister\b|bust[ae]\b|sacchett[oi]\b|set\b|carton[ei]\b|coppi[ae]\b|pai[oa]\b|dozzin[ae]\b)")
_PACCO_DA = re.compile(rf"(?:\b(?:conf\b\.?|confezion[ei]|scatol[ae]|pacc(?:o|hi|hett[oi])|pack|multipack|blister|bust[ae]|sacchett[oi]|set|carton[ei])(?:\s[a-z']{{1,15}}){{0,4}}[\sx×.]{{0,3}}(\d{{1,4}})(?:\s?(?:pz\b\.?|pezzi\b))?{_NON_MISURA})|\b(?:la |il |al |alla |a )?(coppia|paio|dozzina)\b")
_OGNI_TANTI = re.compile(rf"[\s(]{{0,3}}(?:per|ogni|/|x)\s?(\d{{1,4}})(?:\s?(?:pz\b\.?|pezzi\b))?{_NON_MISURA}")
_A_PAROLE = re.compile(rf"\b(da|di) ({'|'.join(k for k in _CIFRE if k not in ('un', 'uno', 'una', 'one'))})\b(?! \d)")
_TANTI_PER = re.compile(r"[\s,(](\d{1,3}) (?:per|a|x)$")   # «Rullo 2 per 9,00 euro»


def _pacco(nome: str, avviso: str = "") -> tuple[int, str]:
    """(quanti ce ne sono dentro, il nome senza quella parte): «Viti, confezione da 10» → (10, «viti»). 0 = a confezione, ma non dice di quanti; 1 = sciolte."""
    p, a = (_A_PAROLE.sub(lambda m: f"{m[1]} {_CIFRE[m[2]]}", _piano(x, 300)) if _PACCO.search(_piano(x, 300)) else _piano(x, 300) for x in (nome, avviso))
    for testo in (p, a):
        if m := _PACCO_DA.search(testo):
            n = int(m[1]) if m[1] else 12 if m[2] == "dozzina" else 2
            resto = re.sub(r"^\W{0,3}(?:di|da) ", "", (p[:m.start()].rstrip(" ,(") + " " + p[m.end():].lstrip(" ),")).strip()) if testo is p else p
            if not re.search(r"[a-z]{3}", resto):   # «scatola di viti da 100»: le viti sono in mezzo
                resto = re.sub(r"^\S{1,12} (?:(?:di|da) )?|(?: da)? ?\d.{0,12}$", "", m[0]).strip()
            return max(n, 1), resto if re.search(r"[a-z]{3}", resto) else p
    if m := _OGNI_TANTI.match(a) or _TANTI_PER.search(p):
        return max(int(m[1]), 1), p if m.string is a else p[:m.start()]
    return (0 if re.search(r"\b(?:conf\b|confezion|scatol|pacc|blister|bust|sacchett)", p + " | " + a) else 1), p


def _quanto_serve(voluto: str, unita: str) -> Decimal | None:
    """Quanti kg, litri, metri ce ne vogliono, se la lista lo dice una volta sola: «Cemento 25 kg» → 25. I metri solo se sono metri: 15 mm e' il diametro."""
    con = _misure(re.sub(r"(?i)\b(\d{1,3}) ?ett[oi]\b", lambda m: f"{int(m[1]) * 100} g", voluto))[0]
    cosa, vale = _VALE[unita]
    detti = {Decimal(n) * _VALE[u][1] / vale for u, nn in con.items() if u in _VALE and _VALE[u][0] == cosa and (cosa != "lungo" or u == "m") for n in nn}
    return detti.pop() if len(detti) == 1 else None


def per_lui(cosa: dict, voluto: str, voce: dict) -> tuple[dict, str, list | None]:
    """(la voce col prezzo e quante ne servono a lui, il dubbio, le letture possibili). In piu' nella voce: "quante" (quante confezioni), "confezione", "come" (detto a parole).
    «Viti, confezione da 10 euro 4,00» e ne servono 10: 4 euro, e non 40. «euro 5,50 al litro» e ne servono 5 litri: 27,50 (2/1/2027). Le letture: [(se…, la voce letta cosi')]; [] = non si sa fare nessun conto."""
    q, prezzo, avviso = cosa.get("quanti") or 1, voce["prezzo"], voce.get("avviso") or ""
    su = lambda x: int(x.to_integral_value(ROUND_CEILING))  # noqa: E731
    if al := voce.get("al"):
        unita, volte = ("kg", Decimal(100)) if al.lower() == "quintale" else ("kg", Decimal("0.1")) if al.lower() == "etto" else (_IN_LISTINO.get(al.lower(), ""), Decimal(1))
        serve, suo = _quanto_serve(voluto, unita), _quanto_serve(voce["nome"] + " , " + avviso, unita)
        if not serve and suo and unita in ("kg", "l"):   # «Cemento, sacco da 25 kg, 0,40 al kg»: un sacco
            serve = suo
        if not serve or suo and unita in ("m", "mq", "mc"):   # «Rete 1,5 m, 4 euro al metro»: 1,5 puo' essere l'altezza
            return voce, f"ha «{voce['nome']}» a {_it(prezzo)} euro al {al.lower()}, e non si sa quanto ne serve", []
        detto = str(serve.normalize() if serve != int(serve) else int(serve)).replace(".", ",")
        return {**voce, "prezzo": prezzo * serve / volte, "come": f"({_it(prezzo)} al {al.lower()}, per {detto} {unita})"}, "", None
    dentro, _nome = _pacco(voce["nome"], avviso)
    n, per = voce.get("n", 1), voce.get("per", 1)
    if _PACCO.search(_piano(voluto, 300)):   # le confezioni le ha scritte lui: «2 confezioni da 10 viti»
        sue = _pacco(voluto)[0]
        if sue > 1 and dentro > 1 and sue != dentro:
            return {**voce, "quante": su(Decimal(q * sue) / dentro), "confezione": dentro, "come": f"la confezione da {dentro}"}, "", None
        if sue > 1 and dentro == 1 and not _PACCO.search(_piano(voce["nome"] + " " + avviso, 600)):
            sciolte = {**voce, "quante": q * sue}
            return (sciolte, "", None) if _L_UNO.search(_piano(avviso)) else (voce, f"ha «{voce['nome']}» a {_it(prezzo)}, e non dice se e' il prezzo di uno o della confezione da {sue}", [("se e' di uno", sciolte), ("se e' della confezione", voce)])
    elif dentro > 1 and q != 1:
        intere = su(Decimal(q) / dentro)
        presa = {**voce, "quante": intere, "confezione": dentro, "come": f"la confezione da {dentro}"}
        if _L_UNO.search(_piano(avviso)):
            return voce, f"ha «{voce['nome']}» a {_it(prezzo)} «{avviso[:40]}», e non si capisce se e' il prezzo di uno o della confezione da {dentro}", [("se e' della confezione", presa), ("se e' di uno", {**voce, "quante": intere * dentro})]
        return presa, "", None
    elif dentro == 0 and q != 1 and not _L_UNO.search(_piano(avviso)):
        return voce, f"ha «{voce['nome']}» a confezione, e non dice quanti ce ne sono dentro", []
    if per > 1:
        return _di_tutti(voce, per, q), "", None
    if n > 1 and not (voce.get("pezzi") and q == 1) and not (voce.get("in_fila") and q != n):
        return voce, f"scrive «{f'{voce['nome']}, {n} pezzi' if voce.get('pezzi') else f'{n} {voce['nome']}'}» a {_it(prezzo)}, e non dice se e' il prezzo di uno o di tutti e {n}", [(f"se e' di tutti e {n}", _di_tutti(voce, n, q)), ("se e' di uno", voce)]
    return voce, "", None


def _di_tutti(voce: dict, n: int, q) -> dict:
    """Il prezzo e' per n: quanto fa per lui che ne vuole q."""
    uno = voce["prezzo"] / n
    if q == n and (uno != _cent(uno) or voce.get("iva")):   # 10 euro in tre: non si divide, si paga tutto insieme
        return {**voce, "quante": 1, "come": f"per tutti e {n}"}
    if voce.get("pezzi") and q != n:
        return {**voce, "quante": int((Decimal(q) / n).to_integral_value(ROUND_CEILING)), "confezione": n, "come": f"per {n} pezzi"}
    return {**voce, "prezzo": _cent(uno) if uno != _cent(uno) else uno}


def _divisa(c: dict) -> tuple[str, str]:
    """(il nome, il resto): «Sella (nera)» e' una sella, e nera e' una nota"""
    nome = str(c.get("nome") or "")
    m = re.search(r"\s?(?:[(;\[]|,(?!\d))", nome)   # «1,5 m» non si taglia
    return (nome[:m.start()], nome[m.end():] + " , " + str(c.get("nota") or "")) if m and m.start() > 1 else (nome, str(c.get("nota") or ""))


def abbina(cose: list[dict], voci: list[dict], contesto: str = "", testa: str = "") -> dict:
    """{"presi": {cosa: voce}, "esclusi": [(cosa, voce, perche')], "dubbi": [{"cosa", "voci", "perche", "dentro"}]}.
    contesto: il titolo della lista («Vespa 125 del 1966»); testa: l'intestazione del negozio. dentro = la voce e' fra i presi, ma e' da dire."""
    nudi = [_pacco(v["nome"])[1] if _PACCO_DA.search(_piano(v["nome"], 300)) or _TANTI_PER.search(v["nome"]) else v["nome"] for v in voci]   # «Viti, confezione da 10»: dieci non e' la misura delle viti
    parole_voci = [_parole(x) for x in nudi]
    teste = [_testa(p) for p in parole_voci]
    dove: dict[str, list[int]] = {}
    for i, pp in enumerate(parole_voci):
        for p in set(pp):
            dove.setdefault(p, []).append(i)
    noti = set(_parole(contesto)) | set(_parole(testa))
    numeri_titolo = _misure(contesto)[1]
    numeri_suoi = numeri_titolo | _misure(testa)[1]
    candidati, no, generici, sue_voci = {}, {}, {}, {}
    for c in cose:
        nome, resto = _divisa(c)
        chiede, vietate = _nota_divisa(resto)
        voluto = nome + " , " + chiede
        if _PACCO_DA.search(_piano(chiede, 300)):   # «Viti (confezione da 10)»: la conta per_lui
            chiede = x if (x := _pacco("cosa " + chiede)[1]).removeprefix("cosa").strip(" ,") and not x.startswith("cosa ,") else x.removeprefix("cosa").strip(" ,")
        nome_nudo = _pacco(nome)[1] if _PACCO_DA.search(_piano(nome, 300)) else nome
        lista_t = _parole(nome_nudo)
        mia, t_, n_ = _testa(lista_t), {p for p in lista_t if p not in _RIEMPITIVE and not (p in _VALE or p in _UGUALI)}, set(_parole(chiede))
        a_misura = {x for u, nn in _misure(voluto)[0].items() if u in ("kg", "g", "l", "ml", "m", "mq", "mc") for x in nn} | ({m[1], *_parole("etto etti")} if (m := re.search(r"(?i)\b(\d{1,3}) ?ett[oi]\b", voluto)) else set())
        if not mia:
            continue
        for i in dove.get(mia, ())[:400] or _abbreviate(mia, dove):
            v, s, t, n, chiede_ = voci[i], set(parole_voci[i]), t_, n_, chiede
            if v.get("al"):   # col prezzo al litro i cinque litri li mette il conto
                t, n, chiede_ = t_ - a_misura, n_ - a_misura, re.sub(rf"\d[\d.,]{{0,7}}\s?(?:{_MISURA}|ett[oi])\b", " ", chiede)
            s |= {x for x in t | n for y in s if 3 <= len(y) < len(x) and x.startswith(y) and re.search(rf"\b{re.escape(y)}[a-z]{{0,2}}\.", liscio(v["nome"]))}   # «guarn. mot.»
            mancano, sue = t - s, s - _RIEMPITIVE - noti
            sue = {x for x in sue if not re.search(r"[a-z]\d|\d[a-z]", x)}
            prima = not teste[i] or teste[i] == mia or mia.startswith(teste[i]) or s - _RIEMPITIVE <= t | n   # «Bosch candela» e «candela Bosch»
            if mancano and (not prima or not sue <= t | n):   # «cavo del freno» non e' il cavo della frizione; «serie di guarnizioni» puo' essere quella del motore
                continue
            if not prima and re.search(r"\b(?:per|di|del|della|dello|dei|delle|da)\b[^,(]{0,12}\b" + re.escape(mia[:5]), liscio(v["nome"])):   # «molla per sella»
                continue
            perche, tono = "", ""
            numeri = {x for x in mancano if x[0].isdigit()}
            if _contrario(nome_nudo + " , " + chiede, vietate, nudi[i]) or numeri and _misure(nudi[i])[1] - t:
                no.setdefault(c["nome"], []).append((i, f"ha «{v['nome']}», e " + (f"nella lista c'e' scritto «{resto.strip(' ,')[:160]}»" if resto.strip(" ,") else f"serve «{nome}»")))
                continue
            sua, non_si_sa, letture = per_lui(c, voluto, v)
            sue_voci[c["nome"], i] = sua
            avviso = (v.get("avviso") or "").replace(_non_si_sa(v.get("n", 1)).strip(), "").strip()
            if _pacco("", avviso)[0] != 1:   # «la confezione da 10», dopo il prezzo: contata qui sopra
                avviso = _OGNI_TANTI.sub("", _PACCO_DA.sub(" ", _piano(avviso, 300)), 1).strip(" ,;.")
            tono = _avviso(voluto, vietate, t | n | s | noti | {"il", "la"}, avviso)
            if tono == "no":
                no.setdefault(c["nome"], []).append((i, f"scrive «{v['avviso'][:160]}»" + (f", e nella lista c'e' scritto «{resto.strip(' ,')[:160]}»" if resto.strip(" ,") and not _NON_C_E.search(_piano(v["avviso"])) else "")))
                continue
            if tono:
                perche = f"scrive «{v['avviso'][:160]}»"
            ultimi = _misure(nudi[i])[1] - t - n
            if not prima:
                tono, perche = "fuori", f"non si capisce se «{v['nome']}» e' quello"
            elif any(x in _SINONIMI.values() or x[0].isdigit() or x in _COLORI for x in mancano):
                tono, perche = "fuori", f"ha «{v['nome']}», e non dice se e' quello ({nome})"
            elif numeri_titolo and not _misure(voluto)[1] and (x := {u for u in ultimi - numeri_suoi if re.fullmatch(r"\d{2,3}", u) and re.search(rf"(?:\b(?:per|da|della|del|la) |\s){u}(?: ?cc)?$", liscio(v["nome"]))}):
                tono, perche = "fuori", f"ha «{v['nome']}», e la lista parla di {', '.join(sorted(numeri_titolo))}"
            elif not tono and mancano and len((n | {"serie"} if "serie" in n else n) & set(parole_voci[i])) < len(mancano):
                tono, perche = "dentro", f"scrive solo «{v['nome']}»"
            elif not tono and (manca := _non_detto(chiede_, v["nome"] + " , " + _nota_divisa(v.get("avviso") or "")[0], numeri_suoi)):
                tono, perche = "dentro", f"ha «{v['nome']}», e non dice se e' {manca}"
            if tono == "fuori" and "oppure" in v and not non_si_sa and not mancano:   # due prezzi sulla riga: il conto con l'uno e con l'altro
                letture = [(f"se vale {_it(x)}", {**sua, "prezzo": x}) for x in (v["prezzo"], v["oppure"])]
            elif non_si_sa and tono != "fuori":
                tono, perche = "fuori", non_si_sa
            elif tono == "fuori" and mancano & a_misura or tono == "dentro" and c.get("misura") and not v.get("al") and not a_misura & s:   # 25 kg, e il prezzo puo' essere quello di un chilo: nessun totale
                tono, letture = "fuori", []
            elif not non_si_sa:
                letture = None
            forza = (0 if not prima else 1 if mancano else 2, len(n & s), sue == t)
            candidati.setdefault(c["nome"], []).append((forza, i, tono, perche, len((t | n) & s), letture))
    # la stessa voce per due cose: e' di quella che la descrive meglio; se e' pari, e' un dubbio
    presi, dubbi, tolte = {}, [], {}
    for _giro in range(12):
        scelti, contese = {}, {}
        for c, cc in candidati.items():
            if rimasti := [x for x in cc if x[1] not in tolte.get(c, ())]:
                alto = max(x[0] for x in rimasti)
                scelti[c] = [x for x in rimasti if x[0] == alto]
                for x in scelti[c]:
                    contese.setdefault(x[1], []).append((x[4], x[0], c))
        mosse = False
        for i, cc in contese.items():
            if len(cc) > 1:
                migliore_ = max(x[:2] for x in cc)
                vince = [x[2] for x in cc if x[:2] == migliore_]
                for x in cc:
                    if x[2] not in vince or len(vince) > 1:
                        tolte.setdefault(x[2], set()).add(i)
                        mosse = True
                        if len(vince) > 1:
                            generici.setdefault(x[2], []).append(i)
        if not mosse:
            break
    quanti = {x["nome"]: x.get("quanti") or 1 for x in cose}
    for c in quanti:
        cc = scelti.get(c)
        if not cc:
            if c in generici:
                dubbi.append({"cosa": c, "voci": [voci[i] for i in generici[c]], "perche": f"ha solo «{voci[generici[c][0]]['nome']}», che puo' essere piu' d'una delle cose della lista", "dentro": False})
            continue
        suo = lambda x: sue_voci[c, x[1]]  # noqa: E731,B023
        if len(cc) > 1 and any("confezione" in suo(x) for x in cc) and not any(x[2] for x in cc) and len({frozenset(parole_voci[x[1]]) for x in cc}) == 1:   # le stesse viti, sciolte e in confezione: quelle che costano meno
            cc = [min(cc, key=lambda x: suo(x)["prezzo"] * suo(x).get("quante", quanti.get(c, 1)))]  # noqa: B023
        prezzi = {voci[x[1]]["prezzo"] for x in cc}
        buoni = [x for x in cc if x[2] != "fuori"]
        if len(cc) > 1 and len(prezzi) > 1:
            dubbi.append({"cosa": c, "voci": [suo(x) for x in cc], "perche": "ha " + ", ".join(f"«{voci[x[1]]['nome']}» a {_it(voci[x[1]]['prezzo'])}" for x in cc[:4]) + ": vanno bene uguale, e non so quale", "dentro": False})
        elif not buoni:
            dubbi.append({"cosa": c, "voci": [suo(cc[0])], "perche": cc[0][3], "dentro": False, **({"letture": cc[0][5]} if cc[0][5] is not None else {})})
        else:
            presi[c] = suo(buoni[0])
            if buoni[0][2]:
                dubbi.append({"cosa": c, "voci": [presi[c]], "perche": buoni[0][3], "dentro": True})
    detti = {d["cosa"] for d in dubbi}
    return {"presi": presi, "esclusi": [(c, voci[x[0][0]], x[0][1]) for c, x in no.items() if c not in presi and c not in detti], "dubbi": dubbi}


def _abbreviate(mia: str, dove: dict[str, list[int]]) -> list[int]:
    return [i for p, ii in dove.items() if 4 <= len(p) < len(mia) and mia.startswith(p) for i in ii][:50]


def _valgono(con: dict[str, set[str]]) -> set[tuple[str, float]]:
    """40 cm e 400 mm sono uguali, 10 mm e 10 cm no."""
    return {(_VALE[u][0], float(n) * _VALE[u][1]) for u, nn in con.items() if u in _VALE for n in nn}


def _non_detto(chiede: str, scritto: str, numeri: set[str]) -> str:
    """Quello che la nota chiede e la voce non dice: il colore, la misura, il modello. Solo cose che si riconoscono."""
    (con, nudi), sue, suoi = _misure(chiede), set(_parole(scritto)), _valgono(_misure(scritto)[0])
    fuori = [p for p in re.findall(r"[a-z]+", chiede) if ((r := _radice(p)) in _COLORI or r in _MATERIE or r in ("davanti", "dietro", "dx", "sx")) and r not in sue]
    fuori += [f"{'/'.join(sorted(nn))} {u if len(u) < 4 else u + ('i' if u != 'or' else 'e')}" for u, nn in con.items() if u not in _TEMPI_E_PEZZI and not nn & sue and not _valgono({u: nn}) & suoi]
    return ", ".join([*fuori[:3], *(f"quello da {n}" for n in sorted(nudi) if n not in sue and n not in numeri)][:3])


# ---- il conto
_INFINITO = 10**12   # una cosa che in quei negozi non c'e': prima si compra tutto quello che si puo', poi si guarda il prezzo


def _risolvi(P: list[dict[int, int]], modi: list[list[tuple[int, int]]], al_massimo: int | None, tempo: float) -> tuple[list[tuple[int, tuple]], bool]:
    """Le due spese piu' basse: [(centesimi, (negozio di ogni cosa, o -1))], e se e' sicuro.
    P: per ogni cosa {negozio: centesimi}; modi: per ogni negozio [(merce che ci vuole, spedizione)].

    Per ogni gruppo di negozi, e per ognuno «pago la spedizione» o «arrivo alla soglia»: sotto a quale cifra non si puo' scendere. Si parte dai gruppi piu' promettenti, e quando il resto non puo' battere
    la seconda trovata si smette: il risultato e' lo stesso che provandole tutte. Dentro a un gruppo, le cose da spostare per arrivare alla soglia si provano partendo da quelle che costano meno a spostarle."""
    n, m, fine = len(P), len(modi), time.perf_counter() + tempo
    k = min(m, al_massimo or m)
    top: dict[tuple, int] = {}
    sicuro = True

    def vero(a) -> int | None:
        merce, costo = {}, 0
        for i, j in enumerate(a):
            if j < 0:
                costo += _INFINITO
            else:
                merce[j] = merce.get(j, 0) + P[i][j]
        for j, x in merce.items():
            if not (s := [s for soglia, s in modi[j] if soglia <= x]):
                return None
            costo += x + min(s)
        return costo

    def spesa_da(j: int, x: int) -> int:
        """Merce e spedizione di un negozio; sotto all'ordine minimo non si puo'."""
        return x + min((s for soglia, s in modi[j] if soglia <= x), default=_INFINITO * 1000)

    def segna(a) -> None:
        nonlocal top
        a = tuple(a)
        if a in top or (c := vero(a)) is None:
            return
        while True:
            meglio = not top or c < min(top.values())
            top[a] = c
            if len(top) > 2:
                top = dict(sorted(top.items(), key=lambda x: x[1])[:2])
            if not meglio:
                return
            # le vicine: una cosa sola spostata. Le due migliori bastano, e se una e' meglio si riparte da li'
            merce, quante, vicine = [0] * m, [0] * m, []
            for i, j in enumerate(a):
                if j >= 0:
                    merce[j] += P[i][j]
                    quante[j] += 1
            usati, spese = sum(map(bool, quante)), [spesa_da(j, merce[j]) if quante[j] else 0 for j in range(m)]
            for i, j in enumerate(a):
                if j < 0:
                    continue
                via = c - spese[j] + (spesa_da(j, merce[j] - P[i][j]) if quante[j] > 1 else 0)
                for altro, p in P[i].items():
                    if altro != j and (quante[altro] or usati - (quante[j] == 1) < k):
                        vicine.append((via - spese[altro] + spesa_da(altro, merce[altro] + p), i, altro))
            vicine = sorted(x for x in vicine if x[0] < _INFINITO * 500)[:2]
            for d, i, altro in vicine[1:] + [x for x in vicine[:1] if x[0] >= c]:
                b = a[:i] + (altro,) + a[i + 1:]
                if b not in top:
                    top[b] = d
                    top = dict(sorted(top.items(), key=lambda x: x[1])[:2])
            if not vicine or vicine[0][0] >= c:
                return
            c, a = vicine[0][0], a[:vicine[0][1]] + (vicine[0][2],) + a[vicine[0][1] + 1:]

    def tetto() -> int:
        return max(top.values()) if len(top) > 1 else 10**18

    minimi: dict[int, tuple[list[int], list[int]]] = {0: ([_INFINITO] * n, [-1] * n)}
    for insieme in range(1, 1 << m):
        if insieme.bit_count() > k:
            continue
        if not insieme & 63 and time.perf_counter() > fine:
            sicuro = False
            break
        j = insieme.bit_length() - 1
        costi, chi = minimi[insieme ^ (1 << j)]
        suoi = [P[i].get(j, _INFINITO) for i in range(n)]
        minimi[insieme] = (list(map(min, costi, suoi)), [j if s < c else q for s, c, q in zip(suoi, costi, chi)])
    for insieme, (_c, chi) in minimi.items():
        if insieme:
            segna(chi)

    def scala(costi, j) -> list[tuple[float, int, int]]:
        return sorted((( p - costi[i]) / p, p - costi[i], p) for i in range(n) if (p := P[i].get(j)))

    def minimo(gradini, serve) -> int | None:
        """Quanto costa almeno portare a j merce per «serve» centesimi (anche a pezzi: di meno non si puo')."""
        giu = 0
        for _r, d, p in gradini:
            if p >= serve:
                return giu - (-serve * d // p)
            giu, serve = giu + d, serve - p
        return None

    stati = []
    for insieme, (costi, _chi) in minimi.items():
        if not insieme:
            continue
        parziali = [(sum(costi), 0, ())]
        for j in range(m):
            if not insieme >> j & 1:
                continue
            gradini, nuovi, limite_ = None, [], tetto()
            for soglia, s in modi[j]:
                su = 0
                if soglia > 0:
                    gradini = gradini if gradini is not None else scala(costi, j)
                    su = minimo(gradini, soglia)
                    if su is None:
                        continue
                nuovi += [(c + s + su, sp + s, (*f, (j, soglia)) if soglia > 0 else f) for c, sp, f in parziali if c + s + su < limite_]
            parziali = nuovi
        stati += [(c, insieme, sp, f) for c, sp, f in parziali if f]
    stati.sort(key=lambda x: x[0])
    passi = 0

    for basso, insieme, sped, vincoli in stati:
        if basso >= tetto():
            break
        if time.perf_counter() > fine:
            sicuro = False
            break
        costi, chi = minimi[insieme]
        base, negozi = sum(costi) + sped, [j for j, _s in vincoli]
        margine = tetto() - base
        rami = sorted(((min((P[i][j] - costi[i]) / P[i][j] for j in negozi if P[i].get(j)), i) for i in range(n) if any(P[i].get(j) and P[i][j] - costi[i] < margine for j in negozi)))
        rami = [i for _r, i in rami]
        code = [[([], [], [])] * len(negozi) for _ in range(len(rami) + 1)]   # per ogni punto: merce e spesa in piu' accumulate, dal piu' conveniente
        for q, j in enumerate(negozi):
            gradini: list[tuple[float, int, int]] = []
            for x in range(len(rami) - 1, -1, -1):
                if p := P[rami[x]].get(j):
                    d = p - costi[rami[x]]
                    insort(gradini, (d / p, d, p))
                code[x][q] = (list(accumulate(g[2] for g in gradini)), list(accumulate(g[1] for g in gradini)), gradini[:])
        a, visti = list(chi), {}

        def scendi(x: int, in_piu: int, serve: tuple) -> None:
            nonlocal passi, sicuro
            if all(s <= 0 for s in serve):
                segna(a)
                return
            passi += 1
            if not passi & 255 and time.perf_counter() > fine:
                sicuro = False
            if not sicuro or x == len(rami):
                return
            su = in_piu + base
            for q, s in enumerate(serve):
                if s > 0:
                    merce, spesa, gradini = code[x][q]
                    if not merce or merce[-1] < s:
                        return
                    g = bisect_left(merce, s)
                    su += (spesa[g - 1] if g else 0) - (-(s - (merce[g - 1] if g else 0)) * gradini[g][1] // gradini[g][2])
            if su >= tetto():
                return
            chiave = (x, *(max(s, 0) for s in serve))
            gia = visti.get(chiave)   # due volte allo stesso punto spendendo uguale o meno: di li' non viene niente di nuovo
            if gia and gia[1] <= in_piu:
                return
            visti[chiave] = (in_piu, 10**18) if not gia else tuple(sorted((*gia, in_piu))[:2])
            i = rami[x]
            strade = sorted((P[i][j] - costi[i], q) for q, j in enumerate(negozi) if serve[q] > 0 and P[i].get(j))
            for d, q in strade:
                a[i] = negozi[q]
                scendi(x + 1, in_piu + d, tuple(s - P[i][negozi[q]] if y == q else s for y, s in enumerate(serve)))
            a[i] = chi[i]
            if chi[i] not in {negozi[q] for _d, q in strade}:
                scendi(x + 1, in_piu, serve)

        scendi(0, 0, tuple(s for _j, s in vincoli))
    return sorted(((c, a) for a, c in top.items()), key=lambda x: x[0]), sicuro


def _unite(offerte: list[dict]) -> list[dict]:
    """Due file dello stesso negozio sono un negozio solo: una spedizione sola. Se la stessa cosa ha due prezzi, lo dice abbina()."""
    fuori: dict[str, dict] = {}
    for o in offerte or []:
        if not o or not o.get("voci"):
            continue
        voci = [{**v, "avviso": v.get("avviso") or "", **({} if "iva" in v or o.get("iva") is None else {"iva": o["iva"]})} for v in o["voci"]]
        k = " ".join(_piano(o.get("negozio") or "Negozio").split())
        if k not in fuori:
            fuori[k] = {"oltre": False, "minimo": None, "altro": [], "testa": "", "iva": None, "spedizione": None, "gratis_da": None, **o, "voci": voci, "negozio": o.get("negozio") or "Negozio"}
            continue
        p = fuori[k]
        gia = {(v["nome"], v["prezzo"], v["avviso"]) for v in p["voci"]}
        fuori[k] = {**p, "voci": p["voci"] + [v for v in voci if (v["nome"], v["prezzo"], v["avviso"]) not in gia], "altro": [*p["altro"], *(x for x in o.get("altro") or [] if x not in p["altro"])],
                    "testa": p["testa"] + " " + (o.get("testa") or ""), **({"spedizione": o.get("spedizione"), "gratis_da": o.get("gratis_da"), "oltre": o.get("oltre", False)} if p["spedizione"] is None else {})}
    return list(fuori.values())


def _modi(o: dict, *, spedizione=None, per_soglia=Decimal(1)) -> list[tuple[int, int]]:
    """[(merce che ci vuole, spedizione)] in centesimi."""
    costo = o.get("spedizione") if spedizione is None else spedizione
    minimo = int(_cent(o.get("minimo") or _ZERO) * 100)
    modi = [(minimo, int(_cent(costo or _ZERO) * 100))]
    if o.get("gratis_da") is not None and modi[0][1]:
        modi.append((max(minimo, int(_cent(o["gratis_da"] * per_soglia) * 100) + bool(o.get("oltre"))), 0))
    return modi


def migliore(lista: dict | list, offerte: list[dict], al_massimo: int | None = None) -> dict:
    """La spesa piu' bassa. {"scelta": {cosa: (negozio, prezzo ivato di uno, quanti)}, "spedizioni", "merce", "totale", "seconda", "tutto_da_uno", "mancano", "esclusi", "dubbi", "certo"};
    in piu' "restano" (le cose che con quel limite di negozi restano fuori) e "voci" {cosa: la voce del negozio}."""
    cose = _unici([{"nota": "", "quanti": 1, **c} for c in (lista.get("cose") if isinstance(lista, dict) else lista) or []])
    contesto = lista.get("titolo", "") if isinstance(lista, dict) else ""
    offerte = _unite(offerte)
    nomi = [o["negozio"] for o in offerte]
    posto = {c["nome"]: i for i, c in enumerate(cose)}

    def riga(i: int, v: dict, iva=None) -> int:
        return int(_cent(_ivato(v["prezzo"], v.get("iva") if iva is None else iva) * v.get("quante", cose[i]["quanti"])) * 100)

    P: list[dict[int, int]] = [{} for _ in cose]
    voci, esclusi, da_dire = {}, [], []
    for j, o in enumerate(offerte):
        ab = abbina(cose, o["voci"], contesto, o.get("testa") or "")
        for c, v in ab["presi"].items():
            P[posto[c]][j], voci[posto[c], j] = riga(posto[c], v), v
        esclusi += [(nomi[j], c, perche) for c, _v, perche in ab["esclusi"]]
        da_dire += [(f"{nomi[j]}, {d['cosa']}: {d['perche']}", posto[d["cosa"]], j, d) for d in ab["dubbi"]]
    modi = [_modi(o) for o in offerte]
    al_massimo = al_massimo if al_massimo and al_massimo > 0 else None

    def conta(PP, mm, tempo):
        ci_sono = [i for i, p in enumerate(PP) if p]
        usati = sorted({j for i in ci_sono for j in PP[i]})   # un negozio che non ha niente di quello che serve non si prova
        nuovo, k = {j: x for x, j in enumerate(usati)}, len(usati) + 1   # un centesimo vale k, e ogni negozio in piu' uno: a pari costo vincono quelli di meno (2/1/2027)
        top, certo = _risolvi([{nuovo[j]: c * k for j, c in PP[i].items()} for i in ci_sono], [[(soglia * k, s * k + 1) for soglia, s in mm[j]] for j in usati], al_massimo, tempo) if ci_sono else ([], True)
        return [(c // _INFINITO * _INFINITO + c % _INFINITO // k, {i: usati[j] for i, j in zip(ci_sono, a) if j >= 0}) for c, a in top], certo

    top, certo = conta(P, modi, _TEMPO)
    mancano = [c["nome"] for c, p in zip(cose, P) if not p]
    costo, scelti = top[0] if top else (0, {})
    restano = [cose[i]["nome"] for i, p in enumerate(P) if p and i not in scelti]
    merce_di: dict[int, int] = {}
    for i, j in scelti.items():
        merce_di[j] = merce_di.get(j, 0) + P[i][j]
    spedizioni = {nomi[j]: Decimal(min(s for soglia, s in modi[j] if soglia <= x)) / 100 for j, x in sorted(merce_di.items())}
    totale = costo % _INFINITO
    uno = {}   # confronto alla pari: quello che non ha nessuno non conta
    for j, nome in enumerate(nomi):
        x = sum(p[j] for p in P if j in p) if all(j in p for p in P if p) and any(P) else None
        s = [s for soglia, s in modi[j] if x is not None and soglia <= x]
        uno[nome] = Decimal(x + min(s)) / 100 if s else None

    # ogni dubbio rifatto nell'altro modo: cambia qualcosa o no?
    fine = time.perf_counter() + _TEMPO_DUBBI

    def effetto(PP, mm, se: str) -> tuple[bool, str]:
        t2, c2 = conta(PP, mm, resta) if (resta := fine - time.perf_counter()) > 0 and certo else ([], False)
        if not t2 or not c2:
            return True, f" ({se}: non provato se cambia il risultato)"
        altro, suoi = t2[0]
        if altro == costo:
            return False, " (non cambia il risultato)" if suoi == scelti or {i: P[i].get(j) for i, j in suoi.items()} == {i: PP[i].get(j) for i, j in suoi.items()} else " (il totale resta quello)"
        diversi = [f"{cose[i]['nome']} da {nomi[j]}" for i, j in suoi.items() if scelti.get(i) != j]
        persi = [cose[i]["nome"] for i in scelti if i not in suoi]
        return True, f". CAMBIA IL RISULTATO: {se}, il totale e' {_it(Decimal(altro % _INFINITO) / 100)} euro invece di {_it(Decimal(totale) / 100)}" + (f" ({', '.join(diversi[:6])}{' e altro' if len(diversi) > 6 else ''})" if diversi else "") + (f" e non si trova piu': {', '.join(persi[:4])}" if persi else "")

    dubbi: list[tuple[bool, str]] = []
    for testo, i, j, d in da_dire[:12]:
        PP = [dict(p) for p in P]
        if d["dentro"]:
            del PP[i][j]
            dubbi.append((lambda e: (e[0], testo + ", contato buono" + e[1]))(effetto(PP, modi, "se non va bene") if scelti.get(i) == j else (False, " (non cambia il risultato)")))
        elif "letture" in d:   # ogni modo di leggerla, col suo totale; nessuno = non si scrive un totale che puo' essere falso (2/1/2027)
            viste = []
            for se, v in d["letture"]:
                PP[i] = {**P[i], j: riga(i, v)}
                viste.append((*effetto(PP, modi, se), se))
            dubbi.append((any(x[0] for x in viste) or not viste, testo + ", lasciato fuori dal conto" + ("".join(x[1] if x[0] else f"; {x[2]} non cambia il risultato" for x in viste) or ": finche' non si sa, il totale puo' cambiare. Chiedilo")))
        else:
            PP[i][j] = min(riga(i, v) for v in d["voci"])
            e = effetto(PP, modi, "se va bene")
            dubbi.append((e[0], testo + ", lasciato fuori dal conto" + e[1]))
    for j, o in enumerate(offerte):
        sue = [i for i, p in enumerate(P) if j in p]
        if not sue:
            continue
        senza = [i for i in sue if "iva" not in voci[i, j]]
        if senza:
            PP = [{**p, j: riga(i, voci[i, j], Decimal(22))} if i in senza else p for i, p in enumerate(P)]
            e = effetto(PP, modi, "se va aggiunta al 22%")
            dubbi.append((e[0], f"{nomi[j]} non dice se nei prezzi c'e' l'IVA: contata compresa" + e[1]))
        iva = next((v["iva"] for i in sue if (v := voci[i, j]).get("iva")), None)
        if o.get("spedizione") is None:
            if j in merce_di:
                altri, _c = conta([{q: c for q, c in p.items() if q != j} for p in P], modi, max(0.02, fine - time.perf_counter()))
                quanto = (altri[0][0] - costo) if altri else None
                dubbi.append((True, f"{nomi[j]} non dice quanto costa la spedizione: contata zero" + (f". Se costa piu' di {_it(Decimal(quanto) / 100)} euro CAMBIA IL RISULTATO; in ogni caso" if quanto is not None and 0 <= quanto < _INFINITO // 2 and all(len(p) > 1 for p in P if j in p) else ":") + " il totale sale di quello che costa"))
            else:
                dubbi.append((False, f"{nomi[j]} non dice quanto costa la spedizione: contata zero (non cambia il risultato)"))
        elif iva and o["spedizione"] and not o.get("iva_spedizione") and "iva_spedizione" in o:
            e = effetto(P, [_modi(o, spedizione=_ivato(o["spedizione"], iva)) if x == j else mm for x, mm in enumerate(modi)], "se va aggiunta")
            dubbi.append((e[0], f"{nomi[j]} ha i prezzi senza IVA, e non dice se nella spedizione c'e': contata compresa" + e[1]))
        if iva and len(modi[j]) > 1:
            e = effetto(P, [_modi(o, per_soglia=(100 + iva) / 100) if x == j else mm for x, mm in enumerate(modi)], "se la soglia e' senza IVA")
            if e[0]:
                dubbi.append((True, f"{nomi[j]} ha la spedizione gratis da {_it(o['gratis_da'])} euro: l'ho contata sui prezzi con l'IVA" + e[1]))
        dubbi += [(j in merce_di, f"{nomi[j]}: {x}") for x in (o.get("altro") or [])[:4]]
    dubbi += [(True, f"{c['nome']}: {c['dubbio']}") for c in cose if c.get("dubbio")][:6]
    dubbi.sort(key=lambda x: not x[0])
    return {"scelta": {cose[i]["nome"]: (nomi[j], _ivato(voci[i, j]["prezzo"], voci[i, j].get("iva")), voci[i, j].get("quante", cose[i]["quanti"])) for i, j in sorted(scelti.items())}, "spedizioni": spedizioni,
            "merce": Decimal(sum(merce_di.values())) / 100, "totale": Decimal(totale) / 100, "seconda": Decimal(top[1][0]) / 100 if len(top) > 1 and top[1][0] // _INFINITO == costo // _INFINITO else None,
            "tutto_da_uno": uno, "mancano": mancano, "esclusi": esclusi, "dubbi": [x for _c, x in dubbi], "certo": certo, "restano": restano,
            "voci": {cose[i]["nome"]: voci[i, j] for i, j in sorted(scelti.items())}, "manca_a": {nome: [cose[i]["nome"] for i, p in enumerate(P) if p and j not in p] for j, nome in enumerate(nomi)}, "altrove_meno": [cose[i]["nome"] for i, j in sorted(scelti.items()) if min(P[i].values()) < P[i][j]]}


_VERBI_NO = r"(?:esclud\w{1,5}|scart\w{1,5}|evit\w{1,5}|elimin\w{1,5}|tolg\w|togli\w{0,4}|lasci\w{1,5} (?:fuori|stare|perdere|da parte))"
_DOPO_NO = (rf"(?:no\b(?!\s?\?|\s(?:problem|so\b|ho\b|ha\b))|non (?:lo|la|li|le) (?:voglio|vorrei|consider|cont|mett|prend)|non (?:(?:ci |me ne )?(?:vado|torno|compro|ordino|prendo)|(?:ci|mi|me ne) (?:servo|fido|piace|rivolgo))(?: (?:piu|mai|niente|nulla|proprio|volentieri|da anni|per niente|affatto)){{0,2}}(?=\s?(?:[,.;:!?)]|$)|\s(?:perche|che|e|ma)\b)|"
            rf"(?:lo|la|li|le) (?:{_VERBI_NO}|(?:terrei|tengo|teniamo|lascerei|metterei) (?:fuori|da parte|via))|non (?:mi|ci) (?:ispir|convinc)\w{{1,4}}\b(?! (?:il|la|lo|le|i|gli|l'|quell|che|solo|del|se))|non (?:voglio|vorrei|intendo)(?: (?:comprare|prendere|ordinare))?(?: piu)? (?:niente|nulla|roba)\b(?! d)|(?:e'? |va |sia )?(?:esclus[oaie]|da escludere|da evitare)\b|lasci(?:a|amo|ate)l[oaie] (?:fuori|stare|perdere)|(?:escludi|togli|evita)l[oaie]\b)")
_DARE = r"(?:dare|soldi|i miei soldi|un euro|un soldo|niente|nulla|andare|tornare|comprare|prendere|ordinare|avere|a che fare|piu|altro|proprio|io|mai|roba|cose|servirmi|passare|rivolgermi|andarci|comprarci)"


def _non_lo_vuole(negozio: str, tutti: list[str], chiesto: str) -> bool:
    """«…ma non da Moro», «senza contare Serra», «Da Moro no», «Moro lo escludo»: le parole che ha solo quel negozio."""
    t, altri = _piano(chiesto), {p for x in tutti if x != negozio for p in _piano(x).split()}
    nome = [re.escape(p) for p in re.findall(r"[^\W\d_]{2,}", _piano(negozio))][:8]
    for p in [p for p in nome if len(p) > 3 and p not in altri and p not in ("negozio", "ditta", "sito", "posto", "fornitore")]:
        suo = rf"(?:l'|il |la |gli |le |i )?(?:(?:{'|'.join(nome)}) ){{0,3}}{p}\b"
        if re.search(rf"\b(?:senza|tranne|esclus[oaie]|escludi|evita|non (?:voglio |vorrei )?(?:comprare |prendere |ordinare )?(?:da|dal|dalla|dall')|(?:lascia|lasciamo) (?:stare|perdere|fuori)|non mi fido (?:di|del|della)) ?(?:contare |considerare |l'|il |la |gli |le |i |[a-z]{{4,12}} )?{p}\b", t):
            return True
        if re.search(rf"\b{p}\b(?: (?:{'|'.join(nome)})){{0,3}}\)?,? (?:(?:io|invece|pero|proprio|stavolta|ormai|ma) ){{0,2}}{_DOPO_NO}", t):   # «Da Aglietti pero' no, non ci vado piu'» (2/1/2027)
            return True
        if re.search(rf"\b{p}\b (?:e'? (?:quell[oa]|un|uno|una|il|la) [^.!?;]{{0,60}}?,? ?(?:lascial[oa] (?:stare|perdere|fuori)|escludil[oa]|evital[oa]|toglil[oa])|non [^.!?;,]{{2,40}}, ?(?:e )?(?:quindi|percio|allora|dunque) no)\b(?! ?\?)", t):   # «Moro non fa fattura, quindi no»
            return True
        if re.search(rf"\bnon ci (?:vado|compro|torno|ordino|prendo)(?: (?:piu|mai|proprio)){{0,2}}[ ,(]{{1,3}}(?:da|dal|dalla|dall') ?{suo}|\bnon (?:voglio|vorrei|intendo|ho voglia di|mi va di|do)(?: {_DARE}){{1,6}} (?:da|dal|dalla|ad|a|al|alla|con) {suo}|\b(?:mai piu|niente|basta)(?: (?:da|dal|dalla|con))? {suo}|\b(?:ho|abbiamo) (?:chiuso|litigato) con {suo}|\bcon {suo} (?:ho|abbiamo) (?:chiuso|litigato)|\bnon (?:consider\w{{1,4}}|cont(?:are|ate|iamo)|guard(?:are|ate)|mett(?:ere|ete|erci)|prendere in considerazione) {suo}", t):
            return True
        if any(not re.search(r"\b(?:non|senza|mai)(?: \w{1,12})? $", t[max(0, m.start() - 30):m.start()]) for m in re.finditer(rf"\b{_VERBI_NO} (?:anche |da )?{suo}", t)):
            return True
    return False


def conto(testi: dict[str, str], chiesto: str) -> dict | None:
    """Tutto il conto: la lista, le offerte, i negozi che l'utente non vuole, il limite, la scelta. None = non e' questa richiesta, o mancano la lista o i prezzi di due negozi."""
    if not vuole(chiesto) or not (li := lista(testi)):
        return None
    altri = {dove: t for dove, t in list(testi.items())[:30] if dove != li["dove"]}
    lette = {dove: o for dove, t in altri.items() if (o := offerta(dove, t))}
    nomi = [o["negozio"] for o in lette.values()]
    for dove, o in lette.items():
        if o["negozio"].startswith("il negozio di «") and nomi.count(o["negozio"]) > 1:   # «Aglietti/listino.xlsx» e «Biondi/listino.xlsx» sono due negozi
            o["negozio"] = f"il negozio di «{'/'.join(re.split(r'[/\\]', dove)[-2:])[-70:]}»"
    offerte = list(lette.values())
    offerte = [o for o in _unite(offerte) if (a := abbina(li["cose"], o["voci"], li["titolo"], o["testa"])) and (a["presi"] or a["esclusi"] or a["dubbi"])]   # una bolletta li' accanto ha dei prezzi, ma non vende selle
    if len(offerte) < 2:
        return None
    no = {o["negozio"] for o in offerte if _non_lo_vuole(o["negozio"], [x["negozio"] for x in offerte], chiesto)}
    offerte = [o for o in offerte if o["negozio"] not in no] or offerte
    quanti = limite(chiesto)
    m = migliore(li, offerte, quanti)
    return {"lista": li, "altri": altri, "lette": lette, "offerte": offerte, "no": no, "quanti": quanti, "preferisce_uno": not quanti and _preferisce_uno(chiesto), **m} if m["scelta"] else None


def nota(testi: dict[str, str], chiesto: str, fatto: dict | None = None) -> str:
    """Il conto gia' fatto, per chi scrive la risposta. "" = non e' questa richiesta, o mancano la lista o i prezzi di due negozi."""
    if not (m := fatto or conto(testi, chiesto)):
        return ""
    li, altri, lette, offerte, no, quanti = (m[k] for k in ("lista", "altri", "lette", "offerte", "no", "quanti"))
    righe = ["\n\nDA CHI CONVIENE COMPRARE, gia' contato da un programma provando tutte le combinazioni (IVA e spedizioni comprese): usa questi, non rifare il conto."]
    if quanti:
        righe.append(f"(L'utente vuole comprare {'da un negozio solo' if quanti == 1 else f'da {quanti} negozi al massimo'}: e' gia' rispettato.)")
    elif m.get("preferisce_uno") and len({x[0] for x in m["scelta"].values()}) > 1:
        righe.append("(L'utente preferirebbe un negozio solo, ma non e' un obbligo: qui sotto c'e' la spesa piu' bassa, e anche quanto costa prendendo tutto da uno. Digli tutte e due, con la differenza.)")
    if no and len(no) < len(no | {o["negozio"] for o in offerte}):
        righe.append(f"(L'utente non vuole comprare da {', '.join(sorted(no))}: lasciato fuori dal conto.)")
    for c, (negozio, prezzo, q) in m["scelta"].items():
        v = m["voci"][c]
        riga = f"- {c}: {negozio}, {_it(prezzo)} euro" + (f" ({_it(v['prezzo']) if v['prezzo'] == _cent(v['prezzo']) else f'{v['prezzo'].normalize():f}'.replace('.', ',')} + IVA {v['iva']:g}%)" if v.get("iva") else "") + (f" {v['come']}" if v.get("come") else "")
        if v.get("confezione"):   # «4,00 euro la confezione da 10»: quante ne deve prendere
            riga += f", e ne servono {q}: fa {_it(prezzo * q)} euro" if q != 1 else ", e ne basta una"
        elif q != 1:
            riga += f" l'uno, per {str(q).replace('.', ',')} fa {_it(prezzo * q)} euro"
        if set(_parole(v["nome"])) - _RIEMPITIVE != set(_parole(c)) - _RIEMPITIVE:
            riga += f"; da lui si chiama «{v['nome'][:80]}»"
        righe.append(riga + ("; altrove costa meno, ma in tutto conviene qui" if c in m["altrove_meno"] else ""))
    per_nome = {o["negozio"]: o for o in offerte}
    merce = {n: sum((_cent(p * q) for x, p, q in m["scelta"].values() if x == n), _ZERO) for n in m["spedizioni"]}
    righe.append("Spedizioni: " + "; ".join(f"{n} {_it(s)} euro" if s else f"{n} 0,00 euro" + (f" (gratis: {_it(merce[n])} euro di merce, {'oltre' if per_nome[n]['oltre'] else 'da'} {_it(per_nome[n]['gratis_da'])})" if per_nome[n].get("gratis_da") is not None and per_nome[n].get("spedizione") else "") for n, s in m["spedizioni"].items()) + ".")
    righe.append(f"Merce {_it(m['merce'])} + spedizioni {_it(sum(m['spedizioni'].values(), _ZERO))} = TOTALE {_it(m['totale'])} euro." + (f" La seconda combinazione costa {_it(m['seconda'])}." if m["seconda"] is not None else ""))
    if len(m["tutto_da_uno"]) > 1:
        righe.append("Prendendo tutto da uno solo: " + "; ".join(f"{n} {_it(x)} euro" if x is not None else f"{n} non si puo' ({'non ha: ' + ', '.join(m['manca_a'][n][:6]) + (' e altro' if len(m['manca_a'][n]) > 6 else '') if m['manca_a'][n] else 'non si arriva al suo ordine minimo'})" for n, x in m["tutto_da_uno"].items()) + ".")
    if not m["certo"]:
        righe.append("ATTENZIONE: le combinazioni erano troppe per provarle tutte in tempo. Questa e' la migliore trovata, ma puo' essercene una che costa un po' meno: dillo.")
    if m["mancano"]:
        righe.append("Non le ha nessuno, e non sono nel totale: " + ", ".join(m["mancano"][:20]) + ". Guarda se nei prezzi ci sono con un altro nome, e dillo all'utente.")
    if m["restano"]:
        righe.append(f"Con {'un negozio solo' if quanti == 1 else f'{quanti} negozi'} restano fuori, e non sono nel totale: " + ", ".join(m["restano"][:20]) + ". Dillo.")
    teste = {_testa(_parole(_divisa(c)[0])) for c in li["cose"]} - {""}
    muti = [re.split(r"[\\/]", d)[-1] for d, t in altri.items() if d not in lette and re.search(r"\d", str(t)[:20_000]) and len(teste & {p for r in _righe(str(t)[:20_000]) for p in _parole(r)}) >= min(2, len(teste))]
    if muti:
        righe.append(f"ATTENZIONE: in {', '.join(f'«{x}»' for x in muti[:5])} si parla di queste cose, ma i prezzi non li ho saputi leggere, e non sono nel conto. Guardali tu, e dillo.")
    if m["esclusi"]:
        righe.append("Lasciati fuori perche' non vanno bene (dillo): " + "; ".join(f"{n}, {c}: {p}" for n, c, p in m["esclusi"][:10]) + ".")
    if m["dubbi"]:
        righe.append("Dubbi, questo chiedilo o dillo all'utente:\n" + "\n".join("- " + d for d in m["dubbi"][:10]))
    return "\n".join(righe)


# ---------------------------------------------------------------- il foglio dell'utente, da riempire
_DA_SCRIVERE = re.compile(r"\b(?:scriv|mett|segn|compil|riemp|aggiorn|complet|inserisc|riport)(?!o\b|\w{0,2}[aiu]t[oaie]\b)\w{0,9}\b[^.?!\n]{0,80}\b(?:foglio|excel|tabella|lista|elenco|li dentro|nel file)\b|\b(?:foglio|excel|tabella|lista|elenco)\b[^.?!\n]{0,60}\b(?:scriv|mett|segn|compil|riemp|aggiorn|complet|inserisc|riport)(?!o\b|\w{0,2}[aiu]t[oaie]\b)\w{0,9}\b|\b(?:scrivi|segna|metti|compila)(?:me|mi|ce)?l[oaie]\b")


def chiamate(testi: dict[str, str], fatto: dict | None, chiesto: str) -> list[tuple[str, dict]]:
    """«Scrivimelo nel foglio, pezzo per pezzo, e sotto le spedizioni e il totale»: le caselle vuote della sua lista, pronte. [] = non l'ha chiesto, il foglio non ha quelle colonne, o sono gia' piene."""
    if not fatto or not _DA_SCRIVERE.search(_piano(chiesto)) or fatto["mancano"] or fatto["restano"] or not fatto["certo"]:
        return []
    li = fatto["lista"]
    if not str(li["dove"]).lower().endswith((".xlsx", ".xlsm")) or not li["foglio"]:
        return []
    tabelle = [t for t in _tabelle(_righe(testi.get(li["dove"], "")))[0] if t["foglio"] == li["foglio"] and t["colonne"] == li["colonne"]]
    if len(tabelle) != 1 or len(set(li["colonne"])) != len(li["colonne"]):
        return []
    colonne, righe = li["colonne"], tabelle[0]["righe"]
    ruoli = [_ruolo(c) for c in colonne]
    nomi = [i for i, r in enumerate(ruoli) if r == "nome"][:1] or [i for i, r in enumerate(ruoli) if r == "" and colonne[i]][:1]
    chi, prezzi = ([i for i, r in enumerate(ruoli) if r == x] for x in ("chi", "prezzo"))
    if not nomi or len(chi) != 1 or len(prezzi) != 1 or len({_piano(x, 200) for x in _colonna(tabelle[0], nomi[0]) if x}) != sum(bool(x) for x in _colonna(tabelle[0], nomi[0])):
        return []
    n, chi, prezzo, pronte, viste = nomi[0], chi[0], prezzi[0], [], set()
    tutti = bool(re.search(r"\b(?:totale|importo|in tutto)\b", _piano(colonne[prezzo], 80)))
    cella = lambda r, i: r[i] if i < len(r) else ""  # noqa: E731
    for r in righe:
        nome = cella(r, n)
        p = _piano(nome, 80)
        if nome in fatto["scelta"]:
            negozio, uno, quanti = fatto["scelta"][nome]
            if fatto.get("voci", {}).get(nome, {}).get("quante") and not tutti:   # il prezzo di una confezione non e' quello di un pezzo
                return []
            if cella(r, chi) or cella(r, prezzo) or quanti != 1 and not tutti and not re.search(r"\b(?:prezz|cost|ivat|unit)", _piano(colonne[prezzo], 80)):
                return []
            viste.add(nome)
            pronte.append({colonne[n]: nome, colonne[chi]: negozio, colonne[prezzo]: float(_cent(uno * quanti) if tutti else _cent(uno))})
        elif not cella(r, prezzo) and re.match(r"(?:le |la )?(?:spes[ae] di )?(?:spedizion|trasport|consegn)", p):
            pronte.append({colonne[n]: nome, colonne[prezzo]: float(_cent(sum(fatto["spedizioni"].values(), _ZERO)))})
        elif not cella(r, prezzo) and re.match(r"(?:il )?(?:total[ei]|tot\b|in tutto|spesa totale|totale (?:generale|spesa))", p):
            pronte.append({colonne[n]: nome, colonne[prezzo]: float(_cent(fatto["totale"]))})
    return [("pc_foglio", {"file": li["dove"], "foglio": li["foglio"], "che": "compila", "righe": pronte})] if viste == set(fatto["scelta"]) else []


_NON_LA_SCELTA = re.compile(r"\b(?:confront\w*|paragon\w*|compar\w*|tutti i prezzi|prezzi (?:a |dei |di tutt|per negoz)|listin[oi]|offerte|preventivi|alternativ\w|tutti i|altr[ie]|second[ao]|ipotes\w|se (?:tutto|prendi|compri)|scartat\w|esclus\w|non convien\w*)\b")


def fermo(stato: dict, a: dict) -> str:
    """Sta per scrivere un pezzo col negozio sbagliato, o il prezzo di un altro. Una volta sola per documento, e la stessa chiamata ripetuta passa.
    Il confronto coi prezzi di ogni negozio non e' una scelta sbagliata: la stessa cosa da piu' negozi, o un foglio «Prezzi Alba» accanto a quello giusto (2/1/2027: veniva fermato)."""
    if not (fatto := stato.get("spesa_contata")) or not isinstance(a, dict):
        return ""
    fermati, questo = list(stato.get("spesa_fermati") or []), _piano(a.get("nome") or a.get("file") or a.get("titolo") or "", 200)[:80]
    if questo in fermati or len(fermati) >= 2:
        return ""
    tabelle = []   # [(come si chiama, le righe)]
    for x in (a, *(f for k in ("fogli", "sezioni") if isinstance(a.get(k), list) for f in a[k][:30] if isinstance(f, dict))):
        for k in ("righe", "tabella"):
            if righe := [list(r.values()) if isinstance(r, dict) else r for r in (x.get(k) if isinstance(x.get(k), list) else [])[:600] if isinstance(r, (dict, list, tuple))]:
                tabelle.append(("" if x is a else _piano(x.get("nome") or x.get("titolo") or "", 200), righe))
    negozi = {_piano(o["negozio"], 80): o["negozio"] for o in fatto["offerte"]}
    teste = {n: [p for p in re.findall(r"[a-z]{4,}", n) if sum(p in x for x in negozi) == 1] for n in negozi}
    nomi, lette = {_piano(k, 200): k for k in fatto["scelta"]}, []

    def chi(celle: list[str]) -> set[str]:
        return {negozi[n] for n, pp in teste.items() if any(re.search(rf"\b{re.escape(p)}\b", c) for p in pp for c in celle if c not in nomi)}
    for titolo, righe in tabelle:
        suoi, sotto = {}, titolo
        for r in righe:
            celle = [_piano(str(c)[:400], 200) for c in r[:40] if c is not None]
            if len(piene := [c for c in celle if c]) == 1 and piene[0] not in nomi:   # una riga che fa da titolo
                sotto = piene[0]
            cosa = next((nomi[c] for c in celle if c in nomi), None)
            if cosa and len(detti := chi(celle)) == 1 and not _NON_LA_SCELTA.search(sotto):
                suoi.setdefault(cosa, []).append((detti.pop(), sotto))
        if not any(len({n for n, _s in x}) > 1 for x in suoi.values()):   # la stessa cosa da due negozi: e' un confronto
            lette.append(suoi)
    giuste = {cosa for suoi in lette for cosa, x in suoi.items() if x[0][0] == fatto["scelta"][cosa][0]}
    storte = {f"{cosa}: da {fatto['scelta'][cosa][0]}, {_it(fatto['scelta'][cosa][1])} euro con l'IVA (non da {n})" for suoi in lette for cosa, x in suoi.items() for n, sotto in x if n != fatto["scelta"][cosa][0] and not (n in chi([sotto]) and (cosa in giuste or re.search(r"\b(?:prezz|offert|preventiv|catalog)", sotto)))}
    if not storte or fatto.get("preferisce_uno") and len({n for suoi in lette for x in suoi.values() for n, _s in x}) == 1:   # preferiva un negozio solo, e cosi' e'
        return ""
    stato["spesa_fermati"] = [*fermati, questo]
    return "NON SCRITTO ANCORA: il conto piu' basso, spedizioni comprese, e' un altro. " + "; ".join(sorted(storte)[:20]) + f". Totale {_it(fatto['totale'])} euro. Rifai la stessa chiamata con questi. Se invece l'utente ha chiesto proprio cosi' (quel negozio, o tutti i prezzi a confronto), ripeti la chiamata com'era: questa volta passa."
