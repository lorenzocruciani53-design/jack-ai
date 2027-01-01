"""I conti riga per riga li scrive un'AI e li fa il computer, in un recinto (1/1/2027)."""
import io
import json
import time

from casa_finta import DOC, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import conti_a_programma as C, foglio, programmino as P, ufficio


def esce(codice, **nomi):
    return P.esegui(codice, nomi)


def fermo(codice, **nomi) -> str:
    prima = time.monotonic()
    try:
        P.esegui(codice, nomi)
    except P.Fermo as e:
        return str(e) if time.monotonic() - prima < 4 else "TROPPO LENTO"
    return ""


# ---- quello che deve saper fare
ver(esce("t = 0\nfor i in range(10):\n    if i % 2:\n        continue\n    t += i\nelse:\n    t += 100")["t"] == 120, "cicli e condizioni")
ver(esce("def voto(v):\n    if v is None:\n        return None\n    s = str(v).strip()\n    piu = 0\n    if s.endswith('+'):\n        piu, s = 0.25, s[:-1]\n    elif s.endswith('-'):\n        piu, s = -0.25, s[:-1]\n    n = numero(s)\n    return None if n is None else n + piu\nx = [voto(v) for v in (7, 6.5, '6-', '7+', 'ass.', None, '8,5')]")["x"] == [7, 6.5, 5.75, 7.25, None, None, 8.5], "i voti coi segni")
ver(esce("e, u = ore('20:30'), ore('00:30')\nif u < e:\n    u += 24\nx = u - e")["x"] == 4, "le ore dopo mezzanotte")
ver(esce("x = (round(6.125, 2), round(2.5), round(-2.5), round(7), round(1234.5, -2), round(8.4583333, 2))")["x"] == (6.13, 3, -3, 7, 1200, 8.46), "si arrotonda come a scuola")
ver(esce("d = data('13/12/2026')\nx = (d.weekday(), d == data(2026, 12, 13), (data('2026-12-26') - d).days, f'{2.5:.2f}')")["x"] == (6, True, 13, "2.50"), "le date")
ver(esce("x = (durata('20:30:00', '00:30:00'), durata('9:00', '11:45'), durata('boh', '9:00'))")["x"] == (4, 2.75, None), "le ore fra due orari, anche di notte")
RIGHE = {"m": [P.Riga({"Vino": "Bellone", "Quantità": 3})]}
ver("'Annata' in quel foglio non c'e'. Ci sono: 'Vino', 'Quantità'" in fermo("x = [r.get('Annata') for r in fogli['m']]", fogli=RIGHE) and esce("x = [r.get('Vino') for r in fogli['m']]", fogli=RIGHE)["x"] == ["Bellone"], "una colonna che non c'è si dice")
ver(esce("x = [festivo(g) for g in ('2026-12-08', '13/12/2026', '2026-12-26', '2026-12-11', '2026-04-06', 'boh')]")["x"] == [True, True, True, False, True, False], "le feste")
ver(esce("gruppi = {}\nfor r in righe:\n    gruppi.setdefault(r['a'], []).append(r['n'])\nx = sorted(gruppi.items(), key=lambda c: -sum(c[1]))\ny = {k: max(v) for k, v in gruppi.items() if len(v) > 1}\nz = sum(r['n'] for r in righe if r.get('a') in ('p', 'q'))", righe=[{"a": "p", "n": 2}, {"a": "q", "n": 9}, {"a": "p", "n": 3}]) | {"gruppi": 0, "righe": 0} ==
    {"gruppi": 0, "righe": 0, "r": {"a": "p", "n": 3}, "x": [("q", [9]), ("p", [2, 3])], "y": {"p": 3}, "z": 14}, "dizionari, ordine, funzioni piccole")
ver(esce("try:\n    x = float('ciao')\nexcept ValueError:\n    x = None\nimport datetime")["x"] is None, "un errore previsto")
# ---- quello che non deve mai poter fare
for c in ("import os", "from os import system", "open('a')", "__import__('os')", "x = ().__class__", "x = ''.__class__.__mro__", "x = 'a'.format(1)", "x = '{0.__class__}'.format(1)", "eval('1')", "exec('1')", "globals()", "getattr(1, 'real')", "x = (lambda: 0).__globals__", "class A:\n    pass", "with open('a') as f:\n    pass",
          "x = fogli.__class__", "def f():\n    yield 1\nx = f()", "x = len.__self__", "x = '%s' % fogli", "raise ValueError('x')", "x = data('2026-01-01').strftime('%999999999d')", "x = data('2026-01-01').strftime('%c')", "x = str(fogli)", "x = str(len)", "x = f'{numero}'", "__sopra__ = [fogli]", "def f(__sopra__):\n    return 1", "from datetime import sys", "import datetime\nx = datetime.sys", "x = str.format('{0.__class__}', 1)",
          "x = [1].append.__self__", "x = type(numero)", "x = 'a'.encode()", "x = (1).to_bytes(9, 'big')", "import re\nx = re.sub('a', 'b', 'c')", "x = math.factorial(99999)", "x = ''.maketrans('a', 'b')", "lambda *a: a", "x = ~1", "(lambda: 1).x = 2", "x = data('2026-01-01').ctime()", "x = __mondo__", "async def f():\n    pass", "@len\ndef f():\n    pass", "x = f'{1:>9999999999}'"):
    ver(fermo(c, fogli={"a": [1]}), f"non si può: {c[:45]!r}", c)
