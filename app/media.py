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
import contextlib
import hashlib
import hmac
import json
import re
import threading
import time
import uuid
import weakref
from collections import OrderedDict
from datetime import datetime, timezone

import httpx

from . import archivio, argini, config, persistenza_locale, temporanee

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
    "text/calendar": "ics",
    "text/vcard": "vcf",
    "text/csv": "csv",
    "application/zip": "zip",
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
    if tipo in ("text/calendar", "text/vcard", "text/csv"):   # col tipo vero il telefono propone il calendario o la rubrica; si scarica sempre, non si apre in pagina
        return f"{tipo}; charset=utf-8", False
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
        argini.riscritto(len(dati) * 4 // 3)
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

    def apri(self, media_id: str, nuovo, per: str) -> tuple | None:
        m = self._media.get(media_id)
        if not m:
            return None
        aperto = nuovo(per)
        aperto.write(m["dati"])
        return m["content_type"], aperto, m["username"]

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
        self._per_file: httpx.Client | None = None

    def salva(self, username: str, content_type: str, dati: bytes, media_id: str | None = None) -> str:
        media_id = media_id or uuid.uuid4().hex
        argini.riscritto(len(dati) * 4 // 3)
        # Mentre parte ce ne sono quattro copie: quelli grandi uno dopo l'altro.
        with argini.posto(4 * len(dati)) if len(dati) > 2**20 else contextlib.nullcontext():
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

    def apri(self, media_id: str, nuovo, per: str) -> tuple | None:
        """(tipo, file, di chi); nuovo(per) e' il file vuoto da riempire. Un file grande, letto con ottieni, occupa cinque volte il suo
        peso: con dieci persone che guardano un video finiva la memoria di Jack. Qui si apre mentre arriva e va sul disco."""
        if self._per_file is None:
            # Un collegamento per ogni file: su quello del database viaggia tutto insieme, e un file lento fermerebbe anche il resto.
            del_database = self.client.postgrest.session
            suo = httpx.Client(base_url=del_database.base_url, headers=del_database.headers, follow_redirects=True,
                               timeout=httpx.Timeout(30, pool=60),
                               limits=httpx.Limits(max_connections=20, max_keepalive_connections=6, keepalive_expiry=30))
            suo.headers.update(argini.INTESTAZIONI)
            self._per_file = suo
        for prova in (1, 2, 3):
            try:
                return self._scarica(media_id, nuovo(per))
            except (httpx.NetworkError, httpx.RemoteProtocolError):  # caduto il collegamento: si riprova, come fa la libreria del database
                if prova == 3:
                    raise
                time.sleep(0.2 * prova)

    _DATI = re.compile(rb'"dati_base64"\s*:\s*"')

    def _scarica(self, media_id: str, aperto: argini.SulDisco) -> tuple | None:
        testa, coda, resto, inizio, finito = b"", b"", b"", None, False
        with self._per_file.stream("GET", "/media", params={
                "select": "content_type,username,dati_base64", "id": f"eq.{media_id}", "limit": "1"}) as r:
            if not r.is_success:
                r.read()
                r.raise_for_status()
            for dati in argini.pezzi(r):
                if not inizio:
                    testa += dati
                    inizio = self._DATI.search(testa)
                    if not inizio:
                        continue
                    testa, dati = testa[:inizio.end()], testa[inizio.end():]
                if finito:
                    coda += dati
                    continue
                dati, virgolette, coda = dati.partition(b'"')
                finito, dati = bool(virgolette), resto + dati
                interi = len(dati) - len(dati) % 4
                aperto.write(base64.b64decode(dati[:interi]))
                resto = dati[interi:]
        if not inizio:
            return None  # non c'e'
        if not finito or resto:
            raise httpx.RemoteProtocolError("Il file e' arrivato a meta'.")
        riga = json.loads(testa + b'"' + coda)[0]
        return riga["content_type"], aperto, riga["username"]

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
    if temporanee.e_un_file(media_id):
        return bool(temporanee.file(media_id, username))
    m = _RE_ID_ARCHIVIO.match(media_id)
    if m:
        return hmac.compare_digest(m.group(2), codice_utente(username))
    if not re.fullmatch(r"[0-9a-f]{32}", media_id):
        return False
    try:
        return _ottieni_backend().di_chi(media_id) == username
    except Exception:  # noqa: BLE001
        return False


def _account_eliminato(username: str) -> bool:
    """Un lavoro partito prima dell'eliminazione puo' finire dopo: i suoi file non si conservano, se no resterebbero senza padrone."""
    from . import dispositivi  # qui dentro: si porta dietro le preferenze
    try:
        return dispositivi.nome_eliminato(username)
    except Exception:  # noqa: BLE001 - il database non lo dice: si salva come sempre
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
    if temporanee.ADESSO.get():   # di una chat temporanea: solo in memoria, per pochi minuti
        try:
            return f"/media/{temporanee.metti_file(username, content_type, dati)}.{ESTENSIONE.get(content_type, 'bin')}"
        except temporanee.Troppo as exc:
            raise argini.TroppoGrande(str(exc)) from exc
    if _account_eliminato(username):
        raise argini.TroppoGrande("non si conserva: l'account è stato eliminato.")
    if archivio.attivo():
        url, chiave = nuovo_nel_archivio(username, content_type)
        archivio.carica(chiave, dati, content_type)
        aggiungi_spazio(username, len(dati))
        return url
    media_id = _ottieni_backend().salva(username, content_type, dati)
    argini.NEL_DATABASE.somma(len(dati) * 4 // 3, username)
    ext = ESTENSIONE.get(content_type, "bin")
    return f"/media/{media_id}.{ext}"


def ottieni_media(nome: str, username: str | None = None) -> tuple[str, bytes] | None:
    """Dato il nome del file servito (es. '<id>.jpg'), ritorna (content_type, bytes). Con `username`, solo
    se il file e' suo (None altrimenti, come se non ci fosse)."""
    if username is not None and (suo := temporanee.file(_parti(nome)[0], username)):
        return suo["tipo"], suo["dati"]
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


# I file che qualcuno sta guardando adesso: un video chiede tanti pezzi di se stesso, e non si va ogni volta fino al database.
_IN_USO: "weakref.WeakValueDictionary[tuple[str, str], _Aperto]" = weakref.WeakValueDictionary()


class _Aperto(argini.SulDisco):
    tipo = ""


# E l'ultimo di ognuno anche dopo: su iPhone un video si chiede a pezzetti, uno dopo l'altro, e ogni pezzetto lo rileggeva tutto.
_ULTIMI: "OrderedDict[str, _Aperto]" = OrderedDict()
_ULTIMI_AL_MASSIMO = 4
_GUARDIA_ULTIMI = threading.Lock()


def _tieni_ultimo(username: str, aperto: _Aperto | None) -> None:
    with _GUARDIA_ULTIMI:
        _ULTIMI.pop(username, None)
        if aperto:
            _ULTIMI[username] = aperto
        while len(_ULTIMI) > _ULTIMI_AL_MASSIMO:
            _ULTIMI.popitem(last=False)


def apri_media(nome: str, username: str) -> tuple[str, argini.SulDisco] | None:
    """Come ottieni_media, per mandare un file del database a chi lo guarda: (tipo, file sul disco)."""
    media_id = _parti(nome)[0]
    if suo := temporanee.file(media_id, username):
        aperto = _Aperto(username)
        aperto.write(suo["dati"])
        return suo["tipo"], aperto
    aperto = _IN_USO.get((username, media_id))
    if not aperto:
        _tieni_ultimo(username, None)   # prima il suo posto sul disco
        if argini.DAL_DISCO.pieno(username):
            with _GUARDIA_ULTIMI:
                _ULTIMI.clear()
        trovato = _ottieni_backend().apri(media_id, _Aperto, username)
        if not trovato or (trovato[2] or "").lower() != username.lower():
            return None
        aperto = trovato[1]
        aperto.tipo = trovato[0]
        _IN_USO[(username, media_id)] = aperto   # un file salvato non cambia piu'
    _tieni_ultimo(username, aperto)
    return aperto.tipo, aperto


# ------------------------------------------------------------------ gli archivi
# Una scheda del Team, un mese di una sua chat: un file solo, che si apre e si riscrive tutto a ogni cambiamento.

MASSIMO_ARCHIVIO = 8_000_000   # byte: ventimila clienti, o cinquemila fatture. Aperto, in memoria occupa quattro volte tanto
MEMORIA_IMPORT = 100_000_000   # byte: quella che puo' servire a leggere un file da mettere in un archivio (argini.posto)
_PIENO = "Qui non ci sta altro: è pieno. Elimina quello che non serve più."
_APERTI: dict[str, tuple[float, dict, int]] = {}   # gli ultimi: quando, l'archivio aperto, quanto pesa
_APERTI_AL_MASSIMO = 2 * MASSIMO_ARCHIVIO   # byte, tutti insieme
_GUARDIA_APERTI = threading.Lock()


def _tieni_aperto(media_id: str, dati: dict, peso: int, visto=None, letto: bool = False) -> dict:
    with _GUARDIA_APERTI:
        adesso = _APERTI.get(media_id)
        if letto and adesso is not visto and adesso:
            return adesso[1]   # mentre lo leggevamo qualcuno l'ha cambiato: vale il suo
        _APERTI.pop(media_id, None)
        _APERTI[media_id] = time.monotonic(), dati, peso
        while len(_APERTI) > 1 and sum(a[2] for a in _APERTI.values()) > _APERTI_AL_MASSIMO:
            del _APERTI[next(iter(_APERTI))]
    return dati


def _chiudi(media_id: str) -> None:
    with _GUARDIA_APERTI:
        _APERTI.pop(media_id, None)


def leggi_archivio(media_id: str, vuoto=dict, resta: float = 300.0) -> dict:
    """L'archivio aperto, non una copia: chi lo cambia lo fa con la serratura del Team chiusa, e poi chiama salva_archivio.
    resta: i secondi in cui non si rilegge dal database (scrive un processo solo: render.yaml)."""
    visto = _APERTI.get(media_id)
    if visto and time.monotonic() - visto[0] < resta:
        return visto[1]
    trovato, dati = _ottieni_backend().ottieni(media_id), None
    if trovato:
        with contextlib.suppress(ValueError):   # rovinato: si riparte da vuoto
            dati = json.loads(trovato[1].decode("utf-8"))
    return _tieni_aperto(media_id, dati if isinstance(dati, dict) else vuoto(), len(trovato[1]) if trovato else 0, visto, True)


class Raccolta(list):
    """Le righe di un file da aggiungere a un archivio, messe da parte una alla volta: quando non ce ne stanno piu' si ferma li'. Un
    file si legge tutto prima di scrivere qualcosa, e da aperto puo' pesare centinaia di volte di piu'."""

    def __init__(self, media_id: str = ""):
        super().__init__()
        aperto = _APERTI.get(media_id)
        self.pesa = aperto[2] if aperto else 0   # quello che nell'archivio c'e' gia'

    def append(self, riga: dict) -> None:
        self.pesa += len(json.dumps(riga, ensure_ascii=False, separators=(",", ":")))
        if self.pesa > MASSIMO_ARCHIVIO:
            raise ValueError(_PIENO)
        super().append(riga)


def salva_archivio(di: str, media_id: str, dati: dict) -> None:
    """ValueError, con la frase per chi sta scrivendo, se l'archivio e' pieno o se lo sta riscrivendo troppe volte."""
    corpo, chi = json.dumps(dati, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), argini.CHI.get()
    peso, visto = len(corpo), _APERTI.get(media_id)
    cresce = max(0, peso - visto[2]) if visto else 0
    try:
        # Pieno, ma una riga si puo' ancora cambiare: segnare pagata una fattura non deve fermarsi.
        if peso > MASSIMO_ARCHIVIO * (1 if cresce > 2000 else 1.25):
            raise ValueError(_PIENO)
        if chi and argini.RISCRITTO.basta(chi, peso * 4 // 3):
            raise ValueError(argini.RISCRITTO.perche)
        _ottieni_backend().salva(di, "application/json", corpo, media_id=media_id)
    except Exception:
        _chiudi(media_id)   # quello aperto era gia' cambiato: la prossima lettura riparte dall'archivio
        raise
    if chi:
        argini.NEL_DATABASE.somma(cresce * 4 // 3, chi)
    _tieni_aperto(media_id, dati, peso)


def salva_testo(username: str, nome: str, testo: str) -> None:
    """Il testo di un allegato (contenuto, trascrizione), accanto al file."""
    if temporanee.e_un_file(_parti(nome)[0]):
        temporanee.testo_del_file(_parti(nome)[0], testo)
        return
    if _account_eliminato(username):
        return
    dati = testo.encode("utf-8")
    chiave = chiave_di(nome)
    if chiave:
        archivio.carica(chiave + ".txt", dati, "text/plain; charset=utf-8")
        aggiungi_spazio(username, len(dati))
        return
    if argini.NEL_DATABASE.basta(username, len(dati) * 4 // 3):
        raise argini.TroppoGrande("non si conserva: per oggi basta così.")
    _ottieni_backend().salva(username, "text/plain", dati, media_id=_parti(nome)[0] + "t")
    argini.NEL_DATABASE.somma(len(dati) * 4 // 3, username)


def leggi_testo(nome: str) -> str | None:
    if temporanee.e_un_file(_parti(nome)[0]):
        return temporanee.testo_del_file(_parti(nome)[0])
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
        if temporanee.togli_file(username, _parti(url)[0]):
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
        _tieni_ultimo(username, None)
        _ottieni_backend().elimina(nel_database)
    return (len(nell_archivio) + len(nel_database)) // 2


def elimina_tutti(username: str) -> None:
    """Account eliminato: via tutti i suoi file, ovunque siano."""
    _tieni_ultimo(username, None)
    _ottieni_backend().elimina_di(username)
    if archivio.attivo():
        codice = codice_utente(username)
        chiavi = [c for c, _ in archivio.elenca(f"u/{codice}/")] + [c for c, _ in archivio.elenca(f"{archivio.PREFISSO_BREVE}{codice}/")]
        archivio.elimina(chiavi)
    _SPAZIO.pop(username, None)
