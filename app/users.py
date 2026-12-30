"""Gli account di Jack. Sono tutti uguali: ognuno si registra da solo con nome utente,
email e password (vedi registra). Non ci sono ruoli, inviti ne' una gestione degli
account dall'app: chi gestisce il servizio interviene, se serve, dal database.

Un account si puo' fermare mettendo stato = 'bloccato' direttamente nel database (per
esempio per un abuso): l'accesso viene rifiutato. Email di recupero e reset password.

Stesso pattern a doppio backend di storage.py: Supabase se configurato, altrimenti un
dizionario in memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import base64
import hashlib
import re
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

import bcrypt

from . import config, persistenza_locale

RESET_VALIDO_ORE = 1


def _ora() -> datetime:
    return datetime.now(timezone.utc)


def _ora_iso() -> str:
    return _ora().isoformat()


def _parse(dt) -> datetime | None:
    if not dt:
        return None
    if isinstance(dt, datetime):
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(dt)


# bcrypt guarda solo i primi 72 byte: una frase lunga valeva quanto il suo inizio, senza dirlo. Dal 20/12/2026 la
# password passa prima da SHA-256 (44 byte in base64) e conta tutta; gli hash di prima (senza «j1$») restano validi.
_PREFISSO = "j1$"


def _prepara(testo: str) -> bytes:
    return base64.b64encode(hashlib.sha256(testo.encode("utf-8")).digest())


def _hash_password(password: str) -> str:
    return _PREFISSO + bcrypt.hashpw(_prepara(password), bcrypt.gensalt()).decode("utf-8")


def _controlla_hash(testo: str, hash_salvato: str | None) -> bool:
    if not hash_salvato:
        return False
    try:
        if hash_salvato.startswith(_PREFISSO):
            return bcrypt.checkpw(_prepara(testo), hash_salvato[len(_PREFISSO):].encode("utf-8"))
        return bcrypt.checkpw(testo.encode("utf-8")[:72], hash_salvato.encode("utf-8"))
    except ValueError:
        return False


def impronta_reset(token: str) -> str:
    """Nel database resta solo l'impronta del link per la password: chi legge il database non puo' usarlo."""
    return hashlib.sha256(("reset|" + token).encode()).hexdigest()


def e_bloccato(u: dict) -> bool:
    return u.get("stato") == "bloccato"


_BLOCCATI: dict[str, tuple[float, bool]] = {}  # utente -> (fino a quando vale la risposta, bloccato?)


def bloccato_in_memoria(username: str, margine: float = 0.0) -> bool:
    """bloccato_da_poco risponderebbe senza leggere il database (anche tra `margine` secondi)?"""
    return not username or time.monotonic() + margine < _BLOCCATI.get(username, (0.0, False))[0]


def bloccato_da_poco(username: str, per_entrare: bool = False) -> bool:
    """A ogni richiesta: l'account e' bloccato (anche a mano nel database, senza passare da Jack)? Si rilegge al
    massimo ogni 5 minuti per utente; se il database non risponde vale l'ultima risposta. Se non ce n'e' una, una pagina
    pubblica si vede lo stesso; per un accesso (per_entrare) invece l'errore arriva a chi chiama (vedi dispositivi.revocato)."""
    if not username:
        return False
    fino, bloccato = _BLOCCATI.get(username, (0.0, False))
    if time.monotonic() < fino:
        return bloccato
    try:
        u = ottieni_utente(username)
    except Exception:  # noqa: BLE001
        if per_entrare and username not in _BLOCCATI:
            raise
        return bloccato
    bloccato = bool(u) and e_bloccato(u)
    if len(_BLOCCATI) > 20000:
        _BLOCCATI.clear()
    _BLOCCATI[username] = (time.monotonic() + 300, bloccato)
    return bloccato


LINK_CONFERMA = ("conferma_token", "conferma_scade", "email_in_attesa")
LINK_PASSWORD = ("reset_token", "reset_scade")
# Cambiata la password o l'email, il link «scegli la password» chiesto prima non serve piu': si annulla nella stessa scrittura.
SENZA_LINK_PASSWORD = dict.fromkeys(LINK_PASSWORD)


