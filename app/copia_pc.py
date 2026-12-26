"""Jack Code, sessione temporanea (gira sul PC): si lavora su una copia della cartella, e alla fine si applica o si butta via.

La copia sta in <cartella utente>/.jack-temporanee/<numero>/<nome>: non in Documenti, che con OneDrive finirebbe in rete. Accanto, in
copia.json, com'era ogni file quando e' nata: serve a dire che cosa e' cambiato qui e che cosa, intanto, nel progetto vero.
Non si copiano le cartelle che si rifanno da sole (node_modules, .venv, build) ne' .git: da una copia non si pubblica niente."""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import time
from pathlib import Path

from . import insieme, pc_strumenti

MASSIMO_FILE = 20_000
MASSIMO_BYTE = 500 * 2**20
VECCHIA = 8 * 86400      # secondi: oltre non la rivuole piu' nessuno (la durata piu' lunga di una chat temporanea e' 7 giorni)
_APPUNTI = "copia.json"


def _base() -> Path:
    return pc_strumenti._casa() / ".jack-temporanee"


def _segno(p: Path) -> str:
    h = hashlib.sha1()
    with p.open("rb") as f:
        while pezzo := f.read(2**20):
            h.update(pezzo)
    return h.hexdigest()


def _file(radice: Path):
    """(percorso relativo, file) di tutto quello che si copia. I collegamenti no: porterebbero fuori dalla cartella."""
    for qui, cartelle, nomi in os.walk(radice):
        cartelle[:] = [c for c in cartelle if c.lower() not in pc_strumenti.IGNORATE and not Path(qui, c).is_symlink()
                       and not getattr(Path(qui, c), "is_junction", lambda: False)()]
        for n in nomi:
            p = Path(qui, n)
            if not p.is_symlink() and p.is_file():
                yield p.relative_to(radice).as_posix(), p


