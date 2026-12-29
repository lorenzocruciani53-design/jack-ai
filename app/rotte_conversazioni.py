"""Chat (elenco, modifica, condivisione, archivio) e progetti."""
from __future__ import annotations

import asyncio
import contextvars
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse

from . import auth, codice, collegamento_pc, condivisioni, config, diretta, piani, preferenze, progetti_vivi, quotidiano, scheda_chat, sono_io, storage, users
from .rotte_media import _cancella_file, _file_delle_chat
from .web_comune import _IN_CORSO, _corpo_json, _pagina, _require_user, pagina_che_non_ce

router = APIRouter()


@router.get("/api/conversations")
def api_list_conversations(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return _elenco_chat(user, auth.pin_sbloccato(request, user))


# Le vecchie sessioni di Jack Code (tolto) stavano in progetti dal nome speciale: si mostrano
# come progetti normali, con un nome leggibile, cosi' le chat non si perdono.
_NOME_VECCHIO_CODE = "__jack_code__"


def _nome_leggibile(nome: str) -> str:
    if nome == _NOME_VECCHIO_CODE:
        return "Jack Code"
    if nome.startswith(_NOME_VECCHIO_CODE + "/"):
        return "Jack Code · " + nome.split("/", 1)[1]
    return nome


# Thread comuni per le letture insieme: prima ogni richiesta ne creava (e chiudeva) 3-5 nuovi, senza un tetto: con
# tante persone che aprono l'elenco delle chat erano centinaia di thread nati e morti al secondo. Le funzioni passate
# sono letture semplici del database (non usano _in_parallelo a loro volta): un gruppo comune non si blocca mai.
_LETTURE = ThreadPoolExecutor(max_workers=32, thread_name_prefix="letture")


def _in_parallelo(*funzioni):
    """Esegue insieme letture indipendenti dal database: con Supabase ognuna e' una
    richiesta in rete, una dopo l'altra sommavano i tempi (l'elenco chat ci metteva 1-2 s)."""
    return [f.result() for f in [_LETTURE.submit(contextvars.copy_context().run, fn) for fn in funzioni]]


def _elenco_chat(user: str, sbloccato: bool) -> dict:
    protette, progetti_raw, tutte, pin, interni = _in_parallelo(
        lambda: storage.conv_bloccate(user),
        lambda: storage.elenca_progetti(user),
        lambda: storage.elenca_conversazioni(user),
        lambda: users.ha_pin(user),
        lambda: preferenze.interni(user),
    )
    luoghi = interni.get("_code_luoghi") or {}
    di_codice = set(interni.get("_code_progetti") or [])
    nominati = set(interni.get("_code_nominati") or [])
    temporanei = interni.get(collegamento_pc.TEMPORANEE) or {}
    usate = set(interni.get(collegamento_pc.USATE) or [])
    convs = []
    for c in tutte:
        if c.get("title") == quotidiano.TITOLO_CHIAMATA:  # la chat di una chiamata in corso: temporanea, non si vede
            continue
        protetta = c["id"] in protette
        nascosta = protetta and not sbloccato
        convs.append({**c, "protetta": protetta, "nascosta": nascosta, "title": "" if nascosta else c["title"],
                      **({"usata": True} if c["id"] in usate else {})})
    progetti = []
    for p in progetti_raw:
        nascosto = bool(p.get("locked")) and not sbloccato
        luogo = luoghi.get(p["id"]) if isinstance(luoghi.get(p["id"]), dict) else None
        voce = {
            "id": p["id"], "name": "" if nascosto else _nome_leggibile(p["name"]),
            "instructions": "" if nascosto else p.get("instructions", ""),
            "pinned": bool(p.get("pinned")), "locked": bool(p.get("locked")), "nascosto": nascosto,
            "tipo": "codice" if (luogo or p["id"] in di_codice) else (p.get("tipo") or "chat"),
        }
        if luogo and not nascosto:
            voce["luogo"] = {"pc": luogo.get("pc"), "cartella": luogo.get("cartella"), "tipo": luogo.get("tipo") or "",
                             "pc_nome": collegamento_pc.nome_di(user, str(luogo.get("pc") or ""))}
        if voce["tipo"] == "codice":
            voce["code"] = (luogo.get("tipo") or "cartella") if luogo else (
                "progetto" if p["id"] in nominati else "sessione")
        if p["id"] in temporanei:   # la copia di una sessione temporanea: la vede solo il dispositivo che ha la sua chat
            voce["temporaneo"] = True
            voce["copia"] = bool((temporanei[p["id"]] or {}).get("origine"))
        progetti.append(voce)
    return {
        "conversations": convs,
        "projects": progetti,
        "pin_impostato": pin,
        "sbloccato": sbloccato,
        "memoria_persistente": storage.is_persistente() or config.DATI_LOCALI,
    }


def _bloccata_e_chiusa(request: Request, user: str, conv_id: str) -> bool:
    """True se la chat è protetta col PIN e questo browser non l'ha sbloccata."""
    return storage.conversazione_bloccata(user, conv_id) and not auth.pin_sbloccato(request, user)


_ERRORE_PIN = {"error": "Chat o progetto bloccato: inserisci il PIN per aprirlo.", "bloccata": True}


@router.post("/api/conversations")
async def api_create_conversation(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        body = await _corpo_json(request)
    except Exception:
        body = {}
    project_id = (body or {}).get("project_id") or None
    if project_id:
        p = storage.ottieni_progetto(user, project_id)
        if not p:
            return JSONResponse({"error": "progetto non trovato"}, status_code=404)
        if p.get("locked") and not auth.pin_sbloccato(request, user):
            return JSONResponse(_ERRORE_PIN, status_code=423)
    conv = storage.crea_conversazione(user, project_id)
    # Creata da dentro l'area protetta: nasce gia' bloccata col PIN.
    protetta = bool((body or {}).get("protetta")) and users.ha_pin(user) and auth.pin_sbloccato(request, user)
    if protetta and not project_id:
        storage.aggiorna_conversazione(user, conv["id"], {"locked": True})
    return {"id": conv["id"], "title": conv["title"], "project_id": project_id, "locked": protetta and not project_id}


@router.get("/api/conversations/{conv_id}/messages")
def api_conversation_messages(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv, bloccata, messaggi = _in_parallelo(
        lambda: storage.ottieni_conversazione(user, conv_id),
        lambda: storage.conversazione_bloccata(user, conv_id),
        lambda: storage.tutti_messaggi(conv_id),
    )
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if bloccata and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    # Quale AI ha scritto una risposta resta sul server (serve al «Secondo parere»): nell'app c'e' solo Jack.
    for m in messaggi:
        if isinstance(m.get("extra"), dict) and "ai" in m["extra"]:
            m["extra"] = {k: v for k, v in m["extra"].items() if k != "ai"}
    return {"messages": messaggi}


def _scheda_vietata(request: Request, user: str, conv_id: str):
    """La risposta d'errore se la chat non e' sua o e' chiusa col PIN; None se si puo' leggere."""
    conv, bloccata = _in_parallelo(lambda: storage.ottieni_conversazione(user, conv_id),
                                   lambda: _bloccata_e_chiusa(request, user, conv_id))
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    return JSONResponse(_ERRORE_PIN, status_code=423) if bloccata else None


@router.get("/api/conversations/{conv_id}/scheda")
def api_scheda(request: Request, conv_id: str, lingua: str = "it", vivo: bool = False):
    """A che punto e' una chat, senza aprirla: i fatti subito e il racconto se e' gia' pronto (scheda_chat.py)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    dal = _IN_CORSO.get(user, {}).get(conv_id)
    if vivo:  # la scheda aperta lo chiede di continuo: solo memoria. Quello che c'e' li' e' gia' di questo utente
        adesso = scheda_chat.vivo(user, conv_id, dal)
        if adesso:
            # C'e' qualcosa da mostrare (caso raro): qui, e solo qui, si conferma che la chat e' davvero sua, con una
            # lettura del database. Sui battiti a vuoto (quasi tutti) non si tocca il database: la scheda resta fluida.
            if not storage.ottieni_conversazione(user, conv_id):
                return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
            if _bloccata_e_chiusa(request, user, conv_id):
                return JSONResponse(_ERRORE_PIN, status_code=423)
        return {"vivo": adesso}
    return _scheda_vietata(request, user, conv_id) or scheda_chat.leggi(user, conv_id, scheda_chat.lingua_valida(lingua), dal)


@router.post("/api/conversations/{conv_id}/scheda")
async def api_scheda_racconto(request: Request, conv_id: str):
    """Il racconto scritto da un modello gratuito; null se adesso non si puo': restano i fatti."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    vietata = await asyncio.to_thread(_scheda_vietata, request, user, conv_id)
    if vietata:
        return vietata
    if conv_id in _IN_CORSO.get(user, {}):  # Jack ci sta lavorando: tra poco sarebbe gia' vecchio
        return {"racconto": None}
    return {"racconto": await scheda_chat.racconta(user, conv_id, scheda_chat.lingua_valida(body.get("lingua")))}


@router.get("/api/conversations/{conv_id}/condividi")
def api_condividi_stato(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    token = condivisioni.token_esistente(user, conv_id)
    return {"condivisa": bool(token), "token": token}


@router.post("/api/conversations/{conv_id}/condividi")
async def api_condividi_crea(request: Request, conv_id: str):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if no := await sono_io.manca():  # il link segue la chat: chi l'ha fatto continuerebbe a leggerla anche da fuori
        return JSONResponse({"error": no}, status_code=403)
    return await asyncio.to_thread(_condividi, user, conv_id)


def _condividi(user: str, conv_id: str):
    conv = storage.ottieni_conversazione(user, conv_id)
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if storage.conversazione_bloccata(user, conv_id):  # bloccata lei, o il progetto in cui sta
        return JSONResponse({"error": "Una chat bloccata col PIN non si può condividere: togli prima il blocco."}, status_code=400)
    token = condivisioni.crea(user, conv_id)
    return {"token": token, "url": f"{config.SITE_URL}/condivisi/{token}"}


@router.delete("/api/conversations/{conv_id}/condividi")
def api_condividi_revoca(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    condivisioni.revoca(user, conv_id)
    return {"ok": True}


@router.get("/api/condivisi/{token}")
def api_condivisi_pubblico(token: str):
    """Nessuna autenticazione: chiunque col link vede i messaggi, come ChatGPT/Claude
    con i loro link di condivisione. Una chat bloccata col PIN non è mai visibile qui,
    anche se era stata condivisa prima di essere bloccata."""
    voce = condivisioni.voce_di(token)
    if not voce or users.bloccato_da_poco(voce["username"]):  # di un account sospeso non si apre piu' niente
        return JSONResponse({"error": "Link non valido o non più attivo."}, status_code=404)
    conv = storage.ottieni_conversazione(voce["username"], voce["conv_id"])
    if not conv or storage.conversazione_bloccata(voce["username"], voce["conv_id"]):
        return JSONResponse({"error": "Link non valido o non più attivo."}, status_code=404)
    return {
        "titolo": conv.get("title") or "Conversazione condivisa",
        "messaggi": [{"role": m["role"], "content": m["content"]} for m in storage.tutti_messaggi(voce["conv_id"])],
    }


@router.get("/condivisi/{token}")
def pagina_condivisa(token: str):
    voce = condivisioni.voce_di(token)
    if not voce or users.bloccato_da_poco(voce["username"]):
        return pagina_che_non_ce("Link non valido o non più attivo.")
    return _pagina("condiviso.html")


@router.patch("/api/conversations/{conv_id}")
async def api_update_conversation(request: Request, conv_id: str):
    """Rinomina, fissa, sposta in un progetto o blocca col PIN (i campi presenti)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if _bloccata_e_chiusa(request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    body = await _corpo_json(request)
    campi: dict = {}
    if "pinned" in body:
        campi["pinned"] = bool(body["pinned"])
    if "archived" in body:
        campi["archived"] = bool(body["archived"])
        if campi["archived"]:
            campi["pinned"] = False  # in archivio non resta fissata in alto
    if "locked" in body:
        if body["locked"] and not users.ha_pin(user):
            return JSONResponse({"error": "Imposta prima un PIN nelle impostazioni."}, status_code=400)
        campi["locked"] = bool(body["locked"])
    if "project_id" in body:
        campi["project_id"] = body["project_id"] or None
    if "title" in body:
        titolo = str(body.get("title") or "").strip()
        if not titolo:
            return JSONResponse({"error": "titolo vuoto"}, status_code=400)
        if not storage.rinomina_conversazione(user, conv_id, titolo[:60]):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    try:
        aggiornata = not campi or storage.aggiorna_conversazione(user, conv_id, campi)
    except storage.ColonnaMancante:
        return JSONResponse(_ERRORE_COLONNA_ARCHIVIO, status_code=503)
    if not aggiornata:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    diretta.elenco(user)  # rinominata, fissata, archiviata...: si vede subito anche sugli altri dispositivi
    return {"ok": True}


_ERRORE_COLONNA_ARCHIVIO = {"error": "L'archivio non è ancora attivo: nel database manca la colonna «archived» "
                                     "(va eseguito lo schema aggiornato in Supabase)."}


@router.post("/api/archivia-tutte")
def api_archivia_tutte(request: Request):
    """Archivia tutte le chat fuori dai progetti (non quelle protette dal PIN se l'area è chiusa)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    fatte = 0
    try:
        for c in storage.elenca_conversazioni(user):
            if c.get("archived") or c.get("project_id") or (c["id"] in protette and not sbloccato):
                continue
            storage.aggiorna_conversazione(user, c["id"], {"archived": True, "pinned": False})
            fatte += 1
    except storage.ColonnaMancante:
        return JSONResponse(_ERRORE_COLONNA_ARCHIVIO, status_code=503)
    return {"archiviate": fatte}


@router.get("/api/condivisioni")
def api_condivisioni(request: Request):
    """I link pubblici attivi dell'utente, con il titolo della chat (nascosto se protetta e chiusa)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    per_id = {c["id"]: c for c in storage.elenca_conversazioni(user)}
    elenco = []
    for v in condivisioni.elenca(user):
        conv = per_id.get(v["conv_id"])
        if not conv:
            continue
        nascosta = v["conv_id"] in protette and not sbloccato
        elenco.append({
            "conv_id": v["conv_id"], "url": f"{config.SITE_URL}/condivisi/{v['token']}",
            "titolo": "Chat protetta" if nascosta else (conv.get("title") or "Chat senza titolo"),
            "attivo": v["conv_id"] not in protette,
        })
    return {"condivisioni": elenco}


@router.delete("/api/condivisioni")
def api_revoca_tutte(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    voci = condivisioni.elenca(user)
    for v in voci:
        condivisioni.revoca(user, v["conv_id"])
    return {"revocati": len(voci)}


@router.delete("/api/conversations/{conv_id}")
def api_delete_conversation(request: Request, conv_id: str, background_tasks: BackgroundTasks, solo_vuota: bool = False):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv = storage.ottieni_conversazione(user, conv_id)
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if _bloccata_e_chiusa(request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    # La pulizia automatica delle chat vuote non tocca mai quelle piene, con Jack al lavoro, o dove l'utente ha usato File o il Terminale.
    if solo_vuota and (conv_id in _IN_CORSO.get(user, {}) or storage.messaggi(conv_id) or collegamento_pc.usata(user, conv_id)):
        return {"ok": False}
    indirizzi = _file_delle_chat([conv_id])
    sessioni = [] if solo_vuota else collegamento_pc.sessioni_di(user, [conv])
    storage.elimina_conversazione(user, conv_id)
    background_tasks.add_task(_cancella_file, user, indirizzi)
    background_tasks.add_task(collegamento_pc.eliminate, user, sessioni)
    if not solo_vuota:
        diretta.elenco(user)  # sparisce subito anche dagli altri dispositivi
    return {"ok": True}


# --- Progetti ---------------------------------------------------------------

def _segna_codice(user: str, pid: str) -> None:
    """Ricorda che un progetto e' di Jack Code anche se il database non ha la colonna «tipo»
    (altrimenti le sue sessioni finirebbero tra le chat normali)."""
    def aggiorna(dati: dict) -> None:
        ids = [x for x in (dati.get("_code_progetti") or []) if isinstance(x, str)]
        if pid not in ids:
            dati["_code_progetti"] = (ids + [pid])[-500:]
    preferenze.aggiorna_interni(user, aggiorna)


def _e_codice(user: str, p: dict) -> bool:
    if p.get("tipo") == "codice":
        return True
    interni = preferenze.interni(user)
    return p.get("id") in (interni.get("_code_progetti") or []) or p.get("id") in (interni.get("_code_luoghi") or {})


@router.post("/api/projects")
async def api_create_project(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nome = str(body.get("name") or "").strip()
    if not nome:
        return JSONResponse({"error": "Dai un nome al progetto."}, status_code=400)
    tipo = "codice" if body.get("tipo") == "codice" else "chat"
    if tipo == "codice" and not piani.ammette(user, "jack_code"):
        return JSONResponse({"error": piani.messaggio_blocco("jack_code"), "piano_richiesto": "plus"}, status_code=402)
    istruzioni = str(body.get("instructions") or "").strip()[:4000]
    try:
        p = storage.crea_progetto(user, nome[:60], istruzioni, tipo)
    except Exception:  # noqa: BLE001 - database senza la colonna «tipo»: si segna a parte che e' di codice
        if tipo == "chat":
            raise
        p = storage.crea_progetto(user, nome[:60], istruzioni, "chat")
    if tipo == "codice":
        _segna_codice(user, p["id"])
    return {"id": p["id"], "name": p["name"], "tipo": tipo}


@router.patch("/api/projects/{pid}")
async def api_update_project(request: Request, pid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    p = storage.ottieni_progetto(user, pid)
    if not p:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    body = await _corpo_json(request)
    campi: dict = {}
    if "name" in body:
        nome = str(body.get("name") or "").strip()
        if not nome:
            return JSONResponse({"error": "Dai un nome al progetto."}, status_code=400)
        campi["name"] = nome[:60]
    if "instructions" in body:
        campi["instructions"] = str(body.get("instructions") or "").strip()[:4000]
    if "pinned" in body:
        campi["pinned"] = bool(body["pinned"])
    if "locked" in body:
        if body["locked"] and not users.ha_pin(user):
            return JSONResponse({"error": "Imposta prima un PIN nelle impostazioni."}, status_code=400)
        campi["locked"] = bool(body["locked"])
    storage.aggiorna_progetto(user, pid, campi)
    return {"ok": True}


@router.delete("/api/projects/{pid}")
def api_delete_project(request: Request, pid: str, background_tasks: BackgroundTasks, chat: str = "sposta"):
    """chat=sposta (predefinito): le chat del progetto tornano tra quelle normali;
    chat=elimina: vengono eliminate insieme al progetto."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    p = storage.ottieni_progetto(user, pid)
    if not p:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    sue = [c for c in storage.elenca_conversazioni(user) if c.get("project_id") == pid]
    indirizzi = _file_delle_chat([c["id"] for c in sue]) if chat == "elimina" else []
    # Anche spostate: senza il progetto le chat non hanno piu' la cartella, ne' un Terminale. «sessione-…»: vedi mia() in pannello-browser.js.
    sessioni = collegamento_pc.sessioni_di(user, [*sue, {"id": f"sessione-{pid}", "project_id": pid}])
    storage.elimina_progetto(user, pid, elimina_chat=(chat == "elimina"))
    background_tasks.add_task(_cancella_file, user, indirizzi)
    background_tasks.add_task(collegamento_pc.eliminate, user, sessioni)
    if _e_codice(user, p):
        codice.elimina_progetto(user, pid)  # con Supabase ci pensa gia' la cascata
    else:
        progetti_vivi.butta(user, pid)
    return {"ok": True}
