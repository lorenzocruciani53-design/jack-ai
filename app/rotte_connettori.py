"""Connettori: collegare e scollegare le app (Gmail, Drive, ...)."""
from __future__ import annotations

import asyncio
import html
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import accesso_esterno, alexa, config, connettori, mcp_client, play_store, sono_io
from .web_comune import _corpo_json, _require_user, pagina_piccola

router = APIRouter()


# --- Connettori: le app della persona (Impostazioni > Connettori, vedi app/connettori.py) -----------------
@router.get("/api/connettori")
async def api_connettori(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        collegati = await asyncio.to_thread(connettori.elenco, user)
    except Exception:
        return JSONResponse({"error": "Non riesco a leggere le app collegate: riprova tra poco."}, status_code=503)
    try:
        stato_alexa = await asyncio.to_thread(alexa.stato, user)
    except Exception:
        stato_alexa = {"attiva": alexa.attivo() and config.ALEXA_PUBBLICA, "collegata": False, "dal": ""}
    return JSONResponse({"catalogo": connettori.catalogo(), "collegati": collegati,
                         "in_attesa": connettori.in_attesa(user), "esito": connettori.prendi_esito(user),
                         "alexa": stato_alexa, "compresi": await asyncio.to_thread(connettori.compresi, user)},
                        headers={"Cache-Control": "no-store"})


@router.post("/api/connettori/inizia")
async def api_connettori_inizia(request: Request):
    """Dove mandare la persona per dire «Consenti» (POST: un sito esterno non puo' avviarlo al posto suo)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if no := await sono_io.manca():  # un'app collegata resta anche dopo che chi l'ha collegata e' stato mandato fuori
        return JSONResponse({"error": no}, status_code=403)
    if not await asyncio.to_thread(connettori.compresi, user):
        return JSONResponse({"error": connettori.DAL_PLUS, "piano": True}, status_code=403)
    corpo = await _corpo_json(request)
    servizio = str(corpo.get("servizio") or "")
    if servizio not in connettori.CATALOGO and servizio != connettori.PERSONALIZZATO:
        return JSONResponse({"error": "Servizio sconosciuto."}, status_code=404)
    ritorno = f"{accesso_esterno.indirizzo_base(request)}/connettori/ritorno"
    try:
        vai = await connettori.inizia(user, servizio, ritorno, str(corpo.get("url") or ""), str(corpo.get("rifai") or ""))
    except connettori.ErroreConnettore as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"vai": vai, "fatto": not vai}


@router.get(mcp_client.SCHEDA)
def connettori_scheda(request: Request):
    """La scheda pubblica di Jack, per i servizi che la leggono invece di registrarlo (vedi mcp_client.registra)."""
    return JSONResponse(mcp_client.scheda_cliente(f"{accesso_esterno.indirizzo_base(request)}/connettori/ritorno"),
                        headers={"Cache-Control": "public, max-age=3600"})


@router.get("/connettori/ritorno")
async def connettori_ritorno(request: Request, code: str = "", state: str = "", error: str = ""):
    user = _require_user(request) or ""
    esito = await connettori.completa(user, state, code, error)
    if user:  # stesso browser di Jack: si torna in chat e le Impostazioni dicono com'e' andata
        connettori.segna_esito(user, esito)
        return RedirectResponse("/chat?connettori=1", status_code=303)
    return _pagina_codice_connettore(esito, "Android" in request.headers.get("user-agent", ""))


def _pagina_codice_connettore(esito: dict, android: bool) -> HTMLResponse:
    """Fine del collegamento in un browser senza Jack (l'app Android apre l'accesso in Chrome): il codice
    da scrivere nell'app. Solo chi ha avviato il collegamento, dentro il suo account, puo' usarlo."""
    from urllib.parse import quote

    if esito["esito"] != "codice":
        return pagina_piccola("Non collegato", f'<p class="a-sotto">{html.escape(esito.get("messaggio", "Riprova da Jack."))}</p>')
    codice = esito["codice"]
    nome = html.escape(esito.get("nome") or "L'app")
    account = html.escape(esito.get("account") or "")
    apri = (f'<a class="a-primario" href="intent://connettori?codice={codice}#Intent;scheme={play_store.schema(bool(esito.get("negozio")))};'
            f'S.browser_fallback_url={quote(config.SITE_URL + "/chat", safe="")};end">Torna su Jack</a>' if android else "")
    return pagina_piccola("Ultimo passo", f'<p class="a-sotto">{nome}{" (" + account + ")" if account else ""} è pronto. Per sicurezza '
                          f'scrivi questo codice in Jack, in <b>Impostazioni › Connettori</b>:</p>'
                          f'<div class="a-codice">{codice[:3]} {codice[3:]}</div>{apri}'
                          '<p class="a-nota">Vale 10 minuti. Se non hai chiesto tu di collegare un\'app a Jack, chiudi questa pagina.</p>')


@router.post("/api/connettori/codice")
async def api_connettori_codice(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if no := await sono_io.manca():
        return JSONResponse({"error": no}, status_code=403)
    corpo = await _corpo_json(request)
    try:
        fatto = await connettori.conferma_codice(user, str(corpo.get("codice") or ""))
    except connettori.ErroreConnettore as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return fatto


@router.patch("/api/connettori/{cid}")
async def api_connettori_rinomina(request: Request, cid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    ok = await asyncio.to_thread(connettori.rinomina, user, cid, str(corpo.get("nome") or ""))
    return {"ok": ok} if ok else JSONResponse({"error": "Collegamento non trovato."}, status_code=404)


@router.delete("/api/connettori/{cid}")
async def api_connettori_scollega(request: Request, cid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok = await connettori.scollega(user, cid)
    return {"ok": ok} if ok else JSONResponse({"error": "Collegamento non trovato."}, status_code=404)
