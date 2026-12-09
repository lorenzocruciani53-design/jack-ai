"""Configurazione guidata di Jack per l'uso sul proprio PC.

Fa le domande necessarie e scrive il file .env (chiave di sessione casuale, il tuo
account, la chiave del modello AI). Si lancia da solo la prima volta con avvia_jack.bat,
oppure a mano: python scripts/configura.py
"""
from __future__ import annotations

import getpass
import secrets
import sys
from pathlib import Path

import bcrypt

RADICE = Path(__file__).resolve().parent.parent
ENV = RADICE / ".env"


def chiedi(testo: str, obbligatorio: bool = True) -> str:
    while True:
        valore = input(testo).strip()
        if valore or not obbligatorio:
            return valore
        print("  Serve un valore.")


def chiedi_nascosto(testo: str, obbligatorio: bool = True) -> str:
    while True:
        valore = getpass.getpass(testo).strip()
        if valore or not obbligatorio:
            return valore
        print("  Serve un valore.")


def chiedi_password() -> str:
    print("  (mentre scrivi non vedrai nulla: e' normale)")
    while True:
        p1 = chiedi_nascosto("  Password: ")
        if len(p1) < 4:
            print("  Almeno 4 caratteri.")
            continue
        p2 = chiedi_nascosto("  Ripetila: ")
        if p1 == p2:
            return p1
        print("  Le due password non coincidono, riprova.")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def riga(chiave: str, valore: str) -> str:
    # Apici singoli: l'hash bcrypt contiene dei "$" che non vanno interpretati.
    return f"{chiave}='{valore}'"


def main() -> int:
    print("=" * 60)
    print(" Configurazione di Jack sul tuo PC")
    print("=" * 60)
    if ENV.exists():
        r = input("\nEsiste gia' una configurazione (.env). Rifarla da zero? [s/N] ").strip().lower()
        if r not in ("s", "si", "y", "yes"):
            print("Niente da fare, tengo quella esistente.")
            return 0

    print("\n1) Il tuo account")
    print("   Scegli un nome utente (senza spazi) e una password provvisoria:")
    print("   la prima volta che entri Jack ti chiedera' di sceglierne una nuova.")
    utente = chiedi("  Nome utente: ").replace(" ", "")
    password = chiedi_password()

    print("\n2) Chiave del modello AI (OpenRouter, gratis)")
    print("   Registrati su https://openrouter.ai, poi 'Keys' > 'Create Key' e copia la chiave")
    print("   (inizia con sk-or-). Incollala qui: non vedrai nulla mentre incolli, e' normale.")
    openrouter = chiedi_nascosto("  Chiave OpenRouter: ")

    print("\n3) Facoltativo (premi Invio per saltare)")
    groq = chiedi_nascosto("  Chiave Groq per i messaggi vocali (console.groq.com): ", obbligatorio=False)
    pollinations = chiedi_nascosto("  Chiave Pollinations per immagini senza logo: ", obbligatorio=False)

    righe = [
        "# Creato da scripts/configura.py. Non condividere questo file: contiene le tue chiavi.",
        riga("SECRET_KEY", secrets.token_hex(32)),
        riga("ADMIN1_USERNAME", utente),
        riga("ADMIN1_PASSWORD_HASH", hash_password(password)),
        riga("OPENROUTER_API_KEY", openrouter),
        riga("SITE_URL", "http://127.0.0.1:8000"),
        "SITE_NAME=Jack",
        "# Salva account, chat e memoria in dati_locali/ cosi' restano dopo la chiusura.",
        "DATI_LOCALI=1",
    ]
    if groq:
        righe.append(riga("GROQ_API_KEY", groq))
    if pollinations:
        righe.append(riga("POLLINATIONS_API_KEY", pollinations))
    ENV.write_text("\n".join(righe) + "\n", encoding="utf-8")
    try:
        ENV.chmod(0o600)
    except OSError:
        pass

    print("\nFatto! Configurazione salvata in .env")
    print(f"Entrerai con il nome utente '{utente}' e la password appena scelta.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nInterrotto: nessuna configurazione salvata.")
        sys.exit(1)
