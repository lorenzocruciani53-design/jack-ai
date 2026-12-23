"""File dei progetti di Jack Code.

I file stanno sul server, nel database, divisi per persona e per progetto: Jack li legge e li
scrive con i suoi strumenti, tu li vedi e li modifichi nell'editor. Niente gira sul server:
«Avvia» li esegue nel browser di chi li apre, chiusi in una cornice isolata (vedi static/code.js).
Per questo il pubblico puo' usarlo senza rischi per il server o per gli altri.

Piu' chat dello stesso progetto (e l'utente nell'editor) non si cancellano il lavoro a vicenda: per riscrivere o
eliminare un file bisogna conoscerne la versione di adesso (app/insieme.py). Qui non ci sono copie di sicurezza.
"""
from __future__ import annotations

import io
import re
import threading
import time
import zipfile
from datetime import datetime, timezone

from . import argini, config, insieme, persistenza_locale

MAX_FILE = 300                 # file per progetto
MAX_BYTE_FILE = 300_000        # un file
MAX_BYTE_PROGETTO = 3_000_000  # tutto il progetto
MAX_PERCORSO = 120

_RE_PERCORSO = re.compile(r"^[A-Za-z0-9 _.\-+@()\[\]]+(?:/[A-Za-z0-9 _.\-+@()\[\]]+)*$")


