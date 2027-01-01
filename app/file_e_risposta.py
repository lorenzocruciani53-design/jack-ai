"""Nel PDF c'e' scritto «Sarti: 1.650 euro», e nella risposta «Sarti: 2.040 euro» (1/1/2027).

Provando Jack con un'AI vera: il file l'aveva creato coi prezzi presi com'erano, poi aveva rifatto il conto, e quello giusto l'ha detto solo in chat. L'utente il foglio lo fa vedere a un altro, e li' il prezzo e' sbagliato.
Qui si guarda l'ultimo file creato in questa richiesta: per ogni riga della risposta con un nome e una sola cifra di soldi, la riga del file con quel nome deve avere la stessa cifra. Se ne ha un'altra, e quella della risposta
nel file non c'e' da nessuna parte, si chiede di rifare il file. Una volta sola. Solo regole, sta sul server."""
from __future__ import annotations

import json
import re

from .quale_riga import liscio

_SOLDI = re.compile(r"(?<![\w.,])(?:€\s?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:,\d{1,2})?)|(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,7}(?:,\d{1,2})?)\s?(?:€|euro\b))(?!\d)", re.I)
_RIGA = re.compile(r"\s{0,6}(?:\||[-•*–]\s|\d{1,2}[.)]\s)")
_CORTE = frozenset("il lo la i gli le di del della dei un una e con per totale prezzo costo ditta impresa studio signor signora".split())


def _soldi(t: str) -> list[float]:
    return [float((a or b).replace(".", "").replace(",", ".")) for a, b in _SOLDI.findall(t)]


def _righe_del_file(argomenti: dict) -> list[str]:
    """Il contenuto di crea_file, una riga per volta: le righe delle tabelle con le celle unite."""
    fuori: list[str] = []

    def dentro(x, fondo: int = 0) -> None:
        if fondo > 6 or len(fuori) > 3000:
            return
        if isinstance(x, str):
            fuori.extend(x[:60_000].split("\n"))
        elif isinstance(x, dict):
            if x and all(not isinstance(v, (list, dict)) for v in x.values()) and not {"testo", "titolo"} & set(x):
                fuori.append(" | ".join(map(str, x.values())))
            else:
                for v in x.values():
                    dentro(v, fondo + 1)
        elif isinstance(x, list):
            if x and all(not isinstance(v, (list, dict)) for v in x):
                fuori.append(" | ".join(map(str, x)))
            else:
                for v in x:
                    dentro(v, fondo + 1)
    for k in ("sezioni", "righe", "testo", "contenuto", "tabella", "fogli"):
        dentro(argomenti.get(k))
    return [r for r in fuori if r.strip()]


def l_ultimo(stato: dict) -> tuple[str, list[str]] | None:
    """(il titolo, le righe) dell'ultimo crea_file riuscito dopo l'ultima richiesta."""
    from .ragionamento import fallito
    esiti, trovato = {}, None
    for m in reversed(stato.get("messages") or []):
        if not isinstance(m, dict):
            continue
        if m.get("role") == "tool":
            esiti[m.get("tool_call_id")] = str(m.get("content") or "")
        for c in reversed(m.get("tool_calls") or []):
            f = (c or {}).get("function") or {}
            esito = esiti.get(c.get("id"), "") if isinstance(c, dict) else ""
            if f.get("name") != "crea_file" or " creato" not in esito[:80] or fallito("crea_file", esito):
                continue
            try:
                a = json.loads(f.get("arguments") or "{}", strict=False)
            except ValueError:
                return None
            if isinstance(a, dict):
                trovato = str(a.get("titolo") or a.get("nome") or "il file"), _righe_del_file(a)
                return trovato if trovato[1] else None
    return trovato


def _nome(riga: str) -> list[str]:
    """Le parole del nome con cui comincia una riga: «| **Nuova Tinta** | 1.969 euro |» → nuova, tinta."""
    r = re.sub(r"^\s*(?:\||[-•*–]\s|\d{1,2}[.)]\s)+\s*", "", re.sub(r"[*_`]", "", riga))
    testa = re.split(r"\s*(?:\||:|\s[–—-]\s|,|\()", r, maxsplit=1)[0]
    parole = [p for p in re.findall(r"[^\W\d_]{2,}", liscio(testa)) if p not in _CORTE]
    return parole if 1 <= len(parole) <= 5 and any(len(p) > 3 for p in parole) else []


def manca(stato: dict, risposta) -> str:
    if stato.get("file_e_risposta") or not isinstance(risposta, str) or not (f := l_ultimo(stato)):
        return ""
    titolo, righe = f
    tutti = {x for r in righe for x in _soldi(r)}
    if not tutti:
        return ""
    liscie, diversi = [(set(re.findall(r"[^\W\d_]{2,}", liscio(r))), _soldi(r)) for r in righe], []
    for r in risposta[:20_000].split("\n"):
        if not _RIGA.match(r) or len(detti := set(_soldi(r))) != 1 or not (nome := _nome(r)) or (detto := next(iter(detti))) in tutti:
            continue
        sue = [s for p, s in liscie if set(nome) <= p and s]
        if len(sue) == 1 and len(set(sue[0])) == 1:
            diversi.append((" ".join(nome).title(), sue[0][0], detto))
    if not diversi or len(diversi) > 12:
        return ""
    stato["file_e_risposta"] = True
    bello = lambda v: f"{v:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".").removesuffix(",00")  # noqa: E731
    return (f"nel file che hai creato («{titolo[:80]}») e nella risposta ci sono due cifre diverse: " + "; ".join(f"{n}, nel file {bello(a)} euro e nella risposta {bello(b)}" for n, a, b in diversi)
            + ". Guarda nei documenti qual e' quella giusta. Se e' quella della risposta, rifai il file intero con crea_file, con lo stesso titolo e le cifre giuste (e in ordine, se l'utente l'ha chiesto); se e' quella del file, correggi la risposta")
