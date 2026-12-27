"""«In giro di dicembre.txt c'e' quello che ha venduto ogni macchinetta, coi prezzi: riempimi la colonna «Dovevano esserci»» (26/12/2026).

Quanti pezzi per quanto costa l'uno, gruppo per gruppo. Provando Jack con un'AI vera il conto l'ha fatto a mente: 113,30 per il Mercato, che fa 103,30, e 203,10 per l'Ospedale, che fa 213; e di conseguenza ha detto
sbagliate anche le macchinette «che non tornano». Qui si riconosce dai documenti letti, non dalle parole della richiesta, e il conto lo fa il codice:
- leggi():     il listino, e i gruppi con le quantita' di quelle stesse voci. La regola: in ogni gruppo ogni numero e ogni parola devono essere stati usati. Quello che avanza e' una nota, e quel gruppo non si da' per buono;
- le note:     «dei caffe', 10 li ho fatti io per provarla». Una domanda chiusa all'AI per ognuna, due volte con l'ordine girato; il conto lo rifa' il codice. Se non e' chiara quella casella resta vuota, e si dice perche';
- nota():      sotto ai documenti, i conti con gli addendi in vista e la chiamata intera per la colonna vuota che ha nominato l'utente. I numeri restano in stato["pezzi_per_prezzo"];
- sbagliati(): sta per scrivere in quella colonna un numero diverso;
- a_mente():   la colonna non e' a posto, o la risposta dice un altro numero; dillo(): in fondo alla risposta, le note di cui si e' tenuto conto, quelle non chiare, e il conto giusto se resta sbagliato.
Sta zitto su preventivi e listini a confronto, sconti, IVA, scaglioni, prezzi al chilo, orari, due gruppi con lo stesso nome, e sulle ore (ore_contate.py). Nel dubbio tace: un numero falso dato per certo e' peggio.
Solo regole, tranne le note. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import asyncio
import json
import re
from decimal import Decimal

from . import al_posto_suo, per_codice, pronti_fogli, somme
from .quale_riga import liscio

TEMPO, GETTONI = 28, 100   # secondi per una risposta sulle note, e quanto puo' scrivere (cosi' ha il tempo pieno)
MASSIMO_NOTE, MASSIMO_GRUPPI = 8, 200
_VUOTA = ("", "(vuota)", "-", "–")   # come in per_codice: scritto qui, perche' i due moduli si caricano a vicenda

# ------------------------------------------------------------------ un testo a pezzi: numeri, soldi, parole

_TOK = re.compile(r"\d+(?:[.,:/]\d+)*|[^\W\d_]+|[^\w\s]|_")
_MORBIDI, _VIRGOLE, _VALUTA = frozenset(":–—=().'\"«»“”`´+°º_-…"), frozenset(",;|•·*"), frozenset("€ $ £ euro euros eur cent centesimi centesimo".split())
_PICCOLE = frozenset("di del della dello dei degli delle d al alla allo ai agli alle a ad con il lo la i gli le l un una in da dal e ed the of and und y et de da do".split())
_ATTACCATE = frozenset("n nr nro pz pezzi pezzo pcs pc x qta venduti vendute venduto venduta".split())   # fra il nome e il numero ci possono stare
_MESI = (r"gen(?:naio)?|feb(?:braio)?|mar(?:zo)?|apr(?:ile)?|mag(?:gio)?|giu(?:gno)?|lug(?:lio)?|ago(?:sto)?|set(?:t|tembre)?|ott(?:obre)?|nov(?:embre)?|dic(?:embre)?|january|february|march|april|may|june|july|"
         r"august|september|october|november|december")
_DATE = re.compile(rf"\b\d{{1,2}}[/.-]\d{{1,2}}[/.-]\d{{2,4}}\b|\b\d{{1,2}}/\d{{1,2}}\b|\b\d{{1,2}}[°º]?\s(?:{_MESI})\b(?:\s(?:19|20)\d\d\b)?|\b(?:19|20)\d\d(?:\s?[/-]\s?(?:\d{{4}}|\d\d))?\b(?![.,]\d)")


def _numero(x: str, excel: bool) -> tuple[str, Decimal | None]:
    """("q", 140) un numero intero, ("s", 0.50) uno coi decimali, ("?", None) una cosa che non si sa. In un foglio di Excel il punto e' sempre quello dei decimali."""
    if x.isdigit():
        return ("q", Decimal(x)) if len(x) <= 6 else ("?", None)
    if excel:
        return ("s", Decimal(x)) if re.fullmatch(r"\d+\.\d{1,2}", x) else ("?", None)
    if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+", x):   # «1.200» pezzi sono milleduecento
        return "q", Decimal(x.replace(".", ""))
    if m := re.fullmatch(r"(\d+|\d{1,3}(?:\.\d{3})+),(\d{1,2})|(\d+|\d{1,3}(?:,\d{3})+)\.(\d{1,2})", x):
        return "s", Decimal(re.sub(r"\D", "", m[1] or m[3]) + "." + (m[2] or m[4]))
    return "?", None


def _taglia(t: str, excel: bool = False, tutte: bool = False) -> list[tuple[str, object, int, int]]:
    """(che cos'e', quanto vale, da dove, fin dove): «q» un numero di pezzi, «s» un numero coi decimali o coi soldi, «p» una parola, «,» quello che separa, «?» il resto. t e' gia' liscio. tutte: anche le parolette."""
    fuori: list[tuple[str, object, int, int]] = []
    valuta = None
    for m in _TOK.finditer(t[:4000]):
        x, da, a = m[0], m.start(), m.end()
        if x in _VALUTA:
            if fuori and fuori[-1][0] in "qs" and not valuta and not t[fuori[-1][3]:da].strip():   # «0,50 €», «50 cent»
                _k, v, p, _f = fuori[-1]
                fuori[-1] = ("s", v / 100 if x.startswith("cent") else v, p, a)
            else:
                valuta = (x, da, a)
            continue
        if x[0].isdigit():
            che, v = _numero(x, excel)
            if valuta and che != "?" and not t[valuta[2]:da].strip():   # «€ 0,50»
                che, da, valuta = "s", valuta[1], None
            fuori.append((che, v, da, a))
        elif x[0].isalpha():
            if tutte or x not in _PICCOLE and x not in _ATTACCATE:
                fuori.append(("p", x, da, a))
        elif x in _VIRGOLE:
            fuori.append((",", x, da, a))
        elif x in "-–—" and t[a:a + 1].isdigit() and (not da or not t[da - 1].isalpha()):   # «-10», «10-12»
            fuori.append(("?", x, da, a))
        elif x not in _MORBIDI:
            fuori.append(("?", x, da, a))
        if valuta:   # «il prezzo in euro»: una parola come un'altra
            fuori.insert(-1 if len(fuori) and fuori[-1][2] >= valuta[2] else len(fuori), ("p", "euro", valuta[1], valuta[2]))
            valuta = None
    return [*fuori, ("p", "euro", valuta[1], valuta[2])] if valuta else fuori


_FINALI = {frozenset(x.split("/")) for x in ("a/e o/i e/i a/i io/i ia/ie ca/che ga/ghe co/chi co/ci go/ghi go/gi cia/ce gia/ge scia/sce y/ies").split()}


def _stessa(a: str, b: str) -> bool:
    """La stessa parola, anche al plurale: «succo» e «succhi», «maglia» e «maglie»; non «maglietta», e non «pesca» e «pesce»."""
    if a == b:
        return True
    corta, lunga = sorted((a, b), key=len)
    if len(corta) < 3:
        return False
    if lunga.startswith(corta) and lunga[len(corta):] in ("s", "es", "x", "n", "en"):   # «coffees», «gâteaux», «Flaschen»
        return True
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), len(corta))
    return any(k >= 2 and frozenset((a[k:], b[k:])) in _FINALI for k in range(n, max(n - 4, 1), -1))


# ------------------------------------------------------------------ il listino

_PREZZI = re.compile(r"\b(?:prezz\w{1,3}|listin\w{1,2}|tariff\w{1,2}|costa(?:no)?|cost[oi]|price ?list|prices?|preis\w{0,3}|prix|precios?|precos?)\b")
_COSTA = frozenset("costa costano costo costi viene vengono prezzo prezzi listino tariffa tariffe euro uno cad cadauno cadauna ciascuno ciascuna each price prices".split())
_UNITA = re.compile(r"\s?(?:l|lt|litr[oi]|cl|ml|g|gr|grammi|cm|mm)\b")
_NON_COSE = re.compile(r"(?:incass\w*|trovat\w*|rest[oi]|differenz\w*|sald[oi]|spes[ae]|pagat\w*|dovut\w*|import[oi]|accont\w*|mancan\w*|cassa|fondo)\Z")
# Quello che cambia il conto in un modo che qui non si sa fare: sconti, IVA, scaglioni, prezzi al chilo, preventivi a confronto, ore.
_NON_PER_ME = re.compile(
    r"%|\bper cento\b|\b(?:preventiv\w*|in offerta|offerta|scont\w*|iva|i\.v\.a|imponibil\w*|scaglion\w*|fasc[ei]|promo\w*|abbonament\w*|accont\w*|caparr\w*|cauzion\w*|fornitor\w*|ore|orari\w*|oltre|fino a|in su|a partire da|almeno|"
    r"minimo|confezion\w*|dozzin\w*|kg|chil[io]|quintal\w*|ettar\w*|vat|discount\w*|quot(?:e|ation)s?|rabatt\w*|mwst|angebot\w*|remise\w*|tva|devis|descuento\w*|presupuest\w*|desconto\w*|orcament\w*)\b|"
    r"\bal(?:l['’]|\s)(?:litr\w*|metr\w*|mq|ett\w*|gramm\w*|giorn\w*|mes[ei]|minut\w*|or[ae]|ann[oi])\b|/\s?(?:kg|l|lt|h|or[ae]|mq|m2|g|mese|giorno)\b|\b[23]\s?x\s?[12]\b")


# «caffe' 1,20», e sotto «il caffe' da gennaio 1,30»: quale dei due vale, qui non si sa.
_SECONDO_QUANDO = re.compile(rf"\b(?:{_MESI}|dopo|prima|adesso|ora|oggi|nuov[oaie]|vecchi[oae]?|sera|seral[ei]|nott\w*|lunedi|martedi|mercoledi|giovedi|venerdi|festiv[oaie]|ferial[ei]|domenic\w*|sabat\w*|weekend|estat\w*|estiv\w*|invern\w*|scors[oaie]|quest[oaie]|new|old|now)\b")


