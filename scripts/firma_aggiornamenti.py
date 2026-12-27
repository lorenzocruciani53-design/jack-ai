"""Firma su questo PC gli aggiornamenti di Jack per Windows, Mac e Linux. La chiave resta in C:\\Users\\...\\Jack-chiavi, mai su GitHub.

Perche': Jack.exe e Jack.app si aggiornano da soli solo con un pacchetto firmato (desktop/firma_aggiornamento.py). Il
segreto JACK_FIRMA_AGGIORNAMENTI su GitHub lo puo' mettere solo Lorenzo: senza (22/12/2026), chi aveva installato Jack
restava fermo alla versione di quel giorno. Si fa come per l'app Android (firma_android.py):
1. un cambio alla parte del PC fa compilare Jack.exe, Jack.app e Jack per Linux a GitHub, che li pubblica senza firma;
2. questo programma li scarica, controlla che siano quelli compilati da main, li firma qui e spinge le firme sul ramo
   «aggiornamenti-firmati»;
3. li' pubblica-aggiornamenti-firmati.yml ricontrolla ogni firma e la mette accanto al suo pacchetto: da quel momento
   chi ha Jack installato riceve la versione nuova alla prossima apertura.

    .venv/Scripts/python.exe scripts/firma_aggiornamenti.py            firma e pubblica quello che manca
    .venv/Scripts/python.exe scripts/firma_aggiornamenti.py --prova    firma e controlla soltanto, senza pubblicare
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization

from cassaforte import apri
from firma_android import RADICE, git, scarica, spingi

sys.path.insert(0, str(RADICE / "desktop"))
from firma_aggiornamento import messaggio  # noqa: E402 - la frase che si firma: la stessa che controllano i PC

DEPOSITO = "lorenzocruciani53-design/jack-ai"
CHIAVE = "jack-aggiornamenti-firma.pem"  # nella cassaforte di questo PC (scripts/cassaforte.py)
RAMO = "aggiornamenti-firmati"
FLUSSO = ".github/workflows/pubblica-aggiornamenti-firmati.yml"
# rilascio, pacchetto, file che dice ai PC qual e' l'ultima versione
PACCHETTI = (("jack-windows", "Jack.exe", "versione.txt"),
             ("jack-mac", "Jack-Mac-Apple.zip", "versione-Apple.txt"),
             ("jack-mac", "Jack-Mac-Intel.zip", "versione-Intel.txt"),
             ("jack-linux", "Jack-Linux.AppImage", "versione-Jack-Linux.AppImage.txt"),
             ("jack-linux", "Jack-Linux-ARM.AppImage", "versione-Jack-Linux-ARM.AppImage.txt"))
_COMMIT = re.compile(r"[0-9a-f]{40}")


class NonFirmo(Exception):
    """Il pacchetto non e' come dovrebbe: gli altri vanno avanti."""


def chiave_dei_pc() -> str:
    """La chiave pubblica che i Jack installati hanno dentro."""
    codice = (RADICE / "desktop" / "jack_windows.py").read_text(encoding="utf-8")
    return re.search(r'^CHIAVE_AGGIORNAMENTI = "([^"]+)"', codice, re.M).group(1)


def pubblicati_in(rilascio: str) -> dict[str, dict]:
    """I file di un rilascio, per nome. Un rilascio che non c'e' ancora non ne ha."""
    try:
        return {a["name"]: a for a in json.loads(scarica(f"https://api.github.com/repos/{DEPOSITO}/releases/tags/{rilascio}"))["assets"]}
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            return {}
        raise


def coda(scheda: dict) -> bytes:
    """Gli ultimi byte di un file pubblicato, senza prenderlo tutto."""
    r = httpx.get(scheda["browser_download_url"], headers={"Range": f"bytes={max(0, int(scheda['size']) - 200)}-"}, follow_redirects=True, timeout=60)
    r.raise_for_status()
    return r.content[-200:]


