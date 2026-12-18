"""Compiti di notte e buongiorno.

- «Avvisami se…» (sorveglianza): un'attività programmata che si ripete (ogni 3 ore, ogni giorno…) e
  controlla una cosa, per esempio il prezzo di un volo. Finché la condizione non è vera non lascia
  niente: nessuna chat, nessuna notifica. Quando lo diventa lascia il risultato in una chat nuova, manda
  la notifica e smette. Dopo 30 giorni smette comunque, per non consumare le quote per sempre.
- Buongiorno: ogni mattina Jack prepara il riepilogo della giornata (tempo, impegni, notizie) e lo tiene
  pronto: «Alexa, chiedi a Jack il buongiorno» lo legge subito, senza aspettare l'AI.

Tutto sta scritto in testa al testo del promemoria (come «[ogni giorno]» e «[da fare]»), così non serve
cambiare la tabella."""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from . import preferenze
from .promemoria import FUSO

BUONGIORNO = "[buongiorno] "
GIORNI_SORVEGLIANZA = 30
MAX_SORVEGLIANZE = 3
MAX_CONDIZIONE = 200
BRIEFING = ("Prepara il mio buongiorno di oggi, da leggere ad alta voce in meno di un minuto: giorno e data, "
            "che tempo fa oggi dove abito (se non lo sai, a Roma), i miei promemoria e impegni di oggi se ne ho, "
            "e tre notizie importanti di oggi in una riga ciascuna. Tono caldo, niente elenchi puntati né titoli.")
_SORVEGLIA = re.compile(r"^\[avvisa se \(fino al (\d{4}-\d{2}-\d{2})\): (.+?)\] ", re.S)
_ESITO = re.compile(r"\n?\s*ESITO:\s*(S[IÌ]|NO)\W*\s*$", re.I)


def componi(richiesta: str, avvisa_se: str = "", buongiorno: bool = False) -> str:
    """Il testo da salvare nel promemoria."""
    richiesta = (richiesta or "").strip()
    if buongiorno:
        return BUONGIORNO + (richiesta or BRIEFING)
    condizione = re.sub(r"[\[\]\n]+", " ", avvisa_se or "").strip()[:MAX_CONDIZIONE]
    if condizione:
        fino = (datetime.now(FUSO).date() + timedelta(days=GIORNI_SORVEGLIANZA)).isoformat()
        return f"[avvisa se (fino al {fino}): {condizione}] {richiesta}"
    return richiesta


def leggi(richiesta: str) -> tuple[str, str, str, date | None]:
    """(tipo, condizione, compito, scadenza): tipo è "", "sorveglia" o "buongiorno"."""
    if richiesta.startswith(BUONGIORNO):
        return "buongiorno", "", richiesta.removeprefix(BUONGIORNO).strip() or BRIEFING, None
    m = _SORVEGLIA.match(richiesta)
    if m:
        return "sorveglia", m.group(2).strip(), richiesta[m.end():].strip(), date.fromisoformat(m.group(1))
    return "", "", richiesta, None


def sorveglianze(promemoria_utente: list[dict]) -> int:
    return sum(1 for p in promemoria_utente if "[avvisa se (fino al " in p.get("testo", ""))


def scaduta(scadenza: date | None) -> bool:
    return bool(scadenza) and datetime.now(FUSO).date() > scadenza


def istruzioni(tipo: str, condizione: str, compito: str) -> str:
    if tipo == "sorveglia":
        return ("È l'ora di un controllo che mi hai promesso di fare da solo. Fallo adesso, cercando i dati "
                f"aggiornati:\n{compito}\n\nDevi avvisarmi SOLO SE: {condizione}\n"
                "Scrivi il risultato in breve (con i numeri e il link se ci sono). Poi, come ULTIMA riga, scrivi "
                "esattamente «ESITO: SÌ» se la condizione è vera adesso, oppure «ESITO: NO» se non lo è o se non "
                "hai potuto verificarlo.")
    if tipo == "buongiorno":
        return f"È mattina: {compito}"
    return f"E' l'ora di un'attività che ti avevo chiesto di fare: falla adesso e scrivi il risultato.\n{compito}"


def esito(risposta: str) -> tuple[bool, str]:
    """(condizione avverata?, testo senza la riga ESITO). Senza la riga si considera NO: meglio tacere."""
    m = _ESITO.search(risposta or "")
    if not m:
        return False, (risposta or "").strip()
    return m.group(1).upper() != "NO", risposta[:m.start()].strip()


def salva_buongiorno(username: str, testo: str) -> None:
    oggi = datetime.now(FUSO).date().isoformat()
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_buongiorno", {"giorno": oggi, "testo": testo[:4000]}))


def buongiorno_di_oggi(username: str) -> str:
    """Il buongiorno preparato stamattina, o "" se oggi non c'è."""
    salvato = preferenze.interni(username).get("_buongiorno") or {}
    return salvato.get("testo", "") if salvato.get("giorno") == datetime.now(FUSO).date().isoformat() else ""