def _prezzi(riga: str, dichiarato: bool, excel: bool) -> list[dict]:
    """Le voci di una riga di listino: «Prezzi, dove non c'e' scritto altro: caffe' 0,50, te' 0,60». [] = non e' una riga di listino, o non si capisce tutta."""
    t = liscio(riga)
    if len(t) != len(riga):
        riga = t
    t = _DATE.sub(lambda m: " " * len(m[0]), t)
    prima, due_punti, dopo = t.partition(":")
    da = 0
    if due_punti and not re.search(r"\d", prima) and re.search(r"\d", dopo) and (re.match(r"\s*+[^\W\d_]", dopo) or _PREZZI.search(prima)):   # «caffe': 0,50» no
        da, dichiarato = len(prima) + 1, dichiarato or bool(_PREZZI.search(prima))
    dichiarato = dichiarato or bool(re.search(r"[€$£]|\beuro?s?\b|\bcent", t)) or bool(_PREZZI.match(t.strip()))
    tratti: list[list[tuple]] = [[]]
    for x in _taglia(t, excel):
        if x[2] >= da:
            if x[0] == ",":
                tratti.append([])
            elif x[1] not in _COSTA:
                tratti[-1].append(x)
    if re.search(r"\bcent\w*", prima) and due_punti:
        return []
    voci = []
    for tratto in filter(None, tratti):
        tipi = "".join("n" if k in "qs" else k for k, *_ in tratto)
        if re.search(r"q.*s", "".join(k for k, *_ in tratto)) and not re.fullmatch(r"p{1,5}(?:np{0,3}){1,2}n", tipi) or re.search(r"q.*s", "".join(k for k, *_ in tratto)) and not _UNITA.match(t[next(x for x in tratto if x[0] == "q")[3]:][:9]):
            return []
        if re.fullmatch(r"(?:p{1,6}n){1,60}", tipi):   # caffe' 0,50 te' 0,60
            pezzi, da_qui = [], 0
            for n, k in enumerate(tipi):
                if k == "n":
                    pezzi.append((tratto[da_qui:n], tratto[n]))
                    da_qui = n + 1
        elif re.fullmatch(r"(?:np{1,6}){1,60}", tipi):   # 0,50 il caffe', 0,60 il te'
            inizi = [n for n, k in enumerate(tipi) if k == "n"]
            pezzi = [(tratto[n + 1:f], tratto[n]) for n, f in zip(inizi, [*inizi[1:], len(tratto)])]
        elif re.fullmatch(r"p{1,5}(?:np{0,3}){1,2}n", tipi) and all(_UNITA.match(t[x[3]:x[3] + 9]) for x in tratto[:-1] if x[0] in "qs"):   # «acqua 0,5 l 1,00»
            pezzi = [(tratto[:-1], tratto[-1])]
        else:
            return []
        for nome, (che, prezzo, *_) in pezzi:
            if che != "s" and not (dichiarato and prezzo < 10_000) or len(nome) == 1 and (len(str(nome[0][1])) < 2 or _NON_COSE.match(str(nome[0][1]))) or somme._DI_TOTALE.match(str(nome[0][1])):
                return []
            voci.append({"nome": riga[nome[0][2]:nome[-1][3]].strip(), "pezzi": [(k, v) for k, v, *_ in nome], "prezzo": prezzo})
    return voci


def _voce_di_tabella(celle: list[str], testata: list[str] | None, excel: bool) -> list[dict]:
    """«caffe' | 0.5» sotto a «Prodotto | Prezzo»."""
    if testata and len(testata) == len(celle):
        costa = next(i for i, c in enumerate(testata) if _PREZZI.search(liscio(c)))
        nome = next((i for i, c in enumerate(testata) if i != costa and per_codice._DES.fullmatch(liscio(c))), next((i for i, c in enumerate(celle) if i != costa and re.search(r"[^\W\d_]{2}", c)), None))
        if any(per_codice._UM.fullmatch(liscio(testata[i])) and re.search(r"\d", c) for i, c in enumerate(celle) if i not in (nome, costa)):
            return []
        return _prezzi(f"{celle[nome]} {celle[costa]}", True, excel) if nome is not None and celle[costa] not in _VUOTA else []
    piene = [c for c in celle if c not in _VUOTA]
    return _prezzi(" ".join(piene), False, excel) if len(piene) == 2 else []


def _listini(righe: list[str], excel: bool) -> list[tuple[list[dict], set[int]]] | None:
    """I blocchi di righe che sono un listino, ognuno con almeno due voci. None = c'e' una tabella con due prezzi per voce, o la stessa voce a due prezzi: sono listini a confronto."""
    fuori, ora, quali, sopra, dichiarato, testata = [], [], set(), set(), False, None
    for i, r in enumerate([*righe, ""]):
        celle = per_codice._celle(r) if re.search(r"[|\t;]", r) else []
        voci = (_voce_di_tabella(celle, testata, excel) if len(celle) > 1 and "|" in r or testata else []) or _prezzi(r, dichiarato, excel) if re.search(r"\d", r) else []
        if voci:
            ora, quali = [*ora, *voci], quali | {i}
            continue
        if ora:
            if len(ora) >= 2:
                fuori.append((ora, quali | sopra))
            ora, quali, sopra, dichiarato, testata = [], set(), set(), False, None
        if not re.search(r"\w", r):
            continue
        nuda = _DATE.sub(" ", liscio(r))
        dichiarato = bool(_PREZZI.search(nuda)) and not re.search(r"\d", nuda) and len(nuda) < 120
        sopra, testata = {i} if dichiarato else set(), None
        if dichiarato and len(celle) > 1:
            if sum(bool(_PREZZI.search(liscio(c))) for c in celle) > 1:
                return None
            testata = celle
    for voci, _righe in fuori:
        prezzi: dict[tuple, Decimal] = {}
        for v in voci:
            if prezzi.setdefault(tuple(v["pezzi"]), v["prezzo"]) != v["prezzo"]:
                return None
        if any(_SECONDO_QUANDO.search(liscio(v["nome"])) and tuple(v["pezzi"][:n]) in prezzi for v in voci for n in range(1, len(v["pezzi"]))):
            return None
    return [([v for n, v in enumerate(voci) if v["pezzi"] not in [w["pezzi"] for w in voci[:n]]], q) for voci, q in fuori]


# ------------------------------------------------------------------ i gruppi

def _voce(tt: list[tuple], i: int, listino: list[dict]) -> tuple[int, int]:
    """(quale voce del listino comincia al pezzo i, quanti pezzi di testo prende). (-1, 0) = nessuna, o non si sa quale."""
    trovate = []
    for n, v in enumerate(listino):
        pp = v["pezzi"]
        suoi = tt[i:i + len(pp)]
        if len(suoi) == len(pp) and all(k == x[0] and (w == x[1] or k == "p" and _stessa(w, x[1])) for (k, w), x in zip(pp, suoi)):
            trovate.append((len(pp), all(w == x[1] for (_k, w), x in zip(pp, suoi)), n))
    if trovate:
        trovate.sort(reverse=True)
        return (-1, 0) if len(trovate) > 1 and trovate[0][:2] == trovate[1][:2] else (trovate[0][2], trovate[0][0])
    j = i
    while j < len(tt) and tt[j][0] == "p":
        j += 1
    parole = [x[1] for x in tt[i:j]]   # «2 caffe'», e nel listino di caffe' c'e' solo il «caffe' espresso»
    simili = [n for n, v in enumerate(listino) if parole and v["pezzi"][0][0] == "p" and _stessa(parole[0], v["pezzi"][0][1])]
    if len(simili) == 1 and parole != [w for _k, w in listino[simili[0]]["pezzi"]]:
        listino[simili[0]]["a_meta"] = True
    return (simili[0], j - i) if len(simili) == 1 and all(any(k == "p" and _stessa(p, w) for k, w in listino[simili[0]]["pezzi"]) for p in parole) else (-1, 0)


def _tutta_una_voce(testo: str, listino: list[dict], excel: bool = False) -> int:
    """Una casella o un'intestazione che e' il nome di una voce, e nient'altro. -1 = no."""
    tt = _taglia(liscio(testo), excel)
    n, quanti = _voce(tt, 0, listino) if tt else (-1, 0)
    return n if quanti and quanti == len(tt) else -1


def _coppie(tt: list[tuple], listino: list[dict]) -> tuple[list[tuple[int, int]], int]:
    """Le voci con la loro quantita' dall'inizio della riga («caffe' 140, acqua 36», «140 caffe'»), e il pezzo dove comincia quello che non si e' capito (len(tt) = niente)."""
    fuori: list[tuple[int, int]] = []
    i = 0
    while i < len(tt):
        if tt[i][0] == ",":
            i += 1
            continue
        qui, j, ordine = [], i, ""
        while j < len(tt) and tt[j][0] != ",":
            v, n = _voce(tt, j, listino)
            if n and ordine != "qv" and j + n < len(tt) and tt[j + n][0] == "q":
                qui.append((v, int(tt[j + n][1])))
                j, ordine = j + n + 1, "vq"
            elif not n and ordine != "vq" and tt[j][0] == "q" and j + 1 < len(tt) and (dopo := _voce(tt, j + 1, listino))[1]:
                qui.append((dopo[0], int(tt[j][1])))
                j, ordine = j + 1 + dopo[1], "qv"
            else:
                break
        if j < len(tt) and tt[j][0] != ",":
            # «caffe' 160 di cui 10 li ho fatti io»: la coppia vale. «caffe' 2 cornetti»: di chi e' il 2 non si sa.
            return (fuori, i) if not qui or tt[j][0] != "p" or _voce(tt, j, listino)[1] else ([*fuori, *qui], j)
        fuori, i = [*fuori, *qui], j
    return fuori, len(tt)


_PUNTO_ELENCO = re.compile(r"\A\s*+(?:[-–—*•·>#]{1,4}\s{1,4}|\d{1,2}[.)]\s{1,4}(?=[^\W\d_]))")
_SOLO_QUANTI = re.compile(r"\s?(?:x|n[.°]?|nr\.?)?\s?\d{1,6}(?:\s?(?:pz|pezzi))?\s?")
_NON_E_UN_TITOLO = re.compile(r"\b(?:ho|hai|ha|abbiamo|hanno|sono|era|erano|non|perche|pero|ma|che|qui|qua|quest[oaie]|li|tranne|cui|compres\w*|senza|gia|ancora|solo|nota|note|nb|attenzione)\b|[,;!?]|\.\s")


def _vista(riga: str, listino: list[dict], excel: bool) -> dict:
    """Una riga: {"titolo": chi, se e' tutto su una riga, "coppie", "resto": quello che non si e' capito dopo le coppie, "note": fra parentesi, "testo"}."""
    note: list[str] = []

    def fuori(m) -> str:
        if _SOLO_QUANTI.fullmatch(liscio(m[1])):   # «caffe' (140)»
            return f" {m[1]} "
        if m[1].strip():
            note.append(m[1].strip())
        return " "
    nudo = _PUNTO_ELENCO.sub("", re.sub(r"\(([^()]{0,400})\)", fuori, riga), count=1).strip()
    t = liscio(nudo)
    if len(t) != len(nudo):
        nudo = t

    def leggi_da(da: int) -> tuple[list, str]:
        tt = [x for x in _taglia(t, excel) if x[2] >= da]
        cc, j = _coppie(tt, listino)
        return cc, nudo[tt[j][2]:].strip() if j < len(tt) else ""
    cc, resto = leggi_da(0)
    titolo = ""
    if not cc:
        for taglio in list(re.finditer(r":|\s[-–—]\s|\s{3,9}", t))[:3]:   # «Stazione: caffe' 140, acqua 36»
            if taglio.start() > 60 or _tutta_una_voce(t[:taglio.start()], listino, excel) >= 0:
                break
            if (prove := leggi_da(taglio.end()))[0]:
                titolo, (cc, resto) = nudo[:taglio.start()].strip(), prove
                break
    return {"titolo": titolo, "coppie": cc, "resto": resto, "note": note, "testo": nudo}


