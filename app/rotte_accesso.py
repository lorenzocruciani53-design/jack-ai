"""Accesso: login, registrazione, conferma email, Google/Apple, password, due passaggi, pagine /chat e /code."""
from __future__ import annotations

import asyncio
import base64
import contextlib
import hashlib
import html
import re
import secrets
import threading
import time
from datetime import datetime, timezone
from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import accesso_esterno, alexa, auth, collegamento_pc, conferme, config, dispositivi, due_passaggi, email_sender, email_temporanee, inviti, piani, preferenze, team, tentativi, users
from .rotte_legale import VERSIONE_LEGALE
from .web_comune import STATIC, _corpo_json, _indirizzo_client, _pagina, _require_user, versiona_asset

router = APIRouter()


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
    "email-cambiata": "Nuova email confermata: accedi con quella.",
    "password-cambiata": "Password salvata: ora accedi.",
    "account-eliminato": "Account eliminato: i tuoi dati sono stati cancellati.",
}
_ATTESA_CODICE = "jack_attesa"  # cookie firmato: password (o Google/Apple) giusta, manca il codice
# impronta dell'indirizzo (mai l'indirizzo: web_comune.impronta_indirizzo) -> orari delle registrazioni dell'ultima ora
_REGISTRAZIONI = tentativi.Registro("registrazioni", tenuta=3600)
ISCRIZIONI_PER_RETE = 5  # in un'ora dalla stessa rete
INVITATI_PER_RETE = 40   # ...e oltre quelle, chi e' stato invitato in un Team (vedi _invitato_in_un_team)
_ULTIMO_INVIO: dict[str, float] = {}  # email -> ultimo link mandato (uno al minuto)
_MODI_ACCESSO = ("accedi", "registrati", "codice", "inviata", "confermare", "dimenticata", "nuova-password")


def _pagina_accesso(modo: str = "accedi", errore: str = "", email: str = "", codice: str = "",
                    ok: str = "", token: str = "", stato: int = 200) -> HTMLResponse:
    testo = (STATIC / "login.html").read_text(encoding="utf-8")
    # Prima si toglie quello che non serve, poi entra quello che ha scritto chi accede: cosi' queste ricerche leggono solo la
    # nostra pagina, mai un testo lungo quanto vuole lui.
    if not accesso_esterno.attivo("apple"):
        # Apple costa 99 euro l'anno (Apple Developer Program): il pulsante compare solo con le chiavi.
        testo = re.sub(r"\s*<!--APPLE-->.*?<!--/APPLE-->", "", testo, flags=re.S)
    if not accesso_esterno.attivo("google"):  # senza le chiavi di Google il pulsante portava a un errore
        testo = re.sub(r"\s*<!--GOOGLE-->.*?<!--/GOOGLE-->", "", testo, flags=re.S)
    if not accesso_esterno.attivo("google") and not accesso_esterno.attivo("apple"):
        testo = re.sub(r"\s*<!--ESTERNI-->.*?<!--/ESTERNI-->", "", testo, flags=re.S)
        testo = re.sub(r'\s*<div class="a-esterni" data-per="accedi registrati">\s*</div>', "", testo)
    if modo not in _MODI_ACCESSO:
        modo = "accedi"
    testo = testo.replace('data-modo="accedi"', f'data-modo="{modo}"', 1)
    # L'anteprima del link (WhatsApp, inviti degli amici) vuole l'indirizzo intero dell'immagine, come nel sito.
    testo = testo.replace("{{SITO}}", config.SITE_URL.rstrip("/"))
    testo = testo.replace("{{EMAIL}}", html.escape(email[:254], quote=True))
    testo = testo.replace("{{TOKEN}}", html.escape(token[:500], quote=True))
    if errore:
        testo = testo.replace("<!--AVVISO-->", f'<p class="a-avviso" role="alert">{html.escape(errore)}</p>')
    elif ok:
        testo = testo.replace("<!--AVVISO-->", f'<p class="a-avviso ok" role="status">{html.escape(ok)}</p>')
    if codice:
        testo = testo.replace("<!--CODICE-->", codice)
    return HTMLResponse(versiona_asset(testo), status_code=stato)  # lingua.js e gli stili sempre aggiornati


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


async def _manda_conferma(request: Request, username: str, email: str, cambio: bool = False) -> None:
    """Crea il link e lo manda. Solleva email_sender.EmailError se l'email non parte."""
    token = await asyncio.to_thread(users.nuova_conferma, username, email if cambio else None)
    link = f"{accesso_esterno.indirizzo_base(request)}/conferma/{token}"
    _ULTIMO_INVIO[email.lower()] = time.time()
    await email_sender.invia_email_conferma(email, link, cambio=cambio)


@router.get("/", response_class=HTMLResponse)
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


# Tentativi dalla stessa rete: uno alla volta. Il controllo della password gira in un thread (e' lento apposta e non
# deve fermare gli altri): senza fila, cento richieste mandate insieme passavano tutte il controllo «troppi tentativi?»
# prima che il primo errore venisse contato, e il limite di 5 non valeva piu'.
_IN_FILA: dict[str, list] = {}  # rete -> [serratura, quante richieste stanno provando o aspettano]
_MAX_IN_FILA = 30               # oltre, la stessa rete sta esagerando: si risponde subito «troppi tentativi»


def _fila_piena(rete: str) -> bool:
    voce = _IN_FILA.get(rete)
    return bool(voce) and voce[1] >= _MAX_IN_FILA


@contextlib.asynccontextmanager
async def _uno_alla_volta(rete: str):
    voce = _IN_FILA.get(rete)
    if voce is None:
        voce = _IN_FILA[rete] = [asyncio.Lock(), 0]
    voce[1] += 1
    try:
        async with voce[0]:
            yield
    finally:
        voce[1] -= 1
        if voce[1] <= 0 and _IN_FILA.get(rete) is voce:
            del _IN_FILA[rete]


