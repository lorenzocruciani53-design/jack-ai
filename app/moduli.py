"""Il corpo delle richieste, mentre Jack lo apre. Piccolo da mandare, puo' diventare enorme: un JSON fatto di pezzetti vuoti pesa
decine di volte tanto, e un modulo puo' portare mille testi da un mega, che restano tutti in memoria. Qui si contano, per ogni
persona, finche' Jack non ha finito di rispondere (main._LimiteCorpo). Si provano con tests/test_corpi_aperti.py."""
from __future__ import annotations

import contextvars

import starlette.requests
from starlette.datastructures import FormData
from starlette.formparsers import MultiPartException, MultiPartParser

from . import argini

APERTI = argini.Conto(100 * 2**20, 24 * 2**20)   # byte: i JSON aperti e i testi dei moduli
FILE = argini.Conto(400, 100, disco=True)        # quanti, non quanto pesano: il sistema ne tiene aperti un numero limitato
TESTI = 2 * 2**20       # byte: quello che si scrive insieme ai file, in tutto un modulo
TESTATA = 8 * 1024      # byte: il nome di un file, e poco altro
SCATTO = 64 * 1024
PICCOLO = 16 * 1024     # sotto non si conta: sono quasi tutte
TROPPE_COSE = "Stai facendo troppe cose insieme: riprova tra un minuto."
TROPPO_LUNGO = "Il messaggio è troppo lungo: mettilo in un file e allegalo."


class Aperti(list):
    """I posti presi da una richiesta: si lasciano quando e' finita. rifiuto: (stato, motivo), se non ce n'era piu'."""
    rifiuto: tuple[int, str] | None = None

    def lascia(self) -> None:
        while self:
            self.pop().libera()


DELLA_RICHIESTA: contextvars.ContextVar[Aperti | None] = contextvars.ContextVar("jack_aperti", default=None)


def _prende(quanto: int, conto: argini.Conto, motivo: str) -> argini.Carico | None:
    chi, aperti = argini.CHI.get(), DELLA_RICHIESTA.get()
    if chi.startswith("rete:"):   # non e' entrato: ha un conto a parte. File non ne deve mandare
        quanto, conto = 2**20 if conto is FILE else quanto, argini.DA_FUORI
    posto = argini.carico(quanto, chi, conto)
    if aperti is not None:
        if posto is None:
            aperti.rifiuto = 503, motivo
        else:
            aperti.append(posto)
    return posto


def peso_aperto(grezzo: bytes) -> int:
    """Quanto occupa un JSON aperto, per eccesso: i testi (con una faccina dentro, quattro volte tanto) e ogni pezzetto."""
    testi = len(grezzo) * (1 if grezzo.isascii() and b"\\u" not in grezzo else 4)
    return testi + min(200 * grezzo.count(b"{") + 104 * grezzo.count(b"[") + 72 * (grezzo.count(b",") + grezzo.count(b":")), 40 * 2**20)


def ci_sta(grezzo: bytes) -> bool:
    """C'e' posto per aprire questo JSON? Se no, il motivo lo dice main._LimiteCorpo."""
    return len(grezzo) <= PICCOLO or _prende(peso_aperto(grezzo), APERTI, TROPPE_COSE) is not None


class _Modulo(FormData):
    _posti: tuple = ()
    _file: tuple = ()

    async def close(self) -> None:
        await super().close()
        for posto in self._file:
            posto.libera()


class ModuloConFile(MultiPartParser):
    """Un modulo con dei file: quelli vanno subito sul disco, il resto si conta mentre arriva. La libreria da sola terrebbe in memoria
    tutti i testi e ogni file sotto il mega."""
    max_file_size = spool_max_size = SCATTO   # il nome cambia con la versione della libreria

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._scritti, self._contati, self._testata, self._posti, self._posti_file = 0, SCATTO, 0, [], []

    def _no(self, motivo: str, stato: int = 413) -> None:
        aperti = DELLA_RICHIESTA.get()
        if aperti is not None and not aperti.rifiuto:
            aperti.rifiuto = stato, motivo
        raise MultiPartException(motivo)

    def _scrive(self, quanti: int) -> None:
        self._scritti += quanti
        if self._scritti > TESTI:
            self._no(TROPPO_LUNGO)
        while self._scritti > self._contati:
            self._contati += SCATTO
            posto = _prende(4 * SCATTO, APERTI, TROPPE_COSE)
            if posto is None:
                self._no(TROPPE_COSE, 503)
            self._posti.append(posto)

    def _nella_testata(self, quanti: int) -> None:
        self._testata += quanti
        if self._testata > TESTATA:
            self._no("Il nome di un file è troppo lungo.")

    def on_part_begin(self) -> None:
        self._testata = 0
        self._scrive(512)   # anche una parte vuota pesa
        super().on_part_begin()

    def on_header_field(self, data: bytes, start: int, end: int) -> None:
        self._nella_testata(end - start)
        super().on_header_field(data, start, end)

    def on_header_value(self, data: bytes, start: int, end: int) -> None:
        self._nella_testata(end - start)
        super().on_header_value(data, start, end)

    def on_headers_finished(self) -> None:
        super().on_headers_finished()
        if self._current_part.file is not None:
            posto = _prende(1, FILE, argini.TROPPI_FILE)
            if posto is None:
                self._no(argini.TROPPI_FILE, 503)
            self._posti_file.append(posto)

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        if self._current_part.file is None:
            self._scrive(end - start)
        super().on_part_data(data, start, end)

    async def parse(self) -> FormData:
        modulo = _Modulo((await super().parse()).multi_items())
        modulo._posti, modulo._file = self._posti, self._posti_file   # i testi finche' qualcuno li usa, i file finche' non si chiudono
        return modulo


starlette.requests.MultiPartParser = ModuloConFile
