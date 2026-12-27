"""«Storia economica e inglese in Esami dati», «una cartella per ogni materia, cioe' chimica e latino»: piu' cose dette insieme, e dove vanno (26/12/2026).

Provando con un'AI vera: «una cartella per ogni materia che devo ancora dare, cioe' microeconomia, statistica e diritto privato… storia economica e inglese in una cartella Esami dati». Le cartelle l'utente le aveva dette
tutte, e l'app ne leggeva una sola, «Esami», con dentro solo la storia: il resto l'ha indovinato l'AI, con «Inglese», «Storia economica» e «Thesis». E «le bollette e le ricevute in Casa» lasciava fuori le ricevute.
- voci():            «le bollette della luce e del gas»: bolletta + luce, bolletta + gas. [] = e' una cosa sola, o non si capisce: vale la regola di prima;
- una_per_ognuna():  «una cartella per ogni cliente: Verdolini, Orsini e Bassetti», «tre cartelle: antipasti, primi e dolci», «dividi le foto in Belle e Brutte»: i nomi delle cartelle, che sono anche le parole da cercare nei
                     file. «Belle e Brutte» si leggeva come una cartella sola, e l'app ci avrebbe messo subito tutte le foto;
- quanto():          quel file e' una di queste cose? Solo se nel suo nome ci sono tutte le parole di una;
- gli_altri():       «le bollette della luce in Luce e le altre in Varie»: le altre bollette, e non il contratto dell'affitto. «Le altre foto in Foto»: le foto, e non anche i PDF.
Nel dubbio niente: decide l'AI, come prima. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import functools
import re

from . import in_ordine
from .quale_riga import liscio

_ARTICOLI = frozenset("il lo la l i gli le un uno una dei degli delle the an die der das den les los las el os as".split())
_DI = frozenset("di del dello della dell dei degli delle d da dal dalla of from von vom de du des do dos das".split())
_QUELLE = frozenset("quello quella quelli quelle ciò cio those ceux celles tutto tutta tutti tutte all alle tous toutes todos todas anche pure also auch aussi tambien tambem invece mentre poi quindi e ed ma and".split())
# «Inglese li ho già dati», «le bollette le voglio in…»: la cosa e' finita li', il resto non dice com'e' fatta
_PRONOMI = frozenset("li le lo la l".split())
_RIPRESA = frozenset("ci ce si ne mi me ti sono stanno sta e' era erano ho hai ha abbiamo hanno vanno va vai vadano andrebbero devono deve voglio vorrei they it go goes should must are is have".split())
_E_POI_FA = re.compile(r"(?:ho|hai|ha|abbiamo|avete|hanno|avevo|voglio|vorrei|vogliamo|vorremmo|puoi|potresti|devi|dovresti|tengo|tieni|teniamo|lasci\w*|mett\w*|spost\w*|port\w*|infil\w*|fai|facciamo|raccogl\w*|sistem\w*)\Z")
# «Salvala», «scrivilo»: un ordine, non una cosa
_COL_PRONOME = re.compile(r"(?:salv|copi|stamp|apri|chiudi|cerc|trov|guard|controll|rinomin|cancell|elimin|cestin|mand|invi|scrivi|leggi|prendi|port|tir|butt|scaric|caric|convert|unisci|dividi|aggiungi|togli|estrai|comprimi|sistem|ordin|raccogli|fa|lasci|tieni|separ|smist|registr|segn|inserisc|aggiorn|incoll|alleg)\w{0,3}?l[aoie]")
# Chiudono un elenco: «chimica, latino e storia coi suoi file dentro»
_CHIUDE = frozenset("a ad al con coi col cogli in nel nella nei nelle dentro dove per se così cosi poi sul sulla sui mettendo mettici metti mettimi con with and so each inside into where that please grazie thanks eccetera ecc etc insomma".split())
_CHE = frozenset("cioe ossia ovvero tipo come tra fra che chi cui quando perché perche which who whose when because non senza tranne eccetto not without except".split())
_PARTICIPIO = re.compile(r"(?:\w{3,}(?:at|it|ut|ust|ert|ess|ott|int|ist)|\w{0,6}(?:chius|clus|divis|decis|sospes|pres))[oaie]")
_SEPARA = re.compile(r"(\s{0,3},?\s{1,3}(?:e|ed|o|od|oppure|and|or|und|oder|et|ou|y)\s{1,3}|\s{0,3},\s{0,3})", re.I)
_PEZZETTI = re.compile(r"[^\W\d_]+['’]?|\d+|[^\w\s]")


def _cosa(pezzo: str) -> dict:
    """«le bollette della luce le voglio» -> {"parole": [bollette, luce], "inizio": "le", "di": True, "finisce": "ripresa"}. finisce: "" = il pezzo e' tutto li', "altro" = non si capisce che cosa sia."""
    fuori, pezzetti = {"parole": [], "inizio": "", "di": False, "finisce": "", "testo": ""}, [*_PEZZETTI.finditer(pezzo)]
    da = a = -1
    for n, m in enumerate(pezzetti):
        p = liscio(m[0]).rstrip("'’")
        if fuori["parole"] and p in _PRONOMI and n + 1 < len(pezzetti) and _E_POI_FA.match(liscio(pezzetti[n + 1][0])):
            fuori["finisce"] = "ripresa"
            break
        if len(fuori["parole"]) == 1 and not fuori["inizio"] and p in _ARTICOLI:   # «prendi le fatture», «rinomina le foto»: la prima era un verbo
            fuori["parole"], fuori["inizio"], da = [], "le", -1
            continue
        if not fuori["parole"]:
            if p in _QUELLE and not fuori["inizio"]:
                fuori["inizio"] = "quelle" if p.startswith("quel") or p in ("those", "ceux", "celles") else ""
                continue
            if p in _DI and fuori["inizio"] != "le":   # «della montagna», «quelle del gas»; «dei» e' anche un articolo, e chi sa se conta lo decide voci()
                fuori["inizio"] = "quelle" if fuori["inizio"] == "quelle" else "di"
                continue
            if p in _ARTICOLI:
                fuori["inizio"] = fuori["inizio"] or "le"
                continue
            if p in _RIPRESA or p in _CHIUDE:   # «ho spostato…», «in ordine di data»: non comincia con una cosa
                fuori["finisce"] = "altro"
                break
        elif p in _DI:
            fuori["di"] = True
            continue
        if fuori["parole"] and (p in _RIPRESA or p in _CHIUDE):
            fuori["finisce"] = "chiude"
            break
        if p in _CHE or p in _PRONOMI or not p.isalpha() and m[0] not in "«»\"“”":
            fuori["finisce"] = "altro"
            break
        if not p.isalpha():
            continue
        if in_ordine._ORDINE.fullmatch(p) or _COL_PRONOME.fullmatch(p) or not in_ordine._parole(p):   # «insieme», «sempre», «mettili»: non e' una cosa
            if not fuori["parole"]:
                continue
            fuori["finisce"] = "chiude"
            break
        da, a = m.start() if da < 0 else da, m.end()
        fuori["parole"].append(p)
    fuori["testo"] = pezzo[da:a].strip("«»\"“”'’ ") if da >= 0 else ""
    return fuori


def _voce(parole: list[str]) -> dict:
    piene = [p for x in parole for p in in_ordine._parole(x)]
    return {"parole": [in_ordine._radice(p) for p in piene if not in_ordine._di_un_tipo(p)], "tipo": in_ordine._tipo(piene), "forse": []}


def voci(che: str) -> list[dict]:
    """[{"parole", "tipo", "forse"}] delle cose dette insieme, prima di «in Casa». forse: «i contratti e le fatture pagate», e magari anche i contratti devono essere pagati."""
    che = str(che or "")[-400:].replace("’", "'")
    if (m := in_ordine._PREAMBOLO.match(che)) and in_ordine._parole(che[m.end():]):   # «metti le bollette e le ricevute»
        che = che[m.end():]
    pezzi = _SEPARA.split(che)
    cose, unite = [_cosa(p) for p in pezzi[::2]], [bool(re.search(r"\w", s)) for s in pezzi[1::2]]   # unite: con una «e», e non con la virgola
    i = len(cose) - 1
    while i > 0 and not cose[i]["parole"]:   # «…, quindi quelli tutti insieme»
        i -= 1
    if i < 1 or not unite[i - 1] or cose[i]["finisce"] == "altro":
        return []
    insieme = [cose[i]]
    while i > 0 and cose[i - 1]["parole"] and not cose[i - 1]["finisce"]:
        i -= 1
        insieme.insert(0, cose[i])
    if len(insieme) < 2 or any(len(c["parole"]) > 4 for c in insieme):
        return []
    if not insieme[0]["inizio"] and i > 0 and cose[i - 1]["parole"]:   # «quelli vecchi, etichette o listini, in Vecchi»: spiega quello di prima
        return []
    prima, fuori = insieme[0], []
    testa = prima["parole"][:1] if prima["inizio"] not in ("quelle", "di") else []
    for n, c in enumerate(insieme):
        eredita = n and testa and (c["inizio"] in ("di", "quelle") or not c["inizio"] and (prima["di"] or len(c["parole"]) == 1 and len(prima["parole"]) > 1 and _PARTICIPIO.fullmatch(c["parole"][0])))   # «della luce e del gas», «appunti di storia e geografia», «pagate e scadute»
        fuori.append(_voce([*testa, *c["parole"]] if eredita else c["parole"]))
    ultime = insieme[-1]["parole"]
    if len(ultime) > 1 and insieme[-1]["inizio"] == "le" and _PARTICIPIO.fullmatch(ultime[-1]):
        for v, c in zip(fuori[:-1], insieme):
            v["forse"] = [in_ordine._radice(ultime[-1])] if len(c["parole"]) == 1 else []
    return fuori if all(v["parole"] or v["tipo"] for v in fuori) and any(v["parole"] for v in fuori) else []


# «…in Foto, però non quelle di Anna, e i PDF in Carte»: per Carte conta «i PDF», e si cercavano i PDF con scritto «Anna» (27/12/2026)
_ANCORA_DI_PRIMA = re.compile(r"(?i)\s{0,3},?\s{0,3}(?:(?:e|ed|ma|per[òo]|and|but|et|mais|pero|aber)\s{1,3})?(?:(?P<si>(?:(?:solo|soltanto|solamente|only)\s{1,3})?(?:se|if)|(?:solo|soltanto|solamente|only)\s{1,3}(?:quell[ei]|those|the ones)|non|not|purch[ée])|quell[ei]|those)\b(?P<x>[^,;:]{0,120}),"
                              r"(?:\s{1,3}(?:e|ed|ma|mentre|and|but|while|und|et|y))?\s{1,3}(?=(?:il|lo|la|i|gli|le|the|die|der|das|les|las|los|os|as)\s|l['’])")
_UNA_FRASE = re.compile(r"(?i)(?<!\w)(?:no|sono|è|vanno|va|restano|resta|are|stay|go|\w{2,}[aei]rl[aeio])(?!\w)")


def senza_la_coda(che: str) -> str:
    """«…in Foto in ordine di data e i pdf in Carte»: per Carte conta «i pdf», e «data» era una parola da cercare nei PDF."""
    from . import da_lasciare
    che = str(che or "")
    for _volta in range(4):   # «quelle sfocate buttale, i PDF»; non «quelle di Anna, le più belle»
        if not (d := _ANCORA_DI_PRIMA.match(che)) or not (d["si"] or _UNA_FRASE.search(d["x"]) or any(map(da_lasciare._CON_LE.fullmatch, liscio(d["x"]).split()))):
            break
        che = che[d.end():]
    if re.match(r"(?i)\s{0,3}(?:poi|invece|mentre|anche|per[òo])\s{1,3}(?:(?:il|lo|la|i|gli|le|the)\s|l['’])", che):   # «…poi le fatture, i contratti e le bollette in Casa»: tutte e tre
        return che
    m = re.match(r"\s{0,3}([^\W\d_]{1,12})\b[^,;:]{0,80}?(?:,|\s(?:e|ed|ma|mentre|and|but|while|und|et|y)\s)\s{0,3}(?=(?:il|lo|la|i|gli|le|l['’]|quell\w{1,2}|the|die|der|das|les|las|los|os|as)(?!\w))", str(che or ""), re.I)
    return che[m.end():] if m and (liscio(m[1]) in _CHIUDE or liscio(m[1]) in _CHE or liscio(m[1]) in in_ordine._DOPO_IL_NOME) else che


def solo_la_cosa(che: str) -> str:
    """«Inglese l'ho già dato, mettilo» -> «Inglese»: «dato» non e' una parola di quei file. "" = non c'e' niente da togliere."""
    pezzi = [c for c in map(_cosa, re.split(r",", str(che or "")[-400:].replace("’", "'"))) if c["parole"]]
    return pezzi[0]["testo"] if len(pezzi) == 1 and pezzi[0]["finisce"] == "ripresa" else ""


def quanto(voci_: list[dict], est: str, pezzi: list[str], intero: str) -> int:
    """3 = nel nome ci sono tutte le parole di una di queste cose, 2 = e' di quel tipo, 0 = no."""
    return max((3 if v["parole"] else 2 for v in voci_ if (not v["tipo"] or est.lower() in v["tipo"]) and all(in_ordine._ha(pezzi, intero, p) for p in v["parole"])), default=0)