@router.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...),
                       codice: str = Form("")):
    try:
        return await _login(request, username, password, codice)
    except Exception as exc:  # noqa: BLE001 - il database non risponde: una frase chiara, non la pagina bianca d'errore
        print(f"[accesso] login non riuscito per un errore del server: {exc!r}", flush=True)
        return _pagina_accesso("accedi", "Jack ha un problema momentaneo: riprova tra un minuto.", username.strip(), stato=503)


async def _login(request: Request, username: str, password: str, codice: str):
    # Le letture del database e il controllo della password (lento apposta) vanno in un thread: fatte qui dentro
    # fermavano per un attimo tutto Jack, comprese le risposte che stavano arrivando agli altri.
    ip = _indirizzo_client(request)
    scritto = username.strip()
    if _fila_piena(ip):
        return _pagina_accesso("accedi", "Troppi tentativi sbagliati: riprova tra un minuto.", scritto, stato=429)
    async with _uno_alla_volta(ip):
        attesa = auth.rete_bloccata(ip)  # rete gia' ferma: si risponde senza nemmeno cercare l'account
        if not attesa:
            username = await asyncio.to_thread(_nome_da_campo, scritto)
            attesa = auth.secondi_di_blocco(ip, username)
        if attesa:
            return _pagina_accesso("accedi", f"Troppi tentativi sbagliati: riprova {tra_quanto(attesa)}.",
                                   scritto, stato=429)
        try:
            await asyncio.to_thread(auth.verifica_login, username, password)
        except auth.LoginError as exc:
            auth.registra_fallimento(ip, username)
            messaggio = "Email o password sbagliate." if str(exc) == "Credenziali non valide." else str(exc)
            return _pagina_accesso("accedi", messaggio, scritto, stato=401)
        profilo = await asyncio.to_thread(users.ottieni_utente, username) or {}
        confermata = users.email_confermata(profilo)
        if confermata and not await asyncio.to_thread(due_passaggi.verifica, username, codice):
            if codice:
                auth.registra_fallimento(ip, username)
            messaggio = ("Codice sbagliato o già usato: aspetta quello nuovo." if codice
                         else "Serve anche il codice a sei cifre: riscrivi la password e aggiungi il codice.")
            campo = ('<label class="a-campo a-codice"><span>Codice a sei cifre</span><input type="text" name="codice" '
                     'placeholder="000000" inputmode="numeric" autocomplete="one-time-code" autofocus required /></label>')
            return _pagina_accesso("accedi", messaggio, scritto, codice=campo, stato=401)
        auth.azzera_fallimenti(ip, username)
    if not confermata:
        # Password giusta ma email mai confermata: niente accesso, solo il link (nuovo se serve).
        email = profilo.get("email") or ""
        if email and time.time() - _ULTIMO_INVIO.get(email.lower(), 0) > 60:
            with contextlib.suppress(email_sender.EmailError):
                await _manda_conferma(request, username, email)
        return _pagina_accesso("confermare", email=email, stato=403)
    _avvisa_accesso(request, username)
    return _entra(username)


def _avvisa_accesso(request: Request, username: str) -> None:
    """Email «Nuovo accesso» se entra da un tipo di dispositivo mai visto (in sottofondo: l'accesso non aspetta)."""
    email_sender.in_sottofondo(conferme.accesso(username, request.headers.get("user-agent", ""),
                                                accesso_esterno.indirizzo_base(request)))


async def _invitato_in_un_team(rete: str, email: str) -> bool:
    """Un ufficio esce su internet con un indirizzo solo: finite le cinque iscrizioni dell'ora, la sesta persona del Team
    restava fuori. Chi ha un invito che lo aspetta (lo manda chi gestisce il Team, venti al giorno al massimo) si iscrive
    lo stesso. Le domande hanno un conto loro, che cresce anche coi no: se no da qui si proverebbe un'email dopo l'altra
    per scoprire chi e' stato invitato."""
    chiave = f"{rete}|team"
    if len(tentativi.recenti(_REGISTRAZIONI, chiave, 3600)) >= INVITATI_PER_RETE:
        return False
    tentativi.aggiungi(_REGISTRAZIONI, chiave)
    try:
        return await asyncio.to_thread(team.ha_invito, email)
    except Exception as exc:  # noqa: BLE001 - archivio irraggiungibile: vale il limite di tutti
        print(f"[accesso] invito del Team non controllato: {exc!r}", flush=True)
        return False


