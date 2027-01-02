"""Un programma Python appena cambiato deve poter ancora partire (31/12/2026).

Provando Jack con un'AI vera: «aggiungi al programma del noleggio la parte del rientro». La funzione nuova era giusta, ma nel pezzo sostituito c'era anche «stima», che il programma usa ancora: da quel momento non partiva
piu' niente, e la risposta diceva «puoi provarlo». Se un nome non c'e' piu', o la riga non si legge, lo sa il codice.
- dopo():   appena cambiato il file: la funzione sparita la rimette l'app, e quello che resta rotto lo dice;
- manca():  prima di chiudere, un programma che non parte.
Si guarda solo quello che e' sicuro: un nome che nel file non compare da nessuna parte. Con «import *» o exec non si dice niente."""
from __future__ import annotations

import ast
import builtins
import re

from . import pagina_intera, primo_che_trova

ROTTI = "programmi_rotti"
SPINTE = 2
MASSIMO = 200_000
_SOLITI = frozenset(dir(builtins)) | {"__file__", "__name__", "__doc__", "__builtins__", "__package__", "__spec__", "__loader__", "__path__", "__annotations__", "WindowsError", "reveal_type", "__class__"}
_A_SORPRESA = frozenset(("exec", "eval", "globals", "__import__"))
_DI_CLASSE = frozenset(("__qualname__", "__module__"))
_NUMERATA = re.compile(r" {0,5}\d{1,7}\| ?(.*)")


def e_python(percorso) -> bool:
    return str(percorso or "").lower().endswith((".py", ".pyw"))


def senza_numeri(letto) -> str | None:
    """Il file com'e', da come lo legge «leggi_file» (testata e righe coi numeri). None = non c'e' tutto."""
    testata, _, corpo = str(letto or "").partition("\n")
    if "fanno parte del file" not in testata or ", righe " in testata or "… (troppo lungo" in corpo[-200:] or len(corpo) > MASSIMO:
        return None
    righe = [_NUMERATA.fullmatch(r) for r in corpo.split("\n")]
    return "\n".join(m[1] for m in righe) if all(righe) else None


def _albero(testo: str):
    """(l'albero, None) o (None, (riga, perche'))."""
    try:
        testo = testo.removeprefix("\ufeff")
        albero = ast.parse(testo)
        compile(testo, "programma", "exec", dont_inherit=True)   # «from __future__» a meta' file, «return» fuori da una funzione: li vede solo lui
        return albero, None
    except SyntaxError as exc:
        return None, (int(exc.lineno or 0), str(exc.msg or "")[:120])
    except (ValueError, RecursionError, MemoryError):
        return None, None


_PRENDE_TUTTO = frozenset(("Exception", "BaseException", "NameError"))
_PER_VERSIONE = re.compile(r"version|TYPE_CHECKING|hasattr|platform|PY[23]\b|six")


def _non_si_ferma(n, dentro: bool = False, futuro: bool = False) -> tuple:
    """I pezzi di quel nodo dove un nome che non c'e' non ferma il programma: un «try» che prende tutto, un «if» sulla versione di Python, le annotazioni rimandate (futuro) e quelle dentro a una funzione."""
    if isinstance(n, ast.Try) and any(h.type is None or any(isinstance(x, ast.Name) and x.id in _PRENDE_TUTTO for x in ast.walk(h.type)) for h in n.handlers):
        return ("body",)
    if isinstance(n, ast.If) and _PER_VERSIONE.search(ast.dump(n.test)[:2000]):
        return ("body", "orelse")
    if isinstance(n, (ast.With, ast.AsyncWith)) and any("suppress" in (x := ast.dump(i.context_expr)[:600]) and any(f"'{e}'" in x for e in _PRENDE_TUTTO) for i in n.items):   # with suppress(NameError)
        return ("body",)
    return ("annotation", "returns") if futuro or dentro and isinstance(n, ast.AnnAssign) else ()


def _rimandate(albero) -> bool:
    return any(isinstance(n, ast.ImportFrom) and n.module == "__future__" and any(a.name == "annotations" for a in n.names) for n in albero.body)


