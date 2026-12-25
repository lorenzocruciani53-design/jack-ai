"""Un Linux con X11 usato davvero: mouse, tastiera, finestre, schermi e appunti (23/12/2026). Lo chiama app/linux.py.

Parla direttamente con lo schermo (python-xlib, tutto in Python): non serve installare xdotool, wmctrl o xclip.

- La tastiera: ogni carattere si batte col tasto che lo fa sulla tastiera dell'utente (italiana, americana, russa: la si legge ogni volta);
  quelli che non ci sono (un'emoji, una lettera di un'altra lingua) si mettono per un momento su un tasto che non usa nessuno.
- Gli appunti su X11 non li tiene lo schermo ma chi ha copiato: li tiene un filo di Jack finche' un altro programma non copia altro.
- Le finestre e quella davanti le dice il gestore delle finestre (GNOME, KDE, Cinnamon, Xfce...): parlano tutti allo stesso modo (EWMH).
"""
from __future__ import annotations

import contextlib
import os
import select
import threading
import time

from .mac import ErroreMac

NIENTE_SCHERMO = "Non riesco a parlare con lo schermo di questo computer. Posso lavorare su file, comandi e nel browser di Jack."
_X: dict = {}                 # la connessione allo schermo, i nomi gia' chiesti, quello che di una finestra non cambia
_CHIAVE = threading.RLock()   # una domanda alla volta
_OVUNQUE = 0xFFFFFFFF         # una finestra che sta su tutte le scrivanie


@contextlib.contextmanager
def _schermo():
    """La connessione allo schermo, una sola per tutto Jack. Se e' caduta (l'utente e' uscito e rientrato) la volta dopo si rifa'."""
    with _CHIAVE:
        if "d" not in _X:
            try:
                from Xlib import display
                d = display.Display()
            except Exception as exc:  # noqa: BLE001 - niente schermo, o non ci fa entrare
                raise ErroreMac(NIENTE_SCHERMO) from exc
            d.set_error_handler(lambda *_: None)  # una finestra chiusa proprio adesso non e' un problema
            _X.update(d=d, atomi={}, fisse={}, prestiti={})
        try:
            yield _X["d"]
        except Exception as exc:
            if isinstance(exc, OSError) or type(exc).__name__ == "ConnectionClosedError":
                _X.clear()
            raise


def _radice(d):
    return d.screen().root


def _atomo(d, nome: str) -> int:
    a = _X["atomi"].get(nome)
    if a is None:
        a = _X["atomi"][nome] = d.intern_atom(nome)
    return a


def _prop(d, w, nome: str):
    """Una proprieta' di una finestra (numeri, o byte se e' un testo), o None se non ce l'ha o la finestra non c'e' piu'."""
    from Xlib import error
    try:
        p = w.get_full_property(_atomo(d, nome), 0)
        return None if p is None else p.value
    except error.XError:
        return None


def _testo(v) -> str:
    grezzo = v if isinstance(v, bytes) else str(v or "").encode("utf-8", "replace")
    return " ".join(grezzo.split(b"\0")[0].decode("utf-8", "replace").split())


