"""Gli elenchi lunghi: migliaia di righe, e Jack guarda solo quelle che si vedono (24/12/2026).

Per leggere una finestra Jack chiede a Windows tutto quello che c'e' dentro. Con un elenco lungo la domanda diventa enorme, perche' Windows risponde su ogni
riga, anche su quelle che non si vedono: la finestra «Servizi» (280 righe) ci metteva 68 secondi, l'elenco di un gestionale con 5.000 righe trenta, una griglia
con altrettante righe piu' di un minuto. Intanto il programma e' occupato a rispondere e Jack sembra morto. Qui:
- trova(): ci sono elenchi lunghi in questa finestra? Si chiede ai controlli quante righe hanno, un messaggio a testa;
- righe(): le righe che si vedono, con le loro caselle, chieste al controllo una per una (pochi millesimi di secondo a riga);
- cerca(): le righe che contengono delle parole, anche quelle che non si vedono;
- porta(): fa scorrere l'elenco fino a una riga, senza mouse;
- tutti(): la stessa domanda di prima a tutto il resto della finestra, girando intorno agli elenchi lunghi.

Vale per gli elenchi di Windows (SysListView32, ListBox, alberi), per le griglie dei programmi .NET e per le tabelle dei programmi Qt (griglie.py). Gli altri (WPF, le app dello
Store, Esplora file) danno gia' soltanto le righe in vista."""
from __future__ import annotations

import ctypes
import os
import re
import time

from . import griglie

SOGLIA = 80          # righe: sotto si legge come sempre
TEMPO_CERCA = 6.0    # secondi per scorrere un elenco cercando delle parole
_LISTA = re.compile(r"(?i)syslistview32|^t(?:nt)?listview|listview20wndclass")
_CASELLE = re.compile(r"(?i)(?:^|[.])listbox(?:$|[.])|^t(?:nt)?listbox|rt6listbox")
_ALBERO = re.compile(r"(?i)systreeview32|^t(?:nt)?treeview|treeview20wndclass")
_GRIGLIA = re.compile(r"(?i)^windowsforms10\.window\.")
_INTESTAZIONE = re.compile(r"(?i)sysheader32|^theader")
_OGGETTO = 0xFFFFFFFC   # il contenuto di una finestra, come lo da' l'interfaccia per chi non vede


def _u():
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_ssize_t)]
    return u


def _manda(finestra: int, messaggio: int, w: int = 0, l: int = 0, attesa: int = 700) -> int | None:
    """Un messaggio a un controllo di un altro programma. None = non risponde."""
    esito = ctypes.c_ssize_t()
    return int(esito.value) if _u().SendMessageTimeoutW(finestra, messaggio, w, l, 2, attesa, ctypes.byref(esito)) else None


def _classe(finestra: int) -> str:
    b = ctypes.create_unicode_buffer(160)
    ctypes.windll.user32.GetClassNameW(ctypes.c_void_p(finestra), b, 160)
    return b.value


