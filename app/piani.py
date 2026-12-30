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

import hashlib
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
# Pagando un anno intero: 12 mesi al prezzo di 11 (un mese in regalo, deciso da Lorenzo il 27/12/2026; prima due). Cambiando qui, Stripe crea i prezzi nuovi
# da solo e chi e' gia' abbonato tiene il suo.
PREZZI_ANNO = {"plus": 22000, "pro": 110000, "max": 220000}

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
    # Per email solo se confermata: chi si iscrive con l'email (non sua) di un amministratore non diventa amministratore.
    return bool(profilo) and users.email_confermata(profilo) and str(profilo.get("email") or "").lower() in admin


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


_PROVE_USATE = "_prove_usate"  # «utente» interno: le prove del Team (e, prima, le impronte delle email)
# Una riga per casella email: prima le impronte stavano tutte in una riga sola, con una serratura sola. In un'ondata di
# iscrizioni ognuno aspettava gli altri, e ogni volta si leggeva e riscriveva l'elenco intero (che cresce sempre).
_PROVA_EMAIL = "_prova_email:"
_impronte_di_prima: dict | None = None  # l'elenco vecchio non cresce piu': si legge una volta sola


def _impronta_email(email: str) -> str:
    """La stessa casella scritta in modi diversi da' la stessa impronta: minuscole, senza «+etichetta» e, per
    Gmail, senza punti (mario.rossi+2@gmail.com = mariorossi@gmail.com). Si salva solo l'impronta, non l'email."""
    nome, _, dominio = str(email or "").strip().lower().partition("@")
    if not nome or not dominio:
        return ""
    nome = nome.split("+", 1)[0]
    if dominio in ("gmail.com", "googlemail.com"):
        nome, dominio = nome.replace(".", ""), "gmail.com"
    return hashlib.sha256(f"{nome}@{dominio}".encode()).hexdigest()[:32]


# Al posto del nome, quando l'account e' stato eliminato: la casella resta «gia' usata», ma non si sa piu' di chi era. Le parentesi in un
# nome utente non ci possono essere. L'impronta resta quella di sempre (senza SECRET_KEY): con una chiave che un giorno cambia, tutte le prove
# gia' fatte tornerebbero libere.
_ELIMINATO = "(eliminato)"


def dimentica_nome(username: str) -> None:
    """Account eliminato: dalle prove gia' usate sparisce il suo nome, e restano le impronte delle caselle. Va chiamata prima di cancellare
    account e preferenze, che dicono quali caselle sono."""
    global _impronte_di_prima
    caselle = {_impronta_email((users.ottieni_utente(username) or {}).get("email") or ""),
               str(preferenze.interni(username).get("_prova_casella") or "")} - {""}

    def togli(dati: dict) -> None:
        if dati.get("_di") == username:
            dati["_di"] = _ELIMINATO

    def togli_di_prima(dati: dict) -> None:
        if username in (dati.get("impronte") or {}).values():
            dati["impronte"] = {k: _ELIMINATO if v == username else v for k, v in dati["impronte"].items()}
        # Nemmeno per il Team serve il nome: non torna mai libero (dispositivi.segna_eliminato), e la casella ha la sua voce.
        if f"u:{username.lower()}" in (dati.get("team") or {}):
            dati["team"] = {k: v for k, v in dati["team"].items() if k != f"u:{username.lower()}"}

    for casella in caselle:
        preferenze.aggiorna_interni(_PROVA_EMAIL + casella, togli)
    preferenze.aggiorna_interni(_PROVE_USATE, togli_di_prima)
    _impronte_di_prima = None


def _prova_gia_usata(username: str) -> bool:
    """Questa email ha gia' avuto la prova con un altro account (eliminato e rifatto, o con un alias)?
    Se no, la segna adesso: la prova si da' una volta per casella email, non per account."""
    profilo = _profilo(username) or {}
    impronta = _impronta_email(profilo.get("email") or "")
    if not impronta:
        return False
    gia = _impronte_prima().get(impronta)
    if gia and gia != username:
        return True
    esito = {"usata": False}

    def segna(dati: dict) -> None:
        chi = dati.get("_di")
        if chi and chi != username:
            esito["usata"] = True
        elif not chi:
            dati["_di"] = username

    preferenze.aggiorna_interni(_PROVA_EMAIL + impronta, segna)
    return esito["usata"]


