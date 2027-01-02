"""Un progetto che nasce da una frase (app/progetti_nascita.py), con un'AI finta."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import json
import asyncio, json, time
from fastapi.testclient import TestClient
from app import ai_router, main, media, piani, preferenze, progetti_controllo as pc, progetti_nascita as pn, progetti_vivi as vivi, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


FRASE = "Voglio rifare il bagno entro marzo 2027, ho al massimo 8.000 euro"
for f, n in {FRASE: "Rifare il bagno entro marzo 2027", "ciao jack, devo organizzare la festa di Lia. Siamo in 20": "Ciao jack", "tesi": "Tesi", "I want to open a small bakery in June": "Open a small bakery in June",
             "": "Progetto"}.items():
    chk(f"nome provvisorio da «{f[:30]}»", pn.nome_da(f) == n or (n == "Ciao jack" and pn.nome_da(f)), pn.nome_da(f))
BUONA = {"nome": "Bagno nuovo", "cosa": "Rifai il bagno con al massimo 8.000 euro.", "tappe": [{"nome": x, "fatta": False} for x in ("Preventivi", "Materiali", "Lavori")], "prossimo": "Chiedere tre preventivi", "servono": ["Il preventivo della ditta", "Le misure del bagno", "il preventivo della ditta"]}
b = pn.pulisci(BUONA, FRASE)
chk("scheda buona, documenti senza doppioni", b["nome"] == "Bagno nuovo" and b["servono"] == ["Il preventivo della ditta", "Le misure del bagno"] and len(b["scheda"]["tappe"]) == 3, b)
b = pn.pulisci({**BUONA, "nome": "Bagno da 9.000", "cosa": "Rifai il bagno. Di solito costa 6.500 euro. Hai 8.000 euro.", "servono": ["Un preventivo sotto i 7.000 euro", 3, None]}, FRASE)
chk("niente cifre che la persona non ha detto", b["nome"] == "" and "6.500" not in b["scheda"]["cosa"] and "8.000" in b["scheda"]["cosa"] and b["servono"] == [], b)
chk("risposte rotte: nessuna scheda", pn.pulisci(None, FRASE) is None and pn.pulisci({"cosa": 3}, FRASE) is None and pn.pulisci([], FRASE) is None)

DICE, chiamate = {"r": BUONA}, []
async def finta(messaggi, campo, evita=()):
    chiamate.append(messaggi)
    await asyncio.sleep(0.15)
    if isinstance(DICE["r"], Exception): raise DICE["r"]
    return json.dumps(DICE["r"], ensure_ascii=False), "super"
ai_router.testo_in_gara = finta
pc.RIPROVA = (0,)
for n in ("lia", "ugo"): users.registra(n, f"{n}@prova.it", "segreta123", confermata=True)
with TestClient(main.app) as c, TestClient(main.app) as altro:
    chk("senza accesso no", c.post("/api/projects/nasce", json={"frase": FRASE}).status_code == 401)
    c.post("/login", data={"username": "lia", "password": "segreta123"}); altro.post("/login", data={"username": "ugo", "password": "segreta123"})
    def aspetta(pid):
        for _ in range(100):
            d = c.get(f"/api/projects/{pid}/vivo?guarda=1").json()
            if not d["al_lavoro"]: return d
            time.sleep(0.05)
        return d
    chk("frase vuota", c.post("/api/projects/nasce", json={"frase": " a "}).status_code == 400)
    t0 = time.time(); r = c.post("/api/projects/nasce", json={"frase": FRASE}).json(); pid = r["id"]
    d = c.get(f"/api/projects/{pid}/vivo").json()
    chk("nasce subito col nome dalla frase, e Jack lavora", r["name"].startswith("Rifare il bagno") and (d["al_lavoro"] or d["nome"] == "Bagno nuovo"), (r, d))   # su un computer svelto il lavoro puo' essere gia' finito
    d = aspetta(pid)
    chk("poi nome, tappe, primo passo e documenti", d["nome"] == "Bagno nuovo" and d["scheda"]["prossimo"] == "Chiedere tre preventivi" and len(d["servono"]) == 2, d)
    chk("una richiesta sola, e senza file nessun controllo", len(chiamate) == 1, len(chiamate))
    chk("un altro non lo vede", altro.get(f"/api/projects/{pid}/vivo").status_code == 404)
    p = storage.ottieni_progetto("lia", pid); fonti = pc.materiale("lia", p, vivi.leggi(pid), [])[0]
    chk("la frase vale come parola sua, nei controlli", [f.che for f in fonti] == ["nascita"] and fonti[0].trova("al massimo 8.000 euro"))
    chk("e sta tra i suoi dati da scaricare", vivi.da_esportare(pid)["come_e_nato"] == FRASE)
    r = c.post("/api/projects/nasce", json={"frase": FRASE, "name": "Il mio bagno", "instructions": "Sii breve"}).json(); d = aspetta(r["id"])
    chk("il nome scelto da lei resta", d["nome"] == "Il mio bagno" and d["scheda"] and storage.ottieni_progetto("lia", r["id"])["instructions"] == "Sii breve", d)
    r = c.post("/api/projects/nasce", json={"frase": FRASE}).json(); storage.aggiorna_progetto("lia", r["id"], {"name": "Cambiato da me"}); d = aspetta(r["id"])
    chk("cambiato intanto: non si tocca", d["nome"] == "Cambiato da me", d["nome"])
    r = c.post("/api/projects/nasce", json={"frase": FRASE}).json(); c.delete(f"/api/projects/{r['id']}"); time.sleep(0.4)
    chk("eliminato intanto: non rinasce", vivi.leggi(r["id"]) == {} and storage.ottieni_progetto("lia", r["id"]) is None, vivi.leggi(r["id"]))
    vivi.cambia(r["id"], lambda x: x.update(_scheda={"cosa": "tardi"}))   # il lavoro che scrive un attimo dopo l'eliminazione
    chk("e chi scrive un attimo dopo non lo fa rinascere", vivi.leggi(r["id"]) == {}, vivi.leggi(r["id"]))
    DICE["r"] = RuntimeError("ferme"); r = c.post("/api/projects/nasce", json={"frase": FRASE}).json(); d = aspetta(r["id"])
    chk("AI ferme: il progetto c'è lo stesso", d["nome"].startswith("Rifare il bagno") and d["scheda"] is None and not d["servono"], d)
    preferenze.aggiorna_interni("lia", lambda x: x.__setitem__("_nascite", [piani._oggi(), pn.AL_GIORNO])); n = len(chiamate); DICE["r"] = BUONA
    r = c.post("/api/projects/nasce", json={"frase": FRASE}).json(); aspetta(r["id"]); chk("oltre il limite del giorno: nasce senza AI", len(chiamate) == n and r["id"])
print("TUTTO OK" if ok else "CI SONO ERRORI"); sys.stdout.flush(); os._exit(0 if ok else 1)
