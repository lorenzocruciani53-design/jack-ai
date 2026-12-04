from __future__ import annotations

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


def is_sviluppatore(username: str) -> bool:
    utente = users.ottieni_utente(username)
    return bool(utente and users.e_sviluppatore(utente))


def verifica_password_sviluppatore(username: str, password: str) -> bool:
    """Usata per il passaggio di riconferma prima di un'azione sensibile (gestione
    account): richiede che lo username sia uno dei 2 sviluppatori."""
    utente = users.ottieni_utente(username)
    if not utente or not users.e_sviluppatore(utente):
        return False
    return users.verifica_password(username, password)


def verifica_login(username: str, password: str) -> str:
    """Verifica le credenziali contro il database (sia sviluppatori che utenti: vedi
    users.semina_sviluppatore per come i 2 sviluppatori ci arrivano). Ritorna il ruolo
    ('sviluppatore' o 'utente') se sono corrette, altrimenti solleva LoginError con un
    messaggio da mostrare."""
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
    return utente["ruolo"]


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


# --- Sblocco con PIN delle chat/progetti protetti -------------------------------
# Un cookie firmato separato dalla sessione: dice "questo browser ha inserito il PIN
# di <utente> da poco". Scade da solo dopo PIN_VALIDITA secondi.
PIN_COOKIE = "jack_pin"
PIN_VALIDITA = 60 * 30  # 30 minuti


def _pin_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(config.SECRET_KEY, salt="jack-pin")


def crea_token_pin(username: str) -> str:
    return _pin_serializer().dumps({"u": username})


def pin_sbloccato(request: Request, username: str) -> bool:
    token = request.cookies.get(PIN_COOKIE)
    if not token:
        return False
    try:
        dati = _pin_serializer().loads(token, max_age=PIN_VALIDITA)
    except (BadSignature, SignatureExpired):
        return False
    return dati.get("u") == username