def di_sicuro(voci_: list[dict], pezzi: list[str], intero: str) -> bool:
    """Con le parole intere: «conti» non e' «contratto»."""
    from . import passa_davanti
    return any(all(re.search(rf"(?<!\d){p}(?!\d)", intero) if p.isdigit() else passa_davanti._c_e(pezzi, intero, p) for p in (*v["parole"], *v["forse"])) for v in voci_)


# ---- «gli altri», «le altre», «il resto»

_ALTRI = re.compile(r"(?i)\b(?:gli altri|los otros|os outros|les autres|the others?|die ander[en]{1,2}|(?P<f>le altre|las otras|as outras))(?!\w)\s{0,3}(?:(?:due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\d{1,3}|two|three|four|five|six|deux|trois|zwei|drei|dos|tres|dois|três)(?!\w)\s{0,3})?(?P<x>[^,;:.!?\n]{0,80})")
_COSE = re.compile(r"(?i)(?:file|files|cose|documenti|roba|things|documents|stuff|cosas|coisas|choses|fichiers|dateien|sachen|dinge|archivos|arquivos|ficheiros)\b")
_SPARTIRE = re.compile(r"(?i)(?:^|[\s,])(?:divid|suddivid|separ|smist|ripart|sort|split|divide|group|trenn|aufteil|sépar|répart|clasific|repart)\w{0,6}\s")


