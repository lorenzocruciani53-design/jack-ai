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
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.background import BackgroundTask

from . import accesso_esterno, alexa, auth, collegamento_pc, conferme, config, diretta, dispositivi, due_passaggi, email_limiti, email_sender, email_temporanee, inviti, play_store, piani, porta, posti, preferenze, protezione, sito_chiuso, sono_io, team, tentativi, users
from .rotte_legale import VERSIONE_LEGALE
from .web_comune import STATIC, _corpo_json, _indirizzo_client, _pagina, _require_user, pagina_piccola, versiona_asset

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
    "in-lista": "Per adesso i posti sono finiti. Sei in lista: ti scriviamo appena se ne libera uno.",
    "posti-finiti": "Per adesso i posti sono finiti: riprova tra qualche giorno.",
    "email-occupata": "Questa email è già usata da un altro account.",
}
_AVVISI_OK = {
    "email-confermata": "Email confermata! Dove ti sei registrato entri da solo: qui puoi accedere con la tua password.",
    "email-cambiata": "Nuova email confermata: accedi con quella.",
    "password-cambiata": "Password salvata: ora accedi.",
    "account-eliminato": "Account eliminato: i tuoi dati sono stati cancellati.",
    "non-confermata": "Fatto: quell'account non esiste più, e nessuno può usare la tua email.",
    "email-rifiutata": "Fatto: questo indirizzo non è stato collegato a nessun account.",
}
_ATTESA_CODICE = "jack_attesa"  # cookie firmato: password (o Google/Apple) giusta, manca il codice
_ISCRITTO = "jack_iscritto"     # cookie firmato: da questo browser e' nato l'account che aspetta la conferma dell'email
# impronta dell'indirizzo (mai l'indirizzo: web_comune.impronta_indirizzo) -> orari delle registrazioni dell'ultima ora
_REGISTRAZIONI = tentativi.Registro("registrazioni", tenuta=3600)
ISCRIZIONI_PER_RETE = 5  # in un'ora dalla stessa rete
INVITATI_PER_RETE = 40   # ...e oltre quelle, chi e' stato invitato in un Team (vedi _invitato_in_un_team)
_ULTIMO_INVIO: dict[str, float] = {}  # email -> ultimo link mandato (uno al minuto)
_MODI_ACCESSO = ("accedi", "registrati", "codice", "riserva", "inviata", "inviata-password", "confermare", "sei-tu", "sei-tu-cambio", "sei-tu-pc", "sei-tu-pc-si", "sei-tu-pc-no",
                 "dimenticata", "nuova-password", "in-lista", "chiuso")


def _pagina_accesso(modo: str = "accedi", errore: str = "", email: str = "", ok: str = "", token: str = "", stato: int = 200,
                    da: str = "") -> HTMLResponse:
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
    chiusa = porta.chiusa()
    testo = re.sub(r"\s*<!--APERTO-->.*?<!--/APERTO-->" if chiusa else r"\s*<!--CHIUSO-->.*?<!--/CHIUSO-->", "", testo, flags=re.S)
    if chiusa:
        testo = testo.replace(" Si comincia gratis, senza carta.", "")
        testo = testo.replace('role="tablist" data-per="accedi registrati"', 'role="tablist" data-per="" hidden', 1)  # una scheda sola non serve
    if modo not in _MODI_ACCESSO or (chiusa and modo == "registrati"):
        modo = "accedi"
    # «dentro»: la aprono anche i link delle email, e chi li apre puo' essere gia' entrato. La sua roba nel browser non si tocca (login.html).
    testo = testo.replace('data-modo="accedi"', f'data-modo="{modo}"' + (" data-dentro" if _dentro() else ""), 1)
    # L'anteprima del link (WhatsApp, inviti degli amici) vuole l'indirizzo intero dell'immagine, come nel sito.
    testo = testo.replace("{{SITO}}", config.SITE_URL.rstrip("/"))
    testo = testo.replace("{{EMAIL}}", html.escape(email[:254], quote=True))
    testo = testo.replace("{{TOKEN}}", html.escape(token[:500], quote=True))
    testo = testo.replace("{{DA}}", html.escape(da[:200], quote=True))
    if errore:
        testo = testo.replace("<!--AVVISO-->", f'<p class="a-avviso" role="alert">{html.escape(errore)}</p>')
    elif ok:
        testo = testo.replace("<!--AVVISO-->", f'<p class="a-avviso ok" role="status">{html.escape(ok)}</p>')
    return HTMLResponse(versiona_asset(testo), status_code=stato)  # lingua.js e gli stili sempre aggiornati


def _non_ancora() -> HTMLResponse:
    """Jack non e' aperto a tutti (porta.py): chi non lo gestisce trova questa pagina, non un modulo da riprovare."""
    return _pagina_accesso("chiuso", stato=403)


def _dentro() -> dict:
    """L'accesso aperto nel browser che ha fatto questa richiesta ({} se non c'e' nessuno)."""
    gettone = sono_io.RICHIESTA.get()[0]
    return (auth.read_session(gettone) if gettone else None) or {}


def _esce(sessione: dict) -> None:
    """Quell'accesso e' finito: con lui le sue notifiche, e le altre schede di quel browser non ricevono piu' le risposte."""
    if sessione.get("s"):
        dispositivi.rimuovi(sessione["u"], sessione["s"])
        diretta.stacca(sessione["u"])


def _al_posto_di(altro: dict) -> HTMLResponse:
    """In questo browser c'era dentro un altro, che non e' uscito (per esempio il link della password, aperto da qui): e' come se uscisse
    adesso. Prima di aprire Jack la pagina toglie quello che aveva lasciato (static/pulizia.js)."""
    resp = pagina_piccola("Ci sei quasi", '<a class="a-primario" id="torna" href="/chat">Apri Jack</a>'
                          '<script src="/static/pulizia.js" data-subito></script><script src="/static/torna.js"></script>')
    resp.delete_cookie(auth.PIN_COOKIE)
    resp.background = BackgroundTask(_esce, altro)
    return resp


