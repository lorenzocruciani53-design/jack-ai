"""IVA, ritenuta, percentuali, voti, passo di corsa, legge di Ohm (app/formule_svelte.py, 1/1/2027). Senza AI e senza rete."""
import pathlib
import random
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_detti, formule_svelte as F  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


for q, dentro in (("scorporo iva da 122", "**100 €** senza IVA, più 22 €"), ("scorpora l'IVA al 10% da 55 euro", "**50 €** senza IVA, più 5 €"), ("quanto è 1.220 euro iva inclusa senza iva", "**1.000 €**"), ("aggiungi l'iva a 100", "**122 €**"), ("iva al 10% su 250", "**275 €**"), ("quanto fa 80 più iva?", "**97,60 €**"),
                  ("quanto è 1500 + iva al 4%", "**1.560 €**"), ("ritenuta d'acconto su 500 euro", "**400 €** netti"), ("45 su 60 in percentuale", "**75%**"), ("che percentuale è 12 su 96?", "**12,5%**"), ("percentuale di 1 su 3", "Circa **33,33%**"), ("27/30 in centesimi", "**90** centesimi"),
                  ("quanto fa 85 su 100 in decimi", "**8,5** decimi"), ("voto di laurea con media 27,5", "**100,83**"), ("10 km a 5:30 al km", "**55 minuti**"), ("maratona a 5:00 al km", "3 ore, 30 minuti e 58 secondi"), ("che passo devo tenere per correre la mezza maratona in 1 ora e 45?", "**4:59 al km**"),
                  ("2000 watt a 230 volt quanti ampere?", "**8,7 ampere**"), ("legge di ohm 12 volt 3 ohm", "**4 ampere**"), ("quanti watt sono 10 ampere a 230 volt", "**2.300 watt**"), ("3 kw a 230 volt quanti ampere", "**13,04 ampere**"), ("circonferenza con raggio 4 cm", "**25,13 cm**"),
                  ("media tra 6 7 e 8", "**7**"), ("la media di 6, 7,5 e 8", "**7,17**"), ("qual è la media tra 10 e 20?", "**15**"), ("diagonale di un quadrato di lato 5", "**7,07**"), ("pitagora cateti 3 e 4", "**5**"), ("ipotenusa con cateti 5 cm e 12 cm", "**13 cm**"), ("quanti passi sono 5 km?", "**7.100 passi**"),
                  ("quanti km sono 10.000 passi", "**7 km**"), ("se aumento 50 del 10% e poi tolgo il 10%", "**49,5**"), ("sconto 100 del 20% e poi aumento del 20%", "**96**"), ("segno cinese 1990", "del Cavallo**"), ("converti 10 euro in lire", "**19.363 lire**"), ("quanti euro sono 100.000 lire?", "**51,65 €**"), ("1 milione di lire in euro", "**516,46 €**"), ("aggiungi il 20% a 50", "**60**"), ("80 euro meno il 15%", "**68 €**"), ("20% in più di 50", "**60**"),
                  ("il 15% di quale numero è 12?", "**80**"), ("12 è il 15% di che numero", "**80**"), ("2^10", "**1.024**"), ("2 alla decima", "**1.024**"), ("quanto fa 2 elevato alla 64", "**18.446.744.073.709.551.616**"), ("1,5 al quadrato", "**2,25**"), ("5/0", "Non si può"), ("radice di -4", "2i"), ("che segno cinese sono se sono nato nel 2000", "**Drago**")):
    chk(q, dentro in F.risposta(q), F.risposta(q))
for q in ("iva", "partita iva 12345678901", "scorporo iva al 21% da 100", "aggiungi l'iva a 100 e togli il 10%", "ho preso 27 su 30, sono stato bravo?", "percentuale di grasso su 80 kg", "30/30 in lode", "40/30 in decimi", "10 km a piedi", "maratona di New York", "maratona in 4 ore è un buon tempo?", "2000 watt quanto costano",
          "230 volt", "quanta iva pago se sono forfettario con 30000 euro", "che percentuale di italiani fuma", "voto di laurea con media 31", "45 su 60", "12 volt e 24 volt quanti ampere", "raggio 4", "vinto 3 a 2", "3 a 2", "-3^2", "10 alla volta", "2 alla settimana", "10 lire fa", "quanto valevano 1000 lire nel 1950", "togli il 120% da 50", "1/2", "50/50", "24/7", "6,7 e 8", "media tra 6,7 e 8", "media dei miei voti", "quanti passi devo fare al giorno", "5 km", "ho fatto 10000 passi", "anno cinese", "10 km a 5:75 al km", "iva al 22%"):
    chk(f"tace: {q}", not F.risposta(q), F.risposta(q))
caso, buone = random.Random(5), 0
for _ in range(400):   # scorporata e rimessa: torna il prezzo di partenza, al centesimo
    lordo, q = caso.randint(100, 999999) / 100, caso.choice((4, 5, 10, 22))
    r = F.risposta(f"scorporo iva al {q}% da {f'{lordo:.2f}'.replace('.', ',')}")
    m = re.match(r"\*\*([\d.,]+) €\*\* senza IVA, più ([\d.,]+) €", r)
    buone += bool(m) and abs(F._num(m[1]) + F._num(m[2]) - lordo) < .001 and abs(F._num(m[1]) * (1 + q / 100) - lordo) < .01
chk("400 scorpori a caso: imponibile e IVA fanno il totale", buone == 400, buone)
chk("i watt non sono euro, nemmeno nella nota per l'AI", not conti_detti.fatti("quanti ampere sono 2000 watt a 230 volt") and not conti_detti.fatti("batteria da 5000 mah a 250 ma") and "48 €" in str(conti_detti.fatti("quanto costano 6 pizze a 8 euro?")), conti_detti.fatti("quanto costano 6 pizze a 8 euro?"))
t0 = time.perf_counter()
for brutto in ("1" * 119, "1.111" * 23, "maratona " * 13, "quanto fa " * 11 + "1", "10 km a " * 14, "iva 1 " * 19):
    F.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
