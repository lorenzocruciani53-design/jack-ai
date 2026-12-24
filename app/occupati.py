"""Programmi che non hanno ancora finito di rispondere a un comando dato «da dentro», senza mouse (24/12/2026).

Un programma .NET (quasi tutti i gestionali) a cui si preme da dentro un pulsante che apre una finestrella risponde solo quando quella si chiude, e intanto ogni lettura al modo
di adesso (UI Automation) resta appesa per un minuto. Misurato sui PC usa e getta: col messaggio di Windows lo stesso pulsante si preme in un attimo, anche dietro un'altra
finestra, e il programma resta sveglio; e al modo di una volta (MSAA) la finestrella si legge in pochi centesimi anche mentre lui e' appeso. Percio':
- i pulsanti che hanno una finestrella loro si premono col messaggio (col_messaggio);
- se qualcos'altro premuto non risponde, quel programma resta segnato qui: si legge al modo di una volta e si risponde alla finestrella col messaggio, finche' non si chiude."""
from __future__ import annotations

import re
import time

from . import posto

ATTESA = 1.0   # secondi senza risposta: da li' in poi al modo di adesso non si chiede piu' niente
ASPETTA_LUI = ("Quel programma ha aperto una finestrella e aspetta una risposta li': prima rispondi a quella (la vedi in cima all'elenco, rileggendo la finestra). "
               "Per scriverci dentro portala davanti con pc_finestre e usa mouse e tastiera.")
_NET = re.compile(r"(?i)^windowsforms\d+\.button")
_PULSANTI = re.compile(r"(?i)^(?:windowsforms\d+\.button|button$|tbutton$|tbitbtn$|thunder\w*commandbutton$)")   # hanno una finestra loro e capiscono BM_CLICK
_IN_CORSO: dict[int, dict] = {}   # il programma -> il comando che sta ancora girando, e le finestre che aveva prima


def _sue(chi: int) -> set[int]:
    return {f[0] for f in posto._pila() if f[1] == chi}


def _u():
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    u.IsWindowVisible.argtypes = u.IsWindowEnabled.argtypes = [wintypes.HWND]
    return u


def premendo(finestra: int, filo) -> None:
    """Parte adesso un comando dato da dentro a quel programma, in quel filo."""
    chi = posto._processo(finestra)
    if chi:
        _IN_CORSO[chi] = {"filo": filo, "da": time.time(), "prima": _sue(chi), "nuove": set()}


def occupato(finestra: int) -> bool:
    """Il programma di quella finestra e' appeso? Finche' il comando non torna, o finche' resta aperta la finestrella che ha aperto (Windows dopo un minuto si arrende, lui no)."""
    if not _IN_CORSO:
        return False
    chi = posto._processo(finestra)
    c = _IN_CORSO.get(chi)
    if not c:
        return False
    if c["filo"].is_alive():
        if time.time() - c["da"] < ATTESA:
            return False
        c["nuove"] = _sue(chi) - c["prima"]
        return True
    if c["nuove"] & _sue(chi):
        return True
    _IN_CORSO.pop(chi, None)
    return False


def leggi(finestra: int, tick) -> dict:
    """La finestra al modo di una volta, come elementi._interroga: prima le finestrelle che il suo programma ci ha aperto sopra."""
    from . import dove_app, elementi
    voci = []
    for h, _classe in elementi._riquadri(finestra):
        voci += [{**e, "su": True} for e in elementi._all_antica(h)]
    voci += elementi._all_antica(finestra, secondi=1.5)
    return {"finestra": posto._titolo(finestra), "elementi": voci, "hwnd": finestra, "tick": tick, "app": dove_app._exe(finestra), "antica": True}


def _piano(nome: str) -> str:
    return " ".join(re.sub(r"&(.)", r"\1", str(nome or "")).split()).casefold()


def pulsante(finestra: int, e: dict, zona: tuple) -> int:
    """Il pulsante con quel nome, cercato fra le finestre del programma senza chiedergli niente. 0 = non ha una finestra sua, o ce n'e' piu' d'uno e non si sa quale."""
    from . import elementi, elenchi_grandi, finestra_file
    u, ora, trovati = _u(), posto._zona(finestra) or zona, []
    x, y = e["x"] + ora[0] - zona[0], e["y"] + ora[1] - zona[1]
    for dove in (finestra, *(h for h, _c in elementi._riquadri(finestra))):
        for h in elenchi_grandi._figlie(dove):
            if _PULSANTI.match(elenchi_grandi._classe(h)) and u.IsWindowVisible(h) and u.IsWindowEnabled(h) and _piano(finestra_file._testo(h)) == _piano(e.get("vero", e["n"])):
                a, b, c, d = elenchi_grandi._posto(h)
                trovati.append((abs((a + c) // 2 - x) + abs((b + d) // 2 - y), h))
    trovati.sort()
    return trovati[0][1] if trovati and (len(trovati) == 1 or trovati[0][0] <= 60) else 0


def col_messaggio(pulsante_: int, solo_net: bool = False) -> bool:
    """Il clic dato come se lo da' Windows (BM_CLICK, senza aspettare). False = quello non e' un pulsante con una finestra sua."""
    from . import elenchi_grandi
    if not pulsante_ or not (_NET if solo_net else _PULSANTI).match(elenchi_grandi._classe(pulsante_)):
        return False
    return bool(_u().PostMessageW(pulsante_, 0x00F5, 0, 0))
