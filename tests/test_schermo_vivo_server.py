"""Lo schermo del PC dal vivo nella chat del telefono, la parte del server (app/rotte_schermo.py): chi puo' guardare e quando, quanto pesa,
che cosa succede quando il PC non risponde, e come lo sanno gli altri dispositivi (app/diretta.py).

Un Jack vero in un thread (uvicorn), database in memoria, PC finto: niente AI, niente Supabase, nessuno schermo."""
import os
import pathlib
import sys

_ENV = pathlib.Path(__file__).resolve().parents[1] / ".env"
if _ENV.exists():
    for _riga in _ENV.read_text(encoding="utf-8").splitlines():
        if "=" in _riga and not _riga.lstrip().startswith("#"):
            os.environ[_riga.split("=", 1)[0].strip()] = ""
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", OPENAI_API_KEY="", XAI_API_KEY="", BREVO_API_KEY="",
                  JACK_SENZA_CORNICE="1", SECRET_KEY="t")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import asyncio  # noqa: E402
import json  # noqa: E402
import socket  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import httpx  # noqa: E402
import uvicorn  # noqa: E402

from app import ai_router, argini, auth, collegamento_pc, config, diretta, pc_strumenti, rotte_schermo as R, sono_io, storage, users  # noqa: E402
from app.main import app as sito  # noqa: E402

assert not config.SUPABASE_URL, "le prove non devono mai toccare il database vero"
ok = True


def chk(nome, condizione, extra=""):
    global ok
    print("OK  " if condizione else "FAIL", nome, "" if condizione else str(extra)[:700])
    ok &= bool(condizione)


# ---------------------------------------------------------------- un PC finto
PC = {"risposte": [], "chieste": [], "attesa": 0.03}
UGUALE = {"ok": True, "n": 1, "w": 960, "h": 540, "ms": 2500, "strada": [], "pezzi": []}


def immagine(n=1, peso=9000, **altro):
    return {"ok": True, "n": n, "w": 960, "h": 540, "ms": 40, "strada": [], "pezzi": [[0, 0, 960, 540, "A" * peso]], **altro}


async def chiedi(utente, pc_id, azione, argomenti=None, attesa=60):
    if azione != "schermo_vivo":
        return {"ok": True}
    PC["chieste"].append((pc_id, dict(argomenti or {})))
    await asyncio.sleep(PC["attesa"])
    r = PC["risposte"].pop(0) if PC["risposte"] else UGUALE
    return dict(r(argomenti) if callable(r) else r)


collegamento_pc.chiedi = chiedi
collegamento_pc.nome_di = lambda u, p: {"p1": "PC1", "p2": "Portatile"}.get(p, "PC")

U = "prova_schermo"
users.registra(U, "prova_schermo@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORTA = s.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(sito, host="127.0.0.1", port=PORTA, log_level="warning", access_log=False))
threading.Thread(target=server.run, daemon=True).start()
B = f"http://127.0.0.1:{PORTA}"
for _ in range(200):
    try:
        if httpx.get(B + "/salute", timeout=1).status_code < 500:
            break
    except httpx.HTTPError:
        time.sleep(0.05)
c = httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(U)}, timeout=30)
CHAT = storage.crea_conversazione(U, None)["id"]


def lavora(*pcs, chat=CHAT):
    """Jack sta usando lo schermo di questi PC (l'ultimo e' quello di adesso)."""
    ai_router.SCHERMI_IN_USO.clear()
    if pcs:
        ai_router.SCHERMI_IN_USO[U] = {chat: {p: {} for p in pcs}}


def guarda(quanti=99, cliente=c, secondi=12, **corpo):
    """Apre lo schermo dal vivo e ritorna (stato, eventi): si ferma dopo «quanti» eventi o quando finisce."""
    eventi, scade = [], time.time() + secondi
    with cliente.stream("POST", "/api/chat/schermo", json={"c": CHAT, "chi": "tel", "n": 0, "largo": 960, **corpo}) as r:
        if r.status_code != 200:
            r.read()
            return r.status_code, r.json() if r.content else {}
        for riga in r.iter_lines():
            if riga.startswith("data:"):
                eventi.append(json.loads(riga[5:]))
            if len(eventi) >= quanti or time.time() > scade or eventi and eventi[-1]["t"] == "fine":
                break
    return 200, eventi


def aspetta(vero, secondi=5):
    fine = time.time() + secondi
    while time.time() < fine and not vero():
        time.sleep(0.02)
    return bool(vero())


