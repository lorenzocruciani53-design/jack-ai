"""Notifiche push al telefono/browser (standard Web Push), usate dai promemoria per
"svegliare" l'utente anche se non ha Jack aperto. La chiave VAPID (vedi config.py) e'
autofirmata, generata una volta e non legata a nessun account esterno.

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import base64
import functools
import hashlib
import json
import re
import time
import uuid
from urllib.parse import quote, urlsplit

from . import config, persistenza_locale, preferenze


@functools.lru_cache(maxsize=4)
def _apri(scritta: str) -> tuple:
    """(la chiave del server pronta per firmare, quella pubblica da dare ai browser), o (None, "") se manca o non si legge.
    Va bene comunque sia stata incollata: il file .pem intero, anche su una riga sola, o solo le sue lettere. (La libreria
    un .pem intero non lo legge: ogni notifica falliva li', in silenzio.) La pubblica si ricava: due che non vanno insieme
    non possono piu' capitare."""
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    from py_vapid import Vapid
    try:
        chiave = Vapid.from_string(re.sub(r"-----[^-]*-----|\\n|[\s\"']", "", scritta))
        if not isinstance(chiave.private_key.curve, ec.SECP256R1):
            return None, ""
        punto = chiave.public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        return chiave, base64.urlsafe_b64encode(punto).rstrip(b"=").decode()
    except Exception:  # noqa: BLE001 - non e' una chiave (controllo_avvio.py lo scrive nei log)
        return None, ""


def chiave_pubblica() -> str:
    return _apri(config.VAPID_PRIVATE_KEY_PEM)[1]


def disponibile() -> bool:
    """Notifiche del browser (Web Push): serve la chiave VAPID."""
    return bool(chiave_pubblica())


def qualche_via() -> bool:
    """Si puo' far arrivare una notifica in qualche modo: dal browser o all'app Android (notifiche_app.py)."""
    from . import notifiche_app
    return disponibile() or notifiche_app.disponibile()


APP = "fcm:"  # le sottoscrizioni dell'app Android: «fcm:<token di Firebase>»


PC = "pc:"    # il programma di Jack sul Mac: «pc:<utente>:<id del computer>», per quel filo (collegamento_pc.avvisa)


def indirizzo_pc(username: str, pc_id: str) -> str:
    return f"{PC}{username}:{pc_id}"


def arriva(endpoint: str) -> bool:
    """La strada per quel dispositivo c'e' davvero? L'app Android vuole Firebase, il browser la chiave delle notifiche web."""
    from . import notifiche_app
    if str(endpoint).startswith(PC):
        return True
    return notifiche_app.disponibile() if str(endpoint).startswith(APP) else disponibile()


def sottoscrivi_app(username: str, token: str, sessione: dict | None = None) -> bool:
    return sottoscrivi(username, APP + token, "android", "-", sessione)


class _BackendMemoria:
    def __init__(self):
        self._sottoscrizioni: dict[str, dict] = {}  # endpoint -> {username, endpoint, p256dh, auth}

    def salva(self, username: str, endpoint: str, p256dh: str, auth: str) -> None:
        self._sottoscrizioni[endpoint] = {
            "id": str(uuid.uuid4()), "username": username,
            "endpoint": endpoint, "p256dh": p256dh, "auth": auth,
        }

    def rimuovi(self, endpoint: str) -> None:
        self._sottoscrizioni.pop(endpoint, None)

    def di(self, username: str) -> list[dict]:
        return [s for s in self._sottoscrizioni.values() if s["username"] == username]

    def iscritti(self) -> list[str]:
        return sorted({s["username"] for s in self._sottoscrizioni.values()})


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva(self, username: str, endpoint: str, p256dh: str, auth: str) -> None:
        self.client.table("push_sottoscrizioni").upsert(
            {"username": username, "endpoint": endpoint, "p256dh": p256dh, "auth": auth},
            on_conflict="endpoint",
        ).execute()

    def rimuovi(self, endpoint: str) -> None:
        self.client.table("push_sottoscrizioni").delete().eq("endpoint", endpoint).execute()

    def di(self, username: str) -> list[dict]:
        resp = self.client.table("push_sottoscrizioni").select("*").eq("username", username).execute()
        return resp.data or []

    PAGINA = 1000
    MAX_PAGINE = 200  # 200.000 dispositivi: oltre, e' ora di una tabella con una riga per persona

    def iscritti(self) -> list[str]:
        # Il database da' al massimo 1000 righe per richiesta (anche chiedendone di piu'): si legge a pezzi, in un
        # ordine fisso, se no oltre i primi 1000 dispositivi qualcuno restava sempre fuori dal giro.
        nomi: set[str] = set()
        for pagina in range(self.MAX_PAGINE):
            da = pagina * self.PAGINA
            righe = (self.client.table("push_sottoscrizioni").select("username").order("id")
                     .range(da, da + self.PAGINA - 1).execute()).data or []
            nomi.update(r["username"] for r in righe if r.get("username"))
            if len(righe) < self.PAGINA:
                break
        return sorted(nomi)


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("push_sottoscrizioni", _BackendMemoria(), ["_sottoscrizioni"])
    return _backend


_SERVIZI_PUSH = ("fcm.googleapis.com", "push.services.mozilla.com", "push.apple.com", "notify.windows.com",
                 "updates.push.services.mozilla.com", "web.push.apple.com")
# Scritto in un modo solo: nome del servizio, la porta di sempre, e nel resto solo lettere normali. Un indirizzo piu'
# fantasioso i programmi lo leggono ognuno a modo suo: chi controlla vede un sito, chi spedisce ne chiama un altro.
_INDIRIZZO_PUSH = re.compile(r"https://([a-z0-9.-]{4,200})(?::443)?/[A-Za-z0-9._~:/?&=%+,;!$'()*-]{1,1500}")
MAX_DISPOSITIVI = 20  # con le notifiche, per persona: oltre, si toglie il piu' vecchio


def indirizzo_valido(endpoint: str) -> bool:
    """Un indirizzo di notifica vero (Chrome/Android, Firefox, Safari/iPhone, Edge/Windows): se no Jack
    manderebbe richieste a qualunque indirizzo scelto da chi si iscrive, anche dentro il server."""
    trovato = _INDIRIZZO_PUSH.fullmatch(endpoint) if isinstance(endpoint, str) else None
    return bool(trovato) and any(trovato[1] == s or trovato[1].endswith("." + s) for s in _SERVIZI_PUSH)


def chiavi_valide(p256dh, auth) -> bool:
    """Le due chiavi del browser, scritte in base64: 87 e 22 lettere, qualcuna in piu' se finiscono con «=»."""
    return all(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_+/=-]{1,200}", x) for x in (p256dh, auth))


# --- le notifiche valgono finche' vale l'accesso ----------------------------------------------------------------------
# L'indirizzo a cui si mandano e' del browser (o dell'app), non di chi e' entrato: uscendo, scollegando quel dispositivo
# da lontano o cambiando la password, li' continuavano ad arrivare i promemoria e «Jack ti chiama». Ora ogni iscrizione e'
# legata all'accesso da cui e' nata, nella riga dell'utente: «_push» = {impronta dell'indirizzo: accesso}. Chiuso l'accesso
# (dispositivi.py) si spegne e passa in «_push_spente»: se la stessa persona rientra da li' le ritrova accese (`riprendi`),
# chiunque altro no. Un accesso in quell'elenco e' uno a cui il browser aveva cambiato indirizzo: quello nuovo vale.
_LEGATE_DAL = 1_798_070_400          # 24/12/2026: le iscrizioni di prima non dicono da quale accesso vengono...
_SENZA_ACCESSO_FINO_AL = 1_801_440_000  # ...e valgono fino al 1/2/2027. Aprendo Jack la pagina le lega da sola.
_ACCESSO_IGNOTO = "?"
_MAX_SPENTE = 2 * MAX_DISPOSITIVI


def _impronta(endpoint: str) -> str:
    return hashlib.sha256(str(endpoint).encode()).hexdigest()[:24]


def _vale(d: dict, endpoint: str) -> bool:
    """L'accesso da cui e' nata l'iscrizione e' ancora aperto? d: la riga interna dell'utente."""
    impronta = _impronta(endpoint)
    accesso = (d.get("_push") or {}).get(impronta)
    if accesso:
        return accesso not in (d.get("_revocati") or [])
    return (impronta not in (d.get("_push_spente") or []) and time.time() < _SENZA_ACCESSO_FINO_AL
            and float(d.get("_sessioni_chiuse_fino") or 0) < _LEGATE_DAL)


def sottoscrivi(username: str, endpoint: str, p256dh: str, auth: str, sessione: dict | None = None) -> bool:
    """sessione: l'accesso che le chiede (auth.get_session). False se intanto e' stato chiuso: niente da salvare."""
    from . import dispositivi
    presenti = [s["endpoint"] for s in tutte(username)]
    if endpoint not in presenti:
        for vecchio in presenti[:max(0, len(presenti) + 1 - MAX_DISPOSITIVI)]:
            _ottieni_backend().rimuovi(vecchio)
            presenti.remove(vecchio)
    vive, chi, rifiutata = {_impronta(e) for e in presenti}, _impronta(endpoint), []

    def lega(d: dict) -> None:
        rifiutata.clear()
        if sessione is not None and (not sessione or dispositivi.accesso_chiuso(d, sessione)):  # chiuso mentre la richiesta era per strada
            rifiutata.append(True)
            return
        legate = {i: a for i, a in (d.get("_push") or {}).items() if i in vive}
        d["_push"] = {**legate, chi: (sessione or {}).get("s") or _ACCESSO_IGNOTO}
        if spente := [x for x in d.get("_push_spente") or [] if x not in (chi, d["_push"][chi])]:
            d["_push_spente"] = spente
        else:
            d.pop("_push_spente", None)

    preferenze.aggiorna_interni(username, lega)
    if rifiutata:
        return False
    _ottieni_backend().salva(username, endpoint, p256dh, auth)
    return True


def riprendi(username: str, endpoint: str, p256dh: str, auth: str, sessione: dict, vecchia: str = "") -> bool:
    """La pagina si e' aperta in un browser che aveva le notifiche: se le aveva accese questa persona tornano accese. A chi
    e' entrato dopo nello stesso browser no: deve volerle.
    vecchia: l'indirizzo che il browser ha appena lasciato per questo (la chiave del server e' cambiata): qui si toglie."""
    d = preferenze.interni(username)
    sue = {*(d.get("_push") or {}), *(d.get("_push_spente") or [])}
    if (sue.isdisjoint((_impronta(endpoint), _impronta(vecchia), sessione.get("s")))
            and all(s["endpoint"] not in (endpoint, vecchia) for s in tutte(username))):
        return False
    if not sottoscrivi(username, endpoint, p256dh, auth, sessione):
        return False
    if vecchia and vecchia != endpoint and any(s["endpoint"] == vecchia for s in tutte(username)):  # solo una sua
        annulla_sottoscrizione(vecchia, username)
    return True


def qui(d: dict, accesso: str | None) -> bool:
    """Questo accesso ha le notifiche accese? d: la riga interna dell'utente."""
    return bool(accesso) and accesso in (d.get("_push") or {}).values()


def scollega(d: dict, accesso: str | None, altre: list[str] = ()) -> None:
    """Dentro la scrittura che chiude un accesso (None: tutti): le sue notifiche si spegnono nello stesso istante.
    altre: indirizzi mai legati a un accesso, che si spengono solo chiudendo tutto."""
    legate = d.get("_push") or {}
    via = [i for i, a in legate.items() if accesso is None or a == accesso] + [_impronta(e) for e in altre]
    if via:
        d["_push"] = {i: a for i, a in legate.items() if i not in via}
        d["_push_spente"] = ([x for x in d.get("_push_spente") or [] if x not in via] + list(dict.fromkeys(via)))[-_MAX_SPENTE:]


def togli_spente(username: str) -> None:
    """Dopo aver chiuso un accesso: via anche le righe. Se il database non risponde fa niente: `manda` le salta e ci riprova."""
    try:
        sottoscrizioni_di(username, pulisci=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[notifiche] iscrizioni spente non ancora tolte: {type(exc).__name__}", flush=True)


def annulla_sottoscrizione(endpoint: str, username: str = "", morta: bool = False) -> None:
    """Via un'iscrizione: spenta da chi l'aveva accesa o (morta) da un indirizzo che non risponde piu': allora ci si ricorda
    da quale accesso veniva (o, se non si sa, quale indirizzo era), e aprendo Jack da li' tornano accese."""
    _ottieni_backend().rimuovi(endpoint)
    if not username:
        return
    chi = _impronta(endpoint)

    def dimentica(d: dict) -> None:
        legate = dict(d.get("_push") or {})
        accesso = legate.pop(chi, None)
        spente = [x for x in d.get("_push_spente") or [] if x not in (chi, accesso)]
        if morta:
            spente.append(accesso if accesso and accesso != _ACCESSO_IGNOTO else chi)
        for chiave, valore in (("_push", legate), ("_push_spente", spente[-_MAX_SPENTE:])):
            if valore:
                d[chiave] = valore
            else:
                d.pop(chiave, None)

    preferenze.aggiorna_interni(username, dimentica)


def tutte(username: str) -> list[dict]:
    """Ogni riga dell'utente, anche quelle spente e non ancora tolte."""
    return _ottieni_backend().di(username)


def sottoscrizioni_di(username: str, pulisci: bool = False) -> list[dict]:
    """I dispositivi dove le notifiche arrivano adesso. pulisci: le altre righe si tolgono."""
    righe = tutte(username)
    if not righe:
        return []
    d = preferenze.interni(username)
    buone = [s for s in righe if _vale(d, s.get("endpoint") or "")]
    if pulisci and len(buone) < len(righe):
        spente = [s["endpoint"] for s in righe if s not in buone]
        preferenze.aggiorna_interni(username, lambda x: scollega(x, "", spente))  # chi rientra da li' le ritrova
        for endpoint in spente:
            _ottieni_backend().rimuovi(endpoint)
    return buone


def iscritti() -> list[str]:
    """Chi ha almeno un dispositivo con le notifiche (per Jack che si fa vivo da solo, app/proattivo.py)."""
    return _ottieni_backend().iscritti()


_ATTESA = 24 * 3600     # quanto aspetta una notifica un telefono spento o senza rete. Senza dirlo e' zero, e Apple la rifiuta
_ATTESA_CHIAMATA = 60   # «Jack ti chiama» (come notifiche_app.py): o squilla adesso, o non serve piu'
_firme: dict[tuple, tuple[float, dict]] = {}
_dette: dict[str, float] = {}


def _firma(servizio: str) -> dict:
    """L'intestazione con cui il servizio di notifiche riconosce il server. Vale 12 ore e si riusa per 6: Apple chiede di
    non rifarla a ogni notifica."""
    chiave, pubblica = _apri(config.VAPID_PRIVATE_KEY_PEM)
    fino, firma = _firme.get((pubblica, servizio), (0, {}))
    if time.time() > fino:
        sito = urlsplit(config.SITE_URL)  # chi manda: un indirizzo vero, se no Apple rifiuta tutto
        chi = (f"mailto:{config.VAPID_CONTACT_EMAIL}" if config.VAPID_CONTACT_EMAIL
               else f"https://{sito.hostname}" if sito.scheme == "https" else "mailto:jack@localhost")
        firma = chiave.sign({"sub": chi, "aud": f"https://{servizio}", "exp": int(time.time()) + 12 * 3600})
        if len(_firme) > 200:
            _firme.clear()
        _firme[pubblica, servizio] = (time.time() + 6 * 3600, firma)
    return firma


def _nel_diario(cosa: str) -> None:
    """Una consegna andata male si legge nei log del server (mai indirizzi o nomi): prima falliva tutto in silenzio. La
    stessa riga al massimo una volta l'ora, perche' un promemoria si riprova ogni minuto."""
    if time.time() - _dette.get(cosa, 0) > 3600:
        if len(_dette) > 200:
            _dette.clear()
        _dette[cosa] = time.time()
        print(f"[notifiche] {cosa}", flush=True)


def _al_browser(s: dict, titolo: str, corpo: str, url: str, extra: dict | None) -> str:
    """Come notifiche_app.manda: «ok», «non valido» (quell'indirizzo non serve piu') o «» (non e' andata, si riprova)."""
    from pywebpush import WebPushException, webpush
    servizio = _INDIRIZZO_PUSH.fullmatch(s["endpoint"])[1]
    try:
        webpush(subscription_info={"endpoint": s["endpoint"], "keys": {"p256dh": s["p256dh"], "auth": s["auth"]}},
                data=json.dumps({"titolo": titolo, "corpo": corpo, "url": url, **(extra or {})}),
                headers={**_firma(servizio), "Urgency": "high"},
                ttl=_ATTESA_CHIAMATA if (extra or {}).get("chiamata") else _ATTESA,
                timeout=10)  # un servizio che non risponde non deve fermare i promemoria di tutti
        return "ok"
    except WebPushException as exc:
        codice, detto = getattr(exc.response, "status_code", None), str(getattr(exc.response, "text", None) or exc.message)
        if codice in (404, 410):
            return "non valido"
        # Anche un'iscrizione nata con un'altra chiave finisce qui, e non si toglie: la sostituisce la pagina quando Jack si
        # riapre (static/avvisi.js). Toglierla da qui sarebbe pericoloso: un secondo server sullo stesso database, con una
        # chiave sua, spegnerebbe le notifiche a tutti.
        _nel_diario(f"{servizio}: {codice or 'non spedita'}, {' '.join(detto.split())[:120]}")
    except Exception as exc:  # noqa: BLE001 - un dispositivo irraggiungibile non deve bloccare la notifica agli altri
        _nel_diario(f"{servizio}: {type(exc).__name__}")
    return ""


def _per_pc(titolo: str, corpo: str, url: str, extra: dict | None) -> dict:
    """Come static/sw.js: la notifica di «Jack ti chiama», toccata, apre la chiamata gia' risposta."""
    extra = extra or {}
    chiamata = bool(extra.get("chiamata"))
    if chiamata:
        url = f"/chat?chiamata={quote(str(extra.get('codice') or corpo or ''), safe='')}&risposto=1"
    return {"titolo": str(titolo or "Jack")[:120], "corpo": str(corpo or "")[:500], "url": url if str(url).startswith("/") else "/chat",
            "segno": "jack-chiamata" if chiamata else str(extra.get("tag") or "")[:100]}


def manda(username: str, titolo: str, corpo: str, url: str = "/", extra: dict | None = None) -> int:
    """Manda la notifica a tutti i dispositivi con cui l'utente si e' sottoscritto.
    Ritorna quante sono state mandate con successo. Una sottoscrizione scaduta/non
    piu' valida (l'utente ha disinstallato l'app, revocato il permesso...) viene
    rimossa da sola, senza far fallire le altre."""
    from . import ambiente_prova, collegamento_pc, notifiche_app
    web, app = disponibile(), notifiche_app.disponibile()
    pc = bool(collegamento_pc._AGENTI.get(username))
    if not (web or app or pc):
        return 0
    if not ambiente_prova.notifica_permessa(username):  # Jack di prova: solo all'account con l'email EMAIL_PROVA
        print(f"[prova] notifica non mandata: «{titolo}»", flush=True)
        return 0
    inviate = 0
    for s in sottoscrizioni_di(username, pulisci=True):
        if str(s.get("endpoint", "")).startswith(APP):  # l'app Android: Firebase, anche ad app chiusa
            if not app:
                continue
            esito = notifiche_app.manda(s["endpoint"][len(APP):], titolo, corpo, url, extra)
        elif str(s.get("endpoint", "")).startswith(PC):
            esito = collegamento_pc.avvisa(username, s["endpoint"].rsplit(":", 1)[-1], _per_pc(titolo, corpo, url, extra))
        elif not web:
            continue
        elif not indirizzo_valido(s.get("endpoint")):  # salvato prima che il controllo fosse cosi' stretto
            annulla_sottoscrizione(s["endpoint"], username)
            continue
        else:
            esito = _al_browser(s, titolo, corpo, url, extra)
        if esito == "ok":
            inviate += 1
        elif esito == "non valido":
            annulla_sottoscrizione(s["endpoint"], username, morta=True)
    return inviate
