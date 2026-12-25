"""GNOME con lo schermo nuovo di Linux (Wayland): Ubuntu, Fedora e Debian di adesso (23/12/2026).

Su Wayland un programma vede solo se stesso: le finestre degli altri, il mouse, la tastiera e le foto dello schermo li ha solo la scrivania. GNOME
lascia aggiungere un pezzo suo (un'«estensione»): questo e' quello di Jack. Sta nella cartella dell'utente, non serve essere amministratori, si accende
dal primo accesso dopo che e' stato messo, e si toglie da «Estensioni» come tutte le altre.

Risponde solo a chi conosce la chiave, che sta in un file che legge solo l'utente: un programma chiuso in una scatola (Flatpak, Snap) non puo' usarla
per comandare il computer. Non guarda, non registra e non manda niente da solo: fa una cosa quando Jack gliela chiede."""
from __future__ import annotations

import contextlib
import json
import os
import re
import secrets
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

NOME = "jack@jack-ai"
BUS, OGGETTO = "ai.jack.Scrivania", "/ai/jack/Scrivania"
VERSIONE = 2   # da alzare a ogni modifica di CORPO: quella vecchia si cambia da sola, e vale dal prossimo accesso

_NUOVA = """import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {getInputSourceManager} from 'resource:///org/gnome/shell/ui/status/keyboard.js';
"""
_VECCHIA = """const {Gio, GLib, Clutter, Meta, Shell, St} = imports.gi;
const Main = imports.ui.main;
const {getInputSourceManager} = imports.ui.status.keyboard;
"""
_CORPO = r"""
// Jack per Linux: le finestre, il mouse, la tastiera e le foto dello schermo, solo per Jack (app/linux_gnome.py).
const COME = `<node><interface name="@BUS@"><method name="Chiedi">
<arg type="s" direction="in" name="chiave"/><arg type="s" direction="in" name="domanda"/><arg type="s" direction="out" name="risposta"/>
</method></interface></node>`;

class Scrivania {
    accendi() {
        this._oggetto = Gio.DBusExportedObject.wrapJSObject(COME, this);
        this._oggetto.export(Gio.DBus.session, '@OGGETTO@');
        this._nome = Gio.bus_own_name(Gio.BusType.SESSION, '@BUS@', Gio.BusNameOwnerFlags.NONE, null, null, null);
        this._giu = new Set();
    }

    spegni() {
        this._lascia();
        this._oggetto.unexport();
        Gio.bus_unown_name(this._nome);
        this._topo = this._tasti = null;
    }

    _mano(quale) {
        const dietro = global.stage.get_context ? global.stage.get_context().get_backend() : Clutter.get_default_backend();
        const posto = dietro.get_default_seat();
        this._topo ??= posto.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        this._tasti ??= posto.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        return quale === 'topo' ? this._topo : this._tasti;
    }

    _buona(chiave) {
        try {
            const [ok, dati] = GLib.file_get_contents(GLib.build_filenamev([GLib.get_home_dir(), '.jack', 'scrivania.chiave']));
            const vera = new TextDecoder().decode(dati).trim();
            return ok && vera.length >= 32 && chiave === vera;
        } catch (e) {
            return false;
        }
    }

    ChiediAsync([chiave, domanda], invocazione) {
        const rispondi = r => invocazione.return_value(new GLib.Variant('(s)', [JSON.stringify(r)]));
        if (!this._buona(chiave)) {
            rispondi({errore: 'chiave'});
            return;
        }
        try {
            const d = JSON.parse(domanda);
            const r = this[`fai_${d.fai}`](d, rispondi);
            if (r !== undefined)
                rispondi(r);
        } catch (e) {
            rispondi({errore: String(e)});
        }
    }

    // ---- finestre
    fai_chi() {
        return {versione: @VERSIONE@, gnome: imports.misc?.config?.PACKAGE_VERSION ?? ''};
    }

    _una(f, davanti) {
        const sua = f.get_client_type() === Meta.WindowClientType.WAYLAND;
        const r = f.get_frame_rect(), b = sua ? f.get_buffer_rect() : f.frame_rect_to_client_rect(r), sopra = f.get_transient_for();
        return {
            numero: f.get_id(), titolo: f.get_title() || '', classe: f.get_wm_class() || '', istanza: f.get_wm_class_instance() || '',
            app: f.get_gtk_application_id() || (f.get_sandboxed_app_id ? f.get_sandboxed_app_id() : '') || '', pid: f.get_pid(), tipo: f.get_window_type(),
            x: r.x, y: r.y, w: r.width, h: r.height, intera: [b.x, b.y, b.width, b.height], ridotta: f.minimized || !f.showing_on_its_workspace(),
            davanti: f === davanti, di: sopra ? sopra.get_id() : 0, blocca: f.get_window_type() === Meta.WindowType.MODAL_DIALOG || (f.is_attached_dialog ? f.is_attached_dialog() : false),
            wayland: sua,
        };
    }

    fai_finestre() {
        const davanti = global.display.focus_window;
        return {finestre: global.get_window_actors().map(a => a.meta_window).filter(f => f).map(f => this._una(f, davanti)).reverse()};
    }

    _trova(numero) {
        const f = global.get_window_actors().map(a => a.meta_window).find(w => w && w.get_id() === numero);
        if (!f)
            throw new Error('non c\'e\' piu\'');
        return f;
    }

    fai_davanti(d) {
        Main.overview?.visible && Main.overview.hide();
        Main.activateWindow(this._trova(d.numero));
        return {ok: true};
    }

    fai_area(d) {
        const l = Main.layoutManager, ordine = l.monitors.map((_m, i) => i).sort((a, b) => (b === l.primaryIndex) - (a === l.primaryIndex));
        const a = l.getWorkAreaForMonitor(d.schermo && ordine[d.schermo - 1] !== undefined ? ordine[d.schermo - 1] : Math.max(0, this._trova(d.numero).get_monitor()));
        return {x: a.x, y: a.y, w: a.width, h: a.height};
    }

    fai_disponi(d) {
        const f = this._trova(d.numero);
        f.minimized && f.unminimize();
        f.is_fullscreen() && f.unmake_fullscreen();
        this._grande(f) && f.unmaximize(Meta.MaximizeFlags.BOTH);
        f.move_resize_frame(true, d.x, d.y, d.w, d.h);
        return {ok: true};
    }

    _grande(f) {
        return f.is_maximized ? f.is_maximized() : f.get_maximized() !== 0;
    }

    fai_stato(d) {
        const f = this._trova(d.numero);
        if (d.che === 'icona')
            f.minimize();
        else if (d.che === 'schermo_intero')
            f.maximize(Meta.MaximizeFlags.BOTH);
        else if (d.che === 'normale')
            this._grande(f) ? f.unmaximize(Meta.MaximizeFlags.BOTH) : f.unminimize();
        return {ok: true, grande: Boolean(this._grande(f)), icona: Boolean(f.minimized)};
    }

    fai_chiudi(d) {
        this._trova(d.numero).delete(global.get_current_time());
        return {ok: true};
    }

    fai_schermi() {
        const l = Main.layoutManager;
        return {schermi: l.monitors.map((m, i) => ({x: m.x, y: m.y, w: m.width, h: m.height, primo: i === l.primaryIndex, k: m.geometry_scale})),
                panoramica: Boolean(Main.overview?.visible), bloccato: Boolean(Main.sessionMode?.isLocked)};
    }

    // ---- mouse e tastiera
    fai_mouse() {
        const [x, y, segni] = global.get_pointer();
        return {x, y, premuto: Boolean(segni & (Clutter.ModifierType.BUTTON1_MASK | Clutter.ModifierType.BUTTON2_MASK | Clutter.ModifierType.BUTTON3_MASK)),
                maiuscole: Boolean(segni & Clutter.ModifierType.LOCK_MASK)};
    }

    fai_tastiera() {
        const adesso = getInputSourceManager()?.currentSource;
        const opzioni = new Gio.Settings({schema_id: 'org.gnome.desktop.input-sources'}).get_strv('xkb-options').join(',');
        return {lingua: adesso?.xkbId || adesso?.id || '', tipo: adesso?.type || 'xkb', opzioni, maiuscole: this.fai_mouse().maiuscole};
    }

    fai_muovi(d) {
        this._mano('topo').notify_absolute_motion(GLib.get_monotonic_time(), d.x, d.y);
        return {ok: true};
    }

    fai_bottone(d) {
        this._mano('topo').notify_button(GLib.get_monotonic_time(), d.quale, d.giu ? Clutter.ButtonState.PRESSED : Clutter.ButtonState.RELEASED);
        return {ok: true};
    }

    fai_rotella(d) {
        const verso = {su: Clutter.ScrollDirection.UP, giu: Clutter.ScrollDirection.DOWN, sinistra: Clutter.ScrollDirection.LEFT, destra: Clutter.ScrollDirection.RIGHT}[d.verso];
        for (let i = 0; i < d.quante; i++)
            this._mano('topo').notify_discrete_scroll(GLib.get_monotonic_time(), verso, Clutter.ScrollSource.WHEEL);
        return {ok: true};
    }

    // «tasti»: [[tasto, giu], ...] uno dopo l'altro, con una pausa in mezzo: certi programmi perdono quelli troppo vicini.
    fai_tasti(d, rispondi) {
        const coda = d.tasti.slice(), mano = this._mano('tasti');
        const avanti = () => {
            for (let i = 0; i < 2 && coda.length; i++) {
                const [tasto, giu] = coda.shift();
                giu ? this._giu.add(tasto) : this._giu.delete(tasto);
                mano.notify_key(GLib.get_monotonic_time(), tasto, giu ? Clutter.KeyState.PRESSED : Clutter.KeyState.RELEASED);
            }
            if (coda.length)
                return GLib.SOURCE_CONTINUE;
            rispondi({ok: true});
            return GLib.SOURCE_REMOVE;
        };
        if (avanti() === GLib.SOURCE_CONTINUE)
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, d.pausa ?? 5, avanti);
    }

    _lascia() {
        for (const tasto of this._giu ?? [])
            this._tasti?.notify_key(GLib.get_monotonic_time(), tasto, Clutter.KeyState.RELEASED);
        this._giu?.clear();
    }

    fai_fermo() {
        const guarda = global.backend.get_core_idle_monitor ? global.backend.get_core_idle_monitor() : Meta.IdleMonitor.get_core();
        return {ms: guarda.get_idletime()};
    }

    // ---- appunti
    fai_leggi_appunti(d, rispondi) {
        St.Clipboard.get_default().get_text(St.ClipboardType.CLIPBOARD, (_a, testo) => rispondi({testo: testo ?? null}));
    }

    fai_appunti(d) {
        St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, d.testo);
        return {ok: true};
    }

    // ---- foto (senza lampo e senza rumore)
    fai_foto(d, rispondi) {
        const file = Gio.File.new_for_path(d.dove), foto = new Shell.Screenshot();
        const flusso = file.replace(null, false, Gio.FileCreateFlags.PRIVATE | Gio.FileCreateFlags.REPLACE_DESTINATION, null);
        foto.screenshot_area(d.x, d.y, d.w, d.h, flusso, (_o, esito) => {
            try {
                foto.screenshot_area_finish(esito);
                flusso.close(null);
                rispondi({ok: true});
            } catch (e) {
                rispondi({errore: String(e)});
            }
        });
    }
}

class Jack {
    enable() {
        this._scrivania = new Scrivania();
        this._scrivania.accendi();
    }

    disable() {
        this._scrivania?.spegni();
        this._scrivania = null;
    }
}
"""


