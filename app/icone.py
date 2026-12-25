"""I pulsanti fatti solo di un disegno. Quando il programma non dice come si chiamano, una persona ci passa sopra col mouse e legge il suggerimento che compare: qui si fa lo stesso.

Prima Jack non li metteva nemmeno nell'elenco: in un gestionale con la barra fatta di sole icone diceva che «Nuovo cliente» non c'era (25/12/2026). Adesso sa che ci sono, e quando gli serve una
cosa che non trova per nome ci passa sopra lui, una volta per programma. I nomi letti restano finche' Jack e' acceso: l'icona si riconosce dal disegno, e da li' in poi e' un pulsante come gli altri.

Anche le icone che il programma disegna da solo e di cui non dice niente (i gestionali di una volta, quelli in Java): si trovano nell'immagine, nella barra in alto o di fianco. Il suggerimento
puo' essere una finestrella di Windows, un riquadro disegnato dentro alla finestra, o una frase nella riga in fondo: si guarda in tutti e tre i posti. Non si clicca mai.

Gira sul PC dell'utente."""
from __future__ import annotations

import os
import re
import threading
import time
from collections import OrderedDict

from . import mano, parole_pc, pc_pagina
from .strato import mac

WINDOWS = os.name == "nt"
MASSIMO, TEMPO = 30, 14.0             # icone in un giro al massimo, e secondi
PRIMA_VOLTA, DOPO = 1.2, 0.8          # quanto si aspetta un suggerimento: Windows ci mette quasi mezzo secondo
MUTE = 4                              # le prime quattro non dicono niente: quel programma non ha suggerimenti
LATO = (10, 130)
_TIPI = ("Button", "SplitButton", "CheckBox", "RadioButton", "TabItem", "MenuItem")
_QUANTO = 14                          # il disegno ridotto a 14 punti per 14
_NOTE: OrderedDict[str, list[dict]] = OrderedDict()   # programma -> icone gia' guardate: {"w", "h", "f": disegno, "dove": (x, y) nella finestra, "fin": (largo, alto), "n": nome, "a": il resto, "img"}
_MUTI: dict[str, float] = {}          # programma -> quando si e' visto che i suoi suggerimenti non ci sono: per un po' non si riprova
RIPROVA = 1800.0
_DETTE: dict[str, set] = {}           # chat -> programmi di cui in questa richiesta si e' gia' detto che ci sono icone senza nome
_CHIAVE = threading.Lock()


# ------------------------------------------------------------------ quali sono

def senza_nome(dati: dict | None) -> list[dict]:
    """I pulsanti che il programma dice, ma senza dire come si chiamano."""
    fuori = []
    for e in (dati or {}).get("elementi") or []:
        z = e.get("z")
        if e.get("t") in _TIPI and not str(e.get("n") or "").strip() and z and not any(e.get(k) for k in ("cornice", "testa", "b", "casella", "cella")) \
                and all(LATO[0] <= lato <= LATO[1] for lato in (z[2] - z[0], z[3] - z[1])):
            fuori.append(e)
    return fuori


