"""Indovinelli, trabocchetti e serie di numeri (app/indovinelli.py, 1/1/2027)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import conti_comuni, indovinelli
male = 0
def chk(q, c, r):
    global male
    if (c not in r) if c else r:
        male += 1; print("FAIL", q, "=>", str(r)[:200])
for q, c in {"se 5 macchine fanno 5 pezzi in 5 minuti, quanto ci mettono 100 macchine a fare 100 pezzi?": "ci mettono 5 minuti", "se 3 gatti prendono 3 topi in 3 minuti quanti gatti servono per 100 topi in 100 minuti?": "ne servono 3",
             "se 2 galline fanno 4 uova in 6 giorni, quanto ci mettono 3 galline a fare 12 uova?": "ci mettono 12 giorni", "le ninfee raddoppiano ogni giorno e coprono il lago in 30 giorni, quando ne coprono metà?": "29 giorni",
             "un contadino ha 17 pecore, muoiono tutte tranne 9, quante ne restano?": "ne restano 9", "una lumaca sale 3 metri al giorno e scende 2 di notte, pozzo di 10 metri, quanti giorni?": "giorno 8", "un pozzo è profondo 12 metri, la lumaca sale 5 metri e scivola 2, quanti giorni ci mette?": "giorno 4",
             "un mattone pesa 1 kg più mezzo mattone, quanto pesa?": "pesa 2 kg", "se asciugo 3 magliette al sole in 3 ore, quanto ci mettono 6 magliette?": "sempre 3 ore", "Ada ha 3 fratelli e ogni fratello ha 2 sorelle, quante sorelle ha Ada?": "ne ha 1",
             "un medico ti dà 3 pastiglie da prendere ogni mezz'ora, quanto durano?": "1 ora", "se corro e supero il secondo in che posizione sono": "è secondo", "pesa di più un chilo di piume o un chilo di ferro?": "uguale", "quanti mesi hanno 28 giorni?": "tutti e dodici",
             "devo lavare la macchina, l'autolavaggio è a 50 metri, vado a piedi o in macchina?": "deve essere lì", "se 5 operai fanno 2 muri in 8 giorni, quanto costano?": "", "lavo la macchina in cortile e poi vado a piedi al lavoro": "", "ho 3 mele e 2 pere, quante ne restano?": "",
             "cuocio 3 torte in 40 minuti e poi 2 pizze, quanto zucchero?": "", "3 compresse da prendere ogni 8 ore per 5 giorni quante sono": "", "quanto pesa un mattone": ""}.items():
    chk(q, c, " ".join(conti_comuni.fatti(q)) if c else " ".join(indovinelli.fatti(conti_comuni._liscia(q))))
for q, c in {"numero mancante 2 4 8 16 ?": "**32**", "continua la serie 1 1 2 3 5 8": "**13**", "1, 4, 9, 16, ?": "**25**", "3, 6, 9, 12, che numero viene dopo": "**15**", "completa la sequenza 2, 3, 5, 7, 11": "**13**", "2, 6, 12, 20, 30, ?": "**42**", "100, 90, 80, 70, ?": "**60**",
             "1, 8, 27, 64, ?": "**125**", "1 2 3 4": "", "7, 3, 9, 1, ?": "", "333 1234567 12 44": "", "1, 2, 4, ?": "", "ho comprato 2, 4, 6 e 8 uova": ""}.items():
    chk(q, c, indovinelli.risposta(q))
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
