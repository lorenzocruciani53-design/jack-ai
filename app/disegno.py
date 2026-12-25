"""Jack ricopia una foto in Paint col mouse, come un pittore: prima l'abbozzo, poi i particolari.

Il piano (quali colori, quali linee) lo fa app/pittore.py. Qui c'e' la mano, che gira SUL PC (azione «schermo_disegna», da
app/pc_schermo.py): apre un Paint nuovo, ci mette un foglio con le proporzioni della foto e accanto la tavolozza dei suoi mille colori,
prende la matita e
1. fa l'abbozzo con la punta grossa: in una ventina di secondi il quadro c'e' gia' tutto;
2. passa alla punta di un pixel, un colore alla volta (li pesca dalla tavolozza col contagocce), in linee lunghe senza alzarla;
3. ogni pochi colori guarda il foglio vero: quello che non e' venuto lo ripassa subito, piu' piano;
4. alla fine confronta tutto il foglio, ritocca e toglie la tavolozza.
Se in quel Paint il contagocce non si trova, o il foglio pronto non si apre, i colori li imposta con «Modifica colori»: sono di meno (250).
Mentre lavora la qualita' si puo' cambiare (la domanda in chat, «fai veloce»): il piano si rifa' da com'e' il foglio.
Il pulsante sulla scheda, Esc o il mouse nell'angolo lo fermano; se l'utente prende il mouse, Jack aspetta.

Solo Windows (Paint). Serve Pillow (c'e' dentro Jack.exe), il resto e' libreria standard.
"""
from __future__ import annotations

import base64
import contextlib
import io
import itertools
import json
import math
import os
import re
import subprocess
import time

from . import gesti_delicati

WINDOWS = os.name == "nt"

# La qualita' (i numeri stanno in pittore.LIVELLI). «basso» e' veloce ma nitido, «alto» e' quasi la foto.
QUALITA = ("basso", "medio", "alto", "massimo")
PREDEFINITO = "alto"
NOMI_QUALITA = {"basso": "veloce", "medio": "precisa", "alto": "identica alla foto", "massimo": "massima"}
PUNTA_ABBOZZO = 8     # pixel della matita per l'abbozzo (dai 4 in su la punta di Paint e' tonda)
PAUSA = 0.0005        # fra un punto e l'altro di una linea: a mezzo millesimo Paint li segue tutti (prova del 23/12/2026)
PAUSA_LENTA = 0.006   # oltre non si rallenta: se i tratti non vengono nemmeno cosi', il problema e' un altro
ALZATA = 0.011        # dopo ogni alzata: Paint chiude un tratto ogni 15 millesimi circa, piu' in fretta ne perde qualcuno
PESCA = 0.03          # fra il clic sul contagocce e quello sul colore: 48 giusti su 48; con la meta' ogni tanto ne sbaglia uno (prove del 24/12/2026)
INSIEME = (8, 2.0)    # ogni quanti colori, o secondi, si riguarda il foglio: dopo ognuno, con mille colori, erano due minuti in piu'


class ErroreDisegno(Exception):
    pass


# Com'e' andato l'ultimo disegno: la foto del foglio finito (JPEG in base64: va in chat, cosi' l'utente lo vede anche da
# lontano; il 21/12 da fuori casa chiedeva «mandamelo» e Jack rifaceva il disegno da capo), il suo nome per salvarlo,
# qualita', secondi e colori.
ULTIMA: dict = {}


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


