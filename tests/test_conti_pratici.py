"""I conti pratici dati all'AI insieme alla domanda (app/conti_pratici.py, 1/1/2027): giusti, e zitti quando non sono sicuri."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import conti_comuni as C, conti_detti, conti_pratici as P

male = []
def chk(nome, c, extra=""):
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:300])
    male.extend([] if c else [nome])

for chiesto, dentro in {
    "dividi 120 euro in 4 ma uno paga doppio": ("24 €", "48 € lui"), "dividi 300 euro tra 3 fratelli, al più piccolo la metà degli altri": ("120 €", "60 € lui"),
    "siamo in 5 e dobbiamo dividere 82 euro, 2 sono bambini e pagano la metà": ("20,50 €", "10,25 €"), "il prezzo scontato del 20% è 64 euro, quanto costava prima?": ("80 €",),
    "3x2 sui detersivi da 4,50, ne prendo 6 quanto spendo?": ("18 €", "27 €"), "se 3 operai fanno un muro in 8 ore, 4 operai quanto ci mettono?": ("6 ore",), "se 2 imbianchini finiscono in 6 giorni, 3 imbianchini?": ("4 giorni",),
    "media ponderata: 28 da 6 cfu e 24 da 12 cfu": ("25,33", "92,89"), "una piscina 8x4 profonda 1,5 metri quanti litri contiene?": ("48.000 litri",), "quante piastrelle 30x30 per una stanza di 4x5 metri?": ("223", "246"),
    "aumento del 10% e poi sconto del 10% su 200 euro, torno a 200?": ("198 €", "non si torna"), "parcheggio 2,50 la prima ora e 1,50 le successive, sto 4 ore": ("7 €",),
    "compro 3 magliette da 20 euro, la terza a metà prezzo, quanto spendo?": ("50 €",), "spesa di 84 euro con il 15% di sconto, pago con 100, quanto resto?": ("71,40 €", "28,60 €"),
    "cena 96 euro in 4, ma il vino da 24 lo hanno bevuto solo in 2": ("30 €", "18 €"), "1000 euro al 3% composto per 5 anni": ("1.159,27 €",), "quanti litri di pittura per una parete 4x3 due mani, 10 mq al litro?": ("2,4 litri",),
    "bolletta 138 euro divisa in 3 in base ai giorni: 30, 20 e 10": ("69 €", "46 €", "23 €"), "scala 1:50, 7 cm quanti metri sono?": ("3,5 metri",), "scala 1:25.000, 4 cm sulla mappa": ("1 km",), "compro a 40 e rivendo a 65, che margine ho?": ("38,46%", "62,5%"),
    "ho 23 caramelle e 4 bambini, quante a testa e quante avanzano?": ("5 a testa", "avanzano 3"), "200 dollari con cambio 1,08 quanti euro sono?": ("185,19 €",), "affitto 650 euro, aumento istat 1,4%": ("659,10 €",),
    "lavoro 36 ore a settimana a 9,50 l'ora, quanto al mese?": ("1.482 €",), "quanto sono 5 piedi e 9 pollici in cm?": ("175,26 cm",),
    "se guadagno 1500 netti e spendo 1230 quanto risparmio in un anno?": ("270 €", "3.240 €"), "quanto devo mettere via al mese per avere 3000 euro tra 18 mesi?": ("166,67 €",), "ho speso 45, 30 e 12,50 quanto ho speso in tutto?": ("87,50 €",),
    "ho 200 euro, spendo 45 e poi 30, quanto mi resta?": ("125 €",), "iva 22% su 350 euro": ("77 €", "427 €"), "prezzo 89,90 con iva 22, quanto è senza?": ("73,69 €", "16,21 €"), "abbonamento 9,99 al mese quanto in un anno?": ("119,88 €",),
    "caffè 1,20 al giorno quanto spendo in un anno?": ("438 €",), "fumo 10 sigarette al giorno, pacchetto da 20 a 6 euro, quanto spendo al mese?": ("3 € al giorno", "90 € al mese"), "pieno 45 litri a 1,78": ("80,10 €",),
    "25 è che percentuale di 80?": ("31,25%",), "perimetro di un rettangolo 5 per 8": ("26",), "area triangolo base 6 altezza 4": ("= 12",), "volume di un cubo di lato 3": ("volume 27",), "quanto è lungo il lato di un quadrato di area 50?": ("7,07",),
    "5 kg di mele a 2,30 al kg": ("11,50 €",), "x al quadrato - 5x + 6 = 0": ("x = 2 e x = 3",),     "bevo 2 caffè al giorno, capsule da 10 a 3,50 euro, quanto al mese?": ("0,70 €", "21 €"), "prendo 3 pastiglie al giorno, scatola da 30, quanto dura?": ("10 giorni",), "spendo 8 euro al giorno di pranzo per 20 giorni al mese, quanto all'anno?": ("160 €", "1.920 €"),
    "cane mangia 300 g al giorno, sacco da 12 kg a 40 euro, quanto spendo al mese?": ("40 giorni", "30 €"), "ho preso 7 in italiano e 5 in matematica, che media ho?": ("= 6",), "200 km in 2 ore e 30 che media?": ("80 km/h",),
    "sconto 20% sul secondo pezzo, compro 2 a 50 euro": ("90 €",), "sconto del 20% e coupon da 10 euro su 80 euro": ("54 €", "56 €"), "da lunedì a venerdì 8 ore al giorno a 12 euro l'ora, quanto a settimana?": ("480 €", "2.080 €"),
"compro una bici da 400 euro in 10 rate da 45, quanto pago in più?": ("450 €: 50 € in più",), "bolletta luce 90 euro ogni 2 mesi quanto all'anno?": ("540 €",), "stipendio 1600 per 14 mensilità quanto all'anno?": ("22.400 €",),
    "ral 28000 quanto è al mese lordo su 13 mensilità?": ("2.153,85 €",), "prosciutto 24,90 al kg, 1 etto e mezzo quanto viene?": ("150 grammi", "3,74 €"), "casa di 85 mq a 2100 euro al mq": ("178.500 €",), "vendo casa a 180000, agenzia 3% più iva": ("5.400 €", "6.588 €"),
    "ho perso 4 chili su 82 che percentuale è?": ("4,88%",), "auto pagata 15000 ora vale 9000 quanto ha perso?": ("il 40%",), "5 amici, 3 pizze da 8 fette, quante fette a testa?": ("24 fette", "4 a testa", "avanzano 4"),
    "se corro 30 minuti a 10 km/h quanti km faccio?": ("sono 5 km",), "affitto 700 in 3, uno ha la stanza piccola e paga 200": ("250 €",), "ho 1000 euro, il 30% in vacanza e il resto lo divido in 2": ("350 €",), "3 biglietti da 12 euro più 1,50 di commissione l'uno": ("40,50 €",),
    "camera 85 euro a notte per 3 notti più tassa 2 euro a persona a notte, siamo in 2": ("267 €",), "ricetta per 4 persone con 3 uova per 6 persone quante uova?": ("4,5",), "parto alle 8:45, 320 km a 100 di media, a che ora arrivo?": ("11:57",),
    "parcheggio dalle 9:20 alle 11:50 a 2 euro l'ora": ("5 €", "6 €"), "mancia 10% su 45 euro in 3": ("16,50 €",), "divido 100 euro, io 40% e lui 60%": ("40 €", "60 €"), "quanto fa 100 meno il 20% più il 20%?": ("= 96",), "15% di 200 più 30": ("= 60",),
    "da 50 litri a 35 litri quanto ho risparmiato in percentuale?": ("30%",), "pago 37,50 euro con una banconota da 50, resto?": ("12,50 €",), "compro casa 200000 euro anticipo 20% quanto mutuo mi serve?": ("160.000 €",), "Ho pagato 3 rate su 12 da 120 euro, quanto manca?": ("1.080 €",), "Devo prendere 20 gocce 3 volte al giorno, il flacone ne ha 600, quanto dura?": ("10 giorni",), "Il mio stipendio è 1450, l'affitto 520 e le bollette 130, quanto mi resta?": ("800 €",),
    "Posso spendere 15 euro al giorno, per quanti giorni mi bastano 200 euro?": ("13 interi",), "Leggo 20 pagine al giorno, il libro ne ha 480": ("24 giorni",), "Ho perso il 20% su 5000 euro, quanto deve salire per tornare pari?": ("25%", "4.000 €"),
    "Siamo 7 a cena, 210 euro, 2 non bevono e pagano 5 euro in meno": ("31,43 €", "26,43 €"), "Un campo da calcio 105x68 quanti ettari è?": ("0,714 ettari",), "Ho corso 5 km in 27:30": ("5:30 al km", "10,9 km/h"), "10 km in 1:05": ("6:30 al km",),
    "cinque chilometri in ventisette minuti": ("5:24 al km",), "levigatore a noleggio 18 euro al giorno, comprarlo 95. da quanti giorni conviene comprare": ("conviene dal giorno 6", "108 €"), "Ada ha tre figli, dà venti euro a testa, quanto spende?": ("60 €",), "la temperatura passa da 12 gradi a meno 3, quanto scende?": ("15 gradi in meno",), "un bus passa 4 volte all'ora, ogni quanti minuti?": ("15 minuti",), "tremila euro in dodici rate": ("250 €",),
    "siamo in sei e il conto è novanta euro quanto a testa": ("15 €",), "ottanta litri a uno e ottanta al litro": ("144 €",),
    "un film di 148 minuti quante ore sono?": ("2 ore e 28 minuti",), "in quanto tempo finisco una mezza maratona a 5:30 al km?": ("1:56:02",), "10 km a 6 minuti al km quanto ci metto?": ("1:00:00",), "quanto dura la batteria da 5000 mAh con 250 mA?": ("20 ore",),
    "velocità di download 50 mega, file da 4 GB quanto ci mette?": ("6,25 megabyte", "10 minuti e 40 secondi"), "quanti gb sono 2500 mb?": ("2,5 GB",), "quante foto da 4 MB stanno in 64 GB?": ("16.000",),
    "quante calorie devo mangiare uomo 30 anni 80 kg 175 cm?": ("1.750", "2.100", "stima"), "calorie al giorno donna 40 anni 60 kg 1,65": ("1.270",), "rateizzo 900 euro in 12 mesi tasso zero": ("75 €",),
    "mio figlio ha 8 anni e io 41, tra quanti anni avrò il doppio della sua età?": ("fra 25 anni",),
}.items():
    note = C.fatti(chiesto)
    chk(chiesto[:70], note and all(d in note[0] for d in dentro), note)

for chiesto in ("devo imbiancare una stanza 4x5 alta 2,70, due mani, la pittura fa 10 mq al litro: quanti litri?", "dividi 120 euro in 4 rate", "compro 3 magliette a 15 euro l'una, la terza a metà prezzo", "dividi 90 euro in 3, a metà mese",
                "compro 6 magliette da 20 euro, la terza a metà prezzo, quanto spendo?", "affitto 650 euro dal 2024, aumento 1,4%", "scala 1:50", "1000 euro al 3% per 5 anni", "affitto 650 euro, la mail per l'aumento",
                "quante calorie donna incinta 30 anni 60 kg 165 cm", "calorie ragazza 15 anni 50 kg 160 cm", "quante calorie ha una pizza da 300 g", "fibra da 1000 mega a 25 euro", "900 euro in 12 mesi", "una maratona di film",
                "auto con la legge 104: iva al 4%, detrazione e bollo", "totale con iva al 22%: 257,54 euro", "ho 200 euro, spendo il 10% e poi 30, quanto mi resta?", "stipendio 1500 al mese quanto in un anno?", "20 kg a 30 metri di altezza",
                "anticipo di 400 euro e 10 rate da 45", "20 euro al kg", "ho perso 2 treni su 3 binari diversi",
                "quanto costava prima il pane?", "3x2 metri di tappeto a 40 euro", "ha 8 anni e io 41"):
    chk(f"zitto: {chiesto[:60]}", P.fatti(C._liscia(chiesto)) == [], P.fatti(C._liscia(chiesto)))
for chiesto in ("sconto 20% sul secondo pezzo, compro 2 a 50 euro", "sconto del 20% e coupon da 10 euro su 80 euro"):
    chk(f"non e' uno sconto solo: {chiesto[:50]}", not any("con lo sconto" in n for n in conti_detti.fatti(chiesto)), conti_detti.fatti(chiesto))
for chiesto in ("dividi 120 euro in 4 ma uno paga doppio", "il 15% di mancia su 64 euro diviso in 2", "dividi 300 euro tra 3 fratelli, al più piccolo la metà degli altri"):
    chk(f"non dice la divisione secca: {chiesto[:50]}", not any("diviso" in n for n in conti_detti.fatti(chiesto)), conti_detti.fatti(chiesto))
t = time.time()
for x in ("dividi 9 in 4 " * 40, "1x1 " * 140, "sconto 5% poi " * 40, "28 da 6 " * 70 + "media cfu", "ha 8 anni io " * 45):
    C.fatti(x[:590])
chk("i testi strani non lo rallentano", time.time() - t < 1, time.time() - t)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
