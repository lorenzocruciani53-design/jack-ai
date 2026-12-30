"""Conferme via email per i cambi importanti dell'account, e gli avvisi di sicurezza.

1. CODICE DI CONFERMA: per cambiare la password, cambiare l'email o eliminare l'account non basta la password:
   Jack manda un codice di sei cifre all'email dell'account e il cambio avviene solo scrivendolo. Cosi' chi ha
   scoperto la password (o trova Jack aperto su un telefono) non puo' prendersi l'account. Il codice vale 10
   minuti, si puo' sbagliare 5 volte, ne parte uno al minuto. Si salva solo la sua impronta, mai il codice.
   Senza un servizio email (Jack sul proprio PC) o senza un'email confermata il codice non serve: non saprebbe
   dove arrivare, e chiederlo vorrebbe dire chiudere fuori la persona.
2. AVVISI: dopo il cambio arriva un'email che lo racconta («La password e' stata cambiata»), con cosa fare se non
   e' stato lui. Anche per un accesso da un dispositivo nuovo e per la verifica in due passaggi.

I dati stanno tra i dati di servizio dell'utente (preferenze.interni, chiave «_codici»).
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import secrets
import time
from datetime import datetime, timezone

from . import config, dispositivi, email_limiti, email_sender, piani, preferenze, users

VALIDO_MINUTI = 10
TENTATIVI = 5
ATTESA_NUOVO = 60  # secondi tra un codice e il prossimo
_CHIAVE = "_codici"

# azione -> come si dice nell'email («Hai chiesto di ...»)
AZIONI = {
    "password": "cambiare la password",
    "email": "cambiare l'email",
    "elimina": "eliminare l'account",
    "pin": "scegliere un PIN nuovo",
}


TROPPO_PRESTO = "Aspetta {} secondi prima di chiedere un altro codice."  # tradotta in tutte le lingue, come MESSAGGI (scripts/estrai_frasi.py)


class TroppoPresto(Exception):
    """Un codice e' appena partito: aspettare prima di chiederne un altro."""

    def __init__(self, secondi: int):
        super().__init__(TROPPO_PRESTO.format(secondi))
        self.secondi = secondi


def _impronta(username: str, azione: str, codice: str) -> str:
    chiave = (config.SECRET_KEY or "jack").encode()
    return hmac.new(chiave, f"{username}|{azione}|{codice}".encode(), hashlib.sha256).hexdigest()


def email_di(username: str) -> str:
    """L'email dell'account, solo se e' confermata (e' sicuramente sua)."""
    u = users.ottieni_utente(username) or {}
    email = str(u.get("email") or "").strip()
    return email if email and users.email_confermata(u) else ""


def serve(username: str) -> bool:
    """Il codice serve se c'e' dove mandarlo."""
    return bool(email_sender.servizio_configurato() and email_di(username))


def mascherata(email: str) -> str:
    """mario.rossi@gmail.com -> ma•••si@gmail.com (per dire dove e' arrivato il codice senza mostrarla tutta). Anche la fine, se il nome
    e' lungo: chi ha due indirizzi quasi uguali deve capire quale aprire."""
    nome, _, dominio = email.partition("@")
    return f"{nome[:2]}•••{nome[-2:] if len(nome) >= 7 else ''}@{dominio}" if dominio else email


async def manda(username: str, azione: str) -> str:
    """Crea e manda il codice. Ritorna l'email (mascherata) a cui e' andato. TroppoPresto se ne e' appena partito
    uno; email_sender.EmailError se l'invio non riesce (TroppeEmail se oggi ne ha gia' chiesti tanti: l'ultimo resta buono)."""
    if azione not in AZIONI:
        raise ValueError(azione)
    email = await asyncio.to_thread(email_di, username)
    if not email:
        raise email_sender.EmailError("Al tuo account non è collegata un'email confermata.")
    codice = f"{secrets.randbelow(1_000_000):06d}"
    adesso = time.time()
    attesa: list[int] = []

    def metti(d: dict) -> None:
        tutti = {k: v for k, v in (d.get(_CHIAVE) or {}).items() if isinstance(v, dict) and v.get("scade", 0) > adesso}
        prima = tutti.get(azione) or {}
        if adesso - float(prima.get("creato") or 0) < ATTESA_NUOVO:
            attesa.append(int(ATTESA_NUOVO - (adesso - float(prima["creato"]))) + 1)
            return
        tutti[azione] = {"impronta": _impronta(username, azione, codice), "creato": adesso,
                         "scade": adesso + VALIDO_MINUTI * 60, "errori": 0}
        d[_CHIAVE] = tutti

    with email_limiti.posto("codice", email, username):
        await asyncio.to_thread(preferenze.aggiorna_interni, username, metti)
        if attesa:
            raise TroppoPresto(attesa[0])
        try:
            await email_sender.invia_codice(email, AZIONI[azione], codice, VALIDO_MINUTI)
        except email_sender.EmailError:
            await asyncio.to_thread(dimentica, username, azione)  # cosi' si puo' riprovare subito
            raise
    return mascherata(email)


