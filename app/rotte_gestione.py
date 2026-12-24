"""Segnalazioni e gestione utenti (solo per chi amministra)."""
from __future__ import annotations

import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import accesso_esterno, assistenza, config, email_limiti, email_sender, gestione, pagamenti, registro_ai, segnalazioni, sentinella, users
from .web_comune import _NON_GESTORE, _corpo_json, _gestore, _require_user

router = APIRouter()


@router.post("/api/segnalazioni")
async def api_segnalazione(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    try:
        riga = await asyncio.to_thread(segnalazioni.invia, user, str(body.get("tipo") or ""), str(body.get("testo") or ""),
                                       str(body.get("dove") or ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    # Arriva anche per email a chi gestisce Jack, con lo stato dell'account (per capire subito il problema).
    if config.SEGNALAZIONI_EMAIL and email_sender.servizio_configurato():
        profilo = await asyncio.to_thread(users.ottieni_utente, user) or {}
        stato = await asyncio.to_thread(assistenza.riassunto_per_email, user)
        oggetto, corpo = segnalazioni.email_html(riga, profilo.get("email") or "", stato,
                                                 str(body.get("conversazione") or "")[:segnalazioni.MAX_CONVERSAZIONE])

        async def via() -> None:
            with email_limiti.posto("segnalazione", config.SEGNALAZIONI_EMAIL, user):
                await email_sender.invia_email(config.SEGNALAZIONI_EMAIL, oggetto, corpo)
        email_sender.in_sottofondo(via())
    return {"ok": True}


@router.get("/api/gestione/panoramica")
async def api_gestione_panoramica(request: Request):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    servizi, numeri, soldi = await asyncio.gather(asyncio.to_thread(gestione.servizi), asyncio.to_thread(gestione.numeri),
                                                  pagamenti.incassi())
    return {"servizi": servizi, "numeri": {**numeri, **soldi}}


@router.get("/api/gestione/servizi-ai")
async def api_gestione_servizi_ai(request: Request):
    """Quali servizi di AI rispondono, quanti errori, tempi medi e token (da quando il server e' partito)."""
    if not _gestore(request):
        return JSONResponse(_NON_GESTORE, status_code=403)
    return registro_ai.riepilogo()


@router.get("/api/gestione/controlli")
async def api_gestione_controlli(request: Request):
    """La sentinella (app/sentinella.py): lo stato di ogni controllo, gli ultimi problemi e dove arrivano gli avvisi."""
    if not _gestore(request):
        return JSONResponse(_NON_GESTORE, status_code=403)
    return sentinella.riepilogo()


@router.get("/api/gestione/utenti")
async def api_gestione_utenti(request: Request, q: str = ""):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    return {"utenti": await asyncio.to_thread(gestione.cerca, q)}


@router.get("/api/gestione/utenti/{username}")
async def api_gestione_scheda(request: Request, username: str):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    scheda = await asyncio.to_thread(gestione.scheda, username)
    if not scheda:
        return JSONResponse({"error": "Utente non trovato."}, status_code=404)
    return scheda


@router.post("/api/gestione/utenti/{username}/azione")
async def api_gestione_azione(request: Request, username: str):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    body = await _corpo_json(request)
    try:
        esito = await gestione.agisci(chi, username, str(body.get("azione") or ""), accesso_esterno.indirizzo_base(request),
                                      piano=str(body.get("piano") or ""), pagina=str(body.get("pagina") or "")[:100])
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except email_sender.EmailError as exc:
        return JSONResponse({"error": f"Email non partita: {exc}"}, status_code=502)
    return {"esito": esito}


@router.get("/api/gestione/segnalazioni")
async def api_gestione_segnalazioni(request: Request, tipo: str = ""):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    return {"segnalazioni": await asyncio.to_thread(gestione.segnalazioni_con_lette, chi, tipo)}


@router.post("/api/gestione/segnalazioni/{sid}")
async def api_gestione_segnalazione_letta(request: Request, sid: str):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    body = await _corpo_json(request)
    await asyncio.to_thread(gestione.segna_letta, chi, sid[:64], bool(body.get("letta", True)))
    return {"ok": True}
