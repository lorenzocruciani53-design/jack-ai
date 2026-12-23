"""Cerca nelle chat: una chat con tantissimi risultati non deve nascondere le altre (prima il limite di 40
messaggi veniva riempito da una sola chat). Vale anche per l'archivio vero (Supabase, imitato qui).
Niente servizi veri."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", JACK_PERSONALE="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import main, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

U = "carla.cerca"
users.registra(U, "carla@example.com", "password123", confermata=True)
c = TestClient(main.app, follow_redirects=False)
c.post("/login", data={"username": "carla@example.com", "password": "password123"})

vecchie = []
for i in range(3):
    conv = storage.crea_conversazione(U)
    storage.salva_messaggio(conv["id"], "user", f"ricetta della torta numero {i}")
    vecchie.append(conv["id"])
piena = storage.crea_conversazione(U)  # la piu' recente, con 60 messaggi che contengono la parola
for i in range(60):
    storage.salva_messaggio(piena["id"], "user" if i % 2 == 0 else "assistant", f"parliamo di torta, passo {i}")

r = c.get("/api/cerca", params={"q": "torta"})
chk("la ricerca risponde", r.status_code == 200, r.text)
ids = [x["id"] for x in r.json()["risultati"]]
chk("la chat piena compare", piena["id"] in ids, ids)
chk("compaiono anche le altre chat", all(v in ids for v in vecchie), ids)
chk("ogni chat una volta sola", len(ids) == len(set(ids)), ids)

trovati = storage.cerca_messaggi(U, "torta", limit=40, per_chat=2)
chk("al massimo 2 risultati per chat", max(sum(1 for t in trovati if t["conversation_id"] == x) for x in {t["conversation_id"] for t in trovati}) <= 2)
chk("senza per_chat resta come prima (Jack che cerca nei ricordi)", len(storage.cerca_messaggi(U, "torta", limit=40)) == 40)


# ---------------------------------------------------------------- archivio vero (Supabase) imitato
class _Query:
    def __init__(s, db, tabella): s.db, s.tabella, s.filtri, s.n, s.desc, s.pezzo = db, tabella, [], None, False, None
    def select(s, *_): return s
    def range(s, da, a): s.pezzo = (da, a); return s  # l'elenco delle chat ora si legge a pagine (oltre le 1000)
    def eq(s, col, v): s.filtri.append(lambda r: r.get(col) == v); return s
    def in_(s, col, vals): vals = set(vals); s.filtri.append(lambda r: r.get(col) in vals); return s
    def ilike(s, col, modello): t = modello.strip("%").lower(); s.filtri.append(lambda r: t in r[col].lower()); return s
    def order(s, _col, desc=False): s.desc = desc; return s
    def limit(s, n): s.n = n; return s
    def execute(s):
        righe = [r for r in s.db[s.tabella] if all(f(r) for f in s.filtri)]
        if s.tabella == "messages":
            righe.sort(key=lambda r: r["created_at"], reverse=s.desc)
        if s.pezzo:
            righe = righe[s.pezzo[0]: s.pezzo[1] + 1]
        return type("R", (), {"data": righe[: s.n] if s.n else righe})()
class _Client:
    def __init__(s, db): s.db = db
    def table(s, nome): return _Query(s.db, nome)

db = {"conversations": [{"id": f"c{i}", "title": f"Chat {i}", "username": U} for i in range(4)], "messages": []}
for i in range(3):
    db["messages"].append({"id": f"m{i}", "conversation_id": f"c{i}", "content": "la torta della nonna", "created_at": f"2026-01-0{i + 1}T10:00:00"})
for k in range(80):
    db["messages"].append({"id": f"n{k}", "conversation_id": "c3", "content": f"torta {k}", "created_at": f"2026-02-01T10:{k // 60:02d}:{k % 60:02d}"})
b = storage._BackendSupabase.__new__(storage._BackendSupabase)
b.client = _Client(db)
b.conv_bloccate = lambda _u: set()
trovati = b.cerca_messaggi(U, "torta", limit=40, per_chat=2)
chat = {t["conversation_id"] for t in trovati}
chk("Supabase: compaiono tutte e 4 le chat", chat == {"c0", "c1", "c2", "c3"}, chat)
chk("Supabase: al massimo 2 per chat", all(sum(1 for t in trovati if t["conversation_id"] == x) <= 2 for x in chat))
chk("Supabase: dal piu' recente", [t["data"] for t in trovati] == sorted([t["data"] for t in trovati], reverse=True))
chk("Supabase: senza per_chat come prima", len(b.cerca_messaggi(U, "torta", limit=40)) == 40)
chk("Supabase: di ogni risultato l'inizio, e basta", {t["estratto"] for t in trovati} == {"la torta della nonna", "torta 79", "torta 78"}, trovati)
db["messages"][0]["content"] = "torta " * 30_000
lungo = next(t for t in b.cerca_messaggi(U, "torta", limit=100) if t["conversation_id"] == "c0")
chk("Supabase: anche se il messaggio e' lunghissimo", lungo["estratto"] == ("torta " * 50) and lungo["titolo"] == "Chat 0", lungo)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
