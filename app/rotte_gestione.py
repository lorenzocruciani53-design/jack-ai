"""Le segnalazioni di chi usa Jack (Assistenza › Scrivici): restano salvate e arrivano per email a chi gestisce Jack."""
from __future__ import annotations

import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import assistenza, config, email_limiti, email_sender, segnalazioni, users
from .web_comune import _corpo_json, _require_user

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
