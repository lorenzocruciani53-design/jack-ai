"""Le scritte che si vedono sullo schermo, lette dall'immagine dal lettore di testo che Windows (e il Mac: mac.parole) ha gia' dentro.

Serve dove i pulsanti veri non si leggono (app/elementi.py): giochi, PDF, immagini, video, i messaggi dentro una chat.
Prima l'unico modo era far descrivere la foto da un altro modello: circa 20 secondi e posizioni a occhio. Cosi' ci
vogliono pochi decimi di secondo, le posizioni sono esatte e la foto non esce dal PC.

Si parla con Windows (Windows.Media.Ocr, su Windows 10 e 11) con ctypes, senza componenti da installare: codici e
ordine delle funzioni vengono dalle definizioni ufficiali in C:\\Windows\\System32\\WinMetadata. Tutto gira in un filo
solo, suo: gli altri fili di Jack usano Windows in un altro modo (comtypes) e i due non devono mescolarsi.
"""
from __future__ import annotations

import ctypes
import os
import queue
import re
import threading
import time

from .strato import mac

ATTESA = 20.0          # secondi: oltre, si rinuncia (di solito bastano 0,2)
LATO_MASSIMO = 10_000  # il limite del lettore di Windows (lo si chiede comunque a lui)
PUNTI_MASSIMI = 24_000_000  # ingrandire oltre costa memoria senza leggere meglio


class NonLetto(Exception):
    """Il testo non si puo' leggere su questo PC, o non adesso."""


# ------------------------------------------------------------------ Windows, chiamato direttamente

