"""I conti scritti nella domanda, fatti dal programma (app/conti_detti.py). Uso: python tests/test_conti_detti.py"""
import os
import sys
import time
from datetime import datetime
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
os.chdir(RADICE)
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="k")
sys.stdout.reconfigure(encoding="utf-8")

from app import conti_detti as c, da_cercare, ragionamento  # noqa: E402

ok = True


def chk(nome, va, extra=""):
    global ok
    ok = ok and bool(va)
    print("ok  " if va else "FAIL", nome, "" if va else extra)


for parola, n in (("centotrentacinque", 135), ("ventuno", 21), ("ventotto", 28), ("centotto", 108), ("milleduecentocinquanta", 1250), ("tremilacinquecento", 3500), ("sessantatré", 63), ("centomila", 100_000), ("zero", 0), ("pane", None), ("mila", None), ("seicento", 600)):
    chk(f"{parola}: {n}", c._parola(parola) == n, c._parola(parola))
for f, t in (("il venti per cento di mille e duecento", "il 20% di 1200"), ("due virgola cinque", "2,5"), ("tre virgola zero cinque", "3,05"), ("tre milioni di abitanti", "3000000 di abitanti"), ("cento venti euro", "120 euro"), ("sei sicuro? una pizza", "sei sicuro? una pizza"),
             ("sei per otto", "6 per 8"), ("il 5 per cento", "il 5%"), ("cento per cento", "100%")):
    chk(f"in cifre: {f}", c.cifre(f) == t, c.cifre(f))
for f, atteso in (("quanto fa il venti per cento di centotrentacinque", "il 20% di 135 è 27"), ("quanto fa 12 per 13", "12 × 13 = 156"), ("un maglione da 89,90 euro scontato del 30 per cento quanto viene?", "89,9 meno il 30% fa 62,93 (il 30% è 26,97)"),
                  ("sconto del 15% su 240 euro", "240 con lo sconto del 15% fa 204 (lo sconto è 36)"), ("aumento del 3% su uno stipendio di 1500 euro", "1.500 con l'aumento del 3% fa 1.545 (l'aumento è 45)"), ("quanto fa 1200 più iva", "1.200 più IVA al 22% fa 1.464 (l'IVA è 264)"),
                  ("350 euro + iva al 10%", "350 più IVA al 10% fa 385 (l'IVA è 35)"), ("la metà di 375", "la metà di 375 è 187,5"), ("tre quarti di 1200", "3 quarti di 1.200 è 900"), ("450 euro diviso in 6", "450 diviso 6 fa 75"), ("dividere 87,50 euro tra 5 amici", "87,5 diviso 5 fa 17,5"),
                  ("quanto fa 100 diviso 7", "100 : 7 = circa 14,29"), ("radice quadrata di 144", "la radice quadrata di 144 è 12"), ("2 elevato alla 10", "2 elevato alla 10 fa 1.024"), ("che percentuale è 30 su 120?", "30 su 120 è il 25%"), ("quanti minuti sono tre ore e un quarto", "3 ore e un quarto = 195 minuti"),
                  ("quante ore sono 3 giorni", "3 giorni = 72 ore"), ("2+2*2?", "2 + 2 × 2 = 6"), ("quanto fa 0,1 + 0,2", "0,1 + 0,2 = 0,3"), ("il 4% di 1.250.000", "il 4% di 1.250.000 è 50.000"), ("quanto fa mille e duecento più trecento meno cinquanta", "1.200 + 300 − 50 = 1.450")):
    chk(f, c.fatti(f) == [atteso], c.fatti(f))
for f in ("ho 3 mele e ne mangio 2, quante ne restano?", "sei sicuro?", "ci vediamo alle 7:15", "il 12/05 sono libero", "chiamami al 333 1234567", "vorrei una pizza per due", "la partita è finita 2-1", "3-4 giorni di ferie", "quanto fa il 730 precompilato", "taglia 42 o 44?", "la legge 104 per 2 persone",
          "il 50% di sconto", "il treno delle 7 per Milano", "quanto fa 100 diviso 0", "", None, "x" * 700):
    chk(f"nessun conto: {(f or '')[:40]}", c.fatti(f) == [], c.fatti(f))
