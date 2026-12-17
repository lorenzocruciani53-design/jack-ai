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
- AVVISI come quelli di Claude (vedi `avvisi`): batteria quasi vuota o che finira' prima di ricaricarsi, settimana
  che a questo ritmo finisce prima di lunedi', chat diventata lunga. Ognuno una volta sola, non a ogni messaggio.
- Si tiene conto di COSA consuma (messaggi, Claude in chat, Jack Code, lavori in sottofondo), per la pagina Piano.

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
    {"crediti": 2000, "prezzo": "5 €", "centesimi": 500},
    {"crediti": 4500, "prezzo": "10 €", "centesimi": 1000},
    {"crediti": 12000, "prezzo": "25 €", "centesimi": 2500},
]
CREDITI_PER_DOLLARO = 1000
_CHIAVE = "_crediti"

# Chi sta usando Jack in questo momento (lo imposta ai_router.chat_completion). Serve a Claude per sapere
# se puo' rispondere e a chi togliere i crediti, senza rileggere i dati a ogni passo.
_UTENTE: contextvars.ContextVar[dict | None] = contextvars.ContextVar("crediti_utente", default=None)
# Da dove arriva il lavoro: "chat", "code" (Jack Code) o "lavoro" (in sottofondo, attivita' programmate). Lo
# impostano main e lavori prima di chiamare Jack; serve solo a dire cosa consuma di piu'.
TIPO: contextvars.ContextVar[str] = contextvars.ContextVar("crediti_tipo", default="chat")
VOCI = {
    "messaggi": "Messaggi in chat",
    "claude": "Risposte di Claude Opus in chat",
    "code": "Jack Code",
    "lavoro": "Lavori in sottofondo e attività programmate",
}
GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
CHAT_LUNGA_CARATTERI = 40_000   # oltre, Jack comincia ad accorciare i messaggi vecchi (ai_router.compatta_storia a 60k)
CHAT_LUNGA_MESSAGGI = 40


class Esauriti(Exception):
    """I crediti sono finiti: il messaggio spiega quando tornano e cosa si puo' fare."""


def _ora() -> float:
    return time.time()


def _adesso() -> datetime:
    return datetime.fromtimestamp(_ora(), piani._fuso())


def _settimana() -> str:
    anno, numero, _ = _adesso().isocalendar()
    return f"{anno}-W{numero:02d}"


