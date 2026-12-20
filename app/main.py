from __future__ import annotations

import asyncio
import os
import sys
import httpx
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from . import agente_pc, ai_router, backup, collegamento_pc, config, crediti, lavori, proattivo, promemoria, push, quotidiano, storage

# Nomi ripresi qui perche' i test li leggono (o li cambiano) da main.
from . import preferenze, team_tavoli, voce  # noqa: F401
from .rotte_accesso import _TENTATIVI_PIN, _ULTIMO_INVIO, _manda_conferma  # noqa: F401
from .rotte_account import _elimina_tutto_di  # noqa: F401
from .rotte_code import _aspetta_online, _avvia_online  # noqa: F401
from .rotte_conversazioni import _e_codice, _segna_codice  # noqa: F401
from .rotte_legale import VERSIONE_LEGALE, _dati_titolare  # noqa: F401
from .rotte_scarica import _ANDROID_PUBBLICATA, _APP_SCARICABILI  # noqa: F401
from .rotte_voce import MAX_RICHIAMI_GIORNO, VOCE_MAX_AL_MINUTO, _RICHIAMI, _VOCE_USO  # noqa: F401
from .web_comune import STATIC, _CorpoNonValido, _IN_CORSO, _LAVORI_IN_CORSO, _TESTI_IN_CORSO  # noqa: F401

app = FastAPI(title="Jack")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# Impronta del codice con cui il server e' partito (l'ultima modifica ai file di app/). L'app del
# PC la confronta con i file sul disco: se il codice e' cambiato riavvia il server, invece di
# continuare a usare quello vecchio (le pagine arrivavano nuove, le risposte del server no).
_VERSIONE_CODICE = str(int(max(p.stat().st_mtime for p in Path(__file__).resolve().parent.glob("*.py"))))


@app.get("/salute")
def salute():
    """Per il risveglio automatico (.github/workflows/sveglia.yml) e per l'app del PC."""
    return {"ok": True, "versione": _VERSIONE_CODICE}


class _LimiteCorpo:
    """Nessuna richiesta oltre 100 MB: un caricamento enorme (anche senza account) riempirebbe la memoria del server
    (512 MB su Render) e lo farebbe cadere per tutti. Vale anche per chi non dice la lunghezza (chunked)."""

    MASSIMO = 100 * 1024 * 1024  # le foto partono gia' ridotte; i file grandi vanno dritti nell'archivio R2

    def __init__(self, app_asgi):
        self.app = app_asgi

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        lunghezza = dict(scope.get("headers") or []).get(b"content-length", b"")
        if lunghezza.isdigit() and int(lunghezza) > self.MASSIMO:
            return await self._troppo(send)
        letti, iniziata = 0, False

        async def ricevi():
            nonlocal letti
            messaggio = await receive()
            if messaggio["type"] == "http.request":
                letti += len(messaggio.get("body") or b"")
                if letti > self.MASSIMO:
                    raise _CorpoTroppoGrande()
            return messaggio

        async def manda(messaggio):
            nonlocal iniziata
            iniziata = iniziata or messaggio["type"] == "http.response.start"
            await send(messaggio)

        try:
            await self.app(scope, ricevi, manda)
        except _CorpoTroppoGrande:
            if not iniziata:
                await self._troppo(send)

    @staticmethod
    async def _troppo(send):
        corpo = b'{"error":"File troppo grande (massimo 100 MB in tutto)."}'
        await send({"type": "http.response.start", "status": 413,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(corpo)).encode())]})
        await send({"type": "http.response.body", "body": corpo})


class _CorpoTroppoGrande(Exception):
    pass


class _GzipSenzaStreaming:
    """Comprime solo le GET (pagine, js, css, json): la POST /api/chat e' uno stream SSE
    e il GZipMiddleware di questa versione di Starlette la tratterrebbe in un buffer,
    facendo arrivare la risposta a blocchi invece che parola per parola. /media/ sono
    foto e video gia' compressi: ricomprimerli costerebbe solo CPU."""

    def __init__(self, app_asgi):
        self.app = app_asgi
        self.gzip = GZipMiddleware(app_asgi, minimum_size=800)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "GET" and not scope["path"].startswith("/media/"):
            await self.gzip(scope, receive, send)
        else:
            await self.app(scope, receive, send)


