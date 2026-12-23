"""Pulsanti, campi e testi veri della finestra in primo piano, letti con le funzioni di accessibilita'
di Windows (quelle degli screen reader): Jack clicca il nome giusto invece di indovinare la
posizione da un'immagine, e vede cosa c'e' scritto nei campi e dove sta il cursore. Si legge solo la
finestra che l'utente ha davanti, e solo quando serve: niente resta salvato.
Sul Mac la stessa cosa la fa l'accessibilita' del Mac (app/mac.py, mac.interroga), con gli stessi tipi.
"""
from __future__ import annotations

import os
import re
import time

from . import insieme, mac

MASSIMO = 120
MASSIMO_DOPO = 70   # dopo un'azione l'elenco aggiornato arriva da solo: piu' corto
MASSIMO_TESTI = 40  # i testi semplici (etichette, messaggi) non devono coprire i pulsanti
TIPI = {
    "Button": "pulsante", "SplitButton": "pulsante", "Edit": "campo di testo", "Document": "area di testo",
    "Hyperlink": "link", "ListItem": "voce di elenco", "TreeItem": "voce", "MenuItem": "voce di menu",
    "TabItem": "scheda", "CheckBox": "casella", "RadioButton": "scelta", "ComboBox": "menu a tendina",
    "DataItem": "riga", "Text": "testo",
}
_CAMPI = ("Edit", "Document", "ComboBox")
_SEGNI = ("ProgressBar",)  # non si cliccano: dicono solo che la pagina sta ancora caricando
_CARICA = re.compile(r"(?i)\b(caricamento|loading|attendere|attendi|un momento|sto caricando|connessione in corso|"
                     r"connecting|please wait)\b")
_ultimi: list[dict] = []  # l'ultimo elenco mostrato: i numeri si riferiscono a questo
_ultimi_di: dict[str, list[dict]] = {}  # lo stesso, per ogni chat: i numeri di una non valgono per un'altra
NON_TROVATO = ("se c'e' un avviso davanti (pulsante «Continua», «Chiudi», «Non ora») chiudilo prima; se e' un contatto, "
               "una chat, una mail o un file, scrivilo nella casella «Cerca» del programma (non nella barra degli "
               "indirizzi del browser); senza «cerca» vedi tutto l'elenco. pc_guarda_schermo solo se la finestra non "
               "si lascia leggere.")


class Errore(Exception):
    pass


def _elenco() -> list[dict]:
    """L'ultimo elenco mostrato alla chat di adesso."""
    chat = insieme.chat_adesso()
    if not chat:
        return _ultimi
    while len(_ultimi_di) > 50:
        _ultimi_di.pop(next(iter(_ultimi_di)))
    return _ultimi_di.setdefault(chat, [])


class NonSiLegge(Errore):
    """Una finestra senza pulsanti leggibili (un gioco, un disegno): il resto lo si legge dall'immagine."""


def _uia():
    if os.name != "nt":
        raise Errore("Funziona solo su Windows e sul Mac: usa pc_guarda_schermo.")
    import ctypes
    from ctypes import wintypes
    try:
        import comtypes
        import comtypes.client
        comtypes.CoInitialize()  # ogni filo che usa Windows cosi' deve presentarsi
        U = comtypes.client.GetModule("UIAutomationCore.dll")
    except (ImportError, OSError) as e:
        raise Errore("Manca il componente per leggere le finestre: usa pc_guarda_schermo.") from e
    u = ctypes.windll.user32
    u.SetProcessDPIAware()  # coordinate in pixel veri, anche con lo schermo ingrandito
    u.GetForegroundWindow.restype = wintypes.HWND
    return U, comtypes.client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation), u


