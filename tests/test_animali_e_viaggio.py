"""Quanto vive un criceto, che prese ci sono in Giappone, da che parte si guida (1/1/2027)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import animali, luoghi
male = 0
def chk(f, q, c):
    global male
    r = f(q)
    if (c not in r) if c else r:
        male += 1; print("FAIL", q, "=>", r[:200])
for q, c in {"quanto vive un criceto": "Vive **2-3 anni**", "quanto pesa un elefante?": "**4-6 tonnellate**", "quanto è alta una giraffa": "**4,5-5,5 metri**", "quanto è veloce un ghepardo": "**100-110 km/h**", "quanti denti ha un cane": "Ha **42 denti**", "quanti denti ha una gallina": "Nessuno",
             "gestazione elefante": "**22 mesi**", "quanto dura la gestazione di un gatto": "63", "quanto vive una tartaruga": "", "quanto pesa un iphone": "", "quanto pesa il cane di Ada": "", "quanto vive": "", "quanto è alta una casa": "", "velocità massima del leone": "km/h"}.items():
    chk(animali.risposta, q, c)
for q, c in {"che voltaggio c'è in america": "**120 volt**", "che adattatore serve in inghilterra": "Serve un adattatore", "che presa c'è in brasile": "**127 o 220 volt**", "adattatore svizzera": "**J**", "in egitto che prese ci sono": "**220 volt**", "si guida a destra o a sinistra in giappone": "**sinistra**",
             "in irlanda si guida a sinistra?": "**sinistra**", "da che lato si guida in francia": "**destra**", "in francia come si guida": "", "guida in italia": "", "che prese ci sono in italia": "", "serve l'adattatore per il monitor": "", "voltaggio batteria": "", "che corrente serve per il forno": ""}.items():
    chk(luoghi.risposta, q, c)
for s, (volt, tipi, lato) in ((n, v.split("|")) for n, v in luoghi._dati()["viaggio"].items()):
    if not (volt and set(tipi) <= set(luoghi._FORMA) and tipi and lato in "sd" and lato):
        male += 1; print("FAIL dati", s)
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
