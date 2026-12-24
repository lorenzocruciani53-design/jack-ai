"""Le scadenze dei progetti (app/progetti_scadenze.py): trovate dal codice, dette da sole tre giorni prima e il giorno prima."""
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


from app import proattivo, promemoria, push
OGGI = date(2026, 12, 24)
def F(t, che="file", nome="Doc.txt", sigla="F1"): return pc.Fonte(sigla, nome, t, che)
def date_di(t, oggi=OGGI): return [s["data"] for s in ps.trova([F(t)], oggi)]
for t, d in {"La domanda di laurea va presentata entro il 15 gennaio 2027.": "2027-01-15", "Quota 32 € fino al 31 gennaio 2027, poi 40 €": "2027-01-31", "Iscrizioni aperte fino al 18 gennaio 2027.": "2027-01-18",
             "Scadenza: 20/04/2027": "2027-04-20", "Mi serve il nome entro il 20 gennaio 2027 per la comunicazione": "2027-01-20", "preventivo valido fino al 31 gennaio 2027": "2027-01-31", "Acconto 1.000 € entro il 15 marzo 2027": "2027-03-15",
             "Consegnare non oltre il 3 marzo 2027": "2027-03-03", "Scadenza iscrizioni: 5 marzo 2027": "2027-03-05", "devo consegnare la tesi entro il 26 febbraio": "2027-02-26", "Entro venerdì 12 febbraio 2027 serve la firma": "2027-02-12",
             "Deadline: March 3, 2027": "2027-03-03", "Please reply by February 10, 2027": "2027-02-10", "The offer expires on 2027-03-01": "2027-03-01", "Payment due on March 5, 2027": "2027-03-05",
             "Pagar antes del 5 de marzo de 2027": "2027-03-05", "À rendre avant le 5 mars 2027": "2027-03-05", "Zahlung bis spätestens 5. März 2027": "2027-03-05", "Entregar até 5 de março de 2027": "2027-03-05", "Ultimo giorno per l'iscrizione 9 gennaio 2027": "2027-01-09"}.items():
    chk(f"scadenza: {t}", date_di(t) == [d], date_di(t))
for t in ("Sala dal 3 maggio 2027 al 16 maggio 2027", "Inizio lavori: 11 gennaio 2027", "Consegna prevista: 27 gennaio 2027", "Prova finale: 22 marzo 2027", "da pagare entro il 5 di ogni mese", "Scaduto il 20 gennaio 2027", "Acconto pagato entro il 15 gennaio 2027",
          "Termine consegnato entro il 3 marzo 2020", "Vorrei finire entro marzo 2027", "Siamo aperti dal 7 gennaio 2027 fino al 9 gennaio 2027", "Garanzia valida fino al 3 marzo 2028", "nato il 3 marzo 1980", "Il torneo è l'8 maggio 2027", "I met him by the lake on March 3, 2027",
          "Preventivo del 03/12/2026", "Entro il 40 febbraio 2027", "Entro il 1 novembre"):
    chk(f"non è una scadenza: {t}", date_di(t) == [], date_di(t))
s = ps.trova([F("Paga entro il 3 marzo 2027\nEntro il 2 febbraio 2027 firma"), F("Paga entro il 3 marzo 2027", sigla="F2")], OGGI)
chk("in ordine e senza doppioni", [x["data"] for x in s] == ["2027-02-02", "2027-03-03"], s)
chk("una riga lunghissima si taglia", len(ps.trova([F("Parole " * 40 + "da consegnare entro il 3 marzo 2027 " + "altre " * 20)], OGGI)[0]["testo"]) < 160)

