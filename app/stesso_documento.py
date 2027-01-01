"""Un Word riscritto per intero dall'AI resta lo stesso Word: i titoli, i grassetti, l'intestazione (1/1/2027).

Provando Jack con un'AI vera: «toglimi l'articolo 5 dallo statuto». L'AI rimandava tutto il testo, e da li' nasceva un documento nuovo: titoli diventati righe normali, l'intestazione sparita, e «(In cima a ogni pagina: …)», che scrive
l'app quando legge, finito dentro all'ultimo articolo. Qui le righe nuove si confrontano con quelle di prima, e si cambiano solo quelle diverse, dentro allo stesso documento.
- somiglia():  e' lo stesso documento, con qualche riga cambiata?
- rifatto():   il documento con le righe nuove. None = non si riesce, e si fa come prima;
- pulite():    le righe di un testo, senza quelle che ci ha messo l'app leggendolo.
Solo regole. Sta sul server."""
from __future__ import annotations

import difflib
import re

from . import nel_documento

TIPI = nel_documento.TIPI
RIGHE, PEZZI = 3000, 120
_DELL_APP = re.compile(r"\s{0,3}\((?:In cima|In fondo) a ogni pagina: [^\n]{0,1100}?\)(?=\s{0,3}(?:$|\n))")
_SEGNI = re.compile(r"^\s{0,8}(?:#{1,4}\s+|[-–•·*▪◦○●]\s+)|\*\*|__|^\s{0,3}(?:-{3,}|_{3,}|\*{3,})\s*$")


def _piatta(t: str) -> str:
    return " ".join(_SEGNI.sub("", str(t)).replace("’", "'").replace("“", '"').replace("”", '"').split()).lower()


def pulite(testo) -> list[str]:
    """Le righe, senza i segni di Markdown e senza le note dell'app."""
    t = _DELL_APP.sub("", str(testo or "").replace("\r\n", "\n"))
    return [r for riga in t.split("\n")[:RIGHE] if (r := " ".join(_SEGNI.sub("", riga).split()))]


def somiglia(vecchie: list[str], nuove: list[str]) -> bool:
    """Almeno meta' delle righe sono le stesse, o quasi le stesse."""
    if len(vecchie) < 3 or len(nuove) < 3 or len(vecchie) > RIGHE or len(nuove) > RIGHE:
        return False
    a, b = list(map(_piatta, vecchie)), set(map(_piatta, nuove))
    uguali = sum(len(x) for x in a if x in b)
    if uguali * 2 >= sum(map(len, a)):
        return True
    return len(a) <= 400 and difflib.SequenceMatcher(None, " ".join(a)[:20_000].split(), " ".join(map(_piatta, nuove))[:20_000].split(), False).ratio() > 0.72


def _cambi(vecchie: list[str], nuove: list[str]) -> list[tuple[int, int, int, int]]:
    """I punti dove cambiano, dal fondo: [(da, a) in quelle di prima, (da, a) in quelle nuove]. Due punti attaccati sono uno solo."""
    punti = [list(c[1:]) for c in difflib.SequenceMatcher(None, list(map(_piatta, vecchie)), list(map(_piatta, nuove)), False).get_opcodes() if c[0] != "equal"]
    fuori: list[list[int]] = []
    for p in punti:
        if fuori and p[0] - fuori[-1][1] < 1:
            fuori[-1][1], fuori[-1][3] = p[1], p[3]
        else:
            fuori.append(p)
    return [tuple(p) for p in reversed(fuori)]


def rifatto(dati: bytes, nome: str, nuove: list[str]) -> bytes | None:
    """Lo stesso documento, con dentro quelle righe. Alla fine si rilegge: se non dice proprio quello, None."""
    if "." + nome.rsplit(".", 1)[-1].lower() not in TIPI or not nuove:
        return None
    try:
        vecchie = nel_documento.righe(dati, nome)
        nuove = [" ".join(r.split()) for r in nuove]
        cambi = _cambi(vecchie, nuove)
        if not cambi or len(cambi) > PEZZI or len(vecchie) > RIGHE:
            return None
        for da, a, n_da, n_a in cambi:   # dal fondo: le righe di sopra restano al numero che avevano
            for sopra, sotto in ((1, 0), (0, 1), (1, 1), (3, 2), (6, 4)):   # insieme a quelle vicine: la stessa riga puo' esserci due volte
                x, y = max(0, da - sopra), min(len(vecchie), a + sotto)
                blocco, messo = vecchie[x:y], [*vecchie[x:da], *nuove[n_da:n_a], *vecchie[a:y]]
                if len(blocco) < 2 and len(vecchie) > 1 or not messo:
                    continue
                try:
                    fatto = nel_documento.piu_righe(dati, nome, "\n".join(blocco), "\n".join(messo))
                except nel_documento.Errore:
                    continue
                if fatto:
                    dati = fatto[0]
                    vecchie = [*vecchie[:da], *nuove[n_da:n_a], *vecchie[a:]]
                    break
            else:
                return None
        return dati if list(map(_piatta, nel_documento.righe(dati, nome))) == list(map(_piatta, nuove)) else None
    except (nel_documento.Errore, ValueError, KeyError):
        return None
