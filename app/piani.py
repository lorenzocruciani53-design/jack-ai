"""Piani di Jack (Gratis, Plus, Pro, Max) e funzioni che ciascuno sblocca.

Il piano di ognuno, nell'ordine: quello assegnato a mano con la variabile d'ambiente PIANI_ASSEGNATI,
ad esempio «lorenzo:max,amico:plus» (utile per il proprietario e per chi prova in anteprima); quello
salvato a mano nel profilo (colonna `piano` della tabella users, vuota = Gratis); quello dell'ABBONAMENTO
pagato con Stripe (lo salva pagamenti.py in preferenze.interni «_abbonamento»: vedi piano_abbonamento);
la prova gratuita. Il Jack personale sul PC del proprietario (JACK_PERSONALE=1) ha tutto acceso.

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

from . import config, preferenze, users

GIORNI_PROVA = 7
PIANO_PROVA = "plus"

ORDINE = ("gratis", "plus", "pro", "max")
NOMI = {"gratis": "Gratis", "plus": "Plus", "pro": "Pro", "max": "Max"}
# Prezzi al mese in centesimi, IVA inclusa: li mostra la pagina Piano e li fa pagare Stripe (pagamenti.py).
# Cambiarli vale per chi si abbona dopo: chi e' gia' abbonato continua a pagare il prezzo che ha scelto.
PREZZI = {"gratis": 0, "plus": 2000, "pro": 10000, "max": 20000}

# Abbonamento pagato (stati di Stripe). Due margini di sicurezza:
GRAZIA_RINNOVO = timedelta(days=3)   # l'avviso del rinnovo e' in ritardo: chi ha pagato non perde il piano
GRAZIA_INSOLUTO = timedelta(days=7)  # il rinnovo non e' stato pagato: una settimana per sistemare la carta
STATI_ATTIVI = ("active", "trialing")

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


def _data(testo) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(testo))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def piano_abbonamento(ab: dict | None, adesso: datetime | None = None) -> str | None:
    """Il piano che l'abbonamento fa valere adesso, o None. `ab` e' quello salvato da pagamenti.py:
    {piano, stato, fine (fine del mese pagato), insoluto_dal, piano_fino {piano, fino}}.
    piano_fino: chi passa a un piano piu' basso tiene quello gia' pagato fino alla fine del mese."""
    if not isinstance(ab, dict) or ab.get("piano") not in ORDINE[1:]:
        return None
    adesso = adesso or datetime.now(timezone.utc)
    stato = ab.get("stato")
    if stato in STATI_ATTIVI:
        fine = _data(ab.get("fine"))
        vale = fine is not None and adesso < fine + GRAZIA_RINNOVO
    elif stato == "past_due":
        dal = _data(ab.get("insoluto_dal"))
        vale = dal is not None and adesso < dal + GRAZIA_INSOLUTO
    else:  # canceled, unpaid, incomplete, incomplete_expired, paused
        vale = False
    if not vale:
        return None
    piano = ab["piano"]
    pf = ab.get("piano_fino") if isinstance(ab.get("piano_fino"), dict) else {}
    fino = _data(pf.get("fino"))
    if pf.get("piano") in ORDINE[1:] and fino and adesso < fino and ORDINE.index(pf["piano"]) > ORDINE.index(piano):
        piano = pf["piano"]
    return piano


def abbonamento_da_controllare(ab: dict | None, adesso: float) -> bool:
    """Il mese pagato e' finito (o il rinnovo non e' andato) e Stripe non ha ancora detto com'e' andata: si
    chiede a Stripe, al massimo una volta l'ora (pagamenti.sincronizza). Cosi' un avviso perso non toglie il piano."""
    if not isinstance(ab, dict) or not ab.get("id"):
        return False
    if adesso - float(ab.get("controllato") or 0) < 3600:
        return False
    if ab.get("stato") == "past_due":
        return True
    fine = _data(ab.get("fine"))
    return ab.get("stato") in STATI_ATTIVI and fine is not None and adesso >= fine.timestamp() - 600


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


def _prova_automatica(username: str, letti: dict | None = None) -> dict | None:
    """La prova salvata; se l'account non l'ha mai avuta, la fa partire adesso (una volta sola).
    None se il database non risponde: meglio Gratis per un momento che una prova regalata due volte.
    `letti`: i dati interni gia' letti (si evita di rileggerli)."""
    try:
        salvata = (letti if letti is not None else preferenze.interni(username)).get("_prova")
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
    profilo = _profilo(username)
    if profilo is None:  # database irraggiungibile: prudenti
        return assegnato or "gratis"
    if amministratore(username, profilo):
        return assegnato or "max"  # chi gestisce Jack puo' farsi assegnare un piano per vedere com'e'
    if not profilo:  # nome che non esiste: niente abbonamenti ne' prove
        return assegnato or "gratis"
    # Piano regalato (PIANI_ASSEGNATI o nel profilo), altrimenti Gratis.
    piano = assegnato or str(profilo.get("piano") or "gratis").lower()
    piano = piano if piano in ORDINE else "gratis"
    try:
        letti = preferenze.interni(username)
    except Exception:  # noqa: BLE001 - database irraggiungibile: ci pensa la prova (prudente)
        letti = None
    pagato = piano_abbonamento((letti or {}).get("_abbonamento"))
    if pagato and ORDINE.index(pagato) > ORDINE.index(piano):
        return pagato  # chi ha un piano regalato e ne paga uno piu' alto, ha quello che paga
    if piano == "gratis":
        p = _prova_automatica(username, letti)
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
# Foto: al giorno, si azzerano a mezzanotte (ora italiana). Le prime vanno nei `livelli` di qualita' del
# piano, uno dopo l'altro (modelli a pagamento); le altre, fino a `al_giorno`, in qualita' standard
# gratuita: chi paga non resta mai a secco e il costo vero ha un tetto. Video: a settimana (da lunedi'),
# solo dal Plus in su. Numeri scelti guardando ChatGPT, Gemini, Grok e Midjourney, e i costi nel caso
# peggiore: MOTORI_AI.md, «Divisione dei piani».
FOTO = {
    "gratis": {"al_giorno": 20, "livelli": []},
    "plus": {"al_giorno": 100, "livelli": [{"quante": 20, "qualita": "alta"}]},
    "pro": {"al_giorno": 300, "livelli": [{"quante": 40, "qualita": "molto alta"}]},
    "max": {"al_giorno": 1000, "livelli": [{"quante": 15, "qualita": "massima"}, {"quante": 25, "qualita": "molto alta"}]},
}
VIDEO = {
    "gratis": {"a_settimana": 0, "secondi": 0, "qualita": ""},
    "plus": {"a_settimana": 7, "secondi": 5, "qualita": "720p"},
    "pro": {"a_settimana": 10, "secondi": 8, "qualita": "1080p con audio"},
    "max": {"a_settimana": 14, "secondi": 10, "qualita": "1080p con audio, il modello migliore"},
}
# Ogni qualita' ha il suo modello, scelto dal server: alta = FOTO_MODELLO_PLUS, molto alta = FOTO_MODELLO_PRO,
# massima = FOTO_MODELLO_MAX (e VIDEO_MODELLO_* per i video). Vuoto = quello sotto, fino al predefinito
# gratuito. Cosi' si accende un fornitore a pagamento senza toccare il codice.
_PIANO_DELLA_QUALITA = {"alta": "plus", "molto alta": "pro", "massima": "max"}
_SOPRA = ("plus", "pro", "max")