def _posto(finestra: int) -> tuple:
    from ctypes import wintypes
    r = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(ctypes.c_void_p(finestra), ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def _figlie(finestra: int) -> list[int]:
    from ctypes import wintypes
    fuori: list[int] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def ogni(h, _l):
        fuori.append(int(h))
        return len(fuori) < 1500
    ctypes.windll.user32.EnumChildWindows(ctypes.c_void_p(finestra), ogni, 0)
    return fuori


def _interfaccia():
    import comtypes.client
    try:
        return comtypes.client.GetModule("oleacc.dll").IAccessible
    except OSError:                       # il primo uso su un filo che non ha ancora aperto COM
        comtypes.CoInitialize()
        return comtypes.client.GetModule("oleacc.dll").IAccessible


def _antico(finestra: int):
    """Il controllo visto dall'interfaccia di una volta (MSAA): e' quella che questi elenchi conoscono meglio."""
    chi = _interfaccia()
    p = ctypes.POINTER(chi)()
    if ctypes.WinDLL("oleacc").AccessibleObjectFromWindow(ctypes.c_void_p(finestra), _OGGETTO, ctypes.byref(chi._iid_), ctypes.byref(p)):
        return None
    return p


def _metro(h: int, a) -> tuple:
    """Un programma vecchio su uno schermo ingrandito (125%, 150%) conta i punti a modo suo: dice (328, 200) di una riga che sta in (410, 250). Due funzioni: dai
    suoi punti a quelli veri, e ritorno. Si confronta la stessa finestra come la vede lui e come la vede Windows."""
    from ctypes import wintypes
    u, r, p = ctypes.windll.user32, wintypes.RECT(), wintypes.POINT(0, 0)
    uguale = lambda x, y: (x, y)  # noqa: E731
    try:
        x, y, largo, alto = a.accLocation(0)
        u.GetClientRect(ctypes.c_void_p(h), ctypes.byref(r))
        u.ClientToScreen(ctypes.c_void_p(h), ctypes.byref(p))
        w = _posto(h)
        # quella di dentro o quella col bordo: la giusta e' quella ingrandita allo stesso modo nei due versi
        kx, ky, x0, y0 = min(((q[2] / largo, q[3] / alto, q[0], q[1]) for q in ((p.x, p.y, r.right, r.bottom), (w[0], w[1], w[2] - w[0], w[3] - w[1]))),
                             key=lambda q: abs(q[0] - q[1]))
    except Exception:  # noqa: BLE001 - non lo dice: si prendono i suoi numeri come sono
        return uguale, uguale
    if not 0.2 < kx < 6 or abs(kx - ky) > 0.06 or abs(kx - 1) < 0.01 and abs(x - x0) < 4 and abs(y - y0) < 4:
        return uguale, uguale
    k = (kx + ky) / 2
    return (lambda X, Y: (round(x0 + (X - x) * k), round(y0 + (Y - y) * k))), (lambda X, Y: (round(x + (X - x0) / k), round(y + (Y - y0) / k)))


def _zona(chi, quale: int, vero) -> tuple:
    """Il posto vero di una cosa, sinistra alto destra basso."""
    x, y, w, h = chi.accLocation(quale)
    return (*vero(x, y), *vero(x + w, y + h))


def _pulito(testo) -> str:
    t = " ".join(str(testo or "").split())
    return "" if t == "(null)" else t


def _quante(h: int, classe: str) -> tuple[str, int]:
    """(di che tipo e', quante righe ha). ("", 0) = non e' un elenco di questi."""
    if _LISTA.search(classe):
        n = _manda(h, 0x1004) or 0                                                      # LVM_GETITEMCOUNT
        stile = ctypes.windll.user32.GetWindowLongW(ctypes.c_void_p(h), -16) & 3
        return ("lista", n) if n > SOGLIA and stile in (1, 3) else ("", 0)              # a righe: con le icone sparse non si sa quali si vedono
    if _CASELLE.search(classe):
        return ("caselle", n) if (n := _manda(h, 0x018B) or 0) > SOGLIA else ("", 0)    # LB_GETCOUNT
    if _ALBERO.search(classe):
        return ("albero", n) if (n := _manda(h, 0x1105) or 0) > SOGLIA * 4 else ("", 0)  # TVM_GETCOUNT
    if _GRIGLIA.search(classe):
        a = _antico(h)
        n = int(a.accChildCount or 0) if a else 0
        return ("griglia", n - _non_righe(a, n)) if n > SOGLIA else ("", 0)
    return "", 0


def _non_righe(a, n: int) -> int:
    """In una griglia .NET si contano anche la fila delle intestazioni, le barre di scorrimento e la riga vuota in fondo, quella per aggiungerne una: a «quanti clienti ho?» si
    risponde con le righe vere."""
    try:
        prima, di_troppo = _figlio(a, 1), 0
        di_troppo += bool(prima and not re.search(r"\d", prima.accName(0) or ""))
        for i in range(n, n - 3, -1):
            f = _figlio(a, i)
            if f and int(f.accRole(0) or 0) == 28 and set(str(f.accValue(0) or "")) - set("(nul);") == set() and str(f.accValue(0) or ""):   # «(null);(null)»: ancora da scrivere
                return di_troppo + 1
            if not f or int(f.accRole(0) or 0) == 28:   # una riga vera
                break
            di_troppo += 1
        return di_troppo
    except Exception:  # noqa: BLE001 - non lo dice: il numero resta quello del programma
        return 0


def trova(finestra: int) -> list[dict]:
    """Gli elenchi lunghi di questa finestra: [{"h", "tipo", "quante", "z"}]. Quasi sempre nessuno, e per saperlo bastano pochi millesimi di secondo."""
    if os.name != "nt" or not finestra:
        return []
    u, fuori = ctypes.windll.user32, []
    for h in [int(finestra), *_figlie(int(finestra))]:
        classe = _classe(h)
        if not any(x.search(classe) for x in (_LISTA, _CASELLE, _ALBERO, _GRIGLIA)) or not u.IsWindowVisible(ctypes.c_void_p(h)):
            continue
        z = _posto(h)
        if z[2] - z[0] < 60 or z[3] - z[1] < 40:
            continue
        try:
            tipo, quante = _quante(h, classe)
        except Exception:  # noqa: BLE001 - non risponde: si legge come sempre
            continue
        if tipo:
            fuori.append({"h": h, "tipo": tipo, "quante": quante, "z": z})
    return fuori + griglie.trova(int(finestra))


# ------------------------------------------------------------------ le righe che si vedono

def _colonne(e: dict) -> list[dict]:
    """[{"n", "z"}] nell'ordine del programma (non in quello dello schermo: le colonne si possono spostare)."""
    if e["tipo"] == "lista":
        testa = next((h for h in _figlie(e["h"]) if _INTESTAZIONE.search(_classe(h))), 0)
        a = _antico(testa) if testa and ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(testa)) else None
        if not a:
            return []
        vero = _metro(testa, a)[0]
        return [{"n": _pulito(a.accName(i)), "z": _zona(a, i, vero)} for i in range(1, min(int(a.accChildCount or 0), 60) + 1)]
    if e["tipo"] == "griglia":
        a = _antico(e["h"])
        prima = _figlio(a, 1)
        if not prima or re.search(r"\d", prima.accName(0) or ""):   # «Riga 0»: le intestazioni sono nascoste
            return []
        vero, caselle = _metro(e["h"], a)[0], [_figlio(prima, i) for i in range(1, min(int(prima.accChildCount or 0), 80) + 1)]
        return [{"n": _pulito(c.accName(0)) if c else "", "z": _zona(c, 0, vero) if c else (0, 0, 0, 0)} for c in caselle]
    return []


