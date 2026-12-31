"""Promemoria/attivita' programmate: Jack puo' "ricordarsi" di avvisare l'utente in un
momento futuro (es. "ricordamelo domani alle 9"), anche se nel frattempo non ha scritto
nulla - un controllo periodico (vedi main.py, _controlla_promemoria_scaduti) guarda ogni
minuto quali sono scaduti e manda una notifica push (vedi push.py).

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import re
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config, persistenza_locale

MAX_TESTO = 500
MAX_PROMEMORIA_PER_UTENTE = 100


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


class _BackendMemoria:
    def __init__(self):
        self._promemoria: dict[str, dict] = {}

    def crea(self, username: str, testo: str, quando: str) -> dict:
        pid = str(uuid.uuid4())
        p = {
            "id": pid, "username": username, "testo": testo, "quando": quando,
            "notificato": False, "creato_at": _ora(),
        }
        self._promemoria[pid] = p
        return dict(p)

    def elenca(self, username: str, solo_da_fare: bool = True) -> list[dict]:
        out = [
            dict(p) for p in self._promemoria.values()
            if p["username"] == username and (not solo_da_fare or not p["notificato"])
        ]
        out.sort(key=lambda p: p["quando"])
        return out

    def elimina(self, username: str, pid: str) -> bool:
        p = self._promemoria.get(pid)
        if not p or p["username"] != username:
            return False
        del self._promemoria[pid]
        return True

    def scaduti(self) -> list[dict]:
        adesso = _ora()
        return [dict(p) for p in self._promemoria.values() if not p["notificato"] and p["quando"] <= adesso]

    def ce_ne_in_attesa(self) -> bool:
        return any(not p["notificato"] for p in self._promemoria.values())

    def segna_notificato(self, pid: str) -> None:
        if pid in self._promemoria:
            self._promemoria[pid]["notificato"] = True

    def prenota(self, pid: str, vecchio: str, nuovo: str | None) -> bool:
        p = self._promemoria.get(pid)
        if not p or p["notificato"] or p["quando"] != vecchio:
            return False
        p.update({"quando": nuovo} if nuovo else {"notificato": True})
        return True


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def crea(self, username: str, testo: str, quando: str) -> dict:
        resp = self.client.table("promemoria").insert(
            {"username": username, "testo": testo, "quando": quando}
        ).execute()
        return resp.data[0]

    def elenca(self, username: str, solo_da_fare: bool = True) -> list[dict]:
        q = self.client.table("promemoria").select("*").eq("username", username)
        if solo_da_fare:
            q = q.eq("notificato", False)
        resp = q.order("quando").execute()
        return resp.data or []

    def elimina(self, username: str, pid: str) -> bool:
        resp = self.client.table("promemoria").delete().eq("id", pid).eq("username", username).execute()
        return bool(resp.data)

    def scaduti(self) -> list[dict]:
        adesso = _ora()
        # Prima quelli scaduti da meno: il database ne da' al massimo 1000 per richiesta, e i vecchi rimasti in
        # attesa (chi non ha le notifiche: li mostra l'app) non devono togliere il posto a quelli di adesso.
        resp = (self.client.table("promemoria").select("*").eq("notificato", False).lte("quando", adesso)
                .order("quando", desc=True).execute())
        return resp.data or []

    def ce_ne_in_attesa(self) -> bool:
        resp = self.client.table("promemoria").select("id").eq("notificato", False).limit(1).execute()
        return bool(resp.data)

    def segna_notificato(self, pid: str) -> None:
        self.client.table("promemoria").update({"notificato": True}).eq("id", pid).execute()

    def prenota(self, pid: str, vecchio: str, nuovo: str | None) -> bool:
        # Una sola istruzione: se il PC e il server online controllano insieme, ne passa uno.
        resp = (self.client.table("promemoria").update({"quando": nuovo} if nuovo else {"notificato": True})
                .eq("id", pid).eq("notificato", False).eq("quando", vecchio).execute())
        return bool(resp.data)


FUSO = ZoneInfo("Europe/Rome")

_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
    else:
        _backend = persistenza_locale.collega("promemoria", _BackendMemoria(), ["_promemoria"])
    return _backend


# La ripetizione e il «fallo tu» stanno scritti in testa al testo, leggibili anche in elenco:
# cosi' non serve cambiare la tabella.
_PREFISSI = {"ore": "[ogni 3 ore] ", "giorno": "[ogni giorno] ", "settimana": "[ogni settimana] ", "lavorativi": "[dal lunedì al venerdì] ", "mese": "[ogni mese] ", "anno": "[ogni anno] "}
_DA_FARE = "[da fare] "
MAX_ATTIVITA = 10
# Cose che Jack segna per se' nella stessa tabella: un lavoro da riprendere (lavori.py), un messaggio a cui rispondere appena
# riparte il limite e una notifica da mandare domattina (riparte.py). L'utente non le ha chieste: negli elenchi non ci sono.
_DI_JACK = ("[lavoro:", "[aspetta:", "[avviso:")
_SEGNI = re.compile(r"^(?:\s*\[(?:da fare\]|(?:lavoro|aspetta|avviso):))+")  # scritti in un promemoria chiesto dall'utente non valgono
# Le risposte in attesa non si segnano come fatte quando partono: si spostano di dieci minuti, e si tolgono a risposta salvata.
# Se intanto il server si riavvia non si perdono; e due server insieme non rispondono due volte.
_SI_TOLGONO_DOPO = ("[aspetta:", "[avviso:")
RIPROVA_DOPO = timedelta(minutes=10)


def ripetizione(p: dict) -> str:
    return next((k for k, v in _PREFISSI.items() if p["testo"].startswith(v)), "")


def testo_chiaro(p: dict) -> str:
    """Il promemoria come l'ha detto l'utente, senza i segni che Jack ci scrive davanti: e' quello che si legge in una notifica."""
    from . import compiti  # qui dentro: compiti importa questo modulo
    testo = da_eseguire(p) or p["testo"].removeprefix(_PREFISSI.get(ripetizione(p), ""))
    tipo, _condizione, compito, _fino = compiti.leggi(testo)
    return compito if tipo == "sorveglia" else testo.removeprefix(compiti.BUONGIORNO)


