"""I pulsanti, i campi e i testi delle finestre di Linux, letti come fa il lettore di schermo (23/12/2026). Lo chiama app/linux.py.

E' AT-SPI, l'accessibilita' di Linux: rispondono i programmi di GNOME, KDE, Xfce e Cinnamon, Firefox, Chrome, LibreOffice. Chi non risponde (un gioco, un
programma vecchio) lo si legge dall'immagine, come su Windows e sul Mac.

Si parla coi programmi su D-Bus (jeepney, tutto in Python). Le domande partono a centinaia insieme: una alla volta, ognuna aspettando la sua risposta, una
finestra grande costerebbe secondi. Quello che non si vede non si chiede.
"""
from __future__ import annotations

import collections
import os
import re
import threading
import time

from .mac import ErroreMac

_V: dict = {}                 # la connessione, i processi dei programmi, le finestre gia' riconosciute
_CHIAVE = threading.RLock()
GESTO = {"quando": 0.0}       # l'ultima volta che Jack ha premuto o scritto qualcosa da dentro un programma
_LETTI: dict = {}             # (tipo, nome, x, y) -> (programma, oggetto): per premere senza mouse proprio quello che si e' letto
_REGISTRO = ("org.a11y.atspi.Registry", "/org/a11y/atspi/accessible/root")
_I = "org.a11y.atspi."
_PROP = "org.freedesktop.DBus.Properties"
NIENTE = ("i nomi dei pulsanti non si leggono su questo computer: manca l'accessibilita' di Linux (il pacchetto at-spi2-core). Usa pc_leggi_schermo.")

# Gli stati (AtspiStateType), per posto nel numero.
_ATTIVA, _SPUNTATO, _MORTO, _SI_SCRIVE, _ACCESO, _SI_APRE, _APERTO, _PRENDE_CURSORE, _CURSORE = 1, 4, 6, 7, 8, 9, 10, 11, 12
_ICONA, _MODALE, _PIU_RIGHE, _PREMUTO, _SCELTO, _SENSIBILE, _SI_VEDE, _VISIBILE, _FIGLI_A_RICHIESTA, _A_META = 15, 16, 17, 20, 23, 24, 25, 30, 31, 32
# I ruoli (AtspiRole) che contano -> il tipo di Windows, cosi' il resto di Jack non cambia.
_FINESTRE = (2, 9, 16, 19, 22, 23, 69)      # domanda («vuoi salvare?»), scelta di un colore, dialogo, scelta di un file, di un carattere, finestra
_MENU, _BARRA_MENU, _MENU_VOLANTE, _TENDINA, _CELLA, _IMMAGINE = 33, 34, 41, 11, 56, 27
RUOLI = {
    43: "Button", 129: "Button", 62: "Button", 10: "Button", 57: "Button", 7: "CheckBox", 130: "CheckBox", 44: "RadioButton", 11: "ComboBox", 79: "Edit",
    40: "Edit", 77: "Edit", 76: "Edit", 52: "Edit", 61: "Edit", 60: "Document", 88: "Hyperlink", 32: "ListItem", 26: "ListItem", 13: "ListItem", 91: "TreeItem",
    56: "DataItem", 37: "TabItem", 35: "MenuItem", 8: "MenuItem", 45: "MenuItem", 33: "MenuItem", 29: "Text", 116: "Text", 83: "Text", 73: "Text", 81: "Text",
    101: "Text", 42: "ProgressBar", 5: "Edit", 51: "Slider", 15: "Slider",
}
_PASSWORD, _TERMINALE, _TESTO, _TOGLIE = 40, 60, 61, 62
_GRANDE = 400   # figli: oltre, di un elenco si leggono solo le righe che si vedono


# ------------------------------------------------------------------ parlare coi programmi

def _apri_bus(indirizzo: str):
    from jeepney.io.blocking import open_dbus_connection
    return open_dbus_connection(bus=indirizzo)


def _sessione() -> str:
    return os.environ.get("DBUS_SESSION_BUS_ADDRESS") or f"unix:path=/run/user/{os.getuid()}/bus"


def _collega():
    """La connessione con l'accessibilita', accendendola se era spenta: i programmi fatti con Qt e i browser rispondono solo cosi'."""
    c = _V.get("c")
    if c is not None:
        return c
    try:
        s = _apri_bus(_sessione())
        try:
            chi = ("org.a11y.Bus", "/org/a11y/bus")
            indirizzo = _uno(s, *chi, "org.a11y.Bus", "GetAddress")[0]
            acceso = _uno(s, *chi, _PROP, "Get", "ss", ("org.a11y.Status", "IsEnabled"))
            if acceso and not acceso[0][1]:
                _uno(s, *chi, _PROP, "Set", "ssv", ("org.a11y.Status", "IsEnabled", ("b", True)))
                time.sleep(0.4)  # i programmi gia' aperti si presentano adesso
        finally:
            s.close()
        _V.update(c=_apri_bus(indirizzo), pid={}, finestre={})
    except Exception as exc:  # noqa: BLE001 - un Linux senza accessibilita'
        raise ErroreMac(NIENTE) from exc
    return _V["c"]


def lascia_indirizzo() -> None:
    """I programmi fatti con Qt 5 (KeePassXC, SpeedCrunch e tanti altri) si presentano solo se trovano l'indirizzo dell'accessibilita' scritto sullo schermo di sempre. Con X11 ce lo
    scrive il sistema, con Wayland no: allora lo scrive Jack, prima di aprirli. Senza, i loro pulsanti si leggerebbero solo dall'immagine."""
    from Xlib import Xatom, display
    try:
        s = _apri_bus(_sessione())
        try:
            indirizzo = _uno(s, "org.a11y.Bus", "/org/a11y/bus", "org.a11y.Bus", "GetAddress")[0].encode()
        finally:
            s.close()
        d = display.Display()
        try:
            r, a = d.screen().root, d.intern_atom("AT_SPI_BUS")
            c_e = r.get_full_property(a, Xatom.STRING)
            if not c_e or bytes(c_e.value if isinstance(c_e.value, bytes) else str(c_e.value).encode()) != indirizzo:
                r.change_property(a, Xatom.STRING, 8, indirizzo)
                d.sync()
        finally:
            d.close()
    except Exception:  # noqa: BLE001 - senza schermo di sempre, o senza accessibilita': si aprono lo stesso
        pass


_ZITTI: dict[str, float] = {}   # i programmi che non rispondono, e fino a quando non si perde piu' tempo con loro
_POCO = 0.2                     # secondi: a chi sta bene ne bastano due centesimi


