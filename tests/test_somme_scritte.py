"""I totali scritti in un documento o in una risposta si rifanno con le righe che hanno sopra (1/1/2027): «7 adulti, 4 bambini», e i bambini erano tre."""
import time

from casa_finta import fine, ver  # noqa: I001 - per prima: vuota le chiavi

from app import ragionamento, somme_scritte as S

TAVOLI = {"formato": "word", "titolo": "Tavoli", "sezioni": [{"titolo": "Cresima - domenica", "testo": "Tavoli da comunicare al ristorante."}, {"titolo": "Tavolo 1", "testo": "Nonni Ferri: 2 adulti - la nonna è celiaca\nZia Carla: 1 adulta\nFamiglia Moro: 2 adulti, 1 bambino (Leo, 1 anno, serve il seggiolone)\nFamiglia tua: 2 adulti, 2 bambini\nTotale tavolo 1: 7 adulti, %s bambini = %s persone"},
                                                             {"titolo": "Tavolo 2", "testo": "Famiglia Conti: 2 adulti, 2 bambini\nFamiglia Tozzi: 2 adulti, 2 bambini\nTotale tavolo 2: 4 adulti, 4 bambini = 8 persone"}, {"titolo": "Totale", "testo": "Totale generale: 11 adulti, %s bambini"}]}


def tavoli(b1, tot):
    import json
    return json.loads(json.dumps(TAVOLI).replace("%s bambini = %s persone", f"{b1} bambini = {7 + b1} persone").replace("%s", str(tot)))


no = S.nel_documento(tavoli(4, 8))
ver([x[1:] for x in no] == [("bambini", "4", "3"), ("bambini", "8", "7")], "i bambini del tavolo 1 e quelli in tutto", no)
ver(S.nel_documento(tavoli(3, 7)) == [], "coi totali giusti non dice niente", S.nel_documento(tavoli(3, 7)))
st: dict = {}
prima = S.fermo(st, tavoli(4, 8))
ver(prima.startswith("NON FATTO") and "3, non 4" in prima and "rimanda questa stessa chiamata com'e'" in prima and S.fermo(st, tavoli(4, 8)) == "", "si ferma, e la stessa chiamata rimandata passa: poteva aver ragione lui", prima)
ver(S.fermo(st, tavoli(5, 9)).startswith("NON FATTO") and S.fermo(st, tavoli(6, 9)) == "", "un altro numero sbagliato si dice, ma due volte al massimo")
ver(ragionamento.Quaderno._INVITA.search(prima), "e il quaderno di Jack non la prende per una chiamata gia' fallita")
ver(S.fermo({"somme_dette": {("Vite", 3)}, "totali_detti": 2}, tavoli(4, 8)).startswith("NON FATTO"), "le chiavi che usano anche altri (gia_in_elenco, totali_insieme) non fanno cadere niente")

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

# ricontrollato l'1/1/2027: qui il totale e' giusto, o non si sa
TAB = lambda *r: {"tabella": {"intestazioni": r[0], "righe": list(r[1:])}}  # noqa: E731
for t in ("- Ugo: 1 pacco\n- Ivo: 3 pacchi\n- Lea: 2 pacchi\nTotale: 6 pacchi", "- Ugo: 1 foglio\n- Ivo: 3 fogli\n- Lea: 2 fogli\nTotale: 6 fogli", "- Rossa: 4 maglie\n- Blu: 5 maglie\nTotale con quella di scorta: 10 maglie", "- 2 torte da 8 porzioni\n- 3 torte da 6 porzioni\nTotale: 34 porzioni",
          "- Ugo: 3 biglietti\n- Ivo: 2 biglietti\n- Lea: 4 biglietti (annullati)\nTotale: 5 biglietti", "- Ugo: 2 turni\n- Ivo: tre turni\n- Rita: 1 turno\nTotale: 6 turni", "- Ugo: 3 vasi\n- Ivo: 2 vasi\n- Rita: 4\nTotale: 9 vasi", "- Mare: 4 foto\n- Monti: 3 foto\nIn tutto nella cartella adesso ci sono 19 foto",
          "- Primo piano: 6 finestre\n  - cucina: 2 finestre\n  - sala: 4 finestre\n- Secondo piano: 5 finestre\nTotale: 11 finestre", "Lunedì:\n- matematica 2 pagine\n- storia 5 pagine\nMartedì:\n- italiano 3 pagine\n- arte 4 pagine\nTotale: 14 pagine", "Tavolo 1 persone 8\nTavolo 2 persone 7\nTotale 15 persone",
          "Totale tavolo 1: 4 adulti\nTotale tavolo 2: 3 adulti\nDon Paolo: 1 adulto\nTotale generale: 8 adulti", "- 4 foto mare\n- 3 foto monti\nTutto è nella cartella Estate, con 12 foto che c'erano già"):
    ver(S.sbagliate(t) == [], f"il totale va bene, o non si sa: {t[-45:]!r}", S.sbagliate(t))
