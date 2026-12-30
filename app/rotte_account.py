"""Utilizzo, dispositivi, notifiche push, ricerca, profilo dell'account ed eliminazione."""
from __future__ import annotations

import asyncio
import contextlib
import json
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import accesso_esterno, ai_router, auth, avvisami, cambi, paesi, collegamento_pc, condivisioni, conferme, config, credito, crediti, diretta, dispositivi, email_limiti, email_sender, media, memoria, pagamenti, parole_sue, piani, preferenze, progetti_vivi, promemoria, protezione, push, segnalazioni, sono_io, storage, team, temporanee, team_pagamenti, uso_gratis, users
from .rotte_accesso import _ULTIMO_INVIO, _codice_email, _controlla_password, _cookie_nuovo, _manda_link_password, _resta_solo_questo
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
async def api_scollega_dispositivo(sid: str, request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if sid == sessione.get("s"):
        return JSONResponse({"error": "Per scollegare questo dispositivo usa «Esci da Jack»."}, status_code=400)
    if no := await sono_io.manca():  # chi ha solo la password non manda fuori il padrone
        return JSONResponse({"error": no}, status_code=403)
    await asyncio.to_thread(dispositivi.rimuovi, sessione["u"], sid)
    diretta.stacca(sessione["u"])  # la pagina rimasta aperta su quel dispositivo non riceve piu' niente
    return {"ok": True}


# --- Notifiche push (promemoria) --------------------------------------------

@router.get("/api/push/stato")
def api_push_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"disponibile": push.disponibile(), "chiave_pubblica": push.chiave_pubblica(),
            "qui": push.qui(preferenze.interni(user), _accesso(request).get("s"))}


def _accesso(request: Request) -> dict:
    return auth.get_session(request) or {}


@router.post("/api/push/sottoscrivi")
async def api_push_sottoscrivi(request: Request):
    """Accende le notifiche su questo browser. Con `riprendi` (lo manda la pagina da sola quando si apre, static/avvisi.js)
    solo se qui le aveva gia' accese questa stessa persona: uscendo si spengono, rientrando si ritrovano. `vecchia`:
    l'indirizzo di prima, che questo sostituisce."""
    sessione = _accesso(request)  # una volta sola, prima di aspettare il resto: push.sottoscrivi guarda se intanto e' stata chiusa
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        chiavi = dati["keys"]
        endpoint, p256dh, segreto = dati["endpoint"], chiavi["p256dh"], chiavi["auth"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    # Solo i servizi di notifica veri, non un indirizzo qualsiasi.
    if not push.indirizzo_valido(endpoint) or not push.chiavi_valide(p256dh, segreto):
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    iscrizione = (sessione["u"], endpoint, p256dh, segreto, sessione)
    if dati.get("riprendi"):
        fatto = await asyncio.to_thread(push.riprendi, *iscrizione, str(dati.get("vecchia") or ""))
    else:
        fatto = await asyncio.to_thread(push.sottoscrivi, *iscrizione)
    if not fatto and not dati.get("riprendi"):  # l'accesso e' stato chiuso proprio adesso
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"ok": fatto}


