"""Firma l'app Android di Jack su questo PC e la pubblica. La chiave resta in C:\\Users\\...\\Jack-chiavi, mai su GitHub.

Perche': senza una firma fissa ogni APK nuovo vuole «disinstalla e reinstalla». I segreti ANDROID_FIRMA su GitHub li puo'
mettere solo Lorenzo; finche' non ci sono (22/12/2026) si fa cosi':
1. un cambio in mobile/ fa compilare l'app a GitHub (build-android.yml), che pubblica Jack-da-firmare.apk senza firma;
2. questo programma la scarica, controlla che sia quella giusta, la firma qui e la spinge sul ramo «android-firmata»;
3. li' pubblica-android-firmata.yml controlla che la firma sia quella di Jack e la mette al posto di Jack.apk.
Da un'app firmata cosi' le successive si installano con un tocco su «Aggiorna».

    .venv/Scripts/python.exe scripts/firma_android.py            firma e pubblica l'ultima compilata
    .venv/Scripts/python.exe scripts/firma_android.py --prova    firma e controlla soltanto, senza pubblicare
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import httpx

from cassaforte import apri

RADICE = Path(__file__).resolve().parent.parent
RILASCIO = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-android/"
RAMO = "android-firmata"
FLUSSO = ".github/workflows/pubblica-android-firmata.yml"
# L'impronta del certificato di Jack (pubblica): la stessa che controlla pubblica-android-firmata.yml.
IMPRONTA = "4ec88c5596abebd3633464a96954cdd9e3dba5db865499fb6305239dc4b24592"
APKSIG = "https://dl.google.com/dl/android/maven2/com/android/tools/build/apksig/8.7.3/apksig-8.7.3.jar"
APKSIG_SHA256 = "c070ed1394629d74641aa0906f60b2ffa1ee77e6366a1f93437f59717b1aeb89"
JAVA = [Path(os.environ.get("JAVA_HOME") or "-") / "bin" / "java.exe",
        Path(r"C:\Program Files\Android\Android Studio\jbr\bin\java.exe")]


def scarica(indirizzo: str) -> bytes:
    r = httpx.get(indirizzo, follow_redirects=True, timeout=120)
    r.raise_for_status()
    return r.content


def git(*argomenti: str, **ambiente: str) -> str:
    return subprocess.run(["git", *argomenti], cwd=RADICE, check=True, capture_output=True, text=True,
                          env={**os.environ, **ambiente}).stdout.strip()


def firma(apk: bytes, cartella: Path) -> bytes:
    java = next((str(j) for j in JAVA if j.is_file()), None) or shutil.which("java")
    if not java:
        sys.exit("Manca Java (c'e' dentro Android Studio).")
    libreria = scarica(APKSIG)
    if hashlib.sha256(libreria).hexdigest() != APKSIG_SHA256:
        sys.exit("La libreria di firma scaricata non e' quella attesa: mi fermo.")
    (cartella / "apksig.jar").write_bytes(libreria)
    (cartella / "entrata.apk").write_bytes(apk)
    # La chiave passa da un programma all'altro senza toccare il disco: prima riga la password, seconda la chiave.
    chiave = apri("jack-android-firma.password.txt").strip() + b"\n" + base64.b64encode(apri("jack-android-firma.p12")) + b"\n"
    r = subprocess.run([java, "-cp", str(cartella / "apksig.jar"), str(RADICE / "mobile" / "firma" / "FirmaApk.java"),
                        str(cartella / "entrata.apk"), str(cartella / "Jack.apk")], input=chiave.decode("utf-8"),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or f"FIRMATO {IMPRONTA} " not in r.stdout:
        sys.exit(f"Firma non riuscita: {(r.stderr or r.stdout)[-600:]}")
    print(r.stdout.strip())
    return (cartella / "Jack.apk").read_bytes()


def spingi(ramo: str, files: dict[str, Path], testo: str, cartella: Path) -> str:
    """Un commit da solo (senza storia) con questi file, sul suo ramo: la storia di main non cresce."""
    indice = {"GIT_INDEX_FILE": str(cartella / "indice")}
    for nome, file in files.items():
        oggetto = git("hash-object", "-w", "--no-filters", str(file))
        git("update-index", "--add", "--cacheinfo", f"100644,{oggetto},{nome}", **indice)
    commit = git("commit-tree", git("write-tree", **indice), "-m", testo)
    git("push", "origin", f"+{commit}:refs/heads/{ramo}")
    return commit[:12]


def pubblica(firmata: bytes, versione: str, cartella: Path) -> None:
    (cartella / "Jack.apk").write_bytes(firmata)
    (cartella / "versione-android.json").write_text(versione, encoding="utf-8")
    commit = spingi(RAMO, {FLUSSO: RADICE / FLUSSO, "Jack.apk": cartella / "Jack.apk",
                           "versione-android.json": cartella / "versione-android.json"},
                    f"App Android firmata ({json.loads(versione)['versione']})", cartella)
    print(f"Spinta sul ramo {RAMO}: {commit}. GitHub controlla la firma e la pubblica.")


def main() -> None:
    versione = scarica(RILASCIO + "versione-da-firmare.json").decode("utf-8")
    dati = json.loads(versione)
    if dati.get("firma") != "jack" or not re.fullmatch(r"[0-9a-f]{12}", str(dati.get("versione"))):
        sys.exit(f"L'app da firmare non e' come dovrebbe: {versione[:200]}")
    # Si firma solo un'app compilata da un commit di main: e' quella che la gente installa.
    git("fetch", "-q", "origin")
    git("merge-base", "--is-ancestor", dati["versione"], "refs/remotes/origin/main")
    apk = scarica(RILASCIO + "Jack-da-firmare.apk")
    with tempfile.TemporaryDirectory(prefix="jack_firma_") as t:
        cartella = Path(t)
        (cartella / "x.apk").write_bytes(apk)
        with zipfile.ZipFile(cartella / "x.apk") as z:
            if z.testzip() or not any(re.fullmatch(r"classes\d*\.dex", n) for n in z.namelist()):
                sys.exit("L'app da firmare e' rovinata.")
            if not any(dati["versione"].encode() in z.read(n) for n in z.namelist() if n.endswith(".dex")):
                sys.exit("L'app da firmare e' di un'altra versione: riprova quando GitHub ha finito.")
        firmata = firma(apk, cartella)
        print(f"Versione {dati['versione']}, {len(firmata) // 1024} KB")
        if "--prova" not in sys.argv:
            pubblica(firmata, versione, cartella)


if __name__ == "__main__":
    main()
