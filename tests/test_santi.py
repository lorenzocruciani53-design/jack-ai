"""I santi e gli onomastici (app/santi.py)."""
import os, sys
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import santi

ORA = datetime(2027, 1, 1, 15)
male = 0
for q, atteso in {"che santo è oggi": "Oggi, 1° gennaio: **Ottava di Natale. Maria Santissima", "che santo è l'8 agosto": "L'8 agosto: **San Domenico", "che santo è il 29 febbraio": "Il 29 febbraio: **Sant'Ilario**",
                  "onomastico di Lorenzo": "L'onomastico di Lorenzo è il **10 agosto**, quest'anno martedì.", "onomastico di Chiara": "è l'**11 agosto**", "onomastico Giovanni": "Molti lo festeggiano il 27 dicembre",
                  "quando è san Valentino?": "San Valentino è il **14 febbraio**, quest'anno domenica.", "quando è santo stefano": "Santo Stefano è il **26 dicembre**", "quando è sant'Ambrogio": "Sant'Ambrogio è il **7 dicembre**",
                  "quando è san gennaro": "19 settembre", "quando è santa Lucia": "13 dicembre", "quando è san giuseppe": "19 marzo", "quando è san martino": "è l'**11 novembre**",
                  "onomastico di Pippo": "", "santo subito": "", "quando è la santa messa": "", "che santo è il 31 febbraio": "", "che santo è il 99 marzo": "", "onomastico": "", "quando è l'onomastico di mia sorella": "",
                  "quando è santa pazienza": "", "santi in paradiso": "", "tanti auguri per il tuo onomastico": ""}.items():
    r = santi.risposta(q, ORA)
    if (atteso not in r) if atteso else r:
        male += 1; print("FAIL", q, "=>", r)
for nome, k in santi._dati()["nomi"].items():
    assert santi.risposta(f"onomastico di {nome}", ORA), nome
assert len(santi._dati()["giorni"]) == 366
for roba in (None, 3, "", "sant" * 5000, "quando è san " + "a" * 60):
    santi.risposta(roba, ORA)
print("FAIL" if male else "tutto ok")
sys.exit(bool(male))