def verifica(username: str, azione: str, codice: str) -> str:
    """"ok" (e il codice non vale piu'), "sbagliato", "scaduto" (o mai chiesto) o "troppi" (troppi errori)."""
    codice = "".join(c for c in str(codice or "") if c.isdigit())
    esito = ["scaduto"]
    adesso = time.time()

    def controlla(d: dict) -> None:
        tutti = dict(d.get(_CHIAVE) or {})
        voce = dict(tutti.get(azione) or {})
        if not voce or float(voce.get("scade") or 0) <= adesso:
            tutti.pop(azione, None)
            esito[0] = "scaduto"
        elif int(voce.get("errori") or 0) >= TENTATIVI:
            esito[0] = "troppi"
        elif len(codice) == 6 and hmac.compare_digest(voce.get("impronta") or "", _impronta(username, azione, codice)):
            tutti.pop(azione, None)
            esito[0] = "ok"
        else:
            voce["errori"] = int(voce.get("errori") or 0) + 1
            tutti[azione] = voce
            esito[0] = "troppi" if voce["errori"] >= TENTATIVI else "sbagliato"
        d[_CHIAVE] = tutti

    preferenze.aggiorna_interni(username, controlla)
    return esito[0]


def dimentica(username: str, azione: str) -> None:
    def togli(d: dict) -> None:
        tutti = dict(d.get(_CHIAVE) or {})
        tutti.pop(azione, None)
        d[_CHIAVE] = tutti

    preferenze.aggiorna_interni(username, togli)


MESSAGGI = {
    "sbagliato": "Codice sbagliato: controlla l'ultima email che ti abbiamo mandato.",
    "troppi": "Troppi codici sbagliati: chiedine uno nuovo.",
}


# ---------------------------------------------------------------- avvisi di sicurezza

def quando(momento: datetime | None = None) -> str:
    """«17 dicembre 2026 alle 10:32» (ora italiana)."""
    m = (momento or datetime.now(timezone.utc)).astimezone(piani._fuso())
    mesi = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
            "novembre", "dicembre")
    return f"{m.day} {mesi[m.month - 1]} {m.year} alle {m.strftime('%H:%M')}"


def ora_di(momento: float) -> str:
    """«10:32», la stessa ora scritta nell'email."""
    return datetime.fromtimestamp(momento, piani._fuso()).strftime("%H:%M")


def cosa_fare(base: str) -> str:
    supporto = config.SUPPORTO_EMAIL
    scrivi = f" e scrivici a {email_sender.sicuro(supporto)}" if supporto else ""
    return (f'Se non sei stato tu, <a href="{base}/password-dimenticata">scegli subito una password nuova</a>'
            f"{scrivi}: chiunque sia entrato viene scollegato.")