def _nodi(albero, anche_dove_non_conta: bool):
    da_fare, futuro = [(albero, False)], _rimandate(albero)
    while da_fare:
        n, dentro = da_fare.pop()
        yield n
        salta = () if anche_dove_non_conta else _non_si_ferma(n, dentro, futuro)
        dentro = dentro or isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        for campo, v in ast.iter_fields(n):
            if campo not in salta:
                da_fare += [(x, dentro) for x in (v if isinstance(v, list) else [v]) if isinstance(x, ast.AST)]


def _scritti(nodi) -> set[str]:
    """I nomi che quei nodi mettono al mondo."""
    ci_sono = set()
    for n in nodi:
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            ci_sono.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) or type(n).__name__ in ("TypeVar", "ParamSpec", "TypeVarTuple"):
            ci_sono.add(n.name)
        elif isinstance(n, ast.arg):
            ci_sono.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            ci_sono |= {(a.asname or a.name).split(".")[0] for a in n.names}
            if any(a.name == "gettext" for a in n.names):
                ci_sono |= {"_", "ngettext"}
        elif isinstance(n, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and n.name:
            ci_sono.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            ci_sono |= set(n.names)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            ci_sono.add(n.rest)
    return ci_sono


_FUNZIONI = (ast.FunctionDef, ast.AsyncFunctionDef)
_ELENCHI = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def _di_qui(corpo: list) -> list:
    """I nodi di quel posto, senza entrare nelle funzioni e nelle classi scritte li' dentro."""
    da_fare, fuori = list(corpo), []
    while da_fare:
        n = da_fare.pop()
        fuori.append(n)
        if isinstance(n, _FUNZIONI):
            da_fare += [*n.decorator_list, *n.args.defaults, *(d for d in n.args.kw_defaults if d)]
        elif isinstance(n, ast.ClassDef):
            da_fare += [*n.decorator_list, *n.bases]
        elif not isinstance(n, ast.Lambda):
            da_fare += ast.iter_child_nodes(n)
    return fuori


def _argomenti(a: ast.arguments) -> set[str]:
    return {x.arg for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg) if x}


# I nomi che ci mette il programma che li fa girare: Home Assistant, PlatformIO, i quaderni di Databricks, Snakemake.
_OSPITI = (frozenset(("hass", "data", "logger", "output")), frozenset(("Import", "Export", "env", "projenv", "Return", "SConscript")), frozenset(("dbutils", "spark", "display", "sc")), frozenset(("snakemake",)))
_DEGLI_OSPITI = ("hass", "Import", "dbutils", "snakemake")


