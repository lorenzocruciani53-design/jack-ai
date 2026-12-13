"""Quando Jack usa il computer si vede: cornice blu sul bordo dello schermo, la scritta
«Jack sta usando il tuo PC», il suo cursore e il pulsante «Ferma» (o il tasto Esc).

Gira come programmino a parte (python -m app.cornice), solo su Windows. Jack e la cornice
si parlano con tre file: ultima azione, lavoro finito, fermato. La cornice non compare
negli screenshot che Jack guarda.
"""
from __future__ import annotations

import math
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


def _segna(file: Path, cosa: str = "") -> None:
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"{time.time()}|{cosa}", encoding="ascii")
    except OSError:
        pass


def _quando(file: Path) -> float:
    try:
        return float(file.read_text(encoding="ascii").split("|")[0])
    except (OSError, ValueError):
        return 0.0


def _cosa() -> str:
    """Lo strumento dell'ultima azione, per la scritta in alto."""
    try:
        return _AZIONE.read_text(encoding="ascii").partition("|")[2]
    except (OSError, ValueError):
        return ""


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


def azione(cosa: str = "") -> None:
    """Jack sta per fare (o ha appena fatto) qualcosa: accende la cornice se serve."""
    _segna(_AZIONE, cosa)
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


# ------------------------------------------------------------------ i disegni

COLORI = [(62, 122, 255), (123, 92, 255), (198, 104, 255), (64, 190, 255)]
ROSSI = [(255, 72, 96), (255, 130, 80), (255, 72, 140), (255, 90, 90)]
FRASI = {
    "pc_guarda_schermo": "sta guardando lo schermo",
    "pc_clicca": "sta cliccando",
    "pc_scrivi_testo": "sta scrivendo",
    "pc_premi_tasti": "preme dei tasti",
    "pc_scorri": "sta scorrendo",
    "pc_apri_url": "sta aprendo una pagina",
    "pc_avvia_programma": "sta aprendo un programma",
    "pc_apri_percorso": "sta aprendo un file",
}


