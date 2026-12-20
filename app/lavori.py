"""Lavori in sottofondo: Jack prende una richiesta lunga («fammi una ricerca completa su…»,
«confronta questi 5 prodotti…»), risponde subito «ci lavoro» e la porta avanti da solo,
mentre l'utente continua a chattare. Funziona come gli «aiutanti» di un assistente vero:

1. organizza il lavoro: se si divide in parti indipendenti, le spezza (al massimo MAX_PARTI);
2. le parti girano IN PARALLELO, ognuna con gli strumenti veri (ricerca web, lettura di più
   fonti, calcoli, meteo, prezzi...) e con molti piu' passaggi di una risposta normale;
3. un modello forte mette insieme i risultati e ricontrolla la risposta finale;
4. il risultato arriva nella chat da cui e' partito, con una notifica.

Vivono in memoria (sono task asyncio del server). Se il server si riavvia a meta' (un
aggiornamento su Render), allo spegnimento ogni lavoro in corso viene riprogrammato come
attivita' da rifare subito (vedi riprogramma_in_corso + promemoria): riparte da solo.
Se invece si ferma di colpo (memoria finita, un errore grave) lo spegnimento non avviene: per questo ogni lavoro
in corso e' segnato anche nel database (_lavori_aperti) e all'avvio quelli rimasti ripartono (riprendi_rimasti).
Finche' c'e' un lavoro in corso il server si tiene sveglio da se' (vedi main.py, _ciclo_sveglia).
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import re
import sys
import time
import uuid
from datetime import datetime, timedelta

from . import crediti, preferenze, promemoria, push, storage

MAX_PARTI = 4                # aiutanti in parallelo per un lavoro
MAX_ATTIVI_PER_UTENTE = 3    # lavori contemporanei per persona (le quote gratuite sono poche)
# Su Gratis un lavoro e' un aiutante solo, uno alla volta, e costa 5 crediti: prima 4 parti x 25 giri facevano
# piu' di 100 chiamate per 1 credito, consumando le quote gratuite di tutti.
MAX_ATTIVI_GRATIS = 1
COSTO_GRATIS = 5
DURATA_MASSIMA = 2 * 3600    # oltre, si chiude con quello che c'e'
DURATA_PARTE = 25 * 60       # una singola parte non puo' bloccare tutto il lavoro
TIENI_FINITI = 24 * 3600     # quanto restano visibili nell'elenco quelli finiti
MAX_PASSI = 40               # righe di avanzamento tenute per lavoro
PREFISSO_RIPRESA = "[lavoro:"  # promemoria «da fare» che fa ripartire un lavoro interrotto
APERTI = "_lavori_aperti"     # riga del database con i lavori in corso di tutti (per gli arresti improvvisi)

_LAVORI: dict[str, dict] = {}
_TASK: dict[str, asyncio.Task] = {}


def _adesso() -> float:
    return time.time()


def _pulisci_vecchi() -> None:
    limite = _adesso() - TIENI_FINITI
    for lid in [k for k, v in _LAVORI.items() if v["stato"] not in ("in_corso",) and (v.get("finito") or 0) < limite]:
        _LAVORI.pop(lid, None)


def _pubblico(lav: dict) -> dict:
    """Quello che vede l'interfaccia (niente richiesta intera: puo' essere lunga)."""
    return {
        "id": lav["id"], "titolo": lav["titolo"], "stato": lav["stato"], "conv_id": lav["conv_id"],
        "parti": [{"titolo": p["titolo"], "stato": p["stato"]} for p in lav["parti"]],
        "passi": lav["passi"][-8:], "inizio": lav["inizio"], "finito": lav.get("finito"),
        "anteprima": lav.get("anteprima", ""),
    }


def attivi_totali() -> int:
    return sum(1 for v in _LAVORI.values() if v["stato"] == "in_corso")


def elenco(username: str) -> list[dict]:
    _pulisci_vecchi()
    propri = [v for v in _LAVORI.values() if v["username"] == username]
    propri.sort(key=lambda v: (v["stato"] != "in_corso", -v["inizio"]))
    return [_pubblico(v) for v in propri]


def descrivi_per_jack(username: str) -> str:
    """Per lo strumento «lavori_in_sottofondo»: a che punto sono, in parole."""
    righe = []
    for v in elenco(username):
        durata = int(((v.get("finito") or _adesso()) - v["inizio"]) // 60)
        parti = ", ".join(f"{p['titolo']} ({_STATI.get(p['stato'], p['stato'])})" for p in v["parti"])
        righe.append(f"- [{v['id']}] {v['titolo']}: {_STATI.get(v['stato'], v['stato'])}, da {durata} min"
                     + (f". Parti: {parti}" if parti else "")
                     + (f". Ultimo passo: {v['passi'][-1]}" if v["passi"] else ""))
    return "\n".join(righe) or "Nessun lavoro in sottofondo, ne' in corso ne' finito nelle ultime 24 ore."


_STATI = {"in_corso": "in corso", "fatto": "finito", "fallito": "non riuscito", "fermato": "fermato",
          "attesa": "in attesa", "interrotto": "interrotto"}


def _segna(lav: dict, testo: str) -> None:
    testo = " ".join(str(testo).split())[:140]
    if testo and (not lav["passi"] or lav["passi"][-1] != testo):
        lav["passi"].append(testo)
        del lav["passi"][:-MAX_PASSI]


def e_gratis(username: str) -> bool:
    """Il piano di chi sta usando Jack, gia' letto all'inizio della risposta (niente letture in piu')."""
    chi = crediti._UTENTE.get()
    if chi and chi.get("username") == username:
        return chi.get("piano") == "gratis"
    from . import piani
    return piani.piano_di(username) == "gratis"


def avvia(username: str, richiesta: str, conv_id: str, titolo: str = "", gratis: bool = False) -> dict:
    """Fa partire un lavoro. Ritorna il lavoro (pubblico) o solleva ValueError con il motivo."""
    richiesta = (richiesta or "").strip()
    if not richiesta:
        raise ValueError("manca la richiesta da portare avanti")
    if not conv_id:
        raise ValueError("serve una chat in cui lasciare il risultato")
    _pulisci_vecchi()
    massimo = MAX_ATTIVI_GRATIS if gratis else MAX_ATTIVI_PER_UTENTE
    if sum(1 for v in _LAVORI.values() if v["username"] == username and v["stato"] == "in_corso") >= massimo:
        raise ValueError("c'e' gia' un lavoro in corso: sul piano Gratis se ne fa uno alla volta" if gratis else
                         f"ci sono gia' {MAX_ATTIVI_PER_UTENTE} lavori in corso: aspetta che uno finisca o fermane uno")
    titolo = " ".join((titolo or richiesta).split())[:70]
    lav = {
        "id": uuid.uuid4().hex[:8], "username": username, "richiesta": richiesta[:6000], "titolo": titolo,
        "conv_id": conv_id, "stato": "in_corso", "parti": [], "passi": [], "inizio": _adesso(),
        "max_parti": 1 if gratis else MAX_PARTI,
    }
    _LAVORI[lav["id"]] = lav
    task = asyncio.get_running_loop().create_task(_esegui(lav))
    _TASK[lav["id"]] = task
    task.add_done_callback(lambda _t, lid=lav["id"]: _TASK.pop(lid, None))
    return _pubblico(lav)


def ferma(username: str, lid: str) -> bool:
    lav = _LAVORI.get((lid or "").strip())
    if not lav or lav["username"] != username or lav["stato"] != "in_corso":
        return False
    lav["stato"] = "fermato"
    lav["finito"] = _adesso()
    task = _TASK.get(lav["id"])
    if task:
        task.cancel()
    with contextlib.suppress(Exception):
        storage.salva_messaggio(lav["conv_id"], "assistant", f"⏹ Ho fermato il lavoro «{lav['titolo']}», come mi hai chiesto.")
    return True


def _tra_poco() -> str:
    return (datetime.now(promemoria.FUSO) + timedelta(minutes=1)).replace(tzinfo=None).isoformat(timespec="seconds")


def _segna_aperto(lav: dict) -> None:
    def fai(d: dict) -> None:
        voci = dict(d.get("_voci") or {})
        voci[lav["id"]] = {"username": lav["username"], "conv_id": lav["conv_id"], "richiesta": lav["richiesta"],
                           "inizio": time.time()}
        d["_voci"] = voci
    preferenze.aggiorna_interni(APERTI, fai)


def _togli_aperti(ids: list[str]) -> None:
    def fai(d: dict) -> None:
        d["_voci"] = {k: v for k, v in (d.get("_voci") or {}).items() if k not in ids}
    if ids:
        preferenze.aggiorna_interni(APERTI, fai)


def riprendi_rimasti() -> int:
    """All'avvio: i lavori rimasti segnati come aperti (il server si e' fermato di colpo, senza riprogrammarli)
    diventano attivita' da rifare tra un minuto, come allo spegnimento normale."""
    voci = preferenze.interni(APERTI).get("_voci") or {}
    if not voci:
        return 0
    _togli_aperti(list(voci))
    quanti = 0
    for v in voci.values():
        if time.time() - float(v.get("inizio") or 0) > DURATA_MASSIMA + 3600:
            continue  # troppo vecchio: chi l'aveva chiesto non se lo aspetta piu'
        try:
            promemoria.crea(v["username"], f"{PREFISSO_RIPRESA}{v['conv_id']}] {v['richiesta']}"[:promemoria.MAX_TESTO],
                            _tra_poco(), esegui=True)
            quanti += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] non riesco a riprendere un lavoro rimasto: {exc!r}", file=sys.stderr)
    return quanti


