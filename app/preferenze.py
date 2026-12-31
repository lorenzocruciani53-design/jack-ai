"""Preferenze dell'utente che cambiano il comportamento di Jack (le "funzioni" attive,
i siti che puo' leggere, lo stile delle risposte). Sono legate all'account, quindi
valgono su ogni dispositivo. L'aspetto grafico invece sta nel browser (aspetto.js).

Stesso schema a doppio backend delle altre tabelle: Supabase se configurato, altrimenti
memoria (con salvataggio su file in uso locale, vedi persistenza_locale).
"""
from __future__ import annotations

import contextlib
import copy
import json
import threading
import re
from pathlib import Path

from . import argini, config, paesi, persistenza_locale

PREDEFINITE: dict = {
    "ricerca_web": True,        # Jack puo' cercare su Internet
    "leggi_link": True,         # Jack puo' aprire e leggere i link che gli dai
    "immagini_video": True,     # Jack puo' generare immagini e video
    "memoria": True,            # Jack ricorda fatti su di te tra una chat e l'altra
    "cerca_chat": True,         # Jack puo' cercare nelle tue chat passate
    "siti_consentiti": [],      # se non vuoto, Jack legge i link solo di questi siti
    "stile_risposte": "equilibrato",  # breve | equilibrato | dettagliato
    "istruzioni_personali": "",  # "come vuoi che ti risponda": testo libero aggiunto alle istruzioni di Jack
    "nome_completo": "",        # il tuo nome, solo per l'intestazione dell'account (Jack non lo usa per parlarti)
    "nome_preferito": "",       # come vuoi che Jack ti chiami in chat (se vuoto, usa il nome utente)
    "foto_profilo": "",         # foto del profilo, come immagine data-URL (jpeg/png/webp), vuota se non impostata
    "icona_app": "atomo",       # icona dell'app (scheda del browser, app installata): vedi ICONE_APP
    "voce": "it-IT-IsabellaNeural",  # voce con cui Jack parla nella conversazione vocale (vedi app/voce.py)
    "velocita_voce": "normale",  # lenta | normale | veloce
    "tono": "",                 # "" (decide Jack) | amichevole | formale
    "usi": [],                  # a cosa serve Jack: vedi USI
    "lingua": "",               # lingua delle risposte: "" (quella in cui scrivi) o una di LINGUE
    "backup_settimanale": False,  # ogni settimana una copia dei propri dati all'email dell'account (app/backup.py)
    "proattivo": True,          # Jack si fa vivo da solo (app/proattivo.py), al massimo una volta al giorno
    "pro_compleanni": True,     # ...per compleanni e anniversari che ricorda
    "pro_eventi": True,         # ...per chiedere com'e' andata un impegno
    "pro_benessere": False,     # ...se il diario dice che dormi poco o sei giu' (dati sulla salute: solo se lo accendi tu)
    "pro_progetti": True,       # ...per i progetti: li ricontrolla da solo, e avvisa di un errore nuovo o di una scadenza
    "pro_domenica": True,       # ...la domenica sera, con la settimana che arriva
    "lingua_app": "",           # lingua dell'interfaccia (vedi static/lingua.js): email, notifiche e prime frasi di Jack
    "paese": "",                # dove vive l'utente (codice ISO, es. "IT"): tasse, documenti, numeri utili, valuta (app/paesi.py)
    "fuso": "",                 # fuso orario del suo dispositivo (es. "Europe/Rome"), per «oggi» e «stasera»
}
# Le 50 lingue di Jack (stesse di static/lingua.js e scripts/traduci_lingue.py), col nome per le istruzioni.
LINGUE = {"it": "italiano", "en": "inglese", "es": "spagnolo", "fr": "francese", "de": "tedesco", "pt": "portoghese",
          "ro": "rumeno", "uk": "ucraino", "ar": "arabo", "zh": "cinese (semplificato)", "ja": "giapponese",
          "ko": "coreano", "hi": "hindi", "bn": "bengalese", "ru": "russo", "tr": "turco", "pl": "polacco",
          "nl": "olandese", "sv": "svedese", "no": "norvegese", "da": "danese", "fi": "finlandese", "el": "greco",
          "cs": "ceco", "sk": "slovacco", "hu": "ungherese", "bg": "bulgaro", "hr": "croato", "sr": "serbo",
          "sl": "sloveno", "he": "ebraico", "fa": "persiano", "ur": "urdu", "id": "indonesiano", "ms": "malese",
          "th": "thailandese", "vi": "vietnamita", "fil": "filippino", "sw": "swahili", "ta": "tamil", "te": "telugu",
          "mr": "marathi", "gu": "gujarati", "kn": "kannada", "ml": "malayalam", "pa": "punjabi", "ca": "catalano",
          "lt": "lituano", "lv": "lettone", "et": "estone"}
