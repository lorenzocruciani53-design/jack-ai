"""I conti pronti delle decisioni di soldi (app/schemi_conti.py): risultati rifatti a mano o per un'altra strada, il punto in cui la risposta
si ribalta, i dati che mancano, e quello che un'AI puo' scrivere storto senza che si rompa niente."""
import pathlib as _pl
import sys
sys.path.insert(0, str(_pl.Path(__file__).resolve().parent.parent))
import re

from app import schemi_conti as s

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else str(extra)[:900]); ok &= bool(c)
def circa(a, b, quanto=1.0):
    return abs(a - b) <= quanto
def fai(schema, **dati):
    return s.fai({"schema": schema, "valuta": "€", "dati": {k: v if isinstance(v, list) else [v, "domanda"] for k, v in dati.items()}})

print("--- i mattoni")
chk("rata di 100.000 € al 3% in 20 anni: 554,60", circa(s.rata(100000, 0.03, 20), 554.60, 0.01), s.rata(100000, 0.03, 20))
chk("a tasso zero si divide e basta", s.rata(1200, 0, 1) == 100)
r = 0.03 / 12
chk("il debito che resta = le rate che mancano, scontate", circa(s.residuo(100000, 0.03, 20, 10), s.rata(100000, 0.03, 20) * (1 - (1 + r) ** -120) / r, 0.01), s.residuo(100000, 0.03, 20, 10))
chk("alla fine del mutuo non resta niente", circa(s.residuo(100000, 0.03, 20, 20), 0, 0.01) and circa(s.residuo(100000, 0.03, 20, 35), 0, 0.01))
chk("messi da parte senza interessi: si sommano", s.da_parte(1000, 0, 2, lambda m: 100) == 3400)
chk("1.000 € al 5% per 10 anni: 1.628,89", circa(s.da_parte(1000, 0.05, 10), 1628.89, 0.01))

print("--- dal lordo al netto")
chk("28.000 € lordi: 22.281", circa(s.netto_dipendente(28000), 25426.8 - (25426.8 * 0.23 - (1910 + 1190 * 2573.2 / 13000 + 65) - 1000) - 25426.8 * 0.02, 1), s.netto_dipendente(28000))
netti = [s.netto_dipendente(x) for x in range(6000, 120000, 1000)]
chk("chi guadagna di piu' prende di piu', e sopra i 14.000 il netto sta sotto al lordo", all(b > a - 1300 for a, b in zip(netti, netti[1:])) and all(n < x for n, x in zip(netti[8:], range(14000, 120000, 1000))), netti[:12])

print("--- le decisioni")
t, manca = fai("debito", soldi=18000, debito=60000, tasso=0.031, anni=12, rende=[0.04, "domanda", 0.03, 0.05])
chk("mutuo o investire: 261 € di differenza, in pratica pari", not manca and "25.805 €" in t and "25.544 €" in t and "riducendo il debito restano 261 € in più" in t and "in pratica è pari" in t, t)
chk("e si ribalta al 4,25% lordo", "LA RISPOSTA SI RIBALTA a 4,25%" in t, t[-400:])
soglia = 0.0425
a, b = (s._debito({"soldi": 18000, "debito": 60000, "tasso": 0.031, "anni": 12, "rende": soglia, "tasse": 0.26, "penale": 0})[i] for i in (1, 2))
chk("lì le due strade valgono davvero uguale", circa(a, b, 15), (a, b))
t, _ = fai("casa", prezzo=307280, affitto=1200, anni=6)
chk("casa: anticipo e spese, rata, quello che resta", all(x in t for x in ("servono subito, tra anticipo e spese per comprare: 82.966 €", "rata del mutuo al mese: 1.218 €", "stima di massima")) and "LA DIFFERENZA: comprando" in t, t)
t2, _ = fai("casa", prezzo=307280, affitto=700, anni=6)
chk("con un affitto basso conviene affittare", "LA DIFFERENZA: affittando" in t2, t2)
t, _ = fai("partita_iva", stipendio=28000, lordo=1, al_giorno=200)
chk("partita IVA: 26.142 € contro 22.281 €, pari a 154,9 giorni", all(x in t for x in ("con la partita IVA: 26.142 €", "da dipendente: 22.281 €", "LA RISPOSTA SI RIBALTA a 154,9 giorni", "è lordo: sì")), t)
t, _ = fai("partita_iva", stipendio=22281, lordo=0, al_giorno=200)
chk("se lo stipendio e' gia' netto non si tolgono le tasse due volte", "da dipendente: 22.281 €" in t and "è lordo: no" in t, t)
t, _ = fai("partita_iva", stipendio=[28000, "x"], lordo=[True, "x"], al_giorno=200)
chk("«true» vale come 1", "da dipendente: 22.281 €" in t, t)
t, _ = fai("risparmio", spesa=6000, risparmio=100, sale=0, rende=0, anni=10)
chk("spesa che fa risparmiare: torna in 5 anni, dopo 10 restano 6.000 in piu'", "la spesa torna in: 5 anni" in t and "spendendoli restano 6.000 € in più" in t, t)
t, _ = fai("auto", prezzo=20000, vale=10000, canone=300, spese=1200, anni=4, rende=0)
chk("auto: 308 € al mese comprando, 300 noleggiando", "le spese): 308 €" in t and "anticipo): 300 €" in t and "noleggiando restano 400 € in più" in t, t)
t, _ = fai("tassi", debito=100000, anni=20, primo=0.03, secondo=0.035)
chk("due tassi: si dice quanto costa in tutto ciascuno", "costa in tutto col primo: 133.103 €" in t and "LA DIFFERENZA: col primo restano" in t, t)
t, _ = fai("lavoro_lontano", aumento=250, km=60, ore=[1.2, "x", 1, 1.5])
chk("lavoro piu' lontano: 250 € in piu' ma 378 di viaggio", "costo del viaggio in più al mese: 378 €" in t and "tenendo quello di adesso restano 128 € in più" in t and "con 1 ore" not in t, t)
t, _ = fai("accumulo", subito=10000, anni=10, rende=0.03)
chk("10.000 € al 3% per 10 anni: 12.545 netti", "alla fine, tolte le tasse: 12.545 €" in t and "LA DIFFERENZA" not in t, t)

