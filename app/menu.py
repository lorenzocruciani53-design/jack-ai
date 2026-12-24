"""I comandi nei menu di un programma, letti tutti insieme senza aprirli (23/12/2026).

Un programma mai visto si capisce dai suoi menu. Sul Mac stanno in cima allo schermo, fuori dalla finestra, e Jack non li vedeva
proprio. Qui si leggono le voci di ogni menu, anche chiuso, con la scorciatoia e se sono spente, e se ne sceglie una per nome:
«File > Esporta come PDF…». Dove il programma non li fa leggere (None) si apre il menu col mouse, una voce alla volta (pc_schermo).

Windows: i menu classici (GetMenu), che hanno quasi tutti i programmi di una volta, e quelli dei programmi .NET, che si chiedono
come fanno i lettori di schermo. Mac: tutti i programmi.
"""
from __future__ import annotations

import os
import re
import time

from . import elenchi_grandi, pc_pagina
from .strato import mac

MASSIMO = 12          # quante voci si raccontano dopo una ricerca
_FRA = re.compile(r"\s*(?:>|›|→|»)\s*")
_GRIGIO, _SPUNTATO, _PER_POSTO = 0x3, 0x8, 0x400


class Errore(Exception):
    pass


def strada(nome) -> list[str]:
    """«File > Salva con nome» → ["File", "Salva con nome"]; [] se non e' la strada di un menu."""
    pezzi = [p.strip(" «»\"") for p in _FRA.split(" ".join(str(nome or "").split()))]
    return pezzi if 2 <= len(pezzi) <= 5 and all(pezzi) else []


# ------------------------------------------------------------------ Windows

def _u():
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.GetForegroundWindow.restype = wintypes.HWND
    u.GetMenu.argtypes, u.GetMenu.restype = [wintypes.HWND], ctypes.c_void_p
    u.GetMenuItemCount.argtypes = [ctypes.c_void_p]
    u.GetSubMenu.argtypes, u.GetSubMenu.restype = [ctypes.c_void_p, ctypes.c_int], ctypes.c_void_p
    u.GetMenuItemID.argtypes, u.GetMenuItemID.restype = [ctypes.c_void_p, ctypes.c_int], wintypes.UINT
    u.GetMenuState.argtypes, u.GetMenuState.restype = [ctypes.c_void_p, wintypes.UINT, wintypes.UINT], wintypes.UINT
    u.GetMenuStringW.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int, wintypes.UINT]
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    return u


def _voci_windows() -> list[dict]:
    import ctypes
    u = _u()
    finestra = u.GetForegroundWindow()
    voci, testo = [], ctypes.create_unicode_buffer(200)

    def scendi(menu, via: list[str], profondo: int) -> None:
        for i in range(min(max(0, u.GetMenuItemCount(menu)), 80)):
            u.GetMenuStringW(menu, i, testo, 200, _PER_POSTO)
            nome, _, tasti = testo.value.replace("&&", "\0").replace("&", "").replace("\0", "&").partition("\t")
            if not nome.strip() or len(voci) > 600:
                continue
            segni, sotto = u.GetMenuState(menu, i, _PER_POSTO), u.GetSubMenu(menu, i)
            qui = [*via, " ".join(nome.split())]
            if sotto and profondo < 4:
                # il programma prepara il menu quando si apre (che cosa e' spento, i file recenti): glielo si chiede come se si aprisse
                u.SendMessageTimeoutW(finestra, 0x0117, sotto, i, 2, 200, None)
                scendi(sotto, qui, profondo + 1)
            elif not sotto:
                voci.append({"via": qui, "tasti": tasti.strip(), "s": "spento" if segni & _GRIGIO else "spuntata" if segni & _SPUNTATO else "",
                             "chi": (finestra, u.GetMenuItemID(menu, i))})
    menu = u.GetMenu(finestra) if finestra else None
    if menu:
        scendi(menu, [], 0)
    return voci


def _voci_net(finestra: int = 0) -> list[dict]:
    """I menu dei programmi .NET (tanti gestionali): non sono quelli classici, ma le voci ci sono tutte anche a menu chiuso (24/12/2026: «esporta» non si trovava)."""
    from . import elementi
    U, auto, u = elementi._uia()
    finestra = int(finestra or u.GetForegroundWindow() or 0)
    che_e, voci, fine = (lambda t: auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, t)), [], time.time() + 1.5
    cache = auto.CreateCacheRequest()
    for p in (U.UIA_NamePropertyId, U.UIA_IsEnabledPropertyId, U.UIA_AcceleratorKeyPropertyId):
        cache.AddProperty(p)

    def figli_di(chi) -> list:
        quelli = chi.FindAllBuildCache(U.TreeScope_Children, che_e(U.UIA_MenuItemControlTypeId), cache) if time.time() < fine else None
        return [quelli.GetElement(i) for i in range(min(quelli.Length, 80))] if quelli else []

    def scendi(chi, via: list[str]) -> bool:
        """True = sotto c'era qualcosa."""
        figli = figli_di(chi)
        for f in figli:
            nome = " ".join(str(f.CachedName or "").replace("&", "").split())
            if not nome or len(voci) > 600 or len(via) > 3:
                continue
            if not scendi(f, [*via, nome]) and via:  # il primo piano senza niente sotto e' un menu che non si lascia leggere chiuso
                voci.append({"via": [*via, nome], "tasti": str(f.CachedAcceleratorKey or ""), "s": "" if f.CachedIsEnabled else "spento", "net": finestra})
        return bool(figli)
    for barra in elenchi_grandi.tutti(U, auto, finestra, che_e(U.UIA_MenuBarControlTypeId))[:5]:
        scendi(barra, [])
    return voci


