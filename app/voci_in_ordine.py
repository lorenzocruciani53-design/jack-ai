"""Nel curriculum le esperienze vanno dalla più nuova alla più vecchia, e il lavoro nuovo era finito sotto a quello di prima (1/1/2027, con un'AI vera: «l'ho messo per primo», ed era secondo).

Un documento con le voci datate in ordine (un curriculum, un diario, un registro): una voce nuova va al posto che le tocca. Se è finita altrove la sposta l'app, con le sue righe e il loro aspetto.
Solo se l'ordine c'era davvero prima del cambio, se la voce fuori posto è quella nuova, e se l'utente non ha detto lui dove metterla. Solo regole, sta sul server."""
from __future__ import annotations

import re

from .quale_riga import liscio

_TIPI = (".docx", ".odt", ".txt", ".md")
_MESI = {m: i for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1)}
_MESI |= {m[:3]: i for m, i in list(_MESI.items())} | {m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
_NOMI = "|".join(sorted(map(re.escape, _MESI), key=len, reverse=True))
# Il giorno, il mese o l'anno con cui comincia la riga: «Gennaio 2024 - in corso», «03/2024 - 10/2026», «2019-2021», «12/03/2026 - Cambio olio», «Dal 2018 al 2020»
_INIZIA = re.compile(rf"^[-–—•*\s]{{0,6}}(?:(?:dal?|from|since)\s)?(?:(?P<g>\d{{1,2}})[°º]?\s)?(?:(?P<nome>{_NOMI})\.?\s(?:del\s)?(?P<a1>(?:19|20)\d\d)|(?:(?P<g2>\d{{1,2}})[/.])?(?P<m2>\d{{1,2}})[/.](?P<a2>(?:19|20)\d\d)|(?P<a3>(?:19|20)\d\d))(?!\d)(?P<resto>.{{0,200}})")
_PERIODO = re.compile(rf"^\s?(?:[-–—]|a(?:l)?\b|to\b|fino a\w*)\s?(?:(?:al\s)?(?:\d{{1,2}}[°º]?\s)?(?:(?:{_NOMI})\.?\s)?(?:\d{{1,2}}[/.]){{0,2}}(?:19|20)\d\d|in corso|oggi|presente?|adesso|ora|now|today|attuale\w*)")
_LO_DICE_LUI = re.compile(r"\b(?:in fondo|alla fine|per ultim\w|sott?o (?:ai?|al|all|alla|alle|agli|il|la|l|lo|quell\w*|i|le)|dopo (?:il|la|lo|l|quell\w*|i|gli|le)|prima (?:dei?|dell?|della|delle|di (?:quell\w*|tutt\w))|dal (?:piu' |piu )?vecchi\w|al posto d\w+|at the (?:end|bottom)|below|after the)\b")


def _data(riga: str) -> tuple[int, int, int] | None:
    m = _INIZIA.match(liscio(riga)[:300])
    if not m:
        return None
    anno, mese, giorno = int(m["a1"] or m["a2"] or m["a3"]), _MESI.get(m["nome"] or "", 0) or int(m["m2"] or 0), int(m["g"] or m["g2"] or 0)
    return (anno, mese, giorno) if mese <= 12 and giorno <= 31 else None


def _periodo(riga: str) -> bool:
    m = _INIZIA.match(liscio(riga)[:300])
    return bool(m and _PERIODO.match(m["resto"]))


def _righe(testo) -> list[str]:
    return [r.strip() for r in str(testo or "")[:400_000].replace("\r\n", "\n").split("\n") if r.strip()]


def _corto(p) -> str:
    return re.split(r"[\\/]", str(p or ""))[-1].lower()


def _letto_prima(stato: dict, file: str) -> str:
    return next((str(t) for d, t in (stato.get("documenti_letti") or {}).items() if _corto(d) == _corto(file)), "")


def segna(stato: dict, azione: str, a: dict) -> None:
    """Dopo un cambio riuscito: in quel documento e' entrata una riga che comincia con una data."""
    f = a.get("file")
    f = f[0] if isinstance(f, list) and len(f) == 1 else f
    if azione != "cambia_testo" or not isinstance(f, str) or not f.lower().endswith(_TIPI):
        return
    prima = {_data(r) for r in _righe(a.get("cerca"))}
    if any((d := _data(r)) and d not in prima for r in _righe(a.get("testo"))) and _letto_prima(stato, f):
        stato.setdefault("voci_datate", {})[f] = _letto_prima(stato, f)


def in_quale_file(stato: dict) -> str:
    """Il documento da rileggere prima di rispondere. "" = niente da guardare."""
    return next((f for f in stato.get("voci_datate") or {} if f not in stato.get("voci_guardate", ())), "")


def _fila(voci: list[tuple[int, tuple]], k: int, verso: int) -> list[tuple[int, tuple]]:
    """Le voci di prima attorno alla posizione k, finche' restano in quell'ordine: le esperienze, e non i corsi che vengono dopo."""
    su, giu = k - 1, k
    while su > 0 and (voci[su - 1][1] >= voci[su][1] if verso < 0 else voci[su - 1][1] <= voci[su][1]):
        su -= 1
    while giu < len(voci) - 1 and (voci[giu][1] >= voci[giu + 1][1] if verso < 0 else voci[giu][1] <= voci[giu + 1][1]):
        giu += 1
    return voci[max(0, su):giu + 1]


def da_spostare(prima, dopo, chiesto) -> tuple[list[str], str, str] | None:
    """(le righe della voce nuova, «prima» o «dopo», la riga accanto a cui vanno). None = e' gia' al suo posto, o non si sa."""
    vecchie, nuove = _righe(prima), _righe(dopo)
    if not vecchie or not nuove or len(nuove) > 3000 or any(" | " in r for r in nuove) or _LO_DICE_LUI.search(liscio(str(chiesto or "")[:6000])):
        return None
    c_erano = {liscio(r) for r in vecchie}
    date_prima = [d for r in vecchie if (d := _data(r))]
    tutte = [(i, d) for i, r in enumerate(nuove) if (d := _data(r))]
    entrate = [(i, d) for i, d in tutte if liscio(nuove[i]) not in c_erano and d not in date_prima]   # «in corso» → «ottobre 2026»: cambia la riga, non la data in cui comincia
    if len(entrate) != 1:
        return None
    i, quando = entrate[0]
    fine = i + 1
    while fine < len(nuove) and liscio(nuove[fine]) not in c_erano and not _data(nuove[fine]):
        fine += 1
    blocco = nuove[i:fine]
    resto = [(j, d) for j, d in tutte if j != i]
    k = sum(j < i for j, _d in resto)
    for verso in (-1, 1):
        fila = _fila(resto, k, verso) if 0 < k < len(resto) else _fila(resto, 1, verso) if k == 0 and len(resto) > 1 else _fila(resto, len(resto) - 1, verso) if k and len(resto) > 1 else resto
        giorni = [d for _j, d in fila]
        in_fila = all(x >= y for x, y in zip(giorni, giorni[1:])) if verso < 0 else all(x <= y for x, y in zip(giorni, giorni[1:]))
        if len(fila) < 2 or not in_fila or len(set(giorni)) < 2 or len(fila) == 2 and not (len(resto) == 2 and _periodo(nuove[i]) and all(_periodo(nuove[j]) for j, _d in fila)):
            continue
        sopra, sotto = [x for x in fila if x[0] < i], [x for x in fila if x[0] > i]
        giusto = all((d >= quando if verso < 0 else d <= quando) for _j, d in sopra) and all((d <= quando if verso < 0 else d >= quando) for _j, d in sotto)
        if giusto:
            return None
        accanto = next((j for j, d in fila if (d < quando if verso < 0 else d > quando)), None)   # la prima che le deve stare sotto
        if accanto is None or accanto == fine:
            return None   # andrebbe in fondo, e dove finisce l'ultima voce non si sa
        righe = [*blocco, nuove[accanto]]
        return (blocco, "prima", nuove[accanto]) if len(blocco) <= 12 and all(sum(liscio(x) == liscio(r) for x in nuove) == 1 for r in righe) else None
    return None


def da_fare(stato: dict, file: str, dopo: str, chiesto) -> tuple[str, dict] | None:
    """La chiamata che la mette al suo posto. Una volta per documento."""
    stato.setdefault("voci_guardate", []).append(file)
    if not (m := da_spostare((stato.get("voci_datate") or {}).get(file), dopo, chiesto)):
        return None
    return "pc_file_cambia", {"azione": "sposta_righe", "file": [file], "righe": [{"riga": r, m[1]: m[2]} for r in m[0]]}


def nota_dopo(c: dict) -> str:
    prima = c["righe"][0]
    return (f"(Controllo automatico di Jack, non dell'utente) In quel documento le voci sono in ordine di data, e quella nuova («{prima['riga'][:120]}») era fuori posto: l'app l'ha appena messa prima di «{prima['prima'][:120]}», senza cambiarne una parola. "
            "Adesso ridai la risposta, con tutto quello che hai cambiato e con la voce nuova al posto dov'e' adesso.")
