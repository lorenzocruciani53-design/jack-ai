"""«SC01 è già rientrato il 29/12», e invece era fuori di nuovo (1/1/2027).

Provando Jack con un'AI vera: a un programma di noleggio sci mancava il comando «rientro». L'AI l'ha scritto che cerca il codice nell'elenco dei noleggi e si ferma alla prima riga che trova: con l'esempio dell'utente va bene, ma
la seconda volta che gli stessi sci escono c'e' gia' una riga chiusa sopra, e il comando dice che sono gia' rientrati. Un'altra lettura fatta dall'AI non se ne accorgeva (quattro su quattro).
Si vede dal codice, senza chiederlo a nessuno:
- in quel programma c'e' una funzione che a ogni uso AGGIUNGE una riga con lo stesso codice e un campo ancora vuoto («al»: "");
- quella appena scritta prende la prima riga con quel codice e, se quel campo non e' vuoto, esce.
manca(): lo dice all'AI, una volta, prima che risponda. Nel dubbio sta zitto. Solo Python, solo regole, niente si esegue."""
from __future__ import annotations

import ast
import json
import re
import textwrap

from . import per_intero

_NUMERI = re.compile(r"(?m)^\s{0,8}\d{1,6}\| ?")
_ANDATA_MALE = re.compile(r"\s*(?:Errore|NON |FERMATO|PAUSA|L'utente NON|«[^»\n]{1,200}» non )")
_LEGGONO, _SCRIVONO = ("leggi_file", "leggi_file_progetto"), ("scrivi_file", "modifica_file", "scrivi_file_progetto", "modifica_file_progetto")
_TROPPO = 120_000


def _chiave(x) -> tuple[str, str] | None:
    """r["codice"] e r.get("codice") → (r, codice)."""
    if isinstance(x, ast.Subscript) and isinstance(x.value, ast.Name) and isinstance(x.slice, ast.Constant) and isinstance(x.slice.value, str):
        return x.value.id, x.slice.value
    if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute):
        if x.func.attr == "get" and isinstance(x.func.value, ast.Name) and x.args and isinstance(x.args[0], ast.Constant) and isinstance(x.args[0].value, str):
            return x.func.value.id, x.args[0].value
        if x.func.attr in ("strip", "lower", "upper", "casefold") and not x.args:   # n["al"].strip()
            return _chiave(x.func.value)
    return None


def _solo_il_codice(prova, riga: str) -> str:
    """«r["codice"] == codice» e nient'altro: il nome del campo. "" se guarda anche altro."""
    if not (isinstance(prova, ast.Compare) and len(prova.ops) == 1 and isinstance(prova.ops[0], ast.Eq)):
        return ""
    lati = prova.left, prova.comparators[0]
    for uno, altro in (lati, lati[::-1]):
        if (k := _chiave(uno)) and k[0] == riga and not any(_chiave(n) and _chiave(n)[0] == riga for n in ast.walk(altro)):
            return k[1]
    return ""


def _esce(corpo: list) -> bool:
    return bool(corpo) and isinstance(corpo[-1], (ast.Return, ast.Break, ast.Raise)) or any(isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and getattr(s.value.func, "attr", getattr(s.value.func, "id", "")) in ("exit", "quit") for s in corpo)


def _pieno(prova, riga: str) -> str:
    """«if n["al"]», «if n["al"] != ""», «if n["al"] is not None»: il campo che non deve essere pieno. "" = e' un'altra prova."""
    if k := _chiave(prova):
        return k[1] if k[0] == riga else ""
    if isinstance(prova, ast.Compare) and len(prova.ops) == 1 and isinstance(prova.ops[0], (ast.NotEq, ast.IsNot)) and (k := _chiave(prova.left)) and k[0] == riga:
        vuoto = prova.comparators[0]
        return k[1] if isinstance(vuoto, ast.Constant) and vuoto.value in ("", None) else ""
    return ""


