from __future__ import annotations

import bcrypt
from fastapi import Request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import config, users

COOKIE_NAME = "jack_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 giorni


class LoginError(Exception):
    pass


def _serializer() -> URLSafeTimedSerializer:
    if not config.SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY non impostata: genera una stringa casuale lunga e mettila "
            "nella variabile d'ambiente SECRET_KEY."
        )
    return URLSafeTimedSerializer(config.SECRET_KEY, salt="jack-auth")


def _hash_sviluppatore(username: str) -> str | None:
    """Se lo username è uno dei 2 sviluppatori fissi (variabili d'ambiente), ritorna
    il suo hash della password, altrimenti None."""
    if config.ADMIN1_USERNAME and username == config.ADMIN1_USERNAME:
        return config.ADMIN1_PASSWORD_HASH
    if config.ADMIN2_USERNAME and username == config.ADMIN2_USERNAME:
        return config.ADMIN2_PASSWORD_HASH
    return None


def is_sviluppatore(username: str) -> bool:
    return _hash_sviluppatore(username) is not None


def verifica_password_sviluppatore(username: str, password: str) -> bool:
    """Usata per il passaggio di riconferma prima di un'azione sensibile (gestione
    account): richiede che lo username sia uno dei 2 sviluppatori."""
    hash_ = _hash_sviluppatore(username)
    if not hash_:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hash_.encode("utf-8"))
    except ValueError:
        return False


def verifica_login(username: str, password: str) -> str:
    """Verifica le credenziali. Ritorna il ruolo ('sviluppatore' o 'utente') se sono
    corrette, altrimenti solleva LoginError con un messaggio da mostrare."""
    hash_sviluppatore = _hash_sviluppatore(username)
    if hash_sviluppatore:
        try:
            if bcrypt.checkpw(password.encode("utf-8"), hash_sviluppatore.encode("utf-8")):
                return "sviluppatore"
        except ValueError:
            pass
        raise LoginError("Credenziali non valide.")

    utente = users.ottieni_utente(username)
    if not utente:
        raise LoginError("Credenziali non valide.")
    if users.e_bloccato(utente):
        if utente.get("bloccato_fino"):
            fino = str(utente["bloccato_fino"]).replace("T", " ")[:16]
            raise LoginError(f"Account bloccato fino al {fino}.")
        raise LoginError("Account bloccato.")
    if not utente.get("password_hash") or not users.verifica_password(username, password):
        raise LoginError("Credenziali non valide.")
    return "utente"


def create_session_token(username: str, ruolo: str) -> str:
    return _serializer().dumps({"u": username, "r": ruolo})


def read_session(token: str) -> dict | None:
    try:
        return _serializer().loads(token, max_age=COOKIE_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None


def get_session(request: Request) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    return read_session(token)


def get_current_user(request: Request) -> str | None:
    sessione = get_session(request)
    return sessione.get("u") if sessione else None


def get_current_role(request: Request) -> str | None:
    sessione = get_session(request)
    return sessione.get("r") if sessione else None
