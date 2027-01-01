"""I problemi di tutti i giorni gia' risolti per l'AI (app/problemi.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_comuni as C, conti_detti as D, problemi as P  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


def note(q):
    return " || ".join(D.fatti(q) + C.fatti(q))


CASI = """la cena costa 20-30 euro a testa, siamo in 4, quanto spendiamo?|= 120 €
ho 50 euro, compro 3 magliette da 12 euro, quanto mi resta?|= 14 €
ho 50 euro, compro 3 magliette da 12 euro e 2 calzini da 4, quanto mi resta?|= 6 €
ho 50 euro e compro 2 pizze da 8 euro e una birra da 5, quanto mi resta?|= 29 €
una bottiglia da 1,5 litri quanti bicchieri da 20 cl sono?|7 pieni
un treno parte alle 14:25 e ci mette 2 ore e 50, a che ora arriva?|17:15
sono le 21:40, il film dura 135 minuti, quando finisce?|23:55
se parto alle 23:30 e il viaggio dura 3 ore e mezza a che ora arrivo?|3:00 del giorno dopo
devo essere in aeroporto alle 6 e mezza e ci metto 1 ora e 50: a che ora parto?|fa le 4:40
parto alle 8 meno un quarto e ci metto mezz'ora, a che ora arrivo?|fa le 8:15
devo arrivare alle 9 e ci metto 40 minuti, a che ora parto?|8:20
devo essere in aeroporto 2 ore prima del volo delle 14:30, a che ora?|12:30
una pizza da 30 cm e una da 40 cm: quanto è più grande la seconda?|78% in più
se dormo 6 ore a notte quante ore dormo in una settimana?|= 42 ore
un rubinetto riempie una vasca da 180 litri in 12 minuti, quanti litri al minuto?|= 15 litri
ho 3 figli di 4, 7 e 12 anni, che età media hanno?|7,67
stipendio 1600, affitto 600, bollette 150, spesa 300: cosa mi resta?|= 550 €
10 persone mangiano 2 fette a testa, una torta ha 8 fette, quante torte?|quindi 3 torte
ho comprato 250 g di prosciutto a 28 euro al kg, quanto ho speso?|= 7 €
2 chili e mezzo di arance a 2 euro al kg quanto costano?|= 5 €
mezzo chilo di carne a 14 euro al kg quanto costa?|= 7 €
da 78 kg sono sceso a 71, che percentuale ho perso?|il 9%
cammino 5 km al giorno per 20 giorni, quanti km?|= 100 km
in classe siamo 24, i due terzi sono femmine, quanti maschi?|gli altri sono 8
300 g di farina per 12 biscotti, quanta per 30?|= 750 g
50 euro di buono e una spesa di 73,20, quanto pago?|23,20 €
ho 2 ore e devo fare 5 cose uguali, quanto per ognuna?|24 minuti
il telefono è al 35% e perde il 7% ogni ora, quanto dura?|= 5 ore
cambio 200 euro in dollari a 1,08|= 216 dollari
ho percorso 120 km in un'ora e mezza, che velocità media?|80 km/h
prosciutto 2,80 all'etto, quanto costa al kg?|28 € al chilo
formaggio a 18 euro al kg, quanto ne prendo con 5 euro?|= 278 g
ho pagato 176000 euro per 80 mq, quanto al mq?|= 2.200 €
un pacco da 6 bottiglie costa 2,40, quanto una bottiglia?|= 0,40 €
ho risposto bene a 27 domande su 40, che percentuale è?|= 67,5%
su 1200 iscritti hanno votato 780, che affluenza?|= 65%
un prato di 12 x 8 metri, il seme va 30 g al mq, quanto seme?|2,88 kg
un serbatoio da 1000 litri con 15 litri al minuto in quanto si riempie?|1 ora e 7 minuti
se risparmio 50 euro a settimana quando arrivo a 2000?|40 settimane
devo restituire 3600 euro, pago 150 al mese, in quanto finisco?|24 mesi, cioè 2 anni
il 20% del 50% di 300|questo è 30
ho fatto 12 ore di straordinario a 11,50 con maggiorazione del 25%|172,50 €
compro 2 kg di mele a 1,80 e 3 kg di pere a 2,20, quanto spendo?|in tutto 10,20 €"""
for riga in CASI.split("\n"):
    q, atteso = riga.split("|")
    chk(q[:70], atteso in note(q), note(q))
for q in ("la cena costa 20-30 euro a testa, siamo in 4 ma uno non paga", "La partita è finita alle 22:50 ed è durata 1 ora e 55: a che ora è cominciata?", "ho 50 euro, compro 3 magliette da 12 euro con lo sconto del 10%, quanto mi resta?", "parto alle 8 e ci metto 2 ore con 30 minuti di pausa, a che ora arrivo?", "300 g di farina per 12 biscotti e 2 uova, quanta per 30?",
          "ho 3 figli di 4, 7 e 12 anni, quanto devo dare di paghetta?", "da 78 a 71", "una pizza da 30 cm a 8 euro e una da 40 cm a 12, quale conviene?", "volo alle 14:30 con 2 valigie, a che ora?", "devo restituire 3600 euro al 5%, pago 150 al mese, in quanto finisco?", "siamo in 24, un terzo sono bambini e un quarto anziani, quanti adulti?"):
    chk(f"tace: {q[:60]}", not P.fatti(C._liscia(q)), P.fatti(C._liscia(q)))
chk("due sacchetti di peso diverso: mai sommare i prezzi al chilo", "in tutto 4 €" not in note("compro 2 kg di mele a 1,80 e 3 kg di pere a 2,20, quanto spendo?"))
caso, ok = random.Random(3), True
for _ in range(400):
    h, m, d = caso.randrange(24), caso.randrange(60), caso.randint(1, 600)
    r = P.fatti(C._liscia(f"parto alle {h}:{m:02d} e ci metto {d} minuti, a che ora arrivo?"))
    f = h * 60 + m + d
    ok = ok and r and f"fa le {f // 60 % 24}:{f % 60:02d}" in r[0] and ("giorno dopo" in r[0]) == (f >= 1440)
    n, p, a = caso.randint(2, 9), caso.randint(1, 40), caso.randint(1, 300)
    r = P.fatti(C._liscia(f"ho {a} euro, compro {n} magliette da {p} euro, quanto mi resta?"))
    ok = ok and r and (f"= {a - n * p} €" in r[0].replace(".", "") if a >= n * p else f"mancano {n * p - a} €" in r[0].replace(".", ""))
chk("800 conti a caso", ok, r)
t0 = time.perf_counter()
for brutto in ("ho 50 euro " * 40, "3 magliette da 12 " * 30, "2 ore e 30 " * 45, "parto alle 8 " * 40, "1, " * 180, "20% di " * 70):
    P.fatti(C._liscia(brutto[:590]))
chk("testi strani: veloce", time.perf_counter() - t0 < .8, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