def riprogramma_in_corso() -> int:
    """Allo spegnimento del server: ogni lavoro a meta' diventa un'attivita' da rifare tra un
    minuto (i promemoria stanno nel database, sopravvivono al riavvio)."""
    quanti = 0
    tra_poco = _tra_poco()
    fatti = []
    for lav in list(_LAVORI.values()):
        if lav["stato"] != "in_corso":
            continue
        testo = f"{PREFISSO_RIPRESA}{lav['conv_id']}] {lav['richiesta']}"[:promemoria.MAX_TESTO]
        try:
            promemoria.crea(lav["username"], testo, tra_poco, esegui=True)
            lav["stato"] = "interrotto"
            fatti.append(lav["id"])
            quanti += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] non riesco a riprogrammare {lav['id']}: {exc!r}", file=sys.stderr)
    with contextlib.suppress(Exception):
        _togli_aperti(fatti)  # gia' riprogrammati: all'avvio non devono ripartire due volte
    return quanti


def da_riprendere(richiesta: str) -> tuple[str, str] | None:
    """Se un'attivita' programmata e' un lavoro interrotto: (conv_id, richiesta)."""
    m = re.match(re.escape(PREFISSO_RIPRESA) + r"([^\]]+)\]\s*(.*)", richiesta or "", re.DOTALL)
    return (m.group(1), m.group(2)) if m else None


