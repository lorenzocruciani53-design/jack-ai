"""Lo stesso numero in due righe, e il nome di una riga cercato fra i file (app/riga_aperta.py, 25/12/2026)."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import riga_aperta as A  # noqa: E402

esiti = []


def ver(ok, nome, extra=""):
    esiti.append(bool(ok))
    print("OK  " if ok else "FAIL", nome, "" if ok else f"-> {str(extra)[:900]}")


BICI = """Scelto «Noleggi > Noleggi di oggi...».

Adesso, finestra «Noleggi di oggi» (usa questi numeri con pc_clicca_elemento):
(Tabella, colonne: Bici | Cliente | Uscita | Da riportare entro | Riportata)
1. voce di elenco: 7 | Ada Conti | 09:10 | 11:00 | 11:05 [cursore qui]
2. voce di elenco: 14 | Fabio Longo | 09:30 | 12:30 | 12:10
3. voce di elenco: 3 | Olga Marini | 10:00 | 18:00
6. voce di elenco: 7 | Ivo Leone | 14:10 | 18:30
7. voce di elenco: 9 | Lucia Riva | 14:30 | 19:00
8. pulsante: Chiudi"""
r = A.nota("Chi ce l'ha in giro la bici numero 7? E per che ora la deve riportare?", BICI)
ver("la 6, «7 | Ivo Leone | 14:10 | 18:30»" in r and "gia' chiusa («7 | Ada Conti" in r and "«Riportata» vuota" in r, "la bici 7: quella ancora fuori e' una sola", r)
ver(A.nota("Chi ha la bici numero 14?", BICI) == "" and A.nota("Chi ha preso le bici oggi?", BICI) == "" and A.nota("", BICI) == "" and A.nota(None, BICI) == "", "un numero solo, o nessuno: niente da dire")
ver(A.nota("la bici numero 7", BICI.replace("| 18:30", "| 18:30 | 18:20")) == "", "tutte e due gia' riportate: niente da dire")
ver(A.nota("la bici numero 7", BICI.replace(" | 11:05", "")) == "", "tutte e due ancora fuori: la domanda serve")
FATTURE = "(Tabella, colonne: Numero | Cliente | Importo | Pagata il)\n1. riga: 118 | Rossetti | 120,00 | 03/12/2026\n2. riga: 118 | Verdolini | 80,00 | -\n3. riga: 119 | Neri | 12,00"
ver("la 2, «118 | Verdolini | 80,00 | -»" in A.nota("a chi è la fattura 118 da pagare?", FATTURE), "fatture: un trattino e' una casella vuota", A.nota("a chi è la fattura 118 da pagare?", FATTURE))
ver("«Paid» vuota" in A.nota("who has invoice 118?", FATTURE.replace("Pagata il", "Paid")), "e in inglese")
ver(A.nota("la fattura 118", FATTURE.replace("Pagata il", "Note")) == "", "una colonna che non dice se e' finita: niente")

s = {"elenco_davanti": ("schermo", "p1", ""), "elenchi_pc": {("schermo", "p1", ""): {3: ("riga", "2026/14 | Tre notti al faro | aperta", ""), 4: ("pulsante", "Nuovo preventivo", ""), 5: ("riga", "ok", "")}}}
r = A.non_e_un_file(s, {"azione": "leggi", "file": ["Tre notti al faro"]}, "Errore: Non trovo «Tre notti al faro» nelle cartelle dell'utente")
ver("la riga numero 3" in r and "pc_clicca_elemento, «numero»: 3" in r and "doppio" in r, "il nome di una riga del programma non e' un file", r)
r = A.non_e_un_file(s, {"azione": "cerca", "cerca": "nuovo preventivo"}, "PC1: Nessun file con «nuovo preventivo»")
ver("il pulsante numero 4" in r and "doppio" not in r, "ne' quello di un pulsante", r)
ver(A.non_e_un_file(s, {"file": "contratto.pdf"}, "Errore: Non trovo «contratto.pdf»") == "" and A.non_e_un_file(s, {"file": "Tre notti al faro"}, "PC1: letto") == "" and A.non_e_un_file({}, {"file": 3}, "Errore: non trovo") == ""
    and A.non_e_un_file(s, {"file": None, "cerca": 7}, "Errore: non trovo") == "" and A.non_e_un_file(s, "x", "non trovo") == "", "un file che manca davvero: niente da aggiungere")
inizio = time.time()
for x in ("(Tabella, colonne: " + "a | " * 200 + ")\n" + "1. riga: 7 | b\n" * 20000, "(Tabella, colonne:" * 9000, "1. riga: " + " | " * 60000, "7 | " * 60000):
    A.nota("la bici numero 7", x), A.non_e_un_file(s, {"file": x[:200_000]}, "non trovo")
ver(time.time() - inizio < 1.5, "testi enormi: in un attimo", round(time.time() - inizio, 2))

print(f"\n{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