for nome, c in (("ciclo infinito", "while True:\n    pass"), ("numero enorme", "x = 9\nwhile True:\n    x = x * x"), ("potenza enorme", "x = 9 ** 9999999"), ("testo enorme", "x = 'a' * 999999999"), ("lista enorme", "x = [0] * 999999999"), ("lista che raddoppia", "x = [0]\nwhile True:\n    x = x + x"),
                ("liste dentro a liste", "x = [1]\nfor i in range(200):\n    x = [x, x]\ny = x == [x, x]"), ("tuple dentro a tuple", "x = (1,)\nfor i in range(200):\n    x = (x, x)\ny = {x: 1}"), ("somme ripetute", "x = list(range(50000))\nfor i in range(100000):\n    y = sum(x)"), ("funzione che chiama se stessa", "def f(n):\n    return f(n + 1)\nf(0)"),
                ("testo che cresce", "x = 'ab'\nfor i in range(60):\n    x = x.replace('a', 'aa')"), ("ordinare mille volte", "x = list(range(50000))\nfor i in range(100000):\n    y = sorted(x)"), ("parentesi", "x = " + "(" * 3000 + "1" + ")" * 3000), ("meno", "x = " + "-" * 9000 + "1")):
    ver(fermo(c) not in ("", "TROPPO LENTO"), f"si ferma presto: {nome}", fermo(c))

# Quello che un programma ostile puo' provare: ognuno di questi, prima, o si prendeva piu' di 600 mega, o girava per piu' di nove secondi, o faceva cadere tutto il processo (le tuple, una dentro l'altra cinquantamila volte)
ANNIDA = "x = [1]\nfor i in range(60):\n    x = [x, x]\n"
for nome, c in (("liste grandi tenute", "x = [[0] * 60000 for i in range(50000)]"), ("testi grandi tenuti", "x = ['a' * 59000 + str(i) for i in range(50000)]"), ("extend di un range", "x = []\nwhile True:\n    x.extend(range(60000))"), ("tanti insiemi", "x = [set() for i in range(300)]\nfor s in x:\n    s.update(range(60000))"),
                ("zfill", "x = '1'.zfill(3000000000)"), ("join", "x = ('a' * 60000).join(['b'] * 60000)"), ("stelle", "x = [0] * 60000\ny = [" + "*x," * 2500 + "]"), ("for e break", "while True:\n    for a in range(60000):\n        break"), ("zip di range", "while True:\n    zip(range(60000), range(60000))"),
                ("maiuscole", "x = 'È' * 60000\nwhile True:\n    x.lower()"), ("mezzo in range", "r = range(60000)\nwhile True:\n    0.5 in r"), ("in values", "d = {i: i for i in range(50000)}\nwhile True:\n    -1 in d.values()"), ("dizionari uniti", "d = {i: i for i in range(50000)}\nwhile True:\n    d | d"),
                ("chiavi annidate", "def f(v):\n    x = [v]\n    for i in range(40):\n        x = [x, x]\n    return x\ny = sorted([1, 1], key=f)"), ("interi che si scontrano", "x = [i * 2305843009213693951 for i in range(59000)]\ny = set(x)"), ("tuple in fondo al pozzo", "x = (1,)\nfor i in range(50000):\n    x = (x,)\ny = {x: 1}"),
                ("mille nomi", "\n".join(f"a{i}=0" for i in range(1500)) + "\nwhile 1:[0 for _ in ()]"), ("min di range", "while True:\n    min(range(60000))"), ("spacchettare", "while True:\n    try:\n        a, b = range(60000)\n    except ValueError:\n        pass"), ("pop in testa", "x = [0] * 60000\nwhile True:\n    x.pop(0)\n    x.append(0)"),
                ("partition", "x = 'a' * 60000\ny = []\nwhile True:\n    y.append(x.partition('a'))"), ("finally", "def f():\n    try:\n        return 1\n    finally:\n        while True:\n            pass\nf()")):
    ver(fermo(c) not in ("", "TROPPO LENTO"), f"si ferma presto: {nome}", fermo(c))
for f in ("numero", "ore", "data", "festivo"):
    prima = time.monotonic()
    esce(ANNIDA + f"y = {f}(x)")
    ver(time.monotonic() - prima < 2, f"{f}() di liste una dentro l'altra")

