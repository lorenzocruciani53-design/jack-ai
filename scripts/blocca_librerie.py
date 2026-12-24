"""Blocca le librerie di Jack: di ognuna la versione esatta e l'impronta, anche di quelle che si portano dietro le altre.

Perche'. Le librerie girano sul server, dove ci sono i dati di tutti, e dentro i Jack installati sui computer. Con «l'ultima che
c'e'» basta che a uno solo dei loro autori rubino l'accesso: il suo codice entrerebbe in Jack alla prima pubblicazione, senza che
nessuno l'abbia scelto. Con l'impronta, un file diverso da quello scelto non si installa proprio.

Le librerie scelte da noi stanno nei file .in, gli unici da cambiare a mano. Questo programma scrive i .txt accanto, con tutto il resto:
    requirements.in            il server, e Jack acceso dal codice su qualunque computer
    requirements_finestra.in   la finestra, per chi accende Jack dal codice
    desktop/librerie.in        quello che finisce dentro Jack.exe, Jack.app e Jack per Linux
    desktop/attrezzi.in        gli attrezzi che costruiscono le librerie che arrivano da costruire
    mobile/librerie.in         le icone dell'app Android
(I pezzi dell'app Android sono in mobile/package.json, bloccati da mobile/package-lock.json: npm install --package-lock-only.)

    .venv/Scripts/python.exe scripts/blocca_librerie.py           dopo aver cambiato un file .in: il resto resta com'e'
    .venv/Scripts/python.exe scripts/blocca_librerie.py --nuove   prende anche le versioni nuove di tutte le altre

Serve uv (.venv/Scripts/python.exe -m pip install uv). Quelle non scelte da noi si prendono solo se in giro da almeno una settimana:
le versioni avvelenate di solito si scoprono in pochi giorni. Dopo: tutte le prove, anche con le librerie nuove, e solo poi si pubblica.
Se una libreria risulta avere un difetto di sicurezza lo dice la sentinella (app/falle_note.py): e' il momento di «--nuove».
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
ELENCHI = ("requirements.in", "requirements_finestra.in", "desktop/librerie.in", "desktop/attrezzi.in", "mobile/librerie.in")
GIORNI = 7
TROPPO_GIOVANE = re.compile(r"`([^`]+)` was filtered by `exclude-newer`|([A-Za-z0-9][A-Za-z0-9._-]*)[<>=][^ ]* was published after the exclude newer time")
TESTATA = """# Non si cambia a mano: lo scrive scripts/blocca_librerie.py da {da}, che e' il file da cambiare.
# Ogni libreria con la sua versione esatta e l'impronta dei suoi file: una diversa da quella scelta non si installa.
"""


def uv() -> list[str]:
    """Il programma che calcola gli elenchi: quello di questo Python, o quello del computer."""
    if subprocess.run([sys.executable, "-m", "uv", "--version"], capture_output=True).returncode == 0:
        return [sys.executable, "-m", "uv"]
    trovato = shutil.which("uv")
    if not trovato:
        sys.exit(f"Serve uv: {Path(sys.executable).name} -m pip install uv")
    return [trovato]


def scelte(testo: str) -> list[str]:
    """I nomi delle librerie con la versione scritta da noi (nome==versione): queste si prendono anche se appena uscite."""
    return sorted({m.group(1) for m in re.finditer(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==", testo, re.M)})


def blocca(nome: str, programma: list[str], nuove: bool) -> None:
    da, a = RADICE / nome, (RADICE / nome).with_suffix(".txt")
    adesso = datetime.now(timezone.utc)
    comando = [*programma, "pip", "compile", nome, "-o", a.relative_to(RADICE).as_posix(), "--quiet", "--no-config", "--no-header",
               "--universal", "--python-version", "3.12", "--generate-hashes",
               "--exclude-newer", (adesso - timedelta(days=GIORNI)).strftime("%Y-%m-%dT00:00:00Z")]
    if nuove:
        comando.append("--upgrade")
    subito = scelte(da.read_text(encoding="utf-8"))
    while True:
        esito = subprocess.run([*comando, *(x for s in subito for x in ("--exclude-newer-package", f"{s}={adesso:%Y-%m-%dT%H:%M:%SZ}"))],
                               cwd=RADICE, capture_output=True, text=True, encoding="utf-8")
        if not esito.returncode:
            break
        # Una scelta da noi ne vuole un'altra uscita insieme a lei (supabase e postgrest): quella non puo' aspettare la settimana.
        sorelle = [a or b for a, b in TROPPO_GIOVANE.findall(esito.stderr) if (a or b) not in subito]
        if not sorelle:
            sys.exit(f"{nome}: non riesco a scegliere le versioni.\n{esito.stderr.strip()}")
        subito.append(sorelle[0])
        print(f"{nome}: {subito[-1]} e' uscita da meno di {GIORNI} giorni, ma la vuole proprio cosi' una di quelle scelte da noi")
    testo = a.read_text(encoding="utf-8")
    a.write_text(TESTATA.format(da=nome) + testo, encoding="utf-8", newline="\n")
    print(f"{a.relative_to(RADICE).as_posix()}: {len(re.findall(r'^[A-Za-z0-9][^ ]*==', testo, re.M))} librerie")


def main() -> int:
    programma = uv()
    for nome in ELENCHI:  # in quest'ordine: qualcuno guarda le versioni di quello prima (-c)
        blocca(nome, programma, "--nuove" in sys.argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
