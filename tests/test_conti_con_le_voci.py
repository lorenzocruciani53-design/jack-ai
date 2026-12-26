"""«Mercato: 113,30 euro (caffe' 75 x 0,50 + cioccolata 14 x 0,70 + …)» (26/12/2026): i conti coi nomi delle voci in mezzo ai numeri si rifanno come gli altri, e solo se ogni addendo e' fatto cosi'.
Prima non li vedeva nessuno; e di «caffe' 75 x 0,50 + merendine 25 x 1,20 = 67,50», giusto, si guardava solo l'ultimo pezzo, che da solo non torna."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import conti_giusti as C, somme as S

passati = tutti = 0


def ver(ok, nome, extra=""):
    global passati, tutti
    tutti += 1
    passati += bool(ok)
    print(("OK   " if ok else "FAIL ") + nome, "" if ok else f"-> {extra}")


QUATTRO = "caffe' 75 x 0,50 + cioccolata 14 x 0,70 + acqua 26 x 1,00 + merendine 25 x 1,20"   # 103,30
for testo, detto, giusto in (
    (f"Mercato: 113,30 euro ({QUATTRO})", "113,30", "103,30"), (f"**Mercato**: **113,30 €** ({QUATTRO.replace('x', '×')})", "113,30", "103,30"), (f"Mercato: {QUATTRO} = 113,30 €", "113,30", "103,30"), (f"| Mercato | {QUATTRO} = **113,30** |", "113,30", "103,30"),
    ("- Tribunale: 82,40 (caffè 130 x 0,40 + acqua 18 x 1,00 + merendine 10 x 1,20)", "82,40", "82,00"), ("Preventivo: porte 3 x 280 + maniglie 6 x 12,50 + stipiti 3 x 45 = 1.150 euro", "1.150", "1.050"), ("Mensa: 18 pasti x 4,50 + 3 merende x 1,20 = 74,60 €", "74,60", "84,60"),
    ("Cantiere: 1.340 € (manodopera 32 x 28 + materiale 4 x 86)", "1.340", "1.240"), ("piastrelle: 24 x 18,90 € + colla: 6 x 12,50 € = 538,60 €", "538,60", "528,60"), ("biglietti adulti 2 x 14 + biglietti ragazzi 3 x 8 = 62 €", "62", "52"), ("Sala (3 x 80) + sedie (40 x 1,50) = 320 €", "320", "300"),
    ("Order total: 63.50 (bowls 12 x 3.50 + lids 5 x 2.50)", "63.50", "54.50"), ("Kaffee 12 x 2,50 + Kuchen 8 x 3,20 = 65,60 €", "65,60", "55,60"), ("cafés 12 x 1,80 + croissants 10 x 1,30 = 44,60 €", "44,60", "34,60"), ("cafés 12 x 1,80 + bocadillos 10 x 3 = 61,60 €", "61,60", "51,60"),
    ("caffè 75 x 0,50 + cioccolata 14 x 0,70 = 113,30", "113,30", "47,30"), (f"Al Mercato quel giorno in tutto fanno 113,30 € ({QUATTRO})", "113,30", "103,30"), (f"| Mercato | 113,30 € ({QUATTRO}) | gettoniera nuova |", "113,30", "103,30"),
    ("biglietti adulti 2 x 14 + biglietti ragazzi 3 x 8 = 53 €", "53", "52"), (f"Mercato: 103,31 € ({QUATTRO})", "103,31", "103,30"),
):
    r = C.sbagliati(testo)
    ver([(s.detto, s.giusto) for s in r] == [(detto, giusto)] and testo[slice(*r[0].dove)] == detto and S._somma_sbagliata(testo) == r[0] and giusto in S.a_mente({}, "", testo), f"non torna: {testo[:80]}", r)
for perche, testo in (
    ("torna", f"Mercato: 103,30 euro ({QUATTRO})"), ("torna", f"{QUATTRO} = 103,30 €"), ("torna, arrotondato", f"Totale: 103 euro ({QUATTRO})"), ("torna, e' un circa", "caffè 75 x 0,50 + cioccolata 14 x 0,70 ≈ 47 €"), ("torna", "18 pasti x 4,50 + 3 merende x 1,20 = 84,60 €"),
    ("i trovati, non i dovuti", f"Mercato: ne hai trovati 113,30 euro ({QUATTRO})"), ("quello che c'e' nel foglio", f"Nel foglio c'è 113,30 ({QUATTRO})"), ("quello che manca", "Mancano 40,00 euro (caffè 75 x 0,50 + cioccolata 14 x 0,70)"), ("circa", f"circa 110 euro ({QUATTRO})"), ("scontato", f"Totale con lo sconto: 90,00 euro ({QUATTRO})"),
    ("in inglese, quelli contati", "You found 63.50 (bowls 12 x 3.50 + lids 5 x 2.50)"), ("per due giorni", "Per due giorni: caffè 3 x 1,20 + cornetti 3 x 1,50 = 16,20"), ("a testa", "caffè 3 x 1,20 + cornetti 3 x 1,50 = 2,70 a testa"), ("manca un pezzo", "120,50 euro (caffè 75 x 0,50 + cioccolata 14 x 0,70 + altro)"),
    ("coi puntini", "120,50 euro (caffè 75 x 0,50 + cioccolata 14 x 0,70 + ...)"), ("l'IVA", "caffè 75 x 0,50 + cioccolata 14 x 0,70 + IVA 10% = 52,03 €"), ("lo sconto", "sconto 10 € + caffè 75 x 0,50 + tè 2 x 1 = 49,50"), ("comincia prima", "5 + caffè 75 x 0,50 + tè 2 x 1 = 44,50"), ("finisce dopo", "caffè 75 x 0,50 + tè 2 x 1 + 5 = 44,50"),
    ("un meno", "caffè 75 x 0,50 + tè 2 x 1 - 5 = 34,50"), ("i minuti", "30 minuti x 12 + 45 minuti x 12 = 15 €"), ("le dozzine", "2 dozzine x 0,40 + 3 dozzine x 0,50 = 27,60"), ("tre fattori", "sala 2 ore x 3 giorni x 20 + pulizie 1 x 40 = 160"), ("continua", "caffè 75 x 0,50 + cioccolata 14 x 0,70 = 47,30 x 2 = 94,60"),
    ("arrotondato in su", f"Ti servono 104 euro ({QUATTRO})"), ("arrotondato, e lo dice dopo", f"100 euro ({QUATTRO}), arrotondato"), ("quelli in cassa", f"Mercato: in cassa 113,30 ({QUATTRO})"), ("quanti ce n'erano", f"Mercato: dovevano essere 103,30, ce n'erano 113,30 ({QUATTRO})"),
    ("una frase lunga che dice altro", f"Per il Mercato la signora ha portato a casa 113,30 ({QUATTRO})"), ("misure", "Misure: tavolo 120 x 80 + panca 120 x 40 (in centimetri)"), ("zero", "caffè 0 x 0 + tè 0 x 0 = 0"), ("niente", ""),
):
    ver(not S._somma_sbagliata(testo) and C.arrotonda_bene(testo) == testo, f"zitto, {perche}: {testo[:80]}", C.sbagliati(testo))
ver(C.sbagliati(f"{QUATTRO} = 103,30 €") == [], "di un conto giusto non si guarda solo l'ultimo pezzo", C.sbagliati(f"{QUATTRO} = 103,30 €"))
# quelli di prima sono rimasti com'erano
for testo, quanti in (("- caffè 3 x 2 = 7", 1), ("* tè 3 x 2 = 7", 1), ("82 ÷ (1,75 × 1,75) = 26,7", 1), ("120 + 35,50 + 12 = 177,50", 1), ("456 km × 0,42 €/km = 191,52 €", 0), ("9 × 5,50 € = 49,50 €", 0), ("x + 3 + 4 = 10", 0), ("2 ore x 3 + 4 = 10", 0)):
    ver(len(C.sbagliati(testo)) == quanti, f"i conti senza voci: {testo}", C.sbagliati(testo))
due = f"Mercato: 113,30 euro ({QUATTRO}).\nE la spesa: 12 + 3 = 16.\nPoi caffè 2 x 1 + tè 3 x 1 = 6."
ver([s.giusto for s in C.sbagliati(due)] == ["103,30", "15", "5"], "in ordine, coi conti di prima", C.sbagliati(due))
ver(C.arrotonda_bene("Marmo 3 x 1,112 + resina 2 x 1 = 5,34 €") == "Marmo 3 x 1,112 + resina 2 x 1 = 5,34 €" and C.arrotonda_bene("Marmo 3 x 1,112 + resina 2 x 1 = 5,33 €") == "Marmo 3 x 1,112 + resina 2 x 1 = 5,34 €", "l'ultima cifra si mette a posto anche qui", C.arrotonda_bene("Marmo 3 x 1,112 + resina 2 x 1 = 5,33 €"))
# Quello che torna all'AI: di «Cartiera: 112,20 (…)» era giusto il totale, e i caffe' erano quelli della Stazione. Non si dice quale dei due correggere, e si dicono tutti insieme.
CARTIERA = "caffè 140 × 0,50 + cioccolata 20 × 0,70 + acqua 36 × 1,00 + merendine 15 × 1,20"   # 138,00
risposta = f"- **Cartiera**: 112,20 € ({CARTIERA})\n- **Mercato**: 113,30 € ({QUATTRO.replace('x', '×')})\n- **Municipio**: 73,00 € (caffè 90 × 0,50 + tè 10 × 0,60 + acqua 22 × 1,00)\n- **Tribunale**: 82,40 € (caffè 130 × 0,50 + acqua 18 × 1,00 + merendine 10 × 1,20; caffè a 0,40)"
no = S.a_mente({"nomi_attivi": "calcola"}, "Riempi la colonna", risposta)
ver("fa 138,00, non 112,20" in no and "fa 103,30, non 113,30" in no and "73,00" not in no and "82,40" not in no, "i conti che non tornano si dicono tutti insieme, e solo quelli", no)
ver("o il totale o quello che hai messo nel conto" in no and "col numero giusto" not in no and "con calcola" in no and "con calcola" not in S.a_mente({}, "", risposta), "non si dice che e' sbagliato il totale: puo' esserlo quello che c'e' nel conto", no)
ver(not S.a_mente({}, "Riempi la colonna", risposta.replace("112,20", "138,00").replace("113,30", "103,30")), "zitto quando tornano")
ver(S.corretta({"letti_pc": [f"{QUATTRO} 12 3"]}, f"Mercato: 113,30 € ({QUATTRO}). E la spesa: 12 + 3 = 18.") == f"Mercato: 113,30 € ({QUATTRO}). E la spesa: 12 + 3 = 15.", "in fondo si corregge solo la somma semplice coi numeri letti, come prima",
    S.corretta({"letti_pc": [f"{QUATTRO} 12 3"]}, f"Mercato: 113,30 € ({QUATTRO}). E la spesa: 12 + 3 = 18."))
ver("e' sbagliato: fa 15" in S.a_mente({}, "", "La spesa: 12 + 3 = 18."), "le somme semplici si dicono come prima", S.a_mente({}, "", "La spesa: 12 + 3 = 18."))
for storto in ("caffè 75 x 0,50 + " * 3000, "a " * 20000, "caffè " * 8000 + "7", "7 caffè x " * 4000, "1 a x 1 + " * 5000 + "= 3", "12 (" * 9000, "x x " * 9000, "é'" * 15000, "a: " * 15000, "1.111." * 8000, "a 1 x 1+" * 6000 + "=1", "3 (a 1 x 1 + b 2 x 2" * 2500, "+ x 1" * 8000, "+ a b c " * 5000 + "1 + 1 = 3"):
    t0 = time.process_time()
    C.sbagliati(storto), C.arrotonda_bene(storto + " = 3")
    ver(time.process_time() - t0 < 1.5, f"veloce: {storto[:16]!r}", time.process_time() - t0)
print(f"\n{passati}/{tutti} prove passate")
sys.exit(passati != tutti)