def _cartella() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "gnome-shell" / "extensions" / NOME


def chiave() -> str:
    """La parola d'ordine fra Jack e la sua estensione: nasce qui e la legge solo l'utente."""
    f = Path.home() / ".jack" / "scrivania.chiave"
    try:
        c = f.read_text(encoding="utf-8").strip()
        if len(c) >= 32:
            return c
    except OSError:
        pass
    c = secrets.token_hex(24)
    f.parent.mkdir(parents=True, exist_ok=True)
    manico = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(manico, "w", encoding="utf-8") as g:
        g.write(c)
    return c


def _comando(*c: str) -> str:
    from . import linux_programmi
    try:
        return subprocess.run(c, capture_output=True, text=True, timeout=8, stdin=subprocess.DEVNULL, env=linux_programmi.ambiente()).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def versione_gnome() -> int:
    return int((re.search(r"(\d+)", _comando("gnome-shell", "--version")) or [0, 0])[1])


def codice(gnome: int) -> str:
    corpo = _CORPO.replace("@BUS@", BUS).replace("@OGGETTO@", OGGETTO).replace("@VERSIONE@", str(VERSIONE))
    if gnome >= 45:
        return _NUOVA + corpo.replace("imports.misc?.config?.PACKAGE_VERSION ?? ''", "''").replace("\nclass Jack {", "\nexport default class Jack {")
    return _VECCHIA + corpo + "\nfunction init() {\n    return new Jack();\n}\n"


