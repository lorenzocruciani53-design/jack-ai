"""Battere un testo giusto su qualunque tastiera di Windows, e gli appunti senza far partire altri programmi (23/12/2026).

pyautogui immagina una tastiera americana: su quella italiana «@» e «#» non uscivano, «+» diventava «*» e «<» diventava «>». Una mail
scritta in un programma arrivava senza chiocciola, e «12+5» nella calcolatrice faceva 60. Qui un carattere si batte col suo tasto solo
se su QUESTA tastiera quel tasto da' proprio quel carattere, e lo si chiede a Windows; tutto il resto (i simboli con AltGr, gli accenti,
le emoji, i tasti che aspettano la lettera dopo, le lettere col BlocMaiusc acceso) si manda come carattere, senza tasti.

Le funzioni che parlano con Windows (_tastiera, _esce, _tasto, _manda) sono separate, cosi' le prove le sostituiscono. Sul Mac batte
app/mac.py, che manda gia' caratteri.
"""
from __future__ import annotations

import ctypes
import os
import re
import time

from .strato import mac

WINDOWS = os.name == "nt"
PEZZO = 16            # caratteri mandati insieme: fra un pezzo e l'altro si guarda se l'utente ha preso la tastiera
MASSIMO_BATTUTO = 300  # oltre si incolla
_SU, _CARATTERE = 0x0002, 0x0004
_MAIUSC, _BLOCMAIUSC = 0x10, 0x14
_SEGNI = (*range(0xBA, 0xC1), *range(0xDB, 0xE0), 0xE2, *range(0x30, 0x3A))   # i tasti dei segni, e la riga dei numeri


class NonArriva(Exception):
    """Windows non ha preso i tasti: di solito la finestra e' di un programma da amministratore."""


# ------------------------------------------------------------------ Windows (le prove li sostituiscono)

def _u():
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.GetForegroundWindow.restype = wintypes.HWND
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    u.GetKeyboardLayout.restype = ctypes.c_void_p
    u.VkKeyScanExW.argtypes, u.VkKeyScanExW.restype = [wintypes.WCHAR, ctypes.c_void_p], ctypes.c_short
    u.MapVirtualKeyExW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    u.ToUnicodeEx.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int, wintypes.UINT, ctypes.c_void_p]
    return u


def _tastiera() -> tuple:
    """(la tastiera scelta nella finestra davanti, il BlocMaiusc e' acceso)."""
    u = _u()
    return u.GetKeyboardLayout(u.GetWindowThreadProcessId(u.GetForegroundWindow(), None)), bool(u.GetKeyState(_BLOCMAIUSC) & 1)


def _tasto(c: str, quale) -> tuple[int, int] | None:
    """(tasto, modificatori) che su quella tastiera danno quel carattere; None se non c'e'."""
    v = _u().VkKeyScanExW(c, quale)
    if v == -1:
        return None
    if 0x60 <= v & 0xFF <= 0x6F:  # il punto del tastierino, che in un PC comandato da lontano diventa Canc: si cerca quello vero
        return next(((t, m) for t in _SEGNI for m in (0, 1) if _esce(t, bool(m), False, quale) == c), None)
    return v & 0xFF, v >> 8 & 0xFF


def _esce(tasto: int, maiusc: bool, bloc: bool, quale) -> str:
    """Il carattere che esce davvero premendo quel tasto: "" se aspetta la lettera dopo (l'accento su certe tastiere)."""
    u, stato, esce = _u(), (ctypes.c_ubyte * 256)(), ctypes.create_unicode_buffer(8)
    stato[_MAIUSC], stato[_BLOCMAIUSC] = 0x80 if maiusc else 0, 1 if bloc else 0
    n = u.ToUnicodeEx(tasto, u.MapVirtualKeyExW(tasto, 0, quale), ctypes.byref(stato), esce, 8, 4, quale)  # 4: non lascia tracce
    return esce.value[:n] if n > 0 else ""