def sconosciuti(testo: str) -> dict[str, int]:
    """{nome: riga} usati in un posto dove nessuno li ha scritti: quando arriva li' il programma si ferma. Un «totale» dentro a una funzione non vale per le altre."""
    albero, _ = _albero(testo)
    if albero is None:
        return {}
    tutti, futuro = list(ast.walk(albero)), _rimandate(albero)
    if any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) or isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in _A_SORPRESA for n in tutti):
        return {}
    if any(isinstance(n, ast.Attribute) and n.attr == "modules" for n in tutti) and any(isinstance(n, ast.Name) and n.id == "setattr" or isinstance(n, ast.Attribute) and n.attr == "__dict__" for n in tutti):
        return {}
    modulo = set(_SOLITI) | _scritti(_di_qui(albero.body)) | {x for n in tutti if isinstance(n, ast.Global) for x in n.names}
    mancano: dict[str, int] = {}
    da_fare = [(n, (modulo,), False) for n in albero.body]   # (il pezzo, i nomi che da li' si vedono, dentro a una funzione). Quelli di una classe si vedono solo nella classe: stanno in un frozenset
    while da_fare:
        n, mondo, dentro = da_fare.pop()
        if isinstance(n, ast.Name):
            if isinstance(n.ctx, ast.Load) and not any(n.id in m for m in mondo):
                mancano[n.id] = min(n.lineno, mancano.get(n.id, n.lineno))
            continue
        salta, tipi = _non_si_ferma(n, dentro, futuro), {t.name for t in getattr(n, "type_params", ()) or ()}
        fuori = (*mondo, tipi) if tipi else mondo
        if isinstance(n, _FUNZIONI) or isinstance(n, ast.Lambda):
            corpo = n.body if isinstance(n.body, list) else [n.body]
            suoi, chiede = _di_qui(corpo), n.args
            da_fuori = {x for y in suoi if isinstance(y, ast.Global) for x in y.names}
            sotto = (*(m for m in fuori if not isinstance(m, frozenset)), (_scritti(suoi) | _argomenti(chiede)) - da_fuori)
            da_fare += [(x, sotto, True) for x in corpo]
            da_fare += [(x, fuori, dentro) for x in (*getattr(n, "decorator_list", ()), *chiede.defaults, *(d for d in chiede.kw_defaults if d))]
            if not futuro and not isinstance(n, ast.Lambda):
                da_fare += [(x, fuori, dentro) for x in (n.returns, *(a.annotation for a in (*chiede.posonlyargs, *chiede.args, *chiede.kwonlyargs, chiede.vararg, chiede.kwarg) if a)) if x]
        elif isinstance(n, ast.ClassDef):
            da_fare += [(x, fuori, dentro) for x in (*n.decorator_list, *n.bases, *(k.value for k in n.keywords))]
            da_fare += [(x, (*fuori, frozenset(_scritti(_di_qui(n.body)) | _DI_CLASSE)), dentro) for x in n.body]
        elif isinstance(n, _ELENCHI):
            sotto = (*fuori, _scritti(y for g in n.generators for y in ast.walk(g.target)))
            da_fare += [(x, sotto, dentro) for x in ast.iter_child_nodes(n)]
        else:
            for campo, v in ast.iter_fields(n):
                if campo not in salta:
                    da_fare += [(x, fuori, dentro) for x in (v if isinstance(v, list) else [v]) if isinstance(x, ast.AST)]
    for gruppo, segno in zip(_OSPITI, _DEGLI_OSPITI):
        if segno in mancano:
            mancano = {n: r for n, r in mancano.items() if n not in gruppo}
    return dict(sorted(mancano.items(), key=lambda x: x[1]))


def _troppo_presto(testo: str) -> bool:
    """Un nome usato, fuori dalle funzioni, prima della riga che lo scrive."""
    albero, _ = _albero(testo)
    if albero is None:
        return True
    tutti, gia, futuro = _scritti(_nodi(albero, True)), set(), _rimandate(albero)
    for frase in albero.body:
        da_fare, subito = [frase], []
        while da_fare:
            n = da_fare.pop()
            subito.append(n)
            for campo, v in ast.iter_fields(n):
                if not (campo in _non_si_ferma(n, False, futuro) or campo == "body" and isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))):
                    da_fare += [x for x in (v if isinstance(v, list) else [v]) if isinstance(x, ast.AST)]
        gia |= _scritti(subito)
        if any(isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in tutti and n.id not in gia and n.id not in _SOLITI for n in subito):
            return True
    return False


def _riempie(n, nome: str) -> bool:
    """PREZZI["sci"] = 22, PREZZI.update(…), PREZZI += […]: a quel valore manca un pezzo, se torna solo la prima riga."""
    suo = lambda x: isinstance(x, (ast.Subscript, ast.Attribute)) and (suo(x.value) or isinstance(x.value, ast.Name) and x.value.id == nome)  # noqa: E731
    for y in ast.walk(n):
        if isinstance(y, (ast.Subscript, ast.Attribute)) and not isinstance(y.ctx, ast.Load) and suo(y) or isinstance(y, ast.Call) and isinstance(y.func, ast.Attribute) and suo(y.func) or isinstance(y, ast.AugAssign) and isinstance(y.target, ast.Name) and y.target.id == nome:
            return True
    return False


def _intero(pezzo: str):
    """(l'albero, le righe) della parte di quel pezzo che si legge: di solito tutta; senza la funzione tagliata in cima o in fondo, se no."""
    righe = pezzo.replace("\r\n", "\n").split("\n")
    inizi = [i for i, r in enumerate(righe) if r and not r[0].isspace() and r[0] not in ")]}#"]
    for da in inizi[:6]:
        if da and righe[da - 1].strip() and not righe[da - 1].lstrip().startswith("#"):   # attaccata a una riga che non si legge: puo' essere la fine del suo decoratore
            continue
        for fine in [len(righe), *[i for i in reversed(inizi) if i > da][:6]]:
            if (albero := _albero("\n".join(righe[da:fine]))[0]) is not None:
                return albero, righe[da:fine]
    return None, []