def _entra(username: str, sid: str | None = None, nuovo: bool = False) -> Response:
    """nuovo: con la sola password, da un dispositivo mai visto (sono_io.py)."""
    if not porta.puo_entrare(username):
        return _non_ancora()
    prima = _dentro()
    resp = _al_posto_di(prima) if prima and prima["u"] != username else RedirectResponse("/chat", status_code=303)
    resp.set_cookie(auth.COOKIE_NAME, auth.create_session_token(username, sid, nuovo=nuovo), max_age=auth.COOKIE_MAX_AGE,
                    httponly=True, samesite="lax")
    _senza_passaggi(resp)
    return resp


def _senza_passaggi(resp) -> None:
    """Chi entra o esce non e' piu' a meta' strada: se no, dopo «Esci», da questo browser si rientrava senza password per un giorno."""
    for quale in (_ATTESA_CODICE, _ISCRITTO):
        resp.delete_cookie(quale)


def _nato_adesso(nome: str) -> str:
    """Account appena creato: se il nome era di un account eliminato, i vecchi cookie di quello restavano buoni
    e aprivano questo. Si chiudono tutte le sessioni di quel nome tranne quella che nasce adesso (ritornata)."""
    sid = dispositivi.nuovo_id()
    dispositivi.chiudi_tutte(nome, sid)
    return sid


def _entra_o_codice(username: str) -> Response:
    """Dopo un accesso senza password (Google, Apple, link via email) il codice serve lo stesso."""
    if not due_passaggi.attivo(username):
        return _entra(username)
    return _aspetta(RedirectResponse("/?modo=codice", status_code=303), _ATTESA_CODICE, username)


# I cookie «di passaggio»: chi e' a meta' strada per entrare, e per quanto puo' restarci. Valgono finche' le sessioni di
# quell'account non si chiudono (password cambiata, «esci da tutti», un account nuovo con lo stesso nome).
_DURATA_ATTESA = {_ATTESA_CODICE: 600, _ISCRITTO: users.CONFERMA_VALIDA_ORE * 3600}


def _firma_attesa(quale: str):
    from itsdangerous import URLSafeTimedSerializer
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt=quale)


def _aspetta(resp, quale: str, username: str):
    resp.set_cookie(quale, _firma_attesa(quale).dumps([username, auth.adesso_dopo()]), max_age=_DURATA_ATTESA[quale],
                    httponly=True, samesite="lax")
    return resp


def _in_attesa(request: Request, quale: str) -> str:
    """L'account di chi, da questo browser, e' a meta' strada («» se nessuno o se e' tardi). Puo' leggere il database."""
    from itsdangerous import BadSignature, SignatureExpired
    try:
        username, da = _firma_attesa(quale).loads(request.cookies.get(quale, ""), max_age=_DURATA_ATTESA[quale])
        return "" if dispositivi.chiusa(username, float(da)) else username
    except (BadSignature, SignatureExpired, TypeError, ValueError):
        return ""


def _da_un_altro_sito(request: Request) -> bool:
    """Un modulo d'ingresso mandato da un'altra pagina web: farebbe entrare chi la visita nell'account di un altro, senza
    che se ne accorga. Lo dice il browser."""
    return request.headers.get("sec-fetch-site", "") == "cross-site"


def _segna_invito(username: str, request: Request) -> None:
    """Arrivato col link di un amico: si ricorda chi l'ha invitato. Solo a iscrizione riuscita (con l'email partita): l'amico ne vede il conto."""
    invito = request.cookies.get(inviti.COOKIE)
    if invito:
        with contextlib.suppress(Exception):
            inviti.segna_invitato(username, invito)


def _annulla_iscrizione(username: str) -> None:
    """L'email per confermare non e' partita: dell'account appena nato non resta niente, nemmeno la riga con i dispositivi e l'ora."""
    users.elimina_utente(username)
    preferenze.elimina_tutto(username)


def _segna_da_configurare(username: str, request: Request | None = None) -> None:
    """Account appena nato: alla prima apertura parte la configurazione guidata. Si segna anche
    quando ha accettato termini e informativa (alla registrazione), con la versione dei testi."""
    da = dispositivi.nome_da_user_agent(request.headers.get("user-agent", "")) if request else ""

    def segna(d: dict) -> None:
        d["_da_configurare"] = True
        d["_iscritto_da"] = da  # lo si dice a chi apre il link dell'email da un'altra parte: «sei stato tu?»
        d["_termini_accettati"] = {"quando": datetime.now(timezone.utc).isoformat(), "versione": VERSIONE_LEGALE}
    preferenze.aggiorna_interni(username, segna)


async def _manda_o_rimetti(username: str, prima: dict, token: str, invio, segno: str) -> None:
    """Manda l'email con un link nuovo. Se non parte torna a valere quello di prima (la persona ha solo lui) e si puo' riprovare subito.
    Se non si sa (il servizio non ha risposto in tempo) resta il nuovo: puo' essere arrivato."""
    try:
        await invio
    except email_sender.EmailError as exc:
        if not getattr(exc, "forse", False):
            _ULTIMO_INVIO.pop(segno, None)
            with contextlib.suppress(Exception):
                await asyncio.to_thread(users.rimetti_link, username, prima, token)
        raise


async def _manda_conferma(request: Request, username: str, email: str, cambio: bool = False) -> None:
    """Crea il link e lo manda. Solleva email_sender.EmailError se l'email non parte: il link di prima vale ancora."""
    with email_limiti.posto("codice" if cambio else "iscrizione", email, username if cambio else _indirizzo_client(request)):
        prima = await asyncio.to_thread(users.link_di, username, *users.LINK_CONFERMA)
        token = await asyncio.to_thread(users.nuova_conferma, username, email if cambio else None)
        link = f"{accesso_esterno.indirizzo_base(request)}/conferma/{token}"
        _ULTIMO_INVIO[email.lower()] = time.time()
        await _manda_o_rimetti(username, prima, token, email_sender.invia_email_conferma(email, link, cambio=cambio), email.lower())


