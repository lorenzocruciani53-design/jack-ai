from __future__ import annotations

import asyncio
import gc
import gzip
import json
import os
import re
import sys
import time
import httpx
from pathlib import Path
from fastapi import Depends, FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import MutableHeaders
from starlette.exceptions import HTTPException as ErroreHttp
from starlette.requests import HTTPConnection

from . import agente_pc, ai_router, argini, backup, collegamento_pc, config, crediti, guida_pulsanti, lavori, moduli, play_store, proattivo, promemoria, push, quotidiano, sito_chiuso, storage, temporanee

# Nomi ripresi qui perche' i test li leggono (o li cambiano) da main.
from . import neuroni, preferenze, regole_pagine, team_tavoli, trasloco, voce  # noqa: F401
from .rotte_accesso import _TENTATIVI_PIN, _ULTIMO_INVIO, _manda_conferma  # noqa: F401
from .rotte_account import _elimina_tutto_di  # noqa: F401
from .rotte_code import _aspetta_online, _avvia_online  # noqa: F401
from .rotte_conversazioni import _e_codice, _segna_codice  # noqa: F401
from .rotte_legale import VERSIONE_LEGALE, _dati_titolare  # noqa: F401
from .rotte_scarica import _ANDROID_PUBBLICATA, _APP_SCARICABILI  # noqa: F401
from .rotte_voce import MAX_RICHIAMI_GIORNO, VOCE_MAX_AL_MINUTO, _RICHIAMI, _VOCE_USO  # noqa: F401
from .web_comune import STATIC, _CorpoNonValido, _IN_CORSO, _LAVORI_IN_CORSO, _TESTI_IN_CORSO  # noqa: F401
from .web_comune import _indirizzo_client, _pagina, pagina_che_non_ce, scalda_sessione  # noqa: F401

# Niente /docs, /redoc, /openapi.json: regalavano a chiunque l'elenco di tutti gli indirizzi interni del server.
# scalda_sessione: prima di ogni rotta il controllo della sessione si fa in un thread, cosi' le rotte async che
# chiamano _require_user trovano la risposta gia' in memoria e non rileggono il database nel ciclo di tutti.
app = FastAPI(title="Jack", docs_url=None, redoc_url=None, openapi_url=None, dependencies=[Depends(scalda_sessione)])

@app.get(guida_pulsanti.SEGNO, include_in_schema=False)
def disegno_della_guida():
    """Il riquadro con la freccia, lo stesso che Jack disegna nei siti (pc_guida.py), per i suoi pulsanti: lo chiede static/guida.js. Sta tra i file di static ma lo scrive
    il server, quindi viene prima della cartella."""
    return Response(guida_pulsanti.segno(), media_type="text/javascript; charset=utf-8")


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
                     "/vendita", "/note-legali", "/condizioni-team", "/elimina-account")
# Le stesse, meno i programmi da scaricare, si aprono anche dall'indirizzo pulito dei social (config.VETRINA).
_IN_VETRINA = frozenset(_PAGINE_PUBBLICHE) - {"/scarica"}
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
    # Finche' Jack non e' aperto «Scarica» rimanda al sito: un indirizzo che porta altrove nella mappa non ci va.
    voci = "".join(f"<url><loc>{escape(base + p)}</loc></url>" for p in _PAGINE_PUBBLICHE if p != "/scarica" or sito_chiuso.aperto())
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{voci}</urlset>',
                    media_type="application/xml", headers={"Cache-Control": "public, max-age=3600"})


# Gli indirizzi corti che le persone scrivono a mano o che finiscono su un biglietto: portano alla pagina giusta.
_CORTI = {"/piani": "/scopri/piani", "/prezzi": "/scopri/piani", "/aiuto": "/scopri/aiuto", "/funzioni": "/scopri/funzioni",
          "/assistenza": "/scopri/aiuto?assistenza=1", "/contatti": "/scopri/aiuto?assistenza=1", "/sicurezza": "/scopri/sicurezza",
          "/novita": "/scopri/novita"}


def _corto(dove: str):
    def vai():
        return RedirectResponse(dove, status_code=302)
    return vai


for _da, _a in _CORTI.items():
    app.add_api_route(_da, _corto(_a), methods=["GET", "HEAD"], include_in_schema=False)


@app.get("/.well-known/security.txt", include_in_schema=False)
def sicurezza_contatti(request: Request):
    """Dove scrivere se si trova un problema di sicurezza (RFC 9116): chi lo trova cerca questo file, non una pagina."""
    from datetime import datetime, timedelta, timezone
    from . import accesso_esterno
    base = accesso_esterno.indirizzo_base(request)
    scade = (datetime.now(timezone.utc) + timedelta(days=180)).strftime("%Y-%m-%dT00:00:00Z")
    contatti = ([f"mailto:{config.SUPPORTO_EMAIL}"] if config.SUPPORTO_EMAIL else []) + [f"{base}/scopri/aiuto?assistenza=1"]
    return Response("".join(f"Contact: {c}\n" for c in contatti) + f"Expires: {scade}\nPreferred-Languages: it, en\n"
                    f"Canonical: {base}/.well-known/security.txt\n", media_type="text/plain; charset=utf-8")