def _blocchi(pezzo: str) -> dict[str, str]:
    """Le funzioni, le classi e i valori scritti a inizio riga in quel pezzo, ognuno col suo testo: {"stima": "def stima(…):…"}. Non quelli scritti due volte, ne' un elenco riempito piu' sotto: rimessi a meta' farebbero danno in silenzio."""
    albero, righe = _intero(pezzo[:MASSIMO])
    if albero is None:
        return {}
    fuori, doppi = {}, set()
    for n in albero.body:
        bersagli = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) and n.value else []
        nome = n.name if isinstance(n, (*_FUNZIONI, ast.ClassDef)) else bersagli[0].id if len(bersagli) == 1 and isinstance(bersagli[0], ast.Name) else ""
        if not nome or nome in fuori:   # «a, b = 1, 2», o due volte lo stesso nome
            doppi |= {nome} if nome else {y.id for b in bersagli for y in ast.walk(b) if isinstance(y, ast.Name) and isinstance(y.ctx, ast.Store)}
        else:
            fuori[nome] = "\n".join(righe[min([n.lineno, *(d.lineno for d in getattr(n, "decorator_list", ()))]) - 1:n.end_lineno]).rstrip()
    altre = [n for n in albero.body if not isinstance(n, (*_FUNZIONI, ast.ClassDef))]
    return {n: t for n, t in fuori.items() if t and n not in doppi and not any(_riempie(x, n) for x in altre)}


def perse(vecchio: str, nuovo: str, dopo: str) -> dict[str, str]:
    """Quello che stava nel pezzo sostituito, non c'e' piu', e il programma lo usa ancora."""
    mancano = sconosciuti(dopo)
    return {n: t for n, t in _blocchi(vecchio).items() if n in mancano} if mancano and vecchio else {}


_VIA = re.compile(r"\b(?:togl\w+|levar?\w*|elimin\w+|cancell\w+|rimuov\w+|rinomin\w+|spost\w+|(?<!si )(?<!mi )chiam(?:a|al[ao]|are|i|iamo)|sostitu\w+|riscriv\w+|rifa\w*|unisc\w+|divid\w+|remov\w+|delet\w+|renam\w+|mov(?:e|ing)|drop|replac\w+|rewrit\w+|refactor\w*|"
                  r"l[oö]sch\w+|entfern\w+|umbenenn\w+|supprim\w+|renomm\w+|elimina\w*|borr\w+|renombr\w+|apag\w+|cambi\w* (?:il )?nome)\b", re.IGNORECASE)


def _stesso_corpo(testo: str) -> str:
    """Una funzione senza il suo nome: «stima» che diventa «preventivo» e' la stessa."""
    albero, _ = _albero(testo)
    f = albero.body[0] if albero and albero.body else None
    return ast.dump(ast.Module(body=f.body, type_ignores=[])) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else ""


def _tutto_a_posto(prima: str, dopo: str, sue: dict[str, str]) -> bool:
    """Rimettendo un pezzo, gli altri restano com'erano: la funzione rimessa non finisce sotto al decoratore di un'altra, e la prima riga e la descrizione del programma restano le prime (31/12/2026, controllo del codice)."""
    pa, da = _albero(prima)[0], _albero(dopo)[0]
    if pa is None or da is None:
        return da is not None   # il programma non si leggeva: guardano gli altri controlli
    come = lambda a: {n.name: ast.dump(n) for n in a.body if isinstance(n, (*_FUNZIONI, ast.ClassDef))}  # noqa: E731
    c_erano, ci_sono = come(pa), come(da)
    return (all(ci_sono.get(n) == t for n, t in c_erano.items() if n not in sue) and all(n not in ci_sono or ci_sono[n] == come(x).get(n) for n, t in sue.items() if (x := _albero(t)[0]) is not None)
            and ast.get_docstring(pa) == ast.get_docstring(da) and prima.startswith("#!") == dopo.startswith("#!"))


