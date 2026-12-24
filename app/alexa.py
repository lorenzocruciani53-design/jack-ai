"""Alexa: dagli Echo si parla con Jack («Alexa, apri Jack»). Due pezzi:

1. Collegamento dell'account (OAuth 2, Jack fa da fornitore): l'app Alexa apre /alexa/collega, la persona
   entra in Jack e dice «Consenti»; Amazon riceve un codice monouso e lo scambia su /alexa/token con
   un gettone firmato. I gettoni valgono finche' non si scollega (Impostazioni › Connettori): scollegare
   alza la «generazione» e tutti i gettoni vecchi smettono di valere.
2. La skill (POST /alexa): ogni richiesta e' firmata da Amazon. Si controllano catena dei certificati,
   firma sul corpo, orario e id della skill, come chiede Amazon; poi la domanda passa a Jack (a voce,
   con le app collegate) e la risposta resta anche nella chat «Alexa». Alexa aspetta al massimo 8
   secondi: se Jack ci mette di piu' la risposta arriva in chat con una notifica.

Configurazione (docs/alexa.md): ALEXA_SKILL_ID, ALEXA_CLIENT_ID (predefinito «jack-alexa»), ALEXA_CLIENT_SECRET.
"""
from __future__ import annotations

import asyncio
import base64
import hmac
import html
import json
import secrets
import sys
import threading
import time
from datetime import datetime, timezone
from urllib.parse import urlencode, urlparse

import httpx
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import ai_router, config, crediti, preferenze, push, riassunto_chat, storage, users, voce

DURATA_CODICE = 5 * 60            # secondi per scambiare il codice del collegamento
DURATA_ACCESSO = 3600             # il gettone d'accesso; Alexa lo rinnova da sola col gettone di rinnovo
DURATA_RINNOVO = 400 * 24 * 3600  # chi non usa Alexa per piu' di un anno ricollega
DURATA_PAGINA = 15 * 60           # la pagina «Collegare Alexa?» resta valida 15 minuti
TOLLERANZA_ORARIO = 150           # secondi: Amazon chiede di rifiutare richieste piu' vecchie
TEMPO_RISPOSTA = 6.8              # secondi dall'arrivo: oltre, la risposta va in chat (Alexa ne aspetta 8)
ATTESA_PRIMA_DI_AVVISARE = 1.3    # secondi prima di dire «ci penso»
CHAT_DI_ALEXA = 3600              # una chat «Alexa» si riusa se l'ultima domanda e' di meno di un'ora fa
COOKIE_DOPO = "jack_dopo_alexa"   # chi non era entrato in Jack torna qui dopo l'accesso

# Amazon manda i gettoni solo a questi indirizzi (uno per regione).
_RITORNI = {"pitangui.amazon.com", "layla.amazon.com", "alexa.amazon.co.jp"}
_NOME_CERTIFICATO = "echo-api.amazon.com"


class ErroreAlexa(Exception):
    """Il messaggio si puo' mostrare cosi' com'e'."""


# ------------------------------------------------------------------ stato del collegamento

def attivo() -> bool:
    return bool(config.ALEXA_SKILL_ID and config.ALEXA_CLIENT_SECRET)


def _stato_salvato(username: str) -> dict:
    return dict(preferenze.interni(username).get("_alexa") or {})


def stato(username: str) -> dict:
    """Per Impostazioni › Connettori."""
    s = _stato_salvato(username)
    return {"attiva": attivo(), "collegata": bool(s.get("collegata")), "dal": s.get("dal", "")}


