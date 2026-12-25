"""Usare un programma del Mac da dentro, anche se la sua finestra sta dietro (25/12/2026). Lo chiama senza_mouse, che ha le parti uguali per tutti; in fondo ci sono i clic di
sempre, con la finestra davanti (pc_schermo): dove si puo' anche quelli si fanno cosi', e il mouse resta all'utente.

Al programma si chiede quello che gli chiede VoiceOver: premi, scegli, questo e' il tuo testo. La finestra resta dov'e', il mouse anche. Due cose si sono viste sui Mac veri.
- Un pulsante che apre un messaggio, o «Salva con nome», risponde solo quando lo si chiude: dopo due secondi il Mac smette di aspettare e dice «non riuscito», ma il pulsante e' stato
  premuto. Rifarlo ne aprirebbe un altro: con quell'errore si guarda com'e' la finestra, e basta.
- Finche' c'e' un messaggio aperto, la finestra sotto risponde «fatto» e non fa niente: prima di premere si guarda se ce n'e' uno."""
from __future__ import annotations

import time

from . import finestra_file_mac as pannelli, mac

_COSE = ("AXRole", "AXSubrole", "AXTitle", "AXDescription", "AXValue", "AXPlaceholderValue", "AXHelp", "AXEnabled", "AXSelected")
_RIGHE = ("ListItem", "TreeItem", "DataItem")
COL_MOUSE = "«{nome}» si preme solo col mouse: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento."
UN_MENU = "«{nome}» apre un menu, che finirebbe davanti a quello che sta facendo l'utente: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento."
COI_TASTI = "In questo campo si scrive solo con la tastiera: porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo."
DAVANTI = "«{nome}» si cambia solo con la finestra davanti: portacela (pc_finestre) e usa pc_scrivi_testo con la voce che vuoi."


def _che_la_ferma(AS, app, finestra):
    """Un messaggio che blocca tutto il programma, o un foglio attaccato proprio a quella finestra. None = la finestra ascolta."""
    for w in list(mac._attributo(AS, app, "AXWindows") or [])[:30]:
        if w != finestra and mac._attributo(AS, w, "AXModal") in (True, 1):
            return [w, *pannelli.fogli(AS, w)][-1]
    return next(reversed(pannelli.fogli(AS, finestra)), None)


def domanda(numero: int) -> int:
    """Il numero della finestrella che tiene ferma quella finestra; 0 = nessuna."""
    q = pannelli._la_finestra(numero)
    el = _che_la_ferma(*q) if q else None
    f = pannelli._del_sistema(q[0], el) if el is not None else None
    return f["numero"] if f else 0


def padrona(numero: int) -> int:
    """La finestra a cui appartiene questa finestrella: si chiama spesso come lei. Se stessa = e' lei la principale."""
    q = pannelli._la_finestra(numero)
    if not q:
        return numero
    AS, app, el = q
    for _ in range(6):
        if pannelli._ruolo(AS, el) != "AXSheet":
            break
        el = mac._attributo(AS, el, "AXParent")
    if mac._attributo(AS, el, "AXModal") in (True, 1):
        el = next((w for w in list(mac._attributo(AS, app, "AXWindows") or [])[:30] if mac._attributo(AS, w, "AXModal") not in (True, 1)), el)
    f = pannelli._del_sistema(AS, el)
    return f["numero"] if f else numero


def _ancora_lui(AS, e: dict) -> dict:
    """Il comando letto nell'elenco e' ancora li', e si chiama ancora cosi'? Quello che dice adesso."""
    from .senza_mouse import Errore
    el = e.get("io")
    cose = mac._tutti(AS, el, _COSE) if el is not None else {}
    ruolo = mac._testo(cose.get("AXRole"))
    if not ruolo:
        raise Errore("Quel comando non c'e' piu': rileggi la finestra con pc_finestra_leggi.")
    nome = mac._nome(AS, el, ruolo, cose) or (mac._testo_della_riga(AS, el) if ruolo == "AXRow" else "")
    if nome != e.get("vero", e["n"]):
        raise Errore(f"La finestra e' cambiata: li' adesso c'e' «{nome[:50]}». Rileggila con pc_finestra_leggi.")
    if cose["AXEnabled"] in (False, 0):
        raise Errore(f"«{e['n'][:50]}» adesso e' spento (grigio): non si puo' usare.")
    return cose


def agisci(e: dict, testo: str | None) -> str:
    """Lo preme, o ci scrive, una volta sola. Ritorna che cosa ha fatto; "" = il comando e' partito, ma non si sa com'e' andata."""
    from .senza_mouse import Errore
    AS, el, nome = mac._ax(), e.get("io"), e["n"][:50]
    cose = _ancora_lui(AS, e)
    if testo is not None:
        return _scrivi(AS, el, e, testo)
    if e["t"] == "ComboBox":   # premerla aprirebbe il suo menu davanti a quello che sta facendo l'utente
        raise Errore(f"Per scegliere in «{nome}» dammi «testo» con la voce che vuoi.")
    if mac._testo(cose["AXRole"]) == "AXMenuButton":   # come sopra
        raise Errore(UN_MENU.format(nome=nome))
    if e["t"] in _RIGHE:
        if not mac.scegli(AS, el):
            raise Errore(COL_MOUSE.format(nome=nome))
        return "Scelto"
    if not _si_preme(AS, el):
        raise Errore(COL_MOUSE.format(nome=nome))
    AS.AXUIElementSetMessagingTimeout(el, 1.0)
    esito = AS.AXUIElementPerformAction(el, "AXPress")
    AS.AXUIElementSetMessagingTimeout(el, 0)   # come le altre domande
    if esito in pannelli._NON_PARTITA:
        raise Errore(f"Il programma non ha accettato il comando su «{nome}»: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento.")
    if esito:
        return ""
    if e["t"] in ("CheckBox", "RadioButton"):
        adesso = pannelli._aspetta(lambda: (v := mac._attributo(AS, el, "AXValue")) != cose["AXValue"] and [v], 0.6)
        return {0: "Spento", 1: "Acceso"}.get(int(adesso[0]) if adesso and isinstance(adesso[0], (int, float, bool)) else -1, "Premuto")
    return "Premuto"


