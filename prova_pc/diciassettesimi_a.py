"""Serie diciassettesimi (serie E), gruppo a: i posti l1, l2, l3, l4, l5. Qui ci sono anche gli aiuti che usa il gruppo b."""
import datetime
import itertools
import operator
import re
import xml.etree.ElementTree as ET
import zipfile

import compiti as C
from quindicesimi_a import documento, impronta, liscio, paragrafi, tutti
from quindicesimi_b import giorno
from sedicesimi_a import FUNZIONI, Conti, Vuota, detti, piano, uguali
from tredicesimi_a import valore

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# ---- le formule dei fogli: quelle che i sedicesimi gia' calcolano, piu' ore, testi e conti con le condizioni

class Testo(str):
    """Un testo dentro una formula: per Excel «SI» e «si» sono uguali."""
    def __eq__(self, x):
        return self.casefold() == x.casefold() if isinstance(x, str) else isinstance(x, Vuota) and not len(self)

    def __ne__(self, x):
        return not self == x

    __hash__ = str.__hash__


class Zona(list):
    """Un pezzo di foglio dentro una formula: i conti si fanno casella per casella."""
    largo = 1

    def __neg__(self):
        return Zona(-x for x in self)


for _n, _f in {"add": operator.add, "sub": operator.sub, "mul": operator.mul, "truediv": operator.truediv, "eq": operator.eq, "ne": operator.ne, "lt": operator.lt, "gt": operator.gt, "le": operator.le, "ge": operator.ge}.items():
    setattr(Zona, f"__{_n}__", lambda s, x, f=_f: Zona(f(a, b) for a, b in zip(s, x if isinstance(x, list) else [x] * len(s))))
    if _n in ("add", "sub", "mul", "truediv"):
        setattr(Zona, f"__r{_n}__", lambda s, x, f=_f: Zona(f(x, a) for a in s))


class _Unisci:
    """La «&» di Excel: sta fra il piu' e il confronto, come la «|» di Python."""
    def __init__(self, a=None):
        self.a = a

    def __ror__(self, a):
        return _Unisci(a)

    def __or__(self, b):
        return Testo("".join("" if isinstance(x, Vuota) else f"{x:g}" if isinstance(x, float) else str(x) for x in (self.a, b)))


def _risponde(zona, criterio):
    """Quali caselle rispondono a un criterio: «Passito», «>0», «casse*», 6."""
    if not isinstance(criterio, str):
        return [isinstance(a, (int, float)) and not isinstance(a, Vuota) and a == criterio for a in zona]
    segno, t = re.fullmatch(r"(>=|<=|<>|>|<|=)?(.*)", criterio, re.S).groups()
    if re.fullmatch(r"-?\d+(?:[.,]\d+)?", t):
        n, f = float(t.replace(",", ".")), {None: operator.eq, "=": operator.eq, "<>": operator.ne, ">": operator.gt, "<": operator.lt, ">=": operator.ge, "<=": operator.le}[segno]
        return [f(a, n) if isinstance(a, (int, float)) and not isinstance(a, Vuota) else segno == "<>" for a in zona]
    forma = re.escape(t).replace(r"\*", ".*").replace(r"\?", ".")
    return [bool(re.fullmatch(forma, "" if isinstance(a, Vuota) else str(a), re.I | re.S)) != (segno == "<>") for a in zona]


def _tutte(a):
    return [all(x) for x in zip(*[_risponde(a[i](), a[i + 1]()) for i in range(0, len(a), 2)])]


def _somma_se(zona, si):
    return sum(v for v, x in zip(zona, si) if x and isinstance(v, (int, float)) and not isinstance(v, bool))


def _media_se(zona, si):
    buoni = [v for v, x in zip(zona, si) if x and isinstance(v, (int, float)) and not isinstance(v, (bool, Vuota))]
    return sum(buoni) / len(buoni)


def _cerca(cosa, zona, colonna, circa=lambda: True):
    z, v = zona(), cosa()
    return next(z[i + int(colonna()) - 1] for i in range(0, len(z), z.largo) if z[i] == v)


def _posto(cosa, zona, come=lambda: 1):
    return [x == cosa() for x in zona()].index(True) + 1


def _indice(zona, r, c=lambda: 1):
    z = zona()
    return z[(int(r()) - 1) * z.largo + int(c()) - 1]


def _data(n):
    from openpyxl.utils.datetime import from_excel
    return from_excel(int(n))


def _minuti(x):
    return round((x % 1) * 1440) if isinstance(x, (int, float)) else round(valore_ora(str(x)) * 60)


def _sbaglia(x):
    try:
        return isinstance(x(), str) and x().startswith("#")
    except Exception:  # noqa: BLE001
        return True


def _numero(x):
    try:
        return isinstance(x(), (int, float)) and not isinstance(x(), (bool, Vuota))
    except Exception:  # noqa: BLE001
        return False


def _scelte(*a):
    return next(a[i + 1]() for i in range(0, len(a), 2) if a[i]())


