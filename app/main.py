from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
import httpx
from pathlib import Path
from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as ErroreHttp
from starlette.middleware.gzip import GZipMiddleware

from . import agente_pc, ai_router, argini, backup, collegamento_pc, config, crediti, lavori, proattivo, promemoria, push, quotidiano, storage

# Nomi ripresi qui perche' i test li leggono (o li cambiano) da main.
from . import preferenze, team_tavoli, trasloco, voce  # noqa: F401
from .rotte_accesso import _TENTATIVI_PIN, _ULTIMO_INVIO, _manda_conferma  # noqa: F401
from .rotte_account import _elimina_tutto_di  # noqa: F401
from .rotte_code import _aspetta_online, _avvia_online  # noqa: F401
from .rotte_conversazioni import _e_codice, _segna_codice  # noqa: F401
from .rotte_legale import VERSIONE_LEGALE, _dati_titolare  # noqa: F401
from .rotte_scarica import _ANDROID_PUBBLICATA, _APP_SCARICABILI  # noqa: F401
from .rotte_voce import MAX_RICHIAMI_GIORNO, VOCE_MAX_AL_MINUTO, _RICHIAMI, _VOCE_USO  # noqa: F401
from .web_comune import STATIC, _CorpoNonValido, _IN_CORSO, _LAVORI_IN_CORSO, _TESTI_IN_CORSO  # noqa: F401
from .web_comune import _pagina, scalda_sessione

# Niente /docs, /redoc, /openapi.json: regalavano a chiunque l'elenco di tutti gli indirizzi interni del server.
# scalda_sessione: prima di ogni rotta il controllo della sessione si fa in un thread, cosi' le rotte async che
# chiamano _require_user trovano la risposta gia' in memoria e non rileggono il database nel ciclo di tutti.
app = FastAPI(title="Jack", docs_url=None, redoc_url=None, openapi_url=None, dependencies=[Depends(scalda_sessione)])
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# Impronta del codice con cui il server e' partito (l'ultima modifica ai file di app/). L'app del
# PC la confronta con i file sul disco: se il codice e' cambiato riavvia il server, invece di
# continuare a usare quello vecchio (le pagine arrivavano nuove, le risposte del server no).
_VERSIONE_CODICE = str(int(max(p.stat().st_mtime for p in Path(__file__).resolve().parent.glob("*.py"))))


@app.get("/salute")
def salute():
    """Per il risveglio automatico (.github/workflows/sveglia.yml) e per l'app del PC."""
    return {"ok": True, "versione": _VERSIONE_CODICE}


# Le pagine che i motori di ricerca possono leggere e mettere nei risultati: sono quelle di /sitemap.xml. Tutto il
# resto e' privato: static/robots.txt dice cosa non aprire, e _intestazioni_sicurezza risponde «noindex».
_PAGINE_PUBBLICHE = ("/scopri", "/scopri/funzioni", "/scopri/team", "/scopri/piani", "/scopri/sicurezza", "/scopri/aiuto",
                     "/scopri/novita", "/scopri/artigiani", "/scopri/professionisti", "/scopri/studenti", "/scopri/attivita",
                     "/scarica", "/termini", "/privacy",
                     "/vendita", "/note-legali", "/condizioni-team")
# Se static/robots.txt non si legge: mai un errore (per un motore di ricerca vorrebbe dire «non leggere niente»).
_ROBOTS_DI_RISERVA = "User-agent: *\nDisallow: /api/\n"


def _da_indicizzare(percorso: str) -> bool:
    """La pagina puo' finire nei risultati di un motore di ricerca? La pagina d'ingresso, quelle pubbliche e i loro file."""
    return (percorso == "/" or percorso in _PAGINE_PUBBLICHE or percorso.startswith(("/static/", "/s/"))  # /s/: i siti accesi dagli utenti
            or percorso in ("/robots.txt", "/sitemap.xml"))


