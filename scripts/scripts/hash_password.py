"""Genera l'hash bcrypt di una password, da mettere in ADMIN1_PASSWORD_HASH
o ADMIN2_PASSWORD_HASH. Uso: python scripts/hash_password.py
(la password viene chiesta in modo nascosto, non va passata come argomento)."""
from __future__ import annotations

import getpass

import bcrypt

if __name__ == "__main__":
    password = getpass.getpass("Password da trasformare in hash: ")
    conferma = getpass.getpass("Ripeti la password: ")
    if password != conferma:
        raise SystemExit("Le due password non coincidono.")
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    print("\nHash da copiare nella variabile d'ambiente:\n")
    print(hashed.decode("utf-8"))
