"""«Del Morellino 2019 mi restano 4 bottiglie, non 6, e il Vermentino adesso sta sullo scaffale C2. Il resto non toccarlo» (26/12/2026).

Provando Jack con un'AI vera, guardato il foglio sono nate due righe nuove, «Del Morellino» e «Vermentino», e quelle che c'erano sono rimaste com'erano. Qui si legge la frase accanto al foglio vero:
- cambi():  [(riga, colonna, valore nuovo)]. La riga si trova dal nome, e se ce n'e' piu' d'una da un'altra casella che ha detto («2019»); la colonna dal suo nome («4 bottiglie», «scaffale C2»), o
            perche' quel valore puo' stare in una sola («in C2»). «Non 6», «invece di 6», «da 6 a 4» sono il valore vecchio. «Ne abbiamo bevute 2» si toglie da quelle che ci sono;
- restano(): le chiamate gia' scritte per lo strumento dei fogli, una per casella non ancora a posto;
- fermo():  sta per aggiungere una riga che c'e' gia', o per scrivere quel valore da un'altra parte;
- solo_quelle(): cambia proprio le caselle dette, e allora non serve chiedere il permesso;
- manca():  alla fine, una casella detta che nel foglio e' ancora com'era.
Nel dubbio non dice niente. Solo regole, sta sul server: vale per ogni computer."""
from __future__ import annotations

import json
import re

from . import conti_detti, numero_detto, per_favore
from .quale_riga import liscio

_PEZZO = re.compile(r"\d+(?:[.,:/]\d+)*|[^\W_]+|[€%«»\"“”:=]")
_CODICE = re.compile(r"[a-z]{1,3}\d{1,4}[a-z]?|\d{1,3}[a-z]{1,2}")
_VUOTA = numero_detto._VUOTA
_CORTE = frozenset("il lo la i gli le l un uno una di del dello della dell dei degli delle d da dal dallo dalla dai a al allo alla all ai alle in nel nello nella nell nei nelle su sul sullo sulla sull sui sulle con per e ed o the of from in on at to a an my "
                   "der die das den dem des von vom im am zu le la les du de des au aux el los las del al do dos das no na".split())
_TRA = _CORTE | frozenset("e' era sono sta stanno va vanno diventa diventano adesso ora e adesso resta restano rimane rimangono ne ci mi numero n nr ha hanno costa costano passa passano segna metti cambia : = is are now to be ist jetzt est sont maintenant es son ahora agora".split())
_RESTA = re.compile(r"\b(?:lasci\w*|non (?:l[oaie] )?(?:tocc|cambi|modific)\w*|rest\w+ (?:com|ugual|cos)\w*|com'? ?era(?:no)?|va(?:nno)? ben\w|(?:e|sono) giust\w|leave|keep|unchanged|bleib\w*|laisse\w*|deja\w*|deixa\w*)\b")
_TOLTE = re.compile(r"\b(?:bevut|consumat|usat|vendut|regalat|rott|mangiat|tolt|scal(?:a|are|ami)\b|sottra|buttat|cedut|spedit|togli|tolg|finit[oaie] (?:altr|\d)|drank|used|sold|gave away|verkauft|verbraucht|vendu|utilis|vendid|usad|gastad)", re.I)
_MESSE = re.compile(r"\b(?:comprat|arrivat|ricevut|acquistat|ne ho pres|(?:altr[ie]|in piu) \d|bought|arrived|received|gekauft|achet|comprad|llegad|chegar)", re.I)
_QUANTE = re.compile(r"quant|q\.?ta|scort|giacen|pezzi|bottigl|numero|dispon|rimanen|esisten|stock|copie|qty|amount in|menge|anzahl|bestand|cantidad|existenc|quantit", re.I)
_PREZZO = re.compile(r"prezz|cost|tariff|price|preis|prix|preci|pre[çc]o", re.I)
_NON_ORA = re.compile(r"\?\s*$|^\W*(?:se|quando|quanto|quante|quanti|quale|chi|che|dove|dimmi|if|when|how|which|who|what|where|wenn|wie|wer|si|quand|combien|qui|cuando|cuanto|quien)\b")
# «fino a marzo», «da aprile in poi»: da una colonna a un'altra, non in una. «Da marzo ad aprile» pure
_DA_LI_IN_POI = re.compile(r"\b(?:fino a(?:l|lla)?|a partire da(?:l|lla)?|dopo|d[ae](?:l|lla)?|until|till|from|since|ab|bis|jusqu'a|depuis|hasta|desde|ate) (?:fine |tutto |tutta |inizio |il mese di )?([^\W\d_]{3,})")
# «la pagina 2027 uguale a quella del 2026»: quello che dice va in quella nuova, e non in quelle che ci sono
_PAGINA_NUOVA = re.compile(r"\b(?:pagin\w|fogli[oa]|linguett\w|sched[ae]|copia)\b[^.;!?]{0,60}\b(?:ugual\w|identic\w|come quell\w|stess\w)\b|\b(?:duplic|ricopi)\w+\b[^.;!?]{0,40}\b(?:pagin\w|fogli\w|linguett\w)|\b(?:aggiung|crea|fa|mett|prepar)\w*\b[^.;!?]{0,25}(?<!nel )(?<!nella )(?<!sul )(?<!sulla )(?<!al )(?<!alla )(?<!del )(?<!della )(?<!in )\b(?:pagin\w|fogli[oa]|linguett\w)(?: \w+)? (?:nuov\w|(?:19|20)\d\d)\b")
_POI_COME_PRIMA = re.compile(r"[,;(]? ?(?:e |poi |e poi )?(?:d[ae](?:l|lla)?|dopo) [^\W\d_]{3,20}(?: in poi)? (?:torn|rest|riman|e' (?:di nuovo|come)|(?:di nuovo|come|al) (?:prima|solito|normal))\w{0,8}(?: (?:come|a|al|quell\w|normal\w|prima|solit\w|di|era)\b){0,4}")   # «affitto di marzo a 600, da aprile torna normale»
MASSIMI = 12


