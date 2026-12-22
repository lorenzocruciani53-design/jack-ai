"""Jack Code: lo schermo del PC, il mouse e la tastiera.

Gira SUL PC dell'utente (dentro Jack.exe o nell'app di Jack sul PC), come app/pc_strumenti.py, che
gli passa le azioni che iniziano per «schermo_». Due usi:

- Jack usa il computer (strumenti pc_* in Jack Code): guarda lo schermo, clicca, scrive, preme
  tasti, scorre, legge i pulsanti veri della finestra (accessibilita' di Windows o del Mac) e apre programmi.
  Sul Mac mouse, tastiera, finestre e pulsanti passano da app/mac.py (Quartz e accessibilita' del Mac).
  Mentre lo fa si vede la cornice animata con i passaggi (app/cornice.py); «Ferma Jack» o Esc lo
  fermano e per un minuto non puo' piu' toccare niente. Se l'utente prende il mouse, Jack aspetta
  (app/mano.py).
- Il telefono guarda e usa lo schermo (Jack Code › Schermo), come AnyDesk: un fotogramma alla
  volta, solo mentre la pagina e' aperta; niente viene salvato. Anche qui la cornice lo dice a chi
  e' davanti al PC, che puo' fermarlo.

Servono mss, Pillow e pyautogui (dentro Jack.exe ci sono); senza, Jack lo dice invece di rompersi.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import threading
import time

from . import cornice, mac, mano

LARGO_JACK = 1280        # larghezza dello screenshot che guarda Jack (le sue coordinate sono queste)
LARGO_DIRETTA = 1280     # massimo per la diretta sul telefono
MAX_TESTO = 5000
WINDOWS = os.name == "nt"
PROGRAMMI = (".exe", ".bat", ".cmd", ".ps1", ".vbs", ".msi", ".com", ".scr", ".lnk", ".jar", ".reg",
             ".command", ".sh", ".pkg")  # gli ultimi: script e installazioni del Mac
# Un sito, anche senza https:// davanti: web.whatsapp.com non e' un programma «.com».
SITO = re.compile(r"(?i)^(https?://|www\.)|^[a-z0-9-]+(\.[a-z0-9-]+)*\.(com|it|org|net|eu|io|app|dev|co|ai|me|tv|"
                  r"info|gov|edu|uk|de|fr|es|ch)(/\S*)?$")
_BROWSER = {"chrome": (r"Google\Chrome", "chrome.exe"), "edge": (r"Microsoft\Edge", "msedge.exe")}


class ErroreSchermo(Exception):
    pass


class _Fermato(Exception):
    pass


# ------------------------------------------------------------------ componenti

def disponibile() -> bool:
    try:
        import mss  # noqa: F401
        from PIL import Image  # noqa: F401
    except Exception:  # noqa: BLE001
        return False
    return True


def _pg(failsafe: bool = True):
    if mac.SU_MAC:  # sul Mac le stesse funzioni, fatte con Quartz (tasti e scorciatoie del Mac)
        m = mac.Mano(failsafe)
        m._controlla()  # subito: permesso Accessibilita' e stop d'emergenza, prima di muovere il cursore
        return m
    try:
        import pyautogui
    except Exception as exc:  # noqa: BLE001
        raise ErroreSchermo("Su questo PC manca il componente per mouse e tastiera: aggiorna Jack.") from exc
    pyautogui.FAILSAFE = failsafe  # per Jack: mouse nell'angolo in alto a sinistra = stop
    pyautogui.PAUSE = 0.06
    pyautogui.MINIMUM_SLEEP = 0.01
    return pyautogui


def _cattura():
    """Lo schermo principale come immagine Pillow, e dove sta (left, top, width, height)."""
    try:
        import mss
        from PIL import Image
    except Exception as exc:  # noqa: BLE001
        raise ErroreSchermo("Su questo PC mancano i componenti per vedere lo schermo: aggiorna Jack.") from exc
    if mac.SU_MAC:
        mac.controlla_schermo()  # senza il permesso si vedrebbe solo lo sfondo
    try:
        with mss.mss() as sct:
            mon = sct.monitors[1]
            grezzo = sct.grab(mon)
    except Exception as exc:  # noqa: BLE001 - PC bloccato, schermo spento
        raise ErroreSchermo("Non riesco a vedere lo schermo: forse il PC è bloccato o lo schermo è spento.") from exc
    img = Image.frombytes("RGB", grezzo.size, grezzo.bgra, "raw", "BGRX")
    return img, (mon["left"], mon["top"], mon["width"], mon["height"])


def _cursore() -> tuple[int, int] | None:
    if mac.SU_MAC:
        try:
            return mac.posizione()
        except Exception:  # noqa: BLE001
            return None
    if not WINDOWS:
        return None
    import ctypes
    from ctypes import wintypes
    p = wintypes.POINT()
    return (p.x, p.y) if ctypes.windll.user32.GetCursorPos(ctypes.byref(p)) else None


def finestre_aperte() -> list[str]:
    if mac.SU_MAC:
        try:
            nomi = [mac.nome_finestra(w) for w in mac.finestre()]
        except Exception:  # noqa: BLE001
            return []
        return [("» " if i == 0 else "") + n for i, n in enumerate(dict.fromkeys(nomi))][:25]
    try:
        import pygetwindow
        titoli = [t.strip() for t in pygetwindow.getAllTitles() if t and t.strip()]
        attiva = pygetwindow.getActiveWindow()
        nome_attiva = attiva.title.strip() if attiva and attiva.title else ""
    except Exception:  # noqa: BLE001
        return []
    visti, out = set(), []
    for t in titoli:
        if t not in visti and t not in ("Program Manager",):
            visti.add(t)
            out.append(("» " if t == nome_attiva else "") + t)
    return out[:25]


def finestra_davanti() -> str:
    """Il titolo della finestra in primo piano (per capire se Invio manda un messaggio). Sul Mac «Titolo — App»."""
    if mac.SU_MAC:
        return mac.finestra_davanti()
    if not WINDOWS:
        return ""
    import ctypes
    u = ctypes.windll.user32
    h = u.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(512)
    u.GetWindowTextW(h, buf, 512)
    return buf.value.strip()


def _metti_davanti(hwnd: int) -> bool:
    """Windows non lascia rubare il primo piano a un programma in sottofondo: ci si aggancia per un
    attimo alla finestra che e' davanti adesso, come fa Alt+Tab. Sul Mac «hwnd» e' il numero della finestra."""
    if mac.SU_MAC:
        return mac.metti_davanti(hwnd)
    import ctypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    if u.IsIconic(hwnd):
        u.ShowWindow(hwnd, 9)  # ripristina se ridotta a icona
    davanti = u.GetForegroundWindow()
    suo = u.GetWindowThreadProcessId(davanti, None)
    mio = k.GetCurrentThreadId()
    agganciato = bool(suo and suo != mio and u.AttachThreadInput(mio, suo, True))
    try:
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
    finally:
        if agganciato:
            u.AttachThreadInput(mio, suo, False)
    if u.GetForegroundWindow() != hwnd:  # ultimo tentativo: un Alt «finto» sblocca SetForegroundWindow
        u.keybd_event(0x12, 0, 0, 0)
        u.keybd_event(0x12, 0, 2, 0)
        u.SetForegroundWindow(hwnd)
    time.sleep(0.3)
    return u.GetForegroundWindow() == hwnd


def finestre(a: dict) -> str:
    """Le finestre aperte e, se richiesto, quella da mettere davanti (per usare cio' che e' gia' aperto)."""
    cerca = " ".join(str(a.get("porta_davanti") or "").split()).lower()
    if mac.SU_MAC:
        return _finestre_mac(cerca)
    if not WINDOWS:
        raise ErroreSchermo("Le finestre si leggono solo su Windows e sul Mac.")
    try:
        import pygetwindow
        tutte = [w for w in pygetwindow.getAllWindows() if w.title and w.title.strip()
                 and w.title.strip() != "Program Manager" and w.visible]
    except Exception as exc:  # noqa: BLE001
        raise ErroreSchermo("Non riesco a leggere le finestre aperte: usa pc_guarda_schermo.") from exc
    if cerca:
        trovate = [w for w in tutte if cerca in w.title.lower()]
        if not trovate:
            elenco = "\n".join(f"- {w.title.strip()[:90]}" for w in tutte[:25])
            return (f"Nessuna finestra aperta con «{cerca}» nel titolo (se e' una scheda di un browser, metti davanti "
                    f"il browser e cerca la scheda con pc_elementi). Finestre aperte:\n{elenco}")
        w = trovate[0]
        mano.prima_di_agire()
        riuscito = _metti_davanti(int(w._hWnd))
        mano.mio()
        if not riuscito:
            return (f"Ho provato a mettere davanti «{w.title.strip()[:90]}» ma Windows non me l'ha lasciato fare: "
                    "cliccala nella barra delle applicazioni (pc_elementi o pc_guarda_schermo per trovarla).")
        altre = f" (ce ne sono altre {len(trovate) - 1} simili)" if len(trovate) > 1 else ""
        return f"Ora e' davanti «{w.title.strip()[:90]}»{altre}." + _dopo(3.0)
    davanti = finestra_davanti()
    righe = [("» " if w.title.strip() == davanti else "- ") + w.title.strip()[:90] for w in tutte[:30]]
    return "Finestre aperte (» = quella davanti):\n" + "\n".join(righe)


def _finestre_mac(cerca: str) -> str:
    """Come finestre(), sul Mac: i nomi sono «Titolo — App» (senza «Registrazione schermo» solo l'app)."""
    tutte = [(w, mac.nome_finestra(w)) for w in mac.finestre()]
    if not tutte:
        return "Sul Mac non vedo finestre aperte (forse sono tutte ridotte nel Dock): aprila con pc_apri."
    if cerca:
        trovate = [(w, n) for w, n in tutte if cerca in n.lower()]
        if not trovate:
            elenco = "\n".join(f"- {n[:90]}" for _, n in tutte[:25])
            return (f"Nessuna finestra aperta con «{cerca}» nel nome (se e' una scheda di un browser, metti davanti il "
                    f"browser e cerca la scheda con pc_elementi). Finestre aperte:\n{elenco}")
        w, n = trovate[0]
        mano.prima_di_agire()
        riuscito = mac.metti_davanti(w["numero"])
        mano.mio()
        if not riuscito:
            return (f"Ho provato a mettere davanti «{n[:90]}» ma il Mac non me l'ha lasciato fare: cliccala nel Dock "
                    "(pc_guarda_schermo per trovarla).")
        altre = f" (ce ne sono altre {len(trovate) - 1} simili)" if len(trovate) > 1 else ""
        return f"Ora e' davanti «{n[:90]}»{altre}." + _dopo(3.0)
    righe = [("» " if i == 0 else "- ") + n[:90] for i, (_, n) in enumerate(tutte[:30])]
    nota = ("" if any(w["titolo"] for w, _ in tutte) else "\n(Il Mac non dice i titoli delle finestre senza il permesso "
            "«Registrazione schermo»: qui ci sono solo le app.)")
    return "Finestre aperte (» = quella davanti):\n" + "\n".join(righe) + nota


# ------------------------------------------------------------------ profili di Chrome e Edge

def _cartella_browser(browser: str) -> Path | None:
    from pathlib import Path
    if mac.SU_MAC:
        cartella = Path(mac.cartella_browser(browser))
        return cartella if cartella.is_dir() else None
    base = os.environ.get("LOCALAPPDATA") or ""
    cartella = Path(base) / _BROWSER[browser][0] / "User Data"
    return cartella if base and cartella.is_dir() else None


def profili(browser: str = "chrome") -> list[dict]:
    """I profili (account) del browser, dal file «Local State»: nome, email e cartella."""
    cartella = _cartella_browser(browser)
    if not cartella:
        return []
    try:
        dati = json.loads((cartella / "Local State").read_text(encoding="utf-8"))
        cache = dati["profile"]["info_cache"]
    except Exception:  # noqa: BLE001
        return []
    return [{"cartella": k, "nome": str(v.get("name") or "").strip(), "email": str(v.get("user_name") or "").strip()}
            for k, v in sorted(cache.items())]


def _email_corta(email: str) -> str:
    """Nell'elenco basta riconoscerla: l'indirizzo intero non serve (chi lo scrive per intero viene capito lo stesso)."""
    nome, chiocciola, dominio = email.partition("@")
    return f"{nome[:3]}…@{dominio}" if chiocciola else ""


def _descrivi_profili(browser: str, elenco: list[dict]) -> str:
    righe = [f"- {p['nome'] or p['cartella']}" + (f" ({_email_corta(p['email'])})" if p["email"] else "") for p in elenco]
    return f"Profili di {browser.title()}:\n" + "\n".join(righe)


def _trova_profilo(browser: str, cercato: str) -> dict:
    elenco = profili(browser)
    if not elenco:
        raise ErroreSchermo(f"Non trovo i profili di {browser.title()} su questo PC: aprilo senza profilo.")
    c = re.sub(r"\s*\(.*?\)\s*$", "", cercato.replace("…", "")).strip().lower() or cercato.strip().lower()
    esatti = [p for p in elenco if c in (p["nome"].lower(), p["email"].lower(), p["cartella"].lower())]
    simili = esatti or [p for p in elenco if c and (c in p["nome"].lower() or c in p["email"].lower())]
    if len(simili) == 1:
        return simili[0]
    perche = "Ce n'e' piu' d'uno simile" if simili else f"Nessun profilo «{cercato}»"
    raise ErroreSchermo(f"{perche}: se uno di questi è chiaramente quello (dal nome o dall'email, es. l'email di "
                        "un'azienda per il lavoro) riapri con quello, se no chiedi all'utente quale. "
                        + _descrivi_profili(browser, simili or elenco))


def _eseguibile_browser(browser: str) -> str:
    """Il programma del browser (sul Mac la sua .app)."""
    if mac.SU_MAC:
        return mac.app_browser(browser)
    import shutil
    sotto, exe = _BROWSER[browser]
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base and os.path.isfile(os.path.join(base, sotto, "Application", exe)):
            return os.path.join(base, sotto, "Application", exe)
    return shutil.which(exe) or ""


def _apri_col_profilo(cosa: str, profilo: str) -> str:
    browser = "edge" if "edge" in cosa.lower() and not SITO.search(cosa) else "chrome"
    if profilo.strip() == "?":
        elenco = profili(browser)
        return _descrivi_profili(browser, elenco) if elenco else f"Non trovo profili di {browser.title()} su questo PC."
    scelto = _trova_profilo(browser, profilo)
    exe = _eseguibile_browser(browser)
    if not exe:
        raise ErroreSchermo(f"Non trovo {browser.title()} su questo PC.")
    argomenti = [exe, f"--profile-directory={scelto['cartella']}"]
    if SITO.search(cosa):
        argomenti.append(cosa if re.match(r"(?i)^https?://", cosa) else "https://" + cosa)
    mano.mio()
    lancia(argomenti[0], argomenti[1:])
    time.sleep(1.5)
    return (f"Aperto {browser.title()} col profilo «{scelto['nome'] or scelto['cartella']}»"
            + (f" su {cosa}" if SITO.search(cosa) else "") + ". Controlla con pc_elementi.")


def lancia(programma: str, argomenti: list[str]) -> None:
    """Un programma con i suoi argomenti (il browser con un profilo). Sul Mac: open -na App --args ..."""
    if mac.SU_MAC:
        mac.lancia(programma, argomenti)
    else:
        subprocess.Popen([programma, *argomenti], close_fds=True)  # noqa: S603 - il browser dell'utente


def _jpeg(img, qualita: int) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=qualita, optimize=False)
    return buf.getvalue()


