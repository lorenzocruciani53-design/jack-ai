"""Le mani di Jack dove non c'e' Windows: sul Mac app/mac.py, su Linux app/linux.py, con le stesse funzioni e gli stessi nomi.

«from .strato import mac» da' quella giusta per questo computer: chi la usa chiede «mac.altrove()» (siamo su uno di questi due?) e
«mac.SU_MAC» solo per cio' che riguarda davvero il Mac (il tasto cmd, le app di Apple).
"""
from __future__ import annotations

import os
import sys

from . import mac as _mac

# Solo un Linux con uno schermo: il server di Jack e le prove online sono Linux senza, e li' non c'e' niente da toccare.
SU_LINUX = sys.platform.startswith("linux") and bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _quale():
    if SU_LINUX and not _mac.SU_MAC:  # le prove del Mac girano anche su Linux: li' vale il Mac finto
        from . import linux
        return linux
    return _mac


class _Strato:
    def __getattr__(self, nome: str):
        return getattr(_mac if nome == "SU_MAC" else _quale(), nome)

    def __setattr__(self, nome: str, valore) -> None:
        setattr(_mac if nome == "SU_MAC" else _quale(), nome, valore)


mac = _Strato()