class _LimiteCorpo:
    """Nessuna richiesta oltre 100 MB: un caricamento enorme riempirebbe la memoria del server (512 MB su Render) e
    lo farebbe cadere per tutti. Vale anche per chi non dice la lunghezza (chunked). E 100 MB solo dove arrivano
    davvero dei file: per tutto il resto (moduli, JSON) il massimo e' 1 MB, e 64 KB per chi non ha un accesso firmato
    da Jack (login, registrazione)."""

    MASSIMO = 100 * 1024 * 1024  # le foto partono gia' ridotte; i file grandi vanno dritti nell'archivio R2
    MASSIMO_NORMALE = 1024 * 1024  # il JSON piu' grande dell'app (foto del profilo, un file di Jack Code) sta sotto i 400 KB
    MASSIMO_DA_FUORI = 64 * 1024   # chi non e' entrato scrive solo un'email, una password, una prenotazione: poche righe
    ALTRI_SERVIZI = ("/api/pagamenti/", "/alexa")  # qui scrivono Stripe e Amazon, che non hanno un accesso: il massimo normale
    SENZA_ACCESSO = ("/api/password-dimenticata", "/api/reset-password", "/api/assistenza/sito", "/api/avvisami/sito")  # delle /api, quelle per chi non riesce a entrare
    # Le sole rotte che ricevono file: chat con allegati, voce da trascrivere, file del Team. Tutte vogliono l'accesso.
    CON_FILE = ("/api/chat", "/api/voce/trascrivi", "/api/team/logo", "/api/team/file", "/api/team/storico")
    CON_FILE_INIZIO = ("/api/team/importa/",)
    SUL_DISCO = ("/api/chat", "/api/voce/trascrivi")   # di queste, quelle che i file li mettono sul disco: le altre li tengono in memoria
    # Un po' piu' del normale, sempre e solo con l'accesso. L'editor di Jack Code salva file di testo fino a 2 milioni
    # di caratteri (rotte_code.py). Le schede del Team: una foto scattata senza rete resta dentro la scheda (fino a 8
    # foto gia' rimpicciolite, static/team-schede.js) e puo' partire insieme a lei.
    CON_TESTO_LUNGO = {"/api/code/editor": 10 * 1024 * 1024, "/api/temporanee/tieni": 10 * 1024 * 1024}
    CON_TESTO_LUNGO_INIZIO = {"/api/team/righe/": 16 * 1024 * 1024, "/api/temporanee/file/": 20 * 1024 * 1024}
    # Quello che si scrive resta nel database, che e' di tutti: si conta (argini.NEL_DATABASE). Il corpo di queste no: o non lascia
    # niente, o quello che lascia si conta dove si salva.
    NON_RESTA = ("/api/chat", "/api/codice/", "/api/code/", "/api/voce/", "/api/lavagna/", "/api/interprete/", "/api/team/", "/api/temporanee/")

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
    DURATA_DA_FUORI = 30   # chi non e' entrato manda poche righe
    A_RILENTO = 3       # chi ci mette di piu', alla fine si riguarda se e' ancora dentro

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app({**scope, "jack_filo": receive} if scope["type"] == "websocket" else scope, receive, send)
        scope["jack_presa"] = getattr(getattr(send, "__self__", None), "transport", None)   # per _InFila._presa: il collegamento vero
        massimo, senza_accesso = self._massimo(scope)
        # Il primo, se ne arrivano due: e' quello che guarda chi apre il modulo.
        tipo = next((v for k, v in scope.get("headers") or [] if k == b"content-type"), b"").strip().lower()
        if b"urlencoded" in tipo:   # un modulo senza file: poche righe, anche dove i file si possono mandare
            massimo = min(massimo, self.MASSIMO_NORMALE)
        troppo = self._troppo(massimo, senza_accesso)
        intestazioni = dict(scope.get("headers") or [])
        lunghezza = intestazioni.get(b"content-length", b"")
        if lunghezza.isdigit() and int(lunghezza) > massimo:
            return await self._rifiuta(send, *troppo)
        percorso, metodo = scope.get("path") or "", scope.get("method") or "GET"
        scrive = _chi_firma(scope) if percorso.startswith("/api/") else ""
        argini.CHI.set(scrive)   # il Jack del PC non ha la fila
        aperti = moduli.Aperti()
        moduli.DELLA_RICHIESTA.set(aperti)
        resta = bool(scrive) and metodo in ("POST", "PUT", "PATCH") and not percorso.startswith(self.NON_RESTA)
        if scrive and metodo not in ("GET", "HEAD", "OPTIONS"):
            crescite = [(argini.RISCRITTO, 0)]
            if metodo != "DELETE":   # finito lo spazio di oggi si cancella ancora: serve a fare posto
                crescite.append((argini.NEL_DATABASE, int(lunghezza) if resta and lunghezza.isdigit() else 0))
            for crescita, peso in crescite:
                if crescita.pieno(scrive, peso) and await asyncio.to_thread(crescita.basta, scrive, peso):
                    return await self._rifiuta(send, 429, crescita.perche)
            argini.NEL_DATABASE.somma(1024, scrive)   # anche una chat vuota occupa una riga
        # Cento caricamenti da 100 MB insieme non devono riempire ne' il disco (dove Starlette tiene i file dei moduli) ne' la
        # memoria (tutti gli altri corpi): si contano mentre arrivano, tutti insieme e per ogni persona.
        sul_disco = percorso in self.SUL_DISCO and tipo.startswith(b"multipart/")
        conto = argini.DA_FUORI if not scrive else argini.SU_DISCO if sul_disco else argini.IN_MEMORIA
        chi = "" if metodo in ("GET", "HEAD", "OPTIONS") else scrive or f"rete:{_indirizzo_client(HTTPConnection(scope))}"
        letti, contati, arrivata, iniziata, rifiuto = 0, 0, False, False, None
        cominciata = time.monotonic()
        scadenza = cominciata + (self.DURATA if scrive else self.DURATA_DA_FUORI)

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
            if arrivata and resta:
                argini.NEL_DATABASE.somma(letti, scrive)
            if letti > massimo:
                rifiuto = troppo
            elif letti > self.MASSIMO_DA_FUORI and not conto.aggiungi(letti - contati, chi):
                rifiuto = 503, argini.TROPPI_FILE
            elif letti > self.MASSIMO_DA_FUORI:
                contati = letti
            if (arrivata and not rifiuto and scrive and time.monotonic() - cominciata > self.A_RILENTO and percorso.startswith("/api/")
                    and percorso not in self.SENZA_ACCESSO and not await asyncio.to_thread(_ancora_dentro, scope)):
                # Le rotte guardano chi e' prima di leggere il corpo: buttato fuori con «Esci da tutti» mentre lo mandava un pezzo alla
                # volta, uno finiva lo stesso quello che aveva cominciato, anche un quarto d'ora dopo.
                rifiuto = 401, "non autenticato"
            if rifiuto:
                raise _CorpoRifiutato()
            return messaggio

        async def manda(messaggio):
            nonlocal iniziata
            if (rifiuto or aperti.rifiuto) and not iniziata:
                return  # la rotta direbbe solo «corpo illeggibile»: il motivo vero parte qui sotto
            if messaggio["type"] == "http.response.start":
                iniziata = True
                libera()  # chi risponde ha gia' letto tutto
            await send(messaggio)

        try:
            await self.app(scope, ricevi, manda)
        except Exception:
            if not (rifiuto or aperti.rifiuto):
                raise
        finally:
            libera()
            aperti.lascia()
        if (rifiuto or aperti.rifiuto) and not iniziata:
            await self._rifiuta(send, *(rifiuto or aperti.rifiuto))

    @classmethod
    def _troppo(cls, massimo: int, senza_accesso: bool) -> tuple[int, str]:
        if senza_accesso:
            # Un file mandato da chi non e' (piu') dentro: la stessa risposta che darebbe la rotta, senza leggerlo.
            return 401, "non autenticato"
        return 413, "File troppo grande (massimo 100 MB in tutto)." if massimo == cls.MASSIMO else "Richiesta troppo grande."

    @staticmethod
    async def _rifiuta(send, stato: int, motivo: str, chiude: bool = False) -> None:
        # «limite_allegati»: la chat rimette il messaggio nella casella e mostra il motivo, invece di perderlo.
        corpo = json.dumps({"error": motivo, **({"limite_allegati": True} if stato in (408, 413, 429, 503) else {})}, ensure_ascii=False).encode()
        await send({"type": "http.response.start", "status": stato,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(corpo)).encode()),
                                *([(b"connection", b"close")] if chiude else [])]})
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


