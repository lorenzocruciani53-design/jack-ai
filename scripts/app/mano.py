"""Il mouse e' uno solo: se lo prende l'utente, Jack aspetta (come con AnyDesk).

Jack si segna quando ha toccato lui mouse e tastiera l'ultima volta: un input arrivato dopo e'
dell'utente. Allora si ferma, aspetta che lo lasci per RIPOSO secondi e riparte. Se nel frattempo
lo schermo e' cambiato (finestra chiusa o ridotta) non agisce alla cieca: torna a guardare.
"""
from __future__ import annotations

import os
import time

from . import cornice, mac

RIPOSO = 2.0    # secondi di mouse e tastiera fermi prima di ripartire
ATTESA = 90     # oltre, restituisce la parola al modello (che puo' richiamare lo strumento)
MARGINE = 20    # millisecondi: l'orologio di Windows ha scatti di circa 16
WINDOWS = os.name == "nt"

_mio = 0                 # istante (ms di Windows) dell'ultimo input fatto da Jack
_foto = None             # (miniatura, finestra) dell'ultima volta che ha guardato
_posto = None            # dove Jack ha lasciato il cursore


class Occupato(Exception):
    """L'utente non lascia il PC."""


class Fermato(Exception):
    """L'utente ha premuto «Ferma» mentre Jack aspettava."""


class Cambiato(Exception):
    """L'utente ha usato il PC e lo schermo non e' piu' quello che Jack aveva visto."""


# ------------------------------------------------------------------ Windows (le prove li sostituiscono)

def _adesso() -> int:
    import ctypes
    return ctypes.windll.kernel32.GetTickCount()


def _ultimo_input() -> int:
    import ctypes
    from ctypes import wintypes

    class Ultimo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    u = Ultimo(ctypes.sizeof(Ultimo), 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(u))
    return u.dwTime


def _tasti_del_mouse_giu() -> bool:
    import ctypes
    return any(ctypes.windll.user32.GetAsyncKeyState(t) & 0x8000 for t in (1, 2, 4))


def _cursore() -> tuple[int, int]:
    if mac.SU_MAC:  # sul Mac: Quartz (vedi app/mac.py)
        return mac.posizione()
    import ctypes
    from ctypes import wintypes
    p = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def _sposta(x: int, y: int) -> None:
    if mac.SU_MAC:
        mac.sposta(x, y)
        return
    import ctypes
    ctypes.windll.user32.SetCursorPos(x, y)


def _finestra() -> tuple:
    """La finestra in primo piano: quale, dov'e' e se e' ridotta a icona."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    h = u.GetForegroundWindow()
    r = wintypes.RECT()
    u.GetWindowRect(wintypes.HWND(h), ctypes.byref(r))
    return h, r.left, r.top, r.right, r.bottom, bool(u.IsIconic(wintypes.HWND(h)))


def _miniatura() -> bytes:
    import mss
    from PIL import Image
    with mss.mss() as sct:
        grezzo = sct.grab(sct.monitors[1])
    im = Image.frombytes("RGB", grezzo.size, grezzo.bgra, "raw", "BGRX")
    return im.convert("L").resize((192, 108), Image.BILINEAR).tobytes()


# ------------------------------------------------------------------ chi ha il cursore

def mio() -> None:
    """Da chiamare subito dopo che Jack ha mosso il mouse o premuto tasti."""
    global _mio, _posto
    if WINDOWS:
        _mio, _posto = _adesso(), _cursore()


def guardato() -> None:
    """Jack ha appena visto lo schermo: e' questo che si aspetta di ritrovare."""
    global _foto
    if not WINDOWS:
        return
    try:
        _foto = (_miniatura(), _finestra())
    except Exception:  # senza foto si va avanti lo stesso
        _foto = None
    mio()


def nuova_richiesta() -> None:
    global _foto
    _foto = None
    mio()


def toccato() -> bool:
    """L'utente ha usato mouse o tastiera dopo l'ultima cosa fatta da Jack?"""
    if not WINDOWS:
        return False
    # L'orologio di Windows riparte da zero ogni 49 giorni: la differenza si fa "in tondo".
    return MARGINE < ((_ultimo_input() - _mio) & 0xFFFFFFFF) < 0x80000000


def _fermo_da() -> float:
    if _tasti_del_mouse_giu():  # sta trascinando
        return 0.0
    return ((_adesso() - _ultimo_input()) & 0xFFFFFFFF) / 1000


def aspetta(preso: bool = False) -> None:
    """Se l'utente sta usando il PC, resta in pausa finche' non lo lascia.
    preso=True quando lo si e' gia' visto afferrare il cursore."""
    if not WINDOWS or not (preso or toccato()):
        return
    inizio = time.time()
    try:
        while (quanto := _fermo_da()) < RIPOSO:
            cornice.pausa(RIPOSO - quanto)
            if cornice.fermato():
                raise Fermato()
            if time.time() - inizio > ATTESA:
                raise Occupato()
            time.sleep(0.1)
    finally:
        cornice.pausa(0)


def aspetta_squadra() -> None:
    """Le mani del browser di Jack (pc_browser) non toccano mouse e tastiera veri, quindi «toccato» non vale per
    loro: si fermano mentre l'utente li sta usando (fermi da meno di RIPOSO secondi) e ripartono quando li lascia."""
    if not WINDOWS or _fermo_da() >= RIPOSO:
        return
    inizio = time.time()
    try:
        while (quanto := _fermo_da()) < RIPOSO:
            cornice.pausa(RIPOSO - quanto)
            if cornice.fermato():
                raise Fermato()
            if time.time() - inizio > ATTESA:
                raise Occupato()
            time.sleep(0.1)
    finally:
        cornice.pausa(0)


def schermo_cambiato() -> bool:
    if not _foto:
        return False
    try:
        prima, finestra = _foto
        if _finestra() != finestra:
            return True
        ora = _miniatura()
    except Exception:
        return False
    diversi = sum(1 for a, b in zip(prima, ora) if abs(a - b) > 25)
    return diversi > len(prima) * 0.04


def prima_di_agire(tastiera: bool = False, preso: bool = False) -> None:
    """Prima di un clic o di scrivere: se l'utente e' intervenuto si aspetta, e se intanto e'
    cambiato qualcosa si torna a guardare invece di cliccare alla cieca."""
    if not WINDOWS or not (preso or toccato()):
        return
    aspetta(preso=True)
    spostato = bool(_posto) and max(abs(a - b) for a, b in zip(_cursore(), _posto)) > 12
    # Per scrivere conta anche dove ha portato il mouse: puo' aver cliccato altrove.
    if schermo_cambiato() or (tastiera and spostato):
        raise Cambiato()
    mio()


def muovi(x: int, y: int, durata: float) -> None:
    """Porta il cursore in (x, y) scorrendo; se l'utente lo afferra, lo lascia fare e poi riprende."""
    for _ in range(20):
        x0, y0 = _cursore()
        passi = max(1, int(durata / 0.012))
        for i in range(1, passi + 1):
            q = i / passi
            q = 2 * q * q if q < 0.5 else 1 - (-2 * q + 2) ** 2 / 2
            punto = (round(x0 + (x - x0) * q), round(y0 + (y - y0) * q))
            _sposta(*punto)
            mio()
            time.sleep(0.012)
            # l'ha preso l'utente (solo su Windows: sul Mac la posizione letta subito dopo puo' restare indietro)
            if WINDOWS and max(abs(a - b) for a, b in zip(_cursore(), punto)) > 4:
                break
        else:
            return
        prima_di_agire(preso=True)
    raise Occupato()
