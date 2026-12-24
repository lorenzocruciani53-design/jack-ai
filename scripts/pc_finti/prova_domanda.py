"""«Jack ha bisogno di te» sopra lo schermo di un Windows vero (app/cornice_domanda.py, 24/12/2026): la cornice accesa, la domanda in
alto a destra, i clic. Sotto c'e' una finestra di prova che scrive quello che le arriva.

Gira SOLO sulle macchine usa e getta di GitHub (.github/workflows/pc-finti.yml): muove il mouse e accende la cornice.

    python scripts/pc_finti/prova_domanda.py x[-125|-768]   ->  uscita/esito.txt e le foto
"""
import atexit
import ctypes
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
from ctypes import wintypes as W

if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("Questa prova muove il mouse: gira solo sulle macchine di prova di GitHub.")
QUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parents[1]))
import prova_paint  # noqa: E402 - schermo grande, benvenuto di Windows
import segnala  # noqa: E402

if not os.environ.get("JACK_SCHERMO_PRONTO"):  # l'ingrandimento lo vedono solo i programmi aperti dopo: la prova riparte da capo
    prova_paint.senza_benvenuto()
    prova_paint.schermo_grande()
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", "-u", *sys.argv], env={**os.environ, "JACK_SCHERMO_PRONTO": "1"}))

DATI = pathlib.Path(tempfile.mkdtemp(prefix="jackdomanda"))
os.environ.update(JACK_PC_DATI=str(DATI), JACK_CORNICE_FOTOGRAFABILE="1")
os.environ.pop("JACK_SENZA_CORNICE", None)

import mss  # noqa: E402
import pyautogui  # noqa: E402
from PIL import Image  # noqa: E402

from app import cornice, pc_schermo, pc_strumenti  # noqa: E402
from app import cornice_domanda as cd  # noqa: E402

USCITA, u = prova_paint.USCITA, ctypes.windll.user32
pyautogui.FAILSAFE, pyautogui.PAUSE = False, 0
threading.Thread(target=prova_paint.senza_linux, daemon=True).start()   # «installa WSL», che si apre da sola a meta' prova e copre tutto
esiti = []
APERTI = []   # le finestre e le cornici accese da qui: alla fine si chiudono, anche se la prova si rompe
CORNICE = {"pid": 0}
ZITTO = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": open(USCITA / "cornice.txt", "a", encoding="utf-8")}


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:600]}"), flush=True)
    if not c:
        segnala.male(nome, extra)
    return bool(c)


PAROLE = {"testa": "Jack ha bisogno di te", "avanti": "Una domanda, intanto vado avanti", "generica": "Ho una domanda per te: aprila nella chat per rispondermi.",
          "lungo": "Qui non ci sta tutto: leggilo e decidi dalla chat.", "finto": "Vale solo un clic fatto a mano", "si": "Va bene",
          "no": "Va bene, non lo faccio", "consigliata": "Consigliata", "quante": "{} di {}"}
COMANDO = {"titolo": "Jack vuole eseguire un comando su Portatile", "testo": "winget upgrade --id Mozilla.Firefox --silent", "mono": True, "dove": "C:\\Lavoro\\sito",
           "perche": "Così il sito si apre con la versione nuova.", "rischio": "", "ferma": True, "parole": PAROLE,
           "pulsanti": [{"v": "si", "t": "Esegui", "stile": "primario"}, {"v": "no", "t": "No"}, {"v": "sempre", "t": "Sempre in questa chat"}]}
SCELTA = {"titolo": "Che qualità vuoi?", "ferma": False, "parole": PAROLE, "pulsanti": [
    {"v": "basso", "t": "Veloce", "n": "Un minuto, pennello grosso"}, {"v": "medio", "t": "Media", "n": "Tre minuti, si riconosce tutto"},
    {"v": "alto", "t": "Identica", "n": "Uguale alla foto, circa otto minuti", "stile": "consigliata"}]}

