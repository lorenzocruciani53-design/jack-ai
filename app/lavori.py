"""Lavori in sottofondo: Jack prende una richiesta lunga («fammi una ricerca completa su…»,
«confronta questi 5 prodotti…»), risponde subito «ci lavoro» e la porta avanti da solo,
mentre l'utente continua a chattare. Funziona come gli «aiutanti» di un assistente vero:

1. organizza il lavoro: se si divide in parti indipendenti, le spezza (al massimo MAX_PARTI);
2. le parti girano IN PARALLELO, ognuna con gli strumenti veri (ricerca web, lettura di più
   fonti, calcoli, meteo, prezzi...) e con molti piu' passaggi di una risposta normale;
3. un modello forte mette insieme i risultati e ricontrolla la risposta finale;
4. il risultato arriva nella chat da cui e' partito, con una notifica.

Vivono in memoria (sono task asyncio del server). Se il server si riavvia a meta' (un
aggiornamento su Render), allo spegnimento ogni lavoro in corso viene riprogrammato come
attivita' da rifare subito (vedi riprogramma_in_corso + promemoria): riparte da solo.
Se invece si ferma di colpo (memoria finita, un errore grave) lo spegnimento non avviene: per questo ogni lavoro
in corso e' segnato anche nel database (_lavori_aperti) e all'avvio quelli rimasti ripartono (riprendi_rimasti).
Nel database, accanto al lavoro, restano il piano e le parti gia' finite: chi riparte non le rifa' (prima
ripartiva da zero a ogni riavvio, senza limite). Un lavoro riparte al massimo MAX_RIPRESE volte: poi in chat
arriva quello che era pronto. Lo stesso quando supera il tempo massimo: le parti pronte non si buttano.
Finche' c'e' un lavoro in corso il server si tiene sveglio da se' (vedi main.py, _ciclo_resta_acceso).

Se a meta' lavoro finisce il limite del piano (crediti.py) il lavoro va IN PAUSA: non lo finiscono i modelli gratuiti. Le parti pronte
restano salvate, in chat c'e' scritto quando riprende, e al momento giusto riparte da solo da dove era, con lo stesso promemoria dei
riavvii («|pausa]» in fondo). Chi non vuole aspettare lo fa finire subito col suo credito, a un prezzo fisso che dipende da quello che
manca (finisci_adesso): se Jack non ci riesce o lo si ferma, i soldi tornano. Su Gratis un lavoro costa 5 crediti: se oggi non bastano, parte da solo quando il limite riparte (piu_tardi).
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import re
import random
import sys
import time
import uuid

from . import crediti, credito, diretta, estranei, preferenze, promemoria, push, storage

MAX_PARTI = 4                # aiutanti in parallelo per un lavoro
MAX_ATTIVI_PER_UTENTE = 3    # lavori contemporanei per persona (le quote gratuite sono poche)
# Pro e Max possono far lavorare Jack su piu' cose insieme (21/12/2026): e' uno dei vantaggi veri dei piani alti.
# Ogni lavoro si paga coi crediti di chi lo chiede, quindi il costo massimo del piano non cambia.
MAX_ATTIVI_PIANO = {"pro": 5, "max": 8}
# Su Gratis un lavoro e' un aiutante solo, uno alla volta, e costa 5 crediti: prima 4 parti x 25 giri facevano
# piu' di 100 chiamate per 1 credito, consumando le quote gratuite di tutti.
MAX_ATTIVI_GRATIS = 1
COSTO_GRATIS = 5
DURATA_MASSIMA = 2 * 3600    # oltre, si chiude con quello che c'e' (le parti pronte vanno in chat lo stesso)
DURATA_PARTE = 25 * 60       # una singola parte non puo' bloccare tutto il lavoro
TEMPO_PIANO, TEMPO_SINTESI, TEMPO_VERIFICA = 60, 180, 120  # secondi per organizzare, unire e ricontrollare
TIENI_FINITI = 24 * 3600     # quanto restano visibili nell'elenco quelli finiti
MAX_PASSI = 40               # righe di avanzamento tenute per lavoro
MAX_RIPRESE = 2              # quante volte un lavoro riparte dopo un riavvio del server: poi consegna quello che ha
MAX_SALVATO = 30000          # caratteri del risultato di una parte tenuti nel database per non rifarla
MAX_PER_SINTESI = 6000       # caratteri di ogni parte che legge chi unisce i risultati
PREFISSO_RIPRESA = "[lavoro:"  # promemoria «da fare» che fa ripartire un lavoro interrotto
APERTI = "_lavori_aperti"     # riga del database con i lavori in corso di tutti (per gli arresti improvvisi)

_LAVORI: dict[str, dict] = {}
_TASK: dict[str, asyncio.Task] = {}
_RIPRESI: set[tuple[str, str]] = set()   # (utente, lavoro interrotto) gia' ripartiti da quando il server e' acceso
_CONSEGNE: set[asyncio.Task] = set()     # consegne di lavori che non ripartono piu': restano vive fino alla fine


class _Pausa(Exception):
    """A meta' lavoro e' finito il limite: ci si ferma qui, e si riprende quando riparte (riparte: il momento)."""

    def __init__(self, riparte: float):
        super().__init__("limite finito")
        self.riparte = riparte


def _fermo(lav: dict) -> float:
    """Il momento in cui riparte il limite, se e' finito e la risposta di adesso ne ha gia' preso oltre il dovuto (crediti.MARGINE);
    0 se si va avanti. Solo per chi ha un piano: su Gratis un lavoro si paga tutto all'inizio."""
    if float(lav.get("pausa_finta") or 0) > time.time():
        return lav["pausa_finta"]
    chi = crediti.chi_scrive() or {}
    finito = chi.get("fermo")
    return float(finito[1]) if finito and chi.get("piano") != "gratis" and not chi.get("claude") else 0.0


def _adesso() -> float:
    return time.time()


def _pulisci_vecchi() -> None:
    limite = _adesso() - TIENI_FINITI
    for lid in [k for k, v in _LAVORI.items() if v["stato"] not in ("in_corso",) and (v.get("finito") or 0) < limite]:
        _LAVORI.pop(lid, None)


def _pubblico(lav: dict) -> dict:
    """Quello che vede l'interfaccia (niente richiesta intera: puo' essere lunga)."""
    return {
        "id": lav["id"], "titolo": lav["titolo"], "stato": lav["stato"], "conv_id": lav["conv_id"],
        "parti": [{"titolo": p["titolo"], "stato": p["stato"]} for p in lav["parti"]],
        "passi": lav["passi"][-8:], "inizio": lav["inizio"], "finito": lav.get("finito"),
        "anteprima": lav.get("anteprima", ""),
    }


def attivi_totali() -> int:
    return sum(1 for v in _LAVORI.values() if v["stato"] == "in_corso")


