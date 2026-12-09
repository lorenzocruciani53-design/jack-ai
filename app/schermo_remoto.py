"""Controllo remoto del PC in tempo reale dal telefono (come AnyDesk/TeamViewer): video
vero dello schermo (non foto a intervalli) + click/testo, sulla stessa rete Wi-Fi di casa
usata già da "Jack sul telefono" (vedi telefono.py). Gratis: niente WebRTC/STUN/TURN,
solo un flusso continuo di fotogrammi JPEG su WebSocket (semplice, niente server esterni,
funziona benissimo sulla stessa rete locale).

ATTENZIONE - rischio reale: chi si collega può vedere tutto lo schermo e muovere il mouse
e scrivere come se fosse seduto al PC. Per questo, oltre alla rete locale e all'account
sviluppatore, serve un interruttore apposta nelle impostazioni (controllo_remoto_video,
spento di default) che va acceso dal PC stesso (stesso schema di "Jack sul telefono").
"""
from __future__ import annotations

import io
import time

_ULTIMA_ATTIVITA: dict[str, float] = {}


def disponibile() -> bool:
    try:
        import mss  # noqa: F401
        import pyautogui  # noqa: F401
    except Exception:  # su un server senza schermo (es. Render) l'import può fallire: niente di grave
        return False
    return True


def dimensioni_schermo() -> tuple[int, int]:
    import pyautogui

    return pyautogui.size()


def cattura_frame(larghezza: int = 960, qualita: int = 55) -> bytes:
    """Un fotogramma JPEG dello schermo principale, ridimensionato. Richiamata di
    continuo (vedi main.py, ws_schermo) per ottenere un flusso live."""
    import mss
    from PIL import Image

    with mss.MSS() as sct:
        mon = sct.monitors[1]
        shot = sct.grab(mon)
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    if larghezza and img.width > larghezza:
        altezza = round(img.height * larghezza / img.width)
        img = img.resize((larghezza, altezza))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=qualita)
    return buf.getvalue()


def _coordinate_reali(x_rel: float, y_rel: float) -> tuple[int, int]:
    larghezza, altezza = dimensioni_schermo()
    x = max(0, min(larghezza - 1, round(x_rel * larghezza)))
    y = max(0, min(altezza - 1, round(y_rel * altezza)))
    return x, y


def _pyautogui():
    import pyautogui

    pyautogui.FAILSAFE = False  # il controllo arriva da un altro dispositivo: lo stop è sulla pagina del telefono
    pyautogui.PAUSE = 0
    return pyautogui


def muovi(x_rel: float, y_rel: float) -> None:
    x, y = _coordinate_reali(x_rel, y_rel)
    _pyautogui().moveTo(x, y)


def click(x_rel: float, y_rel: float, tasto: str = "sinistro", doppio: bool = False) -> None:
    x, y = _coordinate_reali(x_rel, y_rel)
    pulsante = {"sinistro": "left", "destro": "right"}.get(tasto, "left")
    pg = _pyautogui()
    if doppio:
        pg.doubleClick(x, y, button=pulsante)
    else:
        pg.click(x, y, button=pulsante)


def scorri(x_rel: float, y_rel: float, delta: int) -> None:
    x, y = _coordinate_reali(x_rel, y_rel)
    pg = _pyautogui()
    pg.moveTo(x, y)
    pg.scroll(delta)


MAX_TESTO = 500


def scrivi(testo: str) -> None:
    _pyautogui().typewrite(str(testo)[:MAX_TESTO], interval=0.01)


_TASTI_VALIDI = {
    "invio": "enter", "tab": "tab", "backspace": "backspace", "canc": "delete",
    "esc": "esc", "freccia_su": "up", "freccia_giu": "down", "freccia_sinistra": "left",
    "freccia_destra": "right", "home": "home", "fine": "end",
}


def tasto(nome: str) -> bool:
    """Un tasto speciale (non un carattere): True se riconosciuto ed eseguito."""
    vero_nome = _TASTI_VALIDI.get(nome)
    if not vero_nome:
        return False
    _pyautogui().press(vero_nome)
    return True


def segna_attivita(username: str) -> None:
    _ULTIMA_ATTIVITA[username] = time.time()
