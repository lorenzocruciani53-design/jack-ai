"""Firma un pacchetto di Jack per l'aggiornamento da solo (lo usano le build su GitHub).

    python desktop/firma_aggiornamento.py <versione> <file> [<file>...]

Per ogni file scrive accanto <file>.firma: la firma Ed25519 di «jack-aggiornamento|<versione>|<sha256 del file>».
Jack.exe e Jack.app installano un aggiornamento solo se la firma e' buona con la chiave pubblica che hanno dentro
(desktop/jack_windows.py, CHIAVE_AGGIORNAMENTI): chi prendesse il controllo dei rilasci su GitHub non puo' mandare
un suo programma sui PC. La chiave privata sta nel segreto JACK_FIRMA_AGGIORNAMENTI del repo (il file PEM che e'
in C:\\Users\\Utente\\Jack-chiavi). Senza il segreto qui non si firma niente: lo fa dopo, sul PC di Lorenzo,
scripts/firma_aggiornamenti.py. Finche' non lo si lancia i PC restano alla versione che hanno.
"""
from __future__ import annotations

import base64
import hashlib
import os
import sys
from pathlib import Path


def messaggio(versione: str, file: Path) -> bytes:
    h = hashlib.sha256()
    with open(file, "rb") as f:
        for pezzo in iter(lambda: f.read(1 << 20), b""):
            h.update(pezzo)
    return f"jack-aggiornamento|{versione}|{h.hexdigest()}".encode()


def main() -> int:
    pem = os.environ.get("JACK_FIRMA_AGGIORNAMENTI", "").strip()
    if not pem:
        print("::warning::Manca il segreto JACK_FIRMA_AGGIORNAMENTI: pacchetti non firmati, i PC non si aggiornano.")
        return 0
    from cryptography.hazmat.primitives import serialization
    chiave = serialization.load_pem_private_key(pem.encode(), password=None)
    versione, files = sys.argv[1], [Path(x) for x in sys.argv[2:]]
    for file in files:
        firma = chiave.sign(messaggio(versione, file))
        Path(str(file) + ".firma").write_text(base64.b64encode(firma).decode(), encoding="ascii")
        print(f"firmato {file.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