def _manda(c, domande: list[tuple], secondi: float) -> list:
    """Le domande tutte insieme, e le risposte come arrivano. Un programma zitto (uno bloccato, o con una finestra aperta che lo tiene occupato) si aspetta una
    volta sola: poi, finche' non riparla, gli si da' appena il tempo di dire che c'e'."""
    from jeepney import DBusAddress, HeaderFields, MessageType, new_method_call
    inizio = time.monotonic()
    risposte, attese, n, fine = [None] * len(domande), {}, 0, inizio + secondi
    mancano, hanno_parlato = collections.Counter(), set()
    for p in [p for p, t in _ZITTI.items() if t < inizio]:
        del _ZITTI[p]
    while True:
        insieme = []
        while n < len(domande) and len(attese) < 250:
            programma, oggetto, interfaccia, cosa, firma, argomenti = domande[n]
            serie = next(c.outgoing_serial)
            insieme.append(new_method_call(DBusAddress(oggetto, bus_name=programma, interface=interfaccia), cosa, firma or None, argomenti).serialise(serie))
            attese[serie] = n
            mancano[programma] += 1
            n += 1
        if insieme:
            c.sock.sendall(b"".join(insieme))
        if not attese:
            return risposte
        zitti = {p for p, q in mancano.items() if q} - hanno_parlato
        entro = min(fine, inizio + _POCO) if zitti and all(not q or p in _ZITTI for p, q in mancano.items()) else fine
        try:
            r = c.receive(timeout=max(0.0, entro - time.monotonic()))
        except TimeoutError:  # un programma occupato: quello che non ha detto non lo si sa
            if secondi >= 1:
                _ZITTI.update({p: _ZITTI.get(p) or time.monotonic() + 8 for p in zitti})
            return risposte
        quale = attese.pop(r.header.fields.get(HeaderFields.reply_serial, -1), None)
        if quale is None:
            continue
        programma = domande[quale][0]
        mancano[programma] -= 1
        hanno_parlato.add(programma)
        _ZITTI.pop(programma, None)
        if r.header.message_type is MessageType.method_return:
            risposte[quale] = r.body


def _uno(c, programma: str, oggetto: str, interfaccia: str, cosa: str, firma: str = "", argomenti: tuple = (), secondi: float = 3.0):
    return _manda(c, [(programma, oggetto, interfaccia, cosa, firma, argomenti)], secondi)[0]


def _chiedi(domande: list[tuple], secondi: float = 1.5, una_volta: bool = False) -> list:
    """Tante domande insieme: [(programma, oggetto, interfaccia, cosa, firma, argomenti)] -> le risposte nello stesso ordine; None = non risponde. «una_volta»: e' un comando, e se
    la connessione cade mentre lo si da' non si sa se e' arrivato: non lo si ripete."""
    if not domande:
        return []
    with _CHIAVE:
        try:
            return _manda(_collega(), domande, secondi)
        except ErroreMac:
            raise
        except Exception:  # noqa: BLE001 - la connessione e' caduta: se ne fa un'altra, una volta
            _V.clear()
            return [None] * len(domande) if una_volta else _manda(_collega(), domande, secondi)
        finally:
            if any(not d[3].startswith("Get") for d in domande):
                GESTO["quando"] = time.monotonic()


def _prop(chi: tuple, interfaccia: str, nome: str) -> tuple:
    return (*chi, _PROP, "Get", "ss", (_I + interfaccia, nome))


def _valore(r):
    """Il valore dentro la risposta a _prop."""
    return r[0][1] if r and isinstance(r[0], tuple) and len(r[0]) == 2 else None


def _stati(r) -> int:
    v = list(r[0]) if r else []
    return (v[0] if v else 0) | ((v[1] if len(v) > 1 else 0) << 32)


def _ha(stati: int, quale: int) -> bool:
    return bool(stati >> quale & 1)


def _pulito(t) -> str:
    return " ".join(str(t or "").replace("￼", " ").split())


# ------------------------------------------------------------------ quale programma, quale finestra

def _programmi() -> list[tuple[tuple, int]]:
    """[(programma, il suo processo)]: tutti quelli che rispondono."""
    r = _chiedi([(*_REGISTRO, _I + "Accessible", "GetChildren", "", ())])[0]
    chi = [tuple(x) for x in (r[0] if r else [])]
    pid = _V["pid"]
    nuovi = [c[0] for c in chi if c[0] not in pid]
    bus = ("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus")
    for nome, r in zip(nuovi, _chiedi([(*bus, "GetConnectionUnixProcessID", "s", (n,)) for n in nuovi])):
        pid[nome] = int(r[0]) if r else 0
    return [(c, pid.get(c[0], 0)) for c in chi]


def cornici(solo: list[tuple] | None = None) -> list[dict]:
    """Le finestre di questi programmi (o di tutti): {"chi", "app" (il programma), "pid", "nome", "ruolo", "stati"}."""
    tutti = solo if solo is not None else _programmi()
    figli = _chiedi([(*c, _I + "Accessible", "GetChildren", "", ()) for c, _p in tutti])
    fuori = [{"chi": tuple(f), "app": c, "pid": p} for (c, p), r in zip(tutti, figli) for f in (r[0] if r else [])[:60]]
    domande = [d for f in fuori for d in (_prop(f["chi"], "Accessible", "Name"), (*f["chi"], _I + "Accessible", "GetRole", "", ()),
                                          (*f["chi"], _I + "Accessible", "GetState", "", ()))]
    risposte = _chiedi(domande)
    for i, f in enumerate(fuori):
        nome, ruolo, stati = risposte[i * 3:i * 3 + 3]
        f.update(nome=_pulito(_valore(nome)), ruolo=int(ruolo[0]) if ruolo else 0, stati=_stati(stati))
    return [f for f in fuori if f["ruolo"]]


def tiene_ferma(pid: int, titolo: str) -> bool | None:
    """Questa finestrella blocca quella che ha sotto? Per quando la scrivania non lo sa. None = il programma non risponde a nessuno: quasi sempre e' proprio lei che lo tiene fermo."""
    suoi = [c for c in _programmi() if c[1] == pid]
    if suoi and not any(_chiedi([(*c, _I + "Accessible", "GetChildren", "", ()) for c, _p in suoi], 0.7)):
        return None
    titolo = _pulito(titolo)
    return any((c["ruolo"] == 2 or _ha(c["stati"], _MODALE)) and _ha(c["stati"], _SI_VEDE) and (c["nome"] == titolo or not c["nome"] or not titolo) for c in cornici(suoi))


