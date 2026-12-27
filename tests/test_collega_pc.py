"""Collegare, scollegare e ricollegare i PC: «Avviare la connessione?» dal PC e dal telefono, «Scollega per
ora» / «Ricollega» da ogni dispositivo, «Per sempre» anche a PC spento. Con un server vero (porta libera) e
l'agente vero (app/agente_pc.py) su cartelle di prova: niente rete, niente Jack vero, niente schermo."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="lorenzo.prova:plus", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import shutil, socket, tempfile, threading, time

PROVA = _pl.Path(tempfile.mkdtemp(prefix="jack_collega_"))
os.environ["JACK_PC_DATI"] = str(PROVA / "pc")

import httpx
import uvicorn
from app import agente_pc, ai_router, collegamento_pc, main, pc_strumenti, piani, preferenze, push, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

def porta_libera():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def finche(f, secondi=12):
    fine = time.time() + secondi
    while time.time() < fine:
        v = f()
        if v:
            return v
        time.sleep(0.1)
    return f()

agente_pc.PORTA_TURNO = porta_libera()  # mai quella vera: su questo PC puo' esserci Jack acceso
PORTA = porta_libera()
BASE = f"http://127.0.0.1:{PORTA}"
U = "lorenzo.prova"
users.registra(U, "prova@example.com", "password123", confermata=True)
users.registra("altra.persona", "altra@example.com", "password123", confermata=True)
piani.ammette_vero = piani.ammette
piani.ammette = lambda u, cosa: u != "altra.persona" if cosa == "jack_code" else piani.ammette_vero(u, cosa)

notifiche, eseguite = [], []
push.manda = lambda utente, titolo, corpo, url="/": notifiche.append((utente, corpo, url)) or 1
def esegui_finto(azione, a):
    eseguite.append(azione)
    if azione == "lento":
        time.sleep(3)
    return {"ok": True, "testo": "fatto"}
pc_strumenti.esegui = esegui_finto

server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error", lifespan="off"))
threading.Thread(target=server.run, daemon=True).start()
finche(lambda: server.started)

def entra(u=U):
    c = httpx.Client(base_url=BASE, timeout=20, follow_redirects=False)
    c.post("/login", data={"username": u, "password": "password123"})
    return c

fermo_servizio = threading.Event()
try:
    pc, tel = entra(), entra()
    MIO = agente_pc.pc_id()
    def elenco(c=tel):
        return c.get("/api/code/pc").json()
    def riga(c=tel):
        return next((x for x in elenco(c)["pc"] if x["id"] == MIO), {})
    def chiedi(azione="info"):
        return tel.post("/api/code/cartelle", json={"pc": MIO, "percorso": ""})

    # ---------------------------------------------------------------- la domanda, su PC e telefono
    r = pc.post("/api/code/pc/proposta", json={"pc_id": MIO, "sistema": "Windows", "host": "PORTATILE"}).json()
    chk("il PC si annuncia: in attesa", r == {"stato": "attesa", "pc_id": MIO}, r)
    d = tel.get("/api/promemoria/dovuti?pc=1").json()
    chk("il telefono sa che c'e' un computer da collegare", d["pc"] and d["pc"][0]["id"] == MIO and d["pc"][0]["host"] == "PORTATILE", d)
    chk("senza chiederlo i promemoria restano come prima", tel.get("/api/promemoria/dovuti").json()["pc"] == [])
    chk("compare tra i PC da collegare", [x["id"] for x in elenco()["proposte"]] == [MIO] and not elenco()["pc"])
    for _ in range(3):
        pc.post("/api/code/pc/proposta", json={"pc_id": MIO, "sistema": "Windows"})
    finche(lambda: notifiche)   # parte in sottofondo: su una macchina lenta arriva dopo la risposta
    time.sleep(0.5)             # e se ce ne fosse una seconda, si vedrebbe
    chk("una notifica sola", len(notifiche) == 1 and notifiche[0][0] == U and notifiche[0][2] == "/code", notifiche)
    altra = entra("altra.persona")
    chk("senza Jack Code: niente", altra.get("/api/code/pc").status_code == 402 and altra.get("/api/promemoria/dovuti?pc=1").json()["pc"] == []
        and altra.post("/api/code/pc/proposta", json={"pc_id": MIO}).status_code == 402)
    chk("id strano rifiutato", pc.post("/api/code/pc/proposta", json={"pc_id": "../../x"}).status_code == 400)
    chk("risposta a un computer che non c'e'", tel.post("/api/code/pc/proposta/inventato-0123456789", json={"si": True}).status_code == 404)

    tel.post(f"/api/code/pc/proposta/{MIO}", json={"si": False})
    chk("«Non ora»: la domanda non torna", tel.get("/api/promemoria/dovuti?pc=1").json()["pc"] == [])
    chk("ma resta nell'elenco, per collegarlo quando vuoi", elenco()["proposte"][0]["rimandata"] is True)
    chk("il PC lo sa", pc.post("/api/code/pc/proposta", json={"pc_id": MIO}).json()["stato"] == "no")
    tel.post(f"/api/code/pc/proposta/{MIO}", json={"si": True})
    chk("si' dal telefono: il PC lo sa", pc.post("/api/code/pc/proposta", json={"pc_id": MIO}).json()["stato"] == "si")

    # ---------------------------------------------------------------- il PC si collega davvero
    threading.Thread(target=agente_pc.servizio, args=(BASE, fermo_servizio), daemon=True).start()
    codice = pc.post("/api/code/pc/codice", json={"pc_id": MIO}).json()["codice"]
    agente_pc.salva_config(BASE, codice)
    chk("collegato", finche(lambda: riga().get("acceso")), elenco())
    chk("si chiama PC1", riga()["nome"] == "PC1" and not riga()["pausa"])
    chk("la domanda e' finita", elenco()["proposte"] == [] and pc.post("/api/code/pc/proposta", json={"pc_id": MIO}).json()["stato"] == "collegato")
    chk("Jack ci lavora", chiedi().status_code == 200 and eseguite == ["cartelle"], eseguite)

    # ---------------------------------------------------------------- per ora, dal telefono
    eseguite.clear()
    chk("«Per ora» dal telefono", tel.post(f"/api/code/pc/{MIO}/pausa", json={"pausa": True}).json() == {"pausa": True})
    v = riga()
    chk("in elenco: scollegato per ora, ma raggiungibile", v["pausa"] and not v["acceso"] and v["in_linea"], v)
    r = chiedi()
    chk("Jack non lo usa piu', e dice come ricollegarlo", r.status_code == 400 and "scollegato per ora" in r.json()["error"] and not eseguite, r.text)
    chk("il PC lo sa", finche(agente_pc.in_pausa))
    stato = {"username": U, "conv_id": "x", "pc_utente": collegamento_pc.elenco(U), "luogo_pc": None}
    chk("Jack sa che e' in pausa", "ricollegalo" in ai_router._pc_scelto(stato, "PC1") and "scollegato per ora" in ai_router._prompt_pc_utente(stato["pc_utente"], "auto"))
    agente_pc.ferma_thread()   # cade la linea: la pausa resta
    agente_pc._thread["codice"] = ""
    chk("cade la linea", finche(lambda: not riga()["in_linea"]), riga())
    # riprova dopo 30 secondi, piu' quello che ci mette PowerShell a finire: su un computer lento passa i 45
    chk("e ritorna, ancora in pausa", finche(lambda: riga()["in_linea"], 90) and riga()["pausa"] and not riga()["acceso"], riga())

    # ---------------------------------------------------------------- ricollegare con un tocco
    tel.post(f"/api/code/pc/{MIO}/pausa", json={"pausa": False})
    chk("«Ricollega» dal telefono: subito pronto", riga()["acceso"] and chiedi().status_code == 200, riga())
    chk("anche il PC lo sa", finche(lambda: not agente_pc.in_pausa()))
    agente_pc.metti_pausa(True)   # dal menu vicino all'orologio
    chk("«Per ora» dal PC: si vede dal telefono", finche(lambda: riga()["pausa"]), riga())
    chk("detto una volta sola", finche(lambda: agente_pc._leggi_pausa() == {"pausa": True, "da_dire": False}), agente_pc._leggi_pausa())
    agente_pc.metti_pausa(False)
    chk("«Ricollega» dal PC", finche(lambda: riga()["acceso"]), riga())

    # Mentre Jack sta facendo qualcosa: si ferma subito.
    esito = {}
    def lenta():
        t = time.time()
        esito["r"] = tel.post("/api/code/schermo", json={"pc": MIO})
        esito["t"] = time.time() - t
    vero = pc_strumenti.esegui
    pc_strumenti.esegui = lambda az, a: (time.sleep(4), {"ok": True})[1]
    t = threading.Thread(target=lenta); t.start(); time.sleep(0.6)
    pc.post(f"/api/code/pc/{MIO}/pausa", json={"pausa": True}); t.join(10)
    pc_strumenti.esegui = vero
    chk("scollegando, quello che Jack stava facendo finisce subito", esito["t"] < 3 and esito["r"].status_code == 400 and "scollegato" in esito["r"].text, (esito["t"], esito["r"].text))

    # ---------------------------------------------------------------- a PC spento
    agente_pc.metti_pausa(True, da_dire=False)
    fermo_servizio.set()
    chk("spento", finche(lambda: not riga()["in_linea"]), riga())
    tel.post(f"/api/code/pc/{MIO}/pausa", json={"pausa": False})
    v = riga()
    chk("«Ricollega» a PC spento: vale da quando si accende", not v["pausa"] and not v["acceso"], v)
    fermo_servizio = threading.Event()
    threading.Thread(target=agente_pc.servizio, args=(BASE, fermo_servizio), daemon=True).start()
    chk("acceso: collegato, non piu' in pausa", finche(lambda: riga()["acceso"]) and finche(lambda: not agente_pc.in_pausa()), riga())

    fermo_servizio.set()
    finche(lambda: not riga()["in_linea"])
    agente_pc.metti_pausa(True)   # scollegato dal PC mentre non c'e' rete
    fermo_servizio = threading.Event()
    threading.Thread(target=agente_pc.servizio, args=(BASE, fermo_servizio), daemon=True).start()
    chk("scollegato senza rete: il server lo sa appena torna", finche(lambda: riga()["in_linea"]) and riga()["pausa"], riga())
    tel.post(f"/api/code/pc/{MIO}/pausa", json={"pausa": False})

    # ---------------------------------------------------------------- l'altro account non tocca i miei PC
    users.registra("intruso.plus", "intruso@example.com", "password123", confermata=True)
    intruso = entra("intruso.plus")
    chk("un altro account non lo scollega", intruso.post(f"/api/code/pc/{MIO}/pausa", json={"pausa": True}).status_code == 404 and riga()["acceso"])
    intruso.delete(f"/api/code/pc/{MIO}")
    chk("ne' lo toglie", riga().get("acceso"))

    # ---------------------------------------------------------------- per sempre
    tel.delete(f"/api/code/pc/{MIO}")
    chk("«Per sempre»: sparisce", riga() == {})
    chk("il PC non si ricollega piu' da solo", finche(lambda: agente_pc.leggi_config() is None) and agente_pc.rifiutato())
    time.sleep(2.5)
    chk("e non ricompare", riga() == {})
    codice = pc.post("/api/code/pc/codice", json={"pc_id": MIO}).json()["codice"]
    agente_pc.segna_rifiuto(False); agente_pc.salva_config(BASE, codice)
    chk("«Collega» da quel PC: torna", finche(lambda: riga().get("acceso")), elenco())

    # Per sempre a PC spento: prima, appena si riaccendeva, ricompariva.
    fermo_servizio.set()
    finche(lambda: not riga()["in_linea"])
    tel.delete(f"/api/code/pc/{MIO}")
    chk("tolto a PC spento", riga() == {})
    fermo_servizio = threading.Event()
    threading.Thread(target=agente_pc.servizio, args=(BASE, fermo_servizio), daemon=True).start()
    chk("riacceso: lo sa e non ricompare", finche(lambda: agente_pc.leggi_config() is None) and agente_pc.rifiutato() and riga() == {}, elenco())

    # Dal menu vicino all'orologio: sparisce anche dall'elenco.
    codice = pc.post("/api/code/pc/codice", json={"pc_id": MIO}).json()["codice"]
    agente_pc.segna_rifiuto(False); agente_pc.salva_config(BASE, codice)
    chk("di nuovo collegato", finche(lambda: riga().get("acceso")), elenco())
    agente_pc.scollega_per_sempre()
    chk("«Per sempre» dal PC: via anche dall'elenco", finche(lambda: riga() == {}) and agente_pc.rifiutato(), elenco())

    # ---------------------------------------------------------------- regole dei tempi
    dati = {}
    def con(**v):
        preferenze.aggiorna_interni(U, lambda d: d.__setitem__("_pc_proposte", {"pc-vecchio-0123456789": v}))
    ora = int(time.time())
    con(stato="attesa", visto=ora - 11 * 60)
    chk("Jack chiuso su quel computer: la domanda sparisce", collegamento_pc.proposte(U) == [])
    con(stato="si", deciso=ora - 2 * 3600, visto=ora - 2 * 3600)
    chk("un si' vecchio non vale piu': si richiede", collegamento_pc.proponi(U, "pc-vecchio-0123456789", "Windows") == ("attesa", True))
    con(stato="no", deciso=ora - 8 * 86400, visto=ora)
    chk("«Non ora» vale una settimana", collegamento_pc.proponi(U, "pc-vecchio-0123456789", "Windows") == ("attesa", True))
    con(stato="no", deciso=ora - 3600, visto=ora - 600)
    chk("prima della settimana non si richiede", collegamento_pc.proponi(U, "pc-vecchio-0123456789", "Windows") == ("no", False))
    con(stato="si", deciso=ora, visto=ora - 600)
    chk("il si' del telefono non si perde aggiornando la presenza", collegamento_pc.proponi(U, "pc-vecchio-0123456789", "Windows") == ("si", False))
    for i in range(9):
        collegamento_pc.proponi(U, f"pc-numero-{i}-0123456789", "x" * 500, "y" * 500)
    tutte = preferenze.interni(U)["_pc_proposte"]
    chk("mai piu' di 5 in attesa, testi corti", len(tutte) == 5 and all(len(v["sistema"]) <= 60 and len(v["host"]) <= 40 for v in tutte.values()))
finally:
    fermo_servizio.set()
    agente_pc.ferma_thread()
    time.sleep(0.5)
    server.should_exit = True
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
