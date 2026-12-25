"""Usare un programma SENZA prendere mouse e tastiera, anche se la sua finestra sta dietro: l'utente continua a lavorare.

Windows, il Mac e Linux permettono di premere un pulsante o riempire un campo «da dentro», come fanno i lettori per chi
non vede. Non tutti i programmi lo permettono: quando non si puo' lo si dice, e si passa al modo di sempre (mouse, con la
finestra davanti). Mai due tentativi della stessa pressione: se non si sa com'e' andata si rilegge la finestra.
Come si preme sul Mac e su Linux sta in senza_mouse_mac.py e senza_mouse_linux.py.

Gira sul PC dell'utente (azioni «schermo_finestra_leggi» e «schermo_finestra_usa», vedi pc_schermo)."""
from __future__ import annotations

import contextlib
import os
import re
import threading
import time

from . import campi_data, dove_app, elementi, elenchi_grandi, finestra_file, gesti_delicati, insieme, mano, occupati, pc_chiudi, pc_guardia, pc_pagina, posto, tabelle, turno_schermo
from .strato import mac

ASPETTA_PRESSIONE = 4.0   # secondi: certi programmi rispondono solo quando si chiude la finestrella che hanno aperto
PREPARA = 3.0             # secondi al massimo perche' la finestra prepari il suo elenco, la prima volta
RIPOSO = 3.0              # secondi da quando l'utente ha toccato il PC, se la finestra e' proprio quella che ha davanti
MASSIMO = 60
# Qui dentro il testo diventa un comando: si passa dai comandi veri, coi loro permessi.
_TERMINALI = re.compile(r"^(windowsterminal|cmd|powershell(_ise)?|pwsh|wt|conhost|regedit|mmc|bash|wsl|ubuntu)\.exe$")
# Chiedono password, permessi e conferme per tutto il computer: le usa l'utente.
_DI_SISTEMA = re.compile(r"(?i)^(?:securityagent|coreservicesuiagent|universalaccessauthwarn|usernotificationcenter|loginwindow|keychain access|accesso portachiavi|passwords?|gcr-prompter|"
                         r"(?:org\.gnome\.)?seahorse[\w.]*|(?:ca\.desrt\.)?dconf-editor|[\w.-]{0,40}polkit[\w.-]{0,60}|(?:org\.kde\.)?(?:kwallet|ksecretd|kdesu)[\w.-]{0,30})$")
# Su Linux e' lui che chiede all'utente se un programma puo' usare mouse e tastiera, o guardare lo schermo: Jack il permesso non se lo da' da solo. Mostra anche «Apri» e «Salva con nome».
_PORTALE = re.compile(r"(?i)^(?:org\.freedesktop\.impl\.portal\.|xdg-desktop-portal)[\w.-]{0,60}$")
# Cosa ha letto ogni chat, finestra per finestra: i numeri valgono per l'ultimo elenco di quella.
_LETTI: dict[tuple[str, int], tuple[tuple, list[dict]]] = {}
_CHIAVE = threading.Lock()


class Errore(Exception):
    """Non si puo' fare cosi': il messaggio e' per Jack."""


class _Muta(Errore):
    """Sopra alla finestra c'e' una domanda, e da qui non si legge."""


# ------------------------------------------------------------------ Windows (separato per le prove)

def _finestre() -> list[dict]:
    return pc_chiudi._finestre()


def _ridotta(hwnd: int) -> bool:
    if mac.altrove():
        return any(w["numero"] == hwnd and (w.get("ridotta") or w.get("altrove")) for w in mac.finestre(ridotte=True))
    import ctypes
    from ctypes import wintypes
    return bool(ctypes.windll.user32.IsIconic(wintypes.HWND(hwnd)))


def _fermo_da() -> float:
    """Da quanti secondi l'utente non tocca mouse e tastiera."""
    if mac.altrove():
        return 1e9 if (fermo := mac.fermo_da()) is None else fermo
    import ctypes
    from ctypes import wintypes

    class Ultimo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]
    u = Ultimo(ctypes.sizeof(Ultimo), 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(u))
    return ((ctypes.windll.kernel32.GetTickCount() - u.dwTime) & 0xFFFFFFFF) / 1000


CAMBIATA = "Non ho toccato niente: intanto l'elenco e' cambiato e quella riga non c'e' piu'. Rileggi la finestra con pc_finestra_leggi."


