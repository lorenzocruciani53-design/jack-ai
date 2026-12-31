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
        return ast.parse(testo), None
    except SyntaxError as exc:
        return None, (int(exc.lineno or 0), str(exc.msg or "")[:120])
    except (ValueError, RecursionError, MemoryError):
        return None, None


def sconosciuti(testo: str) -> dict[str, int]:
    """{nome: riga} usati nel file e mai scritti da nessuna parte: con quelli il programma si ferma."""
    albero, _ = _albero(testo)
    if albero is None:
        return {}
    ci_sono, usati = set(_SOLITI), {}
    for n in ast.walk(albero):
        if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) or isinstance(n, ast.ExceptHandler) and "NameError" in ast.dump(n.type or n)[:300]:
            return {}
        if isinstance(n, ast.Name):
            if isinstance(n.ctx, ast.Load):
                if n.id in _A_SORPRESA and n.id not in ("setattr", "vars", "locals"):
                    return {}
                usati.setdefault(n.id, n.lineno)
            else:
                ci_sono.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            ci_sono.add(n.name)
        elif isinstance(n, ast.arg):
            ci_sono.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            ci_sono |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, ast.ExceptHandler) and n.name:
            ci_sono.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            ci_sono |= set(n.names)
        elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name:
            ci_sono.add(n.name)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            ci_sono.add(n.rest)
        elif type(n).__name__ in ("TypeVar", "ParamSpec", "TypeVarTuple"):
            ci_sono.add(n.name)
    return {n: r for n, r in usati.items() if n not in ci_sono}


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


def rimesse(nuovo: str, quali: dict[str, str]) -> str:
    """Il pezzo nuovo con davanti quello che era sparito."""
    return "\n\n\n".join([*(t for t in quali.values()), nuovo.lstrip("\n")])


def rotto(dopo: str) -> str:
    """Perche' non parte. "" = da qui non si vede niente che lo fermi."""
    _a, errore = _albero(dopo)
    if errore:
        riga = (dopo.split("\n")[errore[0] - 1].strip() if 0 < errore[0] <= dopo.count("\n") + 1 else "")[:120]
        return f"alla riga {errore[0]} c'e' un errore di scrittura ({errore[1]}): {riga}"
    mancano = sconosciuti(dopo)
    if not mancano:
        return ""
    return "; ".join(f"alla riga {r} usa «{n}», che nel file non c'e' da nessuna parte (ne' scritto ne' importato)" for n, r in list(mancano.items())[:4])


def segna(stato: dict, percorso: str, dopo: str | None) -> str:
    """La riga da mettere sotto all'esito. "" = va bene, o non si sa."""
    rotti = stato.setdefault(ROTTI, {})
    perche = rotto(dopo) if dopo is not None else ""
    if not perche:
        rotti.pop(percorso, None)
        return ""
    rotti[percorso] = perche
    return f"\nATTENZIONE: «{percorso}» adesso non parte: {perche}. Sistemalo prima di andare avanti."


async def dopo(stato: dict, percorso: str, vecchio: str, nuovo: str, leggi, cambia) -> str:
    """leggi() -> il file com'e' adesso, scritto come lo da' «leggi_file»; cambia(vecchio, nuovo) -> True se l'ha cambiato. Torna che cosa dire sotto all'esito."""
    if not e_python(percorso):
        return ""
    adesso = senza_numeri(await leggi())
    if adesso is None:
        return segna(stato, percorso, None)
    detto = ""
    if vecchio and nuovo.strip() and (sparite := perse(vecchio, nuovo, adesso)) and adesso.count(nuovo) == 1 and re.search(rf"(?m)^{re.escape(nuovo.lstrip(chr(10)).split(chr(10))[0])}", adesso) \
            and not nuovo.lstrip("\n")[:1].isspace() and rotto(prova := adesso.replace(nuovo, rimesse(nuovo, sparite), 1)) != rotto(adesso) and _albero(prova)[0] is not None and await cambia(nuovo, rimesse(nuovo, sparite)):
        nomi = ", ".join(f"«{n}»" for n in sparite)
        detto = f"\n(Col pezzo che hai sostituito spariva anche {nomi}, che il programma usa ancora: {'le ho rimesse io, com' + chr(39) + 'erano' if len(sparite) > 1 else 'l' + chr(39) + 'ho rimessa io, com' + chr(39) + 'era'}.)"
        adesso = senza_numeri(await leggi())
    return detto + segna(stato, percorso, adesso)


def manca(stato: dict) -> str:
    """Sta per rispondere, e un programma che ha appena cambiato non parte."""
    rotti = stato.get(ROTTI) or {}
    if not rotti or stato.get("rotti_detti", 0) >= SPINTE:
        return ""
    stato["rotti_detti"] = stato.get("rotti_detti", 0) + 1
    percorso, perche = next(iter(rotti.items()))
    return f"Il lavoro non e' finito: «{percorso}», che hai cambiato tu, adesso non parte: {perche}. Rileggilo con leggi_file, correggilo con modifica_file, e solo dopo rispondi."