app.add_middleware(_GzipSenzaStreaming)
app.add_middleware(_LimiteCorpo)  # per ultimo: e' il primo a vedere la richiesta


@app.exception_handler(_CorpoNonValido)
async def _gestisci_corpo_non_valido(request: Request, exc: _CorpoNonValido):
    return JSONResponse({"error": "Richiesta non valida."}, status_code=400)


@app.middleware("http")
async def _solo_app_sul_loro_dominio(request: Request, call_next):
    """Sul dominio delle app pubblicate (config.HOST_APP) c'e' solo /app/...: niente accesso, chat o API di Jack."""
    if config.HOST_APP and request.url.hostname == config.HOST_APP and not request.url.path.startswith(("/app/", "/static/icons/")):
        return Response("Non trovato", status_code=404)
    return await call_next(request)


@app.middleware("http")
async def _intestazioni_sicurezza(request: Request, call_next):
    risposta = await call_next(request)
    risposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    risposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    risposta.headers.setdefault("Referrer-Policy", "same-origin")
    # Niente plugin, niente <base> verso altri siti; le pagine con regole proprie (app pubblicate, Alexa) le tengono.
    risposta.headers.setdefault("Content-Security-Policy", "object-src 'none'; base-uri 'self'; frame-ancestors 'self'")
    if request.url.path.startswith("/static/"):
        # Con "?v=" l'indirizzo cambia a ogni modifica del file: si puo' tenere un anno.
        # Senza (es. sw.js, manifest) il browser ricontrolla ogni volta.
        immutabile = "v" in request.query_params and risposta.status_code == 200
        risposta.headers["Cache-Control"] = "public, max-age=31536000, immutable" if immutabile else "no-cache"
    # Su https (Render, tunnel) i cookie di accesso viaggiano solo su connessioni cifrate.
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").split(",")[0].strip() == "https":
        risposta.headers.setdefault("Strict-Transport-Security", "max-age=31536000")  # solo https, sempre
        risposta.raw_headers = [
            (k, v + b"; Secure" if k.lower() == b"set-cookie" and b"secure" not in v.lower() else v)
            for k, v in risposta.raw_headers
        ]
    return risposta


_INTERVALLO_PROMEMORIA_SECONDI = 60


