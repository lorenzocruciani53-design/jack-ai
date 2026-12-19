"""Jack ricopia una foto in Paint col mouse, come un pittore: colore per colore, riga per riga.

Due parti:
- pianifica(): dalla foto al «piano» del disegno. La foto si adatta alla tela, si riduce a una griglia
  grande quanto la punta della matita e si riduce a pochi colori (piu' dettaglio = piu' colori e righe
  piu' fitte). Per ogni colore, ogni riga diventa una serie di tratti orizzontali. Non tocca niente:
  le prove la usano col Paint finto (rendi() fa vedere il risultato senza mouse).
- disegna(): gira SUL PC (azione «schermo_disegna», da app/pc_schermo.py). Porta davanti Paint (lo apre
  se serve), trova la tela bianca guardando lo schermo, prende la matita, misura quanto e' grossa la punta
  con un tratto di prova (poi annullato), e per ogni colore lo imposta con «Modifica colori» (scrivendo il
  codice esadecimale), controlla sullo schermo che il colore sia giusto e passa i tratti col mouse.
  «Ferma Jack», Esc o il mouse nell'angolo lo fermano; se l'utente prende il mouse, Jack aspetta.

Solo Windows (Paint). Serve Pillow (c'e' dentro Jack.exe), il resto e' libreria standard.
"""
from __future__ import annotations

import base64
import io
import os
import re
import subprocess
import time

WINDOWS = os.name == "nt"

# dettaglio -> (colori, righe massime del disegno, ammorbidisci, tratti massimi). «alto» e' quasi identico alla
# foto (prove del 19/12 su Monna Lisa: 64 colori senza ammorbidire battono 128 colori ammorbiditi, con meno cambi
# di colore); oltre MAX_TRATTI si rimpicciolisce il disegno, cosi' resta di pochi minuti. Nelle foto piene di cose
# (citta' di notte, folla, ringhiere) rimpicciolire perde i particolari: «massimo» usa tutta la tela con la punta
# piu' fine e 96 colori, quasi identica anche ingrandendo, ma ci mette da mezz'ora a due ore (solo se l'utente lo chiede).
DETTAGLI = {"basso": (20, 150, True, 40000), "medio": (40, 260, True, 40000), "alto": (64, 400, False, 40000),
            "massimo": (96, 1000, False, 900000)}
PREDEFINITO = "alto"
PUNTA = {"basso": 5, "medio": 3, "alto": 2, "massimo": 1}   # spessore della matita che si cerca in Paint
BIANCO = 246          # piu' chiaro di cosi' e' gia' il bianco della tela: non si passa
MAX_TRATTI = 40000    # per i livelli normali (vedi sopra)


class ErroreDisegno(Exception):
    pass


# ------------------------------------------------------------------ dalla foto al piano

def apri_foto(dati) -> "Image.Image":
    from PIL import Image, ImageOps
    if isinstance(dati, str):
        dati = base64.b64decode(dati.split(",", 1)[-1])
    try:
        img = Image.open(io.BytesIO(dati))
        img = ImageOps.exif_transpose(img)
    except Exception as exc:  # noqa: BLE001
        raise ErroreDisegno("La foto non si apre: mandala di nuovo (jpg o png).") from exc
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        fondo = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(fondo, img)
    return img.convert("RGB")


