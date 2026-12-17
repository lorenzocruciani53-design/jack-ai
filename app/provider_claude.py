"""Claude (Anthropic) come «cervello forte» di Jack, con l'SDK ufficiale `anthropic`.

Si accende SOLO se e' impostata ANTHROPIC_API_KEY (a pagamento): senza, Jack resta com'e', con i
modelli gratuiti. Non si usa su ogni messaggio ma dove fa la differenza (vedi ai_router): domande
difficili, lavori in sottofondo e quando un problema resiste ai modelli gratuiti.

Il resto di Jack parla il formato «OpenAI» (messages con tool_calls / role "tool"): qui si traduce
avanti e indietro, cosi' il ciclo degli strumenti, il quaderno e tutto il resto restano uguali.

Cose da sapere su questo modello (claude-opus-5-5):
- ragiona sempre prima di rispondere (thinking adattivo); la profondita' si regola con `effort`;
- i suoi blocchi di ragionamento vanno ripassati intatti nei giri successivi dello stesso lavoro:
  li teniamo da parte (_BLOCCHI) legati all'id della chiamata di strumento. Jack a volte accorcia la
  storia (risultati vecchi, note del quaderno): con `drop_block` il servizio scarta i blocchi non piu'
  validi invece di rifiutare la richiesta;
- se il servizio rifiuta una richiesta per le sue regole di sicurezza, `fallbacks: "default"` la fa
  riprovare in automatico su un altro modello Claude adatto (stessa chiamata).
Spesa: si conta da `usage` di ogni risposta; oltre il tetto del mese (CLAUDE_TETTO_MESE, dollari)
Jack torna da solo ai modelli gratuiti. Il tetto vero e sicuro va messo anche nella Console Anthropic.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

from . import config, crediti

MODELLO = "claude-opus-5-5"
NOME = "Claude Opus 5.5"
# Dollari per milione di token (listino Anthropic, Opus 5.5).
PREZZO_INGRESSO = 4.00
PREZZO_USCITA = 20.00
PREZZO_CACHE_LETTA = 0.20
PREZZO_CACHE_SCRITTA = 5.00   # 1,25 volte l'ingresso (cache di 5 minuti)
BETA = ["server-side-fallback-2026-07-01", "thinking-binding-controls-2026-08-01"]
MAX_TOKEN = 64000

_lock = threading.Lock()
_client = None
# id della prima chiamata di strumento -> contenuto originale della risposta (con il ragionamento)
_BLOCCHI: "OrderedDict[str, list]" = OrderedDict()
_MAX_BLOCCHI = 400


class ClaudeNonDisponibile(Exception):
    pass


# ---------------------------------------------------------------- spesa del mese

def _file_spesa() -> Path:
    return Path(config.DATI_LOCALI_DIR) / "spesa_claude.json"


def _mese() -> str:
    return datetime.now().strftime("%Y-%m")


_spesa = {"mese": _mese(), "dollari": 0.0, "richieste": 0}
try:
    _salvata = json.loads(_file_spesa().read_text(encoding="utf-8"))
    if _salvata.get("mese") == _spesa["mese"]:
        _spesa.update(_salvata)
except (OSError, ValueError):
    pass


def tetto_mese() -> float:
    try:
        return float(os.environ.get("CLAUDE_TETTO_MESE", "15"))
    except ValueError:
        return 15.0


def spesa() -> dict:
    with _lock:
        if _spesa["mese"] != _mese():
            _spesa.update(mese=_mese(), dollari=0.0, richieste=0)
        return {**_spesa, "tetto": tetto_mese()}


def _conta(usage) -> float:
    if usage is None:
        return 0.0
    costo = ((getattr(usage, "input_tokens", 0) or 0) * PREZZO_INGRESSO
             + (getattr(usage, "output_tokens", 0) or 0) * PREZZO_USCITA
             + (getattr(usage, "cache_read_input_tokens", 0) or 0) * PREZZO_CACHE_LETTA
             + (getattr(usage, "cache_creation_input_tokens", 0) or 0) * PREZZO_CACHE_SCRITTA) / 1_000_000
    with _lock:
        if _spesa["mese"] != _mese():
            _spesa.update(mese=_mese(), dollari=0.0, richieste=0)
        _spesa["dollari"] = round(_spesa["dollari"] + costo, 5)
        _spesa["richieste"] += 1
        try:  # sul PC resta tra un riavvio e l'altro; su Render riparte da zero (il tetto vero e' nella Console)
            _file_spesa().parent.mkdir(parents=True, exist_ok=True)
            _file_spesa().write_text(json.dumps(_spesa), encoding="utf-8")
        except OSError:
            pass
    return costo


_ferma_fino = 0.0


def _pausa(secondi: float) -> None:
    """Dopo un errore del servizio non lo si richiama a ogni passo: si usano i gratuiti per un po'."""
    global _ferma_fino
    import time

    _ferma_fino = time.monotonic() + secondi