def _versioni(gnome: int) -> list[str]:
    """Le versioni di GNOME per cui va bene lo stesso codice: anche quelle che devono ancora uscire, se no il giorno che il sistema si aggiorna GNOME
    spegne l'estensione senza provarla. Dalla 45 le estensioni si scrivono in un altro modo: li' alla prima richiesta la si riscrive (chiedi)."""
    return [str(v) for v in (range(45, max(gnome, 50) + 11) if gnome >= 45 else range(40, 45))]


def metti() -> bool:
    """Mette l'estensione nella cartella dell'utente e la accende. True = e' cambiato qualcosa: vale dal prossimo accesso."""
    gnome = versione_gnome()
    if not gnome:
        return False
    chiave()
    dove, testo = _cartella(), codice(gnome)
    scheda = json.dumps({"uuid": NOME, "name": "Jack", "description": "Lascia che Jack usi questo computer quando glielo chiedi.", "version": VERSIONE,
                         "shell-version": _versioni(gnome), "url": "https://jack-ai-eu.onrender.com"}, indent=1)
    nuova = False
    for nome, dentro in (("metadata.json", scheda), ("extension.js", testo)):
        f = dove / nome
        if not f.is_file() or f.read_text(encoding="utf-8") != dentro:
            dove.mkdir(parents=True, exist_ok=True)
            f.write_text(dentro, encoding="utf-8")
            nuova = True
    accese = re.findall(r"'([^']+)'", _comando("gsettings", "get", "org.gnome.shell", "enabled-extensions"))
    if NOME not in accese:
        _comando("gsettings", "set", "org.gnome.shell", "enabled-extensions", str([*accese, NOME]))
    return nuova