class _InFila:
    """Una persona sola non puo' far fare a Jack cento cose nello stesso momento: ha i suoi turni (argini.Turni), e quello che
    chiede in piu' aspetta. Chi non e' entrato conta per la rete da cui chiama. Una risposta grande resta in memoria finche' chi l'ha
    chiesta non l'ha ricevuta tutta: si conta anche quella, e chi la riceve troppo piano la perde."""

    # Che cosa si chiede -> i turni di quella persona, e quelli di tutti insieme se ce ne sono.
    CORSIE = [
        (re.compile(r"/static/"), argini.FILE_DELL_APP, None),
        (re.compile(r"/alexa|/api/pagamenti/"), argini.DEI_SERVIZI, None),
        (re.compile(r"/media/|/api/team/(?:file|documenti)/|/p/[^/]+/pdf"), argini.DI_FILE, None),
        (re.compile(r"/api/(?:conversations/[^/]+(?:/messages|/scheda)?|condivisi/[^/]+|cerca|cancella-chat|codice/[^/]+/zip)/?$"),
         argini.DI_TESTI, argini.TUTTI_I_TESTI),
        (re.compile(r"/api/(?:team/)?esporta(?:/|$)"), argini.DI_COPIE, argini.TUTTE_LE_COPIE),
        (re.compile(r"/api/(?:conversations/?$|team/(?:righe/|(?:documenti|scelte|resoconto|oggi)/?$))"), argini.DI_ELENCHI, None),
        # Solo queste: l'anteprima di Code e i file da scaricare aspettano altri, e non occupano il processore.
        (re.compile(r"/(?:chat|code|team|(?:scopri|scarica|reset-password)(?:/[^/]*)?|password-dimenticata|privacy|termini|cookie|vendita|"
                    r"note-legali|condizioni-team|elimina-account|sitemap\.xml)?$"), argini.PAGINE, None),
    ]
    PESANTI = (argini.DI_FILE, argini.DI_TESTI, argini.DI_COPIE)
    # I file dell'app pesano poco e sono di tutti.
    DELL_APP = "/static/"
    # Le chiamate di Amazon e di Stripe arrivano dalla stessa rete, per persone diverse: il traffico della giornata non le ferma.
    SEMPRE = ("/salute", "/alexa", "/api/pagamenti/")
    TROPPE = "Troppe richieste tutte insieme: riprova tra un minuto."
    GRANDE = 256 * 1024
    PEZZO = 128 * 1024
    LENTA = 50_000       # byte al secondo: un telefono con poca rete fa meglio
    FERMA = 120          # secondi senza prendere nemmeno un pezzo piccolo: non c'e' piu' nessuno
    DURATA_FILE = 600    # secondi. Un video in pausa tiene il suo file sul disco: oltre, il browser lo richiede da dov'era

    def __init__(self, app_asgi):
        self.app = app_asgi
        self.sconosciuti = 0   # richieste aperte adesso da chi non e' entrato

    async def __call__(self, scope, receive, send):
        percorso = scope.get("path") or ""
        if scope["type"] != "http" or collegamento_pc.locale() or percorso == "/salute":   # con /salute Render vede se Jack e' vivo
            return await self.app(scope, receive, send)
        dell_app, sempre = percorso.startswith(self.DELL_APP), percorso.startswith(self.SEMPRE)
        # I file dell'app contano per la rete: non si va a guardare la firma per ognuno.
        chi = "" if dell_app else _chi_firma(scope)
        chi = chi or f"rete:{_indirizzo_client(HTTPConnection(scope))}"
        corsia, di_tutti = next(((sua, tutti) for quali, sua, tutti in self.CORSIE if quali.match(percorso)), (argini.RICHIESTE, None))
        turni, usciti, sconosciuto = [], 0, chi.startswith("rete:")
        if sconosciuto and self.sconosciuti >= argini.DI_SCONOSCIUTI and not (dell_app and _chi_firma(scope)):
            return await _LimiteCorpo._rifiuta(send, 503, self.TROPPE, chiude=True)
        self.sconosciuti += sconosciuto

        async def conta(messaggio) -> None:
            nonlocal usciti
            usciti += len(messaggio.get("body") or b"") if messaggio["type"] == "http.response.body" else argini.TESTATE
            if usciti > 2**20:   # un file lungo conta mentre parte
                argini.IN_GIRO.somma(usciti, chi)
                usciti = 0
            await send(messaggio)

        def lascia(ne_restano: int = 0) -> None:
            while len(turni) > ne_restano:
                turni.pop()()
        try:
            finito = "" if sempre else await self._finito(chi, dell_app or corsia in self.PESANTI)
            if finito and dell_app and _chi_firma(scope):   # la rete e' anche di altri: chi e' entrato conta per se'
                chi = _chi_firma(scope)
                finito = await self._finito(chi, True)
            if finito:
                return await _LimiteCorpo._rifiuta(conta, 429, finito)
            argini.CHI.set(chi)
            play_store.segna(scope)
            try:
                turni.append(await corsia.entra(chi))
                if di_tutti:
                    turni.append(await di_tutti.entra(""))
            except argini.TroppeInsieme:
                return await _LimiteCorpo._rifiuta(conta, 503, self.TROPPE, chiude=True)
            await self._a_misura(scope, receive, conta, chi, corsia is argini.DI_FILE, lascia)
            await self._presa(scope.get("jack_presa"), chi)
        except TimeoutError:   # chi l'ha chiesta non la prende: chiudere e basta terrebbe in memoria quello che manca
            presa = scope.get("jack_presa")
            if presa and presa.get_write_buffer_size():
                presa.abort()
            raise
        finally:
            lascia()
            self.sconosciuti -= sconosciuto
            argini.IN_GIRO.somma(usciti, chi)

    @staticmethod
    async def _finito(chi: str, pesante: bool) -> str:
        """Perche' `chi` per oggi si ferma, se ha usato tutto il suo traffico. Le cose piccole passano ancora per un po'."""
        peso = argini.PICCOLO + 1 if pesante else 0
        for crescita in (argini.IN_GIRO, argini.RILETTO):
            if crescita.pieno(chi, peso) and await asyncio.to_thread(crescita.basta, chi, peso):
                return crescita.perche
        return ""

    async def _presa(self, collegamento, chi: str) -> None:
        """Quando Jack ha finito, gli ultimi pezzi possono essere ancora qui: finche' non sono partiti il turno resta occupato. Quasi
        sempre sono gia' partiti, e non si aspetta niente."""
        restano = collegamento.get_write_buffer_size() if collegamento else 0
        if not restano:
            return
        contati, ancora, adesso = restano, argini.IN_USCITA.aggiungi(restano, chi), asyncio.get_running_loop().time
        try:
            attesa, scadenza = 0.02, adesso() + self.FERMA
            while ancora and restano and adesso() < scadenza:
                await asyncio.sleep(attesa)
                attesa, prima, restano = min(1, attesa * 1.5), restano, collegamento.get_write_buffer_size()
                if restano < prima:
                    scadenza = adesso() + self.FERMA
            if restano:
                collegamento.abort()
        finally:
            if ancora:
                argini.IN_USCITA.togli(contati, chi)

    async def _a_misura(self, scope, receive, send, chi: str, di_file: bool, lascia) -> None:
        inizio, chiusa, scadenza, adesso = None, False, float("inf"), asyncio.get_running_loop().time

        async def consegna(messaggio) -> None:
            async with asyncio.timeout_at(min(scadenza, adesso() + self.FERMA)):
                await send(messaggio)

        async def spedisci(messaggio) -> None:
            nonlocal inizio, chiusa, scadenza
            if messaggio["type"] == "http.response.start":
                testate = {k.lower(): v for k, v in messaggio.get("headers") or []}
                in_diretta = testate.get(b"content-type", b"").startswith(b"text/event-stream")
                # Pronta: lascia il turno di tutti, e tiene il suo finche' non e' partita. Una risposta in diretta (dura minuti) e un
                # file (che in memoria non c'e') lasciano anche quello.
                lascia(0 if di_file or in_diretta else 1)
                if di_file:
                    scadenza = adesso() + self.DURATA_FILE
                lunga = testate.get(b"content-length", b"")
                if lunga.isdigit() and int(lunga) > self.GRANDE:
                    inizio = messaggio   # parte insieme al primo pezzo, quando si vede se c'e' posto
                else:
                    await consegna(messaggio)
                return
            corpo, prima, inizio = messaggio.get("body") or b"", inizio, None
            if len(corpo) <= self.GRANDE:
                if prima:
                    await consegna(prima)
                return await consegna(messaggio)
            if not argini.IN_USCITA.aggiungi(len(corpo), chi):
                chiusa = True
                if prima:
                    await _LimiteCorpo._rifiuta(send, 503, "Stanno partendo troppe cose insieme: riprova tra un minuto.")
                return
            try:
                async with asyncio.timeout(60 + len(corpo) / self.LENTA):
                    if prima:
                        await send(prima)
                    for da in range(0, len(corpo), self.PEZZO):
                        ancora = da + self.PEZZO < len(corpo) or bool(messaggio.get("more_body"))
                        await send({"type": "http.response.body", "body": bytes(memoryview(corpo)[da:da + self.PEZZO]), "more_body": ancora})
            finally:
                argini.IN_USCITA.togli(len(corpo), chi)

        async def manda(messaggio) -> None:
            nonlocal chiusa
            if not chiusa:
                try:
                    await spedisci(messaggio)
                except TimeoutError:
                    chiusa = True   # a meta': il server chiude il collegamento
        await self.app(scope, receive, manda)


