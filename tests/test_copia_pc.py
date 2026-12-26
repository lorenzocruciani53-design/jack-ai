"""La copia di una cartella sul PC (app/copia_pc.py): crea, applica, butta via. Qui si cancellano cartelle, quindi tutto sta in una
casa finta fatta apposta, e alla fine si controlla che accanto non sia sparito ne' cambiato niente."""
import os
import pathlib
import shutil
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
if (RADICE / ".env").exists():
    for _r in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in _r and not _r.lstrip().startswith("#"):
            os.environ[_r.split("=", 1)[0].strip()] = ""
# Sul Mac la cartella provvisoria sta in /var, che per Jack e' di sistema: la casa finta si fa in quella dell'utente.
DOVE = str(pathlib.Path.home()) if sys.platform == "darwin" else tempfile.gettempdir()
FINTA = pathlib.Path(tempfile.mkdtemp(prefix="jack-copia-", dir=DOVE)).resolve()
CASA = FINTA / "casa"
CASA.mkdir()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", HOME=str(CASA),
                  USERPROFILE=str(CASA), JACK_PC_DATI=str(FINTA / "dati"), OneDrive="", OneDriveConsumer="",
                  LOCALAPPDATA=str(CASA / "AppData" / "Local"), APPDATA=str(CASA / "AppData" / "Roaming"))
sys.path.insert(0, str(RADICE))
import asyncio  # noqa: E402
import uuid  # noqa: E402

from app import copia_pc, pc_strumenti  # noqa: E402

assert pc_strumenti._casa() == CASA and copia_pc._base() == CASA / ".jack-temporanee" and FINTA in pc_strumenti.cartella_dati().parents
ok = True


