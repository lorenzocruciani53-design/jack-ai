"""Le regole di app/problemi_misti.py, coi casi in cui devono tacere (1/1/2027)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import conti_comuni, problemi_misti
male = 0
for q, c in {"ho 2 figli, uno ha 4 anni e l'altro il triplo, quanti anni ha il grande?": "= 12", "quanti caffè posso prendere con 10 euro se costa 1,30": "7 interi", "compro 3 kg di mele a 2,20 e pago con 10 euro, quanto resto?": "3,40 € di resto", "un pacco da 12 costa 4,80 e uno da 20 costa 7, quale conviene?": "conviene quello da 20",
             "detersivo 2 litri a 5,60 o 3 litri a 7,90?": "conviene 3 litri", "yogurt 4 da 125 g a 1,89 oppure 500 g a 1,69": "conviene 500 g", "2 litri a 5 euro o 1 kg a 3 euro, quale conviene?": "", "biglietto 1,50, abbonamento mensile 35, faccio 2 viaggi al giorno per 22 giorni, conviene?": "31 € in meno",
             "biglietto 1,50, abbonamento 35, faccio 10 viaggi, conviene?": "convengono i biglietti, 20 €", "affitto una macchina a 45 al giorno per 4 giorni più 0,20 al km per 300 km": "= 240 €", "volo 120 a testa, hotel 300 in tutto, siamo in 4, quanto a testa?": "195 € a testa",
             "stipendio lordo 1800 per 13 mensilità, ral?": "23.400 €", "guadagno 28000 lordi all'anno, quanto al mese lordo su 14 mensilità": "2.000 €", "lunedì 8 ore, martedì 7 ore e mezza, mercoledì 6 ore e 45, totale?": "22 ore e 15 minuti",
             "il treno parte alle 7:42, ci metto 25 minuti e voglio arrivare 10 minuti prima": "si esce alle 7:07", "un film di 2 ore e 20, sono le 21:50, finisce entro mezzanotte?": "0:10", "cuocio un arrosto da 1,2 kg, 40 minuti ogni kg più 20 minuti": "68 minuti",
             "ho 500 g di farina e la ricetta ne vuole 180 per 12 biscotti, quanti biscotti vengono?": "33 biscotti", "la ricetta è per uno stampo da 24 cm, io ho 28, di quanto aumento?": "1,4", "diluisco 1 a 5 con 2 litri d'acqua, quanto detersivo?": "400 ml", "candeggina 20 ml per litro, secchio da 8 litri": "160 ml",
             "quanti metri di filo per recintare 20x35 con 3 giri": "330 metri", "un quadro 60x80, cornice larga 5 cm, misura esterna?": "70 × 90", "tetto 8x12, pannelli da 1,7x1, quanti ce ne stanno?": "56", "scala: altezza 2,80 gradini da 17 cm, quanti?": "16 gradini",
             "Con lo stampo da 28 cm le dosi vanno moltiplicate per circa 1,36": "", "ho 10 euro e 3 amici, quanto resto qui?": "", "la teglia è 20x30, io ho 24 cm": "", "compro 3 kg di mele a 2,20 e 2 pani, pago con 10 euro, quanto resto?": ""}.items():
    r = " ".join(problemi_misti.fatti(t := conti_comuni._liscia(q)) or problemi_misti.quale_conviene(t))
    if (c not in r) if c else r:
        male += 1; print("FAIL", q, "=>", r)
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