def versione_dentro(nome: str, dati: bytes, file: Path) -> str:
    """Il commit da cui e' compilato il pacchetto, letto da dentro ("" se non c'e'). Non ci si fida di quello scritto
    accanto: firmando un pacchetto con la versione di un altro, i PC lo riscaricherebbero a ogni avvio, per sempre."""
    if nome.endswith(".AppImage"):  # la build la scrive in fondo al file (.github/workflows/build-linux.yml)
        trovata = re.search(rb"JACK-VERSIONE:([0-9a-f]{40})\n\Z", dati)
        return trovata.group(1).decode() if trovata else ""
    if nome.endswith(".zip"):
        with zipfile.ZipFile(file) as z:
            for voce in z.namelist():  # in Frameworks/ c'e' solo un collegamento a quello di Resources/
                if voce.endswith("/versione.txt") and not voce.startswith("__MACOSX/"):
                    testo = z.read(voce).decode("ascii", "replace").strip()
                    if _COMMIT.fullmatch(testo):
                        return testo
        return ""
    # PyInstaller mette i suoi file in fondo a Jack.exe: prima i file, poi l'indice, poi 88 byte che dicono dove sono.
    coda = "!8sIIII64s"
    fine = dati.rfind(b"MEI\014\013\012\013\016")
    if fine < 0:
        return ""
    _, lungo, indice, lungo_indice, _, _ = struct.unpack_from(coda, dati, fine)
    inizio = fine + struct.calcsize(coda) - lungo
    dove = inizio + indice
    while dove < inizio + indice + lungo_indice:
        passo, posto, compresso, _, zippato, _ = struct.unpack_from("!IIIIBc", dati, dove)
        if passo < 18:
            return ""
        if dati[dove + 18:dove + passo].rstrip(b"\0") == b"versione.txt":
            pezzo = dati[inizio + posto:inizio + posto + compresso]
            return (zlib.decompress(pezzo) if zippato else pezzo).decode("ascii", "replace").strip()
        dove += passo
    return ""


def rimasta_indietro(scheda: dict, scritta: str, versione: str) -> bool:
    """La versione scritta accanto e' di un pacchetto di prima, e nessuno la cambiera' piu'?

    Il 27/12/2026 le firme di una versione sono arrivate cinque secondi prima di un Jack.exe piu' nuovo: accanto a lui e' rimasta la versione vecchia, e
    qui si aspettava per sempre. Vale solo se il pacchetto e' li' da un quarto d'ora (quanto puo' durare la pubblicazione) e viene dopo di quella."""
    try:
        da = time.time() - datetime.fromisoformat(str(scheda.get("updated_at") or "").replace("Z", "+00:00")).timestamp()
    except ValueError:
        return False
    if da < 15 * 60 or not _COMMIT.fullmatch(scritta):
        return False
    try:
        git("merge-base", "--is-ancestor", scritta, versione)
    except subprocess.CalledProcessError:
        return False
    return True


