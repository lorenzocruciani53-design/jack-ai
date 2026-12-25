"""Le finestre «Apri» e «Salva con nome» del Mac (25/12/2026). Le chiama finestra_file, che ha le parti uguali per tutti.

Le fa il sistema, uguali per tutti i programmi, e i loro pezzi hanno un nome interno che non cambia con la lingua: e' da li' che si riconoscono. Due cose le hanno solo loro.
- Nel campo del nome un percorso non vale: «Desktop/fatture.csv» diventa un file coi due punti nel nome. La cartella si dice con comando+maiuscole+G, che apre un foglio dove la si
  scrive e si preme Invio. Lo stesso foglio sceglie anche il file da aprire: per questo in «Apri» Jack vede un campo «Nome file» che sullo schermo non c'e'.
- Il menu «Dove» dice come si chiama la cartella, non dove sta, e di «Fatture» ce ne possono essere due. Il percorso si sa se ce l'ha portata Jack, o se e' una delle solite."""
from __future__ import annotations

import os
import time
import unicodedata
from pathlib import Path

from . import mac

_PANNELLI = ("save-panel", "open-panel")
_NOME, _DOVE, _CONFERMA, _LASCIA = "saveAsNameTextField", "where popup", "OKButton", "CancelButton"
_VAI, _STRADA, _CHIUDI = "GoToWindow", "PathTextField", "CloseButton"
_NON_PARTITA = (-25201, -25206, -25208, -25211)   # la pressione non e' arrivata di sicuro; con gli altri errori puo' essere arrivata, e non si rifa'
_MESSE: dict[int, tuple[str, str, str]] = {}   # finestra -> (come si chiama la cartella, dove sta, il file scelto): l'ultimo posto dove l'ha portata Jack
_PER_NOME: dict[str, str] = {}                 # come si chiama -> dove sta: il pannello dopo si riapre nella stessa cartella


def _id(AS, el) -> str:
    return str(mac._attributo(AS, el, "AXIdentifier") or "") if el is not None else ""


def _ruolo(AS, el) -> str:
    return str(mac._attributo(AS, el, "AXRole") or "")


def _zona(AS, el) -> tuple | None:
    p, m = mac._coppia(AS, mac._attributo(AS, el, "AXPosition"), "punto"), mac._coppia(AS, mac._attributo(AS, el, "AXSize"), "misura")
    return (*p, p[0] + m[0], p[1] + m[1]) if p and m else None


def _del_sistema(AS, el) -> dict | None:
    """Quella finestra nell'elenco del sistema, dove ha un numero: sta nello stesso posto ed e' grande uguale."""
    z = _zona(AS, el)
    return next((w for w in mac.finestre() if all(abs(a - b) < 4 for a, b in zip(z, (w["x"], w["y"], w["x"] + w["w"], w["y"] + w["h"])))), None) if z else None


def fogli(AS, el) -> list:
    """I fogli aperti sopra a quella finestra: «Salva con nome», e sopra a lui «Esiste gia'»."""
    trovati = []
    for _ in range(4):
        el = next((f for f in list(mac._attributo(AS, el, "AXChildren") or [])[:200] if _ruolo(AS, f) == "AXSheet"), None)
        if el is None:
            break
        trovati.append(el)
    return trovati


def _in_fila(AS, app):
    """Quella col cursore, poi quelle che copre (un foglio sta dentro alla finestra che copre), poi le altre del programma coi loro fogli."""
    el = mac._attributo(AS, app, "AXFocusedWindow")
    for _ in range(6):
        if el is None or _ruolo(AS, el) not in ("AXWindow", "AXSheet"):
            break
        yield el
        el = mac._attributo(AS, el, "AXParent")
    tutte = list(mac._attributo(AS, app, "AXWindows") or [])[:30]
    yield from tutte
    for w in tutte:
        yield from fogli(AS, w)


