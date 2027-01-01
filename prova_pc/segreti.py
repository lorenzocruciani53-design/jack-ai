"""Quello che passa per i rami di git (pubblici) viaggia chiuso: il computer usa e getta fa una coppia di chiavi, casa gli manda la chiave del giro chiusa con quella pubblica."""
import base64
import gzip
import json

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

_OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


def coppia():
    privata = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    return privata, privata.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def per_lui(pubblica: str, chiave: bytes) -> str:
    return base64.b64encode(serialization.load_pem_public_key(pubblica.encode()).encrypt(chiave, _OAEP)).decode()


def la_mia(privata, chiusa: str) -> bytes:
    return privata.decrypt(base64.b64decode(chiusa), _OAEP)


def chiudi(cosa, chiave: bytes | None) -> bytes:
    dati = gzip.compress(cosa if isinstance(cosa, bytes) else json.dumps(cosa).encode())
    return Fernet(chiave).encrypt(dati) if chiave else dati


def apri(dati: bytes, chiave: bytes | None) -> bytes:
    """Quello che e' stato chiuso: gzip in chiaro solo per il primo messaggio (la chiave pubblica)."""
    if dati[:2] == b"\x1f\x8b":
        return gzip.decompress(dati)
    if not chiave:
        raise ValueError("chiuso, e la chiave non c'e'")
    return gzip.decompress(Fernet(chiave).decrypt(dati))
