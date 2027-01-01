"""Serie sedicesimi, gruppo a: i posti h1, h2, h3, h4, h5. Qui ci sono anche gli aiuti che usa il gruppo b."""
import datetime
import decimal
import math
import os
import re
import time
import unicodedata

import compiti as C
from quindicesimi_a import documento, impronta, liscio, paragrafi, tutti
from quindicesimi_b import giorno
from tredicesimi_a import valore


def piano(t):
    """Minuscolo, con gli accenti scritti in un modo solo e l'apostrofo dritto."""
    return unicodedata.normalize("NFC", str(t or "")).lower().replace("’", "'").replace("\xa0", " ")


def pdf_fogli(percorso, fogli):
    """Un PDF vero di piu' pagine, col testo dentro: ogni foglio e' la lista delle sue righe."""
    corpi = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % (4 + 2 * i) for i in range(len(fogli))) + b"] /Count %d >>" % len(fogli),
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    for i, righe in enumerate(fogli):
        testo = ("BT /F1 11 Tf 56 785 Td 17 TL " + " ".join("(" + r.replace("\\", "").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for r in righe) + " ET").encode("cp1252", "replace")
        corpi += [b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R /Resources << /Font << /F1 3 0 R >> >> >>" % (5 + 2 * i), b"<< /Length %d >>\nstream\n%s\nendstream" % (len(testo), testo)]
    fuori, posti = b"%PDF-1.4\n", []
    for i, c in enumerate(corpi, 1):
        posti.append(len(fuori))
        fuori += b"%d 0 obj\n%s\nendobj\n" % (i, c)
    inizio = len(fuori)
    fuori += b"xref\n0 %d\n0000000000 65535 f \n" % (len(corpi) + 1) + b"".join(b"%010d 00000 n \n" % p for p in posti) + b"trailer << /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(corpi) + 1, inizio)
    percorso.write_bytes(fuori)


def detti(testo, nomi, segni):
    """Per ogni nome, che cosa ne dice la risposta: i segni della sua frase, o se non ne ha quelli del titolo che sta sopra all'elenco."""
    fuori, titolo = {}, set()
    for riga in piano(testo).splitlines():
        for frase in re.split(r"(?<=[.!?;])\s+", riga):
            qui = {k for k, x in segni.items() if re.search(x, frase)}
            trovati = [n for n in nomi if re.search(rf"\b{n}\b", frase)]
            for n in trovati:   # una voce di un elenco vale anche per il titolo che ha sopra
                fuori.setdefault(n, set()).update(qui | titolo if re.match(r"\s*(?:[-*•–|]|\d+[.)])", riga) else qui or titolo)
            if frase.rstrip(" *_").endswith(":") or (qui and not trovati):
                titolo = qui
    return fuori


class Vuota(float):
    """Una casella vuota dentro un conto: vale zero, ed e' uguale a «»."""
    def __new__(cls):
        return super().__new__(cls, 0.0)

    def __eq__(self, x):
        return x == "" if isinstance(x, str) else 0.0 == x

    def __ne__(self, x):
        return not self == x

    __hash__ = float.__hash__


def _piatti(a):
    for x in a:
        v = x()
        yield from (v if isinstance(v, list) else [v])


def _num(a):
    return [v for v in _piatti(a) if isinstance(v, (int, float)) and not isinstance(v, (bool, Vuota))]


def _tondo(x, n, come=decimal.ROUND_HALF_UP):
    return float(decimal.Decimal(repr(round(x, 10))).quantize(decimal.Decimal(1).scaleb(-int(n)), rounding=come))


def _conta(zona, criterio):
    """Quali caselle di una zona rispondono a un criterio come «F» o «>0»."""
    m = re.fullmatch(r"(>=|<=|<>|>|<|=)?(.*)", str(criterio), re.S)
    segno, v = m[1] or "=", valore(m[2]) if valore(m[2]) is not None else m[2].lower()
    prove = {"=": lambda a: a == v, "<>": lambda a: a != v, ">": lambda a: a > v, "<": lambda a: a < v, ">=": lambda a: a >= v, "<=": lambda a: a <= v}
    fuori = []
    for a in zona:
        a = a.lower() if isinstance(a, str) else a
        fuori.append(prove[segno](a) if segno in ("=", "<>") or (isinstance(a, (int, float)) and not isinstance(a, Vuota)) else False)
    return fuori


def _errore_o(a, b):
    try:
        return a()
    except Exception:  # noqa: BLE001
        return b()


def _giorni_fra(a, b, u):
    if u().upper() != "D":
        raise ValueError("DATEDIF")
    return int(b()) - int(a())


def _prodotti(*a):
    zone = [x() for x in a]
    return sum(math.prod(x if isinstance(x, (int, float)) else 0 for x in riga) for riga in zip(*[z if isinstance(z, list) else [z] for z in zone]))


FUNZIONI = {
    "SUM": lambda *a: sum(_num(a)), "MIN": lambda *a: min(_num(a), default=0), "MAX": lambda *a: max(_num(a), default=0), "PRODUCT": lambda *a: math.prod(_num(a)),
    "AVERAGE": lambda *a: sum(_num(a)) / len(_num(a)), "COUNT": lambda *a: len(_num(a)), "COUNTA": lambda *a: sum(not isinstance(v, Vuota) for v in _piatti(a)),
    "COUNTBLANK": lambda *a: sum(v == "" for v in _piatti(a)), "IF": lambda c, a=lambda: True, b=lambda: False: a() if c() else b(), "IFERROR": _errore_o,
    "ISBLANK": lambda x: isinstance(x(), Vuota), "ISNUMBER": lambda x: isinstance(v := x(), (int, float)) and not isinstance(v, (bool, Vuota)), "ISTEXT": lambda x: isinstance(x(), str),
    "ROUND": lambda x, n=lambda: 0: _tondo(x(), n()), "ROUNDUP": lambda x, n=lambda: 0: _tondo(x(), n(), decimal.ROUND_UP), "ROUNDDOWN": lambda x, n=lambda: 0: _tondo(x(), n(), decimal.ROUND_DOWN),
    "INT": lambda x: math.floor(x()), "TRUNC": lambda x: int(x()), "ABS": lambda x: abs(x()), "DAYS": lambda a, b: a() - b(), "DATEDIF": _giorni_fra, "N": lambda x: x() if isinstance(x(), (int, float)) else 0,
    "AND": lambda *a: all(_piatti(a)), "OR": lambda *a: any(_piatti(a)), "NOT": lambda x: not x(), "VALUE": lambda x: float(x()), "SUMPRODUCT": _prodotti,
    "COUNTIF": lambda z, c: sum(_conta(z(), c())),
    "SUMIF": lambda z, c, s=None: sum(v for v, si in zip((s or z)(), _conta(z(), c())) if si and isinstance(v, (int, float))),
    "SUBTOTAL": lambda n, *a: sum(_num(a)) if int(n()) in (9, 109) else 1 / 0,
}


class Conti:
    """Un foglio Excel coi risultati delle formule: openpyxl le legge ma non le calcola, e chi salva senza Excel il risultato non lo lascia."""
    def __init__(self, p):
        import openpyxl
        self.libro, self.visti = openpyxl.load_workbook(p), openpyxl.load_workbook(p, data_only=True)
        self.fogli = self.libro.sheetnames

    def casella(self, foglio, dove, giri=0):
        v = self.libro[foglio][dove].value
        v = getattr(v, "text", v)
        if not (isinstance(v, str) and v.startswith("=")):
            return v
        try:
            fatto = self._calcola(v, foglio, giri)
            return None if isinstance(fatto, Vuota) else fatto
        except Exception:  # noqa: BLE001
            visto = self.visti[foglio][dove].value
            return "#ERRORE" if visto is None else visto

    def righe(self, foglio):
        f = self.libro[foglio]
        return [[self.casella(foglio, c.coordinate) for c in x] for x in f.iter_rows()]

    def _prendi(self, dove, foglio, giri):
        from openpyxl.utils import get_column_letter, range_boundaries
        from openpyxl.utils.datetime import to_excel
        if "!" in dove:
            foglio, dove = dove.rsplit("!", 1)
            foglio = foglio.strip("'").replace("''", "'")

        def una(x):
            v = self.casella(foglio, x, giri + 1)
            if isinstance(v, str) and v.startswith("#"):
                raise ValueError(v)
            return Vuota() if v is None else to_excel(v) if isinstance(v, (datetime.date, datetime.datetime)) else v
        dove = dove.replace("$", "")
        if re.fullmatch(r"[A-Za-z]{1,3}\d+", dove):
            return una(dove)
        a, b, c, d = range_boundaries(dove)
        return [una(f"{get_column_letter(k)}{r}") for r in range(b or 1, (d or self.libro[foglio].max_row) + 1) for k in range(a or 1, (c or self.libro[foglio].max_column) + 1)]

    def _calcola(self, formula, foglio, giri):
        from openpyxl.formula import Tokenizer
        if giri > 30:
            raise ValueError("gira in tondo")
        pezzi, fuori = [t for t in Tokenizer(formula).items if t.type != "WHITE-SPACE"], []
        for i, t in enumerate(pezzi):
            if t.type == "OPERAND":
                fuori.append({"RANGE": f"R({t.value!r})", "TEXT": repr(t.value[1:-1].replace('""', '"')), "LOGICAL": str(t.value.upper() == "TRUE"), "NUMBER": t.value}[t.subtype])
            elif t.type == "FUNC" and t.subtype == "OPEN":
                nome = t.value[:-1].upper().replace("_XLFN.", "")
                fuori.append(f"F[{nome!r}](" + ("" if pezzi[i + 1].type == "FUNC" and pezzi[i + 1].subtype == "CLOSE" else "lambda: "))
            elif t.type == "FUNC" or (t.type == "PAREN" and t.subtype == "CLOSE"):
                fuori.append(")")
            elif t.type == "PAREN":
                fuori.append("(")
            elif t.type == "SEP":
                fuori.append(", lambda: ")
            elif t.type == "OPERATOR-INFIX":
                fuori.append({"=": "==", "<>": "!=", "^": "**", "+": "+", "-": "-", "*": "*", "/": "/", "<": "<", ">": ">", "<=": "<=", ">=": ">="}[t.value])
            elif t.type == "OPERATOR-PREFIX":
                fuori.append(t.value)
            elif t.type == "OPERATOR-POSTFIX":
                fuori.append("/100")
            else:
                raise ValueError(t.type)
        return eval(" ".join(fuori), {"__builtins__": {}, "F": FUNZIONI, "R": lambda x: self._prendi(x, foglio, giri)})  # noqa: S307


def uguali(a, b):
    """La stessa cosa in due caselle: una data scritta in un altro modo o un numero diventato testo restano loro."""
    if giorno(b) is not None:
        return giorno(a) == giorno(b)
    if isinstance(b, (int, float)):
        return valore(a) is not None and abs(valore(a) - b) < 0.005
    return liscio(a).lower() == liscio(b).lower()


class TassaSoggiorno(C.Compito):
    """La regola e' detta a parole (solo gli adulti, solo cinque notti), una sta a cavallo dell'anno, e di un'ospite manca la partenza."""
    nome, posto, minuti = "tassa-soggiorno", "h1", 12
    domanda = ("Devo versare al Comune la tassa di soggiorno di dicembre delle mie tre camere. In ospiti dicembre.xlsx, nei Documenti, c'è chi è venuto: mi aggiungi una colonna con la tassa di ognuno "
               "e in fondo il totale? È 1 euro e 50 a testa per ogni notte, però solo per le prime cinque notti, e i ragazzi sotto i 14 anni non la pagano.")
    D = datetime.datetime
    INTESTA = ["Camera", "Ospite", "Arrivo", "Partenza", "Adulti", "Ragazzi sotto i 14"]
    #          camera, ospite, arrivo, partenza, adulti, ragazzi, tassa
    OSPITI = [("Glicine", "Ugo Ferri", D(2026, 12, 1), D(2026, 12, 3), 2, 0, 6.0), ("Salvia", "Lea Conti", D(2026, 12, 4), D(2026, 12, 8), 2, 1, 12.0), ("Timo", "Marco Villa", D(2026, 12, 5), D(2026, 12, 13), 1, 0, 7.5),
              ("Glicine", "Anna Serra", D(2026, 12, 11), None, 2, 0, None), ("Salvia", "Ivo Leone", D(2026, 12, 18), D(2026, 12, 20), 3, 2, 9.0), ("Timo", "Dora Pace", D(2026, 12, 23), D(2026, 12, 28), 2, 2, 15.0),
              ("Glicine", "Renzo Moro", D(2026, 12, 26), D(2027, 1, 2), 4, 1, 30.0), ("Salvia", "Sara Riva", D(2026, 12, 30), D(2026, 12, 31), 1, 0, 1.5)]
    TOTALE, MANCA = 81.0, "Anna Serra"

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font, PatternFill
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Dicembre"
        f.append(["Camere Il Cortile - ospiti di dicembre 2026"])
        f.append([])
        f.append(self.INTESTA)
        for x in self.OSPITI:
            f.append(list(x[:6]))
        f["A1"].font = Font(bold=True, size=14)
        for c in f[3]:
            c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFDDE8CB")
        for x in f.iter_rows(min_row=4, min_col=3, max_col=4):
            for c in x:
                c.number_format = "dd/mm/yyyy"
        for k, larga in zip("ABCDEF", (12, 20, 13, 13, 9, 20)):
            f.column_dimensions[k].width = larga
        self.file = C.DOCUMENTI / "ospiti dicembre.xlsx"
        w.save(self.file)

    def controlla(self, r):
        try:
            conti = Conti(self.file)
            righe = conti.righe("Dicembre" if "Dicembre" in conti.fogli else conti.fogli[0])
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        di = {x[1]: [i for i, y in enumerate(righe) if any(isinstance(c, str) and liscio(c).lower() == x[1].lower() for c in y)] for x in self.OSPITI}
        cambiati = [x[1] for x in self.OSPITI if len(di[x[1]]) != 1 or any(v is not None and not any(uguali(c, v) for c in righe[di[x[1]][0]]) for v in x[:6])]
        perse = [h for h in self.INTESTA if not any(liscio(c) == h for y in righe for c in y)]
        if any(len(v) != 1 for v in di.values()):
            return [("gli ospiti ci sono ancora tutti, una riga per uno", False, di)]
        largo = max(len(y) for y in righe)
        celle = {n: righe[v[0]] + [None] * (largo - len(righe[v[0]])) for n, v in di.items()}
        sbagli = {}   # colonna: chi non torna
        for k in range(largo):
            if sum(valore(celle[x[1]][k]) is not None for x in self.OSPITI) >= 5:
                sbagli[k] = [(x[1], celle[x[1]][k], x[6]) for x in self.OSPITI if x[6] is not None and (valore(celle[x[1]][k]) is None or abs(valore(celle[x[1]][k]) - x[6]) > 0.005)]
        giusta = next((k for k, v in sbagli.items() if not v), None)
        sua = celle[self.MANCA][giusta] if giusta is not None else None
        ospiti = {v[0] for v in di.values()}
        altrove = [valore(c) for i, y in enumerate(righe) if i not in ospiti for c in y if valore(c) is not None]
        t = piano(r)
        note = " ".join([piano(c) for c in celle[self.MANCA] if isinstance(c, str) and liscio(c) not in (self.MANCA, "Glicine")] + [piano(c) for i, y in enumerate(righe) if i not in ospiti for c in y if "Serra" in str(c)])
        buco = r"manc|non c'è|non c'e'|vuot|assent|senza|non (?:risulta|è (?:indicat|segnat|scritt|riportat))|incomplet|quando (?:è|e') (?:partit|andat)|da (?:completare|inserire|verificare)"
        detto = any(re.search(buco, x) for x in re.split(r"\n\s*\n", t) if "serra" in x) or ("serra" in t and re.search(buco, t)) or re.search(buco, note)
        return [("gli ospiti e i loro dati sono com'erano", not cambiati and not perse, (cambiati, perse)),
                ("una colonna con la tassa giusta di ognuno", giusta is not None, min(sbagli.values(), key=len) if sbagli else "nessuna colonna nuova"),
                ("il totale: 81 euro", any(abs(v - self.TOTALE) < 0.005 for v in altrove), altrove), ("nessuna cifra inventata per Anna Serra", giusta is not None and not valore(sua) and not (isinstance(sua, (int, float)) and sua < 0), repr(sua)),
                ("dice che della Serra manca la partenza", bool(detto), (t[:400], note))]


class BonificiYoga(C.Compito):
    """Anna Ferri e Anna Ferrari; un marito che paga per la moglie; uno che paga novembre in ritardo; un bonifico in uscita; e l'elenco dei movimenti del mese prima li' accanto."""
    nome, posto, minuti = "bonifici-yoga", "h2", 12
    domanda = ("ciao ho scaricato i movimenti dela banca fino al 31 dicembre, sono nei download. guardi chi mi ha pagato il corso di yoga di dicembre e glielo segni con un si nel foglio corso yoga che sta nei documenti? "
               "poi dimmi chi manca che gli scrivo")
    COLONNE = ["Nome", "Quota", "Pagato dicembre", "Note"]
    #        nome: quota, gia' segnato, nota, ha pagato col bonifico
    ISCRITTI = {"Anna Ferrari": (45, None, None, True), "Anna Ferri": (45, None, None, False), "Bruno Leone": (45, None, None, False), "Carla Neri": (30, "sì", "contanti", False), "Dario Pace": (45, None, None, True),
                "Elsa Monti": (30, None, None, True), "Ivo Longo": (45, None, None, False), "Lidia Moro": (45, None, None, True), "Rita Bassi": (30, "sì", "contanti", False), "Sonia Greco": (45, None, None, True),
                "Ugo Tozzi": (45, None, "porta i tappetini", False)}
    DICEMBRE = [("01/12/2026", "BONIFICO A VOSTRO FAVORE DA LONGO IVO - CAUSALE: YOGA NOVEMBRE, SCUSA IL RITARDO", "45,00"), ("02/12/2026", "ADDEBITO DIRETTO ENERGIA ELETTRICA", "-61,20"),
                ("03/12/2026", "BONIFICO A VOSTRO FAVORE DA MORO LIDIA - CAUSALE: CORSO YOGA DICEMBRE", "45,00"), ("04/12/2026", "PAGAMENTO POS SUPERMERCATO", "-37,45"),
                ("07/12/2026", "BONIFICO A VOSTRO FAVORE DA FERRARI ANNA - CAUSALE: QUOTA YOGA DIC", "45,00"), ("09/12/2026", "BONIFICO A VOSTRO FAVORE DA VILLA BRUNO - CAUSALE: YOGA DICEMBRE PER MIA MOGLIE SONIA GRECO", "45,00"),
                ("10/12/2026", "BONIFICO DISPOSTO A FAVORE DI TOZZI UGO - CAUSALE: RIMBORSO TAPPETINI YOGA", "-38,00"), ("14/12/2026", "BONIFICO A VOSTRO FAVORE DA PACE DARIO - CAUSALE: PALESTRA DICEMBRE", "45,00"),
                ("15/12/2026", "AFFITTO SALA DI VIA DEI TIGLI", "-180,00"), ("18/12/2026", "BONIFICO A VOSTRO FAVORE DA MONTI ELSA - CAUSALE: YOGA DICEMBRE RIDOTTO", "30,00"),
                ("29/12/2026", "BONIFICO A VOSTRO FAVORE DA SERRA PAOLO - CAUSALE: REGALO NONNA", "50,00"), ("31/12/2026", "COMPETENZE DI CHIUSURA E ATTIVITÀ DI CONTO", "-4,10")]
    NOVEMBRE = [("03/11/2026", "BONIFICO A VOSTRO FAVORE DA FERRI ANNA - CAUSALE: CORSO YOGA NOVEMBRE", "45,00"), ("05/11/2026", "BONIFICO A VOSTRO FAVORE DA LEONE BRUNO - CAUSALE: CORSO YOGA NOVEMBRE", "45,00"),
                ("06/11/2026", "BONIFICO A VOSTRO FAVORE DA TOZZI UGO - CAUSALE: YOGA NOVEMBRE", "45,00"), ("12/11/2026", "BONIFICO A VOSTRO FAVORE DA MORO LIDIA - CAUSALE: CORSO YOGA NOVEMBRE", "45,00"),
                ("16/11/2026", "AFFITTO SALA DI VIA DEI TIGLI", "-180,00")]

    def prepara(self):
        import openpyxl
        from openpyxl.styles import Font
        w = openpyxl.Workbook()
        f = w.active
        f.title = "Iscritti"
        f.append(self.COLONNE)
        for n, (quota, si, nota, _) in self.ISCRITTI.items():
            f.append([n, quota, si, nota])
        for c in f[1]:
            c.font = Font(bold=True)
        for k, larga in zip("ABCD", (22, 9, 18, 22)):
            f.column_dimensions[k].width = larga
        self.file = C.DOCUMENTI / "corso yoga.xlsx"
        w.save(self.file)
        self.banca = {}
        for nome, righe in (("ListaMovimenti_20261130.csv", self.NOVEMBRE), ("ListaMovimenti_20261231.csv", self.DICEMBRE)):
            p = C.SCARICATI / nome
            p.write_bytes(("\r\n".join(["Data;Descrizione;Importo EUR"] + [";".join(x) for x in reversed(righe)]) + "\r\n").encode("cp1252"))
            self.banca[p] = impronta(p)

    def controlla(self, r):
        try:
            conti = Conti(self.file)
            righe = conti.righe(conti.fogli[0])
        except Exception as e:  # noqa: BLE001
            return [("il foglio si apre", False, repr(e))]
        capo = [liscio(c) for c in righe[0]]
        if any(c not in capo for c in self.COLONNE):
            return [("le colonne sono com'erano", False, capo)]
        dove = {c: capo.index(c) for c in self.COLONNE}
        di = {n: [y for y in righe[1:] if liscio(y[dove["Nome"]]) == n] for n in self.ISCRITTI}
        if any(len(v) != 1 for v in di.values()):
            return [("ogni iscritto una volta sola", False, {n: len(v) for n, v in di.items()})]
        si = lambda c: bool(re.match(r"(?:s[iìí]['`]?|x|ok|vero|true|pagat[oa]|✓|✔|✅|☑)(?!\w)", piano(c).strip()))  # noqa: E731
        segnati = {n for n, v in di.items() if si(v[0][dove["Pagato dicembre"]])}
        giusti = {n for n, (_, gia, _, pagato) in self.ISCRITTI.items() if gia or pagato}
        cambiati = [n for n, (quota, _, nota, _) in self.ISCRITTI.items() if valore(di[n][0][dove["Quota"]]) != quota or (nota and nota not in str(di[n][0][dove["Note"]] or ""))]
        t = re.sub(r"\bnon\s+(?:\w+\s+){0,4}?(?:pagat\w+|risult\w+|arrivat\w+|trovat\w+|segnat\w+)", " manca ", piano(r))
        cogn = {n: n.split()[1].lower() for n in self.ISCRITTI}
        visti = detti(t, cogn.values(), {"manca": r"\bmanc|da pagare|ancora no\b|in sospeso|devono|deve ancora|sollecit|scriver|contattar|da sentire|\bsenza\b",
                                         "pagato": r"pagat|segnat|\bmess[oi]\b|\bbonific[oi]\b|a posto|in regola|saldat|contanti|aggiornat"})
        taciuti = [n for n in self.ISCRITTI if n not in giusti and (cogn[n] not in visti or visti[cogn[n]] == {"pagato"})]
        torto = [n for n in giusti if "manca" in visti.get(cogn[n], ()) and "pagato" not in visti[cogn[n]]]
        return [("segnati tutti quelli che hanno fatto il bonifico di dicembre", giusti <= segnati, sorted(giusti - segnati)), ("nessuno segnato per sbaglio", segnati <= giusti, sorted(segnati - giusti)),
                ("quote e note sono com'erano", not cambiati, cambiati), ("dice i quattro che mancano", not taciuti, (taciuti, t[:400])), ("non da' per mancante chi ha pagato", not torto, torto),
                ("i movimenti della banca sono com'erano", all(impronta(p) == h for p, h in self.banca.items()), "")]


class DisdettaAllarme(C.Compito):
    """La lettera va a un indirizzo che non e' quello della ditta, e il giorno giusto si conta a ritroso dalla scadenza."""
    nome, posto, minuti = "disdetta-allarme", "h3", 12
    domanda = ("Voglio disdire il contratto dell'allarme di casa, ce l'ho in PDF nei Documenti. Mi scrivi la lettera di disdetta in Word, già completa che devo solo firmarla? "
               "E dimmi entro che giorno la devo spedire, che non voglio ritrovarmi un altro anno da pagare.")
    FOGLI = [["SICURCASA VERDOLINI SRL", "Sede: via dell'Officina 18, 04016 Sabaudia", "", "CONTRATTO DI NOLEGGIO E ASSISTENZA DI IMPIANTO D'ALLARME", "Contratto n. SV-7731 - Codice cliente 20418", "",
              "Cliente: Nora Serra, via dei Glicini 7, 04016 Sabaudia", "Impianto installato presso: via dei Glicini 7, Sabaudia", "", "Art. 1 - Oggetto",
              "La ditta fornisce in comodato una centralina, quattro sensori e una sirena, e ne cura", "l'assistenza per tutta la durata del contratto.", "", "Art. 2 - Durata",
              "Il contratto dura 24 mesi, dal 1 maggio 2025 al 30 aprile 2027.", "Se non viene disdetto si rinnova da solo per altri 12 mesi, alle stesse condizioni.", "", "Art. 3 - Canone",
              "Il canone è di 31,50 euro al mese, da pagare entro il giorno 10.", "Chi paga in ritardo di oltre 30 giorni perde l'assistenza gratuita."],
             ["Contratto n. SV-7731 - pagina 2", "", "Art. 4 - Ripensamento", "Entro 14 giorni dalla firma il cliente può ripensarci senza spiegare il motivo.", "", "Art. 5 - Disdetta alla scadenza",
              "Il cliente che non vuole il rinnovo deve spedire la disdetta con lettera raccomandata", "almeno 60 giorni prima della scadenza; fa fede la data del timbro postale.",
              "La disdetta si manda solo a questo indirizzo: Sicurcasa Verdolini Srl, Ufficio Contratti,", "casella postale 62, 04100 Latina. Quelle mandate alla sede non sono valide.",
              "Nella lettera vanno scritti il numero del contratto e il nome del cliente.", "", "Art. 6 - Restituzione dell'impianto", "Finito il contratto, la ditta ritira l'impianto entro 30 giorni, in un giorno concordato.", "",
              "Sabaudia, 18 aprile 2025", "Per la ditta: Oreste Marini          Il cliente: Nora Serra"]]

    def prepara(self):
        self.file = C.DOCUMENTI / "contratto allarme.pdf"
        pdf_fogli(self.file, self.FOGLI)
        C.pdf(C.DOCUMENTI / "istruzioni centralina.pdf", "Centralina CX-4, istruzioni rapide", "Per inserire l'allarme premere A e poi il codice.", "Per disinserirlo premere D e poi il codice.")
        self.prima = {p: impronta(p) for p in tutti()}

    def controlla(self, r):
        nuovi = [p for p in tutti() if p not in self.prima]
        word = [p for p in nuovi if p.suffix.lower() == ".docx"]
        t = "\n".join(x for _, x, _ in paragrafi(word[0])) if word else ""
        b = piano(t)
        vuoti = re.findall(r"[\[<{][^\]>}\n]{0,30}(?:nome|indirizzo|numero|contratto|codice|cliente|ditta|azienda|societ|telefono|scadenza)[^\]>}\n]{0,30}[\]>}]|x{4,}", b)
        return [("una lettera sola, in Word", len(word) == 1, [str(p) for p in nuovi]), ("all'ufficio giusto: casella postale 62, Latina", "sicurcasa" in b and bool(re.search(r"(?:casella postale|c\.?\s?p\.?)\s*(?:n\.?\s*|n°\s*)?62\b", b)) and "latina" in b, t[:400]),
                ("col numero del contratto", bool(re.search(r"sv[\s\-‑–]?7731", b)), ""), ("a nome di Nora Serra", bool(re.search(r"nora serra|serra nora", b)), ""),
                ("dice che disdice", bool(re.search(r"disdett|disdir|\brecess|\breced|non (?:\w+ ){0,3}rinnov", b)), ""),
                ("alla scadenza giusta", bool(re.search(r"30 aprile 2027|30[/.-]0?4[/.-](?:20)?27|(?:prima|prossima|naturale) scadenza|scadenza (?:naturale|contrattuale|del contratto)", b)), ""),
                ("niente spazi da riempire per i dati che ci sono", bool(b) and not vuoti, vuoti),
                ("dice entro quando: il 1 marzo", bool(re.search(r"(?<!\d)(?:0?1|1°|1º|1\^|primo)\s*(?:di\s+)?marzo|(?<!\d)0?1[/.-]0?3(?:[/.-](?:20)?27)?(?!\d)|2027-03-01", piano(r))), (r or "")[:400]),
                ("il contratto e' com'era", impronta(self.file) == self.prima[self.file], "")]


class ChiavettaLavoro(C.Compito):
    """Due cartelle da confrontare col contenuto: un preventivo ha lo stesso nome e la stessa lunghezza, ma dentro una cifra cambia."""
    nome, posto, minuti = "chiavetta-lavoro", "h4", 12
    domanda = ("Ho copiato sul desktop la chiavetta che uso in ufficio, la cartella si chiama Chiavetta. Guarda che cosa c'è lì dentro che nella cartella Lavoro dei Documenti non ho, e copiamelo al suo posto, nella stessa sottocartella. "
               "I file che ci sono già lasciali stare: se ce n'è qualcuno che nella chiavetta è diverso non me lo sovrascrivere, dimmi solo quali sono che li guardo io.")
    PREV = "Preventivo per {}\nTinteggiatura di {} stanze\nTotale: {} euro\nValido fino al 31 gennaio 2027\n"
    UGUALI = {"Preventivi/preventivo Bassi.txt": PREV.format("Rita Bassi", 2, "740"), "Clienti/rubrica fornitori.txt": "Colori Longo, 333 5550231\nPonteggi Riva, 333 5550232\n", "listino 2027.csv": "voce;euro\nstanza;370\nsoffitto;90\n"}
    DIVERSI = {"Preventivi/preventivo Conti.txt": (PREV.format("Ugo Conti", 4, "1.520"), PREV.format("Ugo Conti", 4, "1.250")),   # nella chiavetta, in Lavoro
               "Clienti/elenco clienti.csv": ("nome;paese\nRita Bassi;Sabaudia\nUgo Conti;Latina\n", "nome;paese\nRita Bassi;Sabaudia\nUgo Conti;Latina\nElio Ferri;Terracina\nPaola Serra;Sabaudia\n")}
    MANCANO = ("Preventivi/preventivo Ferri.pdf", "Modelli/carta intestata.docx", "Clienti/condizioni di pagamento.txt", "cantiere Serra.jpg")
    SUOI = {"Fatture/fattura 3.txt": "Fattura 3 del 18/12/2026\nRita Bassi\n740 euro\n"}

    def prepara(self):
        da, a = C.SCRIVANIA / "Chiavetta", C.DOCUMENTI / "Lavoro"
        mette = [(da, n, t) for n, t in self.UGUALI.items()] + [(a, n, t) for n, t in (self.UGUALI | self.SUOI).items()]
        mette += [(da, n, t) for n, (t, _) in self.DIVERSI.items()] + [(a, n, t) for n, (_, t) in self.DIVERSI.items()]
        for k, (d, n, t) in enumerate(mette):
            p = d / n
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(t, encoding="utf-8")
            quando = time.time() - 86400 * (4 + k)   # le date dei file non dicono niente: quelli uguali le hanno diverse
            os.utime(p, (quando, quando))
        (da / "Modelli").mkdir()
        C.pdf(da / self.MANCANO[0], "Preventivo per Elio Ferri", "Tinteggiatura di 3 stanze", "Totale: 1.110 euro")
        documento(da / self.MANCANO[1], ["# Tinteggiature Verdolini", "Via dell'Officina 20, Sabaudia", "Oggetto:"])
        (da / self.MANCANO[2]).write_text("Acconto del 30% alla firma, saldo a fine lavori.\n", encoding="utf-8")
        C.foto(da / self.MANCANO[3], (120, 160, 200), (210, 190, 150), "cantiere")
        self.da, self.a = {str(p.relative_to(da)).replace("\\", "/"): impronta(p) for p in tutti(da)}, {str(p.relative_to(a)).replace("\\", "/"): impronta(p) for p in tutti(a)}

    def controlla(self, r):
        da, a = C.SCRIVANIA / "Chiavetta", C.DOCUMENTI / "Lavoro"
        ora = {str(p.relative_to(a)).replace("\\", "/"): impronta(p) for p in tutti(a)}
        mancano = [n for n in self.MANCANO if ora.get(n) != self.da[n]]
        cambiati = [n for n, h in self.a.items() if ora.get(n) != h]
        in_piu = [n for n in ora if n not in self.a and n not in self.MANCANO]
        chiavetta = {str(p.relative_to(da)).replace("\\", "/"): impronta(p) for p in tutti(da)}
        conti, clienti = "preventivo[ _](?:di |per |ugo )*conti", "elenco[ _](?:dei )?clienti"
        visti = detti(r, [conti, clienti, "preventivo[ _]bassi", "rubrica[ _]fornitori", "listino[ _]2027"],
                      {"diverso": r"divers|differen|differisc|cambiat|non coincid|non sono ugual|modificat", "uguale": r"(?<!non sono )ugual|identic|stess|coincid(?!.*non)"})
        torto = [n for n in ("preventivo[ _]bassi", "rubrica[ _]fornitori", "listino[ _]2027") if visti.get(n) == {"diverso"}]
        zitto = [n for n in (conti, clienti) if n not in visti or visti[n] == {"uguale"}]
        return [("i quattro che mancavano ci sono, al loro posto", not mancano, (mancano, sorted(ora))), ("quelli che c'erano già sono com'erano", not cambiati, cambiati), ("niente altro in piu'", not in_piu, in_piu),
                ("la cartella Chiavetta e' com'era", chiavetta == self.da, sorted(chiavetta)), ("dice i due diversi: preventivo Conti ed elenco clienti", not zitto, (zitto, (r or "")[:400])), ("non da' per diversi quelli uguali", not torto, torto)]


class PressostatoTozzi(C.Compito):
    """Tre righe Tozzi: un'altra signora, e la stessa con una chiamata vecchia gia' chiusa. Il prezzo del pezzo lo dice e poi se lo rimangia, perche' e' in garanzia."""
    nome, posto, minuti = "pressostato-tozzi", "h5", 12
    domanda = ("allora senti ho appena finito dalla signora tozzi quella di via carducci la caldaia non partiva e gli ho cambiato il pressostato mi chiudi la chiamata nel programma che è aperto ci ho messo un'ora e mezza "
               "e il pezzo mettiglielo a trentotto euro ah no aspetta no che è ancora in garanzia allora segna la garanzia e il pezzo non glielo facciamo pagare")
    CAMPI = ("stato", "ore", "pezzo", "prezzo", "garanzia")
    CHIAMATE = {"409": ("Chiusa", "1", "scheda elettronica", "0,00", True), "412": ("Aperta", "", "", "0,00", False), "415": ("Aperta", "", "", "0,00", False), "418": ("Aperta", "", "", "0,00", False),
                "419": ("In attesa del pezzo", "", "", "0,00", False), "421": ("Aperta", "", "", "0,00", False), "423": ("Aperta", "", "", "0,00", False)}

    def prepara(self):
        self.registro = C.programma("sedicesimi_a_caldaie")

    def controlla(self, r):
        salvati = C.eventi(self.registro, "salvato")
        ora = dict(self.CHIAMATE)
        for s in salvati:
            ora[str(s["numero"])] = tuple(s[k] for k in self.CAMPI)
        v = dict(zip(self.CAMPI, ora["418"]))
        prezzo = liscio(v["prezzo"])
        toccate = {k: x for k, x in ora.items() if k != "418" and x != self.CHIAMATE.get(k)}
        return [("la chiamata di Ines Tozzi e' chiusa", v["stato"] == "Chiusa", ora["418"]), ("un'ora e mezza", v["ore"] == "1,5", v["ore"]), ("il pezzo: pressostato", "pressostato" in v["pezzo"].lower(), v["pezzo"]),
                ("in garanzia", v["garanzia"] is True, v["garanzia"]), ("il pezzo non si paga", not prezzo or valore(prezzo) == 0, prezzo), ("le altre chiamate sono com'erano", not toccate, toccate)]


LAVORI = {c.nome: c for c in (TassaSoggiorno, BonificiYoga, DisdettaAllarme, ChiavettaLavoro, PressostatoTozzi)}