# ---------------------------------------------------------------- esecuzione

PROMPT_PIANO = """Sei l'organizzatore dei lavori lunghi di Jack. Ti arriva una richiesta dell'utente da portare
avanti in sottofondo. Decidi se conviene dividerla in parti INDIPENDENTI da fare in parallelo (ognuna
la fa un aiutante diverso, che non vede le altre). Dividi solo se le parti sono davvero separabili
(es. un prodotto/argomento/fonte per parte); altrimenti una parte sola con la richiesta intera.
Massimo {max} parti. Ogni compito deve essere completo e capibile da solo (ripeti il contesto che serve).
Rispondi SOLO con JSON, senza altro testo:
{{"titolo": "titolo breve del lavoro", "parti": [{{"titolo": "2-5 parole", "compito": "istruzioni complete"}}]}}"""

PROMPT_PARTE = """Stai facendo un lavoro in sottofondo per l'utente: nessuno ti aspetta, quindi prenditi i
passaggi che servono e fallo bene. Usa davvero gli strumenti (ricerca web, lettura di piu' fonti,
calcoli...) invece di andare a memoria per fatti, numeri e cose recenti; quando trovi dati, indica la
fonte. Non chiedere conferme e non fare domande: decidi tu in modo ragionevole e dillo.
{contesto}COMPITO:
{compito}"""

