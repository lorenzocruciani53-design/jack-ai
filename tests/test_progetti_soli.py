"""I progetti seguiti da soli: ricontrollati dopo una chat (app/progetti_soli.py) e «Da quando manchi» (app/progetti_rientro.py)."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import json
import asyncio, json, time
from datetime import date, datetime, timedelta
from fastapi.testclient import TestClient
from app import ai_router, main, media, piani, preferenze, progetti_controllo as pc, progetti_scadenze as ps, progetti_vivi as vivi, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


from app import progetti_soli as soli, progetti_rientro as rientro
from app import proattivo, promemoria, push

for n in ("lia", "ugo"): users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)
pc.RIPROVA = (0,); pc.ATTESA = 4
OGGI = datetime.now(piani._fuso()).date()
ferme, chiamate, voto, trova_ai = [False], [], ["si"], [True]
ERR = {"tipo": "scontro", "titolo": "La sala e il catering hanno due giorni diversi", "spiega": "", "prove": [{"fonte": "F1", "frase": "Sala prenotata il 19 giugno 2027"}, {"fonte": "C1", "frase": "catering confermato per il 12 giugno 2027"}]}
async def finta(messaggi, campo, evita=()):
    if ferme[0]: raise RuntimeError("ferme")
    s, u = messaggi[0]["content"], messaggi[1]["content"]; chiamate.append(s[:20])
    if s == pc.TROVA:
        c = next((k for k in ("C1", "C2") if f"[{k}]" in u and "catering confermato" in u), "")
        return json.dumps({"problemi": [ERR] if c and trova_ai[0] else []}), "uno"
    if s in (pc.RILEGGI, pc.DUBBI):
        return json.dumps({"voti": [{"n": n, "perche": "x", "voto": voto[0]} for n in range(1, 9)]}), "due"
    if "bozze" in s[-400:]: return json.dumps({"bozze": []}), "uno"
    return json.dumps({"cosa": "Organizzi il matrimonio di giugno.", "tappe": [{"nome": x, "fatta": False} for x in ("Sala", "Catering", "Inviti")], "prossimo": "Chiamare la sala", "ricordi": []}), "uno"
ai_router.testo_in_gara = finta
mandate = []
push.manda = lambda u, titolo, corpo, url="/", extra=None: mandate.append((u, titolo, corpo, url)) or 1
def alle(g=0, ora=10): return datetime.combine(OGGI + timedelta(g), datetime.min.time()).replace(hour=ora, tzinfo=promemoria.FUSO)
def fai(dopo=soli.QUIETE + 5): return asyncio.run(soli.giro(time.time() + dopo))
def aspetta(c, U):
    for _ in range(200):
        d = c.get(U + "/vivo").json()
        if not d["al_lavoro"]: return d
        time.sleep(0.03)
def ieri(pid, ore=10): vivi.cambia(pid, lambda d: d["_visto"].update(t=int(time.time()) - ore * 3600))
def domani(pid):  # un altro giorno: si puo' ricontrollare da solo, e i controlli della persona ripartono
    vivi.cambia(pid, lambda d: d.pop("_solo", None)); preferenze.aggiorna_interni("lia", lambda d: d.pop("_controlli", None))
def scrive(pid, testo):
    c = storage.crea_conversazione("lia", None); storage.aggiorna_conversazione("lia", c["id"], {"project_id": pid}); storage.salva_messaggio(c["id"], "user", testo); soli.segna("lia", pid); return c

with TestClient(main.app) as c, TestClient(main.app) as altro:
    c.post("/login", data={"username": "lia", "password": "segreta123"}); altro.post("/login", data={"username": "ugo", "password": "segreta123"})
    pid = c.post("/api/projects", json={"name": "Matrimonio"}).json()["id"]; U = f"/api/projects/{pid}"
    c.post(U + "/file", files={"file": ("Sala.txt", "Villa dei Cedri\nSala prenotata il 19 giugno 2027\nCapienza 120 persone, caparra versata".encode(), "text/plain")}); c.get(U + "/vivo?guarda=1")
    d = aspetta(c, U); chk("prima volta: niente «Da quando manchi»", d["rientro"] == [] and d["trovati"] == [], d["rientro"])
    chk("nessuno ne ha parlato: non controlla niente", fai() == 0)
    prime = len(chiamate); scrive(pid, "Ho il catering confermato per il 12 giugno 2027, siamo in 95")
    chk("la coda sta anche nel database", list((preferenze.interni(soli.RIGA).get("_coda") or {})) == [pid])
    chk("appena scritto: aspetta che abbia finito", fai(60) == 0 and len(chiamate) == prime)
    ieri(pid); chk("mezz'ora dopo controlla da solo", fai() == 1 and len(chiamate) > prime and [x["titolo"] for x in vivi.leggi(pid)["_trovati"]] == [ERR["titolo"]], vivi.leggi(pid).get("_trovati"))
    chk("fatto: esce dalla coda", pid not in soli._CODA and not preferenze.interni(soli.RIGA)["_coda"] and fai() == 0)
    m = proattivo.scegli("lia", alle()); chk("l'errore nuovo si dice, una volta", m and m["progetto"] == pid and ERR["titolo"] in m["testo"] and "Matrimonio" in m["testo"], m)
    chk("di notte no", proattivo.scegli("lia", alle(ora=23)) is None)
    storage.aggiorna_progetto("lia", pid, {"locked": True}); chk("col PIN no", proattivo.scegli("lia", alle()) is None); storage.aggiorna_progetto("lia", pid, {"locked": False})
    proattivo.manda("lia", m, OGGI); chk("mai due volte", proattivo.scegli("lia", alle(1)) is None and len(mandate) == 1, mandate)
    d = c.get(U + "/vivo?guarda=1").json(); chk("al ritorno: solo quello che è cambiato", [(r["che"], r["testo"]) for r in d["rientro"]] == [("nuovo", ERR["titolo"])], d["rientro"])
    aspetta(c, U); d = c.get(U + "/vivo?guarda=1").json(); chk("riaperto subito dopo: c'è ancora", len(d["rientro"]) == 1); aspetta(c, U)
    chk("un altro non lo chiude", altro.delete(U + "/rientro").status_code == 404)
    chk("letto: si chiude e non torna", c.delete(U + "/rientro").json()["rientro"] == [] and c.get(U + "/vivo?guarda=1").json()["rientro"] == []); aspetta(c, U)
    ieri(pid); chk("niente di nuovo: zitto", c.get(U + "/vivo?guarda=1").json()["rientro"] == []); aspetta(c, U)

    # Un errore vero non sparisce perche' oggi l'AI non l'ha rivisto; se chi rilegge dice che non vale piu', si'.
    trova_ai[0] = False; domani(pid); c.post(U + "/controlla"); d = aspetta(c, U)
    chk("l'AI non lo rivede: resta", [x["titolo"] for x in d["trovati"]] == [ERR["titolo"]], d["trovati"])
    voto[0] = "no"; domani(pid); scrive(pid, "Ho spostato il catering al 19 giugno 2027"); ieri(pid); chk("risolto in chat: ricontrolla", fai() == 1)
    d = c.get(U + "/vivo?guarda=1").json(); chk("e al ritorno lo dice", [(r["che"], r["testo"]) for r in d["rientro"]] == [("via", ERR["titolo"])] and d["trovati"] == [], d["rientro"]); aspetta(c, U)
    voto[0], trova_ai[0] = "si", True

    # Quando non deve
    scrive(pid, "altra cosa"); prime = len(chiamate); chk("una volta al giorno per progetto", fai() == 0 and len(chiamate) == prime and pid in soli._CODA)
    chk("il giorno dopo sì", (domani(pid), fai())[1] == 1)
    domani(pid); preferenze.aggiorna_interni("lia", lambda d: d.__setitem__("_controlli", [piani._oggi(), vivi.CONTROLLI[piani.piano_di("lia")] // 2 + 1])); scrive(pid, "ancora"); chk("non le mangia i controlli di oggi", fai() == 0 and pid in soli._CODA)
    domani(pid); ferme[0] = True; chk("AI ferme: riprova dopo", fai() == 1 and pid in soli._CODA and "_solo" not in vivi.leggi(pid)); ferme[0] = False
    chk("e non le conta un controllo", (preferenze.interni("lia").get("_controlli") or [0, 0])[1] == 0, preferenze.interni("lia").get("_controlli"))
    chk("troppo vecchio: lascia stare", fai(soli.VECCHIA + 60) == 0 and pid not in soli._CODA)
    scrive(pid, "x"); storage.aggiorna_progetto("lia", pid, {"locked": True}); prime = len(chiamate); chk("un progetto col PIN non si tocca", fai() == 0 and len(chiamate) == prime and pid not in soli._CODA); storage.aggiorna_progetto("lia", pid, {"locked": False})
    preferenze.imposta("lia", {"pro_progetti": False}); scrive(pid, "y"); chk("spento nelle impostazioni: niente", pid not in soli._CODA and fai() == 0); preferenze.imposta("lia", {"pro_progetti": True})
    soli._fatti[:] = [piani._oggi(), soli.AL_GIORNO]; scrive(pid, "z"); chk("il tetto di tutto Jack", fai() == 0 and pid in soli._CODA); soli._fatti[:] = ["", 0]
    soli._CODA.clear(); soli._letta = False; domani(pid); chk("dopo un riavvio la coda c'è ancora", fai() == 1)

    # Le scadenze, al ritorno
    vivi.cambia(pid, lambda d: (d.__setitem__("_visto", {"t": 1, "giorno": (OGGI - timedelta(10)).isoformat(), "trovati": [[x["id"], x["titolo"]] for x in d.get("_trovati") or []], "scadenze": [["a", (OGGI - timedelta(2)).isoformat(), "Paga la caparra"], ["b", (OGGI - timedelta(3)).isoformat(), "Gia' fatta"]]}),
        d.__setitem__("_scadenze_via", ["b"]), d.__setitem__("_scadenze", [{"id": "c", "data": (OGGI + timedelta(5)).isoformat(), "testo": "Scegli il menu", "da": ""}, {"id": "e", "data": (OGGI + timedelta(40)).isoformat(), "testo": "Lontana", "da": ""}])))
    r = rientro.guarda(pid, True); chk("scaduta e vicina, non quella fatta né la lontana", [(x["che"], x["testo"]) for x in r] == [("scaduta", "Paga la caparra"), ("vicina", "Scegli il menu")], r)
    c.delete(U); time.sleep(0.4); chk("eliminato: non resta niente", pid not in soli._CODA and pid not in (preferenze.interni("lia").get("_progetti_novita") or {}) and not vivi.leggi(pid), vivi.leggi(pid))
print("TUTTO OK" if ok else "CI SONO ERRORI"); sys.stdout.flush(); os._exit(0 if ok else 1)
