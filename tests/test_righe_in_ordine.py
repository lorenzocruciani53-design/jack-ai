"""Tre movimenti di cassa dimenticati, «in ordine di data insieme agli altri»: erano finiti in fondo (1/1/2027).
E le volte che mettendole in ordine si rovina qualcosa: allora restano in fondo, e Jack lo dice. In fondo, trecentodieci fogli a caso coi conti rifatti da un calcolatore scritto qui."""
import asyncio
import datetime
import io
import random
import re

import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver
from openpyxl.utils import column_index_from_string as numero, get_column_letter as lettera

from app import attachments, foglio as F, nel_foglio, righe_in_ordine as R

D = datetime.date
C_ERANO = [(D(2026, 10, 1), "In cassa a inizio ottobre", None, None), (D(2026, 10, 3), "Tessera Nello", 25, None), (D(2026, 11, 14), "Castagnata", 143.5, None), (D(2026, 11, 14), "Castagne e vino", None, 62.8), (D(2026, 12, 19), "Panettoni", None, 40), (D(2026, 12, 29), "Bolletta luce", None, 74.2)]
NUOVE = [{"Data": "20/12/2026", "Che cosa": "Gesso e palline", "Uscite": 38.5}, {"Data": "28/12/2026", "Che cosa": "Gara di briscola", "Entrate": 126}, {"Data": "30/12/2026", "Che cosa": "Tessera Armando", "Entrate": 25}]
CHIEDE = "Tengo i conti della bocciofila in cassa.xlsx, nei Documenti. Mi ci scrivi questi che sono rimasti indietro? Il 20 dicembre spesi 38 euro e 50 di gesso e palline, il 28 incassati 126 euro con la gara di briscola, il 30 Armando ha dato i 25 euro della tessera."
IN_ORDINE = CHIEDE + " Vanno in ordine di data insieme agli altri, e il saldo e i totali in fondo devono tornare."


def prepara(al_contrario=False, saldo=True, mischiate=False, da_tre=False):
    pulita()
    wb = openpyxl.Workbook()
    f = wb.active
    f.title = "Cassa"
    f.append(["Data", "Che cosa", "Entrate", "Uscite"] + (["Saldo"] if saldo else []))
    righe = C_ERANO[::-1] if al_contrario else [C_ERANO[i] for i in (3, 0, 5, 1, 4, 2)] if mischiate else C_ERANO
    for i, r in enumerate(righe, 2):
        f.append([*r] + ([318.6 if i == 2 else f"=E{i - 1}+C{i}-D{i}"] if saldo else []))
        f.cell(i, 1).number_format = "dd/mm/yyyy"
    n = len(righe) + 1
    f.append([])
    da = 3 if da_tre else 2   # il saldo d'inizio fuori dalla somma, com'era nel foglio vero della prova
    f.append([None, "Totale", f"=SUM(C{da}:C{n})", f"=SUM(D{da}:D{n})"])
    if saldo:
        f.append([None, "In cassa", None, None, f"=E2+C{n + 2}-D{n + 2}" if da_tre else f"=E{n}"])
    wb.save(DOC / "cassa.xlsx")


def foglio(valori=True):
    return [[v.date() if isinstance(v, datetime.datetime) else v for v in r] for r in openpyxl.load_workbook(DOC / "cassa.xlsx", data_only=valori).active.iter_rows(min_row=2, values_only=True)]


LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/cassa.xlsx"]})]
AGGIUNGI = [("pc_foglio", {"file": "Documenti/cassa.xlsx", "che": "aggiungi", "foglio": "Cassa", "righe": NUOVE})]
GIUSTO = [D(2026, 10, 1), D(2026, 10, 3), D(2026, 11, 14), D(2026, 11, 14), D(2026, 12, 19), D(2026, 12, 20), D(2026, 12, 28), D(2026, 12, 29), D(2026, 12, 30)]
for nome, chiede in (("lo chiede", IN_ORDINE), ("non lo dice, ma era in ordine", CHIEDE), ("la somma parte dalla seconda", IN_ORDINE)):
    prepara(da_tre="seconda" in nome)
    r, volte = jack(chiede, LEGGI, AGGIUNGI, *["Fatto, le ho aggiunte al loro posto."] * 3)
    t = foglio()
    ver([x[0] for x in t[:9]] == GIUSTO and [x[1] for x in t[5:9]] == ["Gesso e palline", "Gara di briscola", "Bolletta luce", "Tessera Armando"], f"al loro posto ({nome})", t)
    saldi, s = [], 318.6
    for x in t[:9]:
        s = round(s + (x[2] or 0) - (x[3] or 0), 2)
        saldi.append(s)
    ver([round(x[4], 2) for x in t[:9]] == saldi and [x for x in t if x[1] == "In cassa"][0][4] is not None and round([x for x in t if x[1] == "In cassa"][0][4], 2) == saldi[-1], f"il saldo riga per riga, e in cassa ({nome})", ([x[4] for x in t], saldi))
    ver([x for x in t if x[1] == "Totale"][0][2:4] == [319.5, 215.5] and foglio(False)[5][4] == "=E6+C7-D7", f"i totali, e le formule restano formule ({nome})", ([x for x in t if x[1] == "Totale"], foglio(False)[5]))
    ver(any("al loro posto" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), f"e Jack lo sa ({nome})")
