"""Trasloco del server (21/12/2026): da Render negli USA a Render a Francoforte, accanto al database.

Il server nuovo ha un indirizzo nuovo. Sul server VECCHIO si scrive JACK_TRASLOCO=<indirizzo nuovo> e da quel momento:
- chi apre una pagina di Jack dal browser (o da Jack.exe) passa al server nuovo, e li' entra una volta. Fino al 23/12 il suo
  accesso viaggiava nell'indirizzo, in un biglietto firmato: con quel link chiunque poteva far entrare un altro nel proprio
  account senza che se ne accorgesse. I server vecchi lo mandano ancora: il nuovo non lo guarda (main.py, /trasloco);
- l'app Android vecchia NON viene spostata (aprirebbe il browser): le pagine le prende qui, ma le chiamate /api/
  le passiamo noi al server nuovo (inoltra), cosi' vede il PC collegato li' (Jack Code) e le chat in corso;
  finche' non tocca «Aggiorna», e l'app nuova parla gia' col server nuovo;
- tutto il resto (API, PC collegati non ancora aggiornati, Alexa, Stripe, accessi con Google gia' avviati) continua
  a funzionare qui come prima: stesso database, niente si perde;
- i lavori a orario (promemoria, backup, Team...) girano solo sul server nuovo: due server li farebbero due volte.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

from fastapi import Request
from fastapi.responses import RedirectResponse, StreamingResponse

from . import config

NUOVO = os.environ.get("JACK_TRASLOCO", "").strip().rstrip("/")

# Pagine che restano qui: chiamate dei programmi, ritorni degli accessi esterni, file, Alexa.
_RESTANO = ("/api", "/ws", "/auth", "/alexa", "/connettori", "/scarica/", "/media", "/sw", "/manifest", "/static",
            "/salute", "/app/", "/logout", "/trasloco")


def attivo() -> bool:
    return NUOVO.startswith("https://")


def stesso_server() -> bool:
    """Un nome nuovo per questo stesso server (jack.space accanto all'indirizzo di Render): si spostano solo le pagine. Le
    chiamate non si passano a nessuno, e i lavori a orario restano qui."""
    return attivo() and NUOVO == config.SITE_URL.rstrip("/")


def _gia_arrivato(request: Request) -> bool:
    """La pagina e' gia' stata chiesta all'indirizzo nuovo: rimandarla li' sarebbe un giro senza fine."""
    return request.headers.get("host", "").split(":")[0].lower() == (urlparse(NUOVO).hostname or "")


def _app_android(request: Request) -> bool:
    ua = request.headers.get("user-agent", "")
    return "Android" in ua and "; wv)" in ua  # la WebView dell'app, non Chrome


def da_spostare(request: Request) -> bool:
    if not attivo() or request.method != "GET" or _gia_arrivato(request):
        return False
    percorso = request.url.path
    if any(percorso == p.rstrip("/") or percorso.startswith(p) for p in _RESTANO):
        return False
    if "text/html" not in request.headers.get("accept", ""):
        return False
    return not _app_android(request)


def rinvio(request: Request) -> RedirectResponse:
    return RedirectResponse(NUOVO + request.url.path + (f"?{request.url.query}" if request.url.query else ""), status_code=302)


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
    return attivo() and not stesso_server() and not _gia_arrivato(request) and request.url.path.startswith("/api/")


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