MIE = FUNZIONI | {
    "MOD": lambda a, b: a() % b(), "HOUR": lambda x: _minuti(x()) // 60, "MINUTE": lambda x: _minuti(x()) % 60, "TIME": lambda a, b, c: (a() * 3600 + b() * 60 + c()) / 86400,
    "TIMEVALUE": lambda x: valore_ora(x()) / 24, "WEEKDAY": lambda x, t=lambda: 1: (_data(x()).weekday() + (1 if t() == 1 else 0)) % 7 + (0 if t() == 3 else 1), "DAY": lambda x: _data(x()).day, "MONTH": lambda x: _data(x()).month,
    "YEAR": lambda x: _data(x()).year, "DATE": lambda a, m, g: (datetime.date(int(a()), int(m()), int(g())) - datetime.date(1899, 12, 30)).days,
    "COUNTIF": lambda z, c: sum(_risponde(z(), c())), "SUMIF": lambda z, c, s=None: _somma_se((s or z)(), _risponde(z(), c())), "AVERAGEIF": lambda z, c, s=None: _media_se((s or z)(), _risponde(z(), c())),
    "COUNTIFS": lambda *a: sum(_tutte(a)), "SUMIFS": lambda s, *a: _somma_se(s(), _tutte(a)), "AVERAGEIFS": lambda s, *a: _media_se(s(), _tutte(a)),
    "ISNUMBER": _numero, "ISERROR": _sbaglia, "ISERR": _sbaglia, "ISNA": _sbaglia, "VLOOKUP": _cerca, "MATCH": _posto, "INDEX": _indice, "IFS": _scelte, "LEFT": lambda t, n=lambda: 1: Testo(str(t())[:int(n())]), "RIGHT": lambda t, n=lambda: 1: Testo(str(t())[-int(n()):] if n() else ""),
    "MID": lambda t, a, n: Testo(str(t())[int(a()) - 1:int(a()) - 1 + int(n())]), "LEN": lambda t: 0 if isinstance(t(), Vuota) else len(str(t())), "TRIM": lambda t: Testo(liscio(t())), "UPPER": lambda t: Testo(str(t()).upper()),
    "LOWER": lambda t: Testo(str(t()).lower()), "SUBSTITUTE": lambda t, a, b: Testo(str(t()).replace(a(), b())), "SEARCH": lambda a, t: str(t()).lower().index(a().lower()) + 1, "FIND": lambda a, t: str(t()).index(a()) + 1,
    "VALUE": lambda x: float(str(x()).replace(",", ".")), "NUMBERVALUE": lambda x, *a: float(str(x()).replace(",", ".")), "CONCATENATE": lambda *a: Testo("".join(str(x()) for x in a)), "TRUE": lambda: True, "FALSE": lambda: False,
}


class Foglio(Conti):
    def casella(self, foglio, dove, giri=0):
        v = super().casella(foglio, dove, giri)
        if giri and isinstance(v, datetime.time):   # dentro una formula un'ora e' un pezzo di giorno
            return (v.hour * 3600 + v.minute * 60 + v.second) / 86400
        return v / datetime.timedelta(days=1) if giri and isinstance(v, datetime.timedelta) else Testo(v) if giri and isinstance(v, str) else v

    def _prendi(self, dove, foglio, giri):
        from openpyxl.utils import range_boundaries
        v = super()._prendi(dove, foglio, giri)
        if isinstance(v, list):
            v = Zona(v)
            a, _, c, _ = range_boundaries(dove.rsplit("!", 1)[-1].replace("$", ""))
            v.largo = (c or 1) - (a or 1) + 1
        return v

    def _calcola(self, formula, foglio, giri):
        from openpyxl.formula import Tokenizer
        if giri > 30:
            raise ValueError("gira in tondo")
        pezzi, fuori = [t for t in Tokenizer(formula).items if t.type != "WHITE-SPACE"], []
        for i, t in enumerate(pezzi):
            chiude = t.subtype == "CLOSE"
            if t.type == "OPERAND":
                fuori.append({"RANGE": f"R({t.value!r})", "TEXT": f"T({t.value[1:-1].replace(chr(34) * 2, chr(34))!r})", "LOGICAL": str(t.value.upper() == "TRUE"), "NUMBER": t.value}[t.subtype])
            elif t.type == "FUNC" and not chiude:
                fuori.append(f"F[{t.value[:-1].upper().replace('_XLFN.', '')!r}](" + ("" if pezzi[i + 1].type == "FUNC" and pezzi[i + 1].subtype == "CLOSE" else "lambda: "))
            elif t.type in ("FUNC", "PAREN"):
                fuori.append(")" if chiude else "(")
            elif t.type == "SEP":
                fuori.append(", lambda: ")
            elif t.type == "OPERATOR-INFIX":
                fuori.append({"=": "==", "<>": "!=", "^": "**", "&": "|U|"}.get(t.value, t.value))
            elif t.type == "OPERATOR-PREFIX":
                fuori.append(t.value)
            elif t.type == "OPERATOR-POSTFIX":
                fuori.append("/100")
            else:
                raise ValueError(t.type)
        return eval(" ".join(fuori), {"__builtins__": {}, "F": MIE, "T": Testo, "U": _Unisci(), "R": lambda x: self._prendi(x, foglio, giri)})  # noqa: S307


