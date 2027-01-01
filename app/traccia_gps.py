"""Una camminata registrata col telefono (.gpx, .tcx, .kml): che giorno, quanti chilometri, quanto tempo, che dislivello (2/1/2027, con un'AI vera).

«Un Excel con una riga per ogni camminata»: dentro a un GPX ci sono solo mille punti, e l'AI rispondeva che i chilometri non c'erano scritti. Dalla fila dei punti si contano: lo fa il programma, e all'AI arriva il conto
fatto al posto dei punti. La usano attachments.py (i file del computer e quelli mandati in chat).
- Le ore: nel file sono quelle di Londra (Z); si dicono quelle italiane.
- I pezzi: se ha messo in pausa il tracciato si ferma e riprende; la strada in mezzo non si conta, il tempo si'.
- Un punto impazzito (un salto che a piedi o in macchina non si fa) si salta."""
from __future__ import annotations

import datetime
import math
import re
from zoneinfo import ZoneInfo

ESTENSIONI = ("gpx", "tcx", "kml")
_PUNTI_MAX = 400_000
_ROMA = ZoneInfo("Europe/Rome")
_TRK = re.compile(r"<(/?)(?:\w{1,10}:)?(trk|rte|Activity|Placemark)\b([^<>]{0,400})>")
_PEZZO = re.compile(r"<(/?)(?:\w{1,10}:)?(trkseg|Track|LineString)\b([^<>]{0,400})>")
_PUNTO = re.compile(r"<(/?)(?:\w{1,10}:)?(trkpt|rtept|Trackpoint)\b([^<>]{0,400})>")
_NUM = r"\s{0,5}(-?\d{1,5}(?:\.\d{1,20})?)\s{0,5}"
_LAT, _LON = re.compile(r"\blat=[\"']" + _NUM + r"[\"']"), re.compile(r"\blon=[\"']" + _NUM + r"[\"']")
_LAT_T, _LON_T = re.compile(r"<(?:\w{1,10}:)?LatitudeDegrees>" + _NUM + "<"), re.compile(r"<(?:\w{1,10}:)?LongitudeDegrees>" + _NUM + "<")
_ALTO = re.compile(r"<(?:\w{1,10}:)?(?:ele|AltitudeMeters)>" + _NUM + "<")
_ORA = re.compile(r"<(?:\w{1,10}:)?(?:time|Time)>\s{0,5}(\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?(?:\.\d{1,9})?(?:Z|[+-]\d\d:?\d\d)?)\s{0,5}<")
_NOME = re.compile(r"<(?:\w{1,10}:)?(?:name|Name)>\s{0,20}(?:<!\[CDATA\[)?([^<\]]{1,200})")
_COORDINATE = re.compile(r"<coordinates>([^<]{1,20000000})</coordinates>")


def _blocchi(come, testo: str):
    """(quello che c'e' nel capo, quello che c'e' dentro) di ogni <x …>…</x>, in una passata sola: un file rovinato, tutto aperto e mai chiuso, non deve fermare il server."""
    aperto = None
    for m in come.finditer(testo):
        if m[1]:
            if aperto and aperto[0] == m[2]:
                yield aperto[1], testo[aperto[2]:m.start()]
            aperto = None
        elif m[3].endswith("/"):
            yield m[3], ""
            aperto = None
        else:
            aperto = (m[2], m[3], m.end())


def _quando(t: str):
    try:
        g = datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
    except ValueError:
        return None
    return g if g.tzinfo else g.replace(tzinfo=_ROMA)


def metri(a: tuple, b: tuple) -> float:
    p, q = math.radians(a[0]), math.radians(b[0])
    x = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 6_371_000 * math.asin(min(1.0, math.sqrt(x)))


def _punti(testo: str) -> list[tuple]:
    fuori = []
    for capo, dentro in _blocchi(_PUNTO, testo):
        dentro = dentro[:3000]
        la, lo = _LAT.search(capo) or _LAT_T.search(dentro), _LON.search(capo) or _LON_T.search(dentro)
        if not la or not lo or abs(float(la[1])) > 90 or abs(float(lo[1])) > 180:
            continue
        alto, ora = _ALTO.search(dentro), _ORA.search(dentro)
        fuori.append((float(la[1]), float(lo[1]), float(alto[1]) if alto else None, _quando(ora[1]) if ora else None))
        if len(fuori) >= _PUNTI_MAX:
            break
    return fuori


def _da_coordinate(testo: str) -> list[tuple]:
    """KML: «lon,lat,alt lon,lat,alt»."""
    fuori = []
    for m in _COORDINATE.finditer(testo):
        for t in m[1].split()[:_PUNTI_MAX]:
            try:
                x = [float(v) for v in t.split(",")]
            except ValueError:
                continue
            if len(x) >= 2 and abs(x[1]) <= 90 and abs(x[0]) <= 180:
                fuori.append((x[1], x[0], x[2] if len(x) > 2 and x[2] else None, None))
    return fuori


