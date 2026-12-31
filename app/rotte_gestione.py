"""Segnalazioni e gestione utenti (solo per chi amministra)."""
from __future__ import annotations

import asyncio
import sys
import time
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import accesso_esterno, assistenza, config, email_limiti, email_sender, gestione, pagamenti, registro_ai, segnalazioni, sentinella, tentativi, users
from .web_comune import _corpo_json, _gestore, _indirizzo_client, _require_user, pagina_piccola

router = APIRouter()
_DAL_SITO = tentativi.Registro("dal_sito", tenuta=3600)
DAL_SITO_PER_RETE = 3   # messaggi all'ora dalla stessa rete
_IN_ATTESA = tentativi.Registro("in_attesa", tenuta=3600)
IN_ATTESA_PER_RETE = 40   # i telefoni dello stesso operatore escono con lo stesso indirizzo: con pochi, chi arriva da un video resterebbe fuori


@router.post("/api/assistenza/sito")
async def api_assistenza_sito(request: Request):
    """Il messaggio lasciato nell'assistenza del sito (static/sito-assistenza.js) da chi non ha un account o non riesce a entrare."""
    dai_social = bool(config.SITO_SOCIAL) and request.headers.get("origin", "") == config.SITO_SOCIAL   # la copia del sito dei profili social
    return _per_i_social(await _messaggio_dal_sito(request, dai_social), dai_social)


@router.post("/api/avvisami/sito")
async def api_avvisami_sito(request: Request):
    """«Avvisami quando apre» (static/sito-avvisami.js): l'email di chi vuole saperlo, finche' Jack non e' aperto."""
    dai_social = bool(config.SITO_SOCIAL) and request.headers.get("origin", "") == config.SITO_SOCIAL
    return _per_i_social(await _aspetta_dal_sito(request, dai_social), dai_social)


async def _aspetta_dal_sito(request: Request, dai_social: bool) -> JSONResponse:
    if request.headers.get("sec-fetch-site", "") == "cross-site" and not dai_social:
        return JSONResponse({"error": "Scrivici dalla pagina Aiuto di Jack."}, status_code=403)
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip().lower()
    if str(body.get("sito") or "").strip():   # la casella che le persone non vedono
        return JSONResponse({"ok": True})
    if len(email) > 200 or not users.email_valida(email):
        return JSONResponse({"error": "Scrivi un'email valida, per esempio nome@esempio.it."}, status_code=400)
    rete = _indirizzo_client(request)
    if len(tentativi.recenti(_IN_ATTESA, rete, 3600)) >= IN_ATTESA_PER_RETE:
        return JSONResponse({"error": "Hai già scritto più volte: riprova tra un'ora."}, status_code=429)
    tentativi.aggiungi(_IN_ATTESA, rete)
    try:
        await asyncio.to_thread(segnalazioni.aspetta, email, str(body.get("testo") or ""), request.headers.get("user-agent", ""))
    except segnalazioni.Troppi:
        return JSONResponse({"error": "Oggi sono arrivati troppi messaggi: riprova domani."}, status_code=429)
    except Exception as exc:  # noqa: BLE001 - chi scrive deve saperlo
        print(f"[avvisami] email dal sito non salvata: {exc!r}", file=sys.stderr)
        return JSONResponse({"error": "Il messaggio non è partito: riprova tra un minuto."}, status_code=503)
    return JSONResponse({"ok": True})


def _per_i_social(risposta: JSONResponse, dai_social: bool) -> JSONResponse:
    if dai_social:   # senza, il browser non le lascia leggere se il messaggio e' partito
        risposta.headers["Access-Control-Allow-Origin"] = config.SITO_SOCIAL
        risposta.headers["Vary"] = "Origin"
    return risposta


