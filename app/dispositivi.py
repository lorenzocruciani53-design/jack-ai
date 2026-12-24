"""Dispositivi collegati a un account e ore di utilizzo.

Ogni accesso ha un suo identificativo dentro il cookie di sessione: togliendo un
dispositivo dall'elenco, quel cookie smette di valere. Tutto sta nella riga delle
preferenze dell'utente (chiavi che iniziano per "_"), senza nuove tabelle.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from . import config, preferenze, promemoria

_DURATA_CACHE = 60  # secondi: il controllo "e' stato tolto?" non legge il database a ogni richiesta
_MAX_IN_MEMORIA = 20000  # utenti ricordati da revocato e chiusa: oltre si riparte (si rilegge al bisogno)
_revocati: dict[str, tuple[float, set]] = {}


def nuovo_id() -> str:
    return secrets.token_hex(8)


# --- nomi degli account eliminati: mai piu' riusati ------------------------------------------------------------------
# Un account eliminato lascia cookie validi sui suoi altri dispositivi (fino a un anno) e gettoni di Alexa: se il nome
# tornasse libero, chi si iscrive dopo e lo riceve si troverebbe quelle sessioni nel suo account. Si tiene solo
# un'impronta del nome (non il nome), in una riga interna comune.
_ELIMINATI = "_nomi_eliminati"
_eliminati: list = [0.0, set()]  # [scadenza della cache, impronte]


def _impronta_nome(username: str) -> str:
    chiave = (config.SECRET_KEY or "jack").encode()
    return hmac.new(chiave, str(username or "").strip().lower().encode(), hashlib.sha256).hexdigest()[:32]


def _impronte_eliminati() -> set:
    if time.monotonic() > _eliminati[0]:
        try:
            salvati = preferenze.interni(_ELIMINATI)  # solo le chiavi con "_" davanti si rileggono
            _eliminati[1] = set(salvati.get("_impronte") or []) | _eliminati[1]
        except Exception:  # noqa: BLE001 - database irraggiungibile: vale l'ultima risposta nota
            if not _eliminati[0]:
                raise  # mai letti da quando il server e' acceso (vedi revocato)
            return _eliminati[1]
        _eliminati[0] = time.monotonic() + 300
    return _eliminati[1]


def nome_eliminato(username: str) -> bool:
    """Il nome era di un account eliminato? Allora nessuna sessione vale e nessuno lo riceve piu'."""
    return bool(username) and _impronta_nome(username) in _impronte_eliminati()


def segna_eliminato(username: str) -> None:
    impronta = _impronta_nome(username)

    def metti(d: dict) -> None:
        elenco = d.setdefault("_impronte", [])
        if impronta not in elenco:
            elenco.append(impronta)

    preferenze.aggiorna_interni(_ELIMINATI, metti)
    _eliminati[1].add(impronta)
    with _serratura_sospeso:  # niente battiti rimasti da salvare: ricreerebbero la riga di un account che non c'e' piu'
        _IN_SOSPESO.pop(username, None)


def nome_da_user_agent(ua: str) -> str:
    """Un nome comprensibile: "Chrome su Windows", "App Jack su telefono Android"."""
    ua = ua or ""
    if "Android" in ua:
        sistema = "telefono Android"
    elif "iPhone" in ua or "iPad" in ua:
        sistema = "iPhone o iPad"
    elif "Windows" in ua:
        sistema = "Windows"
    elif "Mac OS" in ua:
        sistema = "Mac"
    else:
        sistema = "Linux" if "Linux" in ua else "un dispositivo sconosciuto"
    if "; wv)" in ua:
        programma = "App Jack"
    elif "Edg" in ua:
        programma = "Edge"
    elif "Firefox" in ua:
        programma = "Firefox"
    elif "Chrome" in ua or "CriOS" in ua:
        programma = "Chrome"
    elif "Safari" in ua:
        programma = "Safari"
    else:
        programma = "Browser"
    return f"{programma} su {sistema}"


def _adesso() -> datetime:
    return datetime.now(promemoria.FUSO)


