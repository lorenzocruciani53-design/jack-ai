"""Accesso con Google e con Apple (OAuth 2 / OpenID Connect, flusso "authorization code").

Come funziona:
1. /auth/<fornitore> manda la persona alla pagina di Google o di Apple, con uno "stato"
   firmato e un cookie con lo stesso numero a caso: al ritorno si controlla che coincidano,
   cosi' nessun sito esterno puo' farti entrare nell'account di qualcun altro.
2. Google o Apple rimandano a /auth/<fornitore>/callback con un codice; Jack lo scambia
   (dal server, con la sua chiave segreta) con un "id_token" che contiene l'identificativo
   fisso della persona e la sua email. Il token arriva direttamente da Google/Apple sulla
   connessione cifrata della richiesta, quindi basta controllarne destinatario ed emittente.
3. Se l'identificativo e' gia' collegato a un account si entra. Se l'email (verificata da
   Google/Apple) appartiene gia' a un account, si collega a quello: se quell'account non aveva
   ancora confermato l'email, la sua password si toglie, perche' poteva averla scelta chiunque
   scrivendo un'email non sua. Altrimenti si crea un account nuovo, con l'email gia' confermata.

Senza le chiavi nelle variabili d'ambiente i pulsanti restano, e spiegano che quel tipo di
accesso non e' ancora attivo.
"""
from __future__ import annotations

import os
import secrets
import time
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import Request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import config, dispositivi, porta, posti, users

COOKIE_STATO = "jack_oauth"
VALIDITA_STATO = 10 * 60  # secondi per completare l'accesso su Google/Apple

GOOGLE_AUTORIZZA = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
APPLE_AUTORIZZA = "https://appleid.apple.com/auth/authorize"
APPLE_TOKEN = "https://appleid.apple.com/auth/token"
APPLE_EMITTENTE = "https://appleid.apple.com"


class AccessoErrore(Exception):
    """Il codice dice quale messaggio mostrare sulla pagina di accesso."""

    def __init__(self, codice: str):
        super().__init__(codice)
        self.codice = codice


def attivo(fornitore: str) -> bool:
    if fornitore == "google":
        return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET)
    if fornitore == "apple":
        return bool(config.APPLE_CLIENT_ID and config.APPLE_TEAM_ID and config.APPLE_KEY_ID
                    and config.APPLE_PRIVATE_KEY)
    return False


def indirizzo_base(request: Request) -> str:
    """L'indirizzo pubblico di Jack, per dire a Google/Apple dove rimandare la persona.
    Su Render la richiesta arriva in http dal suo proxy: vale l'indirizzo pubblico."""
    # Il dominio proprio (SITE_URL) prima dell'indirizzo di Render: con un dominio, accessi ed email vanno li'.
    # Sul server mai l'intestazione Host della richiesta: chi la cambia farebbe arrivare i link di reset a un altro sito.
    if config.SITE_URL and "jack-ai.local" not in config.SITE_URL:
        return config.SITE_URL
    return str(request.base_url).rstrip("/")  # Jack sul proprio PC (o server senza indirizzo impostato)


def indirizzo_ritorno(request: Request, fornitore: str) -> str:
    return f"{indirizzo_base(request)}/auth/{fornitore}/callback"


def _firma() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt="jack-oauth")


def nuovo_stato(fornitore: str, collega: str = "", app: str = "", negozio: bool = False) -> tuple[str, str]:
    """(stato da mandare a Google/Apple, valore del cookie). collega = nome utente gia'
    entrato che vuole collegare Google al suo account. app = impronta del segreto dell'app Android (vedi
    rotte_accesso, «accesso dall'app»): l'accesso finisce in Chrome e torna nell'app con un codice. negozio = e' quella del Play Store."""
    numero = secrets.token_urlsafe(16)
    dati = {"f": fornitore, "n": numero, "c": collega}
    if app:
        dati["a"] = app
        if negozio:
            dati["s"] = 1
    return _firma().dumps(dati), numero


def app_dello_stato(stato: str, campo: str = "a") -> str:
    """L'impronta del segreto dell'app, se l'accesso e' partito dall'app Android ('' altrimenti). Con campo="n" il numero a
    caso che sta anche nel cookie di chi ha cominciato l'accesso."""
    try:
        return str(_firma().loads(stato or "", max_age=VALIDITA_STATO).get(campo) or "")
    except (BadSignature, SignatureExpired):
        return ""


