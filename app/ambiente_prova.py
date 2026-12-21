"""Il «Jack di prova» (JACK_AMBIENTE=prova, guida in docs/jack_di_prova.md): un secondo Jack, con un database suo, dove
provare le modifiche prima di pubblicarle. Qui dentro le regole che gli impediscono di toccare dati, soldi o persone vere:

- all'avvio si rifiuta di partire se il database e' quello vero, se la chiave di Stripe e' quella dei soldi veri o se
  l'archivio dei file e' quello vero (problemi_avvio, chiamata da config.py; segno_nel_database, appena acceso);
- le email partono solo verso EMAIL_PROVA: le altre si scrivono nei log, con i link (per confermare gli account finti);
- le notifiche arrivano solo all'account con l'email EMAIL_PROVA;
- i pagamenti accettano solo le chiavi di prova di Stripe (sk_test_);
- robots.txt chiude tutto ai motori di ricerca e ogni pagina ha in alto la striscia «Jack di prova»;
- il server non si tiene sveglio da solo (app/main.py): Render gratis da' 750 ore al mese per tutto l'account.

I lavori a orario (buongiorno, promemoria, Jack che si fa vivo, backup per email, «Jack ti chiama») restano accesi:
girano come sul Jack vero, ma quello che manderebbero fuori passa dalle email e dalle notifiche, e li' si ferma.

Senza JACK_AMBIENTE=prova niente di questo file cambia qualcosa: il Jack vero resta com'era.
Qui non si importa config in cima: config.py importa questo file mentre si sta ancora caricando."""
from __future__ import annotations

import base64
import json
import os
import re
import sys
from urllib.parse import urlparse

# Il nome che si vede in alto in ogni pagina, e il robots.txt del Jack di prova: nessun motore di ricerca apre niente.
NOME = "Jack di prova"
ROBOTS = "User-agent: *\nDisallow: /\n"
# L'archivio dei file del Jack vero (Cloudflare R2): la copia notturna del database ci butta le copie vecchie.
BUCKET_VERO = "jack-allegati"
BUCKET_PROVA = "jack-prova-allegati"
# Riga interna del database (tabella preferenze_utente) che dice di chi e' il database: «vero» o «prova».
RIGA_SEGNO = "_ambiente"


def attivo() -> bool:
    """Questo server e' il Jack di prova? Letto ogni volta: costa niente, e le prove lo possono cambiare."""
    return os.environ.get("JACK_AMBIENTE", "").strip().lower() == "prova"


def _progetto(indirizzo: str) -> str:
    """Di quale progetto Supabase e' l'indirizzo: «abcd» da https://abcd.supabase.co/ (maiuscole, barre finali e
    https mancante non contano). Un dominio proprio resta intero."""
    testo = (indirizzo or "").strip().lower()
    if not testo:
        return ""
    if "://" not in testo:
        testo = "https://" + testo
    host = urlparse(testo).hostname or ""
    return host[: -len(".supabase.co")] if host.endswith(".supabase.co") else host


def _progetto_della_chiave(chiave: str) -> str:
    """Le chiavi di Supabase di tipo vecchio (eyJ...) dicono dentro di quale progetto sono («ref»). Le altre: ""."""
    parti = (chiave or "").strip().split(".")
    if len(parti) != 3:
        return ""
    try:
        dati = json.loads(base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)))
    except Exception:  # noqa: BLE001 - non e' una chiave di quel tipo: niente da controllare
        return ""
    return str(dati.get("ref") or "").lower() if isinstance(dati, dict) else ""


def problemi_avvio(env=None) -> list[str]:
    """Perche' il Jack di prova non deve partire (vuoto = puo' partire). Lo chiama config.py appena caricato."""
    env = os.environ if env is None else env
    if str(env.get("JACK_AMBIENTE", "")).strip().lower() != "prova":
        return []
    problemi = []
    stripe = str(env.get("STRIPE_SECRET_KEY", "")).strip()
    if stripe.startswith(("sk_live_", "rk_live_")):
        problemi.append("STRIPE_SECRET_KEY e' la chiave dei soldi veri (sk_live_): qui va quella di prova (sk_test_).")
    url = str(env.get("SUPABASE_URL", "")).strip()
    vero = _progetto(str(env.get("SUPABASE_URL_VERO", "")))
    if url and not vero:
        problemi.append("Manca SUPABASE_URL_VERO: scrivi l'indirizzo del database del Jack vero, serve a controllare "
                        "che questo non lo usi.")
    elif url and _progetto(url) == vero:
        problemi.append("SUPABASE_URL e' il database del Jack vero: qui va quello del progetto Supabase di prova.")
    elif vero and _progetto_della_chiave(str(env.get("SUPABASE_KEY", ""))) == vero:
        problemi.append("SUPABASE_KEY e' la chiave del database del Jack vero: qui va quella del progetto di prova.")
    bucket = str(env.get("R2_BUCKET", "")).strip()
    if bucket == BUCKET_VERO:
        problemi.append(f"R2_BUCKET e' l'archivio dei file del Jack vero: toglilo (il Jack di prova usa {BUCKET_PROVA}).")
    if str(env.get("JACK_TRASLOCO", "")).strip():
        problemi.append("JACK_TRASLOCO non va messo sul Jack di prova: manderebbe le persone a un altro server.")
    return problemi


