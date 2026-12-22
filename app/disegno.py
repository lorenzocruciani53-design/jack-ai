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
# Prova del 19/12 sui tramonti: con 64 colori il cielo fa gradini; 96 li ammorbidisce con pochi tratti in piu'
# (la retinatura li toglie del tutto ma triplica i tratti: non conviene).
DETTAGLI = {"basso": (24, 150, True, 40000), "medio": (48, 260, True, 40000), "alto": (96, 400, False, 45000),
            "massimo": (128, 1000, False, 900000)}
PREDEFINITO = "alto"
PUNTA = {"basso": 5, "medio": 3, "alto": 2, "massimo": 1}   # spessore della matita che si cerca in Paint
BIANCO = 246          # piu' chiaro di cosi' e' gia' il bianco della tela: non si passa
MAX_TRATTI = 40000    # per i livelli normali (vedi sopra)


class ErroreDisegno(Exception):
    pass


# La foto del disegno finito (JPEG in base64, ritagliata dallo schermo): va in chat, cosi' l'utente lo vede anche
# da lontano (21/12: lontano da casa chiedeva «mandamelo» e Jack rifaceva il disegno da capo).
ULTIMA = {"foto": ""}


def _foto_disegno(img, sx: int, sy: int, ox: int, oy: int, disegno) -> str:
    dx, dy, dw, dh = disegno
    l, t = max(0, ox - sx + dx), max(0, oy - sy + dy)
    pezzo = img.crop((l, t, min(img.width, l + dw), min(img.height, t + dh))).convert("RGB")
    buf = io.BytesIO()
    pezzo.save(buf, "JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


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


def quante_frecce(tratti: int) -> int:
    """Quante frecce aiutanti si vedono: dipende dal lavoro (pochi tratti, poche frecce; un quadro grande, fino a 12)."""
    return max(1, min(12, round((max(0, tratti) / 250) ** 0.5)))


def a_turno(tratti: list, zone: int, alto: int) -> list:
    """I tratti di un colore divisi in «zone» fasce orizzontali e presi a turno, una fascia dopo l'altra: ogni freccia
    lavora sulla sua parte e si vedono avanzare tutte insieme. Ritorna [(zona, tratto), ...]; il primo tratto resta
    il primo (serve a controllare il colore)."""
    if zone <= 1 or len(tratti) < 2:
        return [(0, t) for t in tratti]
    fasce: list[list] = [[] for _ in range(zone)]
    for t in tratti:
        fasce[min(zone - 1, max(0, t[2] * zone // max(1, alto)))].append(t)
    primo = tratti[0]
    ordine = []
    indici = [0] * zone
    while len(ordine) < len(tratti):
        for z in range(zone):
            if indici[z] < len(fasce[z]):
                ordine.append((z, fasce[z][indici[z]]))
                indici[z] += 1
    i = next(k for k, (_, t) in enumerate(ordine) if t is primo)
    ordine.insert(0, ordine.pop(i))
    return ordine


def ingrossa(tratti: list, passo: int, nuovo: int) -> list:
    """«Fai veloce»: i tratti di un colore rifatti per un pennello di «nuovo» pixel invece di «passo». Le righe vicine
    diventano una sola (al centro della fascia) e i pezzi che si toccano si uniscono: molti meno tratti, qualche
    bordo meno preciso."""
    k = max(1, round(nuovo / max(1, passo)))
    if k <= 1:
        return [list(t) for t in tratti]
    altezza = k * passo
    per_fascia: dict[int, list] = {}
    for x0, x1, y in tratti:
        per_fascia.setdefault(y // altezza, []).append((x0, x1))
    nuovi = []
    for fascia in sorted(per_fascia):
        y = fascia * altezza + altezza // 2
        pezzi = sorted(per_fascia[fascia])
        a, b = pezzi[0]
        for x0, x1 in pezzi[1:]:
            if x0 <= b + nuovo:  # si toccano (o quasi): un tratto solo
                b = max(b, x1)
            else:
                nuovi.append([a, b, y])
                a, b = x0, x1
        nuovi.append([a, b, y])
    return nuovi


def durata_stimata(piano: dict) -> int:
    """Secondi, piu' o meno: ogni tratto qualche millesimo, ogni colore un paio di secondi."""
    return int(piano["tratti"] * 0.017 + len(piano["strati"]) * 2.2 + 8)


# ------------------------------------------------------------------ Paint vero (solo sul PC)

def _user32():
    import ctypes
    u = ctypes.windll.user32
    u.SetProcessDPIAware()
    return u


_SCHERMO_VERO: list = []   # sinistra, alto, larghezza e altezza di tutti gli schermi insieme (per i movimenti «assoluti»)


def _muovi(u, x: int, y: int, tasto: int = 0) -> None:
    """Un movimento vero del mouse (come una persona), eventualmente col tasto giu' o su: Paint segue i
    movimenti, non i salti del cursore (con SetCursorPos il primo tratto restava un puntino)."""
    if not _SCHERMO_VERO:
        _SCHERMO_VERO[:] = [u.GetSystemMetrics(n) for n in (76, 77, 78, 79)]  # SM_XVIRTUALSCREEN...
    x0, y0, w, h = _SCHERMO_VERO
    # 0x4000 = VIRTUALDESK: le coordinate contano tutti gli schermi (Paint puo' essere sul secondo).
    u.mouse_event(0x8000 | 0x4000 | 0x0001 | tasto, int((x - x0) * 65535 / max(1, w - 1)),
                  int((y - y0) * 65535 / max(1, h - 1)), 0, 0)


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
    # Un avviso di Windows (o un'altra finestra comparsa da sola) copre Paint: si aspetta che se ne vada, rimettendo
    # davanti Paint ogni tanto, fino a un minuto. Se e' l'utente ad aver cambiato finestra, ci si ferma.
    from . import cornice, pc_schermo
    fine = time.time() + 60
    rimesso = 0.0
    while time.time() < fine:
        if mano.toccato() and not di_paint(int(u.GetForegroundWindow() or 0)):
            raise ErroreDisegno("Hai usato il PC e Paint non è più davanti: mi sono fermato per non disegnare o "
                                "scrivere in un'altra finestra.")
        if cornice.fermato():
            raise _Fermato()
        if not di_paint(int(u.GetForegroundWindow() or 0)) and time.time() - rimesso > 8:
            pc_schermo._metti_davanti(hwnd)
            _segna_mio()
            rimesso = time.time()
        time.sleep(0.5)
        if a_posto():
            time.sleep(0.2)
            return
    raise ErroreDisegno("Da un minuto una finestra o un avviso resta sopra Paint: mi sono fermato per non disegnare o "
                        "scrivere altrove. Chiudilo e chiedimi di continuare.")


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


def _bordi_tela(img, tela: tuple) -> tuple[int, int, int, int]:
    """I bordi esatti (sinistra, alto, destra, basso, inclusi) della tela bianca, dal suo centro verso fuori."""
    px = img.load()
    w, h = img.size
    cx, cy = tela[0] + tela[2] // 2, tela[1] + tela[3] // 2

    def bianco(x, y):
        return 0 <= x < w and 0 <= y < h and min(px[x, y][:3]) > 248

    sx, dx, su, giu = cx, cx, cy, cy
    while bianco(dx + 1, cy):
        dx += 1
    while bianco(sx - 1, cy):
        sx -= 1
    while bianco(cx, giu + 1):
        giu += 1
    while bianco(cx, su - 1):
        su -= 1
    return sx, su, dx, giu


def _spazio_tela(u) -> tuple[int, int, float]:
    """Larghezza e altezza massime della tela perche' si veda tutta (a 100%), e la scala dello schermo."""
    try:
        scala = u.GetDpiForWindow(_PAINT["hwnd"] or u.GetForegroundWindow()) / 96
    except Exception:  # noqa: BLE001
        scala = 1.0
    wl, wt, wr, wb = _centro_finestra(u)
    bordo = round(8 * scala) if u.IsZoomed(u.GetForegroundWindow()) else 0  # le finestre ingrandite sbordano
    wl, wt, wr, wb = wl + bordo, wt + bordo, wr - bordo, wb - bordo
    img, sx, sy = _schermo()
    l, t, r, b = _bordi_tela(img, _trova_tela(img))
    cx, cy = sx + (l + r) // 2, sy + (b + t) // 2
    # Lo spazio intorno al centro della tela: a sinistra i cursori di Paint, in alto i comandi, in basso la barra
    # (con un margine: una tela che sfiora la barra fa comparire le barre di scorrimento).
    mezza_l = min(cx - (wl + 120 * scala), (wr - 40 * scala) - cx)
    mezza_a = min(cy - (wt + 190 * scala), (wb - 80 * scala) - cy)
    return max(200, int(2 * mezza_l)), max(200, int(2 * mezza_a)), scala


def _porta_tela(u, vl: int, va: int, scala: float) -> None:
    """La tela grande vl x va (pixel dello schermo, Paint al 100%): si trascina la sua maniglia in basso a destra
    (Paint poi la rimette al centro). Best effort: se qualcosa non torna, la tela resta com'e'."""
    wl, wt, wr, wb = _centro_finestra(u)
    maniglia = max(2, round(3.6 * scala))
    for _ in range(3):
        img, sx, sy = _schermo()
        l, t, r, b = _bordi_tela(img, _trova_tela(img))
        if abs(r - l + 1 - vl) <= 3 and abs(b - t + 1 - va) <= 3:
            return
        if min(img.getpixel((r + maniglia, b + maniglia))[:3]) < 200:
            return  # la maniglia non e' dove si aspetta: meglio non toccare
        mx, my = sx + r + maniglia, sy + b + maniglia
        # In un trascinamento l'angolo in alto a sinistra resta fermo: non si va oltre la finestra (poi Paint
        # ricentra la tela e si ripete).
        ax = min(sx + l + vl - 1 + maniglia, wr - 40 * scala)
        ay = min(sy + t + va - 1 + maniglia, wb - 60 * scala)
        _guardia(u, mx, my)
        _muovi(u, mx, my)
        time.sleep(0.15)
        _muovi(u, mx, my, 0x0002)
        time.sleep(0.15)
        for i in range(1, 21):
            _muovi(u, int(mx + (ax - mx) * i / 20), int(my + (ay - my) * i / 20))
            time.sleep(0.015)
        time.sleep(0.2)
        _muovi(u, int(ax), int(ay), 0x0004)
        _segna_mio()
        time.sleep(0.9)


def _adatta_tela(u, rapporto: float) -> None:
    """La tela con le proporzioni della foto e grande quanto lo spazio di Paint."""
    max_l, max_a, scala = _spazio_tela(u)
    if rapporto >= max_l / max_a:
        _porta_tela(u, max_l, int(max_l / rapporto), scala)
    else:
        _porta_tela(u, int(max_a * rapporto), max_a, scala)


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


def _finestre_paint(u) -> set:
    """Le finestre di Paint aperte adesso (processo mspaint.exe)."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    trovate: set = set()

    def guarda(h, _):
        if not u.IsWindowVisible(h) or u.GetWindowTextLengthW(h) == 0:
            return True
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        processo = k.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
        if processo:
            buf = ctypes.create_unicode_buffer(520)
            n = wintypes.DWORD(520)
            if k.QueryFullProcessImageNameW(processo, 0, buf, ctypes.byref(n)) and \
                    buf.value.lower().endswith("\\mspaint.exe"):
                trovate.add(int(h))
            k.CloseHandle(processo)
        return True

    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(guarda), 0)
    return trovate


def _paint_nuovo(u) -> int:
    """Un Paint nuovo, tutto per il disegno: non si tocca mai un foglio dove l'utente sta lavorando.
    Ritorna la finestra (gia' davanti)."""
    from . import pc_schermo
    prima = _finestre_paint(u)
    if not _apri_paint():
        raise ErroreDisegno(NON_INSTALLATO)
    for _ in range(80):
        time.sleep(0.25)
        nuove = _finestre_paint(u) - prima
        if nuove:
            hwnd = max(nuove)
            time.sleep(1.2)  # che finisca di disegnarsi
            if int(u.GetForegroundWindow() or 0) != hwnd:
                pc_schermo._metti_davanti(hwnd)
            return hwnd
    raise ErroreDisegno("Paint non si apre su questo PC.")


def _ingrandisci(u, hwnd: int) -> None:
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


# Dove stanno, nel dialogo «Modifica colori», la casella del codice (o Rosso/Verde/Blu) e OK: si cercano UNA volta
# per disegno guardando «cosa c'e' in questo punto» (ElementFromPoint) a cerchi dal centro della finestra, perche'
# leggere tutto il dialogo in una volta blocca Paint (prova del 19/12). Vale per ogni versione, lingua e scala dello
# schermo: i campi si riconoscono dal nome tecnico (HexTextBox, PrimaryButton...) o da quello scritto.
_DIALOGO: dict = {}


def _cosa_ce(auto, x: int, y: int):
    from ctypes import wintypes
    try:
        e = auto.ElementFromPoint(wintypes.POINT(int(x), int(y)))
        b = e.CurrentBoundingRectangle
        return ((e.CurrentAutomationId or "").lower(), (e.CurrentName or "").strip().lower(), e.CurrentControlType,
                ((b.left + b.right) // 2, (b.top + b.bottom) // 2))
    except Exception:  # noqa: BLE001
        return None


def _quale_campo(info) -> str:
    if not info:
        return ""
    aid, nome, tipo, _ = info
    if tipo == 50004:  # casella di testo
        if "hex" in aid or re.match(r"(hex|esadecimal|codice)", nome):
            return "hex"
        for chiave, ids, nomi in (("r", "red", r"(rosso|red|rot|rouge|rojo)$"), ("g", "green", r"(verde|green|gr[uü]n|vert)$"),
                                  ("b", "blue", r"(blu|blue|blau|bleu|azul)$")):
            if ids in aid or re.match(nomi, nome):
                return chiave
    if tipo == 50000 and (aid == "primarybutton" or nome in ("ok", "fine", "applica", "done")):
        return "ok"
    return ""


def _centro_finestra(u) -> tuple[int, int, int, int]:
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    u.GetWindowRect(u.GetForegroundWindow(), ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def _cerca_campi(u, auto) -> dict:
    """A cerchi dal centro della finestra, finche' non ci sono il codice (o R, G, B) e OK. Pochi secondi."""
    l, t, r, b = _centro_finestra(u)
    cx, cy = (l + r) // 2, (t + b) // 2
    passo = 14
    trovati: dict = {}
    raggio = 0
    while raggio < max(r - l, b - t):
        punti = [(cx, cy)] if raggio == 0 else (
            [(cx + dx, cy - raggio) for dx in range(-raggio, raggio + 1, passo)]
            + [(cx + dx, cy + raggio) for dx in range(-raggio, raggio + 1, passo)]
            + [(cx - raggio, cy + dy) for dy in range(-raggio + passo, raggio, passo)]
            + [(cx + raggio, cy + dy) for dy in range(-raggio + passo, raggio, passo)])
        for x, y in punti:
            if not (l + 5 < x < r - 5 and t + 5 < y < b - 5):
                continue
            info = _cosa_ce(auto, x, y)
            campo = _quale_campo(info)
            if campo and campo not in trovati:
                trovati[campo] = info[3]
            if "ok" in trovati and ("hex" in trovati or all(k in trovati for k in "rgb")):
                return {k: (v[0] - cx, v[1] - cy) for k, v in trovati.items()}
        raggio += passo
    return {}


def _imposta_colore(u, colore: str, posti: dict) -> None:
    """«Modifica colori» > codice esadecimale (o Rosso/Verde/Blu) > OK. Poi si controlla sul campione «Colore 1»."""
    from . import elementi
    _, auto, _ = elementi._uia()
    bottone = posti["colori"]
    # Con Paint appena aperto il primo colore e' lento (circa 14 secondi per trovare le caselle, prova del 21/12) e due
    # tentativi a volte non bastavano: il disegno della Vespa si e' fermato al colore 1. Ora quattro.
    for prova in range(4):
        _clicca(u, bottone["x"], bottone["y"], 0.15)
        l, t, r, b = _centro_finestra(u)
        cx, cy = (l + r) // 2, (t + b) // 2
        chiave = (r - l, b - t)
        campi = _DIALOGO.get(chiave)
        # Si aspetta che il dialogo sia aperto: la casella del codice (gia' trovata) risponde al suo nome.
        pronto = False
        fine = time.time() + 3
        while campi and time.time() < fine:
            primo = "hex" if "hex" in campi else "r"
            if _quale_campo(_cosa_ce(auto, cx + campi[primo][0], cy + campi[primo][1])) == primo:
                pronto = True
                break
            time.sleep(0.1)
        if not pronto:
            time.sleep(0.8)
            campi = _cerca_campi(u, auto)
            if not campi:
                _tasto("esc")
                time.sleep(0.4)
                continue
            _DIALOGO[chiave] = campi
        if "hex" in campi:
            _clicca(u, cx + campi["hex"][0], cy + campi["hex"][1], 0.12)
            _tasto("ctrl+a")
            _scrivi(colore.lstrip("#"))
            _tasto("tab")
        else:
            for k, v in zip("rgb", (int(colore[i:i + 2], 16) for i in (1, 3, 5))):
                _clicca(u, cx + campi[k][0], cy + campi[k][1], 0.1)
                _tasto("ctrl+a")
                _scrivi(str(v))
                _tasto("tab")
        time.sleep(0.1)
        _clicca(u, cx + campi["ok"][0], cy + campi["ok"][1], 0.2)
        campione = posti.get("colore1")
        if not campione:
            time.sleep(0.3)
            return
        fine = time.time() + (1.5 + prova)  # Paint lento: ogni tentativo aspetta un po' di piu'
        while time.time() < fine:
            visto, sx, sy = _schermo()
            if _vicino(visto.getpixel((campione["x"] - sx, campione["y"] - sy)), colore, 4):
                return
            time.sleep(0.15)
        if prova == 3 and int(u.GetForegroundWindow() or 0) == _PAINT["hwnd"]:
            return  # dialogo chiuso e Paint davanti: il controllo vero lo fa il primo tratto sulla tela
        _tasto("esc")  # se il dialogo e' rimasto aperto
        time.sleep(0.4)
        _DIALOGO.pop(chiave, None)
    raise ErroreDisegno(f"Paint non prende il colore {colore}: nella finestra «Modifica colori» non trovo dove "
                        "scrivere il colore.")


def _accelera(strati: list, passo: int, dettaglio: str) -> int:
    """«Fai veloce» dalla chat: pennello grosso (quello di «basso») per gli strati che restano. Quanti tratti restano."""
    nuovo = max(passo + 1, round(PUNTA["basso"] * passo / max(1, PUNTA.get(dettaglio, passo))))
    _spessore(PUNTA["basso"])
    time.sleep(1.0)  # che sparisca l'anteprima della punta al centro della tela
    for resto in strati:
        resto["tratti"] = ingrossa(resto["tratti"], passo, nuovo)
    return sum(len(s["tratti"]) for s in strati)


def _vicino(a: tuple, colore: str, tolleranza: int = 14) -> bool:
    b = [int(colore[i:i + 2], 16) for i in (1, 3, 5)]
    return all(abs(x - y) <= tolleranza for x, y in zip(a, b))


def disegna(a: dict, avanza=None) -> str:
    """Azione «schermo_disegna»: ricopia la foto (a["immagine"], base64) nella tela di Paint."""
    if not WINDOWS:
        raise ErroreDisegno("Disegnare in Paint si può solo su un PC Windows.")
    from . import cornice, mano
    avanza = avanza or (lambda frase: None)
    ULTIMA["foto"] = ""
    foto = apri_foto(str(a.get("immagine") or ""))
    dettaglio = str(a.get("dettaglio") or PREDEFINITO).lower()
    if dettaglio not in DETTAGLI:
        dettaglio = PREDEFINITO
    import ctypes
    u = _user32()
    mano.prima_di_agire()
    avanza("Apro un foglio nuovo in Paint")
    _PAINT["hwnd"] = 0
    hwnd = _paint_nuovo(u)
    _PAINT["hwnd"] = hwnd
    _PAINT["processo"] = _processo(u, hwnd)
    _ingrandisci(u, hwnd)
    # Il PC resta sveglio (niente schermo spento o sospensione) finche' Jack disegna.
    stato_sveglio = ctypes.windll.kernel32.SetThreadExecutionState
    stato_sveglio(0x80000000 | 0x00000001 | 0x00000002)  # ES_CONTINUOUS | SYSTEM_REQUIRED | DISPLAY_REQUIRED
    try:
        return _disegna_in_paint(u, foto, dettaglio, avanza)
    finally:
        stato_sveglio(0x80000000)
        _PAINT["hwnd"] = 0


def _disegna_in_paint(u, foto, dettaglio: str, avanza) -> str:
    from . import cornice, mano
    posti = _prepara_paint(u, PUNTA[dettaglio])
    _adatta_tela(u, foto.width / foto.height)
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
    # Per restare nei tempi il disegno puo' venire piu' piccolo della tela: allora la tela si stringe al disegno,
    # cosi' il quadro riempie il foglio senza un bordo bianco (prova del faro, 19/12).
    _, _, dw, dh = piano["disegno"]
    if dw < tela[2] - 2 or dh < tela[3] - 2:
        _, _, scala = _spazio_tela(u)
        _porta_tela(u, dw, dh, scala)
        img, sx, sy = _schermo()
        # Ora i bordi esatti (non quelli col margine di sicurezza): il quadro arriva fino al bordo del foglio.
        l, t, r, b = _bordi_tela(img, _trova_tela(img))
        tela = (l, t, r - l + 1, b - t + 1)
        # Dopo aver mosso la maniglia il primo tratto resta un puntino (prova del 19/12): il trattino di prova
        # (poi annullato) rimette Paint a disegnare.
        passo = _misura_punta(u, tela, sx, sy)
        piano = pianifica(foto, tela[2], tela[3], passo, dettaglio)
    ox, oy = sx + tela[0], sy + tela[1]
    inizio = time.time()
    fatti = 0
    tutti = piano["tratti"]
    zone = quante_frecce(tutti)
    alto_disegno = max(1, piano["disegno"][1] + piano["disegno"][3])
    punte = [None] * zone  # dove lavora ogni freccia
    ultime_frecce = 0.0
    veloce = False
    try:
        for i, strato in enumerate(piano["strati"], 1):
            if cornice.fermato():
                raise _Fermato(fatti, tutti)
            if not veloce and cornice.veloce_chiesto(inizio):
                veloce = True
                tutti = fatti + _accelera(piano["strati"][i - 1:], passo, dettaglio)
                avanza("Faccio veloce: pennello grosso per il resto")
            avanza(f"Colore {i} di {len(piano['strati'])} ({strato['colore']}), {int(100 * fatti / max(1, tutti))}% fatto")
            _imposta_colore(u, strato["colore"], posti)
            ordine = a_turno(strato["tratti"], zone, alto_disegno)
            n = -1
            while n + 1 < len(ordine):
                n += 1
                zona, (x0, x1, y) = ordine[n]
                punte[zona] = (ox + x1, oy + y)
                if zone > 1 and time.time() - ultime_frecce > 0.1:
                    ultime_frecce = time.time()
                    cornice.frecce([p for p in punte if p])
                if mano.toccato():  # l'utente ha preso il mouse: si lascia il tasto e si aspetta che lo lasci
                    u.mouse_event(0x0004, 0, 0, 0, 0)
                    mano.aspetta(preso=True)
                    if cornice.fermato():
                        raise _Fermato(fatti, tutti)
                _guardia(u, ox + x0, oy + y)
                _tratto(u, ox + x0, oy + y, ox + x1)
                fatti += 1
                if n == 0:
                    # Il primo tratto di un colore: si controlla che sia quello giusto (se non si vede, si ripassa).
                    for ripasso in range(3):
                        time.sleep(0.12 + 0.2 * ripasso)
                        visto, _, _ = _schermo()
                        punto = visto.getpixel((ox - sx + (x0 + x1) // 2, oy - sy + y))
                        if _vicino(punto, strato["colore"], 30) or ripasso == 2:
                            break
                        _guardia(u, ox + x0, oy + y)
                        _tratto(u, ox + x0, oy + y, ox + x1)
                    if not _vicino(punto, strato["colore"], 30):
                        # Una volta si rimette il colore e si ripassa, prima di arrendersi.
                        _imposta_colore(u, strato["colore"], posti)
                        _guardia(u, ox + x0, oy + y)
                        _tratto(u, ox + x0, oy + y, ox + x1)
                        time.sleep(0.4)
                        visto, _, _ = _schermo()
                        punto = visto.getpixel((ox - sx + (x0 + x1) // 2, oy - sy + y))
                    if not _vicino(punto, strato["colore"], 30):
                        raise ErroreDisegno(f"Paint non prende il colore {strato['colore']} (sullo schermo c'è "
                                            f"RGB{punto}): mi fermo al colore {i}.")
                if n % 150 == 149:
                    time.sleep(0.02)  # Paint respira
                    if cornice.fermato():
                        raise _Fermato(fatti, tutti)
                    if not veloce and cornice.veloce_chiesto(inizio):
                        # «Fai veloce» a meta' colore: il resto di questo colore e i colori dopo, col pennello grosso.
                        veloce = True
                        strato["tratti"] = [tr for _, tr in ordine[n + 1:]]
                        tutti = fatti + _accelera(piano["strati"][i - 1:], passo, dettaglio)
                        avanza("Faccio veloce: pennello grosso per il resto")
                        ordine = a_turno(strato["tratti"], zone, alto_disegno)
                        n = -1
    except ErroreDisegno as exc:
        raise ErroreDisegno(f"{exc} Il disegno è fatto al {int(100 * fatti / max(1, tutti))}%.") from exc
    finally:
        cornice.frecce(None)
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
    try:
        visto, _, _ = _schermo()
        ULTIMA["foto"] = _foto_disegno(visto, sx, sy, ox, oy, piano["disegno"])
    except Exception:  # noqa: BLE001 - senza foto il disegno resta fatto
        ULTIMA["foto"] = ""
    secondi = int(time.time() - inizio)
    return (f"Disegno finito in Paint{' (veloce, come chiesto: pennello grosso dopo la richiesta)' if veloce else ''}: "
            f"{len(piano['strati'])} colori, {tutti} tratti col mouse, punta di {passo} px, "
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
    pc_schermo._porta(lambda _dati: reali[0], 0.3, punto=reali[0])
    pg.PAUSE = 0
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
