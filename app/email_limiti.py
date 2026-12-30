"""Quante email puo' mandare Jack, e a chi.

Il servizio che le spedisce ne da' un tanto al giorno per tutto Jack (Brevo gratis: 300). Finite quelle nessuno si iscrive piu', nessuno
ritrova la password e nessuno riceve un codice. Percio' si contano tutte qui, genere per genere:
- ogni genere ha una parte sua, che gli altri non possono finire: mille iscrizioni finte non tolgono i codici a chi un account ce l'ha;
- allo stesso indirizzo ne arriva un numero ragionevole: Jack non e' il modo per riempire la casella di un altro;
- chi le fa partire (una rete, un account) ne ha un tanto al giorno. E il conto di uno non chiude la porta a un altro: chi chiede dieci
  volte la password di Rita da casa sua non impedisce a Rita di chiederla da casa propria.
Quando stanno per finire lo dice la sentinella («Email del giorno»). Con un piano piu' grande si scrive EMAIL_AL_GIORNO sul server.

Il posto si prende PRIMA di preparare il link o il codice (with posto(...)): quello nuovo fa scadere quello di prima, e se poi l'email non
partisse la persona resterebbe senza nessuno dei due. Degli indirizzi si tiene solo un'impronta, per un giorno."""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import os
import threading
import time
from contextvars import ContextVar
from typing import NamedTuple

from . import config, tentativi

GIORNO = 86400


class EmailError(Exception):
    """L'email non e' partita. stato: quello che ha risposto il servizio; forse: non si sa (non ha risposto in tempo), quindi si conta."""

    def __init__(self, testo: str = "", stato: int = 0, forse: bool = False):
        super().__init__(testo)
        self.stato, self.forse = stato, forse


class TroppeEmail(EmailError):
    """Per adesso basta. tra: secondi da aspettare; di_tutti: sono finite per tutto Jack, non per questa persona."""

    def __init__(self, tra: float = 3600, di_tutti: bool = False):
        super().__init__("Troppe email in poco tempo.")
        self.tra, self.di_tutti = max(60, int(tra)), di_tutti


class Genere(NamedTuple):
    nome: str            # come lo si dice a chi gestisce Jack
    riserva: int = 0     # quante, su cento del giorno, gli altri generi non possono prendersi
    stessi: tuple = ()   # ((quante, in quante ore), ...) allo stesso indirizzo, chieste dalla stessa rete o dallo stesso account
    a_uno: int = 0       # al giorno allo stesso indirizzo, chiunque le chieda
    da_uno: int = 0      # al giorno, chieste dalla stessa rete o dallo stesso account


GENERI = {
    "password": Genere("link per la password", 10, ((3, 1), (6, 24)), 20, 20),
    "iscrizione": Genere("iscrizioni nuove", 10, ((4, 1), (6, 24)), 12, 30),
    "codice": Genere("codici di conferma", 15, ((10, 1),), 25, 25),
    "avviso": Genere("avvisi di sicurezza", 10, (), 25),
    "pagamento": Genere("ricevute e disdette", 5, (), 30),
    "invito": Genere("inviti nei Team", 0, (), 3, 30),
    "segnalazione": Genere("segnalazioni", 0, (), 60),  # a chi gestisce Jack: le altre restano in Gestione
    "posto": Genere("posti liberi", 0, (), 2),           # a chi e' in lista d'attesa (posti.py)
    "comodo": Genere("copie settimanali", 0, (), 5),     # la copia dei dati, l'email di prova
}   # un genere che non c'e' qui («gestione»: gli avvisi a chi gestisce Jack) parte sempre, e si conta soltanto

_DI_OGNUNO = tentativi.Registro("email", tenuta=GIORNO)                    # genere|a chi|chi la chiede -> orari
_TUTTE = tentativi.Registro("email-tutte", a_tuple=True, tenuta=GIORNO)   # genere|ora -> (quante, ultima)
_lock = threading.Lock()
_preso: ContextVar[list | None] = ContextVar("email_posto_preso", default=None)  # il posto in cui siamo: vuoto quando e' finito
_pulito = [0.0]


def al_giorno() -> int:
    """Quante ne da' il servizio in un giorno, per tutto Jack."""
    try:
        return max(10, int(os.environ.get("EMAIL_AL_GIORNO", "")))
    except ValueError:
        from . import email_sender
        return {"brevo": 300, "resend": 100}.get(email_sender.servizio_configurato(), 400)


def _impronta(testo: str) -> str:
    return hmac.new((config.SECRET_KEY or "jack").encode(), ("email|" + testo.strip().lower()).encode(), hashlib.sha256).hexdigest()[:20]


