"""I conti di tutti i giorni fatti dal programma (conti_comuni.py, 24/12/2026): il risultato e' giusto, e se la frase non e' chiara non si dice niente.
Frasi e numeri inventati, niente rete. Uso: python tests/test_conti_comuni.py"""
import asyncio
import os
import sys
import time
from pathlib import Path

os.environ.update(SECRET_KEY="k", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  MISTRAL_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", BRAVE_API_KEY="", AMMINISTRATORI="", SITE_URL="", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from app import ai_router, conti_comuni as C  # noqa: E402

male = 0


def ver(cosa, bene, *altro):
    global male
    if not bene:
        male += 1
        print("FAIL", cosa, *altro)


SI = {
    # spesa
    "conviene la confezione da 750 g a 4,20 o quella da 1,2 kg a 6,10?": ("5,60 € al kg", "5,08 € al kg", "conviene il secondo"), "400 grammi a 6,40 euro, quanto viene al chilo?": ("16 € al kg",),
    "una bottiglia da 75 cl costa 9 euro, quanto fa al litro?": ("12 € al litro",), "meglio 12 uova a 3,20 o 6 a 1,80?": ("0,27 € al pezzo", "0,30 € al pezzo", "conviene il primo"),
    "conviene 1 kg a 4 euro o 500 g a 2 euro?": ("costano uguale",), "il prosciutto è a 28 euro al kg, quanto pago un etto e mezzo?": ("4,20 €",), "3 kg di mele costano 7,50, quanto costano 5 kg?": ("5 kg costano 12,50 €",),
    "compro 2 kg di pane a 3,50 al kg e 1 kg di mele a 2 euro, quanto spendo?": ("2 kg a 3,50 € al kg = 7 €", "in tutto 9 €"), "5 kg quanto costano se 3 kg costano 7,50?": ("5 kg costano 12,50 €",), "il 3x2 sullo shampoo da 4,50, quanto viene l'uno?": ("3 € l'uno",),
    "la carne macinata 1 kg a 9,90 o 400 g a 4,50, cosa conviene?": ("11,25 € al kg", "conviene il primo"), "quanto costa al litro il latte se 6 litri costano 7,20?": ("1,20 € al litro",),
    # un po' alla volta
    "fumo un pacchetto al giorno a 6 euro, quanto spendo in un anno?": ("180 €", "2.190 €"), "2 caffè al giorno a 1,20 euro, quanto spendo al mese?": ("2,40 € al giorno", "72 €"), "se risparmio 150 euro al mese in quanto tempo arrivo a 5000 euro?": ("34 mesi", "2 anni e 10 mesi"),
    "metto da parte 200 euro al mese per 3 anni, quanto ho alla fine?": ("7.200 €",), "prendo 1400 euro al mese per 40 ore a settimana, quanto è all'ora?": ("8,08 €",), "una camera 4x5 alta 2,70, quanta pittura mi serve?": ("48,6 metri quadrati", "soffitto 20"),
    "a 130 all'ora per 2 ore e mezza quanti km faccio?": ("325 km",), "se per 4 persone servono 500 g di pasta, per 7 quanta ne serve?": ("875 g",), "ho 35 anni, mutuo di 100000 euro a 25 anni al 3%: rata?": ("25 anni: rata di circa 474 €",),
    "x2-5x+6=0": ("x = 2 e x = 3",), "x^2=16": ("x = −4 e x = 4",), "ho uno sconto del 10% e un altro del 5% su 200 euro, come si calcola?": ("171 €", "14,5%"), "scorporo iva 10% da 55 euro": ("50 €", "l'IVA è 5 €"),
    # strada
    "faccio 340 km, la macchina fa 6 litri ogni 100 km e la benzina sta a 1,75: quanto spendo?": ("20,4 litri", "35,70 €"), "la mia auto fa 18 km al litro, per 540 km quanti litri di gasolio servono?": ("30 litri",),
    "320 km a 110 all'ora quanto ci metto?": ("2 ore e 55 minuti",), "ho corso 10 km in 52 minuti, che passo ho tenuto?": ("11,5 km/h", "5 minuti e 12 secondi al km"),
    # percentuali
    "un maglione da 80 euro scontato del 30% e poi un altro 10%, quanto viene?": ("56 €", "50,40 €", "37%, non del 40%"), "lo stipendio è passato da 1450 a 1530, di quanto è aumentato in percentuale?": ("5,52%",),
    "prima costava 2,30 e adesso 2,75, che aumento è in percentuale?": ("19,57%",), "quanto è il 22% di iva su 340 euro?": ("74,80 €", "414,80 €"), "340 euro iva inclusa, quanto è senza iva?": ("278,69 €", "61,31 €"),
    # soldi
    "mutuo di 120000 euro a 25 anni al 3,5%, quanto pago al mese?": ("circa 601 €", "60.200 €"), "prestito di 5000 euro in 24 rate da 230, quanto pago di interessi?": ("5.520 €", "520 € in più", "9,7%"),
    "metto 10000 euro in un conto deposito al 3% per 5 anni, quanto prendo?": ("1.500 €", "1.592,74 €", "26%"), "quanto tfr matura in un anno con 24000 euro lordi?": ("1.777,78 €", "120 €", "1.658 €"),
    # scuola
    "ho preso 6, 7 e 5, che media ho?": ("= 6",), "ho 5, 6 e mezzo e 4, che voto devo prendere per arrivare al 6?": ("5,17", "serve 8,5"), "ho la media del 5,5 con 4 voti, quanto devo prendere per avere 6?": ("serve 8",),
    "qual è la media tra 12, 15 e 21?": ("48 diviso 3 = 16",), "risolvi x^2 - 5x + 6 = 0": ("delta = 25 − 4 · 1 · 6 = 1", "x = 2 e x = 3"), "3x² + 2x - 8 = 0 mi aiuti?": ("= 100 = 10²", "x = −2", "4/3"), "3(x-2) = 2x + 5 quanto fa x": ("x = 11",),
    "x² + x + 1 = 0": ("nessuna soluzione reale",), "x² - 4x + 4 = 0": ("soluzione doppia: x = 2",), "2x^2 - 7 = 0": ("circa x = −1,87 e x = 1,87",), "x + y = 10 e x - y = 4, quanto valgono?": ("x = 7 e y = 3",), "2x + 1 = 2x": ("impossibile",),
    # che giorno e'
    "se cinque giorni fa era giovedì che giorno sarà domani?": ("domani è mercoledì",), "se ieri era lunedì domani che giorno è?": ("domani è mercoledì",), "se oggi è martedì che giorno sarà tra 100 giorni?": ("tra 100 giorni è giovedì",),
    # internet, casa, cucina
    "ho una linea da 200 mega, quanti megabyte al secondo sono?": ("25 megabyte",), "quanto ci metto a scaricare un gioco da 60 GB con la fibra a 100 Mbps?": ("1 ora e 20 minuti",), "ho la fibra 300 mega ma quando scarico vedo 36 mega al secondo, è poco?": ("la linea va come deve",),
    "un rettangolo di 4,5 m per 3,2 m quanti metri quadri sono?": ("14,4 metri quadrati",), "quante piastrelle 30x60 per 14 mq?": ("78", "86"), "un acquario 100x40x50 cm quanti litri tiene?": ("200 litri",),
    "una stufa da 2000 watt accesa 4 ore al giorno quanto consuma al mese?": ("240 kWh",), "forno da 2 kw per un'ora al giorno a 0,30 euro al kwh, quanto spendo in un mese?": ("60 kWh", "18 €"),
    "la ricetta è per 4 e siamo in 7, servono 320 g di riso: quanto ne metto?": ("1,75", "560 g"), "in 3 imbiancano la casa in 8 ore, in 4 quanto ci mettono?": ("6 ore",), "peso 82 kg e sono alto 1,78, qual è il mio bmi?": ("25,9", "sovrappeso", "da 59 a 79 kg"),
    "7 miglia quanti km sono?": ("11,27 km",), "quanti pollici sono 80 cm?": ("31,5 pollici",), "quanti gradi centigradi sono 350 fahrenheit?": ("176,7 °C",),
}
for frase, pezzi in SI.items():
    note = " | ".join(C.fatti(frase))
    ver(frase, all(p in note for p in pezzi), note)
NO = ("ho 3 figli di 5, 7 e 10 anni, che media di altezza hanno?", "il 3 gennaio parto alle 8", "mi serve un mutuo", "500 g di farina e 4 uova: che ci faccio?", "ho 30 anni e peso 70 kg, quanta acqua devo bere?", "chi ha vinto nel 1982?", "il treno fa 300 km all'ora?",
      "ho preso 5 in matematica", "alle 9 ho il medico e alle 11 la spesa", "autovelox a 142 km/h, multa?", "compro casa a 150000 euro, che tasse pago?", "x = simbolo di cosa?", "la x nel cruciverba", "devo prendere 2 pastiglie da 500 mg ogni 8 ore", "quanti anni ha chi è nato nel 1990?",
      "ho 20 giga al mese, bastano?", "se domani piove che faccio?", "peso 5 kg di troppo", "se oggi è festa i negozi sono aperti?", "2 etti di prosciutto e 1 kg di pane", "affitto a 700 euro al mese", "mi restano 12 anni di mutuo a tasso variabile al 4%, 80000 euro: lo estinguo?",
      "5 x 8 = 40 giusto?", "3x2 = 6", "3x2 quanto fa?", "se x = 5 quanto fa 2x + 3?", "lo sconto del 20% su 50 euro e poi l'IVA al 22%",
      "da 18 a 30 anni che percentuale di giovani vota?", "mutuo di 100.000 euro a 20 anni al 3%, dopo 5 anni quanto ho pagato di interessi?", "se oggi è venerdì 8 che giorno è il 30?", "prendo una pastiglia al giorno, quanto dura una scatola da 30 euro?",
      "guadagno 1500 euro al mese, quanto posso spendere di affitto?", "in 2 ore faccio 150 km, in 5 ore quanti ne faccio?", "la batteria dura 5 ore, in 3 giorni quante volte la carico?", "compro 3 bottiglie da 0,75 l a 12 euro, quanto spendo?", "", None, 7)
for frase in NO:
    ver(f"nessun conto: {frase}", not C.fatti(frase), C.fatti(frase))

# ---------------------------------------------------------------- di seguito: quello che manca si prende dalla domanda di prima
n = " ".join(C.fatti("e se lo faccio di 30 anni invece? mi conviene", ["mutuo da 100000 a 20 anni al 3% fisso quanto pago"]))
ver("il mutuo piu' lungo, accanto a quello di prima", "30 anni: rata di circa 422 €" in n and "20 anni: rata di circa 555 €" in n and "51.800" in n and "33.100" in n, n)
ver("la benzina con altri chilometri", "52,50 €" in " ".join(C.fatti("e se fossero 500 km?", ["faccio 340 km, la macchina fa 6 litri ogni 100 km e la benzina sta a 1,75: quanto spendo?"])))
ver("senza niente prima non s'inventa", not C.fatti("e se fossero 500 km?") and not C.fatti("e di 30 anni?", ["ciao"]))

# ---------------------------------------------------------------- quando la domanda e' tutta un conto le schede del manuale non servono
for f in ("se tre giorni fa era martedì che giorno sarà dopodomani", "risolvi x^2 - 5x + 6 = 0", "conviene la confezione da 750 g a 4,20 o quella da 1,2 kg a 6,10?", "ho 5, 6 e mezzo e 4, che voto devo prendere per arrivare al 6?", "7 miglia quanti km sono?"):
    ver(f"tutta un conto: {f}", C.solo_il_conto(f))
for f in ("mutuo di 120000 euro a 25 anni al 3,5%, quanto pago al mese?", "quanto tfr matura in un anno con 24000 euro lordi?", "peso 82 kg e sono alto 1,78, qual è il mio bmi?", "340 euro iva inclusa, quanto è senza iva? e posso scaricarla?", "ho 3 figli, che bonus mi spettano?", "", None):
    ver(f"qui servono: {f}", not C.solo_il_conto(f))

# ---------------------------------------------------------------- uno a cena ha preso solo un antipasto
for f, atteso in (("siamo in 4 a cena, 126 euro in tutto ma Marco ha preso solo un antipasto da 12 euro. quanto paga ognuno?", "Marco paga i suoi 12 €; restano 114 €, che diviso gli altri 3 fanno 38 € a testa"),
                  ("in 5 amici abbiamo speso 87,50 euro ma io ho preso solo una birra da 5 euro, come ci dividiamo?", "tu paghi i tuoi 5 €; restano 82,50 €, che diviso gli altri 4 fanno 20,62 € a testa")):
    ver(f"chi ha preso poco paga il suo: {f[:40]}", C.fatti(f) == [atteso] and C.solo_il_conto(f), C.fatti(f))
for f in ("siamo in 3, conto 60 euro, quanto a testa?", "Marco ha preso solo un caffè da 1 euro, era buono", "siamo in 4 e Marco ha speso solo 12 euro di benzina, 45 il casello e 126 l'albergo, quanto a testa?"):
    ver(f"qui no: {f[:40]}", not any("restano" in r for r in C.fatti(f)), C.fatti(f))

# ---------------------------------------------------------------- quanto chiedere per un lavoro: ore, materiali, IVA, ritenuta
for f, atteso in (("ho lavorato 5 ore a 30 euro l'ora più 120 di materiale, con l'iva al 22 quanto fa in tutto", "329,40 €"), ("4 ore a 28 euro l'una e 90 euro di pezzi, iva 22 esclusa quanto faccio pagare?", "246,44 €"),
                  ("faccio 3 giorni a 180 euro al giorno più 60 di trasferta, quanto chiedo con l'iva?", "732 €"), ("preventivo: due giornate a 220 euro più 340 di materiali più iva 10", "858 €"), ("tre lezioni a 25 euro l'una quanto fa?", "75 €"),
                  ("35 euro l'ora per 6 ore e 40 di benzina quanto chiedo?", "250 €"), ("un lavoro da 1.200 euro più iva 22, quanto fatturo?", "1.464 €"), ("500 euro di compenso occasionale, quanto mi arriva netto con la ritenuta?", "arrivano 400 €"),
                  ("voglio 400 euro netti con ritenuta d'acconto, quanto lordo devo chiedere?", "lordo è 500 €"), ("1000 euro più iva meno ritenuta del 20%, quanto mi bonificano?", "arrivano 1.020 €")):
    ver(f"un lavoro: {f[:60]}", atteso in " ".join(C.fatti(f)), C.fatti(f))
for f in ("lavoro 6 ore al giorno a 8 euro l'ora, quanto prendo al mese?", "affitto una sala a 50 euro l'ora per 3 ore e 20 di pulizie, quanto?", "3 giorni a Roma con 200 euro, quanto posso spendere?", "ho un volo di 3 ore a 80 euro, quanto costa il bagaglio?",
          "un corso di 10 lezioni a 120 euro quanto costa a lezione", "ho 3 turni da 8 ore a 9 euro l'ora, quanto prendo?", "ho avuto una ritenuta di 200 euro, quanto è il lordo?", "ho la partita iva forfettaria e un lavoro da 1000 euro più iva, quanto fatturo?",
          "4 ore a 30 euro l'ora iva compresa quanto è l'imponibile", "quanto costa aprire la partita iva nel 2027?", "lavoro 3 giorni a 8 ore l'uno, quante ore sono?"):
    ver(f"manca qualcosa, non si dice niente: {f[:60]}", not C._lavoro(C._liscia(f)), C._lavoro(C._liscia(f)))
ver("l'IVA già dentro si toglie, non si aggiunge", "655,74 €" in " ".join(C.fatti("ho comprato un divano da 800 euro con iva, quanto era senza iva?")), C.fatti("ho comprato un divano da 800 euro con iva, quanto era senza iva?"))

# ---------------------------------------------------------------- nella risposta intera
davanti = []


async def ai_finta(messages, model, tools=None, **k):
    davanti.append(messages[-1]["content"])
    return {"choices": [{"message": {"role": "assistant", "content": "Conviene il secondo."}}]}

ai_router._chiama_con_riserve = ai_finta
asyncio.run(ai_router.chat_completion([], "conviene il pacco da 750 g a 4,20 o quello da 1,2 kg a 6,10?", username=""))
# Un ordine con l'IVA, lo sconto doppio con la somma che ha fatto lui, gli interessi senza tasse, le uova per piu' persone (24/12/2026).
for frase, deve in (("ordine per il magazzino: 3 scatole di guanti a 8,50 l'una, 2 taniche a 21 euro, 5 rotoli a 3,60 e una scopa da 12,90. i prezzi sono senza iva, fammi il totale con l'iva al 22%", "= 98,40 € senza IVA; IVA al 22% = 21,65 €; totale con l'IVA 120,05 €"),
                    ("un tavolo da 250 euro e 4 sedie a 60 l'una, più iva: totale?", "totale con l'IVA 597,80 €"), ("ho preso 3 magliette a 12 euro e un paio di jeans da 45, quanto ho speso in tutto?", "3 × 12 € + 45 € = 81 €"),
                    ("sconto del 30% più un altro 10% alla cassa su una giacca da 120 euro, è il 40%?", "75,60 €. In tutto lo sconto è del 37%, non del 40%"),
                    ("metto 8000 euro in un conto che rende il 2% l'anno e lascio dentro anche gli interessi. tra 5 anni quanto ho, senza contare le tasse?", "8.832,65 €"),
                    ("la ricetta del dolce è per 6 persone con 3 uova, siamo in 10: quante uova ci vanno?", "3 uova × 1,67 = 5"),
                    ("su una giacca da 90 euro fanno il 20% e poi un ulteriore 15%, quanto la pago?", "61,20 €. In tutto lo sconto è del 32%"),
                    ("ho 3000 euro in un libretto al 2,5% l'anno e non li tocco, tra 8 anni quanto ho?", "655,21 € se restano dentro"),
                    ("metto da parte 200 euro al mese per 5 anni al 2%, quanto avrò?", "messi da parte 12.000 €; col 2% l'anno diventano circa 12.604 €")):
    ver(f"«{frase[:44]}…»", deve in " ".join(C.fatti(frase)), C.fatti(frase))
for frase in ("ho 2 figli di 8 e 11 anni e una casa da 90 metri, quanto pago in tutto?", "2 biglietti a 15 euro e 3 a 9, più 4 euro di prenotazione: totale?", "un corso da 200 euro e uno da 150 con lo sconto del 10%, totale?"):
    ver(f"un numero senza posto, si tace: «{frase[:40]}…»", not C._ordine(C._liscia(frase)), C._ordine(C._liscia(frase)))
for frase in ("ho un affitto di 600 euro al mese che aumenta del 3% l'anno, tra 5 anni quanto pago?", "con l'inflazione al 2% l'anno quanto varranno 10000 euro tra 10 anni?", "guadagno 1500 euro al mese, se metto da parte il 10% quanto ho dopo 2 anni?"):
    ver(f"non e' un risparmio che rende: «{frase[:40]}…»", not C._risparmi(C._liscia(frase)), C._risparmi(C._liscia(frase)))
ver("senza contare le tasse: la scheda sul bollo non serve", C.solo_il_conto("metto 8000 euro in un conto che rende il 2% l'anno e lascio dentro anche gli interessi. tra 5 anni quanto ho, senza contare le tasse?")
    and not C.solo_il_conto("metto 8000 euro in un conto che rende il 2% l'anno per 5 anni, conviene?"))
for frase, deve in (("se ritiro 100 euro al mese oppure lascio tutto dentro per un anno cambia qualcosa? ho 3000 euro e faccio il 2% al mese", ("3.804,73 €", "2.463,52 €")),
                    ("parto da 5000 euro, guadagno il 2% al mese, reinvesto tutto: dopo 1, 2 e 5 anni? e se dal terzo anno mi prendo 100 euro al mese?", ("16.405,15 €", "11.205,72 €"))):
    ver(f"un tanto per cento al mese: «{frase[:40]}…»", all(x in " ".join(C.fatti(frase)) for x in deve), C.fatti(frase))
ver("un prestito al 2% al mese non e' un guadagno", not any("lasciando dentro" in x for x in C.fatti("prestito di 3000 euro al 2% al mese, quanto pago?")))
ver("i numeri giusti sono accanto alla domanda", davanti and "5,08 € al kg" in davanti[0], davanti[:1])
davanti.clear()
asyncio.run(ai_router.chat_completion([], "se tre giorni fa era martedì che giorno sarà dopodomani", username=""))
ver("nel gioco dei giorni le date vere non ci sono", davanti and "dopodomani è domenica" in davanti[0] and "2026" not in davanti[0].split("dopodomani", 1)[1], davanti[:1])

da = time.perf_counter()
for t in ("1 x " * 150, "2x+" * 200 + "=1", "(" * 300 + "x=1", "3 kg a 2 " * 60, "6, " * 200 + "media voti", "x^" * 100 + "=2", "9" * 600, "da 1 a " * 80, "5 km " * 100, "se ieri era " * 50, "quanto 5 ore a 3 euro l'ora " * 20, "quanto + 5 euro di " * 30, "quanto con iva " * 40):
    C.fatti(t)
ver("nessun testo strano lo ferma", time.perf_counter() - da < 2, round(time.perf_counter() - da, 2))
print(f"\n{male} NON VANNO" if male else "\nTUTTO OK")
sys.exit(1 if male else 0)
