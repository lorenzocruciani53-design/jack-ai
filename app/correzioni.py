"""Che cosa e' cambiato in un testo corretto: lo dice il programma, non l'AI.

«- può → può (manca l'accento)», «Aspetta, devo essere preciso sul testo originale:», e il testo corretto scritto due volte (esame del 24/12/2026): l'AI corregge
bene e poi racconta male che cosa ha cambiato. Le due versioni ci sono tutte e due: si confrontano parola per parola. Dell'elenco dell'AI restano le righe vere, coi
motivi che il programma non sa dire (la grammatica, le altre lingue).

- sistema(risposta, domanda): la risposta a «correggi questo testo», com'e' da far leggere;
- suo_testo(domanda, corretto): il testo di chi chiede, senza la richiesta intorno;
- cambi(prima, dopo): le parole cambiate, nell'ordine; None se sono troppe (e' un altro testo)."""
from __future__ import annotations

import difflib
import re
import unicodedata
from typing import NamedTuple

from . import formato

LUNGO, RIGHE = 1200, 20                                    # parole al massimo, e righe dell'elenco
_PEZZO = re.compile(r"\w+(?:['’]\w+)*+['’]?|[^\w\s]")
_RIPENSA = re.compile(r"(?i)^\W*(?:aspetta|attenzione,? devo|un momento|in realt[aà],? (?:nel|il) testo|rileggendo|ricontroll\w+|devo essere (?:più )?precis\w|scusa|mi correggo|ripeto|wait|hmm)\b")
_TITOLO_DELL_ELENCO = re.compile(r"(?i)^\W*(?:(?:ecco|questi sono|di seguito)\b.{0,40})?\b(?:correzion[ei]|error[ei]|modific\w+|cambiament[oi]|elenco|lista|cosa ho (?:corretto|cambiato)|ho corretto)\b[^.!?\n]{0,60}:?\W*$")
_ESCE_DAL_TESTO = re.compile(r"(?i)[?→]|originale|aspetta|era già|\bno,")
_AVERE = {"o": "ho", "ai": "hai", "a": "ha", "anno": "hanno"}


class Cambio(NamedTuple):
    prima: str
    dopo: str
    motivo: str
    qui: int        # da che parola del testo di prima


def _nudo(testo: str) -> str:
    """Minuscolo, senza accenti ne' apostrofi: «cè», «c'è» e «Ce» sono la stessa parola scritta in tre modi."""
    return "".join(c for c in unicodedata.normalize("NFD", testo.lower()) if not unicodedata.combining(c) and c not in "'’")


def _liscio(testo: str) -> str:
    """Le virgolette e gli apostrofi scritti tutti allo stesso modo: cambiarli non e' una correzione."""
    return re.sub(r"[“”«»]", '"', testo.replace("’", "'"))


def _pezzi(testo: str) -> list[tuple[str, int, int]]:
    return [(m[0], m.start(), m.end()) for m in _PEZZO.finditer(testo)]


