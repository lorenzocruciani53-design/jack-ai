"""Jack per Windows: una finestra tutta sua che apre Jack (il sito pubblico), senza barre del
browser. Si compila in un solo Jack.exe con PyInstaller (vedi .github/workflows/build-windows.yml):
chi lo scarica dalla pagina /scarica lo apre e basta, senza installare Python.

- L'accesso e le scelte restano salvati in %LOCALAPPDATA%\\Jack (come in un browser).
- Mentre il server si sveglia (il piano gratuito di Render dorme dopo un po') si vede un
  caricamento con il logo invece di una pagina bianca.
- I link esterni si aprono nel browser vero; i file esportati si possono scaricare.
- Serve WebView2, gia' presente in Windows 10 e 11 aggiornati.
- Jack Code: con «Collega questo PC» (in Jack Code) questo computer si collega all'account e Jack
  ci puo' lavorare, anche dal telefono (app/agente_pc.py). La scelta resta salvata: alle aperture
  successive si ricollega da solo. «Scollega» la toglie.
"""
from __future__ import annotations

import os
import re
import sys
import threading
import time
import urllib.request
from pathlib import Path

INDIRIZZO = os.environ.get("JACK_INDIRIZZO", "https://jack-ai-koka.onrender.com").rstrip("/")
DATI = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Jack"

# Il collegamento del PC per Jack Code (nel progetto: app/agente_pc.py; dentro Jack.exe e' incluso).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from app import agente_pc
except Exception:  # noqa: BLE001 - senza, Jack si apre lo stesso (solo Jack Code non collega il PC)
    agente_pc = None


class Ponte:
    """Cio' che la pagina di Jack puo' chiedere all'app (window.pywebview.api.*). Accetta solo il
    server di Jack e un codice nel formato giusto: una pagina diversa non puo' dirottare il PC."""

    def stato_pc(self) -> dict:
        if agente_pc is None:
            return {"stato": "errore", "messaggio": "Questa versione dell'app non puo' collegare il PC.", "configurato": False}
        cfg = agente_pc.leggi_config()
        return {**agente_pc.STATO, "configurato": bool(cfg), "pc_id": agente_pc.pc_id()}

    def collega_pc(self, server: str, codice: str) -> dict:
        if agente_pc is None:
            return self.stato_pc()
        if str(server or "").rstrip("/") != INDIRIZZO:
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Indirizzo non valido."}
        codice = str(codice or "").strip()
        if not re.fullmatch(r"jackpc\.[A-Za-z0-9_-]+\.[0-9a-f]{64}", codice):
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Codice non valido."}
        agente_pc.salva_config(INDIRIZZO, codice)
        agente_pc.avvia_in_thread(INDIRIZZO, codice)
        return self.stato_pc()

    def scollega_pc(self) -> dict:
        if agente_pc is not None:
            agente_pc.ferma_thread()
            agente_pc.togli_config()
        return self.stato_pc()


def ricollega_pc() -> None:
    """Se questo PC era gia' collegato a Jack Code, si ricollega subito (anche prima della pagina)."""
    if agente_pc is None:
        return
    cfg = agente_pc.leggi_config()
    if cfg and cfg.get("server", "").rstrip("/") == INDIRIZZO:
        agente_pc.avvia_in_thread(INDIRIZZO, cfg["codice"])

CARICAMENTO = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<style>
  html, body { height: 100%; margin: 0; background: #1b1b1b; color: #ececec; font: 15px "Segoe UI", system-ui, sans-serif; }
  body { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px; }
  svg { width: 84px; height: 84px; animation: entra .5s ease-out, respira 2.4s ease-in-out .5s infinite; }
  p { margin: 0; color: #9a9a9a; animation: entra .6s ease-out .15s both; }
  @keyframes entra { from { opacity: 0; transform: translateY(6px) scale(.97); } }
  @keyframes respira { 50% { opacity: .55; } }
</style></head><body>
<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="6">
  <ellipse cx="50" cy="50" rx="41" ry="14.5" transform="rotate(32 50 50)"/>
  <ellipse cx="50" cy="50" rx="41" ry="14.5" transform="rotate(-32 50 50)"/>
  <circle cx="50" cy="50" r="10.5" fill="currentColor" stroke="none"/>
  <circle cx="84.8" cy="28.3" r="10.5" fill="#1b1b1b" stroke="none"/>
  <circle cx="84.8" cy="28.3" r="6.8" fill="currentColor" stroke="none"/>
</svg>
<p>__TESTO__</p>
</body></html>"""


def pagina(testo: str) -> str:
    return CARICAMENTO.replace("__TESTO__", testo)


def server_sveglio(attesa: float = 75) -> bool:
    """Bussa a /salute finche' risponde (al massimo `attesa` secondi)."""
    fine = time.time() + attesa
    while time.time() < fine:
        try:
            with urllib.request.urlopen(f"{INDIRIZZO}/salute", timeout=20) as r:
                if r.status < 500:
                    return True
        except Exception:
            time.sleep(2)
    return False


def scurisci_barra(finestra) -> None:
    """Barra del titolo scura come Jack (Windows 11), invece di quella chiara di sistema."""
    try:
        import ctypes

        hwnd = 0
        nativa = getattr(finestra, "native", None)
        if nativa is not None:
            try:
                hwnd = int(nativa.Handle.ToInt64())
            except Exception:
                hwnd = 0
        hwnd = hwnd or ctypes.windll.user32.FindWindowW(None, "Jack")
        if not hwnd:
            return
        for attributo, valore in ((20, 1), (19, 1), (35, 0x001B1B1B), (34, 0x002A2A2A), (36, 0x00ECECEC)):
            v = ctypes.c_int(valore)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), attributo, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass


def icona() -> str | None:
    # Dentro Jack.exe i file aggiunti con --add-data stanno in sys._MEIPASS.
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in (base / "jack.ico", base / "static" / "icons" / "jack.ico"):
        if p.exists():
            return str(p)
    return None


def main() -> None:
    import webview

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    except Exception:
        pass
    finestra = webview.create_window("Jack", html=pagina("Sto aprendo Jack…"), width=1200, height=820,
                                     min_size=(420, 560), background_color="#1B1B1B", js_api=Ponte())
    ricollega_pc()
    try:
        finestra.events.shown += lambda: scurisci_barra(finestra)
    except Exception:
        pass

    def apri():
        if server_sveglio():
            finestra.load_url(f"{INDIRIZZO}/chat")
            return
        finestra.load_html(pagina("Jack non risponde: controlla la connessione a Internet e riapri l'app."))

    DATI.mkdir(parents=True, exist_ok=True)
    opzioni = {"gui": "edgechromium", "private_mode": False, "storage_path": str(DATI / "profilo")}
    if icona():
        opzioni["icon"] = icona()
    try:
        webview.start(lambda: threading.Thread(target=apri, daemon=True).start(), **opzioni)
    except TypeError:  # pywebview vecchio, senza l'opzione icon
        opzioni.pop("icon", None)
        webview.start(lambda: threading.Thread(target=apri, daemon=True).start(), **opzioni)


if __name__ == "__main__":
    main()
