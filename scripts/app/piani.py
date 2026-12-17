"""Piani di Jack (Gratis, Plus, Pro, Max) e funzioni che ciascuno sblocca.

Finche' i pagamenti non ci sono, il piano di ognuno e' quello salvato nel suo profilo (colonna
`piano` della tabella users, vuota = Gratis) oppure quello assegnato a mano con la variabile
d'ambiente PIANI_ASSEGNATI, ad esempio «lorenzo:max,amico:plus» (utile per il proprietario e
per chi prova in anteprima). Quando arriveranno i pagamenti, il webhook aggiornera' la colonna.
Il Jack personale sul PC del proprietario (JACK_PERSONALE=1, lo mette app_jack.py) ha tutto acceso.

Sviluppatori e amministratori: gli sviluppatori di Jack (SVILUPPATORI, per nome utente) e chi e'
nella variabile AMMINISTRATORI (nomi utente o email, separati da virgola) hanno tutto, come il piano
Max, senza pagare: Jack Code compreso.
Prova gratuita: ogni account riceve Plus per GIORNI_PROVA giorni, da solo, la prima volta che usa
Jack (anche gli account creati prima di questa regola), una volta sola. Alla fine o si abbona o
resta su Gratis.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from . import preferenze, users

GIORNI_PROVA = 7
PIANO_PROVA = "plus"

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


# Chi ha creato Jack: Lorenzo Cruciani e Gianluca Neroni (i loro nomi utente).
SVILUPPATORI = frozenset({"lorenzo.cruciani", "gianluca.neroni"})


def _amministratori() -> set[str]:
    return set(SVILUPPATORI) | {x.strip().lower() for x in os.environ.get("AMMINISTRATORI", "").split(",") if x.strip()}


def _profilo(username: str) -> dict | None:
    try:
        return users.ottieni_utente(username) or {}
    except Exception:  # noqa: BLE001 - database irraggiungibile: si resta prudenti
        return None


def amministratore(username: str, profilo: dict | None = None) -> bool:
    if not username:
        return False
    if os.environ.get("JACK_PERSONALE") == "1":
        return True
    admin = _amministratori()
    if username.lower() in admin:
        return True
    profilo = _profilo(username) if profilo is None else profilo
    return str((profilo or {}).get("email") or "").lower() in admin


def prova(username: str) -> dict | None:
    """La prova gratuita salvata ({'piano', 'fino'}), anche se gia' finita. None se mai iniziata."""
    try:
        return preferenze.interni(username).get("_prova") or None
    except Exception:  # noqa: BLE001
        return None


def _in_corso(p: dict | None) -> bool:
    try:
        return bool(p) and datetime.fromisoformat(p["fino"]) > datetime.now(timezone.utc)
    except (KeyError, TypeError, ValueError):
        return False


def prova_attiva(username: str) -> dict | None:
    p = prova(username)
    return p if _in_corso(p) else None


def _nuova_prova() -> dict:
    adesso = datetime.now(timezone.utc)
    return {"piano": PIANO_PROVA, "fino": (adesso + timedelta(days=GIORNI_PROVA)).isoformat(),
            "iniziata": adesso.isoformat()}


def _prova_automatica(username: str) -> dict | None:
    """La prova salvata; se l'account non l'ha mai avuta, la fa partire adesso (una volta sola).
    None se il database non risponde: meglio Gratis per un momento che una prova regalata due volte."""
    try:
        salvata = preferenze.interni(username).get("_prova")
    except Exception:  # noqa: BLE001
        return None
    if salvata:
        return salvata
    esito: dict = {}

    def metti(dati: dict) -> None:
        # Si ricontrolla dentro la serratura: due richieste insieme non fanno partire due prove.
        if not dati.get("_prova"):
            dati["_prova"] = _nuova_prova()
        esito["prova"] = dati["_prova"]

    try:
        preferenze.aggiorna_interni(username, metti)
    except Exception:  # noqa: BLE001
        return None
    return esito.get("prova")


def avvia_prova(username: str) -> dict:
    """Inizia la prova di Plus. ValueError (messaggio per l'utente) se non si puo'."""
    if prova(username):
        raise ValueError("Hai già usato la prova gratuita.")
    if ORDINE.index(piano_di(username)) >= ORDINE.index(PIANO_PROVA):
        raise ValueError("Hai già tutto quello che la prova comprende.")
    dati = _nuova_prova()
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_prova", dati))
    return dati


def piano_di(username: str) -> str:
    if not username:
        return "gratis"
    if os.environ.get("JACK_PERSONALE") == "1":
        return "max"
    assegnato = _assegnati().get(username.lower())
    if assegnato:
        return assegnato
    profilo = _profilo(username)
    if profilo is None:
        return "gratis"
    if amministratore(username, profilo):
        return "max"
    piano = str(profilo.get("piano") or "gratis").lower()
    piano = piano if piano in ORDINE else "gratis"
    # Solo per un account vero (profilo trovato): niente prove per nomi che non esistono.
    if piano == "gratis" and profilo:
        p = _prova_automatica(username)
        if _in_corso(p) and p.get("piano") in ORDINE:
            return p["piano"]
    return piano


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