PAGA = "6 ore e 45 minuti (6,75 ore) a 11 euro l'ora fanno 74,25 euro"
for f, atteso in (("ho lavorato 6 ore e 45 a 11 euro l'ora, quanto prendo?", PAGA), ("se prendo 11 euro l'ora e ho fatto 6 ore e 45 quanto mi viene", PAGA), ("6h45 a 11€/h", PAGA), ("sei ore e tre quarti a undici euro all'ora", PAGA),
                  ("quanto fa 6 ore e 45 minuti di pulizie a 11 euro all'ora?", PAGA), ("quanto guadagno con 7 ore e mezza a 9,50 l'ora", "7 ore e 30 minuti (7,5 ore) a 9,5 euro l'ora fanno 71,25 euro"),
                  ("20 ore a 8 euro l'ora", "20 ore a 8 euro l'ora fanno 160 euro"), ("mi danno 10 euro l'ora per 7,5 ore, quanto fa", "7,5 ore a 10 euro l'ora fanno 75 euro")):
    chk(f, c.fatti(f) == [atteso], c.fatti(f))
for f in ("quanto dura un volo di 6 ore", "lavoro 6 ore a 10 km da casa", "parto alle 6 e in 3 ore sono a 100 all'ora in autostrada", "il parcheggio costa 2 euro l'ora", "il corso dura 3 ore e costa 45 euro"):
    chk(f"nessun conto: {f}", c.fatti(f) == [], c.fatti(f))
chk("quando chiede solo quanto fa non servono le schede", c.solo_un_conto("ho lavorato 6 ore e 45 a 11 euro l'ora, quanto mi devono dare?") is False and c.solo_un_conto("ho lavorato 6 ore e 45 a 11 euro l'ora, quanto prendo?")
    and c.solo_un_conto("quanto fa il 22% di 350?"))
for f in ("quanto prendo netti con 6 ore a 11 euro l'ora?", "quanto prendo con 6 ore a 5 euro l'ora? è legale?", "quanto dura il latte aperto?", "se guadagno 1200 euro il quinto di 1200 me lo possono pignorare?", ""):
    chk(f"qui le schede servono: {f}", not c.solo_un_conto(f))
for f, scritta, detta in (("quanto fa il venti per cento di centotrentacinque", "Il 20% di 135 è **27**.", "Il 20% di 135 è 27."), ("Quanto fa 12 x 13?", "12 × 13 = **156**.", "12 per 13 fa 156."), ("quant'è il 15% di 48 €", "Il 15% di 48 è **7,20** euro.", "Il 15% di 48 è 7,20 euro."),
                          ("mi dici quanto fa il doppio di 18 per favore?", "Il doppio di 18 è **36**.", "Il doppio di 18 è 36."), ("ciao jack, quanto fa 3 virgola 5 per 4", "3,5 × 4 = **14**.", "3,5 per 4 fa 14."), ("calcola 1000 diviso 7", "1.000 : 7 = circa **142,86**.", "1.000 diviso 7 fa circa 142,86.")):
    chk(f"la risposta del programma: {f}", c.risposta(f, primo=False) == scritta and c.risposta(f, True) == detta, (c.risposta(f, primo=False), c.risposta(f, True)))
for f in ("quanto fa 2+2? usa la calcolatrice", "quanto fa 17x23? spiegami i passaggi", "quanto fa 100 diviso 0", "il 50% di sconto", "un maglione da 89,90 euro scontato del 30 per cento quanto viene?", "se ho 12 mele e ne mangio il 25% di 12 quante restano", "quanto fa 7x8=56", "24/7", "", None, "ciao"):
    chk(f"qui risponde l'AI: {f}", c.risposta(f) == "", c.risposta(f))