def _impronte_prima() -> dict:
    """Le impronte salvate col sistema di prima (tutte in una riga): servono ancora, ma non cambiano piu'."""
    global _impronte_di_prima
    if _impronte_di_prima is None:
        letti: dict = {}
        preferenze.aggiorna_interni(_PROVE_USATE, lambda d: letti.update(d.get("impronte") or {}))
        _impronte_di_prima = letti
    return _impronte_di_prima


def prova_team_gia_usata(username: str) -> bool:
    """La prova di un Team si da' una volta per persona (e per casella email): chi chiude il Team e ne apre un
    altro, o rifa' l'account, parte senza prova. La segna adesso. (Non si somma a niente: la prova personale
    e' per la persona, questa per il Team.)"""
    profilo = _profilo(username) or {}
    chiavi = [f"u:{username.lower()}"] + ([f"e:{i}"] if (i := _impronta_email(profilo.get("email") or "")) else [])
    esito = {"usata": False}

    def segna(dati: dict) -> None:
        usate = dati.setdefault("team", {})
        esito["usata"] = any(k in usate for k in chiavi)
        for k in chiavi:
            usate.setdefault(k, datetime.now(timezone.utc).isoformat()[:10])

    preferenze.aggiorna_interni(_PROVE_USATE, segna)
    return esito["usata"]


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

    try:
        gia_usata = _prova_gia_usata(username)
    except Exception:  # noqa: BLE001
        return None
    casella = _impronta_email((_profilo(username) or {}).get("email") or "")

    def metti(dati: dict) -> None:
        # Si ricontrolla dentro la serratura: due richieste insieme non fanno partire due prove.
        if not dati.get("_prova"):
            adesso = datetime.now(timezone.utc).isoformat()
            # Email che l'ha gia' avuta: la prova risulta gia' finita (Gratis subito, ma si puo' abbonare).
            dati["_prova"] = ({"piano": PIANO_PROVA, "fino": adesso, "iniziata": adesso, "gia_usata": True}
                              if gia_usata else _nuova_prova())
            if casella:
                dati["_prova_casella"] = casella  # l'email puo' cambiare: eliminando l'account si ritrova la riga giusta (dimentica_nome)
        esito["prova"] = dati["_prova"]

    try:
        preferenze.aggiorna_interni(username, metti)
    except Exception:  # noqa: BLE001
        return None
    return esito.get("prova")


def avvia_prova(username: str) -> dict:
    """Inizia la prova di Plus. ValueError (messaggio per l'utente) se non si puo'."""
    if prova(username) or _prova_gia_usata(username):
        raise ValueError("Hai già usato la prova gratuita.")
    if ORDINE.index(piano_di(username)) >= ORDINE.index(PIANO_PROVA):
        raise ValueError("Hai già tutto quello che la prova comprende.")
    dati = _nuova_prova()
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_prova", dati))
    return dati


def piano_di(username: str) -> str:
    """Il piano che vale per la persona: il suo, o almeno Plus se e' in un Team attivo (team.py)."""
    proprio = _piano_proprio(username)
    if proprio == "gratis" and _dal_team(username):
        return "plus"
    return proprio


def dal_team(username: str) -> bool:
    """Ha le funzioni di Plus solo perche' e' in un Team attivo (nessun piano suo)."""
    return _dal_team(username) and _piano_proprio(username) == "gratis"


def _dal_team(username: str) -> bool:
    if not username or os.environ.get("JACK_PERSONALE") == "1":
        return False
    from . import team  # qui dentro: team usa piani
    return team.attivo(team.di(username))


def _team_attivo(username: str, tid: str) -> bool:
    from . import team
    t = team.leggi(tid)
    return bool(t and username in t.get("membri", {}) and team.attivo(t))