def _si_ferma_alla_prima(funzione) -> tuple[str, str] | None:
    """(il campo del codice, il campo che se e' pieno fa uscire) di una funzione che guarda solo la prima riga con quel codice."""
    prese = {}   # la variabile con la prima riga trovata → il campo del codice
    for n in ast.walk(funzione):
        if isinstance(n, ast.For) and isinstance(n.target, ast.Name):
            for s in n.body:
                if not isinstance(s, ast.If) or not (codice := _solo_il_codice(s.test, n.target.id)):
                    continue
                for dentro in s.body:
                    if isinstance(dentro, ast.If) and (campo := _pieno(dentro.test, n.target.id)) and campo != codice and _esce(dentro.body):
                        return codice, campo
                if isinstance(s.body[-1], ast.Break):
                    prese.update({x.targets[0].id: codice for x in s.body if isinstance(x, ast.Assign) and isinstance(x.targets[0], ast.Name) and isinstance(x.value, ast.Name) and x.value.id == n.target.id})
        elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", "") == "next" and n.value.args and isinstance(n.value.args[0], ast.GeneratorExp):
            giro = n.value.args[0].generators[0]
            if len(giro.ifs) == 1 and isinstance(giro.target, ast.Name) and (codice := _solo_il_codice(giro.ifs[0], giro.target.id)):
                prese[n.targets[0].id] = codice
    for n in ast.walk(funzione):
        if isinstance(n, ast.If) and _esce(n.body):
            for riga, codice in prese.items():
                if (campo := _pieno(n.test, riga)) and campo != codice:
                    return codice, campo
    return None


def _aggiunge(funzione) -> list[dict]:
    """Le righe che una funzione aggiunge in fondo a un elenco: {campo: True se nasce vuoto}."""
    fuori = []
    fatte = {n.targets[0].id: n.value for n in ast.walk(funzione) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Dict)}   # riga = {…}, e poi append(riga)
    for n in ast.walk(funzione):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("append", "writerow") and len(n.args) == 1:
            d = fatte.get(n.args[0].id) if isinstance(n.args[0], ast.Name) else n.args[0]
            if not isinstance(d, ast.Dict):
                continue
            fuori.append({k.value: isinstance(v, ast.Constant) and v.value in ("", None) for k, v in zip(d.keys, d.values) if isinstance(k, ast.Constant) and isinstance(k.value, str)})
    return fuori


def _funzioni(testo: str) -> list:
    """Le funzioni di un pezzo di programma; se il pezzo intero non si legge, una per una."""
    if not isinstance(testo, str) or "def " not in testo or len(testo) > _TROPPO:
        return []
    for pezzi in ([textwrap.dedent(testo)], re.split(r"(?m)^(?=(?:async )?def )", textwrap.dedent(testo))):
        trovate = []
        for p in pezzi:
            try:
                trovate += [n for n in ast.walk(ast.parse(p)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                continue
        if trovate:
            return trovate
    return []


def manca(stato: dict) -> str:
    """Una funzione appena scritta si ferma alla prima riga con quel codice, e le righe con quel codice possono essere tante. "" = no, o non si sa."""
    if stato.get("prima_riga_detta"):
        return ""
    esiti = {m.get("tool_call_id"): str(per_intero.di(m.get("content")) or "") for m in stato.get("messages") or [] if m.get("role") == "tool"}
    nuove, tutte = {}, {}
    for m in stato.get("messages") or []:
        for c in m.get("tool_calls") or []:
            f, esito = c.get("function") or {}, esiti.get(c.get("id"), "")
            if f.get("name") not in _LEGGONO + _SCRIVONO or not esito or _ANDATA_MALE.match(esito):
                continue
            try:
                a = json.loads(f.get("arguments") or "{}")
            except (ValueError, TypeError, RecursionError):
                continue
            percorso = str(a.get("percorso") or "") if isinstance(a, dict) else ""
            if not percorso.lower().endswith(".py"):
                continue
            if f["name"] in _LEGGONO:
                for g in _funzioni(_NUMERI.sub("", esito.partition("\n")[2])):
                    tutte[g.name] = g
                continue
            for g in _funzioni(a.get("contenuto") if "scrivi" in f["name"] else a.get("nuovo")):
                nuove[g.name], tutte[g.name] = (percorso, g), g
    for nome, (percorso, g) in nuove.items():
        if not (trovato := _si_ferma_alla_prima(g)):
            continue
        codice, campo = trovato
        chi = next((n for n, altra in tutte.items() if n != nome and any(codice in riga and riga.get(campo) for riga in _aggiunge(altra))), "")
        if chi:
            stato["prima_riga_detta"] = True
            return (f"In «{percorso}» la funzione «{nome}» prende la prima riga con quel «{codice}», e se «{campo}» e' gia' scritto esce. Ma «{chi}» aggiunge ogni volta una riga nuova: dopo la seconda volta di «{codice}» ce ne sono due, "
                    f"una chiusa e una ancora aperta, e quella aperta non la trova mai. Correggi adesso «{nome}»: cerca la riga con quel «{codice}» E con «{campo}» ancora vuoto; solo se non ce n'e' nessuna di' che non e' aperta. Poi prova "
                    "che il comando vada ancora, e rispondi raccontando tutto quello che hai fatto.")
    return ""