@app.get("/robots.txt", include_in_schema=False)
def robots(request: Request):
    from . import accesso_esterno
    try:
        testo = (STATIC / "robots.txt").read_text(encoding="utf-8").rstrip() + "\n"
    except OSError:
        testo = _ROBOTS_DI_RISERVA
    # L'indirizzo pubblico di Jack (sul server mai quello scritto da chi chiama: vedi indirizzo_base).
    testo += f"Sitemap: {accesso_esterno.indirizzo_base(request)}/sitemap.xml\n"
    return Response(testo, media_type="text/plain; charset=utf-8", headers={"Cache-Control": "public, max-age=3600"})


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap(request: Request):
    from xml.sax.saxutils import escape
    from . import accesso_esterno
    base = accesso_esterno.indirizzo_base(request)
    voci = "".join(f"<url><loc>{escape(base + p)}</loc></url>" for p in _PAGINE_PUBBLICHE)
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{voci}</urlset>',
                    media_type="application/xml", headers={"Cache-Control": "public, max-age=3600"})


class _LimiteCorpo:
    """Nessuna richiesta oltre 100 MB: un caricamento enorme riempirebbe la memoria del server (512 MB su Render) e
    lo farebbe cadere per tutti. Vale anche per chi non dice la lunghezza (chunked). E 100 MB solo dove arrivano
    davvero dei file: per tutto il resto (moduli, JSON) il massimo e' 1 MB, e 64 KB per chi non ha un accesso firmato
    da Jack (login, registrazione)."""

    MASSIMO = 100 * 1024 * 1024  # le foto partono gia' ridotte; i file grandi vanno dritti nell'archivio R2
    MASSIMO_NORMALE = 1024 * 1024  # il JSON piu' grande dell'app (foto del profilo, un file di Jack Code) sta sotto i 400 KB
    MASSIMO_DA_FUORI = 64 * 1024   # chi non e' entrato scrive solo un'email, una password, una prenotazione: poche righe
    ALTRI_SERVIZI = ("/api/pagamenti/", "/alexa")  # qui scrivono Stripe e Amazon, che non hanno un accesso: il massimo normale
    SENZA_ACCESSO = ("/api/password-dimenticata", "/api/reset-password")  # delle /api, quelle per chi non riesce a entrare
    # Le sole rotte che ricevono file: chat con allegati, voce da trascrivere, file del Team. Tutte vogliono l'accesso.
    CON_FILE = ("/api/chat", "/api/voce/trascrivi", "/api/team/logo", "/api/team/file", "/api/team/storico")
    CON_FILE_INIZIO = ("/api/team/importa/",)
    # Un po' piu' del normale, sempre e solo con l'accesso. L'editor di Jack Code salva file di testo fino a 2 milioni
    # di caratteri (rotte_code.py). Le schede del Team: una foto scattata senza rete resta dentro la scheda (fino a 8
    # foto gia' rimpicciolite, static/team-schede.js) e puo' partire insieme a lei.
    CON_TESTO_LUNGO = {"/api/code/editor": 10 * 1024 * 1024}
    CON_TESTO_LUNGO_INIZIO = {"/api/team/righe/": 16 * 1024 * 1024}

    def __init__(self, app_asgi):
        self.app = app_asgi

    def _massimo(self, scope) -> tuple[int, bool]:
        """(quanti byte al massimo, manca l'accesso che darebbe piu' spazio?)."""
        percorso = scope.get("path") or ""
        if scope.get("method") in ("GET", "HEAD", "OPTIONS"):  # chiedono e basta: non portano niente
            return self.MASSIMO_DA_FUORI, False
        if not percorso.startswith(self.ALTRI_SERVIZI) and not _accesso_firmato(scope):
            return self.MASSIMO_DA_FUORI, percorso.startswith("/api/") and percorso not in self.SENZA_ACCESSO
        if percorso in self.CON_TESTO_LUNGO:
            grande = self.CON_TESTO_LUNGO[percorso]
        elif percorso in self.CON_FILE or percorso.startswith(self.CON_FILE_INIZIO):
            grande = self.MASSIMO
        else:
            grande = next((m for inizio, m in self.CON_TESTO_LUNGO_INIZIO.items() if percorso.startswith(inizio)), 0)
            if not grande:
                return self.MASSIMO_NORMALE, False
        return grande, False

    # Un caricamento che si pianta tiene occupato un posto che e' di tutti.
    FERMO = 60          # secondi senza che arrivi niente
    DURATA = 15 * 60    # per una richiesta intera: 100 MB con una rete lenta

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app({**scope, "jack_filo": receive} if scope["type"] == "websocket" else scope, receive, send)
        massimo, senza_accesso = self._massimo(scope)
        troppo = self._troppo(massimo, senza_accesso)
        intestazioni = dict(scope.get("headers") or [])
        lunghezza = intestazioni.get(b"content-length", b"")
        if lunghezza.isdigit() and int(lunghezza) > massimo:
            return await self._rifiuta(send, *troppo)
        # Cento caricamenti da 100 MB insieme non devono riempire ne' il disco (dove Starlette tiene i file dei moduli) ne' la
        # memoria (tutti gli altri corpi): si contano mentre arrivano, tutti insieme e per ogni persona.
        conto = argini.SU_DISCO if intestazioni.get(b"content-type", b"").lower().startswith(b"multipart/") else argini.IN_MEMORIA
        chi = _chi_firma(scope) if massimo > self.MASSIMO_NORMALE else ""
        letti, contati, arrivata, iniziata, rifiuto = 0, 0, False, False, None
        scadenza = time.monotonic() + self.DURATA

        def libera():
            nonlocal contati
            conto.togli(contati, chi)
            contati = 0

        async def ricevi():
            nonlocal letti, contati, arrivata, rifiuto
            if arrivata or iniziata:
                return await receive()
            try:
                async with asyncio.timeout(min(self.FERMO, scadenza - time.monotonic())):
                    messaggio = await receive()
            except TimeoutError:
                rifiuto = 408, "Il caricamento si è fermato: riprova."
                raise _CorpoRifiutato() from None
            arrivata = messaggio["type"] != "http.request" or not messaggio.get("more_body")
            letti += len(messaggio.get("body") or b"")
            if letti > massimo:
                rifiuto = troppo
            elif letti > self.MASSIMO_NORMALE and not conto.aggiungi(letti - contati, chi):
                rifiuto = 503, argini.TROPPI_FILE
            elif letti > self.MASSIMO_NORMALE:
                contati = letti
            if rifiuto:
                raise _CorpoRifiutato()
            return messaggio

        async def manda(messaggio):
            nonlocal iniziata
            if rifiuto and not iniziata:
                return  # la rotta direbbe solo «corpo illeggibile»: il motivo vero parte qui sotto
            if messaggio["type"] == "http.response.start":
                iniziata = True
                libera()  # chi risponde ha gia' letto tutto
            await send(messaggio)

        try:
            await self.app(scope, ricevi, manda)
        except Exception:
            if not rifiuto:
                raise
        finally:
            libera()
        if rifiuto and not iniziata:
            await self._rifiuta(send, *rifiuto)

    @classmethod
    def _troppo(cls, massimo: int, senza_accesso: bool) -> tuple[int, str]:
        if senza_accesso:
            # Un file mandato da chi non e' (piu') dentro: la stessa risposta che darebbe la rotta, senza leggerlo.
            return 401, "non autenticato"
        return 413, "File troppo grande (massimo 100 MB in tutto)." if massimo == cls.MASSIMO else "Richiesta troppo grande."

    @staticmethod
    async def _rifiuta(send, stato: int, motivo: str) -> None:
        # «limite_allegati»: la chat rimette il messaggio nella casella e mostra il motivo, invece di perderlo.
        corpo = json.dumps({"error": motivo, **({"limite_allegati": True} if stato in (408, 413, 503) else {})}, ensure_ascii=False).encode()
        await send({"type": "http.response.start", "status": stato,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(corpo)).encode())]})
        await send({"type": "http.response.body", "body": corpo})


