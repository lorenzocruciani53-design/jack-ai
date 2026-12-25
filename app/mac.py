"""Jack usa il Mac: mouse, tastiera, finestre, app e pulsanti veri, come su Windows.

Gira SUL Mac dell'utente (dentro Jack.app), chiamato da app/pc_schermo.py, app/mano.py, app/elementi.py e
app/dove_app.py solo quando il sistema e' macOS. Su Windows questo file si carica ma non tocca niente: i
componenti del Mac (Quartz e ApplicationServices di pyobjc) si importano solo dentro le funzioni.

- Mouse e tastiera: eventi di Quartz (CGEvent). Se Quartz manca: «cliclick» se c'e', se no osascript.
- Il testo (anche «perché», emoji) si batte come caratteri Unicode, indipendente dalla tastiera italiana o
  americana; i testi su piu' righe si incollano (pbcopy + cmd+v) e poi si rimettono gli appunti di prima.
- Le combinazioni pensate per Windows diventano quelle del Mac (vedi combinazione()).
- Finestre aperte: CGWindowListCopyWindowInfo; metterne una davanti: osascript (System Events).
- Pulsanti e campi della finestra davanti: l'accessibilita' del Mac (AXUIElement), nella stessa forma di
  Windows ({"n", "t", "x", "y", "p", "v", "c"}), cosi' pc_clicca_elemento funziona uguale.

Permessi (Impostazioni di Sistema > Privacy e sicurezza): «Accessibilita'» per mouse, tastiera e pulsanti,
«Registrazione schermo» per vedere lo schermo e i titoli delle finestre. Senza, Jack lo dice in chiaro.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse

from . import programmi

SU_MAC = sys.platform == "darwin"   # le prove lo mettono a True per far finta di essere su un Mac

PERMESSO_ACCESSIBILITA = (
    "Sul Mac Jack non ha ancora il permesso di usare mouse e tastiera: apri Impostazioni di Sistema > Privacy e "
    "sicurezza > Accessibilita', attiva «Jack» (se c'e' gia', toglilo e rimettilo) e riapri Jack. Intanto posso "
    "lavorare su file e comandi.")
PERMESSO_SCHERMO = (
    "Sul Mac Jack non ha ancora il permesso di vedere lo schermo: apri Impostazioni di Sistema > Privacy e "
    "sicurezza > Registrazione schermo (o «Registrazione schermo e audio di sistema»), attiva «Jack» e riapri Jack.")
_UTF8 = {**os.environ, "LANG": "it_IT.UTF-8", "LC_CTYPE": "UTF-8"}


class ErroreMac(Exception):
    """Un problema da dire all'utente cosi' com'e' (in italiano, con il permesso da dare)."""


class FailSafeException(Exception):
    """Mouse nell'angolo in alto a sinistra = stop d'emergenza (come pyautogui su Windows)."""


# ------------------------------------------------------------------ componenti (separati per le prove)

def _quartz():
    """Quartz di pyobjc, o None se manca."""
    try:
        import Quartz  # noqa: PLC0415 - solo sul Mac
    except Exception:  # noqa: BLE001
        return None
    return Quartz


def _ax():
    """ApplicationServices di pyobjc (l'accessibilita'), o None se manca."""
    try:
        import ApplicationServices  # noqa: PLC0415 - solo sul Mac
    except Exception:  # noqa: BLE001
        return None
    return ApplicationServices


def _comando(argomenti: list[str], ingresso: str | None = None, secondi: float = 15) -> tuple[int, str, str]:
    """Un programma del Mac (open, osascript, pbcopy...): codice, uscita, errori. Le prove lo sostituiscono."""
    try:
        r = subprocess.run(argomenti, input=ingresso.encode("utf-8") if ingresso is not None else None,
                           capture_output=True, timeout=secondi, env=_UTF8)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def _osascript(script: str, secondi: float = 15) -> str:
    codice, uscita, errori = _comando(["osascript", "-e", script], secondi=secondi)
    if codice != 0:
        if re.search(r"(?i)-1719|-25211|assistive|accessibilit|not allowed|non autorizzat|-1743", errori):
            raise ErroreMac(PERMESSO_ACCESSIBILITA)
        raise ErroreMac(f"Il Mac non ha eseguito il comando ({errori.strip()[:120] or codice}).")
    return uscita.strip()


def _stringa_as(testo: str) -> str:
    """Un testo dentro le virgolette di AppleScript."""
    return '"' + str(testo).replace("\\", "\\\\").replace('"', '\\"') + '"'


_fidato = {"si": False, "chiesto": False}


def controlla_accessibilita() -> None:
    """Senza il permesso Accessibilita' gli eventi del mouse spariscono nel nulla: meglio dirlo subito.
    La prima volta macOS mostra anche la sua finestrella per darlo."""
    if _fidato["si"]:
        return
    AS = _ax()
    if AS is None:
        return  # senza il componente non si puo' sapere: ci si prova lo stesso
    try:
        if AS.AXIsProcessTrusted():
            _fidato["si"] = True
            return
        if not _fidato["chiesto"]:
            _fidato["chiesto"] = True
            AS.AXIsProcessTrustedWithOptions({"AXTrustedCheckOptionPrompt": True})
    except Exception:  # noqa: BLE001
        return
    raise ErroreMac(PERMESSO_ACCESSIBILITA)


def altrove() -> bool:
    """Siamo su questo sistema, e non su Windows? (vedi strato.py)"""
    return SU_MAC


def schermo_permesso() -> bool:
    """Lo schermo si puo' gia' fotografare? Si chiede senza far comparire niente."""
    Q = _quartz()
    try:
        return bool(Q.CGPreflightScreenCaptureAccess())
    except Exception:  # noqa: BLE001 - un Mac di prima: il permesso non c'era ancora
        return True


def si_legge() -> bool:
    """I pulsanti delle finestre si leggono? Senza far comparire la domanda del Mac."""
    AS = _ax()
    return bool(AS is not None and AS.AXIsProcessTrusted())


def schermi() -> list[tuple[int, int, int, int]]:
    Q = _quartz()
    _errore, quali, quanti = Q.CGGetActiveDisplayList(16, None, None)
    zone = [Q.CGDisplayBounds(d) for d in list(quali)[:quanti]]
    return [(round(z.origin.x), round(z.origin.y), round(z.size.width), round(z.size.height)) for z in zone]


def fermo_da() -> float | None:
    """Da quanti secondi mouse e tastiera VERI stanno fermi. None = non si sa."""
    Q = _quartz()
    try:
        return max(0.0, float(Q.CGEventSourceSecondsSinceLastEventType(Q.kCGEventSourceStateHIDSystemState, Q.kCGAnyInputEventType)))
    except Exception:  # noqa: BLE001
        return None


def clic_da() -> float | None:
    """Da quanti secondi l'utente non clicca. None = non si sa."""
    Q = _quartz()
    try:
        return max(0.0, min(float(Q.CGEventSourceSecondsSinceLastEventType(Q.kCGEventSourceStateHIDSystemState, che)) for che in (Q.kCGEventLeftMouseDown, Q.kCGEventRightMouseDown)))
    except Exception:  # noqa: BLE001
        return None


def mouse_premuto() -> bool:
    Q = _quartz()
    try:
        return any(Q.CGEventSourceButtonState(Q.kCGEventSourceStateHIDSystemState, b) for b in (0, 1, 2))
    except Exception:  # noqa: BLE001
        return False


def controlla_schermo() -> None:
    """Senza «Registrazione schermo» la foto mostra solo lo sfondo: lo si dice invece di guardare il nulla."""
    Q = _quartz()
    if Q is None or not hasattr(Q, "CGPreflightScreenCaptureAccess"):
        return
    try:
        if Q.CGPreflightScreenCaptureAccess():
            return
        Q.CGRequestScreenCaptureAccess()  # la finestrella di macOS per darlo
    except Exception:  # noqa: BLE001
        return
    raise ErroreMac(PERMESSO_SCHERMO)


# ------------------------------------------------------------------ mouse

_BOTTONI = {"left": 0, "right": 1, "middle": 2}


def posizione() -> tuple[int, int]:
    Q = _quartz()
    if Q is not None:
        p = Q.CGEventGetLocation(Q.CGEventCreate(None))
        return round(p.x), round(p.y)
    if shutil.which("cliclick"):
        codice, uscita, _ = _comando(["cliclick", "p"])
        m = re.search(r"(-?\d+)\s*,\s*(-?\d+)", uscita)
        if codice == 0 and m:
            return int(m.group(1)), int(m.group(2))
    return 0, 0


def su_uno_schermo(x: float, y: float) -> bool:
    """Quel punto sta su un monitor ancora attaccato? True anche quando non si puo' sapere."""
    Q = _quartz()
    try:
        errore, _quali, quanti = Q.CGGetDisplaysWithPoint((float(x), float(y)), 8, None, None)
        return bool(errore or quanti)
    except Exception:  # noqa: BLE001
        return True


def _evento_mouse(tipo: str, x: float, y: float, bottone: str = "left", clic: int = 1) -> None:
    Q = _quartz()
    b = _BOTTONI.get(bottone, 0)
    tipi = {
        "muovi": Q.kCGEventMouseMoved,
        "giu": (Q.kCGEventLeftMouseDown, Q.kCGEventRightMouseDown, Q.kCGEventOtherMouseDown)[b],
        "su": (Q.kCGEventLeftMouseUp, Q.kCGEventRightMouseUp, Q.kCGEventOtherMouseUp)[b],
        "trascina": (Q.kCGEventLeftMouseDragged, Q.kCGEventRightMouseDragged, Q.kCGEventOtherMouseDragged)[b],
    }
    e = Q.CGEventCreateMouseEvent(None, tipi[tipo], (float(x), float(y)), b)
    if tipo in ("giu", "su"):
        Q.CGEventSetIntegerValueField(e, Q.kCGMouseEventClickState, clic)
    Q.CGEventPost(Q.kCGHIDEventTap, e)


def _cliclick(*azioni: str) -> None:
    if not shutil.which("cliclick"):
        raise ErroreMac("Su questo Mac manca il componente per il mouse: aggiorna Jack.")
    codice, _, errori = _comando(["cliclick", *azioni])
    if codice != 0:
        raise ErroreMac(f"Il mouse non ha risposto ({errori.strip()[:100]}).")


