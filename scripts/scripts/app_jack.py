"""Apre Jack come una vera app: finestra propria (senza barra del browser) e, se serve,
avvia da solo il server in background. Chiudendo la finestra, il server si spegne.

Si usa dal collegamento "Jack" creato da installa_jack.bat.

La finestra e' preferibilmente una finestra NATIVA (pywebview + WebView2 di Windows):
niente barra del browser, niente estensioni, niente menu. Se non e' disponibile si
ripiega su Microsoft Edge / Google Chrome in modalita' "app" (finestra senza schede).
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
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
VERSIONE_COLLEGAMENTI = "3"  # aumentala quando cambiano icona o collegamenti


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


def versione_su_disco() -> str:
    """La stessa impronta che il server calcola all'avvio (app/main.py, _VERSIONE_CODICE)."""
    try:
        return str(int(max(p.stat().st_mtime for p in (RADICE / "app").glob("*.py"))))
    except (OSError, ValueError):
        return ""


def server_vecchio() -> bool:
    """Il Jack acceso su questa porta gira con un codice piu' vecchio di quello sul disco?
    (Succede dopo un aggiornamento: il server restava acceso anche chiudendo la finestra.)"""
    try:
        with urllib.request.urlopen(f"{INDIRIZZO}/salute", timeout=3) as r:
            dati = json.loads(r.read() or b"{}")
    except Exception:
        return False  # non risponde come Jack: non si tocca
    if not isinstance(dati, dict) or not dati.get("ok"):
        return False
    return dati.get("versione") != versione_su_disco()


def risponde_jack() -> bool | None:
    """Chi c'e' sulla porta: True se e' Jack, False se e' un altro programma, None se e' libera."""
    if not porta_aperta():
        return None
    try:
        with urllib.request.urlopen(f"{INDIRIZZO}/salute", timeout=3) as r:
            dati = json.loads(r.read() or b"{}")
    except Exception:
        return False
    return isinstance(dati, dict) and bool(dati.get("ok"))


def scegli_porta() -> None:
    """Se la porta di Jack (8000) e' presa da un altro programma (es. un sito in prova), Jack usa
    la prima libera dopo (8001, 8002...) invece di aprire la finestra su quel programma."""
    global PORTA, INDIRIZZO
    if os.environ.get("JACK_PORT"):
        return
    for porta in range(8000, 8020):
        PORTA, INDIRIZZO = porta, f"http://127.0.0.1:{porta}"
        if risponde_jack() is not False:  # libera, oppure c'e' gia' Jack
            return
    PORTA, INDIRIZZO = 8000, "http://127.0.0.1:8000"


