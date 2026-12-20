"""Archivio vero (Supabase, imitato: niente servizi veri): una chat con piu' di 1000 messaggi si legge tutta (prima
mancavano proprio i piu' recenti, Supabase ne da' 1000 per richiesta) e con centinaia di chat la ricerca manda gli
id a gruppi (prima l'indirizzo diventava troppo lungo)."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t")
from app import storage

ok = True


def ver(c, m, extra=""):
    global ok
    print(("OK   " if c else "FAIL ") + m, "" if c else extra)
    ok &= bool(c)


RICHIESTE = []


class _Query:
    def __init__(s, db, tabella):
        s.db, s.tabella, s.filtri, s.n, s.ordini, s.da, s.a, s.cancella, s.conta = db, tabella, [], None, [], None, None, False, False
    def select(s, *_a, count=None): s.conta = count == "exact"; return s
    def eq(s, col, v): s.filtri.append(lambda r: r.get(col) == v); return s
    def gte(s, col, v): s.filtri.append(lambda r: (r.get(col) or "") >= v); return s
    def in_(s, col, vals):
        RICHIESTE.append(len(vals))
        vals = set(vals); s.filtri.append(lambda r: r.get(col) in vals); return s
    def ilike(s, col, modello): t = modello.strip("%").lower(); s.filtri.append(lambda r: t in r[col].lower()); return s
    def order(s, col, desc=False): s.ordini.append((col, desc)); return s
    def limit(s, n): s.n = n; return s
    def range(s, da, a): s.da, s.a = da, a; return s
    def delete(s): s.cancella = True; return s
    def execute(s):
        righe = [r for r in s.db[s.tabella] if all(f(r) for f in s.filtri)]
        if s.cancella:
            s.db[s.tabella] = [r for r in s.db[s.tabella] if r not in righe]
            return type("R", (), {"data": righe, "count": None})()
        for col, desc in reversed(s.ordini):
            righe.sort(key=lambda r: r.get(col) if r.get(col) is not None else "", reverse=desc)
        conta = len(righe)
        righe = righe[:1000]  # come Supabase: mai piu' di 1000 righe
        if s.da is not None:
            righe = [r for r in s.db[s.tabella] if all(f(r) for f in s.filtri)]
            for col, desc in reversed(s.ordini):
                righe.sort(key=lambda r: r.get(col) if r.get(col) is not None else "", reverse=desc)
            righe = righe[s.da:s.a + 1][:1000]
        if s.n:
            righe = righe[:s.n]
        return type("R", (), {"data": righe, "count": conta if s.conta else None})()


class _Client:
    def __init__(s, db): s.db = db
    def table(s, nome): return _Query(s.db, nome)


db = {"conversations": [{"id": "lunga", "title": "Lunga", "username": "eva", "updated_at": "2026-12-01"}], "messages": []}
for i in range(2500):
    db["messages"].append({"id": i, "conversation_id": "lunga", "role": "user" if i % 2 == 0 else "assistant",
                           "content": f"messaggio {i}", "created_at": f"2026-12-01T{i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d}"})
b = storage._BackendSupabase.__new__(storage._BackendSupabase)
b.client = _Client(db)
b.conv_bloccate = lambda _u: set()

tutti = b.tutti_messaggi("lunga")
ver(len(tutti) == 2500 and tutti[-1]["content"] == "messaggio 2499", "si leggono tutti i 2500 messaggi, anche gli ultimi", len(tutti))
ver(len(b.messaggi("lunga")) == 2500, "messaggi() senza limite: tutti")
ultimi = b.messaggi("lunga", limit=3)
ver([m["content"] for m in ultimi] == ["messaggio 2497", "messaggio 2498", "messaggio 2499"], "con il limite: gli ultimi, in ordine", ultimi)
ver(len(b.messaggi_per_ai("lunga")) == 2500, "per l'AI: tutti")
b.tronca_messaggi("lunga", 2400)
ver(len(b.tutti_messaggi("lunga")) == 2400, "tronca dopo il 2400° messaggio")

for i in range(300):
    db["conversations"].append({"id": f"c{i:03d}", "title": f"Chat {i}", "username": "eva", "updated_at": f"2026-11-{i % 28 + 1:02d}"})
    db["messages"].append({"id": 10000 + i, "conversation_id": f"c{i:03d}", "role": "user", "content": f"la torta {i}",
                           "created_at": f"2026-11-{i % 28 + 1:02d}T10:00:00"})
RICHIESTE.clear()
trovati = b.cerca_messaggi("eva", "torta", limit=40, per_chat=2)
ver(len(trovati) == 40 and max(RICHIESTE) <= 80, f"300 chat: la ricerca manda gli id a gruppi (al massimo {max(RICHIESTE)})")
ver([t["data"] for t in trovati] == sorted([t["data"] for t in trovati], reverse=True), "risultati dal piu' recente")
ver(len(b.elenca_conversazioni("eva")) == 301, "tutte le chat in elenco")
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