TONI = ("", "amichevole", "formale")
USI = {
    "studio": "studiare e capire argomenti di scuola o universita'",
    "lavoro": "lavoro: email, documenti, organizzazione",
    "scrittura": "scrivere testi, post e storie",
    "programmazione": "programmare e capire il codice",
    "quotidiano": "la vita di tutti i giorni: idee, consigli, ricette, viaggi",
}
STILI = ("breve", "equilibrato", "dettagliato")
# Le icone sono quelle generate da scripts/crea_icone_app.py: valida se il file esiste.
_CARTELLA_ICONE = Path(__file__).resolve().parent.parent / "static" / "icons" / "app"
ICONE_APP = tuple(sorted(f.name[:-8] for f in _CARTELLA_ICONE.glob("*-192.png"))) or ("atomo",)
MAX_ISTRUZIONI = 1500
MAX_NOME = 80
MAX_NOME_PREFERITO = 40
MAX_FOTO_PROFILO = 300_000  # ~300 KB: basta per un'anteprima piccola, niente upload pesanti
_RE_FOTO_PROFILO = re.compile(r"^data:image/(png|jpeg|jpg|webp);base64,")
_BOOLEANE = (
    "ricerca_web", "leggi_link", "immagini_video", "memoria", "cerca_chat", "backup_settimanale",
    "proattivo", "pro_compleanni", "pro_eventi", "pro_benessere", "pro_domenica", "pro_progetti",
)
_RE_DOMINIO = re.compile(r"^(?=.{3,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")


def normalizza_dominio(testo: str) -> str:
    """'https://www.Esempio.it/pagina' -> 'esempio.it'. Stringa vuota se non e' un sito valido."""
    t = (testo or "").strip().lower()
    t = re.sub(r"^[a-z]+://", "", t)
    t = t.split("/")[0].split("?")[0].split("#")[0].split(":")[0]
    if t.startswith("www."):
        t = t[4:]
    return t if _RE_DOMINIO.match(t) else ""


