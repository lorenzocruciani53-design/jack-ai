"""Un programmino di conti scritto da un'AI, fatto girare in un recinto (1/1/2027).

Le medie coi voti «6-», le bottiglie a casse da sei, le ore a cavallo della mezzanotte: a mente un'AI le sbaglia, ma il programma che le calcola lo scrive bene. Questo lo esegue, un pezzo alla volta, senza mai passare da exec:
si leggono solo i pezzi di Python che servono a fare conti (cicli, condizioni, funzioni, liste, dizionari), con le sole funzioni di questo elenco. Niente import, niente file, niente rete, niente attributi: quello che non c'e'
qui fa fermare tutto. Passi, grandezza dei testi, delle liste e dei numeri hanno un tetto.
esegui(codice, nomi) -> i nomi alla fine. Fermo = non si puo' eseguire, col perche' (da ridare all'AI)."""
from __future__ import annotations

import ast
import datetime
import operator
import re
from decimal import ROUND_HALF_UP, Decimal

PASSI, GRANDE, FONDO = 400_000, 60_000, 24
_SVELTE = frozenset(("len", "isinstance", "range", "numero", "ore", "data", "durata", "festivo", "print", "bool"))
_GUARDANO_TUTTO = frozenset("sort index count remove copy union intersection difference issubset reverse split replace find".split())


class Fermo(Exception):
    """Non si puo' eseguire."""


class _Ritorna(Exception):
    def __init__(self, v):
        super().__init__()
        self.v = v


class _Esce(Exception):
    pass


class _Continua(Exception):
    pass


_DUE = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.BitOr: operator.or_, ast.BitAnd: operator.and_}
_CONFRONTI = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Is: operator.is_, ast.IsNot: operator.is_not, ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
_METODI = {str: set("zfill strip lstrip rstrip lower upper split replace startswith endswith find join isdigit isalpha title capitalize count index partition rpartition removeprefix removesuffix splitlines casefold".split()), list: set("append extend sort index count pop insert reverse copy remove".split()),
           dict: set("get items keys values setdefault update pop copy".split()), set: set("add update discard union intersection difference copy issubset".split()), tuple: {"index", "count"}, float: {"is_integer"},
           datetime.date: {"weekday", "isoweekday", "isoformat"}}
_CAMPI = {datetime.date: {"year", "month", "day"}, datetime.timedelta: {"days"}}
_ERRORI = {"ValueError": ValueError, "TypeError": TypeError, "KeyError": KeyError, "IndexError": IndexError, "ZeroDivisionError": ZeroDivisionError, "AttributeError": AttributeError, "Exception": Exception}


def _tipi(x):
    return tuple(t for t in (x if isinstance(x, tuple) else (x,)))


def numero(x) -> float | None:
    """«1.234,50 €», «7», 7.5 → il numero; None se non e' un numero."""
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    m = re.fullmatch(r"(-?) {0,2}(\d{1,3}(?:\.\d{3}){1,4}(?:,\d{1,6})?|\d{1,12}(?:[.,]\d{1,6})?) {0,2}(?:€|euro|eur|kg|h|ore|%|pz)?", " ".join(str(x)[:60].split()), re.I)
    if not m:
        return None
    t = m[2]
    t = t.replace(".", "").replace(",", ".") if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,6})?", t) else t.replace(",", ".")
    return float(m[1] + t)


def ore(x) -> float | None:
    """«9:30» → 9.5; «00:30» → 0.5."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return float(x)
    m = re.match(r"\s*(\d{1,3})[:.](\d{2})(?::(\d{2}))?\s*$", str(x)[:20])
    return int(m[1]) + int(m[2]) / 60 + int(m[3] or 0) / 3600 if m else None


def durata(da, a) -> float | None:
    """Le ore fra due orari: «20:30» e «00:30» → 4. Chi esce a un'ora piu' piccola di quella in cui e' entrato e' uscito il giorno dopo."""
    x, y = ore(da), ore(a)
    return None if x is None or y is None else y - x + (24 if y < x else 0)


class Riga(dict):
    """Una riga dei dati. Una colonna che non c'e' si dice, anche con .get(): «m.get("Annata")» in un foglio senza annate dava sempre niente, e le bottiglie rimaste erano quelle di partenza (1/1/2027)."""


def tondo(x, n=None):
    """round() come lo fanno tutti: 6,125 → 6,13. Quello di Python, a meta' esatta, va al pari."""
    if not isinstance(x, (int, float)) or isinstance(x, int) and not (n or 0) < 0:
        return round(x, n) if n else round(x)
    n = max(-12, min(int(n or 0), 12))
    v = Decimal(str(round(x, 9))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP)
    return float(v) if n > 0 else int(v)


