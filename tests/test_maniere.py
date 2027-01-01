"""La stessa cosa chiesta in venti modi da' la stessa cosa (app/maniere.py, 1/1/2027): prima ne partivano 239 su 400. Senza AI."""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import codice_qr, da_stampare, maniere, timer_detto  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:400])


MODI = ("mi fai {}?", "puoi farmi {}?", "mi prepari {}", "vorrei {}", "voglio {}", "creami {}", "mi serve {}", "avrei bisogno di {}", "ho bisogno di {}", "genera {}", "puoi creare {} per favore", "ciao Jack, mi fai {}? grazie", "mi potresti fare {}", "{}", "dammi {}", "stampami {}", "riesci a farmi {}?", "fai {}", "mi servirebbe {}", "sapresti farmi {}?")
for cosa in ("un sudoku difficile", "un cruciverba sugli animali", "un foglio a quadretti", "un calendario di marzo 2027", "un labirinto facile", "un foglio a righe", "20 moltiplicazioni con le soluzioni", "un buono regalo da 50 euro per Ada", "un cartello con scritto chiuso per ferie", "sei cartelle della tombola", "una griglia per la battaglia navale", "un pentagramma",
             "un codice a barre per 8001234567897", "un tabellone per un torneo a 8 squadre"):
    base = da_stampare.chiesto(f"fammi {cosa}")
    diversi = [m for m in MODI if da_stampare.chiesto(m.format(cosa)) != base]
    chk(f"venti modi, lo stesso foglio: {cosa}", base and not diversi, (base, [(m, da_stampare.chiesto(m.format(cosa))) for m in diversi[:3]]))
chk("timer", all(timer_detto.chiesto(m.format("un timer di 10 minuti")) == (10, "") for m in MODI if m != "stampami {}"), [m for m in MODI if timer_detto.chiesto(m.format("un timer di 10 minuti")) != (10, "")])
chk("QR", all((codice_qr.cosa_metterci(m.format("un codice qr per https://esempio.it")) or ("",))[0] == "https://esempio.it" for m in MODI), [m for m in MODI if (codice_qr.cosa_metterci(m.format("un codice qr per https://esempio.it")) or ("",))[0] != "https://esempio.it"])
for detto, atteso in (("mi potresti fare un cartello con scritto chiudere la porta, grazie", "fammi un cartello con scritto chiudere la porta, grazie"), ("avrei bisogno di un sudoku, grazie mille!", "fammi un sudoku"), ("fammi un sudoku", ""), ("come sta Ada?", ""), ("vorrei", ""), ("", ""), (None, "")):
    chk(f"liscia: {detto}", maniere.liscia(detto) == atteso, maniere.liscia(detto))
for detto in ("vorrei sapere come si fa un sudoku", "ho bisogno di una mano col cruciverba di oggi", "mi serve un foglio excel con le spese", "un calendario pieno di impegni mi aspetta", "vorrei un labirinto di siepi in giardino", "puoi spiegarmi il pentagramma?", "mi serve un cartello per il cantiere, quale legge lo chiede?"):
    chk(f"non e' un foglio: {detto}", da_stampare.chiesto(detto) is None, da_stampare.chiesto(detto))
for detto, scritta in (("mi fai un cartello con scritto chiuso per ferie? grazie", "Chiuso per ferie"), ("fammi un cartello con scritto hai spento la luce?", "Hai spento la luce?"), ("mi fai un cartello con scritto hai spento la luce?", "Hai spento la luce?"), ("fammi un cartello con scritto grazie", "Grazie")):
    r = da_stampare.chiesto(detto)
    chk(f"il cartello dice: {scritta}", r and r["scritta"] == scritta, r)
t0 = time.perf_counter()
for brutto in ("ciao " * 200, "mi puoi " * 100, "vorrei " * 120, "fammi un " * 1300, "? grazie " * 90, "un " * 36):
    maniere.liscia(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .3, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
