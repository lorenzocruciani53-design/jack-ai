"""Un prezzo che non e' a persona non si moltiplica per le persone (app/a_persona.py, 25/12/2026)."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import a_persona as A, fine_lavoro  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


CHIESTO = "Partiamo in aereo in due e dobbiamo lasciare la macchina nove giorni. Ci sono quattro parcheggi: dimmi con quale spendiamo meno in tutto, navetta compresa."
QUADRI = "Nella pagina si legge:\n· Parcheggio Quadrifoglio\n· Voce | Prezzo\n· Un giorno | 5,50 €\n· Navetta | 4,00 € a persona per ogni viaggio\n· Distanza dal terminal | 3,5 chilometri"
s = {"sul_pc": True, "letti_pc": [QUADRI], "chiesto": CHIESTO, "nomi_attivi": "pc_browser_apri calcola"}
for detto, n in ((CHIESTO, 2), ("siamo in 4 e cerchiamo una casa", 4), ("un hotel per 3 persone, 5 notti", 3), ("we are five people", 5), ("Zimmer für zwei Personen", 2), ("nous sommes quatre", 4), ("per 2 notti da solo", 0), ("in 3 giorni", 0), ("apri il file 2", 0),
                 ("in due ore", 0), ("per 2 camere", 0), ("per una persona", 0), (None, 0)):
    ver(A.in_quanti(detto) == n, f"«{str(detto)[:45]}»: {n or 'non dice quanti'}", A.in_quanti(detto))
r = A.controlla(s, CHIESTO, "Sosta: 5,50 € × 9 giorni × 2 persone = 99,00 €\nNavetta: 4,00 € a persona × 2 viaggi × 2 persone = 16,00 €\nTotale: 115,00 €")
ver("5,50 € × 9 giorni × 2 persone" in r and "«Un giorno | 5,50 €»" in r and "«Navetta | 4,00 € a persona per ogni viaggio»" in r and "calcola" in r, "il posto auto contato due volte", r)
ver("5,50" in A.controlla(s, CHIESTO, "| Quadrifoglio | 5,50 € × 2 × 9 = 99,00 € |"), "anche scritto solo «× 2» in una tabella")
ver(A.controlla(s, CHIESTO, "Sosta: 5,50 € × 9 giorni = 49,50 €\nNavetta: 4,00 € × 2 persone × 2 viaggi = 16,00 €\nTotale 65,50 €") == "", "il conto giusto passa")
ver(A.controlla({**s, "letti_pc": [QUADRI + "\n· Tutti i prezzi sono a persona"]}, CHIESTO, "5,50 € × 9 × 2 persone = 99 €") == "", "se la pagina dice che i prezzi sono a persona, va bene")
ver(A.controlla({**s, "letti_pc": []}, CHIESTO, "5,50 € × 2 persone") == "" and A.controlla(s, "Quanto costa per 9 giorni?", "5,50 € × 9 × 2") == "" and A.controlla(s, CHIESTO, "7,77 € × 2 persone") == "", "se non si sa da dove viene il prezzo non si dice niente")
ver(A.controlla({**s, "letti_pc": ["Camera doppia: 80 € a notte"]}, "Hotel per 2 persone, 2 notti", "80 € × 2 = 160 €") == "", "«× 2» puo' essere le due notti")
ver("80 € × 2 persone" in A.controlla({**s, "letti_pc": ["Camera doppia: 80 € a notte"]}, "Hotel per 2 persone, 2 notti", "80 € × 2 persone × 2 notti = 320 €"), "ma «× 2 persone» no")
ver(A.controlla({**s, "letti_pc": ["Museo: biglietto intero 12 € per persona"]}, "Quanto spendiamo in due?", "12 € × 2 persone = 24 €") == "", "un biglietto a persona si moltiplica")
ver("5,50" in fine_lavoro._CONTROLLI["a persona"](s, "5,50 € × 9 giorni × 2 persone = 99,00 €"), "e' fra i controlli della risposta")
inizio = time.time()
for x in ("5,50 € × 2 " * 9000, "€ × " * 40000, "9" * 90000, "in due " * 20000, "× 2 persone " * 9000):
    A.controlla({**s, "letti_pc": [x, QUADRI]}, CHIESTO, x), A.in_quanti(x)
ver(time.time() - inizio < 2.0, "testi enormi: in un attimo", round(time.time() - inizio, 2))

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