def _accesso_firmato(scope) -> bool:
    return bool(_chi_firma(scope))


def _chi_firma(scope) -> str:
    if "jack_chi" not in scope:   # lo chiedono in piu' punti della stessa richiesta
        scope["jack_chi"] = _leggi_firma(scope)
    return scope["jack_chi"]


def _ancora_dentro(scope) -> bool:
    """L'accesso della richiesta vale adesso? Puo' leggere il database."""
    from . import auth
    return bool(auth.read_session(HTTPConnection(scope).cookies.get(auth.COOKIE_NAME, "")))


def _leggi_firma(scope) -> str:
    """Di chi e' il cookie di accesso della richiesta, se e' firmato da Jack e non scaduto. Solo la firma (un conto veloce, niente
    database): se l'accesso vale davvero lo controlla poi la rotta, qui serve solo a non far caricare 100 MB a chi
    non e' nemmeno entrato."""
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
    """Comprime le risposte intere alle GET (pagine, js, css, json). Quelle che arrivano parola per parola (la chat, la diretta) no:
    resterebbero trattenute. E nemmeno foto, video e file da scaricare, che sono gia' compressi.
    Comprimere occupa il processore, che e' di tutti: i file dell'app si comprimono una volta sola, e le risposte grandi in un
    thread. Prima, mentre comprimeva una chat lunghissima, Jack restava fermo per tutti."""

    MINIMO, IN_UN_THREAD, MASSIMO = 800, 32 * 1024, 16 * 1024 * 1024
    GIA_COMPRESSI = ("image/", "video/", "audio/", "font/woff", "text/event-stream", "application/zip", "application/pdf",
                     "application/octet-stream", "application/vnd.")

    def __init__(self, app_asgi):
        self.app = app_asgi
        self._fatti: dict[tuple[str, str], bytes] = {}   # (file dell'app, la sua impronta) -> compresso

    def _si_comprime(self, testate: MutableHeaders) -> bool:
        lunga, tipo = testate.get("content-length", ""), testate.get("content-type", "").lower()
        return (lunga.isdigit() and self.MINIMO <= int(lunga) <= self.MASSIMO and "content-encoding" not in testate
                and "content-disposition" not in testate and (tipo.startswith("image/svg") or not tipo.startswith(self.GIA_COMPRESSI)))

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "GET" or scope["path"].startswith("/media/") or not any(
                k.lower() == b"accept-encoding" and b"gzip" in v.lower() for k, v in scope.get("headers") or []):
            return await self.app(scope, receive, send)
        inizio, testate, pezzi = None, None, []

        async def manda(messaggio):
            nonlocal inizio, testate
            if messaggio["type"] == "http.response.start" and messaggio["status"] == 200:
                testate = MutableHeaders(raw=list(messaggio.get("headers") or []))
                if self._si_comprime(testate):
                    inizio = messaggio   # parte insieme al corpo, quando si sa quanto e' lungo
                    return
            if inizio is None or messaggio["type"] != "http.response.body":
                return await send(messaggio)
            pezzi.append(messaggio.get("body") or b"")
            if messaggio.get("more_body"):
                return
            corpo = await self._compresso(scope["path"], testate.get("etag", ""), b"".join(pezzi))
            pezzi.clear()
            testate["Content-Encoding"], testate["Content-Length"] = "gzip", str(len(corpo))
            testate.add_vary_header("Accept-Encoding")
            await send({**inizio, "headers": testate.raw})
            await send({"type": "http.response.body", "body": corpo})
        await self.app(scope, receive, manda)

    async def _compresso(self, percorso: str, impronta: str, corpo: bytes) -> bytes:
        chiave = (percorso, impronta) if impronta and percorso.startswith("/static/") else None
        fatto = self._fatti.get(chiave) if chiave else None
        if fatto is None:
            fatto = gzip.compress(corpo, 6) if len(corpo) < self.IN_UN_THREAD else await asyncio.to_thread(gzip.compress, corpo, 6)
            if chiave:
                if len(self._fatti) >= 500:   # file cambiati tante volte senza ripartire: solo sul PC di chi programma
                    self._fatti.clear()
                self._fatti[chiave] = fatto
        return fatto