async def _manda_link_password(request: Request, username: str, email: str) -> None:
    """Il link «scegli la password». Solleva email_sender.EmailError come _manda_conferma. A chi non ha mai confermato l'email non si
    parla di una password da reimpostare: lo stesso link conferma l'email e finisce l'iscrizione."""
    with email_limiti.posto("password", email, _indirizzo_client(request), suo=sono_io.noto(request, username)):
        _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
        prima = await asyncio.to_thread(users.link_di, username, *users.LINK_PASSWORD)
        confermata = await asyncio.to_thread(_confermata, username)
        token = await asyncio.to_thread(users.genera_reset, username)
        link = f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}"
        if confermata:
            invio = email_sender.invia_email_reset(email, link)
        else:
            invio = email_sender.invia_avviso(
                email, "Conferma la tua email e scegli la password", "Manca solo un passo",
                "Con questo link confermi che l'email è tua e scegli la password per entrare in Jack. Vale un'ora.",
                link=link, testo_link="Scegli la password",
                nota="Se non hai creato tu l'account, ignora questo messaggio: senza conferma non si attiva.")
        await _manda_o_rimetti(username, prima, token, invio, "reset:" + email.lower())


@router.get("/", response_class=HTMLResponse)
def index(request: Request, modo: str = "", errore: str = "", ok: str = ""):
    # Chi ha gia' scritto la password ritrova la pagina del codice anche riaprendo Jack: sul telefono si passa all'app dei codici, e tornando
    # la pagina puo' essere ripartita da capo. «Torna all'accesso» (modo=accedi) lascia perdere.
    meta = bool(request.cookies.get(_ATTESA_CODICE)) and modo in ("", "codice") and not (errore or ok) and bool(_in_attesa(request, _ATTESA_CODICE))
    if _require_user(request) and not (meta and modo):  # con modo: sta entrando un altro, al posto di chi c'e' in questo browser
        return RedirectResponse("/chat")
    lascia = modo == "accedi" and request.cookies.get(_ATTESA_CODICE)
    modo = "codice" if meta else modo if modo == "registrati" else "accedi"
    if errore == "non-ancora" and porta.chiusa():  # rifiutato tornando da Google o da Apple
        modo = "chiuso"
    resp = _pagina_accesso(modo, _MESSAGGI_ACCESSO.get(errore, ""), ok=_AVVISI_OK.get(ok, ""))
    if lascia:
        resp.delete_cookie(_ATTESA_CODICE)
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
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    if _da_un_altro_sito(request):
        return RedirectResponse("/", status_code=303)
    try:
        return await _login(request, username, password)
    except Exception as exc:  # noqa: BLE001 - il database non risponde: una frase chiara, non la pagina bianca d'errore
        print(f"[accesso] login non riuscito per un errore del server: {exc!r}", flush=True)
        return _pagina_accesso("accedi", "Jack ha un problema momentaneo: riprova tra un minuto.", username.strip(), stato=503)


def _codice_di_accesso(user: str, codice: str) -> tuple[bool | None, int]:
    """Il secondo passaggio, quando si entra: (giusto, secondi di pausa). Gli errori si contano per account, da qualunque rete
    arrivino: contati solo per rete, chi aveva la password provava cinque codici da ognuna, finche' non lo trovava. Qui
    arriva solo chi ha gia' passato il primo passaggio: un estraneo non puo' chiudere fuori nessuno. In un thread."""
    if not due_passaggi.attivo(user):
        return None, 0  # spenti in questi minuti: si ricomincia dalla password, coi controlli di chi entra solo con quella
    return _prova_limitata(f"2fa-entra:{user}", lambda: due_passaggi.verifica(user, codice))


def _avvisa_codici(request: Request, user: str) -> None:
    """Dopo un codice sbagliato: se e' il quinto (la pausa parte adesso) lo si dice al padrone. Qualcuno ha la sua password."""
    if _pin_in_pausa(f"2fa-entra:{user}"):
        conferme.avvisa(user, "codici-sbagliati", accesso_esterno.indirizzo_base(request))