def nella_prova(username: str) -> bool:
    """Ha Plus solo perche' sta provando: non lo paga, non gliel'ha regalato nessuno e non gli arriva da un Team."""
    if _piano_proprio(username) != PIANO_PROVA or PIANO_PROVA == _assegnati().get(username.lower()):
        return False
    try:
        letti = preferenze.interni(username)
    except Exception:  # noqa: BLE001 - database irraggiungibile: prudenti, come _piano_proprio
        return True
    if not _in_corso(letti.get("_prova")) or piano_abbonamento(letti.get("_abbonamento")) or piano_regalato(letti):
        return False
    return str((_profilo(username) or {}).get("piano") or "gratis").lower() == "gratis"


def _piano_proprio(username: str) -> str:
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
    regalo = piano_regalato(letti)  # dal pannello di gestione, senza riavviare il server
    if regalo and ORDINE.index(regalo) > ORDINE.index(piano):
        piano = regalo
    pagato = piano_abbonamento((letti or {}).get("_abbonamento"))
    if pagato and ORDINE.index(pagato) > ORDINE.index(piano):
        return pagato  # chi ha un piano regalato e ne paga uno piu' alto, ha quello che paga
    if piano == "gratis" and (letti or {}).get("_team") and not (letti or {}).get("_prova") and _team_attivo(username, letti["_team"]):
        return "gratis"  # ha gia' Plus dal suo Team: la prova personale resta per quando ne avra' bisogno
    if piano == "gratis":
        p = _prova_automatica(username, letti)
        if _in_corso(p) and p.get("piano") in ORDINE:
            return p["piano"]
        if _regalo_in_corso(letti):  # 7 giorni per ogni amico invitato che ha pagato (inviti.py)
            return "plus"
    return piano


def piano_regalato(letti: dict | None) -> str | None:
    """Il piano regalato da chi gestisce Jack (Impostazioni › Gestione), se non e' scaduto."""
    r = (letti or {}).get("_piano_regalato") or {}
    try:
        if r.get("piano") in ORDINE[1:] and datetime.fromisoformat(r["fino"]) > datetime.now(timezone.utc):
            return r["piano"]
    except (KeyError, TypeError, ValueError):
        pass
    return None


def _regalo_in_corso(letti: dict | None) -> bool:
    fino = (letti or {}).get("_plus_regalato_fino")
    try:
        return bool(fino) and datetime.fromisoformat(fino) > datetime.now(timezone.utc)
    except (TypeError, ValueError):
        return False


def ammette(username: str, funzione: str) -> bool:
    minimo = FUNZIONI.get(funzione)
    if minimo is None:
        return True
    if funzione == "jack_code":  # dal Team arriva solo se il Team ha il modulo Jack Code (settori informatici)
        if ORDINE.index(_piano_proprio(username)) >= ORDINE.index(minimo):
            return True
        from . import team
        return team.ha_jack_code(username)
    return ORDINE.index(piano_di(username)) >= ORDINE.index(minimo)


JACK_CODE_DAL_TEAM = "Per usare Jack Code dal Team, chiedi a chi lo gestisce di accendertelo."


def messaggio_blocco(funzione: str, username: str = "") -> str:
    minimo = NOMI[FUNZIONI.get(funzione, "plus")]
    if funzione == "jack_code" and username and dal_team(username):
        return JACK_CODE_DAL_TEAM  # Plus dal Team ce l'ha gia': comprarlo non serve
    if funzione == "jack_code":
        return f"Jack Code è compreso dal piano {minimo} in su."
    return f"Questa funzione è compresa dal piano {minimo} in su."


