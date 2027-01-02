"""«Di ogni capitolo lasciami solo l'ultima versione», e l'AI ha tenuto quella di novembre che si chiama «definitivo» (1/1/2027).

Nell'elenco c'era la data di tutti: «capitolo 2.docx» del 3 dicembre, «capitolo 2 definitivo.docx» del 20 novembre. Scegliere la data piu' alta di un gruppo non e' un ragionamento:
- gruppi():  i file della cartella messi insieme per quello che sono («capitolo 2», «cap. 2 definitivo», «secondo capitolo», «preventivo v3»), ognuno con la sua data;
- nota():    sotto all'elenco, di ogni gruppo qual e' l'ultimo salvato, e quali sono le versioni vecchie;
- fermo():   sta per spostare l'ultima, o per dare il nome buono a una vecchia: si ferma una volta, con i file giusti.
Solo se l'utente ha chiesto l'ultima, la piu' recente o quella salvata dopo. Due file con la stessa data, o un gruppo che non si capisce: quel gruppo non si dice. Due verbali con due date nel nome, «lettera nuova casa» e «lettera vecchia casa», «fattura 3» e
«fattura 3 bis» sono cose diverse: metterle insieme vuol dire farne sparire una. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_LA_CHIEDE = re.compile(r"\bl'?\s?ultim[ao]\b(?! (?:giorn|settiman|mes[ei]\b|ann[oi]\b|volta|pagin|rig|capitol|ora\b|parol|fras|numer|nome|colonn|fogli[oa]\b|post[oa]\b|a (?:destra|sinistra)|bollett|versione di (?:word|excel|windows|office|chrome|jack|android)))|\b(?:tien\w+|lasc\w+|conserv\w+)\s(?:solo |soltanto )?(?:le|gli) ultim[ei]\b(?! (?:due|tre|quattro|cinque|\d))|\b(?:la |quella |quello |il )?(?:versione |copia |file )?piu (?:recent[ei]|nuov[oaei]|aggiornat[oaei])\b|\b(?:salvat|modificat)\w (?:per ultim\w|piu di recente|dopo)\b|\b(?:latest|most recent|newest|last)\b (?:version|one|copy|draft|file)|"
                        r"\bneueste\w?\b|\bderniere version\b|\bla mas reciente\b|\bultima version\b|\ba (?:versao )?mais recente\b")
_PIU_VERSIONI = re.compile(r"\b(?:version[ei]|copi[ae]|doppion[ei]|bozz[ae]|revision[ei]|stesure|drafts?|copies|fassung\w*|kopien|versiones|versoes|ogni|ognun[oa]|ciascun[oa]|di tutti|(?:fra|tra) (?:quest[ei]|quell[ei]|tutt[ei]|i|le|gli)|qual[ei]? (?:di|dei|delle|fra|tra)|quell[oa] piu|each|every|jede\w?|chaque|cada)\b")
# vuole quella di prima, o quella che dice il nome: «la versione piu' vecchia, non l'ultima»
_NON_LA_VUOLE = re.compile(r"\bnon (?:l'?\s?ultim|la piu (?:recent|nuov)|quella (?:piu |salvata ))|(?<!butta )(?<!elimina )(?<!cancella )(?<!cestina )(?<!sposta )(?<!togli )\b(?:la|il|quella|quello)(?: (?:versione|copia|file))? piu vecchi[ao]\b|\b(?:tien\w+|lasc\w+|conserv\w+|keep)\s(?:solo |soltanto |only )?(?:la |il |the )?(?:prima version|(?:version\w* )?original|first version|oldest)|\bversion[ei] (?:che si chiam\w+ |chiamat\w )?definitiv\w+\b(?=[^.;]{0,40}\banche se)")
_RIGA = re.compile(r"(?m)^- (?P<nome>[^\n/—]{1,160}\.(?P<est>[A-Za-z0-9]{1,5})) — [^\n]{1,30}?, (?P<g>\d\d)/(?P<m>\d\d)/(?P<a>\d{4}) (?P<o>\d\d):(?P<i>\d\d)$")
# parole che dicono solo quale versione e': tolte quelle, resta che cosa e'
_DI_VERSIONE = (r"(?:definitiv[oaie]|finale|final|finito|ultim[oaie]|nuov[oaie]|new|neu|vecchi[oaie]?|old|alt|copia|copy|kopie|copie|bozza|draft|entwurf|corrett[oaie]|corrected|rivist[oaie]|revisionat[oaie]|revised|aggiornat[oaie]|updated|modificat[oaie]|originale|original|buon[oaie]|giust[oaie]|"
                r"vers(?:ione?|ion)?(?:\s?\d{1,3})?|(?:v|ver)\s?\d{1,3}|rev(?:isione)?(?:\s?\d{1,3})?|def|ok)")
# contano in fondo al nome («contratto nuovo»); in mezzo o all'inizio dicono che cosa e' («lettera nuova casa»), tranne «copia di…» e «bozza del…»
_IN_FONDO, _IN_CIMA = re.compile(rf"\s{_DI_VERSIONE}$"), re.compile(r"^(?:copia|copy|bozza|draft|versione (?:definitiva|finale|nuova|vecchia)|v\s?\d{1,3}|(?:definitiv[oa]|ultim[oa]))\s(?:(?:di|del|della|dell|of)\s)?(?=\w)")
_ORDINALI = {"primo": 1, "prima": 1, "secondo": 2, "seconda": 2, "terzo": 3, "terza": 3, "quarto": 4, "quarta": 4, "quinto": 5, "quinta": 5, "sesto": 6, "sesta": 6, "settimo": 7, "settima": 7, "ottavo": 8, "ottava": 8, "nono": 9, "nona": 9, "decimo": 10, "decima": 10,
             "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
_CORTE = {"cap": "capitolo", "capit": "capitolo", "chap": "chapter", "ch": "chapter", "prev": "preventivo", "fatt": "fattura", "lett": "lettera", "pag": "pagina", "lez": "lezione", "es": "esercizio", "all": "allegato"}


def vuole(chiesto) -> bool:
    """Ha chiesto di tenere, prendere o rinominare l'ultima versione di piu' cose?"""
    t = liscio(str(chiesto or "")[:6000])
    return bool(_LA_CHIEDE.search(t) and _PIU_VERSIONI.search(t) and not _NON_LA_VUOLE.search(t))


def _che_cosa(nome: str) -> tuple[str, str]:
    """(che cosa e', l'estensione): «cap. 10 finale nuovo.docx» → ("capitolo 10", "docx"). "" = non si capisce."""
    base, est = nome.rsplit(".", 1)
    t = re.sub(r"\(\d{1,2}\)", " ", liscio(base))
    parole = re.findall(r"[^\W\d_]+|\d+", re.sub(r"\bcorrett\w da \w+\b|\brivist\w da \w+\b|\bcorrected by \w+\b", " ", t))
    parole = [str(_ORDINALI[p]) if p in _ORDINALI and len(parole) > 1 else _CORTE.get(p, p) for p in parole]
    t = _IN_CIMA.sub("", " ".join(parole))
    while (corto := _IN_FONDO.sub("", t)) != t:
        t = corto
    if re.fullmatch(_DI_VERSIONE, t):   # «definitivo.docx»: di che cosa, non si sa
        return "", est.lower()
    numeri, resto = [p.lstrip("0") or "0" for p in t.split() if p.isdigit()], [p for p in t.split() if not p.isdigit()]
    if len(numeri) > 1 or not resto or len(resto) > 6:
        return "", est.lower()
    return " ".join([*resto, *numeri]), est.lower()


def gruppi(elenco) -> dict[str, list[tuple[str, tuple]]]:
    """{che cosa: [(file, quando)]}, dal piu' recente. Solo i gruppi con almeno due versioni e un'ultima sola."""
    fuori: dict[str, list] = {}
    for m in _RIGA.finditer(str(elenco or "")[:200_000]):
        cosa, est = _che_cosa(m["nome"])
        if cosa and len(cosa) < 120:
            fuori.setdefault(f"{cosa}|{est}", []).append((m["nome"], tuple(int(m[k]) for k in ("a", "m", "g", "o", "i"))))
    for k, v in list(fuori.items()):
        v.sort(key=lambda x: x[1], reverse=True)
        if len(v) < 2 or v[0][1] == v[1][1] or all(re.search(r"\(\d{1,2}\)\.\w+$", n) for n, _d in v):   # «Foto (1)», «Foto (2)» senza una «Foto»: sono numerate, non sono copie
            del fuori[k]
    cose = [k.partition("|")[0] for k in fuori]
    return {cosa if cose.count(cosa) == 1 else f"{cosa} ({k.partition('|')[2]})": v for cosa, (k, v) in zip(cose, fuori.items())}   # lo stesso capitolo in Word e in PDF: due gruppi


def _spostati(stato: dict) -> tuple[dict[str, str], dict[str, str]]:
    """(dove e' finito ogni file spostato: l'ultima volta conta, i nomi nuovi), da quello che ha detto il PC."""
    dove, nuovi = {}, {}
    for s, _a, e in stato.get("fatti_pc") or ():
        if s != "pc_file_cambia" or not (m := re.match(r"\s{0,3}(?:PC\d{0,2}|[^:\n]{1,40}): (?:Spostat\w in |Rinominat\w in |(Nel cestino))([^:\n]{0,300})", str(e))):
            continue
        for f in re.finditer(r"«([^«»\n]{1,160})»(?: → «([^«»\n]{1,160})»)?", str(e).split("NON riuscit")[0]):
            if f[2]:
                nuovi[f[1].lower()] = f[2]
            else:
                dove[f[1].lower()] = "cestino" if m[1] else m[2].strip().lower()
    return dove, nuovi


def _quando(d: tuple) -> str:
    return f"{d[2]}/{d[1]}/{d[0]} {d[3]:02d}:{d[4]:02d}"


def nota(stato: dict, chiesto, elenco) -> str:
    """Da mettere sotto all'elenco della cartella. "" = non l'ha chiesto, o non ci sono piu' versioni della stessa cosa."""
    if not vuole(chiesto) or "file." not in str(elenco)[:400] or "\n… altri " in str(elenco) or not (trovati := gruppi(elenco)):   # un elenco tagliato: il piu' nuovo puo' essere fra quelli che non si vedono
        return ""
    via, _nuovi = _spostati(stato)
    trovati = {c: v for c, v in trovati.items() if not all(n.lower() in via for n, _d in v)}   # la cartella Vecchie appena riempita: li' dentro un'ultima versione non c'e'
    if not trovati:
        return ""
    stato["ultime_versioni"], stato["ultime_dove"] = {**(stato.get("ultime_versioni") or {}), **trovati}, (re.match(r"[^:\n]{1,60}: ([^:\n(]{1,300}) \(", str(elenco)) or ("", ""))[1].strip().lower()
    righe = "\n".join(f"- {cosa}: l'ultimo salvato e' «{v[0][0]}» ({_quando(v[0][1])}); piu' vecch{'io' if len(v) == 2 else 'i'}: {', '.join(f'«{n}» ({_quando(d)})' for n, d in v[1:])}" for cosa, v in list(trovati.items())[:40])
    return f"\n(Dall'app, guardando le date, esatto: di ogni cosa qual e' l'ultima versione. Il nome non conta: «definitivo» puo' essere vecchio. Un file che qui manca, o e' uno solo, o dal nome non si capisce se e' un'altra versione: quello guardalo tu.\n{righe})"