def _figlio(a, i: int):
    f = a.accChild(i) if a else None
    return f.QueryInterface(_interfaccia()) if f else None


def spezza(descrizione: str, nomi: list[str]) -> list[str] | None:
    """«Cliente: Rossetti Srl; Data: 03/12/2026; Stato: Pagata» -> le caselle, una per colonna, "" dove il programma non dice niente (una casella vuota la salta).
    None = non e' fatta cosi'."""
    testo, dove, trovate = str(descrizione or ""), 0, []
    for k, nome in enumerate(nomi):
        if not nome:
            continue
        i = testo.find(f"{nome}: ", dove)
        while i > 0 and testo[i - 2:i] not in ("; ", ", ", ". ", "  "):   # «Data: » dentro «Ultima Data: » non e' lei
            i = testo.find(f"{nome}: ", i + 1)
        if i < 0 or i == 0 and trovate:
            continue
        trovate.append((k, i, i + len(nome) + 2))
        dove = i + len(nome) + 2
    if testo and not trovate:
        return None
    out = [""] * len(nomi)
    for n, (k, _i, da) in enumerate(trovate):
        fine = trovate[n + 1][1] - 2 if n + 1 < len(trovate) else len(testo)
        out[k] = _pulito(testo[da:max(da, fine)])
    return out


