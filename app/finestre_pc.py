"""Le finestre al posto che vuole l'utente: affiancate, a meta' schermo, a tutto schermo, ridotte a icona (24/12/2026).

Provando Jack con un'AI vera: «blocco note a sinistra e calcolatrice a destra» costava undici domande e cinque conferme, e non riusciva mai, perche' trascinare il bordo
di una finestra guardando una foto e' difficile. Qui si fa come lo fa il sistema: si prende l'area libera dello schermo (senza la barra delle applicazioni), si mette ogni
finestra dove va, e poi si rilegge dov'e' finita. Il mouse non si muove.

Chi sposta davvero: Windows qui sotto; il Mac e Linux in mac.py, linux_x11.py, linux_gnome.py e linux_kde.py, con le stesse tre funzioni (area, disponi, stato_finestra).
Una finestra che non si lascia restringere resta piu' grande, e Jack lo dice: mai «fatto» senza averlo riletto."""
from __future__ import annotations

import os
import re
import time

from . import mano, programmi
from .strato import mac

WINDOWS = os.name == "nt"
MASSIMO = 4          # piu' di quattro finestre insieme non si leggono
VICINO = 14          # pixel: tanto basta per dire che e' al suo posto

# Dove va una finestra sola: (x, y, larghezza, altezza) come parti dell'area libera.
_POSTI = {"sinistra": (0, 0, .5, 1), "destra": (.5, 0, .5, 1), "sopra": (0, 0, 1, .5), "sotto": (0, .5, 1, .5), "centro": (.15, .08, .7, .84),
          "alto_sinistra": (0, 0, .5, .5), "alto_destra": (.5, 0, .5, .5), "basso_sinistra": (0, .5, .5, .5), "basso_destra": (.5, .5, .5, .5)}
_STATI = {"schermo_intero": "ingrandita a tutto schermo", "icona": "ridotta a icona", "normale": "tornata alla sua grandezza"}
_DETTI = {"sinistra": "nella meta' sinistra dello schermo", "destra": "nella meta' destra", "sopra": "nella meta' in alto", "sotto": "nella meta' in basso", "centro": "al centro",
          "alto_sinistra": "in alto a sinistra", "alto_destra": "in alto a destra", "basso_sinistra": "in basso a sinistra", "basso_destra": "in basso a destra"}
METTI = (*_POSTI, *_STATI)
# Quello che scrive un'AI quando non prende la parola dall'elenco.
_ALTRI_NOMI = {"massimizza": "schermo_intero", "ingrandisci": "schermo_intero", "intero": "schermo_intero", "tutto_schermo": "schermo_intero", "maximize": "schermo_intero", "riduci": "icona",
               "minimizza": "icona", "minimize": "icona", "ripristina": "normale", "restore": "normale", "left": "sinistra", "right": "destra", "top": "sopra", "bottom": "sotto", "alto": "sopra",
               "basso": "sotto", "center": "centro", "a_sinistra": "sinistra", "a_destra": "destra", "meta_sinistra": "sinistra", "meta_destra": "destra"}


def _errore(testo: str):
    from .pc_schermo import ErroreSchermo
    return ErroreSchermo(testo)


# ------------------------------------------------------------------ Windows

def _win():
    """user32 e dwmapi tutti nostri: cambiare i tipi a quelli condivisi rompe le altre parti di Jack."""
    import ctypes
    from ctypes import wintypes as W
    u, d = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("dwmapi")
    u.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
    u.MonitorFromWindow.argtypes, u.MonitorFromWindow.restype = [W.HWND, W.DWORD], ctypes.c_void_p
    u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    for f in (u.GetWindowRect,):
        f.argtypes = [W.HWND, ctypes.c_void_p]
    for f in (u.IsIconic, u.IsZoomed):
        f.argtypes = [W.HWND]
    u.ShowWindowAsync.argtypes = [W.HWND, ctypes.c_int]
    u.GetWindowLongW.argtypes = [W.HWND, ctypes.c_int]
    d.DwmGetWindowAttribute.argtypes = [W.HWND, W.DWORD, ctypes.c_void_p, W.DWORD]
    return ctypes, W, u, d


def _riquadri_win(numero: int) -> tuple[tuple, tuple]:
    """(tutto il riquadro, quello che si vede), ognuno (x, y, x2, y2): fra i due c'e' il bordo invisibile di Windows 10 e 11."""
    ctypes, W, u, d = _win()
    tutto, visto = W.RECT(), W.RECT()
    u.GetWindowRect(numero, ctypes.byref(tutto))
    t = (tutto.left, tutto.top, tutto.right, tutto.bottom)
    if d.DwmGetWindowAttribute(numero, 9, ctypes.byref(visto), ctypes.sizeof(visto)) != 0 or visto.right <= visto.left:
        return t, t
    return t, (visto.left, visto.top, visto.right, visto.bottom)


