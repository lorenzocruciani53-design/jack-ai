"""Jack usa un computer con Linux: mouse, tastiera, finestre, programmi e pulsanti veri, come su Windows e sul Mac (23/12/2026).

Ha le stesse funzioni di app/mac.py, con le stesse risposte: chi usa lo schermo non deve sapere dove si trova (vedi app/strato.py).
- mouse, tastiera, finestre e appunti: app/linux_x11.py;
- pulsanti, campi e menu: app/linux_voci.py, l'accessibilita' di Linux;
- quali programmi ci sono e come si aprono: app/linux_programmi.py;
- le scritte dentro un'immagine: tesseract, se c'e'.
Vale per ogni distribuzione e ogni scrivania (GNOME, KDE, Cinnamon, Xfce, MATE): niente e' scritto per una sola.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import time

from . import linux_programmi, linux_voci, linux_x11
from .linux_programmi import APP_ITALIANE, app_browser, app_installate, apri, apri_app, browser_predefinito, cartella_browser, lancia  # noqa: F401
from .linux_x11 import chiudi, fermo_da, incolla, metti_davanti, mouse_premuto, posizione, riquadri, schermi, scrivi_appunti, sua_domanda  # noqa: F401
from .mac import ErroreMac, FailSafeException


def altrove() -> bool:
    """Siamo su questo sistema, e non su Windows? (vedi strato.py)"""
    return True


def wayland() -> bool:
    """Lo schermo nuovo di Linux: ogni programma vede solo se stesso, e per guardare e toccare gli altri serve il permesso dell'utente."""
    return os.environ.get("XDG_SESSION_TYPE") == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY"))


def foto_dal_portale(z: tuple):
    raise ErroreMac("Questo Linux non lascia fotografare lo schermo.")


def schermo_permesso() -> bool:
    return True


def controlla_schermo() -> None:
    """Su Linux con X11 non c'e' un permesso da dare."""


def controlla_accessibilita() -> None:
    """Uguale."""


def su_uno_schermo(x: float, y: float) -> bool:
    try:
        return any(a <= x < a + w and b <= y < b + h for a, b, w, h in schermi())
    except Exception:  # noqa: BLE001
        return True


def sposta(x: int, y: int) -> None:
    linux_x11.muovi(x, y)


# ------------------------------------------------------------------ finestre

def finestre() -> list[dict]:
    return linux_x11.finestre()


def nome_finestra(f: dict) -> str:
    """Come si chiama una finestra per Jack: «Titolo — Programma»."""
    titolo, app = f.get("titolo") or "", f.get("app") or ""
    if not titolo or titolo == app:
        return app
    return titolo if app.lower() in titolo.lower() else f"{titolo} — {app}"


def finestra_davanti() -> str:
    try:
        tutte = finestre()
    except ErroreMac:
        return ""
    return nome_finestra(tutte[0]) if tutte else ""


# ------------------------------------------------------------------ mouse e tastiera, come pyautogui

def combinazione(tasti) -> list[str]:
    """Una combinazione pensata per Windows diventa quella che fa la stessa cosa qui: win+r (Esegui) e' alt+f2, la ricerca e' il tasto Windows da solo."""
    nomi = [str(t).strip().lower() for t in tasti if str(t).strip()]
    nomi = ["win" if t in ("cmd", "command", "super", "winleft", "windows") else t for t in nomi]
    resto = [t for t in nomi if t != "win"]
    if "win" in nomi and resto == ["r"]:
        return ["alt", "f2"]
    if "win" in nomi and resto in (["s"], ["q"]):
        return ["win"]
    return list(dict.fromkeys(nomi))


def descrivi(tasti: list[str]) -> str:
    return "+".join(tasti)


