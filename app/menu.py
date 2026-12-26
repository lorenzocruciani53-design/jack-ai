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

from . import chi_paga, elenchi_grandi, occupati, pc_pagina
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


TEMPO_MENU = 3.0   # secondi


def _voci_net(finestra: int = 0) -> list[dict]:
    """I menu dei programmi .NET (tanti gestionali): non sono quelli classici, ma le voci ci sono tutte anche a menu chiuso (24/12/2026: «esporta» non si trovava).
    Con un tempo massimo: a «Servizi» che si stava ancora riempiendo questa domanda da sola teneva fermo Jack anche 77 secondi (26/12/2026). TimeoutError = non l'ha detto in tempo."""
    from . import elementi
    finestra = int(finestra or elementi._uia()[2].GetForegroundWindow() or 0)
    if occupati.occupato(finestra):   # ha una domanda aperta: a questo modo non risponderebbe per un minuto
        return []
    if (vecchia := elementi._APPESE.get(finestra)) is not None and not vecchia.is_set():
        raise TimeoutError
    esito, fatto = elementi._da_parte(lambda: _leggi_net(finestra))
    if not fatto.wait(TEMPO_MENU):
        elementi._APPESE[finestra] = fatto   # finche' non risponde non le si chiede altro: la finestra intanto si legge guardandola
        raise TimeoutError
    trovate, errore = esito[0]
    if errore:
        raise errore
    return trovate


def _leggi_net(finestra: int) -> list[dict]:
    from . import elementi
    U, auto, _uu = elementi._uia()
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


def _premi_windows(voce: dict) -> None:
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


# I menu che ha ogni programma, e le voci che ci sono in tutti: non dicono niente di nuovo.
_DI_TUTTI = re.compile(r"(?i)^(?:file|archivio|datei|fichier|archivo|arquivo|ficheiro|modifica|edit|bearbeiten|[eé]dit(?:er|ion|ar)|edici[oó]n|visualizza|vista|view|ansicht|affichage|ver|exibir|formato|format|"
                       r"finestra|window|windows|fenster|fen[eê]tre|ventana|janela|aiuto|help|hilfe|aide|ayuda|ajuda|guida|\?|apple|servizi|services|vai|go)$")
_DI_OGNUNO = re.compile(r"(?i)^(?:nuov[oa](?: finestra| documento| file)?|new(?: window| file)?|neu|nouveau|nuevo|novo|apri|open|[oö]ffnen|ouvrir|abrir|chiudi(?: tutto| finestra)?|close(?: all| window)?|schlie[sß]+en|fermer|cerrar|fechar|"
                        r"salva(?: con nome| tutto)?|save(?: as| all)?|speichern(?: unter)?|enregistrer(?: sous)?|guardar(?: como)?|salvar(?: como)?|stampa|print|drucken|imprimer|imprimir|imposta(?:zione)? pagina|page setup|anteprima(?: di stampa)?|"
                        r"esci|exit|quit|beenden|quitter|salir|sair|annulla|undo|ripristina|ripeti|redo|taglia|cut|copia|copy|incolla|paste|elimina|delete|cancella|seleziona tutto|select all|trova(?: successivo| precedente)?|find(?: next| previous)?|"
                        r"sostituisci|replace|vai a|go to|carattere|font|a capo automatico|word wrap|zoom.*|ingrandisci|riduci|barra d.*|status bar|toolbar|schermo intero|full screen|preferenze|impostazioni|opzioni|preferences|settings|options|"
                        r"informazioni\b.*|about\b.*|guida.*|help.*|manuale|contatti|aggiornamenti|check for updates)[. …]*$")
_RECENTI = re.compile(r"(?i)recent|\brecien|zuletzt|k[uü]rzlich")   # i nomi degli ultimi file aperti non c'entrano, e sono suoi
_DETTI: dict[tuple, float] = {}   # (chat, finestra) -> quando si sono raccontati i suoi menu