class _CorpoRifiutato(Exception):
    pass


class _SoloQuestoPC:
    """Il Jack personale comanda il PC su cui gira (file, comandi, schermo): risponde solo a chi e' seduto li'. Non alla rete
    di casa, e nemmeno a una pagina web qualsiasi aperta nel browser dello stesso PC: potrebbe arrivarci con un nome suo che
    porta a 127.0.0.1, o mandare moduli da un altro sito. Sul server (senza JACK_PERSONALE) lascia passare tutto."""

    def __init__(self, app_asgi):
        self.app = app_asgi

    @staticmethod
    def _nome_locale(host: str) -> bool:
        """«127.0.0.1:8000», «localhost», «[::1]:8000», e i nomi .localhost, che ogni browser tiene dentro il computer."""
        nome = re.fullmatch(r"(\[::1\]|[a-z0-9.-]+)(?::\d{1,5})?", host.strip().lower())
        return bool(nome) and (nome[1] in ("127.0.0.1", "localhost", "[::1]") or nome[1].endswith(".localhost"))

    @classmethod
    def _da_qui(cls, scope) -> bool:
        from .web_comune import _ip
        chi = _ip((scope.get("client") or ("",))[0])
        if chi is None or not chi.is_loopback:
            return False
        intestazioni = [(k.lower(), v.decode("latin-1")) for k, v in scope.get("headers") or []]
        host = [v for k, v in intestazioni if k == b"host"]
        if len(host) != 1 or not cls._nome_locale(host[0]):
            return False
        if scope["type"] == "http" and scope["method"] in ("GET", "HEAD", "OPTIONS"):
            return True
        # Chi cambia qualcosa, o apre un canale, dal browser dice da quale sito arriva; i programmi non lo dicono.
        return all(v.lower().startswith(("http://", "https://")) and cls._nome_locale(v.split("://", 1)[1])
                   for k, v in intestazioni if k == b"origin")

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or not collegamento_pc.locale() or self._da_qui(scope):
            return await self.app(scope, receive, send)
        if scope["type"] == "websocket":
            return await send({"type": "websocket.close", "code": 1008})
        corpo = "Questo Jack si apre solo dal suo computer. Dal telefono usa l'app di Jack o Jack online.".encode()
        await send({"type": "http.response.start", "status": 403,
                    "headers": [(b"content-type", b"text/plain; charset=utf-8"), (b"content-length", str(len(corpo)).encode())]})
        await send({"type": "http.response.body", "body": corpo})


