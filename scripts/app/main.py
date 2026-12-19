from __future__ import annotations

import asyncio
import base64
import html
import contextlib
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import re
import sys
import time

import httpx
from datetime import datetime, timedelta, timezone
from pathlib import Path

from starlette.concurrency import run_in_threadpool
from fastapi import BackgroundTasks, FastAPI, File, Form, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from . import (
    accesso_esterno, agente_pc, ai_router, alexa, allegati, archivio, assistenza, attachments, auth, backup, gestione, inviti, lavagna, codice, collegamento_pc, condivisioni, config, conferme,
    crediti, connettori, famiglia, quotidiano,
    email_sender,
    immagini, media, memoria, pagamenti, riassunto_chat,
    voce, dispositivi, due_passaggi, lavori, piani, preferenze, promemoria, push, segnalazioni, storage, users,
)

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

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

_RE_ASSET = re.compile(r'(["\'])(/static/[A-Za-z0-9_./-]+\.(?:js|css|png|ico|json))\1')
_IMPRONTE: dict[Path, tuple[float, str]] = {}


def _impronta(file: Path) -> str:
    """Hash breve del contenuto, ricalcolato solo se il file e' cambiato."""
    mtime = file.stat().st_mtime
    salvata = _IMPRONTE.get(file)
    if salvata and salvata[0] == mtime:
        return salvata[1]
    valore = hashlib.sha1(file.read_bytes()).hexdigest()[:10]
    _IMPRONTE[file] = (mtime, valore)
    return valore


def _pagina(nome: str) -> HTMLResponse:
    """Serve una pagina con gli asset in versione "?v=<hash>": il browser li tiene in cache
    per un anno senza richiederli al server a ogni apertura, e quando un file cambia
    cambia anche l'indirizzo, quindi non si vede mai una versione vecchia."""
    html = (STATIC / nome).read_text(encoding="utf-8")

    def versiona(m: re.Match) -> str:
        file = STATIC / m.group(2)[len("/static/"):]
        if not file.is_file():
            return m.group(0)
        return f"{m.group(1)}{m.group(2)}?v={_impronta(file)}{m.group(1)}"

    return HTMLResponse(_RE_ASSET.sub(versiona, html), headers={"Cache-Control": "no-cache"})


class _CorpoNonValido(Exception):
    pass


async def _corpo_json(request: Request) -> dict:
    """Corpo JSON della richiesta come dict ({} se vuoto); se malformato o non oggetto → 400, mai un 500."""
    grezzo = await request.body()
    if not grezzo:
        return {}
    try:
        dati = json.loads(grezzo)
    except ValueError:
        raise _CorpoNonValido from None
    if not isinstance(dati, dict):
        raise _CorpoNonValido
    return dati


@app.exception_handler(_CorpoNonValido)
async def _gestisci_corpo_non_valido(request: Request, exc: _CorpoNonValido):
    return JSONResponse({"error": "Richiesta non valida."}, status_code=400)


@app.middleware("http")
async def _intestazioni_sicurezza(request: Request, call_next):
    risposta = await call_next(request)
    risposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    risposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    risposta.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.path.startswith("/static/"):
        # Con "?v=" l'indirizzo cambia a ogni modifica del file: si puo' tenere un anno.
        # Senza (es. sw.js, manifest) il browser ricontrolla ogni volta.
        immutabile = "v" in request.query_params and risposta.status_code == 200
        risposta.headers["Cache-Control"] = "public, max-age=31536000, immutable" if immutabile else "no-cache"
    # Su https (Render, tunnel) i cookie di accesso viaggiano solo su connessioni cifrate.
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").split(",")[0].strip() == "https":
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
            lavori.avvia(user, testo, conv_id)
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


@app.on_event("startup")
async def _avvia_ciclo_promemoria() -> None:
    asyncio.create_task(_ciclo_promemoria())
    asyncio.create_task(_ciclo_sveglia())
    asyncio.create_task(_ciclo_resta_acceso())
    asyncio.create_task(_ciclo_backup())
    # Jack sul PC collegato a Jack online (Jack Code dal telefono): si ricollega da solo.
    if collegamento_pc.locale():
        cfg = agente_pc.leggi_config()
        if cfg:
            _avvia_online(cfg["server"], cfg["codice"])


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


_LOCALI = {"127.0.0.1", "::1", "localhost"}


def _indirizzo_client(request: Request) -> str:
    """Indirizzo di chi chiama, per il blocco dei tentativi di login. X-Forwarded-For lo scrive
    chi sta davanti a Jack (Render, tunnel) aggiungendo in fondo l'indirizzo vero: conta l'ultimo
    valore, perche' i precedenti li puo' inventare chi chiama. Sul PC, se chi chiama non e' il
    PC stesso (telefono in Wi-Fi) nessun proxy e' davanti: l'intestazione si ignora."""
    peer = request.client.host if request.client else "?"
    if config.DATI_LOCALI and peer not in _LOCALI:
        return peer
    inoltrato = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
    return inoltrato or peer


def _require_user(request: Request) -> str | None:
    return auth.get_current_user(request)


# --- Accesso e registrazione -------------------------------------------------------
_MESSAGGI_ACCESSO = {
    "non-attivo-google": "L'accesso con Google non è ancora attivo: usa email e password.",
    "non-attivo-apple": "L'accesso con Apple non è ancora attivo: usa email e password.",
    "annullato": "Accesso annullato.",
    "scaduto": "È passato troppo tempo: riprova.",
    "non-riuscito": "Accesso non riuscito: riprova.",
    "sospeso": "Account sospeso. Scrivi all'assistenza per sapere perché.",
    "codice-scaduto": "Il tempo per il codice è finito: accedi di nuovo.",
    "link-scaduto": "Il link non è più valido: accedi e te ne mandiamo uno nuovo.",
    "email-occupata": "Questa email è già usata da un altro account.",
}
_AVVISI_OK = {
    "email-confermata": "Email confermata: ora puoi accedere.",
    "password-cambiata": "Password salvata: ora accedi.",
    "account-eliminato": "Account eliminato: i tuoi dati sono stati cancellati.",
}
_ATTESA_CODICE = "jack_attesa"  # cookie firmato: password (o Google/Apple) giusta, manca il codice
_REGISTRAZIONI: dict[str, list[float]] = {}  # indirizzo -> orari delle registrazioni recenti
_ULTIMO_INVIO: dict[str, float] = {}  # email -> ultimo link mandato (uno al minuto)
_MODI_ACCESSO = ("accedi", "registrati", "codice", "inviata", "confermare", "dimenticata", "nuova-password")


def _pagina_accesso(modo: str = "accedi", errore: str = "", email: str = "", codice: str = "",
                    ok: str = "", token: str = "", stato: int = 200) -> HTMLResponse:
    testo = (STATIC / "login.html").read_text(encoding="utf-8")
    if modo not in _MODI_ACCESSO:
        modo = "accedi"
    testo = testo.replace('data-modo="accedi"', f'data-modo="{modo}"', 1)
    testo = testo.replace("{{EMAIL}}", html.escape(email, quote=True))
    testo = testo.replace("{{TOKEN}}", html.escape(token, quote=True))
    if errore:
        testo = testo.replace("<!--AVVISO-->", f'<p class="a-avviso" role="alert">{html.escape(errore)}</p>')
    elif ok:
        testo = testo.replace("<!--AVVISO-->", f'<p class="a-avviso ok" role="status">{html.escape(ok)}</p>')
    if codice:
        testo = testo.replace("<!--CODICE-->", codice)
    if not accesso_esterno.attivo("apple"):
        # Apple costa 99 euro l'anno (Apple Developer Program): il pulsante compare solo con le chiavi.
        testo = re.sub(r"\s*<!--APPLE-->.*?<!--/APPLE-->", "", testo, flags=re.S)
    return HTMLResponse(testo, status_code=stato)


def _entra(username: str, sid: str | None = None) -> RedirectResponse:
    resp = RedirectResponse("/chat", status_code=303)
    resp.set_cookie(auth.COOKIE_NAME, auth.create_session_token(username, sid), max_age=auth.COOKIE_MAX_AGE,
                    httponly=True, samesite="lax")
    resp.delete_cookie(_ATTESA_CODICE)
    return resp


def _nato_adesso(nome: str) -> str:
    """Account appena creato: se il nome era di un account eliminato, i vecchi cookie di quello restavano buoni
    e aprivano questo. Si chiudono tutte le sessioni di quel nome tranne quella che nasce adesso (ritornata)."""
    sid = dispositivi.nuovo_id()
    dispositivi.chiudi_tutte(nome, sid)
    return sid


def _entra_o_codice(username: str) -> RedirectResponse:
    """Dopo un accesso senza password (Google, Apple, link via email) il codice serve lo stesso."""
    if not due_passaggi.attivo(username):
        return _entra(username)
    resp = RedirectResponse("/?modo=codice", status_code=303)
    resp.set_cookie(_ATTESA_CODICE, _firma_attesa().dumps(username), max_age=600, httponly=True, samesite="lax")
    return resp


def _firma_attesa():
    from itsdangerous import URLSafeTimedSerializer
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt="jack-attesa-codice")


def _segna_da_configurare(username: str, request: Request | None = None) -> None:
    """Account appena nato: alla prima apertura parte la configurazione guidata. Si segna anche
    quando ha accettato termini e informativa (alla registrazione), con la versione dei testi,
    e chi l'ha invitato (se e' arrivato col link di un amico)."""
    invito = request.cookies.get(inviti.COOKIE) if request else None
    if invito:
        with contextlib.suppress(Exception):
            inviti.segna_invitato(username, invito)
    def segna(d: dict) -> None:
        d["_da_configurare"] = True
        d["_termini_accettati"] = {"quando": datetime.now(timezone.utc).isoformat(), "versione": VERSIONE_LEGALE}
    preferenze.aggiorna_interni(username, segna)


# --- Informativa privacy e termini di servizio --------------------------------------

VERSIONE_LEGALE = "2026-12-17"
_DATA_LEGALE = "17 dicembre 2026"  # condizioni di vendita, recesso entro 14 giorni, Stripe, codici di conferma via email, archivio degli allegati e limiti per piano
_PAGINE_LEGALI = {"privacy": "Informativa privacy", "termini": "Termini di servizio", "vendita": "Condizioni di vendita"}


def _dati_titolare() -> str:
    """«Mario Rossi, Via Roma 1, Roma, partita IVA 012...»: chi gestisce (e vende), con quello che c'e'."""
    v = pagamenti.venditore()
    parti = [f"<strong>{html.escape(v['nome'] or 'il gestore di Jack')}</strong>"]
    if v["indirizzo"]:
        parti.append(html.escape(v["indirizzo"]))
    if v["piva"]:  # senza partita IVA non si scrive niente: dire «persona fisica» lo deve decidere chi vende
        parti.append(f"partita IVA {html.escape(v['piva'])}")
    if v["pec"]:
        parti.append(f"PEC {html.escape(v['pec'])}")
    if v["rea"]:
        parti.append(f"REA {html.escape(v['rea'])}")
    return ", ".join(parti)


def _blocco_venditore() -> str:
    v = pagamenti.venditore()
    if not pagamenti.venditore_pronto():
        return ("<p>Qui compaiono nome, indirizzo e partita IVA di chi vende. Finché non ci sono, su Jack non si può "
                "comprare niente: i pagamenti restano spenti.</p>")
    righe = [("Venditore", v["nome"]), ("Indirizzo", v["indirizzo"]), ("Partita IVA", v["piva"]), ("PEC", v["pec"]),
             ("Numero REA", v["rea"])]
    voci = "".join(f"<li><strong>{n}:</strong> {html.escape(x)}</li>" for n, x in righe if x)
    email = html.escape(v["email"])
    return (f"<ul>{voci}<li><strong>Email:</strong> <a href=\"mailto:{email}\">{email}</a> (anche per reclami e "
            "recesso)</li></ul>")


def _sostituzioni_vendita() -> dict[str, str]:
    prezzi = "".join(f"<li>Jack {piani.NOMI[p]}: <strong>{pagamenti._euro(piani.PREZZI[p])} al mese</strong></li>"
                     for p in piani.ORDINE[1:])
    fasce = sorted(crediti.FASCE_EXTRA)
    da_5 = fasce[0][1]
    testo = (f"da {crediti.EXTRA_EURO_MIN} a {crediti.EXTRA_EURO_MAX} € (euro interi), {pagamenti._numero(da_5)} crediti "
             f"per ogni euro, di più dai " + " e dai ".join(f"{e} € ({pagamenti._numero(c)} per euro)" for e, c in fasce[1:])
             + ". Il numero esatto di crediti lo vedi prima di pagare.")
    v = pagamenti.venditore()
    return {"{{VENDITORE}}": _blocco_venditore(), "{{PREZZI}}": prezzi, "{{CREDITI}}": testo,
            "{{GIORNI_PROVA}}": str(piani.GIORNI_PROVA), "{{INDIRIZZO}}": html.escape(v["indirizzo"] or "________")}


def _pagina_legale(nome: str) -> HTMLResponse:
    corpo = (STATIC / "legale" / f"{nome}.html").read_text(encoding="utf-8")
    titolare = html.escape(config.TITOLARE_NOME or "il gestore di Jack")
    email = html.escape(config.SUPPORTO_EMAIL or "")
    if email:
        corpo = corpo.replace("{{EMAIL}}", email)
    else:  # senza un indirizzo configurato non si mostra un link vuoto
        corpo = re.sub(r'<a href="mailto:\{\{EMAIL\}\}">\{\{EMAIL\}\}</a>', "i contatti indicati in Impostazioni &gt; Assistenza", corpo)
    corpo = (corpo.replace("{{TITOLARE_DATI}}", _dati_titolare()).replace("{{TITOLARE}}", titolare)
             .replace("{{DATA}}", _DATA_LEGALE).replace("{{SITO}}", html.escape(config.SITE_URL)))
    if nome == "vendita":
        for segno, valore in _sostituzioni_vendita().items():
            corpo = corpo.replace(segno, valore)
    pagina = (STATIC / "legale" / "pagina.html").read_text(encoding="utf-8")
    pagina = (pagina.replace("{{TITOLO}}", _PAGINE_LEGALI[nome]).replace("{{CORPO}}", corpo)
              .replace("{{ATTUALE_PRIVACY}}", 'aria-current="page"' if nome == "privacy" else "")
              .replace("{{ATTUALE_TERMINI}}", 'aria-current="page"' if nome == "termini" else "")
              .replace("{{ATTUALE_VENDITA}}", 'aria-current="page"' if nome == "vendita" else ""))
    return HTMLResponse(pagina, headers={"Cache-Control": "public, max-age=600"})


@app.get("/privacy", response_class=HTMLResponse)
def pagina_privacy():
    return _pagina_legale("privacy")


@app.get("/termini", response_class=HTMLResponse)
def pagina_termini():
    return _pagina_legale("termini")


@app.get("/vendita", response_class=HTMLResponse)
def pagina_vendita():
    return _pagina_legale("vendita")


# Le app da scaricare le compila GitHub (vedi .github/workflows): qui solo un indirizzo stabile.
_RILASCI = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download"
_APP_SCARICABILI = {
    "windows": f"{_RILASCI}/jack-windows/Jack.exe",
    "android": f"{_RILASCI}/jack-android/Jack.apk",
    # Due Mac: quelli con chip Apple (dal 2020) e quelli con Intel.
    "mac": f"{_RILASCI}/jack-mac/Jack-Mac-Apple.zip",
    "mac-intel": f"{_RILASCI}/jack-mac/Jack-Mac-Intel.zip",
}


@app.get("/scarica", response_class=HTMLResponse)
def pagina_scarica():
    """Pagina pubblica «Scarica l'app»: riconosce il dispositivo e spiega come avere Jack come app."""
    return HTMLResponse((STATIC / "scarica.html").read_text(encoding="utf-8"), headers={"Cache-Control": "public, max-age=600"})


@app.get("/scarica/{sistema}")
def scarica_app(sistema: str):
    indirizzo = _APP_SCARICABILI.get(sistema)
    if not indirizzo:
        return RedirectResponse("/scarica", status_code=302)
    return RedirectResponse(indirizzo, status_code=302)


_ICONE_ANDROID: tuple[float, str] | None = None


def _versione_icone_android() -> str:
    """La stessa impronta che mobile/prepara_android.py mette dentro l'APK: se quella dell'app sul
    telefono e' diversa, il logo sulla schermata Home e' vecchio e c'e' un'app nuova da installare."""
    global _ICONE_ANDROID
    file = sorted((STATIC / "icons" / "app").glob("*-512.png"))
    ultima = max((f.stat().st_mtime for f in file), default=0.0)
    if _ICONE_ANDROID is None or _ICONE_ANDROID[0] != ultima:
        impronta = hashlib.sha256()
        for f in file:
            impronta.update(f.read_bytes())
        _ICONE_ANDROID = (ultima, impronta.hexdigest()[:8])
    return _ICONE_ANDROID[1]


# L'app Android pubblicata adesso (la scrive la CI accanto all'APK): con quale commit e' compilata e se
# ha la firma fissa di Jack (allora si aggiorna sopra quella di prima, senza disinstallare).
_ANDROID_PUBBLICATA: dict = {"quando": 0.0, "dati": {}}


async def _android_pubblicata() -> dict:
    if time.time() - _ANDROID_PUBBLICATA["quando"] < 600:
        return _ANDROID_PUBBLICATA["dati"]
    _ANDROID_PUBBLICATA["quando"] = time.time()
    try:
        async with httpx.AsyncClient(timeout=6, follow_redirects=True) as client:
            r = await client.get(f"{_RILASCI}/jack-android/versione-android.json")
        dati = r.json() if r.status_code == 200 else {}
        if isinstance(dati, dict) and re.fullmatch(r"[0-9a-f]{7,40}", str(dati.get("versione", ""))):
            _ANDROID_PUBBLICATA["dati"] = {"versione": dati["versione"], "firma": str(dati.get("firma") or "")[:10]}
    except (httpx.HTTPError, ValueError):
        _ANDROID_PUBBLICATA["quando"] = time.time() - 480  # rete giu': si riprova fra un paio di minuti
    return _ANDROID_PUBBLICATA["dati"]


@app.get("/api/versione-app")
async def versione_app():
    """Per l'avviso «c'e' l'app nuova» (static/app-nuova.js): pubblico, non dice niente di nessuno."""
    pubblicata = await _android_pubblicata()
    return JSONResponse({"android": _versione_icone_android(), "android_versione": pubblicata.get("versione", ""),
                         "android_firma": pubblicata.get("firma", ""), "scarica_android": _APP_SCARICABILI["android"],
                         "scarica_windows": _APP_SCARICABILI["windows"], "scarica_mac": "/scarica/mac"},
                        headers={"Cache-Control": "public, max-age=600"})


_VERSIONE_SITO: list[str] = []


def versione_sito() -> str:
    """Cambia quando cambia qualcosa che si vede (pagine, script, stili): le pagine aperte da tempo (l'app
    sul telefono resta aperta per giorni) se ne accorgono e si ricaricano da sole al momento giusto."""
    if not _VERSIONE_SITO:
        impronta = hashlib.sha1()
        for f in sorted(STATIC.rglob("*")):
            if f.is_file() and f.suffix in (".js", ".css", ".html", ".svg", ".png", ".webp", ".json"):
                impronta.update(f.relative_to(STATIC).as_posix().encode() + b"\0" + f.read_bytes())
        _VERSIONE_SITO.append(impronta.hexdigest()[:12])
    return _VERSIONE_SITO[0]


@app.get("/api/versione-sito")
def api_versione_sito():
    return JSONResponse({"v": versione_sito()}, headers={"Cache-Control": "no-store"})


async def _manda_conferma(request: Request, username: str, email: str, cambio: bool = False) -> None:
    """Crea il link e lo manda. Solleva email_sender.EmailError se l'email non parte."""
    token = await asyncio.to_thread(users.nuova_conferma, username, email if cambio else None)
    link = f"{accesso_esterno.indirizzo_base(request)}/conferma/{token}"
    _ULTIMO_INVIO[email.lower()] = time.time()
    await email_sender.invia_email_conferma(email, link, cambio=cambio)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, modo: str = "accedi", errore: str = "", ok: str = ""):
    if _require_user(request):
        return RedirectResponse("/chat")
    if modo not in ("accedi", "registrati", "codice") or (modo == "codice" and not request.cookies.get(_ATTESA_CODICE)):
        modo = "accedi"
    resp = _pagina_accesso(modo, _MESSAGGI_ACCESSO.get(errore, ""), ok=_AVVISI_OK.get(ok, ""))
    invito = request.query_params.get("invito", "")
    if invito and len(invito) < 300:  # arrivato col link di un amico: lo si ricorda fino alla registrazione
        resp.set_cookie(inviti.COOKIE, invito, max_age=30 * 86400, httponly=True, samesite="lax")
    return resp


