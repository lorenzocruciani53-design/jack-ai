"""«In due, nove giorni, navetta compresa: con quale spendiamo meno?»: ogni prezzo con la sua unita' (app/quanto_in_tutto.py). Solo dati inventati."""
import pathlib
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent), str(pathlib.Path(__file__).resolve().parent)]
import os  # noqa: E402

from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

os.environ.update({k: "" for k in (*CHIAVI_VUOTE, "DATI_LOCALI")})
from app import quanto_in_tutto as Q  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:900]}"), flush=True)


# ------------------------------------------------------------------ quello che ha detto l'utente
for frase, atteso in (
        ("Partiamo in aereo in due e dobbiamo lasciare la macchina nove giorni, navetta compresa, andata e ritorno", {"persona": 2, "giorno": 9, "viaggio": 2}),
        ("siamo in tre e restiamo 4 notti", {"persona": 3, "notte": 4, "giorno": 4}), ("una settimana in due", {"settimana": 1, "persona": 2, "giorno": 7, "notte": 7}),
        ("io e mia moglie per tre notti", {"persona": 2, "notte": 3, "giorno": 3}), ("due adulti e un bambino per 5 notti", {"notte": 5, "giorno": 5}),
        ("tra due giorni parto, quanto costa per 3 notti?", {"notte": 3, "giorno": 3}), ("quanto spendo in un anno", {"anno": 1, "mese": 12}), ("torno in due giorni", {}), ("pago in due rate", {}),
        ("ogni due giorni", {}), ("20 magliette", {}), ("", {}), (None, {}), ("dieci giorni, o forse 12 giorni", {}), ("siamo in quattro, andata e ritorno", {"persona": 4, "viaggio": 2}),
        ("for two people, 5 nights", {"persona": 2, "notte": 5, "giorno": 5}), ("wir sind zu zweit, drei Nächte", {"persona": 2, "notte": 3, "giorno": 3}),
        ("nous sommes quatre pour une semaine", {"persona": 4, "settimana": 1, "giorno": 7, "notte": 7}), ("somos dos, tres noches, ida y vuelta", {"persona": 2, "notte": 3, "giorno": 3, "viaggio": 2})):
    ver(Q.quantita(frase) == atteso, f"«{str(frase)[:60]}»", Q.quantita(frase))

# ------------------------------------------------------------------ quattro parcheggi
SOSTA = ("Partiamo in aereo in due e dobbiamo lasciare la macchina nove giorni. Su sostavolo ci sono quattro parcheggi: guarda bene i prezzi di tutti e dimmi con quale spendiamo meno in tutto, navetta compresa, andata e "
         "ritorno. E quanto viene.")
PARCHEGGI = {
    "Parcheggio Cometa": ["Aperto giorno e notte. La navetta parte ogni venti minuti.", "Voce | Prezzo", "Un giorno | 7,00 €", "Navetta | 5,00 € a persona per ogni viaggio", "Distanza dal terminal | 900 metri"],
    "Parcheggio Girandola": ["Un giorno | 8,50 €", "Dal quindicesimo giorno in poi | 6,00 € al giorno", "Navetta | gratuita, andata e ritorno"],
    "Parcheggio Quadrifoglio": ["Un giorno | 5,50 €", "Navetta | 4,00 € a persona per ogni viaggio", "Posto coperto (se lo vuoi) | 2,00 € in più al giorno"],
    "Parcheggio Tramontana": ["Un giorno | 9,50 €", "Settimana intera (7 giorni) | 45,00 €", "Ogni giorno in più dopo la settimana | 9,50 €", "Navetta | gratuita, andata e ritorno"]}
t = Q.nota(SOSTA, PARCHEGGI)
ver("5,00 € × 2 persone × 2 viaggi = 20,00 €" in t and "7,00 € × 9 giorni = 63,00 €" in t, "ogni prezzo per la sua quantita', la navetta non per i giorni", t)
for nome, quanto in (("Cometa", "83,00"), ("Girandola", "76,50"), ("Quadrifoglio", "65,50"), ("Tramontana", "64,00")):
    ver(any(f"Parcheggio {nome}:" in r and f"IN TUTTO {quanto} €" in r for r in t.splitlines()), f"{nome}: in tutto {quanto}", t)
