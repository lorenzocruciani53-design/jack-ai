"""PIN delle chat e dei progetti bloccati."""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from . import auth, conferme, users
from .rotte_accesso import _TENTATIVI_PIN, _codice_email, _controlla_password, _pin_errato, _pin_in_pausa
from .rotte_conversazioni import _elenco_chat
from .web_comune import _corpo_json, _require_user

router = APIRouter()


def _pin_valido(pin: str) -> bool:
    return pin.isdigit() and 4 <= len(pin) <= 8


@router.post("/api/pin/imposta")
async def api_pin_imposta(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuovo = str(body.get("pin") or "")
    if not _pin_valido(nuovo):
        return JSONResponse({"error": "Il PIN deve essere di 4-8 cifre."}, status_code=400)
    if users.ha_pin(user):
        attesa = _pin_in_pausa(user)
        if attesa:
            return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
        if not await run_in_threadpool(users.verifica_pin, user, str(body.get("attuale") or "")):
            _pin_errato(user)
            return JSONResponse({"error": "PIN attuale errato."}, status_code=401)
        _TENTATIVI_PIN.pop(user, None)
    await run_in_threadpool(users.imposta_pin, user, nuovo)
    risposta = JSONResponse({"ok": True})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@router.post("/api/pin/dimenticato")
async def api_pin_dimenticato(request: Request):
    """PIN dimenticato: se ne sceglie uno nuovo con la password dell'account e il codice mandato all'email."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuovo = str(body.get("pin") or "")
    if not _pin_valido(nuovo):
        return JSONResponse({"error": "Il PIN deve essere di 4-8 cifre."}, status_code=400)
    if not users.ha_pin(user):
        return JSONResponse({"error": "Non hai ancora un PIN: lo imposti in Privacy e sicurezza."}, status_code=400)
    profilo = await run_in_threadpool(users.ottieni_utente, user) or {}
    if not users.ha_password(profilo) and not conferme.serve(user):
        return JSONResponse({"error": "Per scegliere un PIN nuovo serve una password o un'email confermata: crea prima una password in Account."},
                            status_code=400)
    errore = _controlla_password(user, body.get("password") or "", request)
    if errore:
        return errore
    errore = await _codice_email(user, "pin", body.get("codice"))
    if errore:
        return errore
    await run_in_threadpool(users.imposta_pin, user, nuovo)
    _TENTATIVI_PIN.pop(user, None)
    risposta = JSONResponse({"ok": True})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@router.post("/api/pin/sblocca")
async def api_pin_sblocca(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not users.ha_pin(user):
        return JSONResponse({"error": "Nessun PIN impostato."}, status_code=400)
    attesa = _pin_in_pausa(user)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    body = await _corpo_json(request)
    # bcrypt è lento apposta: in un thread a parte, così il server non si blocca intanto.
    if not await run_in_threadpool(users.verifica_pin, user, str(body.get("pin") or "")):
        _pin_errato(user)
        return JSONResponse({"error": "PIN errato."}, status_code=401)
    _TENTATIVI_PIN.pop(user, None)
    # L'elenco sbloccato viaggia già nella risposta: il telefono non deve fare un altro giro.
    risposta = JSONResponse({"ok": True, "elenco": await run_in_threadpool(_elenco_chat, user, True)})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@router.post("/api/pin/blocca")
def api_pin_blocca(request: Request):
    """Richiude subito tutto ciò che è protetto (senza aspettare la scadenza)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    risposta = JSONResponse({"ok": True})
    risposta.delete_cookie(auth.PIN_COOKIE)
    return risposta
