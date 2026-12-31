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

ROTTI = "programmi_rotti"
SPINTE = 2
MASSIMO = 200_000
_SOLITI = frozenset(dir(builtins)) | {"__file__", "__name__", "__doc__", "__builtins__", "__package__", "__spec__", "__loader__", "__path__", "__annotations__", "WindowsError", "reveal_type", "__class__"}
_A_SORPRESA = frozenset(("exec", "eval", "globals", "locals", "vars", "__import__", "setattr"))
_NUMERATA = re.compile(r" {0,5}\d{1,7}\| ?(.*)")
_COMINCIA = re.compile(r"(?m)^(?:(?:async\s+)?def|class)\s+(?P<n>[A-Za-z_]\w*)|^(?P<v>[A-Za-z_]\w*)\s*(?::[^=\n]{1,80})?=(?!=)")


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


def sconosciuti(testo: str) -> dict[str, int]:
    """{nome: riga} usati nel file e mai scritti da nessuna parte: con quelli il programma si ferma."""
    albero, _ = _albero(testo)
    if albero is None:
        return {}
    ci_sono, usati = _SOLITI | _scritti(_nodi(albero, True)), {}
    for n in _nodi(albero, False):
        if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
            return {}
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            if n.id in _A_SORPRESA and n.id not in ("setattr", "vars", "locals"):
                return {}
            usati[n.id] = min(n.lineno, usati.get(n.id, n.lineno))
    return {n: r for n, r in sorted(usati.items(), key=lambda x: x[1]) if n not in ci_sono}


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


def _blocchi(pezzo: str) -> dict[str, str]:
    """Le funzioni, le classi e i valori scritti a inizio riga in quel pezzo, ognuno col suo testo: {"stima": "def stima(…):…"}."""
    righe, fuori, i = pezzo.replace("\r\n", "\n").split("\n"), {}, 0
    while i < len(righe):
        m, da = _COMINCIA.match(righe[i]), i
        if not m:
            i += 1
            continue
        i += 1
        while i < len(righe) and (not righe[i].strip() or righe[i][0] in " \t)]}"):
            i += 1
        while da and righe[da - 1].startswith("@"):
            da -= 1
        testo = "\n".join(righe[da:i]).rstrip()
        if _albero(testo)[0] is not None:   # tagliata a meta' non si rimette
            fuori[m["n"] or m["v"]] = testo
    return fuori


def perse(vecchio: str, nuovo: str, dopo: str) -> dict[str, str]:
    """Quello che stava nel pezzo sostituito, non c'e' piu', e il programma lo usa ancora."""
    mancano = sconosciuti(dopo)
    return {n: t for n, t in _blocchi(vecchio).items() if n in mancano} if mancano and vecchio else {}


_VIA = re.compile(r"\b(?:togl\w+|levar?\w*|elimin\w+|cancell\w+|rimuov\w+|rinomin\w+|spost\w+|chiam(?:a|al[ao]|are|i|iamo)|sostitu\w+|riscriv\w+|rifa\w*|unisc\w+|divid\w+|remov\w+|delet\w+|renam\w+|mov(?:e|ing)|drop|replac\w+|rewrit\w+|refactor\w*|"
                  r"l[oö]sch\w+|entfern\w+|umbenenn\w+|supprim\w+|renomm\w+|elimina\w*|borr\w+|renombr\w+|apag\w+|cambi\w* (?:il )?nome)\b", re.IGNORECASE)


def _stesso_corpo(testo: str) -> str:
    """Una funzione senza il suo nome: «stima» che diventa «preventivo» e' la stessa."""
    albero, _ = _albero(testo)
    f = albero.body[0] if albero and albero.body else None
    return ast.dump(ast.Module(body=f.body, type_ignores=[])) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else ""