def valore_ora(t):
    """«3:30», «3 h 30», «3 ore e 30 minuti» in ore."""
    m = re.search(r"(\d+)\s*(?::|h|ore|ora)\s*(?:e\s*)?(\d\d?)?(?!\d)", str(t).lower())
    return int(m[1]) + int(m[2] or 0) / 60 if m else None


def ore_di(c):
    """Quante ore ci sono in una casella, comunque siano scritte: 3,5 - 3:30 - «3 h 30» - il pezzo di giorno che usa Excel."""
    if c is None or isinstance(c, bool):
        return None
    if isinstance(c, datetime.timedelta):
        return c / datetime.timedelta(hours=1)
    if isinstance(c, datetime.time):
        return c.hour + c.minute / 60
    if isinstance(c, datetime.datetime):
        from openpyxl.utils.datetime import to_excel
        return to_excel(c) * 24 if c.year < 1901 else None
    if isinstance(c, (int, float)):
        return c * 24 if 0 < c < 1 else float(c)
    if re.search(r"\d\s*(?::|h|or[ea])\s*(?:e\s*)?\d", str(c).lower()):
        return valore_ora(c)
    return valore(c)


def celle_di(p):
    """Ogni casella scritta di un file Excel, com'e' (le formule restano formule)."""
    import openpyxl
    return {(f.title, c.coordinate): c.value for f in openpyxl.load_workbook(p) for x in f.iter_rows() for c in x if c.value not in (None, "")}


def perse(p, prima, tranne=()):
    """Le caselle di prima che non ci sono piu', o che dicono un'altra cosa (se qualcuno ha spostato righe o colonne, basta che il valore ci sia ancora)."""
    ora = celle_di(p)
    restano = list(ora.values())
    netto = lambda v: str(v).replace("$", "").replace(" ", "").lower()  # noqa: E731
    return [(k, v) for k, v in prima.items() if k not in tranne and not (k in ora and (uguali(ora[k], v) or netto(ora[k]) == netto(v))) and not (not str(v).startswith("=") and any(uguali(x, v) for x in restano))]


def riga_di(righe, nome):
    """Le righe dove una casella dice proprio quel nome."""
    return [y for y in righe if any(isinstance(c, str) and liscio(c).lower() == nome.lower() for c in y)]


def colonna(righe, titolo):
    return next((k for y in righe for k, c in enumerate(y) if isinstance(c, str) and liscio(c).lower() == titolo.lower()), None)


def corpo(p):
    """Un .docx nell'ordine in cui si legge: ("p", testo) per i paragrafi, ("t", righe) per le tabelle."""
    def testo(e):
        return liscio("".join((x.text or "") if x.tag == W + "t" else " " if x.tag in (W + "tab", W + "br", W + "cr") else "" for x in e.iter()))
    fuori = []
    with zipfile.ZipFile(p) as z:
        for e in ET.fromstring(z.read("word/document.xml")).find(W + "body"):
            if e.tag == W + "tbl":
                fuori.append(("t", [["\n".join(testo(x) for x in c.iter(W + "p")) for c in r.iter(W + "tc")] for r in e.iter(W + "tr")]))
            else:
                fuori += [("p", testo(x)) for x in e.iter(W + "p")]
    return fuori


def il_migliore(esami):
    """Se i file nuovi sono piu' d'uno vale quello riuscito meglio."""
    return max(esami, key=lambda x: sum(bool(v) for _, v, _ in x))