def chk(nome, vero, extra=""):
    global ok
    print(("OK   " if vero else "FAIL ") + nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


def foto(dove):
    return {p.relative_to(dove).as_posix(): p.read_bytes() for p in sorted(dove.rglob("*")) if p.is_file() and not p.is_symlink()}


def metti(dove, **file):
    for n, t in file.items():
        p = dove / n.replace("__", "/").replace("_p_", ".")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8")


def fai(azione, **a):
    return pc_strumenti.esegui("copia_" + azione, a)


def progetto(nome):
    d = CASA / "lavori" / nome
    metti(d, index_p_html="vero", a_p_js="uno", via_p_txt="x", sotto__b_p_css="b", node_modules__lib__x_p_js="lib", _p_git__HEAD="ref")
    (d / "vuota").mkdir()
    return d


def nuova(d):
    r = fai("crea", origine=str(d))
    assert r["ok"], r
    return pathlib.Path(r["percorso"]), r


# Un vicino che non si deve toccare mai.
VICINO = CASA / "Documenti privati"
metti(VICINO, tesi_p_txt="importante", foto__mare_p_txt="mare")
prima_vicino = foto(VICINO)

# --- crea, butta
sito = progetto("sito")
com_era = foto(sito)
k, r = nuova(sito)
chk("la copia nasce nella cartella delle temporanee", k.parent.parent == copia_pc._base() and k.name == "sito", k)
chk("ci sono i file, non quello che si rifa' da solo", set(foto(k)) == {"index.html", "a.js", "via.txt", "sotto/b.css"} and "node_modules" in r["saltate"], (foto(k).keys(), r))
metti(k, index_p_html="cambiato", nuovo_p_txt="n")
(k / "via.txt").unlink()
chk("mentre Jack lavora, il progetto vero non cambia", foto(sito) == com_era)
e = fai("cambiati", cartella=str(k))
chk("dice che cosa cambierebbe", (e["nuovi"], e["cambiati"], e["tolti"], e["conflitti"]) == (["nuovo.txt"], ["index.html"], ["via.txt"], []), e)
sola = k / "sola" / "dentro"
metti(sola, f_p_txt="x")
os.chmod(sola / "f.txt", 0o400)
os.chmod(sola, 0o500)
os.chmod(sola.parent, 0o500)
chk("«Butta via» cancella la copia, anche coi file di sola lettura", fai("butta", cartella=str(k)).get("buttata") and not k.parent.exists(), foto(k.parent) if k.parent.exists() else "")
chk("e il progetto vero resta com'era", foto(sito) == com_era and (sito / "vuota").is_dir())
chk("buttarla due volte non e' un errore", fai("butta", cartella=str(k)).get("buttata"))

# --- applica
k, _ = nuova(sito)
metti(k, index_p_html="cambiato", nuovo__c_p_txt="n")
(k / "via.txt").unlink()
shutil.rmtree(k / "sotto")
e = fai("applica", cartella=str(k))
chk("«Applica» porta le modifiche", e.get("applicato") and foto(sito) == {**{n: t for n, t in com_era.items() if n not in ("via.txt", "sotto/b.css")},
    "index.html": b"cambiato", "nuovo/c.txt": b"n"}, (e, foto(sito)))
chk("una cartella tolta non resta vuota, quella vuota di prima si'", not (sito / "sotto").exists() and (sito / "vuota").is_dir())
chk("dopo, la copia non c'e' piu'", not k.parent.exists())
r = pc_strumenti.esegui("ripristina", {"cartella": str(sito), "percorso": "index.html"})
chk("«annulla» rimette il file di prima", r.get("ok") and (sito / "index.html").read_bytes() == b"vero", r)
r = pc_strumenti.esegui("ripristina", {"cartella": str(sito), "percorso": "via.txt"})
chk("anche un file tolto si riprende", r.get("ok") and (sito / "via.txt").read_bytes() == b"x", r)

# --- intanto e' cambiato anche il progetto vero
due = progetto("due")
k, _ = nuova(due)
metti(k, index_p_html="mio", a_p_js="mio")
metti(due, index_p_html="tuo", a_p_js="mio")
in_mezzo = foto(due)
e = fai("applica", cartella=str(k))
chk("un file cambiato da tutte e due le parti: lo dice e non tocca niente", e["ok"] and not e["applicato"] and e["conflitti"] == ["index.html"] and foto(due) == in_mezzo and k.exists(), e)
e = fai("applica", cartella=str(k), forza=True)
chk("se lo si vuole lo stesso, vince la copia", e.get("applicato") and (due / "index.html").read_bytes() == b"mio", e)
pc_strumenti.esegui("ripristina", {"cartella": str(due), "percorso": "index.html"})
chk("e quello che c'era si puo' riprendere", (due / "index.html").read_bytes() == b"tuo")

# --- un file diventa cartella, una cartella diventa file
tre = progetto("tre")
k, _ = nuova(tre)
(k / "a.js").unlink()
metti(k, a_p_js__dentro_p_txt="d")
shutil.rmtree(k / "sotto")
metti(k, sotto="file")
e = fai("applica", cartella=str(k), forza=True)
chk("un file che diventa cartella, e il contrario", e.get("applicato") and (tre / "a.js" / "dentro.txt").is_file() and (tre / "sotto").read_bytes() == b"file", e)

# --- un ostacolo: tutto o niente
quattro = progetto("quattro")
k, _ = nuova(quattro)
metti(k, a_p_js="nuovo", zeta__f_p_txt="z")
metti(quattro, zeta="un file con quel nome")
in_mezzo = foto(quattro)
e = fai("applica", cartella=str(k), forza=True)
chk("con un ostacolo non resta applicato a meta'", not e["ok"] and foto(quattro) == in_mezzo and k.exists(), e)
fai("butta", cartella=str(k))

# --- partire da niente
r = fai("crea", nome="Prova: uno/due")
k = pathlib.Path(r["percorso"])
metti(k, ciao_p_txt="c")
e = fai("applica", cartella=str(k))
chk("nata vuota: «Applica» ne fa una cartella vera", e.get("applicato") and (pathlib.Path(e["percorso"]) / "ciao.txt").is_file() and CASA in pathlib.Path(e["percorso"]).parents and not k.parent.exists(), e)

# --- niente che non sia una copia
k, _ = nuova(sito)
prima = foto(sito)
for cosa in (sito, VICINO, CASA, copia_pc._base(), k.parent, k / "sotto", k / ".." / ".." / ".." / "lavori" / "sito", "", "/", "C:/"):
    for azione in ("butta", "applica", "cambiati"):
        e = fai(azione, cartella=str(cosa))
        if e["ok"]:
            chk(f"{azione} rifiuta {cosa}", False, e)
chk("«Butta via» e «Applica» rifiutano tutto quello che non e' una copia", foto(sito) == prima and foto(VICINO) == prima_vicino and k.is_dir())
chk("una copia non si ricopia", not fai("crea", origine=str(k))["ok"])

# --- collegamenti che portano fuori
try:
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(VICINO), str(k / "fuori"))
        _winapi.CreateJunction(str(VICINO), str(sito / "legata"))
    else:
        (k / "fuori").symlink_to(VICINO)
        (sito / "legata").symlink_to(VICINO)
    k2, _ = nuova(sito)
    chk("una cartella collegata non si copia", not (k2 / "legata").exists())
    metti(k2, legata__tesi_p_txt="rubata")
    e = fai("applica", cartella=str(k2), forza=True)
    chk("«Applica» non scrive attraverso un collegamento", not e["ok"] and foto(VICINO) == prima_vicino, e)
    fai("butta", cartella=str(k2))
    chk("«Butta via» toglie il collegamento, non quello a cui porta", fai("butta", cartella=str(k)).get("buttata") and not k.parent.exists() and foto(VICINO) == prima_vicino)