chk("«4x5» a metà di una chat può essere una misura", c.risposta("4x5") == "4 × 5 = **20**." and c.risposta("4x5", primo=False) == "")
ora = datetime(2026, 12, 24, 10, 0)
chk("arriva accanto alla domanda", "il 20% di 135 è 27" in ragionamento.fatti_certi("quanto fa il venti per cento di centotrentacinque", ora))
chk("anche l'ora tra un'ora e mezza", "04:50" in ragionamento.fatti_certi("sono le tre e venti, tra un'ora e mezza che ore sono?", ora))
for f in ("se parto alle sette e un quarto e ci metto un'ora e cinquanta a che ora arrivo", "se inizio alle otto e lavoro sei ore quando finisco"):
    chk(f"un conto non si cerca sul web: {f}", "[Nota dell'app" in ragionamento.fatti_certi(f, ora) and da_cercare.cosa_cercare(f, adesso=ora) is None, da_cercare.cosa_cercare(f, adesso=ora))
chk("un orario vero invece sì", da_cercare.cosa_cercare("a che ora parte il primo treno per Roma domani da Firenze?", adesso=ora) is not None)

da = time.perf_counter()
for x in ("9" * 600, "1 per " * 100, "6 ore e " * 80, "11 euro l'ora " * 45, "6 ore a " * 80, "6h45" * 150, "20% " * 150, "uno due " * 75, "1.000." * 100, "sconto del 1% " * 40, "1,1 " * 150, "mille " * 100, "quanto fa " + "1+" * 290, "mila" * 150, "un quarto di " * 45):
    c.fatti(x)
chk("veloce anche coi testi strani", time.perf_counter() - da < 1, round(time.perf_counter() - da, 2))

# Conti sbagliati trovati rileggendo il codice (24/12/2026)
for f, atteso in (("quant'è l'8 per mille?", ""), ("quanto fa 5 meno 5", "5 − 5 = **0**."), ("quanto fa 0.125 x 8", "0,125 × 8 = **1**."), ("4-4-2", ""), ("quanto fa meno 5 più 3", ""), ("il 20% di 150mila euro", "Il 20% di 150.000 è **30.000** euro."),
                  ("quanto è il 4% di 2 milioni", "Il 4% di 2.000.000 è **80.000**."), ("quanto fa 1.250 x 4", "1.250 × 4 = **5.000**."), ("quanto fa 1 diviso 1000000", "1 : 1.000.000 = **0,000001**.")):
    chk(f"risponde da solo: {f}", c.risposta(f) == atteso, c.risposta(f))
for f, no, si in (("quanto fa -5 + 3", "8", ""), ("quanto fa 100:4+5", "= 9", ""), ("quanto fa 8:2x4", "= 8", ""), ("quanto fa (10-2)*3+1", "= ", ""), ("quante ore sono 2 giorni e 5 ore", "48", ""), ("lavoro 6 ore, 5 giorni a settimana, a 8 euro l'ora: quanto guadagno?", "48,67", ""),
                  ("ho pagato 80 euro un maglione scontato del 20%, quanto costava prima?", "64", ""), ("sconto del 20% e poi del 10% su 100 euro", "fa 80", ""), ("5 per mille di 20000", "5.000", ""), ("babysitter 3 ore e 2 bambini a 10 euro l'ora", "30,33", ""),
                  ("lavoro 6 ore e 45 a 11 euro l'ora quanto prendo", "xx", "74,25"), ("500 euro + iva al 10%", "xx", "550"), ("maglione da 80 euro scontato del 20%", "xx", "64"), ("sconto del 10% su 20 mila euro", "18 ", "18.000"), ("quante ore sono 3 giorni", "xx", "72")):
    n = " ; ".join(c.fatti(f))
    chk(f"la nota all'AI: {f}", no not in n and si in n, n)

print("tutto ok" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