def pianifica(img, larghezza: int, altezza: int, passo: int = 2, dettaglio: str = PREDEFINITO) -> dict:
    """Il piano per una tela di larghezza x altezza pixel con una punta grossa «passo» pixel.
    Ritorna {"w", "h", "passo", "strati": [{"colore": "#RRGGBB", "tratti": [[x0, x1, y], ...]}], "tratti"}:
    coordinate in pixel dentro la tela (y = centro della riga), da passare con la punta di quello spessore."""
    from PIL import Image, ImageFilter
    colori, righe_max, liscia, tratti_max = DETTAGLI.get(dettaglio, DETTAGLI[PREDEFINITO])
    passo = max(1, int(passo))
    larghezza, altezza = max(10, int(larghezza)), max(10, int(altezza))
    # La foto dentro la tela, senza deformarla.
    scala = min(larghezza / img.width, altezza / img.height)
    w, h = max(1, int(img.width * scala)), max(1, int(img.height * scala))
    # Abbastanza righe per il dettaglio, ma non di piu' (con una punta fine il disegno si fa piu' piccolo).
    righe = min(h // passo, righe_max)
    while True:
        colonne = max(1, round(righe * w / h))
        griglia = img.resize((colonne, max(1, righe)), Image.LANCZOS)
        if liscia:
            griglia = griglia.filter(ImageFilter.SMOOTH)
        poca = griglia.quantize(colors=colori, method=Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE)
        if liscia:
            poca = poca.filter(ImageFilter.ModeFilter(3))  # niente puntini isolati: meno tratti, stesso aspetto
        tavolozza = poca.getpalette()[:3 * colori]
        pixel = poca.load()
        per_colore: dict[int, list] = {}
        for y in range(poca.height):
            x = 0
            while x < poca.width:
                c = pixel[x, y]
                fine = x
                while fine + 1 < poca.width and pixel[fine + 1, y] == c:
                    fine += 1
                per_colore.setdefault(c, []).append([x, fine, y])
                x = fine + 1
        totale = sum(len(v) for k, v in per_colore.items() if min(tavolozza[3 * k:3 * k + 3]) < BIANCO)
        if totale <= tratti_max or righe <= 40:
            break
        righe = int(righe * 0.85)
    # Dalla griglia ai pixel della tela: ogni cella e' grande «passo»; il disegno sta al centro della tela.
    cella = passo
    dw, dh = poca.width * cella, poca.height * cella
    ox, oy = (larghezza - dw) // 2, (altezza - dh) // 2
    strati = []
    for k, tratti in sorted(per_colore.items(), key=lambda kv: -len(kv[1])):
        r, g, b = tavolozza[3 * k:3 * k + 3]
        if min(r, g, b) >= BIANCO:
            continue
        strati.append({"colore": "#%02X%02X%02X" % (r, g, b),
                       "tratti": [[ox + x0 * cella, ox + x1 * cella + cella - 1, oy + y * cella + cella // 2]
                                  for x0, x1, y in tratti]})
    return {"w": larghezza, "h": altezza, "passo": passo, "disegno": [ox, oy, dw, dh],
            "strati": strati, "tratti": sum(len(s["tratti"]) for s in strati)}


def rendi(piano: dict) -> "Image.Image":
    """Come viene il disegno, senza mouse (per le prove e per controllare il piano)."""
    from PIL import Image, ImageDraw
    tela = Image.new("RGB", (piano["w"], piano["h"]), "white")
    d = ImageDraw.Draw(tela)
    p = piano["passo"]
    for s in piano["strati"]:
        for x0, x1, y in s["tratti"]:
            d.rectangle((x0, y - p // 2, x1, y - p // 2 + p - 1), fill=s["colore"])
    return tela


def durata_stimata(piano: dict) -> int:
    """Secondi, piu' o meno: ogni tratto qualche millesimo, ogni colore un paio di secondi."""
    return int(piano["tratti"] * 0.017 + len(piano["strati"]) * 2.2 + 8)


# ------------------------------------------------------------------ Paint vero (solo sul PC)

def _user32():
    import ctypes
    u = ctypes.windll.user32
    u.SetProcessDPIAware()
    return u


_SCHERMO_VERO: list = []   # larghezza e altezza dello schermo principale (per i movimenti «assoluti»)


def _muovi(u, x: int, y: int, tasto: int = 0) -> None:
    """Un movimento vero del mouse (come una persona), eventualmente col tasto giu' o su: Paint segue i
    movimenti, non i salti del cursore (con SetCursorPos il primo tratto restava un puntino)."""
    if not _SCHERMO_VERO:
        _SCHERMO_VERO[:] = [u.GetSystemMetrics(0), u.GetSystemMetrics(1)]
    w, h = _SCHERMO_VERO
    u.mouse_event(0x8000 | 0x0001 | tasto, int(x * 65535 / max(1, w - 1)), int(y * 65535 / max(1, h - 1)), 0, 0)


_PAINT: dict = {"hwnd": 0, "processo": 0}  # la finestra di Paint su cui si disegna: mai mouse o tasti altrove


def _radice(u, x: int, y: int) -> int:
    import ctypes
    from ctypes import wintypes
    u.WindowFromPoint.argtypes = [wintypes.POINT]
    u.WindowFromPoint.restype = wintypes.HWND
    u.GetAncestor.restype = wintypes.HWND
    h = u.WindowFromPoint(wintypes.POINT(int(x), int(y)))
    return int(u.GetAncestor(h, 2) or 0) if h else 0  # GA_ROOT


def _processo(u, h: int) -> int:
    import ctypes
    from ctypes import wintypes
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(pid))
    return int(pid.value)


def _guardia(u, x: int | None = None, y: int | None = None) -> None:
    """Prima di ogni tratto, clic o tasto: Paint e' davanti e (se c'e' un punto) sotto il mouse c'e' Paint?
    Se no e l'utente ha usato il PC, ci si ferma; se una finestra e' passata davanti da sola, si rimette davanti
    Paint una volta. (Prova del 19/12: un'altra finestra e' venuta davanti e il codice del colore e' finito
    scritto nella casella di un'altra app.)"""
    from . import mano
    hwnd = _PAINT["hwnd"]
    if not hwnd:
        return

    def di_paint(h: int) -> bool:  # la finestra di Paint o una sua (il dialogo dei colori)
        return bool(h) and (h == hwnd or _processo(u, h) == _PAINT["processo"])

    def a_posto() -> bool:
        if not di_paint(int(u.GetForegroundWindow() or 0)):
            return False
        return x is None or di_paint(_radice(u, x, y))

    if a_posto():
        return
    if mano.toccato():
        raise ErroreDisegno("Hai usato il PC e Paint non e' piu' davanti: mi sono fermato per non disegnare o "
                            "scrivere in un'altra finestra.")
    from . import pc_schermo
    pc_schermo._metti_davanti(hwnd)
    time.sleep(0.5)
    if not a_posto():
        raise ErroreDisegno("Un'altra finestra e' passata davanti a Paint e non riesco a rimettere Paint davanti: "
                            "mi sono fermato per non disegnare o scrivere altrove.")


def _segna_mio() -> None:
    from . import mano
    mano.mio()


def _tratto(u, x0: int, y: int, x1: int) -> None:
    """Un tratto orizzontale: giu' in (x0, y), fino a (x1, y), su. Paint unisce i punti con una linea."""
    _muovi(u, x0, y)
    _muovi(u, x0, y, 0x0002)          # sinistro giu'
    if x1 != x0:
        _muovi(u, (x0 + x1) // 2, y)
        _muovi(u, x1, y)
    _muovi(u, x1, y, 0x0004)          # sinistro su
    _segna_mio()


def _trova_tela(img, finestra: tuple | None = None) -> tuple[int, int, int, int]:
    """Il rettangolo bianco piu' grande dello schermo (dentro la finestra di Paint): la tela.
    Si cerca su una copia piccola (1 pixel ogni 4) e poi si stringe di un margine."""
    passo = 4
    piccola = img.reduce(passo)
    w, h = piccola.size
    px = piccola.load()
    x_min, y_min, x_max, y_max = 0, 0, w, h
    if finestra:
        x_min, y_min = max(0, finestra[0] // passo), max(0, finestra[1] // passo)
        x_max, y_max = min(w, finestra[2] // passo), min(h, finestra[3] // passo)
    altezze = [0] * w
    migliore = (0, 0, 0, 0, 0)  # area, x, y, larghezza, altezza
    for y in range(y_min, y_max):
        for x in range(x_min, x_max):
            r, g, b = px[x, y]
            altezze[x] = altezze[x] + 1 if (r > 248 and g > 248 and b > 248) else 0
        # rettangolo piu' grande nell'istogramma di questa riga
        pila: list[int] = []
        for x in range(x_min, x_max + 1):
            a = altezze[x] if x < x_max else 0
            while pila and altezze[pila[-1]] >= a:
                alt = altezze[pila.pop()]
                sinistra = pila[-1] + 1 if pila else x_min
                area = alt * (x - sinistra)
                if area > migliore[0]:
                    migliore = (area, sinistra, y - alt + 1, x - sinistra, alt)
            pila.append(x)
    _, x, y, lw, lh = migliore
    margine = 3
    return (x * passo + margine, y * passo + margine, lw * passo - 2 * margine, lh * passo - 2 * margine)


def _elementi_paint() -> list[dict]:
    from . import elementi
    return elementi._interroga().get("elementi") or []


def _clicca(u, x: int, y: int, attesa: float = 0.35) -> None:
    _guardia(u, x, y)
    u.SetCursorPos(x, y)
    u.mouse_event(0x0002, 0, 0, 0, 0)
    u.mouse_event(0x0004, 0, 0, 0, 0)
    _segna_mio()
    time.sleep(attesa)


def _trova(el: list[dict], nomi: str, tipi: tuple = ()) -> dict | None:
    giusto = re.compile(nomi, re.I)
    for e in el:
        if giusto.search(e.get("n") or "") and (not tipi or e.get("t") in tipi):
            return e
    return None


def _porta_davanti_paint(u) -> None:
    from . import pc_schermo
    titolo = pc_schermo.finestra_davanti()
    if re.search(r"\bpaint\b", titolo, re.I):
        return
    try:
        pc_schermo.finestre({"porta_davanti": "Paint"})
        time.sleep(0.6)
    except Exception:  # noqa: BLE001 - nessuna finestra di Paint: si apre
        pass
    if re.search(r"\bpaint\b", pc_schermo.finestra_davanti(), re.I):
        return
    if not _apri_paint():
        raise ErroreDisegno(NON_INSTALLATO)
    for _ in range(60):
        time.sleep(0.25)
        if re.search(r"\bpaint\b", pc_schermo.finestra_davanti(), re.I):
            time.sleep(1.2)  # che finisca di disegnarsi
            break
    else:
        raise ErroreDisegno("Paint non si apre su questo PC.")


# Su alcuni Windows 11 Paint non c'e' (tolto o mai installato): si installa gratis dal Microsoft Store.
NON_INSTALLATO = ("Su questo PC Paint non e' installato. Si installa gratis dal Microsoft Store (cerca «Paint»), "
                  "oppure col comando: winget install --id 9PCFS5B6T72H --source msstore --accept-package-agreements "
                  "--accept-source-agreements. Chiedi all'utente se vuole che lo installi (con pc_comando) e poi riprova.")


def paint_installato() -> bool:
    """Paint classico (System32), l'alias del Paint dello Store o il pacchetto dello Store."""
    import shutil
    if shutil.which("mspaint") or os.path.exists(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                                                "System32", "mspaint.exe")):
        return True
    alias = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps", "mspaint.exe")
    return os.path.exists(alias) or _pacchetto_paint() != ""


def _pacchetto_paint() -> str:
    """Il nome del pacchetto del Paint dello Store (es. Microsoft.Paint_8wekyb3d8bbwe), se c'e'."""
    try:
        uscita = subprocess.run(["powershell", "-NoProfile", "-Command",
                                 "(Get-AppxPackage Microsoft.Paint).PackageFamilyName"],
                                capture_output=True, text=True, timeout=20,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return uscita.stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def _apri_paint() -> bool:
    """Apre Paint come lo apre Windows: classico, alias dello Store o pacchetto dello Store."""
    if not paint_installato():
        return False
    pacchetto = _pacchetto_paint()
    try:
        if pacchetto:
            subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{pacchetto}!App"], close_fds=True)  # noqa: S603,S607
        else:
            os.startfile("mspaint")  # noqa: S606 - risolve anche l'alias dello Store
        return True
    except OSError:
        return False


def _ingrandisci(u) -> None:
    hwnd = u.GetForegroundWindow()
    u.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
    time.sleep(0.6)


def _prepara_paint(u, spessore_voluto: int = 0) -> dict:
    """Matita, spessore e dove stanno «Modifica colori» e «Colore 1»: letti UNA volta, con Paint senza finestre
    aperte sopra. (Prova sul Paint di Windows 11 del 19/12: leggere i pulsanti mentre e' aperta «Modifica colori»
    blocca Paint, quindi dopo si lavora solo con le posizioni lette qui.)"""
    el = _elementi_paint()
    matita = _trova(el, r"^(matita|pencil)$", ("Button", "RadioButton", "ListItem", "SplitButton"))
    if not matita:
        raise ErroreDisegno("In Paint non trovo la matita.")
    _clicca(u, matita["x"], matita["y"], 0.5)
    el = _elementi_paint()
    colori = _trova(el, r"^(modifica colori|edit colou?rs)")
    colore1 = _trova(el, r"^(colore 1|color 1)")
    if not colori:
        raise ErroreDisegno("In Paint non trovo «Modifica colori».")
    return {"colori": colori, "colore1": colore1}


def _spessore(px: int) -> None:
    """Il cursore «Dimensioni» della matita (Paint di Windows 11: valore 0 = 1 px, 1 = 2 px...). Best effort:
    lo spessore vero lo dice poi _misura_punta."""
    try:
        from . import elementi
        U, auto, uu = elementi._uia()
        radice = auto.ElementFromHandle(uu.GetForegroundWindow())
        cursori = radice.FindAll(U.TreeScope_Descendants,
                                 auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_SliderControlTypeId))
        for i in range(cursori.Length):
            c = cursori.GetElement(i)
            if re.match(r"(?i)^(dimension|size|spessore)", c.CurrentName or ""):
                valore = c.GetCurrentPattern(U.UIA_RangeValuePatternId).QueryInterface(U.IUIAutomationRangeValuePattern)
                valore.SetValue(max(valore.CurrentMinimum, min(valore.CurrentMaximum, px - 1)))
                time.sleep(0.3)
                return
    except Exception:  # noqa: BLE001 - versioni di Paint senza cursore: si usa lo spessore che c'e'
        pass


def _tasto(nome: str) -> None:
    import ctypes
    codici = {"esc": 0x1B, "invio": 0x0D, "tab": 0x09, "ctrl": 0x11, "a": 0x41, "z": 0x5A}
    _guardia(ctypes.windll.user32)
    k = ctypes.windll.user32.keybd_event
    if nome == "ctrl+a" or nome == "ctrl+z":
        k(codici["ctrl"], 0, 0, 0)
        k(codici[nome[-1]], 0, 0, 0)
        k(codici[nome[-1]], 0, 2, 0)
        k(codici["ctrl"], 0, 2, 0)
    else:
        k(codici[nome], 0, 0, 0)
        k(codici[nome], 0, 2, 0)
    _segna_mio()
    time.sleep(0.12)


def _scrivi(testo: str) -> None:
    import ctypes
    import pyautogui
    _guardia(ctypes.windll.user32)
    pyautogui.write(testo, interval=0.01)
    _segna_mio()


def _schermo():
    from . import pc_schermo
    img, (sx, sy, _, _) = pc_schermo._cattura()
    return img, sx, sy


def _misura_punta(u, tela: tuple, sx: int, sy: int) -> int:
    """Un trattino di prova in un angolo della tela: quanto e' alto e' lo spessore della punta. Poi si annulla."""
    x, y, w, h = tela
    px0, py = sx + x + w - 80, sy + y + h - 40
    _tratto(u, px0, py, px0 + 50)
    time.sleep(0.4)
    img, _, _ = _schermo()
    alti = 0
    for colonna in (10, 25, 40):  # piu' colonne: una linea sottile chiara non sfugge
        n = 0
        for dy in range(-30, 31):
            r, g, b = img.getpixel((px0 - sx + colonna, py - sy + dy))
            if min(r, g, b) < 235:
                n += 1
        alti = max(alti, n)
    _tasto("ctrl+z")
    time.sleep(0.4)
    if alti == 0:
        raise ErroreDisegno("Il tratto di prova non si vede: in Paint scegli la matita e riprova.")
    return max(1, min(alti, 30))


# Il dialogo «Modifica colori» del Paint di Windows 11 sta al centro della finestra: dal centro, in punti dello
# schermo a 100% (si moltiplica per la scala del monitor), la casella col codice esadecimale e il pulsante OK.
# Misurati il 19/12/2026 (Paint 11.2609, schermo al 125%).
_CASELLA_HEX = (117.6, -241.6)
_PULSANTE_OK = (-156.8, 283.2)


def _imposta_colore(u, colore: str, posti: dict) -> None:
    """«Modifica colori» > codice esadecimale > OK, senza leggere niente dentro il dialogo (bloccherebbe Paint):
    il dialogo si trova col «cosa c'e' in questo punto» al centro della finestra, il resto per posizione.
    Poi si controlla sul campione «Colore 1» che il colore sia quello giusto."""
    import ctypes
    from ctypes import wintypes
    from . import elementi
    bottone = posti["colori"]
    for prova in range(2):
        _clicca(u, bottone["x"], bottone["y"], 0.9 + prova * 0.6)
        hwnd = u.GetForegroundWindow()
        rett = wintypes.RECT()
        u.GetWindowRect(hwnd, ctypes.byref(rett))
        try:
            _, auto, _ = elementi._uia()
            riquadro = auto.ElementFromPoint(wintypes.POINT((rett.left + rett.right) // 2, (rett.top + rett.bottom) // 2))
            b = riquadro.CurrentBoundingRectangle
            cx, cy = (b.left + b.right) / 2, (b.top + b.bottom) / 2
        except Exception:  # noqa: BLE001
            cx, cy = (rett.left + rett.right) / 2, (rett.top + rett.bottom) / 2
        try:
            scala = u.GetDpiForWindow(hwnd) / 96
        except Exception:  # noqa: BLE001
            scala = 1.0
        _clicca(u, round(cx + _CASELLA_HEX[0] * scala), round(cy + _CASELLA_HEX[1] * scala), 0.25)
        _tasto("ctrl+a")
        _scrivi(colore.lstrip("#"))
        _tasto("tab")
        time.sleep(0.15)
        _clicca(u, round(cx + _PULSANTE_OK[0] * scala), round(cy + _PULSANTE_OK[1] * scala), 0.45)
        campione = posti.get("colore1")
        if not campione:
            return
        visto, sx, sy = _schermo()
        if _vicino(visto.getpixel((campione["x"] - sx, campione["y"] - sy)), colore, 4):
            return
        _tasto("esc")  # se il dialogo e' rimasto aperto
        time.sleep(0.4)
    raise ErroreDisegno(f"Paint non prende il colore {colore}: la finestra «Modifica colori» di questa versione di "
                        "Paint e' diversa da quella che conosco.")


def _vicino(a: tuple, colore: str, tolleranza: int = 14) -> bool:
    b = [int(colore[i:i + 2], 16) for i in (1, 3, 5)]
    return all(abs(x - y) <= tolleranza for x, y in zip(a, b))


def disegna(a: dict, avanza=None) -> str:
    """Azione «schermo_disegna»: ricopia la foto (a["immagine"], base64) nella tela di Paint."""
    if not WINDOWS:
        raise ErroreDisegno("Disegnare in Paint si puo' solo su un PC Windows.")
    from . import cornice, mano
    avanza = avanza or (lambda frase: None)
    foto = apri_foto(str(a.get("immagine") or ""))
    dettaglio = str(a.get("dettaglio") or PREDEFINITO).lower()
    if dettaglio not in DETTAGLI:
        dettaglio = PREDEFINITO
    u = _user32()
    mano.prima_di_agire()
    avanza("Apro Paint")
    _PAINT["hwnd"] = 0
    _porta_davanti_paint(u)
    _ingrandisci(u)
    _PAINT["hwnd"] = int(u.GetForegroundWindow() or 0)
    _PAINT["processo"] = _processo(u, _PAINT["hwnd"])
    try:
        return _disegna_in_paint(u, foto, dettaglio, avanza)
    finally:
        _PAINT["hwnd"] = 0


def _disegna_in_paint(u, foto, dettaglio: str, avanza) -> str:
    from . import cornice, mano
    posti = _prepara_paint(u, PUNTA[dettaglio])
    # La tela PRIMA dello spessore: cambiandolo, Paint mostra per un attimo la punta al centro della tela, e la
    # tela sembrava meta' (prova del 19/12).
    img, sx, sy = _schermo()
    tela = _trova_tela(img)
    if tela[2] < 150 or tela[3] < 150:
        raise ErroreDisegno("Non trovo una tela bianca abbastanza grande in Paint: crea un foglio nuovo (ctrl+n) "
                            "o ingrandisci l'immagine, poi riprova.")
    _spessore(PUNTA[dettaglio])
    time.sleep(1.0)  # che sparisca l'anteprima della punta
    passo = _misura_punta(u, tela, sx, sy)
    piano = pianifica(foto, tela[2], tela[3], passo, dettaglio)
    ox, oy = sx + tela[0], sy + tela[1]
    inizio = time.time()
    fatti = 0
    tutti = piano["tratti"]
    try:
        for i, strato in enumerate(piano["strati"], 1):
            if cornice.fermato():
                raise _Fermato(fatti, tutti)
            avanza(f"Colore {i} di {len(piano['strati'])} ({strato['colore']}), {int(100 * fatti / max(1, tutti))}% fatto")
            _imposta_colore(u, strato["colore"], posti)
            for n, (x0, x1, y) in enumerate(strato["tratti"]):
                if mano.toccato():  # l'utente ha preso il mouse: si lascia il tasto e si aspetta che lo lasci
                    u.mouse_event(0x0004, 0, 0, 0, 0)
                    mano.aspetta(preso=True)
                    if cornice.fermato():
                        raise _Fermato(fatti, tutti)
                _guardia(u, ox + x0, oy + y)
                _tratto(u, ox + x0, oy + y, ox + x1)
                fatti += 1
                if n == 0:
                    time.sleep(0.12)  # il primo tratto di un colore: si controlla che sia quello giusto
                    visto, _, _ = _schermo()
                    punto = visto.getpixel((ox - sx + (x0 + x1) // 2, oy - sy + y))
                    if not _vicino(punto, strato["colore"], 30):
                        raise ErroreDisegno(f"Paint non prende il colore {strato['colore']} (sullo schermo c'e' "
                                            f"RGB{punto}): mi fermo al colore {i}.")
                if n % 150 == 149:
                    time.sleep(0.02)  # Paint respira
                    if cornice.fermato():
                        raise _Fermato(fatti, tutti)
    except ErroreDisegno as exc:
        raise ErroreDisegno(f"{exc} Il disegno e' fatto al {int(100 * fatti / max(1, tutti))}%.") from exc
    # Paint disegna con un po' di ritardo rispetto al mouse: si aspetta che anche l'ultimo tratto sia sulla tela
    # (prova del 19/12: la foto finale scattata subito non aveva ancora gli ultimi 19 tratti).
    if piano["strati"] and piano["strati"][-1]["tratti"]:
        x0, x1, y = piano["strati"][-1]["tratti"][-1]
        fine = time.time() + 15
        while time.time() < fine:
            visto, _, _ = _schermo()
            if _vicino(visto.getpixel((ox - sx + (x0 + x1) // 2, oy - sy + y)), piano["strati"][-1]["colore"], 30):
                break
            time.sleep(0.5)
    secondi = int(time.time() - inizio)
    return (f"Disegno finito in Paint: {len(piano['strati'])} colori, {tutti} tratti col mouse, punta di {passo} px, "
            f"in {secondi // 60} min {secondi % 60} s. Il disegno e' {piano['disegno'][2]}x{piano['disegno'][3]} px al "
            "centro della tela. Non e' stato salvato: se l'utente lo vuole, ctrl+s.")


class _Fermato(Exception):
    def __init__(self, fatti: int = 0, tutti: int = 0):
        super().__init__(f"{fatti}/{tutti}")
        self.fatti, self.tutti = fatti, tutti


def trascina(a: dict) -> str:
    """Azione «schermo_trascina»: tieni premuto e passa per i punti (coordinate di Jack, come pc_clicca)."""
    from . import mano, pc_schermo
    punti = a.get("punti") or []
    if not isinstance(punti, list) or len(punti) < 2:
        raise ErroreDisegno("Servono almeno due punti [[x, y], [x, y], ...].")
    reali = [pc_schermo._punto_jack(p[0], p[1]) for p in punti[:400]]
    pg = pc_schermo._pg()
    mano.prima_di_agire()
    pg.PAUSE = 0
    mano.muovi(*reali[0], 0.3)
    pg.mouseDown(*reali[0], button=pc_schermo._bottone(a.get("tasto")))
    try:
        for x, y in reali[1:]:
            pg.moveTo(x, y, duration=0.01)
            mano.mio()
    finally:
        pg.mouseUp(button=pc_schermo._bottone(a.get("tasto")))
        mano.mio()
        pg.PAUSE = 0.06
    return f"Trascinato il mouse per {len(reali)} punti, da ({punti[0][0]}, {punti[0][1]}) a ({punti[-1][0]}, {punti[-1][1]})."
