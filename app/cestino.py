"""Il Cestino del computer: che cosa c'e' dentro, e rimettere un file dov'era (25/12/2026).

«Ho buttato per sbaglio la ricetta delle lasagne, stava sul desktop: rimettila al suo posto»: Jack la cercava in tutte le cartelle, poi diceva che un file cancellato non si puo'
ricostruire, e del Cestino non parlava nemmeno. Qui lo legge com'e' fatto su ogni computer:
- Windows: in $Recycle.Bin, per ogni cosa buttata, «$I…» (da dove veniva e quando) e «$R…» (il file, o la cartella intera). Su tutti i dischi, e solo quello dell'utente.
- Linux: Trash/info e Trash/files (le regole di freedesktop.org), anche sugli altri dischi.
- Mac: la cartella .Trash; da dove veniva ogni cosa lo scrive il Finder. Se Jack li' non puo' guardare, i nomi li chiede al Finder: allora il posto di prima non si sa.

Non svuota niente e non sovrascrive niente. Chi cerca, chi controlla che il posto sia dell'utente e chi racconta e' file_pc.py."""
from __future__ import annotations

import contextlib
import errno
import os
import re
import struct
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from . import mani_file

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
QUANTE, TEMPO = 6000, 4.0   # le piu' recenti: un cestino mai svuotato puo' averne decine di migliaia
_CESTINI: list | None = None   # solo per le prove: le cartelle da guardare al posto di quelle vere
_RADICE = "/"            # sui Mac il Finder scrive «Users/anna/Desktop/», senza la barra davanti
_DEL_DISCO = re.compile(r"^(?:System/Volumes/Data/)+(?=.)")   # o «System/Volumes/Data/Users/anna/Desktop/»: da macOS 10.15 il disco e' in due pezzi, e per tutti quello e' «/Users/…» (25/12/2026)


# ------------------------------------------------------------------ Windows

def _chi_sono() -> str:
    """Il numero dell'utente (SID): nel Cestino di un disco c'e' una cartella per ognuno."""
    import ctypes
    from ctypes import wintypes
    a, k = ctypes.WinDLL("advapi32"), ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = wintypes.HANDLE
    a.OpenProcessToken.argtypes = (wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE))
    a.GetTokenInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
    a.ConvertSidToStringSidW.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
    k.LocalFree.argtypes, k.CloseHandle.argtypes = (ctypes.c_void_p,), (wintypes.HANDLE,)
    segno, quanto, scritto = wintypes.HANDLE(), wintypes.DWORD(), ctypes.c_void_p()
    if not a.OpenProcessToken(k.GetCurrentProcess(), 0x8, ctypes.byref(segno)):
        return ""
    try:
        a.GetTokenInformation(segno, 1, None, 0, ctypes.byref(quanto))
        dati = ctypes.create_string_buffer(max(quanto.value, 64))
        if not a.GetTokenInformation(segno, 1, dati, len(dati), ctypes.byref(quanto)) or not a.ConvertSidToStringSidW(ctypes.cast(dati, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.byref(scritto)):
            return ""
        try:
            return ctypes.wstring_at(scritto.value)
        finally:
            k.LocalFree(scritto)
    finally:
        k.CloseHandle(segno)


def _di_windows() -> list[Path]:
    import ctypes
    io_sono, k = _chi_sono(), ctypes.windll.kernel32
    dischi = [f"{chr(65 + i)}:\\" for i in range(26) if k.GetLogicalDrives() >> i & 1]
    return [d for r in dischi if io_sono and k.GetDriveTypeW(r) == 3 and (d := Path(r) / "$Recycle.Bin" / io_sono).is_dir()]


def _da_dove(dati: bytes) -> tuple[str, float, int] | None:
    """Un file «$I…»: (percorso di prima, quando e' stato buttato, quanto e' grande). Il formato 1 e' fino a Windows 8, il 2 da Windows 10."""
    if len(dati) < 28:
        return None
    formato, peso, quando = struct.unpack_from("<qqq", dati)
    if formato == 2:
        lungo = struct.unpack_from("<i", dati, 24)[0]
        grezzo = dati[28:28 + 2 * lungo] if 0 < lungo < 40_000 else b""
    else:
        grezzo = dati[24:24 + 520] if formato == 1 else b""
    era = grezzo[:len(grezzo) // 2 * 2].decode("utf-16-le", "replace").split("\0")[0]
    return (era, quando / 1e7 - 11_644_473_600, peso) if re.match(r"[A-Za-z]:\\|\\\\", era) else None


def _voci_windows(d: Path, fine: float) -> tuple[list[dict], bool]:
    fuori, note = [], []
    with os.scandir(d) as dentro:
        for x in dentro:
            if x.name[:2].upper() == "$I":
                with contextlib.suppress(OSError):
                    note.append((x.stat().st_mtime, Path(x.path)))
    note.sort(key=lambda n: -n[0])

    def leggi(i: Path) -> dict | None:
        r = i.with_name("$R" + i.name[2:])
        try:
            detto = _da_dove(i.read_bytes()[:90_000])
            if detto and os.path.lexists(r):
                return {"n": re.split(r"[\\/]", detto[0])[-1], "p": Path(detto[0]), "qui": r, "nota": i, "t": detto[1], "b": detto[2], "d": r.is_dir()}
        except (OSError, struct.error):
            pass
        return None
    with ThreadPoolExecutor(8) as insieme:   # uno alla volta l'antivirus li controlla in 6 millesimi l'uno: duemila cose buttate non si leggevano in tempo (25/12/2026)
        for k in range(0, len(note), 64):
            if len(fuori) >= QUANTE or time.monotonic() > fine:
                return fuori, True
            fuori += [v for v in insieme.map(leggi, [i for _quando, i in note[k:k + 64]]) if v]
    return fuori, False


# ------------------------------------------------------------------ Linux

def _di_linux() -> list[tuple[Path, Path]]:
    """(il cestino, la cartella da cui partono i percorsi scritti a meta'): quello di casa, e quelli delle chiavette e degli altri dischi."""
    fuori = [(Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "Trash", Path("/"))]
    with contextlib.suppress(OSError):
        for riga in Path("/proc/mounts").read_text(encoding="utf-8", errors="replace").splitlines():
            pezzi = riga.split(" ")
            if len(pezzi) > 1 and re.match(r"/(?:media|mnt|run/media)/", pezzi[1]):
                su = Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), pezzi[1]))
                fuori += [(x, su) for x in (su / f".Trash-{os.getuid()}", su / ".Trash" / str(os.getuid())) if x.is_dir()]
    return fuori


