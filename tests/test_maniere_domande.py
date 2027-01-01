"""Venti domande fatte in venti modi («ma senti…», «mi ricordi…?», «toglimi una curiosità»): il numero giusto c'e' sempre (1/1/2027). Senza AI e senza rete."""
import asyncio
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conti_comuni, conti_detti, pronte, ragionamento, subito  # noqa: E402

ORA = datetime(2027, 1, 1, 9, 20, tzinfo=ZoneInfo("Europe/Rome"))
COSE = {"quanto fa 25 per 4":"100","quanto è il 20% di 80":"16","che ore sono a Tokyo":"17:20","quanti giorni mancano a Pasqua":"86","quanti grammi sono due etti":"200","quanti km sono 5 miglia":"8,0","che giorno è il 25 dicembre 2027":"abato","quanto fa 2 alla decima":"1.024","quanti giorni ha febbraio 2028":"29","quante ore ci sono in una settimana":"168","come si scrive 2027 in numeri romani":"MMXXVII","qual è la radice quadrata di 144":"12","quante lettere ha la parola aquilone":"8","a quanti gradi corrispondono 98,6 fahrenheit":"37","qual è il plurale di ciliegia":"ciliegie","quanto costa un jeans da 80 euro scontato del 30%":"56","quanti anni ha chi è nato nel 1990":"36","tra quanti giorni è il 20 marzo":"78","qual è il mcm di 12 e 18":"36","quanto fa la metà di 250":"125"}
MODI = ["{}","{}?","mi dici {}?","sai dirmi {}?","dimmi {}","sapresti dirmi {}","allora {}","scusa, {}?","ehi Jack, {}?","vorrei sapere {}","mi sai dire {} per favore","senti ma {}","ok e {}?","puoi dirmi {}?","ti volevo chiedere {}","secondo te {}?","ehm {}","ciao, {}? grazie","mi ricordi {}?","toglimi una curiosità: {}?"]


def risposta(t):
    return conti_detti.risposta(t) or asyncio.run(subito.risposta(t, ORA, "", False, False)) or pronte.risposta(t, ORA) or ragionamento.fatti_certi(t, ORA) + " " + conti_comuni.accanto(t, [])


male = [m.format(c) for c, giusto in COSE.items() for m in MODI if giusto.lower() not in risposta(m.format(c)).lower()]
print("OK   quattrocento domande su quattrocento" if not male else f"FAIL {len(male)} domande senza il numero giusto {male[:6]}")
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
