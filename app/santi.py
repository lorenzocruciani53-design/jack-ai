"""«Che santo è oggi?», «onomastico di Lorenzo», «quando è San Gennaro», «che santo è il 12 marzo» (1/1/2027).

santi.json viene dai calendari di Wikipedia italiana. Gli onomastici ci sono solo se il calendario li conferma: gli altri nomi li lascia all'AI."""
from __future__ import annotations

import json
import pathlib
import re
from datetime import date, datetime, timedelta
from functools import lru_cache

_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()
_GIORNI = "lunedì martedì mercoledì giovedì venerdì sabato domenica".split()
_M = "|".join(_MESI)
# Chi ha due santi importanti: si dicono tutti e due
_ANCHE = {"giovanni": ("12-27", "San Giovanni evangelista"), "teresa": ("10-15", "Santa Teresa d'Avila"), "antonio": ("1-17", "Sant'Antonio abate"), "vincenzo": ("9-27", "San Vincenzo de' Paoli"), "caterina": ("11-25", "Santa Caterina d'Alessandria"),
          "maria": ("8-15", "l'Assunzione")}
_QUANDO = re.compile(r"(?:(?:quand'è|quando (?:è|si festeggia|cade|ricorre|viene)|che giorno (?:è|cade)|data|qual è la data) )?(?:l')?onomastico (?:di |del nome |dei |delle |della |del |dell')?([a-zà-ù]{3,14})|(?:i |le )?([a-zà-ù]{3,14}) quando (?:fa|festeggia|ha) l'onomastico|quando (?:fa|festeggia|ha) l'onomastico ([a-zà-ù]{3,14})")
_CHE_SANTO = re.compile(rf"(?:(?:che|quale) sant[oi] (?:è|si festeggia|si festeggiano|c'è|cade|sono)|(?:il )?sant[oi] (?:di|del giorno(?: di)?)|chi si festeggia|(?:di )?chi è l'onomastico|onomastico(?: di)?|onomastici di)(?: (oggi|domani|dopodomani|ieri|(?:il |l')?(\d{{1,2}}|primo|1º|1°) ({_M})))?|(?:il )?santo del giorno")
_UN_SANTO = re.compile(r"(?:quando (?:è|si festeggia|cade|ricorre)|quand'è|che giorno (?:è|cade)) (?:la festa di )?((?:san|santo|santa|sant'|santi) ?[a-zà-ù' ]{3,30})")


def _il(g: int) -> str:
    return "l'" if g in (8, 11) else "il "


@lru_cache(maxsize=1)
def _dati() -> dict:
    return json.loads((pathlib.Path(__file__).parent / "santi.json").read_text(encoding="utf-8"))


def _detto(chiave: str, oggi: date) -> str:
    m, g = map(int, chiave.split("-"))
    try:
        d = date(oggi.year, m, g)
        if d < oggi:
            d = date(oggi.year + 1, m, g)
    except ValueError:
        return f"è il **{g} {_MESI[m - 1]}**."
    quando = "oggi" if d == oggi else "domani" if d == oggi + timedelta(days=1) else ""
    coda = quando or (f"quest'anno {_GIORNI[d.weekday()]}" if d.year == oggi.year else f"la prossima volta {_GIORNI[d.weekday()]}")
    return f"è {_il(g)}**{g}{'°' if g == 1 else ''} {_MESI[m - 1]}**, {coda}."


def _del_giorno(g: date, oggi: date) -> str:
    veri, altri = _dati()["giorni"][f"{g.month}-{g.day}"]
    if not veri and not altri:
        return ""
    quando = {0: "Oggi", 1: "Domani", -1: "Ieri"}.get((g - oggi).days, "")
    data = f"{g.day}{'°' if g.day == 1 else ''} {_MESI[g.month - 1]}"
    testa = f"{quando}, {data}" if quando else f"Il {data}" if g.day not in (8, 11) else f"L'{data}"
    capo, resto = ("; ".join(veri), altri) if veri else (altri[0][0].upper() + altri[0][1:], altri[1:])
    return f"{testa}: **{capo}**." + (f" Si ricordano anche {', '.join(resto[:4])}." if resto else "")


def risposta(testo, adesso: datetime) -> str:
    if not isinstance(testo, str) or not 8 <= len(testo) <= 80 or not re.search(r"(?i)sant|onomastic|\bsan\b|festeggia", testo):
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,").lower()
    oggi = adesso.date()
    if (m := _CHE_SANTO.fullmatch(t)) and not (t.startswith("onomastico") and not m[1]):
        if m[2]:
            n = int(m[2]) if m[2].isdigit() else 1
            try:
                g = date(2028, _MESI.index(m[3]) + 1, n)   # bisestile: c'e' anche il 29 febbraio
            except ValueError:
                return ""
            return _del_giorno(g, oggi)
        return _del_giorno(oggi + timedelta(days={"domani": 1, "dopodomani": 2, "ieri": -1}.get(m[1] or "", 0)), oggi)
    if m := _QUANDO.fullmatch(t):
        nome = (m[1] or m[2] or m[3])
        if not (k := _dati()["nomi"].get(nome)):
            return ""
        in_piu = _ANCHE.get(nome)
        return f"L'onomastico di {nome.capitalize()} {_detto(k, oggi)}" + (
            f" Molti lo festeggiano {_il(int(in_piu[0].split('-')[1]))}{int(in_piu[0].split('-')[1])} {_MESI[int(in_piu[0].split('-')[0]) - 1]}, {in_piu[1]}." if in_piu else "")
    if m := _UN_SANTO.fullmatch(t):
        chi = re.sub(r"\s+", " ", m[1]).replace("sant' ", "sant'")
        if " e " in chi and not chi.startswith("santi"):
            return ""
        nome = re.sub(r"^(?:san|santo|santa) |^sant'", "", chi)
        if k := _dati()["nomi"].get(nome):   # di san Giovanni o san Valentino ce ne sono tanti: quello che tutti intendono
            return f"{chi.split(nome)[0].capitalize()}{nome.capitalize()} {_detto(k, oggi)}"
        trovati = [(k, s) for k, (veri, altri) in _dati()["giorni"].items() for s in (*veri, *altri) if re.match(rf"{re.escape(chi)}(?:$|[ ,])", s.lower())]
        esatti = [x for x in trovati if x[1].lower() == chi] or trovati
        if len({k for k, _s in esatti}) != 1:
            return ""
        k, s = esatti[0]
        return f"{s[0].upper()}{s[1:]} {_detto(k, oggi)}"
    return ""