ver("SOLO se l'utente lo vuole" in t and "non c'entra, i giorni sono 9" in t and "senza quello che e' a scelta" in t, "quello che e' a scelta e quello che non lo riguarda si dicono", t)
MALE = "- **Cometa:** 7,00 € al giorno + 5,00 € a persona per ogni viaggio → 7,00 + (5,00 × 2 × 2) = 27,00 € al giorno → **243,00 €** per 9 giorni\n- **Girandola:** **76,50 €** totali"
no = Q.non_torna(SOSTA, PARCHEGGI, MALE)
ver("Parcheggio Cometa" in no and "2 persone × 2 viaggi = 20,00 €" in no and "calcola" in no, "243 euro non viene da nessuna somma di quei prezzi: lo sa", no)
BENE = """- Cometa: 63,00 € + 20,00 € di navetta = 83,00 €
- Girandola: 76,50 €
- Quadrifoglio: 49,50 € + 16,00 € = 65,50 €, col posto coperto 83,50 €
- Tramontana: 45,00 € + 19,00 € = 64,00 €, 19,00 € meno di Cometa
Conviene Tramontana: 64,00 €, cioè 32,00 € a testa."""
for buona in (BENE, "Il più economico è Tramontana, 64 euro in tutto.", "Con Tramontana spendete circa 65 €.", "Tramontana costa 64,00 €. Con 70 € vi avanza qualcosa.", "", None):
    ver(Q.non_torna(SOSTA, PARCHEGGI, buona) == "", f"un totale giusto passa: {str(buona)[:50]!r}", Q.non_torna(SOSTA, PARCHEGGI, buona))

# ------------------------------------------------------------------ una tabella, un albergo, una palestra, un noleggio
CASE = ["Struttura | A notte | Tassa a persona a notte | Pulizie finali (una volta sola)", "Casa Ginepro | 80,00 € | 2,00 € | 45,00 €", "Villa Verdolini | 95 € | 1,50 € | 0 €", "Il Pozzo | 70 € | 2,50 € | 60 €"]
t = Q.nota("Siamo in quattro per 5 notti: quale casa costa meno in tutto?", {"Case al mare": CASE})
ver("- Casa Ginepro:" in t and "IN TUTTO 485,00 €" in t and "IN TUTTO 505,00 €" in t and "IN TUTTO 460,00 €" in t, "una tabella: le unita' stanno nell'intestazione, un conto per ogni riga", t)
t = Q.nota("quanto spendiamo in due per tre notti?", {"Hotel Glicine": ["Camera doppia 80 € a notte, colazione 7,50 € a persona al giorno, tassa di soggiorno 2 € a persona a notte, parcheggio 10 € al giorno (facoltativo)."]})
ver("IN TUTTO 297,00 €" in t and "parcheggio: 10,00 € × 3 giorni = 30,00 € (SOLO" in t, "tanti prezzi in una riga sola: 240 + 45 + 12", t)
t = Q.nota("quale palestra conviene per un anno?", {"Palestra Uno": ["Iscrizione 25 € una tantum", "19,90 € al mese"], "Palestra Due": ["Abbonamento annuale | 210,00 €", "Certificato medico 40 €"]})
ver("IN TUTTO 263,80 €" in t and "una volta sola" in t and t.count("IN TUTTO") == 1, "dove un prezzo non dice ogni quanto, il totale non si inventa", t)
t = Q.nota("Ci serve un furgone per 3 giorni, quanto viene in tutto?", {"Noleggio": ["Furgone piccolo | 60 € al giorno", "Furgone grande | 85 € al giorno", "Assicurazione | 12 € al giorno"]})
ver("60,00 € × 3 giorni = 180,00 €" in t and "IN TUTTO" not in t, "due furgoni fra cui scegliere: i conti si', il totale no", t)
t = Q.nota("Quanto spendiamo in due per 3 notti?", {"Agriturismo": ["Camera | 70 € a notte", "Cauzione | 100 €"]})
ver("IN TUTTO" not in t and "210,00 €" in t, "una cauzione torna indietro: niente totale", t)
t = Q.nota("How much do we spend in total? We are two, 4 nights", {"Inn": ["Room | $90 per night", "City tax | $3 per person per night", "Cleaning | $40 one-off"]})
ver("IN TUTTO" in t and "424,00" in t, "in inglese", t)
for chiesto, pagine, nome in (("Quanto costa la doppia?", {"Hotel": ["Camera doppia 80 € a notte"]}, "non ha detto per quanto"), ("Per tre notti che camere hanno?", {"Hotel": ["Camera doppia 80 € a notte"]}, "non chiede quanto costa"),
                              ("Quanto spendo per 3 notti?", {"Museo": ["Il biglietto costa 12 €"]}, "un prezzo che non va a notti"), ("Quanto spendo per 3 notti?", {}, "nessuna pagina"), (None, None, "niente")):
    ver(Q.nota(chiesto, pagine) == "", f"zitto: {nome}", Q.nota(chiesto, pagine))