def _nome_di_titolo(testo: str) -> str:
    t = testo.strip().strip("=_~").rstrip(" :.-–—").strip()
    return t if 0 < len(t) <= 60 and len(t.split()) <= 7 and re.search(r"[^\W_]", t) and not _NON_E_UN_TITOLO.search(liscio(t)) and not re.search(r"\d[.,]\d|[€$£]", t) else ""


def _quasi_una_coppia(testo: str) -> bool:
    """«birre 3», «3 birre medie»: una voce con la sua quantita', e nel listino non c'e'. Non e' una nota."""
    return all(re.fullmatch(r"(?:p{1,4}q|qp{1,3})", "".join(k for k, *_ in _taglia(liscio(p), tutte=True))) for p in re.split(r"[,;]", testo.strip(" .")[:300]) if p.strip())


def _nuovo(nome: str, vuota: bool, sola: bool) -> dict:
    """vuota: con una riga vuota sopra. sola: e' di sicuro un titolo, «Stazione: caffe' 140», «TAVOLO 1:», o una riga di tabella."""
    return {"nome": nome, "quanti": [], "note": [], "dubbi": [], "vuota": vuota, "sola": sola}


_COMINCIA_UNA_NOTA = re.compile(r"\W*(?:(?:di|da|ma|e) )?(?:cui|ma|pero|meno|tranne|eccetto|salvo|esclus[oaie]|compres[oaie]|perche|non|solo che|less|except|of which|but)\b")


def _segna(g: dict, v: dict) -> None:
    """Quello che dice una riga va nel suo gruppo: le coppie, le note fra parentesi, e quello che avanza."""
    g["quanti"] += v["coppie"]
    g["note"] += [(n, False) for n in v["note"]]
    if r := v["resto"]:   # sulla stessa riga: «di cui 10 li ho fatti io» e' una nota; «macchiati» e «3 birre» sono altre voci, senza prezzo
        if _COMINCIA_UNA_NOTA.match(liscio(r)) and len(r.split()) > 2:
            g["note"].append((r, True))
        else:
            g["dubbi"].append(r)


def _gruppi_dal_testo(righe: list[str], saltate: set[int], listino: list[dict], excel: bool) -> list[dict] | None:
    """Stazione, e sotto «caffe' 140, acqua 36». [] = non ce ne sono; None = ce ne sono, ma il documento non si capisce tutto."""
    viste = [None if i in saltate or not re.search(r"\w", r) else _vista(r, listino, excel) for i, r in enumerate(righe)]
    piene = [i for i, r in enumerate(righe) if re.search(r"\w", r)]
    fitto = len(piene) > 5 and all(b - a > 1 for a, b in zip(piene, piene[1:]))   # un Word con una riga vuota fra tutte: le righe vuote non dicono niente
    gruppi, ora, vuota = [], None, True
    generali = []
    for i, v in enumerate(viste):
        if v is None:
            if i in saltate:
                ora, vuota = None, True
            vuota = vuota or not fitto
            continue
        poi = next((w for w in viste[i + 1:] if w and w["testo"]), None)
        if v["titolo"]:
            if not (nome := _nome_di_titolo(v["titolo"])):
                return None
            ora = _nuovo(nome, vuota, True)
            gruppi.append(ora)
            _segna(ora, v)
        elif v["coppie"]:
            if ora is None or vuota and ora["quanti"]:   # delle quantita' che non si sa di chi sono
                return None
            _segna(ora, v)
        elif v["testo"] and poi and poi["coppie"] and not poi["titolo"] and (nome := _nome_di_titolo(v["testo"])):
            ora = _nuovo(nome, vuota, v["testo"].rstrip().endswith(":"))
            gruppi.append(ora)
            ora["note"] += [(n, False) for n in v["note"]]
        elif ora is not None and (not vuota or not ora["quanti"]):
            if v["testo"] and fitto and not _innocua(v["testo"]):   # puo' parlare di tutti
                return None
            ora["note"] += [(n, False) for n in v["note"]]
            if v["testo"] and _quasi_una_coppia(v["testo"]):   # «birre 3», e nel listino le birre non ci sono
                ora["dubbi"].append(v["testo"])
            elif v["testo"]:
                ora["note"].append((v["testo"], False))
        else:
            generali.append(" ".join([v["testo"], *v["note"]]))
        vuota = False
    if len(gruppi) < 2 and not (gruppi and any(g["quanti"] for g in gruppi)):
        return []
    a_capo = [g for g in gruppi[1:] if not g["sola"]]
    if len({g["vuota"] for g in a_capo}) > 1 or a_capo and len(a_capo) < len(gruppi) - 1:   # uno col suo spazio sopra, o coi due punti, e uno no: uno dei due non e' un titolo
        return None
    if a_capo and not a_capo[0]["vuota"]:   # tutto attaccato: «Birre 3» in mezzo agli altri sembrerebbe un titolo
        basi = {re.sub(r"\d+", "#", liscio(g["nome"])) if re.search(r"\d", g["nome"]) else "" for g in gruppi}
        if len(basi) > 1 or len({g["nome"][0].islower() for g in gruppi}) > 1:
            return None
    return gruppi if all(map(_innocua, generali)) else None


def _gruppi_da_tabella(righe: list[str], saltate: set[int], listino: list[dict], excel: bool) -> list[dict] | None:
    """«Macchinetta | caffe' | te' | acqua», una riga per gruppo; o «Macchinetta | voce | quanti». [] = non e' una tabella cosi'; None = lo e', ma non si capisce tutta."""
    tabella = [(i, per_codice._celle(r)) for i, r in enumerate(righe) if i not in saltate and re.search(r"[|\t;]", r)]
    if len(tabella) < 3 or any(re.search(r"\w", r) and not _innocua(r) for i, r in enumerate(righe) if i not in saltate and i not in {k for k, _c in tabella} and not r.startswith("[Foglio: ")):
        return []
    testa = next((n for n, (_i, cc) in enumerate(tabella[:6]) if sum(_tutta_una_voce(c, listino, excel) >= 0 for c in cc) >= 2 and not any(re.search(r"\d", c) for c in cc if _tutta_una_voce(c, listino, excel) < 0)), None)
    gruppi: list[dict] = []
    if testa is not None:
        nomi = tabella[testa][1]
        colonne = [_tutta_una_voce(c, listino, excel) for c in nomi]
        chi = colonne.index(-1) if -1 in colonne else -1
        if chi < 0 or len({c for c in colonne if c >= 0}) != sum(c >= 0 for c in colonne):
            return None
        for _i, cc in tabella[testa + 1:]:
            cc = [*cc, *[""] * (len(nomi) - len(cc))]
            if len(cc) != len(nomi):
                return None
            if cc[chi] in _VUOTA:
                if any(c not in _VUOTA for c in cc):
                    return None
                continue
            g = _nuovo(cc[chi], True, True)
            for n, (c, v) in enumerate(zip(cc, colonne)):
                if n == chi or c in _VUOTA:
                    continue
                tt = _taglia(liscio(c), excel)
                if v >= 0:
                    if len(tt) != 1 or tt[0][0] != "q":
                        return None
                    g["quanti"].append((v, int(tt[0][1])))
                elif somme._DI_TOTALE.match(liscio(nomi[n])) and len(tt) == 1 and tt[0][0] == "q":
                    g["somma"] = int(tt[0][1])
                elif re.search(r"\d", c):   # un'altra colonna coi numeri: un acconto, i soldi trovati
                    return None
                else:
                    g["note"].append((f"{nomi[n]}: {c}" if _PESA.search(liscio(nomi[n])) or re.fullmatch(r"(?:si|no|x|ok)", liscio(c)) else c, False))
            if "somma" in g and g["somma"] != sum(q for _v, q in g["quanti"]):
                return None
            gruppi.append(g)
        return gruppi
    corpo = [(i, cc) for i, cc in tabella if any(re.search(r"\d", c) for c in cc)]
    if len(corpo) < 3 or len({len(cc) for _i, cc in corpo}) != 1 or len(tabella) - len(corpo) > 1:
        return []
    larga = range(len(corpo[0][1]))
    cosa = next((n for n in larga if all(_tutta_una_voce(cc[n], listino, excel) >= 0 for _i, cc in corpo)), None)
    quanti = [n for n in larga if all(re.fullmatch(r"\d{1,6}|[1-9]\d{0,2}(?:\.\d{3})+", cc[n]) for _i, cc in corpo)]
    chi = next((n for n in larga if n != cosa and all(re.search(r"[^\W\d_]", cc[n]) for _i, cc in corpo)), None)
    if cosa is None or chi is None or len(quanti) != 1:
        return []
    if any(c not in _VUOTA for _i, cc in corpo for n, c in enumerate(cc) if n not in (cosa, chi, quanti[0])):
        return None
    for _i, cc in corpo:
        g = next((g for g in gruppi if per_codice._nome(g["nome"]) == per_codice._nome(cc[chi])), None)
        if g is None:
            gruppi.append(g := _nuovo(cc[chi], True, True))
        g["quanti"].append((_tutta_una_voce(cc[cosa], listino, excel), int(_numero(cc[quanti[0]], excel)[1])))
    return gruppi


# Quello che in una nota puo' cambiare il conto: numeri, soldi, pezzi non pagati. «Gettoniera nuova» no.
_NUMERI_A_PAROLE = {p: n for n, pp in {1: "uno", 2: "due", 3: "tre", 4: "quattro", 5: "cinque", 6: "sei", 7: "sette", 8: "otto", 9: "nove", 10: "dieci", 11: "undici", 12: "dodici", 15: "quindici", 20: "venti",
                                         30: "trenta"}.items() for p in pp.split()}
_PESA = re.compile(r"\d|[€$£?%]|\b(?:annull\w*|disdett\w*|disdic\w*|storn\w*|sald[aoi]\w*|versat\w*|ritirat\w*|consegnat\w*|arrivat\w*|sospes\w*|sbagliat\w*|ricont\w*|conto|non|cancel\w*|" + "|".join(_NUMERI_A_PAROLE) + r"|mezz\w*|meta|dopp\w*|tripl\w*|pag[ahi]\w*|cost\w*|prezz\w*|euro|cent\w*|grat\w*|omagg\w*|offert\w*|offr\w*|regal\w*|scont\w*|meno|piu|togli\w*|tolt\w*|"
                   r"aggiun\w*|tranne|eccetto|salvo|esclus\w*|compres\w*|inclus\w*|tutt\w*|nessun\w*|niente|nulla|manc\w*|rott[oaie]|res[oaie]|restitui\w*|butta\w*|scadut\w*|prov[ao]\w*|prove|mi[eo]i?|idem|uguale|stess\w*|"
                   r"cont(?:a|are|at\w+|arl\w|eggi\w*)|quantit\w*|quant[oaie]|controll\w*|verific\w*|forse|circa|cred\w*|sicur\w*|bev\w*|mangia\w*|pres[oaie]|consumat\w*|soldi|incass\w*|dev\w*|dovev\w*|debit\w*|credit\w*|"
                   r"free|paid|pay|half|extra|less|more|only|not|except)\b")