def da_eseguire(p: dict) -> str:
    """La richiesta che Jack deve eseguire all'ora stabilita, o "" se e' un semplice promemoria."""
    resto = p["testo"].removeprefix(_PREFISSI.get(ripetizione(p), ""))
    return resto.removeprefix(_DA_FARE) if resto.startswith(_DA_FARE) else ""


# Il fuso di ognuno, ricordato per un po': un promemoria che si ripete non rilegge le preferenze a ogni giro.
_FUSI_UTENTI: dict[str, tuple[float, ZoneInfo]] = {}
_FUSO_VALE = 600


def fuso_da_preferenze(prefs: dict | None) -> ZoneInfo:
    """Il fuso in cui vive l'utente, dalle sue preferenze gia' lette (nessuna lettura del database): lo stesso che
    Jack gli dice di usare per «oggi», «stasera» e i promemoria (app/paesi.py, prompt_per). Chi vive in Italia, o
    non ha detto dove vive: ora italiana."""
    try:
        from . import paesi  # qui dentro: serve solo a chi vive fuori dall'Italia
        prefs = prefs or {}
        codice = str(prefs.get("paese") or "").upper()
        if not paesi.valido(codice):
            return FUSO
        nome = str(prefs.get("fuso") or "")
        nome = nome if paesi.fuso_valido(nome) else paesi.DETTAGLI.get(codice, {}).get("fuso", "")
        return ZoneInfo(nome) if nome else FUSO
    except Exception:  # noqa: BLE001 - fuso strano: ora italiana
        return FUSO