def revocato(username: str, sid: str) -> bool:
    """Quel dispositivo e' stato scollegato? Col database irraggiungibile vale l'ultima risposta nota: chi e' dentro resta
    dentro. Se di questo account non si sa ancora niente (server appena ripartito) l'errore arriva a chi chiama: si chiede
    di riprovare, non si fa entrare chi forse era gia' fuori. Lo stesso in chiusa, nome_eliminato e users.bloccato_da_poco."""
    scadenza, elenco = _revocati.get(username, (0, None))
    if time.monotonic() > scadenza:
        try:
            elenco = set(preferenze.interni(username).get("_revocati") or [])
        except Exception:
            if elenco is None:
                raise
            return sid in elenco
        if len(_revocati) > _MAX_IN_MEMORIA:  # una voce per ogni utente mai visto: la memoria non cresce all'infinito
            _revocati.clear()
        _revocati[username] = (time.monotonic() + _DURATA_CACHE, elenco)
    return sid in elenco


_chiuse: dict[str, tuple[float, float, str]] = {}  # utente -> (scadenza della cache, chiuse fino a, sessione salva)


def chiusa(username: str, firmata: float, sid: str | None = None) -> bool:
    """La sessione firmata a quell'ora e' stata chiusa da `chiudi_tutte` (password cambiata, sospensione)?"""
    scadenza, fino, salva = _chiuse.get(username, (0, None, ""))
    if time.monotonic() > scadenza:
        try:
            d = preferenze.interni(username)
            fino, salva = float(d.get("_sessioni_chiuse_fino") or 0), str(d.get("_sessione_salva") or "")
        except Exception:  # noqa: BLE001 - database irraggiungibile: come in revocato
            if fino is None:
                raise
            return firmata <= fino and not (sid and sid == salva)
        if len(_chiuse) > _MAX_IN_MEMORIA:
            _chiuse.clear()
        _chiuse[username] = (time.monotonic() + _DURATA_CACHE, fino, salva)
    return firmata <= fino and not (sid and sid == salva)


def accesso_chiuso(d: dict, sessione: dict) -> bool:
    """revocato e chiusa insieme, letti da una riga gia' in mano (d): per chi scrive qualcosa a nome di un accesso, dentro la
    stessa scrittura. Le due di sopra ricordano la risposta per un minuto: qui serve quella di adesso."""
    sid = sessione.get("s") or ""
    return bool(sid and sid in (d.get("_revocati") or [])) or (
        float(sessione.get("t") or 0) <= float(d.get("_sessioni_chiuse_fino") or 0) and not (sid and sid == d.get("_sessione_salva")))


def controlli_in_memoria(username: str, con_sid: bool, margine: float = 0.0) -> bool:
    """nome_eliminato, revocato e chiusa risponderebbero senza leggere il database (anche tra `margine` secondi)?"""
    entro = time.monotonic() + margine
    return (entro <= _eliminati[0] and entro <= _chiuse.get(username, (0.0,))[0]
            and (not con_sid or entro <= _revocati.get(username, (0.0,))[0]))


def chiudi_tutte(username: str, tranne: str | None = None, era: str | None = None) -> int:
    """Chiude ogni sessione aperta fino a adesso, anche di dispositivi mai segnati nell'elenco. Resta solo `tranne`: il
    dispositivo da cui si e' appena cambiata la password, con l'identificativo che ha da adesso in poi. `era` e' quello che
    aveva prima, e non vale piu' nemmeno lui: chi ha copiato il suo cookie ha lo stesso identificativo, e restava dentro.
    La sua voce nell'elenco passa al nuovo. Ritorna quanti altri dispositivi c'erano."""
    from . import push
    adesso = time.time()
    altri: list[int] = []
    try:  # le iscrizioni alle notifiche di prima, mai legate a un accesso: si spengono anche loro
        notifiche = [s["endpoint"] for s in push.tutte(username)]
    except Exception as exc:  # noqa: BLE001 - chiudere gli accessi viene prima
        print(f"[dispositivi] iscrizioni alle notifiche non lette: {type(exc).__name__}", flush=True)
        notifiche = []

    def suo(voci: dict) -> dict:
        voce = voci.get(era) or voci.get(tranne) if tranne else None
        return {tranne: voce} if voce else {}

    def metti(d: dict) -> None:
        voci = d.get("_dispositivi") or {}
        altri.append(sum(k not in (tranne, era) for k in voci))
        # Anche per nome, oltre che per l'ora: un cookie rinnovato proprio in questo istante avrebbe l'ora di dopo.
        via = [k for k in dict.fromkeys([*voci, era]) if k and k != tranne]
        d["_revocati"] = ([x for x in d.get("_revocati") or [] if x not in via] + via)[-100:]
        d.update({"_sessioni_chiuse_fino": adesso, "_sessione_salva": tranne or "", "_dispositivi": suo(voci)})
        # Anche quelle di questo dispositivo: chi ha copiato il suo cookie poteva aver acceso le proprie con lo stesso
        # accesso. La pagina che ha chiuso gli altri le riaccende da sola col suo accesso nuovo (static/avvisi.js).
        push.scollega(d, None, notifiche)

    preferenze.aggiorna_interni(username, metti)
    _chiuse.pop(username, None)
    _revocati.pop(username, None)
    with _serratura_sospeso:  # i battiti non ancora salvati dei dispositivi chiusi non li rimettono nell'elenco
        voce = _IN_SOSPESO.get(username)
        if voce:
            voce["dispositivi"] = suo(voce["dispositivi"])
    if notifiche:
        push.togli_spente(username)
    return altri[-1]


