"""Schermi, fogli, campi, scarpe, pendenze, corrente, paga oraria (app/misure_svelte.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import battitura, misure_svelte as M, subito  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("quanti pixel è il 4k", "**3840 × 2160 pixel**"), ("1080p quanti pixel", "**1920 × 1080 pixel**"), ("schermo 55 pollici a che distanza", "**1,7 e 2,2 metri**"), ("55 pollici dimensioni in cm", "**122 cm** e alto **68 cm**"), ("quanto è larga una tv da 65 pollici", "**144 cm**"), ("10x15 cm a 300 dpi quanti pixel", "**1181 × 1772 pixel**"),
                  ("dimensioni foglio a4", "**21 × 29,7 cm**"), ("formato a3 in cm", "**29,7 × 42 cm**"), ("quanto misura un foglio A5?", "**14,8 × 21 cm**"), ("misure foglio b5", "**17,6 × 25 cm**"), ("quanto è lungo un campo da calcio?", "105 × 68"), ("misure campo da tennis", "**23,77 metri**"), ("piede 26 cm che numero di scarpe", "**41**"),
                  ("numero di scarpe 42 in cm", "**26,5 cm**"), ("misura anello 17 mm", "**13**"), ("battito massimo a 40 anni", "**180 battiti"), ("pendenza 10% quanti gradi", "**5,7 gradi**"), ("45 gradi in percentuale", "**100%**"), ("quanto costa tenere acceso il forno 2000 watt per 1 ora a 0,30 al kwh", "**0,60 €**"),
                  ("quanto consuma una lampadina da 10 watt 5 ore al giorno in un mese", "**1,5 kWh**"), ("quanto consuma una stufa da 2000 watt", "**2 kWh** ogni ora"), ("quanto costa tenere accesa una stufa da 2000 watt", "**2 kWh** ogni ora"), ("tredicesima con 7 mesi lavorati 1500 euro", "**875 € lordi**"), ("paga oraria 1500 al mese 40 ore settimana", "**8,65 € all'ora**"), ("quanto guadagno 9 euro l'ora 20 ore a settimana", "**180 € a settimana**"),
                  ("quanto parquet per 20 mq con 10% di sfrido", "**22 metri quadri**")):
    chk(q, dentro in M.risposta(q), M.risposta(q))
for q in ("4k", "voglio una tv 4k", "55 pollici", "tv 55 pollici prezzo", "foglio a4", "stampami un foglio a4", "campo da calcio vicino a me", "quanto è lungo un campo di grano", "numero 42", "anello 17", "piede rotto 26 giorni", "quanto consuma una lampadina da 10 watt in un mese", "quanto costa un forno da 2000 watt a 300 euro", "pendenza 10%", "quanto costa il bollo di un'auto da 85 kW", "quanto costa una stufa da 2000 watt", "quanto costa un impianto fotovoltaico da 3 kw", "quanto consuma un'auto elettrica da 150 kw",
          "45 gradi", "tredicesima", "tredicesima con 7 mesi", "a4 audi 2020", "quanto misura a4 audi", "battito 180 a 40 anni", "quanto consuma la mia auto 7 litri", "paga oraria colf 2027"):
    chk(f"tace: {q}", not M.risposta(q), M.risposta(q))
for q, dentro in (("velocità 36 km/h in m/s", "**10 "), ("pressione 2 bar in psi", "29,01"), ("atm in bar 1", "1,01"), ("cavalli 100 in kw", "73,55"), ("2,3 bar in atm", "2,27")):
    d = subito._domanda(battitura.corretta(q) or q)
    chk(q, dentro in subito.conversione(d), (battitura.corretta(q), subito.conversione(d)))
t0 = time.perf_counter()
for brutto in ("quanto costa " * 9, "a4 " * 40, "1 watt " * 18, "campo da " * 13, "quanto consuma " + "a " * 55, "1" * 125):
    M.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