@router.post("/api/push/app")
async def api_push_app(request: Request):
    """L'app Android manda il suo token di Firebase: notifiche e «Jack ti chiama» anche ad app chiusa
    (app/notifiche_app.py). Lo stesso telefono passato a un altro account va a quell'account."""
    from . import notifiche_app
    sessione = _accesso(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        token = str((await _corpo_json(request))["token"])
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    if not notifiche_app.token_valido(token):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    fatto = await asyncio.to_thread(push.sottoscrivi_app, sessione["u"], token, sessione)
    return {"ok": fatto, "attive": notifiche_app.disponibile()}


@router.post("/api/push/pc")
async def api_push_pc(request: Request):
    """Le notifiche nel programma di Jack sul Mac (static/avvisi.js). fai: «stato», «accendi», «riprendi» (da sola, quando la
    pagina si apre: solo se le aveva accese questa persona) o «spegni». Solo per un computer gia' collegato a questo account."""
    sessione = _accesso(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        pc_id, fai = str(dati["pc_id"]), dati["fai"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    user = sessione["u"]
    if fai not in ("stato", "accendi", "riprendi", "spegni") or pc_id not in await asyncio.to_thread(collegamento_pc._conosciuti, user):
        return JSONResponse({"error": "Prima collega questo Mac: Jack Code › I tuoi PC."}, status_code=400)
    dove = push.indirizzo_pc(user, pc_id)
    if fai == "spegni":
        await asyncio.to_thread(push.annulla_sottoscrizione, dove, user)
    elif fai != "stato":
        fatto = await asyncio.to_thread(push.riprendi if fai == "riprendi" else push.sottoscrivi, user, dove, "pc", "-", sessione)
        if not fatto and fai == "accendi":  # l'accesso e' stato chiuso proprio adesso
            return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"ok": True, "accese": any(s["endpoint"] == dove for s in await asyncio.to_thread(push.sottoscrizioni_di, user))}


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
    if any(s.get("endpoint") == endpoint for s in await asyncio.to_thread(push.tutte, user)):  # solo le proprie
        await asyncio.to_thread(push.annulla_sottoscrizione, endpoint, user)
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
    risultati = []
    for r in storage.cerca_messaggi(user, q, limit=15, per_chat=1):  # una chat con tanti risultati non nasconde le altre
        testo = " ".join(r["estratto"].split())
        i = testo.lower().find(q.lower())
        inizio = max(0, i - 40) if i >= 0 else 0
        estratto = ("…" if inizio else "") + testo[inizio:inizio + 140]
        risultati.append({"id": r["conversation_id"], "titolo": r["titolo"] or "Chat", "estratto": estratto})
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
        "proteggi": protezione.manca(profilo, interni, _accesso(request)),  # la guida che si apre da sola (impostazioni.js, guidaProtezione)
        "email": profilo.get("email"),
        "email_in_attesa": profilo.get("email_in_attesa"),
        "email_attiva": bool(email_sender.servizio_configurato()),
        "ha_password": users.ha_password(profilo),
        "google": bool(profilo.get("google_sub")),
        "google_attivo": accesso_esterno.attivo("google"),
        "piano": piani.piano_di(user),
        "jack_code": piani.ammette(user, "jack_code"),
        "team": team.di(user) is not None,  # per il selettore Chat · Code · Team
        # Il piano gli arriva dal Team (non e' suo), e se e' lui a pagarlo: due abbonamenti insieme no.
        "piano_dal_team": piani.dal_team(user),
        "paga_team": team_pagamenti.paga_team(user),
        # Jack Team e' un abbonamento a parte: i prezzi per la sezione Piano (centesimi, IVA inclusa).
        "team_prezzi": [{"persone": p, "mese": c, "anno": c * team_pagamenti.MESI_ANNO}
                        for p, c in sorted(team_pagamenti.TEAM_FASCE.items())],
        "pc_locale": collegamento_pc.locale(),  # app di Jack sul PC: si collega da sola a Jack online
        "amministratore": piani.amministratore(user, profilo),
        "prova": piani.prova(user),
        "giorni_prova": piani.GIORNI_PROVA,
        "vendita_aperta": pagamenti.vendita_aperta(),  # Plus si puo' prendere davvero? Se no: «Avvisami quando apre Plus»
        "avvisami_plus": avvisami.chiesto(interni),
        "ragionamento_profondo": piani.ragionamento_profondo_attivo(),  # le carte dei piani lo promettono solo se c'e'
        "media": piani.uso_media(user),
        # Quanto si puo' allegare e quanto si e' usato (lo spazio solo se gia' contato: la pagina si apre subito).
        "allegati": piani.uso_allegati(user, media.archivio_attivo(), media.spazio_usato(user, solo_se_noto=True)),
        "crediti": {**_uso(user), "pagamenti_attivi": pagamenti.attivi()},  # i limiti del piano e le regole
        "credito": credito.breve(user),  # il credito in euro (credito.py): il saldo e le ricariche
        "pagamenti": pagamenti.stato(user, interni),  # abbonamento, carta salvata, ricarica automatica, prezzi
        # I prezzi anche nella valuta del suo paese, al cambio BCE di oggi (solo da mostrare: si paga in euro).
        "cambio": cambi.per_paese(paesi.valuta(preferenze.ottieni(user).get("paese") or "")),
        "creato": profilo.get("created_at"),
        "da_configurare": bool(interni.get("_da_configurare")),
        "notifiche_qui": push.qui(interni, _accesso(request).get("s")),  # se no la pagina prova a riprenderle (static/avvisi.js)
        "notifiche_chiave": push.chiave_pubblica(),  # se quella del browser e' un'altra, la pagina rifa' l'iscrizione da sola
        "supporto_email": config.SUPPORTO_EMAIL,
    }


def _uso(user: str) -> dict:
    """I conti dell'uso; a limite finito, anche quanto costa andare avanti subito (static/limite.js)."""
    conti = crediti.stato(user)
    return {**conti, "continua": credito.per_continuare(user)} if conti.get("fermo") else conti


@router.get("/api/uso")
def api_uso(request: Request):
    """Per l'orbita accanto al nome (static/uso.js): i conti dell'uso di /api/whoami, senza tutto il resto. La pagina
    li rilegge dopo ogni risposta e quando si apre il riquadro."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    gestisce = piani.amministratore(user)
    return {"piano": piani.piano_di(user), "piano_dal_team": piani.dal_team(user), "amministratore": gestisce, "crediti": _uso(user), "media": piani.uso_media(user),
            "credito": credito.breve(user), **({"gratis": uso_gratis.oggi()} if gestisce else {})}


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
    """Scollega tutti gli altri dispositivi (questo resta collegato), PC e Alexa compresi."""
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if no := await sono_io.manca():  # chi ha solo la password non manda fuori il padrone, ne' stacca i suoi PC
        return JSONResponse({"error": no}, status_code=403)
    scollegati, sid = await _resta_solo_questo(sessione["u"], sessione.get("s"))
    scollegati += await collegamento_pc.revoca_tutti(sessione["u"])
    # Nessuno ha riscritto la password: l'accesso resta vecchio com'era (auth.entrato_da_poco).
    return _cookie_nuovo(JSONResponse({"scollegati": scollegati}), sessione["u"], sid, float(sessione.get("e") or 0))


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
    try:
        await _manda_link_password(request, user, email)
    except email_sender.EmailError as exc:
        print(f"[email] link per la password non inviato: {exc}", flush=True)
        return JSONResponse({"error": "Non riesco a mandarti l'email in questo momento: riprova tra poco."}, status_code=503)
    return {"ok": True, "messaggio": f"Ti abbiamo mandato un link a {email} per scegliere la password."}


def _senza_accenti(testo: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", testo.upper()) if not unicodedata.combining(c))


# La parola da scrivere per eliminare l'account, come la chiede la pagina in ciascuna delle 50 lingue (static/lingue:
# «Scrivi ELIMINA per confermare»). Fino al 22/12/2026 valeva solo quella italiana: chi usava Jack in un'altra lingua
# scriveva proprio la parola richiesta e l'account non si eliminava mai.
_PAROLE_ELIMINA = frozenset(_senza_accenti(
    "ELIMINA DELETE ELIMINAR EXCLUIR SUPPRIMER LÖSCHEN ȘTERGE VERWIJDEREN RADERA SLET SLETT POISTA KUSTUTA USUŃ ODSTRANIT"
    " VYMAZAŤ IZBRIŠI OBRIŠI TÖRLÉS IŠTRINTI DZĒST SİL HAPUS PADAM FUTA XÓA УДАЛИТЬ ВИДАЛИТИ ИЗТРИЙ ΔΙΑΓΡΑΦΗ حذف מחק 削除 삭제 删除 ลบ").split())


def _parola_elimina(scritta) -> bool:
    """True se e' la parola con cui si conferma, in qualunque lingua: anche minuscola, senza accenti o tra virgolette."""
    return _senza_accenti(str(scritta or "")).strip(" \t\r\n.«»\"'“”„‘’「」") in _PAROLE_ELIMINA


@router.post("/api/elimina-account")
async def api_elimina_account(request: Request):
    """Elimina l'account e tutti i suoi dati. Chiede la password (se l'account ne ha una)
    e la parola ELIMINA (o la sua traduzione), per non farlo per sbaglio."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if not _parola_elimina(body.get("conferma")):
        return JSONResponse({"error": "Scrivi ELIMINA per confermare."}, status_code=400)
    errore = await asyncio.to_thread(_controlla_password, user, body.get("password") or "", request)  # lenta apposta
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
    collegate: list = []
    with _passo(user, "app collegate (elenco)"):
        collegate = await asyncio.to_thread(connettori.elenco, user)
    for v in collegate:
        with _passo(user, "app collegate"):
            await connettori.scollega(user, v["id"])
    with _passo(user, "risposte in corso"):
        await _ferma_risposte(user)
    try:
        await asyncio.to_thread(_elimina_tutto_di, user)
    except Exception as exc:  # noqa: BLE001 - il database non risponde proprio adesso: l'account c'e' ancora, si puo' riprovare
        print(f"[elimina-account] {user}: eliminazione non partita: {exc!r}", file=sys.stderr, flush=True)
        return JSONResponse({"error": "Jack ha un problema momentaneo e non ha eliminato l'account: riprova tra un minuto."},
                            status_code=503)
    await collegamento_pc.chiudi_tutti(user, "Account eliminato.")  # i PC collegati adesso vengono staccati
    if email:
        conferme.avvisa(user, "eliminato", accesso_esterno.indirizzo_base(request), a=email)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


async def _ferma_risposte(user: str) -> None:
    """Le risposte che Jack sta ancora scrivendo a questo account si fermano, e non salvano niente. Si aspetta un attimo che smettano."""
    from .rotte_chat import _INVII  # qui dentro: rotte_chat arriva dopo
    ferme = []
    for utente, lavoro, ctx in list(_INVII.values()):
        if utente == user and not lavoro.done():
            ctx["salvato"] = True   # niente da conservare
            lavoro.cancel()
            ferme.append(lavoro)
            if ctx.get("coda") is not None:  # la pagina che aspettava non resta ferma
                ctx["coda"].put_nowait(("fine", {"status": 409, "corpo": {"error": "Risposta fermata.", "fermato": True, "salvato": False,
                                                                          "conversation_id": ctx.get("conv_id")}}))
    if ferme:
        await asyncio.wait(ferme, timeout=5)


@contextlib.contextmanager
def _passo(user: str, cosa: str, falliti: list | None = None):
    """Un pezzo dell'eliminazione: se non riesce si va avanti con il resto, ma resta scritto nei log (prima spariva)
    e, se c'e', in `falliti`: l'elenco dei passi da rifare."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        print(f"[elimina-account] {user}: passo non riuscito ({cosa}): {exc!r}", file=sys.stderr, flush=True)
        if falliti is not None and cosa not in falliti:
            falliti.append(cosa)


def _elenco_da_eliminare(user: str, leggi) -> list:
    """L'elenco di cio' che va cancellato (chat, progetti). Se il database non risponde si riprova due volte; se
    proprio non va l'errore sale: quel passo resta da finire e riparte piu' tardi (prima l'eliminazione si fermava
    qui: nome bloccato, ma account e chat ancora nel database)."""
    for prova in range(3):
        try:
            return list(leggi(user))
        except Exception:  # noqa: BLE001
            if prova == 2:
                raise
            time.sleep(1 + prova)
    return []


# Ogni passo per conto suo: se il database non risponde per un attimo si va avanti con gli altri, e quelli non
# riusciti restano scritti in una riga interna (_DA_FINIRE), da cui ripartono da soli ogni ora (riprendi_eliminazioni)
# finche' non resta niente. Prima un errore a meta' lasciava il nome bloccato (la persona non poteva piu' entrare ne'
# riprovare) con account, chat e file ancora nel database, e lo dicevano solo i log.
_DA_FINIRE = "_eliminazioni_da_finire"  # {"_utenti": {nome: {"dal": secondi, "restano": [passi], "avvisato": bool}}}
_PROVA_GRATIS = "nome nelle prove gratuite"
_PROVE, _PREFERENZE, _ACCOUNT = "prove legali da conservare", "preferenze e dati di servizio", "account"
_PASSI = ("chat", "progetti", "memoria", "promemoria", "notifiche", "file", "app online", "siti e lavori", "link condivisi",
          "chat temporanee", "segnalazioni", _PROVA_GRATIS, _PROVE, _PREFERENZE, _ACCOUNT)


def _segna_da_finire(user: str, restano: list | None) -> None:
    """Scrive i passi che mancano all'eliminazione di `user`; niente passi = finita, il nome esce dall'elenco
    (ci resta solo finche' c'e' ancora qualcosa di suo da cancellare)."""
    def metti(d: dict) -> None:
        utenti = dict(d.get("_utenti") or {})
        if restano:
            utenti[user] = {"dal": int(time.time()), **(utenti.get(user) or {}), "restano": list(restano)}
        else:
            utenti.pop(user, None)
        d["_utenti"] = utenti

    preferenze.aggiorna_interni(_DA_FINIRE, metti)


_in_corso: set = set()  # gli account che questo server sta cancellando in questo momento: la ripresa li salta


def _elimina_tutto_di(user: str, solo: list | None = None) -> list:
    """Cancella tutto cio' che e' dell'account, un passo alla volta. `solo`: i passi rimasti da un'eliminazione non
    finita (senza: tutti). Ritorna i passi non riusciti (vuoto: non resta niente), che ripartono da soli."""
    _in_corso.add(user)
    try:
        return _elimina_a_passi(user, solo)
    finally:
        _in_corso.discard(user)


def _elimina_a_passi(user: str, solo: list | None) -> list:
    da_fare = [p for p in _PASSI if solo is None or p in solo]
    # Per primo l'appunto di cosa c'e' da cancellare: se il server si ferma a meta' (un aggiornamento) o il database
    # smette di rispondere, l'eliminazione riparte da sola da qui. Poi il nome: non torna mai libero e le sessioni
    # sugli altri dispositivi smettono subito di valere. Se una di queste due scritture non riesce l'errore sale:
    # non e' stato toccato niente, l'account e' com'era e la persona puo' riprovare.
    _segna_da_finire(user, da_fare)
    try:
        dispositivi.segna_eliminato(user)
    except Exception:
        if solo is None:  # (alla ripresa l'appunto resta: si riprova al prossimo giro)
            with _passo(user, "elenco delle eliminazioni da finire"):
                _segna_da_finire(user, None)
        raise
    falliti: list = []
    if solo is None:  # solo la prima volta: dopo, la riga delle preferenze non c'e' piu' e questo la ricreerebbe
        with _passo(user, "sessioni"):
            dispositivi.chiudi_tutte(user)

    def chat() -> None:
        for c in _elenco_da_eliminare(user, storage.elenca_conversazioni):
            with _passo(user, "chat"):  # una chat che non si cancella non ferma le altre
                storage.elimina_conversazione(user, c["id"])
        if _elenco_da_eliminare(user, storage.elenca_conversazioni):  # si ricontrolla: ne e' rimasta qualcuna?
            raise RuntimeError("alcune chat sono ancora nel database")

    def progetti() -> None:
        for p in _elenco_da_eliminare(user, storage.elenca_progetti):
            with _passo(user, "progetti"):
                progetti_vivi.butta(user, p["id"], anche_i_file=False)  # i file vanno via tutti insieme, piu' avanti
                storage.elimina_progetto(user, p["id"], elimina_chat=True)
        if _elenco_da_eliminare(user, storage.elenca_progetti):
            raise RuntimeError("alcuni progetti sono ancora nel database")

    def promemoria_tutti() -> None:
        for p in promemoria.elenca(user, solo_da_fare=False, anche_di_jack=True):
            promemoria.elimina(user, p["id"])

    def notifiche() -> None:
        for s in push.tutte(user):
            push.annulla_sottoscrizione(s["endpoint"])

    def app_online() -> None:
        from . import pubblicate  # le app online dell'account vanno via con lui
        pubblicate.ritira_tutte(user)

    def siti_e_lavori() -> None:  # anche le prenotazioni che i suoi siti avevano ricevuto
        from . import opere, siti_vivi
        siti_vivi.elimina_tutti(user)
        opere.elimina_tutte(user)

    def link_condivisi() -> None:  # i link condivisi smettono di funzionare
        for v in condivisioni.elenca(user):
            condivisioni.revoca(user, v["conv_id"])

    def prove_legali() -> None:
        from . import pagamenti
        pagamenti.conserva_prove_legali(user)

    passi = {
        "chat": chat,
        "progetti": progetti,
        "memoria": lambda: memoria.elimina_tutti(ai_router._chiave_memoria(user)),
        "promemoria": promemoria_tutti,
        "notifiche": notifiche,
        "chat temporanee": lambda: temporanee.dimentica_tutte(user),
        "file": lambda: media.elimina_tutti(user),  # allegati e immagini create da Jack, nel database e nell'archivio
        "app online": app_online,
        "siti e lavori": siti_e_lavori,
        "link condivisi": link_condivisi,
        "segnalazioni": lambda: segnalazioni.elimina_di(user),
        _PROVA_GRATIS: lambda: piani.dimentica_nome(user),
        _PROVE: prove_legali,
        _PREFERENZE: lambda: (parole_sue.dimentica(user), preferenze.elimina_tutto(user)),
        _ACCOUNT: lambda: users.elimina_utente(user),
    }
    for nome in da_fare:
        if nome in (_PREFERENZE, _ACCOUNT) and (_PROVE in falliti or _PROVA_GRATIS in falliti):
            # Le prove dei pagamenti (da tenere 10 anni) si leggono da preferenze e account: prima vanno messe da parte. Da li' si sa
            # anche in quali prove gratuite c'e' il suo nome.
            falliti.append(nome)
            continue
        with _passo(user, nome, falliti):
            passi[nome]()
    # Se quest'ultima scrittura non riesce l'appunto resta com'era all'inizio: alla ripresa si rifanno anche i passi
    # gia' riusciti (cancellare due volte non fa danni), ma niente resta indietro senza che si sappia.
    with _passo(user, "elenco delle eliminazioni da finire"):
        _segna_da_finire(user, [p for p in _PASSI if p in falliti])
    return falliti


async def riprendi_eliminazioni() -> int:
    """Le eliminazioni di account rimaste a meta' (il database non rispondeva, il server e' ripartito) riprendono
    dai passi che mancano. La chiama il giro di ogni ora (app/backup.py). Se dopo un giorno una non e' ancora finita
    lo si scrive, una volta, all'assistenza. Ritorna quante ne ha finite."""
    in_attesa = dict((await asyncio.to_thread(preferenze.interni, _DA_FINIRE)).get("_utenti") or {})
    finite = 0
    for user, voce in in_attesa.items():
        voce = voce if isinstance(voce, dict) else {}
        dal = float(voce.get("dal") or 0)
        if user in _in_corso or time.time() - dal < 600:  # e' ancora in corso: non se ne fa una seconda insieme
            continue
        try:
            restano = await asyncio.to_thread(_elimina_tutto_di, user, list(voce.get("restano") or _PASSI))
        except Exception as exc:  # noqa: BLE001 - il database non risponde: al prossimo giro
            print(f"[elimina-account] {user}: ripresa non riuscita: {exc!r}", file=sys.stderr, flush=True)
            continue
        if not restano:
            finite += 1
            print(f"[elimina-account] {user}: eliminazione finita", file=sys.stderr, flush=True)
        elif time.time() - dal > 86400 and not voce.get("avvisato"):
            await _avvisa_assistenza(user, restano)
    return finite


async def _avvisa_assistenza(user: str, restano: list) -> None:
    """Un'eliminazione ferma da piu' di un giorno: una sola email all'assistenza (si continua comunque a riprovare)."""
    def segna(d: dict) -> None:
        voce = (d.get("_utenti") or {}).get(user)
        if isinstance(voce, dict):
            voce["avvisato"] = True

    print(f"[elimina-account] {user}: FERMA DA PIU' DI UN GIORNO, restano: {', '.join(restano)}", file=sys.stderr, flush=True)
    try:
        if config.SUPPORTO_EMAIL and email_sender.servizio_configurato():
            with email_limiti.posto("gestione", config.SUPPORTO_EMAIL):
                await email_sender.invia_avviso(
                    config.SUPPORTO_EMAIL, "Eliminazione di un account non finita", "Eliminazione non finita",
                    f"L'account <strong>{email_sender.sicuro(user)}</strong> ha chiesto l'eliminazione più di un giorno fa, "
                    "ma non tutto è stato cancellato. Jack riprova da solo ogni ora: se questa email arriva, conviene "
                    "guardare i log del server e il database.",
                    righe=[email_sender.sicuro(p) for p in restano], nota="Restano da cancellare le voci qui sopra.")
        await asyncio.to_thread(preferenze.aggiorna_interni, _DA_FINIRE, segna)
    except Exception as exc:  # noqa: BLE001 - si riprova al prossimo giro
        print(f"[elimina-account] {user}: avviso all'assistenza non partito: {exc!r}", file=sys.stderr, flush=True)
