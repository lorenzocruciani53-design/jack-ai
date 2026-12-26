"""Voce (parla e trascrivi) e interprete."""
from __future__ import annotations

import asyncio
import os
import re
import time
from dataclasses import replace
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from . import argini, attachments, parole_sue, piani, preferenze, storage, voce
from .promemoria import FUSO
from .web_comune import _corpo_json, _require_user

router = APIRouter()


# --- Conversazione vocale ---

# Limite per persona sulla voce (frasi dette e frasi ascoltate): largo per una conversazione
# normale, ma un programma che chiede a raffica non consuma la quota gratuita di tutti.
_VOCE_USO: dict[tuple[str, str], list[float]] = {}
VOCE_MAX_AL_MINUTO = 60
_VOCE_TROPPO = "Stai usando la voce molto in fretta: aspetta qualche secondo e riprova."


def _voce_troppo(user: str, tipo: str) -> bool:
    """True se `user` ha gia' fatto troppe richieste di `tipo` nell'ultimo minuto."""
    adesso = time.monotonic()
    if len(_VOCE_USO) > 5000:  # chi non parla piu' da un minuto non serve ricordarlo: il registro non cresce all'infinito
        for chiave in [k for k, tempi in _VOCE_USO.items() if not tempi or adesso - tempi[-1] >= 60]:
            _VOCE_USO.pop(chiave, None)
    recenti = [t for t in _VOCE_USO.get((user, tipo), ()) if adesso - t < 60]
    troppe = len(recenti) >= VOCE_MAX_AL_MINUTO
    if not troppe:
        recenti.append(adesso)
    _VOCE_USO[(user, tipo)] = recenti
    return troppe


# --- Tetto del giorno per persona: caratteri letti ad alta voce e minuti di audio trascritti ---
# Leggere e trascrivere costano a ogni richiesta e non scalano crediti: senza un tetto una sola persona (anche col
# piano Gratis) potrebbe farne migliaia al giorno. Largo per chi ha un piano a pagamento, piu' basso per il Gratis.
# Il conto sta in memoria (nessuna lettura del database a ogni frase): il piano si rilegge ogni tanto e il conto si
# salva di rado accanto alle preferenze, cosi' un riavvio del server non lo azzera del tutto.
# «pagante» = qualunque piano sopra il Gratis (piani.piano_di: anche la prova e chi e' in un Team). Chi gestisce
# Jack non ha tetto. I numeri si cambiano qui: 20.000 caratteri sono circa 25 minuti di lettura, 150.000 circa
# tre ore (nessuno li raggiunge parlando, ma un programma che chiede a raffica si ferma li').
VOCE_CARATTERI_GIORNO = {"gratis": 20_000, "pagante": 150_000}
VOCE_MINUTI_GIORNO = {"gratis": 20, "pagante": 300}
_VOCE_FINITA = "Per oggi Jack ha letto ad alta voce il massimo del tuo piano: la voce riprende domani. Intanto puoi continuare a scrivere."
_ASCOLTO_FINITO = "Per oggi Jack ha ascoltato il massimo del tuo piano: il microfono riprende domani. Intanto puoi continuare a scrivere."
_PIANO_VALE = 15 * 60          # ogni quanto si ricontrolla il piano (secondi)
_PIANO_AL_TETTO = 60           # per chi e' arrivato al tetto: forse ha appena preso un piano, si ricontrolla prima
_SALVA_OGNI_CARATTERI = 5000   # il conto si salva solo dopo tanto uso in piu'...
_SALVA_OGNI_SECONDI = 300      # ...di lettura o di ascolto
_VOCE_GIORNO: dict[str, dict] = {}
_SALVATAGGI: set = set()


def _oggi_voce() -> str:
    return datetime.now(FUSO).date().isoformat()


def _livello_voce(user: str) -> str:
    """«libero» (chi gestisce Jack, Jack personale), «pagante» o «gratis». Legge il database: mai nel ciclo principale."""
    if os.environ.get("JACK_PERSONALE") == "1" or piani.amministratore(user):
        return "libero"
    return "gratis" if piani.piano_di(user) == "gratis" else "pagante"


