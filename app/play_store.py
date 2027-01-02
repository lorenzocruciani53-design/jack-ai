"""Jack preso dal Play Store (negozio/): li' non si compra niente. Google vuole che in un'app del suo negozio le cose digitali si
paghino con lui; un'app dove si entra e si usa quello che si ha gia' invece va bene, se non vende e non porta a pagare altrove.

Quell'app si fa riconoscere con una parola in piu' nel nome del browser (negozio/prepara_negozio.py), cosi' la sa il server e la sa la
pagina (dalNegozio, static/aspetto.js). Disdire, recedere ed eliminare l'account si puo' sempre. Sul sito e nelle altre app non cambia niente."""
from __future__ import annotations

from contextvars import ContextVar

SEGNO = "JackNegozio"
NON_SI_COMPRA = "Da questa app non si compra niente."
# Con che nome Chrome riapre l'app alla fine di un accesso: il nome interno di ognuna delle due.
SCHEMA_SITO, SCHEMA_NEGOZIO = "com.lorenzocruciani.jack", "space.jack.app"

# Per le AI che rispondono (ai_router, assistenza).
ALL_AI = (" ADESSO chi ti scrive usa l'app presa dal Play Store: da quell'app non si compra niente. Non proporre piani o ricariche, non dire prezzi "
          "e non dire dove si paga; se chiede come si compra, di' solo che da questa app non si compra niente.")

_QUI: ContextVar[bool] = ContextVar("jack_negozio", default=False)


def segna(scope) -> None:
    """Chi fa questa richiesta usa l'app del negozio? Si segna una volta, quando la richiesta entra (main.py)."""
    _QUI.set(any(nome == b"user-agent" and SEGNO.encode() in valore for nome, valore in scope.get("headers") or ()))


def qui() -> bool:
    return _QUI.get()


def schema(negozio: bool) -> str:
    return SCHEMA_NEGOZIO if negozio else SCHEMA_SITO