def _testo_lista(a, i: int, colonne: list[dict]) -> tuple[str, list[str] | None]:
    """(il nome della riga, le altre caselle)."""
    return _pulito(a.accName(i + 1)), spezza(a.accDescription(i + 1) or "", [c["n"] for c in colonne[1:]])


def _stato(segni: int) -> str:
    return "scelta" if segni & 0x2 else ""


def _in_fila(caselle: list[str]) -> str:
    """Una riga come la vede Jack: le caselle in fila, senza quelle vuote in fondo."""
    riga = [c or "–" for c in caselle]
    while len(riga) > 1 and riga[-1] == "–":
        riga.pop()
    return " | ".join(riga)


def _voce(e: dict, i: int, z: tuple, caselle: list[str], segni: int, tipo: str) -> dict:
    return {"n": next((c for c in caselle if c), ""), "t": tipo, "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": "", "c": bool(segni & 0x4), "s": _stato(segni),
            "id": e["h"] * 10**9 + i, "quale": i, "lungo": e["h"], "tipo_lungo": e["tipo"], **({"riga": _in_fila(caselle)} if len(caselle) > 1 else {})}


def _con_le_caselle(voce: dict, caselle: list[str], colonne: list[dict], z: tuple, dentro: tuple) -> list[dict]:
    """Le caselle di una riga, da cliccare una per una (scrivere proprio nell'importo). Solo quelle che si vedono."""
    out = []
    for testo, c in zip(caselle, colonne):
        x0, x1 = max(c["z"][0], dentro[0]), min(c["z"][2], dentro[2])
        if testo and x1 - x0 >= 8:
            out.append({"n": testo, "t": "Text", "x": (x0 + x1) // 2, "y": voce["y"], "z": (x0, z[1], x1, z[3]), "p": False, "v": "", "c": False, "s": "", "cella": voce["id"], "lungo": voce["lungo"],
                        "quale": voce["quale"], "tipo_lungo": voce["tipo_lungo"], "sua": voce.get("riga") or voce["n"]})
    return out


def righe(e: dict, massimo: int = 70) -> list[dict]:
    """Quello che si vede di un elenco lungo, gia' messo a righe (gli stessi campi di elementi._interroga). Vuoto = quel controllo non le sa dire una per una."""
    fuori = {"lista": _righe_lista, "griglia": _righe_griglia, "caselle": _righe_caselle, "albero": _righe_albero, "tabella": griglie.righe}[e["tipo"]](e, massimo)
    vere = [v for v in fuori if "cella" not in v]
    if vere:
        primo, ultimo = vere[0]["quale"], vere[-1]["quale"]
        vere[0]["di"] = (primo + 1, ultimo + 1, e["quante"]) if e["tipo"] != "albero" else (0, 0, e["quante"])
    return fuori


def _righe_lista(e: dict, massimo: int) -> list[dict]:
    a, z = _antico(e["h"]), e["z"]
    primo, pagina = _manda(e["h"], 0x1027) or 0, _manda(e["h"], 0x1028) or 0          # LVM_GETTOPINDEX, LVM_GETCOUNTPERPAGE
    colonne, out, vero = _colonne(e), [], _metro(e["h"], a)[0]
    nomi = " | ".join(c["n"] for c in colonne)
    for i in range(primo, min(primo + min(pagina, massimo) + 1, e["quante"])):
        q = _zona(a, i + 1, vero)
        if q[3] - q[1] < 4 or (q[1] + q[3]) // 2 > z[3] or q[1] < z[1]:
            continue
        nome, altre = _testo_lista(a, i, colonne)
        caselle = [nome, *altre] if altre is not None else [nome, _pulito(a.accDescription(i + 1))]
        voce = _voce(e, i, (max(q[0], z[0]), q[1], min(q[2], z[2]), q[3]), caselle, int(a.accState(i + 1) or 0), "ListItem")
        if altre is not None and len(colonne) > 1:
            voce["colonne"] = nomi
        out += [voce, *(_con_le_caselle(voce, caselle, colonne, voce["z"], z) if altre is not None else [])]
    return out