def _nomi(v) -> list[str]:
    return [re.split(r"[\\/]", str(x))[-1] for x in (v if isinstance(v, (list, tuple)) else [v] if isinstance(v, str) else [])]


# «mi lasci lì solo l'ultima», «le altre spostale»: le vecchie vanno via. Se no («metti l'ultima di ognuno in Consegna») va via quella nuova
_RESTA = re.compile(r"\b(?:lasc\w+|tien\w+|tener\w*|conserv\w+|rest\w+|keep\w*|leave|behalt\w*|garde\w*|deja\w*)\b[^.;\n]{0,40}\b(?:solo|soltanto|ultim\w|piu recent\w|only|latest|newest|neueste\w?|derniere|reciente)\b|"
                    r"\b(?:l[ea] altr[ei]|gli altri|quell[ei] vecchi[ei]?|l[ea] vecchi[ei]|i vecchi|il resto|the (?:others?|old ones|rest)|older)\b[^.;\n]{0,40}\b(?:spost|mett|butt|elimin|cancell|cestin|togli|archiv|via\b|in una cartella|move|delete|put|trash)")
_TIENE = re.compile(r"\b(?:tranne|meno|eccetto|escluso|esclusa|a parte|non|lasc\w+|tien\w+|tener\w*|conserv\w+|rest\w+|solo|soltanto|except|keep|leave|only|but)\b[^.;\n]{0,30}$")
_NOVE = re.compile(r"\b(?:ultim[aoei]|piu (?:recent[ei]|nuov[oaei])|latest|newest|most recent)\b|\b(?:altr[ei]|vecchi[ae]?|resto|others|old ones|older|rest)\b")
_VECCHIE = re.compile(r"\b(?:vecchi\w*|old|archivi\w*|preced\w*|superat\w*|bozze|altre|scart\w*|versioni|backup|cestino)\b")