def controlla_stato(fornitore: str, stato: str, cookie: str | None) -> str:
    """Solleva AccessoErrore se lo stato non torna; altrimenti l'eventuale utente da collegare."""
    try:
        dati = _firma().loads(stato or "", max_age=VALIDITA_STATO)
    except SignatureExpired:
        raise AccessoErrore("scaduto") from None
    except BadSignature:
        raise AccessoErrore("non-riuscito") from None
    if dati.get("f") != fornitore:
        raise AccessoErrore("non-riuscito")
    if dati.get("a") and not dati.get("c"):
        # Dall'app: il cookie e' rimasto nell'app e qui siamo in Chrome. Lega tutto il segreto dell'app, che serve
        # per entrare alla fine (e non lascia il codice a chi lo intercetta).
        return ""
    if not cookie or not secrets.compare_digest(dati.get("n", ""), cookie):
        raise AccessoErrore("non-riuscito")
    return str(dati.get("c") or "")


def indirizzo_autorizzazione(request: Request, fornitore: str, stato: str) -> str:
    ritorno = indirizzo_ritorno(request, fornitore)
    if fornitore == "google":
        return GOOGLE_AUTORIZZA + "?" + urlencode({
            "client_id": config.GOOGLE_CLIENT_ID, "redirect_uri": ritorno, "response_type": "code",
            "scope": "openid email", "state": stato, "prompt": "select_account",
        })
    # Apple rimanda i dati con un POST (response_mode=form_post) quando si chiede l'email.
    return APPLE_AUTORIZZA + "?" + urlencode({
        "client_id": config.APPLE_CLIENT_ID, "redirect_uri": ritorno, "response_type": "code",
        "response_mode": "form_post", "scope": "email", "state": stato,
    })


def _segreto_apple() -> str:
    """Apple non usa una password fissa: vuole un piccolo token firmato con la chiave .p8."""
    adesso = int(time.time())
    return jwt.encode(
        {"iss": config.APPLE_TEAM_ID, "iat": adesso, "exp": adesso + 300,
         "aud": APPLE_EMITTENTE, "sub": config.APPLE_CLIENT_ID},
        config.APPLE_PRIVATE_KEY, algorithm="ES256", headers={"kid": config.APPLE_KEY_ID},
    )


async def identita(request: Request, fornitore: str, codice: str) -> tuple[str, str]:
    """Scambia il codice e restituisce (identificativo fisso, email verificata o "")."""
    if not codice:
        raise AccessoErrore("annullato")
    ritorno = indirizzo_ritorno(request, fornitore)
    if fornitore == "google":
        url, cliente = GOOGLE_TOKEN, config.GOOGLE_CLIENT_ID
        dati = {"code": codice, "client_id": cliente, "client_secret": config.GOOGLE_CLIENT_SECRET,
                "redirect_uri": ritorno, "grant_type": "authorization_code"}
        emittenti = {"https://accounts.google.com", "accounts.google.com"}
    else:
        url, cliente = APPLE_TOKEN, config.APPLE_CLIENT_ID
        dati = {"code": codice, "client_id": cliente, "client_secret": _segreto_apple(),
                "redirect_uri": ritorno, "grant_type": "authorization_code"}
        emittenti = {APPLE_EMITTENTE}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            risposta = await client.post(url, data=dati, headers={"Accept": "application/json"})
        risposta.raise_for_status()
        id_token = risposta.json()["id_token"]
        # Arriva direttamente da Google/Apple sulla connessione cifrata: si controlla a chi e'
        # destinato, chi lo ha emesso e che non sia scaduto.
        info = jwt.decode(id_token, options={"verify_signature": False, "verify_exp": True, "verify_aud": True,
                                   "verify_iss": True, "require": ["sub", "aud", "iss", "exp"]},
                          audience=cliente, issuer=list(emittenti))
    except Exception:  # noqa: BLE001 - qualunque intoppo: "non riuscito", senza dettagli
        raise AccessoErrore("non-riuscito") from None
    sub = str(info.get("sub") or "")
    if not sub:
        raise AccessoErrore("non-riuscito")
    email = str(info.get("email") or "").strip().lower()
    verificata = str(info.get("email_verified", "")).lower() == "true"
    return sub, (email if verificata and users.email_valida(email) else "")


