"""Claude (Anthropic) come «cervello forte» di Jack, con l'SDK ufficiale `anthropic`.

Si accende SOLO se e' impostata ANTHROPIC_API_KEY (a pagamento): senza, Jack resta com'e', con i
modelli gratuiti. Non si usa su ogni messaggio ma dove fa la differenza (vedi ai_router): domande
difficili, lavori in sottofondo e quando un problema resiste ai modelli gratuiti.

Il resto di Jack parla il formato «OpenAI» (messages con tool_calls / role "tool"): qui si traduce
avanti e indietro, cosi' il ciclo degli strumenti, il quaderno e tutto il resto restano uguali.

Quattro modelli, scelti col piano e la difficolta' (27/12/2026, tabella in MOTORI_AI.md): Haiku e' il veloce, Sonnet quello di mezzo, Opus il
forte, Fable il piu' forte, che costa il doppio. Ognuno toglie i crediti che costa davvero: chi gestisce Jack non ci rimette.

Cose da sapere su Sonnet 5.6, Opus 5.6 e Fable 5.2:
- il servizio conserva le richieste 30 giorni (non le usa per addestrare): e' scritto nella pagina della privacy;
- ragiona sempre prima di rispondere (thinking adattivo); la profondita' si regola con `effort`;
- i suoi blocchi di ragionamento vanno ripassati intatti nei giri successivi dello stesso lavoro:
  li teniamo da parte (_BLOCCHI) legati all'id della chiamata di strumento. Jack a volte accorcia la
  storia (risultati vecchi, note del quaderno): con `drop_block` il servizio scarta i blocchi non piu'
  validi invece di rifiutare la richiesta;
- se il servizio rifiuta una richiesta per le sue regole di sicurezza, `fallbacks: "default"` la fa
  riprovare in automatico su un altro modello Claude adatto (stessa chiamata).
Spesa: si conta da `usage` di ogni risposta e si salva nel database; oltre il tetto del mese Jack torna da solo ai modelli
gratuiti. Il tetto di chi paga e' una base (CLAUDE_TETTO_MESE, dollari) piu' tutto l'uso che gli abbonati hanno comprato (abbonati.py);
prove e regali ne hanno uno a parte (CLAUDE_TETTO_PROVE, 10 $ in tutto). Il tetto vero e sicuro va messo anche nella Console Anthropic.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import sys
import threading
import time
from collections import OrderedDict, deque
from datetime import datetime

from . import config, crediti, provider_ai

MODELLO = "claude-opus-5-6"
NOME = "Claude Opus 5.6"
# Dollari per milione di token (listino Anthropic, Opus 5.6).
PREZZO_INGRESSO = 4.00
PREZZO_USCITA = 20.00
PREZZO_CACHE_LETTA = 0.20
PREZZO_CACHE_SCRITTA = 5.00   # 1,25 volte l'ingresso (cache di 5 minuti)
# Il piu' forte (Fable 5.2): vedi crediti.puo_il_piu_forte.
MODELLO_PIU_FORTE = "claude-fable-5-2"
PREZZI_PIU_FORTE = (8.00, 40.00, 0.20, 10.00)
# Quello di mezzo (Sonnet 5.6, dal 27/12/2026): meta' del prezzo di Opus. Chi lo ha e quando: crediti.col_medio.
MODELLO_MEDIO = "claude-sonnet-5-6"
PREZZI_MEDIO = (2.00, 10.00, 0.10, 2.50)
# Il modello veloce (Haiku 5.5) risponde ai messaggi normali di chi ha un piano: circa un millesimo di dollaro a
# messaggio, contro i modelli gratuiti che erano gli stessi del piano Gratis. Niente riserve sul server (fallbacks):
# questo modello non le ha; se non risponde si torna ai gratuiti.
MODELLO_VELOCE = "claude-haiku-5-5"
# (ingresso, uscita, cache letta, cache scritta) per milione di token; oltre 100.000 token di domanda il listino x5
PREZZI_VELOCE = (0.10, 0.50, 0.01, 0.125)
BETA = ["server-side-fallback-2026-07-01", "thinking-binding-controls-2026-08-01"]
MAX_TOKEN = 64000



def quale_modello(veloce: bool = False, piu_forte: bool = False, medio: bool = False) -> str:
    """medio vince su veloce: con Pro e Max anche i messaggi normali li fa quello di mezzo."""
    return MODELLO_MEDIO if medio else MODELLO_VELOCE if veloce else MODELLO_PIU_FORTE if piu_forte else MODELLO


def _prezzi(veloce: bool = False, piu_forte: bool = False, medio: bool = False) -> tuple[float, float, float, float]:
    return PREZZI_MEDIO if medio else PREZZI_VELOCE if veloce else PREZZI_PIU_FORTE if piu_forte else (PREZZO_INGRESSO, PREZZO_USCITA, PREZZO_CACHE_LETTA, PREZZO_CACHE_SCRITTA)


_lock = threading.Lock()
_client = None
# id della prima chiamata di strumento -> contenuto originale della risposta (con il ragionamento)
_BLOCCHI: "OrderedDict[str, list]" = OrderedDict()
_MAX_BLOCCHI = 400


class ClaudeNonDisponibile(Exception):
    pass


# ---------------------------------------------------------------- spesa del mese
# Salvata nel database (riga interna «_spesa_claude»), non in un file: su Render i file spariscono a ogni
# riavvio e il tetto ripartiva da zero (con 3 riavvii al giorno il tetto valeva 3 volte tanto).
# Si conta in memoria e si somma al database in sottofondo: la risposta non aspetta mai il salvataggio.

_RIGA = "_spesa_claude"


def _mese() -> str:
    return datetime.now().strftime("%Y-%m")


# «prove»: la parte dei dollari spesa da chi non ha pagato (prove e regali), che ha il suo tetto.
_spesa = {"mese": _mese(), "dollari": 0.0, "richieste": 0, "prove": 0.0}   # quanto risulta nel database (ultima lettura)
_da_salvare = {"dollari": 0.0, "richieste": 0, "prove": 0.0}              # contato qui, non ancora sommato al database
# Quanto possono costare al massimo, questo mese, tutti quelli che pagano: si somma al tetto. In un mese non scende mai: chi se
# ne va ha gia' speso la sua parte, e toglierla fermerebbe gli altri.
_coperti = {"mese": _mese(), "dollari": 0.0, "letti": float("-inf")}
OGNI_QUANTO_GLI_ABBONATI = 600   # secondi
_letta = [float("-inf")]                                     # quando si e' letto il database l'ultima volta
_salvataggio_in_corso = [False]


# Allarme sulla spesa: un'email a chi gestisce Jack quando la spesa del mese passa meta', 80% e tutto il tetto.
SOGLIE_ALLARME = (0.5, 0.8, 1.0)


def _allarme_spesa(soglia: float, dollari: float) -> None:
    """Dal thread del salvataggio: un'email (se l'invio e' attivo e c'e' a chi mandarla)."""
    import asyncio

    from . import email_limiti, email_sender
    destinatario = config.SEGNALAZIONI_EMAIL
    print(f"[claude] spesa del mese: {dollari:.2f} $ su {tetto_mese():.0f} $ ({int(soglia * 100)}%)", file=sys.stderr)
    if not destinatario or not email_sender.servizio_configurato():
        return
    testo = (f"La spesa del ragionamento a pagamento di questo mese è arrivata a {dollari:.2f} $, il {int(soglia * 100)}% "
             f"del tetto ({tetto_mese():.0f} $: CLAUDE_TETTO_MESE su Render, più quello che possono usare gli abbonati)."
             + (" Da adesso Jack usa solo i modelli gratuiti fino al mese prossimo." if soglia >= 1 else ""))
    try:
        with email_limiti.posto("gestione", destinatario):
            asyncio.run(email_sender.invia_email(destinatario, f"Jack: spesa al {int(soglia * 100)}% del tetto", f"<p>{testo}</p>"))
    except Exception as exc:  # noqa: BLE001 - un allarme che non parte resta nei log
        print(f"[claude] allarme spesa non inviato: {exc!r}", file=sys.stderr)


