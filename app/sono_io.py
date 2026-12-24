"""Un dispositivo mai visto e i PC dell'utente: «Sì, sono io» (23/12/2026).

Dai PC si arriva a tutto: file, programmi, la posta gia' aperta. Una password invece si indovina, o e' la stessa di un altro sito a cui
l'hanno rubata. Chi entra con la sola password da un browser che l'account non ha mai usato puo' chattare subito, ma per comandare i PC
(e per collegare altri modi di entrare, che da li' in poi varrebbero da soli, o aprire la Gestione) tocca «Sì, sono io» nell'email. Una volta
per dispositivo.
Non si chiede a chi ha dato di piu' della password (il codice dei due passaggi, Google, Apple, un link arrivato per email), a chi non ha
un'email a cui mandarlo, ne' per il PC che si e' presentato proprio da quel dispositivo: chi installa Jack sul suo computer e' seduto li'.

Nella sessione c'e' scritto che aspetta («n», auth.create_session_token). Tra i dati dell'account, chi ha gia' avuto il si' (_confermati)
e quali PC si sono presentati da quel dispositivo (_pc_di_qui): se una voce si perde si richiede, mai il contrario.
"""
from __future__ import annotations

import asyncio
import functools
import hashlib
import hmac
import os
import re
import time
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from itsdangerous import BadSignature, URLSafeTimedSerializer

from . import auth, conferme, config, dispositivi, due_passaggi, email_limiti, email_sender, piani, preferenze, tentativi

COOKIE = "jack_noto"          # in questo browser l'account e' gia' entrato: e' uno dei suoi
DURATA_COOKIE = 400 * 86400   # il massimo che i browser accettano; si rimette da solo
VALIDO = 24 * 3600            # il link dell'email
RIMANDA_DOPO = 600            # secondi tra un'email e la prossima, per lo stesso dispositivo
AL_GIORNO = 6                 # email per account, di piu' no
# Da quest'ora ogni accesso dice se aspetta il si' o no («n», 1 o 0). Quelli di prima, che non lo dicono, restano buoni.
SCRITTO_DAL = datetime(2026, 12, 24, 6, 0, tzinfo=timezone(timedelta(hours=1))).timestamp()

# Chi ha fatto la richiesta: (l'accesso com'era nel cookie, il browser). Lo mette web_comune.scalda_sessione prima di ogni rotta e lo
# ereditano i compiti che ne nascono (la risposta in chat). Fuori da una richiesta non c'e' nessuno da confermare.
RICHIESTA: ContextVar[tuple[str, str]] = ContextVar("jack_richiesta", default=("", ""))

# Una risposta partita da sola (un messaggio in attesa, un'attivita' programmata): nessuno la sta guardando, e i PC non si toccano.
# (utente, dispositivo): di chi l'aveva scritta, se allora aspettava ancora il «Sì, sono io»; se no il dispositivo e' vuoto.
DA_SOLO: ContextVar[tuple[str, str] | None] = ContextVar("jack_da_solo", default=None)
SENZA_NOME = "-"

_SI: set[tuple[str, str]] = set()   # (utente, dispositivo) gia' confermati, per non rileggerlo a ogni gesto
_PARTITE: dict[tuple[str, str], float] = {}
_INVII = tentativi.Registro("sono-io", tenuta=86400)


def _firma(sale: str) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt=sale)


# ------------------------------------------------------------------ i browser dell'account
def _impronta(username: str) -> str:
    return hmac.new((config.SECRET_KEY or "jack").encode(), f"noto|{username}".encode(), hashlib.sha256).hexdigest()[:20]


def _noti(request) -> list[str]:
    try:
        voci = _firma("jack-noto").loads(request.cookies.get(COOKIE, ""), max_age=DURATA_COOKIE)
        return [v for v in voci if isinstance(v, str)]
    except (BadSignature, TypeError, ValueError):
        return []


def noto(request, username: str) -> bool:
    """Da questo browser nell'account ci e' gia' entrato."""
    return _impronta(username) in _noti(request)


