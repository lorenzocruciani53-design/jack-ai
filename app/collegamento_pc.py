"""Jack Code: i computer collegati a un account e il filo tra il server e ognuno di loro.

- Un PC si collega a /ws/pc (app/agente_pc.py, dentro Jack.exe o nell'app di Jack sul PC) con un
  codice di collegamento legato all'account. Due tipi, stesso formato «jackpc.<utente>.<64 hex>»:
  firmato dal server (Jack.exe lo chiede a Jack online: il server non lo salva, lo ricalcola) oppure
  una chiave scritta nel database comune dall'app di Jack sul PC (nuova_chiave: cosi' il PC si collega
  da solo, senza codici da copiare). Cambiando password smettono di valere tutti e due.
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

from . import config, pc_strumenti, preferenze, storage, users

QUESTO_PC = "questo-pc"
ATTESA = 150          # secondi per una risposta del PC (un comando arriva a 120)
# PC spento. Uscito da poco (aggiornamento di Jack, Wi-Fi che salta: si ricollega in 2-6 secondi) lo si aspetta un
# momento invece di dire subito che e' spento. Spento davvero: alla prossima accensione arriva un avviso per riprovare
# (la richiesta non parte da sola ore dopo: chi e' davanti al PC non se l'aspetterebbe).
RITORNO_BREVE = 180
ATTESA_RITORNO = 15
VALIDITA_RICHIESTA_SOSPESA = 12 * 3600
_SENZA_AVVISO = {"info", "schema", "ferma_comandi", "schermo_finestra", "schermo_fine", "schermo_ferma",
                 "schermo_guardami_fine"}  # domande che Jack fa da solo, non richieste di chi usa Jack
_USCITI: dict[tuple[str, str], float] = {}
ATTESA_CONSENSO = 300  # secondi per il pulsante «Esegui» in chat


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
    non ha una password, che altrimenti non cambierebbe mai)."""
    try:
        n = int(preferenze.interni(utente).get("_pc_gen") or 0)
    except Exception:  # noqa: BLE001 - database irraggiungibile
        n = 0
    return f"|g{n}" if n else ""


# Codici con scadenza: ogni codice vale per un periodo di 90 giorni e per quello dopo (da 3 a 6 mesi). A ogni
# collegamento il server manda al PC il codice del periodo nuovo, che il PC salva da solo: chi resta acceso non se ne
# accorge, un codice rubato e mai usato smette di valere, un PC spento per mesi va ricollegato. I codici di prima
# (senza periodo) valgono fino al 30/6/2027: intanto i PC si aggiornano e li cambiano al primo collegamento.
PERIODO_CODICE = 90 * 86400
FINE_CODICI_VECCHI = 1814313600  # 30/6/2027


