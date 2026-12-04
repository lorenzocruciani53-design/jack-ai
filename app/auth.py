from __future__ import annotations

import bcrypt
from fastapi import Request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import config

COOKIE_NAME = "jack_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 giorni


def _serializer() -> URLSafeTimedSerializer:
    if not config.SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY non impostata: genera una stringa casuale lunga e mettila "
            "nella variabile d'ambiente SECRET_KEY."
        )
    return URLSafeTimedSerializer(config.SECRET_KEY, salt="jack-auth")


def _accounts() -> dict[str, str]:
    accounts = {}
    if config.ADMIN1_USERNAME and config.ADMIN1_PASSWORD_HASH:
        accounts[config.ADMIN1_USERNAME] = config.ADMIN1_PASSWORD_HASH
    if config.ADMIN2_USERNAME and config.ADMIN2_PASSWORD_HASH:
        accounts[config.ADMIN2_USERNAME] = config.ADMIN2_PASSWORD_HASH
    return accounts


def verify_credentials(username: str, password: str) -> bool:
    accounts = _accounts()
    password_hash = accounts.get(username)
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_session_token(username: str) -> str:
    return _serializer().dumps({"u": username})


def read_session_token(token: str) -> str | None:
    try:
        data = _serializer().loads(token, max_age=COOKIE_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    return data.get("u")


def get_current_user(request: Request) -> str | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    return read_session_token(token)