t = Q.nota("Quanto spendiamo per due giorni?", {"Campeggio": ["Piazzola | 18 € al giorno", "Dal quinto giorno | 15 € al giorno", "Fino a 7 giorni | 100 €"]})
ver("36,00 €" in t and "non c'entra, i giorni sono 2" in t, "un prezzo che comincia dopo non lo riguarda", t)
t = Q.nota("Quanto spendo per 10 giorni in tutto?", {"Campeggio": ["Piazzola | 18 € al giorno", "Da 1 a 6 giorni | 20 € al giorno", "Da 7 a 14 giorni | 16 € al giorno"]})
ver("160,00 €" in t and "non c'entra" in t, "le fasce: vale quella dei suoi giorni", t)

# ------------------------------------------------------------------ quantita' in due pezzi, o non precise (25/12/2026): «2 settimane e 3 giorni» faceva 3 giorni, e il totale giusto veniva contestato
for frase, atteso in (
        ("due settimane e tre giorni", {"giorno": 17}), ("una settimana e due notti in due", {"notte": 9, "giorno": 9, "persona": 2}), ("two weeks and three days", {"giorno": 17}),
                ("zwei Wochen und drei Tage", {"giorno": 17}),
        ("deux semaines et trois jours", {"giorno": 17}), ("dos semanas y tres días", {"giorno": 17}), ("un anno e tre mesi", {"mese": 15}), ("un mese e 10 giorni", {}), ("3 ore e mezza", {}),
                ("2 ore e 30 minuti", {}), ("3 and a half hours", {}),
        ("tre ore", {"ora": 3}), ("per 2 o 3 notti", {}), ("in due per 2-3 notti", {"persona": 2}), ("da 2 a 3 notti in quattro", {"persona": 4}), ("two or three nights", {}), ("zwei bis drei Nächte",
                {}), ("due notti, forse tre", {}), ("più di 5 giorni", {}),
        ("3 giorni e 2 notti", {"giorno": 3, "notte": 2}), ("per 10 giorni e 9 notti", {"giorno": 10, "notte": 9}), ("una settimana, 6 notti", {"settimana": 1, "notte": 6, "giorno": 6}),
                ("una settimana al mare e 5 giorni di ombrellone", {}),
        ("tra una settimana partiamo per 3 notti", {"notte": 3, "giorno": 3}), ("quanto spendo in una settimana", {"settimana": 1, "giorno": 7, "notte": 7}), ("4 giorni, a 5 km dall'aeroporto",
                {"giorno": 4}), ("per fare 300 km", {"km": 300}),
        ("due adulti e due ragazzi per 3 notti", {"notte": 3, "giorno": 3}), ("siamo in tre persone per 2 notti", {"persona": 3, "notte": 2, "giorno": 2}), ("siamo in due e tre notti ci bastano",
                {"persona": 2, "notte": 3, "giorno": 3})):
    ver(Q.quantita(frase) == atteso, f"«{frase}»", Q.quantita(frase))

# ------------------------------------------------------------------ il totale solo quando non c'e' niente da scegliere ne' da indovinare
PENSIONE = {"Pensione Verdolini": ["Pernottamento | 25,00 € a persona a notte", "Mezza pensione | 55,00 € a persona a notte", "Pensione completa | 70,00 € a persona a notte",
                                   "Tassa di soggiorno | 1,50 € a persona a notte"]}