def _usate() -> dict[str, int]:
    """Per genere, nelle ultime ventiquattro ore."""
    da, conti = int(time.time() // 3600) - 24, {}
    for chiave, (quante, _ultima) in list(_TUTTE.items()):
        genere, _, ora = chiave.rpartition("|")
        if int(ora) > da:
            conti[genere] = conti.get(genere, 0) + int(quante)
        else:
            dict.pop(_TUTTE, chiave, None)
    return conti


def _comuni(usate: dict[str, int], tutte: int) -> int:
    """Quante ne restano per chiunque: tolte quelle partite e quelle tenute da parte, genere per genere."""
    return tutte - sum(max(usate.get(g, 0), GENERI[g].riserva * tutte // 100 if g in GENERI else 0) for g in {*GENERI, *usate})


def _chiavi(genere: str, destinatario: str, chi: str) -> tuple[str, str, str]:
    a, da = _impronta(destinatario), _impronta(chi) if chi else ""
    return f"{genere}|{a}|", f"{genere}|{a}|{da or '-'}", f"{genere}||{da}" if da else ""


def _controlla(genere: str, chiavi: tuple[str, str, str], suo: bool = False) -> None:
    g, adesso = GENERI.get(genere), time.time()
    if not g:
        return
    a_lui, stessi, da_lui = chiavi
    for chiave, quante, ore in ((a_lui, 0 if suo else g.a_uno, 24), *((stessi, n, ore) for n, ore in g.stessi), (da_lui, g.da_uno, 24)):
        orari = [t for t in tentativi.recenti(_DI_OGNUNO, chiave, GIORNO) if adesso - t < ore * 3600] if chiave and quante else []
        if quante and len(orari) >= quante:
            raise TroppeEmail(orari[-quante] + ore * 3600 - adesso)
    usate, tutte = _usate(), al_giorno()
    if max(0, _comuni(usate, tutte)) + max(0, g.riserva * tutte // 100 - usate.get(genere, 0)) < 1:
        raise TroppeEmail(3600, di_tutti=True)


def controlla(genere: str, destinatario: str, chi: str = "") -> None:
    """TroppeEmail se un'email cosi' adesso non partirebbe. Non prende il posto: e' per chi, prima di mandarla, ha da fare un lavoro lungo."""
    with _lock:
        _controlla(genere, _chiavi(genere, destinatario, chi))


def c_e(genere: str, destinatario: str, chi: str = "") -> bool:
    """Un'email cosi' adesso partirebbe? (non prende il posto)"""
    try:
        controlla(genere, destinatario, chi)
        return True
    except TroppeEmail:
        return False


def _prendi(genere: str, destinatario: str, chi: str, suo: bool = False) -> tuple:
    chiavi, adesso = _chiavi(genere, destinatario, chi), time.time()
    with _lock:
        _controlla(genere, chiavi, suo)
        if adesso - _pulito[0] > 3600:
            _pulito[0] = adesso
            for k in [k for k, v in _DI_OGNUNO.items() if not v or adesso - v[-1] > GIORNO]:
                dict.pop(_DI_OGNUNO, k, None)
        for chiave in filter(None, chiavi) if genere in GENERI else ():
            tentativi.aggiungi(_DI_OGNUNO, chiave, adesso)
        ora = f"{genere}|{int(adesso // 3600)}"
        _TUTTE[ora] = (_TUTTE.get(ora, (0, 0))[0] + 1, adesso)
    return chiavi, adesso, ora


def _lascia(chiavi: tuple, quando: float, ora: str) -> None:
    with _lock:
        for chiave in filter(None, chiavi):
            orari = list(_DI_OGNUNO.get(chiave, []))
            if quando in orari:
                orari.remove(quando)  # uno solo: due email possono avere lo stesso orario
            if orari:
                _DI_OGNUNO[chiave] = orari
            else:
                _DI_OGNUNO.pop(chiave, None)
        quante = _TUTTE.get(ora, (0, 0))[0] - 1
        if quante > 0:
            _TUTTE[ora] = (quante, quando)
        else:
            _TUTTE.pop(ora, None)


@contextlib.contextmanager
def posto(genere: str, destinatario: str, chi: str = "", suo: bool = False):
    """Il posto per un'email: TroppeEmail se per adesso basta. chi: la rete o l'account che la fa partire («» se non conta).
    suo: la chiede da un browser da cui e' gia' entrato, e chi gli riempie la casella da fuori non gli toglie il posto. Dentro si prepara e si manda; se non parte, il posto torna libero. Un posto dentro l'altro e' lo stesso posto."""
    if _preso.get():
        yield
        return
    preso, aperto = _prendi(genere, destinatario, chi, suo), [True]
    segno = _preso.set(aperto)
    try:
        yield
    except Exception as exc:
        if not getattr(exc, "forse", False):
            _lascia(*preso)
        raise
    finally:
        aperto.clear()  # un lavoro partito da qui dentro, e rimasto in sottofondo, non ha piu' questo posto
        _preso.reset(segno)


def stanno_finendo() -> str:
    """Per la sentinella: la frase per chi gestisce Jack, o «» se bastano."""
    usate, tutte = _usate(), al_giorno()
    if not usate or _comuni(usate, tutte) > tutte // 10:
        return ""
    piu = max(usate, key=lambda g: usate[g])
    meta = piu in GENERI and usate[piu] * 2 > sum(usate.values())
    return (f"Il servizio ne dà {tutte} al giorno e quelle per tutti sono quasi finite."
            + (f" Più di metà sono {GENERI[piu].nome}: se non te lo aspetti, qualcuno ci sta provando." if meta else "")
            + " Chi ha già un account riceve ancora codici e link; iscrizioni e inviti possono fermarsi fino a domani.")


def azzera() -> None:
    """Per le prove."""
    with _lock:
        _DI_OGNUNO.clear()
        _TUTTE.clear()