# ------------------------------------------------------------------ email e notifiche


def _uguali(a: str, b: str) -> bool:
    return bool(a and b) and a.strip().lower() == b.strip().lower()


def email_permessa(destinatario: str) -> bool:
    """L'email puo' partire? Sul Jack vero sempre; su quello di prova solo verso EMAIL_PROVA."""
    return not attivo() or _uguali(destinatario, os.environ.get("EMAIL_PROVA", ""))


def _nascosto(indirizzo: str) -> str:
    nome, _, dominio = (indirizzo or "").partition("@")
    return (nome[:2] + "***@" + dominio) if dominio else "***"


def scrivi_email_nei_log(destinatario: str, oggetto: str, corpo_html: str) -> None:
    """Al posto dell'email: l'oggetto e i link nei log del server. Con il link si conferma un account finto."""
    link = list(dict.fromkeys(re.findall(r'href="(https?://[^"]+)"', corpo_html or "")))[:5]
    print(f"[prova] email non mandata a {_nascosto(destinatario)}: «{oggetto}»"
          + "".join(f"\n[prova]   link: {x}" for x in link), file=sys.stderr, flush=True)


def notifica_permessa(username: str) -> bool:
    """La notifica puo' partire? Sul Jack vero sempre; su quello di prova solo all'account con l'email EMAIL_PROVA."""
    if not attivo():
        return True
    da_avvisare = os.environ.get("EMAIL_PROVA", "")
    if not da_avvisare:
        return False
    try:
        from . import users
        utente = users.ottieni_utente(username) or {}
    except Exception:  # noqa: BLE001 - nel dubbio non parte
        return False
    return _uguali(str(utente.get("email") or ""), da_avvisare)


def chiave_stripe_permessa(chiave: str) -> bool:
    """Sul Jack di prova solo le chiavi di prova di Stripe: con quella dei soldi veri non parte niente."""
    return not (attivo() and (chiave or "").strip().startswith(("sk_live_", "rk_live_")))


# ------------------------------------------------------------------ il segno nel database


def segno_nel_database() -> None:
    """Il database dice di chi e': il Jack vero (su Render) ci scrive «vero» la prima volta che parte; il Jack di prova
    non parte se ci trova «vero». Cosi' anche un indirizzo copiato male in SUPABASE_URL_VERO non basta per sbagliare."""
    from . import config, preferenze

    if not (config.SUPABASE_URL and config.SUPABASE_KEY):
        return
    prova = attivo()
    if not prova and not os.environ.get("RENDER_EXTERNAL_URL"):
        return  # il Jack sul PC puo' usare anche il database di prova: il segno lo mette solo il server vero
    segnato = str(preferenze.interni(RIGA_SEGNO).get("_tipo") or "")
    if prova and segnato == "vero":
        raise RuntimeError("Jack di prova: questo database e' quello del Jack vero. Su Render metti in SUPABASE_URL e "
                           "SUPABASE_KEY quelli del progetto Supabase di prova (guida: docs/jack_di_prova.md).")
    if not prova and segnato == "prova":
        print("[avvio] ATTENZIONE: il database risulta quello del Jack di prova, non quello vero.", file=sys.stderr, flush=True)
        return
    if not segnato:
        preferenze.aggiorna_interni(RIGA_SEGNO, lambda d: d.__setitem__("_tipo", "prova" if prova else "vero"))


# ------------------------------------------------------------------ pagine


