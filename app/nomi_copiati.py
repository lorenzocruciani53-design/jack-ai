"""«Michela Brini», e nei documenti c'e' scritto «Michela Bruni»: un nome copiato male si rimette com'e' scritto (26/12/2026).

Con un'AI vera: sette attestati letti e un foglio da fare. In una riga il cognome aveva una lettera sbagliata, e per quella persona che non esiste e' nata anche una cartella. Qui i nomi che l'AI scrive in un documento,
in un file, in un campo o nella risposta si confrontano con quelli che ha letto e con quelli detti dall'utente: se non ci sono, e fra quelli veri uno solo gli somiglia (lo stesso nome e un cognome con una lettera
diversa, o il contrario), si rimette quello vero. Due che si somigliano davvero («Marco Bruni» e «Marco Bruno») ci sono tutti e due, e non si tocca niente. Lo stesso se la parola l'ha detta l'utente, o se sta scritta da
qualche parte. Solo codice, sul server."""
from __future__ import annotations

import re

from .in_quale_cartella import _NOMI
from .quale_riga import liscio

_PAROLA = r"[A-ZÀ-Þ](?:[\w]|['’](?=\w)){1,24}"
_COPPIA = re.compile(rf"(?<![\w'’])(?=({_PAROLA})[ \t]{{1,3}}({_PAROLA})(?![\w'’]))")   # sovrapposte: «Anna Maria Bruni» da' «Anna Maria» e «Maria Bruni»
_SOLA = re.compile(rf"\A\s{{0,3}}({_PAROLA})\s{{0,3}}\Z")
_SCRIVONO = re.compile(r"\A(?:crea_|modifica_|scrivi_|registra_|pc_(?:file_cambia|foglio|scrivi|browser_scrivi|passi|ognuno|incolla|conversazione)|invia_|bozza_)")
_NON_QUI = {"cerca", "spiegazione", "mi_aspetto", "azione", "dove", "pc", "serie", "fai", "file", "cartella", "vecchio", "numero", "mano"}
_TETTO = 600_000


def _una_lettera(a: str, b: str) -> bool:
    """Fra le due parole cambia una lettera sola: una diversa, una in piu', una in meno, o due vicine scambiate. La prima e' la stessa."""
    if a == b or a[:1] != b[:1] or min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1 or b == a + "s":   # «Peter Müllers Wohnung», «the Rossis»: e' di lui, non e' un errore
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] or a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:]


def _letto(stato: dict) -> tuple[set, dict]:
    """(tutte le parole che ha letto o che gli sono state dette, {(nome, cognome): com'e' scritto})."""
    detti = [m for m in stato.get("messages") or () if isinstance(m, dict)]
    # «Creata la cartella Michela Brini»: li' il nome sbagliato l'ha ripetuto il computer, non l'ha letto da nessuna parte
    suoi = {c.get("id") for m in detti for c in m.get("tool_calls") or () if isinstance(c, dict) and _SCRIVONO.match(str((c.get("function") or {}).get("name") or ""))}
    testi = [m["content"] for m in detti if (m.get("role") == "user" or m.get("role") == "tool" and m.get("tool_call_id") not in suoi) and isinstance(m.get("content"), str)]
    testi += [str(t) for t in (stato.get("documenti_letti") or {}).values()] + [str(t) for t in stato.get("letti_pc") or ()] + [str(stato.get("user_message") or "")]
    chiave = (len(testi), sum(map(len, testi)))
    if (tenuto := stato.get("nomi_letti")) and tenuto[0] == chiave:
        return tenuto[1], tenuto[2]
    tutto = "\n".join(testi)[-_TETTO:]
    parole, coppie = set(re.findall(r"[^\W\d_]{2,}", liscio(tutto))), {}
    for m in _COPPIA.finditer(tutto):
        a, b = liscio(m[1]), liscio(m[2])
        if a in _NOMI or b in _NOMI:
            coppie.setdefault((a, b), (m[1], m[2]))
            coppie.setdefault((b, a), (m[2], m[1]))   # «Bruni Michela» nel documento, «Michela Bruni» nel foglio
    stato["nomi_letti"] = (chiave, parole, coppie)
    return parole, coppie