# ------------------------------------------------------------------ la diretta per il telefono

def diretta(precedente: str = "", largo: int = 1100, qualita: int = 55) -> dict:
    """Un fotogramma JPEG dello schermo (vuoto se uguale al precedente), col cursore disegnato.
    Guardare si puo' sempre: «Ferma» blocca solo le azioni di Jack, non chi guarda dal telefono."""
    cornice.remoto()
    from PIL import ImageDraw
    img, (sx, sy, sw, sh) = _cattura()
    largo = max(320, min(int(largo or 1100), LARGO_DIRETTA))
    scala = min(1.0, largo / img.width)
    if scala < 1:
        from PIL import Image
        img = img.resize((round(img.width * scala), round(img.height * scala)), Image.BILINEAR)
    punto = _cursore()
    if punto:  # la cattura non contiene il puntatore: lo si disegna (sul Mac Retina l'immagine ha il doppio dei punti)
        f = img.width / max(1, sw)
        x, y = (punto[0] - sx) * f, (punto[1] - sy) * f
        ImageDraw.Draw(img).polygon([(x, y), (x, y + 17), (x + 4.5, y + 13), (x + 12.5, y + 12.5)], fill="#4f7cff", outline="white")
    dati = _jpeg(img, max(25, min(int(qualita or 55), 85)))
    impronta = hashlib.md5(dati).hexdigest()
    return {"h": impronta, "img": "" if impronta == precedente else base64.b64encode(dati).decode(),
            "larghezza": sw, "altezza": sh}