# La striscia in alto: una riga sottile color ambra su tutta la larghezza e un'etichetta piccola al centro. Non prende
# i clic (pointer-events: none) e non sposta niente della pagina.
_STRISCIA = (
    '<div id="jack-prova" aria-hidden="true" style="position:fixed;top:0;left:0;right:0;height:2px;background:#f2a531;'
    'z-index:2147483647;pointer-events:none"><span style="position:absolute;top:0;left:50%;transform:translateX(-50%);'
    'margin-top:env(safe-area-inset-top,0px);background:#f2a531;color:#2b1d05;font:600 11px/1 system-ui,-apple-system,'
    'Segoe UI,Roboto,sans-serif;letter-spacing:.02em;padding:4px 10px 5px;border-radius:0 0 8px 8px;white-space:nowrap">'
    f'{NOME}</span></div>'
)
_RE_BODY = re.compile(rb"<body\b[^>]*>", re.IGNORECASE)
_RE_TITLE = re.compile(rb"<title>", re.IGNORECASE)


def con_striscia(html: bytes) -> bytes:
    """La pagina con la striscia appena dopo <body> e «Prova ·» davanti al titolo (le schede si distinguono)."""
    m = _RE_BODY.search(html)
    if not m or b'id="jack-prova"' in html:
        return html
    html = html[: m.end()] + _STRISCIA.encode("utf-8") + html[m.end():]
    return _RE_TITLE.sub(b"<title>Prova \xc2\xb7 ", html, count=1)


class _PagineDiProva:
    """Sul Jack di prova: robots.txt che chiude tutto, «noindex, nofollow» su ogni risposta e la striscia in ogni pagina
    HTML. Sta dentro la compressione (vedi aggancia): le pagine qui passano ancora in chiaro."""

    def __init__(self, app_asgi):
        self.app = app_asgi

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        if scope.get("path") == "/robots.txt":
            corpo = ROBOTS.encode("utf-8")
            await send({"type": "http.response.start", "status": 200, "headers": [
                (b"content-type", b"text/plain; charset=utf-8"), (b"content-length", str(len(corpo)).encode()),
                (b"cache-control", b"no-cache"), (b"x-robots-tag", b"noindex, nofollow")]})
            await send({"type": "http.response.body", "body": corpo})
            return
        inizio: dict | None = None
        pezzi: list[bytes] = []
        con_corpo = scope.get("method") != "HEAD"

        async def manda(msg):
            nonlocal inizio
            if msg["type"] == "http.response.start":
                intestazioni = [(k, v) for k, v in msg.get("headers") or [] if k.lower() != b"x-robots-tag"]
                intestazioni.append((b"x-robots-tag", b"noindex, nofollow"))
                msg = {**msg, "headers": intestazioni}
                nomi = {k.lower(): v for k, v in intestazioni}
                if (con_corpo and msg.get("status") not in (204, 304) and b"content-encoding" not in nomi
                        and nomi.get(b"content-type", b"").lower().startswith(b"text/html")):
                    inizio = msg  # si aspetta tutta la pagina (di solito un pezzo solo) per metterci la striscia
                    return
                await send(msg)
                return
            if inizio is not None and msg["type"] == "http.response.body":
                pezzi.append(msg.get("body") or b"")
                if msg.get("more_body"):
                    return
                corpo = con_striscia(b"".join(pezzi))
                intestazioni = [(k, v) for k, v in inizio["headers"] if k.lower() != b"content-length"]
                intestazioni.append((b"content-length", str(len(corpo)).encode()))
                await send({**inizio, "headers": intestazioni})
                await send({"type": "http.response.body", "body": corpo})
                return
            await send(msg)

        await self.app(scope, receive, manda)


_COMPITI: set = set()  # i compiti partiti in sottofondo: tenuti qui finche' finiscono


def aggancia(app) -> None:
    """Da app/main.py, prima della compressione. Sul Jack vero aggiunge solo il controllo del segno nel database."""
    import asyncio

    async def _segno() -> None:
        try:
            await asyncio.to_thread(segno_nel_database)
        except RuntimeError:
            raise  # il Jack di prova sul database vero: il server non parte
        except Exception as exc:  # noqa: BLE001 - il database non risponde: lo dicono gia' gli altri controlli
            print(f"[avvio] segno del database non letto: {exc!r}", file=sys.stderr, flush=True)

    async def _controlla_segno() -> None:
        if attivo():
            await _segno()  # il Jack di prova aspetta la risposta: sul database vero non deve nemmeno aprire
        else:
            compito = asyncio.create_task(_segno())  # il Jack vero non aspetta: la prima pagina arriva subito
            _COMPITI.add(compito)
            compito.add_done_callback(_COMPITI.discard)

    app.on_event("startup")(_controlla_segno)  # come in main.py: add_event_handler non c'e' piu' nel FastAPI del server
    if attivo():
        app.add_middleware(_PagineDiProva)
        print(f"[avvio] {NOME}: email solo a EMAIL_PROVA, pagamenti solo di prova, nessun motore di ricerca.",
              file=sys.stderr, flush=True)