def _la_finestra(f: dict) -> dict | None:
    """La finestra davanti (quella di linux.finestre) vista dall'accessibilita'; None = quel programma non risponde."""
    nota = _V.get("finestre", {}).get(f["numero"])
    if nota:
        r = _chiedi([(*nota["chi"], _I + "Accessible", "GetState", "", ())], 1.0)[0]
        if r and not _ha(_stati(r), _MORTO):
            return nota
    from . import linux
    programmi, titolo = _programmi(), _pulito(f["titolo"])
    aperte = linux.finestre()
    altre = {_pulito(w["titolo"]) for w in aperte if w["numero"] != f["numero"]} - {titolo, ""}
    gia = {n["chi"] for w in aperte if w["numero"] != f["numero"] and (n := _V["finestre"].get(w["numero"]))}   # «Il file esiste gia'» di Qt ha lo stesso titolo della finestra che copre
    for suoi in (True, False):  # quelli chiusi in una scatola hanno un altro numero
        gruppo = [c for c in programmi if (c[1] == f["pid"]) == suoi]
        if gruppo and not suoi:  # GNOME disegna lui la barra dei programmi vecchi, e la presenta come se fosse la finestra: dentro ci sono solo «riduci» e «chiudi»
            nomi = _chiedi([_prop(c[0], "Accessible", "Name") for c in gruppo])
            gruppo = [c for c, n in zip(gruppo, nomi) if _valore(n) != "mutter-x11-frames"]
        sue = [c for c in cornici(gruppo) if c["ruolo"] in _FINESTRE and c["nome"] not in altre] if gruppo else []
        voti = [((c["nome"] == titolo) * 4 + _ha(c["stati"], _ATTIVA) * 2 + _ha(c["stati"], _SI_VEDE) - (c["chi"] in gia) * 0.5, c) for c in sue]
        buone = [v for v in voti if v[0] >= (1 if suoi else 4)] if titolo or suoi and f["pid"] else []   # fra gli altri programmi una senza titolo puo' essere di chiunque: la barra di GNOME non ce l'ha
        if buone:
            voto, scelta = max(buone, key=lambda v: v[0])
            if suoi and (voto < 4 or not titolo) and (vera := _di_chi_non_ne_ha(programmi, aperte, f)):
                voto, scelta = 4, vera
            if voto > 1:  # una che «si vede» e basta puo' essere un'altra: la prossima volta si riguarda
                _V["finestre"] = {**dict(list(_V["finestre"].items())[-40:]), f["numero"]: scelta}
            return scelta
    return None if titolo else _di_chi_non_ne_ha(programmi, aperte, f)


def _di_chi_non_ne_ha(programmi: list[tuple], aperte: list[dict], f: dict) -> dict | None:
    """«Salva con nome» di GNOME la disegna un programma a parte (il portale), e la scrivania la da' per sua: chi l'ha davvero e' uno che, per la scrivania, di finestre non ne ha.
    «Il file esiste gia'», che non ha titolo, e' dello stesso programma della finestra che copre."""
    titolo, coperta = _pulito(f["titolo"]), None
    if titolo:
        con_le_loro = {w["pid"] for w in aperte}
        altri = [c for c in programmi if c[1] not in con_le_loro]
    else:
        sotto = next((w for w in aperte if w["numero"] == f.get("di") and _pulito(w["titolo"])), None)
        coperta = _la_finestra(sotto) if sotto else None
        altri = [c for c in programmi if c[0] == coperta["app"]] if coperta and coperta["pid"] != f["pid"] else []
    sue = [c for c in cornici(altri) if c["ruolo"] in _FINESTRE and _ha(c["stati"], _SI_VEDE)] if altri else []
    return next((c for c in sue if (c["nome"] == titolo if titolo else c["chi"] != coperta["chi"])), None)


def famiglia(app: tuple, risposte: list | None = None) -> str:
    """Con che cosa e' fatto un programma: «gtk3», «gtk4», «qt6»... «risposte»: quelle a queste due domande, se sono gia' state fatte."""
    nome, versione = risposte or _chiedi([_prop(app, "Application", "ToolkitName"), _prop(app, "Application", "Version")])
    return str(_valore(nome) or "").lower() + str(_valore(versione) or "")[:1]


def _come_misura(chi: tuple, app: tuple, f: dict) -> tuple[int, float, float, float]:
    """Come si passa dalle misure del programma ai punti dello schermo: (quali misure chiedere, ingrandimento, x, y). Ogni famiglia di programmi conta a modo suo:
    dallo schermo, dall'ombra (GTK 3), dal bordo (GTK 4), da un punto che dice lei (Firefox), da sotto la barra del titolo (Qt su Wayland), in punti ingranditi
    o no. Si confronta con dove la finestra sta davvero."""
    larga = f.get("dentro")
    schermo, dentro, nome, versione = _chiedi([(*chi, _I + "Component", "GetExtents", "u", (0,)), (*chi, _I + "Component", "GetExtents", "u", (1,)),
                                               _prop(app, "Application", "ToolkitName"), _prop(app, "Application", "Version")])
    schermo, dentro = (schermo[0] if schermo else None), (dentro[0] if dentro else None)
    if not larga:  # non si sa dove sta la finestra: vale quello che dice il programma
        return (0, 1.0, 0.0, 0.0)
    x, y, w, h = larga
    sinistra, destra, sopra, sotto = f.get("ombra") or (0, 0, 0, 0)
    sua_x, sua_y, sua_w, sua_h = dentro or schermo or (0, 0, 0, 0)
    bordo = (x + sinistra, y + sopra, w - sinistra - destra, h - sopra - sotto)
    scelte = []
    for i, (rx, ry, rw, rh) in enumerate((larga, bordo, (f["x"], f["y"], f["w"], f["h"]))):
        k = rw / sua_w if sua_w > 0 else 1.0
        tondo = max(1.0, round(k * 4) / 4)
        largo, alto = abs(k - tondo), abs(rh / sua_h - tondo) if sua_h > 0 else 0.0
        scelte.append((round(largo + (tondo != 1.0) * 0.01, 3), round(alto, 3), i, tondo, rx - sua_x * tondo, ry - sua_y * tondo))
    storto, alto, _i, k, ox, oy = min(scelte)
    if storto + alto > 0.004 and sua_w > 0:
        # Non e' nessuna di quelle: la barra del titolo se l'e' disegnata il programma, e conta da li' sotto. I bordi ai lati e sotto sono uguali.
        in_piu, in_su = bordo[2] - sua_w * k, bordo[3] - sua_h * k
        if 0 <= in_piu <= 40 * k and in_piu <= in_su <= 90 * k:
            ox, oy = bordo[0] + in_piu / 2 - sua_x * k, bordo[1] + in_su - in_piu / 2 - sua_y * k
    if schermo and famiglia(app, [nome, versione]) not in ("gtk4", "gtk5") and any(abs(schermo[0] * k - a) <= 4 and abs(schermo[1] * k - b) <= 4 for a, b in ((x, y), (x + sinistra, y + sopra), (f["x"], f["y"]))):
        return 0, k, 0.0, 0.0
    return 1, k, float(ox), float(oy)


# ------------------------------------------------------------------ leggere