def _messaggio(d, w, tipo: str, *dati: int) -> None:
    """Chiede una cosa al gestore delle finestre (porta davanti, chiudi)."""
    from Xlib import X
    from Xlib.protocol import event
    e = event.ClientMessage(window=w, client_type=_atomo(d, tipo), data=(32, [*dati, 0, 0, 0, 0, 0][:5]))
    _radice(d).send_event(e, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
    d.flush()


# ------------------------------------------------------------------ schermi e finestre

def schermi() -> list[tuple[int, int, int, int]]:
    """Gli schermi, prima quello principale."""
    with _schermo() as d:
        radice = _radice(d)
        try:
            zone = [(m.x, m.y, m.width_in_pixels, m.height_in_pixels) for m in sorted(radice.xrandr_get_monitors().monitors, key=lambda m: not m.primary)]
        except Exception:  # noqa: BLE001 - uno schermo solo, o un X di una volta
            zone = []
        if not zone:
            g = radice.get_geometry()
            zone = [(0, 0, g.width, g.height)]
    return zone


_NON_FINESTRE = ("DESKTOP", "DOCK", "NOTIFICATION", "TOOLTIP", "SPLASH", "DND")  # la scrivania, le barre, gli avvisi


def _attiva(d) -> int:
    """Il numero della finestra dove vanno i tasti; 0 = nessuna."""
    v = _prop(d, _radice(d), "_NET_ACTIVE_WINDOW")
    if v is not None:
        return int(v[0]) if len(v) else 0
    try:  # un gestore di finestre che non lo dice: chi ha la tastiera
        w = d.get_input_focus().focus
        while hasattr(w, "id") and _prop(d, w, "WM_STATE") is None:
            w = w.query_tree().parent
        return int(getattr(w, "id", 0) or 0)
    except Exception:  # noqa: BLE001
        return 0


def _una(d, numero: int, qui: int) -> dict | None:
    from Xlib import error

    from . import linux_programmi
    w = d.create_resource_object("window", numero)
    fisse, pid = _X["fisse"].get(numero), int((_prop(d, w, "_NET_WM_PID") or [0])[0])
    if not fisse or not fisse["classe"] or fisse["pid"] != pid:   # un programma chiuso e riaperto subito prende lo stesso numero di finestra di prima
        classe = (_prop(d, w, "WM_CLASS") or b"")
        pezzi = [p.decode("utf-8", "replace") for p in (classe if isinstance(classe, bytes) else b"").split(b"\0") if p]
        tipi = {_atomo(d, f"_NET_WM_WINDOW_TYPE_{t}") for t in _NON_FINESTRE}
        fisse = {"salta": bool(tipi & set(_prop(d, w, "_NET_WM_WINDOW_TYPE") or ())), "classe": pezzi[-1] if pezzi else "",
                 "pid": pid}
        fisse["app"] = linux_programmi.nome_di(fisse["classe"], pezzi[0] if pezzi else "")
        _X["fisse"][numero] = fisse
    if fisse["salta"]:
        return None
    stati = set(_prop(d, w, "_NET_WM_STATE") or ())
    scrivania = int((_prop(d, w, "_NET_WM_DESKTOP") or [qui])[0])
    try:
        g, p = w.get_geometry(), _radice(d).translate_coords(w, 0, 0)
    except error.XError:  # si e' chiusa adesso
        return None
    x, y, larga, alta = p.x, p.y, g.width, g.height
    ombra = [int(v) for v in _prop(d, w, "_GTK_FRAME_EXTENTS") or ()]
    if len(ombra) == 4:  # le finestre di GNOME si disegnano da sole anche l'ombra: non e' finestra
        x, y, larga, alta = x + ombra[0], y + ombra[2], larga - ombra[0] - ombra[1], alta - ombra[2] - ombra[3]
    else:
        bordo = [int(v) for v in _prop(d, w, "_NET_FRAME_EXTENTS") or ()]
        if len(bordo) == 4:  # la cornice col titolo la mette il gestore delle finestre
            x, y, larga, alta = x - bordo[0], y - bordo[2], larga + bordo[0] + bordo[1], alta + bordo[2] + bordo[3]
    titolo = _testo(_prop(d, w, "_NET_WM_NAME") or _prop(d, w, "WM_NAME"))
    if larga < 40 or alta < 30 or not (titolo or fisse["app"]):
        return None
    return {"numero": numero, "app": fisse["app"] or titolo, "titolo": titolo, "pid": fisse["pid"], "classe": fisse["classe"], "x": x, "y": y,
            "w": larga, "h": alta, "ridotta": _atomo(d, "_NET_WM_STATE_HIDDEN") in stati or scrivania not in (qui, _OVUNQUE), "altrove": scrivania not in (qui, _OVUNQUE),
            "di": int((_prop(d, w, "WM_TRANSIENT_FOR") or [0])[0]), "blocca": _atomo(d, "_NET_WM_STATE_MODAL") in stati,
            "dentro": (p.x, p.y, g.width, g.height), "ombra": ombra if len(ombra) == 4 else [0, 0, 0, 0]}


def finestre(ridotte: bool = False) -> list[dict]:
    """Le finestre aperte, prima quella dove vanno i tasti e poi le altre dalla piu' davanti. «ridotte»: anche quelle ridotte a icona o su
    un'altra scrivania, in fondo. «di»: la finestra a cui appartiene (una domanda, «Trova»); 0 = sta da sola."""
    with _schermo() as d:
        radice = _radice(d)
        numeri = [int(n) for n in _prop(d, radice, "_NET_CLIENT_LIST_STACKING") or _prop(d, radice, "_NET_CLIENT_LIST") or ()]
        if not numeri and _prop(d, radice, "_NET_SUPPORTING_WM_CHECK") is None:  # nessun gestore di finestre
            numeri = [w.id for w in radice.query_tree().children if (a := w.get_attributes()).map_state == 2 and not a.override_redirect]
        _X["fisse"] = {n: v for n, v in _X["fisse"].items() if n in set(numeri)}
        qui, davanti = int((_prop(d, radice, "_NET_CURRENT_DESKTOP") or [0])[0]), _attiva(d)
        fuori = [f for n in reversed(numeri) if (f := _una(d, n, qui))]
        sopra = _casella(d, radice)
    ci_sono = {f["numero"] for f in fuori}
    for f in fuori:
        f["di"] = f["di"] if f["di"] in ci_sono - {f["numero"]} else 0
    davanti = _con_la_domanda(davanti, fuori)
    fuori.sort(key=lambda f: (f["ridotta"], f["numero"] != davanti))
    if sopra and sopra["numero"] not in ci_sono:   # finche' c'e', i tasti vanno a lei
        fuori.insert(0, sopra)
    return fuori if ridotte else [f for f in fuori if not f["ridotta"]]


def _casella(d, radice) -> dict | None:
    """La casella di dmenu, rofi e simili: si mette sopra a tutto da sola e non e' nell'elenco delle finestre, ma quello che si scrive arriva li' (26/12/2026)."""
    from Xlib import error

    from . import linux_programmi
    for w in reversed(radice.query_tree().children[-12:]):
        try:
            come = w.get_attributes()
            if come.map_state != 2 or not come.override_redirect:
                continue
            classe = _prop(d, w, "WM_CLASS") or b""
            pezzi = [p.decode("utf-8", "replace") for p in (classe if isinstance(classe, bytes) else b"").split(b"\0") if p]
            if not pezzi or not linux_programmi.fa_partire(" ".join(pezzi)):
                continue
            g = w.get_geometry()
        except error.XError:   # si e' chiusa adesso
            continue
        app = linux_programmi.nome_di(pezzi[-1], pezzi[0]) or pezzi[-1]
        return {"numero": int(w.id), "app": app, "titolo": _testo(_prop(d, w, "_NET_WM_NAME") or _prop(d, w, "WM_NAME")) or app, "pid": int((_prop(d, w, "_NET_WM_PID") or [0])[0]), "classe": pezzi[-1], "x": g.x, "y": g.y,
                "w": g.width, "h": g.height, "ridotta": False, "altrove": False, "di": 0, "blocca": False, "dentro": (g.x, g.y, g.width, g.height), "ombra": [0, 0, 0, 0]}
    return None


def _con_la_domanda(numero: int, tutte: list[dict]) -> int:
    """La domanda aperta sopra quella finestra («vuoi salvare?»): finche' non le si risponde la finestra sotto non sente niente. Se non c'e', e' lei."""
    for _ in range(5):
        sopra = next((f["numero"] for f in tutte if f["di"] == numero and f["blocca"] and not f["ridotta"]), 0)
        if not sopra:
            break
        numero = sopra
    return numero


def _alla_domanda(d) -> None:
    """I tasti vanno alla finestra attiva. Chiusa una domanda, certi gestori di finestre ridanno la tastiera a quella principale del programma anche se ne ha ancora un'altra aperta
    sopra che la blocca («Salva con nome», sotto a «Esiste gia'»): li' i tasti si perderebbero, e si danno a quella."""
    attiva = _attiva(d)
    if attiva and (sopra := _con_la_domanda(attiva, finestre())) != attiva:
        metti_davanti(sopra)


def sua_domanda(numero: int) -> int:
    return _con_la_domanda(int(numero), finestre())


def riquadri() -> list[tuple[int, int, int, int]]:
    """I menu e le tendine aperti adesso, dal piu' sopra: (x, y, larghezza, altezza). Non sono finestre: i programmi se li mettono sopra da soli."""
    from Xlib import error
    with _schermo() as d:
        tipi, fuori = {_atomo(d, f"_NET_WM_WINDOW_TYPE_{t}") for t in ("POPUP_MENU", "DROPDOWN_MENU", "COMBO", "MENU")}, []
        for w in reversed(_radice(d).query_tree().children[-25:]):
            try:
                come = w.get_attributes()
                if come.map_state != 2 or not come.override_redirect or not tipi & set(_prop(d, w, "_NET_WM_WINDOW_TYPE") or ()):
                    continue
                g = w.get_geometry()
            except error.XError:  # si e' chiuso adesso
                continue
            if g.width >= 30 and g.height >= 16:
                fuori.append((g.x, g.y, g.width, g.height))
    # Un riquadro piccolo tutto sopra a uno grande e' la spiegazione che compare sotto il mouse: copre una voce, ma non e' un menu.
    return [r for i, r in enumerate(fuori) if not any(_sopra(r, altro) for altro in fuori[i + 1:])]


def _sopra(piccolo: tuple, grande: tuple) -> bool:
    x, y, w, h = piccolo
    a, b, c, d = grande
    largo, alto = min(x + w, a + c) - max(x, a), min(y + h, b + d) - max(y, b)
    return h < 70 and w * h * 3 < c * d and largo > 0 and alto > 0 and largo * alto > 0.7 * w * h


def metti_davanti(numero: int) -> bool:
    """Porta davanti quella finestra (o la domanda che ha aperta sopra), anche se era ridotta a icona o su un'altra scrivania."""
    with _schermo() as d:
        tutte = finestre(ridotte=True)
        if not any(f["numero"] == int(numero) for f in tutte):
            return False
        numero = _con_la_domanda(int(numero), tutte)
        w = d.create_resource_object("window", numero)
        _messaggio(d, w, "_NET_ACTIVE_WINDOW", 2, 0, 0)  # 2: lo chiede l'utente (se no certi gestori la fanno solo lampeggiare)
    if _davanti_entro(numero, 1.2):
        return True
    with _schermo() as d:  # un gestore di finestre che non ascolta: la si alza e le si danno i tasti
        with contextlib.suppress(Exception):
            w = d.create_resource_object("window", numero)
            w.map()
            w.raise_window()
            w.set_input_focus(2, 0)
            d.sync()
    return _davanti_entro(numero, 0.4)


def _davanti_entro(numero: int, secondi: float) -> bool:
    fine = time.monotonic() + secondi
    while True:
        with _schermo() as d:
            if _attiva(d) == numero:
                return True
        if time.monotonic() > fine:
            return False
        time.sleep(0.03)


# ---- le finestre al loro posto (finestre_pc.py)

def area(numero: int, schermo: int = 0) -> tuple[int, int, int, int]:
    """La parte libera dello schermo dove sta la finestra, senza le barre: (x, y, larghezza, altezza)."""
    zone = schermi()
    f = next((w for w in finestre(ridotte=True) if w["numero"] == int(numero)), None)
    dentro = [z for z in zone if f and z[0] <= f["x"] + f["w"] / 2 < z[0] + z[2] and z[1] <= f["y"] + f["h"] / 2 < z[1] + z[3]]
    x, y, w, h = zone[schermo - 1] if 0 < schermo <= len(zone) else (dentro or zone)[0]
    with _schermo() as d:
        qui = int((_prop(d, _radice(d), "_NET_CURRENT_DESKTOP") or [0])[0])
        libera = [int(v) for v in _prop(d, _radice(d), "_NET_WORKAREA") or ()]
    libera = libera[qui * 4:qui * 4 + 4] or libera[:4]
    if len(libera) == 4 and libera[2] > 0:
        a, b, c, e = max(x, libera[0]), max(y, libera[1]), min(x + w, libera[0] + libera[2]), min(y + h, libera[1] + libera[3])
        if c - a > 200 and e - b > 200:
            return a, b, c - a, e - b
    return x, y, w, h


def disponi(numero: int, zona: tuple[int, int, int, int]) -> None:
    """Mette quello che si vede della finestra in quel rettangolo. L'ombra di GNOME sta fuori; la cornice del gestore di finestre sta dentro."""
    from Xlib import X
    with _schermo() as d:
        f = d.create_resource_object("window", int(numero))
        _messaggio(d, f, "_NET_WM_STATE", 0, _atomo(d, "_NET_WM_STATE_MAXIMIZED_VERT"), _atomo(d, "_NET_WM_STATE_MAXIMIZED_HORZ"), 2)
        _messaggio(d, f, "_NET_WM_STATE", 0, _atomo(d, "_NET_WM_STATE_FULLSCREEN"), 0, 2)
        time.sleep(0.15)
        for volta in (1, 2):
            x, y, w, h = zona
            ombra = [int(v) for v in _prop(d, f, "_GTK_FRAME_EXTENTS") or ()]
            bordo = [int(v) for v in _prop(d, f, "_NET_FRAME_EXTENTS") or ()]
            if len(ombra) == 4 and any(ombra):
                x, y, w, h = x - ombra[0], y - ombra[2], w + ombra[0] + ombra[1], h + ombra[2] + ombra[3]
            elif len(bordo) == 4:
                w, h = w - bordo[0] - bordo[1], h - bordo[2] - bordo[3]
            if volta == 1:  # 0x2F01: x, y, larghezza e altezza, contate dall'angolo della cornice, e lo chiede l'utente
                _messaggio(d, f, "_NET_MOVERESIZE_WINDOW", 0x2F01, x & 0xFFFFFFFF, y & 0xFFFFFFFF, max(1, w), max(1, h))
                time.sleep(0.2)
                ora = next((v for v in finestre() if v["numero"] == int(numero)), None)
                if ora and all(abs(a - b) <= 6 for a, b in zip((ora["x"], ora["y"], ora["w"], ora["h"]), zona)):
                    return
            else:  # un gestore di finestre che non lo capisce: glielo si chiede come fanno i programmi
                f.configure(x=x, y=y, width=max(1, w), height=max(1, h), stack_mode=X.Above)
                d.flush()
                time.sleep(0.15)


def stato_finestra(numero: int, che: str) -> bool:
    """«schermo_intero», «icona», «normale»."""
    with _schermo() as d:
        f = d.create_resource_object("window", int(numero))
        alta, larga, nascosta = (_atomo(d, "_NET_WM_STATE_" + n) for n in ("MAXIMIZED_VERT", "MAXIMIZED_HORZ", "HIDDEN"))
        if che == "icona":
            _messaggio(d, f, "WM_CHANGE_STATE", 3)
        else:
            _messaggio(d, f, "_NET_WM_STATE", int(che == "schermo_intero"), alta, larga, 2)
            _messaggio(d, f, "_NET_ACTIVE_WINDOW", 2, 0, 0)
        fine = time.monotonic() + 1.5
        while time.monotonic() < fine:
            stati = set(_prop(d, f, "_NET_WM_STATE") or ())
            if {"schermo_intero": {alta, larga} <= stati, "icona": nascosta in stati, "normale": not stati & {alta, larga, nascosta}}[che]:
                return True
            time.sleep(0.05)
    return False


def chiudi(numero: int) -> bool:
    """Come premere la X: il programma puo' ancora chiedere se salvare."""
    with _schermo() as d:
        _messaggio(d, d.create_resource_object("window", int(numero)), "_NET_CLOSE_WINDOW", 0, 2)
        return True


# ------------------------------------------------------------------ mouse

def posizione() -> tuple[int, int]:
    with _schermo() as d:
        p = _radice(d).query_pointer()
        return p.root_x, p.root_y


def mouse_premuto() -> bool:
    with _schermo() as d:
        return bool(_radice(d).query_pointer().mask & 0x700)


def fermo_da() -> float | None:
    """Da quanti secondi mouse e tastiera stanno fermi. None = questo schermo non lo dice."""
    try:
        with _schermo() as d:
            return _radice(d).screensaver_query_info().idle / 1000
    except Exception:  # noqa: BLE001
        return None


def muovi(x: int, y: int) -> None:
    from Xlib import X
    with _schermo() as d:
        d.xtest_fake_input(X.MotionNotify, x=int(x), y=int(y))
        d.sync()


def tasto_mouse(quale: int, giu: bool) -> None:
    """1 sinistro, 2 rotella, 3 destro; 4 e 5 la rotella che gira."""
    from Xlib import X
    with _schermo() as d:
        d.xtest_fake_input(X.ButtonPress if giu else X.ButtonRelease, int(quale))
        d.sync()


# ------------------------------------------------------------------ tastiera

# I nomi che arrivano da Jack (quelli di pyautogui) -> il tasto di X11.
NOMI = {
    "enter": 0xFF0D, "return": 0xFF0D, "esc": 0xFF1B, "escape": 0xFF1B, "tab": 0xFF09, "backspace": 0xFF08, "delete": 0xFFFF, "del": 0xFFFF,
    "insert": 0xFF63, "home": 0xFF50, "end": 0xFF57, "pageup": 0xFF55, "pgup": 0xFF55, "pagedown": 0xFF56, "pgdn": 0xFF56, "up": 0xFF52,
    "down": 0xFF54, "left": 0xFF51, "right": 0xFF53, "space": 0x20, "shift": 0xFFE1, "shiftleft": 0xFFE1, "shiftright": 0xFFE2, "ctrl": 0xFFE3,
    "control": 0xFFE3, "ctrlleft": 0xFFE3, "ctrlright": 0xFFE4, "alt": 0xFFE9, "altleft": 0xFFE9, "option": 0xFFE9, "altright": 0xFE03,
    "altgr": 0xFE03, "win": 0xFFEB, "winleft": 0xFFEB, "winright": 0xFFEC, "super": 0xFFEB, "apps": 0xFF67, "menu": 0xFF67, "capslock": 0xFFE5,
    "numlock": 0xFF7F, "scrolllock": 0xFF14, "pause": 0xFF13, "printscreen": 0xFF61, "prtsc": 0xFF61, "prtscr": 0xFF61,
    "volumemute": 0x1008FF12, "volumedown": 0x1008FF11, "volumeup": 0x1008FF13, "playpause": 0x1008FF14, "stop": 0x1008FF15,
    "prevtrack": 0x1008FF16, "nexttrack": 0x1008FF17, "browserback": 0x1008FF26, "browserforward": 0x1008FF27, "browserrefresh": 0x1008FF29,
    **{f"f{n}": 0xFFBD + n for n in range(1, 25)},
}
_MODIFICATORI = {"shift", "shiftleft", "shiftright", "ctrl", "control", "ctrlleft", "ctrlright", "alt", "altleft", "option", "altright", "altgr", "win",
                 "winleft", "winright", "super"}
_MAIUSC, _ALTGR = 0xFFE1, 0xFE03
_ANTICHI = {"€": 0x20AC, "\n": 0xFF0D, "\r": 0xFF0D, "\t": 0xFF09, "\b": 0xFF08}  # caratteri che in X11 hanno un nome tutto loro


def _simbolo(c: str) -> int:
    n = ord(c)
    return _ANTICHI.get(c) or (n if 0x20 <= n <= 0x7E or 0xA0 <= n <= 0xFF else 0x01000000 | n)


def _tastiera(d) -> tuple[dict, list[int], bool]:
    """Che cosa fa adesso ogni tasto: ({simbolo: (tasto, piano)}, i tasti che non usa nessuno, il blocco delle maiuscole e' acceso?).
    Piano: 0 da solo, 1 col maiuscolo, 2 con AltGr, 3 con tutti e due."""
    primo, ultimo = d.display.info.min_keycode, d.display.info.max_keycode
    righe = d.get_keyboard_mapping(primo, ultimo - primo + 1)
    segni = _radice(d).query_pointer().mask
    gruppo = (segni >> 13) & 3  # chi ha due lingue: quale sta usando
    posti = (2, 3, 6, 7) if gruppo == 1 else (0, 1, 4, 5) if gruppo == 0 else ()
    simboli: dict[int, tuple[int, int]] = {}
    liberi = []
    for codice, riga in enumerate(righe, primo):
        if not any(riga):
            liberi.append(codice)
        for piano, posto in enumerate(posti):
            if posto < len(riga) and riga[posto] and (riga[posto] not in simboli or simboli[riga[posto]][1] > piano):
                simboli[riga[posto]] = (codice, piano)
        if riga and (0xFE00 <= riga[0] <= 0xFFFF or riga[0] >= 0x10000000) and riga[0] not in simboli:  # invio, frecce, ctrl: uguali in ogni lingua
            simboli[riga[0]] = (codice, 0)
    for s, codice in list(_X["prestiti"].items()):  # la lingua della tastiera e' cambiata: i prestiti non ci sono piu'
        if righe[codice - primo][0] != s:
            del _X["prestiti"][s]
        else:
            simboli[s] = (codice, 0)
    return simboli, liberi, bool(segni & 2)


def _presta(d, servono: list[int], liberi: list[int]) -> None:
    """Mette questi caratteri su tasti che non usa nessuno (o su quelli prestati da piu' tempo)."""
    prestiti, larghi = _X["prestiti"], 4
    for s in servono:
        if liberi:
            codice = liberi.pop()
        else:
            vecchio = next(v for v in prestiti if v not in servono)
            codice = prestiti.pop(vecchio)
        d.change_keyboard_mapping(codice, [[s] * larghi])
        prestiti[s] = codice
    d.sync()
    time.sleep(0.15)  # i programmi devono accorgersi che la tastiera e' cambiata


def _colpo(d, codice: int, giu: bool) -> None:
    from Xlib import X
    d.xtest_fake_input(X.KeyPress if giu else X.KeyRelease, codice)


def _batti_uno(d, simboli: dict, s: int, bloc: bool, lettera: bool) -> None:
    codice, piano = simboli[s]
    maiusc, altgr = bool(piano & 1), bool(piano & 2)
    if bloc and lettera and s not in _X["prestiti"]:
        maiusc = not maiusc
    sopra = [simboli[t][0] for t, serve in ((_ALTGR, altgr), (_MAIUSC, maiusc)) if serve]
    for t in sopra:
        _colpo(d, t, True)
    _colpo(d, codice, True)
    _colpo(d, codice, False)
    for t in reversed(sopra):
        _colpo(d, t, False)


def batti(testo: str, intervallo: float = 0.0) -> None:
    """Batte il testo dove c'e' il cursore, qualunque carattere sia."""
    testo = testo.replace("\r\n", "\n")
    with _schermo() as d:
        _alla_domanda(d)
    while testo:
        with _schermo() as d:
            simboli, liberi, bloc = _tastiera(d)
            if _ALTGR not in simboli:
                simboli = {s: v for s, v in simboli.items() if v[1] < 2}
            posto, nuovi, quanti = len(liberi) + len(_X["prestiti"]), [], len(testo)
            usati = set()
            for i, c in enumerate(testo):
                s = _simbolo(c)
                usati.add(s) if s in _X["prestiti"] else None
                if s not in simboli and s not in nuovi:
                    if len(nuovi) + len(usati) >= posto:
                        quanti = i
                        break
                    nuovi.append(s)
            if not quanti:  # una tastiera senza un tasto libero: si incolla
                incolla(testo)
                return
            if nuovi:
                vecchi = [s for s in _X["prestiti"] if s in usati]
                for s in vecchi:  # quelli che servono adesso per ultimi: non si riprendono
                    _X["prestiti"][s] = _X["prestiti"].pop(s)
                _presta(d, nuovi, liberi)
                simboli.update({s: (codice, 0) for s, codice in _X["prestiti"].items()})
            for c in testo[:quanti]:
                _batti_uno(d, simboli, _simbolo(c), bloc, c.lower() != c.upper())
                d.flush()
                time.sleep(min(max(intervallo, 0.002), 0.01))
            d.sync()
        testo = testo[quanti:]
        if testo:
            time.sleep(0.2)  # prima di riprendersi i tasti prestati, che i programmi abbiano letto quelli di adesso


class _Nomi(frozenset):
    """I nomi dei tasti che Jack puo' premere: quelli di sopra e ogni carattere."""

    def __contains__(self, nome) -> bool:
        return isinstance(nome, str) and (len(nome) == 1 or super().__contains__(nome))


NOMI_TASTI = _Nomi(NOMI)


def premi(tasti: list[str]) -> list[str]:
    """Preme insieme questi tasti e li rilascia, nell'ordine giusto."""
    sconosciuti = [t for t in tasti if t not in NOMI_TASTI]
    if sconosciuti:
        raise ErroreMac(f"Tasto sconosciuto: {', '.join(sconosciuti)}.")
    with _schermo() as d:
        _alla_domanda(d)
        simboli, liberi, _bloc = _tastiera(d)
        voluti = [NOMI.get(t) or _simbolo(t.lower()) for t in tasti]
        mancano = [s for s in voluti if s not in simboli]
        if mancano:
            _presta(d, list(dict.fromkeys(mancano)), liberi)
            simboli.update({s: (codice, 0) for s, codice in _X["prestiti"].items()})
        sopra = [simboli[s][0] for t, s in zip(tasti, voluti) if t in _MODIFICATORI]
        normali = [simboli[s] for t, s in zip(tasti, voluti) if t not in _MODIFICATORI]
        if any(piano & 1 for _c, piano in normali) and simboli[_MAIUSC][0] not in sopra:  # «+» su certe tastiere sta sopra «=»
            sopra.append(simboli[_MAIUSC][0])
        for codice in sopra:
            _colpo(d, codice, True)
        for codice, _piano in normali:
            _colpo(d, codice, True)
            d.sync()
            time.sleep(0.012)
            _colpo(d, codice, False)
        if not normali:
            d.sync()
            time.sleep(0.03)
        for codice in reversed(sopra):
            _colpo(d, codice, False)
        d.sync()
    return tasti


# ------------------------------------------------------------------ appunti

class _Appunti(threading.Thread):
    """Tiene il testo copiato e lo da' a chi lo incolla, finche' un altro programma non copia altro."""

    def __init__(self):
        super().__init__(name="jack-appunti", daemon=True)
        self.testo, self.mio, self.dato = "", False, threading.Event()  # dato: qualcuno l'ha appena incollato
        self._pronto, self._sveglia = threading.Event(), os.pipe()
        self.start()

    def tieni(self, testo: str) -> None:
        self.testo = testo
        self._pronto.clear()
        os.write(self._sveglia[1], b"x")
        if not self._pronto.wait(2) or not self.mio:
            raise ErroreMac("Non riesco a usare gli appunti di questo computer.")

    def run(self) -> None:
        from Xlib import X, display, error
        from Xlib.protocol import event
        d = display.Display()
        d.set_error_handler(lambda *_: None)
        w = d.screen().root.create_window(0, 0, 1, 1, 0, X.CopyFromParent)
        a = {n: d.intern_atom(n) for n in ("CLIPBOARD", "TARGETS", "UTF8_STRING", "STRING", "TEXT", "text/plain;charset=utf-8", "text/plain", "ATOM")}
        testi = [a[n] for n in ("UTF8_STRING", "text/plain;charset=utf-8", "text/plain", "TEXT", "STRING")]
        while True:
            try:
                if not d.pending_events():
                    pronti = select.select([d.fileno(), self._sveglia[0]], [], [], 5)[0]
                    if self._sveglia[0] in pronti:
                        os.read(self._sveglia[0], 64)
                        w.set_selection_owner(a["CLIPBOARD"], X.CurrentTime)
                        d.sync()
                        self.mio = getattr(d.get_selection_owner(a["CLIPBOARD"]), "id", 0) == w.id
                        self._pronto.set()
                        continue
                    if not d.pending_events():
                        continue
                e = d.next_event()
                if e.type == X.SelectionClear:
                    self.mio = False
                if e.type != X.SelectionRequest:
                    continue
                dove = e.property or e.target
                if e.target == a["TARGETS"]:
                    e.requestor.change_property(dove, a["ATOM"], 32, [a["TARGETS"], *testi])
                elif e.target in testi:
                    dati = self.testo.encode("latin-1", "replace") if e.target == a["STRING"] else self.testo.encode("utf-8")
                    for i in range(0, max(1, len(dati)), 200_000):  # a pezzi: in una volta sola X11 ne prende pochi
                        e.requestor.change_property(dove, a["UTF8_STRING"] if e.target == a["TEXT"] else e.target, 8, dati[i:i + 200_000],
                                                    X.PropModeAppend if i else X.PropModeReplace)
                else:
                    dove = 0
                e.requestor.send_event(event.SelectionNotify(time=e.time, requestor=e.requestor, selection=e.selection, target=e.target, property=dove))
                d.sync()
                if e.target in testi:
                    self.dato.set()
            except error.XError:
                continue
            except Exception:  # noqa: BLE001 - lo schermo non c'e' piu': la prossima volta se ne fa un altro
                self.mio = False
                self._pronto.set()
                return


_TIENE: dict = {}


def _appunti() -> _Appunti:
    if not _TIENE.get("chi") or not _TIENE["chi"].is_alive():
        _TIENE["chi"] = _Appunti()
    return _TIENE["chi"]


def leggi_appunti() -> str | None:
    """Il testo copiato adesso; None = non c'e' testo (un'immagine, o niente)."""
    chi = _TIENE.get("chi")
    if chi and chi.is_alive() and chi.mio:
        return chi.testo
    from Xlib import X, display
    try:
        d = display.Display()
    except Exception:  # noqa: BLE001
        return None
    try:
        w = d.screen().root.create_window(0, 0, 1, 1, 0, X.CopyFromParent, event_mask=X.PropertyChangeMask)
        appunti, testo, qui = (d.intern_atom(n) for n in ("CLIPBOARD", "UTF8_STRING", "JACK_APPUNTI"))
        w.convert_selection(appunti, testo, qui, X.CurrentTime)
        fine, a_pezzi, dati = time.monotonic() + 1.0, False, b""
        while time.monotonic() < fine:
            if not d.pending_events():
                select.select([d.fileno()], [], [], 0.05)
                if not d.pending_events():
                    continue
            e = d.next_event()
            if e.type == X.SelectionNotify:
                if not e.property:
                    return None
                p = w.get_full_property(qui, 0)
                if p is None:
                    return None
                a_pezzi = p.property_type == d.intern_atom("INCR")
                w.delete_property(qui)
                d.flush()
                if not a_pezzi:
                    return bytes(p.value).decode("utf-8", "replace")
                fine = time.monotonic() + 3.0
            elif a_pezzi and e.type == X.PropertyNotify and e.atom == qui and e.state == X.PropertyNewValue:
                p = w.get_full_property(qui, 0)
                w.delete_property(qui)
                d.flush()
                if p is None or not len(p.value):
                    return dati.decode("utf-8", "replace")
                dati += bytes(p.value)
        return None
    except Exception:  # noqa: BLE001
        return None
    finally:
        with contextlib.suppress(Exception):
            d.close()


def scrivi_appunti(testo: str) -> None:
    _appunti().tieni(testo)


def incolla(testo: str) -> None:
    """Incolla il testo e poi rimette negli appunti quello che c'era (se era testo)."""
    from . import linux_programmi
    prima, chi = leggi_appunti(), _appunti()
    chi.tieni(testo)
    chi.dato.clear()
    davanti = (finestre() or [{}])[0]
    premi(["ctrl", "shift", "v"] if linux_programmi.terminale(davanti.get("classe") or "") else ["ctrl", "v"])
    chi.dato.wait(1.2)  # il programma li chiede quando e' pronto: non glieli si cambia sotto i piedi
    time.sleep(0.12)
    if prima:
        chi.tieni(prima)
