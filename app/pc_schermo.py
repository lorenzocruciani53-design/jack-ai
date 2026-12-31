"""Jack Code: lo schermo del PC, il mouse e la tastiera.

Gira SUL PC dell'utente (dentro Jack.exe o nell'app di Jack sul PC), come app/pc_strumenti.py, che
gli passa le azioni che iniziano per «schermo_». Due usi:

- Jack usa il computer (strumenti pc_* in Jack Code): guarda lo schermo, clicca, scrive, preme
  tasti, scorre, legge i pulsanti veri della finestra (accessibilita' di Windows o del Mac) e apre programmi.
  Sul Mac mouse, tastiera, finestre e pulsanti passano da app/mac.py (Quartz e accessibilita' del Mac).
  Mentre lo fa si vedono il bordo e la scheda in alto a destra (app/cornice.py); il suo pulsante o Esc lo
  fermano e per un minuto non puo' piu' toccare niente. Se l'utente prende il mouse, Jack aspetta
  (app/mano.py).
- Il telefono guarda e usa lo schermo (Jack Code › Schermo), come AnyDesk: un fotogramma alla
  volta, solo mentre la pagina e' aperta; niente viene salvato. Anche qui la cornice lo dice a chi
  e' davanti al PC, che puo' fermarlo.

Servono mss, Pillow e pyautogui (dentro Jack.exe ci sono); senza, Jack lo dice invece di rompersi.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

from . import a_vista, avvisi, campi_data, cornice, file_pc, finestra_file, foto, gesti_delicati, icone, insieme, mano, menu, parole_pc, pc_guardia, pc_pagina, posto, programmi, ricordo, riscontro, sistema, stampa, tastiera, turno_schermo
from .strato import SU_LINUX, mac

LARGO_JACK = 1280        # larghezza dello screenshot che guarda Jack (le sue coordinate sono queste)
LARGO_DIRETTA = 1280     # massimo per la diretta sul telefono
MAX_TESTO = 5000
WINDOWS = os.name == "nt"
PROGRAMMI = (".exe", ".bat", ".cmd", ".ps1", ".vbs", ".msi", ".com", ".scr", ".lnk", ".jar", ".reg",
             ".command", ".sh", ".pkg")  # gli ultimi: script e installazioni del Mac
# Un sito, anche senza https:// davanti: web.whatsapp.com non e' un programma «.com».
SITO = pc_pagina.SITO
_BROWSER = {"chrome": (r"Google\Chrome", "chrome.exe"), "edge": (r"Microsoft\Edge", "msedge.exe")}


class ErroreSchermo(Exception):
    pass


class _Fermato(Exception):
    pass


# ------------------------------------------------------------------ componenti

def disponibile() -> bool:
    try:
        from PIL import Image  # noqa: F401
        return bool(foto.schermi())
    except Exception:  # noqa: BLE001
        return False


def _pg(failsafe: bool = True):
    if mac.altrove():  # sul Mac le stesse funzioni, fatte con Quartz (tasti e scorciatoie del Mac)
        m = mac.Mano(failsafe)
        mano.lascia_l_angolo()
        m._controlla()  # subito: permesso Accessibilita' e stop d'emergenza, prima di muovere il cursore
        vero = m.click
        m.click = lambda *a, **k: (cornice.clicco(), vero(*a, **k))[1]
        return m
    try:
        import pyautogui
    except Exception as exc:  # noqa: BLE001
        raise ErroreSchermo("Su questo PC manca il componente per mouse e tastiera: aggiorna Jack.") from exc
    pyautogui.FAILSAFE = failsafe  # per Jack: mouse in un angolo dello schermo = stop
    pyautogui.FAILSAFE_POINTS = mano._angoli()   # quelli di adesso: lui li guarda solo quando parte, e lo schermo puo' cambiare
    mano.lascia_l_angolo()
    pyautogui.PAUSE = 0.06
    pyautogui.MINIMUM_SLEEP = 0.01
    if not getattr(pyautogui, "coi_segni", False):
        # I suoi clic e i suoi Esc Jack li segna un attimo prima: la cornice deve riconoscerli dai tuoi, che lo fermano.
        def segnato(vera, segna):
            def premi(*a, **k):
                segna(a)
                return vera(*a, **k)
            return premi
        for nome in ("click", "mouseDown"):
            setattr(pyautogui, nome, segnato(getattr(pyautogui, nome), lambda _a: cornice.clicco()))
        for nome in ("press", "hotkey"):
            setattr(pyautogui, nome, segnato(getattr(pyautogui, nome), lambda a: "esc" in a and cornice.premo_esc()))
        pyautogui.coi_segni = True
    return pyautogui


def pixel_veri() -> None:
    """Con due schermi ingranditi in modo diverso Windows a un programma qualunque racconta coordinate aggiustate: foto,
    finestre e clic non tornerebbero. Da qui in poi questo filo riceve quelle vere (Windows 10 e dopo)."""
    if not WINDOWS or mac.altrove():
        return
    try:
        import ctypes
        u = ctypes.windll.user32
        u.SetThreadDpiAwarenessContext.argtypes, u.SetThreadDpiAwarenessContext.restype = [ctypes.c_void_p], ctypes.c_void_p
        u.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))  # PER_MONITOR_AWARE_V2
    except Exception:  # noqa: BLE001 - Windows vecchio: resta com'era
        pass


def _ordina(monitor: list[dict]) -> list[tuple[int, int, int, int]]:
    """(left, top, width, height) di ogni schermo: il principale (quello che parte da 0,0; su Linux il primo che il sistema dice) per primo, gli altri da
    sinistra."""
    tutti = list(dict.fromkeys((int(m["left"]), int(m["top"]), int(m["width"]), int(m["height"])) for m in monitor))
    capo = tutti[0] if SU_LINUX and not mac.SU_MAC and tutti else next((s for s in tutti if s[:2] == (0, 0)), None)
    return sorted(tutti, key=lambda s: (s != capo, s[0], s[1]))


def _quali_schermi() -> list[tuple[int, int, int, int]]:
    finti = os.environ.get("JACK_CORNICE_SCHERMI")  # per le prove con un solo monitor: "x,y,w,h;x,y,w,h"
    if finti:
        return [tuple(int(v) for v in s.split(",")) for s in finti.split(";")]
    return _ordina(foto.schermi()) or [(0, 0, 1920, 1080)]


def _zona_davanti() -> tuple | None:
    """(sinistra, alto, destra, basso) della finestra in primo piano, se si sa."""
    if mac.altrove():
        try:
            w = mac.finestre()[0]
            return w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"]
        except Exception:  # noqa: BLE001
            return None
    try:
        return posto._zona(posto._davanti())
    except Exception:  # noqa: BLE001
        return None


def _con_la_finestra(schermi: list[tuple], zona: tuple | None) -> int:
    """Quale schermo (0 = il principale) ha la parte piu' grande di quella finestra. Se non e' su nessuno: il principale."""
    if not zona or len(schermi) < 2:
        return 0

    def quanta(s: tuple) -> int:
        return (max(0, min(zona[2], s[0] + s[2]) - max(zona[0], s[0])) * max(0, min(zona[3], s[1] + s[3]) - max(zona[1], s[1])))
    return max(range(len(schermi)), key=lambda i: (quanta(schermi[i]), -i))


def _scegli(schermi: list[tuple], numero=None) -> int:
    try:
        n = int(numero or 0)
    except (TypeError, ValueError):
        n = 0
    if n > len(schermi) or n < 0:
        raise ErroreSchermo("Questo PC ha un solo schermo." if len(schermi) == 1 else
                            f"Questo PC ha {len(schermi)} schermi: dimmi un numero da 1 a {len(schermi)}.")
    return n - 1 if n else _con_la_finestra(schermi, _zona_davanti() if len(schermi) > 1 else None)


def _cattura(numero=None):
    """Lo schermo dove c'e' la finestra davanti (o quello numero 1, 2...: 1 = il principale) come immagine Pillow, e dove sta
    (left, top, width, height)."""
    if mac.altrove():
        mac.controlla_schermo()  # senza il permesso si vedrebbe solo lo sfondo
    try:
        schermi = _quali_schermi()
        quale = _scegli(schermi, numero)
        _GEO.update(quanti=len(schermi), quale=quale)
        return foto.prendi(*schermi[quale]), schermi[quale]
    except ErroreSchermo:
        raise
    except mac.ErroreMac as exc:   # la scrivania dice perche' non si puo'
        raise ErroreSchermo(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - PC bloccato, schermo spento
        raise ErroreSchermo("Non riesco a vedere lo schermo: forse il PC è bloccato o lo schermo è spento.") from exc


def _protetta(img, geo: tuple) -> bool:
    """La finestra davanti in foto e' tutta nera: un film, una password, un gioco a tutto schermo. Non e' vuota: non si lascia fotografare."""
    zona, f = _zona_davanti(), img.width / max(1, geo[2])
    if zona:
        dentro = [max(0, zona[0] - geo[0]), max(0, zona[1] - geo[1]), min(geo[2], zona[2] - geo[0]), min(geo[3], zona[3] - geo[1])]
        if dentro[2] - dentro[0] < 40 or dentro[3] - dentro[1] < 40:
            return False
        img = img.crop(tuple(round(v * f) for v in dentro))
    return foto.nera(img)


NON_SI_FOTOGRAFA = ("La finestra davanti in foto viene tutta nera: è protetta (un film, una password) o è un gioco a tutto schermo. Le foto lì non servono: "
                    "prova pc_elementi e la tastiera, o chiedi all'utente di metterla in una finestra.")


def _cursore() -> tuple[int, int] | None:
    if mac.altrove():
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
    if mac.altrove():
        try:
            tutte = mac.finestre(ridotte=True)
        except Exception:  # noqa: BLE001
            return []
        nomi = [mac.nome_finestra(w) for w in tutte]
        return [("» " if i == 0 and not tutte[0].get("ridotta") else "") + n for i, n in enumerate(dict.fromkeys(nomi))][:25]
    try:
        import pygetwindow
        from . import dove_app
        tutte = [w for w in pygetwindow.getAllWindows() if w.title and w.title.strip()]
        coperte = dove_app.nascoste([int(w._hWnd) for w in tutte])
        titoli = [w.title.strip() for w in tutte if int(w._hWnd) not in coperte]
        attiva = pygetwindow.getActiveWindow()
        nome_attiva = attiva.title.strip() if attiva and attiva.title else ""
    except Exception:  # noqa: BLE001
        return []
    visti, out = set(), []
    for t in titoli:
        if t not in visti and not parole_pc.FINESTRA_FINTA.match(t):
            visti.add(t)
            out.append(("» " if t == nome_attiva else "") + t)
    return out[:25]


def finestra_davanti() -> str:
    """Il titolo della finestra in primo piano (per capire se Invio manda un messaggio). Sul Mac «Titolo — App»."""
    if mac.altrove():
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
    if mac.altrove():
        riuscito = mac.metti_davanti(hwnd)
        mano.mio()
        return riuscito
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
    mano.mio()  # l'Alt «finto» e la finestra nuova davanti sono di Jack, non dell'utente
    return u.GetForegroundWindow() == hwnd


def _aspetta_quella(titolo: str) -> str:
    return (f"«{titolo[:90]}» e' aperta, ma aspetta «{finestra_davanti()[:90]}», che le sta davanti: finche' non la si completa o non la si chiude non ascolta. Ho messo davanti quella: "
            "si lavora qui.")


def _quasi(detto: str, aperte: list[dict]) -> dict | None:
    """«Autoscuola Verdini», e la finestra e' «Autoscuola Verdolini - Segreteria»: una parola storta sola, e una finestra sola che le somiglia (26/12/2026). Metterla davanti non cambia niente."""
    from difflib import SequenceMatcher
    from . import programmi
    parole = programmi.piatto(detto[:200]).split()[:12]

    def va(f: dict) -> bool:
        sue = programmi.piatto(f["titolo"][:300]).split()
        storte = [p for p in parole if p not in sue]
        return len(storte) == 1 and len(storte[0]) >= 5 and any(x[:3] == storte[0][:3] and SequenceMatcher(None, storte[0], x).ratio() >= 0.75 for x in sue)
    buone = [f for f in aperte if va(f)] if len(parole) > 1 else []
    return buone[0] if len(buone) == 1 else None


def _quella_che_dice(cerca: str, tutte: list, numero) -> list:
    """Il titolo fra virgolette, o detto a parole sue («il gestionale»): la finestra e' quella (25/12/2026: per due virgolette «Nessuna finestra aperta»)."""
    from . import finestre_pc
    pulito = cerca.strip(" \"'«»“”‘’`.")
    aperte = finestre_pc._aperte()
    f = next((f for f in aperte if pulito and pulito in " ".join(f["titolo"].split()).lower()), None) or finestre_pc.quale(pulito, aperte) or _quasi(pulito, aperte)
    return [t for t in tutte if f and numero(t) == f["numero"]][:1]


def finestre(a: dict) -> str:
    """Le finestre aperte e, se richiesto, quella da mettere davanti (per usare cio' che e' gia' aperto) o al suo posto (finestre_pc.py)."""
    from . import finestre_pc
    if (messe := finestre_pc.esegui(a)) is not None:
        return messe
    cerca = " ".join(str(a.get("porta_davanti") or "").split()).lower()
    if mac.altrove():
        return _finestre_mac(cerca)
    if not WINDOWS:
        raise ErroreSchermo("Qui non c'e' uno schermo con le finestre da leggere.")
    try:
        import pygetwindow
        from . import dove_app
        tutte = [w for w in pygetwindow.getAllWindows() if w.title and w.title.strip()
                 and not parole_pc.FINESTRA_FINTA.match(w.title.strip()) and w.visible]
        in_piu = dove_app.doppie([(int(w._hWnd), w.title.strip()) for w in tutte]) | dove_app.nascoste([int(w._hWnd) for w in tutte])
        tutte = [w for w in tutte if int(w._hWnd) not in in_piu]
    except Exception as exc:  # noqa: BLE001
        raise ErroreSchermo("Non riesco a leggere le finestre aperte: usa pc_guarda_schermo.") from exc
    if cerca:
        trovate = [w for w in tutte if cerca in w.title.lower()] or _quella_che_dice(cerca, tutte, lambda w: int(w._hWnd))
        if not trovate:
            elenco = "\n".join(f"- {w.title.strip()[:90]}" for w in tutte[:25])
            return (f"Nessuna finestra aperta con «{cerca}» nel titolo (se e' una scheda di un browser, metti davanti "
                    f"il browser e cerca la scheda con pc_elementi). Finestre aperte:\n{elenco}")
        w = trovate[0]
        mano.aspetta()  # se l'utente sta usando il PC; che intanto davanti ci sia altro non conta: si cambia apposta
        if (sua := posto.bloccata_da(int(w._hWnd))) and _metti_davanti(sua):
            return _aspetta_quella(w.title.strip()) + _dopo(3.0)
        riuscito = _metti_davanti(int(w._hWnd))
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
    tutte = [(w, mac.nome_finestra(w)) for w in mac.finestre(ridotte=True)]
    if not tutte:
        return "Non vedo finestre aperte: apri quella che ti serve con pc_apri."
    if cerca:
        trovate = [(w, n) for w, n in tutte if cerca in n.lower()] or _quella_che_dice(cerca, tutte, lambda t: t[0]["numero"])
        if not trovate:
            elenco = "\n".join(f"- {n[:90]}" for _, n in tutte[:25])
            return (f"Nessuna finestra aperta con «{cerca}» nel nome (se e' una scheda di un browser, metti davanti il "
                    f"browser e cerca la scheda con pc_elementi). Finestre aperte:\n{elenco}")
        w, n = trovate[0]
        mano.aspetta()
        riuscito = mac.metti_davanti(w["numero"])
        mano.mio()
        if not riuscito:
            return (f"Ho provato a mettere davanti «{n[:90]}» ma {'il Mac' if mac.SU_MAC else 'il sistema'} non me l'ha lasciato fare: cliccala "
                    f"{'nel Dock' if mac.SU_MAC else 'nella barra dei programmi'} (pc_guarda_schermo per trovarla).")
        altre = f" (ce ne sono altre {len(trovate) - 1} simili)" if len(trovate) > 1 else ""
        return f"Ora e' davanti «{n[:90]}»{altre}." + _dopo(3.0)
    righe = [("» " if i == 0 and not w.get("ridotta") else "- ") + n[:90] + (" (ridotta a icona)" if w.get("ridotta") else "") for i, (w, n) in enumerate(tutte[:30])]
    nota = ("" if not mac.SU_MAC or any(w["titolo"] for w, _ in tutte) else "\n(Il Mac non dice i titoli delle finestre senza il permesso "
            "«Registrazione schermo»: qui ci sono solo le app.)")
    return "Finestre aperte (» = quella davanti):\n" + "\n".join(righe) + nota


# ------------------------------------------------------------------ profili di Chrome e Edge

def _cartella_browser(browser: str) -> Path | None:
    from pathlib import Path
    if mac.altrove():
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
    if mac.altrove():
        return mac.app_browser(browser)
    import shutil
    if browser not in _BROWSER:  # Firefox, Brave, Opera...: Windows sa dov'e' ogni programma installato
        return _dalle_app_di_windows(browser + ".exe") or shutil.which(browser + ".exe") or ""
    sotto, exe = _BROWSER[browser]
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base and os.path.isfile(os.path.join(base, sotto, "Application", exe)):
            return os.path.join(base, sotto, "Application", exe)
    return shutil.which(exe) or ""


def _dalle_app_di_windows(exe: str) -> str:
    try:
        import winreg
    except ImportError:
        return ""
    for radice in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            percorso = winreg.QueryValue(radice, "Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\" + exe).strip('"')
        except OSError:
            continue
        if os.path.isfile(percorso):
            return percorso
    return ""


def quale_browser(detto: str) -> str:
    """«Firefox», «microsoft edge», «chromium» -> come si chiama qui dentro; "" = quello che l'utente usa di solito."""
    t = str(detto or "").lower()
    return next((k for k, parole in (("edge", ("edge",)), ("firefox", ("firefox", "mozilla")), ("brave", ("brave",)), ("opera", ("opera",)),
                                     ("vivaldi", ("vivaldi",)), ("safari", ("safari",)), ("chrome", ("chrome", "chromium", "google")))
                 if any(p in t for p in parole)), "")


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
    if mac.altrove():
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
    if punto and sx <= punto[0] < sx + sw and sy <= punto[1] < sy + sh:  # la cattura non contiene il puntatore: lo si disegna (sul Mac Retina l'immagine ha il doppio dei punti)
        f = img.width / max(1, sw)
        x, y = (punto[0] - sx) * f, (punto[1] - sy) * f
        ImageDraw.Draw(img).polygon([(x, y), (x, y + 17), (x + 4.5, y + 13), (x + 12.5, y + 12.5)], fill="#4f7cff", outline="white")
    dati = _jpeg(img, max(25, min(int(qualita or 55), 85)))
    impronta = hashlib.md5(dati).hexdigest()
    return {"h": impronta, "img": "" if impronta == precedente else base64.b64encode(dati).decode(),
            "larghezza": sw, "altezza": sh}


_GEO: dict = {"t": 0.0, "v": [(0, 0, 1920, 1080)], "quanti": 1, "quale": 0}
# Di che schermo era l'ultima foto di ogni chat: le coordinate che Jack usa per cliccare sono di quella.
_FOTO_DI: dict[str, tuple[int, int, int, int]] = {}


def _geometria() -> tuple[int, int, int, int]:
    """Lo schermo dove c'e' adesso la finestra davanti."""
    if time.time() - _GEO["t"] > 5:
        try:
            _GEO.update(t=time.time(), v=_quali_schermi())
        except Exception:  # noqa: BLE001
            pass
    schermi = _GEO["v"]
    return schermi[_con_la_finestra(schermi, _zona_davanti() if len(schermi) > 1 else None)]


def _su_uno_schermo(x: int, y: int) -> bool:
    """Quel punto esiste ancora (non e' su un monitor staccato dopo la foto)?"""
    if mac.altrove():
        return mac.su_uno_schermo(x, y)
    if not WINDOWS:
        return True
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.MonitorFromPoint.argtypes, u.MonitorFromPoint.restype = [wintypes.POINT, wintypes.DWORD], wintypes.HMONITOR
    return bool(u.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 0))