def quali_altri(che: str) -> tuple[str, str]:
    """(«foto», "") di «le altre foto»; ("", "le altre") quando non dice che cosa: quelle di cui parlava prima; ("", "") = tutto quello che resta."""
    if not (m := _ALTRI.search(che)) or _COSE.match(m["x"]):
        return "", ""
    c = _cosa(m["x"])
    return (c["testo"], "") if c["parole"] else ("", "le altre" if m["f"] else "gli altri")


def gli_altri(regole: list[dict]) -> None:
    """Di «il resto in Varie» dice fin dove vale (regola["solo"]: None = di tutto), e se si vede da fuori (regola["si_vede"]). «Le bollette della luce in Luce, le altre in Varie» metteva subito in Varie anche il contratto dell'affitto,
    e la bolletta che nel nome la luce non ce l'ha; «dividi le foto in Mare e le altre in Varie» metteva tutte le foto in Mare (26/12/2026)."""
    cose: dict[int, dict] = {}   # con tante regole si rileggevano ogni volta tutte
    for i, r in enumerate(regole):
        if not r["resto"] and not r.get("altri"):
            continue
        teste, prima = [], [x for x in regole[:i] if not x["resto"]]
        for x in prima:
            c = cose[id(x)] = cose.get(id(x)) or _cosa(re.split(r"[;:!?\n]|\.(?=\s|$)", x["detto"])[-1])
            for v in [{"parole": [], "tipo": x["tipo"]}] if x["tipo"] else [{**v, "parole": v["parole"][:1]} for v in x.get("insieme") or ()] or ([_voce(c["parole"][:1])] if c["parole"] and c["inizio"] != "quelle" else []):
                teste += [v] if v not in teste else []
        r["solo"] = teste if r.get("quali") == "le altre" or r.get("quali") and len(teste) == 1 else None
        for x in prima:   # «dividi le foto in Mare e il resto in Varie»: non tutte le foto, solo quelle del mare
            if x["tipo"] and not x["parole"] and not x.get("nel_nome") and x["nome"] and not x["stringe"] and (r["solo"] and quanto(r["solo"], next(iter(x["tipo"])), [], "") or _SPARTIRE.search(x["detto"])):
                x["stringe"] = x["nome"]
        r["si_vede"] = all(x["resto"] or x.get("proprio") or x["tipo"] and not x["parole"] and not x["stringe"] for x in regole if x is not r)


