"""Tentativi sbagliati e limiti (password, PIN, codici, registrazioni, «password dimenticata»): restano anche dopo
un riavvio del server.

Prima stavano solo in memoria: ogni aggiornamento di Render (anche decine al giorno) li azzerava, e chi provava i PIN
ripartiva da capo. Ora ogni registro si conta in memoria (chi prova non aspetta niente) e si salva in sottofondo nella
riga interna «_tentativi» del database; all'avvio si rilegge (carica()).
"""
from __future__ import annotations

import re
import threading
import time

_RIGA = "_tentativi"
_TENUTA = 7 * 86400        # oltre una settimana nessun limite guarda indietro
_MAX_CHIAVI = 3000         # per registro: si tengono le piu' recenti
_MAX_ORARI = 60            # per chiave

# Fino al 20/12/2026 le chiavi dei limiti «per rete» erano l'indirizzo IP in chiaro ("1.2.3.4|utente"). Ora sono
# un'impronta (web_comune.impronta_indirizzo): le chiavi vecchie non si ricaricano, cosi' spariscono dal database
# al primo salvataggio.
_RE_INDIRIZZO = re.compile(r"^(\d{1,3}(\.\d{1,3}){3}|[0-9a-fA-F:.]*:[0-9a-fA-F:.]*)(\||$)")

_lock = threading.Lock()
_REGISTRI: dict[str, "Registro"] = {}
_stato = {"in_corso": False, "sporco": False, "caricato": False}


class Registro(dict):
    """Un dizionario che si salva da solo nel database. I valori sono liste di orari o tuple di numeri.
    Chi modifica una lista dentro (append) chiama cambiato().
    tenuta = per quanti secondi una voce serve (la finestra del limite): oltre non si salva e non si ricarica. I
    registri «per rete» (impronta dell'indirizzo) la mettono corta: nel database restano solo finche' servono."""

    def __init__(self, nome: str, a_tuple: bool = False, tenuta: float | None = None):
        super().__init__()
        self.nome = nome
        self.a_tuple = a_tuple  # valori (errori, fino, ultimo) invece di liste di orari
        self.tenuta = min(float(tenuta), _TENUTA) if tenuta else _TENUTA
        _REGISTRI[nome] = self

    def __setitem__(self, chiave, valore) -> None:
        super().__setitem__(chiave, valore)
        cambiato()

    def pop(self, chiave, *predefinito):
        c = chiave in self
        valore = super().pop(chiave, *predefinito)
        if c:
            cambiato()
        return valore

    def clear(self) -> None:
        if self:
            super().clear()
            cambiato()

    def cambiato(self) -> None:
        cambiato()


def _ultimo(valore) -> float:
    """L'orario piu' recente dentro una voce (lista di orari, o tupla con l'orario in fondo)."""
    try:
        if isinstance(valore, (list, tuple)) and valore:
            return float(max(float(x) for x in valore)) if isinstance(valore, list) else float(valore[-1])
        return float(valore or 0)
    except (TypeError, ValueError):
        return 0.0


def _foto() -> dict:
    """Quello che si salva: solo le voci che servono ancora (al massimo l'ultima settimana), le piu' recenti."""
    ora = time.time()
    fuori: dict[str, dict] = {}
    with _lock:
        for nome, reg in _REGISTRI.items():
            voci = []
            for k, v in list(reg.items()):
                if isinstance(v, list):
                    v = [float(t) for t in v if ora - float(t) < reg.tenuta][-_MAX_ORARI:]
                    if not v:
                        continue
                elif isinstance(v, tuple):
                    v = list(v)
                if ora - _ultimo(v if not isinstance(v, list) else v) > reg.tenuta:
                    continue
                voci.append((str(k), v))
            voci.sort(key=lambda kv: _ultimo(kv[1]), reverse=True)
            fuori[nome] = dict(voci[:_MAX_CHIAVI])
    return fuori


