"""Apre Jack come una vera app: finestra propria (senza barra del browser) e, se serve,
avvia da solo il server in background. Chiudendo la finestra, il server si spegne.

Si usa dal collegamento "Jack" creato da installa_jack.bat. Non richiede componenti extra:
sfrutta Microsoft Edge (gia' presente su Windows 10/11) o Google Chrome.
"""
from __future__ import annotations

import os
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
    processo = subprocess.Popen(
        [str(exe), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORTA)],
        cwd=RADICE, stdout=log, stderr=log, stdin=subprocess.DEVNULL, **opzioni,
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


def aggiorna_se_serve() -> None:
    """Prima di avviare il server prende da GitHub l'ultima versione (se c'e')."""
    try:
        sys.path.insert(0, str(RADICE / "scripts"))
        import aggiorna

        aggiorna.aggiorna_e_registra(8.0)
    except Exception:
        pass  # un problema negli aggiornamenti non deve mai impedire di aprire Jack


def main() -> int:
    server = None
    if not porta_aperta():
        aggiorna_se_serve()
        server = avvia_server()
        if server is None:
            return 1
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
    if server and server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=8)
        except subprocess.TimeoutExpired:
            server.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
