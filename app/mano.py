"""Il mouse e' uno solo: se lo prende l'utente, Jack aspetta (come con AnyDesk).

Jack si segna quando ha toccato lui mouse e tastiera l'ultima volta: un input arrivato dopo e'
dell'utente. Allora si ferma, aspetta che lo lasci per RIPOSO secondi e riparte. Se nel frattempo
lo schermo e' cambiato (finestra chiusa o ridotta) non agisce alla cieca: torna a guardare.
Quando si sa per quale chat si lavora, la finestra di ogni chat la segue posto.py; qui restano i
passi interni (le schede da cliccare aprendo un sito, il disegno, la chiusura di un programma).
"""
from __future__ import annotations

import os
import time

from . import cornice, cornice_domanda, insieme, turno_schermo
from .strato import mac

RIPOSO = 2.0    # secondi di mouse e tastiera fermi prima di ripartire
ATTESA = 90     # oltre, restituisce la parola al modello (che puo' richiamare lo strumento)
MARGINE = 20    # millisecondi: l'orologio di Windows ha scatti di circa 16
MARGINE_ALTROVE = 120  # sul Mac e su Linux i gesti di Jack arrivano al sistema con un attimo di ritardo
WINDOWS = os.name == "nt"

_mio = 0                 # istante (ms di Windows) dell'ultimo input fatto da Jack, per una chat qualunque
_foto = None             # (miniatura, finestra) dell'ultima volta che ha guardato (chi non dice la chat)
_posto = None            # dove Jack ha lasciato il cursore
_dove = None             # la finestra davanti subito dopo l'ultimo input di Jack
_visto: dict[str, int] = {}  # per ogni chat, l'istante in cui ha guardato lo schermo l'ultima volta
_PARCHEGGIATA: set[str] = set()  # le chat che hanno chiesto mentre la freccia stava gia' in un angolo


class Occupato(Exception):
    """L'utente non lascia il PC."""


class Fermato(Exception):
    """L'utente ha premuto «Ferma» mentre Jack aspettava."""


class Cambiato(Exception):
    """L'utente ha usato il PC e lo schermo non e' piu' quello che Jack aveva visto."""


# ------------------------------------------------------------------ Windows (le prove li sostituiscono)

def _sente() -> bool:
    """Qui si sa quando l'utente tocca mouse e tastiera?"""
    return WINDOWS and not mac.altrove() or mac.altrove() and mac.fermo_da() is not None


def _adesso() -> int:
    if mac.altrove():
        return int(time.monotonic() * 1000) & 0xFFFFFFFF
    import ctypes
    return ctypes.windll.kernel32.GetTickCount()


def _ultimo_input() -> int:
    if mac.altrove():
        return (_adesso() - round((mac.fermo_da() or 0.0) * 1000)) & 0xFFFFFFFF
    import ctypes
    from ctypes import wintypes

    class Ultimo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    u = Ultimo(ctypes.sizeof(Ultimo), 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(u))
    return u.dwTime


def _tasti_del_mouse_giu() -> bool:
    if mac.altrove():
        return mac.mouse_premuto()
    import ctypes
    return any(ctypes.windll.user32.GetAsyncKeyState(t) & 0x8000 for t in (1, 2, 4))


def _cursore() -> tuple[int, int]:
    if mac.altrove():  # sul Mac: Quartz (vedi app/mac.py)
        return mac.posizione()
    import ctypes
    from ctypes import wintypes
    p = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def _sposta(x: int, y: int) -> None:
    if mac.altrove():
        mac.sposta(x, y)
        return
    import ctypes
    ctypes.windll.user32.SetCursorPos(x, y)


def _finestra() -> tuple:
    """La finestra in primo piano: quale, dov'e' e se e' ridotta a icona."""
    if mac.altrove():
        w = (mac.finestre() or [{}])[0]
        return w.get("numero"), *(round(w.get(k) or 0) for k in "xywh"), False
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    h = u.GetForegroundWindow()
    r = wintypes.RECT()
    u.GetWindowRect(wintypes.HWND(h), ctypes.byref(r))
    return h, r.left, r.top, r.right, r.bottom, bool(u.IsIconic(wintypes.HWND(h)))


def _miniatura() -> bytes:
    from PIL import Image

    from . import foto, pc_schermo
    im = foto.prendi(*pc_schermo._geometria())  # lo schermo dove c'e' la finestra davanti
    return im.convert("L").resize((192, 108), Image.BILINEAR).tobytes()


# ------------------------------------------------------------------ chi ha il cursore

def _viene_dopo(a: int, b: int) -> bool:
    """a e' venuto dopo b? L'orologio di Windows riparte da zero ogni 49 giorni: la differenza si fa «in tondo»."""
    return 0 < ((a - b) & 0xFFFFFFFF) < 0x80000000