def spente() -> bool:
    """L'utente (o GNOME stesso, dopo un guasto) ha spento tutte le estensioni: non le riaccende Jack, che non sa quali altre ci sono."""
    return _comando("gsettings", "get", "org.gnome.shell", "disable-user-extensions") == "true"


def togli() -> None:
    accese = re.findall(r"'([^']+)'", _comando("gsettings", "get", "org.gnome.shell", "enabled-extensions"))
    if NOME in accese:
        _comando("gsettings", "set", "org.gnome.shell", "enabled-extensions", str([a for a in accese if a != NOME]) if len(accese) > 1 else "[]")
    shutil.rmtree(_cartella(), ignore_errors=True)


# ------------------------------------------------------------------ chiedere una cosa alla scrivania

ESCI_E_RIENTRA = ("Su questo Linux un programma vede solo se stesso: per usare lo schermo ho appena aggiunto il mio pezzo a GNOME («Jack», fra le estensioni). "
                  "Vale dal prossimo accesso: esci e rientra una volta (o riavvia), poi posso fare tutto. Intanto lavoro su file, comandi e nel browser di Jack.")
SPENTE = ("Su questo Linux un programma vede solo se stesso: per usare lo schermo mi serve il mio pezzo dentro GNOME, ma qui le estensioni sono spente. Riaccendile dal programma "
          "«Estensioni» (l'interruttore in alto), poi esci e rientra una volta. Intanto lavoro su file, comandi e nel browser di Jack.")