# ---- i programmi che un'AI scrive davvero, e quello che farebbe Python
DUE = [{"c": "A", "n": 3, "d": P.data(2026, 12, 30)}, {"c": "B", "n": 7, "d": P.data(2027, 1, 2)}, {"c": "A", "n": None, "d": None}]
for codice, x in (("from collections import defaultdict\nd = defaultdict(list)\nfor r in f:\n    d[r['c']].append(r['n'])\nx = dict(d)", {"A": [3, None], "B": [7]}), ("from collections import Counter\nx = Counter(r['c'] for r in f).most_common(1)", [("A", 2)]),
                  ("x = next((r['n'] for r in f if r['c'] == 'B'), None), next((1 for r in f if r['c'] == 'Z'), 'no')", (7, "no")), ("x = any(r['n'] > 2 for r in f)", True), ("t = {'a': 1, 'b': 5}\nx = max(t, key=t.get), sorted(['b', 'A'], key=str.lower)", ("b", ["A", "b"])),
                  ("from datetime import timedelta\nd = f[0]['d'] + timedelta(days=30)\nx = d.strftime('%d/%m/%Y'), f'{d:%d/%m}', (d - f[1]['d']).days", ("29/01/2027", "29/01", 27)), ("import math\nx = math.ceil(7 / 6), divmod(41, 6)", (2, (6, 5))), ("x = round(1000 * 0.01 / (1 - (1 + 0.01) ** -240), 2)", 11.01),
                  ("x = [n for v in ('3', 'a') if (n := numero(v))]", [3.0]), ("d = {'a': 1, 'b': 2}\ndel d['a']\nx = d", {"b": 2}), ("def v(s):\n    match s:\n        case 'sì' | 'si':\n            return 1\n        case None:\n            return 0\n        case _:\n            return s\nx = [v(s) for s in ('si', None, 4)]", [1, 0, 4]),
                  ("def f():\n    c = 0\n    def g():\n        nonlocal c\n        c += 1\n    g(); g()\n    return c\nx = f()", 2), ("a, *b = [1, 2, 3]\nx = a, b, sum([[1], [2]], [])", (1, [2, 3], [1, 2])), ("def agg(l):\n    l += [1]\na = []\nagg(a)\nagg(a)\nx = a", [1, 1]),
                  ("q = [3]\nx = []\nfor v in q:\n    x.append(v)\n    if v:\n        q.append(v - 1)", [3, 2, 1, 0]), ("p = []\ndef g():\n    try:\n        return 1\n    finally:\n        p.append(2)\nx = g(), p", (1, [2])), ("x = f'{1234.5:,.2f}', f'{0.256:.1%}', f'{7:>3}', f'{\"a\"!r}'", ("1,234.50", "25.6%", "  7", "'a'")),
                  ("x = [(-r['n'], r['c']) for r in sorted(f, key=lambda r: (r['n'] is None, r['n'])) if r['n']]", [(-3, "A"), (-7, "B")]), ("g = (v * 2 for v in range(3))\nx = next(g), list(g), list(g)", (0, [2, 4], [])), ("try:\n    x = (5).strip()\nexcept AttributeError:\n    x = 'numero'", "numero"),
                  ("x = sorted({'a', 'b'} ^ {'b', 'c'}), sorted({1: 2}.keys() & {1, 5})", (["a", "c"], [1])), ("x = isinstance(2.5, int | float), type('a') == str", (True, True)), ("x = sum(m['n'] or 0 for r in range(600) for m in f)", 6000)):
    try:
        y = esce(codice, f=DUE)["x"]
    except P.Fermo as e:
        y = f"FERMO {e}"
    ver(y == x, f"come Python: {codice[:60]!r}", y)
ver("global t" in fermo("t = 0\ndef f(n):\n    t += n\nf(3)"), "un totale di fuori senza «global»: lo dice, non resta a zero")
ver(esce("a = [{'k': i % 300, 'q': i} for i in range(600)]\nx = [sum(m['q'] for m in a if m['k'] == k) for k in range(300)]")["x"][1] == 302, "due fogli incrociati, seicento per trecento: non è un ciclo che non finisce")
ver([P.numero(v) for v in ("€ 1.234,50", "1,234.50", "+3", "1.125", "6-", "8 +", "30-", "31-", "100-", "45,90-", "12,50-", "6½", "3B", "€ 6-")] == [1234.5, 1234.5, 3, 1125, 6, 8, 30] + [None] * 7 and P.numero("1.125", True) == 1.125, "i numeri come si scrivono", [P.numero(v) for v in ("€ 1.234,50", "1,234.50", "+3", "1.125", "6-", "8 +", "30-", "31-", "100-", "45,90-", "12,50-", "6½", "3B", "€ 6-")])
ver([P.ore(v) for v in ("9", "14.30", "8.75", "9:61", 9.5)] == [9, 14.5, None, None, 9.5], "gli orari")

# ---- i dati
VOTI = """[Foglio: Primo quadrimestre]
Classe 3B - Italiano
Scritti | Orali
N. | Alunno | 15/10 | 12/11 | 10/12 | 1° | 2° | Media
1 | Bassi Nora | 7 | 6.5 | 7 | 8
2 | Conti Ivan | 5 | 6- | 6 | 6 | 6+
3 | Greco Andrea | ass. | 6 | (vuota) | 7
[Foglio: Assenze]
Alunno | Ore di assenza
Bassi Nora | 4
Conti Ivan | 11
"""
t = C.tabelle(VOTI)
ver(list(t) == ["Primo quadrimestre", "Assenze"] and t["Primo quadrimestre"][0] == {"N.": 1, "Alunno": "Bassi Nora", "15/10": 7, "12/11": 6.5, "10/12": 7, "1°": 8, "2°": None, "Media": None} and t["Primo quadrimestre"][1]["12/11"] == "6-" and len(t["Assenze"]) == 2, "le tabelle dal testo", t)
for chiesto, si in (("mi riempi la colonna Media? Lo scritto vale il doppio", True), ("accanto a ogni giorno metti le ore e sotto il totale", True), ("quante bottiglie sono rimaste, vino per vino", True), ("metti gli alunni in ordine alfabetico", False), ("che cosa c'è scritto in questo file?", False), ("aggiungi una riga con Rita Villa", False)):
    ver(C.serve({}, chiesto, VOTI) == si, f"{'servono' if si else 'non servono'} conti: {chiesto}")