def _che_ci_va(piano: str, cartella: str) -> str:
    """In quella cartella, per l'utente, ci vanno «ultime» o «vecchie»? «L'ultima di ognuno in Consegna e le altre in Archivio». "" = non l'ha detto."""
    if not 3 <= len(cartella) <= 80 or not (m := re.search(rf"\b(?:in|nella|nel|dentro|to|into)\s(?:\w{{1,12}}\s){{0,3}}?«?{re.escape(cartella)}\b", piano)):
        return ""
    prima = re.split(r"[.;\n]", piano[:m.start()])[-1]
    if not (dette := list(_NOVE.finditer(prima))):
        return ""
    if not re.match(r"ultim|piu|lat|new|most", dette[-1][0]):
        return "vecchie"
    return "vecchie" if re.search(r"\b(?:tranne|meno|eccetto|esclus[oa]|a parte|except|but)\b[^.;\n]{0,30}$", prima[:dette[-1].start()]) else "" if _TIENE.search(prima[:dette[-1].start()]) else "ultime"


def fermo(stato: dict, nome: str, a: dict, chiesto="") -> str:
    """Sta per mettere via l'ultima versione, o per chiamare «Capitolo 2» una vecchia. "" = va bene. Una volta sola."""
    trovati = stato.get("ultime_versioni") or {}
    if nome != "pc_file_cambia" or not trovati or stato.get("ultima_detta") or a.get("azione") not in ("sposta", "copia", "rinomina", "elimina", "cestina", "butta"):
        return ""
    nuovi = _spostati(stato)[1]
    passati = {*nuovi, *(n.lower() for n in nuovi.values())}
    trovati = {c: v for c, v in trovati.items() if not any(n.lower() in passati for n, _d in v)}   # gia' rinominati: «Capitolo 2.docx» adesso puo' essere quello buono
    va_li = _che_ci_va(liscio(str(chiesto or "")[:6000]), liscio(re.split(r"[\\/]", str(a.get("in") or ""))[-1]).strip()) if a["azione"] in ("sposta", "copia") else ""
    via_le_vecchie = va_li == "vecchie" if va_li else a["azione"] not in ("sposta", "copia") or bool(_VECCHIE.search(liscio(re.split(r"[\\/]", str(a.get("in") or ""))[-1]))) or a["azione"] == "sposta" and bool(_RESTA.search(liscio(str(chiesto or "")[:6000])))
    file, male = [f.lower() for f in _nomi(a.get("file"))], []
    if any(re.search(r"[*?]", f) for f in file):
        return ""
    for cosa, v in trovati.items():
        ultimo, vecchi = v[0][0], [n for n, _d in v[1:]]
        if a["azione"] == "rinomina":
            presi = [n for n in vecchi if n.lower() in file]
            if presi and ultimo.lower() not in file and len(presi) < len(v):
                nuovi = _nomi(a.get("nomi"))
                nuovo = nuovi[file.index(presi[0].lower())] if len(nuovi) == len(file) else ""
                if nuovo and _che_cosa(nuovo if "." in nuovo else nuovo + ".x")[0] == _che_cosa(ultimo)[0] and not re.search(r"(?i)vecchi|old|prec|bozz|draft|copia|copy|archiv|superat|scart|backup|\b(?:v|ver|vers|versione|rev)[ _.-]?\d|\d{4}", nuovo):
                    male.append((cosa, ultimo, presi[0]))
        elif not via_le_vecchie:
            if (presi := [n for n in vecchi if n.lower() in file]) and ultimo.lower() not in file:
                male.append((cosa, ultimo, presi[0]))
        elif ultimo.lower() in file and not all(n.lower() in file for n in vecchi) or ultimo.lower() in file and a["azione"] != "sposta":
            resta = next((n for n in vecchi if n.lower() not in file), vecchi[0])
            male.append((cosa, ultimo, resta))
    if not male:
        return ""
    stato["ultima_detta"] = True
    quali = "; ".join(f"di «{cosa}» l'ultimo salvato e' «{u}» ({_quando(trovati[cosa][0][1])}), non «{n}»" for cosa, u, n in male[:6])
    return (f"NON FATTO: cosi' si terrebbe buona una versione vecchia. Guardando le date, {quali}. Rifai la chiamata coi file giusti: quello buono e' l'ultimo salvato di ognuno. Se qualcosa l'avevi gia' spostato per sbaglio, rimettilo a posto. "
            "Se invece l'utente ha detto proprio cosi', ripeti questa stessa chiamata.")