# ---- una cartella per ognuna di queste

_CARTELLE = r"(?:sotto|sub|unter|sous-)?(?:cartell\w{1,6}|folders?|ordner|dossiers?|carpetas?|pastas?)"
_CIOE = r"(?:,?\s{1,3}(?:cio[èe]['’]?|ossia|ovvero|vale a dire|i\.\s?e\.|that is|namely|nämlich|d\.\s?h\.|c['’]est[- ][àa][- ]dire|es decir|o sea|ou seja|isto é)(?![\w])\s{0,3}[,:]?|\s{0,3}[:(])"
_ESEMPI = r"(?:,?\s{1,3}(?:tipo|come|ad esempio|per esempio|such as|like|for example)\s)"
_OGNI = r"(?:ogni|ciascun[oa]?|ognun[oa]|each|every|jede\w{0,2}|chaque|cada)"
_PER = r"(?:per|a|for|für|pro|pour|para|por|by)"
_UNA_PER = re.compile(
    rf"(?i)(?<!\w)(?:(?:{_CARTELLE}|una|one|eine[nr]?|une|uma|(?:divid|suddivid|separ|smist|raggrupp|sort|split|group)\w*\s[^.;:!?\n]{{1,60}}?)\s{{1,3}}(?:(?:divers|separat|nuov|apposit|propri)\w\s{{1,3}})?{_PER}\s{{1,3}}(?:{_OGNI}\s{{1,3}})?(?:singol\w\s{{1,3}})?(?P<x>[^\W\d_]{{3,16}})|{_PER}\s{{1,3}}{_OGNI}\s{{1,3}}(?P<y>[^\W\d_]{{3,16}})(?:,?\s{{1,3}}\w{{2,12}}){{0,3}}?\s{{1,3}}{_CARTELLE})"
    rf"(?P<che>[^.;:!?\n(]{{0,90}}?)(?:(?P<cioe>{_CIOE})|(?P<esempi>{_ESEMPI}))")
