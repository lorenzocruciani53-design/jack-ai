"""Apre Jack come una vera app: finestra propria (senza barra del browser) e, se serve,
avvia da solo il server in background. Chiudendo la finestra, il server si spegne.

Si usa dal collegamento "Jack" creato da installa_jack.bat.

La finestra e' preferibilmente una finestra NATIVA (pywebview + WebView2 di Windows):
niente barra del browser, niente estensioni, niente menu. Se non e' disponibile si
ripiega su Microsoft Edge / Google Chrome in modalita' "app" (finestra senza schede).
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
PORTA = int(os.environ.get("JACK_PORT", "8000"))
INDIRIZZO = f"http://127.0.0.1:{PORTA}"
DATI = RADICE / "dati_locali"
IN_WINDOWS = os.name == "nt"
ICONA = RADICE / "static" / "icons" / "jack.ico"
# Identita' dell'app per Windows: la stessa e' scritta nel collegamento (crea_collegamenti.ps1),
# cosi' la finestra si raggruppa sotto l'icona di Jack nella barra e non sotto quella di Python.
ID_APP = "Jack.Assistente"
VERSIONE_COLLEGAMENTI = "2"  # aumentala quando cambiano icona o collegamenti


def messaggio(testo: str) -> None:
    """Mostra un avviso (finestra su Windows, terminale altrove)."""
    if IN_WINDOWS:
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, testo, "Jack", 0x10)
            return
        except Exception:
            pass
    print(testo, file=sys.stderr)


def porta_aperta() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORTA), timeout=0.5):
            return True
    except OSError:
        return False


def trova_browser() -> str | None:
    scelto = os.environ.get("JACK_BROWSER")
    if scelto:
        return scelto
    candidati: list[str] = []
    if IN_WINDOWS:
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if not base:
                continue
            candidati += [
                str(Path(base) / "Microsoft/Edge/Application/msedge.exe"),
                str(Path(base) / "Google/Chrome/Application/chrome.exe"),
            ]
    for c in candidati:
        if Path(c).exists():
            return c
    for nome in ("msedge", "google-chrome", "chrome", "chromium", "chromium-browser"):
        trovato = shutil.which(nome)
        if trovato:
            return trovato
    return None


def avvia_server() -> subprocess.Popen | None:
    DATI.mkdir(exist_ok=True)
    log = open(DATI / "jack.log", "ab")
    exe = Path(sys.executable)
    if IN_WINDOWS and exe.name.lower() == "pythonw.exe" and exe.with_name("python.exe").exists():
        exe = exe.with_name("python.exe")  # pythonw non ha un terminale su cui scrivere
    opzioni = {}
    if IN_WINDOWS:
        opzioni["creationflags"] = subprocess.CREATE_NO_WINDOW
    # Di norma Jack ascolta solo su questo computer. Se in Impostazioni > Computer e app hai
    # attivato "Usa Jack dal telefono", ascolta anche sulla rete di casa (Wi-Fi).
    ascolto = "0.0.0.0" if (DATI / "rete_locale.flag").exists() else "127.0.0.1"
    ambiente = {**os.environ, "JACK_ASCOLTO": ascolto, "JACK_PORTA": str(PORTA)}
    processo = subprocess.Popen(
        [str(exe), "-m", "uvicorn", "app.main:app", "--host", ascolto, "--port", str(PORTA)],
        cwd=RADICE, stdout=log, stderr=log, stdin=subprocess.DEVNULL, env=ambiente, **opzioni,
    )
    for _ in range(80):  # fino a ~40 secondi
        if porta_aperta():
            return processo
        if processo.poll() is not None:
            break
        time.sleep(0.5)
    ultime = ""
    try:
        ultime = (DATI / "jack.log").read_text(encoding="utf-8", errors="replace")[-600:]
    except OSError:
        pass
    messaggio("Jack non e' riuscito ad avviarsi.\n\n" + (ultime or "Controlla dati_locali\\jack.log"))
    if processo.poll() is None:
        processo.terminate()
    return None


def spegni_server(server: subprocess.Popen | None) -> None:
    if server and server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=8)
        except subprocess.TimeoutExpired:
            server.kill()


def aggiorna_se_serve() -> None:
    """Prima di avviare il server prende da GitHub l'ultima versione (se c'e')."""
    try:
        sys.path.insert(0, str(RADICE / "scripts"))
        import aggiorna

        aggiorna.aggiorna_e_registra(8.0)
    except Exception:
        pass  # un problema negli aggiornamenti non deve mai impedire di aprire Jack