def impronta(img) -> tuple:
    """Com'e' fatto il disegno: i suoi punti, ridotti e contati dal colore che ha intorno, e la sua forma senza i colori. Il bordo non conta: sotto il mouse, o premuto, si colora.
    () = non c'e' disegnato niente."""
    p = img.convert("RGB").resize((_QUANTO, _QUANTO)).tobytes()
    righe, fondo = range(_QUANTO), []
    for c in range(3):
        bordo = sorted(p[3 * (y * _QUANTO + x) + c] for y in righe for x in righe if y in (1, _QUANTO - 2) or x in (1, _QUANTO - 2))
        fondo.append(bordo[len(bordo) // 2])
    colori = tuple(p[3 * (y * _QUANTO + x) + c] - fondo[c] for y in righe[1:-1] for x in righe[1:-1] for c in range(3))
    quanto = [max(abs(colori[i]), abs(colori[i + 1]), abs(colori[i + 2])) for i in range(0, len(colori), 3)]
    alto = max(quanto)
    return (colori, tuple(v / alto if v > 0.18 * alto else 0.0 for v in quanto)) if alto > 12 else ()


def _distanza(a: tuple, b: tuple) -> float:
    """0 = lo stesso disegno, 1 = niente in comune."""
    return sum(abs(x - y) for x, y in zip(a, b)) / max(0.01, sum(map(abs, a)) + sum(map(abs, b)))


# Misurato sulle icone di Windows (25/12/2026): la stessa col mouse sopra, premuta o in negativo e' distante al massimo 0,07 nella forma; due diverse che si somigliano (righe allineate a sinistra e
# al centro) 0,06. Prima «uguali» ne confondeva una su cento, e in un programma in Qt Jack ha premuto «Invia per posta» al posto di «Stampa elenco».
def _uguali(a: tuple, b: tuple) -> bool:
    """La stessa icona, ovunque sia."""
    return bool(a and b) and _distanza(a[1], b[1]) <= 0.045 and _distanza(a[0], b[0]) <= 0.12


def _somiglia(a: tuple, b: tuple) -> bool:
    """La stessa forma, anche accesa, premuta o grigia: basta solo quando e' anche nello stesso posto."""
    return bool(a and b) and _distanza(a[1], b[1]) <= 0.1


def _sopra(z: tuple) -> bool:
    """Il mouse sta su quel pulsante: allora e' acceso, e il disegno non e' piu' quello di prima."""
    try:
        x, y = mano._cursore()
        return z[0] <= x <= z[2] and z[1] <= y <= z[3]
    except Exception:  # noqa: BLE001
        return False


def _nota(note: list[dict], z: tuple, f: tuple | None, finestra: tuple) -> dict | None:
    """L'icona gia' guardata che e' questa. Senza immagine (la finestra sta dietro) si riconosce solo dal posto, e solo se la finestra e' grande come allora; se l'immagine c'e' si guarda sempre:
    nello stesso posto basta la forma, da un'altra parte dev'essere lei."""
    w, h, dove = z[2] - z[0], z[3] - z[1], (z[0] - finestra[0], z[1] - finestra[1])
    grandi = [n for n in note if abs(n["w"] - w) <= 2 and abs(n["h"] - h) <= 2]
    qui = [n for n in grandi if abs(n["dove"][0] - dove[0]) <= 6 and abs(n["dove"][1] - dove[1]) <= 6 and (n["fin"] == (finestra[2] - finestra[0], finestra[3] - finestra[1]) if f is None else _somiglia(n["f"], f))]
    if qui or not f:
        return qui[-1] if qui else None
    vicine = [n for n in grandi if _uguali(n["f"], f)]
    return vicine[0] if vicine and len({n["n"] for n in vicine}) == 1 and not vicine[0].get("img") else None


# ------------------------------------------------------------------ l'immagine

def _foto(z: tuple):
    from . import foto
    return foto.prendi(int(z[0]), int(z[1]), max(1, int(z[2] - z[0])), max(1, int(z[3] - z[1])))


def _ritaglio(img, z: tuple, da: tuple):
    f = img.width / max(1, da[2] - da[0])
    q = tuple(round(v * f) for v in (z[0] - da[0], z[1] - da[1], z[2] - da[0], z[3] - da[1]))
    return img.crop((max(0, q[0]), max(0, q[1]), min(img.width, q[2]), min(img.height, q[3]))) if q[2] > 0 and q[3] > 0 and q[0] < img.width and q[1] < img.height else None


def _senza_righe(netto, lunghe: int):
    """I bordi senza le righe dritte e lunghe: la cornice che certi programmi (quelli in Java) mettono attorno a ogni pulsante, e che li attacca tutti in un pezzo solo."""
    from PIL import Image, ImageChops
    riga = re.compile(rb"\xff{%d,}+" % lunghe)

    def via(img):
        return Image.frombytes("L", img.size, b"".join(riga.sub(lambda m: bytes(len(m[0])), img.crop((0, y, img.width, y + 1)).tobytes()) for y in range(img.height)))
    in_piedi = via(netto.transpose(Image.Transpose.TRANSPOSE)).transpose(Image.Transpose.TRANSPOSE)
    return ImageChops.darker(via(netto), in_piedi)


def _pezzi(img, raggio: int, lunghe: int = 0) -> list[tuple]:
    """Le macchie staccate di un'immagine: ogni disegno, ogni scritta, col suo riquadro. «lunghe»: le righe dritte lunghe almeno cosi' non contano."""
    from PIL import ImageFilter
    netto = img.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 34 else 0)
    if lunghe:
        netto = _senza_righe(netto, lunghe)
    netto.paste(0, (0, 0, netto.width, 1))
    netto.paste(0, (0, 0, 1, netto.height))
    netto.paste(0, (netto.width - 1, 0, netto.width, netto.height))
    netto.paste(0, (0, netto.height - 1, netto.width, netto.height))
    punti, largo = netto.filter(ImageFilter.MaxFilter(2 * raggio + 1)).tobytes(), img.width
    padre: list[int] = []
    zone: list[list[int]] = []

    def capo(i: int) -> int:
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    sopra: list[tuple[int, int, int]] = []
    for y in range(img.height):
        riga, k = [], 0
        for m in re.finditer(rb"\xff+", punti[y * largo:(y + 1) * largo]):
            a, b, chi = m.start(), m.end(), -1
            while k < len(sopra) and sopra[k][1] <= a:
                k += 1
            for sa, _sb, quale in sopra[k:]:
                if sa >= b:
                    break
                c = capo(quale)
                if chi < 0:
                    chi = c
                elif c != chi:
                    padre[c] = chi
                    q, r = zone[chi], zone[c]
                    zone[chi] = [min(q[0], r[0]), min(q[1], r[1]), max(q[2], r[2]), max(q[3], r[3])]
            if chi < 0:
                chi = len(padre)
                padre.append(chi)
                zone.append([a, y, b, y + 1])
            else:
                q = zone[chi]
                zone[chi] = [min(q[0], a), q[1], max(q[2], b), y + 1]
            riga.append((a, b, chi))
        sopra = riga
    return [(z[0] + raggio, z[1] + raggio, z[2] - raggio, z[3] - raggio) for i, z in enumerate(zone) if padre[i] == i]


def _tocca(a: tuple, b: tuple) -> float:
    """Quanta parte di «a» sta dentro «b»."""
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h) / max(1, (a[2] - a[0]) * (a[3] - a[1])) if w > 0 and h > 0 else 0.0


