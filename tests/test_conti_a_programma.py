"""I conti riga per riga li scrive un'AI e li fa il computer, in un recinto (1/1/2027)."""
import json
import time

from casa_finta import DOC, RIGA, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import conti_a_programma as C, programmino as P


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
          "x = fogli.__class__", "def f():\n    yield 1\nx = f()", "x = 1 if (y := 2) else 3", "del fogli", "x = len.__self__", "x = '%s' % fogli", "raise ValueError('x')", "x = data('2026-01-01').strftime('%Y')", "x = str(fogli)", "x = __mondo__", "async def f():\n    pass", "@len\ndef f():\n    pass", "x = f'{1:>9999999999}'"):
    ver(fermo(c, fogli={"a": [1]}), f"non si può: {c[:45]!r}", c)
for nome, c in (("ciclo infinito", "while True:\n    pass"), ("numero enorme", "x = 9\nwhile True:\n    x = x * x"), ("potenza enorme", "x = 9 ** 9999999"), ("testo enorme", "x = 'a' * 999999999"), ("lista enorme", "x = [0] * 999999999"), ("lista che raddoppia", "x = [0]\nwhile True:\n    x = x + x"),
                ("liste dentro a liste", "x = [1]\nfor i in range(200):\n    x = [x, x]\ny = x == [x, x]"), ("tuple dentro a tuple", "x = (1,)\nfor i in range(200):\n    x = (x, x)\ny = {x: 1}"), ("somme ripetute", "x = list(range(50000))\nfor i in range(100000):\n    y = sum(x)"), ("funzione che chiama se stessa", "def f(n):\n    return f(n + 1)\nf(0)"),
                ("testo che cresce", "x = 'ab'\nfor i in range(60):\n    x = x.replace('a', 'aa')"), ("ordinare mille volte", "x = list(range(50000))\nfor i in range(100000):\n    y = sorted(x)"), ("parentesi", "x = " + "(" * 3000 + "1" + ")" * 3000), ("meno", "x = " + "-" * 9000 + "1")):
    ver(fermo(c) not in ("", "TROPPO LENTO"), f"si ferma presto: {nome}", fermo(c))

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
fine()