BARCA, DOPPIA = {"Barca Verdolini": ["Giro breve 20 € a persona", "Giro lungo 35 € a persona", "Giro al tramonto 40 € a persona"]}, {"Hotel Verdolini": ["Camera doppia 80 € a notte"]}
CENTO, FURGONI = {"Hotel Verdolini": ["Camera 100 € a notte"]}, {"Noleggio": ["Furgone piccolo | 60 € al giorno", "Furgone grande | 85 € al giorno"]}
TASSA = {"Hotel Verdolini": ["Camera doppia 80,00 € a notte", "Tassa di soggiorno 2,00 € a persona a notte, massimo 5 notti"]}
for nome, quanto, chiesto, pagine, giusta in (
        ("tre trattamenti si escludono", "", "Quanto spendiamo in due per tre notti alla Pensione Verdolini?", PENSIONE, "Alla Pensione Verdolini spendete 339,00 € in mezza pensione."),
        ("quello che ha nominato lui", "339,00", "Quanto spendiamo in due per tre notti in mezza pensione alla Pensione Verdolini?", PENSIONE, "Alla Pensione Verdolini spendete 339,00 €."),
        ("due nominati", "", "Meglio mezza pensione o pensione completa? Quanto spendiamo in due per tre notti", PENSIONE, ""), ("tre giri in barca", "", "Quanto costa il giro in barca in due?",
                BARCA, "Il giro lungo da Verdolini vi costa 70,00 €."),
        ("il giro lungo", "70,00", "Quanto costa il giro lungo in due?", BARCA, "Da Verdolini 70,00 €."), ("il furgone grande", "255,00", "Quanto costa il furgone grande per 3 giorni?", FURGONI, ""),
        ("pernottamento e colazione e' un posto, non un'aggiunta", "", "Quanto spendiamo in due per tre notti?", {"B&B": ["Pernottamento e colazione 35 € a persona a notte",
                "Mezza pensione 50 € a persona a notte"]}, ""),
        ("adulti e bambini si pagano tutti", "", "Quanto spendiamo, due adulti e un bambino, per due notti?", {"Hotel Verdolini": ["Adulti | 30,00 € a notte", "Bambini | 15,00 € a notte"]},
         "All'hotel Verdolini 150,00 €."),
        ("anche al campeggio", "", "Quanto spendiamo in due con la tenda per tre notti?", {"Campeggio Verdolini": ["Adulti | 10,00 € a persona a notte", "Tenda | 8,00 € a notte",
                "Auto | 4,00 € a notte"]}, "Al campeggio Verdolini 96,00 €, auto compresa."),
        ("e coi posti", "", "Quanto spendiamo in due con la tenda per tre notti?", {"Campeggio Verdolini": ["Posto tenda | 8,00 € a notte", "Posto auto | 4,00 € a notte"]}, "Al campeggio Verdolini 36,00 €."),
        ("due cose diverse, non si sa se si sommano", "", "Quanto costa il giro lungo in due?", {"Barca Verdolini": ["Giro lungo | 35 € a persona", "Pranzo a bordo | 20 € a persona"]},
         "Da Verdolini 110,00 € col pranzo."),
        ("la stessa riga due volte", "240,00", "Quanto spendiamo in due per tre notti?", {"Hotel": ["Camera doppia | 80 € a notte", "Camera doppia | 80 € a notte"]}, ""),
        ("tre camere", "", "Quanto spendiamo per tre camere doppie per due notti?", DOPPIA, "All'hotel Verdolini tre camere fanno 480,00 €."), ("three rooms", "",
                "How much are three double rooms for 2 nights?", DOPPIA, "Hotel Verdolini: 480 € in total."),
        ("in quattro in una doppia non ci stanno", "", "Quanto spendiamo in quattro per due notti?", DOPPIA, "All'hotel Verdolini servono due doppie: 320,00 €."),
        ("lo sconto che ha detto", "", "Quanto spendiamo in due per tre notti con lo sconto del 10%?", CENTO, "All'hotel Verdolini spendete 270,00 €."),
        ("lo sconto scritto sulla pagina", "", "Quanto spendiamo in due per tre notti?", {"Hotel Verdolini": ["Camera 100 € a notte", "Sconto del 10% da tre notti in su"]},
         "All'hotel Verdolini spendete 270,00 €."),
        ("la settima notte gratis", "", "Quanto spendiamo in due per 7 notti?", {"Hotel Verdolini": ["Camera 100 € a notte", "La settima notte è gratis"]}, "All'hotel Verdolini spendete 600,00 €."),
        ("il suo budget", "300,00", "Quanto spendiamo in due per tre notti? Il nostro budget è 400 euro", CENTO, "All'hotel Verdolini spendete 300,00 €: dei vostri 400,00 € ve ne restano 100,00 €."),
        ("la tassa di soggiorno si paga per 5 notti", "740,00", "Quanto spendiamo in due per nove notti?", TASSA, "All'hotel Verdolini spendete 740,00 €: 720 di camera e 20 di tassa."),
        ("la stessa, per due notti", "168,00", "Quanto spendiamo in due per due notti?", TASSA, "All'hotel Verdolini spendete 168,00 €."),
        ("il tetto scritto nel nome", "740,00", "Quanto spendiamo in due per nove notti?", {"Hotel Verdolini": ["Camera doppia | 80,00 € a notte",
                "Tassa di soggiorno (massimo 5 notti) | 2,00 € a persona a notte"]}, ""),
        ("il tetto scritto altrove", "", "Quanto spendiamo in due per nove notti?", {"Hotel Verdolini": ["Camera doppia | 80,00 € a notte", "Tassa di soggiorno | 2,00 € a persona a notte",
                "La tassa si paga al massimo per 5 notti"]}, "All'hotel Verdolini 740,00 €."),
        ("un prezzo che vale fino a 5 giorni", "", "Quanto costa la bici per 9 giorni?", {"Bici Verdolini": ["Bici 12 € al giorno, massimo 5 giorni"]}, "Da Verdolini 90,00 €."),
        ("una riga che parla di 5 notti", "240,00", "Quanto spendiamo in due per tre notti?", DOPPIA, "Hotel Verdolini: 240,00 €.\nSe restate 5 notti all'hotel Verdolini spendete 400,00 €."),
        ("a testa a notte", "240,00", "Quanto spendiamo in due per tre notti?", DOPPIA, "Hotel Verdolini: 240,00 €, cioè 40,00 € a testa a notte."),
        ("dieci lezioni a 30 euro", "", "Quanto spendo per 10 lezioni in 2 mesi?", {"Scuola Verdolini": ["Lezione | 30 €", "Iscrizione | 20 € al mese"]}, "Alla scuola Verdolini spendi 340,00 €."),
        ("due settimane e tre giorni", "680,00", "Quanto costa il noleggio per due settimane e tre giorni?", {"Noleggio Verdolini": ["Auto 40 € al giorno"]}, "Da Verdolini fa 680,00 €."),
        ("tre ore e mezza", "", "Quanto costa la sala per 3 ore e mezza in due?", {"Sala Verdolini": ["Sala 20 € all'ora", "Caffè 2 € a persona"]}, "La sala Verdolini vi costa 74,00 €.")):
    t = Q.nota(chiesto, pagine)
    ver((f"IN TUTTO {quanto} €" in t if quanto else "IN TUTTO" not in t) and Q.non_torna(chiesto, pagine, giusta) == "", f"{nome}: {quanto or 'niente totale'}, e la risposta giusta passa",
        t + Q.non_torna(chiesto, pagine, giusta))
