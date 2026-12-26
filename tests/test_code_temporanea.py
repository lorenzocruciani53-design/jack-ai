"""Jack Code, sessione temporanea su un progetto online (app/rotte_code.py): si lavora su una copia, quello vero cambia solo con «Applica».
Qui non c'e' nessun PC: i progetti stanno nella memoria del server di prova."""
import os
import pathlib
import sys

_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _r in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _r and not _r.lstrip().startswith("#"):
            os.environ[_r.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import uuid  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

from app import auth, codice, collegamento_pc, config, piani, preferenze, storage, users  # noqa: E402
from app.main import app  # noqa: E402

assert not config.SUPABASE_URL
ok = True


def chk(nome, vero, extra=""):
    global ok
    print(("OK   " if vero else "FAIL ") + nome, "" if vero else extra, flush=True)
    ok &= bool(vero)


U, ALTRO = "prova_copia", "prova_copia_altro"
for u in (U, ALTRO):
    users.registra(u, f"{u}@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
piani.ammette = lambda *a, **k: True
c, c2 = (TestClient(app, base_url="http://127.0.0.1", cookies={auth.COOKIE_NAME: auth.create_session_token(u)}) for u in (U, ALTRO))
r = c.post("/api/code/sessioni", json={"pc": "browser", "testo": "Sito"})
base = r.json().get("id")
chk("un progetto online", r.status_code == 200 and base, r.text)
for n, t in (("index.html", "vero"), ("a.js", "uno"), ("via.txt", "x")):
    codice.scrivi(U, base, n, t)


def copia(da=base):
    r = c.post("/api/code/sessioni", json={"temporanea": True, "da": da, "pc": "browser"})
    return r.json().get("id") or r.text


def applica(pid, chi=c, **altro):
    return chi.post("/api/code/temporanea/applica", json={"progetto": pid, **altro})


tmp = copia()
chk("la copia ha gli stessi file", codice.tutti(U, tmp) == codice.tutti(U, base), tmp)
voce = next((p for p in c.get("/api/conversations").json()["projects"] if p["id"] == tmp), {})
chk("la pagina sa che e' una copia", voce.get("temporaneo") and voce.get("copia"), voce)
codice.scrivi(U, tmp, "index.html", "copia")
codice.scrivi(U, tmp, "nuovo.css", "n")
codice.elimina(U, tmp, "via.txt")
chk("il progetto vero non cambia", codice.tutti(U, base) == {"index.html": "vero", "a.js": "uno", "via.txt": "x"})
codice.scrivi(U, base, "a.js", "due")
r = applica(tmp, guarda=True).json()
chk("dice che cosa cambierebbe", (r["nuovi"], r["cambiati"], r["tolti"], r["conflitti"]) == (["nuovo.css"], ["index.html"], ["via.txt"], []), r)
chk("e guardando non tocca niente", codice.leggi(U, base, "index.html") == "vero")
chk("un altro utente non ci arriva", applica(tmp, c2).status_code == 404 and c2.post("/api/code/temporanea/butta", json={"progetto": tmp}).status_code == 404)
r = applica(tmp).json()
chk("applica, e resta quello cambiato solo di la'", r.get("applicato") and codice.tutti(U, base) == {"index.html": "copia", "nuovo.css": "n", "a.js": "due"}, (r, codice.tutti(U, base)))
chk("torna al progetto vero", r.get("progetto") == base)
chk("la copia non c'e' piu'", not storage.ottieni_progetto(U, tmp) and not codice.tutti(U, tmp) and not collegamento_pc.temporanea(U, tmp))

tmp = copia()
codice.scrivi(U, tmp, "a.js", "mia")
codice.scrivi(U, base, "a.js", "tua")
r = applica(tmp).json()
chk("due modifiche allo stesso file: si ferma e lo dice", not r["applicato"] and r["conflitti"] == ["a.js"] and codice.leggi(U, base, "a.js") == "tua", r)
r = applica(tmp, forza=True).json()
chk("col permesso vince la copia", r["applicato"] and codice.leggi(U, base, "a.js") == "mia", r)

tmp = copia()
codice.scrivi(U, tmp, "a.js", "zirfolanda")
r = c.post("/api/code/temporanea/butta", json={"progetto": tmp}).json()
chk("butta via: resta il progetto vero", r.get("ok") and not storage.ottieni_progetto(U, tmp) and not codice.tutti(U, tmp) and codice.leggi(U, base, "a.js") == "mia", r)
chk("un progetto normale non si butta da qui", c.post("/api/code/temporanea/butta", json={"progetto": base}).status_code == 404 and storage.ottieni_progetto(U, base))
tmp = copia()
chk("la copia di una copia no", "Sessione non trovata" in str(copia(tmp)))
tmp = c.post("/api/code/sessioni", json={"temporanea": True, "pc": "browser"}).json()["id"]
codice.scrivi(U, tmp, "x.py", "1")
r = applica(tmp).json()
chk("partita da niente, i file si tengono", r["applicato"] and codice.tutti(U, r["progetto"]) == {"x.py": "1"} and not collegamento_pc.temporanea(U, r["progetto"]), r)
chk("restano segnate solo quelle aperte", len(preferenze.interni(U).get(collegamento_pc.TEMPORANEE) or {}) == 1, preferenze.interni(U).get(collegamento_pc.TEMPORANEE))
collegamento_pc._AGENTI.setdefault(U, {})["pc-1"] = type("A", (), {"versione": "22", "nome": "PC", "pausa": False, "sistema": "Windows"})()
r = c.post("/api/code/sessioni", json={"temporanea": True, "pc": "pc-1", "cartella": "C:/lavori/sito"})
chk("un computer che non sa fare la copia lo dice, e non lavora sull'originale", r.status_code == 409 and "copia" in r.json()["error"], r.text)
print("TUTTO OK" if ok else "CI SONO ERRORI", flush=True)
os._exit(0 if ok else 1)