_GEO: dict = {"t": 0.0, "v": (0, 0, 1920, 1080)}


def _geometria() -> tuple[int, int, int, int]:
    if time.time() - _GEO["t"] > 5:
        try:
            import mss
            with mss.mss() as sct:
                m = sct.monitors[1]
            _GEO.update(t=time.time(), v=(m["left"], m["top"], m["width"], m["height"]))
        except Exception:  # noqa: BLE001
            pass
    return _GEO["v"]


# Mouse e tastiera «dal telefono» non ci sono piu': lo schermo da lontano si puo' solo guardare (vedi diretta).
# Il codice che li muoveva e' stato tolto: il PC non accetta piu' quell'azione (vedi esegui, «remoto»).


# ------------------------------------------------------------------ Jack usa il computer

def _scala(larghezza_reale: int) -> float:
    return max(1.0, larghezza_reale / LARGO_JACK)


def guarda() -> dict:
    """Screenshot dello schermo per Jack, rimpicciolito a 1280 di larghezza: le coordinate che usa
    poi (clicca, scorri) sono quelle di questa immagine."""
    img, (_, _, sw, sh) = _cattura()
    s = _scala(sw)
    # Le coordinate di Jack sono punti dello schermo / s. Sul Mac Retina la foto ha il doppio dei pixel: si porta
    # comunque a quella misura, se no i clic finirebbero nel posto sbagliato.
    largo, alto = round(sw / s), round(sh / s)
    if (img.width, img.height) != (largo, alto):
        from PIL import Image
        img = img.resize((largo, alto), Image.LANCZOS)
    mano.guardato()
    return {"larghezza": img.width, "altezza": img.height, "finestre": finestre_aperte(),
            "immagine": "data:image/jpeg;base64," + base64.b64encode(_jpeg(img, 62)).decode()}