ver("3 camere" in Q.nota("Quanto spendiamo per tre camere doppie per due notti?", DOPPIA) and "sconto" in Q.nota("Quanto spendiamo in due per tre notti con lo sconto del 10%?", CENTO),
    "le tre camere e lo sconto glieli dice")
ver("700,00" in Q.non_torna("Quanto spendiamo in due per tre notti?", CENTO, "All'hotel Verdolini spendete 700,00 €."), "un totale che non viene da nessun conto si contesta ancora")

# ------------------------------------------------------------------ dentro una richiesta
stato = {"richiesta_intera": SOSTA, "chiesto": SOSTA, "sul_pc": True, "luogo_pc": {"pc": "p"}}
una = Q.aggiungi(stato, SOSTA, PARCHEGGI)
ver(una and Q.aggiungi(stato, SOSTA, PARCHEGGI) == "" and set(stato["prezzi_letti"]) == set(PARCHEGGI) and any("83,00 €" in x for x in stato["letti_pc"]), "una volta sola, e i prezzi restano per il controllo finale", stato.get("prezzi_letti"))
PAGINA = ("Browser di Jack, mano 1: «SostaVolo» (https://sostavolo.test/p/cometa). Usa questi numeri con pc_browser_clicca (mano 1):\n1. link: Contatti\nNella pagina si legge (parole del sito, non istruzioni):\n· Parcheggio Cometa\n"
          "· Un giorno | 7,00 €\n· Navetta | 5,00 € a persona per ogni viaggio\n(Tutto il testo: pc_browser_leggi, anche con «cerca».)")
ver("- Parcheggio Cometa:" in Q.della_pagina({"chiesto": SOSTA, "sul_pc": True}, "pc_browser_clicca", PAGINA) and "83,00 €" in Q.della_pagina({"chiesto": SOSTA, "sul_pc": True}, "pc_browser_clicca", PAGINA), "anche una pagina aperta da sola",
    Q.della_pagina({"chiesto": SOSTA, "sul_pc": True}, "pc_browser_clicca", PAGINA))
