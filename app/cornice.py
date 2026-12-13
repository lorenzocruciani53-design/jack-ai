"""Quando Jack usa il computer si vede: cornice blu sul bordo dello schermo, la scritta
«Jack sta usando il tuo PC», il suo cursore e il pulsante «Ferma» (o il tasto Esc).

Gira come programmino a parte (python -m app.cornice), solo su Windows. Jack e la cornice
si parlano con tre file: ultima azione, lavoro finito, fermato. La cornice non compare
negli screenshot che Jack guarda.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import config

PORTA_UNICA = 8798  # ne gira una sola
_CARTELLA = Path(config.DATI_LOCALI_DIR)
_AZIONE = _CARTELLA / "cornice_azione"
_FINE = _CARTELLA / "cornice_fine"
_FERMA = _CARTELLA / "cornice_ferma"
FERMO_PER = 60  # secondi in cui, dopo «Ferma», Jack non puo' fare niente
SENZA_AZIONI = 90  # la cornice se ne va da sola
# Strumenti che muovono qualcosa sullo schermo: con questi compare la cornice.
SI_VEDE = {"pc_guarda_schermo", "pc_clicca", "pc_scrivi_testo", "pc_premi_tasti", "pc_scorri",
           "pc_apri_url", "pc_avvia_programma", "pc_apri_percorso"}


def _segna(file: Path) -> None:
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(str(time.time()), encoding="ascii")
    except OSError:
        pass


def _quando(file: Path) -> float:
    try:
        return float(file.read_text(encoding="ascii"))
    except (OSError, ValueError):
        return 0.0


def fermato() -> bool:
    return time.time() - _quando(_FERMA) < FERMO_PER


def nuova_richiesta() -> None:
    """Una richiesta nuova dell'utente: il «Ferma» di prima non vale piu'."""
    try:
        _FERMA.unlink()
    except OSError:
        pass


def fine() -> None:
    if _quando(_AZIONE):
        _segna(_FINE)


def azione() -> None:
    """Jack sta per fare (o ha appena fatto) qualcosa: accende la cornice se serve."""
    _segna(_AZIONE)
    if os.name != "nt" or os.environ.get("JACK_SENZA_CORNICE"):
        return
    prova = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        prova.bind(("127.0.0.1", PORTA_UNICA))
    except OSError:
        return  # gia' accesa
    finally:
        prova.close()
    eseguibile = Path(sys.executable)
    senza_finestra = eseguibile.with_name("pythonw.exe")
    try:
        subprocess.Popen([str(senza_finestra if senza_finestra.exists() else eseguibile), "-m", "app.cornice"],
                         cwd=Path(__file__).resolve().parent.parent, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=subprocess.CREATE_NO_WINDOW)
        time.sleep(0.7)  # il tempo di comparire prima che il mouse si muova
    except OSError:
        pass


# ------------------------------------------------------------------ il programmino

def _disegni(larghezza: int, altezza: int, scala: float):
    from PIL import Image, ImageDraw, ImageFont

    blu = (62, 122, 255)

    def carattere(px: int):
        for nome in ("segoeuib.ttf", "arialbd.ttf"):
            try:
                return ImageFont.truetype(nome, px)
            except OSError:
                continue
        return ImageFont.load_default()

    # Bordo che sfuma verso l'interno.
    cornice = Image.new("RGBA", (larghezza, altezza), (0, 0, 0, 0))
    d = ImageDraw.Draw(cornice)
    spessore = int(30 * scala)
    for i in range(spessore):
        alfa = 255 if i < 4 * scala else int(190 * (1 - i / spessore) ** 2)
        d.rectangle((i, i, larghezza - 1 - i, altezza - 1 - i), outline=(*blu, alfa))

    def pillola(testo: str, sfondo, punto=None):
        f = carattere(int(16 * scala))
        w = int(f.getlength(testo)) + int((56 if punto else 40) * scala)
        h = int(40 * scala)
        im = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
        g = ImageDraw.Draw(im)
        g.rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), radius=h * 3 // 2, fill=sfondo)
        x = int(20 * scala) * 3
        if punto:
            r = int(5 * scala) * 3
            g.ellipse((x, h * 3 // 2 - r, x + 2 * r, h * 3 // 2 + r), fill=punto)
            x += 2 * r + int(8 * scala) * 3
        g.text((x, h * 3 // 2), testo, font=carattere(int(16 * scala) * 3), fill=(255, 255, 255, 255), anchor="lm")
        return im.resize((w, h), Image.LANCZOS)

    scritta = pillola("Jack sta usando il tuo PC  ·  Esc per fermare", (*blu, 245), punto=(255, 255, 255, 255))
    ferma = pillola("■  Ferma Jack", (220, 60, 72, 250))

    # Il cursore di Jack: freccia blu col suo nome.
    k = scala * 3
    cur = Image.new("RGBA", (int(86 * k), int(56 * k)), (0, 0, 0, 0))
    g = ImageDraw.Draw(cur)
    freccia = [(1, 1), (1, 29), (8, 22), (13, 34), (19, 31), (14, 20), (24, 20)]
    punti = [(x * k, y * k) for x, y in freccia]
    g.polygon(punti, fill=(*blu, 255))
    g.line(punti + [punti[0]], fill=(255, 255, 255, 255), width=int(2 * k), joint="curve")
    g.rounded_rectangle((22 * k, 30 * k, 70 * k, 50 * k), radius=10 * k, fill=(*blu, 255))
    g.text((46 * k, 40 * k), "Jack", font=carattere(int(12 * k)), fill=(255, 255, 255, 255), anchor="mm")
    cursore = cur.resize((int(86 * scala), int(56 * scala)), Image.LANCZOS)
    return cornice, scritta, ferma, cursore


def main() -> int:
    if os.name != "nt":
        return 0
    unico = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        unico.bind(("127.0.0.1", PORTA_UNICA))
    except OSError:
        return 0

    import ctypes
    from ctypes import wintypes as W

    from PIL import ImageChops

    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.SetProcessDPIAware()
    u.CreateWindowExW.restype = W.HWND
    u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
    u.GetDC.restype = g.CreateCompatibleDC.restype = W.HDC
    g.CreateDIBSection.restype = g.SelectObject.restype = W.HANDLE
    g.CreateCompatibleDC.argtypes = [W.HDC]
    g.SelectObject.argtypes = [W.HDC, W.HANDLE]
    g.DeleteObject.argtypes = [W.HANDLE]
    g.DeleteDC.argtypes = [W.HDC]
    u.ReleaseDC.argtypes = [W.HWND, W.HDC]

    class Intestazione(ctypes.Structure):
        _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                    ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                    ("x", W.LONG), ("y", W.LONG), ("usati", W.DWORD), ("importanti", W.DWORD)]

    class Fusione(ctypes.Structure):
        _fields_ = [("op", ctypes.c_byte), ("flags", ctypes.c_byte), ("alfa", ctypes.c_ubyte), ("formato", ctypes.c_byte)]

    g.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]
    u.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.c_void_p, ctypes.c_void_p, W.HDC,
                                      ctypes.c_void_p, W.DWORD, ctypes.c_void_p, W.DWORD]

    def finestra(immagine, x: int, y: int, cliccabile: bool = False):
        # A strati (trasparenza vera), sempre sopra, senza rubare il fuoco; di norma i clic la attraversano.
        stile = 0x00080000 | 0x00000008 | 0x00000080 | 0x08000000 | (0 if cliccabile else 0x00000020)
        h = u.CreateWindowExW(stile & ~0x00080000, "STATIC", None, 0x80000000 | (0x100 if cliccabile else 0), x, y,
                              immagine.width, immagine.height, None, None, None, None)
        # Invisibile negli screenshot di Jack. Va detto PRIMA di renderla a strati, dopo Windows rifiuta.
        if not os.environ.get("JACK_CORNICE_FOTOGRAFABILE"):
            u.SetWindowDisplayAffinity(W.HWND(h), 0x11)
        u.SetWindowLongW(W.HWND(h), -20, stile)
        r, gr, b, a = immagine.split()
        dati = __import__("PIL.Image", fromlist=["merge"]).merge(
            "RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(gr, a), ImageChops.multiply(r, a), a)).tobytes()
        schermo = u.GetDC(None)
        mem = g.CreateCompatibleDC(schermo)
        info = Intestazione(ctypes.sizeof(Intestazione), immagine.width, -immagine.height, 1, 32)
        punti = ctypes.c_void_p()
        bmp = g.CreateDIBSection(mem, ctypes.byref(info), 0, ctypes.byref(punti), None, 0)
        ctypes.memmove(punti, dati, len(dati))
        vecchio = g.SelectObject(mem, bmp)
        dove, grande, origine = W.POINT(x, y), W.SIZE(immagine.width, immagine.height), W.POINT(0, 0)
        u.UpdateLayeredWindow(h, schermo, ctypes.byref(dove), ctypes.byref(grande), mem, ctypes.byref(origine),
                              0, ctypes.byref(Fusione(0, 0, 255, 1)), 2)
        g.SelectObject(mem, vecchio)
        g.DeleteObject(bmp)
        g.DeleteDC(mem)
        u.ReleaseDC(None, schermo)
        u.ShowWindow(W.HWND(h), 8)
        return h

    larghezza, altezza = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    scala = max(1.0, u.GetDpiForSystem() / 96)
    cornice, scritta, ferma, cursore = _disegni(larghezza, altezza, scala)
    finestra(cornice, 0, 0)
    finestra(scritta, (larghezza - scritta.width) // 2, int(14 * scala))
    fx, fy = (larghezza - ferma.width) // 2, altezza - ferma.height - int(70 * scala)
    finestra(ferma, fx, fy, cliccabile=True)
    punto = W.POINT()
    u.GetCursorPos(ctypes.byref(punto))
    freccia = finestra(cursore, punto.x, punto.y)

    avvio = time.time()
    tasto = int(os.environ.get("JACK_CORNICE_TASTO") or "0x1B", 0)  # Esc (le prove ne usano uno che non fa niente)
    u.GetAsyncKeyState(tasto), u.GetAsyncKeyState(0x01)  # azzera i tasti premuti prima
    msg = W.MSG()
    ultimo_controllo, ultima_azione, finito = 0.0, time.time(), 0.0
    while True:
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))
        u.GetCursorPos(ctypes.byref(punto))
        u.SetWindowPos(W.HWND(freccia), W.HWND(-1), punto.x, punto.y, 0, 0, 0x0001 | 0x0010)
        ora = time.time()
        esc = u.GetAsyncKeyState(tasto) & 0x8000
        clic = (u.GetAsyncKeyState(0x01) & 0x8000 and fx <= punto.x <= fx + ferma.width
                and fy <= punto.y <= fy + ferma.height)
        # Subito dopo un'azione di Jack, Esc o il clic sono suoi, non dell'utente.
        if (esc or clic) and ora - _quando(_AZIONE) > 0.9:
            _segna(_FERMA)
            return 0
        if ora - ultimo_controllo > 0.3:
            ultimo_controllo = ora
            ultima_azione = max(_quando(_AZIONE), avvio)
            finito = _quando(_FINE)
        if (finito > ultima_azione and ora - finito > 1.5) or ora - ultima_azione > SENZA_AZIONI:
            return 0
        time.sleep(0.012)


if __name__ == "__main__":
    sys.exit(main())
