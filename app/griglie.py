"""Le tabelle enormi dei programmi fatti con Qt (25/12/2026).

Per Windows un programma Qt (gestionali, archivi, programmi tecnici) e' una finestra sola, senza controlli dentro: la tabella la racconta il programma, una casella alla volta, anche
quelle che non si vedono. Con 20.000 righe la domanda «che cosa c'e' qui dentro?» non finiva mai: dopo sei secondi Jack leggeva la finestra nell'immagine («Cittå» per «Città»), e di tutte
le altre righe non sapeva niente. Qui si fa come chi la guarda:
- trova(): si scende nella finestra un piano alla volta e davanti a una tabella ci si ferma, chiedendole solo quante righe ha;
- righe(): la prima riga in vista e quelle sotto, casella per casella (mezzo millesimo di secondo l'una);
- cerca(): le parole anche nelle righe che non si vedono. Il programma non sa cercare, si guarda casella per casella: prima la colonna piu' probabile, a colpo sicuro se e' in ordine;
- porta(): gira la rotella fino a quella riga, senza muovere il mouse;
- scegli(): sceglie la riga come fa un lettore di schermo;
- sfoglia(): gli elenchi a una colonna (QListView) non dicono ne' quante righe hanno ne' quelle che non si vedono: si leggono quelle in vista, come sempre, e per cercare si fanno scorrere.

Da' le stesse cose di elenchi_grandi.py, che la usa per il tipo «tabella»."""
from __future__ import annotations

import ctypes
import os
import re
import threading
import time

SOGLIA = 25           # righe: fin qui, se si vedono tutte, si legge come sempre
TEMPO_RIGHE = 1.5     # secondi per le caselle fuori di lato: quelle in vista si leggono comunque
FILI = 2              # in quanti si cerca insieme: due ci mettono quasi la meta' di uno, tre non guadagnano niente
_QT = re.compile(r"(?i)^qt\d*+q(?:window|widget)")
_TABELLE = ("Table", "DataGrid", "Tree")
# Qui dentro una tabella non c'e' mai, e certe cose (un testo, una pagina) hanno migliaia di pezzi.
_CHIUSE = (*_TABELLE, "List", "ListItem", "DataItem", "TreeItem", "Header", "HeaderItem", "MenuBar", "Menu", "MenuItem", "Button", "SplitButton", "Edit", "Document", "Text", "CheckBox",
           "RadioButton", "ComboBox", "ScrollBar", "TitleBar", "StatusBar", "Image", "Hyperlink", "Slider", "Spinner", "ProgressBar", "ToolTip", "Thumb", "Separator")
NASCOSTA = " (nascosta, forse da un filtro)"   # la riga c'e', ma chi guarda la tabella non la vede nemmeno scorrendo
_RICORDATE: dict[tuple, dict[str, int]] = {}   # (finestra, tabella) -> le righe trovate cercando: per andarci non si cerca un'altra volta


def di_qt(finestra) -> bool:
    from .elenchi_grandi import _classe
    return os.name == "nt" and bool(finestra) and bool(_QT.search(_classe(int(finestra))))


def a_meta(dati: dict) -> bool:
    """Un elenco Qt a una colonna: delle righe che non si vedono non dice nemmeno che ci sono, e «non c'e'» non si puo' dire senza averlo sfogliato."""
    return di_qt(dati.get("hwnd")) and sum(e["t"] == "ListItem" for e in dati["elementi"]) >= 8


def _chi(x) -> tuple:
    return tuple(x.GetRuntimeId() or ())


def _come(U, x, nome: str):
    """Un modo di usare quella cosa (la griglia, la scelta). None = non ce l'ha."""
    p = x.GetCurrentPattern(getattr(U, f"UIA_{nome}PatternId")) if x else None
    return p.QueryInterface(getattr(U, f"IUIAutomation{nome}Pattern")) if p else None


def trova(finestra: int, secondi: float = 1.5) -> list[dict]:
    """Le tabelle lunghe di questa finestra, gli stessi campi di elenchi_grandi.trova piu' quelli per usarle (valgono solo nel filo che le ha trovate). Nelle finestre che non sono Qt
    non si chiede niente a nessuno."""
    if not di_qt(finestra):
        return []
    from . import elementi
    fuori: list[dict] = []
    try:
        U, auto, _u = elementi._uia()
        for f, strada in _cammina(U, auto, int(finestra), _TABELLE, secondi):
            if e := _tabella(U, auto, f, int(finestra), strada):
                fuori.append(e)
    except Exception as exc:  # noqa: BLE001 - non risponde: si legge come sempre
        print(f"[griglie] {type(exc).__name__}: {exc}")
    return fuori


