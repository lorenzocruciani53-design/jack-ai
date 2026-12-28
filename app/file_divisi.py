"""«PREV_88.pdf; preventivo.pdf; scansione4.pdf» scritto come un nome solo (AI vera, 28/12/2026).

Il PC lo divideva e spostava tutti i file; i controlli del server (i preventivi ancora validi non vanno fra gli scaduti, i file che l'utente non vuole toccati) cercavano un file che si chiama cosi',
non lo trovavano, e lasciavano passare. Qui si divide prima di ogni controllo, con la stessa regola del PC: cosi' tutti e due vedono gli stessi file."""
from __future__ import annotations

from . import file_pc


def uno_per_uno(a: dict) -> dict:
    """Gli stessi argomenti, con un file per voce. Lo stesso oggetto se non c'e' niente da dividere."""
    f = a.get("file")
    voci = [f] if isinstance(f, str) else f if isinstance(f, list) else []
    if not any(isinstance(x, str) and any(s in x for s in ";,\n") for x in voci):
        return a
    divisi = [y for x in voci for y in (file_pc._piu_d_uno(x) if isinstance(x, str) and len(x) < 20_000 else [x])]
    return {**a, "file": divisi} if len(divisi) != len(voci) else a
