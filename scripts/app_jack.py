"""Avvio di Jack dalla cartella del progetto (quella con .env, .venv e dati_locali).

L'icona "Jack" sul desktop di chi sviluppa punta qui. Usa il programma vero
(scripts/scripts/app_jack.py) ma con la cartella principale del progetto, senza
aggiornamenti automatici: qui il codice e' gia' quello di git.
"""
import importlib.util
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent

spec = importlib.util.spec_from_file_location("app_jack_vero", QUI / "scripts" / "app_jack.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
app.RADICE = RADICE
app.DATI = RADICE / "dati_locali"
app.ICONA = RADICE / "static" / "icons" / "jack.ico"
app.aggiorna_se_serve = lambda: None

if __name__ == "__main__":
    sys.exit(app.main())
