"""Il codice fiscale lo calcola il programma: l'AI sbagliava la lettera di controllo o il codice del comune (31/12/2026).

I codici dei comuni (comuni_catasto.json) vengono da Wikidata, licenza CC0; i nomi portati da due comuni diversi non ci sono."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_LETTERA_MESE = "ABCDEHLMPRST"
_DISPARI = {**dict(zip("0123456789", (1, 0, 5, 7, 9, 13, 15, 17, 19, 21))),
            **dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8, 12, 14, 16, 10, 22, 25, 24, 23)))}
_PARTICELLE = frozenset("de di da del della dello degli dei dal dalla dall d la lo li le van von el al san santa".split())


def _lettere(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.upper()) if "A" <= c <= "Z")


def _chiave(t: str) -> str:
    return " ".join(re.sub(r"[^a-z]+", " ", "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))).split())


@lru_cache(maxsize=1)
def _comuni() -> dict[str, str]:
    return {_chiave(n): c for n, c in json.loads((Path(__file__).parent / "comuni_catasto.json").read_text(encoding="utf-8")).items()}


def _tre(t: str, nome: bool = False) -> str:
    cons, voc = [c for c in t if c not in "AEIOU"], [c for c in t if c in "AEIOU"]
    if nome and len(cons) > 3:
        cons = [cons[0], cons[2], cons[3]]
    return "".join((cons + voc + ["X"] * 3)[:3])


def controllo(quindici: str) -> str:
    return chr(65 + sum(_DISPARI[c] if i % 2 == 0 else int(c) if c.isdigit() else ord(c) - 65 for i, c in enumerate(quindici)) % 26)


def calcola(cognome: str, nome: str, nato: date, donna: bool, luogo: str) -> str:
    """ValueError se il comune non si trova."""
    if not (codice := _comuni().get(_chiave(luogo))):
        raise ValueError("comune non trovato")
    q = f"{_tre(_lettere(cognome))}{_tre(_lettere(nome), True)}{nato.year % 100:02d}{_LETTERA_MESE[nato.month - 1]}{nato.day + (40 if donna else 0):02d}{codice}"
    return q + controllo(q)


_CHIEDE = re.compile(r"(?i)\A\s{0,5}(?:il )?codice fiscale (?:di|per)\s+|\b(?:calcol\w+|dammi|fammi|trov\w+|dimmi|qual\s?[eè]|genera\w*|mi serve|scrivi\w*)\b[^.?!\n]{0,40}\bcodice fiscale (?:di|per)\s+")
_DATI = re.compile(r"(?i)\A([^\W\d_][^\W\d_'’]*(?: [^\W\d_][^\W\d_'’]*){1,4}),? (?:che )?(?:[eè] )?(nat[oa]) (?:nel comune di|ad|a|in) ([^\d,(]{2,40}?)(?: ?\([a-z]{2}\))?,? (?:il |l['’] ?|in data )?(\d{1,2})(?:°|º)?(?: (?:di )?([a-z]+) (?:del )?|[/.-](\d{1,2})[/.-])((?:19|20)\d\d)\b")
_DATI_2 = re.compile(r"(?i)\A([^\W\d_][^\W\d_'’]*(?: [^\W\d_][^\W\d_'’]*){1,4}),? (?:che )?(?:[eè] )?(nat[oa]) (?:il |l['’] ?)?(\d{1,2})(?:°|º)?(?: (?:di )?([a-z]+) (?:del )?|[/.-](\d{1,2})[/.-])((?:19|20)\d\d),? (?:nel comune di|ad|a|in) ([^\d,(.?!]{2,40})")


def risposta(testo) -> str:
    """«Calcolami il codice fiscale di Mario Rossi nato a Roma il 3 marzo 1985». "" = non e' questo, o manca qualcosa: ci pensa l'AI."""
    if not isinstance(testo, str) or len(testo) > 300 or not (inizio := _CHIEDE.search(testo)):
        return ""
    resto = " ".join(testo[inizio.end():].split())
    if m := _DATI.match(resto):
        chi, nat, luogo, g, mese, n_mese, anno = m.groups()
    elif m := _DATI_2.match(resto):
        chi, nat, g, mese, n_mese, anno, luogo = m.groups()
    else:
        return ""
    luogo = re.sub(r"(?i)\s+(?:per favore|grazie)$", "", luogo.strip())
    try:
        nato = date(int(anno), _MESI.index(mese.lower()) + 1 if mese else int(n_mese), int(g))
        parti = chi.split()
        taglio = next((i for i, p in enumerate(parti) if i and _chiave(p.split("'")[0].split("’")[0]) in _PARTICELLE), len(parti) - 1)
        nome, cognome = " ".join(parti[:taglio]), " ".join(parti[taglio:])
        codice = calcola(cognome, nome, nato, nat.lower() == "nata", luogo)
    except ValueError:
        return ""
    return (f"Il codice fiscale è **{codice}**.\n\nL'ho calcolato con nome «{nome}», cognome «{cognome}», {'donna' if nat.lower() == 'nata' else 'uomo'}, {nato.day} {_MESI[nato.month - 1]} {nato.year}, {luogo}. "
            "Quello che vale è sulla tessera sanitaria: in pochi casi l'Agenzia delle Entrate ne assegna uno diverso, quando due persone avrebbero lo stesso.")
