"""«Di ogni capitolo lasciami solo l'ultima versione», e l'AI ha tenuto quella di novembre che si chiama «definitivo» (1/1/2027).

Nell'elenco c'era la data di tutti: «capitolo 2.docx» del 3 dicembre, «capitolo 2 definitivo.docx» del 20 novembre. Scegliere la data piu' alta di un gruppo non e' un ragionamento:
- gruppi():  i file della cartella messi insieme per quello che sono («capitolo 2», «cap. 2 definitivo», «secondo capitolo», «preventivo v3»), ognuno con la sua data;
- nota():    sotto all'elenco, di ogni gruppo qual e' l'ultimo salvato, e quali sono le versioni vecchie;
- fermo():   sta per spostare l'ultima, o per dare il nome buono a una vecchia: si ferma una volta, con i file giusti.
Solo se l'utente ha chiesto l'ultima, la piu' recente o quella salvata dopo. Due file con la stessa data, o un gruppo che non si capisce: quel gruppo non si dice. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_LA_CHIEDE = re.compile(r"\bl'?\s?ultim[ao]\b(?! (?:giorn|settiman|mes[ei]\b|ann[oi]\b|volta|pagin|rig|capitol|ora\b))|\b(?:la |quella |quello |il )?(?:versione |copia |file )?piu recent[ei]\b|\b(?:salvat|modificat)\w (?:per ultim\w|piu di recente|dopo)\b|\b(?:latest|most recent|newest|last)\b (?:version|one|copy|draft|file)|"
                        r"\bneueste\w?\b|\bderniere version\b|\bla mas reciente\b|\bultima version\b|\ba (?:versao )?mais recente\b")
_PIU_VERSIONI = re.compile(r"\b(?:version[ei]|copi[ae]|doppion[ei]|bozz[ae]|revision[ei]|stesure|drafts?|copies|fassung\w*|kopien|versiones|versoes|ogni|ognun[oa]|ciascun[oa]|di tutti|each|every|jede\w?|chaque|cada)\b")
_RIGA = re.compile(r"(?m)^- (?P<nome>[^\n/—]{1,160}\.(?P<est>[A-Za-z0-9]{1,5})) — [^\n]{1,30}?, (?P<g>\d\d)/(?P<m>\d\d)/(?P<a>\d{4}) (?P<o>\d\d):(?P<i>\d\d)$")
# parole che dicono solo quale versione e': tolte quelle, resta che cosa e'
_DI_VERSIONE = re.compile(r"\b(?:definitiv[oaie]|finale|final|finito|ultim[oaie]|nuov[oaie]|new|neu|vecchi[oaie]?|old|alt|copia|copy|kopie|copie|bozza|draft|entwurf|corrett[oaie]|corrected|rivist[oaie]|revisionat[oaie]|revised|aggiornat[oaie]|updated|modificat[oaie]|originale|original|buon[oaie]|giust[oaie]|"
                          r"ver(?:sione?|sion)?\s?\d{0,3}|v\s?\d{1,3}|rev\s?\d{0,3}|def|ok|bis|ter|da|di|del|della|by|con|le|la|il|lo|i|gli)\b")
_ORDINALI = {"primo": 1, "prima": 1, "secondo": 2, "seconda": 2, "terzo": 3, "terza": 3, "quarto": 4, "quarta": 4, "quinto": 5, "quinta": 5, "sesto": 6, "sesta": 6, "settimo": 7, "settima": 7, "ottavo": 8, "ottava": 8, "nono": 9, "nona": 9, "decimo": 10, "decima": 10,
             "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
_CORTE = {"cap": "capitolo", "capit": "capitolo", "chap": "chapter", "ch": "chapter", "prev": "preventivo", "fatt": "fattura", "lett": "lettera", "pag": "pagina", "lez": "lezione", "es": "esercizio", "all": "allegato"}


def vuole(chiesto) -> bool:
    """Ha chiesto di tenere, prendere o rinominare l'ultima versione di piu' cose?"""
    t = liscio(str(chiesto or "")[:6000])
    return bool(_LA_CHIEDE.search(t) and _PIU_VERSIONI.search(t))


def _che_cosa(nome: str) -> tuple[str, str]:
    """(che cosa e', l'estensione): «cap. 10 finale nuovo.docx» → ("capitolo 10", "docx"). "" = non si capisce."""
    base, est = nome.rsplit(".", 1)
    t = re.sub(r"\(\d{1,2}\)|\b\d{1,2}[-_.]\d{1,2}[-_.]\d{2,4}\b|\b\d{4}[-_.]\d\d[-_.]\d\d\b", " ", liscio(base))
    parole = re.findall(r"[^\W\d_]+|\d+", re.sub(r"\bcorrett\w da \w+\b|\brivist\w da \w+\b|\bcorrected by \w+\b", " ", t))
    parole = [str(_ORDINALI[p]) if p in _ORDINALI and len(parole) > 1 else _CORTE.get(p, p) for p in parole]
    t = " ".join(_DI_VERSIONE.sub(" ", " ".join(parole)).split())
    numeri, resto = [p.lstrip("0") or "0" for p in t.split() if p.isdigit()], [p for p in t.split() if not p.isdigit()]
    if len(numeri) > 1 or not resto or len(resto) > 6:
        return "", est.lower()
    return " ".join([*resto, *numeri]), est.lower()


def gruppi(elenco) -> dict[str, list[tuple[str, tuple]]]:
    """{che cosa: [(file, quando)]}, dal piu' recente. Solo i gruppi con almeno due versioni e un'ultima sola."""
    fuori: dict[str, list] = {}
    for m in _RIGA.finditer(str(elenco or "")[:200_000]):
        cosa, est = _che_cosa(m["nome"])
        if cosa:
            fuori.setdefault(f"{cosa}|{est}", []).append((m["nome"], tuple(int(m[k]) for k in ("a", "m", "g", "o", "i"))))
    for k, v in list(fuori.items()):
        v.sort(key=lambda x: x[1], reverse=True)
        if len(v) < 2 or v[0][1] == v[1][1]:
            del fuori[k]
    return {k.partition("|")[0]: v for k, v in fuori.items()}


def _quando(d: tuple) -> str:
    return f"{d[2]}/{d[1]}/{d[0]} {d[3]:02d}:{d[4]:02d}"


def nota(stato: dict, chiesto, elenco) -> str:
    """Da mettere sotto all'elenco della cartella. "" = non l'ha chiesto, o non ci sono piu' versioni della stessa cosa."""
    if not vuole(chiesto) or "file." not in str(elenco)[:400] or not (trovati := gruppi(elenco)):
        return ""
    stato["ultime_versioni"] = trovati
    righe = "\n".join(f"- {cosa}: l'ultimo salvato e' «{v[0][0]}» ({_quando(v[0][1])}); piu' vecch{'io' if len(v) == 2 else 'i'}: {', '.join(f'«{n}» ({_quando(d)})' for n, d in v[1:])}" for cosa, v in list(trovati.items())[:40])
    return f"\n(Dall'app, guardando le date, esatto: di ogni cosa qual e' l'ultima versione. Il nome non conta: «definitivo» puo' essere vecchio. Se un file manca da questo elenco, di quello ce n'e' uno solo.\n{righe})"