def _punto_jack(x, y) -> tuple[int, int]:
    sx, sy, sw, sh = _geometria()
    s = _scala(sw)
    try:
        xr, yr = round(float(x) * s), round(float(y) * s)
    except (TypeError, ValueError) as exc:
        raise ErroreSchermo("Coordinate non valide: servono numeri (x, y) presi dall'ultimo pc_guarda_schermo.") from exc
    if not (0 <= xr < sw and 0 <= yr < sh):
        raise ErroreSchermo("Quel punto è fuori dallo schermo: rifai pc_guarda_schermo e usa le sue coordinate.")
    return sx + xr, sy + yr


def _bottone(tasto) -> str:
    return "right" if str(tasto or "").lower().startswith(("d", "r")) else "left"


def clicca(a: dict) -> str:
    pg = _pg()
    mano.prima_di_agire()
    x, y = _punto_jack(a.get("x"), a.get("y"))
    doppio = bool(a.get("doppio"))
    bottone = _bottone(a.get("tasto"))
    mano.muovi(x, y, 0.5)  # si vede il cursore andare; se lo prendi tu, aspetta
    pg.click(x, y, clicks=2 if doppio else 1, interval=0.12, button=bottone)
    mano.mio()
    time.sleep(0.45)
    tipo = "Doppio clic" if doppio else ("Clic destro" if bottone == "right" else "Clic")
    return f"{tipo} fatto in ({a.get('x')}, {a.get('y')})." + _dopo(3.0)