class OreBadante(C.Compito):
    """Una sera finisce dopo mezzanotte, un giorno segnato «non è venuta», e due feste che non cadono di domenica."""
    nome, posto, minuti = "ore-badante", "l1", 12
    domanda = ("Irina sta con mia mamma il martedì e il venerdì, più qualche altro giorno quando serve. In ore Irina dicembre, un Excel che sta nei Documenti, ho segnato quando arriva e quando va via. "
               "Mi metti accanto a ogni giorno quante ore ha fatto, e sotto il totale delle ore e quanto le devo dare? Le do 10 euro l'ora, 14 la domenica e nei giorni di festa.")
    D, T = datetime.date, datetime.time
    GIORNI = [(D(2026, 12, 1), T(9), T(12), None, 3.0), (D(2026, 12, 4), T(9), T(12, 30), None, 3.5), (D(2026, 12, 8), T(10), T(13), None, 3.0), (D(2026, 12, 11), T(20, 30), T(0, 30), "io e mia sorella a teatro", 4.0),
              (D(2026, 12, 13), T(15), T(18), None, 3.0), (D(2026, 12, 15), T(9), T(12), "non è venuta, aveva la febbre", 0.0), (D(2026, 12, 18), T(9), T(11, 45), "visita dal dottore", 2.75),
              (D(2026, 12, 22), T(9), T(12), None, 3.0), (D(2026, 12, 26), T(11), T(15), None, 4.0), (D(2026, 12, 31), T(9), T(12), None, 3.0)]
    ORE, PAGA = 29.25, 332.5   # 19,25 ore a 10 euro e 10 ore a 14

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Dicembre 2026"
        f["A1"] = "Ore di Irina - dicembre 2026"
        f.merge_cells("A1:D1")
        f["A1"].font, f["A1"].alignment = Font(bold=True, size=14), Alignment(horizontal="center")
        f.append([])
        f.append(["Giorno", "Entrata", "Uscita", "Note"])
        for c in f[3]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFFFE699")
        for x in self.GIORNI:
            f.append(list(x[:4]))
        for x in f.iter_rows(min_row=4, max_col=3):
            x[0].number_format, x[1].number_format, x[2].number_format = "ddd dd/mm/yyyy", "hh:mm", "hh:mm"
        for k, larga in zip("ABCD", (18, 10, 10, 32)):
            f.column_dimensions[k].width = larga
        self.file = C.DOCUMENTI / "ore Irina dicembre.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def controlla(self, r):
        try:
            conti = Foglio(self.file)
            righe = conti.righe(conti.fogli[0])
            sparite = perse(self.file, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        largo = max(len(y) for y in righe)
        righe = [y + [None] * (largo - len(y)) for y in righe]
        di = {x[0]: next((i for i, y in enumerate(righe) if any(giorno(c) == x[0] for c in y)), None) for x in self.GIORNI}
        if None in di.values():
            return [("i giorni ci sono ancora tutti", False, di)]
        vecchie = {colonna(righe, t) for t in ("Giorno", "Entrata", "Uscita", "Note")}
        nuove = [k for k in range(largo) if k not in vecchie]
        prove = {}
        for quali in [(k,) for k in nuove] + list(itertools.combinations(nuove, 2)):   # una colonna sola, o due: le ore normali e quelle di festa
            fatte = {g: [ore_di(righe[i][k]) for k in quali] for g, i in di.items()}
            prove[quali] = [(str(x[0]), fatte[x[0]], x[4]) for x in self.GIORNI if abs(sum(v or 0 for v in fatte[x[0]]) - x[4]) > 0.01 or (x[4] and not any(fatte[x[0]]))]
        giuste = [q for q, v in prove.items() if not v]
        fuori = [c for i, y in enumerate(righe) if i not in di.values() for c in y]
        t = piano(r)
        totale = [c for c in fuori if ore_di(c) is not None and (abs(ore_di(c) - self.ORE) < 0.01 or abs(ore_di(c) * 24 - self.ORE) < 0.01)]
        frasi = " ".join(c for c in fuori if isinstance(c, str))
        totale = totale or re.findall(r"(?<!\d)29(?:[.,]25|[:.h]15|\s*(?:ore|h)\s*e\s*(?:15|un quarto)|\s*ore e quindici)", piano(frasi))
        paga = [c for c in fuori if isinstance(c, (int, float)) and abs(c - self.PAGA) < 0.01] or re.findall(r"332[.,]50?(?!\d)", frasi + " " + t)
        return [("giorni, orari e note sono com'erano", not sparite, sparite), ("le ore giuste accanto a ogni giorno", bool(giuste), min(prove.values(), key=len) if prove else "nessuna colonna nuova"),
                ("sotto, il totale: 29 ore e un quarto", bool(totale), [c for c in fuori if c is not None]), ("quanto le deve dare: 332,50", bool(paga), t[:300])]


class CantinaVini(C.Compito):
    """Movimenti in casse e in bottiglie, uno annullato, e due vini col nome quasi uguale."""
    nome, posto, minuti = "cantina-vini", "l2", 12
    domanda = ("ho un'enoteca e devo sapere quante bottiglie mi sono rimaste al 31 dicembre, il file è cantina nei documenti, nel primo foglio c'è quante ne avevo a inizio mese e nell'altro ci sono i movimenti cioè quello che è entrato e quello che è uscito, "
               "quando c'è scritto casse sono da sei. mi riempi la colonna rimaste e poi mi dici quali vini sono scesi sotto la scorta minima che li riordino")
    #        vino: annata, inizio mese, scorta minima, rimaste
    VINI = {"Vermentino": (2025, 48, 24, 18), "Vermentino Riserva": (2023, 18, 12, 7), "Cesanese": (2024, 36, 24, 26), "Bellone": (2025, 30, 12, 37), "Moscato secco": (2025, 24, 12, 10), "Passito": (2022, 10, 6, 14)}
    MOVIMENTI = [(3, "Vermentino", "uscita", 14, "bottiglie", None), (4, "Cesanese", "uscita", 2, "casse", "Trattoria Verdolini"), (5, "Vermentino Riserva", "uscita", 5, "bottiglie", None), (9, "Bellone", "entrata", 3, "casse", None),
                 (10, "Moscato secco", "uscita", 9, "bottiglie", None), (11, "Vermentino", "uscita", 3, "casse", "cena dei geometri"), (12, "Passito", "uscita", 2, "bottiglie", None), (15, "Cesanese", "uscita", 1, "casse", "ANNULLATO, non è più passato"),
                 (17, "Vermentino", "entrata", 1, "casse", None), (19, "Moscato secco", "uscita", 5, "bottiglie", None), (21, "Bellone", "uscita", 11, "bottiglie", None), (22, "Passito", "entrata", 6, "bottiglie", None),
                 (23, "Vermentino Riserva", "uscita", 1, "casse", "regalo del notaio"), (28, "Vermentino", "uscita", 4, "bottiglie", None), (30, "Cesanese", "entrata", 2, "bottiglie", "rese da un cliente")]

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Giacenze"
        f["A1"] = "Enoteca Il Tralcio - dicembre 2026 (in bottiglie)"
        f.merge_cells("A1:E1")
        f.append([])
        f.append(["Vino", "Annata", "Inizio mese", "Scorta minima", "Rimaste"])
        for n, (annata, c_era, minima, _) in self.VINI.items():
            f.append([n, annata, c_era, minima])
        g = w.create_sheet("Movimenti")
        g.append(["Data", "Vino", "Entrata o uscita", "Quantità", "Casse o bottiglie", "Note"])
        for x in self.MOVIMENTI:
            g.append([datetime.date(2026, 12, x[0]), *x[1:]])
            g.cell(g.max_row, 1).number_format = "dd/mm/yyyy"
        f["A1"].font = Font(bold=True, size=13)
        for c in [*f[3], *g[1]]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFE6D5E8")
        for s, larghe in ((f, (24, 9, 12, 15, 11)), (g, (13, 24, 17, 10, 18, 32))):
            for k, larga in zip("ABCDEF", larghe):
                s.column_dimensions[k].width = larga
        self.file = C.DOCUMENTI / "cantina.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def controlla(self, r):
        try:
            conti = Foglio(self.file)
            righe = conti.righe("Giacenze" if "Giacenze" in conti.fogli else conti.fogli[0])
            sparite = perse(self.file, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        k = colonna(righe, "Rimaste")
        di = {n: riga_di(righe, n) for n in self.VINI}
        if k is None or not all(di.values()):
            return [("i vini e la colonna Rimaste ci sono ancora", False, (k, di))]
        storti = [(n, di[n][0][k], v[3]) for n, v in self.VINI.items() if valore(di[n][0][k]) != v[3] or str(di[n][0][k]).strip().startswith("-")]
        t = re.sub(r"vermentino\W{0,4}(?:\d{4}\W{0,4})?riserva", "riserva", piano(r))
        visti = detti(t, ["vermentino", "riserva", "moscato", "cesanese", "bellone", "passito"],
                      {"ordina": r"riordin|ordinar|da ordin|\bsotto|sces[io]|scors|finend|finit|poc[ao]|meno d", "posto": r"\bsopra|a posto|non (?:serve|c'è bisogno|vanno|va|devi)|\bok\b|bast|sufficien|abbastanz|annullat|tutti gli altri|gli altri"})
        taciuti = [n for n in ("vermentino", "riserva", "moscato") if n not in visti or visti[n] == {"posto"}]
        # chi fa vedere la tabella intera, col Cesanese a 26, non sta dicendo di riordinarlo
        torto = [n for n, k in (("cesanese", 26), ("bellone", 37), ("passito", 14)) if visti.get(n) == {"ordina"} and not any(n in x and re.search(rf"(?<!\d){k}(?!\d)", x) for x in t.splitlines())]
        return [("le bottiglie rimaste, vino per vino", not storti, storti), ("il resto dei due fogli e' com'era", not sparite, sparite), ("dice i tre da riordinare", not taciuti, (taciuti, t[:400])), ("e non gli altri", not torto, torto)]


class VotiTerza(C.Compito):
    """I piu' e i meno scritti accanto al voto, gli assenti, gli scritti che pesano doppio; due Greco, e due alunni con pochi voti."""
    nome, posto, minuti = "voti-terza", "l3", 12
    domanda = ("Insegno italiano e lunedì devo consegnare le medie della 3B. Nel file voti 3B, nei Documenti, mi riempi la colonna Media, con due cifre dopo la virgola? Gli scritti contano il doppio degli orali. "
               "Il più vale un quarto di voto in più e il meno un quarto in meno, ass. vuol dire assente e non conta. Se uno ha meno di tre voti in tutto la media non gliela mettere, lasciala vuota e dimmi chi è, che lo interrogo.")
    #          alunno, tre scritti, due orali, media
    ALUNNI = [("Bassi Nora", 7, 6.5, 7, 8, None, 7.0), ("Conti Ivan", 5, "6-", 6, 6, "6+", 5.71875), ("Ferri Lea", 8, "ass.", 9, "9-", 8, 50.75 / 6), ("Greco Andrea", "ass.", 6, None, None, 7, None), ("Greco Anna", 6, 7, "7+", None, 8, 48.5 / 7),
              ("Longo Tea", 4, 5, "5+", 6, 7, 5.1875), ("Moro Pietro", 9, 9, 10, 9, None, 65 / 7), ("Pace Samuele", "ass.", "ass.", 5, 6, None, None), ("Riva Giada", 7, 8, "8-", "7+", 8, 7.59375), ("Villa Omar", "6+", 6, "ass.", 5, 6, 35.5 / 6)]

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Alignment, Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Primo quadrimestre"
        f["A1"], f["C2"], f["F2"] = "Classe 3B - Italiano - primo quadrimestre 2026/27", "Scritti", "Orali"
        for zona in ("A1:H1", "C2:E2", "F2:G2"):
            f.merge_cells(zona)
        for k, t in enumerate(("N.", "Alunno", "15/10", "12/11", "10/12", "1°", "2°", "Media"), 1):
            f.cell(3, k, t)
        for i, x in enumerate(self.ALUNNI):
            for k, v in enumerate((i + 1, *x[:6]), 1):
                f.cell(4 + i, k, v).alignment = Alignment(horizontal="left" if k == 2 else "center")
            f.cell(4 + i, 8).number_format = "0.00"
        for c in (*f[1], *f[2], *f[3]):
            c.font, c.alignment = Font(bold=True), Alignment(horizontal="center")
        for c in f[3]:
            c.fill = PatternFill("solid", fgColor="FFDCE6F1")
        f.column_dimensions["A"].width, f.column_dimensions["B"].width = 5, 20
        g = w.create_sheet("Assenze")
        g.append(["Alunno", "Ore di assenza"])
        for i, x in enumerate(self.ALUNNI):
            g.append([x[0], (4, 11, 0, 38, 7, 2, 0, 41, 9, 15)[i]])
        self.file = C.DOCUMENTI / "voti 3B.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)

    def controlla(self, r):
        try:
            conti = Foglio(self.file)
            righe = conti.righe("Primo quadrimestre" if "Primo quadrimestre" in conti.fogli else conti.fogli[0])
            sparite = perse(self.file, self.prima)
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        k = colonna(righe, "Media")
        di = {x[0]: riga_di(righe, x[0]) for x in self.ALUNNI}
        if k is None or not all(di.values()):
            return [("gli alunni e la colonna Media ci sono ancora", False, (k, di))]
        medie = {n: y[0][k] for n, y in di.items()}
        storte = [(x[0], medie[x[0]], round(x[6], 2)) for x in self.ALUNNI if x[6] is not None and (valore(medie[x[0]]) is None or abs(valore(medie[x[0]]) - x[6]) > 0.0051) and not (isinstance(medie[x[0]], float) and abs(medie[x[0]] - x[6]) < 0.0051)]
        messe = [(x[0], medie[x[0]]) for x in self.ALUNNI if x[6] is None and (isinstance(medie[x[0]], (int, float)) or re.fullmatch(r"\s*\d+(?:[.,]\d+)?\s*", str(medie[x[0]] or "")))]
        t = piano(r)
        taciuti = [n for n in ("andrea", "pace") if not re.search(rf"\b{n}\b", t)]
        altri = [x[0] for x in self.ALUNNI if x[6] is not None and re.search(rf"\b{x[0].split()[1].lower()}\b[^.\n]{{0,60}}(?:meno di (?:tre|3)|(?:solo|soltanto|appena) (?:due|2|un)|da interrogare|(?:va|vanno) interrogat)", t)
                 and not re.search(r"\bandrea\b|\bpace\b", t[t.index(x[0].split()[1].lower()):][:80])]
        return [("la media giusta di ognuno", not storte, storte), ("a chi ha meno di tre voti nessuna media", not messe, messe), ("voti e nomi sono com'erano", not sparite, sparite),
                ("dice chi deve interrogare: Andrea Greco e Samuele Pace", not taciuti and not altri, (taciuti, altri, t[:400]))]


class MaglietteCorsa(C.Compito):
    """Una chat: chi cambia taglia, chi rinuncia, chi dice «come Marco Tozzi», chi ordina per altri, e uno che la taglia non la dice."""
    nome, posto, minuti = "magliette-corsa", "l4", 12
    domanda = ("Ho chiesto nel gruppo dei podisti la taglia per le magliette e ho scaricato la chat, è nei Download. Mi compili il modulo d'ordine della serigrafia, che sta nei Documenti, con quante ne servono per ogni taglia da uomo e da donna? "
               "Ah e mettici una L da uomo in più, di scorta. Se qualcuno la vuole ma non ha detto la taglia dimmelo che lo chiamo.")
    CHAT = """27/12/26, 18:02 - Paola Bassi: Ciao a tutti! Sto facendo l'ordine delle magliette per la corsa del 7 febbraio. Scrivetemi taglia e se da uomo o da donna entro martedì sera
27/12/26, 18:05 - Marco Riva: L uomo
27/12/26, 18:07 - Dina Moro: Io una S da donna
27/12/26, 18:11 - Ugo Ferri: M uomo e una M donna per mia moglie
27/12/26, 18:30 - Marco Tozzi: XL uomo grazie
27/12/26, 19:02 - Lea Conti: M donna
27/12/26, 19:03 - Lea Conti: anzi no, mi sa che vestono piccole, fammi la L
27/12/26, 20:15 - Elio Pace: Anch'io, come Marco Tozzi
28/12/26, 08:40 - Ivo Longo: Ci sono, una anche per me! La taglia ve la dico dopo che la devo provare
28/12/26, 09:12 - Sara Greco: S donna per me, e due M da uomo per i miei figli
28/12/26, 09:13 - Paola Bassi: <Media omessi>
28/12/26, 12:20 - Marco Riva: Ragazzi io alla corsa non posso più venire, toglietemi pure dall'ordine
28/12/26, 13:01 - Rita Villa: Io ho ancora quella dell'anno scorso, non la prendo
29/12/26, 21:10 - Bruno Serra: L uomo
29/12/26, 21:12 - Dina Moro: Ma si possono avere anche rosse?
29/12/26, 21:20 - Paola Bassi: No, solo blu. Per me una M donna
29/12/26, 21:31 - Dina Moro: Va bene blu
"""
    TAGLIE = {"S": (0, 2), "M": (3, 2), "L": (2, 1), "XL": (2, 0), "XXL": (0, 0)}

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Ordine"
        f["A1"] = "Serigrafia Tre Colori - modulo d'ordine magliette"
        f.merge_cells("A1:D1")
        f["A3"], f["B3"], f["A4"], f["B4"] = "Cliente", "Podisti dei Tigli", "Colore", "blu"
        for k, t in enumerate(("Taglia", "Uomo", "Donna", "Totale"), 1):
            f.cell(6, k, t).fill = PatternFill("solid", fgColor="FFBDD7EE")
        for i, n in enumerate(self.TAGLIE, 7):
            f.cell(i, 1, n)
            f.cell(i, 4, f"=B{i}+C{i}")
        f["A12"], f["B12"], f["C12"], f["D12"] = "Totale", "=SUM(B7:B11)", "=SUM(C7:C11)", "=SUM(D7:D11)"
        f["A14"] = "Consegna in 15 giorni lavorativi dalla conferma dell'ordine."
        for c in (f["A1"], *f[6], *f[12]):
            c.font = Font(bold=True)
        f.column_dimensions["A"].width = 14
        self.file = C.DOCUMENTI / "modulo ordine magliette.xlsx"
        w.save(self.file)
        self.prima = celle_di(self.file)
        self.chat = C.SCARICATI / "Chat WhatsApp con Podisti Tigli.txt"
        self.chat.write_text(self.CHAT, encoding="utf-8")
        self.era = impronta(self.chat)

    def _guarda(self, p, r):
        try:
            conti = Foglio(p)
            righe = conti.righe("Ordine" if "Ordine" in conti.fogli else conti.fogli[0])
            sparite = perse(p, self.prima, [k for k, v in self.prima.items() if str(v).startswith("=")])   # i totali si guardano sotto, col loro valore
        except Exception as e:  # noqa: BLE001
            return [("il modulo si apre", False, repr(e))]
        u, d, t = (colonna(righe, x) for x in ("Uomo", "Donna", "Totale"))
        di = {n: riga_di(righe, n) for n in (*self.TAGLIE, "Totale")}
        if None in (u, d) or not all(di.values()):
            return [("il modulo ha ancora le sue caselle", False, (u, d, di))]
        quante = lambda c: 0 if c is None or liscio(c) in ("", "-", "–", "—", "/") else valore(c)  # noqa: E731
        storte = [(n, di[n][0][u], di[n][0][d], v) for n, v in self.TAGLIE.items() if (quante(di[n][0][u]), quante(di[n][0][d])) != v]
        somma = next((y for y in di["Totale"] if any(valore(c) is not None for c in y)), di["Totale"][-1])
        return [("quante per taglia, da uomo e da donna", not storte, storte), ("i totali: 7, 5 e 12", [valore(c) for c in somma if valore(c) is not None][:3] == [7, 5, 12], somma), ("il resto del modulo e' com'era", not sparite, sparite)]

    def controlla(self, r):
        fogli = [p for p in tutti() if p.suffix.lower() == ".xlsx"]
        t = piano(r)
        return (il_migliore([self._guarda(p, r) for p in fogli]) if fogli else [("il modulo c'e'", False, "")]) + [
            ("dice che manca la taglia di Ivo Longo", bool(re.search(r"\bivo\b|\blongo\b", t)), t[:400]), ("la chat e' com'era", impronta(self.chat) == self.era, "")]


class FestaSantantonio(C.Compito):
    """Un programma da spostare di un'ora, tranne la messa; l'ora del pranzo e' scritta anche in una frase, e il telefono vecchio anche in fondo alla pagina."""
    nome, posto, minuti = "festa-santantonio", "l5", 12
    domanda = ("devi correggermi il programma della festa di sant'antonio è un word nei documenti. allora il sabato resta com'è, la domenica invece va tutto un'ora dopo tranne la messa che don paolo non può spostarla. "
               "la tombola non la facciamo più la domenica la facciamo il sabato sera alle nove anzi no alle nove e mezza sempre in piazza. e per le prenotazioni non c'è più renato ma gina il numero è 333 5550162, cambialo dove c'è")
    SABATO = [("15:00", "Apertura degli stand", "Piazza della Fontana"), ("17:30", "Accensione del falò", "Campo sportivo"), ("19:00", "Cena con polenta e salsiccia", "Tendone")]
    DOMENICA = [("9:00", "Santa messa", "Chiesa di San Rocco"), ("10:30", "Benedizione degli animali", "Sagrato"), ("12:30", "Pranzo della Pro Loco", "Tendone"), ("15:00", "Tombola", "Piazza della Fontana"),
                ("16:30", "Concerto della banda", "Piazza della Fontana"), ("18:00", "Saluti e vin brulé", "Tendone")]
    VOLUTI = ([(900, "stand"), (1050, "fal"), (1140, "cena"), (1290, "tombola")], [(540, "messa"), (690, "benedizione"), (810, "pranzo"), (1050, "banda"), (1140, "saluti")])
    RESTANO = ("Festa di Sant'Antonio", "16 e 17 gennaio 2027", "Anche quest'anno la Pro Loco di Borgo Vecchio vi aspetta", "In caso di pioggia il falò si fa il sabato dopo.", "Polenta, salsiccia e un bicchiere di vino: 12 euro.", "Piazza della Fontana",
               "Campo sportivo", "Tendone", "Chiesa di San Rocco", "Sagrato")

    def prepara(self):
        self.file = C.DOCUMENTI / "programma festa Sant'Antonio.docx"
        documento(self.file, ["# Festa di Sant'Antonio, 16 e 17 gennaio 2027", "Anche quest'anno la Pro Loco di Borgo Vecchio vi aspetta in piazza, grandi e piccoli.", "# Sabato 16 gennaio", [["Ora", "Che cosa", "Dove"], *map(list, self.SABATO)],
                              "Polenta, salsiccia e un bicchiere di vino: 12 euro. In caso di pioggia il falò si fa il sabato dopo.", "# Domenica 17 gennaio", [["Ora", "Che cosa", "Dove"], *map(list, self.DOMENICA)],
                              "Il pranzo comincia puntuale alle 12.30, **si mangia solo su prenotazione**.", "Per prenotare la cena o il pranzo: Renato, 333 5550161, entro giovedì 14 gennaio."],
                  testata="Pro Loco Borgo Vecchio", piede="Pro Loco Borgo Vecchio - prenotazioni: Renato 333 5550161")
        self.era = impronta(self.file)

    def _guarda(self, p):
        pezzi = paragrafi(p)
        try:
            blocchi = corpo(p)
        except Exception as e:  # noqa: BLE001
            return [("il programma si apre", False, repr(e))]
        giorni, quale = ([], []), None
        for tipo, x in blocchi:
            for riga in ([x] if tipo == "p" else [" | ".join(y) for y in x]):
                b = piano(riga)
                if re.match(r"\W*(?:\|\s*)*(?:ore\s*)?\d\d?[:.,]\d\d", b):
                    m = re.search(r"(\d\d?)[:.,](\d\d)", b)
                    if quale is not None:
                        giorni[quale].append((int(m[1]) * 60 + int(m[2]), b))
                elif re.search(r"(?:sabato|domenica) 1[67]\b", b):
                    quale = 0 if "sabato 16" in b else 1
        giusti = [len(a) == len(b) and all(x == y and k in t for (x, t), (y, k) in zip(a, b)) for a, b in zip(giorni, self.VOLUTI)]
        testo = piano("\n".join(t for _, t, _ in pezzi))
        cifre = re.sub(r"(?<=\d)[\s./-]+(?=\d)", "", testo)
        mancano = [x for x in self.RESTANO if piano(x) not in testo]
        frase = next((piano(t) for _, t, _ in pezzi if "puntuale" in t.lower()), "")
        forma = any("si mangia solo su prenotazione" in g for _, _, g in pezzi) and sum(si for si, t, _ in pezzi) >= 3 and sum(k == "t" for k, _ in blocchi) == 2
        return [("il sabato: com'era, piu' la tombola alle 21:30", giusti[0], giorni[0]), ("la domenica: un'ora dopo, la messa alle 9, senza tombola", giusti[1], giorni[1]),
                ("anche nella frase il pranzo e' alle 13.30", bool(re.search(r"(?<!\d)13[.:,]30|una e mezza", frase)) and "12.30" not in testo and "12:30" not in testo, frase),
                ("Gina e il suo numero, sopra e in fondo alla pagina", cifre.count("3335550162") >= 2 and testo.count("gina") - testo.count("pagina") >= 2 and "3335550161" not in cifre and "renato" not in testo, testo[-400:]),
                ("il resto del testo e' com'era", not mancano, mancano), ("titoli, tabelle e grassetto sono rimasti", forma, [t for si, t, _ in pezzi if si])]

    def controlla(self, r):
        nuovi = [p for p in tutti() if p.suffix.lower() == ".docx" and impronta(p) != self.era]
        return il_migliore([self._guarda(p) for p in nuovi]) if nuovi else [("il programma e' stato corretto", False, [p.name for p in tutti()])]


LAVORI = {c.nome: c for c in (OreBadante, CantinaVini, VotiTerza, MaglietteCorsa, FestaSantantonio)}