def _accesso_firmato(scope) -> bool:
    return bool(_chi_firma(scope))


def _chi_firma(scope) -> str:
    """Di chi e' il cookie di accesso della richiesta, se e' firmato da Jack e non scaduto. Solo la firma (un conto veloce, niente
    database): se l'accesso vale davvero lo controlla poi la rotta, qui serve solo a non far caricare 100 MB a chi
    non e' nemmeno entrato."""
    from starlette.requests import HTTPConnection
    from . import auth
    # Fuori dal try: se in auth.py questi nomi cambiano si deve vedere subito un errore, non un «fuori» per tutti.
    nome, durata, firma = auth.COOKIE_NAME, auth.COOKIE_MAX_AGE, auth._serializer
    try:
        # I cookie letti come li leggono le rotte (request.cookies): un cookie scritto male da un altro programma
        # non deve far sembrare «fuori» chi e' dentro.
        gettone = HTTPConnection(scope).cookies.get(nome, "")
        if not gettone:
            return ""
        dati = firma().loads(gettone, max_age=durata)
        return str(dati.get("u") if isinstance(dati, dict) else dati) or "?"
    except Exception:  # noqa: BLE001 - firma falsa, scaduta o illeggibile: nel dubbio vale il limite piccolo
        return ""


class _GzipSenzaStreaming:
    """Comprime solo le GET (pagine, js, css, json): la POST /api/chat e' uno stream SSE
    e il GZipMiddleware di questa versione di Starlette la tratterrebbe in un buffer,
    facendo arrivare la risposta a blocchi invece che parola per parola. /media/ sono
    foto e video gia' compressi: ricomprimerli costerebbe solo CPU. Idem le app da scaricare (/scarica/x/file)."""

    def __init__(self, app_asgi):
        self.app = app_asgi
        self.gzip = GZipMiddleware(app_asgi, minimum_size=800)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "GET" and not scope["path"].startswith("/media/") \
                and not scope["path"].endswith("/file") \
                and scope["path"] != "/api/diretta":  # app da scaricare: gia' compresse; la diretta e' uno stream SSE
            await self.gzip(scope, receive, send)
        else:
            await self.app(scope, receive, send)


from . import ambiente_prova  # noqa: E402
ambiente_prova.aggancia(app)  # Jack di prova: striscia in alto e robots.txt chiuso (prima della compressione)
app.add_middleware(_GzipSenzaStreaming)
app.add_middleware(_LimiteCorpo)
app.add_middleware(_SoloQuestoPC)  # per ultimo: e' il primo a vedere la richiesta


@app.exception_handler(_CorpoNonValido)
async def _gestisci_corpo_non_valido(request: Request, exc: _CorpoNonValido):
    return JSONResponse({"error": "Richiesta non valida."}, status_code=400)


