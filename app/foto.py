"""Una foto dello schermo, su qualunque sistema (23/12/2026).

La strada piu' veloce (mss) va su Windows, sul Mac e su Linux con X11. Un sistema nuovo puo' toglierla o bloccarla: allora si passa da soli
alla successiva, fino agli strumenti che ogni sistema ha gia' dentro, e quella che funziona resta la prima finche' Jack e' acceso.
Una foto tutta nera non e' una foto: di solito la finestra e' protetta (film, password) o e' un gioco a tutto schermo.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

_BUONA = {"modo": "", "nera_fino": 0.0}
_APERTURA = threading.Lock()  # su Linux due aperture nello stesso istante, la prima volta, fanno cadere tutto Jack: la libreria di X non lo regge


class NonSiFotografa(Exception):
    pass


def _apri_mss():
    import mss
    with _APERTURA:
        return (getattr(mss, "MSS", None) or mss.mss)()


def _mss(z: tuple):
    from PIL import Image
    with _apri_mss() as sct:
        g = sct.grab({"left": z[0], "top": z[1], "width": z[2], "height": z[3]})
    return Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX")


def _pillow(z: tuple):
    from PIL import ImageGrab
    return ImageGrab.grab(bbox=(z[0], z[1], z[0] + z[2], z[1] + z[3]), all_screens=True).convert("RGB")


def _con(*comando: str, ritaglia: bool = False):
    """Uno strumento del sistema che scrive la foto in un file («@» nel comando)."""
    def fai(z: tuple):
        from PIL import Image
        if not shutil.which(comando[0]):
            raise NonSiFotografa(comando[0])
        manico, file = tempfile.mkstemp(suffix=".png")
        os.close(manico)
        try:
            subprocess.run([p.replace("@", file).replace("%z", ",".join(str(v) for v in z)) for p in comando], capture_output=True, timeout=8, check=True)
            img = Image.open(file).convert("RGB")
            img.load()
            return img.crop((z[0], z[1], z[0] + z[2], z[1] + z[3])) if ritaglia else img
        finally:
            os.unlink(file)
    return fai


def _modi() -> list[tuple]:
    if os.name == "nt":
        return [("mss", _mss), ("pillow", _pillow)]
    if sys.platform == "darwin":
        return [("mss", _mss), ("screencapture", _con("/usr/sbin/screencapture", "-x", "-R%z", "@"))]
    from .strato import SU_LINUX
    if not SU_LINUX:
        return [("mss", _mss)]
    from . import linux
    if linux.su_kde():   # Spectacle lo prova gia' lui; chiedere la foto a un altro, quando KDE non la puo' fare, fa cadere la scrivania
        return [("scrivania", linux.foto_della_scrivania)]
    intero = [(c[0], _con(*c, ritaglia=True)) for c in (("gnome-screenshot", "-f", "@"), ("spectacle", "-b", "-n", "-f", "-o", "@"), ("grim", "@"),
                                                        ("scrot", "-o", "@"), ("import", "-window", "root", "@"))]
    return [("scrivania", linux.foto_della_scrivania) if linux.wayland() else ("mss", _mss), *intero]


def prendi(x: int, y: int, w: int, h: int):
    """Quel pezzo di schermo, come immagine a colori (sul Mac Retina, e su Linux con lo schermo ingrandito, ha piu' punti)."""
    z, errore, nera = (int(x), int(y), int(w), int(h)), None, None
    for nome, fai in sorted(_modi(), key=lambda m: m[0] != _BUONA["modo"]):
        try:
            img = fai(z)
        except Exception as exc:  # noqa: BLE001 - questa strada qui non va: la prossima
            errore = errore or exc
            continue
        if img.getbbox() is not None:
            _BUONA["modo"] = nome
            return img
        nera = nera or img
        if time.monotonic() < _BUONA["nera_fino"]:  # le altre strade l'hanno appena vista nera anche loro
            break
    if nera is not None:
        _BUONA["nera_fino"] = time.monotonic() + 30
        return nera
    from .strato import mac
    if isinstance(errore, mac.ErroreMac):   # la scrivania ha detto perche'
        raise errore
    raise NonSiFotografa(str(errore)) from errore


def modo() -> str:
    """La strada con cui si fanno le foto su questo PC, «» se non se n'e' ancora fatta una."""
    return _BUONA["modo"]


def nera(img) -> bool:
    return img.getbbox() is None


def schermi() -> list[dict]:
    """Gli schermi attaccati: «left», «top», «width», «height» di ognuno."""
    from .strato import SU_LINUX, mac
    try:
        if SU_LINUX and not mac.SU_MAC:  # uno schermo diviso in due, o due pannelli che ne fanno uno, li dice solo il sistema
            return [{"left": a, "top": b, "width": c, "height": d} for a, b, c, d in mac.schermi()]
        with _apri_mss() as sct:
            return [dict(m) for m in sct.monitors[1:]]
    except Exception:  # noqa: BLE001 - lo si chiede al sistema
        if mac.altrove():
            return [{"left": a, "top": b, "width": c, "height": d} for a, b, c, d in mac.schermi()]
        import ctypes
        from ctypes import wintypes
        fuori: list[dict] = []

        @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wintypes.RECT), ctypes.c_ssize_t)
        def uno(_m, _d, r, _l):
            fuori.append({"left": r[0].left, "top": r[0].top, "width": r[0].right - r[0].left, "height": r[0].bottom - r[0].top})
            return 1
        ctypes.windll.user32.EnumDisplayMonitors(None, None, uno, 0)
        return fuori
