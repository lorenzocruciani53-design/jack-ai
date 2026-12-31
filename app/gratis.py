"""Il Gratis a gradini (31/12/2026, deciso con Lorenzo): chi non paga usa l'AI a pagamento, con un massimo al mese per TUTTI insieme.

SPENTO finche' chi gestisce Jack non mette il massimo del mese (Impostazioni › Gestione, o GRATIS_TETTO_MESE su Render) e non c'e' la
chiave a pagamento: fino ad allora Gratis resta quello di sempre (crediti.CREDITI["gratis"]).

I gradini, dal primo all'ultimo a cui si rinuncia quando i soldi del mese calano:
1. BASE: 75 messaggi a settimana, 25 ogni 6 ore (crediti.CREDITI["gratis_gradini"]). Restano fino all'ultimo; finiti i soldi del mese
   rispondono le AI gratuite, con gli stessi limiti.
2. SITI: uno a settimana col cervello migliore, con la prima modifica compresa (credito.offerta).
3. EXTRA: altri 75 messaggi a settimana, solo col «barattolo»: i soldi AVANZATI dalla settimana scorsa, che e' gia' finita. Cosi' nessuno
   toglie niente a nessuno e non si deve indovinare chi usera' poco.

I conti sono in dollari, come li fa pagare il servizio. Il massimo si scrive in euro e si tratta come se fossero dollari: cosi' in euro si
spende un po' meno, mai di piu'. Il blocco sicuro va messo anche nella Console del servizio (vedi provider_claude.py).
"""
from __future__ import annotations

import calendar
import os
import sys
import threading
import time
from datetime import timedelta

from . import config, crediti, preferenze

RIGA = "_gratis_gradini"
MASSIMO_TETTO = 1000        # euro al mese: oltre e' quasi certo un errore di battitura
SITI_A_SETTIMANA = 1
TETTO_SITO = 0.40           # dollari: un sito costa di solito la meta' (credito.STIMA); oltre, lo finiscono le AI gratuite
TETTO_MODIFICA = 0.10
# Quanto deve restare del mese, rispetto a quello che servirebbe per arrivare in fondo, perche' un gradino resti aperto.
RISERVA_EXTRA, RISERVA_SITI = 0.6, 0.3
_CAMPI = ("_tetto", "_dal", "_mesi", "_settimane")   # le preferenze interne tengono solo i nomi col trattino basso
OGNI = 60                   # secondi tra una lettura e l'altra

_lock = threading.Lock()
_letto: dict = {"dati": None, "quando": float("-inf")}
_da_salvare: dict[tuple[str, str], list[float]] = {}   # (mese, settimana) -> [tutto, di cui extra], non ancora nel database
_salva_in_corso = [False]
_prima_lettura = threading.Lock()
_versione = [0]             # cresce a ogni salvataggio: una lettura cominciata prima e' vecchia, e si butta
_volo_lock = threading.Lock()
_in_volo = [0.0]            # dollari che possono costare al massimo le risposte cominciate e non finite


def _prima(settimane: int = 1) -> str:
    anno, numero, _ = (crediti._adesso() - timedelta(days=7 * settimane)).isocalendar()
    return f"{anno}-W{numero:02d}"


def _leggi() -> None:
    versione = _versione[0]
    try:
        dati = preferenze.interni(RIGA)
    except Exception as exc:  # noqa: BLE001 - database irraggiungibile: vale l'ultima lettura
        print(f"[gratis] conti non letti: {exc!r}", file=sys.stderr)
        return
    with _lock:
        if versione == _versione[0]:
            _letto["dati"] = {k: dati.get(k) for k in _CAMPI}


def _dati() -> dict:
    """I conti in memoria. La prima volta si leggono subito; poi si rileggono in sottofondo, e nessuna risposta aspetta il database."""
    if _letto["dati"] is None:   # chi arriva insieme aspetta la stessa lettura: se no per un attimo il Gratis a gradini sembrava spento
        with _prima_lettura:
            if _letto["dati"] is None:
                _leggi()
                _letto["quando"] = time.monotonic()
    elif time.monotonic() - _letto["quando"] >= OGNI:
        _letto["quando"] = time.monotonic()
        threading.Thread(target=_leggi, name="gratis-conti", daemon=True).start()
    return _letto["dati"] or {}


def _numero(testo) -> float:
    try:
        n = float(testo)
    except (TypeError, ValueError):
        return 0.0
    return min(n, float(MASSIMO_TETTO)) if n > 0 else 0.0   # anche «nan» finisce qui


def tetto() -> float:
    """Il massimo del mese per tutti insieme. Quello scritto in Gestione vale piu' della variabile su Render, anche se e' zero."""
    scritto = _dati().get("_tetto")
    return _numero(os.environ.get("GRATIS_TETTO_MESE") if scritto is None else scritto)


def acceso() -> bool:
    """Il Gratis a gradini vale? Non cambia quando finiscono i soldi del mese: i limiti restano quelli, cambia solo chi risponde."""
    return bool(getattr(config, "ANTHROPIC_API_KEY", "")) and tetto() > 0


def imposta_tetto(euro) -> float:
    """Da Gestione. ValueError (per chi scrive) se non e' una cifra buona. 0 = spento."""
    if isinstance(euro, bool) or not isinstance(euro, (int, float)) or not 0 <= euro <= MASSIMO_TETTO:
        raise ValueError(f"Scrivi una cifra tra 0 e {MASSIMO_TETTO} euro.")

    def metti(d: dict) -> None:
        if euro > 0 and not _numero(d.get("_tetto")):
            d["_dal"] = crediti._ora()   # il barattolo si riempie da qui: prima non c'era niente da avanzare
        d["_tetto"] = round(float(euro), 2)
    preferenze.aggiorna_interni(RIGA, metti)
    with _lock:
        _versione[0] += 1
    _leggi()
    return tetto()