def rimesse(adesso: str, nuovo: str, quali: dict[str, str]) -> str | None:
    """Il pezzo nuovo con quello che era sparito, in un posto dove il programma parte. None = da solo non si puo' rimettere."""
    corpo, sparito = nuovo.strip("\n"), "\n\n\n".join(quali.values())
    if adesso.count(nuovo) != 1 or not corpo.strip() or corpo[:1].isspace() or not re.search(rf"(?m)^{re.escape(corpo.split(chr(10))[0])}", adesso):
        return None
    righe = corpo.split("\n")
    dopo_gli_import = max((i + 1 for i, r in enumerate(righe) if re.match(r"(?:import|from)\s+[\w.]", r) and "(" not in r and not r.endswith("\\")), default=0)
    for prova in ("\n".join([*righe[:dopo_gli_import], "", sparito, *([""] if righe[dopo_gli_import:][:1] != [""] else []), *righe[dopo_gli_import:]]) if dopo_gli_import else f"{sparito}\n\n\n{corpo}", f"{corpo}\n\n\n{sparito}"):
        prova = nuovo.replace(corpo, prova, 1)
        intero = adesso.replace(nuovo, prova, 1)
        if not rotto(intero) and not _troppo_presto(intero):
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
    return "; ".join(f"alla riga {r} usa «{n}», che nel file non c'e' da nessuna parte (ne' scritto ne' importato)" for n, r in list(mancano.items())[:4])


def segna(stato: dict, percorso: str, dopo: str | None) -> str:
    """La riga da mettere sotto all'esito. "" = va bene, o non si sa."""
    rotti, com_era = stato.setdefault(ROTTI, {}), (stato.get("programmi_com_erano") or {}).get(percorso)
    perche = rotto(dopo, com_era) if dopo is not None else ""
    if not perche:
        rotti.pop(percorso, None)
        return ""
    rotti[percorso] = perche
    return f"\nATTENZIONE: «{percorso}» adesso non parte: {perche}. Sistemalo prima di andare avanti."


async def prepara(stato: dict, percorso: str, vecchio: str, nuovo: str, chiesto, leggi) -> tuple[str, str]:
    """Prima di cambiare un pezzo: (il pezzo nuovo, che cosa dire). Se ci stava una funzione che serve ancora la si rimette nella stessa modifica, cosi' «annulla» torna davvero a com'era. leggi() -> il file, come lo da' «leggi_file»."""
    if not e_python(percorso) or not vecchio:
        return nuovo, ""
    com_e = senza_numeri(await leggi())
    if com_e is None or com_e.count(vecchio) != 1:
        return nuovo, ""
    stato.setdefault("programmi_com_erano", {}).setdefault(percorso, com_e)
    adesso = com_e.replace(vecchio, nuovo, 1)
    sparite = perse(vecchio, nuovo, adesso) if nuovo.strip() and not rotto(com_e) else {}
    if not sparite or _VIA.search(str(chiesto or "")[:6000]):   # «togli la funzione stima», in due mosse: rimessa, non se ne andava piu'
        return nuovo, ""
    corpi = {_stesso_corpo(t) for t in _blocchi(nuovo).values()} - {""}
    if any(_stesso_corpo(t) in corpi for t in sparite.values()) or (intero := rimesse(adesso, nuovo, sparite)) is None:
        return nuovo, ""
    nomi = ", ".join(f"«{n}»" for n in sparite)
    return intero, f"\n(Col pezzo che hai sostituito spariva anche {nomi}, che il programma usa ancora: {'le ho rimesse io, com' + chr(39) + 'erano' if len(sparite) > 1 else 'l' + chr(39) + 'ho rimessa io, com' + chr(39) + 'era'}.)"


async def dopo(stato: dict, percorso: str, leggi) -> str:
    """Il programma appena scritto o cambiato si rilegge. Torna che cosa dire sotto all'esito."""
    return segna(stato, percorso, senza_numeri(await leggi())) if e_python(percorso) else ""


def manca(stato: dict) -> str:
    """Sta per rispondere, e un programma che ha appena cambiato non parte."""
    rotti = stato.get(ROTTI) or {}
    if not rotti or stato.get("rotti_detti", 0) >= SPINTE:
        return ""
    stato["rotti_detti"] = stato.get("rotti_detti", 0) + 1
    percorso, perche = next(iter(rotti.items()))
    return f"Il lavoro non e' finito: «{percorso}», che hai cambiato tu, adesso non parte: {perche}. Rileggilo con leggi_file, correggilo con modifica_file, e solo dopo rispondi."
