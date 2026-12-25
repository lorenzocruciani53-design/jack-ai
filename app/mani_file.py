"""Spostare, copiare e rinominare senza perdere mai niente (24/12/2026).

`os.rename` e `shutil.move` da soli non bastano. Provati apposta: due chat che spostano nella stessa cartella foto con lo stesso nome ne hanno perse sette per sempre;
una cartella con dentro un file aperto finiva meta' di qua e meta' di la', e Jack diceva «niente di fatto». Qui valgono tre regole:
- un file non finisce mai sopra un altro, nemmeno se compare proprio in quell'attimo (uno scaricamento che finisce, un'altra chat che lavora li');
- o e' fatto tutto o non e' successo niente: quello che non si riesce a spostare resta dov'e', intero;
- un collegamento a una cartella e' il collegamento: la cartella vera, che sta altrove, non si tocca.
E chi scrive (scrivi, riscrivi) prepara il file intero con un nome provvisorio: se il disco si riempie a meta' quello di prima e' ancora li', com'era.

Gira sul PC, da file_pc e stampa. Solo OSError: le parole per l'utente le mette chi chiama."""
from __future__ import annotations

import contextlib
import errno
import os
import re
import secrets
import shutil
import stat
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
_SCARTI = re.compile(r"(?i)^(?:~\$.*|desktop\.ini|thumbs\.db|\.ds_store)$")   # li rifa' il sistema, e quasi sempre sono bloccati


def collegamento(p: Path) -> bool:
    """Un collegamento a un'altra cartella (o a un file): su Windows anche le «giunzioni», che OneDrive e chi sposta le cartelle su un altro disco usano spesso."""
    try:
        return p.is_symlink() or p.is_junction()
    except OSError:
        return False


def senza_seguire(p: Path) -> Path:
    """Il percorso vero della cartella in cui sta, e il suo nome cosi' com'e': se e' un collegamento resta il collegamento."""
    p = Path(os.path.abspath(p))
    return p.resolve() if p.parent == p else p.parent.resolve() / p.name


def libero(p: Path, presi=(), cartella: bool | None = None) -> Path:
    """Quel nome, o «nome (2)» se c'e' gia'."""
    if not os.path.lexists(p) and p not in presi:
        return p
    base, est = (p.name, "") if (p.is_dir() if cartella is None else cartella) else (p.stem, p.suffix)
    m = re.fullmatch(r"(.+) \((\d+)\)", base)
    radice, n = (m[1], int(m[2]) + 1) if m else (base, 2)
    while os.path.lexists(q := p.with_name(f"{radice} ({n}){est}")) or q in presi:
        n += 1
    return q


def provvisorio(p: Path) -> Path:
    """Il nome che ha mentre nasce, nella stessa cartella. Ogni volta un altro: con «foto.png.jack» per tutti, due chat che convertivano le stesse foto si scrivevano addosso."""
    return p.with_name(f"{p.name[:200]}.{secrets.token_hex(4)}.jack")


def _stesso(a: Path, b: Path) -> bool:
    try:
        return a.parent == b.parent and a.name.lower() == b.name.lower() and os.path.samestat(os.lstat(a), os.lstat(b))
    except OSError:
        return False


def _solo_se_libero(da: Path, a: Path) -> bool:
    """Mac e Linux: il sistema cambia il nome solo se quello nuovo non c'e'. False = questo disco non lo sa fare."""
    import ctypes
    c = ctypes.CDLL(None, use_errno=True)
    prima, dopo = os.fsencode(str(da)), os.fsencode(str(a))
    try:
        fatto = c.renamex_np(prima, dopo, ctypes.c_uint(4)) if sys.platform == "darwin" else c.renameat2(-100, prima, -100, dopo, ctypes.c_uint(1))
    except AttributeError:
        return False
    if fatto == 0:
        return True
    n = ctypes.get_errno()
    if n in (errno.EINVAL, errno.ENOSYS, getattr(errno, "ENOTSUP", 0), getattr(errno, "EOPNOTSUPP", 0)):
        return False
    raise OSError(n, os.strerror(n), str(da), None, str(a))


def rinomina(da: Path, a: Path) -> None:
    """Il nome nuovo, solo se e' libero: se c'e' gia' FileExistsError, e niente e' cambiato. (Le maiuscole di uno stesso file si possono cambiare.)"""
    if os.name == "nt":
        os.rename(da, a)   # Windows non mette mai un file sopra un altro
        return
    try:
        if _solo_se_libero(da, a):
            return
        if os.path.lexists(a):
            raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST), str(a))
    except FileExistsError:
        if not _stesso(da, a):
            raise
    os.rename(da, a)


def altro_disco(exc: OSError) -> bool:
    return exc.errno == errno.EXDEV or getattr(exc, "winerror", 0) == 17


