"""Accesso in due passaggi (facoltativo): oltre alla password, il codice a sei cifre di un'app
come Google Authenticator. Standard TOTP, senza librerie ne' servizi esterni.

Il segreto sta tra i dati di servizio dell'utente (chiavi "_..."), che le preferenze non
mostrano e non lasciano modificare, cifrato con una chiave che viene da SECRET_KEY: chi legge il database
non puo' generare i codici. Se si perde il telefono restano i codici di riserva.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import itertools
import secrets
import struct
import time
import unicodedata
from urllib.parse import quote

from cryptography.fernet import Fernet, InvalidToken

from . import config, preferenze

PASSO = 30
RISERVE = 8
RIPRENDE = 15 * 60  # secondi in cui lo stesso dispositivo ritrova la chiave che stava aggiungendo
_CHIAVE = "_2fa"


def _codice(segreto: str, contatore: int) -> str:
    h = hmac.new(base64.b32decode(segreto), struct.pack(">Q", contatore), hashlib.sha1).digest()
    i = h[-1] & 0x0F
    return f"{(struct.unpack('>I', h[i:i + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def _contatore_giusto(segreto: str, codice: str, adesso: float | None = None) -> int | None:
    base = int((time.time() if adesso is None else adesso) // PASSO)
    for c in (base, base - 1, base + 1):  # l'orologio del telefono puo' essere un po' avanti o indietro
        if hmac.compare_digest(_codice(segreto, c), codice):
            return c
    return None


def _cifrario() -> Fernet:
    seme = (config.SECRET_KEY or "jack-chiave-di-sviluppo") + "|due-passaggi"
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(seme.encode()).digest()))


def _chiuso(segreto: str) -> str:
    return _cifrario().encrypt(segreto.encode()).decode()


def _segreto(dati: dict) -> str:
    """Il segreto in chiaro: cifrato (dal 20/12/2026) o, per chi l'ha acceso prima, com'era salvato."""
    if dati.get("cifrato"):
        try:
            return _cifrario().decrypt(str(dati["cifrato"]).encode()).decode()
        except (InvalidToken, ValueError, TypeError):
            return ""  # SECRET_KEY cambiata: restano i codici di riserva
    return str(dati.get("segreto") or "")


def _impronta(recupero: str) -> str:
    return hashlib.sha256(recupero.encode()).hexdigest()


def _nuovi_recuperi() -> tuple[list[str], list[str]]:
    """(da far leggere, da salvare): i codici di riserva si vedono solo quando nascono, qui restano le impronte."""
    recuperi = [secrets.token_hex(5) for _ in range(RISERVE)]
    return [f"{r[:5]}-{r[5:]}" for r in recuperi], [_impronta(r) for r in recuperi]


def _pulisci(codice: str) -> str:
    """Solo lettere e cifre semplici: «é» o «²» facevano cadere il confronto (errore 500). Le cifre delle altre tastiere (arabe, hindi…)
    valgono come le nostre."""
    cifre = (str(unicodedata.decimal(c, c)) for c in str(codice or "").lower()[:64])
    return "".join(c for c in cifre if c.isascii() and c.isalnum())


def acceso(interni: dict) -> bool:
    """Come attivo(), coi dati di servizio gia' letti."""
    return bool((interni.get(_CHIAVE) or {}).get("attivo"))


def attivo(username: str) -> bool:
    return acceso(preferenze.interni(username))


def inizia(username: str, sid: str = "") -> tuple[str, str]:
    """Nuovo segreto, non ancora attivo finche' non si conferma con un codice. Chi va nell'app dei codici e torna puo' ritrovare la pagina
    ricaricata: per un po' lo stesso dispositivo (sid) riceve la chiave di prima, se no quella gia' aggiunta non varrebbe. Mai un altro."""
    adesso = time.time()
    era = preferenze.interni(username).get(_CHIAVE) or {}
    segreto = _segreto(era) if sid and era.get("sid") == sid and not era.get("attivo") and adesso - float(era.get("dal") or 0) < RIPRENDE else ""
    if not segreto:
        segreto = base64.b32encode(secrets.token_bytes(20)).decode()
        preferenze.aggiorna_interni(username, lambda d: d.update({_CHIAVE: {"cifrato": _chiuso(segreto), "attivo": False, "sid": sid, "dal": int(adesso)}}))
    return segreto, f"otpauth://totp/Jack:{quote(username)}?secret={segreto}&issuer=Jack"


