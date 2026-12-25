"""Usare un programma di Linux da dentro, anche se la sua finestra sta dietro (25/12/2026). Lo chiama senza_mouse, che ha le parti uguali per tutti.

Al programma si chiede quello che gli chiede il lettore di schermo: premi, scegli, questo e' il tuo testo. La finestra resta dov'e', il mouse anche. Certi programmi mentre hanno un
messaggio aperto non rispondono piu' a nessuno: il pulsante che l'ha aperto e' stato premuto, e non lo si rifa'."""
from __future__ import annotations

import time

from . import linux_voci as voci

_RIGHE = ("ListItem", "TreeItem", "DataItem")
_FINESTRELLE = (2, 16, 19)   # un messaggio, un dialogo, la scelta di un file
_DI_UN_MENU = (33, 129)      # una voce della barra dei menu, e il pulsante che ne apre uno
_VOCI = (33, 35)             # quello che un menu ha dentro
_MENU_ATTACCATO = 42         # lo stato di chi, premuto, fa comparire un menu
_PAGINA = 95
COL_MOUSE = "«{nome}» si preme solo col mouse: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento."
UN_MENU = "«{nome}» apre un menu, che finirebbe davanti a quello che sta facendo l'utente: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento."
COI_TASTI = "In questo campo si scrive solo con la tastiera: porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo."
DAVANTI = "«{nome}» si cambia solo con la finestra davanti: portacela (pc_finestre) e usa pc_scrivi_testo con la voce che vuoi."


def domanda(numero: int) -> int:
    """Il numero della finestrella che tiene ferma quella finestra; 0 = nessuna. Con Wayland quelle di Qt dicono di chi sono, ma non che la tengono ferma: valgono lo stesso."""
    from . import linux
    sopra = linux.sua_domanda(numero)
    for _ in range(5 if linux.wayland() else 0):
        altra = next((w["numero"] for w in linux.finestre() if w.get("di") == sopra and _di_qt(w)), 0)
        if not altra:
            break
        sopra = altra
    return sopra if sopra != numero else 0


def _di_qt(w: dict) -> bool:
    sua = voci._la_finestra(w)
    return sua is not None and sua["ruolo"] in _FINESTRELLE and voci.famiglia(sua["app"]).startswith("qt")


def padrona(numero: int) -> int:
    """La finestra a cui appartiene questa finestrella: si chiama spesso come lei. Se stessa = e' lei la principale."""
    from . import linux
    di = {w["numero"]: w.get("di") or 0 for w in linux.finestre(ridotte=True)}
    for _ in range(6):
        if not di.get(numero):
            break
        numero = di[numero]
    return numero


def _stato(chi: tuple) -> int | None:
    r = voci._chiedi([(*chi, voci._I + "Accessible", "GetState", "", ())], 1.0)[0]
    return voci._stati(r) if r else None


def _ancora_lui(e: dict) -> int:
    """Il comando letto nell'elenco e' ancora li', e si chiama ancora cosi'? I suoi stati."""
    from . import linux
    from .senza_mouse import Errore
    chi = e.get("io")
    stati = _stato(chi) if chi else None
    f = next((w for w in linux.finestre() if w["numero"] == e.get("nella")), None)
    if stati is None or voci._ha(stati, voci._MORTO) or not f:
        raise Errore("Quel comando non c'e' piu': rileggi la finestra con pc_finestra_leggi.")
    ora = [x for x in (voci.interroga(f, 5, True, 1.5, solo=chi) or {"elementi": []})["elementi"] if x.get("io") == chi]
    if ora and ora[0]["n"] != e.get("vero", e["n"]):
        raise Errore(f"La finestra e' cambiata: li' adesso c'e' «{ora[0]['n'][:50]}». Rileggila con pc_finestra_leggi.")
    if not voci._ha(stati, voci._ACCESO) and not voci._ha(stati, voci._SENSIBILE):
        raise Errore(f"«{e['n'][:50]}» adesso e' spento (grigio): non si puo' usare.")
    return stati