def _la_finestra(numero: int) -> tuple | None:
    """(accessibilita', programma, finestra) di quel numero."""
    AS, f = mac._ax(), next((w for w in mac.finestre() if w["numero"] == numero), None)
    if AS is None or f is None:
        return None
    app = AS.AXUIElementCreateApplication(f["pid"])
    sua = (f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"])
    el = next((w for w in _in_fila(AS, app) if (z := _zona(AS, w)) and all(abs(a - b) < 4 for a, b in zip(z, sua))), None)
    return (AS, app, el) if el is not None else None


def _pezzi(AS, pannello) -> tuple[dict, list]:
    """(i comandi del pannello, dal loro nome interno; i posti dove si vedono i file). Nel pannello grande i comandi stanno piu' dentro."""
    trovati, elenchi, piano = {}, [], [pannello]
    for _ in range(4):
        sotto = []
        for el in piano:
            for f in list(mac._attributo(AS, el, "AXChildren") or [])[:60]:
                cose = mac._tutti(AS, f, ("AXRole", "AXIdentifier"))
                ruolo, chi = str(cose["AXRole"] or ""), str(cose["AXIdentifier"] or "")
                if chi in (_NOME, _DOVE, _CONFERMA, _LASCIA):
                    trovati.setdefault(chi, f)
                elif ruolo in ("AXScrollArea", "AXBrowser"):
                    elenchi.append(f)
                elif ruolo in ("AXGroup", "AXSplitGroup"):
                    sotto.append(f)
        piano = sotto
    return trovati, elenchi


def _dove_sta(numero: int, detta: str) -> str:
    from . import file_pc
    if detta and _MESSE.get(numero, ("",))[0] == detta:
        return _MESSE[numero][1]
    k, vere = file_pc.nota(detta), file_pc.cartelle()
    if k in vere and file_pc.piatto(detta) not in ("foto", "photos", "film"):   # «Foto» puo' essere una cartella qualunque
        return str(vere[k])
    casa = Path.home()
    return str(casa) if detta and detta == casa.name else _PER_NOME.get(detta, "")


def _dai_file(AS, elenchi: list, detta: str) -> str:
    """Dove sta la cartella che si vede, chiesto ai file che ha dentro: ognuno sa il suo percorso. A colonne si vedono anche quelli delle cartelle prima: vale chi sta in una che si chiama cosi'."""
    coda = list(elenchi)
    for _ in range(120):
        if not coda:
            break
        el = coda.pop(0)
        url = mac._attributo(AS, el, "AXURL")
        if url is None:
            coda += list(mac._attributo(AS, el, "AXChildren") or [])[:6]
            continue
        try:
            dove = os.path.dirname(str(url.filePathURL().path()).rstrip("/"))   # quello che dice di suo e' un numero, non un percorso
        except Exception:  # noqa: BLE001 - non e' un file
            continue
        if detta in (os.path.basename(dove), _come_la_chiama(dove)):
            return dove
    return ""


def _com_e(AS, el, numero: int) -> dict:
    from . import file_pc
    pezzi, elenchi = _pezzi(AS, el)

    def dice(chi: str, che: str) -> str:
        return str(mac._attributo(AS, pezzi[chi], che) or "").strip() if chi in pezzi else ""
    mostra, apre = dice(_DOVE, "AXValue"), _id(AS, el) == "open-panel"
    cartella, spento = _dove_sta(numero, mostra) or mostra and _dai_file(AS, elenchi, mostra), _CONFERMA in pezzi and mac._attributo(AS, pezzi[_CONFERMA], "AXEnabled") in (False, 0)
    messa = _MESSE.get(numero, ("", "", ""))
    nome = dice(_NOME, "AXValue") if not apre else messa[2] if messa[0] == mostra and not spento else ""   # aprendo: il file scelto da Jack, se lo e' ancora
    return {"h": numero, "campo": {"numero": numero, "apre": apre}, "z": (0, 0, 0, 0), "nome": nome, "cartella": cartella,
            "detta": file_pc.bella(Path(cartella)) if cartella else mostra, "ok": dice(_CONFERMA, "AXTitle"), "no": dice(_LASCIA, "AXTitle"), "apre": apre, "salva": not apre, "domanda": False,
            "premi": pezzi.get(_CONFERMA), "spento": spento, "casella": pezzi.get(_NOME), "elenchi": elenchi}


def guarda(numero: int) -> dict | None:
    q = _la_finestra(numero)
    return _com_e(q[0], q[2], numero) if q and _id(q[0], q[2]) in _PANNELLI else None


def sotto(numero: int) -> dict | None:
    """Il pannello coperto da «Il file esiste gia': sostituirlo?», che e' un foglio sopra di lui."""
    q = _la_finestra(numero)
    el = mac._attributo(q[0], q[2], "AXParent") if q and _ruolo(q[0], q[2]) == "AXSheet" else None
    if el is None or _id(q[0], el) not in _PANNELLI or _id(q[0], q[2]) == _VAI:
        return None
    f = _del_sistema(q[0], el)
    return _com_e(q[0], el, f["numero"]) if f else None


def ancora_li(numero: int) -> bool:
    return any(w["numero"] == numero for w in mac.finestre())


def col_cursore(numero: int) -> dict | None:
    """Il campo del nome, se e' li' che si sta per scrivere. Aprendo un file un campo non c'e': scrivere vuol dire dire quale, se non si e' nella ricerca."""
    d = guarda(numero)
    if not d:
        return None
    AS = mac._ax()
    if d["casella"] is not None:
        return d["campo"] if mac._attributo(AS, d["casella"], "AXFocused") else None
    adesso = mac._attributo(AS, mac._app_davanti(AS)[0], "AXFocusedUIElement")
    return None if adesso is not None and _ruolo(AS, adesso) in ("AXTextField", "AXTextArea", "AXComboBox") else d["campo"]


def _aspetta(vero, secondi: float):
    """Quello che risponde «vero», appena c'e'; quello che c'e' alla fine, se il tempo passa."""
    fine = time.monotonic() + secondi
    while not (r := vero()) and time.monotonic() < fine:
        time.sleep(0.04)
    return r


def metti(campo: dict, testo: str) -> bool:
    """La cartella col foglio «vai», il nome nel suo campo; aprendo, il file tutto intero col foglio."""
    from . import file_pc, finestra_file
    q, numero, testo = _la_finestra(campo["numero"]), campo["numero"], testo.strip()
    if not q or _id(q[0], q[2]) not in _PANNELLI:
        return False
    AS, app, el = q
    if campo["apre"]:
        intero = os.path.isabs(testo)   # un nome da solo il foglio lo cerca nella cartella che si vede
        try:
            if intero:
                os.stat(testo)
        except FileNotFoundError:
            raise finestra_file.Errore(f"«{Path(testo).name}» in {file_pc.bella(Path(testo).parent)} non c'e'. Cercalo con pc_file_leggi.") from None
        except OSError:   # in quella cartella il Mac non lascia guardare: il pannello si'
            pass
        andata = _vai(AS, app, el, numero, testo)
        if andata is None and not intero:
            raise finestra_file.Errore(f"«{testo}» nella cartella che si vede non c'e': scrivi anche dove sta («Documenti/Fatture/gennaio.pdf»), e se non lo sai cercalo con pc_file_leggi.")
        if not andata:
            return False
        if not _aspetta(lambda: _com_e(AS, el, numero)["spento"] is False, 1.5):
            raise finestra_file.Errore(f"«{Path(testo).name}» c'e', ma questa finestra non lo lascia scegliere: di solito e' un tipo di file che questo programma non apre.")
        return True
    cartella, barra, nome = testo.rpartition("/")
    if barra and not _vai(AS, app, el, numero, cartella or "/"):
        return False
    casella = _pezzi(AS, el)[0].get(_NOME)
    if casella is None:
        return False
    AS.AXUIElementSetAttributeValue(casella, "AXValue", nome)
    return bool(_aspetta(lambda: str(mac._attributo(AS, casella, "AXValue") or "") in (nome, Path(nome).stem), 1.0))   # l'estensione il Mac puo' nasconderla


def _foglio(AS, app):
    """Il foglio «vai alla cartella», se e' davanti."""
    el = mac._attributo(AS, app, "AXFocusedWindow")
    return el if _id(AS, el) == _VAI else None


def _dentro(AS, el, chi: str):
    return next((f for f in list(mac._attributo(AS, el, "AXChildren") or [])[:40] if _id(AS, f) == chi), None)


def _vai(AS, app, el, numero: int, percorso: str) -> bool | None:
    """Porta il pannello in quella cartella, o su quel file. False = il foglio non e' venuto; None = quel posto non c'e'."""
    from . import mano
    prima = (mac.finestre() or [{}])[0]
    if prima.get("numero") != numero or not mac.attivo(prima["pid"]):
        return False
    mac.premi(["command", "shift", "g"])
    mano.mio()

    def scritto() -> bool:   # appena nato, il foglio a volte non da' ancora retta
        strada = _dentro(AS, foglio, _STRADA) if (foglio := _foglio(AS, app)) is not None else None
        if strada is None:
            return False
        AS.AXUIElementSetAttributeValue(strada, "AXValue", percorso)
        return str(mac._attributo(AS, strada, "AXValue") or "") == percorso
    esito = False
    # L'Invio va a chi sta davanti: l'utente puo' essere passato a un altro programma.
    if _aspetta(lambda: _foglio(AS, app), 3.0) is not None and _aspetta(scritto, 1.0) and (mac.finestre() or [{}])[0].get("pid") == prima["pid"]:
        era = _com_e(AS, el, numero)["cartella"] if not os.path.isabs(percorso) else ""
        mac.premi(["return"])
        mano.mio()
        if _aspetta(lambda: _foglio(AS, app) is None, 3.0):
            _aspetta(lambda: (mac.finestre() or [{}])[0].get("numero") == numero, 1.5)   # finche' si vede ancora svanire i tasti vanno a lui: l'Invio che conferma si perdeva
            _ricorda(AS, el, numero, percorso if os.path.isabs(percorso) or not era else f"{era}/{percorso}")
            return True
        esito = None
    _via_il_foglio(AS, app)
    return esito


def _ricorda(AS, el, numero: int, percorso: str) -> None:
    dove, (cartella, file) = _pezzi(AS, el)[0].get(_DOVE), (percorso, "") if os.path.isdir(percorso) else os.path.split(percorso)

    def detta() -> str:
        return str(mac._attributo(AS, dove, "AXValue") or "").strip() if dove is not None else ""
    _aspetta(lambda: detta() in (os.path.basename(cartella), _come_la_chiama(cartella)), 0.6)   # il menu «Dove» cambia un attimo dopo
    for d in (_MESSE, _PER_NOME):
        if len(d) > 50:
            d.clear()
    _MESSE[numero] = (detta(), cartella if os.path.isabs(cartella) else "", file)
    if os.path.isabs(cartella):
        _PER_NOME[detta()] = cartella


def _come_la_chiama(cartella: str) -> str:
    """Il nome che le da' il Mac nella sua lingua: «Documents» si legge «Documenti»."""
    try:
        from Foundation import NSFileManager
        return str(NSFileManager.defaultManager().displayNameAtPath_(cartella))
    except Exception:  # noqa: BLE001
        return ""


def _via_il_foglio(AS, app) -> None:
    """Quel posto non c'e', e il foglio resta li' a dirlo. Il suo pulsante la prima volta cancella quello che c'e' scritto, la seconda lo chiude."""
    from . import mano
    for _ in range(2):
        foglio = _foglio(AS, app)
        chiudi = _dentro(AS, foglio, _CHIUDI) if foglio is not None else None
        if chiudi is None:
            break
        AS.AXUIElementPerformAction(chiudi, "AXPress")
        if _aspetta(lambda: _foglio(AS, app) is None, 0.6):
            return
    if _foglio(AS, app) is not None:
        mac.premi(["escape"])
        mano.mio()
        _aspetta(lambda: _foglio(AS, app) is None, 1.0)


def _premi(AS, el) -> bool:
    """Una volta sola. True = e' partita, o non si sa: di sicuro non si rifa'."""
    return AS.AXUIElementPerformAction(el, "AXPress") not in _NON_PARTITA


def ripremi(d: dict) -> bool:
    """Il pulsante che conferma, da dentro, una volta. True = la finestra si e' chiusa, o sopra c'e' una domanda."""
    if d.get("premi") is None or d["spento"] or (mac.finestre() or [{}])[0].get("numero") != d["h"] or not _premi(mac._ax(), d["premi"]):
        return False
    return bool(_aspetta(lambda: (mac.finestre() or [{}])[0].get("numero") != d["h"], 3.0))


def _uguali(testo: str) -> str:
    return unicodedata.normalize("NFC", testo)   # nei nomi dei file il Mac scrive «é» in due pezzi


def rispondi_si(numero: int, file: Path) -> bool:
    """«Sostituire?» si': il pulsante che non e' ne' «Annulla» ne' «No», e solo se la domanda parla proprio di quel file."""
    from . import finestra_file
    q = _la_finestra(numero)
    if not q:
        return False
    AS, _app, el = q
    dentro = [(f, mac._tutti(AS, f, ("AXRole", "AXTitle", "AXValue"))) for f in list(mac._attributo(AS, el, "AXChildren") or [])[:40]]
    detto = " ".join(str(c["AXValue"] or "") for _f, c in dentro if c["AXRole"] == "AXStaticText")
    pulsanti = [(f, str(c["AXTitle"] or "")) for f, c in dentro if c["AXRole"] == "AXButton" and str(c["AXTitle"] or "").strip()]
    avanti = [f for f, n in pulsanti if not finestra_file.INDIETRO.match(n) and not finestra_file.NO.match(n)]
    if _uguali(file.name) not in _uguali(detto) or len(pulsanti) != 2 or len(avanti) != 1 or not _premi(AS, avanti[0]):
        return False
    return bool(_aspetta(lambda: not ancora_li(numero), 2.0))


# ------------------------------------------------------------------ i messaggi («Seleziona prima un iscritto.», OK)

_SUO = "action-button-"   # i pulsanti dei messaggi che fa il Mac si chiamano cosi' in ogni lingua; quello che conferma e' il numero 1


def messaggio(numero: int) -> dict | None:
    """Un messaggio fatto dal Mac: scritte e i suoi pulsanti, nient'altro. {"testi", "pulsanti": [(nome, il pulsante, acceso)], il primo e' quello che conferma}; None = non lo e'."""
    q = _la_finestra(numero)
    if not q:
        return None
    AS, _app, el = q
    testi, pulsanti = [], []
    for f in list(mac._attributo(AS, el, "AXChildren") or [])[:20]:
        c = mac._tutti(AS, f, ("AXRole", "AXIdentifier", "AXTitle", "AXValue", "AXEnabled"))
        if c["AXRole"] == "AXButton" and str(c["AXIdentifier"] or "").startswith(_SUO):
            pulsanti.append((str(c["AXIdentifier"]), " ".join(str(c["AXTitle"] or "").split()), f, c["AXEnabled"] not in (False, 0)))
        elif c["AXRole"] == "AXStaticText":
            testi.append(" ".join(str(c["AXValue"] or "").split()))
        elif c["AXRole"] != "AXImage":
            return None
    return {"testi": [t for t in testi if t], "pulsanti": [p[1:] for p in sorted(pulsanti, key=lambda p: p[0])]} if pulsanti else None


def nel_messaggio(numero: int, nome: str):
    """Il pulsante con quel nome in un messaggio, se si puo' premere. None = no, o non e' un messaggio fatto dal Mac: una finestra del programma con un solo «Chiudi» puo' essere la scheda
    che l'utente voleva vedere."""
    suoi = [el for n, el, acceso in (messaggio(numero) or {}).get("pulsanti", ()) if acceso and n and _uguali(n).casefold() == _uguali(" ".join(str(nome or "").split())).casefold()]
    return suoi[0] if len(suoi) == 1 else None


def premi_nel_messaggio(numero: int, nome: str) -> bool:
    """Da dentro, una volta: un messaggio del Mac si chiude con qualunque suo pulsante. True = premuto; se e' ancora li' lo dice l'elenco che si rilegge dopo."""
    el = nel_messaggio(numero, nome)
    if el is None or not _premi(mac._ax(), el):
        return False
    _aspetta(lambda: not ancora_li(numero), 2.0)
    return True


def avviso() -> dict | None:
    """Davanti c'e' un messaggio: quello che si battesse adesso andrebbe a lui (vedi elementi.avviso_col_cursore)."""
    numero = (mac.finestre() or [{}])[0].get("numero") or 0
    if not (m := messaggio(numero)):
        return None
    nome, el, _acceso = m["pulsanti"][0]
    a, b, c, d = _zona(mac._ax(), el) or (0, 0, 0, 0)
    return {"testi": m["testi"], "pulsanti": [p[0] for p in m["pulsanti"]], "campi": [], "su": nome, "x": round((a + c) / 2), "y": round((b + d) / 2), "dentro": False,
            "premi": lambda: premi_nel_messaggio(numero, nome)}


def segna(AS, el, elementi: list[dict]) -> dict | None:
    """Nell'elenco appena letto: qual e' il campo del nome (aprendo un file se ne aggiunge uno, che non c'e'), e i file, che per il Mac sono caselle di testo. Ritorna il pannello."""
    if _id(AS, el) not in _PANNELLI or not (f := _del_sistema(AS, el)):
        return None
    d = _com_e(AS, el, f["numero"])
    zone, casella = [z for x in d.pop("elenchi") if (z := _zona(AS, x))], d.pop("casella")
    del d["premi"]
    sua = _zona(AS, casella) if casella is not None else None
    for e in elementi:
        if e["t"] != "Edit" or e.get("data"):
            continue
        if sua and abs(e["z"][0] - sua[0]) < 3 and abs(e["z"][1] - sua[1]) < 3:
            e["nome_file"] = d["campo"]
        elif not e["n"] and e["v"] and any(a <= e["x"] <= c and b <= e["y"] <= g for a, b, c, g in zone):
            e.update(t="ListItem", n=e["v"], v="")
            e.pop("l", None)
    if d["apre"]:
        x, y = round(f["x"] + f["w"] / 2), round(f["y"] + 14)
        elementi.insert(0, {"n": "Nome file", "t": "Edit", "x": x, "y": y, "z": (x - 60, y - 8, x + 60, y + 8), "p": False, "v": d["nome"], "c": False, "s": "", "l": True, "nome_file": d["campo"]})
    return d