# Mouse e tastiera «dal telefono» non ci sono piu': lo schermo da lontano si puo' solo guardare (vedi diretta).
# Il codice che li muoveva e' stato tolto: il PC non accetta piu' quell'azione (vedi esegui, «remoto»).


# ------------------------------------------------------------------ Jack usa il computer

def _scala(larghezza_reale: int) -> float:
    return max(1.0, larghezza_reale / LARGO_JACK)


MASSIMO_SCRITTE = 140


def _scritte(img, geo: tuple, cerca: str = "", tutto: bool = False, larghezze: bool = False) -> list[tuple]:
    """Le scritte dello schermo, ognuna col suo centro nelle coordinate di Jack (quelle di guarda). Solo quelle della finestra
    davanti, se si sa dov'e'; «tutto»: anche il resto dello schermo; «larghezze»: anche quanto e' larga ognuna."""
    from . import pc_testo
    sx, sy, sw, sh = geo
    f = img.width / max(1, sw)  # sul Mac Retina la foto ha il doppio dei punti
    zona = None if tutto else _zona_davanti()
    dx = dy = 0
    if zona:
        ritaglio = [max(0, zona[0] - sx), max(0, zona[1] - sy), min(sw, zona[2] - sx), min(sh, zona[3] - sy)]
        if ritaglio[2] - ritaglio[0] > 40 and ritaglio[3] - ritaglio[1] > 40:
            img = img.crop(tuple(round(v * f) for v in ritaglio))
            dx, dy = ritaglio[0], ritaglio[1]
    s, piano = _scala(sw), " ".join(cerca.lower().split())
    voci: list = []
    # Una parola piccola che il lettore salta a una misura di solito la vede a un'altra: chi la cerca non deve sentirsi dire
    # che non c'e' (visto sul Windows di prova, 22/12/2026). Costa qualche decimo di secondo, solo quando non la trova.
    for ingrandisci in (2.0, 3.0, 1.5) if piano else (2.0,):
        voci = [(testo, round((dx + (x + w / 2) / f) / s), round((dy + (y + h / 2) / f) / s), *([round(w / f / s)] if larghezze else []))
                for testo, x, y, w, h in pc_testo.righe(img, ingrandisci) if not piano or piano in testo.lower()]
        if voci:
            break
    return voci


def _scritta(nome, campo: bool = False) -> dict | None:
    """Quella scritta si legge nell'immagine della finestra, in un posto solo? I programmi che si disegnano tutto da soli (giochi, vecchi
    gestionali, desktop remoti) non dicono i nomi dei loro pulsanti: si trovano come li trova una persona, leggendo. «campo»: non la scritta, ma il
    campo da riempire che le sta accanto."""
    from . import elementi, pc_testo
    voluto = elementi._nome_pulito(nome)[:80]
    if len(re.sub(r"\W", "", voluto)) < 2:
        return None
    try:
        tutta, geo = _cattura()
        f, trovate = tutta.width / max(1, geo[2]), []
        for zona in ([riscontro.riquadro()] if riscontro.riquadro() else []) + [_zona_davanti()]:  # il menu appena aperto, poi tutta la finestra
            img, dx, dy = tutta, 0, 0
            if zona:
                dx, dy = max(0, zona[0] - geo[0]), max(0, zona[1] - geo[1])
                x1, y1 = min(geo[2], zona[2] - geo[0]), min(geo[3], zona[3] - geo[1])
                if x1 - dx < 20 or y1 - dy < 10:
                    continue
                img = tutta.crop(tuple(round(v * f) for v in (dx, dy, x1, y1)))
            trovate = pc_testo.dove(img, voluto)
            if len(trovate) == 1:
                break
    except Exception:  # noqa: BLE001 - PC bloccato, senza lettore: resta la strada di prima
        return None
    if len(trovate) != 1:
        return None
    testo, x, y, w, h, frase = trovate[0]
    e = {"n": testo, "t": "Button", "p": False, "v": "", "c": False, "s": "", "img": True, "frase": frase}
    if campo:
        dentro = pc_testo.casella(img, trovate[0])
        if not dentro or (dentro[0] <= x + w / 2 <= dentro[2] and dentro[1] <= y + h / 2 <= dentro[3]
                          and (parole_pc.PAGA_PULSANTE.search(frase) or parole_pc.MANDA.search(frase))):  # un pulsante, non la scritta grigia di un campo vuoto
            return None
        x, y, w, h = dentro[0], dentro[1], dentro[2] - dentro[0], dentro[3] - dentro[1]
        e.update(t="Edit", p=bool(parole_pc.SEGRETO.search(frase)), ignoto=True, z=(*(round(geo[i] + (dx, dy)[i] + (x, y)[i] / f) for i in (0, 1)),
                                                              *(round(geo[i] + (dx, dy)[i] + (x + w, y + h)[i] / f) for i in (0, 1))))
    return {**e, "x": round(geo[0] + dx + (x + w / 2) / f), "y": round(geo[1] + dy + (y + h / 2) / f)}


def _ha_il_cursore(e: dict, prima, massimo: float = 1.5) -> bool:
    """Il campo visto solo nell'immagine ha preso il cursore? Si vede: il bordo si accende, o compare la lineetta che lampeggia. Se no il testo finirebbe
    chissa' dove."""
    from PIL import ImageChops
    fine = time.time() + massimo
    while True:
        ora = _da_vicino(e)
        if ora is None or prima is None:
            return False
        if ora.size != prima.size or ImageChops.difference(ora, prima).point(lambda v: 255 if v > riscontro.DIVERSO else 0).histogram()[255] >= 6 or _lineetta(ora):
            return True
        if time.time() >= fine or cornice.fermato():
            return False
        time.sleep(0.08)


def _da_vicino(e: dict):
    """Il campo «e» com'e' adesso sullo schermo, col suo bordo."""
    x0, y0, x1, y1 = e["z"]
    try:
        return foto.prendi(x0 - 3, y0 - 3, x1 - x0 + 7, y1 - y0 + 7).convert("L")
    except Exception:  # noqa: BLE001 - schermo che non si lascia fotografare
        return None