def avvisa(username: str, tipo: str, base: str = "", dettaglio: str = "", a: str = "") -> None:
    """Manda in sottofondo l'avviso di sicurezza. tipo: password, email-cambiata (a: la vecchia email),
    due-passaggi-acceso, due-passaggi-spento, due-passaggi-assistenza (l'ha spenta chi gestisce Jack), riserve-nuove, accesso (dettaglio: il dispositivo), eliminato (a: l'email), codici-sbagliati,
    collegato (dettaglio: Google, Apple o Alexa)."""
    if not email_sender.servizio_configurato():
        return
    base = (base or config.SITE_URL).rstrip("/")
    ora = quando()
    se_no = cosa_fare(base)
    s = email_sender.sicuro
    testi = {
        "password": ("La password è stata cambiata", "Password cambiata",
                     f"La password del tuo account Jack è stata cambiata il {ora}. Gli altri dispositivi collegati "
                     "sono stati scollegati.", se_no),
        "email-cambiata": ("L'email del tuo account è cambiata", "Email cambiata",
                           f"Dal {ora} il tuo account Jack usa l'email <strong>{s(dettaglio)}</strong>: a questo "
                           "indirizzo non arriveranno più messaggi di Jack.",
                           "Se non sei stato tu, scrivici subito rispondendo a questa email"
                           + (f" o a {s(config.SUPPORTO_EMAIL)}" if config.SUPPORTO_EMAIL else "") + "."),
        "due-passaggi-acceso": ("Verifica in due passaggi accesa", "Verifica in due passaggi accesa",
                                f"Il {ora} hai acceso la verifica in due passaggi: per entrare servirà anche il codice "
                                "dell'app. Tieni al sicuro i codici di riserva.", se_no),
        "due-passaggi-spento": ("Verifica in due passaggi spenta", "Verifica in due passaggi spenta",
                                f"Il {ora} la verifica in due passaggi del tuo account è stata spenta.", se_no),
        "due-passaggi-assistenza": ("Verifica in due passaggi spenta", "Verifica in due passaggi spenta",
                                    f"Il {ora} l'assistenza di Jack ha spento la verifica in due passaggi del tuo account, su richiesta. "
                                    "Adesso per entrare basta la password: puoi riaccenderla in Impostazioni › Privacy e sicurezza.", se_no),
        "riserve-nuove": ("Codici di riserva nuovi", "Codici di riserva nuovi",
                          f"Il {ora} hai creato dei codici di riserva nuovi: quelli di prima non funzionano più. Tienili al sicuro.", se_no),
        "accesso": ("Nuovo accesso al tuo account", "Nuovo accesso",
                    f"Il {ora} qualcuno è entrato nel tuo account Jack da <strong>{s(dettaglio or 'un dispositivo')}"
                    "</strong>. Se eri tu, non devi fare niente.",
                    se_no + " Puoi scollegare i dispositivi in Impostazioni › Privacy e sicurezza."),
        "codici-sbagliati": ("Qualcuno sta provando a entrare nel tuo account", "Codici sbagliati",
                             f"Il {ora} qualcuno ha superato il primo passaggio per entrare nel tuo account Jack (la "
                             "password, o l'accesso con Google) e poi ha sbagliato il codice cinque volte. Non è entrato: "
                             "per qualche minuto nessun codice vale.", se_no),
        "collegato": (f"{dettaglio} è collegato al tuo account", f"{s(dettaglio)} collegato",
                      f"Il {ora} <strong>{s(dettaglio)}</strong> è stato collegato al tuo account Jack: da ora si può "
                      + ("parlare con Jack anche da lì." if dettaglio == "Alexa" else "entrare anche così."),
                      se_no + " Poi scollegalo in Impostazioni › "
                      + ("Connettori." if dettaglio == "Alexa" else "Account.")),
        "eliminato": ("Il tuo account è stato eliminato", "Account eliminato",
                      f"Il {ora} il tuo account Jack è stato eliminato, con chat, memoria, progetti e impostazioni. "
                      "Se avevi un abbonamento è stato fermato: non ti verrà addebitato più niente.",
                      "Le ricevute dei pagamenti restano a Stripe e a noi per il tempo che chiede la legge (10 anni). "
                      "Se non sei stato tu, scrivici subito."),
    }
    if tipo not in testi:
        return
    oggetto, titolo, testo, nota = testi[tipo]

    async def manda_avviso() -> None:
        email = a or await asyncio.to_thread(email_di, username)
        if email:
            await email_sender.invia_avviso(email, oggetto, titolo, testo, nota=nota)

    email_sender.in_sottofondo(manda_avviso())


async def accesso(username: str, user_agent: str, base: str = "") -> None:
    """Dopo un accesso: se e' un tipo di dispositivo mai visto («Chrome su Windows»), parte l'avviso. Il primo
    accesso che Jack vede non avvisa (account nuovo, o prima di questa funzione): si ricorda e basta."""
    if not email_sender.servizio_configurato():
        return
    nome = dispositivi.nome_da_user_agent(user_agent)
    nuovo = [False]

    def segna(d: dict) -> None:
        noti = [n for n in (d.get("_dispositivi_noti") or []) if isinstance(n, str)]
        conosciuti = set(noti) | {str(v.get("nome") or "") for v in (d.get("_dispositivi") or {}).values() if isinstance(v, dict)}
        nuovo[0] = bool(noti) and nome not in conosciuti
        d["_dispositivi_noti"] = ([n for n in noti if n != nome] + [nome])[-20:]

    await asyncio.to_thread(preferenze.aggiorna_interni, username, segna)
    if nuovo[0]:
        avvisa(username, "accesso", base, dettaglio=nome)