for nome, a in (("quello che si toglie col meno", TAB(["Voce", "Importo"], ["Lavoro", "100"], ["Buono", "-30"], ["Altro", "10"], ["Totale", "80"])), ("entrate e uscite", TAB(["Voce", "Importo"], ["Entrate", "100"], ["Uscite", "30"], ["Totale", "70"])), ("trattenute", TAB(["Voce", "Importo"], ["Stipendio", 1000], ["Premio", 50], ["Trattenute", 200], ["Totale", 850])),
                ("quantità per prezzo", TAB(["Voce", "Quantità", "Prezzo"], ["A", 2, 10], ["B", 3, 20], ["Totale", "", 80])), ("le percentuali", TAB(["Voce", "Quota"], ["A", "33%"], ["B", "33%"], ["C", "33%"], ["Totale", "100%"])), ("un titolo coi suoi pezzi", TAB(["Voce", "Importo"], ["Casa", 100], ["- luce", 40], ["- gas", 60], ["Totale", 100])),
                ("ore e minuti", TAB(["Giorno", "Ore"], ["lun", "3.30"], ["mar", "4.45"], ["Totale", "8.15"])), ("pagati sì e no", TAB(["Nome", "Quota", "Pagato"], ["A", 10, "sì"], ["B", 10, "no"], ["C", 10, "sì"], ["Totale", 20, ""])), ("previsto", TAB(["Mese", "Spesa"], ["gen", 20], ["feb", 30], ["Totale previsto", 70])),
                ("con trasporto", TAB(["Voce", "Importo"], ["Lavoro", 1000], ["Materiali", 200], ["Totale con trasporto", 1250])), ("voti", TAB(["Materia", "Voto"], ["A", 8], ["B", 7], ["Totale", 7.5]))):
    ver(S.nel_documento(a) == [], f"in tabella va bene: {nome}", S.nel_documento(a))
for a, giusto in ((TAB(["Voce", "Importo"], ["A", "1.234,50"], ["B", "2.000,00"], ["Totale", "3.243,50"]), "3234,5"), (TAB(["Nome", "Pezzi"], ["A", 2], ["B", 3], ["C", 3], ["TOTALE", 9]), "8"), (TAB(["Voce", "Importo"], ["Pane", 3], ["Latte", 2], ["Totale alimentari", 6], ["Luce", 40], ["Gas", 60], ["Totale bollette", 100]), "5")):
    ver([x[3] for x in S.nel_documento(a)] == [giusto], f"e questi no: {giusto}", S.nel_documento(a))
ver([x[1:] for x in S.sbagliate("| Taglia | Uomo | Donna | Totale |\n|---|---|---|---|\n| S | 0 | 2 | 2 |\n| M | 3 | 2 | 5 |\n| L | 2 | 1 | 3 |\n| XL | 2 | 0 | 2 |\n| **Totale** | **5** | **5** | **10** |")] == [("uomo", "5", "7"), ("totale", "10", "12")], "il modulo delle magliette di un'AI vera")
for s in ("1 a " * 29000, "- 3 uova\n" * 12000 + "Totale: 3 uova", "totale" + " " * 110000, "| 1 " * 29000, "(" * 119000):
    ini = time.time()
    S.sbagliate(s)
    ver(time.time() - ini < 1, f"un testo enorme non blocca: {s[:9]!r}", round(time.time() - ini, 2))
st = {}
ver("9, non 10" in S.manca(st, "- Ines: 3 vasi\n- Rita: 2 vasi\n- Ugo: 4 vasi\n\nTotale: 10 vasi") and S.manca(st, "- Ines: 3 vasi\n- Rita: 2 vasi\n- Ugo: 4 vasi\n\nTotale: 10 vasi") == "", "nella risposta: una volta sola")
# ---- «Totale mese» in fondo ai giorni di quel mese e' il totale di tutto (le uova di dicembre, 2/1/2027)
UOVA_ = [6, 7, 5, 7, 8, 6, 7, 9, 6, 7, 8, 7, 5, 6]
def mese_(nome, tot, mesi=(12,)):
    return {"formato": "excel", "titolo": "uova", "fogli": [{"nome": "Uova", "righe": [["Data", "Uova", "Note"], *[[f"{i:02}/{mesi[i % len(mesi)]:02}/2026", u, ""] for i, u in enumerate(UOVA_, 1)], ["15/12/2026", "", "via"], [nome, tot, "su 14 giorni contati"]]}]}
for nome_ in ("Totale mese", "Totale del mese", "Totale dicembre", "Totale dicembre 2026", "Totale 2026", "Totale settimana", "Totale"):
    ver([x[1:] for x in S.nel_documento(mese_(nome_, 90))] == [("uova", "90", "94")] and not S.nel_documento(mese_(nome_, 94)), f"si rifa' la somma: {nome_}", S.nel_documento(mese_(nome_, 90)))
for nome_, mesi_ in (("Totale dicembre", (11, 12)), ("Totale mese", (11, 12)), ("Totale pulcini", (12,)), ("Totale mese scorso", (12,)), ("Totale previsto mese", (12,))):
    ver(not S.nel_documento(mese_(nome_, 90, mesi_)), f"non si sa, e si tace: {nome_} {mesi_}", S.nel_documento(mese_(nome_, 90, mesi_)))
fine()
