"""La freccia di Jack nel pannello resta sullo schermo mentre l'utente muove il suo mouse, e il mouse non si sposta da solo (26/12/2026). Windows vero.
Gira SOLO sulle macchine usa e getta di GitHub: muove il mouse e accende la cornice."""
import ctypes, os, pathlib, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("Solo sulle macchine di GitHub: qui muoverebbe il mouse di chi lavora.")
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(prefix="jackfreccia"), JACK_CORNICE_FOTOGRAFABILE="1")
os.environ.pop("JACK_SENZA_CORNICE", None)
import mss
from PIL import Image
from app import cornice

u = ctypes.windll.user32
u.SetProcessDPIAware()
USCITA = pathlib.Path("uscita")
USCITA.mkdir(exist_ok=True)
esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f" -> {extra}"), flush=True)
    print(f"::{'notice' if c else 'error'}::{nome} {extra}", flush=True)


X, Y = 500, 420
colore = tuple(int(cornice.COLORI_MANI[0].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def quanti(nome=""):
    """Punti del colore della freccia di Jack attorno al suo posto."""
    with mss.mss() as s:
        f = s.grab({"left": X - 60, "top": Y - 60, "width": 240, "height": 160})
    im = Image.frombytes("RGB", f.size, f.rgb)
    if nome:
        im.save(USCITA / f"{nome}.png")
    return sum(all(abs(a - b) < 40 for a, b in zip(p, colore)) for p in im.getdata())


u.SetCursorPos(900, 650)
prima = quanti("prima")
cornice._segna(cornice._AZIONE, "pannello")
cornice._AL_LAVORO[None] = time.time()
p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", "from app import cornice; cornice.main()"], stdin=subprocess.DEVNULL)
tieni = True


def lavora():
    while tieni:
        cornice._segna(cornice._AZIONE, "pannello")
        cornice.frecce([{"x": X, "y": Y, "colore": cornice.COLORI_MANI[0], "etichetta": "Jack"}])
        time.sleep(0.4)


threading.Thread(target=lavora, daemon=True).start()
fine = time.time() + 20
while quanti() < prima + 40 and time.time() < fine:
    time.sleep(0.1)
ferma = quanti("ferma")
ver(ferma > prima + 40, "la freccia di Jack si vede", (prima, ferma))
minimi, spostato = [], 0
import ctypes.wintypes as W  # noqa: E402
punto = W.POINT()
t0, i = time.time(), 0
while time.time() - t0 < 4:   # quattro secondi di mouse che gira, lontano dalla freccia
    i += 1
    qui = 760 + (i * 23) % 200, 100 + (i * 17) % 400   # lo schermo e' 1024x768
    u.SetCursorPos(*qui)
    time.sleep(0.03)
    u.GetCursorPos(ctypes.byref(punto))
    spostato += (punto.x, punto.y) != qui
    minimi.append(quanti("mentre_muovo" if i == 40 else ""))
ver(min(minimi) > prima + (ferma - prima) * 0.8, "resta tutta mentre muovo il mouse", (ferma, min(minimi), len(minimi)))
ver(spostato == 0, "e il mouse resta dove lo metto io", spostato)
tieni = False
time.sleep(0.6)
cornice.frecce(None)
fine = time.time() + 5
while quanti() > prima + 20 and time.time() < fine:
    time.sleep(0.1)
ver(quanti("dopo") <= prima + 20, "finito il lavoro se ne va", quanti())
p.kill()
sys.exit(not all(esiti))