def _come(vero: str, scritto: str) -> str:
    return vero.upper() if scritto.isupper() else vero.capitalize() if vero.isupper() or vero.islower() else vero


def _giusta(a: str, b: str, parole: set, coppie: dict) -> tuple[str, str] | None:
    """La coppia vera al posto di «a b», o None se e' gia' vera, se non si sa, o se a somigliarle sono in due."""
    x, y = liscio(a), liscio(b)
    if (x, y) in coppie or x not in _NOMI and y not in _NOMI:
        return None
    buone = {}
    for (n, c), veri in coppie.items():
        if n == x and _una_lettera(c, y) and y not in parole and not (y in _NOMI and x not in _NOMI):
            buone[(n, c)] = (a, _come(veri[1], b))
        elif c == y and _una_lettera(n, x) and x not in parole and x not in _NOMI:
            buone[(n, c)] = (_come(veri[0], a), b)
    return next(iter(buone.values())) if len(buone) == 1 else None


def _nel_testo(testo: str, parole: set, coppie: dict) -> str:
    cambi = []
    for m in _COPPIA.finditer(testo):
        if g := _giusta(m[1], m[2], parole, coppie):
            cambi += [(m.start(k), m.end(k), g[k - 1]) for k in (1, 2) if g[k - 1] != m[k]]
    for da, a, vero in sorted(set(cambi), reverse=True):
        testo = testo[:da] + vero + testo[a:]
    return testo


_COL_NOME = re.compile(r"(?:nome|cognome|nominativo|name|surname|first ?name|last ?name|family ?name|vorname|nachname|nom|prenom|nombre|apellidos?|sobrenome)(?: (?:e|del|dell'|della|di|and|of|et|y)\b.*)?")


def _riga(v: dict | list, parole: set, coppie: dict, testa: list | None = None):
    """Il nome in una colonna e il cognome in quella accanto. «Anna | Corso», nome e reparto, sono due cose diverse: serve sapere come si chiamano le colonne."""
    voci = list(v.items()) if isinstance(v, dict) else list(enumerate(v))
    if isinstance(v, dict) or testa:
        voci = [(k, x) for k, x in voci if _COL_NOME.fullmatch(liscio(str(k if isinstance(v, dict) else testa[k] if k < len(testa) else "")).strip(" :.*"))]
    sole = [(k, m[1]) for k, x in voci[:30] if isinstance(x, str) and (m := _SOLA.match(x))]
    fuori = dict(v) if isinstance(v, dict) else dict(enumerate(v))
    for (k, a), (j, b) in zip(sole, sole[1:]):
        if g := _giusta(a, b, parole, coppie):
            fuori[k], fuori[j] = g
    return fuori if isinstance(v, dict) else [fuori[k] for k in range(len(v))]


def rimetti(stato: dict, nome: str, argomenti: dict) -> dict:
    """Gli argomenti di uno strumento che scrive, coi nomi di persona come sono scritti in quello che ha letto."""
    if not _SCRIVONO.match(str(nome or "")) or not isinstance(argomenti, dict) or not re.search(r"[A-ZÀ-Þ]\w", str(argomenti)):
        return argomenti
    parole, coppie = _letto(stato)
    if not coppie:
        return argomenti

    def pulito(v, livello=0):
        if isinstance(v, str):
            return _nel_testo(v, parole, coppie) if len(v) < 200_000 else v
        if livello > 8 or not isinstance(v, (dict, list)):
            return v
        if isinstance(v, dict):
            return _riga({k: x if k in _NON_QUI else pulito(x, livello + 1) for k, x in v.items()}, parole, coppie)
        testa = v[0] if len(v) > 1 and all(isinstance(r, list) for r in v) and v[0] and all(isinstance(x, str) for x in v[0]) else None
        if testa:   # una tabella: la prima riga dice che cosa c'e' nelle colonne
            return [testa, *(_riga([pulito(x, livello + 2) for x in r], parole, coppie, testa) for r in v[1:])]
        return [pulito(x, livello + 1) for x in v]
    return pulito(argomenti)


def nella_risposta(stato: dict, testo: str) -> str:
    if not isinstance(testo, str) or len(testo) > 60_000 or not _COPPIA.search(testo):
        return testo
    parole, coppie = _letto(stato)
    return _nel_testo(testo, parole, coppie) if coppie else testo