def fuso_di(username: str) -> ZoneInfo:
    """Il fuso in cui vive l'utente (fuso_da_preferenze), ricordato per dieci minuti: al massimo una lettura delle
    preferenze ogni tanto, non una a promemoria."""
    if not username:
        return FUSO
    adesso = time.monotonic()
    noto = _FUSI_UTENTI.get(username)
    if noto and adesso - noto[0] < _FUSO_VALE:
        return noto[1]
    try:
        from . import preferenze  # qui dentro: all'avvio preferenze non serve a questo modulo
        fuso = fuso_da_preferenze(preferenze.ottieni(username))
    except Exception:  # noqa: BLE001 - preferenze irraggiungibili: ora italiana, e si riprova la prossima volta
        return FUSO
    if len(_FUSI_UTENTI) > 5000:
        _FUSI_UTENTI.clear()
    _FUSI_UTENTI[username] = (adesso, fuso)
    return fuso


PRECISI: list[float] = []   # quando suonano i timer: il giro dei promemoria si sveglia in quel momento, non al minuto dopo


def al_secondo(quando: float) -> None:
    PRECISI.append(quando)
    del PRECISI[:-500]


def attesa(ogni: float) -> float:
    """Quanto dormire prima del prossimo giro."""
    adesso = time.time()
    PRECISI[:] = [t for t in PRECISI if t > adesso]
    return max(0.5, min([ogni, *(t - adesso + 0.3 for t in PRECISI)]))


def di_jack(p: dict) -> bool:
    return da_eseguire(p).startswith(_DI_JACK)


def _col_giorno(q: datetime, fuso: ZoneInfo) -> datetime:
    """Un promemoria del 29, 30 o 31 di ogni mese si ricorda il suo giorno nei milionesimi di secondo, che nessuno legge: se no dopo
    febbraio restava al 28 per sempre."""
    giorno = q.astimezone(fuso).day
    return q.replace(microsecond=giorno if giorno > 28 else 0)


def _prossima(quando_iso: str, ogni: str, fuso: ZoneInfo = FUSO) -> str:
    """La prossima volta, alla stessa ora del posto in cui vive l'utente (anche attraverso il cambio dell'ora
    legale): senza altre indicazioni, l'ora italiana."""
    q = datetime.fromisoformat(quando_iso).astimezone(fuso)
    adesso = datetime.now(fuso)
    while True:
        if ogni in ("mese", "anno"):  # stesso giorno del mese (o dell'anno) dopo (il 31 diventa l'ultimo del mese, e quello dopo torna 31: _col_giorno)
            anno, mese = (q.year + 1, q.month) if ogni == "anno" else (q.year + 1, 1) if q.month == 12 else (q.year, q.month + 1)
            giorni = (date(anno + (mese == 12), mese % 12 + 1, 1) - timedelta(days=1)).day
            q = q.replace(year=anno, month=mese, day=min(q.microsecond if q.microsecond in (29, 30, 31) else q.day, giorni))
            if q > adesso:
                return q.astimezone(timezone.utc).isoformat()
            continue
        q += timedelta(hours=3) if ogni == "ore" else timedelta(days=7 if ogni == "settimana" else 1)
        if q > adesso and not (ogni == "lavorativi" and q.weekday() >= 5):
            return q.astimezone(timezone.utc).isoformat()


def prossima_volta(p: dict) -> str:
    """Quando suona di nuovo un promemoria che si ripete («» se non si ripete)."""
    ogni = ripetizione(p)
    return _prossima(p["quando"], ogni, fuso_di(str(p.get("username") or ""))) if ogni else ""


def completa(p: dict) -> bool:
    """Segna un promemoria come fatto (o lo sposta alla volta dopo). False se l'ha gia' preso qualcun altro."""
    prossima = prossima_volta(p) or None
    if da_eseguire(p).startswith(_SI_TOLGONO_DOPO):
        prossima = (datetime.now(timezone.utc) + RIPROVA_DOPO).isoformat()
    return _ottieni_backend().prenota(p["id"], p["quando"], prossima)


def crea_di_jack(username: str, testo: str, quando: float) -> dict:
    """Una cosa di Jack (_DI_JACK) da fare al momento `quando` (secondi): non conta tra i promemoria dell'utente."""
    return _ottieni_backend().crea(username, _DA_FARE + testo, datetime.fromtimestamp(quando, timezone.utc).isoformat())