_TANTE = re.compile(rf"(?i)(?<!\w)(?P<quante>in|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|\d{{1,2}}|two|three|four|five|six|seven|eight|le|queste|delle|the|these)\s{{1,3}}{_CARTELLE}(?:\s{{1,3}}(?:nuove|divers\w|separat\w|chiamate|di nome|called|named))?(?P<apre>\s{{0,3}}[:(]|,|\s)")
# «Dividi le foto in Belle e Brutte», «smista i documenti in Fatture, Contratti e Varie»: sono piu' cartelle, non una che si chiama cosi'
_SPARTISCE = re.compile(r"(?i)(?<!\w)(?:divid\w*|suddivid\w*|separ\w*|smist\w*|ripart\w*|distribu\w*|raggrupp\w*|organizz\w*|(?:ri)?ordin(?:a|ami|al[aeio]|are)|sort|split|divide|group|organi[sz]e|aufteil\w*|teil\w*|sortier\w*|trenn\w*|répart\w*|sépar\w*|class\w*|tri\w{1,3}|clasific\w*|agrup\w*|reparte)(?!\w)"
                        r"(?P<che>(?:(?!\b(?:in|into|to|nelle|nella|dans|en|em)\s)[^.;:!?\n]){0,120}?)\s(?:in|into|tra|fra|dans|en|em)\s{1,3}(?:(?:le|due|tre|quattro|cinque|\d{1,2}|the)\s{1,3})?(?:cartelle\s{1,3})?(?=[«\"“]?(?-i:[A-ZÀ-Ý]))")