def riassunto(tutte: list[dict]) -> str:
    """Che cosa sa fare questo programma: le voci dei suoi menu, una riga per menu. "" = sono quelle di tutti, o sono troppe (li' si usa «cerca»)."""
    if tutte and tutte[0]["via"][0] == "Apple":   # sul Mac il secondo menu e' quello col nome del programma
        suo = next((v["via"][0] for v in tutte if v["via"][0] != "Apple"), "")
        tutte = [v for v in tutte if v["via"][0] not in ("Apple", suo)]
    tutte = [v for v in tutte if not any(_RECENTI.search(p) for p in v["via"])]
    sue = [v for v in tutte if not _DI_TUTTI.match(v["via"][0])]
    altre = [v for v in tutte if _DI_TUTTI.match(v["via"][0]) and not _DI_OGNUNO.match(v["via"][-1])]
    if len(sue) > 45:
        return ""
    righe, quanto = [], 0
    for quali in (sue, altre if len(altre) <= 15 else []):
        gruppi: dict[str, list[str]] = {}
        for v in quali:
            gruppi.setdefault(" > ".join(v["via"][:-1]), []).append(v["via"][-1][:60] + (" (adesso spento)" if v["s"] == "spento" else ""))
        for dove, nomi in gruppi.items():
            riga = f"- {dove[:80]}: {', '.join(nomi)}"
            if quanto + len(riga) > 1200:
                break
            righe.append(riga)
            quanto += len(riga)
    return "\n".join(righe)


def in_vista(dati: dict, chat: str) -> str:
    """La prima volta che in un lavoro si guarda un programma: che cosa c'e' nei suoi menu, anche chiusi (25/12/2026: chi aveva la bici 7 stava in «Noleggi > Noleggi di oggi», e Jack ha risposto
    che non lo trovava; due lavori su 24 persi cosi'). Una volta per finestra: poi se lo ricorda."""
    chi = (chat, dati.get("hwnd") or dati.get("finestra") or "")
    if chi in _DETTI or not chi[1] or dati.get("di_file") or dati.get("a_vista") or chi_paga.e_un_browser(dati.get("app")):
        return ""
    if len(_DETTI) > 300:
        _DETTI.clear()
    _DETTI[chi] = time.time()
    try:
        if mac.altrove():
            tutte = mac.voci_menu(160, 0.7)
            tutte = tutte if len(tutte) < 160 else []
        elif os.name == "nt":
            tutte = _voci_windows() or (_voci_net() if any(e["t"] == "MenuItem" for e in dati["elementi"]) else [])
        else:
            tutte = []
    except Exception as e:  # noqa: BLE001 - un programma che non risponde: i menu si aprono col mouse
        if isinstance(e, TimeoutError):   # sta ancora caricando: la prossima volta glielo si richiede
            _DETTI.pop(chi, None)
        return ""
    voci = riassunto(tutte)
    primo = next((" > ".join(v["via"]) for v in tutte if " > ".join(v["via"][:-1]) == voci[2:].partition(":")[0]), "")
    return f"\n{I_SUOI_MENU} (si scelgono con pc_clicca_elemento, solo «nome» con tutta la strada, per esempio «{primo}»):\n{voci}" if voci else ""


I_SUOI_MENU = "Nei menu di questo programma, anche se adesso sono chiusi, ci sono"


def da_capo(chat: str) -> None:
    """Una richiesta nuova: i menu si raccontano un'altra volta."""
    for chi in [k for k in _DETTI if k[0] == chat]:
        _DETTI.pop(chi, None)


def trova(via: list[str]) -> dict | None:
    """La voce a cui porta quella strada; None se questo programma non fa leggere i menu, o se il primo pezzo non e' un suo menu."""
    tutte = voci()
    rimaste = [{"n": v["via"][0], "v": v} for v in tutte]
    if not pc_pagina.con_nome(rimaste, via[0], anche_dentro=False):
        return None
    for i, pezzo in enumerate(via):
        livello = [{"n": r["v"]["via"][i], "v": r["v"], "t": "voce di menu"} for r in rimaste if len(r["v"]["via"]) > i]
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
    """La sceglie senza mouse. False = su questo computer quella voce va scelta coi suoi tasti, o aprendo il menu.
    I menu .NET si aprono sempre col mouse: scelti da dentro, se la voce apre una finestra («Salva con nome») il programma resta fermo a meta' finche' non
    si chiude, e ogni lettura aspettava un minuto (misurato il 24/12/2026: 64 secondi contro 0,2)."""
    if mac.altrove():
        return mac.premi_menu(voce) is not False
    if voce.get("net"):
        return False
    _premi_windows(voce)
    return True