def _salita(alte: list[float]) -> tuple[float, float]:
    """(quanto sale in tutto, quanto scende): si conta solo quello che passa i 5 metri, se no il tremolio del telefono fa una montagna."""
    su = giu = 0.0
    fermo = alte[0]
    for a in alte[1:]:
        if abs(a - fermo) >= 5:
            su, giu, fermo = su + max(0, a - fermo), giu + max(0, fermo - a), a
    return su, giu


def conto(pezzi: list[list[tuple]]) -> dict | None:
    """Di una registrazione: chilometri, tempi, altezze. None = non c'e' una strada."""
    tutti = [p for x in pezzi for p in x]
    if len(tutti) < 2:
        return None
    strada, in_moto, saltati = 0.0, 0.0, 0
    for pezzo in pezzi:
        prima = None
        for p in pezzo:
            if prima is not None:
                m, s = metri(prima, p), (p[3] - prima[3]).total_seconds() if p[3] and prima[3] else None
                if s is not None and m > 200 and (s <= 0 or m / s > 90):   # oltre 320 all'ora: e' il GPS che ha perso il posto
                    saltati += 1
                    continue
                strada += m
                in_moto += s if s and 0 < s <= 3600 and m / s >= 0.3 else 0
            prima = p
    ore, alte = [p[3] for p in tutti if p[3]], [p[2] for p in tutti if p[2] is not None]
    su, giu = _salita(alte) if len(alte) > 1 and max(alte) - min(alte) > 0 else (0.0, 0.0)
    return {"km": strada / 1000, "parte": min(ore) if ore else None, "arriva": max(ore) if ore else None, "moto": in_moto, "alta": max(alte) if alte and max(alte) != min(alte) else None,
            "bassa": min(alte) if alte and max(alte) != min(alte) else None, "su": su, "giu": giu, "saltati": saltati, "pezzi": len([x for x in pezzi if len(x) > 1]), "da": tutti[0][:2], "a": tutti[-1][:2], "punti": len(tutti)}


def _tempo(s: float) -> str:
    m = round(s / 60)
    return f"{m // 60} ore e {m % 60} minuti" if m >= 60 else f"{m} minuti"


def _virgola(x: float, quanti: int) -> str:
    return f"{x:.{quanti}f}".replace(".", ",")


def racconta(c: dict, nome: str = "") -> str:
    righe = [f"Registrazione{f' «{nome}»' if nome else ''}:"]
    if c["parte"]:
        da, a = c["parte"].astimezone(_ROMA), c["arriva"].astimezone(_ROMA)
        righe.append(f"- giorno: {da:%d/%m/%Y}; dalle {da:%H:%M} alle {a:%H:%M}" + (f" del {a:%d/%m/%Y}" if a.date() != da.date() else "") + " (ora italiana)")
    righe.append(f"- strada: {_virgola(c['km'], 2)} km" + (f" (in {c['pezzi']} pezzi, con una pausa in mezzo)" if c["pezzi"] > 1 else ""))
    if c["parte"] and c["arriva"] > c["parte"]:
        tutto = (c["arriva"] - c["parte"]).total_seconds()
        righe.append(f"- tempo dalla partenza all'arrivo, soste comprese: {_tempo(tutto)}" + (f"; in movimento: {_tempo(c['moto'])}" if 0 < c["moto"] < tutto - 60 else ""))
    if c["alta"] is not None:
        righe.append(f"- punto piu' alto: {round(c['alta'])} metri; piu' basso: {round(c['bassa'])} metri; salita in tutto: circa {round(c['su'])} metri, discesa: circa {round(c['giu'])} metri")
    else:
        righe.append("- le altezze in questa registrazione non ci sono")
    righe.append(f"- parte da {c['da'][0]:.5f}, {c['da'][1]:.5f} e arriva a {c['a'][0]:.5f}, {c['a'][1]:.5f}" + (" (torna al punto di partenza)" if metri(c["da"], c["a"]) < 150 and c["km"] > 0.5 else ""))
    if c["saltati"]:
        righe.append(f"- {c['saltati']} punt{'o sbagliato' if c['saltati'] == 1 else 'i sbagliati'} del GPS non contat{'o' if c['saltati'] == 1 else 'i'}")
    return "\n".join(righe)


def letta(testo: str) -> str:
    """Il conto al posto dei punti. "" = non e' una registrazione (o dentro non c'e' una strada): il file si legge com'e'."""
    if not isinstance(testo, str) or not re.search(r"<(?:\w{1,10}:)?(?:gpx|TrainingCenterDatabase|kml)\b", testo[:5000]):
        return ""
    fuori, kml = [], re.search(r"<(?:\w{1,10}:)?kml\b", testo[:5000])
    for _capo, dentro in _blocchi(_TRK, testo):
        pezzi = [_da_coordinate(dentro)] if kml else [_punti(x) for _c, x in _blocchi(_PEZZO, dentro)] or [_punti(dentro)]
        if c := conto([x for x in pezzi if x]):
            nome = _NOME.search(dentro[:3000])
            fuori.append(racconta(c, " ".join(nome[1].split())[:80] if nome else ""))
        if len(fuori) >= 200:
            break
    return "Traccia registrata col GPS, contata da Jack punto per punto: i numeri sono questi, usali cosi'.\n" + "\n".join(fuori) if fuori else ""