def butta(p: Path) -> None:
    """Via per davvero: solo per le copie a meta' fatte da qui, e per l'originale dopo che la copia su un altro disco e' intera."""
    def libera(fun, dove, _exc) -> None:   # un file di sola lettura su Windows non si toglie senza cambiargli quel segno
        os.chmod(dove, stat.S_IWRITE)
        fun(dove)
    if collegamento(p):
        os.rmdir(p) if WINDOWS and p.is_dir() else p.unlink()
    elif p.is_dir():
        shutil.rmtree(p, onexc=libera)
    elif os.path.lexists(p):
        try:
            p.unlink()
        except PermissionError:
            os.chmod(p, stat.S_IWRITE)
            p.unlink()


def tutti(d: Path):
    """I file di una cartella e di quelle dentro, senza seguire i collegamenti e senza gli scarti del sistema."""
    for sopra, cartelle, nomi in os.walk(d):
        qui = Path(sopra)
        cartelle[:] = sorted(c for c in cartelle if not collegamento(qui / c))
        yield from (qui / n for n in sorted(nomi) if not _SCARTI.match(n) and not collegamento(qui / n))


def _copia_li(da: Path, a: Path) -> list[OSError]:
    """Copia; i file che non si lasciano leggere sono nell'elenco, ognuno col suo perche'."""
    if not da.is_dir():
        shutil.copy2(da, a)
        return []
    mancati: list[OSError] = []

    def uno(prima: str, dopo: str) -> str:
        try:
            return shutil.copy2(prima, dopo)
        except OSError as exc:
            if exc.errno in (errno.ENOSPC, errno.EDQUOT) or getattr(exc, "winerror", 0) in (39, 112):
                raise _Pieno(exc.errno, exc.strerror, prima) from exc
            with contextlib.suppress(OSError):
                os.unlink(dopo)
            mancati.append(OSError(exc.errno or errno.EACCES, exc.strerror or "non si legge", prima))
            return dopo

    def salta(dove: str, nomi: list[str]) -> set[str]:
        return {n for n in nomi if _SCARTI.match(n) or collegamento(Path(dove) / n)}
    try:
        shutil.copytree(da.resolve(), a, copy_function=uno, ignore=salta)
    except _Pieno as exc:
        raise OSError(errno.ENOSPC, "non c'e' abbastanza spazio", str(a)) from exc
    except shutil.Error as exc:   # una cartella che non si lascia nemmeno guardare, o i segni (date, permessi) che quel disco non tiene
        for prima, dopo, perche in exc.args[0]:
            if not os.path.lexists(dopo):
                mancati.append(OSError(errno.EACCES, str(perche)[:120], str(prima)))
    return mancati


class _Pieno(Exception):
    """Il disco e' pieno: inutile provare con gli altri file."""


def _copiato(da: Path, a: Path) -> tuple[Path, list[OSError]]:
    """La copia nasce con un nome provvisorio e prende il suo alla fine: a meta' non si vede mai."""
    meta = provvisorio(a)
    cartella = da.is_dir()
    try:
        mancati = _copia_li(da, meta)
        while True:
            try:
                rinomina(meta, q := libero(a, cartella=cartella))
                return q, mancati
            except FileExistsError:   # nel frattempo ne e' arrivato un altro
                continue
    except BaseException:
        with contextlib.suppress(OSError):
            butta(meta)
        raise


def copia(da: Path, a: Path) -> tuple[Path, list[OSError]]:
    """-> (dove e' finito davvero: «nome (2)» se c'era gia', i file di dentro che non si sono lasciati copiare)."""
    return _copiato(da, a)


def sposta(da: Path, a: Path) -> tuple[Path, str]:
    """-> (dove e' finito davvero, che cosa c'e' da sapere). OSError = e' ancora tutto dov'era."""
    cartella = da.is_dir()
    if da.name != a.name and _stesso(da, a):   # cambiano solo le maiuscole: quello che c'e' gia' con quel nome e' lui, e diventava «A (2).txt»
        rinomina(da, a)
        return a, ""
    while True:
        try:
            rinomina(da, q := libero(a, cartella=cartella))
            return q, ""
        except FileExistsError:
            continue
        except OSError as exc:
            if not altro_disco(exc):
                raise
            break
    # Su un altro disco: prima la copia intera, poi via l'originale. Un collegamento non si copia: diventerebbe un'altra cosa.
    if collegamento(da):
        raise OSError(errno.ENOTSUP, "e' un collegamento a un'altra cartella, e su un altro disco non funzionerebbe piu'", str(da))
    q, mancati = _copiato(da, a)
    if mancati:
        butta(q)
        raise mancati[0]
    via = libero(da.with_name(da.name + ".jack"), cartella=True)
    try:
        os.rename(da, via)   # se dentro c'e' qualcosa di aperto Windows dice di no adesso, prima di aver tolto niente
    except OSError:
        butta(q)
        raise
    try:
        butta(via)
    except OSError:
        with contextlib.suppress(OSError):
            os.rename(via, da)
        return q, f"la copia e' intera, ma di quello di prima qualcosa non si e' lasciato togliere: e' rimasto in {da if os.path.lexists(da) else via}"
    return q, ""


