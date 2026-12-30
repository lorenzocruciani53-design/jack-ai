"""Jack Team: un gruppo di lavoro (soci di un'attivita', o un titolare con i suoi dipendenti) che condivide
moduli del mestiere, chat, Tavoli e un monte crediti, con un solo pagamento.

Il record del Team sta nell'archivio dei file (tabella media), intestato a «team:<id>» e non a
una persona: se chi l'ha creato cancella l'account, il Team non sparisce con lui. Ogni persona ricorda in quale
Team e' nelle sue preferenze interne («_team»).

Tre tipi:
- «soci»: tutti uguali (ruolo «socio»); le decisioni dei Tavoli si votano. Puo' esserci un «pagante» (per esempio
  il commercialista) che vede solo pagamento e dati dell'azienda.
- «azienda»: un «titolare», eventuali «amministratori» che gestiscono come lui (tranne pagamento e permessi), e i
  «dipendenti», che in ogni modulo hanno il livello scritto nel catalogo (gestisce | usa | niente), cambiabile dal
  titolare persona per persona.
- «misto» (soci con dipendenti, 26/12/2026): i soci sono tutti alla pari e votano come in «soci», e insieme fanno quello che in
  «azienda» fa il titolare (ruoli e permessi). Amministratori e dipendenti come in «azienda»: non votano e non vedono i consigli.
Chi ha gia' un Team ci passa senza rifarlo (cambia_tipo).

Le tre regole (dal progetto):
1. Jack ha esattamente i permessi del suo padrone: mai uno di piu'.
2. Dove leggono piu' persone (chat, Tavoli) vale il permesso piu' basso tra i presenti (livello_minimo).
3. Jack non fa da spia: nessuno legge le chat private degli altri, e del lavoro dei dipendenti si mostra solo
   il totale del Team (Statuto dei lavoratori, art. 4).

Ingresso e uscita (20/12, da rivedere con Lorenzo): niente link d'invito, che si possono girare alla persona
sbagliata. Chi gestisce invita un indirizzo email con un ruolo; entra solo chi ha un account Jack con quell'email
confermata, dalla pagina del Team (Accetta / No, grazie). Chi gestisce toglie le persone, e ognuno puo' uscire.
Tra soci nessuno toglie chi ha creato il Team ne' chi lo paga (_protetto_tra_soci). Se chi decide elimina l'account
prende il suo posto solo un amministratore, mai un dipendente ne' il «pagante» (nomina_capo_se_manca): senza
amministratori il Team resta «senza capo», ognuno coi permessi che aveva, finche' non interviene l'assistenza.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone

from . import argini, email_limiti, media, preferenze, team_catalogo, team_mestieri, users
from .lingue import di as lingua_di
from .lingue import tr

TIPI = ("soci", "azienda", "misto")
RUOLI = {"soci": ("socio", "pagante"), "azienda": ("titolare", "amministratore", "dipendente"),
         "misto": ("socio", "amministratore", "dipendente", "pagante")}
NOMI_TIPI = {"soci": "soci", "azienda": "azienda", "misto": "soci con dipendenti"}
PASSAGGI = {"soci": ("misto",), "azienda": ("misto",), "misto": ("soci", "azienda")}  # da che tipo a quale (cambia_tipo)
NOMI_RUOLI = {"socio": "Socio", "pagante": "Si occupa del pagamento", "titolare": "Titolare",
              "amministratore": "Amministratore", "dipendente": "Dipendente"}
LIVELLI = ("niente", "usa", "gestisce")  # in ordine: il minimo e' il primo
MAX_MEMBRI = 50
MAX_REGISTRO = 1000
MAX_MEMORIA = 200
REGIMI = ("ordinario", "forfettario")

_serrature: dict[str, threading.Lock] = {}
_serratura_generale = threading.Lock()
_cache: dict[str, tuple[float, dict]] = {}
_DURATA_CACHE = 60.0  # un solo processo scrive (render.yaml): la cache si aggiorna a ogni scrittura


def _adesso() -> datetime:
    return datetime.now(timezone.utc)


def serratura(tid: str) -> threading.Lock:
    with _serratura_generale:
        return _serrature.setdefault(tid, threading.Lock())


def proprietario(tid: str) -> str:
    """Il «proprietario» dei file del Team nell'archivio: il Team stesso, non una persona."""
    return "team:" + tid


def _mid(tid: str) -> str:
    return "team" + tid