def _scendi(radici: list[dict], misure: tuple, limite: int, nascosti: bool, fine: float, cerca_cursore: bool = False) -> list[dict]:
    """Tutto quello che si vede dentro queste finestre, un piano alla volta. Ogni voce: chi, ruolo, stati, nome, via (il suo posto), padre, su, zona."""
    piano, fuori, contati = radici, [], 0
    while piano and time.monotonic() < fine and contati < 6000 and len(fuori) < limite * 3:
        contati += len(piano)
        n = 4
        r = _chiedi([d for v in piano for d in (_prop(v["chi"], "Accessible", "Name"), (*v["chi"], _I + "Accessible", "GetRole", "", ()),
                                                (*v["chi"], _I + "Accessible", "GetState", "", ()), _prop(v["chi"], "Accessible", "ChildCount"))],
                    max(0.2, fine - time.monotonic()))
        vivi = []
        for i, v in enumerate(piano):
            nome, ruolo, stati, figli = r[i * n:i * n + n]
            if not ruolo:
                continue
            v.update(nome=_pulito(_valore(nome)), ruolo=int(ruolo[0]), stati=_stati(stati), figli=int(_valore(figli) or 0))
            if nascosti or _ha(v["stati"], _SI_VEDE) or len(v["via"]) < 2:
                vivi.append(v)
        fuori += vivi
        # Uno solo: e' lui. Tanti insieme, la scheda di una fila, una tendina dove si scrive: lo prestano a qualcuno che sta piu' dentro.
        if cerca_cursore and (col := _col_cursore_fra(fuori)) and col[0]["ruolo"] != _TENDINA and (_tipo(col[0]) in _SI_SCRIVE_DENTRO or len(col) == 1 and
                                                                                                  RUOLI[col[0]["ruolo"]] != "TabItem"):
            return fuori
        genitori = [v for v in vivi if v["figli"] > 0 and v["ruolo"] not in (_TERMINALE,)]
        grandi = [v for v in genitori if v["figli"] > _GRANDE]
        normali = [v for v in genitori if v["figli"] <= _GRANDE]
        r = _chiedi([(*v["chi"], _I + "Accessible", "GetChildren", "", ()) for v in normali], max(0.2, fine - time.monotonic()))
        piano = []
        for v, figli in [*zip(normali, ([tuple(x) for x in (x[0] if x else [])] for x in r)), *((v, _in_vista(v, misure)) for v in grandi)]:
            sopra = v["su"] or v["ruolo"] in (_MENU, _MENU_VOLANTE, 35)
            piano += [{"chi": f, "via": (*v["via"], i), "padre": v, "su": sopra} for i, f in enumerate(figli) if f[1] != "/org/a11y/atspi/null"]
        piano = _tendine_aperte(piano, nascosti)
    return fuori


_SI_SCRIVE_DENTRO = ("Edit", "Document")


def _col_cursore_fra(voci: list[dict]) -> list[dict]:
    """Chi ha il cursore. Con Qt lo dice anche chi lo presta: in Kate e KWrite i pulsanti della barra in basso («7:14», «INSERT»), la scheda del file e il testo, tutti insieme. E' di chi si
    lascia scrivere."""
    col = [v for v in voci if _ha(v["stati"], _CURSORE) and v["ruolo"] in RUOLI]
    return sorted((v for v in col if _tipo(v) in _SI_SCRIVE_DENTRO), key=lambda v: v["ruolo"] == _TENDINA) or col


def _tendine_aperte(piano: list[dict], nascosti: bool) -> list[dict]:
    """L'elenco di un menu a tendina chiuso c'e' lo stesso, e per certi programmi (Qt) «si vede»: ma e' largo zero. Quello aperto sta sopra a tutto."""
    elenchi = [v for v in piano if v["padre"]["ruolo"] == _TENDINA]
    chiusi = set()
    for v, z in zip(elenchi, _chiedi([(*v["chi"], _I + "Component", "GetExtents", "u", (0,)) for v in elenchi])):
        larga, alta = z[0][2:] if z else (0, 0)
        v["su"] = v["su"] or (alta > 40 and larga > 20)
        if larga < 4 or alta < 4:
            chiusi.add(id(v))
    return piano if nascosti or not chiusi else [v for v in piano if id(v) not in chiusi]


def _in_vista(v: dict, misure: tuple) -> list[tuple]:
    """Di un elenco lunghissimo, le righe che si vedono: la prima e l'ultima si trovano toccando il punto dove stanno."""
    r = _chiedi([(*v["chi"], _I + "Component", "GetExtents", "u", (1,))])[0]
    if not r:
        return []
    x, y, w, h = r[0]
    punti = [(x + 12, y + q) for q in (8, 34, 60)] + [(x + 12, y + h - q) for q in (8, 34, 60)]
    trovati = [tuple(t[0]) for t in _chiedi([(*v["chi"], _I + "Component", "GetAccessibleAtPoint", "iiu", (a, b, 1)) for a, b in punti]) if t]
    trovati = [t for t in dict.fromkeys(trovati) if t[1] != "/org/a11y/atspi/null" and t != v["chi"]]
    posti = [t[0] for t in _chiedi([(*t, _I + "Accessible", "GetIndexInParent", "", ()) for t in trovati]) if t and t[0] >= 0]
    prima, ultima = (min(posti), max(posti)) if posti else (0, _GRANDE)
    quali = range(max(0, prima - 12), min(v["figli"], ultima + 13, prima + _GRANDE))
    return [tuple(t[0]) for t in _chiedi([(*v["chi"], _I + "Accessible", "GetChildAtIndex", "i", (i,)) for i in quali]) if t]


def _tipo(v: dict) -> str:
    ruolo, stati, padre = v["ruolo"], v["stati"], (v.get("padre") or {}).get("ruolo")
    if ruolo == _TESTO and not _ha(stati, _SI_SCRIVE):
        return "Document" if _ha(stati, _PIU_RIGHE) and _ha(stati, _PRENDE_CURSORE) else "Text"
    if ruolo in (_TESTO, 79) and _ha(stati, _PIU_RIGHE):
        return "Document"
    if ruolo == _TENDINA and _ha(stati, _SI_SCRIVE):  # la barra degli indirizzi di Firefox
        return "Edit"
    if ruolo == _IMMAGINE or ruolo not in RUOLI:  # quello che si puo' scegliere col tabulatore e ha un nome vale come un pulsante
        return "Button" if v["nome"] and _ha(stati, _PRENDE_CURSORE) and ruolo not in (*_FINESTRE, 39, 49, 60, 65, 66, 55, 31, 98, 95, 82, 18, 6) else ""
    if ruolo == _MENU and padre not in (_BARRA_MENU, _MENU, _MENU_VOLANTE, 35):  # il riquadro di un menu, non una sua voce
        return ""
    return RUOLI[ruolo]


def _stato(tipo: str, v: dict) -> str:
    """Come sta: le stesse parole di Windows (elementi._stato)."""
    s, st = [], v["stati"]
    if tipo == "CheckBox":
        s.append("a meta'" if _ha(st, _A_META) else "spuntata" if _ha(st, _SPUNTATO) or _ha(st, _PREMUTO) else "non spuntata")
    elif tipo == "RadioButton":
        s.append("scelta" if _ha(st, _SPUNTATO) else "non scelta")
    elif tipo == "TabItem":
        s += ["aperta"] if _ha(st, _SCELTO) else []
    elif tipo in ("ListItem", "DataItem", "TreeItem"):
        s += ["scelta"] if _ha(st, _SCELTO) else []
    elif (tipo == "MenuItem" and _ha(st, _SPUNTATO)) or (v["ruolo"] == _TOGLIE and (_ha(st, _PREMUTO) or _ha(st, _SPUNTATO))):
        s.append("attivo")
    if tipo in ("ComboBox", "MenuItem", "Button") and _ha(st, _APERTO):
        s.append("aperto")
    if tipo == "Slider" and v.get("da_a"):
        s.append("da {:g} a {:g}".format(*v["da_a"]))
    if tipo not in ("Text", "ProgressBar") and not _ha(st, _ACCESO) and not _ha(st, _SENSIBILE):
        s.append("spento")
    return ", ".join(s)


