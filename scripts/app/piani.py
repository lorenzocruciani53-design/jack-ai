"""Piani di Jack (Gratis, Plus, Pro, Max) e funzioni che ciascuno sblocca.

Finche' i pagamenti non ci sono, il piano di ognuno e' quello salvato nel suo profilo (colonna
`piano` della tabella users, vuota = Gratis) oppure quello assegnato a mano con la variabile
d'ambiente PIANI_ASSEGNATI, ad esempio «lorenzo:max,amico:plus» (utile per il proprietario e
per chi prova in anteprima). Quando arriveranno i pagamenti, il webhook aggiornera' la colonna.
Il Jack personale sul PC del proprietario (JACK_PERSONALE=1, lo mette app_jack.py) ha tutto acceso.

Sviluppatori e amministratori: gli sviluppatori di Jack (SVILUPPATORI, per nome utente) e chi e'
nella variabile AMMINISTRATORI (nomi utente o email, separati da virgola) hanno tutto, come il piano
Max, senza pagare: Jack Code compreso.
Prova gratuita: ogni account riceve Plus per GIORNI_PROVA giorni, da solo, la prima volta che usa
Jack (anche gli account creati prima di questa regola), una volta sola. Alla fine o si abbona o
resta su Gratis.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from . import preferenze, users

GIORNI_PROVA = 7
PIANO_PROVA = "plus"

ORDINE = ("gratis", "plus", "pro", "max")
NOMI = {"gratis": "Gratis", "plus": "Plus", "pro": "Pro", "max": "Max"}

# Funzione -> piano piu' basso che la comprende.
FUNZIONI = {
    "jack_code": "plus",
}


def _assegnati() -> dict[str, str]:
    piani: dict[str, str] = {}
    for pezzo in os.environ.get("PIANI_ASSEGNATI", "").split(","):
        nome, _, piano = pezzo.strip().partition(":")
        piano = piano.strip().lower()
        if nome.strip() and piano in ORDINE:
            piani[nome.strip().lower()] = piano
    return piani


# Chi ha creato Jack: Lorenzo Cruciani e Gianluca Neroni (i loro nomi utente).
SVILUPPATORI = frozenset({"lorenzo.cruciani", "gianluca.neroni"})


def _amministratori() -> set[str]:
    return set(SVILUPPATORI) | {x.strip().lower() for x in os.environ.get("AMMINISTRATORI", "").split(",") if x.strip()}


def _profilo(username: str) -> dict | None:
    try:
        return users.ottieni_utente(username) or {}
    except Exception:  # noqa: BLE001 - database irraggiungibile: si resta prudenti
        return None


def amministratore(username: str, profilo: dict | None = None) -> bool:
    if not username:
        return False
    if os.environ.get("JACK_PERSONALE") == "1":
        return True
    admin = _amministratori()
    if username.lower() in admin:
        return True
    profilo = _profilo(username) if profilo is None else profilo
    return str((profilo or {}).get("email") or "").lower() in admin


def prova(username: str) -> dict | None:
    """La prova gratuita salvata ({'piano', 'fino'}), anche se gia' finita. None se mai iniziata."""
    try:
        return preferenze.interni(username).get("_prova") or None
    except Exception:  # noqa: BLE001
        return None


def _in_corso(p: dict | None) -> bool:
    try:
        return bool(p) and datetime.fromisoformat(p["fino"]) > datetime.now(timezone.utc)
    except (KeyError, TypeError, ValueError):
        return False


def prova_attiva(username: str) -> dict | None:
    p = prova(username)
    return p if _in_corso(p) else None


def _nuova_prova() -> dict:
    adesso = datetime.now(timezone.utc)
    return {"piano": PIANO_PROVA, "fino": (adesso + timedelta(days=GIORNI_PROVA)).isoformat(),
            "iniziata": adesso.isoformat()}


def _prova_automatica(username: str) -> dict | None:
    """La prova salvata; se l'account non l'ha mai avuta, la fa partire adesso (una volta sola).
    None se il database non risponde: meglio Gratis per un momento che una prova regalata due volte."""
    try:
        salvata = preferenze.interni(username).get("_prova")
    except Exception:  # noqa: BLE001
        return None
    if salvata:
        return salvata
    esito: dict = {}

    def metti(dati: dict) -> None:
        # Si ricontrolla dentro la serratura: due richieste insieme non fanno partire due prove.
        if not dati.get("_prova"):
            dati["_prova"] = _nuova_prova()
        esito["prova"] = dati["_prova"]

    try:
        preferenze.aggiorna_interni(username, metti)
    except Exception:  # noqa: BLE001
        return None
    return esito.get("prova")


