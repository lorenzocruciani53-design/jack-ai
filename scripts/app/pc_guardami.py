"""«Guardami e rifallo» — la parte che gira sul PC (Jack per Windows).

Mentre l'utente fa una cosa a mano, Jack fa una foto dello schermo a ogni clic del mouse e a ogni Invio
(col punto del clic segnato in rosso), più una ogni tanto se lo schermo cambia da solo. NON registra i tasti
premuti: quello che l'utente scrive si vede solo nelle foto. Si ferma da solo dopo 3 minuti o 30 foto.
Alla fine le foto vanno a Jack online, che ne ricava i passi (app/guardami.py)."""
from __future__ import annotations

import base64
import ctypes
import hashlib
import io
import sys
import threading
import time

DURATA_MASSIMA = 180
FOTO_MASSIME = 30
LARGO = 1000
OGNI_SECONDI = 5.0  # senza clic: una foto ogni tanto, solo se lo schermo è cambiato
WINDOWS = sys.platform == "win32"
_TASTO_SINISTRO, _TASTO_INVIO = 0x01, 0x0D

_stato: dict = {"attiva": False, "foto": [], "inizio": 0.0, "filo": None, "fine": threading.Event()}
_serratura = threading.Lock()


def _premuto(codice: int) -> bool:
    return bool(ctypes.windll.user32.GetAsyncKeyState(codice) & 0x8000) if WINDOWS else False


def _foto(tipo: str) -> None:
    from PIL import Image, ImageDraw

    from . import pc_schermo
    img, (sx, sy, _sw, _sh) = pc_schermo._cattura()
    scala = min(1.0, LARGO / img.width)
    punto = pc_schermo._cursore()
    if scala < 1:
        img = img.resize((round(img.width * scala), round(img.height * scala)), Image.BILINEAR)
    if punto and tipo == "clic":
        x, y = (punto[0] - sx) * scala, (punto[1] - sy) * scala
        ImageDraw.Draw(img).ellipse([x - 14, y - 14, x + 14, y + 14], outline="#ff2d2d", width=4)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=50)
    dati = buf.getvalue()
    piccola = img.resize((32, 18)).tobytes()
    with _serratura:
        foto = _stato["foto"]
        if tipo == "cambio" and foto and foto[-1].get("impronta") == hashlib.md5(piccola).hexdigest():
            return
        foto.append({"t": round(time.monotonic() - _stato["inizio"], 1), "tipo": tipo,
                     "finestra": pc_schermo.finestra_davanti(), "impronta": hashlib.md5(piccola).hexdigest(),
                     "img": "data:image/jpeg;base64," + base64.b64encode(dati).decode()})


def _giro() -> None:
    giu = {_TASTO_SINISTRO: False, _TASTO_INVIO: False}
    ultima = time.monotonic()
    try:
        _foto("inizio")
    except Exception:  # noqa: BLE001 - senza la prima foto si prova comunque con le altre
        pass
    while not _stato["fine"].is_set():
        adesso = time.monotonic()
        if adesso - _stato["inizio"] > DURATA_MASSIMA or len(_stato["foto"]) >= FOTO_MASSIME:
            break
        for codice, tipo in ((_TASTO_SINISTRO, "clic"), (_TASTO_INVIO, "invio")):
            ora = _premuto(codice)
            if ora and not giu[codice]:
                try:
                    _foto(tipo)
                    ultima = time.monotonic()
                except Exception:  # noqa: BLE001
                    pass
            giu[codice] = ora
        if adesso - ultima > OGNI_SECONDI:
            try:
                _foto("cambio")
            except Exception:  # noqa: BLE001
                pass
            ultima = time.monotonic()
        time.sleep(0.03)
    _stato["attiva"] = False


def inizia() -> dict:
    if not WINDOWS:
        return {"ok": False, "errore": "«Guardami» per ora funziona solo su Windows."}
    with _serratura:
        if _stato["attiva"]:
            return {"ok": True, "gia": True}
        _stato.update(attiva=True, foto=[], inizio=time.monotonic())
        _stato["fine"].clear()
    filo = threading.Thread(target=_giro, name="jack-guardami", daemon=True)
    _stato["filo"] = filo
    filo.start()
    return {"ok": True, "secondi": DURATA_MASSIMA, "foto": FOTO_MASSIME}


def fine() -> dict:
    _stato["fine"].set()
    filo = _stato.get("filo")
    if filo:
        filo.join(timeout=3)
    try:
        _foto("fine")
    except Exception:  # noqa: BLE001
        pass
    with _serratura:
        foto = [{k: v for k, v in f.items() if k != "impronta"} for f in _stato["foto"]]
        _stato.update(attiva=False, foto=[])
    return {"ok": True, "foto": foto}


def stato() -> dict:
    return {"ok": True, "attiva": _stato["attiva"], "foto": len(_stato["foto"]),
            "secondi": round(time.monotonic() - _stato["inizio"]) if _stato["attiva"] else 0}


def esegui(nome: str) -> dict:
    return {"guardami_inizia": inizia, "guardami_fine": fine, "guardami_stato": stato}[nome]()