def clicca_elemento(a: dict) -> str:
    from . import elementi
    pg = _pg()
    mano.prima_di_agire()
    try:
        e = elementi.elemento(a.get("numero"), str(a.get("nome") or ""))
    except elementi.Errore as exc:
        raise ErroreSchermo(str(exc)) from exc
    mano.muovi(e["x"], e["y"], 0.35)
    pg.click(e["x"], e["y"], clicks=2 if a.get("doppio") else 1, interval=0.12, button=_bottone(a.get("tasto")))
    mano.mio()
    time.sleep(0.4)
    return f"Cliccato «{(e['n'] or 'campo senza nome')[:50]}»." + _dopo(4.0)


def leggi_elementi(a: dict) -> str:
    from . import elementi
    try:
        return elementi.leggi(str(a.get("cerca") or ""), pronto=2.5)[0]  # se sta caricando, aspetta un attimo
    except elementi.Errore as exc:
        raise ErroreSchermo(str(exc)) from exc


def _negli_appunti(testo: str) -> None:
    if mac.SU_MAC:
        mac.scrivi_appunti(testo)
        return
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command",
         "[Console]::InputEncoding=[Text.Encoding]::UTF8; Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
        input=testo.encode("utf-8"), capture_output=True, timeout=20,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _incolla(pg, testo: str) -> None:
    """Incolla il testo dove c'e' il cursore. Sul Mac con cmd+v, e poi rimette gli appunti di prima."""
    if mac.SU_MAC:
        mac.controlla_accessibilita()
        mac.incolla(testo)
    else:
        _negli_appunti(testo)
        pg.hotkey("ctrl", "v")


def scrivi_testo(a: dict) -> str:
    pg = _pg()
    mano.prima_di_agire(tastiera=True)
    testo = str(a.get("testo") or "")
    invio = bool(a.get("invio"))
    sostituisci = bool(a.get("sostituisci"))
    if not testo and not invio and not sostituisci:
        raise ErroreSchermo("Manca il testo da scrivere.")
    if len(testo) > MAX_TESTO:
        raise ErroreSchermo("Testo troppo lungo da scrivere a mano (massimo 5000 caratteri): per i file usa scrivi_file.")
    if sostituisci:  # una ricerca nuova: via quello che c'era nel campo, come farebbe una persona
        pg.hotkey("ctrl", "a")  # sul Mac diventa cmd+a (vedi mac.combinazione)
        if not testo:
            pg.press("backspace")
        mano.mio()
    if testo:
        # Un «a capo» battuto e' un Invio, e in una chat manda il messaggio: i testi su piu' righe si incollano.
        # Sul Mac anche gli accenti si battono (caratteri Unicode), come una persona.
        if (testo.isascii() or mac.SU_MAC) and len(testo) <= 200 and "\n" not in testo and "\r" not in testo:
            for i in range(0, len(testo), 8):
                pg.write(testo[i:i + 8], interval=0.01)
                mano.mio()
                time.sleep(0.08)
                if mano.toccato():  # ha preso il mouse o la tastiera mentre scrivevo
                    mano.aspetta()
                    mano.mio()
                    return (f"PAUSA: l'utente ha usato il PC mentre scrivevi. Hai scritto solo «{testo[:i + 8]}». "
                            "Controlla dove sei (qui sotto) e scrivi il resto." + _dopo(1.0))
        else:  # lettere accentate, piu' righe e testi lunghi: si incolla, che e' anche piu' veloce
            _incolla(pg, testo)
            mano.mio()
    if invio:
        pg.press("enter")
        mano.mio()
    time.sleep(0.35)
    if invio:
        return f"Scritto ({len(testo)} caratteri) e premuto Invio." + _dopo(3.0)
    from . import elementi
    return f"Scritto ({len(testo)} caratteri)." + elementi.dopo_azione(1.0, scritto=testo)


_NOMI_TASTI = {
    "invio": "enter", "esc": "esc", "escape": "esc", "tab": "tab", "spazio": "space", "canc": "delete",
    "elimina": "delete", "backspace": "backspace", "su": "up", "giu": "down", "giù": "down",
    "sinistra": "left", "destra": "right", "maiusc": "shift", "windows": "win", "cmd": "win",
    "pagsu": "pageup", "paggiu": "pagedown", "inizio": "home", "fine": "end",
}


