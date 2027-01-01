"""Feste, ponti, festa della mamma, «90 giorni da oggi», «60 giorni dal 15 gennaio» (app/feste_e_giorni.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import sys
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import da_stampare, feste_e_giorni as F, giorno_giusto, pronte, treni_diretti  # noqa: E402

OGGI = date(2027, 1, 1)
ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ZoneInfo("Europe/Rome"))
male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:900])


r = F.risposta("giorni festivi 2027", OGGI)
chk("feste: dodici, col 4 ottobre", r.count("\n- ") == 13 and "lunedì 4 ottobre: **San Francesco**" in r and "domenica 28 marzo: **Pasqua**" in r and "patrono" in r, r)
chk("nel 2025 il 4 ottobre non era festa", "Francesco" not in F.risposta("feste nazionali del 2025", OGGI), F.risposta("feste nazionali del 2025", OGGI))
r = F.risposta("ponti 2027", OGGI)
chk("ponti", "**Festa della Repubblica**" not in r and "**Ognissanti**, lunedì 1 novembre: 3 giorni di fila" in r and "Liberazione (domenica)" in r and "Immacolata" not in r, r)
r = F.risposta("quando sono i ponti del 2026", OGGI)
chk("ponti del 2026: martedì 2 giugno, martedì 6 gennaio", "martedì 2 giugno: prendendo lunedì 1 sono 4 giorni" in r and "martedì 8 dicembre: prendendo lunedì 7" in r, r)
# Date note, prese dai calendari
for q, d in (("quando è la festa della mamma", "Domenica 9 maggio 2027"), ("festa della mamma 2026 quando è", ""), ("quando è la festa della mamma 2026", "Domenica 10 maggio 2026"), ("quando è la festa del papà?", "Venerdì 19 marzo 2027"), ("quando è il black friday 2026", "Venerdì 27 novembre 2026"), ("quando è il black friday", "Venerdì 26 novembre 2027"),
             ("quando sono le ceneri 2026", ""), ("quando è il mercoledì delle ceneri 2026", "Mercoledì 18 febbraio 2026"), ("quando è martedì grasso", "Martedì 9 febbraio 2027"), ("quando è la pentecoste 2026", "Domenica 24 maggio 2026"), ("che giorno è il venerdì santo 2027", "Venerdì 26 marzo 2027"), ("quando è la prima domenica di avvento 2026", "Domenica 29 novembre 2026"),
             ("quando è la prima domenica di avvento 2023", "Domenica 3 dicembre 2023"), ("quando è il corpus domini 2026", "Domenica 7 giugno 2026"), ("90 giorni da oggi", "Giovedì 1 aprile 2027"), ("tra 90 giorni che giorno è?", "Giovedì 1 aprile 2027"), ("100 giorni fa che giorno era", "Mercoledì 23 settembre 2026"), ("che giorno è tra 3 settimane", "Venerdì 22 gennaio 2027"),
             ("60 giorni dal 15 gennaio", "Martedì 16 marzo 2027"), ("scadenza a 60 giorni dal 15 gennaio", "Martedì 16 marzo 2027"), ("quanti giorni tra 3 marzo e 20 aprile", "48 giorni"), ("quanti giorni ci sono tra il 20 dicembre e il 6 gennaio", "17 giorni"), ("età di chi è nato nel 1987", "39 o 40 anni"), ("quanti anni ho se sono nato nel 2000", "")):
    chk(q, (f"**{d}" in F.risposta(q, OGGI)) if d else not F.risposta(q, OGGI).startswith("**None"), F.risposta(q, OGGI))
chk("giorni lavorativi fra due date", "**30 giorni lavorativi**" in F.risposta("giorni lavorativi tra il 10 gennaio e il 20 febbraio", OGGI), F.risposta("giorni lavorativi tra il 10 gennaio e il 20 febbraio", OGGI))
for anno in range(2024, 2040):   # contate a mano da un altro verso
    mamma = [date(anno, 5, g) for g in range(1, 32) if date(anno, 5, g).weekday() == 6][1]
    avv = [date(anno, 11, 27) + timedelta(k) for k in range(7) if (date(anno, 11, 27) + timedelta(k)).weekday() == 6][0]
    bf = [date(anno, 11, g) for g in range(1, 31) if date(anno, 11, g).weekday() == 3][3] + timedelta(1)
    for q, d in (("festa della mamma", mamma), ("prima domenica di avvento", avv), ("black friday", bf)):
        if F._detta(d, True).capitalize() not in F.risposta(f"quando è {'il' if q[0] == 'b' else 'la'} {q} {anno}", OGGI):
            chk(f"{q} {anno}", False, (d, F.risposta(f"quando è la {q} {anno}", OGGI)))
chk("16 anni di feste mobili", True)
for q in ("feste di compleanno", "ponti", "ponti di roma", "festa", "quando è la festa di marta", "quando è la partita", "quanti giorni sto a roma", "tra 10 giorni", "60 giorni", "giorni", "ho 90 giorni da oggi per pagare", "feste a tema 2027", "60 giorni dal 31 febbraio", "quando è la mamma", "giorni di ferie 2027"):
    chk(f"tace: {q}", not F.risposta(q, OGGI), F.risposta(q, OGGI))
chk("4 ottobre: lo sanno anche i treni e il controllo dei giorni", treni_diretti.festivo(date(2027, 10, 4)) and (10, 4) in giorno_giusto._FESTE and date(2027, 10, 4) in da_stampare.feste(2027))
chk("dalla strada di sempre", "9 maggio" in pronte.risposta("mi dici quando è la festa della mamma?", ORA), pronte.risposta("mi dici quando è la festa della mamma?", ORA))
t0 = time.perf_counter()
for brutto in ("quando è la " + "a " * 50, "1 giorni " * 13, "tra " * 29, "feste " * 19, "giorni tra 1 maggio " * 5):
    F.risposta(brutto, OGGI)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