def _la_copia(cartella: str) -> tuple[Path, Path, dict]:
    """(la cartella della copia, quella che la contiene, i suoi appunti). Solo le copie: qui poi si cancella."""
    p, base = Path(str(cartella or "")).resolve(), _base().resolve()
    if p.parent.parent != base or not re.fullmatch(r"[0-9a-f]{16}", p.parent.name):
        raise pc_strumenti.ErrorePC("Questa non e' la copia di una sessione temporanea.")
    try:
        appunti = json.loads((p.parent / _APPUNTI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise pc_strumenti.ErrorePC("Questa copia non c'e' piu' su questo computer.", sparita=True) from None
    return p, p.parent, appunti


def _via(casa: Path, copia: Path | None) -> bool:
    """Cancella la copia, le sue copie di sicurezza, e ferma quello che ci girava dentro."""
    if copia is not None:
        try:
            from . import attivita
            attivita.ferma_in(copia)
        except Exception:  # noqa: BLE001 - quello che non si ferma tiene occupato qualche file: si ritenta la prossima volta
            pass
        shutil.rmtree(pc_strumenti._cartella_copie(copia), ignore_errors=True)

    def forza(funzione, percorso, _errore):   # i file di sola lettura su Windows non si cancellano senza questo
        try:
            os.chmod(percorso, 0o700)
            funzione(percorso)
        except OSError:
            pass
    for _ in range(3):
        shutil.rmtree(casa, onerror=forza)
        if not casa.exists():
            return True
        time.sleep(0.4)
    return False


def _pulisci() -> None:
    try:
        for casa in _base().iterdir():
            appunti = casa / _APPUNTI
            if re.fullmatch(r"[0-9a-f]{16}", casa.name) and time.time() - (appunti if appunti.exists() else casa).stat().st_mtime > VECCHIA:
                dentro = next((x for x in casa.iterdir() if x.is_dir()), None)
                _via(casa, dentro)
    except OSError:
        pass


def crea(origine: str, nome: str = "") -> dict:
    """Una copia di `origine` in cui lavorare; senza origine, una cartella vuota."""
    _pulisci()
    vera = pc_strumenti.radice_valida(origine) if origine else None
    if vera and _base().resolve() in vera.parents:
        raise pc_strumenti.ErrorePC("Questa e' gia' una copia temporanea.")
    file, peso = [], 0
    for rel, p in _file(vera) if vera else ():
        peso += p.stat().st_size
        file.append((rel, p))
        if len(file) > MASSIMO_FILE or peso > MASSIMO_BYTE:
            raise pc_strumenti.ErrorePC(f"La cartella e' troppo grande per lavorarci su una copia (al massimo {MASSIMO_BYTE // 2**20} MB "
                                        f"e {MASSIMO_FILE} file): scegline una piu' piccola, o apri una sessione normale.")
    if vera and shutil.disk_usage(vera).free < peso + 500 * 2**20:
        raise pc_strumenti.ErrorePC("Sul disco non c'e' abbastanza spazio per una copia del progetto.")
    casa = _base() / secrets.token_hex(8)
    pulito = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", vera.name if vera else str(nome or "")).strip(" .")[:40].strip(" .") or "Sessione"
    copia = casa / pulito
    copia.mkdir(parents=True)
    segni = {}
    try:
        for rel, p in file:
            dest = copia / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            segni[rel] = _segno(dest)
        (casa / _APPUNTI).write_text(json.dumps({"origine": str(vera or ""), "nata": time.time(), "file": segni}), encoding="utf-8")
    except OSError:
        _via(casa, None)
        raise
    return {"percorso": str(copia.resolve()), "file": len(segni),
            "saltate": sorted({c.name for c in vera.iterdir() if c.is_dir() and c.name.lower() in pc_strumenti.IGNORATE}) if vera else []}


def cambiati(cartella: str) -> dict:
    """Che cosa cambierebbe nel progetto vero: {"nuovi", "cambiati", "tolti", "conflitti"}."""
    copia, _, appunti = _la_copia(cartella)
    prima, vera = appunti["file"], Path(appunti["origine"]) if appunti["origine"] else None
    adesso = {rel: _segno(p) for rel, p in _file(copia)}
    esito = {"nuovi": [r for r in adesso if r not in prima], "cambiati": [r for r in adesso if r in prima and adesso[r] != prima[r]],
             "tolti": [r for r in prima if r not in adesso], "conflitti": []}
    if vera:
        for rel in esito["nuovi"] + esito["cambiati"] + esito["tolti"]:
            p = vera / rel
            la = _segno(p) if p.is_file() else ("cartella" if p.exists() else "")
            if la not in (prima.get(rel, ""), adesso.get(rel, "")):   # ne' com'era, ne' gia' uguale a qui
                esito["conflitti"].append(rel)
    return {k: sorted(v) for k, v in esito.items()}


def applica(cartella: str, forza: bool = False, chi: insieme.Chi | None = None) -> dict:
    """Porta le modifiche nel progetto vero e toglie la copia. Se intanto un file e' cambiato anche la', non tocca niente e lo dice; con
    `forza` vince la copia (quello che c'era resta tra le copie di sicurezza, e «annulla» lo rimette)."""
    copia, casa, appunti = _la_copia(cartella)
    if not appunti["origine"]:   # nata vuota: i suoi file diventano una sessione vera
        dove = Path(pc_strumenti.spazio(copia.name)["percorso"])
        for x in list(copia.iterdir()):
            shutil.move(str(x), str(dove / x.name))
        _via(casa, copia)
        return {"applicato": True, "percorso": str(dove), "nuovi": [], "cambiati": [], "tolti": [], "conflitti": []}
    vera = pc_strumenti.radice_valida(appunti["origine"])
    esito = cambiati(cartella)
    if esito["conflitti"] and not forza:
        return {"applicato": False, **esito}
    for rel in esito["nuovi"] + esito["cambiati"] + esito["tolti"]:
        p, qui = (vera / rel).resolve(), copia / rel
        if vera not in p.parents:
            raise pc_strumenti.ErrorePC(f"{rel} porta fuori dalla cartella del progetto.")
        with pc_strumenti._lucchetto(p):
            c_era = p.is_file()
            if not qui.exists():
                if c_era:
                    pc_strumenti._annota(vera, rel, pc_strumenti._copia(vera, p, sposta=True), "elimina", chi, "")
                continue
            salvata = pc_strumenti._copia(vera, p) if c_era else None
            p.parent.mkdir(parents=True, exist_ok=True)
            provvisorio = p.with_name(f"{p.name}.jack-{secrets.token_hex(3)}")
            shutil.copy2(qui, provvisorio)
            os.replace(provvisorio, p)
            pc_strumenti._annota(vera, rel, salvata, "riscrivi" if c_era else "crea", chi, pc_strumenti._segno_di(p))
    _via(casa, copia)
    return {"applicato": True, "percorso": str(vera), **esito}


def butta(cartella: str) -> dict:
    try:
        copia, casa, _ = _la_copia(cartella)
    except pc_strumenti.ErrorePC as exc:
        if exc.dati.get("sparita"):
            return {"buttata": True}
        raise
    return {"buttata": _via(casa, copia)}


def esegui(azione: str, a: dict, chi: insieme.Chi | None) -> dict:
    cartella = str(a.get("cartella") or "")
    if azione == "copia_crea":
        return crea(str(a.get("origine") or ""), str(a.get("nome") or ""))
    if azione == "copia_cambiati":
        return cambiati(cartella)
    if azione == "copia_applica":
        return applica(cartella, bool(a.get("forza")), chi)
    if azione == "copia_butta":
        return butta(cartella)
    raise pc_strumenti.ErrorePC("Azione sconosciuta.")