def _testa_di(corpo: str) -> int:
    """Quante righe, in cima, vanno lasciate per prime: «#!», la descrizione, gli import."""
    righe = corpo.split("\n")
    k = max((i + 1 for i, r in enumerate(righe) if re.match(r"(?:import|from)\s+[\w.]", r) and "(" not in r and not r.endswith("\\")), default=0)
    k = max(k, next((i for i, r in enumerate(righe) if not re.match(r"#!|#.*coding[:=]", r)), len(righe)))
    for n in (_albero(corpo)[0] or ast.Module(body=[], type_ignores=[])).body:
        if not (isinstance(n, (ast.Import, ast.ImportFrom)) or isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)):
            break
        k = max(k, n.end_lineno)
    return k


def rimesse(adesso: str, nuovo: str, quali: dict[str, str]) -> str | None:
    """Il pezzo nuovo con quello che era sparito, in un posto dove il programma parte. None = da solo non si puo' rimettere."""
    corpo, sparito = nuovo.strip("\n"), "\n\n\n".join(quali.values())
    if adesso.count(nuovo) != 1 or not corpo.strip() or corpo[:1].isspace() or not re.search(rf"(?m)^{re.escape(corpo.split(chr(10))[0])}", adesso):
        return None
    righe = corpo.split("\n")
    dopo_gli_import = _testa_di(corpo)
    for prova in ("\n".join([*righe[:dopo_gli_import], "", sparito, *([""] if righe[dopo_gli_import:][:1] != [""] else []), *righe[dopo_gli_import:]]) if dopo_gli_import else f"{sparito}\n\n\n{corpo}", f"{corpo}\n\n\n{sparito}"):
        prova = nuovo.replace(corpo, prova, 1)
        intero = adesso.replace(nuovo, prova, 1)
        if not rotto(intero) and not _troppo_presto(intero) and _tutto_a_posto(adesso, intero, quali):
            return prova
    return None


def rotto(dopo: str, prima: str | None = None) -> str:
    """Perche' non parte. "" = da qui non si vede niente che lo fermi. prima: com'era il file; quello che mancava gia' allora non l'ha rotto lui."""
    _a, errore = _albero(dopo)
    if errore:
        riga = (dopo.split("\n")[errore[0] - 1].strip() if 0 < errore[0] <= dopo.count("\n") + 1 else "")[:120]
        return f"alla riga {errore[0]} c'e' un errore di scrittura ({errore[1]}): {riga}"
    gia = sconosciuti(prima) if prima else {}
    mancano = {n: r for n, r in sconosciuti(dopo).items() if n not in gia}
    if not mancano:
        return ""
    return "; ".join(f"alla riga {r} usa «{n}», che li' non c'e' (ne' scritto ne' importato)" for n, r in list(mancano.items())[:4])


def _riga(testo: str, quale: int) -> str:
    righe = testo.split("\n")
    return righe[quale - 1].strip() if 0 < quale <= len(righe) else ""


def _come_va(perche: str, percorso: str = "") -> str:
    if pagina_intera.guarda(percorso):
        return "non funziona"
    return "non parte" if "errore di scrittura" in perche else "si ferma"   # se quella funzione non la chiama nessuno, il programma intanto parte


def _si_rilegge(percorso) -> bool:
    return e_python(percorso) or pagina_intera.guarda(percorso)


def _rubati(stato: dict, pagina: str) -> str:
    """La casella nuova si e' messa davanti a quella che lo script del sito prendeva (primo_che_trova.py)."""
    if not pagina.lower().endswith((".html", ".htm")) or (prima := (stato.get("programmi_com_erano") or {}).get(pagina)) is None:
        return ""
    erano = {p.replace("\\", "/"): t for p, t in ((stato.get("script_visti") or {}) | stato["programmi_com_erano"]).items()}
    return primo_che_trova.rubati(pagina, prima, stato["pagine_adesso"].get(pagina), erano, erano | {p.replace("\\", "/"): t for p, t in stato["pagine_adesso"].items()})