def _carica_uso_voce(user: str, vecchio: dict | None) -> dict:
    """Il conto di oggi: quello in memoria, o al primo uso quello salvato; col piano appena riletto."""
    oggi = _oggi_voce()
    try:
        livello = _livello_voce(user)
    except Exception:  # noqa: BLE001 - database irraggiungibile: prudenti, come un Gratis
        livello = (vecchio or {}).get("livello", "gratis")
    if vecchio and vecchio.get("giorno") == oggi:
        return {**vecchio, "livello": livello, "letto": time.monotonic()}
    caratteri = secondi = 0
    if vecchio is None:  # primo uso da quando il server e' partito: si riprende il conto salvato oggi
        try:
            salvato = preferenze.interni(user).get("_uso_voce") or {}
            if salvato.get("giorno") == oggi:
                caratteri, secondi = int(salvato.get("caratteri") or 0), float(salvato.get("secondi") or 0)
        except Exception:  # noqa: BLE001
            pass
    return {"giorno": oggi, "caratteri": caratteri, "secondi": secondi, "livello": livello, "letto": time.monotonic(),
            "salvati": (caratteri, secondi)}


async def _uso_voce(user: str, vale: float = _PIANO_VALE) -> dict:
    """Il conto di oggi di `user`. Di solito e' gia' in memoria: il database si legge solo al primo uso del giorno e,
    ogni tanto (dopo `vale` secondi), per ricontrollare il piano."""
    uso = _VOCE_GIORNO.get(user)
    oggi = _oggi_voce()
    if uso is None or uso.get("giorno") != oggi or time.monotonic() - uso.get("letto", 0) > vale:
        if uso is not None and uso.get("giorno") == oggi:
            # Le frasi che arrivano intanto usano il conto com'e': il piano lo ricontrolla una richiesta sola.
            uso["letto"] = time.monotonic()
        if len(_VOCE_GIORNO) > 5000:  # via i conti dei giorni passati
            for chiave in [k for k, v in _VOCE_GIORNO.items() if v.get("giorno") != oggi]:
                _VOCE_GIORNO.pop(chiave, None)
        nuovo = await asyncio.to_thread(_carica_uso_voce, user, uso)
        adesso = _VOCE_GIORNO.get(user)
        if adesso is not None and adesso.get("giorno") == nuovo["giorno"]:
            # Intanto e' arrivata un'altra frase: il conto in memoria e' il piu' aggiornato.
            adesso.update(livello=nuovo["livello"], letto=nuovo["letto"])
            return adesso
        uso = _VOCE_GIORNO[user] = nuovo
    return uso


def _salva_uso_voce(user: str, uso: dict) -> None:
    """Ogni tanto (non a ogni frase) il conto finisce accanto alle preferenze, in sottofondo."""
    caratteri, secondi = uso.get("salvati", (0, 0))
    if uso["caratteri"] - caratteri < _SALVA_OGNI_CARATTERI and uso["secondi"] - secondi < _SALVA_OGNI_SECONDI:
        return
    uso["salvati"] = (uso["caratteri"], uso["secondi"])
    foto = {"giorno": uso["giorno"], "caratteri": uso["caratteri"], "secondi": round(uso["secondi"])}

    async def salva() -> None:
        try:
            await asyncio.to_thread(preferenze.aggiorna_interni, user, lambda d: d.__setitem__("_uso_voce", foto))
        except Exception:  # noqa: BLE001 - il conto resta in memoria: si riprova al prossimo salvataggio
            pass

    lavoro = asyncio.create_task(salva())
    _SALVATAGGI.add(lavoro)
    lavoro.add_done_callback(_SALVATAGGI.discard)


async def _finito(user: str, campo: str, tetti: dict, per: int, quanto: float) -> bool:
    """Aggiunge `quanto` al conto di oggi; True, senza contare, se il tetto del piano di `user` era gia' raggiunto."""
    uso = await _uso_voce(user)
    tetto = tetti.get(uso["livello"])
    if tetto is not None and uso[campo] >= tetto * per:
        # Prima di dire di no si ricontrolla il piano, al massimo una volta al minuto: chi e' arrivato al tetto e
        # ha appena preso un piano non deve aspettare un quarto d'ora per sentire di nuovo Jack.
        uso = await _uso_voce(user, _PIANO_AL_TETTO)
        tetto = tetti.get(uso["livello"])
        if tetto is not None and uso[campo] >= tetto * per:
            return True
    uso[campo] += max(0, quanto)
    _salva_uso_voce(user, uso)
    return False


async def _voce_finita(user: str, caratteri: int) -> bool:
    """Conta i caratteri da leggere; True se col piano di `user` per oggi la lettura ad alta voce e' finita."""
    return await _finito(user, "caratteri", VOCE_CARATTERI_GIORNO, 1, caratteri)


