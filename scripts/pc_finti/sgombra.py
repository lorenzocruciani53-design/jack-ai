"""Un Windows appena nato di GitHub ha gia' delle finestre sue davanti: la schermata di benvenuto, quella che chiede di aggiornare Linux, le proprieta' del
sistema. Coprono i programmi delle prove: qui si tolgono (solo macchine usa e getta)."""
import ctypes
import os
import subprocess
import sys
import threading
import time

ZITTO = 0x08000000


def _via(*nomi):
    subprocess.run(["taskkill", "/f", *(p for n in nomi for p in ("/im", n))], capture_output=True, creationflags=ZITTO)


def _chi_la_apre(nome: str) -> str:
    """La fila di programmi che l'hanno fatta partire, dal piu' vicino: serve a capire se Jack puo' riconoscerla come una finestra di nessuno."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        from app import posto
        tutti = posto._albero()
        pid = next((p for p, (_padre, n) in tutti.items() if n == nome), 0)
        fila = []
        while pid and pid in tutti and len(fila) < 8:
            fila.append(tutti[pid][1])
            pid = tutti[pid][0]
        return " < ".join(fila)
    except Exception as exc:  # noqa: BLE001 - e' solo una curiosita'
        return type(exc).__name__


def _chiudi_le_sue():
    """Spento il programma, la finestra nera che lo conteneva resta li' («processo terminato») e copre le prove: si chiude quella sola, le altre sono della macchina (25/12/2026)."""
    u = ctypes.windll.user32
    titolo = ctypes.create_unicode_buffer(300)

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def ogni(h, _l):
        u.GetWindowTextW(ctypes.c_void_p(h), titolo, 300)
        if titolo.value.lower().endswith("wsl.exe"):
            u.PostMessageW(ctypes.c_void_p(h), 0x0010, 0, 0)
        return True
    u.EnumWindows(ogni, 0)


def _linux():
    """Quella di Linux si apre da sola, quando capita: si resta a guardia. Senza far partire un altro programma ogni volta, e cosi' si puo' guardare spesso: prima restava davanti anche due secondi,
    in mezzo a una prova (25/12/2026)."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    from app import posto
    k, gia = ctypes.windll.kernel32, ""
    k.OpenProcess.restype = ctypes.c_void_p
    while True:
        try:
            for pid, (_padre, nome) in posto._albero().items():
                if nome not in ("wsl.exe", "systempropertiesperformance.exe", "systempropertiesadvanced.exe"):
                    continue
                if nome == "wsl.exe" and (chi := _chi_la_apre(nome)) != gia:
                    gia = chi
                    print("si e' aperta da sola:", chi, flush=True)
                if h := k.OpenProcess(1, False, pid):   # PROCESS_TERMINATE
                    k.TerminateProcess(ctypes.c_void_p(h), 1)
                    k.CloseHandle(ctypes.c_void_p(h))
            _chiudi_le_sue()
        except Exception as exc:  # noqa: BLE001 - la guardia non si ferma
            print("guardia:", exc, flush=True)
        time.sleep(0.25)


def senza_linux():
    threading.Thread(target=_linux, daemon=True).start()


def senza_benvenuto():
    """«Scegli le impostazioni di privacy» copre tutto lo schermo, e a chiuderla si apre il menu Start."""
    comando = ("New-Item 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\OOBE' -Force | Out-Null; "
               "Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\OOBE' DisablePrivacyExperience 1 -Type DWord; "
               "1..3 | ForEach-Object { Get-Process WWAHost,UserOOBEBroker,oobenetworkconnectionflow -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 2 }; "
               "if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer }; Start-Sleep 6; "
               "Get-Process | Where-Object MainWindowTitle | ForEach-Object { $_.ProcessName + ': ' + $_.MainWindowTitle }")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", comando], capture_output=True, text=True)
    for _ in range(4):  # chiude il menu Start, che al primo accesso si apre da solo
        titolo = ctypes.create_unicode_buffer(200)
        ctypes.windll.user32.GetWindowTextW(ctypes.windll.user32.GetForegroundWindow(), titolo, 200)
        print("davanti:", repr(titolo.value))
        if titolo.value not in ("Search", "Start", "Ricerca"):
            break
        ctypes.windll.user32.keybd_event(0x1B, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0x1B, 0, 2, 0)
        time.sleep(1.5)
    print("finestre aperte prima:", r.stdout.strip().replace("\n", " | ") or "nessuna", r.stderr.strip()[:300])


def tutto():
    if sys.platform != "win32" or not os.environ.get("GITHUB_ACTIONS"):
        return
    senza_linux()
    senza_benvenuto()
