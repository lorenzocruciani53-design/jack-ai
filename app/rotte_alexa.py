"""Skill Alexa: collegamento dell'account e richieste."""
from __future__ import annotations

import asyncio
import html
import json
import time
from urllib.parse import urlencode
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import accesso_esterno, alexa, auth, conferme, config, sono_io, users
from .rotte_accesso import _controlla_password
from .web_comune import _indirizzo_client, _require_user, pagina_piccola

router = APIRouter()


def _pagina_alexa(errore: str, stato: int = 400) -> HTMLResponse:
    return pagina_piccola("Non collegato", f'<p class="a-sotto">{html.escape(errore)}</p>', stato)


def _rientra_con(user: str) -> str:
    """Chi e' nato con Google o Apple non ha una password da riscrivere: rientra da li'. '' = la password ce l'ha."""
    profilo = users.ottieni_utente(user) or {}
    return "" if users.ha_password(profilo) else "google" if profilo.get("google_sub") else "apple" if profilo.get("apple_sub") else ""


async def _consenso(request: Request, user: str, redirect_uri: str, state: str, stato: int = 200, sbagliata: str = "") -> HTMLResponse:
    """«Collegare Alexa a Jack?». Se manca qualcosa (la password, il «Sì, sono io») lo dice qui, col modulo ancora da premere: prima
    restava una pagina senza niente da toccare, e dall'app Alexa si ricominciava da capo."""
    vecchio = not auth.entrato_da_poco(request)
    rientra = await asyncio.to_thread(_rientra_con, user) if vecchio else ""
    risposta = pagina_piccola("Collegare Alexa a Jack?", alexa.modulo_consenso(user, redirect_uri, state, vecchio, sbagliata, rientra),
                              stato, con="/static/connettori/alexa.svg", esce=True)  # dopo «Consenti» si torna da Amazon
    if rientra:
        _torna_qui(risposta, urlencode({"client_id": config.ALEXA_CLIENT_ID, "redirect_uri": redirect_uri, "state": state,
                                        "response_type": "code"}))
    return risposta


def _torna_qui(risposta, query: str) -> None:
    """Dopo l'accesso /chat riporta a questa pagina."""
    risposta.set_cookie(alexa.COOKIE_DOPO, alexa.ricorda_richiesta(query), max_age=alexa.DURATA_PAGINA, httponly=True, samesite="lax")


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
        _torna_qui(resp, request.url.query)
        return resp
    return await _consenso(request, user, redirect_uri, state)


@router.post("/alexa/collega")
async def alexa_collega_scelta(request: Request, redirect_uri: str = Form(""), state: str = Form(""),
                               firma: str = Form(""), scelta: str = Form(""), password: str = Form("")):
    user = await asyncio.to_thread(_require_user, request)
    if not user or not alexa.ritorno_valido(redirect_uri) or not alexa.modulo_valido(firma, user, redirect_uri, state):
        return _pagina_alexa("La pagina è scaduta: ricomincia dall'app Alexa.")
    if scelta != "si":
        return RedirectResponse(alexa.ritorno_con(redirect_uri, error="access_denied", state=state), status_code=303)
    if not auth.entrato_da_poco(request):
        errore = await asyncio.to_thread(_controlla_password, user, password, request)
        if errore:
            return await _consenso(request, user, redirect_uri, state, errore.status_code, json.loads(errore.body)["error"])
    if no := await sono_io.manca():  # dalla voce si comandano anche i PC
        return await _consenso(request, user, redirect_uri, state, 403, no)
    try:
        codice_alexa = alexa.nuovo_codice(user, redirect_uri)
    except alexa.ErroreAlexa as exc:
        return _pagina_alexa(str(exc), 503)
    conferme.avvisa(user, "collegato", accesso_esterno.indirizzo_base(request), dettaglio="Alexa")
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
