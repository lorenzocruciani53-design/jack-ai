"""La chat: invio del messaggio con risposta in diretta (SSE), stop, risposte in corso."""
from __future__ import annotations

import asyncio
import contextlib
import json
import re
import sys
import time
from collections import Counter
from fastapi import APIRouter, BackgroundTasks, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse

from . import ai_router, allegati, argini, attachments, attese, auth, campi, collegamento_pc, crediti, credito, diretta, guida_chat, immagini, lavoro_pc, opere, pagamenti, parole_sue, piani, preferenze, push, registro_ai, riassunto_chat, rilettura, riparte, sono_io, storage, team, users, temporanee
from . import accanto_agli_allegati, media
from . import tocca_a_te
from . import titolo_chat as nomi
from .rotte_conversazioni import _ERRORE_PIN, _bloccata_e_chiusa, _e_codice
from .web_comune import _IN_CORSO, _LAVORI_IN_CORSO, _TESTI_IN_CORSO, _corpo_json, _require_user, _sse

router = APIRouter()


class _FileLetto:
    """Copia in memoria di un allegato (la risposta in streaming vive piu' della richiesta)."""

    def __init__(self, nome: str, tipo: str, dati: bytes):
        self.filename, self.content_type, self._dati = nome, tipo, dati

    async def read(self) -> bytes:
        return self._dati


async def _in_memoria(user: str, files: list[UploadFile]) -> argini.Carico:
    """I file del messaggio, copiati. Prima di leggerli si guarda quanto pesano: finivano tutti in memoria, anche cento MB, e
    solo dopo si controllava."""
    for f in files:
        allegati.controlla_peso(f.filename or "file", f.size or 0)
    letti = argini.carico(sum(f.size or 0 for f in files), user)
    if letti is None:
        raise allegati.ErroreAllegati(argini.TROPPI_FILE, 503)
    for f in files:
        letti.append(_FileLetto(f.filename or "", f.content_type or "", await f.read()))
    return letti


def _riferimenti_allegati(testo: str) -> list[dict]:
    """Il campo «allegati» di /api/chat: [{url: /media/…, nome}] (al massimo 50)."""
    try:
        elenco = json.loads(testo) if testo else []
    except ValueError:
        return []
    if not isinstance(elenco, list):
        return []
    return [{"url": str(a.get("url") or ""), "nome": str(a.get("nome") or "file")[:200]}
            for a in elenco[:50] if isinstance(a, dict) and a.get("url")]


def _come_temporanea(come: str, storia: bytes) -> dict:
    """{zero, padre, progetto, storia: i messaggi di prima} di una chat temporanea, come li manda il dispositivo."""
    dati = json.loads(come) if come else {}
    prima = json.loads(storia) if storia else None
    if not isinstance(dati, dict) or not (prima is None or isinstance(prima, list)):
        raise ValueError
    return {"zero": bool(dati.get("zero")), "padre": str(dati.get("padre") or ""), "progetto": str(dati.get("progetto") or ""), "storia": prima}


