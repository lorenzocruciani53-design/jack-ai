"""La sentinella: un avviso a chi gestisce Jack quando qualcosa si rompe, prima che se ne accorgano gli utenti.

Guarda:
- `server`: risposte 5xx ed eccezioni non gestite (un middleware leggero, vedi `installa`);
- `ai`: Jack non riesce a rispondere perche' i servizi AI sono tutti pieni o guasti (una riga in ai_router.py);
- `database`: errori del database non gestiti e un piccolo controllo ogni 2 minuti (una lettura di una riga);
- `stripe`: gli avvisi (webhook) di Stripe che non riescono (dal middleware, niente righe in pagamenti);
- `tetto`: il tetto di spesa del mese del ragionamento a pagamento raggiunto (CLAUDE_TETTO_MESE);
- `quote`: la quota gratuita del giorno di un servizio AI finita (solo informativo: un'email al giorno, niente push).
- `spazio`: oggi nel database sono arrivati tantissimi dati nuovi (argini.NEL_DATABASE; solo informativo).
- `traffico`: oggi Jack ha mandato, o letto dal database, piu' del doppio della sua parte del mese (argini.IN_GIRO e RILETTO).
- `email`: le email non partono (chiave scaduta, credito finito: nessuno si iscrive piu'); `posta`: quelle del giorno stanno per finire.
- `librerie`: una libreria usata da Jack ha un difetto di sicurezza conosciuto (falle_note.py, una volta al giorno).

Come funziona: `segnala(tipo, dettaglio)` aggiunge una riga in memoria e basta (niente rete, niente database: si puo'
chiamare da qualunque punto, anche dal percorso di una risposta). Un ciclo in sottofondo, ogni 30 secondi, conta i
problemi di ogni tipo: quando superano la soglia manda UN avviso (email a SEGNALAZIONI_EMAIL e notifica ai dispositivi
di chi gestisce Jack) con un riassunto; se continua, al massimo un altro ogni ora; quando smette per un po', un
messaggio «tornato a posto». Mai testo dei messaggi o dati delle persone: solo tipo di errore, pagina e riga del codice.

Gli avvisi partono solo sul server pubblico (Render) o con SENTINELLA=1; SENTINELLA=0 li spegne. La pagina di
gestione (Impostazioni › Gestione › Controlli) mostra comunque lo stato. Tutto in memoria: dopo un riavvio si
riparte da capo. Se il server e' spento non puo' avvisare nessuno: per quello serve un controllo da fuori
(UptimeRobot su /salute, vedi il resoconto in Gestione).
"""
from __future__ import annotations

import asyncio
import os
import sys
import threading
import time
import traceback
from collections import deque

from . import falle_note