async def _messaggio_dal_sito(request: Request, dai_social: bool) -> JSONResponse:
    if request.headers.get("sec-fetch-site", "") == "cross-site" and not dai_social:
        return JSONResponse({"error": "Scrivici dalla pagina Aiuto di Jack."}, status_code=403)
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip().lower()
    if str(body.get("sito") or "").strip():   # una casella che le persone non vedono: la riempiono solo i programmi
        return JSONResponse({"ok": True})
    if len(email) > 200 or not users.email_valida(email):
        return JSONResponse({"error": "Scrivi un'email valida, per esempio nome@esempio.it."}, status_code=400)
    rete = _indirizzo_client(request)
    if len(tentativi.recenti(_DAL_SITO, rete, 3600)) >= DAL_SITO_PER_RETE:
        return JSONResponse({"error": "Hai già scritto più volte: riprova tra un'ora."}, status_code=429)
    try:
        riga = await asyncio.to_thread(segnalazioni.invia_dal_sito, email, str(body.get("testo") or ""),
                                       request.headers.get("user-agent", ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except segnalazioni.Troppi:
        return JSONResponse({"error": "Oggi sono arrivati troppi messaggi: riprova domani."}, status_code=429)
    except Exception as exc:  # noqa: BLE001 - chi scrive deve saperlo: il messaggio non e' arrivato
        print(f"[assistenza] messaggio dal sito non salvato: {exc!r}", file=sys.stderr)
        return JSONResponse({"error": "Il messaggio non è partito: riprova tra un minuto."}, status_code=503)
    tentativi.aggiungi(_DAL_SITO, rete)
    if config.SEGNALAZIONI_EMAIL and email_sender.servizio_configurato():
        oggetto, corpo = segnalazioni.email_html(riga, email, ["Scrive dal sito, senza essere entrato: l'email non è verificata."],
                                                 str(body.get("conversazione") or "")[:segnalazioni.MAX_CONVERSAZIONE])

        async def via() -> None:
            with email_limiti.posto("segnalazione", config.SEGNALAZIONI_EMAIL, rete):
                await email_sender.invia_email(config.SEGNALAZIONI_EMAIL, oggetto, corpo)
        email_sender.in_sottofondo(via())
    return JSONResponse({"ok": True})


# La pagina pubblica «Jack funziona?»: solo i controlli che dicono qualcosa a chi usa Jack, senza numeri ne' dettagli interni.
_STATO_PUBBLICO = (("server", "Jack online"), ("ai", "Risposte in chat"), ("database", "Account e chat salvate"),
                   ("email", "Email e codici"), ("stripe", "Pagamenti"))


@router.get("/stato")
def pagina_stato():
    rossi = {c["tipo"] for c in sentinella.riepilogo()["controlli"] if c["livello"] == "rosso"}
    voci = [(nome, tipo not in rossi) for tipo, nome in _STATO_PUBBLICO if tipo != "stripe" or pagamenti.attivi()]
    bene = all(ok for _, ok in voci)
    righe = "".join(f'<p class="a-sotto" style="display:flex;justify-content:space-between;gap:16px;margin:0;padding:12px 0;'
                    f'border-top:1px solid rgba(128,128,128,.25)"><span>{nome}</span>'
                    f'<strong style="color:{"#22a55b" if ok else "#d97706"}">{"Funziona" if ok else "Ha un problema"}</strong></p>'
                    for nome, ok in voci)
    sotto = ("Se a te non va, può essere la rete o qualcosa che riguarda solo il tuo account: scrivici." if bene
             else "Ce ne siamo accorti: l'avviso è già partito. Di solito passa in poco tempo.")
    return pagina_piccola("Jack funziona." if bene else "Jack ha un problema.",
                          f'<p class="a-sotto a-centrato">{sotto}</p>{righe}'
                          f'<p class="a-link-centrato">Controllato alle {_ora_italiana()} · <a href="/scopri/aiuto?assistenza=1">Assistenza</a></p>')


def _ora_italiana() -> str:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.fromtimestamp(time.time(), ZoneInfo("Europe/Rome")).strftime("%H:%M")


@router.post("/api/segnalazioni")
async def api_segnalazione(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    try:
        riga = await asyncio.to_thread(segnalazioni.invia, user, str(body.get("tipo") or ""), str(body.get("testo") or ""),
                                       str(body.get("dove") or ""), str(body.get("allegato") or ""))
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
    _chi, no = await _gestore(request)
    if no:
        return no
    servizi, numeri, soldi = await asyncio.gather(asyncio.to_thread(gestione.servizi), asyncio.to_thread(gestione.numeri),
                                                  pagamenti.incassi())
    return {"servizi": servizi, "numeri": {**numeri, **soldi}}


@router.post("/api/gestione/gratis")
async def api_gestione_gratis(request: Request):
    """Il massimo al mese per il Gratis, per tutti insieme (gratis.py). 0 = spento."""
    chi, no = await _gestore(request)
    if no:
        return no
    from . import gratis
    try:
        await asyncio.to_thread(gratis.imposta_tetto, (await _corpo_json(request)).get("tetto"))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    print(f"[gestione] {chi}: massimo del Gratis a {gratis.tetto():.2f} al mese", file=sys.stderr)
    return await asyncio.to_thread(gratis.stato)


@router.get("/api/gestione/servizi-ai")
async def api_gestione_servizi_ai(request: Request):
    """Quali servizi di AI rispondono, quanti errori, tempi medi e token (da quando il server e' partito)."""
    _chi, no = await _gestore(request)
    if no:
        return no
    return registro_ai.riepilogo()


@router.get("/api/gestione/controlli")
async def api_gestione_controlli(request: Request):
    """La sentinella (app/sentinella.py): lo stato di ogni controllo, gli ultimi problemi e dove arrivano gli avvisi."""
    _chi, no = await _gestore(request)
    if no:
        return no
    return sentinella.riepilogo()


@router.get("/api/gestione/utenti")
async def api_gestione_utenti(request: Request, q: str = ""):
    _chi, no = await _gestore(request)
    if no:
        return no
    return {"utenti": await asyncio.to_thread(gestione.cerca, q)}


@router.get("/api/gestione/utenti/{username}")
async def api_gestione_scheda(request: Request, username: str):
    _chi, no = await _gestore(request)
    if no:
        return no
    scheda = await asyncio.to_thread(gestione.scheda, username)
    if not scheda:
        return JSONResponse({"error": "Utente non trovato."}, status_code=404)
    return scheda


@router.post("/api/gestione/utenti/{username}/azione")
async def api_gestione_azione(request: Request, username: str):
    chi, no = await _gestore(request)
    if no:
        return no
    body = await _corpo_json(request)
    try:
        esito = await gestione.agisci(chi, username, str(body.get("azione") or ""), accesso_esterno.indirizzo_base(request),
                                      piano=str(body.get("piano") or ""), pagina=str(body.get("pagina") or "")[:100])
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except email_sender.EmailError as exc:
        return JSONResponse({"error": f"Email non partita: {exc}"}, status_code=502)
    return {"esito": esito}


@router.get("/api/gestione/aspettano")
async def api_gestione_aspettano(request: Request):
    """Chi ha chiesto «Avvisami quando apre»: a chi scrivere il giorno che Jack apre."""
    _, no = await _gestore(request)
    if no:
        return no
    return {"aspettano": await asyncio.to_thread(segnalazioni.chi_aspetta)}


@router.get("/api/gestione/segnalazioni")
async def api_gestione_segnalazioni(request: Request, tipo: str = ""):
    chi, no = await _gestore(request)
    if no:
        return no
    return {"segnalazioni": await asyncio.to_thread(gestione.segnalazioni_con_lette, chi, tipo)}


@router.post("/api/gestione/segnalazioni/{sid}")
async def api_gestione_segnalazione_letta(request: Request, sid: str):
    chi, no = await _gestore(request)
    if no:
        return no
    body = await _corpo_json(request)
    await asyncio.to_thread(gestione.segna_letta, chi, sid[:64], bool(body.get("letta", True)))
    return {"ok": True}