class Mano:
    """Le stesse funzioni di pyautogui che usa pc_schermo. «scroll» prende le unita' di Windows (120 = una tacca)."""

    PAUSE = 0.05
    KEY_NAMES = linux_x11.NOMI_TASTI
    _BOTTONI = {"left": 1, "middle": 2, "right": 3}

    def __init__(self, failsafe: bool = True):
        self.FAILSAFE = failsafe

    def _controlla(self) -> None:
        if self.FAILSAFE:
            x, y = posizione()
            if x <= 0 and y <= 0:
                raise FailSafeException("Mouse nell'angolo in alto a sinistra: stop d'emergenza.")

    def _pausa(self) -> None:
        if self.PAUSE:
            time.sleep(self.PAUSE)

    def moveTo(self, x, y, *_a, **_k):  # noqa: N802 - stesso nome di pyautogui
        self._controlla()
        linux_x11.muovi(int(x), int(y))
        self._pausa()

    def click(self, x=None, y=None, clicks: int = 1, interval: float = 0.1, button: str = "left", **_k):
        self._controlla()
        if x is not None and y is not None:
            linux_x11.muovi(int(x), int(y))
            time.sleep(0.02)  # il pulsante sotto si accorge che il mouse e' arrivato
        b = self._BOTTONI.get(button, 1)
        for n in range(max(1, int(clicks or 1))):
            if n:
                time.sleep(min(interval, 0.15))
            linux_x11.tasto_mouse(b, True)
            time.sleep(0.015)
            linux_x11.tasto_mouse(b, False)
        self._pausa()

    def doubleClick(self, x=None, y=None, **k):  # noqa: N802
        self.click(x, y, clicks=2, **k)

    def mouseDown(self, x=None, y=None, button: str = "left", **_k):  # noqa: N802
        self._controlla()
        if x is not None and y is not None:
            linux_x11.muovi(int(x), int(y))
        linux_x11.tasto_mouse(self._BOTTONI.get(button, 1), True)

    def mouseUp(self, x=None, y=None, button: str = "left", **_k):  # noqa: N802
        if x is not None and y is not None:
            linux_x11.muovi(int(x), int(y))
        linux_x11.tasto_mouse(self._BOTTONI.get(button, 1), False)  # sempre, anche con lo stop d'emergenza: mai lasciare il tasto premuto
        self._controlla()
        self._pausa()

    def dragTo(self, x, y, duration: float = 0.4, button: str = "left", **_k):  # noqa: N802
        self._controlla()
        x0, y0 = posizione()
        passi = max(4, int(duration / 0.02))
        linux_x11.tasto_mouse(self._BOTTONI.get(button, 1), True)
        try:
            for i in range(1, passi + 1):  # a piccoli passi: i programmi devono vederlo muoversi
                linux_x11.muovi(round(x0 + (x - x0) * i / passi), round(y0 + (y - y0) * i / passi))
                time.sleep(duration / passi)
        finally:
            linux_x11.tasto_mouse(self._BOTTONI.get(button, 1), False)
        self._pausa()

    def scroll(self, quanto, *_a, **_k):
        self._controlla()
        tacche = float(quanto) / 120
        for _ in range(max(1, round(abs(tacche)))):
            linux_x11.tasto_mouse(4 if tacche > 0 else 5, True)
            linux_x11.tasto_mouse(4 if tacche > 0 else 5, False)
            time.sleep(0.006)
        self._pausa()

    def write(self, testo: str, interval: float = 0.0, **_k):
        self._controlla()
        linux_x11.batti(str(testo), interval)
        self._pausa()

    def press(self, tasto: str, **_k):
        return self.hotkey(tasto)

    def hotkey(self, *tasti, **_k) -> list[str]:
        self._controlla()
        reali = linux_x11.premi(combinazione(tasti))
        self._pausa()
        return reali


# ------------------------------------------------------------------ pulsanti e campi

def _quella_davanti() -> dict:
    tutte = finestre()
    if not tutte:
        raise ErroreMac("Non vedo nessuna finestra davanti.")
    return tutte[0]


def interroga(limite: int = 600, nascosti: bool = False, secondi: float = 3.0, finestra: int = 0) -> dict:
    """I pulsanti, i campi e i testi della finestra davanti (o di quella col numero «finestra»), come su Windows. Un programma che non risponde da' un elenco
    vuoto: lo si legge dall'immagine."""
    f = next((w for w in finestre() if w["numero"] == finestra), None) if finestra else _quella_davanti()
    if f is None:
        raise ErroreMac("Quella finestra non c'e' piu'.")
    try:
        fuori = linux_voci.interroga(f, limite, nascosti, secondi)
    except ErroreMac:  # niente accessibilita': lo dice gia' sistema.racconta, e le scritte si leggono dall'immagine
        fuori = None
    fuori = {**(fuori or {"app": f["app"], "elementi": []}), "finestra": nome_finestra(f)}
    if not nascosti and not finestra:
        fuori["elementi"] = _con_i_riquadri(fuori["elementi"])
    return fuori