PROMPT_SINTESI = """Hai portato avanti in sottofondo questa richiesta dell'utente:
«{richiesta}»

Diversi aiutanti hanno fatto una parte ciascuno. Ecco i loro risultati:

{risultati}

Scrivi ora la risposta finale completa per l'utente, in italiano: unisci tutto in modo ordinato,
togli le ripetizioni, segnala se due parti si contraddicono, tieni fonti e numeri. Non parlare degli
«aiutanti» o delle «parti»: rispondi come se avessi fatto tutto tu. Se qualche parte non e' riuscita,
dillo chiaramente in una riga."""

PROMPT_VERIFICA = """Ricontrolla questa risposta a un lavoro richiesto dall'utente prima di consegnarla.
Richiesta: «{richiesta}»

Risposta:
{risposta}

Risponde davvero a TUTTO quello che e' stato chiesto? Ci sono errori evidenti, calcoli sbagliati,
contraddizioni? Se e' tutto a posto rispondi solo OK. Altrimenti riscrivi la risposta intera corretta
(senza commenti sul controllo)."""


def _json_dal_testo(testo: str) -> dict | None:
    m = re.search(r"\{.*\}", testo or "", re.DOTALL)
    if not m:
        return None
    try:
        dati = json.loads(m.group(0))
        return dati if isinstance(dati, dict) else None
    except json.JSONDecodeError:
        return None


async def _testo(messages: list[dict]) -> str:
    from . import ai_router, provider_ai

    # Piano, sintesi e verifica di un lavoro lungo: nessuno aspetta, quindi il modello grande che ci pensa a fondo.
    ai_router._PENSIERO.set("alto")
    data = await ai_router._chiama_con_riserve(messages, ai_router.MODELLO_FORTE, None)
    return provider_ai.testo_risposta(data).strip()


async def _organizza(lav: dict) -> list[dict]:
    _segna(lav, "Organizzo il lavoro")
    try:
        testo = await asyncio.wait_for(_testo([
            {"role": "system", "content": PROMPT_PIANO.format(max=lav.get("max_parti", MAX_PARTI))},
            {"role": "user", "content": lav["richiesta"]},
        ]), 60)
        dati = _json_dal_testo(testo) or {}
    except Exception:  # noqa: BLE001 - senza piano si fa tutto in una parte
        dati = {}
    parti = []
    for p in (dati.get("parti") or [])[:lav.get("max_parti", MAX_PARTI)]:
        if isinstance(p, dict) and str(p.get("compito", "")).strip():
            parti.append({"titolo": " ".join(str(p.get("titolo") or "Parte").split())[:40],
                          "compito": str(p["compito"]).strip()[:4000], "stato": "attesa"})
    if not parti:
        parti = [{"titolo": "Tutto il lavoro", "compito": lav["richiesta"], "stato": "attesa"}]
    if str(dati.get("titolo", "")).strip() and lav["titolo"] == " ".join(lav["richiesta"].split())[:70]:
        lav["titolo"] = " ".join(str(dati["titolo"]).split())[:70]
    return parti


async def _esegui_parte(lav: dict, parte: dict, sola: bool) -> str:
    from . import ai_router

    parte["stato"] = "in_corso"
    etichetta = "" if sola else f"{parte['titolo']}: "

    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "stato" and dato:
            _segna(lav, etichetta + str(dato).rstrip("…."))

    ai_router._EVENTI.set(evento)  # vale solo dentro questo task
    ai_router._IN_LAVORO.set(True)
    crediti.TIPO.set("lavoro")  # i crediti di Claude qui vanno sotto «Lavori in sottofondo»
    contesto = "" if sola else f"Fa parte di un lavoro piu' grande: «{lav['richiesta'][:1500]}»\n\n"
    try:
        esito = await asyncio.wait_for(ai_router.chat_completion(
            [], PROMPT_PARTE.format(contesto=contesto, compito=parte["compito"]),
            username=lav["username"], conv_id_corrente=lav["conv_id"],
        ), DURATA_PARTE)
        parte["stato"] = "fatto"
        return esito.get("reply") or ""
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001 - una parte andata male non ferma le altre
        parte["stato"] = "fallito"
        _segna(lav, f"{etichetta}non riuscita ({str(exc)[:80]})")
        return ""


