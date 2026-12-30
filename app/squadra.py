"""La squadra di Jack (21/12): una richiesta che si divide in pezzi indipendenti (confrontare 6 siti, cercare lo
stesso dato in 5 posti, leggere 8 fonti, preparare 4 proposte diverse) la fanno piu' «mani» INSIEME, ognuna il suo
pezzo, e Jack mette insieme i risultati nella stessa risposta. In chat si vede il riquadro «Squadra»: una riga
colorata per mano, con quello che sta facendo, che diventa una spunta quando ha finito.

- Quante mani: dipende dal lavoro (lo decide il capo, al massimo quante ne da' il piano: MANI). Gratis non ha la
  squadra (una mano sola = una risposta normale): a chi gestisce Jack non costa niente.
- A differenza dei lavori in sottofondo (lavori.py) e' in diretta: la risposta arriva qui, appena le mani hanno
  finito (al massimo DURATA_MANO).
- Le mani lavorano dal server (ricerche, letture, calcoli, app collegate): non usano mouse e tastiera del PC,
  che sono uno solo (vedi il turno del mouse in pc_schermo).
- Una squadra per persona alla volta; in tutto il server al massimo MAX_SERVER mani insieme.
- Sopra SOGLIA_AVVISO crediti stimati Jack prima chiede all'utente se partire.
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import re
import time

from . import crediti

MANI = {"gratis": 1, "plus": 4, "plus_prova": 4, "plus_team": 4, "plus_potenziato": 4, "pro": 10, "max": 20}
SOGLIA_AVVISO = 100       # crediti stimati oltre i quali Jack chiede prima all'utente
CREDITI_PER_MANO = 6      # stima: una mano fa 3-6 passi col modello veloce
CREDITI_CAPO = 4          # organizzare il lavoro
DURATA_MANO = 150         # secondi: una mano lenta non blocca la risposta
TEMPO_PIANO = 40
MAX_SERVER = 60           # mani insieme in tutto il server
MAX_RISULTATO = 5000      # caratteri del risultato di ogni mano che legge Jack per rispondere
OGNI = 0.25               # il riquadro in chat si aggiorna al massimo 4 volte al secondo
# Colori delle mani (gli stessi delle frecce sul PC): distinti tra loro, leggibili su chiaro e scuro.
COLORI = ("#4f8cff", "#ff6b6b", "#2ec27e", "#f5a623", "#a66cff", "#00b8d9", "#ff7ac6", "#8bc34a", "#ff8a3d",
          "#5c6bc0", "#26a69a", "#e53935", "#ffd23f", "#7e57c2", "#29b6f6", "#ec407a", "#9ccc65", "#ffa726",
          "#78909c", "#d4e157")

_ATTIVE: set[str] = set()
_SEMAFORO: asyncio.Semaphore | None = None

STRUMENTO = {
    "type": "function",
    "function": {
        "name": "squadra_avvia",
        "description": (
            "Chiama la SQUADRA: piu' mani che lavorano INSIEME, ognuna su un pezzo indipendente, e in pochi secondi "
            "ti riportano i risultati in questa stessa risposta. Usala quando la richiesta si divide davvero in "
            "pezzi separati da fare subito: confrontare piu' prodotti, siti, offerte o opzioni; cercare la stessa "
            "cosa in piu' posti; leggere piu' fonti; preparare piu' versioni o proposte diverse. Quante mani lo "
            "decide il lavoro (una per pezzo). NON usarla per domande semplici, per cose da fare in ordine (prima A, "
            "poi B col risultato di A), per lavori lunghi da fare con calma (quelli: avvia_lavoro_in_sottofondo) "
            "o per usare mouse e tastiera del PC. Dopo, scrivi tu la risposta finale unendo i risultati."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "richiesta": {"type": "string", "description": "la richiesta completa e autosufficiente, con il contesto "
                              "della conversazione che serve (le mani non vedono la chat)"},
                "confermato": {"type": "boolean", "description": "true solo se l'utente ha gia' detto di si' dopo "
                               "che gli hai detto quanto costa"},
            },
            "required": ["richiesta"],
        },
    },
}

PROMPT_CAPO = """Sei il capo della squadra di Jack. Ti arriva una richiesta dell'utente da fare SUBITO con piu'
mani che lavorano insieme, ognuna su un pezzo diverso, senza vedere le altre. Dividi la richiesta in pezzi
INDIPENDENTI (uno per prodotto, sito, fonte, opzione, versione...): tante mani quante ne servono davvero, al
massimo {max}. Se la richiesta non si divide, una mano sola. Ogni compito deve essere completo e capibile da solo
(ripeti il contesto che serve) e breve da fare.
Rispondi SOLO con JSON, senza altro testo:
{{"parti": [{{"titolo": "2-4 parole", "compito": "istruzioni complete"}}]}}"""

PROMPT_MANO = """Sei una mano della squadra di Jack: fai SOLO il tuo pezzo, in fretta e bene. Altre mani fanno
gli altri pezzi. Usa davvero gli strumenti (ricerca web, lettura delle pagine, calcoli...) per fatti, prezzi e
cose recenti, e indica la fonte. Non fare domande e non chiedere conferme: decidi tu in modo ragionevole.
Rispondi solo con quello che hai trovato, ordinato e conciso, senza saluti.
Fa parte di questa richiesta: «{richiesta}»