def festivo(x) -> bool:
    """Una domenica o una festa italiana (Natale, 8 dicembre, Pasquetta…)."""
    from .da_stampare import feste
    d = data(x)
    return d is not None and (d.weekday() == 6 or d in feste(d.year))


def data(x, *resto) -> datetime.date | None:
    """«12/12/2026», «2026-12-12» → la data; data(2026, 12, 25) anche."""
    if resto:
        return datetime.date(int(x), *map(int, resto[:2]))
    if isinstance(x, datetime.datetime):
        return x.date()
    if isinstance(x, datetime.date):
        return x
    t = str(x or "")[:30]
    try:
        if m := re.match(r"\s*(\d{4})-(\d{1,2})-(\d{1,2})", t):
            return datetime.date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.match(r"\s*(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})\s*$", t):
            return datetime.date(int(m[3]) + (2000 if len(m[3]) < 3 else 0), int(m[2]), int(m[1]))
    except ValueError:
        pass
    return None


def _misura(v):
    """Niente di enorme."""
    if isinstance(v, (str, list, dict, set, tuple)) and len(v) > GRANDE:
        raise Fermo("qualcosa e' diventato troppo grande")
    if isinstance(v, int) and not isinstance(v, bool) and v.bit_length() > 200:
        raise Fermo("un numero e' diventato troppo grande")
    return v