def quadrato(link: str) -> dict:
    """Il link da inquadrare col telefono (QR): quanti quadretti ha per lato, e il tracciato SVG di quelli neri. Si disegna qui, dentro Jack:
    la chiave non passa da nessun altro."""
    import segno  # solo quando serve
    righe = segno.make(link, error="m", micro=False).matrix
    tratti = []
    for y, riga in enumerate(righe):
        x = 0
        for nero, gruppo in itertools.groupby(riga):
            n = len(list(gruppo))
            if nero:
                tratti.append(f"M{x} {y}h{n}v1h-{n}z")
            x += n
    return {"lato": len(righe), "segno": "".join(tratti)}


def conferma(username: str, codice: str) -> list[str] | None:
    """Accende i due passaggi e ritorna i codici di riserva (si vedono solo ora)."""
    dati = preferenze.interni(username).get(_CHIAVE) or {}
    segreto = _segreto(dati)
    if not segreto or dati.get("attivo") or _contatore_giusto(segreto, _pulisci(codice)) is None:
        return None
    recuperi, impronte = _nuovi_recuperi()
    preferenze.aggiorna_interni(username, lambda d: d.update({_CHIAVE: {"cifrato": _chiuso(segreto), "attivo": True, "recuperi": impronte}}))
    return recuperi


def riserve(username: str) -> int:
    """Quanti codici di riserva gli restano (0 anche con i due passaggi spenti)."""
    dati = preferenze.interni(username).get(_CHIAVE) or {}
    return len(dati.get("recuperi") or []) if dati.get("attivo") else 0


def rifai_riserve(username: str) -> list[str] | None:
    """Codici di riserva nuovi, al posto di tutti quelli di prima. None se i due passaggi non sono accesi. Chi chiama ha gia' controllato
    password e codice: da qui in poi con uno di questi si entra."""
    recuperi, impronte = _nuovi_recuperi()
    fatto = []

    def aggiorna(d: dict) -> None:
        if (d.get(_CHIAVE) or {}).get("attivo"):
            d[_CHIAVE]["recuperi"] = impronte
            fatto.append(True)
    preferenze.aggiorna_interni(username, aggiorna)
    return recuperi if fatto else None


def verifica(username: str, codice: str, consuma: bool = True) -> bool:
    """True se il codice e' buono (o se i due passaggi non sono accesi)."""
    dati = preferenze.interni(username).get(_CHIAVE) or {}
    if not dati.get("attivo"):
        return True
    codice = _pulisci(codice)
    if not codice:
        return False
    segreto = _segreto(dati)
    quale = _contatore_giusto(segreto, codice) if len(codice) == 6 and segreto else None
    impronta = _impronta(codice)
    if quale is None and (not consuma or impronta not in dati.get("recuperi", [])):
        return False
    if not consuma:
        return True
    buono = []

    def usa(d: dict) -> None:
        """Un codice gia' usato non vale una seconda volta. Si guarda qui, uno alla volta: nemmeno se arriva due volte nello stesso istante."""
        ora = d.get(_CHIAVE) or {}
        if quale is None and impronta in ora.get("recuperi", []):
            ora["recuperi"] = [r for r in ora["recuperi"] if r != impronta]
        elif quale is not None and quale > ora.get("ultimo", 0):
            ora["ultimo"] = quale
            if ora.get("segreto"):  # acceso prima del 20/12: da qui in poi resta solo cifrato
                ora["cifrato"] = _chiuso(ora.pop("segreto"))
        else:
            return
        buono.append(True)

    preferenze.aggiorna_interni(username, usa)
    return bool(buono)


def spegni(username: str) -> None:
    preferenze.aggiorna_interni(username, lambda d: d.pop(_CHIAVE, None))