def _premi_net(voce: dict) -> None:
    """La si sceglie dal suo posto nel menu, senza aprirlo. In un filo a parte: se apre una finestra, il programma risponde solo quando si chiude."""
    import threading
    esito: dict = {}

    def fai() -> None:
        try:
            from . import elementi
            U, auto, _u = elementi._uia()
            chi = None
            for qui in elenchi_grandi.tutti(U, auto, voce["net"], auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_MenuBarControlTypeId))[:5]:
                for pezzo in voce["via"]:
                    figli = qui.FindAll(U.TreeScope_Children, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_MenuItemControlTypeId))
                    qui = next((f for i in range(figli.Length) for f in [figli.GetElement(i)] if " ".join(str(f.CurrentName or "").replace("&", "").split()) == pezzo), None)
                    if qui is None:
                        break
                chi = chi or qui
            if chi is None:
                raise Errore("quella voce non c'e' piu'")
            chi.GetCurrentPattern(U.UIA_InvokePatternId).QueryInterface(U.IUIAutomationInvokePattern).Invoke()
            esito["fatto"] = True
        except Exception as exc:  # noqa: BLE001
            esito["errore"] = exc
    filo = threading.Thread(target=fai, daemon=True, name="jack-menu")
    filo.start()
    filo.join(1.5)
    if esito.get("errore"):
        raise Errore(f"«{' > '.join(voce['via'])}» non si lascia scegliere cosi': apri il menu «{voce['via'][0]}» con pc_clicca_elemento e clicca la voce.")


def _premi_windows(voce: dict) -> None:
    if voce.get("net"):
        return _premi_net(voce)
    finestra, numero = voce["chi"]
    if not _u().PostMessageW(finestra, 0x0111, numero, 0):  # WM_COMMAND: lo stesso messaggio del clic sulla voce
        raise Errore("Windows non lascia usare i menu di questa finestra: di solito è di un programma aperto come amministratore.")


# ------------------------------------------------------------------ per tutti

def voci() -> list[dict]:
    """Le voci di tutti i menu del programma davanti: {"via", "tasti", "s"}. [] = non si lasciano leggere cosi'."""
    try:
        if mac.altrove():
            return mac.voci_menu()
        return (_voci_windows() or _voci_net()) if os.name == "nt" else []
    except Exception:  # noqa: BLE001 - un programma che non risponde: si usa il mouse
        return []


def cerca(parola: str, moderni: bool = True) -> list[dict]:
    """«moderni» = la finestra ha un menu in vista: se no si guardano solo quelli classici, che non costano niente."""
    cercato = pc_pagina.piano(parola)
    if len(cercato) < 3:
        return []
    if not moderni and not mac.altrove() and os.name == "nt":
        try:
            tutte = _voci_windows()
        except Exception:  # noqa: BLE001
            tutte = []
    else:
        tutte = voci()
    return [v for v in tutte if cercato in pc_pagina.piano(" ".join(v["via"]))][:MASSIMO]


def scritte(trovate: list[dict]) -> str:
    return ("\nNei menu del programma, anche chiusi (si scelgono con pc_clicca_elemento, solo «nome» con tutta la strada):\n" + "\n".join(
        "- " + " > ".join(v["via"]) + (f"   [{v['tasti']}]" if v["tasti"] else "") + (f" ({v['s']})" if v["s"] else "") for v in trovate)) if trovate else ""


def trova(via: list[str]) -> dict | None:
    """La voce a cui porta quella strada; None se questo programma non fa leggere i menu, o se il primo pezzo non e' un suo menu."""
    tutte = voci()
    rimaste = [{"n": v["via"][0], "v": v} for v in tutte]
    if not pc_pagina.con_nome(rimaste, via[0], anche_dentro=False):
        return None
    for i, pezzo in enumerate(via):
        livello = [{"n": r["v"]["via"][i], "v": r["v"]} for r in rimaste if len(r["v"]["via"]) > i]
        rimaste = pc_pagina.con_nome(livello, pezzo)
        if not rimaste:
            raise Errore(f"Nel menu «{' > '.join(via[:i])}» non c'e' «{pezzo[:60]}». Ci sono: "
                         + ", ".join(f"«{n}»" for n in dict.fromkeys(x["n"] for x in livello))[:600] + ".")
    giuste = [r["v"] for r in rimaste if len(r["v"]["via"]) == len(via)]
    if len(giuste) != 1:
        raise Errore(f"«{' > '.join(via)}» e' un menu con piu' voci: di' quale. Ci sono: "
                     + ", ".join(f"«{' > '.join(r['v']['via'])}»" for r in rimaste)[:600] + ".")
    if giuste[0]["s"] == "spento":
        raise Errore(f"«{' > '.join(giuste[0]['via'])}» adesso e' spento (grigio): di solito prima bisogna selezionare qualcosa o aprire un documento.")
    return giuste[0]


def premi(voce: dict) -> bool:
    """La sceglie senza mouse. False = su questo computer quella voce va scelta coi suoi tasti, o aprendo il menu."""
    if mac.altrove():
        return mac.premi_menu(voce) is not False
    _premi_windows(voce)
    return True