class _Giro:
    def __init__(self, nomi: dict, passi: int):
        self.passi, self.fondo, self.mondo = passi, 0, dict(nomi)
        finiti = lambda x: list(x) if isinstance(x, (list, tuple, set, dict, str, range)) or type(x).__name__ in ("dict_items", "dict_keys", "dict_values", "list_reverseiterator", "generator") else list(iter(x))  # noqa: E731
        self.sue = {
            "len": len, "sum": lambda x, da=0: _misura(sum(finiti(x), da) if not isinstance(da, (str, list)) else self._no("sum")), "abs": abs, "bool": bool, "any": lambda x: any(finiti(x)), "all": lambda x: all(finiti(x)),
            "min": lambda *x, **k: min(*x, **self._chiave(k)), "max": lambda *x, **k: max(*x, **self._chiave(k)), "sorted": lambda x, **k: sorted(finiti(x), **self._chiave(k)), "round": tondo,
            "int": lambda x=0: int(x) if not isinstance(x, str) or len(x) < 30 else self._no("int"), "float": lambda x=0.0: float(x), "str": lambda x="": _misura(str(x)), "list": lambda x=(): _misura(finiti(x)), "tuple": lambda x=(): _misura(tuple(finiti(x))), "set": lambda x=(): _misura(set(finiti(x))),
            "dict": lambda x=(), **k: _misura({**dict(finiti(x) if not isinstance(x, dict) else x), **k}), "range": lambda *x: range(*x) if len(range(*x)) <= GRANDE else self._no("range"), "enumerate": lambda x, start=0: list(enumerate(finiti(x), start)), "zip": lambda *x: list(zip(*map(finiti, x))),
            "map": lambda f, *x: [self._chiama(f, list(v), {}) for v in zip(*map(finiti, x))], "filter": lambda f, x: [v for v in finiti(x) if (self._chiama(f, [v], {}) if f else v)], "reversed": lambda x: finiti(x)[::-1], "isinstance": lambda x, t: isinstance(x, _tipi(t)),
            "print": lambda *x, **k: None, "numero": numero, "ore": ore, "data": data, "festivo": festivo, "durata": durata}
        self.tipi = {"int": int, "float": float, "str": str, "list": list, "dict": dict, "bool": bool, "tuple": tuple, "set": set}

    def _costa(self, *vv):
        """Quello che si legge tutto in un colpo (sommare, ordinare, confrontare) conta per quanto e' grande: una lista che contiene se stessa cento volte fermerebbe il server."""
        da_vedere, visti = [v for v in vv if isinstance(v, (str, list, dict, set, tuple))], 0
        while da_vedere:
            v = da_vedere.pop()
            visti += 1 + (len(v) // 40 if isinstance(v, str) else len(v))
            if visti > 2 * GRANDE:
                raise Fermo("qualcosa e' diventato troppo grande")
            if not isinstance(v, str):
                da_vedere += [x for x in (v.values() if isinstance(v, dict) else v) if isinstance(x, (str, list, dict, set, tuple)) and len(x) > (400 if isinstance(x, str) else 0)]
        self.passi -= visti // 20
        if self.passi < 0:
            raise Fermo("troppi passi: c'e' un ciclo che non finisce, o i dati sono troppi")

    def _no(self, che):
        raise Fermo(f"«{che}» usato cosi' non va bene")

    def _chiave(self, k: dict) -> dict:
        if set(k) - {"key", "reverse", "default"}:
            raise Fermo("parametri che non conosco")
        f = k.get("key")
        return {**k, "key": (lambda v: self._chiama(f, [v], {}))} if f is not None else k

    def _passo(self):
        self.passi -= 1
        if self.passi < 0:
            raise Fermo("troppi passi: c'e' un ciclo che non finisce, o i dati sono troppi")

    def _chiama(self, f, a: list, k: dict):
        self._passo()
        if isinstance(f, _Funzione):
            return f.chiama(self, a, k)
        nome = next((n for n, g in self.sue.items() if g is f), "") or next((n for n, t in self.tipi.items() if f is t), "")
        if nome:
            if nome not in _SVELTE:
                self._costa(*a)
            if nome == "str" and a and isinstance(a[0], (list, dict, set, tuple)):
                raise Fermo("un testo si fa da un valore solo, non da una lista")
            return self.sue[nome](*a, **k)
        raise Fermo("si possono chiamare solo le funzioni dell'elenco")

    # ---- le istruzioni
    def corpo(self, righe, qui: dict):
        for r in righe:
            self._passo()
            getattr(self, "i_" + type(r).__name__, self._mai)(r, qui)

    def _mai(self, n, _qui):
        raise Fermo(f"«{type(n).__name__}» non si puo' usare qui")

    def i_Expr(self, n, qui):
        if not isinstance(n.value, ast.Constant):
            self.vale(n.value, qui)

    def i_Pass(self, n, qui):
        pass

    def i_Import(self, n, qui):
        if any(a.name not in ("datetime", "math") or a.asname for a in n.names):
            raise Fermo("niente import: usa le funzioni dell'elenco")

    def i_Break(self, n, qui):
        raise _Esce

    def i_Continue(self, n, qui):
        raise _Continua

    def i_Return(self, n, qui):
        raise _Ritorna(self.vale(n.value, qui) if n.value else None)

    def i_FunctionDef(self, n, qui):
        a = n.args
        if n.decorator_list or a.vararg or a.kwarg or a.posonlyargs or a.kwonlyargs:
            raise Fermo("una funzione semplice, senza decoratori ne' parametri con l'asterisco")
        qui[n.name] = _Funzione([x.arg for x in a.args], [self.vale(d, qui) for d in a.defaults], n.body, qui)

    def i_Assign(self, n, qui):
        v = self.vale(n.value, qui)
        for t in n.targets:
            self._metti(t, v, qui)

    def i_AnnAssign(self, n, qui):
        if n.value is not None:
            self._metti(n.target, self.vale(n.value, qui), qui)

    def i_AugAssign(self, n, qui):
        if type(n.op) not in _DUE:
            self._mai(n.op, qui)
        vecchio = self.vale(ast.Name(n.target.id, ast.Load()) if isinstance(n.target, ast.Name) else n.target, qui)
        self._metti(n.target, self._due(type(n.op), vecchio, self.vale(n.value, qui)), qui)

    def _metti(self, t, v, qui):
        if isinstance(t, ast.Name):
            (self.mondo if t.id in qui.get("__globali__", ()) else qui)[t.id] = _misura(v)
        elif isinstance(t, (ast.Tuple, ast.List)):
            vv = list(v)
            if len(vv) != len(t.elts):
                raise ValueError("i valori non sono tanti quanti i nomi")
            for x, y in zip(t.elts, vv):
                self._metti(x, y, qui)
        elif isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Slice):
            dove = self.vale(t.value, qui)
            if not isinstance(dove, (list, dict)):
                raise Fermo("li' non si puo' scrivere")
            chiave = self.vale(t.slice, qui)
            self._costa(chiave)
            dove[chiave] = _misura(v)
            _misura(dove)
        else:
            self._mai(t, qui)

    def i_Global(self, n, qui):
        qui["__globali__"] = {*qui.get("__globali__", ()), *n.names}

    def i_If(self, n, qui):
        self.corpo(n.body if self.vale(n.test, qui) else n.orelse, qui)

    def _cicla(self, n, qui) -> bool:
        try:
            self.corpo(n.body, qui)
        except _Continua:
            pass
        except _Esce:
            return False
        return True

    def i_For(self, n, qui):
        for v in list(self.vale(n.iter, qui)):
            self._metti(n.target, v, qui)
            if not self._cicla(n, qui):
                return
        self.corpo(n.orelse, qui)

    def i_While(self, n, qui):
        while self.vale(n.test, qui):
            self._passo()
            if not self._cicla(n, qui):
                return
        self.corpo(n.orelse, qui)

    def i_Try(self, n, qui):
        try:
            self.corpo(n.body, qui)
        except (Fermo, _Ritorna, _Esce, _Continua):
            raise
        except Exception as exc:  # noqa: BLE001 - solo gli errori che il programmino dice di aspettarsi
            for h in n.handlers:
                nomi = [h.type] if isinstance(h.type, ast.Name) else h.type.elts if isinstance(h.type, ast.Tuple) else []
                if h.type is None or any(isinstance(x, ast.Name) and isinstance(exc, _ERRORI.get(x.id, ())) for x in nomi):
                    if h.name:
                        qui[h.name] = str(exc)[:200]
                    self.corpo(h.body, qui)
                    break
            else:
                raise
        else:
            self.corpo(n.orelse, qui)
        self.corpo(n.finalbody, qui)

    # ---- i valori
    def vale(self, n, qui: dict):
        self._passo()
        self.fondo += 1
        if self.fondo > 400:
            raise Fermo("troppe cose una dentro l'altra")
        try:
            return getattr(self, "v_" + type(n).__name__, self._mai)(n, qui)
        finally:
            self.fondo -= 1

    def v_Constant(self, n, qui):
        if not isinstance(n.value, (int, float, str, bool, type(None))):
            raise Fermo("un valore che non serve ai conti")
        return _misura(n.value)

    def v_Name(self, n, qui):
        for dove in (qui, *qui.get("__sopra__", ()), self.mondo):
            if n.id in dove and not n.id.startswith("__"):
                return dove[n.id]
        if n.id in self.tipi:
            return self.tipi[n.id]
        if n.id in self.sue:
            return self.sue[n.id]
        raise Fermo(f"«{n.id}» non esiste: usa solo i dati e le funzioni dell'elenco")

    def _due(self, op, a, b):
        if op is ast.Mult and (isinstance(a, (str, list, tuple)) or isinstance(b, (str, list, tuple))):
            quante = a if isinstance(a, int) else b if isinstance(b, int) else 0
            if max(0, quante) * max(len(x) for x in (a, b) if isinstance(x, (str, list, tuple))) > GRANDE:
                raise Fermo("qualcosa e' diventato troppo grande")
        if isinstance(a, (str, list, tuple, set)) or isinstance(b, (str, list, tuple, set)):
            self._costa(a, b)
        if op is ast.Mod and isinstance(a, str) or op is ast.Pow and (abs(b) > 12 or abs(a) > 1e9):
            raise Fermo("questo calcolo non si fa qui")
        return _misura(_DUE[op](a, b))

    def v_BinOp(self, n, qui):
        if type(n.op) not in _DUE:
            self._mai(n.op, qui)
        return self._due(type(n.op), self.vale(n.left, qui), self.vale(n.right, qui))

    def v_UnaryOp(self, n, qui):
        v = self.vale(n.operand, qui)
        return not v if isinstance(n.op, ast.Not) else -v if isinstance(n.op, ast.USub) else +v

    def v_BoolOp(self, n, qui):
        v = None
        for x in n.values:
            v = self.vale(x, qui)
            if bool(v) is isinstance(n.op, ast.Or):
                return v
        return v

    def v_Compare(self, n, qui):
        a = self.vale(n.left, qui)
        for op, x in zip(n.ops, n.comparators):
            b = self.vale(x, qui)
            if isinstance(a, (list, tuple, dict, set)) or isinstance(b, (str, list, tuple)) or isinstance(b, (dict, set)) and not isinstance(op, (ast.In, ast.NotIn)):
                self._costa(a, b)
            if not _CONFRONTI[type(op)](a, b):
                return False
            a = b
        return True

    def v_IfExp(self, n, qui):
        return self.vale(n.body if self.vale(n.test, qui) else n.orelse, qui)

    def v_List(self, n, qui):
        return _misura([y for x in n.elts for y in (list(self.vale(x.value, qui)) if isinstance(x, ast.Starred) else [self.vale(x, qui)])])

    def v_Tuple(self, n, qui):
        return tuple(self.v_List(n, qui))

    def v_Set(self, n, qui):
        fuori = self.v_List(n, qui)
        self._costa(fuori)
        return set(fuori)

    def v_Dict(self, n, qui):
        fuori = {}
        for k, v in zip(n.keys, n.values):
            if k is None:
                fuori.update(self.vale(v, qui))
            else:
                chiave = self.vale(k, qui)
                self._costa(chiave)
                fuori[chiave] = self.vale(v, qui)
        return _misura(fuori)

    def v_Subscript(self, n, qui):
        v = self.vale(n.value, qui)
        if not isinstance(v, (list, dict, str, tuple)):
            raise TypeError("li' dentro non si prende niente con le quadre")
        if isinstance(n.slice, ast.Slice):
            self.passi -= len(v) // 20
            return v[slice(*(self.vale(x, qui) if x else None for x in (n.slice.lower, n.slice.upper, n.slice.step)))]
        chiave = self.vale(n.slice, qui)
        self._costa(chiave)
        return v[chiave]

    def v_JoinedStr(self, n, qui):
        return _misura("".join(str(x.value) if isinstance(x, ast.Constant) else self._in_testo(x, qui) for x in n.values))

    def _in_testo(self, n, qui) -> str:
        come = self.v_JoinedStr(n.format_spec, qui) if n.format_spec else ""
        if not re.fullmatch(r"[+,]?(?:\d{1,2})?,?(?:\.\d{1,2})?[fdg%s]?", come):
            raise Fermo("quel modo di scrivere i numeri non si usa qui")
        v = self.vale(n.value, qui)
        if isinstance(v, (list, dict, set, tuple)):
            raise Fermo("un testo si fa da un valore solo, non da una lista")
        return format(v if isinstance(v, (int, float, str)) else str(v), come)

    def v_Lambda(self, n, qui):
        return _Funzione([x.arg for x in n.args.args], [self.vale(d, qui) for d in n.args.defaults], [ast.Return(n.body)], qui)

    def _pieni(self, generatori, qui: dict):
        if not generatori:
            yield qui
            return
        g = generatori[0]
        for v in list(self.vale(g.iter, qui)):
            self._passo()
            self._metti(g.target, v, qui)
            if all(self.vale(c, qui) for c in g.ifs):
                yield from self._pieni(generatori[1:], qui)

    def _dentro(self, qui: dict) -> dict:
        return {"__sopra__": ({k: v for k, v in qui.items() if not k.startswith("__")}, *qui.get("__sopra__", ()))}

    def v_ListComp(self, n, qui):
        fuori = []
        for q in self._pieni(n.generators, self._dentro(qui)):
            fuori.append(self.vale(n.elt, q))
            _misura(fuori)
        return fuori

    v_GeneratorExp = v_ListComp

    def v_SetComp(self, n, qui):
        fuori = self.v_ListComp(n, qui)
        self._costa(fuori)
        return set(fuori)

    def v_DictComp(self, n, qui):
        fuori = {}
        for q in self._pieni(n.generators, self._dentro(qui)):
            chiave = self.vale(n.key, q)
            self._costa(chiave)
            fuori[chiave] = self.vale(n.value, q)
        return _misura(fuori)

    def v_Attribute(self, n, qui):
        v = self.vale(n.value, qui)
        for t, quali in _CAMPI.items():
            if isinstance(v, t) and n.attr in quali:
                return getattr(v, n.attr)
        raise Fermo(f"«.{n.attr}» non si puo' usare qui")

    def v_Call(self, n, qui):
        a = [y for x in n.args for y in (list(self.vale(x.value, qui)) if isinstance(x, ast.Starred) else [self.vale(x, qui)])]
        k = {x.arg: self.vale(x.value, qui) for x in n.keywords if x.arg} if all(x.arg for x in n.keywords) else self._no("**")
        if isinstance(n.func, ast.Attribute):
            v = self.vale(n.func.value, qui)
            for t, quali in _METODI.items():
                if isinstance(v, t) and n.func.attr in quali:
                    if isinstance(v, Riga) and n.func.attr == "get" and a and isinstance(a[0], str) and a[0] not in v:
                        raise Fermo(f"la colonna {a[0]!r} in quel foglio non c'e'. Ci sono: {', '.join(map(repr, v))}")
                    self._costa(*a, *([v] if n.func.attr in _GUARDANO_TUTTO else []))
                    if n.func.attr == "sort":
                        v.sort(**self._chiave(k))
                        return None
                    if n.func.attr == "join":
                        a = [list(a[0])]
                    if n.func.attr == "replace" and len(a) > 1 and len(str(v)) * (len(str(a[1])) + 1) > GRANDE * 4:
                        self._no("replace")
                    return _misura(getattr(v, n.func.attr)(*a, **k))
            raise Fermo(f"«.{n.func.attr}()» non si puo' usare qui")
        return _misura(self._chiama(self.vale(n.func, qui), a, k))