def disegnate(img, coperte=(), scritte=(), f: float = 1.0) -> list[tuple]:
    """Le icone che si vedono nella barra in alto, o in quella di fianco, e che il programma non dice: i loro riquadri, in punti dell'immagine. Una barra sono almeno tre disegni della
    stessa taglia, in fila: un disegno da solo, una foto o una scritta no. «coperte»: quello di cui si sa gia' il nome, che conta per fare la fila (di sei, le ultime due) ma non si
    ridice; «scritte»: dove il lettore di testo ha letto qualcosa."""
    g, u = img if img.mode == "L" else img.convert("L"), max(1.0, f)
    return _in_barra(g, u, coperte, scritte, 0) or _in_barra(g, u, coperte, scritte, round(30 * u))   # la seconda volta senza le cornici dei pulsanti


def _in_barra(g, u: float, coperte, scritte, lunghe: int) -> list[tuple]:
    fuori: list[tuple] = []
    gia = lambda z: any(_tocca(z, c) > 0.45 for c in coperte)  # noqa: E731
    for zona, di_fianco in (((0, 0, g.width, min(g.height, round(240 * u))), False), ((0, 0, min(g.width, round(110 * u)), g.height), True)):
        trovate = []
        for z in _pezzi(g.crop(zona), max(2, round(2 * u)), lunghe):
            w, h = z[2] - z[0], z[3] - z[1]
            if 9 * u <= w <= 70 * u and 9 * u <= h <= 70 * u and 0.35 <= w / h <= 2.8 and not any(_tocca(z, c) > 0.45 for c in (*scritte, *fuori)):
                trovate.append(z)
        lungo = 0 if di_fianco else 1     # in una barra in alto conta che siano alla stessa altezza
        for z in sorted(trovate, key=lambda q: (q[1], q[0])):
            if any(z is x for x in fuori):
                continue
            mezzo, taglia = (z[lungo] + z[lungo + 2]) / 2, max(z[2] - z[0], z[3] - z[1])
            fila = [q for q in trovate if abs((q[lungo] + q[lungo + 2]) / 2 - mezzo) <= 7 * u and 0.5 <= max(q[2] - q[0], q[3] - q[1]) / max(1, taglia) <= 2]
            fila.sort(key=lambda q: q[1 - lungo])
            vicini = [b[1 - lungo] - a[3 - lungo] for a, b in zip(fila, fila[1:])]
            if len(fila) >= 3 and sum(1 for v in vicini if v <= 70 * u) >= 2:
                fuori += [q for q in fila if not any(q is x for x in fuori)]
    fuori = [z for z in fuori if not gia(z)]
    return sorted(fuori, key=lambda q: (round((q[1] + q[3]) / 2 / (12 * u)), q[0]))[:MASSIMO]


# ------------------------------------------------------------------ il suggerimento

def _finestrelle() -> dict[int, tuple]:
    """Le finestre piccole in vista: {quale: (classe, sinistra, alto, destra, basso)}. Un suggerimento di Windows e' una di queste, anche quando lascia passare i clic."""
    if not WINDOWS or mac.altrove():
        return {}
    import ctypes
    from ctypes import wintypes
    u, fuori, mio = ctypes.windll.user32, {}, os.getpid()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(h, _l):
        w = wintypes.HWND(h)
        if u.IsWindowVisible(w):
            r, di = wintypes.RECT(), wintypes.DWORD()
            u.GetWindowThreadProcessId(w, ctypes.byref(di))
            if di.value != mio and u.GetWindowRect(w, ctypes.byref(r)) and 12 <= r.right - r.left <= 900 and 8 <= r.bottom - r.top <= 320:
                nome = ctypes.create_unicode_buffer(128)
                u.GetClassNameW(w, nome, 128)
                fuori[int(h)] = (nome.value, r.left, r.top, r.right, r.bottom)
        return True

    u.EnumWindows(una, 0)
    return fuori