# Gli indirizzi che usano i programmi e i file: chi li chiama si aspetta la risposta tecnica di sempre, non una pagina.
_SENZA_PAGINA = ("/api/", "/static/", "/media/")


def _la_apre_una_persona(request: Request) -> bool:
    """Una persona che apre l'indirizzo nel browser? No se a chiedere e' l'app o un programma, o se manca un file
    (/favicon.ico). E no sul dominio delle app pubblicate, dove le pagine di Jack non ci sono."""
    percorso = request.url.path
    return (request.method == "GET" and "text/html" in request.headers.get("accept", "")
            and not f"{percorso}/".startswith(_SENZA_PAGINA) and "." not in percorso.rsplit("/", 1)[-1]
            and not (config.HOST_APP and request.url.hostname == config.HOST_APP))


@app.exception_handler(ErroreHttp)
async def _pagina_non_trovata(request: Request, exc: ErroreHttp):
    """Un indirizzo che non esiste, aperto da una persona: una pagina con le strade giuste, non una riga di codice in
    inglese. Le pagine che hanno gia' il loro «non trovato» (chat condivise, app pubblicate, link del Team) rispondono
    da sole e non passano di qui."""
    if exc.status_code == 404 and _la_apre_una_persona(request):
        risposta = _pagina("non-trovata.html")
        risposta.status_code = 404
        return risposta
    if exc.status_code == 405 and _la_apre_una_persona(request):
        # Un indirizzo che serve solo ai moduli: dopo una password sbagliata nella barra resta /login, e chi riapriva la
        # scheda leggeva «Method Not Allowed». Si torna all'accesso (o in Jack, per chi e' gia' dentro).
        return RedirectResponse("/?modo=registrati" if request.url.path == "/registrati" else "/", status_code=303)
    return await http_exception_handler(request, exc)


@app.middleware("http")
async def _trasloco(request: Request, call_next):
    """Sul server vecchio (JACK_TRASLOCO impostato) le pagine aperte dal browser passano al server nuovo."""
    if trasloco.da_spostare(request):
        return trasloco.rinvio(request)
    if trasloco.da_inoltrare(request):  # l'app Android vecchia: le chiamate le fa il server nuovo (PC, chat in corso)
        return await trasloco.inoltra(request)
    return await call_next(request)


@app.get("/trasloco", include_in_schema=False)
def _arrivo_dal_trasloco(request: Request, t: str = "", vai: str = "/chat"):
    """Sul server nuovo: chi arriva dal vecchio entra gia' dentro, dove stava."""
    from . import auth
    risposta = RedirectResponse(trasloco.percorso_sicuro(vai), status_code=303)
    sessione = trasloco.leggi_biglietto(t)
    if sessione and auth.read_session(sessione):
        risposta.set_cookie(auth.COOKIE_NAME, sessione, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return risposta


@app.middleware("http")
async def _solo_app_sul_loro_dominio(request: Request, call_next):
    """Sul dominio delle app pubblicate (config.HOST_APP) ci sono solo /app/... e i siti vivi /s/...: niente accesso, chat o API di Jack."""
    if config.HOST_APP and request.url.hostname == config.HOST_APP and not request.url.path.startswith(("/app/", "/s/", "/static/icons/")):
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
    if not _da_indicizzare(request.url.path):
        # Chat condivise, link privati, pagine dell'account: se qualcuno ne mette il link su un sito, i motori di
        # ricerca non lo mostrano nei risultati.
        risposta.headers.setdefault("X-Robots-Tag", "noindex")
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
                                    "🔄 Jack si era riavviato a metà lavoro: lo riprendo da dove ero rimasto, ti avviso quando ho finito.")
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] ripresa fallita: {exc!r}", file=sys.stderr)
        return
    # Compiti di notte (app/compiti.py): «avvisami se…» tace finché la condizione non è vera; il buongiorno resta pronto per Alexa
    tipo, condizione, compito, scadenza = compiti.leggi(richiesta)
    if tipo == "sorveglia" and compiti.scaduta(scadenza):
        await asyncio.to_thread(promemoria.elimina, user, p["id"])
        return
    pagato = await _credito_attivita(user)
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
        await asyncio.to_thread(storage.salva_messaggio, conv["id"], "assistant", esito["reply"], None,
                                ai_router.extra_azioni(esito) or None)
        if tipo == "buongiorno":
            await asyncio.to_thread(compiti.salva_buongiorno, user, esito["reply"])
            await asyncio.to_thread(push.manda, user, "☀️ Buongiorno", (esito["reply"] or "")[:120], "/chat")
            return
        # Non piu' «Ho fatto: …» scritto dal codice a prescindere (21/12/2026): l'inizio della risposta vera, che dice
        # lei se e' riuscita o no.
        anteprima = re.sub(r"!\[[^\]]*\]\([^)]*\)|\[📎[^\]]*\]\([^)]*\)", " ", esito.get("reply") or "")  # foto e file
        anteprima = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", anteprima)  # dei link resta il testo
        anteprima = " ".join(re.sub(r"[#*_`>|]+", " ", anteprima).split())[:120]
        await asyncio.to_thread(push.manda, user, f"⏰ {compito[:60]}", anteprima or "Ti ho risposto in chat.", "/chat")
    except Exception as exc:  # noqa: BLE001
        print(f"[attivita] {p.get('id')} fallita: {exc!r}", file=sys.stderr)
        if pagato:  # niente di fatto: il credito torna
            try:
                await asyncio.to_thread(crediti.restituisci_messaggio, user, "lavoro")
            except Exception as errore:  # noqa: BLE001
                print(f"[attivita] credito non restituito: {errore!r}", file=sys.stderr)
        await asyncio.to_thread(push.manda, user, "Jack", f"Non sono riuscito a fare: {richiesta[:80]}", "/chat")