async def _ciclo_promemoria() -> None:
    """Gira per tutta la vita del server: ogni minuto guarda se qualche promemoria e'
    scaduto e manda la notifica push a chi l'ha attivata. Non blocca mai le richieste
    normali (e' un task separato); un errore qui non deve mai far cadere il server."""
    while True:
        try:
            # In un thread: push e database sono chiamate bloccanti e qui dentro
            # fermerebbero tutte le richieste degli utenti mentre partono le notifiche.
            for attivita in await asyncio.to_thread(_manda_promemoria_scaduti):
                lavoro = asyncio.create_task(_esegui_attivita(attivita))
                _LAVORI_IN_CORSO.add(lavoro)
                lavoro.add_done_callback(_LAVORI_IN_CORSO.discard)
        except Exception as exc:  # noqa: BLE001
            print(f"[promemoria] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(_INTERVALLO_PROMEMORIA_SECONDI)


async def _esegui_attivita(p: dict) -> None:
    """All'ora stabilita Jack fa il lavoro richiesto e lo lascia in una chat nuova (mai sul computer)."""
    from . import compiti
    user, richiesta = p["username"], promemoria.da_eseguire(p)
    ripresa = lavori.da_riprendere(richiesta)
    if ripresa:  # un lavoro in sottofondo interrotto da un riavvio del server: riparte
        conv_id, testo = ripresa
        try:
            if not await asyncio.to_thread(storage.ottieni_conversazione, user, conv_id):
                conv_id = (await asyncio.to_thread(storage.crea_conversazione, user, None))["id"]
            lavori.avvia(user, testo, conv_id, gratis=await asyncio.to_thread(lavori.e_gratis, user))
            await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant",
                                    "🔄 Jack si era riavviato a metà lavoro: lo riprendo da capo, ti avviso quando ho finito.")
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] ripresa fallita: {exc!r}", file=sys.stderr)
        return
    # Compiti di notte (app/compiti.py): «avvisami se…» tace finché la condizione non è vera; il buongiorno resta pronto per Alexa
    tipo, condizione, compito, scadenza = compiti.leggi(richiesta)
    if tipo == "sorveglia" and compiti.scaduta(scadenza):
        await asyncio.to_thread(promemoria.elimina, user, p["id"])
        return
    try:
        crediti.TIPO.set("lavoro")
        if tipo == "sorveglia":
            esito = await ai_router.chat_completion([], compiti.istruzioni(tipo, condizione, compito), username=user)
            avverato, testo = compiti.esito(esito.get("reply") or "")
            if not avverato:
                return
            await asyncio.to_thread(promemoria.elimina, user, p["id"])
            conv = await asyncio.to_thread(storage.crea_conversazione, user, None)
            await asyncio.to_thread(storage.salva_messaggio, conv["id"], "user", f"🔔 Avvisami se {condizione}\n{compito}")
            await asyncio.to_thread(storage.salva_messaggio, conv["id"], "assistant", testo)
            await asyncio.to_thread(push.manda, user, "Jack", f"🔔 È successo: {condizione[:90]}", "/chat")
            return
        conv = await asyncio.to_thread(storage.crea_conversazione, user, None)
        await asyncio.to_thread(storage.salva_messaggio, conv["id"], "user", f"{'☀️' if tipo == 'buongiorno' else '⏰'} {compito}")
        esito = await ai_router.chat_completion(
            [], compiti.istruzioni(tipo, condizione, compito),
            username=user, conv_id_corrente=conv["id"])
        await asyncio.to_thread(storage.salva_messaggio, conv["id"], "assistant", esito["reply"])
        if tipo == "buongiorno":
            await asyncio.to_thread(compiti.salva_buongiorno, user, esito["reply"])
            await asyncio.to_thread(push.manda, user, "☀️ Buongiorno", (esito["reply"] or "")[:120], "/chat")
            return
        await asyncio.to_thread(push.manda, user, "Jack", f"Ho fatto: {richiesta[:80]}", "/chat")
    except Exception as exc:  # noqa: BLE001
        print(f"[attivita] {p.get('id')} fallita: {exc!r}", file=sys.stderr)
        await asyncio.to_thread(push.manda, user, "Jack", f"Non sono riuscito a fare: {richiesta[:80]}", "/chat")


def _manda_promemoria_scaduti() -> list[dict]:
    attivita = []
    for p in promemoria.scaduti():
        # Ogni promemoria per conto suo: uno che fallisce non deve bloccare gli altri
        # (prima tornava primo in coda ogni minuto e fermava tutti quelli dopo).
        try:
            if promemoria.da_eseguire(p):
                if promemoria.completa(p):  # prima la prenotazione: non si esegue due volte
                    attivita.append(p)
            elif (speciale := quotidiano.promemoria_speciale(p)) is not None:
                # Ripasso, diario, resoconto spese, chiamata (app/quotidiano.py): {} = oggi niente da dire.
                if speciale.get("chat") and promemoria.completa(p):
                    conv = storage.crea_conversazione(p["username"], None)
                    storage.salva_messaggio(conv["id"], "assistant", speciale["chat"])
                    push.manda(p["username"], speciale["titolo"], speciale["corpo"], url="/chat")
                elif not speciale or push.manda(p["username"], speciale["titolo"], speciale["corpo"],
                                                url=speciale["url"], extra=speciale.get("extra")):
                    promemoria.completa(p)
            # Se nessun dispositivo l'ha ricevuta resta in attesa: la mostra l'app.
            elif push.manda(p["username"], "Jack", p["testo"], url="/chat"):
                promemoria.completa(p)
                proattivo.segna_evento(p)  # un impegno («visita dal dentista»): domani Jack chiede com'e' andata
        except Exception as exc:  # noqa: BLE001
            print(f"[promemoria] invio di {p.get('id')} fallito: {exc!r}", file=sys.stderr)
    return attivita