def leggi(tid: str) -> dict | None:
    if not tid:
        return None
    nella_cache = _cache.get(tid)
    if nella_cache and time.monotonic() - nella_cache[0] < _DURATA_CACHE:
        return json.loads(json.dumps(nella_cache[1]))  # una copia: chi la cambia non tocca la cache
    trovato = media._ottieni_backend().ottieni(_mid(tid))
    if not trovato:
        return None
    try:
        dati = json.loads(trovato[1].decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(dati, dict):
        return None
    _tieni(tid, dati)
    return json.loads(json.dumps(dati))


def _tieni(tid: str, dati: dict) -> None:
    adesso = time.monotonic()
    for vecchio in [k for k, (quando, _) in list(_cache.items()) if adesso - quando >= _DURATA_CACHE]:
        _cache.pop(vecchio, None)   # dopo un minuto non si usano piu'
    _cache[tid] = (adesso, dati)


def scrivi(team: dict) -> None:
    corpo = json.dumps(team, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    media._ottieni_backend().salva(proprietario(team["id"]), "application/json", corpo, media_id=_mid(team["id"]))
    _tieni(team["id"], json.loads(corpo))
    _nell_elenco(team["id"])


# L'elenco di tutti i Team (solo gli id): serve ai giri del server (resoconto del mese, Tavoli da riprendere).
# Un Team ci entra alla prima scrittura; una volta per avvio si controlla, poi resta in memoria.
_ELENCO = "teamelenco"
_conosciuti: set[str] = set()


def tutti_gli_id() -> list[str]:
    trovato = media._ottieni_backend().ottieni(_ELENCO)
    try:
        ids = json.loads(trovato[1].decode("utf-8")) if trovato else []
    except (ValueError, UnicodeDecodeError):
        ids = []
    return [x for x in ids if isinstance(x, str)] if isinstance(ids, list) else []


def _nell_elenco(tid: str) -> None:
    if tid in _conosciuti:
        return
    with serratura("_elenco"):
        ids = tutti_gli_id()
        if tid not in ids:
            ids.append(tid)
            media._ottieni_backend().salva("team:_elenco", "application/json", json.dumps(ids).encode("utf-8"), media_id=_ELENCO)
        _conosciuti.update(ids)


def elimina_dati(tid: str) -> None:
    """Il Team chiuso (l'ultima persona ha eliminato l'account): via tutti i suoi file e i suoi dati, ovunque siano
    (Team, schede, chat, Tavoli, documenti, foto, logo: tutto sta sotto il proprietario «team:<id>»)."""
    with serratura(tid):
        media.elimina_tutti(proprietario(tid))
        _cache.pop(tid, None)
    with serratura("_elenco"):
        ids = [x for x in tutti_gli_id() if x != tid]
        media._ottieni_backend().salva("team:_elenco", "application/json", json.dumps(ids).encode("utf-8"), media_id=_ELENCO)
        _conosciuti.discard(tid)


def cambia(tid: str, funzione) -> dict:
    """Legge, cambia e riscrive il Team sotto la sua serratura. funzione(team) puo' alzare ValueError."""
    with serratura(tid):
        _cache.pop(tid, None)  # si rilegge dall'archivio: mai lavorare su una copia vecchia
        team = leggi(tid)
        if not team:
            raise ValueError("Questo Team non c'è più.")
        risultato = funzione(team)
        scrivi(team)
    return risultato if risultato is not None else team


def di(username: str) -> dict | None:
    """Il Team della persona (None se non ne ha, o se nel frattempo non ne fa piu' parte)."""
    if not username:
        return None
    try:
        tid = preferenze.interni(username).get("_team") or ""
    except Exception:  # noqa: BLE001 - archivio irraggiungibile: come se non avesse un Team
        return None
    team = leggi(tid)
    return team if team and username in team.get("membri", {}) else None


def jack_in_privato(team: dict | None) -> bool:
    """Le chat private con Jack (temporanee.py) possono usare i dati del Team? Lo decide chi lo gestisce; quello che ci si scrive non lo legge comunque."""
    return bool(team) and bool(team.get("impostazioni", {}).get("jack_in_privato", True))


def con_jack(username: str) -> dict | None:
    """Il Team per quello che Jack legge e scrive da una chat: in una chat temporanea non c'e', se chi lo gestisce non vuole."""
    from . import temporanee

    team = di(username)
    return None if team and temporanee.ADESSO.get() and not jack_in_privato(team) else team


def nome_di(username: str) -> str:
    """Il nome con cui gli altri del Team vedono la persona."""
    try:
        nome = (preferenze.ottieni(username).get("nome_preferito") or "").strip()
    except Exception:  # noqa: BLE001
        nome = ""
    if not nome:
        u = users.ottieni_utente(username) or {}
        nome = (u.get("email") or username).split("@")[0].replace(".", " ").replace("_", " ").title()
    return nome[:30] or username


# --- controlli sui dati dell'azienda -------------------------------------------------------------------------
def partita_iva_valida(piva: str) -> bool:
    """Partita IVA italiana: 11 cifre con la cifra di controllo giusta."""
    if not re.fullmatch(r"\d{11}", piva or "") or piva == "0" * 11:
        return False
    somma = 0
    for i, c in enumerate(piva[:10]):
        n = int(c)
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        somma += n
    return (10 - somma % 10) % 10 == int(piva[10])


def codice_fiscale_valido(cf: str) -> bool:
    """Codice fiscale di una persona (16 caratteri, con il carattere di controllo) o di una societa' (11 cifre)."""
    cf = (cf or "").upper()
    if re.fullmatch(r"\d{11}", cf):
        return partita_iva_valida(cf)
    if not re.fullmatch(r"[A-Z]{6}[0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{2}[A-Z][0-9LMNPQRSTUV]{3}[A-Z]", cf):
        return False
    dispari = {**dict(zip("0123456789", [1, 0, 5, 7, 9, 13, 15, 17, 19, 21])),
               **dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [1, 0, 5, 7, 9, 13, 15, 17, 19, 21, 2, 4, 18, 20, 11, 3, 6, 8,
                                                         12, 14, 16, 10, 22, 25, 24, 23]))}
    pari = {**{str(i): i for i in range(10)}, **{c: i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}}
    somma = sum((dispari if i % 2 == 0 else pari)[c] for i, c in enumerate(cf[:15]))
    return chr(ord("A") + somma % 26) == cf[15]


def iban_valido(iban: str) -> bool:
    iban = re.sub(r"\s+", "", iban or "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", iban):
        return False
    if iban.startswith("IT") and len(iban) != 27:
        return False
    numero = "".join(str(int(c, 36)) for c in iban[4:] + iban[:4])
    return int(numero) % 97 == 1


CAMPI_AZIENDA = ("ragione_sociale", "piva", "cf", "regime", "indirizzo", "cap", "comune", "provincia",
                 "email", "pec", "telefono", "iban", "banca", "codice_sdi")


def _pulisci_azienda(dati: dict, vecchi: dict | None = None) -> dict:
    """I dati dell'azienda puliti e controllati. Alza ValueError con un messaggio chiaro se qualcosa non va."""
    a = dict(vecchi or {})
    for k in CAMPI_AZIENDA:
        if k in (dati or {}):
            a[k] = " ".join(str(dati.get(k) or "").split())[:120]
    a["piva"] = re.sub(r"\D", "", a.get("piva", ""))
    a["cf"] = re.sub(r"\s", "", a.get("cf", "")).upper()
    a["iban"] = re.sub(r"\s", "", a.get("iban", "")).upper()
    a["provincia"] = a.get("provincia", "").upper()[:2]
    a["codice_sdi"] = a.get("codice_sdi", "").upper()[:7]
    if a.get("regime") not in REGIMI:
        a["regime"] = "ordinario"
    if a["piva"] and not partita_iva_valida(a["piva"]):
        raise ValueError("La partita IVA non è giusta: controlla le 11 cifre.")
    if a["cf"] and not codice_fiscale_valido(a["cf"]):
        raise ValueError("Il codice fiscale non è giusto.")
    if a["iban"] and not iban_valido(a["iban"]):
        raise ValueError("L'IBAN non è giusto: controlla le cifre.")
    if a.get("cap") and not re.fullmatch(r"\d{5}", a["cap"]):
        raise ValueError("Il CAP ha 5 cifre.")
    if a["codice_sdi"] and not re.fullmatch(r"[A-Z0-9]{7}", a["codice_sdi"]):
        raise ValueError("Il codice destinatario ha 7 caratteri.")
    for k in ("email", "pec"):
        if a.get(k) and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", a[k]):
            raise ValueError("L'email non è scritta bene." if k == "email" else "La PEC non è scritta bene.")
    return a


NON_SI_CREA = "Per ora non si può creare un Team nuovo: Jack Team apre insieme agli abbonamenti."


def si_crea(username: str) -> bool:
    """Un Team nuovo parte pagando: chi adesso non puo' pagare non lo crea, e lo legge prima di compilare tutto (team.js)."""
    from . import pagamenti  # qui dentro: pagamenti usa team
    return pagamenti.si_compra(username)