# Il «battito» dell'app aperta arriva una volta al minuto da ogni dispositivo. Prima ogni battito riscriveva la riga
# dell'utente nel database (due viaggi): con qualche centinaio di app aperte erano gia' piu' scritture di quante il
# server ne regge. Ora si conta in memoria e si salva la prima volta che un dispositivo si fa vivo (cosi' compare
# subito nell'elenco) e poi ogni SALVA_OGNI secondi; allo spegnimento del server si salva quello che resta.
# Chi chiude l'app lascia in memoria gli ultimi minuti contati: li salva, poco dopo, il battito di qualcun altro
# (_salva_i_fermi), cosi' non restano appesi fino allo spegnimento.
SALVA_OGNI = 600
FERMO_DOPO = 180  # secondi senza battiti (ne arriva uno al minuto): l'app e' stata chiusa o messa da parte
_GIRO_OGNI = 60   # ogni quanto, al piu', un battito guarda se qualcuno ha lasciato minuti non ancora salvati
_serratura_sospeso = threading.Lock()
# utente -> {"salvato": quando (orologio monotono), "visto": l'ultimo battito (orologio monotono), "noti": dispositivi
# gia' salvati, "dispositivi": {sid: (user agent, ultimo)}, "uso": {giorno: secondi}}
_IN_SOSPESO: dict[str, dict] = {}
_prossimo_giro = [0.0]


def _voce_nuova() -> dict:
    return {"salvato": None, "visto": time.monotonic(), "noti": set(), "dispositivi": {}, "uso": {}}


def segna(username: str, sid: str, user_agent: str, secondi: int = 0) -> None:
    """Il dispositivo si e' fatto vivo; `secondi` = tempo in cui Jack e' stato usato."""
    adesso = _adesso()
    da_salvare = uso = None
    with _serratura_sospeso:
        if len(_IN_SOSPESO) > 20000:  # la memoria non cresce all'infinito: via chi non ha niente da salvare
            for nome in [n for n, v in _IN_SOSPESO.items() if not v["dispositivi"] and not v["uso"]]:
                del _IN_SOSPESO[nome]
        voce = _IN_SOSPESO.setdefault(username, _voce_nuova())
        voce["visto"] = time.monotonic()
        voce["dispositivi"][sid] = (user_agent, adesso.isoformat())
        if secondi > 0:
            giorno = adesso.date().isoformat()
            voce["uso"][giorno] = voce["uso"].get(giorno, 0) + secondi
        if not (sid in voce["noti"] and voce["salvato"] is not None
                and time.monotonic() - voce["salvato"] < SALVA_OGNI):
            da_salvare, uso = voce["dispositivi"], voce["uso"]
            voce.update(dispositivi={}, uso={}, salvato=time.monotonic())
            voce["noti"].update(da_salvare)
    if da_salvare is not None:
        try:
            _salva_battiti(username, da_salvare, uso)
        except Exception:
            _rimetti(username, da_salvare, uso)  # non salvato: si riprova al prossimo battito
            raise
    _salva_i_fermi()


def _rimetti(username: str, dispositivi: dict, uso: dict) -> None:
    with _serratura_sospeso:
        voce = _IN_SOSPESO.setdefault(username, _voce_nuova())
        voce["salvato"] = None
        voce["dispositivi"] = {**dispositivi, **voce["dispositivi"]}
        for giorno, secondi in uso.items():
            voce["uso"][giorno] = voce["uso"].get(giorno, 0) + secondi


