"""Ordini semplici sul PC ("metti la luminosità a 0") riconosciuti senza passare dal modello AI:
si eseguono subito, senza attese e senza consumare richieste gratuite. Si riconosce solo la
frase intera: tutto cio' che non e' chiaro al 100% passa al modello come sempre."""
from __future__ import annotations

import re

_INIZIO = r"^(?:(?:ehi|ciao)\s+)?(?:jack[\s,]+)?(?:(?:per favore|per piacere)[\s,]+)?(?:(?:mi\s+)?(?:puoi|potresti)\s+)?"
_FINE = r"(?:[\s,]+(?:per favore|per piacere|grazie))?[\s.!?]*$"
_VERBO = r"(?:metti(?:mi)?|imposta(?:mi)?|porta(?:mi)?|abbassa(?:mi)?|alza(?:mi)?|regola(?:mi)?|mettere|impostare|portare|abbassare|alzare)\s+"
_DEL_PC = r"(?:\s+(?:del(?:lo)?|sul|nel)\s+(?:mio\s+)?(?:computer|pc|schermo|portatile))?"
_LIVELLO = re.compile(
    _INIZIO + _VERBO + r"(?:la\s+|il\s+)?(luminosit[aà]|volume)" + _DEL_PC +
    r"\s+(?:a|al|all')\s*(\d{1,3}|zero|met[aà]|massimo)\s*(?:%|per\s*cento)?" + _DEL_PC + _FINE, re.I)
_SILENZIO = re.compile(
    _INIZIO + r"(?:togli(?:mi)?\s+(?:l'\s*audio|il\s+volume|il\s+suono)|silenzia|muta)" + _DEL_PC + _FINE, re.I)
_APRI = re.compile(
    _INIZIO + r"(?:apri(?:mi)?|avvia(?:mi)?|aprire|avviare)\s+(?:(?:la|il|lo)\s+|l'\s*)?"
    r"(calcolatrice|blocco note|notepad|paint|esplora file|esplora risorse|spotify|word|excel|powerpoint)" + _DEL_PC + _FINE, re.I)
_PAROLE = {"zero": 0, "meta": 50, "metà": 50, "massimo": 100}


def riconosci(messaggio: str) -> tuple[str, dict] | None:
    """(strumento, argomenti) se il messaggio e' un ordine semplice, altrimenti None."""
    t = " ".join((messaggio or "").replace("’", "'").split())
    if not t or len(t) > 100:
        return None
    m = _LIVELLO.match(t)
    if m:
        grezzo = m.group(2).lower()
        valore = _PAROLE.get(grezzo)
        if valore is None:
            valore = int(grezzo)
        if valore > 100:
            return None
        cosa = "volume" if m.group(1).lower() == "volume" else "luminosita"
        return "pc_imposta", {"cosa": cosa, "valore": valore}
    if _SILENZIO.match(t):
        return "pc_imposta", {"cosa": "volume", "valore": 0}
    m = _APRI.match(t)
    if m:
        return "pc_avvia_programma", {"nome": m.group(1)}
    return None