def spegni_server_vecchio() -> None:
    """Chiude il processo in ascolto sulla porta di Jack (solo dopo aver visto che e' Jack)."""
    if not IN_WINDOWS:
        return
    try:
        uscita = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, timeout=10,
                                creationflags=subprocess.CREATE_NO_WINDOW).stdout
    except Exception:
        return
    pid = set()
    for riga in uscita.splitlines():
        parti = riga.split()
        # Le righe in ascolto hanno come indirizzo remoto 0.0.0.0:0 (la parola cambia con la lingua di Windows).
        if len(parti) >= 5 and parti[1].endswith(f":{PORTA}") and parti[2] in ("0.0.0.0:0", "[::]:0") and parti[-1].isdigit():
            pid.add(parti[-1])
    for p in pid:
        subprocess.run(["taskkill", "/PID", p, "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    for _ in range(60):
        if not porta_aperta():
            return
        time.sleep(0.1)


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


def comando_sfondo() -> list[str] | None:
    """Come si accende «Jack in sottofondo»: tiene il PC collegato a Jack online (Jack Code dal
    telefono) anche a finestra chiusa, con l'icona vicino all'orologio. Lo stesso di Jack.exe."""
    if not IN_WINDOWS or not (RADICE / "desktop" / "jack_windows.py").exists():
        return None
    exe = Path(sys.executable)
    if exe.name.lower() == "python.exe" and exe.with_name("pythonw.exe").exists():
        exe = exe.with_name("pythonw.exe")  # niente finestra nera
    return [str(exe), str(Path(sys.argv[0]).resolve()), "--sfondo"]


def sottofondo() -> int:
    """app_jack.py --sfondo (lo accende il server di Jack quando il PC si collega, e Windows all'accesso)."""
    import importlib.util

    os.chdir(RADICE)
    sys.path.insert(0, str(RADICE))
    spec = importlib.util.spec_from_file_location("jack_windows", RADICE / "desktop" / "jack_windows.py")
    jw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jw)
    comando = comando_sfondo()
    jw.COMANDO_SFONDO = comando
    jw.COMANDO_APRI = comando[:2] if comando else None
    return jw.sfondo()


def lancia_server() -> subprocess.Popen:
    """Fa partire il server senza aspettarlo (la finestra si apre subito, con un caricamento)."""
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
    # JACK_PERSONALE: e' il Jack del proprietario, sul suo PC: tutto acceso (anche Jack Code).
    ambiente = {**os.environ, "JACK_ASCOLTO": ascolto, "JACK_PORTA": str(PORTA), "JACK_PERSONALE": "1"}
    comando = comando_sfondo()
    if comando:
        ambiente["JACK_SFONDO"] = json.dumps(comando)
    return subprocess.Popen(
        [str(exe), "-m", "uvicorn", "app.main:app", "--host", ascolto, "--port", str(PORTA)],
        cwd=RADICE, stdout=log, stderr=log, stdin=subprocess.DEVNULL, env=ambiente, **opzioni,
    )


def attendi_server(processo: subprocess.Popen, avvisa: bool = True) -> bool:
    for _ in range(400):  # fino a ~40 secondi
        if porta_aperta():
            return True
        if processo.poll() is not None:
            break
        time.sleep(0.1)
    if avvisa:
        messaggio("Jack non e' riuscito ad avviarsi.\n\n" + ultime_righe_log())
    if processo.poll() is None:
        processo.terminate()
    return False


def ultime_righe_log() -> str:
    try:
        return (DATI / "jack.log").read_text(encoding="utf-8", errors="replace")[-600:]
    except OSError:
        return "Controlla dati_locali\\jack.log"


def avvia_server() -> subprocess.Popen | None:
    processo = lancia_server()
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
    # Cambia se cambiano i collegamenti, l'icona scelta o il DISEGNO dell'icona: col logo nuovo il file
    # si chiamava ancora jack.ico e il desktop restava col logo vecchio.
    try:
        disegno = hashlib.sha1(icona.read_bytes()).hexdigest()[:10]
    except OSError:
        disegno = ""
    stato = f"{VERSIONE_COLLEGAMENTI}:{icona.name}:{disegno}"
    segno = DATI / "collegamenti.versione"
    try:
        if segno.read_text(encoding="utf-8").strip() == stato:
            return
    except OSError:
        pass
    # Nella copia installata sta in scripts/; aprendo Jack dalla cartella del progetto, in scripts/scripts/.
    script = next((p for p in (RADICE / "scripts" / "crea_collegamenti.ps1",
                               RADICE / "scripts" / "scripts" / "crea_collegamenti.ps1") if p.exists()), None)
    if script is None:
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


CARICAMENTO = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{height:100%;margin:0;overflow:hidden;font-family:Segoe UI,system-ui,sans-serif;color:#fff;
background:radial-gradient(120% 80% at 50% 108%,#7a3f4f 0%,#2b1d4a 38%,#0b0c18 72%)}
body{display:flex;flex-direction:column;align-items:center;justify-content:center}
img{width:180px;height:180px;border-radius:24.5%;box-shadow:0 0 60px rgba(255,160,110,.45);animation:r 2.2s ease-in-out infinite}
b{margin-top:26px;font-size:60px}small{margin-top:10px;letter-spacing:.32em;text-transform:uppercase;opacity:.7}
@keyframes r{50%{transform:scale(1.05)}}
</style></head><body><img src="data:image/webp;base64,__LOGO__" alt=""><b>Jack</b><small>Si sta avviando</small></body></html>"""


def pagina_attesa() -> str:
    try:
        logo = base64.b64encode((RADICE / "static" / "icons" / "jack-logo.webp").read_bytes()).decode()
    except OSError:
        logo = ""
    return CARICAMENTO.replace("__LOGO__", logo)


def porta_con_te_le_scelte(vecchio: Path, nuovo: Path) -> None:
    """La prima volta che Jack si apre nella finestra nativa ci porta le scelte fatte nella
    vecchia finestra di Edge/Chrome (tema, caratteri, aspetto, atmosfera...): senza questo
    l'interfaccia ripartirebbe da capo e sembrerebbe un'altra app."""
    sorgente = vecchio / "Default" / "Local Storage"
    if (nuovo / "EBWebView").exists() or not sorgente.is_dir():
        return
    try:
        shutil.copytree(sorgente, nuovo / "EBWebView" / "Default" / "Local Storage")
    except OSError:
        pass


def scurisci_barra(finestra) -> None:
    """Barra del titolo scura come Jack (Windows 11), invece di quella blu di sistema."""
    if not IN_WINDOWS:
        return
    try:
        import ctypes

        hwnd = 0
        nativa = getattr(finestra, "native", None)
        if nativa is not None:
            try:
                hwnd = int(nativa.Handle.ToInt64())
            except Exception:
                hwnd = 0
        if not hwnd:
            hwnd = ctypes.windll.user32.FindWindowW(None, "Jack")
        if not hwnd:
            return
        dwm = ctypes.windll.dwmapi
        for attributo, valore in ((20, 1), (19, 1), (35, 0x00171110), (34, 0x00231C1A), (36, 0x00F1ECEC)):
            # 20/19 tema scuro, 35 colore della barra (#101117), 34 bordo, 36 colore del titolo
            v = ctypes.c_int(valore)
            dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), attributo, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass


def apri_finestra_nativa(server_in_avvio: subprocess.Popen | None = None) -> bool:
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
        if server_in_avvio is None:
            finestra = webview.create_window("Jack", f"{INDIRIZZO}/chat", width=1200, height=820, min_size=(420, 560))
        else:
            # La finestra compare subito con un caricamento; appena il server risponde si apre Jack.
            finestra = webview.create_window("Jack", html=pagina_attesa(), width=1200, height=820, min_size=(420, 560))

        try:
            finestra.events.shown += lambda: scurisci_barra(finestra)
        except Exception:
            pass

        def quando_pronta():
            if server_in_avvio is None:
                return
            if attendi_server(server_in_avvio, avvisa=False):
                finestra.load_url(f"{INDIRIZZO}/chat")
                aggiorna_in_sottofondo()
            else:
                testo = ultime_righe_log().replace("&", "&amp;").replace("<", "&lt;")
                finestra.load_html(f"<body style='font-family:Segoe UI;padding:24px'><h3>Jack non e' riuscito ad avviarsi</h3><pre style='white-space:pre-wrap'>{testo}</pre></body>")
        profilo = DATI / "finestra_nativa"
        porta_con_te_le_scelte(DATI / "finestra", profilo)
        profilo.mkdir(parents=True, exist_ok=True)
        # gui="edgechromium": se WebView2 manca NON si ripiega sul vecchio motore di Internet Explorer.
        opzioni = {"gui": "edgechromium"} if IN_WINDOWS else {}
        icona = icona_scelta()
        if icona.exists():
            opzioni["icon"] = str(icona)  # icona della finestra e della barra delle applicazioni
        try:
            webview.start(quando_pronta, private_mode=False, storage_path=str(profilo), **opzioni)
        except TypeError:
            # pywebview troppo vecchio per l'opzione "icon": si apre lo stesso, con l'icona di Python
            opzioni.pop("icon", None)
            webview.start(quando_pronta, private_mode=False, storage_path=str(profilo), **opzioni)
        return True
    except Exception as e:
        try:
            with open(DATI / "jack.log", "ab") as log:
                log.write(f"Finestra nativa non disponibile: {e}\n".encode("utf-8", "replace"))
        except OSError:
            pass
        return False


def aggiorna_in_sottofondo() -> None:
    """Gli aggiornamenti da GitHub si scaricano mentre usi Jack (prima si aspettavano fino a
    8 secondi prima di aprire la finestra): valgono dalla prossima apertura."""
    import threading

    threading.Thread(target=aggiorna_se_serve, daemon=True).start()


def main() -> int:
    if "--sfondo" in sys.argv:
        return sottofondo()
    identita_windows()
    server = None
    in_avvio = None
    scegli_porta()
    if porta_aperta() and server_vecchio():
        spegni_server_vecchio()
    if not porta_aperta():
        server = in_avvio = lancia_server()
    aggiorna_collegamenti()
    if apri_finestra_nativa(in_avvio):
        spegni_server(server)
        return 0
    if in_avvio is not None and not attendi_server(in_avvio):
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
    # Se una finestra di Jack era gia' aperta, Edge/Chrome le passano il compito e il processo
    # lanciato esce subito: il server deve restare acceso finche' quella finestra e' aperta.
    while finestra_aperta(profilo):
        time.sleep(4)
    spegni_server(server)
    return 0


def finestra_aperta(profilo: Path) -> bool:
    """C'e' ancora un processo del browser che usa il profilo della finestra di Jack?"""
    if not IN_WINDOWS:
        return False
    comando = (
        "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' OR Name='chrome.exe'\" | "
        f"Where-Object {{ $_.CommandLine -like '*{str(profilo)}*' }} | Select-Object -First 1 | "
        "ForEach-Object { 'si' }"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", comando], capture_output=True, text=True,
                           timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
        return "si" in r.stdout
    except Exception:
        return False


if __name__ == "__main__":
    sys.exit(main())
