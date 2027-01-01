"""«Uno più difficile», «fanne 30», «e farfalla?», «e alle otto?»: la richiesta intera, ripresa da quella di prima (app/conto_di_seguito.py, 1/1/2027). Senza AI."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import conto_di_seguito as G  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


def storia(*dette):
    return [m for d in dette for m in ({"role": "user", "content": d}, {"role": "assistant", "content": "Ecco."})]


for prima, poi, atteso in (("quanti ml sono 2 cucchiai?", "e due cucchiaini?", "quanti ml sono 2 cucchiaini"), ("quanto manca alle cinque e mezza", "e alle otto?", "quanto manca alle 8"), ("quanto manca alle cinque", "e alle otto e mezza?", "quanto manca alle 8 e mezza"), ("lunedì prossimo che giorno è?", "e venerdì?", "venerdì prossimo che giorno è"),
                           ("dividi in sillabe: aquilone", "e farfalla?", "dividi in sillabe: farfalla"), ("converti #ff8800 in rgb", "e #00ff00?", "converti #00ff00 in rgb"), ("quante esse ci sono in sasso", "e in ossessione?", "quante esse ci sono in ossessione"),
                           ("20 sigarette al giorno a 6 euro il pacchetto, quanto spendo in un anno?", "e 10 al giorno?", "10 sigarette al giorno a 6 euro il pacchetto, quanto spendo in un anno"), ("abbonamento 9,99 al mese o 89 all'anno, cosa conviene?", "e se fosse 79 all'anno?", "abbonamento 9,99 al mese o 79 all'anno, cosa conviene"),
                           ("se dormo alle 23:30 e mi sveglio alle 6:45 quanto ho dormito?", "e se mi sveglio alle 7:30?", "se dormo alle 23:30 e mi sveglio alle 7:30 quanto ho dormito"), ("ricetta per 4 con 320 g di pasta, per 7 quanta?", "e per 9?", "ricetta per 4 con 320 g di pasta, per 9 quanta"),
                           ("genera una password di 16 caratteri", "più lunga", "genera una password di 24 caratteri"), ("fammi un sudoku facile", "uno più difficile", "fammi un sudoku difficile"), ("fammi un sudoku facile", "un altro", "fammi un sudoku facile"), ("fammi un sudoku", "fanne un altro", "fammi un sudoku"),
                           ("fammi un foglio a quadretti", "fallo da 1 cm", "fammi un foglio a quadretti da 1 cm"), ("fammi un foglio a quadretti", "no, a righe", "fammi un foglio a righe"), ("fammi un labirinto da stampare", "più difficile", "fammi un labirinto da stampare difficile"),
                           ("20 moltiplicazioni a due cifre da stampare", "fanne 30", "30 moltiplicazioni a due cifre da stampare"), ("20 moltiplicazioni da stampare", "adesso le divisioni", "20 divisioni da stampare"), ("crea un buono regalo da 50 euro", "fallo da 100", "crea un buono regalo da 100 euro"),
                           ("fammi un cruciverba sugli animali", "fanne uno sui fiori", "fammi un cruciverba sui fiori")):
    r = G.conto(poi, storia(prima))
    chk(f"{prima[:40]} | {poi}", r == atteso, r)
r = G.conto("un altro", storia("fammi un sudoku facile", "più difficile"))
chk("tre messaggi in fila", r == "fammi un sudoku difficile", r)
for prima, poi in ((("fammi un sudoku", "che tempo fa a Roma?"), "un altro"), (("fammi un sudoku",), "bello, grazie"), (("fammi un sudoku",), "come si risolve?"), (("fammi un foglio a righe",), "con i fiori sul bordo"), (("fammi un labirinto da stampare",), "a forma di cuore"), (("consigliami un film",), "un altro"),
                   (("fammi un sudoku",), "quanto è difficile?"), (("quanti ml sono 2 cucchiai?",), "e due mele?"), (("dividi in sillabe: aquilone",), "e grazie di tutto"), (("fammi un cruciverba sugli animali",), "sui cruciverba sei bravo"), ((), "un altro"), (("fammi un buono regalo da 50 euro",), "quanto costa stamparlo?")):
    r = G.conto(poi, storia(*prima))
    chk(f"resta com'e': {prima} | {poi}", r == poi, r)
t0 = time.perf_counter()
for poi in ("fanne " * 11, "e " * 34, "più " * 17, "1" * 69, "e alle 7:30 " * 5):
    G.conto(poi, storia(*["fammi un sudoku facile"] * 6))
chk("veloce", time.perf_counter() - t0 < .5, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