def sposta(x: int, y: int) -> None:
    if _quartz() is not None:
        _evento_mouse("muovi", x, y)
    elif shutil.which("cliclick"):
        _cliclick(f"m:{int(x)},{int(y)}")
    # senza niente il cursore resta dov'e': il clic con osascript non ne ha bisogno


def clic(x: int, y: int, volte: int = 1, bottone: str = "left", intervallo: float = 0.12) -> None:
    if _quartz() is not None:
        _evento_mouse("muovi", x, y)
        for n in range(1, max(1, volte) + 1):
            _evento_mouse("giu", x, y, bottone, n)  # il secondo clic dice «sono il 2°»: cosi' e' un doppio clic
            _evento_mouse("su", x, y, bottone, n)
            if n < volte:
                time.sleep(min(intervallo, 0.2))
        return
    if shutil.which("cliclick"):
        azione = "rc" if bottone == "right" else ("dc" if volte >= 2 else "c")
        _cliclick(f"{azione}:{int(x)},{int(y)}")
        return
    if bottone != "left" or volte > 1:
        raise ErroreMac("Su questo Mac manca il componente per il clic destro e il doppio clic: aggiorna Jack.")
    _osascript(f'tell application "System Events" to click at {{{int(x)}, {int(y)}}}')


def premi_mouse(x: int, y: int, bottone: str = "left") -> None:
    if _quartz() is None:
        _cliclick(f"dd:{int(x)},{int(y)}")
        return
    _evento_mouse("giu", x, y, bottone)


def rilascia_mouse(x: int, y: int, bottone: str = "left") -> None:
    if _quartz() is None:
        _cliclick(f"du:{int(x)},{int(y)}")
        return
    _evento_mouse("trascina", x, y, bottone)
    _evento_mouse("su", x, y, bottone)


def trascina(x1: int, y1: int, x2: int, y2: int, durata: float = 0.4) -> None:
    """Trascina da (x1, y1) a (x2, y2) col tasto sinistro premuto, a piccoli passi (le app lo vedono muoversi)."""
    if _quartz() is None:
        _cliclick(f"dd:{int(x1)},{int(y1)}", f"dm:{int(x2)},{int(y2)}", f"du:{int(x2)},{int(y2)}")
        return
    _evento_mouse("muovi", x1, y1)
    _evento_mouse("giu", x1, y1)
    passi = max(2, int(durata / 0.02))
    for i in range(1, passi + 1):
        q = i / passi
        _evento_mouse("trascina", x1 + (x2 - x1) * q, y1 + (y2 - y1) * q)
        time.sleep(0.02)
    _evento_mouse("su", x2, y2)


def rotella(righe: int) -> None:
    """Scorre di «righe» (positivo = su, come su Windows)."""
    Q = _quartz()
    if Q is None:
        raise ErroreMac("Su questo Mac manca il componente per scorrere: aggiorna Jack (o usa i tasti pagsu/paggiu).")
    rimaste = int(righe)
    while rimaste:  # a pezzi: un evento solo enorme alcune app lo tagliano
        pezzo = max(-10, min(10, rimaste))
        Q.CGEventPost(Q.kCGHIDEventTap, Q.CGEventCreateScrollWheelEvent(None, Q.kCGScrollEventUnitLine, 1, pezzo))
        rimaste -= pezzo
        time.sleep(0.01)


# ------------------------------------------------------------------ tastiera

# I codici dei tasti del Mac (posizione sulla tastiera, uguali per tutte le lingue).
CODICI = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13,
    "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25,
    "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "return": 36,
    "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46, ".": 47,
    "tab": 48, "space": 49, "`": 50, "backspace": 51, "escape": 53, "command": 55, "shift": 56, "capslock": 57,
    "option": 58, "ctrl": 59, "fn": 63, "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98,
    "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111, "home": 115, "pageup": 116, "forwarddelete": 117,
    "end": 119, "pagedown": 121, "left": 123, "right": 124, "down": 125, "up": 126,
}
MODIFICATORI = ("command", "ctrl", "option", "shift", "fn")
# Nomi che arrivano da Jack (italiani, di Windows, di pyautogui) -> nome del Mac.
ALIAS = {
    "enter": "return", "invio": "return", "esc": "escape", "spazio": "space", "canc": "forwarddelete",
    "elimina": "forwarddelete", "delete": "forwarddelete", "del": "forwarddelete", "su": "up", "giu": "down",
    "giù": "down", "sinistra": "left", "destra": "right", "maiusc": "shift", "shiftleft": "shift",
    "pagsu": "pageup", "paggiu": "pagedown", "pgup": "pageup", "pgdn": "pagedown", "inizio": "home", "fine": "end",
    "control": "ctrl", "ctrlleft": "ctrl", "controllo": "ctrl", "alt": "option", "opt": "option", "altleft": "option",
    "cmd": "command", "⌘": "command", "meta": "command", "super": "command",
    "win": "win", "windows": "win", "winleft": "win",
}
NOMI = set(CODICI) | set(ALIAS)


def combinazione(tasti) -> list[str]:
    """Una combinazione pensata per Windows diventa quella che fa la stessa cosa sul Mac.

    - «cmd+c» resta cmd+c (anche «command», «meta»).
    - «ctrl+lettera» (copia, incolla, salva, seleziona tutto...) diventa cmd+lettera: il modello pensa da Windows
      e sul Mac ctrl+c non copia. Restano con ctrl vero ctrl+tab (cambia scheda, uguale sul Mac) e le
      combinazioni che hanno gia' cmd (allora ctrl l'ha voluto apposta).
    - alt+tab -> cmd+tab (cambia app); alt+f4 -> cmd+w (chiude la finestra); ctrl+shift+esc -> cmd+option+esc
      (forza chiusura, come il Task Manager).
    - Il tasto Windows da solo, win+r (Esegui) e win+s (Cerca) -> cmd+spazio (Spotlight); win+lettera -> cmd+lettera.
    """
    grezzi = [str(t).strip().lower() for t in tasti if str(t).strip()]
    nomi = [ALIAS.get(t, t) for t in grezzi]
    finestre = "win" in nomi
    resto = [t for t in nomi if t != "win"]
    if finestre:
        if not resto or resto in (["r"], ["s"], ["q"]):
            return ["command", "space"]
        nomi = ["command" if t == "win" else t for t in nomi]
    insieme = set(nomi)
    if insieme == {"option", "tab"}:
        return ["command", "tab"]
    if insieme == {"option", "shift", "tab"}:
        return ["command", "shift", "tab"]
    if insieme == {"option", "f4"}:
        return ["command", "w"]
    if insieme == {"ctrl", "shift", "escape"}:
        return ["command", "option", "escape"]
    if "ctrl" in insieme and "command" not in insieme and "tab" not in insieme:
        nomi = ["command" if t == "ctrl" else t for t in nomi]
    return list(dict.fromkeys(nomi))  # niente doppioni (es. «cmd+ctrl» con ctrl gia' diventato cmd)


def descrivi(tasti: list[str]) -> str:
    return "+".join({"command": "cmd", "option": "alt", "return": "invio", "escape": "esc"}.get(t, t) for t in tasti)


def _bandiere(Q, modificatori: list[str]) -> int:
    valori = {"command": Q.kCGEventFlagMaskCommand, "ctrl": Q.kCGEventFlagMaskControl,
              "option": Q.kCGEventFlagMaskAlternate, "shift": Q.kCGEventFlagMaskShift,
              "fn": getattr(Q, "kCGEventFlagMaskSecondaryFn", 0)}
    b = 0
    for m in modificatori:
        b |= valori.get(m, 0)
    return b