def _si_preme(AS, el) -> bool:
    errore, azioni = AS.AXUIElementCopyActionNames(el, None)
    return not errore and "AXPress" in [str(a) for a in azioni or []]


def scritto(e: dict) -> str | None:
    """Tutto il testo che c'e' adesso in quel campo. None = non si legge."""
    testo = mac._attributo(mac._ax(), e["io"], "AXValue")
    return None if testo is None else str(testo)


def _scrivi(AS, el, e: dict, testo: str) -> str:
    from .elementi import Errore as NonC_E
    from .senza_mouse import Errore
    if "/" in testo and pannelli._id(AS, el) == pannelli._NOME:   # li' una barra diventa due punti nel nome del file
        raise Errore("In quel campo va solo il nome del file, senza la cartella. Per dire anche la cartella porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo.")
    if e["t"] in ("ComboBox", "Slider"):
        try:
            if fatto := mac.imposta(e, testo):
                return fatto
        except NonC_E as exc:
            raise Errore(str(exc)) from exc
    errore, si_scrive = AS.AXUIElementIsAttributeSettable(el, "AXValue", None)
    if errore or not si_scrive:
        raise Errore(COI_TASTI if e["t"] != "ComboBox" else DAVANTI.format(nome=e["n"][:50]))
    AS.AXUIElementSetAttributeValue(el, "AXValue", testo)
    piano = lambda t: " ".join(str(t or "").split())  # noqa: E731
    if not pannelli._aspetta(lambda: piano(mac._attributo(AS, el, "AXValue")) == piano(testo), 1.0):
        adesso = str(mac._attributo(AS, el, "AXValue") or "")
        raise Errore(f"Il campo non ha preso il testo (adesso contiene «{adesso[:80]}»): porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo con «sostituisci».")
    return "Scritto"


# ------------------------------------------------------------------ i clic di sempre, con la finestra davanti

_SI_PREMONO = ("AXButton", "AXCheckBox", "AXRadioButton", "AXDisclosureTriangle")   # non quelli con un menu attaccato: finche' e' aperto il programma non risponde a nessuno
_SORDI: dict[tuple, float] = {}   # quelli che premuti da dentro non hanno fatto niente: per un minuto si usa il mouse


def _chi_e(e: dict) -> tuple:
    return (mac.finestre() or [{}])[0].get("pid"), e["t"], e["n"]


def _del_programma(AS, el) -> bool:
    """Sta in una finestra fatta dal programma, e non in una pagina: un sito a volte bada anche a dove passa il mouse."""
    for _ in range(20):
        el = mac._attributo(AS, el, "AXParent")
        ruolo = pannelli._ruolo(AS, el) if el is not None else ""
        if ruolo in ("", "AXWebArea"):
            return False
        if ruolo in ("AXWindow", "AXSheet"):
            return True
    return False


def da_premere(e: dict):
    """Il comando vero di un elemento della finestra davanti, se premerlo da dentro e' come cliccarci sopra. None = ci vuole il mouse."""
    if e["t"] not in ("Button", "CheckBox", "RadioButton", "TabItem") or e.get("img") or e.get("su") or time.time() - _SORDI.get(_chi_e(e), 0) < 60:
        return None
    try:
        AS, el = mac._in_quel_punto(e)
        cose = mac._tutti(AS, el, _COSE)
        ruolo = mac._testo(cose["AXRole"])
        si_puo = ruolo in _SI_PREMONO and cose["AXEnabled"] not in (False, 0) and mac._nome(AS, el, ruolo, cose) == e.get("vero", e["n"])
        return el if si_puo and _si_preme(AS, el) and _del_programma(AS, el) else None
    except Exception:  # noqa: BLE001 - non si lascia trovare: col mouse, come sempre
        return None


def clic(el) -> bool:
    """Una volta sola. False = di sicuro non e' partito niente, e si usa il mouse."""
    AS = mac._ax()
    AS.AXUIElementSetMessagingTimeout(el, 0.5)   # se apre un messaggio risponde solo quando lo si chiude: non lo si aspetta
    return AS.AXUIElementPerformAction(el, "AXPress") not in pannelli._NON_PARTITA


def sordo(e: dict) -> None:
    """Premuto da dentro, e non e' cambiato niente: la prossima volta si usa il mouse."""
    if len(_SORDI) > 100:
        _SORDI.clear()
    _SORDI[_chi_e(e)] = time.time()


def col_cursore(e: dict, tutto: bool) -> bool:
    """Il cursore in quel campo senza cliccarci. Solo se e' vuoto o va riscritto tutto: cosi' il Mac sceglie il testo che c'e' gia', e quello nuovo ne prenderebbe il posto."""
    if e["t"] not in ("Edit", "Document") or e.get("img") or e.get("v") and not tutto:
        return False
    try:
        AS, el = mac._in_quel_punto(e)
        return _del_programma(AS, el) and AS.AXUIElementSetAttributeValue(el, "AXFocused", True) == 0 \
            and bool(pannelli._aspetta(lambda: mac._attributo(AS, el, "AXFocused") in (True, 1), 0.4))
    except Exception:  # noqa: BLE001
        return False