_C: dict = {}
_CHIAVE = threading.RLock()


class _Manca(Exception):
    """L'estensione non risponde: non c'e', o vale dal prossimo accesso."""


def _bus():
    from . import linux_voci
    if "c" not in _C:
        _C["c"] = linux_voci._apri_bus(linux_voci._sessione())
    return _C["c"]


def _domanda(fai: str, secondi: float, dati: dict) -> dict:
    from jeepney import DBusAddress, MessageType, new_method_call
    m = new_method_call(DBusAddress(OGGETTO, bus_name=BUS, interface=BUS), "Chiedi", "ss", (chiave(), json.dumps({"fai": fai, **dati})))
    r = _bus().send_and_get_reply(m, timeout=secondi)
    if r.header.message_type is not MessageType.method_return:
        raise _Manca(str(r.body))
    r = json.loads(r.body[0])
    if r.get("errore") == "chiave":
        raise _Manca("chiave")
    if r.get("errore"):
        raise ErroreMac(f"La scrivania non ci riesce: {r['errore'][:200]}")
    return r


def chiedi(fai: str, secondi: float = 4.0, **dati) -> dict:
    """Una cosa fatta dalla scrivania («finestre», «muovi»...). Se l'estensione non c'e' la mette, e dice all'utente che vale dal prossimo accesso."""
    with _CHIAVE:
        for volta in (1, 2):
            try:
                r = _domanda(fai, secondi, dati)
                if not _C.get("vista"):   # quella che gira e' di un Jack di prima? Si cambia il file adesso, e dal prossimo accesso c'e' la nuova
                    _C["vista"] = True
                    if _domanda("chi", secondi, {}).get("versione") != VERSIONE:
                        metti()
                return r
            except _Manca:
                break
            except (OSError, TimeoutError) as exc:  # la connessione e' caduta: se ne fa un'altra, una volta
                with contextlib.suppress(Exception):
                    _C.pop("c").close()
                if volta == 2 or isinstance(exc, TimeoutError):
                    raise ErroreMac("La scrivania di questo computer non risponde.") from exc
        metti()
        raise ErroreMac(SPENTE if spente() else ESCI_E_RIENTRA)


def pronta() -> bool:
    try:
        return bool(_domanda("chi", 2.0, {}).get("versione"))
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------ schermi e finestre

_NORMALI, _MODALE, _MENU = (0, 3, 4, 5, 7), 4, (6, 9, 10, 13)   # i tipi di finestra (Meta.WindowType): finestre e domande; la domanda che blocca; menu e tendine


def schermi() -> list[tuple[int, int, int, int]]:
    return [(m["x"], m["y"], m["w"], m["h"]) for m in sorted(chiedi("schermi")["schermi"], key=lambda m: not m["primo"])]


def finestre(ridotte: bool = False) -> list[dict]:
    """Come linux_x11.finestre: prima quella dove vanno i tasti, poi le altre dalla piu' davanti."""
    from . import linux_programmi
    fuori, davanti = [], 0
    for f in chiedi("finestre")["finestre"]:
        if f["tipo"] not in _NORMALI or f["w"] < 40 or f["h"] < 30:
            continue
        titolo, app = " ".join(f["titolo"].split()), linux_programmi.nome_di(f["classe"], f["istanza"])
        if not (titolo or app):
            continue
        x, y, w, h = f["x"], f["y"], f["w"], f["h"]
        a, b, larga, alta = f["intera"]
        davanti = f["numero"] if f["davanti"] else davanti
        ombra = [x - a, a + larga - x - w, y - b, b + alta - y - h]
        fuori.append({"numero": f["numero"], "app": app or titolo, "titolo": titolo, "pid": f["pid"], "classe": f["classe"], "x": x, "y": y, "w": w, "h": h,
                      "ridotta": f["ridotta"], "di": f["di"], "blocca": f["blocca"] or f["tipo"] == _MODALE, "dentro": (a, b, larga, alta),
                      "ombra": ombra if min(ombra) >= 0 else [0, 0, 0, 0]})
    ci_sono = {f["numero"] for f in fuori}
    for f in fuori:
        f["di"] = f["di"] if f["di"] in ci_sono - {f["numero"]} else 0
    davanti = _con_la_domanda(davanti, fuori)
    fuori.sort(key=lambda f: (f["ridotta"], f["numero"] != davanti))
    return fuori if ridotte else [f for f in fuori if not f["ridotta"]]