def mio(in_viaggio: bool = False) -> None:
    """Da chiamare subito dopo che Jack ha mosso il mouse, premuto tasti o portato davanti una finestra. «in_viaggio»: il cursore sta ancora
    andando, dove sia la finestra lo si guarda all'arrivo."""
    global _mio, _posto, _dove
    if _sente():
        _mio, _posto = _adesso(), _cursore()
        if not in_viaggio or not mac.altrove():
            _dove = _finestra()


def ultimo_tocco() -> tuple[int, tuple | None]:
    """L'ultimo input fatto da questo Jack, da lasciare scritto per un altro Jack acceso sullo stesso PC."""
    return _mio, _posto


def riprendi(stato: dict) -> None:
    """Un altro Jack di questo PC ha mosso il mouse dopo di noi: quel tocco non e' dell'utente (vedi turno_schermo)."""
    global _mio, _posto, _dove
    if not _sente() or not stato.get("mio"):
        return
    suo = int(stato["mio"])
    if _viene_dopo(suo, _adesso()):
        return  # piu' in la' di adesso: e' di prima che il PC si riavviasse
    if not _mio or _viene_dopo(suo, _mio):
        _mio, _posto, _dove = suo, tuple(stato["posto"]) if stato.get("posto") else None, None


def adesso() -> int | None:
    """L'istante di adesso, sull'orologio di mouse e tastiera (None: qui non si sa)."""
    return _adesso() if _sente() else None


def visto(tick: int | None = None) -> None:
    """La chat di adesso ha appena guardato (o ha cominciato a farlo in «tick»): quello che l'utente ha fatto prima non
    conta piu', per lei."""
    chat = insieme.chat_adesso()
    if chat and _sente():
        if len(_visto) > 200:
            _visto.clear()
        _visto[chat] = _adesso() if tick is None else tick


def guardato() -> None:
    """Jack ha appena visto lo schermo: e' questo che si aspetta di ritrovare."""
    global _foto
    if not _sente():
        return
    try:
        _foto = (_miniatura(), _finestra())
    except Exception:  # senza foto si va avanti lo stesso
        _foto = None
    mio()


def _angoli() -> list[tuple[int, int]]:
    """Dove la freccia ferma tutto: sul Mac e su Linux solo in alto a sinistra, su Windows nei quattro angoli dello schermo principale (di adesso: si puo' staccare)."""
    if mac.altrove() or not WINDOWS or os.name != "nt":
        return [(0, 0)]
    import ctypes
    misura = ctypes.windll.user32.GetSystemMetrics
    largo, alto = misura(0) - 1, misura(1) - 1
    return [(0, 0), (largo, 0), (0, alto), (largo, alto)]


def mai_in_angolo(x: int, y: int) -> tuple[int, int]:
    """Lo stop d'emergenza e' la freccia in un angolo, e li' ce la porta solo l'utente (24/12/2026: Jack ha trascinato partendo da 0,0, si e' fermato da solo, ha rifiutato
    ogni altro gesto e ha dato la colpa all'utente). Un punto proprio nell'angolo diventa quello accanto."""
    for ax, ay in _angoli():
        if abs(x - ax) <= 2 and abs(y - ay) <= 2:
            return ax + (4 if ax <= 0 else -4), ay + (4 if ay <= 0 else -4)
    return x, y


def lascia_l_angolo() -> None:
    """Al primo gesto: se la freccia era nell'angolo gia' quando l'utente ha chiesto (c'e' chi la tiene li' per non vederla) non e' uno stop, la si sposta di poco."""
    if (chat := insieme.chat_adesso() or "") in _PARCHEGGIATA:
        _PARCHEGGIATA.discard(chat)
        qui = _cursore()
        if (accanto := mai_in_angolo(*qui)) != tuple(qui):
            _sposta(*accanto)
            mio()


def _segna_se_parcheggiata() -> None:
    chat = insieme.chat_adesso() or ""
    _PARCHEGGIATA.discard(chat)
    try:
        qui = _cursore()
        if mai_in_angolo(*qui) != tuple(qui):
            _PARCHEGGIATA.add(chat)
    except Exception:  # noqa: BLE001 - qui non si sa dove sia la freccia
        pass


def nuova_richiesta() -> None:
    global _foto
    _segna_se_parcheggiata()
    if insieme.chat_adesso():
        from . import posto
        posto.dimentica()
        visto()
        return
    _foto = None
    mio()


def toccato() -> bool:
    """L'utente ha usato mouse o tastiera dopo l'ultima cosa fatta da Jack (o dopo l'ultima volta che questa chat ha
    guardato)?"""
    if not _sente():
        return False
    prima = _visto.get(insieme.chat_adesso())
    if prima is None or _viene_dopo(_mio, prima):
        prima = _mio
    return (MARGINE_ALTROVE if mac.altrove() else MARGINE) < ((_ultimo_input() - prima) & 0xFFFFFFFF) < 0x80000000