async def _login(request: Request, username: str, password: str):
    # Le letture del database e il controllo della password (lento apposta) vanno in un thread: fatte qui dentro
    # fermavano per un attimo tutto Jack, comprese le risposte che stavano arrivando agli altri.
    ip = _indirizzo_client(request)
    scritto = username.strip()
    if _fila_piena(ip):
        return _pagina_accesso("accedi", troppi(0), scritto, stato=429)
    async with _uno_alla_volta(ip):
        attesa = auth.rete_bloccata(ip)  # rete gia' ferma: si risponde senza nemmeno cercare l'account
        if not attesa:
            username = await asyncio.to_thread(_nome_da_campo, scritto)
            attesa = auth.secondi_di_blocco(ip, username)
        if attesa:
            return _pagina_accesso("accedi", troppi(attesa), scritto, stato=429)
        try:
            await asyncio.to_thread(auth.verifica_login, username, password)
        except auth.LoginError as exc:
            auth.registra_fallimento(ip, username)
            messaggio = "Email o password sbagliate." if str(exc) == "Credenziali non valide." else str(exc)
            return _pagina_accesso("accedi", messaggio, scritto, stato=401)
        if not await asyncio.to_thread(porta.puo_entrare, username):
            return _non_ancora()
        profilo = await asyncio.to_thread(users.ottieni_utente, username) or {}
        confermata = users.email_confermata(profilo)
        # Password giusta e due passaggi accesi: il codice ha la sua pagina. Se e' sbagliato o scaduto se ne scrive un altro li', senza rimettere la
        # password (24/12/2026). Gli errori contati finora restano: si azzerano solo entrando.
        if confermata and await asyncio.to_thread(due_passaggi.attivo, username):
            return _aspetta(RedirectResponse("/?modo=codice", status_code=303), _ATTESA_CODICE, username)
        auth.azzera_fallimenti(ip, username)
    if not confermata:
        # Password giusta ma email mai confermata: niente accesso, solo il link (nuovo se serve).
        email, errore = profilo.get("email") or "", ""
        if email and time.time() - _ULTIMO_INVIO.get(email.lower(), 0) > 60:
            try:
                await _manda_conferma(request, username, email)
            except email_sender.EmailError as exc:
                print(f"[email] link di conferma non inviato: {exc}", flush=True)
                errore = "Adesso non riusciamo a mandarti un link nuovo. Se hai già la nostra email usa quel link, se no riprova più tardi."
        return _aspetta(_pagina_accesso("confermare", errore, email, stato=403), _ISCRITTO, username)
    nuovo = await asyncio.to_thread(sono_io.mai_visto, request, username)
    _avvisa_accesso(request, username)
    return _entra(username, nuovo=nuovo)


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
    if _da_un_altro_sito(request):
        return RedirectResponse("/?modo=registrati", status_code=303)
    if porta.chiusa():
        return _non_ancora()
    email = email.strip().lower()
    if not accetto:
        return _pagina_accesso("registrati", "Per creare l'account devi avere almeno 14 anni e accettare termini e "
                                             "informativa privacy.", email, stato=400)
    ip = _indirizzo_client(request)
    adesso = time.time()
    recenti = tentativi.recenti(_REGISTRAZIONI, ip, 3600)
    invitato = len(recenti) >= ISCRIZIONI_PER_RETE and await _invitato_in_un_team(ip, email)
    if len(recenti) >= ISCRIZIONI_PER_RETE and not invitato:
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
                return _pagina_accesso("inviata-password", email=email)
            try:
                await _manda_link_password(request, esistente["username"], email)
            except email_sender.EmailError:
                return _pagina_accesso("registrati", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                                       email, stato=503)
            return _pagina_accesso("inviata-password", email=email)
        return _pagina_accesso("accedi", "Esiste già un account con questa email: accedi.", email, stato=409)
    # Finiti i posti (posti.py) si entra in lista. Chi e' invitato in un Team entra lo stesso.
    if not invitato and not await asyncio.to_thread(posti.puo_entrare, email):
        if await asyncio.to_thread(posti.metti_in_lista, email):
            return _pagina_accesso("in-lista", email=email)
        return _pagina_accesso("registrati", _MESSAGGI_ACCESSO["posti-finiti"], email, stato=503)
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
        await asyncio.to_thread(_segna_invito, nome, request)
        return _entra(nome, await asyncio.to_thread(_nato_adesso, nome))
    try:
        # Il posto per l'email si prende prima di creare l'account. Gli invitati di un Team, dallo stesso ufficio, sono tanti insieme.
        with email_limiti.posto("iscrizione", email, "" if invitato else ip):
            nome = await asyncio.to_thread(users.registra_con_nome_libero, email, password, False)
            await asyncio.to_thread(_nato_adesso, nome)
            await asyncio.to_thread(_segna_da_configurare, nome, request)
            try:
                await _manda_conferma(request, nome, email)
            except email_sender.EmailError:
                await asyncio.to_thread(_annulla_iscrizione, nome)
                raise
    except users.EmailGiaUsata:
        return _pagina_accesso("accedi", "Esiste già un account con questa email: accedi.", email, stato=409)
    except email_sender.EmailError as exc:
        if isinstance(exc, email_sender.TroppeEmail) and not exc.di_tutti:
            return _pagina_accesso("registrati", "Troppe registrazioni da questa rete: riprova tra un'ora.", email, stato=429)
        return _pagina_accesso("registrati", "Non riesco a mandare l'email in questo momento: riprova tra poco.",
                               email, stato=503)
    await asyncio.to_thread(_segna_invito, nome, request)
    await asyncio.to_thread(posti.togli, email)
    return _aspetta(_pagina_accesso("inviata", email=email), _ISCRITTO, nome)


def _confermata(username: str) -> bool:
    utente = users.ottieni_utente(username) if username else None
    return bool(utente) and users.email_confermata(utente)


def _pronta(username: str) -> bool:
    """Chi si e' iscritto da qui puo' entrare: l'email e' confermata, e l'account ha ancora la password scelta all'iscrizione. Se non ce
    l'ha, l'ha preso con Google o Apple chi ha davvero quell'email (accesso_esterno._unisci), e l'iscrizione era di un altro."""
    utente = users.ottieni_utente(username) if username else None
    return bool(utente) and users.email_confermata(utente) and users.ha_password(utente)


@router.get("/conferma/pronta")
async def conferma_pronta(request: Request):
    """La pagina «Controlla la tua email» lo chiede ogni tanto: appena il link viene aperto, anche da un altro telefono, chi
    si e' iscritto qui entra da solo."""
    username = await asyncio.to_thread(_in_attesa, request, _ISCRITTO)
    return {"aspetta": bool(username), "pronta": await asyncio.to_thread(_pronta, username)}


@router.get("/conferma")
async def conferma_entra(request: Request):
    """Email confermata da un'altra parte: il browser da cui e' nato l'account entra."""
    username = await asyncio.to_thread(_in_attesa, request, _ISCRITTO)
    if not await asyncio.to_thread(_pronta, username):
        return RedirectResponse("/", status_code=303)
    resp = await asyncio.to_thread(_entra_o_codice, username)
    resp.delete_cookie(_ISCRITTO)
    return resp


async def _conferma_adesso(request: Request, token: str, qui: str, dentro: str | None) -> Response:
    cambio = await asyncio.to_thread(users.cambio_in_attesa, token)  # (vecchia, nuova) se e' un cambio di email
    username, esito = await asyncio.to_thread(users.consuma_conferma, token)
    if not username:
        return RedirectResponse(f"/?errore={esito}", status_code=303)
    if cambio:
        if cambio[0] and cambio[0].lower() != cambio[1].lower():
            conferme.avvisa(username, "email-cambiata", accesso_esterno.indirizzo_base(request), dettaglio=cambio[1], a=cambio[0])
        # Il link del cambio conferma l'indirizzo e basta: se l'email nuova era scritta male, chi la riceve non deve
        # entrare nell'account. Chi era gia' dentro resta dentro; gli altri accedono come sempre.
        return RedirectResponse("/chat" if dentro == username else "/?ok=email-cambiata", status_code=303)
    if qui != username:
        return RedirectResponse("/chat" if dentro == username else "/?ok=email-confermata", status_code=303)
    resp = await asyncio.to_thread(_entra_o_codice, username)
    resp.delete_cookie(_ISCRITTO)
    return resp