FINESTRA = '''
import ctypes, sys, tkinter
ctypes.windll.shcore.SetProcessDpiAwareness(2)
f = tkinter.Tk(); f.title("sotto"); f.configure(bg="#5c6e82")
f.geometry("%dx%d+0+0" % (f.winfo_screenwidth(), f.winfo_screenheight() - 60))
def segna(e):
    open(sys.argv[1], "a").write("%d %d\\n" % (e.x_root, e.y_root))
f.bind("<Button-1>", segna); f.lift(); f.focus_force(); f.mainloop()
'''


def foto(nome, zona=None):
    with mss.mss() as s:
        g = s.grab(zona or s.monitors[1])
    im = Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX")
    if nome:
        im.save(USCITA / nome)
    return im


def aspetta(cosa, secondi=6.0):
    fine = time.time() + secondi
    while time.time() < fine:
        if cosa():
            return True
        time.sleep(0.03)
    return bool(cosa())


class Domanda:
    """Una domanda al PC, come arriva dal server: resta aperta in un thread finche' non c'e' la risposta."""

    n = 0

    def __init__(self, dati):
        Domanda.n += 1
        self.id, self.esito, self.nata = f"prova-{Domanda.n}", None, time.time()
        self.carta = cd.Carta(DIS, cd.pulita({**dati, "id": self.id}), ALTEZZA - DIS.px(78))
        self.x0, self.y0 = LARGHEZZA - DIS.px(20) - self.carta.w, DIS.px(62)
        self.zona = {"left": self.x0, "top": self.y0, "width": self.carta.w, "height": self.carta.h}
        threading.Thread(target=lambda: setattr(self, "esito", pc_strumenti.esegui("schermo_chiede", {**dati, "id": self.id})), daemon=True).start()

    def dove(self, valore):
        x, y, w, h, _ = next(t for t in self.carta.tasti if t[4]["v"] == valore)
        return self.x0 + x + w // 2, self.y0 + y + h // 2

    def sopra(self, valore="si"):
        """La finestra che riceverebbe un clic su quel pulsante: e' della cornice?"""
        return processo_in(*self.dove(valore)) == CORNICE["pid"]

    def chiudi(self):
        pc_strumenti.esegui("schermo_chiede_via", {"id": self.id})
        return aspetta(lambda: self.esito is not None)


def finestra_in(x, y):
    u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [W.POINT], W.HWND
    return u.WindowFromPoint(W.POINT(int(x), int(y)))


def processo_in(x, y):
    pid = W.DWORD()
    u.GetWindowThreadProcessId(W.HWND(finestra_in(x, y)), ctypes.byref(pid))
    return pid.value


def arrivati():
    return len(CLIC.read_text().splitlines()) if CLIC.exists() else 0


def clicca(x, y):
    pyautogui.moveTo(x, y)
    time.sleep(0.12)
    pyautogui.mouseDown()
    time.sleep(0.06)
    pyautogui.mouseUp()


def tempo_di(processo):
    v = [W.FILETIME() for _ in range(4)]
    ctypes.windll.kernel32.GetProcessTimes(W.HANDLE(int(processo._handle)), *map(ctypes.byref, v))
    return sum((f.dwHighDateTime << 32 | f.dwLowDateTime) / 1e7 for f in v[2:])


def accendi(prova):
    """La cornice vera, o la stessa che accetta anche i clic di questa prova (che non ha una mano)."""
    cornice._segna(cornice._AZIONE, "clicca")
    cornice._AL_LAVORO[None] = time.time()
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", f"from app import cornice; cornice.main({prova})"], cwd=QUI.parents[1], **ZITTO)
    APERTI.append(p)
    CORNICE["pid"] = p.pid
    ver(aspetta(cd.accesa), "la cornice si accende")
    cornice.passo("Apro il programma")
    cornice.passo("Scrivo la lettera")
    time.sleep(1.2)
    return p


@atexit.register
def chiudi_tutto():
    for p in APERTI:
        p.kill()


pc_schermo.pixel_veri()
LARGHEZZA, ALTEZZA = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
DIS = cornice.Disegni(LARGHEZZA, ALTEZZA, max(1.0, u.GetDpiForSystem() / 96))
CLIC = DATI / "clic.txt"
SOTTO = subprocess.Popen([sys.executable, "-c", FINESTRA, str(CLIC)], **ZITTO)
APERTI.append(SOTTO)
time.sleep(2.5)
print("schermo", LARGHEZZA, ALTEZZA, "ingrandito", DIS.s, sys.getwindowsversion())