for n in ("lia", "ugo"): users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)
OGGI = datetime.now(piani._fuso()).date(); FRA = lambda g: OGGI + timedelta(g)
async def finta(messaggi, campo, evita=()): raise RuntimeError("ferme")
ai_router.testo_in_gara = finta; pc.RIPROVA = (0,)
mandate = []
push.manda = lambda u, titolo, corpo, url="/", extra=None: mandate.append((u, titolo, corpo, url)) or 1
def alle(g, ora=10): return datetime.combine(FRA(g), datetime.min.time()).replace(hour=ora, tzinfo=promemoria.FUSO)
with TestClient(main.app) as c, TestClient(main.app) as altro:
    c.post("/login", data={"username": "lia", "password": "segreta123"}); altro.post("/login", data={"username": "ugo", "password": "segreta123"})
    pid = c.post("/api/projects", json={"name": "Tesi"}).json()["id"]; U = f"/api/projects/{pid}"
    testo = f"Domanda da presentare entro il {FRA(10):%d/%m/%Y}\nBozza entro il {FRA(20):%d/%m/%Y}\nLezione il {FRA(5):%d/%m/%Y}"
    c.post(U + "/file", files={"file": ("Regolamento.txt", testo.encode(), "text/plain")}); c.get(U + "/vivo?guarda=1")
    for _ in range(100):
        d = c.get(U + "/vivo").json()
        if not d["al_lavoro"]: break
        time.sleep(0.05)
    chk("le scadenze si vedono anche con le AI ferme", [s["data"] for s in d["scadenze"]] == [FRA(10).isoformat(), FRA(20).isoformat()] and d["scadenze"][0]["da"] == "Regolamento.txt", d["scadenze"])
    def giorno(g, ora=10):
        m = proattivo.scegli("lia", alle(g, ora))
        if m: proattivo.manda("lia", m, FRA(g))
        return m
    chk("dieci giorni prima: zitto", giorno(0) is None and giorno(5) is None)
    chk("di notte: zitto", giorno(7, 23) is None)
    m = giorno(7); chk("tre giorni prima avvisa", m and "3" in m["titolo"] and "Tesi" in m["testo"] and "Domanda" in m["testo"], m)
    chk("la chat nasce nel progetto", any(x.get("project_id") == pid for x in storage.elenca_conversazioni("lia")) and mandate[-1][0] == "lia" and mandate[-1][3].startswith("/chat?c="), mandate)
    chk("due giorni prima non si ripete", giorno(8) is None)
    m = giorno(9); chk("il giorno prima avvisa ancora", m and m["titolo"].startswith("Domani"), m)
    chk("il giorno stesso basta così", giorno(10) is None and len(mandate) == 2)
    sid = d["scadenze"][1]["id"]
    chk("un altro non la tocca", altro.post(f"{U}/scadenze/{sid}/fatta").status_code == 404)
    r = c.post(f"{U}/scadenze/{sid}/fatta").json(); chk("fatta: sparisce e non avvisa", sid not in [s["id"] for s in r["scadenze"]] and proattivo.scegli("lia", alle(17)) is None, r["scadenze"])
    ps.salva("lia", pid, ps.trova(pc.materiale("lia", storage.ottieni_progetto("lia", pid), vivi.leggi(pid), [])[0], OGGI)); chk("e non torna al controllo dopo", sid not in [s["id"] for s in vivi.leggi(pid)["_scadenze"]])
    def nuovo(testo):
        q = storage.crea_progetto("lia", "Gara")["id"]; ps.salva("lia", q, ps.trova([F(testo)], OGGI)); return q
    q = nuovo(f"Iscriversi entro il {FRA(33):%d/%m/%Y}"); storage.aggiorna_progetto("lia", q, {"locked": True})
    chk("col PIN non se ne parla in una notifica", proattivo.scegli("lia", alle(30)) is None); storage.aggiorna_progetto("lia", q, {"locked": False})
    chk("senza PIN sì", proattivo.scegli("lia", alle(30)) is not None)
    preferenze.imposta("lia", {"pro_progetti": False}); chk("spento nelle impostazioni: zitto", proattivo.scegli("lia", alle(30)) is None); preferenze.imposta("lia", {"pro_progetti": True})
    c.delete(f"/api/projects/{q}"); time.sleep(0.3)
    chk("eliminato il progetto, niente avviso e niente resti", proattivo.scegli("lia", alle(30)) is None and q not in (preferenze.interni("lia").get("_progetti_scadenze") or {}), preferenze.interni("lia").get("_progetti_scadenze"))
print("TUTTO OK" if ok else "CI SONO ERRORI"); sys.stdout.flush(); os._exit(0 if ok else 1)