def manca(stato: dict, chiesto) -> str:
    """Alla fine: e' rimasta in giro, o ha preso il nome buono, una versione vecchia mentre l'ultima e' stata messa via."""
    trovati = stato.get("ultime_versioni") or {}
    if not trovati or stato.get("ultima_manca") or not _RESTA.search(liscio(str(chiesto or "")[:6000])):
        return ""
    dove, tenuti = _spostati(stato)
    piano = liscio(str(chiesto or "")[:6000])
    via = {n for n, d in dove.items() if d != (stato.get("ultime_dove") or "") and _che_ci_va(piano, liscio(re.split(r"[\\/]", d)[-1]).strip()) != "ultime"}   # rimesso dov'era, o messo in Consegna come voleva lui: non e' via
    male = [(cosa, v[0][0], next((n for n, _d in v[1:] if n.lower() not in via), "")) for cosa, v in trovati.items() if v[0][0].lower() in via and any(n.lower() not in via for n, _d in v[1:])]
    if not male:
        return ""
    stato["ultima_manca"] = True
    return ("Hai messo via la versione piu' nuova e ne hai tenuta una vecchia: " + "; ".join(f"di «{c}» l'ultimo salvato era «{u}», e adesso resta «{tenuti.get(n.lower()) or n}»" for c, u, n in male[:6])
            + ". Rimettili a posto adesso con pc_file_cambia (scambiali, e rinomina quello giusto), controlla la cartella, e poi rispondi dicendo di ognuno quale hai tenuto e di che giorno e'.")