def elenco(username: str) -> list[dict]:
    _pulisci_vecchi()
    propri = [v for v in _LAVORI.values() if v["username"] == username]
    propri.sort(key=lambda v: (v["stato"] != "in_corso", -v["inizio"]))
    return [_pubblico(v) for v in propri]


def descrivi_per_jack(username: str) -> str:
    """Per lo strumento «lavori_in_sottofondo»: a che punto sono, in parole."""
    righe = []
    for v in elenco(username):
        durata = int(((v.get("finito") or _adesso()) - v["inizio"]) // 60)
        parti = ", ".join(f"{p['titolo']} ({_STATI.get(p['stato'], p['stato'])})" for p in v["parti"])
        righe.append(f"- [{v['id']}] {v['titolo']}: {_STATI.get(v['stato'], v['stato'])}, da {durata} min"
                     + (f". Parti: {parti}" if parti else "")
                     + (f". Ultimo passo: {v['passi'][-1]}" if v["passi"] else ""))
    return "\n".join(righe) or "Nessun lavoro in sottofondo, ne' in corso ne' finito nelle ultime 24 ore."


_STATI = {"in_corso": "in corso", "fatto": "finito", "fallito": "non riuscito", "fermato": "fermato",
          "attesa": "in attesa", "interrotto": "interrotto", "pausa": "in pausa finché il limite riparte"}


def _segna(lav: dict, testo: str) -> None:
    testo = " ".join(str(testo).split())[:140]
    if testo and (not lav["passi"] or lav["passi"][-1] != testo):
        lav["passi"].append(testo)
        del lav["passi"][:-MAX_PASSI]


def e_gratis(username: str) -> bool:
    """Il piano di chi sta usando Jack, gia' letto all'inizio della risposta (niente letture in piu')."""
    chi = crediti._UTENTE.get()
    if chi and chi.get("username") == username:
        return chi.get("piano") == "gratis"
    from . import piani
    return piani.piano_di(username) == "gratis"


def max_attivi(username: str) -> int:
    """Quanti lavori insieme puo' avere chi non e' su Gratis: dal piano gia' letto all'inizio della risposta. Fuori da
    una risposta (un promemoria che fa ripartire un lavoro) il numero di Plus, senza letture in piu'."""
    chi = crediti._UTENTE.get()
    if chi and chi.get("username") == username:
        if chi.get("senza_limiti"):
            return MAX_ATTIVI_PIANO["max"]
        return MAX_ATTIVI_PIANO.get(chi.get("piano") or "", MAX_ATTIVI_PER_UTENTE)
    return MAX_ATTIVI_PER_UTENTE


class _Ripresa(str):
    """La richiesta di un lavoro interrotto da un riavvio, che riparte: e' il testo di sempre, e in piu' dice quale
    lavoro era (per ritrovare le parti gia' pronte) e quante volte e' gia' ripartito. La crea da_riprendere e la
    legge avvia: chi sta in mezzo (main.py) la deve passare cosi' com'e'."""
    lid = ""    # il lavoro interrotto ("" nei promemoria di prima del 20/12/2026, che non lo dicevano)
    volta = 1   # 1 = e' la prima volta che riparte
    pausa = False   # non un riavvio: aspettava che ripartisse il limite
    da_pagare = False   # Gratis, mai cominciato: i suoi crediti si tolgono quando parte
    detto = ""   # le parole dell'utente da cui viene (estranei.DETTO)
    pagato: dict | None = None   # «Finiscilo adesso»: {"id" nel credito, "c": centesimi, "costato": dollari gia' spesi}


def avvia(username: str, richiesta: str, conv_id: str, titolo: str = "", gratis: bool = False) -> dict:
    """Fa partire un lavoro. Ritorna il lavoro (pubblico) o solleva ValueError con il motivo."""
    ripresa = richiesta if isinstance(richiesta, _Ripresa) else None
    richiesta = (richiesta or "").strip()
    if not richiesta:
        raise ValueError("manca la richiesta da portare avanti")
    if not conv_id:
        raise ValueError("serve una chat in cui lasciare il risultato")
    _pulisci_vecchi()
    titolo = " ".join((titolo or richiesta).split())[:70]
    interrotto = (username, ripresa.lid) if ripresa is not None and ripresa.lid else None
    if interrotto in _RIPRESI:
        raise ValueError("questo lavoro è già ripartito")  # due promemoria per lo stesso lavoro: non parte doppio
    if ripresa is not None and ripresa.volta > MAX_RIPRESE:
        # Gia' ripartito troppe volte (tanti aggiornamenti del server uno dopo l'altro): non riparte piu'. Prima
        # ripartiva da zero a ogni riavvio, senza limite, consumando ogni volta chiamate alle AI. In chat va quello
        # che era gia' pronto, e main.py non scrive «lo riprendo» (per lui la ripresa non e' riuscita).
        if interrotto:
            _RIPRESI.add(interrotto)
        consegna = asyncio.get_running_loop().create_task(_consegna_interrotto(username, conv_id, ripresa.lid, titolo))
        _CONSEGNE.add(consegna)
        consegna.add_done_callback(_CONSEGNE.discard)
        raise ValueError("interrotto troppe volte dai riavvii: non riparte, in chat va quello che era pronto")
    massimo = MAX_ATTIVI_GRATIS if gratis else max_attivi(username)
    if sum(1 for v in _LAVORI.values() if v["username"] == username and v["stato"] == "in_corso") >= massimo:
        raise ValueError("c'è già un lavoro in corso: sul piano Gratis se ne fa uno alla volta" if gratis else
                         f"ci sono già {massimo} lavori in corso: aspetta che uno finisca o fermane uno")
    lav = {
        "id": uuid.uuid4().hex[:8], "username": username, "richiesta": richiesta[:6000], "titolo": titolo,
        "conv_id": conv_id, "stato": "in_corso", "parti": [], "passi": [], "inizio": _adesso(),
        "max_parti": 1 if gratis else MAX_PARTI,
        # Quante volte e' gia' ripartito dopo un riavvio, e da quale lavoro interrotto riprende le parti pronte.
        "riprese": ripresa.volta if ripresa is not None else 0,
        "ripresa_di": ripresa.lid if ripresa is not None else "",
        # Le parole dell'utente: dicono quali azioni ha chiesto lui (estranei.py). Con lui davanti stanno in DETTO, dopo un riavvio qui.
        "pagato": ripresa.pagato if ripresa is not None else None,
        "detto": ((ripresa.detto if ripresa is not None else "") or estranei.DETTO.get())[:6000],
    }
    if interrotto:
        _RIPRESI.add(interrotto)
        if ripresa.pausa:
            _LAVORI.pop(ripresa.lid, None)  # nell'elenco non resta anche quello in pausa
    _LAVORI[lav["id"]] = lav
    task = asyncio.get_running_loop().create_task(_esegui(lav))
    _TASK[lav["id"]] = task
    task.add_done_callback(lambda _t, lid=lav["id"]: _TASK.pop(lid, None))
    return _pubblico(lav)


def ferma(username: str, lid: str) -> bool:
    lav = _LAVORI.get((lid or "").strip())
    if not lav or lav["username"] != username or lav["stato"] not in ("in_corso", "pausa"):
        return False
    if lav["stato"] == "pausa":  # dal database e dai promemoria: se no riparte lo stesso
        _togli_ripresa(username, lav["id"])
        _togli_aperti([lav["id"]])
    lav["stato"] = "fermato"
    lav["finito"] = _adesso()
    try:  # chiamata dallo strumento di Jack (nel ciclo) o da una rotta normale (in un thread, senza ciclo)
        ciclo = asyncio.get_running_loop()
    except RuntimeError:
        ciclo = None
    task = _TASK.get(lav["id"])
    if task:
        if ciclo is not None and task.get_loop() is ciclo:
            task.cancel()
        else:  # da un altro thread il task si ferma passando dal suo ciclo: e' il modo sicuro
            try:
                task.get_loop().call_soon_threadsafe(task.cancel)
            except RuntimeError:  # il suo ciclo e' gia' chiuso
                task.cancel()

    def _avvisa() -> None:
        with contextlib.suppress(Exception):
            storage.salva_messaggio(lav["conv_id"], "assistant", f"⏹ Ho fermato il lavoro «{lav['titolo']}», come mi hai chiesto."
                                    + (" Non lo paghi: i soldi sono tornati nel credito." if lav.get("pagato") else ""))

    if ciclo is not None:  # la scrittura nel database in un thread: il ciclo di tutti non si ferma ad aspettarla
        ciclo.run_in_executor(None, _avvisa)
    else:
        _avvisa()
    return True


def _tra_poco() -> float:
    return time.time() + 60


def _troppo_vecchio(voce: dict, adesso: float) -> bool:
    """Segnato in corso da piu' del tempo massimo di un lavoro (piu' un'ora): non sta girando e chi l'aveva chiesto
    non se lo aspetta piu'. Non resta nel database con dentro i suoi risultati. Quelli in pausa si contano da quando riprendono."""
    return not isinstance(voce, dict) or adesso - max(float(voce.get("inizio") or 0), float(voce.get("pausa_fino") or 0)) > DURATA_MASSIMA + 3600


def _voce(lav: dict) -> dict:
    """Quello che resta nel database di un lavoro in corso: chi, dove, cosa, e il piano con le parti gia' finite,
    cosi' dopo un riavvio del server si riparte da li' invece che da zero."""
    parti = lav.get("parti") or []
    limite = MAX_SALVATO if len(parti) == 1 else MAX_PER_SINTESI  # con piu' parti, di ognuna si usa solo l'inizio
    return {"username": lav["username"], "conv_id": lav["conv_id"], "richiesta": lav["richiesta"],
            "titolo": lav["titolo"], "inizio": time.time(), "riprese": int(lav.get("riprese") or 0), "detto": lav.get("detto") or "",
            **({"pagato": {**lav["pagato"], "costato": _costato(lav)}} if lav.get("pagato") else {}),
            "parti": [{"titolo": p.get("titolo") or "", "compito": p.get("compito") or "",
                       "risultato": str(p.get("risultato") or "")[:limite]} for p in parti]}


def _costato(lav: dict) -> float:
    """I dollari spesi finora per un lavoro pagato, anche prima di un riavvio."""
    return round(float(lav["pagato"].get("costato") or 0) + float((lav.get("conto") or {}).get("costato") or 0), 5)


def _segna_aperto(lav: dict) -> dict | None:
    """Segna nel database che il lavoro e' in corso. Se riparte dopo un riavvio, con la stessa scrittura prende
    quello che il lavoro interrotto aveva salvato (richiesta intera, piano, parti pronte) e lo ritorna: solo
    a chi l'aveva chiesto."""
    trovato: list[dict] = []

    def fai(d: dict) -> None:
        if lav["stato"] != "in_corso":
            return  # fermato nel frattempo: segnarlo adesso lo farebbe ripartire da solo al prossimo avvio
        adesso = time.time()
        voci = {k: v for k, v in (d.get("_voci") or {}).items() if not _troppo_vecchio(v, adesso)}
        voce = _voce(lav)
        prima = voci.get(lav.get("ripresa_di") or "")
        if prima and prima.get("username") == lav["username"]:
            del voci[lav["ripresa_di"]]
            trovato.append(prima)
            voce.update(richiesta=str(prima.get("richiesta") or voce["richiesta"]),
                        titolo=str(prima.get("titolo") or voce["titolo"]), parti=list(prima.get("parti") or []),
                        detto=str(prima.get("detto") or voce["detto"]),
                        **({"pagato": prima["pagato"]} if prima.get("pagato") and not voce.get("pagato") else {}))
        voci[lav["id"]] = voce
        d["_voci"] = voci
    preferenze.aggiorna_interni(APERTI, fai)
    return trovato[0] if trovato else None


def _riparti_da(lav: dict, salvato: dict) -> None:
    """Rimette nel lavoro che riparte quello che c'era prima del riavvio: la richiesta intera (nel promemoria ce ne
    stanno 500 caratteri), il titolo, e il piano con le parti gia' finite, che non si rifanno."""
    if str(salvato.get("richiesta") or "").strip():
        lav["richiesta"] = str(salvato["richiesta"])[:6000]
    if str(salvato.get("titolo") or "").strip():
        lav["titolo"] = " ".join(str(salvato["titolo"]).split())[:70]
    lav["detto"] = str(salvato.get("detto") or lav.get("detto") or "")[:6000]
    lav["pagato"] = lav.get("pagato") or salvato.get("pagato")
    parti = []
    for p in salvato.get("parti") or []:
        if not isinstance(p, dict) or not str(p.get("compito") or "").strip():
            return  # piano rovinato: si riorganizza da capo
        risultato = str(p.get("risultato") or "")
        parti.append({"titolo": " ".join(str(p.get("titolo") or "Parte").split())[:40], "compito": str(p["compito"])[:6000],
                      "stato": "fatto" if risultato.strip() else "attesa", "risultato": risultato})
    if any(p["stato"] == "fatto" for p in parti) or lav["pagato"]:  # niente di pronto: tanto vale organizzarlo di nuovo (il prezzo pero' e' fatto su queste)
        lav["parti"] = parti[:MAX_PARTI]


def _salva_parti(lav: dict) -> None:
    """Dopo ogni parte finita: il piano e i risultati pronti vanno nel database (un riavvio non li butta piu')."""
    def fai(d: dict) -> None:
        if lav["stato"] not in ("in_corso", "interrotto"):
            return  # finito o fermato nel frattempo: dal registro e' gia' uscito, non ci deve rientrare
        voci = dict(d.get("_voci") or {})
        prima = voci.get(lav["id"]) or {}
        if prima and prima.get("username") != lav["username"]:
            return
        voci[lav["id"]] = {**_voce(lav), **{k: prima[k] for k in ("inizio", "in_attesa") if k in prima}}
        d["_voci"] = voci
    preferenze.aggiorna_interni(APERTI, fai)


def _togli_aperti(ids: list[str]) -> None:
    def fai(d: dict) -> None:
        d["_voci"] = {k: v for k, v in (d.get("_voci") or {}).items() if k not in ids}
    if ids:
        preferenze.aggiorna_interni(APERTI, fai)


def _prendi_salvato(lid: str, username: str) -> dict | None:
    """Toglie dal database un lavoro interrotto e ritorna quello che aveva salvato (solo a chi l'aveva chiesto)."""
    preso: list[dict] = []

    def fai(d: dict) -> None:
        voci = dict(d.get("_voci") or {})
        if (voci.get(lid) or {}).get("username") == username:
            preso.append(voci.pop(lid))
            d["_voci"] = voci
    if lid:
        preferenze.aggiorna_interni(APERTI, fai)
    return preso[0] if preso else None


def _testo_ripresa(conv_id: str, lid: str, volta: int, richiesta: str, perche: str = "") -> str:
    """Il promemoria «da fare» che fa ripartire un lavoro interrotto. Oltre alla chat dice quale lavoro era (per
    ritrovare le parti gia' pronte) e quante volte e' gia' ripartito (per non ripartire all'infinito). perche: «pausa» o «nuovo»."""
    if perche == "nuovo":  # mai cominciato: la richiesta, e le parole dell'utente da cui viene (estranei.DETTO), ci sono solo qui
        detto = estranei.DETTO.get().strip()[:2500]
        return f"{PREFISSO_RIPRESA}{conv_id}|{lid}|{volta}|{perche}|{len(detto)}] {detto}{richiesta}"[:6000]
    return f"{PREFISSO_RIPRESA}{conv_id}|{lid}|{volta}{'|' + perche if perche else ''}] {richiesta}"[:promemoria.MAX_TESTO]


def piu_tardi(username: str, richiesta: str, conv_id: str, riparte: float) -> None:
    """Un lavoro del Gratis che oggi non ci sta piu': parte da solo, coi crediti di domani."""
    promemoria.crea_di_jack(username, _testo_ripresa(conv_id, "", 0, richiesta, "nuovo"), max(riparte, time.time()) + random.uniform(5, 300))


def riprendi_rimasti() -> int:
    """All'avvio: i lavori rimasti segnati come aperti (il server si e' fermato di colpo, senza riprogrammarli)
    diventano attivita' da rifare tra un minuto, come allo spegnimento normale. Restano nel database, segnati
    «in attesa», con le parti gia' pronte: chi riparte le ritrova, e al prossimo avvio non ripartono due volte."""
    if not (preferenze.interni(APERTI).get("_voci") or {}):
        return 0
    da_fare: list[tuple[str, dict]] = []

    def fai(d: dict) -> None:
        adesso = time.time()
        voci = {}
        for lid, v in (d.get("_voci") or {}).items():
            if _troppo_vecchio(v, adesso):
                continue  # troppo vecchio: chi l'aveva chiesto non se lo aspetta piu'
            if not v.get("in_attesa") and lid not in _LAVORI:  # non riprogrammato e non di questo avvio: era rimasto
                v = {**v, "in_attesa": True}
                da_fare.append((lid, v))
            voci[lid] = v
        d["_voci"] = voci
    preferenze.aggiorna_interni(APERTI, fai)
    quanti = 0
    for lid, v in da_fare:
        try:
            promemoria.crea_di_jack(v["username"], _testo_ripresa(v["conv_id"], lid, int(v.get("riprese") or 0) + 1, v["richiesta"]),
                                    _tra_poco())
            quanti += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] non riesco a riprendere un lavoro rimasto: {exc!r}", file=sys.stderr)
    return quanti


