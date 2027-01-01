"""La stessa domanda detta in un altro modo, e i problemi con somma e differenza (1/1/2027)."""
import os, sys
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import conti_comuni, conti_detti, battitura, pronte
O = datetime(2027, 1, 1, 15, tzinfo=ZoneInfo("Europe/Rome")); male = 0
def chk(q, c, r):
    global male
    if (c not in r) if c else r:
        male += 1; print("FAIL", q, "=>", str(r)[:200])
for q, c in {"scrivi ciao al contrario": "oaic", "metti in maiuscolo buon compleanno": "BUON COMPLEANNO", "metti in maiuscolo il titolo": "", "metti in ordine alfabetico pera, mela e uva": "mela, pera, uva", "ordina alfabeticamente zebra, cane, gatto": "cane, gatto, zebra",
             "ordina 5, 3, 9, 1": "**1; 3; 5; 9**", "ordina 2,5; 1,3; 9 dal più grande": "**9; 2,5; 1,3**", "ordina 3 pizze": "", "ordina 2 pizze e 3 birre": "", "doppio di 18,5": "37", "15% di 15%": "2,25%", "quando finisce l'estate": "settembre 2027",
             "quando finisce l'inverno": "20 marzo 2027", "che ore sono a tokyo quando qui sono le 9": "17:00", "quanti minuti sono 3 ore e 45": "225", "scegli un nome tra Ada, Leo e Mia": "È uscito", "scegli tra pizza e pasta": ""}.items():
    chk(q, c, pronte.risposta(q, O) or pronte.risposta(battitura.corretta(q) or "", O))
for q, c in {"Ada ha 3 anni più di Leo e insieme fanno 27, quanti anni hanno": "15 il più grande, 12 il più piccolo", "una mazza e una palla costano 1,10 euro in tutto, la mazza costa 1 euro più della palla, quanto costa la palla?": "0,05 il più piccolo",
             "Ada ha il doppio degli anni di Leo e insieme hanno 27 anni, quanti anni ha Leo?": "9 il più piccolo", "Ada ha 3 anni più di Leo e 2 più di Mia, insieme fanno 27, quanti anni hanno": "", "media tra 6 e 7 e mezzo": "6,75",
             "cena in 5, in tutto fanno 120 euro, quanto a testa": ""}.items():
    r = " ".join(conti_detti.fatti(q) + conti_comuni.fatti(q)); chk(q, c, r if c else r if "più grande" in r else "")
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