def _salva() -> None:
    from . import preferenze

    time.sleep(1.5)  # piu' errori insieme, un solo salvataggio
    while True:
        with _lock:
            if not _stato["sporco"]:
                _stato["in_corso"] = False
                return
            _stato["sporco"] = False
        foto = _foto()
        try:
            preferenze.aggiorna_interni(_RIGA, lambda d: d.update(_registri=foto))
        except Exception as exc:  # noqa: BLE001 - database irraggiungibile: resta valido quello in memoria
            print(f"[tentativi] salvataggio non riuscito: {exc!r}", flush=True)
            with _lock:
                _stato["in_corso"] = False
            return


def cambiato() -> None:
    with _lock:
        _stato["sporco"] = True
        if _stato["in_corso"] or not _stato["caricato"]:
            return  # se non si e' ancora riletto il database, salvare cancellerebbe quello che c'era
        _stato["in_corso"] = True
    threading.Thread(target=_salva, daemon=True, name="tentativi").start()


def carica() -> None:
    """All'avvio: rilegge i registri salvati (unendoli a quello contato nel frattempo)."""
    from . import preferenze

    try:
        salvati = preferenze.interni(_RIGA).get("_registri") or {}
    except Exception as exc:  # noqa: BLE001
        print(f"[tentativi] lettura non riuscita: {exc!r}", flush=True)
        salvati = {}
    ora = time.time()
    with _lock:
        for nome, voci in (salvati or {}).items():
            reg = _REGISTRI.get(nome)
            if reg is None or not isinstance(voci, dict):
                continue
            for k, v in voci.items():
                if not isinstance(v, list) or not v or ora - _ultimo(v if not reg.a_tuple else tuple(v)) > reg.tenuta:
                    _stato["sporco"] = True  # scaduta (o rovinata): non serve piu', e si risalva senza
                    continue
                if not reg.a_tuple and _RE_INDIRIZZO.match(str(k)):
                    _stato["sporco"] = True  # un indirizzo in chiaro di prima: non si tiene, e si risalva senza
                    continue
                try:
                    valore = (tuple(float(x) for x in v) if reg.a_tuple
                              else [float(x) for x in v if ora - float(x) < reg.tenuta])
                except (TypeError, ValueError):
                    continue
                if not valore:
                    continue
                if dict.__contains__(reg, k):  # contato anche adesso, prima della lettura
                    attuale = dict.__getitem__(reg, k)
                    if isinstance(attuale, list) and isinstance(valore, list):
                        dict.__setitem__(reg, k, sorted(set(attuale) | set(valore))[-_MAX_ORARI:])
                    continue
                dict.__setitem__(reg, k, valore)
        _stato["caricato"] = True
        sporco = _stato["sporco"]
        ripasso, _stato["ripasso"] = not _stato.get("ripasso"), True
    if sporco:
        cambiato()
    if ripasso:
        threading.Thread(target=_ripassa, daemon=True, name="tentativi-ripasso").start()


def _ripassa() -> None:
    """Una volta al giorno si risalva anche se nessuno ha sbagliato niente: cosi' le voci scadute (le impronte degli
    indirizzi) escono dal database, invece di restarci finche' non capita un altro errore."""
    while True:
        time.sleep(86400)
        cambiato()


def recenti(reg: Registro, chiave: str, finestra: float) -> list[float]:
    """Gli orari della chiave negli ultimi `finestra` secondi (e toglie i vecchi)."""
    ora = time.time()
    v = [t for t in reg.get(chiave, []) if ora - t < finestra]
    if v:
        dict.__setitem__(reg, chiave, v)
    elif chiave in reg:
        dict.__delitem__(reg, chiave)
    return v


def aggiungi(reg: Registro, chiave: str, quando: float | None = None) -> None:
    v = list(reg.get(chiave, []))
    v.append(quando or time.time())
    reg[chiave] = v[-_MAX_ORARI:]