def riprogramma_in_corso() -> int:
    """Allo spegnimento del server: ogni lavoro a meta' diventa un'attivita' da rifare tra un
    minuto (i promemoria stanno nel database, sopravvivono al riavvio)."""
    quanti = 0
    tra_poco = _tra_poco()
    fatti = []
    for lav in list(_LAVORI.values()):
        if lav["stato"] != "in_corso":
            continue
        testo = _testo_ripresa(lav["conv_id"], lav["id"], int(lav.get("riprese") or 0) + 1, lav["richiesta"])
        try:
            promemoria.crea_di_jack(lav["username"], testo, tra_poco)
            lav["stato"] = "interrotto"
            fatti.append(lav)
            quanti += 1
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] non riesco a riprogrammare {lav['id']}: {exc!r}", file=sys.stderr)

    def fai(d: dict) -> None:
        # Gia' riprogrammati: restano nel database con le parti pronte (chi riparte le ritrova), segnati
        # «in attesa» cosi' all'avvio non ripartono due volte.
        voci = dict(d.get("_voci") or {})
        for lav in fatti:
            prima = voci.get(lav["id"]) or {}
            if prima and prima.get("username") != lav["username"]:
                continue
            voci[lav["id"]] = {**_voce(lav), **({"inizio": prima["inizio"]} if "inizio" in prima else {}), "in_attesa": True}
        d["_voci"] = voci
    if fatti:
        with contextlib.suppress(Exception):
            preferenze.aggiorna_interni(APERTI, fai)
    return quanti