def _pagina(stato: dict, percorso: str, dopo: str | None, rotti: dict) -> str:
    """Una pagina, un JavaScript, un CSS, un JSON. Una funzione che adesso sta in un altro file scritto in questa richiesta non e' sparita."""
    adesso = stato.setdefault("pagine_adesso", {})
    if dopo is None:
        rotti.pop(percorso, None)
        adesso.pop(percorso, None)
        return ""
    adesso[percorso] = dopo
    for p in [percorso, *(x for x in list(rotti) if x != percorso and x in adesso)]:   # «salva» e' passata in utili.js: anche quello che prima mancava adesso c'e'
        perche = pagina_intera.rotto(p, adesso[p], (stato.get("programmi_com_erano") or {}).get(p), [t for x, t in adesso.items() if x != p]) or _rubati(stato, p)
        if perche:
            rotti[p] = perche
        else:
            rotti.pop(p, None)
    return f"\nATTENZIONE: «{percorso}» adesso non funziona: {rotti[percorso]}. Sistemalo prima di andare avanti." if percorso in rotti else ""


def segna(stato: dict, percorso: str, dopo: str | None) -> str:
    """La riga da mettere sotto all'esito. "" = va bene, o non si sa."""
    rotti, com_era = stato.setdefault(ROTTI, {}), (stato.get("programmi_com_erano") or {}).get(percorso)
    if pagina_intera.guarda(percorso):
        return _pagina(stato, percorso, dopo, rotti)
    perche = rotto(dopo, com_era) if dopo is not None else ""
    if not perche:
        rotti.pop(percorso, None)
        return ""
    if com_era and (era := _albero(com_era)[1]) and (ora := _albero(dopo)[1]) and _riga(dopo, ora[0]) == _riga(com_era, era[0]):   # «print 'ciao'»: e' un programma per un altro Python, o era gia' cosi'
        rotti.pop(percorso, None)
        return f"\n(Era gia' cosi' prima di questa modifica: {perche}. Se l'utente ha chiesto di farlo partire correggila, se no lasciala com'e'.)"
    rotti[percorso] = perche
    return f"\nATTENZIONE: «{percorso}» adesso {_come_va(perche)}: {perche}. Sistemalo prima di andare avanti."


async def ricorda(stato: dict, percorso: str, leggi) -> None:
    """Com'era il programma prima di toccarlo: quello che non andava gia' allora non l'ha rotto Jack."""
    if _si_rilegge(percorso) and percorso not in stato.setdefault("programmi_com_erano", {}) and (com_e := senza_numeri(await leggi())) is not None:
        stato["programmi_com_erano"][percorso] = com_e


def _senza_la_mia(com_e: str, vecchio: str, nuovo: str, mie: dict[str, str]) -> tuple[str, str, list[str]] | None:
    """L'app aveva rimesso «stima», e adesso l'AI scrive la sua, nuova: quella di prima se ne va nella stessa modifica. Se no ce ne sono due, e vale quella piu' in basso."""
    dove, fine, nomi, pezzi = com_e.index(vecchio), com_e.index(vecchio) + len(vecchio), [], [(com_e.index(vecchio), com_e.index(vecchio) + len(vecchio), nuovo)]
    for n, t in mie.items():
        if n in _blocchi(nuovo) and com_e.count(t) == 1 and ((i := com_e.index(t)) >= fine or i + len(t) <= dove):
            resto = re.match(r"\n{1,3}", com_e[i + len(t):])
            pezzi.append((i, i + len(t) + (resto.end() if resto else 0), ""))
            nomi.append(n)
    if not nomi:
        return None
    pezzi.sort()
    if any(a[1] > b[0] for a, b in zip(pezzi, pezzi[1:])):   # si toccano: restano come stanno
        return None
    da, a, fuori, qui = pezzi[0][0], pezzi[-1][1], "", pezzi[0][0]
    for i, f, t in pezzi:
        fuori, qui = fuori + com_e[qui:i] + t, f
    return (com_e[da:a], fuori, nomi) if com_e.count(com_e[da:a]) == 1 and not rotto(com_e.replace(com_e[da:a], fuori, 1)) else None


