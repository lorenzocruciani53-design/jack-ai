"""La frase scritta di fretta trova la scheda giusta, e i nomi non cambiano (app/scritto_di_fretta.py, 1/1/2027)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import manuale as M, scritto_di_fretta as F
ind = M._carica()
male = 0
def chk(cosa, va, visto=""):
    global male
    if not va:
        male += 1; print("FAIL", cosa, visto)
def dritta(q):
    return F.raddrizza(q, ind.conosciute, ind.senza_doppie)
for q, c in {"ho la febre a 39": "ho la febbre a 39", "quanto costa il pasaporto": "quanto costa il passaporto", "posso bere con lantibiotico": "posso bere con l'antibiotico", "nn mi funziona il wifi": "non mi funziona il wifi", "ho lansia": "ho l'ansia",
             "mi anno rubato il telefono": "mi hanno rubato il telefono", "cm si fa il ragù": "come si fa il ragù", "quanto devo dare x le dimisioni": "quanto devo dare per le dimissioni", "la lavatrice nn scarica lacqua": "la lavatrice non scarica l'acqua",
             "scrivi a Marta che arriviamo": "", "fatture Bellini": "", "metti in ordine la cartella": "", "elenco progetti": "", "55 pollici in cm": "", "uno stampo da 28 cm le dosi": "", "è illegale venderli?": "", "ho litigato con la ragazza": "", "consigliami un libro": "",
             "l'anno scorso mi sono sposato": "", "quest anno vado al mare": "", "senti ma secondo te": "", "scrivimi a verdolini@example.com": "", "": ""}.items():
    chk(q, dritta(q) == c, dritta(q))
for q, nome in {"ho la febre a 39": "Febbre dell'adulto", "raga come si fa la besciamella": "Besciamella", "quanto costa il pasaporto": "Passaporto", "posso bere con lantibiotico": "Antibiotici con latte", "quanto dura lantibiotico": "Antibiotico: dose", "mi sono tagliato col coltello": "Taglio:",
                "come fare uno screenshot": "Screenshot", "come abbassare la pressione": "Abbassare la pressione", "sono incinta cosa devo fare": "Appena scoperta", "ho preso una multa": "Appena presa", "odore di gas in casa": "Puzza di gas", "e morto mio padre cosa devo fare": "È morto un familiare",
                "vorrei dimagrire 5 kg": "Dimagrire: diete", "cosa vedere a napoli in 3 giorni": "Napoli in"}.items():
    v = M.scelte(q)[0]
    chk(q, v and v[0]["nome"].startswith(nome), [x["nome"] for x in v])
chk("senza errori resta com'era", M.scelte("ciao come stai")[0] == [])
a = time.perf_counter()
for q in ("qwrtpsd " * 37, "abbastanzza strannissimo " * 11, "'" * 300, "l' " * 99, "x " * 149):
    dritta(q)
chk("resta svelto", time.perf_counter() - a < 2.5, time.perf_counter() - a)
for q in (None, 3, [], b"x"):
    chk("non si rompe", dritta(q) == "")
print("FAIL" if male else "tutto ok"); sys.exit(bool(male))
