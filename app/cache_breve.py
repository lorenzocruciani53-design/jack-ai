"""Memoria di pochi secondi davanti al database (Supabase).

Ogni messaggio in chat rileggeva lo stesso profilo e le stesse preferenze una decina di volte: con Supabase ogni
lettura e' un viaggio in rete, uno dopo l'altro. Qui la prima lettura resta buona per SECONDI secondi; qualunque
scrittura fatta da questo server la butta subito (Jack gira in un solo processo, quindi non si legge mai un dato
vecchio scritto da qui). Si restituiscono sempre copie: chi modifica il risultato non sporca la memoria.
"""
from __future__ import annotations

import copy
import threading
import time

SECONDI = 5.0


class Cache:
    """Avvolge un backend: i metodi in `letture` passano dalla memoria (chiave = primo argomento),
    tutti gli altri metodi la svuotano (prima e dopo la chiamata) e vanno dritti al database."""

    def __init__(self, backend, letture: set[str]):
        self._backend = backend
        self._letture = set(letture)
        self._dati: dict[tuple, tuple[float, object]] = {}
        self._serratura = threading.Lock()

    def svuota(self) -> None:
        with self._serratura:
            self._dati.clear()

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
                if trovato and adesso - trovato[0] < SECONDI:
                    return copy.deepcopy(trovato[1])
                valore = attributo(chiave, *altri, **opzioni)
                with self._serratura:
                    self._dati[k] = (adesso, copy.deepcopy(valore))
                return valore
            return leggi

        def scrivi(*argomenti, **opzioni):
            self.svuota()
            try:
                return attributo(*argomenti, **opzioni)
            finally:
                self.svuota()
        return scrivi
