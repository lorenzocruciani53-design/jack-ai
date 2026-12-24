"""La scheda di Jack in alto a destra su un Windows vero (app/cornice.py, cornice_scheda.py, cornice_domanda.py, 24/12/2026): cosa sta
facendo, il pulsante che lo ferma, la domanda in cui si apre, i clic che valgono e quelli che passano sotto. Dietro c'e' una finestra di
prova che scrive quello che le arriva.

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
from PIL import Image, ImageChops  # noqa: E402

from app import cornice, cornice_scheda, pc_schermo, pc_strumenti  # noqa: E402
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
COMANDO = {"titolo": "Aggiorno Firefox sul Portatile?", "testo": "winget upgrade --id Mozilla.Firefox --silent", "mono": True, "dove": "C:\\Lavoro\\sito",
           "perche": "Così il sito si apre con la versione nuova.", "rischio": "", "ferma": True, "parole": PAROLE,
           "pulsanti": [{"v": "si", "t": "Aggiorna", "stile": "primario"}, {"v": "no", "t": "No"}, {"v": "sempre", "t": "Sempre in questa chat"}]}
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
        self.carta = cd.Carta(DIS, cd.pulita({**dati, "id": self.id}), ALTEZZA - DIS.px(cornice.SU) - DIS.px(16))   # la stessa di cornice.main
        self.x0, self.y0 = X0, Y0
        threading.Thread(target=lambda: setattr(self, "esito", pc_strumenti.esegui("schermo_chiede", {**dati, "id": self.id})), daemon=True).start()

    @property
    def zona(self):
        return zona(self.carta.h)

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


def zona(alta=None, intorno=0):
    """Il pezzo di schermo dove sta la scheda; intorno: anche un po' di quello che c'e' dietro, con l'ombra."""
    alta = DIS.px(cornice_scheda.ALTA) if alta is None else alta
    sinistra, sopra = X0 - DIS.px(intorno), max(0, Y0 - DIS.px(intorno))
    return {"left": sinistra, "top": sopra, "width": min(LARGHEZZA, X0 + DIS.px(cornice_scheda.LARGA + intorno)) - sinistra,
            "height": min(ALTEZZA, Y0 + alta + DIS.px(intorno)) - sopra}


def sulla_scheda(x=150, y=44):
    """Un punto della scheda (in pixel al 100%): chi riceverebbe un clic li', la scheda o quello che c'e' sotto?"""
    return processo_in(X0 + DIS.px(x), Y0 + DIS.px(y)) == CORNICE["pid"]


def muovi(x, y, secondi=0.35):
    """Come una mano: il mouse che va da qui a li'."""
    pyautogui.moveTo(int(x), int(y), duration=secondi)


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


def accendi(prova, nascosta=False):
    """La cornice vera, o la stessa che accetta anche i clic di questa prova (che non ha una mano). nascosta: come a casa di chi usa Jack, dove
    nelle foto dello schermo non compare."""
    cornice._segna(cornice._AZIONE, "clicca")
    cornice._AL_LAVORO[None] = time.time()
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", f"from app import cornice; cornice.main({prova})"], cwd=QUI.parents[1],
                         env={k: v for k, v in os.environ.items() if not (nascosta and k == "JACK_CORNICE_FOTOGRAFABILE")}, **ZITTO)
    APERTI.append(p)
    CORNICE["pid"] = p.pid
    ver(aspetta(cd.accesa), "la scheda si accende")
    cornice.esito(cornice.passo("Apro Word"), 1)
    cornice.passo("Scrivo la lettera")
    time.sleep(1.2)
    return p


def usa(p, secondi=4):
    """Quanto processore usa la scheda, in percentuale di uno."""
    prima = tempo_di(p)
    time.sleep(secondi)
    return (tempo_di(p) - prima) / secondi * 100


@atexit.register
def chiudi_tutto():
    for p in APERTI:
        p.kill()


pc_schermo.pixel_veri()
LARGHEZZA, ALTEZZA = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
DIS = cornice.Disegni(LARGHEZZA, ALTEZZA, max(1.0, u.GetDpiForSystem() / 96))
X0, Y0 = LARGHEZZA - DIS.px(16) - DIS.px(cornice_scheda.LARGA), DIS.px(cornice.SU)
FERMA = X0 + DIS.px(cornice_scheda.FERMA[0]), Y0 + DIS.px(cornice_scheda.FERMA[1])   # il centro del pulsante
CLIC = DATI / "clic.txt"
SOTTO = subprocess.Popen([sys.executable, "-c", FINESTRA, str(CLIC)], **ZITTO)
APERTI.append(SOTTO)
time.sleep(2.5)
print("schermo", LARGHEZZA, ALTEZZA, "ingrandito", DIS.s, sys.getwindowsversion())

