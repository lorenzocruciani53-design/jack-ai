"""«Quanti abitanti ha Torino», «CAP di Lecce», «a che altitudine è Cortina», «quanto dista Roma da Milano in linea d'aria» (1/1/2027).

comuni_dati.json: 7.896 comuni, posizione, altezza e abitanti da Wikidata (dati ISTAT al 31/7/2026), CAP solo dove due fonti dicono lo stesso. I chilometri di strada no: li dice chi cerca."""
from __future__ import annotations

import json
import math
import pathlib
import re
import unicodedata
from functools import lru_cache
from typing import NamedTuple


class Comune(NamedTuple):
    nome: str
    sigla: str
    lat: float
    lon: float
    alto: int | None
    abitanti: int | None
    cap: str


def _piatto(nome: str) -> str:
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", nome.lower()).encode("ascii", "ignore").decode())


@lru_cache(maxsize=1)
def _righe() -> dict[str, list[str]]:
    """nome senza accenti e spazi → le righe come sono scritte: diventano numeri solo quando servono, e in memoria pesano poco."""
    fuori: dict[str, list[str]] = {}
    for sigla, tutti in json.loads((pathlib.Path(__file__).parent / "comuni_dati.json").read_text(encoding="utf-8")).items():
        if sigla == "_nota":
            continue
        for riga in tutti.split("|"):
            nome = riga.split(";", 1)[0]
            for x in {_piatto(y) for y in (nome, *nome.split("/"))}:
                fuori.setdefault(x, []).append(f"{sigla};{riga}")
    for come, vero in (("reggiocalabria", "reggiodicalabria"), ("reggioemilia", "reggionellemilia"), ("cortina", "cortinadampezzo")):
        if vero in fuori:
            fuori.setdefault(come, fuori[vero])
    return fuori


def trova(nome: str) -> Comune | None:
    """Il comune con questo nome, se ce n'e' uno solo («Livo» e' in provincia di Como e di Trento: tace)."""
    righe = _righe().get(_piatto(nome), [])
    if len(righe) != 1:
        return None
    sigla, vero, lat, lon, alto, abitanti, cap = righe[0].split(";")
    return Comune(vero, sigla, float(lat), float(lon), int(alto) if alto else None, int(abitanti) if abitanti else None, cap)


def _punti(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _a(nome: str) -> str:
    return ("Ad " if nome[0] in "Aa" else "A ") + nome


def lontani(a: Comune, b: Comune) -> float:
    """Chilometri in linea d'aria."""
    f1, f2 = math.radians(a.lat), math.radians(b.lat)
    x = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(math.radians(b.lon - a.lon) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(x))


_C = r"[a-zà-ùA-ZÀ-Ù][a-zà-ùA-ZÀ-Ù' \-/]{1,40}"
_ABITANTI = (re.compile(rf"(?i)(?:sai )?(?:quanti|quante) (?:abitanti|persone|residenti) (?:ha|fa|conta|ci sono (?:a|ad|in)|vivono (?:a|ad|in)|abitano (?:a|ad|in)) (?:la città di |il comune di |il paese di )?(?P<c>{_C})"),
             re.compile(rf"(?i)(?:popolazione|numero (?:di )?abitanti|abitanti)(?: di| del comune di| a| ad)? (?P<c>{_C})"), re.compile(rf"(?i)(?P<c>{_C}?) (?:quanti abitanti(?: ha| fa)?|popolazione|abitanti)"))
_CAP = (re.compile(rf"(?i)(?:(?:qual è|quale è|qual'è|mi dici|dimmi) )?(?:il )?(?:cap|c\.a\.p\.|codice (?:di avviamento )?postale) (?:di|del comune di|della città di|a) (?P<c>{_C})"), re.compile(rf"(?i)(?:(?:che|quale) )?(?:cap|codice postale)(?: ha)? (?P<c>{_C})"),
        re.compile(rf"(?i)(?P<c>{_C}) (?:che )?(?:cap|codice postale)(?: ha)?"))
_ALTO = (re.compile(rf"(?i)(?:(?:qual è|dimmi) )?(?:l')?(?:altitudine|altezza sul (?:livello del )?mare) (?:di|a) (?P<c>{_C})"), re.compile(rf"(?i)a (?:che|quale|quanta) (?:altitudine|altezza|quota) (?:è|si trova|sta) (?P<c>{_C})"),
         re.compile(rf"(?i)(?:a )?quanti metri (?:sul livello del mare |s\.?l\.?m\.? )?(?:è|si trova|sta) (?P<c>{_C}?)(?: sul livello del mare| slm)?"))
_ARIA = re.compile(rf"(?i)(?:(?:quanto (?:dista|è lontan[oa]|ci sono)|distanza|quanti (?:km|chilometri)(?: ci sono)?) )?(?:in linea d'aria )?(?:tra |fra |da )?(?P<a>{_C}?) (?:da|a|ad|e) (?P<b>{_C}?)(?: in linea d'aria)?")


def risposta(testo) -> str:
    """Il dato chiesto, o "" se il comune non c'e', ce n'e' piu' d'uno o la frase dice altro."""
    if not isinstance(testo, str) or not 6 <= len(testo) <= 110 or "\n" in testo:
        return ""
    t = " ".join(testo.replace("’", "'").split()).strip(" ?!.,")
    for r in _ABITANTI:
        if (m := r.fullmatch(t)) and (c := trova(m["c"])) and c.abitanti:
            return f"**{_punti(c.abitanti)} abitanti**. {c.nome} ({c.sigla}), dato ISTAT al 31 luglio 2026." if c.nome != "Roma" else f"**{_punti(c.abitanti)} abitanti**, dato ISTAT al 31 luglio 2026: è il comune più popoloso d'Italia."
    for r in _CAP:
        if (m := r.fullmatch(t)) and (c := trova(m["c"])) and c.cap:
            if "-" in c.cap:
                return f"{c.nome} ha più CAP, **da {c.cap.replace('-', ' a ')}**: cambia con la via. Dimmi la via e il numero e lo cerco, oppure è su poste.it, «Cerca CAP»."
            return f"Il CAP di {c.nome} ({c.sigla}) è **{c.cap}**."
    for r in _ALTO:
        if (m := r.fullmatch(t)) and (c := trova(m["c"])) and c.alto is not None:
            return f"{c.nome} ({c.sigla}) è a **{_punti(c.alto)} metri** sul livello del mare."
    if "linea d'aria" in t.lower() and (m := _ARIA.fullmatch(t)) and (a := trova(m["a"])) and (b := trova(m["b"])) and a != b:
        return f"Circa **{_punti(round(lontani(a, b)))} km** in linea d'aria fra {a.nome} e {b.nome}. Per strada sono di più."
    return ""