def _voce_pulita(t: str) -> str:
    """«{ e Automatic» -> «Automatic» (il pallino della scelta, letto come lettere), «Salva Ctrl+S» -> «Salva»."""
    t = re.sub(r"\s+(?:(?:Ctr[li]|Alt|Shift|Maiusc|Super|Strg|Mai)\s*\+.*|F\d{1,2})$", "", t.strip())
    segno = re.match(r"(?:[^\w\s]+\s+)+(?:\w\s+(?=\w{3}))?", t)
    return t[segno.end():] if segno and len(t) - segno.end() > 2 else t


_MUTI: dict = {}   # l'ultimo riquadro letto dall'immagine: (dove, la sua immagine) -> le voci


def _voci_scritte(righe: list[tuple], x: float, y: float, w: float) -> list[dict]:
    """Le voci di un menu dalle scritte lette nella sua immagine: su ogni riga quella piu' a sinistra (a destra c'e' la scorciatoia), senza contare il pallino o la
    spunta davanti."""
    file: list[list] = []
    for t, a, b, _c, d in sorted(righe[:80], key=lambda r: r[2] + r[4] / 2):
        if file and abs(file[-1][0] - (b + d / 2)) < 7:
            file[-1][1].append((a, b + d / 2, _voce_pulita(t)))
        else:
            file.append([b + d / 2, [(a, b + d / 2, _voce_pulita(t))]])
    fuori = []
    for _c, pezzi in file:
        buoni = sorted(p for p in pezzi if len(re.sub(r"\W", "", p[2])) > 1)
        if buoni:
            fuori.append({"n": buoni[0][2], "t": "MenuItem", "x": round(x + w / 2), "y": round(y + buoni[0][1]), "p": False, "v": "", "c": False, "s": "",
                          "su": True, "img": True})
    return fuori


def _raddrizza(voci: list[dict], riquadro: tuple) -> None:
    """GTK 4 conta il posto delle voci di un menu dal pulsante che lo apre, non da dove il menu si vede: 138 punti piu' in la', sulla Calcolatrice di Ubuntu 24.04.
    Il riquadro invece si sa dov'e': le voci si rimettono li' dentro."""
    x, y, w, h = riquadro
    a, b, c, d = (min(e["z"][0] for e in voci), min(e["z"][1] for e in voci), max(e["z"][2] for e in voci), max(e["z"][3] for e in voci))
    if c - a > w + 4 or d - b > h + 4 or a >= x - 2 and b >= y - 2 and c <= x + w + 2 and d <= y + h + 2:
        return
    dx, dy = round(x + w / 2 - (a + c) / 2), round(y + h / 2 - (b + d) / 2)
    for e in voci:
        e["detto"] = (e["x"], e["y"])
        e["x"], e["y"], e["z"] = e["x"] + dx, e["y"] + dy, (e["z"][0] + dx, e["z"][1] + dy, e["z"][2] + dx, e["z"][3] + dy)


def _con_i_riquadri(elementi: list[dict]) -> list[dict]:
    """Il menu del tasto destro dei programmi di KDE (e di tanti altri) non dice le sue voci a nessuno, quelli di certi programmi di GNOME ci sono ma senza nome, o
    solo in parte: si leggono dall'immagine, come fa una persona."""
    from . import foto, pc_testo
    voci: list[dict] = []
    try:
        aperti, su = riquadri()[:3], [e for e in elementi if e.get("su") and e.get("z")]
        if len(aperti) == 1 and su:
            _raddrizza(su, aperti[0])
        for x, y, w, h in aperti:
            dentro = [e for e in elementi if e.get("su") and x <= e["x"] <= x + w and y <= e["y"] <= y + h]
            if dentro and any(e["n"] for e in dentro):
                continue
            img = foto.prendi(x, y, w, h)
            chiave = (x, y, img.size, hash(img.tobytes()))
            if chiave not in _MUTI:
                _MUTI.clear()
                _MUTI[chiave] = _voci_scritte(pc_testo.righe(img), x, y, w)
            for v in _MUTI[chiave]:
                sua = next((e for e in dentro if not e["n"] and abs(v["y"] - e["y"]) < 11), None)
                if sua:
                    sua["n"] = v["n"]
                else:
                    voci.append(dict(v))
    except Exception:  # noqa: BLE001 - senza lettore di scritte resta l'elenco di prima
        pass
    return [*voci, *elementi]


def campo_col_cursore() -> dict | None:
    return linux_voci.campo_col_cursore(_quella_davanti())