def da_riprendere(richiesta: str) -> tuple[str, str] | None:
    """Se un'attivita' programmata e' un lavoro interrotto: (conv_id, richiesta). La richiesta porta con se' quale
    lavoro era e quante volte e' gia' ripartito (vedi _Ripresa): va passata ad avvia cosi' com'e'."""
    m = re.match(re.escape(PREFISSO_RIPRESA) + r"([^\]]+)\]\s*(.*)", richiesta or "", re.DOTALL)
    if not m:
        return None
    conv_id, lid, volta, perche, sue = (m.group(1).split("|") + ["", "", "", ""])[:5]  # prima del 20/12/2026 c'era solo la chat
    sue = int(sue) if re.fullmatch(r"[0-9]{1,4}", sue) else 0
    testo = _Ripresa(m.group(2)[sue:])
    testo.detto = m.group(2)[:sue]
    testo.lid = lid if re.fullmatch(r"[0-9a-f]{8}", lid) else ""
    testo.volta = max(0 if perche else 1, int(volta)) if re.fullmatch(r"[0-9]{1,3}", volta) else 1
    testo.pausa, testo.da_pagare = perche in ("pausa", "nuovo"), perche == "nuovo"
    return conv_id, testo


async def riprendi(username: str, conv_id: str, richiesta: "_Ripresa") -> None:
    """All'ora segnata: riparte un lavoro interrotto da un riavvio, o rimasto in pausa finche' il limite ripartiva."""
    gratis = await asyncio.to_thread(e_gratis, username)
    if not await asyncio.to_thread(storage.ottieni_conversazione, username, conv_id):
        if richiesta.pausa:
            return  # ha cancellato la chat: non lo vuole piu'
        conv_id = (await asyncio.to_thread(storage.crea_conversazione, username, None))["id"]
    if richiesta.da_pagare and gratis:
        try:
            await asyncio.to_thread(crediti.prenota_messaggio, username, "lavoro", COSTO_GRATIS)
        except crediti.Esauriti as exc:  # li ha gia' usati: domani
            await asyncio.to_thread(piu_tardi, username, str(richiesta), conv_id, exc.riparte)
            return
    avvia(username, richiesta, conv_id, gratis=gratis)
    if not richiesta.pausa:
        await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant",
                                "🔄 Jack si era riavviato a metà lavoro: lo riprendo da dove ero rimasto, ti avviso quando ho finito.")