async def _esegui(lav: dict) -> None:
    from . import ai_router

    # Il task nasce dentro la richiesta di chat che l'ha avviato e ne copia il contesto: senza
    # questo, il piano e la sintesi del lavoro comparirebbero «in diretta» in quella chat.
    ai_router._EVENTI.set(None)
    ai_router._SOLO_VELOCE.set(False)
    inizio = time.monotonic()
    with contextlib.suppress(Exception):
        await asyncio.to_thread(_segna_aperto, lav)
    try:
        await asyncio.wait_for(_lavora(lav), DURATA_MASSIMA)
        lav["stato"] = "fatto"
        titolo_push = f"Ho finito: {lav['titolo']}"
    except asyncio.CancelledError:
        if lav["stato"] == "in_corso":  # spegnimento del server, non uno «Ferma»
            lav["stato"] = "interrotto"
        raise
    except Exception as exc:  # noqa: BLE001
        lav["stato"] = "fallito"
        _segna(lav, f"Non riuscito: {str(exc)[:100]}")
        with contextlib.suppress(Exception):
            await asyncio.to_thread(storage.salva_messaggio, lav["conv_id"], "assistant",
                                    f"Non sono riuscito a finire il lavoro «{lav['titolo']}»: {exc}. Se vuoi riprovo.")
        titolo_push = f"Non sono riuscito a finire: {lav['titolo']}"
    finally:
        lav.setdefault("finito", _adesso())
        print(f"[lavori] {lav['id']} {lav['stato']} in {int(time.monotonic() - inizio)}s", file=sys.stderr)
        if lav["stato"] != "interrotto":  # finito, fallito o fermato: non va ripreso
            with contextlib.suppress(Exception):
                await asyncio.to_thread(_togli_aperti, [lav["id"]])
    with contextlib.suppress(Exception):
        await asyncio.to_thread(push.manda, lav["username"], "Jack", titolo_push[:120], "/chat")


async def _lavora(lav: dict) -> None:
    parti = await _organizza(lav)
    lav["parti"] = parti
    if len(parti) > 1:
        _segna(lav, f"Divido il lavoro in {len(parti)} parti e le faccio insieme")
    sola = len(parti) == 1
    risultati = await asyncio.gather(*(_esegui_parte(lav, p, sola) for p in parti))
    if not any(r.strip() for r in risultati):
        raise RuntimeError("nessuna parte e' riuscita (i servizi AI potrebbero essere occupati)")

    if sola:
        risposta = risultati[0]
    else:
        _segna(lav, "Metto insieme i risultati")
        blocchi = "\n\n".join(
            f"### {p['titolo']}\n{r.strip()[:6000] or '(questa parte non e riuscita)'}" for p, r in zip(parti, risultati)
        )
        try:
            risposta = await asyncio.wait_for(_testo([{"role": "user", "content": PROMPT_SINTESI.format(
                richiesta=lav["richiesta"][:2000], risultati=blocchi)}]), 180)
        except Exception:  # noqa: BLE001 - meglio i risultati grezzi che niente
            risposta = ""
        risposta = risposta or blocchi

    _segna(lav, "Ricontrollo la risposta")
    with contextlib.suppress(Exception):
        controllo = await asyncio.wait_for(_testo([{"role": "user", "content": PROMPT_VERIFICA.format(
            richiesta=lav["richiesta"][:2000], risposta=risposta[:14000])}]), 120)
        if controllo and controllo.strip().upper().rstrip(".!") != "OK" and len(controllo) > len(risposta) * 0.6:
            risposta = controllo

    secondi = int(_adesso() - lav["inizio"])
    durata = f"{secondi} secondi" if secondi < 60 else f"{secondi // 60} min"
    testo = f"✅ **Lavoro finito: {lav['titolo']}** · fatto in sottofondo in {durata}\n\n{risposta.strip()}"
    lav["anteprima"] = " ".join(re.sub(r"[#*_`>|]+", " ", risposta).split())[:160]
    extra = {"passi": list(lav["passi"])}
    await asyncio.to_thread(storage.salva_messaggio, lav["conv_id"], "assistant", testo, None, extra)
