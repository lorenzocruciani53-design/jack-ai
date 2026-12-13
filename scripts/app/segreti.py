"""Segreti (password, chiavi, token) sul PC: Jack li puo' usare senza leggerli.

Quello che torna al modello AI ha al posto di ogni segreto un segnaposto [[SEGRETO_xxxxxxxx]].
Quando Jack scrive un file col segnaposto, il PC ci rimette il valore vero. I valori restano
solo nella memoria del programma sul PC: non partono mai verso il server.
Protegge dalla lettura per sbaglio, non da un programma scritto apposta per aggirarla.
"""
from __future__ import annotations

import fnmatch
import re
import secrets

_VALORI: dict[str, str] = {}       # segnaposto -> valore
_SEGNAPOSTI: dict[str, str] = {}   # valore -> segnaposto

SEGNAPOSTO = re.compile(r"\[\[SEGRETO_[0-9a-f]{8}\]\]")
FILE_SEGRETI = (".env", ".env.*", "*.env", "id_rsa*", "id_ed25519*", "*.pem", "*.pfx", "*.p12", "*.key", "*.kdbx", "*.ppk",
                "*password*", "*credenziali*", "*credentials*", "*segreti*", "*secrets*")
_PEM = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)", re.S)
# Chiavi riconoscibili dalla forma.
_FORME = re.compile(
    r"\b(?:sk-[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gsk_[A-Za-z0-9]{20,}|"
    r"nvapi-[A-Za-z0-9_\-]{20,}|AIza[0-9A-Za-z_\-]{30,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9\-]{10,}|re_[A-Za-z0-9_]{20,}|"
    r"sb_secret_[A-Za-z0-9_\-]{16,}|AQ\.[A-Za-z0-9_\-]{30,}|eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,})")
_NOME = r"[A-Za-z0-9_.\-]*(?:password|passwd|pwd|secret|token|api[_\-]?key|apikey|private[_\-]?key|credential)[A-Za-z0-9_.\-]*"
# nome = "valore"  oppure  nome: 'valore'
_TRA_VIRGOLETTE = re.compile(r"(?i)(" + _NOME + r"[\"']?\s*[:=]\s*)([\"'])([^\"'\n]{4,})\2")
# NOME_PASSWORD=valore (file di configurazione, righe senza virgolette)
_RIGA_ENV = re.compile(r"(?m)^(\s*(?:export\s+)?[A-Z0-9_]*(?:PASSWORD|PASSWD|PWD|SECRET|TOKEN|KEY|HASH)[A-Z0-9_]*\s*=\s*)([^\s\"'#]{4,})")
# Nei file di segreti si nasconde ogni valore.
_OGNI_VALORE = re.compile(r"(?m)^([ \t]*[^#\n=:]{1,80}?[ \t]*[=:][ \t]*[\"']?)([^\s\"'][^\"'\n]*)")


def e_file_segreto(nome: str) -> bool:
    n = (nome or "").lower()
    return any(fnmatch.fnmatch(n, p) for p in FILE_SEGRETI)


def _segnaposto(valore: str) -> str:
    if valore not in _SEGNAPOSTI:
        s = f"[[SEGRETO_{secrets.token_hex(4)}]]"
        _SEGNAPOSTI[valore] = s
        _VALORI[s] = valore
    return _SEGNAPOSTI[valore]


def _nascondi(valore: str) -> str:
    return valore if SEGNAPOSTO.search(valore) else _segnaposto(valore)


def maschera(testo: str, file_segreto: bool = False) -> str:
    if not testo:
        return testo
    testo = _PEM.sub(lambda m: _nascondi(m.group(0)), testo)
    testo = _FORME.sub(lambda m: _nascondi(m.group(0)), testo)
    testo = _TRA_VIRGOLETTE.sub(lambda m: m.group(1) + m.group(2) + _nascondi(m.group(3)) + m.group(2), testo)
    testo = _RIGA_ENV.sub(lambda m: m.group(1) + _nascondi(m.group(2)), testo)
    if file_segreto:
        testo = _OGNI_VALORE.sub(lambda m: m.group(1) + _nascondi(m.group(2).rstrip()), testo)
        # righe senza "nome = valore" (es. un file con la sola password): tutta la riga
        testo = "\n".join(
            r if not r.strip() or r.lstrip().startswith("#") or SEGNAPOSTO.search(r) or re.search(r"[=:]\s*$", r)
            else _segnaposto(r) for r in testo.split("\n"))
    # valori gia' visti, ricomparsi altrove (es. nell'uscita di un comando)
    for valore in sorted(_SEGNAPOSTI, key=len, reverse=True):
        if len(valore) >= 6 and valore in testo:
            testo = testo.replace(valore, _SEGNAPOSTI[valore])
    return testo


def ripristina(testo: str) -> str:
    """Rimette i valori veri. ValueError se un segnaposto non si conosce piu' (mai scriverlo
    nel file al posto della chiave)."""
    def vero(m: re.Match) -> str:
        if m.group(0) not in _VALORI:
            raise ValueError("Segnaposto non più valido: rileggi il file che contiene il segreto e riprova.")
        return _VALORI[m.group(0)]

    return SEGNAPOSTO.sub(vero, testo)