def _modello(tipo: str, piano: str) -> str:
    if piano not in _SOPRA:
        return ""
    for p in reversed(_SOPRA[: _SOPRA.index(piano) + 1]):
        valore = os.environ.get(f"{tipo}_MODELLO_{p.upper()}", "").strip()
        if valore:
            return valore
    return ""


def video_attivi() -> bool:
    """I video si offrono solo con un modello video vero (a pagamento, con la chiave Pollinations): senza,
    sarebbero un'immagine con lo zoom. Basta impostare VIDEO_MODELLO_* (o POLLINATIONS_VIDEO_MODEL) e tornano."""
    if not config.POLLINATIONS_API_KEY:
        return False
    return bool(config.POLLINATIONS_VIDEO_MODEL or any(os.environ.get(f"VIDEO_MODELLO_{p.upper()}", "").strip() for p in _SOPRA))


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


def foto_di_qualita(piano: str) -> int:
    return sum(livello["quante"] for livello in FOTO[piano]["livelli"])


def _livello(regola: dict, usate: int) -> tuple[int, dict | None]:
    """Il livello di qualita' della prossima foto, dopo `usate` foto di qualita' oggi. (-1, None) = standard."""
    somma = 0
    for i, livello in enumerate(regola["livelli"]):
        somma += livello["quante"]
        if usate < somma:
            return i, livello
    return -1, None