def _cammina(U, auto, finestra: int, nomi: tuple, secondi: float):
    """Le cose di quei tipi, un piano della finestra alla volta e senza entrarci dentro, con la strada per arrivarci."""
    voluti, chiuse = ({getattr(U, f"UIA_{n}ControlTypeId") for n in quali} for quali in (nomi, _CHIUSE))
    cache = auto.CreateCacheRequest()
    for p in (U.UIA_ControlTypePropertyId, U.UIA_BoundingRectanglePropertyId):
        cache.AddProperty(p)
    piano, fine = [(auto.ElementFromHandle(finestra), ())], time.time() + secondi
    while piano and time.time() < fine:
        chi, strada = piano.pop(0)
        figli = chi.FindAllBuildCache(U.TreeScope_Children, auto.RawViewCondition, cache)
        for i in range(min(figli.Length, 500)):
            f = figli.GetElement(i)
            if f.CachedControlType in voluti:
                yield f, strada
            elif f.CachedControlType not in chiuse and len(strada) < 40:
                piano.append((f, (*strada, _chi(f))))


def _in_vista_di(f, finestra: int) -> tuple | None:
    """Il pezzo di quella cosa che sta dentro la finestra. None = troppo poco."""
    from .elenchi_grandi import _posto
    r, w = f.CachedBoundingRectangle, _posto(finestra)
    z = (max(r.left, w[0]), max(r.top, w[1]), min(r.right, w[2]), min(r.bottom, w[3]))
    return z if z[2] - z[0] >= 60 and z[3] - z[1] >= 40 else None


def _tabella(U, auto, f, finestra: int, strada: tuple) -> dict | None:
    g = _come(U, f, "Grid")
    righe_, colonne = (int(g.CurrentRowCount or 0), int(g.CurrentColumnCount or 0)) if g else (0, 0)
    if not colonne or not righe_ or not (z := _in_vista_di(f, finestra)):
        return None
    if righe_ <= SOGLIA and righe_ * colonne <= 1500:
        cima, fondo = (_zona({"griglia": g}, i, 0) for i in (0, righe_ - 1))
        if not (cima and cima[1] < z[1] or fondo and fondo[3] > z[3] + 2):
            return None
    return {"h": finestra, "tipo": "tabella", "quante": righe_, "z": z, "chi": _chi(f), "strada": strada, "colonne": colonne, "albero": f.CachedControlType == U.UIA_TreeControlTypeId,
            "U": U, "auto": auto, "tab": f, "griglia": g}


# ------------------------------------------------------------------ una casella

def _cella(e: dict, i: int, c: int):
    """None = li' non c'e' (la copre una piu' larga, o la riga e' appena stata tolta)."""
    try:
        return e["griglia"].GetItem(i, c) or None
    except Exception:  # noqa: BLE001
        return None


def _scritto(e: dict, i: int, c: int) -> str:
    from .elenchi_grandi import _pulito
    x = _cella(e, i, c)
    return _pulito(x.CurrentName) if x else ""


def _posto_di(r) -> tuple | None:
    return (r.left, r.top, r.right, r.bottom) if r.bottom - r.top >= 3 and r.right - r.left >= 2 else None


def _zona(e: dict, i: int, c: int) -> tuple | None:
    """Dove sta, anche se adesso non si vede (piu' su o piu' giu' dello schermo). None = e' nascosta: molti programmi filtrano cosi'."""
    x = _cella(e, i, c)
    return _posto_di(x.CurrentBoundingRectangle) if x else None


def _intera(e: dict, i: int) -> str:
    from .elenchi_grandi import _in_fila
    return _in_fila([_scritto(e, i, c["i"]) for c in _colonne(e)])


def _scoperto(finestra: int, x: int, y: int):
    """Il punto da chiedere a Windows. None = li' davanti c'e' un'altra finestra, che magari non risponde."""
    from ctypes import wintypes
    u, p = ctypes.windll.user32, wintypes.POINT(int(x), int(y))
    u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    u.GetAncestor.argtypes, u.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    return p if u.GetAncestor(u.WindowFromPoint(p), 2) == u.GetAncestor(finestra, 2) else None