def identita_windows() -> None:
    """Fa riconoscere a Windows questa finestra come "Jack" (non come Python)."""
    if not IN_WINDOWS:
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ID_APP)
    except Exception:
        pass


def icona_scelta() -> Path:
    """L'icona scelta in Impostazioni > Aspetto (il server la scrive in dati_locali)."""
    try:
        nome = (DATI / "icona_app.txt").read_text(encoding="utf-8").strip()
    except OSError:
        nome = ""
    if nome and nome != "atomo" and re.fullmatch(r"[a-z]+", nome):
        file = RADICE / "static" / "icons" / "app" / f"{nome}.ico"
        if file.exists():
            return file
    return ICONA


def aggiorna_collegamenti() -> None:
    """Quando cambiano i collegamenti o l'icona scelta, li riscrive una volta sola
    (solo quelli che esistono gia') e svuota la cache delle icone di Windows."""
    if not IN_WINDOWS:
        return
    icona = icona_scelta()
    stato = f"{VERSIONE_COLLEGAMENTI}:{icona.name}"  # cambia se cambiano collegamenti o icona scelta
    segno = DATI / "collegamenti.versione"
    try:
        if segno.read_text(encoding="utf-8").strip() == stato:
            return
    except OSError:
        pass
    script = RADICE / "scripts" / "crea_collegamenti.ps1"
    if not script.exists():
        return
    try:
        DATI.mkdir(exist_ok=True)
        subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
             "-Radice", str(RADICE), "-Icona", str(icona), "-SoloEsistenti"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        segno.write_text(stato, encoding="utf-8")
    except Exception:
        pass  # al peggio resta l'icona vecchia: Jack si apre comunque


def apri_finestra_nativa() -> bool:
    """Finestra di Jack senza nessun elemento del browser. Ritorna False se non si puo' usare
    (pywebview non installato, WebView2 assente...): in quel caso si ripiega su Edge/Chrome."""
    if os.environ.get("JACK_FINESTRA", "").lower() == "browser":
        return False
    try:
        import webview
    except Exception:
        return False
    try:
        try:
            webview.settings["ALLOW_DOWNLOADS"] = True  # esporta i dati dalle impostazioni
            webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True  # i link esterni si aprono nel browser vero
        except Exception:
            pass
        webview.create_window("Jack", f"{INDIRIZZO}/chat", width=1200, height=820, min_size=(420, 560))
        profilo = DATI / "finestra_nativa"
        profilo.mkdir(parents=True, exist_ok=True)
        # gui="edgechromium": se WebView2 manca NON si ripiega sul vecchio motore di Internet Explorer.
        opzioni = {"gui": "edgechromium"} if IN_WINDOWS else {}
        icona = icona_scelta()
        if icona.exists():
            opzioni["icon"] = str(icona)  # icona della finestra e della barra delle applicazioni
        try:
            webview.start(private_mode=False, storage_path=str(profilo), **opzioni)
        except TypeError:
            # pywebview troppo vecchio per l'opzione "icon": si apre lo stesso, con l'icona di Python
            opzioni.pop("icon", None)
            webview.start(private_mode=False, storage_path=str(profilo), **opzioni)
        return True
    except Exception as e:
        try:
            with open(DATI / "jack.log", "ab") as log:
                log.write(f"Finestra nativa non disponibile: {e}\n".encode("utf-8", "replace"))
        except OSError:
            pass
        return False


def main() -> int:
    identita_windows()
    server = None
    if not porta_aperta():
        aggiorna_se_serve()
        server = avvia_server()
        if server is None:
            return 1
    aggiorna_collegamenti()
    if apri_finestra_nativa():
        spegni_server(server)
        return 0
    browser = trova_browser()
    if not browser:
        messaggio("Non trovo Microsoft Edge ne' Google Chrome per aprire la finestra di Jack.\n"
                  f"Jack e' avviato: aprilo dal browser su {INDIRIZZO}")
        if server:
            server.terminate()
        return 1
    profilo = DATI / "finestra"
    profilo.mkdir(parents=True, exist_ok=True)
    finestra = subprocess.Popen([
        browser, f"--app={INDIRIZZO}/chat", f"--user-data-dir={profilo}",
        "--no-first-run", "--no-default-browser-check", "--window-size=1200,820",
    ])
    finestra.wait()  # resta qui finche' la finestra e' aperta
    spegni_server(server)
    return 0


if __name__ == "__main__":
    sys.exit(main())
