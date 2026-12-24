"""I «neuroni» gratuiti di Cloudflare: quanti ne ha usati Jack nelle ultime 24 ore.

Sono 10.000, in comune fra tutto quello che Jack gli chiede: le AI che scrivono (30-150 a risposta), le foto (un centinaio), la voce, e il confronto per
significato, che con 0,03 a domanda ritrova le schede del manuale e le cose dette nelle chat. Quando le AI li finivano si fermava anche quello, per ore, e
Jack sbagliava di piu' proprio quando gli restavano le AI meno brave (24/12/2026: spento da sera a pomeriggio). Qui si contano: le AI e le foto si fermano un
po' prima (al loro posto rispondono gli altri servizi), e quello che resta basta al significato di migliaia di domande.

Il conto e' una stima: i token che il servizio dichiara, o la lunghezza dei testi. Se finiscono prima di quanto dica il conto, il conto si corregge.
Un numero per ogni ora, in memoria; si salva ogni tanto, cosi' un riavvio non lo azzera."""
from __future__ import annotations

import sys
import threading
import time

GRATIS = 10_000
PER_IL_SIGNIFICATO = 500   # da qui in poi niente AI e niente foto
PER_LE_DOMANDE = 200       # ...e da qui nemmeno le chat vecchie da ritrasformare: restano le domande di adesso e la voce
CARATTERI_PER_TOKEN = 3.3
SALVA_OGNI = 5 * 60
_RIGA = "_neuroni"         # riga interna, come «_uso_gratis»
# Neuroni per milione di token letti e scritti (developers.cloudflare.com/workers-ai/platform/pricing, 24/12/2026).
PREZZI = {
    "@cf/google/gemma-4-26b-a4b-it": (9_091, 27_273),
    "@cf/openai/gpt-oss-120b": (31_818, 68_182),
    "@cf/qwen/qwen3.8-27b": (40_909, 290_909),
    "@cf/zai-org/glm-4.7-flash": (5_500, 36_400),
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast": (26_668, 204_805),
    "@cf/baai/bge-m3": (1_075, 0),
}
SCONOSCIUTO = (30_000, 100_000)   # un modello nuovo: meglio contarlo troppo che niente
FOTO, FOTO_LETTA = 105, 22        # FLUX.2 klein 4B, fino a un megapixel; FLUX.1 schnell una sessantina
VOCE_AL_MINUTO = 47

_guardia = threading.Lock()
_ore: dict[int, float] = {}
_salvati = {"quando": 0.0, "ore": {}}


def _adesso() -> int:
    return int(time.time() // 3600)


def _aggiungi(quanti: float) -> None:
    if quanti <= 0:
        return
    with _guardia:
        ora = _adesso()
        _ore[ora] = _ore.get(ora, 0.0) + quanti
        for vecchia in [o for o in _ore if o <= ora - 25]:
            del _ore[vecchia]


def usati() -> float:
    """Nelle ultime 24 ore (l'ora di ieri a quest'ora conta ancora: non si sa in che minuto sono stati usati)."""
    da = _adesso() - 24
    with _guardia:
        return sum(n for o, n in _ore.items() if o >= da)


def token(caratteri: int) -> float:
    return caratteri / CARATTERI_PER_TOKEN


def segna(modello: str, letti: float = 0, scritti: float = 0, uso: dict | None = None) -> None:
    """Una chiamata riuscita: i token dichiarati dal servizio (uso), se ci sono, o quelli stimati."""
    if isinstance(uso, dict):
        letti = uso.get("prompt_tokens") or letti
        scritti = uso.get("completion_tokens") or scritti
    entrata, uscita = PREZZI.get(modello, SCONOSCIUTO)
    _aggiungi((letti * entrata + scritti * uscita) / 1_000_000)


def segna_foto(letta: bool = False) -> None:
    _aggiungi(FOTO + (FOTO_LETTA if letta else 0))


def segna_voce(secondi: float) -> None:
    _aggiungi(VOCE_AL_MINUTO * secondi / 60)


def basta_per(modello: str) -> bool:
    """C'e' posto per questo modello? Il significato e la voce arrivano in fondo, gli altri si fermano prima."""
    return "bge" in modello or "whisper" in modello or usati() < GRATIS - PER_IL_SIGNIFICATO


def basta_per_gli_indici() -> bool:
    return usati() < GRATIS - PER_LE_DOMANDE


def finiti() -> None:
    """Il servizio dice che sono finiti. Se il conto ci era vicino, la stima era bassa: si corregge. Se era lontano li ha usati qualcun altro (le prove dal
    PC): non si sa quando tornano, e le AI riprovano da sole ogni tanto."""
    contati = usati()
    if GRATIS / 2 <= contati < GRATIS:
        with _guardia:
            for o in _ore:
                _ore[o] *= GRATIS / contati


def carica() -> None:
    """All'avvio: il conto di prima del riavvio."""
    from . import preferenze

    try:
        prima = preferenze.interni(_RIGA).get("_ore") or {}
        ore = {int(o): float(n) for o, n in prima.items() if int(o) >= _adesso() - 24}
    except Exception as exc:  # noqa: BLE001 - senza il conto si riparte da zero, come prima
        print(f"[neuroni] conto di prima non riletto: {exc!r}", file=sys.stderr)
        return
    with _guardia:
        for o, n in ore.items():
            _ore[o] = _ore.get(o, 0.0) + n
        _salvati["ore"] = dict(_ore)


def salva(subito: bool = False) -> bool:
    """Dal giro di ogni minuto (in un thread), al massimo ogni SALVA_OGNI e solo se e' cambiato qualcosa; allo spegnimento subito."""
    with _guardia:
        ore = {o: round(n, 1) for o, n in _ore.items()}
        if ore == _salvati["ore"] or (not subito and time.monotonic() - _salvati["quando"] < SALVA_OGNI and _salvati["quando"]):
            return False
        _salvati["quando"] = time.monotonic()
    from . import preferenze

    try:
        preferenze.aggiorna_interni(_RIGA, lambda d: d.__setitem__("_ore", {str(o): n for o, n in ore.items()}))
    except Exception as exc:  # noqa: BLE001 - si riprova al prossimo giro
        print(f"[neuroni] conto non salvato: {exc!r}", file=sys.stderr)
        return False
    _salvati["ore"] = ore
    return True


def azzera() -> None:
    """Per i test."""
    with _guardia:
        _ore.clear()
        _salvati.update(quando=0.0, ore={})
