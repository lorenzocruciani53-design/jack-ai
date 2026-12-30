"""Prova gratuita e pagamenti Stripe."""
from __future__ import annotations

import json
import os
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import avvisami, pagamenti, piani
from .web_comune import _corpo_json, _require_user

router = APIRouter()


@router.post("/api/prova")
def api_avvia_prova(request: Request):
    """Prova gratuita di Plus, una volta per account."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = piani.avvia_prova(user)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"prova": dati, "piano": piani.piano_di(user)}


@router.post("/api/avvisami-plus")
def api_avvisami_plus(request: Request):
    """«Avvisami quando apre Plus»: un'email sola, quel giorno (avvisami.py)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    avvisami.chiedi(user)
    return {"ok": True}


async def _pagamento(request: Request, fare):
    """Le richieste di Impostazioni › Piano che passano da Stripe: utente, corpo JSON e errori per l'utente."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    try:
        return await fare(user, corpo if isinstance(corpo, dict) else {})
    except pagamenti.PagamentoError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@router.post("/api/pagamenti/crediti")
async def api_compra_crediti(request: Request):
    """Pagina di pagamento Stripe per ricaricare il credito: {"pacchetto": 0} o {"euro": 15} (il prezzo lo decide il server)."""
    async def fare(user, corpo):
        return {"url": await pagamenti.crea_pagamento(user, corpo, str(request.base_url))}
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/piano")
async def api_scegli_piano(request: Request):
    """Abbonarsi a {"piano"}, o passarci se l'abbonamento c'e' gia': {"url"} da aprire o {"fatto", "testo"}."""
    async def fare(user, corpo):
        return await pagamenti.scegli_piano(user, str(corpo.get("piano") or ""), str(request.base_url),
                                            consenso=corpo.get("consenso") is True, annuale=corpo.get("annuale") is True)
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/recesso")
async def api_recesso(request: Request):
    """«Recedi dal contratto qui» (art. 54-bis del Codice del consumo): {"contratto", "nome", "email"}. Chiude il
    contratto, rimborsa la parte non usata e manda la ricevuta con data e ora."""
    async def fare(user, corpo):
        return await pagamenti.recedi(user, str(corpo.get("contratto") or ""), str(corpo.get("nome") or ""),
                                      str(corpo.get("email") or ""), str(request.base_url))
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/disdici")
async def api_disdici(request: Request):
    """Disdice l'abbonamento (resta fino alla fine del mese pagato); {"riattiva": true} lo riattiva."""
    async def fare(user, corpo):
        return await pagamenti.disdici(user, corpo.get("riattiva") is True)
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/periodo")
async def api_periodo(request: Request):
    """Lo stesso piano pagato ogni anno ({"annuale": true}, da subito) o ogni mese (dalla fine dell'anno pagato)."""
    async def fare(user, corpo):
        return await pagamenti.cambia_periodo(user, corpo.get("annuale") is True)
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/portale")
async def api_portale_pagamenti(request: Request):
    """«Carta e fatture»: indirizzo del portale clienti di Stripe."""
    async def fare(user, corpo):
        return {"url": await pagamenti.portale(user, str(request.base_url))}
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/ricarica")
async def api_ricarica_automatica(request: Request):
    """Scelte della ricarica automatica {attiva, euro, soglia, tetto}: {"ricarica"} o {"url"} per salvare la carta."""
    async def fare(user, corpo):
        return await pagamenti.imposta_ricarica(user, corpo, str(request.base_url))
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/sincronizza")
async def api_sincronizza_pagamenti(request: Request):
    """Ritorno dal portale di Stripe: rilegge abbonamento e carta."""
    async def fare(user, corpo):
        return await pagamenti.sincronizza(user)
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/pagati")
async def api_pagati(request: Request):
    """Per Impostazioni › Credito: tutti i pagamenti dall'inizio, con le ricevute."""
    async def fare(user, _corpo):
        return {"pagati": await pagamenti.pagati(user)}
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/conferma")
async def api_conferma_pagamento(request: Request):
    """Al ritorno da una pagina di Stripe: chiede a Stripe com'e' andata (crediti, abbonamento o carta)."""
    async def fare(user, corpo):
        return await pagamenti.conferma(user, str(corpo.get("sessione") or ""))
    return await _pagamento(request, fare)


@router.post("/api/pagamenti/stripe")
async def api_avviso_stripe(request: Request):
    """Webhook di Stripe: firmato col segreto STRIPE_WEBHOOK_SECRET, altrimenti si ignora. Se qualcosa non va
    (es. Stripe non risponde mentre Jack rilegge l'abbonamento) si risponde con un errore: Stripe lo rimanda."""
    corpo = await request.body()
    if not pagamenti.firma_valida(corpo, request.headers.get("stripe-signature", ""), os.environ.get("STRIPE_WEBHOOK_SECRET", "")):
        return JSONResponse({"error": "firma non valida"}, status_code=400)
    try:
        evento = json.loads(corpo)
    except ValueError:
        return JSONResponse({"error": "non valido"}, status_code=400)
    try:
        await pagamenti.gestisci_evento(evento if isinstance(evento, dict) else {})
    except pagamenti.PagamentoError as exc:
        print(f"[pagamenti] avviso {evento.get('type')} da riprovare: {exc}")
        return JSONResponse({"error": "riprova"}, status_code=503)
    return {"ok": True}