def _dice(h: int, classe: str, zona: tuple) -> str:
    """Quello che c'e' scritto in quella finestrella: lo dice lei, o lo si legge guardandola."""
    if re.search(r"(?i)tooltips_class32|hint", classe):
        import ctypes
        from ctypes import wintypes
        testo, quanto = ctypes.create_unicode_buffer(1024), ctypes.c_size_t()
        ctypes.windll.user32.SendMessageTimeoutW(wintypes.HWND(h), 0x000D, 1024, testo, 0x0002, 300, ctypes.byref(quanto))
        if testo.value.strip():
            return testo.value
    try:
        from . import elementi
        if elementi._ascolta(h, 0.4):
            U, auto, _u = elementi._uia()
            radice = auto.ElementFromHandle(h)
            dentro = radice.FindAll(U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_TextControlTypeId))
            nomi = [dentro.GetElement(i).CurrentName or "" for i in range(min(dentro.Length, 8))]
            if radice.CurrentControlType == U.UIA_ToolTipControlTypeId and (radice.CurrentName or "").strip():
                nomi = nomi if any(n.strip() for n in nomi) and radice.CurrentName not in nomi else [radice.CurrentName]
            if testo := "\n".join(dict.fromkeys(n.strip() for n in nomi if n.strip())):
                return testo
    except Exception:  # noqa: BLE001 - non risponde, si e' gia' chiusa: resta l'immagine
        pass
    return _scritto(_foto(zona))


def _scritto(img) -> str:
    """Quello che c'e' scritto in un'immagine piccola. Attaccata al bordo una lettera si legge male o per niente («alva tuto»): intorno ci va un po' di vuoto del colore del fondo, che e' quello
    piu' frequente (nell'angolo c'e' la cornice nera). Se quello che si legge non sembra una scritta («ect•na», «tam n a e») si riprova a un'altra grandezza."""
    from PIL import Image

    from . import pc_testo
    prima = ""
    try:
        img = img.convert("RGB")
        largo = Image.new("RGB", (img.width + 24, img.height + 24), max(img.getcolors(img.width * img.height))[1])
        largo.paste(img, (12, 12))
        for quanto in (3.0, 2.0, 4.0):
            testo = "\n".join(r[0] for r in pc_testo.righe(largo, quanto) if re.search(r"[^\W\d_]", r[0]))
            if testo and not _illeggibile(testo):
                return testo
            prima = prima or testo
    except Exception:  # noqa: BLE001 - senza lettore di scritte
        pass
    return prima


def _illeggibile(testo: str) -> bool:
    parole = re.findall(r"[^\W\d_]+", testo)
    return bool(re.search(r"[^\w\s.,:;'’()\[\]+/&%\-–—…!?\"«»#@€$*=]", testo)) or sum(1 for p in parole if len(p) == 1 and p.lower() not in "aeioyà") >= 3


def _detto_li(x: int, y: int) -> str:
    """La scritta che sta in quel punto, detta dal programma: quando la dice lui non c'e' da leggerla nell'immagine."""
    if not WINDOWS or mac.altrove():
        return ""
    try:
        from ctypes import wintypes

        from . import elementi, posto
        if not elementi._ascolta(posto._sotto(x, y), 0.3):
            return ""
        U, auto, _u = elementi._uia()
        e = auto.ElementFromPoint(wintypes.POINT(int(x), int(y)))
        r = e.CurrentBoundingRectangle
        if e.CurrentControlType in (U.UIA_TextControlTypeId, U.UIA_EditControlTypeId, U.UIA_ToolTipControlTypeId) and r.bottom - r.top <= 60 and r.left <= x <= r.right and r.top <= y <= r.bottom:
            return (e.CurrentName or "").strip()[:200]
    except Exception:  # noqa: BLE001 - non risponde, o li' non c'e' niente: si guarda l'immagine
        pass
    return ""


def _riga_intera(img, q: tuple, f: float) -> tuple:
    """La scritta di cui e' cambiato un pezzo, tutta: dove prima c'era «Pronto» e adesso c'e' «Salva tutto», le lettere uguali non sono cambiate."""
    alto, basso = max(0, q[1] - round(3 * f)), min(img.height, q[3] + round(3 * f))
    a, b = q[0], q[2]
    pezzi = _pezzi(img.convert("L").crop((0, alto, img.width, basso)), max(2, round(5 * f)))
    for z in [p for p in pezzi if p[2] >= a - 2 and p[0] <= b + 2]:
        a, b = min(a, z[0]), max(b, z[2])
    return max(0, a - 2), alto, min(img.width, b + 2), basso


def _cambiato(prima, dopo, z: tuple, da: tuple) -> str:
    """Un suggerimento disegnato dentro la finestra: che cosa e' comparso vicino al mouse, o nella riga in fondo, da quando il mouse non c'era. Il pulsante stesso, che si accende, non conta."""
    from PIL import ImageChops
    if prima is None or dopo is None or prima.size != dopo.size:
        return ""
    f = prima.width / max(1, da[2] - da[0])
    qui = tuple(round(v * f) for v in (z[0] - da[0], z[1] - da[1], z[2] - da[0], z[3] - da[1]))
    diverso = ImageChops.difference(prima.convert("L"), dopo.convert("L")).point(lambda v: 255 if v > 22 else 0)
    diverso.paste(0, (max(0, qui[0] - 3), max(0, qui[1] - 3), min(diverso.width, qui[2] + 3), min(diverso.height, qui[3] + 3)))
    vicino = (max(0, round(qui[0] - 330 * f)), max(0, round(qui[1] - 90 * f)), min(diverso.width, round(qui[2] + 420 * f)), min(diverso.height, round(qui[3] + 130 * f)))
    fondo = (0, max(0, diverso.height - round(46 * f)), diverso.width, diverso.height)
    for zona, massimo in ((vicino, 150 * f), (fondo, 46 * f)):
        if zona[2] - zona[0] < 10 or zona[3] - zona[1] < 8:
            continue
        dove = diverso.crop(zona).getbbox()
        if dove and 16 * f <= dove[2] - dove[0] and 7 * f <= dove[3] - dove[1] <= massimo:
            q = (max(0, zona[0] + dove[0] - 4), max(0, zona[1] + dove[1] - 4), min(dopo.width, zona[0] + dove[2] + 4), min(dopo.height, zona[1] + dove[3] + 4))
            if testo := _detto_li(da[0] + round((q[0] + q[2]) / 2 / f), da[1] + round((q[1] + q[3]) / 2 / f)):
                return testo
            if testo := _scritto(dopo.crop(_riga_intera(dopo, q, f) if massimo <= 46 * f else q)):
                return testo
    return ""


