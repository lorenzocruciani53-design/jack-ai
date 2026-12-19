"""Famiglia, lavagna, inviti, assistenza, profilo, preferenze, novita', manifest e service worker."""
from __future__ import annotations

import asyncio
import json
import sys
import time
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from . import accesso_esterno, ai_router, assistenza, backup, crediti, famiglia, inviti, lavagna, paesi, preferenze, users
from .web_comune import STATIC, _corpo_json, _impronta, _require_user

router = APIRouter()


# --- Famiglia (app/famiglia.py): liste in comune, invito con un link --------------------------------------
@router.get("/api/famiglia")
def api_famiglia(request: Request, codice: str = ""):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if codice:  # chi apre un invito: di che famiglia si tratta
        info = famiglia.anteprima(codice)
        return info or JSONResponse({"error": "Link non valido o famiglia che non c'è più."}, status_code=404)
    v = famiglia.vista(user)
    if v:
        v["link"] = famiglia.link_invito(accesso_esterno.indirizzo_base(request), user)
    return {"famiglia": v}


@router.post("/api/famiglia")
async def api_famiglia_azione(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    azione = str(body.get("azione") or "")
    try:
        if azione == "crea":
            await asyncio.to_thread(famiglia.crea, user, str(body.get("nome") or ""))
        elif azione == "entra":
            await asyncio.to_thread(famiglia.entra, user, str(body.get("codice") or ""))
        elif azione == "esci":
            await asyncio.to_thread(famiglia.esci, user)
        elif azione in ("aggiungi", "spunta", "togli", "svuota"):
            await asyncio.to_thread(famiglia.modifica, user, azione, str(body.get("lista") or "spesa"),
                                    body.get("voci"), body.get("ids"), str(body.get("quando") or ""))
        else:
            return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return api_famiglia(request)


@router.post("/api/lavagna/modifica")
async def api_lavagna_modifica(request: Request):
    """La lavagna: Jack cambia il pezzo scelto (o tutto) come chiesto. Usa 1 credito, come un messaggio."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    testo, richiesta = str(body.get("testo") or ""), str(body.get("richiesta") or "").strip()
    if not testo.strip() or not richiesta:
        return JSONResponse({"error": "Scrivi cosa cambiare."}, status_code=400)
    if len(testo) > lavagna.MAX_TESTO:
        return JSONResponse({"error": "Il testo è troppo lungo per cambiarlo tutto insieme: seleziona un pezzo."}, status_code=400)
    try:
        await asyncio.to_thread(crediti.prenota_messaggio, user)
    except crediti.Esauriti as exc:
        return JSONResponse({"error": str(exc)}, status_code=429)
    try:
        inizio, fine = int(body.get("inizio") or 0), int(body.get("fine") or 0)
    except (TypeError, ValueError):
        inizio = fine = 0
    nuovo = await lavagna.modifica(testo, inizio, fine, richiesta, bool(body.get("codice")), str(body.get("linguaggio") or "")[:30])
    if not nuovo.strip():
        return JSONResponse({"error": "Jack non è riuscito a rispondere adesso: riprova tra poco."}, status_code=503)
    return {"testo": nuovo}


@router.get("/api/invito")
async def api_invito(request: Request):
    """Il link personale per invitare un amico e quanti ne sono arrivati."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return await asyncio.to_thread(inviti.stato, accesso_esterno.indirizzo_base(request), user)


@router.get("/api/assistenza/controllo")
async def api_assistenza_controllo(request: Request):
    """Il controllo dell'account per Impostazioni › Assistenza: cosa non va e cosa conviene sistemare."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"problemi": await asyncio.to_thread(assistenza.controllo, user)}


@router.post("/api/assistenza/chiedi")
async def api_assistenza_chiedi(request: Request):
    """Una domanda scritta all'assistenza («Altro…»): risponde un modello gratuito, senza scalare crediti."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    domanda = str(body.get("domanda") or "").strip()
    if len(domanda) < 2:
        return JSONResponse({"error": "Scrivi la tua domanda."}, status_code=400)
    if not assistenza.puo_chiedere(user):
        return {"risposta": "", "azioni": [], "limite": True}
    storia = [m for m in (body.get("storia") or []) if isinstance(m, dict)][:20]
    bottoni = [b for b in (body.get("bottoni") or []) if isinstance(b, dict)][:60]
    try:
        return await assistenza.rispondi(user, domanda, storia, bottoni)
    except Exception as exc:  # noqa: BLE001 - la pagina ripiega sulle risposte pronte
        print(f"[assistenza] risposta non riuscita: {exc!r}", file=sys.stderr)
        return {"risposta": "", "azioni": []}


@router.post("/api/profilo/compila")
async def api_profilo_compila(request: Request):
    """Nome completo e «come chiamarti» ricavati dall'account. Non sovrascrive quello
    che hai scritto tu, a meno che non chieda di rifarlo."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    rifai = bool((await _corpo_json(request)).get("rifai"))
    prefs = preferenze.ottieni(user)
    mancanti = [k for k in ("nome_completo", "nome_preferito") if rifai or not prefs[k]]
    if mancanti:
        email = ((users.ottieni_utente(user) or {}).get("email") or "").split("@")[0]
        trovato = await ai_router.indovina_nome(user, email)
        nuovi = {k: trovato[k] for k in mancanti if trovato.get(k)}
        if nuovi:
            prefs, _ = preferenze.imposta(user, nuovi)
    return {"preferenze": prefs, "trovato": bool(prefs["nome_completo"] or prefs["nome_preferito"])}


@router.get("/api/preferenze")
def api_preferenze(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"preferenze": preferenze.ottieni(user), "predefinite": preferenze.PREDEFINITE,
            "backup_disponibile": backup.disponibile()}


# Chi torna dopo tanto (o entra la prima volta) non deve trovarsi un giro di 50 novità: vedi static/novita.js.
ASSENZA_NOVITA = 10 * 24 * 3600  # una settimana e mezza


@router.get("/api/novita")
async def api_novita(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    interni = await run_in_threadpool(preferenze.interni, user)
    viste = interni.get("_novita") or []
    ultima = interni.get("_ultima_visita")
    adesso = time.time()
    if isinstance(ultima, (int, float)):
        assente = adesso - ultima >= ASSENZA_NOVITA
    else:
        assente = not viste  # account nuovo: le «novità» di prima per lui non sono novità
    if not isinstance(ultima, (int, float)) or adesso - ultima > 3600:  # una scrittura all'ora al massimo
        await run_in_threadpool(preferenze.aggiorna_interni, user, lambda dati: dati.__setitem__("_ultima_visita", adesso))
    return {"viste": viste, "assente": assente}


@router.post("/api/novita")
async def api_novita_viste(request: Request):
    """Le novità già mostrate: restano sull'account, così non ricompaiono su un altro dispositivo."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuove = body.get("viste") if isinstance(body, dict) else None
    if not isinstance(nuove, list):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    nuove = [v for v in nuove[:100] if isinstance(v, str) and 0 < len(v) <= 40]

    def aggiorna(dati: dict) -> None:
        dati["_novita"] = list(dict.fromkeys([*(dati.get("_novita") or []), *nuove]))[-100:]

    await run_in_threadpool(preferenze.aggiorna_interni, user, aggiorna)
    return {"ok": True}


@router.patch("/api/preferenze")
async def api_aggiorna_preferenze(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if not isinstance(body, dict):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    accende_backup = body.get("backup_settimanale") is True and not preferenze.ottieni(user).get("backup_settimanale")
    if accende_backup and (motivo := backup.puo_attivarlo(user)):
        return JSONResponse({"error": motivo}, status_code=400)
    if body.get("fuso") and "paese" not in body and not preferenze.ottieni(user).get("paese"):
        # Il primo fuso che arriva dal dispositivo dice anche il paese (se lo dice con certezza): l'utente lo
        # puo' sempre cambiare in Impostazioni > Personalizzazione.
        body = {**body, "paese": paesi.da_fuso(str(body["fuso"]))}
    nuove, errore = preferenze.imposta(user, body)
    if errore:
        return JSONResponse({"error": errore}, status_code=400)
    if accende_backup:  # la prima copia parte subito: cosi' si vede che arriva
        asyncio.create_task(backup.giro())
    return {"preferenze": nuove}


@router.get("/manifest.webmanifest")
def manifest_app(request: Request):
    """Il manifest dell'app installabile, con l'icona scelta dall'utente nelle impostazioni
    (la pagina lo chiede con crossorigin="use-credentials", quindi arriva il cookie)."""
    dati = json.loads((STATIC / "manifest.json").read_text(encoding="utf-8"))
    user = _require_user(request)
    icona = preferenze.ottieni(user).get("icona_app", "atomo") if user else "atomo"
    if icona in preferenze.ICONE_APP and icona != "atomo":
        dati["icons"] = [
            {"src": f"/static/icons/app/{icona}-{lato}.png", "sizes": f"{lato}x{lato}", "type": "image/png", "purpose": uso}
            for uso in ("any", "maskable") for lato in (192, 512)
        ]
    # Indirizzi con la versione del file: quando il logo cambia, il telefono vede un'icona nuova e
    # aggiorna quella dell'app installata (con lo stesso indirizzo teneva la vecchia).
    for voce in dati.get("icons") or []:
        file = STATIC / str(voce.get("src", "")).removeprefix("/static/")
        if file.is_file():
            voce["src"] = f"{voce['src']}?v={_impronta(file)}"
    return JSONResponse(dati, media_type="application/manifest+json", headers={"Cache-Control": "no-cache"})


@router.get("/sw.js")
def service_worker():
    """Il service worker servito dalla radice, cosi' copre tutte le pagine (/chat compresa). Da /static/sw.js
    copriva solo /static/: Android non poteva installare Jack come app vera (niente canale delle notifiche) e
    serviceWorker.ready non arrivava mai, quindi i promemoria non si potevano attivare."""
    return Response((STATIC / "sw.js").read_bytes(), media_type="text/javascript",
                    headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})
