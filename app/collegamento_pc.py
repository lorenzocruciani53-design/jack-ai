"""Jack Code: i computer collegati a un account e il filo tra il server e ognuno di loro.

- Un PC si collega a /ws/pc (app/agente_pc.py, dentro Jack.exe o nell'app di Jack sul PC) con un
  codice di collegamento legato all'account. Due tipi, stesso formato «jackpc.<utente>.<64 hex>»:
  firmato dal server (Jack.exe lo chiede a Jack online: il server non lo salva, lo ricalcola) oppure
  una chiave scritta nel database comune dall'app di Jack sul PC (nuova_chiave: cosi' il PC si collega
  da solo, senza codici da copiare). Cambiando password smettono di valere tutti e due.
- Ogni PC ha il SUO codice (la firma comprende l'identita' del PC): «Scollega per sempre» lo fa smettere di
  valere per davvero, anche se qualcuno l'avesse copiato (vedi riconosci e dimentica).
- Un account puo' avere piu' PC accesi insieme; ognuno ha un nome (PC1, PC2... rinominabili).
- Quando Jack deve lavorare su un PC, il server gli manda la richiesta e aspetta la risposta.
- Se il server gira sul PC stesso (app di Jack sul PC, JACK_PERSONALE=1) c'e' anche «Questo PC»,
  che lavora direttamente, senza filo. Sul server pubblico «Questo PC» non esiste MAI: li' non
  ci sono file dell'utente.
- I comandi chiedono sempre il permesso all'utente (pulsante in chat), salvo «Sempre in questa chat».
- La prima volta il PC non si collega di nascosto: chiede «Avviare la connessione?» (proposte), sul PC e
  sul telefono; basta un si' da una parte. Poi si collega da solo.
- Scollegare: «per ora» (in pausa: il filo resta per poterlo ricollegare con un tocco da qualunque
  dispositivo, ma Jack non ci fa niente) o «per sempre» (via dall'elenco: si rimette solo da quel PC).
"""
from __future__ import annotations

import asyncio
import calendar
import contextlib
import base64
import hashlib
import hmac
import itertools
import json
import os
import re
import secrets
import time

from . import attese, config, domande, pc_rete, pc_strumenti, preferenze, sono_io, storage, temporanee, users

QUESTO_PC = "questo-pc"
ATTESA = 150          # secondi per una risposta del PC (un comando arriva a 120)
# PC spento. Uscito da poco (aggiornamento di Jack, Wi-Fi che salta: si ricollega in 2-6 secondi) lo si aspetta un
# momento invece di dire subito che e' spento. Spento davvero: alla prossima accensione arriva un avviso per riprovare
# (la richiesta non parte da sola ore dopo: chi e' davanti al PC non se l'aspetterebbe).
RITORNO_BREVE = 180
ATTESA_RITORNO = 15
RITORNO_VISTO = 45  # nell'elenco: per tanto cosi' un PC uscito adesso «si sta ricollegando», poi e' spento
VALIDITA_RICHIESTA_SOSPESA = 12 * 3600
# Il server e' appena ripartito (succede a ogni pubblicazione): l'elenco dei PC accesi sta in memoria ed e' vuoto, ma
# i PC rientrano da soli in pochi secondi. Per il primo minuto e mezzo un PC dell'account che manca lo si aspetta un
# momento, come uno uscito da poco, invece di dire subito «e' spento» a chi stava lavorando.
RITORNO_AVVIO = 90
_AVVIO = time.monotonic()
_SENZA_AVVISO = {"info", "schema", "ferma_comandi", "schermo_finestra", "schermo_fine", "schermo_ferma", "schermo_veloce",
                 "schermo_qualita", "schermo_guardami_fine", "schermo_chiede", "schermo_chiede_via", "schermo_vivo", "attivita_leggi", "attivita_elenco"}  # domande che Jack fa da solo, non richieste di chi usa Jack
# Queste le fa la pagina da se' (il pannello aperto, l'anteprima, lo schermo che si aggiorna) o il server («Butta via», che ci riprova lui):
# il PC che sta rientrando lo si aspetta, ma se e' spento non c'e' niente da riprovare in chat, e l'avviso all'accensione era falso.
_DELLA_PAGINA = {"modifiche", "voci", "grezzo", "schermo_diretta", "copia_butta"}
_USCITI: dict[tuple[str, str], float] = {}
ATTESA_CONSENSO = 600  # secondi per il pulsante «Esegui» in chat: dal 23/12 chi non ce l'ha davanti riceve una notifica (attese.py)


class ErroreCollegamento(Exception):
    pass


def locale() -> bool:
    """Il server e' il PC dell'utente (app di Jack sul PC)?"""
    return os.environ.get("JACK_PERSONALE") == "1"


def questo_id() -> str:
    """App di Jack sul PC: l'identita' di questo computer, la stessa che usa con Jack online. Cosi'
    «Questo PC» e «PC1» sono una voce sola, e le sessioni nate qui si aprono anche dal telefono."""
    if not locale():
        return ""
    from . import agente_pc
    try:
        return agente_pc.pc_id()
    except OSError:
        return ""


def e_questo(pc_id: str) -> bool:
    return locale() and bool(pc_id) and pc_id in (QUESTO_PC, questo_id())


def vero_pc(pc_id: str) -> str:
    """«questo-pc» (vecchie sessioni e vecchie pagine) diventa l'identita' vera del computer."""
    return (questo_id() or pc_id) if (locale() and pc_id == QUESTO_PC) else pc_id


# ------------------------------------------------------------------ codice di collegamento

def _generazione(utente: str) -> str:
    """Sale con «Esci da tutti gli altri dispositivi»: i codici dei PC di prima smettono di valere (anche per chi
    non ha una password, che altrimenti non cambierebbe mai). Se il database non risponde l'errore arriva a chi chiama: senza
    questo numero un codice non si accetta e non si crea, e il PC riprova da solo."""
    n = int(preferenze.interni(utente).get("_pc_gen") or 0)
    return f"|g{n}" if n else ""


# Codici con scadenza: ogni codice vale per un periodo di 90 giorni e per quello dopo (da 3 a 6 mesi). A ogni
# collegamento il server manda al PC il codice del periodo nuovo, che il PC salva da solo: chi resta acceso non se ne
# accorge, un codice rubato e mai usato smette di valere, un PC spento per mesi va ricollegato. I codici di prima
# (senza periodo) valgono fino al 30/6/2027: intanto i PC si aggiornano e li cambiano al primo collegamento.
PERIODO_CODICE = 90 * 86400
FINE_CODICI_VECCHI = 1814313600  # 30/6/2027


