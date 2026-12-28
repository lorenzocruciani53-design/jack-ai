"""I pezzi di Jack.exe restano a portata anche dopo un aggiornamento (28/12/2026).

Jack.exe e' un file solo: i suoi pezzi si leggono da li', uno alla volta, quando servono la prima volta. L'aggiornamento, a Jack aperto, mette un altro file al suo posto: da quel momento chi era gia' acceso cercava i suoi
pezzi dentro un programma diverso, e il browser del pannello, che si prepara alla prima richiesta, non partiva piu'. Jack allora apriva Chrome, e nessuno sapeva perche'.
Qui il file di quando ci si e' accesi resta aperto, e si legge da li' anche quando ha cambiato nome. Windows lo lascia rinominare e cancellare lo stesso: chi lo apre cosi' da' il permesso.
Solo su Windows: Jack.app non si cambia mentre gira, e su Linux il file di prima resta quello aperto (vedi jack_windows.py)."""
from __future__ import annotations

import os
import sys
import threading


class _Turno:
    """Il file aperto, a chi lo legge uno alla volta: «with open(...) as f», come lo usa chi carica i pezzi."""

    def __init__(self, file) -> None:
        self.file, self.uno = file, threading.Lock()

    def __enter__(self):
        self.uno.acquire()
        return self.file

    def __exit__(self, *_a) -> None:
        self.uno.release()


def _apri(percorso: str):
    """Il file aperto in sola lettura, lasciando agli altri di leggerlo, rinominarlo e cancellarlo."""
    import ctypes
    import msvcrt
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    k.CreateFileW.restype = wintypes.HANDLE
    maniglia = k.CreateFileW(percorso, 0x80000000, 0x1 | 0x2 | 0x4, None, 3, 0x80, None)
    if maniglia in (None, 0, wintypes.HANDLE(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    return os.fdopen(msvcrt.open_osfhandle(maniglia, os.O_RDONLY | os.O_BINARY | os.O_NOINHERIT), "rb")


def tieni() -> bool:
    """Da chiamare appena acceso. False = non serve (dal codice, Mac, Linux) o non si puo': si resta com'era prima."""
    lettore, archivio = sys.modules.get("pyimod01_archive"), getattr(sys.modules.get("pyimod02_importers"), "pyz_archive", None)
    if os.name != "nt" or not getattr(sys, "frozen", False) or lettore is None or archivio is None:
        return False
    try:
        mio = archivio._filename
        file = _apri(mio)
        file.seek(archivio._start_offset)
        if file.read(4) != b"PYZ\0":
            file.close()
            return False
    except (OSError, AttributeError):
        return False
    turno = _Turno(file)
    lettore.open = lambda nome, *a, **k: turno if nome == mio else open(nome, *a, **k)   # vale solo per chi carica i pezzi: gli altri usano l'«open» di Python
    return True