def _scelte_dentro(tendine: list[dict]) -> list[tuple[dict, tuple]]:
    """[(tendina, la voce scelta)] per quelle che non lo dicono: e' quella segnata nel loro elenco (i browser)."""
    if not tendine:
        return []
    elenchi = [(v, tuple(x)) for v, r in zip(tendine, _chiedi([(*v["chi"], _I + "Accessible", "GetChildren", "", ()) for v in tendine])) for x in (r[0] if r else [])[:2]]
    voci = [(v, tuple(x)) for (v, _e), r in zip(elenchi, _chiedi([(*e, _I + "Accessible", "GetChildren", "", ()) for _v, e in elenchi])) for x in (r[0] if r else [])[:80]]
    voci += [(v, e) for v, e in elenchi]
    fuori, fatte = [], set()
    for (v, x), r in zip(voci, _chiedi([(*x, _I + "Accessible", "GetState", "", ()) for _v, x in voci])):
        if _ha(_stati(r), _SCELTO) and id(v) not in fatte:
            fatte.add(id(v))
            fuori.append((v, x))
    return fuori


def _dettagli(voci: list[dict]) -> None:
    """Quello che serve solo a certe voci: che cosa c'e' scritto nei campi, fin dove va un cursore, il nome di chi non ce l'ha."""
    campi = [v for v in voci if v["tipo"] in ("Edit", "Document") and v["ruolo"] != _PASSWORD]
    r = _chiedi([_prop(v["chi"], "Text", "CharacterCount") for v in campi])
    for v, quanti in zip(campi, r):
        v["lunghi"] = _valore(quanti)
    campi = [v for v in campi if isinstance(v["lunghi"], int)]
    r = _chiedi([(*v["chi"], _I + "Text", "GetText", "ii", (max(0, v["lunghi"] - 400) if v["ruolo"] == _TERMINALE else 0, v["lunghi"] if v["ruolo"] == _TERMINALE else
                                                             min(v["lunghi"], 400))) for v in campi])
    for v, testo in zip(campi, r):
        if testo:
            v["valore"], v["legge"] = _pulito(testo[0])[-300 if v["ruolo"] == _TERMINALE else 0:][:300], True
    muti = [v for v in voci if v["tipo"] == "Text" and not v["nome"]]
    for v, testo in zip(muti, _chiedi([(*v["chi"], _I + "Text", "GetText", "ii", (0, 300)) for v in muti])):
        v["nome"] = _pulito(testo[0]) if testo else ""
    cursori = [v for v in voci if v["tipo"] == "Slider"]
    r = _chiedi([_prop(v["chi"], "Value", n) for v in cursori for n in ("CurrentValue", "MinimumValue", "MaximumValue")])
    for i, v in enumerate(cursori):
        adesso, da, a = (_valore(x) for x in r[i * 3:i * 3 + 3])
        if adesso is not None:
            v["valore"], v["da_a"] = f"{adesso:g}", (da or 0, a or 0)
    tendine = [v for v in voci if v["tipo"] == "ComboBox"]
    r = _chiedi([(*v["chi"], _I + "Selection", "GetSelectedChild", "i", (0,)) for v in tendine])
    scelti = [(v, tuple(x[0])) for v, x in zip(tendine, r) if x and x[0][1] != "/org/a11y/atspi/null"]
    detti = {id(v) for v, _s in scelti}
    scelti += _scelte_dentro([v for v in tendine if id(v) not in detti and v["figli"]])
    for (v, _s), nome in zip(scelti, _chiedi([_prop(s, "Accessible", "Name") for _v, s in scelti])):
        v["valore"], v["legge"] = _pulito(_valore(nome)), True
    for v in tendine:  # senza un'etichetta il nome che da' il programma e' quello che c'e' scelto
        if v["nome"] and v["nome"] == v.get("valore"):
            v["nome"] = ""
    for v in campi:   # dove si puo' anche scrivere (Qt, KDE) il campo vero sta dentro, e la tendina si chiama come quello che c'e' scritto
        if (fuori := v.get("padre")) and fuori["ruolo"] == _TENDINA and fuori.get("tipo") == "Edit":
            fuori["campo"], fuori["nome"] = v, "" if fuori["nome"] == v.get("valore") else fuori["nome"]
    senza = [v for v in voci if not v["nome"] and v["tipo"] not in ("Text", "ListItem", "DataItem", "TreeItem")]
    r = _chiedi([d for v in senza for d in ((*v["chi"], _I + "Accessible", "GetRelationSet", "", ()), _prop(v["chi"], "Accessible", "Description"),
                                            (*v["chi"], _I + "Accessible", "GetAttributes", "", ()))])
    etichette = []
    for i, v in enumerate(senza):
        legami, descrizione, attributi = r[i * 3:i * 3 + 3]
        sua = next((tuple(quali[0]) for tipo, quali in (legami[0] if legami else []) if tipo == 2 and quali), None)  # 2: «ha per etichetta»
        if sua:
            etichette.append((v, sua))
        v["nome"] = _pulito(_valore(descrizione)) or _pulito((attributi[0] if attributi else {}).get("placeholder-text"))
    for (v, _e), nome in zip(etichette, _chiedi([_prop(e, "Accessible", "Name") for _v, e in etichette])):
        v["nome"] = _pulito(_valore(nome)).rstrip(":") or v["nome"]
    for v in voci:
        if v.get("campo"):
            v["campo"]["nome"] = v["campo"]["nome"] or v["nome"]


def _scatole(voci: list[dict]) -> set[int]:
    """Un pulsante dentro un altro con lo stesso nome (GTK), una riga di testo dentro il suo paragrafo (i browser), il campo di una tendina dove si scrive: conta quello piu' dentro. Che e'
    scelto, o che ha il cursore, a volte lo dice solo quello fuori (le righe di File di GNOME)."""
    fuori = set()
    for v in voci:
        p = v.get("padre")
        for _ in range(3):
            if p is None:
                break
            if v["nome"] and p.get("tipo") == v["tipo"] and p.get("nome") == v["nome"] or p.get("campo") is v:
                fuori.add(id(p))
                v["stati"] |= p["stati"] & (1 << _SCELTO | 1 << _CURSORE)
            p = p.get("padre")
    return fuori


def _gia_detto(v: dict) -> bool:
    """La scritta dentro un pulsante che si chiama gia' cosi'."""
    p = v.get("padre")
    for _ in range(4):
        if p is None:
            return False
        if p.get("tipo") in ("Button", "CheckBox", "RadioButton", "MenuItem", "TabItem", "Hyperlink", "ListItem", "TreeItem", "DataItem", "ComboBox"):
            return v["nome"] in (p.get("nome") or "") or v["nome"] == p.get("valore")
        p = p.get("padre")
    return False