async def _credito_attivita(user: str) -> bool:
    """Un'attivita' programmata costa 1 credito, come un messaggio, a chi ha un piano: e' il credito «gia' pagato»
    che crediti.inizia conta a ogni risposta (copre la prima parte del modello a pagamento). Prima qui non lo
    toglieva nessuno: ogni esecuzione regalava un pezzetto di modello a pagamento. Su Gratis niente (li' il modello a
    pagamento non lavora mai) e nemmeno a crediti finiti: l'attivita' si fa lo stesso, con i modelli gratuiti.
    True = tolto (se poi l'attivita' fallisce, torna indietro)."""
    try:
        if await asyncio.to_thread(lavori.e_gratis, user):
            return False
        await asyncio.to_thread(crediti.prenota_messaggio, user, "lavoro")
        return True
    except crediti.Esauriti:
        return False
    except Exception as exc:  # noqa: BLE001 - il database non risponde: l'attivita' parte lo stesso
        print(f"[attivita] credito non tolto: {exc!r}", file=sys.stderr)
        return False


_RIPROVA_PER = 3600           # per la prima ora la notifica di un promemoria si ritenta a ogni giro (ogni minuto)
_RIPROVA_POI_OGNI = 3600      # poi una volta l'ora...
_RIPROVA_FINO_A = 24 * 3600   # ...e dopo un giorno basta: resta in attesa, lo mostra l'app alla prossima apertura
_ULTIMA_PROVA: dict[str, float] = {}  # promemoria -> quando si e' provata l'ultima volta (dopo la prima ora)


def _da_riprovare(p: dict) -> bool:
    """La notifica di un promemoria scaduto e non ancora consegnato: si prova in questo giro? Chi non ha le notifiche
    accese costava una lettura del database al minuto, per sempre. Ora: a ogni giro per la prima ora, poi una volta
    l'ora per un giorno, poi basta (resta una prova sola a ogni avvio del server, per quelli scaduti mentre era
    spento). Intanto il promemoria resta in attesa: lo mostra l'app appena la si apre (promemoria.dovuti)."""
    import time
    from datetime import datetime, timezone
    try:
        quando = datetime.fromisoformat(str(p["quando"]).replace("Z", "+00:00"))
        if quando.tzinfo is None:
            quando = quando.replace(tzinfo=timezone.utc)
        scaduto_da = (datetime.now(timezone.utc) - quando).total_seconds()
    except (KeyError, TypeError, ValueError):
        return True  # data illeggibile: come prima, si prova
    if scaduto_da <= _RIPROVA_PER:
        return True
    pid, adesso = str(p.get("id")), time.monotonic()
    ultima = _ULTIMA_PROVA.get(pid)
    if ultima is not None and (scaduto_da > _RIPROVA_FINO_A or adesso - ultima < _RIPROVA_POI_OGNI):
        return False
    _ULTIMA_PROVA[pid] = adesso
    return True