def crea(username: str, testo: str, quando_iso: str, ripeti: str = "", esegui: bool = False,
         fuso: ZoneInfo | None = None) -> dict:
    """fuso = in che fuso leggere un'ora scritta senza fuso («alle 19:05»). Senza, e' l'ora italiana, come sempre:
    cosi' la scrive chi chiama oggi (gli strumenti di Jack dicono al modello «ora italiana», i lavori in sottofondo
    calcolano «tra un minuto» sull'ora italiana). Per un'ora detta nell'ora dell'utente si passa fuso_di(username)."""
    testo = _SEGNI.sub("", (testo or "").strip())[:MAX_TESTO]
    if not testo:
        raise ValueError("Manca il testo del promemoria.")
    if ripeti and ripeti not in _PREFISSI:  # si dice, se no suonava una volta sola e nessuno lo sapeva
        raise ValueError("Questa ripetizione non esiste. Ci sono: " + ", ".join(_PREFISSI) + ".")
    try:
        quando = datetime.fromisoformat(quando_iso)
    except (TypeError, ValueError) as exc:
        raise ValueError("Data/ora non valida: usa il formato AAAA-MM-GGTHH:MM (es. 2026-12-10T09:00).") from exc
    if quando.tzinfo is None:
        quando = quando.replace(tzinfo=fuso or FUSO)  # "alle 19:05" senza altre indicazioni: ora italiana
    # In archivio sempre in UTC: la scadenza si controlla confrontando le stringhe.
    quando = quando.astimezone(timezone.utc)
    if quando <= datetime.now(timezone.utc):
        raise ValueError("La data/ora deve essere nel futuro.")
    if len(elenca(username)) >= MAX_PROMEMORIA_PER_UTENTE:
        raise ValueError(f"Hai già {MAX_PROMEMORIA_PER_UTENTE} promemoria in attesa: elimina qualcuno prima di aggiungerne altri.")
    if esegui and sum(1 for x in elenca(username) if da_eseguire(x)) >= MAX_ATTIVITA:
        raise ValueError(f"Hai già {MAX_ATTIVITA} attività programmate: elimina qualcuna prima.")
    if ripeti in ("mese", "anno"):
        quando = _col_giorno(quando, fuso_di(username))
    testo = _PREFISSI.get(ripeti, "") + (_DA_FARE if esegui else "") + testo
    return _ottieni_backend().crea(username, testo, quando.isoformat())


def elenca(username: str, solo_da_fare: bool = True, anche_di_jack: bool = False) -> list[dict]:
    return [p for p in _ottieni_backend().elenca(username, solo_da_fare) if anche_di_jack or not di_jack(p)]


def elimina(username: str, pid: str) -> bool:
    return _ottieni_backend().elimina(username, pid)


def scaduti() -> list[dict]:
    return _ottieni_backend().scaduti()


def ce_ne_in_attesa() -> bool:
    """C'e' almeno un promemoria (di chiunque) ancora da far suonare: il server non deve dormire."""
    return _ottieni_backend().ce_ne_in_attesa()


def segna_notificato(pid: str) -> None:
    _ottieni_backend().segna_notificato(pid)


def dovuti(username: str) -> list[dict]:
    """Scaduti e non ancora consegnati (nessuna notifica partita): li mostra l'app."""
    adesso = datetime.now(timezone.utc)
    return [p for p in elenca(username) if not da_eseguire(p) and datetime.fromisoformat(p["quando"]) <= adesso]


def ora_locale(quando_iso: str, username: str = "") -> str:
    """Quando suona, scritto per l'utente: nella sua ora se vive fuori dall'Italia (fuso_di), se no in quella italiana."""
    fuso = fuso_di(username) if username else FUSO
    momento = datetime.fromisoformat(quando_iso).astimezone(fuso)
    if fuso.key == FUSO.key:
        return momento.strftime("%d/%m/%Y alle %H:%M (ora italiana)")
    citta = fuso.key.rsplit("/", 1)[-1].replace("_", " ")  # "America/New_York" -> "New York"
    return momento.strftime("%d/%m/%Y alle %H:%M") + f" (ora di {citta})"