def _interroga(altri: tuple = (), limite: int = 600, finestra: int | None = None, nascosti: bool = False) -> dict:
    """Separata per le prove: qui si parla davvero con Windows. «finestra» = una finestra precisa (hwnd),
    se no quella in primo piano; «nascosti» = anche cio' che non si vede (le schede di un browser ridotto a icona)."""
    if mac.SU_MAC:  # sul Mac: sempre la finestra davanti
        from . import posto
        try:
            return {"hwnd": posto._davanti(), **mac.interroga(limite, nascosti)}
        except mac.ErroreMac as e:
            raise Errore(str(e)) from e
    from . import mano
    U, auto, u = _uia()
    tick, finestra = mano.adesso(), int(finestra or u.GetForegroundWindow() or 0)  # quello che l'utente fa da adesso non si vede qui
    radice = auto.ElementFromHandle(finestra)
    cache = auto.CreateCacheRequest()
    for proprieta in (U.UIA_NamePropertyId, U.UIA_ControlTypePropertyId, U.UIA_BoundingRectanglePropertyId,
                      U.UIA_IsPasswordPropertyId, U.UIA_ValueValuePropertyId, U.UIA_HasKeyboardFocusPropertyId):
        cache.AddProperty(proprieta)
    tutti = (*TIPI, *_SEGNI, *altri)
    condizione = None
    for nome in tutti:
        c = auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{nome}ControlTypeId"))
        condizione = c if condizione is None else auto.CreateOrCondition(condizione, c)
    visibili = auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)
    trovati = radice.FindAllBuildCache(U.TreeScope_Descendants,
                                       condizione if nascosti else auto.CreateAndCondition(condizione, visibili), cache)
    tipi = {getattr(U, f"UIA_{nome}ControlTypeId"): nome for nome in tutti}
    elementi = []
    for i in range(min(trovati.Length, limite)):
        e = trovati.GetElement(i)
        r = e.CachedBoundingRectangle
        if r.right - r.left < 4 or r.bottom - r.top < 4:
            continue
        tipo, password = tipi.get(e.CachedControlType, "?"), bool(e.CachedIsPassword)
        valore, cursore = "", False
        try:  # cosa c'e' scritto (mai nelle password) e dove sta il cursore: se non si legge, pazienza
            if tipo in _CAMPI and not password:
                v = e.GetCachedPropertyValue(U.UIA_ValueValuePropertyId)
                valore = " ".join(v.split()) if isinstance(v, str) else ""
            cursore = bool(e.CachedHasKeyboardFocus)
        except Exception:  # noqa: BLE001
            pass
        elementi.append({"n": e.CachedName or "", "t": tipo, "x": (r.left + r.right) // 2, "y": (r.top + r.bottom) // 2,
                         "p": password, "v": valore, "c": cursore})
    return {"finestra": radice.CurrentName or "", "elementi": elementi, "hwnd": finestra, "tick": tick}


def cursore_in(tipo: str, nome: str) -> bool:
    """Rimette il cursore in un campo della finestra davanti, senza mouse (posto.py). False = non si puo'."""
    if mac.SU_MAC or os.name != "nt":
        return False
    try:
        U, auto, u = _uia()
        trovati = auto.ElementFromHandle(u.GetForegroundWindow()).FindAll(
            U.TreeScope_Descendants, auto.CreateAndCondition(
                auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{tipo}ControlTypeId")),
                auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)))
        giusti = [e for e in (trovati.GetElement(i) for i in range(trovati.Length))
                  if " ".join(str(e.CurrentName or "").split()) == nome]
        if len(giusti) != 1:
            return False
        giusti[0].SetFocus()
        return True
    except Exception:  # noqa: BLE001
        return False


def sta_caricando(dati: dict) -> bool:
    """La pagina non e' ancora pronta: barra di avanzamento, «Caricamento…», o quasi niente da leggere."""
    el = dati.get("elementi") or []
    if len(el) < 4 or any(e["t"] in _SEGNI for e in el):
        return True
    return any(len(e["n"]) < 80 and _CARICA.search(e["n"]) for e in el)


def _firma(dati: dict) -> tuple:
    return tuple((e["t"], e["n"], e.get("v", "")) for e in dati.get("elementi") or [])


def _leggi_dati(pronto: float = 0.0) -> dict:
    """Legge la finestra; con «pronto» aspetta (al massimo quei secondi) che abbia finito di caricare e
    di cambiare, come una persona che aspetta che la pagina si apra prima di guardarla."""
    try:
        dati = _interroga()
        if len(dati["elementi"]) < 3:  # i browser preparano l'elenco solo alla prima richiesta
            time.sleep(0.6)
            dati = _interroga()
        fine = time.time() + pronto
        while time.time() < fine:
            caricando = sta_caricando(dati)
            time.sleep(0.5 if caricando else 0.3)
            nuovi = _interroga()
            stabile = _firma(nuovi) == _firma(dati)
            dati = nuovi
            if stabile and not sta_caricando(dati):
                break
        dati["caricando"] = sta_caricando(dati) if pronto else False
        return dati
    except Errore:
        raise
    except Exception as e:  # finestre protette, chiuse nel frattempo, componenti mancanti
        raise NonSiLegge("Questa finestra non si lascia leggere: usa pc_guarda_schermo.") from e