def _secondi_audio(dati: bytes, nome: str) -> float:
    """Quanto dura, piu' o meno, un audio: dal peso (la durata vera si saprebbe solo aprendolo)."""
    if dati[:4] == b"RIFF" and len(dati) > 44:
        # Dai numeri che usa davvero chi apre il file (frequenza x canali x bit): il campo «byte al secondo» da solo
        # lo scrive a piacere chi manda il file, e un audio lungo sarebbe passato per cortissimo, fuori dal tetto.
        canali, frequenza, bit = (int.from_bytes(dati[a:b], "little") for a, b in ((22, 24), (24, 28), (34, 36)))
        al_secondo = frequenza * canali * bit // 8 or int.from_bytes(dati[28:32], "little")
        if al_secondo > 0:
            return (len(dati) - 44) / al_secondo
    # Voce registrata dal browser: webm/ogg circa 6 KB al secondo, mp4/m4a (iPhone) circa 16 KB al secondo.
    # Si guarda com'e' fatto il file; il nome (che sceglie chi lo manda) solo se non si capisce.
    if dati[:4] in (b"\x1a\x45\xdf\xa3", b"OggS"):
        return len(dati) / 6000
    if dati[4:8] == b"ftyp" or dati[:3] == b"ID3":
        return len(dati) / 16000
    estensione = (nome or "").lower().rsplit(".", 1)[-1]
    return len(dati) / (16000 if estensione in ("mp4", "m4a", "aac", "mp3") else 6000)


async def _ascolto_finito(user: str, secondi: float) -> bool:
    """Conta l'audio da trascrivere; True se col piano di `user` per oggi l'ascolto e' finito."""
    return await _finito(user, "secondi", VOCE_MINUTI_GIORNO, 60, secondi)


def _rendi_voce(user: str, caratteri: int = 0, secondi: float = 0.0) -> None:
    """Niente audio (servizio fermo, niente da leggere): quello che si era contato torna indietro, cosi' i
    tentativi andati a vuoto non consumano il tetto del giorno."""
    uso = _VOCE_GIORNO.get(user)
    if uso:
        uso["caratteri"] = max(0, uso["caratteri"] - max(0, caratteri))
        uso["secondi"] = max(0.0, uso["secondi"] - max(0.0, secondi))


@router.get("/api/voce/voci")
def api_voci(request: Request):
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    # «riserva»: adesso le 8 voci naturali non possono parlare (manca la chiave o il servizio e' fermo per un bel
    # po') e si sente la voce di riserva: cosi' l'app lo puo' dire, invece di cambiare voce in silenzio.
    return {"voci": voce.VOCI, "riserva": not voce.naturali_disponibili()}


# --- Interprete a tavola (app/interprete.py, static/interprete.js): traduce e lo dice nella lingua dell'altro ---
@router.get("/api/interprete/lingue")
async def api_interprete_lingue(request: Request):
    from . import interprete
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"lingue": interprete.elenco()}


@router.post("/api/interprete/traduci")
async def api_interprete_traduci(request: Request):
    from . import interprete
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if not interprete.conta(user):
        return JSONResponse({"error": "Per oggi l'interprete ha tradotto tantissimo: riprende domani."}, status_code=429)
    try:
        tradotto = await interprete.traduci(str(body.get("testo") or ""), str(body.get("da") or ""), str(body.get("a") or ""))
    except interprete.ErroreInterprete as exc:
        return JSONResponse({"error": str(exc)}, status_code=400 if "Lingua" in str(exc) or "sentito" in str(exc) else 503)
    return {"traduzione": tradotto}


