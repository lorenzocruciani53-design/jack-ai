"""Skill Alexa: collegamento dell'account e richieste."""
from __future__ import annotations

import asyncio
import time
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import alexa
from .web_comune import _PAGINA_PROTETTA, _indirizzo_client, _require_user

router = APIRouter()


def _pagina_alexa(errore: str, stato: int = 400) -> HTMLResponse:
    return HTMLResponse(alexa.pagina_consenso("", "", "", "", errore), status_code=stato, headers=_PAGINA_PROTETTA)


@router.get("/alexa/collega")
async def alexa_collega(request: Request, client_id: str = "", redirect_uri: str = "", state: str = "",
                        response_type: str = ""):
    """L'app Alexa apre questa pagina per collegare l'account (OAuth: Jack fa da fornitore)."""
    try:
        alexa.controlla_richiesta(client_id, redirect_uri, response_type)
    except alexa.ErroreAlexa as exc:
        return _pagina_alexa(str(exc))
    user = _require_user(request)
    if not user:  # prima si entra in Jack, poi /chat riporta qui
        resp = RedirectResponse("/", status_code=303)
        resp.set_cookie(alexa.COOKIE_DOPO, alexa.ricorda_richiesta(request.url.query), max_age=alexa.DURATA_PAGINA,
                        httponly=True, samesite="lax")
        return resp
    return HTMLResponse(alexa.pagina_consenso(user, user, redirect_uri, state), headers=_PAGINA_PROTETTA)


@router.post("/alexa/collega")
async def alexa_collega_scelta(request: Request, redirect_uri: str = Form(""), state: str = Form(""),
                               firma: str = Form(""), scelta: str = Form("")):
    user = _require_user(request)
    if not user or not alexa.ritorno_valido(redirect_uri) or not alexa.modulo_valido(firma, user, redirect_uri, state):
        return _pagina_alexa("La pagina è scaduta: ricomincia dall'app Alexa.")
    if scelta != "si":
        return RedirectResponse(alexa.ritorno_con(redirect_uri, error="access_denied", state=state), status_code=303)
    try:
        codice_alexa = alexa.nuovo_codice(user, redirect_uri)
    except alexa.ErroreAlexa as exc:
        return _pagina_alexa(str(exc), 503)
    return RedirectResponse(alexa.ritorno_con(redirect_uri, code=codice_alexa, state=state), status_code=303)


@router.post("/alexa/token")
async def alexa_token(request: Request):
    """Amazon scambia il codice (o il gettone di rinnovo) con i gettoni di Jack."""
    ip = _indirizzo_client(request)
    if alexa.troppi_tentativi(ip):
        return JSONResponse({"error": "slow_down"}, status_code=429)
    modulo_ricevuto = await request.form()
    campo = lambda nome: str(modulo_ricevuto.get(nome) or "")  # noqa: E731
    client_id, client_secret = alexa.cliente_da(request.headers.get("authorization", ""), campo("client_id"),
                                                campo("client_secret"))
    if not alexa.cliente_valido(client_id, client_secret):
        alexa.segna_sbagliato(ip)
        return JSONResponse({"error": "invalid_client"}, status_code=401)
    try:
        gettoni = await asyncio.to_thread(alexa.scambia, campo("grant_type"), campo("code"), campo("redirect_uri"),
                                          campo("refresh_token"))
    except alexa.ErroreGettone as exc:
        return JSONResponse({"error": exc.args[0], "error_description": exc.args[1]}, status_code=400,
                            headers={"Cache-Control": "no-store"})
    return JSONResponse(gettoni, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


@router.post("/alexa")
async def alexa_skill(request: Request):
    """Le richieste della skill: firmate da Amazon, controllate prima di tutto."""
    arrivo = time.monotonic()
    corpo = await request.body()
    if len(corpo) > 200_000:
        return JSONResponse({"error": "troppo grande"}, status_code=413)
    try:
        dati = await alexa.verifica(corpo, request.headers)
    except alexa.ErroreAlexa:
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    return JSONResponse(await alexa.gestisci(dati, arrivo))


@router.delete("/api/alexa")
async def api_alexa_scollega(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    await asyncio.to_thread(alexa.scollega, user)
    return {"ok": True}