_UN_NOME = re.compile(in_ordine._NOME)
_IO = re.compile(r"(?i)\b(?:sposto|metto|divido|sistemo|ordino|smisto|organizzo|faccio) (?:io|poi|dopo|da sol[oa])\b|\bci penso io\b")
_CREA = re.compile(r"(?i)\b(?:fai|fammi|fare|farei|crea\w*|servon\w|servirebber\w|voglio|vorrei|prepar\w+|divid\w+|suddivid\w+|smist\w+|separ\w+|raggrupp\w+|organizz\w+|mett\w+|make|create|want|need|sort|split|divide)\b")
_STANNO_LI = re.compile(r"(?i)^\W{0,3}(?:ci (?:sono|stanno)|sono|stanno|c['’]erano|esistono|ce l['’]ho|le ho|already|exist|are\b|lasci\w+|non)")
# «Per ogni tipo: foto, video e canzoni» sono le cartelle. «Per ogni cliente: fatture, contratti e preventivi» e' quello che ci va dentro
_DI_TIPO = re.compile(r"(?i)(?:tip[oi]|gener[ei]|categori\w|argoment\w|specie|format[oi]|type|kind|sort|category)\Z")
_DOCUMENTI = re.compile(r"(?:file|document|cart[ea]\b|fot|immagin|video|audio|pdf|fattur|contratt|preventiv|ricevut|scontrin|bollett|boll[ae]\b|referti?|ricett|lastr|verbal|disegn|letter|certificat|attestat|appunt|slide|eserciz|compit|moduli?|not[ae]\b|tavol|invoice|photo|receipt|contract)")


def _elenco(testo: str) -> list[dict]:
    """«chimica, latino e storia dell'arte, coi suoi file dentro»: le tre voci. [] = non e' un elenco, o non si vede dove finisce."""
    pezzi, fuori, unita = _SEPARA.split(re.split(r"[.;:!?\n)]", testo[:300].replace("’", "'"))[0]), [], False
    for i in range(0, len(pezzi), 2):
        c = _cosa(pezzi[i])
        if not c["parole"] or c["inizio"] == "quelle" or c["finisce"] in ("altro", "ripresa") or len(c["parole"]) > 4:
            break
        fuori.append(c)
        unita = i > 0 and bool(re.search(r"\w", pezzi[i - 1]))
        if unita or c["finisce"]:   # dopo «e storia» l'elenco e' finito
            break
    return fuori if len(fuori) >= 2 and (unita or len(fuori) >= 3) else []


@functools.lru_cache(maxsize=32)
def spartite(testo: str) -> tuple[tuple[int, int, tuple], ...]:
    """((da dove, fino a dove, (i nomi delle cartelle), le cose da dividere), …) di «dividi le foto in Belle e Brutte», dal verbo all'ultimo nome."""
    fuori = []
    for m in [*_SPARTISCE.finditer(testo)][:20]:
        pezzi, nomi, qui, fine = _SEPARA.split(re.split(r"[;:!?\n]|\.(?=\s|$)", testo[m.end():m.end() + 300])[0]), [], m.end(), m.end()
        for i in range(0, len(pezzi), 2):
            q = re.match(r"\s{0,3}[«\"“]\s{0,3}([^«»\"“”\n]{1,60}?)\s{0,3}[»\"”]", pezzi[i])
            n = q or _UN_NOME.match(pezzi[i].lstrip())
            resto = pezzi[i][q.end():] if q else pezzi[i].lstrip()[n.end():] if n else ""
            if not n or re.match(r"\s{0,3}(?:in|nell\w{0,2}|into|to|dans|→|->)(?!\w)", resto):   # «…in Foto, PDF in Carte»: quella e' un'altra regola
                break
            nomi.append(" ".join((q[1] if q else n[0]).split()))
            fine = qui + len(pezzi[i]) - len(resto)
            if resto.strip():
                break
            qui += len(pezzi[i]) + (len(pezzi[i + 1]) if i + 1 < len(pezzi) else 0)
        if len(nomi) >= 2:
            fuori.append((m.start(), fine, tuple(nomi), m["che"]))
    return tuple(fuori)


def _nome(c: dict) -> str:
    t = " ".join(c["testo"].split())
    return t if any(x.isupper() for x in t) else t[:1].upper() + t[1:]


def _fine(testo: str, da: int, cose: list[dict]) -> int:
    ultima = testo.replace("’", "'").find(cose[-1]["testo"], da)
    return ultima + len(cose[-1]["testo"]) if ultima >= 0 else da