def _dollari(nome: str, predefiniti: float) -> float:
    try:
        return max(0.0, float(os.environ.get(nome) or predefiniti))
    except ValueError:
        return predefiniti


def tetto_mese() -> float:
    """Il tetto di chi paga: una base (CLAUDE_TETTO_MESE) piu' tutto l'uso che gli abbonati hanno comprato. Fino al 26/12/2026
    erano 15 $ per tutti insieme: un solo Max li finiva, e gli altri che pagavano restavano coi modelli gratuiti."""
    with _lock:
        coperti = _coperti["dollari"] if _coperti["mese"] == _mese() else 0.0
    return round(_dollari("CLAUDE_TETTO_MESE", 15.0) + coperti, 2)


def tetto_prove() -> float:
    """Quanto possono spendere in un mese, tutti insieme, prove e regali. E' a parte: non tocca quello di chi paga."""
    return _dollari("CLAUDE_TETTO_PROVE", 10.0)


def _copri(dollari: float) -> None:
    with _lock:
        if _coperti["mese"] != _mese():
            _coperti.update(mese=_mese(), dollari=0.0)
        _coperti["dollari"] = max(_coperti["dollari"], dollari)


def _leggi_abbonati() -> None:
    import time

    if not getattr(config, "ANTHROPIC_API_KEY", "") or (
            _coperti["mese"] == _mese() and time.monotonic() - _coperti["letti"] < OGNI_QUANTO_GLI_ABBONATI):
        return
    try:
        from . import abbonati
        _copri(abbonati.costo_massimo_del_mese())
        _coperti["letti"] = time.monotonic()
    except Exception as exc:  # noqa: BLE001 - database irraggiungibile: vale l'ultimo conto
        print(f"[claude] abbonati non letti: {exc!r}", file=sys.stderr)