# ---------------------------------------------------------------- esecuzione

PROMPT_PIANO = """Sei l'organizzatore dei lavori lunghi di Jack. Ti arriva una richiesta dell'utente da portare
avanti in sottofondo. Decidi se conviene dividerla in parti INDIPENDENTI da fare in parallelo (ognuna
la fa un aiutante diverso, che non vede le altre). Dividi solo se le parti sono davvero separabili
(es. un prodotto/argomento/fonte per parte); altrimenti una parte sola con la richiesta intera.
Massimo {max} parti. Ogni compito deve essere completo e capibile da solo (ripeti il contesto che serve).
Rispondi SOLO con JSON, senza altro testo:
{{"titolo": "titolo breve del lavoro", "parti": [{{"titolo": "2-5 parole", "compito": "istruzioni complete"}}]}}"""

PROMPT_PARTE = """Stai facendo un lavoro in sottofondo per l'utente: nessuno ti aspetta, quindi prenditi i
passaggi che servono e fallo bene. Usa davvero gli strumenti (ricerca web, lettura di piu' fonti,
calcoli...) invece di andare a memoria per fatti, numeri e cose recenti; quando trovi dati, indica la
fonte. Non chiedere conferme e non fare domande: decidi tu in modo ragionevole e dillo.
{contesto}COMPITO:
{compito}"""

PROMPT_SINTESI = """Hai portato avanti in sottofondo questa richiesta dell'utente:
«{richiesta}»

Diversi aiutanti hanno fatto una parte ciascuno. Ecco i loro risultati:

{risultati}

Scrivi ora la risposta finale completa per l'utente, in italiano: unisci tutto in modo ordinato,
togli le ripetizioni, segnala se due parti si contraddicono, tieni fonti e numeri. Non parlare degli
«aiutanti» o delle «parti». Scrivi solo quello che risulta dai risultati qui sopra: non dire di aver
fatto (mandato, salvato, creato, prenotato...) niente che li' non ci sia. Se qualche parte non e'
riuscita, dillo chiaramente in una riga. Sei Jack: non nominare modelli o aziende di AI."""

PROMPT_VERIFICA = """Ricontrolla questa risposta a un lavoro richiesto dall'utente prima di consegnarla.
Richiesta: «{richiesta}»

Risposta:
{risposta}

Risponde davvero a TUTTO quello che e' stato chiesto? Ci sono errori evidenti, calcoli sbagliati,
contraddizioni? Se e' tutto a posto rispondi solo OK. Altrimenti riscrivi la risposta intera corretta
(senza commenti sul controllo)."""


def _json_dal_testo(testo: str) -> dict | None:
    m = re.search(r"\{.*\}", testo or "", re.DOTALL)
    if not m:
        return None
    try:
        dati = json.loads(m.group(0))
        return dati if isinstance(dati, dict) else None
    except json.JSONDecodeError:
        return None


async def _testo(messages: list[dict]) -> str:
    from . import ai_router, provider_ai

    # Piano, sintesi e verifica di un lavoro lungo: nessuno aspetta, quindi il modello grande che ci pensa a fondo.
    ai_router._PENSIERO.set("alto")
    data = await ai_router._chiama_con_riserve(messages, ai_router.MODELLO_FORTE, None)
    return provider_ai.testo_risposta(data).strip()


async def _organizza(lav: dict) -> list[dict]:
    _segna(lav, "Organizzo il lavoro")
    try:
        testo = await asyncio.wait_for(_testo([
            {"role": "system", "content": PROMPT_PIANO.format(max=lav.get("max_parti", MAX_PARTI))},
            {"role": "user", "content": lav["richiesta"]},
        ]), TEMPO_PIANO)
        dati = _json_dal_testo(testo) or {}
    except Exception:  # noqa: BLE001 - senza piano si fa tutto in una parte
        dati = {}
    parti = []
    for p in (dati.get("parti") or [])[:lav.get("max_parti", MAX_PARTI)]:
        if isinstance(p, dict) and str(p.get("compito", "")).strip():
            parti.append({"titolo": " ".join(str(p.get("titolo") or "Parte").split())[:40],
                          "compito": str(p["compito"]).strip()[:4000], "stato": "attesa"})
    if not parti:
        parti = [{"titolo": "Tutto il lavoro", "compito": lav["richiesta"], "stato": "attesa"}]
    if str(dati.get("titolo", "")).strip() and lav["titolo"] == " ".join(lav["richiesta"].split())[:70]:
        lav["titolo"] = " ".join(str(dati["titolo"]).split())[:70]
    return parti