# ------------------------------------------------------------------ quanto si e' speso, e quanto resta

def _speso(gruppo: str, chiave: str) -> tuple[float, float]:
    """(tutto, di cui extra) di un mese o di una settimana, compreso quello che non e' ancora nel database."""
    voce = (_dati().get(gruppo) or {}).get(chiave) or [0, 0]
    indice = 0 if gruppo == "_mesi" else 1
    with _lock:
        nuovi = [v for k, v in _da_salvare.items() if k[indice] == chiave]
    return float(voce[0]) + sum(v[0] for v in nuovi), float(voce[1]) + sum(v[1] for v in nuovi)


def resta() -> float:
    """Dollari che restano questo mese per tutto il Gratis, tolto anche quello che possono costare le risposte in corso."""
    return tetto() - _speso("_mesi", crediti._mese())[0] - _in_volo[0]


def impegna(dollari: float) -> bool:
    """Prima di chiamare l'AI a pagamento: mette da parte il massimo che puo' costare. False se non ci sta: cosi' anche con cento
    richieste nello stesso momento il massimo del mese non si passa. Poi `libera`."""
    with _volo_lock:
        if resta() < dollari:
            return False
        _in_volo[0] += dollari
        return True


def libera(dollari: float) -> None:
    with _volo_lock:
        _in_volo[0] = max(0.0, _in_volo[0] - dollari)


def _per_arrivare_in_fondo() -> float:
    """Quanto dovrebbe restare oggi, spendendo uguale ogni giorno."""
    oggi = crediti._adesso()
    giorni = calendar.monthrange(oggi.year, oggi.month)[1]
    return tetto() * (giorni - oggi.day + 1) / giorni


def barattolo() -> float:
    """Dollari avanzati dalla settimana scorsa, meno quelli gia' usati in extra questa settimana."""
    dal, lunedi = float(_dati().get("_dal") or 0), crediti._inizio_settimana().timestamp()
    if not dal:   # acceso da Render e nessuna spesa ancora: non c'e' niente che possa essere avanzato
        return 0.0
    accesa = min(1.0, max(0.0, (lunedi - dal) / (7 * 86400)))   # la settimana scorsa poteva essere accesa solo da giovedi'
    avanzati = tetto() * 12 / 52 * accesa - _speso("_settimane", _prima())[0]
    return max(0.0, avanzati) - _speso("_settimane", crediti._settimana())[1]


def base_aperta() -> bool:
    return acceso() and resta() > 0


def siti_aperti() -> bool:
    return acceso() and resta() > max(TETTO_SITO, RISERVA_SITI * _per_arrivare_in_fondo())


def extra_aperti() -> bool:
    return acceso() and barattolo() > 0 and resta() > RISERVA_EXTRA * _per_arrivare_in_fondo()


# ------------------------------------------------------------------ la spesa, risposta per risposta

def segna(dollari: float, extra: bool = False) -> None:
    """Una risposta e' costata questo. Si somma al database in sottofondo."""
    if dollari <= 0:
        return
    with _lock:
        voce = _da_salvare.setdefault((crediti._mese(), crediti._settimana()), [0.0, 0.0])
        voce[0] += dollari
        voce[1] += dollari if extra else 0
        parti = not _salva_in_corso[0]
        _salva_in_corso[0] = True
    if parti:
        threading.Thread(target=_salva, name="gratis-spesa", daemon=True).start()


def _salva() -> None:
    try:
        while True:
            with _lock:
                pronti = {k: list(v) for k, v in _da_salvare.items() if v[0] > 0}
                if not pronti:
                    _salva_in_corso[0] = False
                    return

            def somma(d: dict) -> None:
                for indice, gruppo, quanti in ((0, "_mesi", 14), (1, "_settimane", 10)):
                    voci = dict(d.get(gruppo) or {})
                    for chiavi, v in pronti.items():
                        prima = voci.get(chiavi[indice]) or [0, 0]
                        voci[chiavi[indice]] = [round(prima[0] + v[0], 6), round(prima[1] + v[1], 6)]
                    d[gruppo] = dict(sorted(voci.items())[-quanti:])
                if not d.get("_dal"):
                    d["_dal"] = crediti._ora()
            scritti: dict = {}

            def scrivi(d: dict) -> None:
                somma(d)
                scritti.update({k: d.get(k) for k in _CAMPI})
            preferenze.aggiorna_interni(RIGA, scrivi)
            with _lock:
                _versione[0] += 1
                _letto["dati"] = scritti
                for k, v in pronti.items():
                    voce = _da_salvare[k]
                    voce[0], voce[1] = voce[0] - v[0], voce[1] - v[1]
                    if voce[0] < 1e-9:
                        del _da_salvare[k]
    except Exception as exc:  # noqa: BLE001 - database irraggiungibile: resta da salvare, si riprova alla prossima
        print(f"[gratis] spesa non salvata, riprovo dopo: {exc!r}", file=sys.stderr)
        with _lock:
            _salva_in_corso[0] = False


def stato() -> dict:
    """Per Gestione."""
    mese, extra = _speso("_mesi", crediti._mese())
    return {"tetto": round(tetto(), 2), "acceso": acceso(), "chiave": bool(getattr(config, "ANTHROPIC_API_KEY", "")), "speso": round(mese, 2),
            "extra": round(extra, 2), "barattolo": round(max(0.0, barattolo()), 2) if acceso() else 0,
            "base": base_aperta(), "siti": siti_aperti(), "extra_aperti": extra_aperti()}