def pulito(testo) -> tuple[str, str]:
    """(il nome, il resto): «Salva (Ctrl+S)\\nSalva il documento» -> («Salva», «Ctrl+S, Salva il documento»)."""
    righe = [r for r in (" ".join(x.split()) for x in str(testo or "").splitlines()) if re.search(r"[^\W\d_]", r)]
    if not righe:
        return "", ""
    nome, tasti = righe[0], ""
    if m := re.fullmatch(r"([^()\[\]]{2,90}+)[(\[]([^()\[\]]{1,30}+)[)\]]\s*+:?", nome):
        nome, tasti = m[1], m[2]
    nome = nome.strip(" .:;-–—…")
    if len(nome) > 70:
        nome, coda = nome[:70].rsplit(" ", 1)[0], nome
        righe = [nome, coda, *righe[1:]]
    return nome, ", ".join(dict.fromkeys(x for x in (tasti, *righe[1:]) if x and x != nome))[:120]


def _vicina(zona: tuple, x: int, y: int) -> bool:
    return zona[0] - 260 <= x <= zona[2] + 260 and zona[1] - 90 <= y <= zona[3] + 90


def _suggerimento(z: tuple, base, da: tuple, fisse: dict, ultima: tuple | None, tempo: float) -> tuple[str, tuple | None]:
    """Quello che compare col mouse fermo su «z»: (che cosa dice, quale finestrella era)."""
    x, y, inizio, guardata = (z[0] + z[2]) // 2, (z[1] + z[3]) // 2, time.time(), 0.0
    while (passati := time.time() - inizio) < tempo and not mano.toccato():
        for h, q in _finestrelle().items():
            if fisse.get(h) == q or (h, q) == ultima or not _vicina(q[1:], x, y):
                continue
            if testo := _dice(h, q[0], q[1:]):
                return testo, (h, q)
        if passati > 0.45 and time.time() - guardata > 0.2:
            guardata = time.time()
            if testo := _cambiato(base, _foto(da), z, da):
                time.sleep(0.12)   # finisce di comparire
                return _cambiato(base, _foto(da), z, da) or testo, ultima
        time.sleep(0.05)
    return "", ultima


# ------------------------------------------------------------------ il giro

def _liscio(t) -> str:
    return " ".join(re.findall(r"[^\W_]+", str(t or "").lower()))


def proprio_quella(nome, voluto) -> bool:
    """«Salva» e' quello che cerca chi vuole «salva»: le stesse parole, o la stessa cosa in un'altra lingua."""
    a, b = _liscio(nome), _liscio(voluto)
    return bool(a and b) and (a == b or parole_pc.netto(nome) in parole_pc.altre_lingue(str(voluto)))


def e_quella(nome, voluto) -> bool:
    """Lei, o una che ha dentro le stesse parole («Nuovo cliente» per chi vuole «cliente»): vale solo quando le icone si sono guardate tutte, perche' accanto a «Elimina tutto» c'e' «Elimina»."""
    a, b = _liscio(nome), _liscio(voluto)
    return proprio_quella(nome, voluto) or bool(a and b) and f" {b} " in f" {a} " and not pc_pagina.un_altra_azione(nome, voluto, "button")


def _quasi(nome, voluto) -> bool:
    """«Salva tuto» letto nell'immagine e' «Salva tutto»: le stesse parole, e in una sola manca (o avanza) una lettera in mezzo. «Cliente» e «Clienti» sono due cose."""
    a, b = _liscio(nome).split(), _liscio(voluto).split()
    diverse = [(p, q) if len(p) < len(q) else (q, p) for p, q in zip(a, b) if p != q]
    if not a or len(a) != len(b) or len(diverse) != 1:
        return False
    corta, lunga = diverse[0]
    return len(corta) >= 4 and len(lunga) == len(corta) + 1 and corta[0] == lunga[0] and corta[-1] == lunga[-1] and any(lunga[:i] + lunga[i + 1:] == corta for i in range(1, len(corta)))