class _Guid(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


def _guid(testo: str) -> _Guid:
    p = testo.split("-")
    return _Guid(int(p[0], 16), int(p[1], 16), int(p[2], 16), (ctypes.c_ubyte * 8)(*bytes.fromhex(p[3] + p[4])))


class _Rettangolo(ctypes.Structure):
    _fields_ = [("x", ctypes.c_float), ("y", ctypes.c_float), ("l", ctypes.c_float), ("a", ctypes.c_float)]


_OCR = "5bffa85a-3384-3540-9940-699120d428a8"        # IOcrEngineStatics
_BITMAP = "df0385db-672f-4a9d-806e-c2442f343e86"     # ISoftwareBitmapStatics
_BYTE = "320b7e22-3cb0-4cdf-8663-1d28910065eb"       # ICryptographicBufferStatics
_ATTESA = "00000036-0000-0000-c000-000000000046"     # IAsyncInfo
_GRIGIO = 62                                         # BitmapPixelFormat.Gray8
_P = ctypes.c_void_p


def _controlla(esito: int, cosa: str) -> None:
    if esito < 0:
        raise NonLetto(f"il lettore di testo di Windows non risponde ({cosa}, {esito & 0xFFFFFFFF:08x})")


def _chiama(oggetto, posto: int, cosa: str, tipi: tuple = (), *valori) -> None:
    """La funzione numero «posto» di un oggetto di Windows (le prime sei ci sono sempre: 0-2 COM, 3-5 WinRT)."""
    tabella = ctypes.cast(oggetto, ctypes.POINTER(ctypes.POINTER(_P))).contents
    funzione = ctypes.WINFUNCTYPE(ctypes.c_long, _P, *tipi)(tabella[posto])
    _controlla(funzione(oggetto, *valori), cosa)


def _prendi(oggetto, posto: int, cosa: str, tipo=_P, tipi: tuple = (), *valori):
    """Come _chiama, per le funzioni che ritornano qualcosa nell'ultimo argomento."""
    esito = tipo()
    _chiama(oggetto, posto, cosa, (*tipi, ctypes.POINTER(tipo)), *valori, ctypes.byref(esito))
    return esito


class _Lettore:
    """Il lettore vero: si crea e si usa sempre nello stesso filo."""

    def __init__(self) -> None:
        self.c = ctypes.WinDLL("combase")
        self.c.WindowsCreateString.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.POINTER(_P)]
        self.c.WindowsDeleteString.argtypes = [_P]
        self.c.WindowsGetStringRawBuffer.argtypes = [_P, ctypes.POINTER(ctypes.c_uint32)]
        self.c.WindowsGetStringRawBuffer.restype = _P
        self.c.RoGetActivationFactory.argtypes = [_P, ctypes.POINTER(_Guid), ctypes.POINTER(_P)]
        self.c.RoGetActivationFactory.restype = ctypes.c_long
        self.c.RoInitialize.restype = ctypes.c_long
        esito = self.c.RoInitialize(1)
        if esito < 0 and esito & 0xFFFFFFFF != 0x80010106:  # gia' avviato in un altro modo: va bene lo stesso
            _controlla(esito, "avvio")
        self.bitmap = self._fabbrica("Windows.Graphics.Imaging.SoftwareBitmap", _BITMAP)
        self.byte = self._fabbrica("Windows.Security.Cryptography.CryptographicBuffer", _BYTE)
        ocr = self._fabbrica("Windows.Media.Ocr.OcrEngine", _OCR)
        try:
            self.lato = int(_prendi(ocr, 6, "misura massima", ctypes.c_uint32).value) or LATO_MASSIMO
            self.motore = _prendi(ocr, 10, "lingue dell'utente")
            if not self.motore:  # nessuna delle lingue dell'utente: la prima che Windows sa leggere
                lingue = _prendi(ocr, 7, "lingue")
                try:
                    if _prendi(lingue, 7, "quante lingue", ctypes.c_uint32).value:
                        lingua = _prendi(lingue, 6, "lingua", _P, (ctypes.c_uint32,), 0)
                        try:
                            self.motore = _prendi(ocr, 9, "lettore", _P, (_P,), lingua)
                        finally:
                            self._lascia(lingua)
                finally:
                    self._lascia(lingue)
        finally:
            self._lascia(ocr)
        if not self.motore:
            raise NonLetto("su questo PC Windows non ha nessuna lingua per leggere il testo dalle immagini")

    def _fabbrica(self, nome: str, codice: str):
        testo = _P()
        _controlla(self.c.WindowsCreateString(nome, len(nome), ctypes.byref(testo)), nome)
        try:
            esito, guid = _P(), _guid(codice)
            _controlla(self.c.RoGetActivationFactory(testo, ctypes.byref(guid), ctypes.byref(esito)), nome)
            return esito
        finally:
            self.c.WindowsDeleteString(testo)

    def _lascia(self, oggetto) -> None:
        if oggetto:
            tabella = ctypes.cast(oggetto, ctypes.POINTER(ctypes.POINTER(_P))).contents
            ctypes.WINFUNCTYPE(ctypes.c_ulong, _P)(tabella[2])(oggetto)

    def _testo(self, stringa) -> str:
        try:
            lunga = ctypes.c_uint32()
            dove = self.c.WindowsGetStringRawBuffer(stringa, ctypes.byref(lunga))
            return ctypes.wstring_at(dove, lunga.value) if dove and lunga.value else ""
        finally:
            self.c.WindowsDeleteString(stringa)

    def _elenco(self, vettore):
        """Gli oggetti di un elenco di Windows, uno alla volta (e lasciati appena usati)."""
        for i in range(_prendi(vettore, 7, "quanti", ctypes.c_uint32).value):
            voce = _prendi(vettore, 6, "voce", _P, (ctypes.c_uint32,), i)
            try:
                yield voce
            finally:
                self._lascia(voce)

    def leggi(self, dati: bytes, largo: int, alto: int) -> list[list[tuple]]:
        """Le righe trovate, ognuna con le sue parole: (testo, x, y, larghezza, altezza)."""
        contenuto = immagine = lavoro = info = esito = righe = None
        try:
            contenuto = _prendi(self.byte, 9, "immagine", _P, (ctypes.c_uint32, ctypes.c_char_p), len(dati), dati)
            immagine = _prendi(self.bitmap, 9, "immagine", _P, (_P, ctypes.c_int, ctypes.c_int, ctypes.c_int),
                               contenuto, _GRIGIO, largo, alto)
            lavoro = _prendi(self.motore, 6, "lettura", _P, (_P,), immagine)
            info, guid = _P(), _guid(_ATTESA)
            _chiama(lavoro, 0, "attesa", (ctypes.POINTER(_Guid), ctypes.POINTER(_P)), ctypes.byref(guid), ctypes.byref(info))
            fine = time.monotonic() + ATTESA
            while True:
                stato = _prendi(info, 7, "stato", ctypes.c_int).value
                if stato == 1:
                    break
                if stato:  # 2 annullato, 3 errore
                    raise NonLetto("il lettore di testo di Windows non ha letto questa immagine")
                if time.monotonic() > fine:
                    raise NonLetto("il lettore di testo di Windows ci mette troppo")
                time.sleep(0.004)
            esito = _prendi(lavoro, 8, "risultato")
            righe = _prendi(esito, 6, "righe")
            fuori = []
            for riga in self._elenco(righe):
                parole = _prendi(riga, 6, "parole")
                try:
                    voci = []
                    for parola in self._elenco(parole):
                        r = _prendi(parola, 6, "posizione", _Rettangolo)
                        voci.append((self._testo(_prendi(parola, 7, "testo")), r.x, r.y, r.l, r.a))
                finally:
                    self._lascia(parole)
                if voci:
                    fuori.append(voci)
            return fuori
        finally:
            for oggetto in (righe, esito, info, lavoro, immagine, contenuto):
                self._lascia(oggetto)