class Disegni:
    """Le immagini della cornice. Quello che non cambia si calcola una volta sola."""

    def __init__(self, larghezza: int, altezza: int, scala: float):
        from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

        self.Image, self.ImageChops, self.ImageDraw = Image, ImageChops, ImageDraw
        self.ImageFilter, self.ImageFont = ImageFilter, ImageFont
        self.w, self.h, self.s = larghezza, altezza, scala
        self.spessore = t = self.px(46)

        # Forma del bordo: filo pieno sul margine piu' un alone morbido, angoli interni tondi.
        def cornice(rientro: int, raggio: int):
            m = Image.new("L", (larghezza, altezza), 255)
            ImageDraw.Draw(m).rounded_rectangle(
                (rientro, rientro, larghezza - 1 - rientro, altezza - 1 - rientro), radius=raggio, fill=0)
            return m

        alone = cornice(self.px(7), self.px(30)).filter(ImageFilter.GaussianBlur(self.px(13)))
        alone = alone.point(lambda v: min(255, int(v * 1.25)))
        forma = ImageChops.lighter(alone, cornice(self.px(4), self.px(16)))
        self.zone = [(0, 0, larghezza, t), (larghezza - t, t, larghezza, altezza - t),
                     (0, altezza - t, larghezza, altezza), (0, t, t, altezza - t)]
        self.forme = [forma.crop(z) for z in self.zone]
        # Un nastro di colori lungo tutto il perimetro: farlo scorrere muove la cornice.
        # Gli angoli hanno un colore solo, cosi' i quattro lati si uniscono senza stacchi.
        self.giro = 2 * (larghezza + altezza - 4 * t)
        self.nastri = {False: self._nastro(COLORI), True: self._nastro(ROSSI)}
        self._pillole: dict[str, tuple] = {}
        self._cursori = None

    def px(self, v: float) -> int:
        return int(round(v * self.s))

    def carattere(self, px: int):
        for nome in ("segoeuib.ttf", "arialbd.ttf"):
            try:
                return self.ImageFont.truetype(nome, px)
            except OSError:
                continue
        return self.ImageFont.load_default()

    def _nastro(self, colori):
        meta = self.giro // 2  # due giri di colori su tutto il perimetro
        punti = []
        for i in range(meta):
            q = i / meta * len(colori)
            a, b, f = colori[int(q) % len(colori)], colori[(int(q) + 1) % len(colori)], q % 1
            punti.append(tuple(round(x + (y - x) * f) for x, y in zip(a, b)))
        uno = self.Image.new("RGB", (meta, 1))
        uno.putdata(punti)
        # Ripetuto, per poter tagliare un lato intero partendo da qualsiasi punto.
        nastro = self.Image.new("RGB", (meta * 5, 1))
        for i in range(5):
            nastro.paste(uno, (i * meta, 0))
        return nastro

    def bordo(self, secondi: float, rosso: bool = False) -> list:
        """Le quattro strisce (alto, destra, basso, sinistra) in questo istante."""
        nastro = self.nastri[rosso]
        o = int(secondi * self.giro / 7) % (self.giro // 2)
        t = self.spessore
        largo, alto = self.w - 2 * t, self.h - 2 * t
        inizi = [o, o + largo, o + largo + alto, o + 2 * largo + alto]
        strisce = []
        for i, (inizio, forma) in enumerate(zip(inizi, self.forme)):
            riga = nastro.crop((inizio, 0, inizio + (alto if i % 2 else largo), 1))
            if i >= 2:  # sotto e a sinistra si va al contrario: il colore gira in tondo
                riga = riga.transpose(self.Image.FLIP_LEFT_RIGHT)
            if i % 2:
                striscia = riga.transpose(self.Image.ROTATE_270).resize((t, alto), self.Image.NEAREST)
            else:
                intera = self.Image.new("RGB", (self.w, 1), riga.getpixel((0, 0)))
                intera.paste(riga.getpixel((largo - 1, 0)), (self.w - t, 0, self.w, 1))
                intera.paste(riga, (t, 0))
                striscia = intera.resize((self.w, t), self.Image.NEAREST)
            striscia.putalpha(forma)
            strisce.append(striscia)
        return strisce

    def _liscio(self, w: int, h: int, disegna):
        """Disegna grande e poi rimpicciolisce: bordi senza scalini."""
        im = self.Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
        disegna(self.ImageDraw.Draw(im), 3)
        return im.resize((w, h), self.Image.LANCZOS)

    def pillola(self, cosa: str, secondi: float, rosso: bool = False):
        frase = "Fermato" if rosso else "Jack " + FRASI.get(cosa, "sta usando il tuo PC")
        if frase not in self._pillole:
            f = self.carattere(self.px(16) * 3)
            piccolo = self.carattere(self.px(12) * 3)
            w = int(f.getlength(frase) / 3) + self.px(70) + (0 if rosso else self.px(50))
            h = self.px(46)

            def fondo(g, k):
                g.rounded_rectangle((0, 0, w * k - 1, h * k - 1), radius=h * k // 2, fill=(14, 18, 34, 240))
                g.text((self.px(46) * k, h * k // 2), frase, font=f, fill=(255, 255, 255, 255), anchor="lm")
                if not rosso:  # il tasto Esc, disegnato come un tasto
                    x = (w - self.px(52)) * k
                    g.rounded_rectangle((x, self.px(12) * k, x + self.px(38) * k, (h - self.px(12)) * k),
                                        radius=self.px(6) * k, fill=(48, 55, 84, 255), outline=(130, 140, 180, 255), width=k)
                    g.text((x + self.px(19) * k, h * k // 2), "Esc", font=piccolo, fill=(225, 230, 255, 255), anchor="mm")

            def filo(g, k):
                g.rounded_rectangle((k, k, w * k - k - 1, h * k - k - 1), radius=h * k // 2, outline=(255, 255, 255, 255), width=self.px(2) * k)

            self._pillole[frase] = (self._liscio(w, h, fondo), self._liscio(w, h, filo).getchannel("A"))
        base, filo = self._pillole[frase]
        w, h = base.size
        nastro = self.nastri[rosso]
        o = int(secondi * 420) % (self.giro // 2)
        colore = nastro.crop((o, 0, o + w * 2, 1)).resize((w, h), self.Image.BILINEAR)
        colore.putalpha(filo)
        im = self.Image.alpha_composite(base, colore)
        # La sfera di Jack che respira.
        respiro = 0.5 + 0.5 * math.sin(secondi * 4.2)
        lato = self.px(30)
        tinta = nastro.getpixel((o, 0))

        def sfera(g, k):
            c = lato * k / 2
            for raggio, alfa in ((14, int(30 + 55 * respiro)), (10, int(80 + 60 * respiro))):
                r = self.px(raggio) * k * (0.82 + 0.18 * respiro)
                g.ellipse((c - r, c - r, c + r, c + r), fill=(*tinta, alfa))
            r = self.px(6) * k
            g.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 255))

        im.alpha_composite(self._liscio(lato, lato, sfera), (self.px(10), (h - lato) // 2))
        return im

    def cursore(self, secondi: float):
        """La freccia di Jack, con il suo nome e un alone che pulsa (un ciclo di 24 disegni)."""
        if self._cursori is None:
            w, h = self.px(112), self.px(86)
            freccia = [(0, 0), (0, 30), (7.5, 23), (12.5, 35), (19, 32), (14, 21), (24.5, 21)]
            self._cursori = []
            for i in range(24):
                respiro = 0.5 + 0.5 * math.sin(i / 24 * 2 * math.pi)

                def alone(g, k, respiro=respiro):
                    r = self.px(11 + 5 * respiro) * k
                    c = self.px(28) * k
                    g.ellipse((c - r, c - r, c + r, c + r), fill=(96, 120, 255, int(120 - 50 * respiro)))

                def forma(g, k):
                    o = self.px(28)
                    punti = [((o + x * self.s) * k, (o + y * self.s) * k) for x, y in freccia]
                    g.polygon(punti, fill=(84, 108, 255, 255))
                    g.line(punti + punti[:2], fill=(255, 255, 255, 255), width=int(2.2 * self.s * k), joint="curve")
                    g.rounded_rectangle((self.px(48) * k, self.px(57) * k, self.px(98) * k, self.px(79) * k),
                                        radius=self.px(11) * k, fill=(84, 108, 255, 255), outline=(255, 255, 255, 230), width=int(1.4 * self.s * k))
                    g.text((self.px(73) * k, self.px(68) * k), "Jack", font=self.carattere(self.px(13) * k), fill=(255, 255, 255, 255), anchor="mm")

                im = self._liscio(w, h, alone).filter(self.ImageFilter.GaussianBlur(self.px(4)))
                ombra = self._liscio(w, h, forma)
                scura = self.Image.new("RGBA", (w, h), (0, 0, 20, 0))
                scura.putalpha(ombra.getchannel("A").point(lambda v: v * 2 // 5))
                im.alpha_composite(scura.filter(self.ImageFilter.GaussianBlur(self.px(3))), (self.px(1), self.px(3)))
                im.alpha_composite(ombra)
                self._cursori.append(im)
        return self._cursori[int(secondi * 12) % 24]

    @property
    def punta(self) -> int:
        return self.px(28)  # dove sta la punta della freccia dentro il disegno

    def onde(self) -> list:
        """L'onda del clic: due cerchi che si allargano e svaniscono."""
        lato, fotogrammi = self.px(120), []
        for i in range(18):
            q = i / 17

            def disegna(g, k, q=q):
                c = lato * k / 2
                for ritardo in (0.0, 0.28):
                    v = max(0.0, min(1.0, (q - ritardo) / (1 - ritardo)))
                    if v <= 0:
                        continue
                    r = self.px(6 + 50 * (1 - (1 - v) ** 3)) * k
                    g.ellipse((c - r, c - r, c + r, c + r), outline=(130, 150, 255, int(255 * (1 - v))),
                              width=max(1, int((4 - 2.5 * v) * self.s * k)))

            fotogrammi.append(self._liscio(lato, lato, disegna))
        return fotogrammi

    def fascio(self):
        """La lama di luce che scende quando Jack guarda lo schermo."""
        h = self.px(150)
        alfa = self.Image.new("L", (1, h))
        for y in range(h):
            alfa.putpixel((0, y), 190 if y >= h - self.px(3) else int(85 * (y / h) ** 2.4))
        im = self.Image.new("RGBA", (self.w, h), (120, 140, 255, 0))
        im.putalpha(alfa.resize((self.w, h), self.Image.NEAREST))
        return im

    def bottone(self, sopra: bool):
        w, h = self.px(178), self.px(48)

        def disegna(g, k):
            g.rounded_rectangle((k, k, w * k - k, h * k - k), radius=h * k // 2,
                                fill=(226, 54, 78, 255) if sopra else (14, 18, 34, 240),
                                outline=(255, 120, 140, 255), width=self.px(2) * k)
            x, y, q = self.px(32) * k, h * k // 2, self.px(7) * k
            g.rounded_rectangle((x - q, y - q, x + q, y + q), radius=self.px(3) * k,
                                fill=(255, 255, 255, 255) if sopra else (255, 90, 112, 255))
            g.text((self.px(52) * k, y), "Ferma Jack", font=self.carattere(self.px(17) * k), fill=(255, 255, 255, 255), anchor="lm")

        return self._liscio(w, h, disegna)


# ------------------------------------------------------------------ il programmino

def _morbido(q: float) -> float:
    q = max(0.0, min(1.0, q))
    return 1 - (1 - q) ** 3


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

    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.SetProcessDPIAware()
    u.CreateWindowExW.restype = W.HWND
    u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
    u.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
    u.GetDC.restype = g.CreateCompatibleDC.restype = W.HDC
    g.CreateDIBSection.restype = g.SelectObject.restype = W.HANDLE
    g.CreateCompatibleDC.argtypes = [W.HDC]
    g.SelectObject.argtypes = [W.HDC, W.HANDLE]

    class Intestazione(ctypes.Structure):
        _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                    ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                    ("x", W.LONG), ("y", W.LONG), ("usati", W.DWORD), ("importanti", W.DWORD)]

    class Fusione(ctypes.Structure):
        _fields_ = [("op", ctypes.c_byte), ("flags", ctypes.c_byte), ("alfa", ctypes.c_ubyte), ("formato", ctypes.c_byte)]

    g.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]
    u.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.c_void_p, ctypes.c_void_p, W.HDC,
                                      ctypes.c_void_p, W.DWORD, ctypes.c_void_p, W.DWORD]
    schermo = u.GetDC(None)

    class Strato:
        """Una finestrella trasparente, sempre sopra, che non ruba il fuoco."""

        def __init__(self, w: int, h: int, cliccabile: bool = False):
            self.w, self.h, self.alfa = w, h, -1
            stile = 0x00080000 | 0x00000008 | 0x00000080 | 0x08000000 | (0 if cliccabile else 0x00000020)
            self.hwnd = u.CreateWindowExW(stile & ~0x00080000, "STATIC", None,
                                          0x80000000 | (0x100 if cliccabile else 0), 0, 0, w, h, None, None, None, None)
            # Invisibile negli screenshot di Jack. Va detto PRIMA di renderla a strati, dopo Windows rifiuta.
            if not os.environ.get("JACK_CORNICE_FOTOGRAFABILE"):
                u.SetWindowDisplayAffinity(W.HWND(self.hwnd), 0x11)
            u.SetWindowLongW(W.HWND(self.hwnd), -20, stile)
            self.dc = g.CreateCompatibleDC(schermo)
            info = Intestazione(ctypes.sizeof(Intestazione), w, -h, 1, 32)
            self.punti = ctypes.c_void_p()
            g.SelectObject(self.dc, g.CreateDIBSection(self.dc, ctypes.byref(info), 0, ctypes.byref(self.punti), None, 0))
            self.visibile = False

        def mostra(self, x: int, y: int, alfa: int = 255, immagine=None) -> None:
            if immagine is not None:
                r, gr, b, a = immagine.split()
                m = disegni.ImageChops.multiply
                dati = disegni.Image.merge("RGBA", (m(b, a), m(gr, a), m(r, a), a)).tobytes()
                ctypes.memmove(self.punti, dati, len(dati))
            dove, grande, origine = W.POINT(x, y), W.SIZE(self.w, self.h), W.POINT(0, 0)
            u.UpdateLayeredWindow(self.hwnd, schermo, ctypes.byref(dove), ctypes.byref(grande), self.dc,
                                  ctypes.byref(origine), 0, ctypes.byref(Fusione(0, 0, max(0, min(255, alfa)), 1)), 2)
            if not self.visibile:
                u.ShowWindow(W.HWND(self.hwnd), 8)
                self.visibile = True

        def nascondi(self) -> None:
            if self.visibile:
                u.ShowWindow(W.HWND(self.hwnd), 0)
                self.visibile = False

    larghezza, altezza = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    scala = max(1.0, u.GetDpiForSystem() / 96)
    disegni = Disegni(larghezza, altezza, scala)
    bordi = [Strato(z[2] - z[0], z[3] - z[1]) for z in disegni.zone]
    fascio_img, onde = disegni.fascio(), disegni.onde()
    fascio = Strato(*fascio_img.size)
    onda = Strato(*onde[0].size)
    pillole: dict[tuple, Strato] = {}
    tasti_img = {False: disegni.bottone(False), True: disegni.bottone(True)}
    ferma = Strato(*tasti_img[False].size, cliccabile=True)
    freccia = Strato(*disegni.cursore(0).size)
    fx, fy = (larghezza - ferma.w) // 2, altezza - ferma.h - disegni.px(70)

    ctypes.windll.winmm.timeBeginPeriod(1)  # pause precise: senza, l'animazione va a scatti
    tasto = int(os.environ.get("JACK_CORNICE_TASTO") or "0x1B", 0)  # Esc (le prove ne usano uno che non fa niente)
    u.GetAsyncKeyState(tasto), u.GetAsyncKeyState(0x01)  # azzera i tasti premuti prima
    msg, punto = W.MSG(), W.POINT()
    avvio = time.perf_counter()
    avvio_ora = time.time()
    ultimo_bordo = ultimo_file = 0.0
    disegno_cursore = None
    azione_t, cosa, finito = avvio_ora, _cosa(), 0.0
    vista_azione = 0.0
    scansione = clic_t = None
    clic_dove = (0, 0)
    premuto = sopra = False
    pillola_ora = None
    uscita = None  # (inizio, fermato)

    while True:
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))
        adesso = time.perf_counter()
        ora = time.time()
        t_ = adesso - avvio
        u.GetCursorPos(ctypes.byref(punto))

        if adesso - ultimo_file > 0.12:
            ultimo_file = adesso
            azione_t = max(_quando(_AZIONE), avvio_ora)
            cosa, finito = _cosa(), _quando(_FINE)
            if cosa == "pc_guarda_schermo" and _quando(_AZIONE) - vista_azione > 0.6 and scansione is None:
                scansione = adesso
            vista_azione = _quando(_AZIONE)

        stato_tasto = u.GetAsyncKeyState(0x01)
        giu = bool(stato_tasto & 0x8000)
        cliccato = giu and not premuto  # solo la pressione di adesso, mai una vecchia
        premuto = giu
        sul_bottone = fx <= punto.x <= fx + ferma.w and fy <= punto.y <= fy + ferma.h
        if uscita is None:
            esc = u.GetAsyncKeyState(tasto) & 0x8000
            # Subito dopo un'azione di Jack, Esc o il clic sono suoi, non dell'utente.
            if (esc or (cliccato and sul_bottone)) and ora - _quando(_AZIONE) > 0.9:
                _segna(_FERMA)
                uscita = (adesso, True)
            elif (finito > azione_t and ora - finito > 1.2) or ora - azione_t > SENZA_AZIONI:
                uscita = (adesso, False)
        if cliccato and not (sul_bottone and uscita):
            clic_t, clic_dove = adesso, (punto.x, punto.y)

        # Entrata e uscita: dissolvenza, la scritta scende, il pulsante sale.
        entra = _morbido(t_ / 0.55)
        rosso = bool(uscita and uscita[1])
        via = 0.0
        if uscita:
            via = max(0.0, (adesso - uscita[0] - (0.7 if rosso else 0.0)) / 0.35)
            if via >= 1:
                return 0
        forza = entra * (1 - via)

        if adesso - ultimo_bordo > 1 / 24:
            ultimo_bordo = adesso
            respiro = 0.88 + 0.12 * math.sin(t_ * 2.6)
            alfa = int(255 * forza * (1 if rosso else respiro))
            for strato, zona, striscia in zip(bordi, disegni.zone, disegni.bordo(t_, rosso)):
                strato.mostra(zona[0], zona[1], alfa, striscia)
            immagine = disegni.pillola(cosa, t_, rosso)
            chiave = immagine.size
            if chiave not in pillole:
                pillole[chiave] = Strato(*chiave)
            if pillola_ora is not None and pillola_ora is not pillole[chiave]:
                pillola_ora.nascondi()
            pillola_ora = pillole[chiave]
            pillola_ora.mostra((larghezza - immagine.width) // 2,
                               int(disegni.px(14) - (1 - forza) * disegni.px(70)), int(255 * forza), immagine)
            if sul_bottone != sopra or not ferma.visibile or forza < 1:
                sopra = sul_bottone
                if rosso:
                    ferma.nascondi()
                else:
                    ferma.mostra(fx, int(fy + (1 - forza) * disegni.px(90)), int(255 * forza), tasti_img[sopra])

        # Spostare la finestra costa quasi niente: si ridisegna solo quando l'alone cambia davvero.
        nuovo = disegni.cursore(t_)
        xc, yc = punto.x - disegni.punta, punto.y - disegni.punta
        if nuovo is not disegno_cursore or forza < 1:
            disegno_cursore = nuovo
            freccia.mostra(xc, yc, int(255 * forza), nuovo)
        else:
            u.SetWindowPos(W.HWND(freccia.hwnd), W.HWND(-1), xc, yc, 0, 0, 0x0001 | 0x0010)

        if scansione is not None:
            q = (adesso - scansione) / 1.1
            if q >= 1:
                scansione = None
                fascio.nascondi()
            else:
                liscio = q * q * (3 - 2 * q)
                fascio.mostra(0, int(-fascio.h + (altezza + fascio.h) * liscio),
                              int(255 * forza * min(1.0, (1 - q) * 3)), fascio_img if not fascio.visibile else None)
        if clic_t is not None:
            q = (adesso - clic_t) / 0.55
            if q >= 1:
                clic_t = None
                onda.nascondi()
            else:
                onda.mostra(clic_dove[0] - onda.w // 2, clic_dove[1] - onda.h // 2, int(255 * forza),
                            onde[int(q * len(onde))])
        time.sleep(max(0.0, 1 / 60 - (time.perf_counter() - adesso)))


if __name__ == "__main__":
    sys.exit(main())