def disponibile() -> bool:
    """C'e' la chiave, non e' in pausa per un errore, non si e' superato il tetto del mese e chi sta usando
    Jack puo' avere Claude (da Plus in su, finche' ha crediti: vedi crediti.py)."""
    import time

    if not getattr(config, "ANTHROPIC_API_KEY", "") or time.monotonic() < _ferma_fino:
        return False
    s = spesa()
    return s["dollari"] < s["tetto"] and crediti.claude_permesso()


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


# ---------------------------------------------------------------- chiamata

async def chiama(messages: list[dict], tools: list[dict] | None = None, effort: str = "high",
                 su_testo=None) -> dict:
    """Ritorna la risposta nel formato OpenAI che usa il resto di Jack. `su_testo(pezzo)` riceve il
    testo man mano che arriva. Solleva ClaudeNonDisponibile se non si puo' usare o non risponde."""
    if not disponibile():
        raise ClaudeNonDisponibile("Claude non configurato o tetto di spesa del mese raggiunto")
    import anthropic

    sistema, msgs = converti(messages)
    parametri = dict(
        model=MODELLO, max_tokens=MAX_TOKEN, messages=msgs, betas=BETA,
        thinking={"type": "adaptive", "block_binding": {"prefix_mismatch_behavior": "drop_block"}},
        output_config={"effort": effort}, fallbacks="default",
        cache_control={"type": "ephemeral"},  # nei lavori a piu' passaggi il prefisso costa un decimo
    )
    if sistema:
        parametri["system"] = sistema
    lista = strumenti(tools)
    if lista:
        parametri["tools"] = lista
    for tentativo in range(2):
        try:
            async with _ottieni_client().beta.messages.stream(**parametri) as flusso:
                async for evento in flusso:
                    if evento.type == "text" and su_testo:
                        su_testo(evento.text)
                risposta = await flusso.get_final_message()
            break
        except ValueError:
            # JSON di uno strumento illeggibile: si rifa' il giro (una volta).
            if tentativo:
                raise ClaudeNonDisponibile("risposta di Claude non leggibile")
        except anthropic.RateLimitError as exc:
            _pausa(120)
            raise ClaudeNonDisponibile("Claude: troppe richieste in questo momento") from exc
        except anthropic.AuthenticationError as exc:
            _pausa(3600)
            raise ClaudeNonDisponibile("Claude: chiave non valida") from exc
        except anthropic.BadRequestError as exc:
            print(f"[claude] richiesta rifiutata: {exc.message}", file=sys.stderr)
            raise ClaudeNonDisponibile("Claude: richiesta non accettata") from exc
        except anthropic.APIStatusError as exc:
            _pausa(120)
            raise ClaudeNonDisponibile(f"Claude: errore del servizio ({exc.status_code})") from exc
        except anthropic.APIConnectionError as exc:
            _pausa(60)
            raise ClaudeNonDisponibile("Claude: problema di rete") from exc
    await crediti.addebita_dollari(_conta(getattr(risposta, "usage", None)))  # i crediti di chi la usa

    if risposta.stop_reason == "refusal":
        return {"choices": [{"message": {"role": "assistant", "content": (
            "Questa richiesta non posso portarla avanti: rientra tra le cose su cui il servizio che uso "
            "per ragionare a fondo non lavora. Se vuoi, riformulala o chiedimi qualcos'altro.")}}]}
    testo = "".join(b.text for b in risposta.content if b.type == "text")
    usi = [b for b in risposta.content if b.type == "tool_use"]
    if usi and risposta.stop_reason == "max_tokens":
        usi = []  # una chiamata tagliata a meta' non va eseguita: si consegna il testo che c'e'
    msg: dict = {"role": "assistant", "content": testo or None}
    if usi:
        msg["tool_calls"] = [{"id": b.id, "type": "function",
                              "function": {"name": b.name, "arguments": json.dumps(b.input, ensure_ascii=False)}}
                             for b in usi]
        _ricorda(usi[0].id, list(risposta.content))
    return {"choices": [{"message": msg}], "modello": getattr(risposta, "model", MODELLO)}
