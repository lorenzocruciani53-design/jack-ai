"""Cambia una parola dappertutto nel testo che l'utente ha aperto davanti, e se lo vuole lo salva (25/12/2026).

«Nel blocco note ho aperto la lista degli invitati: metti Russo al posto di Rossi dappertutto e salva»: un'AI vera ha risposto «Ho sostituito» senza toccare niente. Coi tasti avrebbe
dovuto aprire «Sostituisci» del Blocco note, che cambia anche «Rossini» in «Russoni». Qui il testo si prende tutto insieme, le parole le cambia cambia_parole.py come dentro a un file
(intere, con le loro maiuscole), si rimette in un colpo solo e si rilegge: un ctrl+z riporta tutto com'era.

Vale dove si scrive testo semplice: il Blocco note e chi gli somiglia, su Windows, Mac e Linux. In Word, in WordPad e nelle pagine web il testo ha un aspetto (grassetti, colori) che cosi' si
perderebbe: li' non si tocca niente, e si dice come si fa col programma. Gira sul PC, da pc_schermo.scrivi_testo («al_posto_di»)."""
from __future__ import annotations

import os
import re
import time
import uuid

from . import cambia_parole, mano, pc_guardia, posto, tastiera
from .strato import mac

WINDOWS = os.name == "nt"
MASSIMO = 400_000   # lettere: oltre, il programma ci mette troppo a rimetterle
# I riquadri dei programmi che scrivono solo testo: si leggono chiedendolo a loro, senza passare dagli appunti.
_SEMPLICE = re.compile(r"(?i)^(?:Edit|RichEditD2DPT|TMemo|ThunderRT\d*TextBox|WindowsForms\d+\.EDIT\..*)$")
_NON_SEMPLICE = re.compile(r"(?i)\b(?:word|wordpad|writer|libreoffice|openoffice|pages|onlyoffice|wps|abiword|excel|calc|numbers|powerpoint|impress|keynote|outlook|chrome|chromium|edge|firefox|safari|opera|brave|vivaldi)\b")
_SOLO_TESTO = re.compile(r"(?i)\b(?:text ?editor|editor di testo|gedit|kate|kwrite|mousepad|xed|pluma|featherpad|leafpad|l3afpad|geany|notepad\w*|blocco note|sublime text|textedit|cotedit\w*|bbedit|gnome-text-editor|scite|xpad|scribes|medit|jedit)\b")
_NIENTE = "Non ho cambiato niente. "


def solo_testo(finestra: int) -> bool:
    """Il Blocco note e chi gli somiglia: li' ogni foglio e' solo testo, e con ctrl+n se ne ha uno bianco."""
    return any(_SOLO_TESTO.search(x) for x in pc_guardia.finestra(finestra))


def _col_programma() -> str:
    come = "cmd+alt+f" if mac.SU_MAC else "ctrl+h"
    return (f"Si fa col suo «Trova e sostituisci»: pc_premi_tasti {come}, la parola di prima nel primo campo e quella nuova nel secondo, spunta «Solo parole intere» se c'e', poi «Sostituisci tutto», "
            "e guarda quante ne ha cambiate.")


def _all_inizio(pg) -> None:
    """Il cursore in cima al testo, e niente piu' di scelto. Sul Mac «Inizio» scorre soltanto: e' cmd+freccia su."""
    _premi(pg, "ctrl", "up" if mac.SU_MAC else "home")


def _premi(pg, *tasti) -> None:
    """Li preme Jack, e lo dice subito: se no un attimo dopo li prende per una mossa dell'utente, si ferma ad aspettarlo e trova «cambiato» il testo che ha cambiato lui (25/12/2026,
    sul Blocco note e su TextEdit veri: il testo cambiato, mai salvato, e «non ho toccato niente»)."""
    tastiera.insieme(pg, *tasti)
    mano.mio()


