"""Il poco che lo schermo nuovo di Linux (Wayland) dice a ogni programma, anche a chi non ha finestre: da quanto nessuno tocca mouse e tastiera, e che cosa fa
ogni tasto (25/12/2026). Lo usa app/linux_kde.py.

Si parla con lo schermo sul suo filo, senza librerie: sono messaggi corti, fatti di numeri (chi, che cosa, quanto e' lungo). Jack chiede due cose e poi ascolta:
«avvisami quando per un decimo di secondo non si tocca niente, e quando si ricomincia» (ext_idle_notify, la stessa domanda di chi spegne lo schermo per risparmiare) e «che
tastiera c'e'» (wl_keyboard). Non sa, e non puo' sapere, che cosa si scrive ne' dove: quello Wayland lo dice solo alla finestra davanti."""
from __future__ import annotations

import array
import os
import socket
import struct
import threading
import time

SOGLIA = 0.1   # secondi: quanto deve durare la quiete perche' lo schermo lo dica
_VIDEO = 3.0   # il Plasma fino al 6.3, con un video acceso, la quiete non la dice mai: dopo tanti secondi conta solo se il mouse si muove
_TASTIERA = 2  # wl_seat: ha una tastiera
_O: dict = {"prova": 0.0}
_CHIAVE = threading.Lock()


class _Onde(threading.Thread):
    def __init__(self, filo):
        super().__init__(daemon=True, name="jack-onde")
        self.filo, self.dietro, self.manici = filo, b"", []
        self.prossimo, self.globali, self.chi, self.detto = 2, {}, {}, False   # chi: numero dell'oggetto -> che cos'e'; detto: l'elenco di quello che sa fare e' arrivato tutto
        self.stato = (False, time.monotonic())              # (quiete?, da quando lo si sa)
        self.nuova, self.mappa, self.viva, self.dove, self.mosso = False, "", True, None, 0.0
        self.registro = self._nasce("registro")
        self._manda(1, 1, struct.pack("<I", self.registro))
        self._manda(1, 0, struct.pack("<I", self._nasce("elenco finito")))

    # ---- scrivere
    def _nasce(self, che: str) -> int:
        n, self.prossimo = self.prossimo, self.prossimo + 1
        self.chi[n] = che
        return n

    def _manda(self, a: int, che: int, dati: bytes) -> None:
        self.filo.sendall(struct.pack("<II", a, (len(dati) + 8) << 16 | che) + dati)

    def _lega(self, che: str, versione: int) -> int:
        nome, sua = self.globali[che]
        testo, n = che.encode() + b"\0", self._nasce(che)
        self._manda(self.registro, 0, struct.pack("<II", nome, len(testo)) + testo + b"\0" * (-len(testo) % 4) + struct.pack("<II", min(sua, versione), n))
        return n

    # ---- leggere
    def mangia(self, dati: bytes) -> None:
        """I messaggi arrivano a pezzi, anche piu' d'uno insieme."""
        self.dietro += dati
        while len(self.dietro) >= 8:
            chi, x = struct.unpack_from("<II", self.dietro)
            lungo = x >> 16
            if lungo < 8:
                raise OSError("Wayland: un messaggio senza senso")
            if len(self.dietro) < lungo:
                return
            corpo, self.dietro = self.dietro[8:lungo], self.dietro[lungo:]
            self._uno(self.chi.get(chi, "schermo" if chi == 1 else ""), x & 0xFFFF, corpo)

    def _uno(self, da: str, che: int, corpo: bytes) -> None:
        if da == "schermo" and che == 0:
            raise OSError("Wayland: " + corpo[12:].split(b"\0")[0].decode("utf-8", "replace"))
        if da == "registro" and che == 0:
            nome, lungo = struct.unpack_from("<II", corpo)
            self.globali[corpo[8:8 + lungo - 1].decode()] = (nome, struct.unpack_from("<I", corpo, 8 + (lungo + 3 & ~3))[0])
        elif da == "registro" and che == 1:
            self.globali = {k: v for k, v in self.globali.items() if v[0] != struct.unpack("<I", corpo)[0]}
        elif da == "elenco finito":
            self.detto = True
            self._si_presenta()
        elif da == "wl_seat" and che == 0 and struct.unpack("<I", corpo)[0] & _TASTIERA and "tastiera" not in self.chi.values():
            self._manda(self.posto, 1, struct.pack("<I", self._nasce("tastiera")))
        elif da == "tastiera" and che == 0:
            self._tastiera(*struct.unpack("<II", corpo))
        elif da == "quiete" and che in (0, 1):
            self.stato = (che == 0, time.monotonic())

    def _si_presenta(self) -> None:
        if "wl_seat" not in self.globali:
            return
        self.posto = self._lega("wl_seat", 5)
        if "ext_idle_notifier_v1" in self.globali:
            self.nuova = self.globali["ext_idle_notifier_v1"][1] >= 2   # sa contare solo le mani dell'utente, anche con un video acceso
            guarda = self._lega("ext_idle_notifier_v1", 2)
            self._manda(guarda, 2 if self.nuova else 1, struct.pack("<III", self._nasce("quiete"), round(SOGLIA * 1000), self.posto))

    def _tastiera(self, forma: int, lunga: int) -> None:
        """La mappa dei tasti arriva come un file gia' aperto."""
        manico = self.manici.pop(0) if self.manici else -1
        if manico < 0:
            return
        try:
            if forma == 1 and lunga < 4_000_000:
                self.mappa = os.pread(manico, lunga, 0).split(b"\0")[0].decode("utf-8", "replace")
        except OSError:
            pass
        finally:
            os.close(manico)

    def _un_giro(self) -> None:
        dati, di_fianco, _segni, _da = self.filo.recvmsg(65536, socket.CMSG_SPACE(16 * array.array("i").itemsize))
        for livello, tipo, d in di_fianco:
            if livello == socket.SOL_SOCKET and tipo == socket.SCM_RIGHTS:
                manici = array.array("i")
                manici.frombytes(d[:len(d) - len(d) % manici.itemsize])
                self.manici += list(manici)
        if not dati:
            raise OSError("Wayland ha chiuso")
        self.mangia(dati)

    def run(self) -> None:
        try:
            while True:
                self._un_giro()
        except Exception:  # noqa: BLE001 - lo schermo e' ripartito: ci si ricollega alla prossima domanda
            self.viva = False
            self.filo.close()