# ---------------------------------------------------------------- chi puo' guardare, e quando
lavora("p1")
senza = httpx.Client(base_url=B, timeout=30)
chk("chi non e' entrato non vede niente", guarda(cliente=senza)[0] == 401)
altra = "prova_schermo_2"
users.registra(altra, "prova_schermo_2@esempio.it", "Prova-" + uuid.uuid4().hex, confermata=True)
altri = httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(altra)}, timeout=30)
chk("un'altra persona non vede il mio PC, nemmeno col numero della mia chat", guarda(cliente=altri)[0] == 404)
chk("da un'altra mia chat no: Jack non lo sta usando li'", guarda(c="un-altra")[0] == 404)
lavora()
chk("se Jack non sta usando il PC non si guarda: non e' una finestra sempre aperta", guarda()[0] == 404 and not PC["chieste"], PC["chieste"])
lavora("p1")
mandate = []


async def mai(*a, **k):
    mandate.append(a)
    return "a***@esempio.it", "mandata"


sono_io._manda = mai
solo_password = httpx.Client(base_url=B, cookies={auth.COOKIE_NAME: auth.create_session_token(U, "dispositivo-nuovo", nuovo=True)}, timeout=30)
stato, corpo = guarda(cliente=solo_password)
chk("un dispositivo che aspetta il «Sì, sono io» non guarda", stato == 403, (stato, corpo))
chk("e per questo non parte nessuna email", not mandate, mandate)
storage.aggiorna_conversazione(U, CHAT, {"locked": True})
chk("chat col PIN chiusa: niente", guarda()[0] == 423, guarda()[0])
PIN = {auth.COOKIE_NAME: c.cookies[auth.COOKIE_NAME], auth.PIN_COOKIE: auth._pin_serializer().dumps({"u": U})}
aperta = httpx.Client(base_url=B, cookies=PIN, timeout=30)
PC["risposte"] = [immagine()]
stato, ev = guarda(2, cliente=aperta)
chk("col PIN messo si guarda", stato == 200 and [e["t"] for e in ev] == ["pc", "vivo"], (stato, ev))
storage.aggiorna_conversazione(U, CHAT, {"locked": False})

# ---------------------------------------------------------------- che cosa arriva
PC["chieste"].clear()
PC["risposte"] = [immagine(7, intero=True), {**UGUALE, "n": 7}, {**UGUALE, "n": 7, "strada": [[0, 0.1, 0.2], [40, 0.3, 0.2]]}, {**UGUALE, "n": 7, "clic": 12}]
threading.Timer(0.9, lavora).start()
stato, ev = guarda()
chk("prima il nome del computer, poi lo schermo", [e["t"] for e in ev[:2]] == ["pc", "vivo"] and ev[0]["d"] == {"nome": "PC1"}, ev[:2])
chk("lo schermo arriva com'e' partito dal PC", ev[1]["d"]["n"] == 7 and ev[1]["d"]["intero"] and ev[1]["d"]["pezzi"][0][4] == "A" * 9000 and "ok" not in ev[1]["d"], ev[1]["d"].keys())
chk("tutto uguale: solo un segno di vita", ev[2]["t"] == "ok", ev[2])
chk("il puntatore che si muove e il clic arrivano anche senza immagini", ev[3]["t"] == "vivo" and len(ev[3]["d"]["strada"]) == 2 and ev[4]["d"].get("clic") == 12, ev[3:5])
chk("al PC si dice che cosa ha gia' chi guarda", [a["n"] for _, a in PC["chieste"][:3]] == [0, 7, 7] and PC["chieste"][0][1]["chi"] == "tel" and PC["chieste"][0][1]["largo"] == 960, PC["chieste"][:3])
chk("Jack ha finito con lo schermo: si chiude subito", ev[-1] == {"t": "fine", "d": {"perche": "finito"}}, ev[-1])

lavora("p1")
PC["risposte"] = [immagine(1), lambda a: (lavora("p1", "p2"), immagine(2))[1], immagine(1)]
stato, ev = guarda(5)
chk("Jack passa a un altro computer: si vede quello, col suo nome", [e["t"] for e in ev] == ["pc", "vivo", "vivo", "pc", "vivo"] and ev[3]["d"] == {"nome": "Portatile"} and PC["chieste"][-1][0] == "p2", ev)

