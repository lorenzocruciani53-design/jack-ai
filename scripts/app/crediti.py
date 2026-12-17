"""Crediti di Jack: quanto si puo' usare, piano per piano.

Come funziona (pensato per non perdere mai soldi, anche se qualcuno usa tutto):
- 1 credito = un messaggio semplice coi modelli gratuiti. Le risposte di Claude Opus 5.5 costano quanto
  costano davvero: 1 credito ogni 0,001 $ di spesa (letta dalla risposta di Anthropic), piu' quello del messaggio.
- Due barre, che valgono insieme:
  * la BATTERIA: si ricarica da sola, un po' alla volta, ed e' piena in 6 ore (non si azzera a blocchi);
  * la SETTIMANA: riparte ogni lunedi' a mezzanotte (ora italiana), come i video.
- I CREDITI EXTRA (da Plus in su) si comprano a pacchetti, non scadono e si usano solo quando una delle due
  barre e' vuota. Con Gratis restano da parte.
- Gratis non usa mai Claude: i suoi crediti sono solo messaggi coi modelli gratuiti, che non costano niente.
- Le foto hanno i loro contatori (piani.FOTO): non consumano crediti.

I conti dei piani (caso peggiore, tutto usato ogni settimana) sono in MOTORI_AI.md.
"""
from __future__ import annotations

import asyncio
import contextvars
import math
import time
from datetime import datetime, timedelta

from . import piani, preferenze

ORE_BATTERIA = 6
CREDITI = {
    "gratis": {"batteria": 30, "settimana": 200},
    "plus": {"batteria": 300, "settimana": 1500},
    "pro": {"batteria": 1100, "settimana": 5500},
    "max": {"batteria": 2000, "settimana": 10000},
}
# Pacchetti di crediti extra (prezzo IVA inclusa). Guadagno ~45-50% anche se finiscono tutti in Claude.
PACCHETTI = [
    {"crediti": 2000, "prezzo": "5 €"},
    {"crediti": 4500, "prezzo": "10 €"},
    {"crediti": 12000, "prezzo": "25 €"},
]
CREDITI_PER_DOLLARO = 1000
_CHIAVE = "_crediti"

# Chi sta usando Jack in questo momento (lo imposta ai_router.chat_completion). Serve a Claude per sapere
# se puo' rispondere e a chi togliere i crediti, senza rileggere i dati a ogni passo.
_UTENTE: contextvars.ContextVar[dict | None] = contextvars.ContextVar("crediti_utente", default=None)


class Esauriti(Exception):
    """I crediti sono finiti: il messaggio spiega quando tornano e cosa si puo' fare."""


def _ora() -> float:
    return time.time()


def _lunedi_prossimo() -> datetime:
    adesso = datetime.now(piani._fuso())
    lunedi = (adesso + timedelta(days=7 - adesso.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return lunedi


def _stato(dati: dict, piano: str) -> dict:
    """Stato aggiornato ad adesso: la batteria si e' ricaricata per il tempo passato, la settimana e' nuova?"""
    regola = CREDITI[piano]
    s = dict(dati.get(_CHIAVE) or {})
    adesso = _ora()
    usata = float(s.get("batteria_usata") or 0)
    passato = max(0.0, adesso - float(s.get("batteria_ora") or adesso))
    usata = max(0.0, usata - passato * regola["batteria"] / (ORE_BATTERIA * 3600))
    s.update(batteria_usata=usata, batteria_ora=adesso)
    if s.get("settimana") != piani._settimana():
        s.update(settimana=piani._settimana(), settimana_usati=0)
    s["extra"] = max(0, int(s.get("extra") or 0))
    return s


def _disponibili_piano(s: dict, piano: str) -> int:
    regola = CREDITI[piano]
    return max(0, math.floor(min(regola["batteria"] - s["batteria_usata"], regola["settimana"] - s["settimana_usati"])))


def _extra_utili(s: dict, piano: str) -> int:
    return s["extra"] if piano != "gratis" else 0


def _togli(s: dict, piano: str, quanti: int) -> None:
    """Prima dal piano; quando una barra e' vuota, dai crediti extra; il resto (una risposta gia' partita) va
    comunque sulle barre, che restano un po' sotto lo zero e si ricaricano dopo."""
    dal_piano = min(quanti, _disponibili_piano(s, piano))
    resto = quanti - dal_piano
    dagli_extra = min(resto, _extra_utili(s, piano))
    s["extra"] -= dagli_extra
    sulle_barre = quanti - dagli_extra
    s["batteria_usata"] += sulle_barre
    s["settimana_usati"] = int(s["settimana_usati"]) + sulle_barre


def _puo(s: dict, piano: str) -> bool:
    return _disponibili_piano(s, piano) >= 1 or _extra_utili(s, piano) >= 1


def _quando(ts: float) -> str:
    """«alle 18:40», «domani alle 09:10»."""
    momento = datetime.fromtimestamp(ts, piani._fuso())
    oggi = datetime.fromtimestamp(_ora(), piani._fuso()).date()
    ora = momento.strftime("%H:%M")
    return f"alle {ora}" if momento.date() == oggi else f"domani alle {ora}"


def _messaggio_finiti(s: dict, piano: str) -> str:
    regola = CREDITI[piano]
    settimana_finita = regola["settimana"] - s["settimana_usati"] < 1
    if settimana_finita:
        testo = "Hai usato tutti i crediti di questa settimana: ripartono lunedì."
    else:
        mancano = s["batteria_usata"] - regola["batteria"] + 1
        secondi = mancano * ORE_BATTERIA * 3600 / regola["batteria"]
        minuti = max(1, math.ceil(secondi / 60))
        testo = (f"Hai usato i crediti di queste ore. Si ricaricano da soli, un po' alla volta: "
                 f"puoi riscrivere tra {minuti} minut{'o' if minuti == 1 else 'i'}.")
    if piano == "gratis":
        return testo + f" Con Plus ne hai {CREDITI['plus']['settimana']} a settimana, e c'è Claude Opus 5.5."
    sopra = piani._successivo(piano)
    if sopra:
        return testo + (f" Se ti servono subito, in Impostazioni › Piano puoi prendere dei crediti extra, "
                        f"oppure passare a {piani.NOMI[sopra]}.")
    return testo + " Se ti servono subito, in Impostazioni › Piano puoi prendere dei crediti extra."


# ---------------------------------------------------------------- uso dalla chat

def prenota_messaggio(username: str) -> None:
    """Toglie 1 credito prima di rispondere. Esauriti se non ce ne sono (ne' sul piano ne' extra)."""
    if not username or piani._senza_limiti(username):
        return
    piano = piani.piano_di(username)
    finiti: list[str] = []

    def conta(dati: dict) -> None:
        s = _stato(dati, piano)
        if not _puo(s, piano):
            finiti.append(_messaggio_finiti(s, piano))
            dati[_CHIAVE] = s
            return
        _togli(s, piano, 1)
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, conta)
    if finiti:
        raise Esauriti(finiti[0])


def restituisci_messaggio(username: str) -> None:
    """Jack non e' riuscito a rispondere: il credito torna indietro."""
    if not username or piani._senza_limiti(username):
        return
    piano = piani.piano_di(username)

    def ridai(dati: dict) -> None:
        s = _stato(dati, piano)
        s["batteria_usata"] = max(0.0, s["batteria_usata"] - 1)
        s["settimana_usati"] = max(0, int(s["settimana_usati"]) - 1)
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, ridai)


