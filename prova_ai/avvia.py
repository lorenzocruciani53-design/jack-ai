"""Sul computer usa e getta: accende la staffetta (l'unica che ha il permesso di scrivere sul ramo), poi la prova, che quel permesso non ce l'ha."""
import os
import pathlib
import subprocess
import sys
import threading
import urllib.request
import time

QUI = pathlib.Path(__file__).resolve().parent
os.environ["USCITA"] = str(pathlib.Path("uscita").resolve())
pathlib.Path("uscita").mkdir(exist_ok=True)
staffetta = subprocess.Popen([sys.executable, "-X", "utf8", "-u", str(QUI / "cervello.py")], env=dict(os.environ))
os.environ.pop("TOKEN", None)
for _ in range(60):
    try:
        urllib.request.urlopen("http://127.0.0.1:" + os.environ.get("PORTA_AI", "8899") + "/models", timeout=3).read()
        break
    except OSError:
        time.sleep(0.5)
try:
    if os.environ.get("FINTO") != "1":
        scripts = pathlib.Path(os.environ["AIUTI"]).resolve()
        sys.path.insert(0, str(scripts))
        vecchi, sys.argv = sys.argv, sys.argv[:1]
        import prova_paint   # lo schermo grande e le finestre del primo avvio: gli stessi aiuti dei PC finti
        import sgombra
        prova_paint.schermo_grande()
        sgombra.tutto()
        os.environ.pop("JACK_PC_DATI", None)
        os.environ.pop("JACK_SENZA_CORNICE", None)
    r = subprocess.run([sys.executable, "-X", "utf8", "-u", str(QUI / "guida.py")], env=dict(os.environ)).returncode
except BaseException:
    import traceback
    traceback.print_exc()
    r = 1
staffetta.kill()
sys.exit(r)
