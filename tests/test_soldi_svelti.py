"""Conto diviso, offerte, rate, benzina, proporzioni, secoli, ore di lavoro (app/soldi_svelti.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import random
import re
import sys
import time
from datetime import date, datetime, timedelta

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_comuni, conti_detti, soldi_svelti as S  # noqa: E402

OGGI = date(2027, 1, 1)
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("30000 lordi quanti netti", "**1.806 € netti al mese**"), ("30.000 euro lordi quanto sono netti al mese", "**1.806 € netti"), ("ral 30000 netto", "**1.806 € netti"), ("stipendio netto ral 25000", "**1.571 € netti"), ("1800 lordi al mese quanti netti", "23.400 € lordi all'anno"), ("che ral per 1800 netti al mese", "lordi all'anno**, in 13 mensilità: il netto viene 1.80"), ("1500 netti quanti lordi", "lordi all'anno**"),
                  ("dividi 50 euro in 3 con mancia del 10%", "**18,33 € a testa**"), ("conto 87 euro in 4", "**21,75 € a testa**"), ("conto di 100 euro in 3", "**33,34 € a testa**, arrotondato in su"), ("offerta 3x2 a 12 euro", "**8 € l'uno**"), ("sconto 30% e poi 20% su 100", "**56 €**"), ("sconto del 50% più 50% su 80 euro", "**20 €**"),
                  ("prezzo scontato 45 da 60 che sconto è", "**25%**"), ("rincaro da 1,50 a 1,80", "Aumento del **20%**"), ("mutuo 150000 25 anni 3,5% rata", "**751 € al mese**"), ("raddoppio i soldi al 5% in quanti anni", "**14,2 anni**"), ("inflazione 2% 1000 euro tra 10 anni", "**820 €**"), ("affitto 700 al mese quanto in 4 anni", "**33.600 €**"),
                  ("50 euro di benzina a 1,75 quanti litri", "**28,6 litri**"), ("quanti litri faccio con 30 euro a 1,80", "**16,7 litri**"), ("litri al 100 con 40 litri per 600 km", "**6,7 litri ogni 100 km**"), ("parto alle 8:30 arrivo alle 11:15 quanto ci ho messo", "**2 ore e 45 minuti**"), ("dalle 22 alle 6 quante ore", "**8 ore**: finisce il giorno dopo"),
                  ("turno dalle 9 alle 17:30 con mezz'ora di pausa", "**8 ore**"), ("mi sveglio alle 7 a che ora devo dormire per 8 ore", "**23:00**"), ("1492 che secolo è", "**XV secolo**, il Quattrocento"), ("il Quattrocento che secolo è", "**XV secolo**, dal 1401 al 1500"), ("che secolo è il Novecento", "**XX secolo**"), ("secolo del 1900", "**XIX secolo**"), ("secolo del 1901", "**XX secolo**, il Novecento"), ("xv secolo che anni sono", "**1401 al 1500**"),
                  ("quanti anni sono passati dal 1945", "**82 anni**"), ("5 sta a 20 come 8 sta a x", "**32**"), ("5 : 20 = 8 : x", "**32**"), ("5 operai 10 giorni, 2 operai quanti giorni", "**25 giorni**"), ("24000 lordi in 14 mensilità", "**1.714,29 € lordi al mese**"), ("8 ore e 20 per 5 giorni", "**41 ore e 40 minuti**")):
    chk(q, dentro in S.risposta(q, OGGI), S.risposta(q, OGGI))
for q in ("30000 netti", "stipendio 30000", "30000 lordi con 2 figli quanti netti", "peso netto 500 lordo 600", "ral 30000 netto in svizzera", "500000 lordi quanti netti", "conto corrente 4", "50 euro in 3", "3 per 2 a 12", "sconto 30%", "da 60 a 45", "mutuo 150000 25 anni", "mutuo variabile 150000 25 anni 3,5%", "benzina 50 euro", "dalle 9 alle 17", "aperto dalle 9 alle 17:30", "secolo", "il 1492", "xx secolo", "mi sveglio alle 7", "5 operai 10 giorni", "affitto 700 al mese", "conto 87 euro in 4 ma uno paga doppio",
          "ho pagato 45 da 60", "quanti anni sono passati dal 1945 al 1990", "dividi 50 euro in 3 con mancia", "turno dalle 9 alle 25", "2000 lordi in 14 mensilità"):
    chk(f"tace: {q}", not S.risposta(q, OGGI), S.risposta(q, OGGI))
chk("dopo il 2027 le regole cambiano: tace", not S.risposta("30000 lordi quanti netti", date(2028, 1, 1)))
caso = random.Random(8)
for _ in range(300):
    c, n, i = caso.randrange(5000, 400000, 500), caso.randint(2, 30), caso.randint(5, 90) / 10
    r = S.risposta(f"mutuo {c} in {n} anni al {str(i).replace('.', ',')}% rata", OGGI)
    if f"**{conti_detti.scritto(round(conti_comuni._rata(c, i, n * 12)))} € al mese**" not in r:
        chk("300 rate, uguali al conto che c'era gia'", False, (c, n, i, r, conti_comuni._rata(c, i, n * 12))); break
else:
    chk("300 rate, uguali al conto che c'era gia'", True)
for _ in range(300):
    a, b = datetime(2027, 3, 1, caso.randrange(24), caso.randrange(60)), caso.randint(1, 1439)
    f = a + timedelta(minutes=b)
    r = S.risposta(f"dalle {a:%H:%M} alle {f:%H:%M} quante ore", OGGI)
    if f"**{S._detto(b)}**" not in r or ("giorno dopo" in r) != (f.date() != a.date()):
        chk("300 orari a caso", False, (a, f, r)); break
else:
    chk("300 orari a caso", True)
chk("la nota per l'AI: la benzina si divide, e la mancia non si perde", not conti_detti.fatti("benzina 50 euro a 1,75 quanti litri") and "18,33 € a testa" in str(conti_detti.fatti("dividi 50 euro in 3 con mancia del 10%")) and "16,67" not in str(conti_detti.fatti("dividi 50 euro in 3 con mancia del 10%")) and conti_detti.fatti("20 litri a 1,80") == ["20 litri × 1,80 € = 36 €"], conti_detti.fatti("dividi 50 euro in 3 con mancia del 10%"))
t0 = time.perf_counter()
for brutto in ("dalle 9 " * 18, "1 : " * 36, "sconto 1% e " * 12, "conto 1 in " * 13, "rata " * 30, "x" * 149, "quanto fa " * 15):
    S.risposta(brutto, OGGI)
chk("testi strani: veloce", time.perf_counter() - t0 < .25, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
