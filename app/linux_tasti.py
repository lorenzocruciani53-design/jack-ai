"""Quale tasto fa ogni carattere, sulla tastiera che l'utente sta usando (23/12/2026). Serve su Linux con lo schermo nuovo (Wayland), dove non lo si puo'
chiedere allo schermo: lo dice libxkbcommon, la libreria che ogni Linux usa per la tastiera."""
from __future__ import annotations

import ctypes
import functools

from .linux_x11 import _ALTGR, _MAIUSC, _MODIFICATORI, NOMI, _simbolo

_PRIMO = 8   # xkb conta i tasti da 8 in piu' del sistema


class _Nomi(ctypes.Structure):
    _fields_ = [(n, ctypes.c_char_p) for n in ("rules", "model", "layout", "variant", "options")]


@functools.lru_cache(maxsize=8)
def mappa(lingua: str, variante: str = "", opzioni: str = "") -> dict[int, tuple[int, int]]:
    """{simbolo: (tasto, piano)}. Piano: 0 da solo, 1 col maiuscolo, 2 con AltGr, 3 con tutti e due. Vuoto = non si sa."""
    return _leggi(lingua, variante, opzioni)


@functools.lru_cache(maxsize=4)
def mappa_scritta(testo: str, gruppo: int = 0) -> dict[int, tuple[int, int]]:
    """Come «mappa», ma dalla tastiera com'e' davvero, scritta per intero (KDE la da' a chi la chiede). «gruppo»: quale delle sue lingue."""
    return _leggi(testo=testo, gruppo=gruppo)


def _leggi(lingua: str = "", variante: str = "", opzioni: str = "", testo: str = "", gruppo: int = 0) -> dict[int, tuple[int, int]]:
    try:
        x = ctypes.CDLL("libxkbcommon.so.0")
    except OSError:
        return {}
    p, u = ctypes.c_void_p, ctypes.c_uint32
    x.xkb_context_new.restype, x.xkb_context_new.argtypes = p, [ctypes.c_int]
    x.xkb_keymap_new_from_names.restype, x.xkb_keymap_new_from_names.argtypes = p, [p, ctypes.POINTER(_Nomi), ctypes.c_int]
    x.xkb_keymap_new_from_string.restype, x.xkb_keymap_new_from_string.argtypes = p, [p, ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
    x.xkb_keymap_num_layouts_for_key.restype, x.xkb_keymap_num_layouts_for_key.argtypes = u, [p, u]
    for f in (x.xkb_keymap_min_keycode, x.xkb_keymap_max_keycode):
        f.restype, f.argtypes = u, [p]
    x.xkb_keymap_num_levels_for_key.restype, x.xkb_keymap_num_levels_for_key.argtypes = u, [p, u, u]
    x.xkb_keymap_key_get_syms_by_level.restype = ctypes.c_int
    x.xkb_keymap_key_get_syms_by_level.argtypes = [p, u, u, u, ctypes.POINTER(ctypes.POINTER(u))]
    x.xkb_keymap_unref.argtypes = x.xkb_context_unref.argtypes = [p]
    x.xkb_keymap_unref.restype = x.xkb_context_unref.restype = None
    contesto = x.xkb_context_new(0)
    if not contesto:
        return {}
    nomi = _Nomi(None, None, (lingua or "us").encode(), variante.encode(), opzioni.encode() or None)
    tavola = x.xkb_keymap_new_from_string(contesto, testo.encode(), 1, 0) if testo else x.xkb_keymap_new_from_names(contesto, ctypes.byref(nomi), 0)
    if not tavola:
        x.xkb_context_unref(contesto)
        return {}
    simboli: dict[int, tuple[int, int]] = {}
    for codice in range(x.xkb_keymap_min_keycode(tavola), x.xkb_keymap_max_keycode(tavola) + 1):
        quante = x.xkb_keymap_num_layouts_for_key(tavola, codice)
        g = gruppo % quante if quante else 0   # invio, frecce e ctrl sono uguali in tutte le lingue, e ce n'e' una sola
        for piano in range(min(4, x.xkb_keymap_num_levels_for_key(tavola, codice, g))):
            quali = ctypes.POINTER(u)()
            if x.xkb_keymap_key_get_syms_by_level(tavola, codice, g, piano, ctypes.byref(quali)) != 1:
                continue
            s = quali[0]
            if (0xFE00 <= s <= 0xFFFF or s >= 0x10000000) and piano:   # invio, frecce, ctrl: solo da soli
                continue
            if s and (s not in simboli or simboli[s][1] > piano):
                simboli[s] = (codice - _PRIMO, piano)
    x.xkb_keymap_unref(tavola)
    x.xkb_context_unref(contesto)
    return simboli


def _si_batte(simboli: dict, s: int) -> bool:
    return s in simboli and (simboli[s][1] < 2 or _ALTGR in simboli)


def pezzi(testo: str, simboli: dict) -> list[tuple[bool, str]]:
    """Il testo diviso fra quello che si batte e quello che su questa tastiera non c'e'."""
    fuori: list[tuple[bool, str]] = []
    for c in testo:
        si = _si_batte(simboli, _simbolo(c))
        if fuori and fuori[-1][0] == si:
            fuori[-1] = (si, fuori[-1][1] + c)
        else:
            fuori.append((si, c))
    return fuori


def lettera(simboli: dict, s: int, al_contrario: bool = False) -> list[list]:
    """I colpi per un carattere: [[tasto, giu], ...]. «al_contrario»: il blocco delle maiuscole e' acceso."""
    codice, piano = simboli[s]
    sopra = [simboli[t][0] for t, serve in ((_ALTGR, piano & 2), (_MAIUSC, bool(piano & 1) != al_contrario)) if serve]
    return [*([t, True] for t in sopra), [codice, True], [codice, False], *([t, False] for t in reversed(sopra))]


def insieme(simboli: dict, tasti: list[str]) -> list[list]:
    """I colpi per una combinazione («ctrl», «shift», «t»)."""
    voluti = [simboli[NOMI.get(t) or _simbolo(t.lower())] for t in tasti]
    sopra = [v[0] for t, v in zip(tasti, voluti) if t in _MODIFICATORI]
    normali = [v for t, v in zip(tasti, voluti) if t not in _MODIFICATORI]
    if any(piano & 1 for _c, piano in normali) and simboli[_MAIUSC][0] not in sopra:  # «+» su certe tastiere sta sopra «=»
        sopra.append(simboli[_MAIUSC][0])
    return [*([t, True] for t in sopra), *(x for c, _p in normali for x in ([c, True], [c, False])), *([t, False] for t in reversed(sopra))]
