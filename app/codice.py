"""File dei progetti di Jack Code.

I file stanno sul server, nel database, divisi per persona e per progetto: Jack li legge e li
scrive con i suoi strumenti, tu li vedi e li modifichi nell'editor. Niente gira sul server:
«Avvia» li esegue nel browser di chi li apre, chiusi in una cornice isolata (vedi static/code.js).
Per questo il pubblico puo' usarlo senza rischi per il server o per gli altri.
"""
from __future__ import annotations

import io
import re
import threading
import zipfile
from datetime import datetime, timezone

from . import config, persistenza_locale

MAX_FILE = 300                 # file per progetto
MAX_BYTE_FILE = 300_000        # un file
MAX_BYTE_PROGETTO = 3_000_000  # tutto il progetto
MAX_PERCORSO = 120

_RE_PERCORSO = re.compile(r"^[A-Za-z0-9 _.\-+@()\[\]]+(?:/[A-Za-z0-9 _.\-+@()\[\]]+)*$")


class ErroreCodice(Exception):
    pass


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
_lock = threading.Lock()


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


def tutti(username: str, pid: str) -> dict[str, str]:
    """{percorso: contenuto} di tutto il progetto (per l'anteprima e per lo zip)."""
    return {f["percorso"]: f["contenuto"] for f in _protetto(_b().elenca, username, pid)}


def scrivi(username: str, pid: str, percorso: str, contenuto: str) -> dict:
    percorso = normalizza(percorso)
    contenuto = _controlla_contenuto(contenuto)
    with _lock:
        esistenti = {f["percorso"]: f["byte"] for f in elenca(username, pid)}
        if percorso not in esistenti and len(esistenti) >= MAX_FILE:
            raise ErroreCodice(f"Il progetto ha già {MAX_FILE} file: eliminane qualcuno.")
        if any(p.startswith(percorso + "/") for p in esistenti):
            raise ErroreCodice(f"{percorso} è già una cartella.")
        if any(percorso.startswith(p + "/") for p in esistenti):
            raise ErroreCodice("Una parte del percorso è già un file.")
        totale = sum(b for p, b in esistenti.items() if p != percorso) + len(contenuto.encode("utf-8"))
        if totale > MAX_BYTE_PROGETTO:
            raise ErroreCodice(f"Il progetto supererebbe {MAX_BYTE_PROGETTO // 1_000_000} MB.")
        nuovo = percorso not in esistenti
        _protetto(_b().scrivi, username, pid, percorso, contenuto)
    return {"percorso": percorso, "nuovo": nuovo, "righe": contenuto.count("\n") + 1}


def modifica(username: str, pid: str, percorso: str, vecchio: str, nuovo: str) -> dict:
    """Sostituisce un pezzo di testo che deve comparire una volta sola."""
    testo = leggi(username, pid, percorso)
    if not vecchio:
        raise ErroreCodice("Indica il testo da sostituire.")
    volte = testo.count(vecchio)
    if volte == 0:
        raise ErroreCodice("Il testo da sostituire non c'è nel file: rileggilo e riprova con il testo esatto.")
    if volte > 1:
        raise ErroreCodice(f"Il testo da sostituire compare {volte} volte: allargalo finché è unico.")
    return scrivi(username, pid, percorso, testo.replace(vecchio, nuovo, 1))


def elimina(username: str, pid: str, percorso: str) -> None:
    percorso = normalizza(percorso)
    if not _protetto(_b().elimina, username, pid, percorso):
        raise ErroreCodice(f"Il file {percorso} non esiste.")


def rinomina(username: str, pid: str, da: str, a: str) -> str:
    da, a = normalizza(da), normalizza(a)
    if da == a:
        return a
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