def prenota_foto(username: str) -> dict:
    """Conta una foto prima di crearla. Ritorna {'qualita', 'modello', 'in_qualita', 'nota'}.
    Limite se le foto di oggi sono finite. Se poi la creazione non riesce: restituisci_foto."""
    if not username:
        return {"qualita": "standard", "modello": "", "in_qualita": False, "nota": ""}
    if _senza_limiti(username):
        return {"qualita": "massima", "modello": _modello("FOTO", "max"), "in_qualita": True, "nota": ""}
    piano = piano_di(username)
    regola = FOTO[piano]
    esito: dict = {}

    def conta(dati: dict) -> None:
        uso = _uso(dati)
        if uso["foto"] >= regola["al_giorno"]:
            return
        i, livello = _livello(regola, uso["foto_qualita"])
        # Il passaggio a un livello piu' basso si dice una volta, alla prima foto del livello nuovo.
        cambio = None
        if livello is not None and i > 0 and uso["foto_qualita"] == sum(l["quante"] for l in regola["livelli"][:i]):
            cambio = (regola["livelli"][i - 1], livello)
        elif livello is None and regola["livelli"] and uso["foto"] == uso["foto_qualita"]:
            cambio = (regola["livelli"][-1], None)
        uso["foto"] += 1
        uso["foto_qualita"] += 1 if livello else 0
        dati["_uso_media"] = uso
        esito.update(livello=livello, cambio=cambio)

    preferenze.aggiorna_interni(username, conta)
    if not esito:
        msg = f"Hai usato le {regola['al_giorno']} foto di oggi del piano {NOMI[piano]}: ripartono a mezzanotte."
        dopo = _successivo(piano)
        if dopo:
            msg += f" Con {NOMI[dopo]} ne hai {FOTO[dopo]['al_giorno']} al giorno."
        raise Limite(msg)
    livello, nota = esito["livello"], ""
    if esito["cambio"]:
        prima, poi = esito["cambio"]
        nota = (f"Le foto in qualità {prima['qualita']} di oggi sono finite: le prossime {poi['quante']} sono in "
                f"qualità {poi['qualita']}." if poi else
                f"Le {foto_di_qualita(piano)} foto di qualità di oggi sono finite: questa e le prossime sono in "
                f"qualità standard. Ripartono a mezzanotte.")
    if livello is None:
        return {"qualita": "standard", "modello": "", "in_qualita": False, "nota": nota}
    return {"qualita": livello["qualita"], "modello": _modello("FOTO", _PIANO_DELLA_QUALITA[livello["qualita"]]),
            "in_qualita": True, "nota": nota}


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
    if not video_attivi():
        raise Limite("Per ora Jack non crea video: arriveranno più avanti. Intanto posso creare un'immagine.")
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
    return {"senza_limiti": _senza_limiti(username) if username else False, "video_attivi": video_attivi(),
            "foto_usate": uso["foto"], "foto_qualita_usate": uso["foto_qualita"], "video_usati": uso["video"],
            "foto": FOTO, "video": VIDEO}
