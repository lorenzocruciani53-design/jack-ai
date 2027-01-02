"""La fattura piu' alta del preventivo: voce per voce, con la stessa IVA, la confronta un programma (2/1/2027)."""
import time

from casa_finta import DOC, RIGA, F, fine, jack, pulita, ver  # noqa: F401

from app import documenti_nominati, totali_insieme
from app import preventivo_e_conto as V

PREV = """OFFICINA DEL MOLINO - Fontanella
Preventivo del 10 dicembre 2026
Macchina: Fiorella 1.2, targa GX 418 RT
Tagliando completo: 120,00 euro
Cinghia dei servizi: 48,00 euro
Manodopera, 4 ore a 35,00 euro: 140,00 euro
Totale: 308,00 euro
IVA 22%: 67,76 euro
Totale con l'IVA: 375,76 euro
Il tagliando comprende olio, filtri e smaltimento dell'olio usato.
Se serve altro, anche ore di lavoro in più, prima chiediamo al cliente."""
FATT = """OFFICINA DEL MOLINO - Fontanella
Fattura n. 412 del 17 dicembre 2026
Tagliando completo: 146,40 euro
Cinghia dei servizi: 58,56 euro
Manodopera, 5,5 ore a 42,70 euro: 234,85 euro
Batteria: 97,60 euro
Tergicristalli, la coppia: 24,40 euro
Smaltimento olio usato: 12,20 euro
Totale da pagare: 574,01 euro
Tutti i prezzi sono con l'IVA al 22% già compresa."""
MSG = "10.12 Officina: La batteria è a terra, se vuole gliela cambio. Sono 80 euro più IVA, e mezz'ora di lavoro in più.\n10.20 Io: Sì, va bene, la cambi.\n11.47 Officina: Ho visto che i tergicristalli sono consumati. Ne metto due nuovi?\n11.55 Io: No grazie."
CHIEDE = "Mi è arrivato un conto più alto del preventivo! Me li confronti? Voglio sapere che cosa mi ha messo in più"
stato = {}
n = V.nota(stato, CHIEDE, {"Documenti/messaggi.txt": MSG, "Documenti/preventivo officina.pdf": PREV, "Download/fattura officina.pdf": FATT})
for pezzo in ("uguali: Tagliando completo 146,40 · Cinghia dei servizi 58,56", "prima 4 ore, 170,80 euro; adesso 5,5 ore, 234,85 euro. Differenza 64,05: 1,5 ore in piu'", "0,5 = 21,35, 1 = 42,70", "Batteria: 97,60 euro, prima non c'era", "gia' scritto: «Il tagliando comprende olio",
              "In tutto 198,25 euro in piu'", "prima chiediamo al cliente", "«10.20 Io: Sì, va bene, la cambi.»", "«11.55 Io: No grazie.»"):
    ver(pezzo in n, "il confronto dice", (pezzo, n))
