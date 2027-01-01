"""I totali scritti in un documento o in una risposta si rifanno con le righe che hanno sopra (1/1/2027): «7 adulti, 4 bambini», e i bambini erano tre."""
from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

from app import somme_scritte as S

TAVOLI = {"formato": "word", "titolo": "Tavoli", "sezioni": [{"titolo": "Cresima - domenica", "testo": "Tavoli da comunicare al ristorante."}, {"titolo": "Tavolo 1", "testo": "Nonni Ferri: 2 adulti - la nonna è celiaca\nZia Carla: 1 adulta\nFamiglia Moro: 2 adulti, 1 bambino (Leo, 1 anno, serve il seggiolone)\nFamiglia tua: 2 adulti, 2 bambini\nTotale tavolo 1: 7 adulti, %s bambini = %s persone"},
                                                             {"titolo": "Tavolo 2", "testo": "Famiglia Conti: 2 adulti, 2 bambini\nFamiglia Tozzi: 2 adulti, 2 bambini\nTotale tavolo 2: 4 adulti, 4 bambini = 8 persone"}, {"titolo": "Totale", "testo": "Totale generale: 11 adulti, %s bambini"}]}


def tavoli(b1, tot):
    import json
    return json.loads(json.dumps(TAVOLI).replace("%s bambini = %s persone", f"{b1} bambini = {7 + b1} persone").replace("%s", str(tot)))


no = S.nel_documento(tavoli(4, 8))
ver([x[1:] for x in no] == [("bambini", "4", "3"), ("bambini", "8", "7")], "i bambini del tavolo 1 e quelli in tutto", no)
ver(S.nel_documento(tavoli(3, 7)) == [], "coi totali giusti non dice niente", S.nel_documento(tavoli(3, 7)))
st: dict = {}
ver(S.fermo(st, tavoli(4, 8)).startswith("NON FATTO") and "3, non 4" in S.fermo(st, tavoli(4, 8)) and S.fermo(st, tavoli(4, 8)) == "", "si ferma due volte al massimo")

ORE = "| Giorno | Entrata | Uscita | Ore | Prezzo | Totale |\n|---|---|---|---|---|---|\n| 01/12 | 09:00 | 12:00 | 3 | 10 € | 30 € |\n| 04/12 | 09:00 | 12:30 | 3,5 | 10 € | 35 € |\n| 13/12 | 15:00 | 18:00 | 3 | 14 € | 42 € |\n| 15/12 | — | — | 0 | — | 0 € |\n| **Totale** | | | **{}** | | **{} €** |"
ver([x[1:] for x in S.sbagliate(ORE.format("8,5", "107"))] == [("ore", "8,5", "9,5")], "una tabella nella risposta: le ore", S.sbagliate(ORE.format("8,5", "107")))
ver(S.sbagliate(ORE.format("9,5", "107")) == [], "la stessa coi totali giusti")
ver([x[2:] for x in S.nel_documento({"fogli": [{"nome": "Rate", "righe": [["Chi", "Quota", "Versato"], ["Ines", 120, 60], ["Ugo", 120.5, 60], ["Rita", 80, 0], ["Totale", 330.5, 120]]}]})] == [("330,5", "320,5")], "un foglio nuovo: il totale scritto a mano")
ver(S.nel_documento({"fogli": [{"righe": [["Chi", "Quota"], ["Ines", 120], ["Ugo", 120.5], ["Totale", "=SOMMA(B2:B3)"]]}]}) == [], "con la formula non c'è niente da rifare")

GIUSTE = ("| Voce | Importo |\n|---|---|\n| Pane | 3,20 € |\n| Latte | 1,80 € |\n| Sconto 10% | 0,50 € |\n| Totale | 4,50 € |",
          "| Voce | Importo |\n|---|---|\n| Lavoro | 1.000,00 € |\n| Materiali | 200,00 € |\n| IVA 22% | 264,00 € |\n| Totale | 1.464,00 € |",
          "| Voce | Importo |\n|---|---|\n| Lavoro | 1.000,00 € |\n| Materiali | 200,00 € |\n| Totale imponibile | 1.300,00 € |",
          "| Prodotto | Quantità | Prezzo unitario | Totale |\n|---|---|---|---|\n| Viti | 10 | 2,00 | 20,00 |\n| Dadi | 5 | 3,00 | 15,00 |\n| Totale | 15 | 2,33 | 35,00 |",
          "| Mese | Spesa |\n|---|---|\n| Gennaio | circa 30 |\n| Febbraio | 45 |\n| Marzo | 50 |\n| Totale | 125 |",
          "Spese del mese:\n- luce 45 euro\n- gas 80 euro\nTotale: 125 euro, e la caparra di 50 euro è già pagata",
          "Totale: 320 euro\n- Nora 110 euro\n- Ivo 170 euro",
          "## Ingredienti\n- 2 uova\n- 3 cucchiai di zucchero\nTotale: 4 porzioni",
          "Il torneo ha 6 squadre.\nSi giocano 3 partite a settimana.\nIn tutto 15 partite, 5 giornate.",
          "Foto spostate: 4 foto in Mare\n3 foto in Monti\nTotale: 7 foto, più 2 foto doppie nel Cestino",
          "Tavolo 1: 4 adulti e 2 bambini\nTavolo 2: 3 adulti\nTotale: 7 adulti e 2 bambini",
          "Classifica\n| Squadra | Punti |\n|---|---|\n| Forno Bassi | 9 |\n| Bar Tigli | 12 |",
          "| Anno | Iscritti |\n|---|---|\n| 2024 | 30 |\n| 2025 | 45 |\n| Totale | 75 |",
          "Primo turno: 12 persone\nSecondo turno: 15 persone\nTotale massimo per turno: 20 persone",
          "| Giorno | Lordo | Trattenute | Totale |\n|---|---|---|---|\n| lun | 100 | 20 | 80 |\n| mar | 50 | 10 | 40 |\n| Totale | 150 | 30 | 120 |")
for t in GIUSTE:
    ver(S.sbagliate(t) == [], f"non c'è niente di sbagliato: {t[:60]!r}", S.sbagliate(t))
for t, giusto in (("Tavolo 1: 4 adulti e 2 bambini\nTavolo 2: 3 adulti e 1 bambino\nTotale: 8 adulti e 3 bambini", "7"), ("- Ines: 3 vasi\n- Rita: 2 vasi\n- Ugo: 4 vasi\n\n**Totale: 10 vasi**", "9"), ("Anna: 2 adults, 1 child\nBob: 2 adults\nTotal: 5 adults", "4")):
    ver([x[3] for x in S.sbagliate(t)] == [giusto], f"non torna: {t[-30:]!r}", S.sbagliate(t))
st = {}
ver("9, non 10" in S.manca(st, "- Ines: 3 vasi\n- Rita: 2 vasi\n- Ugo: 4 vasi\n\nTotale: 10 vasi") and S.manca(st, "- Ines: 3 vasi\n- Rita: 2 vasi\n- Ugo: 4 vasi\n\nTotale: 10 vasi") == "", "nella risposta: una volta sola")
fine()