def _innocua(testo: str) -> bool:
    """Una riga fuori dai gruppi che non tocca i conti: il titolo del documento, una data. «Sconto a tutti», «il caffe' da gennaio 0,60» no."""
    return not _PESA.search(_DATE.sub(" ", liscio(testo[:600])))


def _nomina(testo: str, listino: list[dict]) -> bool:
    tt = _taglia(liscio(testo))
    return any(_voce(tt, i, listino)[1] for i in range(len(tt)))


_UN_POSTO = re.compile(r"(?:tavol[oi]|uffici[oi]?|scal[ae]|pian[oi]|camer[ae]|stanz[ae]|aul[ae]|class[ei]|sal[ae]|grupp[oi]|squadr[ae]|under|negozi[oi]?|punt[oi]|post[oi]|via|piazza|repart[oi]|box|camp[oi]|banc[oi]|sed[ei]|filial[ei]|"
                       r"macchinett[ae]|distributor[ei]|bar|cas[ae]|appartament[oi]|intern[oi]|palazzin[ae]|edifici[oi]?|zon[ae]|settor[ei]|ombrellon[ei]|piazzol[ae]|cabin[ae]|scuol[ae]|client[ei]|table|room|office|floor|team|"
                       r"store|shop|unit|tisch|zimmer|klasse|chambre|salle|mesa)\b")


# ------------------------------------------------------------------ il documento intero

def leggi(documenti: dict, a_meta=()) -> dict | None:
    """{"dove": il documento coi gruppi, "listino": [{"nome", "prezzo"}], "gruppi": [{"nome", "quanti": [(voce, quanti)], "note": [(testo, da chiedere)], "dubbi": […]}]}. None = non e' un conto cosi', o non si capisce."""
    testi = {}
    for dove, testo in list((documenti or {}).items())[-20:]:
        if isinstance(testo, str) and re.search(r"\d", testo):
            testo = re.sub(r"\([^()]{0,400}\)", lambda m: " ".join(m[0].split()), testo)   # una nota fra parentesi andata a capo
            righe = [r.rstrip() for r in testo.splitlines()][:600]
            if dove.lower().endswith(".csv") and not re.search(r"[;\t|]", testo) and all(r.count(",") >= 2 for r in righe if r.strip()):
                righe = [r.replace(",", "|") for r in righe]
            testi[dove] = (righe, dove.lower().endswith(per_codice._FOGLI), testo)
    trovati, blocchi = [], []
    for dove, (righe, excel, testo) in testi.items():
        ll = _listini([r if not r.startswith("[Foglio: ") else "" for r in righe], excel)
        if ll is None:
            return None
        blocchi += [(dove, voci, quali) for voci, quali in ll]
    if not blocchi or len(blocchi) > 12:
        return None
    for dl, listino, quali in blocchi:
        for dove, (righe, excel, testo) in testi.items():
            saltate = quali if dove == dl else set()
            gruppi = _gruppi_da_tabella(righe, saltate, listino, excel) or _gruppi_dal_testo(righe, saltate, listino, excel)
            if gruppi is None:
                return None
            if len([g for g in gruppi if g["quanti"]]) >= 2:
                trovati.append((dl, dove, listino, gruppi))
    if len(trovati) != 1:   # due listini, o le quantita' in due documenti: quale vale?
        return None
    dl, dove, listino, gruppi = trovati[0]
    if any(d in a_meta or len(testi[d][2]) >= per_codice._TAGLIATO for d in (dl, dove)) or any(_NON_PER_ME.search(liscio(testi[d][2])) for d in {dl, dove}) or len(gruppi) > MASSIMO_GRUPPI:
        return None
    totale = [g for g in gruppi if somme._DI_TOTALE.match(liscio(g["nome"]))]
    gruppi = [g for g in gruppi if g not in totale]
    for t in totale:   # in fondo ha gia' sommato lui: se torna abbiamo letto bene tutto, se no no
        if t["note"] or t["dubbi"] or {v: sum(q for g in gruppi for w, q in g["quanti"] if w == v) for v, _q in t["quanti"]} != dict(t["quanti"]):
            return None
    usate = {v for g in gruppi for v, _q in g["quanti"]}
    if any(listino[v].get("a_meta") and v + 1 < len(listino) and v + 1 not in usate for v in usate):
        return None
    nomi = [per_codice._nome(g["nome"]) for g in gruppi]
    if len(gruppi) < 2 or len(set(nomi)) != len(nomi) or "" in nomi:
        return None
    basi = [re.sub(r"\d+", "#", n) for n in nomi]
    if any("#" in b and basi.count(b) < 2 and not g["sola"] and not _UN_POSTO.match(b) for g, b in zip(gruppi, basi)):   # «Tavolo 5», «Tavolo 6» si'; «Birre 3» in mezzo agli altri e' una voce senza prezzo
        return None
    for g in gruppi:
        for n, _x in g["note"]:
            for h in gruppi:
                if h is not g and len(k := per_codice._nome(h["nome"])) > 2 and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", per_codice._nome(n)):
                    h["dubbi"].append(n)
                    g["dubbi"].append(n)
    for g in gruppi:
        g["note"] = [(n, True) for n, chiedi in g["note"] if chiedi or _PESA.search(liscio(n)) or _nomina(n, listino)]
        if not g["quanti"]:
            g["dubbi"].append("senza quantita'")
    if sum(bool(g["dubbi"]) for g in gruppi) * 2 > len(gruppi):
        return None
    return {"dove": dove, "listino": listino, "gruppi": gruppi, "dove_i_prezzi": dl}


# ------------------------------------------------------------------ le note: una domanda chiusa per ognuna

_SCELTE = ("TOGLI <voce> <quanti> = nella quantita' sono contati anche dei pezzi che non vanno pagati",
           "AGGIUNGI <voce> <quanti> = ci sono altri pezzi da pagare, che nella quantita' non sono contati",
           "PREZZO <voce> <prezzo> = in questo posto la voce ha un altro prezzo")
_COMPITO = ("Per ogni posto c'e' scritto quanti pezzi, e quanto costa ognuno: il conto e' quantita' per prezzo. Sotto a un posto qualcuno ha scritto una NOTA. Il tuo compito e' uno solo: dire se la nota cambia il conto, "
            "e come. Rispondi solo con una di queste righe, o piu' d'una se la nota dice piu' cose:\n{}\nNON CAMBIA = la nota parla d'altro\n? = non e' chiaro, o servirebbe un altro conto\n"
            "Scrivi la voce com'e' scritta nell'elenco, e solo numeri che stanno nella nota. Niente altro: ne' spiegazioni, ne' totali.")
_RIGA = re.compile(r"\W*(togli|aggiungi|prezzo)\b\W*(\w[^\n]{0,58}?)\W{1,4}(\d{1,6}(?:[.,]\d{1,2})?)\s?(?:€|euro|pezzi|pz)?\W*")
# Con una di queste parole la nota tocca i conti: «non cambia» non puo' essere la risposta.
_TOCCA = re.compile(r"\b(?:annull\w*|disdett\w*|storn\w*|saldat\w*|versat\w*|non (?:\w{1,10} )?(?:ritirat|consegnat|arrivat|venut|pres)\w*|conto|sospes\w*|cancel\w*|off[er]\w*|omagg\w*|grat\w*|regal\w*|pag[ahi]\w*|meta|mezz\w*|dopp\w*|tripl\w*|scont\w*|meno|piu|togli\w*|tolt\w*|aggiun\w*|tranne|eccetto|salvo|esclus\w*|compres\w*|inclus\w*|rott[oaie]|res[oaie]|restitui\w*|"
                    r"butta\w*|scadut\w*|manc\w*|prov[ao]\w*|prove|cont(?:a|are|at\w+|arl\w|eggi\w*)|cost\w*|prezz\w*|bev\w*|mangia\w*|forse|circa|free|paid|half|less|more|except)\b")
_UN_GIORNO = re.compile(r"\b(?:il|dal|al|del|entro il)\s(?:[12]?\d|3[01])\b(?=\s*+(?:[.,;)]|$|(?:e|e'|al|si|ho|la|il|in)\b))")
_NON_SONO_PEZZI = re.compile(r"\b\d{1,3}\s(?:person\w{1,2}|copert[oi]|ospit[ei]|adult[oi]|bambin\w{1,2}|post[oi]|people|guests)\b|\b(?:camera|stanza|piano|interno|scala|int|tel|telefono|alle|ore|dalle|room)\.?\s\d[\d:. ]{0,14}(?!\d)")
_PAROLE_DI_UN_PREZZO = frozenset("qui qua invece pero solo costa costano sta stanno prezzo prezzi euro e uno cad cadauno ciascuno sempre here costs only price each".split())


def _euro(d) -> str:
    return f"{Decimal(str(d)):,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _domanda(g: dict, nota: str, listino: list[dict], colonna: str, come: int) -> list[dict]:
    """La domanda per una nota sola. come: 0, 1, 2 = le stesse cose in un altro ordine, perche' una risposta data a caso cambi."""
    voci = [f"- {listino[v]['nome']}: {q}, prezzo {_euro(listino[v]['prezzo'])}" for v, q in _somma(g).items()]
    return [{"role": "system", "content": _COMPITO.format("\n".join(_SCELTE if come != 1 else _SCELTE[::-1]))},
            {"role": "user", "content": f"POSTO: {g['nome']}\n" + "\n".join(voci[::-1] if come else voci) + (f"\nIl conto va nella colonna: {colonna}" if colonna else "") + f"\nNOTA: {nota[:400]}"}]


def _somma(g: dict) -> dict[int, int]:
    fuori: dict[int, int] = {}
    for v, q in g["quanti"]:
        fuori[v] = fuori.get(v, 0) + q
    return fuori


def _capita(detto, nota: str, g: dict, listino: list[dict]) -> frozenset | None:
    """{("togli", voce, quanti)} da quello che ha risposto, () se non cambia niente. None = non si capisce, o dice una cosa che nella nota non c'e'."""
    righe = [r.strip() for r in liscio(str(detto or "")[:1500]).splitlines() if re.search(r"\w|\?", r)]
    n = _NON_SONO_PEZZI.sub(" ", _UN_GIORNO.sub(" ", _DATE.sub(" ", liscio(nota))))
    pezzi = _taglia(n)
    numeri = [v for k, v, *_ in pezzi if k in "qs"] + [Decimal(_NUMERI_A_PAROLE[v]) for k, v, *_ in pezzi if k == "p" and _NUMERI_A_PAROLE.get(v, 0) > 1]
    if not righe or len(righe) > 6 or any(k == "?" and v != "?" for k, v, *_ in pezzi):
        return None
    if all(re.fullmatch(r"\W*non cambia\W*", r) for r in righe):
        return frozenset() if not numeri and not _TOCCA.search(n) else None
    quanti, fuori, usati = _somma(g), set(), []
    dette = {v for i in range(len(pezzi)) if (v := _voce(pezzi, i, listino)[0]) >= 0}
    for r in righe:
        if not (m := _RIGA.fullmatch(r)):
            return None
        v, x = _tutta_una_voce(m[2], listino), Decimal(m[3].replace(",", "."))
        if v not in quanti or v not in dette and (dette or len(quanti) > 1) or x not in numeri and not (x == 1 and re.search(r"\buno\b", n)):   # la voce la deve dire la nota, e il numero pure
            return None
        era = listino[v]["prezzo"]
        if m[1] == "prezzo" and not era / 5 <= x <= era * 5 or m[1] != "prezzo" and (x != int(x) or x <= 0 or m[1] == "togli" and x > quanti[v]):
            return None
        fuori.add((m[1], v, x))
        usati.append(x)
    return frozenset(fuori) if set(numeri) <= set(usati) and len({(c, v) for c, v, _x in fuori}) == len(fuori) else None