ver(not C.serve({}, "mi riempi la colonna Media?", "Cara Ines, ti scrivo per la media dei voti."), "senza una tabella niente")
ver(C.sopra(VOTI) == {"Primo quadrimestre": "Classe 3B - Italiano / Scritti | Orali", "Assenze": ""}, "che cosa c'è scritto sopra alla tabella", C.sopra(VOTI))
ver("(sopra alla tabella c'e' scritto: Classe 3B - Italiano / Scritti | Orali)" in C.domanda("x", t, titoli=C.sopra(VOTI))[1]["content"], "e arriva a chi scrive il programma")
d = C.domanda("la media di ognuno", t)
ver("'12/11': '6-'" in d[1]["content"] and "fogli['Assenze'] = 2 righe" in d[1]["content"] and len(C.domanda("x", t, "KeyError: 'a'", "righe = 1")) == 4, "la domanda porta i dati")
MEDIE = """```python
def voto(v):
    if v is None:
        return None
    s, piu = str(v).strip(), 0
    if s.endswith('+'):
        s, piu = s[:-1], 0.25
    elif s.endswith('-'):
        s, piu = s[:-1], -0.25
    n = numero(s)
    return None if n is None else n + piu
righe = []
for r in fogli['Primo quadrimestre']:
    scritti = [v for v in (voto(r[c]) for c in ('15/10', '12/11', '10/12')) if v is not None]
    orali = [v for v in (voto(r[c]) for c in ('1°', '2°')) if v is not None]
    quanti = len(scritti) + len(orali)
    media = round((2 * sum(scritti) + sum(orali)) / (2 * len(scritti) + len(orali)), 2) if quanti >= 3 else None
    righe.append({'chi': r['Alunno'], 'Media': media, 'voti': quanti})
totali = {}
note = ['gli scritti valgono il doppio', 'ass. non conta']
```"""
c = C.fai(C.codice(MEDIE), t)
ver([r["Media"] for r in c["righe"]] == [7.0, 5.72, None], "le medie giuste", c)
ver("- Bassi Nora: Media 7, voti 4" in C.nota(c) and "- Greco Andrea: Media (vuota), voti 2" in C.nota(c) and "gli scritti valgono il doppio" in C.nota(c), "come si legge", C.nota(c))
pr = C.pronte(c, t, "Documenti/voti.xlsx", "mi riempi la colonna Media?")
ver(len(pr) == 1 and json.loads(pr[0]) == {"file": ["Documenti/voti.xlsx"], "foglio": "Primo quadrimestre", "che": "compila", "righe": [{"Alunno": "Bassi Nora", "Media": 7}, {"Alunno": "Conti Ivan", "Media": 5.72}], "solo_vuote": True} and pr[0] in C.nota(c, pr), "la chiamata già pronta, senza chi resta vuoto", pr)
ORE = "[Foglio: Dicembre]\nGiorno | Entrata | Uscita\n2026-12-01 00:00:00 | 09:00:00 | 12:00:00\n2026-12-04 00:00:00 | 09:00:00 | 12:30:00\n2026-12-08 00:00:00 | 20:30:00 | 00:30:00"
o = C.fai("righe = []\nfor r in fogli['Dicembre']:\n    e, u = ore(r['Entrata']), ore(r['Uscita'])\n    h = u - e + (24 if u < e else 0)\n    righe.append({'chi': r['Giorno'], 'ore': h, 'paga': h * (14 if festivo(r['Giorno']) else 10)})\ntotali = {'ore': sum(r['ore'] for r in righe)}\nnote = []", C.tabelle(ORE))
pr = [json.loads(x) for x in C.pronte(o, C.tabelle(ORE), "Documenti/ore.xlsx", "mi metti accanto a ogni giorno le ore?")]
ver([x["valori"] for x in pr] == [[3, 3.5, 4], [30, 35, 56]] and pr[0]["nome_colonna"] == "Ore" and pr[0]["che"] == "colonna", "una colonna nuova, un valore per riga", pr)
ver(not C.pronte(o, C.tabelle(ORE), "Documenti/ore.xlsx", "quante ore ha fatto ogni giorno?") and not C.pronte(o, C.tabelle(ORE), "Documenti/ore.pdf", "metti le ore accanto"), "niente da scrivere: niente chiamata")
ver(not C.pronte({**o, "righe": o["righe"][::-1]}, C.tabelle(ORE), "Documenti/ore.xlsx", "metti accanto le ore"), "se l'ordine non è quello del foglio, niente chiamata")
ver(C.codice("NIENTE") == "" and C.codice("Non servono conti.") == "" and C.codice("righe = []") == "righe = []", "quando non servono")
for brutto in ("righe = [{'chi': 'a', 'Ore': -20}]", "righe = []\ntotali = {}", "righe = [{'chi': 'a'}]", "righe = fogli['Secondo']"):
    try:
        C.fai(brutto, t)
        ver(False, f"senza risultati non vale: {brutto}")
    except P.Fermo:
        ver(True, f"senza risultati non vale: {brutto}")

