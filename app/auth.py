from __future__ import annotations

import math
import time

from fastapi import Request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import config, dispositivi, porta, tentativi, users

COOKIE_NAME = "jack_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # un anno, rinnovato a ogni apertura


class LoginError(Exception):
    pass


def _serializer() -> URLSafeTimedSerializer:
    if not config.SECRET_KEY:
        raise RuntimeError(
            "SECRET_KEY non impostata: genera una stringa casuale lunga e mettila "
            "nella variabile d'ambiente SECRET_KEY."
        )
    return URLSafeTimedSerializer(config.SECRET_KEY, salt="jack-auth")


# --- Protezione dai tentativi ripetuti (indovinare la password) ---
# Si blocca per coppia (indirizzo, utente) dopo 5 errori e per singolo indirizzo dopo 15, per 15 minuti.
# «indirizzo» qui e' sempre l'impronta dell'IP (web_comune.impronta_indirizzo), mai l'IP in chiaro.
# Il registro resta anche dopo un riavvio del server (tentativi.py): prima ogni aggiornamento lo azzerava.
_FINESTRA_FALLITI = 15 * 60
_MAX_PER_UTENTE = 5
_MAX_PER_INDIRIZZO = 15
# "indirizzo|utente" (o "indirizzo|*") -> orari degli errori. Passati i 15 minuti non servono piu': non restano nel database.
_FALLITI = tentativi.Registro("login", tenuta=_FINESTRA_FALLITI)


def _chiave(indirizzo: str, username: str) -> str:
    return f"{indirizzo}|{username}"


def _recenti(chiave: str) -> list[float]:
    return tentativi.recenti(_FALLITI, chiave, _FINESTRA_FALLITI)


def secondi_di_blocco(indirizzo: str, username: str) -> int:
    """0 se puo' provare, altrimenti quanti secondi deve aspettare."""
    for chiave, massimo in ((_chiave(indirizzo, username.lower()), _MAX_PER_UTENTE), (_chiave(indirizzo, "*"), _MAX_PER_INDIRIZZO)):
        v = _recenti(chiave)
        if len(v) >= massimo:
            return max(1, int(_FINESTRA_FALLITI - (time.time() - v[0])))
    return 0


def rete_bloccata(indirizzo: str) -> int:
    """Come secondi_di_blocco, ma guarda solo gli errori di tutta la rete (qualunque account): si sa subito, senza
    cercare prima l'account nel database."""
    v = _recenti(_chiave(indirizzo, "*"))
    return max(1, int(_FINESTRA_FALLITI - (time.time() - v[0]))) if len(v) >= _MAX_PER_INDIRIZZO else 0


def registra_fallimento(indirizzo: str, username: str) -> None:
    ora = time.time()
    for chiave in (_chiave(indirizzo, username.lower()), _chiave(indirizzo, "*")):
        tentativi.aggiungi(_FALLITI, chiave, ora)
    if len(_FALLITI) > 5000:  # evita che la memoria cresca all'infinito
        for k in list(_FALLITI)[:2500]:
            _recenti(k)


def azzera_fallimenti(indirizzo: str, username: str) -> None:
    _FALLITI.pop(_chiave(indirizzo, username.lower()), None)


def verifica_login(username: str, password: str) -> None:
    """Controlla le credenziali contro il database. Se sono sbagliate (o l'account e'
    stato bloccato dal database) solleva LoginError con un messaggio da mostrare."""
    utente = users.ottieni_utente(username)
    if not utente:
        raise LoginError("Credenziali non valide.")
    if users.e_bloccato(utente):
        raise LoginError("Account sospeso. Scrivi all'assistenza per sapere perché.")
    if not users.verifica_password(username, password):
        raise LoginError("Credenziali non valide.")


def adesso_dopo() -> float:
    """L'ora per un accesso che nasce adesso, mai un attimo prima di quella vera: subito dopo «chiudi tutte» sembrava di quelli chiusi."""
    return math.floor(time.time() * 1000 + 1) / 1000


def create_session_token(username: str, sid: str | None = None, entrato: float | None = None, nuovo: bool = False) -> str:
    # "s" distingue un dispositivo dall'altro, per poterlo scollegare. "t" e' l'ora precisa: quella della firma e' al
    # secondo, e chi entrava nello stesso secondo in cui si chiudevano le sessioni (account appena nato) restava fuori.
    # "e" e' quando si e' entrati davvero (password, Google, Apple): resta uguale quando l'accesso si rinnova.
    # "n": 1 con la sola password, da un dispositivo mai visto; per i PC serve il «Sì, sono io» (sono_io.py, che legge anche lo 0).
    adesso = adesso_dopo()
    return _serializer().dumps({"u": username, "s": sid or dispositivi.nuovo_id(), "t": adesso,
                                "e": adesso if entrato is None else entrato, "n": int(bool(nuovo))})


def scritta(token: str) -> dict:
    """Quello che c'e' scritto in un accesso firmato da Jack, valido o no adesso ({} se la firma non e' nostra). Non dice se vale: per
    quello c'e' read_session."""
    try:
        sessione, firmata = _serializer().loads(token, return_timestamp=True)
    except BadSignature:
        return {}
    return {"t": firmata.timestamp(), **sessione} if isinstance(sessione, dict) else {}


def entrato_da_poco(request: Request, secondi: int = 15 * 60) -> bool:
    """L'accesso di questo dispositivo e' recente? Per le azioni delicate di chi non ha una password (solo Google o
    Apple): una sessione rubata, vecchia, non basta."""
    sessione = read_session(request.cookies.get(COOKIE_NAME, "")) or {}
    return time.time() - float(sessione.get("e") or 0) <= secondi


def read_session(token: str) -> dict | None:
    try:
        sessione, firmata = _serializer().loads(token, max_age=COOKIE_MAX_AGE, return_timestamp=True)
    except (BadSignature, SignatureExpired):
        return None
    if dispositivi.nome_eliminato(sessione.get("u", "")):  # account eliminato: le sessioni degli altri dispositivi non valgono
        return None
    if sessione.get("s") and dispositivi.revocato(sessione.get("u", ""), sessione["s"]):
        return None
    if dispositivi.chiusa(sessione.get("u", ""), float(sessione.get("t") or firmata.timestamp()), sessione.get("s")):  # password cambiata, sospeso o scollegato
        return None
    if users.bloccato_da_poco(sessione.get("u", ""), per_entrare=True):  # bloccato anche a mano nel database: fuori da ogni dispositivo
        return None
    if not porta.puo_entrare(sessione.get("u", "")):  # Jack non e' ancora aperto: entra solo chi lo gestisce
        return None
    return {"t": firmata.timestamp(), **sessione}  # i piu' vecchi non avevano l'ora scritta dentro: vale quella della firma


def controllo_in_memoria(token: str, margine: float = 2.0) -> bool:
    """read_session(token) adesso (e per i prossimi `margine` secondi) risponderebbe senza leggere il database?
    Vero anche per un gettone non valido: read_session lo scarta subito, senza database."""
    try:
        sessione = _serializer().loads(token, max_age=COOKIE_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return True
    username = sessione.get("u", "")
    return (dispositivi.controlli_in_memoria(username, bool(sessione.get("s")), margine)
            and users.bloccato_in_memoria(username, margine) and porta.in_memoria(username, margine))


def get_session(request: Request) -> dict | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    return read_session(token)


def get_current_user(request: Request) -> str | None:
    sessione = get_session(request)
    return sessione.get("u") if sessione else None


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
