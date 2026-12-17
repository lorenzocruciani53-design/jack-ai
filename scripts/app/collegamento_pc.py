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
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import itertools
import json
import os
import secrets
import time

from . import config, pc_strumenti, preferenze, storage, users

QUESTO_PC = "questo-pc"
ATTESA = 150          # secondi per una risposta del PC (un comando arriva a 120)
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

def _firma(utente: str) -> str | None:
    u = users.ottieni_utente(utente)
    if not u or not config.SECRET_KEY:
        return None
    versione = (u.get("password_hash") or "") if storage.is_persistente() else ""
    testo = f"jackcode-pc|{utente}|{versione}".encode()
    return hmac.new(config.SECRET_KEY.encode(), testo, hashlib.sha256).hexdigest()


def nuovo_codice(utente: str) -> str:
    firma = _firma(utente)
    if not firma:
        raise ErroreCollegamento("Questo account non puo' collegare un PC.")
    nome = base64.urlsafe_b64encode(utente.encode()).decode().rstrip("=")
    return f"jackpc.{nome}.{firma}"


def _versione(utente: str) -> str:
    """Cambia quando cambia la password: le chiavi vecchie smettono di valere."""
    u = users.ottieni_utente(utente) or {}
    return hashlib.sha256(f"jack-pc-chiave|{u.get('password_hash') or ''}".encode()).hexdigest()[:16]


def nuova_chiave(utente: str) -> str:
    """App di Jack sul PC (database in comune con Jack online): crea il codice del PC senza passare
    da Jack online. Nel database resta solo l'impronta della chiave, mai la chiave."""
    if not users.ottieni_utente(utente):
        raise ErroreCollegamento("Questo account non puo' collegare un PC.")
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
    if len(parti) != 3 or parti[0] != "jackpc":
        return None
    try:
        utente = base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    firma = _firma(utente)
    if firma and hmac.compare_digest(firma, parti[2]):
        return utente
    return utente if len(parti[2]) == 64 and _chiave_valida(utente, parti[2]) else None


# ------------------------------------------------------------------ PC conosciuti (nomi)

def _conosciuti(utente: str) -> dict:
    return preferenze.interni(utente).get("_pc_code") or {}


def nome_registrato(utente: str, pc_id: str, sistema: str) -> str:
    """Il nome del PC (PC1, PC2... alla prima volta) e quando e' stato visto l'ultima volta."""
    risultato = {}

    def aggiorna(dati: dict) -> None:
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
        pcs[pc_id] = voce
        dati["_pc_code"] = pcs
        risultato["nome"] = voce["nome"]

    preferenze.aggiorna_interni(utente, aggiorna)
    return risultato["nome"]


def rinomina(utente: str, pc_id: str, nome: str) -> str:
    nome = " ".join(str(nome or "").split())[:30]
    if not nome:
        raise ErroreCollegamento("Scegli un nome.")
    pcs = _conosciuti(utente)
    if pc_id not in pcs:
        raise ErroreCollegamento("Computer non trovato.")
    if any(k != pc_id and (v.get("nome") or "").lower() == nome.lower() for k, v in pcs.items()):
        raise ErroreCollegamento("Hai gia' un computer con questo nome.")

    def aggiorna(dati: dict) -> None:
        dati.setdefault("_pc_code", {}).setdefault(pc_id, {})["nome"] = nome

    preferenze.aggiorna_interni(utente, aggiorna)
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente:
        agente.nome = nome
    return nome


async def dimentica(utente: str, pc_id: str) -> None:
    """Scollega un PC e lo toglie dall'elenco: l'app su quel PC smette di riprovare."""
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente:
        try:
            await agente.manda({"tipo": "scollega"})
        except Exception:
            pass

    def aggiorna(dati: dict) -> None:
        (dati.get("_pc_code") or {}).pop(pc_id, None)

    preferenze.aggiorna_interni(utente, aggiorna)


# ------------------------------------------------------------------ PC accesi adesso

class Agente:
    def __init__(self, utente: str, pc_id: str, nome: str, sistema: str, ws, host: str = ""):
        self.utente, self.pc_id, self.nome, self.sistema, self.ws, self.host = utente, pc_id, nome, sistema, ws, host
        self.attese: dict[str, asyncio.Future] = {}
        self.serratura = asyncio.Lock()
        self.da = time.time()

    async def manda(self, dati: dict) -> None:
        async with self.serratura:
            await self.ws.send_text(json.dumps(dati, ensure_ascii=False))