class _Funzione:
    def __init__(self, nomi, fissi, corpo, dove):
        self.nomi, self.fissi, self.corpo, self.dove = nomi, fissi, corpo, dove

    def chiama(self, giro: _Giro, a: list, k: dict):
        if len(a) > len(self.nomi) or set(k) - set(self.nomi):
            raise TypeError("i parametri non sono quelli della funzione")
        qui = {"__sopra__": (self.dove, *self.dove.get("__sopra__", ()))}
        if self.fissi:
            qui.update(zip(self.nomi[-len(self.fissi):], self.fissi))
        qui.update(zip(self.nomi, a))
        qui.update(k)
        if any(x not in qui for x in self.nomi):
            raise TypeError("manca un parametro")
        giro.profonde = getattr(giro, "profonde", 0) + 1
        if giro.profonde > FONDO:
            raise Fermo("troppe funzioni una dentro l'altra")
        try:
            giro.corpo(self.corpo, qui)
        except _Ritorna as r:
            return r.v
        finally:
            giro.profonde -= 1
        return None


def esegui(codice: str, nomi: dict, passi: int = PASSI) -> dict:
    """I nomi che ci sono alla fine. Fermo = non si puo', col perche'."""
    if len(codice) > 12_000:
        raise Fermo("il programma e' troppo lungo")
    try:
        albero = ast.parse(codice)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise Fermo(f"non si legge: {type(exc).__name__} alla riga {getattr(exc, 'lineno', '?')}") from exc
    giro = _Giro(nomi, passi)
    try:
        giro.corpo(albero.body, giro.mondo)
    except (_Ritorna, _Esce, _Continua) as exc:
        raise Fermo("«return», «break» o «continue» fuori posto") from exc
    except Fermo:
        raise
    except RecursionError as exc:
        raise Fermo("troppe cose una dentro l'altra") from exc
    except Exception as exc:  # noqa: BLE001 - l'errore e' del programmino: torna a chi l'ha scritto
        raise Fermo(f"{type(exc).__name__}: {str(exc)[:160]}") from exc
    return {k: v for k, v in giro.mondo.items() if not k.startswith("__")}