except (OSError, AttributeError) as exc:
    chk("collegamenti", False, exc)

# --- le vecchie si tolgono da sole, quelle in uso no
vecchia, _ = nuova(due)
in_uso, _ = nuova(due)
estranea = copia_pc._base() / "cose mie"
metti(estranea, x_p_txt="x")
allora = time.time() - copia_pc.VECCHIA - 3600
for casa in (vecchia.parent, in_uso.parent, estranea):
    for p in [*casa.rglob("*"), casa]:
        os.utime(p, (allora, allora))
metti(in_uso, a_p_js="ci sto lavorando")
altra, _ = nuova(due)
chk("una copia dimenticata da giorni si toglie da sola", not vecchia.parent.exists())
chk("una vecchia ma ancora in uso resta", (in_uso / "a.js").is_file())
chk("quello che non ha fatto Jack resta", (estranea / "x.txt").is_file())
for x in (in_uso, altra):
    fai("butta", cartella=str(x))

# --- troppo grande, disco pieno
vero, copia_pc.MASSIMO_FILE = copia_pc.MASSIMO_FILE, 2
prima = set(copia_pc._base().iterdir())
e = fai("crea", origine=str(due))
chk("troppo grande: lo dice e non lascia niente", not e["ok"] and "grande" in e["errore"] and set(copia_pc._base().iterdir()) == prima, e)
copia_pc.MASSIMO_FILE = vero

# --- dal sito fino al PC: le stesse domande che arrivano dal telefono, con un PC finto che risponde col codice vero
from fastapi.testclient import TestClient  # noqa: E402

from app import auth, collegamento_pc, config, piani, preferenze, users  # noqa: E402
from app.main import app  # noqa: E402

assert not config.SUPABASE_URL
piani.ammette = lambda *a, **k: True
U = "prova_copia_pc"
users.registra(U, f"{U}@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)


class Finto:
    versione, nome, pausa, sistema = pc_strumenti.VERSIONE, "PC1", False, "Windows"
    attese: dict = {}

    async def manda(self, d):
        self.attese[d["id"]].set_result(await asyncio.to_thread(pc_strumenti.esegui, d["azione"], d["argomenti"]))


collegamento_pc._AGENTI.setdefault(U, {})["pc-1"] = Finto()
c = TestClient(app, base_url="http://127.0.0.1", cookies={auth.COOKIE_NAME: auth.create_session_token(U)})
cinque = progetto("cinque")
com_era = foto(cinque)


def apri():
    r = c.post("/api/code/sessioni", json={"temporanea": True, "pc": "pc-1", "cartella": str(cinque)})
    pid = r.json().get("id")
    return pid, pathlib.Path((collegamento_pc.luogo(U, pid) or {}).get("cartella") or "manca") if pid else r.text


pid, k = apri()
chk("dal sito: la sessione lavora sulla copia", pid and k.parent.parent == copia_pc._base(), k)
metti(k, a_p_js="dal telefono")
r = c.post("/api/code/temporanea/applica", json={"progetto": pid, "guarda": True})
chk("dal sito: prima fa vedere che cosa cambia", r.json().get("cambiati") == ["a.js"] and foto(cinque) == com_era, r.text)
r = c.post("/api/code/temporanea/applica", json={"progetto": pid})
chk("dal sito: «Applica al progetto»", r.json().get("applicato") and (cinque / "a.js").read_bytes() == b"dal telefono" and not k.parent.exists(), r.text)
com_era = foto(cinque)
pid, k = apri()
metti(k, a_p_js="no")
r = c.post("/api/code/temporanea/butta", json={"progetto": pid})
chk("dal sito: «Butta via»", r.status_code == 200 and not k.parent.exists() and foto(cinque) == com_era, r.text)
chk("e tra i lavori non resta niente", pid not in (preferenze.interni(U).get(collegamento_pc.TEMPORANEE) or {}))

chk("alla fine, accanto non e' sparito ne' cambiato niente", foto(VICINO) == prima_vicino)
assert FINTA.name.startswith("jack-copia-") and FINTA.parent == pathlib.Path(DOVE).resolve()
shutil.rmtree(FINTA, ignore_errors=True)
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
sys.stdout.flush()
os._exit(0 if ok else 1)