class _BackendMemoria:
    def __init__(self):
        self._utenti: dict[str, dict] = {}

    def registra(self, username: str, email: str, password_hash: str | None, confermata: bool) -> dict:
        u = {
            "username": username,
            "password_hash": password_hash,
            "deve_cambiare_password": False,
            "email": email,
            "email_confermata": confermata,
            "stato": "attivo",
            "creato_da": "registrazione",
            "reset_token": None,
            "reset_scade": None,
            "created_at": _ora_iso(),
        }
        self._utenti[username] = u
        return dict(u)

    def ottieni_utente(self, username: str) -> dict | None:
        u = self._utenti.get(username)
        return dict(u) if u else None

    def trova_per(self, campo: str, valore: str) -> dict | None:
        for u in self._utenti.values():
            if u.get(campo) == valore:
                return dict(u)
        return None

    def aggiorna(self, username: str, campi: dict) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u.update(campi)
        return True

    def cerca(self, testo: str, limite: int = 20) -> list[dict]:
        t = testo.lower()
        trovati = [dict(u) for u in self._utenti.values()
                   if not t or t in u["username"].lower() or t in str(u.get("email") or "").lower()]
        return sorted(trovati, key=lambda u: u.get("created_at") or "", reverse=True)[:limite]

    def conta(self, dal: str = "") -> int:
        return sum(1 for u in self._utenti.values() if not dal or (u.get("created_at") or "") >= dal)

    def trova_da_email(self, email: str) -> dict | None:
        for u in self._utenti.values():
            if u.get("email") and u["email"].lower() == email.lower():
                return dict(u)
        return None

    def elimina_utente(self, username: str) -> bool:
        return self._utenti.pop(username, None) is not None

    def imposta_email(self, username: str, email: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u.update(email=email, **SENZA_LINK_PASSWORD)
        return True

    def genera_reset(self, username: str) -> str | None:
        u = self._utenti.get(username)
        if not u:
            return None
        token = secrets.token_urlsafe(24)
        u["reset_token"] = impronta_reset(token)
        u["reset_scade"] = (_ora() + timedelta(hours=RESET_VALIDO_ORE)).isoformat()
        return token

    def consuma_reset(self, token: str) -> str | None:
        for u in self._utenti.values():
            # Solo l'impronta: se valesse anche il valore salvato com'e', chi legge il database lo userebbe come link.
            if u.get("reset_token") and u.get("reset_token") == impronta_reset(token):
                if _parse(u["reset_scade"]) <= _ora():
                    return None
                u["reset_token"] = None
                u["reset_scade"] = None
                return u["username"]
        return None

    def imposta_password(self, username: str, password: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u.update(password_hash=_hash_password(password), deve_cambiare_password=False, **SENZA_LINK_PASSWORD)
        return True

    def imposta_pin(self, username: str, pin: str) -> bool:
        u = self._utenti.get(username)
        if not u:
            return False
        u["pin_hash"] = _hash_password(pin)
        return True

    def verifica_pin(self, username: str, pin: str) -> bool:
        u = self._utenti.get(username)
        return _controlla_hash(pin, u.get("pin_hash") if u else None)

    def ha_pin(self, username: str) -> bool:
        u = self._utenti.get(username)
        return bool(u and u.get("pin_hash"))

    def verifica_password(self, username: str, password: str) -> bool:
        u = self._utenti.get(username)
        return _controlla_hash(password, u.get("password_hash") if u else None)


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def registra(self, username: str, email: str, password_hash: str | None, confermata: bool) -> dict:
        resp = (
            self.client.table("users")
            .insert({
                "username": username,
                "email": email,
                "email_confermata": confermata,
                "password_hash": password_hash,
                "deve_cambiare_password": False,
                "creato_da": "registrazione",
                "limite_messaggi_giorno": None,
            })
            .execute()
        )
        return resp.data[0]

    def ottieni_utente(self, username: str) -> dict | None:
        resp = self.client.table("users").select("*").eq("username", username).limit(1).execute()
        righe = resp.data or []
        return righe[0] if righe else None

    def trova_per(self, campo: str, valore: str) -> dict | None:
        resp = self.client.table("users").select("*").eq(campo, valore).limit(1).execute()
        righe = resp.data or []
        return righe[0] if righe else None

    def aggiorna(self, username: str, campi: dict) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update(campi).eq("username", username).execute()
        return True

    def cerca(self, testo: str, limite: int = 20) -> list[dict]:
        q = self.client.table("users").select("*")
        if testo:
            # Solo caratteri sicuri dentro il filtro di PostgREST (virgole e parentesi lo romperebbero).
            t = re.sub(r"[^A-Za-z0-9@._+-]", "", testo)
            q = q.or_(f"username.ilike.*{t}*,email.ilike.*{t}*")
        return q.order("created_at", desc=True).limit(limite).execute().data or []

    def conta(self, dal: str = "") -> int:
        q = self.client.table("users").select("username", count="exact")
        if dal:
            q = q.gte("created_at", dal)
        return q.limit(1).execute().count or 0

    def trova_da_email(self, email: str) -> dict | None:
        # In ILIKE «_» e «%» (e per PostgREST «*») valgono «qualsiasi carattere»: senza protezione
        # mario_rossi@... trovava anche mario.rossi@... Si cerca col jolly spento e si confronta per intero.
        modello = re.sub(r"([\\%_])", r"\\\1", email)
        resp = self.client.table("users").select("*").ilike("email", modello).limit(20).execute()
        for riga in resp.data or []:
            if str(riga.get("email") or "").lower() == email.lower():
                return riga
        return None

    def elimina_utente(self, username: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").delete().eq("username", username).execute()
        return True

    def imposta_email(self, username: str, email: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update({"email": email, **SENZA_LINK_PASSWORD}).eq("username", username).execute()
        return True

    def genera_reset(self, username: str) -> str | None:
        if not self.ottieni_utente(username):
            return None
        token = secrets.token_urlsafe(24)
        scade = (_ora() + timedelta(hours=RESET_VALIDO_ORE)).isoformat()
        self.client.table("users").update({"reset_token": impronta_reset(token), "reset_scade": scade}).eq(
            "username", username
        ).execute()
        return token

    def consuma_reset(self, token: str) -> str | None:
        # Solo l'impronta (i link di prima del 20/12/2026, salvati in chiaro, valevano un'ora: sono scaduti). Se valesse
        # anche il valore salvato com'e', chi legge il database userebbe l'impronta stessa come link.
        resp = self.client.table("users").select("*").eq("reset_token", impronta_reset(token)).limit(1).execute()
        righe = resp.data or []
        if not righe or _parse(righe[0]["reset_scade"]) <= _ora():
            return None
        self.client.table("users").update({"reset_token": None, "reset_scade": None}).eq(
            "username", righe[0]["username"]
        ).execute()
        return righe[0]["username"]

    def imposta_password(self, username: str, password: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update(
            {"password_hash": _hash_password(password), "deve_cambiare_password": False, **SENZA_LINK_PASSWORD}
        ).eq("username", username).execute()
        return True

    def imposta_pin(self, username: str, pin: str) -> bool:
        if not self.ottieni_utente(username):
            return False
        self.client.table("users").update({"pin_hash": _hash_password(pin)}).eq("username", username).execute()
        return True

    def verifica_pin(self, username: str, pin: str) -> bool:
        u = self.ottieni_utente(username)
        return _controlla_hash(pin, u.get("pin_hash") if u else None)

    def ha_pin(self, username: str) -> bool:
        u = self.ottieni_utente(username)
        return bool(u and u.get("pin_hash"))

    def verifica_password(self, username: str, password: str) -> bool:
        u = self.ottieni_utente(username)
        return _controlla_hash(password, u.get("password_hash") if u else None)


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        from .cache_breve import Cache

        # Si rilegge tante volte per messaggio: qualche secondo di memoria evita i viaggi in rete.
        # Chi legge soltanto non butta la memoria; chi cambia un solo account butta solo quello.
        _backend = Cache(_BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY)), {"ottieni_utente"},
                         scritture_per_chiave={"registra", "aggiorna", "elimina_utente", "imposta_email", "genera_reset",
                                               "imposta_password", "imposta_pin"},
                         passanti={"trova_per", "cerca", "conta", "trova_da_email", "verifica_password", "verifica_pin",
                                   "ha_pin"})
    else:
        _backend = persistenza_locale.collega("utenti", _BackendMemoria(), ["_utenti"])
    return _backend


def username_valido(username: str) -> str | None:
    """None se va bene, altrimenti il motivo (detto in modo semplice)."""
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,30}", username or ""):
        return "Il nome utente deve avere da 3 a 30 caratteri: lettere, numeri, punto, trattino o trattino basso (niente spazi)."
    return None


# Quello che nessun servizio email accetta si ferma qui: virgole, <>, due punti di fila o all'inizio e alla fine.
_RE_EMAIL = re.compile(r"^(?!\.)(?!.*\.\.)[^@\s,;:<>()\[\]\"\\]{1,64}(?<!\.)@(?!-)[^@\s,;:<>()\[\]\"\\]+\.[A-Za-z]{2,}$")


def email_valida(email: str) -> bool:
    return 0 < len(email or "") <= 254 and bool(_RE_EMAIL.match(email))


class EmailGiaUsata(ValueError):
    """Due registrazioni con la stessa email nello stesso istante: il database (indice unico) ne tiene una."""


def registra(username: str, email: str, password: str | None, confermata: bool = False) -> dict:
    """Crea un account nuovo. Chi chiama ha gia' controllato nome, email e password.
    Senza password (entrato con Google o Apple) si accede solo da li', finche' non ne sceglie
    una con "Password dimenticata?". confermata = l'email e' gia' sicuramente sua."""
    return _registra(username, email, _hash_password(password) if password else None, confermata)


def _registra(username: str, email: str, password_hash: str | None, confermata: bool) -> dict:
    """Come registra, con l'impronta della password gia' calcolata."""
    try:
        # Senza email (Google/Apple non l'hanno data verificata) si salva «nessuna», non una stringa vuota: l'indice
        # del database ammette una sola email uguale, e la seconda persona senza email finiva nell'account della prima.
        return _ottieni_backend().registra(username, email or None, password_hash, confermata)
    except Exception as exc:  # noqa: BLE001
        testo = str(exc).lower()
        if "23505" in testo or "duplicate" in testo:
            raise EmailGiaUsata("Esiste già un account con questa email.") from exc
        raise


def email_confermata(u: dict) -> bool:
    """Gli account di prima della conferma (valore assente) contano come confermati."""
    return u.get("email_confermata") is not False


CONFERMA_VALIDA_ORE = 24
# Come per il link della password: nel database resta solo l'impronta del link di conferma (con «c1$» davanti), cosi'
# chi legge il database non puo' usarlo. Fino al 20/12/2026 il link era salvato in chiaro: quelli gia' mandati valgono
# 24 ore e si accettano ancora fino alla fine dell'anno, poi basta.
_PREFISSO_CONFERMA = "c1$"
_FINE_CONFERME_IN_CHIARO = datetime(2027, 1, 1, tzinfo=timezone.utc)


def impronta_conferma(token: str) -> str:
    return _PREFISSO_CONFERMA + hashlib.sha256(("conferma|" + token).encode()).hexdigest()


def _da_conferma(token: str) -> dict | None:
    """L'account a cui appartiene il link di conferma, se c'e'."""
    b = _ottieni_backend()
    u = b.trova_per("conferma_token", impronta_conferma(token))
    if not u and "$" not in token and _ora() < _FINE_CONFERME_IN_CHIARO:
        u = b.trova_per("conferma_token", token)  # link di prima: salvato com'era (un'impronta, col «$», qui non passa)
    return u


def nuova_conferma(username: str, email_in_attesa: str | None = None) -> str:
    """Link per confermare l'email. Con email_in_attesa l'email dell'account cambia solo
    quando la persona apre il link arrivato al nuovo indirizzo."""
    token = secrets.token_urlsafe(24)
    _ottieni_backend().aggiorna(username, {
        "conferma_token": impronta_conferma(token),
        "conferma_scade": (_ora() + timedelta(hours=CONFERMA_VALIDA_ORE)).isoformat(),
        "email_in_attesa": email_in_attesa,
    })
    return token


def link_di(username: str, *campi: str) -> dict:
    """I campi di un link (LINK_CONFERMA, LINK_PASSWORD) come sono adesso: se l'email col link nuovo non parte si rimettono (rimetti_link)."""
    u = _ottieni_backend().ottieni_utente(username) or {}
    return {campo: u.get(campo) for campo in campi}


def rimetti_link(username: str, prima: dict, token: str) -> None:
    """L'email con `token` non e' partita: torna a valere il link di prima, quello che la persona ha gia'. Se intanto ne e' nato un altro, o
    questo e' stato usato o annullato, non si tocca niente."""
    campo = "conferma_token" if "conferma_token" in prima else "reset_token"
    impronta = impronta_conferma(token) if campo == "conferma_token" else impronta_reset(token)
    b = _ottieni_backend()
    if (b.ottieni_utente(username) or {}).get(campo) == impronta:
        b.aggiorna(username, prima)


def consuma_conferma(token: str) -> tuple[str | None, str]:
    """(nome utente, "ok") se il link e' buono, altrimenti (None, motivo)."""
    if not token:
        return None, "link-scaduto"
    b = _ottieni_backend()
    u = _da_conferma(token)
    if not u or not _parse(u.get("conferma_scade")) or _parse(u["conferma_scade"]) <= _ora():
        return None, "link-scaduto"
    campi = {"conferma_token": None, "conferma_scade": None, "email_in_attesa": None, "email_confermata": True}
    nuova = u.get("email_in_attesa")
    if nuova:
        altro = b.trova_da_email(nuova)
        if altro and altro["username"] != u["username"]:
            b.aggiorna(u["username"], {"conferma_token": None, "conferma_scade": None, "email_in_attesa": None})
            return None, "email-occupata"
        campi.update(email=nuova, **SENZA_LINK_PASSWORD)
    b.aggiorna(u["username"], campi)
    return u["username"], "ok"


def conferma_di(token: str) -> tuple[str | None, str]:
    """(nome utente, email nuova se e' un cambio di email) del link di conferma, se vale ancora. Il link resta buono."""
    u = _da_conferma(token) if token else None
    if not u or not _parse(u.get("conferma_scade")) or _parse(u["conferma_scade"]) <= _ora():
        return None, ""
    return u["username"], str(u.get("email_in_attesa") or "")


def lascia_conferma(username: str) -> None:
    """Il link di conferma non vale piu', e l'email nuova che aspettava si dimentica."""
    _ottieni_backend().aggiorna(username, {"conferma_token": None, "conferma_scade": None, "email_in_attesa": None})


def cambio_in_attesa(token: str) -> tuple[str, str] | None:
    """(email di adesso, email nuova) se il link e' quello di un cambio di email ancora valido."""
    if not token:
        return None
    u = _da_conferma(token)
    if not u or not u.get("email_in_attesa"):
        return None
    return str(u.get("email") or ""), str(u["email_in_attesa"])


def segna_email_confermata(username: str) -> None:
    _ottieni_backend().aggiorna(username, {"email_confermata": True})


def nome_da_email(email: str) -> str:
    """Un nome utente libero ricavato dall'email (serve dentro Jack, la persona usa l'email):
    mario.rossi@gmail.com -> mario.rossi, poi mario.rossi2, mario.rossi3..."""
    base = re.sub(r"[^A-Za-z0-9._-]", "", email.split("@")[0])[:24].strip("._-").lower()
    if len(base) < 3:
        base = (base + "utente")[:24]
    # Mai un nome riservato (amministratori, piani regalati): chi si registrava con <nome di un amministratore>@qualsiasi.it
    # diventava amministratore con Max gratis, perche' quei privilegi sono legati al nome utente.
    from . import piani
    riservati = piani._amministratori() | set(piani._assegnati()) | {"jack"}  # «jack» e' Jack nelle chat del Team
    if base.startswith("banco_"):  # i nomi del banco di prova non contano crediti: mai a una persona
        base = "utente_" + base
    nome, n = base, 1
    if nome in riservati:
        n, nome = 2, f"{base}2"
    from . import dispositivi  # i nomi degli account eliminati non tornano mai liberi (sessioni e prova rimaste)
    while ottieni_utente(nome) or nome in riservati or dispositivi.nome_eliminato(nome):
        n += 1
        nome = f"{base}{n}"
    return nome


_serratura_nomi = threading.Lock()


def registra_con_nome_libero(email: str, password: str | None, confermata: bool = False, per_nome: str = "") -> str:
    """Sceglie un nome utente libero (nome_da_email) e crea l'account, tutto insieme, e ritorna il nome: due
    iscrizioni nello stesso istante (mario@a.it e mario@b.it) non devono ricevere lo stesso nome. per_nome: da cosa
    ricavare il nome quando l'email manca (Google o Apple senza email verificata). Legge e scrive il database:
    dalle rotte async va chiamata con asyncio.to_thread."""
    # Il calcolo della password (lento apposta) si fa PRIMA, fuori dalla serratura: chi si iscrive nello stesso
    # momento aspetta solo le due letture e la scrittura, non anche quel calcolo.
    password_hash = _hash_password(password) if password else None
    with _serratura_nomi:
        nome = nome_da_email(per_nome or email)
        _registra(nome, email, password_hash, confermata)
        return nome


# Accesso con Google o Apple: l'identificativo fisso che danno per ogni persona.
CAMPI_ACCESSO = {"google": "google_sub", "apple": "apple_sub"}


def trova_da_accesso(fornitore: str, identificativo: str) -> dict | None:
    return _ottieni_backend().trova_per(CAMPI_ACCESSO[fornitore], identificativo)


def scollega_accesso(username: str, fornitore: str) -> bool:
    return _ottieni_backend().aggiorna(username, {CAMPI_ACCESSO[fornitore]: None})


def ha_password(u: dict) -> bool:
    return bool(u.get("password_hash"))


def collega_accesso(username: str, fornitore: str, identificativo: str, togli_password: bool = False) -> bool:
    """Collega Google/Apple all'account. togli_password: l'account aveva un'email mai
    confermata, quindi la password poteva averla scelta chiunque: si toglie."""
    campi = {CAMPI_ACCESSO[fornitore]: identificativo, "email_confermata": True}
    if togli_password:
        campi["password_hash"] = None
    return _ottieni_backend().aggiorna(username, campi)


def ottieni_utente(username: str) -> dict | None:
    return _ottieni_backend().ottieni_utente(username)


def cerca(testo: str, limite: int = 20) -> list[dict]:
    """Per il gestionale: utenti il cui nome o email contiene il testo (i piu' recenti prima)."""
    return _ottieni_backend().cerca((testo or "").strip()[:80], limite)


def conta(dal: str = "") -> int:
    """Quanti account (dal: solo quelli creati da quella data ISO in poi)."""
    return _ottieni_backend().conta(dal)


def imposta_stato(username: str, stato: str) -> bool:
    """«attivo» o «bloccato» (sospeso: non entra piu')."""
    _BLOCCATI.pop(username, None)
    return _ottieni_backend().aggiorna(username, {"stato": stato})


def trova_da_email(email: str) -> dict | None:
    # Mai «l'account con l'email vuota»: chi non ha un'email (Google/Apple senza email verificata) non lo trova nessuno.
    email = (email or "").strip()
    return _ottieni_backend().trova_da_email(email) if email else None


def elimina_utente(username: str) -> bool:
    return _ottieni_backend().elimina_utente(username)


def imposta_email(username: str, email: str) -> bool:
    return _ottieni_backend().imposta_email(username, (email or "").strip() or None)  # vuota = nessuna (vedi registra)


def genera_reset(username: str) -> str | None:
    return _ottieni_backend().genera_reset(username)


def consuma_reset(token: str) -> str | None:
    return _ottieni_backend().consuma_reset(token)


def imposta_password(username: str, password: str) -> bool:
    return _ottieni_backend().imposta_password(username, password)


def verifica_password(username: str, password: str) -> bool:
    return _ottieni_backend().verifica_password(username, password)


def imposta_pin(username: str, pin: str) -> bool:
    return _ottieni_backend().imposta_pin(username, pin)


def verifica_pin(username: str, pin: str) -> bool:
    return _ottieni_backend().verifica_pin(username, pin)


def ha_pin(username: str) -> bool:
    return _ottieni_backend().ha_pin(username)