print("\n--- la cornice vera: i clic fatti da un programma non valgono")
p = accendi(False)
pyautogui.moveTo(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.3)
d = Domanda(COMANDO)
ver(aspetta(lambda: d.sopra()), "la domanda compare in alto a destra")
print(f"     dopo {time.time() - d.nata:.2f} s")
time.sleep(1.3)
foto("1_domanda.png")
prima = arrivati()
clicca(*d.dove("si"))
time.sleep(0.9)
foto("2_clic_finto.png", d.zona)
ver(d.esito is None and arrivati() == prima, "un clic simulato su «Esegui» non vale, e non finisce nella finestra sotto", (d.esito, arrivati(), prima))
h, (x, y) = finestra_in(*d.dove("si")), d.dove("si")
punto = (y - d.y0) << 16 | (x - d.x0)
for messaggio in (0x201, 0x202):
    u.PostMessageW(W.HWND(h), messaggio, 1, punto)
    time.sleep(0.05)
    u.SendMessageTimeoutW(W.HWND(h), messaggio, 1, punto, 2, 1000, ctypes.byref(W.DWORD()))
time.sleep(0.6)
ver(d.esito is None, "nemmeno uno mandato di nascosto alla finestra", d.esito)
cornice.muove(True)
time.sleep(2.6)   # finito di leggere: il mouse non e' piu' dell'utente
ver(not d.sopra(), "se intanto Jack muove il mouse per un altro lavoro, i suoi clic passano sotto")
cornice.muove(False)
ver(aspetta(lambda: d.sopra(), 1), "quando ha finito si puo' toccare di nuovo")
prima = tempo_di(p)
time.sleep(4)
uso = (tempo_di(p) - prima) / 4 * 100
print(f"     la cornice con la domanda aperta usa il {uso:.0f}% di un processore")
ver(d.chiudi() and not d.esito.get("scelta"), "risposto dalla chat: si chiude", d.esito)
ver(aspetta(lambda: not d.sopra(), 2), "e dallo schermo se ne va")
time.sleep(0.6)
foto("3_dopo.png")
prima = tempo_di(p)
time.sleep(4)
print(f"     senza domanda usa il {(tempo_di(p) - prima) / 4 * 100:.0f}%")

d = Domanda(COMANDO)
aspetta(lambda: d.sopra())
uia = pathlib.Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "AutoHotkey" / "v2" / "AutoHotkey64_UIA.exe"
if uia.exists():
    # Un programma firmato con «accesso all'interfaccia»: Windows da' i suoi clic per veri, come quelli di un mouse.
    x, y = d.dove("si")
    copione = DATI / "clic.ahk"
    copione.write_text(f'CoordMode "Mouse", "Screen"\nSendMode "Event"\nMouseMove {x}, {y}, 5\nSleep 400\nClick "Down"\nSleep 80\nClick "Up"\nSleep 300\n', encoding="utf-8")
    time.sleep(1)
    ctypes.windll.shell32.ShellExecuteW(None, "open", str(uia), f'"{copione}"', None, 1)
    ver(aspetta(lambda: d.esito is not None, 8) and d.esito.get("scelta") == "si", "un clic che Windows da' per vero invece vale", d.esito)
else:
    print("     (manca il programma per provare un clic che Windows da' per vero)")
    d.chiudi()
time.sleep(1.5)