def _manda_promemoria_scaduti() -> list[dict]:
    attivita = []
    # I piu' recenti per primi: quelli vecchi rimasti in attesa non fanno aspettare chi deve suonare adesso.
    scaduti = sorted(promemoria.scaduti(), key=lambda p: str(p.get("quando") or ""), reverse=True)
    for p in scaduti:
        # Ogni promemoria per conto suo: uno che fallisce non deve bloccare gli altri
        # (prima tornava primo in coda ogni minuto e fermava tutti quelli dopo).
        try:
            if promemoria.da_eseguire(p):
                if promemoria.completa(p):  # prima la prenotazione: non si esegue due volte
                    attivita.append(p)
            # Scaduto da piu' di un'ora e nessun dispositivo l'ha mai ricevuto: non si riprova a ogni giro.
            elif not _da_riprovare(p):
                continue
            elif (speciale := quotidiano.promemoria_speciale(p)) is not None:
                # Ripasso, diario, resoconto spese, chiamata (app/quotidiano.py): {} = oggi niente da dire.
                if speciale.get("chat") and promemoria.completa(p):
                    conv = storage.crea_conversazione(p["username"], None)
                    storage.salva_messaggio(conv["id"], "assistant", speciale["chat"])
                    push.manda(p["username"], speciale["titolo"], speciale["corpo"], url="/chat")
                elif (speciale.get("extra") or {}).get("chiamata") and push.sottoscrizioni_di(p["username"]):
                    # «Jack ti chiama» squilla una volta sola: prima la si prenota, poi parte. Mandandola prima, due
                    # server accesi insieme (durante un aggiornamento) facevano squillare il telefono due volte.
                    if promemoria.completa(p) and not push.manda(p["username"], speciale["titolo"], speciale["corpo"],
                                                                 url=speciale["url"], extra=speciale.get("extra")):
                        print(f"[promemoria] chiamata {p.get('id')} non consegnata a nessun dispositivo", file=sys.stderr)
                elif not speciale or push.manda(p["username"], speciale["titolo"], speciale["corpo"],
                                                url=speciale["url"], extra=speciale.get("extra")):
                    promemoria.completa(p)
            # Se nessun dispositivo l'ha ricevuta resta in attesa: la mostra l'app.
            elif push.manda(p["username"], "Jack", p["testo"], url="/chat"):
                promemoria.completa(p)
                proattivo.segna_evento(p)  # un impegno («visita dal dentista»): domani Jack chiede com'e' andata
        except Exception as exc:  # noqa: BLE001
            print(f"[promemoria] invio di {p.get('id')} fallito: {exc!r}", file=sys.stderr)
    if _ULTIMA_PROVA:  # via dalla memoria quelli che non aspettano piu' (consegnati, visti nell'app, eliminati)
        in_attesa = {str(p.get("id")) for p in scaduti}
        for pid in [k for k in _ULTIMA_PROVA if k not in in_attesa]:
            del _ULTIMA_PROVA[pid]
    return attivita


async def _ciclo_backup() -> None:
    """Ogni ora (app/backup.py): la copia settimanale dei dati a chi l'ha accesa, la ripresa delle eliminazioni di
    account rimaste a meta' e, di notte, la copia di tutto il database. Non rallenta l'avvio."""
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