def voci_menu(massimo: int = 600, secondi: float = 2.5) -> list[dict]:
    try:
        return linux_voci.voci_menu(_quella_davanti(), massimo, secondi)
    except ErroreMac:
        return []


dai_il_cursore, senza_clic, metti, imposta = linux_voci.dai_il_cursore, linux_voci.senza_clic, linux_voci.metti, linux_voci.imposta
premi_menu, si_legge = linux_voci.premi_menu, linux_voci.si_legge


# ------------------------------------------------------------------ le scritte dentro un'immagine

_LETTORE: dict = {}
NIENTE_LETTORE = ("su questo computer manca il lettore di scritte: si aggiunge con «tesseract-ocr» (Ubuntu, Debian, Mint) o «tesseract» (Fedora, Arch), "
                  "dal negozio dei programmi o dal terminale")


def _lettore() -> tuple[str, str]:
    """(tesseract, le lingue da leggere): quella dei menu, l'inglese e l'italiano, quelle che ci sono."""
    if "chi" not in _LETTORE:
        chi = shutil.which("tesseract")
        if not chi:
            raise ErroreMac(NIENTE_LETTORE)
        r = subprocess.run([chi, "--list-langs"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL, env=linux_programmi.ambiente())
        ci_sono = set((r.stdout + r.stderr).split())
        sua = {"it": "ita", "en": "eng", "fr": "fra", "de": "deu", "es": "spa", "pt": "por", "nl": "nld", "pl": "pol", "ro": "ron", "ru": "rus", "uk": "ukr", "tr": "tur"}
        codice = (os.environ.get("LANGUAGE") or os.environ.get("LC_ALL") or os.environ.get("LANG") or "")[:2]
        lingue = [x for x in dict.fromkeys([sua.get(codice, ""), "ita", "eng"]) if x in ci_sono]
        _LETTORE.update(chi=chi, lingue="+".join(lingue[:2]) or "eng")
    return _LETTORE["chi"], _LETTORE["lingue"]


def _striscia(grigi: bytes, largo: int, alto: int, da: int, a: int, fuori: list) -> None:
    chi, lingue = _lettore()
    testa = f"P5\n{largo} {a - da}\n255\n".encode()
    r = subprocess.run([chi, "stdin", "stdout", "-l", lingue, "--psm", "11", "--dpi", "110", "tsv"], input=testa + grigi[da * largo:a * largo], capture_output=True,
                       timeout=20, env={**linux_programmi.ambiente(), "OMP_THREAD_LIMIT": "1"})
    righe: dict = {}
    for riga in r.stdout.decode("utf-8", "replace").splitlines()[1:]:
        c = riga.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip() or float(c[10]) < 25:
            continue
        x, y, w, h = (int(v) for v in c[6:10])
        righe.setdefault(tuple(c[1:5]), []).append((c[11].strip(), x, y + da, w, h))
    fuori.extend(righe.values())


def parole(grigi: bytes, largo: int, alto: int) -> list[list[tuple]]:
    """Le scritte di un'immagine in grigio, riga per riga: [(parola, x, y, larghezza, altezza), ...]. A strisce, tante insieme quanti sono i processori: una
    schermata intera tutta di fila costerebbe secondi. Le strisce si sovrappongono: una riga a meta' tra due la legge intera una delle due."""
    _lettore()
    quante = max(1, min(os.cpu_count() or 1, 6, alto // 160))
    passo, sopra = alto / quante, 36
    strisce = [(max(0, round(i * passo) - sopra), min(alto, round((i + 1) * passo) + sopra)) for i in range(quante)]
    pezzi: list[list] = [[] for _ in strisce]
    fili = [threading.Thread(target=_striscia, args=(grigi, largo, alto, da, a, pezzi[i]), daemon=True) for i, (da, a) in enumerate(strisce)]
    for f in fili:
        f.start()
    for f in fili:
        f.join(25)
    righe: list[list[tuple]] = []
    for i, pezzo in enumerate(pezzi):
        for riga in pezzo:
            mezzo = sum(p[2] + p[4] / 2 for p in riga) / len(riga)
            if i * passo <= mezzo < (i + 1) * passo or (i == quante - 1 and mezzo >= i * passo):  # ogni riga la da' la striscia che ha il suo centro
                righe.append(sorted(riga, key=lambda p: p[1]))
    return sorted(righe, key=lambda r: (r[0][2], r[0][1]))


