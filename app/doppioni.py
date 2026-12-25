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


def solo_lontano(p: Path) -> bool:
    try:
        return bool(getattr(os.stat(p), "st_file_attributes", 0) & _LONTANO)
    except OSError:
        return False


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


def gruppi(file: list[Path], tempo: float = 60.0) -> tuple[list[list[Path]], bool, list[Path]]:
    """-> (i gruppi di file identici, ognuno di due o piu'; il confronto e' finito?; quelli che potevano essere uguali a un altro e non si sono confrontati: stanno solo su OneDrive, o non si
    leggono). I file vuoti non contano."""
    fine, intero, lontani, saltati = time.monotonic() + tempo, True, {}, []
    per_peso: dict[tuple, list[Path]] = {}
    for p in file:
        try:
            st = os.stat(p)
        except OSError:
            saltati.append(p)
            continue
        if st.st_size:
            (lontani if getattr(st, "st_file_attributes", 0) & _LONTANO else per_peso).setdefault((st.st_size,), []).append(p)
    saltati += [p for peso, pp in lontani.items() if len(pp) + len(per_peso.get(peso, ())) > 1 for p in pp]   # uno col peso tutto suo e' diverso dagli altri di sicuro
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
                    if time.monotonic() > fine:
                        intero = False
                    else:
                        saltati.append(p)
                    continue
                ancora.setdefault((chiave[0], i), []).append(p)
        per_peso = ancora
    return sorted(fuori + [g for g in per_peso.values() if len(g) > 1], key=lambda g: str(g[0]).lower()), intero, saltati


_DEI_PROGRAMMI = re.compile(r"(?i)node_modules|bower_components|site-packages|__pycache__|\.?venv|\$recycle\.bin|system volume information")
_UN_PROGRAMMA = re.compile(r"(?i).+\.(?:exe|dll|sys|so|dylib|jar)")


def sotto(base: Path, tempo: float = 10.0, massimo: int = 200_000) -> tuple[list[Path], list[Path], bool]:
    """-> (i file di una cartella e di quelle dentro, le cartelle di programmi lasciate stare, si e' guardato tutto?). Niente collegamenti ne' cartelle nascoste; e due file uguali dentro a un
    programma, o a un progetto, servono tutti e due."""
    fine, da_vedere, file, programmi = time.monotonic() + tempo, [base], [], []
    while da_vedere:
        if time.monotonic() > fine or len(file) > massimo:
            return file, programmi, False
        qui = da_vedere.pop()
        try:
            voci = sorted(os.scandir(qui), key=lambda x: x.name.lower())
        except OSError:
            continue
        if qui != base and any(_UN_PROGRAMMA.fullmatch(x.name) for x in voci):
            programmi.append(qui)
            continue
        for x in voci:
            try:
                if x.name.startswith((".", "~$")) or x.is_symlink() or x.is_junction() or getattr(x.stat(follow_symlinks=False), "st_file_attributes", 0) & 0x6:   # nascosto, o di sistema
                    continue
                if not x.is_dir(follow_symlinks=False):
                    file.append(Path(x.path))
                elif _DEI_PROGRAMMI.fullmatch(x.name):
                    programmi.append(Path(x.path))
                else:
                    da_vedere.append(Path(x.path))
            except OSError:
                continue
    return file, programmi, True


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