def mai_visto(request, username: str) -> bool:
    """Dopo una password giusta: questo browser e' nuovo per l'account, e c'e' un'email a cui chiederlo? Legge il database."""
    from . import collegamento_pc
    if collegamento_pc.locale() or noto(request, username) or due_passaggi.attivo(username):
        return False
    # Chi gestisce Jack e non ha un'email aspetta lo stesso, finche' non la mette da un dispositivo gia' suo.
    return conferme.serve(username) or bool(email_sender.servizio_configurato() and piani.amministratore(username))


def ricorda(request, risposta, username: str) -> None:
    """Questo browser e' dell'account (piu' account sullo stesso computer: gli ultimi cinque)."""
    noti, suo = _noti(request), _impronta(username)
    if suo not in noti:
        risposta.set_cookie(COOKIE, _firma("jack-noto").dumps([*noti, suo][-5:]), max_age=DURATA_COOKIE, httponly=True, samesite="lax")


# ------------------------------------------------------------------ aspetta ancora il si'?
def _ha_il_si(username: str, sid: str, pc: str = "") -> bool:
    if sid in ("", SENZA_NOME):
        return False
    if (username, sid) in _SI:
        return True
    try:
        dati = preferenze.interni(username)
    except Exception:  # noqa: BLE001 - il database non risponde: non si sa, quindi no
        return False
    if sid in (dati.get("_confermati") or []):
        if len(_SI) > 5000:
            _SI.clear()
        _SI.add((username, sid))
        return True
    return bool(pc) and pc in ((dati.get("_pc_di_qui") or {}).get(sid) or [])


def _da_chiedere(sessione: dict) -> bool:
    """L'accesso e' nato con la sola password da un dispositivo nuovo? Uno senza «n» nato dopo SCRITTO_DAL l'ha firmato un Jack di prima,
    rimasto acceso da qualche parte: di quel dispositivo non dice niente, quindi si chiede."""
    from . import collegamento_pc
    n = sessione.get("n")
    if n is None:
        n = float(sessione.get("t") or 0) > SCRITTO_DAL
    return bool(n) and not collegamento_pc.locale()


def aspetta(sessione: dict | None) -> bool:
    """Un accesso con la sola password da un dispositivo nuovo, senza ancora il «Sì, sono io». Puo' leggere il database."""
    return bool(sessione) and _da_chiedere(sessione) and not _ha_il_si(sessione["u"], str(sessione.get("s") or ""))


def nuovo() -> tuple[str, str]:
    """(utente, dispositivo) di chi ha fatto questa richiesta, se e' entrato con la sola password da un dispositivo nuovo; se no ("", "").
    Non guarda se intanto l'accesso e' stato chiuso: chiuso non vuol dire confermato."""
    if solo := DA_SOLO.get():
        return solo if solo[1] else ("", "")
    gettone, _browser = RICHIESTA.get()
    sessione = auth.scritta(gettone) if gettone else {}
    return (str(sessione.get("u") or ""), str(sessione.get("s") or SENZA_NOME)) if sessione and _da_chiedere(sessione) else ("", "")


def segna_pc(dati: dict, pc_id: str) -> None:
    """Un computer mai visto dall'account si e' presentato da questo dispositivo: chi c'e' davanti e' seduto li'. dati: quelli
    dell'account, da dentro preferenze.aggiorna_interni."""
    _utente, sid = nuovo()
    if sid and not any(pc_id in (dati.get(k) or {}) for k in ("_pc_code", "_pc_tolti", "_pc_giri", "_pc_proposte")):
        voci = dict(dati.get("_pc_di_qui") or {})
        voci[sid] = [*(voci.pop(sid, None) or []), pc_id][-5:]
        dati["_pc_di_qui"] = dict(list(voci.items())[-20:])


# In una tabella, perche' la pagina le traduca nella lingua di chi legge (scripts/estrai_frasi.py).
FRASI = {"mandata": "È la prima volta che entri da questo dispositivo. Per sicurezza apri l'email che ti ho mandato a {} alle {} e tocca il pulsante, poi riprova.",
         "troppe": "È la prima volta che entri da questo dispositivo e devo sapere che sei tu. Oggi ti ho già mandato diverse email a {}: apri l'ultima e tocca il pulsante, o riprova domani.",
         "senza_email": "È la prima volta che entri da questo dispositivo e il tuo account non ha un'email. Aggiungila da un dispositivo dove sei già dentro, poi riprova.",
         "non_parte": "È la prima volta che entri da questo dispositivo e devo sapere che sei tu, ma adesso non riesco a mandarti l'email. Riprova tra poco."}


