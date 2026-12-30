"""Dal 31/12/2026 non partono piu' prove gratis, ne' di Plus ne' del Team (Lorenzo: «togli solo le prove gratis, lascia il piano
Gratis»). Un account nuovo ha Gratis; chi aveva una prova in corso la tiene fino alla sua data; un Team nuovo parte pagando, e
finche' non si vende lo dice prima di far compilare qualcosa."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", MISTRAL_API_KEY="", NVIDIA_NIM_API_KEY="",
                             CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                             AMMINISTRATORI="capo", PIANI_ASSEGNATI="dono:pro", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="")
import json, pathlib, re, sys, warnings
from datetime import datetime, timedelta, timezone
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import ai_router, crediti, main, pagamenti, piani, preferenze, team, users

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


def tra(**k):
    return (datetime.now(timezone.utc) + timedelta(**k)).isoformat()


def entra(nome):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    c = TestClient(main.app, base_url="https://testserver", headers={"Origin": "https://testserver"})
    assert c.post("/login", data={"username": nome, "password": "segreta123"}).status_code == 200
    return c


# ---- Account nuovo: Gratis, senza nessuna prova scritta
nuova = entra("nuova")
io = nuova.get("/api/whoami").json()
ver(io["piano"] == "gratis" and not io["jack_code"] and not io.get("prova") and "giorni_prova" not in io, "un account nuovo ha Gratis", {k: io.get(k) for k in ("piano", "jack_code", "prova")})
ver(not preferenze.interni("nuova").get("_prova"), "e nessuna prova e' stata scritta")
ver(crediti._piano("nuova") == "gratis" and crediti.stato("nuova")["regola"]["giorno"] == 50, "con i suoi 50 messaggi al giorno")
ver(nuova.post("/api/projects", json={"name": "x", "tipo": "codice"}).status_code == 402, "Jack Code no")
ver(nuova.post("/api/prova", json={}).status_code in (404, 405), "non c'e' piu' modo di farne partire una")
ver(nuova.get("/api/whoami").json()["piano"] == "gratis", "e resta Gratis")

# ---- Prova gia' in corso: fino alla data promessa, con l'uso stretto, poi Gratis
cara = entra("cara")
fino = tra(days=3)
preferenze.aggiorna_interni("cara", lambda d: d.__setitem__("_prova", {"piano": "plus", "iniziata": tra(days=-4), "fino": fino}))
io = cara.get("/api/whoami").json()
ver(io["piano"] == "plus" and io["jack_code"] and io["prova"]["fino"] == fino, "chi ce l'aveva la tiene, con la sua data", io.get("prova"))
ver(crediti._piano("cara") == "plus_prova" and crediti.stato("cara")["regola"]["giorno"] == 50, "con 50 messaggi al giorno, come prima")
preferenze.aggiorna_interni("cara", lambda d: d["_prova"].__setitem__("fino", tra(minutes=-1)))
io = cara.get("/api/whoami").json()
ver(io["piano"] == "gratis" and not io["jack_code"], "dopo la data torna a Gratis, da solo")

# ---- Chi non c'entra con le prove resta com'era
users.registra("capo", "capo@prova.it", "segreta123", confermata=True)
users.registra("dono", "dono@prova.it", "segreta123", confermata=True)
users.registra("lorenzo.cruciani", "l@prova.it", "segreta123", confermata=True)
ver(piani.piano_di("capo") == piani.piano_di("lorenzo.cruciani") == "max", "amministratori e sviluppatori hanno Max")
ver(piani.piano_di("dono") == "pro", "i piani dati dalla Gestione valgono")
preferenze.aggiorna_interni("dono", lambda d: d.__setitem__("_x", 1))
preferenze.aggiorna_interni("nuova", lambda d: d.__setitem__("_piano_regalato", {"piano": "plus", "fino": tra(days=7)}))
ver(piani.piano_di("nuova") == "plus" and crediti._piano("nuova") == "plus", "i giorni di Plus per l'amico invitato ci sono, con l'uso intero")
preferenze.aggiorna_interni("nuova", lambda d: d.pop("_piano_regalato"))

# ---- Team: a vendita chiusa non si crea, e lo si sa prima
sofia = entra("sofia")
r = sofia.get("/api/team").json()
ver(r["team"] is None and r["si_crea"] is False, "la pagina sa che un Team nuovo non si puo' creare", r)
CREA = {"azione": "crea", "nome": "Bar Verdolini", "tipo": "soci", "settore": "bar"}
r = sofia.post("/api/team", json=CREA)
ver(r.status_code == 400 and team.NON_SI_CREA in r.text and team.di("sofia") is None, "e il server non lo crea", (r.status_code, r.text[:200]))
vera, pagamenti.si_compra = pagamenti.si_compra, lambda *_a, **_k: True
ver(sofia.get("/api/team").json()["si_crea"] is True, "quando si vende si puo'")
r = sofia.post("/api/team", json=CREA)
t = team.di("sofia")
ver(r.status_code == 200 and t and not team.in_prova(t) and not team.attivo(t), "un Team nuovo non ha prova: parte pagando", (r.status_code, r.text[:200]))
pagamenti.si_compra = vera
team.cambia(t["id"], lambda x: x.__setitem__("prova_fino", tra(days=5)))
ver(team.in_prova(team.di("sofia")) and team.attivo(team.di("sofia")) and sofia.get("/api/team").json()["team"]["attivo"], "un Team con la prova in corso continua a funzionare")
team.cambia(t["id"], lambda x: x.__setitem__("prova_fino", tra(minutes=-1)))
ver(not team.attivo(team.di("sofia")), "fino alla sua data")

# ---- Le parole: nessuno promette piu' una prova
PROMESSE = re.compile(r"(?:7|14|\{\}|sette|quattordici) giorni (?:di (?:Plus|prova) )?(?:gratis|gratuit|in regalo|di prova)|(?:7|14|\{\}) giorni di Plus(?! in più)"
                      r"|primi 7 giorni|prova (?:\w+ )?(?:gratis per|\d+ giorni gratis)|inizia la prova|ti (?:abbiamo regalato|regala) Plus", re.I)
for f in [*sorted((RADICE / "static").glob("*.html")), *sorted((RADICE / "static/legale").glob("*.html")), *sorted((RADICE / "scripts/sito").glob("*.html"))]:
    trovate = [m.group(0) for m in PROMESSE.finditer(re.sub(r"<[^>]+>", "", f.read_text(encoding="utf-8")))]
    ver(not trovate, f"{f.name}: niente promesse", trovate)
for frase in json.loads((RADICE / "static/lingue/_frasi.json").read_text(encoding="utf-8")):
    if PROMESSE.search(frase):
        ver(False, "una scritta dell'app promette una prova", frase[:160])
for f in ("app/istruzioni.py", "app/assistenza.py"):
    trovate = [m.group(0) for m in PROMESSE.finditer((RADICE / f).read_text(encoding="utf-8"))]
    ver(not trovate, f"{f}: Jack non la promette", trovate)
piene = ai_router._riempi_novita("{{PROVA_ADESSO}}|{{TEAM_ADESSO}}")
ver("{{" not in piene and "non se ne possono creare" in piene, "Jack sa che un Team nuovo adesso non si crea", piene)
for pagina in ("/termini", "/vendita", "/condizioni-team", "/privacy", "/scopri/piani", "/scopri/team", "/scopri"):
    r = nuova.get(pagina)
    ver(r.status_code == 200 and not re.search(r"\{\{\w+", r.text) and not PROMESSE.search(re.sub(r"<[^>]+>", "", r.text)), f"{pagina}: a posto anche dal server")
sys.exit(1 if falliti else 0)
