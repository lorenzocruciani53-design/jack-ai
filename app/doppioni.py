"""I file doppi: quelli con lo stesso contenuto, byte per byte, qualunque nome abbiano (24/12/2026).

«Ci sono foto doppie: metti nel cestino i doppioni e lasciane una per tipo»: un'AI vera ha guardato i nomi, e «IMG_2219 (1).jpg», che era un'altra foto, e' finita nel cestino con le
copie. Se due file sono uguali lo dice il contenuto, e quello si confronta qui. Gira sul PC, da file_pc."""
from __future__ import annotations

import hashlib
import os
import re
import time
from pathlib import Path

_LONTANO = 0x1000 | 0x400000   # sta solo su OneDrive: per confrontarlo bisognerebbe scaricarlo
_SA_DI_COPIA = re.compile(r"(?i)\(\d{1,3}\)|\bcopi[ae]\b|\bcopy\b|\bkopie\b|\bduplicat|[ _-]\d$")


def _impronta(p: Path, tutto: bool, fine: float) -> bytes | None:
    """None = non si legge, o e' finito il tempo. Prima l'inizio e la fine: due video diversi si vedono subito."""
    h = hashlib.blake2b(digest_size=20)
    try:
        with open(p, "rb") as f:
            if not tutto:
                h.update(f.read(65536))
                f.seek(max(0, os.fstat(f.fileno()).st_size - 65536))
                h.update(f.read(65536))
                return h.digest()
            while pezzo := f.read(4 << 20):
                h.update(pezzo)
                if time.monotonic() > fine:
                    return None
    except OSError:
        return None
    return h.digest()


def gruppi(file: list[Path], tempo: float = 60.0) -> tuple[list[list[Path]], bool]:
    """-> (i gruppi di file identici, ognuno di due o piu'; il confronto e' finito?). I file vuoti e quelli che stanno solo su OneDrive non si confrontano."""
    fine, intero = time.monotonic() + tempo, True
    per_peso: dict[tuple, list[Path]] = {}
    for p in file:
        try:
            st = os.stat(p)
        except OSError:
            continue
        if st.st_size and not getattr(st, "st_file_attributes", 0) & _LONTANO:
            per_peso.setdefault((st.st_size,), []).append(p)
    fuori = []
    for tutto in (False, True):
        ancora: dict[tuple, list[Path]] = {}
        for chiave, insieme in per_peso.items():
            if len(insieme) < 2:
                continue
            if tutto and chiave[0] <= 131072:   # gia' letti per intero
                fuori.append(insieme)
                continue
            for p in insieme:
                if time.monotonic() > fine or (i := _impronta(p, tutto, fine)) is None:
                    intero = intero and time.monotonic() <= fine
                    continue
                ancora.setdefault((chiave[0], i), []).append(p)
        per_peso = ancora
    return sorted(fuori + [g for g in per_peso.values() if len(g) > 1], key=lambda g: str(g[0]).lower()), intero


def chi_resta(gruppo: list[Path]) -> Path:
    """Di due uguali si tiene quello col nome suo, non «copia di…» o «(1)»; a pari nome il piu' vecchio."""
    def voto(p: Path):
        try:
            quando = p.stat().st_mtime
        except OSError:
            quando = 9e18
        return bool(_SA_DI_COPIA.search(p.stem)), quando, len(p.name), p.name.lower()
    return min(gruppo, key=voto)


def sembra_una_copia(p: Path) -> bool:
    return bool(re.search(r"(?i)\(\d{1,3}\)$|\bcopia\b|\bcopy\b|\bkopie\b", p.stem))