def sua_domanda(numero: int) -> int:
    return _con_la_domanda(int(numero), finestre())


def riquadri() -> list[tuple[int, int, int, int]]:
    """I menu e le tendine aperti adesso, dal piu' sopra."""
    return [(f["x"], f["y"], f["w"], f["h"]) for f in chiedi("finestre")["finestre"] if f["tipo"] in _MENU and f["w"] >= 30 and f["h"] >= 16]


def metti_davanti(numero: int) -> bool:
    tutte = finestre(ridotte=True)
    if not any(f["numero"] == int(numero) for f in tutte):
        return False
    numero = _con_la_domanda(int(numero), tutte)
    chiedi("davanti", numero=numero)
    fine = time.monotonic() + 1.2
    while time.monotonic() < fine:
        if any(f["numero"] == numero and f["davanti"] for f in chiedi("finestre")["finestre"]):
            return True
        time.sleep(0.03)
    return False


# ---- le finestre al loro posto (finestre_pc.py)

DAL_PROSSIMO = ("Per mettere a posto le finestre ho appena aggiornato il mio pezzo dentro GNOME: vale dal prossimo accesso (esci e rientra una volta). Intanto l'utente puo' premere "
                "Windows + freccia a sinistra o a destra.")


def _sposta(fai: str, **dati) -> dict:
    try:
        return chiedi(fai, **dati)
    except ErroreMac as exc:
        if re.search(r"not a function|undefined", str(exc)):  # gira ancora il pezzo di un Jack di prima
            raise ErroreMac(DAL_PROSSIMO) from exc
        raise


def area(numero: int, schermo: int = 0) -> tuple[int, int, int, int]:
    a = _sposta("area", numero=int(numero), schermo=int(schermo or 0))
    return a["x"], a["y"], a["w"], a["h"]


def disponi(numero: int, zona: tuple[int, int, int, int]) -> None:
    """Due volte: una finestra che era a tutto schermo la prima volta torna alla misura di prima."""
    x, y, w, h = (int(v) for v in zona)
    for _volta in (1, 2):
        _sposta("disponi", numero=int(numero), x=x, y=y, w=w, h=h)
        time.sleep(0.25)


def stato_finestra(numero: int, che: str) -> bool:
    fine = time.monotonic() + 1.5
    while True:
        r = _sposta("stato", numero=int(numero), che=che)
        if {"schermo_intero": r["grande"], "icona": r["icona"], "normale": not r["grande"] and not r["icona"]}[che]:
            return True
        if time.monotonic() > fine:
            return False
        time.sleep(0.2)


def chiudi(numero: int) -> bool:
    chiedi("chiudi", numero=int(numero))
    return True


# ------------------------------------------------------------------ mouse

def posizione() -> tuple[int, int]:
    p = chiedi("mouse")
    return round(p["x"]), round(p["y"])


def mouse_premuto() -> bool:
    return chiedi("mouse")["premuto"]


def fermo_da() -> float | None:
    try:
        return chiedi("fermo")["ms"] / 1000
    except ErroreMac:
        return None


def muovi(x: int, y: int) -> None:
    chiedi("muovi", x=int(x), y=int(y))


def tasto_mouse(quale: int, giu: bool) -> None:
    """1 sinistro, 2 rotella, 3 destro; 4 e 5 la rotella che gira (una tacca, quando si preme)."""
    if quale in (4, 5):
        if giu:
            chiedi("rotella", verso="su" if quale == 4 else "giu", quante=1)
        return
    chiedi("bottone", quale=int(quale), giu=bool(giu))


# ------------------------------------------------------------------ tastiera