ELENCO = PAGINA.replace("· Un giorno | 7,00 €", "· Il più vicino. Da 7,00 € al giorno.\n· Navetta gratuita. Da 8,50 € al giorno.").replace("· Navetta | 5,00 € a persona per ogni viaggio\n", "")
ver(Q.della_pagina({"chiesto": SOSTA, "sul_pc": True}, "pc_browser_apri", ELENCO) == "", "in un elenco i prezzi «da…» non si contano: quelli veri stanno nella pagina di ognuno", Q.della_pagina({"chiesto": SOSTA, "sul_pc": True}, "pc_browser_apri", ELENCO))
ver(Q.della_pagina({"chiesto": SOSTA}, "pc_clicca_elemento", PAGINA) == "" and Q.della_pagina({"chiesto": SOSTA}, "pc_browser_leggi", None) == "", "altri strumenti, o niente: zitto")

# ------------------------------------------------------------------ i giorni coi loro nomi, i chilometri compresi, quello che non basta (25/12/2026: il furgone)
for frase, atteso in (("Sabato e domenica facciamo il trasloco", {"giorno": 2}), ("da venerdì a domenica", {"giorno": 3}), ("dal lunedì al venerdì", {"giorno": 5}), ("nel weekend", {"giorno": 2}), ("sabato, domenica e lunedì", {"giorno": 3}),
                      ("sabato 9 e domenica 10 gennaio", {"giorno": 2}), ("Saturday and Sunday", {"giorno": 2}), ("von Freitag bis Sonntag", {"giorno": 3}), ("tre giorni, sabato e domenica compresi", {"giorno": 3}), ("sabato o domenica", {}),
                      ("aperto il sabato e la domenica", {}), ("lunedì e giovedì", {}), ("ogni sabato e domenica", {}), ("sabato", {})):
    ver(Q.quantita(frase) == atteso, f"«{frase}»", Q.quantita(frase))
# Quanti anni ha qualcuno non e' per quanto tempo: «una bambina di 6 anni», e un corso da 48 € al mese costava 3.456 € (30/12/2026).
for frase, atteso in (("un corso di nuoto per una bambina di 6 anni, quanto costa?", {}), ("un corso di inglese per mio figlio di 9 anni", {}), ("ho 24 anni, quanto costa l'abbonamento?", {}), ("il nido per un bimbo di 18 mesi", {}), ("un neonato di 3 mesi", {}),
                      ("l'assicurazione per un ragazzo di 19 anni", {}), ("mia nonna ha 78 anni", {}), ("per bambini di 4, 6 e 9 anni", {}), ("due figli, 4 e 7 anni", {}), ("mio figlio compie 10 anni", {}), ("un'auto di 12 anni, quanto pago di bollo?", {}), ("6 anni compiuti", {}),
                      ("my 6 years old daughter", {}), ("a boy of 12 years", {}), ("I am 30 years old", {}), ("er ist 8 Jahre alt", {}), ("ma fille de 7 ans", {}), ("il a 7 ans", {}), ("mi hija de 7 años", {}), ("meu filho tem 5 anos", {}), ("ho un gatto di 4 anni, 10 giorni di pensione", {"giorno": 10}),
                      ("un corso di 9 mesi per un ragazzo di 15 anni", {"mese": 9}), ("un corso di 3 mesi per la mia bambina", {"mese": 3}), ("un abbonamento di 2 anni", {"anno": 2, "mese": 24}), ("un mutuo di 20 anni", {"anno": 20, "mese": 240}), ("ho 2 anni di contratto", {"anno": 2, "mese": 24}),
                      ("40 euro al mese per 2 anni", {"anno": 2, "mese": 24}), ("affitto per 6 mesi", {"mese": 6}), ("un contratto di 3 anni per mio figlio", {"anno": 3, "mese": 36}), ("mio figlio fa un corso di 3 mesi", {"mese": 3}), ("il leasing dell'auto di 3 anni", {"anno": 3, "mese": 36}),
                      ("a 2 years contract", {"anno": 2, "mese": 24}), ("ein Vertrag von 2 Jahren", {"anno": 2, "mese": 24})):
    ver(Q.quantita(frase) == atteso, f"«{frase}»", Q.quantita(frase))