# ---- le tabelle come capitano
T = lambda *righe, f="A": C.tabelle(f"[Foglio: {f}]\n" + "\n".join(righe)).get(f)  # noqa: E731
ver(T("Codice | Taglia | Pezzi", "A1 | S|M | 3", "A2 | L | 4") == [{"Codice": "A1", "Taglia": "S|M", "Pezzi": 3}, {"Codice": "A2", "Taglia": "L", "Pezzi": 4}], "una barra dentro a una casella", T("Codice | Taglia | Pezzi", "A1 | S|M | 3", "A2 | L | 4"))
ver(T("Codice | Taglia | Pezzi", "A1 | S | 3", "A2 | L | XL | 4", "A3 | M | 5", "A4 | S | 6") is None and T("Codice | Colore", "A1 | rosso", "A2 | blu | verde", "A3 | nero", "A4 | giallo") is None, "una casella con « | » dentro: non si sa che cosa va dove, e non si conta")
ver(T("Nome | Pezzi", "Ada | x | 3", "Bea | y | 4", "Ciro | z | 5") is None, "una colonna senza nome in mezzo: la prima riga di dati non diventa la testa")
ver(T("Gennaio | Febbraio", "Ada | 3 | 4", "Bea | 5 | 6") == [{"colonna 1": "Ada", "Gennaio": 3, "Febbraio": 4}, {"colonna 1": "Bea", "Gennaio": 5, "Febbraio": 6}], "i mesi in cima, e sopra ai nomi niente", T("Gennaio | Febbraio", "Ada | 3 | 4", "Bea | 5 | 6"))
ver(T("Codice | Note | Pezzi", "A1 | uno", "due", "tre | 3", "A2 | (vuota) | 4") == [{"Codice": "A1", "Note": "uno due tre", "Pezzi": 3}, {"Codice": "A2", "Note": None, "Pezzi": 4}], "una casella con tre righe dentro resta una", T("Codice | Note | Pezzi", "A1 | uno", "due", "tre | 3", "A2 | (vuota) | 4"))
ver(T("Prodotto | 2025 | 2026", "Miele | 10 | 20", "Olio | 1 | 2") == [{"Prodotto": "Miele", "2025": 10, "2026": 20}, {"Prodotto": "Olio", "2025": 1, "2026": 2}], "gli anni in cima")
x = T("Nome | CAP | Prezzo | Entrata", "Ada | 00185 | 950,00 | 14.30", "Bea | 20135 | 1.250 | 09.15")
ver([(r["CAP"], r["Prezzo"], r["Entrata"]) for r in x] == [("00185", 950.0, "14:30"), ("20135", 1250.0, "09:15")], "una colonna si legge tutta nello stesso modo", x)
x = T("Articolo | Peso", "Viti | 1.125", "Dadi | 2.5")
ver([r["Peso"] for r in x] == [1.125, 2.5], "i numeri veri di Excel restano quelli", x)
ver(len(T("N | Ore", *(f"n{i} | 2" for i in range(900)))) == 900 and T("N | Ore", *(f"n{i} | 2" for i in range(5200))) is None, "novecento righe si contano tutte (erano le prime seicento); cinquemila e più nessuna")
MESI = "\n".join(f"[Foglio: Mese {m}]\nGiorno | Ore\n" + "\n".join(f"{g}/{m}/2026 | {g % 9}" for g in range(1, 29)) for m in range(1, 13))
ver(len(C.tabelle(MESI)) == 12 and "fogli['Mese 12']" in C.domanda("x", C.tabelle(MESI))[1]["content"], "dodici mesi: ci sono tutti, anche per chi scrive il programma")
for t_ in ("|" * 200_000, " | " * 66_000, "a | " * 50_000, "[Foglio: A]\n" + "a | b\n" * 33_000, "0" * 200_000 + " | a\nb | c\nd | e", " " * 200_000, "[Foglio: " * 20_000):
    prima = time.perf_counter()
    C.tabelle(t_), C.sopra(t_), C.serve({}, "la media di ognuno " + t_, t_), C.codice(t_)
    ver(time.perf_counter() - prima < 0.5, f"un testo enorme: {t_[:12]!r}", time.perf_counter() - prima)

# ---- i voti che il programma non legge
SEI = C.tabelle("[Foglio: Voti]\nAlunno | S1 | S2 | S3 | O1 | O2 | Media\nConti Ivan | 5 | 6- | 6 | 6 | 6+ | (vuota)\nNeri Ada | 9- | 9 | (vuota) | 9 | 6+ | (vuota)\nBassi Nora | 5 | 7 | 8+ | 8 | (vuota) | (vuota)\nRiva Ugo | 5- | 5+ | 4 | 8+ | 5+ | (vuota)\nMoro Lea | 7 | 8+ | 8- | 8- | 7 | (vuota)\nSala Pio | 6+ | 5+ | ass. | 7- | 6- | (vuota)")
SEGNI = """def voto(v):
    n = numero(v)
    if n is None:
        return None
    s = str(v).strip()
    return n + (0.25 if s.endswith('+') else -0.25 if s.endswith('-') else 0)
righe = []
for r in fogli['Voti']:
    tot = pesi = 0
    for c, p in (('S1', 2), ('S2', 2), ('S3', 2), ('O1', 1), ('O2', 1)):
        v = voto(r[c])
        if v is None:
            continue
        tot += v * p
        pesi += p
    righe.append({'chi': r['Alunno'], 'Media': round(tot / pesi, 2)})"""
x = C.fai(SEGNI, SEI)
ver([r["Media"] for r in x["righe"]] == [5.72, 8.46, 6.93, 5.19, 7.59, 5.92] and x["persi"] == [], "i voti col segno si leggono, e il segno conta", x)
CONTA = C.tabelle("[Foglio: Cassa]\nVoce | Euro\nLuce | 45,90-\nGas | 30,00\nResto | 3½\nAltro | 3")
SALTA = "righe = []\nfor r in fogli['Cassa']:\n    v = numero(r['Euro'])\n    if v is None:\n        continue\n    righe.append({'chi': r['Voce'], 'euro': v})"
try:
    C.fai(SALTA, CONTA)
    no = ""