@router.get("/conferma/{token}")
async def conferma_email(request: Request, token: str):
    """Il link dell'email. Dal browser dell'iscrizione si entra subito. Da un'altra parte (un altro dispositivo, o la persona a
    cui qualcuno ha rubato l'indirizzo) prima si chiede «sei stato tu?», e non si entra: la password di quell'account la sa
    chi l'ha creato, e chi ci entrava col link lasciava leggere tutto a lui."""
    username, email_nuova = await asyncio.to_thread(users.conferma_di, token)
    if not username:
        return RedirectResponse("/?errore=link-scaduto", status_code=303)
    qui, dentro = await asyncio.to_thread(lambda: (_in_attesa(request, _ISCRITTO), _require_user(request)))
    if username in (qui, dentro):
        return await _conferma_adesso(request, token, qui, dentro)
    if email_nuova:
        return _pagina_accesso("sei-tu-cambio", email=email_nuova, token=token)
    profilo, interni = await asyncio.to_thread(lambda: (users.ottieni_utente(username) or {}, preferenze.interni(username)))
    quando = str((interni.get("_termini_accettati") or {}).get("quando") or "")
    da = [str(interni.get("_iscritto_da") or "")]
    with contextlib.suppress(ValueError):
        da.append(conferme.quando(datetime.fromisoformat(quando)))
    return _pagina_accesso("sei-tu", email=profilo.get("email") or "", token=token, da=" · ".join(x for x in da if x))


@router.post("/conferma/{token}/scelta")
async def conferma_scelta(request: Request, token: str, scelta: str = Form("")):
    """La risposta a «sei stato tu?»."""
    username, email_nuova = await asyncio.to_thread(users.conferma_di, token)
    if not username or _da_un_altro_sito(request):
        return RedirectResponse("/?errore=link-scaduto", status_code=303)
    if scelta == "si":
        return await _conferma_adesso(request, token, "", await asyncio.to_thread(_require_user, request))
    if email_nuova:
        await asyncio.to_thread(users.lascia_conferma, username)
        return RedirectResponse("/?ok=email-rifiutata", status_code=303)
    # Un account mai confermato: non ci e' mai entrato nessuno, dentro non c'e' niente da perdere.
    if not await asyncio.to_thread(_confermata, username):
        await asyncio.to_thread(users.elimina_utente, username)
        await asyncio.to_thread(preferenze.elimina_tutto, username)
    return RedirectResponse("/?ok=non-confermata", status_code=303)


@router.get("/sono-io/{gettone}")
async def sono_io_pagina(gettone: str):
    """Il link dell'email «Sei tu?». Aprirlo non basta: c'e' chi apre i link da solo (gli antivirus della posta). Decide il pulsante."""
    username, _sid, browser = sono_io.leggi(gettone)
    if not username:
        return RedirectResponse("/?errore=link-scaduto", status_code=303)
    return _pagina_accesso("sei-tu-pc", token=gettone, da=browser)


@router.post("/sono-io/{gettone}")
async def sono_io_risposta(request: Request, gettone: str, scelta: str = Form("")):
    username, sid, _browser = sono_io.leggi(gettone)
    if not username or _da_un_altro_sito(request):
        return RedirectResponse("/?errore=link-scaduto", status_code=303)
    await asyncio.to_thread(sono_io.rispondi, username, sid, scelta == "si")
    if scelta != "si":
        diretta.stacca(username)
    return _pagina_accesso("sei-tu-pc-si" if scelta == "si" else "sei-tu-pc-no")


@router.post("/conferma/rimanda")
async def conferma_rimanda(request: Request, email: str = Form("")):
    """Stessa risposta in ogni caso: non dice chi ha un account."""
    email = email.strip().lower()
    utente = await asyncio.to_thread(users.trova_da_email, email) if users.email_valida(email) else None
    if utente and not users.email_confermata(utente) and time.time() - _ULTIMO_INVIO.get(email, 0) > 60:
        try:
            await _manda_conferma(request, utente["username"], email)
        except email_sender.EmailError as exc:
            _ULTIMO_INVIO[email] = time.time()  # qui non serve una password: un tentativo al minuto anche quando non parte
            print(f"[email] link di conferma non inviato: {exc}", flush=True)
    return _pagina_accesso("inviata", email=email, ok="Se l'account aspetta la conferma, il link è nella tua email. Ne puoi chiedere un altro tra un minuto.")


# ---- Accesso con Google/Apple dall'app Android. Google non permette l'accesso dentro le app (WebView): la pagina si
# apre in Chrome e l'accesso restava li', non nell'app. Ora l'app crea un segreto (resta nell'app) e ne manda
# l'impronta; alla fine Chrome riapre l'app con un codice usa e getta, che vale solo insieme al segreto: un'altra app
# che intercettasse il codice non potrebbe usarlo.
_ENTRA_APP: dict[str, dict] = {}   # codice -> {utente, impronta, nuovo, scade}
VALIDITA_ENTRA_APP = 180           # secondi
_IMPRONTA = re.compile(r"^[A-Za-z0-9_-]{43}$")  # SHA-256 in base64url senza «=»


def _impronta(segreto: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(segreto.encode()).digest()).decode().rstrip("=")


def _pagina_torna_app(codice: str, dal_negozio: bool = False) -> HTMLResponse:
    from urllib.parse import quote
    apri = (f"intent://entra?entra={codice}#Intent;scheme={play_store.schema(dal_negozio)};"
            f"S.browser_fallback_url={quote(config.SITE_URL + '/', safe='')};end")
    return pagina_piccola("Ci sei quasi", '<p class="a-sotto">Torna nell\'app di Jack per entrare.</p>'
                          f'<a class="a-primario" id="torna" href="{html.escape(apri, quote=True)}">Apri Jack</a>'
                          '<p class="a-nota">Il collegamento vale 3 minuti. Se non hai chiesto tu di entrare in Jack, chiudi questa pagina.</p>'
                          '<script src="/static/torna.js"></script>')


@router.get("/auth/app-entra")
async def accesso_dall_app(request: Request, c: str = "", v: str = ""):
    """Nell'app: il codice tornato da Chrome piu' il segreto che l'app aveva tenuto -> si entra nell'app."""
    voce = _ENTRA_APP.pop(c, None) if c else None
    if not voce or voce["scade"] < time.time() or not v or not secrets.compare_digest(_impronta(v), voce["impronta"]):
        return RedirectResponse("/?errore=non-riuscito", status_code=303)
    # E il numero dell'accesso, rimasto nell'app quando e' partito: con un link gia' fatto (codice e segreto di un altro) si
    # finiva nell'account di chi l'aveva mandato.
    numero = request.cookies.get(accesso_esterno.COOKIE_STATO, "")
    if not numero or not secrets.compare_digest(numero.encode(), voce["numero"].encode()):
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
    conferme.avvisa(utente, "collegato", accesso_esterno.indirizzo_base(request), dettaglio=fornitore.capitalize())
    return RedirectResponse(f"/chat?account={fornitore}-collegato", status_code=303)


