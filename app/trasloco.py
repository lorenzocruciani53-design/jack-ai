"""Trasloco del server (21/12/2026): da Render negli USA a Render a Francoforte, accanto al database.

Il server nuovo ha un indirizzo nuovo. Sul server VECCHIO si scrive JACK_TRASLOCO=<indirizzo nuovo> e da quel momento:
- chi apre una pagina di Jack dal browser (o da Jack.exe) passa al server nuovo, gia' dentro: il suo accesso
  viaggia con lui in un biglietto firmato che vale 2 minuti e una volta sola (serve la stessa SECRET_KEY sui due server);
- l'app Android vecchia NON viene spostata (aprirebbe il browser): le pagine le prende qui, ma le chiamate /api/
  le passiamo noi al server nuovo (inoltra), cosi' vede il PC collegato li' (Jack Code) e le chat in corso;
  finche' non tocca «Aggiorna», e l'app nuova parla gia' col server nuovo;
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
from fastapi.responses import RedirectResponse, StreamingResponse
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


# ------------------------------------------------------------------ chiamate /api/ inoltrate al server nuovo

# Il PC collegato, le risposte in corso e lo Stop vivono nella memoria del server nuovo: dal vecchio non si vedrebbero.
_NON_PASSANO = {"host", "connection", "keep-alive", "transfer-encoding", "upgrade", "te", "trailer",
                "proxy-authorization", "proxy-connection", "content-length"}
_client: dict = {"c": None}


def da_inoltrare(request: Request) -> bool:
    return attivo() and request.url.path.startswith("/api/")


async def inoltra(request: Request):
    import httpx
    from starlette.background import BackgroundTask

    if _client["c"] is None:
        _client["c"] = httpx.AsyncClient(timeout=httpx.Timeout(30.0, read=None), follow_redirects=False)
    client: httpx.AsyncClient = _client["c"]
    intestazioni = [(k, v) for k, v in request.headers.items() if k.lower() not in _NON_PASSANO]
    if request.client:
        intestazioni.append(("x-jack-da", request.client.host))
    dove = NUOVO + request.url.path + (f"?{request.url.query}" if request.url.query else "")
    corpo = await request.body()
    try:
        r = await client.send(client.build_request(request.method, dove, headers=intestazioni, content=corpo),
                              stream=True)
    except httpx.HTTPError:
        from fastapi.responses import JSONResponse
        return JSONResponse({"error": "Jack online non risponde: riprova tra poco."}, status_code=502)
    risposta = StreamingResponse(r.aiter_raw(), status_code=r.status_code, background=BackgroundTask(r.aclose))
    risposta.raw_headers = [(k.encode("latin-1"), v.encode("latin-1")) for k, v in r.headers.multi_items()
                            if k.lower() not in _NON_PASSANO]
    if "content-length" in r.headers:
        risposta.raw_headers.append((b"content-length", r.headers["content-length"].encode()))
    return risposta
