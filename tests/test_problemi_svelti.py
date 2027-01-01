"""Le quindici regole di app/problemi_svelti.py, coi casi in cui devono tacere (1/1/2027)."""
import os, sys
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import conti_comuni, problemi_svelti, tempo
male = 0
for q, c in {"ho preso 1450 euro di stipendio per 168 ore, quanto prendo all'ora?": "8,63 €", "affitto 650, bollette 120, spesa 300, guadagno 1400, quanto mi resta?": "restano 330 €", "affitto 650, bollette 120, spesa 300 a settimana, guadagno 1400, quanto mi resta?": "",
             "benzina a 1,75 al litro, metto 40 euro, quanti litri?": "22,9 litri", "prendo 1400 euro al mese per 40 ore a settimana, quanto è all'ora?": "", "quanto guadagno 9 euro l'ora 20 ore a settimana": "", "ho 23 anni e mia sorella 17, tra quanti anni insieme faremo 50?": "5 anni", "ho 1200 euro e spendo 35 al giorno, quanti giorni duro?": "34 giorni",
             "3 pizze da 8,50 e 4 birre da 5, diviso 4": "11,38 €", "3 pizze da 8,50 e 4 birre da 5, diviso 4 con 10 euro di coperto": "", "rata da 210 euro per 48 mesi su un'auto da 8500, quanti interessi pago?": "1.580 €", "rata da 210 euro per 48 mesi su un'auto da 8500 con anticipo di 1000, quanti interessi pago?": "",
             "due amici si dividono 75 euro ma uno mette 15 in più": "45 €", "quanti barattoli da 2,5 litri per 11 litri": "5 barattoli", "quante bottiglie da 75 cl per 6 litri": "8 bottiglie", "quanti barattoli da 2 kg per 11 litri": "",
             "un rubinetto perde 2 litri l'ora, quanti in una settimana?": "336 litri", "serbatoio da 50 litri pieno a tre quarti, quanti litri ho?": "37,5 litri", "se 4 operai ci mettono 6 giorni, 3 operai quanti?": "8 giorni", "ho 7,5 di media con 4 voti, che media ho se prendo 5?": "= 7",
             "1 kg di farina costa 1,10, quanto 350 grammi?": "0,39 €", "ho letto 3/5 di un libro di 350 pagine, quante me ne mancano?": "ne mancano 140"}.items():
    r = " ".join(problemi_svelti.fatti(conti_comuni._liscia(q)))
    if (c not in r) if c else r:
        male += 1; print("FAIL", q, "=>", r)
O = datetime(2027, 1, 1, 15, tzinfo=ZoneInfo("Europe/Rome"))
for q, c in {"ho letto 3/5 di un libro di 350 pagine, quante me ne mancano?": False, "quanti giorni mancano al 3/5?": True, "quanti giorni mancano al 3/5 di quest'anno?": True}.items():
    if bool(tempo.fatti(q, O)) != c:
        male += 1; print("FAIL tempo", q, tempo.fatti(q, O))
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