def _inizio_settimana() -> datetime:
    adesso = _adesso()
    return (adesso - timedelta(days=adesso.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def _lunedi_prossimo() -> datetime:
    return _inizio_settimana() + timedelta(days=7)


def _voce(tipo: str, claude: bool) -> str:
    return tipo if tipo in ("code", "lavoro") else ("claude" if claude else "messaggi")


def _stato(dati: dict, piano: str) -> dict:
    """Stato aggiornato ad adesso: la batteria si e' ricaricata per il tempo passato, la settimana e' nuova?"""
    regola = CREDITI[piano]
    s = dict(dati.get(_CHIAVE) or {})
    adesso = _ora()
    usata = float(s.get("batteria_usata") or 0)
    passato = max(0.0, adesso - float(s.get("batteria_ora") or adesso))
    usata = max(0.0, usata - passato * regola["batteria"] / (ORE_BATTERIA * 3600))
    s.update(batteria_usata=usata, batteria_ora=adesso)
    if s.get("settimana") != _settimana():
        s.update(settimana=_settimana(), settimana_usati=0, per_tipo={}, avviso_settimana=0)
    s["extra"] = max(0, int(s.get("extra") or 0))
    s["per_tipo"] = dict(s.get("per_tipo") or {})
    s["ultimi"] = [x for x in (s.get("ultimi") or []) if adesso - x[0] <= 3600][-60:]  # per il ritmo dell'ultima ora
    return s


def _disponibili_piano(s: dict, piano: str) -> int:
    regola = CREDITI[piano]
    return max(0, math.floor(min(regola["batteria"] - s["batteria_usata"], regola["settimana"] - s["settimana_usati"])))


def _extra_utili(s: dict, piano: str) -> int:
    return s["extra"] if piano != "gratis" else 0


def _togli(s: dict, piano: str, quanti: int, voce: str = "messaggi") -> None:
    """Prima dal piano; quando una barra e' vuota, dai crediti extra; il resto (una risposta gia' partita) va
    comunque sulle barre, che restano un po' sotto lo zero e si ricaricano dopo."""
    s["per_tipo"][voce] = int(s["per_tipo"].get(voce) or 0) + quanti
    s["ultimi"].append([_ora(), quanti])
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

def prenota_messaggio(username: str, tipo: str = "chat") -> None:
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
        _togli(s, piano, 1, _voce(tipo, False))
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, conta)
    if finiti:
        raise Esauriti(finiti[0])


def restituisci_messaggio(username: str, tipo: str = "chat") -> None:
    """Jack non e' riuscito a rispondere: il credito torna indietro."""
    if not username or piani._senza_limiti(username):
        return
    piano = piani.piano_di(username)

    def ridai(dati: dict) -> None:
        s = _stato(dati, piano)
        s["batteria_usata"] = max(0.0, s["batteria_usata"] - 1)
        s["settimana_usati"] = max(0, int(s["settimana_usati"]) - 1)
        voce = _voce(tipo, False)
        s["per_tipo"][voce] = max(0, int(s["per_tipo"].get(voce) or 0) - 1)
        dati[_CHIAVE] = s

    preferenze.aggiorna_interni(username, ridai)


def _chi(username: str) -> dict | None:
    if not username:
        return None
    if piani._profilo(username) == {}:
        # Nomi che non sono account veri (il banco di prova di Jack, lavori interni): nessun conto.
        return {"username": username, "interno": True, "claude": True, "tipo": TIPO.get()}
    if piani._senza_limiti(username):
        return {"username": username, "senza_limiti": True, "claude": True, "tipo": TIPO.get()}
    piano = piani.piano_di(username)  # database irraggiungibile: Gratis, cioe' prudenti
    s = _stato(preferenze.interni(username), piano)
    return {"username": username, "piano": piano, "claude": piano != "gratis" and _puo(s, piano), "tipo": TIPO.get()}


async def inizia(username: str) -> None:
    """All'inizio di una risposta: chi e', che piano ha, se Claude puo' lavorare per lui (una lettura sola,
    fuori dal ciclo principale, cosi' le altre chat non aspettano)."""
    tipo = TIPO.get()  # letto qui: il thread ha una copia del contesto, ma conviene essere espliciti
    chi = await asyncio.to_thread(_chi, username)
    if chi:
        chi["tipo"] = tipo
    _UTENTE.set(chi)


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
        _togli(s, piano, quanti, _voce(chi.get("tipo") or "chat", True))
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


def accredita_pagamento(username: str, quanti: int, id_pagamento: str) -> tuple[bool, int]:
    """Crediti extra comprati: si aggiungono UNA volta sola per pagamento (Stripe puo' avvisare piu' volte, e
    anche il ritorno dalla pagina di pagamento li conferma). Ritorna (aggiunti adesso?, totale extra)."""
    esito = [False, 0]
    piano = piani.piano_di(username)

    def metti(dati: dict) -> None:
        fatti = list(dati.get("_pagamenti") or [])
        s = _stato(dati, piano)
        if id_pagamento not in fatti:
            s["extra"] += int(quanti)
            fatti.append(id_pagamento)
            dati["_pagamenti"] = fatti[-500:]
            esito[0] = True
        dati[_CHIAVE] = s
        esito[1] = s["extra"]

    preferenze.aggiorna_interni(username, metti)
    return esito[0], esito[1]


# ---------------------------------------------------------------- avvisi, come quelli di Claude

def _giorno(momento: datetime) -> str:
    oggi = _adesso().date()
    if momento.date() == oggi:
        return "oggi"
    if momento.date() == oggi + timedelta(days=1):
        return "domani"
    return GIORNI[momento.weekday()]


def _minuti_batteria(s: dict, regola: dict) -> float | None:
    """A questo ritmo (ultima mezz'ora), tra quanti minuti si svuota la batteria? None se si ricarica piu'
    in fretta di quanto la usi."""
    recenti = sum(q for ts, q in s["ultimi"] if _ora() - ts <= 1800)
    netto = recenti / 30 - regola["batteria"] / (ORE_BATTERIA * 60)
    rimasti = regola["batteria"] - s["batteria_usata"]
    return rimasti / netto if netto > 0 and rimasti > 0 else None


def _previsione_settimana(s: dict, regola: dict) -> tuple[datetime | None, str]:
    """(quando finiscono, frase): a questo ritmo i crediti della settimana arrivano a lunedi'?"""
    usati = int(s["settimana_usati"])
    giorni = max(0.25, (_adesso() - _inizio_settimana()).total_seconds() / 86400)
    if usati <= 0:
        return None, ""
    fine = _adesso() + timedelta(days=max(0, regola["settimana"] - usati) / (usati / giorni))
    if fine >= _lunedi_prossimo():
        return None, "A questo ritmo arrivi tranquillo a lunedì."
    return fine, f"A questo ritmo finiscono {_giorno(fine)}."


def avvisi(username: str, messaggi_prima: int = 0, caratteri_prima: int = 0, caratteri_dopo: int = 0) -> list[dict]:
    """Dopo una risposta: cosa dire, una volta sola, perche' l'utente usi bene il suo piano.
    [{"tipo": "crediti" | "chat_lunga", "testo": ...}]"""
    fuori: list[dict] = []
    if not username:
        return fuori
    senza = piani._senza_limiti(username)
    piano = "max" if senza else piani.piano_di(username)
    if not senza:
        regola = CREDITI[piano]

        def guarda(dati: dict) -> None:
            s = _stato(dati, piano)
            uso_b = s["batteria_usata"] / regola["batteria"]
            uso_s = int(s["settimana_usati"]) / regola["settimana"]
            extra = " Se ti servono, in Impostazioni › Piano ci sono i crediti extra." if piano != "gratis" else ""
            # Settimana: al 50% solo se a questo ritmo non arriva a lunedi'; al 75% e al 90% sempre.
            soglia = next((x for x in (90, 75, 50) if uso_s * 100 >= x), 0)
            if soglia > int(s.get("avviso_settimana") or 0):
                s["avviso_settimana"] = soglia
                fine, frase = _previsione_settimana(s, regola)
                if soglia >= 75 or fine:
                    frase = frase[:-1] + ", prima che ripartano lunedì." if fine else frase
                    fuori.append({"tipo": "crediti", "testo": f"Hai usato il {soglia}% dei crediti della settimana. {frase}"
                                  + (extra if fine or soglia >= 90 else "")})
            # Batteria: all'80%, o prima se a questo ritmo si svuota entro mezz'ora. Si riarma sotto il 40%.
            if uso_b < 0.4:
                s["avviso_batteria"] = False
            minuti = _minuti_batteria(s, regola)
            if not fuori and not s.get("avviso_batteria") and (uso_b >= 0.8 or (uso_b >= 0.5 and minuti is not None and minuti <= 30)):
                s["avviso_batteria"] = True
                piena = _ora() + s["batteria_usata"] * ORE_BATTERIA * 3600 / regola["batteria"]
                ritmo = f" A questo ritmo finiscono tra circa {max(1, round(minuti))} minuti." if minuti is not None and minuti <= 90 else ""
                fuori.append({"tipo": "crediti", "testo": f"Hai usato il {min(100, round(uso_b * 100))}% dei crediti di queste ore.{ritmo} "
                              f"Si ricaricano da soli: pieni {_quando(piena)}."})
            dati[_CHIAVE] = s

        preferenze.aggiorna_interni(username, guarda)
    if (caratteri_prima < CHAT_LUNGA_CARATTERI <= caratteri_dopo
            or messaggi_prima < CHAT_LUNGA_MESSAGGI <= messaggi_prima + 2):
        costo = ("le risposte di Claude usano più crediti e " if piano != "gratis" and not senza else "")
        fuori.append({"tipo": "chat_lunga", "testo": "Questa chat è diventata lunga: a ogni risposta Jack la rilegge, quindi "
                      f"{costo}l'inizio lo ricorda meno bene. Per un argomento nuovo conviene una chat nuova."})
    return fuori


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
        "previsione": _previsione_settimana(s, regola)[1],
        "per_tipo": [{"voce": VOCI[k], "crediti": v} for k, v in sorted(s["per_tipo"].items(), key=lambda x: -x[1])
                     if k in VOCI and v > 0],
    }