except P.Fermo as e:
    no = str(e)
ver("«45,90-» (in «Euro»), «3½» (in «Euro»)" in no, "quello che non si legge si rimanda indietro, e non sparisce", no)
C.domanda("x", CONTA, no, SALTA)
x = C.fai(SALTA, CONTA)
ver(len(x["righe"]) == 2 and "Non contati perche' non sono numeri: «45,90-» (in «Euro»), «3½» (in «Euro»)" in C.nota(x), "la seconda volta il risultato si dà, ma si dice", C.nota(x))
x = C.fai(SALTA.replace("v = numero(r['Euro'])", "t = str(r['Euro'])\n    v = numero(t)\n    if v is None:\n        v = -numero(t[:-1]) if t[-1] == '-' else numero(t[:-1]) + 0.5"), C.tabelle("[Foglio: Cassa]\nVoce | Euro\nLuce | 45,90-\nGas | 30,00\nResto | 13½\nAltro | 3"))
ver([r["euro"] for r in x["righe"]] == [-45.9, 30, 13.5, 3] and x["persi"] == [], "se lo spezza il programma, va bene subito", x)
x = C.fai("righe = [{'chi': 'Alfa', 'giorni mancanti': -5, 'differenza ore': -2}]", SEI)
ver(x["righe"][0]["giorni mancanti"] == -5, "una scadenza passata da cinque giorni è meno cinque")
ver("- 3: ore 3" in C.nota({"righe": [{"mese": 3, "ore": 3}], "totali": {}, "note": []}), "un numero uguale al nome della riga non sparisce", C.nota({"righe": [{"mese": 3, "ore": 3}], "totali": {}, "note": []}))
prima = time.perf_counter()
x = C.nota(C.fai("x = [1]\nfor i in range(60):\n    x = [x, x]\nrighe = [{'chi': x, 'n': 1, 'm': x}]", SEI))
ver(time.perf_counter() - prima < 2 and "n 1" in x, "liste una dentro l'altra nei risultati: non fermano il server", x[:200])

# ---- le chiamate pronte, provate sul foglio vero (foglio.fai)
def provate(righe, prog, chiesto, altri=()):
    lib = openpyxl.Workbook()
    for k, (nome, rr) in enumerate((("Foglio", righe), *altri)):
        f = lib.active if not k else lib.create_sheet()
        f.title = nome
        for r in rr:
            f.append(list(r))
    b = io.BytesIO()
    lib.save(b)
    b = b.getvalue()
    tt = C.tabelle(ufficio.testo_excel(io.BytesIO(b), 100_000)[0])
    pr = [json.loads(x) for x in C.pronte(C.fai(prog, tt), tt, "ore.xlsx", chiesto)]
    for a in pr:
        b = foglio.fai(b, "ore.xlsx", a)[0]
    lib = openpyxl.load_workbook(io.BytesIO(b))
    return pr, [[c.value for c in r] for r in lib["Foglio"].iter_rows()], lib