@router.post("/registrati")
async def registrati(request: Request, email: str = Form(...), password: str = Form(...), accetto: str = Form("")):
    email = email.strip().lower()
    if not accetto:
        return _pagina_accesso("registrati", "Per creare l'account devi avere almeno 14 anni e accettare termini e "
                                             "informativa privacy.", email, stato=400)
    ip = _indirizzo_client(request)
    adesso = time.time()
    recenti = tentativi.recenti(_REGISTRAZIONI, ip, 3600)
    if len(recenti) >= ISCRIZIONI_PER_RETE and not await _invitato_in_un_team(ip, email):
        return _pagina_accesso("registrati", "Troppe registrazioni da questa rete: riprova tra un'ora.", email, stato=429)
    if not users.email_valida(email):
        return _pagina_accesso("registrati", "Scrivi un'email valida, per esempio nome@esempio.it.", email, stato=400)
    if email_temporanee.e_temporanea(email):
        return _pagina_accesso("registrati", email_temporanee.MESSAGGIO, email, stato=400)
    if len(password) < MINIMO_PASSWORD:
        return _pagina_accesso("registrati", "La password deve avere almeno 8 caratteri.", email, stato=400)
    if len(password) > 200:
        return _pagina_accesso("registrati", "La password è troppo lunga (massimo 200 caratteri).", email, stato=400)
    # Il tentativo conta prima di guardare se l'email c'e' gia': se no si scopre chi e' iscritto senza limiti.
    tentativi.aggiungi(_REGISTRAZIONI, ip, adesso)
    esistente = await asyncio.to_thread(users.trova_da_email, email)  # in un thread: non ferma le risposte degli altri
    if esistente:
        if not users.email_confermata(esistente):
            # Registrazione rimasta a meta'. La password NON si cambia qui: chiunque conosca l'email
            # metterebbe la sua. Parte un link «scegli la password» (conferma anche l'email), uno al minuto.
            if time.time() - _ULTIMO_INVIO.get("reset:" + email.lower(), 0) < 60:
                return _pagina_accesso("inviata", email=email)
            _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
            try:
                token = await asyncio.to_thread(users.genera_reset, esistente["username"])
                await email_sender.invia_email_reset(email, f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}")
            except email_sender.EmailError:
                return _pagina_accesso("registrati", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                                       email, stato=503)
            return _pagina_accesso("inviata", email=email)
        return _pagina_accesso("accedi", "Esiste già un account con questa email: accedi.", email, stato=409)
    # Il nome libero e l'account si scelgono e si creano insieme (users.registra_con_nome_libero), in un thread.
    if not email_sender.servizio_configurato():
        if config.SERVER_PUBBLICO:  # mai account confermati senza email su un server aperto a tutti
            print("[email] registrazione rifiutata: il servizio email non e' configurato", flush=True)
            return JSONResponse({"error": "Le iscrizioni sono ferme per qualche minuto: riprova più tardi."}, status_code=503)
        # Senza servizio email (Jack sul proprio PC) non si puo' mandare il link: si entra subito.
        try:
            nome = await asyncio.to_thread(users.registra_con_nome_libero, email, password, True)
        except users.EmailGiaUsata:
            return _pagina_accesso("accedi", "Esiste già un account con questa email: accedi.", email, stato=409)
        await asyncio.to_thread(_segna_da_configurare, nome, request)
        return _entra(nome, await asyncio.to_thread(_nato_adesso, nome))
    try:
        nome = await asyncio.to_thread(users.registra_con_nome_libero, email, password, False)
    except users.EmailGiaUsata:
        return _pagina_accesso("accedi", "Esiste già un account con questa email: accedi.", email, stato=409)
    await asyncio.to_thread(_nato_adesso, nome)
    await asyncio.to_thread(_segna_da_configurare, nome, request)
    try:
        await _manda_conferma(request, nome, email)
    except email_sender.EmailError:
        await asyncio.to_thread(users.elimina_utente, nome)
        return _pagina_accesso("registrati", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                               email, stato=503)
    return _pagina_accesso("inviata", email=email)


@router.get("/conferma/{token}")
async def conferma_email(request: Request, token: str):
    cambio = await asyncio.to_thread(users.cambio_in_attesa, token)  # (vecchia, nuova) se e' un cambio di email
    username, esito = await asyncio.to_thread(users.consuma_conferma, token)
    if not username:
        return RedirectResponse(f"/?errore={esito}", status_code=303)
    if cambio and cambio[0] and cambio[0].lower() != cambio[1].lower():
        conferme.avvisa(username, "email-cambiata", accesso_esterno.indirizzo_base(request), dettaglio=cambio[1], a=cambio[0])
        # Il link del cambio conferma l'indirizzo e basta: se l'email nuova era scritta male, chi la riceve non deve
        # entrare nell'account. Chi era gia' dentro resta dentro; gli altri accedono come sempre.
        dentro = await asyncio.to_thread(_require_user, request)
        return RedirectResponse("/chat" if dentro == username else "/?ok=email-cambiata", status_code=303)
    return await asyncio.to_thread(_entra_o_codice, username)


@router.post("/conferma/rimanda")
async def conferma_rimanda(request: Request, email: str = Form("")):
    """Stessa risposta in ogni caso: non dice chi ha un account."""
    email = email.strip().lower()
    utente = await asyncio.to_thread(users.trova_da_email, email) if users.email_valida(email) else None
    if utente and not users.email_confermata(utente) and time.time() - _ULTIMO_INVIO.get(email, 0) > 60:
        with contextlib.suppress(email_sender.EmailError):
            await _manda_conferma(request, utente["username"], email)
    return _pagina_accesso("inviata", email=email, ok="Se l'account aspetta la conferma, ti abbiamo mandato un link nuovo.")


# ---- Accesso con Google/Apple dall'app Android. Google non permette l'accesso dentro le app (WebView): la pagina si
# apre in Chrome e l'accesso restava li', non nell'app. Ora l'app crea un segreto (resta nell'app) e ne manda
# l'impronta; alla fine Chrome riapre l'app con un codice usa e getta, che vale solo insieme al segreto: un'altra app
# che intercettasse il codice non potrebbe usarlo.
_ENTRA_APP: dict[str, dict] = {}   # codice -> {utente, impronta, nuovo, scade}
VALIDITA_ENTRA_APP = 180           # secondi
_IMPRONTA = re.compile(r"^[A-Za-z0-9_-]{43}$")  # SHA-256 in base64url senza «=»


def _impronta(segreto: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(segreto.encode()).digest()).decode().rstrip("=")