def _righe_caselle(e: dict, massimo: int) -> list[dict]:
    a, z, out = _antico(e["h"]), e["z"], []
    primo, vero = _manda(e["h"], 0x018E) or 0, _metro(e["h"], a)[0]                    # LB_GETTOPINDEX
    for i in range(primo, min(primo + massimo, e["quante"])):
        q = _zona(a, i + 1, vero)
        if q[3] - q[1] < 4 or (q[1] + q[3]) // 2 > z[3]:
            break
        out.append(_voce(e, i, (q[0], q[1], min(q[2], z[2]), q[3]), [_pulito(a.accName(i + 1))], int(a.accState(i + 1) or 0), "ListItem"))
    return out


def _righe_albero(e: dict, massimo: int) -> list[dict]:
    a, z, out = _antico(e["h"]), e["z"], []
    vero, nodo, n = _metro(e["h"], a)[0], _manda(e["h"], 0x110A, 5), 0                 # TVM_GETNEXTITEM: il primo che si vede, poi quelli dopo
    while nodo and n < massimo:
        # TVM_MAPHTREEITEMTOACCID; i programmi col vecchio aspetto di Windows non lo conoscono: li' il numero e' il nodo stesso, se ci sta (programmi a 32 bit)
        quale = _manda(e["h"], 0x112B, nodo) or (nodo if 0 < nodo < 2**31 else nodo - 2**32 if nodo < 2**32 else 0)
        if not quale:
            break
        q = _zona(a, quale, vero)
        if (q[1] + q[3]) // 2 > z[3]:
            break
        segni, nome = int(a.accState(quale) or 0), _pulito(a.accName(quale))
        if nome and q[3] - q[1] >= 4:
            v = _voce(e, n, (max(q[0], z[0]), q[1], min(q[2], z[2]), q[3]), [nome], segni, "TreeItem")
            v["s"] = ", ".join(s for s in ("scelta" if segni & 0x2 else "", "aperta" if segni & 0x200 else "chiusa" if segni & 0x400 else "") if s)
            out.append(v)
        nodo, n = _manda(e["h"], 0x110A, 6, nodo), n + 1
    return out


def _righe_griglia(e: dict, massimo: int) -> list[dict]:
    a, z = _antico(e["h"]), e["z"]
    colonne, out, viste, (vero, suo) = _colonne(e), [], set(), _metro(e["h"], a)
    nomi = " | ".join(c["n"] or "–" for c in colonne)
    y, alta, fine = max((c["z"][3] for c in colonne), default=z[1]) + 4, 0, time.time() + 3.0
    while y < z[3] - 4 and len(viste) < massimo and time.time() < fine:
        colpita = a.accHitTest(*suo(z[0] + 12, y))
        riga = _la_riga(colpita)
        if riga is None:
            y += alta or 18
            if len(viste) and alta:
                break           # sotto l'ultima riga non c'e' piu' niente
            continue
        nome = riga.accName(0) or ""
        q = _zona(riga, 0, vero)
        alta = max(q[3] - q[1], 8)
        y = max(q[3], y) + 3
        if nome in viste or q[3] - q[1] < 4:
            continue
        viste.add(nome)
        quale = int(re.search(r"\d+", nome)[0]) if re.search(r"\d", nome) else len(viste) - 1
        caselle = spezza_griglia(riga.accValue(0), len(colonne))
        voce = _voce(e, quale, (max(q[0], z[0]), q[1], min(q[2], z[2]), min(q[3], z[3])), caselle, int(riga.accState(0) or 0), "DataItem")
        if len(caselle) == len(colonne) > 1:
            voce["colonne"] = nomi
            out += [voce, *_con_le_caselle(voce, caselle, colonne, voce["z"], z)]
        else:
            out.append(voce)
    return out


