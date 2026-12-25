"""KDE Plasma con lo schermo nuovo di Linux (Wayland): Fedora KDE, Kubuntu, openSUSE, SteamOS di adesso (25/12/2026).

Su Wayland un programma vede solo se stesso. Il resto KDE lo da' per strade sue, e Jack passa solo da quelle:
- le finestre, e dov'e' il mouse: KWin, il programma che disegna le finestre, fa girare i pezzetti di codice che gli si danno. Quello di Jack nasce quando
  serve e finisce con Jack: non resta niente nel computer;
- il mouse e la tastiera: il «portale» dell'assistenza a distanza. E' KDE che chiede all'utente se va bene: una volta sola, poi si ricorda la risposta. Finche'
  Jack li puo' usare c'e' un'icona nella barra, e da li' l'utente glieli toglie quando vuole;
- le foto dello schermo: KWin le da' a tutti dal Plasma 6.8; prima si chiedono a Spectacle, il programma di KDE per le foto;
- gli appunti: Klipper, quelli di KDE;
- da quanto nessuno tocca il computer, e com'e' fatta la tastiera: Wayland lo dice a ogni programma (app/onde_wayland.py).
Se il permesso non c'e' Jack lo dice, e intanto lavora su file, comandi e nel suo browser."""
from __future__ import annotations

import atexit
import contextlib
import glob
import json
import os
import re
import secrets
import select
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from . import linux_tasti
from .linux_x11 import NOMI, _con_la_domanda, _simbolo
from .linux_x11 import NOMI_TASTI  # noqa: F401 - gli stessi nomi dei tasti di sempre
from .mac import ErroreMac

INTANTO = " Intanto lavoro su file, comandi e nel browser di Jack."


# ------------------------------------------------------------------ il pezzo dentro KWin: le finestre

# Lo stesso codice per il Plasma 6 e per il 5, dove le stesse cose hanno altri nomi. Chiede lui a Jack che cosa c'e' da fare: uno script di KWin puo' chiamare, non essere chiamato.
_CORPO = r"""
// Jack per KDE: dove sono le finestre e il mouse, solo per Jack e solo quando lo chiede (app/linux_kde.py).
var sei = typeof workspace.windowList === "function";
function tutte() { return (sei ? workspace.windowList() : workspace.clientList()).filter(function (w) { return w && !w.deleted; }); }
function davanti() { return sei ? workspace.activeWindow : workspace.activeClient; }
function q(r) { return r ? [r.x, r.y, r.width, r.height] : null; }
function qui(w) {
    if (w.activities && w.activities.length && w.activities.indexOf(workspace.currentActivity) < 0) return false;
    if (w.onAllDesktops) return true;
    if (!sei) return w.desktop === workspace.currentDesktop;
    return !w.desktops || !w.desktops.length || w.desktops.some(function (d) { return d.id === workspace.currentDesktop.id; });
}
function schermi() {
    var fuori = [], i;
    if (sei) {
        var ordine = workspace.screenOrder && workspace.screenOrder.length ? workspace.screenOrder : workspace.screens;
        for (i = 0; i < ordine.length; i++) fuori.push(q(ordine[i].geometry));
    } else
        for (i = 0; i < workspace.numScreens; i++) fuori.push(q(workspace.clientArea(KWin.ScreenArea, i, workspace.currentDesktop)));
    return fuori;
}
function libera(w, schermo) {
    if (!schermo) return workspace.clientArea(KWin.MaximizeArea, w);
    if (!sei) return workspace.clientArea(KWin.MaximizeArea, schermo - 1, workspace.currentDesktop);
    var ordine = workspace.screenOrder && workspace.screenOrder.length ? workspace.screenOrder : workspace.screens;
    return workspace.clientArea(KWin.MaximizeArea, ordine[schermo - 1] || w.output, workspace.currentDesktop);
}
function trova(id) {
    var w = tutte().filter(function (x) { return String(x.internalId) === id; })[0];
    if (!w) throw new Error("non c'e' piu'");
    return w;
}
function grande(w) {
    var a = libera(w, 0), f = w.frameGeometry;
    return w.fullScreen || Math.abs(a.x - f.x) < 2 && Math.abs(a.y - f.y) < 2 && Math.abs(a.width - f.width) < 3 && Math.abs(a.height - f.height) < 3;
}
function che(w) {
    if (w.tooltip || w.notification || w.criticalNotification || w.onScreenDisplay || w.splash || w.dndIcon || w.outline || w.inputMethod) return "niente";
    if (/krunner/i.test(String(w.resourceClass || ""))) return "finestra";   // la casella dei comandi: nel Plasma 5 KWin la dice uguale a una barra, e la guardia deve vederla
    if (w.desktopWindow || w.dock) return "scrivania";
    if (w.popupWindow || w.popupMenu || w.dropdownMenu || w.comboBox || w.menu) return "menu";
    return "finestra";
}
var FA = {
    finestre: function () {
        var att = davanti();
        return {finestre: tutte().map(function (w) {
            return {id: String(w.internalId), titolo: String(w.caption || ""), classe: String(w.resourceClass || ""), istanza: String(w.resourceName || ""), scheda: String(w.desktopFileName || ""),
                    pid: w.pid, che: che(w), z: q(w.frameGeometry), intera: q(w.bufferGeometry), dentro: q(w.clientGeometry), ridotta: Boolean(w.minimized || w.hidden) || !qui(w),
                    davanti: w === att || Boolean(w.active), di: w.transientFor ? String(w.transientFor.internalId) : "", blocca: Boolean(w.modal), sopra: w.stackingOrder};
        })};
    },
    schermi: function () { return {schermi: schermi()}; },
    mouse: function () { return {x: workspace.cursorPos.x, y: workspace.cursorPos.y}; },
    davanti: function (d) {
        var w = trova(d.id);
        if (w.minimized) w.minimized = false;
        if (sei) { workspace.activeWindow = w; if (workspace.raiseWindow) workspace.raiseWindow(w); } else workspace.activeClient = w;
        return {ok: true};
    },
    area: function (d) { return {z: q(libera(trova(d.id), d.schermo))}; },
    disponi: function (d) {
        var w = trova(d.id);
        if (w.minimized) w.minimized = false;
        if (w.fullScreen) w.fullScreen = false;
        w.setMaximize(false, false);
        w.frameGeometry = {x: d.x, y: d.y, width: d.w, height: d.h};
        return {ok: true};
    },
    stato: function (d) {
        var w = trova(d.id);
        if (d.che === "icona") w.minimized = true;
        else {
            if (w.minimized) w.minimized = false;
            else if (d.che === "schermo_intero") w.setMaximize(true, true);
            else if (d.che === "normale") { if (w.fullScreen) w.fullScreen = false; w.setMaximize(false, false); }
        }
        return {ok: true, grande: grande(w), icona: Boolean(w.minimized)};
    },
    chiudi: function (d) { trova(d.id).closeWindow(); return {ok: true}; },
    niente: function () { return {ok: true}; }
};
function giro(risposta) {
    callDBus("@DOVE@", "/jack", "ai.jack.Scrivania", "Avanti", "@CHIAVE@", risposta, function (domanda) {
        var r;
        try { var d = JSON.parse(domanda); r = FA[d.fai](d); } catch (e) { r = {errore: String(e)}; }
        giro(JSON.stringify(r));
    });
}
giro("{}");
"""
_VIVE = 20.0   # secondi: dopo 25 KWin smette di aspettare la risposta, e il suo pezzo si ferma. Quello nuovo ci mette un attimo
_LEGGE = ("finestre", "schermi", "mouse", "area")   # queste si possono chiedere due volte
_C: dict = {}
_CHIAVE = threading.RLock()