def _voci_linux(cestino: Path, su: Path, fine: float) -> tuple[list[dict], bool]:
    fuori, note = [], []
    with os.scandir(cestino / "info") as dentro:
        for x in dentro:
            if x.name.endswith(".trashinfo"):
                with contextlib.suppress(OSError):
                    note.append((x.stat().st_mtime, Path(x.path)))
    note.sort(key=lambda n: -n[0])
    for segnato, i in note:
        if len(fuori) >= QUANTE or time.monotonic() > fine:
            return fuori, True
        qui = cestino / "files" / i.name[:-len(".trashinfo")]
        try:
            scritto = i.read_text(encoding="utf-8", errors="replace")[:20_000]
            era, quando = re.search(r"^Path=(.+)$", scritto, re.M), re.search(r"^DeletionDate=(\S+)", scritto, re.M)
            if not era or not os.path.lexists(qui):
                continue
            with contextlib.suppress(ValueError):
                segnato = datetime.fromisoformat(quando[1]).timestamp() if quando else segnato
            p, st = su / unquote(era[1].strip()), os.lstat(qui)
            fuori.append({"n": p.name, "p": p, "qui": qui, "nota": i, "t": segnato, "b": st.st_size, "d": qui.is_dir()})
        except OSError:
            continue
    return fuori, False


# ------------------------------------------------------------------ Mac

def _posti_del_finder(dati: bytes) -> dict[str, dict[str, str]]:
    """Il .DS_Store del Cestino: per ogni nome, la cartella («ptbL») e il nome («ptbN») che aveva prima, scritti cosi': quanto e' lungo il nome, il nome, «ptbL», «ustr», quanto, che cosa."""
    posti: dict[str, dict[str, str]] = {}
    for che in (b"ptbL", b"ptbN"):
        i = dati.find(che + b"ustr")
        while i >= 0 and i + 12 <= len(dati):
            lungo = struct.unpack_from(">I", dati, i + 8)[0]
            for n in range(1, 256):
                s = i - 2 * n - 4
                if s < 0:
                    break
                if struct.unpack_from(">I", dati, s)[0] == n:
                    nome = unicodedata.normalize("NFC", dati[s + 4:i].decode("utf-16-be", "replace"))
                    if 0 < lungo < 4000:
                        posti.setdefault(nome, {})[che.decode()] = dati[i + 12:i + 12 + 2 * lungo].decode("utf-16-be", "replace")
                    break
            i = dati.find(che + b"ustr", i + 4)
    return posti


