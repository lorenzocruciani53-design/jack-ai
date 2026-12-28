"""Le tabelle come le legge una persona: una riga alla volta, con dentro tutte le sue caselle (24/12/2026).

Provando Jack con un'AI vera su un gestionale: l'elenco diceva «Importo Riga 3» e non quello che c'era scritto, e le caselle (centinaia) spingevano fuori la
casella «Cerca». Per trovare una fattura Jack ha riletto lo stesso elenco per dieci minuti. Ogni programma da' le tabelle a modo suo:
- WinForms: la casella si chiama «Importo Riga 3», e il contenuto sta a parte;
- gli elenchi di sempre (Esplora file, i programmi piu' vecchi): la riga ha il nome della prima colonna, il resto sono scritte sciolte;
- WPF e simili: la riga si chiama come un pezzo di programma («System.Data.DataRowView»), le scritte stanno dentro;
- Excel e LibreOffice: la casella si chiama «B7».
Qui diventano la stessa cosa, «2026/118 | Rossetti Srl | 12/12/2026 | 1.240,50 | Da pagare», coi nomi delle colonne detti una volta sola. Le caselle restano
fra gli elementi (si cliccano per nome: quello che c'e' scritto), ma non si contano piu' una per una.

- componi(): mette insieme le righe di quello che si vede;
- nascoste() / porta_in_vista(): le righe che adesso non si vedono, senza far scorrere la tabella un pezzo alla volta."""
from __future__ import annotations

import functools
import re
import threading
import time
import unicodedata

from . import elenchi_grandi, griglie

_RIGHE = ("ListItem", "DataItem")
_LUNGA = 300   # lettere: piu' lunga di cosi' e' un pezzo di pagina, non la riga di una tabella
_DI_PROGRAMMA = re.compile(r"(?:[A-Z]\w*[.+]){2,}[A-Z][\w`]*")        # «System.Data.DataRowView»: un nome per chi programma
_FOGLIO = re.compile(r'"?([A-Z]{1,3})"?\s?(\d{1,7})')                  # Excel: «"B" 7»; LibreOffice: «B7»
_VUOTE = ("", "(null)")
CERCA = re.compile(r"(?i)cerca|ricerca|trova|filtr|search|find|such|busca|recherch|zoek|szuka|søg|sök|поиск|найти|пошук|検索|搜索|검색|بحث|חיפוש")


def piatto(testo) -> str:
    t = unicodedata.normalize("NFKD", str(testo or "")).lower()
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def parole_in(cercato: str, testo: str) -> bool:
    """Tutte le parole cercate stanno nella riga, anche in caselle diverse: «Rossetti 118»."""
    t = piatto(testo)
    return all(p in t for p in piatto(cercato).split())


def _dentro(z: tuple, grande: tuple, m: int = 3) -> bool:
    return z[0] >= grande[0] - m and z[1] >= grande[1] - m and z[2] <= grande[2] + m and z[3] <= grande[3] + m


def _scritto(e: dict) -> str:
    """Quello che si legge in una casella."""
    testo = " ".join(str(e.get("v") or ("" if e.get("l") else e["n"]) or "").split())
    return "" if testo in _VUOTE else testo


def cella_foglio(nome) -> str:
    """«B7» se e' la casella di un foglio di calcolo, se no ""."""
    m = _FOGLIO.fullmatch(str(nome or "").strip())
    return m[1] + m[2] if m else ""


def _testata(z: tuple, colonne: list[dict]) -> list[dict]:
    """I nomi delle colonne di questa riga: la fila di intestazioni appena sopra, da sinistra a destra."""
    sopra = [c for c in colonne if c["z"][3] <= z[1] + 5 and c["z"][0] < z[2] - 4 and c["z"][2] > z[0] + 4]
    if not sopra:
        return []
    alto = max(c["z"][1] for c in sopra)
    fila = sorted((c for c in sopra if abs(c["z"][1] - alto) <= 4), key=lambda c: c["z"][0])
    return fila if len(fila) > 1 else []


