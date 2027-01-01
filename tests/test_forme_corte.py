"""«Piedi in metri 6», «numero romano 2027», «fuso orario new york» (app/forme_corte.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import battitura, conti_comuni, forme_corte, pronte, subito  # noqa: E402

ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ZoneInfo("Europe/Rome"))
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


def dice(q):
    t = battitura.corretta(q) or q
    d = subito._domanda(t)
    return subito.orologio(d, ORA) or subito.conversione(d) or pronte.risposta(t, ORA)


for q, dentro in (("piedi in metri 6", "1,83"), ("pollici in cm 55", "139,7"), ("fahrenheit in celsius 100", "**37,8 °C**"), ("da km a miglia 10", "6,21"), ("numero romano 2027", "MMXXVII"), ("2027 numero romano", "MMXXVII"), ("mcmxc in numeri", "**1990**"), ("segno zodiacale del 23 novembre", "Sagittario"), ("segno del 5 aprile", "Ariete"),
                  ("è primo 97?", "**Sì**"), ("91 primo", "**No**"), ("fuso orario new york", "**03:20**: 6 ore indietro"), ("differenza di fuso con Tokyo", "8 ore avanti"), ("quante ore di differenza ci sono con new york?", "6 ore indietro"), ("ff in decimale", "**255**"), ("se qui sono le 15 a new york che ore sono", "**09:00**"), ("se da noi sono le 20:30 a tokyo che ore sono?", "**04:30** del giorno dopo")):
    chk(q, dentro in dice(q), (forme_corte.lunga(q), dice(q)))
for q in ("anna in casa 6", "vado in centro a 30", "numero romano", "differenza con marco", "ora di cena", "fuso orario", "segno della croce 3", "primo piatto 20", "sono primo 3", "se qui sono le 15 a casa che ore sono", "se qui sono le 99 a tokyo che ore sono", "orario treni roma", "ora legale", "casa in affitto 600"):
    chk(f"niente di inventato: {q}", not dice(q), (forme_corte.lunga(q), dice(q)))
chk("la nota dei gradi va nel verso giusto", conti_comuni._misure("fahrenheit in celsius 100") == ["100 °F sono 37,8 °C"] and conti_comuni._misure("quanti fahrenheit sono 100 gradi") == ["100 °C sono 212 °F"], conti_comuni._misure("fahrenheit in celsius 100"))
chk("litri per cento km, e il prezzo detto senza euro", "32,40 €" in str(conti_comuni.fatti("costo benzina 300 km 6 litri per 100 km a 1,80", [])), conti_comuni.fatti("costo benzina 300 km 6 litri per 100 km a 1,80", []))
t0 = time.perf_counter()
for brutto in ("a " * 35, "in " * 23, "1" * 69, "fuso " * 13, "xxxxx " * 11):
    for _ in range(20):
        forme_corte.lunga(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