def _area_win(numero: int, schermo: int = 0) -> tuple[int, int, int, int]:
    ctypes, W, u, _d = _win()

    class Info(ctypes.Structure):
        _fields_ = [("quanto", W.DWORD), ("tutto", W.RECT), ("libero", W.RECT), ("segni", W.DWORD)]

    def info(m) -> tuple:
        i = Info()
        i.quanto = ctypes.sizeof(i)
        u.GetMonitorInfoW(m, ctypes.byref(i))
        r = i.libero
        return bool(i.segni & 1), (r.left, r.top, r.right - r.left, r.bottom - r.top)
    if schermo:
        trovati = []
        uno = ctypes.WINFUNCTYPE(W.BOOL, ctypes.c_void_p, W.HDC, ctypes.c_void_p, W.LPARAM)
        u.EnumDisplayMonitors(None, None, uno(lambda m, *_a: trovati.append(info(m)) or True), 0)
        trovati.sort(key=lambda t: (not t[0], t[1][0], t[1][1]))   # 1 e' quello principale, come negli altri strumenti
        if len(trovati) >= schermo:
            return trovati[schermo - 1][1]
    return info(u.MonitorFromWindow(numero, 2))[1]


def _schermi_win() -> list[tuple[int, int, int, int]]:
    """L'area libera di ogni schermo acceso adesso."""
    ctypes, W, u, _d = _win()
    trovati = []
    uno = ctypes.WINFUNCTYPE(W.BOOL, ctypes.c_void_p, W.HDC, ctypes.c_void_p, W.LPARAM)

    class Info(ctypes.Structure):
        _fields_ = [("quanto", W.DWORD), ("tutto", W.RECT), ("libero", W.RECT), ("segni", W.DWORD)]

    def prendi(m, *_a):
        i = Info()
        i.quanto = ctypes.sizeof(i)
        if u.GetMonitorInfoW(m, ctypes.byref(i)):
            r = i.libero
            trovati.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True
    u.EnumDisplayMonitors(None, None, uno(prendi), 0)
    return trovati


def _risponde(f: dict) -> None:
    """Un programma bloccato non si sposta, e Windows aspetterebbe lui: intanto Jack terrebbe lo schermo occupato per tutte le chat. Si dice, e non si tocca niente."""
    from . import elementi
    if not mac.altrove() and WINDOWS and not elementi._ascolta(f["numero"], 2.0):
        raise _errore(f"«{f['titolo'][:80]}» in questo momento non risponde (sta facendo un lavoro lungo, o si e' bloccato): non ho spostato niente. Dillo all'utente.")


def _quando(cosa, secondi: float = 1.0) -> bool:
    fine = time.monotonic() + secondi
    while not cosa():
        if time.monotonic() > fine:
            return False
        time.sleep(0.03)
    return True


def _disponi_win(numero: int, zona: tuple[int, int, int, int]) -> None:
    """Senza aspettare il programma (0x4000, ShowWindowAsync): se proprio adesso si blocca, resta bloccato solo lui."""
    ctypes, _W, u, _d = _win()
    if u.IsIconic(numero) or u.IsZoomed(numero):
        u.ShowWindowAsync(numero, 9)
        _quando(lambda: not u.IsIconic(numero) and not u.IsZoomed(numero))
        time.sleep(0.05)
    x, y, w, h = zona
    si_stringe = bool(u.GetWindowLongW(numero, -16) & 0x00040000)
    for _volta in (1, 2):   # la seconda coi bordi dello schermo dov'e' arrivata: su un altro monitor possono essere diversi
        tutto, visto = _riquadri_win(numero)
        s, a, d, b = visto[0] - tutto[0], visto[1] - tutto[1], tutto[2] - visto[2], tutto[3] - visto[3]
        if not u.SetWindowPos(numero, None, x - s, y - a, w + s + d, h + a + b, 0x0004 | 0x0010 | 0x4000 | (0 if si_stringe else 0x0001)):
            raise _errore("Windows non lascia spostare questa finestra: di solito e' un programma aperto come amministratore.")
        _quando(lambda: all(abs(p - q) <= 2 for p, q in zip(_riquadri_win(numero)[1], (x, y, x + w, y + h))), 0.4 if _volta == 1 else 0.15)