IL TUO PEZZO:
{compito}"""


def mani_ora() -> int:
    """Quante mani puo' avere chi sta usando Jack adesso (letto all'inizio della risposta: nessuna lettura in piu')."""
    chi = crediti._UTENTE.get()
    if not chi:
        return 1
    if chi.get("senza_limiti"):
        return MANI["max"]
    if chi.get("interno"):
        return 1  # banco di prova e lavori interni: niente squadra
    return MANI.get(str(chi.get("piano") or "gratis"), 1)


def stima(mani: int) -> int:
    return mani * CREDITI_PER_MANO + CREDITI_CAPO


def _json(testo: str) -> dict:
    m = re.search(r"\{.*\}", testo or "", re.DOTALL)
    with contextlib.suppress(Exception):
        dati = json.loads(m.group(0)) if m else {}
        return dati if isinstance(dati, dict) else {}
    return {}


async def _modello(messages: list[dict]) -> str:
    from . import ai_router, provider_ai

    modello = ai_router.MODELLO_CLAUDE_VELOCE if ai_router._claude_veloce_per_chi_paga() else ai_router.MODELLO_GENERICO
    data = await ai_router._chiama_con_riserve(messages, modello, None)
    return provider_ai.testo_risposta(data).strip()


async def organizza(richiesta: str, massimo: int) -> list[dict]:
    try:
        testo = await asyncio.wait_for(_modello([
            {"role": "system", "content": PROMPT_CAPO.format(max=massimo)},
            {"role": "user", "content": richiesta},
        ]), TEMPO_PIANO)
        dati = _json(testo)
    except Exception:  # noqa: BLE001 - senza piano: una mano sola con tutto
        dati = {}
    parti = []
    for p in (dati.get("parti") or [])[:massimo]:
        if isinstance(p, dict) and str(p.get("compito") or "").strip():
            parti.append({"titolo": " ".join(str(p.get("titolo") or "Pezzo").split())[:40],
                          "compito": str(p["compito"]).strip()[:3000]})
    return parti or [{"titolo": "Tutto il lavoro", "compito": richiesta[:3000]}]


class _Riquadro:
    """Il riquadro «Squadra» in chat: lo stato di tutte le mani, mandato al massimo OGNI secondi (ogni evento di
    ogni mano non diventa un aggiornamento: con 20 mani la chat resterebbe fluida lo stesso)."""

    def __init__(self, padre, parti: list[dict]) -> None:
        self.padre = padre
        self.mani = [{"n": i + 1, "titolo": p["titolo"], "colore": COLORI[i % len(COLORI)], "stato": "attesa",
                      "passo": ""} for i, p in enumerate(parti)]
        self.ultimo = 0.0
        self.in_attesa = False

    def manda(self, subito: bool = False) -> None:
        if not self.padre:
            return
        adesso = time.monotonic()
        if not subito and adesso - self.ultimo < OGNI:
            if not self.in_attesa:
                self.in_attesa = True
                asyncio.get_running_loop().call_later(OGNI, self._scaduto)
            return
        self.ultimo, self.in_attesa = adesso, False
        with contextlib.suppress(Exception):
            self.padre("squadra", json.dumps({"mani": self.mani}, ensure_ascii=False))

    def _scaduto(self) -> None:
        if self.in_attesa:
            self.manda(subito=True)