print("\n--- «Ferma Jack» con una domanda aperta: e' un no")
cornice._segna(cornice._AZIONE, "clicca")
d = Domanda(COMANDO)
aspetta(lambda: d.sopra())
time.sleep(1.2)
bottone = DIS.bottone(False)
clicca(LARGHEZZA // 2, ALTEZZA - bottone.height - DIS.px(70) + bottone.height // 2)
ver(aspetta(lambda: d.esito is not None, 3) and d.esito.get("scelta") == "no", "la risposta e' no", d.esito)
ver(aspetta(lambda: p.poll() is not None, 6), "e la cornice se ne va")
cornice._FERMA.unlink(missing_ok=True)

print("\n--- i pulsanti, con una cornice che accetta i clic della prova")
p = accendi(True)
pyautogui.moveTo(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.3)
d = Domanda(COMANDO)
fermi, inizio = [], time.time()
while time.time() - inizio < 2.2:   # come si apre, un fotogramma dopo l'altro
    fermi.append((time.time() - inizio, foto("", d.zona)))
prima_vista = next((i for i, (_, im) in enumerate(fermi) if im.getpixel((d.carta.w // 2, d.carta.h - DIS.px(8)))[2] < 70), len(fermi) - 1)
print(f"     aperta dopo {fermi[prima_vista][0]:.2f} s, {len(fermi)} foto")
scelti = fermi[max(0, prima_vista - 8):prima_vista + 14:2][:10]
striscia = Image.new("RGB", (sum(im.width for _, im in scelti[:5]) + 40, scelti[0][1].height * 2 + 10))
for i, (_, im) in enumerate(scelti):
    striscia.paste(im, ((i % 5) * (im.width + 10), (i // 5) * (im.height + 10)))
striscia.save(USCITA / "4_si_apre.png")
pyautogui.moveTo(*d.dove("sempre"))
time.sleep(0.4)
foto("5_mouse_sopra.png", d.zona)
ver(cd.sotto_il_mouse(), "col mouse sulla domanda il cursore resta tuo")
clicca(*d.dove("si"))
ver(aspetta(lambda: d.esito is not None, 2) and d.esito.get("scelta") == "si", "toccato «Esegui»: Jack ha il permesso", d.esito)
foto("6_risposto.png", d.zona)
ver(aspetta(lambda: not d.sopra(), 3), "poi si richiude da sola")

due = [Domanda(COMANDO)]
aspetta(lambda: due[0].sopra())
due.append(Domanda({**COMANDO, "testo": "Remove-Item -Recurse C:\\Lavoro\\vecchio", "rischio": "Comando pericoloso: può cancellare o cambiare molte cose.",
                    "pulsanti": [{"v": "si", "t": "Esegui", "stile": "pericolo"}, {"v": "no", "t": "No"}]}))
time.sleep(1.2)
clicca(*due[0].dove("no"))
ver(aspetta(lambda: due[0].esito is not None, 2) and due[0].esito.get("scelta") == "no" and due[1].esito is None, "due domande: una alla volta, la piu' vecchia prima", [x.esito for x in due])
time.sleep(2.6)
foto("7_seconda.png")
clicca(*due[1].dove("si"))
ver(aspetta(lambda: due[1].esito is not None, 2) and due[1].esito.get("scelta") == "si", "poi l'altra", due[1].esito)
time.sleep(1.5)

print("\n--- una scelta mentre Jack va avanti a disegnare")
pyautogui.moveTo(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.3)
d = Domanda(SCELTA)
time.sleep(2)
foto("8_scelta.png")
cornice.muove(True)
time.sleep(0.2)
prima = arrivati()
u.SetCursorPos(*d.dove("medio"))
time.sleep(0.05)
pyautogui.mouseDown()
pyautogui.mouseUp()
time.sleep(0.4)
ver(d.esito is None and arrivati() == prima + 1, "i tratti di Jack passano sotto la domanda", (d.esito, arrivati(), prima))
cornice.muove(False)
cornice.pausa(2.0)     # l'utente ha preso il mouse: lo dice mano.aspetta
ver(aspetta(lambda: d.sopra("medio"), 2), "preso il mouse, si puo' toccare")
clicca(*d.dove("medio"))
ver(aspetta(lambda: d.esito is not None, 2) and d.esito.get("scelta") == "medio", "e la scelta arriva", d.esito)
cornice.pausa(0)
time.sleep(1.5)

d = Domanda(COMANDO)
aspetta(lambda: d.sopra())
cd.via_tutte()
ver(aspetta(lambda: d.esito is not None and not d.sopra(), 3), "collegamento caduto: si toglie", d.esito)
cornice.fine()
ver(aspetta(lambda: p.poll() is not None, 8), "finito il lavoro la cornice se ne va, senza errori", p.poll())
ver(p.poll() == 0, "uscita pulita", p.poll())
print(f"\n{sum(esiti)} su {len(esiti)} a posto")
sys.exit(0 if all(esiti) else 1)