# ---------------------------------------------------------------- Foto e video per piano
# Foto: al giorno, si azzerano a mezzanotte (ora italiana). Sono standard (generatore gratuito) o top (modello a
# pagamento, pagate coi crediti: vedi sotto). Video: a settimana (da lunedi'),
# solo dal Plus in su. Numeri scelti guardando ChatGPT, Gemini, Grok e Midjourney, e i costi nel caso
# peggiore: MOTORI_AI.md, «Divisione dei piani».
FOTO = {
    "gratis": {"al_giorno": 20},
    "plus": {"al_giorno": 100},
    "pro": {"al_giorno": 300},
    "max": {"al_giorno": 1000},
}
# Foto TOP: col modello a pagamento migliore per quello che costa (FOTO_MODELLO_TOP, es. Seedream 5.5 su Pollinations,
# 0,02 $ a foto a 1K). Non hanno un numero al giorno: si pagano coi crediti, come il ragionamento profondo
# (FOTO_CREDITI_TOP, 1 credito = 0,001 $). Chi ne fa tante finisce prima i crediti; la spesa massima di ogni piano
# resta quella dei crediti, quindi non si va mai in perdita. Solo per chi paga (non Gratis, non la prova).
# Senza crediti (o col Gratis) le foto sono standard, col generatore gratuito.
# FOTO_MODELLO_TOP puo' essere una fila separata da virgole («nanobanana,seedream»): se il primo non risponde si prova
# il successivo (generatore.modelli_in_fila). I crediti sono gli stessi: in fila solo modelli che costano uguale o meno.
FOTO_CREDITI_TOP_PREDEFINITI = 20
VIDEO = {
    "gratis": {"a_settimana": 0, "secondi": 0, "qualita": ""},
    "plus": {"a_settimana": 7, "secondi": 5, "qualita": "720p"},
    "pro": {"a_settimana": 10, "secondi": 8, "qualita": "1080p con audio"},
    "max": {"a_settimana": 14, "secondi": 10, "qualita": "1080p con audio, il modello migliore"},
}
# I video hanno un modello per piano, scelto dal server: VIDEO_MODELLO_PLUS / _PRO / _MAX. Vuoto = quello sotto.
_SOPRA = ("plus", "pro", "max")


def modello_foto_top() -> str:
    """Il modello delle foto top (FOTO_MODELLO_TOP; per compatibilita' anche il vecchio FOTO_MODELLO_MAX/PRO/PLUS)."""
    for nome in ("FOTO_MODELLO_TOP", "FOTO_MODELLO_MAX", "FOTO_MODELLO_PRO", "FOTO_MODELLO_PLUS"):
        valore = os.environ.get(nome, "").strip()
        if valore:
            return valore
    return ""


def crediti_foto_top() -> int:
    """Quanti crediti costa una foto top: quanto costa davvero (1 credito = 0,001 $), arrotondato per eccesso."""
    try:
        return max(1, int(os.environ.get("FOTO_CREDITI_TOP", "") or FOTO_CREDITI_TOP_PREDEFINITI))
    except ValueError:
        return FOTO_CREDITI_TOP_PREDEFINITI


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


def ragionamento_profondo_attivo() -> bool:
    """Il ragionamento profondo col modello piu' potente esiste solo col servizio a pagamento configurato
    (provider_claude, ANTHROPIC_API_KEY). Senza, sulle domande difficili ci pensa su, per tutti i piani, il modello
    gratuito piu' grande: niente di diverso da Plus in su (22/12/2026: Jack lo prometteva lo stesso). Quando sul server
    si mette la chiave, quello che lo promette torna da solo."""
    return bool(getattr(config, "ANTHROPIC_API_KEY", ""))


def foto_qualita_attive() -> bool:
    """Le foto top esistono davvero solo col modello a pagamento acceso (chiave Pollinations e FOTO_MODELLO_TOP).
    Senza, sono tutte dello stesso generatore gratuito: Jack non promette foto top e non le conta."""
    return bool(config.POLLINATIONS_API_KEY and modello_foto_top())


def _regola_foto(piano: str) -> dict:
    return FOTO[piano]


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
        uso.update(giorno=_oggi(), foto=0, foto_qualita=0, allegati=0)
    if uso.get("settimana") != _settimana():
        uso.update(settimana=_settimana(), video=0)
    uso.setdefault("allegati", 0)
    return uso


def _successivo(piano: str) -> str | None:
    i = ORDINE.index(piano)
    return ORDINE[i + 1] if i + 1 < len(ORDINE) else None


def _senza_limiti(username: str) -> bool:
    return os.environ.get("JACK_PERSONALE") == "1" or amministratore(username)