@router.post("/api/interprete/parla")
async def api_interprete_parla(request: Request):
    from . import interprete
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "parla"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    # interprete.parla dice al massimo MASSIMO_TESTO * 3 caratteri: si contano quelli.
    da_dire = min(len(str(body.get("testo") or "").strip()), interprete.MASSIMO_TESTO * 3)
    if await _voce_finita(user, da_dire):
        return JSONResponse({"error": _VOCE_FINITA, "limite": "giorno"}, status_code=429)
    try:
        audio = await interprete.parla(str(body.get("testo") or ""), str(body.get("lingua") or ""))
    except interprete.ErroreInterprete as exc:
        _rendi_voce(user, caratteri=da_dire)
        return JSONResponse({"error": str(exc)}, status_code=503)
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@router.post("/api/voce/parla")
async def api_voce_parla(request: Request):
    """Mp3 con la voce scelta dall'utente (o quella indicata, per l'anteprima)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "parla"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    testo = str(body.get("testo") or "")[:6000]
    # Si conta quello che viene letto davvero: senza codice, link e simboli, al massimo 4000 caratteri.
    da_leggere = len(voce.testo_parlabile(testo))
    if await _voce_finita(user, da_leggere):
        return JSONResponse({"error": _VOCE_FINITA, "limite": "giorno"}, status_code=429)
    # La voce arriva dall'app: leggere le preferenze a ogni frase rallentava. Il ritmo e' sempre
    # quello naturale (la scelta della velocita' non c'e' piu').
    prefs = {} if body.get("voce") else await asyncio.to_thread(preferenze.ottieni, user)
    try:
        audio = await voce.parla(testo, str(body.get("voce") or prefs.get("voce") or voce.VOCE_PREDEFINITA))
    except voce.VoceError as exc:
        _rendi_voce(user, caratteri=da_leggere)
        return JSONResponse({"error": str(exc)}, status_code=503)
    intestazioni = {"Cache-Control": "no-store"}
    if voce.di_riserva(audio):
        # La voce scelta non poteva parlare e ha parlato quella di riserva: l'app lo legge da qui e lo puo' dire.
        intestazioni["X-Jack-Voce"] = "riserva"
    return Response(audio, media_type=voce.tipo_audio(audio), headers=intestazioni)


_RICHIAMI: dict[str, tuple[str, int]] = {}
AUDIO_MAX_BYTE = 15 * 1024 * 1024  # una frase dettata pesa molto meno
MAX_RICHIAMI_GIORNO = 400
RICHIAMO_SECONDI_LIBERI = 8  # stimati dal peso: una frase vera di tre secondi ci sta sempre, con ogni browser


@router.post("/api/voce/trascrivi")
async def api_voce_trascrivi(request: Request, sfondo: BackgroundTasks, audio: UploadFile = File(...),
                             lingua: str = Form("auto"), richiamo: str = Form(""), contesto: str = Form("")):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "trascrivi"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    # Il peso si guarda prima di leggere: un file enorme non finisce tutto in memoria per poi essere rifiutato.
    if (audio.size or 0) > AUDIO_MAX_BYTE:
        return JSONResponse({"error": "Audio vuoto o troppo lungo."}, status_code=400)
    posto = argini.carico(audio.size or 0, user)  # si libera da solo alla fine
    if posto is None:
        return JSONResponse({"error": argini.TROPPI_FILE}, status_code=503)
    dati = await audio.read(AUDIO_MAX_BYTE + 1)  # mai piu' del tetto (+1 per sapere se lo supera)
    if not dati or len(dati) > AUDIO_MAX_BYTE:
        return JSONResponse({"error": "Audio vuoto o troppo lungo."}, status_code=400)
    secondi = _secondi_audio(dati, audio.filename or "")
    if richiamo:
        # «Ehi Jack» senza il riconoscimento del browser: frasi brevi, e non troppe al giorno
        # (il servizio gratuito di trascrizione e' lo stesso di tutto il resto).
        if len(dati) > 300 * 1024:
            return JSONResponse({"error": "Frase troppo lunga."}, status_code=400)
        oggi = datetime.now(timezone.utc).date().isoformat()
        if len(_RICHIAMI) > 5000:  # via i conti dei giorni passati
            for chiave in [k for k, v in _RICHIAMI.items() if v[0] != oggi]:
                _RICHIAMI.pop(chiave, None)
        giorno, n = _RICHIAMI.get(user, (oggi, 0))
        n = n + 1 if giorno == oggi else 1
        _RICHIAMI[user] = (oggi, n)
        if n > MAX_RICHIAMI_GIORNO:
            return JSONResponse({"error": "«Ehi Jack» ha ascoltato abbastanza per oggi: tocca il pulsante della voce."}, status_code=429)
        # Una frase di richiamo vera dura meno di tre secondi e ha gia' il suo tetto qui sopra: sul conto dei minuti
        # va solo quello che avanza (chi manda audio lunghi dicendo che sono «Ehi Jack» non salta il tetto).
        secondi = max(0.0, secondi - RICHIAMO_SECONDI_LIBERI)
    if (secondi > 0 or not richiamo) and await _ascolto_finito(user, secondi):
        return JSONResponse({"error": _ASCOLTO_FINITO, "limite": "giorno"}, status_code=429)
    try:
        lingua = lingua if re.fullmatch(r"[a-z]{2}", lingua or "") else "auto"  # l'interprete usa anche altre lingue
        # I nomi che questa persona usa e le ultime parole della conversazione: si scrivono giusti. Per «Ehi Jack» non servono.
        aiuto = attachments.SENZA_AIUTO if richiamo else replace(await parole_sue.di(user), contesto=re.sub(r"\s+", " ", contesto[-300:]).strip())
        testo = await voce.trascrivi(dati, audio.filename or "voce.webm", lingua, **({} if aiuto == attachments.SENZA_AIUTO else {"aiuto": aiuto}))
    except (voce.VoceError, attachments.AttachmentError) as exc:
        _rendi_voce(user, secondi=secondi)
        return JSONResponse({"error": str(exc)}, status_code=503)
    except Exception as exc:  # noqa: BLE001 - un imprevisto: mai un errore muto, e i secondi tornano a chi parlava
        print(f"[voce] trascrizione interrotta da un imprevisto: {type(exc).__name__}: {str(exc)[:200]}")
        _rendi_voce(user, secondi=secondi)
        return JSONResponse({"error": "Non sono riuscito a capire: riprova tra un attimo."}, status_code=503)
    if testo and not richiamo:
        # Tra poco Jack rispondera' a voce: la connessione con le voci si apre adesso, non alla prima frase.
        sfondo.add_task(voce.scalda)
    return {"testo": testo}


# --- «Jack ti chiama»: la notifica-chiamata che si tocca, e Jack dice il messaggio a voce ---
@router.post("/api/chiamata/verifica")
async def api_chiamata_verifica(request: Request):
    """La pagina (static/quotidiano.js) lo chiede prima di mostrare e dire a voce il testo arrivato con
    /chat?chiamata=...: quell'indirizzo lo puo' costruire chiunque, e il testo vale solo se e' di una chiamata
    che questa persona ha chiesto davvero (app/quotidiano.py, chiamata_vera). Senza questa risposta, toccando la
    notifica con Jack chiuso, Jack diceva solo il saluto."""
    from . import quotidiano
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "chiamata"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    codice = str(body.get("codice") or "")
    if codice:
        # /chat?chiamata=<codice>: il testo non viaggia nell'indirizzo, lo si chiede qui (solo le tue chiamate).
        if not _CODICE_CHIAMATA.fullmatch(codice):
            return {"vera": False}
        testo = await asyncio.to_thread(_testo_chiamata, user, codice.lower())
        return {"vera": True, "testo": testo} if testo else {"vera": False}
    vera = await asyncio.to_thread(quotidiano.chiamata_vera, user, str(body.get("testo") or "")[:1000])
    return {"vera": bool(vera)}


# Il codice di una chiamata e' l'id del suo promemoria (un uuid).
_CODICE_CHIAMATA = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _testo_chiamata(username: str, codice: str) -> str:
    """Il testo (al massimo 200 simboli, come li porta la pagina) della chiamata `codice` di questa persona, anche
    gia' suonata; "" se il codice non e' di una sua chiamata."""
    from . import quotidiano
    return (quotidiano.testo_chiamata(username, codice) or "").strip()[:200]


def _chat_della_chiamata(username: str, testo: str) -> str:
    """Una chat nuova per la chiamata, con dentro la frase che Jack ha detto rispondendo (cosi' sa di cosa state
    parlando). Le chat di chiamate rimaste (app chiusa durante una chiamata) si eliminano qui."""
    from . import quotidiano
    for c in storage.elenca_conversazioni(username):
        if c.get("title") == quotidiano.TITOLO_CHIAMATA:
            storage.elimina_conversazione(username, c["id"])
    conv = storage.crea_conversazione(username, None)
    storage.rinomina_conversazione(username, conv["id"], quotidiano.TITOLO_CHIAMATA)
    detto = f"Ciao, sono Jack. {testo}" if testo else "Ciao, sono Jack. Dimmi pure."
    storage.salva_messaggio(conv["id"], "assistant", detto)
    return conv["id"]


@router.post("/api/chiamata/conversazione")
async def api_chiamata_conversazione(request: Request):
    """«Rispondi»: la chiamata ha una chat sua, temporanea. Non compare nell'elenco (rotte_conversazioni) e la pagina
    la elimina riattaccando (DELETE /api/conversations/<id>): le chiamate non restano nelle chat. Il messaggio
    della chiamata lo prende il server dal suo promemoria (codice) o lo verifica (testo): la pagina non puo' far
    dire a Jack quello che vuole."""
    from . import quotidiano
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "chiamata"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    codice = str(body.get("codice") or "").lower()
    testo = ""
    if codice and _CODICE_CHIAMATA.fullmatch(codice):
        testo = await asyncio.to_thread(_testo_chiamata, user, codice)
    elif body.get("testo"):
        scritto = str(body.get("testo"))[:1000]
        if await asyncio.to_thread(quotidiano.chiamata_vera, user, scritto):
            testo = " ".join(scritto.split())[:200]
    conv_id = await asyncio.to_thread(_chat_della_chiamata, user, testo)
    return {"id": conv_id}
