"""Utilizzo, dispositivi, notifiche push, ricerca, profilo dell'account ed eliminazione."""
from __future__ import annotations

import asyncio
import contextlib
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import accesso_esterno, ai_router, auth, cambi, paesi, collegamento_pc, condivisioni, conferme, config, crediti, dispositivi, email_sender, media, memoria, pagamenti, piani, preferenze, promemoria, push, segnalazioni, storage, team, team_pagamenti, users
from .rotte_accesso import _ULTIMO_INVIO, _codice_email, _controlla_password, _cookie_nuovo, _scollega_gli_altri
from .web_comune import _corpo_json, _require_user

router = APIRouter()


@router.get("/api/mio-utilizzo")
def api_mio_utilizzo(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = users.ottieni_utente(user) or {}
    return {
        "secondi_oggi": storage.tempo_utilizzo_oggi(user),
        "messaggi_oggi": storage.conta_messaggi_oggi(user),
        "uso": dispositivi.utilizzo(user, _attivita_giorni(user)),
        "email": profilo.get("email"),
    }


def _attivita_giorni(user: str) -> dict:
    """Per ogni giorno degli ultimi 30 (ora italiana): messaggi mandati e titoli delle chat toccate.
    Le chat protette dal PIN contano nei numeri ma il loro titolo non compare."""
    try:
        dal = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
        messaggi = storage.messaggi_dal(user, dal)
        conv = {c["id"]: c for c in storage.elenca_conversazioni(user)}
        protette = storage.conv_bloccate(user)
    except Exception as exc:  # noqa: BLE001 - il grafico resta coi soli tempi
        print(f"[utilizzo] attivita' non disponibile: {exc!r}", file=sys.stderr)
        return {}
    giorni: dict[str, dict] = {}
    for m in messaggi:
        try:
            g = datetime.fromisoformat(str(m["created_at"]).replace("Z", "+00:00")).astimezone(promemoria.FUSO).date().isoformat()
        except ValueError:
            continue
        voce = giorni.setdefault(g, {"messaggi": 0, "chat": [], "_visti": set()})
        voce["messaggi"] += 1
        cid = m["conversation_id"]
        c = conv.get(cid)
        if c and cid not in voce["_visti"] and cid not in protette and not c.get("locked"):
            voce["_visti"].add(cid)
            voce["chat"].append(c.get("title") or "Chat")
    for voce in giorni.values():
        voce.pop("_visti", None)
        voce["chat"] = voce["chat"][:6]
    return giorni


@router.post("/api/presenza")
async def api_presenza(request: Request):
    """Battito dell'app aperta: registra il dispositivo e il tempo di utilizzo."""
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        secondi = max(0, min(60, int((await _corpo_json(request)).get("secondi") or 0)))
    except (TypeError, ValueError):
        secondi = 0
    if sessione.get("s"):
        await asyncio.to_thread(dispositivi.segna, sessione["u"], sessione["s"],
                                request.headers.get("user-agent", ""), secondi)
    return {"ok": True}


@router.get("/api/dispositivi")
def api_dispositivi(request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"dispositivi": dispositivi.elenco(sessione["u"], sessione.get("s"))}


@router.delete("/api/dispositivi/{sid}")
def api_scollega_dispositivo(sid: str, request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if sid == sessione.get("s"):
        return JSONResponse({"error": "Per scollegare questo dispositivo usa «Esci da Jack»."}, status_code=400)
    dispositivi.rimuovi(sessione["u"], sid)
    return {"ok": True}


# --- Notifiche push (promemoria) --------------------------------------------

@router.get("/api/push/stato")
def api_push_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"disponibile": push.disponibile(), "chiave_pubblica": push.chiave_pubblica() if push.disponibile() else ""}


@router.post("/api/push/sottoscrivi")
async def api_push_sottoscrivi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        chiavi = dati["keys"]
        endpoint, p256dh, auth = dati["endpoint"], chiavi["p256dh"], chiavi["auth"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    if not push.indirizzo_valido(endpoint):  # solo i servizi di notifica veri, non un indirizzo qualsiasi
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    push.sottoscrivi(user, endpoint, p256dh, auth)
    return {"ok": True}


@router.post("/api/push/annulla")
async def api_push_annulla(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        endpoint = dati["endpoint"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    if any(s.get("endpoint") == endpoint for s in push.sottoscrizioni_di(user)):  # solo le proprie
        push.annulla_sottoscrizione(endpoint)
    return {"ok": True}


@router.get("/api/cerca")
def api_cerca(request: Request, q: str = ""):
    """Cerca nel testo dei messaggi dell'utente (mai nelle chat protette da PIN)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    q = q.strip()[:100]
    if len(q) < 2:
        return {"risultati": []}
    visti: set[str] = set()
    risultati = []
    # Una chat con tanti risultati non nasconde le altre: al massimo 2 per chat (qui se ne mostra uno).
    for r in storage.cerca_messaggi(user, q, limit=40, per_chat=2):
        if r["conversation_id"] in visti:
            continue
        visti.add(r["conversation_id"])
        testo = " ".join(r["estratto"].split())
        i = testo.lower().find(q.lower())
        inizio = max(0, i - 40) if i >= 0 else 0
        estratto = ("…" if inizio else "") + testo[inizio:inizio + 140]
        risultati.append({"id": r["conversation_id"], "titolo": r["titolo"] or "Chat", "estratto": estratto})
        if len(risultati) >= 15:
            break
    return {"risultati": risultati}


@router.get("/api/whoami")
def api_whoami(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = users.ottieni_utente(user) or {}
    interni = preferenze.interni(user)
    return {
        "username": user,
        "deve_cambiare_password": profilo.get("deve_cambiare_password", False),
        "email": profilo.get("email"),
        "email_in_attesa": profilo.get("email_in_attesa"),
        "email_attiva": bool(email_sender.servizio_configurato()),
        "ha_password": users.ha_password(profilo),
        "google": bool(profilo.get("google_sub")),
        "google_attivo": accesso_esterno.attivo("google"),
        "piano": piani.piano_di(user),
        "jack_code": piani.ammette(user, "jack_code"),
        "team": team.di(user) is not None,  # per il selettore Chat · Code · Team
        # Jack Team e' un abbonamento a parte: i prezzi per la sezione Piano (centesimi, IVA inclusa).
        "team_prezzi": [{"persone": p, "mese": c, "anno": c * team_pagamenti.MESI_ANNO}
                        for p, c in sorted(team_pagamenti.TEAM_FASCE.items())],
        "pc_locale": collegamento_pc.locale(),  # app di Jack sul PC: si collega da sola a Jack online
        "amministratore": piani.amministratore(user, profilo),
        "prova": piani.prova(user),
        "giorni_prova": piani.GIORNI_PROVA,
        "media": piani.uso_media(user),
        # Quanto si puo' allegare e quanto si e' usato (lo spazio solo se gia' contato: la pagina si apre subito).
        "allegati": piani.uso_allegati(user, media.archivio_attivo(), media.spazio_usato(user, solo_se_noto=True)),
        "crediti": {**crediti.stato(user), "pagamenti_attivi": pagamenti.attivi()},  # le due barre (batteria di 6 ore e settimana), crediti extra e regole  # foto di oggi e video della settimana: quanti usati e regole dei piani
        "pagamenti": pagamenti.stato(user, interni),  # abbonamento, carta salvata, ricarica automatica, prezzi
        # I prezzi anche nella valuta del suo paese, al cambio BCE di oggi (solo da mostrare: si paga in euro).
        "cambio": cambi.per_paese(paesi.valuta(preferenze.ottieni(user).get("paese") or "")),
        "creato": profilo.get("created_at"),
        "da_configurare": bool(interni.get("_da_configurare")),
        "supporto_email": config.SUPPORTO_EMAIL,
    }


# Cosa sa fare Jack, raccontato nel primo messaggio secondo l'uso scelto.
_BENVENUTO_USI = {
    "studio": "**Studio** – ti spiego gli argomenti passo passo, ti preparo domande per ripassare e controllo i tuoi esercizi.",
    "lavoro": "**Lavoro** – scrivo email e documenti, riassumo testi lunghi e ti organizzo la settimana.",
    "scrittura": "**Scrittura** – correggo, miglioro e riscrivo i tuoi testi, o ti aiuto a partire da un'idea.",
    "programmazione": "**Programmazione** – scrivo e spiego codice, trovo gli errori e ti racconto come funzionano le cose.",
    "quotidiano": "**Tutti i giorni** – ricette, viaggi, consigli e idee: chiedimi quello che ti passa per la testa.",
}


def _messaggio_benvenuto(user: str) -> str:
    p = preferenze.ottieni(user)
    nome = (p.get("nome_preferito") or "").strip()
    righe = [f"Ciao{' ' + nome if nome else ''}, sono **Jack**! Piacere di conoscerti.", ""]
    usi = [u for u in p.get("usi") or [] if u in _BENVENUTO_USI]
    if usi:
        righe += ["Mi hai detto che ti servo soprattutto per:", ""] + [f"- {_BENVENUTO_USI[u]}" for u in usi] + [""]
    righe += [
        "Qualche cosa da sapere:",
        "",
        "- Posso **cercare sul web** e ti dico sempre da dove prendo le informazioni.",
        "- Mandami **foto, PDF e documenti**: li leggo e ci lavoriamo insieme.",
        "- Mi ricordo le cose importanti che mi dici: le vedi e le cancelli in **Impostazioni → Memoria**.",
        "- Puoi anche **parlarmi a voce** col pulsante accanto al microfono.",
        "",
        "Da dove cominciamo?",
    ]
    return "\n".join(righe)


@router.post("/api/configurazione/fatta")
def api_configurazione_fatta(request: Request):
    """Fine della configurazione del primo accesso: Jack scrive il suo primo messaggio."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    era = {}
    preferenze.aggiorna_interni(user, lambda d: era.setdefault("si", d.pop("_da_configurare", None)))
    if not era.get("si"):
        return {"ok": True, "conversazione": None}
    conv = storage.crea_conversazione(user)
    storage.rinomina_conversazione(user, conv["id"], "Benvenuto in Jack")
    storage.salva_messaggio(conv["id"], "assistant", _messaggio_benvenuto(user))
    return {"ok": True, "conversazione": conv["id"]}


@router.post("/api/esci-ovunque")
async def api_esci_ovunque(request: Request):
    """Scollega tutti gli altri dispositivi (questo resta collegato), PC compresi."""
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    scollegati = await asyncio.to_thread(_scollega_gli_altri, sessione["u"], sessione.get("s"))
    scollegati += await collegamento_pc.revoca_tutti(sessione["u"])
    return _cookie_nuovo(JSONResponse({"scollegati": scollegati}), sessione["u"], sessione.get("s"))


@router.post("/api/scollega-google")
def api_scollega_google(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not users.ha_password(users.ottieni_utente(user) or {}):
        return JSONResponse({"error": "Prima crea una password: senza Google non potresti più entrare."}, status_code=400)
    users.scollega_accesso(user, "google")
    return {"ok": True}


@router.post("/api/crea-password")
async def api_crea_password(request: Request):
    """Per chi e' entrato solo con Google: manda il link per scegliere una password."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    email = ((users.ottieni_utente(user) or {}).get("email") or "").strip()
    if not email:
        return JSONResponse({"error": "Al tuo account non è collegata nessuna email."}, status_code=400)
    if time.time() - _ULTIMO_INVIO.get("reset:" + email.lower(), 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di chiedere un altro link."}, status_code=429)
    _ULTIMO_INVIO["reset:" + email.lower()] = time.time()
    token = await asyncio.to_thread(users.genera_reset, user)
    try:
        await email_sender.invia_email_reset(email, f"{accesso_esterno.indirizzo_base(request)}/reset-password/{token}")
    except email_sender.EmailError as exc:
        print(f"[email] link per la password non inviato: {exc}", flush=True)
        return JSONResponse({"error": "Non riesco a mandarti l'email in questo momento: riprova tra poco."}, status_code=503)
    return {"ok": True, "messaggio": f"Ti abbiamo mandato un link a {email} per scegliere la password."}


@router.post("/api/elimina-account")
async def api_elimina_account(request: Request):
    """Elimina l'account e tutti i suoi dati. Chiede la password (se l'account ne ha una)
    e la parola ELIMINA, per non farlo per sbaglio."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if str(body.get("conferma") or "").strip().upper() != "ELIMINA":
        return JSONResponse({"error": "Scrivi ELIMINA per confermare."}, status_code=400)
    errore = _controlla_password(user, body.get("password") or "", request)
    if errore:
        return errore
    errore = await _codice_email(user, "elimina", body.get("codice"))
    if errore:
        return errore
    email = await asyncio.to_thread(conferme.email_di, user)
    try:
        await pagamenti.chiudi_tutto(user)  # prima si ferma l'abbonamento: niente addebiti a un account che non c'e' piu'
        await team_pagamenti.account_eliminato(user)  # e quello del Team, se era l'ultima persona
    except pagamenti.PagamentoError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    from . import connettori  # le app collegate: Google ritira anche il permesso dal suo lato
    for v in await asyncio.to_thread(connettori.elenco, user):
        with _passo(user, "app collegate"):
            await connettori.scollega(user, v["id"])
    await asyncio.to_thread(_elimina_tutto_di, user)
    await collegamento_pc.chiudi_tutti(user, "Account eliminato.")  # i PC collegati adesso vengono staccati
    if email:
        conferme.avvisa(user, "eliminato", accesso_esterno.indirizzo_base(request), a=email)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


@contextlib.contextmanager
def _passo(user: str, cosa: str):
    """Un pezzo dell'eliminazione: se non riesce si va avanti con il resto, ma resta scritto nei log (prima spariva)."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        print(f"[elimina-account] {user}: {cosa} non cancellati: {exc!r}", file=sys.stderr, flush=True)


def _elimina_tutto_di(user: str) -> None:
    # Per primo: il nome non torna mai libero e le sessioni sugli altri dispositivi smettono subito di valere.
    dispositivi.segna_eliminato(user)
    with _passo(user, "sessioni"):
        dispositivi.chiudi_tutte(user)
    for c in storage.elenca_conversazioni(user):
        with _passo(user, "chat"):
            storage.elimina_conversazione(user, c["id"])
    for p in storage.elenca_progetti(user):
        with _passo(user, "progetti"):
            storage.elimina_progetto(user, p["id"], elimina_chat=True)
    with _passo(user, "memoria"):
        memoria.elimina_tutti(ai_router._chiave_memoria(user))
    with _passo(user, "promemoria"):
        for p in promemoria.elenca(user, solo_da_fare=False):
            promemoria.elimina(user, p["id"])
    with _passo(user, "notifiche"):
        for s in push.sottoscrizioni_di(user):
            push.annulla_sottoscrizione(s["endpoint"])
    with _passo(user, "file"):
        media.elimina_tutti(user)  # allegati e immagini create da Jack, nel database e nell'archivio
    with _passo(user, "app online"):
        from . import pubblicate  # le app online dell'account vanno via con lui
        pubblicate.ritira_tutte(user)
    with _passo(user, "link condivisi"):  # i link condivisi smettono di funzionare
        for v in condivisioni.elenca(user):
            condivisioni.revoca(user, v["conv_id"])
    with _passo(user, "segnalazioni"):
        segnalazioni.elimina_di(user)
    with _passo(user, "prove legali da conservare"):
        from . import pagamenti
        pagamenti.conserva_prove_legali(user)
    preferenze.elimina_tutto(user)
    users.elimina_utente(user)