def _scegli(dati: dict, filtro: str) -> list[dict]:
    cercato = filtro.strip().lower()
    el = [e for e in dati["elementi"] if e["t"] in TIPI and (e["n"] or e["t"] in _CAMPI)]
    # Un testo che ripete il nome di un pulsante o di una riga non aggiunge niente.
    grande = "\n".join(e["n"] for e in el if e["t"] != "Text")
    visti, scelti, testi = set(), [], 0
    riga_prima = ""
    for e in el:
        if e["t"] == "DataItem":
            # WhatsApp & co. danno ogni chat 3-4 volte (la riga intera, di nuovo, «nome ora», «Chat fissata»):
            # basta la prima, il resto e' rumore che fa sbagliare il clic.
            nome = " ".join(e["n"].split())
            if riga_prima and nome in riga_prima:
                continue
            riga_prima = nome
        if e["t"] == "Text":
            nome = e["n"].strip()
            if len(nome) < 2 or nome in visti or nome in grande:
                continue
            visti.add(nome)
            testi += 1
            if testi > MASSIMO_TESTI and not cercato:
                continue
        if not cercato or cercato in e["n"].lower() or cercato in e.get("v", "").lower():
            scelti.append(e)
    return scelti


def _riga(i: int, e: dict) -> str:
    # Le righe (una chat con l'ultimo messaggio, una mail) piu' lunghe: a 80 lettere il messaggio arrivava tagliato.
    return (f"{i}. {TIPI.get(e['t'], e['t'])}: {e['n'][:200 if e['t'] == 'DataItem' else 80] or '(senza nome)'}"
            + (f" [= {e['nota']}]" if e.get("nota") else "")
            + (f" (contiene «{e['v'][:60]}»)" if e.get("v") else "") + (" [password]" if e["p"] else "")
            + (" [cursore qui]" if e.get("c") else ""))


# Non «Chiudi»: e' anche il pulsante della barra del titolo di ogni finestra (chiuderebbe il programma).
_CHIUDE_AVVISO = re.compile(r"(?i)^(continua|ok|ho capito|non ora|pi(u'|ù) tardi|salta|no,? grazie|got it|not now|"
                           r"continue|skip|dismiss)$")


def _avviso_davanti(elementi: list[dict]) -> dict | None:
    """Una finestrella (novita', pubblicita', «Continua») davanti a tutto: pochi elementi, niente elenchi, un pulsante
    che la chiude. Jack la chiude subito invece di cercare cio' che c'e' sotto."""
    propri = [e for e in elementi if e["t"] not in ("TabItem",)]
    if len(propri) > 12 or any(e["t"] in ("ListItem", "DataItem", "TreeItem") for e in propri):
        return None
    return next((e for e in propri if e["t"] == "Button" and _CHIUDE_AVVISO.match(e["n"].strip())), None)


_WA_CERCA = re.compile(r"(?i)^cerca o (avvia|inizia) una nuova chat")
_WA_SCRIVI = re.compile(r"(?i)^(digita|scrivi) un messaggio(?: per (.+))?$")
_WA_BARRA = {"Chat", "Chiamate", "Stato", "Aggiornamenti", "Canali", "Community", "Meta AI", "File multimediali",
             "Impostazioni", "Profilo", "Archiviate"}


