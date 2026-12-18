"""Archivio dei media generati da Jack (immagini e brevi video) E degli allegati che
l'utente carica in chat (foto, video, audio, documenti): stesso archivio per entrambi,
così anche un allegato caricato resta visibile/riproducibile riaprendo la conversazione,
invece di sparire dopo quella singola risposta (vedi main.py, _chat_core).

Accesso per id tramite l'endpoint /media/{nome}.

Dove stanno:
- con l'archivio Cloudflare R2 acceso (archivio.py) tutti i file nuovi vanno li': id «r…», che dicono
  di chi e' il file (un codice segreto ricavato dal nome utente) e se si cancella da solo dopo un giorno
  («rb…», i video del piano Gratis). /media/<id> manda a un indirizzo firmato di R2.
- altrimenti, come prima: tabella 'media' di Supabase in base64, o in memoria (si perdono al riavvio).

Dei documenti, degli audio e dei video Jack salva anche il TESTO (contenuto, trascrizione) accanto al
file: cosi' puo' rileggerlo nei messaggi dopo (strumento leggi_allegato) senza riaprire il file.
I media NON vengono rimandati al modello AI nelle conversazioni successive: nei messaggi salvati
resta solo un link breve (/media/{id}.ext), non l'immagine intera, per non sprecare contesto/token.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import threading
import time
import uuid
from datetime import datetime, timezone

from . import archivio, config, persistenza_locale

ESTENSIONE = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
    "video/mp4": "mp4",
    "video/webm": "webm",
    "video/quicktime": "mov",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/ogg": "ogg",
    "audio/mp4": "m4a",
    "audio/webm": "weba",
    "application/pdf": "pdf",
    "text/plain": "txt",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
    # Altri formati di telefoni e computer: senza, un video .mkv o un audio .aac finivano tra i file sconosciuti.
    "image/heic": "heic",
    "image/heif": "heif",
    "image/avif": "avif",
    "image/bmp": "bmp",
    "video/x-matroska": "mkv",
    "video/x-msvideo": "avi",
    "video/3gpp": "3gp",
    "video/x-m4v": "m4v",
    "audio/aac": "aac",
    "audio/x-m4a": "m4a",
    "audio/flac": "flac",
    "audio/x-flac": "flac",
    "audio/opus": "opus",
    "audio/amr": "amr",
}
# Tipi che si mostrano dentro Jack. Tutto il resto (HTML, SVG, XML…) si serve come file da scaricare: un
# allegato .html aperto da /media/ eseguirebbe i suoi script come se fossero di Jack.
_IMMAGINI_SICURE = {"image/png", "image/jpeg", "image/webp", "image/gif", "image/avif", "image/bmp", "image/heic", "image/heif"}


def tipo_sicuro(tipo: str) -> tuple[str, bool]:
    """(tipo con cui servire un file, si puo' mostrare dentro la pagina?)."""
    tipo = (tipo or "").split(";")[0].strip().lower()
    if tipo in _IMMAGINI_SICURE or tipo.startswith(("video/", "audio/")) or tipo == "application/pdf":
        return tipo, True
    if tipo == "text/plain":
        return "text/plain; charset=utf-8", True
    return "application/octet-stream", False


# Dall'estensione al tipo (il primo vince: wav -> audio/wav). Il resto si serve come file da scaricare.
TIPO_DI = {}
for _tipo, _est in ESTENSIONE.items():
    TIPO_DI.setdefault(_est, _tipo)
TIPO_DI["bin"] = "application/octet-stream"

RE_MEDIA = re.compile(r"/media/([A-Za-z0-9_]+)\.([a-z0-9]{1,5})\b")
_RE_ID_ARCHIVIO = re.compile(r"^r([bu])([0-9a-f]{16})([0-9a-f]{32})$")


class _BackendMemoria:
    def __init__(self):
        self._media: dict[str, dict] = {}

    def salva(self, username: str, content_type: str, dati: bytes, media_id: str | None = None) -> str:
        media_id = media_id or uuid.uuid4().hex
        self._media[media_id] = {
            "username": username,
            "content_type": content_type,
            "dati": dati,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        return media_id

    def ottieni(self, media_id: str, con_proprietario: bool = False) -> tuple | None:
        m = self._media.get(media_id)
        if not m:
            return None
        return (m["content_type"], m["dati"], m["username"]) if con_proprietario else (m["content_type"], m["dati"])

    def di_chi(self, media_id: str) -> str | None:
        m = self._media.get(media_id)
        return m["username"] if m else None

    def elimina(self, ids: list[str]) -> None:
        for i in ids:
            self._media.pop(i, None)

    def elimina_di(self, username: str) -> None:
        for i in [i for i, m in self._media.items() if m["username"] == username]:
            del self._media[i]


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def salva(self, username: str, content_type: str, dati: bytes, media_id: str | None = None) -> str:
        media_id = media_id or uuid.uuid4().hex
        self.client.table("media").upsert(
            {
                "id": media_id,
                "username": username,
                "content_type": content_type,
                "dati_base64": base64.b64encode(dati).decode("ascii"),
            }
        ).execute()
        return media_id

    def ottieni(self, media_id: str, con_proprietario: bool = False) -> tuple | None:
        resp = (
            self.client.table("media")
            .select("content_type, dati_base64, username" if con_proprietario else "content_type, dati_base64")
            .eq("id", media_id)
            .limit(1)
            .execute()
        )
        righe = resp.data or []
        if not righe:
            return None
        dati = (righe[0]["content_type"], base64.b64decode(righe[0]["dati_base64"]))
        return (*dati, righe[0].get("username")) if con_proprietario else dati

    def di_chi(self, media_id: str) -> str | None:
        righe = self.client.table("media").select("username").eq("id", media_id).limit(1).execute().data or []
        return righe[0]["username"] if righe else None

    def elimina(self, ids: list[str]) -> None:
        for i in range(0, len(ids), 100):
            self.client.table("media").delete().in_("id", ids[i:i + 100]).execute()

    def elimina_di(self, username: str) -> None:
        self.client.table("media").delete().eq("username", username).execute()


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        # Solo i metodi che cambiano qualcosa risalvano: evita di ricodificare tutti i media a ogni lettura.
        _backend = persistenza_locale.collega(
            "media", _BackendMemoria(), ["_media"], metodi_che_modificano=["salva", "elimina", "elimina_di"]
        )
    return _backend


# ---------------------------------------------------------------- archivio R2: di chi e' un file
def archivio_attivo() -> bool:
    return archivio.attivo()


def codice_utente(username: str) -> str:
    """16 cifre che stanno nel nome del file al posto del nome utente (che non si vede da fuori)."""
    segreto = (config.SECRET_KEY or "jack").encode("utf-8")
    return hmac.new(segreto, f"archivio:{username.lower()}".encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def _parti(nome: str) -> tuple[str, str]:
    """('<id>', '<estensione>') da '<id>.<est>' o da un indirizzo /media/<id>.<est>."""
    nome = nome.rsplit("/", 1)[-1].split("?", 1)[0]
    media_id, _, est = nome.partition(".")
    return media_id, est.lower()


def e_archivio(nome: str) -> bool:
    return bool(_RE_ID_ARCHIVIO.match(_parti(nome)[0]))


def chiave_di(nome: str) -> str | None:
    """La chiave del file nell'archivio R2 (None se il file non e' li')."""
    media_id, est = _parti(nome)
    m = _RE_ID_ARCHIVIO.match(media_id)
    if not m or est not in TIPO_DI:
        return None
    tipo, codice, nuovo = m.groups()
    radice = archivio.PREFISSO_BREVE.rstrip("/") if tipo == "b" else "u"
    return f"{radice}/{codice}/{nuovo}.{est}"


def tipo_di(nome: str) -> str:
    return TIPO_DI.get(_parti(nome)[1], "application/octet-stream")


def estensione_per(tipo: str) -> str:
    return ESTENSIONE.get(tipo, "bin")


def proprietario_ok(nome: str, username: str) -> bool:
    """Il file e' di questo utente? (Un indirizzo /media/ incollato da qualcun altro non vale.)"""
    media_id, _ = _parti(nome)
    m = _RE_ID_ARCHIVIO.match(media_id)
    if m:
        return hmac.compare_digest(m.group(2), codice_utente(username))
    if not re.fullmatch(r"[0-9a-f]{32}", media_id):
        return False
    try:
        return _ottieni_backend().di_chi(media_id) == username
    except Exception:  # noqa: BLE001
        return False


def nuovo_nel_archivio(username: str, tipo: str, breve: bool = False) -> tuple[str, str]:
    """(indirizzo /media/…, chiave R2) di un file nuovo. breve: si cancella da solo dopo un giorno."""
    media_id = f"r{'b' if breve else 'u'}{codice_utente(username)}{uuid.uuid4().hex}"
    url = f"/media/{media_id}.{estensione_per(tipo)}"
    return url, chiave_di(url)


def indirizzo_lettura(nome: str, scarica_nome: str = "") -> str | None:
    """Indirizzo firmato (un'ora) per aprire un file dell'archivio, col tipo giusto e sicuro."""
    chiave = chiave_di(nome)
    if not chiave:
        return None
    tipo, in_linea = tipo_sicuro(tipo_di(nome))
    return archivio.indirizzo_lettura(chiave, tipo, scarica_nome, in_linea)


# ---------------------------------------------------------------- salvare e leggere
def salva_media(username: str, content_type: str, dati: bytes) -> str:
    """Salva un media e ritorna il percorso con cui mostrarlo, es. /media/<id>.jpg."""
    if archivio.attivo():
        url, chiave = nuovo_nel_archivio(username, content_type)
        archivio.carica(chiave, dati, content_type)
        aggiungi_spazio(username, len(dati))
        return url
    media_id = _ottieni_backend().salva(username, content_type, dati)
    ext = ESTENSIONE.get(content_type, "bin")
    return f"/media/{media_id}.{ext}"


def ottieni_media(nome: str, username: str | None = None) -> tuple[str, bytes] | None:
    """Dato il nome del file servito (es. '<id>.jpg'), ritorna (content_type, bytes). Con `username`, solo
    se il file e' suo (None altrimenti, come se non ci fosse)."""
    chiave = chiave_di(nome)
    if chiave:
        if username is not None and not proprietario_ok(nome, username):
            return None
        dati = archivio.scarica(chiave)
        return (tipo_di(nome), dati) if dati is not None else None
    media_id = _parti(nome)[0]
    if username is None:
        return _ottieni_backend().ottieni(media_id)
    trovato = _ottieni_backend().ottieni(media_id, con_proprietario=True)
    if not trovato or (trovato[2] or "").lower() != username.lower():
        return None
    return trovato[0], trovato[1]


def salva_testo(username: str, nome: str, testo: str) -> None:
    """Il testo di un allegato (contenuto, trascrizione), accanto al file."""
    dati = testo.encode("utf-8")
    chiave = chiave_di(nome)
    if chiave:
        archivio.carica(chiave + ".txt", dati, "text/plain; charset=utf-8")
        aggiungi_spazio(username, len(dati))
        return
    _ottieni_backend().salva(username, "text/plain", dati, media_id=_parti(nome)[0] + "t")


def leggi_testo(nome: str) -> str | None:
    chiave = chiave_di(nome)
    if chiave:
        dati = archivio.scarica(chiave + ".txt")
    else:
        trovato = _ottieni_backend().ottieni(_parti(nome)[0] + "t")
        dati = trovato[1] if trovato else None
    return dati.decode("utf-8", errors="ignore") if dati is not None else None


# ---------------------------------------------------------------- spazio usato
# Quanto occupano i file di ognuno (solo con l'archivio: nel database i file restano piccoli). Si conta
# elencando l'archivio al massimo ogni 10 minuti; nel frattempo si aggiungono i file nuovi.
_SPAZIO: dict[str, tuple[int, float]] = {}
_SPAZIO_DURATA = 600
_serratura_spazio = threading.Lock()


def spazio_usato(username: str, solo_se_noto: bool = False) -> int | None:
    """Byte occupati dai file dell'utente nell'archivio. None senza archivio (o se non ancora contati e
    solo_se_noto: per le pagine che devono aprirsi subito)."""
    if not archivio.attivo() or not username:
        return None
    noto = _SPAZIO.get(username)
    if noto and time.time() - noto[1] < _SPAZIO_DURATA:
        return noto[0]
    if solo_se_noto:
        return noto[0] if noto else None
    codice = codice_utente(username)
    totale = sum(p for _, p in archivio.elenca(f"u/{codice}/")) + sum(p for _, p in archivio.elenca(f"{archivio.PREFISSO_BREVE}{codice}/"))
    with _serratura_spazio:
        _SPAZIO[username] = (totale, time.time())
    return totale


def aggiungi_spazio(username: str, byte: int) -> None:
    with _serratura_spazio:
        if username in _SPAZIO:
            totale, quando = _SPAZIO[username]
            _SPAZIO[username] = (max(0, totale + byte), quando)


# ---------------------------------------------------------------- cancellare
def indirizzi_in(testo: str) -> list[str]:
    """Gli indirizzi /media/… dentro un messaggio (allegati e immagini create da Jack)."""
    return [f"/media/{i}.{e}" for i, e in RE_MEDIA.findall(testo or "")]


def elimina_media(username: str, indirizzi: list[str]) -> int:
    """Cancella i file (e il loro testo) dell'utente. Gli indirizzi di altri si ignorano. Ritorna quanti."""
    nell_archivio: list[str] = []
    nel_database: list[str] = []
    for url in dict.fromkeys(indirizzi):
        if not proprietario_ok(url, username):
            continue
        chiave = chiave_di(url)
        if chiave:
            nell_archivio += [chiave, chiave + ".txt"]
        else:
            media_id = _parti(url)[0]
            nel_database += [media_id, media_id + "t"]
    if nell_archivio and archivio.attivo():
        archivio.elimina(nell_archivio)
        _SPAZIO.pop(username, None)
    if nel_database:
        _ottieni_backend().elimina(nel_database)
    return (len(nell_archivio) + len(nel_database)) // 2


def elimina_tutti(username: str) -> None:
    """Account eliminato: via tutti i suoi file, ovunque siano."""
    _ottieni_backend().elimina_di(username)
    if archivio.attivo():
        codice = codice_utente(username)
        chiavi = [c for c, _ in archivio.elenca(f"u/{codice}/")] + [c for c, _ in archivio.elenca(f"{archivio.PREFISSO_BREVE}{codice}/")]
        archivio.elimina(chiavi)
    _SPAZIO.pop(username, None)