class ErroreCodice(Exception):
    """dati: per la pagina, quando due hanno cambiato lo stesso file ({"conflitto", "da", "quando"})."""

    def __init__(self, messaggio: str = "", /, **dati):
        super().__init__(messaggio)
        self.dati = dati


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalizza(percorso: str) -> str:
    """Percorso relativo pulito ('src/app.js'). Rifiuta '..', percorsi assoluti e nomi strani."""
    p = str(percorso or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    p = re.sub(r"/+", "/", p).strip("/")
    if not p:
        raise ErroreCodice("Manca il nome del file.")
    if len(p) > MAX_PERCORSO:
        raise ErroreCodice("Il nome del file è troppo lungo.")
    parti = p.split("/")
    if any(x in (".", "..") or x.strip() != x or not x for x in parti):
        raise ErroreCodice(f"Nome di file non valido: {p}")
    if len(parti) > 8:
        raise ErroreCodice("Troppe cartelle una dentro l'altra.")
    if not _RE_PERCORSO.match(p):
        raise ErroreCodice(f"Nome di file non valido: {p} (usa lettere, numeri, punti, trattini e /).")
    return p


def _controlla_contenuto(contenuto: str) -> str:
    if not isinstance(contenuto, str):
        raise ErroreCodice("Il contenuto deve essere testo.")
    if "\x00" in contenuto:
        raise ErroreCodice("Jack Code tiene solo file di testo.")
    if len(contenuto.encode("utf-8")) > MAX_BYTE_FILE:
        raise ErroreCodice(f"Il file supera {MAX_BYTE_FILE // 1000} KB.")
    return contenuto


class _BackendMemoria:
    def __init__(self):
        self._file: dict[str, dict] = {}  # "pid\npercorso" -> {pid, username, percorso, contenuto, aggiornato}

    def elenca(self, username: str, pid: str) -> list[dict]:
        return [dict(f) for f in self._file.values() if f["pid"] == pid and f["username"] == username]

    def leggi(self, username: str, pid: str, percorso: str) -> dict | None:
        f = self._file.get(f"{pid}\n{percorso}")
        return dict(f) if f and f["username"] == username else None

    def scrivi(self, username: str, pid: str, percorso: str, contenuto: str) -> None:
        self._file[f"{pid}\n{percorso}"] = {"pid": pid, "username": username, "percorso": percorso,
                                           "contenuto": contenuto, "aggiornato": _ora()}

    def elimina(self, username: str, pid: str, percorso: str) -> bool:
        f = self._file.get(f"{pid}\n{percorso}")
        if not f or f["username"] != username:
            return False
        del self._file[f"{pid}\n{percorso}"]
        return True

    def elimina_progetto(self, username: str, pid: str) -> None:
        for k in [k for k, f in self._file.items() if f["pid"] == pid and f["username"] == username]:
            del self._file[k]


class _BackendSupabase:
    """Tabella file_codice (schema.sql): una riga per file, unica per (project_id, percorso)."""

    def __init__(self, client):
        self.t = lambda: client.table("file_codice")

    @staticmethod
    def _riga(r: dict) -> dict:
        return {"pid": r.get("project_id"), "username": r.get("username"), "percorso": r.get("percorso"),
                "contenuto": r.get("contenuto") or "", "aggiornato": r.get("aggiornato_at")}

    def elenca(self, username: str, pid: str) -> list[dict]:
        resp = self.t().select("*").eq("project_id", pid).eq("username", username).execute()
        return [self._riga(r) for r in resp.data or []]

    def leggi(self, username: str, pid: str, percorso: str) -> dict | None:
        resp = (self.t().select("*").eq("project_id", pid).eq("username", username)
                .eq("percorso", percorso).limit(1).execute())
        return self._riga(resp.data[0]) if resp.data else None

    def scrivi(self, username: str, pid: str, percorso: str, contenuto: str) -> None:
        self.t().upsert({"project_id": pid, "username": username, "percorso": percorso,
                         "contenuto": contenuto, "aggiornato_at": _ora()},
                        on_conflict="project_id,percorso").execute()

    def elimina(self, username: str, pid: str, percorso: str) -> bool:
        resp = (self.t().delete().eq("project_id", pid).eq("username", username)
                .eq("percorso", percorso).execute())
        return bool(resp.data)

    def elimina_progetto(self, username: str, pid: str) -> None:
        self.t().delete().eq("project_id", pid).eq("username", username).execute()


_backend = None
_LUCCHETTI = [threading.RLock() for _ in range(64)]
_VISTI = insieme.Visti()              # cosa ha visto ogni chat
_CAMBIATI: dict[str, tuple] = {}      # file -> (chi, quando, impronta) dell'ultima modifica, finche' il server e' acceso
_AL_LAVORO: dict[str, dict] = {}      # progetto -> chat -> (chi, quando, file cambiati dal piu' recente)
_APPUNTI = threading.Lock()           # per scrivere nei due elenchi qui sopra: valgono per tutti i progetti
RECENTE = 2 * 3600                    # secondi in cui il lavoro di un'altra chat conta ancora come «in corso»
SUBITO = 12_000                       # un file fino a questi caratteri si manda gia' con l'avviso: un passaggio in meno


def altri(pid: str, chi: insieme.Chi | None = None, entro: float = 3600) -> list[dict]:
    """Le altre chat che hanno cambiato file di questo progetto nell'ultima ora."""
    ora, io = time.time(), chi.chat if chi else ""
    voci = [v for c, v in list(_AL_LAVORO.get(pid, {}).items()) if c != io and ora - v[1] < entro]
    return [{"nome": di.nome, "adesso": ora - quando < 180, "quando": insieme.quanto_fa(quando, ora), "file": file[:12]}
            for di, quando, file in sorted(voci, key=lambda v: -v[1])][:8]


def _lucchetto(pid: str):
    """Un progetto alla volta: chi modifica legge e scrive senza che un altro ci metta mano in mezzo."""
    return _LUCCHETTI[hash(pid) % len(_LUCCHETTI)]


def _nome(pid: str, percorso: str) -> str:
    return f"{pid}\n{percorso}"


def _fatto_da(chi: insieme.Chi | None, pid: str, percorso: str, segno: str) -> None:
    nome = _nome(pid, percorso)
    with _APPUNTI:
        _CAMBIATI.pop(nome, None)
        if chi:
            _CAMBIATI[nome] = (chi, time.time(), segno)
        while len(_CAMBIATI) > 5000:
            _CAMBIATI.pop(next(iter(_CAMBIATI)))
        if insieme.una_chat(chi):
            qui = dict(_AL_LAVORO.pop(pid, {}))
            prima = qui.pop(chi.chat, (chi, 0, []))[2]
            qui[chi.chat] = (chi, time.time(), [percorso] + [f for f in prima if f != percorso][:30])
            _AL_LAVORO[pid] = dict(list(qui.items())[-50:])
            while len(_AL_LAVORO) > 1000:
                _AL_LAVORO.pop(next(iter(_AL_LAVORO)))


def _chi_e_stato(pid: str, percorso: str, segno: str, chi: insieme.Chi | None = None) -> dict:
    """Chi ha portato il file alla versione di adesso, e quando."""
    voce = _CAMBIATI.get(_nome(pid, percorso))
    if not voce or voce[2] != segno:
        return {"da": "un'altra chat o l'utente", "quando": "da poco", "chat": ""}
    mia = chi and voce[0].chat == chi.chat
    return {"da": "questa chat" if mia else voce[0].nome, "quando": insieme.quanto_fa(voce[1]), "chat": voce[0].chat}


def _prima_di_riscrivere(pid: str, percorso: str, segno: str, chi: insieme.Chi, corto: bool) -> None:
    """Una chat puo' riscrivere tutto un file solo se lo conosce tutto e se e' ancora come lo conosce lei. corto: insieme
    al «no» riceve gia' il testo di adesso, quindi non le si dice di rileggerlo."""
    problema = _VISTI.problema(chi.chat, _nome(pid, percorso), segno)
    if not problema:
        return
    stato = _chi_e_stato(pid, percorso, segno, chi)
    if problema == "cambiato":
        raise ErroreCodice(f"Non l'ho riscritto: {percorso} e' cambiato dopo che l'hai letto ({stato['da']}, "
                           f"{stato['quando']}) e quelle modifiche andrebbero perse. "
                           f"{'Rifai' if corto else 'Rileggilo e rifai'} solo le tue modifiche sulla versione nuova, con "
                           "modifica_file_progetto.", conflitto="cambiato", **stato)
    if problema == "a_pezzi":
        raise ErroreCodice(f"Non l'ho riscritto: di {percorso} conosci solo una parte e il resto andrebbe perso. "
                           f"{'Riscrivilo tenendo quello che serve' if corto else 'Rileggilo tutto'}, oppure cambia "
                           "solo le righe che servono con modifica_file_progetto.", conflitto="a_pezzi")
    raise ErroreCodice(f"Non l'ho riscritto: {percorso} esiste gia' e in questa chat non l'hai letto. "
                       f"{'Riscrivilo' if corto else 'Leggilo con leggi_file_progetto, poi riscrivilo'} tenendo quello che "
                       "serve, oppure cambia solo le righe che servono con modifica_file_progetto.", conflitto="mai", **stato)


def _b():
    global _backend
    if _backend is None:
        if config.SUPABASE_URL and config.SUPABASE_KEY:
            from supabase import create_client

            _backend = _BackendSupabase(create_client(config.SUPABASE_URL, config.SUPABASE_KEY))
        else:
            _backend = persistenza_locale.collega("codice", _BackendMemoria(), ["_file"])
    return _backend


def _protetto(funzione, *args):
    try:
        return funzione(*args)
    except ErroreCodice:
        raise
    except Exception as exc:  # noqa: BLE001 - es. tabella non ancora creata nel database
        if "file_codice" in str(exc):
            raise ErroreCodice("Jack Code non è ancora pronto su questo server: manca la tabella "
                               "dei file nel database (schema.sql).") from exc
        raise ErroreCodice("Non riesco a raggiungere i file del progetto: riprova tra poco.") from exc


# ------------------------------------------------------------------ operazioni


def elenca(username: str, pid: str) -> list[dict]:
    """[{percorso, byte, aggiornato}] in ordine alfabetico, senza il contenuto."""
    righe = _protetto(_b().elenca, username, pid)
    elenco = [{"percorso": f["percorso"], "byte": len((f["contenuto"] or "").encode("utf-8")),
               "aggiornato": f["aggiornato"]} for f in righe]
    elenco.sort(key=lambda f: f["percorso"].lower())
    return elenco


def leggi(username: str, pid: str, percorso: str) -> str:
    percorso = normalizza(percorso)
    f = _protetto(_b().leggi, username, pid, percorso)
    if f is None:
        raise ErroreCodice(f"Il file {percorso} non esiste.")
    return f["contenuto"]


def leggi_per_jack(username: str, pid: str, percorso: str, chi: insieme.Chi | None = None, limite: int = 60_000) -> str:
    """Il file con i numeri di riga, come lo vede Jack. Si segna quali righe ne ha viste questa chat."""
    percorso = normalizza(percorso)
    testo = leggi(username, pid, percorso)
    righe = testo.split("\n")
    numerato = "\n".join(f"{i + 1:>4}| {r}" for i, r in enumerate(righe))
    viste = len(righe)
    if len(numerato) > limite:
        numerato = numerato[:limite]
        viste = numerato.count("\n")
        numerato += "\n… (file lungo: il resto non e' mostrato)"
    if chi:
        _VISTI.letto(chi.chat, _nome(pid, percorso), insieme.impronta(testo), 1, viste, len(righe))
    return f"{percorso} ({len(righe)} righe; i numeri a sinistra NON fanno parte del file):\n{numerato}"


def tutti(username: str, pid: str) -> dict[str, str]:
    """{percorso: contenuto} di tutto il progetto (per l'anteprima e per lo zip)."""
    return {f["percorso"]: f["contenuto"] for f in _protetto(_b().elenca, username, pid)}


def scrivi(username: str, pid: str, percorso: str, contenuto: str, chi: insieme.Chi | None = None,
           vista: str | None = None, base: str | None = None, forza: bool = False, tieni: str = "") -> dict:
    """Crea un file o lo riscrive tutto. chi: la chat che scrive (deve conoscere la versione di adesso). Per l'editor,
    vista: l'impronta della versione che ha aperto l'utente ("" = un file nuovo); base: il testo di quella versione, per
    unire da soli le sue modifiche e quelle arrivate intanto; tieni: quali restano dove le righe sono le stesse («mie» o
    «altre»). forza: l'utente sa che e' cambiato e vuole la sua, tutta."""
    percorso = normalizza(percorso)
    contenuto = _controlla_contenuto(contenuto)
    with _lucchetto(pid):
        file = tutti(username, pid)
        attuale, unito = file.get(percorso), False
        segno = "" if attuale is None else insieme.impronta(attuale)
        if attuale is not None and attuale == contenuto:
            if chi:
                _VISTI.scritto(chi.chat, _nome(pid, percorso), segno)
            return {"percorso": percorso, "nuovo": False, "righe": contenuto.count("\n") + 1, "impronta": segno}
        if vista is not None:
            if vista != segno and not forza:
                stato = _chi_e_stato(pid, percorso, segno, chi)
                if attuale is None:
                    raise ErroreCodice(f"{percorso} non c'è più: l'ha eliminato o rinominato {stato['da']}.",
                                       conflitto="eliminato", **stato)
                if not vista:
                    raise ErroreCodice(f"{percorso} esiste già.", conflitto="esiste", **stato)
                uniti = insieme.unisci(base, contenuto, attuale, tieni) if base is not None else None
                if uniti is None:
                    raise ErroreCodice(f"{percorso} è cambiato mentre lo modificavi ({stato['da']}, {stato['quando']}).",
                                       conflitto="cambiato", testo=attuale, impronta=segno, **stato,
                                       scontri=insieme.scontri(base, contenuto, attuale) if base is not None else [])
                contenuto, unito = _controlla_contenuto(uniti), True
        elif insieme.una_chat(chi) and attuale and not forza:
            corto = len(attuale) <= SUBITO
            try:
                _prima_di_riscrivere(pid, percorso, segno, chi, corto)
            except ErroreCodice as exc:
                if corto:
                    exc.dati["adesso"] = leggi_per_jack(username, pid, percorso, chi)
                raise
        esistenti = {f: len(c.encode("utf-8")) for f, c in file.items()}
        if percorso not in esistenti and len(esistenti) >= MAX_FILE:
            raise ErroreCodice(f"Il progetto ha già {MAX_FILE} file: eliminane qualcuno.")
        if any(p.startswith(percorso + "/") for p in esistenti):
            raise ErroreCodice(f"{percorso} è già una cartella.")
        if any(percorso.startswith(p + "/") for p in esistenti):
            raise ErroreCodice("Una parte del percorso è già un file.")
        pesa = len(contenuto.encode("utf-8"))
        if sum(b for p, b in esistenti.items() if p != percorso) + pesa > MAX_BYTE_PROGETTO:
            raise ErroreCodice(f"Il progetto supererebbe {MAX_BYTE_PROGETTO // 1_000_000} MB.")
        _protetto(_b().scrivi, username, pid, percorso, contenuto)
        argini.NEL_DATABASE.somma(max(0, pesa - esistenti.get(percorso, 0)), username)  # solo quanto cresce: l'editor salva di continuo
        argini.riscritto(pesa)
        nuovo_segno = insieme.impronta(contenuto)
        if chi:
            _VISTI.scritto(chi.chat, _nome(pid, percorso), nuovo_segno)
        _fatto_da(chi, pid, percorso, nuovo_segno)
    return {"percorso": percorso, "nuovo": attuale is None, "righe": contenuto.count("\n") + 1, "impronta": nuovo_segno,
            "righe_prima": (attuale or "").count("\n") + 1 if attuale else 0,
            **({"unito": True, "testo": contenuto} if unito else {})}


def modifica(username: str, pid: str, percorso: str, vecchio: str, nuovo: str, chi: insieme.Chi | None = None) -> dict:
    """Sostituisce un pezzo di testo che deve comparire una volta sola. Vale sulla versione di adesso: cio' che ci hanno
    messo intanto altre chat o l'utente resta («intanto» dice chi)."""
    percorso = normalizza(percorso)
    with _lucchetto(pid):
        testo = leggi(username, pid, percorso)
        segno, nome = insieme.impronta(testo), _nome(pid, percorso)
        if not vecchio:
            raise ErroreCodice("Indica il testo da sostituire.")
        volte = testo.count(vecchio)
        if volte == 0:
            intanto = ""
            if chi and _VISTI.problema(chi.chat, nome, segno) == "cambiato":
                stato = _chi_e_stato(pid, percorso, segno, chi)
                intanto = f" È cambiato dopo che l'hai letto ({stato['da']}, {stato['quando']})."
            raise ErroreCodice("Il testo da sostituire non c'è nel file: rileggilo e riprova con il testo esatto." + intanto)
        if volte > 1:
            raise ErroreCodice(f"Il testo da sostituire compare {volte} volte: allargalo finché è unico.")
        di_prima = _chi_e_stato(pid, percorso, segno, chi)
        risultato = testo.replace(vecchio, nuovo, 1)
        esito = scrivi(username, pid, percorso, risultato)
        if chi:
            _fatto_da(chi, pid, percorso, esito["impronta"])
            if _VISTI.modificato(chi.chat, nome, segno, esito["impronta"]):
                esito["intanto"] = di_prima
    return esito


def elimina(username: str, pid: str, percorso: str, chi: insieme.Chi | None = None) -> None:
    """Con «chi», un file che qualcun altro ha appena cambiato si elimina solo dopo averlo guardato."""
    percorso = normalizza(percorso)
    nome = _nome(pid, percorso)
    with _lucchetto(pid):
        if chi:
            segno = insieme.impronta(leggi(username, pid, percorso))
            stato, voce = _chi_e_stato(pid, percorso, segno, chi), _CAMBIATI.get(nome)
            problema = _VISTI.problema(chi.chat, nome, segno)
            di_altri = voce and voce[0].chat != chi.chat and time.time() - voce[1] < RECENTE
            if problema == "cambiato" or (problema == "mai" and di_altri):
                raise ErroreCodice(f"Non l'ho eliminato: {percorso} è cambiato e non l'hai visto ({stato['da']}, "
                                   f"{stato['quando']}). Leggilo: se va eliminato lo stesso, ripeti.",
                                   conflitto="cambiato", **stato)
            _VISTI.dimentica(chi.chat, nome)
        if not _protetto(_b().elimina, username, pid, percorso):
            raise ErroreCodice(f"Il file {percorso} non esiste.", conflitto="eliminato")
        _fatto_da(chi, pid, percorso, "")


def rinomina(username: str, pid: str, da: str, a: str) -> str:
    da, a = normalizza(da), normalizza(a)
    if da == a:
        return a
    with _lucchetto(pid):
        contenuto = leggi(username, pid, da)
        if _protetto(_b().leggi, username, pid, a) is not None:
            raise ErroreCodice(f"Esiste già un file {a}.")
        scrivi(username, pid, a, contenuto)
        elimina(username, pid, da)
    return a


def elimina_progetto(username: str, pid: str) -> None:
    try:
        _b().elimina_progetto(username, pid)
    except Exception:  # noqa: BLE001 - con Supabase ci pensa gia' «on delete cascade»
        pass


def zip_progetto(username: str, pid: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for percorso, contenuto in sorted(tutti(username, pid).items()):
            z.writestr(percorso, contenuto)
    return buf.getvalue()


def schema(username: str, pid: str, limite: int = 80) -> str:
    """Elenco breve dei file, da dare a Jack all'inizio di ogni messaggio."""
    elenco = elenca(username, pid)
    if not elenco:
        return "(il progetto è vuoto)"
    righe = [f"- {f['percorso']} ({f['byte']} byte)" for f in elenco[:limite]]
    if len(elenco) > limite:
        righe.append(f"- … e altri {len(elenco) - limite} file")
    return "\n".join(righe)