def premi_tasti(a: dict) -> str:
    pg = _pg()
    combinazione = [t.strip().lower() for t in re.split(r"[+\s]+", str(a.get("tasti") or "")) if t.strip()]
    if not combinazione or len(combinazione) > 4:
        raise ErroreSchermo("Dimmi i tasti come 'ctrl+s', 'alt+tab', 'invio' o 'win+r'.")
    # Sul Mac «cmd» e' il tasto Command (non il tasto Windows): ci pensa mac.combinazione.
    reali = [t if mac.SU_MAC and t in ("cmd", "command") else _NOMI_TASTI.get(t, t) for t in combinazione]
    sconosciuti = [t for t in reali if t not in pg.KEY_NAMES]
    if sconosciuti:
        raise ErroreSchermo(f"Tasto sconosciuto: {', '.join(sconosciuti)}.")
    if set(reali) >= {"ctrl", "alt", "delete"}:
        raise ErroreSchermo("Ctrl+Alt+Canc non lo premo.")
    mano.prima_di_agire(tastiera=True)
    premuti = pg.hotkey(*reali)  # sul Mac ritorna i tasti veri (es. ctrl+c -> cmd+c)
    mano.mio()
    time.sleep(0.45)
    fatti = mac.descrivi(premuti) if mac.SU_MAC and premuti else "+".join(reali)
    return f"Premuto {fatti}." + _dopo(3.0)


def scorri(a: dict) -> str:
    pg = _pg()
    mano.prima_di_agire()
    passi = max(1, min(int(a.get("quantita") or 5), 30)) * 120
    if a.get("x") is not None and a.get("y") is not None:
        mano.muovi(*_punto_jack(a.get("x"), a.get("y")), 0.3)
    pg.scroll(passi if str(a.get("direzione") or "").lower().startswith("s") else -passi)
    mano.mio()
    time.sleep(0.35)
    return "Pagina scorsa." + _dopo(1.0)


def _dopo(pronto: float) -> str:
    """Dopo un'azione, cosa c'e' adesso nella finestra davanti: Jack non deve chiederlo con un passaggio in piu'."""
    from . import elementi
    return elementi.dopo_azione(pronto)


def _aspetta_davanti(prima: str, secondi: float = 6.0) -> None:
    """Dopo aver aperto qualcosa: aspetta che la sua finestra venga davanti (al massimo qualche secondo)."""
    fine = time.time() + secondi
    while time.time() < fine:
        if finestra_davanti() not in ("", prima):
            return
        time.sleep(0.25)


def apri(a: dict) -> str:
    """Un'app, un sito, un file o un programma. Per i servizi noti (WhatsApp, Gmail...) ci va come una persona
    (vedi dove_app): quello gia' aperto, l'app installata se ha l'accesso, se no il sito nel profilo giusto."""
    from . import dove_app
    cosa = " ".join(str(a.get("cosa") or "").split())
    if not cosa:
        raise ErroreSchermo("Dimmi cosa aprire: un indirizzo, un file o il nome di un programma.")
    if not WINDOWS and not mac.SU_MAC:
        raise ErroreSchermo("Aprire programmi da qui funziona solo su Windows e sul Mac.")
    profilo = " ".join(str(a.get("profilo") or "").split())
    browser = " ".join(str(a.get("browser") or "").split()).lower()
    if profilo == "?":  # l'elenco dei profili, qualunque cosa si volesse aprire
        return _apri_col_profilo("edge" if "edge" in browser else cosa, "?")
    via = dove_app.vai(cosa, browser, profilo)
    if via is not None:
        return via
    if profilo and (SITO.search(cosa) or cosa.lower().removesuffix(".exe") in ("chrome", "google chrome", "edge",
                                                                                 "msedge", "microsoft edge")):
        return _apri_col_profilo(cosa, profilo) + _dopo(6.0)
    prima = finestra_davanti()
    mano.mio()
    if mac.SU_MAC:
        fatto = _apri_mac(cosa, browser)
        _aspetta_davanti(prima)
        return fatto + _dopo(6.0)
    da_start = ""
    try:
        if SITO.search(cosa):
            url = cosa if cosa.lower().startswith("http") else "https://" + cosa
            exe = _eseguibile_browser("edge" if "edge" in browser else "chrome") if browser else ""
            subprocess.Popen([exe, url], close_fds=True) if exe else os.startfile(url)  # noqa: S603,S606
        else:
            os.startfile(os.path.expandvars(cosa))  # noqa: S606 - es. notepad, calc, excel, un percorso
    except OSError as exc:
        # Le app dello Store (WhatsApp, Spotify...) e i nomi del menu Start («Blocco note») per nome non si
        # trovano: si cercano tra le app del menu Start, come farebbe l'utente.
        app = None if SITO.search(cosa) or "\\" in cosa or "/" in cosa else dove_app.trova_app(cosa)
        if isinstance(app, list):
            raise ErroreSchermo(f"Ci sono più app con «{cosa}»: " + ", ".join(x["nome"] for x in app)
                                + ". Usa il nome esatto, o chiedi all'utente quale.") from exc
        if not app:
            raise ErroreSchermo(f"Non riesco ad aprire «{cosa}»: {exc.strerror or 'non trovato'} (e non è tra le "
                                "app del menu Start).") from exc
        dove_app.apri_app(app)
        da_start = app["nome"]
    _aspetta_davanti(prima)
    return (f"Aperto «{da_start}» (dal menu Start)." if da_start else f"Aperto {cosa}.") + _dopo(6.0)