async def _ciclo_backup() -> None:
    """Ogni ora: la copia settimanale dei dati a chi l'ha accesa (app/backup.py). Non rallenta l'avvio."""
    await asyncio.sleep(300)
    while True:
        try:
            await backup.giro()
        except Exception as exc:  # noqa: BLE001
            print(f"[backup] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(3600)


async def _ciclo_proattivo() -> None:
    """Jack si fa vivo da solo (app/proattivo.py): ogni 20 minuti una passata, al massimo un messaggio al giorno a
    testa e solo tra le 9 e le 21 dell'ora di ognuno. Niente AI: non costa niente."""
    await asyncio.sleep(90)  # dopo l'avvio, prima il resto
    while True:
        try:
            await asyncio.to_thread(proattivo.giro)
        except Exception as exc:  # noqa: BLE001
            print(f"[proattivo] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(20 * 60)


def _giro_team() -> list[tuple[str, str]]:
    """Per ogni Team: l'avviso del resoconto il primo del mese, quello delle scadenze del giorno, e i Tavoli rimasti a
    meta' (da riprendere)."""
    from . import team, team_resoconto, team_schede
    da_riprendere = []
    for tid in team.tutti_gli_id():
        try:
            t = team.leggi(tid)
            if not t:
                continue
            team_resoconto.avvisa_se_serve(t)
            team_schede.avvisa_scadenze(t)
            da_riprendere += [(tid, v["id"]) for v in team_tavoli._leggi(tid)["tavoli"] if v.get("stato") == "discussione"]
        except Exception as exc:  # noqa: BLE001 - un Team rotto non ferma gli altri
            print(f"[team] giro {tid}: {exc!r}", file=sys.stderr)
    return da_riprendere


async def _ciclo_team() -> None:
    """Ogni 2 ore (e poco dopo l'avvio): Jack Team senza che nessuno apra l'app. Niente AI: non costa niente."""
    await asyncio.sleep(120)
    while True:
        try:
            for tid, vid in await asyncio.to_thread(_giro_team):
                team_tavoli.avvia_giri(tid, vid)
        except Exception as exc:  # noqa: BLE001
            print(f"[team] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(2 * 3600)


@app.on_event("startup")
async def _avvia_ciclo_promemoria() -> None:
    from . import controllo_avvio, tentativi
    controllo_avvio.stampa()  # nei log: le impostazioni che mancano sul server pubblico
    asyncio.create_task(asyncio.to_thread(tentativi.carica))  # tentativi sbagliati di prima del riavvio
    asyncio.create_task(asyncio.to_thread(_riprendi_lavori_rimasti))  # dopo un arresto improvviso
    asyncio.create_task(_ciclo_promemoria())
    asyncio.create_task(_ciclo_proattivo())
    asyncio.create_task(_ciclo_sveglia())
    asyncio.create_task(_ciclo_resta_acceso())
    asyncio.create_task(_ciclo_backup())
    team_tavoli.ricorda_ciclo()  # i Tavoli rimasti a meta' ripartono appena qualcuno li apre
    asyncio.create_task(_ciclo_team())
    # Jack sul PC collegato a Jack online (Jack Code dal telefono): si ricollega da solo.
    if collegamento_pc.locale():
        cfg = agente_pc.leggi_config()
        if cfg:
            _avvia_online(cfg["server"], cfg["codice"])


def _riprendi_lavori_rimasti() -> None:
    try:
        quanti = lavori.riprendi_rimasti()
        if quanti:
            print(f"[lavori] {quanti} lavori rimasti a meta' ripartono", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"[lavori] ripresa dei lavori rimasti non riuscita: {exc!r}", file=sys.stderr)


@app.on_event("shutdown")
def _salva_lavori_a_meta() -> None:
    """Render spegne il server a ogni aggiornamento: i lavori a meta' ripartono da soli dopo."""
    try:
        quanti = lavori.riprogramma_in_corso()
        if quanti:
            print(f"[lavori] {quanti} lavori riprogrammati per dopo il riavvio", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"[lavori] riprogrammazione fallita: {exc!r}", file=sys.stderr)


# Render gratuito spegne il server dopo 15 minuti senza visite: con lui si fermerebbero i lavori in
# sottofondo, le risposte che girano ad app chiusa e i promemoria. Finche' c'e' qualcosa da fare il
# server "si visita da solo" (dall'indirizzo pubblico, che e' quello che Render conta) ogni 9 minuti.
# Senza niente in sospeso non lo fa: le ore gratuite del mese non si sprecano.
_INTERVALLO_SVEGLIA = 9 * 60


def _qualcosa_in_sospeso() -> bool:
    if lavori.attivi_totali() or _LAVORI_IN_CORSO:
        return True
    try:
        return promemoria.ce_ne_in_attesa()
    except Exception:  # noqa: BLE001 - nel dubbio meglio restare svegli
        return True


async def _ciclo_resta_acceso() -> None:
    """Render gratis spegne il server dopo 15 minuti senza visite, e riaccenderlo costa 30-60 secondi
    a chi apre Jack. Il «tocco» da GitHub (sveglia.yml) GitHub lo fa partire ogni 3-7 ore, non ogni 10
    minuti: troppo poco. Cosi' il server si tocca da solo ogni 9 minuti passando dall'indirizzo pubblico
    (conta come una visita). Solo su Render: RENDER_EXTERNAL_URL c'e' solo li'."""
    indirizzo = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not indirizzo.startswith("https://"):
        return
    import httpx

    while True:
        await asyncio.sleep(9 * 60)
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                await client.get(f"{indirizzo}/salute")
        except Exception:  # noqa: BLE001 - un tocco perso non importa, c'e' il prossimo
            pass


async def _ciclo_sveglia() -> None:
    indirizzo = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not indirizzo:  # sul PC o sul mini PC non si addormenta nessuno
        return
    async with httpx.AsyncClient(timeout=30) as client:
        while True:
            await asyncio.sleep(_INTERVALLO_SVEGLIA)
            try:
                if await asyncio.to_thread(_qualcosa_in_sospeso):
                    await client.get(f"{indirizzo}/salute")
            except Exception as exc:  # noqa: BLE001
                print(f"[sveglia] {exc!r}", file=sys.stderr)


# Le rotte, divise per area (stesso ordine di prima: conta per i percorsi che si somigliano).
from . import rotte_accesso, rotte_legale, rotte_scarica, rotte_connettori, rotte_alexa, rotte_promemoria, rotte_gestione, rotte_utente, rotte_memoria, rotte_voce, rotte_media, rotte_pagamenti, rotte_account, rotte_conversazioni, rotte_code, rotte_pin, rotte_chat, rotte_team  # noqa: E402

app.include_router(rotte_accesso.router)
app.include_router(rotte_legale.router)
app.include_router(rotte_scarica.router)
app.include_router(rotte_connettori.router)
app.include_router(rotte_alexa.router)
app.include_router(rotte_promemoria.router)
app.include_router(rotte_gestione.router)
app.include_router(rotte_utente.router)
app.include_router(rotte_memoria.router)
app.include_router(rotte_voce.router)
app.include_router(rotte_media.router)
app.include_router(rotte_pagamenti.router)
app.include_router(rotte_account.router)
app.include_router(rotte_conversazioni.router)
app.include_router(rotte_code.router)
app.include_router(rotte_pin.router)
app.include_router(rotte_chat.router)
app.include_router(rotte_team.router)
