"""Aiuti comuni a tutte le rotte: pagine con impronta, corpo JSON, utente collegato, eventi SSE."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import hmac
import html
import ipaddress
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse
from pathlib import Path
from starlette.requests import HTTPConnection

from . import argini, auth, config, moduli, piani, protezione, regole_pagine, sito_chiuso, sono_io


ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

_RE_ASSET = re.compile(r'(["\'])(/static/[A-Za-z0-9_./-]+\.(?:js|css|png|webp|ico|json))\1')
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


def pagina_che_non_ce(titolo: str = "", sito: str = "", forse: bool = True) -> HTMLResponse:
    """404 per una persona (static/non-trovata.html), col suo titolo: un link spento, un'app tolta. sito: l'indirizzo di Jack
    davanti ai link, se la pagina si apre da un altro dominio. forse: la riga «Forse il link è vecchio…» (no se e' spento apposta)."""
    testo = sito_chiuso.senza_apri((STATIC / "non-trovata.html").read_text(encoding="utf-8"))
    if titolo:
        testo = testo.replace("Questa pagina non c'è.", titolo).replace("Pagina non trovata · Jack", titolo)
    if not forse:
        testo = re.sub(r"\s*<p>Forse [^<]*</p>", "", testo)
    testo = versiona_asset(testo)
    if sito:
        testo = re.sub(r'((?:href|src)=")/', rf"\g<1>{sito.rstrip('/')}/", testo)
    return HTMLResponse(testo, status_code=404, headers={"Cache-Control": "no-cache", "X-Robots-Tag": "noindex"})


def pagina_piccola(titolo: str, corpo: str, stato: int = 200, con: str = "", esce: bool = False) -> HTMLResponse:
    """Una pagina di passaggio che si apre in Chrome e non nell'app (il ritorno da Google, il codice di un collegamento, Alexa), con lo
    stile di quelle di accesso (accesso.css). titolo e corpo sono HTML: quello che viene da fuori va ripulito prima. con: il segno
    dell'app che si collega (/static/connettori/…), accanto a quello di Jack. esce: dopo il suo modulo si va su un altro sito."""
    logo = '<img class="a-logo" src="/static/icons/jack-apple-180.png" alt="">'
    if con:
        # «con» oggi e' sempre un percorso fisso (/static/connettori/…), ma lo si ripulisce comunque: se un giorno ci
        # arrivasse un valore da fuori, non potrebbe uscire dall'attributo src e infilare altro HTML.
        logo = f'<div class="a-coppia"><img src="{html.escape(con, quote=True)}" alt="">{logo}</div>'
    return HTMLResponse(versiona_asset(
        '<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        '<title>Jack</title><script src="/static/lingua.js"></script><meta name="robots" content="noindex"><link rel="icon" type="image/png" href="/static/icons/jack-favicon.png">'
        '<link rel="stylesheet" href="/static/font/inter.css"><link rel="stylesheet" href="/static/accesso.css"><script src="/static/aspetto.js"></script></head>'
        '<body class="pagina-accesso"><div class="a-pagina"><main class="a-colonna"><div class="a-scheda">'
        f'{logo}<h1>{titolo}</h1>{corpo}</div></main></div></body></html>'), status_code=stato, headers={
            "Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
            # Scritte qui e non da main.py: la pagina di un errore del server non passa di la'.
            "Content-Security-Policy": regole_pagine.pagina(cornici="'none'", moduli="" if esce else "'self'")})


def versiona_asset(html: str) -> str:
    """Aggiunge «?v=<hash>» agli script, agli stili e alle immagini della pagina (vedi _pagina). Solo cosi' restano nel dispositivo anche
    senza rete (static/sw.js): il logo in alto, senza, diventava un'immagine rotta."""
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
    if len(grezzo) > 1_000_000 and not await asyncio.to_thread(argini.json_leggero, grezzo) or not moduli.ci_sta(grezzo):
        raise _CorpoNonValido
    try:
        dati = json.loads(grezzo)
    except (ValueError, RecursionError):
        raise _CorpoNonValido from None
    if not isinstance(dati, dict):
        raise _CorpoNonValido
    return dati


_LOCALI = {"127.0.0.1", "::1", "localhost"}

# Le reti di Cloudflare (www.cloudflare.com/ips): su Render ogni richiesta passa prima da li'.
_RETI_CLOUDFLARE = tuple(ipaddress.ip_network(rete) for rete in (
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18", "108.162.192.0/18",
    "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17", "162.158.0.0/15", "104.16.0.0/13",
    "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22", "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32",
    "2405:b500::/32", "2405:8100::/32", "2a06:98c0::/29", "2c0f:f248::/32"))


def _ip(testo: str):
    """Il testo come indirizzo IP (anche scritto «1.2.3.4:5678» o «[2001:db8::1]:443»), None se non lo e'."""
    testo = str(testo or "").strip().strip('"')
    if testo.startswith("["):
        testo = testo[1:].split("]")[0]
    elif testo.count(":") == 1:
        testo = testo.split(":")[0]
    try:
        ip = ipaddress.ip_address(testo.split("%")[0])
    except ValueError:
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def _rete(indirizzo: str) -> str:
    """La «rete» da cui si chiama, per contare i tentativi: l'indirizzo IPv4 cosi' com'e'; per IPv6 i primi 64 bit,
    perche' ogni casa (o server) ne riceve un blocco intero e chi vuole provare all'infinito ne cambia uno a ogni
    tentativo."""
    ip = _ip(indirizzo)
    if ip is None:
        return str(indirizzo or "?").strip().lower()
    if ip.version == 6:
        return str(ipaddress.ip_network(f"{ip}/64", strict=False))
    return str(ip)


def impronta_indirizzo(indirizzo: str) -> str:
    """L'indirizzo IP non si tiene mai in chiaro: i limiti dei tentativi (che si salvano anche nel database, vedi
    tentativi.py) contano un'impronta fatta con la chiave segreta del server. Stessa rete, stessa impronta;
    dall'impronta non si torna all'indirizzo senza quella chiave."""
    chiave = (config.SECRET_KEY or "jack").encode()
    return "ip." + hmac.new(chiave, ("rete|" + _rete(indirizzo)).encode(), hashlib.sha256).hexdigest()[:24]


def _indirizzo_client(request: Request) -> str:
    """Chi chiama, per il blocco dei tentativi (login, registrazioni, reset): l'IMPRONTA del suo indirizzo, mai
    l'indirizzo in chiaro (impronta_indirizzo)."""
    return impronta_indirizzo(_indirizzo_vero(request))


def _da_inoltro(inoltrati: str, da_cloudflare: str = "") -> str:
    """Chi ha chiamato, letto da X-Forwarded-For ('' se non c'e'). Ogni passaggio davanti a Jack aggiunge IN FONDO
    l'indirizzo da cui ha ricevuto la richiesta; i valori piu' a sinistra li puo' inventare chi chiama. Su Render in
    fondo ci sono i passaggi di Render stesso (indirizzi interni) e di Cloudflare, uguali per tante persone: contando
    l'ultimo valore i limiti «per rete» (5 iscrizioni l'ora, 15 password sbagliate) diventavano di tutti.
    Si parte dal fondo saltando gli indirizzi interni: il primo indirizzo pubblico e' quello da cui e' arrivata la
    richiesta. Se e' di Cloudflare, la richiesta e' passata da li' e l'indirizzo vero e' quello che Cloudflare scrive
    in CF-Connecting-IP (chi chiama non puo' cambiarlo). Se non si trova nessun indirizzo pubblico vale l'ultimo."""
    valori = [v.strip() for v in str(inoltrati or "").split(",") if v.strip()]
    for valore in reversed(valori):
        ip = _ip(valore)
        if ip is None:
            break  # non e' un indirizzo: l'ha scritto chi chiama, piu' a sinistra non ci si fida
        if not ip.is_global:  # indirizzo interno (10.x, 192.168.x...): un passaggio di Render, non chi chiama
            continue
        if any(ip in rete for rete in _RETI_CLOUDFLARE):
            vero = _ip(da_cloudflare)
            if vero is not None:
                return str(vero)
            continue
        return str(ip)
    return valori[-1] if valori else ""


def _indirizzo_vero(request: Request) -> str:
    """Indirizzo di chi chiama. X-Forwarded-For lo scrive chi sta davanti a Jack (Render, tunnel): quale dei suoi
    valori conta lo decide _da_inoltro. Sul PC, se chi chiama non e' il PC stesso (telefono in Wi-Fi) nessun proxy
    e' davanti: l'intestazione si ignora."""
    peer = request.client.host if request.client else "?"
    if config.DATI_LOCALI and peer not in _LOCALI:
        return peer
    # Se nei log (riga «[indirizzi]») l'indirizzo scelto risulta uguale per tutti, su Render si mette
    # IP_DA_INTESTAZIONE=cf-connecting-ip (o true-client-ip): lo scrive Cloudflare, chi chiama non puo' inventarlo.
    scelta = os.environ.get("IP_DA_INTESTAZIONE", "").strip().lower()
    scelto = ""
    if scelta and scelta != "x-forwarded-for":
        scelto = request.headers.get(scelta, "").split(",")[0].strip()
    if not scelto:
        scelto = _da_inoltro(request.headers.get("x-forwarded-for", ""), request.headers.get("cf-connecting-ip", ""))
    _mostra_intestazioni(request, peer, scelto or peer)
    return scelto or peer


_VISTI = [0]


def _mostra_intestazioni(request: Request, peer: str, scelto: str = "") -> None:
    """Solo le prime 3 richieste dopo ogni avvio, sul server pubblico: nei log di Render si vede quale
    intestazione porta l'indirizzo vero e quale Jack ha scelto (da controllare una volta: deve cambiare da persona a
    persona; se no, IP_DA_INTESTAZIONE)."""
    if _VISTI[0] >= 3 or not config.SERVER_PUBBLICO or "x-forwarded-for" not in request.headers:
        return
    _VISTI[0] += 1
    h = request.headers
    print(f"[indirizzi] x-forwarded-for={h.get('x-forwarded-for', '')!r} cf-connecting-ip={h.get('cf-connecting-ip', '')!r} "
          f"true-client-ip={h.get('true-client-ip', '')!r} diretto={peer!r} scelto={scelto!r}", flush=True)


def _require_user(request: Request) -> str | None:
    """Chi e' entrato (None se nessuno). Ogni tanto il controllo della sessione rilegge il database: dalle rotte
    async conviene `await asyncio.to_thread(_require_user, request)`, oppure scalda_sessione qui sotto."""
    return auth.get_current_user(request)


# Suoi: non aspettano i lavori lenti. Erano 8: con 300 persone che aprono l'app insieme (ognuna 5 richieste, ognuna
# con un controllo da rileggere) la fila arrivava a decine di secondi, e dietro aspettavano anche le richieste di chi
# era gia' dentro. Ora qui arrivano solo i controlli che leggono davvero il database (vedi scalda_sessione).
_THREAD_SESSIONI = ThreadPoolExecutor(max_workers=32, thread_name_prefix="sessione")

# Quanti thread aspettano il database insieme. Ogni lettura di Supabase tiene fermo un thread per 30-80 ms (o di piu'
# col server lontano) senza usare il processore. Python ne dava min(32, processori + 4) ad asyncio.to_thread (12 su un
# PC con 8 processori, 5 su un server con 1) e 40 alle rotte scritte con «def»: con 150-300 persone insieme le
# richieste facevano la fila per un thread libero (prova di carico del 21/12, tests/carico_utenti.py: messaggi da 32 s
# con 300 persone, e il ciclo principale fermo). Ogni thread fermo costa poca memoria. JACK_THREAD per cambiarlo.
THREAD_ATTESE = max(16, int(os.environ.get("JACK_THREAD", "") or 100))


def allarga_thread() -> None:
    """All'avvio del server (dentro il ciclo principale): piu' thread per asyncio.to_thread e per le rotte «def»."""
    import anyio.to_thread

    asyncio.get_running_loop().set_default_executor(
        ThreadPoolExecutor(max_workers=THREAD_ATTESE, thread_name_prefix="attese"))
    limite = anyio.to_thread.current_default_thread_limiter()
    limite.total_tokens = max(limite.total_tokens, THREAD_ATTESE)


async def scalda_sessione(conn: HTTPConnection) -> None:
    """Da mettere come dipendenza di tutta l'app (FastAPI(dependencies=[Depends(scalda_sessione)])): prima di ogni
    rotta fa il controllo della sessione in un thread. Quel controllo, quando la sua memoria di un minuto e' scaduta,
    rilegge il database: fatto dentro una rotta async fermava per un attimo tutto Jack. Cosi' la rotta, quando chiama
    _require_user, trova la risposta gia' in memoria. E ricorda chi ha fatto la richiesta (sono_io.py)."""
    gettone = conn.cookies.get(auth.COOKIE_NAME)
    sono_io.RICHIESTA.set((gettone or "", conn.headers.get("user-agent", "")[:400] if gettone else ""))
    if gettone and not auth.controllo_in_memoria(gettone):  # gia' tutto in memoria (quasi sempre): niente thread
        with contextlib.suppress(Exception):  # se il database non risponde lo dira' la rotta, come prima
            await asyncio.get_running_loop().run_in_executor(_THREAD_SESSIONI, auth.read_session, gettone)


# --- Gestione (solo per chi gestisce Jack) ---------------------------------------------

async def _gestore(request: Request) -> tuple[str, JSONResponse | None]:
    """(chi gestisce Jack, None), o ("", la risposta da dare). Come per i PC e le app collegate, da un dispositivo nuovo prima il «Sì, sono io»;
    poi serve la verifica in due passaggi accesa («proteggi»: che cosa resta da fare, per la guida)."""
    user = _require_user(request)
    if not user or not piani.amministratore(user):
        return "", JSONResponse({"error": "Solo per chi gestisce Jack."}, status_code=403)
    if no := await sono_io.manca(sul_pc=False):
        return "", JSONResponse({"error": no}, status_code=403)
    if (resta := await asyncio.to_thread(protezione.prima_della_gestione, user)) is not None:
        return "", JSONResponse({"error": "La Gestione si apre solo con la verifica in due passaggi accesa.", "proteggi": resta}, status_code=403)
    return user, None


# Risposte in preparazione, per utente: {conv_id: inizio}. Il lavoro continua sul server anche
# se la pagina si chiude, e il risultato viene salvato nella conversazione.
_IN_CORSO: dict[str, dict[str, float]] = {}
_TESTI_IN_CORSO: dict[tuple, str] = {}


_LAVORI_IN_CORSO: set = set()  # un lavoro lungo va avanti anche se il telefono si spegne


def _sse(tipo: str, dato) -> bytes:
    return f"data: {json.dumps({'t': tipo, 'd': dato}, ensure_ascii=False)}\n\n".encode("utf-8")