def _apri_mac(cosa: str, browser: str) -> str:
    """Sul Mac: un sito col browser (open), un file o una cartella (open), un'app per nome (open -a), anche col
    nome italiano («Calcolatrice», «Note») o simile a una delle Applicazioni."""
    from . import dove_app
    if SITO.search(cosa):
        url = cosa if cosa.lower().startswith("http") else "https://" + cosa
        mac.apri(url, _eseguibile_browser("edge" if "edge" in browser else "chrome") if browser else "")
        return f"Aperto {cosa}."
    percorso = os.path.expanduser(os.path.expandvars(cosa))
    if "/" in cosa or cosa.startswith("~"):  # un percorso (un nome da solo e' un'app)
        if not os.path.exists(percorso):
            raise ErroreSchermo(f"Non trovo «{cosa}» su questo Mac.")
        mac.apri(percorso)
        return f"Aperto {cosa}."
    usata = mac.apri_app(cosa.removesuffix(".exe"))
    if usata:
        return f"Aperta l'app «{usata}»."
    app = dove_app.trova_app(cosa.removesuffix(".exe"))
    if isinstance(app, list):
        raise ErroreSchermo(f"Ci sono più app con «{cosa}»: " + ", ".join(x["nome"] for x in app)
                            + ". Usa il nome esatto, o chiedi all'utente quale.")
    if not app:
        raise ErroreSchermo(f"Non trovo l'app «{cosa}» su questo Mac (ne' tra le Applicazioni).")
    dove_app.apri_app(app)
    return f"Aperta l'app «{app['nome']}» (dalle Applicazioni)."


def delicato(a: dict) -> bool:
    """Aprire un programma da un percorso (.exe, script...) chiede sempre il permesso."""
    cosa = str(a.get("cosa") or "").lower().strip().strip('"')
    if SITO.search(cosa):
        return False
    return cosa.endswith(PROGRAMMI) or "\\" in cosa or "/" in cosa


def disegna(a: dict) -> str:
    """Ricopia una foto nella tela di Paint col mouse (app/disegno.py)."""
    from . import disegno
    try:
        return disegno.disegna(a, avanza=cornice.pensiero)
    except disegno.ErroreDisegno as exc:
        raise ErroreSchermo(str(exc)) from exc
    except disegno._Fermato as exc:
        raise _Fermato() from exc


def trascina(a: dict) -> str:
    """Tiene premuto il mouse e passa per i punti dati (disegnare, spostare, cursori a scorrimento)."""
    from . import disegno
    try:
        return disegno.trascina(a) + _dopo(2.0)
    except disegno.ErroreDisegno as exc:
        raise ErroreSchermo(str(exc)) from exc


def chiudi(a: dict) -> dict:
    """Chiude davvero un'app, un sito o una finestra e controlla che non ci sia piu' (app/pc_chiudi.py)."""
    if not WINDOWS and not mac.SU_MAC:
        raise ErroreSchermo("Chiudere i programmi da qui funziona solo su Windows e sul Mac.")
    from . import pc_chiudi
    return pc_chiudi.chiudi(a)


_AZIONI_JACK = {
    "clicca": clicca, "clicca_elemento": clicca_elemento, "elementi": leggi_elementi, "scrivi_testo": scrivi_testo,
    "premi_tasti": premi_tasti, "scorri": scorri, "apri": apri, "finestre": finestre,
    "disegna": disegna, "trascina": trascina, "chiudi": chiudi,
}


# Il turno del mouse: il PC ha un mouse e una tastiera soli. Le richieste arrivano in parallelo (agente_pc le esegue
# ognuna nel suo filo): senza turno due lavori insieme (due chat, o un disegno e un clic) muovevano il mouse nello
# stesso momento e si rovinavano a vicenda. Chi arriva dopo aspetta il suo turno.
_TURNO = threading.Lock()
_TURNO_DI = {"cosa": ""}
ATTESA_TURNO = 90


class Occupato(Exception):
    pass


def _prendi_turno(frase: str) -> None:
    if not _TURNO.acquire(timeout=ATTESA_TURNO):
        raise Occupato(f"Mouse e tastiera sono ancora occupati da un altro lavoro di Jack ({_TURNO_DI['cosa'] or 'in corso'}): "
                       "aspetta che finisca e riprova, oppure dillo all'utente.")
    _TURNO_DI["cosa"] = frase


def _lascia_turno() -> None:
    _TURNO_DI["cosa"] = ""
    _TURNO.release()