def _somiglia(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def suo_testo(domanda: str, corretto: str) -> str:
    """«mi correggi questa frase: se io sarei ricco…» -> «se io sarei ricco…»: comincia e finisce dove somiglia di piu' a quello corretto. "" se dentro non c'e'."""
    if not domanda or not corretto.strip():
        return ""
    corretto, tanto = _nudo(" ".join(corretto.split())), 60
    parole = _pezzi(domanda)
    if not parole or len(parole) > LUNGO + 80:
        return ""
    capo, coda = corretto[:tanto], corretto[-tanto:]
    inizi = [p[1] for p in parole if p[0][0].isalnum()][:60]
    if not inizi:
        return ""
    da = max(inizi, key=lambda i: (round(_somiglia(_nudo(" ".join(domanda[i:i + tanto + 20].split()))[:len(capo)], capo), 3), -i))
    fini = [p[2] for p in parole if p[2] > da][-60:]
    a = max(fini, key=lambda i: (round(_somiglia(_nudo(" ".join(domanda[max(da, i - tanto - 20):i].split()))[-len(coda):], coda), 3), i))
    pezzo = domanda[da:a]
    if domanda[a:a + 1] in {")", "»", "”"} and domanda[a:a + 1] not in pezzo or not pezzo.strip():
        pezzo = pezzo.strip()
    return pezzo if _somiglia(_nudo(" ".join(pezzo.split()))[:600], corretto[:600]) >= 0.6 else ""


def _motivo(prima: str, dopo: str) -> str:
    """Quello che si vede dalle due parole. "" se bisogna sapere la grammatica."""
    a, b = _liscio(prima).lower(), _liscio(dopo).lower()
    if a == b:
        return "maiuscola" if sum(c.isupper() for c in dopo) > sum(c.isupper() for c in prima) else "minuscola"
    senza_segni = [re.sub(r"[^\w\s']", "", x).split() for x in (a, b)]
    if senza_segni[0] == senza_segni[1]:
        return "punteggiatura"
    stretto = [re.sub(r"[' ]", "", x) for x in (a, b)]
    accenti = [sum(1 for c in unicodedata.normalize("NFD", x) if unicodedata.combining(c)) for x in (a, b)]
    if stretto[0] == stretto[1]:
        if a.count("'") != b.count("'"):
            return "manca l'apostrofo" if b.count("'") > a.count("'") else "senza apostrofo"
        return "si scrive staccato" if b.count(" ") > a.count(" ") else "si scrive attaccato" if a.count(" ") > b.count(" ") else ""
    if _nudo(stretto[0]) == _nudo(stretto[1]):
        if accenti[0] > accenti[1]:
            return "con l'apostrofo, non con l'accento" if b.count("'") > a.count("'") else "senza accento"
        if accenti[1] > accenti[0]:
            return "con l'accento, non con l'apostrofo" if a.count("'") > b.count("'") else "mancano l'apostrofo e l'accento" if b.count("'") > a.count("'") else "manca l'accento"
        return "accento sbagliato"
    if _AVERE.get(a) == b:
        return "verbo avere, con l'acca"
    if _AVERE.get(b) == a:
        return "senza acca: qui non è il verbo avere"
    if re.sub(r"(\w)\1+", r"\1", a) == re.sub(r"(\w)\1+", r"\1", b):
        return "manca una doppia" if len(b) > len(a) else "senza doppia"
    return ""


def cambi(prima: str, dopo: str) -> list[Cambio] | None:
    """Le parole diverse fra le due versioni, ognuna con quel tanto di frase che serve a trovarla. None: e' cambiato troppo, non e' una correzione."""
    a, b = _pezzi(prima), _pezzi(dopo)
    if not a or not b or max(len(a), len(b)) > LUNGO:
        return None
    pezzi = []

    def segno(x: tuple) -> bool:
        return not any(c.isalnum() for c in x[0])
    confronto = difflib.SequenceMatcher(None, [_nudo(x[0]) for x in a], [_nudo(x[0]) for x in b], autojunk=False)
    for che, i1, i2, j1, j2 in confronto.get_opcodes():
        if che == "equal":
            pezzi += [(i, i + 1, j, j + 1) for i, j in zip(range(i1, i2), range(j1, j2)) if _liscio(a[i][0]) != _liscio(b[j][0])]
        elif i2 - i1 == j2 - j1 and i2 - i1 > 1 and all(_somiglia(_nudo(a[i][0]), _nudo(b[j][0])) >= 0.5 for i, j in zip(range(i1, i2), range(j1, j2))):
            pezzi += [(i, i + 1, j, j + 1) for i, j in zip(range(i1, i2), range(j1, j2))]
        else:   # «bibbite» -> «bibite.»: la parola e il punto sono due cambi
            coda = (i2, i2, j2 - 1, j2) if i2 > i1 and j2 - j1 > 1 and segno(b[j2 - 1]) and not segno(a[i2 - 1]) else (i2 - 1, i2, j2, j2) if j2 > j1 and i2 - i1 > 1 and segno(a[i2 - 1]) and not segno(b[j2 - 1]) else None
            capo = (i1, i1, j1, j1 + 1) if i2 > i1 and j2 - j1 > 1 and segno(b[j1]) and not segno(a[i1]) else (i1, i1 + 1, j1, j1) if j2 > j1 and i2 - i1 > 1 and segno(a[i1]) and not segno(b[j1]) else None
            if capo:
                pezzi.append(capo)
                i1, j1 = capo[1], capo[3]
            if coda:
                i2, j2 = coda[0], coda[2]
            pezzi += [(i1, i2, j1, j2)] + ([coda] if coda else [])
    if pezzi and pezzi[-1] == (len(a), len(a), len(b) - 1, len(b)) and b[-1][0] == ".":   # il punto in fondo, che nei messaggi non mette nessuno
        pezzi.pop()
    cambiate = sum(max(i2 - i1, j2 - j1) for i1, i2, j1, j2 in pezzi)
    if cambiate > max(4, len(a) * 0.5):
        return None

    fuori = []
    for i1, i2, j1, j2 in pezzi:
        nudi = "".join(x[0] for x in a[i1:i2]), "".join(x[0] for x in b[j1:j2])
        motivo = _motivo(*(" ".join(x[0] for x in y) for y in (a[i1:i2], b[j1:j2]))) if i2 > i1 and j2 > j1 else "" if any(c.isalnum() for c in "".join(nudi)) else "punteggiatura"
        # «e → è» da solo non si ritrova: ci si mette accanto una parola che non e' cambiata.
        if not nudi[0] or not nudi[1] or min(map(len, nudi)) <= 2:
            solo_segni = not any(c.isalnum() for c in "".join(nudi))
            if i1 and j1 and (solo_segni or not nudi[0] or not nudi[1] or i2 >= len(a) or j2 >= len(b) or segno(a[i2])):
                i1, j1 = i1 - 1, j1 - 1
            if i2 < len(a) and j2 < len(b) and not segno(a[i2]) and not (solo_segni and i1 < i2) and _nudo(a[i2][0]) == _nudo(b[j2][0]):
                i2, j2 = i2 + 1, j2 + 1
        if i2 > i1 and j2 > j1:
            if fuori and motivo != fuori[-1].motivo == "maiuscola" and i1 <= fuori[-1].qui < i2:   # «vado → Vado» sta gia' in «vado casa → Vado a casa»
                fuori.pop()
            fuori.append(Cambio(" ".join(prima[a[i1][1]:a[i2 - 1][2]].split()), " ".join(dopo[b[j1][1]:b[j2 - 1][2]].split()), motivo, i1))
    return fuori


def _righe_dell_ai(testo: str) -> list[tuple[str, str, str]]:
    """Le righe «- prima → dopo (motivo)» dell'AI: (prima, dopo, motivo)."""
    righe = []
    for riga in testo.split("\n"):
        if m := formato._RE_CAMBIO.match(riga):
            motivo = re.search(r"\(([^()\n]{3,140})\)\W*$", riga)
            righe.append((*(re.sub(r"[*_`«»\"“”]", "", m[x]).strip(" .,") for x in ("prima", "dopo")), motivo[1].strip() if motivo and not _ESCE_DAL_TESTO.search(motivo[1]) else ""))
    return righe


def _c_e(pezzo: str, testo: str) -> bool:
    return bool(pezzo) and bool(re.search(r"(?<!\w)" + re.escape(_liscio(pezzo)) + r"(?!\w)", _liscio(testo)))


def _come_lo_dice_lei(cambio: Cambio, sue: list[tuple[str, str, str]]) -> tuple[str, str, str] | None:
    """La riga dell'AI che parla di quel cambio, se e' vera: di solito ha la frase intorno e il motivo."""
    dentro = [(p, d, m) for p, d, m in sue if f" {_nudo(cambio.prima)} " in f" {_nudo(p)} " and f" {_nudo(cambio.dopo)} " in f" {_nudo(d)} "
              or p and d and f" {_nudo(p)} " in f" {_nudo(cambio.prima)} " and f" {_nudo(d)} " in f" {_nudo(cambio.dopo)} "]
    return min(dentro, key=lambda r: abs(len(r[0]) - len(cambio.prima))) if dentro else None


def _uno_solo(risposta: str) -> str:
    """L'AI ci ripensa e riscrive tutto da capo: resta l'ultima versione, senza il ragionamento in mezzo."""
    blocchi = list(formato._RE_BLOCCO_INTERO.finditer(risposta, 0, formato.si_chiude(risposta)))
    if len(blocchi) < 2:
        return risposta
    in_mezzo = risposta[blocchi[0].end():blocchi[-1].start()]
    uguali = len({" ".join(_liscio(b[1]).split()) for b in blocchi}) == 1
    if not uguali and not any(_RIPENSA.match(r) for r in in_mezzo.split("\n")):
        return risposta
    return risposta[:blocchi[0].start()] + risposta[blocchi[-1].start():]


def _elenco(risposta: str, domanda: str) -> str:
    blocco = formato._RE_BLOCCO_INTERO.search(risposta, 0, formato.si_chiude(risposta))
    dopo = risposta[blocco.end():] if blocco else ""
    sue = _righe_dell_ai(dopo)
    if not blocco or not sue:
        return risposta
    corretto = blocco[1].strip()
    suo = suo_testo(domanda, corretto)
    fatti = cambi(suo, corretto) if suo else None
    if fatti is None:   # il testo stava in un altro messaggio, o e' stato riscritto: via solo le righe che non cambiano niente
        righe = [r for r in dopo.split("\n") if not (m := formato._RE_CAMBIO.match(r)) or _liscio(m["prima"]).strip(" *«»\"") != _liscio(m["dopo"]).strip(" *«»\"")]
        return risposta[:blocco.end()] + "\n".join(righe)
    righe, viste = [], set()
    for c in fatti:
        lei = _come_lo_dice_lei(c, sue)
        prima, poi, motivo = c.prima, c.dopo, c.motivo or (lei[2] if lei else "")
        if lei and len(lei[0]) > len(prima) and _c_e(lei[0], suo) and _c_e(lei[1], corretto) and len(lei[0]) <= 90:   # la sua riga e' vera e dice di piu'
            prima, poi = lei[0], lei[1]
        riga = f"- {prima} → {poi}" + (f" ({motivo})" if motivo else "")
        if (_liscio(prima), _liscio(poi)) not in viste:
            viste.add((_liscio(prima), _liscio(poi)))
            righe.append(riga)
    if len(righe) > RIGHE:
        righe = righe[:RIGHE] + [f"- e altre {len(righe) - RIGHE} correzioni"]
    # Di quello che ha scritto sotto resta solo il resto: un consiglio, un dubbio. Non i titoli, i ripensamenti, il testo ripetuto.
    resto, suoi = [], set(_nudo(corretto).split())
    fine = formato.si_chiude(dopo)
    for paragrafo in re.split(r"\n\s*\n", formato._RE_BLOCCO_INTERO.sub("", dopo[:fine]) + dopo[fine:]):
        tenute = [r for r in paragrafo.split("\n") if r.strip() and not formato._RE_CAMBIO.match(r) and not _TITOLO_DELL_ELENCO.match(r)]
        parole = _nudo(" ".join(tenute)).split()
        if tenute and not _RIPENSA.match(tenute[0]) and not (len(parole) > 6 and sum(p in suoi for p in parole) > 0.7 * len(parole)):
            resto.append("\n".join(tenute))
    return "\n\n".join(x for x in (risposta[:blocco.end()].rstrip("\n"), "\n".join(righe) or "Non ho trovato errori: il testo è come l'avevi scritto.", *resto[:3]) if x)


def sistema(risposta: str, domanda: str) -> str:
    """La risposta a «correggi questo testo»: un testo solo, senza gli errori rimasti, e l'elenco vero di che cosa e' cambiato."""
    if not isinstance(risposta, str) or not isinstance(domanda, str):
        return risposta
    codice = formato._E_CODICE.search(domanda)
    pulita = formato.applica_correzioni(risposta if codice else _uno_solo(risposta), domanda)
    return pulita if codice or formato._E_CODICE_DENTRO.search(pulita) else _elenco(pulita, domanda)