def _periodo(adesso: float | None = None) -> int:
    return int((adesso or time.time()) // PERIODO_CODICE)


def _firma(utente: str, periodo: int | None = None) -> str | None:
    u = users.ottieni_utente(utente)
    if not u or not config.SECRET_KEY:
        return None
    versione = (u.get("password_hash") or "") if storage.is_persistente() else ""
    testo = f"jackcode-pc|{utente}|{versione}{_generazione(utente)}" + (f"|p{periodo}" if periodo is not None else "")
    return hmac.new(config.SECRET_KEY.encode(), testo.encode(), hashlib.sha256).hexdigest()


def nuovo_codice(utente: str, vecchio: bool = False) -> str:
    """vecchio: il formato senza periodo, per i Jack.exe di prima del 20/12/2026 (vale fino a FINE_CODICI_VECCHI;
    una volta collegato, il PC riceve subito quello nuovo: vedi da_rinnovare)."""
    periodo = None if vecchio and time.time() < FINE_CODICI_VECCHI else _periodo()
    firma = _firma(utente, periodo)
    if not firma:
        raise ErroreCollegamento("Questo account non può collegare un PC.")
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jackpc.{nome}.{firma}" + (f".p{periodo}" if periodo is not None else "")


def da_rinnovare(codice: str) -> bool:
    """Il PC usa un codice di un periodo passato (o di prima delle scadenze): gli si manda quello nuovo."""
    parti = str(codice or "").strip().split(".")
    return len(parti) != 4 or parti[3] != f"p{_periodo()}"


def _versione(utente: str) -> str:
    """Cambia quando cambia la password: le chiavi vecchie smettono di valere."""
    u = users.ottieni_utente(utente) or {}
    return hashlib.sha256(f"jack-pc-chiave|{u.get('password_hash') or ''}{_generazione(utente)}".encode()).hexdigest()[:16]


def nuova_chiave(utente: str) -> str:
    """App di Jack sul PC (database in comune con Jack online): crea il codice del PC senza passare
    da Jack online. Nel database resta solo l'impronta della chiave, mai la chiave."""
    if not users.ottieni_utente(utente):
        raise ErroreCollegamento("Questo account non può collegare un PC.")
    chiave = secrets.token_hex(32)
    voce = {"h": hashlib.sha256(chiave.encode()).hexdigest(), "v": _versione(utente),
            "quando": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    preferenze.aggiorna_interni(utente, lambda d: d.__setitem__(
        "_pc_chiavi", ([x for x in d.get("_pc_chiavi") or [] if isinstance(x, dict)] + [voce])[-10:]))
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jackpc.{nome}.{chiave}"


def _chiave_valida(utente: str, chiave: str) -> bool:
    try:
        voci = preferenze.interni(utente).get("_pc_chiavi") or []
    except Exception:  # noqa: BLE001 - database irraggiungibile: niente collegamento
        return False
    impronta = hashlib.sha256(chiave.encode()).hexdigest()
    versione = _versione(utente)
    return any(isinstance(x, dict) and hmac.compare_digest(str(x.get("h") or ""), impronta)
               and x.get("v") == versione for x in voci)


def utente_da_codice(codice: str) -> str | None:
    parti = str(codice or "").strip().split(".")
    if len(parti) not in (3, 4) or parti[0] != "jackpc":
        return None
    try:
        utente = base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    if len(parti) == 4:
        m = re.fullmatch(r"p(\d{1,6})", parti[3])
        if not m or int(m[1]) not in (_periodo(), _periodo() - 1):
            return None  # scaduto: il PC va ricollegato
        firma = _firma(utente, int(m[1]))
        return utente if firma and hmac.compare_digest(firma, parti[2]) else None
    firma = _firma(utente)
    if firma and hmac.compare_digest(firma, parti[2]) and time.time() < FINE_CODICI_VECCHI:
        return utente
    return utente if len(parti[2]) == 64 and _chiave_valida(utente, parti[2]) else None


# ------------------------------------------------------------------ PC conosciuti (nomi)

def _conosciuti(utente: str) -> dict:
    return preferenze.interni(utente).get("_pc_code") or {}


def nome_registrato(utente: str, pc_id: str, sistema: str) -> str:
    return accogli(utente, pc_id, sistema)["nome"]


def accogli(utente: str, pc_id: str, sistema: str, pausa: bool | None = None) -> dict:
    """Un PC si e' collegato: il suo nome (PC1, PC2... alla prima volta) e se e' in pausa.
    `pausa`: l'ha cambiata l'utente su quel PC mentre era senza rete (None = vale quella salvata).
    «tolto»: scollegato per sempre da un altro dispositivo mentre era spento, glielo si dice adesso."""
    risultato = {}

    def aggiorna(dati: dict) -> None:
        tolti = dati.get("_pc_tolti") or {}
        if pc_id in tolti:
            tolti.pop(pc_id)
            dati["_pc_tolti"] = tolti
            risultato.update(nome="", pausa=False, tolto=True)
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
        voce["sistema"] = sistema[:60]
        voce["visto"] = int(time.time())
        if pausa is not None:
            voce["pausa"] = bool(pausa)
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


async def dimentica(utente: str, pc_id: str) -> None:
    """Scollega un PC per sempre e lo toglie dall'elenco: l'app su quel PC smette di riprovare. Se adesso
    e' spento lo si segna, e glielo si dice la prossima volta che prova a collegarsi (vedi accogli)."""
    agente = _AGENTI.get(utente, {}).get(pc_id)
    avvisato = False
    if agente:
        _lascia_perdere(agente, f"{agente.nome} e' stato scollegato.")
        try:
            await agente.manda({"tipo": "scollega"})
            avvisato = True
        except Exception:
            pass

    def aggiorna(dati: dict) -> None:
        c_era = (dati.get("_pc_code") or {}).pop(pc_id, None)
        (dati.get("_pc_proposte") or {}).pop(pc_id, None)
        if c_era and not avvisato:
            tolti = {**(dati.get("_pc_tolti") or {}), pc_id: int(time.time())}
            dati["_pc_tolti"] = dict(sorted(tolti.items(), key=lambda x: x[1])[-20:])

    await asyncio.to_thread(preferenze.aggiorna_interni, utente, aggiorna)


async def riammetti(utente: str, pc_id: str) -> None:
    """L'utente ha toccato «Collega» su quel PC: non e' piu' tra quelli tolti per sempre, ne' in pausa."""
    dati = await asyncio.to_thread(preferenze.interni, utente)
    if pc_id in (dati.get("_pc_tolti") or {}):
        await asyncio.to_thread(preferenze.aggiorna_interni, utente,
                                lambda d: (d.get("_pc_tolti") or {}).pop(pc_id, None))
    if ((dati.get("_pc_code") or {}).get(pc_id) or {}).get("pausa"):
        await metti_pausa(utente, pc_id, False)


async def chiudi_tutti(utente: str, motivo: str = "La password e' cambiata: ricollega il PC.") -> int:
    """Password cambiata: i PC collegati adesso vengono staccati. Le loro chiavi valevano con la
    password vecchia (vedi _versione), quindi non rientrano finche' l'utente non li ricollega."""
    agenti = list(_AGENTI.get(utente, {}).values())
    for agente in agenti:
        _lascia_perdere(agente, motivo)
        togli(agente)
        try:
            await agente.ws.close(code=4001)
        except Exception:  # noqa: BLE001 - gia' chiuso
            pass
    return len(agenti)


async def revoca_tutti(utente: str) -> int:
    """«Esci da tutti gli altri dispositivi»: anche i PC si staccano e il loro codice smette di valere (con una
    sessione rubata si potevano comandare). Per ricollegarli basta toccare «Collega» su ognuno."""
    await asyncio.to_thread(preferenze.aggiorna_interni, utente,
                            lambda d: d.__setitem__("_pc_gen", int(d.get("_pc_gen") or 0) + 1))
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
    def __init__(self, utente: str, pc_id: str, nome: str, sistema: str, ws, host: str = "", pausa: bool = False):
        self.utente, self.pc_id, self.nome, self.sistema, self.ws, self.host = utente, pc_id, nome, sistema, ws, host
        self.pausa = pausa  # «Scollega per ora»: il filo c'e', ma Jack non gli chiede niente
        self.attese: dict[str, asyncio.Future] = {}
        self.serratura = asyncio.Lock()
        self.da = time.time()

    async def manda(self, dati: dict) -> None:
        async with self.serratura:
            await self.ws.send_text(json.dumps(dati, ensure_ascii=False))


_AGENTI: dict[str, dict[str, Agente]] = {}
_contatore = itertools.count(1)


def registra(utente: str, pc_id: str, nome: str, sistema: str, ws, host: str = "", pausa: bool = False) -> Agente:
    vecchio = _AGENTI.get(utente, {}).get(pc_id)
    if vecchio:
        for f in vecchio.attese.values():
            if not f.done():
                f.set_exception(ErroreCollegamento("Il PC si è ricollegato: riprova."))
    agente = Agente(utente, pc_id, nome, sistema, ws, host, pausa)
    _AGENTI.setdefault(utente, {})[pc_id] = agente
    _USCITI.pop((utente, pc_id), None)
    return agente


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
    with contextlib.suppress(Exception):
        push.manda(utente, f"{nome} è acceso", "Prima era spento quando gli hai chiesto qualcosa: torna in chat e "
                   "scrivi «riprova».", "/chat")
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
                     "sistema": pc_strumenti.info()["sistema"], "alias": (conosciuti.get(mio) or {}).get("nome") or ""})
    for pc_id, v in conosciuti.items():
        if pc_id == mio:
            continue  # e' questo computer: c'e' gia' «Questo PC», sempre acceso
        # «acceso» = Jack ci puo' lavorare adesso. In pausa no, anche se il PC risponde (in_linea).
        pausa = bool(v.get("pausa"))
        voci.append({"id": pc_id, "nome": v.get("nome") or "PC", "acceso": pc_id in accesi and not pausa, "questo": False,
                     "pausa": pausa, "in_linea": pc_id in accesi,
                     "sistema": v.get("sistema") or "", "visto": v.get("visto")})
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