def _jack(nome: str, a: dict) -> dict:
    if cornice.fermato():
        raise _Fermato()
    pensiero = " ".join(str(a.get("pensiero") or "").split())
    if pensiero:
        cornice.pensiero(pensiero[:160])
    cornice.azione(nome)
    if nome == "guarda":
        segno = cornice.passo("Guardo lo schermo")
        try:
            dati = guarda()
        except Exception:
            cornice.esito(segno, 2)
            raise
        cornice.esito(segno, 1)
        return {**dati}
    frase = cornice.frase(nome, a)
    _prendi_turno(frase)
    try:
        return _jack_col_turno(nome, a, frase)
    finally:
        _lascia_turno()


def _jack_col_turno(nome: str, a: dict, frase: str) -> dict:
    if cornice.fermato():
        raise _Fermato()
    segno = cornice.passo(frase)
    # Mentre Jack muove mouse e tastiera la cornice lo sa: se no prendeva i suoi movimenti per quelli dell'utente
    # («Il cursore è tuo») e nascondeva le sue frecce (prova del disegno, 21/12). Se l'utente prende davvero il
    # mouse lo dice mano.aspetta, con la pausa.
    cornice.muove(True)
    try:
        testo = _AZIONI_JACK[nome](a)
    except Exception:
        cornice.esito(segno, 2)
        raise
    finally:
        cornice.muove(False)
    if isinstance(testo, dict):  # «chiudi»: l'esito vero (chiuso, ancora aperto, non era aperto), non solo la frase
        cornice.esito(segno, 1 if testo.get("esito") in ("chiuso", "non_aperto") else 2)
        cornice.azione(nome)
        return testo
    cornice.esito(segno, 1)
    cornice.azione(nome)
    if nome == "disegna":  # la foto del disegno finito, da mostrare in chat
        from . import disegno
        if disegno.ULTIMA["foto"]:
            return {"testo": testo, "foto": disegno.ULTIMA["foto"]}
    return {"testo": testo}


# ------------------------------------------------------------------ smistamento

def esegui(azione: str, a: dict) -> dict:
    """Azioni «schermo_*» (vedi pc_strumenti.esegui): ritorna {"ok": ...}."""
    nome = azione.removeprefix("schermo_")
    try:
        if nome == "stato":
            return {"ok": True, "disponibile": disponibile() and (WINDOWS or mac.SU_MAC), "fermato": cornice.fermato()}
        if nome == "diretta":
            esito = diretta(str(a.get("h") or ""), int(a.get("largo") or 1100), int(a.get("qualita") or 55))
            return {"ok": not esito.get("fermato"), **esito}
        if nome == "remoto":  # mouse e tastiera dal telefono: funzione tolta, il PC non li muove piu' per quell'azione
            return {"ok": False, "errore": "Questa funzione non c'è più: da lontano lo schermo si può solo guardare."}
        if nome == "fine":
            cornice.fine()
            return {"ok": True}
        if nome == "ferma":
            cornice.ferma()
            return {"ok": True}
        if nome == "veloce":  # «fai veloce» dalla chat: il lavoro in corso finisce prima (nel disegno, pennello grosso)
            cornice.veloce()
            return {"ok": True}
        if nome == "finestra":  # solo il titolo: niente cornice, niente mouse
            return {"ok": True, "titolo": finestra_davanti()}
        if nome == "nuova":
            cornice.nuova_richiesta()
            mano.nuova_richiesta()
            from . import dove_app
            dove_app.prepara()
            return {"ok": True}
        if nome.startswith("guardami_"):  # «Guardami e rifallo»: foto a ogni clic e Invio (pc_guardami.py)
            from . import pc_guardami
            return pc_guardami.esegui(nome)
        if nome == "guarda" or nome in _AZIONI_JACK:
            return {"ok": True, **_jack(nome, a)}
        return {"ok": False, "errore": "Azione dello schermo sconosciuta: aggiorna Jack su questo PC."}
    except _Fermato:
        return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» sul PC. Non toccare più "
                "niente: digli dove sei arrivato e chiedi come vuole proseguire."}
    except mano.Fermato:
        return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» mentre aspettavi."}
    except Occupato as exc:
        return {"ok": False, "errore": str(exc)}
    except mano.Occupato:
        return {"ok": False, "errore": "L'utente sta usando il PC e non l'ha lasciato: chiedigli se puoi continuare."}
    except mano.Cambiato:
        return {"ok": False, "errore": "L'utente ha usato il PC e lo schermo è cambiato: guarda di nuovo lo schermo "
                "prima di continuare."}
    except (ErroreSchermo, mac.ErroreMac) as exc:
        return {"ok": False, "errore": str(exc)}
    except Exception as exc:  # noqa: BLE001 - pyautogui: mouse nell'angolo = stop d'emergenza
        if exc.__class__.__name__ == "FailSafeException":
            cornice.ferma()
            return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha portato il mouse nell'angolo dello "
                    "schermo (stop d'emergenza)."}
        return {"ok": False, "errore": f"Problema con lo schermo ({exc.__class__.__name__})."}


if __name__ == "__main__" and len(sys.argv) > 1:  # prova a mano: python -m app.pc_schermo stato
    import json
    print(json.dumps(esegui("schermo_" + sys.argv[1], {}), ensure_ascii=False)[:400])
