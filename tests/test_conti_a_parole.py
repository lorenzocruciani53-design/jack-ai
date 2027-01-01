"""Altri conti detti a parole, e quando devono tacere (app/conti_a_parole.py, 1/1/2027)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import conti_a_parole as P, conti_comuni as C
male = 0
for q, atteso in {
    "siamo in 7 e il conto è 154 euro ma uno paga solo 10 quanto pagano gli altri": "24 € a testa", "lavoro 6 ore al giorno per 5 giorni a 9 euro l'ora quanto prendo al mese": "1.170 €", "ho 25 anni nel 2027 in che anno sono nato": "del 2002",
    "240 è quanto percento di 800": "30%", "da 36 a 42 che aumento è": "16,67%", "da 42 a 36 che calo è": "calo del 14,29%", "divido 1000 euro in parti 2 a 3": "400 € e 600 €", "area di un trapezio basi 6 e 10 altezza 4": "= 32",
    "quante ore sono dal lunedì alle 9 al mercoledì alle 17": "56 ore", "quante ore da venerdì alle 18:30 a lunedì alle 8": "61 ore e 30", "quante ore ci sono da lunedì alle 9 a lunedì alle 8": "167 ore",
    "se bevo 2 caffè al giorno a 1,20 quanto spendo in un anno": "876 €", "quanti kg di vernice per 45 metri quadri con resa 10": "4,5 kg", "ho preso 1450 di stipendio e ne spendo 600 di affitto e 320 di spesa quanto mi resta": "530 €",
    "se lavoro 38 ore in 5 giorni quante ore al giorno": "7 ore e 36", "devo dare 35 euro in 4 quanto a testa": "8,75 €", "quante bottiglie da 0,75 per fare 6 litri": "servono 8", "quante bottiglie da 75 cl per 10 litri": "servono 14", "ho il triplo degli anni di mia figlia che ne ha 12": "36 anni",
    "se ho 100 e perdo il 50% quanto devo guadagnare per tornare a 100": "aumento del 100%", "quanto prendo di straordinario 5 ore a 12 euro più 25%": "75 €"}.items():
    note = " ".join(C.fatti(q))
    if atteso not in note: male += 1; print("FAIL", q, note)
for q in ("siamo in 7 e il conto è 154 euro e il vino 20 ma uno paga solo 10 quanto pagano gli altri", "da 36 a 42 che taglia porto", "da 20 a 30 anni che differenza di prezzo c'è nell'assicurazione", "ho 2 figli nel 2027 in che anno andranno a scuola", "prendo 2 pastiglie al giorno quanto costano",
          "2 litri al giorno a 8 euro quanto spendo in un anno con 3 persone", "da lunedì a venerdì alle 9", "da venerdì alle 18 a lunedì cosa facciamo", "divido la casa in parti 2 a 3", "trapezio con basi 6 e 10"):
    if n := P.fatti(C._liscia(q)): male += 1; print("FAIL non doveva", q, n)
from app import compiti_svelti as S, conti_detti as D
for q, atteso in {"quanto è la metà di tre quarti": "3/8", "un quarto di 1 chilo e mezzo": "375 g", "la metà di un'ora e mezza": "", "numero primo 91": "7 × 13", "è primo 97": "Sì", "1 è un numero primo": "No", "quante volte ci sta 0,25 in 10": "40 volte", "quanti venerdì 13 ci sono nel 2027": "13 agosto",
                  "quanti venerdì 13 nel 2026": "**3**", "quanti cubetti da 2 cm in un cubo da 10 cm": "125", "la metà di 6/8": "3/8"}.items():
    r = S.risposta(q)
    if (atteso not in r) if atteso else r: male += 1; print("FAIL", q, r)
for q in ("la metà di tre quarti", "un quarto di 1 chilo e mezzo", "la metà di 3 quarti"):
    if D.fatti(q): male += 1; print("FAIL nota sbagliata", q, D.fatti(q))
for q in ("il mio primo figlio", "numero primo in classifica", "quante volte ci sta 0 in 10", "la metà di niente", "quanti venerdì 13 nel 3000"):
    if S.risposta(q): male += 1; print("FAIL non doveva", q, S.risposta(q))
a = time.perf_counter()
for q in ("da lunedi alle 9 " * 20, "basi 6 e " * 30, "siamo in 7 conto " * 20, "da 1 a 2 " * 40, "1 " * 190): P.fatti(q)
if time.perf_counter() - a > 1: male += 1; print("FAIL lento")
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