def _bus(fd: bool = False):
    from . import linux_voci
    if not fd:
        return linux_voci._apri_bus(linux_voci._sessione())
    from jeepney.io.blocking import open_dbus_connection
    return open_dbus_connection(bus=linux_voci._sessione(), enable_fds=True)


def _chiama(c, dove: str, oggetto: str, interfaccia: str, che: str, firma: str | None = None, dati: tuple = (), secondi: float = 4.0):
    """Una domanda a un programma di KDE. -> la risposta (tupla), o _No se dice di no."""
    from jeepney import DBusAddress, HeaderFields, MessageType, new_method_call
    r = c.send_and_get_reply(new_method_call(DBusAddress(oggetto, bus_name=dove, interface=interfaccia), che, firma, dati), timeout=secondi)
    if r.header.message_type is not MessageType.method_return:
        raise _No(str(r.header.fields.get(HeaderFields.error_name) or ""), str((r.body or ("",))[0]))
    return r.body


class _No(Exception):
    """KDE ha risposto di no: (che errore e', come lo spiega)."""


class _Filo:
    """Il discorso fra Jack e il suo pezzo dentro KWin: il pezzo chiede «che c'e' da fare?», e resta in attesa finche' Jack non ha qualcosa da chiedergli."""

    def __init__(self):
        # Due fili: su quello dove si aspetta la risposta di KWin, la prima chiamata del pezzo appena partito andrebbe persa.
        self.c, self.comandi = _bus(), _bus()
        self.nome, self.chiave = f"jack-{os.getpid()}", secrets.token_hex(16)
        self.attesa, self.da = None, 0.0
        try:
            self.kwin = _chiama(self.comandi, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetNameOwner", "s", ("org.kde.KWin",))[0]
            manico, file = tempfile.mkstemp(prefix="jack-", suffix=".js", dir=os.environ.get("XDG_RUNTIME_DIR") or None)
            try:
                with os.fdopen(manico, "w", encoding="utf-8") as f:
                    f.write(_CORPO.replace("@DOVE@", self.c.unique_name).replace("@CHIAVE@", self.chiave))
                self._script("unloadScript", "s", (self.nome,))
                self._script("loadScript", "ss", (file, self.nome))
                self._script("start")
                self._ascolta(5.0)
            finally:
                with contextlib.suppress(OSError):
                    os.unlink(file)
        except BaseException:
            self.chiudi()
            raise

    def _script(self, che: str, firma: str | None = None, dati: tuple = ()):
        return _chiama(self.comandi, "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", che, firma, dati)

    def _ascolta(self, secondi: float) -> dict:
        from jeepney import HeaderFields, MessageType
        fine = time.monotonic() + secondi
        while True:
            m = self.c.receive(timeout=max(0.01, fine - time.monotonic()))
            campi = m.header.fields
            if m.header.message_type is not MessageType.method_call or campi.get(HeaderFields.member) != "Avanti":
                continue
            if campi.get(HeaderFields.sender) != self.kwin or m.body[0] != self.chiave:   # solo KWin, e solo il pezzo di questo Jack
                continue
            self.attesa, self.da = m, time.monotonic()
            return json.loads(m.body[1])

    def vivo(self) -> bool:
        return self.attesa is not None and time.monotonic() - self.da < _VIVE

    def chiedi(self, fai: str, secondi: float, dati: dict) -> dict:
        from jeepney import new_method_return
        m, self.attesa = self.attesa, None
        self.c.send(new_method_return(m, "s", (json.dumps({"fai": fai, **dati}),)))
        return self._ascolta(secondi)

    def chiudi(self) -> None:
        with contextlib.suppress(Exception):
            self._script("unloadScript", "s", (self.nome,))
        for c in (self.c, self.comandi):
            with contextlib.suppress(Exception):
                c.close()


def _domanda(dove: str, oggetto: str, interfaccia: str, che: str, firma: str | None = None, dati: tuple = (), secondi: float = 3.0) -> tuple:
    """Una domanda a un altro pezzo di KDE (gli appunti, la tastiera), sempre sullo stesso filo: se e' caduto se ne apre un altro. _No, OSError o TimeoutError se non va."""
    with _CHIAVE:
        for volta in (1, 2):
            if "domande" not in _C:
                _C["domande"] = _bus()
            try:
                return _chiama(_C["domande"], dove, oggetto, interfaccia, che, firma, dati, secondi)
            except (OSError, TimeoutError):
                with contextlib.suppress(Exception):
                    _C.pop("domande").close()
                if volta == 2:
                    raise
    return ()


def chiedi(fai: str, secondi: float = 4.0, **dati) -> dict:
    """Una cosa che sa o fa KWin («finestre», «davanti»...)."""
    with _CHIAVE:
        for volta in (1, 2):
            f = _C.get("filo")
            try:
                if not f or not f.vivo():
                    if f:
                        _C.pop("filo").chiudi()
                    f = _C["filo"] = _Filo()
                r = f.chiedi(fai, secondi if volta == 2 or fai not in _LEGGE else min(secondi, 1.5), dati)
                if fai not in _LEGGE:
                    _C["gesto"] = time.monotonic()
                if r.get("errore"):
                    raise ErroreMac("Quella finestra non c'e' piu'." if "non c'e' piu'" in r["errore"] else f"La scrivania non ci riesce: {r['errore'][:200]}")
                return r
            except (OSError, TimeoutError, _No) as exc:   # KWin e' ripartito, o la connessione e' caduta: si ricomincia, una volta
                if "filo" in _C:
                    _C.pop("filo").chiudi()
                if volta == 2 or fai not in _LEGGE and isinstance(exc, TimeoutError) and f:
                    raise ErroreMac("La scrivania di questo computer non risponde.") from exc
        raise ErroreMac("La scrivania di questo computer non risponde.")


def pronta() -> bool:
    try:
        return bool(chiedi("schermi", 2.0)["schermi"])
    except Exception:  # noqa: BLE001
        return False


@atexit.register
def _via() -> None:
    """Jack si chiude: niente di suo resta dentro KDE, e il permesso di muovere mouse e tastiera si riconsegna."""
    for cosa in (_C.pop("filo", None), _P.pop("mani", None)):
        if cosa:
            cosa.chiudi()


# ------------------------------------------------------------------ schermi e finestre

def _numero(id_: str) -> int:
    """KWin chiama le finestre con 32 lettere e cifre, Jack con un numero: sempre lo stesso per la stessa finestra, anche per un altro Jack di questo PC."""
    return int(re.sub(r"[^0-9a-f]", "", id_.lower())[:8] or "0", 16) & 0x7FFFFFFF


_ID: dict[int, str] = {}


def _id(numero: int) -> str:
    if int(numero) not in _ID:
        _tutte()
    if int(numero) not in _ID:
        raise ErroreMac("Quella finestra non c'e' piu'.")
    return _ID[int(numero)]


def _tutte() -> list[dict]:
    """Come le dice KWin, dalla piu' sopra."""
    tutte = chiedi("finestre")["finestre"]
    _ID.clear()
    for f in tutte:
        f["numero"] = _numero(f["id"])
        _ID[f["numero"]] = f["id"]
        f["x"], f["y"], f["w"], f["h"] = (round(v) for v in f["z"])
    casella = next((f for f in tutte if "krunner" in f["classe"].lower() and not f["ridotta"]), None)
    for f in tutte if casella else ():   # la casella dei comandi, quando e' aperta, prende i tasti anche se per KWin davanti c'e' ancora la finestra di prima
        f["davanti"] = f is casella
    return sorted(tutte, key=lambda f: -(f["sopra"] or 0))


def schermi() -> list[tuple[int, int, int, int]]:
    return [tuple(round(v) for v in z) for z in chiedi("schermi")["schermi"]]


_FERME: dict[int, tuple[bool, float]] = {}   # finestrella -> (blocca quella che ha sotto, fino a quando vale la risposta)


def _blocca(f: dict) -> bool:
    """Una finestrella che KWin non dice se blocca la sua padrona: i programmi con GTK 3, e tutti col Plasma 5, non glielo fanno sapere. Lo si chiede al programma."""
    ferma, fino = _FERME.get(f["numero"], (False, 0.0))
    if time.monotonic() >= fino:
        from . import linux_voci
        try:
            detto = linux_voci.tiene_ferma(f["pid"], f["titolo"])
        except Exception:  # noqa: BLE001 - l'accessibilita' e' spenta: resta quello che dice KWin
            detto = False
        ferma = detto is not False
        _FERME[f["numero"]] = (ferma, time.monotonic() + (10**6 if detto else 10.0 if ferma else 1.0))
    return ferma


_SENZA_TITOLO = {"krunner": "casella dei comandi di KDE", "plasmashell": "pannello di KDE"}   # il nome l'utente lo legge quando Jack gli chiede il permesso di scriverci


def finestre(ridotte: bool = False) -> list[dict]:
    """Come linux_x11.finestre: prima quella dove vanno i tasti, poi le altre dalla piu' davanti."""
    from . import linux_programmi
    fuori, davanti, tutte = [], 0, _tutte()
    for f in tutte:
        if f["che"] != "finestra" or f["w"] < 40 or f["h"] < 30:
            continue
        titolo, app = " ".join(f["titolo"].split()), linux_programmi.nome_di(f["scheda"] or f["classe"], f["istanza"]) or linux_programmi.nome_di(f["classe"], f["istanza"])
        if not (titolo or app):
            continue
        sua = f["classe"].lower().rsplit(".", 1)[-1]
        titolo = _SENZA_TITOLO.get(sua, titolo) if titolo.lower() in ("", sua, "plasma") else titolo
        x, y, w, h = f["x"], f["y"], f["w"], f["h"]
        a, b, larga, alta = (round(v) for v in f["intera"] or f["z"])
        davanti = f["numero"] if f["davanti"] else davanti
        ombra = [x - a, a + larga - x - w, y - b, b + alta - y - h]
        fuori.append({"numero": f["numero"], "app": app or titolo, "titolo": titolo, "pid": f["pid"], "classe": f["classe"], "x": x, "y": y, "w": w, "h": h,
                      "ridotta": f["ridotta"], "di": _numero(f["di"]) if f["di"] else 0, "blocca": f["blocca"], "dentro": (a, b, larga, alta),
                      "ombra": ombra if min(ombra) >= 0 else [0, 0, 0, 0]})
    ci_sono = {f["numero"] for f in fuori}
    for f in fuori:
        f["di"] = f["di"] if f["di"] in ci_sono - {f["numero"]} else 0
        f["blocca"] = f["blocca"] or bool(f["di"]) and _blocca(f)
    for n in _FERME.keys() - ci_sono:
        _FERME.pop(n, None)
    davanti = _con_la_domanda(davanti, fuori)
    fuori.sort(key=lambda f: (f["ridotta"], f["numero"] != davanti))
    return fuori if ridotte else [f for f in fuori if not f["ridotta"]]


def sua_domanda(numero: int) -> int:
    return _con_la_domanda(int(numero), finestre())


def riquadri() -> list[tuple[int, int, int, int]]:
    """I menu e le tendine aperti adesso, dal piu' sopra."""
    return [(f["x"], f["y"], f["w"], f["h"]) for f in _tutte() if f["che"] == "menu" and f["w"] >= 30 and f["h"] >= 16]


def metti_davanti(numero: int) -> bool:
    tutte = finestre(ridotte=True)
    if not any(f["numero"] == int(numero) for f in tutte):
        return False
    numero = _con_la_domanda(int(numero), tutte)
    chiedi("davanti", id=_id(numero))
    fine = time.monotonic() + 1.2
    while time.monotonic() < fine:
        if any(f["numero"] == numero and f["davanti"] for f in _tutte()):
            return True
        time.sleep(0.03)
    return False


def area(numero: int, schermo: int = 0) -> tuple[int, int, int, int]:
    x, y, w, h = (round(v) for v in chiedi("area", id=_id(numero), schermo=int(schermo or 0))["z"])
    return x, y, w, h


def disponi(numero: int, zona: tuple[int, int, int, int]) -> None:
    """Due volte: una finestra che era a tutto schermo la prima volta torna alla misura di prima."""
    x, y, w, h = (int(v) for v in zona)
    for _volta in (1, 2):
        chiedi("disponi", id=_id(numero), x=x, y=y, w=w, h=h)
        time.sleep(0.25)


def stato_finestra(numero: int, che: str) -> bool:
    fine = time.monotonic() + 1.5
    while True:
        r = chiedi("stato", id=_id(numero), che=che)
        if {"schermo_intero": r["grande"], "icona": r["icona"], "normale": not r["grande"] and not r["icona"]}[che]:
            return True
        if time.monotonic() > fine:
            return False
        time.sleep(0.2)


def chiudi(numero: int) -> bool:
    chiedi("chiudi", id=_id(numero))
    return True


# ------------------------------------------------------------------ mouse e tastiera: il permesso lo da' l'utente, a KDE

_PORTALE, _TAVOLO = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop"
_REMOTO = "org.freedesktop.portal.RemoteDesktop"
SCHEDA = "jack"   # la scheda di Jack fra i programmi (jack.desktop, la mette desktop/jack_windows.py)
_P: dict = {}
_MANI = threading.RLock()
ATTESA_PERMESSO = 60.0   # secondi: quanto si aspetta che l'utente risponda a KDE
_PAUSA_NO = 120.0        # dopo un no non si richiede subito
_SUBITO = 1.0            # secondi: un no arrivato prima non l'ha detto nessuno, e' la domanda che non e' comparsa
CHIEDE = ("Per usare mouse e tastiera ci vuole il permesso dell'utente, e lo chiede KDE: sullo schermo del computer c'e' una sua finestra che domanda se Jack puo' controllarlo. "
          "Basta rispondere di si' una volta sola, poi se lo ricorda.")
NEGATO = "Mouse e tastiera non li posso usare: alla finestra di KDE che lo chiedeva e' stato risposto di no. Se si cambia idea, basta dirmelo e KDE lo chiede di nuovo."
TOLTO = "Mouse e tastiera me li hanno appena tolti dall'icona nella barra di KDE. Se si cambia idea, basta dirmelo e KDE lo chiede di nuovo."
NON_CHIESTO = ("Per usare mouse e tastiera ci vuole il permesso dell'utente, ma la domanda di KDE sullo schermo non e' comparsa. Si riprova fra un minuto; se succede ancora, si esce e si "
               "rientra una volta.")
SENZA_PORTALE = ("Per usare mouse e tastiera su KDE serve il suo «portale»: e' il pacchetto xdg-desktop-portal-kde. Dopo averlo installato si esce e si rientra una volta.")


def _file_gettone() -> Path:
    return Path.home() / ".jack" / "kde.permesso"


def _gettone(nuovo: str | None = None) -> str:
    """Il biglietto con cui KDE riconosce chi ha gia' avuto il si' dell'utente. Lo legge solo l'utente, e vale una volta: a ogni uso KDE ne da' un altro."""
    f = _file_gettone()
    if nuovo is None:
        try:
            return f.read_text(encoding="utf-8").strip()
        except OSError:
            return ""
    with contextlib.suppress(OSError):
        if not nuovo:
            f.unlink(missing_ok=True)
            return ""
        f.parent.mkdir(parents=True, exist_ok=True)
        manico = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(manico, "w", encoding="utf-8") as g:
            g.write(nuovo)
    return nuovo


class _Subito(Exception):
    """Il no e' arrivato prima che l'utente potesse leggere la domanda."""


class _Mani:
    """Il permesso di muovere mouse e tastiera: vale finche' Jack e' acceso, o finche' l'utente non lo toglie."""

    def __init__(self):
        self.c, self.sessione, self.pronte, self.richiesta, self.n = _bus(), "", False, "", 0
        for segnale in ("Request", "Session"):
            _chiama(self.c, "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "AddMatch", "s",
                    (f"type='signal',sender='{_PORTALE}',interface='org.freedesktop.portal.{segnale}'",))
        with contextlib.suppress(_No, TimeoutError):   # cosi' KDE nella sua domanda dice «Jack», e non «un'applicazione sconosciuta»; i portali di prima non lo sanno fare
            _chiama(self.c, _PORTALE, _TAVOLO, "org.freedesktop.host.portal.Registry", "Register", "sa{sv}", (SCHEDA, {}))
        try:
            esito, dati = self._chiedi("CreateSession", "a{sv}", (), {"session_handle_token": ("s", f"jack{secrets.token_hex(4)}")}, 10.0)
            if esito:
                raise ErroreMac(SENZA_PORTALE)
            self.sessione = dati["session_handle"][1]
            cose = {"types": ("u", 3), "persist_mode": ("u", 2)}   # tastiera e mouse; e che se lo ricordi
            biglietto = _gettone()
            if biglietto:
                cose["restore_token"] = ("s", biglietto)
            self._chiedi("SelectDevices", "oa{sv}", (self.sessione,), cose, 10.0)
            self.chiesto = time.monotonic()
            self.richiesta = self._manda("Start", "osa{sv}", (self.sessione, ""), {})
        except _No as exc:
            self.chiudi()
            raise ErroreMac(SENZA_PORTALE) from exc
        except BaseException:
            self.chiudi()
            raise

    def _manda(self, che: str, firma: str, dati: tuple, cose: dict) -> str:
        """Le domande che aspettano una risposta dell'utente: il portale da' subito il nome della richiesta, e la risposta arriva dopo."""
        self.n += 1
        return _chiama(self.c, _PORTALE, _TAVOLO, _REMOTO, che, firma, (*dati, {**cose, "handle_token": ("s", f"jack{secrets.token_hex(4)}_{self.n}")}), 20.0)[0]

    def _risposta(self, richiesta: str, secondi: float):
        from jeepney import HeaderFields, MessageType
        fine = time.monotonic() + secondi
        while True:
            m = self.c.receive(timeout=max(0.01, fine - time.monotonic()))
            campi = m.header.fields
            if m.header.message_type is not MessageType.signal:
                continue
            if campi.get(HeaderFields.member) == "Response" and campi.get(HeaderFields.path) == richiesta:
                return m.body
            if campi.get(HeaderFields.member) == "Closed" and campi.get(HeaderFields.path) == self.sessione:
                return 1, {}

    def _chiedi(self, che: str, firma: str, dati: tuple, cose: dict, secondi: float):
        return self._risposta(self._manda(che, firma, dati, cose), secondi)

    def aspetta(self, secondi: float) -> bool:
        """L'utente ha detto di si'? False = non ha ancora risposto."""
        if self.pronte:
            return True
        try:
            esito, dati = self._risposta(self.richiesta, secondi)
        except TimeoutError:
            return False
        if esito or not (dati.get("devices") or ("u", 0))[1] & 3:
            raise _Subito if time.monotonic() - self.chiesto < _SUBITO else PermissionError(NEGATO)
        self.pronte = True
        if dati.get("restore_token"):
            _gettone(dati["restore_token"][1])
        return True

    def fai(self, che: str, firma: str, *dati) -> None:
        _chiama(self.c, _PORTALE, _TAVOLO, _REMOTO, che, "oa{sv}" + firma, (self.sessione, {}, *dati), 5.0)

    def chiudi(self) -> None:
        with contextlib.suppress(Exception):
            if self.sessione:
                _chiama(self.c, _PORTALE, self.sessione, "org.freedesktop.portal.Session", "Close", secondi=2.0)
        with contextlib.suppress(Exception):
            self.c.close()


def _risponde(attesa: float) -> bool:
    """L'utente ha detto di si'? False = non ha ancora risposto. Il portale di KDE appena acceso non conosce ancora gli schermi e dice di no da solo (visto sul Plasma 5.27): si richiede una volta."""
    for volta in (1, 2):
        if "mani" not in _P:
            _P["mani"] = _Mani()
        try:
            return _P["mani"].aspetta(attesa)
        except _Subito:
            _P.pop("mani").chiudi()
            if volta == 1:
                time.sleep(2)
    raise ErroreMac(NON_CHIESTO)


def permesso(attesa: float = ATTESA_PERMESSO) -> None:
    """Mouse e tastiera si possono usare? Se no lo chiede (KDE, all'utente) e aspetta un po'; ErroreMac = non ancora, o ha detto di no."""
    with _MANI:
        if "mani" in _P and _P["mani"].pronte:
            return
        if _P.get("no") and time.monotonic() < _P["no"][0]:
            raise ErroreMac(_P["no"][1])
        try:
            davanti = 0 if "mani" in _P else next((f["numero"] for f in _tutte() if f["davanti"]), 0)
            if not _risponde(attesa):
                raise ErroreMac(CHIEDE)
            _P.pop("no", None)
            if davanti and not any(f["numero"] == davanti and f["davanti"] for f in _tutte()):   # la finestra della domanda se n'e' andata: i tasti vanno dove andavano prima
                metti_davanti(davanti)
        except PermissionError as exc:
            _togli(NEGATO)
            raise ErroreMac(NEGATO) from exc
        except (OSError, TimeoutError) as exc:
            if "mani" in _P:
                _P.pop("mani").chiudi()
            raise ErroreMac("Il portale di KDE, che da' il permesso di usare mouse e tastiera, non risponde.") from exc


def _togli(perche: str) -> None:
    _gettone("")
    _P["no"] = (time.monotonic() + _PAUSA_NO, perche)
    if "mani" in _P:
        _P.pop("mani").chiudi()


def _mano(che: str, firma: str, *dati) -> None:
    with _MANI:
        permesso()
        try:
            _P["mani"].fai(che, firma, *dati)
            _C["gesto"] = time.monotonic()
        except _No as exc:   # la sessione non c'e' piu': l'utente l'ha chiusa dall'icona nella barra
            _togli(TOLTO)
            raise ErroreMac(TOLTO) from exc
        except (OSError, TimeoutError) as exc:
            _P.pop("mani").chiudi()
            raise ErroreMac("Il portale di KDE, che muove mouse e tastiera, non risponde.") from exc


def posizione() -> tuple[int, int]:
    p = chiedi("mouse")
    return round(p["x"]), round(p["y"])


def mouse_premuto() -> bool:
    return False   # Wayland non lo dice a nessuno


def fermo_da() -> float | None:
    from . import onde_wayland
    return onde_wayland.fermo_da(posizione)


def muovi(x: int, y: int) -> None:
    """KDE sposta il mouse «di tanto», non «fin li'»: si guarda dov'e', lo si sposta della differenza e si controlla che sia arrivato."""
    for _volta in range(3):
        a, b = posizione()
        if (a, b) == (int(x), int(y)):
            return
        _mano("NotifyPointerMotion", "dd", float(int(x) - a), float(int(y) - b))
        fine = time.monotonic() + 0.08
        while time.monotonic() < fine:
            c, d = posizione()
            if abs(c - int(x)) <= 1 and abs(d - int(y)) <= 1:
                return


_BOTTONI = {1: 0x110, 2: 0x112, 3: 0x111}   # come li chiama Linux: sinistro, rotella, destro


def tasto_mouse(quale: int, giu: bool) -> None:
    """1 sinistro, 2 rotella, 3 destro; 4 e 5 la rotella che gira (una tacca, quando si preme)."""
    _P.pop("scelto_tutto", None)
    if quale in (4, 5):
        if giu:
            _mano("NotifyPointerAxisDiscrete", "ui", 0, -1 if quale == 4 else 1)
        return
    _mano("NotifyPointerButton", "iu", _BOTTONI[int(quale)], int(bool(giu)))


# ------------------------------------------------------------------ tastiera

def _impostata() -> tuple[str, str, str]:
    """(lingua, variante, opzioni) della tastiera, come sta nelle impostazioni di KDE."""
    f = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kxkbrc"
    try:
        voci = dict(re.findall(r"(?m)^(LayoutList|VariantList|Options)=(.*)$", f.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        voci = {}
    q = _quale()
    prendi = lambda k: ((voci.get(k) or "").split(",") + [""] * (q + 1))[q].strip()  # noqa: E731
    return prendi("LayoutList") or os.environ.get("XKB_DEFAULT_LAYOUT", "").split(",")[0], prendi("VariantList"), (voci.get("Options") or "").strip()


def _quale() -> int:
    """Quale delle lingue della tastiera e' in uso adesso. Con una lingua sola KDE non risponde nemmeno: e' la prima."""
    try:
        return int(_domanda("org.kde.keyboard", "/Layouts", "org.kde.KeyboardLayouts", "getLayout", secondi=1.0)[0])
    except Exception:  # noqa: BLE001
        return 0


def _maiuscole() -> bool:
    """Il blocco delle maiuscole e' acceso? Si guarda la lucina della tastiera."""
    for f in glob.glob("/sys/class/leds/*::capslock/brightness"):
        with contextlib.suppress(OSError, ValueError):
            if int(Path(f).read_text() or 0):
                return True
    return False


def _tastiera() -> tuple[dict, bool]:
    """(che cosa fa ogni tasto, il blocco delle maiuscole e' acceso?)"""
    from . import onde_wayland
    testo = onde_wayland.tastiera()
    simboli = linux_tasti.mappa_scritta(testo, _quale()) if testo else {}
    return simboli or linux_tasti.mappa(*_impostata()), _maiuscole()


def si_batte(testo: str) -> bool:
    simboli, _bloc = _tastiera()
    return bool(simboli) and all(si for si, _pezzo in linux_tasti.pezzi(testo, simboli))


ALLA_SCRIVANIA = ("NON SCRITTO: davanti non c'e' nessuna finestra, e quello che si scrive sulla scrivania di KDE finisce nella casella che fa partire programmi e comandi. "
                  "Prima porta davanti il programma giusto (pc_finestre), o aprilo.")
_COMBINA = {"ctrl", "control", "ctrlleft", "ctrlright", "alt", "altleft", "option", "altright", "altgr", "win", "winleft", "winright", "super", "cmd", "command"}


def _c_e_una_finestra() -> None:
    """Sulla scrivania di KDE basta una lettera e si apre la casella dei comandi, con dentro quella lettera; Invio fa partire quello che c'e' scritto, o l'icona scelta."""
    if any(f["davanti"] and f["che"] == "scrivania" for f in _tutte()):
        raise ErroreMac(ALLA_SCRIVANIA)


def _colpi(colpi: list[list], pausa: float) -> None:
    """I tasti uno dopo l'altro. Certi programmi perdono quelli troppo vicini; e se qualcosa va storto a meta' nessun tasto resta giu'."""
    giu: list[int] = []
    try:
        for i, (tasto, premuto) in enumerate(colpi):
            _mano("NotifyKeyboardKeycode", "iu", int(tasto), int(bool(premuto)))
            giu.append(tasto) if premuto else giu.remove(tasto)
            if i % 2 and pausa:
                time.sleep(pausa)
    except BaseException:
        for tasto in reversed(giu):
            with contextlib.suppress(Exception):
                _P["mani"].fai("NotifyKeyboardKeycode", "iu", int(tasto), 0)
        raise


def batti(testo: str, intervallo: float = 0.0) -> None:
    """Batte il testo dove c'e' il cursore. Quello che su questa tastiera non c'e' (un'emoji, una lettera di un'altra lingua) si incolla."""
    simboli, bloc = _tastiera()
    if not simboli:
        incolla(testo)
        return
    _c_e_una_finestra()
    tutto = _P.pop("scelto_tutto", None)
    for si, pezzo in linux_tasti.pezzi(testo.replace("\r\n", "\n"), simboli):
        if si:
            _colpi([c for x in pezzo for c in linux_tasti.lettera(simboli, _simbolo(x), bloc and x.lower() != x.upper())], max(0.002, min(0.01, intervallo)))
        else:
            _P["scelto_tutto"] = tutto
            incolla(pezzo)
        tutto = None


def premi(tasti: list[str]) -> list[str]:
    """Preme insieme questi tasti e li rilascia, nell'ordine giusto."""
    sconosciuti = [t for t in tasti if t not in NOMI_TASTI]
    # Su una tastiera russa o greca «ctrl+a» e' il tasto che sulle altre fa la «a»: i programmi lo capiscono cosi'.
    simboli = {**{s: v for s, v in linux_tasti.mappa("us").items() if 48 <= s <= 57 or 97 <= s <= 122}, **_tastiera()[0]}
    sconosciuti += [t for t in tasti if t not in sconosciuti and (NOMI.get(t) or _simbolo(t.lower())) not in simboli]
    if sconosciuti:
        raise ErroreMac(f"Tasto sconosciuto: {', '.join(sconosciuti)}.")
    nomi = {t.lower() for t in tasti}
    if not nomi & _COMBINA and any(len(t) == 1 or t in ("space", "enter", "return") for t in nomi):
        _c_e_una_finestra()
    _colpi(linux_tasti.insieme(simboli, tasti), 0.008)
    _P["scelto_tutto"] = (time.monotonic(), (finestre() or [{}])[0].get("numero")) if [t.lower() for t in tasti] == ["ctrl", "a"] else None
    return tasti


# ------------------------------------------------------------------ appunti

def _appunti(che: str, firma: str | None = None, dati: tuple = ()):
    try:
        return _domanda("org.kde.klipper", "/klipper", "org.kde.klipper.klipper", che, firma, dati)
    except _No as exc:
        raise ErroreMac("Gli appunti di KDE (Klipper) non rispondono: su questo computer sono spenti.") from exc
    except (OSError, TimeoutError) as exc:
        raise ErroreMac("Gli appunti di KDE (Klipper) non rispondono.") from exc


def leggi_appunti() -> str | None:
    try:
        return _appunti("getClipboardContents")[0]
    except ErroreMac:
        return None


def scrivi_appunti(testo: str) -> None:
    _appunti("setClipboardContents", "s", (testo,))


def _tutto_scelto(finestra) -> bool:
    """Jack ha appena premuto ctrl+a in questa finestra, e da allora nessuno ha toccato niente."""
    quando, dove = _P.pop("scelto_tutto", None) or (0.0, None)
    passato = time.monotonic() - quando
    return bool(dove) and dove == finestra and (passato < 1 or (fermo_da() or 0) > passato - 0.5)


def incolla(testo: str) -> None:
    """Incolla il testo e poi rimette negli appunti quello che c'era (se era testo)."""
    from . import linux_programmi
    _c_e_una_finestra()
    davanti = (finestre() or [{}])[0]
    terminale, tutto = linux_programmi.terminale(davanti.get("classe") or ""), _tutto_scelto(davanti.get("numero"))
    prima = leggi_appunti()
    scrivi_appunti(testo)
    if tutto and not terminale:   # Klipper con gli appunti si prende anche «il testo selezionato», e i programmi GTK lo lasciano andare: quello nuovo finiva davanti al vecchio invece di prenderne il posto
        premi(["ctrl", "a"])
    premi(["ctrl", "shift", "v"] if terminale else ["ctrl", "v"])
    time.sleep(0.35)  # il programma li chiede quando e' pronto: non glieli si cambia sotto i piedi
    if prima:
        scrivi_appunti(prima)


# ------------------------------------------------------------------ foto

SENZA_FOTO = ("Per vedere lo schermo su KDE mi serve Spectacle, il suo programma per le foto dello schermo, e qui non c'e': si installa dal programma per le app di KDE." + INTANTO)
SENZA_SCHEDA = ("Le foto dello schermo qui non si possono fare: KDE sta disegnando senza la scheda grafica, come succede in certi computer virtuali. Finestre, pulsanti e campi li leggo e li uso "
                "lo stesso.")


def _da_kwin(z: tuple):
    """La foto che KWin da' da solo: a tutti dal Plasma 6.8, prima solo ai suoi programmi (allora _No)."""
    from PIL import Image
    if "foto" not in _C:
        _C["foto"] = _bus(fd=True)
    legge, scrive = os.pipe()
    try:
        try:
            r = _chiama(_C["foto"], "org.kde.KWin", "/org/kde/KWin/ScreenShot2", "org.kde.KWin.ScreenShot2", "CaptureArea", "iiuua{sv}h",
                        (*(int(v) for v in z), {"include-cursor": ("b", False), "native-resolution": ("b", True)}, scrive), 5.0)[0]
        finally:
            os.close(scrive)
        w, h, riga = (int(r[k][1]) for k in ("width", "height", "stride"))
        forma = {4: "BGRX", 5: "BGRX", 6: "BGRX", 16: "RGBX", 17: "RGBX", 18: "RGBX"}[int(r["format"][1])]   # in che ordine sono i colori (QImage::Format)
        dati, fine = bytearray(), time.monotonic() + 5
        while len(dati) < riga * h and time.monotonic() < fine:
            if select.select([legge], [], [], 0.5)[0]:
                pezzo = os.read(legge, 1 << 20)
                if not pezzo:
                    break
                dati += pezzo
    finally:
        os.close(legge)
    if len(dati) < riga * h:
        raise TimeoutError
    return Image.frombytes("RGB", (w, h), bytes(dati), "raw", forma, riga, 1)


_UNO_SPECTACLE = threading.Lock()   # ne gira uno solo: il secondo gli lascia la richiesta e se ne va a mani vuote (mentre il telefono guardava dal vivo, a Jack la foto mancava: 25/12/2026)
_FRESCA = 0.6   # secondi


def _tutta():
    """Tutta la scrivania, da Spectacle. Ci mette quasi un secondo, e per capire se lo schermo si e' fermato Jack di foto ne guarda quattro o cinque a ogni gesto: chi la chiede
    appena finita riceve la stessa, se da quando e' cominciata Jack non ha toccato niente."""
    from . import linux_voci
    with _UNO_SPECTACLE:
        f = _C.get("tutta")
        if f and time.monotonic() - f["finita"] < _FRESCA and f["cominciata"] > max(_C.get("gesto", 0.0), linux_voci.GESTO["quando"]):
            return f["img"]
        cominciata = time.monotonic()
        f = _C["tutta"] = {"img": _da_spectacle(), "cominciata": cominciata, "finita": time.monotonic()}
    via = threading.Timer(_FRESCA, lambda: _C.get("tutta") is f and _C.pop("tutta", None))   # e' grande: non resta in memoria
    via.daemon = True
    via.start()
    return f["img"]


def _da_spectacle():
    """Il programma delle foto di KDE."""
    from . import linux_programmi
    if not shutil.which("spectacle"):
        raise ErroreMac(SENZA_FOTO)
    manico, file = tempfile.mkstemp(prefix="jack-", suffix=".png", dir=os.environ.get("XDG_RUNTIME_DIR") or None)
    os.close(manico)
    try:
        subprocess.run(["spectacle", "-b", "-n", "-f", "-o", file], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
                       env=linux_programmi.ambiente())
        return _finita(file)
    except subprocess.SubprocessError as exc:
        raise ErroreMac("Spectacle, il programma di KDE che fa le foto dello schermo, non risponde.") from exc
    finally:
        with contextlib.suppress(OSError):
            os.unlink(file)


def _finita(file: str):
    """La foto, appena e' scritta tutta: se Spectacle ce l'ha gia' aperto l'utente la fa quello, e arriva un momento dopo."""
    from PIL import Image
    fine = time.monotonic() + 3
    while True:
        try:
            with Image.open(file) as img:
                return img.convert("RGB")
        except Exception as exc:  # noqa: BLE001 - ancora vuota, o a meta'
            if time.monotonic() > fine:
                raise ErroreMac("La foto dello schermo e' venuta vuota: Spectacle, il programma di KDE che le fa, non ci riesce.") from exc
        time.sleep(0.05)


def foto(z: tuple):
    """Quel pezzo di schermo, come immagine a colori: con lo schermo ingrandito ha piu' punti della scrivania, e le scritte si leggono."""
    from . import onde_wayland
    if onde_wayland.con_la_scheda() is False:   # il Plasma 6.8 a chi gli chiede una foto non dice di no: cade, con tutta la scrivania. In quelli di prima Spectacle resta li' ad aspettare
        raise ErroreMac(SENZA_SCHEDA)
    with _CHIAVE:
        if _C.get("solo_spectacle") is not True:
            try:
                return _da_kwin(z)
            except _No:
                _C["solo_spectacle"] = True
            except (OSError, TimeoutError, KeyError, ValueError):
                with contextlib.suppress(Exception):
                    _C.pop("foto").close()
    tutta, quali = _tutta(), schermi()
    x0, y0 = min(s[0] for s in quali), min(s[1] for s in quali)
    larga = max(s[0] + s[2] for s in quali) - x0
    k = tutta.width / larga if larga else 1.0
    return tutta.crop((round((z[0] - x0) * k), round((z[1] - y0) * k), round((z[0] - x0 + z[2]) * k), round((z[1] - y0 + z[3]) * k)))
