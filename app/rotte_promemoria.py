"""Lavori in corso e promemoria."""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import collegamento_pc, lavori, piani, promemoria
from .web_comune import _require_user

router = APIRouter()


# --- Preferenze, memoria e dati personali (Impostazioni) -----------------------------

@router.get("/api/lavori")
def api_lavori(request: Request):
    """I lavori in sottofondo di chi e' collegato: in corso e finiti nelle ultime 24 ore."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"lavori": lavori.elenco(user)}


@router.post("/api/lavori/{lid}/ferma")
def api_ferma_lavoro(lid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not lavori.ferma(user, lid):
        return JSONResponse({"error": "lavoro non trovato o già finito"}, status_code=404)
    return {"ok": True}


@router.post("/api/lavori/{lid}/finisci")
async def api_finisci_lavoro(lid: str, request: Request):
    """«Finiscilo adesso»: un lavoro fermo perche' e' finito il limite riparte subito, col credito (static/limite.js)."""
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    esito = await lavori.finisci_adesso(user, lid[:20])
    return esito if esito["ok"] else JSONResponse({"error": "", **esito}, status_code=409)


@router.get("/api/promemoria/futuri")
def api_promemoria_futuri(request: Request):
    """Promemoria ancora da suonare: l'app del telefono li mette nella sua sveglia."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    dovuti = {p["id"] for p in promemoria.dovuti(user)}
    return {"promemoria": [{"id": p["id"], "testo": promemoria.testo_chiaro(p), "quando": p["quando"]}
                           for p in promemoria.elenca(user) if p["id"] not in dovuti and not promemoria.da_eseguire(p)]}


@router.get("/api/promemoria")
def api_promemoria_elenco(request: Request):
    """Promemoria e attività programmate ancora da fare, per Impostazioni > Notifiche."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    elenco = []
    for p in sorted(promemoria.elenca(user), key=lambda x: x["quando"]):
        ogni = promemoria.ripetizione(p)
        compito = promemoria.da_eseguire(p)
        testo = compito or p["testo"].removeprefix(promemoria._PREFISSI.get(ogni, ""))
        elenco.append({"id": p["id"], "testo": testo, "quando": p["quando"], "ripeti": ogni, "attivita": bool(compito)})
    return {"promemoria": elenco}


@router.delete("/api/promemoria/{pid}")
def api_promemoria_elimina(pid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not promemoria.elimina(user, pid):
        return JSONResponse({"error": "Promemoria non trovato."}, status_code=404)
    return {"ok": True}


@router.get("/api/promemoria/dovuti")
def api_promemoria_dovuti(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    # Il telefono chiede anche se c'e' un computer che aspetta «Avviare la connessione?» (un giro solo per due cose).
    pc = []
    if request.query_params.get("pc") and piani.ammette(user, "jack_code"):
        pc = [x for x in collegamento_pc.proposte(user) if not x["rimandata"]][:1]
    return {"promemoria": [{"id": p["id"], "testo": promemoria.testo_chiaro(p)} for p in promemoria.dovuti(user)], "pc": pc}


@router.post("/api/promemoria/{pid}/visto")
def api_promemoria_visto(pid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    for p in promemoria.dovuti(user):
        if str(p["id"]) == pid:
            promemoria.completa(p)
    return {"ok": True}