_AGENTI: dict[str, dict[str, Agente]] = {}
_contatore = itertools.count(1)


def registra(utente: str, pc_id: str, nome: str, sistema: str, ws, host: str = "") -> Agente:
    vecchio = _AGENTI.get(utente, {}).get(pc_id)
    if vecchio:
        for f in vecchio.attese.values():
            if not f.done():
                f.set_exception(ErroreCollegamento("Il PC si e' ricollegato: riprova."))
    agente = Agente(utente, pc_id, nome, sistema, ws, host)
    _AGENTI.setdefault(utente, {})[pc_id] = agente
    return agente


def togli(agente: Agente) -> None:
    attuali = _AGENTI.get(agente.utente, {})
    if attuali.get(agente.pc_id) is agente:
        attuali.pop(agente.pc_id, None)
    for f in agente.attese.values():
        if not f.done():
            f.set_exception(ErroreCollegamento(f"{agente.nome} si e' scollegato."))


def ricevuto(agente: Agente, dati: dict) -> None:
    f = agente.attese.get(str(dati.get("id") or ""))
    if f and not f.done():
        f.set_result(dati.get("esito") if isinstance(dati.get("esito"), dict) else {"ok": False, "errore": "Risposta non valida."})


def elenco(utente: str) -> list[dict]:
    accesi = _AGENTI.get(utente, {})
    voci = []
    mio = questo_id()
    conosciuti = _conosciuti(utente)
    if locale():
        # «alias»: il nome con cui lo vedono gli altri dispositivi (PC1...), cosi' «PC1» funziona anche qui.
        voci.append({"id": mio or QUESTO_PC, "nome": "Questo PC", "acceso": True, "questo": True,
                     "sistema": pc_strumenti.info()["sistema"], "alias": (conosciuti.get(mio) or {}).get("nome") or ""})
    for pc_id, v in conosciuti.items():
        if pc_id == mio:
            continue  # e' questo computer: c'e' gia' «Questo PC», sempre acceso
        voci.append({"id": pc_id, "nome": v.get("nome") or "PC", "acceso": pc_id in accesi, "questo": False,
                     "sistema": v.get("sistema") or "", "visto": v.get("visto")})
    voci.sort(key=lambda x: (not x["questo"], not x["acceso"], x["nome"].lower()))
    return voci


def nome_di(utente: str, pc_id: str) -> str:
    if pc_id == QUESTO_PC or e_questo(pc_id):
        return "Questo PC"
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if agente:
        return agente.nome
    return (_conosciuti(utente).get(pc_id) or {}).get("nome") or "PC"


async def chiedi(utente: str, pc_id: str, azione: str, argomenti: dict | None = None, attesa: float = ATTESA) -> dict:
    """Fa fare qualcosa a un PC dell'utente e ne ritorna l'esito ({"ok": ..., ...})."""
    argomenti = argomenti or {}
    if pc_id == QUESTO_PC or e_questo(pc_id):
        if not locale():
            return {"ok": False, "errore": "«Questo PC» esiste solo nell'app di Jack sul computer."}
        return await asyncio.to_thread(pc_strumenti.esegui, azione, argomenti)
    agente = _AGENTI.get(utente, {}).get(pc_id)
    if not agente:
        return {"ok": False, "errore": f"{nome_di(utente, pc_id)} non e' collegato: deve essere acceso con Jack aperto."}
    rid = f"{next(_contatore)}-{secrets.token_hex(4)}"
    futuro = asyncio.get_running_loop().create_future()
    agente.attese[rid] = futuro
    try:
        await agente.manda({"tipo": "richiesta", "id": rid, "azione": azione, "argomenti": argomenti})
        return await asyncio.wait_for(futuro, attesa)
    except asyncio.TimeoutError:
        return {"ok": False, "errore": f"{agente.nome} non ha risposto in tempo."}
    except ErroreCollegamento as exc:
        return {"ok": False, "errore": str(exc)}
    except Exception:
        return {"ok": False, "errore": f"{agente.nome} non e' raggiungibile adesso."}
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