def _a_regole(nota: str, g: dict, listino: list[dict]) -> frozenset | None:
    """«qui il caffe' costa 0,40»: una voce, un prezzo, e nessun'altra parola che non si sa. None = si chiede."""
    tt = _taglia(liscio(nota))
    v, n = next(((v, i) for i in range(len(tt)) if (v := _voce(tt, i, listino)[0]) >= 0), (-1, 0))
    if v < 0:
        return None
    resto = tt[:n] + tt[n + _voce(tt, n, listino)[1]:]
    prezzi = [x for k, x, *_ in resto if k == "s"]
    if len(prezzi) != 1 or any(k == "p" and x not in _PAROLE_DI_UN_PREZZO or k in "q?" for k, x, *_ in resto):
        return None
    return _capita(f"prezzo {listino[v]['nome']} {prezzi[0]}", nota, g, listino)


async def _chiedi_la_nota(g: dict, nota: str, listino: list[dict], colonna: str, chiedi) -> frozenset | None:
    """Che cosa cambia la nota. Due risposte uguali, e una terza volta solo nel dubbio. None = non e' chiara, o non risponde nessuno."""
    if (gia := _a_regole(nota, g, listino)) is not None:
        return gia

    async def una(come: int) -> frozenset | None:
        try:
            return _capita(await chiedi(_domanda(g, nota, listino, colonna, come), GETTONI), nota, g, listino)
        except Exception as exc:  # noqa: BLE001 - senza risposta la nota resta non chiara, e si dice
            print(f"[pezzi per prezzo] la domanda sulla nota: {type(exc).__name__}")
            return None
    prima, seconda = await asyncio.gather(una(0), una(1))
    if prima == seconda:
        return prima
    terza = await una(2)
    return terza if terza is not None and terza in (prima, seconda) else None


# ------------------------------------------------------------------ il conto

def _conto(g: dict, listino: list[dict], cambi: list[frozenset]) -> tuple[Decimal, str, str]:
    """(quanto fa, gli addendi in vista, che cosa si e' cambiato per le note)."""
    tolti, in_piu, prezzi = {}, {}, {}
    for che, v, x in (c for cc in cambi for c in cc):
        if che == "prezzo":
            prezzi[v] = x
        else:
            dove = tolti if che == "togli" else in_piu
            dove[v] = dove.get(v, 0) + int(x)
    fa, addendi, detti = Decimal(0), [], []
    for v, q in _somma(g).items():
        p, t, a = prezzi.get(v, listino[v]["prezzo"]), tolti.get(v, 0), in_piu.get(v, 0)
        fa += (q - t + a) * p
        if q or a:
            addendi.append((f"({q}" + (f" - {t}" if t else "") + (f" + {a}" if a else "") + ")" if t or a else str(q)) + f" x {_euro(p)}")
        nome = listino[v]["nome"].lower()
        detti += [f"{t} {nome} non contati"] * bool(t) + [f"{a} {nome} contati in più"] * bool(a) + [f"{nome} a {_euro(p)}"] * (v in prezzi)
    return fa, " + ".join(addendi) or "0", ", ".join(detti)


# ------------------------------------------------------------------ che cosa vuole l'utente

_COL_ALTRO = re.compile(r"\b(?:differenz\w*|rest[oi]|manc\w*|util[ei]|guadagn\w*|margin\w*|sald[oi]|avanz\w*|scont\w*|iva|nett[oi]|lord[oi]|percent\w*|accont\w*|anticip\w*|note?|nota|dat[ae]|quand[oi]|ore|"
                        r"pezz\w*|quantit\w*|q\.?ta|numer\w*|quant[eai]|vendut\w*|consegnat\w*|arrivat\w*|ordinat\w*|consumat\w*|difference|quantity|qty|pieces|change|left|tax)\b|%")
_COL_SOLDI = re.compile(r"[€$£]|\b(?:incass\w*|import[oi]|cont[oi]|dovut[oi]|deve|devono|da pagare|prezz[oi]|cost[oi]|spes[ae]|ricav[oi]|sold[io]|euro|quot[ae]|da riscuotere|amount|due|price|cost|bill|revenue|"
                        r"betrag|montant|importe|valor)\b")
_COL_ATTESO = re.compile(r"\b(?:total[ei]|somm[ae]|valore|dov(?:ev|rebb)\w*|attes[oi]|previst[oi]|calcolat[oi]|teoric[oi]|giust[oi]|expected|should|soll|attendu|esperad[oa])\b")
_SOLDI = re.compile(r"[€$£]|\b(?:sold[io]|prezz\w{1,3}|incass\w*|pag\w*|cost[aoi]\w*|spes[ae]|spend\w*|euro|cassa|ricav\w*|guadagn\w*|money|cash|prices?|pay\w*|cost|geld|preis\w*|argent|prix|dinero|precios?|dinheiro|precos?)\b")
_QUANTO_FA = re.compile(
    r"\bquanto\s(?:mi\s|ci\s|gli\s|le\s|si\s)?(?:dev\w*|dov\w*|pag\w*|incass\w*|cost\w*|spen\w*|spes\w*|guadagn\w*|fa|fanno|fare|fatto|vien\w*|veng\w*|vale|valgono|ha\s\w+|hanno\s\w+|ho\s\w+|abbiamo\s\w+)\b|"
    r"\bquant[ie]\s(?:sold[io]|euro)\b|\b(?:il|i|fammi i|fai i|fare i)\scont[oi]\s(?:di|dei|delle|degli|del|per|a|ad)\b|\bda\s(?:pagare|incassare|riscuotere)\b|\bl['’]incasso\b|\bgli\sincassi\b|"
    r"\bhow\smuch\b|\bwie\s?viel\b|\bcombien\b|\bcuanto\b")


def _colonna_va_bene(colonna: str, t: str) -> bool:
    """La colonna nominata e' quella dei soldi: «Conto», «Da incassare»; «Dovevano esserci» e «Totale», se di soldi si parla. «Pezzi venduti», «Differenza» e «Note» no."""
    c = liscio(colonna)
    return not _COL_ALTRO.search(c) and bool(_COL_SOLDI.search(c) or _COL_ATTESO.search(c) and _SOLDI.search(t))


def _la_colonna(chiesto: str) -> str:
    """Il nome della colonna che ha detto l'utente, com'e' scritto: «la colonna «Dovevano esserci»»."""
    if m := re.search(r"(?i)\bcolonn[ae]\s{1,3}(?:dell[ae]\s|dei\s|del\s)?[«\"“']([^»\"”'\n]{2,60})[»\"”']", chiesto):
        return m[1].strip()
    m = pronti_fogli._LA_COLONNA.search(chiesto)
    return " ".join(re.split(r"\s(?:con|per|e|di|del|in|nel|che|dove|sul|a)\s", m["che"])[0].split()[:4]) if m else ""


def vuole(chiesto) -> bool:
    """Vuole sapere quanti soldi fanno, gruppo per gruppo, o li vuole in una colonna. Poi contano i documenti: senza un listino e delle quantita' non c'e' niente da fare."""
    t = liscio(chiesto[:6000]) if isinstance(chiesto, str) else ""
    if not t or _NON_PER_ME.search(t) or any(k == "s" for k, *_ in _taglia(_DATE.sub(" ", t))):   # un prezzo detto da lui cambia il listino
        return False
    colonna = _la_colonna(chiesto[:6000])
    return _colonna_va_bene(colonna, t) if colonna else bool(_QUANTO_FA.search(t))


_NON_CI_SCRIVA = re.compile(r"\b(?:non|senza)\s(?:\w{1,12}\s){0,2}?(?:scriv\w*|riemp\w*|compil\w*|inserir\w*|metter\w*)|\bnon\s(?:me\s)?(?:l[oa]\s)?tocc\w*\s(?:niente|nulla|il foglio|la colonna)|"
                            r"\b(?:compilo|riempio|scrivo|metto|faccio|completo)\s(?:poi\s|dopo\s)?io\b|\bio\s(?:l[oa]\s)?(?:compilo|riempio|scrivo|metto|faccio)\b|\b(?:do not|don't)\s(?:write|fill|touch)")


def _ci_scrive(chiesto) -> bool:
    """La colonna la vuole riempita, e da Jack: «nel foglio non scrivere niente», «la compilo io» no."""
    return pronti_fogli.dentro(str(chiesto or "")) and not _NON_CI_SCRIVA.search(liscio(str(chiesto or "")[:6000]))


def _uno_di(nomi: list[str]) -> str:
    """Una delle parole di quei nomi, anche al plurale. "" = non ce n'e'."""
    parole = dict.fromkeys(re.escape(p[:max(3, len(p) - 1)]) for x in nomi for p in re.findall(r"[^\W\d_]{3,}", liscio(x)) if p not in _PICCOLE)
    return rf"(?:{'|'.join(list(parole)[:200])})\w{{0,3}}" if parole else ""


_CAMBIA_IL_CONTO = re.compile(r"\b(?:meta|mezz[oi]?\s?prezzo|dimezz\w*|arroton\w*|senza (?:i )?centesimi|cifra tonda|gratis|gratuit\w*|omagg\w*|offro|offre|offri\w*|regal\w*|raddopp\w*|doppi[oa]|divid\w*|divis[oaie]|a testa|copert[oi]|"
                              r"gia (?:pagat|saldat|dat|versat)\w*|(?:hanno|ha) gia|non (?:l[oaie] )?(?:pag\w*|cont(?:are|arl\w|a|i)\b)|adesso costa|ora costa|ancora|free|half|round\w*)\b")


def _dice_altro(t: str, letto: dict) -> bool:
    """Nella richiesta c'e' un'eccezione: «senza contare le merendine», «solo per la Stazione», «alla Cartiera 10 caffe' li ho fatti io»."""
    if _CAMBIA_IL_CONTO.search(t):
        return True
    voci, gruppi, senza = _uno_di([v["nome"] for v in letto["listino"]]), _uno_di([g["nome"] for g in letto["gruppi"]]), _DATE.sub(" ", t)
    tutti = "|".join(filter(None, (voci, gruppi)))
    if tutti and re.search(rf"\b(?:sol[oi]|soltanto|solamente|tranne|eccetto|salvo|senza|esclus\w{{1,6}}|a parte|non contare|non mettere|togli\w{{0,6}}|lascia\w{{0,6}}|salta\w{{0,6}}|only|except|without)\s(?:\w{{1,12}}\s){{0,3}}(?:{tutti})\b", t):
        return True
    numerati = any(re.search(r"\d", g["nome"]) for g in letto["gruppi"])   # «al tavolo 2» non e' un'eccezione
    return bool(voci and re.search(rf"\b\d{{1,6}}\s(?:x\s|di\s|dei\s|delle\s|pezzi\sdi\s)?{voci}\b|\b{voci}\W{{1,3}}(?:\w{{1,12}}\s){{0,2}}\d{{1,6}}\b", senza)
                or gruppi and not numerati and re.search(rf"\b{gruppi}\W{{1,3}}(?:\w{{1,12}}\s){{0,2}}\d{{1,6}}\b", senza))