def prenota_foto(username: str, standard: bool = False) -> dict:
    """Conta una foto prima di crearla. Ritorna {'qualita' ('top'/'standard'), 'modello', 'in_qualita', 'nota',
    'crediti'}. Limite se le foto di oggi sono finite. Se poi la creazione non riesce: restituisci_foto; se riesce
    e 'crediti' > 0, i crediti si pagano DOPO (crediti.paga_foto), cosi' una foto non riuscita non costa niente.
    standard=True: foto modificate e opere per Paint, fatte sempre col generatore gratuito."""
    if not username:
        return {"qualita": "standard", "modello": "", "in_qualita": False, "nota": "", "crediti": 0}
    if _senza_limiti(username):
        top = foto_qualita_attive() and not standard
        return {"qualita": "top" if top else "standard", "modello": modello_foto_top() if top else "",
                "in_qualita": top, "nota": "", "crediti": 0}
    piano = piano_di(username)
    regola = FOTO[piano]
    costo = crediti_foto_top()
    top = False
    if not standard and piano != "gratis" and foto_qualita_attive():
        from . import crediti  # qui dentro: crediti usa questo file
        top = crediti.puo_pagare_foto(username, costo)
    esito: dict = {}

    def conta(dati: dict) -> None:
        uso = _uso(dati)
        if uso["foto"] >= regola["al_giorno"]:
            return
        uso["foto"] += 1
        uso["foto_qualita"] += 1 if top else 0
        # Crediti finiti (o in prova): si dice una volta al giorno che le foto sono standard, non a ogni foto.
        avvisa = not top and not standard and piano != "gratis" and foto_qualita_attive() and not uso.get("avviso_top")
        if avvisa:
            uso["avviso_top"] = True
        dati["_uso_media"] = uso
        esito.update(avvisa=avvisa)

    preferenze.aggiorna_interni(username, conta)
    if not esito:
        msg = f"Hai usato le {regola['al_giorno']} foto di oggi del piano {NOMI[piano]}: ripartono a mezzanotte."
        dopo = _successivo(piano)
        if dopo:
            msg += f" Con {NOMI[dopo]} ne hai {FOTO[dopo]['al_giorno']} al giorno."
        raise Limite(msg)
    if top:
        return {"qualita": "top", "modello": modello_foto_top(), "in_qualita": True, "nota": "", "crediti": costo}
    nota = ""
    if esito["avvisa"]:
        nota = ("Questa foto è in qualità standard: le foto top usano l'uso del tuo piano, e adesso non ne resta "
                "abbastanza (o sei in prova). Le altre funzioni vanno avanti come sempre.")
    return {"qualita": "standard", "modello": "", "in_qualita": False, "nota": nota, "crediti": 0}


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
    qualita = foto_qualita_attive()  # senza il modello a pagamento la pagina non promette foto top
    return {"senza_limiti": _senza_limiti(username) if username else False, "video_attivi": video_attivi(),
            "foto_qualita_attive": qualita, "crediti_foto_top": crediti_foto_top() if qualita else 0,
            "foto_usate": uso["foto"], "foto_qualita_usate": uso["foto_qualita"] if qualita else 0, "video_usati": uso["video"],
            "foto": {p: _regola_foto(p) for p in FOTO}, "video": VIDEO}


# ---------------------------------------------------------------- Allegati per piano
# Quanto si puo' allegare in chat. Numeri scelti guardando Claude (500 MB a file, 20 per chat), ChatGPT
# (512 MB, 80 file ogni 3 ore, 25 GB di spazio) e Gemini (video da 2 GB, 5 minuti gratis e 1 ora coi piani
# a pagamento): MOTORI_AI.md, «Allegati per piano». I file grandi stanno nell'archivio R2 (archivio.py): senza,
# passano dal server e restano al massimo SENZA_ARCHIVIO_MB (e la pagina Piano dice quello, non di piu').
# video_un_giorno: i video del piano Gratis si cancellano da soli il giorno dopo (lo spazio costa).
# leggi_subito: quanti caratteri degli allegati Jack legge subito in un messaggio; il resto lo legge quando
# serve con lo strumento leggi_allegato (anche nei messaggi dopo).
MB = 1024 * 1024
GB = 1024 * MB
ALLEGATI = {
    "gratis": {"video_mb": 500, "video_minuti": 5, "file_mb": 100, "audio_minuti": 10, "foto_mb": 20,
               "per_messaggio": 10, "al_giorno": 20, "spazio_gb": 1, "leggi_subito": 30_000, "video_un_giorno": True},
    "plus": {"video_mb": 2048, "video_minuti": 60, "file_mb": 500, "audio_minuti": 60, "foto_mb": 20,
             "per_messaggio": 20, "al_giorno": 200, "spazio_gb": 25, "leggi_subito": 100_000, "video_un_giorno": False},
    "pro": {"video_mb": 2048, "video_minuti": 60, "file_mb": 500, "audio_minuti": 60, "foto_mb": 20,
            "per_messaggio": 20, "al_giorno": 500, "spazio_gb": 50, "leggi_subito": 150_000, "video_un_giorno": False},
    "max": {"video_mb": 2048, "video_minuti": 60, "file_mb": 500, "audio_minuti": 60, "foto_mb": 20,
            "per_messaggio": 20, "al_giorno": 1000, "spazio_gb": 100, "leggi_subito": 200_000, "video_un_giorno": False},
}
SENZA_ARCHIVIO_MB = 20
_ESTENSIONI_GENERE = {
    "foto": ("jpg", "jpeg", "png", "webp", "gif", "heic", "heif", "bmp", "avif"),
    "video": ("mp4", "mov", "webm", "mkv", "m4v", "avi", "3gp"),
    "audio": ("mp3", "wav", "m4a", "ogg", "oga", "opus", "aac", "flac", "weba", "amr"),
}
_NOME_GENERE = {"foto": "le foto", "video": "i video", "audio": "gli audio", "file": "i file"}