def _periodo(adesso: float | None = None) -> int:
    return int((adesso or time.time()) // PERIODO_CODICE)


# Ogni PC ha il suo codice: la firma comprende l'identita' del PC e il suo «giro», un numero che sale ogni volta che
# quel PC viene scollegato per sempre. Cosi' «Scollega per sempre» gli toglie davvero la chiave: il codice che aveva
# non vale piu' (nemmeno copiato altrove, nemmeno dopo aver ricollegato quel PC) e non e' mai valso per un altro
# computer. I codici di prima (uguali per tutti i PC dell'account: i Jack.exe vecchi non sanno cambiarli) restano
# buoni solo per i PC che l'account conosce gia', che non hanno ancora il loro e non sono mai stati tolti.
CODICE_SENZA_PC = 600  # secondi: dopo un codice chiesto senza dire per quale PC, un computer mai visto puo' usarlo
_ESADECIMALE = re.compile(r"[0-9a-f]{64}")


def _base_firma(utente: str) -> str | None:
    u = users.ottieni_utente(utente)
    if not u or not config.SECRET_KEY:
        return None
    versione = (u.get("password_hash") or "") if storage.is_persistente() else ""
    return f"jackcode-pc|{utente}|{versione}{_generazione(utente)}"


def _firma_di(base: str, periodo: int | None = None, pc_id: str = "", giro: int = 0) -> str:
    testo = base + (f"|p{periodo}" if periodo is not None else "") + (f"|pc:{pc_id}|r{giro}" if pc_id else "")
    return hmac.new(config.SECRET_KEY.encode(), testo.encode(), hashlib.sha256).hexdigest()


def _giro(utente: str, pc_id: str) -> int:
    """Quante volte quel PC e' stato scollegato per sempre (sta dentro la firma del suo codice)."""
    return int((preferenze.interni(utente).get("_pc_giri") or {}).get(pc_id) or 0)


def _firma(utente: str, periodo: int | None = None, pc_id: str = "") -> str | None:
    """Senza pc_id: la firma «di prima», uguale per tutti i PC dell'account."""
    base = _base_firma(utente)
    if base is None:
        return None
    return _firma_di(base, periodo, pc_id, _giro(utente, pc_id) if pc_id else 0)


def nuovo_codice(utente: str, vecchio: bool = False, pc_id: str = "") -> str:
    """Il codice per un PC (pc_id: vale solo per lui, finche' non lo scolleghi per sempre).
    vecchio: il formato senza periodo, per i Jack.exe di prima del 20/12/2026 (vale fino a FINE_CODICI_VECCHI;
    una volta collegato, il PC riceve subito quello nuovo: vedi da_rinnovare)."""
    periodo = None if vecchio and time.time() < FINE_CODICI_VECCHI else _periodo()
    firma = _firma(utente, periodo, pc_id)
    if not firma:
        raise ErroreCollegamento("Questo account non può collegare un PC.")
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jackpc.{nome}.{firma}" + (f".p{periodo}" if periodo is not None else "")


def da_rinnovare(codice: str, utente: str = "", pc_id: str = "") -> bool:
    """Il PC usa un codice di un periodo passato (o di prima delle scadenze): gli si manda quello nuovo.
    Con utente e pc_id: anche se non e' il codice di quel PC (ne ha ancora uno di prima, uguale per tutti)."""
    parti = str(codice or "").strip().split(".")
    if len(parti) != 4 or parti[3] != f"p{_periodo()}":
        return True
    if not (utente and pc_id):
        return False
    firma = _firma(utente, _periodo(), pc_id)
    return not (firma and _ESADECIMALE.fullmatch(parti[2]) and hmac.compare_digest(firma, parti[2]))


def codice_da_mandare(utente: str, pc_id: str, codice: str) -> str | None:
    """Il codice che quel PC deve salvare al posto di quello con cui si e' appena collegato (None = va gia' bene)."""
    try:
        return nuovo_codice(utente, pc_id=pc_id) if da_rinnovare(codice, utente, pc_id) else None
    except Exception:  # noqa: BLE001 - account sparito o database che non risponde: tiene il suo, si rinnova la prossima volta
        return None


def _versione(utente: str) -> str:
    """Cambia quando cambia la password: le chiavi vecchie smettono di valere."""
    u = users.ottieni_utente(utente) or {}
    return hashlib.sha256(f"jack-pc-chiave|{u.get('password_hash') or ''}{_generazione(utente)}".encode()).hexdigest()[:16]


def nuova_chiave(utente: str, pc_id: str = "") -> str:
    """App di Jack sul PC (database in comune con Jack online): crea il codice del PC senza passare
    da Jack online. Nel database resta solo l'impronta della chiave, mai la chiave. Con pc_id la chiave
    vale solo per quel computer, e smette di valere quando lo scolleghi per sempre."""
    if not users.ottieni_utente(utente):
        raise ErroreCollegamento("Questo account non può collegare un PC.")
    chiave = secrets.token_hex(32)
    voce = {"h": hashlib.sha256(chiave.encode()).hexdigest(), "v": _versione(utente),
            "quando": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **({"pc": pc_id} if pc_id else {})}
    preferenze.aggiorna_interni(utente, lambda d: d.__setitem__(
        "_pc_chiavi", ([x for x in d.get("_pc_chiavi") or [] if isinstance(x, dict)] + [voce])[-10:]))
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jackpc.{nome}.{chiave}"


def _voce_chiave(utente: str, chiave: str) -> dict | None:
    """La chiave scritta dall'app di Jack sul PC, se e' tra quelle salvate (e la password non e' cambiata)."""
    try:
        voci = preferenze.interni(utente).get("_pc_chiavi") or []
    except Exception:  # noqa: BLE001 - database irraggiungibile: niente collegamento
        return None
    impronta = hashlib.sha256(chiave.encode()).hexdigest()
    versione = _versione(utente)
    for x in voci:
        if isinstance(x, dict) and hmac.compare_digest(str(x.get("h") or ""), impronta) and x.get("v") == versione:
            return x
    return None


def _appena_creata(voce: dict) -> bool:
    """Una chiave non legata a un PC, nata da pochi minuti: le crea cosi' l'app di Jack sul PC non ancora aggiornata,
    e la usa subito. Passato quel momento non serve piu' a collegare un computer mai visto."""
    try:
        nata = calendar.timegm(time.strptime(str(voce.get("quando") or ""), "%Y-%m-%dT%H:%M:%SZ"))
    except ValueError:
        return False
    return abs(time.time() - nata) < CODICE_SENZA_PC  # «abs»: l'orologio di quel PC puo' essere un po' avanti


def _vecchio(utente: str, pc_id: str, dati: dict, appena_creata: bool = False) -> tuple[str | None, str]:
    """Un codice «di prima» (lo stesso per tutti i PC dell'account) o una chiave non legata a un PC: vale ancora
    per questo computer? `appena_creata`: una chiave nata adesso nell'app di Jack sul PC non ancora aggiornata. Vale
    come un «Collega» toccato adesso su quel computer, anche se l'account non lo conosce o se ha gia' il suo codice."""
    if not pc_id:
        return utente, "vecchio"  # chi non dice per quale PC (controlli, prove): come prima
    if pc_id in (dati.get("_pc_tolti") or {}):
        return utente, "revocato"  # scollegato per sempre: gli si dice solo di scollegarsi
    if appena_creata:
        return utente, "vecchio"
    voce = (dati.get("_pc_code") or {}).get(pc_id)
    if (dati.get("_pc_giri") or {}).get(pc_id) or (isinstance(voce, dict) and voce.get("sua")):
        return None, ""  # quel PC ha (o deve avere) il suo codice: quello uguale per tutti non gli vale piu'
    if voce is not None:
        return utente, "vecchio"  # un PC gia' dell'account, collegato prima che ognuno avesse il suo codice
    try:
        libero = time.time() - float(dati.get("_pc_libero") or 0) < CODICE_SENZA_PC
    except (TypeError, ValueError):
        libero = False
    return (utente, "vecchio") if libero else (None, "")


def riconosci(codice: str, pc_id: str = "") -> tuple[str | None, str]:
    """Di chi e' un codice e che cosa vale per quel PC: (utente, stato).
    «suo» = il codice di quel PC; «vecchio» = un codice di prima, ancora ammesso per lui; «revocato» = valeva, ma
    quel PC e' stato scollegato per sempre (gli si dice solo di scollegarsi); (None, "") = non vale."""
    parti = str(codice or "").strip().split(".")
    if len(parti) not in (3, 4) or parti[0] != "jackpc" or not _ESADECIMALE.fullmatch(parti[2]):
        return None, ""
    try:
        utente = base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None, ""
    periodo = None
    if len(parti) == 4:
        m = re.fullmatch(r"p(\d{1,6})", parti[3])
        if not m or int(m[1]) not in (_periodo(), _periodo() - 1):
            return None, ""  # scaduto: il PC va ricollegato
        periodo = int(m[1])
    base = _base_firma(utente)
    if base is None and periodo is not None:
        return None, ""  # account che non esiste: un codice firmato non puo' valere, niente altre letture
    dati = preferenze.interni(utente) if pc_id else {}
    # Scollegato per sempre e non ancora ricollegato da li' («Collega» su quel PC toglie il segno: vedi riammetti):
    # resta fuori anche col codice suo. Conta quando a toglierlo e' stata un'app di Jack sul PC non ancora aggiornata,
    # che non fa salire il giro e non segna le chiavi.
    suo = "revocato" if pc_id and pc_id in (dati.get("_pc_tolti") or {}) else "suo"
    if base is not None and (periodo is not None or time.time() < FINE_CODICI_VECCHI):  # senza periodo: fino al 30/6/2027
        if pc_id:
            giro = int((dati.get("_pc_giri") or {}).get(pc_id) or 0)
            if hmac.compare_digest(_firma_di(base, periodo, pc_id, giro), parti[2]):
                return utente, suo
            if giro and hmac.compare_digest(_firma_di(base, periodo, pc_id, giro - 1), parti[2]):
                return utente, "revocato"  # il codice che aveva prima di essere scollegato per sempre
        if hmac.compare_digest(_firma_di(base, periodo), parti[2]):
            return _vecchio(utente, pc_id, dati)
    if periodo is None:
        voce = _voce_chiave(utente, parti[2])
        if voce:
            if voce.get("tolta"):
                return utente, "revocato"
            if voce.get("pc"):
                return (utente, suo) if not pc_id or voce["pc"] == pc_id else (None, "")
            return _vecchio(utente, pc_id, dati, _appena_creata(voce))
    return None, ""


def utente_da_codice(codice: str, pc_id: str = "") -> str | None:
    """Di che account e' un codice ancora buono (None se non vale, o se quel PC e' stato scollegato per sempre)."""
    utente, stato = riconosci(codice, pc_id)
    return utente if stato in ("suo", "vecchio") else None


def ammetti_senza_pc(utente: str) -> None:
    """Un codice chiesto senza dire per quale PC (pagine di prima): per pochi minuti puo' usarlo un computer che
    l'account non conosce ancora. Di norma la pagina dice il PC e il codice vale solo per lui."""
    preferenze.aggiorna_interni(utente, lambda d: d.__setitem__("_pc_libero", int(time.time())))


# ------------------------------------------------------------------ PC conosciuti (nomi)

def _conosciuti(utente: str) -> dict:
    return preferenze.interni(utente).get("_pc_code") or {}


def nome_registrato(utente: str, pc_id: str, sistema: str) -> str:
    return accogli(utente, pc_id, sistema)["nome"]


def accogli(utente: str, pc_id: str, sistema: str, pausa: bool | None = None, *, revocato: bool = False,
            suo: bool = False, versione: str = "") -> dict:
    """Un PC si e' collegato: il suo nome (PC1, PC2... alla prima volta) e se e' in pausa.
    `pausa`: l'ha cambiata l'utente su quel PC mentre era senza rete (None = vale quella salvata).
    «tolto»: scollegato per sempre (da un altro dispositivo mentre era spento, o con un codice che non vale piu':
    `revocato`), glielo si dice adesso. Il segno resta finche' non tocchi «Collega» da quel PC (riammetti), con
    qualunque codice si presenti: prima spariva al primo tentativo, e chi aveva una copia del codice rientrava al
    secondo.
    `suo`: si e' presentato col codice di quel PC (vedi riconosci): da adesso quello uguale per tutti non gli vale."""
    tolto = {"nome": "", "pausa": False, "tolto": True}
    if revocato or pc_id in (preferenze.interni(utente).get("_pc_tolti") or {}):
        return tolto  # niente da scrivere: chi riprova all'infinito non costa una scrittura a tentativo
    risultato = {}

    def aggiorna(dati: dict) -> None:
        if pc_id in (dati.get("_pc_tolti") or {}):  # tolto proprio adesso, da un altro dispositivo
            risultato.update(tolto)
            return
        (dati.get("_pc_proposte") or {}).pop(pc_id, None)
        pcs = dati.get("_pc_code") or {}
        voce = pcs.get(pc_id)
        if not voce:
            nomi = {v.get("nome") for v in pcs.values()}
            n = 1
            while f"PC{n}" in nomi:
                n += 1
            voce = {"nome": f"PC{n}"}
            dati.pop("_pc_libero", None)  # il permesso «un computer mai visto» vale per uno solo
        voce["sistema"] = sistema[:60]
        voce["visto"] = int(time.time())
        if pausa is not None:
            voce["pausa"] = bool(pausa)
        if suo:
            voce["sua"] = True
        if versione:
            voce["versione"] = versione[:20]  # quella che il PC dichiara: si vede quali sono rimasti indietro
        voce.pop("rifare", None)  # e' entrato: il suo codice vale (vedi segna_da_rifare)
        pcs[pc_id] = voce
        dati["_pc_code"] = pcs
        risultato.update(nome=voce["nome"], pausa=bool(voce.get("pausa")), tolto=False)

    preferenze.aggiorna_interni(utente, aggiorna)
    return risultato


def rinomina(utente: str, pc_id: str, nome: str) -> str:
    nome = " ".join(str(nome or "").split())[:30]
    if not nome:
        raise ErroreCollegamento("Scegli un nome.")
    pcs = _conosciuti(utente)
    if pc_id not in pcs:
        raise ErroreCollegamento("Computer non trovato.")
    if any(k != pc_id and (v.get("nome") or "").lower() == nome.lower() for k, v in pcs.items()):
        raise ErroreCollegamento("Hai già un computer con questo nome.")

    def aggiorna(dati: dict) -> None:
        dati.setdefault("_pc_code", {}).setdefault(pc_id, {})["nome"] = nome

    preferenze.aggiorna_interni(utente, aggiorna)
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente:
        agente.nome = nome
    return nome


ATTESA_ADDIO = 5  # secondi per dire «scollega» o «ferma» a un PC: se la rete e' caduta non lo si aspetta di piu'
MAX_GIRI = 200  # PC di cui si ricorda il giro (uno per ogni computer scollegato per sempre almeno una volta)


async def dimentica(utente: str, pc_id: str) -> None:
    """Scollega un PC per sempre e lo toglie dall'elenco: l'app su quel PC smette di riprovare. Se adesso
    e' spento lo si segna, e glielo si dice la prossima volta che prova a collegarsi (vedi accogli).
    Gli si toglie anche la chiave: il suo codice non vale piu' (sale il «giro» che sta nella firma, la chiave
    scritta dall'app sul PC e' segnata come tolta) e quello uguale per tutti non vale piu' per lui. Chi ne avesse
    una copia non rientra, nemmeno dopo che quel PC e' stato ricollegato (riceve un codice nuovo)."""
    agente = _AGENTI.get(utente, {}).get(pc_id)
    avvisato = False
    if agente:
        _lascia_perdere(agente, f"{agente.nome} e' stato scollegato.")
        togli(agente)  # da subito: finche' il suo filo restava aperto Jack ci poteva ancora lavorare
        _USCITI.pop((utente, pc_id), None)  # non sta rientrando
        avvisato = True
        with contextlib.suppress(Exception):
            await asyncio.wait_for(agente.manda({"tipo": "scollega"}), ATTESA_ADDIO)
        _chiudi_intanto(agente.ws)

    def aggiorna(dati: dict) -> None:
        c_era = (dati.get("_pc_code") or {}).pop(pc_id, None)
        (dati.get("_pc_proposte") or {}).pop(pc_id, None)
        if not (c_era or avvisato):
            return  # un PC che l'account non ha mai avuto: niente da ricordare
        # Il segno resta finche' non tocchi «Collega» da quel PC (riammetti), anche se era acceso e l'ha saputo subito.
        tolti = {**(dati.get("_pc_tolti") or {}), pc_id: int(time.time())}
        dati["_pc_tolti"] = dict(sorted(tolti.items(), key=lambda x: x[1])[-20:])
        giri = dict(dati.get("_pc_giri") or {})
        giri[pc_id] = int(giri.pop(pc_id, 0) or 0) + 1  # in fondo: se mai fossero troppi, escono i piu' vecchi
        dati["_pc_giri"] = dict(list(giri.items())[-MAX_GIRI:])
        if any(isinstance(x, dict) and x.get("pc") == pc_id for x in dati.get("_pc_chiavi") or []):
            dati["_pc_chiavi"] = [{**x, "tolta": True} if isinstance(x, dict) and x.get("pc") == pc_id else x
                                  for x in dati["_pc_chiavi"]]

    await asyncio.to_thread(preferenze.aggiorna_interni, utente, aggiorna)
    porta = _ACCESSI.get(utente, {}).get(pc_id)
    if porta:  # anche l'accesso da lontano di quel PC: il suo codice non vale piu' (stesso giro)
        togli_accesso(porta)
        with contextlib.suppress(Exception):
            await porta.ws.close()


async def riammetti(utente: str, pc_id: str) -> None:
    """L'utente ha toccato «Collega» su quel PC: non e' piu' tra quelli tolti per sempre, ne' in pausa."""
    dati = await asyncio.to_thread(preferenze.interni, utente)
    if pc_id in (dati.get("_pc_tolti") or {}):
        await asyncio.to_thread(preferenze.aggiorna_interni, utente,
                                lambda d: (d.get("_pc_tolti") or {}).pop(pc_id, None))
    if ((dati.get("_pc_code") or {}).get(pc_id) or {}).get("pausa"):
        await metti_pausa(utente, pc_id, False)


# Un PC acceso il cui codice non vale piu' (password cambiata, «Esci da tutti», codice scaduto) non e' «spento»: chi ci sta
# davanti legge «PC1 spento» e non capisce. Resta segnato finche' non lo si ricollega da li', con un tocco su «Avvia».

def _da_rifare(dati: dict, pc_id: str = "") -> None:
    for chi, voce in (dati.get("_pc_code") or {}).items():
        if (not pc_id or chi == pc_id) and isinstance(voce, dict):
            voce["rifare"] = True


def segna_da_rifare(utente: str, pc_id: str = "") -> None:
    """Il codice di quel PC (o di tutti, senza pc_id) non vale piu'. Solo i PC che l'account conosce, e si scrive una volta."""
    preferenze.aggiorna_interni(utente, lambda dati: _da_rifare(dati, pc_id))


def codice_rifiutato(codice: str, pc_id: str) -> None:
    """Un PC ha bussato con un codice che non vale: se e' uno dell'account che dice, lo si segna da ricollegare. Il nome sta
    scritto nel codice, che puo' essere inventato o una copia vecchia: conta solo se quell'account ha gia' un PC con
    quell'identita', e se da quando e' entrato l'ultima volta il codice di quel PC puo' davvero essere finito."""
    parti = str(codice or "").strip().split(".")
    if len(parti) not in (3, 4) or parti[0] != "jackpc" or not pc_id or not _ESADECIMALE.fullmatch(parti[2]):
        return
    try:
        utente = base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return
    dati = preferenze.interni(utente)
    voce = (dati.get("_pc_code") or {}).get(pc_id)
    if not isinstance(voce, dict) or voce.get("rifare") or pc_id in _AGENTI.get(utente, {}):
        return
    finito = max(float(dati.get("_sessioni_chiuse_fino") or 0), time.time() - PERIODO_CODICE)  # password cambiata, «Esci da tutti», scaduto
    if float(voce.get("visto") or 0) <= finito:
        segna_da_rifare(utente, pc_id)


def da_ricollegare(nome: str) -> str:
    return f"Per sicurezza {nome} va ricollegato: apri Jack su quel computer e tocca «Avvia»."


_IN_CHIUSURA: set[asyncio.Task] = set()   # se no Python li butta via a meta'


def _chiudi_intanto(ws) -> None:
    """Un PC addormentato ci mette secondi a rispondere alla chiusura: chi ha appena cambiato la password non li aspetta."""
    async def fai() -> None:
        with contextlib.suppress(Exception):  # gia' chiuso
            await asyncio.wait_for(ws.close(code=4001), 10)

    compito = asyncio.get_running_loop().create_task(fai())
    _IN_CHIUSURA.add(compito)
    compito.add_done_callback(_IN_CHIUSURA.discard)


async def password_cambiata(utente: str) -> int:
    """I PC si staccano, e anche quelli spenti andranno ricollegati: chi guarda l'elenco lo legge."""
    staccati = await chiudi_tutti(utente)  # per prima cosa: un database lento non deve tenerli attaccati...
    with contextlib.suppress(Exception):  # ...ne' far sembrare che la password non sia cambiata
        await asyncio.to_thread(segna_da_rifare, utente)
    return staccati


async def chiudi_tutti(utente: str, motivo: str = "La password e' cambiata: ricollega il PC.") -> int:
    """Password cambiata: i PC collegati adesso vengono staccati. Le loro chiavi valevano con la
    password vecchia (vedi _versione), quindi non rientrano finche' l'utente non li ricollega."""
    agenti = list(_AGENTI.get(utente, {}).values())
    for agente in agenti:
        _lascia_perdere(agente, motivo)
        togli(agente)
        _chiudi_intanto(agente.ws)
    # Anche i «Sempre in questa chat» finiscono qui: quelli in memoria subito, quelli salvati perche' erano legati
    # alla password di prima (vedi _sempre_vivi).
    for voce in [x for x in _SEMPRE if x[0] == utente]:
        _SEMPRE.discard(voce)
    _SEMPRE_LETTI.discard(utente)
    return len(agenti)


async def revoca_tutti(utente: str) -> int:
    """«Esci da tutti gli altri dispositivi»: anche i PC si staccano e il loro codice smette di valere (con una
    sessione rubata si potevano comandare). Per ricollegarli basta toccare «Collega» su ognuno."""
    def metti(dati: dict) -> None:
        dati["_pc_gen"] = int(dati.get("_pc_gen") or 0) + 1
        _da_rifare(dati)

    await asyncio.to_thread(preferenze.aggiorna_interni, utente, metti)
    return await chiudi_tutti(utente, "Sei uscito da tutti i dispositivi: ricollega il PC.")


def _lascia_perdere(agente: "Agente", motivo: str) -> None:
    """Quello che Jack stava aspettando da questo PC finisce subito, col motivo."""
    for f in list(agente.attese.values()):
        if not f.done():
            f.set_exception(ErroreCollegamento(motivo))


def _segna_pausa(utente: str, pc_id: str, si: bool) -> None:
    def aggiorna(dati: dict) -> None:
        voce = (dati.get("_pc_code") or {}).get(pc_id)
        if voce is not None:
            voce["pausa"] = si

    preferenze.aggiorna_interni(utente, aggiorna)


async def metti_pausa(utente: str, pc_id: str, si: bool, dal_pc: bool = False) -> str:
    """«Scollega per ora» / «Ricollega». Ritorna il nome del PC. Con il PC spento vale da quando si accende."""
    voce = (await asyncio.to_thread(_conosciuti, utente)).get(pc_id)
    if voce is None:
        raise ErroreCollegamento("Computer non trovato.")
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente:
        agente.pausa = si  # subito: da adesso Jack non gli chiede piu' niente
        if si:
            _lascia_perdere(agente, f"{agente.nome} e' stato scollegato.")
    if bool(voce.get("pausa")) != si:
        await asyncio.to_thread(_segna_pausa, utente, pc_id, si)
    if agente:
        agente.pausa = si  # (elenco() puo' aver letto quella vecchia mentre si salvava)
    if agente and not dal_pc:
        try:
            await agente.manda({"tipo": "pausa", "valore": si})
        except Exception:
            pass  # il PC lo sapra' quando si ricollega
    return voce.get("nome") or "PC"


# ------------------------------------------------------------------ «Avviare la connessione?»
# Jack aperto su un computer non ancora collegato: la pagina su quel PC lo annuncia (proponi) e la domanda
# compare li' e sui telefoni dell'account. La risposta data dal telefono la legge il PC, che si collega lui.

PROPOSTA_VIVA = 10 * 60            # il PC si fa sentire ogni pochi minuti: oltre, Jack li' e' chiuso
PROPOSTA_SI = 60 * 60              # un si' dato dal telefono vale un'ora, poi si richiede
PROPOSTA_RIMANDATA = 7 * 24 * 3600  # «Non ora»: per una settimana non si chiede piu' da soli


def proponi(utente: str, pc_id: str, sistema: str, host: str = "") -> tuple[str, bool]:
    """(stato, nuova): stato = «attesa», «si», «no» o «collegato»; nuova = la prima volta che si chiede."""
    adesso = int(time.time())
    if pc_id in _AGENTI.get(utente, {}):
        return "collegato", False
    voce = (preferenze.interni(utente).get("_pc_proposte") or {}).get(pc_id)
    scaduta = voce and ((voce.get("stato") == "si" and adesso - int(voce.get("deciso") or 0) > PROPOSTA_SI)
                        or (voce.get("stato") == "no" and adesso - int(voce.get("deciso") or 0) > PROPOSTA_RIMANDATA))
    if voce and not scaduta and adesso - int(voce.get("visto") or 0) < 240:
        return voce.get("stato") or "attesa", False
    nuova = not voce or bool(scaduta)
    risultato = {"stato": "attesa"}

    def aggiorna(dati: dict) -> None:
        sono_io.segna_pc(dati, pc_id)
        proposte_ = dict(dati.get("_pc_proposte") or {})
        # Si riparte da quella salvata adesso: il telefono puo' aver risposto nel frattempo.
        attuale = {"stato": "attesa"} if nuova else dict(proposte_.get(pc_id) or {"stato": "attesa"})
        attuale.update(sistema=str(sistema or "")[:60], host=" ".join(str(host or "").split())[:40], visto=adesso)
        proposte_[pc_id] = attuale
        dati["_pc_proposte"] = dict(sorted(proposte_.items(), key=lambda x: x[1].get("visto") or 0)[-5:])
        risultato["stato"] = attuale["stato"]

    preferenze.aggiorna_interni(utente, aggiorna)
    return risultato["stato"], nuova


def proposte(utente: str, dati: dict | None = None) -> list[dict]:
    """I computer con Jack aperto che aspettano un si'. «rimandata»: gia' detto «Non ora» (resta
    nell'elenco dei PC, ma non esce piu' la domanda)."""
    if sono_io.nuovo()[1]:
        return []  # chi aspetta il «Sì, sono io» non sa quali computer stanno per collegarsi (vedi sono_io.segna_pc)
    dati = preferenze.interni(utente) if dati is None else dati
    adesso = time.time()
    return [{"id": pc_id, "sistema": v.get("sistema") or "", "host": v.get("host") or "",
             "rimandata": v.get("stato") == "no"}
            for pc_id, v in (dati.get("_pc_proposte") or {}).items()
            if v.get("stato") != "si" and adesso - int(v.get("visto") or 0) < PROPOSTA_VIVA
            and pc_id not in _AGENTI.get(utente, {})]


def rispondi_proposta(utente: str, pc_id: str, si: bool) -> bool:
    if pc_id not in (preferenze.interni(utente).get("_pc_proposte") or {}):
        return False

    def aggiorna(dati: dict) -> None:
        voce = (dati.get("_pc_proposte") or {}).get(pc_id)
        if voce is not None:
            voce.update(stato="si" if si else "no", deciso=int(time.time()))

    preferenze.aggiorna_interni(utente, aggiorna)
    return True


# ------------------------------------------------------------------ PC accesi adesso

class Agente:
    def __init__(self, utente: str, pc_id: str, nome: str, sistema: str, ws, host: str = "", pausa: bool = False,
                 versione: str = ""):
        self.utente, self.pc_id, self.nome, self.sistema, self.ws, self.host = utente, pc_id, nome, sistema, ws, host
        self.pausa = pausa  # «Scollega per ora»: il filo c'e', ma Jack non gli chiede niente
        self.versione = versione  # quella che il programma sul PC dichiara (pc_strumenti.VERSIONE)
        self.attese: dict[str, asyncio.Future] = {}
        self.serratura = asyncio.Lock()
        self.da = time.time()
        try:
            self.giro = asyncio.get_running_loop()  # dove vive il suo filo: le notifiche partono da altri (avvisa)
        except RuntimeError:
            self.giro = None

    async def manda(self, dati: dict) -> None:
        async with self.serratura:
            await self.ws.send_text(json.dumps(dati, ensure_ascii=False))


_AGENTI: dict[str, dict[str, Agente]] = {}
_contatore = itertools.count(1)


def registra(utente: str, pc_id: str, nome: str, sistema: str, ws, host: str = "", pausa: bool = False,
             versione: str = "") -> Agente:
    vecchio = _AGENTI.get(utente, {}).get(pc_id)
    if vecchio:
        for f in vecchio.attese.values():
            if not f.done():
                f.set_exception(ErroreCollegamento("Il PC si è ricollegato: riprova."))
    agente = Agente(utente, pc_id, nome, sistema, ws, host, pausa, versione)
    _AGENTI.setdefault(utente, {})[pc_id] = agente
    _USCITI.pop((utente, pc_id), None)
    attese.di_nuovo(utente)
    return agente


def _appena_ripartito() -> bool:
    """Solo su Jack online col database vero: nelle prove e nell'app sul PC nessun PC sta per rientrare."""
    return time.monotonic() - _AVVIO < RITORNO_AVVIO and not locale() and storage.is_persistente()


async def _aspetta_ritorno(utente: str, pc_id: str, secondi: float) -> "Agente | None":
    fine = time.monotonic() + secondi
    while time.monotonic() < fine:
        await asyncio.sleep(0.5)
        agente = _AGENTI.get(utente, {}).get(pc_id)
        if agente:
            return agente
    return None


def _ricorda_sospesa(utente: str, pc_id: str) -> None:
    def aggiorna(dati: dict) -> None:
        sospese = dati.get("_pc_sospese") or {}
        sospese[pc_id] = int(time.time())
        dati["_pc_sospese"] = sospese
    with contextlib.suppress(Exception):
        preferenze.aggiorna_interni(utente, aggiorna)


def avvisa_se_sospesa(utente: str, pc_id: str, nome: str) -> bool:
    """Il PC si e' appena acceso: se qualcuno gli aveva chiesto qualcosa da spento (nelle ultime 12 ore), un avviso
    sul telefono per riprovare. Uno solo per accensione."""
    trovata = {}

    def aggiorna(dati: dict) -> None:
        sospese = dati.get("_pc_sospese") or {}
        quando = sospese.pop(pc_id, None)
        if quando is None:
            return
        dati["_pc_sospese"] = sospese
        trovata["si"] = time.time() - quando < VALIDITA_RICHIESTA_SOSPESA
    if not (preferenze.interni(utente).get("_pc_sospese") or {}).get(pc_id):
        return False
    preferenze.aggiorna_interni(utente, aggiorna)
    if not trovata.get("si"):
        return False
    from . import push
    from .lingue import di, tr
    with contextlib.suppress(Exception):
        l = di(utente)
        push.manda(utente, tr(l, "{} è acceso", nome), tr(l, "Prima era spento quando gli hai chiesto qualcosa: torna in chat e scrivi «riprova»."), "/chat")
    return True


def togli(agente: Agente) -> None:
    attuali = _AGENTI.get(agente.utente, {})
    if attuali.get(agente.pc_id) is agente:
        attuali.pop(agente.pc_id, None)
        _USCITI[(agente.utente, agente.pc_id)] = time.time()
    for f in agente.attese.values():
        if not f.done():
            f.set_exception(ErroreCollegamento(f"{agente.nome} si è scollegato."))


def ricevuto(agente: Agente, dati: dict) -> None:
    f = agente.attese.get(str(dati.get("id") or ""))
    if f and not f.done():
        f.set_result(dati.get("esito") if isinstance(dati.get("esito"), dict) else {"ok": False, "errore": "Risposta non valida."})


def _sta_tornando(utente: str, pc_id: str, visto) -> bool:
    """Non c'e', ma rientra da solo in pochi secondi, e dire «spento» sarebbe sbagliato: il suo filo e' caduto adesso (Wi-Fi,
    aggiornamento), o il server e' appena ripartito e quel PC si era collegato negli ultimi due giorni."""
    adesso = time.time()
    return adesso - _USCITI.get((utente, pc_id), 0) < RITORNO_VISTO or (
        _appena_ripartito() and adesso - float(visto or 0) < 2 * 86400)


def elenco(utente: str, dati: dict | None = None) -> list[dict]:
    accesi = _AGENTI.get(utente, {})
    voci = []
    mio = questo_id()
    dati = preferenze.interni(utente) if dati is None else dati
    conosciuti = dati.get("_pc_code") or {}
    # L'app di Jack su un PC scrive nello stesso database senza passare da qui: pausa o «per sempre» decisi
    # da li' valgono anche per i PC gia' in linea.
    for pc_id, agente in accesi.items():
        agente.pausa = bool((conosciuti.get(pc_id) or {"pausa": True}).get("pausa"))
    if locale():
        # «alias»: il nome con cui lo vedono gli altri dispositivi (PC1...), cosi' «PC1» funziona anche qui.
        # Qui non va mai in pausa: «Scollega» vale per gli altri dispositivi, non per chi ci sta davanti.
        voci.append({"id": mio or QUESTO_PC, "nome": "Questo PC", "acceso": True, "questo": True, "pausa": False,
                     "sistema": pc_strumenti.info()["sistema"], "copia": _numero_versione(pc_strumenti.VERSIONE) >= VERSIONE_COPIA, "alias": (conosciuti.get(mio) or {}).get("nome") or ""})
    for pc_id, v in conosciuti.items():
        if pc_id == mio:
            continue  # e' questo computer: c'e' gia' «Questo PC», sempre acceso
        # «acceso» = Jack ci puo' lavorare adesso. In pausa no, anche se il PC risponde (in_linea).
        rifare = bool(v.get("rifare")) and pc_id not in accesi  # vince sulla pausa: prima va ricollegato da li'
        pausa = bool(v.get("pausa")) and not rifare
        voci.append({"id": pc_id, "nome": v.get("nome") or "PC", "acceso": pc_id in accesi and not pausa, "questo": False,
                     "pausa": pausa, "in_linea": pc_id in accesi, "da_ricollegare": rifare,
                     "torna": pc_id not in accesi and not (rifare or pausa) and _sta_tornando(utente, pc_id, v.get("visto")),
                     "sistema": v.get("sistema") or "", "visto": v.get("visto"), "versione": v.get("versione") or "",
                     "copia": _numero_versione(v.get("versione")) >= VERSIONE_COPIA,
                     # col cavo di rete: da spento si puo' accendere da lontano (sveglia)
                     "accendibile": bool(pc_rete.con_cavo(v.get("rete"))),
                     # «Accesso da lontano» collegato: si puo' entrare in Windows col PIN (vedi entra)
                     "accesso": pc_id in _ACCESSI.get(utente, {}) and not pausa})
    voci.sort(key=lambda x: (not x["questo"], not x["acceso"], not x.get("in_linea"), x["nome"].lower()))
    return voci


def nome_di(utente: str, pc_id: str) -> str:
    if pc_id == QUESTO_PC or e_questo(pc_id):
        return "Questo PC"
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente:
        return agente.nome
    return (_conosciuti(utente).get(pc_id) or {}).get("nome") or "PC"


def in_pausa(nome: str) -> str:
    return f"{nome} e' scollegato per ora: ricollegalo con un tocco da Jack Code, in «I tuoi PC»."


_COMANDI = {"comando", "comando_pc", "attivita_avvia"}


async def chiedi(utente: str, pc_id: str, azione: str, argomenti: dict | None = None, attesa: float = ATTESA) -> dict:
    """Fa fare qualcosa a un PC dell'utente e ne ritorna l'esito ({"ok": ..., ...})."""
    rid = f"{next(_contatore)}-{secrets.token_hex(4)}"
    # Ogni comando ha il suo segno: «Stop» ferma quello, non anche quelli che altre chat hanno in corso sullo stesso PC.
    argomenti = {**(argomenti or {}), "segno": rid} if azione in _COMANDI else argomenti or {}
    if pc_id == QUESTO_PC or e_questo(pc_id):
        if not locale():
            return {"ok": False, "errore": "«Questo PC» esiste solo nell'app di Jack sul computer."}
        try:
            return await asyncio.to_thread(pc_strumenti.esegui, azione, argomenti)
        except asyncio.CancelledError:
            if azione in _COMANDI:  # «Stop» in chat: il comando sul PC si ferma davvero
                pc_strumenti.ferma_comandi(rid)
            raise
    if no := await sono_io.manca(pc_id):  # entrato con la sola password da un dispositivo mai visto
        return {"ok": False, "da_confermare": True, "errore": no}
    agente = _AGENTI.get(utente, {}).get(pc_id)
    voce = None
    if not agente:
        voce = (await asyncio.to_thread(_conosciuti, utente)).get(pc_id)
        agente = _AGENTI.get(utente, {}).get(pc_id)  # puo' essere rientrato proprio adesso
    if not agente and (voce or {}).get("rifare"):  # non torna da solo: inutile aspettarlo, e «ti avviso quando si accende» e' falso
        return {"ok": False, "da_ricollegare": True, "errore": da_ricollegare(nome_di(utente, pc_id))}
    if agente.pausa if agente else (voce or {}).get("pausa"):
        return {"ok": False, "pausa": True, "errore": in_pausa(nome_di(utente, pc_id))}
    if not agente and azione not in _SENZA_AVVISO and (
            time.time() - _USCITI.get((utente, pc_id), 0) < RITORNO_BREVE or (voce is not None and _appena_ripartito())):
        agente = await _aspetta_ritorno(utente, pc_id, min(ATTESA_RITORNO, attesa))
    if not agente:
        if azione in _SENZA_AVVISO or azione in _DELLA_PAGINA or argomenti.get("da_se"):
            return {"ok": False, "errore": f"{nome_di(utente, pc_id)} non è collegato: deve essere acceso con Jack aperto."}
        await asyncio.to_thread(_ricorda_sospesa, utente, pc_id)
        return {"ok": False, "spento": True, "errore": f"{nome_di(utente, pc_id)} è spento (o Jack non è aperto). "
                "Appena si accende ti mando un avviso, così riprovi."}
    futuro = asyncio.get_running_loop().create_future()
    agente.attese[rid] = futuro

    async def manda_e_aspetta() -> dict:
        await agente.manda({"tipo": "richiesta", "id": rid, "azione": azione, "argomenti": argomenti})
        return await futuro
    try:
        # Anche l'invio sta nel tempo: con la rete caduta a meta' non finisce, e la richiesta (e quelle in fila dietro) restava appesa.
        return await asyncio.wait_for(manda_e_aspetta(), attesa)
    except asyncio.TimeoutError:
        return {"ok": False, "errore": f"{agente.nome} non ha risposto in tempo."}
    except asyncio.CancelledError:
        if azione in _COMANDI:
            # «Stop» in chat: prima si smetteva solo di aspettare e il comando continuava sul PC.
            with contextlib.suppress(Exception):
                await asyncio.wait_for(asyncio.shield(agente.manda({"tipo": "richiesta", "id": f"{rid}-ferma", "azione": "ferma_comandi",
                                                                    "argomenti": {"segno": rid}})), ATTESA_ADDIO)
        raise
    except ErroreCollegamento as exc:
        return {"ok": False, "errore": str(exc)}
    except Exception:
        return {"ok": False, "errore": f"{agente.nome} non è raggiungibile adesso."}
    finally:
        agente.attese.pop(rid, None)


# ------------------------------------------------------------------ accendere un PC spento (Wake-on-LAN)
# Jack online non puo' mandare il segnale di accensione in una rete di casa: lo manda un altro PC acceso li', con
# Jack collegato (app/pc_rete.py). Funziona coi PC fissi col cavo di rete; i portatili solo Wi-Fi da spenti no.

ATTESA_SVEGLIA = 180       # secondi: un PC fisso si accende e collega Jack in 1-2 minuti
ATTESA_DOPO_ACCESSO = 25   # acceso alla schermata di accesso: un attimo per chi entra da solo, poi lo si dice
VERSIONE_SVEGLIA = 9       # da qui il programma sul PC sa mandare il segnale (pc_strumenti.VERSIONE)
VERSIONE_ATTIVITA = 20     # da qui i programmi in sottofondo e il Terminale che si legge mentre lavora (app/attivita.py)
VERSIONE_COPIA = 23        # da qui la sessione temporanea su una copia della cartella (l'azione «copia_crea»)
VERSIONE_VIVO = 17         # e da qui lo schermo dal vivo, un pezzo alla volta (app/pc_vivo.py)
VERSIONE_GUIDA = 25        # da qui la guida che fa vedere dove cliccare (app/pc_guida.py)
RETE_DA_RISCRIVERE = 7 * 86400  # le schede di rete uguali a quelle salvate si riscrivono al massimo una volta a settimana


VERSIONE_AVVISI = 27       # da qui le notifiche sul Mac (desktop/avvisi_mac.py)
ATTESA_AVVISO = 15
PAUSA_AVVISI = 45          # non ha risposto: per un po' non lo si aspetta di nuovo. Meno di un minuto, cosi' il giro dopo dei promemoria ci riprova


def _numero_versione(versione) -> int:
    try:
        return int(str(versione or "0").split(".")[0])
    except ValueError:
        return 0


def avvisa(utente: str, pc_id: str, dati: dict) -> str:
    """Fa comparire una notifica su quel computer. Si chiama da un filo qualsiasi (app/push.py). «ok» solo se il computer dice di
    averla mostrata; «» se adesso e' spento o non puo'; «non valido» se quel computer non e' piu' dell'utente."""
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if not agente:
        return "" if pc_id in _conosciuti(utente) else "non valido"
    if _numero_versione(agente.versione) < VERSIONE_AVVISI or agente.giro is None:
        return ""

    async def vai() -> bool:
        rid = f"avviso-{next(_contatore)}-{secrets.token_hex(4)}"
        futuro = agente.attese[rid] = asyncio.get_running_loop().create_future()
        try:
            await agente.manda({**dati, "tipo": "avviso", "id": rid})
            return (await asyncio.wait_for(futuro, ATTESA_AVVISO)).get("ok") is True
        except asyncio.TimeoutError:
            agente.avvisi_dopo = time.monotonic() + PAUSA_AVVISI
            return False
        except Exception:  # noqa: BLE001 - filo caduto o nessuna risposta
            return False
        finally:
            agente.attese.pop(rid, None)

    try:
        qui = asyncio.get_running_loop()
    except RuntimeError:
        qui = None
    if qui is agente.giro:  # chiamata dal giro principale: aspettare qui lo fermerebbe per tutti
        compito = qui.create_task(vai())
        _AVVISI.add(compito)
        compito.add_done_callback(_AVVISI.discard)
        return "ok"
    if time.monotonic() < getattr(agente, "avvisi_dopo", 0):   # tre promemoria di fila su un Mac addormentato erano tre attese (30/12/2026)
        return ""
    try:
        return "ok" if asyncio.run_coroutine_threadsafe(vai(), agente.giro).result(ATTESA_AVVISO + 5) else ""
    except Exception:  # noqa: BLE001
        return ""


_AVVISI: set = set()


def collegato(utente: str, pc_id: str) -> bool:
    return pc_id in _AGENTI.get(utente, {}) or e_questo(pc_id)


def sa_attivita(utente: str, pc_id: str) -> bool:
    """Il programma su quel PC sa tenere acceso un comando in sottofondo? (Quello di prima si aggiorna da solo in qualche ora.)"""
    agente = _AGENTI.get(utente, {}).get(pc_id)
    return not agente or _numero_versione(agente.versione) >= VERSIONE_ATTIVITA


def sa_mostrarsi(pc: dict) -> bool:
    """Il programma su quel PC (una voce di elenco) sa mandare lo schermo dal vivo alla chat del telefono? «Questo PC» no: ci sei davanti."""
    return not pc.get("questo") and _numero_versione(pc.get("versione")) >= VERSIONE_VIVO


def sa_guidare(pc: dict) -> bool:
    """Il programma su quel PC (una voce di elenco) sa far vedere dove cliccare nella pagina? «Questo PC» e' il programma stesso."""
    return bool(pc.get("questo")) or _numero_versione(pc.get("versione")) >= VERSIONE_GUIDA


def salva_rete(utente: str, pc_id: str, grezzo) -> bool:
    """Le schede di rete che il PC ha appena detto (pc_rete.pulisci). Se adesso il cavo non c'e' (staccato per un
    po'), restano quelle col cavo di prima: l'indirizzo fisico di una scheda non cambia. True = scritto."""
    rete = pc_rete.pulisci(grezzo)
    if rete is None:
        return False
    voce = _conosciuti(utente).get(pc_id)
    if not voce:
        return False
    vecchia = voce.get("rete") or {}
    if not pc_rete.con_cavo(rete) and pc_rete.con_cavo(vecchia):
        rete = {**rete, "schede": (pc_rete.con_cavo(vecchia) + rete["schede"])[:pc_rete.MAX_SCHEDE]}
    if vecchia == rete and time.time() - int(voce.get("rete_quando") or 0) < RETE_DA_RISCRIVERE:
        return False  # niente di nuovo: nessuna scrittura a ogni ricollegamento

    def aggiorna(dati: dict) -> None:
        pcs = dati.get("_pc_code") or {}
        v = pcs.get(pc_id)
        if not v:
            return
        v["rete"] = rete
        v["rete_quando"] = int(time.time())
        dati["_pc_code"] = pcs

    preferenze.aggiorna_interni(utente, aggiorna)
    return True


def _perche_non_si_accende(rete: dict) -> str:
    """Le cause piu' probabili se il segnale e' partito ma il PC non si e' collegato."""
    cause = []
    if any(s.get("sveglia") is False for s in pc_rete.con_cavo(rete)):
        cause.append("nella scheda di rete col cavo e' spento «Riattiva con Magic Packet» (Gestione dispositivi › "
                     "Schede di rete › la scheda col cavo › Risparmio energia e Avanzate)")
    if rete.get("avvio_rapido"):
        cause.append("e' acceso l'«Avvio rapido» di Windows, che su molti PC da spenti spegne del tutto la scheda di "
                     "rete (Pannello di controllo › Opzioni risparmio energia › Specifica comportamento pulsanti)")
    cause.append("nel BIOS del PC e' spento «Wake on LAN» (o «Power on by PCI-E»)")
    cause.append("il PC si e' acceso ma e' fermo alla schermata di accesso: Jack si collega solo dopo che si entra "
                 "in Windows")
    return "; ".join(cause)


async def sveglia(utente: str, pc_id: str, attesa: float = ATTESA_SVEGLIA, avanza=None) -> dict:
    """Accende un PC spento dell'utente: il segnale lo manda un altro suo PC acceso nella stessa casa, poi si aspetta
    che Jack su quel PC si colleghi. avanza(testo): a che punto si e' (per la chat)."""
    nome = nome_di(utente, pc_id)
    if _AGENTI.get(utente, {}).get(pc_id):
        return {"ok": True, "acceso": True, "gia": True, "testo": f"{nome} è già acceso e collegato."}
    conosciuti = await asyncio.to_thread(_conosciuti, utente)
    voce = conosciuti.get(pc_id)
    if not voce:
        return {"ok": False, "errore": "Non conosco questo PC."}
    if voce.get("rifare"):  # anche acceso non si collegherebbe
        return {"ok": False, "errore": da_ricollegare(nome)}
    if voce.get("pausa"):
        return {"ok": False, "errore": in_pausa(nome)}
    rete = voce.get("rete") or {}
    cavo = pc_rete.con_cavo(rete)
    if not cavo:
        return {"ok": False, "errore": f"{nome} non si può accendere da lontano: serve un PC collegato col cavo di rete "
                "(da spento, un portatile solo Wi-Fi ha la scheda spenta e non lo sveglia niente). Se ha il cavo, "
                "accendilo una volta a mano con Jack aperto: così Jack impara l'indirizzo della sua scheda di rete."}
    richiesta = {"mac": [s["mac"] for s in cavo],
                 "reti": [b for b in (pc_rete.broadcast(s.get("ip"), s.get("prefisso")) for s in cavo) if b]}
    accesi = [a for pid, a in _AGENTI.get(utente, {}).items() if pid != pc_id and not a.pausa]
    buoni = [a for a in accesi if _numero_versione(a.versione) >= VERSIONE_SVEGLIA]
    if not buoni and not locale():
        if accesi:
            return {"ok": False, "errore": "Su " + ", ".join(a.nome for a in accesi) + " c'è una versione di Jack che "
                    "non sa ancora accendere gli altri PC: chiudi e riapri Jack lì (si aggiorna da solo)."}
        return {"ok": False, "errore": f"Per accendere {nome} serve un altro apparecchio acceso nella stessa casa, con "
                "Jack collegato (un altro PC o il mini PC): adesso non ce n'è nessuno."}

    def in_casa(a: "Agente") -> bool:
        sue = ((conosciuti.get(a.pc_id) or {}).get("rete") or {}).get("schede") or []
        return any(pc_rete.stessa_rete(s, c) for s in sue for c in cavo)

    vicini = [a for a in buoni if in_casa(a)] or buoni  # chi sta nella stessa rete; se non si sa, tutti (non nuoce)
    esiti = await asyncio.gather(*(chiedi(utente, a.pc_id, "sveglia", richiesta, attesa=20) for a in vicini))
    da = [a.nome for a, e in zip(vicini, esiti) if e.get("ok")]
    if locale():
        esito = await asyncio.to_thread(pc_rete.sveglia, richiesta)
        if esito.get("ok"):
            da.append("questo PC")
    if not da:
        errore = next((str(e.get("errore")) for e in esiti if e.get("errore")), "il segnale non è partito")
        return {"ok": False, "errore": f"Non sono riuscito a mandare il segnale di accensione: {errore}"}
    if avanza:
        avanza(f"Segnale mandato da {', '.join(da)}: aspetto che {nome} si accenda")
    fine = time.monotonic() + attesa
    alla_porta = None  # quando si e' collegato l'accesso da lontano (il PC e' acceso, fermo alla schermata di accesso)
    while time.monotonic() < fine:
        await asyncio.sleep(1)
        if _AGENTI.get(utente, {}).get(pc_id):
            return {"ok": True, "acceso": True, "da": da, "testo": f"{nome} si è acceso ed è collegato."}
        if alla_porta is None and _ACCESSI.get(utente, {}).get(pc_id):
            alla_porta = time.monotonic()
        if alla_porta is not None and time.monotonic() - alla_porta > ATTESA_DOPO_ACCESSO:
            return {"ok": True, "acceso": True, "schermata_accesso": True, "da": da,
                    "testo": f"{nome} si è acceso ed è fermo alla schermata di accesso di Windows."}
    minuti = max(1, round(attesa / 60))
    return {"ok": True, "acceso": False, "da": da,
            "testo": f"Ho mandato il segnale di accensione a {nome} (da {', '.join(da)}), ma dopo {minuti} minuti non si "
                     f"è collegato. Le cause più probabili: {_perche_non_si_accende(rete)}."}


# ------------------------------------------------------------------ accesso da lontano (PIN di Windows)
# Sul PC un servizio con l'account di sistema (app/pc_accesso.py) si collega con un codice suo, che vale SOLO per
# questo: dire com'e' la schermata e scrivere il PIN. Il PIN lo scrive l'utente in una casella della chat (mai al
# modello, mai salvato): passa di qui in memoria e va al PC.

_ACCESSI: dict[str, dict[str, Agente]] = {}
_PIN: dict[str, tuple[str, str, asyncio.Future]] = {}
_TENTATIVI_PIN: dict[tuple[str, str], list[float]] = {}
ATTESA_PIN = 300           # secondi per scrivere il PIN nella casella
TENTATIVI_PIN = 3          # come sul PC: al massimo 3 tentativi ogni 15 minuti
FINESTRA_PIN = 15 * 60
ATTESA_DENTRO = 60         # secondi perche' Jack in sottofondo si colleghi dopo l'accesso
_CODICE_ACCESSO = re.compile(r"jackacc\.([A-Za-z0-9_-]{1,200})\.([0-9a-f]{64})")


def codice_accesso(utente: str, pc_id: str) -> str:
    """Il codice del servizio di accesso di quel PC. Smette di valere cambiando password o scollegando il PC per
    sempre; non serve per nient'altro (file, comandi, schermo)."""
    base = _base_firma(utente)
    if base is None or not pc_id:
        raise ErroreCollegamento("Questo account non può usare l'accesso da lontano.")
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jackacc.{nome}.{_firma_di(base + '|accesso-da-lontano', None, pc_id, _giro(utente, pc_id))}"


def riconosci_accesso(codice: str, pc_id: str) -> str | None:
    """L'utente del codice, se vale per quel PC (conosciuto e mai tolto). Se no None."""
    m = _CODICE_ACCESSO.fullmatch(str(codice or ""))
    if not m or not pc_id:
        return None
    try:
        utente = base64.urlsafe_b64decode(m[1] + "=" * (-len(m[1]) % 4)).decode()
        atteso = codice_accesso(utente, pc_id)
    except (ValueError, ErroreCollegamento):
        return None
    if not hmac.compare_digest(atteso, str(codice)):
        return None
    dati = preferenze.interni(utente)
    if pc_id not in (dati.get("_pc_code") or {}) or pc_id in (dati.get("_pc_tolti") or {}):
        return None
    return utente


def ha_accessi(utente: str) -> bool:
    """C'e' almeno un accesso da lontano collegato per questo account? (in memoria: non costa niente)"""
    return bool(_ACCESSI.get(utente))


def registra_accesso(utente: str, pc_id: str, ws, versione: str = "") -> Agente:
    vecchio = _ACCESSI.get(utente, {}).get(pc_id)
    if vecchio:
        for f in vecchio.attese.values():
            if not f.done():
                f.set_exception(ErroreCollegamento("Il PC si è ricollegato: riprova."))
    agente = Agente(utente, pc_id, nome_di(utente, pc_id), "accesso", ws, versione=versione)
    _ACCESSI.setdefault(utente, {})[pc_id] = agente
    return agente


def togli_accesso(agente: Agente) -> None:
    attuali = _ACCESSI.get(agente.utente, {})
    if attuali.get(agente.pc_id) is agente:
        attuali.pop(agente.pc_id, None)
    for f in agente.attese.values():
        if not f.done():
            f.set_exception(ErroreCollegamento(f"{agente.nome} si è scollegato."))


async def chiedi_accesso(utente: str, pc_id: str, azione: str, argomenti: dict | None = None,
                         attesa: float = 90) -> dict:
    """Una domanda al servizio di accesso di quel PC (accesso_stato, accedi)."""
    if no := await sono_io.manca(pc_id):
        return {"ok": False, "da_confermare": True, "errore": no}
    agente = _ACCESSI.get(utente, {}).get(pc_id)
    nome = nome_di(utente, pc_id)
    if not agente:
        return {"ok": False, "spento": True, "errore": f"Su {nome} l'accesso da lontano non è collegato."}
    rid = f"{next(_contatore)}-{secrets.token_hex(4)}"
    futuro = asyncio.get_running_loop().create_future()
    agente.attese[rid] = futuro
    async def manda_e_aspetta() -> dict:
        await agente.manda({"tipo": "richiesta", "id": rid, "azione": azione, "argomenti": argomenti or {}})
        return await futuro
    try:
        return await asyncio.wait_for(manda_e_aspetta(), attesa)  # anche l'invio ha un tempo, come in chiedi()
    except asyncio.TimeoutError:
        return {"ok": False, "errore": f"{nome} non ha risposto in tempo."}
    except ErroreCollegamento as exc:
        return {"ok": False, "errore": str(exc)}
    except Exception:  # noqa: BLE001 - mai il contenuto della richiesta (il PIN) in un errore
        return {"ok": False, "errore": f"{nome} non è raggiungibile adesso."}
    finally:
        agente.attese.pop(rid, None)


async def chiedi_pin(utente: str, pc_id: str, avvisa, dettagli: dict) -> str | None:
    """Mostra in chat la casella per il PIN e aspetta. avvisa(json) manda l'evento all'interfaccia (solo id e nome
    del PC: il PIN non passa mai di li'). None = annullato o nessuna risposta."""
    cid = secrets.token_urlsafe(12)
    futuro = asyncio.get_running_loop().create_future()
    _PIN[cid] = (utente, pc_id, futuro)
    try:
        avvisa(json.dumps({"id": cid, **dettagli}, ensure_ascii=False))
        return await asyncio.wait_for(futuro, ATTESA_PIN)
    except asyncio.TimeoutError:
        return None
    finally:
        _PIN.pop(cid, None)
        attese.chiudi(cid, ("si" if futuro.result() else "no") if futuro.done() and not futuro.cancelled() else "scaduta")


def consegna_pin(utente: str, cid: str, pin: str) -> bool:
    """Dalla casella della chat («Entra»; vuoto = «Annulla»)."""
    voce = _PIN.get(str(cid or ""))
    if not voce or voce[0] != utente or voce[2].done():
        return False
    voce[2].set_result(str(pin or "") or None)
    return True


def tentativi_rimasti(utente: str, pc_id: str, adesso: float | None = None) -> int:
    adesso = time.time() if adesso is None else adesso
    fatti = [x for x in _TENTATIVI_PIN.get((utente, pc_id), []) if adesso - x < FINESTRA_PIN]
    _TENTATIVI_PIN[(utente, pc_id)] = fatti
    return max(0, TENTATIVI_PIN - len(fatti))


async def entra(utente: str, pc_id: str, pin: str) -> dict:
    """Scrive il PIN nella schermata di accesso di quel PC e aspetta che Jack li' si colleghi."""
    if not tentativi_rimasti(utente, pc_id):
        return {"ok": False, "errore": f"Troppi tentativi: riprova tra {FINESTRA_PIN // 60} minuti."}
    _TENTATIVI_PIN.setdefault((utente, pc_id), []).append(time.time())
    esito = await chiedi_accesso(utente, pc_id, "accedi", {"pin": pin}, attesa=90)
    del pin
    if not esito.get("ok"):
        return {"ok": False, "errore": str(esito.get("errore") or "non riuscito")}
    if not esito.get("entrato"):
        return {"ok": True, "entrato": False, "rimasti": tentativi_rimasti(utente, pc_id)}
    _TENTATIVI_PIN.pop((utente, pc_id), None)
    fine = time.monotonic() + ATTESA_DENTRO
    while time.monotonic() < fine and not _AGENTI.get(utente, {}).get(pc_id):
        await asyncio.sleep(1)
    return {"ok": True, "entrato": True, "collegato": bool(_AGENTI.get(utente, {}).get(pc_id))}


# ------------------------------------------------------------------ sessioni: su che PC e in che cartella

def luogo(utente: str, progetto_id: str) -> dict | None:
    voce = (preferenze.interni(utente).get("_code_luoghi") or {}).get(progetto_id)
    return voce if isinstance(voce, dict) and voce.get("pc") and voce.get("cartella") else None


# Che cos'e' una sessione di Jack Code (si vede nel menu):
#  - "sessione": nessuna cartella scelta; i file stanno nello spazio di Jack (Documenti\Jack Code\...)
#    o, senza un PC acceso, su Jack online;
#  - "progetto": un progetto creato da te, con il suo spazio e le sue sessioni;
#  - "cartella": una cartella del PC scelta da te.
def tipo_code(utente: str, progetto_id: str, voce_luogo: dict | None = None) -> str:
    voce = voce_luogo if voce_luogo is not None else luogo(utente, progetto_id)
    if voce:
        return voce.get("tipo") or "cartella"
    return "progetto" if progetto_id in (preferenze.interni(utente).get("_code_nominati") or []) else "sessione"


def segna_nominato(utente: str, progetto_id: str) -> None:
    """Un progetto di Jack Code creato col suo nome (senza PC): sta tra i Progetti, non tra le sessioni."""
    def aggiorna(dati: dict) -> None:
        nominati = [x for x in (dati.get("_code_nominati") or []) if x != progetto_id]
        dati["_code_nominati"] = (nominati + [progetto_id])[-500:]

    preferenze.aggiorna_interni(utente, aggiorna)


# Le sessioni dove l'utente ha salvato un file o acceso un programma senza scrivere niente a Jack: per la pulizia delle chat vuote non sono
# vuote (rotte_conversazioni.py). Stanno accanto ai luoghi perche' l'elenco delle chat li legge gia'.
USATE = "_code_usate"
_GUARDATE: set[str] = set()   # a ogni salvataggio non si torna al database


def usata(utente: str, chat: str) -> bool:
    return chat in (preferenze.interni(utente).get(USATE) or [])


def segna_usata(utente: str, progetto_id: str, chat: str, nome: str) -> str:
    """Da adesso quella chat non e' piu' vuota. Ritorna il nome che ha nel menu, '' se non c'e' niente da segnare (ha gia' dei messaggi, sta solo
    sul dispositivo, non e' di quel progetto). Il nome non si blocca: col primo messaggio lo riscrive Jack."""
    if chat in _GUARDATE or temporanee.e_temporanea(chat):
        return ""
    conv = storage.ottieni_conversazione(utente, chat)
    if not conv or conv.get("project_id") != progetto_id:
        return ""
    titolo = ""
    if not storage.messaggi(chat, 1):
        def aggiorna(dati: dict) -> None:
            dati[USATE] = [*(x for x in dati.get(USATE) or [] if x != chat), chat][-500:]

        preferenze.aggiorna_interni(utente, aggiorna)
        titolo = str(conv.get("title") or "")
        if titolo in ("", "Nuova chat"):
            titolo = nome
            storage.aggiorna_titolo_automatico(chat, nome)
    if len(_GUARDATE) > 5000:
        _GUARDATE.clear()
    _GUARDATE.add(chat)
    return titolo


def sessioni_di(utente: str, chat: list[dict]) -> list[tuple[str, str, str]]:
    """(chat, PC, cartella) di quelle che lavorano su un PC. Si chiede PRIMA di eliminarle: dopo non si sa piu' dov'erano (vedi eliminate)."""
    luoghi = preferenze.interni(utente).get("_code_luoghi") or {}
    return [(c["id"], v["pc"], v["cartella"]) for c in chat
            if isinstance(v := luoghi.get(c.get("project_id")), dict) and v.get("pc") and v.get("cartella")]


async def eliminate(utente: str, sessioni: list[tuple[str, str, str]]) -> None:
    """Quelle chat non ci sono piu': si fermano i programmi rimasti accesi li' (attivita.py). Da un'altra chat non si vedono, quindi nessuno
    potrebbe piu' farlo, e terrebbero occupata la loro porta. Col PC spento niente: «ferma» lo aspetterebbe, e poi manderebbe un avviso."""
    if not sessioni:
        return

    def aggiorna(dati: dict) -> None:
        via = {chat for chat, _, _ in sessioni}
        if via & set(dati.get(USATE) or []):
            dati[USATE] = [x for x in dati[USATE] if x not in via]

    await asyncio.to_thread(preferenze.aggiorna_interni, utente, aggiorna)
    for chat, pc, cartella in sessioni:
        if not collegato(utente, pc) or not sa_attivita(utente, pc):
            continue
        base = {"cartella": cartella, "chat": chat}
        esito = await chiedi(utente, pc, "attivita_elenco", base, attesa=15)
        for x in esito.get("attivita") or []:
            if x.get("accesa") and collegato(utente, pc):
                await chiedi(utente, pc, "attivita_ferma", {**base, "numero": x.get("n")}, attesa=15)


def migra_questo_pc(utente: str) -> None:
    """App di Jack sul PC: le sessioni salvate come «questo-pc» prendono l'identita' vera del
    computer, cosi' si aprono anche dal telefono (passando da Jack online)."""
    mio = questo_id()
    luoghi = preferenze.interni(utente).get("_code_luoghi") or {}
    if not mio or not any(isinstance(v, dict) and v.get("pc") == QUESTO_PC for v in luoghi.values()):
        return

    def aggiorna(dati: dict) -> None:
        for v in (dati.get("_code_luoghi") or {}).values():
            if isinstance(v, dict) and v.get("pc") == QUESTO_PC:
                v["pc"] = mio

    preferenze.aggiorna_interni(utente, aggiorna)


def progetto_per_luogo(utente: str, pc_id: str, cartella: str) -> str | None:
    """Il progetto che lavora gia' in questa cartella di questo PC (le sessioni nella stessa
    cartella stanno insieme, come in un progetto)."""
    for pid, voce in (preferenze.interni(utente).get("_code_luoghi") or {}).items():
        if isinstance(voce, dict) and voce.get("pc") == pc_id and str(voce.get("cartella") or "").lower() == cartella.lower():
            return pid
    return None


# Anteprima dei siti: un indirizzo firmato (la pagina gira isolata, senza i cookie di Jack, quindi
# non puo' usare l'accesso: il permesso sta nell'indirizzo, vale poche ore e solo per un progetto).
DURATA_ANTEPRIMA = 4 * 3600


def firma_anteprima(utente: str, progetto_id: str, scadenza: int | None = None) -> str:
    scadenza = int(scadenza or time.time() + DURATA_ANTEPRIMA)
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    testo = f"anteprima|{utente}|{progetto_id}|{scadenza}".encode()
    firma = hmac.new(config.SECRET_KEY.encode(), testo, hashlib.sha256).hexdigest()[:40]
    return f"{nome}.{progetto_id}.{scadenza}.{firma}"


def leggi_anteprima(gettone: str) -> tuple[str, str] | None:
    """(utente, progetto) se l'indirizzo e' valido e non scaduto."""
    parti = str(gettone or "").split(".")
    if len(parti) != 4 or not config.SECRET_KEY:
        return None
    nome, progetto_id, scadenza, firma = parti
    try:
        utente = base64.urlsafe_b64decode(nome + "=" * (-len(nome) % 4)).decode()
        scade = int(scadenza)
    except (ValueError, UnicodeDecodeError):
        return None
    if scade < time.time():
        return None
    giusta = firma_anteprima(utente, progetto_id, scade).rsplit(".", 1)[1]
    return (utente, progetto_id) if hmac.compare_digest(giusta, firma) else None


def sa_guardare(utente: str, pc_id: str) -> bool:
    """Quel Jack sa lavorare nella scheda che l'utente ha davanti nel Browser accanto alla chat? Quello di prima ne apriva sempre una sua."""
    agente = _AGENTI.get(utente, {}).get(pc_id)
    return pc_id == QUESTO_PC or e_questo(pc_id) or bool(agente) and _numero_versione(agente.versione) >= VERSIONE_GUIDA


def sa_copiare(utente: str, pc_id: str) -> bool:
    agente = _AGENTI.get(utente, {}).get(pc_id)
    versione = pc_strumenti.VERSIONE if pc_id == QUESTO_PC or e_questo(pc_id) else agente and agente.versione
    return not versione or _numero_versione(versione) >= VERSIONE_COPIA   # spento: lo dice «chiedi», col suo avviso


# Le sessioni temporanee di Jack Code: il loro progetto e' una copia, e se ne va con loro. {progetto: {"origine", "nata", "usata"}}
TEMPORANEE = "_code_temporanee"
VECCHIA_TEMPORANEA = 8 * 86400


def temporanea(utente: str, progetto_id: str) -> dict | None:
    voce = (preferenze.interni(utente).get(TEMPORANEE) or {}).get(progetto_id)
    return voce if isinstance(voce, dict) else None


def segna_temporanea(utente: str, progetto_id: str, voce: dict | None) -> None:
    """None: non lo e' piu'."""
    def aggiorna(dati: dict) -> None:
        tutte = {k: v for k, v in (dati.get(TEMPORANEE) or {}).items() if k != progetto_id}
        dati[TEMPORANEE] = {**tutte, **({progetto_id: voce} if voce else {})}

    preferenze.aggiorna_interni(utente, aggiorna)


def imposta_luogo(utente: str, progetto_id: str, pc_id: str, cartella: str, tipo: str = "") -> None:
    def aggiorna(dati: dict) -> None:
        luoghi = dati.get("_code_luoghi") or {}
        luoghi[progetto_id] = {"pc": pc_id, "cartella": cartella, **({"tipo": tipo} if tipo else {})}
        dati["_code_luoghi"] = luoghi

    preferenze.aggiorna_interni(utente, aggiorna)


# ------------------------------------------------------------------ permesso per i comandi

_CONSENSI: dict[str, tuple[str, asyncio.Future, str]] = {}   # id -> (utente, attesa, il nome del PC se e' per un PC)
_SEMPRE: set[tuple[str, str]] = set()                  # (utente, chat): comandi senza chiedere
# I «Sempre in questa chat» stanno anche nel database, con una scadenza: prima bastava un riavvio del server (succede
# a ogni pubblicazione) per doverli ridare tutti. Si rileggono una volta sola per utente, e solo quando Jack starebbe
# per chiedere un permesso: nessuna lettura in piu' nei messaggi normali.
DURATA_SEMPRE = 7 * 86400
MAX_SEMPRE = 40
_SEMPRE_LETTI: set[str] = set()                         # utenti di cui quelli salvati sono gia' in memoria
# I permessi che non hanno «Sempre» (comandi pericolosi, messaggi da mandare, cose non chieste): la pagina non lo offre, e se
# arrivasse lo stesso vale come un «si'» per quella volta sola.
_SENZA_SEMPRE = ("#pericoloso", "#messaggio#", "#estraneo#", "#cestino")
# Si salvano solo i «Sempre» veri di una chat: tutta la chat, i file, lo schermo, il sistema, un'app collegata.
_SEMPRE_DA_SALVARE = re.compile(r"[^#]+(?:#(?:file|schermo|sistema)|#connettore:[^#]+|#a:[^#]+)?")


def sempre(utente: str, chat: str) -> bool:
    return (utente, chat) in _SEMPRE


def _sempre_vivi(salvati, versione: str) -> dict:
    """Quelli salvati che valgono ancora: non scaduti, e dati con la password di adesso (cambiandola, o con «Esci da
    tutti i dispositivi», non valgono piu': vedi _versione)."""
    if not isinstance(salvati, dict) or salvati.get("v") != versione or not isinstance(salvati.get("chat"), dict):
        return {}
    adesso = time.time()
    return {str(k): v for k, v in salvati["chat"].items() if isinstance(v, (int, float)) and v > adesso}


def _carica_sempre(utente: str) -> None:
    try:
        vivi = _sempre_vivi(preferenze.interni(utente).get("_code_sempre"), _versione(utente))
    except Exception:  # noqa: BLE001 - database irraggiungibile: si chiede il permesso, come prima
        return
    _SEMPRE.update((utente, chat) for chat in vivi)
    _SEMPRE_LETTI.add(utente)


def _salva_sempre(utente: str, chat: str) -> None:
    def aggiorna(dati: dict) -> None:
        vivi = _sempre_vivi(dati.get("_code_sempre"), versione)
        vivi.pop(chat, None)
        vivi[chat] = int(time.time() + DURATA_SEMPRE)
        dati["_code_sempre"] = {"v": versione, "chat": dict(list(vivi.items())[-MAX_SEMPRE:])}

    with contextlib.suppress(Exception):  # non salvato: vale lo stesso fino al prossimo riavvio, come prima
        versione = _versione(utente)
        preferenze.aggiorna_interni(utente, aggiorna)


async def consenti(utente: str, chat: str) -> None:
    """Un permesso gia' dato con la richiesta stessa (in Auto: «chiudi WhatsApp» e' anche il si' a usare lo schermo): vale per
    tutta la chat, come «Sempre in questa chat», cosi' un «ok, continua» dopo non lo richiede."""
    if not chat or sempre(utente, chat):
        return
    if utente not in _SEMPRE_LETTI:
        await asyncio.to_thread(_carica_sempre, utente)
        if sempre(utente, chat):
            return
    _SEMPRE.add((utente, chat))
    asyncio.get_running_loop().run_in_executor(None, _salva_sempre, utente, chat)  # senza far aspettare Jack


async def chiedi_consenso(utente: str, chat: str, avvisa, dettagli: dict, sempre_in: str = "") -> bool:
    """Mostra in chat «Esegui / No» e aspetta la scelta. avvisa(json) manda l'evento all'interfaccia.
    sempre_in: dove vale il «Sempre» quando la richiesta di per se' non ce l'ha (un messaggio: «Sempre a Ennio»)."""
    dato = lambda: sempre(utente, chat) or bool(sempre_in and sempre(utente, sempre_in))  # noqa: E731
    if dato():
        return True
    if utente not in _SEMPRE_LETTI:  # dopo un riavvio: i «Sempre» dati prima valgono ancora
        await asyncio.to_thread(_carica_sempre, utente)
        if dato():
            return True
    cid = secrets.token_urlsafe(9)
    futuro = asyncio.get_running_loop().create_future()
    _CONSENSI[cid] = (utente, futuro, str(dettagli.get("pc") or ""))
    try:
        avvisa(json.dumps({"id": cid, **domande.con_parole(dettagli)}, ensure_ascii=False))
        scelta = await asyncio.wait_for(futuro, ATTESA_CONSENSO)
    except asyncio.TimeoutError:
        return False
    finally:
        _CONSENSI.pop(cid, None)
        attese.chiudi(cid, futuro.result() if futuro.done() and not futuro.cancelled() else "scaduta")
    if scelta == "sempre" and sempre_in:
        chat = sempre_in
    if scelta == "sempre" and not any(x in chat for x in _SENZA_SEMPRE):
        _SEMPRE.add((utente, chat))
        if _SEMPRE_DA_SALVARE.fullmatch(chat):
            asyncio.get_running_loop().run_in_executor(None, _salva_sempre, utente, chat)  # senza far aspettare Jack
    return scelta in ("si", "sempre")


def pc_del_consenso(utente: str, cid: str) -> str:
    """Per quale PC e' una richiesta di permesso ("" se non riguarda un PC). Legge il database."""
    voce = _CONSENSI.get(cid)
    if not voce or voce[0] != utente or not voce[2]:
        return ""
    return next((x["id"] for x in elenco(utente) if x["nome"] == voce[2]), voce[2])


def ha_una_cornice(utente: str) -> bool:
    """C'e' un PC Windows collegato (o e' questo)?"""
    return locale() and os.name == "nt" or any(not a.pausa and "windows" in a.sistema.lower() for a in _AGENTI.get(utente, {}).values())


async def domanda_sullo_schermo(utente: str, domanda: dict, risposto, di: str = "", chi: tuple[str, str] = ("", "")) -> None:
    """La stessa scheda della chat, nella cornice dei PC dove Jack sta usando lo schermo (cornice_domanda.py; solo Windows ha la
    cornice). risposto(valore): il pulsante toccato li'. Annullata quando la scheda si chiude altrove: allora si toglie anche dai PC.
    Un programma di prima, o una cornice spenta, rispondono subito di no e resta la chat.
    di: il computer di cui si parla. Il permesso per un computer si da' solo da li' (o dalla chat): non da un altro collegato all'account.
    chi: sono_io.nuovo() di quando e' nata. Da un dispositivo che aspetta ancora il «Sì, sono io» sui PC non compare niente."""
    pc = [a for a in _AGENTI.get(utente, {}).values() if not a.pausa and "windows" in a.sistema.lower() and di in ("", a.pc_id)]
    dove = [a.pc_id for a in pc] + ([QUESTO_PC] if locale() and os.name == "nt" and (not di or e_questo(di)) else [])
    if dove and chi[1]:
        dove = [p for p in dove if await asyncio.to_thread(sono_io.puo, chi, p)]
        pc = [a for a in pc if a.pc_id in dove]
    if not dove:
        return

    async def su(pc_id: str) -> None:
        esito = await chiedi(utente, pc_id, "schermo_chiede", domanda, attesa=ATTESA_CONSENSO + 30)
        if esito.get("ok") and esito.get("scelta"):
            await risposto(str(esito["scelta"]))

    try:
        await asyncio.gather(*(su(p) for p in dove))
    except asyncio.CancelledError:
        if QUESTO_PC in dove:
            pc_strumenti.esegui("schermo_chiede_via", {"id": domanda["id"]})
        for a in pc:
            with contextlib.suppress(Exception):
                await a.manda({"tipo": "richiesta", "id": f"{domanda['id']}-via", "azione": "schermo_chiede_via", "argomenti": {"id": domanda["id"]}})
        raise


MAX_DECISI = 500
_DECISI: dict[str, tuple[str, str]] = {}  # gli ultimi permessi decisi: id -> (utente, scelta)


def rispondi_consenso(utente: str, cid: str, scelta: str) -> bool:
    voce = _CONSENSI.get(cid)
    if not voce or voce[0] != utente or voce[1].done():
        return False
    scelta = scelta if scelta in ("si", "sempre") else "no"
    voce[1].set_result(scelta)
    _DECISI[cid] = (utente, scelta)
    while len(_DECISI) > MAX_DECISI:
        _DECISI.pop(next(iter(_DECISI)))
    return True


def gia_deciso(utente: str, cid: str) -> str:
    """Che cosa ha gia' risposto da un altro dispositivo («si», «sempre», «no»), o "" se la richiesta e' scaduta davvero."""
    di, scelta = _DECISI.get(cid) or ("", "")
    return scelta if di == utente else ""