def valida(parziale: dict) -> tuple[dict, str | None]:
    """Tiene solo i campi noti e validi. Ritorna (campi_puliti, errore)."""
    puliti: dict = {}
    for chiave in _BOOLEANE:
        if chiave in parziale:
            if not isinstance(parziale[chiave], bool):
                return {}, f"Valore non valido per {chiave}."
            puliti[chiave] = parziale[chiave]
    if "stile_risposte" in parziale:
        if parziale["stile_risposte"] not in STILI:
            return {}, "Stile delle risposte non valido."
        puliti["stile_risposte"] = parziale["stile_risposte"]
    if "istruzioni_personali" in parziale:
        t = parziale["istruzioni_personali"]
        if not isinstance(t, str) or len(t) > MAX_ISTRUZIONI:
            return {}, f"Le istruzioni personali possono avere al massimo {MAX_ISTRUZIONI} caratteri."
        puliti["istruzioni_personali"] = t.strip()
    if "nome_completo" in parziale:
        t = parziale["nome_completo"]
        if not isinstance(t, str) or len(t) > MAX_NOME:
            return {}, f"Il nome completo può avere al massimo {MAX_NOME} caratteri."
        puliti["nome_completo"] = t.strip()
    if "nome_preferito" in parziale:
        t = parziale["nome_preferito"]
        if not isinstance(t, str) or len(t) > MAX_NOME_PREFERITO:
            return {}, f"Il nome può avere al massimo {MAX_NOME_PREFERITO} caratteri."
        puliti["nome_preferito"] = t.strip()
    if "foto_profilo" in parziale:
        t = parziale["foto_profilo"]
        if not isinstance(t, str):
            return {}, "Foto del profilo non valida."
        if t and (len(t) > MAX_FOTO_PROFILO or not _RE_FOTO_PROFILO.match(t)):
            return {}, "La foto deve essere un'immagine (jpeg/png/webp) piccola (meno di circa 300 KB)."
        puliti["foto_profilo"] = t
    if "voce" in parziale:
        from .voce import VOCI_SOSTITUITE, VOCI_VALIDE

        scelta = VOCI_SOSTITUITE.get(parziale["voce"], parziale["voce"])
        if scelta not in VOCI_VALIDE:
            return {}, "Voce non valida."
        puliti["voce"] = scelta
    if "velocita_voce" in parziale:
        if parziale["velocita_voce"] not in ("lenta", "normale", "veloce"):
            return {}, "Velocità della voce non valida."
        puliti["velocita_voce"] = parziale["velocita_voce"]
    if "tono" in parziale:
        if parziale["tono"] not in TONI:
            return {}, "Tono non valido."
        puliti["tono"] = parziale["tono"]
    if "lingua" in parziale:
        if parziale["lingua"] not in ("", *LINGUE):
            return {}, "lingua non valida"
        puliti["lingua"] = parziale["lingua"]
    if "lingua_app" in parziale:
        if parziale["lingua_app"] not in ("", *LINGUE):
            return {}, "lingua non valida"
        puliti["lingua_app"] = parziale["lingua_app"]
    if "paese" in parziale:
        codice = str(parziale["paese"] or "").upper()
        if codice and not paesi.valido(codice):
            return {}, "Paese non valido."
        puliti["paese"] = codice
    if "fuso" in parziale:
        fuso = str(parziale["fuso"] or "")
        if fuso and not paesi.fuso_valido(fuso):
            return {}, "Fuso orario non valido."
        puliti["fuso"] = fuso
    if "usi" in parziale:
        elenco = parziale["usi"]
        if not isinstance(elenco, list) or any(u not in USI for u in elenco):
            return {}, "Scelta non valida."
        puliti["usi"] = list(dict.fromkeys(elenco))
    if "icona_app" in parziale:
        if parziale["icona_app"] not in ICONE_APP:
            return {}, "Icona dell'app non valida."
        puliti["icona_app"] = parziale["icona_app"]
    if "siti_consentiti" in parziale:
        elenco = parziale["siti_consentiti"]
        if not isinstance(elenco, list) or len(elenco) > 50:
            return {}, "Elenco dei siti non valido (massimo 50)."
        domini = []
        for voce in elenco:
            d = normalizza_dominio(str(voce))
            if not d:
                return {}, f"'{voce}' non sembra un sito valido (esempio: wikipedia.org)."
            if d not in domini:
                domini.append(d)
        puliti["siti_consentiti"] = domini
    return puliti, None


def dominio_consentito(host: str, consentiti: list[str]) -> bool:
    """True se l'elenco e' vuoto (tutti i siti) o se host coincide con un sito dell'elenco
    o ne e' un sottodominio (it.wikipedia.org e' ok se c'e' wikipedia.org)."""
    if not consentiti:
        return True
    host = (host or "").lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in consentiti)


class _BackendMemoria:
    def __init__(self):
        self._dati: dict[str, dict] = {}

    def leggi(self, username: str) -> dict:
        return dict(self._dati.get(username, {}))

    def scrivi(self, username: str, dati: dict) -> None:
        argini.riscritto(len(json.dumps(dati, default=str)))
        self._dati[username] = dict(dati)

    def elimina(self, username: str) -> None:
        self._dati.pop(username, None)

    def con_attivo(self, chiave: str) -> list[str]:
        return [u for u, d in self._dati.items() if d.get(chiave) is True]

    def abbonamenti(self) -> list[dict]:
        return [d["_abbonamento"] for d in self._dati.values() if isinstance(d.get("_abbonamento"), dict)]

    def gratis_attivi(self, giorno: str) -> int:
        return sum(1 for d in self._dati.values()
                   if isinstance(d.get("_crediti"), dict) and d["_crediti"].get("giorno") == giorno
                   and d["_crediti"].get("piano") in _SULLE_GRATUITE)