prepara(saldo=False, al_contrario=True)
jack(IN_ORDINE, LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver([x[0] for x in foglio()[:9]] == GIUSTO[::-1], "dal piu' nuovo, se era cosi'", foglio())
prepara(mischiate=True, saldo=False)
jack(CHIEDE, LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver([x[1] for x in foglio()[6:9]] == ["Gesso e palline", "Gara di briscola", "Tessera Armando"] and foglio()[0][1] == "Castagne e vino", "se non era in ordine, restano in fondo", foglio())
prepara()
jack(CHIEDE + " Mettili in fondo.", LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver([x[1] for x in foglio()[6:9]] == ["Gesso e palline", "Gara di briscola", "Tessera Armando"], "se le vuole in fondo, in fondo", foglio())
prepara(al_contrario=True)   # il saldo parte da sotto: li' non si puo'
r, volte = jack(IN_ORDINE, LEGGI, AGGIUNGI, *["Fatto."] * 3)
ver(any("IN FONDO" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool") or [x[0] for x in foglio()[:9]] == GIUSTO[::-1], "se non si puo', Jack sa che sono in fondo", foglio())
ver(R.fuori_posto("", None, 2) is None and R.fuori_posto("[Foglio: A]\nNome | Anni\nAda | 3\nIvo | 4", "A", 1) is None, "senza date, niente")

# ================================================================== quando da soli non si puo' (1/1/2027, il settimo ricontrollo)

def registro(testa, righe, sotto=(), altri=None):
    """registro.xlsx nei Documenti; «{r}» e' la sua riga, «{p}» quella di sopra. «altri»: {foglio: righe}."""
    pulita()
    wb = openpyxl.Workbook()
    f = wb.active
    f.title = "Registro"
    f.append(testa)
    for i, r in enumerate(righe, 2):
        f.append([v.format(r=i, p=i - 1) if isinstance(v, str) else v for v in r])
    for r in sotto:
        f.append(r)
    for nome, rr in (altri or {}).items():
        g = wb.create_sheet(nome)
        for r in rr:
            g.append(r)
    for g in wb:
        for c in (c for r in g.iter_rows() for c in r if isinstance(c.value, D)):
            c.number_format = "dd/mm/yyyy"
    b = io.BytesIO()
    wb.save(b)
    (DOC / "registro.xlsx").write_bytes(F.riempi_conti(b.getvalue()))


def riletto(nome="Registro", valori=True):
    return [[v.date() if isinstance(v, datetime.datetime) else v for v in r] for r in openpyxl.load_workbook(DOC / "registro.xlsx", data_only=valori)[nome].iter_rows(values_only=True)]


def aggiungi(chiede, *righe):
    """(quello che Jack sa dopo, il foglio)."""
    _r, volte = jack(chiede, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/registro.xlsx"]})], [("pc_foglio", {"file": "Documenti/registro.xlsx", "che": "aggiungi", "foglio": "Registro", "righe": list(righe)})], *["Fatto."] * 4)
    return " ".join(str(m["content"]) for m in volte[-1] if m.get("role") == "tool"), riletto()


CON_SALDO = ["Data", "Che cosa", "Entrate", "Uscite", "Saldo"]
SALDO = "=E{p}+C{r}-D{r}"
GENNAIO = [(D(2027, 1, 5), "Quote", 100, None, SALDO), (D(2027, 1, 9), "Luce", None, 30, SALDO), (D(2027, 1, 12), "Lotteria", 50, None, SALDO), (D(2027, 1, 20), "Gas", None, 45, SALDO)]
TOMBOLA = {"Data": "31/12/2026", "Che cosa": "Tombola", "Uscite": 200}
for primo in ("=1000+250", "=Anno2026!B1"):   # il primo saldo non conta il movimento della sua riga: la spesa messa li' spariva
    for chiede in ("In registro.xlsx, nei Documenti, mi sono dimenticata la spesa del 31 dicembre 2026, 200 euro di tombola: aggiungila in ordine di data", "In registro.xlsx, nei Documenti, aggiungi la spesa del 31 dicembre 2026, 200 euro di tombola"):
        registro(CON_SALDO, [(D(2027, 1, 1), "Riporto 2026", None, None, primo), *GENNAIO], [[], [None, "In cassa", None, None, "=E6"]], {"Anno2026": [["Saldo finale", 1250]]})
        sa, t = aggiungi(chiede, TOMBOLA)
        ver([x for x in t if x[1] == "In cassa"][0][4] == 1125 and t[1][1] == "Riporto 2026" and "IN FONDO" in sa, f"i 200 euro si contano ({primo}, {'in ordine' in chiede})", (t, sa[-500:]))
registro(CON_SALDO, [(D(2027, 1, 1), "Riporto 2026", None, None, "=1000+250+C{r}-D{r}"), *GENNAIO], [[], [None, "In cassa", None, None, "=E6"]])
sa, t = aggiungi("In registro.xlsx, nei Documenti, aggiungi la spesa del 31 dicembre 2026, 200 euro di tombola", TOMBOLA)
ver(t[1][1] == "Tombola" and [x[4] for x in t[1:7]] == [1050, 1050, 1150, 1120, 1170, 1125] and "al loro posto" in sa, "se il primo saldo conta anche la sua riga, va al suo posto", t)

T = ["Data", "Che cosa", "Importo"]
DIC = [(D(2026, 12, 3), "a", 10), (D(2026, 12, 9), "b", 20), (D(2026, 12, 18), "c", 30), (D(2026, 12, 27), "d", 40)]
GEN = [(D(2027, 1, 4), "e", 50), (D(2027, 1, 8), "f", 60), (D(2027, 1, 9), "g", 70)]
for nome, righe in (("la seconda voce del giorno", [DIC[0], (None, "a bis", 2), *DIC[1:3], (None, "c bis", 5), DIC[3], *GEN]), ("i titoli dei mesi", [(None, "DICEMBRE", None), *DIC, (None, "GENNAIO", None), *GEN]),
                    ("il separatore", [*DIC, ("ANNO 2027", None, None), *GEN]), ("una riga da fissare", [*DIC, ("da fissare", "riunione", 0), *GEN]), ("due separatori", [("ANNO 2026", None, None), *DIC, ("ANNO 2027", None, None), *GEN])):
    for chiede in ("In registro.xlsx, nei Documenti, aggiungi la spesa del 20 dicembre 2026, 25 euro di pane", "In registro.xlsx, nei Documenti, aggiungi la spesa del 20 dicembre 2026, 25 euro di pane, in ordine di data"):
        registro(T, righe)
        prima = riletto()
        sa, t = aggiungi(chiede, {"Data": "20/12/2026", "Che cosa": "Pane", "Importo": 25})
        ver(t[:-1] == prima and t[-1][1] == "Pane" and "IN FONDO" in sa and "senza data" in sa, f"righe senza data: nessuna si muove, e lo si dice ({nome}, {'in ordine' in chiede})", (t, sa[-400:]))
registro(T, [*DIC, *GEN])
sa, t = aggiungi("In registro.xlsx, nei Documenti, aggiungi il 20 dicembre 2026 pane 25 euro e latte 2 euro", {"Data": "20/12/2026", "Che cosa": "Pane", "Importo": 25}, {"Che cosa": "Latte", "Importo": 2})
ver([x[1] for x in t[-2:]] == ["Pane", "Latte"] and "IN FONDO" in sa, "due righe nuove, la seconda senza data: restano insieme", (t, sa[-400:]))

# I saldi di fine mese in un altro foglio
CASSA = [(D(2026, 11, 3), "Quote", 100, None, "=C{r}-D{r}"), (D(2026, 11, 12), "Luce", None, 30, SALDO), (D(2026, 11, 25), "Lotteria", 50, None, SALDO), (D(2026, 12, 4), "Gas", None, 45, SALDO), (D(2026, 12, 20), "Cena", 200, None, SALDO)]
MESI = {"Mesi": [["Mese", "Saldo a fine mese"], ["Novembre", "=Registro!E4"], ["Dicembre", "=Registro!E6"]], "Adesso": [["In cassa", "=Registro!E6"], ["Il doppio", "=B1*2"]]}


def mesi(quando, che_cosa, **quanto):
    registro(CON_SALDO, CASSA, altri=MESI)
    sa, t = aggiungi(f"In registro.xlsx, nei Documenti, ho dimenticato il movimento del {quando}, {che_cosa}: aggiungilo", {"Data": quando, "Che cosa": che_cosa, **quanto})
    return sa, [x[1] for x in t[1:]], [x[1] for x in riletto("Mesi")[1:]], [x[1] for x in riletto("Adesso")]


sa, t, m, adesso = mesi("18/11/2026", "Cancelleria", Uscite=20)
ver(t[-1] == "Cancelleria" and m == [120, 255] and adesso == [255, 510] and "IN FONDO" in sa and "Mesi!B2" in sa and "«Novembre»" in sa and "non le conta" in sa, "il saldo di novembre resta quello di novembre: la riga e' in fondo, e si dice quale conto lo impedisce", (t, m, adesso, sa[-700:]))
sa, t, m, adesso = mesi("10/12/2026", "Carta", Uscite=5)
ver(t[3:] == ["Gas", "Carta", "Cena"] and m == [120, 270] and adesso == [270, 540] and "al loro posto" in sa, "una riga dopo la fine di novembre invece va al suo posto, e i due saldi sono giusti", (t, m, adesso, sa[-400:]))
sa, t, m, adesso = mesi("28/12/2026", "Carta", Uscite=5)
ver(t[-1] == "Carta" and m == [120, 270] and adesso == [270, 540] and "Dall'app: in quel" not in sa, "una spesa di dicembre in piu': il saldo di dicembre la conta", (t, m, adesso))
sa, t, m, adesso = mesi("03/01/2027", "Carta", Uscite=5)
ver(t[-1] == "Carta" and m == [120, 275] and adesso == [270, 540], "una di gennaio no: dicembre resta quello, e «in cassa» e' di adesso", (t, m, adesso))

# Le fatture numerate
FATTURE = [(i, D(2026, 12, 3 * i), f"Ditta {i}", 100 * i + 7) for i in range(1, 9)]
for testa, come in (("N. fattura", lambda i: i), ("Numero", lambda i: f"{i}/2026"), ("Fattura", lambda i: f"FT-{i:03}"), ("Riga", lambda i: i)):
    for chiede in ("Nel registro, registro.xlsx nei Documenti, aggiungi la fattura 9 del 22 dicembre 2026 alla Verdolini, 250 euro", "Nel registro, registro.xlsx nei Documenti, aggiungi in ordine di data la fattura 9 del 22 dicembre 2026 alla Verdolini, 250 euro"):
        registro([testa, "Data", "Cliente", "Importo"], [(come(i), *r) for i, *r in FATTURE])
        sa, t = aggiungi(chiede, {testa: come(9), "Data": "22/12/2026", "Cliente": "Verdolini", "Importo": 250})
        if "in ordine" in chiede:
            ver(t[-2][2] == "Verdolini" and "non sono piu' in fila" in sa, f"se lo chiede si fa, e si dice dei numeri ({testa})", (t, sa[-400:]))
        else:
            ver([x[0] for x in t[1:]] == [come(i) for i in range(1, 10)] and "IN FONDO" in sa and f"«{testa}»" in sa, f"la fattura 9 resta dopo la 8 ({testa})", (t, sa[-400:]))
registro(["Data", "Cliente", "Saldo progressivo"], [(D(2026, 12, 3 * i), f"Ditta {i}", 100 * i) for i in range(1, 8)])
ver(R.fila_rotta([{"Data": D(2026, 12, i), "Importo": 10 * i, "N.": None} for i in range(1, 7)] + [{"Data": D(2026, 12, 2), "Importo": 7, "N.": None}], "Data", 1, False) == "", "importi che crescono non sono una numerazione")

# ================================================================== a caso: cassa col saldo, righe senza data, altri fogli che guardano, totali, numeri in fila. I conti li rifa' questo calcolatore, che di foglio.py non sa niente

class Conti:
    def __init__(self, dati):
        self.formule, self.scritti = (openpyxl.load_workbook(io.BytesIO(dati), data_only=v) for v in (False, True))
        self.fatti = {}

    def casella(self, foglio, c, r):
        if (foglio, c, r) not in self.fatti:
            v = self.formule[foglio].cell(r, c).value
            self.fatti[foglio, c, r] = self.conto(foglio, v[1:]) if isinstance(v, str) and v.startswith("=") else v.date() if isinstance(v, datetime.datetime) else v
        return self.fatti[foglio, c, r]

    def conto(self, foglio, t):
        def uno(m):
            g = m[1] or foglio
            return f"Z({g!r},{numero(m[2])},{m[3]},{numero(m[4])},{m[5]})" if m[4] else f"C({g!r},{numero(m[2])},{m[3]})"
        t = re.sub(r"(?:(\w+)!)?\$?\b([A-Z]{1,2})\$?(\d+)(?::\$?([A-Z]{1,2})\$?(\d+))?\b(?!\()", uno, t)
        t = re.sub(r"(?<![<>=])=(?!=)", "==", t)
        numeri = lambda *a: [x for q in a for x in (q if isinstance(q, list) else [q]) if isinstance(x, (int, float))]  # noqa: E731
        zona = lambda g, a, b, c, d: [self.casella(g, x, y) for y in range(b, d + 1) for x in range(a, c + 1)]  # noqa: E731
        return eval(t, {"__builtins__": {}}, {"Z": zona, "C": lambda g, a, b: 0 if (v := self.casella(g, a, b)) is None else v, "SUM": lambda *a: sum(numeri(*a)), "MIN": lambda *a: min(numeri(*a), default=0), "IF": lambda a, b, c: b if a else c,
                                              "COUNTIF": lambda a, b: sum(x == b for x in a), "INDEX": lambda a, b: a[b - 1]})

    def righe(self, foglio):
        f = self.formule[foglio]
        return [[self.casella(foglio, c, r) for c in range(1, f.max_column + 1)] for r in range(1, f.max_row + 1)]

    def vecchi(self):
        """Le caselle dove c'e' scritto un risultato che non e' quello giusto (vuoto va bene: lo fa Excel)."""
        return [(f.title, c.coordinate, c.value, v, self.scritti[f.title][c.coordinate].value) for f in self.formule for r in f.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=")
                if (s := self.scritti[f.title][c.coordinate].value) is not None and (abs(s - v) > 1e-6 if isinstance(s, (int, float)) and isinstance(v := self.casella(f.title, c.column, c.row), (int, float)) else s != (v := self.casella(f.title, c.column, c.row)))]


NOMI_MESI = ["Settembre", "Ottobre", "Novembre", "Dicembre", "Gennaio", "Febbraio"]
mese = lambda g: (g.year - 2026) * 12 + g.month - 9  # noqa: E731
fine_mese = lambda m: (D(2026 + (m + 8) // 12, (m + 8) % 12 + 1, 1) + datetime.timedelta(31)).replace(day=1) - datetime.timedelta(1)  # noqa: E731


class AcasoFoglio:
    """Un registro inventato: «dati» e' il file, il resto e' quello che ci deve restare vero."""

    def __init__(self, caso, mischiato=False):
        n = caso.randint(7, 14)
        giorni = sorted(D(2026, 9, 1) + datetime.timedelta(caso.randint(0, 170)) for _ in range(n))
        self.saldo, self.in_fila, self.al_contrario = caso.random() < 0.8, caso.random() < 0.25, False
        righe = [[g, f"voce {chr(97 + i)}", *((caso.randint(1, 300), None) if caso.random() < 0.5 else (None, caso.randint(1, 90)))] for i, g in enumerate(giorni)]
        if mischiato:
            caso.shuffle(righe)
        elif not self.saldo and caso.random() < 0.3:
            righe.reverse()
            self.al_contrario = True
        self.buchi = False
        if caso.random() < 0.25:
            for i in caso.sample(range(1, n), caso.randint(1, 2)):
                righe[i][0], self.buchi = None, True
        if not self.saldo and caso.random() < 0.25:
            righe.insert(caso.randint(0, n - 1), caso.choice(([None, "DICEMBRE", None, None], ["ANNO 2027", None, None, None])))
            self.buchi = True
        primo = caso.choice((500, "=400+100", "=Prima!B1", "=500+C{r}-D{r}", "=Prima!B1+C{r}-D{r}", "=C{r}-D{r}"))
        self.avviso = self.saldo and caso.random() < 0.4
        W = openpyxl.Workbook()
        f = W.active
        f.title = "Cassa"
        giu = 1 if self.in_fila else 0
        sposta = lambda t: re.sub(r"(?<![\w!])([A-G])(?=\d)", lambda m: lettera(numero(m[1]) + giu), t)  # noqa: E731
        f.append(["N."] * giu + ["Data", "Che cosa", "Entrate", "Uscite"] + ["Saldo"] * self.saldo + ["Avviso", "Quanti"] * self.avviso)
        for i, r in enumerate(righe, 2):
            formule = ([primo if i == 2 else SALDO] if self.saldo else []) + (['=IF(E{r}<400,"POCO","ok")', '=IF(F{r}="POCO",1,0)'] if self.avviso else [])
            f.append([i - 1] * giu + r + [sposta(x.format(r=i, p=i - 1)) if isinstance(x, str) else x for x in formule])
        u = len(righe) + 1
        f.append([])
        f.append([None] * giu + [None, "Totale", sposta(f"=SUM(C2:C{u})"), sposta(f"=SUM(D2:D{u})")])
        W.create_sheet("Prima").append(["Saldo", 500])
        g = W.create_sheet("Riassunto")
        self.mesi = {}
        if self.saldo:
            f.append([None] * giu + [None, "In cassa", None, None, sposta(f"=E{u}")])
            S = lettera(5 + giu)
            g.append(["Adesso", f"=Cassa!{S}{u}"])
            g.append(["Il piu' basso", f"=MIN(Cassa!{S}2:{S}{u})"])
            if self.avviso:
                g.append(["Volte sotto", f'=COUNTIF(Cassa!{lettera(6 + giu)}2:{lettera(6 + giu)}{u},"POCO")'])
            if caso.random() < 0.5 and not self.buchi:
                for m in sorted({mese(r[0]) for r in righe}):
                    self.mesi[NOMI_MESI[m]] = m
                    g.append([NOMI_MESI[m], f"=Cassa!{S}{max(i for i, r in enumerate(righe, 2) if mese(r[0]) == m)}"])
            if caso.random() < 0.1:
                g.append(["La quarta", f"=INDEX(Cassa!{S}2:{S}{u},4)"])
        if caso.random() < 0.2:
            i = caso.randint(2, u)
            g.append(["Proprio quella", f"=Cassa!{lettera(4 + giu)}{i}"])
        for r in f.iter_rows(min_row=2):
            r[giu].number_format = "dd/mm/yyyy"
        b = io.BytesIO()
        W.save(b)
        self.dati, self.vecchie, self.giu = F.riempi_conti(b.getvalue()), righe, giu

    def letto(self, dati):
        """({voce: le sue caselle scritte a mano}, le voci in fila, {conto: valore}, i risultati vecchi)."""
        conti = Conti(dati)
        t = conti.righe("Cassa")
        corpo = t[1:next(i for i, r in enumerate(t) if r[1 + self.giu] == "Totale")]
        chi = lambda r: r[1 + self.giu] or r[self.giu]  # noqa: E731
        fuori = {r[0]: r[1] for r in conti.righe("Riassunto") if r[0]}
        for r in t:
            if r[1 + self.giu] in ("Totale", "In cassa"):
                fuori[r[1 + self.giu]] = tuple(r[2 + self.giu:5 + self.giu])
        return {chi(r): r[:4 + self.giu] for r in corpo if chi(r)}, [chi(r) for r in corpo if chi(r)], fuori, conti.vecchi(), {chi(r): r[self.giu] for r in corpo if chi(r)}


def computer(dove):
    """Il PC, senza il PC: foglio.fai col racconto di nel_foglio."""
    async def chiedi(a):
        try:
            dove[0], r = F.fai(dove[0], "cassa.xlsx", {k: v for k, v in a.items() if k not in ("azione", "file")})
        except F.GiaCosi as exc:
            return {"ok": True, "quanti": 0, "testo": str(exc)}
        except F.Errore as exc:
            return {"ok": False, "errore": f"cassa.xlsx: {exc}. Non ho cambiato niente."}
        return {"ok": True, "quanti": 1, "righe": len(r["righe"]), "testo": nel_foglio.racconto(a["che"], r, "cassa.xlsx")}
    return chiedi


uguali = lambda a, b: a == b or isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) < 1e-6  # noqa: E731
rotti, visti = [], {"al loro posto": 0, "in fondo, e lo dice": 0, "gia' in ordine": 0, "come dice lui": 0, "ordinati": 0, "non si puo'": 0}
for seme in range(200):   # una o piu' righe in piu', e poi l'ordine
    caso = random.Random(seme)
    q = AcasoFoglio(caso)
    righe0, fila0, fuori0, _v, _g = q.letto(q.dati)
    nuove = [{"Data": f"{g:%d/%m/%Y}", "Che cosa": f"nuova {chr(97 + i)}", caso.choice(("Entrate", "Uscite")): caso.randint(1, 90)} for i, g in enumerate(D(2026, 9, 1) + datetime.timedelta(caso.randint(0, 190)) for _ in range(caso.randint(1, 3)))]
    chiede = caso.choice(("aggiungi questi movimenti", "aggiungi questi movimenti", "aggiungi questi movimenti in ordine di data", "aggiungi questi movimenti in fondo"))
    dove = [q.dati]
    pc, a = computer(dove), {"azione": "foglio", "file": ["cassa.xlsx"], "che": "aggiungi", "foglio": "Cassa", "righe": nuove}
    esito = asyncio.run(pc(a))
    if not esito["ok"]:
        rotti.append((seme, "non ha aggiunto", esito))
        continue
    testo = f"«cassa.xlsx»\n{attachments.parole_del_file(dove[0], 'cassa.xlsx')[0]}"
    nota = asyncio.run(R.dopo({}, a, esito, testo, chiede, pc))
    righe1, fila1, fuori1, vecchi, giorni = q.letto(dove[0])
    piu = sum(x.get("Entrate", 0) for x in nuove), sum(x.get("Uscite", 0) for x in nuove)
    no = lambda perche, *altro: rotti.append((seme, perche, chiede, nota[:300], fila1, *altro))  # noqa: E731, B023
    if {k: v for k, v in righe1.items() if k in righe0} != righe0 or [x for x in fila1 if x in righe0] != fila0:
        no("le righe di prima sono cambiate, o non sono piu' nel loro ordine", righe0, righe1)
    if vecchi:
        no("risultati vecchi", vecchi)
    if not all(map(uguali, fuori1["Totale"][:2], (fuori0["Totale"][0] + piu[0], fuori0["Totale"][1] + piu[1]))):
        no("il totale", fuori0, fuori1)
    if q.saldo and not (uguali(fuori1["In cassa"][2], fuori0["In cassa"][2] + piu[0] - piu[1]) and uguali(fuori1["Adesso"], fuori1["In cassa"][2])):
        no("soldi spariti", fuori0, fuori1)
    if not uguali(fuori1.get("Proprio quella"), fuori0.get("Proprio quella")) or not uguali(fuori1.get("La quarta"), fuori0.get("La quarta")):
        no("un altro foglio guarda un'altra riga", fuori0, fuori1)
    date = [g for x in fila1 if isinstance(g := giorni[x], D)]
    a_posto = date == sorted(date, reverse=q.al_contrario) and not (q.buchi and fila1[-1].startswith("voce"))
    for nome, m in q.mesi.items():   # il saldo di fine mese: giusto, oppure com'era e Jack sa che la riga e' rimasta fuori
        giusto = fuori0[nome] + sum(x.get("Entrate", 0) - x.get("Uscite", 0) for x in nuove if datetime.datetime.strptime(x["Data"], "%d/%m/%Y").date() <= fine_mese(m))
        if not uguali(fuori1[nome], giusto) and not (uguali(fuori1[nome], fuori0[nome]) and ("IN FONDO" in nota or "in fondo" in chiede)):
            no(f"il saldo di {nome}", fuori0, fuori1, giusto)
    if q.in_fila and "in ordine" not in chiede and [x for x in fila1 if x.startswith("nuova")] != fila1[-len(nuove):]:
        no("la fila dei numeri si e' rotta")
    if "in fondo" in chiede:
        visti["come dice lui"] += 1
        if nota or fila1 != fila0 + [x["Che cosa"] for x in nuove]:
            no("le voleva in fondo")
    elif a_posto:
        visti["al loro posto" if "al loro posto" in nota else "gia' in ordine"] += 1
        if "IN FONDO" in nota and not q.buchi:
            no("sono in ordine, e dice di no")
    else:
        visti["in fondo, e lo dice"] += 1
        if "IN FONDO" not in nota or fila1 != fila0 + [x["Che cosa"] for x in nuove]:
            no("non sono in ordine, e non lo dice")
ver(not rotti, "duecento registri a caso, con righe in piu': ogni numero che non riguarda le righe nuove e' quello di prima", (len(rotti), rotti[:2]))
quanti = len(rotti)
for seme in range(1000, 1070):   # «mettimi in ordine questo foglio»: si fa giusto, o si dice di no
    caso = random.Random(seme)
    q = AcasoFoglio(caso, mischiato=True)
    righe0, fila0, fuori0, _v, _g = q.letto(q.dati)
    dove = [q.dati]
    esito = asyncio.run(computer(dove)({"azione": "foglio", "che": "ordina", "foglio": "Cassa", "colonna": caso.choice(("Data", "Entrate", "Che cosa")), "al_contrario": caso.random() < 0.3}))
    visti["ordinati" if esito["ok"] else "non si puo'"] += 1
    righe1, fila1, fuori1, vecchi, _g = q.letto(dove[0])
    cambiati = {k: (fuori0[k], v) for k, v in fuori1.items() if k not in ("Il piu' basso", "Volte sotto") and not (all(map(uguali, v, fuori0[k])) if isinstance(v, tuple) else uguali(v, fuori0[k]))}
    if righe1 != righe0 or vecchi or cambiati or not esito["ok"] and len(esito["errore"]) < 80:
        rotti.append((seme, "ordinando", vecchi, cambiati, esito, fila0, fila1))
ver(len(rotti) == quanti, "settanta messi in ordine: le righe intere, e fuori di li' nessun numero cambia", (len(rotti) - quanti, rotti[quanti:quanti + 2]))
quanti = len(rotti)
for seme in range(2000, 2040):   # «mettila dopo la voce c»: le righe in mezzo si contano
    caso = random.Random(seme)
    q = AcasoFoglio(caso)
    righe0, fila0, fuori0, _v, _g = q.letto(q.dati)
    dove, quale, quanto = [q.dati], caso.choice([x for x in fila0 if x.startswith("voce")]), caso.randint(1, 90)
    esito = asyncio.run(computer(dove)({"azione": "foglio", "che": "aggiungi", "foglio": "Cassa", "quale": quale, "righe": [{"Data": "15/10/2026", "Che cosa": "nuova a", "Uscite": quanto}]}))
    righe1, fila1, fuori1, vecchi, _g = q.letto(dove[0])
    if not esito["ok"] or vecchi or [x for x in fila1 if x in righe0] != fila0 or fila1[fila0.index(quale) + 1] != "nuova a" or not uguali(fuori1["Totale"][1], fuori0["Totale"][1] + quanto) or not uguali(fuori1.get("Proprio quella"), fuori0.get("Proprio quella")) \
            or q.saldo and not (uguali(fuori1["In cassa"][2], fuori0["In cassa"][2] - quanto) and uguali(fuori1["Adesso"], fuori1["In cassa"][2])):
        rotti.append((seme, "in mezzo", quale, quanto, vecchi, fuori0, fuori1, fila1, esito))
ver(len(rotti) == quanti, "quaranta righe messe in mezzo: il saldo e i totali le contano", (len(rotti) - quanti, rotti[quanti:quanti + 2]))
ver(all(v >= 8 for v in visti.values()), "e ce n'erano di tutti i tipi", visti)
print(visti)
fine()