def _nomi_delle_righe(voci: list[dict], tutte: list[dict]) -> None:
    """Una riga di un elenco spesso non ha un nome suo: si mettono insieme i testi che ha dentro."""
    senza = {id(v): [] for v in voci if v["tipo"] in ("ListItem", "DataItem", "TreeItem", "Button", "TabItem", "MenuItem") and not v["nome"]}
    if not senza:
        return
    for v in tutte:
        if v["nome"] and v["ruolo"] in (29, 116, 83, 73, 81, _TESTO, _CELLA):
            p = v.get("padre")
            for _ in range(8):
                if p is None:
                    break
                if id(p) in senza:
                    if len(senza[id(p)]) < 8 and v["nome"] not in senza[id(p)]:
                        senza[id(p)].append(v["nome"])
                    break
                p = p.get("padre")
    for v in voci:
        if senza.get(id(v)):
            v["nome"] = " ".join(senza[id(v)])[:300]


def interroga(f: dict, limite: int = 600, nascosti: bool = False, secondi: float = 3.0, davanti: bool = False, solo: tuple | None = None) -> dict | None:
    """I comandi della finestra «f» (vedi linux.finestre): {"finestra", "app", "elementi"}. None = quel programma non risponde. «davanti»: e' quella che si vede, e la si puo' anche
    guardare; «solo»: di tutta la finestra soltanto questo pezzo."""
    fine = time.monotonic() + secondi
    sua = _la_finestra(f)
    if sua is None:
        return None
    misure = _come_misura(sua["chi"], sua["app"], f)
    # I menu del tasto destro e le tendine di certi programmi stanno accanto alla finestra, non dentro.
    volanti = [] if nascosti or solo else [c for c in cornici([(sua["app"], sua["pid"])]) if c["chi"] != sua["chi"] and _ha(c["stati"], _SI_VEDE)
                                   and (c["ruolo"] in (_MENU, _MENU_VOLANTE) or c["ruolo"] == 69 and not c["nome"])]
    radici = [{"chi": c["chi"], "via": (i,), "padre": None, "su": True} for i, c in enumerate(volanti)] + [
        {"chi": solo or sua["chi"], "via": (len(volanti),), "padre": None, "su": False}]
    tutte = _scendi(radici, misure, limite, nascosti, fine)
    for v in tutte:
        v["tipo"] = "" if v["ruolo"] == 26 and sua["ruolo"] == 2 else _tipo(v)   # la figura di un messaggio («Information») non e' una voce da scegliere
    voci = [v for v in tutte if v["tipo"]]
    r = _chiedi([(*v["chi"], _I + "Component", "GetExtents", "u", (misure[0],)) for v in voci], max(0.4, fine - time.monotonic()))
    _quali, k, ox, oy = misure
    in_vista = []
    for v, z in zip(voci, r):
        if not z:
            continue
        x, y, w, h = z[0]
        if w < 4 or h < 4 or x < -20000 or y < -20000:
            continue
        x, y = ox + (x + w / 2) * k, oy + (y + h / 2) * k
        if not nascosti and not v["su"] and not (f["x"] <= x <= f["x"] + f["w"] and f["y"] <= y <= f["y"] + f["h"]):
            continue  # scorso via: non si vede. Un menu aperto invece puo' uscire dal bordo
        v.update(x=round(x), y=round(y), zona=(round(x - w * k / 2), round(y - h * k / 2), round(x + w * k / 2), round(y + h * k / 2)))
        in_vista.append(v)
    _dettagli(in_vista)
    _nomi_delle_righe(in_vista, tutte)
    from . import campi_data_linux
    in_vista = campi_data_linux.segna(in_vista, f, davanti)
    in_vista.sort(key=lambda v: (not v["su"], v["via"]))  # prima quello che sta sopra, poi nell'ordine in cui lo si legge
    elementi, letti, scatole = [], {}, _scatole(in_vista)
    if any(v["tipo"] in _SI_SCRIVE_DENTRO and _ha(v["stati"], _CURSORE) for v in in_vista):
        for v in in_vista:   # i pulsanti che lo prestano al testo (vedi _col_cursore_fra)
            v["stati"] &= ~(1 << _CURSORE) if v["tipo"] in ("Button", "TabItem") else -1
    for v in in_vista[:limite]:
        tipo, nome = v["tipo"], v["nome"]
        if id(v) in scatole or tipo == "Text" and (not nome or _gia_detto(v)) or (tipo, nome, v["x"], v["y"]) in letti:  # il menu di una tendina certi programmi lo dicono due volte
            continue
        valore = v.get("valore") or ""
        e = {"n": nome, "t": tipo, "x": v["x"], "y": v["y"], "z": v["zona"], "p": v["ruolo"] == _PASSWORD,
             "v": "" if valore == nome and tipo != "Slider" else valore, "c": _ha(v["stati"], _CURSORE), "s": ", ".join(filter(None, (v.get("specie"), _stato(tipo, v))))}
        if v.get("data"):
            e["data"] = v["data"]
        if v.get("legge"):
            e["l"] = True
        if v["su"]:
            e["su"] = True
        if not davanti:
            e["io"] = v["chi"]
        if tipo == "MenuItem" and (v.get("padre") or {}).get("ruolo") == _BARRA_MENU:
            e["b"] = True
        elementi.append(e)
        letti[(tipo, nome, v["x"], v["y"])] = v["chi"]
    _ricorda(letti)
    from . import finestra_file_linux
    dei_file = finestra_file_linux.segna(f, sua, tutte, elementi, letti) if davanti else None   # «Apri», «Salva con nome»: qual e' il campo del nome
    return {"finestra": f["titolo"], "app": f["app"], "elementi": elementi, **({"di_file": dei_file} if dei_file else {})}


def _ricorda(letti: dict) -> None:
    global _LETTI
    vecchi = dict(list(_LETTI.items())[-1500:])
    _LETTI = {**vecchi, **letti}


# ------------------------------------------------------------------ agire senza mouse

def _chi(e: dict) -> tuple | None:
    """Il comando vero di una voce letta poco fa, se c'e' ancora."""
    if e.get("io"):   # letta in una finestra che sta dietro
        return e["io"]
    ex, ey = e.get("detto") or (e["x"], e["y"])   # dove lo mette il programma, se poi lo si e' raddrizzato
    suoi = sorted((abs(x - ex) + abs(y - ey), chi) for (t, n, x, y), chi in _LETTI.items() if t == e["t"] and n == e.get("vero", e["n"]))
    if not suoi or suoi[0][0] > 6:
        return None
    r = _chiedi([(*suoi[0][1], _I + "Accessible", "GetState", "", ())], 1.0)[0]
    return suoi[0][1] if r and not _ha(_stati(r), _MORTO) else None


_PREME = ("click", "press", "activate", "toggle", "jump", "invoke", "select", "open", "do default")