def _in_colonna(caselle: list[tuple[str, tuple]], testata: list[dict]) -> list[str] | None:
    """Ogni scritta nella sua colonna, «–» dove non c'e' niente: con una casella vuota in mezzo l'importo finirebbe letto come la data. None = non tornano."""
    posti, fuori = [""] * len(testata), 0
    for testo, z in caselle:
        ci_sta = [i for i, c in enumerate(testata) if c["z"][0] - 4 <= z[0] and z[2] <= c["z"][2] + 4]
        # Se occupa piu' colonne conta dove comincia: negli elenchi di sempre la prima casella dice di essere larga quanto tutta la riga.
        quale = ci_sta[0] if ci_sta else next((i for i, c in enumerate(testata) if c["z"][0] - 6 <= z[0] + 2 < c["z"][2]), None)
        if quale is None:
            fuori += 1
        else:
            posti[quale] = f"{posti[quale]} {testo}".strip()
    if fuori or not any(posti):
        return None
    while posti and not posti[-1]:
        posti.pop()
    return [p or "–" for p in posti]


def _metti(e: dict, caselle: list[tuple[str, tuple]], suoi: list[dict], colonne: list[dict], quale: int) -> None:
    """«e» diventa la riga: con le sue caselle in fila, e quelle non si contano piu' da sole."""
    z = (min(c[1][0] for c in caselle), min(c[1][1] for c in caselle), max(c[1][2] for c in caselle), max(c[1][3] for c in caselle))
    testata = _testata(z, colonne)
    in_fila = _in_colonna(caselle, testata) if testata else None
    e["riga"], e["id"] = " | ".join(in_fila or [t for t, _z in caselle]), quale
    if in_fila:
        e["colonne"] = " | ".join(c["n"] for c in testata)
        for c in testata:
            c["usata"] = True
    for p in suoi:
        if p is not e:
            p["cella"] = quale


def _da_fuori(voci: list[dict], i: int) -> int:
    """La riga e' un contenitore (elenchi di sempre, WPF, pagine web): fin dove arrivano le cose che ha dentro."""
    z, j = voci[i]["z"], i + 1
    while j < len(voci) and voci[j].get("z") and voci[j]["t"] not in ("ListItem", "TreeItem") and (
            _dentro(voci[j]["z"], z) or voci[j].get("casella") and _dentro(voci[j]["z"], z, 8)):   # in Esplora file l'ultima casella sporge dalla riga di 4 punti
        j += 1
    return j


def _da_caselle(voci: list[dict], i: int) -> int:
    """La riga non c'e', ci sono solo le caselle (WinForms, fogli di calcolo): quelle una accanto all'altra, alla stessa altezza."""
    j = i + 1
    while j < len(voci) and voci[j]["t"] == "DataItem" and (z := voci[j].get("z")) and abs(z[1] - voci[i]["z"][1]) <= 3 and \
            abs(z[3] - voci[i]["z"][3]) <= 3 and z[0] >= voci[j - 1]["z"][2] - 4:
        j += 1
    return j


def _senza_doppi(pezzi: list[dict]) -> list[tuple[str, tuple]]:
    """Le scritte di una riga, ognuna una volta: la casella di una pagina web e la scritta che ha dentro dicono la stessa cosa."""
    out, tutti = [], [(t, p["z"]) for p in pezzi if (t := _scritto(p))]

    def larga(t: str, z: tuple) -> bool:
        """Negli elenchi di sempre la prima casella dice di essere larga quanto tutta la riga: quelle che ha «dentro» sono le altre colonne."""
        return any(x not in t and _dentro(q, z) for x, q in tutti)
    for testo, dove in tutti:   # la riga 11 con «1» in «Copie»: «1» sta in «11», e nella casella si leggeva «–». L'AI ha capito «zero copie» (27/12/2026)
        if not any(testo in t and _dentro(dove, z) and (not larga(t, z) or testo == t and abs(dove[0] - z[0]) <= 8) for t, z in out):
            out.append((testo, dove))
    return out