def _fermo_da() -> float:
    if _tasti_del_mouse_giu():  # sta trascinando
        return 0.0
    return ((_adesso() - _ultimo_input()) & 0xFFFFFFFF) / 1000


def _finche_non_lascia(riposo: float, ancora) -> None:
    """In pausa finche' mouse e tastiera non stanno fermi «riposo» secondi (o «ancora» dice che non e' l'utente)."""
    inizio, limite = time.time(), min(ATTESA, turno_schermo.rimane())
    try:
        while ((quanto := _fermo_da()) < riposo or cornice_domanda.sotto_il_mouse()) and ancora():
            cornice.pausa(max(0.3, riposo - quanto))
            if cornice.fermato():
                raise Fermato()
            if time.time() - inizio > limite:
                raise Occupato()
            time.sleep(0.1)
    finally:
        cornice.pausa(0)


def aspetta(preso: bool = False, riposo: float = 0.0) -> None:
    """Se l'utente sta usando il PC, resta in pausa finche' non lo lascia per «riposo» secondi (senza: RIPOSO).
    preso=True quando lo si e' gia' visto afferrare il cursore."""
    if _sente() and (preso or toccato()):
        _finche_non_lascia(riposo or RIPOSO, lambda: True)


def _utente_al_lavoro() -> bool:
    """L'utente sta usando mouse o tastiera adesso? I movimenti di Jack, anche per un'altra chat, non contano."""
    if _fermo_da() >= RIPOSO:
        return False
    if cornice.in_pausa():
        return True  # un'altra chat l'ha visto prendere il mouse e sta aspettando
    if turno_schermo.in_corso():
        return False  # il mouse lo sta muovendo Jack
    riprendi(turno_schermo.leggi())
    return toccato()


def aspetta_squadra(davanti=lambda: True) -> None:
    """Le mani del browser di Jack (pc_browser) non toccano mouse e tastiera veri: si fermano solo mentre l'utente sta usando proprio
    la loro finestra («davanti» lo dice), e ripartono quando la lascia. Prima bastava che l'utente muovesse il mouse da un'altra
    parte, o che a muoverlo fosse Jack per un'altra chat: «intanto puoi continuare a lavorare» non era vero (22 e 23/12/2026)."""
    def disturba() -> bool:
        return _utente_al_lavoro() and davanti()
    if _sente() and disturba():
        _finche_non_lascia(RIPOSO, disturba)


def schermo_cambiato() -> bool:
    if insieme.chat_adesso():  # davanti c'e' un'altra finestra, o la stessa ma spostata, da quando Jack ha toccato
        return _dove is not None and _finestra() != _dove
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
    if not _sente() or not (preso or toccato()):
        return
    aspetta(preso=True)
    spostato = bool(_posto) and max(abs(a - b) for a, b in zip(_cursore(), _posto)) > 12
    # Per scrivere conta anche dove ha portato il mouse: puo' aver cliccato altrove.
    if schermo_cambiato() or (tastiera and spostato):
        raise Cambiato()
    mio()


def vai(x: int, y: int, durata: float) -> bool:
    """Porta il cursore in (x, y) scorrendo, in «durata» secondi al massimo: se e' vicino ci mette meno. False = a meta' strada l'ha
    preso l'utente."""
    x0, y0 = _cursore()
    durata = min(max(durata, 0.001), 0.1 + ((x - x0) ** 2 + (y - y0) ** 2) ** 0.5 / 3500)
    inizio, q = time.perf_counter(), 0.0
    while q < 1:
        q = min(1.0, (time.perf_counter() - inizio + 0.012) / durata)
        dove = 2 * q * q if q < 0.5 else 1 - (-2 * q + 2) ** 2 / 2  # parte piano, corre, rallenta
        punto = (round(x0 + (x - x0) * dove), round(y0 + (y - y0) * dove))
        _sposta(*punto)
        mio(in_viaggio=q < 1)
        time.sleep(0.012)
        # l'ha preso l'utente (solo su Windows: sul Mac la posizione letta subito dopo puo' restare indietro)
        if WINDOWS and not mac.altrove() and max(abs(a - b) for a, b in zip(_cursore(), punto)) > 4:
            return False
    return True


def muovi(x: int, y: int, durata: float) -> None:
    """Porta il cursore in (x, y); se l'utente lo afferra, lo lascia fare e poi riprende."""
    for _ in range(20):
        if vai(x, y, durata):
            return
        prima_di_agire(preso=True)
    raise Occupato()