def _tastiera() -> tuple[dict, bool, bool]:
    """(che cosa fa ogni tasto, il blocco delle maiuscole e' acceso?, e' una tastiera a disegni, come quella cinese?)"""
    t = chiedi("tastiera")
    lingua, _, variante = t["lingua"].partition("+")
    return linux_tasti.mappa(lingua, variante, t["opzioni"]), t["maiuscole"], t["tipo"] != "xkb"


def si_batte(testo: str) -> bool:
    simboli, _bloc, a_disegni = _tastiera()
    return bool(simboli) and not a_disegni and all(si for si, _pezzo in linux_tasti.pezzi(testo, simboli))


def batti(testo: str, intervallo: float = 0.0) -> None:
    """Batte il testo dove c'e' il cursore. Quello che su questa tastiera non c'e' (un'emoji, una lettera di un'altra lingua) si incolla."""
    simboli, bloc, a_disegni = _tastiera()
    if a_disegni or not simboli:
        incolla(testo)
        return
    for si_batte, pezzo in linux_tasti.pezzi(testo.replace("\r\n", "\n"), simboli):
        if si_batte:
            for da in range(0, len(pezzo), 200):
                colpi = [c for lettera in pezzo[da:da + 200] for c in linux_tasti.lettera(simboli, _simbolo(lettera), bloc and lettera.lower() != lettera.upper())]
                chiedi("tasti", 20.0, tasti=colpi, pausa=max(3, min(10, round(intervallo * 1000))))
        else:
            incolla(pezzo)


def premi(tasti: list[str]) -> list[str]:
    """Preme insieme questi tasti e li rilascia, nell'ordine giusto."""
    sconosciuti = [t for t in tasti if t not in NOMI_TASTI]
    # Su una tastiera russa o greca «ctrl+a» e' il tasto che sulle altre fa la «a»: i programmi lo capiscono cosi'.
    simboli = {**{s: v for s, v in linux_tasti.mappa("us").items() if 48 <= s <= 57 or 97 <= s <= 122}, **_tastiera()[0]}
    sconosciuti += [t for t in tasti if t not in sconosciuti and (NOMI.get(t) or _simbolo(t.lower())) not in simboli]
    if sconosciuti:
        raise ErroreMac(f"Tasto sconosciuto: {', '.join(sconosciuti)}.")
    chiedi("tasti", 6.0, tasti=linux_tasti.insieme(simboli, tasti), pausa=8)
    return tasti


# ------------------------------------------------------------------ appunti

def leggi_appunti() -> str | None:
    try:
        return chiedi("leggi_appunti")["testo"]
    except ErroreMac:
        return None


def scrivi_appunti(testo: str) -> None:
    chiedi("appunti", testo=testo)


def incolla(testo: str) -> None:
    """Incolla il testo e poi rimette negli appunti quello che c'era (se era testo)."""
    from . import linux_programmi
    prima = leggi_appunti()
    scrivi_appunti(testo)
    davanti = (finestre() or [{}])[0]
    premi(["ctrl", "shift", "v"] if linux_programmi.terminale(davanti.get("classe") or "") else ["ctrl", "v"])
    time.sleep(0.35)  # il programma li chiede quando e' pronto: non glieli si cambia sotto i piedi
    if prima:
        scrivi_appunti(prima)


# ------------------------------------------------------------------ foto

def foto(z: tuple):
    """Quel pezzo di schermo, come immagine a colori."""
    from PIL import Image
    manico, file = tempfile.mkstemp(prefix="jack-", suffix=".png", dir=os.environ.get("XDG_RUNTIME_DIR") or None)
    os.close(manico)
    try:
        chiedi("foto", 8.0, x=z[0], y=z[1], w=z[2], h=z[3], dove=file)
        if not os.path.getsize(file):  # GNOME dice di averla fatta, ma chi la doveva scrivere non ce l'ha fatta (gli manca una libreria per le immagini)
            raise ErroreMac("La foto dello schermo e' venuta vuota: su questo computer GNOME non riesce a salvare le immagini.")
        img = Image.open(file)
        img.load()
        return img.convert("RGB")
    finally:
        with contextlib.suppress(OSError):
            os.unlink(file)