def preme(chi: tuple) -> bool | None:
    """La sua azione, una volta. False = non ne ha, o ha detto di no; None = non ha risposto, ma puo' averla fatta: un pulsante che apre un messaggio a volte risponde solo quando lo si
    chiude."""
    r = _chiedi([(*chi, _I + "Action", "GetActions", "", ())], 1.5)[0]
    azioni = [str(a[0]).lower() for a in (r[0] if r else [])]
    if not azioni:
        return False
    quale = next((i for p in _PREME for i, a in enumerate(azioni) if a == p), next((i for p in _PREME for i, a in enumerate(azioni) if p in a), 0))
    r = _chiedi([(*chi, _I + "Action", "DoAction", "i", (quale,))], 2.0, una_volta=True)[0]
    return None if r is None else bool(r[0])


def _agisci(chi: tuple) -> bool:
    return preme(chi) is not False


def _solo_lei(chi: tuple) -> bool:
    """Sceglie quella riga, e solo lei, come un clic: dove se ne possono scegliere tante quella nuova si aggiunge a quelle di prima, e un «Elimina» premuto dopo le toglierebbe tutte
    (visto con GTK 3 e 4 il 25/12/2026). False = non si puo', o ne sono rimaste scelte altre."""
    app = _chiedi([(*chi, _I + "Accessible", "GetApplication", "", ())])[0]
    if app and famiglia(tuple(app[0])).startswith("qt"):   # accende la riga, ma per il programma quella «corrente» resta l'altra: un «Elimina» toglierebbe quella
        return False
    for _ in range(3):   # una casella con dentro un'icona e una scritta: si sceglie la casella
        padre, posto = _chiedi([_prop(chi, "Accessible", "Parent"), (*chi, _I + "Accessible", "GetIndexInParent", "", ())])
        if not _valore(padre) or not posto:
            return False
        elenco = tuple(_valore(padre))
        r = _chiedi([(*elenco, _I + "Accessible", "GetInterfaces", "", ())])[0]
        if r and _I + "Selection" in r[0]:
            break
        chi = elenco
    else:
        return False
    quante = lambda: _valore(_chiedi([_prop(elenco, "Selection", "NSelectedChildren")])[0]) or 0  # noqa: E731
    _chiedi([(*elenco, _I + "Selection", "ClearSelection", "", ())])
    rimaste = quante()   # dove una e' sempre scelta non si svuota, e quella nuova ne prende il posto
    _chiedi([(*elenco, _I + "Selection", "SelectChild", "i", (posto[0],))])
    scelta = _chiedi([(*elenco, _I + "Selection", "IsChildSelected", "i", (posto[0],))])[0]
    return bool(scelta and scelta[0]) and (not rimaste or quante() == 1)


def senza_clic(e: dict) -> bool:
    """Preme, spunta o sceglie come fa il lettore di schermo, senza mouse."""
    try:
        chi = _chi(e)
        if chi is None:
            return False
        return _solo_lei(chi) if e["t"] in ("ListItem", "TreeItem", "DataItem") else _agisci(chi)
    except Exception:  # noqa: BLE001
        return False


def metti(e: dict, testo: str) -> bool:
    """Il testo dritto nel campo, senza tastiera."""
    try:
        chi = _chi(e)
        r = _chiedi([(*chi, _I + "EditableText", "SetTextContents", "s", (testo,))])[0] if chi else None
        return bool(r and r[0])
    except Exception:  # noqa: BLE001
        return False


def dai_il_cursore(campo: dict) -> bool:
    try:
        chi = _chi(campo)
        r = _chiedi([(*chi, _I + "Component", "GrabFocus", "", ())])[0] if chi else None
        return bool(r and r[0])
    except Exception:  # noqa: BLE001
        return False


def _col_cursore(f: dict) -> tuple[dict | None, dict | None]:
    """(la finestra «f», la voce dove sta il cursore)."""
    sua = _la_finestra(f)
    if sua is None:
        return None, None
    v = _V.get("cursore")  # di solito e' ancora quello di prima
    r = _chiedi([(*v["chi"], _I + "Accessible", "GetState", "", ())], 0.6)[0] if v and v["finestra"] == sua["chi"] else None
    if not r or not _ha(_stati(r), _CURSORE) or not _ha(_stati(r), _SI_VEDE):
        tutte = _scendi([{"chi": sua["chi"], "via": (0,), "padre": None, "su": False}], (1, 1.0, 0, 0), 2000, False, time.monotonic() + 0.8, cerca_cursore=True)
        v = next(iter(_col_cursore_fra(tutte)), None)
        if v is None:
            return sua, None
        v["finestra"], _V["cursore"] = sua["chi"], v
    return sua, v


def chi_ha_il_cursore(f: dict) -> list[dict]:
    """La voce col cursore e chi la contiene, dalla piu' interna: tipo, nome, se e' una password e che cosa c'e' scritto. [] = non si sa."""
    _sua, v = _col_cursore(f)
    fuori: list[dict] = []
    while v is not None and len(fuori) < 4:
        v["tipo"] = v.get("tipo") or _tipo(v)
        if not fuori:
            v["valore"], suo = "", [p for p in (v.get("padre"),) if p and p["ruolo"] == _TENDINA]   # il campo di una tendina: il nome ce l'ha lei
            for p in suo:
                p["tipo"] = _tipo(p)
            _dettagli([v, *suo])
        # In un terminale «quello che c'e' scritto» e' tutto lo schermo, non la riga.
        fuori.append({"t": v["tipo"], "n": v["nome"], "p": v["ruolo"] == _PASSWORD, "v": "" if fuori or v["ruolo"] in (_PASSWORD, _TERMINALE) else v.get("valore") or ""})
        v = v.get("padre")
    return fuori


def campo_col_cursore(f: dict) -> dict | None:
    """Il campo dove sta il cursore nella finestra «f»: tipo, nome e zona. None = non e' in un campo, o non si sa."""
    sua, v = _col_cursore(f)
    if v is None:
        return None
    tipo = _tipo(v)
    if tipo not in ("Edit", "Document", "ComboBox"):
        return None
    quali, k, ox, oy = _come_misura(sua["chi"], sua["app"], f)
    z = _chiedi([(*v["chi"], _I + "Component", "GetExtents", "u", (quali,))])[0]
    if not z:
        return None
    if not v.get("tipo"):
        v["tipo"] = tipo
        _dettagli([v])
    x, y, w, h = z[0]
    return {"t": tipo, "n": v["nome"], "zona": (round(ox + x * k), round(oy + y * k), round(ox + (x + w) * k), round(oy + (y + h) * k))}


def testo_col_cursore(f: dict, massimo: int) -> str | None:
    """Quello che c'e' scritto nel campo col cursore, com'e' (vedi elementi.testo_col_cursore)."""
    _sua, v = _col_cursore(f)
    if v is None or v["ruolo"] in (_PASSWORD, _TERMINALE) or _tipo(v) not in ("Edit", "Document"):
        return None
    quanti = _valore(_chiedi([_prop(v["chi"], "Text", "CharacterCount")])[0])
    if not isinstance(quanti, int) or quanti >= massimo:
        return None
    r = _chiedi([(*v["chi"], _I + "Text", "GetText", "ii", (0, quanti))])[0]
    return str(r[0]) if r else None