def _nomi(v) -> list[str]:
    return [re.split(r"[\\/]", str(x))[-1] for x in (v if isinstance(v, (list, tuple)) else [v] if isinstance(v, str) else [])]


# «mi lasci lì solo l'ultima», «le altre spostale»: le vecchie vanno via. Se no («metti l'ultima di ognuno in Consegna») va via quella nuova
_RESTA = re.compile(r"\b(?:lasc\w+|tien\w+|tener\w*|conserv\w+|rest\w+|keep\w*|leave|behalt\w*|garde\w*|deja\w*)\b[^.;\n]{0,40}\b(?:solo|soltanto|ultim\w|piu recent\w|only|latest|newest|neueste\w?|derniere|reciente)\b|"
                    r"\b(?:l[ea] altr[ei]|gli altri|quell[ei] vecchi[ei]?|l[ea] vecchi[ei]|i vecchi|il resto|the (?:others?|old ones|rest)|older)\b[^.;\n]{0,40}\b(?:spost|mett|butt|elimin|cancell|cestin|togli|archiv|via\b|in una cartella|move|delete|put|trash)")
_VECCHIE = re.compile(r"\b(?:vecchi\w*|old|archivi\w*|preced\w*|superat\w*|bozze|altre|scart\w*|versioni|backup|cestino)\b")


def fermo(stato: dict, nome: str, a: dict, chiesto="") -> str:
    """Sta per mettere via l'ultima versione, o per chiamare «Capitolo 2» una vecchia. "" = va bene. Una volta sola."""
    trovati = stato.get("ultime_versioni") or {}
    if nome != "pc_file_cambia" or not trovati or stato.get("ultima_detta") or a.get("azione") not in ("sposta", "copia", "rinomina", "elimina", "cestina", "butta"):
        return ""
    via_le_vecchie = a["azione"] not in ("sposta", "copia") or bool(_VECCHIE.search(liscio(re.split(r"[\\/]", str(a.get("in") or ""))[-1]))) or a["azione"] == "sposta" and bool(_RESTA.search(liscio(str(chiesto or "")[:6000])))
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
                if nuovo and _che_cosa(nuovo if "." in nuovo else nuovo + ".x")[0] == cosa and not re.search(r"(?i)vecchi|old|prec", nuovo):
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
    via, tenuti = set(), {}
    for s, a, e in stato.get("fatti_pc") or ():
        if s != "pc_file_cambia" or not re.match(r"\s{0,3}(?:PC\d{0,2}|[^:\n]{1,40}): (?:Spostat|Rinominat)", str(e)):
            continue
        for m in re.finditer(r"«([^«»\n]{1,160})»(?: → «([^«»\n]{1,160})»)?", str(e).split("NON riuscit")[0]):
            (tenuti.__setitem__(m[1].lower(), m[2]) if m[2] else via.add(m[1].lower()))
    male = [(cosa, v[0][0], next((n for n, _d in v[1:] if n.lower() not in via), "")) for cosa, v in trovati.items() if v[0][0].lower() in via and any(n.lower() not in via for n, _d in v[1:])]
    if not male:
        return ""
    stato["ultima_manca"] = True
    return ("Hai messo via la versione piu' nuova e ne hai tenuta una vecchia: " + "; ".join(f"di «{c}» l'ultimo salvato era «{u}», e adesso resta «{tenuti.get(n.lower()) or n}»" for c, u, n in male[:6])
            + ". Rimettili a posto adesso con pc_file_cambia (scambiali, e rinomina quello giusto), controlla la cartella, e poi rispondi dicendo di ognuno quale hai tenuto e di che giorno e'.")