ORARI = [("Giorno", "Entrata", "Uscita", "Note"), ("05/01/2027", "09:00", "12:00", None), ("07/01/2027", "09:00", "12:30", None), ("08/01/2027", "20:30", "00:30", None)]
CONTO = "righe = [{'chi': r['Giorno'], 'Ore': durata(r['Entrata'], r['Uscita'])} for r in fogli['Foglio'] if r['Entrata']]"
pr, f, _l = provate(ORARI, CONTO, "accanto a ogni giorno mi metti le ore?")
ver([x["che"] for x in pr] == ["colonna"] and [r[3:] for r in f] == [["Note", "Ore"], [None, 3], [None, 3.5], [None, 4]], "le ore in una colonna nuova, mai in «Note»", (pr, f))
pr, f, _l = provate([r[:3] for r in ORARI] + [("Totale", None, None)], CONTO, "accanto a ogni giorno mi metti le ore?")
ver(len(pr) == 1 and [r[3] for r in f][:4] == ["Ore", 3, 3.5, 4], "con la riga del totale in fondo va lo stesso", (pr, f))
pr, f, _l = provate([*ORARI[:2], ("Totale", None, None, None), *ORARI[2:]], CONTO, "accanto a ogni giorno mi metti le ore?")
ver(not pr, "un totale in mezzo: nessuna colonna a occhio", pr)
pr, f, _l = provate([(*r[:3], t) for r, t in zip(ORARI, ("Totale ore", None, None, None))], CONTO, "riempi la colonna vuota con le ore di ogni giorno")
ver(len(pr) == 1 and pr[0]["che"] == "compila" and [r[3] for r in f] == ["Totale ore", 3, 3.5, 4], "una colonna vuota che si chiama quasi così", (pr, f))
pr, f, _l = provate([(*r[:3], t) for r, t in zip(ORARI, ("Paga", None, None, None))], CONTO, "metti le ore di ogni giorno")
ver(not pr, "una colonna vuota che è un'altra cosa non si riempie", pr)
pr, f, _l = provate([(*r[:3], t) for r, t in zip(ORARI, ("Fatte", None, None, None))], CONTO, "riempi la colonna Fatte con le ore di ogni giorno")
ver(len(pr) == 1 and [r[3] for r in f] == ["Fatte", 3, 3.5, 4], "una che la richiesta nomina sì", (pr, f))
UGUALI = [("Nome", "Ore", "Paga"), ("Rossi", 3, None), ("rossi", 4, None), ("Bassi", 5, None)]
pr, f, _l = provate(UGUALI, "righe = [{'chi': r['Nome'], 'Paga': r['Ore'] * 10} for r in fogli['Foglio']]", "riempi la colonna Paga di ognuno")
ver(not pr, "due nomi uguali: niente righe a indovinare", pr)
NOMI_ = [("Nome", "Ore", "Paga"), ("Ada", 3, None), ("Bea", 4, None), ("Ciro", 5, None)]
PAGA = "righe = [{'chi': r['Nome'], 'Paga': r['Ore'] * 10} for r in fogli['Febbraio']]"
ALTRI = [("Gennaio", NOMI_), ("Febbraio", [(a, b if k == 0 else b + 1, c) for k, (a, b, c) in enumerate(NOMI_)])]
pr, f, _l = provate([("x", "y"), ("a", "b")], PAGA, "riempi la colonna Paga di ognuno", ALTRI)
ver(not pr, "due fogli con gli stessi nomi: non si sceglie a caso", pr)
pr, f, l_ = provate([("x", "y"), ("a", "b")], PAGA, "riempi la colonna Paga di ognuno nel foglio di febbraio", ALTRI)
ver(len(pr) == 1 and pr[0]["foglio"] == "Febbraio" and [r[2].value for r in l_["Febbraio"].iter_rows()] == ["Paga", 40, 50, 60] and l_["Gennaio"]["C2"].value is None, "detto il mese, va in quello", pr)
pr, f, _l = provate([("Articolo", "Pezzi", "Prezzo"), ("FRUTTA",), ("Mele", 3, 2), ("Pere", 4, 3), ("VERDURA",), ("Bietola", 5, 1)], "righe = [{'chi': r['Articolo'], 'Valore': r['Pezzi'] * r['Prezzo']} for r in fogli['Foglio'] if r['Pezzi']]", "accanto a ogni articolo metti il valore")
ver(not pr, "titoli in mezzo alle righe: nessuna colonna a occhio", pr)
for chiesto, si in (("calcola quanti giorni mancano a ogni scadenza", True), ("quanto deve pagare ognuno?", True), ("somma le ore per ogni dipendente", True), ("apri il foglio e dimmi che cosa c'è", False), ("cambia il telefono di Bassi Nora", False), ("colora di rosso la colonna Media", False), ("traduci ogni riga in inglese", False), ("stampa il foglio", False), ("quanti fogli ci sono?", False)):
    ver(C.serve({}, chiesto, VOTI) == si, f"{'servono' if si else 'non servono'} conti: {chiesto}")

# ---- con Jack: il foglio vero, il programmino, e il risultato sotto
pulita()
DOC.mkdir(parents=True, exist_ok=True)
lib = openpyxl.Workbook()
lib.active.append(["Alunno", "15/10", "12/11", "10/12", "Media"])
for r in (("Bassi Nora", 7, 6.5, 7), ("Conti Ivan", 5, "6-", 6), ("Riva Rita", 8, 9, "8+")):
    lib.active.append(r)
lib.save(DOC / "voti.xlsx")
fatte = []


def risponde(messaggi, *_a, **_k):
    if "programmini Python" not in str(messaggi[0].get("content")):
        return None
    fatte.append(messaggi)
    if len(fatte) == 1:
        return "righe = [{'chi': r['Nome'], 'Media': 1} for r in fogli['Sheet']]"
    return "def v(x):\n    s = str(x)\n    return numero(s.rstrip('+-')) + (0.25 if s.endswith('+') else -0.25 if s.endswith('-') else 0)\nrighe = [{'chi': r['Alunno'], 'Media': round(sum(v(r[c]) for c in ('15/10', '12/11', '10/12')) / 3, 2)} for r in fogli['Sheet']]\ntotali = {}\nnote = []"


RIGA[0] = risponde
r, volte = jack("Nel file voti.xlsx, nei Documenti, mi riempi la colonna Media di ogni alunno? 6- vale 5,75.", [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["voti.xlsx"]})], "Le medie: 6,83, 5,58 e 8,42.")
RIGA[0] = None
detti = "\n".join(str(m.get("content")) for v in volte for m in v)
ver(len(fatte) == 2 and "KeyError" in fatte[1][-1]["content"], "il primo non andava: glielo si dice, una volta", [str(f[-1])[:200] for f in fatte])
ver("- Bassi Nora: Media 6,83" in detti and "- Conti Ivan: Media 5,58" in detti and "- Riva Rita: Media 8,42" in detti, "sotto al foglio letto ci sono i conti fatti", detti[-1500:])
# un CSV si conta come un foglio (1/1/2027)
t = C.tabelle('Data;Causale;Importo\n01/12/2026;Spesa Coop;-45,90\n02/12/2026;"Stipendio; dicembre";1.250,00\n')
ver([r["Importo"] for r in t["dati"]] == [-45.9, 1250.0] and t["dati"][1]["Causale"] == "Stipendio; dicembre", "un CSV col punto e virgola", t)
ver(C.tabelle("nome,ore,tariffa\nIvo,3,10\nLea,4.5,12\n")["dati"][1] == {"nome": "Lea", "ore": 4.5, "tariffa": 12}, "e con la virgola")
for testo in ("Ciao, come va\nDomani, se piove, resto\nAllora, a presto\n", "Nota\nuna\ndue", "Cara Ada,\nti scrivo, come promesso, due righe.\nA presto,\nIvo", "a;b\n1;2|3\n4;5"):
    ver(not C.tabelle(testo), f"non e' un CSV: {testo[:20]!r}", C.tabelle(testo))

