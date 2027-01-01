"""Il revisore non cambia un numero calcolato dal programma (app/conti_fatti.py)."""
from casa_finta import fine, ver
from app import conti_fatti as C

LETTO = """«Documenti/invitati.xlsx»
Nonni Ferri | 2 | sì | 1
Famiglia Moro | 2 | 1 | sì | 1

CONTI GIA' FATTI da Jack, Tavolo per Tavolo, solo le righe con «Viene?» = sì: sono esatti, usa questi senza rifarli a mente.
- Tavolo 1: Adulti 7, Bambini 3
- In tutto: Adulti 17, Bambini 7, cioè 24 sommando le colonne.
La casella «Viene?» è vuota: Anna Riva."""
STATO = {"messages": [{"role": "user", "content": "avevo detto 26 persone"}, {"role": "tool", "content": LETTO}]}
BOZZA = "Tavolo 1: 7 adulti, 3 bambini. In tutto 24 persone: 17 adulti e 7 bambini. Rispetto alle 26 sono 2 in meno."
ver(C.rovina(STATO, BOZZA, "Tavolo 1: 9 adulti, 5 bambini. In tutto 28 persone: 19 adulti e 9 bambini. Rispetto alle 26 sono 2 in più.", "26"), "il conto del programma cambiato a mente: si butta")
ver(not C.rovina(STATO, BOZZA.replace("24", "28"), BOZZA, "26"), "il contrario, una correzione che rimette il conto giusto: si tiene")
ver(not C.rovina(STATO, BOZZA.replace("2 in meno", "3 in meno"), BOZZA, "26"), "un conto fatto dall'AI sopra a quelli: si corregge")
ver(not C.rovina(STATO, BOZZA, BOZZA + " Manca la risposta di Anna Riva.", "26"), "aggiungere una cosa va bene")
ver(not C.rovina({"messages": [{"role": "tool", "content": "In tutto 24"}]}, BOZZA, "In tutto 28", "26"), "senza conti fatti decide il revisore")
ver(not C.rovina(STATO, BOZZA, "Tavolo 1: 7 adulti e 3 bambini. In tutto 24.", "26"), "accorciare non e' rovinare")
ver(not C.rovina(STATO, "Le persone a 1.250,50 € sono 24, 35 euro a testa: 800 euro", "Le persone a 1.250,50 € sono 24, 35 euro a testa: 840 euro"), "il prodotto sbagliato si corregge")
ver(C._numeri("1.250,50 € il 12/01 alle 9:30, 24 persone, 5,6 e 3.5") == {1250.5, 24.0, 5.6, 3.5}, "le date e le ore non sono conti", C._numeri("1.250,50 € il 12/01 alle 9:30, 24 persone, 5,6 e 3.5"))
ORE = {"messages": [{"role": "tool", "content": "CONTI GIA' FATTI da Jack con un programma che ha letto tutte le righe: usa questi numeri, senza rifarli a mente.\n- 2026-12-01: ore 3, importo 30\n- 2026-12-08: ore 3, importo 42\nTotali: ore_totali 29,25, importo_totale 332,5\nCome sono stati fatti: 14 euro la domenica e nelle feste"}]}
ver(C.rovina(ORE, "| 8 dicembre (festa) | 3 | 42 € |\nIn tutto 29,25 ore, 332,50 euro.", "| 8 dicembre | 3 | 30 € |\nIn tutto 29,25 ore, 302,50 euro.", "10 euro l'ora, 14 la domenica e le feste"), "«l'8 dicembre non e' festa»: il totale del programma resta")
fine()
