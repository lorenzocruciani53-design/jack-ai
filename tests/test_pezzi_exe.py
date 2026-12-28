"""Jack.exe legge i suoi pezzi anche dopo che l'aggiornamento ha cambiato il file (28/12/2026: da li' il browser del pannello non partiva piu', e Jack apriva Chrome). Solo su Windows; altrove passa."""
from __future__ import annotations

import os
import pathlib
import sys

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
import tempfile  # noqa: E402
import threading  # noqa: E402

sys.path.insert(0, str(RADICE / "desktop"))
import pezzi  # noqa: E402

fatte = giuste = 0


def ver(ok, che, visto=""):
    global fatte, giuste
    fatte += 1
    giuste += bool(ok)
    if not ok:
        print("FAIL", che, "\n     visto:", str(visto)[:900])


ver(pezzi.tieni() is False, "dal codice non serve, e non tocca niente")
if os.name == "nt":
    with tempfile.TemporaryDirectory(prefix="jack-pezzi-") as dove:
        mio, vecchio = os.path.join(dove, "Jack.exe"), os.path.join(dove, "Jack.vecchio.exe")
        with open(mio, "wb") as f:
            f.write(b"PRIMA" * 100)
        turno = pezzi._Turno(pezzi._apri(mio))
        os.replace(mio, vecchio)   # quello che fa l'aggiornamento
        with open(mio, "wb") as f:
            f.write(b"DOPO!" * 100)
        with turno as f:
            f.seek(5)
            ver(f.read(5) == b"PRIMA", "si legge ancora quello di prima")
        os.remove(vecchio)
        with turno as f:
            f.seek(0)
            ver(f.read(5) == b"PRIMA", "anche cancellato")
        visti = []

        def leggi(n):
            for _ in range(50):
                with turno as f:
                    f.seek(n * 5)
                    visti.append(f.read(5))
        fili = [threading.Thread(target=leggi, args=(n,)) for n in range(4)]
        [t.start() for t in fili]
        [t.join(10) for t in fili]
        ver(len(visti) == 200 and set(visti) == {b"PRIMA"}, "in tanti, uno alla volta", set(visti))
        turno.file.close()
        try:
            pezzi._apri(os.path.join(dove, "non-c-e.exe"))
            ver(False, "un file che non c'e'")
        except OSError:
            ver(True, "")

print(f"{giuste}/{fatte}")
sys.exit(giuste != fatte)
