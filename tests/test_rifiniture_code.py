"""Jack Code e i PC collegati, rifiniture prima del lancio (30/12/2026). Ogni riga e' una cosa che a un utente succedeva davvero:
- l'avviso «Prima era spento quando gli hai chiesto qualcosa» arrivava anche se non aveva chiesto niente (l'aveva fatto la pagina);
- una sessione temporanea si applicava a meta', con un errore interno;
- i file di un progetto col PIN si leggevano senza PIN, se stavano su un PC;
- il permesso dato da un dispositivo, sull'altro diventava «non e' stato fatto niente»;
- l'anteprima di una pagina con «#» o «?» nel nome non si apriva;
- un PC tolto per sempre si poteva usare ancora, e uno senza rete teneva ferma la richiesta senza fine.
Nessun PC vero: fili finti e memoria del server di prova."""
import os, pathlib, sys, tempfile
RADICE = pathlib.Path(__file__).resolve().parents[1]
# Vuote, non tolte: tolte, il file .env le rimetterebbe e la prova scriverebbe nel database vero.
for _riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines() if (RADICE / ".env").exists() else ():
    if "=" in _riga and not _riga.lstrip().startswith("#"):
        os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="t",
                  RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="",
                  JACK_SENZA_BROWSER="1", JACK_PC_DATI=tempfile.mkdtemp())
sys.path.insert(0, str(RADICE))
import asyncio, base64, contextlib, json, re, time, uuid
from urllib.parse import quote

from fastapi.testclient import TestClient

from app import attese, auth, codice, collegamento_pc as cp, config, piani, preferenze, push, rotte_code, storage, users, veglia
from app.main import app

assert not config.SUPABASE_URL, "la prova non deve mai usare il database vero"
push.manda = lambda *a, **k: 1
piani.ammette = lambda *a, **k: True
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra), flush=True)
    ok &= bool(c)


class Filo:
    """Il filo con un PC finto. risponde(azione, argomenti) -> esito, o None = non risponde. fermo: la rete e' caduta, l'invio non finisce."""
    def __init__(self, risponde=None, fermo=False):
        self.risponde, self.fermo, self.mandati, self.chiuso, self.agente = risponde, fermo, [], False, None

    async def send_text(self, testo):
        if self.fermo:
            await asyncio.sleep(3600)
        d = json.loads(testo)
        self.mandati.append(d)
        esito = self.risponde(d.get("azione"), d.get("argomenti")) if self.risponde and d.get("tipo") == "richiesta" else None
        if esito is not None:
            cp.ricevuto(self.agente, {"id": d["id"], "esito": esito})

    async def close(self, code=1000):
        self.chiuso = True


def accendi(utente, pc, filo):
    filo.agente = cp.registra(utente, pc, "PC1", "Windows 11", filo, versione="27")
    return filo


def persona(nome):
    users.registra(nome, f"{nome}@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
    pc = uuid.uuid4().hex
    cp.accogli(nome, pc, "Windows 11", suo=True, versione="27")
    return pc, TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False,
                          cookies={auth.COOKIE_NAME: auth.create_session_token(nome)})


def sospese(utente):
    return preferenze.interni(utente).get("_pc_sospese") or {}


def sul_pc(utente, pc, cartella="C:\\lavori\\sito"):
    p = rotte_code._crea_progetto_code(utente, "Sito")
    cp.imposta_luogo(utente, p["id"], pc, cartella, "cartella")
    return p["id"]


# ------------------------------------------------------------------ PC spento: l'avviso solo a chi gli ha chiesto qualcosa
pc, c = persona("ada")
pid = sul_pc("ada", pc)
for che, url, corpo in (("aprire una sessione col pannello aperto", "/api/code/anteprima", {}), ("il numero delle modifiche", "/api/code/modifiche", {}),
                        ("l'elenco dei file nel pannello", "/api/code/editor", {"azione": "voci"}),
                        ("la tendina dello schermo, che chiede di continuo", "/api/code/schermo", {"pc": pc})):
    r = c.post(url, json={"progetto": pid, **corpo})
    testo = r.text
    ver(pc not in sospese("ada") and "ti mando un avviso" not in testo, f"PC spento, {che}: nessun avviso quando si riaccende", sospese("ada"), testo[:200])
    ver("PC1" in testo and ("spento" in testo or "acceso" in testo), "…e si legge lo stesso che il PC non c'e'", testo[:200])
    preferenze.aggiorna_interni("ada", lambda d: d.pop("_pc_sospese", None))
cp.segna_temporanea("ada", pid, {"origine": "C:\\lavori\\sito", "da": "", "nata": 1, "usata": time.time()})
r = c.post("/api/code/temporanea/butta", json={"progetto": pid})
ver(r.json() == {"ok": True, "dopo": True} and pc not in sospese("ada"), "«Butta via» a PC spento: ci pensa Jack, nessun «scrivi riprova»", r.text, sospese("ada"))
asyncio.run(cp.chiedi("ada", pc, "cerca_file", {"nome": "a"}))
ver(pc in sospese("ada"), "quello che chiede Jack per l'utente l'avviso ce l'ha ancora")