def _stato_win(numero: int, che: str) -> bool:
    _c, _W, u, _d = _win()
    u.ShowWindowAsync(numero, {"schermo_intero": 3, "icona": 6, "normale": 9}[che])
    fine = time.monotonic() + 1.5
    while time.monotonic() < fine:
        if {"schermo_intero": u.IsZoomed(numero), "icona": u.IsIconic(numero), "normale": not u.IsZoomed(numero) and not u.IsIconic(numero)}[che]:
            return True
        time.sleep(0.05)
    return False


# ------------------------------------------------------------------ uguali per tutti

def _aperte() -> list[dict]:
    """[{"numero", "titolo", "exe", "ridotta"}] prima quella davanti, quelle ridotte a icona in fondo; quelle di Jack no."""
    from . import dove_app, posto
    tutte = [{"numero": f["hwnd"], "titolo": f["titolo"], "exe": f["exe"], "ridotta": bool(f.get("ridotta"))}
             for f in (dove_app.finestre(ridotte=True) if mac.altrove() else dove_app.finestre())]
    return [f for f in tutte if WINDOWS is False or not posto._di_jack(f["numero"])]


def _riquadro(numero: int) -> tuple[int, int, int, int]:
    """Dov'e' adesso quello che si vede della finestra: (x, y, larghezza, altezza)."""
    if mac.altrove():
        f = next((f for f in mac.finestre() if f["numero"] == numero), None)
        return (round(f["x"]), round(f["y"]), round(f["w"]), round(f["h"])) if f else (0, 0, 0, 0)
    a, b, c, d = _riquadri_win(numero)[1]
    return a, b, c - a, d - b


def _area(numero: int, schermo: int) -> tuple[int, int, int, int]:
    return mac.area(numero, schermo) if mac.altrove() else _area_win(numero, schermo)


def _disponi(numero: int, zona: tuple[int, int, int, int]) -> None:
    mac.disponi(numero, zona) if mac.altrove() else _disponi_win(numero, zona)


def _stato(numero: int, che: str) -> bool:
    return mac.stato_finestra(numero, che) if mac.altrove() else _stato_win(numero, che)


def _davanti(numero: int) -> bool:
    from . import pc_schermo
    return pc_schermo._metti_davanti(numero)