_NEUTRE = frozenset(
    "il lo la i gli le l un uno una a ad al allo alla ai agli alle all da dal dallo dalla dai dagli dalle dall di del dello della dei degli delle dell d in nel nello nella nei negli nelle nell su sul sullo sulla sui sugli sulle sull con per tra fra e ed o c ci ce che chi cui "
    "si mi ti me te ne se ho ha hai hanno e' sono sta stanno sia era erano quello quella quelli quelle questo questa questi queste questa' lui lei loro io tu suo sua suoi sue mio mia miei mie "
    "quanto quanta quanti quante quale quali come dove cosa ogni ognuno ognuna ciascuno ciascuna tutti tutte tutto tutta stesso stessa entrambi uno persona persone cliente clienti riga righe nome nomi "
    "deve devono dovra dovranno doveva dovevano devo pagare paga pagano pagato incassare incasso incassato incassi dovevano esserci esserci costa costano costo spende spesa speso spendo fa fanno viene vengono totale totali somma importo importi conto conti soldi euro prezzo prezzi listino cassa "
    "foglio fogli file documento documenti colonna colonne tabella casella caselle elenco lista appunti testo excel word txt xlsx csv docx pdf cartella cartelle desktop scrivania download pc computer programma "
    "fai fare fammi fatto calcola calcolami calcolare riempi riempimi riempire compila compilami compilare completa completami scrivi scrivimi scrivere scritto scritta scritti scritte segna segnami segnato metti mettimi mettere inserisci dimmi dirmi dici dammi guarda leggi trovi trova apri "
    "serve servono servirebbe vorrei voglio puoi potresti riesci devi poi dopo alla fine grazie favore piacere ciao jack allora ok dentro sotto sopra accanto li la qui gia' "
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedi martedi mercoledi giovedi venerdi sabato domenica oggi ieri stasera sera mattina pomeriggio "
    "the of to in on for each every all how much does do they have pay owe please and what is are my me i fill column sheet file table total amount write put tell".split())
_DIVERSO = "se la si segue, qualcuno paga di più o di meno"
# Parole che in una frase cosi' cambiano quasi sempre il conto: qui non si chiede, si tace. L'AI piccola «chi ne prende piu' di tre ne paga tre» e «la prima non la paga» non le vedeva.
_SOSPETTA = re.compile(r"\b(?:pag\w*|offr\w*|scont\w*|servizio|manc[ie]a?|iva|supplement\w*|maggiora\w*|aggiung\w*|aggiunt\w*|togli\w*|tolt[oaie]|leva\w*|scal[aio]\w*|detra\w*|prim[aoie]|second[aoie]|terz[aoie]|ultim[aoie]|piu di|meno di|oltre|al massimo|almeno|fino a|a partire|"
                       r"euro|€|per ?cento|percentual\w*|prezz[io] (?:vecchi\w*|nuov\w*|divers\w*|dell\w*|di|del|pieno|scontat\w*)|listino (?:vecchio|nuovo|dell\w*|di|del)|abbuon\w*|credito|acconto|anticip\w*|promess\w*|regal\w*|free|discount|tip|vat|extra)\b|%")
_LA_TARIFFA = re.compile(r"\d{1,6}(?:[.,]\d{1,3})?\s?(?:€|euro|eur|centesimi|cent)\s?(?:/|a|al|all|allo|alla|per|ogni|each|per ogni)\b['’]?\s?[^\W\d_]{0,20}")
_FRASE_PER_FRASE = "Rispondi solo con una riga per ogni frase: il numero e poi SI oppure NO. Nient'altro."


def _con_altre_parole(chiesto: str, noti: list[str]) -> list[str]:
    """Le frasi della richiesta dove resta qualche parola che non e' il lavoro, ne' un nome dei documenti o di un file."""
    suoi = {p for x in noti for p in re.findall(r"[^\W\d_]{2,}", liscio(str(x)[:300]))}
    senza_file = re.sub(r"[\w'’()-]{1,80}(?: [\w'’()-]{1,40}){0,4}\.(?:txt|xlsx?|csv|docx?|pdf|odt|ods)\b", " il file ", chiesto[:4000])
    fuori = []
    for f in re.split(r"(?<=[^\d\s])[.!?;\n]+(?=\s|$)|\n", senza_file):
        if any(p not in _NEUTRE and p not in suoi and not any(len(s) > 3 and p[:-1] == s[:-1] for s in suoi) for p in re.findall(r"[^\W\d_]{2,}", liscio(f))):
            fuori.append(" ".join(f.split())[:400])
    return fuori


def tutte_no(m: list[dict]) -> str:
    """Per le prove: «no» a ogni frase, come fa l'AI vera quando la richiesta non cambia il conto."""
    return "\n".join(f"{n} NO" for n, _ in enumerate(re.findall(r"(?m)^\d{1,2}\. ", str(m[-1]["content"])), 1))


async def un_altro_modo(stato: dict, chiesto: str, noti: list[str], come: str, chiedi) -> bool:
    """Nella richiesta c'e' scritto di fare il conto in un altro modo, con parole che le regole non conoscono? Lo dice un'AI, frase per frase (tutta insieme rispondeva sempre NO, anche a «il servizio aggiungilo tu»: provato il 26/12/2026).
    Se non risponde, nel dubbio si': un conto dato per certo e sbagliato e' peggio di niente."""
    frasi = _con_altre_parole(chiesto, noti)
    if not frasi:
        return False
    detti = stato.setdefault("altro_modo", {})
    if come not in detti:
        if len(frasi) > 12 or any(_SOSPETTA.search(_LA_TARIFFA.sub(" ", liscio(f))) for f in frasi):
            return True
        try:
            r = liscio(str(await chiedi([{"role": "system", "content": _FRASE_PER_FRASE}, {"role": "user", "content": (
                f"Un cliente vuole sapere quanto deve pagare ognuno: {come}, e basta. Nella sua richiesta ci sono anche queste frasi.\n\nFRASI:\n" + "\n".join(f"{n}. {f}" for n, f in enumerate(frasi, 1))
                + f"\n\nPer ogni frase: {_DIVERSO} di {come} (uno sconto, un'aggiunta, qualcuno o qualcosa che non si conta, un altro prezzo)? SI oppure NO.")}], 20 + 12 * len(frasi)) or ""))
            detti[come] = [m[2] for m in re.finditer(r"(?m)^\W{0,6}(\d{1,2})\W{1,6}(si|no)\b", r)] != ["no"] * len(frasi)
        except Exception as exc:  # noqa: BLE001 - senza risposta non si da' per certo un conto che forse era un altro
            print(f"[pezzi per prezzo] la domanda sulla richiesta: {type(exc).__name__}")
            return True
    return detti[come]


def _parola_comune(gruppi: list[dict]) -> str:
    """«Tavolo 5», «Tavolo 6»: nel foglio, sotto a «Tavolo», c'e' solo 5 e 6."""
    prime = {liscio(g["nome"]).split()[0] for g in gruppi}
    return next(iter(prime)) if len(prime) == 1 and all(len(g["nome"].split()) > 1 for g in gruppi) else ""


def _col_nome_intero(testo: str, comune: str) -> str:
    """Il foglio con «tavolo 5» al posto di 5, nella colonna che si chiama «Tavolo»: solo per trovare le righe."""
    fuori, col = [], None
    for r in str(testo).splitlines():
        celle = per_codice._celle(r) if "|" in r else []
        if r.startswith("[Foglio: "):
            col = None
        elif col is None and comune in (nomi := [liscio(c) for c in celle]):
            col = nomi.index(comune)
        elif col is not None and len(celle) > col and re.fullmatch(r"\d{1,4}", celle[col]):
            celle[col] = f"{comune} {celle[col]}"
            r = " | ".join(celle)
        fuori.append(r)
    return "\n".join(fuori)


def _quelli_nominati(documenti: dict, chiesto: str) -> dict:
    """Solo il file e la linguetta che ha nominato. Piu' d'uno che andrebbe bene, e non ha detto quale: nessuno."""
    t = liscio(chiesto)
    detti = [liscio(_corto(x).lstrip("*")) for x in pronti_fogli.nominati(chiesto)]
    fogli = [d for d in documenti if d.lower().endswith(per_codice._FOGLI)]
    fuori = {}
    for d, testo in documenti.items():
        if d in fogli:
            if len(fogli) > 1 and detti and not any(liscio(_corto(d)).endswith(x) or x.endswith(liscio(_corto(d))) for x in detti):
                continue
            pezzi = re.split(r"(?m)^(?=\[Foglio: )", str(testo))
            linguette = [(re.match(r"\[Foglio: ([^\]\n]{1,60})\]", p)[1], p) for p in pezzi if p.startswith("[Foglio: ")]
            if len(linguette) > 1:
                dette = [p for n, p in linguette if re.search(rf"(?<!\w){re.escape(liscio(n))}(?!\w)", t)]
                uguali = {tuple(per_codice._celle(p.split("\n")[1])) for _n, p in linguette if len(p.split("\n")) > 1}
                if len(dette) == 1:
                    testo = "[Foglio: -]\n\n" + dette[0]   # due linguette: cosi' nella chiamata resta il nome
                elif len(uguali) < len(linguette):
                    continue
        fuori[d] = testo
    return fuori


def _il_suo_foglio(stato: dict, letto: dict, chiesto: str) -> dict | None:
    """Il foglio con una riga per gruppo e la colonna vuota che ha nominato l'utente: {"dove", "foglio", "chi", "colonna", "nomi": {gruppo: com'e' scritto li'}, "senza": [righe del foglio che nel documento non ci sono]}."""
    t, comune = liscio(chiesto), _parola_comune(letto["gruppi"])
    documenti = _quelli_nominati(stato.get("documenti_letti") or {}, chiesto)
    for prima, dd in (("", documenti), *([(comune + " ", {d: _col_nome_intero(testo, comune) for d, testo in documenti.items()})] if comune else [])):
        f = per_codice._foglio({"documenti_letti": dd}, {n: ("", g["nome"], [0.0]) for n, g in enumerate(letto["gruppi"])}, chiesto)
        if not f:
            continue
        for r in f["corpo"]:
            r[f["chi"]] = r[f["chi"]].removeprefix(prima)
        vuote = [i for i, n in enumerate(f["nomi"]) if n not in _VUOTA and all(r[i] in _VUOTA for r in f["corpo"])]
        meta = f["meta"] if f["meta"] is not None else vuote[0] if len(vuote) == 1 and not _la_colonna(chiesto) else None
        if meta is None or not _colonna_va_bene(f["nomi"][meta], t):
            continue
        nomi = {letto["gruppi"][k]["nome"]: r[f["chi"]] for r, k in zip(f["corpo"], f["quali"]) if k is not None}
        return {"dove": f["dove"], "foglio": f["foglio"], "chi": f["nomi"][f["chi"]], "colonna": f["nomi"][meta], "nomi": nomi, "righe": list(nomi.values()), "senza": [r[f["chi"]] for r, k in zip(f["corpo"], f["quali"]) if k is None],
                "altri": {r[f["chi"]]: [v for c in r if (v := _valore(c)) is not None] for r in f["corpo"]}}
    return None