def avvia_prova(username: str) -> dict:
    """Inizia la prova di Plus. ValueError (messaggio per l'utente) se non si puo'."""
    if prova(username):
        raise ValueError("Hai già usato la prova gratuita.")
    if ORDINE.index(piano_di(username)) >= ORDINE.index(PIANO_PROVA):
        raise ValueError("Hai già tutto quello che la prova comprende.")
    dati = _nuova_prova()
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_prova", dati))
    return dati


def piano_di(username: str) -> str:
    if not username:
        return "gratis"
    if os.environ.get("JACK_PERSONALE") == "1":
        return "max"
    assegnato = _assegnati().get(username.lower())
    if assegnato:
        return assegnato
    profilo = _profilo(username)
    if profilo is None:
        return "gratis"
    if amministratore(username, profilo):
        return "max"
    piano = str(profilo.get("piano") or "gratis").lower()
    piano = piano if piano in ORDINE else "gratis"
    # Solo per un account vero (profilo trovato): niente prove per nomi che non esistono.
    if piano == "gratis" and profilo:
        p = _prova_automatica(username)
        if _in_corso(p) and p.get("piano") in ORDINE:
            return p["piano"]
    return piano


def ammette(username: str, funzione: str) -> bool:
    minimo = FUNZIONI.get(funzione)
    if minimo is None:
        return True
    return ORDINE.index(piano_di(username)) >= ORDINE.index(minimo)


def messaggio_blocco(funzione: str) -> str:
    minimo = NOMI[FUNZIONI.get(funzione, "plus")]
    if funzione == "jack_code":
        return f"Jack Code è compreso dal piano {minimo} in su."
    return f"Questa funzione è compresa dal piano {minimo} in su."


# ---------------------------------------------------------------- Foto e video per piano
# Foto: al giorno, si azzerano a mezzanotte (ora italiana). Le prime `in_qualita` usano il modello del
# piano (a pagamento); le altre, fino a `al_giorno`, la qualita' standard gratuita: chi paga non resta
# mai a secco e il costo vero ha un tetto. Video: a settimana (da lunedi'), solo dal Plus in su.
# Costi nel caso peggiore e ragioni dei numeri: MOTORI_AI.md, «Divisione dei piani».
FOTO = {
    "gratis": {"al_giorno": 10, "in_qualita": 10, "qualita": "standard"},
    "plus": {"al_giorno": 30, "in_qualita": 10, "qualita": "alta"},
    "pro": {"al_giorno": 80, "in_qualita": 25, "qualita": "molto alta"},
    "max": {"al_giorno": 200, "in_qualita": 15, "qualita": "massima"},
}
VIDEO = {
    "gratis": {"a_settimana": 0, "secondi": 0, "qualita": ""},
    "plus": {"a_settimana": 3, "secondi": 5, "qualita": "720p"},
    "pro": {"a_settimana": 7, "secondi": 8, "qualita": "1080p con audio"},
    "max": {"a_settimana": 10, "secondi": 10, "qualita": "1080p con audio, il modello migliore"},
}
# Il modello di ogni piano si sceglie dal server (FOTO_MODELLO_PLUS, VIDEO_MODELLO_MAX...): vuoto = quello
# del piano sotto, fino al predefinito gratuito. Cosi' si accende un fornitore a pagamento senza toccare il codice.
_SOPRA = ("plus", "pro", "max")


def _modello(tipo: str, piano: str) -> str:
    if piano not in _SOPRA:
        return ""
    for p in reversed(_SOPRA[: _SOPRA.index(piano) + 1]):
        valore = os.environ.get(f"{tipo}_MODELLO_{p.upper()}", "").strip()
        if valore:
            return valore
    return ""


class Limite(Exception):
    """Foto o video del piano finiti. Il messaggio e' per l'utente: Jack lo riferisce."""


def _fuso():
    from zoneinfo import ZoneInfo
    try:
        return ZoneInfo("Europe/Rome")
    except Exception:  # noqa: BLE001 - senza dati dei fusi: si usa l'ora UTC
        return timezone.utc


def _oggi() -> str:
    return datetime.now(_fuso()).date().isoformat()


def _settimana() -> str:
    anno, numero, _ = datetime.now(_fuso()).isocalendar()
    return f"{anno}-W{numero:02d}"


def _uso(dati: dict) -> dict:
    uso = dict(dati.get("_uso_media") or {})
    if uso.get("giorno") != _oggi():
        uso.update(giorno=_oggi(), foto=0, foto_qualita=0)
    if uso.get("settimana") != _settimana():
        uso.update(settimana=_settimana(), video=0)
    return uso


def _successivo(piano: str) -> str | None:
    i = ORDINE.index(piano)
    return ORDINE[i + 1] if i + 1 < len(ORDINE) else None


def _senza_limiti(username: str) -> bool:
    return os.environ.get("JACK_PERSONALE") == "1" or amministratore(username)