# ------------------------------------------------------------------ sessione temporanea online: si applica tutta o niente
_, c = persona("bea")
base = c.post("/api/code/sessioni", json={"pc": "browser", "testo": "Sito"}).json()["id"]


def copia():
    return c.post("/api/code/sessioni", json={"temporanea": True, "da": base, "pc": "browser"}).json()["id"]


codice.scrivi("bea", base, "src", "un file")
tmp = copia()
codice.elimina("bea", tmp, "src")
codice.scrivi("bea", tmp, "src/app.js", "dentro una cartella")
r = c.post("/api/code/temporanea/applica", json={"progetto": tmp})
ver(r.status_code == 200 and codice.tutti("bea", base) == {"src/app.js": "dentro una cartella"}, "un file diventato cartella si applica",
    r.status_code, r.text[:120], codice.tutti("bea", base))
for nome in codice.tutti("bea", base):
    codice.elimina("bea", base, nome)
codice.scrivi("bea", base, "a.txt", "a")
tmp = copia()
codice.scrivi("bea", tmp, "a.txt", "cambiato")
for n in range(5):
    codice.scrivi("bea", tmp, f"nuovo{n}.txt", "x")
for n in range(codice.MAX_FILE - 3):
    codice._b().scrivi("bea", base, f"mio{n}.txt", "x")   # intanto il progetto vero si e' riempito
prima = codice.tutti("bea", base)
r = c.post("/api/code/temporanea/applica", json={"progetto": tmp})
ver(r.status_code == 400 and "300 file" in r.text, "non ci stanno tutti: lo dice, invece di un errore interno", r.status_code, r.text[:160])
ver(codice.tutti("bea", base) == prima, "…e il progetto vero resta com'era, non a meta'", len(codice.tutti("bea", base)), len(prima))
ver(codice.tutti("bea", tmp).get("nuovo0.txt") == "x", "…e la copia c'e' ancora")

# ------------------------------------------------------------------ il PIN vale anche per i file sul PC
pc, c = persona("clara")
pid = sul_pc("clara", pc)
accendi("clara", pc, Filo(lambda a, x: {"ok": True, "testo": "index.html", "voci": [], "file": [], "b64": ""}))
storage.aggiorna_progetto("clara", pid, {"locked": True})
for url, corpo in (("/api/code/editor", {"azione": "voci"}), ("/api/code/modifiche", {}), ("/api/code/anteprima", {})):
    r = c.post(url, json={"progetto": pid, **corpo})
    ver(r.status_code == 423, f"progetto col PIN, senza PIN: {url} non fa vedere i file", r.status_code, r.text[:120])
c.cookies.set(auth.PIN_COOKIE, auth.crea_token_pin("clara"))
filo = cp._AGENTI["clara"][pc]
r = c.post("/api/code/modifiche", json={"progetto": pid})
ver(r.status_code == 200, "…e col PIN sì", r.status_code, r.text[:120])

# ------------------------------------------------------------------ lo stesso permesso da due dispositivi
_, c = persona("dina")
_, estraneo = persona("elio")


async def permesso(scelta):
    visti = []
    lavoro = asyncio.create_task(cp.chiedi_consenso("dina", "chat1", visti.append, {"tipo": "comando", "comando": "dir", "pc": "PC1"}))
    await asyncio.sleep(0)
    while not visti:
        await asyncio.sleep(0.01)
    cid = json.loads(visti[0])["id"]
    primo = cp.rispondi_consenso("dina", cid, scelta)
    return cid, primo, await lavoro


for scelta in ("si", "no"):
    cid, primo, esito = asyncio.run(permesso(scelta))
    r = c.post("/api/code/consenso", json={"id": cid, "scelta": "si"}).json()
    ver(primo and esito is (scelta == "si") and r == {"ok": False, "gia": scelta}, f"gia' risposto «{scelta}» da un altro dispositivo: il secondo lo sa", r)
    ver(estraneo.post("/api/code/consenso", json={"id": cid, "scelta": "si"}).json() == {"ok": False}, "…e un altro utente no")
ver(c.post("/api/code/consenso", json={"id": "mai-esistita", "scelta": "si"}).json() == {"ok": False}, "una richiesta scaduta resta scaduta")
MAX, DECISI = getattr(cp, "MAX_DECISI", 0), getattr(cp, "_DECISI", {"manca": 1})
for n in range(MAX + 50):
    DECISI[f"x{n}"] = ("dina", "si")
asyncio.run(permesso("si"))
ver(len(DECISI) <= MAX, "le risposte ricordate non crescono senza fine", len(DECISI))
js = (RADICE / "static" / "jackcode.js").read_text(encoding="utf-8")
ver(".gia" in js and "Hai già risposto da un altro dispositivo." in js, "la pagina lo scrive")

# ------------------------------------------------------------------ anteprima: nomi con «#» e «?»
pc, c = persona("febe")
pid = sul_pc("febe", pc)
chiesti = []


def file_del_pc(azione, a):
    chiesti.append(a.get("percorso"))
    return {"ok": True, "percorso": a.get("percorso"), "b64": base64.b64encode(b"<title>Lista</title><p>ciao").decode()}


