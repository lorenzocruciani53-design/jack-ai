"""La freccia di Jack non lampeggia: chi disegna la cornice, mentre una mano scrive dove si trova, vede sempre la freccia intera
(27/12/2026: il file si svuotava prima di riempirsi, e ogni tanto la freccia spariva)."""
import os
import pathlib
import sys
import tempfile
import threading
import time

os.environ["JACK_PC_DATI"] = tempfile.mkdtemp(prefix="jack_frecce_")
os.environ.pop("JACK_SENZA_CORNICE", None)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import cornice  # noqa: E402

cornice._FRECCE = pathlib.Path(os.environ["JACK_PC_DATI"]) / "frecce.json"
QUATTRO = [{"x": n, "y": n, "colore": None, "etichetta": f"Sito {n}"} for n in range(4)]
cornice.frecce(QUATTRO, di="mani")
fine = time.time() + 4


def scrivi():
    while time.time() < fine:
        cornice.frecce(QUATTRO, di="mani")


fili = [threading.Thread(target=scrivi) for _ in range(2)]   # la mano che si muove e chi tiene accese le frecce
[f.start() for f in fili]
letture = sparite = 0
while time.time() < fine:
    letture += 1
    sparite += len(cornice._leggi_frecce()) != 4
[f.join() for f in fili]
bene = letture > 100 and not sparite
print("OK  " if bene else "FAIL", f"la freccia c'e' sempre: sparita {sparite} volte su {letture}")
cornice.frecce(None, di="mani")
resti = list(cornice._FRECCE.parent.glob("frecce*"))
print("OK  " if not resti else "FAIL", "finito il lavoro non resta niente", resti or "")
bene &= not resti
print("TUTTO OK" if bene else "CI SONO ERRORI")
sys.exit(0 if bene else 1)
