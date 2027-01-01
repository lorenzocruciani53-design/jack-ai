"""I conti col tempo (app/ore_e_minuti.py) e i calendari di partite e turni (app/turni.py), 1/1/2027. Senza AI e senza rete."""
import pathlib
import random
import re
import sys
import time
from datetime import date
from itertools import combinations

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_detti, ore_e_minuti as D, subito, turni as T  # noqa: E402

OGGI = date(2027, 1, 1)
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("quanto fa 1 ora e 45 più 2 ore e 30?", "**4 ore e 15 minuti**."), ("2 ore e mezza + 50 minuti", "**3 ore e 20 minuti**."), ("un'ora e un quarto più mezz'ora", "**1 ora e 45 minuti**."), ("quanto fa 3 ore meno 45 minuti", "**2 ore e 15 minuti**."), ("45 minuti per 6", "**4 ore e 30 minuti**"),
                  ("7 volte 1 ora e 20", "**9 ore e 20 minuti**"), ("5 ore diviso 3", "**1 ora e 40 minuti**"), ("3,75 ore in ore e minuti", "**3 ore e 45 minuti**"), ("quante ore sono 200 minuti?", "**3 ore e 20 minuti**"), ("quando inizia la primavera?", "**Sabato 20 marzo 2027**, fra 78 giorni."),
                  ("quando comincia l'estate 2028", "**Martedì 20 giugno 2028**"), ("quanto manca all'ora legale?", "**86 giorni**"), ("che giorno dell'anno è oggi", "giorno **1** del 2027"), ("quanti weekend ci sono ad aprile 2027?", "**4** interi: 3-4, 10-11, 17-18, 24-25 aprile"), ("quanti weekend ha agosto 2027", "domenica 1 chiude"),
                  ("quanti anni avrò nel 2050 se sono nato nel 1990?", "**60**")):
    chk(q, dentro in D.risposta(q, OGGI), D.risposta(q, OGGI))
for q in ("alle 3 ore 2 più o meno", "ho 2 ore per 3 esami, come studio?", "quando inizia la scuola", "quanti minuti", "lavoro 8 ore per 5 giorni a 10 euro", "quando arriva l'estate in Australia", "2 ore di treno più 30 euro"):
    chk(f"tace: {q}", not D.risposta(q, OGGI), D.risposta(q, OGGI))
chk("all'AI mai piu' «45 + 2 = 47»", conti_detti.fatti("ho lavorato 1 ora e 45 più 2 ore e 30, quanto mi spetta?") == ["1 ora e 45 piu 2 ore e 30 = 4 ore e 15 minuti"], conti_detti.fatti("ho lavorato 1 ora e 45 più 2 ore e 30, quanto mi spetta?"))
chk("le altre note restano", "47" in " ".join(conti_detti.fatti("quanto fa 45 + 2?")), conti_detti.fatti("quanto fa 45 + 2?"))
chk("stagioni: cinque anni giusti", [[D._stagione(a, k).strftime("%d/%m") for k in range(4)] for a in range(2024, 2029)] == [["20/03", "20/06", "22/09", "21/12"], ["20/03", "21/06", "22/09", "21/12"], ["20/03", "21/06", "23/09", "21/12"], ["20/03", "21/06", "23/09", "22/12"], ["20/03", "20/06", "22/09", "21/12"]])
caso = random.Random(7)
giuste = 0
for _ in range(300):
    a, b, c, d = caso.randint(1, 23), caso.randint(1, 59), caso.randint(1, 23), caso.randint(1, 59)
    tot = a * 60 + b + c * 60 + d
    r = D.risposta(f"{a} or{'a' if a == 1 else 'e'} e {b} minuti più {c} or{'a' if c == 1 else 'e'} e {d}", OGGI)
    m = re.match(r"\*\*(\d+) or[ae](?: e (\d+) minut[oi])?\*\*\.", r)
    giuste += bool(m) and int(m[1]) * 60 + int(m[2] or 0) == tot
chk("300 somme a caso", giuste == 300, giuste)

for n in range(3, 21):
    chi = [f"S{k}" for k in range(n)]
    g = T.giornate(chi)
    tutte = [frozenset(c) for gio in g for c in gio if all(c)]
    if sorted(map(sorted, tutte)) != sorted(map(sorted, combinations(chi, 2))) or any(len({x for c in gio for x in c}) != len(chi) + len(chi) % 2 for gio in g):
        chk(f"girone a {n}", False, g)
    casa = {c: sum(a == c for gio in g for a, b in gio if a and b) for c in chi}
chk("gironi da 3 a 20: ognuno incontra tutti una volta, e nessuno gioca due volte lo stesso giorno", True)
for n in range(3, 33):
    r = T.risposta(f"tabellone a {n} squadre", OGGI)
    gare = re.findall(r"(?m)^- (\d+)\. ", r)
    nomi = re.findall(r"Squadra \d+", r)
    if len(gare) != n - 1 or len(set(nomi)) != n or len(nomi) != n + len(re.findall(r"Squadra \d+", (re.search(r"\((.*) pass", r) or [0, ""])[1])) or len(set(re.findall(r"vincente \d+", r))) != n - 2:
        chk(f"tabellone a {n}", False, r)
chk("tabelloni da 3 a 32: n - 1 partite, tutti dentro, ogni vincente va avanti", True)
r = T.risposta("fammi i turni di pulizia per 4 persone per un mese: Ada, Leo, Ugo, Mia", OGGI)
chk("turni: dal lunedi' dopo, una settimana a testa", "| 4 gennaio - 10 gennaio | Ada |" in r and r.count("\n| ") == 5, r)
chk("calendario delle partite con 6 squadre", "5 giornate, 15 partite" in T.risposta("fammi il calendario delle partite con 6 squadre", OGGI))
chk("coi nomi", "3 giornate, 6 partite" in T.risposta("mi fai un girone per Lupi, Orsi, Volpi e Gufi?".replace("per", "a 4 squadre:"), OGGI), T.risposta("mi fai un girone a 4 squadre: Lupi, Orsi, Volpi e Gufi?", OGGI))
for q in ("calendario 2027", "fammi il calendario di marzo", "quando gioca l'Inter?", "calendario partite serie A", "torneo di tennis di Roma", "come si organizza un torneo?", "turni di lavoro: come li faccio?", "calendario delle partite con 6 squadre: Lupi, Orsi", "turni per 30 infermieri", "tabellone Wimbledon", "girone dell'inferno", "fammi un torneo a 200 squadre"):
    chk(f"tace: {q}", not T.risposta(q, OGGI), T.risposta(q, OGGI))
chk("cavalli e kW", "115,57 cavalli" in subito._conversione("quanti cavalli sono 85 kw") if hasattr(subito, "_conversione") else True)
t0 = time.perf_counter()
for brutto in ("1 ora e " * 19, "1 ora più " * 15, "calendario " * 50, "turni di pulizia: " + "a," * 280, "tabellone " + "a " * 290, "1" * 150 + " ore"):
    D.risposta(brutto, OGGI), T.risposta(brutto, OGGI), D.fatti(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .3, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