# Sotto questi nomi girano programmi che non c'entrano niente fra loro: chi e' lo dice il titolo. (25/12/2026: due programmi in Python, e i nomi delle icone del primo finivano sul secondo)
_OSPITI = re.compile(r"(?:python|java|powershell|pwsh|electron|node|mshta|applicationframehost|[wc]script|msaccess|dotnet|wine|rundll32|autohotkey|msedgewebview2|jp2launcher|chrome|msedge|firefox|opera|brave|vivaldi|"
                     r"iexplore|wish|tclsh|ruby|perl|unity|love)[\w.\-]*")
_BROWSER = re.compile(r"(?:google chrome|chromium|microsoft\S? edge|edge|mozilla firefox|firefox|opera|brave|vivaldi|safari|internet explorer|personale|profilo \w*|profile \w*|lavoro|work|personal)")


def _chi(dati: dict) -> str:
    app, titolo = re.sub(r"\.exe$", "", str(dati.get("app") or "").strip().lower()), " ".join(re.sub(r"\d+", "", str(dati.get("finestra") or "")).lower().split())
    if not app or not _OSPITI.fullmatch(app):
        return app or titolo[-40:]
    pezzi = [p.strip(" *•●") for p in re.split(r"\s[-–—|]\s", titolo)]
    while len(pezzi) > 1 and (not pezzi[-1] or _BROWSER.fullmatch(pezzi[-1])):
        pezzi.pop()
    return f"{app}|{pezzi[-1][-60:]}"