@router.post("/api/collega-accesso")
async def api_collega_accesso(request: Request):
    """«Collega Google» (o Apple) nelle Impostazioni: prima la password. Risponde con l'indirizzo da aprire."""
    sessione = await asyncio.to_thread(auth.get_session, request) or {}
    user = sessione.get("u")
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    fornitore = str(body.get("fornitore") or "")
    if fornitore not in ("google", "apple") or not accesso_esterno.attivo(fornitore):
        return JSONResponse({"error": "Questo accesso non è ancora attivo."}, status_code=400)
    errore = await asyncio.to_thread(_controlla_password, user, str(body.get("password") or ""), request)
    if errore:
        return errore
    if no := await sono_io.manca():  # da li' in poi si entrerebbe senza la password
        return JSONResponse({"error": no}, status_code=403)
    return {"vai": f"/auth/{fornitore}?collega={accesso_esterno.biglietto_collega(user, str(sessione.get('s') or ''), fornitore)}"}


@router.get("/auth/{fornitore}")
def accesso_esterno_inizio(request: Request, fornitore: str, collega: str = "", app: str = "", dal: str = ""):
    if fornitore not in ("google", "apple"):
        return JSONResponse({"error": "Non trovato"}, status_code=404)
    sessione = (auth.get_session(request) or {}) if collega else {}
    utente = sessione.get("u")
    if not accesso_esterno.attivo(fornitore):
        return RedirectResponse("/chat?account=non-attivo" if utente else f"/?errore=non-attivo-{fornitore}", status_code=303)
    if collega and not accesso_esterno.puo_collegare(collega, utente or "", str(sessione.get("s") or ""), fornitore):
        return RedirectResponse("/chat?account=non-riuscito" if utente else "/?errore=scaduto", status_code=303)
    app = app if (not utente and _IMPRONTA.match(app or "")) else ""
    stato, numero = accesso_esterno.nuovo_stato(fornitore, utente or "", app, negozio=dal == "negozio")
    resp = RedirectResponse(accesso_esterno.indirizzo_autorizzazione(request, fornitore, stato), status_code=303)
    # SameSite=None: Apple rimanda indietro con un POST da un altro sito, e il cookie deve arrivare.
    # Nell'app Android serve ancora alla fine, quando ci si torna col codice (accesso_dall_app).
    resp.set_cookie(accesso_esterno.COOKIE_STATO, numero, httponly=True, secure=True, samesite="none",
                    max_age=accesso_esterno.VALIDITA_STATO + (VALIDITA_ENTRA_APP if app else 0))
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
        base = accesso_esterno.indirizzo_base(request)
        if collega:
            await asyncio.to_thread(accesso_esterno.collega_a, collega, fornitore, sub)
            conferme.avvisa(collega, "collegato", base, dettaglio=fornitore.capitalize())
            resp = RedirectResponse(f"/chat?account={fornitore}-collegato", status_code=303)
            resp.delete_cookie(accesso_esterno.COOKIE_STATO)
            return resp
        appena: list[str] = []
        username, nuovo = await asyncio.to_thread(accesso_esterno.account_per, fornitore, sub, email, appena.append)
        for nome in appena:  # un account che c'era gia': da adesso ci si entra anche cosi'
            conferme.avvisa(nome, "collegato", base, dettaglio=fornitore.capitalize())
        sid_nuovo = None
        if nuovo:
            sid_nuovo = await asyncio.to_thread(_nato_adesso, username)
            await asyncio.to_thread(_segna_da_configurare, username, request)
            await asyncio.to_thread(_segna_invito, username, request)
        elif not await asyncio.to_thread(due_passaggi.attivo, username):  # con i due passaggi l'avviso parte dopo il codice
            _avvisa_accesso(request, username)
        impronta_app = accesso_esterno.app_dello_stato(stato)
        if impronta_app:  # partito dall'app Android: si entra nell'app, non in Chrome
            for vecchio in [k for k, v in _ENTRA_APP.items() if v["scade"] < time.time()]:
                _ENTRA_APP.pop(vecchio, None)
            codice_app = secrets.token_urlsafe(24)
            _ENTRA_APP[codice_app] = {"utente": username, "impronta": impronta_app, "nuovo": nuovo, "sid": sid_nuovo,
                                      "numero": accesso_esterno.app_dello_stato(stato, "n"), "scade": time.time() + VALIDITA_ENTRA_APP}
            return _pagina_torna_app(codice_app, bool(accesso_esterno.app_dello_stato(stato, "s")))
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
async def login_codice(request: Request, codice: str = Form(""), riserva: str = Form("")):
    username = "" if _da_un_altro_sito(request) else await asyncio.to_thread(_in_attesa, request, _ATTESA_CODICE)
    if not username:
        return RedirectResponse("/?errore=codice-scaduto", status_code=303)
    if not codice.strip():
        return RedirectResponse("/?modo=codice", status_code=303)
    modo = "riserva" if riserva else "codice"  # si resta dov'era: li' se ne scrive un altro
    ip = _indirizzo_client(request)
    if _fila_piena(ip):
        return _pagina_accesso(modo, troppi(0), stato=429)
    async with _uno_alla_volta(ip):  # come al login: il controllo (in un thread) e il conto degli errori, uno alla volta
        attesa = auth.secondi_di_blocco(ip, username)
        giusto = False
        if not attesa:
            giusto, attesa = await asyncio.to_thread(_codice_di_accesso, username, codice)
        if attesa:
            return _pagina_accesso(modo, troppi(attesa), stato=429)
        if giusto is None:
            resp = RedirectResponse("/?errore=codice-scaduto", status_code=303)
            resp.delete_cookie(_ATTESA_CODICE)
            return resp
        if not giusto:
            auth.registra_fallimento(ip, username)
            _avvisa_codici(request, username)
            return _pagina_accesso(modo, "Codice di riserva sbagliato o già usato." if riserva
                                   else "Codice sbagliato, scaduto o già usato: scrivi quello nuovo.", stato=401)
        auth.azzera_fallimenti(ip, username)
    _avvisa_accesso(request, username)
    return _entra(username)