def genere_allegato(tipo: str, nome: str = "") -> str:
    """foto, video, audio o file (documenti e tutto il resto)."""
    tipo = (tipo or "").split(";")[0].strip().lower()
    for genere, prefisso in (("foto", "image/"), ("video", "video/"), ("audio", "audio/")):
        if tipo.startswith(prefisso):
            return genere
    est = nome.rsplit(".", 1)[-1].lower() if "." in (nome or "") else ""
    for genere, estensioni in _ESTENSIONI_GENERE.items():
        if est in estensioni:
            return genere
    return "file"


def _limiti_veri(regola: dict, archivio: bool) -> dict:
    regola = dict(regola)
    if not archivio:
        for campo in ("video_mb", "file_mb", "foto_mb"):
            regola[campo] = min(regola[campo], SENZA_ARCHIVIO_MB)
    return regola


def regole_allegati(username: str, archivio: bool) -> tuple[str, dict]:
    """(piano, limiti) di chi allega. Chi gestisce Jack ha quelli di Max, senza tetto al giorno."""
    piano = "max" if username and _senza_limiti(username) else piano_di(username)
    return piano, _limiti_veri(ALLEGATI[piano], archivio)


def peso_massimo(regola: dict, genere: str) -> int:
    return regola["video_mb" if genere == "video" else "foto_mb" if genere == "foto" else "file_mb"] * MB


def peso_leggibile(byte: float) -> str:
    if byte >= GB:
        return f"{byte / GB:.1f} GB".replace(".0 ", " ").replace(".", ",")
    if byte >= MB:
        return f"{max(1, round(byte / MB))} MB"
    return f"{max(1, round(byte / 1024))} KB"


def _invece(piano: str, campo: str, archivio: bool) -> str:
    """«Con Plus arrivano a 2 GB.» se un piano piu' alto ha di piu'."""
    dopo = _successivo(piano)
    if not dopo or not archivio or ALLEGATI[dopo][campo] <= ALLEGATI[piano][campo]:
        return ""
    valore = ALLEGATI[dopo][campo]
    if campo.endswith("_mb"):
        return f" Con {NOMI[dopo]} arrivano a {peso_leggibile(valore * MB)}."
    if campo == "video_minuti":
        return f" Con {NOMI[dopo]} arrivano a {'1 ora' if valore == 60 else f'{valore} minuti'}."
    if campo == "spazio_gb":
        return f" Con {NOMI[dopo]} hai {valore} GB."
    return f" Con {NOMI[dopo]} ne hai {valore}."


