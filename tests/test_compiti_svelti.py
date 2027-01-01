"""Proporzioni, derivate, integrali, frazioni, arrotondamenti (app/compiti_svelti.py, 1/1/2027)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import compiti_svelti as C, conti_comuni
male = 0
for q, c in {"proporzione 3 : 5 = x : 20": "x = 12", "x : 4 = 6 : 8": "x = 3", "3 sta a 5 come 9 sta a x": "x = 15", "risolvi 7 : x = 2 : 5": "x = 17,5", "1 : 3 = x : 10": "x = 10/3", "derivata di x^3": "3x²", "derivata di 2x^3 - 5x + 7": "6x² − 5**", "derivata di sin(x)": "cos(x)", "derivata di x^2/2": "= x**",
             "calcola la derivata di f(x) = x^4 - 3x^2": "4x³ − 6x", "integrale di 2x": "x² + C", "integrale di x^2": "(1/3)x³ + C", "integrale di 1/x": "ln|x|", "derivata di x^x": "", "derivata di 5": "= 0", "derivata di sin(x)*x": "", "semplifica 18/24": "**3/4**", "semplifica 24/8": "**3**", "20% in frazione": "**1/5**",
             "12,5% in frazione": "**1/8**", "arrotonda 3,14159 a due decimali": "**3,14**", "arrotonda 2,675 a 2 decimali": "**2,68**", "arrotonda 9,996 al centesimo": "**10,00**", "arrotonda 0,04 ai decimi": "**0,0**", "notazione scientifica di 45000": "4,5 × 10⁴", "0,00032 in notazione scientifica": "3,2 × 10⁻⁴", "1.500.000 in notazione scientifica": "1,5 × 10⁶",
             "binario di 25": "**11001**", "converti 255 in esadecimale": "**FF**", "divisori di 36": "1, 2, 3, 4, 6, 9, 12, 18, 36", "è divisibile 1234 per 3": "**No**", "1236 è divisibile per 3?": "**Sì**", "divisori di 13": "primo",
             "derivata": "", "integrale": "", "pane integrale di farro": "", "farina integrale di grano": "", "arrotonda la cifra": "", "3 : 5": "", "il risultato è 3 : 1 come ieri": "", "semplifica questo testo": "", "integra il testo con 3 esempi": ""}.items():
    r = C.risposta(q)
    if (c not in r) if c else r:
        male += 1; print("FAIL", q, "=>", r)
r = " ".join(conti_comuni.fatti("mi risolvi questa proporzione per favore 3 : 5 = x : 20 e mi spieghi come si fa?"))
if "x = 12" not in r:
    male += 1; print("FAIL nota", r)
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