@functools.lru_cache(maxsize=32)
def _trova(testo: str) -> tuple[tuple[str, tuple], ...]:
    """((nome della cartella, (dove comincia l'elenco, dove finisce, la voce)), …)"""
    fuori: dict[str, tuple] = {}
    for m in [*_UNA_PER.finditer(testo)][:20]:
        cose = _elenco(testo[m.end():])
        tipi = bool(_DI_TIPO.match(m["x"] or m["y"] or ""))
        if not cose or not tipi and not re.search(r"\w", m["cioe"] or m["esempi"]) and any(_DOCUMENTI.match(p) for c in cose for p in c["parole"]):
            continue
        fuori.update({_nome(c): (m.start(), _fine(testo, m.end(), cose), c) for c in cose})
    for da, a, nomi, che in spartite(testo):
        soggetto = in_ordine._parole(che)
        tipo = in_ordine._tipo(soggetto) if soggetto and all(map(in_ordine._di_un_tipo, soggetto)) else set()   # «le foto in Mare e Montagna»: «mare.pdf» no
        fuori.update({n: (da, a, {"parole": [liscio(p) for p in re.findall(r"[^\W\d_]+", n)], "testo": n, "tipo": tipo, "forse": re.findall(r"\d+", n)}) for n in nomi})
    from . import in_quale_cartella
    for m in [*_TANTE.finditer(testo)][:20] if not _IO.search(testo) and not in_quale_cartella._solo_le_cartelle(testo) else ():
        dopo, prima = testo[m.end():], re.split(r"[.;!?\n]", testo[:m.start()])[-1]
        frase = prima + re.split(r"[.;!?\n]", testo[m.start():])[0]
        quali = m["quante"].lower() in ("le", "queste", "delle", "the", "these")
        cose = _elenco(dopo) if not in_ordine._TENERE.search(frase) and _CREA.search(frase) else []
        if not cose or m["apre"] != ":" and m["apre"].strip() not in (":", "(") and not all(c["testo"][:1].isupper() for c in cose) or quali and _STANNO_LI.match(testo[_fine(testo, m.end(), cose):]):   # «le cartelle Antipasti e Primi ci sono gia'»
            continue
        fuori.update({_nome(c): (m.start(), _fine(testo, m.end(), cose), c) for c in cose if _nome(c) not in fuori})
    return tuple(fuori.items())


def una_per_ognuna(chiesto) -> dict[str, list[dict]]:
    """{nome della cartella: le sue voci}."""
    fuori = {}
    for n, (_da, _a, c) in _trova(str(chiesto or "")[:6000]):
        v = _voce(c["parole"])
        v["tipo"], v["forse"] = v["tipo"] or c.get("tipo") or set(), c.get("forse") or []   # «Mare 2024»: con «mare» e basta, di che anno e'?
        if not in_ordine._NON_CARTELLE.match(n) and (v["parole"] or v["tipo"] and not c.get("tipo")):
            fuori[n] = [v]
    return fuori


def solo_queste(chiesto) -> str:
    """La frase con l'elenco delle cartelle, quando le ha dette tutte: «una per ogni materia, cioe' chimica e latino». "" = ce ne possono essere altre («tipo Verdolini e Orsini»), o non ha fatto un elenco."""
    testo = str(chiesto or "")[:6000]
    for m in [*_UNA_PER.finditer(testo)][:20]:
        if m["cioe"] and any(da == m.start() for _n, (da, _a, _c) in _trova(testo)):
            return re.split(r"[;!?\n]|\.(?=\s|$)", testo[m.start():])[0]
    return ""


def nomi(chiesto) -> list[str]:
    """Le cartelle dette tutte insieme: «una per ogni cliente: Verdolini e Orsini»."""
    return [n for n, _x in _trova(str(chiesto or "")[:6000])]


def senza_l_elenco(chiesto) -> str:
    """La richiesta senza le frasi dell'elenco: quelle dicono gia' dove vanno le cose."""
    testo = str(chiesto or "")[:6000]
    for da, fine in {(da, a) for _n, (da, a, _c) in _trova(testo)}:
        a = re.search(r"[;!?\n]|\.(?=\s|$)|$", testo[fine:]).start() + fine
        i = max((testo.rfind(x, 0, da) for x in ";!?\n."), default=-1) + 1
        testo = testo[:i] + " " * (a - i) + testo[a:]
    return testo
