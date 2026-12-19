"""Connettori: collegare e scollegare le app (Gmail, Drive, ...)."""
from __future__ import annotations

import asyncio
import html
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import accesso_esterno, alexa, config, connettori
from .web_comune import _corpo_json, _require_user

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
        stato_alexa = {"attiva": alexa.attivo(), "collegata": False, "dal": ""}
    return JSONResponse({"catalogo": connettori.catalogo(), "collegati": collegati,
                         "in_attesa": connettori.in_attesa(user), "esito": connettori.prendi_esito(user),
                         "alexa": stato_alexa},
                        headers={"Cache-Control": "no-store"})


@router.post("/api/connettori/inizia")
async def api_connettori_inizia(request: Request):
    """Dove mandare la persona per dire «Consenti» (POST: un sito esterno non puo' avviarlo al posto suo)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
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


@router.get("/connettori/ritorno")
async def connettori_ritorno(request: Request, code: str = "", state: str = "", error: str = ""):
    user = _require_user(request) or ""
    esito = await connettori.completa(user, state, code, error)
    if user:  # stesso browser di Jack: si torna in chat e le Impostazioni dicono com'e' andata
        connettori.segna_esito(user, esito)
        return RedirectResponse("/chat?connettori=1", status_code=303)
    return HTMLResponse(_pagina_codice_connettore(esito, "Android" in request.headers.get("user-agent", "")),
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


def _pagina_codice_connettore(esito: dict, android: bool) -> str:
    """Fine del collegamento in un browser senza Jack (l'app Android apre l'accesso in Chrome): il codice
    da scrivere nell'app. Solo chi ha avviato il collegamento, dentro il suo account, puo' usarlo."""
    from urllib.parse import quote

    if esito["esito"] != "codice":
        corpo = f'<h1>Non collegato</h1><p>{html.escape(esito.get("messaggio", "Riprova da Jack."))}</p>'
    else:
        codice = esito["codice"]
        nome = html.escape(esito.get("nome") or "L'app")
        account = html.escape(esito.get("account") or "")
        apri = (f'<a class="btn" href="intent://connettori?codice={codice}#Intent;scheme=com.lorenzocruciani.jack;'
                f'S.browser_fallback_url={quote(config.SITE_URL + "/chat", safe="")};end">Torna su Jack</a>' if android else "")
        corpo = (f'<h1>Ultimo passo</h1><p>{nome}{" (" + account + ")" if account else ""} è pronto. Per sicurezza '
                 f'scrivi questo codice in Jack, in <b>Impostazioni › Connettori</b>:</p>'
                 f'<div class="codice">{codice[:3]} {codice[3:]}</div>{apri}'
                 '<p class="nota">Vale 10 minuti. Se non hai chiesto tu di collegare un\'app a Jack, chiudi questa pagina.</p>')
    return ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><title>Jack</title><meta name="robots" content="noindex"><style>'
            'body{font-family:system-ui,sans-serif;background:#f7f7f8;color:#1f2328;margin:0;display:grid;place-items:center;'
            'min-height:100vh;padding:24px;box-sizing:border-box}main{max-width:380px;text-align:center}'
            'h1{font-size:22px;margin:0 0 12px}p{line-height:1.5;color:#4b5058}.codice{font-size:40px;font-weight:700;'
            'letter-spacing:.12em;margin:22px 0;font-variant-numeric:tabular-nums}.btn{display:inline-block;background:#1f2328;'
            'color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600}.nota{font-size:13px;'
            'margin-top:22px}@media(prefers-color-scheme:dark){body{background:#16171a;color:#eceef1}p{color:#a9adb5}'
            '.btn{background:#eceef1;color:#16171a}}</style></head><body><main>' + corpo + '</main></body></html>')


@router.post("/api/connettori/codice")
async def api_connettori_codice(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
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