def _via_di_li(dati: dict, finestra: tuple) -> None:
    """Il mouse fermo su un'icona tiene aperto il suo suggerimento, che copre quelle accanto e si legge come se fosse un campo: lo si porta sulla barra del titolo, e si aspetta che sparisca."""
    try:
        x, y = mano._cursore()
    except Exception:  # noqa: BLE001
        return
    alta = _barra_del_titolo(dati, finestra)
    in_barra = finestra[0] <= x <= finestra[2] and finestra[1] + alta <= y <= finestra[3] and (y - finestra[1] <= 280 or x - finestra[0] <= 130)
    if not in_barra and not any(_sopra(e["z"]) for e in senza_nome(dati)):
        return
    aperte = {h for h, q in _finestrelle().items() if _vicina(q[1:], x, y)}
    if not mano.vai((finestra[0] + finestra[2]) // 2, finestra[1] + alta // 2 if alta >= 16 else (finestra[1] + finestra[3]) // 2, 0.08):
        return
    mano.mio()
    fine = time.time() + 0.45
    while aperte & set(_finestrelle()) and time.time() < fine:
        time.sleep(0.04)
    time.sleep(0.12)   # la riga in fondo, o un riquadro disegnato, torna com'era


def _zona(dati: dict) -> tuple | None:
    from . import posto
    z = posto._zona(int(dati.get("hwnd") or 0) or posto._davanti())
    return tuple(int(v) for v in z) if z and z[2] - z[0] > 60 and z[3] - z[1] > 40 else None


def _segna(chi: str, nota: dict) -> None:
    with _CHIAVE:
        note = _NOTE.setdefault(chi, [])
        note[:] = [n for n in note if not (n["w"] == nota["w"] and n["h"] == nota["h"] and n["dove"] == nota["dove"] and n["fin"] == nota["fin"])][-119:]
        note.append(nota)
        _NOTE.move_to_end(chi)
        while len(_NOTE) > 60:
            _NOTE.popitem(last=False)


def _giro(chi: str, quali: list[tuple[tuple, bool, int]], finestra: tuple, voluto: str, fine: float) -> bool:
    """Passa sopra a ognuna e si segna che cosa dice. True = trovata quella voluta: ci si ferma li'."""
    from . import elementi
    base, fisse, ultima, mute = _foto(finestra), _finestrelle(), None, 0
    fatte: list[tuple] = []
    for z, img, volte in quali:
        if time.time() > fine or elementi._fermato() or mano.toccato():
            break
        pezzo = _ritaglio(base, z, finestra)
        f = impronta(pezzo) if pezzo and pezzo.width > 3 and pezzo.height > 3 else ()
        if any(_uguali(f, g) and abs(z[0] - q[0]) <= 8 for g, q in fatte):   # la stessa icona a ogni riga di un elenco
            continue
        if not mano.vai((z[0] + z[2]) // 2, (z[1] + z[3]) // 2, 0.12):
            break
        testo, ultima = _suggerimento(z, base, finestra, fisse, ultima, PRIMA_VOLTA if not fatte else DOPO)
        fatte.append((f, z))
        nome, altro = pulito(testo)
        if voluto and _quasi(nome, voluto):
            nome = str(voluto)[:1].upper() + str(voluto)[1:]
        _segna(chi, {"volte": volte, "w": z[2] - z[0], "h": z[3] - z[1], "f": f, "dove": (z[0] - finestra[0], z[1] - finestra[1]), "fin": (finestra[2] - finestra[0], finestra[3] - finestra[1]),
                     "n": nome, "a": altro, "img": img})
        if voluto and proprio_quella(nome, voluto):
            return True
        mute = 0 if nome else mute + 1
        if mute >= MUTE and mute == len(fatte):
            _MUTI[chi] = time.time()
            break
    mano.mio()
    return False


def scopri(voluto: str = "", dati: dict | None = None) -> tuple[bool, list[str]]:
    """Il giro col mouse sulle icone senza nome della finestra davanti: (trovata quella voluta, i nomi letti in questo programma). Senza «voluto»: tutte. Una gia' guardata non si riguarda.
    Va chiamata da chi ha il turno del mouse."""
    from . import riscontro
    dati = dati or riscontro.ultimo_letto() or {}
    finestra = _zona(dati) if dati else None
    chi = _chi(dati) if dati else ""
    if not finestra or not chi or mano.toccato():
        return False, []
    if time.time() - _MUTI.get(chi, -RIPROVA) < RIPROVA:
        return False, nomi(chi)
    fine, trovata = time.time() + TEMPO, False
    try:
        _via_di_li(dati, finestra)
        for passo in ("dette", "disegnate"):
            base = _foto(finestra)
            if passo == "dette":
                zone = [tuple(e["z"]) for e in senza_nome(dati)]
            else:
                zone = _da_vedere(base, dati, finestra)
            for volta in (1, 2):
                nuove, note = [], _NOTE.get(chi) or []
                for z in zone:
                    pezzo = _ritaglio(base, z, finestra)
                    f = impronta(pezzo) if pezzo and pezzo.width > 3 and pezzo.height > 3 else ()
                    gia = _nota(note, z, f, finestra) if f else None
                    if f and (not gia or voluto and not gia["n"] and gia.get("volte", 2) < 2):   # dove non c'e' disegnato niente non c'e' un'icona; una rimasta muta fra le altre si riguarda una volta
                        nuove.append((z, passo == "disegnate", 2 if gia else 1))
                if not nuove or volta == 2 and (len(nuove) > 5 or chi in _MUTI or mano.toccato() or time.time() > fine):
                    break
                if _giro(chi, nuove[:MASSIMO], finestra, voluto, fine):
                    trovata = True
                if trovata or not voluto or any(proprio_quella(n["n"], voluto) for n in _NOTE.get(chi) or []):
                    break
            if trovata or voluto and any(proprio_quella(n["n"], voluto) for n in _NOTE.get(chi) or []):
                trovata = True
                break
            if chi in _MUTI or not voluto and passo == "dette" and zone:   # chi ha detto le sue icone non ne ha altre disegnate
                break
        _via_di_li(dati, finestra)
    except Exception as exc:  # noqa: BLE001 - schermo bloccato, niente foto: si va avanti senza
        print(f"[icone] giro interrotto: {type(exc).__name__}: {exc}")
    return trovata or bool(voluto) and any(e_quella(n["n"], voluto) for n in _NOTE.get(chi) or []), nomi(chi)


def _da_vedere(base, dati: dict, finestra: tuple) -> list[tuple]:
    """Le icone disegnate dal programma di cui l'elenco non dice niente, in punti dello schermo."""
    from . import pc_testo
    f = base.width / max(1, finestra[2] - finestra[0])
    qui = lambda z: tuple((v - finestra[i % 2]) * f for i, v in enumerate(z))  # noqa: E731
    coperte = [qui(e["z"]) for e in dati.get("elementi") or [] if e.get("z") and (e["z"][2] - e["z"][0]) * (e["z"][3] - e["z"][1]) < 60_000
               and e.get("t") in (*_TIPI, "Edit", "ComboBox", "ListItem", "DataItem", "TreeItem", "Hyperlink")]
    alto = base.crop((0, 0, base.width, min(base.height, round(260 * f))))
    try:
        # una fila di icone il lettore la prende per lettere molto larghe («R O E m»): non e' una scritta
        scritte = [(x, y, x + w, y + h) for t, x, y, w, h in pc_testo.righe(alto) if (n := len(re.findall(r"[^\W_]", t))) >= 3 and w <= 1.3 * n * h]
    except Exception:  # noqa: BLE001 - senza lettore di scritte non c'e' nemmeno chi legge i suggerimenti
        return []
    cima = _barra_del_titolo(dati, finestra) * f
    return [tuple(round(v / f + finestra[i % 2]) for i, v in enumerate(z)) for z in disegnate(base, coperte, scritte, f) if z[1] >= cima]


def _barra_del_titolo(dati: dict, finestra: tuple) -> int:
    """Quanto e' alta la cornice: li' ci sono riduci, ingrandisci e chiudi, che non sono icone del programma."""
    from . import a_vista
    try:
        return max(0, a_vista._dentro(int(dati.get("hwnd") or 0), finestra)[1] - finestra[1])
    except Exception:  # noqa: BLE001
        return 0


# ------------------------------------------------------------------ nell'elenco

def nomi(chi: str) -> list[str]:
    return list(dict.fromkeys(n["n"] for n in _NOTE.get(chi) or [] if n["n"]))


def nomina(dati: dict, dietro: bool = False) -> dict:
    """Le icone gia' guardate prendono il nome letto allora. «vero» = quello che dice il programma, per ritrovarle. «dietro»: la finestra non e' davanti, e l'immagine non c'e'."""
    chi = _chi(dati)
    note = [n for n in _NOTE.get(chi) or [] if n["n"]]
    if not note:
        return dati
    try:
        finestra = _zona(dati)
        mute, viste = senza_nome(dati), [n for n in note if n.get("img")]
        if not finestra or not mute and (dietro or not viste):
            return dati
        base, accesa = None if dietro else _foto(finestra), []
        for e in mute:
            pezzo = _ritaglio(base, e["z"], finestra) if base else None
            if (base is None or pezzo and pezzo.width > 3 and pezzo.height > 3) and (n := _nota(note, e["z"], impronta(pezzo) if pezzo else None, finestra)):
                e.update(vero=e.get("n") or "", n=n["n"], **({"nota": n["a"]} if n["a"] else {}))
                accesa += [(n["n"], e["z"])] if _sopra(e["z"]) else []
        nuove = []
        for n in viste if base else ():
            z = (finestra[0] + n["dove"][0], finestra[1] + n["dove"][1], finestra[0] + n["dove"][0] + n["w"], finestra[1] + n["dove"][1] + n["h"])
            pezzo = _ritaglio(base, z, finestra)
            if pezzo and pezzo.width > 3 and pezzo.height > 3 and _somiglia(impronta(pezzo), n["f"]) and not any(_tocca(q["z"], z) > 0.5 for q in (*nuove, *(e for e in dati["elementi"] if e.get("z") and e["t"] in _TIPI and e["n"]))):
                accesa += [(n["n"], z)] if _sopra(z) else []
                nuove.append({"n": n["n"], "t": "Button", "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": "", "c": False, "s": "", "img": True, "frase": n["n"],
                              **({"nota": n["a"]} if n["a"] else {})})
        if accesa and not dietro:   # il suggerimento dell'icona che sta sotto il mouse, scritto nella riga in fondo o in un riquadro, non e' un campo ne' un pulsante
            voci = [e for e in dati["elementi"] if not (e["t"] in ("Text", "Edit") and e.get("z") and any(_liscio(e["n"]) == _liscio(n) and _tocca(e["z"], z) < 0.5 for n, z in accesa))]
            dati = {**dati, "elementi": voci} if len(voci) < len(dati["elementi"]) else dati
        if nuove:
            return {**dati, "elementi": [*nuove, *dati["elementi"]]}
    except Exception as exc:  # noqa: BLE001 - schermo bloccato: l'elenco resta quello di prima
        print(f"[icone] nomi non rimessi: {type(exc).__name__}: {exc}")
    return dati


def forse_detta_in_fondo(e: dict, dati: dict | None) -> bool:
    """Quella scritta sta nella riga in fondo alla finestra, e il mouse e' fermo su una barra: puo' essere la spiegazione di un'icona, e cliccarla non fa niente (25/12/2026: «Cestina»)."""
    finestra = _zona(dati) if dati and e.get("t") == "Text" and e.get("z") else None
    if not finestra or e["z"][3] < finestra[3] - 60 or e["z"][3] - e["z"][1] > 46:
        return False
    alta = _barra_del_titolo(dati, finestra)
    return _sopra((finestra[0], finestra[1] + alta, finestra[2], finestra[1] + 280)) or _sopra((finestra[0], finestra[1] + alta, finestra[0] + 130, finestra[3] - 60))


def da_capo(chat: str) -> None:
    """Una richiesta nuova: che ci sono icone senza nome si puo' ridire."""
    _DETTE.pop(chat or "", None)


def spiega(dati: dict, chat: str) -> str:
    """Nell'elenco, una volta per richiesta e per programma: ci sono icone di cui non si sa il nome, e come si usano."""
    chi, note = _chi(dati), _NOTE.get(_chi(dati)) or []
    quante = len(senza_nome(dati))
    if not chi or not quante or len(note) >= quante or chi in _DETTE.setdefault(chat or "", set()):
        return ""
    if len(_DETTE) > 200:
        _DETTE.clear()
        _DETTE[chat or ""] = set()
    _DETTE[chat or ""].add(chi)
    return (f"({'C’e’ un pulsante fatto' if quante == 1 else f'Ci sono {quante} pulsanti fatti'} solo di un disegno, senza nome: non {'e’' if quante == 1 else 'sono'} in elenco. Se quello che serve non e' qui sopra, "
            "chiamalo lo stesso con pc_clicca_elemento, «nome» = quello che deve fare («Nuovo cliente»): ci passo sopra io col mouse e leggo come si chiamano.)").replace("’", "'")


def racconta(voluto: str, letti: list[str]) -> str:
    """Dopo il giro, se quella voluta non c'e'."""
    if not letti:
        return ""
    return (f" Ho passato il mouse sulle icone senza nome: dicono {', '.join(f'«{n[:50]}»' for n in letti[:MASSIMO])}. Se una di queste fa quello che serve, cliccala con quel nome"
            + (f"; se no «{str(voluto)[:50]}» qui non c'e'." if voluto else "."))