def _nome_da_campo(valore: str) -> str:
    """Nel campo si scrive l'email; i nomi utente di prima funzionano ancora."""
    valore = valore.strip()
    if "@" in valore:
        trovato = users.trova_da_email(valore)
        return trovato["username"] if trovato else valore.lower()
    return valore


@app.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...),
                       codice: str = Form("")):
    ip = _indirizzo_client(request)
    scritto = username.strip()
    username = _nome_da_campo(scritto)
    attesa = auth.secondi_di_blocco(ip, username)
    if attesa:
        return _pagina_accesso("accedi", f"Troppi tentativi sbagliati: riprova tra {attesa // 60 + 1} minuti.",
                               scritto, stato=429)
    try:
        auth.verifica_login(username, password)
    except auth.LoginError as exc:
        auth.registra_fallimento(ip, username)
        messaggio = "Email o password sbagliate." if str(exc) == "Credenziali non valide." else str(exc)
        return _pagina_accesso("accedi", messaggio, scritto, stato=401)
    profilo = users.ottieni_utente(username) or {}
    if not users.email_confermata(profilo):
        # Password giusta ma email mai confermata: niente accesso, solo il link (nuovo se serve).
        auth.azzera_fallimenti(ip, username)
        email = profilo.get("email") or ""
        if email and time.time() - _ULTIMO_INVIO.get(email.lower(), 0) > 60:
            with contextlib.suppress(email_sender.EmailError):
                await _manda_conferma(request, username, email)
        return _pagina_accesso("confermare", email=email, stato=403)
    if not due_passaggi.verifica(username, codice):
        if codice:
            auth.registra_fallimento(ip, username)
        messaggio = ("Codice sbagliato o già usato: aspetta quello nuovo." if codice
                     else "Serve anche il codice a sei cifre: riscrivi la password e aggiungi il codice.")
        campo = ('<label class="a-campo a-codice"><span>Codice a sei cifre</span><input type="text" name="codice" '
                 'placeholder="000000" inputmode="numeric" autocomplete="one-time-code" autofocus required /></label>')
        return _pagina_accesso("accedi", messaggio, scritto, codice=campo, stato=401)
    auth.azzera_fallimenti(ip, username)
    _avvisa_accesso(request, username)
    return _entra(username)


def _avvisa_accesso(request: Request, username: str) -> None:
    """Email «Nuovo accesso» se entra da un tipo di dispositivo mai visto (in sottofondo: l'accesso non aspetta)."""
    email_sender.in_sottofondo(conferme.accesso(username, request.headers.get("user-agent", ""),
                                                accesso_esterno.indirizzo_base(request)))


@app.post("/registrati")
async def registrati(request: Request, email: str = Form(...), password: str = Form(...), accetto: str = Form("")):
    email = email.strip().lower()
    if not accetto:
        return _pagina_accesso("registrati", "Per creare l'account devi avere almeno 14 anni e accettare termini e "
                                             "informativa privacy.", email, stato=400)
    ip = _indirizzo_client(request)
    adesso = time.time()
    recenti = [t for t in _REGISTRAZIONI.get(ip, []) if adesso - t < 3600]
    if len(recenti) >= 5:
        return _pagina_accesso("registrati", "Troppe registrazioni da questa rete: riprova tra un'ora.", email, stato=429)
    if not users.email_valida(email):
        return _pagina_accesso("registrati", "Scrivi un'email valida, per esempio nome@esempio.it.", email, stato=400)
    if len(password) < MINIMO_PASSWORD:
        return _pagina_accesso("registrati", "La password deve avere almeno 8 caratteri.", email, stato=400)
    if len(password) > 200:
        return _pagina_accesso("registrati", "La password è troppo lunga (massimo 200 caratteri).", email, stato=400)
    esistente = users.trova_da_email(email)
    if esistente:
        if not users.email_confermata(esistente):
            # Registrazione rimasta a meta'. La password NON si cambia qui: chiunque conosca l'email
            # metterebbe la sua. Parte un link «scegli la password» (conferma anche l'email), uno al minuto.
            if time.time() - _ULTIMO_INVIO.get("reset:" + email.lower(), 0) < 60:
                return _pagina_accesso("inviata", email=email)
            _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
            try:
                token = users.genera_reset(esistente["username"])
                await email_sender.invia_email_reset(email, f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}")
            except email_sender.EmailError:
                return _pagina_accesso("registrati", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                                       email, stato=503)
            return _pagina_accesso("inviata", email=email)
        return _pagina_accesso("accedi", "Esiste già un account con questa email: accedi.", email, stato=409)
    recenti.append(adesso)
    _REGISTRAZIONI[ip] = recenti
    nome = users.nome_da_email(email)
    if not email_sender.servizio_configurato():
        # Senza servizio email (Jack sul proprio PC) non si puo' mandare il link: si entra subito.
        users.registra(nome, email, password, confermata=True)
        _segna_da_configurare(nome, request)
        return _entra(nome, _nato_adesso(nome))
    users.registra(nome, email, password, confermata=False)
    _nato_adesso(nome)
    _segna_da_configurare(nome, request)
    try:
        await _manda_conferma(request, nome, email)
    except email_sender.EmailError:
        users.elimina_utente(nome)
        return _pagina_accesso("registrati", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                               email, stato=503)
    return _pagina_accesso("inviata", email=email)


@app.get("/conferma/{token}")
async def conferma_email(request: Request, token: str):
    cambio = await asyncio.to_thread(users.cambio_in_attesa, token)  # (vecchia, nuova) se e' un cambio di email
    username, esito = await asyncio.to_thread(users.consuma_conferma, token)
    if not username:
        return RedirectResponse(f"/?errore={esito}", status_code=303)
    if cambio and cambio[0] and cambio[0].lower() != cambio[1].lower():
        conferme.avvisa(username, "email-cambiata", accesso_esterno.indirizzo_base(request), dettaglio=cambio[1], a=cambio[0])
    return _entra_o_codice(username)


@app.post("/conferma/rimanda")
async def conferma_rimanda(request: Request, email: str = Form("")):
    """Stessa risposta in ogni caso: non dice chi ha un account."""
    email = email.strip().lower()
    utente = users.trova_da_email(email) if users.email_valida(email) else None
    if utente and not users.email_confermata(utente) and time.time() - _ULTIMO_INVIO.get(email, 0) > 60:
        with contextlib.suppress(email_sender.EmailError):
            await _manda_conferma(request, utente["username"], email)
    return _pagina_accesso("inviata", email=email, ok="Se l'account aspetta la conferma, ti abbiamo mandato un link nuovo.")


@app.get("/auth/{fornitore}")
def accesso_esterno_inizio(request: Request, fornitore: str, collega: str = ""):
    if fornitore not in ("google", "apple"):
        return JSONResponse({"error": "Non trovato"}, status_code=404)
    utente = _require_user(request) if collega else None
    if not accesso_esterno.attivo(fornitore):
        return RedirectResponse("/chat?account=non-attivo" if utente else f"/?errore=non-attivo-{fornitore}", status_code=303)
    stato, numero = accesso_esterno.nuovo_stato(fornitore, utente or "")
    resp = RedirectResponse(accesso_esterno.indirizzo_autorizzazione(request, fornitore, stato), status_code=303)
    # SameSite=None: Apple rimanda indietro con un POST da un altro sito, e il cookie deve arrivare.
    resp.set_cookie(accesso_esterno.COOKIE_STATO, numero, max_age=accesso_esterno.VALIDITA_STATO,
                    httponly=True, secure=True, samesite="none")
    return resp


async def _accesso_esterno_fine(request: Request, fornitore: str, codice: str, stato: str, errore: str):
    try:
        if errore:
            raise accesso_esterno.AccessoErrore("annullato")
        collega = accesso_esterno.controlla_stato(fornitore, stato, request.cookies.get(accesso_esterno.COOKIE_STATO))
        if collega and _require_user(request) != collega:
            raise accesso_esterno.AccessoErrore("non-riuscito")
        sub, email = await accesso_esterno.identita(request, fornitore, codice)
        if collega:
            await asyncio.to_thread(accesso_esterno.collega_a, collega, fornitore, sub)
            resp = RedirectResponse(f"/chat?account={fornitore}-collegato", status_code=303)
            resp.delete_cookie(accesso_esterno.COOKIE_STATO)
            return resp
        username, nuovo = await asyncio.to_thread(accesso_esterno.account_per, fornitore, sub, email)
        if nuovo:
            sid_nuovo = await asyncio.to_thread(_nato_adesso, username)
            await asyncio.to_thread(_segna_da_configurare, username, request)
        elif not due_passaggi.attivo(username):  # con i due passaggi l'avviso parte dopo il codice
            _avvisa_accesso(request, username)
    except accesso_esterno.AccessoErrore as exc:
        dove = "/chat?account=" if _require_user(request) else "/?errore="
        resp = RedirectResponse(dove + exc.codice, status_code=303)
        resp.delete_cookie(accesso_esterno.COOKIE_STATO)
        return resp
    resp = _entra(username, sid_nuovo) if nuovo else _entra_o_codice(username)
    resp.delete_cookie(accesso_esterno.COOKIE_STATO)
    return resp


@app.get("/auth/google/callback")
async def accesso_google_fine(request: Request, code: str = "", state: str = "", error: str = ""):
    return await _accesso_esterno_fine(request, "google", code, state, error)


@app.post("/auth/apple/callback")
async def accesso_apple_fine(request: Request, code: str = Form(""), state: str = Form(""), error: str = Form("")):
    return await _accesso_esterno_fine(request, "apple", code, state, error)