# Ogni controllo: nome per la pagina, quanti problemi in quanti minuti fanno scattare l'avviso, ogni quanto al massimo
# si ripete, dopo quanti minuti senza problemi e' «tornato a posto». «a_stato»: non conta eventi, guarda una condizione
# (tetto, quote). «informativo»: solo email, niente push e niente «tornato a posto». «a_posto»: la frase quando e' verde (o chi la sa dire).
CONTROLLI: dict[str, dict] = {
    "server": {"nome": "Server", "soglia": 5, "finestra": 10, "ripeti": 60, "calma": 15,
               "uno": "errore del server", "tanti": "errori del server",
               "a_posto": "Nessun errore del server negli ultimi 10 minuti."},
    "ai": {"nome": "Risposte di Jack", "soglia": 4, "finestra": 10, "ripeti": 60, "calma": 15,
           "uno": "risposta non data", "tanti": "risposte non date",
           "a_posto": "Nessuna richiesta rimasta senza risposta negli ultimi 10 minuti."},
    "database": {"nome": "Database", "soglia": 2, "finestra": 10, "ripeti": 60, "calma": 10,
                 "uno": "errore del database", "tanti": "errori del database",
                 "a_posto": "Nessun errore del database negli ultimi 10 minuti."},
    "stripe": {"nome": "Pagamenti", "soglia": 2, "finestra": 60, "ripeti": 120, "calma": 60,
               "uno": "avviso di Stripe non riuscito", "tanti": "avvisi di Stripe non riusciti",
               "a_posto": "Nessun avviso di Stripe (pagamenti, abbonamenti) fallito nell'ultima ora."},
    "email": {"nome": "Email", "soglia": 3, "finestra": 30, "ripeti": 120, "calma": 60,
              "uno": "email non partita", "tanti": "email non partite",
              "a_posto": "Nessuna email rimasta a terra negli ultimi 30 minuti."},
    "posta": {"nome": "Email del giorno", "a_stato": True, "ripeti": 24 * 60,
              "a_posto": "Le email di oggi bastano per tutti."},
    "librerie": {"nome": "Librerie", "a_stato": True, "ripeti": falle_note.SI_RIDICE // 60, "a_posto": falle_note.a_posto},
    "tetto": {"nome": "Spesa del ragionamento a pagamento", "a_stato": True, "ripeti": 24 * 60,
              "a_posto": "La spesa del mese è sotto il tetto (CLAUDE_TETTO_MESE)."},
    "quote": {"nome": "AI gratuite", "a_stato": True, "informativo": True, "ripeti": 24 * 60,
              "a_posto": "Nessuna quota gratuita di oggi è finita."},
    "spazio": {"nome": "Spazio del database", "a_stato": True, "informativo": True, "ripeti": 24 * 60,
               "a_posto": "Oggi nel database non sono arrivati troppi dati nuovi."},
    "traffico": {"nome": "Traffico del mese", "a_stato": True, "informativo": True, "ripeti": 24 * 60,
                 "a_posto": "Oggi il traffico è normale."},
}
GIRO = 30               # secondi tra un controllo e l'altro
PING_DATABASE = 120     # secondi tra due letture di prova del database
MAX_EVENTI = 300        # per tipo, in memoria
MAX_ULTIMI = 40         # gli ultimi problemi mostrati nella pagina di gestione

_lock = threading.Lock()
_eventi: dict[str, deque] = {t: deque(maxlen=MAX_EVENTI) for t in CONTROLLI}   # (quando, dettaglio)
_ultimi: deque = deque(maxlen=MAX_ULTIMI)                                        # {quando, tipo, testo}
_stato: dict[str, dict] = {}
_condizione: dict[str, str] = {t: "" for t in CONTROLLI if CONTROLLI[t].get("a_stato")}
_ultimo_ping = {"quando": 0.0, "ok": None}
_avvisi_mandati: deque = deque(maxlen=20)   # {quando, oggetto}: per la pagina («ultimo avviso mandato alle...»)
_COMPITI: set = set()


def _vuoto() -> dict:
    return {"rosso": False, "da": 0.0, "avvisato": 0.0, "avvisi": 0, "totale": 0, "visti": 0, "ultimo_ok": 0.0}


def azzera() -> None:
    """Per i test."""
    with _lock:
        for d in _eventi.values():
            d.clear()
        _ultimi.clear()
        _avvisi_mandati.clear()
        _stato.clear()
        for t in _condizione:
            _condizione[t] = ""
        _ultimo_ping.update(quando=0.0, ok=None)


def segnala(tipo: str, dettaglio: str = "") -> None:
    """Un problema di tipo `tipo` (vedi CONTROLLI). Solo memoria: veloce e sicuro da qualunque punto e thread.
    `dettaglio` breve e SENZA dati delle persone (niente testo dei messaggi, email, nomi)."""
    if tipo not in _eventi or CONTROLLI[tipo].get("a_stato"):
        return
    adesso = time.time()
    testo = " ".join(str(dettaglio or "").split())[:200]
    with _lock:
        _eventi[tipo].append((adesso, testo))
        _ultimi.appendleft({"quando": adesso, "tipo": tipo, "testo": testo or CONTROLLI[tipo]["uno"].capitalize() + "."})


def imposta(tipo: str, problema: str) -> None:
    """Per i controlli a stato (tetto, quote): `problema` non vuoto = c'e' il problema, vuoto = tutto bene."""
    if tipo not in _condizione:
        return
    problema = " ".join(str(problema or "").split())[:300]
    with _lock:
        if problema and problema != _condizione[tipo]:
            _ultimi.appendleft({"quando": time.time(), "tipo": tipo, "testo": problema})
        _condizione[tipo] = problema


# ---------------------------------------------------------------- dal server: errori e avvisi di Stripe

_MODULI_DATABASE = ("postgrest", "supabase", "gotrue", "storage3", "realtime", "supafunc")


def _dove(scope) -> str:
    """La pagina senza dati delle persone: lo schema della rotta («/api/gestione/utenti/{username}»), non l'indirizzo
    vero; se la rotta non si sa, solo il primo pezzo («/api/…»)."""
    rotta = scope.get("route")
    schema = getattr(rotta, "path", None)
    if schema:
        return str(schema)
    pezzi = [p for p in str(scope.get("path") or "/").split("/") if p][:2]
    return "/" + "/".join(pezzi[:1]) + ("/…" if len(pezzi) > 1 else "")


def _riga_codice(exc: BaseException) -> str:
    """Il file e la riga di Jack dove e' nato l'errore («rotte_chat.py:120»): utile per capire, senza dati di nessuno."""
    try:
        for f in reversed(traceback.extract_tb(exc.__traceback__)):
            nome = f.filename.replace("\\", "/")
            if "/app/" in nome:
                return f"{nome.rsplit('/', 1)[-1]}:{f.lineno}"
    except Exception:  # noqa: BLE001
        pass
    return ""


# Chi chiude la pagina a meta' (telefono in tasca, rete persa) non e' un guasto del server.
_NON_GUASTI = ("ClientDisconnect", "WebSocketDisconnect", "EndOfStream", "BrokenResourceError", "ClosedResourceError",
               "ConnectionResetError", "BrokenPipeError")


def errore_imprevisto(scope, exc: BaseException) -> None:
    """Un'eccezione non gestita in una richiesta."""
    if type(exc).__name__ in _NON_GUASTI:
        return
    riga = _riga_codice(exc)
    dettaglio = f"{type(exc).__name__} su {_dove(scope)}" + (f" ({riga})" if riga else "")
    segnala("server", dettaglio)
    if type(exc).__module__.split(".")[0] in _MODULI_DATABASE:
        segnala("database", dettaglio)


def _da_stripe(scope) -> bool:
    return scope.get("path") == "/api/pagamenti/stripe" and any(k == b"stripe-signature" for k, _ in scope.get("headers") or ())


def risposta(scope, stato: int) -> None:
    """Ogni risposta finita: si guarda solo il numero (niente costi)."""
    if stato >= 500:
        segnala("server", f"risposta {stato} su {_dove(scope)}")
    if stato >= 400 and _da_stripe(scope):
        # Solo con la firma di Stripe nella richiesta: chi bussa a caso senza firma non conta.
        segnala("stripe", f"Jack ha risposto {stato} a un avviso di Stripe" + (" (firma non valida: controlla STRIPE_WEBHOOK_SECRET)" if stato == 400 else ""))


class _Guardiano:
    """Middleware ASGI puro (niente BaseHTTPMiddleware): guarda solo il numero della risposta e le eccezioni, non
    tocca il corpo, quindi le risposte a pezzi (chat, voce) passano come prima."""

    def __init__(self, app_asgi):
        self.app = app_asgi

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            if scope.get("type") == "lifespan":
                _avvia()  # il server parte: parte anche il giro della sentinella (senza aggiungere attese all'avvio)
            return await self.app(scope, receive, send)
        stato = [0]

        async def manda(messaggio):
            if messaggio.get("type") == "http.response.start":
                stato[0] = int(messaggio.get("status") or 0)
            await send(messaggio)

        try:
            await self.app(scope, receive, manda)
        except Exception as exc:  # noqa: BLE001 - si annota e si rilancia: la risposta 500 la da' FastAPI
            try:
                errore_imprevisto(scope, exc)
                if _da_stripe(scope):
                    segnala("stripe", f"errore imprevisto ({type(exc).__name__}) su un avviso di Stripe")
            except Exception:  # noqa: BLE001
                pass
            raise
        try:
            if stato[0]:
                risposta(scope, stato[0])
        except Exception:  # noqa: BLE001
            pass


# ---------------------------------------------------------------- i controlli a stato (in un thread, ogni giro)

_client_db = [None]


def _ping_database() -> None:
    """Una lettura di una riga, ogni PING_DATABASE secondi: se il database non risponde lo si sa anche senza utenti."""
    from . import config
    if not (config.SUPABASE_URL and config.SUPABASE_KEY):
        return
    if time.time() - _ultimo_ping["quando"] < PING_DATABASE:
        return
    _ultimo_ping["quando"] = time.time()
    try:
        if _client_db[0] is None:
            from supabase import create_client
            _client_db[0] = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
        _client_db[0].table("users").select("username").limit(1).execute()
        _ultimo_ping["ok"] = True
    except Exception as exc:  # noqa: BLE001
        _ultimo_ping["ok"] = False
        _client_db[0] = None  # alla prossima si ricollega da capo
        segnala("database", f"il controllo del database non è riuscito ({type(exc).__name__})")


def _controlla_tetto() -> None:
    from . import config
    if not getattr(config, "ANTHROPIC_API_KEY", ""):
        imposta("tetto", "")
        return
    try:
        from . import provider_claude
        s = provider_claude.spesa()
    except Exception:  # noqa: BLE001
        return
    paganti = s.get("paganti", s["dollari"])
    if paganti >= s["tetto"]:
        imposta("tetto", f"Raggiunto il tetto di spesa del mese: {paganti:.2f} $ su {s['tetto']:.0f} $. "
                         "Fino al mese prossimo Jack usa solo i modelli gratuiti (anche per chi paga).")
    else:
        imposta("tetto", "")


def _controlla_quote() -> None:
    try:
        from . import quote_ai
        finiti = sorted({r["servizio"] for r in quote_ai.riepilogo()["riposano"] if "giorno" in str(r.get("perche"))})
    except Exception:  # noqa: BLE001
        return
    imposta("quote", f"Quota gratuita di oggi finita: {', '.join(finiti)}. Jack sta usando le riserve." if finiti else "")


def _controlla_spazio() -> None:
    from . import argini
    db = argini.NEL_DATABASE
    oggi, tanto, pieno = db.tutti(), db.a_testa // 2, db.tutti() > db.di_tutti
    imposta("spazio", "" if oggi <= tanto else (
        f"Oggi nel database sono arrivati più di {(db.di_tutti if pieno else tanto) // 2**20} MB di dati nuovi. "
        "Quello gratuito ne tiene 500 in tutto, e quando è pieno Jack non salva più niente: guarda su Supabase quanto ne resta."
        + (" Chi oggi ne ha già mandati tanti si ferma fino a domani." if pieno else "")))


def _controlla_traffico() -> None:
    from . import argini, config
    esce, legge, tanto = argini.IN_GIRO, argini.RILETTO, argini.AL_GIORNO * 2
    pieno = esce.tutti() > esce.di_tutti or legge.tutti() > legge.di_tutti
    imposta("traffico", "" if max(esce.tutti(), legge.tutti()) <= tanto else (
        f"Oggi Jack ha già usato più di {(esce.di_tutti if pieno else tanto) / 2**20:.0f} MB di traffico. Il piano di Render e quello "
        f"di Supabase ne danno {config.TRAFFICO_MESE_GB:g} GB al mese, e quando finiscono Jack si ferma per tutti fino al mese dopo: "
        "guarda lì quanto ne resta." + (" Chi oggi ne ha già usato tanto si ferma fino a domani." if pieno else "")))


def _controlla_posta() -> None:
    from . import email_limiti
    imposta("posta", email_limiti.stanno_finendo())


def _controlla_librerie() -> None:
    # Solo il server pubblico, quello che poi avvisa: un Jack acceso su un PC non deve segnare come detta una cosa che non dice a nessuno.
    if not invio_attivo() or not falle_note.guarda():
        return
    problema = falle_note.problema()
    imposta("librerie", problema)
    if not problema:
        return
    nuovo = falle_note.da_dire()
    with _lock:
        st = _stato.setdefault("librerie", _vuoto())
        if nuovo:  # un'altra libreria: si dice subito, anche se di quella di prima si e' parlato ieri
            st["avvisato"] = 0.0
        elif not st["avvisi"]:  # gia' detto questa settimana, prima dell'ultimo riavvio
            st.update(rosso=True, da=time.time(), avvisato=time.time(), avvisi=1)


def controlli_periodici() -> None:
    """Lavoro con rete o database: sempre in un thread a parte, mai nel ciclo principale."""
    for f in (_ping_database, _controlla_tetto, _controlla_quote, _controlla_spazio, _controlla_traffico, _controlla_posta, _controlla_librerie):
        try:
            f()
        except Exception as exc:  # noqa: BLE001
            print(f"[sentinella] {f.__name__} non riuscito: {exc!r}", file=sys.stderr)


# ---------------------------------------------------------------- decidere gli avvisi (solo memoria, veloce)

def _ora_locale(quando: float) -> str:
    try:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        return datetime.fromtimestamp(quando, ZoneInfo("Europe/Rome")).strftime("%H:%M")
    except Exception:  # noqa: BLE001 - senza i fusi orari sul sistema: l'ora del server
        return time.strftime("%H:%M", time.localtime(quando))


def _riassunto(tipo: str, recenti: list) -> str:
    c = CONTROLLI[tipo]
    n = len(recenti)
    ultimo = next((d for _, d in reversed(recenti) if d), "")
    return (f"{n} {c['uno'] if n == 1 else c['tanti']} negli ultimi {c['finestra']} minuti."
            + (f" Ultimo: {ultimo}." if ultimo else ""))


def valuta(adesso: float | None = None) -> list[dict]:
    """Guarda ogni controllo e ritorna gli avvisi da mandare: [{tipo, oggetto, testo, push, a_posto}].
    Cambia lo stato (rosso/verde, ultimo avviso) ma non manda niente: lo fa `_manda`, fuori di qui."""
    adesso = time.time() if adesso is None else adesso
    da_mandare: list[dict] = []
    with _lock:
        for tipo, c in CONTROLLI.items():
            st = _stato.setdefault(tipo, _vuoto())
            ripeti = c["ripeti"] * 60
            if c.get("a_stato"):
                problema = _condizione.get(tipo, "")
                if problema and not st["rosso"]:
                    st.update(rosso=True, da=adesso)
                if problema and adesso - st["avvisato"] >= ripeti:
                    st.update(avvisato=adesso, avvisi=st["avvisi"] + 1)
                    da_mandare.append({"tipo": tipo, "oggetto": f"{c['nome']}: c'è un problema", "testo": problema,
                                       "push": not c.get("informativo"), "a_posto": False})
                elif not problema and st["rosso"]:
                    if st["avvisi"] and not c.get("informativo"):
                        da_mandare.append({"tipo": tipo, "oggetto": f"{c['nome']}: tornato a posto",
                                           "testo": f"{c['nome']}: tornato tutto a posto.", "push": True, "a_posto": True})
                    st.update(rosso=False, avvisi=0, avvisato=0.0, ultimo_ok=adesso)
                continue
            eventi = _eventi[tipo]
            recenti = [e for e in eventi if e[0] >= adesso - c["finestra"] * 60]
            if len(recenti) >= c["soglia"]:
                if not st["rosso"]:
                    st.update(rosso=True, da=recenti[0][0], totale=0, visti=0)
                nuovi = [e for e in recenti if e[0] > st["visti"]]
                if nuovi:
                    st["totale"] += len(nuovi)
                    st["visti"] = nuovi[-1][0]
                # Il primo avviso subito; poi uno ogni `ripeti` minuti, solo se intanto ci sono stati altri problemi.
                if not st["avvisi"] or (adesso - st["avvisato"] >= ripeti and recenti[-1][0] > st["avvisato"]):
                    st.update(avvisato=adesso, avvisi=st["avvisi"] + 1)
                    da_mandare.append({"tipo": tipo, "oggetto": f"{c['nome']}: c'è un problema",
                                       "testo": _riassunto(tipo, recenti), "push": True, "a_posto": False})
            elif st["rosso"]:
                nuovi = [e for e in recenti if e[0] > st["visti"]]
                if nuovi:
                    st["totale"] += len(nuovi)
                    st["visti"] = nuovi[-1][0]
                ultimo = eventi[-1][0] if eventi else 0.0
                if adesso - ultimo >= c["calma"] * 60:
                    if st["avvisi"]:
                        da_mandare.append({
                            "tipo": tipo, "oggetto": f"{c['nome']}: tornato a posto", "push": True, "a_posto": True,
                            "testo": (f"{c['nome']}: tornato tutto a posto. Nessun problema negli ultimi {c['calma']} minuti; "
                                      f"durante il guasto, iniziato alle {_ora_locale(st['da'])}, ci sono stati "
                                      f"{st['totale']} {c['uno'] if st['totale'] == 1 else c['tanti']}.")})
                    st.update(rosso=False, avvisi=0, avvisato=0.0, ultimo_ok=adesso)
    return da_mandare


# ---------------------------------------------------------------- mandare gli avvisi (fuori dal ciclo delle risposte)

def invio_attivo() -> bool:
    """Gli avvisi partono solo dal server pubblico (Render) o con SENTINELLA=1. SENTINELLA=0 li spegne.
    Il server vecchio del trasloco non avvisa (lo fa il nuovo)."""
    scelta = os.environ.get("SENTINELLA", "").strip()
    if scelta == "0":
        return False
    try:
        from . import trasloco
        if trasloco.attivo() and not trasloco.stesso_server():
            return False
    except Exception:  # noqa: BLE001
        pass
    if os.environ.get("JACK_AMBIENTE", "").strip().lower() == "prova" and scelta != "1":
        return False  # il Jack di prova (app/ambiente_prova.py) si rompe apposta: niente avvisi a Lorenzo
    return scelta == "1" or bool(os.environ.get("RENDER", "").strip())


def destinatario_email() -> str:
    from . import config
    return config.SEGNALAZIONI_EMAIL or ""


def amministratori() -> list[str]:
    """Chi riceve la notifica: i nomi utente di chi gestisce Jack (le email in AMMINISTRATORI non hanno un nome)."""
    try:
        from . import piani
        return sorted(a for a in piani._amministratori() if "@" not in a)
    except Exception:  # noqa: BLE001
        return []


async def _manda_email(oggetto: str, testo: str) -> None:
    from . import email_limiti, email_sender
    dest = destinatario_email()
    if not dest or not email_sender.servizio_configurato():
        return
    with email_limiti.posto("gestione", dest):
        await email_sender.invia_avviso(
            dest, oggetto, oggetto, email_sender.sicuro(testo),
            nota="Avviso automatico della sentinella di Jack. Lo stato aggiornato è in Impostazioni › Gestione › Controlli.")


def _manda_push(titolo: str, testo: str) -> int:
    from . import push
    if not push.qualche_via():
        return 0
    inviate = 0
    for nome in amministratori():
        try:
            inviate += push.manda(nome, titolo, testo[:180], "/chat")
        except Exception as exc:  # noqa: BLE001
            print(f"[sentinella] notifica a {nome} non partita: {exc!r}", file=sys.stderr)
    return inviate


async def manda(avviso: dict) -> None:
    """Email e notifica; se non partono si annota nei log e basta (non si riprova a raffica)."""
    titolo = ("✅ " if avviso.get("a_posto") else "⚠️ ") + avviso["oggetto"]
    print(f"[sentinella] {avviso['oggetto']}: {avviso['testo']}", file=sys.stderr)
    with _lock:
        _avvisi_mandati.appendleft({"quando": time.time(), "oggetto": avviso["oggetto"]})
    try:
        await asyncio.wait_for(_manda_email(avviso["oggetto"], avviso["testo"]), timeout=40)
    except Exception as exc:  # noqa: BLE001
        print(f"[sentinella] email non partita: {exc!r}", file=sys.stderr)
    if avviso.get("push"):
        try:
            await asyncio.to_thread(_manda_push, titolo, avviso["testo"])
        except Exception as exc:  # noqa: BLE001
            print(f"[sentinella] notifiche non partite: {exc!r}", file=sys.stderr)


async def giro() -> list[dict]:
    """Un giro: i controlli con rete in un thread, poi la decisione in memoria, poi gli avvisi in sottofondo."""
    await asyncio.to_thread(controlli_periodici)
    avvisi = valuta()
    if avvisi and invio_attivo():
        for a in avvisi:
            compito = asyncio.get_running_loop().create_task(manda(a))
            _COMPITI.add(compito)
            compito.add_done_callback(_COMPITI.discard)
    return avvisi


async def _ciclo() -> None:
    await asyncio.sleep(20)  # lascia partire il server con calma
    while True:
        try:
            await giro()
        except Exception as exc:  # noqa: BLE001 - la sentinella non deve mai fermarsi
            print(f"[sentinella] giro non riuscito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(GIRO)


_avviata = [False]


def _avvia() -> None:
    """Il giro in sottofondo, una volta sola. Parte dal middleware quando il server si accende (non e' un «startup»
    in piu': l'avvio resta quello dei promemoria)."""
    if _avviata[0]:
        return
    _avviata[0] = True
    compito = asyncio.get_running_loop().create_task(_ciclo())
    _COMPITI.add(compito)


def installa(app) -> None:
    """Da main.py: il middleware che guarda le risposte e il ciclo che decide gli avvisi."""
    app.add_middleware(_Guardiano)


# ---------------------------------------------------------------- per la pagina di gestione

def riepilogo() -> dict:
    """Lo stato di ogni controllo (verde/rosso), gli ultimi problemi e dove arrivano gli avvisi."""
    adesso = time.time()
    controlli = []
    with _lock:
        for tipo, c in CONTROLLI.items():
            st = _stato.get(tipo) or _vuoto()
            if c.get("a_stato"):
                problema = _condizione.get(tipo, "")
                livello = ("informativo" if c.get("informativo") else "rosso") if problema else "verde"
                testo = problema or (c["a_posto"]() if callable(c["a_posto"]) else c["a_posto"])
            else:
                recenti = [e for e in _eventi[tipo] if e[0] >= adesso - c["finestra"] * 60]
                if st["rosso"]:
                    livello, testo = "rosso", _riassunto(tipo, recenti) if recenti else (
                        "Nessun problema da qualche minuto: se continua così, tra poco torna verde.")
                elif recenti:
                    livello, testo = "verde", f"{_riassunto(tipo, recenti)} Sotto la soglia di avviso ({c['soglia']})."
                else:
                    livello, testo = "verde", c["a_posto"]
            controlli.append({"tipo": tipo, "nome": c["nome"], "livello": livello, "testo": testo,
                              "da": st["da"] if st["rosso"] else None})
        ultimi = [dict(u, nome=CONTROLLI[u["tipo"]]["nome"]) for u in _ultimi]
        avvisi = list(_avvisi_mandati)
    from . import email_sender, push
    return {
        "controlli": controlli, "ultimi": ultimi, "avvisi_mandati": avvisi,
        "invio_attivo": invio_attivo(),
        "email": bool(destinatario_email() and email_sender.servizio_configurato()),
        "notifiche": bool(push.qualche_via() and amministratori()),
        "ping_database": _ultimo_ping["ok"],
    }
