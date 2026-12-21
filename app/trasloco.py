"""Trasloco del server (21/12/2026): da Render negli USA a Render a Francoforte, accanto al database.

Il server nuovo ha un indirizzo nuovo. Sul server VECCHIO si scrive JACK_TRASLOCO=<indirizzo nuovo> e da quel momento:
- chi apre una pagina di Jack dal browser (o da Jack.exe) passa al server nuovo, gia' dentro: il suo accesso
  viaggia con lui in un biglietto firmato che vale 2 minuti e una volta sola (serve la stessa SECRET_KEY sui due server);
- l'app Android vecchia NON viene spostata (aprirebbe il browser): continua qui finche' non tocca «Aggiorna»,
  e l'app nuova parla gia' col server nuovo;
- tutto il resto (API, PC collegati non ancora aggiornati, Alexa, Stripe, accessi con Google gia' avviati) continua
  a funzionare qui come prima: stesso database, niente si perde;
- i lavori a orario (promemoria, backup, Team...) girano solo sul server nuovo: due server li farebbero due volte.
"""

from __future__ import annotations

import os
import threading
import time
from urllib.parse import urlencode

from fastapi import Request
from fastapi.responses import RedirectResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import config

NUOVO = os.environ.get("JACK_TRASLOCO", "").strip().rstrip("/")
VALIDITA = 120  # secondi del biglietto

# Pagine che restano qui: chiamate dei programmi, ritorni degli accessi esterni, file, Alexa.
_RESTANO = ("/api", "/ws", "/auth", "/alexa", "/connettori", "/scarica/", "/media", "/sw", "/manifest", "/static",
            "/salute", "/app/", "/logout", "/trasloco")


def attivo() -> bool:
    return NUOVO.startswith("https://")


def _firma() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt="jack-trasloco")


def _app_android(request: Request) -> bool:
    ua = request.headers.get("user-agent", "")
    return "Android" in ua and "; wv)" in ua  # la WebView dell'app, non Chrome


def da_spostare(request: Request) -> bool:
    if not attivo() or request.method != "GET":
        return False
    percorso = request.url.path
    if any(percorso == p.rstrip("/") or percorso.startswith(p) for p in _RESTANO):
        return False
    if "text/html" not in request.headers.get("accept", ""):
        return False
    return not _app_android(request)


def rinvio(request: Request) -> RedirectResponse:
    from . import auth

    vai = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    sessione = request.cookies.get(auth.COOKIE_NAME)
    if sessione:  # lo controlla il server nuovo (qui sarebbero letture del database a ogni pagina)
        dove = f"{NUOVO}/trasloco?" + urlencode({"t": _firma().dumps(sessione), "vai": vai})
    else:
        dove = NUOVO + vai
    return RedirectResponse(dove, status_code=302)


_USATI: dict[str, float] = {}
_guardia = threading.Lock()


def leggi_biglietto(biglietto: str) -> str | None:
    """Il cookie d'accesso portato dal server vecchio, se il biglietto e' buono e non e' gia' stato usato."""
    try:
        sessione = _firma().loads(biglietto, max_age=VALIDITA)
    except (BadSignature, SignatureExpired):
        return None
    adesso = time.time()
    with _guardia:
        for vecchio in [b for b, quando in _USATI.items() if adesso - quando > VALIDITA]:
            del _USATI[vecchio]
        if biglietto in _USATI:
            return None
        _USATI[biglietto] = adesso
    return sessione if isinstance(sessione, str) else None


def percorso_sicuro(vai: str) -> str:
    """Solo un percorso di Jack: mai un altro sito (//altro.it, https://...)."""
    if not vai.startswith("/") or vai.startswith("//") or "\\" in vai:
        return "/chat"
    return vai