def _numero_json(d: Decimal) -> int | float:
    return int(d) if d == int(d) else float(d)


def _chiamata(z: dict, solo_vuote: bool = True) -> tuple[str, dict]:
    f = z["foglio"]
    return ("pc_foglio", {"file": [f["dove"]], **({"foglio": f["foglio"]} if f["foglio"] else {}), "che": "compila", "righe": [{f["chi"]: n, f["colonna"]: v} for n, v in z["valori"].items() if n in f["righe"]], **({"solo_vuote": True} if solo_vuote else {})})


def _scritta(c: tuple[str, dict]) -> str:
    return f"{c[0]} {json.dumps(c[1], ensure_ascii=False)}"


def _corto(dove: str) -> str:
    return re.split(r"[\\/]", str(dove))[-1]


async def nota(stato: dict, chiesto, chiedi) -> str:
    """I conti gia' fatti, sotto ai documenti appena letti. chiedi(messaggi, gettoni): la domanda chiusa a un'AI. "" = non e' un lavoro cosi', o non si capisce."""
    chiesto = str(chiesto or "")[:6000]
    if vuole(chiesto) and stato.get("pezzi_per_prezzo") and not leggi(stato.get("documenti_letti") or {}, stato.get("letti_a_meta") or ()):
        f = (stato.pop("pezzi_per_prezzo") or {}).get("foglio")
        for lista in ("da_fare_lei", "manca_di_sicuro"):
            if f and stato.get(lista):
                stato[lista] = [c for c in stato[lista] if not (c[0] == "pc_foglio" and c[1].get("file") == [f["dove"]] and c[1].get("che") == "compila")]
        return ""
    if not vuole(chiesto) or not (letto := leggi(stato.get("documenti_letti") or {}, stato.get("letti_a_meta") or ())) or _dice_altro(liscio(chiesto), letto):
        return ""
    listino, f = letto["listino"], _il_suo_foglio(stato, letto, chiesto)
    if await un_altro_modo(stato, chiesto, [*(v["nome"] for v in listino), *(g["nome"] for g in letto["gruppi"]), _la_colonna(chiesto), *(stato.get("documenti_letti") or {})], "quantità per prezzo", chiedi):
        return ""
    prima = stato.get("pezzi_per_prezzo") or {}
    if not f and (era := prima.get("foglio")) and prima.get("documento") == letto["dove"]:   # la colonna adesso e' piena: e' sempre quella
        f = era
    colonna = f["colonna"] if f else _la_colonna(chiesto)
    capite, da_chiedere = stato.setdefault("note_dei_pezzi", {}), []
    for g in letto["gruppi"]:
        if not g["dubbi"]:
            da_chiedere += [(g, n) for n, _x in g["note"] if (g["nome"], n) not in capite]
    if da_chiedere:
        for (g, n), r in zip(da_chiedere, await asyncio.gather(*(_chiedi_la_nota(g, n, listino, colonna, chiedi) for g, n in da_chiedere[:MASSIMO_NOTE]))):
            capite[(g["nome"], n)] = r
    z = {"documento": letto["dove"], "foglio": f, "valori": {}, "addendi": {}, "eccezioni": {}, "non_chiare": {}, "altri": {}, "scritte": prima.get("scritte") or {}}
    for g in letto["gruppi"]:
        nome = f["nomi"].get(g["nome"], g["nome"]) if f else g["nome"]
        cambi = [capite.get((g["nome"], n)) for n, _x in g["note"]]
        if g["dubbi"] or None in cambi:
            z["non_chiare"][nome] = (g["dubbi"] or [n for (n, _x), c in zip(g["note"], cambi) if c is None])[0]
            continue
        fa, addendi, detto = _conto(g, listino, cambi)
        z["valori"][nome], z["addendi"][nome] = _numero_json(fa), f"{addendi} = {_euro(fa)}"
        z["altri"][nome] = _altri_numeri(g, listino, cambi) | set(f.get("altri", {}).get(nome, []) if f else [])
        if detto:
            z["eccezioni"][nome] = detto
    if len(z["valori"]) < 2:
        return ""
    stato["pezzi_per_prezzo"] = z
    detto = _da_dire(z, chiesto)
    if stato.get("pezzi_detti") == detto:
        return ""
    stato["pezzi_detti"] = detto
    if f and not z["scritte"] and _ci_scrive(chiesto):
        al_posto_suo.promessa(stato, [_chiamata(z)])
    return detto


def _altri_numeri(g: dict, listino: list[dict], cambi: list[frozenset]) -> set[Decimal]:
    """Quantita', prezzi, e quanto fa ogni voce di quel gruppo: detti accanto al suo nome non sono un conto sbagliato."""
    suoi, noti = _somma(g), {x for cc in cambi for _c, _v, x in cc}
    prezzi = {listino[v]["prezzo"] for v in suoi} | noti
    quanti = {Decimal(q) for q in suoi.values()} | {q - x for q in suoi.values() for x in noti} | noti
    return prezzi | quanti | {q * p for q in quanti for p in prezzi}


def _da_dire(z: dict, chiesto: str) -> str:
    f, in_tutto = z["foglio"], sum((Decimal(str(v)) for v in z["valori"].values()), Decimal(0))
    fuori = (f"\n\nCONTI GIA' FATTI da Jack su «{_corto(z['documento'])}», quantita' per prezzo: sono esatti, usa questi e non rifarli a mente.\n"
             + "\n".join(f"- {n}: {a}" + (f" ({z['eccezioni'][n]}, come dice la nota)" if n in z["eccezioni"] else "") for n, a in z["addendi"].items())
             + f"\n- {'tutti insieme' if not z['non_chiare'] else 'questi insieme'}: {_euro(in_tutto)}")
    for n, che in z["non_chiare"].items():
        fuori += f"\nNON CALCOLATO: {n}. Non e' chiaro «{che[:200]}»: " + ("lascia vuota la sua casella, e " if f else "") + "di' all'utente che lo deve chiarire lui."
    if f and f["senza"]:
        fuori += f"\nNel foglio c'e' anche {', '.join(f['senza'][:10])}, che nel documento non c'e': lascia vuoto e dillo."
    if z["eccezioni"]:
        fuori += "\nNella risposta di' anche che ne hai tenuto conto: " + "; ".join(f"{n}, {d}" for n, d in z["eccezioni"].items()) + "."
    return fuori + (f"\nPer riempire la colonna «{f['colonna']}», la chiamata pronta: {_scritta(_chiamata(z))}" if f and _ci_scrive(chiesto) else "")


def da_leggere(stato: dict, chiesto) -> tuple[str, dict] | None:
    """I conti ci sono, e il foglio dove vanno l'ha solo guardato: per scrivere la chiamata servono i nomi delle righe, com'e' scritto li'."""
    z = stato.get("pezzi_per_prezzo")
    if not z or z["foglio"] or not isinstance(chiesto, str) or not _ci_scrive(chiesto):
        return None
    letti, colonna = {_corto(d).lower() for d in stato.get("documenti_letti") or ()}, liscio(_la_colonna(chiesto))
    visti = [d for d, com_e in (stato.get("fogli_visti") or {}).items() if _corto(d).lower() not in letti and colonna and any(liscio(n) == colonna for cc in pronti_fogli.colonne(com_e).values() for n in cc.values())]
    return ("pc_file_leggi", {"azione": "leggi", "file": visti}) if len(visti) == 1 else None


# ------------------------------------------------------------------ il numero sbagliato, prima che ci arrivi

def _valore(x) -> Decimal | None:
    """Il numero che sta per scrivere, o che c'e' nella casella: 103.3, «103,30 €», «=75*0,5+14*0,7». None = non e' un numero, o e' una formula che guarda altre caselle."""
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return Decimal(str(x)) if abs(x) < 1e12 else None
    t = re.sub(r"[€$£]|\beuro?\b|\s", "", str(x).strip()[:300].lower())
    if t.startswith("="):
        return _formula(t[1:].replace(",", "."))
    segno, t = (-1, t[1:]) if t.startswith("-") else (1, t)
    if re.fullmatch(r"\d{1,9}(?:\.\d{1,10})?", t):   # come lo scrive il foglio: «103.3»
        return segno * Decimal(t)
    che, v = _numero(t, False) if t[:1].isdigit() else ("?", None)
    return None if che == "?" else segno * v


def _formula(t: str) -> Decimal | None:
    """«75*0.5+14*0.7», «(160-10)*0.5»: solo numeri, si puo' rifare."""
    if not re.fullmatch(r"[\d.+*()-]{1,300}", t):
        return None
    try:
        fa = Decimal(0)
        for pezzo in re.findall(r"[+-]?(?:\([^()]*\)|[^()+-])+", t):
            prodotto = Decimal(-1 if pezzo.startswith("-") else 1)
            for x in pezzo.lstrip("+-").split("*"):
                prodotto *= sum((Decimal(n) for n in re.findall(r"[+-]?[\d.]+", x.strip("()"))), Decimal(0))
            fa += prodotto
        return fa
    except ArithmeticError:
        return None