def _voci_mac(cestino: Path, fine: float) -> tuple[list[dict], bool]:
    fuori, posti = [], {}
    with contextlib.suppress(OSError):
        posti = _posti_del_finder((cestino / ".DS_Store").read_bytes()[:8 * 1024 ** 2])
    for x in sorted(os.scandir(cestino), key=lambda x: -x.stat(follow_symlinks=False).st_ctime):
        if x.name == ".DS_Store":
            continue
        if len(fuori) >= QUANTE or time.monotonic() > fine:
            return fuori, True
        detto, st = posti.get(unicodedata.normalize("NFC", x.name)) or {}, x.stat(follow_symlinks=False)
        nome = detto.get("ptbN") or x.name
        fuori.append({"n": nome, "p": Path(_RADICE + _DEL_DISCO.sub("", detto["ptbL"].strip("/"))) / nome if detto.get("ptbL") else None, "qui": Path(x.path), "nota": None, "t": st.st_ctime, "b": st.st_size, "d": x.is_dir(follow_symlinks=False)})
    return fuori, False


def _finder(*righe: str, dati: tuple = ()) -> str:
    comando = ["osascript", *[p for r in ("on run a", 'tell application "Finder"', *righe, "end tell", "end run") for p in ("-e", r)], *dati]
    fatto = subprocess.run(comando, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    if fatto.returncode:
        raise OSError(errno.EACCES, (fatto.stderr or "il Finder non risponde").strip()[:160])
    return fatto.stdout


def _voci_dal_finder() -> list[dict]:
    """macOS non lascia guardare in .Trash ai programmi che non hanno «Accesso completo al disco»: i nomi li dice il Finder, da dove venivano no."""
    detti = _finder('set t to ""', "repeat with x in (get items of trash)", "set t to t & (name of x) & linefeed", "end repeat", "return t")
    return [{"n": n, "p": None, "qui": None, "nota": None, "t": 0.0, "b": 0, "d": False} for n in detti.splitlines() if n.strip()][:QUANTE]


# ------------------------------------------------------------------ per tutti

def voci(chiedi: bool = True, tempo: float = TEMPO) -> tuple[list[dict], bool]:
    """Quello che c'e' nel Cestino, dal piu' recente: (nome, dove stava, dov'e' adesso, quando); True = non ha fatto in tempo a guardarlo tutto. OSError = non si lascia leggere.
    chiedi=False: su un Mac dove non si puo' guardare non si disturba il Finder (la prima volta macOS chiede il permesso all'utente)."""
    fine, fuori, tagliato, guaio, letti = time.monotonic() + tempo, [], False, None, 0
    if WINDOWS:
        giri = [(_voci_windows, (d,)) for d in (_CESTINI if _CESTINI is not None else _di_windows())]
    elif SU_MAC:
        giri = [(_voci_mac, (d,)) for d in (_CESTINI if _CESTINI is not None else [Path.home() / ".Trash"])]
    else:
        giri = [(_voci_linux, d) for d in (_CESTINI if _CESTINI is not None else _di_linux())]
    for fai, dove in giri:
        try:
            trovate, a_meta = fai(*dove, fine)
            fuori, tagliato, letti = fuori + trovate, tagliato or a_meta, letti + 1
        except FileNotFoundError:   # non ci ha mai buttato niente
            letti += 1
        except OSError as exc:
            guaio = exc
    if guaio and not letti:
        if not SU_MAC or not chiedi:
            raise guaio
        fuori = _voci_dal_finder()
    return sorted(fuori, key=lambda v: -v["t"]), tagliato


def rimetti(v: dict, dove: Path) -> Path:
    """Quella cosa, dal Cestino a «dove» (percorso intero, col nome). -> dov'e' finita davvero: «nome (2)» se li' c'era gia' qualcosa. OSError = e' ancora nel Cestino."""
    if v["qui"] is None:
        if os.path.lexists(dove):
            raise OSError(errno.EEXIST, f"in {dove.parent} c'e' gia' un altro file con quel nome", str(dove))
        _finder("set c to (POSIX file (item 2 of a)) as alias", "move (first item of trash whose name is (item 1 of a)) to c", dati=(v.get("chi") or v["n"], str(dove.parent)))
        q = dove.parent / (v.get("chi") or v["n"])   # «chi»: come si chiama nel Cestino, se non e' il suo nome
        if not os.path.lexists(q):
            raise OSError(errno.EIO, "il Finder dice di averlo spostato, ma li' non c'e'", str(q))
        return mani_file.sposta(q, dove)[0] if q.name != dove.name else q
    q = mani_file.sposta(v["qui"], dove)[0]
    if v["nota"]:
        with contextlib.suppress(OSError):
            v["nota"].unlink()
    if WINDOWS and _CESTINI is None:
        with contextlib.suppress(Exception):   # l'icona del Cestino, se adesso e' vuoto
            import ctypes
            ctypes.windll.shell32.SHUpdateRecycleBinIcon()
    return q
