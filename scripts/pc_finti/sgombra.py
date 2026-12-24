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


def _linux():
    """Quella di Linux si apre da sola, quando capita: si resta a guardia."""
    while True:
        _via("wsl.exe", "SystemPropertiesPerformance.exe", "SystemPropertiesAdvanced.exe")
        time.sleep(1.5)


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