def componi(voci: list[dict], colonne: list[dict] = ()) -> list[dict]:
    """Le righe delle tabelle con dentro le loro caselle. «colonne» = le intestazioni ({"n", "z"}), se il programma le dice."""
    colonne, i, foglio = [c for c in colonne or () if c.get("n") and c.get("z")], 0, False
    ripetuti: dict[str, int] = {}
    for e in voci:
        if e["t"] in _RIGHE:
            ripetuti[e["n"]] = ripetuti.get(e["n"], 0) + 1
    while i < len(voci):
        e = voci[i]
        # Gestione attivita': la riga e' la voce di un albero, con dentro una scritta per colonna
        dentro = voci[i + 1:i + 3] if e["t"] == "TreeItem" and e.get("z") else []
        albero = len(dentro) == 2 and all(p["t"] == "Text" and p.get("z") and _dentro(p["z"], e["z"]) for p in dentro) and any(p.get("l") for p in dentro)
        if e["t"] not in _RIGHE and not albero or not e.get("z") or e.get("lungo"):   # quelle di un elenco lungo sono gia' a posto (elenchi_grandi.py)
            i += 1
            continue
        fine = _da_fuori(voci, i)
        if fine > i + 1:
            pezzi = [p for p in voci[i + 1:fine] if p["t"] in ("Text", "DataItem") or p["t"] == "Edit" and (p.get("f") or p.get("casella") or p["n"] == e["n"])]
            caselle = _senza_doppi(pezzi)
            muta = albero or not e["n"].strip() or _DI_PROGRAMMA.fullmatch(e["n"].strip()) or ripetuti.get(e["n"], 0) > 1 and all(t != e["n"] for t, _z in caselle) and not _scritto(e) in _VUOTE
            if caselle and sum(len(t) + 3 for t, _z in caselle) <= _LUNGA:
                if muta and not all(t in e["n"] for t, _z in caselle):
                    e.setdefault("vero", e["n"])
                    e["n"] = caselle[0][0]
                elif not muta and all(e["n"] not in t for t, _z in caselle) and not all(t in e["n"] for t, _z in caselle):
                    z = e["z"]
                    caselle = [(e["n"], (z[0], z[1], z[0] + 1, z[3])), *caselle] if len(e["n"]) + sum(len(t) + 3 for t, _z in caselle) <= _LUNGA else caselle
                if len(caselle) > 1 and not all(t in e["n"] for t, _z in caselle):
                    _metti(e, caselle, pezzi, colonne, i + 1)
            i = fine
            continue
        fine = _da_caselle(voci, i) if e["t"] == "DataItem" else i + 1
        fila = voci[i:fine]
        if all(cella_foglio(c["n"]) for c in fila):
            foglio = True
            for c in fila:
                c.setdefault("vero", c["n"])
                c["n"] = cella_foglio(c["n"])
            piene = [c for c in fila if _scritto({**c, "l": True})]
            for c in fila:
                c["cella"] = i + 1
            if piene:
                piene[0].pop("cella")
                piene[0].update(riga=" | ".join(f"{c['n']} {_scritto(c)}" for c in piene), id=i + 1)
        elif len(fila) > 1 or e.get("v"):
            piene = [c for c in fila if _scritto(c)]
            for c in piene:
                if c.get("v") and c["v"] != c["n"]:
                    c.setdefault("vero", c["n"])
                    c["n"] = _scritto(c)
            if len(piene) > 1 and len(fila) > 1:
                _metti(piene[0], [(_scritto(c), c["z"]) for c in piene], fila, colonne, i + 1)
                for che in ("c", "s"):   # una riga e' scelta, o ha il cursore, se ce l'ha una delle sue caselle
                    piene[0][che] = piene[0].get(che) or next((c[che] for c in fila if c.get(che)), piene[0].get(che))
            elif len(fila) > 1:
                for c in fila:
                    if c is not (piene or fila)[0]:
                        c["cella"] = i + 1
        i = fine
    if any(c.get("usata") for c in colonne):
        _mezza_riga(voci, [c for c in colonne if c.get("usata")])
    usate = [c["z"] for c in colonne if c.get("usata")]
    if usate:   # i nomi delle colonne sono gia' detti sopra la prima riga: non serve ripeterli uno per uno
        for e in voci:
            if e["t"] in ("Text", "Button") and e.get("z") and not e.get("cella") and any(_dentro(e["z"], z) for z in usate):
                e["cella"] = -1
    for e in voci:   # il titolo di un gruppo («Oggi») scritto come la casella di una riga
        if e.get("casella") and "cella" not in e and "riga" not in e:
            e["cella"] = -1
    if foglio:
        next(e for e in voci if e.get("cella") or e.get("riga"))["foglio"] = True
    return voci