def collega_a(username: str, fornitore: str, sub: str) -> None:
    """Collega Google/Apple all'account gia' aperto (dalle Impostazioni)."""
    gia = users.trova_da_accesso(fornitore, sub)
    if gia and gia["username"] != username:
        raise AccessoErrore("gia-collegato")
    users.collega_accesso(username, fornitore, sub)


_COLLEGA_VALE = 120  # secondi: dal «Collega» con la password alla pagina di Google


def _firma_collega() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt="jack-collega")


def biglietto_collega(username: str, sid: str, fornitore: str) -> str:
    """Per collegare Google o Apple dalle Impostazioni: lo riceve chi ha appena riscritto la password. Senza, chi trovava Jack
    aperto collegava il suo Google e da li' entrava per sempre, anche dopo un cambio di password."""
    return _firma_collega().dumps([username, sid, fornitore])


def puo_collegare(biglietto: str, username: str, sid: str, fornitore: str) -> bool:
    try:
        return _firma_collega().loads(biglietto or "", max_age=_COLLEGA_VALE) == [username, sid, fornitore]
    except (BadSignature, SignatureExpired):
        return False


def _unisci(esistente: dict, fornitore: str, sub: str) -> None:
    """Google o Apple entrano in un account che c'era gia' con quella email. Se l'email non era mai stata confermata, l'account l'aveva
    aperto chiunque: la password si toglie, e il browser da cui era nato (rotte_accesso._ISCRITTO) non ci entra piu'. Si chiude dopo
    aver tolto la password: prima, chi la sa si rifaceva il segno."""
    mai_confermato = not users.email_confermata(esistente)
    users.collega_accesso(esistente["username"], fornitore, sub, togli_password=mai_confermato)
    if mai_confermato:
        dispositivi.chiudi_tutte(esistente["username"])


def account_per(fornitore: str, sub: str, email: str, collegato=lambda username: None) -> tuple[str, bool]:
    """(nome utente in cui entrare, True se l'account e' appena nato). collegato(nome): chiamata quando Google o Apple si
    collega adesso, per la prima volta, a un account che c'era gia' (stessa email)."""
    gia = users.trova_da_accesso(fornitore, sub)
    if gia:
        if users.e_bloccato(gia):
            raise AccessoErrore("sospeso")
        if not porta.puo_entrare(gia["username"]):
            raise AccessoErrore("non-ancora")
        return gia["username"], False
    esistente = users.trova_da_email(email) if email else None
    if esistente:
        if users.e_bloccato(esistente):
            raise AccessoErrore("sospeso")
        if not porta.puo_entrare(esistente["username"]):
            raise AccessoErrore("non-ancora")
        _unisci(esistente, fornitore, sub)
        collegato(esistente["username"])
        return esistente["username"], False
    if porta.chiusa():  # nessun account nuovo
        raise AccessoErrore("non-ancora")
    if not posti.puo_entrare(email):   # finiti i posti: in lista, e l'email arriva appena se ne libera uno
        raise AccessoErrore("in-lista" if email and posti.metti_in_lista(email) else "posti-finiti")
    try:
        # Senza email verificata l'account nasce lo stesso, con «nessuna email» (users.registra): ognuno il suo.
        nome = users.registra_con_nome_libero(email, None, confermata=True, per_nome=email or f"{fornitore}.utente@x.it")
    except users.EmailGiaUsata:  # creato un istante fa da un'altra scheda: si entra in quello
        # Senza email verificata non si cerca MAI «l'account con quell'email»: con l'email vuota si trovava
        # l'account di un'altra persona senza email, e ci si entrava dentro.
        esistente = users.trova_da_email(email) if email else None
        if not esistente:
            raise AccessoErrore("non-riuscito") from None
        if users.e_bloccato(esistente):
            raise AccessoErrore("sospeso") from None
        _unisci(esistente, fornitore, sub)
        return esistente["username"], False
    users.collega_accesso(nome, fornitore, sub)
    posti.togli(email)
    return nome, True