def _apre_un_menu(chi: tuple, stati: int) -> bool:
    """Ogni famiglia lo dice a modo suo: GTK 3 ha gia' dentro le voci, GTK 4 lo scrive sul pulsante che contiene quello che si preme, Qt al posto di «premi» ha «mostra il menu».
    Quelli dei siti non contano: il loro menu sta dentro la pagina, non davanti a tutto."""
    cosa = voci._I + "Accessible"
    padre, figlio, azioni = voci._chiedi([voci._prop(chi, "Accessible", "Parent"), (*chi, cosa, "GetChildAtIndex", "i", (0,)), (*chi, voci._I + "Action", "GetActions", "", ())])
    padre, figlio = tuple(voci._valore(padre) or ()), tuple(figlio[0]) if figlio else ()

    def ruolo(di: tuple) -> int:
        r = voci._chiedi([(*di, cosa, "GetRole", "", ())])[0] if di else None
        return r[0] if r else 0
    if not (voci._ha(stati, _MENU_ATTACCATO) or ruolo(chi) in _DI_UN_MENU or ruolo(figlio) in _VOCI or {str(a[0]).lower() for a in (azioni[0] if azioni else [])} - {"setfocus"} == {"showmenu"} or
            voci.RUOLI.get(ruolo(padre)) == "Button" and voci._ha(_stato(padre) or 0, _MENU_ATTACCATO)):
        return False
    for _ in range(40):
        su = ruolo(padre)
        if not su or su in voci._FINESTRE:
            break
        if su == _PAGINA:
            return False
        padre = tuple(voci._valore(voci._chiedi([voci._prop(padre, "Accessible", "Parent")])[0]) or ())
    return True


def agisci(e: dict, testo: str | None) -> str:
    """Lo preme, o ci scrive, una volta sola. Ritorna che cosa ha fatto; "" = il comando e' partito, ma non si sa com'e' andata."""
    from .senza_mouse import Errore
    chi, nome = e.get("io"), e["n"][:50]
    era = _ancora_lui(e)
    if testo is not None:
        return _scrivi(chi, e, testo)
    if e["t"] == "ComboBox":   # premerla aprirebbe il suo elenco davanti a quello che sta facendo l'utente
        raise Errore(f"Per scegliere in «{nome}» dammi «testo» con la voce che vuoi.")
    if e["t"] in _RIGHE:
        if not voci.senza_clic(e):
            raise Errore(COL_MOUSE.format(nome=nome))
        return "Scelto"
    if e["t"] in ("Button", "MenuItem") and _apre_un_menu(chi, era):
        raise Errore(UN_MENU.format(nome=nome))
    esito = voci.preme(chi)
    if esito is None:
        return ""
    if esito is False:
        raise Errore(COL_MOUSE.format(nome=nome))
    if e["t"] in ("CheckBox", "RadioButton"):
        fine = time.monotonic() + 0.6
        while (stati := _stato(chi)) is not None and voci._ha(stati, voci._SPUNTATO) == voci._ha(era, voci._SPUNTATO) and time.monotonic() < fine:
            time.sleep(0.05)
        return "Premuto" if stati is None else "Acceso" if voci._ha(stati, voci._SPUNTATO) else "Spento"
    return "Premuto"


def scritto(e: dict) -> str | None:
    """Tutto il testo che c'e' adesso in quel campo. None = non si legge."""
    quanti = voci._valore(voci._chiedi([voci._prop(e["io"], "Text", "CharacterCount")])[0])
    r = voci._chiedi([(*e["io"], voci._I + "Text", "GetText", "ii", (0, quanti))])[0] if isinstance(quanti, int) else None
    return str(r[0]) if r else None


def _scrivi(chi: tuple, e: dict, testo: str) -> str:
    from .elementi import Errore as NonC_E
    from .senza_mouse import Errore
    if e["t"] in ("ComboBox", "Slider"):
        try:
            fatto = voci.imposta(e, testo)
        except NonC_E as exc:
            raise Errore(str(exc)) from exc
        if not fatto:
            raise Errore(DAVANTI.format(nome=e["n"][:50]))
        return fatto
    r = voci._chiedi([(*chi, voci._I + "EditableText", "SetTextContents", "s", (testo,))])[0]
    piano = lambda t: " ".join(str(t or "").split())  # noqa: E731
    fine = time.monotonic() + 1.0
    while piano(adesso := scritto(e) or "") != piano(testo):
        if time.monotonic() > fine:
            raise Errore(f"Il campo non ha preso il testo (adesso contiene «{adesso[:80]}»): porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo con «sostituisci»." if r and r[0] else COI_TASTI)
        time.sleep(0.05)
    return "Scritto"
