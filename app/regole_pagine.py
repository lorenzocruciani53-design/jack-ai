"""Che cosa puo' fare una pagina di Jack nel browser di chi la apre (l'intestazione Content-Security-Policy).

Gira solo il codice di Jack: i suoi file in /static/ e i pochi pezzi scritti dentro le sue pagine, riconosciuti uno per uno
dall'impronta. Se un giorno un testo cattivo (una mail, una pagina letta, il nome di un file) finisse in una pagina come codice, il
browser non lo farebbe girare; e la pagina parla solo con Jack e coi pochi servizi scritti qui sotto.

Le impronte e gli indirizzi si leggono dai file stessi: chi cambia una pagina non deve toccare niente qui. Chi invece vuole un sito
nuovo (un'immagine, un carattere, un servizio) lo aggiunge a `pagina()`, se no il browser lo ferma: tests/test_solo_codice_di_jack.py
apre le pagine in un browser vero e dice quale regola manca.

Le pagine scritte per gli utenti hanno le loro regole: pubblicate.CSP, siti_vivi.CSP, rotte_code._risposta_anteprima e _RIQUADRO."""
import base64
import hashlib
import re
import time
from pathlib import Path
from urllib.parse import urlparse

from . import archivio, config, siti

STATIC = Path(__file__).resolve().parent.parent / "static"
_PAGINE = tuple(sorted(STATIC.rglob("*.html")))
_FILE = _PAGINE + tuple(STATIC / nome for nome in ("lingua.js", "vista.js", "code.js"))
_DENTRO = re.compile(r"<script(?![^>]*\bsrc\s*=)([^>]*)>(.*?)</script>", re.S | re.I)
_SCRITTO = re.compile(r'document\.write\("<script>(.*?)<\\/script>"\)')  # lingua.js: accende la traduzione prima degli altri file
_NOME = re.compile(r"(?=[^:]*[a-z])[a-z0-9.-]{1,253}(?::\d{1,5})?|127\.0\.0\.1(?::\d{1,5})?", re.I)
_letti = {"quando": 0.0, "segno": (), "pezzi": {}}


def _impronta(codice: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(codice.encode("utf-8")).digest()).decode() + "'"


def _pezzi() -> dict[str, str]:
    """Le impronte del codice scritto nelle pagine e gli indirizzi dei servizi che usano. Sul PC di chi programma i file cambiano a
    server acceso: si riguardano, al massimo una volta al secondo."""
    if _letti["pezzi"] and time.monotonic() - _letti["quando"] < 1:
        return _letti["pezzi"]
    segno = tuple(f.stat().st_mtime_ns for f in _FILE)
    if segno != _letti["segno"]:
        def leggi(nome: str) -> str:
            return (STATIC / nome).read_text(encoding="utf-8")

        def indirizzo(nome: str, costante: str) -> str:
            trovato = re.search(rf'const {costante} = "(https://[^"\s;,]+)"', leggi(nome))
            return trovato[1] if trovato else ""

        codici = [codice for f in _PAGINE for cosa, codice in _DENTRO.findall(f.read_text(encoding="utf-8")) if "json" not in cosa.lower()]
        codici += _SCRITTO.findall(leggi("lingua.js"))
        mani = indirizzo("vista.js", "MP")
        _letti["pezzi"] = {"impronte": " ".join(dict.fromkeys(map(_impronta, codici))), "mani": f"{mani}/" if mani else "",
                           "modello": indirizzo("vista.js", "MODELLO_MANO"), "python": indirizzo("code.js", "PYODIDE")}
        _letti["segno"] = segno
    _letti["quando"] = time.monotonic()
    return _letti["pezzi"]


def di_jack(sito: str) -> str:
    """Solo /static/: allo stesso indirizzo si aprono anche i file dei progetti degli utenti (/code/anteprima/…), che non sono codice di
    Jack. Un indirizzo fatto di numeri (il Jack di casa) in queste regole non si puo' scrivere: li' vale il sito intero."""
    dove = [f"{sito}/static/" if _NOME.fullmatch(sito) else "'self'"]
    if config.HOST_APP:  # sul dominio delle app le pagine di Jack («non c'è più») prendono i loro file da quello di Jack
        dove.append(f"{urlparse(config.SITE_URL).netloc}/static/")
    return " ".join(dove)


def pagina(sito: str = "", cornici: str = "'self'", moduli: str = "'self'", vetrina: bool = False) -> str:
    """Le regole di una pagina di Jack aperta all'indirizzo «sito». cornici: chi puo' metterla in una cornice. moduli: dove puo'
    mandare un suo modulo; '' = ovunque (Alexa: dopo il «Consenti» si torna da Amazon). vetrina: la pagina si vede anche da
    config.VETRINA, che ripete i nostri file: li' deve poter prendere quelli."""
    p = _pezzi()
    altra = f"{urlparse(config.VETRINA).netloc}/static/" if vetrina and config.VETRINA else ""
    file = f"https://{archivio._host()}" if archivio.attivo() else ""  # i file degli utenti, quando stanno nell'archivio
    regole = {
        "default-src": "'self'",
        # 'unsafe-eval' serve alle app per computer: il programma parla con la pagina cosi' (pywebview). Un testo infilato nella pagina
        # non se ne fa niente: per usarlo dovrebbe gia' girare.
        "script-src": f"{di_jack(sito)} {altra} {p['impronte']} 'unsafe-eval' {p['mani']}",
        "worker-src": "'self'",
        "style-src": f"'self' 'unsafe-inline' https://{urlparse(siti.CARATTERI).netloc}",
        "font-src": f"'self' data: https://{urlparse(siti.CARATTERI).netloc}",
        "img-src": f"'self' data: blob: {file}",
        "media-src": f"'self' data: blob: {file}",
        "connect-src": f"'self' data: blob: {file} {p['python']} {p['mani']} {p['modello']}",
        "frame-src": f"'self' blob: {file}",
        "form-action": moduli,
        "object-src": "'none'",
        "base-uri": "'self'",
        "frame-ancestors": cornici,
    }
    return "; ".join(f"{nome} {' '.join(valore.split())}" for nome, valore in regole.items() if valore)