_COMANDI = {"comando", "comando_pc"}


async def chiedi(utente: str, pc_id: str, azione: str, argomenti: dict | None = None, attesa: float = ATTESA) -> dict:
    """Fa fare qualcosa a un PC dell'utente e ne ritorna l'esito ({"ok": ..., ...})."""
    argomenti = argomenti or {}
    if pc_id == QUESTO_PC or e_questo(pc_id):
        if not locale():
            return {"ok": False, "errore": "«Questo PC» esiste solo nell'app di Jack sul computer."}
        try:
            return await asyncio.to_thread(pc_strumenti.esegui, azione, argomenti)
        except asyncio.CancelledError:
            if azione in _COMANDI:  # «Stop» in chat: il comando sul PC si ferma davvero
                pc_strumenti.ferma_comandi()
            raise
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente.pausa if agente else (_conosciuti(utente).get(pc_id) or {}).get("pausa"):
        return {"ok": False, "pausa": True, "errore": in_pausa(nome_di(utente, pc_id))}
    if not agente and azione not in _SENZA_AVVISO and time.time() - _USCITI.get((utente, pc_id), 0) < RITORNO_BREVE:
        agente = await _aspetta_ritorno(utente, pc_id, min(ATTESA_RITORNO, attesa))
    if not agente:
        if azione in _SENZA_AVVISO:
            return {"ok": False, "errore": f"{nome_di(utente, pc_id)} non è collegato: deve essere acceso con Jack aperto."}
        await asyncio.to_thread(_ricorda_sospesa, utente, pc_id)
        return {"ok": False, "spento": True, "errore": f"{nome_di(utente, pc_id)} è spento (o Jack non è aperto). "
                "Appena si accende ti mando un avviso, così riprovi."}
    rid = f"{next(_contatore)}-{secrets.token_hex(4)}"
    futuro = asyncio.get_running_loop().create_future()
    agente.attese[rid] = futuro
    try:
        await agente.manda({"tipo": "richiesta", "id": rid, "azione": azione, "argomenti": argomenti})
        return await asyncio.wait_for(futuro, attesa)
    except asyncio.TimeoutError:
        return {"ok": False, "errore": f"{agente.nome} non ha risposto in tempo."}
    except asyncio.CancelledError:
        if azione in _COMANDI:
            # «Stop» in chat: prima si smetteva solo di aspettare e il comando continuava sul PC.
            with contextlib.suppress(Exception):
                await asyncio.shield(agente.manda({"tipo": "richiesta", "id": f"{rid}-ferma", "azione": "ferma_comandi",
                                                   "argomenti": {}}))
        raise
    except ErroreCollegamento as exc:
        return {"ok": False, "errore": str(exc)}
    except Exception:
        return {"ok": False, "errore": f"{agente.nome} non è raggiungibile adesso."}
    finally:
        agente.attese.pop(rid, None)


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