def _in_quel_punto(e: dict, x: int, y: int) -> int | None:
    """La riga che sta in quel punto dello schermo. None = li' c'e' altro (un'altra finestra, un'intestazione, il vuoto)."""
    if not (p := _scoperto(e["h"], x, y)):
        return None
    try:
        g = _come(e["U"], e["auto"].ElementFromPoint(p), "GridItem")
        return int(g.CurrentRow) if g and _chi(g.CurrentContainingGrid) == e["chi"] else None
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ le righe che si vedono

def _barra(finestra: int) -> int:
    """Quanto e' larga una barra di scorrimento su questo schermo."""
    try:
        u = ctypes.windll.user32
        return int(u.GetSystemMetricsForDpi(2, u.GetDpiForWindow(ctypes.c_void_p(finestra)))) or 17
    except Exception:  # noqa: BLE001 - Windows vecchi
        return 17


def _colonne(e: dict) -> list[dict]:
    """[{"i", "n", "z"}] da sinistra a destra come sullo schermo; quelle che il programma tiene nascoste non ci sono. Sistema anche dove cominciano e finiscono le righe («dentro»)."""
    if "in_fila" in e:
        return e["in_fila"]
    from .elenchi_grandi import _pulito
    U, auto, z, trovate, alto = e["U"], e["auto"], e["z"], [], e["z"][1]
    try:
        t = _come(U, e["tab"], "Table")
        testa = t.GetCurrentColumnHeaders() if t else None
        if testa and testa.Length == e["colonne"]:
            cache = auto.CreateCacheRequest()
            for p in (U.UIA_NamePropertyId, U.UIA_BoundingRectanglePropertyId):
                cache.AddProperty(p)
            for i in range(min(testa.Length, 200)):
                x = testa.GetElement(i).BuildUpdatedCache(cache)
                if q := _posto_di(x.CachedBoundingRectangle):
                    trovate.append({"i": i, "n": _pulito(x.CachedName), "z": q})
    except Exception:  # noqa: BLE001 - senza intestazioni si va avanti lo stesso
        trovate = []
    if trovate:
        sue = next((c["z"] for c in trovate if min(c["z"][2], z[2]) - max(c["z"][0], z[0]) >= 8), trovate[0]["z"])
        mezzo = ((max(sue[0], z[0]) + min(sue[2], z[2])) // 2, (sue[1] + sue[3]) // 2)
        if not z[1] - 3 <= sue[1] <= z[1] + 60 or _in_quel_punto(e, *mezzo) is not None:   # il programma le ha, ma non le fa vedere: li' c'e' gia' una riga
            trovate = [{**c, "n": ""} for c in trovate]
        else:
            alto = sue[3]
    else:
        riga = next((i for i in range(min(e["quante"], 40)) if _zona(e, i, 0) or _zona(e, i, e["colonne"] - 1)), 0)
        trovate = [{"i": i, "n": "", "z": q} for i in range(min(e["colonne"], 200)) if (q := _zona(e, riga, i))]
    trovate.sort(key=lambda c: c["z"][0])
    barra = _barra(e["h"])
    sporge = bool(trovate) and (trovate[-1]["z"][2] > z[2] + 2 or trovate[0]["z"][0] < z[0] - 2)   # piu' larga della finestra: in fondo c'e' la barra per scorrere di lato
    e["dentro"] = (z[0], alto, z[2] - barra, z[3] - (barra if sporge else 0))
    e["in_fila"] = [c for c in trovate if _in_vista(c, e)][:60]
    e["in_fila"] = sorted(e["in_fila"] + [c for c in trovate if not _in_vista(c, e)][:60 - len(e["in_fila"])], key=lambda c: c["z"][0])
    return e["in_fila"]


def _in_vista(c: dict, e: dict) -> bool:
    return min(c["z"][2], e["dentro"][2]) - max(c["z"][0], e["dentro"][0]) >= 8


def _guida(e: dict) -> dict:
    """La colonna da guardare per sapere dove sta una riga: la prima che si vede."""
    return next((c for c in _colonne(e) if _in_vista(c, e)), _colonne(e)[0])


def _prima(e: dict, guida: dict) -> int:
    """La prima riga in vista: quella che sta sotto le intestazioni. Se li' davanti c'e' un'altra finestra la si cerca a meta' per volta, dal posto che le righe dicono di avere."""
    x0, alto, x1, _fondo = e["dentro"]
    quale = _in_quel_punto(e, (max(guida["z"][0], x0) + min(guida["z"][2], x1)) // 2, alto + 4)
    if quale is not None:
        return quale
    su, giu = 0, e["quante"] - 1
    while su < giu:
        m = (su + giu) // 2
        k, q = next(((k, q) for k in range(m, min(m + 40, giu + 1)) if (q := _zona(e, k, guida["i"]))), (m, None))
        if q and (q[1] + q[3]) // 2 > alto:
            giu = m
        else:
            su = k + 1
    return min(su, e["quante"] - 1)


def righe(e: dict, massimo: int = 70) -> list[dict]:
    """Le righe in vista con le loro caselle, come elenchi_grandi.righe."""
    from .elenchi_grandi import _con_le_caselle, _pulito, _voce
    colonne, U = _colonne(e), e["U"]
    if not colonne:
        return []
    guida, dentro, base = _guida(e), e["dentro"], abs(hash(e["chi"])) % 2**31
    x0, x1 = max(guida["z"][0], dentro[0]), min(guida["z"][2], dentro[2])
    di_lato = (max(colonne[0]["z"][0], dentro[0]), min(colonne[-1]["z"][2], dentro[2]))
    nomi = " | ".join(c["n"] or "–" for c in colonne) if any(c["n"] for c in colonne) else ""
    cache = e["auto"].CreateCacheRequest()
    for p in (U.UIA_NamePropertyId, U.UIA_BoundingRectanglePropertyId, U.UIA_HasKeyboardFocusPropertyId, U.UIA_SelectionItemIsSelectedPropertyId, U.UIA_ToggleToggleStatePropertyId,
              U.UIA_ExpandCollapseExpandCollapseStatePropertyId):
        cache.AddProperty(p)
    out, lette, y, i, fine = [], 0, dentro[1], _prima(e, guida), time.time() + TEMPO_RIGHE
    while i < e["quante"] and lette < massimo:
        x = _cella(e, i, guida["i"])
        x = x.BuildUpdatedCache(cache) if x else None
        q = _posto_di(x.CachedBoundingRectangle) if x else None
        if not q:   # nascosta: la prossima che si vede e' quella che sta li' sotto
            dopo = _in_quel_punto(e, (x0 + x1) // 2, y + 4)
            if dopo is None or dopo <= i:
                break
            i = dopo
            continue
        if (q[1] + q[3]) // 2 > dentro[3]:
            break
        caselle = [_pulito(x.CachedName) if c is guida else "" if time.time() > fine and not _in_vista(c, e) else _scritto(e, i, c["i"]) for c in colonne]
        vale = lambda p: v if isinstance(v := x.GetCachedPropertyValueEx(p, True), (int, bool)) else None  # noqa: B023, E731
        scelta, spunta, ramo = (vale(p) for p in (U.UIA_SelectionItemIsSelectedPropertyId, U.UIA_ToggleToggleStatePropertyId, U.UIA_ExpandCollapseExpandCollapseStatePropertyId))
        voce = _voce(e, i, (di_lato[0], q[1], di_lato[1], min(q[3], dentro[3])), caselle, (2 if scelta else 0) | (4 if x.CachedHasKeyboardFocus else 0), "TreeItem" if e["albero"] else "DataItem")
        voce.update(id=base * 10**9 + i, chi=e["chi"], x=(x0 + x1) // 2, riga=voce.get("riga") or voce["n"])   # una riga anche con una colonna sola: si cerca e si ritrova uguale
        voce["s"] = ", ".join(filter(None, (voce["s"], {0: "non spuntata", 1: "spuntata"}.get(spunta, ""), {0: "chiusa", 1: "aperta"}.get(ramo, "") if e["albero"] else "")))
        if nomi and len(colonne) > 1:
            voce["colonne"] = nomi
        out += [voce, *({**k, "chi": e["chi"]} for k in _con_le_caselle(voce, caselle, colonne, voce["z"], dentro) if len(colonne) > 1)]
        lette, y, i = lette + 1, q[3], i + 1
    return out


# ------------------------------------------------------------------ quelle che non si vedono

def _voglia(parola: str, scritte: list[str]) -> float:
    """Quanto e' probabile che quella parola stia in questa colonna, a giudicare da qualche riga: le lettere fra le lettere, e meglio dove le caselle sono tutte diverse («Stato» ne ha tre)."""
    piene = [s for s in scritte if s]
    ci_sta = lambda t: all(any(come(c) for c in t) for come in (str.isdigit, str.isalpha) if any(come(c) for c in parola))  # noqa: E731
    return sum(ci_sta(s) for s in piene) / len(piene) + len(set(piene)) / len(piene) + 2 * any(parola in s for s in piene) if piene else -1.0


def _cifre(t: str) -> int | None:
    n = "".join(c for c in t if c.isdigit())[:30]
    return int(n) if n else None


def _coda(t: str) -> int | None:
    """«2026/00118» -> 118: chi cerca la fattura 118 dice solo quello."""
    m = re.search(r"\d++(?=\D*+$)", t[-60:])
    return int(m[0]) if m else None


def _a_colpo_sicuro(e: dict, colonna: int, campioni: list[str], parola: str, quante: int) -> list[int]:
    """In una colonna in ordine (il numero, la data, il nome) si apre a meta', come un dizionario: quindici caselle invece di ventimila."""
    from .tabelle import piatto
    for chiave in (piatto, _cifre, _coda):
        voluta, viste = chiave(parola), [chiave(s) for s in campioni]
        if voluta is None or any(v is None for v in viste) or len(set(viste)) < 5:
            continue
        cresce, cala = (all(a <= b for a, b in zip(v, v[1:])) for v in (viste, viste[::-1]))
        if not cresce and not cala:
            continue
        su, giu = 0, e["quante"]
        while su < giu:
            m = (su + giu) // 2
            k = chiave(_scritto(e, m, colonna))
            if k is None:
                break
            if k < voluta if cresce else k > voluta:
                su = m + 1
            else:
                giu = m
        fuori = []
        for passo, da in ((1, su), (-1, su - 1)):
            while 0 <= da < e["quante"] and len(fuori) < quante and parola in piatto(_scritto(e, da, colonna)):
                fuori.append(da)
                da += passo
        if fuori:
            # Dodici caselle in ordine non dicono che lo siano tutte: se li' accanto non lo sono («10/01, 11/01, 10/01»), altre uguali possono stare piu' in la'
            vicine = [chiave(_scritto(e, i, colonna)) for i in range(max(0, min(fuori) - 20), min(e["quante"], max(fuori) + 21))]
            if None in vicine or not all(a <= b if cresce else a >= b for a, b in zip(vicine, vicine[1:])):
                return []
            return fuori
    return []


def _spazzola(e: dict, colonna: int, parola: str, fine: float, trovata) -> bool:
    """Tutta una colonna, casella per casella. «trovata(riga)» dice se bastano. False = il tempo e' finito prima. Con tante righe si va in piu' d'uno: ognuno aspetta la sua risposta,
    e il programma intanto risponde a un altro."""
    from .tabelle import piatto
    if e["quante"] <= 1500:
        for i in range(e["quante"]):
            if not i % 50 and time.time() > fine:
                return False
            if parola in piatto(_scritto(e, i, colonna)) and trovata(i):
                return True
        return True
    prossima, buone, basta, chiave = iter(range(0, e["quante"], 100)), [], threading.Event(), threading.Lock()
    lasciate = []

    def uno() -> None:
        a = None
        try:
            sua = next((t for t in trova(e["h"]) if t["chi"] == e["chi"]), None)   # ogni filo la prende per conto suo
            while sua and not basta.is_set():
                with chiave:
                    a = next(prossima, None)
                if a is None:
                    return
                for i in range(a, min(a + 100, e["quante"])):
                    if time.time() > fine or basta.is_set():
                        lasciate.append(a)
                        return
                    if parola in piatto(_scritto(sua, i, colonna)):
                        buone.append(i)
                a = None
        except Exception:  # noqa: BLE001 - il programma si e' chiuso
            pass
        if a is not None or not basta.is_set():
            lasciate.append(a)
    fili = [threading.Thread(target=uno, daemon=True) for _ in range(FILI)]
    for f in fili:
        f.start()
    dette = 0
    while True:
        vivi = any(f.is_alive() for f in fili)
        while dette < len(buone):
            dette += 1
            if trovata(buone[dette - 1]):
                basta.set()
                return True
        if not vivi:
            return not lasciate and next(prossima, None) is None
        if time.time() > fine + 2:   # non risponde piu'
            basta.set()
            return False
        time.sleep(0.01)


def cerca(e: dict, cercato: str, quante: int = 8, secondi: float = 6.0) -> tuple[list[tuple[str, int]], bool]:
    """([(la riga, quale)], True se la tabella e' stata guardata tutta)."""
    from .elenchi_grandi import _in_fila
    from .tabelle import _parola_rara, parole_in, piatto
    parola, colonne, fine = piatto(_parola_rara(cercato)), _colonne(e), time.time() + secondi
    if not parola or not colonne:
        return [], False
    out: dict[int, str] = {}

    def trovata(i: int) -> bool:
        if i not in out:
            caselle = [_scritto(e, i, c["i"]) for c in colonne]
            if parole_in(cercato, " ".join(caselle)):
                out[i] = _in_fila(caselle) + ("" if any(_zona(e, i, c["i"]) for c in colonne) else NASCOSTA)
        return len(out) >= quante

    def fatto(tutto: bool) -> tuple:
        trovate = [(out[i], i) for i in sorted(out)][:quante]
        scritte = [t for t, _i in trovate]
        nuove = {t: i if scritte.count(t) == 1 else -1 for t, i in trovate}   # -1 = ce n'e' piu' d'una uguale: quale, non si sa
        if len(_RICORDATE) > 40:
            _RICORDATE.clear()
        _RICORDATE[(e["h"], e["chi"])] = {**dict(list(_RICORDATE.get((e["h"], e["chi"]), {}).items())[-60:]), **nuove}
        return trovate, tutto
    da_vedere = sorted({round(k * (e["quante"] - 1) / 11) for k in range(12)})
    campioni = {c["i"]: [piatto(_scritto(e, i, c["i"])) for i in da_vedere] for c in colonne}
    ordine = sorted((c["i"] for c in colonne), key=lambda c: -_voglia(parola, campioni[c]))
    for c in ordine:
        for i in _a_colpo_sicuro(e, c, campioni[c], parola, quante):
            trovata(i)
        if out:   # il numero intero, in una colonna in ordine: di uguali ce ne sarebbero solo li' accanto
            return fatto(len(out) < quante and all(piatto(_scritto(e, i, c)) == piatto(cercato) for i in out))
    for c in ordine:
        finita = _spazzola(e, c, parola, fine, trovata)
        if out or not finita:
            return fatto(finita and len(out) < quante and c == ordine[-1])
    return [], True


def porta(e: dict, nome: str) -> bool:
    """Fa scorrere la tabella fino alla riga che si chiama cosi'. True = adesso si vede."""
    from .tabelle import si_chiama
    dove = [i for t, i in _RICORDATE.get((e["h"], e["chi"]), {}).items() if si_chiama({"riga": t}, nome) and (i < 0 or _intera(e, i) == t)]
    if not dove or min(dove) < 0:
        dove = [i for t, i in cerca(e, nome.split(" | ")[0] if " | " in nome else nome, 4, 5.0)[0] if si_chiama({"riga": t}, nome)]
    return len(dove) == 1 and _scorri(e, dove[0])


def _messaggio(finestra: int, quale: int, w: int, x: int, y: int) -> None:
    """Un colpo di rotella o un clic mandato alla finestra come un messaggio: il mouse dell'utente resta dov'e'."""
    u = ctypes.windll.user32
    u.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    u.PostMessageW(finestra, quale, w, (y & 0xFFFF) << 16 | x & 0xFFFF)


def _scorri(e: dict, quale: int, secondi: float = 6.0) -> bool:
    """Un colpo di rotella per vedere di quanto si sposta, poi tutti quelli che mancano, e si guarda."""
    colonna = (_guida(e) if _colonne(e) else {"i": 0})["i"]
    x0, alto, x1, fondo = e["dentro"]
    x, y, fine = (x0 + x1) // 2, (alto + fondo) // 2, time.time() + secondi

    def fermo(da: tuple) -> tuple | None:
        """Dove sta la riga quando la tabella ha finito di muoversi."""
        prima, entro = da, time.time() + 0.6
        while time.time() < fine:
            time.sleep(0.02)
            adesso = _zona(e, quale, colonna)
            if adesso is None or adesso == prima and (adesso != da or time.time() > entro):
                return adesso
            prima = adesso
        return prima
    z, scatto = _zona(e, quale, colonna), 0
    for _ in range(12):
        if z is None or time.time() > fine:
            return False
        if z[1] >= alto - 2 and z[3] <= fondo + 2:
            return True
        manca = (z[1] + z[3]) / 2 - (alto + fondo) / 2                          # punti dal centro: sotto zero = sta piu' su
        verso = -120 if manca > 0 else 120
        quanti = max(1, round(abs(manca) / scatto)) if scatto else 1
        alla_volta = max(1, int((fondo - alto) * 0.9 / scatto)) if scatto else 1   # un messaggio non scorre mai piu' di una pagina
        for n in [alla_volta] * min(quanti // alla_volta, 4000) + [quanti % alla_volta]:
            if n:
                _messaggio(e["h"], 0x020A, (verso * n & 0xFFFF) << 16, x, y)     # WM_MOUSEWHEEL
        era, z = z, fermo(z)
        if z is None or z == era:   # non si muove: quella tabella la rotella non la sente
            return bool(z) and z[1] >= alto - 2 and z[3] <= fondo + 2
        scatto = scatto or max(1, abs(z[1] - era[1]))
    return False


def scegli(voce: dict) -> bool:
    """Sceglie una riga letta, dopo aver guardato che sia ancora lei. Cambiato = non c'e' piu'."""
    from .elenchi_grandi import Cambiato
    era = voce.get("sua") or voce.get("riga") or voce["n"]
    e = next((t for t in trova(voce["lungo"]) if t["chi"] == voce.get("chi")), None)
    if not e or not _colonne(e):
        raise Cambiato(era)
    quale, fine = None, time.time() + 2.0
    for passo in range(e["quante"]):   # le righe nuove di solito arrivano in cima: la sua e' poco piu' giu'
        quale = next((i for i in dict.fromkeys((voce["quale"] + passo, voce["quale"] - passo)) if 0 <= i < e["quante"] and _uguale(_intera(e, i), era)), None)
        if quale is not None or time.time() > fine:
            break
    if quale is None:
        raise Cambiato(era)
    colonna = next((c for c in _colonne(e) if c["z"][0] <= voce["x"] < c["z"][2]), _guida(e))
    casella = lambda: _cella(e, quale, colonna["i"])  # noqa: E731
    s = _come(e["U"], casella(), "SelectionItem")

    def presa() -> bool:
        """Qt 5 delle caselle non dice se sono scelte, ma dove sta il cursore della tabella si'."""
        return bool(s.CurrentIsSelected if s else (x := casella()) and x.CurrentHasKeyboardFocus)

    def ancora_lei() -> bool:
        """Mentre si scorreva o si cliccava ne puo' essere arrivata una nuova in cima: a quel posto adesso c'e' un'altra."""
        if not _uguale(_intera(e, quale), era):
            raise Cambiato(era)
        return True
    if s:
        try:
            s.Select()
        except Exception:  # noqa: BLE001 - non ne e' capace
            pass
        if presa():
            return ancora_lei()
    # allora un clic, mandato come messaggio
    if not _scorri(e, quale) or not (z := _zona(e, quale, colonna["i"])):
        return False
    ancora_lei()
    x, y = _nella_finestra(e["h"], (max(z[0], e["dentro"][0]) + min(z[2], e["dentro"][2])) // 2, (z[1] + z[3]) // 2)
    _messaggio(e["h"], 0x0201, 1, x, y)
    _messaggio(e["h"], 0x0202, 0, x, y)
    fine = time.time() + 0.5
    while not (scelta := presa()) and time.time() < fine:
        time.sleep(0.02)
    return scelta and ancora_lei()


def _nella_finestra(finestra: int, x: int, y: int) -> tuple[int, int]:
    from ctypes import wintypes
    p = wintypes.POINT(int(x), int(y))
    ctypes.windll.user32.ScreenToClient(ctypes.c_void_p(finestra), ctypes.byref(p))
    return p.x, p.y


def _uguale(riga: str, era: str) -> bool:
    """In una tabella larghissima le caselle fuori di lato possono non essere state lette: contano le prime."""
    return riga == era or "–" in era and riga.split(" | ")[:4] == era.split(" | ")[:4] and len(era.split(" | ")) > 4


# ------------------------------------------------------------------ gli elenchi a una colonna

def sfoglia(finestra: int, vuole, secondi: float = 4.0) -> tuple[bool, bool]:
    """Si fa scorrere l'elenco una pagina alla volta, senza muovere il mouse, finche' si vede una voce che va bene («vuole(testo)»); se non c'e' si torna dov'era.
    -> (adesso si vede, True se l'elenco e' stato guardato tutto). Un secondo per trecento voci, piu' o meno: con ventimila il tempo finisce prima."""
    from . import elementi
    U, auto, _u = elementi._uia()
    fine, tutto = time.time() + secondi, True
    for f, _strada in _cammina(U, auto, int(finestra), ("List",), 1.5):
        if z := _in_vista_di(f, int(finestra)):
            trovata, finita = _Elenco(U, auto, int(finestra), z).cerca(vuole, fine)
            if trovata:
                return True, True
            tutto = tutto and finita
    return False, tutto


class _Elenco:
    def __init__(self, U, auto, finestra: int, z: tuple) -> None:
        self.U, self.auto, self.finestra, self.z, self.x = U, auto, finestra, z, (z[0] + z[2]) // 2
        self.cache = auto.CreateCacheRequest()
        for p in (U.UIA_NamePropertyId, U.UIA_ControlTypePropertyId, U.UIA_BoundingRectanglePropertyId):
            self.cache.AddProperty(p)

    def voci(self, quante: int = 200) -> list[tuple]:
        """Quelle in vista, dall'alto: (il testo, da dove, a dove, chi e'). Dalla prima si passa alla vicina: a chiederle tutte insieme il programma ripassa l'elenco intero, mezzo secondo ogni volta."""
        from .elenchi_grandi import _pulito
        p, out = _scoperto(self.finestra, self.x, self.z[1] + 6), []
        v = self.auto.ElementFromPointBuildCache(p, self.cache) if p else None
        while v and v.CachedControlType == self.U.UIA_ListItemControlTypeId and v.CachedBoundingRectangle.top < self.z[3]:
            r = v.CachedBoundingRectangle
            out.append((_pulito(v.CachedName), r.top, r.bottom, _chi(v)))
            if r.bottom >= self.z[3] or len(out) >= quante:
                break
            v = self.auto.RawViewWalker.GetNextSiblingElementBuildCache(v, self.cache)
        return out

    def rotella(self, tacche: int) -> None:
        """In giu' (meno) o in su. Per quante tacche siano, Qt non scorre mai piu' di una pagina a messaggio."""
        _messaggio(self.finestra, 0x020A, (tacche * 120 & 0xFFFF) << 16, self.x, (self.z[1] + self.z[3]) // 2)

    def gira(self, tacche: int) -> bool:
        """False = non si e' mosso: e' arrivato in fondo."""
        prima, entro = self.voci(1), time.time() + 0.4
        self.rotella(tacche)
        while self.voci(1) == prima:
            if time.time() > entro:
                return False
            time.sleep(0.01)
        return True

    def torna(self, pagine: int, verso: int, prima: str) -> None:
        """Dov'era. L'ultima pagina guardata era piu' corta delle altre: tornando si passa oltre, e si rimedia a piccoli passi."""
        for _ in range(pagine):
            self.rotella(-30 * verso)
        ferma, entro = None, time.time() + 2
        while (adesso := self.voci(1)) != ferma and time.time() < entro:
            ferma = adesso
            time.sleep(0.05)
        for _ in range(12):
            if prima in [v[0] for v in self.voci(3)] or not self.gira(verso):
                break

    def cerca(self, vuole, fine: float) -> tuple[bool, bool]:
        inizio, tutto = self.voci(1), True
        if not inizio:
            return False, False
        for verso in (-1, 1):   # da dov'e' fino in fondo, poi da dov'era fino in cima
            pagine = 0
            while tutto:
                if buona := next((v for v in self.voci() if vuole(v[0])), None):
                    if buona[2] > self.z[3] + 2 or buona[1] < self.z[1] - 2:   # si vede a meta'
                        self.gira(-1 if buona[2] > self.z[3] + 2 else 1)
                    return True, True
                if time.time() > fine:
                    tutto = False
                elif self.gira(30 * verso):
                    pagine += 1
                else:
                    break
            if pagine:
                self.torna(pagine, verso, inizio[0][0])
        return False, tutto
