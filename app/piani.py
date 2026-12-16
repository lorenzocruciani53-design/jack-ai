"""Piani di Jack (Gratis, Plus, Pro, Max) e funzioni che ciascuno sblocca.

Finche' i pagamenti non ci sono, il piano di ognuno e' quello salvato nel suo profilo (colonna
`piano` della tabella users, vuota = Gratis) oppure quello assegnato a mano con la variabile
d'ambiente PIANI_ASSEGNATI, ad esempio «lorenzo:max,amico:plus» (utile per il proprietario e
per chi prova in anteprima). Quando arriveranno i pagamenti, il webhook aggiornera' la colonna.
Il Jack personale sul PC del proprietario (JACK_PERSONALE=1, lo mette app_jack.py) ha tutto acceso.
"""
from __future__ import annotations

import os

from . import users

ORDINE = ("gratis", "plus", "pro", "max")
NOMI = {"gratis": "Gratis", "plus": "Plus", "pro": "Pro", "max": "Max"}

# Funzione -> piano piu' basso che la comprende.
FUNZIONI = {
    "jack_code": "plus",
}


def _assegnati() -> dict[str, str]:
    piani: dict[str, str] = {}
    for pezzo in os.environ.get("PIANI_ASSEGNATI", "").split(","):
        nome, _, piano = pezzo.strip().partition(":")
        piano = piano.strip().lower()
        if nome.strip() and piano in ORDINE:
            piani[nome.strip().lower()] = piano
    return piani


def piano_di(username: str) -> str:
    if not username:
        return "gratis"
    if os.environ.get("JACK_PERSONALE") == "1":
        return "max"
    assegnato = _assegnati().get(username.lower())
    if assegnato:
        return assegnato
    try:
        profilo = users.ottieni_utente(username) or {}
    except Exception:  # noqa: BLE001 - database irraggiungibile: si resta prudenti
        return "gratis"
    piano = str(profilo.get("piano") or "gratis").lower()
    return piano if piano in ORDINE else "gratis"


def ammette(username: str, funzione: str) -> bool:
    minimo = FUNZIONI.get(funzione)
    if minimo is None:
        return True
    return ORDINE.index(piano_di(username)) >= ORDINE.index(minimo)


def messaggio_blocco(funzione: str) -> str:
    minimo = NOMI[FUNZIONI.get(funzione, "plus")]
    if funzione == "jack_code":
        return f"Jack Code è compreso dal piano {minimo} in su."
    return f"Questa funzione è compresa dal piano {minimo} in su."