class SenzaEmail(LookupError):
    """Non c'e' un'email a cui chiederlo: succede solo a chi gestisce Jack (mai_visto)."""


def puo(chi: tuple[str, str], pc: str = "") -> bool:
    """Chi aveva fatto quella richiesta (nuovo() di allora) puo' toccare quel PC? Come manca(), ma senza mandare l'email: per quello che
    fa Jack da se'. Puo' leggere il database."""
    return not chi[1] or _ha_il_si(*chi, pc)


async def manca(pc: str = "", sul_pc: bool = True) -> str:
    """"" = si puo'. Altrimenti la frase da mostrare: serve il «Sì, sono io», e l'email per dirlo e' partita. sul_pc=False: per quello
    che non tocca i PC ma resta anche dopo aver mandato fuori il dispositivo (un'attivita' di ogni giorno, un'app collegata)."""
    if sul_pc and DA_SOLO.get():
        return "Non fatto: questa risposta è partita da sola, senza nessuno davanti, e così i computer non si toccano. L'utente può richiederlo scrivendo."
    username, sid = nuovo()
    if not sid or await asyncio.to_thread(_ha_il_si, username, sid, pc):
        return ""
    if sid == SENZA_NOME:  # un accesso di prima, che non dice quale dispositivo e': aprendo Jack ne riceve uno nuovo
        return FRASI["non_parte"]
    try:
        dati, frase = await _manda(username, sid)
    except SenzaEmail:
        return FRASI["senza_email"]
    except Exception as exc:  # noqa: BLE001 - l'email non parte, o il database non risponde: si dice e basta
        print(f"[sono io] email non mandata: {type(exc).__name__}", flush=True)
        return FRASI["non_parte"]
    return FRASI[frase].format(*dati)


async def _manda(username: str, sid: str) -> tuple[tuple, str]:
    """L'email col pulsante, al massimo una ogni RIMANDA_DOPO secondi. Ritorna quale frase dirgli e cosa metterci: a chi (mascherata) e a
    che ora e' partita, che puo' essere quella di prima. Chi ne ha ricevute piu' di una tocca quella giusta."""
    email = await asyncio.to_thread(conferme.email_di, username)
    if not email:
        raise SenzaEmail
    dove, adesso = conferme.mascherata(email), time.time()
    if adesso - (partita := _PARTITE.get((username, sid), 0)) < RIMANDA_DOPO:
        return (dove, conferme.ora_di(partita)), "mandata"
    if sum(adesso - t < 86400 for t in _INVII.get(username, [])) >= AL_GIORNO:
        return (dove,), "troppe"
    if len(_PARTITE) > 2000:
        _PARTITE.clear()
    _PARTITE[username, sid] = adesso
    tentativi.aggiungi(_INVII, username, adesso)
    browser, base = dispositivi.nome_da_user_agent(RICHIESTA.get()[1]), config.SITE_URL.rstrip("/")
    gettone = _firma("jack-sono-io").dumps([username, sid, browser])
    try:
        with email_limiti.posto("codice", email, username):
            # nell'oggetto il dispositivo e l'ora: con lo stesso oggetto la posta le mette tutte in un mucchio, e si tocca quella sbagliata
            await email_sender.invia_avviso(
                email, f"Sei entrato tu in Jack? {browser}, {conferme.ora_di(adesso)}", "Sei entrato tu?",
                f"Il {conferme.quando()} qualcuno è entrato nel tuo account Jack con la password, da <strong>{email_sender.sicuro(browser)}</strong>. "
                "Se sei tu, confermalo: da lì potrai usare tutto Jack, anche i tuoi PC, e per questo dispositivo non te lo chiederemo più.",
                link=f"{base}/sono-io/{gettone}", testo_link="Sì, sono io", nota=conferme.cosa_fare(base))
    except Exception as exc:
        _PARTITE.pop((username, sid), None)  # cosi' si puo' riprovare subito
        if isinstance(exc, email_sender.TroppeEmail) and not exc.di_tutti:
            return (dove,), "troppe"
        raise
    return (dove, conferme.ora_di(adesso)), "mandata"