def _la_riga(colpita):
    """Dalla casella che sta in un punto alla sua riga («Riga 17»). None = li' non c'e' una riga."""
    try:
        chi = colpita.QueryInterface(_interfaccia())
        padre = chi.accParent
        padre = padre.QueryInterface(_interfaccia()) if padre else None
        for x in (padre, chi):   # la casella dentro la riga; o proprio la riga
            if x and ";" in (x.accValue(0) or "") and re.search(r"\d", x.accName(0) or ""):
                return x
    except Exception:  # noqa: BLE001 - un punto vuoto
        pass
    return None


def spezza_griglia(valore, quante: int) -> list[str]:
    """«2026/081;Trasporti Lazzari;01/12/2026;810,50;Da pagare»: una casella per colonna. Se un testo ha dentro un punto e virgola i conti non tornano: resta intera."""
    pezzi = str(valore or "").split(";")
    return [_pulito(p) for p in pezzi] if len(pezzi) == quante or not quante else [_pulito(valore)]


class Cambiato(Exception):
    """La riga letta non e' piu' dov'era, e cercandola intorno non si e' ritrovata."""


def _ritrova(voce: dict, a) -> int:
    """Dove sta adesso quella riga. Mentre Jack pensa ne puo' arrivare una nuova in cima (una fattura, un'email) e al suo posto c'e' un'altra: si sceglieva quella (24/12/2026)."""
    era, quale, quante = voce.get("sua") or voce.get("riga") or voce["n"], voce["quale"], int(a.accChildCount or 0)
    colonne = _colonne({"h": voce["lungo"], "tipo": voce["tipo_lungo"]})

    def testo(i: int) -> str:
        if voce["tipo_lungo"] != "lista":
            return _pulito(a.accName(i + 1))
        nome, altre = _testo_lista(a, i, colonne)
        return _in_fila([nome, *altre] if altre is not None else [nome, _pulito(a.accDescription(i + 1))])
    if 0 <= quale < quante and testo(quale) == era:
        return quale
    fine, prima = time.time() + 2.0, era.split(" | ")[0]
    for passo in range(1, quante):
        for i in (quale + passo, quale - passo):    # le righe nuove di solito arrivano in cima: la sua e' poco piu' giu'
            if 0 <= i < quante and (_pulito(a.accName(i + 1)) or "–") == prima and testo(i) == era:
                return i
        if time.time() > fine:
            break
    raise Cambiato(era)


def scegli(voce: dict) -> bool:
    """Sceglie una riga di quelle lette, come fa un lettore di schermo: senza mouse. Cambiato = quella riga non c'e' piu'."""
    try:
        h = voce["lungo"]
        if voce.get("tipo_lungo") == "tabella":
            return griglie.scegli(voce)
        a = _antico(h)
        if _GRIGLIA.search(_classe(h)):
            riga, era = _la_riga(a.accHitTest(*_metro(h, a)[1](voce["x"], voce["y"]))), voce.get("sua") or voce.get("riga") or voce["n"]
            if riga is None or _in_fila([_pulito(p) for p in str(riga.accValue(0) or "").split(";")]) not in (era, _in_fila([era])):
                giuste = [r for t, _i, r in _nella_griglia({"h": h}, era.split(" | ")[0], 60) if t == era]
                if len(giuste) != 1:
                    raise Cambiato(era)
                from . import elementi
                U = elementi._uia()[0]
                legata = giuste[0].GetCurrentPattern(U.UIA_LegacyIAccessiblePatternId).QueryInterface(U.IUIAutomationLegacyIAccessiblePattern)
                legata.Select(3)
                return bool(int(legata.CurrentState or 0) & 0x2)
            riga.accSelect(3, 0)
            return bool(int(riga.accState(0) or 0) & 0x2)
        if _ALBERO.search(_classe(h)):
            return False
        quale = _ritrova(voce, a)
        a.accSelect(3, quale + 1)
        return bool(int(a.accState(quale + 1) or 0) & 0x2)
    except Cambiato:
        raise
    except Exception:  # noqa: BLE001 - non lo permette: si clicca
        return False


