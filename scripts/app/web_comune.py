"""Aiuti comuni a tutte le rotte: pagine con impronta, corpo JSON, utente collegato, eventi SSE."""
from __future__ import annotations

import hashlib
import json
import os
import re
from fastapi import Request
from fastapi.responses import HTMLResponse
from pathlib import Path

from . import auth, config, piani


ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

_RE_ASSET = re.compile(r'(["\'])(/static/[A-Za-z0-9_./-]+\.(?:js|css|png|ico|json))\1')
_IMPRONTE: dict[Path, tuple[float, str]] = {}


def _impronta(file: Path) -> str:
    """Hash breve del contenuto, ricalcolato solo se il file e' cambiato."""
    mtime = file.stat().st_mtime
    salvata = _IMPRONTE.get(file)
    if salvata and salvata[0] == mtime:
        return salvata[1]
    valore = hashlib.sha1(file.read_bytes()).hexdigest()[:10]
    _IMPRONTE[file] = (mtime, valore)
    return valore


def _pagina(nome: str) -> HTMLResponse:
    """Serve una pagina con gli asset in versione "?v=<hash>": il browser li tiene in cache
    per un anno senza richiederli al server a ogni apertura, e quando un file cambia
    cambia anche l'indirizzo, quindi non si vede mai una versione vecchia."""
    html = (STATIC / nome).read_text(encoding="utf-8")
    return HTMLResponse(versiona_asset(html), headers={"Cache-Control": "no-cache"})


def versiona_asset(html: str) -> str:
    """Aggiunge «?v=<hash>» agli script e agli stili della pagina (vedi _pagina)."""
    def versiona(m: re.Match) -> str:
        file = STATIC / m.group(2)[len("/static/"):]
        if not file.is_file():
            return m.group(0)
        return f"{m.group(1)}{m.group(2)}?v={_impronta(file)}{m.group(1)}"

    return _RE_ASSET.sub(versiona, html)


class _CorpoNonValido(Exception):
    pass


async def _corpo_json(request: Request) -> dict:
    """Corpo JSON della richiesta come dict ({} se vuoto); se malformato o non oggetto → 400, mai un 500."""
    grezzo = await request.body()
    if not grezzo:
        return {}
    try:
        dati = json.loads(grezzo)
    except ValueError:
        raise _CorpoNonValido from None
    if not isinstance(dati, dict):
        raise _CorpoNonValido
    return dati


_LOCALI = {"127.0.0.1", "::1", "localhost"}


def _indirizzo_client(request: Request) -> str:
    """Indirizzo di chi chiama, per il blocco dei tentativi di login. X-Forwarded-For lo scrive
    chi sta davanti a Jack (Render, tunnel) aggiungendo in fondo l'indirizzo vero: conta l'ultimo
    valore, perche' i precedenti li puo' inventare chi chiama. Sul PC, se chi chiama non e' il
    PC stesso (telefono in Wi-Fi) nessun proxy e' davanti: l'intestazione si ignora."""
    peer = request.client.host if request.client else "?"
    if config.DATI_LOCALI and peer not in _LOCALI:
        return peer
    _mostra_intestazioni(request, peer)
    # Se nei log si vede che l'ultimo X-Forwarded-For e' il proxy di Render (uguale per tutti), su Render si mette
    # IP_DA_INTESTAZIONE=cf-connecting-ip (o true-client-ip): lo scrive Cloudflare, chi chiama non puo' inventarlo.
    scelta = os.environ.get("IP_DA_INTESTAZIONE", "").strip().lower()
    if scelta and scelta != "x-forwarded-for":
        valore = request.headers.get(scelta, "").split(",")[0].strip()
        if valore:
            return valore
    inoltrato = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
    return inoltrato or peer


_VISTI = [0]


def _mostra_intestazioni(request: Request, peer: str) -> None:
    """Solo le prime 3 richieste dopo ogni avvio, sul server pubblico: nei log di Render si vede quale
    intestazione porta l'indirizzo vero (da controllare una volta, poi IP_DA_INTESTAZIONE se serve)."""
    if _VISTI[0] >= 3 or not config.SERVER_PUBBLICO or "x-forwarded-for" not in request.headers:
        return
    _VISTI[0] += 1
    h = request.headers
    print(f"[indirizzi] x-forwarded-for={h.get('x-forwarded-for', '')!r} cf-connecting-ip={h.get('cf-connecting-ip', '')!r} "
          f"true-client-ip={h.get('true-client-ip', '')!r} diretto={peer!r}", flush=True)


def _require_user(request: Request) -> str | None:
    return auth.get_current_user(request)


# --- Alexa: dagli Echo si parla con Jack (app/alexa.py, docs/alexa.md) ---------------------------------------
_PAGINA_PROTETTA = {"Cache-Control": "no-store", "X-Frame-Options": "DENY",
                    "Content-Security-Policy": "frame-ancestors 'none'", "Referrer-Policy": "no-referrer"}


# --- Gestione (solo per chi gestisce Jack) ---------------------------------------------

def _gestore(request: Request) -> str | None:
    user = _require_user(request)
    return user if user and piani.amministratore(user) else None


_NON_GESTORE = {"error": "Solo per chi gestisce Jack."}


# Risposte in preparazione, per utente: {conv_id: inizio}. Il lavoro continua sul server anche
# se la pagina si chiude, e il risultato viene salvato nella conversazione.
_IN_CORSO: dict[str, dict[str, float]] = {}
_TESTI_IN_CORSO: dict[tuple, str] = {}


_LAVORI_IN_CORSO: set = set()  # un lavoro lungo va avanti anche se il telefono si spegne


def _sse(tipo: str, dato) -> bytes:
    return f"data: {json.dumps({'t': tipo, 'd': dato}, ensure_ascii=False)}\n\n".encode("utf-8")