from . import ambiente_prova  # noqa: E402
ambiente_prova.aggancia(app)  # Jack di prova: striscia in alto e robots.txt chiuso (prima della compressione)
app.add_middleware(_GzipSenzaStreaming)
app.add_middleware(_InFila)  # fuori dalla compressione: conta quello che parte davvero
argini.conta_il_traffico(config.SUPABASE_URL)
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
        return pagina_che_non_ce()
    if exc.status_code == 405 and _la_apre_una_persona(request):
        # Un indirizzo che serve solo ai moduli: dopo una password sbagliata nella barra resta /login, e chi riapriva la
        # scheda leggeva «Method Not Allowed». Si torna all'accesso (o in Jack, per chi e' gia' dentro).
        return RedirectResponse("/?modo=registrati" if request.url.path == "/registrati" else "/", status_code=303)
    return await http_exception_handler(request, exc)


@app.exception_handler(Exception)
async def _non_e_andata(request: Request, exc: Exception):
    """Il database che non risponde, o un errore nostro, mentre una persona apre una pagina o preme un pulsante (il link di un'email, il
    «Sì, sono io»): cosa fare, non «Internal Server Error». Nei log l'errore resta com'era. Le chiamate dell'app, come sempre."""
    if ("text/html" in request.headers.get("accept", "") and not f"{request.url.path}/".startswith(_SENZA_PAGINA)
            and not (config.HOST_APP and request.url.hostname == config.HOST_APP)):
        from .web_comune import pagina_piccola
        risposta = pagina_piccola("Riprova tra un attimo", '<p class="a-sotto">Non sono riuscito a finire. Torna indietro e riprova.</p>')
        risposta.status_code = 500
        return risposta
    return PlainTextResponse("Internal Server Error", status_code=500)