def _rileggi() -> None:
    """Al massimo una volta al minuto (le altre volte vale l'ultima lettura): somma anche altri server. Sul ciclo
    principale la lettura del database va in un thread a parte e intanto vale l'ultima lettura: cosi' una
    risposta non resta ferma ad aspettare il database. Fuori dal ciclo (thread, prove) si legge subito."""
    import time

    if time.monotonic() - _letta[0] < 60:
        return
    _letta[0] = time.monotonic()
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        _leggi_spesa()
        return
    threading.Thread(target=_leggi_spesa, name="claude-spesa", daemon=True).start()


def _leggi_spesa() -> None:
    """Legge dal database la spesa del mese (somma di tutti i server) e la tiene in memoria."""
    try:
        from . import preferenze
        mesi = preferenze.interni(_RIGA).get("_mesi") or {}
    except Exception:  # noqa: BLE001 - database irraggiungibile: vale l'ultima lettura
        return
    voce = mesi.get(_mese()) or {}
    _copri(float(voce.get("coperti") or 0))
    _leggi_abbonati()
    with _lock:
        _spesa.update(mese=_mese(), dollari=float(voce.get("dollari") or 0), richieste=int(voce.get("richieste") or 0),
                      prove=float(voce.get("prove") or 0))


def spesa() -> dict:
    _rileggi()
    with _lock:
        if _spesa["mese"] != _mese():
            _spesa.update(mese=_mese(), dollari=0.0, richieste=0, prove=0.0)
        s = {"mese": _spesa["mese"], "dollari": round(_spesa["dollari"] + _da_salvare["dollari"], 5),
             "richieste": _spesa["richieste"] + _da_salvare["richieste"], "prove": round(_spesa["prove"] + _da_salvare["prove"], 5)}
    # «dollari» e' tutta la spesa, «paganti» la parte senza le prove: ognuna si confronta col suo tetto.
    return {**s, "paganti": round(s["dollari"] - s["prove"], 5), "tetto": tetto_mese(), "tetto_prove": tetto_prove()}


def _salva() -> None:
    """In un thread a parte: somma al database quello contato da qui (piu' risposte insieme, un salvataggio)."""
    from . import preferenze

    try:
        while True:
            with _lock:
                dollari, richieste, prove = _da_salvare["dollari"], _da_salvare["richieste"], _da_salvare["prove"]
                if dollari <= 0 and richieste <= 0:
                    _salvataggio_in_corso[0] = False
                    return
            mese = _mese()
            risultato = {}
            superate: list[float] = []

            def somma(d: dict) -> None:
                mesi = {k: v for k, v in (d.get("_mesi") or {}).items() if k >= f"{int(mese[:4]) - 1}{mese[4:]}"}
                voce = mesi.get(mese) or {}
                avvisi = list(voce.get("avvisi") or [])
                _copri(float(voce.get("coperti") or 0))
                voce = {"dollari": round(float(voce.get("dollari") or 0) + dollari, 5),
                        "richieste": int(voce.get("richieste") or 0) + richieste,
                        "prove": round(float(voce.get("prove") or 0) + prove, 5), "coperti": _coperti["dollari"]}
                paganti, limite = voce["dollari"] - voce["prove"], tetto_mese()
                avvisi = [x for x in avvisi if paganti >= limite * x]   # il tetto e' cresciuto: la soglia puo' tornare a servire
                for soglia in SOGLIE_ALLARME:  # una volta per soglia, anche con piu' server
                    if paganti >= limite * soglia and soglia not in avvisi:
                        avvisi.append(soglia)
                        superate.append(soglia)
                voce["avvisi"] = avvisi
                mesi[mese] = voce
                d["_mesi"] = mesi
                risultato.update(voce)

            preferenze.aggiorna_interni(_RIGA, somma)
            for soglia in superate:
                _allarme_spesa(soglia, risultato["dollari"] - risultato["prove"])
            with _lock:
                _da_salvare["dollari"] = round(_da_salvare["dollari"] - dollari, 5)
                _da_salvare["richieste"] -= richieste
                _da_salvare["prove"] = round(_da_salvare["prove"] - prove, 5)
                _spesa.update(mese=mese, dollari=risultato["dollari"], richieste=risultato["richieste"], prove=risultato["prove"])
    except Exception as exc:  # noqa: BLE001 - database irraggiungibile: resta da salvare, si riprova alla prossima
        print(f"[claude] spesa non salvata, riprovo dopo: {exc}", flush=True)
        with _lock:
            _salvataggio_in_corso[0] = False