def _chi(username: str) -> dict | None:
    if not username:
        return None
    if piani._profilo(username) == {}:
        # Nomi che non sono account veri (il banco di prova di Jack, lavori interni): nessun conto.
        return {"username": username, "interno": True, "claude": True}
    if piani._senza_limiti(username):
        return {"username": username, "senza_limiti": True, "claude": True}
    piano = piani.piano_di(username)  # database irraggiungibile: Gratis, cioe' prudenti
    s = _stato(preferenze.interni(username), piano)
    return {"username": username, "piano": piano, "claude": piano != "gratis" and _puo(s, piano)}


async def inizia(username: str) -> None:
    """All'inizio di una risposta: chi e', che piano ha, se Claude puo' lavorare per lui (una lettura sola,
    fuori dal ciclo principale, cosi' le altre chat non aspettano)."""
    _UTENTE.set(await asyncio.to_thread(_chi, username))


def claude_permesso() -> bool:
    """Puo' rispondere Claude (che costa) per chi sta usando Jack adesso? Gratis no; gli altri finche' hanno crediti."""
    chi = _UTENTE.get()
    return True if chi is None else bool(chi.get("claude"))


async def addebita_dollari(costo: float) -> None:
    """Dopo una risposta di Claude: toglie i crediti che e' costata a chi sta usando Jack."""
    chi = _UTENTE.get()
    if not chi or chi.get("interno") or chi.get("senza_limiti") or costo <= 0:
        return
    quanti = max(1, math.ceil(costo * CREDITI_PER_DOLLARO))
    piano = chi["piano"]

    def togli(dati: dict) -> None:
        s = _stato(dati, piano)
        _togli(s, piano, quanti)
        dati[_CHIAVE] = s
        chi["claude"] = _puo(s, piano)  # finiti a meta' lavoro: dal prossimo passo i modelli gratuiti

    await asyncio.to_thread(preferenze.aggiorna_interni, chi["username"], togli)


# ---------------------------------------------------------------- crediti extra e stato

def aggiungi_extra(username: str, quanti: int) -> int:
    """Aggiunge crediti extra (dopo un pagamento, o regalati). Ritorna il nuovo totale."""
    totale = [0]
    piano = piani.piano_di(username)

    def metti(dati: dict) -> None:
        s = _stato(dati, piano)
        s["extra"] = max(0, s["extra"] + int(quanti))
        dati[_CHIAVE] = s
        totale[0] = s["extra"]

    preferenze.aggiorna_interni(username, metti)
    return totale[0]


def stato(username: str) -> dict:
    """Per Impostazioni › Piano: quanto resta nelle due barre, quando si ricaricano, crediti extra e regole."""
    regole = {"ore_batteria": ORE_BATTERIA, "piani": CREDITI, "pacchetti": PACCHETTI}
    if not username:
        return {"senza_limiti": False, **regole}
    if piani._senza_limiti(username):
        return {"senza_limiti": True, **regole}
    piano = piani.piano_di(username)
    s = _stato(preferenze.interni(username), piano)
    regola = CREDITI[piano]
    usata = s["batteria_usata"]
    piena = _ora() + usata * ORE_BATTERIA * 3600 / regola["batteria"] if usata > 0 else None
    return {
        "senza_limiti": False, **regole,
        "batteria_rimasti": max(0, math.floor(regola["batteria"] - usata)),
        "batteria_piena": _quando(piena) if piena else "",
        "settimana_rimasti": max(0, regola["settimana"] - int(s["settimana_usati"])),
        "settimana_riparte": _lunedi_prossimo().isoformat(),
        "extra": s["extra"],
        "extra_utili": piano != "gratis",
    }