def _salva_i_fermi(massimo: int = 10) -> int:
    """Chi ha chiuso l'app ha in memoria gli ultimi minuti contati, e nessun suo battito li salverebbe piu': li
    salva il battito di un altro. Al piu' un controllo al minuto e pochi utenti per volta (se ne restano, il
    prossimo battito continua); al primo errore ci si ferma, cosi' un database che non risponde non tiene occupato
    un thread dopo l'altro. Chi non si fa vivo da un pezzo e non ha niente da salvare esce dalla memoria.
    Non solleva mai: e' un lavoro per altri utenti, non deve far fallire il battito di chi lo fa. Ritorna quanti."""
    adesso = time.monotonic()
    da_fare: list[tuple[str, dict, dict]] = []
    with _serratura_sospeso:
        if adesso < _prossimo_giro[0]:
            return 0
        _prossimo_giro[0] = adesso + _GIRO_OGNI
        for nome, voce in list(_IN_SOSPESO.items()):
            if adesso - voce["visto"] < FERMO_DOPO:
                continue
            if voce["dispositivi"] or voce["uso"]:
                if len(da_fare) >= massimo:
                    _prossimo_giro[0] = adesso + 5  # ne restano: continua il prossimo battito, senza aspettare
                    continue
                da_fare.append((nome, voce["dispositivi"], voce["uso"]))
                voce.update(dispositivi={}, uso={}, salvato=adesso)
            elif adesso - voce["visto"] >= SALVA_OGNI:
                del _IN_SOSPESO[nome]
    fatti = 0
    for n, (nome, visti, uso) in enumerate(da_fare):
        try:
            _salva_battiti(nome, visti, uso)
            fatti += 1
        except Exception as exc:  # noqa: BLE001 - si riprova al prossimo giro
            print(f"[dispositivi] battiti di {nome} non salvati, riprovo: {exc!r}", flush=True)
            for nome_dopo, visti_dopo, uso_dopo in da_fare[n:]:
                _rimetti(nome_dopo, visti_dopo, uso_dopo)
            with _serratura_sospeso:  # in fondo alla fila: se e' solo lui a non salvarsi, non blocca gli altri
                voce = _IN_SOSPESO.pop(nome, None)
                if voce is not None:
                    _IN_SOSPESO[nome] = voce
            break
    return fatti


def _secondi_di(quando: str) -> float:
    """L'ora di un battito (testo ISO) nei secondi di time.time(); 0 se non si legge."""
    try:
        return datetime.fromisoformat(quando).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _salva_battiti(username: str, visti: dict, uso_nuovo: dict) -> None:
    """Una sola scrittura per tutti i battiti raccolti: dispositivi visti e secondi di utilizzo."""
    if not visti and not uso_nuovo:
        return
    if nome_eliminato(username):  # account eliminato intanto: la scrittura ricreerebbe la sua riga
        return

    def aggiorna(dati: dict) -> None:
        dispositivi = dati.get("_dispositivi") or {}
        revocati = set(dati.get("_revocati") or [])
        chiuse_fino, salva = float(dati.get("_sessioni_chiuse_fino") or 0), str(dati.get("_sessione_salva") or "")
        for sid, (user_agent, ultimo) in visti.items():
            if sid in revocati:  # scollegato nel frattempo: non torna nell'elenco
                continue
            if sid != salva and 0 < _secondi_di(ultimo) <= chiuse_fino:
                continue  # battito di una sessione chiusa dopo (password cambiata, «esci ovunque»): idem
            voce = dispositivi.get(sid) or {"primo": ultimo}
            voce.update(nome=nome_da_user_agent(user_agent), ultimo=ultimo)
            dispositivi[sid] = voce
        dati["_dispositivi"] = dict(sorted(dispositivi.items(), key=lambda x: x[1]["ultimo"], reverse=True)[:20])
        if uso_nuovo:
            uso = dati.get("_uso") or {}
            for giorno, secondi in uso_nuovo.items():
                uso[giorno] = uso.get(giorno, 0) + secondi
            dati["_uso"] = dict(sorted(uso.items())[-90:])

    preferenze.aggiorna_interni(username, aggiorna)