@app.middleware("http")
async def _trasloco(request: Request, call_next):
    """Sul server vecchio (JACK_TRASLOCO impostato) le pagine aperte dal browser passano al server nuovo."""
    if trasloco.da_spostare(request):
        return trasloco.rinvio(request)
    if trasloco.da_inoltrare(request):  # l'app Android vecchia: le chiamate le fa il server nuovo (PC, chat in corso)
        return await trasloco.inoltra(request)
    return await call_next(request)


@app.get("/trasloco", include_in_schema=False)
def _arrivo_dal_trasloco(vai: str = "/chat"):
    """Sul server nuovo: chi arriva dal vecchio va dove stava. L'accesso portato nell'indirizzo («t») non si guarda (trasloco.py)."""
    return RedirectResponse(trasloco.percorso_sicuro(vai), status_code=303)


@app.middleware("http")
async def _solo_app_sul_loro_dominio(request: Request, call_next):
    """Sul dominio delle app pubblicate (config.HOST_APP) ci sono solo /app/... e i siti vivi /s/...: niente accesso, chat o API di Jack."""
    if config.HOST_APP and request.url.hostname == config.HOST_APP and not request.url.path.startswith(("/app/", "/s/", "/static/icons/", "/static/app-online.js")):
        return Response("Non trovato", status_code=404)
    return await call_next(request)


@app.middleware("http")
async def _intestazioni_sicurezza(request: Request, call_next):
    risposta = await call_next(request)
    risposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    risposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    risposta.headers.setdefault("Referrer-Policy", "same-origin")
    # Nelle pagine gira solo il codice di Jack (regole_pagine.py); quelle con regole proprie (app pubblicate, anteprime) le tengono.
    if "content-security-policy" not in risposta.headers:
        cornici = "'none'" if risposta.headers["x-frame-options"] == "DENY" else "'self'"
        risposta.headers["Content-Security-Policy"] = (
            regole_pagine.pagina(request.headers.get("host", ""), cornici, vetrina=request.url.path in _IN_VETRINA) if risposta.headers.get("content-type", "").startswith("text/html")
            else f"object-src 'none'; base-uri 'self'; frame-ancestors {cornici}")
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
        await asyncio.to_thread(neuroni.salva)
        await asyncio.sleep(promemoria.attesa(_INTERVALLO_PROMEMORIA_SECONDI))