async def _mano(riquadro: _Riquadro, i: int, parte: dict, richiesta: str, username: str, conv_id: str) -> str:
    from . import ai_router

    riga = riquadro.mani[i]
    padre = riquadro.padre

    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "stato" and dato:
            riga["passo"] = str(dato).rstrip("….")[:80]
            riquadro.manda()
        elif tipo == "fonte" and padre:  # le fonti trovate dalle mani finiscono sotto la risposta
            with contextlib.suppress(Exception):
                padre("fonte", dato)

    global _SEMAFORO
    if _SEMAFORO is None:
        _SEMAFORO = asyncio.Semaphore(MAX_SERVER)
    async with _SEMAFORO:
        ai_router._EVENTI.set(evento)   # vale solo dentro questa mano
        ai_router._MANO.set(i + 1)
        ai_router._TEMPO.set(None)      # il tempo di ogni mano lo misura DURATA_MANO
        crediti.TIPO.set("squadra")     # in Impostazioni › Piano sotto «Squadra di Jack»
        riga["stato"] = "lavoro"
        riquadro.manda()
        try:
            esito = await asyncio.wait_for(ai_router.chat_completion(
                [], PROMPT_MANO.format(richiesta=richiesta[:1500], compito=parte["compito"]),
                username=username, conv_id_corrente=conv_id), DURATA_MANO)
            testo = str(esito.get("reply") or "").strip()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - una mano andata male non ferma le altre
            riga["stato"], riga["passo"] = "fallito", ("tempo scaduto" if isinstance(exc, asyncio.TimeoutError)
                                                       else "non riuscita")
            riquadro.manda(subito=True)
            return ""
    riga["stato"], riga["passo"] = ("fatto", "") if testo else ("fallito", "nessun risultato")
    riquadro.manda(subito=True)
    return testo


async def lavora(richiesta: str, username: str, conv_id: str, confermato: bool = False) -> str:
    """Il risultato per il modello (diventa la risposta dello strumento squadra_avvia)."""
    from . import ai_router

    massimo = mani_ora()
    if massimo <= 1:
        return ("La squadra non c'e' nel piano dell'utente: fai il lavoro tu, normalmente. Se serve, digli che con un "
                "piano a pagamento piu' mani lavorano insieme.")
    if username in _ATTIVE:
        return "C'e' gia' una squadra al lavoro per questo utente: aspetta che finisca e fai tu questo pezzo."
    padre = ai_router._EVENTI.get()
    _ATTIVE.add(username)
    try:
        parti = await organizza(richiesta, massimo)
        quanto = stima(len(parti))
        liberi = crediti.crediti_liberi()
        if quanto > SOGLIA_AVVISO and not confermato:
            resto = f" e gliene restano circa {liberi}" if liberi is not None else ""
            return (f"PRIMA DI PARTIRE: questo lavoro con {len(parti)} mani costa circa {quanto} crediti{resto}. "
                    "Diglielo in una riga e chiedi se partire; se dice di si', richiama squadra_avvia con "
                    "confermato=true.")
        if liberi is not None and liberi < quanto:
            return (f"I crediti non bastano per la squadra ({len(parti)} mani, circa {quanto} crediti; ne restano "
                    f"{max(0, liberi)}): fai il lavoro tu, normalmente, e diglielo in una riga.")
        riquadro = _Riquadro(padre, parti)
        riquadro.manda(subito=True)
        inizio = time.monotonic()
        risultati = await asyncio.gather(*(_mano(riquadro, i, p, richiesta, username, conv_id)
                                           for i, p in enumerate(parti)))
    finally:
        _ATTIVE.discard(username)
    secondi = int(time.monotonic() - inizio)
    riuscite = sum(1 for r in risultati if r)
    if not riuscite:
        return "Nessuna mano della squadra e' riuscita (servizi lenti o occupati): fai il lavoro tu, normalmente."
    blocchi = "\n\n".join(f"### {p['titolo']}\n{r[:MAX_RISULTATO] or '(questo pezzo non e riuscito)'}"
                          for p, r in zip(parti, risultati))
    return (f"La squadra ha finito: {riuscite} mani su {len(parti)} in {secondi} s. Risultati:\n\n{blocchi}\n\n"
            "Ora scrivi tu la risposta finale per l'utente: unisci tutto in modo ordinato, togli le ripetizioni, "
            "tieni fonti e numeri, segnala le contraddizioni e i pezzi non riusciti. Non serve descrivere la squadra: "
            "l'utente l'ha vista lavorare.")