@router.post("/api/chat")
async def api_chat(
    request: Request,
    background_tasks: BackgroundTasks,
    conversation_id: str = Form(""),
    message: str = Form(""),
    project_id: str = Form(""),
    tronca_da: str = Form(""),
    tronca_testo: str = Form(""),
    id_invio: str = Form(""),
    stream: str = Form(""),
    vocale: str = Form(""),
    dettato: str = Form(""),
    app_code: str = Form("", alias="app"),
    dispositivo: str = Form(""),
    modo: str = Form(""),
    allegati_caricati: str = Form("", alias="allegati"),
    pagina: str = Form(""),
    aspetta: str = Form(""),
    temporanea: str = Form(""),
    guardata: str = Form(""),
    storia: UploadFile | None = File(None),
    file: list[UploadFile] | None = File(None),
):
    # aspetta: «pieno» = se le AI sono tutte piene la pagina sa mostrare un messaggio in attesa; «limite» = ha toccato «Rispondimi
    # appena riparte», quindi si aspetta anche il limite (riparte.py); «comunque» = lo stesso, anche per un lavoro che poteva comprare. Le pagine di prima non lo mandano, e ricevono l'errore.
    # Accetta uno o piu' allegati nello stesso campo "file": puo' essere sia una lista (piu'
    # file nella stessa richiesta, nuovo frontend multi-chip) sia un singolo UploadFile
    # (vecchi client / ripristino conversazione / test con un file solo).
    files: list[UploadFile] = []
    if file is not None:
        files = file if isinstance(file, list) else [file]
    riferimenti = _riferimenti_allegati(allegati_caricati)
    utente = _require_user(request)
    if not utente:  # prima chi e', poi i file in memoria
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if len(message) > argini.MASSIMO_MESSAGGIO:
        return JSONResponse({"error": "Il messaggio è troppo lungo: mettilo in un file e allegalo.", "limite_allegati": True},
                            status_code=413)
    try:
        files = await _in_memoria(utente, files)
    except allegati.ErroreAllegati as exc:
        return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=exc.stato)
    privata = None
    if temporanee.e_temporanea(conversation_id):   # la chat la tiene il dispositivo, e la rimanda a ogni messaggio (temporanee.py)
        try:
            privata = _come_temporanea(temporanea, await storia.read() if storia else b"")
        except ValueError:
            return JSONResponse({"error": "Richiesta non valida."}, status_code=400)
        aspetta = ""   # niente messaggi in attesa: resterebbero salvati
    # Dettato o con un vocale: una parola puo' essere trascritta male, e i nomi si scrivono giusti con quelli che usa lui.
    con_audio = any(str(f.content_type or "").startswith("audio/") for f in files)
    if con_audio:
        attachments.PER_GLI_ALLEGATI.set(await parole_sue.di(utente))
    if (dettato or con_audio) and not vocale:
        ai_router.nota_dettato()
    if not stream:
        return await _chat_core(request, background_tasks, conversation_id, message, project_id, tronca_da, files,
                                {"vocale": bool(vocale), "guida": vocale == "guida", "tronca_testo": tronca_testo, "app": app_code,
                                 "telefono": dispositivo == "telefono", "modo": modo, "allegati": riferimenti, "aspetta": aspetta, "temporanea": privata, "guardata": guardata})

    # Risposta in streaming (SSE): testo a pezzi, stato degli strumenti, poi l'esito finale
    # identico a quello della modalita' normale. Se la connessione cade (app chiusa, telefono in
    # tasca) il lavoro va avanti e la risposta si salva; lo ferma solo il pulsante Stop.
    coda: asyncio.Queue = asyncio.Queue()
    ctx: dict = {"parziale": [], "vocale": bool(vocale), "guida": vocale == "guida", "tronca_testo": tronca_testo, "app": app_code,
                 "telefono": dispositivo == "telefono", "modo": modo, "allegati": riferimenti, "aspetta": aspetta, "temporanea": privata, "guardata": guardata}
    bt = BackgroundTasks()
    ctx["coda"] = coda  # per «Stop» premuto da un altro dispositivo: chi aspetta qui deve ricevere la fine
    ctx["pagina"] = pagina[:40]  # la pagina che scrive: gli altri dispositivi vedono la risposta in diretta (diretta.py)
    ctx["arrivo"] = time.perf_counter()

    async def lavoro():
        ai_router._EVENTI.set(_eventi(utente, ctx))
        try:
            esito = await _chat_core(request, bt, conversation_id, message, project_id, tronca_da, files, ctx)
            if isinstance(esito, JSONResponse):
                coda.put_nowait(("fine", {"status": esito.status_code, "corpo": json.loads(esito.body)}))
            else:
                coda.put_nowait(("fine", {"status": 200, "corpo": esito}))
                if ctx.get("chiusa") and utente and "in_attesa" not in esito:  # ha chiuso l'app mentre scrivevo: lo avviso
                    with contextlib.suppress(Exception):
                        # Senza il testo: la chat puo' essere bloccata col PIN.
                        await asyncio.to_thread(push.manda, utente, "Jack", _pronta(esito), _indirizzo(ctx))
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            print(f"[chat] risposta fallita: {type(exc).__name__ if privata else repr(exc)}", file=sys.stderr)  # il dettaglio nel registro, non all'utente
            corpo = {"error": "Qualcosa non ha funzionato da parte nostra: riprova tra poco."}
            if ctx.get("utente_salvato") and not ctx.get("salvato"):
                with contextlib.suppress(Exception):
                    await asyncio.to_thread(storage.salva_messaggio, ctx["conv_id"], "assistant",
                                            "_Non sono riuscito a rispondere: riprova._")
                    corpo.update(salvato=True, conversation_id=ctx["conv_id"])
            coda.put_nowait(("fine", {"status": 500, "corpo": corpo}))
        finally:
            if ctx.get("diretta"):
                attese.fine(utente, ctx["diretta"])
        await bt()  # qui e non nella connessione: vale anche se l'app e' gia' chiusa

    async def generatore():
        task = asyncio.create_task(lavoro())
        _LAVORI_IN_CORSO.add(task)
        task.add_done_callback(_LAVORI_IN_CORSO.discard)
        if id_invio and utente:
            _INVII[id_invio] = (utente, task, ctx)
            task.add_done_callback(lambda _: _INVII.pop(id_invio, None))
        consegnata = False
        try:
            while True:
                try:
                    tipo, dato = await asyncio.wait_for(coda.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield b": ping\n\n"
                    continue
                yield _sse(tipo, dato)
                if tipo == "fine":
                    consegnata = True
                    return
        finally:
            if not consegnata:
                ctx["chiusa"] = True
                if ctx.get("diretta"):  # la pagina che ha scritto non segue piu': ora la risposta le arriva in diretta
                    diretta.staccata(utente, ctx["diretta"])

    return StreamingResponse(
        generatore(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


_ASPETTANO = ("consenso", "accesso-pc", "scelta", "tocca")  # gli eventi con cui Jack chiede qualcosa e aspetta (attese.py)


def _eventi(utente: str, ctx: dict):
    """Cosa succede mentre Jack risponde: alla pagina che ha scritto (ctx["coda"], se c'e') e a tutti gli altri dispositivi."""
    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "tappe":   # a che punto e' un lavoro lungo (tappe.py): resta qui, per quando si preme Stop
            ctx["tappe"] = dato
            return
        if tipo == "testo":
            ctx["parziale"].append(dato)
            ctx.setdefault("prima_parola", time.perf_counter())
        elif tipo == "reset":
            ctx["parziale"].clear()
            ctx.pop("prima_parola", None)
        elif tipo == "stato":
            segnati = ctx.setdefault("passi_visti", [])
            if (not segnati or segnati[-1][0] != dato) and len(segnati) < 200:
                segnati.append((dato, time.perf_counter()))
        if ctx.get("coda") is not None:
            ctx["coda"].put_nowait((tipo, dato))
        if ctx.get("diretta") and tipo in ("testo", "reset", "stato", "schermo-pc", *diretta.DEL_PANNELLO):
            diretta.pezzo(utente, ctx["diretta"], tipo, dato)
        elif ctx.get("diretta") and tipo in _ASPETTANO:  # Jack ha bisogno dell'utente: anche sugli altri dispositivi (attese.py)
            attese.apri(utente, ctx["diretta"], tipo, dato, url=_indirizzo(ctx), privata=bool(ctx.get("protetta")))
    return evento


def _indirizzo(ctx: dict) -> str:
    """Dove si riapre questa chat toccando la notifica: proprio lei, non l'ultima aperta."""
    pagina = "/code" if ctx.get("app") == "code" else "/chat"
    return f"{pagina}?c={ctx['conv_id']}" if ctx.get("conv_id") else pagina


def _pronta(esito) -> str:
    """La notifica di fine lavoro: se Jack chiude con una domanda da toccare (il passo dopo, una scelta) lo dice."""
    return "Ho finito. Tocca per dirmi come continuiamo." if "```scelta" in str((esito or {}).get("reply") or "") else "La risposta è pronta."


@router.post("/api/attesa/vista")
async def api_attesa_vista(request: Request):
    """La scheda «Jack ha bisogno di te» e' davanti a qualcuno: la notifica non serve piu'."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"ok": attese.vista(user, str((await _corpo_json(request)).get("id") or ""))}


@router.post("/api/chat/vista")
async def api_chat_vista(request: Request):
    """La risposta finita e' stata guardata: il segno nel menu si toglie dappertutto (stato-chat.js)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"ok": diretta.vista(user, str((await _corpo_json(request)).get("c") or ""))}


@router.post("/api/attesa/scegli")
async def api_attesa_scegli(request: Request):
    """Il pulsante toccato in una scelta fatta mentre Jack lavora (la qualita' di un disegno): cambia in corsa."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    return {"ok": await attese.rispondi(user, str(body.get("id") or ""), str(body.get("valore") or ""))}


_INVII: dict[str, tuple] = {}  # id_invio -> (utente, lavoro, contesto): serve al pulsante Stop


@router.post("/api/chat/ferma")
async def api_chat_ferma(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    chat = str(body.get("conv_id") or "")
    for chiave, (utente, task, ctx) in list(_INVII.items()):
        mio = utente == user and (chiave == body.get("id") or (body.get("conv_id") and ctx.get("conv_id") == body.get("conv_id")))
        if mio:
            chat = chat or str(ctx.get("conv_id") or "")
        if mio and not task.done() and not ctx.get("salvato"):
            task.cancel()
            await asyncio.to_thread(_salva_interrotta, ctx)
            if ctx.get("conv_id"):  # la parte gia' scritta e' salvata: gli altri dispositivi la rileggono
                diretta.cambiata(user, ctx["conv_id"])
            # Chi aspettava questa risposta (anche un ALTRO dispositivo, se Stop e' stato premuto altrove) riceve la
            # fine e ricarica la chat con la parte gia' scritta. Prima restava su «Sto pensando» per sempre (21/12,
            # simulazione con 120 utenti: Stop sul telefono e il PC fermo all'infinito).
            if ctx.get("coda") is not None:
                ctx["coda"].put_nowait(("fine", {"status": 409, "corpo": {
                    "error": "Risposta fermata.", "fermato": True, "salvato": bool(ctx.get("salvato")),
                    "conversation_id": ctx.get("conv_id")}}))
    # Se stava usando lo schermo di un PC, sul PC la cornice dice «Fermato» e quella chat non tocca piu' niente (le altre
    # vanno avanti). Se non si capisce quale chat, si fermano tutte: meglio di una che continua dopo Stop.
    asyncio.create_task(ai_router.fine_schermo(user, chat or None, fermato=True))
    return {"ok": True}


@router.post("/api/chat/veloce")
async def api_chat_veloce(request: Request):
    """«Fai veloce» scritto mentre Jack lavora sul PC (per esempio un disegno in Paint): il PC accelera da subito,
    senza aspettare la fine della risposta. {"accelera": false} se Jack non sta usando un PC: il messaggio si accoda."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    chat = str(body.get("conv_id") or "")
    # Con la domanda sulla qualita' ancora aperta «fai veloce» e' la risposta: vale anche per i disegni dopo.
    return {"accelera": await attese.rispondi_a_parole(user, chat, "qualita", "basso")
            or await ai_router.accelera_schermo(user, chat)}


@router.post("/api/chat/guida")
async def api_chat_guida(request: Request):
    """Quello che si scrive mentre Jack fa vedere dove cliccare: «fatto», «non lo trovo», una domanda. {"preso": false} = non era per la guida: il messaggio si accoda, come sempre."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    return await guida_chat.scritto(user, str(body.get("conv_id") or ""), body.get("testo"))


@router.get("/api/diretta")
async def api_diretta(request: Request, pagina: str = ""):
    """Le chat in diretta su tutti i dispositivi (diretta.py): ogni pagina aperta tiene questa connessione."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return StreamingResponse(diretta.flusso(user, pagina), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/api/chat/in-corso")
def api_chat_in_corso(request: Request, conv: str = ""):
    """L'app riaperta chiede se Jack sta ancora rispondendo in questa chat."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    in_corso = conv in _IN_CORSO.get(user, {})
    if in_corso and _bloccata_e_chiusa(request, user, conv):  # col PIN chiuso non si legge la domanda
        return {"in_corso": True, "testo": ""}
    risposta = {"in_corso": in_corso, "testo": _TESTI_IN_CORSO.get((user, conv), "") if in_corso else ""}
    # Quello che Jack ha gia' scritto e i passaggi: chi apre la chat a meta' risposta la vede continuare in diretta.
    if in_corso:
        risposta.update(diretta.istantanea(user, conv) or {})
        risposta["secondi"] = round(time.time() - _IN_CORSO.get(user, {}).get(conv, time.time()), 1)  # da quanto ci lavora
        risposta["guida"] = guida_chat.in_corso(user, conv)  # nella pagina c'e' il riquadro «clicca qui»: quello che si scrive puo' essere per lei
        risposta["attese"] = attese.di(user, conv)  # permessi e scelte che aspettano: la scheda torna a chi riapre la chat
    return risposta


def _posizione_da_riscrivere(tutti: list[dict], indice: int, testo: str) -> int | None:
    """Il messaggio da modificare o rimandare. Se lo schermo del telefono e il server non
    combaciano (un invio fallito) si cerca per testo; se non c'e', e' un messaggio nuovo."""
    def e_lui(i: int) -> bool:
        return 0 <= i < len(tutti) and tutti[i]["role"] == "user" and (not testo or tutti[i]["content"].strip().endswith(testo))

    if e_lui(indice):
        return indice
    if testo:
        for i in range(len(tutti) - 1, -1, -1):
            if e_lui(i):
                return i
    return None


def _conto_ragionamento(ctx: dict, passi: list | None = None) -> dict:
    """Cosa ha fatto Jack prima di rispondere, come l'ha visto chi guardava: i passaggi, quanto e' durato ognuno e tutto
    insieme («Ha ragionato per 7 s · 3 passaggi»). Si salva col messaggio, cosi' riaprendo la chat si rivede uguale."""
    visti = ctx.get("passi_visti") or []
    if not visti:
        return {"passi": passi} if passi else {}
    fine = max(ctx.get("prima_parola") or time.perf_counter(), visti[-1][1])
    quando = [t for _, t in visti] + [fine]
    return {"passi": [p for p, _ in visti], "tempi": [round(b - a, 1) for a, b in zip(quando, quando[1:])],
            "pensato": round(fine - ctx.get("arrivo", quando[0]), 1)}


def _salva_interrotta(ctx: dict) -> None:
    """L'utente ha premuto Stop: conserva il suo messaggio e la parte di risposta gia' scritta. Anche se Jack non
    aveva ancora scritto niente: prima la domanda spariva riaprendo la chat (resta, con «Riprendi»)."""
    if not ctx.get("conv_id") or ctx.get("salvato") or ctx.get("testo_utente") is None:
        return
    # Anche il pezzo interrotto con l'identita' giusta: resta nella chat e Jack lo rilegge.
    # Di un lavoro a tappe quelle finite si raccontano, e le altre restano salvate: «Riprendi» riparte da li' (tappe.py).
    gia = ctx.get("tappe") or {}
    testo = ai_router.correggi_identita("\n\n".join(p for p in (gia.get("testo"), "".join(ctx.get("parziale", [])).strip()) if p))
    extra = {**_conto_ragionamento(ctx), **({"tappe": gia["resto"]} if gia.get("resto") else {})}
    ctx["salvato"] = True  # una volta sola, anche se Stop arriva due volte
    try:
        if ctx.get("trunc") is not None:
            storage.tronca_messaggi(ctx["conv_id"], ctx["trunc"])
        if not ctx.get("utente_salvato"):
            storage.salva_messaggio(ctx["conv_id"], "user", ctx["testo_utente"])
        storage.salva_messaggio(ctx["conv_id"], "assistant", testo + "\n\n_(risposta interrotta)_", None, extra or None)
    except Exception:  # noqa: BLE001
        pass


def _dove_lavora(user: str, conv_id: str, telefono: bool) -> tuple[str, str, dict | None, bool, str, dict | None]:
    """(istruzioni del progetto, progetto di codice, PC e cartella, chat col PIN, titolo, progetto con file e memoria): letture del database."""
    istruzioni_progetto, progetto_codice, luogo_pc, progetto = "", "", None, None
    conv_dati = storage.ottieni_conversazione(user, conv_id) or {}
    if conv_dati.get("project_id"):
        pr = storage.ottieni_progetto(user, conv_dati["project_id"])
        istruzioni_progetto = (pr or {}).get("instructions", "") or ""
        # Jack Code: gli strumenti sui file solo nei progetti di codice e solo dal piano Plus in su.
        # Una sessione su un PC (luogo: PC e cartella) lavora sui file di quel computer.
        if pr and piani.ammette(user, "jack_code"):
            luogo = collegamento_pc.luogo(user, pr["id"])
            if luogo:
                progetto_codice = pr["id"]
                luogo_pc = {**luogo, "pc_nome": collegamento_pc.nome_di(user, luogo["pc"]), "telefono": telefono}
            elif _e_codice(user, pr):
                progetto_codice = pr["id"]
        if pr and not progetto_codice and not _e_codice(user, pr):
            progetto = {"id": pr["id"], "nome": pr["name"]}
    return (istruzioni_progetto, progetto_codice, luogo_pc, storage.conversazione_bloccata(user, conv_id),
            str(conv_dati.get("title") or ""), progetto)


# ------------------------------------------------------------------ i messaggi in attesa (riparte.py)

def sta_rispondendo(user: str, conv_id: str) -> bool:
    return conv_id in _IN_CORSO.get(user, {})


async def rispondi_da_solo(user: str, conv_id: str, posizione: int, attesa: dict, prove: int):
    """La risposta a un messaggio rimasto in attesa: la stessa strada di quando si scrive, senza nessuna pagina che aspetta.
    Il messaggio e' gia' nella chat: si riscrive come con «Rigenera», quindi se non va la chat resta com'era."""
    sono_io.DA_SOLO.set((user, str(attesa.get("nuovo") or "")))  # nessuno davanti: i PC non si toccano
    ctx = {"da_solo": user, "prove": prove, "aspetta": "limite", "attesa": attesa, "parziale": [], "vocale": False, "app": str(attesa.get("app") or ""),
           "telefono": bool(attesa.get("telefono")), "modo": str(attesa.get("modo") or ""), "arrivo": time.perf_counter(),
           "allegati": _riferimenti_allegati(json.dumps(attesa.get("allegati") or []))}
    bt = BackgroundTasks()
    ai_router._EVENTI.set(_eventi(user, ctx))
    chiave = f"da-solo:{conv_id}"
    _INVII[chiave] = (user, asyncio.current_task(), ctx)  # «Stop» vale anche per queste
    try:
        esito = await _chat_core(None, bt, conv_id, str(attesa.get("testo") or ""), "", str(posizione), await _in_memoria(user, []), ctx)
    finally:
        _INVII.pop(chiave, None)
        attese.fine(user, conv_id)
    await bt()
    return esito


_RE_ALLEGATO = re.compile(r"!\[([^\]]*)\]\((/media/[^)\s]+)\)")


async def _in_attesa(user: str, conv_id: str, ctx: dict, perche: str, quando: float, testo: str, marcatori: list[str], posizione: int | None, nuova: bool):
    """Il messaggio resta nella chat e Jack risponde da solo al momento `quando`. perche: «limite» o «pieno» (le AI). posizione: dov'e'
    gia' salvato, se lo e'."""
    if await asyncio.to_thread(riparte.piena, user, conv_id):
        if nuova and posizione is None:
            await asyncio.to_thread(storage.elimina_conversazione, user, conv_id)
        return JSONResponse({"error": f"Ho già {riparte.MASSIMO} messaggi in attesa: rimandami questo quando il limite riparte."}, status_code=429)
    prima = ctx.get("attesa") or {}
    attesa = {"perche": perche, "ts": int(quando), "scritto": int(prima.get("scritto") or time.time()), "testo": testo,
              "allegati": [{"nome": n, "url": u} for n, u in _RE_ALLEGATO.findall(" ".join(marcatori))],
              "app": ctx.get("app") or "", "modo": ctx.get("modo") or "", "telefono": bool(ctx.get("telefono"))}
    if prima.get("da_chat"):
        attesa["da_chat"] = prima["da_chat"]  # la risposta torna anche nella chat che l'ha chiesta (altre_chat.py)
    if da := sono_io.nuovo()[1]:
        attesa["nuovo"] = da  # scritto da un dispositivo che aspetta ancora il «Sì, sono io»: vale anche quando Jack risponde da solo
    ctx["salvato"] = True
    if posizione is not None:
        await asyncio.to_thread(storage.salva_attesa, conv_id, posizione, attesa)
    else:
        await asyncio.to_thread(storage.salva_messaggio, conv_id, "user", " ".join([*marcatori, testo]).strip(), None, {"attesa": attesa})
        if nuova and testo:  # il titolo vero arriva con la risposta
            await asyncio.to_thread(storage.aggiorna_titolo_automatico, conv_id, " ".join(testo.split())[:48])
    await asyncio.to_thread(riparte.metti, user, conv_id, quando, int(ctx.get("prove") or 0) + (perche == "pieno"))
    if not ctx.get("diretta"):  # se no lo dice _chat_core alla fine
        diretta.cambiata(user, conv_id)
    if nuova:
        diretta.elenco(user)
    return {"in_attesa": {"perche": perche, "ts": int(quando)}, "conversation_id": conv_id}


@router.post("/api/chat/annulla-attesa")
async def api_annulla_attesa(request: Request):
    """«Annulla» sotto un messaggio in attesa: torna nella casella di chi l'ha scritto."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv_id = str((await _corpo_json(request)).get("conv_id") or "")
    if not await asyncio.to_thread(storage.ottieni_conversazione, user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if await asyncio.to_thread(_bloccata_e_chiusa, request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    if sta_rispondendo(user, conv_id):  # e' ripartito proprio adesso: la risposta sta arrivando
        return {"tolto": False}
    esito = await asyncio.to_thread(riparte.annulla, user, conv_id)
    if esito["tolto"]:
        if not esito["chat_tolta"]:
            diretta.cambiata(user, conv_id)
        diretta.elenco(user)
    return esito


@router.post("/api/chat/riparti")
async def api_riparti(request: Request):
    """La pagina ha davanti un messaggio in attesa e il limite e' ripartito (o e' cambiato il piano): si risponde subito."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv_id = str((await _corpo_json(request)).get("conv_id") or "")
    if not await asyncio.to_thread(storage.ottieni_conversazione, user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    return {"ok": sta_rispondendo(user, conv_id) or await riparte.adesso(user, conv_id)}


def _regalo(message: str, solo_testo: bool, tutti: list[dict], indice: int | None, conv_id: str) -> str:
    """I messaggi che non contano nell'uso (crediti._regalato): un saluto o un grazie e basta, e il primo «Rigenera» di una risposta."""
    if indice is None:
        return "saluto" if solo_testo and campi.e_un_saluto(message) else ""
    prima = str(tutti[indice].get("content") or "") if indice < len(tutti) else ""
    return f"rigenera:{conv_id}:{indice}" if _RE_ALLEGATO.sub("", prima).strip() == message.strip() else ""


def _ordina_col_credito(user: str, message: str, history: list[dict], ctx: dict) -> bool:
    """Un lavoro a prezzo fisso («fammi il sito della trattoria», «mi piace la seconda») non passa dall'uso del piano: chi ha
    abbastanza credito lo ordina anche a limite finito. Le bozze sono gratis, e si paga solo quello che si tiene."""
    if ctx.get("vocale") or ctx.get("app") == "code":
        return False
    tipo = opere.riconosci(message)
    if not tipo:
        scheda = opere.ultima_scheda(history)
        o = opere.leggi(user, scheda) if scheda else None
        if not o:
            return False
        if o["stato"] == "pronto" or o["stato"] == "tenuto" and not o.get("cambi"):  # si cambia senza pagare altro
            return o.get("come") == "paga"
        tipo = "modifica" if o["stato"] == "tenuto" else o["tipo"]
    offerta = credito.offerta(user, tipo)
    return offerta["come"] == "paga" and offerta["saldo"] >= offerta["prezzo"]


def _da_comprare(user: str, message: str) -> dict | None:
    """A limite finito chiede un sito, una pagina o un'app e il credito non basta: quanto costa e quanto manca, per la scheda del limite."""
    tipo = opere.riconosci(message)
    o = credito.offerta(user, tipo) if tipo else {}
    return {"prezzo": o["prezzo"], "manca": o["prezzo"] - o["saldo"]} if o.get("come") == "paga" and o["saldo"] < o["prezzo"] else None


async def _lavoro_col_credito(history: list[dict], message: str, user: str, conv_id: str) -> dict:
    """La risposta con la scheda del lavoro (opere.py), e nient'altro: a limite finito Jack non fa conversazione."""
    await crediti.inizia(user)
    pronta = await ai_router._un_lavoro(message, history, user, conv_id, await asyncio.to_thread(preferenze.ottieni, user))
    if pronta is None and opere.riconosci(message):
        raise ai_router.AIRouterError("non sono riuscito a preparare le bozze: riprova tra un minuto.")
    if pronta is None:
        fermo = await asyncio.to_thread(crediti.fermo, user)
        raise crediti.Esauriti(crediti.dice(user), *(fermo or ("", 0)))
    return pronta


RISPOSTE_INSIEME = 12  # della stessa persona. Ognuna tiene in memoria la sua chat e i suoi file, anche a pagina chiusa
_IN_PREPARAZIONE: Counter = Counter()


def _di_chi(request, ctx: dict) -> str | None:
    """Chi scrive. Una risposta fatta da sola non ha nessuna richiesta: dice lei di chi e' (rispondi_da_solo)."""
    return ctx.get("da_solo") or _require_user(request)


async def _chat_core(request, background_tasks, conversation_id, message, project_id, tronca_da, files, ctx):
    chi = _di_chi(request, ctx) or ""
    if _IN_PREPARAZIONE[chi] >= RISPOSTE_INSIEME:
        return JSONResponse({"error": f"Sto già preparando {RISPOSTE_INSIEME} risposte: aspetta che ne finisca una e rimandami il messaggio.",
                             "limite_allegati": True}, status_code=429)
    _IN_PREPARAZIONE[chi] += 1
    try:
        return await _chat_core_interno(request, background_tasks, conversation_id, message, project_id, tronca_da,
                                        files, ctx)
    finally:
        _IN_PREPARAZIONE[chi] -= 1
        if not _IN_PREPARAZIONE[chi]:
            del _IN_PREPARAZIONE[chi]
        # Il segno «Jack sta rispondendo»: se la richiesta si ferma prima della fine (errore, Stop, crediti finiti...)
        # va tolto, ma solo il proprio (un altro dispositivo puo' aver mandato nella stessa chat).
        if ctx.get("diretta"):  # gli altri dispositivi rileggono la chat (anche dopo un errore o uno Stop)
            diretta.fine(ctx["diretta_di"], ctx["diretta"])
        presto = ctx.get("segno_presto")
        if presto and _IN_CORSO.get(presto[0], {}).get(presto[1]) == presto[2]:
            _IN_CORSO[presto[0]].pop(presto[1], None)
            _TESTI_IN_CORSO.pop((presto[0], presto[1]), None)


async def _chat_core_interno(request, background_tasks, conversation_id, message, project_id, tronca_da, files, ctx):
    user = _di_chi(request, ctx)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)

    # Ogni lettura del database va in un thread: il server ha un processo solo e il database e' dall'altra parte
    # dell'oceano, quindi ogni attesa qui fermava le risposte di tutti gli altri.
    profilo = await asyncio.to_thread(users.ottieni_utente, user)
    if not profilo or users.e_bloccato(profilo):
        return JSONResponse({"error": "Il tuo account è sospeso."}, status_code=403)

    message = message.strip()
    riferimenti = ctx.get("allegati") or []
    if not message and not files and not riferimenti:
        return JSONResponse({"error": "messaggio vuoto"}, status_code=400)
    # Da Jack Code un messaggio senza sessione non deve mai diventare una chat normale.
    if ctx.get("app") == "code" and not conversation_id and not project_id:
        return JSONResponse({"error": "Scegli dove lavorare (PC e cartella) e riscrivi: la sessione non era aperta."},
                            status_code=409)

    privata, prima_del_padre = ctx.get("temporanea"), []
    if privata is not None:
        padre, suo_progetto = privata["padre"], privata["progetto"]
        if padre:   # una parentesi privata: Jack rilegge la chat in cui sta, ma li' non ci scrive
            if temporanee.e_temporanea(padre) or not await asyncio.to_thread(storage.ottieni_conversazione, user, padre):
                return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
            if await asyncio.to_thread(_bloccata_e_chiusa, request, user, padre):
                return JSONResponse(_ERRORE_PIN, status_code=423)
            prima_del_padre = await asyncio.to_thread(storage.messaggi_per_ai, padre)
            suo_progetto = (await asyncio.to_thread(storage.ottieni_conversazione, user, padre) or {}).get("project_id") or ""
        elif suo_progetto:
            p = await asyncio.to_thread(storage.ottieni_progetto, user, suo_progetto)
            if not p:
                return JSONResponse({"error": "progetto non trovato"}, status_code=404)
            if p.get("locked") and not auth.pin_sbloccato(request, user):
                return JSONResponse(_ERRORE_PIN, status_code=423)
        try:
            if not temporanee.apri(user, conversation_id, privata["storia"], suo_progetto):
                return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        except temporanee.Troppo as exc:
            return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=413)
        copia = await asyncio.to_thread(collegamento_pc.temporanea, user, suo_progetto) if suo_progetto else None
        if copia and time.time() - float(copia.get("usata") or 0) > 3600:   # finche' ci si lavora la copia non e' vecchia
            await asyncio.to_thread(collegamento_pc.segna_temporanea, user, suo_progetto, {**copia, "usata": time.time()})
        suo_team = await asyncio.to_thread(team.di, user)
        temporanee.ADESSO.set({"chat": conversation_id, "zero": privata["zero"], "padre": padre, "copia": bool(copia),
                               "senza_team": bool(suo_team) and not team.jack_in_privato(suo_team)})

    if conversation_id:
        if not await asyncio.to_thread(storage.ottieni_conversazione, user, conversation_id):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        if not ctx.get("da_solo") and await asyncio.to_thread(_bloccata_e_chiusa, request, user, conversation_id):
            return JSONResponse(_ERRORE_PIN, status_code=423)
        conv_id = conversation_id
    else:
        if project_id:
            p = await asyncio.to_thread(storage.ottieni_progetto, user, project_id)
            if not p:
                return JSONResponse({"error": "progetto non trovato"}, status_code=404)
            if p.get("locked") and not auth.pin_sbloccato(request, user):
                return JSONResponse(_ERRORE_PIN, status_code=423)
        conv_id = (await asyncio.to_thread(storage.crea_conversazione, user, project_id or None))["id"]

    # Subito, non dopo le letture del database (6-7 viaggi oltre l'oceano, piu' di un secondo): chi apre la chat da
    # un altro dispositivo deve vedere che Jack sta rispondendo (simulazione 21/12: 15 volte su 35 non si vedeva).
    if conv_id not in _IN_CORSO.get(user, {}):
        segno = time.time()
        _IN_CORSO.setdefault(user, {})[conv_id] = segno
        _TESTI_IN_CORSO[(user, conv_id)] = message or ""
        ctx["segno_presto"] = (user, conv_id, segno)

    # Istruzioni del progetto a cui appartiene la chat (se ce ne sono)
    istruzioni_progetto, progetto_codice, luogo_pc, conv_protetta, titolo_chat, progetto = await asyncio.to_thread(
        _dove_lavora, user, conv_id, bool(ctx.get("telefono")))
    conv_protetta = conv_protetta or privata is not None   # solo AI che non addestrano, niente testo agli altri dispositivi
    if ctx.get("da_solo"):  # in Code i messaggi non aspettano: qui ci si arriva solo se intanto la chat e' stata spostata in un progetto
        progetto_codice, luogo_pc = "", None
    guida_chat.DAL_TELEFONO.set(bool(ctx.get("telefono")))   # anche dove la sessione non ha ancora scelto un PC

    # Modifica di un messaggio / rigenerazione: "tronca_da" è la posizione del messaggio
    # dell'utente da sostituire. Quel messaggio e tutto ciò che lo segue verranno
    # eliminati, ma solo dopo che la nuova risposta è arrivata (se l'AI fallisce,
    # la conversazione resta com'era).
    indice_troncamento: int | None = None
    # Tutta la chat, dal primo messaggio: nelle chat lunghe i messaggi vecchi diventano un riassunto
    # (riassunto_chat.py) e Jack rilegge per intero solo quelli recenti.
    async with argini.turno_di_testo(user):
        tutti = await asyncio.to_thread(storage.messaggi_per_ai, conv_id)
    nome_chat = nomi.comando(message) if privata is None else None  # «rinomina questa chat Sicurezza»
    regalo = "saluto" if nome_chat and nome_chat["solo"] and not files and not riferimenti else "" if tronca_da.strip() and not ctx.get("da_solo") else _regalo(message, not files and not riferimenti, tutti, None, conv_id)
    if tronca_da.strip():
        try:
            indice_troncamento = int(tronca_da)
        except ValueError:
            return JSONResponse({"error": "posizione del messaggio non valida"}, status_code=400)
        indice_troncamento = _posizione_da_riscrivere(tutti, indice_troncamento, str(ctx.get("tronca_testo") or "").strip())
        if indice_troncamento is not None and (message or "").strip() and not ctx.get("da_solo"):
            regalo = _regalo(message, True, tutti, indice_troncamento, conv_id)
            if regalo:
                ai_router.rifai_con_un_altra(conv_id)  # la stessa domanda («Rigenera»): risponde un'altra AI, non la stessa
        tutti = tutti[:indice_troncamento]
    try:
        posto_chat = argini.carico_chat(tutti, user)  # noqa: F841 - si tiene fino in fondo alla risposta, poi si libera da solo
    except argini.TroppoGrande as exc:
        return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=413)
    argini.NEL_DATABASE.somma(len((message or "").encode()), user)
    history, riassunto_lungo, riassunto_breve = riassunto_chat.prepara([*prima_del_padre, *tutti])
    e_primo_messaggio = len(tutti) == 0 and not indice_troncamento

    # Allegati: controlli del piano, salvataggio e lettura (documenti, audio e video anche lunghi).
    try:
        letti = await allegati.leggi(user, files, riferimenti, lambda testo: ai_router._evento("stato", testo), message or "",
                                     trascritto=lambda nome, testo: ai_router._evento(
                                         "trascrizione", {"nome": nome, "testo": testo[:2000]}))
    except allegati.ErroreAllegati as exc:
        if not conversation_id and not tutti:  # chat appena nata per questo messaggio: non resta vuota
            with contextlib.suppress(Exception):
                await asyncio.to_thread(storage.elimina_conversazione, user, conv_id)
        return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=exc.stato)
    files.libera()  # letti: la risposta puo' durare minuti, e la memoria serve agli altri
    foto = letti.foto
    video_frames = letti.video_frames
    video_transcript = None
    pezzi_testo_allegati = letti.pezzi
    note_allegato = letti.marcatori

    immagini_ai = await argini.in_corsia("foto", immagini.fogli, foto)
    image_data_urls = [attachments.image_to_data_url(d, t) for d, t in immagini_ai]
    if len(immagini_ai) < len(foto):
        pezzi_testo_allegati.append(
            f"(Le foto allegate sono {len(foto)}: le vedi unite in {len(immagini_ai)} fogli, ognuna col suo numero in alto a sinistra.)"
        )

    conti_di_prima = ""
    if letti.documenti:   # «quanto ho speso a novembre?», «che cosa è cambiato fra i due?»: lo conta il programma (1/1/2027)
        if fatti := await argini.in_corsia("documenti", accanto_agli_allegati.note, message or "", letti.documenti):
            pezzi_testo_allegati.append(fatti)
    elif message and not note_allegato and not luogo_pc and not progetto_codice and accanto_agli_allegati.servono(message):   # il foglio e' qualche messaggio piu' su
        with contextlib.suppress(Exception):   # l'archivio non risponde: Jack il file lo rilegge da solo
            conti_di_prima = await asyncio.wait_for(asyncio.to_thread(
                accanto_agli_allegati.di_prima, message, [*prima_del_padre, *tutti], lambda url: media.leggi_testo(url) if media.proprietario_ok(url, user) else None), 6)
    testo_per_ai = message
    if ctx.get("guida"):  # modalita' guida: davanti alla domanda (a voce le istruzioni lunghe si tagliano)
        testo_per_ai = "(Sto guidando: rispondimi in una o due frasi, senza farmi guardare lo schermo.) " + message
    if pezzi_testo_allegati:
        testo_per_ai = (message + "\n\n" + "\n\n".join(pezzi_testo_allegati)).strip()
    if conti_di_prima:
        testo_per_ai += f"\n\n[Nota automatica, non dell'utente: sui file allegati prima in questa chat. Se la domanda non riguarda quei file, ignorala.]\n{conti_di_prima}"
    nota_allegato = (" ".join(note_allegato) + " ") if note_allegato else ""
    image_data_url = image_data_urls if len(image_data_urls) > 1 else (image_data_urls[0] if image_data_urls else None)
    messaggio_utente_salvato = f"{nota_allegato}{message}".strip() or nota_allegato.strip()
    if luogo_pc and not nota_allegato and tocca_a_te.dopo(history, message)[0] == "segreto":   # la password andava scritta nella pagina del sito: nella chat non resta
        messaggio_utente_salvato = tocca_a_te.COPERTA
    tipo_crediti = "code" if (progetto_codice or luogo_pc) else "chat"
    misura = registro_ai.apri("voce" if ctx.get("vocale") else "code" if tipo_crediti == "code" else "altro")   # quante AI chiama questo messaggio: solo numeri, mai il testo
    crediti.TIPO.set(tipo_crediti)  # per dire, in Impostazioni › Piano, cosa consuma di piu'
    if luogo_pc and ctx.get("guardata") and collegamento_pc.sa_guardare(user, luogo_pc["pc"]):   # «riassumi questa pagina»: quella aperta nel Browser accanto alla chat
        lavoro_pc.GUARDATA.set(lavoro_pc.ha_davanti(ctx["guardata"][:2000]))
    # Un messaggio che puo' restare in attesa (riparte.py): non a voce, ne' in Jack Code (il PC potrebbe essere spento, o usato da
    # qualcun altro), ne' una modifica a meta' chat.
    puo_aspettare = bool(ctx.get("aspetta")) and tipo_crediti == "chat" and not ctx.get("vocale") and (indice_troncamento is None or bool(ctx.get("da_solo")))

    async def a_limite_finito(finiti: crediti.Esauriti):
        """Ci si ferma: il messaggio resta in attesa, se l'ha chiesto, o torna nella casella di chi l'ha scritto."""
        lavoro = None
        if finiti.riparte and ctx.get("aspetta") != "comunque" and indice_troncamento is None and not note_allegato and not conv_protetta and not (
                ctx.get("vocale") or ctx.get("app") == "code" or ctx.get("da_solo")):
            lavoro = await asyncio.to_thread(_da_comprare, user, message)
        if puo_aspettare and ctx["aspetta"] in ("limite", "comunque") and finiti.riparte and not lavoro:
            return await _in_attesa(user, conv_id, ctx, "limite", finiti.riparte, message, note_allegato, indice_troncamento,
                                    e_primo_messaggio)
        if not conversation_id and not tutti:  # chat appena nata per questo messaggio: non resta vuota
            with contextlib.suppress(Exception):
                await asyncio.to_thread(storage.elimina_conversazione, user, conv_id)
        return JSONResponse({**finiti.per_la_pagina(), **({"lavoro": lavoro} if lavoro else {})}, status_code=429)

    col_credito = False
    try:
        dopo = await asyncio.to_thread(crediti.prenota_messaggio, user, tipo_crediti, 1, regalo)  # 1 credito; finiti: si dice quando tornano
    except crediti.Esauriti as finiti:
        dopo = {}
        col_credito = (indice_troncamento is None and not note_allegato and not conv_protetta
                       and await asyncio.to_thread(_ordina_col_credito, user, message, history, ctx))
        if not col_credito:
            return await a_limite_finito(finiti)
    if dopo.get("abbonamento"):
        background_tasks.add_task(pagamenti.dopo_il_messaggio, user, dopo)  # dopo la risposta: nessuno aspetta
    if dopo.get("solo_riserve"):
        ai_router.solo_riserve()  # Gratis oltre i primi messaggi del giorno: prima le riserve (crediti.py)
    ctx.update(conv_id=conv_id, trunc=indice_troncamento, testo_utente=messaggio_utente_salvato, protetta=conv_protetta)
    ai_router._evento("conv", conv_id)
    inizio = time.perf_counter()
    _IN_CORSO.setdefault(user, {})[conv_id] = segno = time.time()
    _TESTI_IN_CORSO[(user, conv_id)] = messaggio_utente_salvato
    ctx["segno_presto"] = (user, conv_id, segno)  # se qualcosa va storto lo toglie _chat_core
    # Sugli altri dispositivi con Jack aperto compaiono subito il messaggio e poi la risposta mentre arriva.
    ctx.update(diretta=conv_id, diretta_di=user)
    diretta.inizio(user, conv_id, messaggio_utente_salvato, pagina=str(ctx.get("pagina") or ""), privata=conv_protetta,
                   da=indice_troncamento)
    # Con degli allegati il messaggio si salva subito: se la risposta si pianta o il server si
    # riavvia, la chat non resta vuota (e quindi non viene scartata).
    gia_salvato = bool(note_allegato) and indice_troncamento is None
    if gia_salvato:
        await asyncio.to_thread(storage.salva_messaggio, conv_id, "user", messaggio_utente_salvato)
        ctx["utente_salvato"] = True
        _TESTI_IN_CORSO[(user, conv_id)] = ""  # e' gia' nella chat: non va ridisegnato
    if ctx.get("da_solo"):
        ai_router.nota_del_ritardo(int((ctx.get("attesa") or {}).get("scritto") or 0))
    if nome_chat:
        try:
            nome_chat.update(await nomi.esegui(user, conv_id, nome_chat, tutti, riassunto_chat.solo_a_chi_non_addestra(tutti, conv_protetta)))
        except Exception as exc:  # noqa: BLE001 - il database non risponde: Jack non deve dire «fatto»
            print(f"[titolo] chat non rinominata: {exc!r}", file=sys.stderr)
            nome_chat = {"solo": False, "nome": "", "detto": "Non è riuscito: la chat non è stata rinominata."}
        testo_per_ai += f"\n\n[Nota automatica, non dell'utente: il nome della chat l'ha gia' sistemato il programma. Dillo in una frase corta, con questo esito: {nome_chat['detto']} Poi rispondi al resto.]"
    try:
        # Una foto o un PDF con «fanne un PDF», «in PNG», «pesa troppo»: si fa e basta. Chi guarda le foto non ha strumenti.
        sui_file = await ai_router.sui_file_mandati(message or "", note_allegato, user, history) if not (luogo_pc or progetto_codice or nome_chat) else None
        esito = sui_file if sui_file else {"reply": nome_chat["detto"]} if nome_chat and nome_chat["solo"] and not note_allegato else await _lavoro_col_credito(history, message, user, conv_id) if col_credito else await ai_router.chat_completion(
            history,
            testo_per_ai,
            image_data_url=image_data_url,
            video_frames=video_frames,
            video_transcript=video_transcript,
            username=user,
            istruzioni_progetto=istruzioni_progetto,
            progetto=progetto,
            vocale=bool(ctx.get("vocale")),
            conv_id_corrente=conv_id,
            conv_protetta=conv_protetta,
            titolo_chat=titolo_chat,
            progetto_codice=progetto_codice,
            luogo_pc=luogo_pc,
            modo_code=str(ctx.get("modo") or ""),
            riassunto_chat=riassunto_breve if ctx.get("vocale") else riassunto_lungo,
            # Con un allegato di testo: vigile e scelta del modello guardano la domanda scritta, non il file.
            domanda=message if pezzi_testo_allegati or nome_chat or conti_di_prima else None,
            # Posta, Drive o Team gia' letti in questa chat (anche se ormai nel riassunto): solo chi non conserva i dati.
            riservata=riassunto_chat.riservata([*prima_del_padre, *tutti]),
            allegati=riassunto_chat.con_allegati([*prima_del_padre, *tutti, {"role": "user", "content": nota_allegato}]),
        )
    except crediti.Esauriti as finiti:  # voleva un lavoro col credito, ma parlava d'altro: vale il limite
        return await a_limite_finito(finiti)
    except Exception as exc:  # noqa: BLE001 - anche un errore nostro: il credito torna e il messaggio resta
        imprevisto = not isinstance(exc, ai_router.AIRouterError)
        if imprevisto:
            print(f"[chat] risposta fallita: {type(exc).__name__ if privata else repr(exc)}", file=sys.stderr)  # il dettaglio nel registro, non all'utente
        spiegazione = "qualcosa non ha funzionato da parte nostra, riprova tra poco." if imprevisto else str(exc)
        with contextlib.suppress(Exception):
            if not col_credito:
                await asyncio.to_thread(crediti.restituisci_messaggio, user, tipo_crediti)  # nessuna risposta: il credito torna
        prove = int(ctx.get("prove") or 0)
        if not imprevisto and puo_aspettare and not col_credito and prove < riparte.PROVE and "non è ancora pronto" not in str(exc):
            # Le AI sono tutte piene: niente errore, Jack riprova da solo tra un minuto e poi sempre piu' di rado.
            in_attesa = await _in_attesa(user, conv_id, ctx, "pieno", time.time() + riparte.tra_quanto(prove), message, note_allegato,
                                         indice_troncamento if indice_troncamento is not None else len(tutti) if gia_salvato else None,
                                         e_primo_messaggio)
            if isinstance(in_attesa, dict):
                return in_attesa
        corpo_errore = {"error": spiegazione[:1].upper() + spiegazione[1:], "conversation_id": conv_id}
        if ctx.get("da_solo"):  # riprovato per ore: si dice, col messaggio ancora li' da rimandare
            with contextlib.suppress(Exception):
                await asyncio.to_thread(storage.salva_attesa, conv_id, indice_troncamento, None)
                await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant", f"_Non sono riuscito a rispondere: {spiegazione}_")
        elif indice_troncamento is None:
            # il messaggio resta nella chat (si puo' rimandare), non sparisce
            ctx["salvato"] = True
            with contextlib.suppress(Exception):
                if not gia_salvato:
                    await asyncio.to_thread(storage.salva_messaggio, conv_id, "user", messaggio_utente_salvato)
                await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant",
                                        f"_Non sono riuscito a rispondere: {spiegazione}_")
                corpo_errore["salvato"] = True
        return JSONResponse(corpo_errore, status_code=500 if imprevisto else 502)
    durata = time.perf_counter() - inizio

    ctx["salvato"] = True
    if indice_troncamento is not None:
        await asyncio.to_thread(storage.tronca_messaggi, conv_id, indice_troncamento)
    if not gia_salvato:
        await asyncio.to_thread(storage.salva_messaggio, conv_id, "user", messaggio_utente_salvato)
    reply = esito["reply"]
    ragionamento = _conto_ragionamento(ctx, esito.get("passi"))
    extra = {"passi": [], "fonti": esito.get("fonti", []), **ragionamento} if ragionamento or esito.get("fonti") else None
    # Quale modello ha risposto NON si salva piu' nel messaggio (finiva nei dati dell'utente, e per il modello veloce
    # era pure sbagliato): resta solo nei registri interni (registro_ai), nell'app c'e' solo Jack.
    if esito.get("riservato"):  # posta, Drive, Team...: anche i messaggi dopo vanno solo a chi non addestra
        extra = {**(extra or {}), "riservato": True}
    if isinstance(esito.get("azioni"), list):
        # Quali strumenti hanno lavorato davvero (anche nessuno): al messaggio dopo Jack non puo' piu' credere alle
        # sue parole di prima («Fatto! Inviato») se dietro non c'era niente (ai_router._registro_azioni).
        extra = {**(extra or {}), "azioni": esito["azioni"]}
    if esito.get("ricevute"):  # le prove delle azioni fatte, scritte dal codice: si vedono sotto la risposta
        extra = {**(extra or {}), "ricevute": esito["ricevute"]}
    if esito.get("tappe"):  # un lavoro lungo fermato a meta': «continua» riparte da qui (tappe.py)
        extra = {**(extra or {}), "tappe": esito["tappe"]}
    await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant", reply, durata, extra)
    # Solo adesso che e' salvata: chi chiede in questo momento se Jack risponde ancora (un telefono riaperto a meta' lavoro) rilegge la chat,
    # e la risposta deve esserci gia'. Tolto prima, una volta ogni tanto non compariva finche' non si riapriva la chat.
    _IN_CORSO.get(user, {}).pop(conv_id, None)
    _TESTI_IN_CORSO.pop((user, conv_id), None)
    ai_router._EVENTI.set(None)  # da qui in poi (titolo, ecc.) niente streaming verso l'utente
    registro_ai.chiudi(misura)
    diretta.fine(user, conv_id)  # salvata: gli altri dispositivi la mostrano subito, senza aspettare il titolo
    if not (conv_protetta or ctx.get("vocale") or dopo.get("solo_riserve")):
        rilettura.parti(user, conv_id, len(tutti) + 1, reply, esito.get("rileggi"), esito.get("bozze") or "")  # mentre l'utente legge: se c'e' un errore si corregge

    risposta = {"reply": reply, "conversation_id": conv_id}
    if esito.get("ricevute"):
        risposta["ricevute"] = esito["ricevute"]
    # Come Claude: «stai finendo i crediti», «a questo ritmo finiscono giovedi'», «la chat e' lunga». Una volta sola.
    try:
        # Tutta la chat, non solo quello che Jack rilegge: l'avviso dice che e' lunga e che Jack la riassume.
        caratteri_prima = sum(len(m["content"]) if isinstance(m.get("content"), str) else 500 for m in tutti)
        caratteri_dopo = caratteri_prima + len(messaggio_utente_salvato) + len(reply or "")
        avvisi = await asyncio.to_thread(crediti.avvisi, user, len(tutti), caratteri_prima, caratteri_dopo)
        if avvisi:
            risposta["avvisi"] = avvisi
    except Exception as exc:  # noqa: BLE001 - un avviso mancato non deve mai rovinare una risposta
        print(f"[crediti] avvisi non calcolati: {exc!r}", file=sys.stderr)

    titolo_aggiornato = None
    scambio = [{"role": "user", "content": messaggio_utente_salvato}, {"role": "assistant", "content": reply}]
    if nome_chat and nome_chat["nome"]:
        titolo_aggiornato, risposta["titolo_chiesto"] = nome_chat["nome"], True
    if riassunto_chat.serve([*tutti, *scambio]):  # chat diventata lunga: il riassunto si rifa' dopo, senza far aspettare
        background_tasks.add_task(riassunto_chat.programma, conv_id, conv_protetta)
    # Il nome della chat segue tutta la conversazione, a ogni messaggio (titolo_chat.py), senza far aspettare: se e' lento arriva
    # dopo, e intanto puoi gia' scrivere senza che il messaggio finisca in coda.
    if privata is not None:   # il titolo non serve, e quello che si e' scritto torna al dispositivo: e' l'unico posto dove resta
        diretta.vista(user, conv_id)
        risposta["temporanea"] = temporanee.per_il_dispositivo(conv_id, len(tutti))
        return risposta
    lavoro_titolo = None if nome_chat and nome_chat["solo"] else asyncio.create_task(nomi.aggiorna(user, conv_id, [*tutti, *scambio], primo=e_primo_messaggio,
                                                             riservata=bool(esito.get("riservato")) or riassunto_chat.solo_a_chi_non_addestra([*tutti, *scambio], conv_protetta)))
    if lavoro_titolo:
        _LAVORI_IN_CORSO.add(lavoro_titolo)
        lavoro_titolo.add_done_callback(_LAVORI_IN_CORSO.discard)
    if lavoro_titolo and e_primo_messaggio and not titolo_aggiornato:
        # Al massimo mezzo secondo: prima fino a 2,5 s DOPO la risposta, col tasto ancora su Stop e il messaggio dopo
        # in fila (simulazione 21/12). Se il titolo arriva dopo, l'app ricarica l'elenco da sola (titolo_dopo).
        pronti, _ = await asyncio.wait({lavoro_titolo}, timeout=0.5)
        if pronti and not lavoro_titolo.exception():
            titolo_aggiornato = lavoro_titolo.result()
        else:
            risposta["titolo_dopo"] = True

    if titolo_aggiornato:
        risposta["title"] = titolo_aggiornato
    return risposta