# ------------------------------------------------------------------ la risposta dall'email
def leggi(gettone: str) -> tuple[str, str, str]:
    """(utente, dispositivo, «Chrome su Windows · 24 dicembre 2026 alle 18:17») del link dell'email; vuoti se e' scaduto o non e' nostro."""
    try:
        (username, sid, browser), partita = _firma("jack-sono-io").loads(gettone, max_age=VALIDO, return_timestamp=True)
        return str(username), str(sid), f"{browser} · {conferme.quando(partita)}"
    except (BadSignature, TypeError, ValueError):
        return "", "", ""


def rispondi(username: str, sid: str, si: bool) -> None:
    """«Sì, sono io» o «No»: chi non e' lui esce subito."""
    if not si:
        _SI.discard((username, sid))
        preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_confermati", [x for x in d.get("_confermati") or [] if x != sid]))
        dispositivi.rimuovi(username, sid)
        return
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__(
        "_confermati", ([x for x in d.get("_confermati") or [] if x != sid] + [sid])[-50:]))
    _SI.add((username, sid))


# ------------------------------------------------------------------ le email di Jack lette da Jack
# Con la posta collegata, a Jack si puo' chiedere di leggere anche le email che manda lui: chi ha solo la password si faceva dire da lui il
# codice o il link arrivati li'. Quelli li vede solo chi apre la posta.
_BARRA = r"(?:/|%2F|%252F|\\u002[fF])"
_SEI_CIFRE = re.compile(r"(?<!\d)\d{6}(?!\d)")
# Come sono scritte (email_sender): «482913 è il tuo codice per … — Jack», «… del tuo account Jack».
_DI_JACK = re.compile(r"(?:—|\\u2014|&mdash;|=E2=80=94)[\s_]*Jack\b|\baccount Jack\b|(?<!\d)\d{6}\s+\S{1,8}\s+il tuo codice per\b")
_COL_LINK = re.compile(r"(?i)reimposta la (?:tua )?password|conferma la tua (?:nuova )?email|sei entrato tu")
_OGNI_LINK = re.compile(r"(?i)\bhttps?:(?:/|\\/|\\u002f){2}[^\s<>\"')\]]+|\bwww\.[^\s<>\"')\]]+")
COPERTO = "(lo vede solo l'utente, aprendo l'email)"


@functools.lru_cache(maxsize=8)
def _link_nostri(*siti: str) -> re.Pattern:
    nomi = "|".join([*(re.escape(urlparse(s).netloc) for s in siti if urlparse(s).netloc), r"jack-ai[\w-]{0,40}\.onrender\.com"])
    return re.compile(rf"(?i)((?:{nomi}){_BARRA}(?:conferma|reset-password|sono-io){_BARRA})[\w.~%+-]{{12,}}")


def coperto(testo: str, di_posta: bool = False) -> str:
    """Il testo di una mail (o di uno schermo) senza i link e i codici di sicurezza di Jack. di_posta: in una mail di Jack ogni link, perche'
    chi la consegna puo' averlo riscritto (Safe Links, i link contati)."""
    di_jack = bool(_DI_JACK.search(testo))
    if di_jack and di_posta and _COL_LINK.search(testo):
        testo = _OGNI_LINK.sub(COPERTO, testo)
    testo = _link_nostri(config.SITE_URL, os.environ.get("RENDER_EXTERNAL_URL", "")).sub(rf"\1{COPERTO}", testo)
    if not di_jack:
        return testo
    return _SEI_CIFRE.sub(lambda m: COPERTO if "codice" in testo[max(0, m.start() - 200):m.end() + 200].lower() else m[0], testo)


def di_sicurezza(oggetto: str) -> bool:
    """E' una mail di Jack con dentro un codice o un link per entrare?"""
    return bool(_DI_JACK.search(oggetto) and (_SEI_CIFRE.search(oggetto) or _COL_LINK.search(oggetto)))