def salva_in_sospeso(tempo_massimo: float = 8.0) -> int:
    """Allo spegnimento del server: salva i battiti ancora in memoria (finche' c'e' tempo). Ritorna quanti utenti.
    Piu' utenti insieme (ognuno ha la sua serratura): uno alla volta, in 8 secondi se ne salvavano una ventina."""
    scadenza = time.monotonic() + tempo_massimo
    with _serratura_sospeso:
        nomi = [n for n, v in _IN_SOSPESO.items() if v["dispositivi"] or v["uso"]]
    if not nomi:
        return 0

    def uno(nome: str) -> int:
        if time.monotonic() > scadenza:
            return 0
        with _serratura_sospeso:
            voce = _IN_SOSPESO.get(nome)
            if not voce or not (voce["dispositivi"] or voce["uso"]):
                return 0
            da_salvare, uso = voce["dispositivi"], voce["uso"]
            voce.update(dispositivi={}, uso={}, salvato=time.monotonic())
        try:
            _salva_battiti(nome, da_salvare, uso)
            return 1
        except Exception as exc:  # noqa: BLE001 - si perde qualche minuto di statistica, niente di piu'
            _rimetti(nome, da_salvare, uso)
            print(f"[dispositivi] battiti di {nome} non salvati: {exc!r}", flush=True)
            return 0

    with ThreadPoolExecutor(max_workers=min(8, len(nomi))) as gruppo:
        return sum(gruppo.map(uno, nomi))


def _in_sospeso_di(username: str) -> tuple[dict, dict]:
    """(dispositivi, uso) contati in memoria e non ancora salvati: chi guarda l'elenco o le ore li vede lo stesso."""
    with _serratura_sospeso:
        voce = _IN_SOSPESO.get(username)
        return (dict(voce["dispositivi"]), dict(voce["uso"])) if voce else ({}, {})


def rimuovi(username: str, sid: str) -> None:
    from . import push
    accese: list[bool] = []

    def aggiorna(dati: dict) -> None:
        (dati.get("_dispositivi") or {}).pop(sid, None)
        dati["_revocati"] = ([x for x in dati.get("_revocati") or [] if x != sid] + [sid])[-100:]
        accese.append(push.qui(dati, sid))
        push.scollega(dati, sid)  # e le sue notifiche

    preferenze.aggiorna_interni(username, aggiorna)
    _revocati.pop(username, None)
    with _serratura_sospeso:
        voce = _IN_SOSPESO.get(username)
        if voce:
            voce["dispositivi"].pop(sid, None)
    if any(accese):
        push.togli_spente(username)


def elenco(username: str, corrente: str | None) -> list[dict]:
    dispositivi = dict(preferenze.interni(username).get("_dispositivi") or {})
    for sid, (_, ultimo) in _in_sospeso_di(username)[0].items():  # battiti non ancora salvati: l'ora piu' recente
        if sid in dispositivi:
            dispositivi[sid] = {**dispositivi[sid], "ultimo": ultimo}
    voci = [{"id": sid, "nome": v.get("nome", ""), "ultimo": v.get("ultimo", ""), "questo": sid == corrente}
            for sid, v in dispositivi.items()]
    return sorted(voci, key=lambda v: (v["questo"], v["ultimo"]), reverse=True)


def utilizzo(username: str, attivita: dict | None = None) -> dict:
    """Secondi di utilizzo: oggi, ultimi 7 e 30 giorni, e ogni giorno degli ultimi 30.
    attivita (facoltativa): {data: {"messaggi": n, "chat": [titoli]}} da unire ai giorni."""
    uso = dict(preferenze.interni(username).get("_uso") or {})
    for giorno, secondi in _in_sospeso_di(username)[1].items():  # i minuti contati in memoria e non ancora salvati
        uso[giorno] = uso.get(giorno, 0) + secondi
    attivita = attivita or {}
    oggi = _adesso().date()
    giorni = [(oggi - timedelta(days=i)).isoformat() for i in range(30)]
    return {
        "oggi": uso.get(giorni[0], 0),
        "settimana": sum(uso.get(g, 0) for g in giorni[:7]),
        "mese": sum(uso.get(g, 0) for g in giorni),
        "giorni": [{"data": g, "secondi": uso.get(g, 0), "messaggi": (attivita.get(g) or {}).get("messaggi", 0),
                    "chat": (attivita.get(g) or {}).get("chat", [])} for g in reversed(giorni)],
    }