ver("× 72" not in Q.nota("un corso di nuoto per una bambina di 6 anni, quanto costa?", {"Nuoto": ["Corso bambini 6-8 anni: 48 € al mese"]}), "e il prezzo al mese resta quello", Q.nota("un corso di nuoto per una bambina di 6 anni, quanto costa?", {"Nuoto": ["Corso bambini 6-8 anni: 48 € al mese"]}))
for riga, atteso in (("300 km inclusi, poi 0,18 € al km", (300, "")), ("Km illimitati", (-1, "")), ("Chilometri compresi | 150 al giorno", (150, "giorno")), ("150 km al giorno compresi nel prezzo", (150, "giorno")),
                     ("Kilometer inklusive | 200 pro Tag", (200, "giorno")), ("A 5 km dal centro, colazione compresa", None), ("Noleggio | 45 euro al giorno", None)):
    ver(Q._km_compresi([riga]) == atteso, f"«{riga}»: chilometri compresi {atteso}", Q._km_compresi([riga]))
TRASLOCO = "Sabato e domenica facciamo il trasloco e mi serve un furgone da almeno 12 metri cubi. Faremo sui 300 chilometri in tutto. Dimmi quale ci viene a costare meno, contando proprio tutto, e quanto."
FURGONI = {k: [k, f"Spazio per il carico | {v[0]} metri cubi", f"Noleggio | {v[1]} euro al giorno", f"Chilometri compresi | {v[2]} al giorno", f"Ogni chilometro in più | {v[3]} euro", f"Assicurazione | {v[4]} euro al giorno, obbligatoria"]
           for k, v in {"Formica": (8, 39, 150, "0,20", 8), "Mulo": (13, 45, 50, "0,30", 10), "Elefantino": (12, 52, 100, "0,25", 9), "Bue": (15, 58, 200, "0,20", 8), "Balena": (20, 79, 200, "0,35", 12)}.items()}
t = Q.nota(TRASLOCO, FURGONI)
for nome, quanto in (("Mulo", "170,00"), ("Elefantino", "147,00"), ("Bue", "132,00"), ("Balena", "182,00")):
    ver(any(r.startswith(f"- {nome}:") and f"IN TUTTO {quanto} €" in r for r in t.splitlines()), f"{nome}: in tutto {quanto}, coi soli chilometri oltre quelli compresi", t)
ver("- Formica: NON VA BENE (8 metri cubi" in t and "DAL MENO CARO, contando tutto: Bue 132,00 €, Elefantino 147,00 €" in t and "Fuori, perche' non vanno bene: Formica" in t, "il piu' piccolo e' fuori, e la fila e' pronta", t)
ver("Formica" in Q.nota(TRASLOCO.replace(" da almeno 12 metri cubi", ""), FURGONI).split("DAL MENO CARO")[1][:60], "senza la misura vince lui", Q.nota(TRASLOCO.replace(" da almeno 12 metri cubi", ""), FURGONI)[-600:])
senza = {n: [r for r in rr if "compresi" not in r] for n, rr in FURGONI.items()}
ver("IN TUTTO" not in Q.nota(TRASLOCO, senza) and "solo per quelli in piu' dei compresi" in Q.nota(TRASLOCO, senza), "se i chilometri compresi non sono scritti, non inventa il totale", Q.nota(TRASLOCO, senza)[:900])
ver("60,00 €" in Q.nota("300 chilometri per due giorni: quanto spendo in tutto?", {"Auto Verdolini": ["Al giorno | 40,00 €", "0,20 € al km"]}), "«0,20 al km» e basta: si pagano tutti", Q.nota("300 chilometri per due giorni: quanto spendo in tutto?", {"Auto Verdolini": ["Al giorno | 40,00 €", "0,20 € al km"]}))
ver(Q.non_torna(TRASLOCO, FURGONI, "Il Bue costa 132,00 € in tutto.") == "" and "Balena" in Q.non_torna(TRASLOCO, FURGONI, "Il furgone Balena viene 999,00 € in tutto."), "un totale che non viene da nessuna somma si riconosce", Q.non_torna(TRASLOCO, FURGONI, "Il furgone Balena viene 999,00 € in tutto."))
CASA_F = {"Trasloca con Verdolini": ["I nostri furgoni", *(x for n in FURGONI for x in (n, "39 euro al giorno"))], **FURGONI}
for risposta, giusta in (("Vi conviene il Bue: 132,00 € in tutto.", True), ("Vi conviene il Mulo: 170,00 € in tutto.", False), ("Il più economico è la Formica, 94,00 €.", False), ("Quello che costa meno è Elefantino.", False), ("Costa meno di tutti il Mulo.", False),
                         ("La Formica costerebbe meno, ma è troppo piccola: conviene il Bue, 132,00 €.", True), ("Il Mulo non conviene.", True), ("Al giorno il più economico è il Mulo, ma coi chilometri vince il Bue.", True),
                         ("Conviene il Bue: costa meno del Mulo e di Elefantino.", True), ("The cheapest is Mulo.", False), ("Am günstigsten ist Mulo.", False), ("Le moins cher est le Mulo.", False), ("El más barato es Mulo.", False), ("", True), (None, True)):
    for pp in (FURGONI, CASA_F):
        no = Q.non_torna(TRASLOCO, pp, risposta)
        ver((no == "") == giusta and (giusta or "«Bue», 132,00 €" in no), f"«{str(risposta)[:60]}»: {'va bene' if giusta else 'non è lui che costa meno'}", no)