async def _esegui_parte(lav: dict, parte: dict, sola: bool) -> str:
    from . import ai_router

    if str(parte.get("risultato") or "").strip():  # finita prima di un riavvio del server: non si rifa'
        parte["stato"] = "fatto"
        return parte["risultato"]
    parte["stato"] = "in_corso"
    etichetta = "" if sola else f"{parte['titolo']}: "
    compito = asyncio.current_task()

    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "stato" and dato:
            _segna(lav, etichetta + str(dato).rstrip("…."))
        if not parte.get("pausa") and (fino := _fermo(lav)):  # limite finito a meta' di questa parte: si ferma, e si rifa' dopo
            parte["pausa"] = fino
            compito.cancel()

    ai_router._EVENTI.set(evento)  # vale solo dentro questo task
    ai_router._IN_LAVORO.set(True)
    crediti.TIPO.set("lavoro")  # i crediti di Claude qui vanno sotto «Lavori in sottofondo»
    contesto = "" if sola else f"Fa parte di un lavoro piu' grande: «{lav['richiesta'][:1500]}»\n\n"
    partenza = time.monotonic()
    try:
        # Se il tempo scade mentre il modello a pagamento sta scrivendo, quello che ha gia' letto e scritto si
        # paga lo stesso: l'interruzione arriva fino a provider_claude, che la addebita prima di lasciarla passare.
        esito = await asyncio.wait_for(ai_router.chat_completion(
            [], PROMPT_PARTE.format(contesto=contesto, compito=parte["compito"]),
            username=lav["username"], conv_id_corrente=lav["conv_id"],
        ), DURATA_PARTE)
        parte["risultato"] = str(esito.get("reply") or "")
        # Le azioni vere della parte: la risposta finale si controlla con queste (niente «ho mandato» inventato), e si
        # salvano col messaggio per le risposte dopo.
        parte["azioni"] = [a for a in esito.get("azioni") or [] if isinstance(a, str)][:40]
        parte["ricevute"] = list(esito.get("ricevute") or [])[:8]
        parte["stato"] = "fatto"
        parte.pop("pausa", None)
    except asyncio.CancelledError:
        if not parte.get("pausa"):
            raise
        compito.uncancel()
        parte["stato"] = "attesa"
        raise _Pausa(parte.pop("pausa")) from None
    except Exception as exc:  # noqa: BLE001 - una parte andata male non ferma le altre
        parte["stato"] = "fallito"
        if isinstance(exc, asyncio.TimeoutError) and time.monotonic() - partenza >= DURATA_PARTE - 1:
            parte["scaduta"] = True  # non un errore dei servizi: era troppo lunga (lo si dice chiaro, vedi _lavora)
            _segna(lav, f"{etichetta}non riuscita (tempo scaduto dopo {_tempo(DURATA_PARTE)})")
        else:
            _segna(lav, f"{etichetta}non riuscita ({str(exc)[:80]})")
        return ""
    if parte["risultato"].strip():
        with contextlib.suppress(Exception):  # se non si salva pazienza: al massimo dopo un riavvio si rifa'
            await asyncio.to_thread(_salva_parti, lav)
    return parte["risultato"]


def _tempo(secondi: float) -> str:
    """«25 minuti», «2 ore»: per dire in chat quanto poteva durare."""
    minuti = max(1, round(secondi / 60))
    if minuti % 60 == 0:
        return "1 ora" if minuti == 60 else f"{minuti // 60} ore"
    return "1 minuto" if minuti == 1 else f"{minuti} minuti"


def _a_meta(titolo: str, parti: list[dict], perche: str) -> tuple[str, str]:
    """Il messaggio per un lavoro che non arriva in fondo (tempo massimo superato, troppi riavvii): quello che
    era gia' pronto va in chat lo stesso, invece di essere buttato. Ritorna (testo, anteprima)."""
    parti = [p for p in parti if isinstance(p, dict)]
    pronte = [p for p in parti if str(p.get("risultato") or "").strip()]
    testa = f"⚠️ **Lavoro non finito: {titolo}**\n\n{perche}"
    if not pronte:
        return f"{testa} Non avevo ancora niente di pronto da lasciarti: se ti serve, chiedimelo di nuovo.", ""
    if len(parti) == 1:
        corpo = str(pronte[0]["risultato"]).strip()
        testo = f"{testa} Ti lascio la risposta che avevo pronta, senza l'ultimo controllo:\n\n{corpo}"
    else:
        corpo = "\n\n".join(f"### {p.get('titolo') or 'Parte'}\n{str(p['risultato']).strip()}" for p in pronte)
        mancanti = ", ".join(str(p.get("titolo") or "Parte") for p in parti if p not in pronte)
        if mancanti:
            quante = "1 parte" if len(pronte) == 1 else f"{len(pronte)} parti"
            testo = (f"{testa} Ti lascio quello che era già pronto ({quante} su {len(parti)}):\n\n{corpo}\n\n"
                     f"Restano da fare: {mancanti}. Se vuoi che le completi, chiedimelo di nuovo.")
        else:
            testo = f"{testa} Ti lascio le parti già pronte, non ancora unite in una risposta sola:\n\n{corpo}"
    return testo, " ".join(re.sub(r"[#*_`>|]+", " ", corpo).split())[:160]


SOLDI_TORNATI = "\n\nNon lo paghi: i soldi sono tornati nel tuo credito."


async def _chiudi_conto(username: str, pagato: dict, costo: float, nota: str) -> None:
    """Un lavoro fatto finire col credito: finito si paga; se no (nota: «errore» o «fermo») i soldi tornano."""
    try:
        if not nota:
            await credito.con(credito.paga, username, pagato["id"])
            return
        await asyncio.to_thread(credito.consumato, username, pagato["id"], costo)
        await credito.con(credito.rendi, username, pagato["id"], nota)
    except Exception as exc:  # noqa: BLE001 - restano da parte, e tornano da soli (credito.scaduti)
        print(f"[lavori] conto di {pagato.get('id')} non chiuso: {exc!r}", file=sys.stderr)


# ------------------------------------------------------------------ «Finiscilo adesso»

_FINENDO: set[str] = set()


def _prezzo(voce: dict) -> int:
    parti = voce.get("parti") or []
    mancano = sum(1 for p in parti if not str(p.get("risultato") or "").strip()) if parti else 1
    return credito.FINISCI_PARTE * mancano + (credito.FINISCI_UNIONE if len(parti) > 1 else 0)


def _in_pausa(username: str) -> dict[str, dict]:
    voci = preferenze.interni(APERTI).get("_voci") or {}
    return {lid: v for lid, v in voci.items() if isinstance(v, dict) and v.get("username") == username and v.get("pausa_fino") and not v.get("pagato")}


def da_finire(username: str) -> list[dict]:
    """I lavori fermi finche' riparte il limite, dal piu' recente: cosa manca e quanto costa finirli subito."""
    fuori = []
    for lid, v in sorted(_in_pausa(username).items(), key=lambda x: -float(x[1].get("inizio") or 0)):
        parti = v.get("parti") or []
        mancano = [str(p.get("titolo") or "Parte") for p in parti if not str(p.get("risultato") or "").strip()]
        fuori.append({"id": lid, "conv": v["conv_id"], "titolo": v.get("titolo") or "", "parti": len(parti), "mancano": mancano, "prezzo": _prezzo(v)})
    return fuori