def adatta(foto, larga: int, alta: int):
    """La foto grande come la tela: (foto pronta, [x, y, larghezza, altezza] del disegno dentro la tela). Se le proporzioni
    sono le stesse riempie tutto il foglio, se no sta al centro senza deformarsi."""
    from PIL import Image
    scala = min(larga / foto.width, alta / foto.height)
    w, h = max(1, round(foto.width * scala)), max(1, round(foto.height * scala))
    if larga - w <= larga * 0.02 and alta - h <= alta * 0.02:  # qualche pixel di differenza: si riempie
        w, h = larga, alta
    w, h = min(w, larga), min(h, alta)
    return foto.resize((w, h), Image.LANCZOS), [(larga - w) // 2, (alta - h) // 2, w, h]


def quante_frecce(tratti: int) -> int:
    """Quante frecce aiutanti si vedono: dipende dal lavoro (pochi tratti, poche frecce; un quadro grande, fino a 12)."""
    return max(1, min(12, round((max(0, tratti) / 250) ** 0.5)))


def a_turno(linee: list, zone: int, alto: int) -> list:
    """Le linee di un colore divise in «zone» fasce orizzontali e prese a turno, una fascia dopo l'altra: ogni freccia
    lavora sulla sua parte e si vedono avanzare tutte insieme. Ritorna [(zona, linea), ...]."""
    if zone <= 1 or len(linee) < 2:
        return [(0, li) for li in linee]
    fasce: list[list] = [[] for _ in range(zone)]
    for li in linee:
        fasce[min(zone - 1, max(0, li[0][1] * zone // max(1, alto)))].append(li)
    ordine = []
    for giro in range(max(map(len, fasce))):
        ordine += [(z, f[giro]) for z, f in enumerate(fasce) if giro < len(f)]
    return ordine


def _quanto_manca(secondi: float) -> str:
    """«manca meno di un minuto», «manca circa 4 minuti», nella lingua di chi usa Jack."""
    from . import cornice
    minuti = round(secondi / 60)
    if secondi < 50:
        return cornice.dice("manca meno di un minuto")
    return cornice.dice("manca circa un minuto") if minuti <= 1 else cornice.dice("manca circa {} minuti", minuti)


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


def _angoli(x: int, y: int, w: int, h: int) -> list:
    """Angoli, meta' dei lati e centro di un rettangolo dello schermo: un avviso di Windows, se ne copre un pezzo, copre uno di questi punti."""
    return [(x + a, y + b) for b in (2, h // 2, h - 3) for a in (2, w // 2, w - 3)]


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


AVVISO = 7.0   # secondi: un avviso di Windows di solito dopo cinque se ne va da solo


def _sposta_avviso(u, h: int, x: int, y: int) -> bool:
    """Un avviso di Windows resta sopra Paint in (x, y): aspetta una risposta, e l'utente non c'e'. Si preme la sua X, che lo mette nel centro
    notifiche, dove lui lo ritrova (provato il 24/12 su quattro Windows). Solo quello che copre quel punto: possono essere tre, uno sull'altro.
    False se quella finestra non e' un avviso, o se e' ancora li'."""
    import ctypes
    from ctypes import wintypes
    from . import cornice, elementi
    classe = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(wintypes.HWND(h), classe, 64)
    if classe.value != "Windows.UI.Core.CoreWindow":
        return False
    try:
        U, auto, _ = elementi._uia()
        chiusura, normale, importante = (auto.CreatePropertyCondition(U.UIA_AutomationIdPropertyId, n)
                                         for n in ("DismissButton", "NormalToastView", "PriorityToastView"))

        def guarda() -> tuple | None:
            """L'avviso piu' vicino al punto: cosa dice, la sua X e dove sta la X."""
            trovati = auto.ElementFromHandle(h).FindAll(U.TreeScope_Descendants, auto.CreateOrCondition(normale, importante))
            vicini = []
            for i in range(trovati.Length):
                q = trovati.GetElement(i).CurrentBoundingRectangle
                vicini.append((max(q.left - x, x - q.right, q.top - y, y - q.bottom, 0), i))
            if not vicini:
                return None
            avviso = trovati.GetElement(min(vicini)[1])
            sua = avviso.FindFirst(U.TreeScope_Descendants, chiusura)
            q = sua.CurrentBoundingRectangle
            return avviso.CurrentName, sua, ((q.left + q.right) // 2, (q.top + q.bottom) // 2)

        primo = guarda()
        if not primo:
            return False
        primo[1].GetCurrentPattern(U.UIA_InvokePatternId).QueryInterface(U.IUIAutomationInvokePattern).Invoke()
        for col_mouse in (False, True):
            if col_mouse:   # la X di Windows 10 risponde solo al mouse
                u.SetCursorPos(*adesso[2])
                time.sleep(0.3)
                adesso = guarda()   # un clic su un altro avviso, o fuori dalla X, aprirebbe la sua app
                if adesso and adesso[0] == primo[0] and _radice(u, *adesso[2]) == h:
                    u.SetCursorPos(*adesso[2])
                    cornice.clicco()
                    u.mouse_event(0x0002, 0, 0, 0, 0)
                    u.mouse_event(0x0004, 0, 0, 0, 0)
                _segna_mio()
            fine = time.time() + 1.5
            while time.time() < fine:
                time.sleep(0.1)
                adesso = guarda()
                if not adesso or adesso[0] != primo[0]:
                    _PAINT["avvisi"] = _PAINT.get("avvisi", 0) + 1
                    return True
    except Exception:  # noqa: BLE001 - se n'e' andato proprio adesso
        pass
    return False


def _clic_sul_titolo(u, hwnd: int) -> None:
    """Dopo un clic su un suo avviso Windows non lascia che un programma si metta davanti (24/12, sul PC di Lorenzo): si clicca la barra del titolo di
    Paint, come farebbe una persona."""
    import ctypes
    from ctypes import wintypes
    from . import cornice
    r = wintypes.RECT()
    u.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(r))
    x, y = (r.left + r.right) // 2, max(0, r.top) + 12
    if _processo(u, _radice(u, x, y)) == _PAINT["processo"]:
        u.SetCursorPos(x, y)
        cornice.clicco()
        u.mouse_event(0x0002, 0, 0, 0, 0)
        u.mouse_event(0x0004, 0, 0, 0, 0)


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
    # davanti Paint ogni tanto, fino a un minuto. Se e' l'utente ad aver cambiato finestra ci si ferma; a disegno cominciato
    # invece si aspetta che abbia finito (23/12/2026: la domanda sulla qualita' si puo' toccare anche dal PC che disegna).
    # Certi avvisi restano finche' qualcuno non risponde (24/12, sul PC di Lorenzo: due disegni su due fermati cosi').
    from . import cornice, pc_schermo
    da, gia = time.time(), _PAINT.get("fermo", 0.0)
    fine = da + 60
    rimesso = 0.0
    while time.time() < fine:
        if mano.toccato() and not di_paint(int(u.GetForegroundWindow() or 0)):
            if not _PAINT.get("disegna"):
                raise ErroreDisegno("Hai usato il PC e Paint non è più davanti: mi sono fermato per non disegnare o "
                                    "scrivere in un'altra finestra.")
            _aspetta_utente(RIPOSO_FUORI)
            fine = time.time() + 60
        if cornice.fermato():
            raise _Fermato()
        if not di_paint(int(u.GetForegroundWindow() or 0)) and time.time() - rimesso > 8:
            if not pc_schermo._metti_davanti(hwnd):
                _clic_sul_titolo(u, hwnd)
            _segna_mio()
            rimesso = time.time()
        if x is not None and time.time() > da + AVVISO:
            sopra = _radice(u, x, y)
            if sopra and not di_paint(sopra):
                _sposta_avviso(u, sopra, x, y)
        time.sleep(0.5)
        if a_posto():
            time.sleep(0.2)
            _PAINT["fermo"] = gia + time.time() - da
            return
    raise ErroreDisegno("Da un minuto una finestra o un avviso resta sopra Paint: mi sono fermato per non disegnare o "
                        "scrivere altrove. Chiudilo e chiedimi di continuare.")


RIPOSO_FUORI = 6.0   # l'utente e' in un'altra finestra: secondi di mouse e tastiera fermi prima di rimettere davanti Paint
PAZIENZA = 900       # un disegno dura minuti: arrendersi dopo uno e mezzo buttava via tutto il lavoro


def _aspetta_utente(riposo: float = 0.0) -> None:
    """L'utente sta usando il PC: si riparte quando lo lascia, fino a un quarto d'ora. «Ferma» vale anche in pausa."""
    from . import cornice, mano
    da = time.time()
    while True:
        try:
            mano.aspetta(preso=True, riposo=riposo)
            break
        except mano.Occupato:
            if time.time() > da + PAZIENZA:
                raise
    _PAINT["fermo"] = _PAINT.get("fermo", 0.0) + time.time() - da
    if cornice.fermato():
        raise _Fermato()


def _lavorato() -> float:
    """L'orologio della mano, che si ferma mentre l'utente usa il PC: se no la sua attesa sembrava lentezza del PC, e per finire
    in tempo Jack toglieva particolari (bastava muovere il mouse durante l'abbozzo)."""
    return time.time() - _PAINT.get("fermo", 0.0)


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


DA_DISEGNO = re.compile(r"(?i)paint|krita|gimp|photoshop|sketch|inkscape|\bpinta\b|\bdrawing\b|kolour|aseprite|medibang|firealpaca|clip ?studio|corel|affinity|pixelmator|whiteboard|lavagna")
_FOGLI: dict = {}   # finestra -> (dov'era, quando, il foglio): coi primi tratti il bianco si spezza, il foglio no


def foglio(finestra: int, zona: tuple | None) -> tuple[int, int, int, int] | None:
    """Il foglio bianco di un programma da disegno, sullo schermo: (sinistra, alto, destra, basso). None = non se ne vede uno."""
    from . import foto
    if not zona or zona[2] - zona[0] < 200 or zona[3] - zona[1] < 200:
        return None
    era = _FOGLI.get(finestra)
    if era and era[0] == zona and time.time() - era[1] < 20:
        return era[2]
    img = foto.prendi(zona[0], zona[1], zona[2] - zona[0], zona[3] - zona[1]).convert("RGB")
    f = img.width / (zona[2] - zona[0])
    x, y, w, h = (round(v / f) for v in _trova_tela(img))
    trovato = (zona[0] + x, zona[1] + y, zona[0] + x + w, zona[1] + y + h)
    if w < 100 or h < 80 or w * h < (zona[2] - zona[0]) * (zona[3] - zona[1]) * 0.06:
        trovato = None
    if era and era[0] == zona and era[2] and (not trovato or trovato[0] >= era[2][0] - 4 and trovato[1] >= era[2][1] - 4 and trovato[2] <= era[2][2] + 4 and trovato[3] <= era[2][3] + 4):
        trovato = era[2]
    _FOGLI.clear()
    _FOGLI[finestra] = (zona, time.time(), trovato)
    return trovato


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


BORDO = 3   # pixel (a scala 100%) lungo il bordo del foglio dove la matita non parte: li' Paint afferra il foglio e lo ridimensiona
NON_SI_VEDE = (255, 0, 255)   # l'orlo del foglio quando non si sa di che colore e': il piano lo dipinge di sicuro


def _misura_scritta() -> tuple[int, int] | None:
    """Quanto e' grande il foglio, com'e' scritto nella barra in basso di Paint («567 × 356pixel»). None se non si legge."""
    try:
        nomi = [str(e.get("n") or "") for e in _elementi_paint()]
    except Exception:  # noqa: BLE001 - si guarda il grigio del bordo (_orlo)
        return None
    for nome in nomi:
        m = re.search(r"(?<!\d)(\d{2,5})\s*[×xX]\s*(\d{2,5})(?!\d)", nome)
        if m:
            return int(m[1]), int(m[2])
    return None


def _orlo(img, l: int, t: int, r: int, b: int, misura: tuple | None = None) -> tuple[int, int, int, int]:
    """Quanti pixel del foglio restano fuori dal bianco appena misurato (sinistra, sopra, destra, sotto: 0 o 1). Paint sfuma il suo
    bordo sull'ultimo pixel, dipende da come cade il centro della finestra: senza contarlo restava una riga bianca sul disegno.
    Quanti mancano lo dice la misura vera del foglio; se non si legge, il grigio che si vede li' (227 col tema scuro, 23/12/2026)."""
    def accanto(dx: int, dy: int) -> list:
        """(appena fuori dal bianco, un pixel piu' in la') in tre punti del lato, mai a meta': li' c'e' la maniglia."""
        visti = []
        for k in (22, 41, 73):
            x = l - 1 if dx < 0 else r + 1 if dx else l + (r - l) * k // 100
            y = t - 1 if dy < 0 else b + 1 if dy else t + (b - t) * k // 100
            if not (0 <= x + dx < img.width and 0 <= y + dy < img.height):
                return []
            visti.append((img.getpixel((x, y))[:3], img.getpixel((x + dx, y + dy))[:3]))
        return visti

    def sfumato(lato: list) -> int:
        return int(bool(lato) and all(max(abs(c - 227) for c in qui) <= 4 and max(abs(p - q) for p, q in zip(qui, oltre)) >= 6
                                      for qui, oltre in lato))

    def luce(lato: list) -> int:
        return min((min(qui) for qui, _ in lato), default=0)

    fuori = [0, 0, 0, 0]
    mancano = (misura[0] - (r - l + 1), misura[1] - (b - t + 1)) if misura else (-1, -1)
    for asse, lati in enumerate((((-1, 0), (1, 0)), ((0, -1), (0, 1)))):
        prima, dopo = (accanto(*lato) for lato in lati)
        if mancano[asse] == 1:      # uno solo: il lato dove il bianco sfuma, non quello dove comincia gia' il fondo
            fuori[asse + (0 if luce(prima) > luce(dopo) else 2)] = 1
        elif mancano[asse] == 2:
            fuori[asse] = fuori[asse + 2] = 1
        elif mancano[asse]:
            fuori[asse], fuori[asse + 2] = sfumato(prima), sfumato(dopo)
    return tuple(fuori)


def _dentro(larga: int, alta: int, dove: tuple, bordo: int) -> tuple[int, int, int, int]:
    """La parte della foto da cui la matita puo' partire: tutta, meno «bordo» pixel lungo il bordo del foglio. Misurato sul Paint
    di Windows 11 (23/12/2026): premendo sulla prima fila di pixel, vicino a un quadratino, si trascina il foglio invece di
    disegnare; un tratto partito dall'angolo l'ha ridotto a 1x733 e il disegno e' sparito."""
    dx, dy, w, h = dove
    return max(0, bordo - dx), max(0, bordo - dy), min(w, larga - bordo - dx), min(h, alta - bordo - dy)


def _spazio_tela(u, accanto: tuple = (0, 0)) -> tuple[int, int, float]:
    """Larghezza e altezza massime della tela perche' si veda tutta (a 100%), e la scala dello schermo. «accanto»: quanto foglio c'e' oltre al
    bianco, a destra e sotto (la tavolozza)."""
    try:
        scala = u.GetDpiForWindow(_PAINT["hwnd"] or u.GetForegroundWindow()) / 96
    except Exception:  # noqa: BLE001
        scala = 1.0
    wl, wt, wr, wb = _centro_finestra(u)
    bordo = round(8 * scala) if u.IsZoomed(u.GetForegroundWindow()) else 0  # le finestre ingrandite sbordano
    wl, wt, wr, wb = wl + bordo, wt + bordo, wr - bordo, wb - bordo
    img, sx, sy = _schermo()
    l, t, r, b = _bordi_tela(img, _trova_tela(img))
    if sx + l - wl < 12:   # Paint classico: il foglio sta nell'angolo in alto a sinistra, e puo' crescere fino in fondo
        return max(200, int(wr - 44 * scala - sx - l)), max(200, int(wb - 84 * scala - sy - t)), scala
    cx, cy = sx + (l + r + accanto[0]) // 2, sy + (b + t + accanto[1]) // 2
    # Lo spazio intorno al centro della tela: a sinistra i cursori di Paint, in alto i comandi, in basso la barra
    # (con un margine: una tela che sfiora la barra fa comparire le barre di scorrimento).
    mezza_l = min(cx - (wl + 120 * scala), (wr - 40 * scala) - cx)
    mezza_a = min(cy - (wt + 190 * scala), (wb - 80 * scala) - cy)
    return max(200, int(2 * mezza_l)), max(200, int(2 * mezza_a)), scala


def _maniglia(img, r: int, b: int, scala: float) -> int:
    """Quanti pixel piu' in fuori dell'angolo del foglio sta il centro del quadratino che lo ridimensiona: si guarda, perche' nel
    Paint classico e' di 5 pixel a qualunque ingrandimento. Se non si riconosce, dove sta nel Paint di Windows 11."""
    px, fino = img.load(), min(round(9 * scala) + 3, img.width - r, img.height - b)
    fila = [min(px[r + k, b + k][:3]) for k in range(fino)]
    scuro = next((k for k in range(1, fino) if fila[k] < 140), fino)
    bianchi = list(itertools.takewhile(lambda k: fila[k] > 250, itertools.dropwhile(lambda k: fila[k] <= 250, range(scuro, fino))))
    return (bianchi[0] + bianchi[-1]) // 2 if bianchi else max(2, round(3.6 * scala))


def _porta_tela(u, vl: int, va: int, scala: float) -> bool:
    """La tela grande vl x va (pixel dello schermo, Paint al 100%): si trascina la sua maniglia in basso a destra
    (Paint poi la rimette al centro). Best effort: se qualcosa non torna, la tela resta com'e'. True se il foglio non ci stava
    tutto nella finestra: su uno schermo piccolo o molto ingrandito la maniglia e' nascosta, e prima ci si scorre (23/12/2026)."""
    wl, wt, wr, wb = _centro_finestra(u)
    nascosta = scorso = False
    for _ in range(5):
        img, sx, sy = _schermo()
        l, t, r, b = _bordi_tela(img, _trova_tela(img))
        larga, alta = _misura_scritta() or (r - l + 1, b - t + 1)
        fuori_l, fuori_a = larga - (r - l + 1) > 4, alta - (b - t + 1) > 4
        if (fuori_l or fuori_a) and not scorso:
            nascosta = scorso = True
            _guardia(u, sx + (l + r) // 2, sy + (t + b) // 2)
            u.SetCursorPos(sx + (l + r) // 2, sy + (t + b) // 2)
            for _ in range(12):
                if fuori_a:
                    u.mouse_event(0x0800, 0, 0, -240, 0)   # rotella: in basso
                if fuori_l:
                    u.mouse_event(0x1000, 0, 0, 240, 0)    # rotella: a destra
                _segna_mio()
                time.sleep(0.015)
            time.sleep(0.5)
            continue
        scorso = False
        if abs(larga - vl) <= 3 and abs(alta - va) <= 3:
            break
        maniglia = _maniglia(img, r, b, scala)
        if min(img.getpixel((min(r + maniglia, img.width - 1), min(b + maniglia, img.height - 1)))[:3]) < 200:
            break  # la maniglia non e' dove si aspetta: meglio non toccare
        mx, my = sx + r + maniglia, sy + b + maniglia
        # In un trascinamento l'angolo in alto a sinistra resta fermo: non si va oltre la finestra (poi Paint
        # ricentra la tela e si ripete).
        ax = min(mx + vl - larga, wr - 40 * scala)
        ay = min(my + va - alta, wb - 60 * scala)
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
    return nascosta


def _adatta_tela(u, rapporto: float, area: int = 0) -> None:
    """La tela con le proporzioni della foto e grande quanto lo spazio di Paint («area»: al massimo tanti pixel, se no su
    uno schermo enorme il disegno non finirebbe mai)."""
    for _ in range(2):
        max_l, max_a, scala = _spazio_tela(u)
        if area:
            max_l = min(max_l, int((area * rapporto) ** 0.5))
            max_a = min(max_a, int((area / rapporto) ** 0.5))
        largo = rapporto >= max_l / max_a
        if not _porta_tela(u, max_l if largo else int(max_a * rapporto), int(max_l / rapporto) if largo else max_a, scala):
            break   # (se il foglio non si vedeva tutto, lo spazio si rimisura adesso che ci sta)


def _elementi_paint() -> list[dict]:
    """I pulsanti del nostro Paint, anche se in quel momento davanti c'e' altro (il menu Start, un avviso)."""
    from . import elementi
    return elementi._interroga(finestra=_PAINT["hwnd"] or None).get("elementi") or []


def _clicca(u, x: int, y: int, attesa: float = 0.35) -> None:
    from . import cornice
    _guardia(u, x, y)
    u.SetCursorPos(x, y)
    cornice.clicco()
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
    """Il nome del pacchetto del Paint dello Store (es. Microsoft.Paint_8wekyb3d8bbwe), se c'e'. Lo dice subito il registro; PowerShell ci mette un
    secondo o due, e su un PC appena acceso anche venti: allora Paint sembrava non installato."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion"
                                                      r"\AppModel\Repository\Packages") as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                m = re.fullmatch(r"(?i)(microsoft\.paint)_[\d.]+_[^_]*_[^_]*_(\w+)", winreg.EnumKey(k, i))
                if m:
                    return f"{m[1]}_{m[2]}"
    except (ImportError, OSError):
        pass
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


def _attrezzi() -> dict:
    """La matita, il contagocce, «Colore 1» e «Modifica colori» in qualunque lingua e' il PC, senza guardare come si chiamano. Gli attrezzi sono sei, la
    matita e' il primo (nel Paint di Windows 11 ha anche un nome interno) e il contagocce il quinto; i colori sono due campioni, la tavolozza e subito
    dopo il pulsante che la cambia."""
    from . import elementi
    U, auto, _ = elementi._uia()
    radice, tasti = auto.ElementFromHandle(_PAINT["hwnd"]), (U.UIA_ButtonControlTypeId, U.UIA_RadioButtonControlTypeId)

    def voce(e) -> dict:
        r = e.CurrentBoundingRectangle
        return {"n": e.CurrentName or "", "t": "Button", "x": (r.left + r.right) // 2, "y": (r.top + r.bottom) // 2}

    fuori = {}
    matita = radice.FindFirst(U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_AutomationIdPropertyId, "PencilTool"))
    if matita:
        fuori["matita"] = voce(matita)

    def attrezzi(figli: list, quali: list) -> bool:   # sei pulsanti (in Windows 11 seguiti dal nome del gruppo)
        return all(quali[:6]) and not any(quali[6:]) and (figli[0].CurrentAutomationId == "PencilTool" if matita else len(figli) == 6)
    for tipo in (U.UIA_GroupControlTypeId, U.UIA_ToolBarControlTypeId):
        gruppi = radice.FindAll(U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, tipo))
        for i in range(gruppi.Length):
            figli = gruppi.GetElement(i).FindAll(U.TreeScope_Children, auto.CreateTrueCondition())
            figli = [figli.GetElement(k) for k in range(figli.Length)]
            quali = [e.CurrentControlType in tasti for e in figli]
            if quali[:4] == [True, True, False, True]:
                fuori.setdefault("colore1", voce(figli[0]))
                fuori.setdefault("colori", voce(figli[3]))
            elif len(figli) > 5 and attrezzi(figli, quali):
                fuori.setdefault("matita", voce(figli[0]))
                fuori.setdefault("contagocce", voce(figli[4]))
    return fuori


def _prepara_paint(u) -> dict:
    """La matita in mano, e dove stanno lei, il contagocce, «Modifica colori» e «Colore 1»: letti UNA volta, con Paint senza finestre
    aperte sopra. (Prova sul Paint di Windows 11 del 19/12: leggere i pulsanti mentre e' aperta «Modifica colori»
    blocca Paint, quindi dopo si lavora solo con le posizioni lette qui.)"""
    altri: dict = {}
    for prova in range(8):  # su un PC lento Paint e' gia' aperto ma i pulsanti arrivano dopo
        el = _elementi_paint()
        matita = _trova(el, r"^(matita|pencil)$", ("Button", "RadioButton", "ListItem", "SplitButton"))
        if not matita and el:  # un PC in un'altra lingua
            with contextlib.suppress(Exception):
                altri = _attrezzi()
            matita = altri.get("matita")
        if matita:
            break
        time.sleep(1.0)
    if not matita:
        raise ErroreDisegno("In Paint non trovo la matita.")
    _clicca(u, matita["x"], matita["y"], 0.5)
    el = [] if altri else _elementi_paint()
    posti = {"matita": matita, "colori": _trova(el, r"^(modifica colori|edit colou?rs)"), "colore1": _trova(el, r"^(colore 1|color 1)"),
             "contagocce": _trova(el, r"^(selettore colou?r|selezione colou?r|colou?r picker|contagocce|eyedropper|pick colou?r)")}
    if not all(posti.values()) and not altri:   # un nome che non si conosce: si guarda dove stanno
        with contextlib.suppress(Exception):
            altri = _attrezzi()
    posti = {k: v or altri.get(k) for k, v in posti.items()}
    if not posti["colori"]:
        raise ErroreDisegno("In Paint non trovo «Modifica colori».")
    return posti


def _cursore_spessore(cursori: list):
    """Quello delle «Dimensioni», in qualunque lingua: lo zoom ha un nome interno, gli altri due no, e Windows da' prima le dimensioni e poi l'opacita'
    (dove stanno non basta: uno sopra l'altro, o affiancati se lo schermo e' ingrandito)."""
    noti = [c for c in cursori if re.match(r"(?i)^(dimension|size|spessore)", c.CurrentName or "")]
    return next(iter(noti or (c for c in cursori if not c.CurrentAutomationId)), None)


def _spessore(px: int) -> None:
    """Il cursore «Dimensioni» della matita (Paint di Windows 11: valore 0 = 1 px, 1 = 2 px...). Best effort:
    lo spessore vero lo dice poi _misura_punta."""
    try:
        from . import elementi
        U, auto, uu = elementi._uia()
        radice = auto.ElementFromHandle(uu.GetForegroundWindow())
        cursori = radice.FindAll(U.TreeScope_Descendants,
                                 auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_SliderControlTypeId))
        c = _cursore_spessore([cursori.GetElement(i) for i in range(cursori.Length)])
        if c:
            valore = c.GetCurrentPattern(U.UIA_RangeValuePatternId).QueryInterface(U.IUIAutomationRangeValuePattern)
            valore.SetValue(max(valore.CurrentMinimum, min(valore.CurrentMaximum, px - 1)))
            time.sleep(0.3)
    except Exception:  # noqa: BLE001 - versioni di Paint senza cursore: si usa lo spessore che c'e'
        pass


def _tasto(nome: str) -> None:
    import ctypes
    codici = {"esc": 0x1B, "invio": 0x0D, "tab": 0x09, "ctrl": 0x11, "a": 0x41, "s": 0x53, "z": 0x5A}
    _guardia(ctypes.windll.user32)
    k = ctypes.windll.user32.keybd_event
    if nome.startswith("ctrl+"):
        k(codici["ctrl"], 0, 0, 0)
        k(codici[nome[-1]], 0, 0, 0)
        k(codici[nome[-1]], 0, 2, 0)
        k(codici["ctrl"], 0, 2, 0)
    else:
        if nome == "esc":
            from . import cornice
            cornice.premo_esc()
        k(codici[nome], 0, 0, 0)
        k(codici[nome], 0, 2, 0)
    _segna_mio()
    time.sleep(0.12)


def _scrivi_unicode(testo: str) -> None:
    """Un testo qualunque (accenti, qualunque tastiera) nella casella che ha il cursore, dentro Paint."""
    import ctypes
    from ctypes import wintypes

    class Tasto(ctypes.Structure):
        _fields_ = [("vk", wintypes.WORD), ("lettera", wintypes.WORD), ("cosa", wintypes.DWORD), ("quando", wintypes.DWORD),
                    ("altro", ctypes.c_size_t), ("resto", ctypes.c_ubyte * 8)]

    class Ingresso(ctypes.Structure):
        _fields_ = [("tipo", wintypes.DWORD), ("tasto", Tasto)]

    u = ctypes.windll.user32
    codici = testo.encode("utf-16-le")
    lettere = [int.from_bytes(codici[i:i + 2], "little") for i in range(0, len(codici), 2)]
    _guardia(u)
    tasti = (Ingresso * (2 * len(lettere)))()
    for i, c in enumerate(lettere):
        for n, cosa in ((0, 4), (1, 6)):  # KEYEVENTF_UNICODE, giu' e su
            tasti[2 * i + n].tipo = 1
            tasti[2 * i + n].tasto.lettera, tasti[2 * i + n].tasto.cosa = c, cosa
    u.SendInput(len(tasti), tasti, ctypes.sizeof(Ingresso))
    _segna_mio()


def _scrivi(testo: str) -> None:
    import ctypes
    import pyautogui
    from . import tastiera
    _guardia(ctypes.windll.user32)
    tastiera.scrivi(pyautogui, testo)  # sulla tastiera francese i numeri vogliono il maiuscolo
    _segna_mio()


def _schermo():
    from . import pc_schermo
    img, (sx, sy, _, _) = pc_schermo._cattura()
    return img, sx, sy


APRI, SALVA_COME = 57601, 57604   # i comandi «Apri» e «Salva con nome»: gli stessi in tutti i Paint e in tutte le lingue, i tasti no


def _finestra_file(u, comando: int, file) -> bool:
    """«Apri» o «Salva con nome» del nostro Paint: si scrive il file e Invio. False se la finestra non arriva."""
    hwnd = _PAINT["hwnd"]
    _guardia(u)
    u.PostMessageW(hwnd, 0x0111, comando, 0)   # WM_COMMAND
    fine = time.time() + 6
    while time.time() < fine:
        finestra = int(u.GetForegroundWindow() or 0)
        if finestra not in (0, hwnd) and _processo(u, finestra) == _PAINT["processo"]:
            break
        time.sleep(0.03)
    else:
        return False
    time.sleep(0.5)   # che la casella del nome sia pronta
    _tasto("ctrl+a")
    _scrivi_unicode(str(file))
    time.sleep(0.2)
    _tasto("invio")
    return True


def _togli_file(file) -> None:
    """Via il foglio provvisorio. Se in quel momento qualcuno lo tiene fermo (OneDrive, l'antivirus) si riprova in disparte, per qualche minuto."""
    import threading

    def prova(volte: int) -> bool:
        for n in range(volte):
            time.sleep(2 if n else 0)
            try:
                file.unlink(missing_ok=True)
                return True
            except OSError:
                pass
        return False
    if not prova(1):
        threading.Thread(target=prova, args=(150,), daemon=True).start()


def _apri_immagine(u, immagine) -> bool:
    """Quell'immagine nel nostro Paint, al posto del foglio appena nato. Il file serve solo per aprirla e si toglie subito: cosi' se l'utente salva
    da solo Paint gli chiede dove, a partire dalla sua cartella Immagini."""
    file = None
    for cartella in (_cartella_immagini(), _cartella_disegni()):   # la prima puo' essere protetta
        try:
            cartella.mkdir(parents=True, exist_ok=True)
            file = _libero(cartella, "Jack")
            immagine.save(file)
            break
        except OSError:
            file = None
    if not file:
        return False
    try:
        if not _finestra_file(u, APRI, file):
            return False
        fine = time.time() + 12
        while time.time() < fine:
            if int(u.GetForegroundWindow() or 0) == _PAINT["hwnd"] and _misura_scritta() == immagine.size:
                return True
            time.sleep(0.1)
        if int(u.GetForegroundWindow() or 0) != _PAINT["hwnd"]:
            _tasto("esc")
        return False
    finally:
        _togli_file(file)


def _foglio_pronto(u, foto, posti: dict, tavole: list, area: int) -> dict | None:
    """Nel nostro Paint un foglio gia' della misura giusta con accanto la tavolozza dei colori della foto (pittore.foglio_pronto): dove sta ogni
    colore, quanto e' grande la parte bianca e quanto foglio c'e' in piu'. None se qui non si puo' (posti["aperto"]: il foglio nel frattempo e' cambiato)."""
    from . import pittore
    if not (tavole and posti.get("contagocce") and posti.get("colore1")):
        return None
    tinte, fatto, quanto = [c for t in tavole for c in t], None, 1.0
    for _ in range(4):
        larga, alta, _scala = _spazio_tela(u, fatto["accanto"] if fatto else (0, 0))
        w, h, sotto = pittore.misure_foglio(foto.width / foto.height, int(larga * quanto), int(alta * quanto), len(tinte), area)
        if fatto and w < fatto["bianco"][0] * 1.05:
            break
        foglio, dove = pittore.foglio_pronto(w, h, tinte, sotto)
        posti["aperto"] = True
        if not _apri_immagine(u, foglio):
            return None
        time.sleep(0.4)
        img, _, _ = _schermo()
        l, t, r, b = _bordi_tela(img, _trova_tela(img))
        si_vede = min((r - l + 1) / w, (b - t + 1) / h)
        if abs(r - l + 1 - w) > 2 or abs(b - t + 1 - h) > 2:   # non si vede tutto (uno schermo piccolo): uno che ci stia
            fatto, quanto = None, quanto * min(0.9, 0.97 * si_vede)
            continue
        fatto = {"dove": dove, "bianco": (w, h), "accanto": (foglio.width - w, foglio.height - h)}
    return fatto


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
        # 706, 707 e 708 sono Rosso, Verde e Blu nella finestra dei colori di Windows, quella del Paint classico (Windows 10).
        for chiave, ids, nomi in (("r", ("red", "706"), r"(rosso|red|rot|rouge|rojo):?$"),
                                  ("g", ("green", "707"), r"(verde|green|gr[uü]n|vert):?$"),
                                  ("b", ("blue", "708"), r"(blu|blue|blau|bleu|azul):?$")):
            if ids[0] in aid or aid == ids[1] or re.match(nomi, nome):
                return chiave
    if tipo == 50000 and (aid in ("primarybutton", "1") or nome in ("ok", "fine", "applica", "done")):  # 1: OK nelle finestre di Windows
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


# Dove stanno di solito il codice e OK nel Paint di Windows 11, dal centro della finestra (pixel a scala 100%): se sono li'
# il primo colore e' subito pronto, se no si cercano a cerchi (una decina di secondi, una volta sola).
_DI_SOLITO = {"hex": (118, -234), "ok": (-157, 290)}


def _valori(campi: dict, colore: str) -> dict:
    """Cosa scrivere in ogni casella: il codice, o quanto rosso, verde e blu."""
    return {"hex": colore} if "hex" in campi else {k: str(int(colore[i:i + 2], 16)) for k, i in zip("rgb", (1, 3, 5))}


def _scrivi_diretto(posti: dict, campi: dict, cx: int, cy: int, colore: str) -> bool:
    """Il colore nelle caselle e OK con l'accessibilita' di Windows: niente mouse e niente tastiera, quindi niente che possa
    finire in un'altra finestra. False se questo Paint non lo permette (allora si fa come una persona)."""
    from ctypes import wintypes
    U, auto = posti["uia"][:2]
    try:
        for k, valore in _valori(campi, colore).items():
            e = auto.ElementFromPoint(wintypes.POINT(int(cx + campi[k][0]), int(cy + campi[k][1])))
            e.GetCurrentPattern(U.UIA_ValuePatternId).QueryInterface(U.IUIAutomationValuePattern).SetValue(valore)
        e = auto.ElementFromPoint(wintypes.POINT(int(cx + campi["ok"][0]), int(cy + campi["ok"][1])))
        e.GetCurrentPattern(U.UIA_InvokePatternId).QueryInterface(U.IUIAutomationInvokePattern).Invoke()
        return True
    except Exception:  # noqa: BLE001 - un altro Paint, un'altra versione
        return False


def _imposta_colore(u, colore: str, posti: dict, occhio) -> None:
    """«Modifica colori» > codice esadecimale (o Rosso/Verde/Blu) > OK. Poi si controlla sul campione «Colore 1».
    Mezzo secondo a colore (prima uno e mezzo): e' quello che permette di usarne 250 invece di 24."""
    from . import elementi
    if "uia" not in posti:
        posti["uia"] = elementi._uia()
    auto = posti["uia"][1]
    bottone = posti["colori"]
    # Con Paint appena aperto il primo colore e' lento (circa 14 secondi per trovare le caselle, prova del 21/12) e due
    # tentativi a volte non bastavano: il disegno della Vespa si e' fermato al colore 1. Ora quattro.
    scala = posti.get("scala") or 1.0
    di_solito = {k: (round(x * scala), round(y * scala)) for k, (x, y) in _DI_SOLITO.items()}

    def finestra():
        l, t, r, b = _centro_finestra(u)
        return (l + r) // 2, (t + b) // 2, (r - l, b - t)

    for prova in range(4):
        _clicca(u, bottone["x"], bottone["y"], 0)
        # Si aspetta che il dialogo sia aperto: la casella del codice (gia' trovata) risponde al suo nome. Nel Paint classico
        # il dialogo e' una finestra sua, che va davanti dopo un attimo: la finestra davanti si riguarda a ogni giro.
        pronto = False
        fine = time.time() + 3
        while time.time() < fine:
            cx, cy, chiave = finestra()
            campi = _DIALOGO.get(chiave) or (di_solito if not prova else None)
            if not campi and not _DIALOGO:
                break
            primo = "hex" if "hex" in (campi or {}) else "r"
            if campi and _quale_campo(_cosa_ce(auto, cx + campi[primo][0], cy + campi[primo][1])) == primo and \
                    _quale_campo(_cosa_ce(auto, cx + campi["ok"][0], cy + campi["ok"][1])) == "ok":
                pronto = True
                break
            time.sleep(0.015)
        if not pronto:
            time.sleep(0.8)
            cx, cy, chiave = finestra()
            campi = _cerca_campi(u, auto)
            if not campi:
                _tasto("esc")
                time.sleep(0.4)
                continue
        _DIALOGO[chiave] = campi
        ok = (cx + campi["ok"][0], cy + campi["ok"][1])
        if not (prova < 2 and _scrivi_diretto(posti, campi, cx, cy, colore)):
            for k, valore in _valori(campi, colore).items():
                _clicca(u, cx + campi[k][0], cy + campi[k][1], 0.12)
                _tasto("ctrl+a")
                _scrivi(valore.lstrip("#"))
                _tasto("tab")
            time.sleep(0.1)
            _clicca(u, *ok, 0.2)
        campione = posti.get("colore1")
        if not campione:
            time.sleep(0.5)
            return
        fine = time.time() + (1.5 + prova)  # Paint lento: ogni tentativo aspetta un po' di piu'
        # Nel Paint classico il campione sta nella meta' alta del pulsante: al centro comincia la scritta «Colore 1».
        su = 0 if "hex" in campi else round(14 * scala)
        while time.time() < fine:
            if _vicino(occhio.punto(campione["x"], campione["y"] - su), colore, 4):
                return
            time.sleep(0.01)
        if prova == 3 and int(u.GetForegroundWindow() or 0) == _PAINT["hwnd"]:
            return  # dialogo chiuso e Paint davanti: il controllo vero lo fa il foglio, dopo i primi tratti
        _tasto("esc")  # se il dialogo e' rimasto aperto
        time.sleep(0.4)
        _DIALOGO.pop(chiave, None)
    raise ErroreDisegno(f"Paint non prende il colore {colore}: in «Modifica colori» non trovo dove scriverlo.")


def _vicino(a: tuple, colore: str, tolleranza: int = 14) -> bool:
    b = [int(colore[i:i + 2], 16) for i in (1, 3, 5)]
    return all(abs(x - y) <= tolleranza for x, y in zip(a, b))


class _Fermato(Exception):
    def __init__(self, fatti: int = 0, tutti: int = 0):
        super().__init__(f"{fatti}/{tutti}")
        self.fatti, self.tutti = fatti, tutti


class _Occhio:
    """Guarda un pezzo di schermo in pochi millesimi (mss resta aperto: aprirlo ogni volta costa dieci volte tanto)."""

    def __init__(self):
        from . import foto
        self._mss = foto._apri_mss()

    def zona(self, x: int, y: int, w: int, h: int):
        from PIL import Image
        g = self._mss.grab({"left": int(x), "top": int(y), "width": int(w), "height": int(h)})
        return Image.frombytes("RGB", g.size, g.bgra, "raw", "BGRX")

    def punto(self, x: int, y: int) -> tuple:
        return self.zona(x, y, 1, 1).getpixel((0, 0))

    def chiudi(self) -> None:
        self._mss.close()


class _Matita:
    """La mano: linee continue col tasto premuto, ogni punto un movimento vero del mouse. Se il cursore non e' dove l'ha
    messo Jack, l'ha preso l'utente: si alza la matita, si aspetta che lo lasci e si riprende da li'."""

    def __init__(self, u, ox: int, oy: int):
        import ctypes
        from ctypes import wintypes

        class Mouse(ctypes.Structure):
            _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("dati", wintypes.DWORD), ("cosa", wintypes.DWORD),
                        ("quando", wintypes.DWORD), ("altro", ctypes.c_size_t)]

        class Ingresso(ctypes.Structure):
            _fields_ = [("tipo", wintypes.DWORD), ("mouse", Mouse)]

        self.u, self.ox, self.oy, self.pausa, self.alzata = u, ox, oy, PAUSA, ALZATA
        self._evento, self._cursore = Ingresso(), wintypes.POINT()
        self._per_nome, self._grande = ctypes.byref, ctypes.sizeof(Ingresso)
        self._schermi = [u.GetSystemMetrics(n) for n in (76, 77, 78, 79)]  # tutti gli schermi insieme
        self.qui = (0, 0)
        self.dentro = None   # dove si puo' cominciare un tratto (_dentro)
        self.mira = None     # per ogni colonna e ogni riga della foto, dove puntare il mouse (_Quadro.prendi_la_mira)
        self.pulsante = None   # dove sta la matita fra gli attrezzi di Paint

    def _vai(self, x: int, y: int, tasto: int = 0) -> None:
        x0, y0, w, h = self._schermi
        m = self._evento.mouse
        # Mezzo pixel in piu': mai quello accanto per colpa dell'arrotondamento.
        m.dx, m.dy = ((x - x0) * 65536 + 32768) // w, ((y - y0) * 65536 + 32768) // h
        m.cosa = 0x8000 | 0x4000 | 0x0001 | tasto
        if self.u.SendInput(1, self._per_nome(self._evento), self._grande) != 1:
            raise ErroreDisegno("Windows non mi lascia muovere il mouse: forse il PC si è bloccato.")
        self.qui = (x, y)

    def _preso(self) -> bool:
        """Il cursore non e' dove l'ha messo Jack?"""
        for _ in range(4):
            self.u.GetCursorPos(self._per_nome(self._cursore))
            if abs(self._cursore.x - self.qui[0]) <= 2 and abs(self._cursore.y - self.qui[1]) <= 2:
                return False
            time.sleep(0.002)
        return True

    def su(self) -> None:
        self.u.mouse_event(0x0004, 0, 0, 0, 0)
        _segna_mio()

    def _dove(self, punto: tuple) -> tuple:
        """Il punto dello schermo da toccare per dipingere quel pixel della foto."""
        x, y = punto
        if self.mira:
            colonne, righe = self.mira
            x = colonne[x] if 0 <= x < len(colonne) else x
            y = righe[y] if 0 <= y < len(righe) else y
        return self.ox + x, self.oy + y

    def _partenza(self, punto: tuple) -> tuple:
        """Dove si preme per cominciare da «punto»: sul bordo del foglio ci si arriva da dentro, dove il colore e' lo stesso."""
        if not self.dentro:
            return punto
        x0, y0, x1, y1 = self.dentro
        return min(max(punto[0], x0), x1 - 1), min(max(punto[1], y0), y1 - 1)

    def _aspetta(self) -> None:
        """L'utente ha il mouse: si aspetta che lo lasci. In un'altra finestra (sta rispondendo in chat) un po' di piu'."""
        davanti = int(self.u.GetForegroundWindow() or 0)
        fuori = _PAINT["hwnd"] and davanti not in (0, _PAINT["hwnd"]) and _processo(self.u, davanti) != _PAINT.get("processo")
        _aspetta_utente(RIPOSO_FUORI if fuori else 0.0)
        if self.pulsante:   # magari intanto ha preso un altro attrezzo
            _clicca(self.u, self.pulsante["x"], self.pulsante["y"], 0.15)

    def linea(self, punti: list) -> None:
        from . import cornice, mano
        i, n = 0, len(punti)
        while True:
            if mano.toccato():
                self._aspetta()
            da = self._partenza(punti[i])
            x, y = self._dove(da)
            _guardia(self.u, x, y)
            self._vai(x, y)
            self._vai(x, y, 0x0002)          # sinistro giu'
            if da != punti[i]:
                time.sleep(self.pausa)
                self._vai(*self._dove(punti[i]))
            j, preso = i, self._preso()
            while j + 1 < n and not preso:
                j += 1
                self._vai(*self._dove(punti[j]))
                if self.pausa:
                    time.sleep(self.pausa)
                preso = self._preso()
                if j % 50 == 0 and cornice.fermato():
                    self.su()
                    raise _Fermato()
            self.su()
            if not preso:
                break
            self._aspetta()
            i = max(i, j - 2)
        if self.alzata:
            time.sleep(self.alzata)


class _Tavolozza:
    """I colori della foto gia' pronti accanto al foglio: si pescano col contagocce, un decimo di secondo l'uno (da «Modifica colori» mezzo)."""

    def __init__(self, u, posti: dict, occhio, matita, x: int, y: int, dove: dict):
        """(x, y): dove comincia il foglio sullo schermo; «dove»: il punto del foglio di ogni colore."""
        self.u, self.posti, self.occhio, self.matita = u, posti, occhio, matita
        self.dove = {c: (x + a, y + b) for c, (a, b) in dove.items()}
        colonne, righe = zip(*self.dove.values())
        zona = (min(colonne) - 1, min(righe) - 1, max(colonne) - min(colonne) + 3, max(righe) - min(righe) + 3)
        for punto in _angoli(*zona):   # che non ci sia sopra un avviso
            _guardia(u, *punto)
        visti = occhio.zona(*zona)
        self.visti = {c: visti.getpixel((a - zona[0], b - zona[1])) for c, (a, b) in self.dove.items()}   # come si vedono su questo schermo
        self.attesa, self.di_fila, self.persi = PESCA, 0, 0
        self.voluto, self.quando = None, 0.0
        self.su = (0, round(14 * (posti.get("scala") or 1.0)))   # nel Paint classico il campione sta sopra il centro del pulsante, dove c'e' la scritta

    def _clic(self, x: int, y: int) -> None:
        _guardia(self.u, x, y)
        self.matita._vai(x, y)
        self.matita._vai(x, y, 0x0002)
        time.sleep(0.003)
        self.matita.su()

    def pesca(self, colore: str, x: int, y: int) -> None:
        """Il contagocce, poi quel punto della tavolozza: Paint prende il colore e rimette in mano la matita. Non si aspetta di vederlo nel campione,
        che arriva un decimo di secondo dopo: si disegna, e «giusto» lo guarda a colore finito."""
        from . import mano
        if mano.toccato():
            self.matita._aspetta()
        self._clic(self.posti["contagocce"]["x"], self.posti["contagocce"]["y"])
        time.sleep(self.attesa)
        self._clic(x, y)
        self.voluto, self.quando = self.visti[colore], time.time()
        time.sleep(self.attesa)

    def giusto(self) -> bool:
        """Il campione «Colore 1» e' del colore appena pescato? Di solito cambia dopo un decimo di secondo, a volte due."""
        qui = self.posti["colore1"]
        while True:
            for su in self.su:
                if max(abs(a - b) for a, b in zip(self.occhio.punto(qui["x"], qui["y"] - su), self.voluto)) <= 2:
                    self.su, self.di_fila = (su,), self.di_fila + 1
                    if self.di_fila > 40:
                        self.attesa, self.di_fila = max(PESCA, self.attesa / 1.3), 0
                    return True
            if time.time() > self.quando + 0.5:
                self.attesa, self.di_fila = min(0.15, self.attesa * 1.7), 0   # questo PC vuole piu' calma
                return False
            time.sleep(0.004)

    def di_sicuro(self, colore: str) -> bool:
        """Come «pesca», ma si va avanti solo quando il colore e' quello. False se non c'e' verso (la matita torna in mano, col colore di prima)."""
        x, y = self.dove[colore]
        for dx, dy in ((0, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            # Un clic arrivato prima del contagocce ha lasciato un puntino di matita sul quadratino: si pesca di fianco.
            if max(abs(a - b) for a, b in zip(self.occhio.punto(x + dx, y + dy), self.visti[colore])) > 2:
                continue
            self.pesca(colore, x + dx, y + dy)
            if self.giusto():
                return True
        self.persi += 1
        _clicca(self.u, self.posti["matita"]["x"], self.posti["matita"]["y"], 0.2)
        return False


class _Quadro:
    """Un disegno in corso: la foto gia' grande come nel foglio, dove sta sullo schermo e a che punto e'."""

    def __init__(self, u, posti: dict, im, ox: int, oy: int, livello: str, avanza, da_quando: float, orlo=(), intero=None):
        self.u, self.posti, self.im, self.ox, self.oy = u, posti, im, ox, oy
        # Le strisce del foglio sotto il bordo di Paint (_orlo), in pixel della foto: si dipingono, ma il colore non si puo' leggere.
        orlo = [(max(0, a), max(0, b), min(im.width, c), min(im.height, d)) for a, b, c, d in orlo]
        self.orlo = [s for s in orlo if s[0] < s[2] and s[1] < s[3]]
        self.livello, self.avanza, self.da_quando = livello, avanza, da_quando
        self.occhio, self.matita = _Occhio(), _Matita(u, ox, oy)
        self.matita.pulsante = posti.get("matita")
        self.intero = intero     # il foglio: larghezza, altezza, dove sta la foto, e la misura scritta da Paint
        self._lontano_dal_bordo(BORDO)
        self.velocita = 1.0      # quanto ci mette questo PC a fare i tratti rispetto alle prove (1 = uguale, 2 = il doppio)
        self.tavole, self.tavolozza = None, None   # i colori accanto al foglio e chi li pesca: senza, si usa «Modifica colori»
        self.per_colore: list = []                 # i secondi serviti per prendere ogni colore
        self.tratti = self.colori = self.ripassati = self.puliti = 0
        self._ultime_frecce = self._ultima_frase = self._accesa = 0.0

    def _lontano_dal_bordo(self, quanto: int) -> None:
        from . import pittore
        if self.intero:
            self.matita.dentro = _dentro(*self.intero[:3], math.ceil(quanto * self.posti.get("scala", 1.0)))
            self.im = pittore.allarga_bordo(self.im, self.matita.dentro)

    def _puntini(self, punti: list) -> dict:
        """Un puntino per ogni punto: i pixel che si sono accesi intorno a li' (mancano i punti di cui non si vede niente). Paint ogni
        tanto perde qualche clic di fila: chi manca si rifa'. Poi il mouse si toglie: sotto il cursore Paint fa vedere la punta della
        matita, che sembrava un puntino caduto storto (prova vera del 23/12/2026)."""
        from . import pittore
        prima, accesi, (w, h) = self.foglio(), {}, self.im.size
        for giro in range(3):
            for p in punti:
                if p not in accesi:
                    self.matita.linea([p])
            self.matita._vai(self.ox + w // 4, self.oy + h // 4)
            for attesa in (0.1, 0.2, 0.3):
                time.sleep(attesa)
                nuovi = pittore.diversi(self.foglio(), prima, None, 100)[0].load()
                for x, y in punti:
                    qui = [(i, j) for i in range(max(0, x - 2), min(w, x + 3)) for j in range(max(0, y - 2), min(h, y + 3)) if nuovi[i, j]]
                    if qui:
                        accesi[x, y] = qui
                if len(accesi) == len(punti):
                    return accesi
        return accesi

    def prendi_la_mira(self) -> None:
        """Paint puo' dipingere un pixel piu' in la' del cursore: dipende da come cade il centro del foglio, e con lo schermo ingrandito
        capita in tutto il foglio (125%), in meta' (150%) o a zone (175%). Misurato sul Paint di Windows 11 il 23/12/2026: i tratti
        sottili finivano fuori posto e Jack si fermava dicendo «Paint non prende il colore». Sul foglio ancora bianco, qualche puntino
        da un angolo all'altro dice di quanto; dove lo scarto cambia si guarda pixel per pixel. Poi li copre il disegno."""
        w, h = self.im.size
        n, da = max(4, min(40, min(w, h) // 8)), math.ceil(BORDO * self.posti.get("scala", 1.0)) + 5
        punti = [(da + (w - 2 * da - 1) * i // (n - 1), h - 1 - da - (h - 2 * da - 1) * i // (n - 1)) for i in range(n)]
        accesi = self._puntini(punti)
        if sum(len(qui) == 1 for qui in accesi.values()) < n / 2:
            return   # una matita grossa, o un foglio che non si vede: si fa senza
        mira, buchi = [], []
        for asse, lungo, traverso in ((0, w, h // 3), (1, h, w // 3)):
            visti = {p[asse]: sorted({q[asse] for q in accesi.get(p, ())}) for p in punti}
            scarto = {m: q[0] - m for m, q in visti.items() if len(q) == 1}
            if not scarto:
                return
            fila = sorted(visti)   # dove lo scarto cambia, o un puntino non e' chiaro, si guarda pixel per pixel
            strani = [m for a, b in zip(fila, fila[1:] + [fila[-1] + 1]) if a not in scarto or scarto[a] != scarto.get(b, scarto[a])
                      or (b in visti and b not in scarto) for m in range(a + (a in scarto), b)]
            dove = {m: (m, traverso + 6 * (m % 5)) if asse == 0 else (traverso + 6 * (m % 5), m) for m in strani}
            dense = self._puntini(list(dove.values())) if dove else {}
            visti.update({m: sorted({q[asse] for q in dense.get(p, ())}) for m, p in dove.items()})
            arrivo, di_quanto = {}, scarto[min(scarto)]
            for m in range(-3, lungo + 3):
                qui = visti.get(m, [m + di_quanto])
                if len(qui) > 2 or len(qui) == 2 and qui[1] != qui[0] + 1:
                    qui = [m + di_quanto]   # un segno che non e' un puntino (l'utente ha mosso il mouse): non dice niente
                if qui:
                    di_quanto = qui[-1] - m
                for q in qui:
                    arrivo.setdefault(q, m)
                buchi += [(asse, q) for q in qui[1:]]      # la stessa fila del foglio si vede due volte
            for q in range(lungo):
                if q not in arrivo:                        # una fila dove il mouse non arriva: ci passano solo i tratti che la attraversano
                    arrivo[q] = arrivo.get(q - 1, arrivo.get(q + 1, q))
                    buchi.append((asse, q))
                    self.orlo.append((q, 0, q + 1, h) if asse == 0 else (0, q, w, q + 1))
            mira.append([arrivo[q] for q in range(lungo)])
        if mira != [list(range(w)), list(range(h))]:
            self.matita.mira = mira
        for asse, q in buchi:   # del colore della fila accanto, cosi' non si litigano gli stessi pixel
            v = q - 1 if q else 1
            self.im = self.im.copy()
            self.im.paste(self.im.crop((v, 0, v + 1, h) if asse == 0 else (0, v, w, v + 1)), (q, 0) if asse == 0 else (0, q))

    def foglio(self, voluto=None):
        """Com'e' il foglio adesso. Sull'orlo si prende per buono «voluto»; senza, un colore che non c'e', cosi' si dipinge tutto.
        (Prova vera del 23/12: un orlo quasi nero si vedeva grigio, e a disegno finito Jack diceva «Paint non prende il colore».)"""
        with contextlib.suppress(ErroreDisegno):   # un avviso sopra il foglio finirebbe nel disegno; ma dopo un minuto si guarda lo stesso
            for punto in _angoli(self.ox, self.oy, self.im.width, self.im.height):
                _guardia(self.u, *punto)
        img = self.occhio.zona(self.ox, self.oy, self.im.width, self.im.height)
        for dove in self.orlo:
            img.paste(voluto.crop(dove) if voluto else NON_SI_VEDE, dove)
        return img

    def dillo(self, frase: str, subito: bool = True) -> None:
        """La frase sulla scheda; quelle che cambiano di continuo al massimo una ogni due secondi. La scheda, senza azioni nuove, dopo un minuto e mezzo
        se ne va col pulsante che ferma Jack: un disegno e' un'azione sola che dura minuti, e ogni tanto si dice che va avanti."""
        from . import cornice
        if time.time() - self._accesa > 30:
            self._accesa = time.time()
            cornice.azione("disegna")
        if subito or time.time() - self._ultima_frase > 2:
            self._ultima_frase = time.time()
            self.avanza(frase)

    def cambiata(self) -> str:
        """La qualita' scelta mentre si disegna (la domanda in chat, «fai veloce»), se non e' quella di adesso."""
        from . import cornice
        nuova = cornice.qualita_chiesta(self.da_quando)
        return nuova if nuova in QUALITA and nuova != self.livello else ""

    def prendi(self, colore: str, di_sicuro: bool = False) -> None:
        """Il colore in mano: dalla tavolozza accanto al foglio, o da «Modifica colori»."""
        da = _lavorato()
        if self.tavolozza and not di_sicuro:
            self.tavolozza.pesca(colore, *self.tavolozza.dove[colore])
        elif not (self.tavolozza and self.tavolozza.di_sicuro(colore)):
            _imposta_colore(self.u, colore, self.posti, self.occhio)
        self.per_colore.append(_lavorato() - da)

    def cambio(self) -> float:
        """Quanto ci mette questo PC a cambiare colore, di solito (il primo non conta: la finestra dei colori puo' metterci anche 14 secondi)."""
        ultimi = self.per_colore[1:][-60:]
        return min(3.0, max(0.05, sum(ultimi) / len(ultimi))) if len(ultimi) > 4 else 0.0

    def strato(self, piano: dict, i: int, fino_in_fondo: bool = False) -> bool:
        """Il colore numero i (1, 2, ...). False se a meta' e' cambiata la qualita'."""
        from . import cornice
        s = piano["strati"][i - 1]
        if cornice.fermato():
            raise _Fermato()
        self.prendi(s["colore"])
        zone = quante_frecce(piano["tratti"])
        punte = self.posti.setdefault("punte", {})
        for n, (zona, linea) in enumerate(a_turno(s["linee"], zone, self.im.height)):
            punte[zona] = (self.ox + linea[0][0], self.oy + linea[0][1])
            if time.time() - self._ultime_frecce > 0.1:
                self._ultime_frecce = time.time()
                cornice.frecce([punte[z] for z in sorted(punte) if z < zone])
            self.matita.linea(linea)
            punte[zona] = (self.ox + linea[-1][0], self.oy + linea[-1][1])
            if n % 40 == 39 and not fino_in_fondo and self.cambiata():
                return False
        if self.tavolozza and not self.tavolozza.giusto():   # era un altro: si riprende, e il colore si ripassa tutto
            self.prendi(s["colore"], di_sicuro=True)
            for linea in s["linee"]:
                self.matita.linea(linea)
        self.colori += 1
        return True

    def strati(self, piano: dict, fatti: int = 0, controlla: bool = True, fino_in_fondo: bool = False, prima=None) -> int:
        """I colori del piano da «fatti» in poi, riguardando il foglio ogni pochi (INSIEME); «prima»: da chiamare prima di ognuno (se dice di si' ci si
        ferma). Ritorna quanti ne sono stati fatti: non tutti, se il piano e' da rifare (altra qualita', altro passo, tavolozza che non va piu')."""
        visti, da, quanti, con = fatti, time.time(), len(piano["strati"]), self.tavolozza
        while fatti < quanti:
            if prima and prima(fatti):
                break
            if not self.strato(piano, fatti + 1, fino_in_fondo):
                break
            fatti += 1
            if controlla and (fatti - visti >= INSIEME[0] or time.time() - da > INSIEME[1] or fatti == quanti):
                self.ripassa(piano, visti + 1, fatti)
                visti, da = fatti, time.time()
            if self.tavolozza and self.tavolozza.persi >= 3:   # qui il contagocce non va: si finisce con «Modifica colori», e un piano con meno colori
                self.tavolozza = None
            if not fino_in_fondo and (self.cambiata() or self.tavolozza is not con):
                break
        return fatti

    def _manca(self, piano: dict, dove):
        """Quello che sul foglio non c'e' ancora. Paint disegna con un po' di ritardo rispetto al mouse: si aspetta, ma solo finche'
        il foglio cambia (aspettare sempre fino in fondo costava un secondo a colore, minuti su un disegno intero)."""
        from . import pittore
        prima = -1
        for attesa in (0.0, 0.03, 0.08, 0.2, 0.5):
            time.sleep(attesa)
            manca, quanti = pittore.diversi(self.foglio(piano["voluto"]), piano["voluto"], dove)
            if not quanti or (quanti == prima and attesa > 0.05):
                break
            prima = quanti
        return manca, quanti

    def _rimetti_foglio(self) -> None:
        """Il foglio non e' piu' grande com'era (Paint l'ha afferrato lo stesso)? Si annulla finche' non torna, e da li' in poi si
        parte da piu' lontano."""
        misura = self.intero and self.intero[3]
        if not misura or _misura_scritta() in (None, misura):
            return
        for _ in range(100):
            _tasto("ctrl+z")
            time.sleep(0.1)
            if _misura_scritta() == misura:
                self._lontano_dal_bordo(BORDO * 4)
                time.sleep(0.4)
                return

    def ripassa(self, piano: dict, primo: int, ultimo: int) -> None:
        """I colori appena passati (dal numero «primo» all'«ultimo») ci sono davvero, dappertutto? Quello che manca si ripassa subito, piu' piano."""
        from PIL import ImageChops
        from . import pittore
        dove = pittore.dove(piano, primo, ultimo)
        tutti = max(1, dove.histogram()[255])
        for volta in range(3):
            manca, quanti = self._manca(piano, dove)
            if not quanti:
                self.puliti += not volta
                if self.puliti >= 6 and self.matita.pausa > PAUSA:  # va tutto bene da un po': si torna svelti
                    self.matita.pausa, self.puliti = max(PAUSA, self.matita.pausa / 1.5), 0
                return
            self.puliti = 0
            if quanti > max(20, tutti * 0.4) and not volta:
                self._rimetti_foglio()
                manca, quanti = self._manca(piano, dove)
            self.ripassati += quanti
            if quanti > tutti * 0.02:
                self.matita.pausa = min(PAUSA_LENTA, max(PAUSA, self.matita.pausa) * 2)
            for i in range(primo, ultimo + 1):
                suoi = ImageChops.darker(manca, pittore.dove(piano, i, i)) if primo < ultimo else manca
                if suoi.getbbox():
                    self.prendi(piano["strati"][i - 1]["colore"], di_sicuro=True)
                    for linea in pittore.pezzi(suoi):
                        self.matita.linea(linea)
        manca, quanti = self._manca(piano, dove)
        if quanti > max(60, tutti * 0.4):
            raise ErroreDisegno(f"Paint non prende il colore {piano['strati'][ultimo - 1]['colore']}: il foglio non è più come l'avevo lasciato. "
                                "Forse la finestra si è spostata, lo zoom è cambiato o la matita non è più in mano.")

    def abbozzo(self, passo: int) -> None:
        from . import cornice, pittore
        piano = pittore.abbozzo(self.im, passo, self.tavole if self.tavolozza else None)
        inizio = [0.0, 0]

        def prima(fatti: int) -> None:
            self.dillo(cornice.dice("Faccio l'abbozzo"), not fatti)
            if fatti == 1:
                inizio[:] = _lavorato(), len(self.per_colore)
        self.strati(piano, controlla=False, fino_in_fondo=True, prima=prima)
        self.tratti += piano["tratti"]
        # Il passo dell'abbozzo e' quasi quello dei particolari (sette disegni su Windows 11, 24/12: da un quarto in meno a un ottavo in piu'); se poi
        # non torna, particolari() rifa' i conti.
        if len(piano["strati"]) > 1:
            a_disegnare = _lavorato() - inizio[0] - sum(self.per_colore[inizio[1]:])
            self.velocita = min(4.0, max(0.7, a_disegnare / max(1.0, pittore.durata(piano, 1, cambio=0.0))))

    def particolari(self, cella: int = 1) -> dict:
        """Tutta la foto con la punta fine, alla qualita' scelta; se la qualita' cambia si rifa' il piano da com'e' il foglio in quel momento. Lo
        stesso, una volta, se il PC va molto piu' svelto o piu' piano di come sembrava dall'abbozzo: cosi' si usano tutti i minuti promessi."""
        from . import cornice, pittore
        piano: dict = {}
        fatti, scelta, prima, passati, ricontato = 0, "", self.livello, 0.0, False
        while True:
            self.dillo(cornice.dice("Guardo i particolari della foto"))
            time.sleep(0.3)
            nuovo = pittore.piano(self.im, self.foglio(), self.livello, self.velocita, cella, self.tavole if self.tavolozza else None, self.cambio(),
                                  (self.matita.dentro[1], self.im.height - self.matita.dentro[3]) if self.matita.dentro else (0, 0), passati)
            if piano and pittore.durata(piano, fatti, self.velocita) < pittore.durata(nuovo, 0, self.velocita) and \
                    QUALITA.index(self.livello) < QUALITA.index(prima):
                nuovo = None  # manca meno a finire cosi': si finisce bene e basta
            if nuovo:
                piano, fatti = nuovo, 0
            else:
                ricontato = True
            inizio, gia, presi, quanti, passo, con = _lavorato(), fatti, len(self.per_colore), len(piano["strati"]), self.velocita, self.tavolozza
            tutto = passati + max(1.0, pittore.durata(piano, gia, self.velocita))   # rifatti i conti, la percentuale va avanti da dov'era

            def a_che_punto(fatti: int) -> bool:
                previsto = pittore.durata(piano, gia, cambio=0.0) - pittore.durata(piano, fatti, cambio=0.0)
                if previsto > 20:
                    self.velocita = min(6.0, max(0.6, (_lavorato() - inizio - sum(self.per_colore[presi:])) / previsto))
                resta = pittore.durata(piano, fatti, self.velocita, self.cambio() or None)
                self.dillo(f"{cornice.dice('Dipingo i particolari')}: {max(0, min(99, int(100 - 100 * resta / tutto)))}%, {_quanto_manca(resta)}", fatti == gia)
                return not ricontato and previsto > 20 and resta > 60 and not 0.8 < self.velocita / passo < 1.25
            fatti = self.strati(piano, fatti, controlla=cella == 1, prima=a_che_punto)
            scelta = self.cambiata()
            if fatti >= quanti:
                self.tratti += piano["tratti"]
                return piano
            self.tratti += piano["tratti"] * fatti // quanti
            prima, passati = self.livello, 0.0
            if scelta:
                self.livello = scelta
                self.dillo(cornice.dice("Cambio la qualità"))
            elif self.tavolozza is con:
                ricontato, passati = True, _lavorato() - inizio

    def ritocca(self, piano: dict) -> int:
        """L'ultimo sguardo a tutto il foglio: quello che non e' come nel piano si rifa'. Ritorna i pixel rimasti sbagliati.
        Il disegno ormai c'e': un ritocco che non riesce non lo butta via, a meno che il foglio non si veda proprio piu'."""
        from . import cornice, pittore
        guasto = None
        for _ in range(2):
            ritocchi = pittore.ritocchi(piano, self.foglio(piano["voluto"]))
            if ritocchi["sbagliati"] < 25:
                return ritocchi["sbagliati"]
            self.dillo(cornice.dice("Ultimi ritocchi"))
            try:
                self.strati(ritocchi, fino_in_fondo=True)
            except ErroreDisegno as e:
                guasto = e
                break
        sbagliati = pittore.diversi(self.foglio(piano["voluto"]), piano["voluto"])[1]
        if guasto and sbagliati > self.im.width * self.im.height * 0.2:
            raise guasto
        return sbagliati

    def togli_tavolozza(self, larga: int, alta: int) -> bool:
        """A disegno finito il foglio torna largo e alto come il disegno: si trascina il suo angolo in basso a destra e Paint taglia via la tavolozza.
        Se la misura non viene precisa si annulla e si corregge. False se resta li'."""
        dx, dy = self.intero[2][:2]
        storto = [0, 0]
        for _ in range(5):
            adesso = _misura_scritta()
            if adesso == (larga, alta):
                return True
            if not adesso:
                return False
            img, sx, sy = _schermo()
            x, y = self.ox - dx, self.oy - dy   # dove comincia il foglio
            fuori = _maniglia(img, x + adesso[0] - 1 - sx, y + adesso[1] - 1 - sy, self.posti.get("scala", 1.0)) - 1
            da, a = (x + adesso[0] + fuori, y + adesso[1] + fuori), (x + larga + storto[0], y + alta + storto[1])
            _guardia(self.u, *da)
            self.matita._vai(*da)
            time.sleep(0.15)
            self.matita._vai(*da, 0x0002)
            time.sleep(0.1)
            for i in range(1, 13):
                self.matita._vai(round(da[0] + (a[0] - da[0]) * i / 12), round(da[1] + (a[1] - da[1]) * i / 12))
                time.sleep(0.015)
            time.sleep(0.15)
            self.matita.su()
            time.sleep(0.8)
            nuova = _misura_scritta()
            if nuova == (larga, alta):
                return True
            if nuova and nuova != adesso:
                _tasto("ctrl+z")
                time.sleep(0.5)
                storto = [storto[0] + larga - nuova[0], storto[1] + alta - nuova[1]]
        return False


def _intanto(fai):
    """«fai» in disparte, mentre Paint si apre. Ritorna la funzione che ne aspetta il risultato (None se non e' riuscito: si fa senza)."""
    import threading
    esito: list = []

    def lavoro() -> None:
        with contextlib.suppress(Exception):
            esito.append(fai())
    chi = threading.Thread(target=lavoro, daemon=True)
    chi.start()

    def aspetta():
        chi.join(60)
        return esito[0] if esito else None
    return aspetta


def _prendi_paint(u) -> dict:
    """Un Paint nuovo a tutto schermo, con la matita in mano. Ritorna dove stanno i suoi pulsanti."""
    _PAINT.update(hwnd=0, avvisi=0)
    hwnd = _paint_nuovo(u)
    _PAINT.update(hwnd=hwnd, processo=_processo(u, hwnd))
    _ingrandisci(u, hwnd)
    return _prepara_paint(u)


def disegna(a: dict, avanza=None) -> str:
    """Azione «schermo_disegna»: ricopia la foto (a["immagine"], base64) nella tela di Paint."""
    if not WINDOWS:
        raise ErroreDisegno("Disegnare in Paint si può solo su un PC Windows.")
    from . import cornice, mano, pittore
    inizio = time.time()
    avanza = avanza or (lambda frase: None)
    ULTIMA.clear()
    foto = apri_foto(str(a.get("immagine") or ""))
    dettaglio = str(a.get("dettaglio") or PREDEFINITO).lower()
    if dettaglio not in QUALITA:
        dettaglio = PREDEFINITO
    import ctypes
    u = _user32()
    piccola = foto.copy()
    piccola.thumbnail((1200, 900))
    tavole = _intanto(lambda: pittore.tavole(pittore.senza_grana(piccola)))   # i colori della foto, mentre Paint si apre
    mano.prima_di_agire()
    avanza(cornice.dice("Apro un foglio nuovo in Paint"))
    # Il PC resta sveglio (niente schermo spento o sospensione) finche' Jack disegna.
    stato_sveglio = ctypes.windll.kernel32.SetThreadExecutionState
    stato_sveglio(0x80000000 | 0x00000001 | 0x00000002)  # ES_CONTINUOUS | SYSTEM_REQUIRED | DISPLAY_REQUIRED
    try:
        return _disegna_in_paint(u, foto, dettaglio, avanza, inizio, _prendi_paint(u), tavole())
    finally:
        stato_sveglio(0x80000000)
        _PAINT.update(hwnd=0, disegna=False)


def _disegna_in_paint(u, foto, dettaglio: str, avanza, inizio: float, posti: dict, tavole: list | None) -> str:
    from . import colori, cornice, pittore
    avanza(cornice.dice("Guardo i particolari della foto"))
    area = pittore.LIVELLI[dettaglio].area
    pronto = _foglio_pronto(u, foto, posti, tavole, area)
    if not pronto:
        if posti.get("aperto"):   # il foglio non e' piu' quello bianco: se ne prende un altro, e il primo si chiude (e' di Jack, e non c'e' niente da salvare)
            vecchio = _PAINT["hwnd"]
            posti = _prendi_paint(u)
            u.PostMessageW(vecchio, 0x0010, 0, 0)   # WM_CLOSE
        _adatta_tela(u, foto.width / foto.height, area)
    try:
        posti["scala"] = u.GetDpiForWindow(_PAINT["hwnd"]) / 96
    except Exception:  # noqa: BLE001 - Windows vecchi
        posti["scala"] = 1.0
    _clicca(u, posti["matita"]["x"], posti["matita"]["y"], 0.3)   # aprendo un'immagine Paint puo' cambiare attrezzo
    # La tela PRIMA dello spessore: cambiandolo, Paint mostra per un attimo la punta al centro della tela, e la
    # tela sembrava meta' (prova del 19/12).
    img, sx, sy = _schermo()
    l, t, r, b = _bordi_tela(img, _trova_tela(img))
    misura = _misura_scritta()
    in_piu = pronto["accanto"] if pronto else (0, 0)
    a_sinistra, sopra, a_destra, sotto = _orlo(img, l, t, r, b, misura and (misura[0] - in_piu[0], misura[1] - in_piu[1]))
    l, t, r, b = l - a_sinistra, t - sopra, r + a_destra, b + sotto
    larga, alta = r - l + 1, b - t + 1
    orlo = [s for c_e, s in ((a_sinistra, (0, 0, 1, alta)), (sopra, (0, 0, larga, 1)), (a_destra, (larga - 1, 0, larga, alta)),
                             (sotto, (0, alta - 1, larga, alta))) if c_e]
    if larga < 150 or alta < 150:
        raise ErroreDisegno("Non trovo una tela bianca abbastanza grande in Paint: crea un foglio nuovo (ctrl+n) "
                            "o ingrandisci l'immagine, poi riprova.")
    im, (dx, dy, dw, dh) = adatta(foto, larga, alta)
    im = pittore.senza_grana(im)
    quadro = _Quadro(u, posti, im, sx + l + dx, sy + t + dy, dettaglio, avanza, inizio,
                     [(a - dx, su - dy, c - dx, giu - dy) for a, su, c, giu in orlo],
                     (larga + in_piu[0], alta + in_piu[1], (dx, dy, dw, dh), misura))
    if pronto:
        quadro.tavole, quadro.tavolozza = tavole, _Tavolozza(u, posti, quadro.occhio, quadro.matita, sx + l, sy + t, pronto["dove"])
    _PAINT["disegna"] = True   # da qui, se l'utente usa il PC, si aspetta e si riprende
    pulito = True
    try:
        _spessore(1)
        time.sleep(1.0)  # che sparisca l'anteprima della punta
        quadro.prendi_la_mira()
        # Il trattino di prova (poi annullato) dice quanto e' grossa davvero la punta.
        _spessore(PUNTA_ABBOZZO)
        time.sleep(1.0)
        grossa = _misura_punta(u, (l, t, larga, alta), sx, sy)
        if grossa >= 4:
            quadro.abbozzo(grossa)
            _spessore(1)
            time.sleep(1.0)
        # Senza il cursore dello spessore (un Paint vecchio) si disegna con la punta che c'e'.
        cella = 1 if grossa >= 4 else grossa
        piano = quadro.particolari(cella)
        sbagliati = quadro.ritocca(piano) if cella == 1 else 0
        cornice.frecce(None)
        finito = quadro.foglio(im)
        tutto = quadro.occhio.zona(sx + l, sy + t, larga, alta)
        for dove in orlo:
            tutto.paste((255, 255, 255), dove)
        tutto.paste(finito, (dx, dy))
        if pronto:   # il disegno c'e' gia': se qui qualcosa va storto resta solo la tavolozza accanto
            pulito = False
            with contextlib.suppress(ErroreDisegno):
                pulito = quadro.togli_tavolozza(larga, alta)
    finally:
        cornice.frecce(None)
        quadro.occhio.chiudi()
    secondi = int(time.time() - inizio)
    buf = io.BytesIO()
    finito.save(buf, "JPEG", quality=92)
    visti = colori.a_parole(colori.principali(foto))
    ULTIMA.update(foto=base64.b64encode(buf.getvalue()).decode(), id=_ricorda_disegno(tutto, pulito),
                  qualita=quadro.livello, secondi=secondi, colori=visti)
    return (f"Disegno finito in Paint, qualita' {NOMI_QUALITA[quadro.livello]}: {quadro.colori} colori, {quadro.tratti} tratti "
            f"col mouse, in {secondi // 60} min {secondi % 60} s; il foglio e' {larga}x{alta} px"
            + (f", restano {sbagliati} puntini diversi dal piano" if sbagliati > 200 else "") + ". "
            + ("Un avviso di Windows copriva il foglio: l'ho messo nel centro notifiche. " if _PAINT.get("avvisi") else "")
            + ("" if pulito else "Nel foglio di Paint accanto al disegno e' rimasta la tavolozza dei colori: nel file salvato non c'e'. ")
            + f"Colori della foto, misurati sui pixel: {visti}. Non e' ancora salvato: resta aperto in Paint.")


# ------------------------------------------------------------------ salvare i disegni finiti

def _cartella_disegni():
    from .pc_strumenti import cartella_dati
    return cartella_dati() / "disegni"


def _elenco_disegni() -> list[dict]:
    try:
        return json.loads((_cartella_disegni() / "elenco.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _scrivi_elenco(elenco: list[dict]) -> None:
    (_cartella_disegni() / "elenco.json").write_text(json.dumps(elenco, ensure_ascii=False), encoding="utf-8")


def _ricorda_disegno(foglio, pulito: bool = True) -> str:
    """Una copia esatta del foglio finito, da parte: se l'utente chiude Paint prima di salvarlo, il disegno non e' perso.
    Restano gli ultimi dodici. «pulito»: in Paint c'e' solo il disegno, senza la tavolozza accanto. Ritorna il suo nome («» se non si riesce)."""
    try:
        cartella = _cartella_disegni()
        cartella.mkdir(parents=True, exist_ok=True)
        chi = f"d{int(time.time() * 10)}"
        foglio.save(cartella / f"{chi}.png")
        elenco = _elenco_disegni() + [{"id": chi, "quando": time.time(), "hwnd": _PAINT["hwnd"],
                                       "processo": _PAINT["processo"], "salvato": "", "pulito": pulito}]
        for vecchio in elenco[:-12]:
            (cartella / f"{vecchio['id']}.png").unlink(missing_ok=True)
        _scrivi_elenco(elenco[-12:])
        return chi
    except OSError:
        return ""


def _cartella_immagini():
    """La cartella Immagini vera dell'utente (puo' stare in OneDrive o su un altro disco)."""
    from pathlib import Path
    try:
        import ctypes
        from ctypes import wintypes

        class Guid(ctypes.Structure):
            _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

        immagini = Guid(0x33E28130, 0x4E1E, 0x4676, (ctypes.c_ubyte * 8)(0x83, 0x5A, 0x98, 0x39, 0x5C, 0x3B, 0xC3, 0xBB))
        dove = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(immagini), 0, None, ctypes.byref(dove)) == 0 and dove.value:
            return Path(dove.value)
    except Exception:  # noqa: BLE001 - non e' Windows
        pass
    return Path.home() / "Pictures"


CARTELLA_DISEGNI = "Disegni di Jack"


def _nome_pulito(nome, riserva: str) -> str:
    """Un nome che Windows accetta, senza estensione doppia."""
    nome = re.sub(r"(?i)\.(png|jpe?g|bmp)$", "", " ".join(str(nome or "").split()))
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", nome)
    nome = " ".join(nome.split()).strip(". ")[:80]
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)", nome):
        nome += " disegno"
    return nome or riserva


def _libero(cartella, nome: str):
    """cartella/nome.png, o «nome (2).png» se c'e' gia': un file che esiste non si tocca mai."""
    dove, n = cartella / f"{nome}.png", 2
    while dove.exists():
        dove, n = cartella / f"{nome} ({n}).png", n + 1
    return dove


def _salva_da_paint(u, d: dict, dove) -> bool:
    """«Salva con nome» nel Paint di quel disegno: cosi' anche Paint sa che e' salvato, e chiudendolo non chiede niente. False se quel Paint non
    c'e' piu', se accanto al disegno e' rimasta la tavolozza o se qualcosa non torna (allora si usa la copia)."""
    from . import pc_schermo
    hwnd = int(d.get("hwnd") or 0)
    if not hwnd or not d.get("pulito", True) or hwnd not in _finestre_paint(u) or _processo(u, hwnd) != d.get("processo"):
        return False
    _PAINT.update(hwnd=hwnd, processo=d["processo"])
    try:
        if int(u.GetForegroundWindow() or 0) != hwnd:
            pc_schermo._metti_davanti(hwnd)
            _segna_mio()
            time.sleep(0.5)
        if not _finestra_file(u, SALVA_COME, dove):
            return False
        fine = time.time() + 12
        while time.time() < fine:
            if dove.exists() and dove.stat().st_size > 0:
                time.sleep(0.3)
                return True
            time.sleep(0.1)
        if int(u.GetForegroundWindow() or 0) != hwnd:
            _tasto("esc")
        return False
    except ErroreDisegno:
        return False
    finally:
        _PAINT["hwnd"] = 0


def _sposta(file, nome, cartella) -> str:
    """Un disegno gia' salvato a cui l'utente cambia nome o cartella. Mai sopra un file che c'e' gia'."""
    import shutil
    voluto = _nome_pulito(nome, file.stem) if nome else file.stem
    dentro = cartella or file.parent
    if voluto.lower() == file.stem.lower() and dentro == file.parent:
        return str(file)
    dove = _libero(dentro, voluto)
    try:
        shutil.move(str(file), str(dove))
    except OSError as exc:
        raise ErroreDisegno(f"Non riesco a cambiare nome a {file.name}: forse è aperto in un altro programma.") from exc
    return str(dove)


def salva(a: dict) -> dict:
    """Azione «schermo_salva_disegni»: i disegni finiti diventano file PNG in Immagini, «Disegni di Jack» (o in un'altra
    cartella scelta dall'utente). a["disegni"] = [{"id", "nome"}]; senza id, gli ultimi non ancora salvati, in ordine."""
    from pathlib import Path
    voluti = [v for v in (a.get("disegni") or []) if isinstance(v, dict)]
    elenco = _elenco_disegni()
    if not elenco:
        raise ErroreDisegno("Non c'è nessun disegno da salvare: su questo PC Jack non ne ha ancora finito uno.")
    per_id = {d["id"]: d for d in elenco}
    liberi = [d for d in elenco if not d.get("salvato")] or elenco[-1:]
    if not voluti:
        voluti = [{}]
    da_fare = []
    for v, riserva in zip(voluti, liberi[-len(voluti):] + [None] * len(voluti)):
        d = per_id.get(str(v.get("id") or "")) or riserva
        if d:
            da_fare.append((d, v))
    cartella = Path(os.path.expandvars(os.path.expanduser(str(a.get("cartella") or "").strip().strip('"'))) or ".")
    if not str(a.get("cartella") or "").strip() or not cartella.is_absolute() or gesti_delicati.rete_sconosciuta(str(cartella)):
        cartella = _cartella_immagini() / CARTELLA_DISEGNI
    try:
        cartella.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ErroreDisegno(f"Non riesco a creare la cartella {cartella}.") from exc
    u = _user32() if WINDOWS else None
    salvati = []
    for d, v in da_fare:
        if d.get("salvato") and os.path.exists(d["salvato"]):
            d["salvato"] = _sposta(Path(d["salvato"]), v.get("nome"), cartella if str(a.get("cartella") or "").strip() else None)
            salvati.append(d["salvato"])
            continue
        dove = _libero(cartella, _nome_pulito(v.get("nome"), "Disegno del " + time.strftime("%d-%m-%Y", time.localtime(d["quando"]))))
        if not (u and _salva_da_paint(u, d, dove)):
            copia = _cartella_disegni() / f"{d['id']}.png"
            if not copia.exists():
                raise ErroreDisegno("Il disegno non c'è più: Paint è stato chiuso e non ne ho una copia.")
            dove.write_bytes(copia.read_bytes())
        if not dove.exists() or not dove.stat().st_size:
            raise ErroreDisegno(f"Non sono riuscito a salvare {dove.name} in {cartella}.")
        d["salvato"] = str(dove)
        salvati.append(str(dove))
    _scrivi_elenco(elenco)
    return {"testo": ("Disegno salvato" if len(salvati) == 1 else f"Salvati {len(salvati)} disegni") +
                     " (controllato: " + ("il file c'è" if len(salvati) == 1 else "i file ci sono") + "): " + "; ".join(salvati) + ".",
            "file": salvati, "cartella": str(cartella)}


def _fuori_dal_foglio(punti: list, detti: list) -> str:
    """In un programma da disegno, una linea coi punti tutti fuori dal foglio. Un'AI contava dall'angolo del foglio: il tratto partiva dal desktop, accanto a Paint, e davanti restava quello
    (24/12/2026). Un cursore a scorrimento si trascina fuori dal foglio, ma ha due punti e parte dentro la finestra. "" = va bene."""
    from . import pc_schermo, posto
    finestra, zona = posto._davanti(), pc_schermo._zona_davanti()
    try:
        chi = f"{os.path.basename(str(posto._programma(finestra) or '').replace(chr(92), '/'))} {str(posto._titolo(finestra) or '').rsplit(' - ', 1)[-1]}"
        f = foglio(finestra, zona) if DA_DISEGNO.search(chi) else None
    except Exception:  # noqa: BLE001 - lo schermo non si lascia fotografare
        return ""
    if not f or any(f[0] - 6 <= x <= f[2] + 6 and f[1] - 6 <= y <= f[3] + 6 for x, y in punti):
        return ""
    if len(punti) == 2 and zona[0] <= punti[0][0] < zona[2] and zona[1] <= punti[0][1] < zona[3]:
        return ""
    x0, y0, x1, y1 = pc_schermo._nei_punti_di_jack(f)
    spostati = [[round(float(p[0]) + x0), round(float(p[1]) + y0)] for p in detti]
    pronti = f" Se li contavi dall'angolo del foglio, sono questi: {str(spostati[:12]).replace(' ', '')}." if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in spostati) else ""
    return f"NON DISEGNATO: quei punti sono tutti fuori dal foglio, che va da {x0}, {y0} (in alto a sinistra) a {x1}, {y1} (in basso a destra).{pronti}"


def trascina(a: dict) -> str:
    """Azione «schermo_trascina»: tieni premuto e passa per i punti (coordinate di Jack, come pc_clicca)."""
    from . import mano, pc_guardia, pc_schermo
    punti = a.get("punti") or []
    if not isinstance(punti, list) or len(punti) < 2:
        raise ErroreDisegno("Servono almeno due punti [[x, y], [x, y], ...].")
    reali = [pc_schermo._punto_jack(p[0], p[1]) for p in punti[:400]]
    pg = pc_schermo._pg()
    pc_schermo._porta(lambda _dati: reali[0], 0.3, punto=reali[0])
    if fuori := _fuori_dal_foglio(reali, punti[:400]):
        raise ErroreDisegno(fuori)
    pc_guardia.trascina(reali, a, pc_schermo._bottone(a.get("tasto")))
    pc_schermo.riscontro.prima()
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