def _la_riga(hwnd: int, scelta: dict, voci: list[dict]) -> dict:
    """La riga letta, cercata di nuovo per quello che c'e' scritto: il suo posto intanto puo' averlo preso un'altra."""
    ora = [e for e in elementi._interroga(finestra=hwnd)["elementi"] if e["t"] == scelta["t"] and e["n"] == scelta["n"]]
    stesse = elementi._la_stessa_riga(scelta, ora, voci)
    if not stesse:
        raise Errore(CAMBIATA)
    return min(stesse, key=lambda e: abs(e["x"] - scelta["x"]) + abs(e["y"] - scelta["y"]))


def _ritrova(hwnd: int, e: dict, zona: tuple):
    """(le costanti di Windows, l'elemento letto prima): lo stesso tipo, lo stesso nome e lo stesso posto nella finestra."""
    U, auto, _u = elementi._uia()
    tipo = auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{e.get('tipo_vero', e['t'])}ControlTypeId"))
    nome = auto.CreatePropertyCondition(U.UIA_NamePropertyId, e.get("vero", e["n"]))
    trovati = elenchi_grandi.tutti(U, auto, hwnd, auto.CreateAndCondition(tipo, nome))
    ora = posto._zona(hwnd) or zona
    candidati = []
    for i, x in enumerate(trovati[:200]):
        r = x.CurrentBoundingRectangle
        lontano = (abs((r.left + r.right) // 2 - ora[0] - (e["x"] - zona[0])) + abs((r.top + r.bottom) // 2 - ora[1] - (e["y"] - zona[1])))
        candidati.append((lontano, i, x))
    if not candidati:
        raise Errore("Quel comando non c'e' piu': rileggi la finestra con pc_finestra_leggi.")
    candidati.sort(key=lambda c: c[:2])
    if len(candidati) > 1 and candidati[0][0] > 60:  # piu' uguali e nessuno al posto di prima: non si sceglie a caso
        raise Errore("La finestra e' cambiata: rileggila con pc_finestra_leggi.")
    return U, candidati[0][2]


def _scritto(hwnd: int, e: dict, zona: tuple) -> str | None:
    """Quello che c'e' adesso in quel campo, per intero e coi suoi «a capo»: nell'elenco sono spazi, e riscrivendolo da li' una nota di tre righe
    diventerebbe una riga sola. None = non si legge."""
    if mac.altrove():
        return mac.da_dentro().scritto(e)
    if occupati.occupato(hwnd):
        raise Errore(occupati.ASPETTA_LUI)
    U, x = _ritrova(hwnd, e, zona)
    p = x.GetCurrentPattern(U.UIA_ValuePatternId)
    return str(p.QueryInterface(U.IUIAutomationValuePattern).CurrentValue or "") if p else None


def _agisci(hwnd: int, e: dict, zona: tuple, testo: str | None) -> str:
    """Trova di nuovo l'elemento (stesso tipo, stesso nome, stesso posto nella finestra) e lo preme, o ci scrive. Ritorna cosa
    ha fatto. Tutto nello stesso filo: gli oggetti di Windows non si passano da un filo all'altro."""
    if e.get("data"):
        if testo is None:
            raise Errore(f"«{e['n'][:50]}» e' un campo data: dagli «testo» con la data (25/12/2026).")
        try:
            return campi_data.scrivi(e, testo)
        except ValueError as exc:
            raise Errore(str(exc)) from exc
    if mac.altrove():
        return mac.da_dentro().agisci(e, testo)
    if e.get("lungo"):
        try:
            scelta = testo is None and elenchi_grandi.scegli(e)
        except elenchi_grandi.Cambiato as exc:
            raise Errore(CAMBIATA) from exc
        if scelta:
            return f"Scelta la riga «{(e.get('riga') or e['n'])[:80]}»"
        raise Errore("Quella riga, senza il mouse, non si lascia scegliere: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento." if testo is None else
                     "In un elenco cosi' lungo, senza il mouse si puo' solo scegliere una riga.")
    if occupati.occupato(hwnd):
        if testo is None and occupati.col_messaggio(occupati.pulsante(hwnd, e, zona)):
            return "Premuto"
        raise Errore(occupati.ASPETTA_LUI)
    U, x = _ritrova(hwnd, e, zona)
    if not x.CurrentIsEnabled:
        raise Errore(f"«{e['n'][:50]}» adesso e' spento (grigio): non si puo' usare.")
    if occupati.dietro_a_una_domanda(int(x.CurrentNativeWindowHandle or 0) or (0 if e.get("su") else hwnd)):
        raise Errore(occupati.ASPETTA_LUI)

    def modo(numero: int, interfaccia):
        p = x.GetCurrentPattern(numero)
        return p.QueryInterface(interfaccia) if p else None
    if testo is not None:
        v = modo(U.UIA_ValuePatternId, U.IUIAutomationValuePattern)
        if v is None or v.CurrentIsReadOnly:
            raise Errore("In questo campo si scrive solo con la tastiera: porta davanti la finestra (pc_finestre) e usa pc_scrivi_testo.")
        v.SetValue(testo)
        time.sleep(0.2)
        if " ".join(str(v.CurrentValue or "").split()) != " ".join(testo.split()):
            raise Errore(f"Il campo non ha preso il testo (adesso contiene «{str(v.CurrentValue or '')[:80]}»): porta davanti la "
                         "finestra (pc_finestre) e usa pc_scrivi_testo con «sostituisci».")
        return "Scritto"
    if e["t"] == "Button" and occupati.col_messaggio(int(x.CurrentNativeWindowHandle or 0), solo_net=True):
        return "Premuto"
    p = modo(U.UIA_InvokePatternId, U.IUIAutomationInvokePattern)
    if p:
        p.Invoke()
        return "Premuto"
    p = modo(U.UIA_TogglePatternId, U.IUIAutomationTogglePattern)
    if p:
        p.Toggle()
        return {0: "Spento", 1: "Acceso"}.get(p.CurrentToggleState, "Cambiato")
    p = modo(U.UIA_SelectionItemPatternId, U.IUIAutomationSelectionItemPattern)
    if p:
        p.Select()
        return "Scelto"
    p = modo(U.UIA_ExpandCollapsePatternId, U.IUIAutomationExpandCollapsePattern)
    if p:
        if p.CurrentExpandCollapseState == 0:
            p.Expand()
            return "Aperto"
        p.Collapse()
        return "Richiuso"
    p = modo(U.UIA_LegacyIAccessiblePatternId, U.IUIAutomationLegacyIAccessiblePattern)
    if p and (p.CurrentDefaultAction or "").strip():
        p.DoDefaultAction()
        return "Premuto"
    raise Errore(f"«{e['n'][:50]}» si preme solo col mouse: porta davanti la finestra (pc_finestre) e usa pc_clicca_elemento.")


# ------------------------------------------------------------------ da usare

class _Davanti:
    """La finestra dell'utente ci resta: il messaggio, o il menu, aperto da quella che si usa da dietro le passa davanti e si prende la tastiera, e un suo «invio» lo confermerebbe (visto dal vero sul
    Mac e su Linux). Si rimette la sua, a meno che intanto non abbia cliccato da un'altra parte, o che il messaggio tenga ferma anche lei: succede con due finestre dello stesso programma."""

    def __init__(self, usata: int):
        self.da, self.volte, self.di_chi = time.monotonic(), 0, 0
        with contextlib.suppress(Exception):
            tutte = mac.finestre()
            if tutte[0]["numero"] != usata:
                self.sua, self.di_chi = tutte[0], next(w["pid"] for w in tutte if w["numero"] == usata)
                self.loro = {w["numero"] for w in tutte if w["pid"] == self.di_chi}

    def _ha_cliccato(self) -> bool:
        clic = mac.clic_da()
        if clic is None or clic > time.monotonic() - self.da:
            return False
        (x, y), f = mac.posizione(), self.sua
        return not (f["x"] <= x < f["x"] + f["w"] and f["y"] <= y < f["y"] + f["h"])

    def _rimetti(self) -> None:
        if not self.di_chi:
            return
        adesso = mac.finestre()[0]
        passata = adesso["numero"] != self.sua["numero"] and (adesso["pid"] == self.di_chi or adesso.get("di") in self.loro)
        della_stessa = self.sua["pid"] == self.di_chi
        if self._ha_cliccato() or self.volte == 3 or della_stessa and (adesso.get("di") or passata and mac.da_dentro().domanda(self.sua["numero"])):
            self.di_chi = 0
        elif passata or mac.SU_MAC and not della_stessa and mac._col_cursore() == self.di_chi:   # sul Mac a volte si prende solo i tasti
            self.volte += 1
            mac.metti_davanti(self.sua["numero"])

    def guarda(self, filo=None) -> None:
        """Per mezzo secondo, o finche' il comando non ha risposto: un pulsante che apre un messaggio risponde tardi. Quello che va storto qui non dice niente del comando."""
        for _ in range(int(ASPETTA_PRESSIONE / 0.05) if filo else 10):
            filo.join(0.05) if filo else time.sleep(0.05)
            with contextlib.suppress(Exception):
                self._rimetti()
            if filo and not filo.is_alive():
                break


def _padrona(hwnd: int) -> int:
    """La finestra a cui appartiene questa: una finestrella («Vuoi salvare?») appartiene a quella che l'ha aperta. Se stessa = e' lei la principale."""
    if mac.altrove():
        return mac.da_dentro().padrona(hwnd)
    if os.name != "nt":
        return hwnd
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32")
    u.GetAncestor.argtypes, u.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    return int(u.GetAncestor(hwnd, 3) or hwnd)


def _senza_domande(quali: list[dict]) -> list[dict]:
    """La finestrella che un programma ha aperto ha spesso il suo stesso titolo: non sono due programmi. Vale la principale: leggendo lei si legge anche quella che ha sopra."""
    if len(quali) < 2:
        return quali
    tutte = {f["hwnd"] for f in quali}
    return [f for f in quali if (p := _padrona(f["hwnd"])) == f["hwnd"] or p not in tutte]


def _quella_letta(f: dict, somiglianti: list[dict]) -> dict:
    """La domanda che un programma ha aperto si chiama spesso come lui («Gestionale»), e lui intanto ha un titolo piu' lungo («Gestionale - fattura 118»): vinceva la domanda, e
    l'elenco appena letto, dove c'e' anche il suo «Si'», non valeva piu' (24/12/2026). Se Jack ha letto il programma e non lei, vale il programma."""
    chat, padrona = insieme.chat_adesso(), _padrona(f["hwnd"])
    if padrona != f["hwnd"] and (chat, f["hwnd"]) not in _LETTI and (chat, padrona) in _LETTI:
        return next((g for g in somiglianti if g["hwnd"] == padrona), f)
    return f


def _da_leggere(hwnd: int) -> int:
    """Se quella finestra ha aperta una domanda che la tiene ferma si legge, e si usa, quella: li' sotto non sente niente. (Su Windows le si leggono insieme.)"""
    return mac.altrove() and mac.da_dentro().domanda(hwnd) or hwnd


def _trova(quale: str) -> dict:
    """La finestra chiesta, per titolo o nome del programma. Mai quella di Jack, mai un terminale, mai una da amministratore."""
    if not mac.altrove() and not posto.WINDOWS:
        raise Errore("Su questo computer senza mouse non si puo': usa pc_finestre e gli altri strumenti.")
    nome = pc_chiudi.pulisci(quale)
    if not nome:
        raise Errore("Dimmi quale finestra: una parte del suo titolo, come la da' pc_finestre.")
    voti = [(max(pc_chiudi._somiglia(nome, f["titolo"]), 2 * (f.get("exe") in pc_chiudi.PROGRAMMI.get(nome, ()))), f)
            for f in _finestre() if f.get("titolo") and not pc_chiudi.e_jack(f["titolo"], f.get("exe") or "")]
    piatto = " ".join(quale.lower().split())
    voti = [(3 if " ".join(f["titolo"].lower().split()) == piatto else v or (piatto in f["titolo"].lower()), f) for v, f in voti]
    migliore = max((v for v, _ in voti), default=0)
    buone = _senza_domande([f for v, f in voti if v and v == migliore])
    if not buone:
        raise Errore(f"Non c'e' nessuna finestra «{quale[:60]}» aperta: guarda pc_finestre, o aprila con pc_apri.")
    if len(buone) > 1:
        raise Errore("Ce n'e' piu' d'una: " + "; ".join(f"«{f['titolo'][:60]}»" for f in buone[:6]) + ". Scrivi il titolo intero.")
    f = _quella_letta(buone[0], [f for v, f in voti if v])
    if _TERMINALI.match(f.get("exe") or ""):
        raise Errore("Quello e' un terminale: usa esegui_comando.")
    if mac.altrove():
        chi = pc_guardia.finestra(f["hwnd"])
        if gesti_delicati.e_un_terminale(*chi):
            raise Errore("Quello e' un terminale: usa esegui_comando.")
        nomi = (*chi[:2], f.get("exe") or "")
        if any(_DI_SISTEMA.match(n) for n in nomi) or any(_PORTALE.match(n) for n in nomi) and not finestra_file.guarda(f["hwnd"]):
            raise Errore("Quella e' una finestra di sistema: la usa l'utente.")
    if dove_app.da_amministratore(f["hwnd"]):
        raise Errore(dove_app.SOLO_UTENTE.format(titolo=f["titolo"][:60]))
    if _ridotta(f["hwnd"]):
        dove = "ridotta a icona, o su un'altra scrivania," if mac.altrove() else "ridotta a icona"
        raise Errore(f"«{f['titolo'][:60]}» e' {dove} e cosi' non si legge: portala davanti con pc_finestre.")
    return f


def _elenco(f: dict, cerca: str = "") -> str:
    quale = _da_leggere(f["hwnd"])

    def adesso() -> dict:
        try:
            return elementi._interroga(finestra=quale)
        except Exception:  # noqa: BLE001 - con una domanda aperta certi programmi non rispondono piu' a nessuno
            if quale == f["hwnd"]:
                raise
            return {"elementi": []}
    dati = adesso()
    if (insieme.chat_adesso(), f["hwnd"]) not in _LETTI or not dati["elementi"] and quale != f["hwnd"]:
        # La prima volta un browser prepara l'elenco della pagina solo quando glielo si chiede: prima si vede la sola barra.
        fine, uguali = time.time() + PREPARA, 0
        while time.time() < fine and uguali < 2:
            time.sleep(0.35)
            nuovi = adesso()
            uguali = uguali + 1 if len(nuovi["elementi"]) == len(dati["elementi"]) else 0
            dati = nuovi
    if quale != f["hwnd"] and not dati["elementi"]:
        raise _Muta("Sopra a quella finestra se n'e' aperta un'altra che da qui non si legge, e finche' c'e' lei il programma non sente altro: portala davanti con pc_finestre, guardala con "
                    "pc_leggi_schermo e rispondi da li'.")
    scelti = elementi._scegli(dati, cerca)
    if not scelti:
        raise Errore(f"In «{f['titolo'][:60]}» non trovo " + (f"niente con «{cerca[:40]}»." if cerca.strip() else
                     "niente da toccare: portala davanti (pc_finestre) e usa pc_leggi_schermo."))
    altri, scelti = len(scelti) - MASSIMO, scelti[:MASSIMO]
    if mac.altrove():
        for e in scelti:
            e["nella"] = quale
    with _CHIAVE:
        if len(_LETTI) > 60:
            _LETTI.clear()
        _LETTI[(insieme.chat_adesso(), f["hwnd"])] = (posto._zona(f["hwnd"]) or (0, 0, 0, 0), scelti)
    return ("" if quale == f["hwnd"] else "(Sopra c'e' aperta una domanda, che la tiene ferma: ecco quella. Si usa con lo stesso «finestra».)\n") + (
        "\n".join(elementi._riga(i, e) for i, e in enumerate(scelti, 1))
            + (f"\n… altri {altri}: «cerca» per trovarli." if altri > 0 else ""))


def leggi(a: dict) -> str:
    f = _trova(str(a.get("finestra") or ""))
    return (f"Finestra «{f['titolo'][:90]}», letta senza portarla davanti. Per usarla cosi': pc_finestra_usa con numero e nome.\n"
            + _elenco(f, str(a.get("cerca") or "")))


def usa(a: dict) -> str:
    """Preme un pulsante, o scrive in un campo se c'e' «testo»."""
    f = _trova(str(a.get("finestra") or ""))
    zona, voci = _LETTI.get((insieme.chat_adesso(), f["hwnd"]), ((), []))
    piano = lambda t: " ".join(pc_pagina.visibile(t).split())[:80]
    nome = piano(elementi._nome_pulito(a.get("nome")))
    uguali = [e for e in voci if piano(e["n"]) == nome or nome and tabelle.si_chiama(e, nome)]
    try:
        n = int(a.get("numero") or 0)
        scelto = voci[n - 1] if n >= 1 and voci[n - 1] in uguali else None
    except (IndexError, TypeError, ValueError):
        scelto = None
    scelto = scelto or (uguali[0] if len(uguali) == 1 and nome else None)
    if not scelto:
        raise Errore("Numero e nome non corrispondono all'ultimo elenco di quella finestra: rileggila con pc_finestra_leggi.")
    if mac.altrove() and _da_leggere(f["hwnd"]) != scelto.get("nella"):
        raise Errore("Intanto si e' aperta, o chiusa, una domanda sopra a quella finestra: rileggila con pc_finestra_leggi.")
    if not mac.altrove() and scelto.get("riga") and not scelto.get("lungo"):
        scelto, zona = _la_riga(f["hwnd"], scelto, voci), posto._zona(f["hwnd"]) or zona
    testo = None if a.get("testo") is None else str(a["testo"])
    if testo is not None and scelto["p"]:
        raise Errore("Le password le scrive l'utente.")
    if testo is not None and scelto.get("v") and not scelto.get("data"):
        nuovo = campi_data.come_nel_campo(scelto["v"], testo)
        if nuovo != testo or a.get("sostituisci") or mac.altrove() and scelto["t"] in ("ComboBox", "Slider"):
            testo = nuovo
        else:
            prima = _scritto(f["hwnd"], scelto, zona)
            if prima is None:
                raise Errore("Quello che c'e' gia' in quel campo adesso non si legge, e scrivendoci andrebbe perso: rileggi la finestra con pc_finestra_leggi.")
            testo = prima + testo
    for quale in dict.fromkeys((f["hwnd"], scelto.get("nella") or f["hwnd"])):   # una domanda aperta sopra di solito non ha titolo: contano tutte e due
        if testo is None:  # premere una riga da qui e' come aprirla col doppio clic
            pc_guardia.premi(quale, scelto, a, doppio=scelto["t"] in ("ListItem", "DataItem", "TreeItem"))
        else:
            pc_guardia.imposta(quale, scelto, testo, a)
    sua = posto._davanti() in (f["hwnd"], scelto.get("nella"))
    if sua or mac.SU_MAC and testo is not None and scelto["t"] == "ComboBox":   # sul Mac una tendina apre per un attimo il suo menu davanti a tutto, e i tasti finirebbero li'
        if turno_schermo.un_altro():
            raise Errore(("Quella finestra la" if sua else "Per scegliere li' si apre un menu, e lo schermo lo") + " sta usando un altro lavoro di Jack: riprova appena finisce.")
        if _fermo_da() < RIPOSO:
            raise Errore("L'utente sta usando il PC" + (" proprio in quella finestra" if sua else ", e per scegliere li' gli si aprirebbe un menu davanti") + ": aspetta qualche secondo e riprova.")
    esito: dict = {}

    def fai() -> None:
        try:
            esito["fatto"] = _agisci(f["hwnd"], scelto, zona, testo)
        except Errore as exc:
            esito["errore"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - il programma ha rifiutato, o la finestra se n'e' andata
            esito["errore"] = (f"Il programma non ha accettato il comando ({exc.__class__.__name__}): rileggi la finestra per vedere "
                               "se e' cambiata, prima di riprovare in un altro modo.")
    filo = threading.Thread(target=fai, daemon=True, name="jack-senza-mouse")
    if not occupati.occupato(f["hwnd"]):
        occupati.premendo(f["hwnd"], filo)
    davanti = _Davanti(scelto["nella"]) if mac.altrove() else None
    filo.start()
    if davanti and testo is None:   # il menu di una tendina invece si chiuderebbe
        davanti.guarda(filo)
    else:
        filo.join(ASPETTA_PRESSIONE)
    if davanti:
        davanti.guarda()
    if esito.get("errore"):
        raise Errore(esito["errore"])
    nome = scelto["n"][:50] or "campo senza nome"
    detto = (f"{esito['fatto']}: «{nome}», senza mouse." if esito.get("fatto") else
             f"Comando dato a «{nome}», ma il programma non ha ancora risposto (forse ha aperto una finestrella): NON rifarlo, "
             "guarda cosa c'e' adesso.")
    if not davanti:
        time.sleep(0.5)
    try:
        return f"{detto}\nAdesso in «{f['titolo'][:90]}»:\n" + _elenco(f)
    except (elementi.Impegnato, _Muta) as exc:
        return f"{detto} {exc}"
    except Exception:  # noqa: BLE001 - la finestra si e' chiusa o e' cambiata: normale dopo un «OK»
        return detto + " La finestra adesso non si legge (forse si e' chiusa): controlla con pc_finestre."