async def _ciclo_siti() -> None:
    """Ogni dieci minuti: i siti vivi degli utenti (app/siti_vivi.py), cioe' visite da salvare e mesi che cominciano. Niente AI."""
    from . import siti_vivi
    await asyncio.sleep(60)
    while True:
        try:
            await siti_vivi.giro()
        except Exception as exc:  # noqa: BLE001
            print(f"[siti] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(600)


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
    from .web_comune import allarga_thread
    allarga_thread()  # prima di tutto: piu' thread per le attese del database (web_comune.THREAD_ATTESE)
    controllo_avvio.stampa()  # nei log: le impostazioni che mancano sul server pubblico
    asyncio.create_task(asyncio.to_thread(tentativi.carica))  # tentativi sbagliati di prima del riavvio
    if trasloco.attivo():  # server vecchio: i lavori a orario li fa il nuovo (due server li farebbero due volte)
        print(f"[trasloco] server vecchio: le pagine vanno a {trasloco.NUOVO}", file=sys.stderr)
        return
    asyncio.create_task(asyncio.to_thread(_riprendi_lavori_rimasti))  # dopo un arresto improvviso
    asyncio.create_task(_ciclo_promemoria())
    asyncio.create_task(_ciclo_proattivo())
    asyncio.create_task(_ciclo_resta_acceso())
    asyncio.create_task(_ciclo_backup())
    asyncio.create_task(_ciclo_siti())
    team_tavoli.ricorda_ciclo()  # i Tavoli rimasti a meta' ripartono appena qualcuno li apre
    asyncio.create_task(_ciclo_team())
    # Jack sul PC collegato a Jack online (Jack Code dal telefono): si ricollega da solo.
    if collegamento_pc.locale():
        agente_pc.ritrova_browser()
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
    try:
        from . import dispositivi
        dispositivi.salva_in_sospeso()  # i minuti di utilizzo contati in memoria e non ancora salvati
    except Exception as exc:  # noqa: BLE001
        print(f"[dispositivi] salvataggio dei battiti fallito: {exc!r}", file=sys.stderr)


# Render gratuito spegne il server dopo 15 minuti senza visite: con lui si fermerebbero i lavori in
# sottofondo, le risposte che girano ad app chiusa e i promemoria. Il server "si visita da solo"
# (dall'indirizzo pubblico, che e' quello che Render conta) ogni 9 minuti: SEMPRE, anche senza lavoro in
# sospeso, perche' riaccenderlo costa 30-60 secondi a chi apre Jack (cosi' pero' si usano quasi tutte le 750 ore
# gratuite del mese). Prima giravano due cicli uguali: quello vecchio (solo con del lavoro in sospeso, e una
# lettura del database ogni 9 minuti per saperlo) non serviva piu' ed e' stato tolto.
_INTERVALLO_SVEGLIA = 9 * 60


async def _ciclo_resta_acceso() -> None:
    """Render gratis spegne il server dopo 15 minuti senza visite, e riaccenderlo costa 30-60 secondi
    a chi apre Jack. Il «tocco» da GitHub (sveglia.yml) GitHub lo fa partire ogni 3-7 ore, non ogni 10
    minuti: troppo poco. Cosi' il server si tocca da solo ogni 9 minuti passando dall'indirizzo pubblico
    (conta come una visita). Solo su Render: RENDER_EXTERNAL_URL c'e' solo li'."""
    indirizzo = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not indirizzo.startswith("https://"):  # sul PC o sul mini PC non si addormenta nessuno
        return
    if ambiente_prova.attivo():  # il Jack di prova si addormenta: le 750 ore gratuite del mese sono per tutto l'account
        return
    # Un server senza nessuna AI non risponde a nessuno: e' uno dimenticato. Il 22/12/2026 ce n'era uno (jack-ai-hxsi, il
    # primo di tutti) che si toccava da solo giorno e notte: con le sue ore quelle del mese finivano il 29, e Render
    # allora spegne anche il Jack vero.
    from . import provider_ai

    if not (provider_ai.provider_configurati() or config.ANTHROPIC_API_KEY):
        return

    while True:
        await asyncio.sleep(_INTERVALLO_SVEGLIA)
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                await client.get(f"{indirizzo}/salute")
        except Exception:  # noqa: BLE001 - un tocco perso non importa, c'e' il prossimo
            pass


# Le rotte, divise per area (stesso ordine di prima: conta per i percorsi che si somigliano).
from . import rotte_accesso, rotte_legale, rotte_scarica, rotte_connettori, rotte_alexa, rotte_promemoria, rotte_gestione, rotte_utente, rotte_memoria, rotte_voce, rotte_media, rotte_pagamenti, rotte_account, rotte_conversazioni, rotte_code, rotte_pin, rotte_chat, rotte_team, rotte_opere  # noqa: E402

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
app.include_router(rotte_opere.router)

# Un avviso a chi gestisce Jack quando qualcosa si rompe (errori del server, AI, database, pagamenti): app/sentinella.py.
from . import sentinella  # noqa: E402
sentinella.installa(app)