_SULLE_GRATUITE = ("gratis", "gratis_gradini", "plus_prova")   # chi usa le quote gratuite di tutti: Gratis, e la prova finche' Plus non si vende (crediti.py)


class _BackendSupabase:
    def __init__(self, client):
        self.client = client

    def leggi(self, username: str) -> dict:
        r = self.client.table("preferenze_utente").select("dati").eq("username", username).limit(1).execute()
        return dict(r.data[0]["dati"]) if r.data else {}

    def scrivi(self, username: str, dati: dict) -> None:
        argini.riscritto(len(json.dumps(dati, default=str)))
        self.client.table("preferenze_utente").upsert({"username": username, "dati": dati}).execute()

    def elimina(self, username: str) -> None:
        self.client.table("preferenze_utente").delete().eq("username", username).execute()

    def con_attivo(self, chiave: str) -> list[str]:
        righe = self.client.table("preferenze_utente").select("username").eq(f"dati->>{chiave}", "true").execute().data
        return [r["username"] for r in righe or []]

    def abbonamenti(self) -> list[dict]:
        # Solo quel pezzo della riga, e solo di chi ce l'ha. A blocchi: una lettura sola si ferma a mille righe.
        trovati, blocco = [], 1000
        while True:
            righe = (self.client.table("preferenze_utente").select("username, ab:dati->_abbonamento").not_.is_("dati->_abbonamento", "null")
                     .order("username").range(len(trovati), len(trovati) + blocco - 1).execute().data or [])
            trovati += righe
            if len(righe) < blocco:
                return [r["ab"] for r in trovati if isinstance(r.get("ab"), dict)]

    def gratis_attivi(self, giorno: str) -> int:
        # Solo il conto (count), nessuna riga: una lettura piccola anche con migliaia di utenti.
        r = (self.client.table("preferenze_utente").select("username", count="exact")
             .eq("dati->_crediti->>giorno", giorno).in_("dati->_crediti->>piano", list(_SULLE_GRATUITE)).limit(1).execute())
        return int(r.count or 0)


_backend = None


def _ottieni_backend():
    global _backend
    if _backend is not None:
        return _backend
    if config.SUPABASE_URL and config.SUPABASE_KEY:
        from supabase import create_client

        from .cache_breve import Cache

        # Si rilegge tante volte per messaggio: qualche secondo di memoria evita i viaggi in rete.
        # scrivi/elimina toccano solo la riga di quell'utente: buttano solo la sua memoria, non quella di tutti.
        _backend = Cache(_BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY)), {"leggi"},
                         scritture_per_chiave={"scrivi", "elimina"}, passanti={"con_attivo", "gratis_attivi", "abbonamenti"})
    else:
        _backend = persistenza_locale.collega("preferenze", _BackendMemoria(), ["_dati"])
    return _backend


def ottieni(username: str) -> dict:
    """Le preferenze complete (quelle salvate sopra alle predefinite)."""
    completa = {**PREDEFINITE, "siti_consentiti": [], "usi": []}
    if username:
        salvate = _ottieni_backend().leggi(username)
        completa.update({k: (list(v) if isinstance(v, list) else v) for k, v in salvate.items() if k in PREDEFINITE})
    if completa["icona_app"] not in ICONE_APP:  # icona tolta dalla raccolta
        completa["icona_app"] = "atomo"
    from .voce import voce_valida  # voci tolte: si mostra quella che si sente davvero

    completa["voce"] = voce_valida(completa.get("voce"))
    # Ricerca, link e immagini non si spengono piu' dalle Impostazioni (sezione Funzioni tolta):
    # sempre attive, anche per chi le aveva spente prima, cosi' nessuno resta bloccato.
    completa.update(ricerca_web=True, leggi_link=True, immagini_video=True, siti_consentiti=[])
    return completa