# ------------------------------------------------------------------ quelle che non si vedono

def cerca(e: dict, cercato: str, quante: int = 8, secondi: float = TEMPO_CERCA) -> tuple[list[tuple[str, int]], bool]:
    """([(la riga, quale)], True se l'elenco e' stato guardato tutto)."""
    from .tabelle import parole_in
    out: list = []
    if e["tipo"] == "tabella":
        return griglie.cerca(e, cercato, quante, secondi)
    if e["tipo"] == "griglia":
        return [(t, i) for t, i, _r in _nella_griglia(e, cercato, quante)], True
    if e["tipo"] == "albero":
        return [], False
    a, colonne, fine = _antico(e["h"]), _colonne(e), time.time() + secondi
    # Prima solo la prima colonna, che costa la meta' (il numero, il nome: quasi sempre si cerca quello); poi le righe intere.
    for intere in (False, True) if e["tipo"] == "lista" else (False,):
        for i in range(e["quante"]):
            if not i % 20 and time.time() > fine:
                return out, False
            if parole_in(cercato, _pulito(a.accName(i + 1)) + (" " + (a.accDescription(i + 1) or "") if intere else "")):
                nome, altre = _testo_lista(a, i, colonne) if e["tipo"] == "lista" else (_pulito(a.accName(i + 1)), [])
                caselle = [nome, *(altre or [])]
                while len(caselle) > 1 and not caselle[-1]:
                    caselle.pop()
                out.append((" | ".join(c or "–" for c in caselle), i))
                if len(out) >= quante:
                    return out, False
        if out:
            break
    return out, True


def _nella_griglia(e: dict, cercato: str, quante: int) -> list[tuple]:
    """Le righe di una griglia .NET con quelle parole: le cerca il programma stesso (cinquemila righe in un secondo e mezzo), non Jack una per una."""
    from . import elementi
    from .tabelle import _parola_rara, parole_in
    U, auto, _x = elementi._uia()
    parola = _parola_rara(cercato)
    if not parola:
        return []
    trovate = auto.ElementFromHandle(e["h"]).FindAll(U.TreeScope_Children, auto.CreatePropertyConditionEx(U.UIA_LegacyIAccessibleValuePropertyId, parola, 3))
    out = []
    for i in range(min(trovate.Length, 300)):
        r = trovate.GetElement(i)
        valore = r.GetCurrentPropertyValue(U.UIA_LegacyIAccessibleValuePropertyId) or ""
        if parole_in(cercato, valore.replace(";", " ")):
            caselle = [_pulito(p) or "–" for p in valore.split(";")]
            while len(caselle) > 1 and caselle[-1] == "–":
                caselle.pop()
            out.append((" | ".join(caselle), i, r))
            if len(out) >= quante:
                break
    return out


def porta(e: dict, nome: str) -> bool:
    """Fa scorrere l'elenco fino alla riga che si chiama cosi'. True = adesso si vede (e la finestra va riletta)."""
    from .tabelle import si_chiama
    voluto = nome.split(" | ")[0] if " | " in nome else nome
    if e["tipo"] == "tabella":
        return griglie.porta(e, nome)
    if e["tipo"] == "griglia":
        giuste = [r for t, _i, r in _nella_griglia(e, voluto, 4) if si_chiama({"riga": t}, nome)]
        if len(giuste) != 1:
            return False
        from . import elementi
        U = elementi._uia()[0]
        giuste[0].GetCurrentPattern(U.UIA_LegacyIAccessiblePatternId).QueryInterface(U.IUIAutomationLegacyIAccessiblePattern).Select(3)
        time.sleep(0.1)
        return True
    trovate, _tutto = cerca(e, voluto, 4)
    giuste = [i for t, i in trovate if si_chiama({"riga": t}, nome)]
    if len(giuste) != 1:
        return False
    if e["tipo"] == "lista":
        return bool(_manda(e["h"], 0x1013, giuste[0], 0))                               # LVM_ENSUREVISIBLE
    return _manda(e["h"], 0x0197, max(giuste[0] - 2, 0)) not in (None, -1)              # LB_SETTOPINDEX


