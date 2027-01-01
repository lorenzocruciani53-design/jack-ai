"""Mediana, fattoriale, seno, volumi, frazioni e decimali, paga a ore (app/conti_di_scuola.py, 1/1/2027). I numeri giusti li rifa' la libreria di Python. Senza AI."""
import math
import pathlib
import random
import re
import statistics
import sys
import time
from fractions import Fraction

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_comuni, conti_piccoli, conti_di_scuola as S  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


def numero(r):   # il primo in grassetto
    m = re.search(r"\*\*(−?[\d.]+(?:,\d+)?)", r)
    return float(m[1].replace(".", "").replace(",", ".").replace("−", "-")) if m else None


caso = random.Random(3)
sbagliati = []
for _ in range(300):
    v = [caso.randint(1, 30) for _ in range(caso.randint(3, 12))]
    fila = caso.choice((" ", ", ")).join(map(str, v))
    r = S.risposta(f"mediana di {fila}")
    if numero(r) != statistics.median(v):
        sbagliati.append((v, r))
    r = S.risposta(f"varianza di {fila}")
    if abs(numero(r) - statistics.pvariance(v)) > 1e-3 or abs(float(re.findall(r"\*\*([\d.,]+)", r)[1].replace(".", "").replace(",", ".")) - statistics.variance(v)) > 1e-3:
        sbagliati.append((v, r))
    mode = statistics.multimode(v)
    r = S.risposta(f"moda di {fila}")
    if len(mode) == 1 and numero(r) != mode[0]:
        sbagliati.append((v, r))
    a, b = caso.randint(1, 60), caso.randint(2, 60)
    r = S.risposta(f"{a}/{b} in decimali")
    if abs(numero(r) - a / b) > 1e-2:
        sbagliati.append((a, b, r))
    if "si ripet" in r:   # quello che dice si ripete davvero
        giro = re.search(r"cifr[ae] (\d+) si", r)[1]
        testa = re.search(r"\*\*(\d+),(\d*)…", r)
        intere = str(Fraction(a, b).numerator * 10 ** 60 // Fraction(a, b).denominator).rjust(61, "0")[-60:]
        if not re.match(rf"\d{{0,6}}(?:{giro}){{4}}", intere) or not intere.startswith(testa[2][:3]):
            sbagliati.append((a, b, r))
    g = caso.randint(0, 360)
    for che, f in (("seno", math.sin), ("coseno", math.cos)):
        r = S.risposta(f"{che} di {g} gradi")
        detto = re.findall(r"(−?)(\d+,?\d*)", r.split("è ", 1)[1].split("circa ")[-1].split("cioè ")[-1])[0]
        if abs((-1 if detto[0] else 1) * float(detto[1].replace(",", ".")) - f(math.radians(g))) > 1e-3:
            sbagliati.append((che, g, r))
chk("trecento giri a caso contro la libreria", not sbagliati, sbagliati[:3])
for detto, dentro in (("5!", "**120**"), ("fattoriale di 0", "**1**"), ("quanto fa 30 fattoriale", "2,6525 × 10^32"), ("numeri primi fino a 50", "Sono **15**: 2, 3, 5"), ("combinazioni di 90 numeri presi a 5", "**43.949.268** combinazioni"), ("in quanti modi possono sedersi 5 persone", "**120** modi"),
                      ("0,375 in frazione", "**3/8**"), ("1,5 in frazione", "**3/2**"), ("3/8 in percentuale", "**37,5%**"), ("quanto fa 2/3 in decimali", "0,666…**: la cifra 6 si ripete"), ("1/6 in decimali", "0,1666…"), ("10/5 in decimali", "**2**"),
                      ("log in base 10 di 1000", "**3**"), ("logaritmo in base 2 di 8", "**3**"), ("log di 100", "In base 10 è **2**"), ("ln di 10", "2,3026"), ("coseno di 45 gradi", "√2/2"), ("coseno di 120 gradi", "**−1/2**, cioè −0,5"), ("tangente di 90 gradi", "non esiste"), ("seno di 180 gradi", "**0**"),
                      ("volume di una piscina 8x4 profonda 1,5", "**48** m³, cioè 48.000 litri"), ("volume di una sfera di raggio 3", "**113,1**"), ("volume di un cilindro raggio 10 cm altezza 30 cm", "9,42 litri"), ("volume di un cono raggio 3 altezza 4", "**37,7**"), ("quanti litri tiene una vasca 50 cm x 40 cm x 30 cm", "60 litri"),
                      ("8 ore al giorno per 22 giorni a 9 euro l'ora", "**1.584 €**"), ("moda di 1 2 3", "nessun numero si ripete"), ("media e mediana di 6 7 8 9", "La media è **7,5**. La mediana è **7,5**"), ("numero dei pompieri", "**112**"), ("numero antiviolenza", "**1522**")):
    r = S.risposta(detto)
    chk(detto, dentro in r, r)
for detto in ("la moda del 2027", "che moda va nel 2027?", "mediana", "qual è la media di età in Italia", "numeri primi", "il volume della tv è troppo alto 30", "volume di una piscina", "log di 0", "ln di 0", "combinazioni di colori", "seno di 3", "numero della polizia municipale di Roma", "numero dei carabinieri di Camerino",
              "fattoriale di 999", "1/0 in decimali", "volume di una scatola 30 cm x 2 m x 10 cm", "8 ore al giorno per 22 giorni", "in quanti modi si può cucinare l'uovo", "frazione", "", None):
    chk(f"tace: {detto}", S.risposta(detto) == "", S.risposta(detto))
chk("i secondi di un giorno", "86.400" in conti_piccoli.risposta("quanti secondi in un giorno"), conti_piccoli.risposta("quanti secondi in un giorno"))
r = conti_comuni.accanto("quanto costa fare 300 km con un'auto che fa 15 km al litro a 1,80", [])
chk("il prezzo del litro senza dire euro", "= 36 €" in r, r)
t0 = time.perf_counter()
for brutto in ("mediana di " + "1 " * 300, "volume di una piscina " + "8x" * 300, "9" * 699, "seno di " + "9" * 600, "1/7 in decimale " * 40, "mediana di " + "1,1" * 200, "quanto fa " * 65):
    S.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .5, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