async def _esegui_attivita(p: dict) -> None:
    """All'ora stabilita Jack fa il lavoro richiesto e lo lascia in una chat nuova (mai sul computer)."""
    from . import compiti, sono_io
    user, richiesta = p["username"], promemoria.da_eseguire(p)
    sono_io.DA_SOLO.set((user, ""))
    ripresa = lavori.da_riprendere(richiesta)
    if ripresa:  # un lavoro in sottofondo interrotto da un riavvio del server: riparte
        try:
            await lavori.riprendi(user, *ripresa)
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] ripresa fallita: {exc!r}", file=sys.stderr)
        return
    from . import riparte
    try:
        if await riparte.esegui(p):  # un messaggio che aspettava il limite, o una notifica rimandata a stamattina
            return
    except Exception as exc:  # noqa: BLE001 - la riga e' ancora li': si riprova tra dieci minuti
        print(f"[riparte] {p.get('id')}: {exc!r}", file=sys.stderr)
        return
    # Compiti di notte (app/compiti.py): «avvisami se…» tace finché la condizione non è vera; il buongiorno resta pronto per Alexa
    tipo, condizione, compito, scadenza = compiti.leggi(richiesta)
    if tipo == "sorveglia" and compiti.scaduta(scadenza):
        await asyncio.to_thread(promemoria.elimina, user, p["id"])
        return
    if await riparte.rimanda(user, p, compito, tipo == "sorveglia"):  # limite finito: si fa quando riparte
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
    pagamento non lavora mai). A limite finito l'attivita' aspetta che riparta (riparte.rimanda, prima di qui).
    True = tolto (se poi l'attivita' fallisce, torna indietro)."""
    try:
        if await asyncio.to_thread(crediti._piano, user) == "gratis":   # a gradini (gratis.py) invece il modello a pagamento lavora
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
_TROPPO_VECCHIO = 3 * 24 * 3600  # e da qui in poi nemmeno all'avvio: chi accende le notifiche riceveva insieme quelli di mesi
_ULTIMA_PROVA: dict[str, float] = {}  # promemoria -> quando si e' provata l'ultima volta (dopo la prima ora)
_ALLA_SUA_ORA: dict[str, str] = {}    # promemoria che si ripete e che nessuno riceve da giorni -> la sua prossima volta


def _da_riprovare(p: dict) -> bool:
    """La notifica di un promemoria scaduto e non ancora consegnato: si prova in questo giro? Chi non ha le notifiche
    accese costava una lettura del database al minuto, per sempre. Ora: a ogni giro per la prima ora, poi una volta
    l'ora per un giorno, poi basta (resta una prova sola a ogni avvio del server, per quelli scaduti mentre era
    spento, se non sono troppo vecchi). Uno che si ripete si prova anche dopo, quando torna la sua ora: se no chi
    accende le notifiche riceveva «la medicina delle 8» quando capitava, al primo riavvio del server. Intanto il
    promemoria resta in attesa: lo mostra l'app appena la si apre (promemoria.dovuti)."""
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
    if scaduto_da > _RIPROVA_FINO_A and promemoria.ripetizione(p):
        tocca = _ALLA_SUA_ORA.get(pid)
        if tocca and datetime.fromisoformat(tocca) > datetime.now(timezone.utc):
            return False
        _ALLA_SUA_ORA[pid] = promemoria.prossima_volta(p)
        return bool(tocca)
    if scaduto_da > _TROPPO_VECCHIO:
        return False
    ultima = _ULTIMA_PROVA.get(pid)
    if ultima is not None and (scaduto_da > _RIPROVA_FINO_A or adesso - ultima < _RIPROVA_POI_OGNI):
        return False
    _ULTIMA_PROVA[pid] = adesso
    return True


def _manda_promemoria(p: dict) -> dict | None:
    """Uno scaduto: la notifica parte, o torna indietro se e' un'attivita' da eseguire."""
    # Ogni promemoria per conto suo: uno che fallisce non deve bloccare gli altri
    # (prima tornava primo in coda ogni minuto e fermava tutti quelli dopo).
    try:
        if promemoria.da_eseguire(p):
            if promemoria.completa(p):  # prima la prenotazione: non si esegue due volte
                return p
        # Scaduto da piu' di un'ora e nessun dispositivo l'ha mai ricevuto: non si riprova a ogni giro.
        elif not _da_riprovare(p):
            return None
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
        elif push.manda(p["username"], "Jack", promemoria.testo_chiaro(p), url="/chat"):
            promemoria.completa(p)
            proattivo.segna_evento(p)  # un impegno («visita dal dentista»): domani Jack chiede com'e' andata
    except Exception as exc:  # noqa: BLE001
        print(f"[promemoria] invio di {p.get('id')} fallito: {exc!r}", file=sys.stderr)
    return None