def _pezzi(t: str) -> list[tuple[str, int, int]]:
    return [(m[0], m.start(), m.end()) for m in _PEZZO.finditer(t)]


def _parole(x) -> list[str]:
    return re.findall(r"\d+(?:[.,]\d+)*|[^\W_]+", liscio(str(x if x is not None else "")).replace("’", "'"))


def _stessa(a: str, b: str) -> bool:
    """«bottiglie» e «bottiglia», «scaffali» e «scaffale»."""
    return a == b or len(a) > 3 and len(b) > 3 and (a[:-1] == b[:-1] or a[:-1] == b or a == b[:-1])


def _e_numero(v: str) -> bool:
    return numero_detto._valore(v) is not None


def _come_sono(righe: list[list[str]], c: int) -> str:
    """Che cosa ci sta in quella colonna: «numeri», «anni», «codici» («C2»), «telefoni», «poche» (sempre le stesse poche parole), «testo», "" = vuota."""
    voci = [r[c].strip() for r in righe if c < len(r) and r[c].strip() not in _VUOTA]
    if not voci:
        return ""
    quota = lambda f: sum(bool(f(v)) for v in voci) >= 0.6 * len(voci)  # noqa: E731
    if quota(lambda v: len(re.sub(r"\D", "", v)) >= 6 and re.fullmatch(r"[\d\s+/.()-]+", v)):
        return "telefoni"
    if quota(lambda v: re.fullmatch(r"(?:19|20)\d\d", v)):
        return "anni"
    if quota(_e_numero):
        return "numeri"
    if quota(lambda v: _CODICE.fullmatch(liscio(v))):
        return "codici"
    diverse = {liscio(v) for v in voci}
    return "poche" if len(voci) >= 4 and len(diverse) <= max(2, len(voci) // 2) and all(len(v) <= 30 for v in diverse) else "testo"


def _nomi(righe: list[list[str]]) -> dict[tuple[str, ...], list[int]]:
    """{le parole del nome: le righe che si chiamano cosi'}."""
    fuori: dict[tuple[str, ...], list[int]] = {}
    for n, r in enumerate(righe):
        k = numero_detto._chiave(r)
        if k < 0 or len(r[k]) > 80 or re.match(r"(?i)\s*(?:total|somma|sum|media|gesamt|summe)", r[k]):
            continue
        if pp := tuple(p for p in _parole(r[k])):
            fuori.setdefault(pp, []).append(n)
    return fuori


_DOPO_UN_NOME = _TRA | frozenset("che non lascial tiene viene cambia cambiato cambiata paga pagato pagata deve vuole invece ieri oggi domani stamattina stasera stanotte poi anche dal passa sposta spostal "
                                "was has costs changed will zahlt hat kostet wurde a coute cuesta ha custa tem aumenta scende sale calano rimaste rimasti rimasta rimasto finito finita finiti finite".split())


def _chi(parole: list[str], nomi: dict[tuple[str, ...], list[int]], teste: set[str], maiuscole: frozenset[str], staccate: set[int]) -> list[tuple[int, int, list[int]]]:
    """[(da, a, righe)] dei nomi detti nella frase: intero, o con una parola che ha solo quello, scritta come un nome («la Marra»; ma «il meticcio nero» non e' il Nero d'Avola).
    «Longo Fabio» non e' Fabio Grassi, e «la pasta sfoglia» non e' la pasta. staccate: i posti delle parole che vengono dopo una virgola o due punti."""
    fuori: list[tuple[int, int, list[int]]] = []
    preso = [False] * len(parole)

    def finisce(a: int) -> bool:
        return a >= len(parole) or a in staccate or preso[a] or not parole[a][:1].isalpha() or parole[a] in _DOPO_UN_NOME or bool(_CODICE.fullmatch(parole[a]) or _RESTA.match(parole[a])) or any(_stessa(parole[a], t) for t in teste)
    for nome in sorted(nomi, key=len, reverse=True):
        suo = [p for p in nome if p not in _CORTE] or list(nome)
        for i in range(len(parole) - len(nome) + 1):
            if tuple(parole[i:i + len(nome)]) == nome and not any(preso[i:i + len(nome)]) and any(len(p) > 2 for p in suo) and (finisce(i + len(nome)) or parole[i + len(nome)] in maiuscole and len(nomi[nome]) == 1):
                fuori.append((i, i + len(nome), nomi[nome]))
                preso[i:i + len(nome)] = [True] * len(nome)
    di_chi: dict[str, set[tuple[str, ...]]] = {}
    for nome in nomi:
        for p in {p for p in nome if len(p) > 3 and p not in _CORTE and not p.isdigit()}:
            di_chi.setdefault(p, set()).add(nome)
    for i, p in enumerate(parole):
        if preso[i] or len(p) < 4 or p not in maiuscole or any(_stessa(p, t) for t in teste) or len(di_chi.get(p) or ()) != 1 or not finisce(i + 1):
            continue
        if i and i not in staccate and parole[i - 1] not in _CORTE and parole[i - 1] not in _DOPO_UN_NOME and not re.match(r"signor|dott|sig$|prof|client|soci[oa]|segna|metti|aggiorna|cambia", parole[i - 1]):
            continue
        fuori.append((i, i + 1, nomi[next(iter(di_chi[p]))]))
        preso[i] = True
    return sorted(fuori)


_VECCHIO = re.compile(r"(?:\b(?:non|not|nicht|pas|nao)(?: (?:piu|e|sono|piu a|a|al|allo|alla|in|sullo|sulla))?|\b(?:era|erano|was|were|prima|anziche|invece d\w{1,4}|instead of|al posto d\w{1,4}|en lugar de|au lieu de))(?: \w+)? §(\d+)§")
_DA_A = re.compile(r"\b(?:da|dal|dallo|dalla|dai|dagli|from|von|vom|de|du|del)(?: \w+)? §(\d+)§(?= (?:\w+ )?(?:a|al|allo|alla|ai|to|auf|zu|en|in|sullo|sulla)(?: \w+)? §)")


def _vecchi(parole: list[str]) -> set[int]:
    """I posti dei valori vecchi: «non 6», «invece di D4», «da 6 a 4», «dallo scaffale C2 allo scaffale A4», «era 6»."""
    piatta = " ".join(f"§{i}§" if re.match(r"\d", p) or _CODICE.fullmatch(p) else p for i, p in enumerate(parole) if p not in ("€", "%", ":", "="))
    return {int(m[1]) for cerca in (_VECCHIO, _DA_A) for m in cerca.finditer(piatta)}


def _valore(parole: list[str], grezze: list[str], i: int, tipo: str, celle: list[str], fino: int, vecchi: set[int]) -> tuple[str, int] | None:
    """Il valore che comincia li' vicino, saltando «e'», «adesso», «:»: (com'e' scritto, l'ultimo pezzo)."""
    j = i
    while j < fino and j - i < 4 and (parole[j] in _TRA or j in vecchi):
        j += 1
    if j >= fino:
        return None
    if tipo == "codici":
        return (grezze[j].upper() if all(c == c.upper() for c in celle) else grezze[j], j) if _CODICE.fullmatch(parole[j]) else None
    if tipo == "telefoni":
        k = j
        while k < fino and re.fullmatch(r"\d+", parole[k]):
            k += 1
        cifre = " ".join(grezze[j:k])
        return (cifre, k - 1) if len(re.sub(r"\D", "", cifre)) >= 6 else None
    if tipo in ("poche", "testo"):
        for quanti in (4, 3, 2, 1):
            detto = " ".join(parole[j:min(fino, j + quanti)])
            if uguale := next((c for c in celle if " ".join(_parole(c)) == detto), None):
                return uguale, min(fino, j + quanti) - 1
        if grezze[j] in "«\"“" and (fine := next((k for k in range(j + 1, fino) if grezze[k] in "»\"”"), None)):
            return " ".join(grezze[j + 1:fine]), fine
        return None
    return (grezze[j], j) if _e_numero(grezze[j]) else None


def cambi(chiesto, colonne: list[str], righe: list[list[str]]) -> list[dict]:
    """[{riga, colonna, nuovo, chi: le parole che trovano quella riga}] detti nella richiesta. [] = niente di sicuro."""
    if not isinstance(chiesto, str) or not colonne or not righe:
        return []
    nomi, fuori = _nomi(righe), {}
    tipi = [_come_sono(righe, c) for c in range(len(colonne))]
    chiave = max(range(len(colonne)), key=lambda c: sum(numero_detto._chiave(r) == c for r in righe))
    teste = [[p for p in _parole(c) if len(p) > 1 and p not in _CORTE] for c in colonne]
    tutte_le_teste = {p for t in teste for p in t}
    testo, segno = re.sub(r"[ \t]+", " ", conti_detti.cifre(chiesto[:4000])).replace("’", "'").replace("...", ", ").replace("…", ", "), 0
    maiuscole = frozenset(liscio(m[0]) for m in re.finditer(r"(?<![\w.!?] )(?<!\w)[A-ZÀ-Ý][^\W\d_]{3,30}|(?<=[^\W\d_] )[A-ZÀ-Ý][^\W\d_]{3,30}", chiesto[:4000]))
    for frase in re.split(r"[;!\n]|(?<=\?)|\.(?!\d)|:\s(?=[A-ZÀ-Ý])", testo):
        if not frase.strip() or _NON_ORA.search(liscio(frase)):
            continue
        frase = _POI_COME_PRIMA.sub(" ", frase, count=1) if " torn" in frase or " rest" in frase or " prima" in frase or " solito" in frase or " normale" in frase else frase
        if any(m[1] in tutte_le_teste for m in _DA_LI_IN_POI.finditer(liscio(frase))):   # «600 euro fino a marzo e 630 da aprile»: sono tante caselle, e 630 finiva in quella di marzo (1/1/2027)
            continue
        pezzi = _pezzi(frase)
        staccate = {i for i, p in enumerate(pezzi) if i and re.search(r"[,:()–—]|\s-\s", frase[pezzi[i - 1][2]:p[1]])}
        grezze = [p[0] for p in pezzi]
        parole = [liscio(p) for p in grezze]
        tolte, messe = bool(_TOLTE.search(liscio(frase))), bool(_MESSE.search(liscio(frase)))
        segno = -1 if tolte and not messe else 1 if messe and not tolte else segno if segno and not tolte and re.match(r"\W*(?:\d|poi|e poi|anche|tutt)", liscio(frase)) else 0
        if (chi := _chi(parole, nomi, tutte_le_teste, maiuscole, staccate)) and not (tolte and messe):
            _della_frase(frase, parole, grezze, chi, colonne, righe, tipi, teste, chiave, segno, fuori)
    return [v for v in fuori.values() if v][:MASSIMI]


def _quale_riga(parole: list[str], da: int, a: int, quali: list[int], righe: list[list[str]], chiave: int, tipi: list[str], usati: set[int]) -> tuple[int, tuple[int, str] | None]:
    """(la riga, la casella che l'ha distinta e che cosa c'e' scritto): «Morellino 2019». -1 = restano piu' d'una."""
    if len(quali) == 1:
        for i in (*range(a, min(len(parole), a + 2)), *range(max(0, da - 1), da)):   # «la Barbera 2022», e nel foglio c'e' quella del 2021: e' un'altra
            if re.fullmatch(r"(?:19|20)\d\d", parole[i]) and any(tipi[c] == "anni" and _parole(x) != [parole[i]] for c, x in enumerate(righe[quali[0]])):
                return -1, None
        return quali[0], None
    for vicino in ([i for i in range(a, min(len(parole), a + 4))], [i for i in range(max(0, da - 3), da)]):
        for i in vicino:
            if parole[i] in _CORTE:
                continue
            sue = [(n, (c, righe[n][c])) for n in quali for c in range(len(righe[n])) if c != chiave and tipi[c] and _parole(righe[n][c]) == [parole[i]]]
            if len({n for n, _v in sue}) == 1:
                usati.add(i)
                return sue[0]
    return -1, None


def _della_frase(frase: str, parole: list[str], grezze: list[str], chi: list, colonne: list[str], righe: list[list[str]], tipi: list[str], teste: list[list[str]], chiave: int, segno: int, fuori: dict) -> None:
    """segno: -1 se sono cose tolte da quelle che ci sono, 1 se si aggiungono, 0 se e' il valore nuovo."""
    vecchi, trovate = _vecchi(parole), []
    for k, (da, a, quali) in enumerate(chi):
        usati: set[int] = set()
        n, distinta = _quale_riga(parole, da, a, quali, righe, chiave, tipi, usati)
        trovate.append({"da": da, "a": a, "quali": quali, "riga": n, "distinta": distinta, "usati": usati, "inizio": chi[k - 1][1] if k else 0, "fino": chi[k + 1][0] if k + 1 < len(chi) else len(parole)})
    usati = set().union(*(t["usati"] for t in trovate))
    ferme = [bool(_RESTA.search(" ".join(parole[t["a"]:t["fino"]]))) for t in trovate]
    dette = [[] if ferma else _nominate(parole, grezze, t["a"], t["fino"], usati, vecchi, righe, tipi, teste, chiave) for t, ferma in zip(trovate, ferme)]
    if not any(dette):   # «sullo scaffale C2 mettici il Vermentino», «4 bottiglie di Morellino 2019»
        dette = [[] if ferma else _nominate(parole, grezze, t["inizio"], t["da"], usati, vecchi, righe, tipi, teste, chiave) for t, ferma in zip(trovate, ferme)]
    if not any(dette) and not any(ferme):
        dette = _in_fila(frase, parole, grezze, trovate, usati, vecchi, colonne, righe, tipi, teste, chiave) or dette
    for t, ferma, coppie in zip(trovate, ferme, dette):
        n = t["riga"]
        if not coppie and not ferma:
            coppie = _solo_li(parole, grezze, t["a"], t["fino"], usati, vecchi, righe, tipi, chiave)
        if n < 0 and len({c for c, _v in coppie}) == 1:   # la riga la dice anche il valore vecchio: «non 6»
            col_vecchio = [r for r in t["quali"] if any(_parole(righe[r][coppie[0][0]]) == [parole[i]] for i in vecchi if t["a"] <= i < t["fino"])]
            n = col_vecchio[0] if len(col_vecchio) == 1 else -1
        if n < 0:
            continue
        for c, v in coppie:
            adesso = righe[n][c].strip()
            if tipi[c] == "numeri" and segno:
                if (prima := numero_detto._valore(adesso)) is None or (quanto := prima if v == "tutto" else numero_detto._valore(v)) is None or segno < 0 and quanto > prima:
                    continue
                v = f"{round(prima + segno * quanto, 4):g}"
            elif v == "tutto":
                continue
            if _parole(v) == _parole(adesso) or tipi[c] == "numeri" and numero_detto._valore(v) == numero_detto._valore(adesso):
                fuori.setdefault((n, c), None)   # e' gia' cosi'
            elif (n, c) in fuori and fuori[n, c] and fuori[n, c]["nuovo"] != v:   # detto due volte in due modi
                fuori[n, c] = None
            else:
                fuori[n, c] = {"riga": n, "colonna": colonne[c], "nuovo": v, "era": "" if adesso in _VUOTA else adesso, "distinta": t["distinta"], "chi": " ".join(x for x in (righe[n][chiave], t["distinta"][1] if t["distinta"] else "") if x)}


def _celle(righe: list[list[str]], c: int) -> list[str]:
    return list(dict.fromkeys(r[c].strip() for r in righe if c < len(r) and r[c].strip() not in _VUOTA))


def _nominate(parole: list[str], grezze: list[str], da: int, fino: int, usati: set[int], vecchi: set[int], righe: list[list[str]], tipi: list[str], teste: list[list[str]], chiave: int) -> list[tuple[int, str]]:
    """[(colonna, valore)] con la colonna detta per nome: «4 bottiglie», «scaffale C2», «telefono: 333…»."""
    fuori, presi = [], set(usati)
    for c, testa in enumerate(teste):
        if c == chiave or not testa or not tipi[c]:
            continue
        for i in range(da, fino):
            if i in presi or not all(i + j < fino and _stessa(parole[i + j], t) for j, t in enumerate(testa)):
                continue
            dopo = i + len(testa)
            if tipi[c] == "numeri" and i - 1 >= da and i - 1 not in presi | vecchi and _e_numero(grezze[i - 1]) and grezze[i - 1] not in ("0",):
                fuori.append((c, grezze[i - 1]))
                presi |= {i - 1, i}
                break
            if v := _valore(parole, grezze, dopo, tipi[c], _celle(righe, c), fino, vecchi | presi):
                fuori.append((c, v[0]))
                presi |= {i, *range(dopo, v[1] + 1)}
                break
    return fuori


_UNITA = re.compile(r"kg|g|gr|grammi|chil\w|etti|l|litr\w|ml|cl|pezz\w|carton\w|scatol\w|bottigl\w+|pacc\w+|confezion\w|cass\w|sacc\w+|euro|eur|€|copi[ae]|unita|barattol\w|vasett\w|rotol\w|fogli\w?|bottles?|boxes|pieces?|pcs|flasche\w?|stuck|bouteilles?|botellas?|garrafas?|cajas?|caixas?|kisten?")
_PRIMA_DI_UN_VALORE = _TRA | frozenset("ho abbiamo hai avete solo soltanto ancora circa altri altre altro altra piu meno quasi appena esattamente tocca siamo contate contati tot only just still about have we i got".split())
_FATTO = re.compile(r"[a-z]{2,}(?:at|ut|it|es|ers|ott|ort|unt)[oaie]|scal\w{0,3}|togli\w{0,3}|sold|used|bought|drank|consum\w+")


def _un_valore(parole: list[str], i: int, trovate: list[dict], testa: list[str]) -> bool:
    """Quel numero e' quanto ce n'e', o quanto costa: accanto ha un'unita', la colonna, il nome, o un verbo; non un'altra cosa contata."""
    nomi = {t["da"] for t in trovate}
    dopo = parole[i + 1] if i + 1 < len(parole) else ""
    prima = parole[i - 1] if i else ""
    if dopo in ("euro", "eur", "€") or prima == "€":
        return True
    if dopo and i + 1 not in nomi and not (_UNITA.fullmatch(dopo) or dopo in _DOPO_UN_NOME or not dopo[:1].isalpha() or any(_stessa(dopo, t) for t in testa) or dopo in ("sola", "solo", "sole", "soli", "in", "ancora", "adesso", "ora")):
        return False
    return not prima or prima in _PRIMA_DI_UN_VALORE or not prima[:1].isalpha() or any(i == t["a"] for t in trovate) or bool(_FATTO.fullmatch(prima)) or any(_stessa(prima, t) for t in testa)


def _in_fila(frase: str, parole: list[str], grezze: list[str], trovate: list[dict], usati: set[int], vecchi: set[int], colonne: list[str], righe: list[list[str]], tipi: list[str], teste: list[list[str]], chiave: int) -> list[list[tuple[int, str]]]:
    """«La Barbera costa 11 euro e la Falanghina 9,50», «3 cartoni di pelati e 10 kg di pasta»: un nome e un numero, un nome e un numero, tutti nella stessa colonna. [] = non e' chiaro."""
    numeri = [c for c, t in enumerate(tipi) if t == "numeri" and c != chiave]
    dette = [c for c in numeri if teste[c] and any(all(i + j < len(parole) and _stessa(parole[i + j], t) for j, t in enumerate(teste[c])) for i in range(len(parole)))]
    piatta = " ".join(parole)
    if len(dette) == 1:
        colonna = dette[0]
    elif re.search(r"€|\beuro?\b|\bcost(?:a|ano)\b|\bprezz", piatta):
        sue = [c for c in numeri if _PREZZO.search(colonne[c])]
        colonna = sue[0] if len(sue) == 1 else -1
    else:
        sue = [c for c in numeri if _QUANTE.search(colonne[c])]
        colonna = sue[0] if len(sue) == 1 else numeri[0] if len(numeri) == 1 else -1
    if colonna < 0:
        return []
    pezzi = [(t["da"], "n", k) for k, t in enumerate(trovate)]
    posti = [m.start() for m in _PEZZO.finditer(frase)]
    for i, g in enumerate(grezze):
        if parole[i].startswith("tutt") and re.match(r"(?:(?:il|lo|la|i|gli|le|l) )?§", " ".join("§" if any(t["da"] == j for t in trovate) else parole[j] for j in range(i + 1, min(len(parole), i + 3)))):
            pezzi.append((i, "#", "tutto"))
        if i in usati | vecchi or not _e_numero(g) or any(t["da"] <= i < t["a"] for t in trovate):
            continue
        if not _un_valore(parole, i, trovate, teste[colonna]):   # «si ferma tre notti», «il codice pratica 2026118»
            return []
        if numero_detto._NON_UN_VALORE.search(liscio(frase[max(0, posti[i] - 12):posti[i]])) or numero_detto._DOPO_NON.match(liscio(frase[posti[i] + len(g):posti[i] + len(g) + 14])):
            return []
        pezzi.append((i, "#", (i, g)))
    pezzi.sort(key=lambda p: p[0])
    come = "".join(p[1] for p in pezzi)
    if not come or len(come) > 2 * MASSIMI or come not in ("n#" * (len(come) // 2), "#n" * (len(come) // 2)):
        return []
    misura = next((c for c, h in enumerate(colonne) if re.match(r"(?i)\W*(?:unit|u\.? ?m|misura|einheit|unidad)", h)), -1)
    fuori: list[list[tuple[int, str]]] = [[] for _ in trovate]
    for x, y in zip(pezzi[::2], pezzi[1::2]):
        k, v = (x[2], y[2]) if x[1] == "n" else (y[2], x[2])
        if (y[0] - trovate[k]["a"] > 6) if x[1] == "n" else (y[0] - x[0] > 4):   # «Verdolini», e «due colonne» dall'altra parte della frase
            return []
        if v != "tutto":
            i, v = v
            unita = parole[i + 1] if i + 1 < len(parole) and i + 1 != trovate[k]["da"] else ""
            sua = _parole(righe[trovate[k]["riga"]][misura]) if misura >= 0 and trovate[k]["riga"] >= 0 else []
            if sua and unita and unita not in _CORTE and not _stessa(unita, sua[0]) and re.fullmatch(r"kg|g|gr|grammi|chil\w|etti|l|litr\w|ml|cl|pezz\w|carton\w|scatol\w|bottigl\w+|pacc\w+|confezion\w|cass\w|sacc\w+", unita):
                return []   # «500 grammi di pasta», e nel foglio sono chili
        fuori[k] = [(colonna, v)]
    return fuori


_E_ADESSO = frozenset("e' è ha sta va passa diventa adesso ora vuole fa segna segnalo segnala metti mettilo mettila is has goes moves becomes now hat ist geht est passe va pasa esta passa".split())


def _solo_li(parole: list[str], grezze: list[str], da: int, fino: int, usati: set[int], vecchi: set[int], righe: list[list[str]], tipi: list[str], chiave: int) -> list[tuple[int, str]]:
    """«Adesso sta in C2», «ha pagato», «passa al turno di sera»: la colonna non la dice, ma quel valore puo' stare in una sola."""
    fuori = []
    for i in range(da, fino):
        if i in usati | vecchi:
            continue
        p = parole[i]
        if _CODICE.fullmatch(p) and len(sue := [c for c, t in enumerate(tipi) if t == "codici" and c != chiave]) == 1:
            fuori.append((sue[0], grezze[i].upper() if all(x == x.upper() for x in _celle(righe, sue[0])) else grezze[i]))
        elif len(p) > 3 and len(sue := [(c, x) for c, t in enumerate(tipi) if t == "poche" and c != chiave for x in _celle(righe, c) if len(_parole(x)) == 1 and _stessa(_parole(x)[0], p)]) == 1:
            vicine = parole[max(da - 1, i - 3):i]
            if not re.search(r"\bnon\b", " ".join(parole[max(da, i - 4):i])) and i - da <= 6 and (i == da or _E_ADESSO.intersection(vicine)):
                fuori.append(sue[0])
    return fuori if len({c for c, _v in fuori}) == len(fuori) else []


# ---- vuole cambiato proprio quel foglio?

_ORDINA = re.compile(r"\b(?:aggiorn|segna(?:l[oaie]|mi|re|ci|telo)?\b|cambi(?:a|al[oaie]|are|ami)\b|modific|corregg|corrett|sistema(?:l[oaie]|mi|re)?\b|mett(?:i|il[oaie]|ici|ere|imi|iamo)\b|scriv(?:i|il[oaie]|ici|ere|imi)\b|riport(?:a|al[oaie]|ami)\b|"
                     r"port(?:a|al[oaie]|are)\b|scal(?:a|al[oaie]|are|ami)\b|togli|registr(?:a|al[oaie]|are|ami)\b|annot(?:a|al[oaie]|are|ami)\b|impost(?:a|al[oaie]|are)\b|sostitui|spost(?:a|al[oaie]|are|ami)\b|"
                     r"updat|change|correct|fix|set\b|put\b|write|move|mark|ander|aktualis|trag\b|setz|korrig|mets\b|change[rsz]?\b|corrig|modifi|cambi[ae]|actualiz|atualiz|pon\b|corrij|muda\b|altera)", re.I)
_NOVITA = re.compile(r"\bnon (?:piu |e piu |e |sono |a |al |in )?(?:€ ?)?\d|\binvece (?:di|del|dell'|che)\b|\banziche\b|\b(?:adesso|ora|d'ora in poi|da oggi|da ieri|da domani|da lunedi|da gennaio|now|from now on|jetzt|ab heute|maintenant|desormais|ahora|agora)\b|\b(?:e|sono|e') (?:passat|diventat|cambiat|sces|salit|spostat)\w|"
                     r"\b(?:passa|passano|diventa|diventano) (?:a|al|da|di|in)\b|\bnon (?:c'e|ci sono) piu\b|\binstead of\b|\bstatt\b|\bau lieu\b|\ben vez\b|\bem vez\b", re.I)
_IL_RESTO = re.compile(r"\b(?:(?:il|tutto il|del|al) resto|le altre|gli altri|l'altra|l'altro|the rest|the others|den rest|le reste|el resto|o resto)\b.{0,30}?\b(?:com'?|non|ugual|cos|ben|as it|as they|alone|unchanged|wie|comme|igual|como)", re.I)
_ALTROVE = re.compile(r"\b(?:gestional\w|programm(?:a|i|ino)|applicazion\w|sito|portale|pagina web|whatsapp|software|website|web site|webseite|programme|logiciel|sitio|aplicaci\w+|aplicativo)\b", re.I)


def vuole(chiesto) -> bool:
    """Dice come devono diventare delle caselle: un ordine («segna», «scala»), o una cosa che e' cambiata («adesso», «non 6», «il resto non toccarlo»). Una domanda no."""
    if not isinstance(chiesto, str) or not chiesto.strip():
        return False
    t = liscio(chiesto[:4000]).replace("’", "'")
    if any(f.rstrip("»”\")' ").endswith("?") and not per_favore.chiede_di_fare(f) for f in re.split(r"(?<=[.!?;])\s+|\n", chiesto[:4000])):
        return False
    return bool(_ORDINA.search(t) or _NOVITA.search(t) or _IL_RESTO.search(t))


def parla_di(chiesto, file) -> bool:
    """Il foglio da cambiare e' quello, e non un programma dove riportare le stesse cose."""
    from . import dagli_appunti, pronti_fogli   # solo qui: si appoggiano a tante altre
    file = file if isinstance(file, str) else next(iter(file or []), "") if isinstance(file, (list, tuple)) else ""
    if not file or not vuole(chiesto) or _PAGINA_NUOVA.search(liscio(chiesto[:4000])) or _ALTROVE.search(liscio(chiesto[:4000])) or dagli_appunti.e_la_fonte(chiesto):
        return False
    nomi = [numero_detto._corto(n).lstrip("*") for n in pronti_fogli.nominati(chiesto)]   # se un foglio lo nomina, e' quello
    return any(numero_detto._corto(file).endswith(n) for n in nomi) if nomi else pronti_fogli._ne_parla(chiesto[:6000], str(file))


# ---- le chiamate, e i controlli

DETTE = "QUELLO CHE HA DETTO L'UTENTE"


def _dei_fogli(chiesto, testo: str) -> list[dict]:
    """Le voci dette, di un Excel com'e' stato letto: con tutto quello che serve per ritrovarle anche dopo."""
    fuori = []
    for foglio, colonne, righe in (tutti := numero_detto.fogli(testo)):
        if cc := cambi(chiesto, colonne, righe):
            fuori.append([{"foglio": foglio if len(tutti) > 1 else "", "colonne": colonne, "nome": (k := numero_detto._chiave(righe[c["riga"]]), righe[c["riga"]][k]), "distinta": c["distinta"], "dove": colonne.index(c["colonna"]), **c} for c in cc])
    fuori.sort(key=len, reverse=True)   # la stessa cosa detta puo' stare in due fogli: vale quello dove ne tornano di piu'
    return fuori[0] if len(fuori) == 1 or fuori and len(fuori[0]) > len(fuori[1]) else next((v for v in fuori if v[0]["foglio"] == numero_detto.fogli(testo)[0][0]), []) if fuori else []


def _chiamata(file, c: dict) -> dict:
    v = numero_detto._valore(c["nuovo"]) if re.fullmatch(r"-?\d+(?:[.,]\d+)?", str(c["nuovo"])) and _e_numero(c["era"] or "0") else None
    return {"file": [file] if isinstance(file, str) else list(file), "che": "scrivi", **({"foglio": c["foglio"]} if c["foglio"] else {}), "quale": c["chi"], "colonna": c["colonna"], "valore": (int(v) if v == int(v) else v) if v is not None else c["nuovo"]}


def _uguali(a, b) -> bool:
    x, y = numero_detto._valore(a), numero_detto._valore(b)
    return x == y if x is not None and y is not None else _parole(a) == _parole(b)


def _adesso(c: dict, testo: str) -> str | None:
    """Che cosa c'e' adesso in quella casella. None = la riga non si ritrova."""
    for foglio, colonne, righe in numero_detto.fogli(testo):
        if c["foglio"] and foglio != c["foglio"] or colonne != c["colonne"]:
            continue
        sue = [r for r in righe if r[c["nome"][0]] == c["nome"][1] and (not c["distinta"] or _uguali(r[c["distinta"][0]], c["distinta"][1]) or c["distinta"][0] == c["dove"])]
        if len(sue) == 1:
            return sue[0][c["dove"]]
    return None


def _voci(stato: dict, a: dict, chiesto) -> tuple[str, list[dict]]:
    """(il file, le caselle dette). Si leggono sul foglio com'era la prima volta: «ne abbiamo bevute 2» dopo averle tolte non vale piu'."""
    f = a.get("file")
    corto = numero_detto._corto(f if isinstance(f, str) else f[0] if isinstance(f, (list, tuple)) and f else "")
    if not corto or not (testo := numero_detto._del_file(stato, a)):
        return "", []
    tutte = stato.setdefault("caselle_dette", {})
    if corto not in tutte:
        file = testo[1:].split("»", 1)[0]
        tutte[corto] = (file, _dei_fogli(chiesto, testo) if parla_di(chiesto, file) else [])
    return tutte[corto]


def restano(stato: dict, a: dict, chiesto) -> str:
    """Da mettere sotto al foglio appena letto, o appena cambiato: le caselle dette e non ancora a posto, con le chiamate. "" = niente di sicuro, o sono tutte a posto."""
    file, voci = _voci(stato, a, chiesto)
    testo = numero_detto._del_file(stato, a) if voci else ""
    mancano = [c for c in voci if (ora := _adesso(c, testo)) is not None and not _uguali(ora, c["nuovo"])]
    if not mancano:
        return ""
    return (f"\n{DETTE}, casella per casella (le righe ci sono gia': non se ne aggiungono):\n"
            + "\n".join(f"- «{c['chi']}», {c['colonna']}: da «{c['era'] or 'vuota'}» a «{c['nuovo']}»: pc_foglio con {json.dumps(_chiamata(file, c), ensure_ascii=False)}" for c in mancano))


def _cambiate(a: dict, prova: str) -> list[dict]:
    """Le caselle che cambierebbero, dette dal PC con la prova: [{riga: le sue celle o {}, colonna, era, nuovo}]."""
    fuori = []
    celle = lambda t: dict((x.partition(": ")[0].strip(), x.partition(": ")[2].strip()) for x in t.split(" | "))  # noqa: E731
    for m in re.finditer(r"(?m)^- riga \d{1,7}, com'era: (.*)\n\s+adesso: (.*)$", prova):
        era, ora = celle(m[1]), celle(m[2])
        diverse = [c for c in ora if ora[c] != era.get(c, "")]
        colonna = next((c for c in diverse if liscio(c) == liscio(str(a.get("colonna") or ""))), next((c for c in diverse if _uguali(ora[c], a.get("valore"))), ""))
        if colonna:
            fuori.append({"riga": era, "colonna": colonna, "era": era.get(colonna, ""), "nuovo": ora[colonna]})
    for m in re.finditer(r"(?m)^- riga \d{1,7}, (?!com'era: )([^:\n]{1,80}): (?:da «([^»\n]*)» a )?«?([^»\n]*)»?$", prova):
        fuori.append({"riga": {}, "colonna": m[1], "era": m[2] or "", "nuovo": m[3]})
    return fuori


def _e_questa(x: dict, c: dict) -> bool:
    return liscio(x["colonna"]) == liscio(c["colonna"]) and _uguali(x["nuovo"], c["nuovo"]) and (
        _uguali(x["riga"].get(c["colonne"][c["nome"][0]], ""), c["nome"][1]) and (not c["distinta"] or c["distinta"][0] == c["dove"] or _uguali(x["riga"].get(c["colonne"][c["distinta"][0]], ""), c["distinta"][1])) if x["riga"] else _uguali(x["era"] or "(vuota)", c["era"] or "(vuota)"))


def solo_quelle(stato: dict, a: dict, chiesto, prova) -> bool:
    """Cambia proprio le caselle che ha detto l'utente, coi valori che ha detto lui: il permesso e' la richiesta."""
    if a.get("che") not in ("scrivi", "compila") or not (voci := _voci(stato, a, chiesto)[1]):
        return False
    cc = _cambiate(a, str(prova or ""))
    return bool(cc) and len(cc) <= len(voci) and all(any(_e_questa(x, c) for c in voci) for x in cc)


def _giorni(valori) -> set[tuple[int, int, int]]:
    """Le date scritte in una riga: «25/12/2026», «2026-12-25»."""
    t = " | ".join(str(v) for v in valori)[:2000]
    return {(int(m[3]), int(m[2]), int(m[1])) for m in re.finditer(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?!\d)", t)} | {(int(m[1]), int(m[2]), int(m[3])) for m in re.finditer(r"(?<!\d)(\d{4})-(\d\d)-(\d\d)(?!\d)", t)}


def _c_e_gia(a: dict, testo: str) -> list[str]:
    """Le righe che sta per aggiungere e che nel foglio ci sono gia', con lo stesso nome («Del Morellino»)."""
    nuove = a.get("righe")
    if isinstance(nuove, str):
        try:
            nuove = json.loads(nuove)
        except (ValueError, RecursionError):
            return []
    fuori = []
    pulito = lambda x: tuple(p for p in _parole(x) if p not in _CORTE)  # noqa: E731
    for _f, _colonne, righe in numero_detto.fogli(testo):
        nomi = {q for n in _nomi(righe) if (q := tuple(p for p in n if p not in _CORTE))}
        for d in nuove[:100] if isinstance(nuove, list) else []:
            valori = list(d.values()) if isinstance(d, dict) else d if isinstance(d, list) else []
            if uno := next((v for v in valori[:3] if (pp := pulito(v)) and any(len(p) > 2 and not p.isdigit() for p in pp) and (pp in nomi or any(set(n) <= set(pp) and len(pp) - len(n) < 2 for n in nomi))), None):
                sue = [r for r in righe if any(set(pulito(uno)) & set(pulito(x)) for x in (r[:3] if isinstance(r, list) else list(r.values())[:3]))]
                if (di_ora := _giorni(valori)) and (di_allora := {g for r in sue for g in _giorni(r if isinstance(r, list) else r.values())}) and not di_ora & di_allora:   # la farmacia del 25 non e' quella del 9: e' un'altra spesa (26/12/2026)
                    continue
                fuori.append(str(uno))
    return list(dict.fromkeys(fuori))


def fermo(stato: dict, a: dict, chiesto, prova: str = "") -> str:
    """Sta per aggiungere una riga che c'e' gia', o per scrivere il valore detto in un'altra casella. "" = va bene, o non si sa."""
    if a.get("azione") != "foglio" or a.get("che") not in ("aggiungi", "scrivi", "compila") or stato.get("caselle_fermate", 0) >= 3 or not (detto := restano(stato, a, chiesto)):
        return ""
    voci = _voci(stato, a, chiesto)[1]
    if a["che"] == "aggiungi":
        nuove = [set(_parole(r)) for r in re.findall(r"(?m)^- riga \d+: ([^\n]+)", prova)]
        if a.get("chi_c_e") == "aggiorna" and prova and not any(set(_parole(c["nome"][1])) & r for c in voci for r in nuove):   # «da gennaio la piega 22 euro, aggiornami il listino»: il PC la riga l'ha riconosciuta, e cambia quella
            return ""
        if not (gia := [x for x in _c_e_gia(a, numero_detto._del_file(stato, a)) if any(set(_parole(c["nome"][1])) & set(_parole(x)) for c in voci)]):
            return ""
        no = f"NON AGGIUNTO: {', '.join(f'«{x}»' for x in gia[:5])} nel foglio c'e' gia', e l'utente vuole cambiate le caselle di quella riga."
    else:
        fuori = [x for x in _cambiate(a, prova) if not any(_e_questa(x, c) for c in voci) and any(_uguali(x["nuovo"], c["nuovo"]) for c in voci)]
        if not fuori:
            return ""
        riga, detta = " ".join(map(str, fuori[0]["riga"].values())), set(_parole(chiesto))
        sua = any(_uguali(fuori[0]["riga"].get(c["colonne"][c["nome"][0]], ""), c["nome"][1]) for c in voci)
        nominata = any(len(p) > 3 and p in detta for p in _parole(riga))
        chi = (fuori[0]["colonna"], fuori[0]["nuovo"], riga)
        if not sua and (nominata or numero_detto.anche_altre(liscio(str(chiesto)))) or chi in (gia := stato.setdefault("caselle_insistite", set())) and nominata:   # «la barba uguale alla piega»; o insiste, e quella riga l'ha nominata
            return ""
        gia.add(chi)
        no = f"NON CAMBIATO: «{fuori[0]['nuovo']}» finirebbe in {fuori[0]['colonna']}" + (f" di «{next(iter(fuori[0]['riga'].values()), '')}»" if fuori[0]["riga"] else "") + ", e l'utente l'ha detto di un'altra casella."
    stato["caselle_fermate"] = stato.get("caselle_fermate", 0) + 1
    return no + detto


def manca(stato: dict, risposta) -> str:
    """Una casella detta che nel foglio e' ancora com'era. "" = sono tutte a posto, o non si sa."""
    for corto, (file, voci) in (stato.get("caselle_dette") or {}).items():
        detto = restano(stato, {"file": [corto]}, "") if voci else ""
        if detto and not all(numero_detto._lo_dice(risposta, c["nome"][1]) for c in voci):
            return f"il lavoro non e' finito: in «{file}» ci sono ancora caselle com'erano." + detto
    return ""