async def prepara(stato: dict, percorso: str, vecchio: str, nuovo: str, chiesto, leggi) -> tuple[str, str, str]:
    """Prima di cambiare un pezzo: (il pezzo vecchio, il pezzo nuovo, che cosa dire). Se ci stava una funzione che serve ancora la si rimette nella stessa modifica, cosi' «annulla» torna davvero a com'era. leggi() -> il file, come lo da' «leggi_file»."""
    if not e_python(percorso) or not vecchio:
        await ricorda(stato, percorso, leggi)   # una pagina: si guarda dopo, e serve sapere com'era
        return vecchio, nuovo, ""
    com_e = senza_numeri(await leggi())
    if com_e is None or com_e.count(vecchio) != 1:
        return vecchio, nuovo, ""
    stato.setdefault("programmi_com_erano", {}).setdefault(percorso, com_e)
    mie = stato.setdefault("rimesse_dall_app", {}).setdefault(percorso, {})
    if mie and (senza := _senza_la_mia(com_e, vecchio, nuovo, mie)):
        for n in senza[2]:
            mie.pop(n)
        return senza[0], senza[1], f"\n(Quella di prima, {', '.join(f'«{n}»' for n in senza[2])}, l'avevo rimessa io: adesso c'e' solo la tua.)"
    adesso = com_e.replace(vecchio, nuovo, 1)
    sparite = perse(vecchio, nuovo, adesso) if nuovo.strip() and not rotto(com_e) else {}
    if sparite and (intere := _blocchi(com_e)) is not None:   # il pezzo finiva a meta' della funzione: rimessa cosi' tornava senza il suo «return», e il programma stampava None senza dire niente
        sparite = {n: t for n, t in sparite.items() if intere.get(n) == t}
    if not sparite or _VIA.search(str(chiesto or "")[:6000]):   # «togli la funzione stima», in due mosse: rimessa, non se ne andava piu'
        return vecchio, nuovo, ""
    corpi = {_stesso_corpo(t) for t in _blocchi(nuovo).values()} - {""}
    if any(_stesso_corpo(t) in corpi for t in sparite.values()) or (intero := rimesse(adesso, nuovo, sparite)) is None:
        return vecchio, nuovo, ""
    mie.update(sparite)
    nomi = ", ".join(f"«{n}»" for n in sparite)
    return vecchio, intero, f"\n(Col pezzo che hai sostituito spariva anche {nomi}, che il programma usa ancora: {'le ho rimesse io, com' + chr(39) + 'erano' if len(sparite) > 1 else 'l' + chr(39) + 'ho rimessa io, com' + chr(39) + 'era'}.)"


async def dopo(stato: dict, percorso: str, leggi, altro=None) -> str:
    """Il programma appena scritto o cambiato si rilegge. Torna che cosa dire sotto all'esito. altro(percorso) -> un altro file della cartella: gli script che quella pagina usa."""
    if not _si_rilegge(percorso):
        return ""
    testo, erano = senza_numeri(await leggi()), stato.get("programmi_com_erano") or {}
    if altro and testo and percorso in erano and percorso.lower().endswith((".html", ".htm")):
        visti = stato.setdefault("script_visti", {})
        for p in primo_che_trova.suoi_script(percorso, testo)[:4]:
            if p not in visti and p not in erano:
                visti[p] = senza_numeri(await altro(p)) or ""
    return segna(stato, percorso, testo)


def nel_progetto(stato: dict, percorso: str, prima: str | None, dopo: str | None) -> str:
    """Lo stesso, per i progetti coi file su Jack: li' il file e' gia' in mano."""
    if prima is not None:
        stato.setdefault("programmi_com_erano", {}).setdefault(percorso, prima)
    return segna(stato, percorso, dopo) if _si_rilegge(percorso) else ""


def manca(stato: dict) -> str:
    """Sta per rispondere, e un programma che ha appena cambiato non parte."""
    rotti = stato.get(ROTTI) or {}
    if not rotti or stato.get("rotti_detti", 0) >= SPINTE:
        return ""
    stato["rotti_detti"] = stato.get("rotti_detti", 0) + 1
    percorso, perche = next(iter(rotti.items()))
    qui = "_progetto" if stato.get("progetto_codice") and not stato.get("luogo_pc") else ""
    return f"Il lavoro non e' finito: «{percorso}», che hai cambiato tu, adesso {_come_va(perche, percorso)}: {perche}. Rileggilo con leggi_file{qui}, correggilo con modifica_file{qui}, e solo dopo rispondi."