def _segna_collegata(username: str) -> int:
    generazione = []

    def segna(dati: dict) -> None:
        s = dict(dati.get("_alexa") or {})
        if not s.get("collegata"):
            s["dal"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        s.update(collegata=True, gen=int(s.get("gen") or 0))
        dati["_alexa"] = s
        generazione.append(s["gen"])

    preferenze.aggiorna_interni(username, segna)
    return generazione[0]


def scollega(username: str) -> bool:
    """Tutti i gettoni dati ad Amazon smettono di valere (la generazione sale), e anche i codici non ancora scambiati."""
    with _serratura:
        for codice in [c for c, voce in _CODICI.items() if voce["u"] == username]:
            del _CODICI[codice]
    if not _stato_salvato(username).get("collegata"):
        return False
    era = []

    def togli(dati: dict) -> None:
        s = dict(dati.get("_alexa") or {})
        era.append(bool(s.get("collegata")))
        s.update(collegata=False, gen=int(s.get("gen") or 0) + 1, conv="", dal="")
        dati["_alexa"] = s

    preferenze.aggiorna_interni(username, togli)
    return era[0]


# ------------------------------------------------------------------ collegamento dell'account (OAuth)

def _firma(sale: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt=sale)


def ritorno_valido(indirizzo: str) -> bool:
    """Solo le pagine di Amazon per il collegamento delle skill."""
    try:
        p = urlparse(indirizzo or "")
        porta = p.port
    except ValueError:
        return False
    return (p.scheme == "https" and (p.hostname or "") in _RITORNI and porta in (None, 443)
            and not p.username and not p.password and p.path.startswith("/api/skill/link/") and len(indirizzo) < 500)


def controlla_richiesta(client_id: str, redirect_uri: str, response_type: str) -> None:
    if not attivo():
        raise ErroreAlexa("Alexa non è ancora attiva su Jack.")
    if not hmac.compare_digest(client_id or "", config.ALEXA_CLIENT_ID):
        raise ErroreAlexa("Richiesta di collegamento non valida (client).")
    if response_type != "code":
        raise ErroreAlexa("Richiesta di collegamento non valida (tipo).")
    if not ritorno_valido(redirect_uri):
        raise ErroreAlexa("Richiesta di collegamento non valida (indirizzo di ritorno).")


def ricorda_richiesta(query: str) -> str:
    """Per il cookie di chi deve ancora entrare in Jack."""
    return _firma("jack-alexa-dopo").dumps(query[:1500])


def richiesta_ricordata(valore: str) -> str:
    try:
        return str(_firma("jack-alexa-dopo").loads(valore or "", max_age=DURATA_PAGINA))
    except (BadSignature, SignatureExpired):
        return ""


def modulo(username: str, redirect_uri: str, state: str) -> str:
    """Il segno nascosto nel modulo «Consenti»: vale per questa persona e questo ritorno, per 15 minuti."""
    return _firma("jack-alexa-modulo").dumps({"u": username, "r": redirect_uri, "s": state})


def modulo_valido(firma: str, username: str, redirect_uri: str, state: str) -> bool:
    try:
        d = _firma("jack-alexa-modulo").loads(firma or "", max_age=DURATA_PAGINA)
    except (BadSignature, SignatureExpired):
        return False
    return d == {"u": username, "r": redirect_uri, "s": state}


_CODICI: dict[str, dict] = {}
_serratura = threading.Lock()


def _pulisci_codici() -> None:
    adesso = time.time()
    for k in [k for k, v in _CODICI.items() if v["scade"] < adesso]:
        _CODICI.pop(k, None)


def nuovo_codice(username: str, redirect_uri: str) -> str:
    with _serratura:
        _pulisci_codici()
        if len(_CODICI) > 5000:
            raise ErroreAlexa("Troppi collegamenti in corso: riprova tra qualche minuto.")
        codice = secrets.token_urlsafe(32)
        _CODICI[codice] = {"u": username, "r": redirect_uri, "scade": time.time() + DURATA_CODICE}
    return codice


def ritorno_con(redirect_uri: str, **parametri: str) -> str:
    return redirect_uri + ("&" if "?" in redirect_uri else "?") + urlencode({k: v for k, v in parametri.items() if v})


def _gettoni(username: str, generazione: int) -> dict:
    return {"access_token": _firma("jack-alexa-accesso").dumps({"u": username, "g": generazione}),
            "refresh_token": _firma("jack-alexa-rinnovo").dumps({"u": username, "g": generazione,
                                                                  "n": secrets.token_hex(4)}),
            "token_type": "Bearer", "expires_in": DURATA_ACCESSO}


def cliente_valido(client_id: str, client_secret: str) -> bool:
    return (attivo() and hmac.compare_digest((client_id or "").encode(), config.ALEXA_CLIENT_ID.encode())
            and hmac.compare_digest((client_secret or "").encode(), config.ALEXA_CLIENT_SECRET.encode()))


_SBAGLIATI: dict[str, list[float]] = {}  # indirizzo -> orari delle chiavi sbagliate su /alexa/token


def troppi_tentativi(indirizzo: str) -> bool:
    adesso = time.time()
    recenti = [t for t in _SBAGLIATI.get(indirizzo, []) if adesso - t < 600]
    _SBAGLIATI[indirizzo] = recenti
    if len(_SBAGLIATI) > 5000:
        _SBAGLIATI.clear()
    return len(recenti) >= 20


def segna_sbagliato(indirizzo: str) -> None:
    _SBAGLIATI.setdefault(indirizzo, []).append(time.time())


def cliente_da(intestazione: str, client_id: str, client_secret: str) -> tuple[str, str]:
    """Amazon manda la chiave in «Authorization: Basic» oppure nel corpo (si sceglie nella console)."""
    from urllib.parse import unquote_plus

    if intestazione[:6].lower() == "basic ":
        try:
            cid, _, segreto = base64.b64decode(intestazione[6:].strip()).decode("utf-8").partition(":")
            return unquote_plus(cid), unquote_plus(segreto)
        except (ValueError, UnicodeDecodeError):
            return "", ""
    return client_id, client_secret


class ErroreGettone(Exception):
    """Errore OAuth da rimandare ad Amazon: (codice, descrizione)."""


def scambia(grant_type: str, code: str = "", redirect_uri: str = "", refresh_token: str = "") -> dict:
    """POST /alexa/token, con il cliente gia' controllato."""
    if grant_type == "authorization_code":
        with _serratura:
            _pulisci_codici()
            attesa = _CODICI.pop(code or "", None)  # monouso, anche se poi qualcosa non torna
        if not attesa:
            raise ErroreGettone("invalid_grant", "Codice scaduto o già usato.")
        if redirect_uri and redirect_uri != attesa["r"]:
            raise ErroreGettone("invalid_grant", "Indirizzo di ritorno diverso.")
        return _gettoni(attesa["u"], _segna_collegata(attesa["u"]))
    if grant_type == "refresh_token":
        try:
            d = _firma("jack-alexa-rinnovo").loads(refresh_token or "", max_age=DURATA_RINNOVO)
        except (BadSignature, SignatureExpired):
            raise ErroreGettone("invalid_grant", "Gettone di rinnovo non valido.") from None
        s = _stato_salvato(d["u"])
        if not s.get("collegata") or int(s.get("gen") or 0) != d.get("g"):
            raise ErroreGettone("invalid_grant", "Alexa è stata scollegata da Jack.")
        return _gettoni(d["u"], d["g"])
    raise ErroreGettone("unsupported_grant_type", "Tipo di richiesta non supportato.")


def chi_e(gettone: str) -> str:
    """L'utente di Jack dietro il gettone d'accesso di Alexa ("" se non vale piu')."""
    try:
        d = _firma("jack-alexa-accesso").loads(gettone or "", max_age=DURATA_ACCESSO + 300)
    except (BadSignature, SignatureExpired):
        return ""
    s = _stato_salvato(d.get("u", ""))
    if not s.get("collegata") or int(s.get("gen") or 0) != d.get("g"):
        return ""
    utente = users.ottieni_utente(d["u"])
    if not utente or users.e_bloccato(utente):
        return ""
    return d["u"]


def pagina_consenso(username: str, nome: str, redirect_uri: str, state: str, errore: str = "", password: bool = False,
                    sbagliata: str = "", rientra: str = "") -> str:
    """«Collegare Alexa a Jack?» con Consenti e Annulla. password: chi e' dentro da un pezzo riscrive la sua (da li' in poi si
    legge e si usa Jack a voce, senza piu' entrare); rientra: chi non ne ha una rientra con Google o Apple («google», «apple»);
    sbagliata: perche' non si puo' ancora (la password scritta, un dispositivo da confermare)."""
    e = lambda t: html.escape(t or "", quote=True)  # noqa: E731
    campo = ('<label>Scrivi la password di Jack<input type="password" name="password" autocomplete="current-password" '
             'maxlength="200" autofocus></label>') if password else ""
    campo += f'<p class="errore" role="alert">{e(sbagliata)}</p>' if sbagliata else ""
    avanti = '<button class="btn" name="scelta" value="si" type="submit">Consenti</button>'
    if rientra:  # /auth/… riporta qui (COOKIE_DOPO)
        campo = "<p>Sei entrato da un po': per collegare Alexa rientra un attimo.</p>"
        avanti = f'<a class="btn" href="/auth/{e(rientra)}">Continua con {e(rientra.capitalize())}</a>'
    if errore:
        corpo = f'<h1>Non collegato</h1><p>{e(errore)}</p>'
    else:
        corpo = (
            '<div class="icone"><img src="/static/connettori/alexa.svg" alt="" width="56" height="56">'
            '<span aria-hidden="true">⇄</span><img src="/static/icons/jack-192.png" alt="" width="56" height="56"></div>'
            '<h1>Collegare Alexa a Jack?</h1>'
            f'<p>Account: <b>{e(nome)}</b></p>'
            '<ul><li>Parli con Jack dai tuoi Echo: «Alexa, apri Jack»</li>'
            '<li>Jack usa le app che hai collegato (mail, impegni, cose da fare)</li>'
            '<li>Le conversazioni restano nella chat «Alexa»</li></ul>'
            '<form method="post" action="/alexa/collega">'
            f'<input type="hidden" name="redirect_uri" value="{e(redirect_uri)}">'
            f'<input type="hidden" name="state" value="{e(state)}">'
            f'<input type="hidden" name="firma" value="{e(modulo(username, redirect_uri, state))}">{campo}{avanti}'
            '<button class="btn secondario" name="scelta" value="no" type="submit">Annulla</button></form>'
            '<p class="nota">Puoi scollegare quando vuoi in Impostazioni › Connettori.</p>')
    return ('<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><title>Collega Alexa · Jack</title><meta name="robots" content="noindex"><style>'
            'body{font-family:system-ui,sans-serif;background:#f7f7f8;color:#1f2328;margin:0;display:grid;place-items:center;'
            'min-height:100vh;padding:24px;box-sizing:border-box}main{max-width:380px;width:100%;text-align:center}'
            '.icone{display:flex;align-items:center;justify-content:center;gap:14px;margin-bottom:18px;color:#8a8f98;'
            'font-size:20px}.icone img{border-radius:14px;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.12)}'
            'h1{font-size:22px;margin:0 0 10px}p{line-height:1.5;color:#4b5058;margin:0 0 14px}'
            'ul{text-align:left;color:#4b5058;line-height:1.5;padding-left:20px;margin:0 0 22px}li{margin:4px 0}'
            '.btn{display:block;width:100%;background:#1f2328;color:#fff;border:0;padding:13px 22px;border-radius:999px;'
            'box-sizing:border-box;text-decoration:none;'
            'font:600 16px system-ui,sans-serif;cursor:pointer;margin-top:10px}.btn.secondario{background:transparent;'
            'color:#1f2328;box-shadow:inset 0 0 0 1px #d0d3d9}.nota{font-size:13px;margin-top:20px}'
            'label{display:block;text-align:left;font-size:14px;color:#4b5058}label input{display:block;width:100%;'
            'box-sizing:border-box;margin-top:6px;padding:12px 14px;border:1px solid #d0d3d9;border-radius:12px;'
            'font:16px system-ui,sans-serif;background:#fff;color:#1f2328}.errore{color:#c0362c;font-size:14px;margin:8px 0 0}'
            '@media(prefers-color-scheme:dark){body{background:#16171a;color:#eceef1}p,ul,label{color:#a9adb5}'
            'label input{background:#1f2024;color:#eceef1;border-color:#3a3d44}.errore{color:#ff9a90}'
            '.btn{background:#eceef1;color:#16171a}.btn.secondario{background:transparent;color:#eceef1;'
            'box-shadow:inset 0 0 0 1px #3a3d44}}</style></head><body><main>' + corpo + '</main></body></html>')


# ------------------------------------------------------------------ firma delle richieste di Amazon

TRASPORTO = None  # i test mettono qui un httpx.MockTransport
_CATENE: dict[str, tuple[float, object, list]] = {}  # indirizzo -> (scadenza in cache, foglia, intermedi)
_RADICI = None


def _radici():
    """Le autorita' di certificazione di cui si fida Jack (quelle di certifi, come per httpx)."""
    global _RADICI
    if _RADICI is None:
        import certifi
        from cryptography import x509
        from cryptography.x509.verification import Store
        with open(certifi.where(), "rb") as f:
            _RADICI = Store(x509.load_pem_x509_certificates(f.read()))
    return _RADICI


def indirizzo_catena_valido(indirizzo: str) -> bool:
    """Come chiede Amazon: https, s3.amazonaws.com, percorso che inizia con /echo.api/, porta 443 se c'e'."""
    import posixpath
    try:
        p = urlparse(indirizzo or "")
        porta = p.port
    except ValueError:
        return False
    percorso = posixpath.normpath(p.path) if p.path else ""
    return (p.scheme.lower() == "https" and (p.hostname or "").lower() == "s3.amazonaws.com"
            and percorso.startswith("/echo.api/") and porta in (None, 443) and not p.username)


async def _scarica_catena(indirizzo: str) -> bytes:
    async with httpx.AsyncClient(transport=TRASPORTO, timeout=4, follow_redirects=False) as c:
        r = await c.get(indirizzo)
    if r.status_code != 200 or len(r.content) > 50_000:
        raise ErroreAlexa("catena dei certificati non scaricata")
    return r.content


async def _certificato(indirizzo: str):
    """Il certificato di Amazon che firma le richieste, controllato e tenuto in memoria."""
    from cryptography import x509
    from cryptography.x509.verification import PolicyBuilder, VerificationError

    adesso = time.time()
    in_cache = _CATENE.get(indirizzo)
    if in_cache and in_cache[0] > adesso:
        foglia = in_cache[1]
    else:
        try:
            certificati = x509.load_pem_x509_certificates(await _scarica_catena(indirizzo))
        except (ValueError, httpx.HTTPError) as exc:
            raise ErroreAlexa("catena dei certificati illeggibile") from exc
        foglia, intermedi = certificati[0], certificati[1:]
        try:
            verificatore = (PolicyBuilder().store(_radici()).time(datetime.now(timezone.utc))
                            .build_server_verifier(x509.DNSName(_NOME_CERTIFICATO)))
            verificatore.verify(foglia, intermedi)
        except VerificationError as exc:
            raise ErroreAlexa("certificato non valido") from exc
        if len(_CATENE) > 20:
            _CATENE.clear()
        scade = min(foglia.not_valid_after_utc.timestamp(), adesso + 6 * 3600)
        _CATENE[indirizzo] = (scade, foglia, intermedi)
    if not (foglia.not_valid_before_utc.timestamp() <= adesso <= foglia.not_valid_after_utc.timestamp()):
        _CATENE.pop(indirizzo, None)
        raise ErroreAlexa("certificato scaduto")
    return foglia


async def verifica(corpo: bytes, intestazioni) -> dict:
    """La richiesta viene davvero da Alexa, per la skill di Jack, ed e' recente. Ritorna il JSON."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding

    indirizzo = intestazioni.get("signaturecertchainurl", "")
    firma = intestazioni.get("signature-256", "")
    if not indirizzo_catena_valido(indirizzo) or not firma:
        raise ErroreAlexa("firma mancante")
    foglia = await _certificato(indirizzo)
    try:
        foglia.public_key().verify(base64.b64decode(firma), corpo, padding.PKCS1v15(), hashes.SHA256())
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise ErroreAlexa("firma sbagliata") from exc
    try:
        dati = json.loads(corpo)
        quando = datetime.fromisoformat(dati["request"]["timestamp"].replace("Z", "+00:00")).timestamp()
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ErroreAlexa("richiesta illeggibile") from exc
    if abs(time.time() - quando) > TOLLERANZA_ORARIO:
        raise ErroreAlexa("richiesta troppo vecchia")
    sistema = (dati.get("context") or {}).get("System") or {}
    skill = ((sistema.get("application") or {}).get("applicationId")
             or ((dati.get("session") or {}).get("application") or {}).get("applicationId") or "")
    if not config.ALEXA_SKILL_ID or not hmac.compare_digest(skill.encode(), config.ALEXA_SKILL_ID.encode()):
        raise ErroreAlexa("skill sbagliata")
    return dati


# ------------------------------------------------------------------ risposte

def per_voce(testo: str, massimo: int = 1500) -> str:
    """Quello che Alexa legge: niente markdown, link, codice o emoji; non troppo lungo."""
    t = voce.testo_parlabile(testo or "")
    t = "".join(c for c in t if not (0x1F000 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF or ord(c) == 0xFE0F))
    t = " ".join(t.split())
    if len(t) > massimo:
        taglio = max(t.rfind(". ", 0, massimo), t.rfind("? ", 0, massimo), t.rfind("! ", 0, massimo))
        t = t[: taglio + 1 if taglio > massimo // 2 else massimo].rstrip() + " Il resto te l'ho scritto nella chat di Jack."
    if t:
        return t
    # Non «Fatto.»: una risposta senza parole da leggere non e' la prova di un'azione (21/12/2026).
    return "Te l'ho scritto nella chat di Jack." if (testo or "").strip() else "Non ho una risposta da darti: riprova."


def risposta(testo: str, fine: bool = True, riprova: str = "", attributi: dict | None = None,
             collega: bool = False, scheda: str = "") -> dict:
    r: dict = {"outputSpeech": {"type": "PlainText", "text": testo}, "shouldEndSession": fine}
    if not fine:
        r["reprompt"] = {"outputSpeech": {"type": "PlainText", "text": riprova or "Altro?"}}
    if collega:
        r["card"] = {"type": "LinkAccount"}
    elif scheda:
        r["card"] = {"type": "Simple", "title": "Jack", "content": scheda[:7000]}
    return {"version": "1.0", "sessionAttributes": attributi or {}, "response": r}


_IN_CORSO: set[asyncio.Task] = set()


async def _avvisa_che_ci_pensa(dati: dict) -> None:
    """Risposta progressiva di Alexa: «Ci penso un attimo» mentre Jack lavora."""
    sistema = (dati.get("context") or {}).get("System") or {}
    base, gettone = sistema.get("apiEndpoint", ""), sistema.get("apiAccessToken", "")
    host = (urlparse(base).hostname or "") if base else ""
    if not gettone or not base.startswith("https://") or not host.endswith(".amazonalexa.com"):
        return
    corpo = {"header": {"requestId": dati["request"].get("requestId", "")},
             "directive": {"type": "VoicePlayer.Speak", "speech": "Un attimo, ci penso."}}
    try:
        async with httpx.AsyncClient(transport=TRASPORTO, timeout=2) as c:
            await c.post(base.rstrip("/") + "/v1/directives", json=corpo, headers={"Authorization": f"Bearer {gettone}"})
    except httpx.HTTPError:
        pass


def _chat_di_alexa(username: str, attributi: dict) -> str:
    """La chat dove restano le domande fatte ad Alexa: quella di questa sessione, o l'ultima se recente."""
    conv = str(attributi.get("conv") or "")
    if conv and storage.ottieni_conversazione(username, conv):
        return conv
    s = _stato_salvato(username)
    if s.get("conv") and time.time() - float(s.get("quando") or 0) < CHAT_DI_ALEXA \
            and storage.ottieni_conversazione(username, s["conv"]):
        conv = s["conv"]
    else:
        conv = storage.crea_conversazione(username, None)["id"]
        storage.rinomina_conversazione(username, conv, "Alexa")

    def ricorda(dati: dict) -> None:
        stato_ = dict(dati.get("_alexa") or {})
        stato_.update(conv=conv, quando=time.time())
        dati["_alexa"] = stato_

    preferenze.aggiorna_interni(username, ricorda)
    return conv


async def _chiedi_a_jack(username: str, domanda: str, conv: str) -> str:
    tutti = await asyncio.to_thread(storage.messaggi_per_ai, conv)
    storia, _lungo, breve = riassunto_chat.prepara(tutti)
    crediti.TIPO.set("chat")
    try:
        esito = await ai_router.chat_completion(storia, domanda, username=username, vocale=True,
                                                conv_id_corrente=conv, riassunto_chat=breve)
    except ai_router.AIRouterError:
        await asyncio.to_thread(crediti.restituisci_messaggio, username, "chat")
        raise
    testo = esito.get("reply") or ""
    await asyncio.to_thread(storage.salva_messaggio, conv, "user", f"🔊 {domanda}")
    # Con le azioni vere: al messaggio dopo Jack sa cosa ha fatto davvero, non solo cosa ha detto.
    await asyncio.to_thread(storage.salva_messaggio, conv, "assistant", testo, None, ai_router.extra_azioni(esito) or None)
    return testo


async def _finisci_in_chat(lavoro: asyncio.Task, username: str, conv: str) -> None:
    """La risposta arrivata dopo che Alexa ha smesso di aspettare: resta in chat, con una notifica."""
    try:
        testo = await lavoro
        await asyncio.to_thread(push.manda, username, "Jack", per_voce(testo, 140), f"/chat?c={conv}")
    except Exception as exc:  # noqa: BLE001
        print(f"[alexa] risposta in chat fallita: {exc!r}", file=sys.stderr)


async def rispondi_domanda(username: str, domanda: str, dati: dict, attributi: dict, aperta: bool,
                           arrivo: float) -> dict:
    try:
        dopo = await asyncio.to_thread(crediti.prenota_messaggio, username, "chat")
    except crediti.Esauriti as exc:
        return risposta(per_voce(str(exc), 400))
    if (dopo or {}).get("solo_riserve"):
        ai_router.solo_riserve()  # Gratis oltre i primi messaggi di oggi: prima le riserve (crediti.py)
    conv = await asyncio.to_thread(_chat_di_alexa, username, attributi)
    attributi = {**attributi, "conv": conv}
    lavoro = asyncio.create_task(_chiedi_a_jack(username, domanda, conv))
    finito, _ = await asyncio.wait({lavoro}, timeout=ATTESA_PRIMA_DI_AVVISARE)
    if not finito:
        asyncio.create_task(_avvisa_che_ci_pensa(dati))
        rimasto = TEMPO_RISPOSTA - (time.monotonic() - arrivo)
        finito, _ = await asyncio.wait({lavoro}, timeout=max(0.1, rimasto))
    if not finito:
        dopo = asyncio.create_task(_finisci_in_chat(lavoro, username, conv))
        _IN_CORSO.add(dopo)
        dopo.add_done_callback(_IN_CORSO.discard)
        return risposta("Ci sto mettendo più del solito: ti lascio la risposta nella chat Alexa di Jack "
                        "e ti mando una notifica appena è pronta.", fine=not aperta, attributi=attributi)
    try:
        testo = lavoro.result()
    except Exception as exc:  # noqa: BLE001
        print(f"[alexa] risposta fallita: {exc!r}", file=sys.stderr)
        return risposta("Non sono riuscito a rispondere: riprova tra poco.", fine=not aperta, attributi=attributi)
    return risposta(per_voce(testo), fine=not aperta, attributi=attributi, scheda=voce.testo_parlabile(testo))


_STOP = {"AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NoIntent"}


async def gestisci(dati: dict, arrivo: float) -> dict:
    """Una richiesta gia' verificata. Ritorna la risposta per Alexa."""
    richiesta = dati.get("request") or {}
    tipo = richiesta.get("type", "")
    sessione = dati.get("session") or {}
    attributi = dict(sessione.get("attributes") or {})
    if tipo == "SessionEndedRequest":
        return {"version": "1.0", "response": {}}
    sistema = (dati.get("context") or {}).get("System") or {}
    gettone = ((sistema.get("user") or {}).get("accessToken") or (sessione.get("user") or {}).get("accessToken") or "")
    username = await asyncio.to_thread(chi_e, gettone) if gettone else ""
    if not username:
        return risposta("Per parlare con Jack collega il tuo account: ti ho lasciato le istruzioni nell'app Alexa.",
                        collega=True)
    if tipo == "LaunchRequest":
        return risposta("Ciao, sono Jack. Dimmi pure.", fine=False, riprova="Cosa vuoi chiedermi?",
                        attributi={**attributi, "aperta": True})
    if tipo != "IntentRequest":
        return risposta("Non ho capito bene: riprova.")
    intento = richiesta.get("intent") or {}
    nome = intento.get("name", "")
    aperta = bool(attributi.get("aperta"))
    if nome in _STOP:
        return risposta("A presto!")
    if nome == "AMAZON.HelpIntent":
        return risposta("Chiedimi quello che chiederesti a Jack in chat: per esempio cosa ho in agenda domani, "
                        "leggimi l'ultima mail, o che tempo fa a Roma. Cosa vuoi sapere?", fine=False,
                        attributi={**attributi, "aperta": True})
    if nome == "AMAZON.NavigateHomeIntent":
        return risposta("Dimmi pure.", fine=False, attributi={**attributi, "aperta": True})
    if nome == "BuongiornoIntent":  # il buongiorno preparato stamattina (compiti.py), o uno fatto adesso
        from . import compiti
        pronto = await asyncio.to_thread(compiti.buongiorno_di_oggi, username)
        if pronto:
            return risposta(per_voce(pronto), fine=not aperta, attributi=attributi, scheda=voce.testo_parlabile(pronto))
        return await rispondi_domanda(username, compiti.BRIEFING, dati, attributi, aperta, arrivo)
    domanda = ""
    for slot in (intento.get("slots") or {}).values():
        if isinstance(slot, dict) and slot.get("value"):
            domanda = str(slot["value"]).strip()
            break
    if nome == "AMAZON.FallbackIntent" or not domanda:
        return risposta("Non ho capito bene: ripeti?", fine=False, attributi={**attributi, "aperta": True})
    return await rispondi_domanda(username, domanda[:1000], dati, attributi, aperta, arrivo)
