"""Il filo coi PC (/ws/pc, app/argini.Filo) su un server vero: chi non ha detto chi e' manda solo poche righe e tiene pochi posti,
il programma vero del PC lavora come prima, anche con un file da 6 MB."""
import asyncio
import json
import os
import pathlib
import shutil
import sys
import threading
import time
import uuid

RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from esegui_tutti import CHIAVI_VUOTE  # noqa: E402

PROVA = RADICE / "tests" / f"_prova_pc_{uuid.uuid4().hex[:6]}"   # le cartelle temporanee di Windows stanno in posti vietati
os.environ.update({k: "" for k in (*CHIAVI_VUOTE, "DATI_LOCALI", "RENDER_EXTERNAL_URL", "SITE_URL", "AMMINISTRATORI")})
os.environ.update(SECRET_KEY="t", JACK_PC_DATI=str(PROVA / "dati_pc"))
import uvicorn  # noqa: E402
import websockets  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app import agente_pc, argini, collegamento_pc, main, users  # noqa: E402

MB = 1024 * 1024
ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:400], flush=True)
    ok &= bool(c)


def aspetta(cosa, secondi=40):
    fine = time.monotonic() + secondi
    while not cosa() and time.monotonic() < fine:
        time.sleep(0.1)
    return cosa()


# ------------------------------------------------------------------ il conto dei posti
F = argini.Filo
fili = [F(None, "casa") for _ in range(argini.SCONOSCIUTI_PER_RETE + 1)]
chk("dalla stessa rete entrano in pochi", [f.entra() for f in fili] == [True] * argini.SCONOSCIUTI_PER_RETE + [False])
chk("dalle altre reti si entra", (altro := F(None, "ufficio")).entra())
fili[0].esce()
chk("chi se ne va lascia il posto", fili[-1].entra())
chk("chi si fa riconoscere lascia il posto", fili[1].conosciuto("dora") and F._nuovi["casa"] == argini.SCONOSCIUTI_PER_RETE - 1, F._nuovi)
for f in (*fili, altro):
    f.esce()
    f.esce()   # due volte non toglie il posto a un altro
chk("alla fine i conti sono a zero", not F._nuovi and not F._di, (F._nuovi, F._di))
suoi = [F(None) for _ in range(argini.FILI_PER_PERSONA + 1)]
chk("una persona non apre fili all'infinito", [f.conosciuto("dora") for f in suoi] == [True] * argini.FILI_PER_PERSONA + [False])
[f.esce() for f in suoi]


def rifiutato(f, testo):
    try:
        f.leggi(testo)
    except ValueError:
        return True
    return False


filo, grande = F(None), json.dumps({"tipo": "esito", "esito": {"b64": "A" * 8 * MB}})
chk("poche righe si leggono", filo.leggi('{"codice": "x"}') == {"codice": "x"})
chk("il resto no, prima di sapere chi e'", rifiutato(filo, grande) and rifiutato(filo, "non e' JSON"))
filo.conosciuto("dora")
chk("dopo, un file si legge", len(filo.leggi(grande)["esito"]["b64"]) == 8 * MB)
chk("ma non milioni di pezzetti, ne' un messaggio enorme", rifiutato(filo, "[" + "[]," * 2_000_000 + "[]]") and rifiutato(filo, '"' + "A" * 11 * MB + '"'))
filo.esce()

# ------------------------------------------------------------------ un server vero
server, ciclo = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=0, log_level="critical", lifespan="off")), {}


async def gira():
    ciclo["qui"] = asyncio.get_running_loop()
    await server.serve()
threading.Thread(target=lambda: asyncio.run(gira()), daemon=True).start()
assert aspetta(lambda: server.started)
PORTA = server.servers[0].sockets[0].getsockname()[1]
FILO = f"ws://127.0.0.1:{PORTA}/ws/pc"


async def manda(*testi, **k) -> str:
    """La risposta di Jack, o com'e' finita."""
    try:
        async with websockets.connect(FILO, max_size=None, ping_interval=None, open_timeout=10, **k) as ws:
            for t in testi:
                await ws.send(t)
            return str(await asyncio.wait_for(ws.recv(), 10))
    except websockets.ConnectionClosed as e:
        return f"chiuso {e.rcvd.code if e.rcvd else e}"
    except (OSError, TimeoutError) as e:
        return f"chiuso {type(e).__name__}"


async def sconosciuti():
    pesante, falso = '"' + "A" * 5 * MB + '"', json.dumps({"codice": "falso", "pc_id": uuid.uuid4().hex})
    chk("un messaggio grande da uno sconosciuto chiude il filo", "chiuso" in (r := await manda(pesante, compression=None)), r)
    chk("anche compresso in pochi KB", "chiuso" in (r := await manda(pesante)), r)
    chk("anche dietro un codice falso", "definitivo" in (r := await manda(falso, pesante, compression=None)) or "chiuso" in r, r)
    chk("un codice falso: «PC non riconosciuto»", "definitivo" in (r := await manda(falso)), r)
    chk("un testo qualsiasi chiude il filo", "chiuso" in (r := await manda("ciao")), r)
    chk("i posti si liberano da soli", await asyncio.to_thread(aspetta, lambda: not F._nuovi), F._nuovi)
    aperti = []
    for _ in range(argini.SCONOSCIUTI_PER_RETE + 3):
        try:
            aperti.append(await websockets.connect(FILO, ping_interval=None, open_timeout=5))
        except websockets.InvalidStatus as e:
            chk("chi e' di troppo non entra", e.response.status_code == 403, e)
    chk("i fili muti sono contati", len(aperti) == argini.SCONOSCIUTI_PER_RETE, len(aperti))
    await asyncio.gather(*(a.close() for a in aperti))
asyncio.run(sconosciuti())
chk("e poi se ne vanno", aspetta(lambda: not F._nuovi), F._nuovi)

# ------------------------------------------------------------------ il programma vero del PC
try:
    LAVORO = PROVA / "progetto"
    LAVORO.mkdir(parents=True)
    (LAVORO / "foto.png").write_bytes(os.urandom(5_900_000))
    users.registra("dora", "dora@esempio.it", "password-123", confermata=True)
    c = TestClient(main.app)
    c.post("/login", data={"username": "dora", "password": "password-123"})
    codice = c.post("/api/code/pc/codice").json()["codice"]
    agente_pc.prendi_turno = lambda: True   # il Jack vero di questo PC non c'entra
    fermo = threading.Event()
    threading.Thread(target=lambda: asyncio.run(agente_pc.collegati(f"http://127.0.0.1:{PORTA}", codice, fermo)), daemon=True).start()
    chk("il programma del PC si collega", aspetta(lambda: agente_pc.STATO["stato"] == "collegato"), agente_pc.STATO)

    def chiedi(azione, **a):
        return asyncio.run_coroutine_threadsafe(collegamento_pc.chiedi("dora", agente_pc.pc_id(), azione, a, attesa=40), ciclo["qui"]).result(60)
    r = chiedi("grezzo", cartella=str(LAVORO), percorso="foto.png")
    chk("la prima cosa che manda e' un file da 6 MB: arriva", r.get("ok") and len(r["b64"]) > 7_800_000, str(r)[:200])
    chk("e poi le altre", chiedi("info").get("ok") and "foto.png" in str(chiedi("schema", cartella=str(LAVORO))))
    fermo.set()
    chk("chiuso il programma, i conti tornano a zero", aspetta(lambda: not F._di and not F._nuovi), (F._di, F._nuovi))
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
os._exit(0 if ok else 1)   # il server di prova gira ancora