# ------------------------------------------------------------------ il filo del lettore

class _Filo:
    def __init__(self) -> None:
        self.coda: queue.Queue = queue.Queue()
        self.errore: Exception | None = None
        self.bloccato = False
        threading.Thread(target=self._gira, name="jack-lettore", daemon=True).start()

    def _gira(self) -> None:
        lettore = None
        while True:
            dati, largo, alto, risposta = self.coda.get()
            try:
                lettore = lettore or _Lettore()
                risposta.put((lettore.leggi(dati, largo, alto), None))
            except Exception as exc:  # noqa: BLE001 - torna a chi l'ha chiesto
                risposta.put((None, exc if isinstance(exc, NonLetto) else NonLetto(f"il lettore di testo di Windows non c'e' ({exc})")))

    def leggi(self, dati: bytes, largo: int, alto: int) -> list[list[tuple]]:
        risposta: queue.Queue = queue.Queue(1)
        self.coda.put((dati, largo, alto, risposta))
        try:
            esito, errore = risposta.get(timeout=ATTESA + 5)
        except queue.Empty:
            self.bloccato = True  # la prossima volta se ne apre un altro
            raise NonLetto("il lettore di testo di Windows non risponde") from None
        if errore:
            raise errore
        return esito


_filo: _Filo | None = None
_chiave = threading.Lock()