def _conta(usage, veloce: bool = False, piu_forte: bool = False, medio: bool = False) -> float:
    if usage is None:
        return 0.0
    ingresso, uscita, letta, scritta = _prezzi(veloce, piu_forte, medio)
    if veloce and not medio:
        domanda = sum(getattr(usage, k, 0) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        ingresso, uscita, letta, scritta = (x * (5 if domanda > 100_000 else 1) for x in PREZZI_VELOCE)
    costo = ((getattr(usage, "input_tokens", 0) or 0) * ingresso
             + (getattr(usage, "output_tokens", 0) or 0) * uscita
             + (getattr(usage, "cache_read_input_tokens", 0) or 0) * letta
             + (getattr(usage, "cache_creation_input_tokens", 0) or 0) * scritta) / 1_000_000
    if crediti.coi_gradini():  # chi ha Gratis ha il suo massimo del mese: qui dentro toglierebbe spazio a chi paga
        from . import gratis
        gratis.segna(costo, crediti.nell_extra())
        return costo
    with _lock:
        if _spesa["mese"] != _mese():
            _spesa.update(mese=_mese(), dollari=0.0, richieste=0, prove=0.0)
        _da_salvare["dollari"] = round(_da_salvare["dollari"] + costo, 5)
        if crediti.non_pagante():
            _da_salvare["prove"] = round(_da_salvare["prove"] + costo, 5)
        _da_salvare["richieste"] += 1
        parti = not _salvataggio_in_corso[0]
        _salvataggio_in_corso[0] = True
    if parti:
        threading.Thread(target=_salva, daemon=True, name="spesa-claude").start()
    return costo


_ferma_fino = 0.0


def _pausa(secondi: float) -> None:
    """Dopo un errore del servizio non lo si richiama a ogni passo: si usano i gratuiti per un po'."""
    global _ferma_fino
    import time

    _ferma_fino = time.monotonic() + secondi


def acceso(chi_paga: bool = False) -> bool:
    """C'e' la chiave, non e' in pausa per un errore e non si e' superato il tetto del mese di chi sta scrivendo: prove e regali
    hanno il loro, a parte da quello di chi paga. chi_paga: guarda quello di chi paga, chiunque stia scrivendo."""
    import time

    if not getattr(config, "ANTHROPIC_API_KEY", "") or time.monotonic() < _ferma_fino:
        return False
    if crediti.coi_gradini() and not chi_paga:
        from . import gratis
        return gratis.base_aperta()
    s = spesa()
    return s["prove"] < s["tetto_prove"] if crediti.non_pagante() and not chi_paga else s["paganti"] < s["tetto"]


def disponibile() -> bool:
    """E' acceso, e chi sta usando Jack puo' averlo (da Plus in su, finche' ha crediti: vedi crediti.py)."""
    return acceso() and crediti.claude_permesso()


def _ottieni_client():
    global _client
    if _client is None:
        from anthropic import AsyncAnthropic

        _client = AsyncAnthropic(api_key=config.ANTHROPIC_API_KEY, max_retries=2, timeout=600)
    return _client


# ---------------------------------------------------------------- traduzione dei messaggi

def _immagine(url: str) -> dict | None:
    if url.startswith("data:"):
        intestazione, _, dati = url.partition(",")
        tipo = intestazione[5:].split(";")[0] or "image/jpeg"
        return {"type": "image", "source": {"type": "base64", "media_type": tipo, "data": dati}}
    if url.startswith(("http://", "https://")):
        return {"type": "image", "source": {"type": "url", "url": url}}
    return None


def _contenuto_utente(contenuto) -> list:
    if isinstance(contenuto, str):
        return [{"type": "text", "text": contenuto}] if contenuto.strip() else []
    blocchi = []
    for parte in contenuto or []:
        if parte.get("type") == "text" and (parte.get("text") or "").strip():
            blocchi.append({"type": "text", "text": parte["text"]})
        elif parte.get("type") == "image_url":
            img = _immagine((parte.get("image_url") or {}).get("url", ""))
            if img:
                blocchi.append(img)
    return blocchi


def _argomenti(testo) -> dict:
    if isinstance(testo, dict):
        return testo
    try:
        valore = json.loads(testo or "{}")
        return valore if isinstance(valore, dict) else {}
    except (TypeError, ValueError):
        return {}


def converti(messages: list[dict]) -> tuple[str, list[dict]]:
    """Formato OpenAI -> (system, messages) per Claude."""
    sistema: list[str] = []
    uscita: list[dict] = []
    iniziale = True

    def aggiungi(ruolo: str, blocchi: list) -> None:
        if not blocchi:
            return
        if uscita and uscita[-1]["role"] == ruolo:
            uscita[-1]["content"].extend(blocchi)
        else:
            uscita.append({"role": ruolo, "content": list(blocchi)})

    for m in messages:
        ruolo = m.get("role")
        if ruolo == "system":
            testo = m.get("content") if isinstance(m.get("content"), str) else ""
            if iniziale:
                sistema.append(testo)
            else:
                aggiungi("user", [{"type": "text", "text": f"[Nota dell'app]\n{testo}"}])
            continue
        iniziale = False
        if ruolo == "user":
            aggiungi("user", _contenuto_utente(m.get("content")))
        elif ruolo == "tool":
            aggiungi("user", [{"type": "tool_result", "tool_use_id": m.get("tool_call_id", ""),
                               "content": str(m.get("content") or "(vuoto)")}])
        elif ruolo == "assistant":
            chiamate = m.get("tool_calls") or []
            originale = _BLOCCHI.get(chiamate[0]["id"]) if chiamate else None
            if originale is not None:
                aggiungi("assistant", list(originale))
                continue
            blocchi = []
            if isinstance(m.get("content"), str) and m["content"].strip():
                blocchi.append({"type": "text", "text": m["content"]})
            for c in chiamate:
                f = c.get("function") or {}
                blocchi.append({"type": "tool_use", "id": c.get("id") or "x", "name": f.get("name", ""),
                                "input": _argomenti(f.get("arguments"))})
            aggiungi("assistant", blocchi)

    # Ogni tool_use deve avere il suo tool_result subito dopo (in testa al messaggio dell'utente).
    for i, m in enumerate(uscita):
        if m["role"] != "assistant":
            continue
        ids = [_campo(b, "id") for b in m["content"] if _campo(b, "type") == "tool_use"]
        if not ids:
            continue
        if i + 1 >= len(uscita) or uscita[i + 1]["role"] != "user":
            uscita.insert(i + 1, {"role": "user", "content": []})
        dopo = uscita[i + 1]["content"]
        presenti = {b.get("tool_use_id") for b in dopo if isinstance(b, dict) and b.get("type") == "tool_result"}
        mancanti = [{"type": "tool_result", "tool_use_id": x, "content": "Non eseguito."} for x in ids if x not in presenti]
        risultati = [b for b in dopo if isinstance(b, dict) and b.get("type") == "tool_result"] + mancanti
        altro = [b for b in dopo if not (isinstance(b, dict) and b.get("type") == "tool_result")]
        uscita[i + 1]["content"] = risultati + altro
    if not uscita or uscita[0]["role"] != "user":
        uscita.insert(0, {"role": "user", "content": [{"type": "text", "text": "(inizio della conversazione)"}]})
    return "\n\n".join(t for t in sistema if t), uscita


def _campo(blocco, nome: str):
    return blocco.get(nome) if isinstance(blocco, dict) else getattr(blocco, nome, None)


def strumenti(tools: list[dict] | None) -> list[dict]:
    uscita = []
    for t in tools or []:
        f = t.get("function") or {}
        if not f.get("name"):
            continue
        uscita.append({
            "name": f["name"],
            "description": (f.get("description") or "")[:4000],
            "input_schema": f.get("parameters") or {"type": "object", "properties": {}},
            "eager_input_streaming": True,  # gli argomenti lunghi arrivano man mano, non tutti alla fine
        })
    return uscita


def _ricorda(chiave: str, contenuto: list) -> None:
    _BLOCCHI[chiave] = contenuto
    _BLOCCHI.move_to_end(chiave)
    while len(_BLOCCHI) > _MAX_BLOCCHI:
        _BLOCCHI.popitem(last=False)


# ---------------------------------------------------------------- l'inizio uguale per tutti

# Strumenti e istruzioni fisse sono circa 9.400 token, uguali a ogni messaggio. Il servizio li tiene in memoria cinque minuti dall'ultimo uso e poi si
# rileggono a un decimo del prezzo o meno; metterceli costa un quarto in piu'. Conviene solo se arrivano piu' messaggi vicini: con uno ogni tanto si
# pagherebbero ogni volta interi, e allora e' meglio la richiesta a dieta (dieta.py). Decide il traffico vero, non un'impostazione.
DURA = 280            # secondi: un po' meno dei cinque minuti veri
DA_QUANTI = 4         # messaggi in cinque minuti perche' valga la pena di scriverli in memoria
_IN_MEMORIA: dict[tuple, float] = {}      # (modello, strumenti) -> ultimo uso visto nella risposta del servizio
_ARRIVI: dict[tuple, deque] = {}


def _impronta(veloce: bool, tools: list[dict] | None, piu_forte: bool = False, medio: bool = False) -> tuple:
    return (quale_modello(veloce, piu_forte, medio), hashlib.sha256(json.dumps(strumenti(tools), sort_keys=True, ensure_ascii=False).encode()).hexdigest())


def conviene_intera(veloce: bool, tools: list[dict] | None, piu_forte: bool = False, medio: bool = False) -> bool:
    """Da chiamare una volta per messaggio: True = strumenti e istruzioni fisse interi (sono in memoria, o ci staranno), False = a dieta."""
    chiave, adesso = _impronta(veloce, tools, piu_forte, medio), time.monotonic()
    if len(_ARRIVI) > 500:   # ogni insieme di strumenti e' una voce: quelle vecchie non servono piu'
        for k in [k for k, v in _ARRIVI.items() if adesso - v[-1] > DURA]:
            _ARRIVI.pop(k, None)
            _IN_MEMORIA.pop(k, None)
    arrivi = _ARRIVI.setdefault(chiave, deque(maxlen=DA_QUANTI))
    arrivi.append(adesso)
    return adesso - _IN_MEMORIA.get(chiave, float("-inf")) < DURA or len(arrivi) == DA_QUANTI and adesso - arrivi[0] < DURA


def _a_blocchi(sistema: str, inizio: str) -> list[dict] | str:
    """Le istruzioni in due pezzi: l'inizio uguale per tutti, da tenere in memoria, e quello che cambia."""
    if not inizio or not sistema.startswith(inizio):
        return sistema
    resto = sistema[len(inizio):]
    return [{"type": "text", "text": inizio, "cache_control": {"type": "ephemeral"}}, *([{"type": "text", "text": resto}] if resto.strip() else [])]


# ---------------------------------------------------------------- chiamata

async def chiama(messages: list[dict], tools: list[dict] | None = None, effort: str = "high",
                 su_testo=None, veloce: bool = False, inizio: str = "", piu_forte: bool = False, medio: bool = False) -> dict:
    """inizio: la parte delle istruzioni uguale per tutti (vedi sopra). Ritorna la risposta nel formato OpenAI che usa il resto di Jack. `su_testo(pezzo)` riceve il
    testo man mano che arriva. Solleva ClaudeNonDisponibile se non si puo' usare o non risponde."""
    if not disponibile():
        raise ClaudeNonDisponibile("Claude non configurato o tetto di spesa del mese raggiunto")
    if crediti.solo_veloce():   # Gratis a gradini, e l'ultimo pezzo della scorta del Team: chiunque chiami, risponde quello che costa meno
        veloce, piu_forte, medio = True, False, False
    import anthropic

    sistema, msgs = converti(messages)
    parametri = dict(
        model=quale_modello(veloce, piu_forte, medio), max_tokens=16000 if veloce else MAX_TOKEN, messages=msgs,
        betas=[b for b in BETA if not (veloce and not medio and b.startswith("server-side-fallback"))],
        thinking={"type": "adaptive", "block_binding": {"prefix_mismatch_behavior": "drop_block"}},
        output_config={"effort": effort},
    )
    if not veloce or medio:
        parametri["fallbacks"] = "default"
    if sistema:
        parametri["system"] = _a_blocchi(sistema, inizio)
    lista = strumenti(tools)
    if lista:
        parametri["tools"] = lista
        # Nei lavori a piu' passaggi il giro dopo rilegge questo a un decimo. Senza strumenti di giri ce n'e' uno: tenerlo in memoria costerebbe e basta.
        parametri["cache_control"] = {"type": "ephemeral"}
    massimo = None
    if not veloce or medio:
        # Il ragionamento profondo parte solo se i crediti che restano bastano anche nel caso peggiore: la risposta
        # non puo' essere piu' lunga di quello che resta (max_tokens). Prima un passo poteva costare piu' di un
        # dollaro anche con pochi crediti rimasti, e si finiva sotto lo zero (a spese di chi gestisce Jack).
        liberi = crediti.liberi_per_pensare()
        if liberi is not None:
            costa_leggere, costa_scrivere = _prezzi(piu_forte=piu_forte, medio=medio)[:2]
            ingresso = _stima_ingresso(sistema, msgs, lista) * costa_leggere / PREZZO_INGRESSO
            token = int((liberi / crediti.CREDITI_PER_DOLLARO - ingresso) / costa_scrivere * 1_000_000)
            if token < MIN_TOKEN_PROFONDO:
                raise ClaudeNonDisponibile("crediti che restano non bastano per il ragionamento profondo")
            parametri["max_tokens"] = min(parametri["max_tokens"], token)
            massimo = math.ceil((ingresso + parametri["max_tokens"] * costa_scrivere / 1_000_000) * crediti.CREDITI_PER_DOLLARO)
    stima = crediti.riserva_claude(veloce, massimo)  # piu' passi insieme (gli aiutanti dei lavori) non superano i crediti
    if stima is None:
        raise ClaudeNonDisponibile("crediti gia' impegnati da altri passi in corso")
    impegnati = 0.0
    if crediti.coi_gradini():
        from . import gratis
        impegnati = massimo / crediti.CREDITI_PER_DOLLARO if massimo is not None else _massimo_veloce(sistema, msgs, lista, parametri["max_tokens"])
        if not await asyncio.to_thread(gratis.impegna, impegnati):
            crediti.libera_claude(stima)
            raise ClaudeNonDisponibile("finito il massimo del mese per il Gratis")
    try:
        risposta = await _flusso(anthropic, parametri, su_testo, veloce, piu_forte)
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as exc:
        raise _errore_servizio(anthropic, exc) from exc
    else:
        uso = getattr(risposta, "usage", None)
        costo = _conta(uso, veloce, piu_forte, medio)   # prima di liberare quello che si era impegnato: in mezzo sembrerebbe avanzato
    finally:
        crediti.libera_claude(stima)
        if impegnati:
            gratis.libera(impegnati)
    await crediti.addebita_dollari(costo, veloce, **_segno(piu_forte))  # i crediti di chi la usa
    nuovi, letti, scritti = (getattr(uso, k, 0) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    if isinstance(parametri.get("system"), list) and letti + scritti > 0:
        _IN_MEMORIA[_impronta(veloce, tools, piu_forte, medio)] = time.monotonic()
    return {**_risposta_openai(risposta), "usage": {"prompt_tokens": nuovi + letti + scritti, "completion_tokens": getattr(uso, "output_tokens", 0) or 0,
                                                    "dalla_memoria": letti}}


def _massimo_veloce(sistema, msgs: list, strumenti_: list, uscita: int) -> float:
    """Quanto puo' costare al massimo una risposta del modello veloce, in dollari (tutto come scritto in memoria, il caso peggiore)."""
    token = _stima_ingresso(sistema, msgs, strumenti_) / PREZZO_INGRESSO * 1_000_000
    volte = 5 if token > 100_000 else 1
    return volte * (token * PREZZI_VELOCE[3] + uscita * PREZZI_VELOCE[1]) / 1_000_000


def _segno(piu_forte: bool) -> dict:
    return {"piu_forte": True} if piu_forte else {}


MIN_TOKEN_PROFONDO = 4000  # sotto questo spazio per pensare e rispondere, il ragionamento profondo non serve: modelli veloci
_CARATTERI_PER_TOKEN = 3.0  # per difetto (l'italiano ne ha circa 3,5): meglio stimare la domanda piu' cara


def _token_di(x) -> float:
    """Token stimati di una domanda (testi, immagini, documenti), senza leggere i dati in base64 come testo."""
    if isinstance(x, str):
        return len(x) / _CARATTERI_PER_TOKEN
    if isinstance(x, list):
        return sum(_token_di(v) for v in x)
    if isinstance(x, dict):
        totale = 0.0
        for k, v in x.items():
            if k == "data" and isinstance(v, str) and len(v) > 1000:  # immagine o PDF: per eccesso, ~1 token ogni 70 caratteri
                totale += len(v) / 70
            elif k not in ("type", "media_type", "cache_control"):
                totale += _token_di(v)
        return totale
    return 0.0


def _stima_ingresso(sistema, msgs: list, strumenti_: list) -> float:
    """Quanto costa al piu' leggere la domanda col modello forte, in dollari (senza contare lo sconto della cache)."""
    return (_token_di(sistema) + _token_di(msgs) + _token_di(strumenti_)) * PREZZO_INGRESSO / 1_000_000


def _costo_interrotta(flusso, scritti: int, veloce: bool, piu_forte: bool = False, medio: bool = False) -> float:
    """Quanto e' costata una risposta interrotta a meta' (e lo conta subito nel tetto del mese): la domanda intera,
    che si sa dal primo evento, piu' una stima di quanto ha scritto e pensato (circa 3 caratteri per token).
    Se i dati d'uso non sono ancora arrivati resta la sola stima dello scritto. 0 se non era nemmeno cominciata."""
    try:
        uso = flusso.current_message_snapshot.usage
    except Exception:  # noqa: BLE001 - interrotta prima del primo evento: la domanda non si sa, resta lo scritto
        uso = None
    if uso is None and scritti <= 0:
        return 0.0
    from types import SimpleNamespace
    stimato = SimpleNamespace(
        input_tokens=getattr(uso, "input_tokens", 0) or 0,
        cache_read_input_tokens=getattr(uso, "cache_read_input_tokens", 0) or 0,
        cache_creation_input_tokens=getattr(uso, "cache_creation_input_tokens", 0) or 0,
        output_tokens=max(getattr(uso, "output_tokens", 0) or 0, scritti // 3))
    return _conta(stimato, veloce, piu_forte, medio)


async def _addebita_interrotta(flusso, scritti: int, veloce: bool, piu_forte: bool = False, medio: bool = False) -> None:
    """Una risposta interrotta a meta' costa lo stesso: si addebita quello che si sa. Prima non si addebitava niente."""
    await crediti.addebita_dollari(_costo_interrotta(flusso, scritti, veloce, piu_forte, medio), veloce, **_segno(piu_forte))


_ADDEBITI_IN_CORSO: set = set()  # gli addebiti dopo uno Stop restano vivi fino alla fine, anche se il lavoro e' annullato


async def _addebita_fermata(flusso, scritti: int, veloce: bool, annullata: bool, piu_forte: bool = False, medio: bool = False) -> None:
    """L'utente ha premuto Stop (o un lavoro e' scaduto) mentre il modello a pagamento scriveva: quello che ha gia'
    letto e scritto si paga lo stesso. Prima non si addebitava niente e la spesa non entrava nel tetto del mese:
    bastava premere Stop per avere la risposta senza pagarla."""
    if flusso is None:
        return
    costo = _costo_interrotta(flusso, scritti, veloce, piu_forte, medio)  # subito, senza attese: nel tetto del mese entra comunque
    if costo <= 0:
        return
    try:
        compito = asyncio.get_running_loop().create_task(crediti.addebita_dollari(costo, veloce, **_segno(piu_forte)))
    except RuntimeError:  # nessun ciclo in corso (il server si sta chiudendo): resta contata nel tetto del mese
        return
    _ADDEBITI_IN_CORSO.add(compito)
    compito.add_done_callback(_ADDEBITI_IN_CORSO.discard)
    if not annullata:
        return  # chiusura forzata (GeneratorExit): qui non si puo' aspettare, l'addebito prosegue da solo
    try:
        await asyncio.shield(compito)  # un secondo Stop non ferma l'addebito
    except asyncio.CancelledError:
        pass


async def _flusso(anthropic, parametri: dict, su_testo, veloce: bool, piu_forte: bool = False):
    """La chiamata in streaming, con un secondo giro se il JSON di uno strumento non si legge."""
    medio = parametri.get("model") == MODELLO_MEDIO
    for tentativo in range(2):
        flusso, scritti, pensati = None, 0, 0
        try:
            async with _ottieni_client().beta.messages.stream(**parametri) as flusso:
                async for evento in flusso:
                    if evento.type == "text":
                        scritti += len(evento.text)
                        if su_testo:
                            su_testo(evento.text)
                    elif evento.type == "input_json":
                        scritti += len(getattr(evento, "partial_json", "") or "")
                    elif evento.type == "thinking":  # il ragionamento si paga come il testo: conta nella stima
                        pensati += len(getattr(evento, "thinking", "") or "")
                return await flusso.get_final_message()
        except (asyncio.CancelledError, GeneratorExit) as fermata:
            # Stop dell'utente o lavoro scaduto: si addebita quello che si sa, poi l'interruzione prosegue.
            await _addebita_fermata(flusso, scritti + pensati, veloce, isinstance(fermata, asyncio.CancelledError), piu_forte, medio)
            raise
        except ValueError:
            # JSON di uno strumento illeggibile: si rifa' il giro (una volta), cancellando il testo gia' mostrato
            # (se no al secondo giro la risposta usciva doppia). Il primo giro e' costato: si addebita.
            if flusso is not None:
                await _addebita_interrotta(flusso, scritti + pensati, veloce, piu_forte, medio)
            if scritti and su_testo:
                su_testo(None)
            if tentativo:
                raise ClaudeNonDisponibile("risposta di Claude non leggibile")
            continue
        except (anthropic.APIStatusError, anthropic.APIConnectionError):
            if flusso is not None and (scritti or pensati):
                await _addebita_interrotta(flusso, scritti + pensati, veloce, piu_forte, medio)
            raise
    raise ClaudeNonDisponibile("risposta di Claude non leggibile")


def _errore_servizio(anthropic, exc) -> ClaudeNonDisponibile:
    """Gli errori del servizio diventano ClaudeNonDisponibile (si prosegue coi gratuiti), con una pausa se serve."""
    if isinstance(exc, anthropic.RateLimitError):
        _pausa(120)
        return ClaudeNonDisponibile("Claude: troppe richieste in questo momento")
    if isinstance(exc, anthropic.AuthenticationError):
        _pausa(3600)
        return ClaudeNonDisponibile("Claude: chiave non valida")
    if isinstance(exc, anthropic.BadRequestError):
        print(f"[claude] richiesta rifiutata: {exc.message}", file=sys.stderr)
        return ClaudeNonDisponibile("Claude: richiesta non accettata")
    if isinstance(exc, anthropic.APIStatusError):
        _pausa(120)
        return ClaudeNonDisponibile(f"Claude: errore del servizio ({exc.status_code})")
    _pausa(60)
    return ClaudeNonDisponibile("Claude: problema di rete")


def _risposta_openai(risposta) -> dict:
    if risposta.stop_reason == "refusal":
        return {"choices": [{"message": {"role": "assistant", "content": (
            "Questa richiesta non posso portarla avanti: rientra tra le cose su cui il servizio che uso "
            "per ragionare a fondo non lavora. Se vuoi, riformulala o chiedimi qualcos'altro.")}}]}
    testo = "".join(b.text for b in risposta.content if b.type == "text")
    usi = [b for b in risposta.content if b.type == "tool_use"]
    tagliata = risposta.stop_reason == "max_tokens"
    if tagliata:
        # Arrivato al massimo della lunghezza: una chiamata tagliata a meta' non va eseguita (gli argomenti sono
        # incompleti) e in fondo al testo che c'e' si mette una riga che lo dice. Prima il testo usciva tronco
        # senza una parola, e uno strumento tagliato spariva in silenzio.
        testo = provider_ai.con_avviso_tagliata(testo, passo_tagliato=bool(usi))
        usi = []
    msg: dict = {"role": "assistant", "content": testo or None}
    if usi:
        msg["tool_calls"] = [{"id": b.id, "type": "function",
                              "function": {"name": b.name, "arguments": json.dumps(b.input, ensure_ascii=False)}}
                             for b in usi]
        _ricorda(usi[0].id, list(risposta.content))
    uscita = {"choices": [{"message": msg}], "modello": getattr(risposta, "model", MODELLO)}
    if tagliata:
        uscita["tagliata"] = True  # chi chiama sa che la risposta non e' finita
    return uscita