async def finisci_adesso(username: str, lid: str) -> dict:
    """Riparte subito, col credito: {"ok", "saldo", "manca"}, e "error" se non e' per i soldi. Due tocchi pagano una volta sola."""
    voce = (await asyncio.to_thread(_in_pausa, username)).get(lid)
    aperta = await asyncio.to_thread(credito.per_continuare, username)
    if lid in _FINENDO or (username, lid) in _RIPRESI:  # dopo le attese: da qui a «add» non si infila nessuno
        return {"ok": True, "manca": 0}
    if not voce:
        return {"ok": False, "manca": 0, "error": "Questo lavoro è già ripartito, o non c'è più."}
    if not aperta:
        return {"ok": False, "manca": 0, "error": "Il limite è ripartito: il lavoro riprende da solo tra poco."}
    _FINENDO.add(lid)
    try:
        ripresa = _Ripresa(voce["richiesta"])
        ripresa.lid, ripresa.volta, ripresa.pausa, ripresa.detto = lid, int(voce.get("riprese") or 0), True, voce.get("detto") or ""
        ripresa.pagato = {"id": f"lavoro-{lid}", "c": _prezzo(voce), "costato": 0.0}
        messi = await credito.con(credito.metti_da_parte, username, ripresa.pagato["id"], "finisci", voce.get("titolo") or "Lavoro", ripresa.pagato["c"])
        if not messi["ok"]:
            return messi
        try:
            avvia(username, ripresa, voce["conv_id"], titolo=voce.get("titolo") or "")
        except ValueError as exc:
            await credito.con(credito.rendi, username, ripresa.pagato["id"], "errore")
            return {"ok": False, "manca": 0, "error": f"{str(exc)[:1].upper()}{str(exc)[1:]}."}
        with contextlib.suppress(Exception):  # se resta, all'ora segnata trova il lavoro gia' ripartito
            await asyncio.to_thread(_togli_ripresa, username, lid)
        return messi
    finally:
        _FINENDO.discard(lid)


def _togli_ripresa(username: str, lid: str) -> None:
    for p in promemoria.elenca(username, anche_di_jack=True):
        ripresa = da_riprendere(promemoria.da_eseguire(p))
        if ripresa and ripresa[1].lid == lid:
            promemoria.elimina(username, p["id"])


def ferma_per_prova(username: str, fino: float) -> None:
    """Chi amministra Jack fa finta di aver finito il limite (credito.imposta_limite_finto): i suoi lavori si fermano come farebbero a un cliente."""
    for lav in _LAVORI.values():
        if lav["username"] == username and lav["stato"] == "in_corso" and not lav.get("pagato"):
            lav["pausa_finta"] = fino


async def _consegna_interrotto(username: str, conv_id: str, lid: str, titolo: str) -> None:
    """Un lavoro interrotto troppe volte dai riavvii del server non riparte piu': in chat arriva quello che era
    gia' pronto (o si dice che non c'era niente), e dal database esce."""
    salvato: dict = {}
    with contextlib.suppress(Exception):
        salvato = await asyncio.to_thread(_prendi_salvato, lid, username) or {}
    titolo = " ".join(str(salvato.get("titolo") or titolo).split())[:70]
    testo, _ = _a_meta(titolo, list(salvato.get("parti") or []),
                       "Jack si è riavviato più volte mentre ci lavoravo, quindi non lo faccio ripartire ancora.")
    print(f"[lavori] {lid or '?'} interrotto troppe volte: non riparte", file=sys.stderr)
    if salvato.get("pagato"):
        testo += SOLDI_TORNATI
        await _chiudi_conto(username, salvato["pagato"], float(salvato["pagato"].get("costato") or 0), "errore")
    with contextlib.suppress(Exception):
        await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant", testo)
    with contextlib.suppress(Exception):
        await asyncio.to_thread(push.manda, username, "Jack", f"Lavoro non finito: {titolo}"[:120], "/chat")


