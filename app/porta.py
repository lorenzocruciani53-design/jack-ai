"""Chi puo' entrare in Jack finche' non e' aperto a tutti: solo chi lo gestisce (piani.amministratore). Gli altri no, da nessuna parte e con
nessun piano, neanche Gratis (Lorenzo, 2/1/2027).

Vale su ogni Jack online (config.SERVER_PUBBLICO); sul PC di qualcuno non cambia niente. Si apre insieme al sito: JACK_APERTO=1 sul server
(sito_chiuso.py). Gli account degli altri restano com'erano, coi loro dati: quando Jack apre rientrano.

Il controllo vero e' uno, in auth.read_session: li' passa ogni pagina e ogni app. Chi si fa riconoscere senza quel cookie lo chiede per conto
suo: il filo dei PC (rotte_code) e Alexa (alexa.chi_e). Il resto serve a non far nascere account e a dirlo bene (rotte_accesso, accesso_esterno)."""
from __future__ import annotations

import time

from . import config, piani, sito_chiuso, users

TENUTA = 300
_RICORDO: dict[str, tuple[float, bool]] = {}  # utente -> (fino a quando vale la risposta, puo' entrare?)


def chiusa() -> bool:
    return config.SERVER_PUBBLICO and not sito_chiuso.aperto()


def in_memoria(username: str, margine: float = 0.0) -> bool:
    """puo_entrare risponderebbe senza leggere il database (anche tra `margine` secondi)?"""
    return (not chiusa() or not username or username.lower() in piani._amministratori()
            or time.monotonic() + margine < _RICORDO.get(username, (0.0, False))[0])


def puo_entrare(username: str) -> bool:
    """A ogni richiesta. Chi gestisce Jack per nome utente entra senza leggere niente; per gli altri si guarda l'email al massimo ogni 5 minuti.
    Database fermo: vale l'ultima risposta, e se non ce n'e' una l'errore arriva a chi chiama (come in users.bloccato_da_poco)."""
    if not chiusa():
        return True
    if not username:
        return False
    if username.lower() in piani._amministratori():
        return True
    fino, puo = _RICORDO.get(username, (0.0, False))
    if time.monotonic() < fino:
        return puo
    try:
        puo = piani.amministratore(username, users.ottieni_utente(username) or {})
    except Exception:  # noqa: BLE001
        if username not in _RICORDO:
            raise
        return puo
    if len(_RICORDO) > 20000:
        _RICORDO.clear()
    _RICORDO[username] = (time.monotonic() + TENUTA, puo)
    return puo