m = V.manca(stato, "La fattura è più cara di 198,25. Fatti togliere i tergicristalli (24,40) e mezz'ora di manodopera (21,35).")
ver("Batteria" in m and "Smaltimento olio usato" in m and "Tergicristalli" not in m, "che cosa manca nella risposta", m)
ver(not V.manca(stato, "La fattura è più cara di 198,25. Fatti togliere i tergicristalli (24,40)."), "una volta sola")
stato = {}
V.nota(stato, CHIEDE, {"preventivo.pdf": PREV, "fattura.pdf": FATT})
ver(not V.manca(stato, "Togli i tergicristalli, lo smaltimento dell'olio e un'ora di manodopera: 79,30 euro. La batteria invece l'avevi accettata."), "detto tutto: niente")
TAB = "Preventivo idraulico\nVoce | Quantità | Prezzo | Importo\nRubinetto cucina | 1 | 80,00 | 80,00\nTubo flessibile | 2 | 12,50 | 25,00\nManodopera (ore) | 3 | 30,00 | 90,00\nTotale | | | 195,00"
RIC = "Ricevuta n. 7\nRubinetto per cucina ........ 80,00 €\nTubi flessibili, 4 pz x 12,50 € ........ 50,00 €\nUscita ........ 35,00 €\nManodopera 3 ore a 32,00 € ........ 96,00 €\nTotale € 261,00"
n = V.nota({}, "Confronta il preventivo e la ricevuta dell'idraulico: perché ho speso di più?", {"preventivo.docx": TAB, "ricevuta.pdf": RIC})
ver("Tubi flessibili: prima 2 pezzi" in n and "il prezzo di un'ora era 30,00, adesso 32,00" in n and "Uscita: 35,00" in n and "In tutto 66,00 euro in piu'" in n, "una tabella e una ricevuta coi puntini", n)
n = V.nota({}, "La fattura corrisponde all'ordine?", {"ordine.txt": "Ordine del 3 gennaio\n- Viti 4x40, 10 pezzi a 2,50 euro: 25,00 euro\n- Tasselli: 8,00 euro\nTotale: 33,00 euro", "fattura.txt": "Fattura 9\nViti 4x40: 25,00 euro\nTotale: 25,00 euro"})
ver("Tasselli: 8,00 euro, c'era prima e adesso non c'e'" in n, "un ordine e la sua fattura", n)
for perche, chiede, testi in (
        ("le voci sommate non danno il totale", CHIEDE, {"preventivo.pdf": PREV, "fattura.pdf": FATT.replace("Batteria: 97,60", "Batteria: 90,60")}),
        ("due preventivi", CHIEDE, {"preventivo.pdf": PREV, "preventivo 2.pdf": PREV, "fattura.pdf": FATT}),
        ("uno con l'IVA e dell'altro non si sa", CHIEDE, {"preventivo.pdf": "\n".join(r for r in PREV.split("\n") if "IVA" not in r), "fattura.pdf": FATT}),
        ("sono uguali", CHIEDE, {"preventivo.pdf": PREV, "fattura.pdf": PREV.replace("Preventivo", "Fattura")}),
        ("non vuole un confronto", "Fammi il preventivo e poi la fattura per Verdolini", {"preventivo.pdf": PREV, "fattura.pdf": FATT}),
        ("due voci uguali", CHIEDE, {"preventivo.txt": "Preventivo\nVernice bianca: 10,00 euro\nVernice bianca opaca: 20,00 euro\nTotale: 30,00 euro", "fattura.txt": "Fattura\nVernice: 30,00 euro\nTotale: 30,00 euro"})):
    ver(V.nota({}, chiede, testi) == "", f"si tace: {perche}", V.nota({}, chiede, testi))
for brutto in ("a " * 30_000, "a 1,00 euro " * 8000, "1" * 60_000, ("voce lunga, " * 20 + "1,00 euro\n") * 3000, "." * 60_000, "| " * 30_000, "iva " * 15_000, "x 3 ore a " * 6000, "(" * 60_000, " " * 60_000 + "1,00"):
    da = time.thread_time()
    V.nota({}, CHIEDE, {"preventivo.pdf": brutto, "fattura.pdf": brutto}), V.vuole(brutto)
    ver(time.thread_time() - da < .6, "testi enormi", (brutto[:20], time.thread_time() - da))

# ---- il totale con l'IVA, quando ci sono tutti e due
ver(totali_insieme.totale_di(PREV) == 375.76 and totali_insieme.totale_di(FATT) == 574.01, "il totale che si paga", totali_insieme.totale_di(PREV))
ver(totali_insieme.totale_di("Totale: 100,00 euro\nTotale IVA: 22,00 euro\nTotale IVA inclusa: 122,00 euro") == 122, "l'IVA da sola non e' un totale")

# ---- i tre documenti nominati si aprono insieme
TRE = "Mi è arrivato un conto più alto del preventivo! Il preventivo è nei Documenti, preventivo officina, la fattura è nei Download, fattura officina, e i messaggi li ho copiati in messaggi officina, sempre nei Documenti. Me li confronti?"
ver({*documenti_nominati.detti(TRE)} == {"Documenti/messaggi officina", "Documenti/preventivo officina", "Download/fattura officina"}, "tutti e tre", documenti_nominati.detti(TRE))
for chiede in ("La fattura è nei Download, mandala a Ugo", "Le foto sono nei Documenti, foto belle da stampare poi", "Il preventivo mettilo nei Documenti, preventivo nuovo", "Salva il verbale nei Documenti, verbale riunione", "Il conto è nei Documenti, conto che torni"):
    ver(not documenti_nominati.detti(chiede), "qui nessun nome", (chiede, documenti_nominati.detti(chiede)))
pulita()
(DOC / "preventivo officina.txt").write_text(PREV, encoding="utf-8")
(DOC / "fattura officina.txt").write_text(FATT, encoding="utf-8")
visti = []
RIGA[0] = lambda messages, *a, **k: visti.append(1) or ""
r, _ = jack("Il preventivo è nei Documenti, preventivo officina, la fattura è nei Documenti, fattura officina. Me li confronti e mi dici che cosa c'è in più?",
            "In più ci sono la batteria (97,60 euro), i tergicristalli (24,40), lo smaltimento dell'olio (12,20) e un'ora e mezza di manodopera (64,05): 198,25 euro in tutto.")
RIGA[0] = None
ver("198,25" in r["reply"] and "non li ho trovati" not in r["reply"], "la risposta giusta resta com'e'", r["reply"])
fine()