def _pagina_torna_app(codice: str) -> HTMLResponse:
    from urllib.parse import quote
    apri = (f"intent://entra?entra={codice}#Intent;scheme=com.lorenzocruciani.jack;"
            f"S.browser_fallback_url={quote(config.SITE_URL + '/', safe='')};end")
    corpo = ('<h1>Ci sei quasi</h1><p>Torna nell\'app di Jack per entrare.</p>'
             f'<p><a class="btn" id="torna" href="{html.escape(apri, quote=True)}">Apri Jack</a></p>'
             '<p class="nota">Il collegamento vale 3 minuti. Se non hai chiesto tu di entrare in Jack, chiudi questa pagina.</p>'
             f'<script>setTimeout(function(){{location.href={apri!r};}},300)</script>')
    pagina = ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
              'initial-scale=1"><title>Jack</title><meta name="robots" content="noindex"><style>'
              'body{font-family:system-ui,sans-serif;background:#f7f7f8;color:#1f2328;margin:0;display:grid;place-items:center;'
              'min-height:100vh;padding:24px;box-sizing:border-box}main{max-width:380px;text-align:center}'
              'h1{font-size:22px;margin:0 0 12px}p{line-height:1.5;color:#4b5058}.btn{display:inline-block;background:#1f2328;'
              'color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600}.nota{font-size:13px;'
              'margin-top:22px}@media(prefers-color-scheme:dark){body{background:#16171a;color:#eceef1}p{color:#a9adb5}'
              '.btn{background:#eceef1;color:#16171a}}</style></head><body><main>' + corpo + '</main></body></html>')
    return HTMLResponse(pagina, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@router.get("/auth/app-entra")
async def accesso_dall_app(request: Request, c: str = "", v: str = ""):
    """Nell'app: il codice tornato da Chrome piu' il segreto che l'app aveva tenuto -> si entra nell'app."""
    voce = _ENTRA_APP.pop(c, None) if c else None
    if not voce or voce["scade"] < time.time() or not v or not secrets.compare_digest(_impronta(v), voce["impronta"]):
        return RedirectResponse("/?errore=non-riuscito", status_code=303)
    if voce["nuovo"]:
        return _entra(voce["utente"], voce["sid"])
    return await asyncio.to_thread(_entra_o_codice, voce["utente"])


_COLLEGA_IN_ATTESA: dict[str, dict] = {}  # Apple: collegamento da finire con il cookie dell'accesso (vedi sotto)


@router.get("/auth/{fornitore}/collega-fine")
async def accesso_esterno_collega_fine(request: Request, fornitore: str, t: str = ""):
    """Apple rimanda indietro con un POST da un altro sito: li' il cookie dell'accesso non arriva (SameSite) e
    «Collega Apple» falliva. Si finisce qui, con una pagina normale di Jack, dove il cookie c'e'."""
    voce = _COLLEGA_IN_ATTESA.pop(t, None) if t else None
    utente = await asyncio.to_thread(_require_user, request)
    if not voce or voce["scade"] < time.time() or voce["fornitore"] != fornitore or utente != voce["utente"]:
        return RedirectResponse("/chat?account=non-riuscito" if utente else "/?errore=non-riuscito", status_code=303)
    try:
        await asyncio.to_thread(accesso_esterno.collega_a, utente, fornitore, voce["sub"])
    except accesso_esterno.AccessoErrore as exc:
        return RedirectResponse(f"/chat?account={exc.codice}", status_code=303)
    return RedirectResponse(f"/chat?account={fornitore}-collegato", status_code=303)


@router.get("/auth/{fornitore}")
def accesso_esterno_inizio(request: Request, fornitore: str, collega: str = "", app: str = ""):
    if fornitore not in ("google", "apple"):
        return JSONResponse({"error": "Non trovato"}, status_code=404)
    utente = _require_user(request) if collega else None
    if not accesso_esterno.attivo(fornitore):
        return RedirectResponse("/chat?account=non-attivo" if utente else f"/?errore=non-attivo-{fornitore}", status_code=303)
    app = app if (not utente and _IMPRONTA.match(app or "")) else ""
    stato, numero = accesso_esterno.nuovo_stato(fornitore, utente or "", app)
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
        if collega and await asyncio.to_thread(_require_user, request) != collega:
            if request.method != "POST":
                raise accesso_esterno.AccessoErrore("non-riuscito")
            # Apple (POST da un altro sito): il cookie dell'accesso non c'e', quello dello stato si'. Si finisce
            # su una pagina di Jack che controlla che sia davvero la stessa persona.
            sub, _email = await accesso_esterno.identita(request, fornitore, codice)
            gettone = secrets.token_urlsafe(24)
            _COLLEGA_IN_ATTESA[gettone] = {"utente": collega, "fornitore": fornitore, "sub": sub, "scade": time.time() + 300}
            resp = RedirectResponse(f"/auth/{fornitore}/collega-fine?t={gettone}", status_code=303)
            resp.delete_cookie(accesso_esterno.COOKIE_STATO)
            return resp
        sub, email = await accesso_esterno.identita(request, fornitore, codice)
        if collega:
            await asyncio.to_thread(accesso_esterno.collega_a, collega, fornitore, sub)
            resp = RedirectResponse(f"/chat?account={fornitore}-collegato", status_code=303)
            resp.delete_cookie(accesso_esterno.COOKIE_STATO)
            return resp
        username, nuovo = await asyncio.to_thread(accesso_esterno.account_per, fornitore, sub, email)
        sid_nuovo = None
        if nuovo:
            sid_nuovo = await asyncio.to_thread(_nato_adesso, username)
            await asyncio.to_thread(_segna_da_configurare, username, request)
        elif not await asyncio.to_thread(due_passaggi.attivo, username):  # con i due passaggi l'avviso parte dopo il codice
            _avvisa_accesso(request, username)
        impronta_app = accesso_esterno.app_dello_stato(stato)
        if impronta_app:  # partito dall'app Android: si entra nell'app, non in Chrome
            for vecchio in [k for k, v in _ENTRA_APP.items() if v["scade"] < time.time()]:
                _ENTRA_APP.pop(vecchio, None)
            codice_app = secrets.token_urlsafe(24)
            _ENTRA_APP[codice_app] = {"utente": username, "impronta": impronta_app, "nuovo": nuovo, "sid": sid_nuovo,
                                      "scade": time.time() + VALIDITA_ENTRA_APP}
            return _pagina_torna_app(codice_app)
    except Exception as exc:  # noqa: BLE001 - anche il database che non risponde: «non riuscito, riprova», non la pagina bianca
        if not isinstance(exc, accesso_esterno.AccessoErrore):
            print(f"[accesso] accesso con {fornitore} non riuscito per un errore del server: {exc!r}", flush=True)
            exc = accesso_esterno.AccessoErrore("non-riuscito")
        try:
            dentro = await asyncio.to_thread(_require_user, request)
        except Exception:  # noqa: BLE001
            dentro = None
        resp = RedirectResponse(("/chat?account=" if dentro else "/?errore=") + exc.codice, status_code=303)
        resp.delete_cookie(accesso_esterno.COOKIE_STATO)
        return resp
    resp = _entra(username, sid_nuovo) if nuovo else await asyncio.to_thread(_entra_o_codice, username)
    resp.delete_cookie(accesso_esterno.COOKIE_STATO)
    return resp


@router.get("/auth/google/callback")
async def accesso_google_fine(request: Request, code: str = "", state: str = "", error: str = ""):
    return await _accesso_esterno_fine(request, "google", code, state, error)


@router.post("/auth/apple/callback")
async def accesso_apple_fine(request: Request, code: str = Form(""), state: str = Form(""), error: str = Form("")):
    return await _accesso_esterno_fine(request, "apple", code, state, error)


@router.post("/login/codice")
async def login_codice(request: Request, codice: str = Form(...)):
    from itsdangerous import BadSignature, SignatureExpired
    try:
        username = _firma_attesa().loads(request.cookies.get(_ATTESA_CODICE, ""), max_age=600)
    except (BadSignature, SignatureExpired):
        return RedirectResponse("/?errore=codice-scaduto", status_code=303)
    ip = _indirizzo_client(request)
    if _fila_piena(ip):
        return _pagina_accesso("codice", "Troppi tentativi sbagliati: riprova tra un minuto.", stato=429)
    async with _uno_alla_volta(ip):  # come al login: il controllo (in un thread) e il conto degli errori, uno alla volta
        attesa = auth.secondi_di_blocco(ip, username)
        if attesa:
            return _pagina_accesso("codice", f"Troppi tentativi sbagliati: riprova {tra_quanto(attesa)}.", stato=429)
        if not await asyncio.to_thread(due_passaggi.verifica, username, codice):
            auth.registra_fallimento(ip, username)
            return _pagina_accesso("codice", "Codice sbagliato o già usato: aspetta quello nuovo.", stato=401)
        auth.azzera_fallimenti(ip, username)
    _avvisa_accesso(request, username)
    return _entra(username)


@router.get("/logout")
def logout(request: Request):
    # Solo dalle pagine di Jack (o scritto a mano): un altro sito non puo' far uscire chi lo visita.
    if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return RedirectResponse("/chat", status_code=303)
    sessione = auth.get_session(request)
    if sessione and sessione.get("s"):
        dispositivi.rimuovi(sessione["u"], sessione["s"])
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(auth.COOKIE_NAME)
    resp.delete_cookie(auth.PIN_COOKIE)  # le chat col PIN si richiudono: chi entra dopo non le vede aperte
    return resp


@router.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    dopo_alexa = request.cookies.get(alexa.COOKIE_DOPO)
    if dopo_alexa:  # era entrato in Jack per collegare Alexa: si torna alla pagina «Collegare Alexa?»
        query = alexa.richiesta_ricordata(dopo_alexa)
        resp = RedirectResponse(f"/alexa/collega?{query}" if query else "/chat", status_code=303)
        resp.delete_cookie(alexa.COOKIE_DOPO)
        return resp
    if _in_un_riquadro(request):
        # L'editor e i file del browser servono solo a Code. jackcode.js invece resta: e' lui che chiede «Consenti?» quando
        # Jack sta per mandare un messaggio o cambiare qualcosa, anche in una chat normale.
        return _rinnova_accesso(request, _per_riquadro(_RE_SOLO_CODE.sub("", _pagina("chat.html").body.decode("utf-8"))))
    return _rinnova_accesso(request, _pagina("chat.html"))


# Una chat o una sessione di Code in un riquadro accanto alle altre (static/finestre.js): la stessa pagina senza gli
# script che riguardano tutta l'app (apertura, Impostazioni, novita', chiamate, lavori, voce), che girano gia' nella
# pagina che contiene i riquadri. Cosi' un riquadro si apre in fretta, pesa poco e un promemoria o una novita' non
# compaiono una volta per riquadro.
_RE_SOLO_PAGINA = re.compile(
    r'[ \t]*<script src="/static/(?:apertura|riassunto|fianco|app-nuova|configurazione|impostazioni|puntini-voce|voce|quotidiano|novita|uso|'
    r'lavori)\.js[^"]*"[^>]*></script>\r?\n?')
_RE_SOLO_CODE = re.compile(r'[ \t]*<script src="/static/(?:editor|code)\.js[^"]*"[^>]*></script>\r?\n?')
_RE_SCRIPT_CODE = re.compile(r'[ \t]*<script src="/static/(?:editor|code|jackcode)\.js[^"]*"[^>]*></script>\r?\n?')


def _in_un_riquadro(request: Request) -> bool:
    # Anche se un riquadro ci arriva da un link (senza «finestra=1»): dentro una cornice la pagina intera, col suo menu e
    # i suoi riquadri, non deve aprirsi mai.
    return bool(request.query_params.get("finestra")) or request.headers.get("sec-fetch-dest") == "iframe"


def _per_riquadro(html_pagina: str) -> HTMLResponse:
    html_pagina = _RE_SOLO_PAGINA.sub("", html_pagina).replace("<html ", '<html class="finestra rq" ', 1)
    return HTMLResponse(html_pagina.replace('class="sidebar"', 'class="sidebar chiusa"', 1), headers={"Cache-Control": "no-cache"})


def _rinnova_accesso(request: Request, risposta: HTMLResponse) -> HTMLResponse:
    # L'accesso si rinnova a ogni apertura: chi usa Jack non viene mai buttato fuori.
    sessione = auth.get_session(request)
    if sessione:  # None: e' uscito da un'altra scheda proprio adesso, e la pagina lo rimanda all'accesso da se'
        risposta.set_cookie(auth.COOKIE_NAME, auth.create_session_token(sessione["u"], sessione.get("s"), sessione.get("e") or 0),
                            max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return risposta


@router.get("/code", response_class=HTMLResponse)
def code_page(request: Request):
    """Jack Code: un'app a parte (come Claude Code accanto a Claude). Stessa base della chat, ma
    col suo menu (sessioni per cartella), la sua schermata iniziale e il pannello dell'anteprima."""
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    if not piani.ammette(user, "jack_code"):
        return RedirectResponse("/chat?finestra=1" if _in_un_riquadro(request) else "/chat")
    pagina = _pagina("chat.html")
    html_code = pagina.body.decode("utf-8").replace("<body>", '<body class="app-code">', 1).replace(
        "<title>Jack</title>", "<title>Jack Code</title>", 1)
    # Qui la prima cosa da vedere e' la schermata di Code: i suoi script passano davanti agli altri, prima del punto in
    # cui la pagina si disegna (#prima-vista in chat.html). Nella chat invece restano in fondo.
    suoi = _RE_SCRIPT_CODE.findall(html_code)
    html_code = _RE_SCRIPT_CODE.sub("", html_code).replace(
        '<i id="prima-vista"', "".join(s.strip().replace(" defer", "") + "\n  " for s in suoi) + '<i id="prima-vista"', 1)
    if _in_un_riquadro(request):
        return _rinnova_accesso(request, _per_riquadro(html_code))
    return _rinnova_accesso(request, HTMLResponse(html_code, headers={"Cache-Control": "no-cache"}))


MINIMO_PASSWORD = 8  # vale per le password nuove: quelle gia' scelte restano buone


@router.post("/api/imposta-password")
async def api_imposta_password(request: Request):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    password = str(body.get("password") or "")  # gli spazi contano, come all'accesso
    if len(password) < MINIMO_PASSWORD:
        return JSONResponse({"error": "password troppo corta (minimo 8 caratteri)"}, status_code=400)
    # Senza password attuale e' ammesso solo per la scelta obbligatoria della prima volta
    # (password provvisoria): per cambiarla dopo c'e' /api/cambia-password.
    if not (await asyncio.to_thread(users.ottieni_utente, user) or {}).get("deve_cambiare_password"):
        return JSONResponse({"error": "Per cambiare la password serve quella attuale."}, status_code=403)
    await asyncio.to_thread(users.imposta_password, user, password)  # il calcolo e' lento apposta: in un thread
    return {"ok": True}


# Controllo, prova e conto degli errori vanno fatti tutti insieme, una persona alla volta: se la prova gira in un thread
# (per non fermare gli altri) e intanto ne partono altre dieci, passavano tutte il controllo «e' in pausa?» prima che
# il primo errore venisse contato. Una manciata di serrature, scelte dal nome: persone diverse non si aspettano quasi mai.
_SERRATURE_TENTATIVI = [threading.Lock() for _ in range(64)]


def _serratura_tentativi(chiave: str) -> threading.Lock:
    """La serratura dentro cui fare «in pausa? -> prova -> conta l'errore» per quella chiave (utente, "pw:utente"...).
    Da usare in un thread (asyncio.to_thread), mai tenuta attraverso un await."""
    return _SERRATURE_TENTATIVI[hash(chiave) % len(_SERRATURE_TENTATIVI)]


def _prova_limitata(chiave: str, prova) -> tuple[bool, int]:
    """«In pausa? -> prova -> conta l'errore», tutto insieme e una persona alla volta: (riuscita, secondi di pausa).
    prova() dice True o False (PIN, password o codice giusto?). Con la pausa in corso prova() non viene nemmeno
    chiamata. Da usare in un thread (asyncio.to_thread o run_in_threadpool): prova() legge il database."""
    with _serratura_tentativi(chiave):
        attesa = _pin_in_pausa(chiave)
        if attesa:
            return False, attesa
        if prova():
            _TENTATIVI_PIN.pop(chiave, None)
            return True, 0
        _pin_errato(chiave)
        return False, 0


def _controlla_password(user: str, password: str, request: Request | None = None) -> JSONResponse | None:
    """None se la password e' giusta; altrimenti la risposta d'errore (con pausa dopo 5 errori). Chi non ha una
    password (entra solo con Google o Apple) deve essere entrato da poco su questo dispositivo.
    Legge il database e calcola la password (lento apposta): dalle rotte async va chiamata con asyncio.to_thread."""
    chiave = f"pw:{user}"
    with _serratura_tentativi(chiave):
        attesa = _pin_in_pausa(chiave)
        if attesa:
            return JSONResponse({"error": f"Troppi tentativi: riprova {tra_quanto(attesa)}."}, status_code=429)
        profilo = users.ottieni_utente(user) or {}
        if not users.ha_password(profilo):
            # Entra solo con Google o Apple: niente password da chiedere, ma con una sessione rubata (vecchia) non si
            # accendono i due passaggi, non si cancellano chat e memoria, non si elimina l'account.
            if request is not None and auth.entrato_da_poco(request):
                return None
            return JSONResponse({"error": "Per sicurezza esci ed entra di nuovo con Google o Apple, poi riprova entro 15 minuti."},
                                status_code=401)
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


@router.get("/api/due-passaggi")
def api_due_passaggi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"attivo": due_passaggi.attivo(user)}


def _spegni_due_passaggi(user: str, codice: str) -> JSONResponse | None:
    """Spegne i due passaggi se il codice e' giusto (None), altrimenti la risposta d'errore. Come per PIN e
    password: dopo 5 codici sbagliati una pausa, se no si provano tutti. Da chiamare in un thread."""
    riuscita, attesa = _prova_limitata(f"2fa:{user}", lambda: due_passaggi.verifica(user, codice))
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova {tra_quanto(attesa)}."}, status_code=429)
    if not riuscita:
        return JSONResponse({"error": "Codice sbagliato o già usato."}, status_code=400)
    due_passaggi.spegni(user)
    return None


@router.post("/api/due-passaggi/{azione}")
async def api_due_passaggi_azione(azione: str, request: Request):
    # Letture e scritture del database (e il controllo della password) in un thread: qui dentro fermavano tutti.
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    codice = str(body.get("codice") or "")
    if azione == "conferma":
        recuperi = await asyncio.to_thread(due_passaggi.conferma, user, codice)
        if recuperi is None:
            return JSONResponse({"error": "Codice sbagliato: controlla che l'ora del telefono sia giusta."}, status_code=400)
        conferme.avvisa(user, "due-passaggi-acceso", accesso_esterno.indirizzo_base(request))
        return {"ok": True, "recuperi": recuperi}
    if azione not in ("inizia", "spegni"):
        return JSONResponse({"error": "azione sconosciuta"}, status_code=404)
    errore = await asyncio.to_thread(_controlla_password, user, str(body.get("password") or ""), request)
    if errore:
        return errore
    if azione == "inizia":
        if await asyncio.to_thread(due_passaggi.attivo, user):
            return JSONResponse({"error": "È già acceso."}, status_code=400)
        segreto, link = await asyncio.to_thread(due_passaggi.inizia, user)
        return {"segreto": segreto, "link": link}
    errore = await asyncio.to_thread(_spegni_due_passaggi, user, codice)
    if errore:
        return errore
    conferme.avvisa(user, "due-passaggi-spento", accesso_esterno.indirizzo_base(request))
    return {"ok": True}


@router.post("/api/cambia-password")
async def api_cambia_password(request: Request):
    sessione = await asyncio.to_thread(auth.get_session, request) or {}
    user = sessione.get("u")
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuova = str(body.get("nuova") or "")  # come all'accesso: gli spazi contano, se no poi non entra piu'
    if len(nuova) < MINIMO_PASSWORD:
        return JSONResponse({"error": "La nuova password è troppo corta (minimo 8 caratteri)."}, status_code=400)
    if not users.ha_password(await asyncio.to_thread(users.ottieni_utente, user) or {}):
        return JSONResponse({"error": "Non hai ancora una password: creala col link che ti mandiamo per email."}, status_code=400)
    if len(nuova) > 200:
        return JSONResponse({"error": "La nuova password è troppo lunga (massimo 200 caratteri)."}, status_code=400)
    errore = await asyncio.to_thread(_controlla_password, user, body.get("attuale") or "", request)
    if errore:
        return errore
    errore = await _codice_email(user, "password", body.get("codice"))
    if errore:
        return errore
    await asyncio.to_thread(users.imposta_password, user, nuova)
    scollegati = await asyncio.to_thread(_scollega_gli_altri, user, sessione.get("s"))
    scollegati += await collegamento_pc.chiudi_tutti(user)  # anche i PC: la loro chiave era della password vecchia
    conferme.avvisa(user, "password", accesso_esterno.indirizzo_base(request))
    return _cookie_nuovo(JSONResponse({"ok": True, "scollegati": scollegati}), user, sessione.get("s"))


_ULTIMA_PROVA_EMAIL: dict[str, float] = {}


@router.post("/api/email-prova")
async def api_email_prova(request: Request):
    """Manda un'email di prova all'indirizzo di recupero: cosi' si vede subito se arriva."""
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = await asyncio.to_thread(users.ottieni_utente, user) or {}
    email = (profilo.get("email") or "").strip()
    if not email:
        return JSONResponse({"error": "Prima salva la tua email di recupero."}, status_code=400)
    adesso = time.time()
    if adesso - _ULTIMA_PROVA_EMAIL.get(user, 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di mandarne un'altra."}, status_code=429)
    _ULTIMA_PROVA_EMAIL[user] = adesso
    try:
        await email_sender.invia_email_prova(email)
    except email_sender.EmailError as exc:
        print(f"[email] prova non inviata: {exc}", flush=True)  # i dettagli del fornitore solo nei log
        amministratore = piani.amministratore(user, profilo)  # col profilo gia' letto: niente altra lettura qui nel ciclo
        return JSONResponse({"error": "L'email non è partita: riprova tra qualche minuto." + (f" Dettagli: {exc}" if amministratore else "")},
                            status_code=503)
    return {"ok": True, "messaggio": f"Email di prova inviata a {email}: controlla anche lo spam."}


# impronta dell'indirizzo (e "*" per tutti) -> orari delle richieste dell'ultima ora
_INVII_RESET = tentativi.Registro("reset", tenuta=3600)


def _troppi_reset(request: Request) -> bool:
    """Password dimenticata: al massimo 10 richieste all'ora da una rete e 60 all'ora in tutto. Se no chiunque, con
    tanti indirizzi diversi, finisce le email del giorno e da li' nessuno riesce piu' a iscriversi."""
    adesso = time.time()
    troppi = False
    for chiave, massimo in ((_indirizzo_client(request), 10), ("*", 60)):
        troppi = troppi or len(tentativi.recenti(_INVII_RESET, chiave, 3600)) >= massimo
    if not troppi:
        for chiave in (_indirizzo_client(request), "*"):
            tentativi.aggiungi(_INVII_RESET, chiave, adesso)
    if len(_INVII_RESET) > 5000:
        _INVII_RESET.clear()
    return troppi


@router.get("/password-dimenticata", response_class=HTMLResponse)
def pagina_password_dimenticata():
    return _pagina_accesso("dimenticata")


@router.post("/password-dimenticata", response_class=HTMLResponse)
async def password_dimenticata_modulo(request: Request, email: str = Form("")):
    email = email.strip().lower()
    if _troppi_reset(request):
        return _pagina_accesso("dimenticata", "Troppe richieste in poco tempo: riprova tra un'ora.", email, stato=429)
    utente = await asyncio.to_thread(users.trova_da_email, email) if users.email_valida(email) else None
    if utente and time.time() - _ULTIMO_INVIO.get("reset:" + email, 0) > 60:
        _ULTIMO_INVIO["reset:" + email] = time.time()
        token = await asyncio.to_thread(users.genera_reset, utente["username"])
        try:
            await email_sender.invia_email_reset(email, f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}")
        except email_sender.EmailError as exc:  # stessa risposta di chi non ha un account: non si rivela chi c'e'
            print(f"[email] link per la password non inviato: {exc}", flush=True)
    return _pagina_accesso("dimenticata", email=email,
                           ok="Se l'email è collegata a un account, ti abbiamo mandato un link: vale un'ora.")


@router.post("/api/password-dimenticata")
async def api_password_dimenticata(request: Request):
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip()
    messaggio_generico = "Se l'indirizzo è collegato a un account, riceverai un'email con le istruzioni."
    if _troppi_reset(request):
        return JSONResponse({"error": "Troppe richieste in poco tempo: riprova tra un'ora."}, status_code=429)
    utente = await asyncio.to_thread(users.trova_da_email, email) if email else None
    # Un link al minuto per indirizzo, come dal modulo: se no chiunque brucia le email del giorno.
    if utente and time.time() - _ULTIMO_INVIO.get("reset:" + email.lower(), 0) > 60:
        _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
        token = await asyncio.to_thread(users.genera_reset, utente["username"])
        link = f"{config.SITE_URL}/reset-password/{token}"
        try:
            await email_sender.invia_email_reset(email, link)
        except email_sender.EmailError as exc:  # niente dettagli tecnici e niente differenze con chi non c'e'
            print(f"[email] link per la password non inviato: {exc}", flush=True)
    return {"ok": True, "messaggio": messaggio_generico}


@router.get("/reset-password/{token}", response_class=HTMLResponse)
def pagina_reset_password(token: str):
    return _pagina_accesso("nuova-password", token=token)


@router.post("/reset-password/{token}", response_class=HTMLResponse)
async def reset_password_modulo(request: Request, token: str, password: str = Form("")):
    if len(password) < MINIMO_PASSWORD or len(password) > 200:
        return _pagina_accesso("nuova-password", "La password deve avere da 8 a 200 caratteri.", token=token, stato=400)
    username = await asyncio.to_thread(users.consuma_reset, token)
    if not username:
        return _pagina_accesso("dimenticata", "Il link non è più valido: chiedine uno nuovo.", stato=404)
    if users.e_bloccato(await asyncio.to_thread(users.ottieni_utente, username) or {}):  # sospeso: il link non lo fa rientrare
        return RedirectResponse("/?errore=sospeso", status_code=303)
    await asyncio.to_thread(users.imposta_password, username, password)
    await asyncio.to_thread(users.segna_email_confermata, username)  # il link e' arrivato a quell'email: e' sua
    sid = dispositivi.nuovo_id()  # questo dispositivo resta dentro anche se le sessioni si chiudono adesso
    await asyncio.to_thread(_scollega_gli_altri, username, sid)  # chi conosceva la vecchia password resta fuori
    await collegamento_pc.chiudi_tutti(username)
    conferme.avvisa(username, "password", accesso_esterno.indirizzo_base(request))
    if await asyncio.to_thread(due_passaggi.attivo, username):
        return RedirectResponse("/?ok=password-cambiata", status_code=303)
    return _entra(username, sid)


@router.post("/api/reset-password")
async def api_reset_password(request: Request):
    body = await _corpo_json(request)
    token = str(body.get("token") or "")
    password = str(body.get("password") or "")
    if len(password) < MINIMO_PASSWORD:
        return JSONResponse({"error": "password troppo corta (minimo 8 caratteri)"}, status_code=400)
    if len(password) > 200:  # bcrypt taglia in silenzio oltre 72 byte: come negli altri moduli, al massimo 200
        return JSONResponse({"error": "password troppo lunga (massimo 200 caratteri)"}, status_code=400)
    username = await asyncio.to_thread(users.consuma_reset, token)
    if not username:
        return JSONResponse({"error": "link non valido o scaduto: richiedine uno nuovo"}, status_code=404)
    if users.e_bloccato(await asyncio.to_thread(users.ottieni_utente, username) or {}):
        return JSONResponse({"error": "Account sospeso. Scrivi all'assistenza per sapere perché."}, status_code=403)
    await asyncio.to_thread(users.imposta_password, username, password)
    await asyncio.to_thread(users.segna_email_confermata, username)
    sid = dispositivi.nuovo_id()
    await asyncio.to_thread(_scollega_gli_altri, username, sid)
    await collegamento_pc.chiudi_tutti(username)
    conferme.avvisa(username, "password", accesso_esterno.indirizzo_base(request))
    if await asyncio.to_thread(due_passaggi.attivo, username):  # il link via email non salta il secondo passaggio: si rientra dal modulo
        return JSONResponse({"ok": True})
    sess_token = auth.create_session_token(username, sid)
    resp = JSONResponse({"ok": True})
    resp.set_cookie(auth.COOKIE_NAME, sess_token, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return resp


# --- PIN ----------------------------------------------------------------------

# PIN, password e codici dei due passaggi: dopo 5 errori una pausa di 5 minuti, che raddoppia a ogni altra serie
# di 5 (10, 20, 40 minuti... fino a un giorno). Una settimana senza errori e si riparte da capo. Il registro resta
# anche dopo un riavvio: prima ogni aggiornamento del server ridava 5 tentativi, e un PIN di 4 cifre si trovava
# in pochi giorni.
_TENTATIVI_PIN = tentativi.Registro("pin", a_tuple=True)  # chiave -> (errori, in pausa fino a, ultimo errore)
_MAX_TENTATIVI_PIN = 5
_PAUSA_PIN_SECONDI = 300
_PAUSA_PIN_MASSIMA = 86400


def _pin_in_pausa(user: str) -> int:
    """Secondi che mancano prima di poter riprovare il PIN (0 = si può provare)."""
    voce = _TENTATIVI_PIN.get(user)
    return max(0, int(float(voce[1]) - time.time())) if voce else 0


_serratura_pin = threading.Lock()


def _pin_errato(user: str) -> None:
    # Un errore alla volta (le prove girano anche in thread diversi), e una pausa in corso non si cancella mai: prima
    # l'errore arrivato un istante dopo il quinto la azzerava, e con piu' richieste insieme la pausa non partiva.
    with _serratura_pin:
        voce = _TENTATIVI_PIN.get(user) or (0, 0.0, 0.0)
        errori, fino, ultimo = int(voce[0]), float(voce[1]), float(voce[-1])
        adesso = time.time()
        if adesso - ultimo > tentativi._TENUTA:
            errori = 0
        errori += 1
        if errori % _MAX_TENTATIVI_PIN == 0:
            pausa = min(_PAUSA_PIN_MASSIMA, _PAUSA_PIN_SECONDI * 2 ** (errori // _MAX_TENTATIVI_PIN - 1))
            fino = max(fino, adesso + pausa)
        elif fino <= adesso:
            fino = 0.0
        _TENTATIVI_PIN[user] = (errori, fino, adesso)


def tra_quanto(secondi: int) -> str:
    """«tra 3 minuti», «tra 2 ore»."""
    if secondi >= 5400:
        return f"tra {round(secondi / 3600)} ore"
    minuti = secondi // 60 + 1
    return "tra un minuto" if minuti == 1 else f"tra {minuti} minuti"
