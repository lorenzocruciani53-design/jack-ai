"""La lavagna: un documento o un codice scritto da Jack si apre accanto alla chat, si modifica a mano e si chiede
a Jack di cambiarne un pezzo («rendi piu' formale questo paragrafo»). Qui c'e' solo la modifica chiesta a Jack:
il resto (aprire, scrivere, copiare, scaricare) e' nella pagina (static/lavagna.js).

Jack riscrive SOLO il pezzo scelto (o tutto, se non e' scelto niente) e risponde con il testo nuovo e basta."""
from __future__ import annotations

import re

MAX_TESTO = 60_000
MAX_RICHIESTA = 1_000

_ISTRUZIONI = """Lavori su {cosa} aperto nella «lavagna» di Jack, un assistente italiano.
Ti viene chiesta una modifica. {dove}
Regole:
- Rispondi SOLO con il testo nuovo che va al posto di quello da cambiare: niente spiegazioni, niente saluti,
  niente «Ecco», niente ``` intorno.
- Cambia solo quello che serve per la richiesta; il resto resta identico (stessa lingua, stesso stile, stessa
  formattazione{codice}).
- Se la richiesta non si puo' fare, restituisci il testo uguale."""


def _pulisci(risposta: str) -> str:
    t = re.sub(r"<think>.*?</think>", "", risposta or "", flags=re.S).strip()
    m = re.fullmatch(r"```[\w+#.-]*\n(.*?)\n?```", t, flags=re.S)  # tutto dentro un blocco di codice
    if m:
        t = m.group(1)
    return t


def messaggi(testo: str, inizio: int, fine: int, richiesta: str, codice: bool, linguaggio: str) -> list[dict]:
    testo = testo[:MAX_TESTO]
    inizio, fine = max(0, min(inizio, len(testo))), max(0, min(fine, len(testo)))
    scelto = testo[inizio:fine] if fine > inizio else ""
    cosa = f"un codice ({linguaggio or 'programma'})" if codice else "un documento"
    if scelto:
        dove = ("Va cambiato SOLO il pezzo segnato tra <<<DA_CAMBIARE>>> e <<<FINE>>>; il resto e' contesto da non "
                "riscrivere. Restituisci solo il pezzo nuovo.")
        corpo = f"{testo[:inizio]}<<<DA_CAMBIARE>>>{scelto}<<<FINE>>>{testo[fine:]}"
    else:
        dove = "Va cambiato tutto il testo qui sotto: restituiscilo intero, modificato."
        corpo = testo
    return [
        {"role": "system", "content": _ISTRUZIONI.format(cosa=cosa, dove=dove,
                                                         codice=", stessi nomi e stessa indentazione" if codice else "")},
        {"role": "user", "content": f"Richiesta: {richiesta[:MAX_RICHIESTA]}\n\nTesto:\n{corpo}"},
    ]


async def modifica(testo: str, inizio: int, fine: int, richiesta: str, codice: bool = False, linguaggio: str = "") -> str:
    """Il pezzo nuovo (o il testo intero, se non era scelto niente). '' se Jack non ha risposto."""
    from . import ai_router  # qui: ai_router e' grande, si carica solo quando serve

    nuovo = _pulisci(await ai_router.chiamata_di_servizio(messaggi(testo, inizio, fine, richiesta, codice, linguaggio)))
    return nuovo.replace("<<<DA_CAMBIARE>>>", "").replace("<<<FINE>>>", "")
