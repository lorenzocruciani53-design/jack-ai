"""Memoria di pochi secondi davanti al database (Supabase).

Ogni messaggio in chat rileggeva lo stesso profilo e le stesse preferenze una decina di volte: con Supabase ogni
lettura e' un viaggio in rete, uno dopo l'altro. Qui la prima lettura resta buona per SECONDI secondi; qualunque
scrittura fatta da questo server la butta subito (Jack gira in un solo processo, quindi non si legge mai un dato
vecchio scritto da qui). Si restituiscono sempre copie: chi modifica il risultato non sporca la memoria.

Ogni scrittura fa anche crescere un numero («generazione»): una lettura partita PRIMA di una scrittura e arrivata
DOPO non si salva in memoria. Prima ci rimetteva il dato vecchio, e la scrittura successiva (si legge tutta la riga,
si cambia un pezzo, si riscrive tutta) cancellava quella di mezzo: crediti scalati che tornavano indietro.

Le letture scadute si buttano da sole (una passata ogni pochi secondi): da quando una scrittura butta solo la riga
del suo utente, senza questa pulizia la memoria terrebbe per sempre una riga per ogni utente mai letto.
"""
from __future__ import annotations

import copy
import threading
import time

SECONDI = 5.0
_MAX_GENERAZIONI = 50000  # chiavi di cui si ricorda il numero: oltre, si riparte (e si butta tutta la memoria)


class Cache:
    """Avvolge un backend: i metodi in `letture` passano dalla memoria (chiave = primo argomento).
    I metodi in `scritture_per_chiave` cambiano solo la riga del loro primo argomento: buttano solo quella.
    I metodi in `passanti` leggono soltanto (senza memoria): non buttano niente.
    Tutti gli altri metodi svuotano tutta la memoria (prima e dopo la chiamata) e vanno dritti al database."""

    def __init__(self, backend, letture: set[str], scritture_per_chiave: set[str] | None = None,
                 passanti: set[str] | None = None):
        self._backend = backend
        self._letture = set(letture)
        self._per_chiave = set(scritture_per_chiave or ())
        self._passanti = set(passanti or ())
        self._dati: dict[tuple, tuple[float, object]] = {}
        self._serratura = threading.Lock()
        self._generazione = 0                   # cresce a ogni scrittura «di tutti»
        self._generazioni: dict = {}            # chiave -> cresce a ogni scrittura di quella chiave
        self._pulita = time.monotonic()         # quando si sono buttate l'ultima volta le letture scadute

    def svuota(self) -> None:
        with self._serratura:
            self._generazione += 1
            self._dati.clear()

    def _svuota_chiave(self, chiave) -> None:
        with self._serratura:
            if len(self._generazioni) >= _MAX_GENERAZIONI and chiave not in self._generazioni:
                self._generazioni.clear()
                self._generazione += 1
                self._dati.clear()
            self._generazioni[chiave] = self._generazioni.get(chiave, 0) + 1
            for k in [k for k in self._dati if k[1] == chiave]:
                del self._dati[k]

    def __getattr__(self, nome):
        attributo = getattr(self._backend, nome)
        if not callable(attributo):
            return attributo
        if nome in self._letture:
            def leggi(chiave, *altri, **opzioni):
                k = (nome, chiave, *altri, *sorted(opzioni.items()))
                adesso = time.monotonic()
                with self._serratura:
                    trovato = self._dati.get(k)
                    prima = (self._generazione, self._generazioni.get(chiave, 0))
                if trovato and adesso - trovato[0] < SECONDI:
                    return copy.deepcopy(trovato[1])
                valore = attributo(chiave, *altri, **opzioni)
                copia = copy.deepcopy(valore)  # fuori dalla serratura: gli altri non aspettano la copia
                with self._serratura:
                    # Solo se nel frattempo nessuno ha scritto: se no questo dato potrebbe essere gia' vecchio.
                    if prima == (self._generazione, self._generazioni.get(chiave, 0)):
                        self._dati[k] = (adesso, copia)
                    if adesso - self._pulita >= max(SECONDI, 1.0):  # via le letture scadute: la memoria non cresce
                        self._pulita = adesso
                        for scaduta in [x for x, (quando, _) in self._dati.items() if adesso - quando >= SECONDI]:
                            del self._dati[scaduta]
                return valore
            return leggi
        if nome in self._passanti:
            return attributo
        if nome in self._per_chiave:
            def scrivi_chiave(chiave, *altri, **opzioni):
                self._svuota_chiave(chiave)
                try:
                    return attributo(chiave, *altri, **opzioni)
                finally:
                    self._svuota_chiave(chiave)
            return scrivi_chiave

        def scrivi(*argomenti, **opzioni):
            self.svuota()
            try:
                return attributo(*argomenti, **opzioni)
            finally:
                self.svuota()
        return scrivi