# Una sola scrittura alla volta PER UTENTE: la riga e' unica, due salvataggi insieme si cancellerebbero. Prima la
# serratura era una per tutto il server: mentre uno scriveva (due viaggi fino al database) aspettavano tutti gli altri.
_guardia = threading.Lock()
_serrature: dict[str, list] = {}  # utente -> [serratura, quanti la stanno usando o aspettando]
_in_mano = threading.local()      # gli utenti di cui questo thread tiene gia' chiusa la serratura


@contextlib.contextmanager
def _serratura_di(username: str):
    """La serratura di quell'utente. Si toglie dall'elenco quando non serve piu' a nessuno: la memoria non cresce.
    Non e' rientrante: una scrittura fatta DENTRO un'altra scrittura dello stesso utente (per esempio dalla funzione
    passata ad aggiorna_interni) resterebbe ferma per sempre, e un thread alla volta si fermerebbe tutto il server.
    Meglio un errore chiaro subito, che si vede nei log e si corregge."""
    mie = getattr(_in_mano, "utenti", None)
    if mie is None:
        mie = _in_mano.utenti = set()
    if username in mie:
        raise RuntimeError(f"preferenze: scrittura dentro un'altra scrittura dello stesso utente ({username!r})")
    with _guardia:
        voce = _serrature.setdefault(username, [threading.Lock(), 0])
        voce[1] += 1
    try:
        with voce[0]:
            mie.add(username)
            try:
                yield
            finally:
                mie.discard(username)
    finally:
        with _guardia:
            voce[1] -= 1
            if voce[1] <= 0 and _serrature.get(username) is voce:
                del _serrature[username]


def interni(username: str) -> dict:
    """I dati di servizio salvati accanto alle preferenze (chiavi che iniziano per "_")."""
    return {k: v for k, v in _ottieni_backend().leggi(username).items() if k.startswith("_")}


def aggiorna_interni(username: str, funzione) -> None:
    with _serratura_di(username):
        dati = dict(_ottieni_backend().leggi(username))
        prima = copy.deepcopy(dati)
        funzione(dati)
        if dati == prima:  # niente di cambiato: nessuna scrittura (un viaggio al database e tutta la riga risparmiati)
            return
        _ottieni_backend().scrivi(username, dati)


def imposta(username: str, parziale: dict) -> tuple[dict, str | None]:
    puliti, errore = valida(parziale)
    if errore:
        return ottieni(username), errore
    with _serratura_di(username):
        attuali = dict(_ottieni_backend().leggi(username))
        attuali.update(puliti)
        _ottieni_backend().scrivi(username, attuali)
    return ottieni(username), None


def utenti_con(chiave: str) -> list[str]:
    """Gli utenti che hanno acceso una funzione (es. il backup settimanale): una sola lettura, solo quei nomi."""
    if chiave not in (*_BOOLEANE, "_avvisami_plus"):  # il secondo e' un segno interno (avvisami.py)
        return []
    return _ottieni_backend().con_attivo(chiave)


def abbonamenti() -> list[dict]:
    """Gli abbonamenti salvati di tutti, anche quelli finiti (abbonati.py)."""
    return _ottieni_backend().abbonamenti()


def gratis_attivi(giorno: str) -> int:
    """Quanti con Gratis, o in prova prima che Plus si venda, hanno scritto almeno un messaggio quel giorno (crediti.py segna il giorno a ogni messaggio)."""
    return _ottieni_backend().gratis_attivi(giorno)


def elimina_tutto(username: str) -> None:
    """Account eliminato: via preferenze e dati di servizio (dispositivi, ore, novita')."""
    with _serratura_di(username):
        _ottieni_backend().elimina(username)


def azzera(username: str) -> None:
    """Torna alle preferenze predefinite; dispositivi e ore di utilizzo restano."""
    with _serratura_di(username):  # come ogni altra scrittura: se no un salvataggio nello stesso istante andava perso
        tenuti = interni(username)
        # Una scrittura sola, che sostituisce tutta la riga. Prima si cancellava la riga e poi si riscriveva: se la
        # seconda chiamata non riusciva sparivano piano, crediti, abbonamento e due passaggi, e in mezzo, per un
        # attimo, la riga non c'era (un dispositivo appena scollegato risultava di nuovo valido).
        if tenuti:
            _ottieni_backend().scrivi(username, tenuti)
        else:
            _ottieni_backend().elimina(username)