def _mezza_riga(voci: list[dict], colonne: list[dict]) -> None:
    """L'ultima riga che si vede solo a meta': il programma dice che e' fuori vista, ma le sue scritte no, e restavano sciolte in fondo all'elenco."""
    sciolte = [e for e in voci if e["t"] == "Text" and e.get("z") and e["n"].strip() and "cella" not in e and "riga" not in e]
    for e in sciolte:
        fila = [x for x in sciolte if abs(x["z"][1] - e["z"][1]) <= 3 and "cella" not in x and "riga" not in x]
        if fila and fila[0] is e and len(fila) > 1 and (testata := _testata((min(x["z"][0] for x in fila), e["z"][1], max(x["z"][2] for x in fila), e["z"][3]), colonne)) \
                and _in_colonna([(x["n"], x["z"]) for x in fila], testata):
            _metti(e, [(x["n"], x["z"]) for x in fila], fila, colonne, id(e))


def si_chiama(e: dict, nome: str) -> bool:
    """Il nome dato da Jack e' quello di questa riga: tutta la riga com'e' scritta nell'elenco, o una delle sue caselle."""
    if not e.get("riga") or not nome:
        return False
    riga, voluto = piatto(e["riga"]), piatto(nome).rstrip(" |…")
    if "…" in nome and voluto == piatto(corta(e["riga"])).rstrip(" |…"):   # ricopiata com'era nell'elenco, con le caselle lunghe accorciate
        return True
    return bool(re.search(r"\w", voluto)) and (riga == voluto or len(voluto) >= 70 and riga.startswith(voluto) or voluto in riga.split(" | ") or
                             " | " in voluto and riga.startswith(voluto))


def corta(riga: str) -> str:
    """Una riga da far leggere all'AI. Trenta righe con la colonna «Note» piena erano 120.000 lettere, e i pulsanti finivano fuori dall'elenco."""
    if len(riga) <= _LUNGA:
        return riga
    caselle = [c if len(c) <= 100 else c[:99].rstrip() + "…" for c in riga.split(" | ")]
    riga = " | ".join(caselle)
    return riga if len(riga) <= 2 * _LUNGA else riga[:2 * _LUNGA - 1].rstrip() + "…"


def casella_giusta(e: dict, nome: str, tutti: list[dict]) -> dict:
    """Di una riga, la casella che si chiama cosi' (per scrivere proprio li'); se no la riga."""
    voluto = piatto(nome)
    sue = [c for c in tutti if c.get("cella") == e.get("id") and piatto(c["n"]) == voluto] if e.get("id") and voluto != piatto(e["n"]) else []
    return sue[0] if len(sue) == 1 else e


# ------------------------------------------------------------------ quelle che adesso non si vedono

def _in_disparte(lavoro, secondi: float):
    """Chiede a un programma qualcosa che puo' durare (una tabella di centomila caselle): se non risponde in tempo si va avanti senza."""
    esito: list = []
    filo = threading.Thread(target=lambda: esito.append(_prova(lavoro)), daemon=True)
    filo.start()
    filo.join(secondi)
    return esito[0] if esito else None


def _prova(lavoro):
    try:
        return lavoro()
    except Exception:  # noqa: BLE001 - il programma non sa rispondere: e' come se non ci fosse niente
        return None


def _parola_rara(cercato: str) -> str:
    """Quella da chiedere al programma, fra piu' d'una: un numero, o la piu' lunga."""
    return max(cercato.split(), key=lambda p: (any(c.isdigit() for c in p), len(p)), default="")


def _testo_riga(U, auto, riga) -> str:
    figli = riga.FindAll(U.TreeScope_Children, auto.CreateTrueCondition())
    testi = []
    for i in range(min(figli.Length, 40)):
        f = figli.GetElement(i)
        if f.CurrentControlType in (U.UIA_HeaderControlTypeId, U.UIA_HeaderItemControlTypeId):
            continue
        v = f.GetCurrentPropertyValueEx(U.UIA_ValueValuePropertyId, True)
        testo = " ".join((v if isinstance(v, str) else f.CurrentName or "").split())
        testi.append("" if testo in _VUOTE else testo)
    while testi and not testi[-1]:
        testi.pop()
    return " | ".join(t or "–" for t in testi) if any(testi) else " ".join((riga.CurrentName or "").split())