def note_whatsapp(dati: dict, scelti: list[dict]) -> list[str]:
    """WhatsApp (sito o app) ha due trappole vere: il pulsante «Tu» in basso a sinistra e' il PROFILO (apre le
    impostazioni, non la chat con se stessi), e dentro una chat aperta il testo dei messaggi non si legge con
    l'accessibilita' (si vede solo «Verdolini:», «Apri immagine», «Consegnato»). Qui si segnano sull'elenco."""
    tutti = dati.get("elementi") or []
    if "whatsapp" not in str(dati.get("finestra", "")).lower():
        return []
    barra = any(e["t"] == "Button" and e["n"].strip() == "Chat" and e["x"] < 120 for e in tutti)
    nelle_chat = any(e["t"] in _CAMPI and _WA_CERCA.match(e["n"]) for e in tutti)
    if not nelle_chat and not any(e["t"] in _CAMPI and _WA_SCRIVI.match(e["n"]) for e in tutti) and not barra:
        return []
    for e in scelti:
        if e["t"] == "Button" and e["n"].strip() == "Tu" and e["x"] < 120:
            e["nota"] = "il TUO profilo e le impostazioni, NON una chat"
        elif e["t"] == "Button" and e["n"].strip() in _WA_BARRA and e["x"] < 120:
            e["nota"] = "sezione dell'app, non una chat"
    note = []
    aperta = next((_WA_SCRIVI.match(e["n"]) for e in tutti if e["t"] in _CAMPI and _WA_SCRIVI.match(e["n"])), None)
    if aperta:
        chi = (aperta.group(2) or "").strip()
        note.append(f"(Chat aperta{f': «{chi}»' if chi else ''}. Il testo dei messaggi qui dentro NON si legge da "
                    "questo elenco: l'ULTIMO messaggio di ogni chat e' nella sua riga (senza «Tu:» davanti = l'ha scritto "
                    "l'altro; con «Tu:» o «Tu :» = l'hai scritto tu, quindi non ha ancora risposto). Per i messaggi prima "
                    f"dell'ultimo usa {'pc_guarda_schermo' if mac.SU_MAC else 'pc_leggi_schermo'} (a destra i tuoi, a sinistra i "
                    "suoi). Riferisci solo parole lette adesso, mai a memoria.)")
    if not nelle_chat and barra:
        note.append("(Sei in una SEZIONE di WhatsApp (profilo, stato, community...), non nell'elenco delle chat: chat e "
                    "gruppi, anche se il nome comincia come una sezione (es. «Stato di famiglia»), si trovano cliccando "
                    "«Chat» nella barra a sinistra e cercando il nome nel campo «Cerca o avvia una nuova chat».)")
    elif not aperta:
        note.append("(WhatsApp: per aprire una chat o un gruppo scrivi il nome nel campo «Cerca o avvia una nuova chat» "
                    "e clicca la sua riga. La chat con te stesso e' la riga col tuo nome e «(Tu)» o «Messaggi a te "
                    "stesso».)")
    return note


def formatta(dati: dict, filtro: str = "", dopo: bool = False) -> str:
    """L'elenco numerato da dare a Jack (e i numeri da usare con pc_clicca_elemento).
    «dopo» = l'elenco che arriva da solo dopo un'azione: piu' corto."""
    from . import posto, riscontro
    riscontro.visto(dati)
    posto.letto(dati)  # da adesso la finestra di questa chat e' questa, com'e' adesso
    scelti, ultimi = _scegli(dati, filtro), _elenco()
    massimo = MASSIMO_DOPO if dopo else MASSIMO
    if not scelti and filtro.strip():  # una ricerca a vuoto non cancella l'elenco di prima: i suoi numeri valgono ancora
        raise Errore(f"In «{dati['finestra']}» non c'e' niente con «{filtro}» (i numeri dell'ultimo elenco valgono "
                     f"ancora): {NON_TROVATO}")
    ultimi[:] = scelti[:massimo]
    if not ultimi:
        raise NonSiLegge(f"In «{dati['finestra']}» non trovo niente da toccare: usa pc_guarda_schermo.")
    note = note_whatsapp(dati, ultimi)
    righe = [_riga(i, e) for i, e in enumerate(ultimi, 1)]
    righe += note
    if len(scelti) > massimo:
        righe.append(f"… altri {len(scelti) - massimo}: pc_elementi con «cerca» per trovarli.")
    if dati.get("caricando"):
        righe.append("(sta ancora caricando: se manca qualcosa, rileggi tra poco con pc_elementi)")
    avviso = _avviso_davanti(scelti)
    if avviso:
        righe.append(f"(C'e' un avviso davanti che copre il resto: per andare avanti clicca «{avviso['n']}».)")
    testa = (f"Adesso, finestra «{dati['finestra']}» (usa questi numeri con pc_clicca_elemento):" if dopo else
             f"Finestra «{dati['finestra']}». Per cliccare usa pc_clicca_elemento con numero e nome.")
    return testa + "\n" + "\n".join(righe)


def leggi(filtro: str = "", pronto: float = 0.0, dopo: bool = False) -> tuple[str, str]:
    """Elenco numerato di quello che si puo' toccare (e leggere) nella finestra in primo piano."""
    dati = _leggi_dati(pronto)
    return formatta(dati, filtro, dopo), f"Letti i pulsanti di «{dati['finestra'][:60]}»"


