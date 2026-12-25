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

t0 = time.process_time()
Q.nota(SOSTA, {"x": ["1 € a persona al giorno " * 200] * 400})
Q.quantita("in due " * 20_000)
Q.quantita(" " * 40_000 + "due" + " " * 40_000 + "giorni")
Q.non_torna(SOSTA, PARCHEGGI, "Cometa 5 € " * 3_000)
Q.nota(SOSTA, {"x": ["|" * 5_000, "9" * 5_000 + " €", "€" * 5_000, " € " * 3_000]})
ver(time.process_time() - t0 < 3, "testi enormi: resta veloce", time.process_time() - t0)
print("\nTUTTO OK" if all(esiti) else f"\n{esiti.count(False)} NON VANNO")
sys.exit(0 if all(esiti) else 1)
