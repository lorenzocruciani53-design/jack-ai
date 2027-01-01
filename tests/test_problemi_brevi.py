"""I problemi di tutti i giorni (app/problemi_brevi.py): risultati controllati a mano l'1/1/2027, e le frasi dove deve tacere. Uso: python tests/test_problemi_brevi.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import conti_comuni as C, problemi_brevi as P  # noqa: E402

male = 0


def chk(nome: str, vero: bool, visto="") -> None:
    global male
    male += not vero
    print("ok  " if vero else "FAIL", nome, "" if vero else str(visto)[:200])


def note(q: str) -> str:
    return " ".join(P.fatti(C._liscia(q), 2027))


CASI = """ho 250 ml di panna e la ricetta ne vuole 400, quanta ne manca?|400 − 250 = ne mancano 150 ml
palestra 39 euro al mese, quanto spendo in un anno?|39 × 12 mesi = 468 euro
cena da 96 euro in 5, quanto a testa?|96 € diviso 5 = 19,20 € a testa
cena da 96 euro in 5 con 10% di mancia quanto a testa?|96 € più il 10% = 105,60 €; diviso 5 = 21,12 € a testa
ho fatto 640 km con 42 litri, quanti km al litro?|640 km diviso 42 litri = 15,2 km al litro, cioè 6,6 litri ogni 100 km
quanti metri di battiscopa per una stanza 4x3,5?|il giro è 2 × (4 + 3,5) = 15 metri, meno la larghezza delle porte; conviene prenderne un 10% in più per i tagli
parete 5 metri per 2,7, una latta di vernice copre 10 mq, quante latte?|5 × 2,7 = 13,5 mq; diviso 10 = 1,35, quindi 2 per una mano; con due mani 3
mutuo 650 euro al mese per 25 anni quanto pago in tutto?|650 € × 12 mesi × 25 anni = 195.000 €
ho pagato 85 euro un giubbotto che ne costava 125, che sconto ho avuto?|125 € − 85 € = 40 € in meno, uno sconto del 32%
2 kg di pane a 3,80 al kg|2 kg × 3,80 € al chilo = 7,60 €
350 grammi di prosciutto a 28 euro al chilo|0,35 kg × 28 € al chilo = 9,80 €
una pizza costa 7,50, quanto costano 6 pizze e 6 birre da 4 euro?|6 pizze × 7,50 € + 6 birre × 4 € = 69 €
in un pacco ci sono 24 merendine, ne mangiamo 3 al giorno, quanto durano?|24 diviso 3 = 8 giorni
mio nonno è nato nel 1941, quanti anni compie quest'anno?|2027 − 1941 = quest'anno compie 86 anni; prima del compleanno ne ha 85
mia figlia ha 8 anni e io 41, quanti anni avevo quando è nata?|41 − 8 = 33 anni, o uno in meno secondo i mesi dei compleanni
andata e ritorno 35 km al giorno per 20 giorni|35 × 20 giorni = 700 km
un tappeto 2x3 metri costa 18 euro al mq|2 × 3 = 6 mq; × 18 € = 108 €
ho 3 figli, 15 euro a testa a settimana, quanto in un mese di 4 settimane?|3 × 15 € × 4 settimane = 180 €
in 4 compriamo un divano da 1290 euro|1.290 € diviso 4 = 322,50 € a testa
con 50 euro quante confezioni da 3,49 compro?|50 € diviso 3,49 €: 14, per 48,86 €, e avanzano 1,14 €
un pacco di pannolini da 40 a 12,80, quanto costa ognuno?|12,80 € diviso 40 = 0,32 € l'uno
birra 3 per 2 a 1,50 l'una, quanto pago 6 birre?|6 pezzi con il 3x2: se ne pagano 4, 4 × 1,50 € = 6 € invece di 9 €
un biglietto ridotto costa 8 euro e l'intero 12, siamo 2 adulti e 3 bambini|2 × 12 € + 3 × 8 € = 48 €
ogni sigaretta costa 0,30, ne fumo 15 al giorno, quanto spendo al mese?|15 × 0,30 € = 4,50 € al giorno; × 30 giorni = 135 € al mese
ho mangiato 3 fette di una pizza da 8, che frazione resta?|restano 5 fette su 8: 5/8 della pizza
l'affitto è il 35% dello stipendio di 1600 euro, quanto è?|il 35% di 1.600 € = 560 €
ho 3/4 di litro di latte e ne uso 200 ml, quanto resta?|3/4 di litro sono 750 ml; 750 − 200 = 550 ml
un libro da 18 euro scontato del 15% più 3 euro di spedizione|18 € meno il 15% = 15,30 €; più 3 € = 18,30 €
affitto casa 750 euro più 80 di spese, quanto all'anno?|750 € + 80 € = 830 € al mese; × 12 = 9.960 € all'anno, se anche le spese sono al mese
compro 2 biglietti da 45 euro e 2 da 30, quanto spendo?|2 × 45 € + 2 × 30 € = 150 €
la mia macchina consuma 5,5 litri per 100 km, quanti km con 40 litri?|40 diviso 5,5 × 100 = circa 727 km
ho una tanica da 5 litri piena a metà, quanti litri ci sono?|5 litri × metà = 2,5 litri
un metro di stoffa costa 12 euro, 2 metri e mezzo?|2,5 metri × 12 € = 30 €
un corso di 40 ore a 2 ore a settimana quanto dura?|40 diviso 2 = 20 settimane
30 giorni di medicina, una scatola ne ha 12, ne prendo 2 al giorno, quante scatole?|30 giorni × 2 = 60; diviso 12 = 5, quindi 5 da comprare
cresce di 3 cm al mese, in un anno?|3 × 12 mesi = 36 cm
la stanza è 20 mq e alta 3 metri, quanti metri cubi?|20 mq × 3 m = 60 metri cubi
mille euro in 7 persone|1.000 € diviso 7 = 142,86 € a testa
se 3 penne costano 4,50 quante ne compro con 12 euro?|una costa 1,50 €; con 12 € ne compri 8
con 20 euro quanti caffè a 1,30?|20 € diviso 1,30 €: 15, per 19,50 €, e avanzano 0,50 €
il bambino pesa 12 kg, 0,5 ml per kg, quanti ml?|0,5 ml × 12 kg = 6 ml: è solo il conto, la dose e ogni quanto darla le dicono il medico o il foglietto
paracetamolo 15 mg per kg bambino 20 kg|15 mg × 20 kg = 300 mg: è solo il conto, la dose e ogni quanto darla le dicono il medico o il foglietto
se il 30% sono 45 quanto è il totale?|45 diviso 30 × 100 = 150
ho speso 80 su 200 che percentuale mi resta?|200 − 80 = 120, cioè resta il 60%
ho un debito di 500 euro al 10% annuo, quanto devo dopo un anno?|interessi: il 10% di 500 € = 50 €; in tutto 550 €, se nel frattempo non hai pagato niente
ho 15 anni in più di mio fratello che ne ha 20|20 + 15 = hai 35 anni
mio padre ha il doppio dei miei anni, io ne ho 27|27 × 2 = 54 anni
tra 5 anni avrò 40 anni, quanti ne ho?|40 − 5 = adesso hai 35 anni
un terreno di 50 metri per 30 a 25 euro al mq quanto vale?|50 × 30 = 1.500 mq; × 25 € = 37.500 €
4 gomme da 85 euro più 15 euro di montaggio l'una|85 € + 15 € = 100 € l'una; × 4 = 400 €
la benzina è passata da 1,70 a 1,85, su 50 litri quanto spendo in più?|0,15 € in più × 50 litri = 7,50 €
internet 29,90 al mese con i primi 3 mesi a 19,90, quanto il primo anno?|3 × 19,90 € + 9 × 29,90 € = 328,80 € il primo anno
telefono a 24 rate da 25 euro più 50 di anticipo, quanto costa in tutto?|24 × 25 € + 50 € = 650 €
acconto 30% su 1200 euro, quanto manca?|acconto: il 30% di 1.200 € = 360 €; restano 840 €
ho 8 ore di permesso, ne ho usate 3 e mezza, quante ne restano?|8 − 3,5 = 4,5 ore"""
for riga in CASI.split("\n"):
    domanda, atteso = riga.split("|")
    chk(domanda[:80], note(domanda) == atteso, note(domanda))
TACE = """cena da 96 euro in 5, ma uno paga solo l'acqua, quanto a testa?
cena da 96 euro in 5, due sono bambini e non pagano, quanto a testa?
in 4 compriamo un divano da 1290 euro scontato del 20%
ho 250 ml di panna e la ricetta ne vuole 400 ma dimezzo le dosi, quanta ne manca?
24 merendine, ne mangiamo 3 al giorno ciascuno e siamo in due, quanto durano?
ho fatto 640 km con 42 litri ma 10 li avevo già, quanti km al litro?
mutuo 650 euro al mese per 25 anni più 20000 di anticipo quanto pago in tutto?
parete 5x2,7 con una finestra, una latta copre 10 mq, quante latte?
mio nonno nato nel 1941 è morto a 70 anni, quanti anni avrebbe?
birra 3 per 2 a 1,50 l'una, ne prendo 7, quanto pago?
ogni sigaretta costa 0,30, ne fumo 15 al giorno ma nel weekend 20, quanto al mese?
affitto 750 euro più 80 di spese ogni due mesi, quanto all'anno?
compro 2 biglietti da 45 euro e 2 da 30 con lo sconto del 10%, quanto spendo?
30 giorni di medicina, scatola da 12, 2 al giorno, ne ho già una scatola, quante scatole?
ho 8 ore di permesso, ne ho usate 3 e mezza e ne maturo altre 2, quante ne restano?
un vestito da 120 euro scontato del 30%, uso un buono da 20, quanto pago?
la benzina è passata da 1,70 a 1,85, su 50 litri al mese quanto spendo in più in un anno?
telefono a 24 rate da 25 euro più 50 di anticipo, in contanti costa 600, quanto pago in più?
acconto 30% su 1200 euro più iva, quanto manca?
tra 5 anni avrò il doppio degli anni di mio figlio che ne ha 12, quanti ne ho?
se 3 penne costano 4,50 quante ne compro con 12 euro se la quarta è gratis?
350 grammi di prosciutto a 28 euro al chilo e 200 grammi di formaggio a 15 al chilo
dieci persone mangiano 3 fette l'una di pizze da 8, quante pizze?
ho speso 80 su 200 ieri e oggi altri 50 che percentuale mi resta?
un tappeto 2x3 metri costa 18 euro al mq scontato del 50%
con 50 euro quante confezioni da 3,49 compro se ne ho già 2?
andata e ritorno 35 km al giorno per 20 giorni a 0,20 euro al km
ho mangiato 3 fette di una pizza da 8 e mio fratello 2, che frazione resta?
guadagno 1500 euro al mese, in un anno con la tredicesima?
il 30% degli alunni sono maschi, sono 45, quante sono le femmine?
ho 40 caramelle, ne do 7 a ciascuno dei miei 4 amici, quante ne restano?
la mia auto consuma 5,5 litri per 100 km, quanti km con 40 litri se ne lascio 5 di riserva?
lavoro 38 ore a 11 euro più 4 di straordinario a 14, quanto prendo?
ho 3 figli, 15 euro a testa a settimana, quanto in 4 settimane se uno ne prende 20?
in tre ci dividiamo 75 euro, uno paga il doppio
una bottiglia da 1,5 litri, ne bevo mezzo litro, quanti bicchieri da 200 ml restano?"""
for domanda in TACE.split("\n"):
    chk(f"tace: {domanda[:70]}", not note(domanda), note(domanda))
t0 = time.perf_counter()
for brutto in ("ho 50 euro ", "3 magliette da 12 ", "1, ", "20% di ", "2 x 3 ", "un pacco di ", "con 50 euro quante ", "da 1 a 2 ", "ne ho usate ", "a ", "1"):
    P.fatti(C._liscia((brutto * 600)[:590]))
chk("testi strani: veloce", time.perf_counter() - t0 < .8, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