for nome in ("lista #1.html", "chi siamo?.html", "caffè & tè.html"):
    accendi("febe", pc, Filo(file_del_pc))
    chiesti.clear()
    indirizzo = f"/code/anteprima/{cp.firma_anteprima('febe', pid)}/" + quote(nome)
    r = c.get(indirizzo)
    ver(r.status_code == 200 and chiesti == [nome], f"«{nome}» arriva al PC col suo nome", r.status_code, chiesti)
    # aperta da chi non e' il padrone: la pagina sta in una cornice, che deve chiedere lo stesso file
    fuori = TestClient(app, base_url="http://127.0.0.1").get(indirizzo, headers={"sec-fetch-dest": "document"})
    dentro = [x for x in re.findall(r'src="([^"]+)"', fuori.text) if "/code/anteprima/" in x]
    ver(dentro and dentro[0].endswith(quote(nome)), "…e anche dentro la cornice", dentro[:1], fuori.status_code)
ver(js.count("encodeURI(") == 1 and "encodeURI(p).replace(/[?#]/g, encodeURIComponent)" in js, "la pagina codifica anche «#» e «?»", js.count("encodeURI("))

# ------------------------------------------------------------------ PC tolto per sempre, e PC senza rete
pc, _ = persona("gino")


async def tolto():
    f = accendi("gino", pc, Filo(lambda a, x: {"ok": True, "testo": "fatto"}))
    prima = await cp.chiedi("gino", pc, "comando", {"comando": "dir"})
    await cp.dimentica("gino", pc)
    dopo = await cp.chiedi("gino", pc, "comando", {"comando": "dir"})
    await asyncio.sleep(0.05)
    return prima, dopo, f


prima, dopo, f = asyncio.run(tolto())
ver(prima.get("ok") and not dopo.get("ok"), "scollegato per sempre: da subito Jack non ci lavora piu'", dopo)
ver(any(m.get("tipo") == "scollega" for m in f.mandati) and f.chiuso, "…il PC lo sa, e il suo filo si chiude", f.mandati, f.chiuso)
pc, _ = persona("ines")


async def senza_rete():
    accendi("ines", pc, Filo(fermo=True))
    da = time.monotonic()
    with contextlib.suppress(asyncio.TimeoutError):
        esito = await asyncio.wait_for(cp.chiedi("ines", pc, "comando", {"comando": "dir"}, attesa=0.3), 3)
        return esito, time.monotonic() - da
    return None, time.monotonic() - da


esito, quanto = asyncio.run(senza_rete())
ver(esito and not esito["ok"] and quanto < 2, "rete caduta mentre si manda: la richiesta finisce nel suo tempo", esito, round(quanto, 1))


async def tolto_senza_rete():
    accendi("ines", pc, Filo(fermo=True))
    cp.ATTESA_ADDIO = 0.2
    try:
        await asyncio.wait_for(cp.dimentica("ines", pc), 3)
    except asyncio.TimeoutError:
        return False
    return pc in (preferenze.interni("ines").get("_pc_tolti") or {})


ver(asyncio.run(tolto_senza_rete()), "«Per sempre» su un PC senza rete: tolto lo stesso, senza restare ad aspettarlo")

# ------------------------------------------------------------------ i programmi accesi, se la sessione passa a un altro PC
pc, _ = persona("lara")
pc2 = uuid.uuid4().hex


async def due_pc():
    veglia.PASSO = 0.05
    chiesti = {pc: 0, pc2: 0}

    def di(quale):
        def risponde(azione, a):
            chiesti[quale] += 1
            return {"ok": True, "attivita": [{"n": 1, "comando": "npm start", "accesa": True, "secondi": 3}]}
        return risponde
    accendi("lara", pc, Filo(di(pc)))
    accendi("lara", pc2, Filo(di(pc2)))
    for quale in (pc, pc2):
        await veglia.segui("lara", "chat9", quale, {"cartella": "C:\\x", "chat": "chat9"}, {"n": 1, "comando": "npm start"})
        await asyncio.sleep(0.02)
    await asyncio.sleep(0.5)
    veglia._VEGLIE.clear()
    await asyncio.sleep(0.1)
    return chiesti


chiesti = asyncio.run(due_pc())
ver(chiesti[pc2] >= 2, "il programma acceso sul secondo PC viene seguito", chiesti)

# ------------------------------------------------------------------ tante domande aperte: un permesso che ferma il lavoro non si butta


async def piene():
    attese._APERTE.clear()
    attese.apri("ada", "c1", "consenso", {"id": "permesso", "tipo": "comando"})
    for n in range(attese.MAX_APERTE + 5):
        attese.apri("bea", "c2", "scelta", {"id": f"s{n}", "titolo": "Quale?", "opzioni": []})
    esito = "permesso" in attese._APERTE and len(attese._APERTE) <= attese.MAX_APERTE
    for k in list(attese._APERTE):
        attese.chiudi(k)
    return esito


ver(asyncio.run(piene()), "le domande facoltative degli altri non chiudono il permesso che un utente sta per dare")

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
