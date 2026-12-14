import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1")  # Niente servizi veri nelle prove
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import elementi, pc
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
def finestra(*nomi):  # finestra finta: la lettura vera si prova a mano, su Windows
    return {"finestra": "Prova", "elementi": [{"n": n, "t": "Button", "x": 10 * i, "y": 5, "p": False} for i, n in enumerate(nomi, 1)]}
elementi._interroga = lambda: finestra("Salva", "Invia", "Annulla")
testo, riga = elementi.leggi()
ok("1. pulsante: Salva" in testo and "Prova" in riga, "elenco numerato dei comandi")
ok(elementi.elemento(2, "Invia")["x"] == 20, "si sceglie con numero e nome")
def errore(f, *a):
    try: f(*a); return ""
    except elementi.Errore as e: return str(e)
ok("non corrispondono" in errore(elementi.elemento, 1, "Invia"), "numero e nome diversi: non clicca")
ok("non corrispondono" in errore(elementi.elemento, 0, "Annulla") and "non corrispondono" in errore(elementi.elemento, 9, "x"), "numeri fuori elenco rifiutati")
elementi._interroga = lambda: finestra("Salva", "Chiudi", "Altro")
ok("cambiata" in errore(elementi.elemento, 2, "Invia"), "finestra cambiata: non clicca alla cieca")
ok("non trovo niente" in errore(elementi.leggi, "zzz"), "ricerca senza risultati: rimanda allo schermo")
ok(pc.richiede_conferma("pc_clicca_elemento", "rischiose", {"nome": "Invia"}) and pc.richiede_conferma("pc_clicca_elemento", "rischiose", {"nome": "Elimina file"}), "inviare ed eliminare: chiede prima")
ok(not pc.richiede_conferma("pc_clicca_elemento", "rischiose", {"nome": "Salva"}, gia_approvato=True) and pc.richiede_conferma("pc_clicca_elemento", "rischiose", {"nome": "Paga ora"}, gia_approvato=True), "dopo un primo consenso richiede solo per quelli delicati")
ok(not pc.richiede_conferma("pc_elementi", "sempre", {}), "leggere i pulsanti e' libero")
ok({"pc_elementi", "pc_clicca_elemento"} <= pc.NOMI_STRUMENTI_PC, "Jack ha i due strumenti")
