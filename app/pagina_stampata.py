"""«Mi fai un PDF solo con le pagine da 6 a 9, da 14 a 17 e tutto il glossario?» (1/1/2027).

Provando Jack con un'AI vera: nella dispensa il numero stampato in fondo al foglio non e' quello del file, perche' copertina e indice non contano. Chi dice «pagina 6» parla di quello stampato, e anche l'indice; Jack ha
preso la 6, la 7, la 8 e la 9 del file, che sono altre pagine, e ha detto «fatto». Qui il numero stampato su ogni pagina lo legge un programma: in fondo o in cima, da solo, «pag. 6», «6 / 24», «- 6 -», accanto al titolo che
si ripete, e in numeri romani nelle prime.
- nota(stato, chiesto, testi): quale pagina del file e' quella stampata 6, e dove comincia e finisce il capitolo che ha detto, preso dall'indice;
- sistema(stato, a, …): sta per partire «dividi» coi numeri stampati: diventano quelli del file. Se il PDF non era ancora stato letto lo si legge adesso;
- manca(stato, risposta): la risposta non dice di quali numeri si parla, o racconta la pagina 14 del file al posto di quella stampata.

Si tace se i numeri coincidono, se non c'e' un passo solo che va bene per quasi tutte le pagine, e se l'utente parla del file («la pagina 6 del PDF», «quella che il lettore chiama 8», un numero che stampato non c'e').
Se la numerazione riparte si dice dove, e non si cambia niente. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re
from collections import Counter

from .conti_detti import _parola
from .quale_riga import liscio

PAGINE, LETTERE, VOCI = 2000, 2_500_000, 400
_PAGINA = re.compile(r"(?m)^\[Pagina (\d{1,4})(?:, letta dall'immagine)?\][ \t]*$")
_SU_QUANTE = re.compile(r"[Ll]ette le prime (\d{1,5}) pagine su (\d{1,5})")
_BORDI = " -–—~|•·.[]()<>*_"
_PAG = re.compile(r"(?:^|[\s|–—-])(?:pagina|pag\.?|page|pg\.?|p\.|seite)\s?(?:n\.?\s?)?(\d{1,4})(?:\s?(?:/|di|of|su|von)\s?\d{1,4})?(?=$|[\s|–—-])")
_DI = re.compile(r"(?:^|[\s|–—-])(\d{1,4})\s?(?:/|di|of|su|von)\s?\d{1,4}$|^(\d{1,4})\s?(?:/|di|of|su|von)\s?\d{1,4}(?=[\s|–—-])")
_CODA, _TESTA = re.compile(r"[\s|–—·•-]{1,6}(\d{1,4})$"), re.compile(r"^(\d{1,4})[\s|–—·•-]{1,6}")
# «Scheda 5», «Esercizio 12»: conta le schede, non le pagine
_CONTA = re.compile(r"(?:^|\W)(?:esercizi\w|sched[ae]|lezion[ei]|domand[ae]|capitol[oi]|cap|articol[oi]|art|unita|modul[oi]|tavol[ae]|tav|figur[ae]|fig|allegat[oi]|part[ei]|sezion[ei]|fattur[ae]|ricevut[ae]|n|nr|num|numero|tabell[ae]|tab|slide|diapositiv[ae]|giorn[oi]|"
                    r"settiman[ae]|class[ei]|ann[oi]|volume|vol|step|fas[ei]|punt[oi]|test|quiz|verbal[ei]|grupp[oi]|tapp[ae]|ricett[ae]|cartell[oi]|nota|paragraf[oi]|chapter|exercise|question|unit|lesson|week|day|figure|table|part|card|gennaio|febbraio|marzo|aprile|maggio|giugno|"
                    r"luglio|agosto|settembre|ottobre|novembre|dicembre)[.°]?$")
_MESE = re.compile(r"(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december)\b")   # «5 gennaio», in cima alle pagine di un diario
_ROMANO = re.compile(r"m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})")
_VALE = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}


def _romano(t: str) -> int:
    """«iii» -> 3. 0 = non e' un numero romano."""
    if not t or len(t) > 9 or not _ROMANO.fullmatch(t):
        return 0
    vv = [_VALE[c] for c in t]
    return sum(-v if v < max(vv[i:]) else v for i, v in enumerate(vv))


def _bordo(pagina: str) -> list[str]:
    """Le prime e le ultime righe scritte: il numero sta li'."""
    righe = [r for r in pagina[:200_000].splitlines() if r.strip()]
    righe = righe if len(righe) <= 6 else righe[:3] + righe[-3:]
    return [liscio(" ".join(r[:400].split()))[:160] for r in righe]


def _candidati(riga: str) -> list[tuple[int, str]]:
    """[(il numero, che cosa c'e' accanto)]: "" = e' scritto come un numero di pagina, da solo o con «pag.»."""
    nudo = riga.strip(_BORDI)
    if nudo.isdigit():
        return [(int(nudo), "")] if len(nudo) <= 4 else []
    if sicuri := [int(next(g for g in m.groups() if g)) for come in (_PAG, _DI) for m in come.finditer(riga)]:
        return [(n, "") for n in dict.fromkeys(sicuri)]
    fuori = []
    for m, resto in ((_CODA.search(riga), lambda m: riga[:m.start()]), (_TESTA.search(riga), lambda m: riga[m.end():])):
        if m and re.search(r"[a-z]{2}", r := resto(m)) and not (m.re is _CODA and _CONTA.search(r.rstrip(" .:-–—|")) or m.re is _TESTA and _MESE.match(r)):
            fuori.append((int(m[1]), " ".join(re.findall(r"[a-z]+", r))))
    return fuori


def _tratto(offerte: dict[int, set[int]], da: int, a: int, minimo: int) -> tuple[int, int, int] | None:
    """(di quanto e' spostato, la prima pagina, l'ultima): il passo che va bene per piu' pagine, se ce n'e' uno solo."""
    passi: dict[int, list[int]] = {}
    for p in range(da, a + 1):
        for n in offerte.get(p, ()):
            passi.setdefault(p - n, []).append(p)
    if not passi:
        return None
    d = max(passi, key=lambda k: (len(passi[k]), -abs(k)))
    sue = passi[d]
    if len(sue) < minimo or len(sue) * 2 < sue[-1] - sue[0] + 1:
        return None
    if any(k != d and sum(sue[0] <= p <= sue[-1] for p in pp) * 2 >= max(6, len(sue)) for k, pp in passi.items()):   # due numeri su ogni pagina: quale dei due?
        return None
    return d, sue[0], sue[-1]