def _collega() -> _Onde | None:
    """Il filo con lo schermo; se cade si rifa', non piu' di una volta ogni cinque secondi. None = qui non c'e'."""
    with _CHIAVE:
        o = _O.get("onde")
        if o and o.viva:
            return o
        if time.monotonic() < _O["prova"]:
            return None
        _O["prova"] = time.monotonic() + 5
        nome = os.environ.get("WAYLAND_DISPLAY") or "wayland-0"
        try:
            filo = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            filo.connect(nome if nome.startswith("/") else os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", nome))
            o = _O["onde"] = _Onde(filo)
            o.start()
        except (OSError, AttributeError):
            return None
        fine = time.monotonic() + 1.0
        while time.monotonic() < fine and o.viva and not (o.mappa and "quiete" in o.chi.values()):
            time.sleep(0.01)
        return o


def fermo_da(posizione) -> float | None:
    """Da quanti secondi nessuno (ne' l'utente ne' Jack) tocca mouse e tastiera. None = qui non si sa. Finche' si sta toccando qualcosa si sa solo che non e' passato
    un decimo di secondo: si dice il massimo, cosi' un gesto di Jack non sembra mai piu' recente di quello che e'."""
    o = _collega()
    if not o or "quiete" not in o.chi.values():
        return None
    (quiete, da), adesso = o.stato, time.monotonic()
    if quiete:
        return adesso - da + SOGLIA
    if not o.nuova and adesso - da > _VIDEO:
        dove = posizione()
        if dove != o.dove:
            o.dove, o.mosso = dove, adesso
        return adesso - o.mosso
    return min(SOGLIA, adesso - da)


def con_la_scheda() -> bool | None:
    """Lo schermo lo disegna la scheda grafica? Chi la usa si lascia dare le immagini gia' pronte dalla memoria della scheda, e lo dice a tutti. None = non si sa."""
    o = _collega()
    return "zwp_linux_dmabuf_v1" in o.globali if o and o.detto else None


def tastiera() -> str:
    """La mappa dei tasti in uso, scritta come la scrive xkb. "" = non si sa."""
    o = _collega()
    return o.mappa if o else ""