def firma_uno(privata, pubblicati: dict, nome: str, file_versione: str, cartella: Path) -> dict[str, Path] | None:
    """I file da pubblicare per questo pacchetto (la firma e la sua versione), o None se e' gia' firmato."""
    scheda = pubblicati.get(nome)
    if not scheda:
        raise NonFirmo("non e' pubblicato")
    # Solo le macchine di GitHub: un pacchetto messo li' a mano, anche con un accesso rubato, non si firma.
    if (scheda.get("uploader") or {}).get("login") != "github-actions[bot]":
        raise NonFirmo("non l'hanno pubblicato le macchine di GitHub")
    impronta = str(scheda.get("digest") or "").removeprefix("sha256:")
    scritta = scarica(pubblicati[file_versione]["browser_download_url"]).decode("ascii", "replace").strip() \
        if file_versione in pubblicati else ""
    if nome + ".firma" in pubblicati and scritta:
        try:
            firma = base64.b64decode(scarica(pubblicati[nome + ".firma"]["browser_download_url"]))
            privata.public_key().verify(firma, f"jack-aggiornamento|{scritta}|{impronta}".encode())
            return None
        except (InvalidSignature, ValueError):
            pass  # la firma di un pacchetto di prima: si rifa'
    file = cartella / nome
    if nome.endswith(".AppImage"):
        # Quasi 200 MB l'uno: qui bastano la coda e l'impronta che ne ha fatto GitHub. Prima di pubblicare la firma pubblica-aggiornamenti-firmati.yml lo
        # prende tutto e lo ricontrolla, e lo stesso fa ogni PC prima di installarlo.
        dati, pesa = coda(scheda), int(scheda["size"])
        if not re.fullmatch(r"[0-9a-f]{64}", impronta) or pesa < 20_000_000:
            raise NonFirmo("non e' un programma")
    else:
        dati = scarica(scheda["browser_download_url"])
        pesa = len(dati)
        if hashlib.sha256(dati).hexdigest() != impronta:
            raise NonFirmo("quello scaricato non e' quello pubblicato (forse GitHub lo sta cambiando adesso): riprova")
        file.write_bytes(dati)
    if nome.endswith(".exe") and (dati[:2] != b"MZ" or len(dati) < 5_000_000):
        raise NonFirmo("non e' un programma")
    versione = versione_dentro(nome, dati, file)
    if not _COMMIT.fullmatch(versione):
        raise NonFirmo("dentro non c'e' scritto di che versione e'")
    if scritta and scritta != versione and not rimasta_indietro(scheda, scritta, versione):
        raise NonFirmo("GitHub sta ancora pubblicando la versione nuova: riprova tra poco")
    try:
        git("merge-base", "--is-ancestor", versione, "refs/remotes/origin/main")
    except subprocess.CalledProcessError:
        raise NonFirmo(f"e' compilato da {versione[:12]}, che non e' in main") from None
    frase = messaggio(versione, file) if file.is_file() else f"jack-aggiornamento|{versione}|{impronta}".encode()
    (cartella / (nome + ".firma")).write_bytes(base64.b64encode(privata.sign(frase)))
    (cartella / file_versione).write_bytes(versione.encode())
    print(f"{nome}: firmata la versione {versione[:12]} ({pesa // 1024} KB)")
    return {x: cartella / x for x in (nome + ".firma", file_versione)}


def main() -> int:
    privata = serialization.load_pem_private_key(apri(CHIAVE), password=None)
    if base64.b64encode(privata.public_key().public_bytes_raw()).decode() != chiave_dei_pc():
        sys.exit("La chiave in Jack-chiavi non e' quella che i Jack installati si aspettano: mi fermo.")
    git("fetch", "-q", "origin")
    rilasci = {r: pubblicati_in(r) for r in dict.fromkeys(r for r, _, _ in PACCHETTI)}
    pronti: dict[str, Path] = {}
    saltati = 0
    with tempfile.TemporaryDirectory(prefix="jack_firme_") as t:
        for rilascio, nome, file_versione in PACCHETTI:
            try:
                files = firma_uno(privata, rilasci[rilascio], nome, file_versione, Path(t))
            except (NonFirmo, httpx.HTTPError) as exc:   # 404: GitHub sta ancora caricando quel pacchetto. Gli altri si firmano lo stesso
                print(f"{nome}: non lo firmo, {exc if isinstance(exc, NonFirmo) else 'GitHub non me lo da ancora: riprova tra un minuto'}.")
                saltati += 1
                continue
            if files is None:
                print(f"{nome}: gia' firmato.")
            pronti.update(files or {})
        if pronti and "--prova" not in sys.argv:
            commit = spingi(RAMO, {FLUSSO: RADICE / FLUSSO, **pronti}, "Firme degli aggiornamenti di Jack per Windows, Mac e Linux", Path(t))
            print(f"Spinte sul ramo {RAMO}: {commit}. GitHub ricontrolla le firme e le pubblica.")
    return 1 if saltati else 0


if __name__ == "__main__":
    raise SystemExit(main())