def _parole(img) -> list[list[tuple]]:
    """Separata per le prove: qui si parla davvero con Windows."""
    global _filo
    if mac.altrove():
        grigia = img if img.mode == "L" else img.convert("L")
        try:
            return mac.parole(grigia.tobytes(), grigia.width, grigia.height)
        except mac.ErroreMac as exc:
            raise NonLetto(str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - torna a chi l'ha chiesto
            raise NonLetto(f"il lettore di scritte del Mac non ha risposto ({exc.__class__.__name__})") from exc
    if os.name != "nt":
        raise NonLetto("qui non c'e' uno schermo da leggere")
    with _chiave:
        if _filo is None or _filo.bloccato:
            _filo = _Filo()
        filo = _filo
    grigia = img if img.mode == "L" else img.convert("L")
    return filo.leggi(grigia.tobytes(), grigia.width, grigia.height)


# ------------------------------------------------------------------ da usare

def righe(img, ingrandisci: float = 2.0) -> list[tuple[str, float, float, float, float]]:
    """Le scritte dell'immagine: (testo, x, y, larghezza, altezza) in punti dell'immagine data. Le lettere piccole si leggono
    molto meglio ingrandite (misurato il 22/12: da 84-95% a 88-99%). Due scritte lontane sulla stessa riga (due colonne, il
    messaggio e l'ora) restano separate: ognuna ha il suo punto dove cliccare."""
    gruppi, f = _gruppi(img, ingrandisci)
    return sorted((_unisci(g, f) for g in gruppi), key=lambda r: (round(r[2] / 8), r[1]))


def dove(img, cerca: str) -> list[tuple[str, float, float, float, float, str]]:
    """Quelle parole precise nell'immagine, ognuna col suo posto: anche in mezzo a una riga («File  Modifica  Vista»). Se da qualche parte
    stanno da sole (un pulsante) contano solo quelle, non le stesse parole in mezzo a una frase. In fondo c'e' la frase intera di cui fanno parte: chi
    cerca «richiesta» e trova «Invia richiesta» deve saperlo prima di cliccare."""
    from . import pc_pagina
    netto = lambda t: re.sub(r"[^\w ]", "", pc_pagina.piano(t)).strip()
    voluto = netto(pc_pagina.corto(cerca))
    for ingrandisci in (2.0, 3.0, 1.5) if voluto else ():
        da_sole, in_mezzo = [], []
        gruppi, f = _gruppi(img, ingrandisci)
        for g in gruppi:
            if netto(" ".join(v[0] for v in g)) == voluto:
                da_sole.append((*_unisci(g, f), " ".join(v[0] for v in g)))
                continue
            for i in range(len(g)):
                fatto = ""
                for j in range(i, len(g)):
                    fatto = netto(f"{fatto} {g[j][0]}")
                    if fatto == voluto:
                        in_mezzo.append((*_unisci(g[i:j + 1], f), _frase(g, i, j)))
                    if len(fatto) >= len(voluto):
                        break
        if da_sole or in_mezzo:
            return da_sole or in_mezzo
    return []


def _frase(g: list[tuple], i: int, j: int) -> str:
    """Le parole da «i» a «j» con quelle attaccate, a uno spazio solo di distanza: due pulsanti vicini sono due frasi."""
    vicine = lambda a, b: b[1] - (a[1] + a[3]) <= 0.9 * max(a[4], b[4])
    while i and vicine(g[i - 1], g[i]):
        i -= 1
    while j + 1 < len(g) and vicine(g[j], g[j + 1]):
        j += 1
    return " ".join(v[0] for v in g[i:j + 1])


# ------------------------------------------------------------------ i campi, dove il programma e' solo un'immagine

_PIATTO = 4   # due punti vicini cosi' uguali (su 255) sono lo stesso sfondo


def casella(img, scritta: tuple) -> tuple[int, int, int, int] | None:
    """Il campo che ha accanto quella scritta (com'e' in «dove»: testo, x, y, larga, alta), come lo vede una persona: un riquadro vuoto alto una riga o due, alla sua
    destra, appena sotto, o tutto intorno (la scritta grigia dentro un campo vuoto). E' l'interno del riquadro: sinistra, alto, destra, basso. None = non si vede
    bene, o e' un pulsante (la sua scritta sta in mezzo). Serve dove i campi non si lasciano leggere: un desktop remoto, un gestionale vecchio."""
    g = img if img.mode == "L" else img.convert("L")
    p, (largo, alto) = g.load(), g.size
    x, y, w, h = (round(v) for v in scritta[1:5])
    u = max(9, h)   # quanto e' alta una lettera

    def piatto(cx: int, cy: int, dx: int, dy: int, massimo: int) -> int:
        """Di quanti punti si va avanti senza che cambi il colore."""
        v, n = p[cx, cy], 0
        while n < massimo and 0 <= cx + dx * (n + 1) < largo and 0 <= cy + dy * (n + 1) < alto and abs(p[cx + dx * (n + 1), cy + dy * (n + 1)] - v) <= _PIATTO:
            n += 1
        return n

    def campo(a: int, b: int, riga: int) -> tuple[int, int, int, int] | None:
        """Il tratto piatto da «a» a «b» su quella riga e' l'interno di un campo? Dappertutto alto uguale (dove c'e' una lettera, meno), e chiuso da un bordo."""
        if a <= 0 or b >= largo - 1 or b - a < max(36, 3 * u):
            return None
        alti = []
        for c in {a + 2, a + 5, b - 5, b - 2, *range(a + 2, b - 1, max(1, (b - a) // 14))}:
            su, giu = piatto(c, riga, 0, -1, 6 * u), piatto(c, riga, 0, 1, 6 * u)
            alti.append((su + giu + 1, riga - su, riga + giu))
        intero, su, giu = max(alti)
        if not 1.25 * u <= intero <= 5 * u or su <= 0 or giu >= alto - 1 or sum(q[0] >= intero - 3 for q in alti) < 3:
            return None
        # Le scritte che ci sono dentro (anche quella da cui si e' partiti): in un pulsante stanno in mezzo, in un campo cominciano a sinistra.
        a, b = min(a, a + u - piatto(a + u, su + 2, -1, 0, largo)), max(b, b - u + piatto(b - u, su + 2, 1, 0, largo))
        meta = [p[c, r] for r in (su + intero // 2, su + intero // 2 - 2, su + intero // 2 + 2) for c in range(a, b + 1)]
        fondo, passo = p[a + 2, (su + giu) // 2], b - a + 1
        piene = sorted(i % passo for i, v in enumerate(meta) if abs(v - fondo) > 40)
        if piene and piene[-1] - piene[0] >= 1.5 * u:
            prima, dopo = piene[0], passo - 1 - piene[-1]
            if prima > 0.7 * u and abs(prima - dopo) <= max(0.25 * max(prima, dopo), 0.5 * u):
                return None
        return a, su, b, giu

    # Alla sua destra, sulla stessa riga: appena sopra le lettere (cosi' va anche se nel campo c'e' gia' scritto qualcosa), in mezzo, appena sotto.
    for riga in (y - 3, y - 1, y + h // 2, y + h + 1, y + h + 3):
        if not 0 < riga < alto - 1:
            continue
        c, sporco = x + w + 2, 0
        while c < min(largo - 1, x + w + 45 * u) and sporco <= 2.5 * u:
            n = piatto(c, riga, 1, 0, largo)
            indietro = piatto(c, riga, -1, 0, largo) if c == x + w + 2 else 0   # la scritta grigia sta dentro il campo
            trovato = campo(c - indietro, c + n, riga)
            if trovato:
                return trovato
            sporco += n + 1 if n < u else 0   # altre lettere, un'icona: quello dopo non e' piu' il suo
            c += n + 1
    # Appena sotto, e che cominci dove comincia lei.
    for riga in range(y + h + 2, min(alto - 1, y + h + round(2.6 * u)), 2):
        c = min(largo - 2, x + min(w // 2, 2 * u))
        a, b = c - piatto(c, riga, -1, 0, largo), c + piatto(c, riga, 1, 0, largo)
        trovato = campo(a, b, riga) if x - 3 * u <= a <= x + 1.5 * u else None
        if trovato and trovato[1] >= y + h - 1:
            return trovato
    return None


_C_E = [0] + [255] * 255


def _intorno(i, quale, s: int = 1):
    """Ogni punto diventa il piu' chiaro (o il piu' scuro) fra lui e quelli che ha intorno, a «s» punti."""
    from PIL import ImageChops as C
    a = quale(quale(i, C.offset(i, s, 0)), C.offset(i, -s, 0))
    return quale(quale(a, C.offset(a, 0, s)), C.offset(a, 0, -s))


def su_bianco(img):
    """Le stesse scritte, scure su bianco. I lettori sono nati per i fogli di carta: le lettere bianche su un pulsante colorato le saltano, o
    leggono altro. Lo sfondo e' il colore delle zone piatte intorno alle lettere: si allarga dentro di loro e si toglie. Dove di piatto non
    c'e' niente (una foto) resta tutto com'era. Misurato il 23/12/2026 su 1300 scritte di schermate finte: Linux da 850 a 1296, Windows da 89 a 97 su 100."""
    from PIL import Image
    from PIL import ImageChops as C
    g = (img if img.mode == "L" else img.convert("L")).point([max(1, v) for v in range(256)])  # 0 vuol dire «non si sa»
    piatto = C.subtract(_intorno(g, C.lighter), _intorno(g, C.darker)).point([255 if v <= 8 else 0 for v in range(256)])
    piatto = C.darker(piatto, _intorno(_intorno(piatto, C.darker), C.lighter))  # il cuore di una lettera grande e' piatto anche lui, ma e' stretto
    dietro = C.darker(g, piatto)
    for s in (1, 1, 1, 2, 3, 3):
        dietro = Image.composite(dietro, _intorno(dietro, C.lighter, s), dietro.point(_C_E))
    return Image.composite(C.invert(C.difference(g, dietro)), g, dietro.point(_C_E))


# Il lettore di Windows ogni tanto spezza una parola: «Paes e», «A ri». Fra due parole vere lo spazio piu' stretto, su 405 in tre caratteri e cinque misure, e' 0,20 dell'altezza (25/12/2026).
# Solo li': il lettore del Mac le parole non le spezza, e quando non sa dove sta una le da' il posto di tutta la riga.
_MAI_UNO_SPAZIO = 0.13


def _gruppi(img, ingrandisci: float) -> tuple[list[list[tuple]], float]:
    """Le parole vicine sulla stessa riga, insieme, e di quanto era ingrandita l'immagine."""
    from PIL import Image
    if mac.SU_MAC:  # il lettore del Mac vede bene anche le lettere piccole: ingrandire costava fino a 10 secondi (22/12)
        ingrandisci /= 2
    f = min(max(1.0, ingrandisci), LATO_MASSIMO / max(img.size), (PUNTI_MASSIMI / max(1, img.width * img.height)) ** 0.5)
    grande = img.convert("L")
    if not mac.SU_MAC and f >= 0.98:  # il lettore del Mac i colori li capisce da solo
        grande = su_bianco(grande)
    if abs(f - 1) > 0.02:
        grande = grande.resize((max(1, int(img.width * f)), max(1, int(img.height * f))), Image.LANCZOS)
    else:
        f = 1.0
    if not mac.SU_MAC and f < 0.98:
        grande = su_bianco(grande)
    fuori = []
    for parole in _parole(grande):
        gruppo: list = []
        for voce in sorted((v for v in parole if v[0].strip()), key=lambda v: v[1]):
            vuoto = (voce[1] - (gruppo[-1][1] + gruppo[-1][3])) / max(voce[4], gruppo[-1][4], 1) if gruppo else 0
            if vuoto > 1.6:
                fuori.append(gruppo)
                gruppo = []
            if gruppo and vuoto < _MAI_UNO_SPAZIO and gruppo[-1][0][-1:].isalpha() and voce[0][:1].islower() and not mac.altrove():
                p = gruppo.pop()
                y0, y1 = min(p[2], voce[2]), max(p[2] + p[4], voce[2] + voce[4])
                voce = (p[0] + voce[0], p[1], y0, voce[1] + voce[3] - p[1], y1 - y0)
            gruppo.append(voce)
        if gruppo:
            fuori.append(gruppo)
    return fuori, f


def _unisci(parole: list[tuple], f: float) -> tuple[str, float, float, float, float]:
    x, y = min(v[1] for v in parole), min(v[2] for v in parole)
    x1, y1 = max(v[1] + v[3] for v in parole), max(v[2] + v[4] for v in parole)
    return " ".join(v[0] for v in parole), x / f, y / f, (x1 - x) / f, (y1 - y) / f