def scrivi(p: Path, dati: bytes) -> Path:
    """Un file nuovo, tutto o niente. -> dove e' finito davvero («nome (2)» se c'era gia'). OSError = non e' rimasto niente."""
    q = provvisorio(p)
    try:
        q.write_bytes(dati)
        return sposta(q, p)[0]
    finally:
        with contextlib.suppress(OSError):
            q.unlink(missing_ok=True)


def riscrivi(p: Path, dati: bytes, era: bytes | None = None) -> None:
    """Al posto di quello che c'e' in quel file, coi suoi permessi e le sue date. Finche' quello nuovo non e' tutto sul disco quello di prima resta com'e'. «era»: quello che ci si
    aspetta di trovare (se nel frattempo ci ha scritto un altro non si tocca). OSError = non e' cambiato niente."""
    p = p.resolve()   # attraverso un collegamento si cambia il file vero, non il collegamento
    q = provvisorio(p)
    try:
        q.write_bytes(dati)
        if era is not None and p.read_bytes() != era:
            raise OSError(errno.EBUSY, "e' cambiato proprio adesso", str(p))
        for giro in range(6):
            try:
                _al_suo_posto(q, p)
                return
            except PermissionError:   # un antivirus o OneDrive lo guardano per un attimo
                if giro == 5:
                    raise
                time.sleep(0.15)
    finally:
        with contextlib.suppress(OSError):
            q.unlink(missing_ok=True)


def _al_suo_posto(q: Path, p: Path) -> None:
    if WINDOWS:
        import ctypes
        from ctypes import wintypes as w
        cambia = ctypes.WinDLL("kernel32", use_last_error=True).ReplaceFileW   # tiene permessi, data di nascita e tutto quello che il file aveva attaccato
        cambia.argtypes, cambia.restype = (w.LPCWSTR, w.LPCWSTR, w.LPCWSTR, w.DWORD, w.LPVOID, w.LPVOID), w.BOOL
        if cambia(str(p), str(q), None, 0, None, None):
            return
        if ctypes.get_last_error() in (5, 32, 33):
            raise PermissionError(errno.EACCES, "e' aperto in un altro programma", str(p))
    else:
        with contextlib.suppress(OSError):
            shutil.copystat(p, q)
            os.utime(q)
    os.replace(q, p)


def chi_lo_usa(p: Path) -> list[str]:
    """I programmi che tengono aperto quel file (o un file di quella cartella), col nome che si legge: «Microsoft Word». Lo dice Windows; altrove [] (li' un file aperto si sposta lo stesso)."""
    if not WINDOWS:
        return []
    import ctypes
    from ctypes import wintypes as w

    class Programma(ctypes.Structure):
        _fields_ = [("pid", w.DWORD), ("nato", w.FILETIME), ("nome", w.WCHAR * 256), ("servizio", w.WCHAR * 64), ("tipo", ctypes.c_int), ("stato", w.DWORD), ("sessione", w.DWORD), ("riparte", w.BOOL)]
    try:
        quali = [str(p)] if not p.is_dir() else [str(x) for x, _n in zip(tutti(p), range(300))]
        rm, segno, chiave = ctypes.WinDLL("rstrtmgr"), w.DWORD(), ctypes.create_unicode_buffer(33)
        if not quali or rm.RmStartSession(ctypes.byref(segno), 0, chiave):
            return []
        try:
            if rm.RmRegisterResources(segno, len(quali), (w.LPCWSTR * len(quali))(*quali), 0, None, 0, None):
                return []
            serve, quanti, perche, dati = w.UINT(), w.UINT(10), w.DWORD(), (Programma * 10)()
            if rm.RmGetList(segno, ctypes.byref(serve), ctypes.byref(quanti), dati, ctypes.byref(perche)) not in (0, 234):
                return []
            return list(dict.fromkeys(dati[i].nome.strip() for i in range(min(quanti.value, 10)) if dati[i].nome.strip()))[:3]
        finally:
            rm.RmEndSession(segno)
    except Exception:  # noqa: BLE001 - e' un aiuto in piu'
        return []


def senza_cestino(p: Path) -> bool:
    """Una chiavetta o una cartella di rete: li' Windows non ha un cestino, e «cestinare» sarebbe cancellare per sempre."""
    if not WINDOWS:
        return False
    import ctypes
    radice = os.path.splitdrive(str(p))[0]
    return radice.startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(radice + "\\") in (2, 4, 5)