def _si_vede(riquadro: tuple[int, int, int, int], schermi: list[tuple[int, int, int, int]]) -> bool:
    """Se ne vede almeno un terzo, e la barra in alto si lascia prendere."""
    x, y, w, h = riquadro
    dentro = lambda s, alta: (max(0, min(x + w, s[0] + s[2]) - max(x, s[0])), max(0, min(y + alta, s[1] + s[3]) - max(y, s[1])))  # noqa: E731
    pezzi, testa = [dentro(s, h) for s in schermi], [dentro(s, min(h, 30)) for s in schermi]
    return sum(a * b for a, b in pezzi) * 3 >= w * h and any(a >= min(80, w // 3) and b >= 10 for a, b in testa)


def rientra(numero: int) -> str:
    """Una finestra rimasta dove c'era un altro schermo (25/12/2026: «lo vedo nella barra in basso, ma non compare da nessuna parte»): torna dentro, grande com'era. "" = si vedeva gia'."""
    try:
        if not numero or (WINDOWS and not mac.altrove() and _win()[2].IsIconic(numero)):
            return ""
        x, y, w, h = _riquadro(numero)
        schermi = mac.schermi() if mac.altrove() else _schermi_win()
        if w < 60 or h < 30 or not schermi or _si_vede((x, y, w, h), schermi):
            return ""
        ax, ay, aw, ah = _area(numero, 1)
        w, h = min(w, aw), min(h, ah)
        _disponi(numero, (ax + (aw - w) // 2, ay + (ah - h) // 2, w, h))
        mano.mio()
        return ("La finestra era rimasta fuori dallo schermo (succede quando si stacca un monitor): l'ho riportata dentro, al centro." if _si_vede(_riquadro(numero), schermi) else
                "La finestra e' fuori dallo schermo, e non si lascia spostare: dillo all'utente.")
    except Exception:  # noqa: BLE001 - una finestra che non dice dov'e': si lavora come prima
        return ""


_FINE_NOME = re.compile(r"\s+[-–—|·]\s+")


def quale(nome: str, tutte: list[dict]) -> dict | None:
    """La finestra che l'utente chiama cosi': «Blocco note» e' «Untitled - Notepad», «il gestionale» e' «Gestionale Verdolini - Clienti»."""
    n, gen = programmi.piatto(re.sub(r"(?i)^(?:il|lo|la|i|gli|le|the)\s+|^l'", "", str(nome or "").strip())), programmi.genere(nome)
    if not n:
        return None

    def voto(f: dict) -> int:
        t, e = programmi.piatto(f["titolo"]), programmi.piatto(f["exe"]).removesuffix(".exe")
        if t == n:
            return 5
        if gen and (gen in (programmi.genere(p) for p in (f["titolo"], *_FINE_NOME.split(f["titolo"]), e)) or e and e == programmi.comando(gen).rstrip(":")):
            return 4
        return 3 if n in t or e and e == n.replace(" ", "") else 2 if all(p in t for p in n.split()) else 0
    migliore = max(tutte, key=voto, default=None)
    return migliore if migliore and voto(migliore) else None


def _apri(nome: str, a: dict, gia: list[dict]) -> dict | None:
    """Il programma non e' aperto: lo si apre come fa pc_apri (con le stesse conferme) e si prende la sua finestra."""
    from . import pc_schermo
    if re.search(r"[\\/:]|\.\w{2,4}$", nome):
        raise _errore(f"«{nome}» non e' aperto: aprilo prima con pc_apri, poi affianca le finestre.")
    c_erano = {f["numero"] for f in gia}
    pc_schermo.apri({"cosa": nome, "comando_ok": a.get("comando_ok")})
    return _la_nuova(nome, c_erano)


def _la_nuova(nome: str, c_erano: set, conosciuto: float = 6.0, nuova: float = 1.5, niente: float = 4.0) -> dict | None:
    """La finestra del programma appena aperto: quella che si chiama cosi'. Mentre si apre ne puo' comparire un'altra (un avviso, una console che si apre e si chiude da sola): su un PC
    lento e' finita lei «a destra» al posto della calcolatrice (24/12/2026). Per questo aspetta quella giusta, e solo se non arriva prende l'altra nata adesso, se c'e' ancora."""
    inizio, gen = time.monotonic(), programmi.genere(nome)
    while True:
        tutte = _aperte()
        if f := quale(nome, tutte):
            return f
        nate = [f for f in tutte if f["numero"] not in c_erano and (f["ridotta"] or _riquadro(f["numero"])[2] > 0)]
        if time.monotonic() - inizio > (conosciuto if gen else nuova if nate else niente):
            return nate[0] if nate else None
        time.sleep(0.15)


def _zone(area: tuple[int, int, int, int], quante: int) -> list[tuple[int, int, int, int]]:
    """L'area divisa: due o tre una accanto all'altra, quattro una per angolo."""
    x, y, w, h = area
    if quante == 4:
        a, b = w // 2, h // 2
        return [(x, y, a, b), (x + a, y, w - a, b), (x, y + b, a, h - b), (x + a, y + b, w - a, h - b)]
    tagli = [x + w * i // quante for i in range(quante + 1)]
    return [(tagli[i], y, tagli[i + 1] - tagli[i], h) for i in range(quante)]


def _al_suo_posto(numero: int, zona: tuple[int, int, int, int]) -> str:
    """"" = e' proprio li'; se no com'e' finita."""
    fine = time.monotonic() + 1.0
    while True:
        x, y, w, h = _riquadro(numero)
        if all(abs(p - q) <= VICINO for p, q in zip((x, y, w, h), zona)):
            return ""
        if time.monotonic() > fine:
            break
        time.sleep(0.1)
    if abs(x - zona[0]) <= VICINO and abs(y - zona[1]) <= VICINO:
        return "non prende quella misura: resta " + ("piu' grande" if w > zona[2] or h > zona[3] else "piu' piccola") + f" ({w}×{h})"
    return f"non ci e' andata: e' in x={x}, y={y}, {w}×{h}"


def affianca(nomi: list[str], a: dict) -> str:
    """Due, tre o quattro finestre insieme sullo schermo, nell'ordine detto; i programmi chiusi si aprono."""
    if len(nomi) > MASSIMO:
        raise _errore(f"Al massimo {MASSIMO} finestre insieme.")
    mano.aspetta()
    scelte: list[dict] = []
    for nome in nomi:
        tutte = [f for f in _aperte() if f["numero"] not in {s["numero"] for s in scelte}]
        f = quale(nome, tutte) or _apri(nome, a, tutte)
        if not f:
            aperte = "\n".join(f"- {f['titolo'][:90]}" for f in tutte[:20])
            raise _errore(f"Non trovo la finestra di «{nome}». Finestre aperte:\n{aperte}")
        scelte.append(f)
    for f in scelte:
        _risponde(f)
    for f in scelte:
        if f["ridotta"]:   # a un'icona non si puo' dare un posto
            _davanti(f["numero"])
    zone = _zone(_area(scelte[0]["numero"], int(a.get("schermo") or 0)), len(scelte))
    mano.mio()
    for f, zona in zip(scelte, zone):
        _disponi(f["numero"], zona)
    for f in reversed(scelte):   # tutte davanti alle altre finestre; i tasti vanno alla prima
        _davanti(f["numero"])
    come = [_al_suo_posto(f["numero"], zona) for f, zona in zip(scelte, zone)]
    mano.mio()
    dove = {2: ("a sinistra", "a destra"), 3: ("a sinistra", "in mezzo", "a destra"), 4: ("in alto a sinistra", "in alto a destra", "in basso a sinistra", "in basso a destra")}[len(scelte)]
    detto = [f"«{f['titolo'][:80]}» {d}" + (f", ma {c}" if c else "") for f, d, c in zip(scelte, dove, come)]
    testa = "Fatto, riletto sullo schermo: " if not any(come) else "Le ho spostate, ma non tutte sono andate a posto: "
    return testa + "; ".join(detto) + "." + ("" if not any(come) else " Dillo all'utente cosi' com'e'.")


def metti(f: dict, dove: str, a: dict) -> str:
    """Una finestra sola: a meta', in un angolo, a tutto schermo, a icona, com'era."""
    dove = _ALTRI_NOMI.get(p := re.sub(r"[\s-]+", "_", programmi.piatto(dove)), p)
    if dove not in METTI:
        raise _errore("Per mettere a posto una finestra: " + ", ".join(METTI) + ".")
    nome = f"«{f['titolo'][:80]}»"
    _risponde(f)
    mano.aspetta()
    if dove in _STATI:
        if dove != "icona":
            _davanti(f["numero"])
        fatto = _stato(f["numero"], dove)
        mano.mio()
        if not fatto:
            raise _errore(f"Non sono riuscito: {nome} non e' {_STATI[dove]}. Prova coi pulsanti in alto della finestra.")
        return f"Fatto, riletto: {nome} {_STATI[dove]}."
    if f.get("ridotta"):
        _davanti(f["numero"])
    x, y, w, h = _area(f["numero"], int(a.get("schermo") or 0))
    px, py, pw, ph = _POSTI[dove]
    zona = (round(x + w * px), round(y + h * py), round(w * pw), round(h * ph))
    _disponi(f["numero"], zona)
    _davanti(f["numero"])
    come = _al_suo_posto(f["numero"], zona)
    mano.mio()
    return f"Fatto, riletto: {nome} e' {_DETTI[dove]}." if not come else f"L'ho spostata, ma {nome} {come}. Dillo all'utente cosi' com'e'."


def esegui(a: dict) -> str | None:
    """«affianca» (piu' finestre) o «metti» (una sola, quella di «porta_davanti» o quella davanti). None = non si chiede questo."""
    nomi = a.get("affianca")
    nomi = [n for n in ([nomi] if isinstance(nomi, str) else nomi or []) if str(n).strip()]
    if len(nomi) == 1 and re.search(r"\s(?:e|and)\s|,|;|\|", nomi[0]) and not quale(nomi[0], _aperte()):   # «Blocco note, Calcolatrice» in una scritta sola
        nomi = [p for p in re.split(r"\s(?:e|and)\s|[,;|]", nomi[0]) if p.strip()]
    nomi = [" ".join(str(n).split()) for n in nomi]
    if len(nomi) > 1:
        return affianca(nomi, a)
    dove = str(a.get("metti") or ("sinistra" if nomi else "")).strip()
    if not dove:
        return None
    nome = nomi[0] if nomi else " ".join(str(a.get("porta_davanti") or "").split())
    tutte = _aperte()
    if nome:
        f = quale(nome, tutte) or _apri(nome, a, tutte)
    else:
        from . import pc_schermo
        davanti = pc_schermo.finestra_davanti()
        f = next((f for f in tutte if f["titolo"] == davanti), None) or (tutte[0] if tutte and mac.altrove() else None)
    if not f:
        raise _errore(f"Non trovo la finestra {f'di «{nome}»' if nome else 'davanti'}. Finestre aperte:\n" + "\n".join(f"- {x['titolo'][:90]}" for x in tutte[:20]))
    return metti(f, dove, a)