print("--- come li scrive un'AI")
for scritto, unita, atteso in ((3.4, "%", 0.034), ("3,4%", "%", 0.034), ("0.034", "%", 0.034), (26, "%", 0.26), ("1.360", "€", 1360), ("1.360,50 €", "€", 1360.5), ("€ 20000", "€", 20000), ("12 anni", "anni", 12),
                               ("tanto", "€", None), (float("nan"), "€", None), (float("inf"), "€", None), (-5, "€", None), (None, "€", None), ([], "€", None), (1e12, "€", None), (500, "anni", None)):
    v = s._numero(scritto, unita)
    chk(f"«{scritto}» in {unita} → {atteso}", v is None if atteso is None else v is not None and circa(v, atteso, 1e-9), v)
t, manca = fai("casa", affitto=900)
chk("se manca un dato si dice quale, e niente conti", not t and "prezzo (prezzo di una casa come quella che serve)" in manca and "anni" in manca, manca)
for storto in ({}, {"schema": ""}, {"schema": "boh", "dati": {}}, {"schema": 5, "dati": {}}, {"schema": "casa", "dati": []}, {"schema": None}, {"dati": {"prezzo": 1}}):
    chk(f"{storto}: niente conti e niente errori", s.fai(storto) == ("", ""), s.fai(storto))
for dati in ({"prezzo": ["x"], "affitto": {}, "anni": "dieci"}, {"prezzo": 1, "affitto": 1, "anni": 0.01}, {"prezzo": 1e8, "affitto": 1e8, "anni": 60, "crescita": 0.9, "rende": 0.9}, {"PREZZO": [200000], "Affitto ": [800, None, "a", "b"], "anni": [5, 7, 9, 1]}):
    t, manca = s.fai({"schema": " Casa ", "dati": dati})
    chk(f"dati strani {str(dati)[:60]}: o i conti o che cosa manca", bool(t) != bool(manca), (t[:200], manca))

print("--- quello che legge l'AI")
e = s.elenco()
chk("tutti gli schemi, e ogni dato con la sua unita'", all(f"«{n}»" in e for n in s.SCHEMI) and "prezzo (prezzo di una casa come quella che serve, euro)" in e and "in decimali, di solito 0.2" in e, e[:600])
chk("ogni schema gira coi suoi valori soliti", all(s.fai({"schema": n, "dati": {k: [d.solito if d.solito is not None else {"%": 0.03, "anni": 8}.get(d.unita, 1000), "x"] for k, d in c.dati.items()}})[0] for n, c in s.SCHEMI.items()))
chk("le spiegazioni tra parentesi restano a chi mette i dati", "0.67 per artigiani" in e and "0.67" not in fai("partita_iva", stipendio=28000, al_giorno=200)[0])
chk("ogni minimo e massimo sta intorno al valore di solito", all(d.fra[0] <= d.solito <= d.fra[1] for c in s.SCHEMI.values() for d in c.dati.values() if d.fra))
chk("nessun numero scritto all'inglese", not re.search(r"\d\.\d(?!\d\d)", re.sub(r"\([^)]*\)", "", fai("casa", prezzo=307280, affitto=1200, anni=6)[0])))
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