def _manda(colpi: list[tuple], quale=None) -> None:
    """I colpi tutti insieme: in mezzo non ci finisce un tasto premuto dall'utente."""
    from ctypes import wintypes

    class Tasto(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.c_size_t)]

    class Mouse(ctypes.Structure):  # il piu' grande dei tre: da' la misura giusta
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class Quale(ctypes.Union):
        _fields_ = [("ki", Tasto), ("mi", Mouse)]

    class Input(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", Quale)]
    u = _u()
    righe = (Input * len(colpi))()
    for riga, (cosa, valore, segni) in zip(righe, colpi):
        riga.type = 1
        riga.u.ki = Tasto(0, valore, _CARATTERE | segni, 0, 0) if cosa == "c" else Tasto(
            valore, u.MapVirtualKeyExW(valore, 0, quale) & 0xFF, segni, 0, 0)
    if colpi and u.SendInput(len(colpi), righe, ctypes.sizeof(Input)) != len(colpi):
        raise NonArriva("Windows non ha preso i tasti.")


# ------------------------------------------------------------------ battere

# Il riquadro di testo del Blocco note di Windows 11 i tasti li guarda in ritardo, quando Jack li ha gia' lasciati (misurato su un Windows 11 vero il 25/12/2026): battendo si perdeva
# il Maiusc («Ada Verdolini: 15%?» diventava «ada verdolini; 155/»), mandando caratteri uscivano tutti uguali all'ultimo («!!!!!!»). Incollato arriva giusto, e subito.
SI_INCOLLA = ("RichEditD2DPT",)
TENUTO = 0.025   # secondi fra un tasto e l'altro di una scorciatoia
TENUTO_LI = 0.06   # e in quel riquadro li', che li guarda in ritardo
A_LUNGO = 0.15    # quando la prima volta e' uscita la lettera


def _riquadro() -> tuple:
    """Il riquadro dove sta il cursore nella finestra davanti, e la sua classe."""
    from ctypes import wintypes

    class Info(ctypes.Structure):
        _fields_ = [("quanto", wintypes.DWORD), ("segni", wintypes.DWORD), *((n, wintypes.HWND) for n in ("attivo", "cursore", "cattura", "menu", "sposta", "lineetta")), ("zona", wintypes.RECT)]
    try:
        u, info, nome = _u(), Info(), ctypes.create_unicode_buffer(120)
        info.quanto = ctypes.sizeof(Info)
        u.GetGUIThreadInfo.argtypes, u.GetClassNameW.argtypes = [wintypes.DWORD, ctypes.POINTER(Info)], [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        if u.GetGUIThreadInfo(u.GetWindowThreadProcessId(u.GetForegroundWindow(), None), ctypes.byref(info)) and info.cursore:
            u.GetClassNameW(info.cursore, nome, 120)
        return info.cursore, nome.value
    except (AttributeError, OSError):
        return None, ""


def _messaggio(riquadro, cosa: int, a: int, b: int) -> int | None:
    from ctypes import wintypes
    u, esito = _u(), ctypes.c_size_t()
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    return esito.value if u.SendMessageTimeoutW(riquadro, cosa, a, b, 2, 3000, ctypes.byref(esito)) else None


def colpi(testo: str, quale=None, bloc: bool = False) -> list[tuple]:
    """Come si batte quel testo: («t», tasto, giu'/su) o («c», carattere, giu'/su)."""
    fatti: list[tuple] = []
    for c in testo:
        t = _tasto(c, quale) if ord(c) < 0x10000 else None
        if t and t[1] in (0, 1) and _esce(t[0], bool(t[1]), bloc, quale) == c:
            maiusc = [("t", _MAIUSC, 0)] if t[1] else []
            fatti += [*maiusc, ("t", t[0], 0), ("t", t[0], _SU), *([("t", _MAIUSC, _SU)] if t[1] else [])]
            continue
        grezzo = c.encode("utf-16-le")  # le emoji sono fatte di due pezzi
        pezzi = [int.from_bytes(grezzo[i:i + 2], "little") for i in range(0, len(grezzo), 2)]
        fatti += [("c", p, 0) for p in pezzi] + [("c", p, _SU) for p in pezzi]
    return fatti


def batti(testo: str) -> None:
    """Batte un pezzo di testo dove c'e' il cursore, sulla finestra davanti."""
    quale, bloc = _tastiera()
    _manda(colpi(testo, quale, bloc), quale)


def vera(pg) -> bool:
    """«pg» e' davvero il mouse e la tastiera di questo Windows? Nelle prove e' finto, e allora qui non si tocca niente: il 23/12/2026
    una prova ha battuto per davvero nella finestra che l'utente aveva davanti."""
    return WINDOWS and not mac.altrove() and getattr(pg, "__name__", "") == "pyautogui"


def si_incolla(pg) -> bool:
    """Il cursore sta in un riquadro dove i tasti battuti in fretta arrivano sbagliati?"""
    return vera(pg) and _riquadro()[1] in SI_INCOLLA


def incolla_da_dentro(pg) -> bool:
    """Li' si incolla col messaggio di Windows, senza ctrl+v: una volta su dieci il Ctrl si perdeva e nel testo finiva una «v» (cosi' 50 giuste su 50). False = non e' uno di quei riquadri."""
    if fatto := si_incolla(pg):
        _messaggio(_riquadro()[0], 0x0302, 0, 0)   # WM_PASTE
    return fatto


def cursore_da_dentro(pg, in_cima: bool) -> bool:
    """Li' anche il cursore si sposta senza tasti: con «ctrl+Fine» senza Ctrl resterebbe sulla prima riga. False = non e' uno di quei riquadri."""
    if fatto := si_incolla(pg):
        dove = 0 if in_cima else 0x7FFFFFFF
        _messaggio(_riquadro()[0], 0x00B1, dove, dove)   # EM_SETSEL
    return fatto


_CAMPI_DI_WINDOWS = re.compile(r"(?i)(?:^|\.)(?:T?Edit|T?RichEdit\w*|TMemo|ThunderRT6TextBox)(?:\.|$)")   # «EditorDiCodice» no: quello alla domanda risponde sempre zero


def riquadro(pg) -> tuple:
    """Il campo di testo di Windows dove sta il cursore, e la sua classe. (None, "") = non e' uno di quelli, e non si puo' sapere che cosa ha dentro."""
    quale = _riquadro() if vera(pg) else (None, "")
    return quale if quale[0] and _CAMPI_DI_WINDOWS.search(quale[1]) else (None, "")


def vuoto(quale: tuple, entro: float = 1.5) -> bool:
    """Quel campo (tastiera.riquadro, preso prima di scrivere) resta senza neanche una lettera? Si chiede a lui: il cursore intanto puo' essere passato al campo dopo. Con pazienza: un programma
    lento risponde alla domanda prima di aver preso i tasti."""
    fine = time.monotonic() + entro
    while quale[0] and _messaggio(quale[0], 0x000E, 0, 0) == 0:   # WM_GETTEXTLENGTH
        if time.monotonic() > fine:
            return True
        time.sleep(0.05)
    return False


def insieme(pg, *tasti, tenuto: float = 0.0):
    """Una scorciatoia, coi tasti tenuti giu' un attimo come fa una persona. Nel Blocco note di Windows 11 un ctrl+s premuto di scatto una volta su quindici scriveva una «s» e non
    salvava; tenuto 5 centesimi di secondo, 30 salvati su 30 (25/12/2026)."""
    return pg.hotkey(*tasti, interval=tenuto or (TENUTO_LI if si_incolla(pg) else TENUTO)) if vera(pg) and len(tasti) > 1 else pg.hotkey(*tasti)


# ---- «ctrl+s» preso per una «s»: un PC lento guarda il tasto quando Ctrl e' gia' su. Non si salva niente, e nel documento dell'utente resta una lettera in piu' (26/12/2026, Windows 11 vero).
_IL_TESTO_RESTA = set("abcdefghijklmnopqrstuw")   # v incolla, x taglia, y e z vanno avanti e indietro: quelle il testo lo cambiano davvero
_E_IL_CURSORE_ANCHE = set("abcisu")   # copia, salva, grassetto: si resta li', e quello che e' scelto resta scelto


def puo_sfuggire(pg, tasti) -> bool:
    """Una scorciatoia di Ctrl con una lettera, di quelle che il testo non lo cambiano: se dopo c'e' una lettera in piu', l'ha scritta il programma."""
    return vera(pg) and len(tasti) in (2, 3) and "ctrl" in tasti[:-1] and set(tasti[:-1]) <= {"ctrl", "shift"} and tasti[-1] in _IL_TESTO_RESTA


def sfuggita(era: str | None, adesso: str | None, tasto: str) -> str | None:
    """Al posto della scorciatoia il programma ha scritto la lettera? Quello che era scelto, e che la lettera ha sostituito ("" = niente). None = no, o non si sa."""
    if era is None or not adesso or era == adesso:
        return None
    uguali = next((i for i, (a, b) in enumerate(zip(era, adesso)) if a != b), min(len(era), len(adesso)))
    for i in (uguali, uguali - 1):   # «sole» scelto e una «s» al suo posto: la prima lettera e' uguale a prima
        if not 0 <= i < len(adesso) or adesso[i].lower() != tasto:
            continue
        dopo = adesso[i + 1:]
        scelto = era[i:len(era) - len(dopo)]
        if len(era) - len(dopo) >= i and era.endswith(dopo) and (not scelto or tasto in _E_IL_CURSORE_ANCHE):
            return scelto
    return None


def scrivi(pg, testo: str) -> None:
    """Uguale, col Mac e coi PC dove questo modo non si puo' usare."""
    if not vera(pg):
        pg.write(testo, interval=0.01)
        return
    try:
        batti(testo)
    except (AttributeError, OSError):
        pg.write(testo, interval=0.01)


# ------------------------------------------------------------------ appunti

_TESTO = 13  # CF_UNICODETEXT


def _apri_appunti() -> tuple:
    from ctypes import wintypes
    u, k = _u(), ctypes.WinDLL("kernel32", use_last_error=True)
    u.OpenClipboard.argtypes, u.GetClipboardData.restype = [wintypes.HWND], ctypes.c_void_p
    u.SetClipboardData.argtypes, u.SetClipboardData.restype = [wintypes.UINT, ctypes.c_void_p], ctypes.c_void_p
    k.GlobalAlloc.argtypes, k.GlobalAlloc.restype = [wintypes.UINT, ctypes.c_size_t], ctypes.c_void_p
    k.GlobalLock.argtypes, k.GlobalLock.restype = [ctypes.c_void_p], ctypes.c_void_p
    k.GlobalUnlock.argtypes, k.GlobalSize.argtypes, k.GlobalSize.restype = [ctypes.c_void_p], [ctypes.c_void_p], ctypes.c_size_t
    for _ in range(20):  # un altro programma puo' tenerli aperti un attimo
        if u.OpenClipboard(None):
            return u, k
        time.sleep(0.03)
    raise OSError("appunti occupati")


def _blocco(k, dati: bytes):
    h = k.GlobalAlloc(0x0002, len(dati))
    p = k.GlobalLock(h)
    if not p:
        raise OSError("memoria")
    ctypes.memmove(p, dati, len(dati))
    k.GlobalUnlock(h)
    return h


def leggi_appunti() -> str | None:
    """Il testo copiato adesso; None = non c'e' testo (un'immagine, o niente)."""
    try:
        u, k = _apri_appunti()
    except OSError:
        return None
    try:
        if not (h := u.GetClipboardData(_TESTO)) or not (p := k.GlobalLock(h)):
            return None
        try:
            return ctypes.string_at(p, k.GlobalSize(h)).decode("utf-16-le", "replace").split("\0")[0]
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def con_aspetto() -> bool:
    """Quello che e' stato copiato porta con se' anche grassetti e colori (Word, WordPad, una pagina web)?"""
    u = _u()
    u.RegisterClipboardFormatW.argtypes = [ctypes.c_wchar_p]
    return any(u.IsClipboardFormatAvailable(u.RegisterClipboardFormatW(n)) for n in ("Rich Text Format", "HTML Format"))


def negli_appunti(testo: str) -> dict:
    """Mette il testo negli appunti. Ritorna com'erano prima, per rimetterceli (rimetti): solo se c'era del testo o niente."""
    u, k = _apri_appunti()
    try:
        prima = None
        if h := u.GetClipboardData(_TESTO):
            if p := k.GlobalLock(h):
                try:
                    prima = ctypes.string_at(p, k.GlobalSize(h)).decode("utf-16-le", "replace").split("\0")[0]
                finally:
                    k.GlobalUnlock(h)
        altro = prima is None and u.CountClipboardFormats() > 0  # un'immagine, dei file: non si sanno rimettere
        u.EmptyClipboard()
        if not u.SetClipboardData(_TESTO, _blocco(k, testo.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-16-le") + b"\0\0")):
            raise OSError("appunti rifiutati")
        # Quello che passa di qui e' di Jack: non resta nella cronologia degli appunti e non va negli altri PC dell'utente.
        u.SetClipboardData(u.RegisterClipboardFormatW("ExcludeClipboardContentFromMonitorProcessing"), _blocco(k, b"\0"))
    finally:
        u.CloseClipboard()
    return {"prima": prima, "altro": altro, "numero": u.GetClipboardSequenceNumber()}


def rimetti(com_erano: dict | None) -> None:
    """Rimette negli appunti quello che c'era, se nel frattempo nessuno ci ha messo altro."""
    if not com_erano or com_erano.get("altro"):
        return
    try:
        u, k = _apri_appunti()
        try:
            if u.GetClipboardSequenceNumber() != com_erano.get("numero"):
                return
            u.EmptyClipboard()
            if com_erano.get("prima"):
                u.SetClipboardData(_TESTO, _blocco(k, com_erano["prima"].encode("utf-16-le") + b"\0\0"))
        finally:
            u.CloseClipboard()
    except OSError:
        pass