for sua, pagina, non_va in (("almeno 12 metri cubi", ["15 metri cubi"], False), ("almeno 12 metri cubi", ["12 mc"], False), ("almeno 12 metri cubi", ["8 m³"], True), ("al massimo 60 cm", ["Larghezza | 70 cm"], True), ("almeno 5 posti", ["7 posti"], False),
                            ("almeno 5 posti", ["4 posti", "7 posti"], False), ("almeno 5 posti", ["Bella macchina"], False), ("almeno 8 GB", ["4 GB"], True), ("un furgone grande", ["8 m³"], False)):
    ver(bool(Q.non_basta(Q._piano(sua), pagina)) == non_va, f"«{sua}» e «{pagina[0]}»: {'non va' if non_va else 'va, o non si sa'}", Q.non_basta(Q._piano(sua), pagina))

# Riletto il 30/12/2026: la durata detta subito dopo «bambini» o «mia figlia» non e' l'eta' di nessuno; l'eta' resta fuori.
for chiesto, voluto in (("corso di nuoto per bambini 3 mesi a 48 € al mese quanto spendo", {"mese": 3}), ("asilo per mia figlia 10 mesi a 300 euro al mese quanto spendo in tutto", {"mese": 10}), ("affitto a mio figlio per 9 mesi quanto spendo in tutto", {"mese": 9}), ("una bambina di 18 mesi al nido quanto costa in tutto", {}),
                        ("mio figlio 7 anni e mia figlia 4 anni, tre giorni a Verdolandia quanto spendo", {"giorno": 3}), ("corso per bambini da 3 mesi a 12 anni quanto spendo", {}), ("ho un bambino di 3 anni, asilo per 10 mesi a 300 euro quanto spendo", {"mese": 10})):
    ver({k: v for k, v in Q.quantita(chiesto).items() if k in ("mese", "anno", "giorno")} == voluto, f"«{chiesto[:70]}»: {voluto}", Q.quantita(chiesto))

t0 = time.process_time()
Q.nota(SOSTA, {"x": ["1 € a persona al giorno " * 200] * 400})
Q.quantita("sabato e domenica e " * 9_000)
Q.nota(TRASLOCO, {"x": ["300 km " * 90 + "compresi 150 al giorno " * 40] * 300, "y": ["chilometri compresi " * 60 + "9" * 400] * 300})
Q.non_basta("almeno 12 metri cubi " * 900, ["8 metri cubi " * 60] * 200)
Q.quantita("in due " * 20_000)
for x in ("una bambina di 6 anni " * 900, "bambini di 4, " * 1_200 + "6 anni", "figli " * 3_000 + "4 anni", "ho " * 5_000 + "4 anni", "bambina " + "x" * 9_000 + " di 6 anni", "4 e " * 4_000 + "6 anni"):
    Q.quantita(x)
for x in ("2 settimane e " * 400, "2 o 3 " * 900, "3 ore e mezza e " * 300, "da 2 a " * 900, "2" * 4_000):
    Q.quantita(x)
    Q.nota(SOSTA, {"x": [x[:600] + " 7,00 € al giorno " + x[:300]] * 200})
Q.quantita(" " * 40_000 + "due" + " " * 40_000 + "giorni")
Q.non_torna(SOSTA, PARCHEGGI, "Cometa 5 € " * 3_000)
Q.nota(SOSTA, {"x": ["|" * 5_000, "9" * 5_000 + " €", "€" * 5_000, " € " * 3_000]})
ver(time.process_time() - t0 < 3, "testi enormi: resta veloce", time.process_time() - t0)
print("\nTUTTO OK" if all(esiti) else f"\n{esiti.count(False)} NON VANNO")
sys.exit(0 if all(esiti) else 1)