print("\n--- nelle foto dello schermo che guarda Jack la scheda non c'e'")
muovi(LARGHEZZA // 3, ALTEZZA // 2)
vuoto = foto("", zona(intorno=40))
p = accendi(False, nascosta=True)
diversi = ImageChops.difference(foto("", zona(intorno=40)), vuoto).getbbox()
ver(diversi is None, "si vede il programma che c'e' sotto, come se lei non ci fosse", diversi)
cornice.fine()
ver(aspetta(lambda: p.poll() is not None, 8), "e poi se ne va", p.poll())

print("\n--- la scheda da sola: cosa sta facendo")
p = accendi(False)
foto("00_comincia.png", zona(intorno=24))
time.sleep(3)
foto("01_lavora.png")
foto("02_scheda.png", zona(intorno=24))
ver(not sulla_scheda(), "finche' il mouse non lo prendi tu, i clic passano sotto la scheda: li' Jack deve poter lavorare")
cornice.muove(True)
for x, y in ((.40, .42), (.46, .50), (.52, .55)):
    u.SetCursorPos(int(LARGHEZZA * x), int(ALTEZZA * y))
    time.sleep(0.25)
x, y = int(LARGHEZZA * .52), int(ALTEZZA * .55)
foto("03_puntatore.png", {"left": x - DIS.px(90), "top": y - DIS.px(70), "width": DIS.px(180), "height": DIS.px(140)})
prima = arrivati()
u.SetCursorPos(X0 + DIS.px(150), Y0 + DIS.px(44))
time.sleep(0.05)
cornice.clicco()
pyautogui.mouseDown()
pyautogui.mouseUp()
time.sleep(0.4)
ver(arrivati() == prima + 1, "un clic di Jack dove sta la scheda arriva alla finestra sotto", (arrivati(), prima))
u.SetCursorPos(*FERMA)
time.sleep(0.05)
cornice.clicco()
pyautogui.mouseDown()
pyautogui.mouseUp()
time.sleep(1.2)
ver(p.poll() is None and not cornice.fermato(), "e se capita sul pulsante non si ferma da solo", p.poll())
cornice.premo_esc()
pyautogui.press("esc")
time.sleep(1.2)
ver(p.poll() is None and not cornice.fermato(), "nemmeno con l'Esc che preme lui per chiudere un menu", p.poll())
cornice.muove(False)
muovi(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.6)
for frase, com_e in (("Clicco «Salva»", 1), ("Guardo lo schermo", 1), ("Scrivo «preventivo»", 2), ("Leggo i pulsanti", 1)):
    cornice.esito(cornice.passo(frase), com_e)
cornice.passo("Clicco «Invia a tutti»")
cornice._segna(cornice._AZIONE, "clicca")
muovi(X0 + DIS.px(120), Y0 + DIS.px(50))
ver(aspetta(sulla_scheda, 1), "portandoci sopra il mouse la scheda si puo' toccare")
time.sleep(1.4)
foto("04_elenco.png", zona(DIS.px(cornice_scheda.ALTA) + DIS.px(150), 24))
muovi(*FERMA)
time.sleep(0.5)
foto("05_sul_pulsante.png", zona(intorno=24))
muovi(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.6)
cornice.pausa(3.0)
time.sleep(0.5)
cornice.pausa(2.6)
time.sleep(0.4)
foto("06_mouse_tuo.png", zona(intorno=24))
cornice.pausa(0)
time.sleep(0.8)
print(f"     la scheda, mentre lavora, usa il {usa(p):.0f}% di un processore")

print("\n--- la domanda: i clic fatti da un programma non valgono")
d = Domanda(COMANDO)
ver(aspetta(lambda: d.sopra()), "la scheda si apre e diventa la domanda")
print(f"     dopo {time.time() - d.nata:.2f} s")
time.sleep(1.3)
foto("11_domanda.png")
foto("12_domanda.png", zona(d.carta.h, 24))
prima = arrivati()
clicca(*d.dove("si"))
time.sleep(0.9)
d.carta.clic_finto()   # la scheda dice perche' non vale: i pulsanti scendono di una riga, anche in questa copia
foto("13_clic_finto.png", d.zona)
ver(d.esito is None and arrivati() == prima, "un clic simulato su «Aggiorna» non vale, e non finisce nella finestra sotto", (d.esito, arrivati(), prima))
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
print(f"     con la domanda aperta usa il {usa(p):.0f}% di un processore")
ver(d.chiudi() and not d.esito.get("scelta"), "risposto dalla chat: si chiude", d.esito)
ver(aspetta(lambda: not d.sopra(), 2), "e la scheda torna piccola")
time.sleep(0.6)
foto("14_dopo.png")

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

print("\n--- il pulsante che ferma, con una domanda aperta: e' un no")
cornice._segna(cornice._AZIONE, "clicca")
d = Domanda(COMANDO)
aspetta(lambda: d.sopra())
time.sleep(1.2)
clicca(*FERMA)
ver(aspetta(lambda: d.esito is not None, 3) and d.esito.get("scelta") == "no", "la risposta e' no", d.esito)
ver(cornice.fermato(), "Jack e' fermo")
time.sleep(0.5)
foto("15_fermato.png", zona(intorno=24))
ver(aspetta(lambda: p.poll() is not None, 6), "e la scheda se ne va")
cornice._FERMA.unlink(missing_ok=True)

print("\n--- i pulsanti, con una cornice che accetta i clic della prova")
p = accendi(True)
pyautogui.moveTo(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.3)
d = Domanda(COMANDO)
fermi, inizio = [], time.time()
while time.time() - inizio < 2.2:   # come si apre, un fotogramma dopo l'altro
    fermi.append((time.time() - inizio, foto("", d.zona)))
prima_vista = next((i for i, (_, im) in enumerate(fermi) if min(im.getpixel((d.carta.w // 2, d.carta.h - DIS.px(4)))) > 235), len(fermi) - 1)
print(f"     aperta dopo {fermi[prima_vista][0]:.2f} s, {len(fermi)} foto")
scelti = fermi[max(0, prima_vista - 8):prima_vista + 14:2][:10]
striscia = Image.new("RGB", (sum(im.width for _, im in scelti[:5]) + 40, scelti[0][1].height * 2 + 10))
for i, (_, im) in enumerate(scelti):
    striscia.paste(im, ((i % 5) * (im.width + 10), (i // 5) * (im.height + 10)))
striscia.save(USCITA / "16_si_apre.png")
pyautogui.moveTo(*d.dove("sempre"))
time.sleep(0.4)
foto("17_mouse_sopra.png", d.zona)
ver(cd.sotto_il_mouse(), "col mouse sulla domanda il cursore resta tuo")
clicca(*d.dove("si"))
ver(aspetta(lambda: d.esito is not None, 2) and d.esito.get("scelta") == "si", "toccato «Aggiorna»: Jack ha il permesso", d.esito)
foto("18_risposto.png", d.zona)
ver(aspetta(lambda: not d.sopra(), 3), "poi si richiude da sola")

due = [Domanda(COMANDO)]
aspetta(lambda: due[0].sopra())
due.append(Domanda({**COMANDO, "titolo": "Elimino la cartella «vecchio» dal Portatile?", "testo": "Remove-Item -Recurse C:\\Lavoro\\vecchio",
                    "rischio": "Non va nel Cestino: poi non si può recuperare.", "pulsanti": [{"v": "si", "t": "Elimina", "stile": "pericolo"}, {"v": "no", "t": "No"}]}))
time.sleep(1.2)
clicca(*due[0].dove("no"))
ver(aspetta(lambda: due[0].esito is not None, 2) and due[0].esito.get("scelta") == "no" and due[1].esito is None, "due domande: una alla volta, la piu' vecchia prima", [x.esito for x in due])
time.sleep(2.6)
foto("19_seconda.png")
clicca(*due[1].dove("si"))
ver(aspetta(lambda: due[1].esito is not None, 2) and due[1].esito.get("scelta") == "si", "poi l'altra", due[1].esito)
time.sleep(1.5)

print("\n--- una scelta mentre Jack va avanti a disegnare")
cornice.passo("Disegno in Paint")
cornice.passo("Dipingo i particolari: 42%, manca circa un minuto", 3)
pyautogui.moveTo(LARGHEZZA // 3, ALTEZZA // 2)
time.sleep(2.3)
d = Domanda(SCELTA)
time.sleep(2)
foto("20_scelta.png")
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
time.sleep(1)
foto("21_disegno.png", zona(intorno=24))
cornice.fine()
time.sleep(2.2)
foto("22_finito.png", zona(intorno=24))
ver(aspetta(lambda: p.poll() is not None, 8), "finito il lavoro la scheda se ne va, senza errori", p.poll())
ver(p.poll() == 0, "uscita pulita", p.poll())
print(f"\n{sum(esiti)} su {len(esiti)} a posto")
sys.exit(0 if all(esiti) else 1)