# ------------------------------------------------------------------ tutto il resto della finestra

_VISTI: dict[int, tuple[float, frozenset]] = {}   # finestra -> quando la si e' letta l'ultima volta, e gli elenchi lunghi che aveva in quel momento


def comparsi(finestra: int, da: float) -> bool:
    """Chi la sta leggendo da quel momento e' partito quando l'elenco era ancora vuoto, e adesso e' lungo: ci sta entrando riga per riga."""
    quando, prima = _VISTI.get(finestra) or (0.0, frozenset())
    if quando < da or griglie.di_qt(finestra):   # un programma Qt non risponde a due domande insieme: chiederglielo adesso terrebbe fermo anche chi aspetta
        return False
    return bool({e["h"] for e in trova(finestra)} - prima)


def tutti(U, auto, finestra: int, condizione, cache=None, grandi: list[dict] | None = None, segnaposto: bool = False) -> list:
    """Come FindAll su tutta la finestra, ma senza entrare negli elenchi lunghi. Con «segnaposto» al posto di ognuno torna il suo dizionario."""
    if grandi is None:
        quando, grandi = time.time(), trova(finestra)
        if len(_VISTI) > 200:
            _VISTI.clear()
        _VISTI[finestra] = quando, frozenset(e["h"] for e in grandi)
    radice = auto.ElementFromHandle(finestra)

    def da(chi, quanto) -> list:
        t = chi.FindAllBuildCache(quanto, condizione, cache) if cache else chi.FindAll(quanto, condizione)
        return [t.GetElement(i) for i in range(t.Length)]
    if not grandi:
        return da(radice, U.TreeScope_Descendants)
    # Le tabelle Qt non hanno una maniglia loro: si riconoscono dal numero che hanno per Windows, e la strada e' gia' stata fatta per trovarle.
    per_maniglia, per_numero = {e["h"]: e for e in grandi if "chi" not in e}, {e["chi"]: e for e in grandi if "chi" in e}
    strada = {passo for e in per_numero.values() for passo in e["strada"]}
    if finestra in per_maniglia:
        return [per_maniglia[finestra]] if segnaposto else []
    chi_e = lambda x: tuple(x.GetRuntimeId() or ())  # noqa: E731
    capo = chi_e(radice)
    for h in per_maniglia:   # la strada che porta a ogni elenco: solo li' si scende un piano alla volta
        x = auto.ElementFromHandle(h)
        for _ in range(40):
            x = auto.RawViewWalker.GetParentElement(x)
            if not x or chi_e(x) == capo:
                break
            strada.add(chi_e(x))
    piano = auto.CreateCacheRequest()
    piano.AddProperty(U.UIA_NativeWindowHandlePropertyId)
    out: list = []

    def scendi(chi, profondo: int) -> None:
        figli = chi.FindAllBuildCache(U.TreeScope_Children, auto.RawViewCondition, piano)
        for i in range(figli.Length):
            f = figli.GetElement(i)
            h = int(f.CachedNativeWindowHandle or 0)
            sua = per_maniglia.get(h) or per_numero and per_numero.get(chi_e(f))
            if sua:
                if segnaposto:
                    out.append(sua)
            elif chi_e(f) in strada and profondo < 40:
                out.extend(da(f, U.TreeScope_Element))
                scendi(f, profondo + 1)
            else:
                out.extend(da(f, U.TreeScope_Element | U.TreeScope_Descendants))
    scendi(radice, 0)
    return out
