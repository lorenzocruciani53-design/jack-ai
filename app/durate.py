"""«Tre quarti d'ora» in una casella che vuole i minuti: 45 (27/12/2026).

Un'AI vera, da una lettera con cinque giochi: «una partita dura tre quarti d'ora», e in «Durata (minuti)» ha scritto 15. Quanti minuti fanno le parole lo conta l'app; di quale scheda parla la frase lo dice il titolo che ci
sta accanto. Si corregge solo se nella riga di quel titolo c'e' una durata sola. Solo regole, sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_PAROLE = {"un": 1, "una": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "dodici": 12, "quindici": 15, "venti": 20, "venticinque": 25, "trenta": 30,
           "trentacinque": 35, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50, "cinquantacinque": 55, "sessanta": 60, "settantacinque": 75, "novanta": 90, "cento": 100, "centoventi": 120}
_N = r"(?:\d{1,3}|" + "|".join(sorted(_PAROLE, key=len, reverse=True)) + ")"
_DURATA = re.compile(rf"\b(?:(?P<quarti>tre quarti|un quarto) d'ora|(?P<mezza>mezz'ora|mezza ora)|(?P<ore>un'|{_N} )(?:ora|ore)\b(?: e (?:(?P<emezza>mezza|mezzo)|(?P<equarto>un quarto|tre quarti)|(?P<emin>{_N})(?: minuti)?))?|(?P<min>{_N}) (?:minuti|min)\b)")
_MINUTI = re.compile(r"\b(?:minuti|min|minutes|minuten|minutos)\b")
_DURA = re.compile(r"\b(?:dura\w*|tempo|duration|time|dauer|duree)\b|^\W*(?:minuti|minutes)\W*$")


def _n(t: str) -> int:
    t = t.strip(" '")
    return int(t) if t.isdigit() else _PAROLE.get(t, 0)


def trova(testo) -> list[tuple[str, int]]:
    """[(«tre quarti d'ora», 45), …]"""
    fuori = []
    for m in _DURATA.finditer(liscio(str(testo or "")[:20_000]).replace("’", "'")):
        if m["quarti"]:
            v = 45 if m["quarti"].startswith("tre") else 15
        elif m["mezza"]:
            v = 30
        elif m["min"]:
            v = _n(m["min"])
        else:
            v = 60 * _n(m["ore"]) + (30 if m["emezza"] else {"un quarto": 15, "tre quarti": 45}.get(m["equarto"] or "", 0) if m["equarto"] else _n(m["emin"]) if m["emin"] else 0)
        if v:
            fuori.append((m[0], v))
    return fuori


def _di(titolo: str, documenti: dict) -> int:
    """I minuti scritti nella riga che parla proprio di quel titolo. 0 = non si sa."""
    nome, quanti = liscio(titolo).strip(" ."), set()
    if len(nome) < 4:
        return 0
    for testo in list((documenti or {}).values())[:60]:
        for riga in str(testo or "")[:40_000].splitlines():
            if len(riga) < 1500 and re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", liscio(riga)):
                quanti |= {v for _t, v in trova(riga)}
    return quanti.pop() if len(quanti) == 1 else 0


def correggi(campi: dict, documenti: dict) -> list[str]:
    """Una scheda {campo: valore}: la casella dei minuti. Torna che cosa ha cambiato."""
    chi = next((v for k, v in campi.items() if str(k).lower() != "riga" and isinstance(v, str) and re.search(r"[^\W\d_]{3}", v)), "")
    fatte = []
    for k, v in campi.items():
        piatto = liscio(str(k))[:80]
        if not _MINUTI.search(piatto) or not _DURA.search(piatto) or not re.fullmatch(r"\s*\d{1,4}\s*(?:min\w*)?\s*", str(v if v is not None else "")):
            continue
        if (giusto := _di(str(chi), documenti)) and int(re.search(r"\d+", str(v))[0]) != giusto:
            campi[k] = str(giusto)
            fatte.append(f"«{str(k)[:40]}» = {giusto} per «{str(chi)[:50]}» (c'era {str(v).strip()}): lo dice il documento")
    return fatte


def mancanti(elenco: dict, passi: list[dict], documenti: dict) -> list[str]:
    """Una scheda nuova riempita a gesti, col pulsante in fondo: i campi che il documento dice e la fila non ha. Li mette subito prima del primo clic dopo l'ultima cosa scritta."""
    from . import ha_risposto, numeri_del_documento   # solo qui: si appoggiano a questo
    scritti = [i for i, p in enumerate(passi) if p.get("fai") == "scrivi" and p.get("nome") and isinstance(p.get("testo"), str)]
    if len(scritti) < 2 or not passi or passi[-1].get("fai") != "clicca" or not ha_risposto.finale(str(passi[-1].get("nome") or "")):
        return []
    riga = {str(passi[i]["nome"]): passi[i]["testo"] for i in scritti}
    chi = next(iter(riga))
    if not any(v[0] in ("campo di testo", "cursore") and liscio(str(v[1])).strip(" .:") == liscio(chi).strip(" .:") and not str(v[2] or "").strip() for v in (elenco or {}).values()):
        return []   # il titolo c'era gia': e' una scheda che c'e', e il resto non si tocca
    prima = set(riga)
    fatte = numeri_del_documento.riempi(elenco, [riga], documenti)
    passi[scritti[-1] + 1:scritti[-1] + 1] = [{"fai": "scrivi", "nome": k, "testo": v} for k, v in riga.items() if k not in prima]
    return fatte


def nei_passi(passi: list[dict], documenti: dict, detto: str = "") -> list[str]:
    """Una fila che riempie una scheda sola: gli stessi conti."""
    campi, dove, fatte = {}, {}, []
    for p in passi:
        if isinstance(p, dict) and isinstance(p.get("testo"), str) and p.get("nome"):
            campi.setdefault(str(p["nome"]), p["testo"])
            dove.setdefault(str(p["nome"]), p)
    prima = dict(campi)
    from . import numeri_del_documento   # solo qui: si appoggia a questo
    fatte = correggi(campi, documenti) + numeri_del_documento.correggi(campi, documenti, detto) if len(campi) > 1 else []
    for k, v in campi.items():
        if v != prima[k]:
            dove[k]["testo"] = v
    return fatte