def _lineetta(img) -> bool:
    """C'e' un cursore fermo: una riga in piedi, sottile, alta piu' di mezzo campo, con niente attaccato ai lati."""
    p, (largo, alto) = img.load(), img.size
    righe = range(alto // 2 - alto // 4, alto // 2 + alto // 4 + 1)
    fondo = max(set(img.crop((6, 6, max(7, largo - 6), max(7, alto - 6))).getdata()), key=img.histogram().__getitem__)
    piena = lambda c: all(abs(p[c, r] - fondo) > 60 for r in righe)
    vuota = lambda c: all(abs(p[c, r] - fondo) <= 12 for r in righe)
    c = 6
    while c < largo - 9:
        if piena(c):
            spessa = next((n for n in range(1, 5) if not piena(c + n)), 5)
            if spessa <= 4 and vuota(c - 2) and vuota(c + spessa + 1):
                return True
            c += spessa
        c += 1
    return False


def _elenco_scritte(voci: list[tuple], quante: int = MASSIMO_SCRITTE) -> str:
    righe = [f"- [{','.join(map(str, dove))}] {testo[:200]}" for testo, *dove in voci[:quante]]
    if len(voci) > quante:
        righe.append(f"… altre {len(voci) - quante}: pc_leggi_schermo con «cerca» per trovarle.")
    return "\n".join(righe)


def leggi_testo(a: dict) -> str:
    """Le scritte che si vedono, lette dall'immagine: giochi, PDF, immagini, i messaggi di una chat. Meno di un secondo."""
    from . import pc_testo
    nota, cerca = posto.per_leggere(), str(a.get("cerca") or "")
    tick = mano.adesso()
    img, geo = _cattura(a.get("schermo"))
    nota = "\n".join(x for x in (nota.strip(), posto.fotografato(img, geo, tick)) if x)
    _FOTO_DI[insieme.chat_adesso()] = geo
    try:
        voci = _scritte(img, geo, cerca, tutto=bool(a.get("schermo")), larghezze=bool(a.get("larghezze")))
    except pc_testo.NonLetto as exc:
        raise ErroreSchermo(f"Non riesco a leggere le scritte ({exc}): usa pc_guarda_schermo.") from exc
    if not voci:
        if _protetta(img, geo):
            raise ErroreSchermo(NON_SI_FOTOGRAFA)
        raise ErroreSchermo((f"Sullo schermo non leggo «{cerca[:60]}»." if cerca.strip() else "Non si vede nessuna scritta.")
                            + " Se cerchi un'icona o un'immagine usa pc_guarda_schermo.")
    davanti = finestra_davanti()
    return (f"SCRITTE SULLO SCHERMO, finestra «{davanti[:90]}» ([x,y] = il punto da usare con pc_clicca; lette dall'immagine: "
            f"qualche lettera puo' essere sbagliata).\n{_elenco_scritte(voci, 400 if a.get('larghezze') else MASSIMO_SCRITTE)}" + (f"\n({nota})" if nota else ""))


def al_posto_dell_elenco() -> str:
    """La finestra davanti non si lascia leggere (un gioco, un disegno, un programma fatto a modo suo): le sue scritte subito,
    senza un altro passaggio. "" se non ce ne sono."""
    try:
        return leggi_testo({})
    except (mano.Cambiato, mano.Fermato, mano.Occupato):
        raise
    except Exception:  # noqa: BLE001 - senza lettore, PC bloccato, niente scritte: resta l'avviso di prima
        return ""


def _solo_un_pezzo(img, zona) -> tuple:
    """Il pezzo di schermo da guardare da vicino («x,y,larghezza,altezza» nelle coordinate di Jack): l'immagine e il suo posto."""
    try:
        x, y, w, h = (round(float(v)) for v in (zona if isinstance(zona, (list, tuple)) else str(zona).split(",")))
    except (TypeError, ValueError) as exc:
        raise ErroreSchermo("«zona» e' x,y,larghezza,altezza, con le coordinate dell'ultima foto.") from exc
    return x, y, w, h


def guarda(numero=None, zona=None, salva=None) -> dict:
    """Screenshot dello schermo per Jack, rimpicciolito a 1280 di larghezza: le coordinate che usa
    poi (clicca, scorri) sono quelle di questa immagine. «salva» ({"in", "nome"}): anche in un file, grande com'e'."""
    tick = mano.adesso()
    img, geo = _cattura(numero)
    nota = posto.fotografato(img, geo, tick)
    _FOTO_DI[insieme.chat_adesso()] = geo
    file = {}
    if isinstance(salva, dict):
        try:
            file = file_pc.salva_foto(img, str(salva.get("in") or ""), str(salva.get("nome") or ""))
        except (file_pc.Errore, OSError) as exc:
            file = {"non_salvata": str(exc)}
    if _GEO["quanti"] > 1:
        nota = (f"Questo PC ha {_GEO['quanti']} schermi: questa e' la foto dello schermo {_GEO['quale'] + 1}"
                + ("" if numero else ", dove c'e' la finestra in primo piano")
                + ". Per vederne un altro: «schermo» col suo numero. Le coordinate valgono per l'ultima foto. " + nota).strip()
    if _protetta(img, geo):
        nota = f"{nota} {NON_SI_FOTOGRAFA}".strip()
    _, _, sw, sh = geo
    s = _scala(sw)
    scritte = ""
    try:
        scritte = _elenco_scritte(_scritte(img, geo, tutto=True)[:80])
    except Exception:  # noqa: BLE001 - senza lettore di testo resta la foto
        pass
    pezzo = {}
    if zona:
        x, y, w, h = _solo_un_pezzo(img, zona)
        f = img.width / max(1, sw) * s
        x, y = max(0, min(x, round(sw / s) - 20)), max(0, min(y, round(sh / s) - 20))
        w, h = max(20, min(w, round(sw / s) - x)), max(20, min(h, round(sh / s) - y))
        img = img.crop((round(x * f), round(y * f), round((x + w) * f), round((y + h) * f)))
        ingrandito = min(LARGO_JACK / img.width, LARGO_JACK / img.height, 4)
        if ingrandito > 1:
            from PIL import Image
            img = img.resize((round(img.width * ingrandito), round(img.height * ingrandito)), Image.LANCZOS)
        pezzo = {"zona": [x, y, w, h]}
    # Le coordinate di Jack sono punti dello schermo / s. Sul Mac Retina la foto ha il doppio dei pixel: si porta
    # comunque a quella misura, se no i clic finirebbero nel posto sbagliato.
    largo, alto = round(sw / s), round(sh / s)
    if not zona and (img.width, img.height) != (largo, alto):
        from PIL import Image
        img = img.resize((largo, alto), Image.LANCZOS)
    return {"larghezza": largo, "altezza": alto, "finestre": finestre_aperte(), **({"nota": nota} if nota else {}), **file,
            **({"scritte": scritte} if scritte else {}), **pezzo,
            "immagine": "data:image/jpeg;base64," + base64.b64encode(_jpeg(img, 62)).decode()}


def _punto_jack(x, y) -> tuple[int, int]:
    sx, sy, sw, sh = _FOTO_DI.get(insieme.chat_adesso()) or _geometria()
    s = _scala(sw)
    try:
        xr, yr = round(float(x) * s), round(float(y) * s)
    except (TypeError, ValueError) as exc:
        raise ErroreSchermo("Coordinate non valide: servono numeri (x, y) presi dall'ultimo pc_guarda_schermo.") from exc
    if not (0 <= xr < sw and 0 <= yr < sh):
        raise ErroreSchermo("Quel punto è fuori dallo schermo: rifai pc_guarda_schermo e usa le sue coordinate.")
    if not _su_uno_schermo(sx + xr, sy + yr):
        raise ErroreSchermo("Lo schermo di quella foto non c'è più (staccato o cambiato): rifai pc_guarda_schermo.")
    return mano.mai_in_angolo(sx + xr, sy + yr)


def _nei_punti_di_jack(zona: tuple) -> tuple[int, int, int, int]:
    """Un riquadro dello schermo nei punti che usa Jack (pc_clicca, pc_trascina): il contrario di _punto_jack."""
    sx, sy, sw, _sh = _FOTO_DI.get(insieme.chat_adesso()) or _geometria()
    s = _scala(sw)
    return round((zona[0] - sx) / s), round((zona[1] - sy) / s), round((zona[2] - sx) / s), round((zona[3] - sy) / s)


def dove_disegnare(dati: dict) -> str:
    """Un programma da disegno: dov'e' il foglio, nei punti di pc_trascina. Senza saperlo Jack tirava le linee fuori, sopra i pulsanti, e non succedeva niente. "" = non lo e'."""
    from . import disegno
    chi = str(dati.get("app") or "") or str(dati.get("finestra") or "").rsplit(" - ", 1)[-1]
    if not disegno.DA_DISEGNO.search(os.path.basename(chi.replace("\\", "/"))):
        return ""
    try:
        f = disegno.foglio(dati.get("hwnd") or 0, _zona_davanti())
        if not f:
            return ""
        x0, y0, x1, y1 = _nei_punti_di_jack(f)
    except Exception:  # noqa: BLE001 - lo schermo non si lascia fotografare
        return ""
    return (f"(Il foglio va da {x0}, {y0} (in alto a sinistra) a {x1}, {y1} (in basso a destra). Si disegna li' dentro con pc_trascina: una linea passa per i suoi «punti», una forma "
            "(rettangolo, ovale, triangolo) si fa da un angolo all'altro. Tanti pezzi in una volta: pc_passi, dove = schermo, fai = clicca (lo strumento o il colore) e trascina.)")


def _bottone(tasto) -> str:
    return "right" if str(tasto or "").lower().startswith(("d", "r")) else "left"


def _si_lascia_usare(finestra: int) -> None:
    """Un programma da amministratore non riceve i clic e i tasti di Jack: si dice prima, invece di far finta."""
    from . import dove_app
    if WINDOWS and not mac.altrove() and finestra and dove_app.da_amministratore(finestra):
        raise ErroreSchermo(dove_app.SOLO_UTENTE.format(titolo=(posto._titolo(finestra) or finestra_davanti())[:60]))


# secondi: su una voce di un menu aperto il mouse ci va in un salto solo. Scorrendo in diagonale passerebbe sopra il menu accanto, che si aprirebbe al posto del suo.
DRITTO = 0.001


def _porta(dove, durata, punto: tuple | None = None) -> tuple[int, int]:
    """Controlla che davanti ci sia la finestra giusta e porta il cursore sul punto (si vede andare). Se a meta' strada lo
    prende l'utente si aspetta e si ricomincia dal controllo: «dove» ricalcola il punto, la finestra puo' essersi spostata.
    Durata None = si fara' da dentro: il mouse resta dov'e'."""
    for giro in range(20):
        x, y = dove(posto.pronto(punto=punto, preso=giro > 0))
        quanto = durata(x, y) if callable(durata) else durata
        if punto is None and quanto is not None and not _su_uno_schermo(x, y) and _rientra():   # la finestra e' rimasta dove c'era un altro schermo: li' il mouse non ci arriva
            dati = posto._rileggi()
            posto.letto(dati)
            x, y = dove(dati)
            quanto = durata(x, y) if callable(durata) else durata
        if quanto is None or mano.vai(x, y, quanto):
            posto.scoperto(x, y, foto=punto is not None)
            _si_lascia_usare(posto._sotto(x, y))
            return x, y
    raise mano.Occupato()


def _rientra() -> str:
    from . import finestre_pc
    return finestre_pc.rientra(posto._davanti())


def clicca(a: dict) -> str:
    pg = _pg()
    punto = _punto_jack(a.get("x"), a.get("y"))
    doppio = bool(a.get("doppio"))
    bottone = _bottone(a.get("tasto"))
    aperto = riscontro.riquadro() or (0, 0, 0, 0)   # in quello che si e' appena aperto (un menu) si va dritti, come in _porta_su
    x, y = _porta(lambda _dati: punto, lambda x, y: DRITTO if aperto[0] <= x <= aperto[2] and aperto[1] <= y <= aperto[3] else 0.5, punto=punto)
    pc_guardia.clicca(x, y, a, bottone, doppio)
    riscontro.prima()
    pg.click(x, y, clicks=2 if doppio else 1, interval=0.12, button=bottone)
    mano.mio()
    a_vista.cliccato(posto._davanti(), next((e for e in (riscontro.ultimo_letto() or {}).get("elementi") or [] if e.get("img") and e["t"] == "Edit" and e.get("z")
                                             and e["z"][0] <= x < e["z"][2] and e["z"][1] <= y < e["z"][3]), None))
    riscontro.posa()
    tipo = "Doppio clic" if doppio else ("Clic destro" if bottone == "right" else "Clic")
    return f"{tipo} fatto in ({a.get('x')}, {a.get('y')})." + _dopo(3.0)


def _si_puo(e: dict, detto: str) -> None:
    """Mandare solo se Jack ha detto il nome vero del pulsante, che e' quello che il server controlla e fa confermare. (Pagare mai: pc_guardia.)"""
    if e["t"] not in ("Button", "SplitButton", "Hyperlink", "MenuItem") or parole_pc.INVIA_A.match(e["n"]):  # e' un sottomenu
        return
    nome = e.get("frase") or e["n"]   # letto nell'immagine: conta tutta la frase, non solo la parola cercata («richiesta» in «Invia richiesta»)
    try:
        pc_guardia.non_paga(e)
    except pc_guardia.Vietato as exc:
        raise ErroreSchermo(str(exc)) from exc
    if pc_pagina.MANDA.search(nome) and not pc_pagina.MANDA.search(detto):
        raise ErroreSchermo(f"NON CLICCATO: quel pulsante manda qualcosa («{nome[:60]}»). Rifallo col suo nome intero e con «manda_a» (a chi): "
                            "l'app chiede la conferma all'utente.")


class _ForseIcona(Exception):
    """Quella scritta forse e' la spiegazione dell'icona che sta sotto il mouse: prima di cliccarla si guardano le icone."""


class _GiaCosi(ErroreSchermo):
    """Quello che si voleva scegliere e' gia' scelto: non c'e' niente da cliccare."""


def _gia_scelto(nome, letti: list[dict]) -> str:
    """«Clicca «Microsoft Print to PDF»», che e' quello che la tendina «Stampante» ha gia' dentro: un clic la aprirebbe soltanto. "" = no."""
    from . import elementi, tabelle
    voluto = tabelle.piatto(elementi._nome_pulito(nome))
    sue = [e for e in letti if len(voluto) > 2 and e["t"] == "ComboBox" and e.get("v") and tabelle.piatto(e["v"]) == voluto]
    return f"«{sue[0]['v'][:60]}» e' gia' scelto in «{sue[0]['n'][:50]}»: non c'era niente da cliccare." if len(sue) == 1 else ""


def _di_un_altro(scritta: dict, nome, letti: list[dict]) -> bool:
    """«File» letto dentro «File name:», che e' il nome di un campo: non e' il menu File (24/12/2026: Jack ci cliccava, e non succedeva niente). Lo stesso per «Salva» letto nel titolo della
    finestra, «Conferma salvataggio con nome»: i pulsanti sono «Si'» e «No» (25/12/2026)."""
    from . import elementi, tabelle
    voluto, frase = tabelle.piatto(elementi._nome_pulito(nome)), tabelle.piatto(scritta.get("frase"))
    titolo = tabelle.piatto((riscontro.ultimo_letto() or {}).get("finestra"))
    return bool(frase) and frase != voluto and (frase == titolo or any(tabelle.piatto(e["n"]) == frase for e in letti))


ACCANTO_NIENTE = ("questa finestra non dice quali campi ha, e accanto a quella scritta non ne vedo uno chiaro. Clicca il punto del campo con pc_clicca, poi scrivi "
                  "con pc_scrivi_testo senza «nome».")


def _coperto_da_una_tendina(e: dict, x: int, y: int) -> bool:
    """Una tendina o un menu rimasti aperti stanno sopra quello che si vuole cliccare: il clic sceglierebbe una loro voce (24/12/2026: «Persone» lasciata aperta, clic su «Giorno», e le
    persone sono diventate 3)."""
    letti = (riscontro.ultimo_letto() or {}).get("elementi") or []
    aperte = [v for v in letti if v["t"] in ("ComboBox", "MenuItem") and {"aperto", "aperta"} & set(str(v.get("s") or "").split(", "))]
    voci = [v for v in letti if v["t"] in ("ListItem", "MenuItem") and v.get("z") and (v.get("su") or aperte)]
    if e.get("su") or e.get("img") or e["t"] in ("ListItem", "MenuItem") or len(voci) < 2 or any((v["t"], v["n"]) == (e["t"], e["n"]) for v in aperte):
        return False
    if any(v["z"][0] <= x < v["z"][2] and v["z"][1] <= y < v["z"][3] for v in voci):
        return True
    if not WINDOWS or mac.altrove():
        return False
    from . import elementi
    sotto, davanti = posto._sotto(x, y), posto._davanti()
    return sotto not in (0, davanti) and sotto in [h for h, _classe in elementi._riquadri(davanti)]


def _dove_si_scrive(e: dict, letti: list[dict]) -> dict:
    """Scrivere «30» nel numero 49, che e' il pulsante «Size»: Jack lo premeva, e poi batteva i tasti nel foglio (24/12/2026: ctrl+a, e il disegno era tutto selezionato). Se c'e' un campo
    o un cursore con quel nome vuole quello; se no si dice, senza premere niente. Restano i «Cerca», che premuti aprono la casella col cursore gia' dentro."""
    from . import elementi, tabelle
    if e["t"] not in ("Button", "SplitButton", "MenuItem", "Hyperlink", "TabItem") or e.get("img") or parole_pc.NON_MESSAGGIO.match(e["n"]):
        return e
    campi = [x for x in letti if x["t"] in (*elementi._CAMPI, "Slider") and x["n"] and "spento" not in str(x.get("s") or "").split(", ")]
    suoi = [x for x in campi if tabelle.piatto(x["n"]) == tabelle.piatto(e["n"])]
    if len(suoi) == 1:
        return dict(suoi[0])
    raise ErroreSchermo(f"«{e['n'][:50]}» e' {elementi.TIPI[e['t']]}, non un campo dove scrivere: non l'ho premuto. "
                        + (f"I campi di questa finestra: {', '.join(chr(171) + x['n'][:40] + chr(187) for x in campi[:6])}." if campi else "In questa finestra non vedo campi."))


_APRE_LA_SCHEDA = re.compile(r"(?i)(modific|cambia|edit|apri\b|open\b|dettagl|details|scheda\b|propriet|bearbeiten|ändern|modifier|modificar|editar)")


def _mouse_fermo(e: dict, a: dict, scrivere: bool) -> bool:
    """Sul Mac un pulsante di un programma si preme da dentro (il comando vero resta in «io»), e anche in un campo ci si mette da dentro: il mouse resta all'utente."""
    from . import elementi
    if not mac.SU_MAC or a.get("doppio") or _bottone(a.get("tasto")) != "left":
        return False
    if scrivere:
        return bool(a.get("testo")) and e["t"] in elementi._CAMPI and not e.get("img")
    e["io"] = mac.da_dentro().da_premere(e)
    return e["io"] is not None


def _porta_su(a: dict, durata: float = 0.35, scrivere: bool = False) -> tuple[dict, int, int]:
    """Il cursore sull'elemento detto per numero e nome (dentro una fila di gesti basta il nome): (elemento, x, y)."""
    from . import elementi
    e: dict = {}

    def dove(dati: dict | None) -> tuple[int, int]:
        e.clear()
        letti = (dati or riscontro.ultimo_letto() or {}).get("elementi") or []
        poco = len(letti) < posto.POCHI and not (scrivere and any(x["t"] in elementi._CAMPI for x in letti))  # quello che ha dentro non lo dice
        if not (poco and (scritta := _scritta(a.get("nome"), scrivere))):
            try:
                scritta = elementi.elemento(a.get("numero"), str(a.get("nome") or ""), dati, "" if poco and scrivere else str(a.get("serie") or ""), scrivere)
            except elementi.Errore as exc:
                if not scrivere and (gia := _gia_scelto(a.get("nome"), letti)):
                    raise _GiaCosi(gia) from exc
                scritta = None if poco or isinstance(exc, (elementi.Tanti, elementi.Spento)) else _scritta(a.get("nome"), scrivere)
                if not scritta or _di_un_altro(scritta, a.get("nome"), letti):
                    adesso = elementi.dopo_azione(0.5) if isinstance(exc, elementi.Altrove) else ""   # con l'elenco di quella che c'e' davanti, decide subito
                    raise ErroreSchermo(ACCANTO_NIENTE if poco and scrivere and not adesso else str(exc) + adesso) from exc
        e.update(_dove_si_scrive(scritta, letti) if scrivere and not (scritta.get("testa") or scritta.get("cornice")) else scritta)
        if scrivere and (e.get("testa") or e.get("cornice")):
            apre = next((x["n"] for x in letti if x["t"] == "Button" and _APRE_LA_SCHEDA.match(x["n"].strip())), "")
            raise ErroreSchermo(f"«{e['n'][:50]}» e' il nome di una colonna della tabella, non un campo dove scrivere: cliccandolo si cambia l'ordine delle righe. Per cambiare un dato: clicca "
                                "la riga, poi " + (f"«{apre[:40]}»" if apre else "aprila col doppio clic («doppio»)") + ", e scrivi nel campo della scheda che si apre. Per trovare una riga usa "
                                "pc_elementi con «cerca», o la casella di ricerca del programma.")
        _si_puo(e, elementi._nome_pulito(a.get("nome")))  # anche per scrivere si clicca: su un pulsante sarebbe premerlo
        if not scrivere and a.get("_icona") is False and e["t"] == "Text" and icone.forse_detta_in_fondo(e, dati or riscontro.ultimo_letto()):
            raise _ForseIcona
        if scrivere and e.get("p"):
            raise ErroreSchermo("Quello è un campo password: Jack non scrive password. Chiedi all'utente di scriverla lui e di dirti quando ha fatto.")
        return e["x"], e["y"]
    try:
        x, y = _porta(dove, lambda _x, _y: None if _mouse_fermo(e, a, scrivere) else DRITTO if e["t"] == "MenuItem" else durata)
        if _coperto_da_una_tendina(e, x, y):
            _pg().press("esc")   # chiude lei, e lascia scelto quello che c'era
            mano.mio()
            time.sleep(0.15)
            x, y = _porta(dove, durata)
    except ErroreSchermo:
        if not e and a.get("nome"):
            ricordo.non_c_e(a["nome"], riscontro.ultimo_letto())
        raise
    a["_elemento"] = e
    return e, x, y


_COI_PUNTINI = re.compile(r"(?:\.\.\.|…)\s*$")
_IN_ARRIVO: dict[str, dict] = {}   # chat -> la voce coi puntini scelta da poco, di cui non si e' ancora vista la finestra


def _non_ancora(e: dict, davanti: int, prima: dict | None) -> str:
    """«Esporta elenco...»: i puntini vogliono dire che si apre una finestra. Se ancora non si vede (su un PC lento anche sei secondi) lo si dice: rifatto subito, se ne aprono due e la
    seconda resta li' a bloccare il programma (25/12/2026)."""
    _IN_ARRIVO.pop(insieme.chat_adesso() or "", None)
    nome = str(e.get("n") or "")
    if not WINDOWS or mac.altrove() or not _COI_PUNTINI.search(nome) or e.get("t") not in ("MenuItem", "Button", "SplitButton") or posto._davanti() != davanti:
        return ""
    if e["t"] != "MenuItem" and gesti_delicati.e_un_browser(pc_guardia.finestra(davanti)[0]):   # «Continua a leggere...» in una pagina si apre sul posto
        return ""
    usabili = lambda d: {(x["t"], x["n"]) for x in (d or {}).get("elementi") or [] if x["t"] in ("Edit", "ComboBox", "Button", "CheckBox", "RadioButton")}  # noqa: E731
    if len(usabili(riscontro.ultimo_letto()) - usabili(prima)) > 1:   # si e' aperta dentro alla stessa finestra
        return ""
    _IN_ARRIVO[insieme.chat_adesso() or ""] = {"nome": _piatto(nome), "hwnd": davanti, "quando": time.time()}
    return f" La finestra di «{nome[:50]}» non si vede ancora: su un PC lento ci mette qualche secondo. Rileggi con pc_elementi prima di sceglierla di nuovo."


def _era_in_arrivo(nome: str) -> str:
    """La sta scegliendo di nuovo, e la finestra della prima volta puo' ancora arrivare: la si aspetta un po', e se arriva basta quella."""
    attesa = _IN_ARRIVO.pop(insieme.chat_adesso() or "", None)
    if not attesa or _piatto(nome) != attesa["nome"] or time.time() - attesa["quando"] > 40:
        return ""
    sua, fine = pc_guardia.finestra(attesa["hwnd"])[0], time.time() + 6.0
    while time.time() < fine:
        ora = posto._davanti()
        if ora and ora != attesa["hwnd"] and pc_guardia.finestra(ora)[0] == sua:
            return f"«{nome[:50]}» l'avevi gia' scelto, e la sua finestra e' comparsa adesso: non l'ho scelto un'altra volta." + _dopo(4.0)
        time.sleep(0.2)
    return ""


def _dal_menu(a: dict, via: list[str]) -> str:
    """«File > Salva con nome»: la voce si sceglie senza aprire il menu, o se il programma non lo permette aprendolo col mouse."""
    from . import elementi
    posto.pronto(tastiera=True)
    davanti, letto = posto._davanti(), riscontro.ultimo_letto()
    _si_lascia_usare(davanti)
    try:
        voce = menu.trova(via)
    except menu.Errore as exc:
        raise ErroreSchermo(str(exc)) from exc
    if voce:
        _si_puo({"n": voce["via"][-1], "t": "Button"}, via[-1])
        pc_guardia.premi(davanti, {"n": voce["via"][-1], "t": "MenuItem"}, a)
        riscontro.prima()
        try:
            fatto = menu.premi(voce)
        except menu.Errore as exc:
            raise ErroreSchermo(str(exc)) from exc
        tasti = [_NOMI_TASTI.get(t, t) for t in voce["tasti"].split("+")]
        if not fatto and all(t in _pg().KEY_NAMES for t in tasti):
            tastiera.insieme(_pg(), *tasti)
            fatto = True
        if fatto:
            mano.mio()
            a["_elemento"] = {"via": voce["via"]}
            riscontro.posa(0.5)
            dopo = _dopo(4.0)
            return f"Scelto «{' > '.join(voce['via'])}» nei menu." + _non_ancora({"n": voce["via"][-1], "t": "MenuItem"}, davanti, letto) + dopo
        via = voce["via"]
    serie = str(a.get("serie") or f"menu {time.time()}")
    elementi.in_fila(serie)
    a["_elemento"] = {"via": via}
    for i, pezzo in enumerate(via):
        try:
            clicca_elemento({"nome": pezzo, "serie": serie, "comando_ok": a.get("comando_ok")})
        except (ErroreSchermo, pc_guardia.Vietato, pc_guardia.Permesso) as exc:
            if i and not cornice.fermato():  # il menu aperto per cercarla si richiude: lasciato li' coprirebbe il resto
                with contextlib.suppress(Exception):
                    for _ in range(i):
                        _pg().press("esc")
                    mano.mio()
            if isinstance(exc, pc_guardia.Permesso):
                raise
            raise ErroreSchermo((f"Nel menu «{' > '.join(via[:i])}» no: " if i else "") + str(exc)) from exc
    dopo = _dopo(4.0)
    return f"Scelto «{' > '.join(via)}»." + _non_ancora({"n": via[-1], "t": "MenuItem"}, davanti, letto) + dopo


_APERTI: dict[str, dict] = {}   # chat -> quale clic ha fatto comparire quali voci: un menu che intanto si e' chiuso si riapre da li'


def _segna_aperto(e: dict, prima: dict | None) -> None:
    """Dopo un clic su «File»: le voci di menu comparse vengono da li'."""
    ora = riscontro.ultimo_letto() or {}
    c_erano = {(x["t"], x["n"]) for x in (prima or {}).get("elementi") or []}
    nuove = {x["n"] for x in ora.get("elementi") or [] if x["t"] in ("MenuItem", "ListItem") and x["n"] and (x["t"], x["n"]) not in c_erano}
    if len(_APERTI) > 50:
        _APERTI.clear()
    if nuove and e.get("n") and not e.get("img"):
        _APERTI[insieme.chat_adesso() or ""] = {"da": e["n"], "tendina": e.get("t") == "ComboBox", "voci": nuove, "hwnd": ora.get("hwnd"), "quando": time.time()}


def _scelta_di(a: dict) -> str:
    """«Clicca Sabaudia», che e' una delle scelte del menu a tendina chiuso «Paese» (l'elenco le dice): il nome di quel menu. "" = di nessuno, o di piu' d'uno."""
    from . import elementi
    voluto = pc_pagina.piano(elementi._nome_pulito(a.get("nome")))
    if not voluto or a.get("doppio") or _bottone(a.get("tasto")) != "left":
        return ""
    sue = [e for e in (riscontro.ultimo_letto() or {}).get("elementi") or [] if e["t"] == "ComboBox" and e.get("n") and any(pc_pagina.piano(v) == voluto for v in e.get("o") or [])]
    return sue[0]["n"] if len(sue) == 1 else ""


def _riapri(a: dict) -> bool:
    """La voce chiesta stava in un menu aperto un attimo fa, e il menu si e' chiuso (24/12/2026: in Paint fra «File» e «Stampa»): lo si riapre."""
    from . import elementi
    aperto, voluto = _APERTI.get(insieme.chat_adesso() or ""), elementi._nome_pulito(a.get("nome")) or elementi.nome_del_numero(a.get("numero"))
    if a.get("_riaperto") or not aperto or not voluto or time.time() - aperto["quando"] > 300 or posto._davanti() != aperto["hwnd"]:
        return False
    if voluto not in aperto["voci"]:   # «Registra un rientro» e' «Registra un rientro...» (25/12/2026: per tre puntini il menu restava chiuso, e il lavoro non si faceva)
        giuste = {e["n"] for e in pc_pagina.con_nome([{"n": v} for v in aperto["voci"]], voluto)}
        if len(giuste) != 1:
            return False
        voluto = giuste.pop()
    a["nome"] = voluto
    if aperto.get("tendina"):   # una voce di un menu a tendina: la si sceglie da li', senza inseguire il mouse
        return True
    try:
        clicca_elemento({"nome": aperto["da"], "_riaperto": True, "comando_ok": a.get("comando_ok")})
    except (ErroreSchermo, pc_guardia.Vietato, pc_guardia.Permesso):
        return False
    return True


def clicca_elemento(a: dict) -> str:
    pg, via = _pg(), menu.strada(a.get("nome")) if not a.get("numero") else []
    if not a.get("serie") and (arrivata := _era_in_arrivo(via[-1] if via else str(a.get("nome") or ""))):
        return arrivata
    if via:
        return _dal_menu(a, via)
    a["_icona"] = bool(a.get("_icona")) or not a.get("nome")
    try:
        e, x, y = _porta_su(a)
    except _GiaCosi as gia:
        return str(gia) + _dopo(1.0)
    except _ForseIcona:
        from . import elementi
        a.update(_icona=True, **({"numero": None} if icone.scopri(elementi._nome_pulito(a["nome"]))[0] else {}))
        return clicca_elemento(a)
    except ErroreSchermo as exc:
        from . import elementi
        if a.get("nome") and isinstance(exc.__cause__, elementi.Errore) and not isinstance(exc.__cause__, (elementi.Spento, elementi.Tanti, elementi.Altrove)):
            trovata, letti = icone.scopri(elementi._nome_pulito(a["nome"])) if not a.get("_icona") else (False, [])   # forse e' un pulsante fatto solo di un disegno: ci si passa sopra e si legge che cosa dice
            if trovata:   # una volta sola: il 25/12/2026, in un programma con la barra disegnata, si richiamava da solo per cinque minuti
                a.update(numero=None, _icona=True)
                return clicca_elemento(a)
            if letti:
                raise ErroreSchermo(str(exc) + icone.racconta(a["nome"], letti)) from exc.__cause__
        if not isinstance(exc.__cause__, (elementi.Spento, elementi.Tanti)) and (sua := _scelta_di(a)):
            return scrivi_testo({**{k: v for k, v in a.items() if k not in ("numero", "voce", "acceso", "doppio", "tasto", "invio")}, "nome": sua, "testo": elementi._nome_pulito(a["nome"])})
        if isinstance(exc.__cause__, (elementi.Spento, elementi.Tanti)) or not _riapri(a):   # grigia, o ce n'e' piu' d'una: il menu e' aperto
            raise
        if (aperto := _APERTI.get(insieme.chat_adesso() or "") or {}).get("tendina"):
            return scrivi_testo({**{k: v for k, v in a.items() if k not in ("numero", "voce", "acceso", "doppio", "tasto", "invio")}, "nome": aperto["da"], "testo": a["nome"]})
        a.update(numero=None, _riaperto=True)   # proprio questo: chi ha chiamato ci guarda dentro che cosa si e' cliccato
        e, x, y = _porta_su(a)
    from . import elementi
    if e["t"] == "Text" and (tasti := elementi.risposte(e, riscontro.ultimo_letto())):
        raise ErroreSchermo(f"NON CLICCATO: «{' '.join(e['n'].split())[:120]}» e' la domanda, non un pulsante. Si risponde con pc_clicca_elemento su " + " o ".join(f"«{t[:40]}»" for t in tasti) + ".")
    detto = str(a.get("voce") or a.get("testo") or "" if e["t"] == "ComboBox" else a.get("testo") or "" if e["t"] in ("Edit", "Document", "Slider") else "").strip()
    if detto and _piatto(detto) != _piatto(e["n"]):
        # «clicca Persone, testo 4», «scegli No in Consenso privacy»: su un campo o una tendina vuol dire scriverci. Senza Invio: se manda qualcosa lo controlla il server.
        return scrivi_testo({**{k: v for k, v in a.items() if k not in ("voce", "acceso", "doppio", "tasto", "invio")}, "testo": detto})
    if isinstance(a.get("acceso"), bool) and acceso(e) is a["acceso"]:   # «spunta la newsletter», e la spunta c'e' gia': un clic la toglierebbe
        return f"«{e['n'][:50]}»: era gia' cosi' ({e['s'].split(', ')[0]}), non l'ho toccato." + _dopo(1.0)
    if _bottone(a.get("tasto")) == "left":
        pc_guardia.premi(posto._davanti(), e, a, bool(a.get("doppio")))
    else:
        pc_guardia.clicca(x, y, a, _bottone(a.get("tasto")))
    era, dove, davanti = riscontro.ultimo_letto(), "", posto._davanti()
    conferma = lambda: finestra_file.il_pulsante({"ok": "si"}, e["n"]) or e["n"] and e["n"] == ((era or {}).get("di_file") or {}).get("ok")   # «Salva», o come lo chiama il programma («Esporta»)  # noqa: E731
    if a.get("cartella") and (WINDOWS or mac.altrove()) and e["t"] in ("Button", "SplitButton") and conferma():
        a["_nome_scritto"], dove = finestra_file.dove_chiesto(posto._davanti(), str(a["cartella"]))   # sta per confermare «Salva con nome»
    suo = e.pop("io", None)
    riscontro.prima()
    a["_da_dentro"] = suo is not None and mac.da_dentro().clic(suo)
    if not a["_da_dentro"]:
        if suo is not None:   # non l'ha presa: ci va il mouse, che era rimasto dov'era
            _porta(lambda _dati: (x, y), 0.35)
            riscontro.prima()
        pg.click(x, y, clicks=2 if a.get("doppio") else 1, interval=0.12, button=_bottone(a.get("tasto")))
    mano.mio()
    a_vista.cliccato(posto._davanti(), e)
    riscontro.posa(0.4)
    dopo = _dopo(4.0)
    _segna_aperto(e, era)
    return (f"Cliccato «{(e['n'] or 'campo senza nome')[:50]}»" + (", letto nell'immagine: qui i pulsanti non dicono il loro nome" if e.get("img") else "")
            + "." + dove + _non_ancora(e, davanti, era) + dopo)


def acceso(e: dict) -> bool | None:
    """Una casella spuntata, una scelta fatta. None = non e' una di quelle, o non dice com'e'."""
    stati = str(e.get("s") or "").split(", ")
    si, no = {"CheckBox": ("spuntata", "non spuntata"), "RadioButton": ("scelta", "non scelta")}.get(e.get("t"), ("", ""))
    return True if si and si in stati else False if no and no in stati else None


def _scelta_detta(testo: str) -> dict | None:
    """«Scegli «Azienda» in «Tipo cliente»»: Tipo non e' un campo, ma Azienda e' una delle scelte che si vedono."""
    from . import tabelle
    voluto = tabelle.piatto(testo)
    sue = [e for e in (riscontro.ultimo_letto() or {}).get("elementi") or [] if voluto and e["t"] in ("RadioButton", "CheckBox") and tabelle.piatto(e["n"]) == voluto]
    return sue[0] if len(sue) == 1 else None


def _suo(e: dict) -> dict | None:
    """Lo stesso elemento nell'ultima lettura: com'e' adesso."""
    ora = [x for x in (riscontro.ultimo_letto() or {}).get("elementi") or [] if x["t"] == e.get("t") and x["n"] == e.get("n")]
    return min(ora, key=lambda x: abs(x["x"] - e["x"]) + abs(x["y"] - e["y"])) if ora else None


def _domanda(era: dict | None) -> bool:
    """Dopo il clic sono comparsi pulsanti nuovi? Allora il programma ha risposto con una domanda («Sei sicuro?»): rifare il clic non e' il
    rimedio. «Apri» e «Chiudi» sono le freccine dei menu a tendina."""
    nomi = lambda d: {e["n"] for e in (d or {}).get("elementi") or [] if e["t"] in ("Button", "Hyperlink") and not e.get("su")}
    return any(not parole_pc.APRE_O_CHIUDE.match(n) for n in nomi(riscontro.ultimo_letto()) - nomi(era))


def _rimedia(nome: str, a: dict, giudizio: dict, era: dict | None) -> str:
    """Il gesto non e' arrivato, e lo si sa: la casella e' come prima, il campo non ha preso il testo. Certi programmi (e domani magari un sistema
    nuovo) non danno retta al mouse e ai tasti di un altro programma: si fa la stessa cosa in un altro modo, una volta, e la si ricontrolla.
    "" = non c'era niente da rifare, o non si puo'. Mai per un pulsante qualunque: rifarlo potrebbe fare la cosa due volte."""
    from . import elementi
    e, davanti = a.get("_elemento") or {}, posto._davanti()
    ora = _suo(e) if e.get("t") and not e.get("img") and not e.get("p") else None
    # un messaggio di Windows si guarda anche senza rileggerlo: su un PC lento la rilettura era caduta e il clic perso restava perso (26/12/2026)
    nel_messaggio = nome == "clicca_elemento" and not a.get("_da_dentro") and e.get("t") == "Button" and not e.get("img") and not e.get("p") and (era or {}).get("hwnd") == davanti \
        and bool(finestra_file.nel_messaggio(davanti, e["n"]))
    if not (ora or nel_messaggio) or davanti != (riscontro.ultimo_letto() or {}).get("hwnd", davanti) or mano.toccato():
        return ""
    if nome == "clicca_elemento":
        niente = giudizio.get("effetto") == "niente"
        if a.get("_da_dentro"):   # sul Mac: il rimedio e' il mouse. Subito solo per una casella, che dice com'e'; un pulsante potrebbe aver gia' fatto qualcosa che non si vede
            ferma = elementi.come_prima(e, ora, niente)
            if ferma or niente:
                mac.da_dentro().sordo(e)
            if not ferma or not niente and _domanda(era):
                return ""
            _porta(lambda _dati: (ora["x"], ora["y"]), 0.35)
            riscontro.prima()
            _pg().click(ora["x"], ora["y"])
            mano.mio()
            riscontro.posa(0.4)
            return f"Cliccato «{(e['n'] or '')[:50]}»." + _dopo(2.0)
        if a.get("doppio") or _bottone(a.get("tasto")) != "left" or not nel_messaggio and (not elementi.come_prima(e, ora, niente) or not niente and _domanda(era)):
            return ""
        riscontro.prima()
        if not (finestra_file.premi_nel_messaggio(davanti, e["n"]) if nel_messaggio else elementi.senza_clic(ora)):
            return ""
        mano.mio()
        riscontro.posa(0.4)
        return f"Cliccato «{(e['n'] or '')[:50]}» (il mouse qui non arrivava: fatto senza)." + _dopo(2.0)
    testo = str(a.get("testo") or "")
    if mac.altrove() and ora.get("nome_file"):   # si e' gia' visto che c'e'; sul Mac pero' nel campo resta il nome senza la cartella
        return ""
    if nome != "scrivi_testo" or a.get("invio") or not testo or not ora.get("l") or ora.get("v") != e.get("v") or _piatto(testo)[:40] in _piatto(ora.get("v")):
        return ""
    for modo in ("gli appunti", "il campo stesso"):
        riscontro.prima()
        if modo == "gli appunti":
            com_erano = _incolla(_pg(), testo) if tastiera.vera(_pg()) or mac.altrove() else None
            riscontro.posa(0.4)
            tastiera.rimetti(com_erano)
        elif not elementi.metti(ora, testo if a.get("sostituisci") or not ora.get("v") else ora["v"] + testo):
            return ""
        mano.mio()
        esito = f"Scritto ({len(testo)} caratteri), passando per {modo}: i tasti qui non arrivavano." + _dopo(1.0)
        if (adesso := _suo(e)) and _piatto(testo)[:40] in _piatto(adesso.get("v")):
            return esito
    return ""


_CHIUDONO = ("clicca", "clicca_elemento", "premi_tasti", "scrivi_testo")   # i gesti che possono chiudere «Salva con nome»
_SENZA_NOTA = re.compile(r"(?s) \((?:CONTROLLO|" + re.escape(riscontro.SENZA_EFFETTO) + r"):.*")


def _nome_e_conferma(nome: str, a: dict, salva: dict) -> tuple[str, bool]:
    """(il nome scritto con questo gesto, ha confermato?) per finestra_file.dopo."""
    scritto = str(a.get("_nome_scritto") or "")
    if nome == "scrivi_testo":
        return scritto or str(a.get("testo") or ""), bool(a.get("invio"))
    if nome == "premi_tasti":
        return scritto, str(a.get("tasti") or "").strip().lower() in ("invio", "enter", "return")
    e = a.get("_elemento") or {}
    return scritto, bool(salva["ok"]) and _piatto(e.get("n")) == _piatto(salva["ok"])


_POI_UN_AVVISO = ("apri", "finestre", "clicca", "clicca_elemento", "premi_tasti", "scrivi_testo")


def _via_gli_avvisi(nome: str, a: dict, testo: str) -> str:
    """Davanti a quello che Jack ha appena aperto c'e' un avviso (avvisi.py): si toglie subito, e solo dicendo di no. Aprendo qualcosa, anche il benvenuto e le
    novita', piu' d'uno di fila; dopo un altro gesto solo i cookie, e non se e' proprio a quelli che si sta rispondendo. A Jack arriva quello che c'e' dopo."""
    if (nome not in _POI_UN_AVVISO or testo.startswith("PAUSA") or nome == "finestre" and not a.get("porta_davanti") or nome == "scrivi_testo" and not a.get("invio")
            or nome != "apri" and avvisi.risponde_ai_cookie(a.get("nome"))):
        return testo
    c_e = lambda e, letto: any(x["t"] == e["t"] and x["n"] == e["n"] and abs(x["x"] - e["x"]) + abs(x["y"] - e["y"]) < 60 for x in letto.get("elementi") or [])
    for _ in range(4 if nome == "apri" else 1):
        letto = riscontro.ultimo_letto() or {}
        voci = letto.get("elementi") or []
        biscotti = avvisi.cookie(voci)
        e = biscotti or (avvisi.benvenuto(voci) if nome == "apri" else None)
        if not e or letto.get("hwnd") != posto._davanti() or mano.toccato():
            break
        cornice.muove(True)
        try:
            dopo = clicca_elemento({"nome": e["n"]})
        except (ErroreSchermo, pc_guardia.Vietato, pc_guardia.Permesso, mano.Cambiato):
            break  # l'avviso resta nell'elenco: decide l'AI
        finally:
            cornice.muove(False)
        testa, elenco = testo.partition("\n\nAdesso")[0], dopo.partition("\n\n")[2]
        ora = riscontro.ultimo_letto()
        if e["t"] == "RadioButton" and any(x["n"] == e["n"] and avvisi.scelto(x) for x in (ora or {}).get("elementi") or []):   # «Non consentire» adesso e' scelto: resta li', e il giro dopo si preme «Conferma e continua»
            testo = testa + ("\n\n" + elenco if elenco else "")
            continue
        if ora and c_e(e, ora):
            return testa + "\n\n" + elenco if elenco else testo
        testo = testa + (f" (Ai cookie ho risposto «{e['n'][:40]}».)" if biscotti else f" (Davanti c'era un avviso: l'ho tolto con «{e['n'][:40]}».)") + ("\n\n" + elenco if elenco else "")
    return testo


def _letto_e_chiuso(nome: str, a: dict, testo: str, era: dict | None) -> str:
    """Il programma ha risposto con un messaggio che ha solo «OK»: lo si racconta, lo si chiude, e si rilegge quello che c'e' sotto. Prima l'elenco finiva a «OK», e un'AI vera non ritrovava
    piu' il cliente da scegliere: diciotto passi, e l'abbonamento non rinnovato (24/12/2026)."""
    if nome not in ("clicca_elemento", "clicca", "premi_tasti", "scrivi_testo") or not era or not era.get("hwnd") or testo.startswith("PAUSA"):
        return testo
    detti, pulsante, elenco = [], "", ""
    for _ in range(3):   # a volte ne arriva un altro subito dopo
        letto = riscontro.ultimo_letto() or {}
        quale = letto.get("hwnd")
        if not quale or quale == era["hwnd"] or quale != posto._davanti() or not _dello_stesso(letto, era) or mano.toccato():
            break
        if letto.get("caricando") or not (trovato := avvisi.solo_da_leggere(letto.get("elementi") or [])):
            break
        e, detto = trovato
        # Solo i messaggi fatti dal sistema, con dentro scritte e pulsanti e nient'altro: una finestra qualunque con un solo «Chiudi» puo' essere la scheda che l'utente voleva vedere, un
        # elenco disegnato dal programma o un invio a meta', e da fuori non si distingue. Li' decide l'AI.
        if not (WINDOWS or mac.altrove()) or not finestra_file.nel_messaggio(quale, e["n"]):
            break
        cornice.muove(True)
        try:
            pc_guardia.premi(quale, e, {})
            if finestra_file.premi_nel_messaggio(quale, e["n"]):
                mano.mio()
                riscontro.posa(0.2)
                dopo = _dopo(3.0)
            else:
                dopo = "\n\n" + clicca_elemento({"nome": e["n"]}).partition("\n\n")[2]
        except (ErroreSchermo, pc_guardia.Vietato, pc_guardia.Permesso, mano.Cambiato):
            break  # resta li': decide l'AI
        finally:
            cornice.muove(False)
        if (riscontro.ultimo_letto() or {}).get("hwnd") == quale:
            break
        detti.append(detto)
        pulsante, elenco = e["n"], dopo
    if not detti:
        return testo
    testa = _SENZA_NOTA.sub("", testo.partition("\n\nAdesso")[0])
    return (f"{testa} (CONTROLLO: {passi_del_programma(detti)}. Aveva solo «{pulsante[:20]}», e l'ho gia' chiuso.)" + elenco)


def _dello_stesso(letto: dict, era: dict) -> bool:
    """Le due finestre sono dello stesso programma? Di solito basta il nome; con Wayland il messaggio di un programma GTK 4 ne dice un altro, e si guarda il processo."""
    if (letto.get("app") or "") == (era.get("app") or ""):
        return True
    di_chi = {w["numero"]: w["pid"] for w in mac.finestre()} if mac.altrove() else {}
    suo = di_chi.get(era["hwnd"])
    return bool(suo) and suo == di_chi.get(letto["hwnd"])


def passi_del_programma(detti: list[str]) -> str:
    return "il programma ha risposto " + ", poi ".join(f"«{d}»" for d in detti)


def _piatto(t) -> str:
    return re.sub(r"\W", "", str(t or "")).lower()


def leggi_elementi(a: dict) -> str:
    from . import elementi
    prima, nota = posto.mio(), posto.per_leggere()
    try:
        testo = elementi.leggi(str(a.get("cerca") or ""), pronto=2.5)[0]  # se carica, aspetta un attimo
        return testo + (nota or posto.cambiata_intanto(prima) or posto.nota_jack())
    except elementi.NonSiLegge as exc:
        scritte = al_posto_dell_elenco()
        if scritte:
            return ("I pulsanti di questa finestra non si lasciano leggere, le scritte si'. Un pulsante o una casella: pc_clicca_elemento col nome che si legge; un campo: "
                    "pc_scrivi_testo con «nome» = la scritta che ha accanto.\n" + scritte + nota)
        raise ErroreSchermo(str(exc) + nota) from exc
    except elementi.Errore as exc:
        trovata, letti = icone.scopri(str(a["cerca"])) if str(a.get("cerca") or "").strip() and not isinstance(exc, elementi.Impegnato) else (False, [])
        if trovata:
            with contextlib.suppress(elementi.Errore):
                return elementi.leggi(str(a["cerca"]))[0] + nota
        raise ErroreSchermo(str(exc) + icone.racconta(str(a.get("cerca") or ""), letti) + nota) from exc


def _negli_appunti(testo: str) -> dict | None:
    """Ritorna com'erano gli appunti, da rimettere quando il testo e' arrivato (tastiera.rimetti)."""
    if mac.altrove():
        mac.scrivi_appunti(testo)
        return None
    try:
        return tastiera.negli_appunti(testo)
    except (AttributeError, OSError, ValueError):
        pass  # come prima, con un programma di Windows
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command",
         "[Console]::InputEncoding=[Text.Encoding]::UTF8; Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
        input=testo.encode("utf-8"), capture_output=True, timeout=20,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def _incolla(pg, testo: str) -> dict | None:
    """Incolla il testo dove c'e' il cursore. Sul Mac con cmd+v, e poi rimette gli appunti di prima; su Windows li ritorna: si
    rimettono a testo arrivato, se no il programma incollerebbe quelli."""
    if mac.altrove():
        mac.controlla_accessibilita()
        mac.incolla(testo)
        return None
    com_erano = _negli_appunti(testo) if tastiera.vera(pg) else None
    posto.pronto(tastiera=True)  # preparare gli appunti richiede un attimo: davanti c'e' ancora la finestra giusta?
    if not tastiera.incolla_da_dentro(pg):
        tastiera.insieme(pg, "ctrl", "v")
    return com_erano


def _arrivato(testo: str, massimo: float = 2.5) -> None:
    """I tasti stanno in fila finche' il programma non li prende, e certi ci mettono anche un secondo (il Blocco note di Windows 11): un ctrl+s premuto subito dopo salvava meta' del
    testo, e gli appunti si rimettevano a posto prima che avesse incollato (25/12/2026). Si va avanti appena si legge tutto, o quando il campo non cambia piu'."""
    from . import elementi
    solo = lambda t: re.sub(r"\W", "", str(t or "")).lower()  # noqa: E731
    voluto, fine, era, ferma = solo(testo)[-24:], time.monotonic() + massimo, None, 0.0
    while voluto and time.monotonic() < fine:
        c_e = elementi.testo_col_cursore()
        if c_e is None or voluto in solo(c_e):
            return
        if c_e != era:
            era, ferma = c_e, time.monotonic()
        elif time.monotonic() - ferma > (0.3 if c_e else 0.15):   # vuoto e resta vuoto: e' un campo che non lo dice (Documenti Google)
            return
        time.sleep(0.04)


def _tutto_scelto() -> None:
    """Dopo ctrl+a: nei campi di testo dei programmi vecchi quei tasti non selezionano niente, e il testo nuovo si aggiungeva a
    quello di prima. Li' si chiede la selezione direttamente al campo. Negli altri campi e programmi non fa niente."""
    if not WINDOWS or mac.altrove():
        return
    try:
        import ctypes
        from ctypes import wintypes

        class Dove(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("flags", wintypes.DWORD), *((n, wintypes.HWND) for n in
                        ("attiva", "campo", "cattura", "menu", "sposta", "cursore")), ("zona", wintypes.RECT)]
        u, d = ctypes.windll.user32, Dove(cb=ctypes.sizeof(Dove))
        finestra = wintypes.HWND(posto._davanti())
        if not u.GetGUIThreadInfo(u.GetWindowThreadProcessId(finestra, None), ctypes.byref(d)) or not d.campo:
            return
        classe = ctypes.create_unicode_buffer(128)
        u.GetClassNameW(wintypes.HWND(d.campo), classe, 128)
        if not re.search(r"(?i)(^|\.|^t)(rich)?edit", classe.value):
            return

        def chiedi(cosa: int, w: int = 0, l: int = 0) -> int:
            esito = ctypes.c_size_t()
            u.SendMessageTimeoutW(wintypes.HWND(d.campo), cosa, ctypes.c_size_t(w), ctypes.c_ssize_t(l), 2, 500, ctypes.byref(esito))
            return esito.value
        time.sleep(0.05)
        scelto = chiedi(0x00B0)  # EM_GETSEL: inizio nei 16 bit bassi, fine negli alti (i testi lunghi danno -1: non si tocca)
        if scelto & 0xFFFF == scelto >> 16 & 0xFFFF and scelto & 0xFFFFFFFF != 0xFFFFFFFF and chiedi(0x000E):  # WM_GETTEXTLENGTH
            chiedi(0x00B1, 0, -1)  # EM_SETSEL: tutto
    except Exception:  # noqa: BLE001 - resta quello che ha fatto ctrl+a
        pass


def _da_scrivere(testo) -> str:
    """Senza i caratteri che battuti sarebbero un tasto (Esc, Invio, ctrl+C): restano gli «a capo» e i Tab."""
    testo = str(testo or "").replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n").replace("\u2029", "\n")
    return "".join(c for c in testo if c in "\n\t" or unicodedata.category(c) != "Cc")


def _solo_clic(a: dict, nome: str, voluto: bool) -> dict:
    return {**{k: v for k, v in a.items() if k in ("numero", "serie", "comando_ok", "titolo")}, "nome": nome, "acceso": voluto}


def scrivi_testo(a: dict) -> str:
    if str(a.get("al_posto_di") or "").strip():   # una parola dappertutto nel testo aperto, non un campo da riempire
        from . import parole_aperte
        return parole_aperte.cambia(a)
    pg = _pg()
    testo = _da_scrivere(a.get("testo"))
    invio = bool(a.get("invio"))
    sostituisci = bool(a.get("sostituisci"))
    if not testo and not invio and not sostituisci:
        raise ErroreSchermo("Manca il testo da scrivere.")
    if len(testo) > MAX_TESTO:
        raise ErroreSchermo("Testo troppo lungo da scrivere a mano (massimo 5000 caratteri): per i file usa scrivi_file.")
    from . import elementi
    campo, com_erano, nel_nome, dove = None, None, 0, ""
    if testo and a.get("foglio_nuovo") and (dove := _foglio_nuovo(pg)):
        a, sostituisci = {k: v for k, v in a.items() if k not in ("numero", "nome", "sostituisci", "in_cima")}, False
    if a.get("numero") or str(a.get("nome") or "").strip():  # prima il clic nel campo: qui, senza un altro giro
        try:
            campo, x, y = _porta_su(a, scrivere=True)
            if campo["t"] in ("Button", "SplitButton", "MenuItem", "Hyperlink", "TabItem") and not testo:   # scrivere «niente» in un pulsante era premerlo, senza i controlli di chi preme
                raise ErroreSchermo(f"«{campo['n'][:60]}» si preme, non e' un campo. Per premerlo usa pc_clicca_elemento, con lo stesso numero e nome.")
            if campo["t"] in ("RadioButton", "CheckBox") and testo:   # «si'» in una casella vuol dire spuntarla, non batterci dei tasti
                sua = _scelta_detta(testo) if pc_pagina.si_o_no(testo) is None else None   # «Azienda» scritto nella casella «Privato»: la scelta giusta e' Azienda
                return clicca_elemento(_solo_clic(a if not sua else {**a, "numero": None}, (sua or campo)["n"], pc_pagina.si_o_no(testo) is not False))
        except ErroreSchermo as exc:
            if testo and (sua := _scelta_detta(testo)):
                return clicca_elemento(_solo_clic({**a, "numero": None}, sua["n"], True))
            raise ErroreSchermo(f"non ho potuto cliccare il campo «{elementi._nome_pulito(a.get('nome'))[:60]}», niente e' stato scritto: {exc}") from exc
        riscontro.prima()
        nel_nome = campo.get("nome_file") or 0
        testo, dove = _percorso_vero(testo, a) if nel_nome else (testo, "")
        vicino = _da_vicino(campo) if campo.get("img") else None
        if testo and campo["t"] == "Edit" and campo.get("v") and not campo.get("data"):  # «3 novembre 2026» dove c'e' «__/__/____»
            testo, com_era = campi_data.come_nel_campo(campo["v"], testo), testo
            sostituisci = sostituisci or testo != com_era
        pc_guardia.imposta(posto._davanti(), campo, testo, a)
        try:
            fatto = (elementi.imposta(campo, testo) if (campo["t"] in ("ComboBox", "Slider") or campo.get("data")) and testo and not nel_nome
                     and (mac.altrove() or tastiera.vera(pg)) else None)
        except elementi.Errore as exc:
            raise ErroreSchermo(str(exc)) from exc
        if fatto:
            mano.mio()
            riscontro.posa(0.35)
            return fatto + "." + _dopo(2.0)
        pc_guardia.premi(posto._davanti(), campo, a)
        da_dentro = bool(nel_nome and testo) and mac.altrove()   # sul Mac e su Linux il nome del file si scrive senza cliccare: per aprirne uno il campo puo' non esserci ancora
        if not da_dentro:
            if not (mac.SU_MAC and testo and mac.da_dentro().col_cursore(campo, sostituisci)):
                if mac.SU_MAC and testo:   # il mouse e' rimasto dov'era
                    _porta(lambda _dati: (x, y), 0.35)
                pg.click(x, y)
            mano.mio()
        if campo.get("img"):
            if not _ha_il_cursore(campo, vicino):
                raise ErroreSchermo(f"ho cliccato nel riquadro accanto a «{campo['n'][:60]}», ma il cursore non è comparso: non ho scritto niente. "
                                    "Clicca il punto giusto con pc_clicca, poi scrivi con pc_scrivi_testo senza «nome».")
        elif not da_dentro and (tastiera.vera(pg) or mac.altrove()):
            if campo["t"] == "ComboBox" and testo and not nel_nome:
                try:
                    fatto = _dalla_tendina(pg, campo, testo)
                except elementi.Errore as exc:
                    raise ErroreSchermo(str(exc)) from exc
                if fatto:
                    riscontro.posa(0.35)
                    return fatto + "." + _dopo(2.0)
            _cursore_giusto(pg, campo, x, y)
    posto.pronto(tastiera=True)
    davanti = posto._davanti()
    if testo and not campo and (tastiera.vera(pg) or mac.altrove()):
        dove += _prima_l_avviso(davanti)
    if campo:
        a_vista.cliccato(davanti, campo)
    if visto := campo if campo and campo.get("img") else None if campo else a_vista.col_cursore(davanti):   # un programma che si disegna da solo
        visto = _suo(visto) or visto
    _si_lascia_usare(davanti)
    if testo and not campo and (tastiera.vera(pg) or mac.altrove()) and (sua := campi_data.sotto_il_cursore()):  # ha cliccato un campo data e adesso ci scrive
        riscontro.prima()
        pc_guardia.scrivi(davanti, testo, a)
        try:
            fatto = campi_data.scrivi({"data": sua, "n": "data"}, testo)
        except ValueError as exc:
            raise ErroreSchermo(str(exc)) from exc
        if fatto:
            mano.mio()
            riscontro.posa(0.35)
            return fatto + "." + _dopo(2.0)
    if testo and not campo and (mac.altrove() or WINDOWS and tastiera.vera(pg)) and (nel_nome := finestra_file.col_cursore(davanti)):
        testo, dove = _percorso_vero(testo, a)   # la finestra «Salva con nome» si apre col cursore gia' li'
    if testo and not sostituisci and (nel_nome or pc_guardia.da_capo(davanti) or campo and not _a_meta(davanti, testo) and parole_pc.di_ricerca(str(campo.get("n") or ""))):
        # nel nome del file ce n'e' gia' uno proposto; nella barra degli indirizzi c'e' la pagina di adesso: «repubblica.it» ci finiva attaccato in fondo (25/12/2026)
        sostituisci, a = True, {**a, "sostituisci": True}
    seguito = _a_meta(davanti, testo)   # il resto di una scritta fermata a meta' va attaccato
    _INTERROTTO.pop(insieme.chat_adesso() or "", None)
    if testo and campo and not sostituisci and not seguito and _pieno(campo) and not pc_guardia.in_un_terminale(davanti) and _tutto_intero(campo, testo):
        sostituisci, a = True, {**a, "sostituisci": True}
    if testo and campo and not sostituisci and _pieno(campo) and (tastiera.vera(pg) or mac.altrove()) and not pc_guardia.in_un_terminale(davanti):
        testo = _si_aggiunge(pg, campo, testo, seguito, pc_pagina.e_una_mail(campo.get("n"), *pc_guardia.finestra(davanti)), bool(a.get("in_cima")))
    pc_guardia.scrivi(davanti, testo, a)
    gia_uguale = invio and testo.rstrip().endswith("=") and _calcolatrice(davanti)
    if gia_uguale:  # l'«=» ha gia' fatto il conto: con l'Invio lo rifa' sul risultato (347*28= e Invio dava 272.048)
        invio = False
    if not campo:
        riscontro.prima()
    messo = bool(nel_nome and testo and "\n" not in testo and _metti_il_nome(nel_nome, testo))   # tutto insieme: battendolo si apre l'elenco dei suggerimenti
    if messo:
        mano.mio()
    elif sostituisci and visto:
        _svuota_a_vista(pg, visto)
        mano.mio()
    elif sostituisci:  # una ricerca nuova: via quello che c'era nel campo, come farebbe una persona
        tastiera.insieme(pg, "ctrl", "a")  # sul Mac diventa cmd+a (vedi mac.combinazione)
        _tutto_scelto()
        if not testo:
            pg.press("backspace")
        mano.mio()
    suo_campo = tastiera.riquadro(pg) if testo.strip() and not messo else (None, "")
    if testo and not messo:
        # Un «a capo» battuto e' un Invio, e in una chat manda il messaggio; un Tab passa al campo dopo: quei testi si incollano.
        pezzo = 8 if mac.SU_MAC else tastiera.PEZZO
        if len(testo) <= tastiera.MASSIMO_BATTUTO and "\n" not in testo and "\t" not in testo and (not SU_LINUX or mac.si_batte(testo)) and not tastiera.si_incolla(pg):
            for i in range(0, len(testo), pezzo):
                try:
                    tastiera.scrivi(pg, testo[i:i + pezzo])
                except tastiera.NonArriva as exc:
                    raise ErroreSchermo("Windows non fa arrivare i tasti in questa finestra: di solito è di un programma aperto come "
                                        "amministratore. Lì può scrivere solo l'utente.") from exc
                mano.mio()
                time.sleep(0.08 if mac.SU_MAC else 0.025)
                if mano.toccato():  # ha preso il mouse o la tastiera mentre scrivevo
                    mano.aspetta()
                    mano.mio()
                    if i + pezzo < len(testo):
                        _INTERROTTO[insieme.chat_adesso() or ""] = (davanti, testo[i + pezzo:])
                    return (f"PAUSA: l'utente ha usato il PC mentre scrivevi. Hai scritto solo «{testo[:i + pezzo]}». "
                            "Controlla dove sei (qui sotto) e scrivi il resto." + _dopo(1.0))
                if posto.altra_finestra(davanti):  # comparsa da sola: il resto finirebbe li' dentro
                    if i + pezzo < len(testo):
                        _INTERROTTO[insieme.chat_adesso() or ""] = (davanti, testo[i + pezzo:])
                    return (f"PAUSA: mentre scrivevi e' comparsa davanti un'altra finestra. Hai scritto solo «{testo[:i + pezzo]}». "
                            "Controlla dove sei (qui sotto) e scrivi il resto." + _dopo(1.0))
        else:  # piu' righe, testi lunghi e il Blocco note di Windows 11: si incolla, che e' anche piu' veloce
            com_erano = _incolla(pg, testo)
            mano.mio()
        if tastiera.vera(pg) and not (visto and visto.get("img")):
            _arrivato(testo)
        if tastiera.vuoto(suo_campo):
            tastiera.rimetti(com_erano)
            raise ErroreSchermo("NON SCRITTO: ho battuto il testo, ma il campo dov'era il cursore e' rimasto vuoto" + (", e l'Invio non l'ho premuto" if invio else "")
                                + ". Guarda che cosa c'e' davanti adesso, poi riscrivilo dicendo il campo con «nome»." + _dopo(1.0))
    if visto and (testo or sostituisci):
        a_vista.scritto(davanti, visto, testo if sostituisci else str(visto.get("v") or "") + testo, testo)
    if invio:
        a_vista.cliccato(davanti, None)
        if com_erano is not None:
            time.sleep(0.15)  # che il testo incollato sia arrivato, prima dell'Invio
        pg.press("enter")
        mano.mio()
    riscontro.posa(0.35)
    esito = (f"Scritto ({len(testo)} caratteri) e premuto Invio." + dove + _dopo(3.0) if invio else
             f"Scritto ({len(testo)} caratteri)." + dove + (" L'Invio non l'ho premuto: l'«=» ha gia' fatto il conto." if gia_uguale else "")
             + elementi.dopo_azione(1.0, scritto=testo))
    tastiera.rimetti(com_erano)
    return esito + (_nel_campo(campo or visto, testo, sostituisci) if (campo or visto) and testo and not invio else "")


def _foglio_nuovo(pg) -> str:
    """«Apri il blocco note e scrivi la spesa»: quello di Windows 11 riapre da solo gli appunti dell'altra volta, col cursore dentro, e la spesa ci finiva attaccata in fondo, o al loro posto
    (25/12/2026). Che l'utente non vuole continuare quelli lo sa il server (elenco_visto.foglio_nuovo); qui si vede se ci sono, e allora si scrive in un foglio nuovo. "" = era gia' bianco."""
    from . import elementi, parole_aperte
    posto.pronto(tastiera=True)
    nota = _prima_l_avviso(posto._davanti()) if tastiera.vera(pg) or mac.altrove() else ""
    era = elementi.testo_col_cursore(2_000_000)   # anche un appunto lunghissimo
    c_era = " ".join(str(era or "").split())
    if not c_era or not parole_aperte.solo_testo(posto._davanti()):
        return nota
    tastiera.insieme(pg, "ctrl", "n")
    mano.mio()
    fine, uscita = time.time() + 2.5, False
    while (adesso := elementi.testo_col_cursore()) is None or adesso.strip():
        if not uscita and tastiera.puo_sfuggire(pg, ("ctrl", "n")) and tastiera.sfuggita(era, adesso, "n") is not None:   # l'appunto dell'utente non deve restare con una «n» in piu'
            uscita, fine = _lettera_al_posto(pg, ("ctrl", "n"), era), time.time() + 2.5
            continue
        if time.time() > fine:
            raise ErroreSchermo(f"NON SCRITTO niente: qui c'e' un appunto dell'utente, «{c_era[:60]}», e il foglio nuovo non si e' aperto. Aprine uno (ctrl+n), poi scrivi." + _dopo(1.0))
        time.sleep(0.04)
    posto.letto(posto._rileggi())
    return nota + f" Nel programma c'era gia' un testo, «{c_era[:60]}»: quello non l'ho toccato, questo sta in un foglio nuovo."


def _prima_l_avviso(davanti: int) -> str:
    """Sta per scrivere senza dire in quale campo, e il cursore e' sul pulsante di un avviso. Se c'e' solo da leggere («Non trovo quel file», OK) lo si chiude e si scrive, dicendolo; se chiede
    qualcosa non si scrive niente. "" = non c'era."""
    from . import elementi, pc_chiudi
    if not (avviso := elementi.avviso_col_cursore()):
        return ""
    dice, tra = " ".join(avviso["testi"])[:300], lambda nomi: ", ".join(f"«{n[:40]}»" for n in dict.fromkeys(nomi)) or "nessuno"
    voci = [{"t": t, "n": n, "p": False, "s": "", "x": avviso["x"], "y": avviso["y"]} for t, quali in (("Text", "testi"), ("Button", "pulsanti"), ("Edit", "campi")) for n in avviso[quali]]
    # In una pagina «OK» puo' voler dire «accetto i cookie»: li' decide l'AI.
    if avviso["dentro"] and pc_guardia.finestra(davanti)[0].lower() not in pc_chiudi._NOMI_BROWSER and not avvisi.parla_di_cookie(dice) and (trovato := avvisi.solo_da_leggere(voci)):
        pc_guardia.premi(davanti, trovato[0], {})
        avviso["premi"]()
        mano.mio()
        fine = time.time() + 2.0
        while (ancora := elementi.avviso_col_cursore()) and time.time() < fine:
            time.sleep(0.1)
        if not ancora and posto._davanti() == davanti:
            posto.letto(posto._rileggi())
            chiuso = f"rima davanti c'era un avviso, «{dice}», con solo «{trovato[0]['n'][:20]}»: l'ho chiuso"
            if elementi.aspetta_cursore(1.0):
                return f" P{chiuso}."
            raise ErroreSchermo(f"NON SCRITTO niente: p{chiuso}, ma adesso il cursore non sta in nessun campo. Riscrivi dicendo il campo con «nome»." + _dopo(1.0))
    if avviso["campi"]:
        raise ErroreSchermo(f"NON SCRITTO niente: il cursore sta sul pulsante «{avviso['su'][:40]}», non in un campo, e il testo finirebbe li' (lo spazio lo preme). Riscrivi dicendo con «nome» in quale "
                            f"campo: {tra(avviso['campi'][:12])}.")
    raise ErroreSchermo(f"NON SCRITTO niente: davanti c'e' un avviso, e il cursore sta sul suo pulsante «{avviso['su'][:40]}»: il testo finirebbe li' (lo spazio lo preme). Dice: «{dice}». Pulsanti: "
                        f"{tra(avviso['pulsanti'][:6])}. Prima rispondi a quello con pc_clicca_elemento, poi scrivi.")


_INTERROTTO: dict[str, tuple] = {}   # per chat: (la finestra dove una scritta si e' fermata a meta', che cosa mancava). Era un si' o no per tutte, e la riga di un'altra chat finiva attaccata (25/12/2026)


def _a_meta(davanti, testo) -> bool:
    """Questo e' il resto di quello che si era fermato a meta'? Una riga nuova no: va a capo come sempre."""
    dove, resto = _INTERROTTO.get(insieme.chat_adesso() or "") or (None, "")
    uno, altro = ("".join(str(t).split()).lower() for t in (testo, resto))
    return dove == davanti and bool(uno and altro) and (uno.startswith(altro[:12]) or altro.startswith(uno[:12]))


def _pieno(campo: dict) -> bool:
    return campo["t"] in ("Edit", "Document") and not campo.get("img") and not campo.get("data") and bool(re.search(r"\w", str(campo.get("v") or "")))


def _tutto_intero(campo: dict, testo: str) -> bool:
    """Il testo nuovo ha gia' dentro quello che nel campo c'e' adesso: ne prende il posto. Nell'elenco di un testo lungo c'e' solo l'inizio: allora si legge tutto, o si aggiunge come sempre."""
    from . import elementi
    c_e = elementi.testo_col_cursore()
    return pc_pagina.tutto_intero(testo, c_e if c_e is not None else campo["v"] if len(str(campo["v"])) < 280 else "")


def _si_aggiunge(pg, campo: dict, testo: str, seguito: bool = False, posta: bool = True, cima: bool = False) -> str:
    """In un campo che ha gia' qualcosa: porta il cursore in fondo (o in cima, se sotto c'e' solo la firma) e ritorna il testo staccato da quello che c'era."""
    from . import elementi
    c_e, (_x0, y0, _x1, y1) = elementi.testo_col_cursore(), campo.get("z") or (0, 0, 0, 0)
    if cima and not seguito and (campo["t"] == "Document" or "\n" in (c_e or "").strip() or y1 - y0 > 45):   # «aggiungi un titolo alla lettera»
        _in_fondo(pg, True)
        return testo.rstrip("\r\n") + "\n"
    if c_e is not None and pc_pagina.sotto_c_e_la_firma(c_e, posta):
        _in_fondo(pg, True)
        return testo if c_e[:1] == "\n" else testo.rstrip() + "\n\n"
    piu_righe = campo["t"] == "Document" or "\n" in (c_e or "").strip() or y1 - y0 > 45
    nuovo = testo if seguito else pc_pagina.staccato(testo, c_e if c_e is not None else (str(campo["v"]).split() or [""])[-1], piu_righe and not parole_pc.MESSAGGIO.search(str(campo.get("n") or "")))
    if nuovo != testo or _in_mezzo_al_testo(campo):
        _in_fondo(pg)
    return nuovo


def _in_mezzo_al_testo(campo: dict) -> bool:
    """Il clic nel centro del campo e' caduto dentro a quello che c'era gia': un'aggiunta finirebbe in mezzo a una frase («Cliente dal prefe2019», 25/12/2026). Con un testo corto in un
    campo largo il cursore va gia' in fondo da solo."""
    v, (x0, y0, x1, y1) = str(campo.get("v") or ""), campo.get("z") or (0, 0, 0, 0)
    return campo["t"] in ("Edit", "Document") and not campo.get("img") and not campo.get("data") and x1 > x0 and bool(re.search(r"\w", v)) and (y1 - y0 > 45 or len(v) * 5 >= (x1 - x0) / 2)


def _in_fondo(pg, incima: bool = False) -> None:
    """Il cursore alla fine del testo, in un campo di una riga o di tante. «incima»: in una mail che ha gia' sotto la firma, o il messaggio a cui si risponde."""
    if mac.SU_MAC:
        pg.hotkey("ctrl", "up" if incima else "down")   # diventa cmd+freccia
    elif tastiera.cursore_da_dentro(pg, incima):
        pass
    elif incima:
        tastiera.insieme(pg, "ctrl", "home")
    else:
        pg.press("end")   # i campi di una riga di certi programmi (Qt) conoscono solo questo
        tastiera.insieme(pg, "ctrl", "end")   # per ultimo: nel Blocco note di Windows 11 «Fine», dalla riga vuota in fondo, torna in quella prima, e «Ada» finiva attaccata a «Tavolo 4» (25/12/2026)
    mano.mio()


def _svuota_a_vista(pg, campo: dict) -> None:
    """Un programma che si disegna da solo «seleziona tutto» spesso non lo conosce, e il testo nuovo finiva in coda a quello di prima: dopo averci provato si cancella anche una
    lettera per volta, dal fondo. Dove funziona, i tasti in piu' trovano il campo gia' vuoto."""
    c_e = str(campo.get("v") or "")
    if not (c_e or campo.get("s") or campo.get("ignoto")):   # e' vuoto, e si vede
        return
    quante = min(len(c_e) + 2 if c_e else 30, 200)
    tastiera.insieme(pg, "ctrl", "a")
    pg.press("backspace")
    pg.press("end")
    if tastiera.vera(pg):
        pg.press("backspace", presses=quante, interval=0.004)
    else:
        for _ in range(quante):
            pg.press("backspace")


def _metti_il_nome(campo, testo: str) -> bool:
    try:
        messo = finestra_file.metti(campo, testo)
    except finestra_file.Errore as exc:
        raise ErroreSchermo(f"Non ho scritto niente: {exc}") from exc
    if not messo and mac.altrove():   # battuto coi tasti, li' un percorso diventerebbe il nome del file, o una ricerca nell'elenco
        raise ErroreSchermo("non sono riuscito a dire a questa finestra quale file, e non ho scritto niente. Rileggila con pc_elementi: puo' esserci sopra un messaggio.")
    return messo


def _percorso_vero(testo: str, a: dict) -> tuple[str, str]:
    """Nel nome del file: «Desktop/fatture.csv» e' il percorso intero, e un nome solo va dove ha detto l'utente. (che cosa scrivere, che cosa dirne)"""
    if not testo:
        return testo, ""
    d = finestra_file.guarda(posto._davanti()) or {"apre": True}
    try:
        a["_nome_scritto"], detto = finestra_file.al_suo_posto(d, testo, str(a.get("cartella") or ""))
    except finestra_file.Errore as exc:
        raise ErroreSchermo(f"Non ho scritto niente: {exc}") from exc
    return a["_nome_scritto"], detto


def _calcolatrice(finestra: int) -> bool:
    from . import dove_app
    try:
        return programmi.e_una_calcolatrice(posto._titolo(finestra).rsplit(" — ", 1)[-1], dove_app._percorso(finestra))
    except Exception:  # noqa: BLE001
        return False


def _dalla_tendina(pg, campo: dict, testo: str) -> str:
    """Un menu a tendina che senza mouse non si lascia regolare, appena aperto col clic: si legge l'elenco e si clicca la voce giusta. "" = non si e' aperto
    niente da leggere, o e' un campo dove si puo' scrivere anche altro."""
    from . import elementi
    chi = lambda e: (e["t"], e["n"], e["x"], e["y"])
    era, fine = {chi(e) for e in (riscontro.com_era() or {}).get("elementi") or []}, time.time() + 1.2
    voci: list = []
    while not voci and time.time() < fine:
        time.sleep(0.12)
        try:
            letto = elementi._interroga()["elementi"]
        except Exception:  # noqa: BLE001 - non si lascia leggere: si scrive, come prima
            return ""
        voci = [e for e in letto if e["t"] in ("ListItem", "MenuItem", "DataItem") and not e.get("b") and (e.get("su") or chi(e) not in era)]
    if not voci or any(e["t"] == "Edit" and abs(e["x"] - campo["x"]) < 60 and abs(e["y"] - campo["y"]) < 12 for e in letto):
        return ""
    try:
        giusta = elementi.la_voce(campo, voci, testo)
    except elementi.Errore:
        pg.press("esc")
        mano.mio()
        raise
    pg.click(giusta["x"], giusta["y"])
    mano.mio()
    return f"Scelto «{giusta['n'][:60]}» in «{campo['n'][:50]}»"


_NON_DICE: set[int] = set()   # finestre che non dicono dov'e' il cursore: aspettarlo ogni volta sarebbe tempo perso


def _cursore_giusto(pg, campo: dict, x: int, y: int) -> None:
    """Prima di battere un tasto: il cursore e' nel campo voluto? Se e' rimasto in un altro si riclicca, poi lo si chiede al programma, e se non
    c'e' verso non si scrive niente."""
    from . import elementi
    davanti, dice = posto._davanti(), posto._davanti() not in _NON_DICE
    sopra = not campo.get("su") and any(e.get("su") for e in (riscontro.com_era() or {}).get("elementi") or [])
    if elementi.aspetta_cursore((0.25 if sopra else 0.7) if dice else 0.1):
        _NON_DICE.discard(davanti)
    elif dice and campo["t"] in ("Edit", "Document") and not campo.get("img") and posto._davanti() == davanti:
        # Non e' da nessuna parte: un menu o una tendina aperti si sono mangiati il clic, e il testo andrebbe perso. Si riclicca un po' piu' in la',
        # se no due clic nello stesso punto sarebbero un doppio clic.
        pg.click(x + 7 if x + 12 < (campo.get("z") or (0, 0, x + 13, 0))[2] else x - 7, y)
        mano.mio()
        if not elementi.aspetta_cursore(0.45):
            _NON_DICE.add(davanti)
    for rimedio in (lambda: pg.click(x, y), lambda: elementi.dai_il_cursore(campo), None):
        altro = elementi.altro_campo(campo, x, y)
        if not altro:
            return
        if rimedio:
            rimedio()
            mano.mio()
            elementi.aspetta_cursore()
    raise ErroreSchermo(f"il clic nel campo «{campo['n'][:60]}» non e' arrivato: il cursore sta ancora in «{altro[:60]}». Non ho scritto niente: chiudi quello "
                        "che c'e' aperto sopra (esc), o prova un'altra strada.")


def _nel_campo(campo: dict, testo: str, al_posto: bool = False) -> str:
    """Il campo adesso contiene quello che si e' scritto? Se si legge altro lo si dice: un formato rifiutato, un numero di troppo."""
    solo = lambda t: re.sub(r"\W", "", str(t or "")).lower()
    voluto = solo(testo)[:40]
    ora = [e for e in (riscontro.ultimo_letto() or {}).get("elementi") or [] if e["t"] == campo["t"] and e["n"] == campo["n"] and e.get("v")]
    if al_posto and voluto and len(ora) == 1 and solo(campo.get("v")) and solo(ora[0]["v"]) == solo(campo["v"]) + solo(testo):
        return f"\n(ATTENZIONE: in «{campo['n'][:40]}» c'e' ancora anche quello di prima: adesso contiene «{ora[0]['v'][:80]}». Va cancellato.)"
    if not al_posto and voluto and len(ora) == 1 and 0 < len(solo(campo.get("v"))) <= 40 and solo(ora[0]["v"]) == solo(campo["v"]) + solo(testo) and not re.match(r"[\s,;.:/-]", testo):
        return f"\n(ATTENZIONE: in «{campo['n'][:40]}» c'era gia' «{str(campo['v'])[:60]}», e adesso c'e' scritto tutto attaccato «{ora[0]['v'][:80]}». Se non e' giusto, riscrivi con «sostituisci» TUTTO quello che il campo deve contenere: quello che c'era e quello nuovo.)"
    if not voluto or not ora or any(voluto in solo(e["v"]) or solo(e["v"]) in solo(testo) for e in ora):
        return ""
    if not al_posto and max(len(e["v"]) for e in ora) >= 290:   # di un testo lungo nell'elenco c'e' solo l'inizio: quello aggiunto sta in fondo
        from . import elementi
        if (tutto := elementi.testo_col_cursore()) is None or voluto in solo(tutto):
            return ""
    vicino = min(ora, key=lambda e: abs(e["x"] - campo["x"]) + abs(e["y"] - campo["y"]))
    return f"\n(ATTENZIONE: il campo «{campo['n'][:40]}» adesso contiene «{vicino['v'][:80]}», non quello che hai scritto.)"


_NOMI_TASTI = {
    "invio": "enter", "esc": "esc", "escape": "esc", "tab": "tab", "spazio": "space", "canc": "delete",
    "elimina": "delete", "backspace": "backspace", "su": "up", "giu": "down", "giù": "down",
    "sinistra": "left", "destra": "right", "maiusc": "shift", "windows": "win", "cmd": "win",
    "pagsu": "pageup", "paggiu": "pagedown", "inizio": "home", "fine": "end",
}


def _di_tutto_il_pc(tasti: list[str]) -> bool:
    """Tasti che non riguardano la finestra davanti: win+d, alt+tab, il volume, la musica."""
    t = set(tasti)
    return (bool(t & {"win", "winleft", "winright", "printscreen", "prtsc", "prtscr"})
            or t >= {"alt", "tab"} or t >= {"alt", "esc"} or t >= {"ctrl", "esc"}
            or (mac.SU_MAC and bool(t & {"cmd", "command"}) and bool(t & {"tab", "space"}))
            or (mac.altrove() and not mac.SU_MAC and (t >= {"alt", "f2"} or t >= {"ctrl", "alt", "t"}))  # Esegui e il terminale su Linux
            or all(x.startswith(("volume", "playpause", "nexttrack", "prevtrack", "stop")) for x in t))


def _lettera_al_posto(pg, tasti, era: str | None) -> bool:
    """La scorciatoia e' diventata una lettera nel testo dell'utente? La si toglie, si guarda che il testo sia tornato com'era, e si ripreme tenendo i tasti piu' a lungo. True = e' successo, e adesso e'
    a posto. Se non c'e' verso lo dice: «ho salvato» non sarebbe vero."""
    from . import elementi
    volte, come = 0, "+".join(tasti)
    while era is not None and not mano.toccato():   # se sta scrivendo l'utente, la lettera puo' essere la sua
        scelto = tastiera.sfuggita(era, elementi.testo_col_cursore(), tasti[-1])
        if scelto is None:
            break
        volte, tolta, zeta = volte + 1, False, []
        for _ in range(4):
            c_e = elementi.testo_col_cursore()
            tastiera.insieme(pg, "ctrl", "z", tenuto=tastiera.A_LUNGO) if scelto else pg.press("backspace")
            mano.mio()
            fine = time.monotonic() + 1.2
            while not (tolta := (ora := elementi.testo_col_cursore()) == era) and time.monotonic() < fine:
                time.sleep(0.05)
            if tolta or not scelto:
                break
            if tastiera.sfuggita(c_e, ora, "z") is not None:   # e' diventato una lettera anche l'«indietro»
                zeta.append(c_e)
            elif not zeta or ora != zeta.pop():   # non si sa che cosa e' successo: un «indietro» in piu' disferebbe il lavoro dell'utente
                break
        if not tolta or volte > 2:
            raise ErroreSchermo(f"NON PREMUTO: invece di fare {come} il programma ha scritto una «{tasti[-1]}» in mezzo al testo" + (", e l'ho tolta: il testo e' com'era. Fai la stessa cosa dal menu del programma." if tolta else
                                ", e non sono riuscito a toglierla. Prima toglila (guarda il testo qui sotto), poi fai la stessa cosa dal menu del programma.") + _dopo(1.0))
        tastiera.insieme(pg, *tasti, tenuto=tastiera.A_LUNGO)
        mano.mio()
        riscontro.posa()
    return volte > 0


def _salvato(finestra: int, era: str) -> str:
    """Dopo ctrl+s: accanto al nome c'e' ancora il segno di «da salvare»? Al programma gli si da' un attimo. "" = e' andata, o quel programma non lo dice, o e' comparsa un'altra finestra."""
    from . import parole_aperte
    if not era or not parole_aperte._DA_SALVARE.search(era):
        return ""
    fine = time.monotonic() + 2.0
    while time.monotonic() < fine:
        if finestra and posto._davanti() != finestra or not parole_aperte._DA_SALVARE.search(finestra_davanti()):
            return ""
        time.sleep(0.1)
    return " (ATTENZIONE: accanto al nome c'e' ancora il segno di «da salvare»: NON risulta salvato.)"


def premi_tasti(a: dict) -> str:
    from . import elementi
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
    posto.pronto(tastiera=True, ovunque=_di_tutto_il_pc(reali))
    _si_lascia_usare(posto._davanti())
    pc_guardia.tasti(posto._davanti(), reali, a)
    dove = ""
    if a.get("cartella") and reali == ["enter"] and (WINDOWS or mac.altrove()):
        a["_nome_scritto"], dove = finestra_file.dove_chiesto(posto._davanti(), str(a["cartella"]))   # l'Invio conferma «Salva con nome»
    davanti, titolo = posto._davanti(), finestra_davanti() if set(reali) in ({"ctrl", "s"}, {"cmd", "s"}, {"command", "s"}) else ""
    era = elementi.testo_col_cursore() if tastiera.puo_sfuggire(pg, reali) else None
    riscontro.prima()
    premuti = tastiera.insieme(pg, *reali)  # sul Mac ritorna i tasti veri (es. ctrl+c -> cmd+c)
    if set(reali) == {"ctrl", "a"}:
        _tutto_scelto()
    if set(reali) & {"tab", "enter", "esc", "up", "down", "pageup", "pagedown", "alt", "f6"}:   # il cursore puo' essere passato altrove
        a_vista.cliccato(posto._davanti(), None)
    mano.mio()
    riscontro.posa()
    _lettera_al_posto(pg, reali, era)
    fatti = mac.descrivi(premuti) if mac.SU_MAC and premuti else "+".join(reali)
    return f"Premuto {fatti}." + _salvato(davanti, titolo) + dove + _dopo(3.0)


def scorri(a: dict) -> str:
    pg = _pg()
    passi = max(1, min(int(a.get("quantita") or 5), 30)) * 120
    if a.get("x") is not None and a.get("y") is not None:
        punto = _punto_jack(a.get("x"), a.get("y"))
        _porta(lambda _dati: punto, 0.3, punto=punto)
    else:
        posto.pronto()
        # La rotella muove cio' che sta sotto il cursore: se li' c'e' un'altra finestra, scorrerebbe quella.
        qui, zona = _cursore(), posto._zona(posto._davanti())
        if qui and zona and not posto.nostro(*qui):
            _porta(lambda _dati: ((zona[0] + zona[2]) // 2, (zona[1] + zona[3]) // 2), 0.3)
    riscontro.prima()
    pg.scroll(passi if str(a.get("direzione") or "").lower().startswith("s") else -passi)
    mano.mio()
    if a.get("senza_elenco"):   # una chat letta all'indietro (chat_indietro.py, sul server): dopo si leggono le scritte, i pulsanti non servono
        riscontro.posa(0.8)
        return "Pagina scorsa."
    riscontro.posa(0.35)
    return "Pagina scorsa." + _dopo(1.0)


def _dopo(pronto: float) -> str:
    """Dopo un'azione, cosa c'e' adesso nella finestra davanti: Jack non deve chiederlo con un passaggio in piu'."""
    from . import elementi
    fuori = _rientra()
    return (f"\n({fuori})" if fuori else "") + elementi.dopo_azione(pronto)


def _aspetta_davanti(prima: str, secondi: float = 6.0) -> None:
    """Dopo aver aperto qualcosa: aspetta che la sua finestra venga davanti (al massimo qualche secondo)."""
    fine = time.time() + secondi
    while time.time() < fine:
        if finestra_davanti() not in ("", prima):
            return
        time.sleep(0.25)


LENTO = 12.0     # secondi: un programma pesante, o aperto per la prima volta, ci mette anche dieci secondi a farsi vedere


def _finestre_di_adesso() -> dict[int, str]:
    from . import dove_app
    return {f["hwnd"]: f["titolo"] for f in dove_app.finestre()}


def _aspetta_la_sua(cosa: str, c_erano: dict[int, str], era: tuple[int, str], domande: frozenset | set = frozenset()) -> None:
    """Aspetta la finestra del programma appena aperto. Windows a volte la lascia dietro alle altre (il primo piano se lo tiene chi ce l'ha): allora la
    porta davanti Jack. Prima si guardava solo il titolo di quella davanti, per sei secondi: una calcolatrice lenta a partire non si vedeva ancora, si
    leggeva un'altra finestra e il gesto dopo veniva rifiutato («si e' aperta da sola»)."""
    from . import dove_app
    inizio, comparsa = time.time(), 0.0
    parola = programmi.piatto(re.split(r"[\\/]", cosa)[-1]).removesuffix(".exe").removesuffix(".lnk")
    while (passati := time.time() - inizio) < LENTO:
        ora = (posto._davanti(), finestra_davanti())
        if dove_app.con_quale() - domande:   # non ha un titolo, e puo' stare dietro alle altre: si aspettava per tredici secondi (25/12/2026)
            return
        if ora[1] and ora[0] != era[0] and not posto._di_start(ora[0]) and not posto._di_jack(ora[0]):
            return
        if nuove := [h for h, t in _finestre_di_adesso().items() if h not in c_erano and t and not posto._di_start(h) and not posto._di_jack(h)]:
            comparsa = comparsa or time.time()
            if time.time() - comparsa > 0.7:  # c'e' da un po' e davanti non ci viene da sola
                _metti_davanti(nuove[0])
                return
        if passati > 1.0 and ora[1] and parola and (parola in programmi.piatto(ora[1]) or parola == dove_app._exe(ora[0]).removesuffix(".exe")
                                                    or programmi.genere(cosa) and programmi.genere(cosa) == programmi.genere(ora[1])):
            return  # era gia' aperto e davanti: non cambia niente, o cambia solo il titolo
        if passati > 3.0 and ora[1] and ora != era:
            return
        time.sleep(0.15)


def _aspetta_il_sito(cosa: str, browser: str, prima: str) -> str:
    """Aspetta il browser col sito appena aperto. Se non si vede lo dice: «aperto» vale solo per quello che si e' visto."""
    from . import dove_app
    quale = quale_browser(browser) or dove_app.browser_predefinito()
    if quale in ("", "altro"):  # un browser che Jack non conosce per nome
        _aspetta_davanti(prima)
        return ""
    if dove_app.aspetta_browser(quale, prima):
        return ""
    return (f"NON APERTO (per ora): ho chiesto a {quale.title()} di aprire {cosa}, ma la sua finestra non si vede. Puo' essere lento a partire "
            "(aspetta con pc_aspetta e guarda di nuovo) o non partire proprio (prova un altro browser): non dire che e' aperto.")


def apri(a: dict) -> str:
    """Un'app, un sito, un file o un programma. Per i servizi noti (WhatsApp, Gmail...) ci va come una persona
    (vedi dove_app): quello gia' aperto, l'app installata se ha l'accesso, se no il sito nel profilo giusto."""
    from . import dove_app
    cosa = " ".join(str(a.get("cosa") or "").split())
    if not cosa:
        raise ErroreSchermo("Dimmi cosa aprire: un indirizzo, un file o il nome di un programma.")
    if not WINDOWS and not mac.altrove():
        raise ErroreSchermo("Qui non c'e' uno schermo dove aprire programmi.")
    profilo = " ".join(str(a.get("profilo") or "").split())
    browser = " ".join(str(a.get("browser") or "").split()).lower()
    if profilo == "?":  # l'elenco dei profili, qualunque cosa si volesse aprire
        return _apri_col_profilo("edge" if "edge" in browser else cosa, "?")
    if posto.mio() is not None:  # a meta' di un lavoro: se intanto l'utente sta usando il PC, si aspetta che si fermi
        mano.aspetta()
    if not (profilo or browser or SITO.search(cosa)) and (sua := _cosa_sua(cosa)):  # «Download», «la cartella Fatture», «gatto.jpg nei Download», «il cestino»
        return _apri_la_sua(sua, a)
    via = dove_app.vai(cosa, browser, profilo)
    if via is not None:
        return via
    if profilo and (SITO.search(cosa) or cosa.lower().removesuffix(".exe") in ("chrome", "google chrome", "edge",
                                                                                 "msedge", "microsoft edge")):
        return _apri_col_profilo(cosa, profilo) + _dopo(6.0)
    prima = finestra_davanti()
    mano.mio()
    percorso = os.path.expandvars(os.path.expanduser(cosa))
    if not SITO.search(cosa):
        _si_apre_senza_chiedere(cosa, percorso, bool(a.get("comando_ok")))
    if mac.altrove():
        fatto = _apri_mac(cosa, browser, bool(a.get("comando_ok")))
        if SITO.search(cosa):
            fatto = _aspetta_il_sito(cosa, browser, prima) or fatto
        else:
            _aspetta_davanti(prima)
        return fatto + _dopo(6.0)
    da_start, un_nome = "", not SITO.search(cosa) and "\\" not in cosa and "/" not in cosa
    genere = programmi.genere(cosa) if un_nome else ""   # «Calcolatrice» si apre anche se questo Windows la chiama «Rechner»
    c_erano, era, domande = {} if SITO.search(cosa) else _finestre_di_adesso(), (posto._davanti(), prima), dove_app.con_quale()
    try:
        if SITO.search(cosa):
            url = cosa if cosa.lower().startswith("http") else "https://" + cosa
            exe = _eseguibile_browser(quale_browser(browser)) if quale_browser(browser) else ""
            subprocess.Popen([exe, url], close_fds=True) if exe else dove_app.lancia(url)  # noqa: S603
        elif genere and not programmi.comando(genere):
            raise FileNotFoundError(2, "non trovato")   # un'app dello Store: solo dall'elenco delle installate
        else:
            dove_app.lancia(programmi.comando(genere) or os.path.expandvars(cosa))   # es. notepad, calc, excel, un percorso
    except OSError as exc:
        # Le app dello Store (WhatsApp, Spotify...) e i nomi del menu Start («Blocco note») per nome non si
        # trovano: si cercano tra le app del menu Start, come farebbe l'utente.
        app = dove_app.trova_app(cosa) if un_nome else None
        if isinstance(app, list):
            raise ErroreSchermo(f"Ci sono più app con «{cosa}»: " + ", ".join(x["nome"] for x in app)
                                + ". Usa il nome esatto, o chiedi all'utente quale.") from exc
        if not app and un_nome and (aperta := dove_app.gia_aperta(cosa)):  # il gestionale dell'ufficio non sta nel menu Start, ma e' gia' aperto
            if (sua := posto.bloccata_da(aperta["hwnd"])) and _metti_davanti(sua):
                return _aspetta_quella(aperta["titolo"]) + _dopo(3.0)
            if _metti_davanti(aperta["hwnd"]):
                return f"«{aperta['titolo'][:90]}» era gia' aperta: l'ho messa davanti." + _dopo(3.0)
        if not app and un_nome:
            if voce := _voce_davanti(cosa):   # «apri Corsi»: e' una scheda (o un pulsante) del programma che ha davanti (24/12/2026)
                return clicca_elemento({"nome": voce})
            sua, simili = file_pc.forse(cosa)  # «apri contratto affitto»: non e' un programma, e' un suo documento
            if sua:
                return _apri_la_sua(sua, a)
            if stampa.e_una_stampante(cosa):
                raise ErroreSchermo(f"«{cosa}» e' una stampante, non un programma: per stampare, o per fare un PDF, usa pc_file_cambia con azione «stampa» (file, stampante, e per un PDF «in» e «nomi»).")
            raise ErroreSchermo(f"Non riesco ad aprire «{cosa}»: su questo PC non c'e' un programma, un file o una finestra aperta che si chiama cosi'. Se l'utente vuole proprio quello "
                                "fermati qui: digli che non c'e' e proponi di farlo con un programma che ha, senza usarne un altro di testa tua.\n"
                                + (f"Tra i file dell'utente ci sono questi (se e' uno di questi, aprilo col suo percorso):\n{simili}\n" if simili else "")
                                + _cosa_c_e(dove_app)) from exc
        if not app:
            raise ErroreSchermo(f"Non riesco ad aprire «{cosa}»: {exc.strerror or 'non trovato'}.") from exc
        _non_un_terminale(app["nome"], bool(a.get("comando_ok")), app["id"])
        dove_app.apri_app(app)
        da_start = app["nome"]
    if SITO.search(cosa):
        return (_aspetta_il_sito(cosa, browser, prima) or f"Aperto {cosa}.") + _dopo(6.0)
    _aspetta_la_sua(da_start or cosa, c_erano, era, domande)
    if dove_app.chiudi_con_quale(domande):
        return _senza_programma(Path(percorso))
    return (f"Aperto «{da_start}» (dal menu Start)." if da_start else f"Aperto {cosa}.") + _dopo(6.0)


def _voce_davanti(cosa: str) -> str:
    """Nella finestra che ha appena letto, ed e' ancora davanti, c'e' una cosa sola che si chiama proprio cosi' e si apre con un clic? "" = no."""
    from . import tabelle
    letto, voluto = riscontro.ultimo_letto() or {}, tabelle.piatto(cosa)
    if not voluto or not letto.get("hwnd") or letto["hwnd"] != posto._davanti():
        return ""
    sue = [e for e in letto.get("elementi") or [] if e["t"] in ("TabItem", "Button", "SplitButton", "MenuItem", "Hyperlink", "TreeItem", "ListItem") and tabelle.piatto(e["n"]) == voluto]
    return sue[0]["n"] if len(sue) == 1 else ""


def _cosa_sua(cosa: str) -> str:
    """Il percorso vero, se quello da aprire e' una cartella o un file dell'utente detto con parole sue. "" = e' altro."""
    try:
        return file_pc.da_aprire(cosa)
    except file_pc.Errore as exc:
        raise ErroreSchermo(f"Non aperto: {exc}") from exc


def _si_apre_senza_chiedere(cosa: str, percorso: str, comando_ok: bool) -> None:
    """Il server lascia aprire senza domande un documento o una cartella dell'utente: qui si sa che cos'e' davvero. Un programma detto col percorso chiede il permesso."""
    if comando_ok:
        return
    if gesti_delicati.rete_sconosciuta(percorso):
        raise pc_guardia.Permesso(percorso, "rete")
    if not re.search(r"[\\/]", percorso) or gesti_delicati.indirizzo_tranquillo(cosa) or not os.path.lexists(percorso):
        return
    da_avviare = percorso.lower().rstrip("\\/").endswith((*gesti_delicati.PROGRAMMI, *gesti_delicati.CON_MACRO))
    if da_avviare or not (os.path.isdir(percorso) or gesti_delicati.documento(percorso)):
        raise pc_guardia.Permesso(percorso, "programma")


SENZA_PROGRAMMA = "NON APERTO: su questo computer non c'e' un programma che apre i file"
# Lo stesso, detto dal Mac e da Linux: «No application knows how to open», «Failed to find default application for content type»
_NESSUNO_LO_APRE = re.compile(r"(?i)no application knows|LSApplicationNotFound|-10814|no default application|find default application|nessuna applicazione")


def _senza_programma(p: Path) -> str:
    return (f"{SENZA_PROGRAMMA} {p.suffix or 'come questo'}{' (Windows chiedeva con quale app, e ho chiuso la domanda)' if not mac.altrove() else ''}: «{file_pc.bella(p)}». Che cosa c'e' scritto si legge con "
            "pc_file_leggi, e si cambia con pc_file_cambia: non serve aprirlo.")


def _apri_la_sua(percorso: str, a: dict) -> str:
    """Una cartella o un file dell'utente, il cestino, «Questo PC»: si apre e si aspetta la sua finestra."""
    from . import dove_app
    _si_apre_senza_chiedere(percorso, percorso, bool(a.get("comando_ok")))
    prima, c_erano, davanti, domande = finestra_davanti(), _finestre_di_adesso(), posto._davanti(), dove_app.con_quale()
    mano.mio()
    try:
        if mac.altrove():
            mac.apri(percorso)
            _aspetta_davanti(prima)
        else:
            dove_app.lancia(percorso)
            _aspetta_la_sua(percorso, c_erano, (davanti, prima), domande)
    except mac.ErroreMac as exc:
        if os.path.isfile(percorso) and _NESSUNO_LO_APRE.search(str(exc)):
            return _senza_programma(Path(percorso))
        raise
    except OSError as exc:
        if getattr(exc, "winerror", 0) == 1155 and os.path.isfile(percorso):   # ERROR_NO_ASSOCIATION: certi Windows (e tutti i Server) non fanno nemmeno la domanda
            return _senza_programma(Path(percorso))
        raise ErroreSchermo(f"Non riesco ad aprire «{percorso}»: {exc.strerror or 'non si apre'}.") from exc
    if dove_app.chiudi_con_quale(domande):
        return _senza_programma(Path(percorso))
    e_un_posto = percorso.startswith(("shell:", "trash:"))
    adesso = _dopo(6.0)
    if os.name == "nt" and os.path.isfile(percorso) and dove_app.CHIEDE_CON_QUALE.search(adesso[:500]):   # la domanda c'e', e il suo programma non e' quello che conosciamo
        _pg().press("esc")
        mano.mio()
        return _senza_programma(Path(percorso))
    return f"Aperto {'quello che hai chiesto' if e_un_posto else file_pc.bella(Path(percorso)) + f' ({percorso})'}." + adesso


def _cosa_c_e(dove_app) -> str:
    """Quando un nome non si trova: le finestre aperte e i programmi che ci sono, cosi' Jack sceglie quello giusto invece di arrendersi o tirare a indovinare."""
    aperte = "; ".join(f"«{t[:60]}»" for t in dict.fromkeys(f["titolo"] for f in dove_app.finestre()))[:900]
    installati = dove_app.installati()
    return ((f"Finestre aperte (per metterne una davanti: pc_finestre con porta_davanti): {aperte}.\n" if aperte else "")
            + (f"Programmi installati: {installati}.\n" if installati else "")
            + "Se quello giusto c'e' con un altro nome, o in un'altra lingua, apri quello con pc_apri; se non c'e' dillo all'utente, senza installare niente da solo.")


def _non_un_terminale(nome: str, comando_ok: bool, identita: str = "") -> None:
    """Il server l'ha chiesto col nome che gli ha dato Jack; qui si sa quale app e' davvero («prompt» = «Prompt dei comandi»). «identita»: quella che le da'
    Windows, uguale in tutte le lingue."""
    if not comando_ok and (gesti_delicati.apre_terminale(nome) or gesti_delicati.apre_terminale(identita) or programmi.terminale(identita)):
        raise pc_guardia.Permesso(nome, "apri")


def _apri_mac(cosa: str, browser: str, comando_ok: bool = False) -> str:
    """Sul Mac e su Linux: un sito col browser, un file o una cartella, un'app per nome, anche col nome italiano
    («Calcolatrice», «Note») o simile a una di quelle installate."""
    from . import dove_app
    qui = "questo Mac" if mac.SU_MAC else "questo computer"
    if SITO.search(cosa):
        url = cosa if cosa.lower().startswith("http") else "https://" + cosa
        mac.apri(url, _eseguibile_browser(quale_browser(browser)) if quale_browser(browser) else "")
        return f"Aperto {cosa}."
    percorso = os.path.expanduser(os.path.expandvars(cosa))
    if "/" in cosa or cosa.startswith("~"):  # un percorso (un nome da solo e' un'app)
        if not os.path.exists(percorso) and not gesti_delicati.indirizzo_tranquillo(cosa):
            raise ErroreSchermo(f"Non trovo «{cosa}» su {qui}.")
        mac.apri(percorso)
        return f"Aperto {cosa}."
    from . import pagine_impostazioni
    if pagina := pagine_impostazioni.del_mac_e_linux(cosa):   # «Impostazioni mouse»: la pagina giusta, non la prima
        return f"Aperta la pagina «{pagina}»."
    nome = cosa.removesuffix(".exe")
    _non_un_terminale(nome, comando_ok)
    if not comando_ok and mac.da_chiedere(nome):
        raise pc_guardia.Permesso(nome, mac.da_chiedere(nome))
    usata = mac.apri_app(nome)
    if usata:
        return f"Aperta l'app «{usata}»."
    app = dove_app.trova_app(cosa.removesuffix(".exe"))
    if isinstance(app, list):
        raise ErroreSchermo(f"Ci sono più app con «{cosa}»: " + ", ".join(x["nome"] for x in app)
                            + ". Usa il nome esatto, o chiedi all'utente quale.")
    if not app:
        sua, simili = file_pc.forse(cosa)
        if sua:
            mac.apri(sua)
            return f"Aperto {file_pc.bella(Path(sua))} ({sua})."
        raise ErroreSchermo(f"Non trovo l'app «{cosa}» su {qui} (ne' tra {'le Applicazioni' if mac.SU_MAC else 'i programmi del menu'})."
                            + (f"\nTra i file dell'utente ci sono questi (se e' uno di questi, aprilo col suo percorso):\n{simili}" if simili else ""))
    _non_un_terminale(app["nome"], comando_ok)
    dove_app.apri_app(app)
    return f"Aperta l'app «{app['nome']}» ({'dalle Applicazioni' if mac.SU_MAC else 'dal menu dei programmi'})."


def delicato(a: dict) -> bool:
    """Aprire un programma da un percorso (.exe, script...) chiede sempre il permesso."""
    cosa = str(a.get("cosa") or "").lower().strip().strip('"')
    if SITO.search(cosa):
        return False
    return cosa.endswith(PROGRAMMI) or "\\" in cosa or "/" in cosa


def disegna(a: dict) -> str:
    """Ricopia una foto nella tela di Paint col mouse (app/disegno.py), o in un altro programma (app/disegno_ovunque.py)."""
    from . import disegno, disegno_ovunque
    try:
        return (disegno_ovunque if disegno_ovunque.tocca_a_me(a) else disegno).disegna(a, avanza=cornice.pensiero)
    except disegno.ErroreDisegno as exc:
        raise ErroreSchermo(str(exc)) from exc
    except disegno._Fermato as exc:
        raise _Fermato() from exc


def salva_disegni(a: dict) -> dict:
    """I disegni finiti in Paint diventano file PNG nella cartella Immagini (app/disegno.py)."""
    from . import disegno
    try:
        return disegno.salva(a)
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
    if not WINDOWS and not mac.altrove():
        raise ErroreSchermo("Qui non c'e' uno schermo con dei programmi da chiudere.")
    from . import pc_chiudi
    return pc_chiudi.chiudi(a)


_AZIONI_JACK = {
    "clicca": clicca, "clicca_elemento": clicca_elemento, "elementi": leggi_elementi, "scrivi_testo": scrivi_testo,
    "premi_tasti": premi_tasti, "scorri": scorri, "apri": apri, "finestre": finestre,
    "disegna": disegna, "salva_disegni": salva_disegni, "trascina": trascina, "chiudi": chiudi, "testo": leggi_testo,
}


# Il turno del mouse: il PC ha un mouse e una tastiera soli. Le richieste arrivano in parallelo (agente_pc le esegue
# ognuna nel suo filo): senza turno due lavori insieme (due chat, o un disegno e un clic) muovevano il mouse nello
# stesso momento e si rovinavano a vicenda. Chi arriva dopo aspetta il suo turno (turno_schermo.py).
_TURNO = turno_schermo.FILO
ATTESA_TURNO = 90


class Occupato(Exception):
    def __init__(self, chi: dict):
        di = ": ".join(x for x in (chi.get("nome"), chi.get("cosa")) if x) or "in corso"
        super().__init__(f"Mouse e tastiera sono ancora occupati da un altro lavoro di Jack ({di}): aspetta che finisca e riprova, "
                         "oppure dillo all'utente. Intanto puoi lavorare coi file, coi comandi e nel browser di Jack "
                         "(pc_browser_apri).")
        self.chi = chi


def _prendi_turno(frase: str, attesa=None) -> dict:
    try:
        attesa = ATTESA_TURNO if attesa is None else min(ATTESA_TURNO, max(0.0, float(attesa)))
        return turno_schermo.prendi(frase, attesa, cornice.fermato)
    except turno_schermo.Occupato as exc:
        raise Occupato(exc.chi) from exc
    except turno_schermo.Fermato as exc:
        raise _Fermato() from exc


def _col_turno(nome: str, frase: str, a: dict, fai):
    """Un gesto col turno in mano, per la chat di adesso: nessun altro tocca lo schermo finche' non e' finito."""
    stato = _prendi_turno(frase, a.get("attesa_turno"))
    try:
        mano.riprendi(stato)
        posto.comincia(stato, nome)
        return fai()
    finally:
        # Chi ha solo letto non conta come un gesto: le altre chat non devono ricontrollare la loro finestra per questo.
        solo_letto = nome in ("elementi", "guarda", "testo") or nome == "finestre" and not a.get("porta_davanti")
        posto.finisci(turno_schermo.lascia(*mano.ultimo_tocco(), agito=not solo_letto or posto.ha_mosso()))


def _c_e_scritto(voluta: str, con_foto: bool) -> str | None:
    """Quella scritta c'e' nella finestra di questa chat, o in quella che le si e' aperta davanti? "" = no; None = non si sa, il programma non risponde; se no, dove si e' letta."""
    from . import elementi
    p = posto.mio()
    sua = int(getattr(p, "finestra", 0) or 0)
    altrui, sordo = bool(sua and insieme.chat_adesso() and turno_schermo.un_altro() and posto._davanti() != sua), False  # davanti adesso c'e' il lavoro di un'altra chat
    for finestra in dict.fromkeys((sua, sua if altrui else 0)):  # 0 = quella davanti
        try:
            if riscontro._c_e(voluta, None, elementi._interroga(**({"finestra": finestra} if finestra else {}))):
                return "elenco"
        except elementi.Impegnato:
            sordo = True
        except Exception:  # noqa: BLE001 - si e' chiusa, o non si lascia leggere
            continue
    return "foto" if con_foto and not altrui and riscontro._scritte(voluta) else None if sordo else ""


def _attendi(a: dict) -> dict:
    """Aspetta che una scritta compaia, o se ne vada («Installazione in corso»), senza tenere mouse e tastiera: intanto l'utente e le
    altre chat lavorano. Senza scritta aspetta solo che la finestra si fermi."""
    voluta, via = " ".join(str(a.get("testo") or "").split())[:80], bool(a.get("sparisce"))
    secondi = max(1.0, min(600.0, float(a.get("secondi") or 60)))
    segno, inizio = cornice.passo(cornice.dice("Aspetto «{}»", voluta) if voluta else cornice.dice("Aspetto un attimo")), time.time()
    foto_dopo, come, nota, prestato = 0.0, "", "", False
    if not voluta:
        time.sleep(min(secondi, 10.0) if a.get("secondi") else 0.5)
    while voluta:
        if cornice.fermato():
            raise _Fermato()
        passati = time.time() - inizio
        dove = _c_e_scritto(voluta, prestato and passati >= foto_dopo)
        if prestato and passati >= foto_dopo:  # leggere le scritte dall'immagine costa: non a ogni giro
            foto_dopo = passati + 5
        come = dove or come
        if dove is not None and bool(dove) != via and (not via or come != "foto" or passati >= foto_dopo - 5):   # se non risponde non vuol dire che la scritta e' sparita
            break
        if passati > secondi:
            nota = f"(NON ANCORA: dopo {round(secondi)} secondi «{voluta}» " + ("c'e' ancora" if via else "non e' comparso") + \
                ". Guarda com'e' adesso: aspetta ancora, o cambia strada.)"
            break
        if not prestato:  # fra i pulsanti non c'e' ancora: mentre si aspetta (e si legge l'immagine) lo schermo lo usano le altre chat
            turno_schermo.presta()
            prestato = True
            continue
        time.sleep(0.4 if passati < 10 else 1.5)
    cornice.esito(segno, 2 if nota else 1)
    if voluta and not nota:
        nota = f"(CONTROLLO: «{voluta}» " + ("non c'e' piu'" if via else "si vede") + f", dopo {time.time() - inizio:.0f} secondi.)"
    try:
        letto = str(_jack("elementi", {"attesa_turno": min(8.0, float(a.get("attesa_turno") or 8))}).get("testo") or "")
    except (ErroreSchermo, Occupato, mano.Occupato):  # aspettare e' riuscito lo stesso
        letto = "Per vedere com'e' adesso usa pc_elementi."
    return {"testo": f"{nota}\n{letto}".strip()}


def _foto(a: dict) -> dict:
    if not posto.da_rimettere():
        return guarda(a.get("schermo"), a.get("zona"), a.get("salva"))

    def fai() -> dict:  # davanti c'e' rimasta la finestra di un'altra chat che ha finito: prima si rimette quella di questa
        posto.rimetti()
        return guarda(a.get("schermo"), a.get("zona"), a.get("salva"))
    try:
        return _col_turno("guarda", "Guardo lo schermo", {"attesa_turno": 3}, fai)
    except Occupato:
        return guarda(a.get("schermo"), a.get("zona"), a.get("salva"))


def _jack(nome: str, a: dict) -> dict:
    if cornice.fermato():
        raise _Fermato()
    pensiero = " ".join(str(a.get("pensiero") or "").split())
    if pensiero:
        cornice.pensiero(pensiero[:160])
    cornice.azione(nome)
    if nome == "guarda":
        segno = cornice.passo(cornice.dice("Guardo lo schermo"))
        try:
            dati = _foto(a)
        except Exception:
            cornice.esito(segno, 2)
            raise
        cornice.esito(segno, 1)
        return {**dati}
    frase = cornice.frase(nome, a)
    return _col_turno(nome, frase, a, lambda: _jack_col_turno(nome, a, frase))


def _jack_col_turno(nome: str, a: dict, frase: str) -> dict:
    if cornice.fermato():
        raise _Fermato()
    segno = cornice.passo(frase)
    # Mentre Jack muove mouse e tastiera la cornice lo sa: se no prendeva i suoi movimenti per quelli dell'utente
    # («Il cursore è tuo») e nascondeva le sue frecce (prova del disegno, 21/12). Se l'utente prende davvero il
    # mouse lo dice mano.aspetta, con la pausa.
    cornice.muove(True)
    dei_file = finestra_file.prima(posto._davanti(), anche_apri=True) if (WINDOWS or mac.altrove()) and nome in _CHIUDONO else None
    salva = dei_file if dei_file and not dei_file["apre"] else None
    try:
        testo = _AZIONI_JACK[nome](a)
    except Exception:
        cornice.esito(segno, 2)
        raise
    finally:
        cornice.muove(False)
    if isinstance(testo, dict):  # «chiudi»: l'esito vero (chiuso, ancora aperto, non era aperto), non solo la frase
        cornice.esito(segno, 1 if nome != "chiudi" or testo.get("esito") in ("chiuso", "non_aperto") else 2)
        cornice.azione(nome)
        return testo
    giudizio: dict = {}
    davanti = riscontro.ultimo_letto() if nome in (*riscontro.GESTI, "apri", "finestre", "elementi") else None
    if nome in riscontro.GESTI:  # ha funzionato? lo guarda il codice, per qualunque programma
        era = riscontro.com_era()
        testo, giudizio = riscontro.aggiungi(nome, a, testo)
        if nome in ("clicca_elemento", "scrivi_testo") and not testo.startswith("PAUSA"):
            cornice.muove(True)
            try:
                altro = _rimedia(nome, a, giudizio, era)
            except (ErroreSchermo, pc_guardia.Vietato, pc_guardia.Permesso):
                altro = ""
            finally:
                cornice.muove(False)
            if altro:
                testo, giudizio = riscontro.aggiungi(nome, a, altro)
    if dei_file and not testo.startswith("PAUSA") and not mano.toccato():
        scritto, confermato = _nome_e_conferma(nome, a, dei_file)
        # Non dopo un Invio da solo: poteva servire a chiudere un elenco («Tipo di file»), e la finestra e' ancora li' perche' non ha finito.
        if confermato and (nome == "clicca_elemento" and not a.get("_da_dentro") or nome == "scrivi_testo" and a.get("_nome_scritto")) and \
                (come := finestra_file.ripremi(dei_file, (davanti or {}).get("hwnd") if mac.altrove() else posto._davanti(), scritto)):
            if come is True:
                mano.mio()
            riscontro.posa(0.4)
            testo = _SENZA_NOTA.sub("", testo.partition("\n\nAdesso")[0]) + (f" (Il gesto si era perso: ho premuto «{dei_file['ok'] or 'OK'}» da dentro.)" if come is True else "") + _dopo(4.0)
            davanti, giudizio = riscontro.ultimo_letto(), {"effetto": "cambiato", "atteso": None, "a_vuoto": False}
    if salva and not testo.startswith("PAUSA"):   # «Salva con nome» si e' chiusa: il file c'e' davvero?
        scritto, confermato = _nome_e_conferma(nome, a, salva)
        if confermato and a.get("sostituiscilo") and finestra_file.rispondi_si(salva, posto._davanti(), str(a["sostituiscilo"]), scritto):
            mano.mio()
            riscontro.posa(0.4)
            testo = testo.partition("\n\nAdesso")[0].partition(" (CONTROLLO:")[0] + " (C'era gia' un file con quel nome: come ha chiesto l'utente, l'ho sostituito.)" + _dopo(4.0)
            davanti = riscontro.ultimo_letto()
        testo += finestra_file.dopo(salva, scritto, confermato)
    senza = _via_gli_avvisi(nome, a, testo)
    if nome in riscontro.GESTI:
        senza = _letto_e_chiuso(nome, a, senza, era)
    if senza is not testo:
        testo, davanti = senza, riscontro.ultimo_letto() or davanti
    cornice.esito(segno, 2 if giudizio.get("a_vuoto") else 1)
    cornice.azione(nome)
    if nome == "disegna":  # la foto del disegno finito, da mostrare in chat, e com'e' andato (per salvarlo e raccontarlo)
        from . import disegno
        if disegno.ULTIMA.get("foto"):
            return {"testo": testo, "foto": disegno.ULTIMA["foto"],
                    "disegno": {k: disegno.ULTIMA.get(k) for k in ("id", "qualita", "secondi", "colori", "dove") if k in disegno.ULTIMA}}
    return {"testo": testo + ricordo.racconta(davanti) + sistema.racconta(insieme.chat_adesso() or ""), **({"riscontro": giudizio} if giudizio else {})}


# ------------------------------------------------------------------ smistamento

def _senza_guida(finito: bool = False) -> None:
    """Il «clicca qui» disegnato nelle pagine (pc_guida.py) se ne va insieme al lavoro, anche fra un passo e l'altro; e le pagine del pannello tornano dell'utente. «finito»: la risposta e' arrivata in fondo."""
    if browser := sys.modules.get(f"{__package__}.pc_browser"):
        browser.via_la_guida()
        try:
            if finito:
                browser.via_le_vuote()
        finally:
            browser.riposa()


def _browser_da_capo() -> None:
    if browser := sys.modules.get(f"{__package__}.pc_browser"):
        browser.da_capo()


def esegui(azione: str, a: dict) -> dict:
    """Azioni «schermo_*» (vedi pc_strumenti.esegui): ritorna {"ok": ...}."""
    nome = azione.removeprefix("schermo_")
    turno_schermo.comincia_entro(a.get("entro"))
    pixel_veri()
    try:
        if nome == "stato":
            return {"ok": True, "disponibile": disponibile() and (WINDOWS or mac.altrove()), "fermato": cornice.fermato()}
        if nome == "diretta":
            esito = diretta(str(a.get("h") or ""), int(a.get("largo") or 1100), int(a.get("qualita") or 55))
            return {"ok": not esito.get("fermato"), **esito}
        if nome == "vivo":  # la stessa cosa nella chat, mentre Jack lavora: solo i pezzi cambiati
            from . import pc_vivo
            return pc_vivo.guarda(a)
        if nome == "remoto":  # mouse e tastiera dal telefono: funzione tolta, il PC non li muove piu' per quell'azione
            return {"ok": False, "errore": "Questa funzione non c'è più: da lontano lo schermo si può solo guardare."}
        if nome == "fine":
            from . import pc_vivo
            pc_vivo.dimentica()
            ricordo.finito()
            turno_schermo.finito()
            cornice.fine()
            _senza_guida(finito=True)
            return {"ok": True}
        if nome == "ferma":
            cornice.ferma()  # prima di tutto: da qui in poi non tocca piu' niente
            _senza_guida()
            ricordo.butta()
            turno_schermo.finito()
            return {"ok": True}
        if nome == "veloce":  # «fai veloce» dalla chat: il lavoro in corso finisce prima (nel disegno, pennello grosso)
            if not (insieme.chat_adesso() and turno_schermo.un_altro()):  # non quello di un'altra chat
                cornice.veloce()
            return {"ok": True}
        if nome == "qualita":  # la qualita' del disegno scelta dalla chat mentre Jack sta gia' disegnando
            from . import disegno
            if a.get("livello") in disegno.QUALITA and not (insieme.chat_adesso() and turno_schermo.un_altro()):
                cornice.qualita(a["livello"])
            return {"ok": True}
        if nome in ("chiede", "chiede_via"):  # un permesso o una scelta sopra lo schermo, coi pulsanti nella cornice
            from . import cornice_domanda
            if nome == "chiede_via":
                cornice_domanda.via(str(a.get("id") or ""))
                return {"ok": True}
            return {"ok": True, "scelta": cornice_domanda.chiede(a)}
        if nome == "finestra":  # solo il titolo: niente cornice, niente mouse
            return {"ok": True, **posto.dove(a)}
        if nome == "nuova":
            ricordo.finito()
            turno_schermo.ricomincia()
            cornice.nuova_richiesta()
            cornice.parole(a.get("parole"))
            mano.nuova_richiesta()
            menu.da_capo(insieme.chat_adesso() or "")
            icone.da_capo(insieme.chat_adesso() or "")
            _browser_da_capo()
            from . import dove_app
            dove_app.prepara()
            sistema.prepara(insieme.chat_adesso() or "")
            return {"ok": True, "finestre": finestre_aperte()[:16], **({"suoi": dove_app.suoi(a["nomi"])} if isinstance(a.get("nomi"), list) else {})}
        if nome.startswith("guardami_"):  # «Guardami e rifallo»: foto a ogni clic e Invio (pc_guardami.py)
            from . import pc_guardami
            return pc_guardami.esegui(nome)
        if nome in ("finestra_leggi", "finestra_usa"):  # senza mouse ne' tastiera: niente turno, niente cornice
            if cornice.fermato():
                raise _Fermato()
            from . import elementi, senza_mouse
            try:
                return {"ok": True, "testo": senza_mouse.leggi(a) if nome == "finestra_leggi" else senza_mouse.usa(a)}
            except (senza_mouse.Errore, elementi.Errore) as exc:
                raise ErroreSchermo(str(exc)) from exc
        from . import elementi
        elementi.in_fila(a.get("serie"))
        elementi.cercati(a.get("cercati"))
        if nome == "aspetta":
            return {"ok": True, **_attendi(a)}
        if nome == "guarda" or nome in _AZIONI_JACK:
            return {"ok": True, **_jack(nome, a)}
        return {"ok": False, "errore": "Azione dello schermo sconosciuta: aggiorna Jack su questo PC."}
    except _Fermato:
        return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» sul PC. Non toccare più "
                "niente: digli dove sei arrivato e chiedi come vuole proseguire."}
    except mano.Fermato:
        return {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto «Ferma» mentre aspettavi."}
    except Occupato as exc:
        return {"ok": False, "occupato": exc.chi, "errore": str(exc)}
    except mano.Occupato:
        return {"ok": False, "errore": "L'utente sta usando il PC e non l'ha lasciato: chiedigli se puoi continuare."}
    except mano.Cambiato as exc:
        return {"ok": False, "cambiato": True, "errore": str(exc) or "L'utente ha usato il PC e lo schermo è cambiato: "
                "guarda di nuovo lo schermo prima di continuare."}
    except pc_guardia.Permesso as exc:
        return exc.per_il_server()
    except (ErroreSchermo, mac.ErroreMac, pc_guardia.Vietato) as exc:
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