def _fuori_vista(finestra: int, cercato: str, quante: int):
    """[(testo della riga, l'elemento di Windows)] fra le righe che ci sono ma non si vedono (WinForms e gli elenchi di sempre le dicono tutte)."""
    from . import elementi
    U, auto, _u = elementi._uia()
    parola = _parola_rara(cercato)
    if not parola:
        return []
    contiene = lambda quale: auto.CreatePropertyConditionEx(quale, parola, 3)  # noqa: E731 - senza guardare le maiuscole, anche in mezzo
    tipi = auto.CreateOrCondition(auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_DataItemControlTypeId), auto.CreateOrCondition(
        auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_ListItemControlTypeId), auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_TextControlTypeId)))
    trovati = elenchi_grandi.tutti(U, auto, finestra, auto.CreateAndCondition(auto.CreateAndCondition(
        auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, True), tipi), auto.CreateOrCondition(contiene(U.UIA_ValueValuePropertyId), contiene(U.UIA_NamePropertyId))))
    out, viste = [], set()
    for e in trovati[:200]:
        riga = e if e.CurrentControlType == U.UIA_ListItemControlTypeId else auto.ControlViewWalker.GetParentElement(e)
        testo = _testo_riga(U, auto, riga) if riga else ""
        if testo and testo not in viste and parole_in(cercato, testo) and " | " in testo:
            viste.add(testo)
            out.append((testo, e))
            if len(out) >= quante:
                break
    return out


def _a_pagine(finestra: int, cercato: str, secondi: float) -> bool:
    """Le tabelle che dicono solo le righe in vista (WPF e i programmi nuovi): si scorre una pagina alla volta, senza mouse, finche' compare. Se non c'e'
    si rimette dov'era. True = adesso si vede."""
    from . import elementi
    U, auto, _u = elementi._uia()
    tipi = None
    for t in (U.UIA_DataGridControlTypeId, U.UIA_ListControlTypeId, U.UIA_TableControlTypeId):
        c = auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, t)
        tipi = c if tipi is None else auto.CreateOrCondition(tipi, c)
    tabelle, fine = elenchi_grandi.tutti(U, auto, finestra, auto.CreateAndCondition(tipi, auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False))), time.time() + secondi
    scritte = auto.CreatePropertyConditionEx(U.UIA_NamePropertyId, _parola_rara(cercato), 3)
    for t in tabelle[:6]:
        p = t.GetCurrentPattern(U.UIA_ScrollPatternId)
        if not p:
            continue
        scorre = p.QueryInterface(U.IUIAutomationScrollPattern)
        if not scorre.CurrentVerticallyScrollable:
            continue
        era = scorre.CurrentVerticalScrollPercent
        scorre.SetScrollPercent(-1, 0)
        while time.time() < fine:
            time.sleep(0.05)
            vista = t.FindAll(U.TreeScope_Descendants, scritte)
            for k in range(min(vista.Length, 60)):
                riga = auto.ControlViewWalker.GetParentElement(vista.GetElement(k))
                if riga and parole_in(cercato, _testo_riga(U, auto, riga)):
                    return True
            if scorre.CurrentVerticalScrollPercent >= 99.9:
                break
            scorre.Scroll(2, 3)   # fermo di lato, una pagina in giu'
        scorre.SetScrollPercent(-1, era)
    return False