@router.get("/logout")
def logout(request: Request):
    # Solo dalle pagine di Jack (o scritto a mano): un altro sito non puo' far uscire chi lo visita. E solo aprendo la pagina
    # davvero: un'immagine o un riquadro che puntano qui non bastano.
    if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none") \
            or request.headers.get("sec-fetch-dest", "document") != "document":
        return RedirectResponse("/chat", status_code=303)
    _esce(auth.get_session(request) or {})
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(auth.COOKIE_NAME)
    resp.delete_cookie(auth.PIN_COOKIE)  # le chat col PIN si richiudono: chi entra dopo non le vede aperte
    _senza_passaggi(resp)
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
    r'[ \t]*<script src="/static/(?:apertura|riassunto|fianco|schermo|app-nuova|configurazione|impostazioni|puntini-voce|voce|quotidiano|novita|uso|'
    r'lavori)\.js[^"]*"[^>]*></script>\r?\n?')
_RE_SOLO_CODE = re.compile(r'[ \t]*<script src="/static/(?:editor|code)\.js[^"]*"[^>]*></script>\r?\n?')
_RE_SCRIPT_CODE = re.compile(r'[ \t]*<script src="/static/(?:editor|code|pannello-browser|jackcode)\.js[^"]*"[^>]*></script>\r?\n?')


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
        nuovo = sono_io.aspetta(sessione)
        risposta.set_cookie(auth.COOKIE_NAME, auth.create_session_token(sessione["u"], sessione.get("s"), sessione.get("e") or 0, nuovo),
                            max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
        if not nuovo:
            sono_io.ricorda(request, risposta, sessione["u"])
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
    await asyncio.to_thread(protezione.password_nuova, user)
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
            return JSONResponse({"error": troppi(attesa)}, status_code=429)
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
    202 {"serve_codice"} quando il codice e' appena partito, 400 se e' sbagliato. Senza un'email il codice non c'e', e allora un dispositivo
    mai visto resta da confermare (sono_io.py)."""
    if not await asyncio.to_thread(conferme.serve, user):
        no = await sono_io.manca()
        return JSONResponse({"error": no}, status_code=403) if no else None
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
    except email_sender.TroppeEmail as exc:  # l'ultimo codice mandato vale ancora, se non sono passati dieci minuti
        return JSONResponse({"error": troppi(exc.tra), "serve_codice": True}, status_code=429)
    except email_sender.EmailError:
        return JSONResponse({"error": "Non riesco a mandarti il codice in questo momento: riprova tra poco."}, status_code=503)
    # Scritte per intero dentro la risposta: cosi' scripts/estrai_frasi.py le trova, e si leggono in tutte le lingue.
    if codice:
        return JSONResponse({"serve_codice": True, "messaggio": f"Il codice era scaduto. Te ne abbiamo mandato un altro a {dove}: scrivilo qui sotto. Vale {conferme.VALIDO_MINUTI} minuti."}, status_code=202)
    return JSONResponse({"serve_codice": True, "messaggio": f"Ti abbiamo mandato un codice a {dove}: scrivilo qui sotto per confermare. Vale {conferme.VALIDO_MINUTI} minuti."}, status_code=202)


async def _resta_solo_questo(user: str, sid: str | None = None) -> tuple[int, str]:
    """Password cambiata (o «esci da tutti»): gli altri devono rientrare. (quanti erano, identificativo nuovo di questo
    dispositivo). Non basta togliere quelli dell'elenco: chi e' entrato senza comparirci restava dentro. E nemmeno salvare
    questo dispositivo com'e' (sid): chi ha copiato il suo cookie e' «questo dispositivo» anche lui. Si chiude tutto quello
    che c'era fino a adesso, Alexa e le pagine aperte comprese, e chi ha fatto l'operazione riceve un accesso nuovo
    (vedi _cookie_nuovo). I PC collegati li chiude chi chiama."""
    nuovo = dispositivi.nuovo_id()
    altri = await asyncio.to_thread(dispositivi.chiudi_tutte, user, nuovo, sid)
    altri += await asyncio.to_thread(alexa.scollega, user)
    diretta.stacca(user, tra=2)
    return altri, nuovo


async def _password_nuova(user: str, sid: str | None = None) -> tuple[int, str]:
    """Dopo aver salvato una password nuova: fuori tutti, PC compresi, e via le pause per i troppi errori: chi sbagliava
    aveva la password di prima, e il padrone non deve aspettare per colpa sua."""
    for chiave in (f"2fa-entra:{user}", f"2fa:{user}", f"pw:{user}"):
        _TENTATIVI_PIN.pop(chiave, None)
    await asyncio.to_thread(protezione.password_nuova, user)
    scollegati, nuovo = await _resta_solo_questo(user, sid)
    return scollegati + await collegamento_pc.password_cambiata(user), nuovo


def _cookie_nuovo(resp, user: str, sid: str, entrato: float | None = None):
    """L'accesso nuovo del dispositivo che ha chiuso gli altri. entrato: quando era entrato davvero, se adesso non ha riscritto
    la password (auth.entrato_da_poco)."""
    resp.set_cookie(auth.COOKIE_NAME, auth.create_session_token(user, sid, entrato), max_age=auth.COOKIE_MAX_AGE,
                    httponly=True, samesite="lax")
    return resp


@router.get("/api/due-passaggi")
def api_due_passaggi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"attivo": due_passaggi.attivo(user), "riserve": due_passaggi.riserve(user)}


def _controlla_codice(user: str, codice: str) -> JSONResponse | None:
    """None se il codice dei due passaggi e' giusto, altrimenti la risposta d'errore. Come per PIN e password: dopo 5 codici
    sbagliati una pausa, se no si provano tutti. Da chiamare in un thread."""
    riuscita, attesa = _prova_limitata(f"2fa:{user}", lambda: due_passaggi.verifica(user, codice))
    if attesa:
        return JSONResponse({"error": troppi(attesa)}, status_code=429)
    if not riuscita:
        return JSONResponse({"error": "Codice sbagliato o già usato."}, status_code=400)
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
    if azione not in ("inizia", "spegni", "riserve"):
        return JSONResponse({"error": "azione sconosciuta"}, status_code=404)
    errore = await asyncio.to_thread(_controlla_password, user, str(body.get("password") or ""), request)
    if errore:
        return errore
    if azione == "inizia":
        if await asyncio.to_thread(due_passaggi.attivo, user):
            return JSONResponse({"error": "È già acceso."}, status_code=400)
        if no := await sono_io.manca():  # chiuderebbe fuori il padrone
            return JSONResponse({"error": no}, status_code=403)
        segreto, link = await asyncio.to_thread(due_passaggi.inizia, user, str((auth.get_session(request) or {}).get("s") or ""))
        return {"segreto": segreto, "link": link, "qr": await asyncio.to_thread(due_passaggi.quadrato, link)}
    errore = await asyncio.to_thread(_controlla_codice, user, codice)
    if errore:
        return errore
    if azione == "riserve":
        recuperi = await asyncio.to_thread(due_passaggi.rifai_riserve, user)
        if recuperi is None:
            return JSONResponse({"error": "La verifica in due passaggi è spenta."}, status_code=400)
        conferme.avvisa(user, "riserve-nuove", accesso_esterno.indirizzo_base(request))
        return {"ok": True, "recuperi": recuperi}
    await asyncio.to_thread(due_passaggi.spegni, user)
    conferme.avvisa(user, "due-passaggi-spento", accesso_esterno.indirizzo_base(request))
    return {"ok": True}


@router.post("/api/protezione/dopo")
def api_protezione_dopo(request: Request):
    """«Più tardi» nella guida che protegge l'account (protezione.py). Da un dispositivo ancora da confermare vale solo per quella volta: la
    guida deve comparire al padrone, sui suoi."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not sono_io.aspetta(auth.get_session(request)):
        protezione.rimanda(user)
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
    scollegati, sid = await _password_nuova(user, sessione.get("s"))
    conferme.avvisa(user, "password", accesso_esterno.indirizzo_base(request))
    return _cookie_nuovo(JSONResponse({"ok": True, "scollegati": scollegati}), user, sid)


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
        with email_limiti.posto("comodo", email, user):
            await email_sender.invia_email_prova(email)
    except email_sender.EmailError as exc:
        print(f"[email] prova non inviata: {exc}", flush=True)  # i dettagli del fornitore solo nei log
        amministratore = piani.amministratore(user, profilo)  # col profilo gia' letto: niente altra lettura qui nel ciclo
        return JSONResponse({"error": "L'email non è partita: riprova tra qualche minuto." + (f" Dettagli: {exc}" if amministratore else "")},
                            status_code=503)
    return {"ok": True, "messaggio": f"Email di prova inviata a {email}: controlla anche lo spam."}


# impronta dell'indirizzo -> orari delle richieste dell'ultima ora
_INVII_RESET = tentativi.Registro("reset", tenuta=3600)


def _troppi_reset(request: Request) -> bool:
    """Password dimenticata: al massimo 10 richieste all'ora da una rete. Un limite anche per tutti insieme (c'era, 60 all'ora) lo poteva
    finire uno solo, con indirizzi inventati, e da li' nessuno ritrovava piu' la password: le email le conta gia' email_limiti."""
    rete = _indirizzo_client(request)
    troppi = len(tentativi.recenti(_INVII_RESET, rete, 3600)) >= 10
    if not troppi:
        tentativi.aggiungi(_INVII_RESET, rete)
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
        try:
            await _manda_link_password(request, utente["username"], email)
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
        try:
            await _manda_link_password(request, utente["username"], email)
        except email_sender.EmailError as exc:  # niente dettagli tecnici e niente differenze con chi non c'e'
            print(f"[email] link per la password non inviato: {exc}", flush=True)
    return {"ok": True, "messaggio": messaggio_generico}


@router.get("/reset-password/{token}", response_class=HTMLResponse)
def pagina_reset_password(token: str):
    return _pagina_accesso("nuova-password", token=token)


@router.post("/reset-password/{token}", response_class=HTMLResponse)
async def reset_password_modulo(request: Request, token: str, password: str = Form("")):
    if _da_un_altro_sito(request):
        return RedirectResponse(f"/reset-password/{token}", status_code=303)
    if len(password) < MINIMO_PASSWORD or len(password) > 200:
        return _pagina_accesso("nuova-password", "La password deve avere da 8 a 200 caratteri.", token=token, stato=400)
    username = await asyncio.to_thread(users.consuma_reset, token)
    if not username:
        return _pagina_accesso("dimenticata", "Il link non è più valido: chiedine uno nuovo.", stato=404)
    if users.e_bloccato(await asyncio.to_thread(users.ottieni_utente, username) or {}):  # sospeso: il link non lo fa rientrare
        return RedirectResponse("/?errore=sospeso", status_code=303)
    await asyncio.to_thread(users.imposta_password, username, password)
    await asyncio.to_thread(users.segna_email_confermata, username)  # il link e' arrivato a quell'email: e' sua
    _, sid = await _password_nuova(username)  # chi conosceva la vecchia password resta fuori
    conferme.avvisa(username, "password", accesso_esterno.indirizzo_base(request))
    if await asyncio.to_thread(due_passaggi.attivo, username):
        return RedirectResponse("/?ok=password-cambiata", status_code=303)
    return _entra(username, sid)


@router.post("/api/reset-password")
async def api_reset_password(request: Request):
    if _da_un_altro_sito(request):
        return JSONResponse({"error": "link non valido o scaduto: richiedine uno nuovo"}, status_code=403)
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
    _, sid = await _password_nuova(username)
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


# Frasi intere: con «riprova {}», nelle altre lingue «tra 3 minuti» restava in italiano (static/lingua.js).
_TROPPI = ("Troppi tentativi: riprova tra un minuto.", "Troppi tentativi: riprova tra {} minuti.", "Troppi tentativi: riprova tra {} ore.")


def troppi(secondi: int) -> str:
    """Che cosa si legge dopo troppe password, codici o PIN sbagliati, e fra quanto si puo' riprovare."""
    minuti = int(secondi) // 60 + 1
    if secondi >= 5400:
        return _TROPPI[2].format(round(secondi / 3600))
    return _TROPPI[1].format(minuti) if minuti > 1 else _TROPPI[0]