# --- creazione ------------------------------------------------------------------------------------------------
def crea(username: str, nome: str, tipo: str, settore: str, azienda: dict | None = None,
         moduli: list[str] | None = None, descrizione: str = "") -> dict:
    if di(username):
        raise ValueError("Sei già in un Team.")
    if tipo not in TIPI:
        raise ValueError("Scegli se siete soci, un'azienda con dipendenti o soci con dipendenti.")
    if settore not in team_catalogo.SETTORI:
        raise ValueError("Settore sconosciuto.")
    nome = " ".join(str(nome or "").split())[:60]
    if not nome:
        raise ValueError("Dai un nome al Team.")
    scelti = team_catalogo.moduli_del_settore(settore) if moduli is None else \
        list(dict.fromkeys([*team_catalogo.SEMPRE, *[m for m in moduli if m in team_catalogo.MODULI]]))
    ora = _adesso()
    tid = uuid.uuid4().hex[:16]
    team = {
        "id": tid, "nome": nome, "tipo": tipo, "settore": settore,
        "descrizione": " ".join(str(descrizione or "").split())[:400],
        "moduli": scelti, "creato": ora.isoformat(), "creato_da": username, "pagante": username,
        "membri": {username: {"ruolo": "titolare" if tipo == "azienda" else "socio", "profilo": "",
                              "permessi": {}, "entrato": ora.isoformat()}},
        "impostazioni": {"voto": "maggioranza", "orario": {"dalle": 8, "alle": 19, "giorni": [0, 1, 2, 3, 4]},
                         "dipendenti_aprono_gruppi": False, "dipendenti_aprono_tavoli": False},
        "azienda": _pulisci_azienda(azienda or {}),
        "logo": "",
        # Nessuna prova (Lorenzo, 30/12/2026): il Team parte quando si paga la fascia. Chi puo' crearlo lo decide si_crea.
        "prova_fino": ora.isoformat(),
        "abbonamento": None,
        "memoria": [], "registro": [],
    }
    if not team["azienda"].get("ragione_sociale"):
        team["azienda"]["ragione_sociale"] = nome
    _annota(team, username, "ha creato il Team")
    with serratura(tid):
        scrivi(team)
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_team", tid))
    return team


def _aggiungi_membro(tid: str, username: str, ruolo: str) -> dict:
    """Solo per i test e per l'ingresso che progetteremo: mette una persona nel Team con un ruolo."""
    def fai(team):
        if ruolo not in RUOLI[team["tipo"]]:
            raise ValueError("Ruolo sconosciuto per questo tipo di Team.")
        if username not in team["membri"] and len(team["membri"]) >= limite_persone(team):
            raise ValueError("Il Team è pieno per la fascia scelta.")
        team["membri"][username] = {"ruolo": ruolo, "profilo": "", "permessi": {}, "entrato": _adesso().isoformat()}
        _annota(team, username, f"è entrato come {NOMI_RUOLI[ruolo].lower()}")
    team = cambia(tid, fai)
    preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_team", tid))
    return team


# --- inviti: legati a un'email, niente link -------------------------------------------------------------------
GIORNI_INVITO = 14
INVITI_AL_GIORNO = 20  # ogni invito puo' mandare un'email: un tetto contro chi volesse usare Jack per lo spam
INVITI_PER_INDIRIZZO = 3  # email allo stesso indirizzo in 7 giorni: invita, annulla, invita di nuovo non la tempesta
_INVITI = "teaminviti"  # impronta dell'email -> id dei Team che l'hanno invitata (l'email vera sta solo nel Team)


