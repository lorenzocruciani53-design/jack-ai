"""Pulsanti e campi veri della finestra in primo piano, letti con le funzioni di accessibilita'
di Windows (quelle degli screen reader): Jack clicca il nome giusto invece di indovinare la
posizione da un'immagine. Si legge solo la finestra che l'utente ha davanti, e solo quando
serve: niente resta salvato.
"""
from __future__ import annotations

import os
import re
import time

MASSIMO = 120
TIPI = {
    "Button": "pulsante", "SplitButton": "pulsante", "Edit": "campo di testo", "Document": "area di testo",
    "Hyperlink": "link", "ListItem": "voce di elenco", "TreeItem": "voce", "MenuItem": "voce di menu",
    "TabItem": "scheda", "CheckBox": "casella", "RadioButton": "scelta", "ComboBox": "menu a tendina",
}
_ultimi: list[dict] = []  # l'ultimo elenco mostrato: i numeri si riferiscono a questo


class Errore(Exception):
    pass


def _interroga(altri: tuple = (), limite: int = 600) -> dict:
    """Separata per le prove: qui si parla davvero con Windows."""
    if os.name != "nt":
        raise Errore("Funziona solo su Windows: usa pc_guarda_schermo.")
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
    auto = comtypes.client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation)
    radice = auto.ElementFromHandle(u.GetForegroundWindow())
    cache = auto.CreateCacheRequest()
    for proprieta in (U.UIA_NamePropertyId, U.UIA_ControlTypePropertyId, U.UIA_BoundingRectanglePropertyId,
                      U.UIA_IsPasswordPropertyId):
        cache.AddProperty(proprieta)
    condizione = None
    for nome in (*TIPI, *altri):
        c = auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{nome}ControlTypeId"))
        condizione = c if condizione is None else auto.CreateOrCondition(condizione, c)
    visibili = auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)
    trovati = radice.FindAllBuildCache(U.TreeScope_Descendants, auto.CreateAndCondition(condizione, visibili), cache)
    tipi = {getattr(U, f"UIA_{nome}ControlTypeId"): nome for nome in (*TIPI, *altri)}
    elementi = []
    for i in range(min(trovati.Length, limite)):
        e = trovati.GetElement(i)
        r = e.CachedBoundingRectangle
        if r.right - r.left >= 4 and r.bottom - r.top >= 4:
            elementi.append({"n": e.CachedName or "", "t": tipi.get(e.CachedControlType, "?"),
                             "x": (r.left + r.right) // 2, "y": (r.top + r.bottom) // 2,
                             "p": bool(e.CachedIsPassword)})
    return {"finestra": radice.CurrentName or "", "elementi": elementi}


def leggi(filtro: str = "") -> tuple[str, str]:
    """Elenco numerato di quello che si puo' toccare nella finestra in primo piano."""
    try:
        dati = _interroga()
        if len(dati["elementi"]) < 3:  # i browser preparano l'elenco solo alla prima richiesta
            time.sleep(0.6)
            dati = _interroga()
    except Errore:
        raise
    except Exception as e:  # finestre protette, chiuse nel frattempo, componenti mancanti
        raise Errore("Questa finestra non si lascia leggere: usa pc_guarda_schermo.") from e
    cercato = filtro.strip().lower()
    scelti = [e for e in dati["elementi"] if (e["n"] or e["t"] in ("Edit", "Document", "ComboBox"))
              and (not cercato or cercato in e["n"].lower())]
    _ultimi[:] = scelti[:MASSIMO]
    if not _ultimi:
        cosa = f"con «{filtro}» nel nome" if cercato else "da toccare"
        raise Errore(f"In «{dati['finestra']}» non trovo niente {cosa}: usa pc_guarda_schermo.")
    righe = [f"{i}. {TIPI.get(e['t'], e['t'])}: {e['n'][:80] or '(senza nome)'}" + (" [password]" if e["p"] else "")
             for i, e in enumerate(_ultimi, 1)]
    if len(scelti) > MASSIMO:
        righe.append(f"… altri {len(scelti) - MASSIMO}: chiedi di nuovo con «cerca».")
    return (f"Finestra «{dati['finestra']}». Per cliccare usa pc_clicca_elemento con numero e nome.\n"
            + "\n".join(righe)), f"Letti i pulsanti di «{dati['finestra'][:60]}»"


def _nome_pulito(nome) -> str:
    """Il nome come compare nell'elenco, anche se Jack ha copiato il numero o il tipo («3. pulsante: Invia»)."""
    n = str(nome or "").replace("(senza nome)", "").replace("[password]", "").strip()
    tipi = "|".join(sorted({re.escape(t) for t in TIPI.values()}, key=len, reverse=True))
    return re.sub(rf"(?i)^\s*(?:\d+\.\s*)?(?:{tipi})\s*:\s*", "", n).strip()


def elemento(numero, nome: str) -> dict:
    """L'elemento scelto, riletto adesso: se la finestra e' cambiata non si clicca alla cieca."""
    nome = _nome_pulito(nome)[:80]
    try:
        scelto = _ultimi[int(numero) - 1] if int(numero) >= 1 else None
    except (IndexError, TypeError, ValueError):
        scelto = None
    if not scelto or scelto["n"][:80].strip() != nome:
        # Numero sbagliato (o le coordinate al posto del numero) ma nome chiaro: si usa l'unico con quel nome.
        uguali = [e for e in _ultimi if nome and e["n"][:80].strip() == nome]
        if not uguali and len(nome) >= 3:
            uguali = [e for e in _ultimi if e["n"].lower().startswith(nome.lower())]
        scelto = uguali[0] if len(uguali) == 1 else None
    if not scelto:
        raise Errore("Numero e nome non corrispondono all'ultimo elenco: chiama di nuovo pc_elementi e usa il numero "
                     "a sinistra e il nome dopo i due punti.")
    try:
        adesso = [e for e in _interroga()["elementi"] if e["n"] == scelto["n"] and e["t"] == scelto["t"]]
    except Errore:
        raise
    except Exception as e:
        raise Errore("La finestra e' cambiata: chiama di nuovo pc_elementi.") from e
    if not adesso:
        raise Errore("Quel comando non c'e' piu': la finestra e' cambiata, chiama di nuovo pc_elementi.")
    return min(adesso, key=lambda e: abs(e["x"] - scelto["x"]) + abs(e["y"] - scelto["y"]))