# --- Connettori: le app della persona (Impostazioni > Connettori, vedi app/connettori.py) -----------------
@app.get("/api/connettori")
async def api_connettori(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        collegati = await asyncio.to_thread(connettori.elenco, user)
    except Exception:
        return JSONResponse({"error": "Non riesco a leggere le app collegate: riprova tra poco."}, status_code=503)
    try:
        stato_alexa = await asyncio.to_thread(alexa.stato, user)
    except Exception:
        stato_alexa = {"attiva": alexa.attivo(), "collegata": False, "dal": ""}
    return JSONResponse({"catalogo": connettori.catalogo(), "collegati": collegati,
                         "in_attesa": connettori.in_attesa(user), "esito": connettori.prendi_esito(user),
                         "alexa": stato_alexa},
                        headers={"Cache-Control": "no-store"})


@app.post("/api/connettori/inizia")
async def api_connettori_inizia(request: Request):
    """Dove mandare la persona per dire «Consenti» (POST: un sito esterno non puo' avviarlo al posto suo)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    servizio = str(corpo.get("servizio") or "")
    if servizio not in connettori.CATALOGO and servizio != connettori.PERSONALIZZATO:
        return JSONResponse({"error": "Servizio sconosciuto."}, status_code=404)
    ritorno = f"{accesso_esterno.indirizzo_base(request)}/connettori/ritorno"
    try:
        vai = await connettori.inizia(user, servizio, ritorno, str(corpo.get("url") or ""), str(corpo.get("rifai") or ""))
    except connettori.ErroreConnettore as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"vai": vai, "fatto": not vai}


@app.get("/connettori/ritorno")
async def connettori_ritorno(request: Request, code: str = "", state: str = "", error: str = ""):
    user = _require_user(request) or ""
    esito = await connettori.completa(user, state, code, error)
    if user:  # stesso browser di Jack: si torna in chat e le Impostazioni dicono com'e' andata
        connettori.segna_esito(user, esito)
        return RedirectResponse("/chat?connettori=1", status_code=303)
    return HTMLResponse(_pagina_codice_connettore(esito, "Android" in request.headers.get("user-agent", "")),
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


def _pagina_codice_connettore(esito: dict, android: bool) -> str:
    """Fine del collegamento in un browser senza Jack (l'app Android apre l'accesso in Chrome): il codice
    da scrivere nell'app. Solo chi ha avviato il collegamento, dentro il suo account, puo' usarlo."""
    from urllib.parse import quote

    if esito["esito"] != "codice":
        corpo = f'<h1>Non collegato</h1><p>{html.escape(esito.get("messaggio", "Riprova da Jack."))}</p>'
    else:
        codice = esito["codice"]
        nome = html.escape(esito.get("nome") or "L'app")
        account = html.escape(esito.get("account") or "")
        apri = (f'<a class="btn" href="intent://connettori?codice={codice}#Intent;scheme=com.lorenzocruciani.jack;'
                f'S.browser_fallback_url={quote(config.SITE_URL + "/chat", safe="")};end">Torna su Jack</a>' if android else "")
        corpo = (f'<h1>Ultimo passo</h1><p>{nome}{" (" + account + ")" if account else ""} è pronto. Per sicurezza '
                 f'scrivi questo codice in Jack, in <b>Impostazioni › Connettori</b>:</p>'
                 f'<div class="codice">{codice[:3]} {codice[3:]}</div>{apri}'
                 '<p class="nota">Vale 10 minuti. Se non hai chiesto tu di collegare un\'app a Jack, chiudi questa pagina.</p>')
    return ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><title>Jack</title><meta name="robots" content="noindex"><style>'
            'body{font-family:system-ui,sans-serif;background:#f7f7f8;color:#1f2328;margin:0;display:grid;place-items:center;'
            'min-height:100vh;padding:24px;box-sizing:border-box}main{max-width:380px;text-align:center}'
            'h1{font-size:22px;margin:0 0 12px}p{line-height:1.5;color:#4b5058}.codice{font-size:40px;font-weight:700;'
            'letter-spacing:.12em;margin:22px 0;font-variant-numeric:tabular-nums}.btn{display:inline-block;background:#1f2328;'
            'color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600}.nota{font-size:13px;'
            'margin-top:22px}@media(prefers-color-scheme:dark){body{background:#16171a;color:#eceef1}p{color:#a9adb5}'
            '.btn{background:#eceef1;color:#16171a}}</style></head><body><main>' + corpo + '</main></body></html>')


@app.post("/api/connettori/codice")
async def api_connettori_codice(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    try:
        fatto = await connettori.conferma_codice(user, str(corpo.get("codice") or ""))
    except connettori.ErroreConnettore as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return fatto


@app.patch("/api/connettori/{cid}")
async def api_connettori_rinomina(request: Request, cid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    ok = await asyncio.to_thread(connettori.rinomina, user, cid, str(corpo.get("nome") or ""))
    return {"ok": ok} if ok else JSONResponse({"error": "Collegamento non trovato."}, status_code=404)


@app.delete("/api/connettori/{cid}")
async def api_connettori_scollega(request: Request, cid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok = await connettori.scollega(user, cid)
    return {"ok": ok} if ok else JSONResponse({"error": "Collegamento non trovato."}, status_code=404)


# --- Alexa: dagli Echo si parla con Jack (app/alexa.py, docs/alexa.md) ---------------------------------------
_PAGINA_PROTETTA = {"Cache-Control": "no-store", "X-Frame-Options": "DENY",
                    "Content-Security-Policy": "frame-ancestors 'none'", "Referrer-Policy": "no-referrer"}


def _pagina_alexa(errore: str, stato: int = 400) -> HTMLResponse:
    return HTMLResponse(alexa.pagina_consenso("", "", "", "", errore), status_code=stato, headers=_PAGINA_PROTETTA)


@app.get("/alexa/collega")
async def alexa_collega(request: Request, client_id: str = "", redirect_uri: str = "", state: str = "",
                        response_type: str = ""):
    """L'app Alexa apre questa pagina per collegare l'account (OAuth: Jack fa da fornitore)."""
    try:
        alexa.controlla_richiesta(client_id, redirect_uri, response_type)
    except alexa.ErroreAlexa as exc:
        return _pagina_alexa(str(exc))
    user = _require_user(request)
    if not user:  # prima si entra in Jack, poi /chat riporta qui
        resp = RedirectResponse("/", status_code=303)
        resp.set_cookie(alexa.COOKIE_DOPO, alexa.ricorda_richiesta(request.url.query), max_age=alexa.DURATA_PAGINA,
                        httponly=True, samesite="lax")
        return resp
    return HTMLResponse(alexa.pagina_consenso(user, user, redirect_uri, state), headers=_PAGINA_PROTETTA)


@app.post("/alexa/collega")
async def alexa_collega_scelta(request: Request, redirect_uri: str = Form(""), state: str = Form(""),
                               firma: str = Form(""), scelta: str = Form("")):
    user = _require_user(request)
    if not user or not alexa.ritorno_valido(redirect_uri) or not alexa.modulo_valido(firma, user, redirect_uri, state):
        return _pagina_alexa("La pagina è scaduta: ricomincia dall'app Alexa.")
    if scelta != "si":
        return RedirectResponse(alexa.ritorno_con(redirect_uri, error="access_denied", state=state), status_code=303)
    try:
        codice_alexa = alexa.nuovo_codice(user, redirect_uri)
    except alexa.ErroreAlexa as exc:
        return _pagina_alexa(str(exc), 503)
    return RedirectResponse(alexa.ritorno_con(redirect_uri, code=codice_alexa, state=state), status_code=303)


@app.post("/alexa/token")
async def alexa_token(request: Request):
    """Amazon scambia il codice (o il gettone di rinnovo) con i gettoni di Jack."""
    ip = _indirizzo_client(request)
    if alexa.troppi_tentativi(ip):
        return JSONResponse({"error": "slow_down"}, status_code=429)
    modulo_ricevuto = await request.form()
    campo = lambda nome: str(modulo_ricevuto.get(nome) or "")  # noqa: E731
    client_id, client_secret = alexa.cliente_da(request.headers.get("authorization", ""), campo("client_id"),
                                                campo("client_secret"))
    if not alexa.cliente_valido(client_id, client_secret):
        alexa.segna_sbagliato(ip)
        return JSONResponse({"error": "invalid_client"}, status_code=401)
    try:
        gettoni = await asyncio.to_thread(alexa.scambia, campo("grant_type"), campo("code"), campo("redirect_uri"),
                                          campo("refresh_token"))
    except alexa.ErroreGettone as exc:
        return JSONResponse({"error": exc.args[0], "error_description": exc.args[1]}, status_code=400,
                            headers={"Cache-Control": "no-store"})
    return JSONResponse(gettoni, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


@app.post("/alexa")
async def alexa_skill(request: Request):
    """Le richieste della skill: firmate da Amazon, controllate prima di tutto."""
    arrivo = time.monotonic()
    corpo = await request.body()
    if len(corpo) > 200_000:
        return JSONResponse({"error": "troppo grande"}, status_code=413)
    try:
        dati = await alexa.verifica(corpo, request.headers)
    except alexa.ErroreAlexa:
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    return JSONResponse(await alexa.gestisci(dati, arrivo))


@app.delete("/api/alexa")
async def api_alexa_scollega(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    await asyncio.to_thread(alexa.scollega, user)
    return {"ok": True}


@app.post("/login/codice")
async def login_codice(request: Request, codice: str = Form(...)):
    from itsdangerous import BadSignature, SignatureExpired
    try:
        username = _firma_attesa().loads(request.cookies.get(_ATTESA_CODICE, ""), max_age=600)
    except (BadSignature, SignatureExpired):
        return RedirectResponse("/?errore=codice-scaduto", status_code=303)
    ip = _indirizzo_client(request)
    attesa = auth.secondi_di_blocco(ip, username)
    if attesa:
        return _pagina_accesso("codice", f"Troppi tentativi sbagliati: riprova tra {attesa // 60 + 1} minuti.", stato=429)
    if not due_passaggi.verifica(username, codice):
        auth.registra_fallimento(ip, username)
        return _pagina_accesso("codice", "Codice sbagliato o già usato: aspetta quello nuovo.", stato=401)
    auth.azzera_fallimenti(ip, username)
    _avvisa_accesso(request, username)
    return _entra(username)


@app.get("/logout")
def logout(request: Request):
    sessione = auth.get_session(request)
    if sessione and sessione.get("s"):
        dispositivi.rimuovi(sessione["u"], sessione["s"])
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(auth.COOKIE_NAME)
    resp.delete_cookie(auth.PIN_COOKIE)  # le chat col PIN si richiudono: chi entra dopo non le vede aperte
    return resp


@app.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    user = _require_user(request)
    codice_famiglia = request.query_params.get("famiglia", "")
    if not user:
        resp = RedirectResponse("/")
        if codice_famiglia and len(codice_famiglia) < 300:  # invito in famiglia: si ricorda fino all'accesso
            resp.set_cookie("jack_famiglia", codice_famiglia, max_age=7 * 86400, httponly=True, samesite="lax")
        return resp
    ricordato = request.cookies.get("jack_famiglia")
    if ricordato and not codice_famiglia:
        from urllib.parse import quote
        resp = RedirectResponse(f"/chat?famiglia={quote(ricordato, safe='')}", status_code=303)
        resp.delete_cookie("jack_famiglia")
        return resp
    dopo_alexa = request.cookies.get(alexa.COOKIE_DOPO)
    if dopo_alexa:  # era entrato in Jack per collegare Alexa: si torna alla pagina «Collegare Alexa?»
        query = alexa.richiesta_ricordata(dopo_alexa)
        resp = RedirectResponse(f"/alexa/collega?{query}" if query else "/chat", status_code=303)
        resp.delete_cookie(alexa.COOKIE_DOPO)
        return resp
    return _rinnova_accesso(request, _pagina("chat.html"))


def _rinnova_accesso(request: Request, risposta: HTMLResponse) -> HTMLResponse:
    # L'accesso si rinnova a ogni apertura: chi usa Jack non viene mai buttato fuori.
    sessione = auth.get_session(request)
    risposta.set_cookie(auth.COOKIE_NAME, auth.create_session_token(sessione["u"], sessione.get("s")),
                        max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return risposta


@app.get("/code", response_class=HTMLResponse)
def code_page(request: Request):
    """Jack Code: un'app a parte (come Claude Code accanto a Claude). Stessa base della chat, ma
    col suo menu (sessioni per cartella), la sua schermata iniziale e il pannello dell'anteprima."""
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    if not piani.ammette(user, "jack_code"):
        return RedirectResponse("/chat")
    pagina = _pagina("chat.html")
    html_code = pagina.body.decode("utf-8").replace("<body>", '<body class="app-code">', 1).replace(
        "<title>Jack</title>", "<title>Jack Code</title>", 1)
    return _rinnova_accesso(request, HTMLResponse(html_code, headers={"Cache-Control": "no-cache"}))


MINIMO_PASSWORD = 8  # vale per le password nuove: quelle gia' scelte restano buone


@app.post("/api/imposta-password")
async def api_imposta_password(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    password = str(body.get("password") or "")  # gli spazi contano, come all'accesso
    if len(password) < MINIMO_PASSWORD:
        return JSONResponse({"error": "password troppo corta (minimo 8 caratteri)"}, status_code=400)
    # Senza password attuale e' ammesso solo per la scelta obbligatoria della prima volta
    # (password provvisoria): per cambiarla dopo c'e' /api/cambia-password.
    if not (users.ottieni_utente(user) or {}).get("deve_cambiare_password"):
        return JSONResponse({"error": "Per cambiare la password serve quella attuale."}, status_code=403)
    users.imposta_password(user, password)
    return {"ok": True}


def _controlla_password(user: str, password: str) -> JSONResponse | None:
    """None se la password e' giusta; altrimenti la risposta d'errore (con pausa dopo 5 errori)."""
    chiave = f"pw:{user}"
    attesa = _pin_in_pausa(chiave)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    profilo = users.ottieni_utente(user) or {}
    if not users.ha_password(profilo):
        return None  # entra solo con Google: non c'e' una password da chiedere
    if not users.verifica_password(user, password or ""):
        _pin_errato(chiave)
        return JSONResponse({"error": "Password errata."}, status_code=401)
    _TENTATIVI_PIN.pop(chiave, None)
    return None


async def _codice_email(user: str, azione: str, codice: str) -> JSONResponse | None:
    """Il codice di conferma via email (vedi conferme.py). None: si puo' procedere. Altrimenti la risposta da dare:
    202 {"serve_codice"} quando il codice e' appena partito, 400 se e' sbagliato."""
    if not await asyncio.to_thread(conferme.serve, user):
        return None
    codice = str(codice or "").strip()
    if codice:
        esito = await asyncio.to_thread(conferme.verifica, user, azione, codice)
        if esito == "ok":
            return None
        if esito != "scaduto":
            return JSONResponse({"error": conferme.MESSAGGI[esito], "serve_codice": True}, status_code=400)
    try:
        dove = await conferme.manda(user, azione)
    except conferme.TroppoPresto as exc:
        return JSONResponse({"error": str(exc), "serve_codice": True}, status_code=429)
    except email_sender.EmailError:
        return JSONResponse({"error": "Non riesco a mandarti il codice in questo momento: riprova tra poco."}, status_code=503)
    testo = f"Ti abbiamo mandato un codice a {dove}: scrivilo qui sotto per confermare. Vale {conferme.VALIDO_MINUTI} minuti."
    if codice:
        testo = "Il codice era scaduto: " + testo[0].lower() + testo[1:]
    return JSONResponse({"serve_codice": True, "messaggio": testo}, status_code=202)


def _scollega_gli_altri(user: str, sid: str | None) -> int:
    """Password cambiata (o «esci da tutti»): gli altri dispositivi devono rientrare. Non basta togliere
    quelli dell'elenco: chi e' entrato senza comparirci (pagina che non segna la presenza, cookie
    copiato) restava dentro. Si chiudono tutte le sessioni firmate fino a adesso; chi ha fatto
    l'operazione riceve subito un cookie nuovo (vedi _cookie_nuovo)."""
    altri = [d for d in dispositivi.elenco(user, sid) if not d.get("questo")]
    for d in altri:
        dispositivi.rimuovi(user, d["id"])
    dispositivi.chiudi_tutte(user, sid)  # anche chi e' entrato da un dispositivo mai segnato
    return len(altri)


def _cookie_nuovo(resp, user: str, sid: str | None):
    """Il dispositivo che ha chiuso le altre sessioni resta dentro, con lo stesso nome nell'elenco."""
    resp.set_cookie(auth.COOKIE_NAME, auth.create_session_token(user, sid), max_age=auth.COOKIE_MAX_AGE,
                    httponly=True, samesite="lax")
    return resp


@app.get("/api/due-passaggi")
def api_due_passaggi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"attivo": due_passaggi.attivo(user)}


@app.post("/api/due-passaggi/{azione}")
async def api_due_passaggi_azione(azione: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    codice = str(body.get("codice") or "")
    if azione == "conferma":
        recuperi = due_passaggi.conferma(user, codice)
        if recuperi is None:
            return JSONResponse({"error": "Codice sbagliato: controlla che l'ora del telefono sia giusta."}, status_code=400)
        conferme.avvisa(user, "due-passaggi-acceso", accesso_esterno.indirizzo_base(request))
        return {"ok": True, "recuperi": recuperi}
    if azione not in ("inizia", "spegni"):
        return JSONResponse({"error": "azione sconosciuta"}, status_code=404)
    errore = _controlla_password(user, str(body.get("password") or ""))
    if errore:
        return errore
    if azione == "inizia":
        if due_passaggi.attivo(user):
            return JSONResponse({"error": "È già acceso."}, status_code=400)
        segreto, link = due_passaggi.inizia(user)
        return {"segreto": segreto, "link": link}
    # Come per PIN e password: dopo 5 codici sbagliati una pausa, se no si provano tutti.
    chiave = f"2fa:{user}"
    attesa = _pin_in_pausa(chiave)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    if not due_passaggi.verifica(user, codice):
        _pin_errato(chiave)
        return JSONResponse({"error": "Codice sbagliato o già usato."}, status_code=400)
    _TENTATIVI_PIN.pop(chiave, None)
    due_passaggi.spegni(user)
    conferme.avvisa(user, "due-passaggi-spento", accesso_esterno.indirizzo_base(request))
    return {"ok": True}


@app.post("/api/cambia-password")
async def api_cambia_password(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuova = str(body.get("nuova") or "")  # come all'accesso: gli spazi contano, se no poi non entra piu'
    if len(nuova) < MINIMO_PASSWORD:
        return JSONResponse({"error": "La nuova password è troppo corta (minimo 8 caratteri)."}, status_code=400)
    if not users.ha_password(users.ottieni_utente(user) or {}):
        return JSONResponse({"error": "Non hai ancora una password: creala col link che ti mandiamo per email."}, status_code=400)
    if len(nuova) > 200:
        return JSONResponse({"error": "La nuova password è troppo lunga (massimo 200 caratteri)."}, status_code=400)
    errore = _controlla_password(user, body.get("attuale") or "")
    if errore:
        return errore
    errore = await _codice_email(user, "password", body.get("codice"))
    if errore:
        return errore
    await asyncio.to_thread(users.imposta_password, user, nuova)
    sessione = auth.get_session(request) or {}
    scollegati = await asyncio.to_thread(_scollega_gli_altri, user, sessione.get("s"))
    scollegati += await collegamento_pc.chiudi_tutti(user)  # anche i PC: la loro chiave era della password vecchia
    conferme.avvisa(user, "password", accesso_esterno.indirizzo_base(request))
    return _cookie_nuovo(JSONResponse({"ok": True, "scollegati": scollegati}), user, sessione.get("s"))


# --- Preferenze, memoria e dati personali (Impostazioni) -----------------------------

@app.get("/api/lavori")
def api_lavori(request: Request):
    """I lavori in sottofondo di chi e' collegato: in corso e finiti nelle ultime 24 ore."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"lavori": lavori.elenco(user)}


@app.post("/api/lavori/{lid}/ferma")
def api_ferma_lavoro(lid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not lavori.ferma(user, lid):
        return JSONResponse({"error": "lavoro non trovato o gia' finito"}, status_code=404)
    return {"ok": True}


@app.get("/api/promemoria/futuri")
def api_promemoria_futuri(request: Request):
    """Promemoria ancora da suonare: l'app del telefono li mette nella sua sveglia."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    dovuti = {p["id"] for p in promemoria.dovuti(user)}
    return {"promemoria": [{"id": p["id"], "testo": p["testo"], "quando": p["quando"]}
                           for p in promemoria.elenca(user) if p["id"] not in dovuti and not promemoria.da_eseguire(p)]}


@app.get("/api/promemoria")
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


@app.delete("/api/promemoria/{pid}")
def api_promemoria_elimina(pid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not promemoria.elimina(user, pid):
        return JSONResponse({"error": "Promemoria non trovato."}, status_code=404)
    return {"ok": True}


@app.post("/api/segnalazioni")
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
        email_sender.in_sottofondo(email_sender.invia_email(config.SEGNALAZIONI_EMAIL, oggetto, corpo))
    return {"ok": True}


# --- Gestione (solo per chi gestisce Jack) ---------------------------------------------

def _gestore(request: Request) -> str | None:
    user = _require_user(request)
    return user if user and piani.amministratore(user) else None


_NON_GESTORE = {"error": "Solo per chi gestisce Jack."}


@app.get("/api/gestione/panoramica")
async def api_gestione_panoramica(request: Request):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    servizi, numeri = await asyncio.gather(asyncio.to_thread(gestione.servizi), asyncio.to_thread(gestione.numeri))
    return {"servizi": servizi, "numeri": numeri}


@app.get("/api/gestione/utenti")
async def api_gestione_utenti(request: Request, q: str = ""):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    return {"utenti": await asyncio.to_thread(gestione.cerca, q)}


@app.get("/api/gestione/utenti/{username}")
async def api_gestione_scheda(request: Request, username: str):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    scheda = await asyncio.to_thread(gestione.scheda, username)
    if not scheda:
        return JSONResponse({"error": "Utente non trovato."}, status_code=404)
    return scheda


@app.post("/api/gestione/utenti/{username}/azione")
async def api_gestione_azione(request: Request, username: str):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    body = await _corpo_json(request)
    try:
        esito = await gestione.agisci(chi, username, str(body.get("azione") or ""), accesso_esterno.indirizzo_base(request))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    except email_sender.EmailError as exc:
        return JSONResponse({"error": f"Email non partita: {exc}"}, status_code=502)
    return {"esito": esito}


@app.get("/api/gestione/segnalazioni")
async def api_gestione_segnalazioni(request: Request, tipo: str = ""):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    return {"segnalazioni": await asyncio.to_thread(gestione.segnalazioni_con_lette, chi, tipo)}


@app.post("/api/gestione/segnalazioni/{sid}")
async def api_gestione_segnalazione_letta(request: Request, sid: str):
    chi = _gestore(request)
    if not chi:
        return JSONResponse(_NON_GESTORE, status_code=403)
    body = await _corpo_json(request)
    await asyncio.to_thread(gestione.segna_letta, chi, sid[:64], bool(body.get("letta", True)))
    return {"ok": True}


# --- Famiglia (app/famiglia.py): liste in comune, invito con un link --------------------------------------
@app.get("/api/famiglia")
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


@app.post("/api/famiglia")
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


@app.post("/api/lavagna/modifica")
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


@app.get("/api/invito")
async def api_invito(request: Request):
    """Il link personale per invitare un amico e quanti ne sono arrivati."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return await asyncio.to_thread(inviti.stato, accesso_esterno.indirizzo_base(request), user)


@app.get("/api/assistenza/controllo")
async def api_assistenza_controllo(request: Request):
    """Il controllo dell'account per Impostazioni › Assistenza: cosa non va e cosa conviene sistemare."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"problemi": await asyncio.to_thread(assistenza.controllo, user)}


@app.post("/api/assistenza/chiedi")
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


@app.get("/api/promemoria/dovuti")
def api_promemoria_dovuti(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    # Il telefono chiede anche se c'e' un computer che aspetta «Avviare la connessione?» (un giro solo per due cose).
    pc = []
    if request.query_params.get("pc") and piani.ammette(user, "jack_code"):
        pc = [x for x in collegamento_pc.proposte(user) if not x["rimandata"]][:1]
    return {"promemoria": [{"id": p["id"], "testo": p["testo"]} for p in promemoria.dovuti(user)], "pc": pc}


@app.post("/api/promemoria/{pid}/visto")
def api_promemoria_visto(pid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    for p in promemoria.dovuti(user):
        if str(p["id"]) == pid:
            promemoria.completa(p)
    return {"ok": True}


@app.post("/api/profilo/compila")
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


@app.get("/api/preferenze")
def api_preferenze(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"preferenze": preferenze.ottieni(user), "predefinite": preferenze.PREDEFINITE,
            "backup_disponibile": backup.disponibile()}


# Chi torna dopo tanto (o entra la prima volta) non deve trovarsi un giro di 50 novità: vedi static/novita.js.
ASSENZA_NOVITA = 10 * 24 * 3600  # una settimana e mezza


@app.get("/api/novita")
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


@app.post("/api/novita")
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


@app.patch("/api/preferenze")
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
    nuove, errore = preferenze.imposta(user, body)
    if errore:
        return JSONResponse({"error": errore}, status_code=400)
    if accende_backup:  # la prima copia parte subito: cosi' si vede che arriva
        asyncio.create_task(backup.giro())
    return {"preferenze": nuove}


@app.get("/manifest.webmanifest")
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


@app.get("/sw.js")
def service_worker():
    """Il service worker servito dalla radice, cosi' copre tutte le pagine (/chat compresa). Da /static/sw.js
    copriva solo /static/: Android non poteva installare Jack come app vera (niente canale delle notifiche) e
    serviceWorker.ready non arrivava mai, quindi i promemoria non si potevano attivare."""
    return Response((STATIC / "sw.js").read_bytes(), media_type="text/javascript",
                    headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@app.get("/api/memoria")
def api_memoria(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {
        "fatti": [_vista_fatto(f) for f in memoria.elenca_fatti(ai_router._chiave_memoria(user))],
        "categorie": [{"id": k, "nome": v} for k, v in memoria.CATEGORIE.items()],
    }


def _vista_fatto(f: dict) -> dict:
    return {"id": f["id"], "testo": f["testo"], "categoria": f.get("categoria", "altro"), "created_at": f.get("created_at")}


@app.delete("/api/memoria/{fatto_id}")
def api_elimina_fatto(request: Request, fatto_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not memoria.elimina_fatto(ai_router._chiave_memoria(user), fatto_id):
        return JSONResponse({"error": "informazione non trovata"}, status_code=404)
    return {"ok": True}


@app.post("/api/memoria")
async def api_aggiungi_fatto(request: Request):
    """Un ricordo scritto a mano dall'utente in Impostazioni > Memoria."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    testo = " ".join(str(corpo.get("testo") or "").split())
    if not testo:
        return JSONResponse({"error": "Scrivi cosa deve ricordare."}, status_code=400)
    if len(testo) > 300:
        return JSONResponse({"error": "Al massimo 300 caratteri."}, status_code=400)
    chiave = ai_router._chiave_memoria(user)
    if memoria.esiste_gia(chiave, testo):
        return JSONResponse({"error": "Lo sa già."}, status_code=409)
    if len(memoria.elenca_fatti(chiave)) >= memoria.MAX_RICORDI:
        return JSONResponse({"error": "La memoria è piena: togli qualche ricordo che non serve più."}, status_code=400)
    f = memoria.salva_fatto(chiave, testo, corpo.get("categoria"))
    return {"fatto": _vista_fatto(f)}


@app.patch("/api/memoria/{fatto_id}")
async def api_modifica_fatto(request: Request, fatto_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    testo = " ".join(str(corpo.get("testo") or "").split())
    if not testo:
        return JSONResponse({"error": "Il ricordo non può essere vuoto: per toglierlo usa la ×."}, status_code=400)
    if len(testo) > 300:
        return JSONResponse({"error": "Al massimo 300 caratteri."}, status_code=400)
    f = memoria.modifica_fatto(ai_router._chiave_memoria(user), fatto_id, testo, corpo.get("categoria"))
    if not f:
        return JSONResponse({"error": "informazione non trovata"}, status_code=404)
    return {"fatto": _vista_fatto(f)}


@app.post("/api/memoria/cancella-tutto")
async def api_cancella_memoria(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    errore = _controlla_password(user, body.get("password") or "")
    if errore:
        return errore
    return {"eliminate": memoria.elimina_tutti(ai_router._chiave_memoria(user))}


@app.get("/api/esporta")
def api_esporta(request: Request):
    """Scarica tutti i dati dell'utente in un file JSON. Le chat protette dal PIN
    entrano solo se il PIN e' stato inserito."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    dati = backup.dati_utente(user, con_protette=auth.pin_sbloccato(request, user))
    return JSONResponse(dati, headers={"Content-Disposition": 'attachment; filename="jack-i-miei-dati.json"'})


@app.post("/api/cancella-chat")
async def api_cancella_chat(request: Request):
    """Elimina tutte le chat dell'utente (non i progetti). Chiede la password. Le chat
    protette dal PIN si eliminano solo se sbloccate."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    errore = _controlla_password(user, body.get("password") or "")
    if errore:
        return errore
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    eliminate = saltate = 0
    for c in storage.elenca_conversazioni(user):
        if c["id"] in protette and not sbloccato:
            saltate += 1
            continue
        storage.elimina_conversazione(user, c["id"])
        eliminate += 1
    return {"eliminate": eliminate, "saltate": saltate}


@app.post("/api/mia-email")
async def api_mia_email(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip().lower()
    if not users.email_valida(email):
        return JSONResponse({"error": "Indirizzo email non valido."}, status_code=400)
    attuale = ((users.ottieni_utente(user) or {}).get("email") or "").lower()
    if email == attuale:
        return {"ok": True, "in_attesa": False}
    altro = users.trova_da_email(email)
    if altro and altro["username"] != user:
        return JSONResponse({"error": "Questa email è già usata da un altro account."}, status_code=409)
    if not email_sender.servizio_configurato():
        users.imposta_email(user, email)  # Jack sul proprio PC: nessun link da mandare
        return {"ok": True, "in_attesa": False}
    if time.time() - _ULTIMO_INVIO.get(email, 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di chiedere un altro link."}, status_code=429)
    # Prima il codice alla email di adesso (e' davvero lui?), poi il link a quella nuova (e' davvero sua?).
    errore = await _codice_email(user, "email", body.get("codice"))
    if errore:
        return errore
    try:
        await _manda_conferma(request, user, email, cambio=True)
    except email_sender.EmailError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return {"ok": True, "in_attesa": True,
            "messaggio": f"Ti abbiamo mandato un link a {email}: l'email cambia quando lo apri."}


# Risposte in preparazione, per utente: {conv_id: inizio}. Il lavoro continua sul server anche
# se la pagina si chiude, e il risultato viene salvato nella conversazione.
_IN_CORSO: dict[str, dict[str, float]] = {}
_TESTI_IN_CORSO: dict[tuple, str] = {}


# --- Conversazione vocale ---

# Limite per persona sulla voce (frasi dette e frasi ascoltate): largo per una conversazione
# normale, ma un programma che chiede a raffica non consuma la quota gratuita di tutti.
_VOCE_USO: dict[tuple[str, str], list[float]] = {}
VOCE_MAX_AL_MINUTO = 60
_VOCE_TROPPO = "Stai usando la voce molto in fretta: aspetta qualche secondo e riprova."


def _voce_troppo(user: str, tipo: str) -> bool:
    """True se `user` ha gia' fatto troppe richieste di `tipo` nell'ultimo minuto."""
    adesso = time.monotonic()
    recenti = [t for t in _VOCE_USO.get((user, tipo), ()) if adesso - t < 60]
    troppe = len(recenti) >= VOCE_MAX_AL_MINUTO
    if not troppe:
        recenti.append(adesso)
    _VOCE_USO[(user, tipo)] = recenti
    return troppe


@app.get("/api/voce/voci")
def api_voci(request: Request):
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"voci": voce.VOCI}


# --- Interprete a tavola (app/interprete.py, static/interprete.js): traduce e lo dice nella lingua dell'altro ---
@app.get("/api/interprete/lingue")
async def api_interprete_lingue(request: Request):
    from . import interprete
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"lingue": interprete.elenco()}


@app.post("/api/interprete/traduci")
async def api_interprete_traduci(request: Request):
    from . import interprete
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if not interprete.conta(user):
        return JSONResponse({"error": "Per oggi l'interprete ha tradotto tantissimo: riprende domani."}, status_code=429)
    try:
        tradotto = await interprete.traduci(str(body.get("testo") or ""), str(body.get("da") or ""), str(body.get("a") or ""))
    except interprete.ErroreInterprete as exc:
        return JSONResponse({"error": str(exc)}, status_code=400 if "Lingua" in str(exc) or "sentito" in str(exc) else 503)
    return {"traduzione": tradotto}


@app.post("/api/interprete/parla")
async def api_interprete_parla(request: Request):
    from . import interprete
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "parla"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    try:
        audio = await interprete.parla(str(body.get("testo") or ""), str(body.get("lingua") or ""))
    except interprete.ErroreInterprete as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/voce/parla")
async def api_voce_parla(request: Request):
    """Mp3 con la voce scelta dall'utente (o quella indicata, per l'anteprima)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "parla"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    # La voce arriva dall'app: leggere le preferenze a ogni frase rallentava. Il ritmo e' sempre
    # quello naturale (la scelta della velocita' non c'e' piu').
    prefs = {} if body.get("voce") else preferenze.ottieni(user)
    try:
        audio = await voce.parla(
            str(body.get("testo") or "")[:6000],
            str(body.get("voce") or prefs.get("voce") or voce.VOCE_PREDEFINITA),
        )
    except voce.VoceError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return Response(audio, media_type=voce.tipo_audio(audio), headers={"Cache-Control": "no-store"})


_RICHIAMI: dict[str, tuple[str, int]] = {}
MAX_RICHIAMI_GIORNO = 400


@app.post("/api/voce/trascrivi")
async def api_voce_trascrivi(request: Request, audio: UploadFile = File(...), lingua: str = Form("auto"), richiamo: str = Form("")):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "trascrivi"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    dati = await audio.read()
    if not dati or len(dati) > 15 * 1024 * 1024:
        return JSONResponse({"error": "Audio vuoto o troppo lungo."}, status_code=400)
    if richiamo:
        # «Ehi Jack» senza il riconoscimento del browser: frasi brevi, e non troppe al giorno
        # (il servizio gratuito di trascrizione e' lo stesso di tutto il resto).
        if len(dati) > 300 * 1024:
            return JSONResponse({"error": "Frase troppo lunga."}, status_code=400)
        oggi = datetime.now(timezone.utc).date().isoformat()
        giorno, n = _RICHIAMI.get(user, (oggi, 0))
        n = n + 1 if giorno == oggi else 1
        _RICHIAMI[user] = (oggi, n)
        if n > MAX_RICHIAMI_GIORNO:
            return JSONResponse({"error": "«Ehi Jack» ha ascoltato abbastanza per oggi: tocca il pulsante della voce."}, status_code=429)
    try:
        testo = await voce.trascrivi(dati, audio.filename or "voce.webm", lingua if re.fullmatch(r"[a-z]{2}", lingua or "") else "auto")  # l'interprete usa anche altre lingue
    except (voce.VoceError, attachments.AttachmentError) as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return {"testo": testo}


_ULTIMA_PROVA_EMAIL: dict[str, float] = {}


@app.post("/api/email-prova")
async def api_email_prova(request: Request):
    """Manda un'email di prova all'indirizzo di recupero: cosi' si vede subito se arriva."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    email = ((users.ottieni_utente(user) or {}).get("email") or "").strip()
    if not email:
        return JSONResponse({"error": "Prima salva la tua email di recupero."}, status_code=400)
    adesso = time.time()
    if adesso - _ULTIMA_PROVA_EMAIL.get(user, 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di mandarne un'altra."}, status_code=429)
    _ULTIMA_PROVA_EMAIL[user] = adesso
    try:
        await email_sender.invia_email_prova(email)
    except email_sender.EmailError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return {"ok": True, "messaggio": f"Email di prova inviata a {email}: controlla anche lo spam."}


@app.get("/password-dimenticata", response_class=HTMLResponse)
def pagina_password_dimenticata():
    return _pagina_accesso("dimenticata")


@app.post("/password-dimenticata", response_class=HTMLResponse)
async def password_dimenticata_modulo(request: Request, email: str = Form("")):
    email = email.strip().lower()
    utente = users.trova_da_email(email) if users.email_valida(email) else None
    if utente and time.time() - _ULTIMO_INVIO.get("reset:" + email, 0) > 60:
        _ULTIMO_INVIO["reset:" + email] = time.time()
        token = await asyncio.to_thread(users.genera_reset, utente["username"])
        try:
            await email_sender.invia_email_reset(email, f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}")
        except email_sender.EmailError:
            return _pagina_accesso("dimenticata", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                                   email, stato=503)
    return _pagina_accesso("dimenticata", email=email,
                           ok="Se l'email è collegata a un account, ti abbiamo mandato un link: vale un'ora.")


@app.post("/api/password-dimenticata")
async def api_password_dimenticata(request: Request):
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip()
    messaggio_generico = "Se l'indirizzo è collegato a un account, riceverai un'email con le istruzioni."
    utente = users.trova_da_email(email) if email else None
    # Un link al minuto per indirizzo, come dal modulo: se no chiunque brucia le email del giorno.
    if utente and time.time() - _ULTIMO_INVIO.get("reset:" + email.lower(), 0) > 60:
        _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
        token = users.genera_reset(utente["username"])
        link = f"{config.SITE_URL}/reset-password/{token}"
        try:
            await email_sender.invia_email_reset(email, link)
        except email_sender.EmailError as exc:
            return JSONResponse({"error": str(exc)}, status_code=503)
    return {"ok": True, "messaggio": messaggio_generico}


@app.get("/reset-password/{token}", response_class=HTMLResponse)
def pagina_reset_password(token: str):
    return _pagina_accesso("nuova-password", token=token)


@app.post("/reset-password/{token}", response_class=HTMLResponse)
async def reset_password_modulo(request: Request, token: str, password: str = Form("")):
    if len(password) < MINIMO_PASSWORD or len(password) > 200:
        return _pagina_accesso("nuova-password", "La password deve avere da 8 a 200 caratteri.", token=token, stato=400)
    username = users.consuma_reset(token)
    if not username:
        return _pagina_accesso("dimenticata", "Il link non è più valido: chiedine uno nuovo.", stato=404)
    if users.e_bloccato(users.ottieni_utente(username) or {}):  # sospeso: il link non lo fa rientrare
        return RedirectResponse("/?errore=sospeso", status_code=303)
    await asyncio.to_thread(users.imposta_password, username, password)
    users.segna_email_confermata(username)  # il link e' arrivato a quell'email: e' sua
    sid = dispositivi.nuovo_id()  # questo dispositivo resta dentro anche se le sessioni si chiudono adesso
    _scollega_gli_altri(username, sid)  # chi conosceva la vecchia password resta fuori
    await collegamento_pc.chiudi_tutti(username)
    conferme.avvisa(username, "password", accesso_esterno.indirizzo_base(request))
    if due_passaggi.attivo(username):
        return RedirectResponse("/?ok=password-cambiata", status_code=303)
    return _entra(username, sid)


@app.post("/api/reset-password")
async def api_reset_password(request: Request):
    body = await _corpo_json(request)
    token = str(body.get("token") or "")
    password = str(body.get("password") or "")
    if len(password) < MINIMO_PASSWORD:
        return JSONResponse({"error": "password troppo corta (minimo 8 caratteri)"}, status_code=400)
    username = users.consuma_reset(token)
    if not username:
        return JSONResponse({"error": "link non valido o scaduto: richiedine uno nuovo"}, status_code=404)
    if users.e_bloccato(users.ottieni_utente(username) or {}):
        return JSONResponse({"error": "Account sospeso. Scrivi all'assistenza per sapere perché."}, status_code=403)
    await asyncio.to_thread(users.imposta_password, username, password)
    users.segna_email_confermata(username)
    sid = dispositivi.nuovo_id()
    _scollega_gli_altri(username, sid)
    await collegamento_pc.chiudi_tutti(username)
    conferme.avvisa(username, "password", accesso_esterno.indirizzo_base(request))
    if due_passaggi.attivo(username):  # il link via email non salta il secondo passaggio: si rientra dal modulo
        return JSONResponse({"ok": True})
    sess_token = auth.create_session_token(username, sid)
    resp = JSONResponse({"ok": True})
    resp.set_cookie(auth.COOKIE_NAME, sess_token, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return resp


@app.get("/media/{nome}")
def serve_media(request: Request, nome: str):
    # I media generati (immagini/video creati da Jack) sono accessibili solo da
    # chi è loggato: non sono URL pubblici.
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    # Solo i file del proprio account: un indirizzo /media/ passato a qualcun altro non apre niente.
    # (Le chat condivise mostrano i loro file da una strada a parte.)
    if media.e_archivio(nome):
        # Nell'archivio R2: si manda li', con un indirizzo firmato che vale un'ora (anche per scorrere un video).
        mio = media.proprietario_ok(nome, user)
        indirizzo = media.indirizzo_lettura(nome) if mio and media.archivio_attivo() else None
        if not indirizzo:
            return JSONResponse({"error": "media non trovato"}, status_code=404)
        return RedirectResponse(indirizzo, status_code=302, headers={"Cache-Control": "private, max-age=600"})
    risultato = media.ottieni_media(nome, user)
    if not risultato:
        return JSONResponse({"error": "media non trovato"}, status_code=404)
    return risposta_media(request, *risultato)


def risposta_media(request: Request, content_type: str, dati: bytes, cache: str = "private, max-age=86400") -> Response:
    """Un file salvato nel database. HTML, SVG e gli altri tipi che il browser eseguirebbe si scaricano
    soltanto; video e audio si danno a pezzi (Range), se no su iPhone e iPad non partono."""
    tipo, in_linea = media.tipo_sicuro(content_type)
    intestazioni = {"Cache-Control": cache, "X-Content-Type-Options": "nosniff", "Accept-Ranges": "bytes"}
    if not in_linea:
        intestazioni["Content-Disposition"] = "attachment"
    pezzo = re.fullmatch(r"bytes=(\d*)-(\d*)", (request.headers.get("range") or "").strip())
    totale = len(dati)
    if pezzo and (pezzo[1] or pezzo[2]):
        if pezzo[1]:
            inizio, fine = int(pezzo[1]), min(int(pezzo[2]) if pezzo[2] else totale - 1, totale - 1)
        else:
            inizio, fine = max(0, totale - int(pezzo[2])), totale - 1
        if inizio >= totale or inizio > fine:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{totale}"})
        intestazioni["Content-Range"] = f"bytes {inizio}-{fine}/{totale}"
        return Response(content=dati[inizio:fine + 1], status_code=206, media_type=tipo, headers=intestazioni)
    return Response(content=dati, media_type=tipo, headers=intestazioni)


# --- Allegati: limiti del piano e caricamento diretto nell'archivio ---------------------------------

@app.get("/api/allegati/limiti")
def api_allegati_limiti(request: Request):
    """Per la chat (controlli prima di caricare) e per la pagina Piano."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        spazio = media.spazio_usato(user)
    except archivio.ErroreArchivio:
        spazio = None
    return piani.uso_allegati(user, media.archivio_attivo(), spazio)


@app.post("/api/allegati/prepara")
async def api_allegati_prepara(request: Request):
    """Il browser sta per allegare dei file: si controllano i limiti del piano e per ognuno si da' un indirizzo
    firmato a cui mandarlo direttamente (archivio R2), senza passare dal server. Contano come allegati di oggi."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not media.archivio_attivo():
        return JSONResponse({"error": "archivio spento", "diretto": True}, status_code=409)
    body = await _corpo_json(request)
    elenco = []
    for f in (body.get("file") or [])[:50]:
        if not isinstance(f, dict):
            continue
        nome = str(f.get("nome") or "file")[:200]
        try:
            peso, durata = max(0, int(f.get("peso") or 0)), max(0.0, float(f.get("durata") or 0))
        except (TypeError, ValueError):
            return JSONResponse({"error": "dati del file non validi"}, status_code=400)
        elenco.append({"nome": nome, "tipo": allegati.tipo_da(nome, str(f.get("tipo") or "")), "peso": peso, "durata": durata})
    if not elenco:
        return JSONResponse({"error": "nessun file"}, status_code=400)
    try:
        await asyncio.to_thread(archivio.prepara)  # la prima volta: bucket, CORS e pulizia automatica
        spazio = await asyncio.to_thread(media.spazio_usato, user)
        await asyncio.to_thread(piani.prenota_allegati, user, elenco, True, spazio)
    except piani.Limite as exc:
        return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=400)
    except archivio.ErroreArchivio:
        return JSONResponse({"error": "L'archivio dei file non risponde: riprova tra poco."}, status_code=503)
    breve = piani.regole_allegati(user, True)[1]["video_un_giorno"]
    pronti = []
    for f in elenco:
        url, chiave = media.nuovo_nel_archivio(user, f["tipo"], breve=breve and piani.genere_allegato(f["tipo"], f["nome"]) == "video")
        pronti.append({"url": url, "nome": f["nome"], "carica": archivio.indirizzo_caricamento(chiave)})
    media.aggiungi_spazio(user, sum(f["peso"] for f in elenco))
    return {"file": pronti}


@app.post("/api/allegati/annulla")
async def api_allegati_annulla(request: Request):
    """Caricamento non riuscito o annullato: i file mezzi caricati si cancellano e non contano."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    indirizzi = [str(u) for u in (body.get("file") or [])[:50] if media.e_archivio(str(u))]
    miei = [u for u in indirizzi if media.proprietario_ok(u, user)]
    if miei:
        with contextlib.suppress(Exception):
            await asyncio.to_thread(media.elimina_media, user, miei)
        await asyncio.to_thread(piani.restituisci_allegati, user, len(miei))
    return {"ok": True}


def _file_delle_chat(conv_ids: list[str]) -> list[str]:
    """Gli indirizzi /media/… nei messaggi di queste chat: allegati e immagini create da Jack."""
    indirizzi: list[str] = []
    for cid in conv_ids:
        with contextlib.suppress(Exception):
            for m in storage.messaggi_per_ai(cid):
                indirizzi += media.indirizzi_in(m.get("content") or "")
    return indirizzi


def _cancella_file(user: str, indirizzi: list[str]) -> None:
    """In sottofondo, dopo aver risposto: la chat e' gia' sparita, i suoi file la seguono."""
    if indirizzi:
        try:
            media.elimina_media(user, indirizzi)
        except Exception as exc:  # noqa: BLE001
            print(f"[media] non riesco a cancellare i file di una chat eliminata: {exc}", file=sys.stderr)


@app.post("/api/prova")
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


@app.post("/api/pagamenti/crediti")
async def api_compra_crediti(request: Request):
    """Pagina di pagamento Stripe per dei crediti extra: {"pacchetto": 0} o {"euro": 15} (il prezzo lo decide il server)."""
    async def fare(user, corpo):
        return {"url": await pagamenti.crea_pagamento(user, corpo, str(request.base_url))}
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/piano")
async def api_scegli_piano(request: Request):
    """Abbonarsi a {"piano"}, o passarci se l'abbonamento c'e' gia': {"url"} da aprire o {"fatto", "testo"}."""
    async def fare(user, corpo):
        return await pagamenti.scegli_piano(user, str(corpo.get("piano") or ""), str(request.base_url),
                                            consenso=corpo.get("consenso") is True)
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/recesso")
async def api_recesso(request: Request):
    """«Recedi dal contratto qui» (art. 54-bis del Codice del consumo): {"contratto", "nome", "email"}. Chiude il
    contratto, rimborsa la parte non usata e manda la ricevuta con data e ora."""
    async def fare(user, corpo):
        return await pagamenti.recedi(user, str(corpo.get("contratto") or ""), str(corpo.get("nome") or ""),
                                      str(corpo.get("email") or ""), str(request.base_url))
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/disdici")
async def api_disdici(request: Request):
    """Disdice l'abbonamento (resta fino alla fine del mese pagato); {"riattiva": true} lo riattiva."""
    async def fare(user, corpo):
        return await pagamenti.disdici(user, corpo.get("riattiva") is True)
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/portale")
async def api_portale_pagamenti(request: Request):
    """«Carta e fatture»: indirizzo del portale clienti di Stripe."""
    async def fare(user, corpo):
        return {"url": await pagamenti.portale(user, str(request.base_url))}
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/ricarica")
async def api_ricarica_automatica(request: Request):
    """Scelte della ricarica automatica {attiva, euro, soglia, tetto}: {"ricarica"} o {"url"} per salvare la carta."""
    async def fare(user, corpo):
        return await pagamenti.imposta_ricarica(user, corpo, str(request.base_url))
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/sincronizza")
async def api_sincronizza_pagamenti(request: Request):
    """Ritorno dal portale di Stripe: rilegge abbonamento e carta."""
    async def fare(user, corpo):
        return await pagamenti.sincronizza(user)
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/conferma")
async def api_conferma_pagamento(request: Request):
    """Al ritorno da una pagina di Stripe: chiede a Stripe com'e' andata (crediti, abbonamento o carta)."""
    async def fare(user, corpo):
        return await pagamenti.conferma(user, str(corpo.get("sessione") or ""))
    return await _pagamento(request, fare)


@app.post("/api/pagamenti/stripe")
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


@app.get("/api/mio-utilizzo")
def api_mio_utilizzo(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = users.ottieni_utente(user) or {}
    return {
        "secondi_oggi": storage.tempo_utilizzo_oggi(user),
        "messaggi_oggi": storage.conta_messaggi_oggi(user),
        "uso": dispositivi.utilizzo(user, _attivita_giorni(user)),
        "email": profilo.get("email"),
    }


def _attivita_giorni(user: str) -> dict:
    """Per ogni giorno degli ultimi 30 (ora italiana): messaggi mandati e titoli delle chat toccate.
    Le chat protette dal PIN contano nei numeri ma il loro titolo non compare."""
    try:
        dal = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
        messaggi = storage.messaggi_dal(user, dal)
        conv = {c["id"]: c for c in storage.elenca_conversazioni(user)}
        protette = storage.conv_bloccate(user)
    except Exception as exc:  # noqa: BLE001 - il grafico resta coi soli tempi
        print(f"[utilizzo] attivita' non disponibile: {exc!r}", file=sys.stderr)
        return {}
    giorni: dict[str, dict] = {}
    for m in messaggi:
        try:
            g = datetime.fromisoformat(str(m["created_at"]).replace("Z", "+00:00")).astimezone(promemoria.FUSO).date().isoformat()
        except ValueError:
            continue
        voce = giorni.setdefault(g, {"messaggi": 0, "chat": [], "_visti": set()})
        voce["messaggi"] += 1
        cid = m["conversation_id"]
        c = conv.get(cid)
        if c and cid not in voce["_visti"] and cid not in protette and not c.get("locked"):
            voce["_visti"].add(cid)
            voce["chat"].append(c.get("title") or "Chat")
    for voce in giorni.values():
        voce.pop("_visti", None)
        voce["chat"] = voce["chat"][:6]
    return giorni


@app.post("/api/presenza")
async def api_presenza(request: Request):
    """Battito dell'app aperta: registra il dispositivo e il tempo di utilizzo."""
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        secondi = max(0, min(60, int((await _corpo_json(request)).get("secondi") or 0)))
    except (TypeError, ValueError):
        secondi = 0
    if sessione.get("s"):
        await asyncio.to_thread(dispositivi.segna, sessione["u"], sessione["s"],
                                request.headers.get("user-agent", ""), secondi)
    return {"ok": True}


@app.get("/api/dispositivi")
def api_dispositivi(request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"dispositivi": dispositivi.elenco(sessione["u"], sessione.get("s"))}


@app.delete("/api/dispositivi/{sid}")
def api_scollega_dispositivo(sid: str, request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if sid == sessione.get("s"):
        return JSONResponse({"error": "Per scollegare questo dispositivo usa «Esci da Jack»."}, status_code=400)
    dispositivi.rimuovi(sessione["u"], sid)
    return {"ok": True}


_LAVORI_IN_CORSO: set = set()  # un lavoro lungo va avanti anche se il telefono si spegne


# --- Notifiche push (promemoria) --------------------------------------------

@app.get("/api/push/stato")
def api_push_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"disponibile": push.disponibile(), "chiave_pubblica": push.chiave_pubblica() if push.disponibile() else ""}


@app.post("/api/push/sottoscrivi")
async def api_push_sottoscrivi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        chiavi = dati["keys"]
        endpoint, p256dh, auth = dati["endpoint"], chiavi["p256dh"], chiavi["auth"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    if not push.indirizzo_valido(endpoint):  # solo i servizi di notifica veri, non un indirizzo qualsiasi
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    push.sottoscrivi(user, endpoint, p256dh, auth)
    return {"ok": True}


@app.post("/api/push/annulla")
async def api_push_annulla(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        endpoint = dati["endpoint"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    if any(s.get("endpoint") == endpoint for s in push.sottoscrizioni_di(user)):  # solo le proprie
        push.annulla_sottoscrizione(endpoint)
    return {"ok": True}


@app.get("/api/cerca")
def api_cerca(request: Request, q: str = ""):
    """Cerca nel testo dei messaggi dell'utente (mai nelle chat protette da PIN)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    q = q.strip()[:100]
    if len(q) < 2:
        return {"risultati": []}
    visti: set[str] = set()
    risultati = []
    # Una chat con tanti risultati non nasconde le altre: al massimo 2 per chat (qui se ne mostra uno).
    for r in storage.cerca_messaggi(user, q, limit=40, per_chat=2):
        if r["conversation_id"] in visti:
            continue
        visti.add(r["conversation_id"])
        testo = " ".join(r["estratto"].split())
        i = testo.lower().find(q.lower())
        inizio = max(0, i - 40) if i >= 0 else 0
        estratto = ("…" if inizio else "") + testo[inizio:inizio + 140]
        risultati.append({"id": r["conversation_id"], "titolo": r["titolo"] or "Chat", "estratto": estratto})
        if len(risultati) >= 15:
            break
    return {"risultati": risultati}


@app.get("/api/whoami")
def api_whoami(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = users.ottieni_utente(user) or {}
    interni = preferenze.interni(user)
    return {
        "username": user,
        "deve_cambiare_password": profilo.get("deve_cambiare_password", False),
        "email": profilo.get("email"),
        "email_in_attesa": profilo.get("email_in_attesa"),
        "email_attiva": bool(email_sender.servizio_configurato()),
        "ha_password": users.ha_password(profilo),
        "google": bool(profilo.get("google_sub")),
        "google_attivo": accesso_esterno.attivo("google"),
        "piano": piani.piano_di(user),
        "jack_code": piani.ammette(user, "jack_code"),
        "pc_locale": collegamento_pc.locale(),  # app di Jack sul PC: si collega da sola a Jack online
        "amministratore": piani.amministratore(user, profilo),
        "prova": piani.prova(user),
        "giorni_prova": piani.GIORNI_PROVA,
        "media": piani.uso_media(user),
        # Quanto si puo' allegare e quanto si e' usato (lo spazio solo se gia' contato: la pagina si apre subito).
        "allegati": piani.uso_allegati(user, media.archivio_attivo(), media.spazio_usato(user, solo_se_noto=True)),
        "crediti": {**crediti.stato(user), "pagamenti_attivi": pagamenti.attivi()},  # le due barre (batteria di 6 ore e settimana), crediti extra e regole  # foto di oggi e video della settimana: quanti usati e regole dei piani
        "pagamenti": pagamenti.stato(user, interni),  # abbonamento, carta salvata, ricarica automatica, prezzi
        "creato": profilo.get("created_at"),
        "da_configurare": bool(interni.get("_da_configurare")),
        "supporto_email": config.SUPPORTO_EMAIL,
    }


# Cosa sa fare Jack, raccontato nel primo messaggio secondo l'uso scelto.
_BENVENUTO_USI = {
    "studio": "**Studio** – ti spiego gli argomenti passo passo, ti preparo domande per ripassare e controllo i tuoi esercizi.",
    "lavoro": "**Lavoro** – scrivo email e documenti, riassumo testi lunghi e ti organizzo la settimana.",
    "scrittura": "**Scrittura** – correggo, miglioro e riscrivo i tuoi testi, o ti aiuto a partire da un'idea.",
    "programmazione": "**Programmazione** – scrivo e spiego codice, trovo gli errori e ti racconto come funzionano le cose.",
    "quotidiano": "**Tutti i giorni** – ricette, viaggi, consigli e idee: chiedimi quello che ti passa per la testa.",
}


def _messaggio_benvenuto(user: str) -> str:
    p = preferenze.ottieni(user)
    nome = (p.get("nome_preferito") or "").strip()
    righe = [f"Ciao{' ' + nome if nome else ''}, sono **Jack**! Piacere di conoscerti.", ""]
    usi = [u for u in p.get("usi") or [] if u in _BENVENUTO_USI]
    if usi:
        righe += ["Mi hai detto che ti servo soprattutto per:", ""] + [f"- {_BENVENUTO_USI[u]}" for u in usi] + [""]
    righe += [
        "Qualche cosa da sapere:",
        "",
        "- Posso **cercare sul web** e ti dico sempre da dove prendo le informazioni.",
        "- Mandami **foto, PDF e documenti**: li leggo e ci lavoriamo insieme.",
        "- Mi ricordo le cose importanti che mi dici: le vedi e le cancelli in **Impostazioni → Memoria**.",
        "- Puoi anche **parlarmi a voce** col pulsante accanto al microfono.",
        "",
        "Da dove cominciamo?",
    ]
    return "\n".join(righe)


@app.post("/api/configurazione/fatta")
def api_configurazione_fatta(request: Request):
    """Fine della configurazione del primo accesso: Jack scrive il suo primo messaggio."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    era = {}
    preferenze.aggiorna_interni(user, lambda d: era.setdefault("si", d.pop("_da_configurare", None)))
    if not era.get("si"):
        return {"ok": True, "conversazione": None}
    conv = storage.crea_conversazione(user)
    storage.rinomina_conversazione(user, conv["id"], "Benvenuto in Jack")
    storage.salva_messaggio(conv["id"], "assistant", _messaggio_benvenuto(user))
    return {"ok": True, "conversazione": conv["id"]}


@app.post("/api/esci-ovunque")
def api_esci_ovunque(request: Request):
    """Scollega tutti gli altri dispositivi (questo resta collegato)."""
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    scollegati = _scollega_gli_altri(sessione["u"], sessione.get("s"))
    return _cookie_nuovo(JSONResponse({"scollegati": scollegati}), sessione["u"], sessione.get("s"))


@app.post("/api/scollega-google")
def api_scollega_google(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not users.ha_password(users.ottieni_utente(user) or {}):
        return JSONResponse({"error": "Prima crea una password: senza Google non potresti più entrare."}, status_code=400)
    users.scollega_accesso(user, "google")
    return {"ok": True}


@app.post("/api/crea-password")
async def api_crea_password(request: Request):
    """Per chi e' entrato solo con Google: manda il link per scegliere una password."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    email = ((users.ottieni_utente(user) or {}).get("email") or "").strip()
    if not email:
        return JSONResponse({"error": "Al tuo account non è collegata nessuna email."}, status_code=400)
    if time.time() - _ULTIMO_INVIO.get("reset:" + email.lower(), 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di chiedere un altro link."}, status_code=429)
    _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
    token = await asyncio.to_thread(users.genera_reset, user)
    try:
        await email_sender.invia_email_reset(email, f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}")
    except email_sender.EmailError as exc:
        print(f"[email] link per la password non inviato: {exc}", flush=True)
        return JSONResponse({"error": "Non riesco a mandarti l'email in questo momento: riprova tra poco."}, status_code=503)
    return {"ok": True, "messaggio": f"Ti abbiamo mandato un link a {email} per scegliere la password."}


@app.post("/api/elimina-account")
async def api_elimina_account(request: Request):
    """Elimina l'account e tutti i suoi dati. Chiede la password (se l'account ne ha una)
    e la parola ELIMINA, per non farlo per sbaglio."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if str(body.get("conferma") or "").strip().upper() != "ELIMINA":
        return JSONResponse({"error": "Scrivi ELIMINA per confermare."}, status_code=400)
    errore = _controlla_password(user, body.get("password") or "")
    if errore:
        return errore
    errore = await _codice_email(user, "elimina", body.get("codice"))
    if errore:
        return errore
    email = await asyncio.to_thread(conferme.email_di, user)
    try:
        await pagamenti.chiudi_tutto(user)  # prima si ferma l'abbonamento: niente addebiti a un account che non c'e' piu'
    except pagamenti.PagamentoError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    await asyncio.to_thread(_elimina_tutto_di, user)
    await collegamento_pc.chiudi_tutti(user, "Account eliminato.")  # i PC collegati adesso vengono staccati
    if email:
        conferme.avvisa(user, "eliminato", accesso_esterno.indirizzo_base(request), a=email)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


def _elimina_tutto_di(user: str) -> None:
    for c in storage.elenca_conversazioni(user):
        with contextlib.suppress(Exception):
            storage.elimina_conversazione(user, c["id"])
    for p in storage.elenca_progetti(user):
        with contextlib.suppress(Exception):
            storage.elimina_progetto(user, p["id"], elimina_chat=True)
    with contextlib.suppress(Exception):
        memoria.elimina_tutti(ai_router._chiave_memoria(user))
    with contextlib.suppress(Exception):
        for p in promemoria.elenca(user, solo_da_fare=False):
            promemoria.elimina(user, p["id"])
    with contextlib.suppress(Exception):
        for s in push.sottoscrizioni_di(user):
            push.annulla_sottoscrizione(s["endpoint"])
    with contextlib.suppress(Exception):
        famiglia.esci(user)  # prima degli allegati: la famiglia (salvata a suo nome) passa a chi resta
    with contextlib.suppress(Exception):
        media.elimina_tutti(user)  # allegati e immagini create da Jack, nel database e nell'archivio
    with contextlib.suppress(Exception):
        from . import pubblicate  # le app online dell'account vanno via con lui
        pubblicate.ritira_tutte(user)
    with contextlib.suppress(Exception):  # i link condivisi smettono di funzionare
        for v in condivisioni.elenca(user):
            condivisioni.revoca(user, v["conv_id"])
    with contextlib.suppress(Exception):
        segnalazioni.elimina_di(user)
    preferenze.elimina_tutto(user)
    users.elimina_utente(user)


@app.get("/api/conversations")
def api_list_conversations(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return _elenco_chat(user, auth.pin_sbloccato(request, user))


# Le vecchie sessioni di Jack Code (tolto) stavano in progetti dal nome speciale: si mostrano
# come progetti normali, con un nome leggibile, cosi' le chat non si perdono.
_NOME_VECCHIO_CODE = "__jack_code__"


def _nome_leggibile(nome: str) -> str:
    if nome == _NOME_VECCHIO_CODE:
        return "Jack Code"
    if nome.startswith(_NOME_VECCHIO_CODE + "/"):
        return "Jack Code · " + nome.split("/", 1)[1]
    return nome


def _in_parallelo(*funzioni):
    """Esegue insieme letture indipendenti dal database: con Supabase ognuna e' una
    richiesta in rete, una dopo l'altra sommavano i tempi (l'elenco chat ci metteva 1-2 s)."""
    with ThreadPoolExecutor(max_workers=len(funzioni)) as ex:
        return [f.result() for f in [ex.submit(fn) for fn in funzioni]]


def _elenco_chat(user: str, sbloccato: bool) -> dict:
    protette, progetti_raw, tutte, pin, interni = _in_parallelo(
        lambda: storage.conv_bloccate(user),
        lambda: storage.elenca_progetti(user),
        lambda: storage.elenca_conversazioni(user),
        lambda: users.ha_pin(user),
        lambda: preferenze.interni(user),
    )
    luoghi = interni.get("_code_luoghi") or {}
    di_codice = set(interni.get("_code_progetti") or [])
    nominati = set(interni.get("_code_nominati") or [])
    convs = []
    for c in tutte:
        protetta = c["id"] in protette
        nascosta = protetta and not sbloccato
        convs.append({**c, "protetta": protetta, "nascosta": nascosta, "title": "" if nascosta else c["title"]})
    progetti = []
    for p in progetti_raw:
        nascosto = bool(p.get("locked")) and not sbloccato
        luogo = luoghi.get(p["id"]) if isinstance(luoghi.get(p["id"]), dict) else None
        voce = {
            "id": p["id"], "name": "" if nascosto else _nome_leggibile(p["name"]),
            "instructions": "" if nascosto else p.get("instructions", ""),
            "pinned": bool(p.get("pinned")), "locked": bool(p.get("locked")), "nascosto": nascosto,
            "tipo": "codice" if (luogo or p["id"] in di_codice) else (p.get("tipo") or "chat"),
        }
        if luogo and not nascosto:
            voce["luogo"] = {"pc": luogo.get("pc"), "cartella": luogo.get("cartella"), "tipo": luogo.get("tipo") or "",
                             "pc_nome": collegamento_pc.nome_di(user, str(luogo.get("pc") or ""))}
        if voce["tipo"] == "codice":
            voce["code"] = (luogo.get("tipo") or "cartella") if luogo else (
                "progetto" if p["id"] in nominati else "sessione")
        progetti.append(voce)
    return {
        "conversations": convs,
        "projects": progetti,
        "pin_impostato": pin,
        "sbloccato": sbloccato,
        "memoria_persistente": storage.is_persistente() or config.DATI_LOCALI,
    }


def _bloccata_e_chiusa(request: Request, user: str, conv_id: str) -> bool:
    """True se la chat è protetta col PIN e questo browser non l'ha sbloccata."""
    return storage.conversazione_bloccata(user, conv_id) and not auth.pin_sbloccato(request, user)


_ERRORE_PIN = {"error": "Chat o progetto bloccato: inserisci il PIN per aprirlo.", "bloccata": True}


@app.post("/api/conversations")
async def api_create_conversation(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        body = await _corpo_json(request)
    except Exception:
        body = {}
    project_id = (body or {}).get("project_id") or None
    if project_id:
        p = storage.ottieni_progetto(user, project_id)
        if not p:
            return JSONResponse({"error": "progetto non trovato"}, status_code=404)
        if p.get("locked") and not auth.pin_sbloccato(request, user):
            return JSONResponse(_ERRORE_PIN, status_code=423)
    conv = storage.crea_conversazione(user, project_id)
    # Creata da dentro l'area protetta: nasce gia' bloccata col PIN.
    protetta = bool((body or {}).get("protetta")) and users.ha_pin(user) and auth.pin_sbloccato(request, user)
    if protetta and not project_id:
        storage.aggiorna_conversazione(user, conv["id"], {"locked": True})
    return {"id": conv["id"], "title": conv["title"], "project_id": project_id, "locked": protetta and not project_id}


@app.get("/api/conversations/{conv_id}/messages")
def api_conversation_messages(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv, bloccata, messaggi = _in_parallelo(
        lambda: storage.ottieni_conversazione(user, conv_id),
        lambda: storage.conversazione_bloccata(user, conv_id),
        lambda: storage.tutti_messaggi(conv_id),
    )
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if bloccata and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    return {"messages": messaggi}


@app.get("/api/conversations/{conv_id}/condividi")
def api_condividi_stato(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    token = condivisioni.token_esistente(user, conv_id)
    return {"condivisa": bool(token), "token": token}


@app.post("/api/conversations/{conv_id}/condividi")
def api_condividi_crea(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv = storage.ottieni_conversazione(user, conv_id)
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if storage.conversazione_bloccata(user, conv_id):  # bloccata lei, o il progetto in cui sta
        return JSONResponse({"error": "Una chat bloccata col PIN non si può condividere: togli prima il blocco."}, status_code=400)
    token = condivisioni.crea(user, conv_id)
    return {"token": token, "url": f"{config.SITE_URL}/condivisi/{token}"}


@app.delete("/api/conversations/{conv_id}/condividi")
def api_condividi_revoca(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    condivisioni.revoca(user, conv_id)
    return {"ok": True}


@app.get("/api/condivisi/{token}")
def api_condivisi_pubblico(token: str):
    """Nessuna autenticazione: chiunque col link vede i messaggi, come ChatGPT/Claude
    con i loro link di condivisione. Una chat bloccata col PIN non è mai visibile qui,
    anche se era stata condivisa prima di essere bloccata."""
    voce = condivisioni.voce_di(token)
    if not voce:
        return JSONResponse({"error": "Link non valido o non più attivo."}, status_code=404)
    conv = storage.ottieni_conversazione(voce["username"], voce["conv_id"])
    if not conv or storage.conversazione_bloccata(voce["username"], voce["conv_id"]):
        return JSONResponse({"error": "Link non valido o non più attivo."}, status_code=404)
    return {
        "titolo": conv.get("title") or "Conversazione condivisa",
        "messaggi": [{"role": m["role"], "content": m["content"]} for m in storage.tutti_messaggi(voce["conv_id"])],
    }


@app.get("/condivisi/{token}")
def pagina_condivisa(token: str):
    if not condivisioni.conv_id_di(token):
        return HTMLResponse("<h1>Link non valido o non più attivo.</h1>", status_code=404)
    return _pagina("condiviso.html")


@app.patch("/api/conversations/{conv_id}")
async def api_update_conversation(request: Request, conv_id: str):
    """Rinomina, fissa, sposta in un progetto o blocca col PIN (i campi presenti)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if _bloccata_e_chiusa(request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    body = await _corpo_json(request)
    campi: dict = {}
    if "pinned" in body:
        campi["pinned"] = bool(body["pinned"])
    if "archived" in body:
        campi["archived"] = bool(body["archived"])
        if campi["archived"]:
            campi["pinned"] = False  # in archivio non resta fissata in alto
    if "locked" in body:
        if body["locked"] and not users.ha_pin(user):
            return JSONResponse({"error": "Imposta prima un PIN nelle impostazioni."}, status_code=400)
        campi["locked"] = bool(body["locked"])
    if "project_id" in body:
        campi["project_id"] = body["project_id"] or None
    if "title" in body:
        titolo = str(body.get("title") or "").strip()
        if not titolo:
            return JSONResponse({"error": "titolo vuoto"}, status_code=400)
        if not storage.rinomina_conversazione(user, conv_id, titolo[:60]):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    try:
        aggiornata = not campi or storage.aggiorna_conversazione(user, conv_id, campi)
    except storage.ColonnaMancante:
        return JSONResponse(_ERRORE_COLONNA_ARCHIVIO, status_code=503)
    if not aggiornata:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    return {"ok": True}


_ERRORE_COLONNA_ARCHIVIO = {"error": "L'archivio non è ancora attivo: nel database manca la colonna «archived» "
                                     "(va eseguito lo schema aggiornato in Supabase)."}


@app.post("/api/archivia-tutte")
def api_archivia_tutte(request: Request):
    """Archivia tutte le chat fuori dai progetti (non quelle protette dal PIN se l'area è chiusa)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    fatte = 0
    try:
        for c in storage.elenca_conversazioni(user):
            if c.get("archived") or c.get("project_id") or (c["id"] in protette and not sbloccato):
                continue
            storage.aggiorna_conversazione(user, c["id"], {"archived": True, "pinned": False})
            fatte += 1
    except storage.ColonnaMancante:
        return JSONResponse(_ERRORE_COLONNA_ARCHIVIO, status_code=503)
    return {"archiviate": fatte}


@app.get("/api/condivisioni")
def api_condivisioni(request: Request):
    """I link pubblici attivi dell'utente, con il titolo della chat (nascosto se protetta e chiusa)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    per_id = {c["id"]: c for c in storage.elenca_conversazioni(user)}
    elenco = []
    for v in condivisioni.elenca(user):
        conv = per_id.get(v["conv_id"])
        if not conv:
            continue
        nascosta = v["conv_id"] in protette and not sbloccato
        elenco.append({
            "conv_id": v["conv_id"], "url": f"{config.SITE_URL}/condivisi/{v['token']}",
            "titolo": "Chat protetta" if nascosta else (conv.get("title") or "Chat senza titolo"),
            "attivo": v["conv_id"] not in protette,
        })
    return {"condivisioni": elenco}


@app.delete("/api/condivisioni")
def api_revoca_tutte(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    voci = condivisioni.elenca(user)
    for v in voci:
        condivisioni.revoca(user, v["conv_id"])
    return {"revocati": len(voci)}


@app.delete("/api/conversations/{conv_id}")
def api_delete_conversation(request: Request, conv_id: str, background_tasks: BackgroundTasks, solo_vuota: bool = False):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if _bloccata_e_chiusa(request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    # La pulizia automatica delle chat vuote non tocca mai quelle piene o con Jack al lavoro.
    if solo_vuota and (conv_id in _IN_CORSO.get(user, {}) or storage.messaggi(conv_id)):
        return {"ok": False}
    indirizzi = _file_delle_chat([conv_id])
    storage.elimina_conversazione(user, conv_id)
    background_tasks.add_task(_cancella_file, user, indirizzi)
    return {"ok": True}


# --- Progetti ---------------------------------------------------------------

def _segna_codice(user: str, pid: str) -> None:
    """Ricorda che un progetto e' di Jack Code anche se il database non ha la colonna «tipo»
    (altrimenti le sue sessioni finirebbero tra le chat normali)."""
    def aggiorna(dati: dict) -> None:
        ids = [x for x in (dati.get("_code_progetti") or []) if isinstance(x, str)]
        if pid not in ids:
            dati["_code_progetti"] = (ids + [pid])[-500:]
    preferenze.aggiorna_interni(user, aggiorna)


def _e_codice(user: str, p: dict) -> bool:
    if p.get("tipo") == "codice":
        return True
    interni = preferenze.interni(user)
    return p.get("id") in (interni.get("_code_progetti") or []) or p.get("id") in (interni.get("_code_luoghi") or {})


@app.post("/api/projects")
async def api_create_project(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nome = str(body.get("name") or "").strip()
    if not nome:
        return JSONResponse({"error": "Dai un nome al progetto."}, status_code=400)
    tipo = "codice" if body.get("tipo") == "codice" else "chat"
    if tipo == "codice" and not piani.ammette(user, "jack_code"):
        return JSONResponse({"error": piani.messaggio_blocco("jack_code"), "piano_richiesto": "plus"}, status_code=402)
    istruzioni = str(body.get("instructions") or "").strip()[:4000]
    try:
        p = storage.crea_progetto(user, nome[:60], istruzioni, tipo)
    except Exception:  # noqa: BLE001 - database senza la colonna «tipo»: si segna a parte che e' di codice
        if tipo == "chat":
            raise
        p = storage.crea_progetto(user, nome[:60], istruzioni, "chat")
    if tipo == "codice":
        _segna_codice(user, p["id"])
    return {"id": p["id"], "name": p["name"], "tipo": tipo}


@app.patch("/api/projects/{pid}")
async def api_update_project(request: Request, pid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    p = storage.ottieni_progetto(user, pid)
    if not p:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    body = await _corpo_json(request)
    campi: dict = {}
    if "name" in body:
        nome = str(body.get("name") or "").strip()
        if not nome:
            return JSONResponse({"error": "Dai un nome al progetto."}, status_code=400)
        campi["name"] = nome[:60]
    if "instructions" in body:
        campi["instructions"] = str(body.get("instructions") or "").strip()[:4000]
    if "pinned" in body:
        campi["pinned"] = bool(body["pinned"])
    if "locked" in body:
        if body["locked"] and not users.ha_pin(user):
            return JSONResponse({"error": "Imposta prima un PIN nelle impostazioni."}, status_code=400)
        campi["locked"] = bool(body["locked"])
    storage.aggiorna_progetto(user, pid, campi)
    return {"ok": True}


@app.delete("/api/projects/{pid}")
def api_delete_project(request: Request, pid: str, background_tasks: BackgroundTasks, chat: str = "sposta"):
    """chat=sposta (predefinito): le chat del progetto tornano tra quelle normali;
    chat=elimina: vengono eliminate insieme al progetto."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    p = storage.ottieni_progetto(user, pid)
    if not p:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    indirizzi = []
    if chat == "elimina":
        indirizzi = _file_delle_chat([c["id"] for c in storage.elenca_conversazioni(user) if c.get("project_id") == pid])
    storage.elimina_progetto(user, pid, elimina_chat=(chat == "elimina"))
    background_tasks.add_task(_cancella_file, user, indirizzi)
    if _e_codice(user, p):
        codice.elimina_progetto(user, pid)  # con Supabase ci pensa gia' la cascata
    return {"ok": True}


# --- Jack Code: i computer collegati ------------------------------------------------
# Jack lavora sui file di un PC dell'utente: il PC si collega a /ws/pc (app/agente_pc.py) e il
# server gli passa le richieste (app/collegamento_pc.py). Le regole su cosa si puo' toccare le
# controlla il PC stesso (app/pc_strumenti.py).

JACK_ONLINE = os.environ.get("JACK_ONLINE", "https://jack-ai-koka.onrender.com").rstrip("/")
_ONLINE: dict = {"fermo": None}


def _comando_sfondo() -> list[str] | None:
    """App di Jack sul PC (Windows): come si accende «Jack in sottofondo» (lo passa scripts/app_jack.py)."""
    try:
        comando = json.loads(os.environ.get("JACK_SFONDO") or "null")
    except ValueError:
        return None
    return comando if isinstance(comando, list) and comando and all(isinstance(x, str) for x in comando) else None


def _sfondo_acceso() -> bool:
    import socket

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 8795))  # la porta che tiene Jack in sottofondo (desktop/jack_windows.py)
        return False
    except OSError:
        return True
    finally:
        s.close()


def _avvia_online(server: str, codice: str) -> None:
    """Solo sull'app di Jack sul PC: collega questo computer a Jack online (per usarlo dal telefono).
    Su Windows il collegamento lo tiene «Jack in sottofondo», cosi' resta anche a finestra chiusa;
    senza (prove, Linux) lo tiene questo server finche' e' acceso."""
    import subprocess
    import threading

    comando = _comando_sfondo()
    if comando:
        if not _sfondo_acceso():
            try:
                subprocess.Popen(comando, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=0x00000008 | 0x08000000 | 0x00000200)
            except OSError as exc:
                print(f"[pc] sottofondo non avviato: {exc}", file=sys.stderr)
        return
    if _ONLINE["fermo"]:
        _ONLINE["fermo"].set()
    fermo = threading.Event()
    _ONLINE["fermo"] = fermo
    asyncio.get_running_loop().create_task(agente_pc.collegati(server, codice, fermo))


def _ferma_online() -> None:
    if _ONLINE["fermo"]:
        _ONLINE["fermo"].set()
    agente_pc.togli_config()
    agente_pc.STATO.update(stato="spento", messaggio="", nome="")
    if _comando_sfondo() and os.name == "nt":  # non riparte piu' con Windows
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                                winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, "Jack")
        except OSError:
            pass


def _utente_code(request: Request) -> tuple[str | None, JSONResponse | None]:
    user = _require_user(request)
    if not user:
        return None, JSONResponse({"error": "non autenticato"}, status_code=401)
    if not piani.ammette(user, "jack_code"):
        return None, JSONResponse({"error": piani.messaggio_blocco("jack_code"), "piano_richiesto": "plus"},
                                  status_code=402)
    return user, None


def _stato_online() -> dict | None:
    if not collegamento_pc.locale():
        return None
    cfg = agente_pc.leggi_config() or {}
    s = agente_pc.leggi_stato() if _comando_sfondo() else agente_pc.STATO
    return {"configurato": bool(cfg), "server": cfg.get("server", ""), "stato": s.get("stato", "spento") if cfg else "spento",
            "messaggio": s.get("messaggio", "") if cfg else "", "nome": s.get("nome", "") if cfg else "",
            "utente": agente_pc.utente_del_codice(cfg.get("codice", "")) if cfg else "",
            "rifiutato": agente_pc.rifiutato(), "pausa": bool(cfg) and agente_pc.in_pausa()}


async def _aspetta_online(secondi: float = 20) -> None:
    for _ in range(int(secondi * 2)):  # Render gratuito puo' essere addormentato
        await asyncio.sleep(0.5)
        if (_stato_online() or {}).get("stato") in ("collegato", "errore"):
            break


@app.get("/api/code/pc")
async def api_code_pc(request: Request):
    user, errore = _utente_code(request)
    if errore:
        return errore
    if collegamento_pc.locale():
        await asyncio.to_thread(collegamento_pc.migra_questo_pc, user)
    dati = await asyncio.to_thread(preferenze.interni, user)
    mio = collegamento_pc.questo_id()
    return {"pc": collegamento_pc.elenco(user, dati), "locale": collegamento_pc.locale(), "online": _stato_online(),
            "proposte": [x for x in collegamento_pc.proposte(user, dati) if x["id"] != mio]}


_PC_ID = re.compile(r"[A-Za-z0-9_-]{16,64}")


@app.post("/api/code/pc/codice")
async def api_code_pc_codice(request: Request):
    """Il codice con cui un PC si collega a questo account: lo chiede Jack.exe quando l'utente tocca
    «Collega» (li' o sul telefono). Con «pc_id» il PC torna tra quelli buoni anche se era stato tolto."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc_id = str(body.get("pc_id") or "")
    if _PC_ID.fullmatch(pc_id):
        await collegamento_pc.riammetti(user, pc_id)
    try:
        return {"codice": await asyncio.to_thread(collegamento_pc.nuovo_codice, user)}
    except collegamento_pc.ErroreCollegamento as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@app.post("/api/code/pc/proposta")
async def api_code_pc_proposta(request: Request, dopo: BackgroundTasks):
    """Jack aperto su un computer non ancora collegato: lo annuncia, cosi' «Avviare la connessione?» compare
    anche sul telefono, e intanto sa se dal telefono hanno gia' detto di si'."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc_id, sistema, host = str(body.get("pc_id") or ""), str(body.get("sistema") or ""), str(body.get("host") or "")
    if collegamento_pc.locale():
        import socket

        pc_id, sistema, host = collegamento_pc.questo_id(), collegamento_pc.pc_strumenti.info()["sistema"], socket.gethostname()
    if not _PC_ID.fullmatch(pc_id):
        return JSONResponse({"error": "PC non riconosciuto."}, status_code=400)
    stato, nuova = await asyncio.to_thread(collegamento_pc.proponi, user, pc_id, sistema, host)
    if nuova:  # una notifica sola, la prima volta
        dopo.add_task(push.manda, user, "Jack", "Hai aperto Jack su un computer. Avviare la connessione?", "/code")
    return {"stato": stato, "pc_id": pc_id}


@app.post("/api/code/pc/proposta/{pc_id}")
async def api_code_pc_proposta_risposta(request: Request, pc_id: str):
    """La risposta dal telefono (o da un altro dispositivo): {"si": true|false}."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    if not await asyncio.to_thread(collegamento_pc.rispondi_proposta, user, pc_id, body.get("si") is True):
        return JSONResponse({"error": "Su quel computer Jack e' stato chiuso: riaprilo e riprova."}, status_code=404)
    return {"ok": True}


@app.post("/api/code/pc/{pc_id}/pausa")
async def api_code_pc_pausa(request: Request, pc_id: str):
    """{"pausa": true} = «Scollega per ora», false = «Ricollega». Da qualunque dispositivo dell'account."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    si = body.get("pausa") is True
    pc_id = collegamento_pc.vero_pc(pc_id)
    if collegamento_pc.e_questo(pc_id):
        agente_pc.metti_pausa(si)  # l'app sul PC: lo dice lei a Jack online
    try:
        await collegamento_pc.metti_pausa(user, pc_id, si)
    except collegamento_pc.ErroreCollegamento as exc:
        if not collegamento_pc.e_questo(pc_id):
            return JSONResponse({"error": str(exc)}, status_code=404)
    return {"pausa": si}


@app.patch("/api/code/pc/{pc_id}")
async def api_code_pc_rinomina(request: Request, pc_id: str):
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    try:
        return {"nome": collegamento_pc.rinomina(user, pc_id, str(body.get("nome") or ""))}
    except collegamento_pc.ErroreCollegamento as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@app.delete("/api/code/pc/{pc_id}")
async def api_code_pc_dimentica(request: Request, pc_id: str):
    user, errore = _utente_code(request)
    if errore:
        return errore
    await collegamento_pc.dimentica(user, pc_id)
    return {"ok": True}


@app.post("/api/code/cartelle")
async def api_code_cartelle(request: Request):
    """Per scegliere la cartella di una sessione: le sottocartelle di un percorso sul PC."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    esito = await collegamento_pc.chiedi(user, str(body.get("pc") or ""), "cartelle",
                                         {"percorso": str(body.get("percorso") or "")}, attesa=30)
    if not esito.get("ok"):
        return JSONResponse({"error": esito.get("errore") or "Non riesco a leggere le cartelle."}, status_code=400)
    return esito


@app.post("/api/code/sessioni")
async def api_code_nuova_sessione(request: Request):
    """Nuova sessione di Jack Code. La cartella e' facoltativa:
    - con una cartella del PC: un progetto legato a PC e cartella (le sessioni li' stanno insieme);
    - senza: una sessione con il suo spazio sul PC (Documenti\\Jack Code\\...), o un progetto col suo
      nome se arriva «progetto»; se nessun PC e' acceso i file stanno su Jack online (nel browser)."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc = collegamento_pc.vero_pc(str(body.get("pc") or ""))
    cartella = str(body.get("cartella") or "").strip()
    if not cartella:
        return await _nuova_senza_cartella(user, pc, str(body.get("progetto") or "").strip(), str(body.get("testo") or ""))
    esito = await collegamento_pc.chiedi(user, pc, "cartelle", {"percorso": cartella}, attesa=30)
    if not esito.get("ok"):
        return JSONResponse({"error": esito.get("errore") or "Cartella non raggiungibile."}, status_code=400)
    if not esito.get("valida"):
        return JSONResponse({"error": esito.get("motivo") or "Scegli un'altra cartella."}, status_code=400)
    cartella = esito["percorso"]
    # La stessa cartella dello stesso PC = lo stesso progetto: le sue sessioni stanno insieme.
    gia = collegamento_pc.progetto_per_luogo(user, pc, cartella)
    vecchio = storage.ottieni_progetto(user, gia) if gia else None
    if vecchio and not vecchio.get("locked"):
        return {"id": vecchio["id"], "name": _nome_leggibile(vecchio["name"]), "tipo": "codice", "code": "cartella",
                "luogo": {"pc": pc, "cartella": cartella, "pc_nome": collegamento_pc.nome_di(user, pc)}}
    nome_cartella = Path(cartella.replace("\\", "/")).name or cartella
    nome = nome_cartella if len(nome_cartella) <= 60 else nome_cartella[:59].rstrip() + "…"
    p = _crea_progetto_code(user, nome)
    collegamento_pc.imposta_luogo(user, p["id"], pc, cartella)
    return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": "cartella",
            "luogo": {"pc": pc, "cartella": cartella, "pc_nome": collegamento_pc.nome_di(user, pc)}}


def _crea_progetto_code(user: str, nome: str) -> dict:
    try:
        p = storage.crea_progetto(user, nome, "", "codice")
    except Exception:  # noqa: BLE001 - database senza la colonna «tipo»: basta il segno di Code
        p = storage.crea_progetto(user, nome, "", "chat")
    _segna_codice(user, p["id"])
    return p


async def _nuova_senza_cartella(user: str, pc: str, nome_progetto: str, testo: str) -> dict:
    tipo = "progetto" if nome_progetto else "sessione"
    nome = re.sub(r"\s+", " ", nome_progetto or testo).strip()[:60].strip() or "Nuova sessione"
    avviso = ""
    if pc and pc != "browser":
        esito = await collegamento_pc.chiedi(user, pc, "spazio", {"nome": nome}, attesa=30)
        if esito.get("ok") and esito.get("percorso"):
            p = _crea_progetto_code(user, nome)
            collegamento_pc.imposta_luogo(user, p["id"], pc, esito["percorso"], tipo)
            return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": tipo,
                    "luogo": {"pc": pc, "cartella": esito["percorso"], "pc_nome": collegamento_pc.nome_di(user, pc), "tipo": tipo}}
        avviso = f"{collegamento_pc.nome_di(user, pc)} non risponde: i file stanno su Jack e li provi qui con «Avvia»."
    # Nessun PC acceso: i file stanno su Jack online e si provano nel browser.
    p = _crea_progetto_code(user, nome)
    if tipo == "progetto":
        collegamento_pc.segna_nominato(user, p["id"])
    return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": tipo, "avviso": avviso}


def _luogo_di(user: str, body: dict) -> tuple[str, dict] | JSONResponse:
    pid = str(body.get("progetto") or "")
    luogo = collegamento_pc.luogo(user, pid) if pid else None
    if not luogo:
        return JSONResponse({"error": "Sessione non trovata."}, status_code=404)
    return pid, luogo


@app.post("/api/code/anteprima")
async def api_code_anteprima(request: Request):
    """Indirizzo dell'anteprima dei siti di una sessione e le pagine HTML della cartella."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    trovato = _luogo_di(user, await _corpo_json(request))
    if isinstance(trovato, JSONResponse):
        return trovato
    pid, luogo = trovato
    esito = await collegamento_pc.chiedi(user, luogo["pc"], "cerca_file", {"cartella": luogo["cartella"], "nome": "*.html"}, attesa=20)
    pagine = []
    if esito.get("ok"):
        pagine = [r.strip() for r in str(esito.get("testo") or "").splitlines()
                  if r.strip().lower().endswith(".html") and not r.startswith("…")][:40]
        pagine.sort(key=lambda r: (r.count("/"), r.lower() != "index.html", r.lower()))
    return {"base": f"/code/anteprima/{collegamento_pc.firma_anteprima(user, pid)}/", "pagine": pagine,
            "acceso": bool(esito.get("ok")), "errore": None if esito.get("ok") else esito.get("errore")}


_TIPI_WEB = {
    "html": "text/html; charset=utf-8", "htm": "text/html; charset=utf-8", "css": "text/css; charset=utf-8",
    "js": "text/javascript; charset=utf-8", "mjs": "text/javascript; charset=utf-8", "json": "application/json",
    "svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif",
    "webp": "image/webp", "avif": "image/avif", "ico": "image/x-icon", "bmp": "image/bmp",
    "woff": "font/woff", "woff2": "font/woff2", "ttf": "font/ttf", "otf": "font/otf",
    "mp3": "audio/mpeg", "wav": "audio/wav", "ogg": "audio/ogg", "mp4": "video/mp4", "webm": "video/webm",
    "wasm": "application/wasm", "txt": "text/plain; charset=utf-8", "md": "text/plain; charset=utf-8",
    "xml": "application/xml", "csv": "text/plain; charset=utf-8", "pdf": "application/pdf",
}


def _risposta_anteprima(contenuto: bytes, tipo: str, stato: int = 200) -> Response:
    # Isolata: «sandbox» senza allow-same-origin = la pagina non e' di Jack, non vede i suoi cookie
    # e non puo' usarne l'accesso, anche se aperta da sola in una scheda.
    return Response(contenuto, status_code=stato, media_type=tipo, headers={
        "Content-Security-Policy": "sandbox allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads",
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
        # La pagina isolata ha un'origine «null»: senza questo i suoi moduli JS e fetch('dati.json') non partono.
        "Access-Control-Allow-Origin": "*",
    })


# --- App online (app/pubblicate.py): l'app che Jack ha scritto, aperta da chiunque abbia il link ---
_CORNICE_APP = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{titolo}</title><link rel="icon" href="/static/icona.svg">
<style>html,body{{margin:0;height:100%;background:#fff}}body{{display:flex;flex-direction:column;font:13px system-ui,-apple-system,sans-serif}}
.barra{{flex:none;display:flex;align-items:center;gap:10px;padding:6px 12px;border-bottom:1px solid #e6e6e6;color:#555;background:#fafafa}}
.barra b{{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#222;font-weight:600}}
.barra a{{color:#555;text-decoration:none;white-space:nowrap}}.barra a:hover{{color:#111}}
iframe{{flex:1;width:100%;border:0}}@media (prefers-color-scheme:dark){{.barra{{background:#1c1c1c;border-color:#333;color:#aaa}}.barra b{{color:#eee}}.barra a{{color:#aaa}}}}</style></head>
<body><div class="barra"><b>{titolo}</b><a href="/" target="_blank" rel="noopener" title="Pagina creata da un utente con Jack: non inserire qui le tue password">Fatta con Jack ↗</a></div>
<iframe src="/app/{app_id}/pagina" title="{titolo}" sandbox="allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads" allow="fullscreen"></iframe></body></html>"""


@app.get("/app/{app_id}")
async def app_pubblicata(app_id: str):
    from . import pubblicate
    trovata = await asyncio.to_thread(pubblicate.leggi, app_id)
    if not trovata:
        return HTMLResponse("<p style='font:15px system-ui;color:#888;padding:24px'>Questa app non è più online.</p>", status_code=404)
    titolo = html.escape(trovata[0])
    return HTMLResponse(_CORNICE_APP.format(titolo=titolo, app_id=html.escape(app_id)), headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; frame-src 'self'; frame-ancestors 'none'",
        "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})


@app.get("/app/{app_id}/pagina")
async def app_pubblicata_pagina(app_id: str):
    from . import pubblicate
    trovata = await asyncio.to_thread(pubblicate.leggi, app_id)
    if not trovata:
        return _risposta_anteprima(b"", "text/plain", 404)
    risposta = _risposta_anteprima(trovata[1], "text/html; charset=utf-8")
    risposta.headers["X-Robots-Tag"] = "noindex"
    return risposta


@app.get("/api/app-pubblicate")
async def api_app_pubblicate(request: Request):
    from . import pubblicate
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"app": await asyncio.to_thread(pubblicate.elenca, user)}


@app.delete("/api/app-pubblicate/{app_id}")
async def api_app_pubblicate_ritira(request: Request, app_id: str):
    from . import pubblicate
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not await asyncio.to_thread(pubblicate.ritira, user, app_id):
        return JSONResponse({"error": "App non trovata."}, status_code=404)
    return {"ok": True}


@app.get("/code/anteprima/{gettone}/")
@app.get("/code/anteprima/{gettone}/{percorso:path}")
async def code_anteprima_file(gettone: str, percorso: str = ""):
    trovato = collegamento_pc.leggi_anteprima(gettone)
    if not trovato:
        return _risposta_anteprima("<p style='font:15px system-ui;color:#888;padding:24px'>Anteprima scaduta: riaprila da Jack Code.</p>".encode(), "text/html; charset=utf-8", 403)
    user, pid = trovato
    luogo = collegamento_pc.luogo(user, pid)
    if not luogo or not piani.ammette(user, "jack_code"):
        return _risposta_anteprima(b"", "text/plain", 404)
    esito = await collegamento_pc.chiedi(user, luogo["pc"], "grezzo", {"cartella": luogo["cartella"], "percorso": percorso}, attesa=40)
    if not esito.get("ok"):
        messaggio = html.escape(str(esito.get("errore") or "File non trovato."))
        return _risposta_anteprima(f"<p style='font:15px system-ui;color:#888;padding:24px'>{messaggio}</p>".encode(), "text/html; charset=utf-8", 404)
    nome = str(esito.get("percorso") or percorso)
    estensione = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    return _risposta_anteprima(base64.b64decode(esito.get("b64") or ""), _TIPI_WEB.get(estensione, "application/octet-stream"))


@app.post("/api/code/modifiche")
async def api_code_modifiche(request: Request):
    """I file che Jack ha cambiato in questa sessione (azione "modifiche", "differenze" o "riporta")."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    trovato = _luogo_di(user, body)
    if isinstance(trovato, JSONResponse):
        return trovato
    _, luogo = trovato
    azione = str(body.get("azione") or "modifiche")
    if azione not in ("modifiche", "differenze", "riporta"):
        return JSONResponse({"error": "Azione non valida."}, status_code=400)
    try:
        da = max(0.0, float(body.get("da") or 0))
    except (TypeError, ValueError):
        da = 0.0
    esito = await collegamento_pc.chiedi(user, luogo["pc"], azione, {"cartella": luogo["cartella"], "da": da,
                                                                     "percorso": str(body.get("percorso") or "")}, attesa=40)
    if not esito.get("ok"):
        return JSONResponse({"error": esito.get("errore") or "Il PC non risponde."}, status_code=400)
    return esito


@app.post("/api/code/consenso")
async def api_code_consenso(request: Request):
    """Risposta al «Posso eseguire questo comando?» mostrato in chat."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    ok = collegamento_pc.rispondi_consenso(user, str(body.get("id") or ""), str(body.get("scelta") or "no"))
    return {"ok": ok}


@app.post("/api/code/online")
async def api_code_online(request: Request):
    """App di Jack sul PC: collega questo computer a Jack online col codice copiato da li'."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    if not collegamento_pc.locale():
        return JSONResponse({"error": "Si fa dall'app di Jack sul computer."}, status_code=400)
    body = await _corpo_json(request)
    codice = "".join(str(body.get("codice") or "").split())
    if not re.fullmatch(r"jackpc\.[A-Za-z0-9_-]+\.[0-9a-f]{64}", codice):
        return JSONResponse({"error": "Codice non valido: copialo di nuovo da Jack online, in Jack Code."}, status_code=400)
    server = str(body.get("server") or JACK_ONLINE).rstrip("/")
    if not server.startswith("https://"):
        return JSONResponse({"error": "Indirizzo di Jack online non valido."}, status_code=400)
    agente_pc.segna_rifiuto(False)
    agente_pc.metti_pausa(False)
    agente_pc.salva_config(server, codice)
    _avvia_online(server, codice)
    await _aspetta_online()
    return _stato_online()


@app.post("/api/code/online/auto")
async def api_code_online_auto(request: Request):
    """App di Jack sul PC: collega questo computer all'account aperto, senza codici da copiare (il
    database e' lo stesso di Jack online). La prima volta (o se cambia account) non lo fa di nascosto:
    risponde «proposta» e la pagina chiede «Avviare la connessione?»; col si' arriva {"manuale": true}.
    Dopo «Scollega per sempre» non lo propone piu': serve il pulsante «Collega»."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    if not collegamento_pc.locale():
        return JSONResponse({"error": "Si fa dall'app di Jack sul computer."}, status_code=400)
    body = await _corpo_json(request)
    manuale = bool(body.get("manuale"))
    stato = _stato_online() or {}
    if stato.get("rifiutato") and not manuale:
        return stato
    cfg = agente_pc.leggi_config()
    if cfg and stato.get("utente") == user and not manuale:
        _avvia_online(cfg["server"], cfg["codice"])  # gia' collegato: si assicura che sia acceso
        return stato
    if not manuale:
        return {**stato, "proposta": storage.is_persistente()}  # senza il database in comune non serve chiedere
    await collegamento_pc.riammetti(user, collegamento_pc.questo_id())
    try:
        codice = collegamento_pc.nuova_chiave(user)
    except collegamento_pc.ErroreCollegamento as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    agente_pc.segna_rifiuto(False)
    agente_pc.metti_pausa(False)
    agente_pc.salva_config(JACK_ONLINE, codice)
    _avvia_online(JACK_ONLINE, codice)
    await _aspetta_online(25)
    return _stato_online()


@app.delete("/api/code/online")
async def api_code_online_scollega(request: Request):
    user, errore = _utente_code(request)
    if errore:
        return errore
    if not collegamento_pc.locale():
        return JSONResponse({"error": "Si fa dall'app di Jack sul computer."}, status_code=400)
    _ferma_online()
    agente_pc.metti_pausa(False, da_dire=False)
    agente_pc.segna_rifiuto(True)  # scollegato per sempre: non si ricollega da solo
    mio = collegamento_pc.questo_id()
    if mio:  # sparisce anche dall'elenco sugli altri dispositivi
        await asyncio.to_thread(preferenze.aggiorna_interni, user, lambda d: (d.get("_pc_code") or {}).pop(mio, None))
    return _stato_online()


# --- Jack Code: lo schermo di un PC dal telefono (come AnyDesk) e l'editor ------------------

def _pc_dell_utente(user: str, pc: str) -> bool:
    return collegamento_pc.e_questo(pc) or any(x["id"] == pc for x in collegamento_pc.elenco(user))


def _esito_pc(esito: dict, vecchio: str = "") -> dict | JSONResponse:
    if esito.get("ok"):
        return esito
    errore = str(esito.get("errore") or "Non riuscito.")
    if "sconosciut" in errore.lower() and vecchio:
        errore = vecchio
    return JSONResponse({"error": errore, "fermato": bool(esito.get("fermato"))}, status_code=409 if esito.get("fermato") else 400)


_VECCHIO = "Jack su quel PC e' una versione vecchia: riaprilo (o riscarica Jack per Windows) per usare questa funzione."


@app.post("/api/code/schermo")
async def api_code_schermo(request: Request):
    """Un fotogramma dello schermo di un PC collegato (vuoto se non e' cambiato dal precedente)."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc = str(body.get("pc") or "")
    if not _pc_dell_utente(user, pc):
        return JSONResponse({"error": "Computer non trovato."}, status_code=404)
    esito = await collegamento_pc.chiedi(user, pc, "schermo_diretta", {
        "h": str(body.get("h") or "")[:40], "largo": int(body.get("largo") or 1100), "qualita": int(body.get("qualita") or 55),
    }, attesa=20)
    return _esito_pc(esito, _VECCHIO)


# Niente mouse e tastiera del PC da qui: lo schermo dal telefono o da un altro computer e' solo da guardare
# (li usa Jack, con i permessi della modalita' scelta). L'indirizzo che li muoveva non lo usava nessuna pagina.


@app.post("/api/code/editor")
async def api_code_editor(request: Request):
    """L'editor di Jack Code (al computer): cartelle, file, salvare e avviare, nella cartella della sessione."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    trovato = _luogo_di(user, body)
    if isinstance(trovato, JSONResponse):
        return trovato
    _, luogo = trovato
    azione = str(body.get("azione") or "")
    percorso = str(body.get("percorso") or "")
    base = {"cartella": luogo["cartella"]}
    if azione == "voci":
        a = {**base, "percorso": percorso}
    elif azione == "apri":
        azione, a = "grezzo", {**base, "percorso": percorso}
    elif azione == "salva":
        contenuto = str(body.get("contenuto") or "")
        if len(contenuto) > 2_000_000:
            return JSONResponse({"error": "File troppo grande da salvare da qui."}, status_code=400)
        azione, a = "scrivi", {**base, "percorso": percorso, "contenuto": contenuto}
    elif azione in ("comando", "avvia"):
        comando = str(body.get("comando") or "").strip()
        if not comando:
            return JSONResponse({"error": "Comando vuoto."}, status_code=400)
        a = {**base, "comando": comando[:2000], "secondi": max(5, min(int(body.get("secondi") or 60), 120))}
    else:
        return JSONResponse({"error": "Azione non valida."}, status_code=400)
    esito = await collegamento_pc.chiedi(user, luogo["pc"], azione, a, attesa=140)
    return _esito_pc(esito, _VECCHIO)


@app.websocket("/ws/pc")
async def ws_pc(ws: WebSocket):
    """Il filo con un PC: il primo messaggio porta il codice, poi arrivano gli esiti."""
    await ws.accept()
    agente = None
    try:
        ciao = json.loads(await asyncio.wait_for(ws.receive_text(), 30))
        utente = collegamento_pc.utente_da_codice(str(ciao.get("codice") or ""))
        pc_id = str(ciao.get("pc_id") or "")
        if not utente:
            await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": "Codice di collegamento non piu' "
                                           "valido: collega di nuovo il PC da Jack Code."}))
            return
        if not piani.ammette(utente, "jack_code"):
            await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": piani.messaggio_blocco("jack_code")}))
            return
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,64}", pc_id):
            await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": "PC non riconosciuto."}))
            return
        sistema = str(ciao.get("sistema") or "")[:60]
        pausa = ciao.get("pausa") if isinstance(ciao.get("pausa"), bool) else None
        voce = await asyncio.to_thread(collegamento_pc.accogli, utente, pc_id, sistema, pausa)
        await ws.send_text(json.dumps({"ok": True, "nome": voce["nome"], "pausa": voce["pausa"]}))
        if voce["tolto"]:  # scollegato per sempre mentre era spento
            await ws.send_text(json.dumps({"tipo": "scollega"}))
            return
        agente = collegamento_pc.registra(utente, pc_id, voce["nome"], sistema, ws, str(ciao.get("host") or "")[:60],
                                          voce["pausa"])
        while True:
            try:
                dati = json.loads(await ws.receive_text())
            except ValueError:
                continue
            if not isinstance(dati, dict):
                continue
            if dati.get("tipo") == "esito":
                collegamento_pc.ricevuto(agente, dati)
            elif dati.get("tipo") == "pausa":  # dal menu vicino all'orologio o dall'app sul PC
                with contextlib.suppress(collegamento_pc.ErroreCollegamento):
                    await collegamento_pc.metti_pausa(utente, pc_id, dati.get("valore") is True, dal_pc=True)
            elif dati.get("tipo") == "dimentica":
                await collegamento_pc.dimentica(utente, pc_id)
                return
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError, RuntimeError):
        pass
    finally:
        if agente:
            collegamento_pc.togli(agente)
        with contextlib.suppress(Exception):
            await ws.close()


# --- Jack Code: file dei progetti di codice ----------------------------------------
# Tutto gira nel browser di chi usa Jack Code: il server tiene solo i file (testo).


def _progetto_codice(request: Request, pid: str) -> tuple[str | None, JSONResponse | None]:
    user = _require_user(request)
    if not user:
        return None, JSONResponse({"error": "non autenticato"}, status_code=401)
    if not piani.ammette(user, "jack_code"):
        return None, JSONResponse({"error": piani.messaggio_blocco("jack_code"), "piano_richiesto": "plus"},
                                  status_code=402)
    p = storage.ottieni_progetto(user, pid)
    if not p or not _e_codice(user, p):
        return None, JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return None, JSONResponse(_ERRORE_PIN, status_code=423)
    return user, None


def _errore_codice(exc: Exception) -> JSONResponse:
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.get("/api/codice/{pid}/file")
def api_codice_elenco(request: Request, pid: str, percorso: str = ""):
    """Senza percorso: l'elenco dei file. Con percorso: il contenuto di quel file."""
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    try:
        if percorso:
            return {"percorso": codice.normalizza(percorso), "contenuto": codice.leggi(user, pid, percorso)}
        return {"file": codice.elenca(user, pid)}
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@app.get("/api/codice/{pid}/tutti")
def api_codice_tutti(request: Request, pid: str):
    """Tutti i file con il contenuto: servono all'anteprima, che li unisce nel browser."""
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    try:
        return {"file": codice.tutti(user, pid)}
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@app.put("/api/codice/{pid}/file")
async def api_codice_scrivi(request: Request, pid: str):
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    body = await _corpo_json(request)
    try:
        if body.get("rinomina_da"):
            nuovo = await run_in_threadpool(codice.rinomina, user, pid, str(body["rinomina_da"]), str(body.get("percorso") or ""))
            return {"percorso": nuovo}
        esito = await run_in_threadpool(codice.scrivi, user, pid, str(body.get("percorso") or ""), body.get("contenuto", ""))
        return esito
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@app.delete("/api/codice/{pid}/file")
def api_codice_elimina(request: Request, pid: str, percorso: str = ""):
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    try:
        codice.elimina(user, pid, percorso)
        return {"ok": True}
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@app.get("/api/codice/{pid}/zip")
def api_codice_zip(request: Request, pid: str):
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    p = storage.ottieni_progetto(user, pid) or {}
    nome = re.sub(r"[^A-Za-z0-9_-]+", "-", p.get("name") or "progetto").strip("-") or "progetto"
    try:
        dati = codice.zip_progetto(user, pid)
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)
    return Response(dati, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{nome}.zip"'})


# --- PIN ----------------------------------------------------------------------

_TENTATIVI_PIN: dict[str, tuple[int, float]] = {}  # utente -> (errori, bloccato fino a)
_MAX_TENTATIVI_PIN = 5
_PAUSA_PIN_SECONDI = 300


def _pin_in_pausa(user: str) -> int:
    """Secondi che mancano prima di poter riprovare il PIN (0 = si può provare)."""
    errori, fino = _TENTATIVI_PIN.get(user, (0, 0.0))
    return max(0, int(fino - time.time())) if errori >= _MAX_TENTATIVI_PIN else 0


def _pin_errato(user: str) -> None:
    errori, fino = _TENTATIVI_PIN.get(user, (0, 0.0))
    if errori >= _MAX_TENTATIVI_PIN and fino <= time.time():
        errori = 0
    errori += 1
    _TENTATIVI_PIN[user] = (errori, time.time() + _PAUSA_PIN_SECONDI if errori >= _MAX_TENTATIVI_PIN else 0.0)


def _pin_valido(pin: str) -> bool:
    return pin.isdigit() and 4 <= len(pin) <= 8


@app.post("/api/pin/imposta")
async def api_pin_imposta(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuovo = str(body.get("pin") or "")
    if not _pin_valido(nuovo):
        return JSONResponse({"error": "Il PIN deve essere di 4-8 cifre."}, status_code=400)
    if users.ha_pin(user):
        attesa = _pin_in_pausa(user)
        if attesa:
            return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
        if not await run_in_threadpool(users.verifica_pin, user, str(body.get("attuale") or "")):
            _pin_errato(user)
            return JSONResponse({"error": "PIN attuale errato."}, status_code=401)
        _TENTATIVI_PIN.pop(user, None)
    await run_in_threadpool(users.imposta_pin, user, nuovo)
    risposta = JSONResponse({"ok": True})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@app.post("/api/pin/dimenticato")
async def api_pin_dimenticato(request: Request):
    """PIN dimenticato: se ne sceglie uno nuovo con la password dell'account e il codice mandato all'email."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuovo = str(body.get("pin") or "")
    if not _pin_valido(nuovo):
        return JSONResponse({"error": "Il PIN deve essere di 4-8 cifre."}, status_code=400)
    if not users.ha_pin(user):
        return JSONResponse({"error": "Non hai ancora un PIN: lo imposti in Privacy e sicurezza."}, status_code=400)
    profilo = await run_in_threadpool(users.ottieni_utente, user) or {}
    if not users.ha_password(profilo) and not conferme.serve(user):
        return JSONResponse({"error": "Per scegliere un PIN nuovo serve una password o un'email confermata: crea prima una password in Account."},
                            status_code=400)
    errore = _controlla_password(user, body.get("password") or "")
    if errore:
        return errore
    errore = await _codice_email(user, "pin", body.get("codice"))
    if errore:
        return errore
    await run_in_threadpool(users.imposta_pin, user, nuovo)
    _TENTATIVI_PIN.pop(user, None)
    risposta = JSONResponse({"ok": True})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@app.post("/api/pin/sblocca")
async def api_pin_sblocca(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not users.ha_pin(user):
        return JSONResponse({"error": "Nessun PIN impostato."}, status_code=400)
    attesa = _pin_in_pausa(user)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    body = await _corpo_json(request)
    # bcrypt è lento apposta: in un thread a parte, così il server non si blocca intanto.
    if not await run_in_threadpool(users.verifica_pin, user, str(body.get("pin") or "")):
        _pin_errato(user)
        return JSONResponse({"error": "PIN errato."}, status_code=401)
    _TENTATIVI_PIN.pop(user, None)
    # L'elenco sbloccato viaggia già nella risposta: il telefono non deve fare un altro giro.
    risposta = JSONResponse({"ok": True, "elenco": await run_in_threadpool(_elenco_chat, user, True)})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@app.post("/api/pin/blocca")
def api_pin_blocca(request: Request):
    """Richiude subito tutto ciò che è protetto (senza aspettare la scadenza)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    risposta = JSONResponse({"ok": True})
    risposta.delete_cookie(auth.PIN_COOKIE)
    return risposta


async def _genera_e_salva_titolo(conv_id: str, history_per_titolo: list[dict]) -> str:
    titolo = await ai_router.genera_titolo(history_per_titolo)
    storage.aggiorna_titolo_automatico(conv_id, titolo)
    return titolo


class _FileLetto:
    """Copia in memoria di un allegato (la risposta in streaming vive piu' della richiesta)."""

    def __init__(self, nome: str, tipo: str, dati: bytes):
        self.filename, self.content_type, self._dati = nome, tipo, dati

    async def read(self) -> bytes:
        return self._dati


def _riferimenti_allegati(testo: str) -> list[dict]:
    """Il campo «allegati» di /api/chat: [{url: /media/…, nome}] (al massimo 50)."""
    try:
        elenco = json.loads(testo) if testo else []
    except ValueError:
        return []
    if not isinstance(elenco, list):
        return []
    return [{"url": str(a.get("url") or ""), "nome": str(a.get("nome") or "file")[:200]}
            for a in elenco[:50] if isinstance(a, dict) and a.get("url")]


def _sse(tipo: str, dato) -> bytes:
    return f"data: {json.dumps({'t': tipo, 'd': dato}, ensure_ascii=False)}\n\n".encode("utf-8")


@app.post("/api/chat")
async def api_chat(
    request: Request,
    background_tasks: BackgroundTasks,
    conversation_id: str = Form(""),
    message: str = Form(""),
    project_id: str = Form(""),
    tronca_da: str = Form(""),
    tronca_testo: str = Form(""),
    id_invio: str = Form(""),
    stream: str = Form(""),
    vocale: str = Form(""),
    app_code: str = Form("", alias="app"),
    dispositivo: str = Form(""),
    modo: str = Form(""),
    allegati_caricati: str = Form("", alias="allegati"),
    file: list[UploadFile] | None = File(None),
):
    # Accetta uno o piu' allegati nello stesso campo "file": puo' essere sia una lista (piu'
    # file nella stessa richiesta, nuovo frontend multi-chip) sia un singolo UploadFile
    # (vecchi client / ripristino conversazione / test con un file solo).
    files: list[UploadFile] = []
    if file is not None:
        files = file if isinstance(file, list) else [file]
    riferimenti = _riferimenti_allegati(allegati_caricati)
    if not stream:
        return await _chat_core(request, background_tasks, conversation_id, message, project_id, tronca_da, files,
                                {"vocale": bool(vocale), "guida": vocale == "guida", "tronca_testo": tronca_testo, "app": app_code,
                                 "telefono": dispositivo == "telefono", "modo": modo, "allegati": riferimenti})

    # Risposta in streaming (SSE): testo a pezzi, stato degli strumenti, poi l'esito finale
    # identico a quello della modalita' normale. Se la connessione cade (app chiusa, telefono in
    # tasca) il lavoro va avanti e la risposta si salva; lo ferma solo il pulsante Stop.
    files = [_FileLetto(f.filename or "", f.content_type or "", await f.read()) for f in files]
    coda: asyncio.Queue = asyncio.Queue()
    ctx: dict = {"parziale": [], "vocale": bool(vocale), "guida": vocale == "guida", "tronca_testo": tronca_testo, "app": app_code,
                 "telefono": dispositivo == "telefono", "modo": modo, "allegati": riferimenti}
    utente = _require_user(request)
    bt = BackgroundTasks()

    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "testo":
            ctx["parziale"].append(dato)
        elif tipo == "reset":
            ctx["parziale"].clear()
        coda.put_nowait((tipo, dato))

    async def lavoro():
        ai_router._EVENTI.set(evento)
        try:
            esito = await _chat_core(request, bt, conversation_id, message, project_id, tronca_da, files, ctx)
            if isinstance(esito, JSONResponse):
                coda.put_nowait(("fine", {"status": esito.status_code, "corpo": json.loads(esito.body)}))
            else:
                coda.put_nowait(("fine", {"status": 200, "corpo": esito}))
                if ctx.get("chiusa") and utente:  # ha chiuso l'app mentre scrivevo: lo avviso
                    with contextlib.suppress(Exception):
                        # Senza il testo: la chat puo' essere bloccata col PIN.
                        await asyncio.to_thread(push.manda, utente, "Jack", "La risposta è pronta.", "/chat")
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            print(f"[chat] risposta fallita: {exc!r}", file=sys.stderr)  # il dettaglio nel registro, non all'utente
            corpo = {"error": "Qualcosa non ha funzionato da parte nostra: riprova tra poco."}
            if ctx.get("utente_salvato") and not ctx.get("salvato"):
                with contextlib.suppress(Exception):
                    storage.salva_messaggio(ctx["conv_id"], "assistant", "_Non sono riuscito a rispondere: riprova._")
                    corpo.update(salvato=True, conversation_id=ctx["conv_id"])
            coda.put_nowait(("fine", {"status": 500, "corpo": corpo}))
        await bt()  # qui e non nella connessione: vale anche se l'app e' gia' chiusa

    async def generatore():
        task = asyncio.create_task(lavoro())
        _LAVORI_IN_CORSO.add(task)
        task.add_done_callback(_LAVORI_IN_CORSO.discard)
        if id_invio and utente:
            _INVII[id_invio] = (utente, task, ctx)
            task.add_done_callback(lambda _: _INVII.pop(id_invio, None))
        consegnata = False
        try:
            while True:
                try:
                    tipo, dato = await asyncio.wait_for(coda.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield b": ping\n\n"
                    continue
                yield _sse(tipo, dato)
                if tipo == "fine":
                    consegnata = True
                    return
        finally:
            if not consegnata:
                ctx["chiusa"] = True

    return StreamingResponse(
        generatore(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


_INVII: dict[str, tuple] = {}  # id_invio -> (utente, lavoro, contesto): serve al pulsante Stop


@app.post("/api/chat/ferma")
async def api_chat_ferma(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    for chiave, (utente, task, ctx) in list(_INVII.items()):
        mio = chiave == body.get("id") or (body.get("conv_id") and ctx.get("conv_id") == body.get("conv_id"))
        if utente == user and mio and not task.done() and not ctx.get("salvato"):
            task.cancel()
            _salva_interrotta(ctx)
    # Se stava usando lo schermo di un PC, sul PC la cornice dice «Fermato» e Jack non tocca piu' niente.
    asyncio.create_task(ai_router.fine_schermo(user, fermato=True))
    return {"ok": True}


@app.get("/api/chat/in-corso")
def api_chat_in_corso(request: Request, conv: str = ""):
    """L'app riaperta chiede se Jack sta ancora rispondendo in questa chat."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    in_corso = conv in _IN_CORSO.get(user, {})
    if in_corso and _bloccata_e_chiusa(request, user, conv):  # col PIN chiuso non si legge la domanda
        return {"in_corso": True, "testo": ""}
    return {"in_corso": in_corso, "testo": _TESTI_IN_CORSO.get((user, conv), "") if in_corso else ""}


def _posizione_da_riscrivere(tutti: list[dict], indice: int, testo: str) -> int | None:
    """Il messaggio da modificare o rimandare. Se lo schermo del telefono e il server non
    combaciano (un invio fallito) si cerca per testo; se non c'e', e' un messaggio nuovo."""
    def e_lui(i: int) -> bool:
        return 0 <= i < len(tutti) and tutti[i]["role"] == "user" and (not testo or tutti[i]["content"].strip().endswith(testo))

    if e_lui(indice):
        return indice
    if testo:
        for i in range(len(tutti) - 1, -1, -1):
            if e_lui(i):
                return i
    return None


def _salva_interrotta(ctx: dict) -> None:
    """L'utente ha premuto Stop: conserva il suo messaggio e la parte di risposta gia' scritta."""
    if not ctx.get("conv_id") or ctx.get("salvato"):
        return
    testo = "".join(ctx.get("parziale", [])).strip()
    if not testo:
        return
    try:
        if ctx.get("trunc") is not None:
            storage.tronca_messaggi(ctx["conv_id"], ctx["trunc"])
        if not ctx.get("utente_salvato"):
            storage.salva_messaggio(ctx["conv_id"], "user", ctx["testo_utente"])
        storage.salva_messaggio(ctx["conv_id"], "assistant", testo + "\n\n_(risposta interrotta)_")
    except Exception:  # noqa: BLE001
        pass


async def _chat_core(request, background_tasks, conversation_id, message, project_id, tronca_da, files, ctx):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)

    profilo = users.ottieni_utente(user)
    if not profilo or users.e_bloccato(profilo):
        return JSONResponse({"error": "Il tuo account è sospeso."}, status_code=403)

    message = message.strip()
    riferimenti = ctx.get("allegati") or []
    if not message and not files and not riferimenti:
        return JSONResponse({"error": "messaggio vuoto"}, status_code=400)
    # Da Jack Code un messaggio senza sessione non deve mai diventare una chat normale.
    if ctx.get("app") == "code" and not conversation_id and not project_id:
        return JSONResponse({"error": "Scegli dove lavorare (PC e cartella) e riscrivi: la sessione non era aperta."},
                            status_code=409)

    if conversation_id:
        if not storage.ottieni_conversazione(user, conversation_id):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        if _bloccata_e_chiusa(request, user, conversation_id):
            return JSONResponse(_ERRORE_PIN, status_code=423)
        conv_id = conversation_id
    else:
        if project_id:
            p = storage.ottieni_progetto(user, project_id)
            if not p:
                return JSONResponse({"error": "progetto non trovato"}, status_code=404)
            if p.get("locked") and not auth.pin_sbloccato(request, user):
                return JSONResponse(_ERRORE_PIN, status_code=423)
        conv_id = storage.crea_conversazione(user, project_id or None)["id"]

    # Istruzioni del progetto a cui appartiene la chat (se ce ne sono)
    istruzioni_progetto = ""
    progetto_codice = ""
    luogo_pc = None
    conv_dati = storage.ottieni_conversazione(user, conv_id) or {}
    if conv_dati.get("project_id"):
        pr = storage.ottieni_progetto(user, conv_dati["project_id"])
        istruzioni_progetto = (pr or {}).get("instructions", "") or ""
        # Jack Code: gli strumenti sui file solo nei progetti di codice e solo dal piano Plus in su.
        # Una sessione su un PC (luogo: PC e cartella) lavora sui file di quel computer.
        if pr and piani.ammette(user, "jack_code"):
            luogo = collegamento_pc.luogo(user, pr["id"])
            if luogo:
                progetto_codice = pr["id"]
                luogo_pc = {**luogo, "pc_nome": collegamento_pc.nome_di(user, luogo["pc"]),
                            "telefono": bool(ctx.get("telefono"))}
            elif _e_codice(user, pr):
                progetto_codice = pr["id"]

    # Modifica di un messaggio / rigenerazione: "tronca_da" è la posizione del messaggio
    # dell'utente da sostituire. Quel messaggio e tutto ciò che lo segue verranno
    # eliminati, ma solo dopo che la nuova risposta è arrivata (se l'AI fallisce,
    # la conversazione resta com'era).
    indice_troncamento: int | None = None
    # Tutta la chat, dal primo messaggio: nelle chat lunghe i messaggi vecchi diventano un riassunto
    # (riassunto_chat.py) e Jack rilegge per intero solo quelli recenti.
    tutti = await asyncio.to_thread(storage.messaggi_per_ai, conv_id)
    if tronca_da.strip():
        try:
            indice_troncamento = int(tronca_da)
        except ValueError:
            return JSONResponse({"error": "posizione del messaggio non valida"}, status_code=400)
        indice_troncamento = _posizione_da_riscrivere(tutti, indice_troncamento, str(ctx.get("tronca_testo") or "").strip())
        tutti = tutti[:indice_troncamento]
    history, riassunto_lungo, riassunto_breve = riassunto_chat.prepara(tutti)
    e_primo_messaggio = len(tutti) == 0 and not indice_troncamento

    # Allegati: controlli del piano, salvataggio e lettura (documenti, audio e video anche lunghi).
    try:
        letti = await allegati.leggi(user, files, riferimenti, lambda testo: ai_router._evento("stato", testo), message or "")
    except allegati.ErroreAllegati as exc:
        if not conversation_id and not tutti:  # chat appena nata per questo messaggio: non resta vuota
            with contextlib.suppress(Exception):
                await asyncio.to_thread(storage.elimina_conversazione, user, conv_id)
        return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=exc.stato)
    foto = letti.foto
    video_frames = letti.video_frames
    video_transcript = None
    pezzi_testo_allegati = letti.pezzi
    note_allegato = letti.marcatori

    immagini_ai = await asyncio.to_thread(immagini.fogli, foto)
    image_data_urls = [attachments.image_to_data_url(d, t) for d, t in immagini_ai]
    if len(immagini_ai) < len(foto):
        pezzi_testo_allegati.append(
            f"(Le foto allegate sono {len(foto)}: le vedi unite in {len(immagini_ai)} fogli, ognuna col suo numero in alto a sinistra.)"
        )

    testo_per_ai = message
    if ctx.get("guida"):  # modalita' guida: davanti alla domanda (a voce le istruzioni lunghe si tagliano)
        testo_per_ai = "(Sto guidando: rispondimi in una o due frasi, senza farmi guardare lo schermo.) " + message
    if pezzi_testo_allegati:
        testo_per_ai = (message + "\n\n" + "\n\n".join(pezzi_testo_allegati)).strip()
    nota_allegato = (" ".join(note_allegato) + " ") if note_allegato else ""
    image_data_url = image_data_urls if len(image_data_urls) > 1 else (image_data_urls[0] if image_data_urls else None)
    messaggio_utente_salvato = f"{nota_allegato}{message}".strip() or nota_allegato.strip()
    tipo_crediti = "code" if (progetto_codice or luogo_pc) else "chat"
    crediti.TIPO.set(tipo_crediti)  # per dire, in Impostazioni › Piano, cosa consuma di piu'
    try:
        dopo = await asyncio.to_thread(crediti.prenota_messaggio, user, tipo_crediti)  # 1 credito; finiti: si dice quando tornano
    except crediti.Esauriti as exc:
        # Ricarica automatica accesa: si comprano adesso i crediti extra e si riprova, una volta sola.
        ricaricato, motivo = await pagamenti.ricarica(user, bloccato=True)
        try:
            if not ricaricato:
                raise exc
            dopo = await asyncio.to_thread(crediti.prenota_messaggio, user, tipo_crediti)
        except crediti.Esauriti as finiti:
            return JSONResponse({"error": str(finiti) + motivo, "crediti_finiti": True}, status_code=429)
    if dopo.get("ricarica") or dopo.get("abbonamento"):
        background_tasks.add_task(pagamenti.dopo_il_messaggio, user, dopo)  # dopo la risposta: nessuno aspetta
    ctx.update(conv_id=conv_id, trunc=indice_troncamento, testo_utente=messaggio_utente_salvato)
    ai_router._evento("conv", conv_id)
    inizio = time.perf_counter()
    _IN_CORSO.setdefault(user, {})[conv_id] = time.time()
    _TESTI_IN_CORSO[(user, conv_id)] = messaggio_utente_salvato
    # Con degli allegati il messaggio si salva subito: se la risposta si pianta o il server si
    # riavvia, la chat non resta vuota (e quindi non viene scartata).
    gia_salvato = bool(note_allegato) and indice_troncamento is None
    if gia_salvato:
        storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
        ctx["utente_salvato"] = True
        _TESTI_IN_CORSO[(user, conv_id)] = ""  # e' gia' nella chat: non va ridisegnato
    try:
        esito = await ai_router.chat_completion(
            history,
            testo_per_ai,
            image_data_url=image_data_url,
            video_frames=video_frames,
            video_transcript=video_transcript,
            username=user,
            istruzioni_progetto=istruzioni_progetto,
            vocale=bool(ctx.get("vocale")),
            conv_id_corrente=conv_id,
            conv_protetta=storage.conversazione_bloccata(user, conv_id),
            progetto_codice=progetto_codice,
            luogo_pc=luogo_pc,
            modo_code=str(ctx.get("modo") or ""),
            riassunto_chat=riassunto_breve if ctx.get("vocale") else riassunto_lungo,
        )
    except ai_router.AIRouterError as exc:
        await asyncio.to_thread(crediti.restituisci_messaggio, user, tipo_crediti)  # nessuna risposta: il credito torna
        corpo_errore = {"error": str(exc), "conversation_id": conv_id}
        if indice_troncamento is None:
            # il messaggio resta nella chat (si puo' rimandare), non sparisce
            ctx["salvato"] = True
            if not gia_salvato:
                storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
            storage.salva_messaggio(conv_id, "assistant", f"_Non sono riuscito a rispondere: {exc}_")
            corpo_errore["salvato"] = True
        return JSONResponse(corpo_errore, status_code=502)
    finally:
        _IN_CORSO.get(user, {}).pop(conv_id, None)
        _TESTI_IN_CORSO.pop((user, conv_id), None)
    durata = time.perf_counter() - inizio

    ctx["salvato"] = True
    if indice_troncamento is not None:
        storage.tronca_messaggi(conv_id, indice_troncamento)
    if not gia_salvato:
        storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
    reply = esito["reply"]
    extra = {"passi": esito.get("passi", []), "fonti": esito.get("fonti", [])} if esito.get("passi") or esito.get("fonti") else None
    storage.salva_messaggio(conv_id, "assistant", reply, durata_secondi=durata, extra=extra)
    ai_router._EVENTI.set(None)  # da qui in poi (titolo, ecc.) niente streaming verso l'utente

    risposta = {"reply": reply, "conversation_id": conv_id}
    # Come Claude: «stai finendo i crediti», «a questo ritmo finiscono giovedi'», «la chat e' lunga». Una volta sola.
    try:
        # Tutta la chat, non solo quello che Jack rilegge: l'avviso dice che e' lunga e che Jack la riassume.
        caratteri_prima = sum(len(m["content"]) if isinstance(m.get("content"), str) else 500 for m in tutti)
        caratteri_dopo = caratteri_prima + len(messaggio_utente_salvato) + len(reply or "")
        avvisi = await asyncio.to_thread(crediti.avvisi, user, len(tutti), caratteri_prima, caratteri_dopo)
        if avvisi:
            risposta["avvisi"] = avvisi
    except Exception as exc:  # noqa: BLE001 - un avviso mancato non deve mai rovinare una risposta
        print(f"[crediti] avvisi non calcolati: {exc!r}", file=sys.stderr)

    titolo_aggiornato = None
    scambio = [{"role": "user", "content": messaggio_utente_salvato}, {"role": "assistant", "content": reply}]
    if riassunto_chat.serve([*tutti, *scambio]):  # chat diventata lunga: il riassunto si rifa' dopo, senza far aspettare
        background_tasks.add_task(riassunto_chat.programma, conv_id)
    if e_primo_messaggio:
        # Sul primo scambio generiamo il titolo subito, così appare immediatamente in barra laterale.
        # ...ma senza far aspettare: se il modello e' lento il titolo arriva dopo, e intanto puoi
        # gia' scrivere il messaggio successivo senza che finisca in coda.
        lavoro_titolo = asyncio.create_task(_genera_e_salva_titolo(conv_id, scambio))
        _LAVORI_IN_CORSO.add(lavoro_titolo)
        lavoro_titolo.add_done_callback(_LAVORI_IN_CORSO.discard)
        pronti, _ = await asyncio.wait({lavoro_titolo}, timeout=2.5)
        if pronti and not lavoro_titolo.exception():
            titolo_aggiornato = lavoro_titolo.result()
    else:
        # Sui messaggi successivi lo rigeneriamo in background (non deve rallentare la risposta);
        # aggiorna_titolo_automatico non lo cambia se il nuovo titolo non è diverso da quello attuale.
        background_tasks.add_task(_genera_e_salva_titolo, conv_id, history[-4:] + scambio)

    if titolo_aggiornato:
        risposta["title"] = titolo_aggiornato
    return risposta