def imposta(e: dict, testo: str) -> str | None:
    """Un menu a tendina o un cursore, regolati senza mouse (vedi elementi.imposta). None = si usano mouse e tastiera."""
    from . import elementi
    chi = _chi(e)
    if chi is None:
        return None
    if e["t"] == "Slider":
        v = float(elementi.quanto(e, testo))
        _chiedi([(*chi, _PROP, "Set", "ssv", (_I + "Value", "CurrentValue", ("d", v)))])
        time.sleep(0.05)
        adesso = _valore(_chiedi([_prop(chi, "Value", "CurrentValue")])[0])
        return f"Messo «{e['n'][:50]}» a {adesso:g}" if adesso is not None and abs(adesso - v) <= max(1.0, abs(v) * 0.02) else None
    voci, coda = [], [(chi, 0)]
    while coda and len(voci) < 400:  # le voci stanno nel menu o nell'elenco della tendina, che c'e' anche da chiuso
        r = _chiedi([(*c, _I + "Accessible", "GetChildren", "", ()) for c, _p in coda])
        figli = [(tuple(x), i, p + 1) for (_c, p), risposta in zip(coda, r) for i, x in enumerate((risposta[0] if risposta else [])[:400])]
        r = _chiedi([d for x, _i, _p in figli for d in (_prop(x, "Accessible", "Name"), (*x, _I + "Accessible", "GetRole", "", ()))])
        coda = []
        for j, (x, i, p) in enumerate(figli):
            nome, ruolo = _pulito(_valore(r[j * 2])), (r[j * 2 + 1] or [0])[0]
            if ruolo in (35, 32, 8, 45) and nome:
                voci.append({"n": nome, "chi": x, "i": i})
            elif p < 3:
                coda.append((x, p))
    if not voci:
        return None
    giusta = elementi.la_voce(e, voci, testo)
    posto = voci.index(giusta)
    for prova in (lambda: _chiedi([(*chi, _I + "Selection", "SelectChild", "i", (posto,))])[0], lambda: _agisci(giusta["chi"])):
        prova()
        fine = time.monotonic() + 0.6
        while time.monotonic() < fine:
            r = _chiedi([(*chi, _I + "Selection", "GetSelectedChild", "i", (0,)), _prop(chi, "Accessible", "Name")])
            scelto = _pulito(_valore(_chiedi([_prop(tuple(r[0][0]), "Accessible", "Name")])[0])) if r[0] and r[0][0][1] != "/org/a11y/atspi/null" else ""
            if giusta["n"] in (scelto, _pulito(_valore(r[1]))):
                return f"Scelto «{giusta['n'][:60]}» in «{e['n'][:50]}»"
            time.sleep(0.05)
    return None


# ------------------------------------------------------------------ i menu in alto

def _tasti_del_menu(testo: str) -> str:
    """«s;<Alt>f:s;<Primary><Shift>s» (GTK) o «Ctrl+Shift+S» (Qt) -> «ctrl+maiusc+s»."""
    ultimo = str(testo or "").split(";")[-1].strip()
    if "<" not in ultimo and "+" in ultimo[:-1]:
        *prima, ultimo = re.split(r"\+(?=.)", ultimo)
        ultimo = "".join(f"<{p}>" for p in prima) + ultimo
    m = re.findall(r"<([^>]+)>", ultimo)
    tasto = re.sub(r"<[^>]+>", "", ultimo).strip()
    if not tasto or (not m and len(tasto) == 1):
        return ""
    nomi = {"primary": "ctrl", "control": "ctrl", "ctrl": "ctrl", "shift": "maiusc", "alt": "alt", "mod1": "alt", "super": "win"}
    return "+".join([nomi.get(x.lower(), x.lower()) for x in m] + [tasto.lower()])


def voci_menu(f: dict, massimo: int = 600, secondi: float = 2.5) -> list[dict]:
    """Tutte le voci dei menu della finestra «f», anche se sono chiusi (vedi menu.py)."""
    sua, fine = _la_finestra(f), time.monotonic() + secondi
    if sua is None:
        return []
    piano, barra = [sua["chi"]], None
    for _ in range(6):  # la barra dei menu sta in cima, pochi piani sotto la finestra
        r = _chiedi([d for c in piano for d in ((*c, _I + "Accessible", "GetRole", "", ()), (*c, _I + "Accessible", "GetChildren", "", ()))])
        barra = next((c for i, c in enumerate(piano) if (r[i * 2] or [0])[0] == _BARRA_MENU), None)
        if barra or time.monotonic() > fine:
            break
        piano = [tuple(x) for i in range(len(piano)) for x in (r[i * 2 + 1][0] if r[i * 2 + 1] else [])[:12]][:120]
    if not barra:
        return []
    voci, livello = [], [(barra, [])]
    for _ in range(6):
        r = _chiedi([(*c, _I + "Accessible", "GetChildren", "", ()) for c, _v in livello], max(0.2, fine - time.monotonic()))
        figli = [(tuple(x), via) for (_c, via), risposta in zip(livello, r) for x in (risposta[0] if risposta else [])[:120]]
        if not figli or time.monotonic() > fine or len(voci) >= massimo:
            break
        r = _chiedi([d for c, _v in figli for d in (_prop(c, "Accessible", "Name"), (*c, _I + "Accessible", "GetRole", "", ()), (*c, _I + "Accessible", "GetState", "", ()),
                                                    _prop(c, "Accessible", "ChildCount"), (*c, _I + "Action", "GetKeyBinding", "i", (0,)))], max(0.2, fine - time.monotonic()))
        livello = []
        for i, (c, via) in enumerate(figli):
            nome, ruolo, stati, quanti, tasti = r[i * 5:i * 5 + 5]
            nome, ruolo, stati = _pulito(_valore(nome)), (ruolo or [0])[0], _stati(stati)
            if ruolo == _MENU_VOLANTE or (ruolo == _MENU and not nome):  # il riquadro: le voci sono dentro
                livello.append((c, via))
            elif nome and (_valore(quanti) or 0) > 0:
                livello.append((c, [*via, nome]))
            elif nome:
                voci.append({"via": [*via, nome], "tasti": _tasti_del_menu(tasti[0] if tasti else ""), "chi": c,
                             "s": "spento" if not _ha(stati, _ACCESO) and not _ha(stati, _SENSIBILE) else "spuntata" if _ha(stati, _SPUNTATO) else ""})
    return voci[:massimo]


_APRE = re.compile(r"(?i)(\.\.\.|…)$|^(esci|chiudi|quit|exit|close)\b")   # voci che aprono una finestra, o una domanda


def premi_menu(voce: dict) -> bool:
    """La sceglie senza mouse. False = questa va scelta coi tasti o col mouse: molti programmi (GTK 3, LibreOffice) a chi li legge rispondono solo a cosa finita, e
    con una finestra aperta cosi' resterebbero zitti finche' non la si chiude."""
    if _APRE.search(voce["via"][-1]) or voce.get("tasti") in ("ctrl+q", "ctrl+w", "alt+f4"):
        return False
    _agisci(voce["chi"])
    return True


def si_legge() -> bool:
    """L'accessibilita' c'e' e qualcuno risponde?"""
    try:
        return bool(_programmi())
    except ErroreMac:
        return False