def controlla_allegati(username: str, elenco: list[dict], archivio: bool, spazio_usato: int | None = None) -> None:
    """Limite (messaggio per l'utente) se questi file non si possono allegare. elenco: [{nome, tipo, peso, durata}]."""
    piano, r = regole_allegati(username, archivio)
    nome_piano = NOMI[piano]
    if len(elenco) > r["per_messaggio"]:
        raise Limite(f"In un messaggio puoi allegare fino a {r['per_messaggio']} file con il piano {nome_piano}."
                     + _invece(piano, "per_messaggio", archivio))
    for f in elenco:
        genere = genere_allegato(f.get("tipo", ""), f.get("nome", ""))
        massimo = peso_massimo(r, genere)
        campo = "video_mb" if genere == "video" else "foto_mb" if genere == "foto" else "file_mb"
        if int(f.get("peso") or 0) > massimo:
            msg = (f"«{f.get('nome') or 'Il file'}» pesa {peso_leggibile(int(f['peso']))}: con il piano {nome_piano} "
                   f"{_NOME_GENERE[genere]} possono arrivare a {peso_leggibile(massimo)}.")
            if not archivio and ALLEGATI[piano][campo] > SENZA_ARCHIVIO_MB:
                msg = (f"«{f.get('nome') or 'Il file'}» pesa {peso_leggibile(int(f['peso']))}: per ora i file "
                       f"possono arrivare a {SENZA_ARCHIVIO_MB} MB.")
            raise Limite(msg + ("" if not archivio else _invece(piano, campo, archivio)))
        durata = float(f.get("durata") or 0)
        if genere == "video" and durata > r["video_minuti"] * 60 + 2:
            raise Limite(f"«{f.get('nome') or 'Il video'}» dura {round(durata / 60)} minuti: con il piano {nome_piano} "
                         f"i video possono durare fino a {'1 ora' if r['video_minuti'] == 60 else str(r['video_minuti']) + ' minuti'}."
                         + _invece(piano, "video_minuti", archivio))
    if spazio_usato is not None:
        nuovi = sum(int(f.get("peso") or 0) for f in elenco)
        if spazio_usato + nuovi > r["spazio_gb"] * GB:
            raise Limite(f"Lo spazio per i tuoi file è pieno ({peso_leggibile(spazio_usato)} di {r['spazio_gb']} GB): "
                         "cancella qualche chat con allegati grandi e i loro file se ne vanno."
                         + _invece(piano, "spazio_gb", archivio))


def prenota_allegati(username: str, elenco: list[dict], archivio: bool, spazio_usato: int | None = None) -> None:
    """Controlla e conta i file allegati oggi (ripartono a mezzanotte). Limite se non si puo'."""
    controlla_allegati(username, elenco, archivio, spazio_usato)
    if not username or _senza_limiti(username) or not elenco:
        return
    piano, r = regole_allegati(username, archivio)
    contati: list[bool] = []

    def conta(dati: dict) -> None:
        uso = _uso(dati)
        if uso["allegati"] + len(elenco) <= r["al_giorno"]:
            uso["allegati"] += len(elenco)
            dati["_uso_media"] = uso
            contati.append(True)

    preferenze.aggiorna_interni(username, conta)
    if not contati:
        raise Limite(f"Hai allegato i {r['al_giorno']} file di oggi del piano {NOMI[piano]}: ripartono a mezzanotte."
                     + _invece(piano, "al_giorno", archivio))


def restituisci_allegati(username: str, quanti: int) -> None:
    """File contati ma mai arrivati (caricamento annullato o non riuscito)."""
    if not username or quanti <= 0 or _senza_limiti(username):
        return

    def togli(dati: dict) -> None:
        uso = _uso(dati)
        uso["allegati"] = max(0, uso["allegati"] - quanti)
        dati["_uso_media"] = uso

    preferenze.aggiorna_interni(username, togli)


def uso_allegati(username: str, archivio: bool, spazio_usato: int | None = None) -> dict:
    """Per la chat (controlli prima di caricare) e la pagina Piano: limiti di ognuno e quanto si e' usato."""
    piano, mio = regole_allegati(username, archivio)
    try:
        uso = _uso(preferenze.interni(username)) if username else _uso({})
    except Exception:  # noqa: BLE001
        uso = _uso({})
    return {"piano": piano, "mio": mio, "usati_oggi": uso["allegati"], "spazio_usato": spazio_usato,
            "archivio": archivio, "senza_limiti": bool(username) and _senza_limiti(username),
            "piani": {p: _limiti_veri(r, archivio) for p, r in ALLEGATI.items()}}