def imposta_luogo(utente: str, progetto_id: str, pc_id: str, cartella: str, tipo: str = "") -> None:
    def aggiorna(dati: dict) -> None:
        luoghi = dati.get("_code_luoghi") or {}
        luoghi[progetto_id] = {"pc": pc_id, "cartella": cartella, **({"tipo": tipo} if tipo else {})}
        dati["_code_luoghi"] = luoghi

    preferenze.aggiorna_interni(utente, aggiorna)


# ------------------------------------------------------------------ permesso per i comandi

_CONSENSI: dict[str, tuple[str, asyncio.Future]] = {}   # id -> (utente, attesa)
_SEMPRE: set[tuple[str, str]] = set()                  # (utente, chat): comandi senza chiedere


def sempre(utente: str, chat: str) -> bool:
    return (utente, chat) in _SEMPRE


async def chiedi_consenso(utente: str, chat: str, avvisa, dettagli: dict) -> bool:
    """Mostra in chat «Esegui / No» e aspetta la scelta. avvisa(json) manda l'evento all'interfaccia."""
    if sempre(utente, chat):
        return True
    cid = secrets.token_urlsafe(9)
    futuro = asyncio.get_running_loop().create_future()
    _CONSENSI[cid] = (utente, futuro)
    try:
        avvisa(json.dumps({"id": cid, **dettagli}, ensure_ascii=False))
        scelta = await asyncio.wait_for(futuro, ATTESA_CONSENSO)
    except asyncio.TimeoutError:
        return False
    finally:
        _CONSENSI.pop(cid, None)
    if scelta == "sempre":
        _SEMPRE.add((utente, chat))
    return scelta in ("si", "sempre")


def rispondi_consenso(utente: str, cid: str, scelta: str) -> bool:
    voce = _CONSENSI.get(cid)
    if not voce or voce[0] != utente or voce[1].done():
        return False
    voce[1].set_result(scelta if scelta in ("si", "sempre") else "no")
    return True
