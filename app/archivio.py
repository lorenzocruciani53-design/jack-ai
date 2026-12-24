"""Archivio dei file su Cloudflare R2 (compatibile con S3): allegati grandi e media creati da Jack.

Perche': il database gratuito ha 500 MB in tutto e ogni allegato passava dal server (massimo 20 MB).
Con R2 il telefono carica il file direttamente nell'archivio con un indirizzo firmato che vale pochi
minuti; il server lo legge solo quando serve (anche a pezzi, per i video lunghi) e lo mostra con un
indirizzo firmato. 10 GB gratis, poi circa 0,015 $ per GB al mese; scaricare e' gratis.

Si accende con R2_ACCESS_KEY_ID e R2_SECRET_ACCESS_KEY (config.py). Al primo uso Jack crea il bucket se
manca, imposta CORS (il browser carica i file da se') e la regola che cancella dopo un giorno quello che
sta in «breve/» (i video allegati col piano Gratis).

La firma (AWS Signature Version 4) e' scritta qui: boto3 pesa molto e servono quattro richieste.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import threading
import urllib.parse
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import httpx

from . import config

log = logging.getLogger(__name__)

REGIONE = "auto"
PREFISSO_BREVE = "breve/"  # quello che sta qui si cancella da solo dopo un giorno
GIORNI_BREVE = 1

_trasporto: httpx.BaseTransport | None = None  # i test mettono qui un R2 finto
_pronto = {"fatto": False}
_serratura = threading.Lock()


class ErroreArchivio(Exception):
    pass


def attivo() -> bool:
    return bool(config.R2_ACCESS_KEY_ID and config.R2_SECRET_ACCESS_KEY and (config.R2_ACCOUNT_ID or config.R2_ENDPOINT))


def _host() -> str:
    if config.R2_ENDPOINT:
        return urllib.parse.urlparse(config.R2_ENDPOINT).netloc or config.R2_ENDPOINT
    return f"{config.R2_ACCOUNT_ID}.r2.cloudflarestorage.com"


# ---------------------------------------------------------------- firma
def _codifica(testo: str, sicuri: str = "-_.~") -> str:
    return urllib.parse.quote(testo, safe=sicuri)


def _hmac(chiave: bytes, testo: str) -> bytes:
    return hmac.new(chiave, testo.encode("utf-8"), hashlib.sha256).digest()


def _sha(dati: bytes) -> str:
    return hashlib.sha256(dati).hexdigest()


def firma(metodo: str, host: str, percorso: str, query: dict | None = None, intestazioni: dict | None = None,
          hash_corpo: str = "UNSIGNED-PAYLOAD", adesso: datetime | None = None, regione: str = REGIONE,
          chiave_id: str | None = None, segreto: str | None = None, scadenza: int | None = None) -> tuple[dict, dict]:
    """Firma AWS SigV4. Con `scadenza` firma l'indirizzo (query) e ritorna (query, {}); senza, ritorna
    (query, intestazioni) con Authorization. `percorso` e' gia' codificato (/bucket/chiave)."""
    adesso = adesso or datetime.now(timezone.utc)
    data_ora = adesso.strftime("%Y%m%dT%H%M%SZ")
    giorno = data_ora[:8]
    chiave_id = config.R2_ACCESS_KEY_ID if chiave_id is None else chiave_id
    segreto = config.R2_SECRET_ACCESS_KEY if segreto is None else segreto
    ambito = f"{giorno}/{regione}/s3/aws4_request"
    query = dict(query or {})
    intestazioni = {k.lower(): str(v).strip() for k, v in (intestazioni or {}).items()}
    intestazioni["host"] = host
    if scadenza is None:
        intestazioni["x-amz-date"] = data_ora
        intestazioni["x-amz-content-sha256"] = hash_corpo
    firmate = ";".join(sorted(intestazioni))
    if scadenza is not None:
        query.update({"X-Amz-Algorithm": "AWS4-HMAC-SHA256", "X-Amz-Credential": f"{chiave_id}/{ambito}",
                      "X-Amz-Date": data_ora, "X-Amz-Expires": str(scadenza), "X-Amz-SignedHeaders": firmate})
    query_canonica = "&".join(f"{_codifica(k)}={_codifica(str(v))}" for k, v in sorted(query.items()))
    richiesta = "\n".join([
        metodo, percorso, query_canonica,
        "".join(f"{k}:{intestazioni[k]}\n" for k in sorted(intestazioni)),
        firmate, hash_corpo,
    ])
    da_firmare = "\n".join(["AWS4-HMAC-SHA256", data_ora, ambito, _sha(richiesta.encode("utf-8"))])
    chiave = _hmac(_hmac(_hmac(_hmac(("AWS4" + segreto).encode("utf-8"), giorno), regione), "s3"), "aws4_request")
    firma_hex = hmac.new(chiave, da_firmare.encode("utf-8"), hashlib.sha256).hexdigest()
    if scadenza is not None:
        query["X-Amz-Signature"] = firma_hex
        return query, {}
    intestazioni["authorization"] = (f"AWS4-HMAC-SHA256 Credential={chiave_id}/{ambito}, "
                                     f"SignedHeaders={firmate}, Signature={firma_hex}")
    intestazioni.pop("host")
    return query, intestazioni


def _percorso(chiave: str = "") -> str:
    return f"/{_codifica(config.R2_BUCKET)}" + (f"/{_codifica(chiave, '-_.~/')}" if chiave else "")


def _indirizzo(percorso: str, query: dict) -> str:
    q = "&".join(f"{_codifica(k)}={_codifica(str(v))}" for k, v in sorted(query.items()))
    return f"https://{_host()}{percorso}" + (f"?{q}" if q else "")


def indirizzo_firmato(metodo: str, chiave: str, scadenza: int = 900, query: dict | None = None,
                      intestazioni: dict | None = None) -> str:
    percorso = _percorso(chiave)
    q, _ = firma(metodo, _host(), percorso, query, intestazioni, scadenza=scadenza)
    return _indirizzo(percorso, q)


def indirizzo_caricamento(chiave: str, peso: int, scadenza: int = 3600) -> str:
    """Indirizzo a cui il browser manda il file (PUT). Vale un'ora: un video da 2 GB col telefono ci mette.
    La lunghezza entra nella firma: si carica esattamente il file dichiarato (e contato nel piano), non uno piu' grande. Anche se
    dichiara zero: allora passa solo un file vuoto."""
    return indirizzo_firmato("PUT", chiave, scadenza, intestazioni={"content-length": str(max(0, int(peso)))})


def indirizzo_lettura(chiave: str, tipo: str = "", nome: str = "", in_linea: bool = True, scadenza: int = 3600) -> str:
    """Indirizzo firmato per leggere un file. in_linea=False: il browser lo scarica e non lo apre."""
    query = {}
    if tipo:
        query["response-content-type"] = tipo
    modo = "inline" if in_linea else "attachment"
    if nome or not in_linea:
        query["response-content-disposition"] = modo + (f"; filename*=UTF-8''{_codifica(nome)}" if nome else "")
    return indirizzo_firmato("GET", chiave, scadenza, query)


def _richiesta(metodo: str, chiave: str = "", query: dict | None = None, corpo: bytes = b"",
               intestazioni: dict | None = None, timeout: float = 60, flusso: bool = False):
    percorso = _percorso(chiave)
    query = dict(query or {})
    q, firmate = firma(metodo, _host(), percorso, query, intestazioni, _sha(corpo))
    client = httpx.Client(timeout=timeout, transport=_trasporto)
    richiesta = client.build_request(metodo, _indirizzo(percorso, q), content=corpo or None, headers=firmate)
    try:
        r = client.send(richiesta, stream=flusso)
    except httpx.HTTPError as exc:
        client.close()
        raise ErroreArchivio(f"archivio non raggiungibile: {exc}") from exc
    if not flusso:
        client.close()
    else:
        r._client_da_chiudere = client  # chiuso da chi legge il flusso
    return r


def _controlla(r: httpx.Response, cosa: str) -> httpx.Response:
    if r.status_code >= 300:
        raise ErroreArchivio(f"{cosa}: errore {r.status_code} {r.text[:200]}")
    return r


# ---------------------------------------------------------------- operazioni sui file
def carica(chiave: str, dati: bytes, tipo: str = "application/octet-stream") -> None:
    _controlla(_richiesta("PUT", chiave, corpo=dati, intestazioni={"content-type": tipo}, timeout=120), "caricamento")


def info(chiave: str) -> dict | None:
    """{'peso': byte} del file, o None se non c'e'."""
    r = _richiesta("HEAD", chiave, timeout=20)
    if r.status_code == 404:
        return None
    _controlla(r, "lettura")
    return {"peso": int(r.headers.get("content-length") or 0)}


def scarica(chiave: str, massimo: int | None = None) -> bytes | None:
    """Il file (o i primi `massimo` byte). None se non c'e'."""
    intestazioni = {"range": f"bytes=0-{massimo - 1}"} if massimo else None
    r = _richiesta("GET", chiave, intestazioni=intestazioni, timeout=120)
    if r.status_code == 404:
        return None
    return _controlla(r, "lettura").content


def scarica_su_file(chiave: str, percorso: str, massimo: int) -> int:
    """Scarica il file su disco a pezzi (un video da 2 GB non sta in memoria). Ritorna i byte scritti."""
    r = _richiesta("GET", chiave, timeout=600, flusso=True)
    try:
        if r.status_code == 404:
            raise ErroreArchivio("il file non c'è più")
        if r.status_code >= 300:
            r.read()
            _controlla(r, "lettura")
        scritti = 0
        with open(percorso, "wb") as f:
            for pezzo in r.iter_bytes(1024 * 1024):
                scritti += len(pezzo)
                if scritti > massimo:
                    raise ErroreArchivio("il file è più grande del previsto")
                f.write(pezzo)
        return scritti
    finally:
        r.close()
        r._client_da_chiudere.close()


def elenca(prefisso: str) -> list[tuple[str, int]]:
    """(chiave, peso) di tutti i file che iniziano con `prefisso`."""
    import xml.etree.ElementTree as ET

    risultato: list[tuple[str, int]] = []
    seguito = ""
    while True:
        query = {"list-type": "2", "prefix": prefisso, "max-keys": "1000"}
        if seguito:
            query["continuation-token"] = seguito
        r = _controlla(_richiesta("GET", query=query, timeout=30), "elenco")
        radice = ET.fromstring(r.content)
        ns = radice.tag.split("}")[0] + "}" if radice.tag.startswith("{") else ""
        for voce in radice.findall(f"{ns}Contents"):
            risultato.append((voce.findtext(f"{ns}Key") or "", int(voce.findtext(f"{ns}Size") or 0)))
        seguito = radice.findtext(f"{ns}NextContinuationToken") or ""
        if (radice.findtext(f"{ns}IsTruncated") or "").lower() != "true" or not seguito:
            return risultato


def elimina(chiavi: list[str]) -> None:
    """Cancella i file (anche migliaia: a gruppi di 1000). Quelli che non ci sono vanno bene."""
    chiavi = [c for c in dict.fromkeys(chiavi) if c]
    for i in range(0, len(chiavi), 1000):
        gruppo = chiavi[i:i + 1000]
        corpo = ("<Delete><Quiet>true</Quiet>" + "".join(f"<Object><Key>{escape(c)}</Key></Object>" for c in gruppo)
                 + "</Delete>").encode("utf-8")
        md5 = base64.b64encode(hashlib.md5(corpo).digest()).decode("ascii")  # noqa: S324 - lo chiede S3
        _controlla(_richiesta("POST", query={"delete": ""}, corpo=corpo,
                              intestazioni={"content-md5": md5, "content-type": "application/xml"}), "eliminazione")


# ---------------------------------------------------------------- preparazione del bucket (una volta)
_CORS = ("<CORSConfiguration><CORSRule><AllowedOrigin>*</AllowedOrigin><AllowedMethod>GET</AllowedMethod>"
         "<AllowedMethod>PUT</AllowedMethod><AllowedMethod>HEAD</AllowedMethod><AllowedHeader>*</AllowedHeader>"
         "<ExposeHeader>ETag</ExposeHeader><MaxAgeSeconds>3600</MaxAgeSeconds></CORSRule></CORSConfiguration>")
_CICLO = ("<LifecycleConfiguration><Rule><ID>jack-video-un-giorno</ID><Status>Enabled</Status>"
          f"<Filter><Prefix>{PREFISSO_BREVE}</Prefix></Filter><Expiration><Days>{GIORNI_BREVE}</Days></Expiration>"
          "</Rule><Rule><ID>jack-caricamenti-a-meta</ID><Status>Enabled</Status><Filter><Prefix></Prefix></Filter>"
          "<AbortIncompleteMultipartUpload><DaysAfterInitiation>1</DaysAfterInitiation></AbortIncompleteMultipartUpload>"
          "</Rule></LifecycleConfiguration>")


def _impostazione(query: str, corpo: str) -> None:
    dati = corpo.encode("utf-8")
    md5 = base64.b64encode(hashlib.md5(dati).digest()).decode("ascii")  # noqa: S324
    _controlla(_richiesta("PUT", query={query: ""}, corpo=dati,
                          intestazioni={"content-md5": md5, "content-type": "application/xml"}), query)


def prepara() -> None:
    """Crea il bucket se manca e imposta CORS e pulizia automatica. Una volta per avvio; se non riesce
    (token senza permessi da amministratore) lo dice nel registro e si va avanti: si puo' fare a mano."""
    if _pronto["fatto"] or not attivo():
        return
    with _serratura:
        if _pronto["fatto"]:
            return
        try:
            if _richiesta("HEAD", timeout=20).status_code == 404:
                _controlla(_richiesta("PUT", timeout=30), "creazione del bucket")
            _impostazione("cors", _CORS)
            _impostazione("lifecycle", _CICLO)
        except ErroreArchivio as exc:
            log.warning("Archivio R2: non riesco a preparare il bucket (%s). Impostalo a mano: vedi docs/archivio.md", exc)
        _pronto["fatto"] = True
