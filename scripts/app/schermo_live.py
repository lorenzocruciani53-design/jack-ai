"""La diretta dello schermo in Jack Code: un fotogramma alla volta, solo mentre il pannello
e' aperto. Niente viene salvato. Se lo schermo non e' cambiato non si rimanda l'immagine."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os

LARGO = 1100


def _cursore() -> tuple[int, int] | None:
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    punto = wintypes.POINT()
    return (punto.x, punto.y) if ctypes.windll.user32.GetCursorPos(ctypes.byref(punto)) else None


def cattura(precedente: str = "") -> tuple[str, bytes]:
    """(impronta, jpeg) dello schermo principale; jpeg vuoto se identico a `precedente`."""
    import mss
    from PIL import Image, ImageDraw

    with mss.mss() as sct:
        mon = sct.monitors[1]
        grezzo = sct.grab(mon)
    img = Image.frombytes("RGB", grezzo.size, grezzo.bgra, "raw", "BGRX")
    scala = min(1.0, LARGO / img.width)
    if scala < 1:
        img = img.resize((round(img.width * scala), round(img.height * scala)), Image.BILINEAR)
    punto = _cursore()
    if punto:  # la cattura non contiene il puntatore: lo si disegna, per seguire cosa fa Jack
        x, y = (punto[0] - mon["left"]) * scala, (punto[1] - mon["top"]) * scala
        ImageDraw.Draw(img).polygon([(x, y), (x, y + 17), (x + 4, y + 13), (x + 12, y + 12)], fill="#2563eb", outline="white")
    fuori = io.BytesIO()
    img.save(fuori, "JPEG", quality=55)
    dati = fuori.getvalue()
    impronta = hashlib.md5(dati).hexdigest()
    return impronta, (b"" if impronta == precedente else dati)


def per_il_server(precedente: str = "") -> tuple[str, str]:
    """Il fotogramma nel formato del collegamento PC → server (solo testo)."""
    try:
        impronta, dati = cattura(precedente)
    except Exception as exc:  # schermo bloccato, componenti mancanti
        return f"ERRORE: non riesco a vedere lo schermo ({exc.__class__.__name__}).", ""
    return json.dumps({"h": impronta, "img": base64.b64encode(dati).decode()}), ""