# «aumentami tutto del 5 per cento»: i numeri nuovi al posto dei vecchi, in una chiamata sola, e «da 50 €» resta «da» (1/1/2027)
LISTINO = "[Foglio: Listino]\nListino prezzi\nLavoro | Giorni | Prezzo\nSCARPE | (vuota) | (vuota)\nTacchi | 1 | 8\nSuole | 2 | 18\nScarponi | 7 | da 50,00 €\nChiave | 2 | 24\nPreventivo | 1 | gratuito\n[Foglio: Offerte]\nOfferta | Comprende | Prezzo\nCoppia | Suole + tacchi | 24\nCasa | Chiave | 20\nAltro | Niente | 3\n[Foglio: Cambio]\n1 sterlina in euro | 1,15\nla mattina del 4 | \n"
tt = C.tabelle(LISTINO)
ver(set(tt) == {"Listino", "Offerte"} and "1 sterlina in euro | 1,15" in C.sopra(LISTINO)["Cambio"] and "1 sterlina in euro | 1,15" in C.domanda("i conti", tt, titoli=C.sopra(LISTINO))[1]["content"], "un foglio che non e' una tabella si fa leggere lo stesso", C.sopra(LISTINO))
P5 = "def f(x):\n    n = numero(x)\n    return None if n is None else n if n == 24 else round(n * 1.05 * 2) / 2\nrighe = [{'chi': r['Lavoro'], 'nuovo_prezzo': f(r['Prezzo']), 'vecchio_prezzo': r['Prezzo']} for r in fogli['Listino'] if r['Giorni']]"
fatti = C.fai(P5, tt)
SU = "Aumentami tutto del 5 per cento arrotondando ai 50 centesimi, la chiave resta a 24"
pronta = [json.loads(x) for x in C.cambiate(fatti, tt, "Documenti/listino.xlsx", SU)]
ver(pronta == [{"file": ["Documenti/listino.xlsx"], "foglio": "Listino", "che": "compila", "righe": [{"Lavoro": "Tacchi", "Prezzo": 8.5}, {"Lavoro": "Suole", "Prezzo": 19}, {"Lavoro": "Scarponi", "Prezzo": "da 52,50 €"}]}], "tutti insieme, solo quelli che cambiano", pronta)
for no in ("Mettimi accanto il prezzo aumentato del 5 per cento", "Aumentali del 5% in una colonna nuova", "Quanto verrebbero col 5 per cento in piu'? Senza toccare il file, aggiorna solo la risposta", "Mi fai la media dei prezzi?"):
    ver(not C.cambiate(fatti, tt, "Documenti/listino.xlsx", no), f"e qui no: {no[:40]}")
ver(not C.cambiate(fatti, tt, "Documenti/listino.pdf", SU) and not C.cambiate(C.fai(P5 + "\nrighe.append({'chi': 'Preventivo', 'nuovo_prezzo': 5})", tt), tt, "l.xlsx", SU), "ne' in un pdf, ne' dove c'era una parola")
ver(all(P.numero(x) == n for x, n in (("da 50,00 €", 50), ("circa 3 kg", 3), ("~ 12", 12), ("€ 7", 7), ("da 50 a 70", None), ("dado 5", None), ("da lunedi", None))), "«da 50 €» e' un numero")

pulita()
lib = openpyxl.Workbook()
lib.active.title = "Listino"
for r in (("Lavoro", "Giorni", "Prezzo"), ("Tacchi", 1, 8), ("Suole", 2, 18), ("Scarponi", 7, "da 50,00 €"), ("Chiave", 2, 24)):
    lib.active.append(r)
lib.save(DOC / "listino nuovo.xlsx")
RIGA[0] = lambda m, *_a, **_k: P5 if "programmini Python" in str(m[0].get("content")) else None
r, volte = jack("Nei Documenti c'e' listino nuovo.xlsx. " + SU + ".", [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/listino nuovo.xlsx"]})], "I prezzi nuovi sono pronti: 8,50, 19 e da 52,50 €. Li scrivo nel file?", "Ho aggiornato il listino: tacchi 8,50 €, suole 19 €, scarponi da 52,50 €; la chiave resta a 24 €.")
RIGA[0] = None
ver([c.value for c in openpyxl.load_workbook(DOC / "listino nuovo.xlsx").active["C"]] == ["Prezzo", 8.5, 19, "da 52,50 €", 24], "chiede se scriverli, e invece erano gia' chiesti: li scrive l'app", [c.value for c in openpyxl.load_workbook(DOC / "listino nuovo.xlsx").active["C"]])

# la riga dell'errore e' quella giusta anche dopo una funzione e nella condizione di un ciclo (ricontrollo del 1/1/2027: «alla riga 2: return x» per uno sbaglio della 3)
from app import programmino as _pr  # noqa: E402
for codice, riga in (("def f(x):\n    return x\ny = f(1) + 'b'", 3), ("a = [3]\nwhile a[0] > 0:\n    a.pop()\nb = 1", 2), ("a = 1\nfor x in [1, 2]:\n    a += x\nb = a + 'c'", 4), ("a = 1\nif a:\n    b = a + 'c'", 3)):
    try:
        _pr.esegui(codice, {})
        no = ""
    except _pr.Fermo as exc:
        no = str(exc)
    ver(f"alla riga {riga}:" in no, f"l'errore e' alla riga {riga}", no)

fine()