def prenota_foto(username: str) -> dict:
    """Conta una foto prima di crearla. Ritorna {'qualita', 'modello', 'in_qualita', 'nota'}.
    Limite se le foto di oggi sono finite. Se poi la creazione non riesce: restituisci_foto."""
    if not username:
        return {"qualita": "standard", "modello": "", "in_qualita": False, "nota": ""}
    if _senza_limiti(username):
        return {"qualita": FOTO["max"]["qualita"], "modello": _modello("FOTO", "max"), "in_qualita": True, "nota": ""}
    piano = piano_di(username)
    regola = FOTO[piano]
    esito: dict = {}

    def conta(dati: dict) -> None:
        uso = _uso(dati)
        if uso["foto"] >= regola["al_giorno"]:
            return
        in_qualita = piano != "gratis" and uso["foto_qualita"] < regola["in_qualita"]
        uso["foto"] += 1
        uso["foto_qualita"] += 1 if in_qualita else 0
        dati["_uso_media"] = uso
        # La prima foto in qualita' standard dopo quelle del piano: lo si dice una volta.
        esito.update(in_qualita=in_qualita, appena_finite=not in_qualita and piano != "gratis"
                     and uso["foto"] - uso["foto_qualita"] == 1)

    preferenze.aggiorna_interni(username, conta)
    if not esito:
        msg = f"Hai usato le {regola['al_giorno']} foto di oggi del piano {NOMI[piano]}: ripartono a mezzanotte."
        dopo = _successivo(piano)
        if dopo:
            msg += f" Con {NOMI[dopo]} ne hai {FOTO[dopo]['al_giorno']} al giorno."
        raise Limite(msg)
    nota = ""
    if esito["appena_finite"]:
        nota = (f"Le {regola['in_qualita']} foto in qualità {regola['qualita']} di oggi sono finite: questa e le prossime "
                f"sono in qualità standard. Ripartono a mezzanotte.")
    return {"qualita": regola["qualita"] if esito["in_qualita"] else "standard",
            "modello": _modello("FOTO", piano) if esito["in_qualita"] else "", "in_qualita": esito["in_qualita"], "nota": nota}


def restituisci_foto(username: str, prenotazione: dict) -> None:
    """La foto prenotata non e' stata creata: non conta."""
    if not username or _senza_limiti(username):
        return

    def togli(dati: dict) -> None:
        uso = _uso(dati)
        uso["foto"] = max(0, uso["foto"] - 1)
        if prenotazione.get("in_qualita"):
            uso["foto_qualita"] = max(0, uso["foto_qualita"] - 1)
        dati["_uso_media"] = uso

    preferenze.aggiorna_interni(username, togli)


def prenota_video(username: str) -> dict:
    """Conta un video prima di crearlo. Ritorna {'secondi', 'modello', 'qualita'}; Limite se non si puo'."""
    if not username:
        raise Limite("I video sono compresi dal piano Plus in su.")
    if _senza_limiti(username):
        return {"secondi": VIDEO["max"]["secondi"], "modello": _modello("VIDEO", "max"), "qualita": VIDEO["max"]["qualita"]}
    piano = piano_di(username)
    regola = VIDEO[piano]
    if not regola["a_settimana"]:
        raise Limite(f"I video sono compresi dal piano Plus in su: con Plus ne hai {VIDEO['plus']['a_settimana']} "
                     f"a settimana. Intanto posso creare un'immagine.")
    contato: list[bool] = []

    def conta(dati: dict) -> None:
        uso = _uso(dati)
        if uso["video"] < regola["a_settimana"]:
            uso["video"] += 1
            dati["_uso_media"] = uso
            contato.append(True)

    preferenze.aggiorna_interni(username, conta)
    if not contato:
        msg = f"Hai usato i {regola['a_settimana']} video di questa settimana del piano {NOMI[piano]}: ripartono lunedì."
        dopo = _successivo(piano)
        if dopo:
            msg += f" Con {NOMI[dopo]} ne hai {VIDEO[dopo]['a_settimana']} a settimana."
        raise Limite(msg)
    return {"secondi": regola["secondi"], "modello": _modello("VIDEO", piano), "qualita": regola["qualita"]}


def restituisci_video(username: str) -> None:
    if not username or _senza_limiti(username):
        return

    def togli(dati: dict) -> None:
        uso = _uso(dati)
        uso["video"] = max(0, uso["video"] - 1)
        dati["_uso_media"] = uso

    preferenze.aggiorna_interni(username, togli)


def uso_media(username: str) -> dict:
    """Per la pagina Piano: quante foto e video restano, e le regole di ogni piano."""
    try:
        uso = _uso(preferenze.interni(username)) if username else _uso({})
    except Exception:  # noqa: BLE001
        uso = _uso({})
    return {"senza_limiti": _senza_limiti(username) if username else False,
            "foto_usate": uso["foto"], "foto_qualita_usate": uso["foto_qualita"], "video_usati": uso["video"],
            "foto": FOTO, "video": VIDEO}