# ---------------------------------------------------------------- quando non va
lavora("p1")
from app import pc_schermo  # noqa: E402
vecchio = pc_schermo.esegui("schermo_mai_sentita", {})
PC["risposte"] = [vecchio]
chk("un programma vecchio, che non lo sa fare: basta cosi', senza errori", guarda()[1][-1]["d"] == {"perche": "basta"}, vecchio)
PC["risposte"] = [{"ok": False, "mai": True, "errore": "Su questo PC lo schermo si può vedere solo una foto alla volta."}]
chk("un PC che lampeggia a ogni foto: basta", guarda()[1][-1]["d"] == {"perche": "basta"})
PC["risposte"] = [{"ok": False, "errore": "Richiesta superata."}]
chk("guarda gia' da un altro collegamento: questo si chiude", guarda()[1][-1]["d"] == {"perche": "superata"})
R.RIPROVA = (0.05, 4)
PC["risposte"] = [{"ok": False, "errore": "PC1 non ha risposto in tempo."}, immagine(3)]
ev = guarda(3)[1]
chk("il PC salta un colpo: si riprova e si va avanti, e intanto non si fa credere che sia tutto uguale", [e["t"] for e in ev[:2]] == ["pc", "vivo"], ev)
PC["risposte"] = [{"ok": False, "errore": "PC1 non è raggiungibile adesso."}] * 9
ev = guarda()[1]
chk("non risponde piu': si smette, e il telefono riprovera'", ev[-1]["d"] == {"perche": "dopo"} and [e["t"] for e in ev] == ["pc", "fine"], ev)
PC["risposte"].clear()
R.DURATA, durata = 0.4, R.DURATA
ev = guarda()[1]
chk("ogni tanto ci si ricollega, cosi' si ricontrolla chi e'", ev[-1]["d"] == {"perche": "riprendi"}, ev[-1])
R.DURATA = durata

# ---------------------------------------------------------------- quanti insieme
PC["attesa"] = 0.2
aperti = []


def resta(chi):
    with httpx.Client(base_url=B, cookies=c.cookies, timeout=30) as cc, cc.stream("POST", "/api/chat/schermo", json={"c": CHAT, "chi": chi}) as r:
        aperti.append(r.status_code)
        for _ in r.iter_lines():
            if basta.is_set():
                return


basta = threading.Event()
fili = [threading.Thread(target=resta, args=(f"d{i}",), daemon=True) for i in range(R.INSIEME)]
[f.start() for f in fili]
aspetta(lambda: len(aperti) == R.INSIEME)
chk("telefono, tablet e uno appena caduto insieme si'", aperti == [200] * R.INSIEME, aperti)
chk("di piu' no", guarda(1)[0] == 429)
basta.set()
[f.join(5) for f in fili]
chk("chiudendoli il posto torna libero", aspetta(lambda: not R._APERTI), dict(R._APERTI))
PC["attesa"] = 0.01

# ---------------------------------------------------------------- quanto pesa
R.AL_SECONDO, solito = {False: 40_000, True: 80_000}, R.AL_SECONDO
R.SCORTA = 1
conta = {"n": 0}


def film(_a):
    conta["n"] += 1
    return immagine(conta["n"], 12_000)


PC["risposte"] = [film] * 400
t0 = time.time()
stato, ev = guarda(12, secondi=20)
passati = time.time() - t0
peso = sum(len(e["d"]["pezzi"][0][4]) for e in ev if e["t"] == "vivo")
chk("un film sullo schermo: la media resta quella decisa", 40_000 * passati * 0.6 < peso <= 40_000 * (passati + 1) + 14_000, (peso, passati))
chk("e quello che non e' partito non si accumula", conta["n"] <= len(ev) + 2, (conta["n"], len(ev)))
R.AL_SECONDO, R.SCORTA = solito, 4
PC["risposte"] = [immagine(1, 200_000), immagine(2)]
R.ASPETTA = 0.5
t0 = time.time()
ev = guarda(6)[1]
chk("dopo un'immagine pesante il telefono sa che il collegamento c'e'", [e["t"] for e in ev[:3]] == ["pc", "vivo", "ok"] and ev[1]["d"]["n"] == 1, [e["t"] for e in ev])
R.ASPETTA = 2.5
chk("il traffico del giorno e' contato", argini.SCHERMI.di[U] > 200_000, argini.SCHERMI.di[U])
a_testa, argini.SCHERMI.a_testa = argini.SCHERMI.a_testa, 100_000
chk("finita la parte di oggi: restano i passaggi scritti", guarda()[1][-1]["d"] == {"perche": "basta"})
argini.SCHERMI.a_testa = a_testa
PC["risposte"] = [immagine()]
chk("un numero scritto male non rompe niente", [e["t"] for e in guarda(2, n="boh", largo=[1])[1]] == ["pc", "vivo"])