def _continua(finestra: int) -> bool:
    from . import elementi
    U, auto, _u = elementi._uia()
    in_vista = lambda si: auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, not si)  # noqa: E731
    di_tipo = lambda *quali: functools.reduce(auto.CreateOrCondition, [auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, t) for t in quali])  # noqa: E731
    contenitori = elenchi_grandi.tutti(U, auto, finestra, auto.CreateAndCondition(di_tipo(U.UIA_DataGridControlTypeId, U.UIA_TableControlTypeId, U.UIA_ListControlTypeId), in_vista(True)))
    for t in contenitori[:6]:
        p = t.GetCurrentPattern(U.UIA_ScrollPatternId)
        if p and p.QueryInterface(U.IUIAutomationScrollPattern).CurrentVerticallyScrollable:
            return True
        if t.CurrentControlType != U.UIA_ListControlTypeId and t.FindFirst(U.TreeScope_Descendants, auto.CreateAndCondition(di_tipo(U.UIA_DataItemControlTypeId), in_vista(False))):
            return True
    return False


def continua(finestra: int) -> bool:
    """Una tabella di questa finestra ha altre righe oltre a quelle in vista?"""
    from .strato import mac
    return bool(finestra) and not mac.altrove() and bool(_in_disparte(lambda: _continua(finestra), 1.5))


def nascoste(finestra: int, cercato: str, quante: int = 8, scorri: bool = True) -> tuple[list[str], bool, bool]:
    """(le righe che ci sono ma non si vedono, True se la tabella adesso e' scorsa fin li' e va riletta, True se si e' fatto in tempo a guardarla tutta:
    «non c'e'» e «non ho finito di guardare» non sono la stessa cosa)."""
    from .strato import mac
    if mac.altrove() or not finestra or len(cercato.strip()) < 2:
        return [], False, True
    lunghi = _in_disparte(lambda: [elenchi_grandi.cerca(e, cercato, quante) for e in elenchi_grandi.trova(finestra)], elenchi_grandi.TEMPO_CERCA + 10)
    if trovate := [t for quelle, _tutto in lunghi or [] for t, _i in quelle]:
        return trovate[:quante], False, all(tutto for _quelle, tutto in lunghi)
    if lunghi is None or any(not tutto for _quelle, tutto in lunghi):   # un elenco lungo non si rilegge anche nell'altro modo: ci metterebbe minuti
        return [], False, False
    if lunghi:
        return [], False, True
    if griglie.di_qt(finestra):   # un elenco a una colonna: le voci che non si vedono non le dice nessuno
        return [], *(_in_disparte(lambda: griglie.sfoglia(finestra, lambda t: parole_in(cercato, t)), 14.0) or (False, False) if scorri else (False, True))
    righe = _in_disparte(lambda: [t for t, _e in _fuori_vista(finestra, cercato, quante)], 4.0)
    if righe or not scorri:
        return righe or [], False, righe is not None
    return [], bool(_in_disparte(lambda: _a_pagine(finestra, cercato, 4.0), 5.0)), righe is not None


def porta_in_vista(finestra: int, nome: str) -> bool:
    """Una riga che non si vede, chiamata per nome: la si sceglie, e la tabella ci va da sola. True = la finestra va riletta."""
    from .strato import mac
    if mac.altrove() or not finestra or len(nome.strip()) < 2:
        return False
    voluto = nome.split(" | ")[0] if " | " in nome else nome

    def lavoro() -> bool:
        from . import elementi
        if any(elenchi_grandi.porta(e, nome) for e in elenchi_grandi.trova(finestra)):
            return True
        if griglie.di_qt(finestra):
            return griglie.sfoglia(finestra, lambda t: si_chiama({"riga": t}, nome), 3.0)[0]
        trovate = _fuori_vista(finestra, voluto, 3)
        giuste = [(t, e) for t, e in trovate if si_chiama({"riga": t}, nome)]
        if len(giuste) != 1:
            return False if trovate else _a_pagine(finestra, voluto, 4.0)
        U, _auto, _u = elementi._uia()
        e = giuste[0][1]
        for quale, come in (("ScrollItem", lambda p: p.ScrollIntoView()), ("LegacyIAccessible", lambda p: p.Select(3)), ("SelectionItem", lambda p: p.Select())):
            p = e.GetCurrentPattern(getattr(U, f"UIA_{quale}PatternId"))
            if p and _prova(lambda: come(p.QueryInterface(getattr(U, f"IUIAutomation{quale}Pattern"))) or True):
                time.sleep(0.15)
                if not e.CurrentIsOffscreen:
                    return True
        return False
    return bool(_in_disparte(lavoro, 8.0))