def _manda_promemoria_scaduti() -> list[dict]:
    """Ogni utente per conto suo: il computer di uno che non risponde non fa aspettare la medicina di un altro (30/12/2026).
    Quelli dello stesso utente uno dopo l'altro; e si torna solo a lavoro finito, cosi' il giro dopo non riprende un promemoria ancora in viaggio (sarebbe una notifica doppia)."""
    import contextvars
    from concurrent.futures import ThreadPoolExecutor
    # I piu' recenti per primi: quelli vecchi rimasti in attesa non fanno aspettare chi deve suonare adesso.
    scaduti = sorted(promemoria.scaduti(), key=lambda p: str(p.get("quando") or ""), reverse=True)
    di_chi: dict[str, list[dict]] = {}
    for p in scaduti:
        di_chi.setdefault(str(p.get("username")), []).append(p)
    if len(di_chi) < 2:
        fatti = [_manda_promemoria(p) for p in scaduti]
    else:
        with ThreadPoolExecutor(max_workers=min(8, len(di_chi)), thread_name_prefix="promemoria") as fili:
            giri = [fili.submit(contextvars.copy_context().run, lambda suoi=suoi: [_manda_promemoria(p) for p in suoi]) for suoi in di_chi.values()]
            fatti = [x for g in giri for x in g.result()]
    attivita = [p for p in fatti if p]
    if _ULTIMA_PROVA or _ALLA_SUA_ORA:  # via dalla memoria quelli che non aspettano piu' (consegnati, visti nell'app, eliminati)
        in_attesa = {str(p.get("id")) for p in scaduti}
        for memoria in (_ULTIMA_PROVA, _ALLA_SUA_ORA):
            for pid in [k for k in memoria if k not in in_attesa]:
                del memoria[pid]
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


async def _ciclo_progetti() -> None:
    """Ogni dieci minuti: i progetti di cui si e' parlato, da ricontrollare anche se nessuno apre la pagina (app/progetti_soli.py)."""
    from . import progetti_soli
    await asyncio.sleep(240)
    while True:
        try:
            await progetti_soli.giro()
        except Exception as exc:  # noqa: BLE001
            print(f"[progetti] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(600)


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
    from . import controllo_avvio, guida_strade, tentativi
    from .web_comune import allarga_thread
    allarga_thread()  # prima di tutto: piu' thread per le attese del database (web_comune.THREAD_ATTESE)
    argini.allaccia()  # la cintura: chi chiede troppa memoria riceve un errore, e Jack non cade per tutti
    # Quello che c'e' dall'inizio resta per sempre: Python non lo riguarda piu' a ogni pulizia della memoria, che cosi' e' istantanea
    # (prima fermava tutti per un attimo) e puo' farla piu' spesso.
    gc.collect()
    gc.freeze()
    gc.collect()
    controllo_avvio.stampa()  # nei log: le impostazioni che mancano sul server pubblico
    asyncio.create_task(asyncio.to_thread(tentativi.carica))  # tentativi sbagliati di prima del riavvio
    asyncio.create_task(asyncio.to_thread(neuroni.carica))  # quanta quota gratuita era gia' usata prima del riavvio
    asyncio.create_task(asyncio.to_thread(ai_router.manuale.prepara))  # i fatti controllati: la prima domanda li trova gia' letti
    asyncio.create_task(asyncio.to_thread(guida_strade._elenco))  # i nomi dei siti: se no il primo messaggio dopo un riavvio tiene fermi tutti per mezzo secondo (31/12/2026)
    if trasloco.attivo() and not trasloco.stesso_server():  # server vecchio: i lavori a orario li fa il nuovo (due server li farebbero due volte)
        print(f"[trasloco] server vecchio: le pagine vanno a {trasloco.NUOVO}", file=sys.stderr)
        return
    asyncio.create_task(asyncio.to_thread(_riprendi_lavori_rimasti))  # dopo un arresto improvviso
    asyncio.create_task(temporanee.tieni_pulito())
    asyncio.create_task(_ciclo_promemoria())
    asyncio.create_task(_ciclo_proattivo())
    asyncio.create_task(_ciclo_progetti())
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
    try:
        from . import uso_gratis
        uso_gratis.segna()  # le risposte gratuite di oggi: il conto non riparte da zero
    except Exception as exc:  # noqa: BLE001
        print(f"[uso-gratis] conti non salvati: {exc!r}", file=sys.stderr)
    neuroni.salva(subito=True)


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
from . import rotte_accesso, rotte_legale, rotte_scarica, rotte_connettori, rotte_alexa, rotte_promemoria, rotte_gestione, rotte_utente, rotte_memoria, rotte_voce, rotte_media, rotte_pagamenti, rotte_account, rotte_conversazioni, rotte_code, rotte_pin, rotte_chat, rotte_schermo, rotte_team, rotte_opere, rotte_progetti, rotte_temporanee  # noqa: E402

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
app.include_router(rotte_schermo.router)
app.include_router(rotte_team.router)
app.include_router(rotte_opere.router)
app.include_router(rotte_progetti.router)
app.include_router(rotte_temporanee.router)

# Un avviso a chi gestisce Jack quando qualcosa si rompe (errori del server, AI, database, pagamenti): app/sentinella.py.
from . import sentinella  # noqa: E402
sentinella.installa(app)