# ---------------------------------------------------------------- gli altri dispositivi, e chi riapre la chat a meta'
manda = []
diretta_manda, diretta._manda = diretta._manda, lambda u, e, salta="", solo="": manda.append((e, salta))
dato = json.dumps({"pc": "p1", "nome": "PC1", "c": CHAT, "vivo": True})
diretta.inizio(U, CHAT, "scrivi a Verdolini", pagina="A")
manda.clear()
diretta.pezzo(U, CHAT, "schermo-pc", dato)
chk("gli altri dispositivi con la chat aperta lo sanno", manda == [({"t": "schermo", "c": CHAT, "d": dato}, "A")], manda)
chk("e anche chi apre la chat a meta' lavoro", diretta.istantanea(U, CHAT).get("schermo") == dato, diretta.istantanea(U, CHAT))
diretta.fine(U, CHAT)
diretta.inizio(U, CHAT, "", privata=True)
manda.clear()
diretta.pezzo(U, CHAT, "schermo-pc", dato)
chk("una chat col PIN agli altri dispositivi non lo dice", not manda and diretta.istantanea(U, CHAT) == {"privata": True}, manda)
diretta.fine(U, CHAT)
diretta._manda = diretta_manda

# ---------------------------------------------------------------- l'evento che fa partire tutto
eventi = []


def usa(versione, *gesti, detto="clicca", **pc):
    eventi.clear()
    ai_router.SCHERMI_IN_USO.clear()

    async def fai():
        ai_router._EVENTI.set(lambda t, d="": eventi.append((t, d)))
        luogo = {"pc": "p1", "pc_nome": "PC1", "cartella": ""}
        stato = {"username": U, "conv_id": CHAT, "modo": "auto", "luogo_pc": luogo, "user_message": detto, "chiesto": detto, "messages": [],
                 "pc_utente": [{"id": "p1", "nome": "PC1", "acceso": True, "in_linea": True, "versione": versione, "sistema": "Windows 11", **pc}]}
        for nome, a in gesti or [("pc_clicca", {"x": 1, "y": 2})]:
            await ai_router._esegui_schermo(stato, nome, a)
    asyncio.run(fai())
    return [json.loads(d) for t, d in eventi if t == "schermo-pc"]


e = usa("17")
chk("Jack comincia a usare lo schermo: l'evento dice quale chat, e che si puo' vedere dal vivo", e == [{"pc": "p1", "nome": "PC1", "c": CHAT, "vivo": True}], e or eventi)
chk("e da quel momento il server sa che schermo e'", R.in_uso(U, CHAT) == "p1", ai_router.SCHERMI_IN_USO)
chk("un programma vecchio: dal vivo no", [x["vivo"] for x in usa("16")] == [False])
chk("«Questo PC», dove ci sei davanti: no", [x["vivo"] for x in usa("17", questo=True)] == [False])
chk("il programma di oggi lo sa fare", int(pc_strumenti.VERSIONE) >= collegamento_pc.VERSIONE_VIVO)
chk("una domanda che Jack fa da solo: se il PC e' spento non promette avvisi", "schermo_vivo" in collegamento_pc._SENZA_AVVISO)

chk("mentre naviga nel suo browser, o guarda che cosa c'e' aperto, lo schermo non compare",
    not usa("20", ("pc_browser_apri", {"url": "verdolini.it"}), ("pc_finestre", {}), ("pc_elementi", {})), eventi)
fatte, vero = [], ai_router._esegui_browser


async def finto(stato, pc, nome, argomenti, modo):
    stato.setdefault("browser_dove", {})["1"] = "x"
    fatte.append((nome, argomenti.get("url")))
    return "Pagina aperta."
ai_router._esegui_browser = finto
chk("«analizza il sito di …»: il primo sguardo al computer diventa l'apertura del sito, e lo schermo non compare",
    not usa("20", ("pc_finestre", {"porta_davanti": "Ferramenta Verdolini"}), detto="analizza il sito di Ferramenta Verdolini sul browser")
    and fatte == [("pc_browser_apri", "Ferramenta Verdolini sito ufficiale")], (fatte, eventi))
ai_router._esegui_browser = vero
chk("compare quando tocca il computer, una volta sola", len(usa("20", ("pc_finestre", {}), ("pc_clicca", {"x": 1, "y": 2}), ("pc_clicca", {"x": 3, "y": 2}))) == 1, eventi)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.stdout.flush()
os._exit(0 if ok else 1)