def _impronta(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()[:32]


def _indice_inviti() -> dict:
    trovato = media._ottieni_backend().ottieni(_INVITI)
    try:
        dati = json.loads(trovato[1].decode("utf-8")) if trovato else {}
    except (ValueError, UnicodeDecodeError):
        dati = {}
    return dati if isinstance(dati, dict) else {}


def _segna_nell_indice(email: str, tid: str, togli: bool = False) -> None:
    with serratura("_inviti"):
        indice = _indice_inviti()
        chiave = _impronta(email)
        ids = [x for x in indice.get(chiave, []) if x != tid] + ([] if togli else [tid])
        if ids:
            indice[chiave] = ids
        else:
            indice.pop(chiave, None)
        media._ottieni_backend().salva("team:_inviti", "application/json", json.dumps(indice).encode("utf-8"), media_id=_INVITI)


def _inviti_validi(team: dict) -> list[dict]:
    ora = _adesso().isoformat()
    return [i for i in team.get("inviti", []) if i.get("scade", "") > ora]


def puo_invitare(team: dict | None, username: str, ruolo_nuovo: str) -> bool:
    """Soci e titolare invitano con ogni ruolo; un amministratore solo dipendenti."""
    r = ruolo(team, username)
    if not team or ruolo_nuovo not in RUOLI[team["tipo"]] or ruolo_nuovo == "titolare":
        return False
    return r in ("socio", "titolare") or (r == "amministratore" and ruolo_nuovo == "dipendente")


def invita(username: str, email: str, ruolo_nuovo: str) -> dict:
    """Invita un'email nel Team. Ritorna l'invito e se c'e' da mandare l'email (la manda chi chiama, la rotta)."""
    team = di(username)
    email = str(email or "").strip().lower()
    if not team:
        raise ValueError("Non sei in un Team.")
    if not puo_invitare(team, username, ruolo_nuovo):
        raise ValueError("Non puoi invitare persone con questo ruolo.")
    if not attivo(team):
        raise ValueError("Il Team è fermo: chi si occupa del pagamento può farlo ripartire.")
    if not users.email_valida(email):
        raise ValueError("Scrivi un indirizzo email valido.")
    esistente = users.trova_da_email(email) or {}
    if esistente.get("username") in team["membri"]:
        raise ValueError("Questa persona è già nel Team.")
    ora = _adesso()

    def fai(t):
        validi = _inviti_validi(t)
        ieri = (ora - timedelta(days=1)).isoformat(timespec="seconds")
        oggi = [i for i in t.get("inviti", []) if i.get("quando", "") > ieri]
        # Le email mandate si contano a parte (7 giorni): annullare un invito non le fa sparire dal conto, se no
        # «invita, annulla, invita» mandava email senza fine a nome di Jack.
        mandati = [m for m in t.get("inviti_mandati", []) if isinstance(m, dict)
                   and m.get("q", "") > (ora - timedelta(days=7)).isoformat(timespec="seconds")]
        di_oggi = max(len(oggi), sum(1 for m in mandati if m["q"] > ieri))
        a_lui = sum(1 for m in mandati if m.get("e") == _impronta(email))
        gia = next((i for i in validi if i["email"] == email), None)
        if not gia and len(t["membri"]) + len(validi) >= limite_persone(t):
            raise ValueError("Il Team è pieno per la fascia scelta: per invitare altre persone passate a quella più grande.")
        if not gia and (di_oggi >= INVITI_AL_GIORNO or not email_limiti.c_e("invito", email, username)):
            raise ValueError("Oggi avete già mandato molti inviti: riprova domani.")
        if not gia and a_lui >= INVITI_PER_INDIRIZZO:
            raise ValueError("Avete già invitato questo indirizzo più volte: riprova tra qualche giorno.")
        invito = gia or {"id": uuid.uuid4().hex[:10], "email": email}
        manda_email = not gia or gia.get("quando", "") < ieri
        if gia and (di_oggi >= INVITI_AL_GIORNO or a_lui >= INVITI_PER_INDIRIZZO):
            manda_email = False  # l'invito che c'e' gia' si aggiorna (ruolo, scadenza), ma senza un'altra email
        if manda_email:
            t["inviti_mandati"] = mandati + [{"q": ora.isoformat(timespec="seconds"), "e": _impronta(email)}]
        invito.update(ruolo=ruolo_nuovo, da=username, quando=ora.isoformat(timespec="seconds") if manda_email else invito.get("quando"),
                      scade=(ora + timedelta(days=GIORNI_INVITO)).isoformat(timespec="seconds"))
        t["inviti"] = [i for i in validi if i["email"] != email] + [invito]
        if not gia:
            _annota(t, username, f"ha invitato {email} come {NOMI_RUOLI[ruolo_nuovo].lower()}")
        return {**invito, "manda_email": manda_email}
    invito = cambia(team["id"], fai)
    _segna_nell_indice(email, team["id"])
    if esistente.get("username") and users.email_confermata(esistente) and invito["manda_email"]:
        try:
            from . import push
            l = lingua_di(esistente["username"])
            push.manda(esistente["username"], tr(l, "Invito nel Team"),
                       tr(l, "{} ti ha invitato nel Team «{}»: apri Jack Team per rispondere.", nome_di(username), team["nome"]), url="/team")
        except Exception as exc:  # noqa: BLE001
            print(f"[team] invito, notifica: {exc}")
    return {**invito, "nome_team": team["nome"], "da_nome": nome_di(username)}


def annulla_invito(username: str, iid: str) -> dict:
    team = di(username)
    invito = next((i for i in (team or {}).get("inviti", []) if i["id"] == iid), None)
    if not invito:
        raise ValueError("Questo invito non c'è più.")
    if not puo_invitare(team, username, invito["ruolo"]):
        raise ValueError("Non puoi annullare questo invito.")

    def fai(t):
        t["inviti"] = [i for i in t.get("inviti", []) if i["id"] != iid]
        _annota(t, username, f"ha annullato l'invito a {invito['email']}")
    team = cambia(team["id"], fai)
    _segna_nell_indice(invito["email"], team["id"], togli=True)
    return team


def _email_confermata_di(username: str) -> str:
    u = users.ottieni_utente(username) or {}
    return (u.get("email") or "").strip().lower() if u.get("email") and users.email_confermata(u) else ""


def inviti_per(username: str) -> list[dict]:
    """Gli inviti per l'email (confermata) dell'account: solo cosi' si e' sicuri che sia proprio lui."""
    email = _email_confermata_di(username)
    if not email:
        return []
    uscita = []
    for tid in _indice_inviti().get(_impronta(email), [])[:10]:
        t = leggi(tid)
        for i in _inviti_validi(t or {}):
            if i["email"] == email:
                uscita.append({"team": tid, "id": i["id"], "nome_team": t["nome"], "tipo": t["tipo"],
                               "ruolo": i["ruolo"], "nome_ruolo": NOMI_RUOLI[i["ruolo"]], "da": nome_di(i["da"]),
                               "scade": i["scade"]})
    return uscita


def ha_invito(email: str) -> bool:
    """C'e' un Team che aspetta questa email? Lo chiede l'iscrizione (rotte_accesso), quando l'account non c'e' ancora."""
    email = email.strip().lower()
    return any(i["email"] == email for tid in _indice_inviti().get(_impronta(email), [])[:10]
               for i in _inviti_validi(leggi(tid) or {}))


def rispondi_invito(username: str, tid: str, iid: str, accetta: bool) -> dict | None:
    email = _email_confermata_di(username)
    t = leggi(tid)
    invito = next((i for i in _inviti_validi(t or {}) if i["id"] == iid), None)
    if not email or not invito or invito["email"] != email:
        raise ValueError("Questo invito non c'è più, o non è per il tuo indirizzo email.")
    if accetta and di(username):
        raise ValueError("Sei già in un Team: per entrare in questo, prima esci da quello.")

    def rispondi(x):
        # Entrare e togliere l'invito nella stessa scrittura: se il Team intanto e' pieno, l'invito resta li'
        # (prima spariva, e andava rifatto). L'invito si riguarda qui, sotto la serratura: se nel frattempo e' stato
        # annullato non si entra, e se gli hanno cambiato ruolo vale quello di adesso.
        attuale = next((i for i in _inviti_validi(x) if i["id"] == iid and i["email"] == email), None)
        if not attuale:
            raise ValueError("Questo invito non c'è più, o non è per il tuo indirizzo email.")
        if accetta:
            if attuale["ruolo"] not in RUOLI[x["tipo"]]:
                raise ValueError("Ruolo sconosciuto per questo tipo di Team.")
            if username not in x["membri"] and len(x["membri"]) >= limite_persone(x):
                # (la frase sta tutta su una riga: cosi' viene raccolta intera per la traduzione)
                raise ValueError("Il Team è pieno: l'invito resta valido, chiedi a chi ti ha invitato di passare alla fascia più grande.")
            x["membri"][username] = {"ruolo": attuale["ruolo"], "profilo": "", "permessi": {},
                                     "entrato": _adesso().isoformat()}
            _posto_di(x, username)
            _annota(x, username, f"è entrato come {NOMI_RUOLI[attuale['ruolo']].lower()}")
        else:
            _annota(x, username, f"ha rifiutato l'invito ({email})")
        x["inviti"] = [i for i in x.get("inviti", []) if i["id"] != iid]
    cambia(tid, rispondi)
    if accetta:
        preferenze.aggiorna_interni(username, lambda d: d.__setitem__("_team", tid))
    _segna_nell_indice(email, tid, togli=True)
    try:
        from . import push
        l = lingua_di(invito["da"])
        push.manda(invito["da"], "Team", tr(l, "{} è entrato nel Team.", nome_di(username)) if accetta else tr(l, "{} non ha accettato l'invito.", nome_di(username)),
                   url="/team#persone")
    except Exception as exc:  # noqa: BLE001
        print(f"[team] risposta all'invito, notifica: {exc}")
    return vista(username) if accetta else None


def tra_soci(team: dict) -> bool:
    """Decidono i soci, alla pari e votando (con o senza dipendenti)? Se no decide il titolare."""
    return team["tipo"] != "azienda"


def _capo(team: dict) -> str:
    """Il ruolo di chi decide."""
    return "socio" if tra_soci(team) else "titolare"


def da_i_permessi(team: dict | None, username: str) -> bool:
    """Decide ruoli e permessi delle persone: il titolare, o un socio dove ci sono anche dipendenti."""
    r = ruolo(team, username)
    return r == "titolare" or (r == "socio" and team["tipo"] == "misto")


def _restano_capi(team: dict, senza: str) -> bool:
    """Senza quella persona, resta qualcuno che decide (un socio, o il titolare)?"""
    capo = _capo(team)
    return any(info["ruolo"] == capo for u, info in team["membri"].items() if u != senza)


def nomina_capo_se_manca(team: dict) -> str:
    """Dopo che il titolare ha eliminato l'account: lo diventa l'amministratore entrato per primo (gestiva gia' come
    lui). Ritorna chi e' stato nominato, o "".
    Un dipendente, o chi si occupa solo del pagamento, NON viene mai promosso da solo: vedrebbe fatture e margini e
    potrebbe cambiare l'IBAN senza che nessuno l'abbia deciso. In quel caso il Team resta senza chi decide: ognuno
    continua con i permessi che aveva, e la pagina lo dice (vista: «senza_capo»)."""
    capo = _capo(team)
    membri = team.get("membri") or {}
    if not membri or any(info.get("ruolo") == capo for info in membri.values()):
        return ""
    amministratori = [u for u in membri if membri[u].get("ruolo") == "amministratore"]
    if not amministratori:
        return ""
    scelto = min(amministratori, key=lambda u: membri[u].get("entrato") or "")
    membri[scelto]["ruolo"] = capo
    if team.get("pagante") not in membri:
        team["pagante"] = scelto
    _annota(team, scelto, f"ora è {NOMI_RUOLI[capo].lower()}: chi lo era ha eliminato l'account")
    return scelto


def _posto_di(team: dict, persona: str) -> None:
    """Entra o esce chi ha un posto potenziato: si segna chi l'ha avuto questa settimana (team_pagamenti.segna_posti)."""
    if persona in (team.get("potenziati") or []):
        from . import team_pagamenti  # qui dentro: team_pagamenti usa team
        team_pagamenti.segna_posti(team)


def _togli_membro(tid: str, persona: str, chi: str, cosa: str) -> dict:
    def fai(t):
        if persona not in t["membri"]:
            raise ValueError("Questa persona non è nel Team.")
        if not _restano_capi(t, ""):
            # Team rimasto senza chi decide (vedi nomina_capo_se_manca): le persone devono poter uscire lo stesso.
            # Non l'ultima, pero': i dati del Team (e l'eventuale abbonamento) resterebbero li' senza nessuno.
            if len(t["membri"]) <= 1:
                raise ValueError("Sei l'ultima persona del Team: per chiuderlo scrivi all'assistenza di Jack.")
        elif not _restano_capi(t, persona):
            raise ValueError("Il Team resterebbe senza " + ("soci." if tra_soci(t) else "titolare."))
        _posto_di(t, persona)
        del t["membri"][persona]
        _annota(t, chi, cosa)
    team = cambia(tid, fai)
    preferenze.aggiorna_interni(persona, lambda d: d.pop("_team", None) if d.get("_team") == tid else None)
    return team


def _chi_paga(team: dict) -> set[str]:
    """Chi paga il Team: chi e' segnato per i pagamenti e, finche' c'e' un abbonamento vivo, chi ha aperto la pagina
    di pagamento (l'ultimo che ha accettato le condizioni: la carta e' la sua)."""
    chi = {team.get("pagante")}
    if (team.get("abbonamento") or {}).get("stato") in ("active", "trialing", "past_due"):
        condizioni = team.get("condizioni")
        ultimo = condizioni[-1] if isinstance(condizioni, list) and condizioni else None
        if isinstance(ultimo, dict):
            chi.add(ultimo.get("chi"))
    return {u for u in chi if isinstance(u, str) and u}


def _protetto_tra_soci(team: dict, ruolo_di_chi_toglie: str, persona: str) -> bool:
    """Tra soci nessuno comanda: in una lite il primo che clicca non deve poter lasciare fuori chi ha creato il Team
    o chi lo paga (e tenersi clienti, fatture e chat). Il voto per togliere un socio non c'e' ancora."""
    return ruolo_di_chi_toglie == "socio" and (persona == team.get("creato_da") or persona in _chi_paga(team))


def togli_persona(username: str, persona: str) -> dict:
    """Soci e titolare tolgono chiunque (tranne se stessi: per quello c'e' «Esci»); un amministratore i dipendenti.
    Un socio non toglie chi ha creato il Team ne' chi lo paga."""
    team = di(username)
    r, rp = ruolo(team, username), ruolo(team, persona)
    if not team or not rp:
        raise ValueError("Questa persona non è nel Team.")
    if persona == username:
        raise ValueError("Per andartene usa «Esci dal Team».")
    if not (r in ("socio", "titolare") or (r == "amministratore" and rp == "dipendente")):
        raise ValueError("Non puoi togliere questa persona dal Team.")
    if _protetto_tra_soci(team, r, persona):
        raise ValueError("Chi ha creato il Team o ne paga l'abbonamento non può essere tolto da un altro socio: può solo uscire da sé.")
    nome = nome_di(persona)
    team = _togli_membro(team["id"], persona, username, f"ha tolto {nome} dal Team")
    try:
        from . import push
        l = lingua_di(persona)
        push.manda(persona, "Team", tr(l, "Non fai più parte del Team «{}».", team["nome"]), url="/")
    except Exception as exc:  # noqa: BLE001
        print(f"[team] tolta una persona, notifica: {exc}")
    return team


def esci(username: str) -> None:
    team = di(username)
    if not team:
        raise ValueError("Non sei in un Team.")
    if ruolo(team, username) == "titolare":
        raise ValueError("Il titolare non può uscire dal Team.")
    _togli_membro(team["id"], username, username, "è uscito dal Team")


def limite_persone(team: dict) -> int:
    """Quante persone puo' avere il Team: dalla fascia pagata, in prova il massimo."""
    ab = team.get("abbonamento") or {}
    from .team_pagamenti import persone_fino_valide  # scesi di fascia: fino al rinnovo resta quella pagata
    return max(int(ab.get("persone") or MAX_MEMBRI), persone_fino_valide(ab))


def _annota(team: dict, username: str, cosa: str) -> None:
    """Il registro di chi ha fatto cosa (impostazioni, permessi, moduli): lo vede chi gestisce."""
    team.setdefault("registro", []).append({"quando": _adesso().isoformat(timespec="seconds"), "chi": username,
                                            "cosa": cosa[:200]})
    del team["registro"][:-MAX_REGISTRO]


# --- ruoli e permessi -----------------------------------------------------------------------------------------
def ruolo(team: dict | None, username: str) -> str:
    return ((team or {}).get("membri", {}).get(username) or {}).get("ruolo", "")


def gestisce_team(team: dict | None, username: str) -> bool:
    """Cambia impostazioni e moduli: soci, titolare, amministratori."""
    return ruolo(team, username) in ("socio", "titolare", "amministratore")


def decide_soldi(team: dict | None, username: str) -> bool:
    """Pagamento, fascia, dati per la fattura, permessi delle persone: soci, titolare e chi paga."""
    return ruolo(team, username) in ("socio", "titolare", "pagante")


def livello(team: dict | None, username: str, modulo: str) -> str:
    """gestisce | usa | niente: cosa puo' fare la persona (e il suo Jack) in quel modulo."""
    if not team or modulo not in team.get("moduli", []) or modulo not in team_catalogo.MODULI:
        return "niente"
    r = ruolo(team, username)
    if r in ("socio", "titolare", "amministratore"):
        return "gestisce"
    if r == "dipendente":
        su_misura = (team["membri"][username].get("permessi") or {}).get(modulo)
        return su_misura if su_misura in LIVELLI else team_catalogo.MODULI[modulo].get("dipendenti", "niente")
    return "niente"  # «pagante»: solo pagamento e dati dell'azienda


def livello_minimo(team: dict | None, persone, modulo: str) -> str:
    """Dove leggono in tanti vale il permesso piu' basso tra i presenti (regola 2)."""
    livelli = [livello(team, p, modulo) for p in persone] or ["niente"]
    return min(livelli, key=LIVELLI.index)


def vede_riservati(team: dict | None, persone, modulo: str) -> bool:
    return livello_minimo(team, persone, modulo) == "gestisce"


def attivo(team: dict | None) -> bool:
    """Il Team funziona: in prova (solo chi l'aveva gia' il 30/12/2026), o con l'abbonamento pagato (con la tolleranza di piani.piano_abbonamento)."""
    if not team:
        return False
    try:
        if datetime.fromisoformat(team.get("prova_fino") or "") > _adesso():
            return True
    except ValueError:
        pass
    from . import piani
    return piani.piano_abbonamento(team.get("abbonamento")) is not None


def in_prova(team: dict | None) -> bool:
    try:
        return bool(team) and not team.get("abbonamento") and datetime.fromisoformat(team["prova_fino"]) > _adesso()
    except (KeyError, ValueError):
        return False


def ha_jack_code(username: str) -> bool:
    """Jack Code tramite il Team: solo se il modulo «code» e' acceso e la persona puo' usarlo."""
    team = di(username)
    return attivo(team) and livello(team, username, "code") != "niente"


# --- cambi ----------------------------------------------------------------------------------------------------
def imposta(username: str, impostazioni: dict) -> dict:
    team = di(username)
    if not gestisce_team(team, username):
        raise ValueError("Solo chi gestisce il Team può cambiare le impostazioni.")
    if not isinstance(impostazioni, dict):
        raise ValueError("Impostazioni non valide.")

    def fai(t):
        imp = t["impostazioni"]
        if "nome" in impostazioni:
            nome = " ".join(str(impostazioni["nome"] or "").split())[:60]
            if not nome:
                raise ValueError("Il Team deve avere un nome.")
            t["nome"] = nome
        if impostazioni.get("voto") in ("maggioranza", "tutti") and impostazioni["voto"] != imp["voto"]:
            if ruolo(t, username) not in ("socio", "titolare"):  # un amministratore non cambia come votano i soci
                raise ValueError("Come si decide nei Tavoli lo scelgono i soci.")
            imp["voto"] = impostazioni["voto"]
        orario = impostazioni.get("orario")
        if isinstance(orario, dict):
            try:
                dalle, alle = int(orario.get("dalle", imp["orario"]["dalle"])), int(orario.get("alle", imp["orario"]["alle"]))
                giorni = sorted({int(g) for g in orario.get("giorni", imp["orario"]["giorni"]) if 0 <= int(g) <= 6})
            except (TypeError, ValueError):
                raise ValueError("Orario di lavoro non valido.") from None
            if not (0 <= dalle < alle <= 24) or not giorni:
                raise ValueError("Orario di lavoro non valido.")
            imp["orario"] = {"dalle": dalle, "alle": alle, "giorni": giorni}
        for k in ("dipendenti_aprono_gruppi", "dipendenti_aprono_tavoli", "jack_in_privato"):
            if k in impostazioni:
                imp[k] = bool(impostazioni[k])
        if "limite_persona" in impostazioni:  # crediti a settimana per persona dal monte del Team (0 = nessun limite)
            try:
                imp["limite_persona"] = max(0, min(100000, int(impostazioni["limite_persona"] or 0)))
            except (TypeError, ValueError):
                raise ValueError("Limite per persona non valido.") from None
        _annota(t, username, "ha cambiato le impostazioni")
    return cambia(team["id"], fai)


def cambia_moduli(username: str, accendi: list[str] | None = None, spegni: list[str] | None = None) -> dict:
    team = di(username)
    if not gestisce_team(team, username):
        raise ValueError("Solo chi gestisce il Team può accendere o spegnere i moduli.")
    accendi = accendi if isinstance(accendi, list) else []
    spegni = spegni if isinstance(spegni, list) else []
    for m in spegni:
        if m in team_catalogo.SEMPRE:
            raise ValueError(f"«{team_catalogo.MODULI[m]['nome']}» c'è sempre.")

    def fai(t):
        for m in accendi or []:
            if isinstance(m, str) and m in team_catalogo.MODULI and m not in t["moduli"]:
                t["moduli"].append(m)
                _annota(t, username, f"ha acceso «{team_catalogo.MODULI[m]['nome']}»")
        for m in spegni or []:
            if isinstance(m, str) and m in t["moduli"]:
                t["moduli"].remove(m)  # i dati restano: riaccendendolo si ritrovano
                _annota(t, username, f"ha spento «{team_catalogo.MODULI[m]['nome']}»")
    return cambia(team["id"], fai)


def cambia_permesso(username: str, persona: str, modulo: str, nuovo: str) -> dict:
    """Il titolare (o un socio) cambia cosa puo' fare un dipendente in un modulo («" = torna quello di base)."""
    team = di(username)
    if not da_i_permessi(team, username):
        raise ValueError("Solo il titolare o un socio cambia i permessi delle persone.")
    if ruolo(team, persona) != "dipendente":
        raise ValueError("I permessi su misura valgono per i dipendenti.")
    if modulo not in team_catalogo.MODULI or (nuovo and nuovo not in LIVELLI):
        raise ValueError("Permesso non valido.")

    def fai(t):
        permessi = t["membri"][persona].setdefault("permessi", {})
        if nuovo and nuovo != team_catalogo.MODULI[modulo].get("dipendenti"):
            permessi[modulo] = nuovo
        else:
            permessi.pop(modulo, None)
        _annota(t, username, f"ha cambiato il permesso di {nome_di(persona)} su «{team_catalogo.MODULI[modulo]['nome']}»")
    return cambia(team["id"], fai)


def cambia_ruolo(username: str, persona: str, nuovo: str) -> dict:
    """Il titolare nomina o toglie un amministratore. Tra soci con dipendenti lo fa ogni socio, che puo' anche far diventare
    socio qualcuno; un socio non torna dipendente per mano di un altro: sono alla pari."""
    team = di(username)
    if not da_i_permessi(team, username):
        raise ValueError("Solo il titolare o un socio cambia i ruoli.")
    possibili = ("amministratore", "dipendente") + (("socio",) if team["tipo"] == "misto" else ())

    def fai(t):  # si riguarda qui, sotto la serratura: intanto un altro socio puo' aver cambiato lo stesso ruolo
        if persona == username or nuovo not in possibili or ruolo(t, persona) not in ("amministratore", "dipendente"):
            raise ValueError("Cambio di ruolo non valido.")
        t["membri"][persona]["ruolo"] = nuovo
        if nuovo == "socio":
            t["membri"][persona]["permessi"] = {}
        _annota(t, username, f"ha reso {nome_di(persona)} {NOMI_RUOLI[nuovo].lower()}")
    team = cambia(team["id"], fai)
    if nuovo == "socio":  # un voto in piu' cambia le decisioni di tutti: gli altri soci lo sanno subito
        _avvisa_soci(team, {username, persona}, lambda l: tr(l, "{} ha reso {} socio del Team: da adesso i voti sono uno in più.", nome_di(username), nome_di(persona)))
    return team


def _avvisa_soci(team: dict, tranne: set[str], testo) -> None:
    """«testo» riceve la lingua di chi legge: ognuno la sua."""
    from . import push
    for u in [u for u in team["membri"] if ruolo(team, u) == "socio" and u not in tranne]:
        try:
            push.manda(u, "Team", testo(lingua_di(u)), url="/team#persone")
        except Exception as exc:  # noqa: BLE001
            print(f"[team] avviso ai soci: {exc}")


def cambia_tipo(username: str, nuovo: str) -> dict:
    """Il Team passa a «soci con dipendenti» (e, se ancora si puo', torna com'era) tenendo persone, dati e abbonamento.
    Lo fa chi decide. Il titolare diventa socio; tornando ad «azienda» l'unico socio diventa titolare. Mai se qualcuno resterebbe
    con un ruolo che nel tipo nuovo non c'e'. Gli inviti in attesa con un ruolo che non c'e' piu' si tolgono."""
    team = di(username)
    if not team or ruolo(team, username) != _capo(team):
        raise ValueError("Come è fatto il Team lo cambia solo il titolare o un socio.")
    tolti: list[str] = []

    def fai(t):
        if ruolo(t, username) != _capo(t) or nuovo not in PASSAGGI[t["tipo"]]:
            raise ValueError("Questo cambio non si può fare.")
        soci = [u for u in t["membri"] if ruolo(t, u) == "socio"]
        if nuovo == "azienda" and len(soci) > 1:
            raise ValueError("Un'azienda ha un solo titolare, e voi siete più soci.")
        cambio = {"socio": "titolare"} if nuovo == "azienda" else {"titolare": "socio"}
        ruoli = {u: cambio.get(info["ruolo"], info["ruolo"]) for u, info in t["membri"].items()}
        if any(r not in RUOLI[nuovo] for r in ruoli.values()):
            raise ValueError("Nel Team ci sono ancora dipendenti o amministratori: tra soli soci non ci sono." if nuovo == "soci"
                             else "Nel Team c'è chi si occupa solo del pagamento: in un'azienda questo ruolo non c'è.")
        for u, r in ruoli.items():
            t["membri"][u]["ruolo"] = r
        t["tipo"] = nuovo
        tolti[:] = [i["email"] for i in t.get("inviti", []) if i["ruolo"] not in RUOLI[nuovo]]
        t["inviti"] = [i for i in t.get("inviti", []) if i["ruolo"] in RUOLI[nuovo]]
        _annota(t, username, f"ha cambiato il Team in «{NOMI_TIPI[nuovo]}»")
    team = cambia(team["id"], fai)
    for email in tolti:
        _segna_nell_indice(email, team["id"], togli=True)
    _avvisa_soci(team, {username}, lambda l: tr(l, "{} ha cambiato il Team «{}» in «{}».", nome_di(username), team["nome"], tr(l, NOMI_TIPI[nuovo])))
    return team


def cambia_profilo(username: str, testo: str) -> dict:
    """«Di cosa mi occupo»: lo leggono gli altri del Team e i Jack nei Tavoli."""
    team = di(username)
    if not team:
        raise ValueError("Non sei in un Team.")
    testo = " ".join(str(testo or "").split())[:300]

    def fai(t):
        t["membri"][username]["profilo"] = testo
    return cambia(team["id"], fai)


def cambia_azienda(username: str, dati: dict) -> dict:
    team = di(username)
    if not decide_soldi(team, username) and ruolo(team, username) != "amministratore":
        raise ValueError("I dati dell'azienda li cambia chi gestisce il Team.")
    pulita = _pulisci_azienda(dati, team.get("azienda"))
    nuovo_iban = pulita.get("iban", "") != (team.get("azienda") or {}).get("iban", "")
    if nuovo_iban and ruolo(team, username) not in ("socio", "titolare"):
        # E' dove arrivano i soldi dei clienti: un amministratore non lo cambia (rischio di truffa), e nemmeno chi
        # si occupa solo del pagamento dell'abbonamento (per esempio il commercialista).
        raise ValueError("L'IBAN lo cambia solo il titolare o un socio.")

    def fai(t):
        t["azienda"] = pulita
        _annota(t, username, "ha cambiato i dati dell'azienda" + (", anche l'IBAN" if nuovo_iban else ""))
    return cambia(team["id"], fai)


def metti_logo(username: str, dati: bytes) -> str:
    """Il logo per preventivi e fatture: lo si rimpicciolisce (lato lungo 600 px) e si salva in JPEG."""
    team = di(username)
    if not gestisce_team(team, username) and not decide_soldi(team, username):  # come i dati dell'azienda
        raise ValueError("Il logo lo cambia chi gestisce il Team.")
    if len(dati) > 8 * 1024 * 1024:
        raise ValueError("Immagine troppo grande (massimo 8 MB).")
    try:
        img = argini.apri_foto(dati, 600)
    except argini.TroppoGrande as exc:
        raise ValueError(f"Questa immagine {exc}") from exc
    except Exception as exc:  # noqa: BLE001
        raise ValueError("Non riesco ad aprire questa immagine.") from exc
    uscita = io.BytesIO()
    img.save(uscita, "JPEG", quality=88)
    mid = media._ottieni_backend().salva(proprietario(team["id"]), "image/jpeg", uscita.getvalue(),
                                         media_id="tlogo" + team["id"])

    def fai(t):
        t["logo"] = mid
        _annota(t, username, "ha cambiato il logo")
    cambia(team["id"], fai)
    return mid


def logo(team: dict | None) -> bytes | None:
    if not team or not team.get("logo"):
        return None
    trovato = media._ottieni_backend().ottieni(team["logo"])
    return trovato[1] if trovato else None


# --- memoria del Team: le cose che tutti i Jack del Team sanno --------------------------------------------------
def ricorda(username: str, testo: str) -> dict:
    team = di(username)
    if not team:
        raise ValueError("Non sei in un Team.")
    if ruolo(team, username) in ("dipendente", "pagante"):
        raise ValueError("La memoria del Team la scrive chi gestisce il Team.")
    testo = " ".join(str(testo or "").split())[:300]
    if not testo:
        raise ValueError("Cosa devono ricordare tutti?")

    def fai(t):
        t.setdefault("memoria", []).append({"id": uuid.uuid4().hex[:8], "testo": testo, "chi": username,
                                            "quando": _adesso().isoformat(timespec="seconds")})
        del t["memoria"][:-MAX_MEMORIA]
    return cambia(team["id"], fai)


def dimentica(username: str, mid: str) -> dict:
    team = di(username)
    if not gestisce_team(team, username):
        raise ValueError("La memoria del Team la cambia chi gestisce il Team.")

    def fai(t):
        t["memoria"] = [m for m in t.get("memoria", []) if m["id"] != mid]
    return cambia(team["id"], fai)


# --- «Altro»: i moduli proposti dalla descrizione del lavoro ----------------------------------------------------
def _radici(testo: str) -> set[str]:
    parole = re.findall(r"[a-zàèéìòù]{4,}", (testo or "").lower())
    return {p[:5] for p in parole}


_VUOTE = {"della", "delle", "degli", "nostr", "facci", "lavor", "clien", "abbia", "anche", "sono", "siamo", "quest",
          "quell", "tutti", "tutto", "molto", "ogni", "come", "dove", "cosa", "fatto", "fare"}


def proponi_moduli(descrizione: str) -> list[str]:
    """Per «Altro»: i moduli che somigliano al lavoro descritto (parole in comune con i moduli e con i settori).
    Senza AI: non costa niente, e chi crea il Team conferma o cambia la scelta."""
    cercate = _radici(str(descrizione or "")[:3000]) - _VUOTE
    if not cercate:
        return list(team_catalogo.SEMPRE)
    punti: dict[str, float] = {}
    for mid, m in team_catalogo.MODULI.items():
        testo = " ".join([m["nome"], m["descrizione"], *(m.get("esempi") or [])])
        punti[mid] = len(cercate & _radici(testo))
    for s in team_catalogo.SETTORI.values():  # un settore che somiglia porta i suoi moduli
        comuni = len(cercate & _radici(s["nome"]))
        for mid in s["moduli"]:
            punti[mid] = punti.get(mid, 0) + comuni * 1.5
    scelti = [mid for mid, p in sorted(punti.items(), key=lambda x: -x[1]) if p >= 1 and mid not in team_catalogo.SEMPRE][:5]
    return list(dict.fromkeys([*team_catalogo.SEMPRE, *scelti]))


# --- vista per la pagina: ognuno vede solo quello che gli spetta ------------------------------------------------
def vista(username: str) -> dict | None:
    team = di(username)
    if not team:
        return None
    r = ruolo(team, username)
    gestisce, soldi = gestisce_team(team, username), decide_soldi(team, username)
    moduli = []
    for mid in team["moduli"]:
        m = team_catalogo.MODULI.get(mid)
        liv = livello(team, username, mid)
        if m and liv != "niente":
            moduli.append({"id": mid, "nome": team_catalogo.nome_modulo(mid, team["settore"]), "descrizione": team_catalogo.descrizione_modulo(mid, team["settore"])[0], "livello": liv,
                           "speciale": m.get("speciale", ""), "esempi": team_catalogo.descrizione_modulo(mid, team["settore"])[1]})
    membri = []
    for u, info in team["membri"].items():
        voce = {"id": u, "nome": nome_di(u), "ruolo": info["ruolo"], "nome_ruolo": NOMI_RUOLI[info["ruolo"]],
                "profilo": info.get("profilo", ""), "io": u == username}
        if da_i_permessi(team, username) and info["ruolo"] == "dipendente":
            voce["permessi"] = info.get("permessi", {})
        membri.append(voce)
    azienda = team.get("azienda", {})
    v = {
        "id": team["id"], "nome": team["nome"], "tipo": team["tipo"],
        "settore": team["settore"], "nome_settore": team_catalogo.SETTORI.get(team["settore"], {}).get("nome", ""),
        "io": {"id": username, "ruolo": r, "nome_ruolo": NOMI_RUOLI.get(r, ""), "gestisce": gestisce, "soldi": soldi,
               "titolare": r == "titolare", "da_i_permessi": da_i_permessi(team, username), "decide": r == _capo(team)},
        "moduli": moduli, "membri": membri,
        "attivo": attivo(team), "in_prova": in_prova(team), "prova_fino": team.get("prova_fino"),
        "senza_capo": not _restano_capi(team, ""),
        # chi si occupa solo del pagamento vede pagamento e dati dell'azienda: non le cose di lavoro del Team
        "memoria": [{"id": m["id"], "testo": m["testo"]} for m in team.get("memoria", [])] if r != "pagante" else [],
        "ragione_sociale": azienda.get("ragione_sociale", ""), "ha_logo": bool(team.get("logo")),
        "regime": azienda.get("regime", "ordinario"),
        "senza_preventivi": team["settore"] in team_mestieri.SENZA_PREVENTIVI,
        "iva": dict(zip(("aliquota", "natura"), team_mestieri.iva_di_partenza(team["settore"], azienda.get("regime", "ordinario")))),
    }
    if gestisce or soldi:
        v["impostazioni"] = {**team["impostazioni"], "jack_in_privato": jack_in_privato(team)}
        v["azienda"] = azienda
        v["tutti_i_moduli"] = team["moduli"]
        v["consigliati"] = [m for m in team_catalogo.moduli_del_settore(team["settore"]) if m not in team["moduli"]]
        v["app"] = team_mestieri.app_consigliate(team["settore"])
        v["registro"] = team.get("registro", [])[-100:][::-1]
        for voce in v["registro"]:
            voce["nome"] = nome_di(voce["chi"])
    if soldi:
        v["abbonamento"] = team.get("abbonamento")
    v["posti"] = limite_persone(team)
    v["io"]["invita"] = [x for x in RUOLI[team["tipo"]] if puo_invitare(team, username, x)]
    if v["io"]["invita"]:
        v["inviti"] = [{"id": i["id"], "email": i["email"], "ruolo": i["ruolo"], "nome_ruolo": NOMI_RUOLI[i["ruolo"]],
                        "da": nome_di(i["da"]), "scade": i["scade"]} for i in _inviti_validi(team)]
    for voce in v["membri"]:
        voce["si_toglie"] = not voce["io"] and (r in ("socio", "titolare") or (r == "amministratore" and voce["ruolo"] == "dipendente")) \
            and not _protetto_tra_soci(team, r, voce["id"])
    return v


def per_jack(username: str) -> str:
    """Le righe per le istruzioni di Jack: in che Team e' la persona, con che ruolo e che moduli puo' usare."""
    team = con_jack(username)
    if not team or not attivo(team):
        return ""
    r = ruolo(team, username)
    usabili = [f"{team_catalogo.nome_modulo(m, team['settore'])} ({livello(team, username, m)})" for m in team["moduli"]
               if m in team_catalogo.MODULI and livello(team, username, m) != "niente"]
    righe = [f"\nL'utente fa parte del Team «{team['nome']}» ({NOMI_TIPI[team['tipo']]}, "
             f"settore {team_catalogo.SETTORI.get(team['settore'], {}).get('nome', 'altro')}) "
             f"con il ruolo {NOMI_RUOLI.get(r, r).lower()}, {len(team['membri'])} persone."]
    if usabili:
        righe.append("Moduli che può usare (gestisce = anche dati riservati e impostazioni; usa = senza i campi "
                     "riservati come prezzi d'acquisto e margini): " + ", ".join(usabili) + ".")
    istruzioni = [team_catalogo.MODULI[m]["istruzioni"] for m in team["moduli"]
                  if m in team_catalogo.MODULI and team_catalogo.MODULI[m].get("istruzioni") and livello(team, username, m) != "niente"]
    if istruzioni:
        righe.append("Come si lavora qui: " + " ".join(istruzioni))
    if team.get("memoria") and r != "pagante":
        righe.append("Cose che tutto il Team sa: " + " · ".join(m["testo"] for m in team["memoria"][-30:]))
    righe.append("Non dire mai all'utente dati di moduli che non può usare né campi riservati se il suo livello è «usa».")
    return "\n".join(righe) + "\n"