def _tasto(Q, codice: int, giu: bool, bandiere: int | None = None, carattere: str = "") -> None:
    e = Q.CGEventCreateKeyboardEvent(None, codice, giu)
    if bandiere is not None:  # sempre esplicite: se no l'evento prende i tasti tenuti giu' in quel momento
        Q.CGEventSetFlags(e, bandiere)
    if carattere:  # il carattere vero (lettere accentate, emoji): il codice del tasto allora non conta
        Q.CGEventKeyboardSetUnicodeString(e, len(carattere.encode("utf-16-le")) // 2, carattere)
    Q.CGEventPost(Q.kCGHIDEventTap, e)


def premi(tasti) -> list[str]:
    """Preme una combinazione (gia' convertita da combinazione()) e la rilascia. Ritorna i tasti premuti."""
    reali = list(tasti)
    sconosciuti = [t for t in reali if t not in CODICI]
    if sconosciuti:
        raise ErroreMac(f"Tasto sconosciuto sul Mac: {', '.join(sconosciuti)}.")
    modificatori = [t for t in reali if t in MODIFICATORI]
    normali = [t for t in reali if t not in MODIFICATORI]
    Q = _quartz()
    if Q is None:
        _premi_osascript(modificatori, normali)
        return reali
    bandiere = _bandiere(Q, modificatori)
    attivi = []
    for m in modificatori:
        attivi.append(m)
        _tasto(Q, CODICI[m], True, _bandiere(Q, attivi))
    for t in normali:  # come pyautogui: il codice del tasto (il Mac lo legge secondo la tastiera dell'utente)
        _tasto(Q, CODICI[t], True, bandiere)
        _tasto(Q, CODICI[t], False, bandiere)
    for m in reversed(modificatori):
        attivi.remove(m)
        _tasto(Q, CODICI[m], False, _bandiere(Q, attivi))
    return reali


def premi_scritto(tasto: str) -> None:
    """Un tasto che scrive proprio quel segno, qualunque tastiera ci sia: su quella francese le cifre vogliono il maiuscolo."""
    Q = _quartz()
    if Q is None or len(tasto) != 1:
        premi([tasto])
        return
    for giu in (True, False):
        _tasto(Q, CODICI.get(tasto, 0), giu, 0, tasto)


def _premi_osascript(modificatori: list[str], normali: list[str]) -> None:
    usando = ", ".join({"command": "command down", "ctrl": "control down", "option": "option down",
                        "shift": "shift down"}[m] for m in modificatori if m != "fn")
    for t in normali or [""]:
        if not t:
            continue
        cosa = f"key code {CODICI[t]}"
        _osascript(f'tell application "System Events" to {cosa}' + (f" using {{{usando}}}" if usando else ""))


def batti(testo: str, intervallo: float = 0.0) -> None:
    """Scrive il testo come caratteri Unicode (accenti, «», emoji): non dipende dalla tastiera del Mac."""
    Q = _quartz()
    if Q is None:
        incolla(testo)
        return
    for carattere in testo:
        if carattere in "\r\n":
            _tasto(Q, CODICI["return"], True, 0)
            _tasto(Q, CODICI["return"], False, 0)
        else:
            _tasto(Q, 0, True, 0, carattere)
            _tasto(Q, 0, False, 0, carattere)
        if intervallo:
            time.sleep(intervallo)


# ------------------------------------------------------------------ appunti

def leggi_appunti() -> str | None:
    codice, uscita, _ = _comando(["pbpaste"], secondi=10)
    return uscita if codice == 0 else None


def scrivi_appunti(testo: str) -> None:
    codice, _, errori = _comando(["pbcopy"], ingresso=testo, secondi=10)
    if codice != 0:
        raise ErroreMac(f"Non riesco a usare gli appunti del Mac ({errori.strip()[:80]}).")


def si_batte(testo: str) -> bool:  # noqa: ARG001
    """Sul Mac ogni segno si puo' battere, anche quelli che sulla tastiera non ci sono (vedi app/linux.py)."""
    return True


def incolla(testo: str) -> None:
    """Incolla il testo (cmd+v) e poi rimette negli appunti quello che c'era (se era testo)."""
    prima = leggi_appunti()
    scrivi_appunti(testo)
    premi(["command", "v"])
    time.sleep(0.35)  # l'app legge gli appunti dopo il cmd+v: non li si cambia sotto i suoi piedi
    if prima:  # vuoto = c'era un'immagine o niente: si lascia il testo appena incollato
        scrivi_appunti(prima)


# ------------------------------------------------------------------ come pyautogui (per pc_schermo e dove_app)

class Mano:
    """Le stesse funzioni di pyautogui che usa pc_schermo, fatte col Mac. «scroll» prende le unita' di Windows
    (120 = una tacca della rotella) e le trasforma in righe del Mac (3 per tacca)."""

    PAUSE = 0.06
    KEY_NAMES = NOMI

    def __init__(self, failsafe: bool = True):
        self.FAILSAFE = failsafe
        self._giu: tuple | None = None  # (tasto, x, y) mentre il mouse e' tenuto premuto

    def _controlla(self) -> None:
        controlla_accessibilita()
        if self.FAILSAFE and _quartz() is not None:
            x, y = posizione()
            if x <= 1 and y <= 1:
                raise FailSafeException("Mouse nell'angolo in alto a sinistra: stop d'emergenza.")

    def _pausa(self) -> None:
        if self.PAUSE:
            time.sleep(self.PAUSE)

    def moveTo(self, x, y, *_a, **_k):  # noqa: N802 - stesso nome di pyautogui
        self._controlla()
        if self._giu and _quartz() is not None:  # col tasto premuto il Mac vuole «trascina», non «muovi»: se no non succede niente
            self._giu = (self._giu[0], int(x), int(y))
            _evento_mouse("trascina", x, y, self._giu[0])
            time.sleep(0.01)
        else:
            sposta(int(x), int(y))
        self._pausa()

    def click(self, x=None, y=None, clicks: int = 1, interval: float = 0.12, button: str = "left", **_k):
        self._controlla()
        if x is None or y is None:
            x, y = posizione()
        clic(int(x), int(y), int(clicks or 1), button, interval)
        self._pausa()

    def doubleClick(self, x=None, y=None, **k):  # noqa: N802
        self.click(x, y, clicks=2, **k)

    def mouseDown(self, x=None, y=None, button: str = "left", **_k):  # noqa: N802
        self._controlla()
        if x is None or y is None:
            x, y = posizione()
        premi_mouse(int(x), int(y), button)
        self._giu = (button, int(x), int(y))

    def mouseUp(self, x=None, y=None, button: str = "left", **_k):  # noqa: N802
        if x is None or y is None:  # l'ultimo punto dove l'ha portato Jack: quello letto dal Mac puo' restare indietro
            x, y = self._giu[1:] if self._giu else posizione()
        self._giu = None
        rilascia_mouse(int(x), int(y), button)  # sempre, anche con lo stop d'emergenza: mai lasciare il tasto premuto
        self._controlla()
        self._pausa()

    def dragTo(self, x, y, duration: float = 0.4, **_k):  # noqa: N802
        self._controlla()
        x0, y0 = posizione()
        trascina(x0, y0, int(x), int(y), duration)
        self._pausa()

    def scroll(self, quanto, *_a, **_k):
        self._controlla()
        tacche = float(quanto) / 120
        rotella(round(tacche * 3) or (1 if tacche > 0 else -1))
        self._pausa()

    def write(self, testo: str, interval: float = 0.0, **_k):
        self._controlla()
        batti(str(testo), interval)
        self._pausa()

    def press(self, tasto: str, **_k):
        return self.hotkey(tasto)

    def hotkey(self, *tasti, **_k) -> list[str]:
        self._controlla()
        reali = premi(combinazione(tasti))
        self._pausa()
        return reali


# ------------------------------------------------------------------ finestre e app

_SALTA = {"Window Server", "Dock", "SystemUIServer", "Control Center", "Centro di Controllo", "Notification Center",
          "Centro Notifiche", "Spotlight", "WindowManager", "Screenshot", "Istantanea schermo"}


def finestre(ridotte: bool = False) -> list[dict]:
    """Le finestre aperte, dalla piu' davanti: {"numero", "app", "titolo", "pid", "x", "y", "w", "h"}. «ridotte»: anche quelle ridotte
    nel Dock o di un programma nascosto, in fondo. Il titolo arriva solo col permesso «Registrazione schermo»: senza, c'e' solo il nome dell'app."""
    Q = _quartz()
    if Q is None:
        return _finestre_osascript()
    try:
        elenco = Q.CGWindowListCopyWindowInfo(Q.kCGWindowListOptionOnScreenOnly | Q.kCGWindowListExcludeDesktopElements,
                                              Q.kCGNullWindowID) or []
    except Exception as exc:  # noqa: BLE001
        raise ErroreMac("Non riesco a leggere le finestre aperte del Mac.") from exc
    out = [f for w in elenco if (f := _una_finestra(w))]
    if sopra := [f for f in out if f.pop("sopra", False)]:
        attivo = _col_cursore()
        out = [f for f in out if f not in sopra or f["pid"] == attivo]
    return out + _nel_dock(Q, {f["numero"] for f in out}) if ridotte else out


_DEI_MESSAGGI = 8   # il piano di un messaggio che blocca il suo programma («Seleziona prima un iscritto», «Salva»), finche' quel programma e' davanti; se no torna giu' con le altre


def _col_cursore() -> int:
    """Il processo del programma davanti; 0 = non si sa. Certi programmi tengono sempre una finestra al piano dei messaggi: se non sono loro davanti, quella non conta."""
    AS = _ax()
    try:
        errore, pid = AS.AXUIElementGetPid(_attributo(AS, AS.AXUIElementCreateSystemWide(), "AXFocusedApplication"), None)
        return int(pid) if errore == 0 else 0
    except Exception:  # noqa: BLE001
        return 0


def _una_finestra(w) -> dict | None:
    """Una voce dell'elenco del Mac. None = la barra dei menu, il Dock, le icone in alto: non sono finestre da usare."""
    try:
        app, b = str(w.get("kCGWindowOwnerName") or "").strip(), w.get("kCGWindowBounds") or {}
        larga, alta, piano = float(b.get("Width", 0)), float(b.get("Height", 0)), int(w.get("kCGWindowLayer", 0))
        if piano not in (0, _DEI_MESSAGGI) or not app or app in _SALTA or larga < 60 or alta < 40:
            return None
        return {"numero": int(w.get("kCGWindowNumber", 0)), "app": app, "titolo": str(w.get("kCGWindowName") or "").strip(),
                "pid": int(w.get("kCGWindowOwnerPID", 0)), "x": float(b.get("X", 0)), "y": float(b.get("Y", 0)), "w": larga, "h": alta,
                **({"sopra": True} if piano else {})}
    except (TypeError, ValueError):
        return None


def _nel_dock(Q, viste: set[int]) -> list[dict]:
    """Le finestre ridotte a icona e quelle dei programmi nascosti: aperte, ma l'elenco di quelle in vista non le ha, e «chiudi Word» rispondeva «non
    era aperto». Nell'elenco completo ce ne sono tante che non si vedono mai: valgono solo quelle che il programma stesso dice di avere cosi'."""
    AS, loro, out = _ax(), {}, []
    try:
        tutte = Q.CGWindowListCopyWindowInfo(Q.kCGWindowListExcludeDesktopElements, Q.kCGNullWindowID) if AS is not None else None
    except Exception:  # noqa: BLE001
        return []
    for w in tutte or []:
        f = _una_finestra(w)
        if not f or f.pop("sopra", False) or f["numero"] in viste:
            continue
        sue = loro[f["pid"]] if f["pid"] in loro else loro.setdefault(f["pid"], _sue_ridotte(AS, f["pid"]))

        def lontana(s) -> float:
            return abs(s[1] - f["w"]) + abs(s[2] - f["h"])
        lei = min((s for s in sue if (s[0] == _testo(f["titolo"]) if f["titolo"] else lontana(s) < 8)), key=lontana, default=None)
        if lei:
            sue.remove(lei)
            out.append({**f, "titolo": f["titolo"] or lei[0], "ridotta": True})
    return out


def _sue_ridotte(AS, pid: int) -> list[tuple[str, float, float]]:
    """(titolo, larghezza, altezza) delle finestre di quel programma che adesso non si vedono."""
    app = AS.AXUIElementCreateApplication(pid)
    try:
        AS.AXUIElementSetMessagingTimeout(app, 0.4)  # un programma piantato non deve fermare gli altri
    except Exception:  # noqa: BLE001
        pass
    nascosto = bool(_attributo(AS, app, "AXHidden"))
    return [(_testo(_attributo(AS, w, "AXTitle")), *(_coppia(AS, _attributo(AS, w, "AXSize"), "misura") or (0.0, 0.0)))
            for w in _attributo(AS, app, "AXWindows") or [] if nascosto or _attributo(AS, w, "AXMinimized")]


def _finestre_osascript() -> list[dict]:
    testo = _osascript('tell application "System Events" to get name of every application process whose visible is true')
    return [{"numero": 0, "app": n.strip(), "titolo": "", "pid": 0, "x": 0, "y": 0, "w": 0, "h": 0}
            for n in testo.split(",") if n.strip() and n.strip() not in _SALTA]


def nome_finestra(f: dict) -> str:
    """Come si chiama una finestra per Jack: «Titolo — App» (l'app dice dov'e', il titolo cosa mostra)."""
    titolo, app = f.get("titolo") or "", f.get("app") or ""
    if not titolo or titolo == app:
        return app
    return titolo if app.lower() in titolo.lower() else f"{titolo} — {app}"


def finestra_davanti() -> str:
    """L'app e il titolo della finestra davanti (serve a capire se Invio manda un messaggio)."""
    try:
        tutte = finestre()
    except ErroreMac:
        tutte = []
    if tutte:
        return nome_finestra(tutte[0])
    try:
        return _osascript('tell application "System Events" to get name of first application process whose frontmost is true')
    except ErroreMac:
        return ""


def _alza(f: dict) -> bool:
    """Porta davanti proprio quella finestra con l'accessibilita', senza passare dal nome del programma: System Events, con due
    programmi aperti che si chiamano uguale, ne porta davanti uno a caso (visto sul Mac di prova, 22/12/2026)."""
    AS = _ax()
    if AS is None:
        return False
    try:
        app = AS.AXUIElementCreateApplication(f["pid"])

        def lontana(w) -> tuple:
            p = _coppia(AS, _attributo(AS, w, "AXPosition"), "punto") or (1e6, 1e6)
            return _testo(_attributo(AS, w, "AXTitle")) != _testo(f["titolo"]), abs(p[0] - f["x"]) + abs(p[1] - f["y"])
        sue = sorted(_attributo(AS, app, "AXWindows") or [], key=lontana)
        if sue:
            if f.get("ridotta"):  # prima esce dal Dock
                AS.AXUIElementSetAttributeValue(sue[0], "AXMinimized", False)
            AS.AXUIElementSetAttributeValue(sue[0], "AXMain", True)
            AS.AXUIElementPerformAction(sue[0], "AXRaise")
        if AS.AXUIElementSetAttributeValue(app, "AXFrontmost", True) != 0:
            return False
    except ErroreMac:
        raise
    except Exception:  # noqa: BLE001 - si prova con osascript
        return False
    fine = time.time() + 1.5
    while time.time() < fine:
        davanti = finestre()
        if davanti and davanti[0]["numero"] == f["numero"]:
            attivo(f["pid"])
            return True
        time.sleep(0.05)
    return False


def attivo(pid: int) -> bool:
    """I tasti vanno al programma attivo, e una finestra puo' stare davanti a tutte senza che il suo lo sia (l'ha appena aperta un altro programma, o il suo pulsante e' stato premuto
    da dentro): lo si rende attivo. False = i tasti andrebbero a un altro."""
    AS = _ax()
    for _ in range(2):
        if AS is None or _col_cursore() == pid:
            return True
        AS.AXUIElementSetAttributeValue(AS.AXUIElementCreateApplication(pid), "AXFrontmost", True)
        fine = time.monotonic() + 0.4   # appena partito, un programma la prima volta non da' retta
        while _col_cursore() != pid and time.monotonic() < fine:
            time.sleep(0.03)
    return _col_cursore() in (pid, 0)


def metti_davanti(numero: int) -> bool:
    """Porta davanti l'app della finestra e, se si puo', proprio quella finestra (AXRaise), anche se era ridotta nel Dock."""
    f = next((w for w in finestre(ridotte=True) if w["numero"] == int(numero)), None)
    if not f:
        return False
    if _alza(f):
        return True
    alza = (f"\n    try\n        perform action \"AXRaise\" of (first window of p whose name is {_stringa_as(f['titolo'])})"
            "\n    end try") if f["titolo"] else ""
    script = (f'tell application "System Events"\n    set p to first application process whose unix id is {f["pid"]}\n'
              f'    set frontmost of p to true{alza}\nend tell')
    _osascript(script)
    time.sleep(0.3)
    davanti = finestre()
    return bool(davanti) and davanti[0]["pid"] == f["pid"]


# ---- le finestre al loro posto (finestre_pc.py)

def _sua_ax(AS, f: dict):
    """La finestra dell'accessibilita' che e' proprio quella: stesso titolo, e la piu' vicina a dove sta."""
    app = AS.AXUIElementCreateApplication(f["pid"])

    def lontana(w) -> tuple:
        p = _coppia(AS, _attributo(AS, w, "AXPosition"), "punto") or (1e6, 1e6)
        return _testo(_attributo(AS, w, "AXTitle")) != _testo(f["titolo"]), abs(p[0] - f["x"]) + abs(p[1] - f["y"])
    return next(iter(sorted(_attributo(AS, app, "AXWindows") or [], key=lontana)), None)


def chiudi(numero: int) -> bool:
    """Preme il pulsante rosso della finestra, senza portarla davanti e senza tasti: ⌘W in certi programmi non c'e'. False = non ha un pulsante da premere."""
    f, AS = next((w for w in finestre(ridotte=True) if w["numero"] == int(numero)), None), _ax()
    try:
        rosso = _attributo(AS, sua, "AXCloseButton") if f and AS is not None and (sua := _sua_ax(AS, f)) is not None else None
        # -25204: non ha ancora risposto, di solito perche' sta chiedendo se salvare. Il pulsante l'ha preso: si guarda dopo.
        return rosso is not None and AS.AXUIElementPerformAction(rosso, "AXPress") in (0, -25204)
    except Exception:  # noqa: BLE001 - allora si chiude coi tasti
        return False


def area(numero: int, schermo: int = 0) -> tuple[int, int, int, int]:
    """La parte libera dello schermo dove sta la finestra, senza la barra dei menu e il Dock: (x, y, larghezza, altezza)."""
    zone = schermi()
    f = next((w for w in finestre() if w["numero"] == int(numero)), None)
    dentro = [z for z in zone if f and z[0] <= f["x"] + f["w"] / 2 < z[0] + z[2] and z[1] <= f["y"] + f["h"] / 2 < z[1] + z[3]]
    x, y, w, h = zone[schermo - 1] if 0 < schermo <= len(zone) else (dentro or zone)[0]
    try:
        from AppKit import NSScreen
        tutti = NSScreen.screens()
        alto = tutti[0].frame().size.height   # qui le misure partono dal basso, e dallo schermo principale
        for s in tutti:
            t, v = s.frame(), s.visibleFrame()
            if abs(t.origin.x - x) < 2 and abs(alto - t.origin.y - t.size.height - y) < 2:
                return round(v.origin.x), round(alto - v.origin.y - v.size.height), round(v.size.width), round(v.size.height)
    except Exception:  # noqa: BLE001 - senza AppKit si toglie almeno la barra dei menu
        pass
    return x, y + 38, w, h - 38


def disponi(numero: int, zona: tuple[int, int, int, int]) -> None:
    """Mette la finestra in quel rettangolo. Due volte: la prima misura a volte la limita il posto dov'era."""
    f = next((w for w in finestre() if w["numero"] == int(numero)), None)
    if not f:
        raise ErroreMac("Quella finestra non c'e' piu'.")
    x, y, w, h = zona
    AS = _ax()
    try:
        sua = _sua_ax(AS, f) if AS is not None else None
        if sua is not None:
            AS.AXUIElementSetAttributeValue(sua, "AXFullScreen", False)
            for _volta in (1, 2):
                messa = AS.AXUIElementSetAttributeValue(sua, "AXPosition", AS.AXValueCreate(AS.kAXValueCGPointType, (float(x), float(y))))
                larga = AS.AXUIElementSetAttributeValue(sua, "AXSize", AS.AXValueCreate(AS.kAXValueCGSizeType, (float(w), float(h))))
                time.sleep(0.1)
            if messa == 0 and larga == 0:
                return
    except ErroreMac:
        raise
    except Exception:  # noqa: BLE001 - si prova con osascript
        pass
    quale = f"(first window whose name is {_stringa_as(f['titolo'])})" if f["titolo"] else "window 1"
    _osascript(f'tell application "System Events" to tell (first application process whose unix id is {f["pid"]})\n    set position of {quale} to {{{x}, {y}}}\n'
               f'    set size of {quale} to {{{w}, {h}}}\n    set position of {quale} to {{{x}, {y}}}\nend tell')


def stato_finestra(numero: int, che: str) -> bool:
    """«icona», «schermo_intero» (tutta l'area libera: il tutto schermo del Mac la porterebbe su un'altra scrivania), «normale»."""
    if che == "schermo_intero":
        zona = area(numero)
        disponi(numero, zona)
        f = next((w for w in finestre() if w["numero"] == int(numero)), None)
        return bool(f) and f["w"] >= zona[2] * 0.9 and f["h"] >= zona[3] * 0.85
    f, AS = next((w for w in finestre(ridotte=True) if w["numero"] == int(numero)), None), _ax()
    if not f or AS is None or (sua := _sua_ax(AS, f)) is None:
        return False
    AS.AXUIElementSetAttributeValue(sua, "AXMinimized", che == "icona")
    fine = time.time() + 2
    while time.time() < fine:
        if any(w["numero"] == int(numero) for w in finestre()) == (che != "icona"):
            return True
        time.sleep(0.1)
    return False


# Come si chiamano in italiano le app di sistema (sul disco hanno il nome inglese).
APP_ITALIANE = {
    "calcolatrice": "Calculator", "blocco note": "TextEdit", "textedit": "TextEdit", "note": "Notes",
    "promemoria": "Reminders", "calendario": "Calendar", "mappe": "Maps", "messaggi": "Messages", "foto": "Photos",
    "musica": "Music", "impostazioni": "System Settings", "impostazioni di sistema": "System Settings",
    "preferenze di sistema": "System Preferences", "terminale": "Terminal", "esplora file": "Finder",
    "esplora risorse": "Finder", "contatti": "Contacts", "anteprima": "Preview", "monitoraggio attivita": "Activity Monitor",
    "monitoraggio attività": "Activity Monitor", "gestione attivita": "Activity Monitor", "task manager": "Activity Monitor",
    "app store": "App Store", "libri": "Books", "podcast": "Podcasts", "orologio": "Clock", "meteo": "Weather",
    "registratore": "Voice Memos", "memo vocali": "Voice Memos", "posta": "Mail", "chrome": "Google Chrome",
    "edge": "Microsoft Edge", "word": "Microsoft Word", "excel": "Microsoft Excel", "powerpoint": "Microsoft PowerPoint",
    "cmd": "Terminal", "prompt dei comandi": "Terminal", "powershell": "Terminal", "notepad": "TextEdit",
    "calc": "Calculator", "paint": "Preview", "microsoft store": "App Store", "pannello di controllo": "System Settings", "strumento di cattura": "Screenshot",
    "fotocamera": "Photo Booth", "note adesive": "Stickies", "lettore multimediale": "QuickTime Player",
}
CARTELLE_APP = ("/Applications", "/System/Applications", "/System/Applications/Utilities", "/Applications/Utilities",
                "~/Applications")


def app_installate() -> list[dict]:
    """Le app del Mac (cartelle Applicazioni): {"nome", "id"} con id = il percorso della .app."""
    out, visti = [], set()
    for cartella in CARTELLE_APP:
        c = os.path.expanduser(cartella)
        try:
            nomi = sorted(os.listdir(c))
        except OSError:
            continue
        for n in nomi:
            if n.endswith(".app") and n[:-4] not in visti:
                visti.add(n[:-4])
                out.append({"nome": n[:-4], "id": os.path.join(c, n)})
    return out


def _apri(argomenti: list[str]) -> tuple[bool, str]:
    codice, _, errori = _comando(["open", *argomenti], secondi=20)
    if "timed out" in errori:  # «open» aspetta che l'utente risponda a macOS («e' stato scaricato da internet: vuoi aprirlo?»)
        raise ErroreMac("Il Mac non l'ha ancora aperto: di solito e' perche' chiede una conferma sullo schermo. Guarda cosa chiede "
                        "(pc_elementi) e dillo all'utente: a quella domanda risponde lui.")
    return codice == 0, errori.strip()


def apri_app(nome: str) -> str | None:
    """Apre un'app per nome («Safari», «calcolatrice»): ritorna il nome usato, o None se non c'e'."""
    nome = " ".join(str(nome).split()).removesuffix(".app")
    for prova in dict.fromkeys([nome, APP_ITALIANE.get(nome.lower()) or APP_ITALIANE.get(programmi.genere(nome)) or nome]):
        ok, _ = _apri(["-a", prova])
        if ok:
            return prova
    return None


def da_chiedere(_nome: str) -> str:
    """Perche' aprirlo per nome varrebbe un comando (vedi linux_programmi.da_chiedere): sul Mac lo dice gia' il nome."""
    return ""


def apri(cosa: str, app: str = "") -> None:
    """Un sito, un file o una cartella con l'app predefinita (o con «app»)."""
    ok, errori = _apri((["-a", app] if app else []) + [cosa])
    if not ok:
        raise ErroreMac(f"Non riesco ad aprire «{cosa}» sul Mac ({errori[:120] or 'non trovato'}).")


def lancia(app: str, argomenti: list[str]) -> None:
    """Un'app con i suoi argomenti (es. Chrome con un profilo): open -na App --args ...; Chrome passa la
    richiesta alla finestra gia' aperta, non ne fa un doppione."""
    ok, errori = _apri(["-na", app, "--args", *argomenti])
    if not ok:
        raise ErroreMac(f"Non riesco ad aprire {os.path.basename(app).removesuffix('.app')} ({errori[:120]}).")


BROWSER = {"chrome": ("Google Chrome", "Google/Chrome"), "edge": ("Microsoft Edge", "Microsoft Edge")}


ALTRI_BROWSER = {"firefox": "Firefox", "brave": "Brave Browser", "opera": "Opera", "vivaldi": "Vivaldi", "safari": "Safari"}


def browser_predefinito() -> str:
    """«safari», «chrome», «firefox»...: quello scelto dall'utente. «altro» = uno che Jack non conosce, vuoto = non si sa."""
    try:
        from AppKit import NSWorkspace
        from Foundation import NSURL
        dove = NSWorkspace.sharedWorkspace().URLForApplicationToOpenURL_(NSURL.URLWithString_("https://example.com"))
        nome = os.path.basename(str(dove.path()).rstrip("/")).removesuffix(".app")
    except Exception:  # noqa: BLE001
        return ""
    return next((k for k, v in (*((k, v[0]) for k, v in BROWSER.items()), *ALTRI_BROWSER.items()) if v == nome), "altro")


def app_browser(browser: str) -> str:
    """Dove sta quel browser sul Mac (la .app), o vuoto."""
    nome = BROWSER[browser][0] if browser in BROWSER else ALTRI_BROWSER.get(browser, "?")
    for cartella in ("/Applications", "~/Applications"):
        p = os.path.join(os.path.expanduser(cartella), nome + ".app")
        if os.path.isdir(p):
            return p
    return ""


def cartella_browser(browser: str) -> str:
    """La cartella dei dati (profili) di Chrome o Edge sul Mac."""
    return os.path.expanduser(os.path.join("~/Library/Application Support", BROWSER[browser][1]))


# ------------------------------------------------------------------ le scritte dentro un'immagine

def parole(grigi: bytes, largo: int, alto: int) -> list[list[tuple]]:
    """Le scritte di un'immagine in grigio, riga per riga: [(parola, x, y, larghezza, altezza), ...] in punti dell'immagine.
    Le legge il Mac da solo (Vision, dentro macOS): la foto non esce dal computer. Serve a app/pc_testo.py."""
    try:
        import objc  # noqa: PLC0415 - solo sul Mac
        import Quartz as Q
        import Vision
    except Exception as exc:  # noqa: BLE001
        raise ErroreMac("su questo Mac manca il componente per leggere le scritte: aggiorna Jack") from exc
    with objc.autorelease_pool():
        dati = Q.CGDataProviderCreateWithCFData(grigi)
        img = Q.CGImageCreate(largo, alto, 8, 8, largo, Q.CGColorSpaceCreateDeviceGray(), 0, dati, None, False, 0)
        chiede = Vision.VNRecognizeTextRequest.alloc().init()
        chiede.setRecognitionLevel_(0)  # preciso
        chiede.setUsesLanguageCorrection_(False)  # nomi, codici e numeri cosi' come sono
        if chiede.respondsToSelector_("setAutomaticallyDetectsLanguage:"):
            chiede.setAutomaticallyDetectsLanguage_(True)
        chiede.setRecognitionLanguages_(["it-IT", "en-US"])
        fatto, errore = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None).performRequests_error_([chiede], None)
        if not fatto:
            raise ErroreMac(f"il lettore di scritte del Mac non ha risposto ({errore})")
        righe = []
        for osservata in chiede.results() or []:
            migliori = osservata.topCandidates_(1)
            if not migliori:
                continue
            testo, riga = str(migliori[0].string()), []
            for m in re.finditer(r"\S+", testo):
                zona = None
                try:
                    zona = migliori[0].boundingBoxForRange_error_((len(testo[:m.start()].encode("utf-16-le")) // 2,
                                                                   len(m.group().encode("utf-16-le")) // 2), None)
                    zona = zona[0] if isinstance(zona, tuple) else zona
                except Exception:  # noqa: BLE001 - senza il posto della parola vale quello della riga
                    pass
                b = (zona or osservata).boundingBox()  # da 0 a 1, dal basso a sinistra
                riga.append((m.group(), b.origin.x * largo, (1 - b.origin.y - b.size.height) * alto, b.size.width * largo, b.size.height * alto))
            if riga:
                righe.append(riga)
        return righe


# ------------------------------------------------------------------ pulsanti e campi (accessibilita')

# Ruolo del Mac -> tipo di Windows (cosi' il resto di Jack non cambia).
RUOLI = {
    "AXButton": "Button", "AXMenuButton": "Button", "AXDisclosureTriangle": "Button", "AXPopUpButton": "ComboBox",
    "AXComboBox": "ComboBox", "AXTextField": "Edit", "AXSearchField": "Edit", "AXSecureTextField": "Edit",
    "AXTextArea": "Document", "AXLink": "Hyperlink", "AXRow": "ListItem", "AXMenuItem": "MenuItem",
    "AXMenuBarItem": "MenuItem", "AXTab": "TabItem", "AXCheckBox": "CheckBox", "AXRadioButton": "RadioButton",
    "AXStaticText": "Text", "AXProgressIndicator": "ProgressBar", "AXBusyIndicator": "ProgressBar", "AXSlider": "Slider",
}
_BROWSER_CHROMIUM = ("chrome", "edge", "brave", "arc", "opera", "vivaldi", "chromium")
_accesa: set = set()


def _attributo(AS, el, nome: str):
    try:
        errore, valore = AS.AXUIElementCopyAttributeValue(el, nome, None)
    except Exception:  # noqa: BLE001
        return None
    if errore == -25211:  # kAXErrorAPIDisabled: manca il permesso Accessibilita'
        raise ErroreMac(PERMESSO_ACCESSIBILITA)
    return valore if errore == 0 else None


def _tutti(AS, el, nomi: tuple) -> dict:
    """Tante cose di un elemento con una domanda sola: chiederle una per una costa dieci volte tanto, e le finestre grandi non finivano mai."""
    try:
        errore, valori = AS.AXUIElementCopyMultipleAttributeValues(el, list(nomi), 0, None)
    except Exception:  # noqa: BLE001 - qui non si puo': una per una
        errore, valori = None, None
    if errore == -25211:
        raise ErroreMac(PERMESSO_ACCESSIBILITA)
    if errore != 0 or valori is None or len(valori) != len(nomi):
        return {n: _attributo(AS, el, n) for n in nomi}
    manca, fuori = getattr(AS, "kAXValueAXErrorType", 5), {}
    for nome, v in zip(nomi, valori):
        try:
            fuori[nome] = None if AS.AXValueGetType(v) == manca else v
        except Exception:  # noqa: BLE001 - una scritta, un numero, un elenco: e' il valore
            fuori[nome] = v
    return fuori


def _coppia(AS, valore, tipo: str) -> tuple[float, float] | None:
    """Un AXValue con un punto o una misura -> (x, y) o (larghezza, altezza)."""
    if valore is None:
        return None
    costante = getattr(AS, "kAXValueCGPointType" if tipo == "punto" else "kAXValueCGSizeType", None)
    try:
        ok, v = AS.AXValueGetValue(valore, costante, None)
        if ok:
            return (float(v.x), float(v.y)) if tipo == "punto" else (float(v.width), float(v.height))
    except Exception:  # noqa: BLE001 - riserva: il testo dell'AXValue, «x:10.0 y:20.0» / «w:30.0 h:40.0»
        pass
    m = re.search(r"x:\s*(-?[\d.]+)\s+y:\s*(-?[\d.]+)" if tipo == "punto" else r"w:\s*(-?[\d.]+)\s+h:\s*(-?[\d.]+)",
                  str(valore))
    return (float(m.group(1)), float(m.group(2))) if m else None


def _testo(v) -> str:
    return " ".join(v.split()) if isinstance(v, str) else ""


def _app_davanti(AS):
    """L'app in primo piano (elemento dell'accessibilita'), il suo pid e il suo nome."""
    sistema = AS.AXUIElementCreateSystemWide()
    app = _attributo(AS, sistema, "AXFocusedApplication")
    pid = 0
    if app is not None:
        try:
            errore, pid = AS.AXUIElementGetPid(app, None)
            pid = int(pid) if errore == 0 else 0
        except Exception:  # noqa: BLE001
            pid = 0
    if app is None or not pid:  # riserva: la finestra piu' davanti
        tutte = finestre()
        if not tutte:
            raise ErroreMac("Non vedo nessuna finestra davanti sul Mac.")
        pid = tutte[0]["pid"]
        app = AS.AXUIElementCreateApplication(pid)
    return app, pid, _testo(_attributo(AS, app, "AXTitle"))


def _accendi(AS, app, pid: int, nome: str) -> None:
    """Chrome, Edge e le app fatte col web (WhatsApp, Slack...) preparano i pulsanti solo se qualcuno li chiede."""
    if pid in _accesa:
        return
    _accesa.add(pid)
    for attributo in ("AXManualAccessibility",) + (("AXEnhancedUserInterface",)
                                                   if any(b in nome.lower() for b in _BROWSER_CHROMIUM) else ()):
        try:
            AS.AXUIElementSetAttributeValue(app, attributo, True)
        except Exception:  # noqa: BLE001
            pass


def _nome(AS, el, ruolo: str, cose: dict | None = None) -> str:
    cose = cose or {}
    for attributo in ("AXTitle", "AXDescription") + (("AXValue",) if ruolo == "AXStaticText" else ()) + (
            "AXPlaceholderValue", "AXHelp") + (("AXRoleDescription",) if ruolo == "AXSlider" else ()):
        t = _testo(cose[attributo] if attributo in cose else _attributo(AS, el, attributo))
        if t:
            return t
    return ""


def _testo_della_riga(AS, riga, limite: int = 8) -> str:
    """Una riga di un elenco (una chat, una mail) non ha nome: si mettono insieme i suoi testi."""
    pezzi, coda = [], [(riga, 0)]
    while coda and len(pezzi) < limite:
        el, livello = coda.pop(0)
        for figlio in (_attributo(AS, el, "AXChildren") or [])[:30]:
            ruolo = _testo(_attributo(AS, figlio, "AXRole"))
            if ruolo == "AXStaticText":
                t = _nome(AS, figlio, ruolo)
                if t and t not in pezzi:
                    pezzi.append(t)
            elif livello < 4:
                coda.append((figlio, livello + 1))
    return " ".join(pezzi)


# ------------------------------------------------------------------ i file nel Finder

_DEL_FILE = ("AXImage", "AXTextField", "AXStaticText", "AXCell", "AXRow")


def _file(AS, el) -> str:
    """Il file di un'icona o di una riga del Finder, col suo percorso: quella che si legge «Fattura» puo' essere Fattura.app. "" = non e' un file."""
    coda, nome = [(el, 0)], ""
    while coda:
        e, livello = coda.pop(0)
        url = _attributo(AS, e, "AXURL")
        if str(url or "").startswith("file:"):
            return str(url.path()) if hasattr(url, "path") else urllib.parse.unquote(str(url)[7:])
        nome = nome or _testo(_attributo(AS, e, "AXFilename")) or (_testo(_attributo(AS, e, "AXValue")) if _testo(_attributo(AS, e, "AXRole")) == "AXTextField" else "")
        if livello < 3:
            coda += [(f, livello + 1) for f in list(_attributo(AS, e, "AXChildren") or [])[:8]]
    return nome


def _come_si_chiama(file: str) -> str:
    """Il nome con l'estensione vera, che il Finder di solito nasconde. Un'app gia' fra le applicazioni resta senza «.app»: non e' arrivata adesso."""
    nome = os.path.basename(file.rstrip("/"))
    return nome.removesuffix(".app") if file.startswith(("/Applications/", "/System/", os.path.expanduser("~/Applications/"))) else nome


def scelti_nel_finder(secondi: float = 1.5) -> list[str]:
    """I file scelti adesso nella finestra davanti del Finder (a icone, a elenco, a colonne) o sulla scrivania. La riga scelta nella barra a sinistra,
    che e' la cartella aperta, non conta. [] = nessuno, o non si leggono."""
    AS = _ax()
    app, fine, visti, file = _app_davanti(AS)[0], time.monotonic() + secondi, 0, []
    coda = [(el, 0) for n in ("AXFocusedUIElement", "AXFocusedWindow", "AXMainWindow") if (el := _attributo(AS, app, n)) is not None]
    while coda and visti < 250 and time.monotonic() < fine:
        if visti == 1 and file:  # l'elenco col cursore dice gia' tutto; a colonne le altre dicono solo la strada
            break
        el, livello = coda.pop(0)
        visti += 1
        figli = [(f, _testo(_attributo(AS, f, "AXRole"))) for f in list(_attributo(AS, el, "AXChildren") or [])[:80]]
        scelti = [f for quali in ("AXSelectedRows", "AXSelectedChildren") for f in list(_attributo(AS, el, quali) or [])[:80]]
        for f in scelti or [f for f, ruolo in figli if ruolo in _DEL_FILE and _attributo(AS, f, "AXSelected")]:
            suo = _file(AS, f)
            if suo and suo not in file:
                file.append(suo)
        if livello < 9:
            coda += [(f, livello + 1) for f, ruolo in figli if ruolo not in _DEL_FILE]
    return [_come_si_chiama(f) for f in file]


def campo_col_cursore() -> dict | None:
    """Il campo dove sta il cursore nell'app davanti: tipo, nome e zona. None = non e' in un campo (vedi elementi.campo_col_cursore)."""
    AS = _ax()
    app, _pid, _nome_app = _app_davanti(AS)
    el = _attributo(AS, app, "AXFocusedUIElement")
    if el is None:
        return None
    cose = _tutti(AS, el, _COSE)
    ruolo = _testo(cose["AXRole"])
    tipo = RUOLI.get(_testo(cose["AXSubrole"])) or RUOLI.get(ruolo)
    if tipo not in ("Edit", "Document", "ComboBox"):
        return None
    x, y = _coppia(AS, cose["AXPosition"], "punto") or (0, 0)
    w, h = _coppia(AS, cose["AXSize"], "misura") or (0, 0)
    return {"t": tipo, "n": _nome(AS, el, ruolo, cose), "zona": (round(x), round(y), round(x + w), round(y + h))}


def testo_col_cursore(massimo: int) -> str | None:
    """Quello che c'e' scritto nel campo col cursore, com'e' (vedi elementi.testo_col_cursore)."""
    AS = _ax()
    app, _pid, _nome_app = _app_davanti(AS)
    el = _attributo(AS, app, "AXFocusedUIElement")
    if el is None or "AXSecureTextField" in (_testo(_attributo(AS, el, "AXRole")), _testo(_attributo(AS, el, "AXSubrole"))):
        return None
    t = _attributo(AS, el, "AXValue")
    return str(t) if isinstance(t, str) else None


def dai_il_cursore(campo: dict) -> bool:
    try:
        AS, el = _in_quel_punto(campo)
        return AS.AXUIElementSetAttributeValue(el, "AXFocused", True) == 0
    except Exception:  # noqa: BLE001
        return False


def _stato(AS, el, tipo: str, ruolo: str, cose: dict | None = None) -> str:
    """Come sta: spuntata o no, scelta, aperta, spento. Le parole sono le stesse di Windows (elementi._stato)."""
    s, cose = [], cose or {n: _attributo(AS, el, n) for n in ("AXValue", "AXSelected", "AXEnabled")}
    if ruolo in ("AXCheckBox", "AXRadioButton") or tipo in ("CheckBox", "RadioButton", "TabItem"):
        try:
            v = int(cose["AXValue"])
        except (TypeError, ValueError):
            v = None
        if v is not None and tipo == "TabItem":
            s += ["aperta"] if v == 1 else []
        elif v is not None and tipo == "RadioButton":
            s.append("scelta" if v == 1 else "non scelta")
        elif v in (0, 1, 2) and tipo == "CheckBox":
            s.append(("non spuntata", "spuntata", "a meta'")[v])
    elif tipo in ("DataItem", "ListItem", "TreeItem") and cose["AXSelected"]:
        s.append("scelta")
    elif tipo == "Slider":
        s.append(f"da {_numero(_attributo(AS, el, 'AXMinValue')) or 0} a {_numero(_attributo(AS, el, 'AXMaxValue')) or 100}")
    if tipo != "Text" and cose["AXEnabled"] in (False, 0):
        s.append("spento")
    return ", ".join(s)


def _numero(v) -> str:
    try:
        return f"{float(v):g}"
    except (TypeError, ValueError):
        return ""


# ------------------------------------------------------------------ i menu in alto: ogni programma ci tiene tutti i suoi comandi

def _figli(AS, el) -> list:
    return list(_attributo(AS, el, "AXChildren") or [])


def _barra(AS, app) -> list:
    """I menu in alto del programma davanti, senza quello della mela (spegni, esci dalla sessione: non e' roba sua)."""
    return _figli(AS, _attributo(AS, app, "AXMenuBar"))[1:] if app is not None else []


def _in_un_posto(AS, el) -> dict | None:
    punto, grande = _coppia(AS, _attributo(AS, el, "AXPosition"), "punto"), _coppia(AS, _attributo(AS, el, "AXSize"), "misura")
    nome = _testo(_attributo(AS, el, "AXTitle"))
    if not nome or not punto or not grande or grande[0] < 4 or grande[1] < 4:
        return None
    return {"n": nome, "t": "MenuItem", "x": round(punto[0] + grande[0] / 2), "y": round(punto[1] + grande[1] / 2), "p": False, "v": "", "c": False,
            "s": "spento" if _attributo(AS, el, "AXEnabled") in (False, 0) else ""}


def _menu_in_alto(AS, app) -> tuple[list[dict], list[dict]]:
    """(le voci dei menu aperti adesso, i nomi dei menu in alto)."""
    aperte, nomi = [], []

    def dentro(el, profondo: int) -> None:  # il menu di questa voce, se e' aperto
        for menu in _figli(AS, el):
            if profondo < 4 and _testo(_attributo(AS, menu, "AXRole")) == "AXMenu":
                for voce in _figli(AS, menu)[:80]:
                    e = _in_un_posto(AS, voce)
                    if e:
                        aperte.append(e)
                    if _attributo(AS, voce, "AXSelected"):
                        dentro(voce, profondo + 1)
    for voce in _barra(AS, app)[:20]:
        e = _in_un_posto(AS, voce)
        if e:
            nomi.append({**e, "b": True})
        if _attributo(AS, voce, "AXSelected"):
            dentro(voce, 0)
    return aperte, nomi


def _scorciatoia(AS, voce) -> str:
    tasto = _testo(_attributo(AS, voce, "AXMenuItemCmdChar"))
    try:
        come = int(_attributo(AS, voce, "AXMenuItemCmdModifiers") or 0)
    except (TypeError, ValueError):
        come = 0
    return "+".join([n for bit, n in ((4, "ctrl"), (2, "opzione"), (1, "maiusc")) if come & bit] + ([] if come & 8 else ["cmd"]) + [tasto.lower()]) if tasto else ""


def voci_menu(massimo: int = 600, secondi: float = 2.5) -> list[dict]:
    """Tutte le voci dei menu del programma davanti, anche se sono chiusi (vedi menu.py)."""
    AS = _ax()
    if AS is None:
        return []
    voci, fine = [], time.time() + secondi

    def scendi(el, via: list[str]) -> None:
        for f in _figli(AS, el)[:120]:
            if len(voci) >= massimo or time.time() > fine:
                return
            if _testo(_attributo(AS, f, "AXRole")) == "AXMenu":
                scendi(f, via)
                continue
            nome = _testo(_attributo(AS, f, "AXTitle"))
            if not nome:
                continue
            if _figli(AS, f) and len(via) < 5:
                scendi(f, [*via, nome])
            else:
                voci.append({"via": [*via, nome], "tasti": _scorciatoia(AS, f), "chi": f,
                             "s": "spento" if _attributo(AS, f, "AXEnabled") in (False, 0) else "spuntata" if _testo(_attributo(AS, f, "AXMenuItemMarkChar")) else ""})
    for voce in _barra(AS, _app_davanti(AS)[0]):
        nome = _testo(_attributo(AS, voce, "AXTitle"))
        if nome:
            scendi(voce, [nome])
    return voci


def premi_menu(voce: dict) -> None:
    AS = _ax()
    AS.AXUIElementSetMessagingTimeout(voce["chi"], 2.0)  # una voce che apre una finestra risponde solo quando la si chiude
    AS.AXUIElementPerformAction(voce["chi"], "AXPress")


def le_date():
    from . import campi_data_mac
    return campi_data_mac


def da_dentro():
    """Chi usa un programma senza mouse, qui."""
    from . import senza_mouse_mac
    return senza_mouse_mac


def le_finestre_dei_file():
    from . import finestra_file_mac
    return finestra_file_mac


def imposta(e: dict, testo: str) -> str | None:
    """Un menu a tendina o un cursore, regolati come fa VoiceOver (vedi elementi.imposta)."""
    from . import elementi
    AS = _ax()
    try:
        errore, el = (0, e["io"]) if e.get("io") is not None else AS.AXUIElementCopyElementAtPosition(_app_davanti(AS)[0], float(e["x"]), float(e["y"]), None)
        ruolo = _testo(_attributo(AS, el, "AXRole")) if not errore and el is not None else ""
        if ruolo == "AXSlider":
            v = elementi.quanto(e, testo)
            if AS.AXUIElementSetAttributeValue(el, "AXValue", v) != 0:
                return None
            return f"Messo «{e['n'][:50]}» a {float(_attributo(AS, el, 'AXValue')):g}"
        if ruolo != "AXPopUpButton":
            return None
        AS.AXUIElementSetMessagingTimeout(el, 0.3)  # finche' il menu e' aperto il programma non risponde
        AS.AXUIElementPerformAction(el, "AXPress")
        AS.AXUIElementSetMessagingTimeout(el, 1.5)
        menu, voci, fine = None, [], time.time() + 2
        while not voci and time.time() < fine:
            time.sleep(0.08)
            menu = next((f for f in _figli(AS, el) if _testo(_attributo(AS, f, "AXRole")) == "AXMenu"), None)
            voci = [{"n": _testo(_attributo(AS, f, "AXTitle")), "chi": f} for f in _figli(AS, menu)] if menu is not None else []
        if not voci:
            return None
        try:
            giusta = elementi.la_voce(e, voci, testo)
        except elementi.Errore:
            AS.AXUIElementPerformAction(menu, "AXCancel")
            raise
        AS.AXUIElementPerformAction(giusta["chi"], "AXPress")
        fine = time.time() + 1.5  # il menu lampeggia e poi si chiude: un clic dato intanto servirebbe solo a chiuderlo
        while time.time() < fine and any(_testo(_attributo(AS, f, "AXRole")) == "AXMenu" for f in _figli(AS, el)):
            time.sleep(0.05)
        time.sleep(0.12)
        return f"Scelto «{giusta['n'][:60]}» in «{e['n'][:50]}»"
    except elementi.Errore:
        raise
    except Exception:  # noqa: BLE001 - un menu fatto a modo suo: si usano mouse e tastiera
        return None


def _in_quel_punto(e: dict):
    """L'elemento vero sotto quel punto dello schermo, o quello che lo contiene, dello stesso tipo."""
    AS = _ax()
    errore, el = AS.AXUIElementCopyElementAtPosition(_app_davanti(AS)[0], float(e["x"]), float(e["y"]), None)
    for _ in range(4):
        if errore or el is None:
            break
        ruolo = _testo(_attributo(AS, el, "AXRole"))
        if ("TabItem" if _testo(_attributo(AS, el, "AXSubrole")) == "AXTabButton" else RUOLI.get(ruolo)) == e["t"]:
            return AS, el
        el = _attributo(AS, el, "AXParent")
    raise ErroreMac("Quel comando non c'e' piu'.")


def scegli(AS, el) -> bool:
    """Sceglie quella riga di un elenco, e solo lei, come un clic: con altre rimaste scelte un «Elimina» premuto dopo le toglierebbe tutte. False = non si puo'."""
    riga = el
    for _ in range(3):   # la riga di una tabella tiene insieme le sue caselle: si sceglie lei
        if riga is None or _testo(_attributo(AS, riga, "AXRole")) == "AXRow":
            break
        riga = _attributo(AS, riga, "AXParent")
    for chi in (riga, el):
        if chi is None or AS.AXUIElementSetAttributeValue(chi, "AXSelected", True) != 0:
            continue
        elenco, fine = _attributo(AS, chi, "AXParent"), time.monotonic() + 0.3
        scelte = lambda: _attributo(AS, elenco, "AXSelectedRows") or []  # noqa: B023, E731
        if len(scelte()) > 1:
            AS.AXUIElementSetAttributeValue(elenco, "AXSelectedRows", [chi])
        while time.monotonic() < fine:
            if _attributo(AS, chi, "AXSelected") in (True, 1) and len(scelte()) <= 1:
                return True
            time.sleep(0.03)
    return False


def senza_clic(e: dict) -> bool:
    """Spunta, sceglie o apre come fa VoiceOver, senza mouse (vedi elementi.senza_clic)."""
    try:
        AS, el = _in_quel_punto(e)
        if e["t"] in ("ListItem", "TreeItem", "DataItem"):
            return scegli(AS, el)
        return AS.AXUIElementPerformAction(el, "AXPress") == 0
    except Exception:  # noqa: BLE001
        return False


def metti(e: dict, testo: str) -> bool:
    """Il testo dritto nel campo, senza tastiera (vedi elementi.metti)."""
    try:
        AS, el = _in_quel_punto(e)
        return AS.AXUIElementSetAttributeValue(el, "AXValue", testo) == 0
    except Exception:  # noqa: BLE001
        return False


_COSE = ("AXRole", "AXSubrole", "AXPosition", "AXSize", "AXTitle", "AXDescription", "AXValue", "AXPlaceholderValue", "AXHelp", "AXFocused",
         "AXEnabled", "AXSelected")


def _quella_finestra(AS, numero: int):
    """(l'app, il suo processo, il suo nome, la finestra) di una finestra che non e' davanti: si riconosce da dove sta."""
    f = next((w for w in finestre() if w["numero"] == numero), None)
    if f is None:
        raise ErroreMac("Quella finestra non c'e' piu'.")
    if q := le_finestre_dei_file()._la_finestra(numero):
        return q[1], f["pid"], f["app"], q[2]
    app = AS.AXUIElementCreateApplication(f["pid"])
    for w in _attributo(AS, app, "AXWindows") or []:
        x, y = _coppia(AS, _attributo(AS, w, "AXPosition"), "punto") or (-9999, -9999)
        if abs(x - f["x"]) < 4 and abs(y - f["y"]) < 4:
            return app, f["pid"], f["app"], w
    sua = _attributo(AS, app, "AXFocusedWindow") or _attributo(AS, app, "AXMainWindow")
    if sua is None:
        raise ErroreMac("Quella finestra non si lascia leggere.")
    return app, f["pid"], f["app"], sua


def _menu_sotto_il_mouse(AS) -> list:
    """Il menu del tasto destro di molti programmi non sta fra le loro finestre: si apre accanto al mouse, e li' lo si trova."""
    try:
        px, py = posizione()
        for dx, dy in ((8, 9), (8, -9), (-8, 9), (-8, -9)):
            errore, el = AS.AXUIElementCopyElementAtPosition(AS.AXUIElementCreateSystemWide(), float(px + dx), float(py + dy), None)
            for _ in range(4):
                if errore or el is None:
                    break
                ruolo = _testo(_attributo(AS, el, "AXRole"))
                if ruolo == "AXMenu":
                    return [el]
                if ruolo not in ("AXMenuItem", "AXStaticText", "AXGroup"):
                    break
                el = _attributo(AS, el, "AXParent")
    except Exception:  # noqa: BLE001 - senza, si legge quello che si leggeva prima
        pass
    return []


def puntato(x: float | None = None, y: float | None = None) -> list[dict]:
    """Quello che c'e' in quel punto (senza punto: dov'e' il cursore) e chi lo contiene, come pc_guardia.puntato; [] = non si sa."""
    AS = _ax()
    if AS is None:
        return []
    from . import gesti_delicati
    schermata = False
    if x is None:
        app, pid, nome_app = _app_davanti(AS)
        nome_app = nome_vero(pid) or nome_app
        el, schermata = _attributo(AS, app, "AXFocusedUIElement"), gesti_delicati.e_un_terminale(nome_app)  # li' il «valore» e' tutto lo schermo, non la riga
    else:
        errore, el = AS.AXUIElementCopyElementAtPosition(AS.AXUIElementCreateSystemWide(), float(x), float(y), None)
        el, nome_app = (el, _di_che_app(AS, el)) if errore == 0 and el is not None else (None, "")
    trovati = []
    while el is not None and len(trovati) < 4:
        ruolo, sotto = _testo(_attributo(AS, el, "AXRole")), _testo(_attributo(AS, el, "AXSubrole"))
        segreto = "AXSecureTextField" in (ruolo, sotto)
        trovati.append({"t": RUOLI.get(sotto) or RUOLI.get(ruolo) or "", "n": _nome(AS, el, ruolo), "p": segreto,
                        "v": "" if segreto or schermata or trovati or x is not None else _testo(_attributo(AS, el, "AXValue"))[:4000]})
        sopra = _attributo(AS, el, "AXParent")
        # A colonne ogni file e' un gruppo dentro un elenco.
        if nome_app == "Finder" and (ruolo in _DEL_FILE or ruolo == "AXGroup" and _testo(_attributo(AS, sopra, "AXRole")) == "AXList") and (file := _file(AS, el)):
            trovati[-1].update(n=_come_si_chiama(file), file="vero" if "/" in file else "letto")
        el = sopra
    return trovati


def _di_che_app(AS, el) -> str:
    try:
        errore, pid = AS.AXUIElementGetPid(el, None)
        return (nome_vero(pid) or _testo(_attributo(AS, AS.AXUIElementCreateApplication(int(pid)), "AXTitle"))) if errore == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def nome_vero(pid: int) -> str:
    """Il nome di un'app com'e' scritto sul disco: quello che si vede cambia con la lingua del Mac («Terminale», «ターミナル»). "" = non si sa."""
    try:
        import ctypes
        dove = ctypes.create_string_buffer(4096)
        lungo = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidpath(int(pid), dove, 4096)
        parti = dove.raw[:max(0, lungo)].decode("utf-8", "replace").split("/")
        return next((p[:-4] for p in reversed(parti) if p.endswith(".app")), parti[-1])
    except (OSError, AttributeError, TypeError, ValueError):
        return ""


def interroga(limite: int = 600, nascosti: bool = False, secondi: float = 3.0, finestra: int = 0) -> dict:
    """I pulsanti, i campi e i testi della finestra davanti (o di quella col numero «finestra»), come su Windows:
    {"finestra": "Titolo — App", "elementi": [{"n", "t", "x", "y", "p", "v", "c"}]}."""
    AS = _ax()
    if AS is None:
        raise ErroreMac("Su questo Mac manca il componente per leggere le finestre: aggiorna Jack (o usa "
                        "pc_guarda_schermo).")
    try:
        fidato = bool(AS.AXIsProcessTrusted())
    except Exception:  # noqa: BLE001
        fidato = True
    if not fidato:
        controlla_accessibilita()
    dietro = bool(finestra)
    if dietro:
        app, pid, nome_app, finestra = _quella_finestra(AS, finestra)
    else:
        app, pid, nome_app = _app_davanti(AS)
        finestra = None
    _accendi(AS, app, pid, nome_app)
    finestra = finestra or _attributo(AS, app, "AXFocusedWindow") or _attributo(AS, app, "AXMainWindow")
    if finestra is None:
        finestre_app = _attributo(AS, app, "AXWindows") or []
        finestra = finestre_app[0] if finestre_app else None
    aperte, in_alto = ([], []) if nascosti or dietro else _menu_in_alto(AS, app)
    if finestra is None:  # un programma aperto senza finestre: restano i suoi menu
        return {"finestra": nome_app, "app": nome_app, "elementi": [*aperte, *in_alto]}
    titolo = _testo(_attributo(AS, finestra, "AXTitle"))
    origine = _coppia(AS, _attributo(AS, finestra, "AXPosition"), "punto") or (0.0, 0.0)
    misura = _coppia(AS, _attributo(AS, finestra, "AXSize"), "misura") or (1e6, 1e6)
    fx0, fy0, fx1, fy1 = origine[0], origine[1], origine[0] + misura[0], origine[1] + misura[1]
    # Il menu del tasto destro di solito sta nel programma, non nella finestra: si guarda per primo.
    menu_aperti = [] if nascosti or dietro else ([f for f in _figli(AS, app) if _testo(_attributo(AS, f, "AXRole")) == "AXMenu"]
                                                 or ([] if aperte else _menu_sotto_il_mouse(AS)))
    elementi, coda, visitati, fine = [], [*menu_aperti, finestra], 0, time.time() + secondi
    while coda and len(elementi) < limite and visitati < 4000 and time.time() < fine:
        el = coda.pop(0)
        visitati += 1
        cose = _tutti(AS, el, _COSE)
        ruolo = _testo(cose["AXRole"])
        sotto = _testo(cose["AXSubrole"])
        data = le_date().leggi(AS, el, cose) if ruolo.startswith(("AXDate", "AXTime")) else None
        tipo = "Edit" if data else "TabItem" if sotto == "AXTabButton" else RUOLI.get(sotto) or RUOLI.get(ruolo)
        if data:
            figli = []   # le sue freccine
        elif ruolo in ("AXTable", "AXOutline", "AXList"):  # negli elenchi lunghi bastano le righe che si vedono
            figli = _attributo(AS, el, "AXVisibleRows") or _attributo(AS, el, "AXVisibleChildren") \
                or _attributo(AS, el, "AXChildren") or []
        else:
            figli = _attributo(AS, el, "AXChildren") or []
        coda.extend(list(figli)[:300])
        if not tipo:
            continue
        punto = _coppia(AS, cose["AXPosition"], "punto")
        grande = _coppia(AS, cose["AXSize"], "misura")
        if not punto or not grande or grande[0] < 4 or grande[1] < 4:
            continue
        x, y = punto[0] + grande[0] / 2, punto[1] + grande[1] / 2
        if ruolo == "AXStaticText" and titolo and y < fy0 + 40 and _testo(cose["AXValue"]) == titolo:
            continue  # il titolo della finestra: «Salva» prendeva lui, e non il pulsante
        if not nascosti and tipo != "MenuItem" and not (fx0 <= x <= fx1 and fy0 <= y <= fy1):
            continue  # fuori dalla finestra (scorso via): non si vede. Un menu aperto invece puo' uscire dal bordo
        password = sotto == "AXSecureTextField" or ruolo == "AXSecureTextField"
        nome = _nome(AS, el, ruolo, cose)
        if ruolo == "AXRow" and not nome:
            nome = _testo_della_riga(AS, el)
        valore, legge = "", False
        if tipo in ("Edit", "Document", "ComboBox") and not password:
            legge = isinstance(cose["AXValue"], str)
            valore = _testo(cose["AXValue"])
            if valore == nome:
                valore = ""
        elif tipo == "Slider":
            valore = _numero(cose["AXValue"])
        elementi.append({"n": nome, "t": tipo, "x": round(x), "y": round(y), "p": password, "v": valore[:300],
                         "z": (round(punto[0]), round(punto[1]), round(punto[0] + grande[0]), round(punto[1] + grande[1])),
                         "c": bool(cose["AXFocused"]), "s": _stato(AS, el, tipo, ruolo, cose), **({"l": True} if legge else {}),
                         **({"su": True} if tipo == "MenuItem" else {}), **({"io": el} if dietro else {}), **(data or {})})
    dei_file = None if nascosti or dietro else le_finestre_dei_file().segna(AS, finestra, elementi)   # «Apri», «Salva con nome»: qual e' il campo del nome
    elementi.sort(key=lambda e: not e.get("su"))  # prima quello che sta sopra
    if titolo and nome_app and nome_app.lower() not in titolo.lower():
        nome_finestra_ = f"{titolo} — {nome_app}"
    else:
        nome_finestra_ = titolo or nome_app
    return {"finestra": nome_finestra_, "app": nome_app, "elementi": [*aperte, *elementi, *in_alto], **({"di_file": dei_file} if dei_file else {})}
