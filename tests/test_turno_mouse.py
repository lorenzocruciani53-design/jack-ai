"""Il turno del mouse (21/12): due lavori di Jack che arrivano insieme allo stesso PC non muovono mai mouse e tastiera
nello stesso momento; chi arriva dopo aspetta; se aspetta troppo riceve un errore chiaro; guardare lo schermo e
«Ferma» non aspettano il turno. Niente mouse vero: le azioni sono finte."""
import os, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(), JACK_SENZA_CORNICE="1")
from app import cornice, pc_schermo

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


dentro = []
sovrapposti = []


def finta(a):
    dentro.append(a["chi"])
    if len(dentro) > 1:
        sovrapposti.append(tuple(dentro))
    time.sleep(0.3)
    dentro.remove(a["chi"])
    return f"fatto {a['chi']}"


pc_schermo._AZIONI_JACK["clicca"] = finta
cornice.nuova_richiesta()

esiti = {}


def lavora(chi):
    esiti[chi] = pc_schermo.esegui("schermo_clicca", {"chi": chi, "x": 1, "y": 1})


fili = [threading.Thread(target=lavora, args=(c,)) for c in ("a", "b", "c")]
inizio = time.time()
for f in fili:
    f.start()
for f in fili:
    f.join()
ver(not sovrapposti, "mai due lavori insieme sul mouse", sovrapposti)
ver(all(e.get("ok") for e in esiti.values()), "tutti e tre fatti, uno dopo l'altro", esiti)
ver(time.time() - inizio >= 0.85, "in fila (tre volte 0,3 s)", time.time() - inizio)

# Chi aspetta troppo: errore chiaro, il mouse resta a chi lo usa
pc_schermo.ATTESA_TURNO = 0.2
lungo = threading.Thread(target=lambda: pc_schermo.esegui("schermo_clicca", {"chi": "lungo", "x": 1, "y": 1}))
pc_schermo._AZIONI_JACK["clicca"] = lambda a: (time.sleep(0.8), "fatto")[1]
lungo.start()
time.sleep(0.1)
e = pc_schermo.esegui("schermo_clicca", {"chi": "dopo", "x": 1, "y": 1})
ver(not e.get("ok") and "occupati da un altro lavoro" in e.get("errore", ""), "chi aspetta troppo lo sa", e)

# Ferma e la finestra davanti non aspettano il turno
t = time.time()
ver(pc_schermo.esegui("schermo_ferma", {}).get("ok") and time.time() - t < 0.1, "«Ferma» passa subito")
lungo.join()
ver(not pc_schermo._TURNO.locked(), "a lavoro finito il turno e' libero")

# Un errore dentro l'azione non lascia il turno preso
pc_schermo.ATTESA_TURNO = 1
cornice.nuova_richiesta()


def rotta(a):
    raise RuntimeError("rotto")


pc_schermo._AZIONI_JACK["clicca"] = rotta
pc_schermo.esegui("schermo_clicca", {"x": 1, "y": 1})
ver(not pc_schermo._TURNO.locked(), "anche dopo un errore il turno e' libero")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