def _suo(z: dict, testo) -> str | None:
    """Di quale gruppo parla: «Mercato», «la riga del Mercato». None = nessuno, o piu' d'uno."""
    t = per_codice._nome(str(testo or "")[:200])
    trovati = [n for n in (*z["valori"], *z["non_chiare"]) if (k := per_codice._nome(n)) and (k == t or len(k) > 2 and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", t))]
    return next((n for n in trovati if per_codice._nome(n) == t), trovati[0] if len(trovati) == 1 else None)


def _e_quel_foglio(z: dict, file) -> bool:
    file = [file] if isinstance(file, str) else list(file or []) if isinstance(file, (list, tuple)) else []
    return not file or _corto(z["foglio"]["dove"]).lower() in [_corto(x).strip().lower() for x in file]


def _uguale(scritto: Decimal | None, giusto) -> bool:
    return scritto is not None and abs(scritto - Decimal(str(giusto))) < Decimal("0.005")


def sbagliati(stato: dict, a: dict) -> str:
    """Sta per scrivere in quella colonna un numero che non e' quello del conto, o le righe senza i numeri. La seconda volta identica passa: poi si rilegge il foglio, e si rimette a posto. Una tabella incollata dentro
    a una casella invece mai: quella non si rimette da sola."""
    z = stato.get("pezzi_per_prezzo")
    if not z or not z["foglio"] or not _e_quel_foglio(z, a.get("file")):
        return ""
    f, che = z["foglio"], a.get("che")
    colonna, firma = per_codice._nome(f["colonna"]), json.dumps([a.get(k) for k in ("che", "righe", "quale", "colonna", "valore", "cerca", "testo")], ensure_ascii=False, sort_keys=True, default=str)[:20_000]
    incolla = a.get("azione") == "cambia_testo"
    if stato.get("pezzi_fermati") == firma and not incolla:
        return ""
    if incolla:   # la tabella incollata come testo dentro a una casella: cosi' il foglio si rovina (26/12/2026)
        no = ["una colonna di un foglio Excel non si riempie cambiando il testo di una casella"] if "|" in str(a.get("testo")) or "\n" in str(a.get("testo")) else []
        vuote = 0
    else:
        righe = a.get("righe") if che == "compila" else [{f["chi"]: a.get("quale"), str(a.get("colonna")): a.get("valore")}] if che == "scrivi" and a.get("quale") and a.get("colonna") else None
        if not isinstance(righe, list):
            return ""
        no, vuote, altro = [], 0, False
        for r in [r for r in righe if isinstance(r, dict)][:MASSIMO_GRUPPI]:
            sue = {per_codice._nome(str(k)): v for k, v in r.items()}
            chi = next((n for k, v in sue.items() if k != colonna and (n := _suo(z, v))), None)
            altro = altro or any(k not in (colonna, per_codice._nome(f["chi"]), "quale") and v not in (None, "") for k, v in sue.items())
            if sue.get(colonna) in (None, "", "…", "..."):
                vuote += chi is not None
            elif chi in z["valori"]:
                scritto = _valore(sue[colonna])
                if scritto is None and str(sue[colonna]).startswith("="):   # guarda altre caselle: non si giudica
                    z["formule"] = True
                elif not _uguale(scritto, z["valori"][chi]):
                    no.append(f"per {chi} il conto fa {_euro(z['valori'][chi])}, non {str(sue[colonna])[:40]} ({z['addendi'][chi].rpartition(' = ')[0]})")
            elif chi:
                no.append(f"per {chi} non e' chiaro «{z['non_chiare'][chi][:120]}», e quella casella si lascia vuota")
        if not no and vuote and not altro and vuote == len(righe):
            no = [f"mancano i valori di «{f['colonna']}»"]
    if not no:
        return ""
    stato["pezzi_fermati"] = firma
    c = _chiamata(z, solo_vuote=not _da_mettere(z)[1])
    al_posto_suo.promessa(stato, [c])
    return ("NON CAMBIATO: " if incolla else "NON SCRITTO: ") + "; ".join(no[:12]) + f". La chiamata giusta: {_scritta(c)}"


def riguarda(stato: dict, a: dict) -> bool:
    """Ha appena messo mano a quel foglio: si rilegge, per vedere se ogni riga ha il suo numero."""
    z = stato.get("pezzi_per_prezzo")
    return bool(z and z["foglio"] and not z.get("formule") and a.get("che") != "guarda" and _e_quel_foglio(z, a.get("file")))


def _da_mettere(z: dict) -> tuple[list[str], list[str]]:
    """(chi nella colonna non ha ancora niente, chi ha un numero diverso), da come il foglio e' stato riletto l'ultima volta."""
    scritte = z["scritte"]
    vuoti = [n for n in z["foglio"]["righe"] if n in z["valori"] and scritte.get(n) in (None, *_VUOTA)]
    return vuoti, [n for n in z["foglio"]["righe"] if n in z["valori"] and n not in vuoti and (v := _valore(scritte[n])) is not None and not _uguale(v, z["valori"][n])]


def riletto(stato: dict, testo) -> None:
    """Il foglio com'e' adesso. Quello che manca, o che e' sbagliato, si promette di nuovo: se non lo rifa' l'AI, lo fa l'app."""
    z, f = stato["pezzi_per_prezzo"], stato["pezzi_per_prezzo"]["foglio"]
    chi, colonna, dove, trovate = liscio(f["chi"]), liscio(f["colonna"]), None, {}
    for pezzo in re.split(r"(?m)^\[Foglio: ", str(testo or ""))[1:] or [str(testo or "")]:
        if f["foglio"] and not pezzo.startswith(f["foglio"] + "]"):
            continue
        for celle in [per_codice._celle(r) for r in pezzo.splitlines() if "|" in r]:
            nomi = [liscio(c) for c in celle]
            if dove is None and chi in nomi and colonna in nomi:
                dove = nomi.index(chi), nomi.index(colonna)
            elif dove and len(celle) > max(dove):
                trovate.setdefault(per_codice._nome(celle[dove[0]]), celle[dove[1]])
    if not trovate:
        return
    z["scritte"] = {n: trovate.get(per_codice._nome(n), "") for n in f["righe"]}
    for lista in ("da_fare_lei", "manca_di_sicuro"):   # le chiamate promesse prima, per questa colonna, non valgono piu'
        if stato.get(lista):
            stato[lista] = [c for c in stato[lista] if not (c[0] == "pc_foglio" and c[1].get("file") == [f["dove"]] and c[1].get("che") == "compila" and any(isinstance(r, dict) and f["colonna"] in r for r in c[1].get("righe") or []))]
    vuoti, diversi = _da_mettere(z)
    if vuoti or diversi:
        al_posto_suo.promessa(stato, [_chiamata(z, solo_vuote=not diversi)], vista=True)


# ------------------------------------------------------------------ prima di rispondere

_ATTESO_PRIMA = re.compile(r"(?<![\d.,])(\d{1,9}(?:[.,]\d{1,3}){0,3})\s?(?:€|euro)?\s(?:previst[oi]|attes[oi]|calcolat[oi]|teoric[oi]|expected)\b")
_ATTESO_DOPO = re.compile(r"\b(?:dov(?:ev|rebb)\w{1,6}|attes[oi]|previst[oi]|calcolat[oi]|teoric[oi]|expected|should)\b[^\d\n]{0,40}(\d{1,9}(?:[.,]\d{1,3}){0,3})(?![\d.,]*\d)")


def _detti_male(z: dict, risposta) -> list[tuple[str, str]]:
    """[(gruppo, il numero che ha scritto)]: accanto al suo nome c'e' una cifra in soldi che non e' il conto, e il conto giusto non c'e'."""
    nomi = {n: per_codice._nome(n) for n in (*z["valori"], *z["non_chiare"]) if len(per_codice._nome(n)) > 1}
    if not isinstance(risposta, str) or not nomi:
        return []
    uno = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(k).replace(r"\ ", r"\W{1,3}") for k in sorted(nomi.values(), key=len, reverse=True)) + r")(?!\w)")
    di_chi, giusti, male = {k: n for n, k in nomi.items()}, set(), {}
    for riga in risposta[:12_000].splitlines():
        t = liscio(riga)[:2000]
        trovati = list(uno.finditer(t))
        for m, poi in zip(trovati, [*trovati[1:], None]):
            n = di_chi.get(per_codice._nome(m[0]))
            if n not in z["valori"]:
                continue
            dopo = t[m.end():poi.start() if poi else len(t)]
            pezzi, giusto, noti = _taglia(dopo), Decimal(str(z["valori"][n])), z["altri"].get(n) or set()
            numeri = [v for k, v, *_ in pezzi if k == "s"] or [v for k, v, *_ in pezzi if k == "q" and re.fullmatch(r"[\W_]*\d+[\W_]*", dopo)]
            if any(_uguale(v, giusto) for k, v, *_ in pezzi if k in "qs"):
                giusti.add(n)
                continue
            # accanto a «previsti» c'e' il conto; se no conta solo una cifra che al conto assomiglia: «manca la gettoniera da 2 euro» non e' un errore
            atteso = _ATTESO_PRIMA.search(dopo) or _ATTESO_DOPO.search(dopo)
            strani = [v] if atteso and (v := _valore(atteso[1])) is not None else [
                v for v in numeri if giusto / 2 <= v <= giusto * 2 and not any(_uguale(v, x) or _uguale(v, abs(giusto - x)) for x in noti)]
            if strani:
                male.setdefault(n, _euro(strani[0]))
    return [(n, x) for n, x in male.items() if n not in giusti]


def a_mente(stato: dict, chiesto, risposta) -> str:
    """Sta per finire, e la colonna non e' a posto o la risposta dice un altro numero. "" = va bene."""
    z = stato.get("pezzi_per_prezzo")
    if not z:
        return ""
    fuori = []
    if (f := z["foglio"]) and not z.get("formule") and _ci_scrive(chiesto):
        vuoti, diversi = _da_mettere(z)
        if vuoti or diversi:
            c = _chiamata(z, solo_vuote=not diversi)
            al_posto_suo.promessa(stato, [c], vista=True)
            fuori.append(f"NON FATTO: nella colonna «{f['colonna']}» " + "; ".join([*([f"manca ancora {', '.join(vuoti[:12])}"] if vuoti else []), *[f"per {n} c'e' {z['scritte'][n]}, e il conto fa {_euro(z['valori'][n])}" for n in diversi[:12]]]) + f". La chiamata giusta: {_scritta(c)}")
    if male := _detti_male(z, risposta):
        fuori.append("I numeri della risposta non sono quelli dei documenti. " + "; ".join(f"{n}: hai scritto {x}, e fa {z['addendi'][n]}" for n, x in male[:12]) + ". Correggili.")
    return " ".join(fuori)


def _gia_detta(risposta: str, detto: str, nome: str) -> bool:
    """La nota di cui si e' tenuto conto e' gia' nella risposta: c'e' il suo nome, e ci sono i numeri."""
    t = liscio(risposta)
    return bool(re.search(rf"(?<!\w){re.escape(liscio(nome))}(?!\w)", t)) and all(re.search(rf"(?<![\d.,]){re.escape(n).replace(',', '[.,]')}(?!\d|[.,]\d)", t) for n in re.findall(r"\d[\d.,]*", detto))


def dillo(stato: dict, risposta: str) -> str:
    """In fondo alla risposta: le note di cui il conto tiene conto, quelle non chiare, e se i numeri sono ancora sbagliati quelli giusti."""
    z = stato.get("pezzi_per_prezzo")
    if not z or not isinstance(risposta, str) or not risposta.strip():
        return risposta
    fuori, scritte = [], z["scritte"]
    if male := _detti_male(z, risposta):
        fuori.append("Ho rifatto i conti con le quantità e i prezzi scritti lì: " + "; ".join(f"{n}, {z['addendi'][n]}" for n, _x in male[:24]) + ". Valgono questi numeri.")
    if restano := [f"{n}, {d}" for n, d in z["eccezioni"].items() if not _gia_detta(risposta, d, n)]:
        fuori.append("Nei conti ho seguito le note scritte lì: " + "; ".join(restano) + ".")
    for n, che in z["non_chiare"].items():
        che = " ".join(che.replace("«", "").replace("»", "").split())[:160]
        if scritte.get(n) not in (None, *_VUOTA):   # il numero ce l'ha messo l'AI lo stesso
            fuori.append(f"Attenzione: controlla il numero di «{n}», perché non mi è chiaro «{che}».")
        elif liscio(che[:30]) not in liscio(risposta):
            fuori.append(f"Attenzione: non ho calcolato «{n}», perché non mi è chiaro «{che}».")
    return "\n\n".join([risposta.rstrip(), *fuori]) if fuori else risposta
