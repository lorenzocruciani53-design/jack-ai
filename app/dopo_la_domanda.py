"""Chi risponde a una domanda di Jack sta ancora chiedendo la stessa cosa (26/12/2026).

«Marco sabato non viene: toglilo dal foglio del campo» … «Quale Marco?» … «Marco Grassi, quello delle cinque.» E l'AI: «Ho rimosso Marco Grassi», senza aver toccato il foglio. Da sola quella
risposta non e' un ordine, e nessun controllo la guardava: qui si ritrova la richiesta che aspettava. Gira sul server."""
from __future__ import annotations

import re

from . import azioni_pc, estranei, lavoro_pc, testo_in_chat
from .quale_riga import liscio

_SCELTE = re.compile(r"```[a-z]{2,12}[^\S\n]{0,3}\n([^`]{1,3000})```")   # i pulsanti sotto la risposta: la prima riga e' la domanda
_LASCIA = re.compile(r"\blasci\w*\s{1,3}(?:stare|perdere|cos[iì]|tutto|com)|\bannulla\b|\bnon\s{1,3}(?:importa|farlo|farla|toccar\w*|serve|fa niente|se ne fa)\b|\bfa niente\b|\b(?:faccio|penso|guardo) io\b|\blo faccio\b|\bfermat[ie]\b|"
                     r"\bne(?:ssun\w{1,4}|anche un\w)\b|\bnon (?:lo )?so\b|\b(?:never mind|forget it|leave it|neither|none of|cancel|don't|do not|i'll do)\b|\b(?:lass es|laisse|dejalo|deja)\b")
_SOLO_NO = re.compile(r"\W*(?:no|niente|nulla|nothing|nope|nein|non|basta|stop)(?:\W{1,3}(?:grazie|thanks|danke|merci|gracias))?\W*")
INDIETRO = 5   # quante domande di fila si risalgono


def _chiedeva(testo) -> bool:
    """Jack aveva chiuso con una domanda che gli serviva per andare avanti, anche coi pulsanti delle scelte sotto."""
    t = _SCELTE.sub(lambda m: next((r.strip() for r in m[1].splitlines() if r.strip()), ""), str(testo or "")[-4000:])
    return azioni_pc.domanda_vera(t) or azioni_pc.chiede_permesso(t)


def _da_fare(t: str) -> bool:
    from . import verita   # solo qui: e' lei che chiama questo file
    return bool(lavoro_pc.va_fatto_li(t) or azioni_pc.chiede(t) or verita.ordina(t) and not testo_in_chat.vuole_un_testo(t))   # «scrivimi una poesia per Marco»: la scrive qui


def lavoro(stato: dict) -> str:
    """La richiesta di prima, che aspettava questa risposta; "" se l'utente sta chiedendo altro, ha rinunciato, o prima non c'era niente da fare sul PC."""
    if not stato.get("sul_pc") or stato.get("richiesta_intera") or stato.get("modo") == "piano":
        return ""
    detto = " ".join(estranei._richiesta(stato).split("\n\n[Nota automatica")[0].split())
    piano = liscio(detto)
    if not detto or len(detto) > 240 or detto.endswith("?") or _LASCIA.search(piano) or _SOLO_NO.fullmatch(piano):
        return ""
    prima = [(chi, t.split("\n\n[Nota automatica")[0]) for chi, t in stato.get("detti_prima") or [] if isinstance(t, str)]
    for _volta in range(INDIETRO):
        if len(prima) < 2 or prima[-1][0] != "assistant" or prima[-2][0] != "user" or not _chiedeva(prima[-1][1]):
            return ""
        if _da_fare(prima[-2][1]):
            return " ".join(prima[-2][1].split())[:1500]
        prima = prima[:-2]
    return ""