async def _esegui(lav: dict) -> None:
    from . import ai_router

    # Il task nasce dentro la richiesta di chat che l'ha avviato e ne copia il contesto: senza
    # questo, il piano e la sintesi del lavoro comparirebbero «in diretta» in quella chat.
    ai_router._EVENTI.set(None)
    ai_router._SOLO_VELOCE.set(False)
    crediti.TIPO.set("lavoro")  # anche piano, sintesi e controllo vanno sotto «Lavori in sottofondo»
    inizio = time.monotonic()
    try:
        with contextlib.suppress(Exception):
            salvato = await asyncio.to_thread(_segna_aperto, lav)
            if salvato:
                _riparti_da(lav, salvato)
        estranei.DETTO.set(lav.get("detto") or "")
        with contextlib.suppress(Exception):
            # A chi togliere i crediti di quello che il lavoro spende da se' (piano, sintesi, controllo): si rilegge
            # qui, perche' un lavoro che riparte da solo dopo un riavvio nasce fuori da ogni chat.
            if lav.get("pagato"):  # col suo prezzo: non tocca il piano, e quello che costa in piu' non lo paga l'utente
                gia = float(lav["pagato"].get("costato") or 0)
                lav["conto"] = crediti.a_carico_del_prezzo(lav["username"], max(0.0, credito.tetto_di(lav["pagato"]["c"]) - gia))
            else:
                await crediti.inizia(lav["username"])
        await asyncio.wait_for(_lavora(lav), DURATA_MASSIMA)
        lav["stato"] = "fatto"
        titolo_push = f"Ho finito: {lav['titolo']}"
    except asyncio.CancelledError:
        if lav["stato"] == "in_corso":  # spegnimento del server, non uno «Ferma»
            lav["stato"] = "interrotto"
        raise
    except _Pausa as pausa:
        try:
            await _metti_in_pausa(lav, pausa.riparte)
            lav["stato"] = "pausa"
            return
        except Exception as exc:  # noqa: BLE001 - il database non risponde: non si puo' promettere che riprende
            lav["stato"] = "fallito"
            titolo_push = f"Non sono riuscito a finire: {lav['titolo']}"
            print(f"[lavori] {lav['id']} non messo in pausa: {exc!r}", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        lav["stato"] = "fallito"
        extra = None
        if isinstance(exc, asyncio.TimeoutError) and time.monotonic() - inizio >= DURATA_MASSIMA - 1:
            # Tempo massimo superato. Prima finiva come un errore qualsiasi («Non sono riuscito a finire…: .») e
            # le parti gia' pronte si perdevano: ora vanno in chat, con scritto chiaro che cosa e' successo.
            _segna(lav, "Tempo massimo superato: lascio quello che è pronto")
            for parte in lav["parti"]:
                if parte["stato"] in ("in_corso", "attesa"):
                    parte["stato"] = "fallito"  # fermate dal tempo: nell'elenco non restano «in corso»
            testo, lav["anteprima"] = _a_meta(lav["titolo"], lav["parti"], "Ha superato il tempo massimo per un lavoro "
                                              f"in sottofondo ({_tempo(DURATA_MASSIMA)}), quindi l'ho fermato.")
            extra = {"passi": list(lav["passi"])}
            titolo_push = f"Lavoro non finito: {lav['titolo']}"
        else:
            _segna(lav, f"Non riuscito: {str(exc)[:100]}")
            testo = f"Non sono riuscito a finire il lavoro «{lav['titolo']}»: {exc}. Se vuoi riprovo."
            titolo_push = f"Non sono riuscito a finire: {lav['titolo']}"
        if lav.get("pagato"):
            testo += SOLDI_TORNATI
        with contextlib.suppress(Exception):
            await asyncio.to_thread(storage.salva_messaggio, lav["conv_id"], "assistant", testo, None, extra)
    finally:
        lav.setdefault("finito", _adesso())
        print(f"[lavori] {lav['id']} {lav['stato']} in {int(time.monotonic() - inizio)}s", file=sys.stderr)
        if lav["stato"] not in ("interrotto", "pausa"):  # finito, fallito o fermato: non va ripreso
            for parte in lav["parti"]:
                parte.pop("risultato", None)  # gia' in chat (o buttato con «Ferma»): in memoria non serve piu'
            if lav.get("pagato"):
                await _chiudi_conto(lav["username"], lav["pagato"], _costato(lav), "fermo" if lav["stato"] == "fermato" else
                                    "" if lav["stato"] == "fatto" and not lav.get("incompleto") else "errore")
            with contextlib.suppress(Exception):
                await asyncio.to_thread(_togli_aperti, [lav["id"]])
    with contextlib.suppress(Exception):
        await asyncio.to_thread(push.manda, lav["username"], "Jack", titolo_push[:120], "/chat")


async def _metti_in_pausa(lav: dict, riparte: float) -> None:
    """Le parti pronte restano nel database, e un promemoria lo fa ripartire quando riparte il limite. La pausa non e' un riavvio: non
    conta tra le riprese (MAX_RIPRESE)."""
    _segna(lav, f"In pausa: riprende da solo {crediti.quando(riparte)}")
    await asyncio.to_thread(promemoria.crea_di_jack, lav["username"], _testo_ripresa(lav["conv_id"], lav["id"], int(lav.get("riprese") or 0),
                                                                                    lav["richiesta"], "pausa"), riparte + random.uniform(5, 120))

    def fai(d: dict) -> None:
        voci = dict(d.get("_voci") or {})
        voci[lav["id"]] = {**_voce(lav), "in_attesa": True, "pausa_fino": riparte}
        d["_voci"] = voci
    with contextlib.suppress(Exception):  # se non si salva, riprende dalla richiesta invece che dalle parti pronte
        await asyncio.to_thread(preferenze.aggiorna_interni, APERTI, fai)
    subito = ""
    with contextlib.suppress(Exception):
        if await asyncio.to_thread(credito.per_continuare, lav["username"]):
            subito = " Se ti serve prima, puoi farmelo finire adesso col tuo credito: lo trovi qui sotto, col prezzo."
    with contextlib.suppress(Exception):
        await asyncio.to_thread(storage.salva_messaggio, lav["conv_id"], "assistant",
                                f"⏸ **Lavoro in pausa: {lav['titolo']}**\n\nHai raggiunto il limite del piano: riprendo da solo {crediti.quando(riparte)}, da dove sono arrivato.{subito}")
        diretta.cambiata(lav["username"], lav["conv_id"])


async def _lavora(lav: dict) -> None:
    if lav["parti"]:
        # Ripartito dopo un riavvio del server: il piano e' quello di prima e le parti gia' finite non si rifanno.
        parti = lav["parti"]
        pronte = sum(1 for p in parti if p["stato"] == "fatto")
        _segna(lav, "Riprendo da dove ero: la risposta era già pronta, la ricontrollo" if len(parti) == 1 else
               f"Riprendo da dove ero: 1 parte su {len(parti)} era già pronta" if pronte == 1 else
               f"Riprendo da dove ero: {pronte} parti su {len(parti)} erano già pronte")
    else:
        parti = await _organizza(lav)
        lav["parti"] = parti
        if len(parti) > 1:
            _segna(lav, f"Divido il lavoro in {len(parti)} parti e le faccio insieme")
    sola = len(parti) == 1
    if fino := _fermo(lav):
        raise _Pausa(fino)
    risultati = await asyncio.gather(*(_esegui_parte(lav, p, sola) for p in parti), return_exceptions=True)
    for andata in risultati:
        if isinstance(andata, BaseException) and not isinstance(andata, _Pausa):
            raise andata
    if pause := [a.riparte for a in risultati if isinstance(a, _Pausa)]:
        raise _Pausa(max(pause))
    if not any(r.strip() for r in risultati):
        if any(p.get("scaduta") for p in parti):
            # Non «i servizi AI potrebbero essere occupati»: hanno lavorato, ma il tempo non e' bastato.
            raise RuntimeError(f"dopo {_tempo(DURATA_PARTE)} non ero ancora arrivato in fondo (è molto lungo: "
                               "diviso in richieste più piccole viene meglio)")
        raise RuntimeError("nessuna parte è riuscita (i servizi AI potrebbero essere occupati)")

    if sola:
        risposta = risultati[0]
    else:
        _segna(lav, "Metto insieme i risultati")
        blocchi = "\n\n".join(
            f"### {p['titolo']}\n{r.strip()[:MAX_PER_SINTESI] or '(questa parte non e riuscita)'}" for p, r in zip(parti, risultati)
        )
        try:
            risposta = await asyncio.wait_for(_testo([{"role": "user", "content": PROMPT_SINTESI.format(
                richiesta=lav["richiesta"][:2000], risultati=blocchi)}]), TEMPO_SINTESI)
        except Exception:  # noqa: BLE001 - meglio i risultati grezzi che niente
            risposta = ""
        risposta = risposta or blocchi

    _segna(lav, "Ricontrollo la risposta")
    with contextlib.suppress(Exception):
        controllo = await asyncio.wait_for(_testo([{"role": "user", "content": PROMPT_VERIFICA.format(
            richiesta=lav["richiesta"][:2000], risposta=risposta[:14000])}]), TEMPO_VERIFICA)
        if controllo and controllo.strip().upper().rstrip(".!") != "OK" and len(controllo) > len(risposta) * 0.6:
            risposta = controllo

    from . import ai_router

    azioni = [a for p in parti for a in p.get("azioni") or []]
    # Ogni parte e' gia' stata controllata da chi l'ha scritta, che aveva davanti le mail e le chat lette: quelle frasi restano.
    risposta = ai_router.onesta_fuori_chat(risposta, lav["richiesta"], azioni, risultati, letti_sicuri=True)
    secondi = int(_adesso() - lav["inizio"])
    durata = f"{secondi} secondi" if secondi < 60 else f"{secondi // 60} min"
    testo = f"✅ **Lavoro finito: {lav['titolo']}** · fatto in sottofondo in {durata}\n\n{risposta.strip()}"
    lav["incompleto"] = not all(r.strip() for r in risultati)
    if lav["incompleto"] and lav.get("pagato"):  # una delle parti pagate non e' riuscita: quello che c'e' lo tiene, ma non lo paga
        testo += SOLDI_TORNATI
    lav["anteprima"] = " ".join(re.sub(r"[#*_`>|]+", " ", risposta).split())[:160]
    extra = {"passi": list(lav["passi"]), "azioni": azioni}
    ricevute = [r for p in parti for r in p.get("ricevute") or []][:8]
    if ricevute:
        extra["ricevute"] = ricevute
    await asyncio.to_thread(storage.salva_messaggio, lav["conv_id"], "assistant", testo, None, extra)