def dopo_azione(pronto: float = 4.0, scritto: str = "") -> str:
    """Dopo un'azione: cosa c'e' adesso nella finestra davanti (aspettando che carichi), cosi' Jack non
    deve chiederlo con un passaggio in piu'. Se non si legge, niente: lo dira' pc_elementi.
    «scritto»: il testo appena battuto, per accorgersi se e' finito nel vuoto (nessun campo col cursore)."""
    dati = None
    try:
        dati = _leggi_dati(pronto)
        testo = "\n\n" + formatta(dati, dopo=True)
    except Exception:  # noqa: BLE001
        if dati is None:
            from . import posto, riscontro
            riscontro.visto(None)
            posto.illeggibile()
        from . import pc_schermo
        scritte = pc_schermo.al_posto_dell_elenco()
        return "\n\n" + (f"Adesso. {scritte}" if scritte else
                         "Per controllare usa pc_elementi (o pc_guarda_schermo se la finestra non si lascia leggere).")
    pezzo = " ".join(scritto.split())[:20].lower()
    if pezzo and not any(e.get("c") or pezzo in " ".join(str(e.get("v") or "").split()).lower()
                         for e in dati["elementi"]):
        testo += ("\n(Attenzione: non vedo il cursore in nessun campo e il testo non compare: forse non e' finito in un "
                  "campo. Clicca il campo giusto, es. «Cerca» o «Scrivi un messaggio», e riscrivi con «sostituisci».)")
    return testo


def _nome_pulito(nome) -> str:
    """Il nome come compare nell'elenco, anche se Jack ha copiato il numero, il tipo o le note
    («3. pulsante: Invia», «Cerca (contiene «x») [cursore qui]»)."""
    n = re.sub(r"\s*\[=[^\]]*\]", "", str(nome or ""))
    n = n.replace("(senza nome)", "").replace("[password]", "").replace("[cursore qui]", "")
    n = re.sub(r"\s*\(contiene «.*»\)\s*$", "", n.strip())
    tipi = "|".join(sorted({re.escape(t) for t in TIPI.values()}, key=len, reverse=True))
    return re.sub(rf"(?i)^\s*(?:\d+\.\s*)?(?:{tipi})\s*:\s*", "", n).strip()


def elemento(numero, nome: str, dati: dict | None = None) -> dict:
    """L'elemento scelto, riletto adesso (o in «dati», se la finestra e' appena stata riletta): se e' cambiata non si clicca
    alla cieca."""
    # spazi «strani» (WhatsApp mette «Tu :\xa0 ciao») e a capo: Jack li ricopia come spazi normali
    piano = lambda t: " ".join(str(t).split())
    nome, ultimi = piano(_nome_pulito(nome))[:80], _elenco()
    try:
        scelto = ultimi[int(numero) - 1] if int(numero) >= 1 else None
    except (IndexError, TypeError, ValueError):
        scelto = None
    if not scelto or piano(scelto["n"])[:80] != nome:
        # Numero sbagliato (o le coordinate al posto del numero) ma nome chiaro: si usa l'unico con quel nome.
        uguali = [e for e in ultimi if nome and piano(e["n"])[:80] == nome]
        if not uguali and len(nome) >= 3:
            uguali = [e for e in ultimi if piano(e["n"]).lower().startswith(nome.lower())]
        scelto = uguali[0] if len(uguali) == 1 else None
    if not scelto:
        raise Errore("Numero e nome non corrispondono all'ultimo elenco: chiama di nuovo pc_elementi e usa il numero "
                     "a sinistra e il nome dopo i due punti.")
    try:
        adesso = [e for e in (dati or _interroga())["elementi"] if e["n"] == scelto["n"] and e["t"] == scelto["t"]]
    except Errore:
        raise
    except Exception as e:
        raise Errore("La finestra e' cambiata: chiama di nuovo pc_elementi.") from e
    if not adesso:
        raise Errore("Quel comando non c'e' piu': la finestra e' cambiata, chiama di nuovo pc_elementi.")
    return min(adesso, key=lambda e: abs(e["x"] - scelto["x"]) + abs(e["y"] - scelto["y"]))


def schede(finestra: int) -> list[dict]:
    """Le schede di una finestra del browser (anche se non e' davanti): nome e centro, per cliccarla."""
    if mac.SU_MAC:  # sul Mac si leggono solo le finestre davanti: le schede dietro non si cercano
        return []
    try:
        return [e for e in _interroga(finestra=finestra, nascosti=True)["elementi"] if e["t"] == "TabItem"]
    except Exception:  # noqa: BLE001
        return []
