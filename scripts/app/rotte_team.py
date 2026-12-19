"""Jack Team: la pagina /team e le sue API (vedi app/team.py)."""
from __future__ import annotations

import asyncio
import json
import re

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from . import team, team_catalogo, team_schede
from .web_comune import _corpo_json, _pagina, _require_user

router = APIRouter()


def _non_autenticato():
    return JSONResponse({"error": "non autenticato"}, status_code=401)


@router.get("/team", response_class=HTMLResponse)
def pagina_team(request: Request):
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    from .rotte_accesso import _rinnova_accesso
    return _rinnova_accesso(request, _pagina("team.html"))


@router.get("/api/team")
def api_team(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    return {"team": team.vista(user)}


@router.get("/api/team/catalogo")
def api_catalogo(request: Request):
    """Settori e moduli per l'avvio guidato e per «Aggiungi un modulo» (uguale per tutti: si tiene in cache)."""
    if not _require_user(request):
        return _non_autenticato()
    dati = {"settori": team_catalogo.settori_per_pagina(), "moduli": team_catalogo.moduli_per_pagina(),
            "sempre": list(team_catalogo.SEMPRE), "giorni_prova": team.GIORNI_PROVA}
    return JSONResponse(dati, headers={"Cache-Control": "private, max-age=3600"})


@router.post("/api/team")
async def api_team_azione(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione = str(body.get("azione") or "")
    try:
        if azione == "crea":
            moduli = body.get("moduli")
            await asyncio.to_thread(team.crea, user, str(body.get("nome") or ""), str(body.get("tipo") or ""),
                                    str(body.get("settore") or ""), body.get("azienda") or {},
                                    [str(m) for m in moduli] if isinstance(moduli, list) else None,
                                    str(body.get("descrizione") or ""))
        elif azione == "proponi_moduli":
            return {"moduli": team.proponi_moduli(str(body.get("descrizione") or ""))}
        elif azione == "impostazioni":
            await asyncio.to_thread(team.imposta, user, body.get("impostazioni") or {})
        elif azione == "moduli":
            await asyncio.to_thread(team.cambia_moduli, user, list(body.get("accendi") or []),
                                    list(body.get("spegni") or []))
        elif azione == "permesso":
            await asyncio.to_thread(team.cambia_permesso, user, str(body.get("persona") or ""),
                                    str(body.get("modulo") or ""), str(body.get("livello") or ""))
        elif azione == "ruolo":
            await asyncio.to_thread(team.cambia_ruolo, user, str(body.get("persona") or ""), str(body.get("ruolo") or ""))
        elif azione == "profilo":
            await asyncio.to_thread(team.cambia_profilo, user, str(body.get("testo") or ""))
        elif azione == "azienda":
            await asyncio.to_thread(team.cambia_azienda, user, body.get("azienda") or {})
        elif azione == "ricorda":
            await asyncio.to_thread(team.ricorda, user, str(body.get("testo") or ""))
        elif azione == "dimentica":
            await asyncio.to_thread(team.dimentica, user, str(body.get("id") or ""))
        else:
            return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"team": await asyncio.to_thread(team.vista, user)}


@router.post("/api/team/logo")
async def api_logo(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = await request.body()
    try:
        await asyncio.to_thread(team.metti_logo, user, dati)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"ok": True}


@router.get("/api/team/logo")
def api_vedi_logo(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = team.logo(team.di(user))
    if not dati:
        return Response(status_code=404)
    return Response(dati, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=300"})


# --- schede dei moduli (app/team_schede.py) ----------------------------------------------------------------------
def _errore(exc: ValueError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@router.get("/api/team/schede/{modulo}")
def api_schede(request: Request, modulo: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return {"schede": team_schede.schede_del_modulo(user, modulo)}
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/righe/{modulo}/{scheda}")
def api_righe(request: Request, modulo: str, scheda: str, cerca: str = "", da: int = 0, limite: int = 200, id: str = ""):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        if id:
            return {"riga": team_schede.leggi_riga(user, modulo, scheda, id)}
        return team_schede.elenca(user, modulo, scheda, cerca, None, da, limite)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/scelte")
def api_scelte(request: Request, rif: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return {"scelte": team_schede.scelte_rif(user, rif)}
    except ValueError as exc:
        return _errore(exc)


@router.post("/api/team/righe/{modulo}/{scheda}")
async def api_righe_azione(request: Request, modulo: str, scheda: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione, rid = str(body.get("azione") or ""), str(body.get("id") or "")
    valori = body.get("valori") if isinstance(body.get("valori"), dict) else {}
    try:
        if azione == "aggiungi":
            return {"riga": await asyncio.to_thread(team_schede.aggiungi, user, modulo, scheda, valori)}
        if azione == "modifica":
            return {"riga": await asyncio.to_thread(team_schede.modifica, user, modulo, scheda, rid, valori)}
        if azione == "elimina":
            await asyncio.to_thread(team_schede.elimina, user, modulo, scheda, rid)
            return {"ok": True}
        if azione == "fatto":
            return {"riga": await asyncio.to_thread(team_schede.segna_fatto, user, modulo, scheda, rid, str(body.get("quando") or ""))}
        if azione == "procedura":
            return {"riga": await asyncio.to_thread(team_schede.spunta_procedura, user, modulo, scheda, rid,
                                                    str(body.get("procedura") or ""), int(body.get("passo") or 0),
                                                    bool(body.get("fatto")))}
        if azione == "registro":
            return {"registro": await asyncio.to_thread(team_schede.registro, user, modulo, scheda, rid)}
    except ValueError as exc:
        return _errore(exc)
    return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)


@router.post("/api/team/importa/{modulo}/{scheda}")
async def api_importa(request: Request, modulo: str, scheda: str, nome: str = "", abbinamento: str = ""):
    """Senza abbinamento: l'anteprima (colonne, esempi, abbinamento proposto). Con: importa davvero."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = await request.body()
    if len(dati) > 20 * 1024 * 1024:
        return JSONResponse({"error": "File troppo grande (massimo 20 MB)."}, status_code=400)
    try:
        if not abbinamento:
            return await asyncio.to_thread(team_schede.anteprima_import, user, modulo, scheda, dati, nome)
        return await asyncio.to_thread(team_schede.importa, user, modulo, scheda, dati, json.loads(abbinamento), nome)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/esporta/{modulo}/{scheda}")
async def api_esporta(request: Request, modulo: str, scheda: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        dati = await asyncio.to_thread(team_schede.esporta, user, modulo, scheda)
    except ValueError as exc:
        return _errore(exc)
    nome = re.sub(r"[^A-Za-z0-9_-]", "_", f"{modulo}_{scheda}") + ".xlsx"
    return Response(dati, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.post("/api/team/file")
async def api_file(request: Request, tipo: str = "foto"):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return {"id": await asyncio.to_thread(team_schede.salva_file, user, await request.body(), tipo)}
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/file/{mid}")
def api_vedi_file(request: Request, mid: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    trovato = team_schede.leggi_file(user, mid)
    if not trovato:
        return Response(status_code=404)
    return Response(trovato[1], media_type=trovato[0], headers={"Cache-Control": "private, max-age=31536000, immutable"})


@router.get("/api/team/oggi")
def api_oggi(request: Request):
    """Le scadenze vicine dei moduli che la persona vede (per «Oggi»)."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    t = team.di(user)
    if not t:
        return {"scadenze": []}
    return {"scadenze": team_schede.scadenze(t, giorni=7, username=user)[:60]}
