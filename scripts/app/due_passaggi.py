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
import secrets
import struct
import time
from urllib.parse import quote

from cryptography.fernet import Fernet, InvalidToken

from . import config, preferenze

PASSO = 30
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


def _pulisci(codice: str) -> str:
    # Solo lettere e cifre semplici: «é» o «²» facevano cadere il confronto (errore 500).
    return "".join(c for c in str(codice or "").lower() if c.isascii() and c.isalnum())


def attivo(username: str) -> bool:
    return bool((preferenze.interni(username).get(_CHIAVE) or {}).get("attivo"))


def inizia(username: str) -> tuple[str, str]:
    """Nuovo segreto, non ancora attivo finche' non si conferma con un codice."""
    segreto = base64.b32encode(secrets.token_bytes(20)).decode()
    preferenze.aggiorna_interni(username, lambda d: d.update({_CHIAVE: {"cifrato": _chiuso(segreto), "attivo": False}}))
    return segreto, f"otpauth://totp/Jack:{quote(username)}?secret={segreto}&issuer=Jack"


def conferma(username: str, codice: str) -> list[str] | None:
    """Accende i due passaggi e ritorna i codici di riserva (si vedono solo ora)."""
    dati = preferenze.interni(username).get(_CHIAVE) or {}
    segreto = _segreto(dati)
    if not segreto or dati.get("attivo") or _contatore_giusto(segreto, _pulisci(codice)) is None:
        return None
    recuperi = [secrets.token_hex(5) for _ in range(8)]
    preferenze.aggiorna_interni(username, lambda d: d.update(
        {_CHIAVE: {"cifrato": _chiuso(segreto), "attivo": True, "recuperi": [_impronta(r) for r in recuperi]}}))
    return [f"{r[:5]}-{r[5:]}" for r in recuperi]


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
    if quale is not None:
        if not consuma:
            return True
        if quale <= dati.get("ultimo", 0):  # un codice gia' usato non vale una seconda volta
            return False

        def aggiorna(d: dict) -> None:
            d[_CHIAVE]["ultimo"] = quale
            if d[_CHIAVE].get("segreto"):  # acceso prima del 20/12: da qui in poi resta solo cifrato
                d[_CHIAVE]["cifrato"] = _chiuso(d[_CHIAVE].pop("segreto"))

        preferenze.aggiorna_interni(username, aggiorna)
        return True
    impronta = _impronta(codice)
    if consuma and impronta in dati.get("recuperi", []):
        preferenze.aggiorna_interni(username, lambda d: d[_CHIAVE].update(
            {"recuperi": [r for r in d[_CHIAVE]["recuperi"] if r != impronta]}))
        return True
    return False


def spegni(username: str) -> None:
    preferenze.aggiorna_interni(username, lambda d: d.pop(_CHIAVE, None))