def numeri(testo, quante: int = 0) -> dict | None:
    """Che numero c'e' stampato sulle pagine di un PDF letto. None = non ci sono, o non si capisce. quante: le pagine del file, se non si sono lette tutte."""
    if not isinstance(testo, str) or len(testo) > LETTERE or "[Pagina 2" not in testo:
        return None
    pezzi = _PAGINA.split(testo)
    if [int(x) for x in pezzi[1::2]] != list(range(1, len(pezzi) // 2 + 1)) or not 3 <= len(pezzi) // 2 <= PAGINE:
        return None
    pagine = pezzi[2::2]
    bordi = [_bordo(p) for p in pagine]
    crudi = {p: [(n, r, i < len(b) / 2) for i, riga in enumerate(b) for n, r in _candidati(riga)] for p, b in enumerate(bordi, 1)}
    ripetuti = Counter(r for cc in crudi.values() for r in {r for _n, r, _c in cc} if r)
    offerte = {p: {n for n, r, _c in cc if not r or ripetuti[r] >= 3} for p, cc in crudi.items()}
    con_pag = sum(any(_PAG.search(r) or _DI.search(r) for r in b) for b in bordi)
    sicure = {p: {n for n, r, _c in cc if not r} for p, cc in crudi.items()}
    quanti, tratti, liberi = len(pagine), [], [(1, len(pagine))]
    while liberi and len(tratti) < 8:
        da, a = liberi.pop()
        if t := _tratto(offerte, da, a, 2 if quanti <= 6 and con_pag >= 2 else 3):
            tratti.append(t)
            liberi += [(x, y) for x, y in ((da, t[1] - 1), (t[2] + 1, a)) if y - x >= 2]
    if not tratti:
        return None
    tratti.sort(key=lambda t: t[1])
    dentro = lambda p: any(x <= p <= y for _d, x, y in tratti)  # noqa: E731
    if sum(not dentro(p) and bool(sicure[p]) for p in sicure) * 4 > quanti:   # «pagina 1 di 2», «pagina 2 di 2», e poi da capo: tante carte insieme
        return None
    prima, ultima = tratti[0][1], tratti[-1][2]
    romani = [(p, r) for p in range(1, prima) for riga in bordi[p - 1] if (r := _romano(re.sub(r"^(?:pagina|pag\.?|page|p\.)\s", "", riga).strip(_BORDI)))]
    passo = Counter(p - r for p, r in romani).most_common(1)
    romane = {r: p for p, r in romani if p - r == passo[0][0]} if passo and passo[0][1] >= 2 else {}
    d = tratti[0][0]
    while prima > 1 and prima - 1 - d >= 1 and prima - 1 not in romane.values() and not sicure[prima - 1]:   # il capitolo che comincia senza il numero sotto
        prima -= 1
    while ultima < quanti and not sicure[ultima + 1]:
        ultima += 1
    if quante > quanti and ultima == quanti and tratti[-1][2] - tratti[-1][1] >= 20:   # un libro letto fino a pagina 200: va avanti cosi'
        ultima = quante
    alto = sum(c for p, cc in crudi.items() for n, r, c in cc if p - n == d) * 2 > sum(p - n == d for p, cc in crudi.items() for n, _r, _c in cc)
    return {"scarto": d, "prima": prima, "ultima": ultima, "tratti": tratti, "romane": dict(sorted(romane.items())), "quante": max(quante, quanti), "dove": "in cima" if alto else "in fondo", "pagine": pagine}


def _file_di(m: dict, n: int) -> int:
    """La pagina del file dove c'e' stampato n. 0 = non c'e'."""
    p = n + m["scarto"]
    return p if m["prima"] <= p <= m["ultima"] else 0


def _spostate(m: dict | None) -> bool:
    return bool(m) and len(m["tratti"]) == 1 and m["scarto"] != 0


# ---- l'indice

_E_L_INDICE = re.compile(r"(?:indice|sommario|contenuti|contents|table of contents|index|inhalt(?:sverzeichnis)?)(?:$|\s(?:generale|degli argomenti|dei capitoli|analitico|dei contenuti)$)")
_LIVELLO = re.compile(r"(\d{1,2}(?:\.\d{1,2}){0,3})[.)]?\s")
_E_CAPITOLO = re.compile(r"(?:capitolo|parte|unita|modulo|chapter|part|unit)\s")
_SPECIALI = frozenset("glossario bibliografia appendice appendici introduzione prefazione premessa conclusione conclusioni soluzioni esercizi ringraziamenti postfazione epilogo prologo allegati sitografia glossary appendix introduction preface bibliography references conclusion conclusions solutions exercises".split())
_VUOTE = frozenset("il lo la i gli le l un uno una di del dello della dei degli delle dell da dal dalla a al alla ai agli alle in nel nella nei nelle su sul sulla sulle sui sugli con per tra fra e ed o che chi come quando perche cosa quale quali si non tutto tutta tutti tutte anche poi capitolo capitoli sezione parte "
                   "the of and to for on about how when why what is are dispensa libro pdf file pagina pagine quello quella quelli quelle dove parla parlano".split())


def _piatto(t) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", liscio(t)))


def _forti(t) -> list[str]:
    return [p for p in _piatto(t).split() if len(p) > 2 and p not in _VUOTE and not p.isdigit()]


def indice(m: dict) -> list[dict]:
    """[{titolo, da, a, dopo}] coi numeri stampati. [] = non c'e', o i titoli non stanno dove dice."""
    voci, aperto = [], False
    for p, testo in enumerate(m["pagine"][:400], 1):
        righe = [" ".join(r[:400].split()) for r in testo[:60_000].splitlines()[:400] if r.strip()]
        titolo = any(_E_L_INDICE.match(liscio(r).strip(_BORDI + ":")) for r in righe[:5])
        sue = []
        for r in righe:
            if (x := re.search(r"(\d{1,4})$", r)) and len(re.findall(r"[^\W\d_]", t := re.sub(r"(?i)\s(?:pag\.?|p\.)$", "", r[:x.start()].rstrip(" .·…_-–—\t")))) >= 3 and len(t) <= 140 and _file_di(m, int(x[1])):
                sue.append((t, int(x[1])))
        if not titolo and not (aperto and len(sue) >= 3 and sue[0][1] >= voci[-1][1] and len(sue) * 2 > len(righe) - 3):
            if aperto:
                break
            continue
        if sue and not voci and p == _file_di(m, sue[0][1]) == _file_di(m, sue[-1][1]):
            continue
        for t, n in sue:
            if not voci or n >= voci[-1][1]:
                voci.append((t, n))
        aperto = bool(voci)
    voci = voci[:VOCI]
    piatte: dict[int, str] = {}
    pagina = lambda p: piatte.setdefault(p, " " + _piatto(m["pagine"][p - 1][:60_000]) + " ") if 1 <= p <= len(m["pagine"]) else ""  # noqa: E731
    nudo = lambda t: _piatto(re.sub(r"^\s{0,3}\d{1,2}(?:\.\d{1,2}){0,3}[.)]?\s", "", t))  # noqa: E731
    giuste, del_file = sum(f" {nudo(t)} " in pagina(_file_di(m, n)) for t, n in voci), sum(f" {nudo(t)} " in pagina(n) for t, n in voci)
    if len(voci) < 3 or giuste * 2 < len(voci) or giuste <= del_file:
        return []
    fuori = []
    for k, (t, n) in enumerate(voci):
        mio = _LIVELLO.match(t)
        dopo = next(((u, x) for u, x in voci[k + 1:] if not (mio and (suo := _LIVELLO.match(u)) and suo[1].count(".") > mio[1].count(".")) and not (_E_CAPITOLO.match(liscio(t)) and not _E_CAPITOLO.match(liscio(u)) and nudo(u) not in _SPECIALI)), None)
        if dopo is None:
            fine = m["ultima"] - m["scarto"]
        elif dopo[1] == n:
            fine = n
        else:   # il titolo dopo comincia in cima alla sua pagina, o a meta'?
            in_alto = _piatto(" ".join([r for r in m["pagine"][min(_file_di(m, dopo[1]), len(m["pagine"])) - 1].splitlines() if r.strip()][:4]))
            fine = dopo[1] - (f" {nudo(dopo[0])} " in f" {in_alto} ")
        fuori.append({"titolo": t, "nudo": nudo(t), "da": n, "a": max(n, fine), "dopo": dopo})
    return fuori


# ---- che cosa ha chiesto

_PAROLA_PAGINA = frozenset(("pagina", "pagine", "pag", "pagg", "page", "pages", "pp", "pg", "seite", "seiten"))
_RIEMPIE = frozenset((".", ":", "numero", "numeri", "n", "nr", "la", "le", "l", "il", "the", "'", "da", "dal", "dalla", "dalle", "from", "solo", "only", "stampata", "stampate", "numerata", "numerate", "number", "con", "fra", "tra", "between", *_PAROLA_PAGINA))
_FINO_A = frozenset(("-", "–", "—", "a", "ad", "al", "alla", "alle", "to", "through", "until", "bis", "fino", "sino"))
_LEGA = frozenset((",", ";", "e", "ed", "and", "&", "+", "poi", "anche", "piu", "o", "oppure", "or", "infine", "also", "quindi"))
_ALTRE_COSE = re.compile(r"(?:copi|fogl|volt|file|pdf|document|euro|eur|giorn|or[ae]$|minut|person|pezz|foto|immagin|rig[ah]|esercizi|domand|capitol|parol|ann[oi]$|mes[ei]$|cm$|mb$|kg$|colonn|facciat|student|alunn|bambin|cop(?:y|ies)|sheet|times|photo)")
_IN_POI = re.compile(r"\s{0,3}(?:in (?:poi|avanti|su)|(?:fino )?al(?:la|l)? ?'?(?:fine|fondo|ultima)|onwards?|to the end)\b")
_DEL_FILE = re.compile(r"\b(?:lettore|visualizzator\w|reader|acrobat|adobe|viewer|schermo|programma (?:dei|del|di|per i|per) pdf)\b[^.;!?\n]{0,30}\b(?:chiam\w+|segn\w+|dic\w+|mostr\w+|indic\w+|cont\w+|scriv\w+|shows?|says?|calls?)\b|\bnumer\w+ del (?:pdf|file|lettore)\b|(?<!non )\b(?:contando|compres\w|inclus\w|partendo d\w+|a partire d\w+|counting)\s(?:\w+\s){0,3}(?:copertina|cover|indice|frontespizio)\b"
                       r"|\bnon (?:\w+\s){0,4}(?:numer\w+ )?stampat\w\b|\bpagin\w (?:fisic\w|del (?:lettore|visualizzatore))\b|\bdel (?:lettore|visualizzatore|reader)\b|\bof the (?:pdf|file)\b(?=\s{0,2}(?:$|[.,;:!?]))")
_DEL_PDF, _NEL_PDF = re.compile(r"\s{0,2}(?:del(?:lo stesso)?|di (?:quest|quel)\w{0,2}) (?:pdf|file)\b(?P<dopo>\s{0,2}(?:$|[.,;:!?)]|(?:e|ed|che|non|cioe|ossia|mi|in|sul|per)\b))?"), re.compile(r"\bn(?:el|ello stesso) (?:pdf|file)\s(?:\w+\s){0,2}(?:e'|e|sono|sarebbe\w*|diventa\w*|corrispond\w+)(?=\s)")
_STAMPATO = re.compile(r"\bnumer\w+\s(?:\w+\s){0,3}?(?:stampat\w|in (?:fondo|basso|cima|alto)|sul foglio|sulla carta|a pie)|\bstampat\w\s(?:in (?:fondo|basso|cima|alto)|sotto|sul foglio|sulla carta)|\bpagin\w (?:stampat\w \d|cartace\w)|\bsecondo l'indice\b|\bprinted (?:number|page)")
_COME_SI_VEDE = re.compile(r"\b(?:bianc(?:a|he)|vuot[ae]|stort[ae]|rovesci\w*|capovolt[ae]|sottosopra|gira(?:mi|re|ta|te|la|le)?|ruot\w+|raddrizz\w+|doppi[ae]|blank|empty|upside|rotat\w+)\b")
_PRIME = re.compile(r"\b(?:prim[ae]|ultim[ae]|first|last)\s(?:\w+\s)?(?:pagin\w|pages?)\b|\b(?:copertina|frontespizio|cover|indice|sommario)\b")   # «la copertina e le pagine da 6 a 9»: la copertina un numero non ce l'ha
_PARLA = re.compile(r"\bpagin|\bpagg?\b|\bp\. ?\d|\bpages?\b|\bpp\b|\bseiten?\b|\bcapitol|\bchapter|\bsezion[ei]\b|\bparagraf|\bindice\b|\bglossari|\bappendic|\bbibliografi|\bintroduzion|\bprefazion|\bconclusion|\bsoluzioni\b")
_CAPITOLO = r"(?:capitol\w|sezion\w|part[ei]|paragraf\w|argoment\w|lezion\w|unita|quell[oaie]|chapters?|sections?|parts?)"
_SUL_TEMA = re.compile(rf"\b{_CAPITOLO}\s(?:\w+\s){{0,2}}?(?:su|sui|sugli|sulla|sulle|sullo|sul|sull|di|del|dei|degli|delle|della|dello|dell|about|on|dedicat\w a\w{{0,3}}|intitolat\w|chiamat\w|che parl\w+ d\w+)(?:\s?'\s?|\s)(?=(?P<x>[^.,;:!?()\n«»\"]{{2,70}}))")
_OGNI_CAPITOLO = re.compile(r"\b(?:per|ogni|ciascun|tutti i|tutte le|in|singoli|each|every|by) (?:ogni |ciascun |singol[oi] )?(?:capitol[oi]|sezion[ei]|chapters?|sections?)\b(?! \d)")   # «un PDF per ogni capitolo»
_SENZA = re.compile(r"\b(?:senza|tranne|eccett\w+|esclus\w|escludendo|tolt[oaie]|meno|non|without|except)\s(?:\w+\s){0,3}$")


def _numero(t: str) -> int:
    """«6», «sei», «quattordici». 0 = non e' un numero di pagina."""
    n = int(t) if t.isdigit() and len(t) <= 4 else 0 if t in ("un", "una") or not t.isalpha() else _parola(t) or 0
    return n if 0 < n < 10_000 else 0


def _sequenza(tt: list[tuple[str, int, int]], i: int, piano: str) -> tuple[list[tuple[int, int]], int]:
    """Da «pagine» in avanti: «da 6 a 9, da pagina 14 a 17 e 20». ([(6, 9), (14, 17), (20, 20)], dove finisce nel testo). Una fine a 0 = in poi."""
    fuori, fine, primo, i0, plurale = [], tt[i - 1][2] if i else 0, True, i, bool(i) and tt[i - 1][0] in ("pagine", "pag", "pagg", "pp", "pages", "seiten")
    while i < len(tt):
        k, lega = i, primo
        while k < len(tt) and k - i < 9 and (tt[k][0] in _RIEMPIE or tt[k][0] in _LEGA):
            lega = lega or tt[k][0] in _LEGA or tt[k][0] in ("da", "dalla", "from")   # a voce, senza virgole: «da 6 a 9 da 14 a 17»
            k += 1
        lega = lega or k == i and fuori[-1][1] and (plurale and _numero(tt[k][0]) > fuori[-1][1] or _numero(tt[k][0]) == fuori[-1][1] + 1)   # «pagine 6 7 8 e 9», «pagina sei sette e otto»
        if k >= len(tt) or not lega or not (n := _numero(tt[k][0])) or tt[k][0] == "sei" and not primo and k + 1 < len(tt) and tt[k + 1][0].isalpha() and tt[k + 1][0] not in _FINO_A | _LEGA:
            break
        dopo = tt[k + 1][0] if k + 1 < len(tt) else ""
        if not primo and _ALTRE_COSE.match(dopo) or dopo in ("%", "€", "°"):   # «pagina 6 e 2 copie»
            break
        a, fine, i = n, tt[k][2], k + 1
        if x := _IN_POI.match(piano, fine):
            fuori.append((n, 0))
            fine, primo = x.end(), False
            i = next((j for j in range(i, len(tt)) if tt[j][1] >= fine), len(tt))
            continue
        if dopo in _FINO_A:
            j = k + 2
            while j < len(tt) and j - k < 7 and (tt[j][0] in _RIEMPIE or tt[j][0] in _FINO_A):
                j += 1
            b = _numero(tt[j][0]) if j < len(tt) else 0
            if b >= n:
                a, fine, i = b, tt[j][2], j + 1
        fuori.append((n, a))
        primo = False
    if len(fuori) > 1 and fuori[0][0] == fuori[0][1] < fuori[1][0] == fuori[1][1] and re.search(r"\b(?:fra|tra|between)\b[^\d]{0,30}$", piano[:next((x[1] for x in tt[max(0, i0 - 3):] if _numero(x[0]) == fuori[0][0]), 0)]):   # «fra pagina 10 e pagina 12»
        fuori[:2] = [(fuori[0][0], fuori[1][0])]
    return fuori, fine


def _dette(chiesto) -> tuple[list[tuple[int, int]], bool | None, set[int]]:
    """(le pagine che ha detto, se parla dei numeri del file: None = non e' chiaro, su quante ha detto: «pagina 8 di 28»)."""
    piano = liscio(str(chiesto or "")[:6000])
    tt = [(m[0], m.start(), m.end()) for m in re.finditer(r"[a-z]+|\d+|[^\sa-z\d]", piano)]
    fuori, del_file, dubbio, i, su = [], False, False, 0, set()
    while i < len(tt):
        if tt[i][0] not in _PAROLA_PAGINA and not (tt[i][0] == "p" and i + 2 < len(tt) and tt[i + 1][0] == "." and tt[i + 2][0].isdigit()) and not (tt[i][0] in ("dalla", "from") and i + 3 < len(tt) and _numero(tt[i + 1][0]) and tt[i + 2][0] in ("alla", "to") and _numero(tt[i + 3][0]) and "pagin" in piano):
            i += 1
            continue
        quali, fine = ([], 0) if i and tt[i - 1][0] in ("per", "ogni") else _sequenza(tt, i + (tt[i][0] in _PAROLA_PAGINA or tt[i][0] == "p"), piano)   # «due foto per pagina»
        if quali:
            fuori += [q for q in quali if q not in fuori]
            if m := re.match(r"\s?(?:/|di|su|of)\s?(\d{1,4})\b", piano[fine:fine + 20]):
                su.add(int(m[1]))
            if m := _DEL_PDF.match(piano, fine):   # «la pagina 6 del PDF»; «del PDF della dispensa», «di questo PDF»: puo' essere solo il nome del documento
                sicuro = m["dopo"] is not None and m[0].split()[0] != "di"
                del_file, dubbio = del_file or sicuro, dubbio or not sicuro
            i = next((j for j in range(i + 1, len(tt)) if tt[j][1] >= fine), len(tt))
        else:
            i += 1
    if _DEL_FILE.search(piano):
        del_file = True
    elif _STAMPATO.search(piano):
        del_file = dubbio = False
    elif _NEL_PDF.search(piano):
        dubbio = True
    return fuori, None if dubbio and not del_file else del_file, su


_TRANNE = frozenset("tranne eccetto salvo escluso esclusa escluse esclusi escludendo senza meno except".split())
# «Dividilo a pagina 12», «fino a pagina 6», «e anche quella dopo», «la 6 me l'hai gia' data»: quali pagine vuole nel PDF, dai numeri soli non si sa
_ALTRE_ANCORA = re.compile(r"\b(?:divid|spezz|tagli|separ|split)\w*\b[^.;!?\n]{0,60}\ba pagina\b|(?<!\d )(?<!\d, )\bfino a(?:lla)? pagin|\b(?:dall'inizio|dall'indice|dalla copertina|dal frontespizio|dalla prima)\b|\b(?:resto|rest[oa]nt\w|rimanent\w|seguent\w|successiv\w|precedent\w|intorno|vicin\w|dopo|prima|next|previous|rest)\b")
_GIA_DATE = re.compile(r"\bgia (?:\w+ )?(?:dat|fatt|lett|mandat|stampat|estratt|avut|vist)\w|\b(?:le|la) ho gia\b|\bce (?:le |l')ho gia\b|\bnon (?:la |le |quell[ae] )?(?:di )?pagin\w \w+,")


def _tolte(chiesto) -> set[int]:
    """«Da 6 a 9 tranne la 8»: la 8."""
    piano = liscio(str(chiesto or "")[:6000])
    tt = [(m[0], m.start(), m.end()) for m in re.finditer(r"[a-z]+|\d+|[^\sa-z\d]", piano)]
    return {n for i, t in enumerate(tt) if t[0] in _TRANNE for a, b in _sequenza(tt, i + 1, piano)[0] for n in range(a, min(b or a, a + PAGINE) + 1)}


def _capitoli(chiesto, voci: list[dict]) -> list[dict]:
    """Le voci dell'indice che ha nominato: «tutto il glossario», «il capitolo sulle mani», «il capitolo 3»."""
    piano = liscio(str(chiesto or "")[:6000])
    parole, tutto, fuori = set(_piatto(piano).split()), f" {_piatto(piano)} ", []
    if _OGNI_CAPITOLO.search(piano):
        sole = [v for v in voci if _E_CAPITOLO.match(liscio(v["titolo"])) or v["nudo"] in _SPECIALI] if sum(bool(_E_CAPITOLO.match(liscio(v["titolo"]))) for v in voci) >= 2 else [v for v in voci if not ((m := _LIVELLO.match(v["titolo"])) and "." in m[1])]
        return sole if len(sole) <= 60 else []
    temi = [[p[:max(4, len(p) - 1)] for p in _forti(re.split(r"\s(?:e|ed|poi|and|da|dalla|from|in un|nel|sul desktop)\s", m["x"])[0])[:3]] for m in _SUL_TEMA.finditer(piano)]
    numerati = {n for m in re.finditer(r"\bcapitol[oi]\s(?:numero\s)?(\d{1,2})(?:\s(?:e|ed)\s(\d{1,2}))?\b", piano) for n in m.groups() if n}
    for v in voci:
        forti = _forti(v["nudo"])
        if not forti:
            continue
        if v["nudo"].split()[-1] in _SPECIALI and len(forti) == 1:
            if forti[0] in parole and not any(_SENZA.search(piano[:m.start()]) for m in re.finditer(rf"\b{re.escape(forti[0])}\b", piano)):
                fuori.append(v)
        elif len(forti) >= 2 and f" {v['nudo']} " in tutto or re.search(rf"\b{_CAPITOLO}\s(?:\w+\s){{0,2}}{re.escape(v['nudo'])}\b", _piatto(piano)) \
                or any(t and all(any(f.startswith(x) for f in forti) for x in t) for t in temi) or (x := re.match(r"(?:capitolo |cap )?(\d{1,2})\b", _piatto(v["titolo"]))) and x[1] in numerati:
            fuori.append(v)
    return fuori if len(fuori) <= 12 else []


def _si_legge(nn) -> str:
    fuori, nn = [], sorted(set(nn))
    while nn:
        k = next((i for i, n in enumerate(nn) if n != nn[0] + i), len(nn))
        fuori.append(str(nn[0]) if k == 1 else f"{nn[0]}-{nn[k - 1]}")
        nn = nn[k:]
    return ", ".join(fuori)


def _voluto(chiesto, m: dict) -> dict:
    """{"stampate": le pagine dette col numero stampato, "file": quelle dette col numero del file, "voci": i capitoli, "dubbio": bool}."""
    dette, del_file, su = _dette(chiesto)
    ultima = m["ultima"] - m["scarto"]
    del_file = True if m["quante"] in su and ultima not in su else del_file   # «pagina 8 di 28», e 28 sono quelle del file
    nn = {n for a, b in dette for n in range(a, min(b or max(ultima, a), a + PAGINE) + 1)}
    voci = m.setdefault("indice", indice(m)) if _spostate(m) else []
    piano = liscio(str(chiesto or "")[:6000])
    v = {"stampate": set(), "file": set(), "voci": _capitoli(chiesto, voci), "dubbio": False, "prime": bool(_PRIME.search(piano)), "incerto": bool(_ALTRE_ANCORA.search(piano))}
    if tolte := _tolte(chiesto):
        v["incerto"], nn = v["incerto"] or not nn - tolte, nn - tolte or nn   # «tutte tranne la 6»: la 6 e' quella da togliere
    if not nn or _GIA_DATE.search(piano):
        return {**v, "incerto": v["incerto"] or bool(nn)}
    if del_file is None or _COME_SI_VEDE.search(liscio(str(chiesto or "")[:6000])) and del_file is False and not _STAMPATO.search(liscio(str(chiesto or "")[:6000])):   # «togli la 3, è bianca»: la sta guardando nel programma
        v["dubbio"], v["file"] = True, nn
    elif m["scarto"] < 0 and del_file is False and min(nn) <= m["quante"] and not _STAMPATO.search(piano):   # ricevute numerate da 5, o un pezzo di libro che comincia da pagina 5: la 6 c'e' in tutti e due i modi
        v["dubbio"], v["file"] = True, nn
    elif del_file or not all(_file_di(m, n) for n in nn):   # «da 15 a 28», e stampate arrivano a 24
        v["file"] = nn
    else:
        v["stampate"] = nn
    return v


def _solo(p) -> str:
    return re.split(r"[\\/]", str(p or ""))[-1].strip("* ").lower()


def _inizio(m: dict, p: int) -> str:
    righe = [" ".join(r.split()) for r in m["pagine"][p - 1][:3000].splitlines() if r.strip()] if p <= len(m["pagine"]) else []
    return " / ".join(righe)[:110]


def nota(stato: dict, chiesto, testi: dict) -> str:
    """Sotto al PDF letto. "" = i numeri coincidono, non si capiscono, o non parla di pagine."""
    fuori = ""
    for dove, testo in list(testi.items())[:8]:
        if not str(dove).lower().endswith(".pdf"):
            continue
        m = stato.setdefault("pagine_stampate", {})[str(dove)] = numeri(testo)
        if not m or not _PARLA.search(liscio(str(chiesto or "")[:6000])):
            continue
        if len(m["tratti"]) > 1:
            if any(d for d, _x, _y in m["tratti"]):
                fuori += (f"\n(Dall'app, non dall'utente) I NUMERI DI PAGINA di «{dove}»: quelli stampati sul foglio ripartono, e non sono quelli del file: " + "; ".join(f"stampate {x - d}-{y - d} = [Pagina {x}]-[Pagina {y}]" for d, x, y in m["tratti"])
                          + ". Lo stesso numero stampato ci puo' essere due volte: guarda nel testo quale vuole l'utente, e digli quale hai preso. In pc_file_cambia «pagine» vuole i numeri del file.")
            continue
        if not m["scarto"]:
            continue
        v, d, di = _voluto(chiesto, m), m["scarto"], lambda nn: _si_legge(n + m["scarto"] for n in nn)
        righe = [f"stampata {m['prima'] - d} = [Pagina {m['prima']}], e cosi' via fino a {m['ultima'] - d} = [Pagina {m['ultima']}] ({'si aggiunge' if d > 0 else 'si toglie'} {abs(d)})"]
        if m["romane"]:
            righe.append(f"le prime hanno i numeri romani, da [Pagina {min(m['romane'].values())}] a [Pagina {max(m['romane'].values())}]")
        if v["stampate"]:
            righe.append(f"le pagine dette dall'utente ({_si_legge(v['stampate'])}) sono quelle stampate: nel file {di(v['stampate'])}")
        elif v["dubbio"]:
            righe.append("non e' chiaro se l'utente parla del numero stampato o di quello del file: guarda quale delle due pagine torna con quello che dice, e nella risposta di' quale hai preso")
        elif v["file"]:
            righe.append(f"le pagine dette dall'utente ({_si_legge(v['file'])}) sono quelle del file: lasciale cosi'")
        for x in v["voci"]:
            righe.append(f"«{x['titolo']}», dall'indice: stampate {_si_legge(range(x['da'], x['a'] + 1))}, nel file {di(range(x['da'], x['a'] + 1))}" + (f" (poi comincia «{x['dopo'][0]}», stampata {x['dopo'][1]})" if x["dopo"] else " (e' l'ultimo titolo dell'indice)"))
        if v["voci"] and not v["stampate"] and not v["file"] and _OGNI_CAPITOLO.search(liscio(str(chiesto or "")[:6000])):
            righe.append("per un PDF a capitolo, in pc_file_cambia «pagine» vuole i numeri del file, col punto e virgola fra un PDF e l'altro: \"" + "; ".join(di(range(x["da"], x["a"] + 1)) for x in v["voci"]) + "\"")
        elif v["incerto"]:
            righe.append("in pc_file_cambia «pagine» vuole i numeri del file")
        elif tutte := sorted({n + d for n in v["stampate"]} | {n + d for x in v["voci"] for n in range(x["da"], x["a"] + 1)} | v["file"] if not v["dubbio"] else ()):
            righe.append(f"se servono in un PDF a parte, in pc_file_cambia «pagine» vuole i numeri del file: \"{_si_legge(tutte)}\"")
        fuori += (f"\n(Dall'app, non dall'utente) I NUMERI DI PAGINA di «{dove}»: quello stampato sul foglio ({m['dove']}) non e' quello del file, cioe' di [Pagina …] qui sopra. Chi dice «pagina 6», e anche l'indice, parla di quello stampato. " + "; ".join(righe)
                  + ". All'utente di' sempre i numeri stampati, e in una riga che sono quelli scritti sul foglio.")
        if 0 < len(v["stampate"]) <= 3 and len(testo) > 12_000:   # un libro: di tutto il testo l'AI ne vede un pezzo
            fuori += "".join(f"\nA pagina stampata {n} c'e' scritto:\n{m['pagine'][n + d - 1].strip()[:2500]}" for n in sorted(v["stampate"]) if n + d <= len(m["pagine"]))
        elif 0 < len(v["stampate"]) <= 30:
            fuori += f" La {min(v['stampate'])} stampata comincia cosi': «{_inizio(m, min(v['stampate']) + d)}»."
    return fuori


_PEZZO = re.compile(r"(?:(?:pagin[ae]|pagg?|pages?|dalla|dalle|dal|da|from|la|le)\b\.?\s?){0,4}(\d{1,4})(?:\s?(?:-|–|—|fino alla|fino a|alla|al|a|to)\s?(?:(?:pagin[ae]|pag|page|la)\b\.?\s?){0,2}(\d{1,4}))?")


def _pezzi(detto) -> list[list[tuple[int, int]]]:
    """«6-9, 14-17; 22» -> [[(6, 9), (14, 17)], [(22, 22)]]. [] = c'e' altro («ultima», «ogni 2»), e non si tocca."""
    fuori = []
    for g in re.split(r"[;|\n]", " ".join(liscio(str(detto or "")[:4000]).replace("[", " ").replace("]", " ").replace("'", " ").replace("\n", ";").split())):
        gruppo = []
        for x in re.split(r",|\s(?:e|ed|and)\s", g):
            if not x.strip():
                continue
            if not (p := _PEZZO.fullmatch(x.strip())) or int(p[2] or p[1]) < int(p[1]):
                return []
            gruppo.append((int(p[1]), int(p[2] or p[1])))
        if gruppo:
            fuori.append(gruppo)
    return fuori


def _girate(pezzi: list[list[tuple[int, int]]], v: dict, m: dict) -> list[bool] | None:
    """Di ogni pezzo della chiamata, se ha il numero stampato (True) o gia' quello del file (False). None = di uno non si capisce."""
    d, nell_indice = m["scarto"], {n for x in v["voci"] for n in range(x["da"], x["a"] + 1)}
    stampati = v["stampate"] | nell_indice
    del_file = {n + d for n in stampati} | v["file"] | ({n + d for n in v["file"]} if v["dubbio"] else set())
    tutti = [set(range(a, b + 1)) for g in pezzi for a, b in g]
    insieme = set().union(*tutti)
    if insieme <= del_file and ({n + d for n in stampati} <= insieme or not insieme <= stampati):
        return [False] * len(tutti)
    capi = {x["da"] for x in m.get("indice") or ()}
    come = [(x <= stampati, x <= del_file) for x in tutti]
    sicuri = {s for s, f in come if s != f}
    fuori = []
    for x, (s, f) in zip(tutti, come):
        if s == f and s:   # 10-13: stampate, o gia' girate? come gli altri pezzi
            if len(sicuri) != 1:
                return None
            fuori.append(next(iter(sicuri)))
        elif s == f:
            if v["prime"]:
                fuori.append(False)
                continue
            if sicuri != {False} and (sicuri != {True} or min(x) not in capi):   # un altro capitolo dell'indice, insieme a pagine stampate; o la copertina, insieme a quelle gia' girate
                return None
            fuori.append(sicuri == {True})
        else:
            fuori.append(s)
    return fuori


async def _letto(stato: dict, a: dict, chiedi, parole_di) -> dict | None:
    """I numeri stampati del PDF di questa chiamata: gia' visti, o letti adesso."""
    file = a["file"] if isinstance(a.get("file"), list) else [a.get("file")]
    if len(file) != 1 or not _solo(file[0]) or re.search(r"[*?]", str(file[0])):
        return None
    visti = stato.setdefault("pagine_stampate", {})
    stato["pagine_lette_adesso"] = False
    for dove, m in visti.items():
        if _solo(dove) in (_solo(file[0]), _solo(file[0]) + ".pdf"):
            return m
    letto = await chiedi({**{k: v for k, v in a.items() if k in ("file", "cartella", "parole_sue")}, "azione": "leggi"})
    if not letto.get("ok") or not letto.get("dati"):
        return None
    testo, altro = await parole_di(letto)
    quante = next((int(x[2]) for t in (altro, testo[-200:]) if (x := _SU_QUANTE.search(str(t or "")))), 0)
    m = visti[str(letto.get("dove") or file[0])] = numeri(testo, quante)
    stato["pagine_lette_adesso"] = True
    return m


async def sistema(stato: dict, a: dict, chiesto, chiedi, parole_di) -> tuple[dict, str, str]:
    """Prima di «dividi»: (gli argomenti coi numeri del file, che cosa si e' cambiato, il rifiuto)."""
    if a.get("azione") != "dividi" or a.get("gira") or not (pezzi := _pezzi(a.get("pagine"))) or not _PARLA.search(liscio(str(chiesto or "")[:6000])):
        return a, "", ""
    try:
        m = await _letto(stato, a, chiedi, parole_di)
    except Exception as exc:  # noqa: BLE001 - un aiuto in piu' non deve mai far cadere il lavoro
        print(f"[pagina stampata] saltata: {type(exc).__name__}")
        return a, "", ""
    if not _spostate(m):
        return a, "", ""
    v, d = _voluto(chiesto, m), m["scarto"]
    come = _girate(pezzi, v, m) if v["stampate"] or v["voci"] else None
    if v["dubbio"] and not v["voci"] or v["incerto"] and come is None and not stato.get("pagine_lette_adesso") and (v["stampate"] or v["voci"]):
        return a, (f" (Dall'app: in questo PDF il numero stampato sul foglio non e' quello del file: la stampata {m['prima'] - d} e' la {m['prima']} del file. Queste sono le pagine {'; '.join(', '.join(str(x) if x == y else f'{x}-{y}' for x, y in g) for g in pezzi)} del file: "
                   "se dalle parole dell'utente non e' chiaro quali voleva, diglielo in una riga.)"), ""
    if not v["stampate"] and not v["voci"]:
        return a, "", ""
    firma = json.dumps([_solo((a["file"] if isinstance(a["file"], list) else [a["file"]])[0]), pezzi])
    if come is None:
        if firma in stato.setdefault("pagine_stampate_dette", []) or len(stato["pagine_stampate_dette"]) >= 2:
            return a, "", ""
        stato["pagine_stampate_dette"].append(firma)
        if v["incerto"]:   # il PDF non l'aveva letto nessuno: quei numeri li ha presi dalle parole dell'utente
            return a, "", (f"NON CREATO ANCORA: in questo PDF il numero stampato sul foglio non e' quello del file: la stampata {m['prima'] - d} e' la {m['prima']} del file, e cosi' via. In «pagine» ci vanno i numeri del file. Se i tuoi sono quelli detti dall'utente, che parla dei numeri stampati, "
                           f"{'aggiungi' if d > 0 else 'togli'} {abs(d)} a ognuno (non alla prima e all'ultima del file) e rifai la chiamata; se erano gia' quelli del file, rimandala uguale.")
        giuste = sorted({n + d for n in v["stampate"]} | {n + d for x in v["voci"] for n in range(x["da"], x["a"] + 1)} | v["file"])
        return a, "", (f"NON CREATO ANCORA: in questo PDF il numero stampato sul foglio non e' quello del file (la stampata {m['prima'] - d} e' la {m['prima']} del file), e in «pagine» ce n'e' qualcuna che l'utente non ha detto. Lui ha chiesto "
                       + "; ".join(filter(None, (f"le stampate {_si_legge(v['stampate'])}" if v["stampate"] else "", *(f"«{x['titolo']}», stampate {_si_legge(range(x['da'], x['a'] + 1))}" for x in v["voci"]))))
                       + f": nel file sono {_si_legge(giuste)}. Rifai la chiamata coi numeri del file, e aggiungi solo quello che manca qui. Se le tue erano gia' quelle del file e vanno bene, rimandala uguale.")
    nuovi, k, detti = [], 0, []
    for g in pezzi:
        suo, sue = [], set()
        for x, y in g:
            passo = d if come[k] else 0
            suo.append((x + passo, y + passo))
            sue |= set(range(x + passo - d, y + passo - d + 1))
            k += 1
        nuovi.append(suo)
        detti.append(sue)
    if any(not 1 <= x <= y <= m["quante"] for g in nuovi for x, y in g):
        return a, "", ""
    stampate = set().union(*detti)
    stato["pagine_stampate_usate"] = {"nn": _si_legge(n for n in stampate if n > 0), "dove": m["dove"]}
    if not any(come):   # erano gia' quelle del file: detto qui, se no chi ricontrolla legge «10-13» e fa rifare un PDF giusto (AI vera, 1/1/2027)
        return a, f" (Dall'app: sono le pagine stampate {stato['pagine_stampate_usate']['nn']}, quelle chieste dall'utente. Va bene cosi', non rifarlo.)", ""
    scritte = "; ".join(", ".join(str(x) if x == y else f"{x}-{y}" for x, y in g) for g in nuovi)
    nuova = {**a, "pagine": scritte}
    if not a.get("nomi") and not str(a.get("in") or "").lower().endswith(".pdf"):   # se no il PC li chiamerebbe coi numeri del file
        detta = lambda x: ("prime pagine e " if min(x) < 1 and max(x) > 0 else "") + _si_legge(n for n in x if n > 0) if max(x) > 0 else "prime pagine"  # noqa: E731
        base = re.sub(r"(?i)\.pdf$", "", re.split(r"[\\/]", str((a["file"] if isinstance(a["file"], list) else [a["file"]])[0]))[-1])
        nuova["nomi"] = [f"{base} (senza pagine {detta(stampate)})"] if a.get("togli") else [f"{base} - {'pagina ' if len(x) == 1 and min(x) > 0 else '' if min(x) < 1 else 'pagine '}{detta(x)}" for x in detti]
    return nuova, (f" (Dall'app: in «pagine» c'erano i numeri stampati sul foglio, e li ho girati in quelli del file: {scritte}. Va bene cosi', non rifarlo: dentro ci sono le pagine stampate {stato['pagine_stampate_usate']['nn']}. All'utente di' questi numeri, e in una riga che sono "
                   f"quelli stampati {m['dove']} alla pagina, non quelli che mostra il programma dei PDF.)"), ""


def quante_sono(stato: dict, a: dict, chiesto) -> str:
    """Dopo un «dividi» che fa un PDF solo: quante pagine ha e quanti fogli vengono. Un'AI vera: «8 pagine, 2 fogli», ed erano dieci (1/1/2027). "" = non si sa."""
    stato.pop("pagine_del_pdf", None)
    pezzi = _pezzi(a.get("pagine"))
    if a.get("azione") != "dividi" or a.get("togli") or a.get("gira") or len(pezzi) != 1 or not 0 < (n := sum(y - x + 1 for x, y in pezzi[0])) <= 5000:
        return ""
    stato["pagine_del_pdf"] = n
    return f" Nel PDF nuovo le pagine sono {n}" + (f": {_fogli(n)} se si stampa fronte e retro, {n} se si stampa da una parte sola." if _CARTA.search(liscio(str(chiesto or "")[:6000])) else ".")


_CARTA = re.compile(r"\b(?:fogli|fronte|retro|stamp\w+|facciat\w|carta)\b")
_QUANTI_FOGLI = re.compile(r"(?<![\d.,-])(\d{1,4}|un|uno|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|quindici|venti) (?:sol[oi] )?fogli[oi]?\b(?! (?:di calcolo|excel|nuov|present))")
_QUANTE_PAGINE = re.compile(r"(?<![\d.,-])(\d{1,4}) pagine (?:in tutto|in totale|total\w+)\b|\b(?:in tutto|in totale)(?: (?:sono|ha|fa|fanno|vengono|contiene))? (\d{1,4}) pagine\b")
_IN_CIFRE = {"un": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "undici": 11, "dodici": 12, "quindici": 15, "venti": 20}


def _fogli(n: int) -> str:
    return "un foglio" if n <= 2 else f"{(n + 1) // 2} fogli"


def conto_sbagliato(stato: dict, risposta) -> str:
    """Quante pagine e quanti fogli, detti diversi da quelli del PDF appena fatto. Una volta sola."""
    n = stato.get("pagine_del_pdf")
    if not n or not stato.get("convertite") or stato.get("pagine_contate_detto") or not isinstance(risposta, str):
        return ""
    t = liscio(re.sub(r"[*_`]", "", risposta[:20_000]))
    fogli = {_IN_CIFRE.get(m[1]) or int(m[1]) for m in _QUANTI_FOGLI.finditer(t)} if _CARTA.search(t) else set()
    pagine = {int(m[1] or m[2]) for m in _QUANTE_PAGINE.finditer(t)}
    if (not fogli or fogli & {(n + 1) // 2, n}) and (not pagine or n in pagine):
        return ""
    stato["pagine_contate_detto"] = True
    return (f"il conto non torna: nel PDF che hai appena fatto le pagine sono {n}, cioe' {_fogli(n)} se si stampa fronte e retro e {n} da una parte sola. Il file va bene, non rifarlo: ridai la risposta per intero col numero giusto")


_LO_DICE = re.compile(r"\bstampat\w|\bnumer\w+\s(?:\w+\s){0,4}?(?:in (?:fondo|basso|cima|alto)|sul foglio|sulla carta|sulla pagina|a pie)|\b(?:scritt\w|che (?:si legg\w+|legg\w+|ved\w+|trov\w+))\s(?:\w+\s){0,2}?(?:in (?:fondo|basso|cima|alto)|sul foglio|sulla carta|sulla pagina|sulle pagine|a pie)|\bprinted\b|\bnumerazione\b")


def manca(stato: dict, risposta) -> str:
    """La risposta non dice che sono le pagine stampate, o racconta quelle del file. Una volta sola."""
    if storto := conto_sbagliato(stato, risposta):
        return storto
    if stato.get("pagine_stampate_detto") or not isinstance(risposta, str) or not risposta.strip():
        return ""
    if (u := stato.get("pagine_stampate_usate")) and stato.get("convertite"):
        if _LO_DICE.search(liscio(risposta[:20_000])):
            return ""
        stato["pagine_stampate_detto"] = True
        return (f"le pagine {u['nn']} sono quelle col numero stampato {u['dove']} al foglio, e il programma dei PDF ne mostra un altro: nella risposta non c'e' scritto, e l'utente aprendolo puo' pensare che siano sbagliate. Il file va bene, non rifarlo: ridai la risposta per intero, e di' in una riga "
                f"che le pagine sono quelle col numero stampato {u['dove']}")
    from . import estranei   # solo qui: serve di rado
    chiesto = estranei.intera(stato)
    for m in (stato.get("pagine_stampate") or {}).values():
        if not _spostate(m) or stato.get("convertite") or not 0 < len(nn := _voluto(chiesto, m)["stampate"]) <= 6:
            continue
        parole = lambda pp: {w for p in pp if 1 <= p <= len(m["pagine"]) for w in re.findall(r"[a-z]{5,}", liscio(m["pagine"][p - 1][:20_000]))}  # noqa: E731, B023
        giuste, storte = parole({n + m["scarto"] for n in nn}), parole(nn)
        dette = set(re.findall(r"[a-z]{5,}", liscio(risposta[:20_000]))) - set(re.findall(r"[a-z]{5,}", liscio(str(chiesto)[:6000])))
        male, bene = len(dette & (storte - giuste)), len(dette & (giuste - storte))
        if male >= 4 and bene * 3 <= male:
            stato["pagine_stampate_detto"] = True
            n = min(nn)
            return (f"hai raccontato la pagina {n} del file, e l'utente parla di quella col numero {n} stampato {m['dove']}, che nel file e' la {n + m['scarto']}. Li' c'e' scritto:\n" + "\n".join(f"[stampata {x}] {m['pagine'][x + m['scarto'] - 1].strip()[:2000]}" for x in sorted(nn)[:3] if x + m["scarto"] <= len(m["pagine"]))
                    + "\nRidai la risposta per intero con questo, e di' in una riga che e' il numero stampato sul foglio")
    return ""