def _da_qui() -> None:
    """Il testo l'ha cambiato Jack: d'ora in poi la finestra «com'era» e' questa."""
    try:
        posto.letto(posto._rileggi())
    except Exception:  # noqa: BLE001 - non si lascia leggere: basta sapere che finestra e'
        posto.illeggibile()


def _liscio(t) -> str:
    return re.sub(r"\r\n|\r|\x0b|\u2028|\u2029", "\n", str(t or ""))


# ------------------------------------------------------------------ Windows: il riquadro del testo

def _u():
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
    u.GetWindowLongW.argtypes, u.GetClassNameW.argtypes = [wintypes.HWND, ctypes.c_int], [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.IsWindowVisible.argtypes = u.IsWindowEnabled.argtypes = [wintypes.HWND]
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.GetWindowThreadProcessId.argtypes, u.GetWindowThreadProcessId.restype = [wintypes.HWND, ctypes.c_void_p], wintypes.DWORD
    return u


def _col_cursore(u, finestra: int) -> int:
    import ctypes
    from ctypes import wintypes

    class Dove(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("flags", wintypes.DWORD), *((n, wintypes.HWND) for n in ("attiva", "campo", "cattura", "menu", "sposta", "cursore")), ("zona", wintypes.RECT)]
    d = Dove(cb=ctypes.sizeof(Dove))
    return int(d.campo or 0) if u.GetGUIThreadInfo(u.GetWindowThreadProcessId(wintypes.HWND(finestra), None), ctypes.byref(d)) else 0


def _riquadro(finestra: int) -> dict | None:
    """Il riquadro di testo semplice a piu' righe di quella finestra: quello col cursore, se no il piu' grande. None = non ce n'e'."""
    if not WINDOWS or mac.altrove() or not finestra:
        return None
    import ctypes
    from ctypes import wintypes
    u, trovati = _u(), []

    def guarda(h, _l):
        classe = ctypes.create_unicode_buffer(160)
        u.GetClassNameW(h, classe, 160)
        if _SEMPLICE.match(classe.value) and u.IsWindowVisible(h) and u.IsWindowEnabled(h):
            stile, z = u.GetWindowLongW(h, -16), wintypes.RECT()
            u.GetWindowRect(h, ctypes.byref(z))
            piu_righe = bool(stile & 0x4) or classe.value.lower() == "richeditd2dpt"
            if piu_righe and not stile & 0x800 and z.right > z.left and z.bottom > z.top:   # 0x800: si legge soltanto
                trovati.append({"h": int(h), "classe": classe.value, "z": (z.left, z.top, z.right, z.bottom)})
        return True
    u.EnumChildWindows(wintypes.HWND(finestra), ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(guarda), 0)
    if not trovati:
        return None
    qui = _col_cursore(u, finestra)
    quale = next((t for t in trovati if t["h"] == qui), None) or max(trovati, key=lambda t: (t["z"][2] - t["z"][0]) * (t["z"][3] - t["z"][1]))
    return {**quale, "cursore": quale["h"] == qui}


def _testo_di(h: int) -> str | None:
    """Tutto quello che c'e' scritto in quel riquadro, chiesto a lui."""
    import ctypes
    from ctypes import wintypes
    u, esito = _u(), ctypes.c_size_t()
    if not u.SendMessageTimeoutW(wintypes.HWND(h), 0x000E, 0, 0, 2, 3000, ctypes.byref(esito)):   # quante lettere sono
        return None
    quante = int(esito.value)
    if quante > MASSIMO * 2:
        return None
    posti = quante * 2 + 64   # certi riquadri contano un «a capo» per una lettera e ne danno due: un testo preso a meta' farebbe perdere il resto
    testo = ctypes.create_unicode_buffer(posti)
    if not u.SendMessageTimeoutW(wintypes.HWND(h), 0x000D, posti, ctypes.cast(testo, ctypes.c_void_p).value, 2, 5000, ctypes.byref(esito)) or int(esito.value) >= posti - 2:
        return None
    return testo.value


# ------------------------------------------------------------------ gli altri: seleziona tutto e copia

def _appunti() -> str | None:
    return mac.leggi_appunti() if mac.altrove() else tastiera.leggi_appunti()


def _ha_un_aspetto() -> bool:
    """Quello appena copiato porta con se' grassetti e colori?"""
    if mac.SU_MAC:
        codice, uscita, _e = mac._comando(["osascript", "-e", "clipboard info"], secondi=5)
        return codice != 0 or bool(re.search(r"RTF|HTML", uscita or ""))
    return False if mac.altrove() else tastiera.con_aspetto()


def _copia_tutto(pg) -> str | None:
    from . import pc_schermo as S
    segno = f"jack-{uuid.uuid4().hex}"
    S._negli_appunti(segno)   # se la copia non arriva si trova ancora questo, e non quello che aveva copiato l'utente
    _premi(pg, "ctrl", "a")
    S._tutto_scelto()
    time.sleep(0.08)
    _premi(pg, "ctrl", "c")
    fine = time.monotonic() + 1.6
    while time.monotonic() < fine:
        time.sleep(0.06)
        if (t := _appunti()) is not None and t != segno:
            return t
    return None


def _nel_testo(titolo: str) -> bool:
    """Il cursore e' in un riquadro dove si scrive? In una tabella ctrl+a e ctrl+v cambierebbero le righe."""
    try:
        tipo = str((pc_guardia.puntato() or [{}])[0].get("t") or "")
    except Exception:  # noqa: BLE001 - non si lascia guardare: lo dice il nome del programma
        tipo = ""
    return tipo in ("Edit", "Document") or not tipo and bool(_SOLO_TESTO.search(titolo))


_DA_SALVARE = re.compile(r"(?i)^\s*[*•●]|[*•●]\s*(?:$|[-–—])|[-–—]\s*(?:modificat\w|edited|bearbeitet|modifi[ée]e?|editad\w)\b")   # come lo dicono i programmi nel titolo


def _salva(pg, finestra: int, a: dict) -> str:
    from . import pc_schermo as S
    era = S.finestra_davanti()
    posto.pronto(tastiera=True)
    pc_guardia.tasti(finestra, ["ctrl", "s"], a)
    from . import elementi
    testo = elementi.testo_col_cursore() if tastiera.puo_sfuggire(pg, ("ctrl", "s")) else None
    _premi(pg, "ctrl", "s")
    time.sleep(0.2)
    S._lettera_al_posto(pg, ("ctrl", "s"), testo)
    fine = time.monotonic() + 2.5
    while time.monotonic() < fine:
        time.sleep(0.12)
        ora = S.finestra_davanti()
        if finestra and posto._davanti() != finestra or not finestra and ora != era and not _DA_SALVARE.search(era):
            return f" Premuto ctrl+s per salvare: davanti e' comparsa «{ora[:70]}», il lavoro non e' ancora finito."
        if _DA_SALVARE.search(era) and not _DA_SALVARE.search(ora):
            return " SALVATO: accanto al nome il segno di «da salvare» non c'e' piu'."
    return " Ho premuto ctrl+s, ma accanto al nome c'e' ancora il segno di «da salvare»: guarda qui sotto." if _DA_SALVARE.search(era) else " Premuto ctrl+s per salvarlo."


# ------------------------------------------------------------------ il lavoro

def _righe(prima: str, dopo: str) -> str:
    """Le righe cambiate, com'erano e come sono: bastano le prime."""
    a, b = prima.split("\n"), dopo.split("\n")
    cambiate = [(x.strip(), y.strip()) for x, y in zip(a, b) if x != y] if len(a) == len(b) else []
    corta = lambda t: t if len(t) <= 90 else t[:89].rstrip() + "…"  # noqa: E731
    return "; ".join(f"«{corta(x)}» → «{corta(y)}»" for x, y in cambiate[:4]) + (f"; e altre {len(cambiate) - 4} righe" if len(cambiate) > 4 else "")


def cambia(a: dict) -> str:
    """«al_posto_di»: la parola o la frase di adesso; «testo»: quella nuova (vuota = si toglie); «finestra»: il titolo, se non e' gia' davanti; «salva»: alla fine salva."""
    from . import pc_schermo as S
    cerca, nuovo = (" ".join(str("" if a.get(k) is None else a[k]).split()).strip("«»“”\"") for k in ("al_posto_di", "testo"))
    if not cerca or a.get("testo") is None:   # senza la parola nuova quella vecchia sparirebbe da tutto il testo: si toglie solo se «testo» c'e', ed e' vuoto
        raise S.ErroreSchermo("Di' in «al_posto_di» la parola da cambiare, e in «testo» quella nuova.")
    if a.get("finestra"):
        detto = S.finestre({"porta_davanti": str(a["finestra"]).lstrip("*•» ").strip()})
        if not detto.startswith("Ora e' davanti"):
            return "NON CAMBIATO. " + detto
    pg = S._pg()
    posto.pronto(tastiera=True)
    finestra, titolo = posto._davanti(), S.finestra_davanti()
    S._si_lascia_usare(finestra)
    riquadro = _riquadro(finestra)
    if not riquadro and (_NON_SEMPLICE.search(titolo) or mac.altrove() and not mac.SU_MAC and not _SOLO_TESTO.search(titolo)):
        raise S.ErroreSchermo(f"{_NIENTE}In «{titolo[:70]}» il testo puo' avere grassetti e colori, e rimettendolo tutto si perderebbero. {_col_programma()}")
    pc_guardia.scrivi(finestra, nuovo or cerca, {**a, "sostituisci": True, "invio": False})   # non nel terminale, non in una password
    com_erano = None
    if riquadro:
        if not riquadro["cursore"]:
            x0, y0, x1, y1 = riquadro["z"]
            pg.click((x0 + x1) // 2, (y0 + y1) // 2)
            mano.mio()
        prima = _testo_di(riquadro["h"])
    elif not _nel_testo(titolo):
        raise S.ErroreSchermo(f"{_NIENTE}In «{titolo[:70]}» il cursore non e' in un testo: clicca prima dentro al testo con pc_clicca_elemento, poi ripeti uguale.")
    else:
        com_erano = {"testo": _appunti()}
        prima = _copia_tutto(pg)
        if prima is not None and _ha_un_aspetto():
            _lascia(pg, com_erano)
            raise S.ErroreSchermo(f"{_NIENTE}In «{titolo[:70]}» il testo ha un suo aspetto (grassetti, colori), e rimettendolo tutto si perderebbe. {_col_programma()}")
    if prima is None:
        _lascia(pg, com_erano)
        raise S.ErroreSchermo(f"{_NIENTE}Il testo di «{titolo[:70]}» non riesco a prenderlo tutto insieme. {_col_programma()}")
    prima = _liscio(prima)
    try:
        if len(prima) > MASSIMO:
            raise cambia_parole.Errore("e' troppo lungo da rimettere in un colpo solo. " + _col_programma())
        dati, quante, _esempi = cambia_parole.cambia(prima.encode("utf-8"), "testo aperto.txt", cerca, nuovo)
    except cambia_parole.GiaCosi:
        _lascia(pg, com_erano)
        return f"Era gia' cosi': in «{titolo[:70]}» «{cerca[:60]}» non c'e', e «{nuovo[:60]}» si'. Non ho cambiato niente." + S._dopo(1.0)
    except cambia_parole.Errore as exc:
        _lascia(pg, com_erano)
        perche = str(exc)
        if perche.startswith("NON C'E'"):
            vicino = perche.partition("\n")[2].strip()
            perche = (f"in «{titolo[:70]}» «{cerca[:60]}» non c'e' scritto da nessuna parte" + (f", e «{nuovo[:60]}» c'e' gia'" if nuovo and re.search(rf"(?<!\w){re.escape(nuovo)}(?!\w)", prima) else "")
                      + "." + (f" Le righe che gli somigliano:\n{vicino[:300]}" if vicino else ""))
        raise S.ErroreSchermo(_NIENTE + perche[:1].upper() + perche[1:]) from exc
    dopo = _liscio(dati.decode("utf-8-sig"))
    mano.aspetta()
    posto.pronto(tastiera=True)
    _premi(pg, "ctrl", "a")
    S._tutto_scelto()
    appunti = S._incolla(pg, dopo)
    mano.mio()
    ora, fine = None, time.monotonic() + (2.0 if len(dopo) < 20_000 else 8.0)
    while time.monotonic() < fine:   # il programma ci mette un attimo a prenderlo
        time.sleep(0.12)
        ora = _testo_di(riquadro["h"]) if riquadro else _copia_tutto(pg)
        if ora is not None and _liscio(ora).rstrip("\n") == dopo.rstrip("\n"):
            break
    tastiera.rimetti(appunti)
    if ora is None or _liscio(ora).rstrip("\n") != dopo.rstrip("\n"):
        cambiato = ora is not None and _liscio(ora).rstrip("\n") != prima.rstrip("\n")
        if cambiato:   # ne e' entrato solo un pezzo: si torna indietro
            _premi(pg, "ctrl", "z")
        _lascia(pg, com_erano)
        perche = "Il testo nuovo non e' entrato giusto, e ho premuto ctrl+z per rimettere quello di prima" if cambiato else "Il programma non ha preso il testo nuovo"
        raise S.ErroreSchermo(f"{perche}: guarda con pc_elementi che cosa c'e' scritto adesso. {_col_programma()}")
    _all_inizio(pg)   # tutto il testo e' ancora scelto: un tasto premuto dopo lo cancellerebbe
    _lascia(pg, com_erano, scelto=False)
    detto = (f"CAMBIATO e riletto in «{titolo.lstrip('*')[:70]}»: «{cerca[:60]}» " + (f"adesso e' «{nuovo[:60]}»" if nuovo else "tolto") + f", {'una volta' if quante == 1 else f'{quante} volte'}: "
             + _righe(prima, dopo) + ". Solo la parola intera: il resto e' com'era. ctrl+z riporta tutto a prima.")
    if altre := list(dict.fromkeys(cambia_parole.rimaste(dati, "testo aperto.txt", cerca, nuovo)))[:5]:
        detto += f" C'e' ancora {', '.join(f'«{x[:60]}»' for x in altre)}, scritto in un altro modo, e non l'ho toccato: se va cambiato anche quello, ripeti con «al_posto_di» scritto cosi'; se no dillo all'utente."
    if not a.get("salva"):
        return detto + " Non l'ho salvato: se l'utente lo vuole, pc_premi_tasti ctrl+s." + S._dopo(1.0)
    _da_qui()
    try:
        return detto + _salva(pg, finestra, a) + S._dopo(1.0)
    except mano.Cambiato as exc:   # l'utente ha preso il PC proprio adesso: il testo pero' e' gia' cambiato, e «non ho toccato niente» sarebbe una bugia
        return detto + " NON ancora salvato: " + str(exc).removeprefix("Non ho toccato niente: ")


def _lascia(pg, com_erano: dict | None, scelto: bool = True) -> None:
    """Toglie la selezione e rimette negli appunti quello che aveva copiato l'utente."""
    if not com_erano:
        return
    if scelto:
        _all_inizio(pg)
    if vecchio := com_erano.get("testo"):
        try:
            mac.scrivi_appunti(vecchio) if mac.altrove() else tastiera.negli_appunti(vecchio)
        except Exception:  # noqa: BLE001 - gli appunti occupati non sono un motivo per dire che il lavoro non e' venuto
            pass
